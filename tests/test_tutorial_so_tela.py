"""Contrato: o tutorial do usuário final só fala do que se vê na tela do bot."""
import re
from pathlib import Path

TUTORIAL = Path(__file__).resolve().parents[1] / "web" / "public" / "tutorial.html"
PROIBIDO = re.compile(
    r"\.bat\b|client\.exe|3-INICIAR|\.venv|pytest|\bnpm\b|\bpip\b|código-fonte|"
    r"pasta do projeto|\.zip\b|\.log\b|\.jsonl?\b|\bdata/|\blogs/",
    re.IGNORECASE,
)


def test_tutorial_nao_cita_ambiente_de_teste_nem_arquivos():
    texto = re.sub(r"<!--.*?-->", "", TUTORIAL.read_text(encoding="utf-8"), flags=re.S)
    achados = sorted({m.group(0) for m in PROIBIDO.finditer(texto)})
    assert not achados, f"tutorial cita fora da tela: {achados}"
