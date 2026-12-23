"""QUAIS `client.exe` ESTÃO ABERTOS, num retrato só do Windows.

Era `psutil.process_iter` + `num_threads()` de cada cliente. O `num_threads()`
do psutil no Windows lista o SISTEMA INTEIRO a cada chamada, segurando o GIL:
medido em 22/12/2026 (536 processos, 8 clientes), 0,17 s por consulta e 20% de
todo o tempo de Python do bot. No arranque, as contas pagavam isso em fila. O
Toolhelp devolve nome, PID e número de threads de todos numa chamada (~15 ms), e
o `ctypes` solta o GIL durante ela.

A ITERAÇÃO NÃO SOLTA O GIL (`PyDLL`), e é de propósito: cada `Process32Next`
leva microssegundos, mas soltando o GIL a thread voltava para o fim da fila uma
vez por processo. No arranque, com as contas disputando, a consulta ia de 15
para ~270 ms (medido no mesmo dia).

DEPENDÊNCIA CRUZADA: `bot/watchdog.client_pids` (e por ele o supervisor, os
vigias e as ferramentas), `web_app` e `tools/relancar_o_bot`. Só usa `ctypes`
de propósito: quem abre a janela e quem relança o bot importam isto sem
carregar cv2, numpy nem a automação.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes

TH32CS_SNAPPROCESS = 0x2
ERROR_NO_MORE_FILES = 18
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
NOME_DO_CLIENTE = "client.exe"


class _ProcessEntry32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
_k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
_itera = ctypes.PyDLL("kernel32", use_last_error=True)
_itera.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcessEntry32W)]
_itera.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcessEntry32W)]
_k32.CloseHandle.argtypes = [wintypes.HANDLE]


def client_pids() -> set[int]:
    """PIDs dos `client.exe` com ao menos uma thread.

    Sem threads não é cliente: é processo encerrado ou a cópia congelada de
    memória da limpeza (`core/vazamento_do_chat`), que o login tomaria por um
    cliente recém-aberto.

    Falha do Windows LEVANTA (`OSError`): conjunto vazio diria "todos os jogos
    fecharam", e isso derruba conta.
    """
    retrato = _k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if retrato in (None, INVALID_HANDLE_VALUE):
        raise ctypes.WinError(ctypes.get_last_error())
    achados: set[int] = set()
    try:
        entrada = _ProcessEntry32W(dwSize=ctypes.sizeof(_ProcessEntry32W))
        tem = _itera.Process32FirstW(retrato, ctypes.byref(entrada))
        if not tem:   # sempre existe processo: vazio aqui é erro
            raise ctypes.WinError(ctypes.get_last_error())
        while tem:
            if entrada.cntThreads and entrada.szExeFile.lower() == NOME_DO_CLIENTE:
                achados.add(entrada.th32ProcessID)
            tem = _itera.Process32NextW(retrato, ctypes.byref(entrada))
        if ctypes.get_last_error() != ERROR_NO_MORE_FILES:   # lista pela metade
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        _k32.CloseHandle(retrato)
    return achados
