"""Caminho que vem da web não sai da pasta de onde deveria (S13-05, 30/09/2026).

Os dois pontos rodam no processo do bot, como ADMINISTRADOR: o
`quedas.imagem_embutida` lia qualquer arquivo do disco e o devolvia à página, e
o `os.startfile` da aferição executaria um `.exe` qualquer.
"""
from __future__ import annotations

import os

from blazesbot.bot import afericao_do_lixo
from blazesbot.core import quedas


def test_imagem_embutida_so_le_dentro_da_pasta_das_quedas(tmp_path, monkeypatch):
    monkeypatch.setattr(quedas, "PASTA", tmp_path / "quedas")
    (tmp_path / "quedas").mkdir()
    fora = tmp_path / "segredo.jpg"
    fora.write_bytes(b"\xff\xd8 nao devia sair daqui")
    quedas._EMBUTIDAS.clear()

    assert quedas.imagem_embutida(str(fora)) is None
    assert quedas.imagem_embutida("../segredo.jpg") is None


def test_a_afericao_so_abre_a_propria_imagem(monkeypatch):
    abertos = []
    monkeypatch.setattr(os, "startfile", abertos.append, raising=False)

    assert afericao_do_lixo.abrir_a_imagem("C:/Windows/System32/calc.exe")["ok"] is False
    assert abertos == []
    assert afericao_do_lixo.abrir_a_imagem(afericao_do_lixo.IMAGEM_DA_AFERICAO)["ok"]
    assert len(abertos) == 1
