"""Quais processos têm conexão TCP ESTABELECIDA agora -- a queda sem imagem.

O QUE FOI MEDIDO (13/12/2026, 11 clientes em jogo, `GetExtendedTcpTable`):
cada `client.exe` em sessão mantém UMA conexão ESTABLISHED com o servidor do
jogo (porta 9099). No login ele passa por 8888 e 8885 antes da 9099, e no
corte forçado da conta15 (`SetTcpEntry` DELETE_TCB) a linha sumiu da tabela
47 ms depois, enquanto o aviso "Connection interrupted" levou 1,8 s para ser
visto na tela. Entrar em cave da BC não mexeu na conexão.

O critério é "o PID não tem NENHUMA linha ESTABLISHED", e não "não tem a
9099": não depende de porta nem de servidor, e CLOSE_WAIT (o servidor fechou)
já conta como fechada. IPv4 e IPv6, porque o PC de um testador pode sair
por IPv6 -- só IPv4 faria esse cliente parecer sempre caído.

O QUE ISTO NÃO VÊ: cabo puxado ou Wi-Fi caído. Nesse caso o Windows mantém a
linha ESTABLISHED até a retransmissão desistir, e quem percebe primeiro é o
aviso na tela -- por isso ele continua como reserva no vigia.

Não precisa de administrador para ler. Sobre o Windows, não sobre o jogo: por
isso mora no `core/`. Quem usa: `bot/sentinela.py`.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as w

_AF_INET, _AF_INET6 = 2, 23
_TCP_TABLE_OWNER_PID_ALL = 5
_ESTABLISHED = 5
_ERROR_INSUFFICIENT_BUFFER = 122
# Folga para a tabela que cresce entre a pergunta do tamanho e a leitura.
_FOLGA_DA_TABELA = 4096


class _Linha4(ctypes.Structure):
    _fields_ = [("state", w.DWORD), ("la", w.DWORD), ("lp", w.DWORD),
                ("ra", w.DWORD), ("rp", w.DWORD), ("pid", w.DWORD)]


class _Linha6(ctypes.Structure):
    _fields_ = [("la", ctypes.c_ubyte * 16), ("ls", w.DWORD), ("lp", w.DWORD),
                ("ra", ctypes.c_ubyte * 16), ("rs", w.DWORD), ("rp", w.DWORD),
                ("state", w.DWORD), ("pid", w.DWORD)]


def _estabelecidos(familia: int, linha) -> set[int] | None:
    funcao = ctypes.windll.iphlpapi.GetExtendedTcpTable
    for _ in range(3):
        tamanho = w.DWORD(0)
        funcao(None, ctypes.byref(tamanho), False, familia,
               _TCP_TABLE_OWNER_PID_ALL, 0)
        tamanho = w.DWORD(tamanho.value + _FOLGA_DA_TABELA)
        bruto = ctypes.create_string_buffer(tamanho.value)
        rc = funcao(bruto, ctypes.byref(tamanho), False, familia,
                    _TCP_TABLE_OWNER_PID_ALL, 0)
        if rc == _ERROR_INSUFFICIENT_BUFFER:
            continue
        if rc != 0:
            return None
        n = w.DWORD.from_buffer(bruto).value
        tabela = (linha * n).from_buffer(bruto, ctypes.sizeof(w.DWORD))
        return {r.pid for r in tabela if r.state == _ESTABLISHED}
    return None


def pids_conectados() -> set[int] | None:
    """Os PIDs com ao menos uma conexão TCP ESTABLISHED, ou `None` (não sei).

    `None` NÃO é "ninguém conectado": quem chama não derruba ninguém com ele.
    """
    v4 = _estabelecidos(_AF_INET, _Linha4)
    if v4 is None:
        return None
    return v4 | (_estabelecidos(_AF_INET6, _Linha6) or set())
