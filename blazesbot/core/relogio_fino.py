"""Relógio fino do processo: `timeBeginPeriod(1)` -- espera curta dura o que pede.

Sem isto o Windows arredonda toda espera para o tique dele (~15,6 ms). Medido em
01/11/2026 (auditoria do ciclo BC, script isolado): `Event.wait(0,05)` durava
61,9 ms, `(0,12)` 125,2 ms, `(0,25)` 263,1 ms; com o período de 1 ms, 50,4 /
120,5 / 250,7 ms. A conta01 faz ~375 mil `BotContext.tick` por dia, e a volta de
golpe do combate cai de ~179 para ~167 ms.

Desde o Windows 10 2004 o período vale só para ESTE processo (não mexe no jogo
nem no resto do sistema). Ligado na importação, uma vez, por quem marca tempo
(`core/cronometro.py`, que o `BotContext` importa); devolvido na saída.
"""
from __future__ import annotations

import atexit
import ctypes

# INTERRUPTOR -- `False` deixa o período padrão do Windows.
RELOGIO_FINO = True

_LIGADO = False


def ligar() -> bool:
    global _LIGADO
    if _LIGADO or not RELOGIO_FINO:
        return _LIGADO
    try:
        winmm = ctypes.WinDLL("winmm")
        if winmm.timeBeginPeriod(1) == 0:  # TIMERR_NOERROR
            atexit.register(winmm.timeEndPeriod, 1)
            _LIGADO = True
    except (OSError, AttributeError):
        pass
    return _LIGADO


ligar()
