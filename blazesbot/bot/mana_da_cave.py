"""MANA NA CAVE: a conta marcada só sai com a mana que a luta vai gastar.

=========================================================================
O PEDIDO (usuário, 16/11/2026)
=========================================================================

"Personagens como a xAther (...) que são mais fracos e têm um pet meio ruim
têm um problema, a falta de mana (...) só começa a cave com 100% de mana, é só
deixar sentado que logo fica cheio, e para ir para outro boss tem que ter pelo
menos 40% da mana". E depois: "pode ser uma flag do usuário (...) nos
personagens que ele marcar, vão se preocupar com a mana também além da vida".

=========================================================================
O QUE FOI MEDIDO (amostra de 15 min, memória a cada 1 s, 16/11/2026)
=========================================================================

  * conta02 (8.359 de mana): mínima 2%; lutas de 54% -> 3% e 47% -> 2%
    (zerou), gasto por luta de 18 a 51 pontos (mediana ~36).
  * conta01 (37.570 de mana): mínima 15%, 100% -> 23% no boss da BC.
  * regeneração fora de batalha: ~1,9% por segundo nas duas (0 -> 100% em ~52
    s; 0 -> 40% em ~21 s).

Daí o mínimo entre bosses ser AJUSTE por conta (padrão 40, o número do
usuário): para a conta02, 40% não aguenta a luta pesada.

=========================================================================
COMO FUNCIONA
=========================================================================

  * LARGADA (BC e HH, no PREPARAR_DENTRO): senta até `MANA_NA_LARGADA_PCT`
    como a ÚLTIMA coisa a pé -- depois de pet, comida, vida e buffs, logo antes
    de montar (pedido do usuário, 21/11/2026: o preparo gasta mana). É o lugar
    seguro da entrada, o mesmo da cura de vida.
  * ENTRE BOSSES (HH, depois da cura de vida e antes de montar): abaixo de
    `potions.mana_entre_bosses_pct`, senta até ele.
  * SÓ SENTA: o bot nunca levanta (a próxima ação levanta sozinha) e nunca
    aperta a tecla já sentado (ela alterna). Em batalha não senta e para de
    esperar: a luta é da rotina. Montado não senta (a montaria põe em pé).
  * PCP e Hollow ficam de fora: são em grupo, e parar para sentar atrasaria o
    time inteiro. Entram só com medição.

Não mexe em vida, poção nem teto da cura de vida. `False` no interruptor = como
antes.
"""
from __future__ import annotations

import time

from ..core import espera

# Interruptor: False = nenhuma conta para por mana (o comportamento de antes).
PORTAO_DE_MANA = True

CAVES_COM_O_PORTAO = frozenset({"BC", "HH"})
MANA_NA_LARGADA_PCT = 100.0
# Teto da espera sentado: 0 -> 100% a ~1,9%/s medido leva ~52 s.
TETO_SENTADO = 75.0
PASSO_SENTADO = 0.5
# Sem a memória acusar "sentado" depois de apertar, só aperta de novo passado
# isto -- a tecla alterna, e apertar com o estado ainda chegando levantaria.
REAPERTAR_DEPOIS_DE = 2.0

CHEGOU, COMBATE, TETO, NAO_SEI = "chegou", "combate", "teto", "nao_sei"


def cuida(ctx) -> bool:
    """A conta foi marcada pelo usuário para cuidar da mana?"""
    return PORTAO_DE_MANA and bool(getattr(ctx.settings.potions, "cuidar_da_mana", False))


def mana_pct(ctx) -> float | None:
    mp, maximo = ctx.memory.mp(), ctx.memory.max_mp()
    if mp is None or not maximo:
        return None
    return 100.0 * mp / maximo


def sentar_ate(ctx, alvo: float, motivo: str) -> str:
    """Senta até a mana chegar a `alvo` (%). Sai cedo em batalha; teto `TETO_SENTADO`."""
    antes = mana_pct(ctx)
    if antes is None or not ctx.memory.alive():
        return NAO_SEI
    if antes >= alvo:
        return CHEGOU
    if ctx.memory.in_battle() is True:
        ctx.log.info("Mana %.0f%% (%s): em batalha, não sento; a luta vem antes.", antes, motivo)
        return COMBATE
    if ctx.memory.is_mounted():
        ctx.log.info("Mana %.0f%% (%s): montado, não sento.", antes, motivo)
        return NAO_SEI
    tecla = ctx.settings.keys.sit
    if not tecla:
        return NAO_SEI
    ctx.log.info("Mana %.0f%% (%s): sentando até %.0f%%.", antes, motivo, alvo)
    apertou_em = [0.0]

    def manter_sentado() -> None:
        agora = time.monotonic()
        if (ctx.memory.is_sitting() is False and ctx.memory.in_battle() is not True
                and agora - apertou_em[0] >= REAPERTAR_DEPOIS_DE):
            ctx.press(tecla)
            apertou_em[0] = agora

    def pronto() -> bool:
        pct = mana_pct(ctx)
        return (pct is not None and pct >= alvo) or ctx.memory.in_battle() is True

    comeco = time.monotonic()
    espera.ate(pronto, ctx=ctx, teto=TETO_SENTADO, passo=PASSO_SENTADO,
               agir=manter_sentado, o_que="mana_da_cave.sentado")
    depois = mana_pct(ctx)
    desfecho = (COMBATE if ctx.memory.in_battle() is True
                else CHEGOU if depois is not None and depois >= alvo else TETO)
    ctx.log.info("Mana %s -> %s%% em %.1fs (%s): %s.", f"{antes:.0f}%",
                 "?" if depois is None else f"{depois:.0f}", time.monotonic() - comeco,
                 motivo, desfecho)
    return desfecho


def na_largada(ctx, cave: str) -> str | None:
    """Entrou na cave: a conta marcada senta até `MANA_NA_LARGADA_PCT`."""
    if not cuida(ctx) or cave not in CAVES_COM_O_PORTAO:
        return None
    return sentar_ate(ctx, MANA_NA_LARGADA_PCT, f"largada da {cave}")


def antes_do_proximo_boss(ctx, rotulo: str, ganho_no_trajeto: float = 0.0) -> str | None:
    """Depois de um boss: senta até a mana CHEGAR ao próximo com o mínimo da conta.

    O mínimo vale na chegada (usuário, 21/11/2026): a mana sobe igual montada e
    sentada, então o que o trajeto garante até o combate (`ganho_no_trajeto`,
    medido por quem chama) não precisa ser sentado.
    """
    if not cuida(ctx):
        return None
    minimo = min(max(float(ctx.settings.potions.mana_entre_bosses_pct or 0), 1.0), 99.0)
    alvo = max(minimo - ganho_no_trajeto, 1.0)
    return sentar_ate(ctx, alvo, f"depois do {rotulo}")
