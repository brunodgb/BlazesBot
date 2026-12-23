"""Dados do Hollow, do LW e da quest de Super Skill.

FONTE: `FaustoBot/src/MFXBot.App/data/caves.json` e `Caves/HollowBot.cs`, código
testado no jogo (`CONTINUAR-NO-CLAUDE-CODE.md`, seção 7.2). Os valores entram
como estão, sem marca "a medir". As chaves de `ROTAS`, `NPCS` e `PONTOS` são os
nomes do FaustoBot, para a rotina poder ser conferida linha a linha com ele.
Ficam aqui só os dados que o `HollowBot`/`CaveKit` usam.
"""
from __future__ import annotations

import math

from ...core import stone_city
from .. import caminho_do_jogo
from ..conversa_com_npc import AcaoDeNpc
from ..fada_perto_do_aliado import Perigo
from ..mapa_de_stone import (
    COMPRA_NO_RICH_MAN,
    PANDA_PARA_O_MDV,
    PONTO_DA_COMPRA,
    ROTA_DO_PANDA,
    ROTA_DO_RICH_MAN,
)

BOSS_HOLLOW = "Hollow Demon Ghost"
BOSS_LW = "Ice Mirror Faerie"

# `Kite` (FaustoBot): o raio de perigo do Hollow. Lido pelo kite (`combate`) e pela
# Fada que anda até quem não vê (`fada_perto`). Não é o raio MEDIDO do AoE.
DISTANCIA_DO_KITE = 16

# As etapas: o número "State: [N]" do RaaskiBot, gravado para retomar e
# comparado entre as contas do grupo. 1, 5 e 6 não existem na rotina.
ETAPA_INICIO = 0
ETAPA_AT_MDV = 2
ETAPA_AT_CLEAR = 3
ETAPA_AT_SSC = 4
ETAPA_LW_AT_STONE = 7
ETAPA_LW_STONE_LAUREL = 8
ETAPA_LW_AT_LAUREL = 9
ETAPA_LW_AT_LW = 10
ETAPA_LW_TURN_IN = 11
ETAPA_SUPER_SKILL = 12

Ponto = tuple[int, int]


