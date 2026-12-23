"""Todo campo do `AppConfig` faz a viagem inteira pela tela: `ler` -> JSON -> `gravar`.

O DEFEITO QUE NÃO PODE VOLTAR: `travar_posicao` e `shuffle_apos_n_voltas`
apareciam na tela, o usuário mudava, e a ponte descartava o valor calada -- as
duas pontas são listas brancas, campo por campo. O disco é
`test_config_ida_e_volta.py`; aqui é a ponte (`web_aba_app.py`).

Até 23/12/2026 este arquivo procurava o texto `st.app.<campo> =` no `web_app.py`
e reprovou inteiro quando o código mudou de arquivo. Agora ele EXECUTA a viagem.
"""
from __future__ import annotations

import json

import pytest

from blazesbot import web_aba_app
from blazesbot.config import AppConfig
from tests.test_config_ida_e_volta import VALORES_DO_APP

# Não passam pelo editor da conta, e por quê: as cores são da janela de itens
# (`web_lixo.guardar`).
FORA_DO_EDITOR = {"cores_apagaveis"}


def _pela_tela(app: AppConfig) -> AppConfig:
    """O que chega ao config depois de abrir o editor e salvar."""
    tela = json.loads(json.dumps(web_aba_app.ler(app, "")))
    destino = AppConfig()
    web_aba_app.gravar(destino, tela)
    return destino


@pytest.mark.parametrize("campo, valor", [
    *((c, v) for c, v in VALORES_DO_APP
      if not c.startswith("_") and c not in FORA_DO_EDITOR),
    ("enabled", True),
])
def test_o_campo_vai_para_a_tela_e_volta(campo, valor):
    app = AppConfig()
    setattr(app, campo, valor)
    assert getattr(_pela_tela(app), campo) == valor, (
        f"`{campo}` morre na ponte: falta em `web_aba_app.ler` ou em `gravar`")


def test_a_macro_vai_para_a_tela_e_volta():
    app = AppConfig()
    app.steps[1].key, app.steps[1].delay_ms = "F2", 1234
    volta = _pela_tela(app).steps[1]
    assert (volta.key, volta.delay_ms) == ("F2", 1234)
