"""RECICLAGEM DO CHAT -- o vazamento de memória por pedido de entrada recusado.

=========================================================================
O VAZAMENTO (medido em 15/11/2026, conta02, HH)
=========================================================================

Cada `RequestIntoEctype` recusado ("Scenario just reached maximum amount
limit") chega como mensagem de sistema e deixa VIVOS ~2,15
`ui::EvUiRichText::SItem` e ~1,06 `SLine` (histograma de vtables; sem pedido,
+0). Por isso o cliente (32 bits) crescia até fechar a ~2 GB.

O gerenciador de chat (`clt = [0x01148294]`, `mgr = clt + 0x144`) tem uma
"listbox" por página e uma PADRÃO em `[mgr + 0x20]`, que recebe toda linha. Cada
listbox `C` guarda as linhas numa lista L1 (cabeça `C+0x38`, tamanho `C+0x3C`),
um pool de reaproveitamento L2 (`C+0x44`, `C+0x48`) e um byte "sujo" em
`C+0x4C`. Quando o byte está ligado, a próxima linha que chega (EndLine,
0x7D8A20) devolve as linhas da L1 ao pool e libera os SItem; depois o próprio
jogo apaga o byte. As listboxes das páginas são consumidas pela interface e
ficam com o byte ligado; a PADRÃO, ninguém consome: o byte fica em 0 e a L1
cresce para sempre (56.526 linhas na conta02; 363.577 numa sessão mais longa).

=========================================================================
O REMÉDIO
=========================================================================

Ligar o byte "sujo" da listbox padrão de tempos em tempos. É UM byte, gravado
com o jogo rodando; a reciclagem acontece dentro do próprio jogo, no thread
dele. Medido em 15/11/2026 (conta02): L1 56.531 -> 1 e L2 0 -> 56.530 na
linha seguinte; o cliente seguiu respondendo; o byte voltou a 0 sozinho.

Antes de gravar, confere-se que `[C+8]` é a vtable de `SLine` (0x00EB7700):
cliente de outra versão = recusa, sem gravar. Achado pela engenharia reversa
estática registrada em `docs/decisoes/clientgate-continuar-daqui.md`, seção 1.

DEPENDÊNCIA CRUZADA: `_Win32` vem de `core/patch_do_cliente.py`; quem chama é
o `Zelador` de `core/limpeza_de_timers.py`, que já roda um por sessão.
"""
from __future__ import annotations

import struct

from .patch_do_cliente import _Win32

# Interruptor: False = o chat volta a acumular (o vazamento original).
RECICLAR_O_CHAT = True
# Cadência em todas as funções (Zelador e aba Entrar em cave). Usuário,
# 07/12/2026: 1 min (o Zelador fazia a cada 5).
RECICLAR_O_CHAT_A_CADA = 60.0

ADDR_CLIENTE_DO_CHAT = 0x01148294
DESLOCAMENTO_DO_GERENCIADOR = 0x144
DESLOCAMENTO_DA_LISTBOX_PADRAO = 0x20
VTABLE_DA_SLINE = 0x00EB7700


def _u32(win: _Win32, h: int, endereco: int) -> int | None:
    b = win.ler(h, endereco, 4)
    return struct.unpack("<I", b)[0] if b and len(b) == 4 else None


def reciclar(pid: int, win: _Win32 | None = None) -> tuple[int | None, str]:
    """Liga o byte "sujo" da listbox padrão. Devolve (linhas na L1, o que fez)."""
    if not RECICLAR_O_CHAT:
        return None, "desligado (RECICLAR_O_CHAT)"
    win = win or _Win32()
    h = win.abrir(pid)
    if not h:
        return None, "não abriu o processo"
    try:
        clt = _u32(win, h, ADDR_CLIENTE_DO_CHAT)
        c = _u32(win, h, clt + DESLOCAMENTO_DO_GERENCIADOR + DESLOCAMENTO_DA_LISTBOX_PADRAO) \
            if clt else None
        if not c or _u32(win, h, c + 8) != VTABLE_DA_SLINE:
            return None, "a listbox padrão não confere (versão do cliente?)"
        linhas = _u32(win, h, c + 0x3C)
        sujo = win.ler(h, c + 0x4C, 1)
        if not sujo or sujo[0] or not linhas:
            return linhas, "nada a fazer"
        if not win.escrever(h, c + 0x4C, b"\x01"):
            return linhas, "a escrita falhou"
        return linhas, "reciclagem pedida"
    finally:
        win.fechar(h)
