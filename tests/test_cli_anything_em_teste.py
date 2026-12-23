"""Todo teste do bot e do jogo em tempo real roda pelo CLI-Anything.

Nenhum ponto de entrada de teste chama o código direto via
`python -m blazesbot...` ou `python blazesbot...`. A porta de entrada
é o CLI gerado (`cli-hub launch blazesbot` / `cli-anything-blazesbot`),
exatamente como o usuário inicia o bot.
"""
from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Chamada direta do Python a um módulo do blazesbot (subprocess / os.system).
DIRETA = re.compile(
    r"(python(?:-m)?\s+|['\"]python['\"]\s*,\s*['\"]-m['\"]\s*,\s*['\"])"
    r"blazesbot\b"
)

MEU_ARQUIVO = Path(__file__).resolve()
ARQUIVOS_DE_TESTE = [
    p for p in sorted((RAIZ / "tests").glob("*.py")) if p.resolve() != MEU_ARQUIVO
]
SCRIPTS_DE_VALIDACAO = [
    p for p in RAIZ.glob("*.py")
    if p.name.startswith(("1-", "3-", "9-")) and p.resolve() != MEU_ARQUIVO
]


def _chamadas_diretas(arquivo: Path) -> list[str]:
    try:
        fonte = arquivo.read_text(encoding="utf-8")
    except OSError:
        return []
    achados: list[str] = []
    for linha in fonte.splitlines():
        if DIRETA.search(linha):
            achados.append(linha.strip())
    return achados


def test_nenhum_teste_chama_o_python_direto():
    quebradas: list[str] = []
    for arquivo in [*ARQUIVOS_DE_TESTE, *SCRIPTS_DE_VALIDACAO]:
        for linha in _chamadas_diretas(arquivo):
            quebradas.append(f"{arquivo.relative_to(RAIZ)}: {linha}")
    assert not quebradas, (
        "teste chama o blazesbot pelo Python direto, não pelo CLI-Anything:\n  "
        + "\n  ".join(quebradas)
        + "\nCorrija: use `cli-hub launch blazesbot` ou `cli-anything-blazesbot ... --json`."
    )
