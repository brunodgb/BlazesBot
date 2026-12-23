"""Caves e zonas do mundo: NPC de entrada e saída, nome, nível pedido; zonas com o nível dos monstros.

GERADO por `python -m blazesbot.tools.importar_dados_wbot`: não edite à mão,
rode o gerador. Fonte: tabelas do WBOT v2.100 (`src/dados`), extraídas do
cliente OFICIAL; extraído em 06/12/2026. Nomes vêm como o jogo
escreve (há espaço no fim em alguns: compare com `.strip()`).

Coordenadas: x, y do jogo (as da memória), `mapa`/`cena` = ContinentId do Lua
(1 = mundo principal, 17 = Cloud Island, 56 = Jade City). Nada
aqui foi medido ao vivo pelo BlazesBot, salvo o que o gerador confere
(`tools/importar_dados_wbot.conferir`): dado de referência até um item medir.
"""
from __future__ import annotations

from typing import NamedTuple


class EntradaDeCave(NamedTuple):
    """NPC que abre a cave (`RequestIntoEctype:cave?id=<cena>`), do lado de fora."""

    npc_tipo: int
    npc_nome: str
    mapa: int
    x: int
    y: int


class SaidaDeCave(NamedTuple):
    """NPC de saída, DENTRO da cave (coordenada da instância)."""

    npc_tipo: int
    npc_nome: str
    x: int
    y: int


class Zona(NamedTuple):
    """Retângulo da zona (`cima > baixo`: y cresce para cima) e o nível dos monstros."""

    id: int
    cena: int
    esquerda: int
    cima: int
    direita: int
    baixo: int
    nivel_min: int
    nivel_max: int
    nome: str


# cena da cave -> NPCs de entrada (1 a 3; o id da cave é a própria cena)
ENTRADAS_DE_CAVE: dict[int, tuple[EntradaDeCave, ...]] = {
    2: (EntradaDeCave(165, 'Elite Ghost Captain', 1, -172, -208),),
    3: (EntradaDeCave(278, 'Elite Axe Monk Soldier ', 1, -343, -287),),
    4: (EntradaDeCave(4335, 'Skull Herald', 1, -1206, -1997),),
    5: (EntradaDeCave(404, 'Ancient Rattan', 1, -211, -825),),
    6: (EntradaDeCave(3130, 'Monk Prentice', 1, 397, 1151),),
    7: (EntradaDeCave(3324, 'Fairy Prentice', 1, 391, 1154),),
    8: (EntradaDeCave(4484, 'Skull Herald', 1, 1396, -635),),
    10: (EntradaDeCave(4669, 'Scrapped Machine Man', 1, -349, -904),),
    13: (EntradaDeCave(4777, 'Seven Stars Stage Child', 1, 2711, -453),),
    15: (EntradaDeCave(4848, 'Spider Catacomb Child', 1, 2402, -412),),
    16: (EntradaDeCave(4938, 'Sir Moon Dragon', 17, 1512, 1756),),
    18: (EntradaDeCave(5146, '', 17, 1655, 1014),),
    19: (EntradaDeCave(41, 'White Cloud Master', 1, 397, 185),),
    20: (EntradaDeCave(5543, 'Hollow Swordsman', 1, -809, -42),),
    22: (EntradaDeCave(5676, 'Teleport Priest', 1, -1506, -137),),
    23: (EntradaDeCave(5694, 'Ghost Flame', 1, -1762, 226),),
    26: (EntradaDeCave(2876, 'Elite Ghost Captain', 1, -172, -208),),
    30: (EntradaDeCave(427, 'Silver Bearded Slaver', 17, 315, 1427), EntradaDeCave(8895, 'Silver Bearded Slaver', 17, 321, 1433), EntradaDeCave(8637, 'Silver Bearded Slaver', 17, 321, 1433),),
    34: (EntradaDeCave(9400, 'Lotus Treasure Light', 17, 1428, 794),),
    33: (EntradaDeCave(11096, 'Entrance of Devil Realm', 32, 506, 514),),
    44: (EntradaDeCave(9848, '', 56, -276, 2213), EntradaDeCave(538, '', 56, -276, 2213),),
    45: (EntradaDeCave(1742, 'Soul of Flood Dragon', 17, -715, 693),),
    63: (EntradaDeCave(2455, 'Entrance of Space Hole', 56, -57, 2705),),
    67: (EntradaDeCave(2406, 'Strange Hollow', 56, -537, 2611),),
    68: (EntradaDeCave(2453, 'Entrance of Gu Huang Forbidden Area', 56, -583, 2915),),
    69: (EntradaDeCave(2556, "Gate of Sorcerer's Grave", 56, -644, 2931),),
    73: (EntradaDeCave(1927, 'Meteorolite Mountain Entrance', 56, -150, 2858), EntradaDeCave(1402, 'Meteorolite Mountain Entrance', 56, -147, 2858),),
    74: (EntradaDeCave(1927, 'Meteorolite Mountain Entrance', 56, -150, 2858), EntradaDeCave(1402, 'Meteorolite Mountain Entrance', 56, -147, 2858),),
    75: (EntradaDeCave(31001, 'table_npc_31001', 56, 351, 3012),),
}

