"""A JANELA DO APP NO WINDOWS: arrasto e comportamento na barra de tarefas.

Saiu do `web_app.py` (19/10/2026), que estava no teto da catraca de linhas
(`tests/test_quality_gates_python.py`): o que é sobre a janela frameless e o
Windows, e não sobre a ponte com o frontend, mora aqui. O AppUserModelID
continua no `web_app.run()` -- um teste trava o lugar dele.
"""
from __future__ import annotations

import ctypes
import logging
import os
from ctypes import wintypes

import webview


def otimizar_o_webview2() -> None:
    """Flags do WebView2 que cortam o que o app não usa. Antes de `create_window`."""
    args_atuais = os.environ.get("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "")
    flags_otimizacao = (
        "--disable-features=Translate,OptimizationHints,MediaRouter "
        "--disable-background-networking "
        "--disable-component-update "
        "--disable-sync "
        "--renderer-process-limit=2"
    )
    if "renderer-process-limit" not in args_atuais:
        os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = (
            f"{args_atuais} {flags_otimizacao}".strip()
        )


def preparar_a_janela(janela) -> None:
    """Arrasto pelo `.titlebar` e minimizar pela barra de tarefas."""
    # O arrasto da janela frameless é 100% JS no pywebview/WebView2 — o CSS
    # `-webkit-app-region: drag` do frontend NÃO move a janela (ficou claro
    # quando easy_drag=False deixou o app sem área de arrasto nenhuma). O
    # seletor abaixo torna o `.titlebar` (barra "BlazesBot" + botões 🌙/—/✕) a
    # ÚNICA área arrastável; clicar em qualquer outro ponto do app não move a
    # janela.
    webview.settings["DRAG_REGION_SELECTOR"] = ".titlebar"
    janela.events.shown += lambda: permitir_minimizar_pela_barra()


def permitir_minimizar_pela_barra(titulo: str = "BlazesBot") -> None:
    """Clicar no ícone da barra de tarefas passa a MINIMIZAR a janela também.

    A janela é `frameless`, e o WinForms do pywebview a cria com
    `FormBorderStyle.None` -- estilo sem `WS_MINIMIZEBOX`. Sem ele o Windows não
    minimiza pelo clique na barra de tarefas: só restaura (usuário, 19/10/2026).
    Os dois bits não desenham nada numa janela sem `WS_CAPTION`; só devolvem o
    comportamento de janela comum. Falha tolerada: é conveniência.
    """
    ws_minimizebox, ws_sysmenu, gwl_style = 0x00020000, 0x00080000, -16
    swp_sem_mexer = 0x0001 | 0x0002 | 0x0004 | 0x0020  # NOSIZE|NOMOVE|NOZORDER|FRAMECHANGED
    user32 = ctypes.windll.user32
    user32.FindWindowW.restype = wintypes.HWND
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    try:
        hwnd = user32.FindWindowW(None, titulo)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not hwnd or pid.value != os.getpid():
            return
        estilo = user32.GetWindowLongW(hwnd, gwl_style)
        user32.SetWindowLongW(hwnd, gwl_style, estilo | ws_minimizebox | ws_sysmenu)
        user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, swp_sem_mexer)
    except Exception as exc:                       # pragma: no cover
        logging.getLogger("blazes").debug("Minimizar pela barra não aplicado: %s", exc)
