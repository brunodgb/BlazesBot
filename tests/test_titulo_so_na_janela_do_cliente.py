"""O título só é posto na janela cujo dono é ESTE cliente (S01-06, 30/09/2026).

O Windows recicla hwnd: renomear a janela de outro programa -- ou de outro
client.exe -- é o mesmo defeito do texto digitado na janela errada.
"""
from __future__ import annotations

import logging

from blazesbot.bot import supervisor as mod


def _sup():
    sup = mod.AccountSupervisor.__new__(mod.AccountSupervisor)
    sup.hwnd, sup.pid = 0x1234, 4242
    sup.log = logging.getLogger("teste.titulo")
    return sup


def test_janela_de_OUTRO_dono_nao_e_renomeada(monkeypatch):
    renomeadas = []
    monkeypatch.setattr(mod.win32process, "GetWindowThreadProcessId",
                        lambda _h: (1, 999))
    monkeypatch.setattr(mod.win32gui, "SetWindowText",
                        lambda _h, t: renomeadas.append(t))
    _sup()._batizar_janela("WizzOfBlazes")
    assert renomeadas == []


def test_a_janela_do_proprio_cliente_e_renomeada(monkeypatch):
    renomeadas = []
    monkeypatch.setattr(mod.win32process, "GetWindowThreadProcessId",
                        lambda _h: (1, 4242))
    monkeypatch.setattr(mod.win32gui, "GetWindowText", lambda _h: "Talisman")
    monkeypatch.setattr(mod.win32gui, "SetWindowText",
                        lambda _h, t: renomeadas.append(t))
    _sup()._batizar_janela("WizzOfBlazes")
    assert renomeadas == ["WizzOfBlazes"]