# cena da cave -> NPCs de saída lá dentro
SAIDAS_DE_CAVE: dict[int, tuple[SaidaDeCave, ...]] = {
    2: (SaidaDeCave(184, 'Elite Ghost Captain', 472, -210), SaidaDeCave(178, 'Soul in Durance', 118, 201),),
    3: (SaidaDeCave(417, 'Servant Child', 530, 121), SaidaDeCave(279, 'Elite Axe Monk Soldier ', 55, 30),),
    4: (SaidaDeCave(4334, 'Skull Herald', 107, -195),),
    5: (SaidaDeCave(405, 'Ancient Rattan', 36, -454), SaidaDeCave(416, 'Captured Child', 161, 231),),
    6: (SaidaDeCave(3129, 'Monk Prentice', 53, 30), SaidaDeCave(3129, 'Monk Prentice', 110, 340),),
    7: (SaidaDeCave(3325, 'Fairy Prentice', 138, 30), SaidaDeCave(3325, 'Fairy Prentice', 186, 465),),
    8: (SaidaDeCave(4483, 'Skull Herald', 83, -397), SaidaDeCave(4483, 'Skull Herald', 430, 53),),
    10: (SaidaDeCave(4670, 'Scrapped Machine Man', 97, 41),),
    13: (SaidaDeCave(4778, 'Seven Stars Stage Child', 151, 58),),
    15: (SaidaDeCave(4847, 'Spider Catacomb Child', 1512, -1480),),
    16: (SaidaDeCave(4939, 'Sword Warrior', 417, 534),),
    18: (SaidaDeCave(5147, 'Buddha Lotus', 210, 55), SaidaDeCave(5147, 'Buddha Lotus', 389, 600),),
    19: (SaidaDeCave(5333, 'Floating Ghost', 680, 27),),
    20: (SaidaDeCave(5562, 'Little Snow Fox', 729, 611), SaidaDeCave(5544, 'Puzzled Goblin', 696, 529),),
    22: (SaidaDeCave(5677, 'Teleport Priest', 564, 1339),),
    23: (SaidaDeCave(5695, 'Ghost Flame', -547, 1993),),
    26: (SaidaDeCave(2877, 'Elite Ghost Captain', 807, -1505),),
    30: (SaidaDeCave(8638, 'Justice League Member', 707, -1468),),
    33: (SaidaDeCave(3869, 'Wuhua Guide', 472, 349), SaidaDeCave(3869, 'Wuhua Guide', 1406, 301),),
    34: (SaidaDeCave(9401, 'Lotus Treasure Light', -97, 638),),
    44: (SaidaDeCave(8849, '', 718, -167),),
    45: (SaidaDeCave(1743, 'Soul of Flood Dragon', 336, -850), SaidaDeCave(1743, 'Soul of Flood Dragon', 349, -71), SaidaDeCave(1743, 'Soul of Flood Dragon', 1196, -777), SaidaDeCave(1743, 'Soul of Flood Dragon', 1969, -904),),
    73: (SaidaDeCave(3564, 'Meteorolite Mountain Teleporter', 4487, 1332),),
    74: (SaidaDeCave(3533, 'Meteorolite Mountain Teleporter', 5969, 454),),
}

