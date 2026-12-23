"""O kill do watchdog só mata o que ainda é o client.exe (S04-07, 30/09/2026).

O Windows recicla PID. Morto o cliente, o número pode ser de outro programa, e
o kill roda como administrador. "Não sei" o nome segue para o kill: é o caso
comum do cliente preso, igual à trava de envio.
"""
from __future__ import annotations

import pytest

from blazesbot.bot import watchdog as mod_wd


def _proibido(*_a, **_k):
    raise AssertionError("matou um processo que não é o jogo")


def test_PID_reciclado_para_outro_programa_nao_e_morto(monkeypatch):
    monkeypatch.setattr(mod_wd.psutil, "pid_exists", lambda _p: True)
    monkeypatch.setattr(mod_wd, "_nome_do_processo", lambda _p: "notepad.exe")
    monkeypatch.setattr(mod_wd.psutil, "Process", _proibido)
    monkeypatch.setattr(mod_wd.subprocess, "run", _proibido)
    assert mod_wd.kill_client(4242) is True


@pytest.mark.parametrize("nome", ["client.exe", None])
def test_o_jogo_ou_nome_desconhecido_segue_para_o_kill(monkeypatch, nome):
    mortos = []
    monkeypatch.setattr(mod_wd.psutil, "pid_exists", lambda _p: True)
    monkeypatch.setattr(mod_wd, "_nome_do_processo", lambda _p: nome)
    monkeypatch.setattr(mod_wd.psutil, "Process",
                        lambda p: type("P", (), {"kill": lambda s: mortos.append(p)})())
    monkeypatch.setattr(mod_wd, "_morreu", lambda *_a: True)
    assert mod_wd.kill_client(4242) is True
    assert mortos == [4242]
