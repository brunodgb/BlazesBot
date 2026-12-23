"""O GERENTE de todas as contas: sobe um `AccountSupervisor` por conta ativa,
para todos, e publica o resumo que a tela lê (`summary`).

Saiu do `supervisor.py` em 06/10/2026 por RESPONSABILIDADE: o supervisor
cuida de UMA conta; este módulo cuida do conjunto. Foi o teto de linhas
(`tests/test_quality_gates_python.py`) que pediu a divisão.
"""
from __future__ import annotations

import logging
import threading
import time

from ..config import CAVE_HOLLOW, BotConfig
from ..core import stats_diarias
from ..core.bolsa_pela_memoria import ultima_vaga
from ..core.entidades import nivel_plausivel
from ..core.fonte_do_windows import suavizacao_de_fonte
from . import emprestimo, guardas_da_sessao, quests_do_dia
from .supervisor import (
    AccountSupervisor,
    StatusCallback,
)


def _tempo_rodando(sup) -> dict:
    """O TEMPO RODANDO de hoje, ao vivo: o gravado + o pedaço ainda não gravado.

    Os dois numa chave só, lidos no mesmo instante: vindos de chamadas
    separadas, a gravação de 60 em 60 s faria o relógio da tela pular.
    `rodando_ativo` diz se a cave está ligada agora (a tela extrapola).
    """
    desde = getattr(getattr(sup, "_ctx_atual", None), "tempo_rodando_desde", None)
    try:
        gravado = stats_diarias.ultimos_dias(stats_diarias.chave(sup.account), 1)[0][1].get(
            "tempo_rodando_seconds", 0.0)
    except Exception:
        gravado = 0.0
    pendente = max(0.0, time.time() - desde) if desde else 0.0
    return {"rodando_hoje": gravado + pendente, "rodando_ativo": desde is not None}


# O selo de Hollow só aparece acima deste nível (usuário, 10/12/2026: "só coloca
# esse selo para contas com personagens acima do lvl75").
NIVEL_DO_SELO_DO_HOLLOW = 75


def _selo_do_hollow(sup) -> dict | None:
    """O selo da lista de contas: quantos Hollow a conta fez hoje, e o LW e a Super
    Skill (usuário, 10/12/2026). Fora do APP (líder ou seguidora) e com o nível LIDO
    acima de 75; sem leitura do nível, sem selo ("não sei" não vira aviso)."""
    conta = sup.account
    if conta.settings.app.enabled or emprestimo.lider_do_app(sup.config, conta.login):
        return None
    ctx = getattr(sup, "_ctx_atual", None)
    try:
        nivel = ctx.memory.level() if ctx is not None and sup.pid else None
    except Exception:
        nivel = None
    if not nivel_plausivel(nivel) or nivel <= NIVEL_DO_SELO_DO_HOLLOW:
        return None
    h, hoje = conta.settings.hollow, quests_do_dia.hoje()
    return {"feitas": h.quests_feitas_hoje if h.quests_feitas_data == hoje else 0,
            "limite": quests_do_dia.LIMITE_DO_HOLLOW, "nivel": nivel,
            "lw": h.lw_feito_data == hoje, "ss": h.ss_feito_data == hoje}


def _janela_viva(hwnd: int | None) -> bool:
    """O handle em cache ainda aponta para uma janela? Barato e tolerante.

    O `hwnd` guardado no supervisor sobrevive à morte da janela até o laço
    perceber, e nessa fresta a interface pintava a conta de VERDE com o
    personagem fora do jogo (achado na revisão). `IsWindow` é syscall local; uma
    por conta a cada 1,5 s não aparece em medição nenhuma.

    Erro aqui NUNCA pode derrubar o resumo -- ele alimenta a tela inteira. Sem
    resposta, responde o que o handle diz.
    """
    if not hwnd:
        return False
    try:
        from ctypes.wintypes import HWND

        from ..core.inputs import user32
        return bool(user32.IsWindow(HWND(int(hwnd))))
    except Exception:
        return True


