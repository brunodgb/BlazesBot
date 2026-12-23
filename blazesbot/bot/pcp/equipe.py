"""A EQUIPE DO PCP: quem lidera, quem luta, quem cura -- e a prontidão entre eles.

=========================================================================
DECISÃO DO USUÁRIO (15/10/2026) E O QUE ELA SIGNIFICA AQUI
=========================================================================

Time de 5 contas, líder tanker, Fada em conta separada que segue o time e só
cura. A lista de membros é o time que JÁ EXISTE (`settings.app.time_logins` da
conta líder): nada de recadastrar.

    LÍDER   conta com `pcp_farm` que tem `time_logins` e NÃO está na lista de
            outra. É o tanker: abre a época, convida, libera as barreiras.
    MEMBRO  conta com `pcp_farm` listada no `time_logins` do líder. Roda a
            mesma `PCPRoutine` e espera o líder nas barreiras.
    FADA    conta listada no `time_logins` do líder, SEM `pcp_farm`, com a
            marca `settings.app.fada`. Roda `FadaDoPCP` (`pcp/fada.py`), não a
            rotina de cave.
    SOLO    `pcp_farm` sem lista e fora de qualquer lista: roda sozinha, como
            antes desta etapa. `da_conta` devolve `None`.

Por que `time_logins` do líder e não uma lista nova: o usuário mandou reusar. O
`time_logins` já tem tela, validação (conta única por líder) e gravação; o que
ele NÃO tinha era leitor que aceitasse conta de cave nele -- é o que este módulo
e a tela (`web_app._candidatas_do_time`) passam a aceitar para o líder de PCP.

=========================================================================
DEPENDÊNCIA CRUZADA -- o que o PCP USA do time do APP, e o que mexer afeta
=========================================================================

  * `time_do_app.montar_o_time` / `falta_alguem` / `aceitador_do_seguidor`: o PCP
    convida e aceita com a MESMA peça do APP, por um adaptador
    (`time_do_app.ComoSup`, que nasceu aqui e subiu em 15/11/2026) que
    responde o que elas perguntam ao supervisor (`_dono_da_macro`,
    `_membros_do_time`, `_nick_do_login`). `montar_o_time` ganhou
    `definir_pick_mode=False`: o PCP divide o saque por dado/Golden e o "Free"
    do APP o desfaria. MEXER NESSAS FUNÇÕES MEXE NO PCP.
  * `mural`: o canal. Cada conta publica `pcp_epoca`, `pcp_pronto`,
    `pcp_liberados` e `pcp_dentro` junto de `max_hp`/`nick` (a Fada lê o máximo
    de vida do estado, e `publicar_estado` SUBSTITUI tudo).
  * `supervisor._membros_do_time` devolve a equipe para estas contas (é a lista
    que a Fada filtra a fila de cura) -- ver `logins_da_equipe`.

NÃO SUBIU para `bot/`: a resolução de papéis e o protocolo de prontidão. São
regra do PCP (papéis, rótulos do Raaski, tetos de `mapa_pcp`).

=========================================================================
A PRONTIDÃO (GetReady/ReadyUp do Raaski) PELO MURAL, NÃO POR ÉPOCA ATÔMICA
=========================================================================

O Raaski sincroniza com uma "época" atômica no objeto do líder e um mapa
`nome -> época`. As contas daqui são threads do mesmo processo e o mural já é a
memória compartilhada delas, então o protocolo é este:

  * O LÍDER abre uma ÉPOCA (inteiro novo) ao começar a reunir. Aborto zera.
  * O MEMBRO ADOTA a época do líder (só se o time ainda não foi liberado: quem
    chega atrasado espera a próxima) e diz `pcp_pronto = <rótulo>`.
  * O LÍDER espera todos terem `pcp_pronto == rótulo` NA SUA época e então
    LIBERA o rótulo (`pcp_liberados`). O membro espera a liberação.
  * ABORTO "team": a época do líder mudou/zerou enquanto o membro corria.
    ABORTO "leader gone": o líder parou de publicar (o estado do mural vence em
    30 s). O membro (e a Fada) abandona a run -> RECUPERAR.

Os rótulos são os do Raaski. Os tetos são os de `mapa_pcp`: "a medir".
"""
from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from ...config import Account, BotConfig
from ...core import espera
from .. import emprestimo, mural, time_do_app
from ..context import BotContext
from . import mapa_pcp

