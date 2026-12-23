"""COORDENADOR DE GRUPO: porte fiel do `Bot/TeamCoordinator.cs` do FaustoBot.

Todas as contas são threads do mesmo processo, e cada uma enxerga as outras por
este registro em memória, chaveado pelo LOGIN (sem diferenciar maiúsculas, como
o `OrdinalIgnoreCase` de lá). Uma instância por conta (`join`); `dispose` tira a
conta do grupo. As mensagens de log em inglês são as mesmas do FaustoBot, sem o
prefixo `[nome]` dele: aqui quem diz a conta é o logger (`blazes.<login>`).

=========================================================================
DEPENDÊNCIA CRUZADA
=========================================================================

  * Quem usa: `bot/hollow/` (Hollow/LW). Mora em `bot/` porque só depende de
    `BotContext` e de nada de ecossistema; mexer aqui mexe em quem o usar.
  * De onde veio: `FaustoBot/src/MFXBot.Core/Bot/TeamCoordinator.cs`. Os nomes
    dos métodos são os de lá em snake_case, para comparar os dois lado a lado.
  * O que NÃO subiu: `pcp/equipe.Sincronia`. O protocolo dela é outro (época pelo
    mural), já testado em jogo; o PCP só migra para cá com teste em jogo (lista
    de candidatos de promoção no `AGENTS.md`).
"""
from __future__ import annotations

import math
import threading
import time
from collections.abc import Callable

import psutil
import win32gui

from .context import BotContext

# Conferências da líder enquanto espera (a líder do RaaskiBot usa 200 ms).
PASSO_DA_LIDER = 0.2
# Membro esperando a líder liberar: 1 s por volta, e ele percebe o "Ok, go!" até
# 1 s depois (FUN_004a8ae0 fora de combate).
PASSO_DO_MEMBRO = 1.0
# WaitForTeamSync marca a etapa e espera isto antes de conferir.
ESPERA_DA_ETAPA = 2.0
# ReadyUp sem líder válida: aviso e nova tentativa (FUN_004a80ac).
PASSO_SEM_LIDER = 5.0
# Membro offline: "Waiting 40s to try again."
PASSO_DO_MEMBRO_OFFLINE = 40.0
# "Waiting for: [X]" sai de tanto em tanto.
CADENCIA_DO_AVISO_DE_ESPERA = 5.0
# Sem a posição do membro por este tempo: "Couldn't find member."
CADENCIA_DO_AVISO_SEM_POSICAO = 10.0
# Distância da conferência depois do "Sync'd team!" (FUN_004b0274 com 60).
DISTANCIA_DA_SINCRONIA = 60
# `esperar_a_marca`: teto e passo. Decisão de projeto, não medida: a limpeza do
# SSC levou 68 s (log de 29/11/2026), e o teto só solta a conta presa.
TETO_DA_MARCA = 300.0
PASSO_DA_MARCA = 0.5

# Só para o que no C# é operação atômica composta (remover se igual, somar,
# comparar e trocar). Nunca segura leitura de processo nem espera.
_TRAVA = threading.Lock()

AoEsperar = Callable[[], None] | None


class AbortoDoGrupo(Exception):
    """O run em grupo não pode continuar (líder sumiu): `TeamAbortException`."""

    def __init__(self, motivo: str) -> None:
        super().__init__(motivo)
        self.motivo = motivo


def _chave(nome: str) -> str:
    return nome.lower()


def _viva(ctx: BotContext) -> bool:
    """`GameClient.IsAlive`: processo rodando e janela existindo."""
    return psutil.pid_exists(ctx.pid) and bool(win32gui.IsWindow(ctx.hwnd))


class _Entrada:
    """O que os outros bots enxergam de uma conta."""

    def __init__(self, nome: str, ctx: BotContext, is_leader: bool, leader: str,
                 members: list[str]) -> None:
        self.nome = nome
        self.ctx = ctx
        self.is_leader = is_leader
        self.leader = leader              # no membro, a líder; na líder, ela
        self.members = members            # na líder, os membros (sem ela)
        self.state = 0
        self.stage = ""
        self.ready: dict[str, str] = {}   # na líder: chave do membro -> rótulo
        self.released: str | None = None  # último rótulo liberado
        self.releases = 0                 # contador das liberações
        self.message = ""                 # recado de outro bot
        self.props: dict[str, str] = {}   # fairyHealOnly, weakChar, ...
        self.away: set[str] = set()       # na líder: fora das esperas
        self.abort_gen = 0                # na líder: runs abortados do time

    def release(self, rotulo: str) -> None:
        self.released = rotulo
        with _TRAVA:
            self.releases += 1


