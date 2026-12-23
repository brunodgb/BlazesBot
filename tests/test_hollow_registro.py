"""O Hollow é a quinta função da conta: exclusiva e sem perder campo na ida e volta.

Contrato estrutural (não espelho), irmão de `test_pcp_registro.py`: varre os campos
do `HollowConfig`, para um campo novo que a leitura esquecer reprovar aqui.
"""
from __future__ import annotations

import dataclasses
from types import SimpleNamespace

import pytest

from blazesbot import web_hollow
from blazesbot.bot.context import BotContext
from blazesbot.bot.hollow.time_hollow import logins_do_grupo, papel
from blazesbot.config import Account, BotConfig, HollowConfig

FUNCOES = ("bc", "hh", "pcp", "hollow", "app")


def _valor_diferente(padrao):
    if isinstance(padrao, bool):
        return not padrao
    if isinstance(padrao, int):
        return padrao + 7
    if isinstance(padrao, list):
        return ["A", "B", "", ""]
    return "texto-novo"


def _config(*logins):
    cfg = BotConfig()
    cfg.accounts.extend(Account(login=x) for x in logins)
    return cfg


@pytest.mark.parametrize("qual", FUNCOES)
def test_uma_funcao_por_conta(qual):
    cfg = _config("a")
    conta = cfg.accounts[0]
    for anterior in FUNCOES:
        cfg.definir_funcao_da_conta(conta, anterior)
        cfg.definir_funcao_da_conta(conta, qual)
        ligadas = [conta.bc_farm, conta.hh_farm, conta.pcp_farm, conta.hollow_farm,
                   conta.settings.app.enabled]
        assert sum(ligadas) == 1
        assert cfg.funcao_ativa_da_conta(conta) == qual


def test_arquivo_com_hollow_e_outra_funcao_sobe_com_uma_so():
    bruto = {"accounts": [{"login": "x", "hollow_farm": True, "bc_farm": True}]}
    conta = BotConfig.from_dict(bruto).accounts[0]
    assert conta.hollow_farm != conta.bc_farm


def test_todo_campo_do_hollow_sobrevive_a_ida_e_volta(tmp_path):
    cfg = _config("a")
    conta = cfg.accounts[0]
    conta.hollow_farm = True
    for campo in dataclasses.fields(HollowConfig):
        padrao = getattr(HollowConfig(), campo.name)
        setattr(conta.settings.hollow, campo.name, _valor_diferente(padrao))
    caminho = tmp_path / "config.json"
    cfg.save(caminho)
    lida = BotConfig.load(caminho).accounts[0]
    assert lida.hollow_farm is True
    assert lida.settings.hollow == conta.settings.hollow


def test_config_sem_bloco_hollow_ganha_o_padrao():
    conta = BotConfig.from_dict({"accounts": [{"login": "velho"}]}).accounts[0]
    assert conta.hollow_farm is False
    assert conta.settings.hollow == HollowConfig()


def test_a_ponte_devolve_o_que_grava_e_impoe_os_limites():
    hollow = HollowConfig(hollow_run_times=2, ataques=["1", "", "3", ""])
    antes = web_hollow.ler(hollow)
    web_hollow.gravar(hollow, antes)
    assert web_hollow.ler(hollow) == antes

    web_hollow.gravar(hollow, {"hollow_run_times": 99, "hollow_safe_hp": "lixo"})
    assert hollow.hollow_run_times == web_hollow.LIMITES["hollow_run_times"][1]
    assert hollow.hollow_safe_hp == HollowConfig().hollow_safe_hp


def test_a_tela_nunca_escreve_o_progresso():
    """O editor aberto não pode voltar a etapa que a rotina acabou de gravar."""
    hollow = HollowConfig(current_state=4, current_run=2, should_deliver_quest=True)
    web_hollow.gravar(hollow, {"current_state": 0, "current_run": 0,
                               "should_deliver_quest": False})
    assert (hollow.current_state, hollow.current_run, hollow.should_deliver_quest) == (4, 2, True)


def test_ataques_sempre_tem_as_quatro_casas():
    hollow = HollowConfig()
    web_hollow.gravar(hollow, {"ataques": ["q"]})
    assert hollow.ataques == ["Q", "", "", ""]
    web_hollow.gravar(hollow, {"ataques": ["1", "2", "3", "4", "5"]})
    assert hollow.ataques == ["1", "2", "3", "4"]


def test_o_veto_da_cave_desliga_o_hollow():
    """Morte e `TeamAbort` passam por aqui: sem isso a conta voltava ao Hollow."""
    conta = Account(login="a", hollow_farm=True)
    ctx = SimpleNamespace(cave_em_farm="hollow", account=conta)
    assert BotContext._a_cave_continua_ligada(ctx) is True
    assert BotContext.desligar_o_farm_desta_cave(ctx) == "hollow"
    assert conta.hollow_farm is False


def _grupo():
    cfg = _config("Lider", "m1", "m2", "fora")
    lider, m1, m2, _ = cfg.accounts
    lider.settings.app.time_logins = ["M1", "m2", "naoexiste"]
    lider.hollow_farm = m1.hollow_farm = m2.hollow_farm = True
    return cfg, lider, m1


def test_papeis_vem_da_lista_do_time():
    cfg, lider, m1 = _grupo()
    assert papel(cfg, lider) == (True, "Lider", ["M1", "m2"])
    assert papel(cfg, m1) == (False, "Lider", [])
    assert logins_do_grupo(cfg, lider) == logins_do_grupo(cfg, m1) == ["Lider", "M1", "m2"]


def test_conta_solo_nao_tem_grupo():
    cfg = _config("a")
    cfg.accounts[0].hollow_farm = True
    assert logins_do_grupo(cfg, cfg.accounts[0]) == []


def test_reset_state_alcanca_o_grupo_uma_vez_so():
    cfg, lider, m1 = _grupo()
    assert [c.login for c in web_hollow.contas_do_grupo(cfg, lider)] == ["Lider", "m1", "m2"]
    assert [c.login for c in web_hollow.contas_do_grupo(cfg, m1)] == ["m1", "Lider"]


def test_reset_state_zera_o_progresso_e_mantem_a_quest():
    hollow = HollowConfig(current_state=4, current_run=2, should_deliver_quest=True)
    hollow.zerar_progresso()
    assert (hollow.current_state, hollow.current_run, hollow.should_deliver_quest) == (0, 0, True)
