"""MOB ENCOSTADO NO PERSONAGEM, depois do boss morto da BC.

Regra do usuário (13/11/2026): "ao matar o boss, veja se tem Gun Witch
encostado; se tiver, saia da cave; se não tiver nenhum mob encostado, ele vai
sair de batalha e dá para usar o retorno para Stone". Em batalha o Return Charm
não funciona (`docs/REGRAS-DO-JOGO.md`).

Quem usa: `combat._sair_se_o_loot_acabou` (boss morto sem `package_courage`:
mob encostado encerra a luta) e `routine._fora_de_batalha_para_o_retorno`
(venda de dentro: mob encostado manda sair pela porta).
"""

from __future__ import annotations

from ...core import vizinhanca

# O Gun Witch com aggro fica a 0-2 u (SONDA dos logs do Bob, 12-13/11/2026); os
# parados ficam a ~22 u do ponto do boss e NÃO contam ("tem que ser bem
# próximo ao personagem"). 6 = pedido do usuário, "para garantir".
RAIO = 6
# Cadência da varredura no laço da luta: ela custa até ~140 ms.
PASSO_DA_VARREDURA = 1.0


def ha(ctx, contexto: str) -> bool:
    """Há mob vivo a até `RAIO`? Diz no log quem, quando há."""
    quantos, perto = vizinhanca.contar(ctx.memory, raio=RAIO)
    if quantos:
        ctx.log.info("%s: %s mob(s) encostado(s), o mais perto a %.0f u. | %s",
                     contexto, quantos, perto, vizinhanca.resumo(ctx.memory, raio=RAIO))
    return quantos > 0


class Vigia:
    """`ha` no laço da luta do boss morto, no máximo 1x por `PASSO_DA_VARREDURA`."""

    def __init__(self) -> None:
        self.proxima = 0.0

    def ha(self, ctx, agora: float) -> bool:
        if agora < self.proxima:
            return False
        self.proxima = agora + PASSO_DA_VARREDURA
        return ha(ctx, "Boss morto e sem package_courage")
