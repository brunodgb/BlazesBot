"""A ABERTURA DA INTERFACE NÃO CARREGA A AUTOMAÇÃO (contrato estrutural).

Medido em 20/10/2026: com a automação no topo do `web_app`, a primeira abertura
do dia demorava antes até da linha "log iniciado". Eram cv2, numpy e win32ui
(~160 MB de DLL lidos a frio e examinados pelo antivírus), o supervisor, o
pymem e o psutil, tudo importado antes de a janela existir. Hoje eles vêm por
`web_automacao.automacao()`, sob demanda, e são aquecidos numa thread quando a
janela aparece.

Um `import` novo no topo do `web_app` (ou de algo que ele importa) que puxe
esse ramo traz a lentidão de volta CALADA: abre em 1 s com o disco quente e
ninguém percebe. Este teste é quem percebe. Roda num processo limpo porque o
`sys.modules` da suíte já tem tudo carregado por outros testes.
"""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

PESADOS = ("cv2", "numpy", "win32ui", "pymem", "psutil",
           "blazesbot.bot.supervisor", "blazesbot.bot.gerente",
           "blazesbot.bot.watchdog", "blazesbot.core.vision", "blazesbot.web_lixo")


def _imports_antes_da_janela() -> str:
    """Os `from .x import y` de dentro do `run` e do `_main`: rodam antes da tela.

    Em 22/12/2026 dois deles (`bot.watchdog` e `core.grade_andavel`) traziam cv2 e
    numpy de volta sem o teste ver, porque ele só olhava o topo do módulo.
    """
    arvore = ast.parse((RAIZ / "blazesbot" / "web_app.py").read_text(encoding="utf-8"))
    return "".join(
        f"from {'.' * no.level}{no.module or ''} import {', '.join(a.name for a in no.names)}\n"
        for f in arvore.body if isinstance(f, ast.FunctionDef) and f.name in ("run", "_main")
        for no in ast.walk(f) if isinstance(no, ast.ImportFrom))


def test_importar_o_web_app_nao_carrega_a_automacao():
    codigo = ("import sys, blazesbot.web_app\n__package__ = 'blazesbot'\n"
              + _imports_antes_da_janela() +
              f"print(','.join(m for m in {PESADOS!r} if m in sys.modules))")
    saida = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ,
                           capture_output=True, text=True, timeout=120)
    assert saida.returncode == 0, f"o import do web_app falhou:\n{saida.stderr}"
    carregados = saida.stdout.strip()
    assert not carregados, (
        f"o import do web_app carregou {carregados}: a abertura volta a pagar "
        "esse import antes da janela. Importe pela `web_automacao.automacao()`.")
