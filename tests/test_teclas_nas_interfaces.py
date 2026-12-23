"""Toda tecla do `KeyBinds` tem que existir NA INTERFACE, nos dois sentidos.

POR QUE ESTE TESTE EXISTE
=========================

A ponte web não serializa o dataclass: ela tem uma **lista branca explícita** em
cada sentido -- um dicionário que monta o payload para a tela e uma sequência de
`st.keys.X = ...` que lê o payload de volta.

Isso significa que adicionar um campo ao `KeyBinds` e ao HTML **não basta**, e a
falha é silenciosa do pior jeito: o input aparece na tela, aceita a tecla, e o
valor nunca sai dali. Foi exatamente o que aconteceu com `hotbar_page_1` --
funcionava no disco e no core, e não gravava pela web.

Nenhum teste de comportamento pegaria isso, porque não há comportamento errado:
há um campo que simplesmente não é transportado. Por isso a verificação é
estrutural.

As teclas de FUNÇÃO DO JOGO (`teclas_do_jogo.INTERFACE`) ficam de fora desde
14/12/2026: não são cadastradas, vêm do Keys Setting do jogo. Para elas a trava
é a inversa (`test_teclas_do_jogo_nao_vem_da_tela`).
"""
from __future__ import annotations

from dataclasses import fields
from pathlib import Path

import pytest

from blazesbot.config import KeyBinds
from blazesbot.core.teclas_do_jogo import INTERFACE

RAIZ = Path(__file__).resolve().parent.parent
TECLAS = [f.name for f in fields(KeyBinds) if f.name not in INTERFACE]


def _ler(caminho: str) -> str:
    return (RAIZ / caminho).read_text(encoding="utf-8")


@pytest.mark.parametrize("tecla", TECLAS)
def test_web_envia_a_tecla_para_a_tela(tecla: str) -> None:
    """O payload que a ponte monta precisa citar o campo."""
    fonte = _ler("blazesbot/web_app.py")
    assert f'"{tecla}": k.{tecla}' in fonte or f'"{tecla}": ' in fonte, (
        f"'{tecla}' não é enviado ao frontend em web_app.py -- o campo vai "
        f"aparecer vazio na tela por mais que esteja salvo no config.json."
    )


@pytest.mark.parametrize("tecla", TECLAS)
def test_web_recebe_a_tecla_da_tela(tecla: str) -> None:
    """E a volta: sem isto o usuário digita e nada é gravado."""
    fonte = _ler("blazesbot/web_app.py")
    assert f"st.keys.{tecla} =" in fonte, (
        f"'{tecla}' não é lido do payload em web_app.py -- o input aceita a "
        f"tecla e o valor morre ali."
    )


@pytest.mark.parametrize("tecla", TECLAS)
def test_frontend_mapeia_a_tecla(tecla: str) -> None:
    """A tabela de teclas da Vue (`GRUPOS_DE_TECLAS`, no formulário do editor)
    serve aos DOIS sentidos: desenha o campo na aba Teclas e leva o valor ao
    pacote. Antes da troca de 29/09/2026 era o `CAMPO_TECLA` do `main.js`."""
    fonte = _ler("web/src-v3/editor/formulario.js")
    assert f'campo: "{tecla}"' in fonte, (
        f"'{tecla}' não está na tabela de teclas de web/src-v3/editor/formulario.js."
    )


@pytest.mark.parametrize("tecla", TECLAS)
def test_o_dist_COMPILADO_tem_o_campo(tecla: str) -> None:
    """O que roda na tela é `dist/`, não `web/` -- 04/09/2026.

    Esta é a irmã do defeito que este arquivo já pegava. Lá, o input aparecia e
    o valor não saía; aqui, o input **nem aparece**: a janela do bot abre
    `dist/v3.html`, que é o Vite compilado, e mexer no fonte sem rodar
    `npm run build` não muda nada do que o usuário vê.

    Foi exatamente o que aconteceu com `revive_skill`: campo no HTML, mapeado
    no main.js, transportado pela ponte nos dois sentidos, todos os testes
    verdes -- e a aba Teclas na tela continuava sem ele.

    Na Vue o campo nasce da tabela de teclas, e o NOME do campo sobrevive à
    minificação como texto: é ele que prova que o build está em dia.

    `dist/` é gerado e está no .gitignore, então o teste PULA quando não existe
    (clone novo, CI). Ele não cobra o build; cobra que o build feito esteja em
    dia com o fonte.
    """
    from tests.fonte_da_vue import bundle_do_dist

    bundle = bundle_do_dist()
    if bundle is None:
        pytest.skip("dist/ não foi compilado nesta cópia")
    # Qualquer aspa: o minificador escreve as strings com crase (`campo:`x``).
    import re

    assert re.search(rf"""["'`]{tecla}["'`]""", bundle), (
        f"'{tecla}' está na tabela de teclas e NÃO no dist/ compilado. "
        f"Rode `npm run build` -- a tela do bot lê o dist, não o web."
    )


@pytest.mark.parametrize("tecla", sorted(INTERFACE))
def test_teclas_do_jogo_nao_vem_da_tela(tecla: str) -> None:
    """A tela não manda estas teclas: se a ponte voltasse a gravá-las, o `""` do
    pacote apagaria a tecla lida do jogo na chegada ao mundo."""
    assert f"st.keys.{tecla} =" not in _ler("blazesbot/web_app.py")
    assert f'campo: "{tecla}"' not in _ler("web/src-v3/editor/formulario.js")


def test_padrao_nao_tem_tecla_repetida() -> None:
    """O jogo não aceita a mesma tecla em duas funções -- nem a config padrão."""
    assert KeyBinds().teclas_repetidas() == []
