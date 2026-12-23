"""
Supervisor: o ciclo de vida completo de uma conta.

Este módulo é a peça que os bots de referência NÃO têm. Neles, o auto-login
e o bot de farm são dois programas separados: o bot detecta a queda e apenas
mata o processo, e alguém precisa reabrir o login manualmente.

Aqui é um laço único e fechado:

    abrir client.exe -> PID -> achar janela -> logar
      -> ativar pet -> rodar boss-rush
      -> se cair: matar cliente, backoff, voltar ao começo

A descoberta de PID por diferença (snapshot antes/depois do lançamento) é o
que permite operar várias contas em paralelo sem confundir instâncias.
"""
from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path

import psutil
import win32gui
import win32process

from ..config import (
    CAVE_BC,
    CAVE_CWC,
    CAVE_HH,
    CAVE_HOLLOW,
    CAVE_PCP,
    MODO_FADA_DA_HH,
    Account,
    BotConfig,
)
from ..core import (
    censo_de_mobs,
    espera,
    instrumentacao,
    limpeza_de_timers,
    logmodo,
    patch_do_cliente,
    quedas,
    tab_pelo_jogo,
    teclado_mudo,
    vizinhanca,
    volta_ao_ponto,
)
from ..core import cronometro as cronometro_mod
from ..core.coords import coords_for_window
from ..core.memory import Memory
from ..core.pausa_de_teste import PausaDaConta
from ..core.target_hybrid import TargetHybrid
from ..core.vision import TemplateLibrary
from . import (
    barras_do_time,
    chegada_ao_mundo,
    emprestimo,
    faxina_de_pets,
    guardas_da_sessao,
    mural,
    posicao_da_janela,
    posicao_fixa,
    sentinela,
    sozinho,
)
from .app import ExecutorDeMacro
from .app.sincronia import SincroniaDoTime
from .bc.routine import BossRushRoutine
from .context import BotContext, Disconnected, StopRequested
from .cwc.routine import CwcRoutine, contas_da_cwc
from .damage import montagem as damage_montagem
from .fada import hp_critico
from .fada_livre import montagem as fada_livre_montagem
from .fada_que_segue import selecionador_do_lider
from .hh.routine import HHRoutine
from .hollow import HollowRoutine
from .hollow import time_hollow as papeis_hollow
from .login import (
    BadCredentials,
    ClientClosed,
    LoginError,
    LoginRenderStale,
    LoginSequence,
    StopDuringLogin,
)
from .loot_do_chao import LootDoChao
from .pcp import equipe as equipe_pcp
from .pcp import fada as fada_pcp
from .pcp.routine import PCPRoutine
from .team import InviteAcceptor
from .time_do_app import (
    aceitador_do_seguidor as _aceitador_do_seguidor,
)
from .time_do_app import (
    ancora_do_lider as _ancora_do_lider,
)
from .time_do_app import (
    capturar_a_base_do_app as _capturar_a_base_do_app,
)
from .time_do_app import (
    esperar_o_lider_montar as _esperar_o_lider_montar,
)
from .time_do_app import (
    montar_antes_da_macro as _montar_time_antes_da_macro,
)
from .time_do_app import (
    montar_se_for_a_hora as _montar_time_do_app,
)
from .time_do_app import (
    publicar_a_ancora as _publicar_a_ancora,
)
from .time_do_app import (
    publicar_que_estou_de_pe as _publicar_que_estou_de_pe,
)
from .watchdog import (
    VISUAL_CHECK_SECONDS,
    DcReason,
    Watchdog,
    avaliar_saude,
    backoff_delay,
    client_pids,
    kill_client,
)

StatusCallback = Callable[[str, str], None]  # (login, mensagem)

# Quem é o dono de cada cliente nesta execução. Duas contas disputando a mesma
# janela era a causa de o bot abrir vários clientes ao mesmo tempo.
_PIDS_CLAIMADOS: dict[int, str] = {}
_LOCK_JANELAS = threading.Lock()

# O BOT ABRE O client.exe ELE MESMO (07/10/2026, pedido do usuário), fazendo o
# que o `Client.bat` da pasta do jogo fazia: (1) admin -- o bot já roda como
# admin e o filho herda; (2) `cd` para a pasta do jogo -- vira o diretório de
# trabalho do processo; (3) `start client.exe <argumentos>` -- a mesma linha de
# comando, com o mesmo servidor. Ganho: o PID vem da própria criação, sem
# adivinhar pela diferença de `client_pids()` (outra conta ou um cliente aberto
# à mão no mesmo segundo podia ser adotado), sem janela de cmd/PowerShell e sem
# o `.bat` na pasta. Reserva: `True` volta a lançar o `Client.bat` da pasta.
LANCAR_PELO_CLIENT_BAT = False
LINHA_DE_COMANDO_DO_CLIENTE = "client.exe ur;name=test;ip=54.84.182.198;port=8888"

# Título da janela enquanto o jogo carrega ("Loading..."). Medido em 06/10/2026
# num notebook 1366x768 (amigo do usuário, vídeo + log): 'Game' do processo
# nascer até a tela de login, de 18 a 46 s, e então 'Talisman Online |
# ver.XXXX'. Os 8 s cegos de então mais a âncora de 5 s do login não cobriam
# isso. Medido de novo em 13/10/2026 (PC do usuário): 'Game' desde 0,3 s.
TITULO_DO_JOGO_CARREGANDO = "Game"
# Quanto o cliente pode ficar em 'Game', contado do NASCIMENTO do processo,
# antes de ser fechado e trocado. É TETO, não gasto: sai no instante em que o
# título muda. Valor do usuário (06/10/2026): PC fraco demora mais, e um cliente
# carregando nunca é trocado antes disso.
TETO_DO_CARREGAMENTO_DO_JOGO = 300.0
FATIA_DA_ESPERA_DO_CARREGAMENTO = 0.5


# Teto de uma fatia dentro de `_AnyEvent.wait`. É REDE, não o caminho normal --
# ver o docstring do `wait`. Com o fan-out de `BotManager.stop()` a espera acorda
# no instante do `set()` e esta fatia nunca chega ao fim.
TETO_DA_FATIA_DE_ESPERA = 0.25

# Quanto uma vítima espera pela Fada antes de voltar para a poção.
#
# NÃO É O TEMPO DE UMA CURA -- uma cura leva segundos. É a rede para o caso
# medido em 04/09/2026: Fada VIVA e INCAPAZ (vítima fora do painel do time, cura
# que não pega), em que ela batia, a vítima esperava, e nenhum dos dois tinha
# como sair. Sessenta segundos é muito mais que qualquer cura e muito menos que
# uma noite parado.
TETO_DA_ESPERA_PELA_FADA = 60.0

# Caves despachadas pelo mapa: a rotina nasce na 1ª volta e é reaproveitada.
ROTINAS_DE_GRUPO = {CAVE_PCP: PCPRoutine, CAVE_HOLLOW: HollowRoutine, CAVE_CWC: CwcRoutine}


class _AnyEvent:
    """Visão de "qualquer um destes eventos foi acionado".

    O resto do código só chama `is_set()` e `set()`, então basta imitar essa
    parte da interface de threading.Event. Assim os módulos do bot não precisam
    saber que existem duas formas de parar.
    """

    def __init__(self, *eventos: threading.Event) -> None:
        self._eventos = eventos

    def is_set(self) -> bool:
        return any(e.is_set() for e in self._eventos)

    def set(self) -> None:
        # Aciona o último (o próprio), preservando o global para os outros.
        self._eventos[-1].set()

    def clear(self) -> None:
        for e in self._eventos:
            e.clear()

    def wait(self, timeout: float | None = None) -> bool:
        """Espera até QUALQUER um dos eventos ser acionado.

        =================================================================
        ELE ESPERAVA NO EVENTO ERRADO, E ISSO CUSTAVA CPU EM TODO LUGAR
        =================================================================

        Era `return self._eventos[-1].wait(timeout)` -- só o evento PRÓPRIO.
        Acionar o stop GLOBAL (que é o que o botão Parar faz, em
        `BotManager.stop`) não acordava ninguém: quem estivesse dormindo aqui
        dormia o timeout inteiro.

        A consequência não ficava neste arquivo. O `BotContext.tick()` não podia
        confiar neste `wait`, então cumpria toda espera em FATIAS de 0,025 s de
        `time.sleep`, conferindo a flag entre elas -- 40 acordadas por segundo,
        por conta, o tempo todo. Era o preço de um `wait` que não acorda.

        Duas correções, e as duas precisam existir:

        1. `BotManager.stop()` faz FAN-OUT: além do global, aciona o `own_stop`
           de cada supervisor. A propagação vai no ESCRITOR (parar é raro) e não
           no leitor (esperar é o caminho quente).
        2. Aqui, a espera é fatiada por `TETO_DA_FATIA_DE_ESPERA` como REDE: se
           algum dia alguém acionar o evento global sem passar pelo fan-out -- as
           ferramentas temporárias passam um evento próprio como global --, a
           parada degrada para "notada em até um quarto de segundo" em vez de
           "nunca notada". Rede não é o caminho normal: com o fan-out, o
           `wait` do evento próprio devolve NO INSTANTE do `set()`.
        """
        if self.is_set():
            return True
        proprio = self._eventos[-1]
        if timeout is None:
            while not self.is_set():
                if proprio.wait(TETO_DA_FATIA_DE_ESPERA):
                    return True
            return True
        fim = time.monotonic() + timeout
        while True:
            if self.is_set():
                return True
            restante = fim - time.monotonic()
            if restante <= 0:
                return self.is_set()
            if proprio.wait(min(TETO_DA_FATIA_DE_ESPERA, restante)):
                return True


