"""DESTRAVAR PELO CHÃO: clique ESQUERDO na cena 3D quando o personagem congela.

Medido em 23/11/2026, conta01 (BC): depois de um rollback de (176,-512) para
(157,-499) em Stone City, o personagem ficou 12 min na MESMA coordenada. Clique de
minimapa, auto-path do Surroundings e interact não moveram nada; o clique
esquerdo do usuário no chão destravou na hora (`docs/REGRAS-DO-JOGO.md`, "Rollback
e lag").

Fica fora do `navegacao.py` porque ele está no teto de linhas do portão. Quem
chama hoje: `bc/routine.py`, na falha de abrir a Fay estando em Stone City.
"""
from __future__ import annotations

from ..core import espera
from ..core.coords import Anchor, _from_base
from ..core.zones import distancia_linear
from .context import BotContext
from .navegacao import RUIDO_DA_POSICAO, SEGUNDOS_POR_CLIQUE_CIRCULO

# Deslocamentos a partir do centro da cena, na base 1024x768 (`Anchor.WORLD`).
# NÃO MEDIDOS: qualquer passo serve, quem decide é a posição conferida depois.
# Abaixo e aos lados do personagem, nunca em cima dele; a direção gira a cada
# chamada para uma parede não fazer todas falharem.
PASSOS_NO_CHAO = ((0, 110), (130, 40), (-130, 40))

_vez = 0


def destravar_pelo_chao(ctx: BotContext) -> bool:
    """Um clique no chão; True se o personagem saiu do lugar."""
    global _vez
    antes = ctx.memory.position()
    if antes is None:
        return False
    dx, dy = PASSOS_NO_CHAO[_vez % len(PASSOS_NO_CHAO)]
    _vez += 1
    ctx.click(_from_base(512 + dx, 384 + dy, Anchor.WORLD).at(*ctx.input.client_size()))
    def saiu() -> bool:
        agora = ctx.memory.position()
        return agora is not None and distancia_linear(antes, agora) > RUIDO_DA_POSICAO

    andou = espera.ate(saiu, ctx=ctx, teto=SEGUNDOS_POR_CLIQUE_CIRCULO, passo=0.1,
                       o_que="destravar-pelo-chao")
    ctx.log.warning("Destravar pelo chão: clique esquerdo na cena (%+d, %+d) de %s -- %s",
                    dx, dy, antes, "andou" if andou else "NÃO saiu do lugar")
    return andou
