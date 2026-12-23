"""UM BLAZESBOT POR PASTA: abrir de novo avisa o aberto, não abre outro.

MEDIDO em 29/09/2026. Com um bot aberto desde a meia-noite, o usuário abriu o
`3-INICIAR-WEB.bat` de novo e a janela nova ficou BRANCA. O console mostrou o
porquê:

    [pywebview] WebView2 initialization failed with exception:
      (0x80010108) ... RPC_E_DISCONNECTED
      em CoreWebView2Environment.CreateCoreWebView2ControllerAsync

O segundo processo não teve WebView2 próprio: com o mesmo perfil, ele se liga
ao navegador do WebView2 do PRIMEIRO -- e a ligação caiu. E a janela branca nem
é o pior: os dois carregam a mesma `config.json` e os dois a GRAVAM ao fechar, o
segundo reinicia os arquivos de log do primeiro, e os dois poderiam dar
"Iniciar" nas mesmas contas.

Um mutex NOMEADO pela pasta do bot resolve os três: quem chega depois só avisa
o aberto e sai, antes de tocar em log, janela ou config. Por pasta, e não
global: outra cópia do bot em outra pasta é outro bot.

O AVISO NÃO TRAZ A JANELA PARA A FRENTE: roubar foco é proibido no projeto
inteiro (`tests/test_bot_fantasma.py`). Ela PISCA na barra de tarefas, que é o
sinal do Windows para "estou aqui" sem arrancar o usuário do que ele faz.

DEPENDÊNCIA CRUZADA: só biblioteca padrão, por isso mora no `core/`. Quem usa
hoje: `web_app._main` (o `.bat` e o `.exe` entram por ele). Travado por
`tests/test_instancia_unica.py`.
"""
from __future__ import annotations

import ctypes
import hashlib
from ctypes import wintypes
from pathlib import Path

_ERRO_JA_EXISTE = 183          # ERROR_ALREADY_EXISTS
_ERRO_ACESSO_NEGADO = 5        # ERROR_ACCESS_DENIED (o mutex é de outro contexto)
# FLASHW_ALL | FLASHW_TIMERNOFG: legenda e botão piscam até a janela vir para a
# frente pela mão do usuário.
_PISCAR_ATE_A_FRENTE = 0x3 | 0xC


def nome_do_mutex(raiz: Path) -> str:
    """O nome do mutex desta pasta do bot. O caminho do Windows não diferencia
    caixa, então a chave também não."""
    chave = hashlib.sha1(str(raiz).lower().encode("utf-8")).hexdigest()[:16]
    return f"Local\\BlazesBot-{chave}"


def tomar_a_instancia(nome: str) -> int | None:
    """Pega a vaga desta pasta: o handle do mutex, ou `None` se outro processo
    já a tem.

    Falha que não é "já existe" devolve 0 e o bot abre como sempre abriu: bot
    que não abre é pior que o defeito. O handle tem de ficar VIVO até o processo
    sair -- solto, o mutex some e a próxima abertura passaria.
    """
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    # Zerado ANTES: um 183 que sobrou de outra chamada na mesma thread daria um
    # falso "já existe" -- e o bot não abriria.
    ctypes.set_last_error(0)
    handle = kernel32.CreateMutexW(None, False, nome)
    erro = ctypes.get_last_error()
    if not handle:
        # Criado por um processo de outra integridade: existe, e é de outro.
        if erro == _ERRO_ACESSO_NEGADO:
            return None
        print(f"[aviso] não consegui conferir se o BlazesBot já está aberto (erro {erro}).")
        return 0
    if erro == _ERRO_JA_EXISTE:
        kernel32.CloseHandle(wintypes.HANDLE(handle))
        return None
    return handle


class _FLASHWINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]


def avisar_a_janela_aberta(titulo: str = "BlazesBot") -> bool:
    """Faz a janela já aberta piscar na barra de tarefas. `False` se não achou.

    Acha pelo TÍTULO, não pela pasta: com duas cópias do bot abertas, em pastas
    diferentes, pode piscar a da outra -- a mensagem do console continua certa,
    e o caso é raro. Casar pelo processo dono fica para quando acontecer.
    """
    user32 = ctypes.WinDLL("user32")
    user32.FindWindowW.restype = wintypes.HWND
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    hwnd = user32.FindWindowW(None, titulo)
    if not hwnd:
        return False
    info = _FLASHWINFO(ctypes.sizeof(_FLASHWINFO), hwnd, _PISCAR_ATE_A_FRENTE, 0, 0)
    user32.FlashWindowEx(ctypes.byref(info))
    return True
