"""Contrato do aviso de ajudante do Hollow (`web_hollow.portao`) e do config antigo."""
from blazesbot.config import Account, BotConfig, HollowConfig
from blazesbot.web_hollow import portao, respostas_gravadas


def _config_com_ajudante() -> tuple[BotConfig, Account]:
    cfg = BotConfig()
    conta = Account(login="ajuda", uid="u1", enabled=True, hollow_farm=True)
    conta.settings.keys.stone_charm = "F5"
    conta.settings.hollow.pegar_quests = False
    cfg.accounts.append(conta)
    return cfg, conta


def test_ajudante_sem_resposta_pergunta_e_a_resposta_confirmar_segue() -> None:
    cfg, conta = _config_com_ajudante()
    pergunta = portao(cfg, [conta], None)
    assert pergunta and pergunta["ajudantes"][0]["uid"] == "u1"
    assert portao(cfg, [conta], {"u1": "confirmar"}) is None
    assert conta.settings.hollow.pegar_quests is False


def test_ativar_liga_as_quests_e_o_inicio_sem_tela_nao_pergunta() -> None:
    cfg, conta = _config_com_ajudante()
    assert portao(cfg, [conta], respostas_gravadas(cfg)) is None
    cfg.save = lambda *a, **k: None   # a gravação em disco não é o assunto
    assert portao(cfg, [conta], {"u1": "ativar"}) is None
    assert conta.settings.hollow.pegar_quests is True


def test_config_antigo_com_chaves_removidas_ainda_carrega() -> None:
    antigo = {"todos_com_a_quest": True, "ultima_entrega_em": 12.5, "hollow_run": True}
    filtrado = BotConfig._filtra(HollowConfig, antigo)
    assert HollowConfig(**filtrado).hollow_run is True
