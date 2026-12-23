"""CONTRATO das estratégias por conta (`core/estrategias.py`).

Trava a política do disjuntor (`docs/decisoes/auto-consciencia.md`, seção 8):
suspende na 3ª falha seguida, re-tenta sozinho depois do prazo, dobra até o
teto, um sucesso zera, contas não se misturam e arquivo ruim não derruba.
"""
from __future__ import annotations

import json
import types

import pytest

from blazesbot.core import estrategias as e

CHAVE = "venda.pela_memoria"


@pytest.fixture
def relogio(monkeypatch):
    # Troca SÓ o `time` que o módulo enxerga: o `time.time` do processo fica intacto.
    agora = [1_000_000.0]
    monkeypatch.setattr(e, "time", types.SimpleNamespace(time=lambda: agora[0]))
    return agora


def _falhar(est, vezes):
    for _ in range(vezes):
        est.resultado(CHAVE, False)


def test_suspende_so_na_terceira_falha_seguida(tmp_path, relogio):
    est = e.Estrategias("conta1", tmp_path)

    _falhar(est, e.FALHAS_PARA_SUSPENDER - 1)
    assert est.vale(CHAVE)

    _falhar(est, 1)
    assert not est.vale(CHAVE)
    assert est.suspensa_ate(CHAVE) == relogio[0] + e.SUSPENSAO_INICIAL


def test_um_sucesso_no_meio_zera_a_contagem(tmp_path, relogio):
    est = e.Estrategias("conta1", tmp_path)

    _falhar(est, e.FALHAS_PARA_SUSPENDER - 1)
    est.resultado(CHAVE, True, 0.4)
    _falhar(est, e.FALHAS_PARA_SUSPENDER - 1)

    assert est.vale(CHAVE)


def test_vencido_o_prazo_tenta_de_novo_e_a_falha_dobra_ate_o_teto(tmp_path, relogio):
    est = e.Estrategias("conta1", tmp_path)
    _falhar(est, e.FALHAS_PARA_SUSPENDER)

    prazos = []
    for _ in range(4):
        relogio[0] = est.suspensa_ate(CHAVE) + 1      # o prazo venceu
        assert est.vale(CHAVE)                        # a tentativa de prova
        est.resultado(CHAVE, False)                   # ... que falha
        prazos.append(est.suspensa_ate(CHAVE) - relogio[0])

    assert prazos == [2 * e.SUSPENSAO_INICIAL, e.SUSPENSAO_MAXIMA,
                      e.SUSPENSAO_MAXIMA, e.SUSPENSAO_MAXIMA]


def test_a_prova_que_da_certo_religa_o_primario(tmp_path, relogio):
    est = e.Estrategias("conta1", tmp_path)
    _falhar(est, e.FALHAS_PARA_SUSPENDER)
    relogio[0] = est.suspensa_ate(CHAVE) + 1

    est.resultado(CHAVE, True, 0.3)

    assert est.vale(CHAVE) and est.suspensa_ate(CHAVE) == 0
    _falhar(est, e.FALHAS_PARA_SUSPENDER)             # e o prazo volta ao inicial
    assert est.suspensa_ate(CHAVE) == relogio[0] + e.SUSPENSAO_INICIAL


def test_cada_conta_tem_o_seu_arquivo_e_a_suspensao_sobrevive_ao_reinicio(tmp_path, relogio):
    _falhar(e.Estrategias("conta1", tmp_path), e.FALHAS_PARA_SUSPENDER)

    assert not e.Estrategias("conta1", tmp_path).vale(CHAVE)      # releu do disco
    assert e.Estrategias("conta2", tmp_path).vale(CHAVE)          # a outra, intacta
    assert sorted(p.name for p in tmp_path.iterdir()) == ["conta1.json"]
    assert json.loads((tmp_path / "conta1.json").read_text(encoding="utf-8"))[CHAVE]["n"] == 3


