"""CONTRATO: o dado do PCP rola o que a conta marcou, abandona o resto e NUNCA clica sem prova.

O que não pode quebrar: (1) a conta sem item marcado (a Fada, a conta nova) não
abandona tudo por engano; (2) item sem imagem é abandonado e o recorte fica para
cadastro; (3) janelas todas desconhecidas denunciam a geometria e não são clicadas;
(4) a janela que não fecha não é clicada em laço. As fotos são sintéticas -- como o
dado se parece no jogo é o item "Validar ao vivo" do TAREFAS.md.
"""
from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from blazesbot.bot.pcp import loot, mapa_pcp
from blazesbot.bot.pcp.loot import Decisao, Janela
from blazesbot.core.vision import TemplateLibrary

ROLAR = mapa_pcp.BOTAO_ROLAR
ABANDONAR = mapa_pcp.BOTAO_ABANDONAR


def _ruido(semente: int, forma: tuple) -> np.ndarray:
    return np.random.default_rng(semente).integers(0, 256, forma, dtype=np.uint8)


class _Mundo:
    """Uma tela com janelas de dado; clicar num botão fecha a janela (se `fecha`)."""

    def __init__(self, tmp: Path, janelas: dict, no_dado: list[str], fecha=True):
        self.titulo = _ruido(1, (11, 27, 3))
        self.icones = {n: _ruido(10 + i, (24, 24, 3)) for i, n in enumerate(
            ["Soul Bell.png", "Cuff 80.png", "Titanium Stone.png"])}
        (tmp / "janela").mkdir()
        (tmp / "loot_pcp").mkdir()
        cv2.imwrite(str(tmp / "janela" / mapa_pcp.TEMPLATE_DA_JANELA_DE_DADO), self.titulo)
        for nome, icone in self.icones.items():
            cv2.imwrite(str(tmp / "loot_pcp" / nome), icone)
        # `janelas`: canto -> nome do item (ou None = ícone que não está na pasta)
        self.janelas = dict(janelas)
        self.desconhecido = _ruido(99, (24, 24, 3))
        self.fecha = fecha
        self.cliques: list[tuple[int, int]] = []
        self.fundo = _ruido(5, (768, 1024, 3)) // 4 + 40
        self.ctx = SimpleNamespace(
            hwnd=1, account=SimpleNamespace(login="teste", uid="teste"),
            templates=TemplateLibrary(tmp), log=logging.getLogger("teste.dado"),
            raise_if_stopped=lambda: None, tick=lambda _s: None, click=self._clicar,
            settings=SimpleNamespace(pcp=SimpleNamespace(lista_dado=no_dado)))

    def quadro(self):
        q = self.fundo.copy()
        for (x, y), nome in self.janelas.items():
            q[y:y + 11, x:x + 27] = self.titulo
            icone = self.icones[nome] if nome else self.desconhecido
            q[y - 22:y + 2, x - 20:x + 4] = icone
        return q

    def _clicar(self, ponto):
        self.cliques.append(ponto)
        if not self.fecha:
            return
        for (x, y) in list(self.janelas):
            if ponto in {(x + dx, y + dy) for dx, dy in (ROLAR, ABANDONAR)}:
                del self.janelas[(x, y)]


@pytest.fixture
def mundo(tmp_path, monkeypatch):
    def montar(janelas, no_dado, fecha=True):
        m = _Mundo(tmp_path, janelas, no_dado, fecha)
        monkeypatch.setattr(mapa_pcp, "PASTA_DO_LOOT", tmp_path / "loot_pcp")
        monkeypatch.setattr(loot.vision, "capture_window", lambda _h: m.quadro())
        monkeypatch.setattr(mapa_pcp, "TETO_DA_JANELA_FECHAR", 0.0)
        return m
    return montar


def _agora(m) -> loot.Resultado:
    return loot.DadoDoPCP(m.ctx).distribuir(lambda *a: None)