_bots: dict[str, _Entrada] = {}


class CoordenadorDeGrupo:
    """Uma conta dentro do grupo (líder ou membro)."""

    def __init__(self, me: _Entrada) -> None:
        self._me = me
        self.ctx = me.ctx
        self._waiting_seen = -1  # liberações vistas no ReadyUp; -1 fora da espera
        self._lider_do_ready: _Entrada | None = None  # a entrada que recebeu o "I'm ready"
        self._abort_leader: _Entrada | None = None
        self._abort_seen = 0
        self._so_estes: Callable[[], list[str]] | None = None   # na líder (`so_esperar`)

    @classmethod
    def join(cls, ctx: BotContext, is_leader: bool, leader: str,
             members: list[str]) -> CoordenadorDeGrupo:
        """Entra no grupo. Líder: `members` são os outros; membro: `leader`."""
        nome = ctx.account.login
        outros: list[str] = []
        if is_leader:
            vistos = {_chave(nome)}
            for membro in members:
                if membro and membro.strip() and _chave(membro) not in vistos:
                    vistos.add(_chave(membro))
                    outros.append(membro)
        entrada = _Entrada(nome, ctx, is_leader, nome if is_leader else leader, outros)
        with _TRAVA:
            _bots[_chave(nome)] = entrada
        return cls(entrada)

    def dispose(self) -> None:
        """Sai do grupo, sem derrubar uma entrada mais nova da mesma conta."""
        with _TRAVA:
            if _bots.get(_chave(self._me.nome)) is self._me:
                del _bots[_chave(self._me.nome)]

    @property
    def is_leader(self) -> bool:
        return self._me.is_leader

    @property
    def leader(self) -> str:
        """O nome da líder (na líder, ela mesma)."""
        return self._me.leader

    @property
    def state(self) -> int:
        """Etapa numerada da conta (a "State: [N]" do Hollow)."""
        return self._me.state

    @state.setter
    def state(self, valor: int) -> None:
        self._me.state = valor

    @property
    def stage(self) -> str:
        """Etapa em texto: "travel", "gathering", "waiting relog"..."""
        return self._me.stage

    def set_stage(self, stage: str) -> None:
        self._me.stage = stage

    def set_away(self, member: str, away: bool) -> None:
        """Líder: tira ou devolve um membro às esperas (só LW na porta do LW)."""
        if away:
            self._me.away.add(_chave(member))
        else:
            self._me.away.discard(_chave(member))

    def ativos(self) -> list[str]:
        """Os membros que a líder espera: sem os tirados por `set_away`."""
        return self._active()

    def so_esperar(self, ativos: Callable[[], list[str]]) -> None:
        """Líder: as esperas contam só quem `ativos()` devolve, além do `set_away`.

        A barreira (`_active`) e o convite da rotina passam a olhar a MESMA lista.
        Antes a rotina deixava de convidar quem não fazia a etapa e a barreira
        esperava por ele para sempre (LW de 09/12/2026). Perguntada a cada
        conferência, nunca fica velha.
        """
        self._so_estes = ativos

    def _active(self) -> list[str]:
        dentro = None if self._so_estes is None else {_chave(m) for m in self._so_estes()}
        return [m for m in self._me.members if _chave(m) not in self._me.away
                and (dentro is None or _chave(m) in dentro)]

    # -- etapa -----------------------------------------------------------------

    def wait_for_team_sync(self, state: int, on_wait: AoEsperar = None) -> None:
        """WaitForTeamSync (FUN_004a1708): todos na etapa `state`, depois perto."""
        self._me.state = state
        self.ctx.tick(ESPERA_DA_ETAPA)
        if not self._me.is_leader:
            leader = self._leader_entry()
            if leader is None:
                self._warn("Time: não achei a líder para sincronizar.")
            elif leader.state != state:
                self._info("Time: fiquei para trás, me esperem...")
        else:
            self._info("Time: esperando todo mundo chegar na etapa %s.", state)
            while not all(self.na_etapa(m, state) for m in self._active()):
                self._ao_esperar(on_wait)
                self.ctx.tick(PASSO_DA_LIDER)
            self._info("Time: todo mundo na mesma etapa!")
        self.get_ready_near("", DISTANCIA_DA_SINCRONIA, on_wait=on_wait)

    @staticmethod
    def na_etapa(nome: str, state: int) -> bool:
        entrada = _bots.get(_chave(nome))
        return entrada is not None and entrada.state == state

    @staticmethod
    def _ao_esperar(on_wait: AoEsperar) -> None:
        if on_wait is not None:
            on_wait()

    # -- prontidão -------------------------------------------------------------

    def get_ready(self, label: str, give_up_seconds: float = 0,
                  on_wait: AoEsperar = None, teto: float = 0) -> None:
        """GetReady (FUN_004a3f40): membro avisa e espera; líder espera e libera.

        `teto` (0 = sem, como sempre foi): a espera INTEIRA desta conta, membro ou
        líder, com um prazo só. Vencido, avisa e segue. Nasceu na CWC (time com
        gente de fora do bot, 19/12/2026).
        """
        fim = time.monotonic() + teto if teto > 0 else math.inf
        if not self._me.is_leader:
            self._como_membro(label, on_wait, fim)
            return
        if teto > 0 and give_up_seconds <= 0:
            give_up_seconds = teto
        self._wait_for_all_members_ready(label, give_up_seconds, on_wait)
        self._synchronized(label)

    def get_ready_near(self, label: str, distance: int, give_up_seconds: float = 0,
                       on_wait: AoEsperar = None, teto: float = 0) -> None:
        """FUN_004b0274: `get_ready`, com a líder antes conferindo a distância."""
        fim = time.monotonic() + teto if teto > 0 else math.inf
        if not self._me.is_leader:
            self._como_membro(label, on_wait, fim)
            return
        self._check_team_members(distance, on_wait, fim)
        self.set_stage("gathering")
        if teto > 0 and give_up_seconds <= 0:
            give_up_seconds = max(fim - time.monotonic(), PASSO_DA_LIDER)
        self._wait_for_all_members_ready(label, give_up_seconds, on_wait)
        self._synchronized(label)

    def _como_membro(self, label: str, on_wait: AoEsperar, fim: float) -> None:
        visto = self._ready_up(label, fim)
        if visto is not None:
            self._wait_leader(label, visto, on_wait, fim)

    def liberar(self, label: str) -> None:
        """Líder: libera quem espera em `label`, quando ELA conferiu o ponto por outro sinal.

        O `get_ready` confere o "ready" do membro; aqui a conferência é externa (o
        Hollow lê a `location()` de cada um dentro do SSC). Descarta o "ready" que
        o membro tenha deixado no rótulo, para não sobrar lixo para o próximo.
        """
        with _TRAVA:
            for chave in [k for k, v in self._me.ready.items() if v == label]:
                del self._me.ready[chave]
        self._me.release(label)
        self._synchronized(label)

    def esquecer_a_liberacao(self) -> None:
        """Líder: apaga o último rótulo liberado, sem acordar ninguém.

        O membro que chega a um rótulo que a líder JÁ liberou segue sem esperar
        (`_ready_up` devolve -1). Para um rótulo que se repete a cada run, o
        liberado da run anterior valeria para a próxima: quem libera apaga no fim.
        """
        self._me.released = None

    def _synchronized(self, label: str) -> None:
        if label:
            self._info("Time reunido em [%s].", label)

    def _ready_up(self, label: str, fim: float = math.inf) -> int | None:
        """ReadyUp (FUN_004a80ac). -1 = a líder já liberou este ponto sem mim;
        `None` = o prazo `fim` venceu sem líder no grupo."""
        while True:
            self._checkpoint()
            leader = self._leader_entry()
            if leader is not None:
                # Só com rótulo: o Hollow repete "", e o "" já liberado é o do
                # ponto anterior.
                if label and leader.released == label:
                    return -1
                seen = leader.releases
                with _TRAVA:
                    leader.ready[_chave(self._me.nome)] = label
                self._info("Time: tudo pronto por aqui.")
                self._lider_do_ready = leader
                return seen
            if time.monotonic() >= fim:
                self._warn("Time: prazo vencido sem a líder em [%s]; sigo.", label)
                return None
            self._warn("Time: não achei a líder para confirmar presença.")
            self.ctx.tick(PASSO_SEM_LIDER)

    def esperar_a_lider(self) -> None:
        """Membro: até a líder entrar no grupo, o que ela só faz depois de zerar o progresso do time."""
        while self._leader_entry() is None:
            self._checkpoint()
            self._warn("Time: não achei a líder para confirmar presença.")
            self.ctx.tick(PASSO_SEM_LIDER)

    def _wait_leader(self, label: str, releases_seen: int, on_wait: AoEsperar,
                     fim: float = math.inf) -> None:
        """WaitLeader (FUN_004a847c): espera a liberação; sem líder, aborta."""
        if releases_seen < 0:
            self._warn("Time: a líder já saiu de [%s]; sigo em frente.", label)
            return
        self._waiting_seen = releases_seen
        try:
            while True:
                leader = self._leader_entry()
                # Entrada nova é a líder que voltou: o quadro de ready dela está vazio.
                if leader is None or leader is not self._lider_do_ready:
                    self._warn("Time: a líder sumiu.")
                    raise AbortoDoGrupo("a líder sumiu")
                if leader.releases > releases_seen and leader.released == label:
                    return
                if time.monotonic() >= fim:
                    self._warn("Time: prazo vencido esperando a líder em [%s]; sigo.", label)
                    self._retirar_o_ready(label)
                    return
                self._ao_esperar(on_wait)
                self.ctx.tick(PASSO_DO_MEMBRO)
        except BaseException:
            # Quem sai da espera por exceção (a do Stone no Hollow, parada, queda) não
            # está pronto: sem isto a líder o daria por pronto no próximo "" (05/12/2026).
            self._retirar_o_ready(label)
            raise
        finally:
            self._waiting_seen = -1

    def _retirar_o_ready(self, label: str) -> None:
        with _TRAVA:
            if self._lider_do_ready.ready.get(_chave(self._me.nome)) == label:
                del self._lider_do_ready.ready[_chave(self._me.nome)]

    def leader_moved_on(self) -> bool:
        """FUN_004aac10: esperando a líder e ela já liberou (ou sumiu)."""
        seen = self._waiting_seen
        if seen < 0:
            return False
        leader = self._leader_entry()
        return leader is None or leader.releases > seen

    def _wait_for_all_members_ready(self, label: str, give_up_seconds: float,
                                    on_wait: AoEsperar) -> None:
        """WaitForAllMembersReady (FUN_004a6f80), na líder."""
        started = time.monotonic()
        last_log = -math.inf
        members = self._active()
        self._info("Time: esperando %s integrantes.", len(members))
        while True:
            missing = [m for m in members if self._me.ready.get(_chave(m)) != label]
            if not missing:
                break
            nomes = ", ".join(missing)
            agora = time.monotonic()
            if give_up_seconds > 0 and agora - started >= give_up_seconds:
                self._warn("Time: desisti de esperar [%s] depois de %g s; sigo sem.",
                           nomes, give_up_seconds)
                break
            if agora - last_log >= CADENCIA_DO_AVISO_DE_ESPERA:
                last_log = agora
                self._info("Time: esperando [%s].", nomes)
            self._ao_esperar(on_wait)
            self.ctx.tick(PASSO_DA_LIDER)
        with _TRAVA:
            for membro in members:
                if self._me.ready.get(_chave(membro)) == label:
                    del self._me.ready[_chave(membro)]
        self._me.release(label)
        self._info("Time: bora!")

    # -- conferência -----------------------------------------------------------

    def _check_team_members(self, distance: int, on_wait: AoEsperar,
                            fim: float = math.inf) -> None:
        """"Checking team members...": cada membro a menos de `distance`."""
        self._info("Time: conferindo quem está junto...")
        for nome in self._active():
            if not self._esperar_membro_perto(nome, distance, on_wait, fim):
                self._warn("Time: prazo vencido sem [%s] por perto; sigo.", nome)
                continue
            self._info("Time: [%s] está ok!", nome)

    def _esperar_membro_perto(self, nome: str, distance: int, on_wait: AoEsperar,
                              fim: float = math.inf) -> bool:
        since = time.monotonic()
        while True:
            self._checkpoint()
            if time.monotonic() >= fim:
                return False
            member = _bots.get(_chave(nome))
            if member is None or not _viva(member.ctx):
                self._warn("Time: [%s] está offline. Tento de novo em 40 s.", nome)
                self.set_stage("waiting relog")
                self.ctx.tick(max(0.0, min(PASSO_DO_MEMBRO_OFFLINE, fim - time.monotonic())))
                since = time.monotonic()
                continue
            mine = self.ctx.memory.position()
            theirs = member.ctx.memory.position()
            # `round` do Python arredonda meio para o par, como o `Math.Round`.
            if mine is not None and theirs is not None and round(
                    math.hypot(mine[0] - theirs[0], mine[1] - theirs[1])) < distance:
                return True
            if theirs is None and time.monotonic() - since > CADENCIA_DO_AVISO_SEM_POSICAO:
                self._warn("Time: não achei o integrante. Tentando de novo...")
                since = time.monotonic()
            self._ao_esperar(on_wait)
            self.ctx.tick(PASSO_DA_LIDER)

    # -- aborto do time --------------------------------------------------------

    def signal_abort(self) -> None:
        """AbortPcpRun: soma 1 no contador da líder se a cópia daqui estiver igual."""
        leader = self._leader_entry()
        if leader is None:
            return
        with _TRAVA:
            self._follow(leader)
            if leader.abort_gen == self._abort_seen:
                leader.abort_gen = self._abort_seen + 1

    def team_aborted(self) -> bool:
        """O time abortou o run (contador da líder diferente da cópia daqui)."""
        leader = self._leader_entry()
        if leader is None:
            return False
        with _TRAVA:
            return self._follow(leader) and leader.abort_gen != self._abort_seen

    def sync_abort(self) -> None:
        """RecoverPcp: a cópia volta a ser o contador da líder."""
        leader = self._leader_entry()
        if leader is None:
            return
        with _TRAVA:
            self._abort_leader = leader
            self._abort_seen = leader.abort_gen

    def _follow(self, leader: _Entrada) -> bool:
        """True se já seguia esta líder; senão passa a seguir (chamar sob a trava)."""
        if leader is self._abort_leader:
            return True
        self._abort_leader = leader
        self._abort_seen = leader.abort_gen
        return False

    # -- recados e dados -------------------------------------------------------

    def clear_ready(self) -> None:
        """Líder: limpa o quadro de "I'm ready" dos membros."""
        self._me.ready.clear()

    def set_prop(self, key: str, value: str) -> None:
        self._me.props[_chave(key)] = value

    @staticmethod
    def prop_of(nome: str, key: str) -> str | None:
        entrada = _bots.get(_chave(nome))
        return None if entrada is None else entrada.props.get(_chave(key))

    @staticmethod
    def esperar_a_marca(ctx: BotContext, nome: str, key: str, teto: float = TETO_DA_MARCA,
                        passo: float = PASSO_DA_MARCA) -> bool:
        """Parada até a marca `key` de `nome` valer "1". `False` = teto vencido.

        Usada pela conta fraca do Hollow antes do último nó da rota: ela não entra
        no ponto da limpeza até a líder marcar o fim (`andador.na_fila`, 29/11/2026).
        """
        if CoordenadorDeGrupo.prop_of(nome, key) == "1":
            return True
        ctx.log.info("Esperando [%s] marcar '%s' antes de seguir.", nome, key)
        fim = time.monotonic() + teto
        while CoordenadorDeGrupo.prop_of(nome, key) != "1":
            if time.monotonic() >= fim:
                ctx.log.warning("Esperei %.0f s a marca '%s' de [%s] e sigo.", teto, key, nome)
                return False
            ctx.tick(passo)
        return True

    @staticmethod
    def send(nome: str, message: str) -> None:
        entrada = _bots.get(_chave(nome))
        if entrada is not None:
            entrada.message = message

    @staticmethod
    def message_of(nome: str) -> str:
        entrada = _bots.get(_chave(nome))
        return "" if entrada is None else entrada.message

    @property
    def message(self) -> str:
        return self._me.message

    def clear_message(self) -> None:
        self._me.message = ""

    def others(self) -> list[str]:
        """Nomes do time sem esta conta."""
        if self._me.is_leader:
            return self._me.members
        leader = self._leader_entry()
        if leader is None:
            return []
        eu = _chave(self._me.nome)
        return [leader.nome, *(m for m in leader.members if _chave(m) != eu)]

    @staticmethod
    def ctx_of(nome: str) -> BotContext | None:
        """`ClientOf`: o contexto de outra conta do grupo, viva, ou `None`."""
        entrada = _bots.get(_chave(nome))
        return entrada.ctx if entrada is not None and _viva(entrada.ctx) else None

    @property
    def leader_state(self) -> int | None:
        """Etapa numerada da líder (para retomar no mesmo ponto), ou `None`."""
        if self._me.is_leader:
            return self._me.state
        leader = self._leader_entry()
        return None if leader is None else leader.state

    @staticmethod
    def stage_of(nome: str) -> str | None:
        entrada = _bots.get(_chave(nome))
        return None if entrada is None else entrada.stage

    # -- apoio -----------------------------------------------------------------

    def _leader_entry(self) -> _Entrada | None:
        leader = _bots.get(_chave(self._me.leader))
        return leader if leader is not None and leader.is_leader and _viva(leader.ctx) else None

    def _checkpoint(self) -> None:
        """`RunControl.Checkpoint`: bloqueia na pausa e levanta na parada."""
        self.ctx.wait_if_paused()
        self.ctx.raise_if_stopped()

    def _info(self, mensagem: str, *args: object) -> None:
        self.ctx.log.info(mensagem, *args)

    def _warn(self, mensagem: str, *args: object) -> None:
        self.ctx.log.warning(mensagem, *args)


__all__ = ["AbortoDoGrupo", "CoordenadorDeGrupo"]
