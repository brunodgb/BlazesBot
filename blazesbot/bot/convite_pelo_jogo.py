"""O convite de time PELO JOGO: `uiTeamInviteByName` pelo ClientGate, sem clique.

Medido em 26/11/2026 (sonda `comando`, conta14/2, `docs/LUA-DO-CLIENTE.md`):
`uiTeamInviteByName('Igni003')` devolveu `true` e o convite chegou. O aceite já
vai pelo jogo (`ClientGate.team_accept`, `aceitador_de_convite`).

DEPENDÊNCIA CRUZADA: `TeamService._enviar_convite` (`bot/team.py`) chama isto
antes do menu de contexto da Block list, que fica de reserva. Quem convida por
ali: o time do APP, o Hollow/LW e o reset da BC/HH. Mexer aqui mexe em todos.
"""
from __future__ import annotations

import re

from ..core.client_gate import get_gate

# Interruptor: False volta ao convite só pelo clique na Block list.
CONVITE_PELO_JOGO = True

# O nick vai dentro de uma string Lua: só o que não escapa dela. Nick com outro
# caractere fica com o clique.
_NICK_SEGURO = re.compile(r"[A-Za-z0-9_]{1,32}")

# As chamadas são as da própria tela de amigos (`ui/frm_friends_ex.lua`).
_LUA_DESBLOQUEAR = (
    "BB_BLOQ=0 for _,id in ipairs(uiConnectionGetConnectionList(EV_CONNECTION_BLOCK) or {}) do "
    "local n=uiConnectionGetConnectionInfoByEvId(id) if n and string.lower(n)=='{nick}' then "
    "uiConnectionRemoveConnection(n,EV_CONNECTION_BLOCK) BB_BLOQ=1 end end")


def desbloquear(ctx, nick: str) -> bool:
    """Tira `nick`, e só ele, da Block list DESTA conta. `True` = estava lá.

    O jogo recusa o convite de quem está na lista ("You are listed in his/her
    Block List"), e o convite antigo pelo menu deixava nela o último convidado:
    o líder nunca mais voltava ao time quando a coroa caía nessa conta
    (22/12/2026, `docs/decisoes/time-do-app.md`). Quem chama:
    `aceitador_de_convite`, com o nick de uma conta DESTE bot que acabou de
    convidar; os bloqueios do usuário não são tocados.
    """
    if not _NICK_SEGURO.fullmatch(nick or ""):
        return False
    gate, _erro = get_gate(ctx.pid)
    if gate is None or not gate.run_lua(
            _LUA_DESBLOQUEAR.replace("{nick}", nick.lower()), ctx=ctx)[0]:
        return False
    estava = (gate.lua_value("tostring(BB_BLOQ)", ctx=ctx)[0] or "").strip() == "1"
    if estava:
        ctx.log.info("'%s' estava na minha Block list e o jogo recusava o convite; "
                     "tirei. O próximo convite entra.", nick)
    return estava


def convidar(ctx, nick: str) -> bool:
    """Manda o convite pelo jogo. False = não saiu (sem gate, nick estranho, `false`)."""
    if not CONVITE_PELO_JOGO or not _NICK_SEGURO.fullmatch(nick or ""):
        return False
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return False
    valor, erro = gate.lua_value(f"tostring(uiTeamInviteByName('{nick}'))", ctx=ctx)
    saiu = (valor or "").strip() == "true"
    ctx.log.info("Convite de time pelo jogo para '%s': %s", nick,
                 "enviado" if saiu else f"não saiu ({erro or valor}); vou pelo clique")
    return saiu