def test_rola_o_marcado_e_abandona_o_resto(mundo):
    m = mundo({(300, 200): "Soul Bell.png", (520, 340): "Cuff 80.png"},
              no_dado=["Soul Bell.png"])
    r = _agora(m)
    assert r.rolados == ["Soul Bell.png"] and r.abandonados == ["Cuff 80.png"]
    assert m.cliques == [(300 + ROLAR[0], 200 + ROLAR[1]),
                         (520 + ABANDONAR[0], 340 + ABANDONAR[1])]
    assert m.janelas == {}


def test_item_sem_imagem_e_abandonado_e_o_recorte_fica_para_cadastro(mundo, tmp_path):
    m = mundo({(300, 200): None, (520, 340): "Soul Bell.png"}, no_dado=["Soul Bell.png"])
    r = _agora(m)
    assert r.desconhecidos == 1 and r.rolados == ["Soul Bell.png"]
    assert (300 + ABANDONAR[0], 200 + ABANDONAR[1]) in m.cliques
    guardados = list((tmp_path / "loot_pcp" / mapa_pcp.SUBPASTA_DOS_DESCONHECIDOS).glob("*.png"))
    assert len(guardados) == 1


def test_conta_sem_item_marcado_nao_age_na_janela(mundo):
    """A Fada: lista vazia. Abandonar tudo era o bug do Raaski."""
    m = mundo({(300, 200): "Soul Bell.png", (520, 340): None}, no_dado=[])
    assert _agora(m).total == 0 and m.cliques == []


def test_marcado_sem_imagem_na_pasta_tambem_nao_vira_abandona_tudo(mundo):
    m = mundo({(300, 200): "Soul Bell.png"}, no_dado=["Fantasma.png"])
    assert _agora(m).total == 0 and m.cliques == []


def test_todas_desconhecidas_denunciam_a_geometria_e_nao_clicam(mundo):
    m = mundo({(300, 200): None, (520, 200): None, (300, 340): None}, no_dado=["Soul Bell.png"])
    assert _agora(m).total == 0 and m.cliques == []


def test_janela_que_nao_fecha_nao_e_clicada_em_laco(mundo):
    m = mundo({(300, 200): "Soul Bell.png"}, no_dado=["Soul Bell.png"], fecha=False)
    _agora(m)
    assert len(m.cliques) == 1


def test_sem_o_recorte_do_titulo_nao_clica(mundo, tmp_path):
    m = mundo({(300, 200): "Soul Bell.png"}, no_dado=["Soul Bell.png"])
    (tmp_path / "janela" / mapa_pcp.TEMPLATE_DA_JANELA_DE_DADO).unlink()
    assert _agora(m).total == 0 and m.cliques == []


def test_so_loga_nao_clica(mundo, monkeypatch):
    m = mundo({(300, 200): "Soul Bell.png"}, no_dado=["Soul Bell.png"])
    monkeypatch.setattr(mapa_pcp, "CLICAR_NO_DADO", False)
    assert _agora(m).rolados == ["Soul Bell.png"] and m.cliques == []


def test_decisao_pura():
    no_dado = frozenset({"A.png"})
    assert loot.decidir("A.png", no_dado) is Decisao.ROLAR
    assert loot.decidir("B.png", no_dado) is Decisao.ABANDONAR
    assert loot.decidir(None, no_dado) is Decisao.ABANDONAR
    assert loot.decidir("A.png", frozenset()) is Decisao.NADA
    janelas = [Janela((i, 0), None, 0.1) for i in range(3)]
    assert loot.proxima_acao(janelas, no_dado) is None
    assert loot.proxima_acao(janelas[:2], no_dado) is not None


def test_golden_sem_ponto_medido_nao_clica_e_nao_pula_as_fases(monkeypatch):
    chamadas = []
    monkeypatch.setattr(loot.pick_mode, "pick_mode_free",
                        lambda *a: chamadas.append(a) or True)
    ctx = SimpleNamespace(log=logging.getLogger("teste.golden"))
    assert loot.ligar_a_distribuicao_dourada(ctx) is False and chamadas == []