# Cada nó: (x, y, clique_x, clique_y), com o clique na base 1024x768. Clique
# perto de (919, 115) é no minimapa, preso ao canto superior direito; os outros
# são no mapa grande (M), centralizado e sem escala.
ROTAS: dict[str, tuple[tuple[int, int, int, int], ...]] = {
    "richMan": ROTA_DO_RICH_MAN,
    "courageMerchant": (
        (204, -498, 963, 119),
        (231, -499, 945, 116),
        (233, -516, 921, 131),
    ),
    "pandaMdv": ROTA_DO_PANDA,
    "teleFayMdv": (
        (1390, 1394, 952, 156),
        (1436, 1363, 963, 145),
        (1449, 1339, 931, 138),
    ),
    "toSSC": (
        (2739, -360, 928, 103),
        (2734, -300, 914, 57),
        (2715, -248, 901, 65),
        (2669, -252, 875, 119),
        (2625, -290, 877, 151),
        (2572, -321, 868, 145),
        (2518, -352, 867, 145),
        (2509, -365, 910, 127),
        (2512, -390, 922, 139),
        (2482, -425, 890, 149),
        (2420, -423, 860, 113),
        (2397, -403, 897, 96),
    ),
    # Refeita em 10/12/2026 (usuário: mais nós, liso, sem travar, o menor caminho e
    # longe das paredes, que dão lag e rollback). Calculada na grade de colisão do
    # SSC (cena 15 `ectype_wenzhudong`, `maps/sfb08` do data.evp): A* com custo
    # crescente a menos de 10 u da parede, cantos cortados só com visada a 6 u da
    # parede e um nó a cada <= 7 u. 381 u contra 390 da antiga (FaustoBot, 12 nós);
    # folga mínima de 5 u da parede nos nós novos. INTOCADOS: o 1º nó (a entrada) e
    # os dois últimos (o trajeto da limpeza: `fila_da_rota.repuxar_a_limpeza` anda
    # do penúltimo ao último; o último mantém o clique gravado). Os cliques dos nós
    # novos são calculados (1 px por metro, `origem_do_clique`): a corrida
    # (`bot/corrida_na_rota`) clica relativo à posição atual e não os usa.
    "toHollow": (
        (1444, -1480, 859, 116),
        (1437, -1480, 912, 115),
        (1431, -1479, 913, 114),
        (1424, -1479, 912, 115),
        (1417, -1479, 912, 115),
        (1411, -1478, 913, 114),
        (1404, -1478, 912, 115),
        (1397, -1478, 912, 115),
        (1391, -1477, 913, 114),
        (1384, -1477, 912, 115),
        (1377, -1477, 912, 115),
        (1370, -1477, 912, 115),
        (1364, -1476, 913, 114),
        (1357, -1476, 912, 115),
        (1350, -1476, 912, 115),
        (1344, -1475, 913, 114),
        (1337, -1475, 912, 115),
        (1330, -1475, 912, 115),
        (1324, -1474, 913, 114),
        (1317, -1474, 912, 115),
        (1315, -1470, 917, 111),
        (1313, -1466, 917, 111),
        (1313, -1460, 919, 109),
        (1313, -1453, 919, 108),
        (1313, -1447, 919, 109),
        (1314, -1440, 920, 108),
        (1314, -1434, 919, 109),
        (1314, -1428, 919, 109),
        (1314, -1421, 919, 108),
        (1314, -1415, 919, 109),
        (1317, -1409, 922, 109),
        (1321, -1404, 923, 110),
        (1324, -1398, 922, 109),
        (1328, -1393, 923, 110),
        (1331, -1387, 922, 109),
        (1338, -1389, 926, 117),
        (1344, -1390, 925, 116),
        (1351, -1392, 926, 117),
        (1356, -1388, 924, 111),
        (1360, -1385, 923, 112),
        (1365, -1381, 924, 111),
        (1370, -1377, 924, 111),
        (1374, -1374, 923, 112),
        (1379, -1370, 924, 111),
        (1380, -1365, 920, 110),
        (1382, -1361, 921, 111),
        (1383, -1356, 920, 110),
        (1389, -1356, 925, 115),
        (1395, -1356, 925, 115),
        (1401, -1356, 925, 115),
        (1407, -1356, 925, 115),
        (1413, -1356, 925, 115),
        (1416, -1360, 922, 119),
        (1420, -1364, 923, 119),
        (1423, -1368, 922, 119),
        (1430, -1368, 926, 115),
        (1437, -1368, 926, 115),
        (1424, -1395, 907, 141),
    ),
    "teleFay": (
        (176, -504, 936, 125),
        (178, -515, 921, 126),
    ),
    "toLw": (
        (-559, -861, 949, 132),
        (-503, -859, 973, 113),
        (-445, -862, 975, 118),
        (-399, -900, 963, 151),
        (-348, -903, 968, 118),
    ),
    "toIceMirror": (
        (93, 56, 914, 101),
        (100, 85, 926, 87),
        (123, 107, 941, 94),
        (158, 133, 953, 90),
        (141, 186, 903, 64),
        (119, 207, 898, 95),
        (95, 217, 896, 105),
        (56, 212, 882, 120),
        (35, 172, 897, 157),
    ),
    "toArcaneWarrior": (
        (268, -547, 915, 139),
    ),
}

