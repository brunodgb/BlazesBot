"""Contrato: o Correio e o 3o estado do item de Dado, na janela de itens do PCP.

Estrutural, nao espelho: so item de Dado vai por correio, e desmarcar o Dado
tira o Correio da leitura (a escolha nao ressuscita sozinha).
"""
from __future__ import annotations

from blazesbot import web_lixo
from blazesbot.bot.pcp import mapa_pcp
from blazesbot.config import Account


def _conta() -> Account:
    conta = Account()
    conta.settings.pcp.lista_dado = ["A.png", "B.png"]
    return conta


def test_correio_so_vale_para_item_de_dado():
    conta = _conta()
    r = web_lixo.guardar(conta, "pcp", ["A.png", "B.png"], ["A.png", "Z.png"])
    assert r["correio"] == ["A.png"]


def test_tirar_o_dado_tira_o_correio_da_leitura():
    conta = _conta()
    web_lixo.guardar(conta, "pcp", ["A.png", "B.png"], ["A.png"])
    web_lixo.guardar(conta, "pcp", ["B.png"])   # cliente antigo: sem 4o argumento
    assert mapa_pcp.itens_do_correio(conta.settings.pcp) == []
    web_lixo.guardar(conta, "pcp", ["A.png", "B.png"])
    assert mapa_pcp.itens_do_correio(conta.settings.pcp) == ["A.png"]


def test_outras_listas_nao_tem_correio():
    conta = _conta()
    r = web_lixo.guardar(conta, "app", ["x.png"], ["x.png"])
    assert "correio" not in r


def test_pacote_de_courage_nao_vai_por_correio_com_usar_pacote_ligado():
    pacote = mapa_pcp.ITEM_PACOTE_DE_COURAGE
    conta = _conta()
    conta.settings.pcp.lista_dado = ["A.png", pacote]
    conta.settings.pcp.usar_pacote_de_coragem = True
    r = web_lixo.guardar(conta, "pcp", ["A.png", pacote], ["A.png", pacote])
    assert r["correio"] == ["A.png"]
    conta.settings.pcp.usar_pacote_de_coragem = False
    assert pacote in mapa_pcp.itens_do_correio(conta.settings.pcp)
