"""A Fada do PCP: conta SEPARADA que segue o time de 5 e só cura.

Decisão do usuário (15/10/2026): a Fada é uma conta à parte -- equivalente ao
"Fairy Heal Only" do Raaski --, reaproveitando a Fada que o BlazesBot já tem. As
peças são as da HH: o núcleo de seguir e curar (`bot/fada_que_segue.py`) e a cura
(`FadaDoTime`, montada pelo supervisor). O que é do PCP, e mora aqui: viajar até
Cloud Island, entrar na prontidão da equipe, esperar o líder entrar e entrar.

QUEM É A FADA: conta listada no `time_logins` do líder de PCP, sem `pcp_farm` e
com a marca `app.fada` (`pcp/equipe.py`). O supervisor despacha para `rodar` no
mesmo ponto em que despacha a Fada da HH.

COMO ELA ENTRA NO TIME: o líder a convida junto dos membros (a Fada é uma das
`convocados` da barreira "At Cave Entrance"), e ela aceita pelo aceitador do
supervisor, que é passado para cá. Ela NÃO entra antes do líder: a instância é
do time dele.

VOLTAR AO PONTO está DESLIGADO para ela (`_voltar_ao_ponto = None`): ela SEGUE o
líder, e a Fada do APP, parada, volta ao primeiro ponto que guardou -- as duas
coisas brigariam. (A Fada da HH não desliga; ver `docs/decisoes/pcp.md`.)
"""
from __future__ import annotations

from ...core import espera
from ...core.rota import distancia
from ..context import BotContext
from ..fada_que_segue import FadaQueSegue, selecionador_do_lider
from ..navegacao import Navigator
from ..team import TeamService
from . import mapa_pcp
from .entrada import EntradaDoPCP
from .equipe import (
    FADA,
    ROTULO_TODOS_DENTRO,
    Equipe,
    Sincronia,
    da_conta,
    lider_da_fada,
)

PASSO_ESPERANDO_O_LIDER = 0.5
PASSO_DE_ENTRAR = 0.5
# Depois de uma passada que não deu certo, espera isto antes de recomeçar (a
# pergunta é "mandaram parar?", então Parar responde no instante).
ESPERA_ENTRE_PASSADAS = 10.0
# Quanto esperar o líder entrar: a reunião inteira + a entrada dele (tetos de
# `mapa_pcp`, do Raaski, a medir). Estourou, ela NÃO entra sozinha.
TETO_ESPERANDO_O_LIDER = (mapa_pcp.TETOS_DE_ESTAGIO["gathering"]
                          + mapa_pcp.TETOS_DE_ESTAGIO["team"]
                          + mapa_pcp.TETOS_DE_ESTAGIO["entering"])


