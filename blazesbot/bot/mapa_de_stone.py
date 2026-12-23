"""Os dados de Stone City que mais de uma cave usa: o Rich Man (e a rota dele) e o
Panda para o MDV.

DEPENDÊNCIA CRUZADA: subiu de `bot/hollow/mapa_hollow.py` em 15/12/2026 para a CWC.
Quem usa: `mapa_hollow` (que põe estes valores nas suas tabelas), `hollow/andador`
e `bot/cwc/viagem.py`. Mexer aqui mexe nas duas caves. Rota: nós
(x, y, clique_x, clique_y), clique na base 1024x768.
"""
from __future__ import annotations

from .conversa_com_npc import AcaoDeNpc

ROTA_DO_PANDA = (
    (286, -517, 970, 116),
    (286, -501, 919, 100),
)

# Só a reserva: ao alcance do Rich a compra sai pela memória, sem andar.
ROTA_DO_RICH_MAN = (
    (169, -499, 910, 100),
    (158, -494, 908, 110),
)

# Só a reserva: ao alcance do Rich a compra sai pela memória, sem andar.
ROTA_DO_RICH_MAN = (
    (169, -499, 910, 100),
    (158, -494, 908, 110),
)

# Em `ir_direto_ao_fim`, de mais longe que o 1º nó, o caminho do jogo vai só a ele.
PELO_PRIMEIRO_NO = frozenset({"pandaMdv"})

# O nome na lista de entidades (conta01, 22/11/2026, id 1053337 em (287,-501)).
PANDA_PARA_O_MDV = AcaoDeNpc(
    "Panda from Moon Dragon Village", "to teleport to MDV",
    (525, 358), (295, 335), (1451, 1337), comando="traffic:Station?from=56&to=57")

COMPRA_NO_RICH_MAN = AcaoDeNpc(
    "Rich Man", "to buy Return Charm", (263, 327), (294, 394), None)

# Perto do Rich Man: a reserva quando o caminho do jogo e o Surroundings não chegam.
PONTO_DA_COMPRA = (178, -515)

__all__ = [
    "COMPRA_NO_RICH_MAN",
    "PANDA_PARA_O_MDV",
    "PELO_PRIMEIRO_NO",
    "PONTO_DA_COMPRA",
    "ROTA_DO_PANDA",
]
