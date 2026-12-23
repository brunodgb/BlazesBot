"""A SOUL BELL DO HOLLOW: quantas há na bolsa e as trocas em Stone City. 04/12/2026.

Regras do jogo (usuário, 04/12/2026; `docs/REGRAS-DO-JOGO.md`): a entrega da quest
do Hollow gasta 1 Soul Bell, e ela só se pega em Stone City, no Courage Merchant
(90 Courage Badge, quest 2809). Ao lado, o Courage Herald troca 1 Hero Badge por
200 Courage Badge (quest 2612, medida pela escuta na conta01: `task:TryAccept` e
`task:TryFinish` com npc 1053350). Um Hero por vez: 200 dão para 2 Soul Bells.

Saiu de `hollow/routine.py` (`_tem_soul_bell`), no teto de linhas, com o pacote
`hollow/` no teto de módulos -- como a `fila_da_rota`. Nada aqui importa o Hollow.

DEPENDÊNCIA CRUZADA: quem usa é `hollow/routine` (`_do_hollow_start` e `_do_at_mdv`).
A ROTINA (duck-typed, a `HollowRoutine`) dá: `ctx`, `andador.ir_direto_ao_fim`,
`andador.ajustar_ate`, `conversa.teleportar_para`, `_trocar_o_heroi`,
`_trocar_a_coragem`, `_teleportar_para_mdv` e `_perto_do_mystic_believer`.
"""
from __future__ import annotations

from typing import Any

from ..core.bolsa_pela_memoria import quantos_na_bolsa

SOUL_BELL, COURAGE_BADGE, HERO_BADGE = "Soul Bell", "Courage Badge", "Hero Badge"
# A troca do Courage Merchant (medido na conta01: 407 -> 317 numa troca, 28/11/2026).
CORAGEM_POR_SOUL_BELL = 90
# Onde o usuário trocou o Hero Badge, a 2 u do Courage Herald (229, -510); o fim da
# rota `courageMerchant` fica a 7 u dele, distância de conversa NÃO medida.
PONTO_DO_COURAGE_HERALD = (231, -510)


def quantas(ctx: Any) -> int | None:
    """Soul Bells na bolsa; `None` = não sei (sem leitura: ninguém decide por ele)."""
    return quantos_na_bolsa(ctx, SOUL_BELL)


def garantir(rotina: Any, minimo: int = 1) -> bool:
    """Em Stone City: troca Hero Badge (só se faltar coragem) e coragem até ter `minimo` Soul Bells.

    `minimo` vem de `quests_do_dia.soul_bells_que_faltam`: a quest só fica completa com o chefe morto E uma
    Soul Bell na bolsa (`quests_do_dia.refazer_o_ssc`, usuário, 10/12/2026).
    `True` = há Soul Bell no fim, ou a bolsa não respondeu (segue como antes).
    `False` = sem Soul Bell, sem coragem para a troca e sem Hero Badge.
    """
    ctx = rotina.ctx
    sinos, coragem, herois = (quantos_na_bolsa(ctx, n) for n in (SOUL_BELL, COURAGE_BADGE, HERO_BADGE))
    ctx.log.info("Soul Bell na bolsa: %s; Courage Badge: %s; Hero Badge: %s.", sinos, coragem, herois)
    while not sinos or sinos < minimo:
        if coragem is not None and coragem < CORAGEM_POR_SOUL_BELL:
            if not herois:
                ctx.log.warning("Sem Soul Bell: %s Courage Badge (a troca pede %s) e nenhum Hero Badge.",
                                coragem, CORAGEM_POR_SOUL_BELL)
                return bool(sinos)
            rotina.andador.ir_direto_ao_fim("courageMerchant")
            rotina.andador.ajustar_ate(PONTO_DO_COURAGE_HERALD)
            rotina._trocar_o_heroi()
            ctx.log.info("Courage Badge depois de trocar 1 Hero Badge: %s -> %s.",
                         coragem, quantos_na_bolsa(ctx, COURAGE_BADGE))
        rotina._trocar_a_coragem()
        antes, sinos = sinos, quantas(ctx)
        ctx.log.info("Soul Bell depois da troca: %s.", sinos)
        if sinos is None or (antes is not None and sinos <= antes):
            break   # sem leitura ou troca sem efeito: não insiste
        coragem, herois = (quantos_na_bolsa(ctx, n) for n in (COURAGE_BADGE, HERO_BADGE))
    return sinos is None or sinos > 0


def buscar_em_stone(rotina: Any, teto_do_teleporte: float) -> bool:
    """Em MDV para entregar a quest e sem Soul Bell: ela só se pega em Stone City.

    Ida pela Transport Fay de MDV e volta pelo Panda, de graça -- sem Guild Token
    (usuário, 04/12/2026). `False` = não deu para ter a Soul Bell (`garantir`).
    """
    rotina.ctx.log.warning("Hollow: sem Soul Bell para entregar a quest; vou a Stone City buscar.")
    rotina.andador.ir_direto_ao_fim("teleFayMdv")
    rotina.conversa.teleportar_para("teleToStone", "teleFayMdv", teto_do_teleporte)
    if not garantir(rotina):
        return False
    rotina.andador.ir_direto_ao_fim("pandaMdv")
    rotina._teleportar_para_mdv()
    rotina._perto_do_mystic_believer()
    return True
