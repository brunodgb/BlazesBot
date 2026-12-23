"""Ecossistema **PCP** — o farm de grupo da dungeon Purple Cloud Palace.

===========================================================================
A REGRA DOS ECOSSISTEMAS
===========================================================================

O BlazesBot é UM sistema com vários ecossistemas:

    blazesbot/bot/bc/    o farm de boss-rush da Bewitcher Cave
    blazesbot/bot/app/   a macro de teclado, independente da cave
    blazesbot/bot/hh/    4 bosses na Black Wind Camp Dungeon
    blazesbot/bot/pcp/   este aqui — fases de limpeza e bosses no PCP

**UM ECOSSISTEMA NUNCA IMPORTA DO OUTRO.** O que eles têm em comum sobe para
as camadas de baixo, e é só isso que pode ser compartilhado:

    blazesbot/bot/       o SISTEMA: supervisor, contexto, login, watchdog,
                         navegação e a rotina base de cave (`RotinaDeCave`).
    blazesbot/core/      capacidades que não sabem que ecossistema existe:
                         teclado e mouse, memória, log, rota, coordenadas.

Configuração global é compartilhada de propósito: descreve o jogo, não o
ecossistema.
"""
from __future__ import annotations

from . import mapa_pcp
from .routine import ESTADOS_DENTRO_DO_PCP, PCPRoutine, PCPState

__all__ = [
    "ESTADOS_DENTRO_DO_PCP",
    "PCPRoutine",
    "PCPState",
    "mapa_pcp",
]