# cena da cave -> nome em inglês (texto do link de entrada)
NOME_DA_CAVE: dict[int, str] = {
    2: 'Cloud Mountain Snake Cave',
    3: 'Mercy Temple Happiness Hall',
    4: 'Whorl Mountain Fantasy Palace',
    5: 'Tiger Mountain Rattan Cave',
    6: 'Lotus Cave',
    7: 'Tide Cave',
    8: 'Vast Mountain Bewitcher Cave',
    10: 'Laurel Mountain Laurel Wonderland',
    13: 'Ichthyoid Cave Seven Stars Stage',
    15: 'Spider Catacomb',
    16: 'Simen Mountain Silver Fox Cave',
    18: 'Barbarian Mountain Chill Wind Cave',
    19: 'Cloud Mountain Bamboo Valley',
    20: 'North Resting Place Ease Cloud Cave',
    22: 'Murk Woods',
    23: 'Dark Stone Area',
    26: 'Snake Cave (scenario)',
    33: 'Devil Realm',
    34: 'Peacock River Sorrow Cave',
    44: 'West Palace',
    45: 'Purple Cloud Palace',
    63: 'Space Hole',
    67: 'Strange Hollow',
    68: 'Gu Huang Forbidden Area',
    69: "Sorcerer's Grave",
    73: 'Peak of Meteorolite Mountain',
    74: 'Saturn Palace',
}

# cena da cave -> nível mínimo para entrar (ectype.csv)
NIVEL_DA_CAVE: dict[int, int] = {
    2: 15,
    3: 25,
    4: 40,
    5: 15,
    6: 10,
    7: 20,
    8: 45,
    10: 35,
    11: 1,
    13: 55,
    15: 60,
    16: 61,
    18: 65,
    19: 10,
    20: 25,
    22: 30,
    23: 35,
    24: 35,
    26: 15,
    30: 71,
    33: 86,
    34: 70,
    44: 75,
    45: 84,
    73: 82,
    74: 83,
    75: 83,
}

