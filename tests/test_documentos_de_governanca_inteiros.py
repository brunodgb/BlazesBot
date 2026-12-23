"""OS DOCUMENTOS DE GOVERNANÇA ESTÃO INTEIROS — contrato do portão de commit.

Em 14/10/2026 ~10:57 o `docs/INVARIANTES.md` da cópia de trabalho virou 41
linhas (de 1904) — gravação de fora, sem rastro nas transcrições (investigação
de 17/10/2026, `TAREFAS.md`). Ninguém viu: o teste que reclamou às 14:28 foi
ignorado e nada comparava o tamanho. Este teste reprova o arquivo cortado antes
de ele ser gravado num commit e antes de outra sessão trabalhar em cima dele.

Piso de linhas e seções-âncora, não o texto: o documento é vivo e muda todo
dia; o que ele não pode é perder metade de uma vez. Encolher de verdade (mover
conteúdo para `docs/decisoes/`) é legítimo — aí se baixa o piso NESTE arquivo,
no mesmo commit, dizendo para onde o conteúdo foi.
"""
from __future__ import annotations

from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# (arquivo, piso de linhas, seções que têm de existir). Pisos de 17/10/2026,
# ~75% do tamanho daquele dia (INVARIANTES 1963, REGRAS 1996).
DOCUMENTOS = (
    ("docs/INVARIANTES.md", 1450,
     ("## Login e relogin", "## O laço do APP", "## Time do APP", "## HH (Black Wind Camp")),
    ("docs/REGRAS.md", 1500, ()),
)


@pytest.mark.parametrize("arquivo, piso, secoes", DOCUMENTOS, ids=[d[0] for d in DOCUMENTOS])
def test_o_documento_de_governanca_nao_foi_cortado(arquivo, piso, secoes):
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    linhas = len(texto.splitlines())
    assert linhas >= piso, (
        f"{arquivo} tem {linhas} linhas, abaixo do piso de {piso}: parece CORTADO "
        f"(compare com `git show HEAD:{arquivo}`). Se encolheu de propósito, baixe o "
        "piso aqui no mesmo commit e diga para onde o conteúdo foi.")
    faltam = [s for s in secoes if s not in texto]
    assert not faltam, f"{arquivo} perdeu as seções {faltam}: parece CORTADO."
