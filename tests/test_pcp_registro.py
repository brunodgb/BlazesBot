"""O PCP é a quarta função da conta: exclusiva e sem perder campo na ida e volta.

Contrato estrutural (não espelho): varre os campos do `PCPConfig`, para um campo
novo que a leitura esquecer reprovar aqui em vez de voltar ao padrão em silêncio
-- a mesma armadilha que `test_config_ida_e_volta.py` registra.
"""
from __future__ import annotations

import dataclasses

import pytest

from blazesbot.config import Account, BotConfig, PCPConfig

FUNCOES = ("bc", "hh", "pcp", "app")


def _valor_diferente(padrao):
    if isinstance(padrao, bool):
        return not padrao
    if isinstance(padrao, int):
        return padrao + 7
    if isinstance(padrao, list):
        return ["Item A.png", "Item B.png"]
    return "texto-novo"


def _conta():
    cfg = BotConfig()
    cfg.accounts.append(Account(login="a"))
    return cfg, cfg.accounts[0]


@pytest.mark.parametrize("qual", FUNCOES)
def test_uma_funcao_por_conta(qual):
    cfg, conta = _conta()
    for anterior in FUNCOES:
        cfg.definir_funcao_da_conta(conta, anterior)
        cfg.definir_funcao_da_conta(conta, qual)
        ligadas = [conta.bc_farm, conta.hh_farm, conta.pcp_farm,
                   conta.settings.app.enabled]
        assert sum(ligadas) == 1
        assert cfg.funcao_ativa_da_conta(conta) == qual


def test_arquivo_com_pcp_e_outra_funcao_sobe_com_uma_so():
    bruto = {"accounts": [{"login": "x", "pcp_farm": True, "bc_farm": True}]}
    conta = BotConfig.from_dict(bruto).accounts[0]
    assert conta.pcp_farm != conta.bc_farm


def test_todo_campo_do_pcp_sobrevive_a_ida_e_volta(tmp_path):
    cfg, conta = _conta()
    conta.pcp_farm = True
    for campo in dataclasses.fields(PCPConfig):
        padrao = getattr(PCPConfig(), campo.name)
        setattr(conta.settings.pcp, campo.name, _valor_diferente(padrao))
    caminho = tmp_path / "config.json"
    cfg.save(caminho)
    lida = BotConfig.load(caminho).accounts[0]
    assert lida.pcp_farm is True
    assert lida.settings.pcp == conta.settings.pcp


def test_config_sem_bloco_pcp_ganha_o_padrao():
    conta = BotConfig.from_dict({"accounts": [{"login": "velho"}]}).accounts[0]
    assert conta.pcp_farm is False
    assert conta.settings.pcp == PCPConfig()


def test_a_ponte_devolve_o_que_grava_e_impoe_os_limites():
    from blazesbot import web_pcp

    pcp = PCPConfig(fase1_segundos=95, lista_dado=["A.png"], correio_ligado=True)
    antes = web_pcp.ler(pcp)
    web_pcp.gravar(pcp, antes)
    assert web_pcp.ler(pcp) == antes

    web_pcp.gravar(pcp, {"fase2_segundos": 99999, "correio_limite": "lixo"})
    assert pcp.fase2_segundos == web_pcp.LIMITES["fase2_segundos"][1]
    assert pcp.correio_limite == PCPConfig().correio_limite   # lixo: fica o atual
    assert pcp.fase1_segundos == 95                            # ausente: mantém


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [(0.0, 0.0), (None, 12.5), ("", 12.5)],
    ids=("zero-float", "none-preserva-atual", "vazio-preserva-atual"),
)
def test_a_ponte_distingue_zero_none_e_string_vazia(entrada, esperado):
    from blazesbot import web_pcp

    pcp = PCPConfig(teleport_stone_usada_em=12.5)
    web_pcp.gravar(pcp, {"teleport_stone_usada_em": entrada})

    assert pcp.teleport_stone_usada_em == esperado
    assert isinstance(pcp.teleport_stone_usada_em, float)


def test_o_veto_da_cave_desliga_o_pcp():
    """O mesmo veto que desliga BC/HH tem de alcançar o PCP, ou a conta vetada
    voltaria a farmar exatamente o que acabou de ser vetado."""
    from types import SimpleNamespace

    from blazesbot.bot.context import BotContext

    conta = Account(login="a", pcp_farm=True)
    ctx = SimpleNamespace(cave_em_farm="pcp", account=conta)
    assert BotContext._a_cave_continua_ligada(ctx) is True
    assert BotContext.desligar_o_farm_desta_cave(ctx) == "pcp"
    assert conta.pcp_farm is False
