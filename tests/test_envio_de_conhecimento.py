"""SEGURANÇA: o pacote que sai para a caixa online não leva login nem conta.

Contrato (28/11/2026): o `mundo.jsonl` grava `"conta": <login>` em cada volta e
ligação; o envio é por lista BRANCA de campos (`envio_de_conhecimento.CAMPOS`).
E a volta: o que a junção grava de um pacote de fora também não leva `conta`.
"""
from __future__ import annotations

import json

from blazesbot.core import envio_de_conhecimento as envio
from blazesbot.tools import juntar_conhecimento as juntar

LOGIN = "loginsecreto123"


def _preparar(tmp_path, monkeypatch):
    dados = tmp_path / "data"
    (dados / "mobs").mkdir(parents=True)
    (dados / "mobs" / "Mapa.json").write_text(json.dumps({
        "mapa": "Mapa", "mobs": {"x": {"nome": "Rato", "cx": 1.0, "cy": 2.0, "r": 3.0, "n": 4}},
        "andado": {"10,20": [5, 1]}}), encoding="utf-8")
    linhas = [
        {"tipo": "volta", "conta": LOGIN, "inicio": [1, 2], "alvo": [3, 4], "chegou": True,
         "quando": 1, "senha": LOGIN},
        {"tipo": "ligacao", "conta": LOGIN, "de": "A", "para": "B", "saida": [1, 1],
         "entrada": [2, 2], "salto": 1.0, "andando": True, "quando": 2},
        {"tipo": "outro", "conta": LOGIN},
    ]
    (dados / "mundo.jsonl").write_text("".join(json.dumps(l) + "\n" for l in linhas),
                                       encoding="utf-8")
    monkeypatch.setattr(envio, "PASTA_DOS_MOBS", dados / "mobs")
    monkeypatch.setattr(envio, "PASTA_DAS_GRADES", dados / "grades")
    monkeypatch.setattr(envio, "MUNDO", dados / "mundo.jsonl")
    monkeypatch.setattr(juntar, "CONTRIBUICOES", tmp_path / "contribuicoes")


def test_o_pacote_nao_leva_login(tmp_path, monkeypatch):
    _preparar(tmp_path, monkeypatch)
    pacote, ate = envio.montar({"pc": "a" * 32, "grades": {}})
    texto = json.dumps(pacote)
    assert LOGIN not in texto
    assert "conta" not in texto
    assert [l["tipo"] for l in pacote["mundo"]] == ["volta", "ligacao"]
    assert ate == (tmp_path / "data" / "mundo.jsonl").stat().st_size


def test_a_juncao_nao_grava_login_de_pacote_de_fora(tmp_path, monkeypatch):
    _preparar(tmp_path, monkeypatch)
    pacote = {"pc": "b" * 32, "mobs": {"../fora.json": {"mobs": {}}},
              "mundo": [{"tipo": "volta", "conta": LOGIN, "quando": 1792369902}], "grades": {}}
    nome = juntar._guardar_pacote(pacote)
    pasta = tmp_path / "contribuicoes" / nome
    assert not (tmp_path / "contribuicoes" / "fora.json").exists()
    gravado = (pasta / "mundo.jsonl").read_text(encoding="utf-8")
    assert "1792369902" in gravado and LOGIN not in gravado


def test_pacote_torto_nao_levanta_fora_de_valueerror(tmp_path, monkeypatch):
    _preparar(tmp_path, monkeypatch)
    torto = {"pc": "c" * 32, "mobs": {"A.json": {"mobs": {}, "andado": []}},
             "mundo": [{"tipo": [1]}, {"tipo": "volta", "inicio": {"x": 1}}], "grades": []}
    juntar._guardar_pacote(torto)
    try:
        juntar._guardar_pacote([1])
    except ValueError:
        pass
