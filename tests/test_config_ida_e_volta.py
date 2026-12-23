"""Configuração que o usuário edita tem que SOBREVIVER a fechar o bot.

Este arquivo nasceu de um defeito real: o "Limpar a bolsa a cada N voltas" era
GRAVADO certo no `config.json` e ignorado na LEITURA — `_app_from_dict`
reconstruía o `AppConfig` só com `enabled` e `steps`, e o resto caía no default
do dataclass. Na tela, o valor voltava para 10 toda vez que o bot abria.

O teste é de IDA E VOLTA porque é assim que o defeito aparece: gravar sozinho
funcionava, ler sozinho funcionava, e só a viagem completa mostrava a perda.
"""
import json

import pytest

from blazesbot.config import DEFAULT_CONFIG_PATH, Account, BotConfig


def _ida_e_volta(tmp_path, muda):
    """Aplica `muda` numa conta, grava, relê do disco e devolve a conta lida."""
    caminho = tmp_path / "config.json"
    cfg = BotConfig()
    cfg.accounts.append(Account(login="teste"))
    muda(cfg.accounts[0])
    cfg.save(caminho)
    return BotConfig.load(caminho).accounts[0]


def test_apagar_lixo_a_cada_sobrevive(tmp_path):
    """O defeito relatado: o valor voltava para 10 ao reabrir o bot."""
    conta = _ida_e_volta(tmp_path, lambda c: setattr(
        c.settings.app, "apagar_lixo_a_cada", 37))
    assert conta.settings.app.apagar_lixo_a_cada == 37


def test_zero_sobrevive_e_nao_vira_o_default(tmp_path):
    """`0` = nunca limpar, e é justamente o valor que um `or 10` descuidado
    transformaria de volta em 10."""
    conta = _ida_e_volta(tmp_path, lambda c: setattr(
        c.settings.app, "apagar_lixo_a_cada", 0))
    assert conta.settings.app.apagar_lixo_a_cada == 0


def test_arquivo_antigo_sem_o_campo_ganha_o_padrao(tmp_path):
    """Config gravada por uma versão anterior não pode quebrar a leitura."""
    caminho = tmp_path / "config.json"
    caminho.write_text(json.dumps({
        "accounts": [{"login": "velho",
                      "settings": {"app": {"enabled": True, "steps": []}}}],
    }), encoding="utf-8")
    conta = BotConfig.load(caminho).accounts[0]
    assert conta.settings.app.apagar_lixo_a_cada == 10
    assert conta.settings.app.enabled is True


def test_o_resto_do_APP_continua_indo_e_voltando(tmp_path):
    """Guarda contra uma correção que conserte um campo e quebre outro."""
    def muda(c):
        c.settings.app.enabled = True
        c.settings.app.apagar_lixo_a_cada = 5
        c.settings.app.steps[0].key = "F1"
        c.settings.app.steps[0].delay_ms = 1234

    conta = _ida_e_volta(tmp_path, muda)
    assert conta.settings.app.enabled is True
    assert conta.settings.app.apagar_lixo_a_cada == 5
    assert conta.settings.app.steps[0].key == "F1"
    assert conta.settings.app.steps[0].delay_ms == 1234


# Um valor DIFERENTE do padrão por campo; `test_app_config_campo_por_campo` usa
# a mesma lista para a viagem pela tela.
VALORES_DO_APP = [
    ("apagar_lixo_a_cada", 3),
    ("travar_posicao", False),
    ("shuffle_apos_n_voltas", 15),
    # A LINHA 0 da macro: o tempo depois do TAB (26/08/2026).
    ("espera_depois_do_tab_ms", 1500),
    # Campos internos (não expostos na UI, mas salvos no config.json)
    ("_base_pos_x", 123),
    ("_base_pos_y", 456),
    # A coordenada fixa (16/10/2026), com coordenada negativa e o lugar.
    ("_posicao_fixa_x", -714),
    ("_posicao_fixa_y", 697),
    ("_posicao_fixa_lugar", "Wilderness"),
    # O TIME DO APP (27/08/2026). A lista é normalizada na leitura (texto, sem
    # vazio, sem repetido, teto de MAXIMO_DE_SEGUIDORES_DO_TIME), então o valor
    # de ida já tem de estar na forma normalizada para a comparação valer.
    ("time_logins", ["outra", "maisoutra"]),
    ("time_modo", "individual"),
    # A FADA e as duas barras de cura (28/08/2026).
    ("fada", True),
    ("cura_pedir_pct", 45),
    ("cura_parar_pct", 80),
    ("pocao_batalha_pct", 25),
    # O limite de mortes seguidas (16/10/2026).
    ("mortes_para_parar", 5),
    ("posicao_perfeita", True),  # flag do líder (29/11/2026)
    # OS ITENS QUE ESTA CONTA APAGA (invertido em 19/09/2026). Normalizado
    # na leitura (sem vazio, sem repetido, ordenado), então o valor de ida
    # já vai na forma normalizada.
    ("apagaveis", ["Bag.png", "Zinc_Ore.png"]),
    ("cores_apagaveis", [0, 2]),  # caixas de cor do deletador (12/12/2026)
    ("cura_sem_parar", True),
    ("raio_do_perimetro", 30),
    ("minimo_para_atacar", 3),
    ("derrubar_sozinho", True),
    ("so_revidar_sem_fada", True),
]


