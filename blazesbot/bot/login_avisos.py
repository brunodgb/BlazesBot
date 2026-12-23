"""Os AVISOS da tela de login e os DESFECHOS do login (as exceções).

DEPENDÊNCIA CRUZADA (saiu do `login.py` em 13/10/2026, sem mudar uma linha de
lógica): o `login.py` estava no teto da catraca de tamanho (1377 de 1377), e
qualquer conserto de login era barrado no portão. Aqui ficam:

  * as exceções que o login levanta -- o `login.py` as REEXPORTA, então quem
    importava `from .login import ClientClosed` segue igual;
  * `AvisosDoLogin`, o mixin com o que o `LoginSequence` faz em cada caixa
    (erro de senha, conexão interrompida, servidor ocupado, Connecting, aviso
    desconhecido, Acquiring IP, modal antes do servidor, falha de conexão, fila).

O mixin não tem estado próprio: usa o do `LoginSequence` (`self._click`,
`self.detector`, `self.coords`, os relógios). Mexer aqui é mexer no login.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable
from pathlib import Path

from ..config import Account
from ..core import espera, login_pelo_lua
from ..core.coords import Coords
from ..core.inputs import jitter, sleep
from ..core.memory import Memory
from ..core.vision import capture_window
from .login_states import (
    CANCEL_OFFSET_CONNECTING,
    CLIQUES_NO_AVISO_SEM_EFEITO,
    ESPERA_CEGA_DEPOIS_DO_OK,
    ESPERA_SERVIDOR_FORA,
    ESPERA_SERVIDOR_FORA_MAX,
    FALHAS_DE_CAPTURA_NA_PRIMEIRA_TELA,
    MAX_CREDENTIAL_ERRORS,
    MODAL_PRE_SERVER_SECONDS,
    OFFSET_DO_BOTAO_DO_AVISO,
    OK_OFFSET_ACQUIRING_IP,
    OK_OFFSET_CONN_INTERRUPTED,
    OK_OFFSET_LOGIN_ERROR,
    PASSO_DA_PRIMEIRA_TELA,
    SEGUNDOS_CONECTANDO,
    SEGUNDOS_DO_AVISO_NA_TELA,
    TETO_DA_PRIMEIRA_TELA,
    TETO_DA_SAIDA_DO_FORMULARIO,
    Detection,
    LoginScreen,
    LoginStateDetector,
    Phase,
)
from .watchdog import kill_client

# Fila: a posição vai ao log no máximo uma vez por este período (o Fausto
# anota a cada 60 s). Não é espera: o laço da fila continua igual.
PERIODO_DA_POSICAO_NA_FILA = 60.0


class LoginError(RuntimeError):
    pass


class LoginRenderStale(LoginError):
    """A tela de login não acompanhou a geometria da janela do cliente."""


class BadCredentials(LoginError):
    """Usuário ou senha rejeitados pelo servidor."""


class ClientClosed(LoginError):
    """O cliente fechou durante o login -- precisa relançar.

    Acontece no aviso "Connection interrupted, please open client again": ao
    clicar em Ok o próprio jogo se encerra.
    """


class StopDuringLogin(LoginError):
    """Parada pedida pelo usuário. NÃO deve encerrar o cliente."""


class AvisosDoLogin:
    """O que o `LoginSequence` faz em cada caixa da tela de login."""

    # O CONTRATO DO MIXIN: o que vem do `LoginSequence` (conferido pela trava de
    # chamada órfã, `tests/test_sem_chamada_orfa.py`).
    account: Account
    coords: Coords
    detector: LoginStateDetector
    memory: Memory
    log: logging.Logger
    pid: int
    phase: Phase
    credential_errors: int
    enter_attempts: int
    blind_warned: bool
    connecting_since: float
    aviso_desde: float
    avisos_seguidos: int
    pre_server_modal_since: float
    server_down_hits: int
    _queue_logged: bool
    _anchored: Callable[..., tuple[int, int]]
    _click: Callable[[tuple[int, int]], None]
    _esperar: Callable[[float], None]
    _log_once: Callable[[str], None]
    _set_phase: Callable[[Phase], None]
    _window_alive: Callable[[], bool]
    tick: Callable[[float], None]

    # -- ações de exceção --------------------------------------------------

    def _esperar_a_primeira_tela(self) -> espera.Desfecho:
        """Captura nova até a tela ser uma conhecida (`TETO_DA_PRIMEIRA_TELA`).

        Sem captura é "não sei": quem chama segue pelo roteiro -- mas só depois
        de `FALHAS_DE_CAPTURA_NA_PRIMEIRA_TELA` seguidas, para uma falha de
        passagem logo depois do título não virar o "campo não confirmado".
        `self` é o `LoginSequence` (o duck-type do `espera.ate`).
        """
        falhas = [0]

        def _conhecida() -> bool | None:
            det = self.detector.detect()
            if not det.capture_ok:
                falhas[0] += 1
                return None if falhas[0] >= FALHAS_DE_CAPTURA_NA_PRIMEIRA_TELA else False
            falhas[0] = 0
            return det.screen is not LoginScreen.UNKNOWN

        desfecho = espera.ate(pergunta=_conhecida, ctx=self,
                              teto=TETO_DA_PRIMEIRA_TELA,
                              passo=PASSO_DA_PRIMEIRA_TELA,
                              o_que="primeira_tela_do_login")
        self.log.info("Primeira tela do login: %s em %.2f s",
                 desfecho.motivo, desfecho.segundos)
        return desfecho

    def _esperar_sair_da_tela(self, tela: LoginScreen, *, teto: float,
                              o_que: str, cego: float | None = None) -> espera.Desfecho:
        """Depois do clique que fecha `tela`: captura nova até ela sumir.

        Era espera cega do tamanho do `teto`. Sem captura, a MESMA espera cega
        de antes (`cego`, que por padrão é o próprio teto): não há o que
        perguntar.
        """
        def _saiu() -> bool | None:
            det = self.detector.detect()
            if not det.capture_ok:
                return None
            return det.screen is not tela

        desfecho = espera.ate(pergunta=_saiu, ctx=self, teto=teto,
                              passo=PASSO_DA_PRIMEIRA_TELA, o_que=o_que)
        if desfecho.motivo == espera.NAO_SEI:
            # Desconta o que já passou perguntando: o total fica o de antes.
            self.tick(max(0.0, (teto if cego is None else cego) - desfecho.segundos))
        return desfecho

    def _esperar_sair_do_formulario(self) -> espera.Desfecho:
        """Depois do OK: captura nova até o formulário de login sumir.

        Era `sleep(1.25)` cego -- sem ele o laço via o formulário ainda na tela
        e refazia as credenciais. Sem captura, a mesma espera de antes
        (`ESPERA_CEGA_DEPOIS_DO_OK`).
        """
        desfecho = self._esperar_sair_da_tela(
            LoginScreen.LOGIN_SCREEN, teto=TETO_DA_SAIDA_DO_FORMULARIO,
            o_que="saida_do_formulario_do_login", cego=ESPERA_CEGA_DEPOIS_DO_OK)
        self.log.info("Formulário do login depois do OK: %s em %.2f s",
                 desfecho.motivo, desfecho.segundos)
        return desfecho

    def _handle_login_error(self, point: tuple[int, int] | None) -> None:
        self.credential_errors += 1
        self.log.warning("Erro de usuário/senha (%s de %s)",
                         self.credential_errors, MAX_CREDENTIAL_ERRORS)
        # O RECORTE DA CAIXA (13/10/2026, item 9): o template é "User name or
        # password error. (12)" a 0,80 e casaria a mesma frase com OUTRO código.
        # Os casos de 13/10 vieram logo depois de uma sessão da mesma conta cair
        # ou ser derrubada (o servidor ainda com ela). O código da caixa diz se é
        # senha errada mesmo ou "conta em uso" -- só lendo o recorte. No máximo
        # `MAX_CREDENTIAL_ERRORS` por sequência: na última a conta é desativada.
        if point is not None:
            arquivo = (Path("logs") / "avisos" / f"{time.strftime('%Y%m%d-%H%M%S')}"
                       f"-{self.account.login}-erro-de-senha.png")
            quadro = capture_window(self.detector.hwnd)    # só a captura, sem detect()
            if quadro is not None and self.detector.guardar_aviso(quadro, point, arquivo):
                self.log.info("Recorte da caixa de erro de senha em %s", arquivo)

        ok_point = self.coords.login_error_close
        if point is not None:
            dx, dy = OK_OFFSET_LOGIN_ERROR
            ok_point = (point[0] + dx, point[1] + dy)
        self._click(ok_point)
        # Pergunta se a caixa sumiu (era `sleep(0.6)` cego, 13/10/2026).
        self._esperar_sair_da_tela(
            LoginScreen.LOGIN_ERROR, teto=0.6, o_que="caixa_do_erro_de_senha")

        # Se não fechou, tenta a coordenada fixa conhecida.
        if self.detector.detect().screen is LoginScreen.LOGIN_ERROR:
            self._click(self.coords.login_error_close)
            self._esperar_sair_da_tela(
                LoginScreen.LOGIN_ERROR, teto=0.6, o_que="caixa_do_erro_de_senha")

        if self.credential_errors >= MAX_CREDENTIAL_ERRORS:
            raise BadCredentials(
                f"o servidor recusou a conta '{self.account.login}' "
                f"{self.credential_errors} vezes. Confira usuário e senha."
            )
        self._set_phase(Phase.CREDENTIALS)

    def _handle_conn_interrupted(self, point: tuple[int, int] | None) -> None:
        """Fecha o aviso de conexão interrompida.

        Dois avisos diferentes usam este caminho:
          "Connection interrupted."                          -> volta ao login
          "Connection interrupted, please open client again." -> FECHA o jogo
        Não é preciso distinguir: clica em Ok e observa o que acontece. Se o
        cliente morreu, levanta ClientClosed e o supervisor relança essa conta.
        """
        self.log.warning("Conexão interrompida; fechando o aviso")

        ok_point = self.coords.confirm_ok
        if point is not None:
            dx, dy = OK_OFFSET_CONN_INTERRUPTED
            ok_point = (point[0] + dx, point[1] + dy)
        self._click(ok_point)
        # Pergunta se a caixa sumiu (era `sleep(1.0)` cego). Cliente que se
        # fecha fica sem captura -> a espera de antes, e a conferência abaixo.
        self._esperar_sair_da_tela(
            LoginScreen.CONN_INTERRUPTED, teto=1.0,
            o_que="caixa_da_conexao_interrompida")

        if not self._window_alive() or not self.memory.alive():
            raise ClientClosed(
                "o cliente foi encerrado pelo aviso de conexão interrompida"
            )

        # Sobreviveu: normalmente o jogo volta para a tela de login.
        self.log.info("Cliente sobreviveu; recomeçando o login")
        # SEM ESPERA, de propósito (usuário, 09/10/2026): "Connection interrupted."
        # no login é o servidor ONLINE barrando a entrada (bug ou anti-fila do
        # ADM) -- quanto mais tentativas e mais rápido, melhor. Reverte a espera
        # de 30 s do achado A12. Ver `docs/decisoes/login-e-relogin.md`.
        self.enter_attempts = 0
        self.blind_warned = False
        self._set_phase(Phase.CREDENTIALS)

    def _handle_login_busy(self, point: tuple[int, int] | None) -> None:
        """Fecha o aviso "Login server is busy now, please try again."

        Não é erro de credencial nem queda: o servidor de login está
        sobrecarregado. A ação certa é fechar e tentar de novo, sem contar como
        senha errada -- contar levaria o bot a desistir de uma conta boa.
        """
        self.log.info("Servidor de login ocupado; fechando o aviso e repetindo")
        ok = self._anchored("login_busy", "ok", self.coords.login_error_close)
        self._click(ok)
        self._esperar_sair_da_tela(          # era `sleep(0.75)` cego
            LoginScreen.LOGIN_BUSY, teto=0.75, o_que="caixa_do_servidor_ocupado")
        self._set_phase(Phase.CREDENTIALS)

    def _handle_connecting(self, point: tuple[int, int] | None) -> None:
        """"Connecting to the server, please wait a moment." — espera COM PRAZO.

        =================================================================
        POR QUE ESTA TELA NÃO É ERRO, MAS PRECISA DE PRAZO
        =================================================================

        Ela é o cliente tentando conectar, e na maior parte das vezes some
        sozinha em segundos -- fechá-la de imediato jogaria fora um login que ia
        dar certo. Mas quando o servidor do jogo trava, ela FICA, e o login para
        ali sem nada no log dizendo por quê: não é erro, não tem botão Ok, e o
        detector antes deste nem tinha um nome para ela.

        Pior: ela marcava **0.787** contra o `state_conn_prefix` (a palavra
        "Connection"), a 0.013 do limiar de 0.80. Numa renderização um pouco
        diferente ela seria classificada como "conexão interrompida" e o bot
        clicaria no deslocamento do botão **Ok** -- e esta caixa tem **Cancel**,
        em outro lugar.

        O prazo é `SEGUNDOS_CONECTANDO` (10 s), número do usuário: "mesmo que
        chegue nessa mensagem (3) pode ainda entrar" -- então não se cancela
        cedo; passou do prazo, Cancel e tenta de novo. O relógio conta UMA aparição da
        caixa -- o `run` o zera quando ela some. Estourado, clica em Cancel e a sequência
        recomeça -- sem matar a janela, que é caro e aqui não é preciso.
        """
        agora = time.time()
        if self.connecting_since == 0.0:
            self.connecting_since = agora
            self._log_once("Conectando ao servidor; aguardando")
            self._esperar(0.5)
            return
        if agora - self.connecting_since <= SEGUNDOS_CONECTANDO:
            self._esperar(0.5)
            return

        self.connecting_since = 0.0
        self.log.warning(
            "Preso em 'Connecting to the server' por mais de %.0f s — o "
            "servidor travou. Clicando em Cancel para recomeçar.",
            SEGUNDOS_CONECTANDO)
        if point is not None:
            dx, dy = CANCEL_OFFSET_CONNECTING
            self._click((point[0] + dx, point[1] + dy))
        self._set_phase(Phase.CREDENTIALS)

    def _handle_aviso_generico(self, det: Detection) -> None:
        """Caixa que nenhum template conhece: fecha pelo botão de baixo (Ok ou
        Cancel, mesmo lugar). Ver `docs/decisoes/login-e-relogin.md`."""
        agora = time.time()
        # "Connection succeed." é passagem: o prazo é o do Connecting, não 1 s.
        aceita = self.detector.conexao_aceita(det.frame, det.point)
        if self.aviso_desde == 0.0:
            self.aviso_desde = agora
            self._log_once("Conexão aceita (Connection succeed); aguardando a "
                           "lista" if aceita else
                           "Aviso não reconhecido na tela; confirmando")
        prazo = SEGUNDOS_CONECTANDO if aceita else SEGUNDOS_DO_AVISO_NA_TELA
        if agora - self.aviso_desde < prazo:
            return
        self.aviso_desde = 0.0
        if self.phase is Phase.ENTERING and self.memory.queue_text():
            self.log.info("Caixa na tela, mas a memória diz FILA: não clico.")
            return

        # TETO: caixa que o clique não fecha é login parado -- reabre o cliente.
        self.avisos_seguidos += 1
        if self.avisos_seguidos > CLIQUES_NO_AVISO_SEM_EFEITO:
            self.log.warning("O aviso não fecha com o clique (%d vezes): fechando "
                             "o cliente para reabrir.", CLIQUES_NO_AVISO_SEM_EFEITO)
            kill_client(self.pid)
            raise ClientClosed("aviso na tela que o clique não fecha")
        arquivo = (Path("logs") / "avisos"
                   / f"{time.strftime('%Y%m%d-%H%M%S')}-{self.account.login}.png")
        guardou = (det.frame is not None and det.point is not None
                   and self.detector.guardar_aviso(det.frame, det.point, arquivo))
        self.log.warning("Aviso não reconhecido na tela; fechando pelo botão da "
                         "caixa.%s", f" Recorte em {arquivo}." if guardou else "")
        if det.point is not None:
            dx, dy = OFFSET_DO_BOTAO_DO_AVISO
            self._click((det.point[0] + dx, det.point[1] + dy))
        self._set_phase(Phase.CREDENTIALS)

    def _handle_acquiring_ip(self, point: tuple[int, int] | None) -> None:
        """Fecha o aviso "Acquiring server IP address." e volta a tentar.

        =================================================================
        O QUE ESTE AVISO SIGNIFICA
        =================================================================

        Os SERVIDORES ESTÃO FORA DO AR. O cliente não conseguiu nem descobrir o
        endereço do servidor, ou seja, não é problema de conta, de senha nem de
        fila -- não há nada errado do nosso lado e não há nada a corrigir.

        A ação certa é clicar em Ok e continuar tentando. Duas coisas que NÃO
        podem acontecer:

          * contar como erro de credencial. Três "erros" e o supervisor
            desistiria de uma conta perfeitamente boa;
          * desistir. Quando os servidores voltam, quem já está tentando entra
            primeiro -- e a fila que vem depois de uma queda é a pior do dia.

        A espera CRESCE entre tentativas (20 s, 40 s, 80 s, até 2 min). Servidor
        fora do ar não volta em dois segundos, e martelar o login a cada volta só
        encheria o log de milhares de linhas iguais -- que é justamente o que
        esconderia o momento em que ele voltou.
        """
        self.server_down_hits += 1
        espera = min(
            ESPERA_SERVIDOR_FORA * (2 ** (self.server_down_hits - 1)),
            ESPERA_SERVIDOR_FORA_MAX,
        )

        ok_point = self.coords.server_ip_ok
        if point is not None:
            dx, dy = OK_OFFSET_ACQUIRING_IP
            ok_point = (point[0] + dx, point[1] + dy)

        self.log.warning(
            "SERVIDORES FORA DO AR (\"Acquiring server IP address\", ocorrência "
            "%s). Não é erro de conta nem senha. Fechando o aviso e tentando de "
            "novo em %.0fs.",
            self.server_down_hits, espera,
        )
        self._click(ok_point)
        sleep(0.6)

        # O aviso pode reaparecer sozinho enquanto os servidores não voltam. Isso
        # é esperado: a próxima volta do laço o fecha de novo. FATIADA (27/09/2026,
        # achado A13): num sleep só, até 60 s com o Parar sem resposta.
        self._esperar(jitter(espera, 0.05))
        self._set_phase(Phase.CREDENTIALS)

    def _modal_travando_antes_do_servidor(self) -> bool:
        """Aviso na tela ANTES de conectar, reconhecido só pela memória.

        =================================================================
        POR QUE ISTO EXISTE, E POR QUE NÃO DEPENDE DE IMAGEM
        =================================================================

        O cliente reaproveita o MESMO quadro de mensagem para vários avisos, e
        cada aviso novo que aparecer vai cair aqui antes de alguém recortar um
        template para ele. Foi o caso do "Acquiring server IP address.": um aviso
        que nunca tinha aparecido, com Ok no mesmo lugar dos outros, e que travava
        o login em silêncio -- o bot ficava preenchendo usuário e senha atrás de
        uma caixa modal que engolia tudo.

        A flag de modal na memória não diz QUAL aviso é, mas diz que existe um. E
        antes de conectar isso já basta para decidir: nas telas de login e de
        servidor não existe caixa de confirmação legítima que o bot queira manter
        aberta. Se há modal e ele persiste, o certo é fechar e repetir.

        A persistência é obrigatória. A flag é compartilhada com caixas legítimas
        de passagem, e fechar na primeira leitura clicaria em cima de coisas que
        se resolvem sozinhas.

        Devolve True se fechou algo.
        """
        agora = time.time()
        if not self.memory.modal_open():
            self.pre_server_modal_since = 0.0
            return False

        if self.pre_server_modal_since == 0.0:
            self.pre_server_modal_since = agora
            return False
        if agora - self.pre_server_modal_since < MODAL_PRE_SERVER_SECONDS:
            return False

        self.pre_server_modal_since = 0.0
        self.log.warning(
            "Há um aviso na tela há mais de %.0fs e ainda não conectei. Não sei "
            "qual é (sem imagem para reconhecer), mas antes do servidor nenhum "
            "aviso deve ficar aberto: clicando no Ok. Se isto se repetir, é "
            "provavelmente \"Acquiring server IP address\" — servidores fora do "
            "ar.",
            MODAL_PRE_SERVER_SECONDS,
        )
        # Os dois pontos são praticamente o mesmo lugar -- é o mesmo quadro de
        # mensagem. Clicar nos dois cobre a variação de poucos pixels entre eles
        # sem custo nenhum: um clique fora de botão na tela de login não faz nada.
        self._click(self.coords.server_ip_ok)
        sleep(0.3)
        self._click(self.coords.login_error_close)
        sleep(0.5)
        self._set_phase(Phase.CREDENTIALS)
        return True

    def _handle_conn_failed(self, point: tuple[int, int] | None) -> None:
        """Fecha o aviso "Connection failed, please try again later."

        Detalhe que importa: esta caixa tem botão **Cancel**, não Ok. Clicar na
        posição do Ok das outras caixas não fecharia nada.
        """
        self.log.warning("Falha de conexão; fechando o aviso e repetindo")
        cancel = self._anchored("conn_failed", "cancel", self.coords.login_error_close)
        self._click(cancel)
        self._esperar_sair_da_tela(          # era `sleep(0.75)` cego
            LoginScreen.CONN_FAILED, teto=0.75, o_que="caixa_da_falha_de_conexao")
        if not self._window_alive() or not self.memory.alive():
            raise ClientClosed("o cliente encerrou após a falha de conexão")
        self._set_phase(Phase.CREDENTIALS)

    def _handle_queue(self) -> None:
        """Na fila, apenas esperar.

        O único botão da tela de fila é o "Cancel" -- clicar em qualquer coisa
        ali só teria como efeito sair da fila. E a fila NÃO conta como falha:
        servidor cheio chega a centenas de posições e pode levar muito tempo.
        """
        # A posição pelo Lua do jogo (07/12/2026): mudou, anota; no máximo uma
        # linha por PERIODO_DA_POSICAO_NA_FILA, porque a fila chega a horas.
        agora = time.time()
        if agora - getattr(self, "_posicao_anotada_em", 0.0) >= PERIODO_DA_POSICAO_NA_FILA:
            try:
                posicao = login_pelo_lua.posicao_na_fila(self.pid, self)
            except (LoginError, ClientClosed):
                raise
            except Exception:  # leitura de log: nunca atrapalha a fila
                posicao = None
            if not self._queue_logged or (posicao and posicao != getattr(self, "_posicao_na_fila", None)):
                self.log.info("Na fila de login%s. Aguardando, sem clicar em nada.",
                              f" (posição {posicao})" if posicao else "")
                self._queue_logged = True
                self._posicao_na_fila, self._posicao_anotada_em = posicao, agora
        self._esperar(jitter(5.0, 0.05))       # fatiada: o Parar vale na fila
