"""Ancoragem visual, validação de campos e geometria da janela de login."""
from __future__ import annotations

import ctypes
import time
from collections.abc import Callable

import numpy as np

from ..core.coords import TEMPLATE_ANCHORS
from ..core.resolucao import tamanhos
from ..core.vision import capture_window
from .login_states import MAX_ANCHOR_DEVIATION

# A RESOLUÇÃO MÍNIMA DO JOGO NO LOGIN (reconstruído em 06/10/2026, pedido do
# usuário). Jogo abaixo de 1024x720 -> o bot aumenta SÓ a janela do jogo até lá;
# acima, nada muda. Nunca mexe no monitor nem no `config.ini`. Cada dimensão
# sobe até o mínimo e nenhuma desce (1280x720 vira 1280x768).
#
# COMO, e por que assim (medido pelo usuário em 05/10/2026, mesma janela):
# `SetWindowPos` de uma vez aumentava a janela mas o jogo seguia desenhando no
# tamanho antigo, "tudo estourado". Arrastar a borda na mão atualiza na hora; o
# que mais se aproxima disso sem mexer no mouse é o ciclo do arrasto --
# WM_ENTERSIZEMOVE, o tamanho em passos pequenos, WM_EXITSIZEMOVE. Mesmo assim o
# jogo só atualiza o desenho no PRIMEIRO redimensionamento de cada processo:
# quando não atualiza, a âncora do login não aparece e o supervisor libera a
# janela e tenta novamente no mesmo cliente (`LoginRenderStale`); o
# redimensionamento só rola no primeiro cliente (`redimensionar`), pois já
# ajustado uma vez o processo mantém o tamanho.
LARGURA_MINIMA_DO_JOGO = 1024
# 720 e não 768 (decisão do usuário, 13/10/2026): é a menor altura em que a
# janela Sell, nascendo no lugar original, mostra os botões Sell/Cancel (print
# 1130x635: cortados). Cada dimensão sobe sozinha até o mínimo.
ALTURA_MINIMA_DO_JOGO = 720
PIXELS_POR_DEGRAU_DO_ARRASTO = 16
DEGRAUS_MAXIMOS_DO_ARRASTO = 32
# A espera entre degraus e o teto das mensagens do arrasto moram em
# `core/janelas.py` (`arrastar_o_cliente`); a confirmação de verdade é a âncora
# do login, que `resolver_alvos` espera logo depois.
# CADÊNCIA entre dois Enter Game numa tela espremida (a tela é consultada a
# cada volta; cada clique num modo): mais
# que o carregamento do mundo, para a entrada ter UM só clique como causa.
# Medido no notebook lento (07/10/2026): seleção ainda na tela 6 s depois do
# clique, "no mundo" 14 s depois. Fora de tela espremida vale ENTER_RETRY_SECONDS.
CADENCIA_DO_ENTER_GAME_ESPREMIDO = 20.0