class FadaDoPCP(FadaQueSegue):
    """Acompanha o líder pelo PCP, curando o time. Não luta."""

    ROTULO = "PCP+Fada"

    def __init__(self, ctx: BotContext, equipe: Equipe, selecionar_o_lider,
                 aceitar) -> None:
        super().__init__(ctx, equipe.lider.last_char_name, equipe.lider.login,
                         selecionar_o_lider)
        self.nav = Navigator(ctx, mapa_pcp)
        self.ui = EntradaDoPCP(ctx, self.nav)
        self.sinc = Sincronia(ctx, equipe, FADA)
        self._aceitar = aceitar
        self._time = TeamService(ctx)

    def _agir(self) -> None:
        """A cada pergunta de uma espera: parar/pausar, estado no mural e convite."""
        ctx = self.ctx
        ctx.raise_if_stopped()
        ctx.wait_if_paused()
        ctx.check_watchdog()
        self.sinc.publicar()
        try:
            self._aceitar()
        except Exception as exc:
            ctx.log.debug("%s: falha ao aceitar convite (%s)", self.ROTULO, exc)

    # ==================================================================
    # Chegar e entrar
    # ==================================================================

    def ir_para_a_entrada(self) -> bool:
        """Cloud Island (pernas da viagem) e o ponto do Soul of Flood Dragon."""
        ctx = self.ctx
        ctx.apply_camera()
        if not mapa_pcp.na_cloud_island(ctx.memory.position()):
            if not mapa_pcp.VIAGEM_PELAS_PERNAS:
                ctx.log.warning("%s: fora de Cloud Island e a viagem pelas "
                                "pernas está desligada", self.ROTULO)
                return False
            if not self.ui.viajar_para_cloud_island():
                ctx.log.warning("%s: a viagem até Cloud Island falhou", self.ROTULO)
                return False
        return self.ui.ir_ate_a_entrada()

    def esperar_o_lider_entrar(self) -> bool:
        """Espera o líder DENTRO. Ela não entra primeiro: a instância é dele."""
        def lider_dentro() -> bool:
            self._agir()
            estado = self.sinc._do_lider()
            return bool(estado and estado.get("pcp_dentro"))

        if espera.ate(lider_dentro, ctx=self.ctx, teto=TETO_ESPERANDO_O_LIDER,
                      passo=PASSO_ESPERANDO_O_LIDER,
                      o_que="pcp.fada.lider_dentro"):
            self.ctx.log.info("%s: o líder entrou; vou atrás", self.ROTULO)
            return True
        self.ctx.log.warning("%s: o líder não entrou em %.0fs; não entro sozinha",
                             self.ROTULO, TETO_ESPERANDO_O_LIDER)
        return False

    def entrar(self) -> bool:
        """Fala com o NPC até a POSIÇÃO provar que está dentro."""
        ctx = self.ctx
        falhas = [0]

        def agir() -> None:
            self._agir()
            pos = ctx.memory.position()
            if pos is not None and distancia(
                    pos, mapa_pcp.PONTO_ENTRADA_CLOUD_ISLAND
            ) > mapa_pcp.PRECISAO_NO_PONTO_DO_NPC:
                self.ui.ir_ate_a_entrada()
            falhas[0] = 0 if self.ui.tentar_entrar() else falhas[0] + 1

        def dentro() -> bool | None:
            if mapa_pcp.dentro_do_pcp(ctx.memory.position()):
                return True
            # Falha mecânica repetida (diálogo/link/template): "não sei".
            return None if falhas[0] >= mapa_pcp.TENTATIVAS_DE_ENCOSTAR else False

        if espera.ate(dentro, ctx=ctx, agir=agir, passo=PASSO_DE_ENTRAR,
                      teto=mapa_pcp.TETOS_DE_ESTAGIO["entering"],
                      o_que="pcp.fada.entrar"):
            ctx.log.info("%s: dentro do PCP", self.ROTULO)
            return True
        ctx.log.warning("%s: não consegui entrar no PCP", self.ROTULO)
        return False

    # ==================================================================
    # O ciclo inteiro
    # ==================================================================

    def acompanhar(self, continuar, curar_uma_volta=None) -> None:
        """Segue e cura enquanto o líder estiver na cave E a equipe não abortar."""
        self.acompanhar_enquanto(
            lambda: continuar() and self.sinc.vigiar() is None,
            mapa_pcp.dentro_do_pcp, curar_uma_volta)
        motivo = self.sinc.vigiar()
        if motivo:
            self.ctx.log.warning("%s: aborto da equipe (%s); encerrando",
                                 self.ROTULO, motivo)

    def rodar(self, continuar, curar_uma_volta=None) -> None:
        """Entrada -> prontidão -> líder dentro -> entra -> acompanha e cura.

        Uma passada por run; o supervisor chama em laço. Devolve sem entrar se
        qualquer passo falhar -- o log diz qual.
        """
        ctx = self.ctx
        try:
            if not continuar():
                return
            if mapa_pcp.dentro_do_pcp(ctx.memory.position()):
                ctx.log.info("%s: já estou dentro; acompanhando", self.ROTULO)
                self.acompanhar(continuar, curar_uma_volta)
                return
            self.pet_na_largada()           # fora da cave: o pet antes de tudo
            if self._passada_ate_a_cave():
                self.acompanhar(continuar, curar_uma_volta)
            else:
                self._esperar_para_recomecar(continuar)
        finally:
            self.sinc.encerrar_ciclo(abortado=False)
            self.sinc.fechar()

    def _passada_ate_a_cave(self) -> bool:
        """Sai do time velho, vai à entrada, reúne, espera o líder e entra."""
        ctx = self.ctx
        if self._time.estado_do_time is True:
            self._time.sair_do_time()
        if not self.ir_para_a_entrada():
            return False
        problema = self.sinc.reunir(self._agir)
        if problema:
            ctx.log.warning("%s: %s", self.ROTULO, problema)
            return False
        if not (self.esperar_o_lider_entrar() and self.entrar()):
            return False
        self.sinc.ficar_pronto(ROTULO_TODOS_DENTRO)
        return True

    def _esperar_para_recomecar(self, continuar) -> None:
        espera.ate(lambda: not continuar(), ctx=self.ctx,
                   teto=ESPERA_ENTRE_PASSADAS, passo=1.0,
                   o_que="pcp.fada.recomecar")

    def resumo(self) -> str:
        """Uma linha para o log dizer o que a Fada está fazendo."""
        pos = self.ctx.memory.position()
        onde = ("dentro do PCP" if mapa_pcp.dentro_do_pcp(pos)
                else "Cloud Island" if mapa_pcp.na_cloud_island(pos) else "fora")
        tecla = self.ctx.settings.keys.follow.strip() or "SEM TECLA"
        return f"{self.ROTULO}: líder={self.lider_nick or '?'} | {onde} | seguir={tecla}"


def rodar(sup, ctx: BotContext, lider, aceitar) -> None:
    """UMA passada da Fada do PCP. O supervisor chama em laço.

    NÃO TRATA `Disconnected`: sobe para `_run_session`, que mata a janela e
    reloga -- login e relogin são a fundação de todo ecossistema.
    """
    sup._status("Fada do PCP de %s: acompanho e curo", lider.login)
    if not ctx.memory.critical_ok():
        # A Fada precisa da memória para saber quem está no time e quanta vida
        # tem: às cegas ela curaria o aliado errado.
        espera.ate(ctx.memory.critical_ok, ctx=ctx, teto=2.5, passo=0.5,
                   o_que="memória legível (Fada do PCP)")
        return
    achado = da_conta(sup.config, sup.account)
    if achado is None or achado[1] != FADA:
        return
    fada = FadaDoPCP(
        ctx, achado[0],
        selecionador_do_lider(
            ctx, lider.last_char_name,
            lambda nick: sup._slot_do_nick_no_painel(ctx, nick)),
        aceitar)
    curandeira = sup._montar_a_fada(ctx)
    if curandeira is not None:
        curandeira._voltar_ao_ponto = None
    ctx.log.info("%s", fada.resumo())
    # A Fada luta com o HP de batalha do PCP (30%), não com o global.
    ctx.account.fada_do_pcp_agora = True
    try:
        fada.rodar(
            continuar=lambda: (
                not sup.stop_event.is_set()
                and lider_da_fada(sup.config, sup.account) is not None
                and ctx.memory.critical_ok()),
            curar_uma_volta=(curandeira._uma_volta if curandeira is not None
                             else None))
    finally:
        ctx.account.fada_do_pcp_agora = False
