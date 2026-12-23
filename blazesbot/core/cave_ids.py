"""
IDs de cave para o comando `RequestIntoEctype:cave?id=N`.

Extraído do mapeamento do FaustoBot (`v2/01_Mapeamento_EntityList_e_Injecao.md`,
tabela de exemplos de comandos `NpcCommands.ByKey`). O HH (id=3) não está
nesse mapeamento — veio do código BlazesBot e se comprovou por medição ao
vivo.

As caves que ainda não temos no BlazesBot constam aqui para referência:
qualquer ecossistema novo só precisa importar o ID e chamar o ClientGate.

As 29 caves do jogo (NPC de entrada e saída, nome, nível pedido) estão em
`core/dados_do_mundo.py`, gerado das tabelas do WBOT. O gerador
(`tools/importar_dados_wbot.py`) confere que toda cave daqui existe lá; os ids
daqui continuam a fonte para o código que já roda.
"""

from __future__ import annotations

# Caves já implementadas no BlazesBot via ClientGate.
CAVE_HH = 3      # Happiness Hall — hh/entrada.py
CAVE_BC = 8      # Bewitcher Cave — bc/ui_service.py
CAVE_PCP = 45    # Purple Cloud Palace — pcp/entrada.py

# Caves conhecidas do FaustoBot, ainda não implementadas aqui.
CAVE_CWC = 18    # cwcEnter
CAVE_SSC = 15    # teleToSSC
CAVE_LW = 10     # teleToLw (Laurel Mountain / Ice Mirror Faerie)

# A quest do LW (Mystic Believer). A HH a consulta para não se confundir com o LW.
QUEST_DO_LW = 2790

# O LW e a HH usam o MESMO MAPA (medido 26/11/2026, `docs/REGRAS-DO-JOGO.md`):
# `location()` lê este nome dentro das duas (e na porta da HH), e a coordenada se
# sobrepõe. DEPENDÊNCIA CRUZADA: `hh/mapa_hh` (a porta e a caixa da HH) e
# `hollow/andador.etapa_do_lw` (estou dentro do LW?).
MAPA_DA_HH_E_DO_LW = "Black Wind Camp Dungeon"

__all__ = [
    "CAVE_BC",
    "CAVE_CWC",
    "CAVE_HH",
    "CAVE_LW",
    "CAVE_PCP",
    "CAVE_SSC",
    "MAPA_DA_HH_E_DO_LW",
    "QUEST_DO_LW",
]
