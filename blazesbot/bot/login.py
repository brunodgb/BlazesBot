"""
Auto-login por FASES, com verificação por sinais quando disponível.

Histórico do desenho, porque explica as escolhas:

  v1 -- sequência cega de cliques. Funcionava, mas não percebia senha errada:
        seguia adiante como se tivesse dado certo.
  v2 -- 100% guiado por reconhecimento de imagem. Percebia tudo... quando havia
        imagem. Como o PrintWindow devolve quadro preto em cliente DirectX fora
        de foco, na prática ficava parado em "tela desconhecida" sem agir.
  v3 -- a sequência cega volta a ser o ESQUELETO, e a detecção entra como
        VERIFICAÇÃO em cima dela para tratar erro de senha, fila e desconexão.
  v4 -- os campos vêm da âncora visual; depois de digitar, o bot confere que a
        região certa mudou e que o outro campo permaneceu intacto.
  v5 -- se a âncora não aparece, o login a aguarda e solicita ao supervisor
        uma única reabertura fria.
  v6 -- a janela NÃO é mais redimensionada (o jogo desfazia o ajuste ao
        carregar). Tudo trabalha na resolução em que o jogo desenha, lida do
        config.ini dele; numa tela que encolhe o cliente, captura e clique
        convertem na fronteira (`core/resolucao.py`).
  v7 -- jogo ABAIXO de 1024x768: a janela do jogo é aumentada até o
        mínimo, num arrasto em degraus (`LoginTargeting._aumentar_a_janela`).
        Acima disso nada muda. Se o jogo não redesenhar, a âncora falta e o
        supervisor apenas libera a janela e tenta novamente no mesmo cliente
        (`LoginRenderStale`).

Regra do login: sem captura utilizável ou sem confirmação visual dos campos, a
rotina para antes de clicar em OK. O mínimo é o jogo com 1024 de largura.
"""
from __future__ import annotations

import time
from pathlib import Path

from ..config import Account, BotConfig
from ..core import espera, login_pelo_lua
from ..core.coords import TEMPLATE_ANCHORS, coords_for_size
from ..core.inputs import Input, sleep
from ..core.memory import Memory
from ..core.vision import TemplateLibrary, find_highlighted_row
from .login_avisos import (  # reexportadas: quem importa daqui segue igual
    AvisosDoLogin,
    BadCredentials,
    ClientClosed,
    LoginError,
    LoginRenderStale,
    StopDuringLogin,
)
from .login_lista import (
    ESPERA_PELO_SERVIDOR_FORA_DO_AR,
    LIMITE_DA_ESCOLHA_DO_SERVIDOR,
    PASSO_DO_REALCE_DO_SERVIDOR,
    TENTATIVAS_DE_SELECAO,
    TETO_DO_NOME_NA_LISTA,
    TETO_DO_REALCE_DO_SERVIDOR,
    VOLTAS_NA_LISTA_DE_SERVIDORES,
)
from .login_states import (
    ENTER_RETRY_SECONDS,
    ESPERA_CEGA_SEGUNDOS,
    FATIA_DA_ESPERA_DO_LOGIN,
    LOGIN_SCREEN_MAX_SECONDS,
    MAX_ANCHOR_DEVIATION,
    MAX_BLIND_ENTER_ATTEMPTS,
    MODAL_CONFIRM_SECONDS,
    PHASE_TIMEOUT,
    PRE_SERVER_TIMEOUT,
    TELAS_DE_AVISO,
    WAIT_HEARTBEAT_SECONDS,
    Detection,
    LoginScreen,
    LoginStateDetector,
    Phase,
)
from .login_targeting import LoginTargeting
from .watchdog import kill_client


