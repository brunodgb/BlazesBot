"""De Stone City até dentro da Chill Wind Cave.

    Stone City (Guild Token ou Return Charm, preparo, quest do dia) -> Panda ->
    Moon Dragon Village -> Transport Fay "Black Iron Mine Camp" ->
    trilha até o portal -> time na porta -> entrada

Cada passo é o das outras caves (`preparo_em_stone`, `conversa_com_npc`,
`time_de_cave`): comando do jogo primeiro, clique de reserva. A etapa é decidida
por ONDE o personagem está, então chamar de novo depois de uma queda retoma do
ponto certo.

O time pode ter gente de fora do bot: ninguém é tirado do time, as esperas são
só entre as contas do bot (`CoordenadorDeGrupo`), e o líder só convida as dele.

O que já foi provado no jogo e o que falta: `docs/decisoes/cwc.md`.
"""
from __future__ import annotations

from collections.abc import Callable

from ...core import lugar_pelo_jogo
from ...core.cave_ids import CAVE_CWC
from ...core.rota import distancia
from .. import caminho_do_jogo, dialogo_pela_memoria, pick_mode
from ..andador_de_cave import (
    ALCANCE_DO_AJUSTE,
    ESPERA_DA_SKILL_DE_VELOCIDADE,
    TETO_PELO_CAMINHO_DO_JOGO,
    Andador,
    ErroDeCave,
)
from ..context import BotContext
from ..conversa_com_npc import TETO_DO_TELEPORTE, ConversaComNpc, Loja
from ..coordenador_de_grupo import CoordenadorDeGrupo
from ..luta_de_cave import LutaDeCave
from ..mapa_de_stone import PELO_PRIMEIRO_NO
from ..navegacao import Navigator
from ..preparo_em_stone import preparo_em_stone, voltar_a_stone
from ..quests_do_dia import hoje
from ..soul_bell import PONTO_DO_COURAGE_HERALD
from ..time_de_cave import TimeDeCave
from .mapa_cwc import (
    ALCANCE_DO_CAMINHO_DO_PORTAL,
    ALCANCE_DO_TIME_NA_PORTA,
    AREA_DE_MDV,
    CHEGADA_DA_FAY,
    CHEGADA_EM_MDV,
    NPCS,
    PONTO_DA_COMPRA_DE_STONE,
    ROTA_DO_NPC,
    ROTAS,
    ROTAS_CORRIDAS,
)

NOME = "CWC"
ROTA_DO_PORTAL = "portalDaCwc"

# Até que ponto da run a líder do bot já liberou as outras contas (quem volta
# atrasada não espera o que já passou). A porta é -1; `routine.py` conta as salas.
PROP_PASSOU = "passou"
NADA_PASSOU, PORTA_PASSOU = -2, -1
# Cada espera das contas do bot na porta. NÃO medido.
TETO_NA_PORTA = 600.0
# A Fay de MDV: tentativas (cada uma com o teto do teleporte) e a caminhada até
# ela pelo caminho do jogo. NÃO medidos.
TENTATIVAS_NA_FAY = 5
TETO_ATE_A_FAY = 120.0

# A quest diária da CWC, "In the Name of Courage (lvl 70)": matar o último chefe. É do
# mesmo NPC da quest da BC; quem entrega é o usuário (22/12/2026).
QUEST_DA_CWC = 2602
NPC_DA_QUEST = "Courage Herald"
PERTO_DO_NPC_DA_QUEST = 6.0   # a conta01 pegou a da BC a 6,3 u (12/12/2026)

# Onde a viagem começa, conforme onde o personagem está.
DENTRO = "dentro"
NO_PORTAL = "no portal"
EM_MDV = "em MDV"
LONGE = "longe"


def andador_da_cwc(ctx: BotContext) -> Andador:
    """O andador com as rotas da CWC: um só para a viagem, a luta e a rotina."""
    return Andador(ctx, ROTAS, ROTAS_CORRIDAS, PELO_PRIMEIRO_NO)