ZONAS: tuple[Zona, ...] = (
    Zona(1, 1, 47, -369, 466, -740, 15, 70, 'Stone City'),
    Zona(2, 1, -548, -316, -153, -610, 23, 28, 'Black Wind Camp'),
    Zona(3, 1, -170, 666, 463, 296, 5, 10, 'Sky Village'),
    Zona(4, 1, -689, -884, -315, -1476, 31, 35, 'Laurel Mountain'),
    Zona(5, 1, -159, -858, 398, -1243, 10, 30, 'Tiger Mountain'),
    Zona(6, 1, -1222, -1448, -851, -1965, 41, 45, 'Whorl Mountain'),
    Zona(7, 1, -1183, -930, -865, -1232, 10, 70, 'Snow Mountain'),
    Zona(8, 1, -187, -1383, 149, -1675, 8, 60, 'Sand Village'),
    Zona(9, 1, 264, 142, 730, -212, 10, 20, 'Cloud Mountain'),
    Zona(10, 1, 376, 1181, 508, 920, 1, 60, 'Green Scarp'),
    Zona(11, 1, -108, 1434, 140, 902, 1, 5, 'Golden Peak Mountain'),
    Zona(12, 1, -457, 1134, -132, 813, 4, 5, 'Blue Mountain'),
    Zona(13, 1, -148, -1862, 199, -2218, 1, 5, 'Darkness Valley'),
    Zona(14, 1, -712, -1607, -542, -2234, 4, 10, 'Flowers Mountain'),
    Zona(15, 1, 512, -256, 1535, -768, 45, 49, 'Vast Mountain'),
    Zona(17, 1, 1536, -257, 2047, -512, 50, 51, "Dai's Field"),
    Zona(18, 1, 2603, 2500, 2700, 2471, 0, 0, 'Junior PK Arena'),
    Zona(19, 1, 2138, 2468, 2175, 2431, 49, 49, 'Senior PK Arena'),
    Zona(20, 14, 632, 181, 998, 43, 0, 0, 'Group Arena'),
    Zona(21, 17, 1326, 1521, 1936, 1365, 60, 65, 'Simen Mountain'),
    Zona(22, 17, 1024, 2047, 1535, 1792, 64, 65, 'West of Simen Mountain'),
    Zona(23, 17, 1548, 1274, 1922, 512, 68, 70, 'Barbarian Mountain'),
    Zona(24, 1, 1280, 2559, 1535, 2304, 8, 8, 'Expert PK Arena'),
    Zona(25, 2, 0, 255, 511, -256, 0, 0, 'Cloud Mountain Snake Cave'),
    Zona(26, 3, 0, 255, 639, 0, 0, 0, 'Black Wind Camp Happiness Hall'),
    Zona(27, 4, -256, 255, 255, -256, 41, 43, 'map_zone27'),
    Zona(28, 5, 0, 255, 255, -512, 0, 0, 'Tiger Mountain Rattan Cave'),
    Zona(29, 8, 0, 255, 511, -256, 45, 49, 'map_zone29'),
    Zona(30, 13, -256, 767, 255, 0, 55, 59, 'map_zone30'),
    Zona(31, 10, 0, 511, 511, 0, 35, 40, 'map_zone31'),
    Zona(32, 15, 1280, -1280, 1535, -1536, 60, 60, 'map_zone32'),
    Zona(33, 16, 256, 1023, 511, 512, 62, 65, 'map_zone33'),
    Zona(34, 18, 127, 451, 365, 370, 67, 69, 'map_zone34'),
    Zona(35, 6, 0, 511, 255, 0, 10, 11, 'map_zone35'),
    Zona(36, 7, 0, 511, 255, 0, 20, 21, 'map_zone36'),
    Zona(37, 1, -997, -156, -692, -461, 26, 28, 'Beauty Village'),
    Zona(38, 19, 512, 255, 767, 0, 11, 12, 'Cloud Mountain Bamboo Valley'),
    Zona(39, 20, 512, 767, 767, 512, 26, 29, 'North Resting Place Ease Cloud Cave'),
    Zona(40, 21, 256, -256, 512, -521, 69, 69, 'South Border Land'),
    Zona(41, 1, -1591, 209, -1143, -28, 35, 39, 'Thunder Ridge'),
    Zona(42, 22, 568, 1722, 696, 1350, 30, 33, 'map_zone42'),
    Zona(43, 17, 625, 1477, 1207, 1189, 71, 75, 'Peace Island'),
    Zona(44, 17, 27, 1235, 984, 331, 71, 73, 'South Rock'),
    Zona(45, 17, -850, 1319, -137, 632, 74, 75, 'Cloud Island'),
    Zona(46, 26, 814, -1366, 947, -1443, 16, 17, 'Scenario Snake Cave'),
    Zona(47, 56, 256, 2047, 511, 1792, 76, 80, 'Jade City'),
    Zona(48, 55, -768, 2303, -513, 2048, 80, 80, 'Li Tribe'),
    Zona(49, 56, 0, 2047, 255, 1792, 77, 80, 'Jia Tribe and Lu Tribe'),
    Zona(50, 56, 0, 1791, 255, 1536, 78, 78, 'Merino Coast'),
    Zona(51, 31, 563, 359, 718, 249, 10, 86, 'Violent Wind Valley'),
    Zona(52, 31, 584, 739, 743, 608, 85, 85, 'Torn Land'),
    Zona(53, 31, 876, 995, 1277, 783, 85, 85, 'Forgotten Land'),
    Zona(54, 31, 1029, 463, 1159, 138, 85, 85, 'Wuhua Tribe'),
    Zona(55, 32, 506, 609, 626, 513, 86, 86, 'Asura Palace'),
    Zona(88, 56, -512, 3071, -257, 2816, 80, 84, 'Grey Dragon Land'),
    Zona(89, 56, 256, 2815, 511, 2560, 84, 84, 'Docile Tortoise Land'),
    Zona(90, 56, -768, 3071, -513, 2816, 81, 83, 'Vigorous Tiger Land'),
    Zona(91, 56, -512, 2559, -257, 2320, 81, 81, 'Flame Phoenix Land'),
    Zona(92, 24, 256, 255, 767, -256, 0, 0, 'Guild Soul War'),
    Zona(93, 29, -87, 427, 160, 358, 0, 0, 'Peach Banquet'),
    Zona(94, 28, 512, -769, 1023, -1792, 60, 60, 'Azure Dragon City'),
    Zona(95, 25, 512, -769, 1023, -1792, 60, 60, 'Phoenix City'),
    Zona(96, 27, 512, -769, 1023, -1792, 60, 60, 'Kylin City'),
    Zona(97, 12, 512, 255, 767, -512, 0, 0, 'map_zone97'),
)