class LoginSequence(AvisosDoLogin):
    def __init__(
        self,
        config: BotConfig,
        pid: int,
        hwnd: int,
        account: Account,
        logger,
        stop_check=lambda: False,
        pause_check=lambda: False,
        redimensionar: bool = True,
    ) -> None:
        self.config = config
        self.pid = pid
        self.hwnd = hwnd
        self.account = account
        self.log = logger
        self.stop_check = stop_check
        self.pause_check = pause_check

        self.input = Input(hwnd)
        self.targeting = LoginTargeting(
            hwnd, self.input, logger, self._esperar, self._abort_if_stopped,
            LoginError, ClientClosed, LoginRenderStale)
        if redimensionar:
            self.targeting.garantir_area_cliente_minima()
        # Coordenadas na resolução em que o JOGO desenha, não do que está
        # escolhido na interface. Ver `core/resolucao.py`.
        largura, altura = self.input.client_size()
        self.coords = coords_for_size(largura, altura)
        logger.info(
            "Resolução do jogo: %sx%s%s",
            largura, altura,
            "" if self.coords.is_validated
            else "  (fora de 1024x768: coordenadas derivadas por ancoragem)",
        )
        self.memory = Memory(pid)
        self.templates = TemplateLibrary(Path("data") / "templates")
        self.detector = LoginStateDetector(hwnd, self.memory, self.templates)
        self.targeting.configurar(self.coords, self.detector)

        self.phase = Phase.CREDENTIALS
        self.phase_since = time.time()
        self.credential_errors = 0
        # Voltas à lista de servidores sem conseguir sair dela. Ver
        # `VOLTAS_NA_LISTA_DE_SERVIDORES`.
        self.voltas_no_servidor = 0
        self.last_enter_attempt = 0.0
        self.selecao_vista = False  # chegada na seleção já vista (laço principal)
        self.last_heartbeat = 0.0
        self.connected_since: float | None = None
        self.enter_attempts = 0
        self.blind_warned = False
        self._anchor_warned = False
        self.modal_since = 0.0
        # Persistência do modal antes de conectar, e quantas vezes os servidores
        # apareceram fora do ar. O contador cresce a espera entre tentativas.
        self.pre_server_modal_since = 0.0
        self.server_down_hits = 0
        self.connecting_since = 0.0
        self.login_screen_since = 0.0
        self._quadro_em = 0.0  # início da captura da volta: "lista na tela"
        self.aviso_desde, self.avisos_seguidos = 0.0, 0
        self._last_log: str | None = None
        self._queue_logged = False
        self._capture_warned = False
        # O nome do personagem foi lido da MEMÓRIA (e não deduzido)? Só nesse
        # caso o supervisor sobrescreve o nick guardado na conta.
        self.char_confirmado = False

    # -- âncoras por template ----------------------------------------------

    def _anchored(
        self,
        grupo: str,
        nome: str,
        fallback: tuple[int, int],
        frame=None,
        ja_achado: tuple[int, int] | None = None,
    ) -> tuple[int, int]:
        """Resolve uma coordenada a partir de um elemento LOCALIZADO na tela.

        `ja_achado`: o centro do template, quando o `detect` já o achou -- cada
        busca custa ~250 ms no PC fraco (13/10/2026).

        Como a interface do jogo tem tamanho fixo em pixels, o deslocamento
        entre dois elementos da mesma janela é constante em qualquer resolução.
        Então localizar um elemento por imagem e somar o deslocamento é mais
        confiável que confiar em coordenada absoluta -- e é o que faz o bot
        funcionar fora de 1024x768.

        Se o template não casar, usa a coordenada derivada por âncora de tela.
        """
        entrada = TEMPLATE_ANCHORS.get(grupo)
        if entrada is None:
            return fallback
        template, deslocamentos = entrada
        delta = deslocamentos.get(nome)
        if delta is None:
            return fallback
        ponto = ja_achado or self.detector.find_button(template, frame=frame)
        if ponto is None:
            return fallback

        resultado = (ponto[0] + delta[0], ponto[1] + delta[1])

        # REDE DE SEGURANÇA, válida em QUALQUER resolução.
        #
        # O `fallback` é calculado a partir do tamanho real da janela, então os
        # dois caminhos -- localizar por imagem e derivar por âncora de tela --
        # devem concordar. Medi essa concordância em duas resoluções: a diferença
        # entre eles ficou em 3 px. Uma divergência grande indica problema na
        # captura, e um erro de poucos pixels aqui é destrutivo, porque os campos
        # de usuário e senha ficam a 30 px um do outro.
        #
        # NOTA HISTÓRICA: esta checagem já causou um bug ao comparar com as
        # coordenadas de 1024x768 enquanto o jogo rodava em 1280x960 -- ela
        # descartava a posição CORRETA achada por imagem. Por isso o `fallback`
        # tem que vir sempre do tamanho medido da janela, nunca da configuração.
        desvio = max(abs(resultado[0] - fallback[0]),
                     abs(resultado[1] - fallback[1]))
        if desvio > MAX_ANCHOR_DEVIATION:
            if not self._anchor_warned:
                self._anchor_warned = True
                self.log.warning(
                    "A posição de '%s' achada por imagem (%s) está %s px longe "
                    "da calculada para esta janela (%s). Usando a calculada.",
                    nome, resultado, desvio, fallback,
                )
            return fallback
        return resultado

    # -- utilidades --------------------------------------------------------

    def _abort_if_stopped(self) -> None:
        """Verifica parada E pausa.

        A pausa é verificada aqui e também antes de cada clique, porque o login
        é uma sequência longa de ações e antes disso clicar em Pausar não tinha
        efeito nenhum até a sequência terminar.
        """
        if self.stop_check():
            raise StopDuringLogin("parada solicitada durante o login")
        while self.pause_check():
            if self.stop_check():
                raise StopDuringLogin("parada solicitada durante a pausa")
            time.sleep(0.075)

    def _esperar(self, segundos: float) -> None:
        """Dorme respeitando parada e pausa. O `tick()` do login.

        CRASH DE 25/08/2026: aqui estava `self.tick(0.5)`, e `LoginSequence`
        nunca teve `tick` -- é método do `BotContext`, que no login ainda não
        existe. As duas chamadas ficaram no ramo do *"Connecting to the
        server"*, então só estouravam quando o servidor engasgava: justo o
        momento em que o relogin precisa funcionar.

        Cumprida em FATIAS pelo mesmo motivo do `BotContext.tick`: espera de
        meio segundo em uma chamada só faz o botão Parar parecer travado.
        """
        fim = time.time() + segundos
        while True:
            self._abort_if_stopped()
            restante = fim - time.time()
            if restante <= 0:
                return
            time.sleep(min(FATIA_DA_ESPERA_DO_LOGIN, restante))

    # -- adapters para espera.ate(ctx=self) --------------------------------
    # `espera.ate` duck-type: `ctx.raise_if_stopped()` (levanta se parado)
    # e `ctx.tick(segundos)` (dorme fatiado). Estes delegam nos métodos já
    # existentes, sem duplicar a lógica de parada/pausa.
    def raise_if_stopped(self) -> None:
        """Adapter para `espera.ate`."""
        self._abort_if_stopped()

    def tick(self, segundos: float) -> None:
        """Adapter para `espera.ate`."""
        self._esperar(segundos)

    def _set_phase(self, phase: Phase) -> None:
        if phase != self.phase:
            self.log.info("Fase do login: %s", phase.value)
        self.phase = phase
        self.phase_since = time.time()

    def _phase_expired(self) -> bool:
        limit = PHASE_TIMEOUT[self.phase]
        if limit is None:
            return False
        return (time.time() - self.phase_since) > limit

    def _log_once(self, message: str, *args: object) -> None:
        texto = message % args if args else message
        if texto != self._last_log:
            self.log.info(message, *args)
            self._last_log = texto

    def _window_alive(self) -> bool:
        return self.input.window_exists()

    def _click(self, ponto: tuple[int, int]) -> None:
        """Clique que respeita pausa e parada.

        Chama `self.input.left_click`, NÃO `self._click`. Uma substituição
        automática mal feita trocou a chamada interna pela própria função e
        produziu recursão infinita: o login quebrava com RecursionError no
        primeiro clique.
        """
        self._abort_if_stopped()
        self.input.left_click(*ponto)

    def _type(self, texto: str, rotulo: str = "texto") -> int:
        """Digita pela funcao BLINDADA, e diz quantos caracteres sairam.

        `type_string_safely` e nao `type_text`: o login e o unico lugar do bot
        que digita SEGREDO, e e onde o vazamento de 09/09/2026 aconteceu. O
        `rotulo` existe para o log dizer O QUE estava sendo digitado sem nunca
        dizer O QUE ERA -- senha em arquivo de log e senha vazada.

        NAO ENGOLE `TextoRecusado`: texto recusado significa que o que ia ser
        digitado nao era o login nem a senha desta conta, e seguir o login com
        credencial errada queima tentativa no servidor -- o caminho para a
        conta bloqueada.
        """
        self._abort_if_stopped()
        return self.input.type_string_safely(texto, rotulo=rotulo)

    def _clear_from_home(self, vezes: int = 50, rotulo: str = "campo") -> None:
        """Limpa do início do campo, com limite e conferência da janela."""
        limite = 64
        if vezes < 0 or vezes > limite:
            raise LoginError(
                f"limpeza do campo pediu {vezes} teclas DELETE; limite: {limite}")
        self._abort_if_stopped()
        if not self.input._janela_confiavel():
            raise ClientClosed("a janela deixou de ser confiável ao limpar um campo")
        inicio = time.monotonic()
        self.log.info("Limpando campo '%s': HOME + até %s DELETE", rotulo, vezes)
        if not self.input.key("HOME", hold=0.01):
            raise LoginError("não foi possível posicionar o cursor no início do campo")
        for _ in range(vezes):
            self._abort_if_stopped()
            if not self.input._janela_confiavel():
                raise ClientClosed(
                    "a janela deixou de ser confiável ao limpar um campo")
            if not self.input.key("DELETE", hold=0.01):
                raise LoginError("não foi possível limpar o campo de credencial")
        self.log.info("Limpeza do campo '%s' concluída em %.3f s",
                      rotulo, time.monotonic() - inicio)

    # -- ações de fase -----------------------------------------------------

    def _do_credentials(self) -> None:
        self.log.info("Preenchendo credenciais de '%s'", self.account.login)
        # O ciclo recomeçou: as voltas na lista de servidores voltam a zero.
        self.voltas_no_servidor = 0

        try:
            alvos = self.targeting.resolver_alvos()
        except LoginRenderStale:
            self._abort_if_stopped()
            self.log.error(
                "A renderização interna não acompanhou o tamanho da janela "
                "após 5 s; nenhuma credencial foi enviada. O supervisor vai "
                "liberar a janela e tentar novamente no mesmo cliente")
            raise
        campo_conta = alvos["login_account"]
        campo_senha = alvos["login_password"]
        botao_ok = alvos["login_ok"]
        self.log.info(
            "Alvos da tela de login resolvidos: usuário=%s, senha=%s, OK=%s",
            campo_conta, campo_senha, botao_ok)

        self.targeting.clicar_campo("usuário", campo_conta)
        self._clear_from_home(50, "usuário")
        self.targeting.verificar_geometria("digitação do usuário")
        quadro_antes_usuario = self.targeting.capturar_quadro(
            "antes de digitar usuário")
        # CONFERE QUE SAIU INTEIRO. A digitacao para sozinha quando a janela
        # deixa de ser confiavel no meio -- e login pela metade nao e login: e
        # uma tentativa queimada no servidor, com a senha certa indo para um
        # campo que ja tem lixo. Abortar aqui devolve a conta ao backoff.
        self.log.info("Iniciando digitação do usuário na janela alvo")
        saiu = self._type(self.account.login, rotulo="login")
        if saiu != len(self.account.login):
            raise LoginError(
                f"o login saiu pela metade ({saiu} de "
                f"{len(self.account.login)} caracteres): a janela deixou de ser "
                "confiavel no meio da digitacao")
        if not self.targeting.aguardar_confirmacao_visual(
                "usuário", campo_conta, quadro_antes_usuario,
                campo_senha, quadro_antes_usuario):
            self.targeting.abortar_targeting_inseguro(
                "o campo usuário não foi confirmado visualmente; senha não enviada")

        quadro_usuario_confirmado = self.targeting.capturar_quadro(
            "após confirmar usuário")
        self.targeting.verificar_geometria("transição para senha")
        self.targeting.clicar_campo("senha", campo_senha)
        self._clear_from_home(50, "senha")
        self.targeting.verificar_geometria("digitação da senha")
        quadro_antes_senha = self.targeting.capturar_quadro(
            "após limpar senha")
        if self.targeting.campo_mudou(
                quadro_usuario_confirmado, quadro_antes_senha, campo_conta):
            self.log.error(
                "A limpeza solicitada para senha alterou a região do usuário; "
                "senha não enviada e OK não será acionado",
                extra={"ia": "ERRO_LOGICA", "dica": (
                    "esperado: a região do campo usuário igual antes e depois de "
                    "limpar a senha; observado: mudou. Proteção certa (não digita "
                    "a senha no lugar errado); a causa a medir é por que o quadro mudou")})
            self.targeting.abortar_targeting_inseguro(
                "clique de senha não preservou o campo usuário durante a limpeza")

        senha = self.account.get_password()
        self.log.info("Iniciando digitação da senha na janela alvo")
        inicio_senha = time.monotonic()
        saiu = self._type(senha, rotulo="senha")
        if saiu != len(senha):
            # Sem números: quantos caracteres saíram e de quantos já dizem o
            # tamanho da senha (decisão do usuário, 30/09/2026).
            raise LoginError(
                "a senha saiu pela metade: a janela deixou de ser confiavel no "
                "meio da digitacao")
        self.log.info("Envio da senha concluído; verificando o campo mascarado")
        if not self.targeting.aguardar_confirmacao_visual(
                "senha", campo_senha, quadro_antes_senha,
                campo_conta, quadro_usuario_confirmado):
            self.targeting.abortar_targeting_inseguro(
                "o campo senha não foi confirmado visualmente; OK não será acionado")
        self.log.info("Transição para senha e envio concluídos em %.3f s",
                      time.monotonic() - inicio_senha)
        sleep(0.3)

        self._click(botao_ok)
        self._esperar_sair_do_formulario()
        self._set_phase(Phase.SERVER)

    def _do_server(self, det: Detection | None = None) -> None:
        """Seleciona o servidor da conta e confirma.

        A lista abre com uma linha JÁ selecionada: clica e CONFIRMA o realce
        antes do Ok.
        """
        c = self.coords
        wanted = c.normalize_server(self.account.server)
        indice, mexeu = self._servidor_pelo_jogo(wanted)
        if indice is None and c.server_point(wanted) is None:
            # Configuração: o nome nem está em `server_rows`. Cancel e não
            # `LoginError` -- o erro seco deixava a janela parada na lista.
            self._sair_da_lista_de_servidores(
                f"servidor '{self.account.server}' não está na lista atual "
                f"(opções: {', '.join(c.server_rows)})")
            return
        if indice is None and wanted != self.account.server:
            self.log.info("Servidor '%s' virou '%s' na lista atual",
                          self.account.server, wanted)

        # A LINHA VEM DA TELA (a estática põe a conta em OUTRO servidor) e o
        # QUADRO VEM DO LAÇO: capturar de novo foi o defeito de 23/09/2026 -- a
        # segunda captura pode falhar sozinha (ver `Detection.frame`), e com
        # quadro nulo o bot cancelou 560 vezes com o servidor na tela.
        quadro = det.frame if det is not None else None
        # O `detect` que reconheceu a lista JÁ achou o template da âncora
        # (`state_server_list`): rebuscar custava 2 x ~250 ms no PC fraco. A
        # janela da lista não se move, então o mesmo ponto vale para o Ok.
        ancora = (det.point if det is not None
                  and det.screen is LoginScreen.SERVER_LIST else None)
        if indice is None:
            # O Lua mexeu na marcação e não confirmou: o quadro de chegada é de
            # ANTES da troca e não prova mais a linha.
            escolha = self._servidor_pela_imagem(
                wanted, None if mexeu else quadro, ancora)
            if escolha is None:
                return
            indice, ultimo_quadro, cliques = escolha
        else:
            ultimo_quadro, cliques = quadro, 0

        # CHEGAR AQUI DE NOVO = o Ok anterior não saiu da lista. Conta VOLTAS
        # à mesma tela, não cliques: a fase só volta para `SERVER` com a imagem
        # mostrando a lista.
        self.voltas_no_servidor += 1
        if self.voltas_no_servidor > VOLTAS_NA_LISTA_DE_SERVIDORES:
            self._sair_da_lista_de_servidores(
                f"o Ok não tirou a conta da lista em "
                f"{VOLTAS_NA_LISTA_DE_SERVIDORES} voltas (servidor '{wanted}' "
                f"Offline ou reiniciando?)")
            return

        ok_servidor = self._anchored("server", "server_ok", c.server_ok,
                                     frame=ultimo_quadro, ja_achado=ancora)
        self._click(ok_servidor)
        gasto = time.time() - (self._quadro_em or time.time())
        self.log.info("Escolha do servidor: lista na tela -> Ok em %.2f s "
                      "(%d clique(s) na linha)", gasto, cliques)
        if gasto > LIMITE_DA_ESCOLHA_DO_SERVIDOR:
            self.log.warning("Escolha do servidor passou do limite de %.0f s "
                             "(%.2f s).", LIMITE_DA_ESCOLHA_DO_SERVIDOR, gasto)

        def _saida_da_lista() -> bool | None:
            """A lista de servidores sumiu? Um template só (`lista_na_tela`)."""
            q = self.detector.quadro()
            if q is None:
                return None
            return not self.detector.lista_na_tela(q)

        espera.ate(
            pergunta=_saida_da_lista,
            ctx=self,
            teto=2.0,
            passo=0.05,
            o_que="saida_da_lista",
        )
        self._set_phase(Phase.ENTERING)

    def _servidor_pela_imagem(self, wanted: str, quadro, ancora):
        """A linha do servidor pela IMAGEM (a reserva do Lua): nome, realce e status.

        `(linha, último quadro, cliques)`, ou None quando já saiu da lista.
        """
        c = self.coords
        primeira = self._anchored("server", "server_first_row",
                                  (c.server_row_x, c.server_first_row_y),
                                  frame=quadro, ja_achado=ancora)
        lida = self.detector.linha_do_servidor(
            quadro, wanted, primeira, len(c.server_rows),
            rivais=tuple(c.server_rows))
        # "Não achei" só vale se DEU PARA OLHAR, e não com UM quadro só (na
        # chegada as linhas podem não estar desenhadas): quadros novos por
        # `TETO_DO_NOME_NA_LISTA`. Captura falha não encerra a pergunta (False).
        if (lida is None and quadro is not None
                and self.detector.sabe_reconhecer(wanted)):
            achado: dict = {}

            def _o_nome_apareceu() -> bool:
                q = self.detector.quadro()
                if q is None:
                    return False
                p = self._anchored("server", "server_first_row",
                                   (c.server_row_x, c.server_first_row_y),
                                   frame=q)
                linha = self.detector.linha_do_servidor(
                    q, wanted, p, len(c.server_rows),
                    rivais=tuple(c.server_rows))
                achado.update(quadro=q, primeira=p, linha=linha)
                return linha is not None

            espera.ate(pergunta=_o_nome_apareceu, ctx=self,
                       teto=TETO_DO_NOME_NA_LISTA,
                       passo=PASSO_DO_REALCE_DO_SERVIDOR,
                       o_que="nome_do_servidor_na_lista")
            if "quadro" in achado and achado["linha"] is None:
                # A PROVA vai junto (19/10/2026: sem ela, achar a fonte sem
                # suavização custou pedir prints ao usuário).
                self.detector.guardar_aviso(
                    achado["quadro"], achado["primeira"],
                    Path("logs") / "avisos" / f"{time.strftime('%Y%m%d-%H%M%S')}"
                    f"-{self.account.login}-servidor-ausente.png")
                self._sair_da_lista_de_servidores(
                    f"o servidor '{wanted}' NÃO está na lista (fora do ar?)",
                    esperar=ESPERA_PELO_SERVIDOR_FORA_DO_AR)
                return None
            if "quadro" in achado:
                quadro, primeira, lida = (achado["quadro"], achado["primeira"],
                                          achado["linha"])
        # Sem recorte do nome, o índice estático é a reserva.
        indice = lida if lida is not None else c.server_index(wanted)
        ultimo_quadro = quadro
        cliques = 0

        def _realce(frame) -> int | None:
            return find_highlighted_row(
                frame, primeira[1], c.server_row_height, len(c.server_rows),
                center_x=primeira[0])

        # A LISTA ABRE COM UMA LINHA JÁ MARCADA (quase sempre a da última
        # entrada). Sendo a certa, o quadro de chegada já é a prova: Ok direto.
        visto: dict = {}

        def _realcou() -> bool:
            """Captura NOVA; captura falha não encerra a pergunta (False)."""
            q = self.detector.quadro()
            if q is not None:
                visto.update(quadro=q, linha=_realce(q))
            return q is not None and visto["linha"] == indice

        # `None` = sem captura depois do clique; `False` = vi a linha errada
        # depois do clique, e captura falha seguinte não apaga (Ok sem prova).
        confirmou_a_linha = None
        if quadro is not None and _realce(quadro) == indice:
            confirmou_a_linha = True
            self.log.info("Servidor '%s' já vinha selecionado", wanted)
        else:
            for attempt in range(1, TENTATIVAS_DE_SELECAO + 1):
                alvo = (primeira[0], primeira[1] + indice * c.server_row_height)
                self.log.info("Selecionando servidor '%s' em %s (tentativa %s)",
                              wanted, alvo, attempt)
                self._click(alvo)
                cliques += 1
                visto.clear()
                espera.ate(pergunta=_realcou, ctx=self,
                           teto=TETO_DO_REALCE_DO_SERVIDOR,
                           passo=PASSO_DO_REALCE_DO_SERVIDOR,
                           o_que="realce_do_servidor")
                if "quadro" not in visto:
                    # Sem imagem não há como confirmar; segue em frente.
                    self.log.debug("Sem imagem para confirmar a seleção")
                    break
                ultimo_quadro = visto["quadro"]
                selecionado = visto["linha"]
                confirmou_a_linha = selecionado == indice
                if confirmou_a_linha:
                    self.log.info("Servidor '%s' confirmado como selecionado",
                                  wanted)
                    break
                if selecionado is None:
                    self.log.warning("Nenhuma linha realçada; clicando de novo")
                else:
                    self.log.warning(
                        "Está selecionado '%s' em vez de '%s'; clicando de novo",
                        c.server_rows[selecionado], wanted,
                    )
            else:
                self.log.warning("Não confirmei a seleção de '%s'", wanted)

        # SEM PROVA DA LINHA, NÃO SE APERTA O Ok -- a rede de quando o nome
        # não foi reconhecido e o índice estático errou. `None` (sem captura)
        # segue: "não sei" não bloqueia. Ver `docs/decisoes/login-e-relogin.md`.
        if confirmou_a_linha is False:
            self._sair_da_lista_de_servidores(
                f"a linha de '{wanted}' não ficou realçada em "
                f"{TENTATIVAS_DE_SELECAO} tentativas -- o servidor saiu da "
                f"lista ou ela mudou de ordem, e apertar Ok entraria em OUTRO "
                f"servidor")
            return None

        # O STATUS ANTES DE GASTAR O Ok, e fora do laço: dentro dele só
        # valeria com o realce confirmado.
        if self.detector.servidor_offline(ultimo_quadro, primeira, indice):
            self._sair_da_lista_de_servidores(
                f"o servidor '{wanted}' está OFFLINE na lista",
                esperar=ESPERA_PELO_SERVIDOR_FORA_DO_AR)
            return None
        return indice, ultimo_quadro, cliques

    def _servidor_pelo_jogo(self, wanted: str) -> tuple[int | None, bool]:
        """A linha pelo NOME no texto da lista (`core/login_pelo_lua`, 07/12/2026).

        `(linha marcada e conferida, mexeu na marcação)`; linha None = a imagem decide.
        """
        if not login_pelo_lua.SERVIDOR_PELO_LUA:
            return None, False
        try:
            indice, motivo, mexeu = login_pelo_lua.escolher_servidor(self.pid, wanted, self)
        except (LoginError, ClientClosed):
            raise
        except Exception as exc:  # leitura nova: nunca derruba o login por imagem
            indice, motivo, mexeu = None, f"falhou ({exc})", True
        self.log.info("Servidor pelo jogo: %s.", motivo)
        return indice, mexeu

    def _sair_da_lista_de_servidores(self, motivo: str,
                                     esperar: float = 0.0) -> None:
        """Sai da lista pelo CANCEL e recomeça o login. A única saída que existe.

        O Cancel volta ao login e o ciclo recomeça com a lista RELIDA. Não
        levanta: sair pela porta é caminho normal. Relato em `docs/decisoes`.
        """
        self.log.warning("%s — saindo da lista pelo Cancel.", motivo)
        cancel = self._anchored("server", "server_cancel",
                                self.coords.server_cancel)
        self._click(cancel)
        self._set_phase(Phase.CREDENTIALS)
        if esperar:
            # Espera LEGÍTIMA: renova o relógio das telas, senão o
            # `PRE_SERVER_TIMEOUT` mata o ciclo que faz a coisa certa.
            self._prazo_das_telas = time.time() + PRE_SERVER_TIMEOUT
            self.log.info("Tentando de novo em %.0fs.", esperar)
            self._esperar(esperar)

    def _try_enter_world(self, det: Detection) -> None:
        """Seleciona o personagem e entra. Chamado a cada `ENTER_RETRY_SECONDS`.

        NUNCA sai sem clicar. A versão anterior desistia quando não conseguia
        localizar o botão "Enter Game" na imagem -- e como a captura falha de
        forma intermitente, isso travava o bot para sempre na tela de seleção,
        vendo os personagens e não fazendo nada.

        Clicar aqui é sempre seguro: a fila é tratada em outro caminho
        (`_handle_queue`), e as coordenadas da plaquinha (y=640) e do Enter Game
        (y=735) ficam bem abaixo do único botão da caixa de fila, o "Cancel"
        (y=443). Então, se ainda estiver na fila, o clique não faz nada; quando
        os personagens aparecerem, ele entra.
        """
        c = self.coords
        position = self.account.position
        plate = c.char_slots.get(position)
        if plate is None:
            raise LoginError(f"posição de personagem inválida: '{position}'")

        # A plaquinha fica a um deslocamento fixo do botão Enter Game. Derivar
        # dele é o que faz isto funcionar em qualquer resolução.
        chave = {"Left": "char_left", "Center": "char_center",
                 "Right": "char_right"}[position]
        plate = self._anchored("char", chave, plate, frame=det.frame)

        self.enter_attempts += 1
        if not self._entrou_pelo_jogo():
            self.log.info("Clicando na plaquinha do personagem (%s) em %s", position, plate)
            self._click(plate)
            sleep(0.6)

            # Mesma rede da plaquinha: o template já casou noutro botão (x=835).
            target = self._anchored("char", "enter_game", c.enter_game, frame=det.frame)
            self.targeting.clicar_enter_game(target, det.screen is LoginScreen.CHAR_SELECT)
        sleep(1.5)

    def _entrou_pelo_jogo(self) -> bool:
        """A tela de personagens pelo Lua do jogo (`core/login_pelo_lua`, 07/12/2026).

        Com `LER_A_SELECAO_PELO_LUA` só anota o que o jogo diz, ao lado do
        clique por imagem; com `ENTRAR_PELO_LUA` seleciona o personagem da
        POSIÇÃO da conta e entra. Qualquer falha (plaquinha vazia inclusive: a
        lista pode vir parcial com a tela carregando) devolve False e a imagem segue.
        """
        if not login_pelo_lua.LER_A_SELECAO_PELO_LUA:
            return False
        posicao = self.account.position
        tentou_entrar = False
        try:   # `self` é o ctx do gate: raise_if_stopped e tick (parada e pausa)
            selecao, erro = login_pelo_lua.ler(self.pid, self)
            if selecao is None:
                self.log.info("Seleção pelo jogo: não li (%s).", erro)
                return False
            alvo = selecao.na_posicao(posicao)
            self.log.info(
                "Seleção pelo jogo: %s; selecionado %s; fila %s; PIN %s; posição %s = %s.",
                [(p.nome, p.bloqueado) for p in selecao.personagens], selecao.atual,
                selecao.na_fila, selecao.pin, posicao, alvo.nome if alvo else None)
            if alvo is not None and not alvo.bloqueado:
                self._nick_da_posicao(posicao, alvo.nome)
            if not login_pelo_lua.ENTRAR_PELO_LUA:
                return False
            tentou_entrar = True
            ok, motivo = login_pelo_lua.entrar(self.pid, posicao, self, self._esperar)
        except (LoginError, ClientClosed):
            raise   # parada da conta ou cliente fechado: o login decide, não a imagem
        except Exception as exc:  # leitura nova: nunca derruba o login por imagem
            self.log.warning("Seleção pelo jogo falhou (%s); %s.", exc,
                             "sem clique nesta volta" if tentou_entrar else "sigo pela imagem")
            # O EnterGame pode ter saído antes da falha: clicar por cima seria
            # entrar duas vezes. A próxima volta (ENTER_RETRY_SECONDS) relê.
            return tentou_entrar
        self.log.info("Entrada pelo jogo: %s.", motivo)
        return ok

    def _nick_da_posicao(self, posicao: str, nome: str) -> None:
        """A POSIÇÃO manda (usuário, 07/12/2026): o nick guardado segue o personagem dela.

        Lido do jogo ANTES de entrar, então não é o login caindo noutro personagem
        por engano -- o caso que a guarda `aceitar_o_personagem_lido` segura.
        """
        salvo = (self.account.last_char_name or "").strip()
        if not salvo or salvo.casefold() == nome.strip().casefold():
            return
        self.log.warning("A posição %s é de '%s', não de '%s': entro nela e guardo "
                         "'%s' como o personagem da conta.", posicao, nome, salvo, nome)
        self.account.remember_char_name(nome)
        try:
            self.config.save()
        except Exception as exc:   # o nick já vale nesta execução; só o arquivo ficou velho
            self.log.warning("Não gravei o nick novo no config: %s", exc)

    def _finish(self) -> str:
        """Confirma a entrada no mundo e batiza a janela.

        NUNCA falha por não conseguir ler o nome do personagem. O login já deu
        certo neste ponto -- o personagem está no mundo. Tratar uma leitura de
        string malsucedida como "falha de login" fazia o supervisor MATAR um
        cliente que estava perfeitamente logado e começar tudo de novo.

        O nome batiza a janela, e o título da janela é como o bot reconhece esta
        conta numa próxima execução. Por isso a ordem de preferência importa:
        memória > nick já guardado na conta > login. Cair direto no login
        APAGARIA do título a única pista que dispensa a fila de três horas.

        `char_confirmado` diz se o nome veio da memória. Só o que vem da memória
        é confiável o bastante para sobrescrever o nick guardado.
        """
        self.targeting.fixar_modo_que_entrou()
        char_name = self.memory.char_name()
        position = self.memory.position()
        self.char_confirmado = bool(char_name)

        if char_name:
            self.log.info("No mundo como '%s' em %s", char_name, position)
            titulo = char_name
            salvo = (self.account.last_char_name or "").strip()
            if salvo and char_name.strip().casefold() != salvo.casefold():
                # OUTRO personagem desta conta: o supervisor estaciona a conta
                # (`_aceitar_o_personagem_lido`), e a janela mantém o nick DA
                # CONTA -- é por ele que a próxima execução a reconhece. Com o
                # outro no título, o bot abriria um segundo cliente para uma
                # conta já online (27/09/2026).
                titulo = salvo
        elif self.account.last_char_name:
            char_name = self.account.last_char_name
            titulo = char_name
            self.log.warning(
                "No mundo (posição %s), mas não consegui ler o nome do "
                "personagem agora. Usando o nick já guardado ('%s') para "
                "batizar a janela — assim o reconhecimento continua valendo na "
                "próxima execução.",
                position, char_name,
            )
        else:
            char_name = self.account.login
            titulo = f"{self.account.login} [BlazesBot]"
            self.log.warning(
                "No mundo (posição %s), mas não consegui ler o nome do "
                "personagem na memória e esta conta ainda não tem nick "
                "guardado. Usando o login para batizar a janela. Isso não "
                "impede o login nem o farm; o nick é gravado assim que a "
                "memória ficar legível.",
                position,
            )

        # Renomear a janela é o que permite identificar cada instância quando
        # há várias contas abertas -- o cliente dá o mesmo título a todas.
        try:
            # Pela trava de janela do Input (S01-06): o hwnd reciclado não é
            # renomeado -- o mesmo defeito do texto na janela errada.
            self.input.set_title(titulo)
            sleep(0.25)
        except Exception as exc:
            self.log.debug("Não foi possível renomear a janela: %s", exc)
        return char_name

    # -- laço principal ----------------------------------------------------

    def _advance_phase(self, det: Detection) -> None:
        """Executa a fase atual quando nada excepcional foi detectado."""
        if self.phase is Phase.CREDENTIALS:
            # Título com servidor E fora das telas iniciais: o login passou.
            if det.passou_das_telas_iniciais:
                self.log.info("Servidor '%s' já no título; aguardando entrar",
                              det.server_in_title)
                self._set_phase(Phase.ENTERING)
                return
            if self._phase_expired():
                self._set_phase(Phase.CREDENTIALS)
            self._do_credentials()

        elif self.phase is Phase.SERVER:
            # `det.connected` SOZINHO prendia a conta aqui: com a lista na tela
            # e o servidor no título, a fase pulava para ENTERING e o
            # `_do_server` nunca rodava. Ver `passou_das_telas_iniciais`.
            if det.passou_das_telas_iniciais:
                self._set_phase(Phase.ENTERING)
                return
            self._do_server(det)

        elif self.phase is Phase.ENTERING:
            # Perdeu o servidor do título: caiu de volta para o login.
            if not det.connected and det.screen in (
                LoginScreen.LOGIN_SCREEN, LoginScreen.PRE_SERVER
            ):
                self.log.info("Voltou para antes do servidor; refazendo o login")
                self._set_phase(Phase.CREDENTIALS)
                return

            now = time.time()
            if self.connected_since is None:
                self.connected_since = now

            # Aviso periódico de que continua vivo. Sem isso, uma fila de três
            # horas deixaria o log mudo e pareceria travamento.
            if now - self.last_heartbeat >= WAIT_HEARTBEAT_SECONDS:
                self.last_heartbeat = now
                waited = int(now - self.connected_since)
                # Os campos entre colchetes são diagnóstico: servem para
                # descobrir quais sinais existem durante a fila quando a
                # captura de imagem não está disponível. Se o texto da fila
                # muda a cada aviso, ele é um bom indicador de "ainda vivo".
                self.log.info(
                    "Aguardando entrar há %dmin. Sem limite de tempo: só saio "
                    "daqui se entrar, se aparecer erro na tela ou se o cliente "
                    "cair. [captura=%s | modal=%s | fila=%r]",
                    waited // 60,
                    "sim" if det.capture_ok else "nao",
                    self.memory.modal_open(),
                    self.memory.queue_text(),
                )

            # Aviso na tela (conexão interrompida, erro) detectado pela
            # memória, sem depender de imagem. O flag é compartilhado com
            # caixas de confirmação legítimas, por isso exige persistência.
            if self.memory.modal_open():
                if self.modal_since == 0.0:
                    self.modal_since = now
                elif now - self.modal_since >= MODAL_CONFIRM_SECONDS:
                    self.modal_since = 0.0
                    self.log.warning(
                        "Aviso persistente na tela (flag de modal). Fechando com Ok."
                    )
                    self._handle_conn_interrupted(None)
                    return
            else:
                self.modal_since = 0.0

            if now - self.last_enter_attempt >= self.targeting.espera_do_enter_game(
                    ENTER_RETRY_SECONDS):
                # Se o bot já tentou várias vezes ÀS CEGAS e não conseguiu
                # confirmar a entrada, ele espaça as tentativas. Clicar em Enter
                # Game com o personagem já dentro do jogo o faz andar pelo mapa,
                # e ele não tem como saber que já entrou se não lê a memória nem
                # captura a tela.
                #
                # O contador é zerado sempre que a IMAGEM confirma a tela de
                # seleção (ver o laço principal): ali não há dúvida nenhuma, e o
                # limite não se aplica.
                #
                # E ele não desliga mais o clique para sempre. A versão anterior
                # parava de vez, e uma conta que só tinha tido azar (captura
                # intermitente, clique engolido) ficava horas na tela de seleção.
                # Agora ele passa a tentar de forma espaçada -- raro o bastante
                # para não arrastar o personagem, frequente o bastante para
                # destravar sozinho.
                cego = self.enter_attempts >= MAX_BLIND_ENTER_ATTEMPTS
                if cego and now - self.last_enter_attempt < ESPERA_CEGA_SEGUNDOS:
                    if not self.blind_warned:
                        self.blind_warned = True
                        self.log.error(
                            "Cliquei em Enter Game %s vezes e não consigo CONFIRMAR "
                            "que entrei no mundo. Vou continuar tentando, mas a "
                            "cada %.0f min, para não arrastar o personagem pelo "
                            "mapa caso ele já esteja dentro. Provável causa: não "
                            "estou conseguindo ler a memória do cliente nem "
                            "capturar a tela. Rode 2-DIAGNOSTICO.bat e "
                            "6-TESTE-CAPTURA.bat e me mande a saída.",
                            self.enter_attempts, ESPERA_CEGA_SEGUNDOS / 60,
                        )
                    sleep(2.5)
                    return
                if cego:
                    self.log.warning(
                        "Nova tentativa espaçada de Enter Game (%sª), depois de "
                        "%.0f min sem confirmar a entrada.",
                        self.enter_attempts + 1, ESPERA_CEGA_SEGUNDOS / 60,
                    )
                self.last_enter_attempt = now
                self._try_enter_world(det)
            else:
                sleep(1.0)

    def run(self) -> str:
        missing = self.detector.missing_templates()
        if missing:
            self.log.warning("Templates ausentes em data/templates: %s",
                             ", ".join(missing))
        opcionais = self.detector.optional_missing()
        if opcionais:
            self.log.info(
                "Templates opcionais ausentes (%s). Não impedem nada: há um "
                "caminho alternativo para cada um. Recortá-los só deixa o "
                "reconhecimento imediato.", ", ".join(opcionais),
            )

        self._set_phase(Phase.CREDENTIALS)
        self._esperar_a_primeira_tela()
        self._prazo_das_telas = time.time() + PRE_SERVER_TIMEOUT

        while True:
            self._abort_if_stopped()

            if not self._window_alive():
                raise ClientClosed("a janela do cliente desapareceu durante o login")

            self._quadro_em = time.time()
            det = self.detector.detect()

            # O relógio das telas iniciais só corre enquanto NÃO estamos
            # conectados. Ao conectar, ele é desligado de vez -- é isso que
            # permite esperar a fila pelo tempo que ela levar.
            # O relógio só desliga quando a conta passou DE VERDADE: título
            # com servidor e lista na tela não é "entrou". Ver
            # `Detection.passou_das_telas_iniciais`.
            if det.passou_das_telas_iniciais:
                self._prazo_das_telas = float("inf")
            elif self._prazo_das_telas == float("inf"):
                # Caiu de volta para antes do servidor: religa o relógio.
                self._prazo_das_telas = time.time() + PRE_SERVER_TIMEOUT
                self.connected_since = None
                self.last_heartbeat = 0.0

            # Relógios de UMA aparição da caixa: sem zerar ao sair, a próxima
            # herdava o velho (Cancel do Connecting em 0 s, 136 de 213 vezes).
            if det.screen is not LoginScreen.CONNECTING:
                self.connecting_since = 0.0
            if det.screen is not LoginScreen.AVISO:
                self.aviso_desde, self.avisos_seguidos = 0.0, 0
            # Caixa tratada = servidor RESPONDENDO, não login parado: o relógio
            # da tela de login matava a janela no vaivém (Acquiring IP, 12/10).
            if det.screen in TELAS_DE_AVISO:
                self.login_screen_since = 0.0
                if self._prazo_das_telas != float("inf"):
                    self._prazo_das_telas = time.time() + PRE_SERVER_TIMEOUT

            if time.time() > self._prazo_das_telas:
                raise LoginError(
                    "as telas de login/servidor não avançaram em "
                    f"{PRE_SERVER_TIMEOUT / 60:.0f} minutos. Confira resolução "
                    "1024x768, modo janela e se o bot está como administrador."
                )

            # Avisa uma única vez se a captura não está disponível, para o log
            # explicar por que o bot está operando às cegas.
            if not det.capture_ok and not self._capture_warned:
                self._capture_warned = True
                self.log.warning(
                    "Sem captura de imagem desta janela (PrintWindow devolveu "
                    "quadro vazio). O login vai seguir pelo roteiro, guiado pelo "
                    "título da janela e pela memória."
                )

            if det.server_in_title:
                self._log_once("Tela: %s | servidor: %s", det.screen.value, det.server_in_title)
            else:
                self._log_once("Tela: %s", det.screen.value)

            # 1. Chegou ao destino.
            if det.screen is LoginScreen.IN_WORLD:
                return self._finish()

            # 2. Situações que exigem tratamento específico, se detectadas.
            if det.screen is LoginScreen.LOGIN_BUSY:
                self._handle_login_busy(det.point)
                continue
            if det.screen is LoginScreen.CONN_FAILED:
                self._handle_conn_failed(det.point)
                continue
            if det.screen is LoginScreen.CONNECTING:
                self._handle_connecting(det.point)
                continue
            if det.screen is LoginScreen.LOGIN_ERROR:
                self._handle_login_error(det.point)
                continue
            if det.screen is LoginScreen.CONN_INTERRUPTED:
                self._handle_conn_interrupted(det.point)
                continue
            if det.screen is LoginScreen.SERVER_IP:
                self._handle_acquiring_ip(det.point)
                continue
            if det.screen is LoginScreen.QUEUE:
                self._handle_queue()
                continue
            if det.screen is LoginScreen.AVISO:
                self._handle_aviso_generico(det)
                continue

            # 2b. Aviso NÃO reconhecido travando o login, visto pela memória.
            #
            # Rede de segurança para avisos que ainda não têm template -- e sempre
            # vai aparecer um novo. Só vale antes de conectar: depois disso o
            # tratamento é o de `_advance_phase`, que sabe distinguir fila de
            # desconexão.
            if not det.connected and self._modal_travando_antes_do_servidor():
                continue

            # 3. Telas conhecidas que confirmam a fase esperada.
            if det.screen is LoginScreen.LOGIN_SCREEN:
                # Cronômetro da tela de usuário e senha. Essa tela responde em
                # segundos; se o bot está nela há minutos sem avançar, o cliente
                # travou num estado do qual não sai por clique -- reabrir é mais
                # rápido e mais confiável que insistir.
                agora = time.time()
                if self.login_screen_since == 0.0:
                    self.login_screen_since = agora
                elif agora - self.login_screen_since > LOGIN_SCREEN_MAX_SECONDS:
                    # MATA A JANELA E REABRE. Isto REVERTE a decisão anterior
                    # ("não fecha o jogo, perder a janela custa horas de fila"),
                    # por escolha do usuário em 18/08/2026, com o custo aceito:
                    # se a fila estiver longa, reabrir pode custar horas.
                    #
                    # O que mudou o veredito: recomeçar a sequência na MESMA
                    # janela não tirava o cliente do estado travado -- ele fica
                    # parado na tela de usuário e senha indefinidamente, e a
                    # conta simplesmente não volta. Uma conta parada a noite
                    # inteira custa mais que a fila.
                    #
                    # ESTE É O LIMITE DE TEMPO PARA REABRIR POR TELA PARADA.
                    # A recuperação pré-credenciais da renderização é separada
                    # (`LoginRenderStale`) e tem uma tentativa de recuperação. Aqui o
                    # cronômetro conta apenas na PRIMEIRA tela (usuário
                    # e senha) e é zerado assim que o login avança para a lista
                    # de servidores ou para a seleção de personagem -- ver o
                    # `else` logo abaixo, que faz `login_screen_since = 0.0`.
                    self.log.warning(
                        "Parado na tela de usuário e senha por mais de %.1f "
                        "minutos sem avançar. Fechando o cliente e reabrindo "
                        "para sair do estado parado.",
                        LOGIN_SCREEN_MAX_SECONDS / 60,
                    )
                    kill_client(self.pid)
                    raise ClientClosed(
                        "cliente travado na tela de login; janela encerrada "
                        "para reabrir")
                self.selecao_vista = False
                if self.phase is not Phase.CREDENTIALS:
                    self.log.info("Voltou para a tela de login; refazendo credenciais")
                    self._set_phase(Phase.CREDENTIALS)
            else:
                self.login_screen_since = 0.0

                if det.screen is LoginScreen.SERVER_LIST:
                    # E ZERA O CONTADOR DE ERRO DE CREDENCIAL.
                    #
                    # O servidor SÓ mostra a lista de servidores DEPOIS de
                    # aceitar usuário e senha. Então chegar aqui é PROVA de que
                    # as credenciais estão certas, e qualquer erro de credencial
                    # contado antes disto era instabilidade, não recusa.
                    #
                    # ===============================================
                    # O DEFEITO QUE ISTO CONSERTA, MEDIDO
                    # ===============================================
                    #
                    # Medido em 01/09/2026, uma `LoginSequence` de 796 s na
                    # conta `conta11`, com o jogo no bug de "Conexão
                    # interrompida" que o usuário relatou durar semanas:
                    #
                    #     lista de servidores alcançada (= autenticou) ... 85
                    #     conexão interrompida ........................... 85
                    #     tela de erro de usuário/senha .................... 5
                    #
                    # E a ordem em que cada erro apareceu:
                    #
                    #      5 lista de servidores -> 1 erro de usuário/senha
                    #     13 lista de servidores -> 1 erro de usuário/senha
                    #     17 lista de servidores -> 1 erro de usuário/senha
                    #     11 lista de servidores -> 1 erro de usuário/senha
                    #     39 lista de servidores -> 1 erro de usuário/senha
                    #
                    # Cada erro veio DEPOIS de dezenas de autenticações
                    # bem-sucedidas. A senha estava certa, e o bot concluiu
                    # `BadCredentials` -- que em `supervisor.py` faz
                    # `account.enabled = False` E GRAVA. A conta sai de rotação
                    # com a senha correta, e só volta com intervenção manual.
                    #
                    # Antes deste reset o contador zerava só no `__init__`. Isso
                    # é verdade e estava documentado, mas UMA sequência dura
                    # horas e dezenas de ciclos de login: dentro dela o contador
                    # nunca zerava, mesmo tendo autenticado 85 vezes.
                    #
                    # O LIMITE DE CINCO CONTINUA INTEIRO. Senha realmente errada
                    # nunca alcança a lista de servidores, então nada zera e a
                    # conta é desativada na quinta recusa, como antes -- que é o
                    # comportamento certo, porque cada recusa real é uma
                    # tentativa registrada no servidor.
                    #
                    # FORA DO `if` DA FASE, DE PROPÓSITO: `_do_credentials`
                    # chuta `_set_phase(Phase.SERVER)` logo depois de clicar em
                    # OK, sem prova nenhuma. Se o reset ficasse dentro do
                    # `if self.phase is not Phase.SERVER`, ele seria pulado
                    # exatamente nos ciclos em que o palpite otimista acertou a
                    # fase -- ou seja, quase sempre.
                    self.credential_errors = 0
                    self.selecao_vista = False
                    if self.phase is not Phase.SERVER:
                        self._set_phase(Phase.SERVER)
                elif det.screen is LoginScreen.CHAR_SELECT:
                    if self.phase is not Phase.ENTERING:
                        self._set_phase(Phase.ENTERING)
                    # Só a CHEGADA entra sem esperar; zerar a cada volta clicava
                    # a plaquinha por cima da entrada (PC lento, 07/10/2026).
                    if not self.selecao_vista:
                        self.selecao_vista = True
                        self.last_enter_attempt = 0.0
                    # E ZERA O CONTADOR DE TENTATIVAS ÀS CEGAS.
                    #
                    # Este era o bug do "ficou parado na tela de seleção de
                    # personagem". O limite de 4 tentativas existe para o caso
                    # CEGO -- sem imagem e sem memória, clicar em Enter Game com o
                    # personagem já dentro do jogo o faz andar pelo mapa. Mas aqui
                    # a imagem CONFIRMA que a tela de seleção está aberta: o
                    # personagem definitivamente não está no mundo, e clicar é
                    # exatamente o que tem de ser feito.
                    #
                    # Sem este zeramento, quatro tentativas malsucedidas (captura
                    # intermitente, clique engolido, servidor lento) desligavam o
                    # clique PARA SEMPRE, e a conta ficava olhando os personagens
                    # até alguém perceber.
                    if self.enter_attempts:
                        self.log.info(
                            "Tela de seleção confirmada na imagem; zerando as %s "
                            "tentativas anteriores — aqui clicar é seguro.",
                            self.enter_attempts,
                        )
                    self.enter_attempts = 0
                    self.blind_warned = False

            # 4. Executa a fase. Nunca depende de imagem para avançar.
            self._advance_phase(det)
            self._queue_logged = False

    def close(self) -> None:
        self.memory.close()


__all__ = ["BadCredentials", "ClientClosed", "LoginError", "LoginRenderStale", "LoginSequence", "StopDuringLogin"]
