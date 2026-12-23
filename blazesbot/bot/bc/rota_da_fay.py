"""Da chegada da Fay ao Skull Herald pelo MENOR CAMINHO (usuário, 28/11/2026).

O auto-path do jogo (`caminho_do_jogo`, pelo `Navigator.goto`) dava volta:
p50 27,7 s nesse trecho. A rota fixa `mapa_bc.CAMINHO_DA_FAY_A_ENTRADA` tem
221 u (a reta, 219 u) e vai pelo minimapa (`follow_path`). O caminho do jogo
continua de reserva: quem chama segue por ele quando isto devolve False.
Porquê e medição: `docs/decisoes/navegacao.md`, seção "Da Fay ao Skull Herald".
"""
from __future__ import annotations

from ...core import trilha
from . import mapa_bc

# False = de volta ao auto-path do jogo em todo o trecho.
ROTA_DA_FAY_PELO_MENOR_CAMINHO = True


def andar(ctx, nav) -> bool:
    """True = chegou ao fim da rota. False sem andar quando o personagem não
    está na chegada da Fay; False depois de andar quando a rota não completou
    (o caminho do jogo segue dali)."""
    if not ROTA_DA_FAY_PELO_MENOR_CAMINHO:
        return False
    pos = ctx.memory.position()
    if pos is None or (mapa_bc.distancia(pos, mapa_bc.CHEGADA_DA_FAY)
                       > mapa_bc.PERTO_DA_CHEGADA_DA_FAY):
        return False
    caminho = mapa_bc.CAMINHO_DA_FAY_A_ENTRADA
    ctx.log.info("Da Fay ao Skull Herald pelo menor caminho (%s waypoints)",
                 len(caminho))
    rota = tuple(mapa_bc.Waypoint(*p, "Ghost Din Woods") for p in caminho)
    with trilha.gravando(ctx, mapa_bc, rota):
        return nav.follow_path(list(caminho), tolerance=mapa_bc.TOLERANCIA_DA_ROTA)