class LoginTargeting:
    """Controla os alvos da tela sem assumir foco ou coordenadas cegas."""

    def __init__(
        self,
        hwnd: int,
        entrada,
        logger,
        aguardar: Callable[[float], None],
        abortar: Callable[[], None],
        erro: type[Exception],
        janela_fechada: type[Exception],
        erro_renderizacao: type[Exception],
    ) -> None:
        self.hwnd = hwnd
        self.entrada = entrada
        self.log = logger
        self._aguardar = aguardar
        self._abortar = abortar
        self._erro = erro
        self._janela_fechada = janela_fechada
        self._erro_renderizacao = erro_renderizacao
        self._tamanho_cliente: tuple[int, int] | None = None
        # O bot aumentou a janela nesta tentativa: a âncora ganha tempo para
        # aparecer e, se faltar, é renderização velha (reabre o cliente).
        self._area_cliente_ajustada = False
        self.coords = None
        self.detector = None
        self._modo_do_enter_game: bool | None = None
        self._ultimo_enter_game: tuple[float, bool] | None = None

    # -- Enter Game: calibra o modo de clique da janela (`inputs._CLIQUE_REDUZIDO`)

    def espera_do_enter_game(self, padrao: float) -> float:
        """Entre duas tentativas de Enter Game; maior numa tela espremida."""
        if self.entrada.tela_espremida():
            return CADENCIA_DO_ENTER_GAME_ESPREMIDO
        return padrao

    def clicar_enter_game(self, ponto: tuple[int, int], na_selecao: bool) -> None:
        """Clica no Enter Game; numa tela espremida, alterna cru/reduzido.

        O modo vale SÓ para este clique: o da janela (login, plaquinha, o resto)
        não muda até o personagem entrar (`fixar_modo_que_entrou`). A 1ª
        tentativa vai no modo da janela; troca só com a seleção CONFIRMADA na
        imagem (`na_selecao`: o clique anterior não entrou). Carregando ou sem
        imagem, repete o modo -- senão um clique no meio do carregamento seria
        tomado pela causa da entrada (revisão de 07/10/2026). Nenhum é
        perigoso: o desvio é de ~18 px no pé da tela.
        """
        self._abortar()
        modo = None
        if self.entrada.tela_espremida():
            if self._modo_do_enter_game is None:
                self._modo_do_enter_game = self.entrada.clique_reduzido
            elif na_selecao:
                self._modo_do_enter_game = not self._modo_do_enter_game
            modo = self._modo_do_enter_game
            self._ultimo_enter_game = (time.monotonic(), modo)
        self.log.info("Clicando em Enter Game em %s (clique reduzido: %s)",
                      ponto, modo)
        self.entrada.left_click(*ponto, reduzido=modo)

    def fixar_modo_que_entrou(self) -> None:
        """No mundo: o modo do último Enter Game passa a valer para a janela.

        Só se a entrada veio dentro da espera entre tentativas -- aí aquele foi
        o único clique que podia ter causado. Mais tarde que isso, não há como
        saber, e a janela fica como estava (com aviso).
        """
        if self._ultimo_enter_game is None:
            return
        quando, modo = self._ultimo_enter_game
        decorrido = time.monotonic() - quando
        if decorrido > CADENCIA_DO_ENTER_GAME_ESPREMIDO:
            self.log.warning(
                "Entrou no mundo %.0f s depois do último Enter Game: não dá para "
                "saber qual modo de clique entrou; a janela segue no modo %s",
                decorrido, "reduzido" if self.entrada.clique_reduzido else "cru")
            return
        self.entrada.clique_reduzido = modo
        self.log.info("Modo de clique desta janela: %s (o do Enter Game que "
                      "entrou)", "reduzido" if modo else "cru")

    def configurar(self, coords, detector) -> None:
        self.coords = coords
        self.detector = detector

    def garantir_area_cliente_minima(self) -> None:
        """Jogo abaixo de 1024x720: aumenta a JANELA do jogo até o mínimo.

        `client_size()` responde na resolução em que o jogo desenha, mesmo
        quando a tela encolheu o cliente (ver `core/resolucao.py`). Por isso o
        notebook 1366x768 com o jogo em 1024x768 (cliente 1024x749) NÃO entra
        aqui: o jogo já está no mínimo e a captura compensa o esticado. Roda na
        tela de login, depois do carregamento -- o jogo desfazia o tamanho
        quando o ajuste vinha antes de ele terminar de carregar.
        """
        largura, altura = self.entrada.client_size()
        if largura < LARGURA_MINIMA_DO_JOGO or altura < ALTURA_MINIMA_DO_JOGO:
            self._aumentar_a_janela((max(largura, LARGURA_MINIMA_DO_JOGO),
                                     max(altura, ALTURA_MINIMA_DO_JOGO)))
            largura, altura = self.entrada.client_size()
        cliente, _ = tamanhos(self.hwnd)
        if largura >= LARGURA_MINIMA_DO_JOGO and altura < ALTURA_MINIMA_DO_JOGO:
            # Era calado (17/10/2026): 1280x600 num monitor 1366x768 só sobe até
            # 689, e a venda falhou a noite toda sem um aviso sequer.
            self.log.warning(
                "O jogo ficou com %s de altura, abaixo dos %s que a janela de "
                "venda precisa: os botões Sell/Cancel ficam fora da tela. "
                "Recomendado: pelo menos 1024x720 nas opções de vídeo do jogo "
                "(ex.: 1024x768 ou 1280x720)", altura, ALTURA_MINIMA_DO_JOGO)
        if largura >= LARGURA_MINIMA_DO_JOGO:
            self.log.info(
                "Resolução do jogo: %sx%s; cliente da janela: %sx%s%s",
                largura, altura, cliente[0], cliente[1],
                "" if cliente == (largura, altura) else
                " (a tela encolheu a janela: a captura é ampliada)")
            return
        self.log.error(
            "O jogo está em %sx%s mesmo depois de aumentar a janela, abaixo do "
            "mínimo de 1024 de largura. Escolha 1024x720 ou maior nas opções de "
            "vídeo do jogo",
            largura, altura)
        raise self._erro(
            f"resolução do jogo {largura}x{altura} abaixo do mínimo de 1024 de "
            "largura")

    def _aumentar_a_janela(self, alvo: tuple[int, int]) -> None:
        """Leva o CLIENTE da janela do jogo até `alvo`, imitando um arrasto.

        Cabe na área útil do monitor: o que não couber fica no máximo possível
        (a tela de 1366x768 não comporta 768 de altura com moldura). A janela
        só é movida se for preciso para caber. Sem ativar, sem mexer em ordem,
        sem cursor -- e só para a janela que o `Input` confere ser o jogo.
        """
        import win32api
        import win32con
        import win32gui

        if not self.entrada._janela_confiavel():
            return
        esq, topo, dir_, baixo = win32gui.GetWindowRect(self.hwnd)
        _, _, cli_l, cli_a = win32gui.GetClientRect(self.hwnd)
        moldura = ((dir_ - esq) - cli_l, (baixo - topo) - cli_a)
        monitor = win32api.MonitorFromWindow(self.hwnd, win32con.MONITOR_DEFAULTTONEAREST)
        # O MONITOR, e não a área útil (19/10/2026): sem a barra de tarefas o
        # 1366x768 do amigo só chegava a 689 de altura, e a venda precisa de
        # 720. O próprio jogo, configurado em 1280x720 nesse monitor, cria a
        # janela por cima da barra (cliente 720 + título 39 = 759) -- e lá a
        # venda e o time funcionam (log de 19/10 22:00-22:20).
        u_esq, u_topo, u_dir, u_baixo = win32api.GetMonitorInfo(monitor)["Monitor"]
        alvo = (min(alvo[0], u_dir - u_esq - moldura[0]),
                min(alvo[1], u_baixo - u_topo - moldura[1]))
        if alvo[0] <= cli_l and alvo[1] <= cli_a:
            self.log.warning(
                "Jogo em %sx%s e a área útil da tela não comporta mais: janela "
                "mantida", cli_l, cli_a)
            return
        externo = (alvo[0] + moldura[0], alvo[1] + moldura[1])
        x = max(u_esq, min(esq, u_dir - externo[0]))
        y = max(u_topo, min(topo, u_baixo - externo[1]))
        passos = min(DEGRAUS_MAXIMOS_DO_ARRASTO, max(1, -(-max(
            alvo[0] - cli_l, alvo[1] - cli_a) // PIXELS_POR_DEGRAU_DO_ARRASTO)))
        self.log.info(
            "Jogo em %sx%s, abaixo de 1024x720: aumentando SÓ a janela do jogo "
            "para %sx%s em %s passos (área útil %sx%s)",
            cli_l, cli_a, alvo[0], alvo[1], passos, u_dir - u_esq, u_baixo - u_topo)
        from ..core.janelas import arrastar_o_cliente

        arrastar_o_cliente(self.hwnd, x, y, (cli_l, cli_a), alvo, moldura, passos,
                           self._aguardar, self._abortar)
        self._area_cliente_ajustada = True
        _, _, obtido_l, obtido_a = win32gui.GetClientRect(self.hwnd)
        self.log.info("Janela do jogo ajustada: cliente %sx%s (pedido %sx%s)",
                      obtido_l, obtido_a, alvo[0], alvo[1])

    def _contexto_da_janela(
        self, largura: int, altura: int, quadro: np.ndarray | None,
    ) -> str:
        """Coleta geometria e prioridade do HWND sem bloquear o fluxo se falhar."""
        janela = monitor = dpi = "indisponível"
        primeiro_plano = "indisponível"
        try:
            import win32api
            import win32con
            import win32gui

            retangulo = win32gui.GetWindowRect(self.hwnd)
            janela = (f"{retangulo[2] - retangulo[0]}x"
                      f"{retangulo[3] - retangulo[1]}"
                      f"@{retangulo[0]},{retangulo[1]}")
            monitor_handle = win32api.MonitorFromWindow(
                self.hwnd, win32con.MONITOR_DEFAULTTONEAREST)
            retangulo_monitor = win32api.GetMonitorInfo(monitor_handle)["Monitor"]
            monitor = (f"{retangulo_monitor[2] - retangulo_monitor[0]}x"
                       f"{retangulo_monitor[3] - retangulo_monitor[1]}")
            primeiro_plano = str(win32gui.GetForegroundWindow())
        except Exception:
            pass
        try:
            dpi = str(int(ctypes.windll.user32.GetDpiForWindow(self.hwnd)))
        except Exception:
            pass
        dimensoes_quadro = ("indisponível" if quadro is None else
                            f"{quadro.shape[1]}x{quadro.shape[0]}")
        return (
            f"hwnd={self.hwnd}, cliente={largura}x{altura}, "
            f"quadro={dimensoes_quadro}, janela={janela}, monitor={monitor}, "
            f"DPI={dpi}, HWND em primeiro plano={primeiro_plano}"
        )

    def resolver_alvos(self) -> dict[str, tuple[int, int]]:
        """Resolve os alvos da tela com uma única captura validada."""
        largura, altura = self.entrada.client_size()
        quadro = capture_window(self.hwnd)
        self.log.info("Geometria do targeting de login: %s",
                      self._contexto_da_janela(largura, altura, quadro))
        if quadro is None:
            self.log.error(
                "Captura da tela de login indisponível; nenhum input será enviado")
            raise self._erro("captura da tela de login indisponível")
        if quadro.shape[1] != largura or quadro.shape[0] != altura:
            self.log.error(
                "Geometria inconsistente: área cliente %sx%s, quadro %sx%s; "
                "nenhum input será enviado",
                largura, altura, quadro.shape[1], quadro.shape[0])
            raise self._erro("captura e área cliente têm dimensões diferentes")

        entrada = TEMPLATE_ANCHORS.get("login")
        if entrada is None:
            raise self._erro("âncora de login não está configurada")
        template, deslocamentos = entrada
        centro = self.detector.find_button(template, frame=quadro)
        aguardar_renderizacao = (self._area_cliente_ajustada
                                 or (largura, altura) == (1024, 768))
        if centro is None and aguardar_renderizacao:
            self.log.warning(
                "Âncora de login ainda ausente; "
                "aguardando até 5 s pela atualização da renderização interna")
            limite = time.monotonic() + 5.0
            while centro is None and time.monotonic() < limite:
                self._abortar()
                restante = limite - time.monotonic()
                if restante <= 0:
                    break
                self._aguardar(min(0.10, restante))
                quadro = capture_window(self.hwnd)
                if quadro is None:
                    continue
                dimensoes = (quadro.shape[1], quadro.shape[0])
                geometria = self.entrada.client_size()
                if dimensoes != geometria:
                    self.log.error(
                        "Captura mudou durante a espera da renderização: "
                        "cliente=%s, quadro=%s; login cancelado",
                        geometria, dimensoes)
                    raise self._erro(
                        "geometria mudou durante a atualização da renderização")
                centro = self.detector.find_button(template, frame=quadro)

        nomes = ("login_account", "login_password", "login_ok")
        fallback = {
            "login_account": self.coords.login_account,
            "login_password": self.coords.login_password,
            "login_ok": self.coords.login_ok,
        }
        if centro is not None:
            alvos = {
                nome: (centro[0] + deslocamentos[nome][0],
                       centro[1] + deslocamentos[nome][1])
                for nome in nomes
            }
            for nome, ponto in alvos.items():
                if not (0 <= ponto[0] < largura and 0 <= ponto[1] < altura):
                    self.log.error(
                        "Âncora visual de login fora da área cliente: campo=%s, "
                        "ponto=%s, cliente=%sx%s",
                        nome, ponto, largura, altura)
                    raise self._erro(f"alvo visual '{nome}' fora da área cliente")
                calculado = fallback[nome]
                desvio = max(abs(ponto[0] - calculado[0]),
                             abs(ponto[1] - calculado[1]))
                if desvio > MAX_ANCHOR_DEVIATION:
                    self.log.warning(
                        "Âncora visual de '%s' diverge %s px do cálculo (%s); "
                        "usando a âncora validada pelo template (%s)",
                        nome, desvio, calculado, ponto)
                else:
                    self.log.info(
                        "Alvo de login '%s': origem=imagem, ponto=%s, "
                        "cálculo=%s, desvio=%s px",
                        nome, ponto, calculado, desvio)
            self._tamanho_cliente = (largura, altura)
            return alvos

        self.log.error(
            "Âncora visual ausente em cliente %sx%s. "
            "A renderização do jogo pode estar atrasada ou a tela ainda não "
            "estar pronta; sem coordenadas fixas, login abortado antes de "
            "HOME/DELETE",
            largura, altura)
        mensagem = (
            f"âncora visual do login ausente na área cliente {largura}x{altura}")
        if aguardar_renderizacao:
            raise self._erro_renderizacao(mensagem)
        raise self._erro(mensagem)

    def capturar_quadro(self, etapa: str) -> np.ndarray:
        """Captura o cliente e recusa geometrias que invalidem os alvos."""
        quadro = capture_window(self.hwnd)
        if quadro is None:
            self.log.error("Captura indisponível em '%s'", etapa)
            raise self._erro(f"captura indisponível em {etapa}")
        geometria = self.entrada.client_size()
        if (geometria != self._tamanho_cliente
                or self._tamanho_cliente != (quadro.shape[1], quadro.shape[0])):
            self.log.error(
                "Geometria inconsistente em '%s': inicial=%s, cliente=%s, "
                "quadro=%sx%s",
                etapa, self._tamanho_cliente, geometria,
                quadro.shape[1], quadro.shape[0])
            raise self._erro(f"geometria mudou em {etapa}")
        return quadro

    @staticmethod
    def _regiao_do_campo(
        quadro: np.ndarray, ponto: tuple[int, int],
    ) -> np.ndarray | None:
        """Recorta a faixa de texto sem salvar nem registrar pixels."""
        altura, largura = quadro.shape[:2]
        x, y = ponto
        x0, x1 = max(0, x - 180), min(largura, x + 24)
        y0, y1 = max(0, y - 6), min(altura, y + 6)
        if x1 <= x0 or y1 <= y0:
            return None
        return quadro[y0:y1, x0:x1]

    @classmethod
    def campo_mudou(
        cls, antes: np.ndarray, depois: np.ndarray, ponto: tuple[int, int],
    ) -> bool:
        """Detecta atualização do campo por pixels; não lê nem armazena texto."""
        a = cls._regiao_do_campo(antes, ponto)
        b = cls._regiao_do_campo(depois, ponto)
        if a is None or b is None or a.shape != b.shape or a.size == 0:
            return False
        diferenca = np.max(np.abs(a.astype(np.int16) - b.astype(np.int16)), axis=2)
        return float(np.count_nonzero(diferenca > 24)) / diferenca.size >= 0.025

    def aguardar_confirmacao_visual(
        self,
        rotulo: str,
        ponto: tuple[int, int],
        quadro_base: np.ndarray,
        ponto_inalterado: tuple[int, int],
        quadro_inalterado: np.ndarray,
    ) -> bool:
        """Confirma que só a região esperada mudou após a digitação."""
        limite = time.monotonic() + 1.0
        while True:
            self._abortar()
            quadro = capture_window(self.hwnd)
            if quadro is not None:
                geometria = self.entrada.client_size()
                if (geometria != self._tamanho_cliente
                        or self._tamanho_cliente != (
                            quadro.shape[1], quadro.shape[0])):
                    self.log.error(
                        "Geometria mudou durante a confirmação de '%s': "
                        "inicial=%s, cliente=%s, quadro=%sx%s",
                        rotulo, self._tamanho_cliente, geometria,
                        quadro.shape[1], quadro.shape[0])
                    return False
                mudou_alvo = self.campo_mudou(quadro_base, quadro, ponto)
                mudou_outro = self.campo_mudou(
                    quadro_inalterado, quadro, ponto_inalterado)
                if mudou_outro:
                    self.log.error(
                        "Verificação visual falhou para '%s': a região do outro "
                        "campo também mudou; login abortado sem clicar OK",
                        rotulo)
                    return False
                if mudou_alvo:
                    self.log.info(
                        "Verificação visual aprovada para '%s': região esperada "
                        "atualizada e outro campo preservado",
                        rotulo)
                    return True
            restante = limite - time.monotonic()
            if restante <= 0:
                self.log.error(
                    "Verificação visual expirou para '%s'; login abortado "
                    "sem clicar OK",
                    rotulo)
                return False
            self._aguardar(min(0.05, restante))

    def clicar_campo(self, rotulo: str, ponto: tuple[int, int]) -> None:
        """Clica no ponto relativo ao cliente e registra a transição solicitada."""
        atual = self.entrada.client_size()
        if atual != self._tamanho_cliente:
            self.log.error(
                "Área cliente mudou durante login: inicial=%s, atual=%s, "
                "clique em '%s' cancelado",
                self._tamanho_cliente, atual, rotulo)
            raise self._erro("janela redimensionada durante o preenchimento do login")
        self._abortar()
        self.log.info(
            "Solicitando foco do campo '%s' por clique no cliente em %s",
            rotulo, ponto)
        self.entrada.left_click(*ponto)
        self._aguardar(0.10)

    def verificar_geometria(self, etapa: str) -> None:
        atual = self.entrada.client_size()
        if atual != self._tamanho_cliente:
            self.log.error(
                "Área cliente mudou durante login antes de '%s': inicial=%s, "
                "atual=%s; operação cancelada",
                etapa, self._tamanho_cliente, atual)
            raise self._erro("janela redimensionada durante o preenchimento do login")

    def abortar_targeting_inseguro(self, mensagem: str) -> None:
        """Classifica falha visual após ajuste como renderização desatualizada."""
        geometria = self._tamanho_cliente
        if self._area_cliente_ajustada or geometria == (1024, 768):
            self.log.error(
                "Posicionamento visual inconsistente após ajuste da janela: "
                "HWND=%s, cliente=%s; o formulário não será confirmado. "
                "Solicitando reinicialização controlada do cliente",
                self.hwnd, geometria,
                extra={"ia": "ERRO_LOGICA", "dica": (
                    "esperado: o formulário de login no lugar depois de ajustar a "
                    "janela; observado: posicionamento inconsistente. Aparece em "
                    "rajada quando os clientes relogam juntos (renderização atrasada?)")})
            raise self._erro_renderizacao(mensagem)
        raise self._erro(mensagem)
