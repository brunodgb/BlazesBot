"""A manutenção de entrada do PCP: reaproveita BC/HH e o pacote de Courage é opcional.

Contrato, não espelho: com a caixa `usar_pacote_de_coragem` DESMARCADA o pacote
fica na bolsa (a rotina nunca o toca); MARCADA, ele é usado com o personagem a pé,
e depois da cura. Cura, buffs, pet e comida seguem a ordem da HH. O que o jogo
responde (o clique direito abrir mesmo o pacote) está no TAREFAS.md.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest

from blazesbot.bot.pcp import routine as rotina_pcp
from blazesbot.bot.pcp.routine import PCPRoutine
from blazesbot.bot.pcp.vigia import VigiaDoPCP


def _rotina(usar_pacote: bool, a_pe: bool = True, pet: bool = True):
    chamadas: list[str] = []
    rotina = object.__new__(PCPRoutine)
    registrar = lambda nome, devolve=None: (  # noqa: E731
        lambda *a, **k: (chamadas.append(nome), devolve)[1])
    rotina.combat = SimpleNamespace(
        curar_ao_entrar=registrar("curar"), apply_buffs=registrar("buffs"),
        ensure_pet=registrar("pet"), feed_pet=registrar("comida"),
        _preparar_para_agir=registrar("a_pe", a_pe))
    rotina.ctx = SimpleNamespace(
        log=logging.getLogger("teste.pcp"), apply_camera=lambda: None,
        stats=SimpleNamespace(begin_run=lambda: None),
        settings=SimpleNamespace(
            pet=SimpleNamespace(summon_on_login=pet),
            pcp=SimpleNamespace(usar_pacote_de_coragem=usar_pacote,
                                fase1_segundos=90)))
    rotina.sinc, rotina.vigia = None, VigiaDoPCP()
    rotina._tempo_inicio_estagio = 0.0
    rotina._ir_para = lambda *a, **k: None
    return rotina, chamadas


@pytest.fixture
def pacote(monkeypatch):
    usos: list[object] = []
    monkeypatch.setattr(rotina_pcp, "usar_os_pacotes_de_coragem", usos.append)
    return usos


def test_caixa_desmarcada_o_pacote_fica_na_bolsa(pacote):
    rotina, chamadas = _rotina(usar_pacote=False)
    rotina._do_preparar_dentro()
    assert pacote == []
    assert chamadas == ["curar", "buffs", "pet", "comida"]   # a ordem da HH


def test_caixa_marcada_usa_o_pacote_a_pe_e_depois_da_cura(pacote):
    rotina, chamadas = _rotina(usar_pacote=True)
    rotina._do_preparar_dentro()
    assert len(pacote) == 1
    assert chamadas == ["curar", "buffs", "pet", "comida", "a_pe"]


def test_montado_que_nao_desmonta_nao_clica_no_pacote(pacote):
    rotina, _ = _rotina(usar_pacote=True, a_pe=False)
    rotina._do_preparar_dentro()
    assert pacote == []   # montado o jogo ignora o item: melhor não tentar


def test_sem_invocar_ao_logar_nao_mexe_no_pet(pacote):
    rotina, chamadas = _rotina(usar_pacote=False, pet=False)
    rotina._do_preparar_dentro()
    assert "pet" not in chamadas and "comida" in chamadas


def _com_dado(rotina, rolados):
    rotina.sinc = SimpleNamespace(lider_em_golden=lambda: False)
    rotina._guard = lambda: None
    rotina.dado = SimpleNamespace(distribuir=lambda guard: SimpleNamespace(
        total=len(rolados), rolados=rolados, abandonados=[], desconhecidos=0))
    rotina._mural_batendo = lambda: __import__("contextlib").nullcontext()


def test_dado_que_rolou_item_abre_o_pacote_na_hora(pacote):
    rotina, _ = _rotina(usar_pacote=True)
    _com_dado(rotina, ["pacote.png"])
    rotina._rolar_o_dado("Ye Chun morto")
    assert len(pacote) == 1


def test_dado_sem_rolar_nada_nao_olha_a_bolsa(pacote):
    rotina, _ = _rotina(usar_pacote=True)
    _com_dado(rotina, [])
    rotina._rolar_o_dado("fim da fase")
    assert pacote == []


def test_dado_com_a_caixa_desmarcada_nao_abre(pacote):
    rotina, _ = _rotina(usar_pacote=False)
    _com_dado(rotina, ["pacote.png"])
    rotina._rolar_o_dado("Ye Chun morto")
    assert pacote == []
