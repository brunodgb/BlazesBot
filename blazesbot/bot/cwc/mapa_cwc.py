"""O mapa da Chill Wind Cave (cena 18): rotas, NPCs, pontos, os 4 chefes e os 5
guardiões do último.

GERADO de dados de mapa e conferido contra a gravação de uma rodada à mão
(`logs/gravacao_cave/cwc/`, 14/12/2026). Onde os dois divergem vale o medido, e
o comentário diz qual era o outro ponto. Sem comentário "medido", o ponto ainda
NÃO foi conferido no jogo.

Rota: nós (x, y, clique_x, clique_y), clique na base 1024x768. Clique (0, 0) =
rota sem clique gravado, que só anda pela corrida (`ROTAS_CORRIDAS`).
Cliques dos NPCs na base 1024x768, com a câmera da conversa.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..conversa_com_npc import AcaoDeNpc
from ..mapa_de_stone import (
    COMPRA_NO_RICH_MAN,
    PANDA_PARA_O_MDV,
    PONTO_DA_COMPRA,
    ROTA_DO_PANDA,
    ROTA_DO_RICH_MAN,
)

Ponto = tuple[int, int]

# -- rotas ------------------------------------------------------------------

ROTAS = {
    "pandaMdv": ROTA_DO_PANDA,
    "richMan": ROTA_DO_RICH_MAN,
    # Do ponto de chegada da Fay (Black Iron Mine Camp) até o portal da cave: o caminho
    # mais curto na grade andável do jogo (cena `world2`), 1 u longe das paredes. A
    # anterior tinha 486 u e levava 34,5 s (22/12/2026); esta tem ~420 u.
    "portalDaCwc": (
        (1789, 1053, 0, 0),
        (1825, 1017, 0, 0),
        (1829, 995, 0, 0),
        (1829, 957, 0, 0),
        (1822, 935, 0, 0),
        (1791, 906, 0, 0),
        (1735, 900, 0, 0),
        (1679, 919, 0, 0),
        (1662, 923, 0, 0),
        (1662, 979, 0, 0),
        (1655, 1002, 0, 0),
        (1655, 1010, 0, 0),
    ),
    # Do começo da cave até perto da limpeza da sala 1; o ponto exato, (84,67), é o
    # `limpeza` do chefe. De (90,65) o jogo não achava caminho para (128,56).
    "salaUm": (
        (167, 55, 880, 113),
        (123, 56, 877, 114),
        (89, 57, 886, 114),
    ),
    # Ida de quem puxa o 1º chefe; o último nó é o do NPC do Butcher Hell.
    "ateOPrimeiroChefe": (
        (78, 78, 0, 0),
        (86, 119, 0, 0),
        (92, 155, 0, 0),
    ),
    "salaDois": (
        (144, 327, 0, 0),
        (153, 353, 0, 0),
        (127, 353, 0, 0),
        (133, 389, 0, 0),
        (137, 407, 0, 0),
    ),
    "saidaDaSalaDois": (
        (137, 407, 0, 0),
        (133, 389, 0, 0),
        (127, 353, 0, 0),
        (153, 353, 0, 0),
    ),
    # De (236,395) em diante, o caminho que o usuário andou na conta01 em 22/12/2026.
    # (360,425) passa por cima da coluna de (361..363, 418..421).
    "salaTres": (
        (187, 379, 0, 0),
        (231, 396, 0, 0),
        (287, 412, 0, 0),
        (344, 416, 0, 0),
        (360, 425, 0, 0),
        (406, 422, 0, 0),
        (423, 417, 0, 0),
    ),
    "saidaDaSalaTres": (
        (423, 417, 0, 0),
        (391, 443, 0, 0),
    ),
    "salaQuatro": (
        (389, 497, 0, 0),
        (388, 556, 0, 0),
        (381, 607, 0, 0),
    ),
}

# Sem clique gravado: andam pela corrida, sem parar nos nós.
ROTAS_CORRIDAS = ("portalDaCwc", "ateOPrimeiroChefe", "salaDois", "saidaDaSalaDois", "salaTres", "saidaDaSalaTres", "salaQuatro")

# -- a viagem ---------------------------------------------------------------

# Onde o Panda deixa; a Fay é clicada dali, sem andar.
CHEGADA_EM_MDV: Ponto = (1451, 1337)
# MDV no mapa: (x mínimo, x máximo, y mínimo, y máximo).
AREA_DE_MDV = (1296, 1495, 1297, 1481)
CHEGADA_DA_FAY: Ponto = (1774, 1045)
# Perto disto (da chegada da Fay ou de um nó do portal), não volta a Stone City.
ALCANCE_DO_CAMINHO_DO_PORTAL = 80
# O time se junta a até esta distância no portal.
ALCANCE_DO_TIME_NA_PORTA = 10

# Onde se entra: a chegada dentro da cave. Medido: a gravação começa em (94,63),
# já andando.
CHEGADA_NA_CAVE: Ponto = (208, 53)

NPCS = {
    "rico": COMPRA_NO_RICH_MAN,
    "pandaMdv": PANDA_PARA_O_MDV,
    # 3ª de 5 opções; custa 2 de prata e 50 de cobre.
    "fayDeMdv": AcaoDeNpc(
        "Transport Fay", "Black Iron Mine Camp",
        (395, 340), (290, 450), (1774, 1045), comando="traffic:Station?from=57&to=71"),
    "entradaDaCwc": AcaoDeNpc(
        "Chill Wind Cave", "Enter Chill Wind Cave",
        (475, 196), (300, 382), (208, 53), lugar=(1655, 1014)),
    # Depois do 1º chefe. Medido: o salto saiu de (93,156) e caiu em (140,291).
    "butcherHell": AcaoDeNpc(
        "Floating Soul", "Butcher Hell",
        (518, 258), (290, 335), (140, 291), comando="traffic:Station?from=68&to=69"),
}
# A rota em cujo fim cada um é falado.
ROTA_DO_NPC = {"pandaMdv": "pandaMdv", "entradaDaCwc": "portalDaCwc",
               "butcherHell": "ateOPrimeiroChefe"}

PONTO_DA_COMPRA_DE_STONE: Ponto = PONTO_DA_COMPRA


# -- os 4 chefes -------------------------------------------------------------


@dataclass(frozen=True)
class Chefe:
    """Uma sala com chefe. `posicao`: onde ele está; `tank`: onde se bate;
    `apoio`: onde ficam as fadas e quem faz kite; `seguro`: onde senta quem não
    ataca (`None` = usa o `apoio`); `limpeza`/`raio`: os mobs de antes; `mirantes`:
    de onde se olha se o chefe está lá, do mais longe ao mais perto (a lista de
    entidades alcança ~30 u); `puxar`: onde, limpa a sala, quem chama vai montado
    buscar os mobs que faltam e volta à limpeza."""

    nome: str
    nivel: int
    posicao: Ponto
    tank: Ponto
    apoio: Ponto
    seguro: Ponto | None
    limpeza: Ponto | None
    raio: int
    rota: str
    saida: str | None
    mirantes: tuple[Ponto, ...] = ()
    puxar: Ponto | None = None


# Sala 1: quem para na limpeza, (84,67), já traz os 3 Lava Giant de perto, e o chefe não
# vem (ao vivo, 22/12/2026). Ninguém busca os de (96,36), (90,39) e (83,37).
# De onde se chama o Xindzi, a 16 u dele, se ele não vier sozinho ao `tank`.
PONTO_DE_CHAMAR_O_XINDZI: Ponto = (80, 86)


# `apoio`, o posto da Fada: 16 u atrás do `tank`, na linha oposta ao chefe. O AOE de
# 3 dos 4 tem raio de 15 u (skill.dat, 20 unidades = 1 u) e a cura alcança 12,5 u: ela
# entra para curar e volta. O do Libardo tem 25 u; de lá não se cura fora dele. O posto
# dele é a limpeza: ele sai do lugar e a luta acontece em (128,424). O do Tang é atrás de
# (423,398), onde a conta01 bateu nele: a 17 u dele a Fada não levou dano (22/12/2026).
CHEFES = (
    # Medido: chefe em (84,102). Os pontos são do usuário (22/12/2026): limpar e
    # descansar em (84,67), lutar em (80,84).
    Chefe("Taoist Xindzi", 67, posicao=(84, 102), tank=(80, 84),
          apoio=(80, 68), seguro=(84, 67), limpeza=(84, 67),
          raio=8, rota="salaUm", saida=None, mirantes=((80, 84),)),
    # Medido: chefe em (135,436) e luta em (138,438); o tank é a 5 u dele, sem ficar
    # no pé do chefe (usuário, 22/12/2026).
    Chefe("Fallen Libardo", 68, posicao=(135, 436), tank=(136, 431),
          apoio=(137, 407), seguro=(136, 391),
          limpeza=(137, 407), raio=8, rota="salaDois", saida="saidaDaSalaDois",
          mirantes=((137, 412),)),
    # Medido em 19/12/2026: fica parado em (423,392), 352 leituras, e a conta01 o
    # bateu de (419,404). Na gravação de 14/12 ele já vinha puxado: aquele ponto de
    # luta, (389,412), fica a 39 u dele, fora da vista.
    # Butterfly Pupa, Larva e Seven Color Butterfly ficam na mesma sala. A limpeza é no
    # lugar seguro, (423,417), onde o usuário parou (22/12/2026). `puxar` é dele também:
    # 3 Butterfly Pupa em (386,447), (391,450) e (396,447), lidas na memória.
    Chefe("Angel Warrior Tang", 69, posicao=(423, 392), tank=(419, 404),
          apoio=(423, 414), seguro=(423, 417), limpeza=(423, 417),
          raio=8, rota="salaTres", saida="saidaDaSalaTres", mirantes=((423, 416),),
          puxar=(393, 449)),
    # Medido: chefe em (377,623), luta em (375,615) e (381,601); a conta01 bateu de
    # (376,618), a distância que o usuário quer em todos (21/12/2026). Sem
    # limpeza; só fica atacável com os 5 guardiões mortos.
    Chefe("Reviviscent Green Robe Master", 70, posicao=(377, 623),
          tank=(376, 618), apoio=(374, 602),
          seguro=(382, 597), limpeza=None, raio=0, rota="salaQuatro",
          saida=None),
)

# -- a sala 4: o anel e os 5 guardiões ----------------------------------------

# Volta fechada em torno do covil: andar pelo sentido mais curto, montado, sem
# cortar pelo meio (é onde está o chefe). O último nó é a chegada da sala.
ANEL = (
    (394, 609),
    (395, 634),
    (371, 644),
    (355, 623),
    (369, 606),
    (381, 607),
)
CHEGADA_DA_SALA_QUATRO: Ponto = (381, 607)

# O comando do NPC "Soul of ... Guardian"; `{npc}` é o id dele na lista de
# entidades, lido na hora. A volta ("Floating Soul") é o mesmo link, com o id dela.
COMANDO_DO_DUELO = "NpcDialog:duel?npc={npc}"


@dataclass(frozen=True)
class Guardiao:
    """Um dos 5 mobs do último chefe. `saida`: o nó do anel onde se fala com o
    NPC de ida; `luta`: onde se fica para bater nele; `ida`/`volta`: as conversas."""

    mob: str
    saida: Ponto
    luta: Ponto
    ida: AcaoDeNpc
    volta: AcaoDeNpc


# Na ordem do anel. Medido (ida e volta de Earth e Fire): os saltos conferem.
GUARDIOES = (
    Guardiao(
        "Earth Guardian", saida=(394, 609),
        # Medido na gravação: o mob apareceu em (432, 584).
        luta=(424, 590),
        ida=AcaoDeNpc(
            "Soul of Earth Guardian", "Yes!",
            (585, 454), (255, 412), (412, 596)),
        volta=AcaoDeNpc(
            "Floating Soul", "Yes.",
            (407, 306), (255, 396), (394, 609))),
    Guardiao(
        "Fire Guardian", saida=(395, 634),
        # Medido na gravação: o mob apareceu em (436, 663).
        luta=(426, 655),
        ida=AcaoDeNpc(
            "Soul of Fire Guardian", "Yes!",
            (574, 308), (255, 378), (414, 644)),
        volta=AcaoDeNpc(
            "Floating Soul", "Yes.",
            (390, 453), (255, 396), (395, 634))),
    Guardiao(
        "Water Guardian", saida=(371, 644),
        luta=(366, 679),
        ida=AcaoDeNpc(
            "Soul of Water Guardian", "Yes!",
            (485, 302), (255, 412), (369, 664)),
        volta=AcaoDeNpc(
            "Floating Soul", "Yes.",
            (491, 489), (255, 396), (371, 644))),
    Guardiao(
        "Wood Guardian", saida=(355, 623),
        luta=(323, 631),
        ida=AcaoDeNpc(
            "Soul of Wood Guardian", "Yes!",
            (394, 358), (255, 412), (334, 628)),
        volta=AcaoDeNpc(
            "Floating Soul", "Yes.",
            (632, 401), (255, 396), (355, 623))),
    Guardiao(
        "Metal Guardian", saida=(369, 606),
        luta=(347, 583),
        ida=AcaoDeNpc(
            "Soul of Metal Guardian", "Yes!",
            (276, 521), (255, 429), (354, 587)),
        volta=AcaoDeNpc(
            "Floating Soul", "Yes.",
            (493, 280), (255, 396), (369, 606))),
)