@pytest.mark.parametrize("campo, valor", VALORES_DO_APP)
def test_todo_campo_do_AppConfig_sobrevive(tmp_path, monkeypatch, campo, valor):
    """LISTA VIVA: todo campo novo do `AppConfig` (fora `steps`) entra aqui.

    O dataclass sozinho não basta — `_app_from_dict` precisa ler o campo
    explicitamente, e é esse esquecimento que este teste pega. A escolha do
    modo do time vai LIGADA: é o caminho que precisa continuar lendo o campo.
    """
    from blazesbot import config as mod
    monkeypatch.setattr(mod, "ESCOLHER_A_SINCRONIA_DO_TIME", True)
    conta = _ida_e_volta(tmp_path, lambda c: setattr(
        c.settings.app, campo, valor))
    assert getattr(conta.settings.app, campo) == valor


def test_modos_antigos_do_time_voltam_ao_padrao_copiar(tmp_path):
    """Só copiar e macro individual continuam disponíveis na configuração."""
    from blazesbot import config as mod

    assert mod.ESCOLHER_A_SINCRONIA_DO_TIME is True
    caminho = tmp_path / "config.json"
    caminho.write_text(json.dumps({"accounts": [{
        "login": "velho", "settings": {"app": {"time_modo": "mesmo_alvo"}},
    }]}), encoding="utf-8")

    assert BotConfig.load(caminho).accounts[0].settings.app.time_modo == "copiar"
    assert mod.normalizar_time_modo("largada") == "copiar"
    assert mod.normalizar_time_modo("individual") == "individual"


def test_a_lista_acima_cobre_o_AppConfig_inteiro():
    """Se alguém acrescentar um campo ao `AppConfig` e esquecer do teste, aqui
    reprova — que é o único jeito de a 'lista viva' continuar viva."""
    from dataclasses import fields

    from blazesbot.config import AppConfig

    cobertos = {"enabled", "steps"} | {campo for campo, _ in VALORES_DO_APP}
    faltando = {f.name for f in fields(AppConfig)} - cobertos
    assert not faltando, (
        f"campo(s) novo(s) no AppConfig fora de VALORES_DO_APP: {faltando}")
    padrao = AppConfig()
    iguais = [c for c, valor in VALORES_DO_APP if getattr(padrao, c) == valor]
    assert not iguais, f"valor igual ao padrão não prova nada: {iguais}"


