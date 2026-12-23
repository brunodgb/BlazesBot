"""Estatísticas diárias: o motivo do aborto é guardado SEM mudar o que BC e HH gravam.

Contrato, não espelho: o histórico em disco é compartilhado entre ecossistemas.
Quem não passa `motivo` (BC, HH) continua com o dia idêntico ao de antes, sem a
chave nova; quem passa (PCP) soma por categoria, e só em run que FALHOU.
"""
from __future__ import annotations

import pytest

from blazesbot.core import stats_diarias


@pytest.fixture(autouse=True)
def _arquivo_de_teste(tmp_path, monkeypatch):
    monkeypatch.setattr(stats_diarias, "ARQUIVO", tmp_path / "stats.json")
    monkeypatch.setattr(stats_diarias, "_dados", None)
    yield
    monkeypatch.setattr(stats_diarias, "_dados", None)


def _hoje(login):
    return stats_diarias.ultimos_dias(login, 1)[0][1]


def test_sem_motivo_o_dia_fica_como_era_antes():
    stats_diarias.registrar_run("bc1", False, 100.0)
    stats_diarias.registrar_run("bc1", True, 90.0)
    dia = _hoje("bc1")
    assert (dia["runs"], dia["success"], dia["fail"]) == (2, 1, 1)
    assert "falhas_por_motivo" not in dia


def test_o_motivo_soma_por_categoria_e_so_em_run_que_falhou():
    stats_diarias.registrar_run("pcp1", False, 50.0, motivo="estagio:coral")
    stats_diarias.registrar_run("pcp1", False, 60.0, motivo="estagio:coral")
    stats_diarias.registrar_run("pcp1", False, 70.0, motivo="morto")
    stats_diarias.registrar_run("pcp1", True, 80.0, motivo="ignorado")
    dia = _hoje("pcp1")
    assert dia["fail"] == 3 and dia["success"] == 1
    assert dia["falhas_por_motivo"] == {"estagio:coral": 2, "morto": 1}


def test_pacotes_de_coragem_somam_no_dia_sem_contar_como_run_e_persistem():
    stats_diarias.registrar_pacotes("pcp1", 3)
    stats_diarias.registrar_pacotes("pcp1", 2)
    stats_diarias.registrar_pacotes("pcp1", 0)   # nada aberto não suja o dia
    stats_diarias.registrar_pacotes("", 4)       # conta sem login não grava
    dia = _hoje("pcp1")
    assert dia["pacotes_de_coragem"] == 5 and dia["runs"] == 0
    stats_diarias._dados = None                  # outra sessão: relê do disco
    assert _hoje("pcp1")["pacotes_de_coragem"] == 5
    assert "pacotes_de_coragem" not in _hoje("bc1")


def test_itens_do_dado_somam_por_tipo_e_aparecem_no_cartao():
    stats_diarias.registrar_dado("pcp1", ["Soul Bell.png", "Soul Bell.png", "Nimbus Quartz.png"])
    stats_diarias.registrar_dado("pcp1", [])     # nada rolado não suja o dia
    stats_diarias.registrar_dado("", ["X.png"])  # sem login não grava
    dia = _hoje("pcp1")
    assert dia["itens_do_dado"] == {"Soul Bell": 2, "Nimbus Quartz": 1} and dia["runs"] == 0
    cartoes = stats_diarias.cartoes_do_dia(dia)
    assert cartoes["dado_hoje"]["valor"] == "Nimbus Quartz x1, Soul Bell x2"
    assert stats_diarias.cartoes_do_dia(_hoje("bc1"))["dado_hoje"]["valor"] == "—"


def test_cartao_de_falhas_por_motivo_lista_os_motivos_do_dia():
    stats_diarias.registrar_run("pcp2", False, 50.0, motivo="estagio:coral")
    stats_diarias.registrar_run("pcp2", False, 50.0, motivo="morto")
    cartao = stats_diarias.cartoes_do_dia(_hoje("pcp2"))["falhas_motivo_hoje"]
    assert cartao["valor"] == "estagio:coral x1, morto x1"