LIDER = "lider"
MEMBRO = "membro"
FADA = "fada"

# Os rótulos das barreiras (GetReady do Raaski).
ROTULO_NA_ENTRADA = "At Cave Entrance"
ROTULO_TIME_FECHADO = "Team Invite"
ROTULO_TODOS_DENTRO = "All in cave"

# Aviso "esperando fulano" a cada tanto -- o log diz QUEM falta, não só que falta.
CADENCIA_DOS_AVISOS = 5.0
# De quanto em quanto tempo a conta republica o estado no mural. A volta da
# rotina é mais rápida que isto; o estado vale 30 s (`mural.ESTADO_VALIDO_SEGUNDOS`).
CADENCIA_DA_PUBLICACAO = 1.0
# Passo entre perguntas das esperas de prontidão (leitura de mural, sem custo).
PASSO_DA_PRONTIDAO = 0.5
# Passo entre uma rodada de convites e a pergunta "o time fechou?".
PASSO_ENTRE_CONVITES = 1.0


class AbortoDaEquipe(Exception):
    """A run da equipe acabou por decisão da equipe: "team" ou "leader gone".

    `RotinaDeCave.ABORTOS_DE_ESTADO` a trata como falha de estágio (RECUPERAR),
    sem traceback.
    """

    def __init__(self, motivo: str) -> None:
        super().__init__(f"aborto da equipe: {motivo}")
        self.motivo = motivo


# ===========================================================================
# Quem é quem (leitura da configuração)
# ===========================================================================

@dataclass(frozen=True)
class Equipe:
    """O time de PCP de UM líder."""

    lider: Account
    membros: tuple[Account, ...]
    fada: Account | None

    @property
    def logins(self) -> list[str]:
        """Líder, membros e Fada, nessa ordem (a do `time_logins`)."""
        return [self.lider.login, *(m.login for m in self.membros),
                *([self.fada.login] if self.fada else [])]

    @property
    def convocados(self) -> list[str]:
        """Quem o líder espera nas barreiras: todos menos ele."""
        return self.logins[1:]


def _equipe_do(config: BotConfig, lider: Account) -> Equipe | None:
    por_login = {c.login: c for c in config.accounts if c.login}
    membros: list[Account] = []
    fada: Account | None = None
    for login in lider.settings.app.time_logins:
        conta = por_login.get(login)
        if conta is None or conta.login == lider.login or not conta.enabled:
            continue
        if conta.pcp_farm:
            membros.append(conta)
        elif (conta.settings.app.fada and fada is None and not conta.farms
              and not emprestimo.lider_do_app(config, conta.login)):
            # `not farms`: conta que farma BC/HH não é Fada do PCP (o despacho da
            # Fada vem antes do farm no supervisor e a roubaria). Nem a Fada de
            # um time do APP: na lista ela é EMPRESTADA, e só para a Hollow.
            fada = conta
    if not membros and fada is None:
        return None
    return Equipe(lider, tuple(membros), fada)


def _lideres(config: BotConfig) -> list[Account]:
    """Contas de PCP com lista que não estão na lista de outra conta de PCP."""
    listados = {str(x) for c in config.accounts if c.pcp_farm
                for x in c.settings.app.time_logins}
    return [c for c in config.accounts
            if c.enabled and c.pcp_farm and c.settings.app.time_logins
            and c.login not in listados]


def da_conta(config: BotConfig, conta: Account) -> tuple[Equipe, str] | None:
    """A equipe de PCP desta conta e o papel dela, ou `None` (solo)."""
    for lider in _lideres(config):
        equipe = _equipe_do(config, lider)
        if equipe is None:
            continue
        if conta.login == lider.login:
            return equipe, LIDER
        if any(m.login == conta.login for m in equipe.membros):
            return equipe, MEMBRO
        if equipe.fada is not None and equipe.fada.login == conta.login:
            return equipe, FADA
    return None


def logins_da_equipe(config: BotConfig, conta: Account) -> list[str]:
    """Os logins da equipe de PCP desta conta, ou `[]` (o supervisor usa)."""
    achado = da_conta(config, conta)
    return achado[0].logins if achado else []


def lider_da_fada(config: BotConfig, conta: Account) -> Account | None:
    """O líder de PCP que escolheu esta conta como Fada, ou `None`."""
    achado = da_conta(config, conta)
    if achado is None or achado[1] != FADA:
        return None
    return achado[0].lider