class AccountSupervisor(threading.Thread):
    """Mantém uma conta rodando indefinidamente, relogando quando cai.

    Um supervisor por conta, cada um em sua thread. Os logins acontecem em
    PARALELO: só o trecho de "lançar o cliente e descobrir o PID novo" é
    serializado, porque a descoberta é feita por diferença entre os PIDs de
    client.exe antes e depois -- se dois lançamentos acontecerem juntos, um
    supervisor pode adotar o processo do outro.
    """

    # Protege apenas lançar + descobrir PID. Tudo o mais roda concorrente.
    _launch_lock = threading.Lock()

    # Desde quando a sessão está no jogo -- o "rodando há" do cartão de queda.
    # Era `stats.started_at`, que só o BC marca: APP, HH e conta online saíam
    # com None (S04-08 da auditoria, 30/09/2026).
    _sessao_desde: float | None = None

    def __init__(
        self,
        config: BotConfig,
        account: Account,
        stop_event: threading.Event | None = None,
        pause_event: threading.Event | None = None,
        on_status: StatusCallback | None = None,
        max_runs: int | None = None,
    ) -> None:
        super().__init__(daemon=True, name=f"supervisor-{account.login}")
        self.config = config
        self.account = account
        # Dois eventos de parada: o GLOBAL, que encerra tudo, e o PRÓPRIO, que
        # encerra só esta conta. O próprio é usado quando a conta é desativada
        # na interface com o bot rodando -- as outras seguem intactas.
        self.global_stop = stop_event or threading.Event()
        self.own_stop = threading.Event()
        self.stop_event = _AnyEvent(self.global_stop, self.own_stop)
        # A pausa global (botão Pausar) OU a pausa de teste SÓ desta conta,
        # que a IA aciona por arquivo no teste ao vivo -- `core/pausa_de_teste`.
        self.pause_event = PausaDaConta(
            pause_event or threading.Event(), account.login)
        self.on_status = on_status
        self.max_runs = max_runs

        self.log = logging.getLogger(f"blazes.{account.login}")
        self.pid: int | None = None
        self.hwnd: int | None = None
        # A CONTA AINDA NÃO ESTÁ EM SESSÃO. Enquanto isto for `True`, o vigia
        # global só reconhece fato do sistema operacional -- ver
        # `sentinela.SO_FATO_DO_SISTEMA_DURANTE_O_LOGIN`.
        self._login_em_curso = True
        self.relogin_count = 0
        # TENTATIVAS DE LOGIN SEGUIDAS QUE FALHARAM. Alimenta o backoff, e o
        # importante é QUANDO ele volta a zero: no login CONCLUÍDO, dentro de
        # `_run_session`.
        #
        # Era uma variável local de `run()`, zerada num `else:` do `try` que
        # NUNCA executava -- o corpo do `try` termina em `return`, então o
        # `else` do `try/except` é inalcançável, e aquele era o único `= 0`
        # depois da inicialização. O contador só crescia pela vida inteira da
        # thread: uma conta que caiu nove vezes numa madrugada passava a esperar
        # os 300 s do teto ANTES DE CADA RELOGIN, para sempre, mesmo com horas
        # de sessão saudável entre uma queda e outra.
        #
        # Como atributo, quem sabe que o login deu certo é quem zera -- e o
        # backoff volta a significar o que ele deveria significar: espaçar
        # tentativas de login que estão FALHANDO, não punir uma conta por ter
        # caído no passado.
        self.tentativas_de_login = 0
        self.total_runs = 0
        self.stats = None
        # A adoção de um cliente "livre" na tela de login só vale na primeira
        # sessão. Depois de uma queda, adotar às cegas faria o supervisor roubar
        # o cliente que outra conta acabou de abrir.
        self._primeira_sessao = True
        # A BASE DO APP É A FOTO DO ARRANQUE PEDIDO PELO USUÁRIO -- não do
        # relogin. Ver `time_do_app.capturar_a_base_do_app`.
        self._base_do_app_capturada = False
        # O nick que a memória leu quando NÃO é o desta conta; a sessão fica
        # online e parada. Ver `guardas_da_sessao.aceitar_o_personagem_lido`.
        self._personagem_errado: str | None = None
        # O freio das 3 mortes seguidas, puxado pelo ciclo da morte do APP. Vale
        # até um novo Iniciar: um relogin não desarma um spot que virou armadilha.
        self._freio_da_morte = False
        # A BOLINHA AMARELA da aba Contas (usuário, 13/10/2026), do lado do
        # supervisor -- o da cave é `ctx.problema`. `_problema`: erro inesperado
        # na sessão, que ele tenta resolver sozinho (piscando); apaga quando o
        # login seguinte conclui. `_bloqueio`: o login que só VOCÊ resolve (senha
        # errada), fixo; vale até a conta ser marcada de novo.
        self._problema: str | None = None
        self._bloqueio: str | None = None
        # O `Disconnected` da sessão foi QUEDA (e não leitura ruim)? Ver
        # `guardas_da_sessao.a_queda_esta_confirmada`.
        self._queda_confirmada = False
        # A contabilidade do teclado mudo do APP é da CONTA: o executor nasce a
        # cada sessão, e o teto de relogins tem de atravessar o relogin.
        self._teclado_mudo_da_conta = teclado_mudo.TecladoMudo()
        # TargetHybrid compartilhado: usado pelo APP em `_rodar_modo_app` e PELA
        # INTERFACE em `summary()`. Um por conta evita abrir dois handles de
        # processo para o mesmo PID.
        self._alvo_hybrid = TargetHybrid(logger=self.log)

    # -- utilidades --------------------------------------------------------

    def request_stop(self, motivo: str = "") -> None:
        """Encerra SOMENTE esta conta, sem tocar nas outras."""
        if motivo:
            self._status("Encerrando: %s", motivo)
        self.own_stop.set()

    def _aplicar_petbug(self) -> None:
        """Esconde os jogadores (F12 preso) -- SÓ CONTA DE CAVE, por conta.

        DESDE 13/10/2026 O PET BUG NATIVO NÃO MORA MAIS AQUI: ele vale para
        TODA conta e só com o personagem confirmado no mundo -- ver
        `chegada_ao_mundo.aplicar_o_pet_bug`. Aqui ficou o F12 e o programa de terceiro
        (desligado), que são de cave. O texto abaixo é o histórico.

        =================================================================
        POR CONTA, E ESSE É O PONTO -- 07/09/2026
        =================================================================

        Isto era um clique no `BlazesBot - PetBug.exe`. Decisão do usuário
        depois de o programa ser lido por dentro:

            *"O ideal é ou usar o 'BlazesBot - PetBug.exe' ou fazer por dentro
            do bot; os 2 ao mesmo tempo não faz sentido (...) ele executa isso
            em TODOS os 'client.exe' SEM DISTINÇÃO, até por isso queria trazer
            para dentro do bot, juntamente com o fato de que, como o bot é meu,
            eu não queria executar algo de terceiro."*

        O programa não sabia distinguir conta: um clique patchava tudo que
        estivesse aberto, inclusive as contas de APP, que o usuário decidiu não
        tocar. Daqui de dentro o alvo é `self.pid` e mais nada -- e quem chega
        aqui já passou pelo `if self.account.farms:` (só BC e HH).

        Duas metades, e as duas vieram da engenharia reversa
        (`docs/decisoes/pet-bug-engenharia-reversa.md`):

          ESCONDER ... `WM_KEYDOWN` da tecla de esconder, sem `WM_KEYUP`;
          PET BUG .... dois `mov` de seis bytes NOPados no `client.exe`.

        NUNCA DERRUBA A SESSÃO: uma conta logada e pronta para farmar não pode
        ser perdida porque um patch não pegou. Falha vira aviso.
        """
        from ..core import esconder_jogadores, petbug
        from ..core.inputs import Input as _Input

        # ESCONDER JOGADORES: a tecla PRESA, e nunca solta -- 07/09/2026.
        #
        # Relato do usuário depois de reabrir o bot: *"não desapareceu com
        # todos, é importante desaparecer com todo mundo assim que começa a
        # executar; realmente é sobre deixar a tecla F12 down sempre clicado,
        # nunca soltar"*.
        #
        # É exatamente o que o patcher faz, e agora o bot faz sozinho -- sem
        # depender de o programa de terceiro ter achado a janela certa. Ver
        # `core/esconder_jogadores.prender_a_tecla`.
        try:
            tecla = getattr(self.account.settings.keys, "hide_players", "")
            if esconder_jogadores.prender_a_tecla(
                    tecla, _Input(self.hwnd).segurar_para_sempre, self.log):
                self.log.info(
                    "Esconder jogadores: tecla %r PRESA (KEYDOWN sem KEYUP) — "
                    "os outros personagens somem e ficam sumidos.", tecla)
        except Exception as exc:
            self.log.warning("Esconder jogadores: não deu para prender a "
                             "tecla (a sessão segue): %s", exc)

        # O PET BUG NATIVO SAIU DAQUI em 13/10/2026 -- ver `chegada_ao_mundo.aplicar_o_pet_bug`.

        # O PROGRAMA DE TERCEIRO É A RESERVA, e está DESLIGADO
        # (`petbug.ATIVADO`). Ele continua aqui porque desligar não é apagar:
        # se o nativo precisar ser desligado um dia, religar este é uma linha.
        try:
            resultado = petbug.aplicar_patch(log=self.log)
        except Exception as exc:
            self.log.warning("PetBug falhou (a sessão segue): %s", exc)
            return
        if resultado.aplicou and resultado.confirmado_no_log:
            self.log.info("PetBug: %s", resultado)
        elif resultado.aplicou:
            self.log.warning("PetBug: %s", resultado)
        else:
            self.log.debug("PetBug: %s", resultado)

    def _contar_relogin(self) -> str:
        """Soma um relogin SÓ se a conta já estava no mundo. Devolve a frase.

        Decisão do usuário (30/09/2026): *"relogin só deve contar a partir do
        momento que já foi feito o login, fechar uma janela que ainda não fez
        login não compensa contabilizar"*. `_login_em_curso` só vira `False`
        quando a conta entrou no mundo. O Histórico de Quedas, desde 13/10/2026,
        mostra o cliente que morreu no login (`_registrar_queda_no_login`, fase
        "LOGIN", sem número de relogin) -- o CONTADOR continua sem contar.
        """
        if getattr(self, "_login_em_curso", False):  # nunca levanta: roda num except
            return "Login ainda não concluído: tento de novo"
        self.relogin_count += 1
        return f"Relogin #{self.relogin_count}"

    def _status(self, message: str, *args: object, erro: bool = False) -> None:
        (self.log.error if erro else self.log.info)(message, *args)
        if self.on_status:
            try:
                self.on_status(self.account.login, message % args if args else message)
            except Exception:
                pass

    def _sleep_interruptible(self, seconds: float) -> None:
        """Espera até `seconds`, acordando se o usuário mandar parar.

        NÃO CONSULTA O VIGIA GLOBAL, e não é esquecimento: as QUATRO chamadas
        de backoff do `run()` estão dentro de blocos `except`, e exceção
        levantada ali sobe para a rede de baixo e ENCERRA a thread da conta --
        aconteceu em 09/09/2026. Também não haveria o que ganhar: no backoff a
        conta não tem cliente (`_release` zerou pid e hwnd). A conta ONLINE E
        OCIOSA é coberta por `ctx.tick()`. Ver `docs/decisoes/login-e-relogin.md`.
        """
        deadline = time.time() + seconds
        while time.time() < deadline:
            if self.stop_event.is_set():
                raise StopRequested()
            time.sleep(0.125)

    # -- identidade da janela ----------------------------------------------

    def puxar_o_freio_da_morte(self) -> None:
        """3 mortes seguidas sem voltar ao ponto: a conta PARA, de verdade.

        Vence a convocação do líder e sai com um novo Iniciar. Achado C6
        (27/09/2026): docs/decisoes/morte-no-app.md, "O freio".
        """
        self._freio_da_morte = True


    def _gravar_personagem(self, nome: str) -> None:
        """Guarda o nick desta conta NO ARQUIVO de configuração.

        Sem esta gravação o nick só existia em memória: bastava fechar o bot para
        a pista se perder, e na volta ele abria um cliente NOVO para uma conta
        que já estava logada -- de volta para a fila de três horas. O nick é o que
        identifica a janela, então ele precisa sobreviver ao fechamento do bot.

        Escreve só quando há novidade: o login acontece muitas vezes por sessão.
        """
        if not self.account.remember_char_name(nome):
            return
        try:
            destino = self.config.save()
        except Exception as exc:
            # Falhar aqui não pode derrubar a sessão: o bot está logado e
            # farmando. O custo é só reconhecer a janela na próxima execução.
            self._status(
                "Personagem '%s' identificado, mas NÃO consegui gravar a configuração: %s. O bot continua normal; na próxima execução ele pode não reconhecer esta janela.",
                nome, exc
            )
            return
        self._status(
            "Personagem '%s' guardado em %s — na próxima execução eu reconheço esta janela sem passar pela fila",
            nome, destino
        )

    def _gravar_grade_da_comida_do_app(self, vence: float) -> None:
        """Grava no `config.json` quando a próxima refeição do pet vence.

        É o gêmeo de `CombatEngine._gravar_grade_da_comida`: MESMO campo, MESMO
        arquivo. O que muda é só quem chama -- aqui é o executor do APP, que não
        conhece `BotConfig` e recebe esta função pronta.

        POR QUE ISTO EXISTE (medido em 27/08/2026): sem ela o APP nascia com o
        relógio da comida em branco a cada reinício, RE-ANCORAVA o vencimento em
        `agora + intervalo` e nunca chegava a vencer -- 12 reinícios em 88
        minutos, zero refeições em 123. Ver `core/pet.py`.

        COMPLEMENTO: engole tudo. Falha ao gravar não pode derrubar a macro; o
        pior desfecho é a grade voltar ao que está no disco.
        """
        try:
            self.account.settings.pet.proxima_comida_em = float(vence)
            self.config.save()
        except Exception as exc:
            self.log.debug("não gravei a grade da comida do pet: %s", exc)

    def _batizar_janela(self, nome: str) -> None:
        """Põe o nick no título da janela.

        O cliente dá o MESMO título a todas as instâncias, então o título é a
        única forma de distinguir as janelas de fora do processo. Manter o título
        igual ao nick também é o que permite reconhecer a conta quando a leitura
        de memória falha.
        """
        if not (self.hwnd and nome):
            return
        try:
            # O DONO TEM DE SER ESTE CLIENTE (S01-06 da auditoria, 30/09/2026):
            # o Windows recicla hwnd, e renomear a janela de outro programa (ou
            # de outro client.exe) é o defeito do texto na janela errada.
            if win32process.GetWindowThreadProcessId(self.hwnd)[1] != self.pid:
                return
            atual = (win32gui.GetWindowText(self.hwnd) or "").strip()
            if atual == nome:
                return
            win32gui.SetWindowText(self.hwnd, nome)
            self.log.debug("janela renomeada de %r para %r", atual, nome)
        except Exception as exc:
            self.log.debug("não consegui renomear a janela: %s", exc)

    # -- lançamento --------------------------------------------------------

    def _launch_client(self) -> int:
        """Abre o client.exe e devolve o PID da nova instância.

        O diretório de trabalho TEM de ser a pasta do jogo: chamar o client.exe
        de outro diretório quebra o cliente (era por isso que se usava o .bat).
        Ver `LANCAR_PELO_CLIENT_BAT`.
        """
        with self._launch_lock:
            if not LANCAR_PELO_CLIENT_BAT:
                return self._abrir_client_exe()
            before = client_pids()
            self._status("Lançando o cliente")
            os.startfile(str(Path(self.config.pasta_do_jogo) / "Client.bat"))

            deadline = time.time() + 25.0
            while time.time() < deadline:
                self._sleep_interruptible(1.0)
                novos = client_pids() - before
                if novos:
                    pid = sorted(novos)[0]
                    # Registra o dono NA HORA. Sem isso, outro supervisor podia
                    # adotar este cliente recém-aberto como "livre na tela de
                    # login" -- e o resultado era uma cascata de clientes.
                    with _LOCK_JANELAS:
                        _PIDS_CLAIMADOS[pid] = self.account.login
                    self._status("Cliente iniciado (PID %s)", pid)
                    return pid
            raise RuntimeError("nenhuma instância nova de client.exe apareceu")

    def _abrir_client_exe(self) -> int:
        """`cd` na pasta do jogo + `start client.exe ...`, sem o `.bat`."""
        pasta = self.config.pasta_do_jogo
        self._status("Lançando o cliente")
        processo, thread, pid, _ = win32process.CreateProcess(
            str(self.config.caminho_do_client_exe()), LINHA_DE_COMANDO_DO_CLIENTE,
            None, None, False, 0, None, pasta, win32process.STARTUPINFO())
        processo.Close()
        thread.Close()
        # Registra o dono NA HORA -- ver o mesmo passo no caminho do `.bat`.
        with _LOCK_JANELAS:
            _PIDS_CLAIMADOS[pid] = self.account.login
        self._status("Cliente iniciado (PID %s)", pid)
        return pid

    def _find_window(self, pid: int, timeout: float = 60.0) -> int:
        """Localiza a janela de nível superior pertencente ao PID."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            self._sleep_interruptible(1.0)
            found: list[int] = []

            def callback(hwnd: int, _extra) -> bool:
                if not win32gui.IsWindowVisible(hwnd):
                    return True
                try:
                    _, window_pid = win32process.GetWindowThreadProcessId(hwnd)
                except Exception:
                    return True
                if window_pid == pid:
                    found.append(hwnd)
                return True

            try:
                win32gui.EnumWindows(callback, None)
            except Exception:
                pass

            if found:
                hwnd = found[0]
                self._status("Janela localizada (hwnd %s)", hwnd)
                return hwnd
        raise RuntimeError(f"janela do PID {pid} não encontrada")

    def _esperar_o_jogo_carregar(self) -> None:
        """Espera o cliente sair do "Loading..." antes do login.

        PERGUNTA AO TÍTULO, não ao relógio: carregando, a janela se chama
        'Game'; na tela de login, 'Talisman Online | ver.XXXX'. Sem isto, num
        PC lento o login começava no meio do "Loading...", a âncora não
        aparecia em 5 s e o supervisor repetia o login sobre um cliente que
        só estava carregando -- em laço (06/10/2026, notebook 1366x768). E o
        `garantir_area_cliente_minima` do login também tem de rodar DEPOIS do
        carregamento (o jogo desfazia o ajuste).

        Enquanto for 'Game', o cliente NÃO é trocado (pedido do usuário): só
        passado `TETO_DO_CARREGAMENTO_DO_JOGO` do nascimento do processo --
        readotar a janela não zera o relógio -- ele é fechado, e a volta
        seguinte abre outro.
        """
        try:
            nascimento = psutil.Process(self.pid).create_time()
        except Exception:
            nascimento = time.time()
        avisou = False
        while True:
            if not win32gui.IsWindow(self.hwnd) or not psutil.pid_exists(self.pid):
                # Janela sumiu com o processo vivo: um cliente sem janela não
                # serve -- fecha, para a próxima volta não deixar dois abertos.
                kill_client(self.pid)
                raise ClientClosed("o cliente fechou durante o carregamento")
            try:
                titulo = (win32gui.GetWindowText(self.hwnd) or "").strip()
            except Exception:
                titulo = ""
            idade = time.time() - nascimento
            # Título vazio ou ilegível é "não sei", e não sei não troca cliente:
            # segue esperando, sob o mesmo teto.
            if titulo and titulo != TITULO_DO_JOGO_CARREGANDO:
                if avisou:
                    self._status("Jogo carregado %.0f s depois de abrir (título %r)",
                                 idade, titulo)
                return
            if idade > TETO_DO_CARREGAMENTO_DO_JOGO:
                self._status(
                    "O jogo ficou %.0f min em %r sem terminar de abrir; fechando o cliente (PID %s) para abrir outro",
                    idade / 60, titulo, self.pid, erro=True)
                kill_client(self.pid)
                raise ClientClosed("o jogo não terminou de abrir no tempo limite")
            if not avisou:
                avisou = True
                self._status("Aguardando o jogo terminar de abrir (título %r); fecho só se passar de %.0f min",
                             titulo, TETO_DO_CARREGAMENTO_DO_JOGO / 60)
            self._sleep_interruptible(FATIA_DA_ESPERA_DO_CARREGAMENTO)

    def _release(self) -> None:
        """Solta as referências SEM tocar no cliente.

        Usado quando o usuário manda parar: o jogo fica aberto exatamente como
        estava, só o bot deixa de agir.

        (A explicação acima estava DEPOIS do primeiro comando, então não era
        docstring nenhuma -- era um literal solto, e `_release.__doc__` valia
        None. Justo no método que o `CLAUDE.md` manda entender antes de mexer em
        janela adotada.)

        =================================================================
        LIBERA O POOL DE GDI, E ESTE É O ÚNICO LUGAR QUE PODE FAZER ISSO
        =================================================================

        `vision._pools` guarda um DC de janela + um bitmap por hwnd, para a
        captura não realocar a cada quadro. Quem liberava era só
        `BotContext.close()`.

        Mas o LOGIN captura a tela antes de existir um `BotContext`
        (`login_states` fotografa para reconhecer a tela). Se o login falhar --
        `LoginError`, `BadCredentials`, exceção qualquer -- o `BotContext` nunca
        é criado, `close()` nunca roda, e o pool daquela janela fica para sempre:
        um DC mais um bitmap de largura x altura x 32bpp (~3 MB a 1024x768) POR
        RELOGIN FALHO.

        Em 24 h com dezenas de relogins isso aproxima o processo do limite de
        10 000 handles GDI -- e quando ele estoura, NENHUMA alocação GDI do
        processo funciona mais, incluindo a janela da interface. É um dos
        caminhos para "a interface travou e o bot continua rodando".

        E tem um segundo efeito, de correção: o Windows RECICLA valores de hwnd.
        Um pool obsoleto deixado no dicionário é devolvido por `get_pool` para a
        janela NOVA que herdou o número, e o `ensure()` dele aprova o cache
        (mesmo tamanho, mesmo modo, bitmap não nulo) -- passando a fazer BitBlt
        do DC de uma janela destruída.

        Fica aqui, e não em `_encerrar_caido`, porque `_release` é chamado em
        TODOS os caminhos de morte de janela (são cinco), e porque tem de ser
        ANTES de `self.hwnd = None` -- perdido o hwnd, não há mais chave.
        """
        if self.pid:
            _PIDS_CLAIMADOS.pop(self.pid, None)
        if self.hwnd:
            try:
                from ..core.vision import release_pool
                release_pool(self.hwnd)
            except Exception:
                # Liberar recurso nunca pode derrubar o encerramento.
                pass
            try:
                # Mesma história, outro dicionário por hwnd: a lição "o leitor de
                # arredores não responde nesta janela" não pode ser herdada por
                # uma janela nova que reciclou o número. (O import apontava para
                # `bc/ui_service` até 27/09/2026 -- a função subiu para
                # `ui_do_jogo` em 02/09 e o ImportError era engolido aqui.)
                from .ui_do_jogo import esquecer_janela
                esquecer_janela(self.hwnd)
            except Exception:
                pass
        # O ID PUBLICADO MORRE COM A SESSÃO. `mural._IDS` é dicionário de
        # módulo e sobrevive ao relogin; o id da entidade, não. Ver
        # `mural.esquecer_id`: id velho faz a Fada recusar a vítima certa.
        try:
            mural.esquecer_id(self.account.login)
        except Exception:
            pass
        # O ANÚNCIO DO VIGIA MORRE JUNTO COM O CONTROLE DA JANELA.
        #
        # AQUI e não em cada caminho de recuperação, porque `_release` é o ponto
        # por onde TODOS eles passam (são cinco). Um anúncio que sobrevive é
        # veneno: ele derruba a sessão SEGUINTE no primeiro `tick`, antes mesmo
        # de ela ter janela -- relogin em laço, o defeito com o sinal invertido.
        #
        # Foi por faltar isto que a queda tratada pelo LOGIN (`ClientClosed`,
        # que o `login._handle_conn_interrupted` levanta) deixava o anúncio de
        # pé: o caminho do `ClientClosed` não passava por `sentinela.limpar`.
        try:
            sentinela.limpar(self.account.login)
        except Exception:
            pass
        self.pid = None
        self.hwnd = None
        # Limpeza cíclica: descarrega referências residuais de pools e buffers
        try:
            import gc
            gc.collect(1)
        except Exception:
            pass

    # -- reaproveitar janelas já abertas ------------------------------------

    def _janelas_de(self, pid: int) -> list[int]:
        janelas: list[int] = []

        def callback(handle, _extra):
            if not win32gui.IsWindowVisible(handle):
                return True
            try:
                _, dono = win32process.GetWindowThreadProcessId(handle)
            except Exception:
                return True
            if dono == pid:
                janelas.append(handle)
            return True

        try:
            win32gui.EnumWindows(callback, None)
        except Exception:
            pass
        return janelas

    def _titulos_esperados(self) -> set[str]:
        """Títulos de janela que pertencem a esta conta.

        O nick é o título que o bot usa hoje. As variantes com o LOGIN existem
        para janelas batizadas por versões anteriores (e pelo caminho em que a
        memória não abriu na hora do login): reconhecê-las evita abrir um cliente
        novo só porque o bot mudou de critério entre uma execução e outra.
        """
        nomes = {self.account.login, f"{self.account.login} [BlazesBot]"}
        if self.account.last_char_name:
            nomes.add(self.account.last_char_name)
            nomes.add(f"{self.account.last_char_name} [BlazesBot]")
        return {n for n in nomes if n}

    # -- pino da janela (hwnd, pid) -----------------------------------------

    @staticmethod
    def _titulo_do_jogo_e(titulo: str, esperados: set[str]) -> bool:
        """Se o título parece ser de uma janela deste jogo / desta conta.

        O cliente com título genérico (sem nick, ainda no meio do login) começa
        com "Talisman Online". Os títulos que o bot grava ao batizar a janela
        (nick ou login, com ou sem "[BlazesBot]") vêm no conjunto `esperados`.
        Os dois contam na validação do pino: a janela pode estar em qualquer um
        dos estados e ainda assim ser a nossa.
        """
        titulo = (titulo or "").strip()
        return titulo.startswith("Talisman Online") or titulo in esperados

    def _validar_hwnd_salvo(self) -> int | None:
        """Valida o pino salvo (hwnd, pid) e devolve o PID confirmado, ou None.

        O Windows RECICLA valores de hwnd: quando a janela do jogo fecha, o
        número pode ser herdado por outro aplicativo. Então o pino só vale se
        TODAS as checagens passarem:

          1. a janela ainda existe — `IsWindow`, que aceita minimizada
             (diferente de `IsWindowVisible`; o bot minimiza os clientes);
          2. o hwnd pertence ao MESMO pid que salvamos (pega hwnd reciclado);
          3. esse pid é um cliente do jogo vivo, na lista `client_pids()`;
          4. o título parece ser deste jogo (ou foi batizado por nós) -- ou é o
             'Game' do "Loading...": cliente carregando é NOSSO e não se troca
             (pedido do usuário, 06/10/2026).

        Qualquer falha = janela morta/reciclada: quem chama apaga o pino.
        """
        hwnd = int(self.account.last_hwnd or 0)
        pid = int(self.account.last_pid or 0)
        if hwnd <= 0 or pid <= 0:
            return None
        if not win32gui.IsWindow(hwnd):
            return None
        try:
            _, dono = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            return None
        if dono != pid or pid not in client_pids():
            return None
        try:
            titulo = (win32gui.GetWindowText(hwnd) or "").strip()
        except Exception:
            return None
        if (titulo != TITULO_DO_JOGO_CARREGANDO
                and not self._titulo_do_jogo_e(titulo, self._titulos_esperados())):
            return None
        return pid

    def _fechar_o_cliente_descartado(self) -> None:
        """Fecha o cliente do pino recusado: o bot vai abrir outro no lugar.

        Pedido do usuário (06/10/2026): a conta nunca fica com uma janela
        esquecida aberta enquanto o bot usa outra. Medido no mesmo dia: o pino
        recusava a janela ainda no "Loading..." (título 'Game'), o bot abria
        um segundo cliente e o primeiro ficava órfão. 'Game' agora é aceito
        pelo pino (carregando não se troca); o que chega aqui é o resto.

        Só fecha com a identidade CONFIRMADA -- o hwnd do pino existe, é do PID
        do pino, esse PID é um client.exe e não é de outra conta -- e sem
        personagem na memória: janela LOGADA não se fecha aqui (pode ter sido
        logada à mão). hwnd reciclado não passa da primeira checagem.
        """
        hwnd = int(self.account.last_hwnd or 0)
        pid = int(self.account.last_pid or 0)
        if hwnd <= 0 or pid <= 0 or not win32gui.IsWindow(hwnd):
            return
        try:
            _, dono = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            return
        if dono != pid or pid not in client_pids():
            return
        if _PIDS_CLAIMADOS.get(pid, self.account.login) != self.account.login:
            return
        if self._personagem_de(pid):
            return
        if kill_client(pid):
            self._status("Cliente PID %s desta conta fechado: ele não vai ser reaproveitado e outro será aberto no lugar",
                         pid)

    def _gravar_janela(self, hwnd: int, pid: int) -> None:
        """Guarda o pino (hwnd, pid) desta conta e persiste só se mudou.

        Falhar aqui não pode derrubar a sessão: o custo é só reconhecer a
        janela com menos certeza na próxima execução.
        """
        if not self.account.remember_window(hwnd, pid):
            return
        try:
            self.config.save()
        except Exception as exc:
            self._status(
                "Não consegui gravar o pino da janela (hwnd %s): %s", hwnd, exc
            )

    def _esquecer_janela(self) -> bool:
        """Apaga o pino salvo (hwnd, pid) e persiste se havia algo a apagar."""
        if not self.account.forget_window():
            return False
        try:
            self.config.save()
        except Exception as exc:
            self._status("Não consegui apagar o pino da janela: %s", exc)
        return True

    @staticmethod
    def _personagem_de(pid: int) -> str | None:
        """Nome do personagem logado num cliente, lido da memória.

        É a forma mais confiável de saber QUEM é cada janela: não depende de o
        bot ter renomeado a janela antes, nem de a configuração já ter o nome
        guardado. Devolve None se o cliente não estiver no mundo.
        """
        try:
            memoria = Memory(pid)
        except Exception:
            return None
        try:
            if not memoria.critical_ok():
                return None
            return memoria.char_name()
        except Exception:
            return None
        finally:
            memoria.close()

    @staticmethod
    def _na_tela_de_login(titulo: str) -> bool:
        """Título sem nome de servidor = ainda não entrou em servidor nenhum."""
        if not titulo.startswith("Talisman Online") or "|" not in titulo:
            return False
        partes = [x.strip() for x in titulo.split("|")]
        return len(partes) < 3 or partes[1].lower().startswith("ver.")

    def _adotar_janela_existente(
        self,
    ) -> tuple[int, int, bool, str | None] | None:
        """Procura uma janela já aberta que pertença a esta conta.

        Reaproveitar não é conveniência: com fila de três horas, fechar e reabrir
        um cliente para trocar de versão do bot custa uma tarde.

        A identificação segue esta ordem, da mais forte para a mais fraca:

          0. PINO SALVO (hwnd, pid) da última janela desta conta. É a ÚNICA que
             identifica a janela no MEIO do login, sem nick na memória e com
             título genérico. Como o hwnd pode ser reciclado pelo Windows, o
             par é validado antes (ver `_validar_hwnd_salvo`); se a janela não
             corresponder mais, o pino é apagado aqui. Roda em QUALQUER sessão,
             ignorando `_primeira_sessao` -- a identificação é precisa, então
             não há risco de roubar a janela recém-aberta de outra conta.
          1. NICK DO PERSONAGEM lido da memória, comparado com o nick guardado na
             conta. É impossível confundir contas -- e é por isso que o nick é
             gravado no config.json a cada login.
          2. Título da janela -- o bot renomeia ao logar, então uma janela nossa
             de execução anterior se identifica sozinha. Vale também para janelas
             batizadas com o login por versões antigas; nesse caso o nick lido da
             memória é aproveitado para preencher o que faltava na configuração.
          3. Cliente parado na TELA DE LOGIN, e só na PRIMEIRA sessão deste
             supervisor. Aí não há personagem para confundir. Restringir à
             primeira sessão evita que, depois de uma queda, o supervisor roube
             o cliente recém-aberto de outra conta.

        Devolve (pid, hwnd, ja_logado, personagem_na_memoria) ou None.
        """
        esperados = self._titulos_esperados()
        alvo_personagem = (self.account.last_char_name or "").strip().lower()
        candidatos_login: list[tuple[int, int]] = []

        with _LOCK_JANELAS:
            # 0. PINO SALVO (hwnd, pid) — a âncora mais forte e a ÚNICA que
            #    identifica a janela no MEIO do login (sem nick legível e com
            #    título genérico). Roda em qualquer sessão, sem a restrição de
            #    `_primeira_sessao`: é o hwnd EXATO desta conta, então não há
            #    risco de roubar o cliente recém-aberto de outra. Conta com
            #    pino salvo também não cai no caminho genérico "cliente livre
            #    na tela de login" — ou usa o pino, ou abre janela própria.
            tem_pino = bool(self.account.last_hwnd and self.account.last_pid)
            pid_salvo = self._validar_hwnd_salvo() if tem_pino else None
            if tem_pino and pid_salvo is None:
                # O pino existia mas não resistiu à validação: janela fechada
                # ou hwnd reciclado pelo Windows. Apaga para não reconhecer
                # uma janela que não é mais a nossa.
                self._status(
                    "Pino de janela salvo, mas a janela não corresponde mais "
                    "(fechada ou hwnd reciclado) — apagando o pino"
                )
                self._fechar_o_cliente_descartado()
                if self._esquecer_janela():
                    self._status("pino de janela apagado")
            elif pid_salvo is not None:
                hwnd_salvo = int(self.account.last_hwnd or 0)
                dono = _PIDS_CLAIMADOS.get(pid_salvo)
                if dono and dono != self.account.login:
                    # Mesmo pino em duas contas (erro de config): quem chegou
                    # primeiro fica com a janela. Perdemos a disputa — apaga o
                    # pino e deixa o fluxo abrir uma janela NOVA para nós, em
                    # vez de duas contas controlando o mesmo cliente.
                    self._status(
                        "O cliente (PID %s) já é de '%s'. O pino desta conta apontava para ele; apagando o pino para abrir uma janela própria.",
                        pid_salvo, dono
                    )
                    if self._esquecer_janela():
                        self._status("pino de janela apagado")
                else:
                    personagem = self._personagem_de(pid_salvo)
                    alvo = (self.account.last_char_name or "").strip().lower()
                    if personagem and alvo and personagem.strip().lower() != alvo:
                        # A memória diz que é OUTRO personagem. Não roubar a
                        # janela (pode ter sido logada à mão com outra conta):
                        # apaga o pino e cai no fluxo normal por nick/título.
                        self._status(
                            "Janela do pino está logada como '%s', não como '%s' — não é desta conta; apagando o pino",
                            personagem, self.account.last_char_name
                        )
                        if self._esquecer_janela():
                            self._status("pino de janela apagado")
                    else:
                        _PIDS_CLAIMADOS[pid_salvo] = self.account.login
                        if personagem:
                            self._status(
                                "Reconheci a janela desta conta pelo pino (PID %s, hwnd %s) logada como '%s' — assumindo sem passar pela fila",
                                pid_salvo, hwnd_salvo, personagem
                            )
                            return pid_salvo, hwnd_salvo, True, personagem
                        self._status(
                            "Reconheci a janela desta conta pelo pino (PID %s) no meio do login — assumindo",
                            pid_salvo
                        )
                        return pid_salvo, hwnd_salvo, False, None

            abertos = sorted(client_pids())
            self._status(
                "clientes abertos: %s | já reivindicados: %s | títulos que reconheço: %s",
                abertos or 'nenhum', dict(_PIDS_CLAIMADOS) or 'nenhum', sorted(esperados)
            )
            for pid in abertos:
                if pid in _PIDS_CLAIMADOS:
                    self._status(
                        "  PID %s: já é de '%s', pulando", pid, _PIDS_CLAIMADOS[pid]
                    )
                    continue
                janelas = self._janelas_de(pid)
                if not janelas:
                    self._status("  PID %s: sem janela visível, pulando", pid)
                    continue
                hwnd = janelas[0]
                titulo = (win32gui.GetWindowText(hwnd) or "").strip()

                # 1. Nome do personagem na memória.
                personagem = self._personagem_de(pid)
                self._status(
                    "  PID %s: título=%r | personagem na memória=%r | tela de login=%s",
                    pid, titulo, personagem, self._na_tela_de_login(titulo)
                )
                if personagem and alvo_personagem:
                    if personagem.strip().lower() == alvo_personagem:
                        _PIDS_CLAIMADOS[pid] = self.account.login
                        self._status(
                            "Reconheci '%s' pela memória no PID %s — assumindo sem passar pela fila",
                            personagem, pid
                        )
                        return pid, hwnd, True, personagem

                # 2. Título da janela.
                if titulo in esperados:
                    _PIDS_CLAIMADOS[pid] = self.account.login
                    self._status(
                        "Reconheci a janela '%s' (PID %s) — assumindo sem passar pela fila",
                        titulo, pid
                    )
                    return pid, hwnd, True, personagem

                # 3. Guarda para o caso de nenhuma correspondência direta.
                #    Só entra em jogo se a opção estiver ligada E for a primeira
                #    sessão -- adotar cliente alheio depois de uma queda era o
                #    que fazia o bot roubar a janela recém-aberta de outra conta.
                if (self.config.reuse_login_screen_clients
                        and self._primeira_sessao
                        and self._na_tela_de_login(titulo)):
                    candidatos_login.append((pid, hwnd))

            if not candidatos_login:
                aviso = "nenhuma janela reconhecida para esta conta"
                if not self.config.reuse_login_screen_clients:
                    aviso = ("nenhuma janela reconhecida para esta conta (aproveitar cliente livre "
                             "na tela de login está DESLIGADO — vou abrir uma janela nova)")
                elif not self._primeira_sessao:
                    aviso = ("nenhuma janela reconhecida para esta conta "
                             "(aproveitar cliente livre só vale na 1ª sessão)")
                self._status(aviso)
            if candidatos_login:
                pid, hwnd = candidatos_login[0]
                _PIDS_CLAIMADOS[pid] = self.account.login
                self._status(
                    "Aproveitando um cliente parado na tela de login (PID %s)", pid
                )
                return pid, hwnd, False, None

        return None

    def _teardown(self) -> None:
        """Solta o controle. NUNCA fecha o jogo.

        A regra geral do bot é não encerrar o cliente. O motivo é prático e pesa
        mais que qualquer conveniência: a fila de login passa de três horas em dia
        cheio, então fechar um cliente que está logado ou na fila custa uma tarde.
        Se algo der errado, é melhor o bot avisar e tentar de novo na mesma janela.

        As exceções de encerramento são a desconexão confirmada (inclusive a
        conta do APP sozinha no spot, `bot/sozinho.py`) e o cliente
        não logado que o bot vai trocar por outro
        (`_fechar_o_cliente_descartado`). A renderização desatualizada
        (`LoginRenderStale`) NÃO encerra o cliente: o ajuste de tamanho basta
        uma única vez por processo, que é feito no primeiro login; nas
        subsequentes o cliente é preservado e o backoff recomeça sobre a
        mesma janela.
        """
        if self.pid:
            self._status("Soltando o controle (o jogo continua aberto)")
        self._release()

    def _encerrar_caido(self, motivo: str) -> None:
        """Encerra o cliente DESTA conta porque a sessão dele morreu.

        =================================================================
        ENCERRAMENTO POR QUEDA DURANTE UMA SESSÃO ATIVA
        =================================================================

        Uma janela que caiu não volta sozinha. Com o aviso "Connection
        interrupted" na tela, o cliente está morto mesmo que o processo continue
        vivo: não há sessão, não há personagem, e clicar em Ok encerra o jogo de
        qualquer forma. Manter essa janela aberta não preserva nada -- ela não
        está na fila, não está logada, e ainda impede o supervisor de abrir uma
        nova.

        O que a regra "nunca fechar o cliente" protege é a janela LOGADA ou NA
        FILA, que custa horas para recuperar. Uma janela caída não é nem uma nem
        outra.

        A recuperação de renderização antes das credenciais não encerra o
        cliente — o ajuste de tamanho basta uma vez por processo. Este método
        continua reservado à queda confirmada de uma sessão ativa. Só esta
        conta é afetada: o encerramento é pelo PID dela, nunca por uma varreda
        de client.exe.
        """
        pid = self.pid
        if not pid:
            if self._esquecer_janela():
                self._status("pino de janela apagado")
            self._release()
            return
        self._status(
            "%s — encerrando SOMENTE o cliente desta conta (PID %s) para poder abrir uma janela nova. As outras contas não são tocadas.",
            motivo, pid
        )
        if kill_client(pid):
            self._status("cliente PID %s encerrado", pid)
        else:
            self._status(
                "não consegui encerrar o PID %s. A próxima tentativa vai reaproveitar a janela se ela ainda existir.",
                pid
            )
        # O cliente foi morto: o pino dele deixou de valer. Apagar agora evita
        # reconhecer, na próxima run, uma janela morta — ou reciclada pelo
        # Windows para outro aplicativo.
        if self._esquecer_janela():
            self._status("pino de janela apagado (cliente encerrado)")
        self._release()

    # -- sessão ------------------------------------------------------------

    def _run_session(self) -> None:
        """Uma sessão: obter uma janela, logar se preciso, e operar."""
        # ABRIR JANELA E LOGAR SÃO TELAS DO LOGIN, e nelas quem lê a tela é o
        # `LoginDetector`, não o vigia global. Ver
        # `sentinela.SO_FATO_DO_SISTEMA_DURANTE_O_LOGIN`.
        self._login_em_curso = True
        self._personagem_errado = None        # cada sessão confere de novo
        self._queda_confirmada = False        # ver `guardas_da_sessao.a_queda_esta_confirmada`
        self._status("procurando uma janela do jogo para esta conta")
        ja_logado = False
        personagem_adotado: str | None = None
        # O ajuste de tamanho (`garantir_area_cliente_minima`) só funciona na
        # primeira chamada por processo — o renderizador do jogo atualiza o
        # framebuffer apenas no primeiro `SetWindowPos`. Nas demais, a janela
        # volta a atualizar sozinha. Por isso o redimensionamento é feito SÓ
        # quando lançamos um cliente novo, nunca ao readotar ou reutilizar.
        redimensionar = False
        adotada = self._adotar_janela_existente()
        if adotada is not None:
            self.pid, self.hwnd, ja_logado, personagem_adotado = adotada
        else:
            # Trava contra abrir mais de um cliente para a mesma conta: se ainda
            # há um processo vivo registrado para nós, ele é reaproveitado.
            if self.pid and psutil.pid_exists(self.pid):
                self._status("reusando o cliente já aberto (PID %s)", self.pid)
                self.hwnd = self._find_window(self.pid)
            else:
                self._status(
                    "nenhuma janela reconhecida para esta conta — vou abrir uma"
                )
                redimensionar = True
                self.pid = self._launch_client()
                try:
                    self.hwnd = self._find_window(self.pid)
                except RuntimeError:
                    # Cliente que acabamos de abrir e nunca mostrou janela não
                    # serve -- fecha, para a volta seguinte não deixar dois.
                    kill_client(self.pid)
                    raise
                # Pino JÁ, antes de qualquer espera: Parar no meio do
                # carregamento não pode deixar um cliente sem dono.
                self._gravar_janela(self.hwnd, self.pid)
                # Sem espera cega aqui (eram 8 s, 13/10/2026): o título 'Game'
                # já vale desde 0,3 s depois de abrir, e quem espera é o
                # `_esperar_o_jogo_carregar` logo abaixo, mais a primeira tela
                # do `LoginSequence` (`TETO_DA_PRIMEIRA_TELA`).
        # Guarda o pino (hwnd, pid) desta janela, nos TRÊS caminhos de aquisição
        # (adotou existente, reutilizou o cliente aberto, ou lançou um novo).
        # Persistir agora é o que permite reconhecer a MESMA janela lá na
        # frente — inclusive no meio do login — depois de o bot ser fechado.
        if self.hwnd and self.pid:
            self._gravar_janela(self.hwnd, self.pid)
        # Depois do pino, de propósito: Parar no meio do "Loading..." deixa o
        # pino gravado, e a próxima execução readota a janela e continua
        # esperando. Vale para TODO cliente não logado (recém-aberto, reusado
        # ou readotado pelo pino); quem já saiu de 'Game' passa direto.
        if not ja_logado:
            self._esperar_o_jogo_carregar()
        # O LUGAR SALVO DA JANELA (botão "Salvar posições"), depois do
        # carregamento -- o jogo ainda mexe na janela enquanto carrega.
        posicao_da_janela.restaurar(self.hwnd, self.account.janela_x,
                                    self.account.janela_y)

        self._primeira_sessao = False

        if ja_logado:
            # O que a MEMÓRIA diz vale mais que o nick guardado: se o personagem
            # desta conta mudou, é ele que está no mundo agora. Gravar aqui
            # também é o que preenche a configuração de quem só tinha o título
            # antigo (batizado com o login) para se identificar.
            char_name = (personagem_adotado
                         or self.account.last_char_name
                         or self.account.login)
            # ...desde que seja O PERSONAGEM DESTA CONTA: a adoção (pino ou
            # título) também entrega janela em outro personagem da conta, e
            # gravar aqui repetia o C4 depois de um Parar->Iniciar.
            if personagem_adotado:
                guardas_da_sessao.aceitar_o_personagem_lido(self, personagem_adotado, renomear=True)
            self._status("Janela já logada como '%s'; pulando o login", char_name)
        else:
            login = LoginSequence(
                self.config, self.pid, self.hwnd, self.account,
                self.log,
                stop_check=self.stop_event.is_set,
                pause_check=self.pause_event.is_set,
                redimensionar=redimensionar,
            )
            try:
                char_name = login.run()
                nome_confirmado = login.char_confirmado
            finally:
                login.close()
            # Só grava o que veio da MEMÓRIA. Se o nome foi deduzido (login da
            # conta, porque a memória não abriu ainda), gravar sobrescreveria o
            # nick bom por um palpite -- e o palpite não reconhece janela nenhuma.
            # E só se for O PERSONAGEM DESTA CONTA (`guardas_da_sessao.aceitar_o_personagem_lido`).
            if nome_confirmado:
                guardas_da_sessao.aceitar_o_personagem_lido(self, char_name)

        # LOGIN CONCLUÍDO -- os dois caminhos acima chegam aqui, tanto a janela
        # adotada já logada quanto a sequência de login inteira. É o único sinal
        # honesto de que o backoff cumpriu o papel dele, então é aqui que ele
        # volta a zero. Ver `self.tentativas_de_login` no `__init__`.
        self.tentativas_de_login = 0
        self._problema = None   # de volta ao mundo: o erro da sessão passou
        # VOLTOU DEPOIS DE CAIR: a última linha do cartão da queda (usuário,
        # 22/10/2026). Quem diz que falta o retorno é o arquivo do histórico, e
        # não uma marca na memória: assim o bot reaberto no meio do relogin
        # ainda fecha o cartão (`quedas.sem_retorno`).
        if quedas.sem_retorno(self.account.login):
            quedas.registrar_retorno(
                conta=self.account.login,
                funcao=("APP" if self.account.settings.app.enabled
                        else self.account.cave_ligada.upper()))
        # E é o mesmo sinal honesto para o VIGIA GLOBAL voltar a opinar sobre a
        # tela: daqui em diante a janela mostra o JOGO, que é a população contra
        # a qual o limiar do aviso de queda foi medido.
        self._login_em_curso = False
        self._sessao_desde = time.time()

        farm = {
            CAVE_HH: "com a HH ligada",
            CAVE_PCP: "com o PCP ligado",
            CAVE_HOLLOW: "com o Hollow ligado",
            CAVE_CWC: "com a CWC ligada",
            CAVE_BC: "com BC farm",
        }.get(self.account.cave_ligada, "só online")
        self._status("Logado como '%s' (%s)", char_name, farm)

        # F12 (esconder jogadores) + o programa de terceiro desligado -- SÓ
        # CAVE. O PET BUG NATIVO vale para toda conta e roda mais abaixo, quando
        # a memória confirma o personagem no mundo (`chegada_ao_mundo.aplicar_o_pet_bug`).
        #
        # Histórico do gatilho:
        # AQUI porque este ponto é alcançado no começo de TODA sessão -- a
        # primeira e cada uma depois de um relogin. O gatilho que o usuário pediu
        # é *"a cada vez que uma conta com Bot BC ativa cair"*, e uma conta que
        # caiu volta exatamente por aqui, num cliente NOVO que o patcher anterior
        # não alcançou.
        #
        # SÓ CONTAS DE FARM DE CAVE, também decisão dele -- e vale para as
        # DUAS: a HH esconde jogadores e sofre o bug do pet pelo mesmo motivo
        # que o BC. `farms` aqui é a pergunta certa ("está ocupada farmando?"),
        # e não um resquício de quando existia uma cave só.
        #
        # E um clique cobre TODOS os clientes abertos, então `petbug` tem
        # intervalo próprio: cinco contas caindo juntas produzem UMA aplicação,
        # não cinco.
        if self.account.farms:
            self._aplicar_petbug()

        # Espera a memória ficar legível. O mundo pode estar carregando ainda: a
        # detecção de "no mundo" também aceita o HUD por imagem, que aparece
        # antes de o objeto do jogador estar populado.
        from .context import BotContext as _Ctx  # noqa: F401  (só para clareza)
        espera = time.time() + 30.0
        memoria = Memory(self.pid)
        try:
            while time.time() < espera:
                if memoria.critical_ok():
                    self._status(
                        "Memória legível: HP %s/%s, posição %s",
                        memoria.hp(), memoria.max_hp(), memoria.position()
                    )
                    # SEGUNDA CHANCE de descobrir o nick. No fim do login o mundo
                    # às vezes ainda está carregando e a string do nome não lê --
                    # aí o título ficou com o login e a conta ficaria sem nick
                    # guardado para sempre. Agora que a memória abriu, é a hora.
                    lido = (memoria.char_name() or "").strip()
                    if lido:
                        char_name = lido
                        # Renomear não faz nada se o título já está certo: assim
                        # uma janela batizada com o login por uma versão antiga
                        # passa a se identificar pelo nick -- se o nick for o
                        # desta conta.
                        guardas_da_sessao.aceitar_o_personagem_lido(self, lido, renomear=True)
                    # PET BUG AQUI, e não junto do F12 lá em cima: este é o
                    # instante em que o personagem está NO MUNDO de verdade
                    # (HP e posição legíveis). Antes disso o patch não pega.
                    chegada_ao_mundo.ao_chegar(self, memoria)
                    break
                self._sleep_interruptible(1.5)
            else:
                self._status(
                    "Não consegui ler HP e posição na memória em 30s. O login "
                    "está feito e a conta fica online; o farm só começa quando "
                    "a leitura funcionar. O pet bug NÃO foi aplicado (sem "
                    "personagem confirmado no mundo)."
                )
        finally:
            memoria.close()

        if (self.config.minimize_clients
                and win32process.GetWindowThreadProcessId(self.hwnd)[1] == self.pid):
            import win32con
            win32gui.ShowWindow(self.hwnd, win32con.SW_MINIMIZE)

        ctx = BotContext(
            config=self.config,
            account=self.account,
            pid=self.pid,
            hwnd=self.hwnd,
            stop_event=self.stop_event,
            pause_event=self.pause_event,
        )
        ctx.char_name = char_name
        tab_pelo_jogo.ligar(ctx.input, lambda: ctx.pid,
                            lambda: ctx.settings.keys.next_target, ctx)  # BC/HH/PCP/Hollow
        ctx.caves_em_andamento = vars(self).setdefault("_caves_abertas", set())  # vive ao relogin

        # GUARDA A REFERÊNCIA para o modo APP poder anotar a queda no MESMO
        # contexto que o `_run_session` lê depois. Não é o APP passando a
        # depender do estado do farm: ele toca um campo só, `ultima_queda`, e o
        # dono do objeto continua sendo este método. Sem isso, queda percebida
        # dentro do APP não entraria no Histórico de Quedas -- e era justamente
        # por isso que nenhuma conta de APP aparecia nos registros.
        self._ctx_atual = ctx

        try:
            # Vigia dos timers do cliente (`core/limpeza_de_timers`): aqui, e não
            # no laço da memória, para nascer mesmo com leitura lenta; o `finally` o para.
            self._zelador = limpeza_de_timers.Zelador.da_sessao(
                getattr(self, "_zelador", None), self.pid, self.log)
            self._operate(ctx)
        except (Disconnected, ClientClosed):
            # AQUI, e não no `except` lá de cima, por UMA razão: este é o
            # último ponto em que `ctx` ainda existe e o cliente ainda está
            # VIVO. Quem trata a exceção acima chama `_encerrar_caido`, que
            # MATA a janela -- depois disso não há mais o que fotografar nem
            # memória para consultar.
            self._queda_confirmada = self._registrar_queda(ctx)
            raise
        finally:
            self.total_runs += ctx.runs_completed
            if getattr(self, "_zelador", None):
                self._zelador.parar()
            ctx.close()
            # A fase da sessão morta não carimba o relogin (S04-08); o
            # `_registrar_queda`, no `except` acima, já a leu.
            logmodo.limpar()

    # -- a Fada da HH ------------------------------------------------------

    def _lider_da_hh(self) -> Account | None:
        """A conta que está farmando a HH e me escolheu como Fada, se houver.

        DUAS CONDIÇÕES, e as duas são obrigatórias:

          1. a outra conta tem a HH ligada E o modo `fada`;
          2. o `reset_nick` dela é o NICK desta conta.

        A segunda é o que impede uma conta virar Fada de um time que não é o
        dela. E é por NICK e não por login porque é o nick que aparece no painel
        do time -- é o mesmo vocabulário que a Fada vai usar para clicar.
        """
        meu_nick = (self.account.last_char_name or "").strip().lower()
        if not meu_nick:
            return None
        for conta in self.config.accounts:
            if conta is self.account or not conta.enabled:
                continue
            hh = conta.settings.hh
            if not conta.hh_farm or hh.modo_do_reset != MODO_FADA_DA_HH:
                continue
            if (conta.settings.reset_nick or "").strip().lower() == meu_nick:
                return conta
        return None

    def _rodar_fada_da_hh(self, ctx: BotContext,
                          lider: Account) -> None:
        """Acompanha o líder pela HH: porta, entrada, follow.

        A CURA CONTINUA SENDO DA `FadaDoTime`, que é chamada por
        `_rodar_fada()` -- este laço cuida só de a Fada estar PERTO o bastante
        para a cura funcionar. Duas responsabilidades, dois lugares: quem cura
        não precisa saber andar, e quem anda não precisa saber curar.

        NÃO TRATA `Disconnected`: sobe para `_run_session`, que mata a janela e
        reloga. Login e relogin são a fundação de todo ecossistema.
        """
        from .hh.fada import FadaDaHH

        # O slot é descoberto pelo NICK, com o mesmo mecanismo que a Fada do
        # APP usa -- ver `_slot_do_nick_no_painel`.
        selecionar_o_lider = selecionador_do_lider(
            ctx, lider.last_char_name,
            lambda nick: self._slot_do_nick_no_painel(ctx, nick))

        fada = FadaDaHH(
            ctx,
            lider_nick=(lider.last_char_name or "").strip(),
            lider_login=lider.login,
            selecionar_o_lider=selecionar_o_lider,
        )

        # A CURA VEM DA MESMA `FadaDoTime` DO TIME DO APP.
        #
        # Não é uma segunda curandeira: é a mesma peça, e é por isso que ela foi
        # promovida para `bot/fada.py`. Aqui se pega UM GIRO dela
        # (`_uma_volta`), que o `FadaDaHH.acompanhar` chama a cada volta do laço
        # de seguir -- as duas coisas na mesma volta, porque dois laços na mesma
        # conta seriam duas mãos no mesmo teclado.
        curandeira = self._montar_a_fada(ctx)

        ctx.log.info("%s", fada.resumo())
        fada.rodar(
            continuar=lambda: (
                not self.stop_event.is_set()
                and self._lider_da_hh() is not None
                and ctx.memory.critical_ok()
            ),
            curar_uma_volta=(curandeira._uma_volta if curandeira is not None
                             else None),
        )

    def _slot_do_nick_no_painel(self, ctx: BotContext,
                                nick: str) -> int | None:
        """Em que slot do painel do time aquele nick está (0-based).

        A ordem do painel é a ordem que a memória devolve em
        `companheiros_de_time` -- é a MESMA fonte que a Fada do APP usa, e ter
        duas leituras da mesma lista seria ter duas ordens possíveis para o
        mesmo painel.
        """
        alvo = (nick or "").strip().lower()
        if not alvo:
            return None
        try:
            companheiros = ctx.memory.companheiros_de_time() or []
        except Exception:
            return None
        for i, quem in enumerate(companheiros):
            if (quem or "").strip().lower() == alvo:
                return i
        return None

    def _rotina_da_hh(self, ctx: BotContext) -> HHRoutine:
        """A rotina da HH desta conta, criada na primeira vez que alguém pede.

        GUARDADA, e não recriada a cada volta: o estado dela diz em que trecho
        dos quatro bosses a run está, e recriar significaria voltar ao primeiro
        boss cada vez que o laço externo dá uma volta.
        """
        if self._hh is None:
            self._hh = HHRoutine(ctx)
        return self._hh

    def _registrar_queda(self, ctx: BotContext) -> bool:
        """Grava a queda no histórico que a interface mostra. Devolve se HOUVE queda.

        A resposta é o que `guardas_da_sessao.a_queda_esta_confirmada` usa para decidir se fecha
        o jogo: `False` = foi leitura ruim, não queda.

        SÓ QUEDA DE VERDADE DO JOGO. `Disconnected` também é levantada por
        leitura de memória ruim ("posição ilegível em goto()"), e isso não é
        queda -- por isso o gatilho é `ctx.ultima_queda`, que só o watchdog
        escreve, e não o tipo da exceção.

        A fase vem do `logmodo`, que a rotina atualiza a cada volta do laço. O
        contexto é thread-local e esta é a MESMA thread da rotina, então o valor
        ainda é o da fase em que a queda aconteceu.

        Nunca levanta: falhar em gravar o histórico não pode atrapalhar o
        relogin, que é o que devolve a conta ao ar.
        """
        houve = False
        try:
            queda = ctx.ultima_queda
            if not queda:
                # O ANÚNCIO DO VIGIA, PARA QUEM NÃO TEM ONDE ANOTÁ-LO.
                # `ctx.ultima_queda` só é escrito por quem chama
                # `check_watchdog` ou o `conferir_saude` do APP -- a Fada não
                # chama nenhum dos dois, e o cartão dela se perdia. Aqui porque
                # este é o funil do Histórico para TODO ecossistema, presente e
                # futuro: um lugar, não um por modo.
                anuncio = sentinela.cobrar_a_queda(self.account.login)
                if not anuncio:
                    return False
                queda = (anuncio[0], anuncio[1])
            houve = True
            emprestimo.na_queda(self.config, self.account, self.log)  # Hollow c/ emprestada
            ctx.ultima_queda = None
            chave, quadro = queda
            rodando = (time.time() - self._sessao_desde
                       if self._sessao_desde else None)

            # LER A MEMÓRIA DE UM PROCESSO QUE PODE JÁ TER MORRIDO: o vigia
            # global mata de OUTRA thread, então o cliente pode não estar mais
            # aí. Posição e local são complemento do cartão; uma exceção aqui
            # perderia o cartão inteiro, justo na queda que mais importa.
            def _da_memoria(leitura):
                try:
                    return leitura()
                except Exception:
                    return None

            quedas.registrar(
                conta=self.account.login,
                personagem=ctx.char_name or self.account.char_name,
                motivo=chave,
                fase=logmodo.contexto_atual().get("fase"),
                posicao=_da_memoria(ctx.memory.position),
                local=_da_memoria(ctx.memory.location),
                run=ctx.stats.runs,
                segundos_rodando=rodando,
                relogin=self.relogin_count + 1,
                pid=self.pid,
                quadro=quadro,
            )
        except Exception:
            self.log.debug("Não consegui registrar a queda no histórico",
                           exc_info=True)
        return houve

    def _registrar_queda_no_login(self) -> None:
        """O cliente morreu com a sessão ainda no login (`ClientClosed`). S05-06.

        Sem isto a queda só somava relogin e sumia do Histórico. O detalhe (qual
        tela, quem fechou) vai nas últimas linhas de log que o cartão carrega.
        Fora do login a fase é a da rotina. Nunca levanta (mesma regra de
        `_registrar_queda`): o relogin vem antes do histórico.
        """
        try:
            no_login = getattr(self, "_login_em_curso", False)
            fase = "LOGIN" if no_login else logmodo.contexto_atual().get("fase")
            # No login o relogin NÃO conta (decisão de 30/09, `_contar_relogin`):
            # o cartão sai sem número, para não dizer um relogin que não houve.
            quedas.registrar(
                conta=self.account.login, personagem=self.account.char_name,
                motivo="login", fase=fase,
                relogin=None if no_login else self.relogin_count, pid=self.pid)
        except Exception:
            self.log.debug("Não consegui registrar a queda do login no "
                           "histórico", exc_info=True)


    def _operate(self, ctx: BotContext) -> None:
        """Opera a conta logada, respeitando o farm ligado/desligado ao vivo.

        Login e relogin são padrão para toda conta. O farm da cave é opcional e
        pode ser ligado ou desligado pela interface COM O BOT RODANDO: este laço
        consulta `self.account.bc_farm` a cada volta, e a rotina devolve o
        controle num ponto seguro quando a caixa é desmarcada.
        """
        routine = BossRushRoutine(ctx)
        # A rotina da HH é criada PREGUIÇOSAMENTE, e não junto da BC.
        #
        # Ela monta navegador, combate, UI, vendedor e serviço de time -- e a
        # esmagadora maioria das contas nunca liga a HH. Construir sempre seria
        # pagar isso em toda sessão para nada. `_rotina_da_hh` cria na primeira
        # vez que alguém pede e guarda: o estado dela (em que trecho a run está)
        # tem que sobreviver entre voltas do laço.
        self._hh: HHRoutine | None = None
        self._rotinas_de_grupo: dict = {}   # PCP, Hollow e CWC: preguiçosas, como a HH
        watchdog = Watchdog(ctx)
        aceitador = InviteAcceptor(ctx)
        anunciado: str | None = None
        self.stats = ctx.stats

        if self.config.e_conta_de_reset(self.account):
            self._status("Conta de reset: aceitando convites de time")

        avisou_memoria = False

        while not self.stop_event.is_set():
            ctx.raise_if_stopped()

            # CONTA PARADA -- personagem errado ou freio da morte -- fica online,
            # antes de qualquer farm ou APP (`guardas_da_sessao.motivo_da_parada`). A saúde da
            # janela continua sendo conferida, como no ramo ocioso: uma queda
            # reloga, e o relogin confere o personagem de novo.
            parada = guardas_da_sessao.motivo_da_parada(self)
            if parada is not None:
                if anunciado != parada:
                    anunciado = parada
                    self._status("Parada: %s", parada, erro=True)
                reason = watchdog.check(ctx.snapshot())
                if reason is not DcReason.NONE:
                    raise Disconnected(reason.value)
                ctx.tick(2.5)
                continue

            if self.account.settings.fada_livre.enabled:   # antes do APP: `fada_livre/montagem`
                anunciado = fada_livre_montagem.operar(self, ctx, anunciado)
                continue
            if self.account.settings.damage.enabled:   # idem: `damage/montagem`
                anunciado = damage_montagem.operar(self, ctx, anunciado)
                continue
            # MODO APP: sistema separado, e o primeiro a ser consultado.
            #
            # Ligar a caixa "Ativar o modo APP nesta conta" é o comando para rodar
            # a macro, e ela vale NA HORA -- interface e bot compartilham o mesmo
            # objeto de configuração. Fica no topo porque APP e farm da cave
            # disputariam o teclado se rodassem juntos.
            # A SEGUNDA PORTA: convocado pelo time. A caixa "Ativar Modo APP"
            # desta conta pode estar desmarcada -- quem manda é o líder.
            if (self.account.settings.app.enabled
                    or self._lider_do_time() is not None):
                anunciado = None      # ao voltar, o estado é anunciado de novo
                # A FADA NÃO RODA MACRO. Ela é convocada pela mesma porta (o
                # líder ligou o APP), mas o laço dela é outro: curar e sentar.
                if self._sou_a_fada():
                    self._rodar_fada()
                else:
                    self._rodar_modo_app()
                continue

            # Aceitar convites é a função da conta de reset e não depende de
            # mais nada estar ligado. Fica no topo do laço, antes de qualquer
            # decisão sobre farm.
            if self.config.e_conta_de_reset(self.account):
                aceitador.check_and_accept()

            # A FADA DO PCP: convocada pelo líder de PCP (`pcp/equipe.py`).
            lider_do_pcp = equipe_pcp.lider_da_fada(self.config, self.account)
            if lider_do_pcp is not None:
                anunciado = "fada-pcp"
                fada_pcp.rodar(self, ctx, lider_do_pcp, aceitador.check_and_accept)
                continue

            # A FADA DA HH VEM ANTES DE TUDO -- ela é CONVOCADA.
            #
            # Terceira porta do sistema, ao lado do modo APP e do time do APP: a
            # conta pode não ter farm nenhum ligado, e ainda assim ter trabalho a
            # fazer porque OUTRA conta a escolheu como curandeira. Quem manda é
            # quem escolheu, não a caixa desta conta.
            #
            # Fica no topo pelo mesmo motivo do APP: se ela também tivesse farm
            # ligado, as duas coisas disputariam o teclado.
            lider_da_hh = self._lider_da_hh()
            if lider_da_hh is not None:
                if anunciado != "fada-hh":
                    anunciado = "fada-hh"
                    self._status(
                        "Fada da HH de %s: acompanho e curo", lider_da_hh.login)
                if not ctx.memory.critical_ok():
                    # A Fada precisa saber quem está no time, onde cada um está
                    # no painel e quanta vida tem. Sem memória ela clicaria às
                    # cegas -- e clique às cegas cura o aliado errado.
                    ctx.tick(2.5)
                    continue
                self._rodar_fada_da_hh(ctx, lider_da_hh)
                continue

            # A HH VEM ANTES DA BC, e a ordem é escolha, não acidente.
            #
            # As duas são farm de cave e disputariam o teclado se rodassem
            # juntas. Com uma ordem fixa a escolha é PREVISÍVEL -- ligar as duas
            # roda a HH, e o log diz isso -- em vez de depender de qual laço
            # chegou primeiro. Quem quer a BC desliga a HH.
            if self.account.hh_farm:
                if not ctx.memory.critical_ok():
                    if not avisou_memoria:
                        avisou_memoria = True
                        self._status(
                            "HH pedida, mas NÃO consigo ler a memória do "
                            "cliente. Sem isso o bot não sabe se andou, se "
                            "montou ou se o alvo caiu -- e farmar às cegas só "
                            "gera ação repetida no vazio. Mantendo a conta "
                            "online e verificando.")
                    ctx.tick(2.5)
                    continue
                if avisou_memoria:
                    avisou_memoria = False
                    self._status("Memória legível novamente; retomando a HH")
                if anunciado != "hh":
                    anunciado = "hh"
                    if self.account.bc_farm:
                        self._status(
                            "HH e BC estão as DUAS ligadas nesta conta: rodando "
                            "a HH. Desligue a HH para o BC voltar a rodar.")
                    else:
                        self._status("HH LIGADA")
                self._rotina_da_hh(ctx).run(
                    max_runs=self.max_runs,
                    should_continue=lambda: (
                        self.account.hh_farm
                        and not self.stop_event.is_set()
                        # Ligar o modo APP com a HH rodando devolve o controle
                        # no próximo ponto seguro, em vez de os dois disputarem
                        # o teclado.
                        and not self.account.settings.app.enabled
                        and ctx.memory.critical_ok()
                    ),
                )
                if (self.max_runs is not None
                        and ctx.runs_completed >= self.max_runs):
                    return
                continue

            # O PCP E O HOLLOW VÊM DEPOIS DA HH E ANTES DA BC (mesma ordem de
            # `Account.cave_ligada`). As funções são exclusivas na tela; a ordem
            # só decide o que roda se um arquivo editado à mão trouxer duas.
            cave = self.account.cave_ligada
            if cave in ROTINAS_DE_GRUPO:
                if not ctx.memory.critical_ok():
                    if not avisou_memoria:
                        avisou_memoria = True
                        self._status(
                            "%s pedido, mas NÃO consigo ler a memória do cliente. Mantendo a conta online e verificando.",
                            cave.upper())
                    # PERGUNTA em vez de dormir: sai no instante em que a
                    # memória volta a ser legível.
                    espera.ate(ctx.memory.critical_ok, ctx=ctx, teto=2.5,
                               passo=0.5, o_que=f"memória legível ({cave})")
                    continue
                avisou_memoria = False
                if anunciado != cave:
                    anunciado = cave
                    self._status("%s LIGADO", cave.upper())
                rotina_de_grupo = (self._rotinas_de_grupo.get(cave)
                                   or ROTINAS_DE_GRUPO[cave](ctx))
                self._rotinas_de_grupo[cave] = rotina_de_grupo
                rotina_de_grupo.run(
                    max_runs=self.max_runs,
                    should_continue=lambda: (
                        self.config.funcao_ativa_da_conta(self.account) == cave
                        and not self.stop_event.is_set()
                        and ctx.memory.critical_ok()
                    ),
                )
                if self.max_runs is not None and ctx.runs_completed >= self.max_runs:
                    return
                continue

            quer_farmar = self.account.bc_farm
            memoria_ok = ctx.memory.critical_ok()

            # PORTÃO DE MEMÓRIA. O farm da cave lê HP, posição e alvo da memória
            # em cada decisão. Sem essas leituras o bot não sabe se montou, se o
            # pet apareceu, se andou -- e passa a repetir ações no vazio, que foi
            # exatamente o comportamento errático observado: invocar pet sete
            # vezes, montar e desmontar, abrir NPC sem motivo.
            #
            # Então: sem memória, não farma. Fica online e continua verificando,
            # porque a memória costuma ficar legível alguns segundos depois de o
            # mundo carregar.
            if quer_farmar and not memoria_ok:
                if not avisou_memoria:
                    avisou_memoria = True
                    self._status(
                        "BC farm pedido, mas NÃO consigo ler a memória do "
                        "cliente (HP e posição). Sem isso o bot não tem como "
                        "saber o que está acontecendo, e farmar às cegas só "
                        "gera ação repetida no vazio. Mantendo a conta online e "
                        "verificando a cada 5s. Rode o 2-DIAGNOSTICO.bat."
                    )
                estado_desejado = "aguardando memória"
            elif quer_farmar:
                estado_desejado = "farmando"
            else:
                estado_desejado = "online"

            if estado_desejado != anunciado:
                anunciado = estado_desejado
                if estado_desejado == "farmando":
                    self._status("BC farm LIGADO")
                elif estado_desejado == "online":
                    self._status("Online, sem farmar")

            if estado_desejado == "farmando":
                if avisou_memoria:
                    avisou_memoria = False
                    self._status("Memória legível novamente; retomando o farm")
                routine.run(
                    max_runs=self.max_runs,
                    should_continue=lambda: (
                        # Ligar outra cave ou o APP com o BC rodando devolve o
                        # controle no próximo ponto seguro da rotina.
                        self.config.funcao_ativa_da_conta(self.account) == CAVE_BC
                        and not self.stop_event.is_set()
                        and ctx.memory.critical_ok()
                    ),
                )
                if self.max_runs is not None and ctx.runs_completed >= self.max_runs:
                    return
            else:
                estado = ctx.snapshot()
                reason = watchdog.check(estado)
                if reason is not DcReason.NONE:
                    raise Disconnected(reason.value)
                # A CONTA DE RESET precisa de cadência curta.
                #
                # Ela existe para clicar no Ok do convite, e a outra conta espera
                # essa resposta parada na porta da cave -- cada segundo aqui é um
                # segundo em que ninguém está tentando entrar. Um segundo de laço
                # dá o "clique dois segundos depois" que o convite pede, contando
                # o tempo de a caixa aparecer.
                if self.config.e_conta_de_reset(self.account):
                    ctx.tick(0.5)
                else:
                    ctx.tick(2.5 if estado_desejado == "aguardando memória" else 1.5)

    # -- time do APP -------------------------------------------------------

    def _lider_do_time(self) -> Account | None:
        """A conta que CONVOCA esta para o time do APP, ou `None`.

        Convocação é o que faz um seguidor rodar o modo APP com a caixa
        "Ativar Modo APP" DELE desmarcada -- pedido do usuário em 27/08/2026:
        *"quando o líder ligar o modo APP ou se já estiver ligado, as contas que
        fazem parte do time devem rodar APP, mesmo que a flag dele esteja como
        false, mas é só em caso de time."*

        Ela vale enquanto TRÊS coisas forem verdade ao mesmo tempo, e some
        sozinha quando qualquer uma cair -- por isso este método é consultado a
        cada volta, e não uma vez na largada:

        1. alguém tem esta conta no `time_logins` dele;
        2. esse alguém está com o modo APP LIGADO (líder desligou, time acabou);
        3. nem o líder nem esta conta estão farmando a Bewitcher Cave. BC e APP
           nunca rodam juntos: convocar uma conta no meio de uma run perderia a
           run (teleporte gasto, travessia feita, boss vivo).

        Ver `docs/INVARIANTES.md`, seção "Time do APP".
        """
        login = self.config.lider_do_time_do_app(self.account.login)
        st = self.account.settings
        if not login or self.account.farms or st.fada_livre.enabled or st.damage.enabled:
            return None
        lider = next((c for c in self.config.accounts if c.login == login), None)
        if lider is None or lider.farms or not lider.settings.app.enabled:
            return None
        return lider

    def _fada_do_meu_time(self) -> str:
        """O login da Fada do meu time, ou "".

        Uma só: se houver mais de uma conta marcada, a primeira da lista de
        membros manda. Duas Fadas curando a mesma fila é desperdício, não erro,
        então não vale complicar -- mas a ordem precisa ser determinística para
        todo mundo chamar a MESMA.
        """
        por_login = {c.login: c for c in self.config.accounts}
        for login in self._membros_do_time():
            conta = por_login.get(login)
            if conta is not None and conta.settings.app.fada:
                return login
        return ""

    def _sou_a_fada(self) -> bool:
        """Esta conta é a Fada de um time que está de pé?

        As DUAS condições são obrigatórias. A flag sozinha não faz nada -- é o
        que permite marcar a conta uma vez e ela se comportar conforme o
        contexto: sozinha ela roda a macro dela como qualquer outra.
        """
        if not self.account.settings.app.fada:
            return False
        return self._tem_time_do_app()

    def _nick_do_login(self, login: str) -> str:
        """O nick do personagem daquela conta, ou "".

        A ponte entre os dois vocabulários do sistema: o mural e a configuração
        falam LOGIN, e a memória do jogo fala NICK. A Fada precisa dos dois --
        recebe o pedido por login e clica no retrato por nick.
        """
        alvo = (login or "").strip().lower()
        for conta in self.config.accounts:
            if (conta.login or "").strip().lower() == alvo:
                return (conta.last_char_name or "").strip()
        return ""

    def _dono_da_macro(self) -> Account:
        """De quem é a macro que esta conta roda: do líder, ou dela mesma."""
        lider = self._lider_do_time()
        return lider if lider is not None else self.account

    def _membros_do_time(self) -> list[str]:
        """Os logins que participam da largada, começando pelo líder.

        Conta farmando a cave é filtrada AQUI, e não só na tela: a tela impede
        de escolher, mas o farm pode ser ligado depois, com o time já rodando. O
        login continua gravado no `config.json` -- ela volta ao time sozinha
        quando o farm for desligado.
        """
        equipe = (equipe_pcp.logins_da_equipe(self.config, self.account)
                  or papeis_hollow.logins_do_grupo(self.config, self.account)
                  or contas_da_cwc(self.config, self.account))
        if equipe:
            return equipe          # time de PCP, grupo do Hollow ou da CWC
        dono = self._dono_da_macro()
        logins = [dono.login, *dono.settings.app.time_logins]
        por_login = {c.login: c for c in self.config.accounts}
        vistos: list[str] = []
        for x in logins:
            conta = por_login.get(x)
            if not x or x in vistos or conta is None or conta.farms:
                continue
            vistos.append(x)
        return vistos

    def _tem_time_do_app(self) -> bool:
        """Esta conta participa de um time -- como líder ou como seguidora."""
        if self._lider_do_time() is not None:
            return True
        return bool(self.account.settings.app.time_logins) and len(
            self._membros_do_time()) > 1

    def _posicao_perfeita(self) -> bool:
        """Flag `app.posicao_perfeita`: a do LÍDER no time, a da própria conta sem time."""
        return bool(self._dono_da_macro().settings.app.posicao_perfeita)

    # -- a Fada ------------------------------------------------------------

    def _time_desfeito_no_jogo(self) -> bool:
        """O jogo diz que NÃO estou em party? `False` também quando não sei.

        O jogo desfaz a party sozinho quando todos os membros morrem, e nada no
        bot é avisado: a configuração continua listando o time, o mural continua
        com a Fada batendo, e a vítima esperaria uma cura em grupo que não tem
        como sair -- a Fada não teria retrato para clicar.

        A LEITURA É `tamanho_do_time()` (o ponteiro rebaseado, `ADDR_TEAM`), e
        ela CONTA o próprio personagem: `1` significa "só eu", ou seja, sem
        party. `0` é o mesmo caso pelo outro lado.

        "NÃO SEI" NÃO DESLIGA A FADA. `None` é leitura que não respondeu, e
        tratá-la como "sem time" tiraria a cura em grupo de todo mundo no
        primeiro soluço de memória -- é a mesma regra da conferência de janela
        antes de enviar tecla. Só o ponteiro CONFIRMANDO derruba a dependência.
        """
        memoria = getattr(self, "_memoria_do_app", None)
        if memoria is None:
            return False
        try:
            quantos = memoria.tamanho_do_time()
        except Exception:
            return False
        return quantos is not None and quantos <= 1

    def achar_o_convite_de_reviver(self) -> tuple[int, int] | None:
        """Onde clicar para ACEITAR o reviver da Fada, ou `None` se não há convite.

        A leitura mora em `core/caixas_do_reviver.ok_do_convite_da_fada`
        (promovida em 22/10/2026: o ciclo da morte do PCP também a usa).
        """
        from ..core.caixas_do_reviver import ok_do_convite_da_fada

        return ok_do_convite_da_fada(self.hwnd, self.log)

    def abrir_a_bolsa_e_apagar(self, tecla: str, continuar: Callable[[], bool] | None = None,
                               parada_extra: Callable[[], bool] | None = None) -> int:
        """Abre a bolsa e apaga o lixo. UMA receita, dois chamadores.

        `continuar` é o freio de quem chamou: devolvendo `False` no meio, a
        limpeza para entre um modelo e outro. A Fada usa isso para largar a
        bolsa no instante em que entra em batalha -- ver `fada_montagem`.

        O modo APP e a Fada montavam este mesmo `BotContext` cada um por si --
        duas cópias do mesmo bloco, e duas chances de só uma ser corrigida.

        Mora AQUI e não na montagem da Fada por causa da fronteira de
        ecossistemas: o deletador é do `bot/app/`, e o supervisor é o único
        arquivo de `bot/` que pode conhecer ecossistema
        (`tests/test_ecossistemas.py`).

        NÃO ENGOLE EXCEÇÃO -- quem chama decide. O modo APP deixa subir; a Fada
        avisa e segue, porque bolsa cheia não pode derrubar a cura do time.
        """
        from .app import deletador

        ctx = BotContext(
            config=self.config, account=self.account,
            pid=self.pid, hwnd=self.hwnd,
            stop_event=self.stop_event, pause_event=self.pause_event)
        ctx.parada_extra = parada_extra   # só o APP (a Fada tem o freio dela); 08/11/2026
        try:
            # DEVOLVE O QUE O DELETADOR DISSE. `deletador.BOLSA_NAO_ABRIU` é a
            # segunda testemunha do teclado mudo -- ver `core/teclado_mudo.py`.
            return deletador.limpar_a_bolsa(ctx, tecla, continuar=continuar)
        finally:
            ctx.close()

    def _rodar_fada(self, so_montar: bool = False):
        """Roda o laço da Fada enquanto o time estiver de pé.

        A MONTAGEM MORA EM `bot/fada_montagem.py` -- ver o cabeçalho de lá para
        o porquê do isolamento e por que a memória não é opcional aqui.
        """
        from .fada_montagem import rodar_a_fada

        return rodar_a_fada(self, so_montar=so_montar)
    def _montar_a_fada(self, ctx: BotContext):
        """A MESMA `FadaDoTime` do time do APP, montada para outro chamador.

        A HH+Fada precisa de UM GIRO do laço de cura para chamar dentro do laço
        de seguir (ver `bot/hh/fada.py`). Montar aqui, em vez de dentro do
        `_rodar_fada_da_hh`, é o que garante que existe UMA Fada: uma segunda
        montagem teria outros pontos de clique e outras barras de cura, e as
        duas divergiriam na primeira manutenção.

        Devolve `None` quando não deu para montar -- e aí a Fada da HH avisa e
        acompanha sem curar, em vez de derrubar a conta.
        """
        try:
            return self._rodar_fada(so_montar=True)
        except Disconnected:
            # QUEDA NÃO É "NÃO CONSEGUI MONTAR": ela sobe até o laço de sessão
            # para virar relogin. Engolir aqui deixava a Fada da HH acompanhando
            # com a janela morta.
            raise
        except Exception as exc:
            ctx.log.warning("Não consegui montar a Fada (%s)", exc)
            return None

    def _publicar_o_proprio_id(self, memoria, entrada, log) -> None:
        """Publica no mural o próprio id de entidade -- MEMÓRIA PRIMEIRO.

        `meu_id()` lê `PLAYER_BASE+0x8` sem tecla (15/11/2026: certo nas 4
        contas). O F1 + `TARGET_ID` é RESERVA: com mob na mira ele leu o alvo
        ANTERIOR e a Fada recusou a conta 6 min (docs/decisoes/fada.md).
        """
        from . import mural
        try:
            ident = memoria.meu_id()
        except Exception:
            ident = None
        if ident:
            mural.publicar_id(self.account.login, ident)
            log.info("Meu id no time é %s (memória; publicado no mural).", ident)
            return
        tecla = (getattr(self.account.settings.keys, "self_target", "") or "").strip()
        if not tecla:
            log.warning("Selecionar a si mesmo não tem tecla simples no jogo "
                        "(System > Keys Setting): esta conta não poderá ser "
                        "curada pela Fada, porque não há como confirmar o clique.")
            return
        try:
            entrada.key(tecla)
            time.sleep(0.3)                        # o alvo leva ~0,1 s para virar
            ident = memoria.id_do_alvo()
        except Exception as exc:
            log.warning("Não consegui ler o próprio id: %s", exc)
            return
        if not ident:
            log.warning("A auto-seleção não trouxe id nenhum.")
            return
        mural.publicar_id(self.account.login, ident)
        log.info("Meu id no time é %s (publicado no mural).", ident)

        # SOLTAR A SI MESMO, SEMPRE. A auto-seleção deixa a conta com ELA
        # PRÓPRIA como alvo -- e alvo próprio é um alvo válido para a regra
        # "TAB só quando falta alvo". A conta ficava com alvo, nunca mais
        # TABava, e travava batendo em nada: relatado em campo em 01/09/2026,
        # *"os não fadas estão se clicando e rodando a macro (...) tem que
        # forçar um TAB depois de apertar F1"*.
        #
        # O TAB aqui não é conferido nem repetido: ele existe só para desfazer o
        # que a linha acima fez. Quem escolhe alvo de verdade é a macro, na
        # primeira volta.
        tab = (getattr(self.account.settings.keys, "next_target", "") or "").strip()
        if tab:
            entrada.key(tab)
            log.info("TAB depois da auto-seleção, para não ficar preso em mim "
                     "mesmo.")
        else:
            log.warning("Sem tecla de 'próximo alvo': a conta fica selecionando "
                        "a si mesma depois de publicar o id.")

    # -- modo APP ----------------------------------------------------------

    def _rodar_modo_app(self) -> None:
        """Roda a macro de teclado enquanto o modo APP estiver ligado.

        ISOLAMENTO. Este método não recebe o `BotContext` de propósito. O executor
        precisa de quatro coisas -- a janela, a lista de linhas, uma condição de
        parada e um log -- e nada disso é estado do bot da cave. Nenhum objeto do
        farm (rotina, navegação, combate, vigia) participa daqui, e o executor não
        importa nada de `blazesbot.bot`.

        Também NÃO existe portão de memória aqui, ao contrário do farm. A macro é
        cega: ela manda tecla e espera. Isso é o que faz o modo APP funcionar
        justamente quando a leitura de memória não funciona.

        O PET É A ÚNICA COISA QUE ELE OLHA, e a leitura é injetada daqui em vez
        de o executor abrir memória por conta própria. Assim o isolamento fica
        igual: `modo_app` continua importando só `core.inputs`, e quem sabe abrir
        o processo do jogo é este arquivo, que já sabia. Se a memória não abrir,
        a função devolve `None` e o executor não faz nada -- o modo APP continua
        funcionando como antes.
        """
        app = self.account.settings.app
        log = logging.getLogger(f"blazes.{self.account.login}")

        # Memória própria, aberta e fechada AQUI. O modo APP roda fora do
        # `BotContext` de propósito (é ele que carrega o estado do farm), então
        # não há de quem pegar emprestado.
        try:
            memoria_do_pet = Memory(self.pid)
        except Exception:
            memoria_do_pet = None

        # O PRÓPRIO ID, PUBLICADO TAMBÉM POR QUEM RODA A MACRO.
        #
        # Sem isto a Fada NUNCA consegue confirmar em quem clicou, e o portão
        # "id que não bate não cura" trava tudo. Medido em campo: 357 cliques
        # em cima do mesmo retrato, dez por segundo, porque a vítima nunca
        # publicava -- e o personagem saiu andando de tanto clique.
        #
        # Só em time: fora dele ninguém pergunta este id, e apertar a tecla de
        # auto-seleção à toa trocaria o alvo de quem está lutando.
        if memoria_do_pet is not None and self._tem_time_do_app():
            from ..core.inputs import Input as _InputDoId
            try:
                self._publicar_o_proprio_id(
                    memoria_do_pet, _InputDoId(self.hwnd), log)
            except Exception as exc:
                log.warning("Não consegui publicar o próprio id: %s", exc)

        # TRAVA DE POSIÇÃO: salva a posição base IMEDIATAMENTE ao iniciar o APP,
        # usando a mesma leitura do diagnóstico (Memory.position()). Isso garante
        # que a posição seja salva no config mesmo se o resto da inicialização
        # falhar ou o processo for morto. Só no arranque, não no relogin. Com a
        # COORDENADA FIXA (16/10/2026), ela é a base e não se fotografa nada.
        if app.travar_posicao and not posicao_fixa.aplicar_no_arranque(
                self, app, memoria_do_pet, log):
            _capturar_a_base_do_app(self, app, memoria_do_pet, log,
                                         "diagnóstico direto")

        def pet_ativo() -> bool | None:
            """True/False/None -- e o `None` é o que preserva o modo cego."""
            if memoria_do_pet is None:
                return None
            try:
                if not memoria_do_pet.critical_ok():
                    return None
                return memoria_do_pet.pet_active()
            except Exception:
                return None

        # BARRA DE ATALHOS NA PÁGINA 1 -- na largada e antes de CADA volta.
        #
        # As teclas do APP apontam para os slots da página 1 tanto quanto as do
        # farm; na página errada elas disparam outra coisa, e nem o executor nem
        # o usuário percebem. Uma vez na largada não bastava: a sequência roda em
        # laço por horas, e basta um clique do usuário na barra para todas as
        # voltas seguintes saírem erradas.
        #
        # Montado AQUI e não dentro do executor para preservar o isolamento dele:
        # `modo_app` importa só `core.inputs` e continua assim. Este arquivo já
        # sabia abrir a janela do jogo, então é ele quem monta o clique.
        #
        # A regra vem de `core/hotbar`, NÃO de `bc/hotbar`: ela é sobre o JOGO, e
        # este caminho é o do APP. Enquanto morava só no `bc/`, o import daqui
        # apontava para `bot/` e falhava calado -- 44 voltas do APP rodaram com a
        # barra na página que estivesse (log de 31/08 a 01/09/2026).
        #
        # Entrada compartilhada: barra de atalhos + trava de posição. Criada
        # fora do try do hotbar para estar disponível mesmo se a garantia da
        # página 1 falhar.
        entrada = None
        largura: int = 0
        altura: int = 0
        garantir_barra: Callable[[], None] | None = None
        try:
            from ..core import hotbar
            from ..core.coords import coords_for_size
            from ..core.inputs import Input as _Input

            entrada = _Input(self.hwnd)
            largura, altura = entrada.client_size()
            ponto = coords_for_size(largura, altura).hotbar_page_up

            def garantir_barra() -> None:   # a tecla lida na hora: o jogo pode trocá-la
                hotbar.ir_para_a_pagina_1(
                    lambda p: entrada.left_click(p[0], p[1]), ponto, apertar=entrada.key,
                    tecla=self.account.settings.keys.hotbar_page_1 or "", pid=self.pid)

            garantir_barra()
        except Exception as exc:
            # Complemento: se não der para clicar, a macro roda como sempre rodou.
            garantir_barra = None
            log.warning("Não consegui garantir a página 1 da barra: %s", exc)

        # LIMPEZA DA BOLSA a cada N voltas (`AppConfig.apagar_lixo_a_cada`).
        #
        # Montada AQUI pelo mesmo motivo da barra de atalhos: o executor importa
        # só `core.inputs` e não sabe o que é `BotContext`, inventário ou
        # template. Quem sabe é este arquivo, que já cria o contexto para o BC.
        #
        # A tecla do inventário vem do jogo e é lida a cada limpeza, que antes relê
        # as teclas: é o ponto de releitura do APP (`chegada_ao_mundo`).
        continuar_app = partial(posicao_fixa.app_continua, self, app)  # parada imediata, 08/11/2026
        limpar_a_bolsa: Callable[[], None] | None = None
        try:
            from .app import deletador
            if deletador.ATIVADO:
                limpar_a_bolsa = chegada_ao_mundo.limpeza_que_rele_as_teclas(self, continuar_app)
        except Exception as exc:
            limpar_a_bolsa = None
            log.warning("Não consegui preparar a limpeza da bolsa: %s", exc)

        # Trava de posição: salvamos a posição inicial no config.json para persistência
        # entre execuções. O executor AGORA move o personagem de volta andando pelo
        # minimapa se ele sair da base. A base é salva no config a cada início do APP
        # PEDIDO PELO USUÁRIO -- Iniciar, ou religar o APP -- e restaurada do config
        # no relogin (`time_do_app.capturar_a_base_do_app`), permitindo que o usuário mude o
        # ponto base apenas parando e reiniciando o APP.
        base_pos: tuple[int, int] | None = None
        if app.travar_posicao:
            x = getattr(app, "_base_pos_x", 0)
            y = getattr(app, "_base_pos_y", 0)
            if x != 0 or y != 0:
                base_pos = (x, y)
                log.info("Trava de posição: base restaurada do config em %s", base_pos)
            else:
                log.info("Trava de posição: base ainda não salva no config (primeira execução)")
        else:
            log.info("Trava de posição: desligada por configuração.")

        # A ÂNCORA DO TIME -- 22/09/2026. Em time, o ponto inicial do LÍDER vale
        # para todos; SOLO NÃO MUDA NADA (as duas chamadas devolvem sem fazer
        # nada quando não há time -- ver `time_do_app`).
        #
        # As duas linhas juntas, e cada conta executa só a que é dela: o líder
        # publica e segue; o seguidor espera (com teto) e troca a base pela do
        # líder. Não existe caminho em que a mesma conta faça as duas.
        #
        # E A ÂNCORA VAI PARA O CONFIG TAMBÉM -- 23/09/2026, corrigindo o desenho
        # de ontem, que só trocava a base em memória "para não apagar o ponto
        # solo da conta".
        #
        # ESSE PONTO SOLO NÃO EXISTE. Cem linhas acima, TODO arranque do modo APP
        # pedido pelo usuário lê a posição atual do personagem e grava por cima
        # de `_base_pos_x/_base_pos_y` -- é assim que o usuário muda o ponto
        # base, parando e reiniciando o APP. (O relogin não é arranque: desde
        # 27/09/2026 ele mantém a base do config.) Então o que estava no config não era um
        # ajuste guardado: era a foto do arranque anterior. Gravar a âncora aqui
        # não apaga nada, e o próximo arranque solo sobrescreve sozinho com a
        # posição de quem está rodando.
        #
        # O QUE ISSO COMPRA é o config e o que o bot USA dizerem a mesma coisa.
        # Divergentes, qualquer leitor do config -- a tela, um diagnóstico, um
        # caminho de código que ninguém auditou -- responderia com um ponto que
        # o executor não está usando. Pedido do usuário: *"isso é para garantir
        # que não vai ter erro"*.
        if app.travar_posicao:
            _publicar_a_ancora(self, base_pos)
            ancora = _ancora_do_lider(self, continuar=continuar_app)
            if ancora is not None:
                base_pos = ancora
                app._base_pos_x, app._base_pos_y = ancora
                self.config.save()
                log.info("Trava de posição: base do config trocada pela âncora "
                         "do líder %s.", ancora)
                posicao_fixa.ir_ao_spot_ou_anotar(self, ancora, log)  # o membro vai também

        # Centro do minimapa para cliques de movimento (trava de posição).
        minimap_center: tuple[int, int] | None = None
        if app.travar_posicao and memoria_do_pet is not None:
            try:
                coords = coords_for_window(self.hwnd)
                if coords is not None:
                    minimap_center = coords.minimap_center
                    log.info("Trava de posição: centro do minimapa obtido %s", minimap_center)
                else:
                    log.warning("Trava de posição: não consegui obter coordenadas da janela")
            except Exception as exc:
                log.warning("Trava de posição: falha ao obter centro do minimapa: %s", exc)

        # Função para ler a posição atual do personagem (injetada no executor).
        def posicao_atual() -> tuple[int, int] | None:
            if memoria_do_pet is None:
                return None
            try:
                if not memoria_do_pet.critical_ok():
                    return None
                return memoria_do_pet.position()
            except Exception:
                return None

        # ==============================================================
        # A CURA DO APP -- as leituras, e a fábrica
        # ==============================================================
        #
        # Todas pela MESMA `memoria_do_pet` que o resto do modo APP já usa: um
        # `Memory` por conta, aberto uma vez. `None` em qualquer leitura é
        # "não sei", e a `CuraDoApp` sabe tratar -- ver `bot/app/cura.py`.
        #
        # `Memory` é COMPARTILHADO entre ecossistemas de propósito: "quanta vida
        # eu tenho" é pergunta sobre o JOGO, e o BC faz a mesma. Ver
        # `docs/decisoes/memoria-primeiro.md`, seção "Compartilhado e
        # específico".
        def _ler(funcao, *args):
            if memoria_do_pet is None:
                return None
            try:
                if not memoria_do_pet.critical_ok():
                    return None
                return funcao(*args)
            except Exception:
                return None

        def _ler_simples(funcao, *args):
            """Leitura sem o portão critical_ok() -- para flags que não dependem
            do estado do personagem (hp, posição). A flag de combate (in_battle)
            é um byte direto no struct do jogador; não faz sentido vetar a leitura
            porque a posição falhou."""
            if memoria_do_pet is None:
                return None
            try:
                return funcao(*args)
            except Exception:
                return None

        # A MESMA memória, guardada para quem pergunta de fora do closure --
        # hoje `_time_desfeito_no_jogo`. Um handle só por conta, como sempre.
        self._memoria_do_app = memoria_do_pet

        def vida_pct() -> float | None:
            return _ler(memoria_do_pet.vida_pct) if memoria_do_pet else None

        def em_batalha() -> bool | None:
            return _ler_simples(memoria_do_pet.in_battle) if memoria_do_pet else None

        def esta_sentado() -> bool | None:
            return _ler(memoria_do_pet.is_sitting) if memoria_do_pet else None

        # ==============================================================
        # O ALVO VEM PELO MESMO CAMINHO DO BC -- conserto de 26/08/2026
        # ==============================================================
        #
        # Pergunta do usuário: *"sobre o HP do target, está sendo analisado como
        # fazemos no Gun Witch? Pois lá funciona perfeitamente a análise do HP,
        # nome, level e todas as informações do mob."*
        #
        # NÃO ESTAVA, e a diferença era séria. O BC lê o alvo pelo `TargetHybrid`
        # (`core/target_hybrid.py`), que chama `Memory.alvo_atual()` DIRETO. O
        # APP passava as mesmas leituras pelo `_ler` daqui, e o `_ler` tem um
        # portão: `critical_ok()`.
        #
        # `critical_ok()` exige que `hp()`, `max_hp()` E `position()` DO
        # PERSONAGEM respondam. Nenhuma das três tem relação com o alvo -- e a
        # `position()` é uma cadeia de ponteiros que falha de vez em quando.
        # Uma leitura ruim da POSIÇÃO DO PERSONAGEM vetava a leitura do ALVO, e
        # o executor recebia `None`: o mesmo `None` de "a entidade sumiu do
        # array". Daí o APP cair na reserva e no escape de "alvo ilegível" em
        # situações em que o BC lia o mob inteiro sem hesitar.
        #
        # DE BRINDE, o `TargetHybrid` REABRE o processo quando o PID muda --
        # relogin troca o PID, e um handle guardado vira leitura de processo
        # morto, em silêncio.
        #
        # O portão continua valendo para o que ele foi feito: as leituras do
        # PERSONAGEM (vida, batalha, sentado, posição, pet).
        alvo_hibrido = self._alvo_hybrid

        def alvo_atual() -> dict | None:
            """Nome, HP exato, nível e posição -- a MESMA leitura do BC."""
            try:
                return alvo_hibrido.entidade_do_alvo(self.pid)
            except Exception:
                return None

        def id_do_alvo() -> int | None:
            """`0` = sem alvo. É a leitura mais barata do bot (~1 µs)."""
            try:
                return alvo_hibrido.id_do_alvo(self.pid)
            except Exception:
                return None

        teclas = self.account.settings.keys

        def cura_sem_parar(vida: float) -> bool:
            """CURA CONTÍNUA do líder: peço e sigo atacando. `True` = o modo vale.

            Decisão do usuário (25/11/2026): entra abaixo do "pedir cura" e
            fica na fila até o "parar a cura"; a Fada repassa a Cure Spell a
            cada 8 s (`fada_sem_parar`). Sem Fada de pé o modo não vale, e tudo
            volta ao fluxo de hoje.
            """
            app = self._dono_da_macro().settings.app
            fada_login = self._fada_do_meu_time()
            if not (app.cura_sem_parar and fada_login and mural.fada_de_pe(fada_login)):
                return False
            eu = self.account.login
            if vida >= float(app.cura_parar_pct):
                mural.cancelar_pedido(eu)
            elif vida < float(app.cura_pedir_pct) or mural.pedido_de(eu) is not None:
                mural.publicar_estado(eu, max_hp=_seguro_max_hp(),
                                      nick=(self.account.last_char_name or "").strip())
                mural.pedir_cura(eu, vida)
            return True

        def avisar_a_fada(vida: float) -> bool:
            """EM BATALHA o dano não para para esperar cura -- ele só AVISA.

            É o outro lado da ambulância (`fada._quem_esta_critico`): a Fada só
            pode priorizar quem ela SABE que está morrendo, e quem sabe a vida
            de uma conta é ela mesma. Sem esta linha a fila da Fada fica vazia
            durante a luta inteira -- `cura.socorro` é o único caminho de vida
            baixa em batalha, e ele só bebia poção.

            NÃO ESPERA NADA, ao contrário do `chamar_a_fada` logo abaixo: quem
            mata quem está batendo é a macro, e parar para esperar cura em
            batalha foi o que matou três personagens em 07/09/2026.

            E RETIRA O PEDIDO ao voltar para a faixa segura. Sem isso a conta
            ficaria na fila depois de a poção resolver, e a Fada iria clicar num
            retrato de alguém com vida cheia.
            """
            if cura_sem_parar(vida):
                return True       # a cura contínua já pediu (ou retirou)
            fada_login = self._fada_do_meu_time()
            if not fada_login or not mural.fada_de_pe(fada_login):
                return False
            pedir = float(self._dono_da_macro().settings.app.cura_pedir_pct)
            if vida <= hp_critico(pedir):
                mural.pedir_cura(self.account.login, vida)
            elif vida >= pedir:
                mural.cancelar_pedido(self.account.login)
            return False

        def chamar_a_fada(vida: float) -> bool:
            """Pede cura à Fada do time e espera. `False` = não há Fada, beba poção.

            A ESPERA SEGUE ENQUANTO A FADA BATE, e isso é decisão do usuário:
            o tempo de uma cura depende dos itens dela e até de crítico, então
            um teto curto mandaria beber poção no meio de uma cura que ia
            funcionar.

            MAS ELA DEIXOU DE SER INDEFINIDA em 04/09/2026. Fada VIVA e INCAPAZ
            era espera eterna: se a vítima não estivesse no painel do time (ou a
            cura simplesmente não pegasse), a Fada continuava batendo, a vítima
            continuava sentada, e nenhum dos dois tinha como sair. São três as
            saídas novas, todas medidas naquele levantamento:

              * a Fada AVISA que desistiu (`fada_desistiu_de`) -- antes ela só
                apagava o pedido, e a vítima republicava em 0,2 s, perdendo o
                lugar na fila e recomeçando o mesmo ciclo para sempre;
              * o TETO (`TETO_DA_ESPERA_PELA_FADA`) fecha o caso em que nem o
                aviso chega;
              * entrar em BATALHA sentada devolve a vítima à macro, pela regra
                do usuário: *"em batalha o personagem precisa estar atacando"*.
                Sentado apanhando é como um ferido vira um morto.

            Quem chega aqui já saiu de batalha e já voltou ao ponto inicial: é o
            `CuraDoApp` que garante os dois antes de chamar.
            """
            from . import mural

            fada_login = self._fada_do_meu_time()
            if not fada_login or not mural.fada_de_pe(fada_login):
                return False

            # O TIME DESFEITO NO JOGO -- 07/09/2026.
            #
            # Quando TODOS caem, o jogo desfaz a party sozinho. O mural continua
            # dizendo que existe uma Fada configurada e ela continua batendo (do
            # lado dela nada mudou), mas a cura em grupo depende da party: sem
            # ela, a Fada não tem retrato para clicar e a vítima esperaria o
            # teto inteiro por uma cura que não pode acontecer.
            #
            # A recriação automática do time não existe ainda; até existir, a
            # contingência é esta: confirmado o desfazimento, a conta se cura
            # sozinha com poção.
            if self._time_desfeito_no_jogo():
                log.warning(
                    "O time foi DESFEITO no jogo (o ponteiro diz que não há "
                    "party). A Fada %s não tem como curar em grupo — vou de "
                    "poção até o time voltar.", fada_login)
                return False

            # O MÁXIMO VAI JUNTO. A memória do time entrega o HP ATUAL de cada
            # companheiro, não o máximo -- quem sabe o próprio máximo é esta
            # conta, e sem ele a Fada não tem como calcular porcentagem.
            mural.publicar_estado(
                self.account.login,
                max_hp=_seguro_max_hp(),
                nick=(self.account.last_char_name or "").strip(),
            )
            mural.pedir_cura(self.account.login, vida)
            alvo = float(self._dono_da_macro().settings.app.cura_parar_pct)
            log.info("Pedi cura à Fada %s (vida %.0f%%, alvo %.0f%%).",
                     fada_login, vida, alvo)

            venci_em = time.monotonic() + TETO_DA_ESPERA_PELA_FADA
            try:
                while continuar_app():     # parada imediata, 08/11/2026
                    if mural.fada_desistiu_de(self.account.login):
                        mural.esquecer_desistencia(self.account.login)
                        log.warning("A Fada %s desistiu de mim — vou de poção.",
                                    fada_login)
                        return False
                    if time.monotonic() >= venci_em:
                        log.warning(
                            "Esperei %.0fs pela Fada %s e a vida não chegou ao "
                            "alvo — vou de poção.",
                            TETO_DA_ESPERA_PELA_FADA, fada_login)
                        return False
                    if em_batalha() is True:
                        # APANHANDO SENTADO: volto para a macro.
                        #
                        # `True` e não `False`: não é desistir da cura, é parar
                        # de apanhar de graça. No fim da volta seguinte eu peço
                        # de novo, e a poção continua reservada para quando não
                        # há Fada.
                        log.info("Entrei em batalha esperando a Fada — volto a "
                                 "atacar em vez de apanhar sentado.")
                        return True
                    if not mural.fada_de_pe(fada_login):
                        log.warning("A Fada %s parou de responder — vou de poção.",
                                    fada_login)
                        return False
                    if mural.fada_em_batalha(fada_login):
                        # A FADA ESTÁ APANHANDO: volto a atacar.
                        #
                        # Não é desistir da cura -- é a forma mais rápida de
                        # consegui-la. Parado, eu não ajudo; atacando, eu mato o
                        # que está batendo nela, e ela volta a curar. Decisão do
                        # usuário em 01/09/2026.
                        #
                        # `True` e NÃO `False`: `False` mandaria beber poção, e
                        # a poção continua reservada para quando não há Fada. Eu
                        # volto para a macro ainda ferido, e no fim da volta
                        # seguinte peço de novo -- se ela já tiver saído da
                        # briga, sou atendido.
                        log.info("A Fada %s entrou em batalha — volto a atacar "
                                 "para ajudá-la.", fada_login)
                        return True
                    atual = vida_pct()
                    if atual is not None:
                        # A VÍTIMA REPUBLICA A PRÓPRIA VIDA enquanto espera.
                        #
                        # É ela quem sabe: lê `hp` e `max_hp` do próprio
                        # personagem, com precisão de inteiro. A Fada lendo a
                        # vida do aliado pela struct do time depende de um
                        # offset que ainda não está confirmado -- e a primeira
                        # tentativa saiu errada (o campo lido era o MÁXIMO, e a
                        # Fada concluía "já está com 100%" sem curar nada).
                        #
                        # `pedir_cura` preserva a hora do 1º pedido (o lugar na fila).
                        mural.pedir_cura(self.account.login, atual)
                        if atual >= alvo:
                            log.info("Curado pela Fada (%.0f%%). Voltando à "
                                     "macro.", atual)
                            return True
                    pulso_do_time()   # fora do time a Fada não me cura: aceito o convite aqui
                    time.sleep(0.2)
            finally:
                mural.cancelar_pedido(self.account.login)
            return True

        def _seguro_max_hp():
            try:
                return memoria_do_pet.max_hp() if memoria_do_pet else None
            except Exception:
                return None

        # O ACEITADOR DO SEGUIDOR, montado uma vez. Ver
        # `time_do_app.aceitador_do_seguidor`: o `InviteAcceptor` vive num ramo
        # do laço que o modo APP nunca alcança, e a macro precisa aceitar
        # convite sem sair dela.
        _aceitar_convite, _fechar_o_aceitador = _aceitador_do_seguidor(self, continuar_app)
        vigia_do_sozinho = sozinho.VigiaDoSozinho(self, memoria_do_pet, fada=False, log=log)

        def pulso_do_time() -> None:
            """ESTOU DE PÉ + ACEITO CONVITE, na cadência das esperas fatiadas.

            As duas coisas juntas porque o problema era o mesmo: o que roda uma
            vez por volta não serve para nenhuma das duas. O sinal de vida vale
            30 s e uma volta passa disso (75 s presos no laço da poção, medido
            em 19/09/2026), e o líder espera poucos segundos por cada convite.

            Custa duas escritas em dicionário; só vira clique quando há convite
            anunciado.
            """
            _publicar_que_estou_de_pe(self, memoria_do_pet)
            if _aceitar_convite is not None:
                _aceitar_convite()
            censo_de_mobs.observar(self.account.login, memoria_do_pet)  # só lê
            vigia_do_sozinho.pulsar()   # presença + "fiquei sozinho" (levanta)
            _montar_time_do_app(self, memoria_do_pet, em_batalha(), so_se_mudou=True)

        def antes_de_cada_volta() -> None:
            """SINAL DE VIDA do seguidor + a barra de atalhos, por volta.

            O líder lê isto antes de convidar. O `max_hp` vai junto porque
            `publicar_estado` SUBSTITUI o estado e a Fada lê dele -- porquê e
            travas em `tests/test_sinal_de_vida_do_app.py`.
            """
            _publicar_que_estou_de_pe(self, memoria_do_pet)
            if garantir_barra is not None:
                garantir_barra()
            _montar_time_do_app(self, memoria_do_pet, em_batalha())

        def montar_cura(executor_do_app):
            """A fábrica. Recebe o executor porque a cura precisa dos métodos
            dele para voltar ao ponto inicial -- ver o parâmetro `cura` do
            `ExecutorDeMacro` para o porquê de ser fábrica e não objeto."""
            from .app.fada_dano import CuraDaFada

            return CuraDaFada(
                conta=self.account, memoria=memoria_do_pet,
                log=log,
                vida_pct=vida_pct,
                em_batalha=em_batalha,
                alvo_atual=alvo_atual,
                distancia_da_base=executor_do_app.distancia_da_base,
                voltar_para_base=executor_do_app.mandar_voltar_para_base,
                apertar=executor_do_app.input.key,
                esta_sentado=esta_sentado,
                # A FADA TEM PREFERÊNCIA SOBRE A POÇÃO -- e só existe em time.
                fada=chamar_a_fada if self._tem_time_do_app() else None,
                # E EM BATALHA ELA É AVISADA SEM SER ESPERADA -- ver `socorro`.
                avisar_a_fada=(avisar_a_fada if self._tem_time_do_app()
                               else None),
                # A BARRA DA TELA MANDA no gatilho -- e em time é a do líder;
                # sem a Fada online, menos o aprendido (`bot/barras_do_time`).
                pedir_pct=lambda: barras_do_time.pedir(self),
                parar_pct=lambda: barras_do_time.parar(self),
                # A TECLA DE POÇÃO É A DE FORA DE BATALHA. Medição do usuário:
                # personagens que rodam APP usam só essa, e ela NÃO funciona em
                # combate -- por isso a cura espera sair de batalha.
                #
                # `keys`, e NÃO `potions`: tecla descreve o JOGO e mora com as
                # outras teclas; `PotionConfig` guarda os LIMIARES (`hp_pct`,
                # `battle_hp_pct`). Foi essa troca que estourou em produção --
                # e só na hora da cura, porque o `lambda` só é avaliado ali.
                tecla_de_pocao=lambda: teclas.hp_potion,
                # A tecla de sentar é GLOBAL de propósito: descreve o JOGO, não
                # o ecossistema, como o resto das teclas.
                tecla_de_sentar=lambda: teclas.sit,
                continuar=continuar_app,   # parada imediata, 08/11/2026
                # A CURA É O TRECHO MAIS LONGO DO APP: cinco poções de 15 s são
                # 75 s sem uma volta de macro, e nesses 75 s a conta sumia do
                # mural e não atendia convite. Ver `cura._passo`.
                pulso_do_time=pulso_do_time,
            )

        self._status("Modo APP LIGADO (macro de teclado)")
        cave = self.account.cave_ligada
        if cave:
            self._status(
                "O farm da %s também está ligado nesta conta. Os dois disputariam o teclado, então o modo APP tem preferência e o farm fica parado enquanto ele estiver ligado.",
                cave.upper()
            )

        # ================================================================
        # CONFERIR SAÚDE NO MODO APP — o login/relogin é a BASE de todos os
        # ecossistemas, então todo ecossistema tem que perceber a queda
        # ENQUANTO roda.
        # ================================================================
        #
        # O DEFEITO QUE ISTO CONSERTA (18/08/2026): o modo APP é despachado no
        # topo do laço de `_operate` com `continue`, então o `watchdog.check()`
        # daquele laço NUNCA era alcançado enquanto o APP rodava. A única
        # conferência era `IsWindow` DEPOIS de `executor.rodar()` retornar --
        # ou seja, só pegava janela que já tinha morrido.
        #
        # Resultado medido: com 5 contas caindo juntas, as 4 de BC fecharam e
        # relogaram; a do APP ficou com a caixa "Connection interrupted" na
        # tela, apertando teclas contra ela. Corroboração nos dados: dos 19
        # prints em `logs/quedas/`, NENHUM é de conta APP.
        #
        # O template nunca foi o problema -- medido, ele casa a 0.973 na captura
        # daquela janela. O problema era ninguém olhar.
        #
        # É FUNÇÃO INJETADA e não `BotContext` no executor: o isolamento do
        # ecossistema (travado por `tests/test_ecossistemas.py`) exige que o
        # executor importe só `core.inputs`. Quem sabe o que é queda é o
        # supervisor, que já tem o `ctx` e já é quem decide qual ecossistema
        # roda.
        #
        # A CADÊNCIA é a mesma do BC (`VISUAL_CHECK_SECONDS`), e o teto vive
        # DENTRO do próprio `Watchdog`: chamar a cada volta não custa captura a
        # cada volta -- volta curta não fotografa, volta longa fotografa na
        # primeira oportunidade.
        # `avaliar_saude` e NÃO `Watchdog`: o watchdog recebe um `BotContext`, e
        # o modo APP não tem um de propósito (ver o docstring deste método). A
        # função recebe peças, então os dois caminhos usam a MESMA definição de
        # queda sem o APP passar a depender do estado do farm.
        templates_do_app = TemplateLibrary(Path("data") / "templates")
        ultima_olhada = [0.0]

        def _grade_da_comida_do_app() -> float | None:
            return getattr(
                self.account.settings.pet, "proxima_comida_em", 0.0) or None

        def conferir_saude() -> None:
            # O VIGIA GLOBAL PRIMEIRO: morto o cliente travado, esta
            # conferência só veria "processo sumiu" -- o efeito, não a causa.
            anuncio = sentinela.cobrar_a_queda(self.account.login)
            if anuncio is not None:
                chave_do_vigia, quadro_do_vigia, frase = anuncio
                ctx_do_vigia = getattr(self, "_ctx_atual", None)
                if ctx_do_vigia is not None:
                    ctx_do_vigia.ultima_queda = (chave_do_vigia, quadro_do_vigia)
                raise Disconnected(frase)

            agora = time.time()
            na_hora = agora - ultima_olhada[0] >= VISUAL_CHECK_SECONDS
            if na_hora:
                ultima_olhada[0] = agora
            motivo, quadro = avaliar_saude(
                self.pid, self.hwnd, bool(win32gui.IsWindow(self.hwnd)),
                templates_do_app if na_hora else None,
            )
            if motivo is DcReason.NONE:
                return
            # O HISTÓRICO DE QUEDAS TAMBÉM PASSA A VALER PARA O APP. Antes
            # nenhuma conta de APP aparecia nos registros -- não porque não
            # caíssem, mas porque ninguém percebia.
            chave = {DcReason.PROCESS_GONE: "processo",
                     DcReason.WINDOW_GONE: "janela",
                     DcReason.RECONNECT_DIALOG: "conexao"}.get(motivo)
            if chave:
                ctx_do_historico = getattr(self, "_ctx_atual", None)
                if ctx_do_historico is not None:
                    # O MESMO objeto que o `_run_session` lê -- ver onde ele é
                    # guardado. É o que faz a queda do APP virar cartão no
                    # Histórico de Quedas.
                    ctx_do_historico.ultima_queda = (chave, quadro)
            raise Disconnected(motivo.value)

        def declarar_queda(motivo: str) -> None:
            """O executor constatou que a entrada morreu. Vira queda de verdade.

            MESMO DESFECHO DE UMA JANELA FECHADA, e de propósito: a conta
            reloga e VOLTA SOZINHA para o modo em que estava (regra de login e
            relogin). Uma conta que não recebe tecla produz exatamente o mesmo
            que uma conta deslogada -- nada --, com a diferença de que a
            deslogada tem conserto automático.

            Ver `core/teclado_mudo.py`: só se chega aqui depois de duas teclas
            independentes mudas por 5 min, com mob vivo por perto, e depois de
            o ESC não ter resolvido.
            """
            ctx_do_historico = getattr(self, "_ctx_atual", None)
            if ctx_do_historico is not None:
                ctx_do_historico.ultima_queda = (motivo, None)
            raise Disconnected(motivo)

        def max_hp_do_time() -> int | None:
            """A vida MÁXIMA desta conta -- o critério de quem assume o time.

            Vida máxima e não vida atual: a atual oscila a cada golpe, e o time
            trocaria de líder no meio de uma luta. Sem memória devolve `None` e
            a eleição cai no desempate por ordem de login.
            """
            if memoria_do_pet is None:
                return None
            try:
                return memoria_do_pet.max_hp()
            except Exception:
                return None

        def alvo_e_aliado() -> bool:
            """O alvo atual é gente do meu time (inclusive eu)?

            A auto-seleção deixa a conta com ela própria selecionada, e alvo
            próprio passava por alvo válido -- a conta nunca mais TABava. Esta
            pergunta é o que desfaz isso de forma geral, e não só logo depois do
            F1: vale também se um clique ou um acidente puser um companheiro no
            alvo.
            """
            from . import mural

            try:
                return bool(mural.quem_e_o_id(id_do_alvo()))
            except Exception:
                # "NÃO SEI" NÃO É "ALIADO". Aliado faz a conta largar o alvo, e
                # uma leitura quebrada de vez a deixaria TABando para sempre,
                # sem atacar -- bot mudo é pior que o defeito (`CLAUDE.md`).
                # Falso volta ao comportamento de antes desta pergunta existir.
                return False

        def montar_sincronia(ex):
            """Fábrica: o executor recebe o objeto pronto e não conhece o mural.

            É SEMPRE injetada, mesmo sem time. Quem decide se há largada é a
            própria sincronia, a cada volta -- assim montar ou desfazer um time
            com o bot rodando passa a valer sem religar nada.
            """
            dono = self._dono_da_macro()
            modo = dono.settings.app.time_modo
            # Em modo individual cada conta mantém seu ritmo e seu alvo.
            if modo == "individual":
                modo = "copiar"
            return SincroniaDoTime(
                ex,
                login=self.account.login,
                lider=dono.login,
                # O MODO É DO LÍDER: é ele quem monta o time, e um seguidor com
                # modo próprio faria duas contas do mesmo time discordarem
                # sobre o que "sincronizado" significa.
                modo=modo,
                membros=self._membros_do_time,
                max_hp=max_hp_do_time,
                log=log,
                sozinho=vigia_do_sozinho if memoria_do_pet else None,
            )

        def conta_dona_da_macro():
            dono = self._dono_da_macro()
            return (self.account
                    if dono.settings.app.time_modo == "individual"
                    else dono)

        def fonte_dos_passos():
            return conta_dona_da_macro().settings.app.passos_ativos

        def montar_o_ciclo_da_morte(executor_do_app):
            """As peças do `CicloDaMorte`. Fábrica, como a cura e a Fada.

            A MONTAGEM MORA EM `bot/morte.py`, ao lado do ciclo que ela serve --
            este arquivo está no teto da catraca de tamanho, e a montagem não
            precisa de nada que só o supervisor saiba além do próprio `self`.
            """
            from .morte import montar_para_o_app

            return montar_para_o_app(
                self, executor_do_app, entrada,
                vida_pct=vida_pct, em_batalha=em_batalha,
                esta_sentado=esta_sentado, tecla_de_sentar=teclas.sit)

        executor = ExecutorDeMacro(
            hwnd=self.hwnd,
            # A MACRO PODE SER EMPRESTADA. Num time, o seguidor roda as linhas
            # do LÍDER -- e a leitura é feita a cada volta, então editar a
            # macro do líder com o time rodando vale na largada seguinte, o
            # mesmo contrato que `app.enabled` já tem.
            fonte_dos_passos=fonte_dos_passos,
            continuar=lambda: posicao_fixa.app_continua(self, app),
            log=log,
            pausado=lambda: self.pause_event.is_set(),
            pet_ativo=pet_ativo,
            tecla_do_pet=self.account.settings.keys.pet_summon,
            # Alimentação do pet: a mesma configuração do BC, via PetFeeder
            # compartilhado. O executor é cego e só aperta a tecla quando o
            # intervalo vence; se a tecla estiver vazia, ignora silenciosamente.
            tecla_do_pet_food=getattr(
                self.account.settings.keys, "pet_food", "") or "",
            feed_every_minutes=lambda: (
                getattr(self.account.settings.pet, "feed_every_minutes", 60)),
            feed_on_start=getattr(
                self.account.settings.pet, "feed_on_start", False),
            # A GRADE DA COMIDA SOBREVIVE A REINÍCIO -- conserto de 27/08/2026.
            #
            # O APP era reconstruído a cada relogin e a cada religar do modo, e
            # nascia sem grade: medido no log, 12 reinícios em 88 minutos e ZERO
            # refeições em 123 minutos com intervalo de 51. O BC nunca teve o
            # problema porque já lia e gravava `proxima_comida_em`; agora os dois
            # ecossistemas usam o MESMO destino, pela mesma função do `core`.
            #
            # As funções moram aqui porque `bot/` é quem conhece `BotConfig` --
            # o executor continua cego, importando só `core.*`.
            grade_da_comida=_grade_da_comida_do_app,
            gravar_grade_da_comida=self._gravar_grade_da_comida_do_app,
            antes_da_volta=antes_de_cada_volta,
            catar_o_chao=LootDoChao(lambda: getattr(self, "_ctx_atual", None)).cuidar,
            conferir_saude=conferir_saude,
            declarar_queda=declarar_queda,
            pulso_do_time=pulso_do_time,
            limpar_a_bolsa=limpar_a_bolsa,
            # FUNÇÃO, e não número: mudar o "a cada N voltas" na interface com o
            # bot rodando passa a valer na volta seguinte, sem religar nada.
            voltas_por_limpeza=lambda: int(
                getattr(app, "apagar_lixo_a_cada", 0) or 0),
            # Trava de posição: função para ler posição e centro do minimapa.
            posicao_atual=posicao_atual if app.travar_posicao else None,
            minimap_center=minimap_center if app.travar_posicao else None,
            # Posição base salva no config (pode ser None na primeira execução).
            base_pos=base_pos,
            travar_posicao=app.travar_posicao,
            shuffle_apos_n_voltas=app.shuffle_apos_n_voltas,
            # A LONJURA é a do líder no time (25/11/2026), lida ao vivo da tela.
            raio_do_perimetro=lambda: self._dono_da_macro().settings.app.raio_do_perimetro,
            # A CURA e o ALVO. Sem memória legível a cura fica inerte e o APP
            # roda exatamente como antes -- é o mesmo contrato do pet.
            cura=montar_cura if memoria_do_pet is not None else None,
            # O CICLO DA MORTE. Sem memória não há como saber que morreu, e aí
            # o APP roda cego como sempre rodou -- mesmo contrato da cura.
            morte=(montar_o_ciclo_da_morte
                   if memoria_do_pet is not None else None),
            alvo_atual=alvo_atual if memoria_do_pet is not None else None,
            # O TAB DEIXOU DE SER LINHA DA MACRO: o bot lê o id do alvo e só
            # aperta quando não há nenhum. Ver `_garantir_alvo` no executor.
            id_do_alvo=id_do_alvo if memoria_do_pet is not None else None,
            tecla_de_alvo=lambda: teclas.next_target,
            # A FLAG DE COMBATE -- a RESERVA de "o mob morreu?" para quando o
            # HP do alvo fica ILEGÍVEL (a entidade sai do array e o id continua
            # respondendo). É a MESMA leitura que a cura já usa: um `Memory`
            # por conta, aberto uma vez. Ver
            # `USAR_COMBATE_COMO_RESERVA_DE_MORTE` no executor.
            em_batalha=em_batalha if memoria_do_pet is not None else None,
            # A VIDA DO PERSONAGEM -- a observação de depois da morte usa a
            # QUEDA dela como prova positiva de que há outro mob batendo. A
            # MESMA leitura que a cura já usa.
            vida_pct=vida_pct if memoria_do_pet is not None else None,
            # A VIZINHANÇA -- só diagnóstico. É ela que separa "o spot esvaziou"
            # de "a tecla não chega ao jogo" quando o TAB para de responder.
            mobs_por_perto=(
                (lambda: vizinhanca.contar(memoria_do_pet))
                if memoria_do_pet is not None else None),
            # A LINHA 0 DA MACRO: o tempo depois do TAB. Função e não número,
            # pelo mesmo motivo de `fonte_dos_passos` -- mudar na tela com o bot
            # rodando passa a valer na volta seguinte.
            # A LARGADA DO TIME. Ver `bot/app/sincronia.py`.
            sincronia=montar_sincronia,
            # ALVO ALIADO NÃO É ALVO. Quem responde é o mural: se o id do alvo
            # atual pertence a alguém que publicou o próprio id, é gente do
            # time -- eu mesmo (depois da auto-seleção) ou um companheiro.
            #
            # `None` fora de time: sem time ninguém publica id, a pergunta não
            # tem como ser respondida, e o executor nem a faz.
            alvo_e_aliado=alvo_e_aliado if self._tem_time_do_app() else None,
            espera_depois_do_tab_ms=lambda: (
                conta_dona_da_macro().settings.app.espera_depois_do_tab_ms),
            # ==========================================================
            # A SEGUNDA PORTA: A VIDA DO ALVO PELA TELA
            # ==========================================================
            #
            # Medição de 26/08/2026: mobs VIVOS e inteiros existem na memória
            # e NÃO são alcançáveis pela janela que `_procurar_entidade` varre
            # (ver `docs/decisoes/alvo-o-que-esta-medido.md`, item 41).
            # Enquanto o array de verdade não for achado, a barra desenhada é
            # a única fonte que responde por esses mobs.
            #
            # `TargetHybrid.vida_pela_tela` e não o `ler()`: aquele guarda
            # estado (`_ultimo_id`) para saber que o alvo trocou, e chamá-lo
            # de novo só pela barra estragaria esse estado.
            #
            # QUEM CONTROLA A CADÊNCIA É O EXECUTOR (`INTERVALO_MINIMO_DA_TELA`
            # e `LINHAS_ANTES_DE_OLHAR_A_TELA`): aqui só se entrega a função.
            vida_do_alvo_pela_tela=(
                (lambda: alvo_hibrido.vida_pela_tela(self.hwnd))
                if memoria_do_pet is not None else None),
            # UM POR CONTA, que atravessa o relogin: é o que faz valer o teto
            # de relogins do teclado mudo (achado A5, 27/09/2026).
            teclado_mudo_da_conta=self._teclado_mudo_da_conta,
        )
        tab_pelo_jogo.ligar(executor.input, lambda: self.pid, lambda: teclas.next_target,
                            usar_o_jogo=lambda: not self._teclado_mudo_da_conta.suspeita())

        # Se não temos posição base salva no config e travar_posicao está ligado,
        # lê da memória AGORA e persiste imediatamente. Assim, mesmo se o processo
        # for morto, a posição inicial fica salva para a próxima execução.
        # O executor também salva a base se vier None, mas fazemos aqui também
        # para garantir que o config seja atualizado antes do executor rodar.
        if app.travar_posicao and base_pos is None:
            _capturar_a_base_do_app(self, app, memoria_do_pet, log,
                                         "antes do executor")

        # O TIME ANTES DA MACRO -- 16/09/2026. *"Quando eu iniciar o APP e for
        # um líder, tem que verificar também se está em time, pois às vezes eu
        # posso abrir o BlazesBot depois de estar com as contas logadas."*
        #
        # `no_arranque=True` porque a cadência NÃO começa zerada: o relógio dela
        # é deste supervisor, que sobrevive ao ligar/desligar do modo APP. Sem
        # isso, religar dentro de 60 s entra na macro sem conferir o time --
        # justo quando o usuário acabou de mexer nele (medido em 19/09/2026).
        if not _montar_time_antes_da_macro(self, memoria_do_pet, em_batalha()):
            # Só o Parar volta False: desde 16/10/2026 o líder convida quem
            # está de pé e larga com o time que há; quem falta entra pela
            # cadência (`time_do_app.ESPERAR_O_TIME_COMPLETO_NO_ARRANQUE`).
            return

        # E O SEGUIDOR NÃO SE MEXE ANTES DE ESTAR NO TIME -- 19/09/2026.
        # *"Quando eu starto a função APP por um líder, a primeira coisa que
        # deve ser vista, antes de qualquer um se mexer, é verificar e montar o
        # team."* Cada conta tem o seu supervisor e as threads arrancam juntas:
        # sem esta espera o seguidor larga na frente. O líder passa direto.
        _esperar_o_lider_montar(self, memoria_do_pet, _aceitar_convite,
                                em_batalha())
        posicao_fixa.ir_depois_do_time(self, log)  # TIME_ANTES_DA_VIAGEM

        try:
            with volta_ao_ponto.perfeicao(self._posicao_perfeita):
                executor.rodar()
        finally:
            if _fechar_o_aceitador is not None:
                try:
                    _fechar_o_aceitador()
                except Exception:
                    pass
            # SAIR DO MURAL. Sem isto a conta que parou continuaria publicada por
            # `ESTADO_VALIDO_SEGUNDOS`, com o time esperando a largada dela, e o
            # pedido de cura sem dono prenderia a Fada até o relogin.
            mural.esquecer_estado(self.account.login)
            mural.cancelar_pedido(self.account.login)
            sozinho.presenca_do_time.sair(self.account.login)
            # A ÂNCORA MORRE COM O LÍDER. Deixá-la publicada faria o seguidor
            # que religasse depois ancorar num ponto de uma sessão que acabou --
            # e o líder pode ter mudado de lugar no meio. Em quem não é líder
            # isto não faz nada: a chave do mural é o login DELE.
            mural.esquecer_ancora(self.account.login)
            if executor.sincronia is not None:
                log.info("Modo APP encerrado -- %s", executor.sincronia.resumo())
                if executor.sincronia.sou_o_lider():
                    mural.esquecer_largada(self.account.login)
                    mural.esquecer_passo(self.account.login)
            # Fecha o handle do processo em qualquer saída. Sem o `finally`, uma
            # exceção no laço deixaria um handle aberto por sessão de modo APP --
            # e o modo APP é reiniciado a cada volta do laço de vida.
            if memoria_do_pet is not None:
                try:
                    memoria_do_pet.close()
                except Exception:
                    pass
            # O PONTEIRO GUARDADO MORRE COM O HANDLE. Deixá-lo apontando para
            # uma memória fechada faria `_time_desfeito_no_jogo` ler lixo -- e
            # lixo aqui desligaria a Fada do time inteiro.
            self._memoria_do_app = None
            # O `TargetHybrid` abre o PRÓPRIO handle (o mesmo arranjo do BC, que
            # tem o `ctx.memory` de um lado e o híbrido do outro). Fechar aqui,
            # no mesmo `finally`, pelo mesmo motivo.
            try:
                alvo_hibrido.fechar()
            except Exception:
                pass

        if not win32gui.IsWindow(self.hwnd):
            raise Disconnected("janela do cliente fechada durante o modo APP")
        if not app.enabled:
            # Religar o APP é arranque do usuário: a próxima entrada fotografa
            # a base de novo (é assim que ele muda o ponto sem parar o bot).
            self._base_do_app_capturada = False
            self._status("Modo APP desligado")


    # -- laço de vida ------------------------------------------------------

    def run(self) -> None:
        # Primeira coisa: registrar que a thread realmente começou. Sem esta
        # linha, uma falha antes do primeiro log deixava o bot silencioso e sem
        # pista nenhuma do que aconteceu.
        self._status("supervisor iniciado")
        # TELEMETRIA. Aqui e nao no `main`, porque este e o unico ponto por onde
        # TODO ecossistema passa -- e a thread ja e a da conta, entao o carimbo
        # sai certo sem ninguem precisar passar o login adiante.
        cronometro_mod.ligar()
        cronometro_mod.marcar_a_conta(self.account.login)
        # E O PACOTE INTEIRO, uma vez por processo. Aqui e nao no import porque
        # 56 arquivos de teste leem `inspect.getsource` de metodos reais -- um
        # wrapper no lugar do metodo quebraria os 56 de uma vez. Ver
        # `core/instrumentacao.py`. Nao empilha embrulho, mas o supervisor
        # seguinte reembrulha as APOSENTADAS (voltaram a ser a original).
        instrumentacao.instrumentar_tudo()

        # PÕE A CONTA SOB O VIGIA GLOBAL (`bot/sentinela.py`), uma vez, para a
        # EXECUÇÃO inteira -- aqui e não em `_run_session`, porque a conta passa
        # o tempo ruim FORA de uma sessão: backoff, espera de login, ociosa.
        # A fonte é FUNÇÃO porque pid e hwnd trocam a cada relogin.
        sentinela.vigiar(
            self.account.login,
            fonte=lambda: (self.pid, self.hwnd),
            avisar=self._status,
            em_sessao=lambda: not self._login_em_curso,
        )
        # A FAXINA DE PETS (`bot/faxina_de_pets.py`): mesma fonte, thread própria.
        faxina_de_pets.vigiar(
            self.account.login,
            fonte=lambda: (self.pid, self.hwnd),
            em_sessao=lambda: not self._login_em_curso,
            fix_1=lambda: patch_do_cliente.FIX_1 in self.config.pet_fixes(),
        )

        self.tentativas_de_login = 0
        stopped = False
        try:
            while not self.stop_event.is_set():
                try:
                    self._run_session()
                    self._status("Rotina concluída")
                    return

                except (StopRequested, StopDuringLogin):
                    # Parada pedida pelo usuário: NÃO encerra o cliente.
                    stopped = True
                    self._status("Parada solicitada — o jogo continua aberto")
                    return

                except BadCredentials as exc:
                    # SENHA ERRADA É A ÚNICA FALHA DE LOGIN QUE MAIS TENTATIVAS
                    # NÃO RESOLVEM -- e cada recusa é uma tentativa registrada
                    # NO SERVIDOR, que é o caminho para a conta bloqueada. Aqui
                    # o custo de insistir não é tempo, é a conta.
                    #
                    # DESATIVA A CONTA E GRAVA. Antes o supervisor só encerrava:
                    # a thread morria e a conta sumia da execução sem que nada
                    # na tela dissesse que ela tinha morrido -- e na execução
                    # seguinte ela voltava a queimar as mesmas cinco recusas.
                    #
                    # Com `enabled = False` persistido, a conta DESMARCADA na
                    # interface É o aviso: ela não tenta mais sozinha, e
                    # reativar é o mesmo clique com que você confere a senha.
                    self.account.enabled = False
                    self._bloqueio = str(exc)
                    try:
                        self.config.save()
                    except Exception as erro:
                        self.log.warning(
                            "Não consegui salvar a configuração: %s", erro)
                    self._status(
                        "CONTA DESATIVADA: %s Corrija a senha na edição da conta e marque 'ativa' de novo para voltar a tentar.",
                        exc
                    )
                    self._teardown()
                    return

                except LoginRenderStale as exc:
                    # SEM ÂNCORA OU CONFIRMAÇÃO VISUAL, a área cliente pode
                    # estar no tamanho certo enquanto o renderizador conserva
                    # o estado anterior. O usuário observou que o primeiro
                    # ajuste de tamanho funciona, os seguintes falham na mesma
                    # janela, e a renderização só volta a atualizar com um
                    # novo processo. Mas o cliente é preservado: o ajuste é
                    # feito uma única vez (na primeira abertura) e o backoff
                    # recomeça sobre a mesma janela.
                    self.tentativas_de_login += 1
                    self.log.warning(
                        "Falha de renderização/posicionamento antes das credenciais: "
                        "conta=%s, PID=%s, HWND=%s, motivo=%s",
                        self.account.login, self.pid, self.hwnd, exc)
                    self._status(
                        "Renderização do login não atualizou: %s. Preservando o cliente e tentando novamente.",
                        exc)
                    if self.stop_event.is_set():
                        stopped = True
                        return

                    # O ajuste de janela basta uma vez por processo. Em
                    # tentativas subsequentes sobre a MESMA janela,
                    # `garantir_area_cliente_minima` já não é chamada
                    # (veja LoginSequence.redimensionar), então a tela
                    # volta a atualizar normalmente. A recuperação aqui é
                    # apenas soltar o controle para dar lugar ao próximo
                    # login; o cliente continua aberto.
                    self._teardown()

                    # Falha de renderização NÃO É QUEDA — o cliente está vivo
                    # e a próxima tentativa vai funcionar (janela já foi
                    # redimensionada). Espera mínima para dar tempo da tela
                    # atualizar, SEM backoff exponencial.
                    delay = 2.0
                    self._status("Tentando login novamente em %.0fs", delay)
                    self._sleep_interruptible(delay)

                except ClientClosed as exc:
                    # A janela morreu (pelo jogo ou porque você fechou). Libera o
                    # registro para que a próxima volta abra UM cliente novo, e
                    # apenas um: o PID antigo é esquecido aqui.
                    # O próprio JOGO se fechou -- não fomos nós. A recuperação
                    # de renderização desatualizada não encerra o cliente nem
                    # tem tratamento aqui; ela preserva a janela (veja acima).
                    self.tentativas_de_login += 1
                    self._status("%s. %s", exc, self._contar_relogin())
                    self._registrar_queda_no_login()
                    self._release()  # o processo já morreu, nada a matar
                    delay = backoff_delay(self.tentativas_de_login,
                                          self.config.relogin_backoff_cap)
                    self._status("Reabrindo em %.0fs", delay)
                    self._sleep_interruptible(delay)

                except Disconnected as exc:
                    self.tentativas_de_login += 1
                    if guardas_da_sessao.a_queda_esta_confirmada(self):
                        self._status("Desconexão detectada: %s. %s",
                                     exc, self._contar_relogin())
                        # AQUI o cliente é encerrado por queda confirmada na
                        # sessão ativa. A janela não está logada nem na fila,
                        # então ela não vale nada e ainda atrapalha -- o supervisor a
                        # reconheceria como "sua" na volta seguinte e ficaria
                        # preso nela. Ver `_encerrar_caido`. `_encerrar_caido` ->
                        # `_release` é quem apaga o anúncio do vigia. Um só
                        # lugar, para os cinco caminhos de morte.
                        self._encerrar_caido("Sessão caída")
                    else:
                        # LEITURA RUIM COM O CLIENTE VIVO NÃO É QUEDA: solta o
                        # controle sem fechar o jogo, e a sessão seguinte readota
                        # a janela já logada (~1 s, como no "Erro inesperado").
                        self._status(
                            "%s -- mas o cliente segue vivo e sem aviso de queda: solto o controle SEM fechar o jogo e readoto a janela.",
                            exc)
                        self._teardown()
                    delay = max(backoff_delay(self.tentativas_de_login,   # + escada do "sozinho"
                                              self.config.relogin_backoff_cap),
                                sozinho.espera_antes_de_relogar(self.account.login))
                    self._status("Aguardando %.0fs antes de religar", delay)
                    self._sleep_interruptible(delay)

                except LoginError as exc:
                    self.tentativas_de_login += 1
                    self._status("Falha de login: %s", exc)
                    if self.stop_event.is_set():
                        stopped = True
                        return
                    self._teardown()
                    delay = backoff_delay(self.tentativas_de_login,
                                          self.config.relogin_backoff_cap)
                    self._status("Nova tentativa em %.0fs", delay)
                    self._sleep_interruptible(delay)

                except Exception as exc:
                    self.tentativas_de_login += 1
                    self.log.exception("Erro inesperado na sessão: %s", exc)
                    self._problema = f"erro inesperado na sessão: {exc}"
                    if self.stop_event.is_set():
                        stopped = True
                        return
                    self._teardown()
                    delay = backoff_delay(self.tentativas_de_login,
                                          self.config.relogin_backoff_cap)
                    self._sleep_interruptible(delay)

                # NÃO EXISTE MAIS UM `else:` AQUI. Ele zerava o contador e era
                # código morto: o `try` acima termina em `return`, então o `else`
                # do `try/except` nunca era alcançado. Quem zera agora é
                # `_run_session`, no instante em que o login conclui.

        except (StopRequested, StopDuringLogin):
            stopped = True
            self._status("Parada solicitada — o jogo continua aberto")

        # A REDE DE BAIXO. Sem ela, uma exceção que escapasse do laço matava a
        # thread SEM UMA LINHA DE LOG -- o supervisor sumia e a interface só
        # mostrava que a conta parou de andar. É a assinatura de "fechou sozinho
        # sem erro claro".
        #
        # O laço acima já trata quase tudo, mas há dois caminhos que passavam por
        # fora dele: uma exceção levantada DENTRO de um `except` (por exemplo
        # `_teardown()` falhando durante a recuperação de um erro) e qualquer
        # `BaseException` que não seja `Exception`.
        except BaseException as exc:
            try:
                self.log.exception(
                    "Falha fatal no supervisor, fora do laço de sessão: %s", exc)
                self._status("PARANDO por falha inesperada: %s", exc)
            except Exception:
                pass
        finally:
            # SAI DA VIGILÂNCIA: sem isto o vigia mataria o cliente que o
            # usuário acabou de assumir na mão.
            try:
                sentinela.esquecer(self.account.login)
            except Exception:
                pass
            try:
                faxina_de_pets.esquecer(self.account.login)
            except Exception:
                pass
            # CADA PASSO DE ENCERRAMENTO NO SEU PRÓPRIO `try`. Antes, uma falha
            # aqui -- `_teardown` numa janela que já morreu, por exemplo --
            # substituía o encerramento inteiro e a última linha nunca era
            # escrita. Encerrar é justamente o que não pode falhar em silêncio.
            try:
                if stopped or self.stop_event.is_set():
                    # Solta o controle sem tocar no cliente.
                    self._release()
                else:
                    self._teardown()
            except Exception:
                self.log.exception("Falha ao encerrar o supervisor")
            try:
                self._status(
                    "Encerrado. Runs: %s, relogins: %s",
                    self.total_runs, self.relogin_count)
            except Exception:
                pass
