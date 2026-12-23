"""A ordem dos imports do `web/src-v3/main.js` É a ordem das camadas de CSS.

O Tailwind v4 usa camadas nativas do CSS (`@layer theme, base, components,
utilities`), e a ordem de camadas é a do PRIMEIRO lugar em que cada nome
aparece. O `style.css` declara a ordem certa -- mas só vale se ele carregar
antes de qualquer outro CSS.

Visto no preview em 29/09/2026: com `import App from "./App.vue"` antes do
`import "../style.css"`, o `<style>` de um componente (com `@layer components`)
entrou primeiro, a camada `base` -- o reset do Tailwind -- foi parar DEPOIS de
`components`, e o reset zerou o padding e o fundo de todo botão, campo e célula
da tela. Nada quebrava no console: só a tela inteira desmontada.
"""

from __future__ import annotations

import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
# A tela do app é a v3 (`web/v3.html`); a v1 e a v2 saíram em 13/10/2026.
MAIN = WEB / "src-v3" / "main.js"


def _imports(main: Path = MAIN) -> list[str]:
    texto = main.read_text(encoding="utf-8")
    return re.findall(r"""^\s*import\s+(?:[^"';]+?\s+from\s+)?["']([^"']+)["']""",
                      texto, re.M)


def test_o_style_css_e_o_primeiro_import_e_a_camada_visual_vem_antes_do_app():
    imports = _imports()
    assert imports and imports[0] == "./style.css", (
        f"o primeiro import do web/src-v3/main.js tem de ser o style.css: {imports}")
    assert imports.index("./estilo.css") < imports.index("./App.vue"), (
        f"o estilo.css tem de carregar antes de qualquer componente: {imports}")
