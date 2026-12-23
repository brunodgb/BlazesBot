"""O MEMBRO ACEITA O CONVITE DA LÍDER A QUALQUER MOMENTO, onde estiver. 05/12/2026.

Regra do usuário (05/12/2026): "a fada tem que aceitar sempre o team,
independente de onde estiver". Antes, o membro do Hollow só aceitava em pontos
fixos (Stone City com a líder, porta do SSC). Num teste a conta01 convidou de
Clear Water Dam, a fada ainda andava em Stone City e o convite expirou sem
resposta.

Como: `BotContext.tick` chama `ctx.ao_esperar` a cada espera. Toda espera do
bot passa por lá (andar, falar com NPC, lutar), então o convite é visto no
meio de qualquer passo. O gancho só age enquanto a função que o ligou continua
sendo a da conta; depois vira nada sozinho, sem precisar ser desligado. O relogin
troca o `ctx`, e quem liga chama de novo na largada.

DEPENDÊNCIA CRUZADA: quem liga é o `hollow/routine._ao_comecar` (membro). O
aceitador é o do `time_hollow`, com `exigir_caixa`: só aceita convite ANUNCIADO
por uma conta deste bot, então o gancho custa uma leitura de dicionário quando
não há convite.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

# Ler o time pela memória a cada fatia de espera seria desperdício; meio segundo
# basta, porque o convite fica aberto por segundos (a líder espera 4 s por convite).
PASSO_DO_ACEITE_CONTINUO = 0.5


def ligar(ctx: Any, funcao: str, no_time: Callable[[], bool],
          aceitar: Callable[[], Any]) -> None:
    """Liga o aceite contínuo enquanto `ctx.account.cave_ligada == funcao`."""
    estado = {"ultimo": 0.0, "dentro": False}

    def gancho() -> None:
        agora = time.monotonic()
        if (estado["dentro"] or agora - estado["ultimo"] < PASSO_DO_ACEITE_CONTINUO
                or ctx.account.cave_ligada != funcao):
            return
        estado["ultimo"], estado["dentro"] = agora, True   # o aceite clica e espera
        try:   # sem `except`: parada e queda que nascem no aceite têm de subir
            if not no_time():
                aceitar()
        finally:
            estado["dentro"] = False

    ctx.ao_esperar = gancho
