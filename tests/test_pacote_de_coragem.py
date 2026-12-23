"""O uso do pacote de Courage: o que o BC e o PCP esperam do gesto comum.

Contrato, não espelho: quantos pacotes SUMIRAM da bolsa (e só eles) vão para o
contador do dia, e a conta sem tecla de inventário não toca no jogo. O resto
(limiar, tempos) é medição ao vivo, não teste.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest

from blazesbot.bot import pacote_de_coragem as pacote


class _Ctx:
    def __init__(self, tecla="i"):
        self.account_login = "conta1"
        self.account = SimpleNamespace(login="conta1", uid="")
        self.hwnd = 1
        self.log = logging.getLogger("teste")
        self.settings = SimpleNamespace(keys=SimpleNamespace(inventory=tecla))
        self.templates = SimpleNamespace(load_color=lambda nome: object())
        self.memory = SimpleNamespace(
            position=lambda: (1, 1), location=lambda: "x")
        self.teclas: list[str] = []
        self.cliques: list = []

    def press(self, tecla):
        self.teclas.append(tecla)

    def right_click(self, ponto):
        self.cliques.append(ponto)

    def park_cursor(self):
        pass

    def tick(self, _segundos):
        pass

    def raise_if_stopped(self):
        pass


@pytest.fixture
def bolsa(monkeypatch):
    """Devolve uma função que define o que cada captura da bolsa enxerga."""
    gravados: list = []
    # Estes testes são da RESERVA pela imagem; o caminho pelo jogo precisa do cliente.
    monkeypatch.setattr(pacote, "USAR_PELO_JOGO", False)
    monkeypatch.setattr(pacote, "_bolsa_aberta", lambda ctx: True)
    monkeypatch.setattr(pacote.stats_diarias, "registrar_pacotes",
                        lambda login, n: gravados.append((login, n)))
    monkeypatch.setattr(pacote.vision, "capture_window", lambda hwnd: object())
    monkeypatch.setattr(pacote.vision, "frame_is_blank", lambda quadro: False)

    def definir(*capturas):
        fila = iter(capturas)
        monkeypatch.setattr(pacote.vision, "find_all_templates",
                            lambda *a, **k: list(next(fila, [])))
        return gravados
    return definir


def test_conta_so_os_pacotes_que_sumiram_da_bolsa(bolsa):
    gravados = bolsa([(10, 10), (50, 10)], [])
    ctx = _Ctx()
    assert pacote.usar_os_pacotes_de_coragem(ctx) == 2
    assert ctx.cliques == [(10, 10), (50, 10)]
    assert gravados == [("conta1", 2)]


def test_pacote_que_nao_sumiu_nao_conta(bolsa):
    # O clique não teve efeito (falso positivo): a contagem nunca cai.
    gravados = bolsa([(10, 10)], [(10, 10)], [(10, 10)])
    assert pacote.usar_os_pacotes_de_coragem(_Ctx()) == 0
    assert gravados == []


def test_sem_tecla_de_inventario_nao_toca_no_jogo(bolsa):
    gravados = bolsa([(10, 10)])
    ctx = _Ctx(tecla="")
    assert pacote.usar_os_pacotes_de_coragem(ctx) == 0
    assert ctx.teclas == [] and ctx.cliques == [] and gravados == []
