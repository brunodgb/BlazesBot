"""O estado do reviver pelo Lua do jogo -- SÓ LÊ e só vai para o log (P8, 07/12/2026).

Passo de medição do "reviver por comando" (K8 do WBOT): antes de trocar o clique
no "Ok" da caixa de morte por `uiUserRevive()`, falta saber o que o jogo diz na
hora em que o bot clica. Nenhuma das três leituras age:

  * `uiUserIsDead()` -- medido (`docs/LUA-DO-CLIENTE.md`);
  * `uiUserCanRevive()` -- medido vivo (`false`); morto ainda não;
  * `uiGetCanReviveTimeLeft()` -- sem argumento, em produção no WBOT.

Quem chama: o "Ok" da morte do APP (`bot/morte.py`), logo antes do clique. Com
as linhas no log, a próxima decisão é medida: a caixa abre junto do `true`?

REVIVER (11/12/2026): medido na conta02 morta (escuta de 10/12/2026): o
clique do usuário no "Ok" da caixa chama `uiUserRevive()` SEM argumento, e o
jogo devolve `true`; na mesma hora `uiUserIsDead()` e `uiUserCanRevive()` eram
`true`. `reviver` faz o mesmo pelo jogo -- só o "Ok" COMUM, quem escolhe é
`caixas_do_reviver.ok_da_caixa_de_reviver(pelo_jogo=)`. O clique é a reserva:
o jogo já reviveu nesta morte (`janela_s`) e me chamam de novo? Não pegou, e
volta o clique. Quem confirma é a vida pela memória, no ciclo da morte.
"""
from __future__ import annotations

import time

from .client_gate import get_gate
from .tab_pelo_jogo import _SemBotContext

ANOTAR_O_REVIVER = True
REVIVER_PELO_JOGO = True

_REVIVER = ("(function() if uiUserIsDead() and uiUserCanRevive() then "
            "uiUserRevive() return 1 end return 0 end)()")
_revivi_em: dict[int, float] = {}

_EXPRESSAO = ("tostring(uiUserIsDead())..'|'..tostring(uiUserCanRevive())..'|'.."
              "tostring(uiGetCanReviveTimeLeft and uiGetCanReviveTimeLeft())")


def anotar(pid: int, log, momento: str) -> None:
    """Uma linha no log: morto | pode reviver | segundos que faltam. Nunca levanta."""
    if not ANOTAR_O_REVIVER or not pid:
        return
    try:
        gate, erro = get_gate(pid)
        valor, erro = gate.lua_value(_EXPRESSAO, ctx=_SemBotContext()) if gate else (None, erro)
        log.info("Reviver pelo jogo (%s): morto|pode_reviver|faltam_s = %s%s", momento,
                 valor, "" if valor is not None else f" (erro: {erro})")
    except Exception as exc:  # diagnóstico nunca derruba o ciclo da morte
        log.info("Reviver pelo jogo (%s): não li (%s)", momento, exc)


def reviver(pid: int, log, janela_s: float) -> bool:
    """`True` = o jogo aceitou o reviver e não há o que clicar. Nunca levanta."""
    if not REVIVER_PELO_JOGO or not pid:
        return False
    agora = time.monotonic()
    if agora - _revivi_em.get(pid, -janela_s) < janela_s:
        log.info("Reviver pelo jogo não me pôs de pé — vai o clique.")
        return False
    try:
        gate, erro = get_gate(pid)
        valor, erro = gate.lua_value(_REVIVER, ctx=_SemBotContext()) if gate else (None, erro)
    except Exception as exc:  # o clique continua de reserva
        valor, erro = None, exc
    if valor != "1":
        log.info("Reviver pelo jogo: não (%s) — vai o clique.", valor if erro is None else erro)
        return False
    _revivi_em[pid] = agora
    log.info("Revivi pelo jogo (uiUserRevive).")
    return True