class ViagemDaCwc:
    """A viagem de uma conta. `descansar`: a política de descanso de quem chama,
    usada no preparo em Stone City."""

    def __init__(self, ctx: BotContext, andador: Andador, luta: LutaDeCave,
                 nav: Navigator, descansar: Callable[[], object]) -> None:
        self.ctx = ctx
        self.andador = andador
        self.luta = luta
        self.nav = nav
        self.descansar = descansar
        self.conversa = ConversaComNpc(
            ctx, andador, NOME, npcs=NPCS,
            cave_do_teleporte={"entradaDaCwc": CAVE_CWC}, rotulos={CAVE_CWC: NOME})
        self.loja = Loja(ctx, self.conversa)
        self.time = TimeDeCave(ctx, andador, NOME, NOME, com_gente_de_fora=True)
        self.repor = False   # gastei um Return Charm e ainda não repus

    # -- onde estou ----------------------------------------------------------

    def onde_estou(self) -> str:
        """`DENTRO`, `NO_PORTAL`, `EM_MDV` ou `LONGE`.

        Pelo jogo, porque o nome do lugar na memória fica preso dentro da CWC.
        Sem resposta do jogo é erro: usar o Guild Token às cegas tiraria a conta
        de dentro da cave.
        """
        ctx = self.ctx
        lugar = lugar_pelo_jogo.ler(ctx.pid, ctx)
        if lugar is None:
            raise ErroDeCave("o jogo não disse em que mapa estou; não uso item de retorno.")
        if lugar.cena == CAVE_CWC:
            return DENTRO
        eu = ctx.memory.position()
        if eu is None or caminho_do_jogo.em_stone_city(ctx):
            return LONGE
        portal = [CHEGADA_DA_FAY, *((x, y) for x, y, _, _ in ROTAS[ROTA_DO_PORTAL])]
        if any(distancia(eu, no) <= ALCANCE_DO_CAMINHO_DO_PORTAL for no in portal):
            return NO_PORTAL
        x_min, x_max, y_min, y_max = AREA_DE_MDV
        if x_min <= eu[0] <= x_max and y_min <= eu[1] <= y_max:
            return EM_MDV
        return LONGE

    # -- até o portal --------------------------------------------------------

    def ate_o_portal(self) -> None:
        """De onde estiver (fora da cave) até o portal."""
        ctx = self.ctx
        onde = self.onde_estou()
        if onde == DENTRO:
            return
        ctx.log.info("CWC: indo até o portal (estou: %s).", onde)
        if onde == LONGE:
            self._preparar_em_stone()
            self._pegar_a_quest()
            ctx.log.info("CWC: Panda de Stone City para o MDV.")
            self.conversa.teleportar_para("pandaMdv", ROTA_DO_NPC["pandaMdv"],
                                          TETO_DO_TELEPORTE)
        if onde != NO_PORTAL:
            self._fay_para_black_iron()
        self.luta.montar()
        self.luta._apertar(ctx.settings.keys.speed_skill, ESPERA_DA_SKILL_DE_VELOCIDADE)
        self.andador.andar(ROTA_DO_PORTAL)

    def _preparar_em_stone(self) -> None:
        ctx = self.ctx
        self.repor = preparo_em_stone(
            ctx, self.andador, self.loja, self.nav, NOME, NPCS["rico"],
            PONTO_DA_COMPRA_DE_STONE, self.descansar, self.luta.montar,
            lambda: voltar_a_stone(ctx, self.nav, self.luta.limpar), self.repor)

    def _pegar_a_quest(self) -> None:
        """Em Stone City: pega a quest do dia, uma tentativa por dia do jogo, porque o
        jogo não diz quando ela já foi feita. Só pega; nunca impede a run."""
        ctx = self.ctx
        if (self.luta.cfg.quest_tentada_em == hoje()
                or dialogo_pela_memoria.tem_a_quest(ctx, QUEST_DA_CWC) is not False):
            return
        ctx.log.info("CWC: vou pegar a quest do dia no %s.", NPC_DA_QUEST)
        caminho_do_jogo.andar(ctx, PONTO_DO_COURAGE_HERALD, teto=TETO_PELO_CAMINHO_DO_JOGO,
                              perto=PERTO_DO_NPC_DA_QUEST)
        longe = self.andador.distancia(PONTO_DO_COURAGE_HERALD)
        if longe is None or longe > PERTO_DO_NPC_DA_QUEST:
            ctx.log.warning("CWC: não cheguei ao %s; sigo sem a quest.", NPC_DA_QUEST)
            return
        pegou = dialogo_pela_memoria.quest(self, NPC_DA_QUEST, QUEST_DA_CWC, False, "Quest da CWC")
        ctx.log.info("CWC: quest do dia %s.", "na lista" if pegou
                     else "não veio (já feita hoje, ou sem nível); sigo")
        self.luta.cfg.quest_tentada_em = hoje()
        try:
            ctx.config.save()
        except Exception as exc:
            ctx.log.warning("CWC: não consegui gravar a marca da quest: %s", exc)

    def _fay_para_black_iron(self) -> None:
        """A Fay de MDV não tem rota: é falada do ponto onde o Panda deixa."""
        ctx = self.ctx
        ctx.log.info("CWC: Transport Fay para Black Iron Mine Camp.")
        acao = NPCS["fayDeMdv"]
        # Relog em qualquer canto do MDV: o ajuste só alcança 55 u.
        longe = self.andador.distancia(CHEGADA_EM_MDV)
        if longe is not None and longe > ALCANCE_DO_AJUSTE:
            caminho_do_jogo.andar(ctx, CHEGADA_EM_MDV, teto=TETO_ATE_A_FAY,
                                  perto=ALCANCE_DO_AJUSTE)
        for _ in range(TENTATIVAS_NA_FAY):
            if self.conversa.teleportar(
                    acao, TETO_DO_TELEPORTE, CHEGADA_EM_MDV,
                    lambda: self.andador.ajustar_ate(CHEGADA_EM_MDV)):
                return
            self.andador.conferir()
            ctx.log.warning("CWC: a Fay não teleportou; tentando de novo.")
        raise ErroDeCave("a Transport Fay de MDV não teleportou.")

    # -- o time e a entrada ---------------------------------------------------

    def juntar_o_time(self, equipe: CoordenadorDeGrupo, e_lider: bool,
                      lider: str, membros: list[str]) -> None:
        """No portal: espera as contas do bot, monta o time e põe o saque no dado (Dice).

        `lider` vazio no membro = quem lidera é de fora do bot: vale o convite
        que chegar, sem esperar ninguém no coordenador (a líder nunca entraria
        nele). `membros` são só os logins das contas do bot.
        """
        if not e_lider and not lider:
            self.time.garantir_como_membro(lider)
            return
        if not e_lider and int(CoordenadorDeGrupo.prop_of(lider, PROP_PASSOU)
                               or NADA_PASSOU) >= PORTA_PASSOU:
            self.ctx.log.info("CWC: a líder já passou da porta; sigo.")
            self.time.garantir_como_membro(lider)
            return
        equipe.get_ready_near("Na porta da CWC", ALCANCE_DO_TIME_NA_PORTA,
                              on_wait=self.luta.conferir, teto=TETO_NA_PORTA)
        if not e_lider:
            self.time.garantir_como_membro(lider)
        # Sem conta do bot para chamar e já em time: o time é de gente de fora, e
        # montar com o reset o desfaria.
        elif membros or self.time._tamanho() <= 0:
            self.time.montar(True, lider, membros)
        equipe.get_ready("Time da CWC", on_wait=self.luta.conferir, teto=TETO_NA_PORTA)
        if e_lider:
            equipe.set_prop(PROP_PASSOU, str(PORTA_PASSOU))
        if e_lider and self.time._tamanho() > 0:
            pick_mode.dice(self.ctx)

    def entrar(self) -> None:
        """Pede a entrada até entrar; cave lotada só repete."""
        self.conversa.teleportar_para("entradaDaCwc", ROTA_DO_NPC["entradaDaCwc"], None)
        self.ctx.log.info("CWC: dentro da cave.")

    def ir_ate_dentro(self, equipe: CoordenadorDeGrupo, e_lider: bool,
                      lider: str, membros: list[str]) -> None:
        """A viagem inteira. Já dentro, não faz nada."""
        if self.onde_estou() == DENTRO:
            self.ctx.log.info("CWC: já estou dentro da cave.")
            return
        self.ate_o_portal()
        self.juntar_o_time(equipe, e_lider, lider, membros)
        self.entrar()


__all__ = [
    "DENTRO",
    "EM_MDV",
    "LONGE",
    "NADA_PASSOU",
    "NOME",
    "NO_PORTAL",
    "PORTA_PASSOU",
    "PROP_PASSOU",
    "ViagemDaCwc",
    "andador_da_cwc",
]