class BotManager:
    """Coordena um supervisor por conta habilitada."""

    def __init__(self, config: BotConfig, on_status: StatusCallback | None = None) -> None:
        self.config = config
        self.on_status = on_status
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.supervisors: list[AccountSupervisor] = []
        self.max_runs: int | None = None
        # "Rodando" espelha a INTENÇÃO do usuário, não a saúde das threads:
        # True desde o start() até o stop() (ou até não sobrar conta habilitada).
        self._ativo = False
        # UMA SINCRONIZAÇÃO POR VEZ (revisão de 27/09/2026): cada chamada JS roda
        # numa thread, e duas sobrepostas subiam dois supervisores para a mesma
        # conta. Reentrante porque o `start` sincroniza com ela na mão.
        self._trava_da_sincronia = threading.RLock()

    def start(self, max_runs: int | None = None) -> list[str]:
        log = logging.getLogger("blazes.gerenciador")
        emprestimo.limpar()          # Parar/Iniciar no mesmo processo
        log.info("=" * 60)
        log.info("INICIANDO — %s conta(s) na configuração", len(self.config.accounts))
        for conta in self.config.accounts:
            log.info(
                "  conta '%s': ativa=%s | BC farm=%s | servidor=%s | "
                "posição=%s | senha=%s | último personagem=%r",
                conta.login or "(sem login)", conta.enabled, conta.bc_farm,
                conta.server, conta.position,
                "definida" if conta.password_enc else "VAZIA",
                conta.last_char_name,
            )
        log.info("Pasta do jogo: %s", self.config.pasta_do_jogo)
        # O horário de 30 FPS: um vigia por processo, lendo a config ao vivo.
        from ..core import fps_do_cliente
        from .watchdog import client_pids
        fps_do_cliente.iniciar_vigia(lambda: self.config, client_pids,
                                     logging.getLogger("blazes"))
        # Os modelos de texto dependem desta configuração (ver o módulo).
        log.info("Suavização de fonte do Windows: %s", suavizacao_de_fonte())

        problemas = self.config.validate()
        if problemas:
            log.error("Configuração recusada — %s problema(s):", len(problemas))
            for p in problemas:
                log.error("   • %s", p)
            return problemas

        log.info("Configuração validada sem problemas")
        self.stop_event.clear()
        self.pause_event.clear()
        # A partir daqui o bot está "ativo" (o usuário clicou em Iniciar), mesmo
        # que os supervisores ainda estejam logando/relogando ou esperando memória.
        with self._trava_da_sincronia:
            self._ativo = True
            self.supervisors = []
            self.max_runs = max_runs
            iniciadas = self.sync_accounts()
        if not iniciadas:
            log.error(
                "NENHUM supervisor foi iniciado. Isso não deveria acontecer com "
                "a configuração validada — veja as linhas de 'sincronizando' "
                "acima para entender qual conta foi descartada e por quê."
            )
        return []

    # -- contas em tempo real ---------------------------------------------

    def sync_accounts(self) -> list[str]:
        """Alinha os supervisores com as contas ativas -- uma sincronização por vez."""
        with self._trava_da_sincronia:
            return self._sincronizar_as_contas()

    def _sincronizar_as_contas(self) -> list[str]:
        """Alinha os supervisores em execução com as contas ativas.

        Chamado sempre que a lista de contas muda na interface. É o que permite
        cadastrar uma conta com o bot já rodando: basta marcá-la como ativa e
        ela entra no ar, sem parar as demais.

        Conta ativada -> ganha supervisor e faz login.
        Conta desativada -> só o supervisor dela é encerrado.
        """
        log = logging.getLogger("blazes.gerenciador")
        if self.stop_event.is_set():
            log.info("sincronizando: parada já solicitada, nada a fazer")
            return []

        iniciadas: list[str] = []
        todas = self.config.accounts
        # SEM TETO DE CONTAS SIMULTÂNEAS. Quantas contas rodam é decidido por
        # quantas o usuário marcou como ATIVAS -- não havia por que ter as duas
        # coisas, e o antigo `max_clients` cortava contas ativas em silêncio.
        ativas = self.config.enabled_accounts()
        logins_ativos = {a.login for a in ativas}

        log.info(
            "sincronizando: %s conta(s) no total, %s ativa(s) -> %s",
            len(todas), len(ativas), sorted(logins_ativos) or "nenhuma",
        )
        for conta in todas:
            if conta not in ativas:
                motivo = ("sem login" if not conta.login
                          else "desmarcada" if not conta.enabled
                          else "acima do limite de contas simultâneas")
                log.info("   descartada '%s': %s",
                         conta.login or "(sem login)", motivo)

        # Encerra os supervisores de contas que saíram ou foram desativadas.
        for sup in list(self.supervisors):
            if sup.account.login not in logins_ativos and sup.is_alive():
                sup.request_stop("conta desativada na interface")
            # O BLOQUEADO (senha errada) FICA, morto, para a bolinha amarela fixa
            # seguir dizendo por quê -- até a conta ser marcada de novo, quando
            # um supervisor novo toma o lugar dele.
            bloqueado = (sup._bloqueio is not None
                         and sup.account.login not in logins_ativos)
            if not sup.is_alive() and not bloqueado:
                self.supervisors.remove(sup)

        # SEM CONTA ATIVA, A INTENÇÃO CAI -- desmarcar a última vale como Parar,
        # que é o que a tela já mostra. Sem isto o `quer_rodar` ficava ligado e a
        # ponte recusava o Iniciar para sempre (revisão de 27/09/2026).
        if not ativas:
            self._ativo = False
            return []

        vivos = {s.account.login for s in self.supervisors if s.is_alive()}

        log.info("supervisores vivos agora: %s", sorted(vivos) or "nenhum")

        # Sobe supervisor para cada conta ativa que ainda não tem um.
        for conta in ativas:
            if conta.login in vivos:
                log.info("   '%s' já tem supervisor rodando", conta.login)
                continue
            sup = AccountSupervisor(
                config=self.config,
                account=conta,
                stop_event=self.stop_event,
                pause_event=self.pause_event,
                on_status=self.on_status,
                max_runs=self.max_runs,
            )
            self.supervisors.append(sup)
            log.info("   subindo supervisor de '%s'", conta.login)
            sup.start()
            iniciadas.append(conta.login)
        if iniciadas:
            log.info("supervisores iniciados: %s", iniciadas)
        return iniciadas

    def stop(self) -> None:
        self.stop_event.set()
        # FAN-OUT: aciona também o evento PRÓPRIO de cada supervisor.
        #
        # Sem isto, quem estivesse dormindo em `_AnyEvent.wait` (que espera no
        # evento próprio) só descobriria a parada quando o timeout vencesse. A
        # propagação mora aqui, no ESCRITOR, porque parar é raro e esperar é o
        # caminho quente -- pagar no lado raro é o que deixa o lado quente ser
        # uma espera de custo zero.
        #
        # `request_stop` continua acionando SÓ o próprio: parar uma conta segue
        # sem tocar nas outras.
        for sup in list(self.supervisors):
            try:
                sup.own_stop.set()
            except Exception:
                # Um supervisor em estado estranho não pode impedir a parada dos
                # demais -- o global já foi acionado acima.
                pass
        # O usuário pediu parada: desativa "Rodando" imediatamente (antes que as
        # threads terminem), para a UI voltar ao estado Parado no mesmo clique.
        self._ativo = False
        self._soltar_o_mouse_do_usuario()

    def _soltar_o_mouse_do_usuario(self) -> None:
        """Desinstala o hook global de mouse quando o bot para.

        =================================================================
        POR QUE ISTO EXISTE
        =================================================================

        Com `USAR_MOUSE_SHIELD = True` (hoje False: não há hook a soltar), o
        `MouseShield` instala UM hook `WH_MOUSE_LL` na criação do primeiro
        `Input` -- e NADA o desinstalava. Ele vivia até o processo morrer,
        **inclusive com o bot parado**: o usuário fechava o bot na interface, ia
        usar o computador, e cada evento de mouse do sistema continuava sendo
        entregue ao nosso processo e esperando o callback voltar.

        Mesmo com o callback em 0,6 µs (medido; ver `core/mouse_shield.py`), um
        hook de baixo nível obriga o Windows a marshalar CADA evento para o
        processo que hookeou e aguardar a resposta. Isso é custo por evento no
        caminho crítico do mouse de TODO o sistema, e com o bot parado ele não
        compra nada -- não há clique para proteger.

        A DESINSTALAÇÃO É ADIADA, e isso não é detalhe: `stop()` só SINALIZA a
        parada, e as threads das contas ainda podem estar no meio de um clique.
        Arrancar o hook ali deixaria justamente esse clique sem proteção -- e sem
        shield, com o mouse do usuário em movimento sobre a janela, a medição diz
        1/20 e o personagem ANDANDO em 14 dos 20 cliques. Então quem desinstala
        é uma thread que ESPERA as contas terminarem.

        Reinstalar é automático: o `Iniciar` seguinte cria `Input` novo, que cria
        `MouseShield`, que sobe o hook de novo (`uninstall_hook` deixa o estado
        pronto para isso -- foi corrigido junto).
        """
        supervisores = list(self.supervisors)

        def esperar_e_soltar() -> None:
            for sup in supervisores:
                try:
                    sup.join(timeout=20.0)
                except Exception:
                    pass
            try:
                from ..core.inputs import MOUSE_SHIELD_DISPONIVEL, MouseShield
                if MOUSE_SHIELD_DISPONIVEL and MouseShield is not None:
                    MouseShield.uninstall_hook()
            except Exception:
                # Soltar recurso nunca pode derrubar a parada.
                pass

        threading.Thread(target=esperar_e_soltar, daemon=True,
                         name="SoltarMouseShield").start()

    def pause(self) -> None:
        self.pause_event.set()

    def resume(self) -> None:
        self.pause_event.clear()

    @property
    def paused(self) -> bool:
        return self.pause_event.is_set()

    @property
    def quer_rodar(self) -> bool:
        """A intenção do usuário: Iniciar aceito e ainda sem Parar.

        Sem olhar se há conta habilitada -- é a pergunta de quem SINCRONIZA:
        desmarcar a última conta tem de parar o supervisor dela (web_app).
        """
        return self._ativo

    def running(self) -> bool:
        # "Rodando" = o usuário clicou em Iniciar (intenção) e ainda há conta
        # habilitada. Não depende de thread viva: uma conta no meio do login,
        # relogin ou esperando memória (oline) NÃO deve piscar o estado para
        # "Parado" — antes isto era `any(s.is_alive() ...)`, frágil a erro no
        # meio do login. Só desativa ao parar (stop()) ou sem conta ativa.
        return self.quer_rodar and bool(self.config.enabled_accounts())

    def join(self, timeout: float | None = None) -> None:
        for supervisor in self.supervisors:
            supervisor.join(timeout=timeout)

    def resetar_hollow(self, login: str) -> None:
        """`BotManager.ResetHollowState`: o botão Reset State na rotina que está rodando."""
        for sup in self.supervisors:
            rotina = getattr(sup, "_rotinas_de_grupo", {}).get(CAVE_HOLLOW)
            if sup.account.login == login and rotina is not None:
                rotina.resetar_o_estado()

    def bloqueadas(self) -> list[dict]:
        """As contas que o BOT desativou por senha errada e seguem desmarcadas.

        Fora do `summary`, que a tela só lê com o bot rodando: quando ela era a
        única ativa, o bot passa a "parado" e o motivo sumia junto.
        """
        return [{"uid": sup.account.uid, "motivo": sup._bloqueio}
                for sup in list(self.supervisors)
                if sup._bloqueio and not sup.account.enabled
                and any(c is sup.account for c in self.config.accounts)]

    def summary(self) -> dict[str, dict]:
        resultado: dict[str, dict] = {}
        for sup in self.supervisors:
            # CONTA DESATIVADA SAI DO RESUMO NA HORA. O supervisor parado só sai
            # de `self.supervisors` na PRÓXIMA sincronia; até lá a janela já não
            # existia e a tela o pintava "caiu, reconectando" -- vermelho
            # piscando numa conta que o usuário acabou de desligar.
            # (O bloqueado por senha errada fica: ele parou por conta própria.)
            if sup._bloqueio is None and (sup.own_stop.is_set()
                                          or not sup.is_alive()):
                continue
            dados = {
                "runs": sup.total_runs,
                "success": 0,
                "fail": 0,
                "relogins": sup.relogin_count,
                # UMA CHAVE POR CAVE, e não `account.farms` nas duas.
                #
                # `farms` é "farma alguma cave": publicá-la como `farm` fazia o
                # espelho ao vivo da interface MARCAR a caixa do BC quando o
                # usuário ligava a HH. Ver `Account.farms`.
                "farm": sup.account.bc_farm,
                "farm_hh": sup.account.hh_farm,
                # A FUNÇÃO ATIVA, resolvida aqui. As duas chaves acima ficam
                # para quem ainda lê booleano, mas quem manda é esta: as três
                # funções são MUTUAMENTE EXCLUSIVAS, e mandar booleanos soltos
                # deixava a tela marcar duas ao mesmo tempo no espelho ao vivo.
                "funcao": ("app" if sup.account.settings.app.enabled
                           else sup.account.cave_ligada),
                # CONECTADA = tem JANELA VIVA agora, CONFERIDA.
                #
                # Não existia sinal de "no ar" nenhum: a interface só sabia que a
                # conta estava na lista do resumo, e estar na lista não quer dizer
                # estar conectada -- a conta que caiu continua aqui, tentando
                # religar, por minutos.
                #
                # `bool(sup.hwnd)` SOZINHO não bastava, e foi achado na revisão:
                # entre a janela morrer e o laço perceber, o handle continua em
                # cache e a tela ficava VERDE com o personagem fora do jogo. O
                # `IsWindow` fecha essa janela de mentira e é barato -- syscall
                # local, uma por conta a cada 1,5 s.
                #
                # E SÓ COM O PERSONAGEM NO MUNDO (usuário, 13/10/2026): *"o ideal
                # é estar vermelho até o personagem estar no mundo, pq a conta
                # está sem acesso"*. Janela viva na tela de login ou na escolha
                # de personagem ainda é conta sem acesso -- `_login_em_curso` só
                # cai quando o login CONCLUI (`_run_session`).
                "conectada": (not sup._login_em_curso
                              and _janela_viva(sup.hwnd)),
                # RECONECTANDO -- e só se o bot NÃO estiver parando.
                #
                # `tentativas_de_login` só zera quando o login CONCLUI, e o Parar
                # também mata a janela: sem olhar o `stop_event`, apertar Parar
                # pintava "Caiu — reconectando" em toda conta que já tinha tentado
                # logar alguma vez. Encerrar de propósito não é queda.
                "relogando": bool(not sup.hwnd
                                  and sup.tentativas_de_login
                                  and not sup.stop_event.is_set()),
                # PARADA = online e SEM farmar, com o motivo (MÉDIO 5 da
                # revisão, 30/09/2026): personagem errado ou o freio das mortes.
                # A linha ficava verde igual a uma conta farmando.
                # Senha errada entra aqui também: é parada que só o usuário
                # resolve (bolinha amarela FIXA).
                "parada": (sup._bloqueio
                           or guardas_da_sessao.motivo_da_parada(sup)),
                # Voltou da Hollow longe do spot: a tela mostra o Devolver.
                "devolver": emprestimo.esperando_o_devolver(sup),
                # PARADA POR PROBLEMA que o bot tenta resolver sozinho (bolinha
                # amarela PISCANDO): erro na sessão, ou a cave travada em falhas
                # seguidas / erro de estado (`ctx.problema`).
                "problema": (sup._problema
                             or getattr(getattr(sup, "_ctx_atual", None),
                                        "problema", None)),
                **_tempo_rodando(sup),
                "last_run": 0.0,
                "total_run": 0.0,
                "uptime": 0.0,
                "profit": None,
                "run_now": 0.0,
                "boss_now": 0.0,
                "boss_atingido": False,
                "preparo_now": 0.0,
                "preparo_feito": False,
                # VIDA DO TARGET -- exposta para o painel ao vivo. `pid` é None
                # enquanto a conta não tem processo; `entidade_do_alvo` devolve
                # None quando não há alvo ou a leitura falha.
                "alvo_nome": None,
                "alvo_hp": None,
                "alvo_hp_max": None,
                # Casas livres da última leitura pela Lua (o bot lê; a tela não).
                "bolsa_livre": ultima_vaga(sup.account.login),
                "hollow": _selo_do_hollow(sup),
            }
            st = sup.stats
            if st is not None:
                dados.update({
                    "runs": st.runs or sup.total_runs,
                    "success": st.success,
                    "fail": st.fail,
                    "last_run": st.last_run_seconds,
                    "total_run": st.total_run_seconds,
                    "uptime": st.uptime_seconds,
                    "profit": st.profit,
                    "run_now": st.run_now_seconds,
                    "boss_now": st.boss_now_seconds,
                    "boss_atingido": st.boss_atingido,
                    "preparo_now": st.preparo_now_seconds,
                    "preparo_feito": st.preparo_feito,
                })
            # Lê a vida do target APENAS quando há processo vivo; o
            # `entidade_do_alvo` abre/limpa o handle por PID e devolve
            # None silenciosamente em falha.
            if sup.pid and sup._alvo_hybrid is not None:
                try:
                    entidade = sup._alvo_hybrid.entidade_do_alvo(sup.pid)
                    if entidade:
                        dados["alvo_nome"] = entidade.get("nome")
                        dados["alvo_hp"] = entidade.get("hp")
                        dados["alvo_hp_max"] = entidade.get("max_hp")
                except Exception:
                    pass  # summary() não interrompe: o painel fica sem alvo
            resultado[sup.account.login] = dados
        return resultado