NPCS: dict[str, AcaoDeNpc] = {
    "sell": AcaoDeNpc(
        "Rich Man", "to sell",
        (263, 327), (272, 432), None),
    "buy": COMPRA_NO_RICH_MAN,
    "pandaMdv": PANDA_PARA_O_MDV,
    "mysticBelieverDeliverHollow": AcaoDeNpc(
        "Mystic Believer", "to turn in the Hollow quest",
        (529, 487), (288, 335), None, quest=2791),
    "mysticBelieverGetHollow": AcaoDeNpc(
        "Mystic Believer", "to get the Hollow quest",
        (529, 487), (288, 353), None, quest=2791),
    "mysticBelieverLW": AcaoDeNpc(
        "Mystic Believer", "to get the LW quest",
        (529, 487), (280, 338), None, quest=2790),
    "teleToClearWaterDam": AcaoDeNpc(
        "Transport Fay", "to teleport to Clear Water Dam",
        (490, 458), (288, 522), (2730, -373), comando="traffic:Station?from=57&to=31"),
    "teleToSSC": AcaoDeNpc(
        "Spider Catacomb Child", "to enter the cave",
        (336, 455), (283, 367), (1507, -1479)),
    "teleToLaurel": AcaoDeNpc(
        "Transport Fay", "to teleport to Laurel Mountain",
        (474, 466), (313, 453), (-590, -843), comando="traffic:Station?from=32&to=15"),
    "teleToLw": AcaoDeNpc(
        "Scrapped Machine Man", "to enter the cave",
        (521, 466), (320, 368), (98, 41)),
    "teleToStone": AcaoDeNpc(
        "Transport Fay", "to teleport to Stone City",
        (490, 458), (299, 380), (288, -499), comando="traffic:Station?from=57&to=56"),
    "courageMerchantGet": AcaoDeNpc(
        "Courage Merchant", "to exchange some Courage Badge",
        (289, 416), (286, 499), None, quest=2809),
    "courageMerchantDeliver": AcaoDeNpc(
        "Courage Merchant", "to turn in the exchange quest",
        (289, 416), (286, 335), None, quest=2809),
    # Courage Herald (quest 2612, npc 1053350 em (229, -510)): 1 Hero Badge por 200
    # Courage Badge. SÓ pela memória (`bot/soul_bell`): sem clique medido, zerados.
    "courageHeraldGet": AcaoDeNpc(
        "Courage Herald", "to exchange a Hero Badge", (0, 0), (0, 0), None, quest=2612),
    "courageHeraldDeliver": AcaoDeNpc(
        "Courage Herald", "to turn in the Hero Badge exchange", (0, 0), (0, 0), None,
        quest=2612),
    "arcaneWarriorGet": AcaoDeNpc(
        "Arcane Warrior", "to get the Super Skill quest",
        (432, 413), (307, 623), None, quest=2542),
    "arcaneWarriorDeliver": AcaoDeNpc(
        "Arcane Warrior", "to turn in the Super Skill quest",
        (432, 413), (307, 605), None, quest=2542),
    "immortalLee": AcaoDeNpc(
        "Immortal Lee", "to buy some Energy Charms",
        (832, 400), (280, 429), None),
}

PONTOS: dict[str, Ponto] = {
    "stoneCharm": PONTO_DA_COMPRA,
    "stoneImmortalLee": (272, -522),
    "nearMysticBeliever": (1356, 1437),
    # O ÚNICO lugar de pegar e entregar quest no Mystic Believer, ~7 u do NPC
    # (1357, 1435). A rota "mysticBeliever", que acabava a 1 u do NPC, saiu
    # (usuário, 12/12/2026, print do minimapa: "qualquer outro deve ser removido").
    "questMysticBeliever": (1363, 1431),
    "sscDoor": (2397, -403),
    "hollowSafe": (1447, -1370),
    "hollowWeakChar": (1435, -1357),
    # Onde a conta fraca espera a limpeza, depois de passar pelo último nó da
    # toHollow (usuário, 05/12/2026: no hollowWeakChar a Fada morreu na limpeza).
    "hollowFracaNaLimpeza": (1413, -1388),
    "hollowFight": (1458, -1361),
    "hollowKite": (1447, -1370),
}

# A Fada que anda até quem não vê não para dentro do raio do Kite (`fada_perto_do_aliado`).
PERIGO_DO_HOLLOW = Perigo(BOSS_HOLLOW, PONTOS["hollowFight"], DISTANCIA_DO_KITE)