def test_arquivo_corrompido_comeca_vazio_e_nao_levanta(tmp_path, relogio):
    (tmp_path / "conta1.json").write_text("{isto não é json", encoding="utf-8")

    est = e.Estrategias("conta1", tmp_path)

    assert est.vale(CHAVE)
    est.resultado(CHAVE, True, 0.2)                   # e volta a gravar por cima


def test_arquivo_parcial_ou_de_outra_versao_nao_levanta(tmp_path, relogio):
    (tmp_path / "conta1.json").write_text(json.dumps({
        CHAVE: {"n": "x", "suspensoes": None}, "outra": "não é dict",
        "ruim": {"suspensa_ate": "x", "sucesso_ema": "?"}}), encoding="utf-8")

    est = e.Estrategias("conta1", tmp_path)

    assert est.vale(CHAVE) and est.vale("ruim") and est.vale("outra")
    assert est.suspensa_ate("ruim") == 0
    est.resultado("ruim", True, 0.1)
    _falhar(est, e.FALHAS_PARA_SUSPENDER)
    assert not est.vale(CHAVE)


def test_interruptor_desligado_nunca_suspende(tmp_path, relogio, monkeypatch):
    monkeypatch.setattr(e, "ESTRATEGIAS_ADAPTATIVAS", False)
    est = e.Estrategias("conta1", tmp_path)

    _falhar(est, 10)

    assert est.vale(CHAVE) and est.suspensa_ate(CHAVE) == 0


# ---------------------------------------------------------------------------
# Os pontos de uso: suspenso, a reserva roda; o que conta como falha
# ---------------------------------------------------------------------------

class _Janela:
    """O mínimo de `JanelaDeVenda` que `venda_pela_memoria.vender` lê."""

    NOME_DO_VENDEDOR = "Rich"

    def __init__(self):
        self.ctx = types.SimpleNamespace(account_login="conta1", log=types.SimpleNamespace(
            info=lambda *a, **k: None, warning=lambda *a, **k: None))

    def _config_da_venda(self):
        return types.SimpleNamespace(sell_start_slot=1)


@pytest.fixture
def venda(tmp_path, relogio, monkeypatch):
    from blazesbot.bot import venda_pela_memoria as v

    est = e.Estrategias("conta1", tmp_path)
    monkeypatch.setattr(v, "VENDER_PELA_MEMORIA", True)
    monkeypatch.setattr(v, "USE_FAUSTO_LOGIC", True)
    monkeypatch.setattr(v.estrategias, "da_conta", lambda conta: est)
    return v, est


def test_venda_suspensa_devolve_none_e_a_reserva_por_clique_roda(venda, monkeypatch):
    v, est = venda
    _falhar(est, e.FALHAS_PARA_SUSPENDER)
    chamado = []
    monkeypatch.setattr(v, "_vender_em_passadas",
                        lambda janela: chamado.append(1) or (5, v.CONFIRMADA))

    assert v.vender(_Janela()) is None      # None = `sell_from_slot` cai no super
    assert chamado == []                     # o primário nem foi tentado


def test_venda_incompleta_conta_falha_e_nao_tentada_nao_conta(venda, monkeypatch):
    v, est = venda
    desfechos = iter([(None, v.NAO_TENTOU)] * 5 + [(0, v.INCOMPLETA)] * 3)
    monkeypatch.setattr(v, "_vender_em_passadas", lambda janela: next(desfechos))

    for _ in range(5):
        v.vender(_Janela())                  # NPC fora da lista / gate ausente
    assert est.vale(v.CHAVE_DA_ESTRATEGIA)
    for _ in range(3):
        v.vender(_Janela())                  # sobrou vendável e nada saiu
    assert not est.vale(v.CHAVE_DA_ESTRATEGIA)


def test_venda_incompleta_com_progresso_nao_suspende(venda, monkeypatch):
    v, est = venda
    monkeypatch.setattr(v, "_vender_em_passadas", lambda janela: (10, v.INCOMPLETA))

    for _ in range(e.FALHAS_PARA_SUSPENDER + 2):
        v.vender(_Janela())                  # vendeu 10 e sobrou vendável

    assert est.vale(v.CHAVE_DA_ESTRATEGIA)
