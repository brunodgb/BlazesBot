"""ONDE ESTOU, dito pelo JOGO: cena, área, zona e posição numa chamada do ClientGate.

O nome do lugar da memória (`Memory.location`) FICA PRESO a cada troca de cena
e só se corrige ao cruzar a próxima sub-área. MEDIDO (07/12/2026, 900 s por
conta, 1 leitura por segundo, varredura `comando --sem-foto` da sonda): a
memória errou 449 s na conta01 (320 s seguidos na porta da BC lendo "Secret
Cemetery", que é de dentro) e 476 s na conta02 (74 s na porta da HH lendo
"Happiness Hall Main Hall"; dentro, "Black Wind Camp Dungeon", que é o nome da
porta). O jogo acertou as 1.800 leituras, sem nenhuma falha do gate: a cena e a
área trocam no instante do teleporte, e nas bordas das sub-áreas chegam 1 s
ANTES da memória. Origem da técnica: WBOT v2.100 (`02_movimento.lua`).

As leituras (Lua 5.0 do cliente, só getters já vistos funcionando):
- `uiWorldMap_GetSelfCurSceneInfo()` -> cena, x, y. A CENA é o id da cave lá
  dentro (3 HH, 8 BC, 45 PCP...: o mesmo número de `cave_ids` e do
  `RequestIntoEctype:cave?id=`); fora, o mapa (1 mundo principal, 17 Cloud
  Island, 56 Jade City).
- `uiAreaGetCurrentAreaInfo()` -> o nome da sub-área, o MESMO texto que a
  memória lê quando não está presa ("Secret Cemetery", "Ghost Din Woods").
- `uiWorldMap_GetCurrentZoneInfo().Name` -> a zona grande do mapa-múndi
  ("Stone City", "Vast Mountain"); VAZIA dentro de cave.

"Não sei" (gate ausente, cliente carregando, resposta torta) volta None, e quem
chama cai na memória, como antes. Custo: uma chamada ao gate (~11 ms; até 2,5 s
com o cliente travado): não use em laço quente de combate.

DEPENDÊNCIA CRUZADA: `bot/caminho_do_jogo.zona_atual` (BC, HH, PCP, Hollow,
fada livre e o retorno à cidade) e quem pergunta `nome_do_lugar`. Mexer aqui
mexe em todos.
"""
from __future__ import annotations

from typing import NamedTuple

from .client_gate import get_gate

# Interruptor: False = ninguém pergunta ao jogo; tudo volta a ser a memória.
LUGAR_PELO_JOGO = True

# Uma expressão, uma resposta: cabe no limite de 254 caracteres do `lua_value`.
_EXPRESSAO = (
    "(function() local c,x,y=uiWorldMap_GetSelfCurSceneInfo() "
    "local z=uiWorldMap_GetCurrentZoneInfo() "
    "return tostring(c)..'|'..tostring(uiAreaGetCurrentAreaInfo() or '')..'|'.."
    "tostring(z and z.Name or '')..'|'..tostring(x)..'|'..tostring(y) end)()"
)


class LugarDoJogo(NamedTuple):
    cena: int
    area: str | None   # sub-área ("Secret Cemetery"); None se o jogo não disse
    zona: str | None   # zona do mapa-múndi ("Vast Mountain"); None dentro de cave
    x: int
    y: int


def _interpretar(texto: str | None) -> LugarDoJogo | None:
    partes = (texto or "").split("|")
    if len(partes) != 5:
        return None
    try:
        cena, x, y = int(partes[0]), round(float(partes[3])), round(float(partes[4]))
    except ValueError:
        return None
    return LugarDoJogo(cena, partes[1].strip() or None, partes[2].strip() or None, x, y)


def ler(pid: int | None, ctx) -> LugarDoJogo | None:
    """O lugar pelo jogo, ou None ("não sei": use a memória)."""
    if not LUGAR_PELO_JOGO or not pid:
        return None
    gate, _erro = get_gate(pid)
    if gate is None:
        return None
    texto, _erro = gate.lua_value(_EXPRESSAO, ctx=ctx)
    return _interpretar(texto)


def nome_do_lugar(memoria, pid: int | None, ctx) -> str | None:
    """O nome da sub-área: o do JOGO quando ele responde, senão o da memória."""
    lugar = ler(pid, ctx)
    if lugar is not None and lugar.area:
        return lugar.area
    return memoria.location()


assert _interpretar("8|Bewitcher Cave||423.4|52.6") == LugarDoJogo(8, "Bewitcher Cave", None, 423, 53)
assert _interpretar("1|Ghost Din Woods|Vast Mountain|1395|-629").zona == "Vast Mountain"
assert _interpretar("nil|||nil|nil") is None and _interpretar(None) is None
