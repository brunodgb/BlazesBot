"""CONTRATO: a 3ª lista da janela de itens (o dado do PCP) e a migração do config.

Não fixa valor de constante nem texto de tela: trava o que, se quebrar, faz a
conta de PCP perder a escolha do usuário ou travar o Iniciar.
"""
from __future__ import annotations

from blazesbot import web_lixo
from blazesbot.config import Account, BotConfig, PCPConfig, nomes_de_loot_em_png


def _conta_de_pcp() -> tuple[BotConfig, Account]:
    config = BotConfig.from_dict({"accounts": [{"login": "a", "pcp_farm": True}]})
    return config, config.accounts[0]


def test_a_lista_pcp_marca_e_guarda_no_campo_do_dado(tmp_path, monkeypatch):
    (tmp_path / "Soul Bell.png").write_bytes(b"x")
    (tmp_path / "Cuff 80.png").write_bytes(b"x")
    pasta, bloco, campo = web_lixo.LISTAS["pcp"]
    monkeypatch.setitem(web_lixo.LISTAS, "pcp", (tmp_path, bloco, campo))
    _config, conta = _conta_de_pcp()

    web_lixo.guardar(conta, "pcp", ["Soul Bell.png"])
    tela = web_lixo.itens(conta, "pcp")

    assert conta.settings.pcp.lista_dado == ["Soul Bell.png"]
    assert {i["arquivo"]: i["apaga"] for i in tela["itens"]} == {
        "Soul Bell.png": True, "Cuff 80.png": False}


def test_conta_de_pcp_nao_derruba_o_portao_do_iniciar():
    """`lista_ociosa` lia `.apagaveis` do bloco da função; o do PCP não tem."""
    config, conta = _conta_de_pcp()
    conta.settings.keys.pet_summon = "F5"
    assert web_lixo.lista_ociosa(config, conta) == ""
    assert web_lixo.contas_ociosas(config) == []


def test_o_dado_digitado_na_etapa_anterior_vira_arquivo_da_pasta():
    assert nomes_de_loot_em_png(["Titanium Stone", "Cuff 80.bmp", "Soul Bell.png", ""]) \
        == ["Cuff 80.png", "Soul Bell.png", "Titanium Stone.png"]


def test_config_antigo_mantem_o_dado_e_descarta_a_lista_de_abandono():
    config = BotConfig.from_dict({"accounts": [{
        "login": "velho", "settings": {"pcp": {
            "lista_dado": ["Titanium Stone"], "lista_abandono": ["Cuff 80.bmp"]}}}]})
    pcp = config.accounts[0].settings.pcp
    assert pcp.lista_dado == ["Titanium Stone.png"]
    assert not hasattr(pcp, "lista_abandono")
    assert PCPConfig().lista_dado == []