def test_o_config_de_verdade_tem_o_campo():
    """Sanidade no arquivo real: o campo é gravado (o defeito era só na leitura)."""
    if not DEFAULT_CONFIG_PATH.is_file():
        pytest.skip("sem config.json neste ambiente")
    dados = json.loads(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    for conta in dados.get("accounts", []):
        app = (conta.get("settings") or {}).get("app") or {}
        if app:
            assert "apagar_lixo_a_cada" in app, conta.get("login")


# ===========================================================================
# `AccountSettings`: a MESMA armadilha, um nível acima
# ===========================================================================
#
# `usar_catador` foi acrescentado ao `AccountSettings` e esquecido no
# `_settings_from_dict`. Resultado relatado pelo usuário: *"a flag está
# resetando para false sozinha"* -- gravava certo e voltava ao padrão a cada
# abertura do bot. É letra por letra o defeito que abre este arquivo.
#
# A "lista viva" do `AppConfig` acima funciona, mas depende de alguém lembrar de
# atualizá-la. Aqui a varredura é AUTOMÁTICA: percorre os campos escalares do
# dataclass, inventa um valor diferente do padrão para cada um e confere que ele
# sobreviveu à ida e volta. Campo novo entra coberto sem ninguém fazer nada --
# que é o único jeito de a cobertura não depender de memória.

def _valor_diferente(campo, atual):
    """Um valor válido e DIFERENTE do padrão, para o tipo do campo."""
    if campo.name == "mount_speed_pct":
        # Não é um int qualquer: tem que ser uma velocidade que existe.
        from blazesbot.config import MOUNT_SPEEDS
        return next(v for v in MOUNT_SPEEDS if v != atual)
    if isinstance(atual, bool):
        return not atual
    if isinstance(atual, int):
        return atual + 7
    if isinstance(atual, float):
        return atual + 1.5
    if isinstance(atual, str):
        return (atual or "") + "X"
    return None


def _campos_escalares(clazz):
    from dataclasses import fields
    padrao = clazz()
    for campo in fields(clazz):
        atual = getattr(padrao, campo.name)
        if isinstance(atual, (bool, int, float, str)):
            yield campo, atual


@pytest.mark.parametrize(
    "nome, valor",
    [(c.name, _valor_diferente(c, atual))
     for c, atual in _campos_escalares(__import__(
         "blazesbot.config", fromlist=["AccountSettings"]).AccountSettings)],
)
def test_todo_campo_escalar_do_AccountSettings_sobrevive(tmp_path, nome, valor):
    """Varredura AUTOMÁTICA -- campo novo entra coberto sozinho.

    Foi assim que `usar_catador` passou: ele estava no dataclass, era gravado no
    `config.json`, aparecia nas duas interfaces, e simplesmente não era lido de
    volta. Nenhum teste de comportamento pegaria isso, porque não há
    comportamento errado -- há um campo que não faz a viagem inteira.
    """
    conta = _ida_e_volta(tmp_path, lambda c: setattr(c.settings, nome, valor))

    assert getattr(conta.settings, nome) == valor, (
        f"{nome} não sobreviveu à ida e volta: gravou {valor!r} e leu "
        f"{getattr(conta.settings, nome)!r}. Falta ler o campo em "
        "`BotConfig._settings_from_dict`."
    )


def test_usar_catador_sobrevive_em_VARIAS_contas(tmp_path):
    """O usuário pediu explicitamente: "pode ser usado em várias contas".

    O campo é POR CONTA -- uma conta tem o pet com auto pick e outra não --,
    então marcar numa não pode marcar nem desmarcar as outras.
    """
    caminho = tmp_path / "config.json"
    cfg = BotConfig()
    for nome, liga in (("com_pet", False), ("sem_pet", True), ("outra", True)):
        conta = Account(login=nome)
        conta.settings.usar_catador = liga
        cfg.accounts.append(conta)
    cfg.save(caminho)

    lido = {c.login: c.settings.usar_catador
            for c in BotConfig.load(caminho).accounts}

    assert lido == {"com_pet": False, "sem_pet": True, "outra": True}, lido


# ===========================================================================
# O PISO DE 100 ms EM TODO CAMPO DE TEMPO DO APP — 26/08/2026
# ===========================================================================
#
# *"O mínimo vai ser 100ms em todos os campos do APP."*
#
# Zero deixava duas teclas saírem no mesmo instante, e o cliente engole a
# segunda — o mesmo defeito do botão "Sell" da venda, espalhado pela sequência.

def test_a_linha_da_macro_nasce_com_o_piso():
    from blazesbot.config import MINIMO_DE_ESPERA_DO_APP_MS, AppStep

    assert MINIMO_DE_ESPERA_DO_APP_MS == 100
    assert AppStep(key="1", delay_ms=0).delay_ms == 100
    assert AppStep(key="1", delay_ms=40).delay_ms == 100
    assert AppStep(key="1", delay_ms=900).delay_ms == 900


def test_o_piso_vale_para_o_ARQUIVO_salvo_por_versao_antiga(tmp_path):
    """O piso é aplicado na LEITURA, não só na tela: quem já tem `0 ms` gravado
    sobe corrigido em vez de continuar com o defeito."""
    caminho = tmp_path / "config.json"
    caminho.write_text(json.dumps({"accounts": [{
        "login": "velho",
        "settings": {"app": {"enabled": True, "espera_depois_do_tab_ms": 0,
                             "steps": [{"key": "1", "delay_ms": 0}]}},
    }]}), encoding="utf-8")

    app = BotConfig.load(caminho).accounts[0].settings.app
    assert app.steps[0].delay_ms == 100
    assert app.espera_depois_do_tab_ms == 100


def test_sao_VINTE_linhas_mais_a_linha_0():
    """*"Pode colocar de 1..20 agora, para padronizar em 20 linhas no total."*"""
    from blazesbot.config import PASSOS_DO_APP, AppConfig

    assert PASSOS_DO_APP == 20
    assert len(AppConfig().steps) == 20


def test_a_fotografia_da_gravacao_e_tirada_DENTRO_da_trava(tmp_path, monkeypatch):
    """Fotografada fora da trava, a gravação que fotografou antes podia escrever
    depois -- e a mudança mais nova sumia do arquivo."""
    from blazesbot import config as mod

    class Trava:
        presa = False

        def __enter__(self):
            self.presa = True

        def __exit__(self, *_):
            self.presa = False

    trava = Trava()
    monkeypatch.setattr(mod, "_LOCK_ARQUIVO", trava)
    cfg = BotConfig()
    fotografar = cfg.to_dict
    presa_na_fotografia = []

    def to_dict():
        presa_na_fotografia.append(trava.presa)
        return fotografar()

    monkeypatch.setattr(cfg, "to_dict", to_dict)
    cfg.save(tmp_path / "config.json")

    assert presa_na_fotografia == [True]
