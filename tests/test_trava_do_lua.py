"""Contrato de SEGURANÇA: o ClientGate recusa o Lua que derruba a conexão.

Em 22/11/2026 `uiTaskAcceptTask(2791)` chamada direto desconectou a conta01.
A recusa tem de acontecer ANTES de qualquer acesso ao jogo (sem sessão do gate).
"""
from types import SimpleNamespace

from blazesbot.core import client_gate_commands as cmd


def _gate_que_nao_pode_ser_tocado():
    def proibido(*_a, **_k):
        raise AssertionError("o gate foi tocado")
    return SimpleNamespace(lua_load_buffer=1, lua_pcall=1, ui_script=1, local_user=1,
                           _sessao=proibido)


def test_run_lua_recusa_funcao_que_derruba_a_conexao():
    for funcao in cmd.LUA_QUE_DERRUBA_A_CONEXAO:
        ok, motivo = cmd.run_lua(_gate_que_nao_pode_ser_tocado(), f"{funcao}(2791)", ctx=None)
        assert not ok and funcao in motivo


def test_lua_value_tambem_recusa():
    valor, motivo = cmd.lua_value(_gate_que_nao_pode_ser_tocado(),
                                  "uiTaskAcceptTask(2791)", ctx=None)
    assert valor is None and "uiTaskAcceptTask" in motivo
