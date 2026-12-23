"""Toda chave de tradução que a Vue usa EXISTE no dicionário.

`t()` devolve a PRÓPRIA CHAVE quando ela não existe (`web/src-v3/composables/
useI18n.js`) -- então chave errada não quebra nada: a tela mostra
`erro_copiar_relatorio` escrito, ou o aviso sai em código. Foi o caso da aba
Quedas da Vue, que usava essa chave inexistente (e um `|| "texto"` de reserva
que nunca rodava, porque a chave crua é verdadeira).

Duas formas de uso são lidas:
- a chamada direta com literal: `t("nav_contas")`, `t('btn_salvar', {...})`;
- as tabelas de dados cujas propriedades são chaves por convenção (`i18n`,
  `rotulo`, `titulo`, `ajuda`, `dica`, `descricao`), como a das teclas em
  `web/src-v3/editor/formulario.js` -- é delas que sai o `t(k.rotulo)`.

As chaves montadas por concatenação (`"estado_" + estado`) ficam na lista
explícita abaixo, com os valores que o código pode formar.
"""

from __future__ import annotations

from tests.fonte_da_vue import chaves_de_traducao
from tests.fonte_da_vue import dicionario as ler_dicionario

# Montadas por concatenação no código -- todas as que ele pode formar.
MONTADAS = {
    "estado_parado", "estado_rodando", "estado_pausado",   # SidebarNav
    "diag_parado", "diag_rodando", "diag_pausado",         # TabDiagnostico
}


def test_toda_chave_usada_pela_vue_existe_no_dicionario():
    dicionario = ler_dicionario()
    usadas = chaves_de_traducao()
    assert len(usadas) > 100, "a leitura do código não achou as chaves -- o padrão quebrou?"
    faltando = {c: sorted(onde) for c, onde in usadas.items() if c not in dicionario}
    faltando.update({c: ["(montada por concatenação)"] for c in MONTADAS if c not in dicionario})
    assert not faltando, f"chaves que a Vue usa e o dicionário não tem: {faltando}"

# IDIOMA INCOMPLETO NÃO É ASSUNTO DESTE TESTE, de propósito: as tabelas chegam à
# tela já resolvidas pelo Python, com a queda para PT-BR (`core/i18n.py`) -- e
# `diag_dpapi_indisponivel` fica SEM "es" de propósito, como prova do fallback
# (`tests/test_i18n.py`). Chave que não EXISTE, essa sim, sai crua na tela.