# ===========================================================================
# O adaptador: o que `time_do_app` pergunta ao supervisor
# ===========================================================================

# ===========================================================================
# A prontidão
# ===========================================================================

class Sincronia:
    """O protocolo de prontidão de UMA conta da equipe (líder, membro ou Fada)."""

    def __init__(self, ctx: BotContext, equipe: Equipe, papel: str) -> None:
        self.ctx = ctx
        self.equipe = equipe
        self.papel = papel
        self.login = ctx.account.login
        self._epoca = 0
        self._ultima = 0          # a última época que ESTA conta já correu
        # O LÍDER pôs o time em Golden nesta run? Publicado no mural: o membro lê
        # daqui para saber se as fases entram no dado (só entram sem Golden).
        self.golden = False
        self._pronto = ""
        self._liberados: tuple[str, ...] = ()
        self._publicado_em = 0.0
        self._sup: time_do_app.ComoSup | None = None
        self._aceitar = None
        self._fechar_o_aceitador = None

    @property
    def eh_lider(self) -> bool:
        return self.papel == LIDER

    # -- o mural ------------------------------------------------------------

    def publicar(self, forcar: bool = False) -> None:
        """Republica o estado desta conta (no máximo 1 vez por segundo)."""
        agora = time.monotonic()
        if not forcar and agora - self._publicado_em < CADENCIA_DA_PUBLICACAO:
            return
        self._publicado_em = agora
        memoria = self.ctx.memory
        try:
            max_hp = memoria.max_hp()
            pos = memoria.position()
        except Exception:
            max_hp, pos = None, None
        mural.publicar_estado(
            self.login, max_hp=max_hp,
            nick=(self.ctx.account.last_char_name or "").strip(),
            pcp_epoca=self._epoca, pcp_pronto=self._pronto,
            pcp_liberados=self._liberados,
            pcp_golden=self.golden,
            pcp_dentro=mapa_pcp.dentro_do_pcp(pos))

    def lider_em_golden(self) -> bool:
        """O time está em Golden? O líder sabe de si; o membro lê do mural."""
        if self.eh_lider:
            return self.golden
        estado = self._do_lider()
        return bool(estado and estado.get("pcp_golden"))

    @contextmanager
    def _batendo(self) -> Iterator[None]:
        """Mantém o estado vivo no mural enquanto uma chamada BLOQUEIA.

        `montar_o_time` leva ~5 s por convite (`_enviar_convite`) mais a espera
        pela resposta, por convocado: com 4 convites passa dos 30 s em que o
        mural esquece o estado (`mural.ESTADO_VALIDO_SEGUNDOS`), e o membro
        aborta o líder com "leader gone" no meio do convite que ele aguarda.
        """
        parar = threading.Event()

        def bater() -> None:
            while not parar.wait(CADENCIA_DA_PUBLICACAO):
                self.publicar()

        batida = threading.Thread(target=bater, daemon=True,
                                  name=f"pcp-batida-{self.login}")
        batida.start()
        try:
            yield
        finally:
            parar.set()
            batida.join(timeout=CADENCIA_DA_PUBLICACAO * 2)

    def _do_lider(self) -> dict | None:
        return mural.estado_da_conta(self.equipe.lider.login)

    def _pronto_em(self, login: str, rotulo: str) -> bool:
        estado = mural.estado_da_conta(login)
        return (bool(estado) and estado.get("pcp_epoca") == self._epoca
                and estado.get("pcp_pronto") == rotulo)

    def vigiar(self) -> str | None:
        """O motivo para a run abortar ("team"/"leader gone"), ou `None`.

        Só vale para quem já ADOTOU uma época (membro e Fada); o líder não se
        vigia a si mesmo.
        """
        if self.eh_lider or not self._epoca:
            return None
        estado = self._do_lider()
        if estado is None:
            return "leader gone"
        if estado.get("pcp_epoca") != self._epoca:
            return "team"
        return None

    # -- o ciclo da época ---------------------------------------------------

    def abrir_epoca(self) -> None:
        """LÍDER: começa a reunir. Época nova, nada pronto, nada liberado."""
        self._epoca = max(self._epoca + 1, int(time.time() * 1000))
        self._pronto, self._liberados = "", ()
        self.publicar(forcar=True)

    def encerrar_ciclo(self, abortado: bool) -> None:
        """Fim da run (ou aborto). Líder: aborto ZERA a época e derruba os
        membros com "team". Membro/Fada: lembra a época para não readotá-la."""
        if self.eh_lider:
            if not abortado:
                # A época fica como está, LIBERADA: quem chegar atrasado não
                # pode readotá-la (ver `adotar_epoca`) e o membro que ainda
                # está saindo não pode ver a época mudar.
                return
            self._epoca = 0
        else:
            self._ultima = self._epoca or self._ultima
            self._epoca = 0
        self._pronto, self._liberados = "", ()
        self.publicar(forcar=True)

    def adotar_epoca(self, teto: float, agir) -> bool:
        """MEMBRO/FADA: adota a época do líder. Só se o time ainda está aberto."""
        def pergunta() -> bool:
            agir()
            estado = self._do_lider()
            epoca = (estado or {}).get("pcp_epoca") or 0
            if (epoca and epoca != self._ultima
                    and ROTULO_TIME_FECHADO not in estado.get("pcp_liberados", ())):
                self._epoca = epoca
                return True
            return False

        achou = bool(espera.ate(pergunta, ctx=self.ctx, teto=teto,
                                passo=PASSO_DA_PRONTIDAO,
                                o_que="pcp.epoca_do_lider"))
        if achou:
            self._pronto, self._liberados = "", ()
            self.publicar(forcar=True)
        return achou

    # -- as barreiras -------------------------------------------------------

    def ficar_pronto(self, rotulo: str) -> None:
        """MEMBRO/FADA: "I'm ready" neste rótulo."""
        self._pronto = rotulo
        self.publicar(forcar=True)

    def liberar(self, rotulo: str) -> None:
        """LÍDER: "Team synchronized at [rótulo]"."""
        self._liberados += (rotulo,)
        self.publicar(forcar=True)
        self.ctx.log.info("PCP: equipe sincronizada em [%s]", rotulo)

    def esperar_membros(self, rotulo: str, teto: float, agir,
                        seguir_sem_os_ausentes: bool = False,
                        convocados: list[str] | None = None) -> bool:
        """LÍDER: espera todo convocado estar pronto em `rotulo`.

        `seguir_sem_os_ausentes` é o "Gave up waiting for [..] ... moving on
        without them" do Raaski: no teto, segue sem eles em vez de abortar.
        `convocados` restringe a barreira (padrão: a equipe inteira).
        """
        self._pronto = rotulo
        self.publicar(forcar=True)
        convocados = self.equipe.convocados if convocados is None else convocados
        ultimo_aviso = [0.0]

        def faltam() -> list[str]:
            return [x for x in convocados if not self._pronto_em(x, rotulo)]

        def pergunta() -> bool:
            agir()
            f = faltam()
            agora = time.monotonic()
            if f and agora - ultimo_aviso[0] >= CADENCIA_DOS_AVISOS:
                ultimo_aviso[0] = agora
                self.ctx.log.info("PCP: [%s] esperando %d da equipe: %s",
                                  rotulo, len(f), ", ".join(f))
            return not f

        if espera.ate(pergunta, ctx=self.ctx, teto=teto,
                      passo=PASSO_DA_PRONTIDAO, o_que="pcp.prontidao_do_lider"):
            return True
        if seguir_sem_os_ausentes:
            self.ctx.log.warning(
                "PCP: [%s] desisti de esperar %s após %.0fs; sigo sem eles",
                rotulo, ", ".join(faltam()), teto)
            return True
        return False

    def esperar_liberacao(self, rotulo: str, teto: float, agir) -> bool:
        """MEMBRO/FADA: espera o líder liberar `rotulo` na MINHA época."""
        def pergunta() -> bool:
            agir()
            estado = self._do_lider()
            return (estado is not None
                    and estado.get("pcp_epoca") == self._epoca
                    and rotulo in estado.get("pcp_liberados", ()))

        return bool(espera.ate(pergunta, ctx=self.ctx, teto=teto,
                               passo=PASSO_DA_PRONTIDAO,
                               o_que="pcp.liberacao_do_lider"))

    # -- o que a rotina chama ------------------------------------------------

    def reunir(self, agir) -> str | None:
        """Gathering + time. `None` = equipe reunida; texto = por que falhou."""
        tetos = mapa_pcp.TETOS_DE_ESTAGIO
        if self.eh_lider:
            return self._reunir_lider(agir, tetos)
        if not self.adotar_epoca(tetos["gathering"], agir):
            return "o líder não abriu uma época nova (líder sumiu)"
        self.ficar_pronto(ROTULO_NA_ENTRADA)
        if not self.esperar_liberacao(
                ROTULO_TIME_FECHADO, tetos["gathering"] + tetos["team"], agir):
            return "o líder não liberou o time no teto"
        return None

    def _reunir_lider(self, agir, tetos) -> str | None:
        self.abrir_epoca()
        if not self.esperar_membros(ROTULO_NA_ENTRADA, tetos["gathering"], agir):
            return "a equipe não chegou à entrada no teto do 'gathering'"
        if not self._fechar_o_time(tetos["team"], agir):
            return "o time não fechou no teto do estágio 'team'"
        self.liberar(ROTULO_TIME_FECHADO)
        return None

    def _fechar_o_time(self, teto: float, agir) -> bool:
        """LÍDER: convida (peça do APP) até o JOGO dizer que o time está cheio."""
        sup, memoria = self._como_sup(), self.ctx.memory

        def convidar() -> None:
            agir()
            with self._batendo():
                time_do_app.montar_o_time(sup, memoria, definir_pick_mode=False)

        def cheio() -> bool:
            # "Não sei" (`None`) não fecha o time: segue tentando até o teto.
            return time_do_app.falta_alguem(sup, memoria) == []

        return bool(espera.ate(cheio, ctx=self.ctx, teto=teto,
                               passo=PASSO_ENTRE_CONVITES, agir=convidar,
                               o_que="pcp.time_fechado"))

    def barreira(self, rotulo: str, agir, so_membros: bool = False) -> None:
        """Barreira de `rotulo`: o líder espera, libera; o resto avisa e espera.

        Nunca aborta: no teto (`TIMEOUT_SINCRONIZACAO`, o `GetReady` de 180 s do
        Raaski) o líder segue sem os ausentes e o membro segue sem a liberação.
        `so_membros` deixa a Fada de fora -- depois de "All in cave" ela SEGUE o
        líder e não participa de barreira nenhuma.
        """
        teto = mapa_pcp.TIMEOUT_SINCRONIZACAO
        if self.eh_lider:
            self.esperar_membros(
                rotulo, teto, agir, seguir_sem_os_ausentes=True,
                convocados=[m.login for m in self.equipe.membros]
                if so_membros else None)
            self.liberar(rotulo)
            return
        self.ficar_pronto(rotulo)
        if not self.esperar_liberacao(rotulo, teto, agir):
            self.ctx.log.warning("PCP: o líder não liberou [%s] em %.0fs; sigo",
                                 rotulo, teto)

    def todos_dentro(self, agir) -> None:
        """Barreira "All in cave": todos dentro antes da primeira fase."""
        self.barreira(ROTULO_TODOS_DENTRO, agir)

    # -- o convite -----------------------------------------------------------

    def _como_sup(self) -> time_do_app.ComoSup:
        if self._sup is None:
            self._sup = time_do_app.ComoSup(self.ctx, self.equipe.lider,
                                            self.equipe.logins)
        return self._sup

    def aceitar_convites(self) -> None:
        """MEMBRO: aceita o convite que o líder anunciar (peça do APP)."""
        if self.eh_lider or self.papel == FADA:
            return
        if self._aceitar is None:
            self._aceitar, self._fechar_o_aceitador = (
                time_do_app.aceitador_do_seguidor(self._como_sup()))
            if self._aceitar is None:
                self._aceitar = lambda: None
        self._aceitar()

    def fechar(self) -> None:
        """Solta o que a sincronia abriu (o aceitador tem um contexto próprio)."""
        if self._fechar_o_aceitador is not None:
            try:
                self._fechar_o_aceitador()
            except Exception as exc:
                self.ctx.log.debug("PCP: falha ao fechar o aceitador (%s)", exc)
            self._aceitar = self._fechar_o_aceitador = None
        mural.esquecer_estado(self.login)


__all__ = [
    "FADA", "LIDER", "MEMBRO", "ROTULO_NA_ENTRADA", "ROTULO_TIME_FECHADO",
    "ROTULO_TODOS_DENTRO", "AbortoDaEquipe", "Equipe", "Sincronia", "da_conta",
    "lider_da_fada", "logins_da_equipe",
]
