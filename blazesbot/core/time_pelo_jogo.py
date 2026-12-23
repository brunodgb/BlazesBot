"""O PAINEL DO TIME, dito pelo próprio jogo: vida, mana e quem é o líder de cada um.

`uiTeamGetMemberInfo(i)` (Lua da interface, pelo ClientGate) devolve, para o
membro `i` (1 a 4; o 0 é o próprio personagem): guid, id, é_líder, efeitos, CONECTADO,
ícone, NICK, nível, ?, HP, HP_MÁXIMO, MP, MP_MÁXIMO. Assinatura achada pela
escuta da interface em 30/11/2026 (`docs/LUA-DO-CLIENTE.md`, "Escuta"). Membro
morto continua na lista, com HP 0 (`docs/REGRAS-DO-JOGO.md`, "Morte e reviver").
Quem caiu também continua no jogo, com a última vida parada e CONECTADO falso
(medido em 22/12/2026, 2 contas): aqui ele fica de fora, porque não há o que curar.

A ORDEM É A DOS RETRATOS: o membro `i` é o retrato `i` do painel (o próprio
personagem não tem retrato na lista). `Membro.slot` é esse índice, base 0, o
mesmo que `coords.team_member_{slot+1}`.

Medido em 01/12/2026 na Tsuki69 (Fada do APP): 80 de 80 leituras do painel
dentro da faixa que a memória da própria vítima mostrou no mesmo segundo.

Quem usa: a Fada do APP (`bot/fada_pelo_jogo.py`) e a Fada livre
(`bot/fada_livre/`). Mora no `core/` porque só importa `core/` e a pergunta é
sobre o JOGO.
"""
from __future__ import annotations

from typing import NamedTuple

from .client_gate import USE_FAUSTO_LOGIC, get_gate


class Membro(NamedTuple):
    """Um companheiro no painel. `hp == 0` = morto (continua na lista)."""

    slot: int
    nick: str
    hp: int
    hp_max: int
    mp: int
    mp_max: int
    lider: bool

    @property
    def vida_pct(self) -> float:
        return 0.0 if self.hp_max <= 0 else min(100.0, self.hp * 100.0 / self.hp_max)

    @property
    def mana_pct(self) -> float:
        return 0.0 if self.mp_max <= 0 else min(100.0, self.mp * 100.0 / self.mp_max)

    @property
    def morto(self) -> bool:
        return self.hp <= 0 < self.hp_max


# "i|nick|hp|hp_max|mp|mp_max|líder;" por membro, numa chamada (cabe nos 254
# caracteres do `lua_value`: 4 membros com nick de 16 dão ~190). O `i` do Lua é o
# retrato: se o jogo pular um índice, o slot não desloca.
_MEMBROS = ("(function() local s = '' for i = 1, 5 do "
            "local _, _, c, _, on, _, n, _, _, hp, hm, mp, mm = uiTeamGetMemberInfo(i) "
            "if n and on then s = s .. i .. '|' .. n .. '|' .. hp .. '|' .. hm .. '|' .. mp .. '|' .. mm .. '|' "
            ".. (c and 1 or 0) .. ';' end end return s end)()")


def membros_do_time(pid: int, ctx) -> list[Membro] | None:
    """Os OUTROS membros CONECTADOS do painel, na ordem dos retratos; None = sem leitura.

    Fora de time: `[]`. `ctx` só precisa de `raise_if_stopped` e `tick`.
    """
    if not USE_FAUSTO_LOGIC:
        return None
    gate, _erro = get_gate(pid)
    if gate is None:
        return None
    valor, erro = gate.lua_value(_MEMBROS, ctx=ctx)
    if erro:
        return None
    membros = []
    for item in filter(None, (valor or "").split(";")):
        campos = item.split("|")
        if len(campos) != 7:
            return None
        try:
            indice, hp, hp_max, mp, mp_max = (int(float(x)) for x in
                                              (campos[0], *campos[2:6]))
        except ValueError:
            return None
        membros.append(Membro(indice - 1, campos[1].strip(), hp, hp_max, mp, mp_max,
                              campos[6] == "1"))
    return membros


def vidas_do_time(pid: int, ctx) -> dict[str, tuple[int, int]] | None:
    """{nick em minúsculas: (hp, hp_máximo)} dos OUTROS membros; None = sem leitura."""
    membros = membros_do_time(pid, ctx)
    if membros is None:
        return None
    return {m.nick.lower(): (m.hp, m.hp_max) for m in membros}