# OS LUGARES DA LARGADA (especificação do Hollow, usuário, 21/11/2026), lidos em
# `Memory.location()`. Nestes, a largada NÃO usa Guild Token nem Return Charm.
# `Jail of Screw Bay` é a área de FORA, onde fica a porta do SSC
# (docs/REGRAS-DO-JOGO.md, seção "Hollow, LW e quest de Super Skill").
LUGAR_DE_MDV = "Moon Dragon Village"
# Mais perto do Mystic Believer do que isto = ainda em MDV (`fluxo._do_super_skill`).
ALCANCE_DE_MDV = 55
LUGARES_DE_CLEAR_WATER_DAM = (
    "Market of Clear Water Dam",
    "New Field of Loo's Village",
    "Old Field of Loo's Village",
    "Jail of Screw Bay",
)
# O nome da memória fica PRESO no mapa anterior (27/11/2026: 'Cloud Island' e
# 'Cloud Palace' já em Stone City e em West Suburb). A chegada do teleporte vale
# também pelo POUSO medido (2730,-373): a Fay de Stone (32->31) e a de MDV (57->31)
# deixam no mesmo ponto. Sem isso, o comando de teto 2 s cairia na reserva já do
# lado de lá, e a Fay de lá não tem o link de Clear Water Dam.
RAIO_DO_POUSO_EM_CWD = 10.0


def em_clear_water_dam(local: str | None, pos: tuple[int, int] | None = None) -> bool:
    """Em Clear Water Dam pelo nome do lugar OU no pouso medido do teleporte."""
    pouso = NPCS["teleToClearWaterDam"].chegada
    return local in LUGARES_DE_CLEAR_WATER_DAM or (
        pos is not None and pouso is not None
        and math.dist(pos, pouso) <= RAIO_DO_POUSO_EM_CWD)
# O link do destino no diálogo da Transport Fay de Stone City (abaixo da dobra:
# rola com `dialogo_seta_baixo.png`, como a HH).
LINK_CLEAR_WATER_DAM = "link_clear_water_dam.png"


# Raio em volta do Mystic Believer que conta como MDV quando o nome do lugar está
# preso (não medido: o MDV vai do Mystic (1357, 1435) à chegada do Panda
# (1451, 1337), ~140 u).
RAIO_DO_MDV = 300

# O lugar que a POSIÇÃO afirma quando se está no ponto de nascer dentro do SSC.
LUGAR_ENTRADA_DO_SSC = "entrada do SSC"

# Dentro do SSC o nome do lugar fica PRESO em "Jail of Screw Bay", que é a área da
# porta, FORA (Bob, 25/11/2026; conta12, 28/11/2026 23:11: depois de o bot
# reabrir no ponto do Hollow, a largada achou que estava em Clear Water Dam e tentou
# a rota toSSC a 1355 m). Perto da rota toHollow = dentro. NÃO medido: o raio.
RAIO_DENTRO_DO_SSC = 80


def dentro_do_ssc(pos: tuple[int, int] | None) -> bool:
    """A posição é de dentro do SSC (a rota toHollow e o Hollow)?"""
    return pos is not None and min(
        math.dist(pos, (x, y)) for x, y, _, _ in ROTAS["toHollow"]) <= RAIO_DENTRO_DO_SSC


def na_rota_da_porta(pos: tuple[int, int] | None) -> bool:
    """A posição é da rota toSSC (Clear Water Dam, do pouso até a porta)?"""
    return pos is not None and min(
        math.dist(pos, (x, y)) for x, y, _, _ in ROTAS["toSSC"]) <= RAIO_DENTRO_DO_SSC


def lugar_lido(ctx) -> str | None:
    """O nome do lugar para a largada, corrigido onde a memória fica presa.

    Em Stone City vale a zona do jogo ('Moon Dragon Village' preso, 04/12/2026).
    Na rota da porta do SSC vale Clear Water Dam: a conta12 em (2401, -412),
    a 10 u da porta, lia 'Ancient Catacomb' e a largada gastou o Guild Token
    (04/12/2026 22:42). O raio é o mesmo de `dentro_do_ssc`, NÃO medido.
    """
    zona, memoria = caminho_do_jogo.zona_atual(ctx), ctx.memory
    if zona == stone_city.NOME_DE_STONE_CITY:
        return zona
    local, pos = caminho_do_jogo.nome_do_lugar(ctx), memoria.position()
    if local in LUGARES_DE_CLEAR_WATER_DAM or not na_rota_da_porta(pos):
        return local
    ctx.log.info("Hollow: o nome do lugar diz %r (zona do jogo %r), mas estou na "
                 "rota da porta do SSC em %s; vale Clear Water Dam.", local, zona, pos)
    return "Jail of Screw Bay"
