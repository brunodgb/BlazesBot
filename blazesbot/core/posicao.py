"""Posição do personagem SEM o pico de leitura -- para quem DECIDE com ela.

O PICO (medido em 01/11/2026): `Memory.position` às vezes devolve, por 5-14 ms,
uma posição VELHA do próprio personagem (1-9 s atrás no caminho, 12-67 u de
distância) e volta sozinha. Laço apertado de leitura, 4 trajetos da escada do
Secret Altar: 3 picos, de 5,5 / 13,4 / 14,4 ms. Na trilha a 20 Hz: 211 picos em
605 trajetos. Quem decidiu com um pico mandou 34 cliques de andar para trás.

A correção: se a leitura nova está mais longe da anterior do que o personagem
consegue andar no intervalo, RELÊ depois de `RELEITURA_DO_PICO` (maior que o
pico mais longo medido) e fica com a releitura. Rollback de verdade continua lá
na releitura e passa -- custa só a releitura.

QUEM NÃO USA: a trilha (`core/trilha.py`) lê `Memory.position` cru de
propósito: é ela que mede o pico. Dependência cruzada: hoje só
`Navigator.position` (bot/navegacao.py) usa esta peça.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable

# INTERRUPTOR -- `False` devolve a leitura crua, como antes.
FILTRAR_PICO_DE_POSICAO = True

# Maior que o pico mais longo medido (14,4 ms) com folga de 2x.
RELEITURA_DO_PICO = 0.03

# Montaria com a skill de velocidade: até 15 u/s (`core/trilha.py`). Mais 4 u de
# folga (arredondamento, rollback curto) -- o menor pico medido foi de 12 u.
VELOCIDADE_MAXIMA = 15.0
FOLGA_DO_SALTO = 4.0

Ponto = tuple[int, int]


class PosicaoSemPico:
    def __init__(self, ler: Callable[[], Ponto | None],
                 esperar: Callable[[float], object]) -> None:
        self._ler, self._esperar = ler, esperar
        self._ultima: tuple[Ponto, float] | None = None

    def ler(self) -> Ponto | None:
        pos = self._ler()
        if pos is None:
            return None
        agora = time.monotonic()
        if FILTRAR_PICO_DE_POSICAO and self._ultima is not None:
            anterior, quando = self._ultima
            if math.dist(pos, anterior) > VELOCIDADE_MAXIMA * (agora - quando) + FOLGA_DO_SALTO:
                self._esperar(RELEITURA_DO_PICO)
                pos = self._ler() or pos
                agora = time.monotonic()
        self._ultima = (pos, agora)
        return pos


__all__ = ["FILTRAR_PICO_DE_POSICAO", "RELEITURA_DO_PICO", "PosicaoSemPico"]
