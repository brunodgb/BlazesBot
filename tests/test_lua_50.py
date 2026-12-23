"""CONTRATO: o Lua que o bot injeta pelo ClientGate roda no Lua 5.0 do cliente.

Sem `#`, `%`, `goto` e `string.match/gmatch` fora de texto: no cliente isso vira
erro de compilação, e o `lua_value` devolve `nil` calado. Regra e extração em
`blazesbot/tools/lint_lua.py` (P9 do plano do WBOT, 07/12/2026).
"""
from blazesbot.tools import lint_lua


def test_o_lua_injetado_e_lua_50():
    assert lint_lua.varrer() == []


def test_o_lint_reprova_o_que_o_cliente_nao_compila():
    plantado = 'gate.lua_value("local t = {} return #t", ctx=ctx)'
    (_linha, lua), = lint_lua.literais(plantado)
    assert lint_lua.problemas(lua)
