"""Ecossistema **Hollow**: Hollow Demon Ghost em grupo, LW (Ice Mirror Faerie) e
quest de Super Skill.

O comportamento é o de `FaustoBot/src/MFXBot.Core/Caves/HollowBot.cs`, código
testado no jogo (`CONTINUAR-NO-CLAUDE-CODE.md`, seção 7.2). Rotas, NPCs e pontos
estão em `mapa_hollow.py`; a máquina de estados, em `routine.py`. Estado do porte:
`docs/decisoes/hollow.md`.

**UM ECOSSISTEMA NUNCA IMPORTA DO OUTRO** (`bc/`, `hh/`, `pcp/`, `app/`,
`hollow/`): o que eles têm em comum sobe para `bot/` ou `core/`
(`tests/test_ecossistemas.py`). Quando o Hollow encadeia a BC (`startBc`), ele
troca a função da conta e devolve o controle; quem despacha a BC é o supervisor.

A rotina tem cave, NPCs, chefes e sincronia de etapas próprios, e por isso não é
um modo da BC.
"""
from __future__ import annotations

from . import mapa_hollow
from .routine import ESTADOS_DENTRO_DO_HOLLOW, HollowRoutine, HollowState

__all__ = [
    "ESTADOS_DENTRO_DO_HOLLOW",
    "HollowRoutine",
    "HollowState",
    "mapa_hollow",
]
