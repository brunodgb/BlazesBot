"""O andador do Hollow e do LW: o de `bot/andador_de_cave.py` mais o que é deles.

DEPENDÊNCIA CRUZADA: o andar (clique, rota, ajuste) e as exceções moram em
`bot/andador_de_cave.py`, que a CWC também usa. Aqui ficam as rotas injetadas, as
etapas (espera em Stone, largada do LW) e a fila da conta fraca na toHollow.
Os nomes reexportados abaixo são o que os módulos do Hollow já importavam daqui.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from ...core import stone_city
from ...core.cave_ids import MAPA_DA_HH_E_DO_LW, QUEST_DO_LW
from ...core.rota import distancia
from .. import caminho_do_jogo, corrida_na_rota, dialogo_pela_memoria, fila_da_rota
from ..andador_de_cave import (
    ALCANCE_DO_AJUSTE as ALCANCE_DO_AJUSTE,
)
from ..andador_de_cave import (
    TETO_PELO_CAMINHO_DO_JOGO as TETO_PELO_CAMINHO_DO_JOGO,
)
from ..andador_de_cave import Andador as AndadorDeCave
from ..andador_de_cave import (
    AtalhoDeCharmErrado as AtalhoDeCharmErrado,
)
from ..andador_de_cave import ErroDeCave as ErroDeCave
from ..andador_de_cave import MorteNaCave as MorteNaCave
from ..andador_de_cave import ponto_na_tela as ponto_na_tela
from ..context import BotContext
from ..coordenador_de_grupo import CoordenadorDeGrupo
from ..mapa_de_stone import PELO_PRIMEIRO_NO
from .mapa_hollow import (
    ETAPA_AT_CLEAR,
    ETAPA_AT_SSC,
    ETAPA_LW_AT_LAUREL,
    ETAPA_LW_AT_LW,
    ETAPA_LW_AT_STONE,
    ETAPA_LW_STONE_LAUREL,
    ETAPA_LW_TURN_IN,
    NPCS,
    PONTOS,
    ROTAS,
    Ponto,
)

# Mais longe do fim que o 1º nó, o caminho do jogo vai só a ele e o ajuste fecha o
# resto. Panda de MDV (12/12/2026): direto ao fim, do Rich Man e do Guild Token o
# jogo dava a volta pelo nordeste (15-21 s; a Igni001 travou em (304,-495)); pelo
# nó (286,-517), parou a 1 u e o ajuste fechou em 3,3 s.
# `em_stone` pede a zona ao ClientGate (o cliente vaza por pedido). NÃO medido.
PASSO_DA_OLHADA_EM_STONE = 2.0


class Andador(AndadorDeCave):
    """O andador de rotas de uma conta do Hollow."""

    def __init__(self, ctx: BotContext) -> None:
        super().__init__(ctx, ROTAS, ROTAS_CORRIDAS, PELO_PRIMEIRO_NO)

    @staticmethod
    def passou_de_stone(nome: str) -> bool:
        """A conta já está, nesta run, em Clear Water Dam ou no SSC? Pela etapa, que
        volta a 0 no fim da run (o membro ainda no SSC) e na falha; o lugar enganaria."""
        return any(CoordenadorDeGrupo.na_etapa(nome, e) for e in (ETAPA_AT_CLEAR, ETAPA_AT_SSC))

    def conferir_a_espera_em_stone(self, esperados: list[str]) -> None:
        """A espera em Stone não prende quem saiu de lá (05/12/2026: a conta01 esperou
        sem prazo a fada já no SSC). Saí de Stone ou a esperada passou: `ErroDeCave`,
        e a largada recomeça pela `location()`. Quem chama: `fluxo._esperando_em_stone`."""
        agora = time.monotonic()
        if agora < getattr(self, "_proxima_olhada_em_stone", 0.0):
            return
        self._proxima_olhada_em_stone = agora + PASSO_DA_OLHADA_EM_STONE
        if not self.em_stone():
            raise ErroDeCave("saí de Stone City no meio da espera do time; recomeço de onde estou")
        if adiante := [nome for nome in esperados if self.passou_de_stone(nome)]:
            raise ErroDeCave(f"[{', '.join(adiante)}] já passou de Stone City; não espero mais aqui")


# A largada do LW (Bob e conta02, 26/11/2026): a etapa gravada zera ao ligar a
# função, e o LW refazia Stone -> MDV -> quest mesmo com a quest na lista e o
# personagem já em Laurel ou dentro da cave. Com a quest, vale o lugar.
# NÃO MEDIDO: o raio em volta da chegada de Laurel e da rota toLw (a rota tem ~250 u).
RAIO_DE_LAUREL = 80


def _em_laurel(pos: Ponto) -> bool:
    pontos = [NPCS["teleToLaurel"].chegada] + [(x, y) for x, y, _, _ in ROTAS["toLw"]]
    return min(distancia(pos, p) for p in pontos if p) <= RAIO_DE_LAUREL


def etapa_do_lw(ctx: BotContext, etapa: int, ajudante: bool = False) -> int:
    """A etapa do LW pela quest 2790 e pelo lugar; sem a quest, a gravada.

    Só corrige a etapa que mandaria buscar a quest (< `ETAPA_LW_AT_STONE`): uma
    etapa já adiante (o chefe morto, a entrega) é do próprio LW e vale como está.
    Dentro da cave: o mapa é o da HH (`core/cave_ids.MAPA_DA_HH_E_DO_LW`), com X e Y
    positivos; a porta da HH, do lado de fora, tem o mesmo nome e coordenada negativa.
    O `ajudante` (não pega quests) vale como quem já tem: nunca vai ao MDV
    (conta02, 28/11/2026). Chefe já morto (o bot reaberto ali): direto à entrega.
    """
    if etapa >= ETAPA_LW_AT_STONE or not (
            ajudante or dialogo_pela_memoria.tem_a_quest(ctx, QUEST_DO_LW)):
        return etapa
    if not ajudante and dialogo_pela_memoria.pode_entregar(ctx, QUEST_DO_LW):
        ctx.log.info("LW: a quest já pode ser entregue: etapa %s -> %s.", etapa, ETAPA_LW_TURN_IN)
        return ETAPA_LW_TURN_IN
    # A zona dita pelo JOGO primeiro: no LW reaberto a memória dizia 'Bewitcher Cave' e
    # 'Laurel Hillside' em (92,46): 4 Guild Tokens e 1 Return Charm perdidos (28/11/2026).
    local, pos = caminho_do_jogo.zona_atual(ctx) or ctx.memory.location(), ctx.memory.position()
    if pos is None:
        nova, onde = ETAPA_LW_AT_STONE, "sem posição"
    elif local == MAPA_DA_HH_E_DO_LW and pos[0] > 0 and pos[1] > 0:
        nova, onde = ETAPA_LW_AT_LW, "dentro da cave do LW"
    elif _em_laurel(pos):
        nova, onde = ETAPA_LW_AT_LAUREL, "em Laurel"
    elif (stone_city.nome_e_stone_city(local)
          and not stone_city.nome_desmentido_pela_posicao(pos, local)):
        nova, onde = ETAPA_LW_STONE_LAUREL, "em Stone City"
    else:
        nova, onde = ETAPA_LW_AT_STONE, f"em [{local or '?'}]"
    ctx.log.info("LW: %s e estou %s %s: etapa %s -> %s.",
                 "ajudante" if ajudante else "já tenho a quest", onde, pos, etapa, nova)
    return nova

# -- a fila na rota toHollow: a conta FRACA nunca vai na frente (usuário, 28/11/2026).
# Esperas em `bot/fila_da_rota.py`; aqui, as marcas e quem é fraca (não é o `weak_char`).

PROP_CONTA_FRACA = "contaFraca"   # publicadas por `time_hollow.publicar`
PROP_HOLLOW = "hollowRun"
PROP_SO_LW = "lwOnly"
PROP_LIMPEZA = "limpezaFeita"   # "1" = a líder acabou a limpeza do SSC
# Rotas andadas pela corrida (`bot/corrida_na_rota`), sem parar em cada nó.
ROTAS_CORRIDAS = ("toHollow",)


def na_fila(ctx: BotContext, grupo: CoordenadorDeGrupo, e_lider: bool,
            lider: str, andador: Andador | None = None) -> Callable[[int], None]:
    """O `antes_do_no` da toHollow desta conta. O último nó é livre, menos para a fraca."""
    ultimo = len(ROTAS["toHollow"]) - 1
    eu_fraca = ctx.settings.hollow.conta_fraca

    def antes_do_no(no: int) -> None:
        outros = [n for n in grupo.others() if _anda_a_rota(n)]
        fracas = [n for n in outros if _prop(n, PROP_CONTA_FRACA)]
        if no >= ultimo and not eu_fraca:   # a fraca passa antes (usuário, 05/12/2026)
            fila_da_rota.deixar_as_fracas_passarem(ctx, fracas, PONTOS["hollowFracaNaLimpeza"])
        if no >= ultimo:   # A FRACA NÃO ENTRA NA LIMPEZA (29/11/2026: a Fada morreu lá)
            if andador is not None:   # na limpeza ninguém escolta: a fraca fica no seguro
                andador.segurar = None
            if eu_fraca and lider:   # pelo ponto da limpeza ao seguro (usuário, 05/12/2026)
                fim = ROTAS["toHollow"][ultimo][:2]
                if (andador is not None and andador.ajustar_ate(fim)
                        and andador.ajustar_ate(PONTOS["hollowFracaNaLimpeza"])):
                    ctx.log.info("Conta fraca: espero a limpeza no ponto seguro.")
                    getattr(andador, "no_seguro", lambda _: None)(lambda: CoordenadorDeGrupo.prop_of(lider, PROP_LIMPEZA) == "1")
                CoordenadorDeGrupo.esperar_a_marca(ctx, lider, PROP_LIMPEZA)
            return
        if eu_fraca:
            frente = [n for n in outros if n not in fracas]
        elif not e_lider and lider and _anda_a_rota(lider) and not _prop(lider, PROP_CONTA_FRACA):
            frente = [lider]
        else:
            frente = []
        if eu_fraca and no >= ultimo - 1:   # a forte para no penúltimo: a fraca passa
            frente = []
        # Só a forte que não segue ninguém espera a fraca: com duas fortes em cadeia,
        # a de trás esperando a líder e a líder esperando a fraca se travariam.
        if andador is not None:   # a escolta de 4 u, lida a cada passo da corrida
            andador.segurar = corrida_na_rota.escolta(
                ctx, frente, [] if eu_fraca or frente else fracas)

    return antes_do_no


def fracas_do_grupo(grupo: CoordenadorDeGrupo) -> list[str]:
    """As contas fracas do grupo que andam a toHollow (o resgate, `bot/fila_da_rota`)."""
    return [n for n in grupo.others() if _anda_a_rota(n) and _prop(n, PROP_CONTA_FRACA)]


def _prop(nome: str, chave: str) -> bool:
    return CoordenadorDeGrupo.prop_of(nome, chave) == "1"


def _anda_a_rota(nome: str) -> bool:
    """Faz a run do Hollow (o só-LW fica em outro mapa, com outra coordenada)."""
    return _prop(nome, PROP_HOLLOW) and not _prop(nome, PROP_SO_LW)
