"""
O código x86 que o ClientGate põe dentro do client.exe (o "stub").

Porta BYTE A BYTE do `BuildCode` do ClientGate.cs (FaustoBot v2). Tem de ser
idêntico: os dois programas compartilham o bloco pelo marcador `MFXGat2`, e o
gate só reusa um bloco cujo código confere com o que esta função gera (bloco
com stub diferente é trocado -- escrever `mode = 1` num stub sem o ramo Lua
derrubaria o jogo).

Roda na thread do jogo, uma vez por quadro, no ponto do contador de quadros:
  pushad/pushfd
  [func] == 0            -> nada pedido: sai
  [mode] == 1            -> ramo Lua: confere personagem no jogo, guarda o topo
                            da pilha do Lua, luaL_loadbuffer + lua_pcall,
                            copia a mensagem de erro (até 255) e volta o topo
  senão                  -> empilha os argumentos, ECX = this, chama, guarda EAX
  zera [func], [status] = 1
  popfd/popad, instrução original coberta pelo jmp, volta para gatilho+5

Conferência: `python -m blazesbot.core.client_gate_stub`.
"""
# ruff: noqa: E702 -- uma instrução x86 por linha, como no BuildCode do C#
from __future__ import annotations

import struct

from .client_gate_patterns import (
    ARGC_OFF,
    ARGS_OFF,
    FUNC_OFF,
    LOCAL_USER_OFF,
    LUA_ERROR_OFF,
    LUA_LEN_OFF,
    LUA_NAME_OFF,
    LUA_STATE_OFF,
    LUA_TEXT_OFF,
    MARKER_OFF,
    MODE_OFF,
    PCALL_OFF,
    RESULT_OFF,
    STATUS_OFF,
    THIS_OFF,
)


def jmp_rel32(de: int, para: int) -> bytes:
    """`jmp para`, montado no endereço `de` (5 bytes)."""
    return b"\xE9" + struct.pack("<I", (para - (de + 5)) & 0xFFFFFFFF)


def build_code(b: int, trigger: int, original: bytes) -> bytes:
    """O stub montado para o bloco em `b`, voltando para `trigger + 5`."""
    c = bytearray()
    fixups: list[tuple[int, str]] = []
    labels: dict[str, int] = {}

    def u32(v: int) -> None:
        c.extend(struct.pack("<I", v & 0xFFFFFFFF))

    def jcc(op2: int, label: str) -> None:
        c.extend([0x0F, op2])
        fixups.append((len(c), label))
        u32(0)

    def jmp(label: str) -> None:
        c.append(0xE9)
        fixups.append((len(c), label))
        u32(0)

    def curto(op: int) -> int:
        """Salto curto para frente; devolve onde fica o deslocamento."""
        c.append(op)
        c.append(0)
        return len(c) - 1

    def aqui(at: int) -> None:
        c[at] = (len(c) - (at + 1)) & 0xFF

    c.append(0x60)                              # pushad
    c.append(0x9C)                              # pushfd
    c.append(0xA1); u32(b + FUNC_OFF)           # mov eax,[func]
    c.extend([0x85, 0xC0])                      # test eax,eax
    jcc(0x84, "done")                           # jz done
    c.extend([0x83, 0x3D]); u32(b + MODE_OFF); c.append(1)  # cmp dword [mode],1
    jcc(0x84, "lua")                            # je lua
    # modo normal
    c.extend([0x8B, 0xF4])                      # mov esi,esp
    c.extend([0x8B, 0x0D]); u32(b + ARGC_OFF)   # mov ecx,[argc]
    loop = len(c)
    c.extend([0x85, 0xC9])                      # test ecx,ecx
    jz_call = curto(0x74)                       # jz call
    c.extend([0xFF, 0x34, 0x8D]); u32(b + ARGS_OFF - 4)  # push dword [ecx*4 + args-4]
    c.append(0x49)                              # dec ecx
    c.append(0xEB); c.append((loop - (len(c) + 1)) & 0xFF)  # jmp loop
    aqui(jz_call)
    c.extend([0x8B, 0x0D]); u32(b + THIS_OFF)   # mov ecx,[this]
    c.extend([0xFF, 0xD0])                      # call eax
    c.extend([0x8B, 0xE6])                      # mov esp,esi
    c.append(0xA3); u32(b + RESULT_OFF)         # mov [result],eax
    jmp("finish")
    # modo Lua
    labels["lua"] = len(c)
    c.append(0xB8); u32(0xFFFFFFFF)             # mov eax,-1 (personagem fora do jogo)
    c.extend([0x8B, 0x0D]); u32(b + LOCAL_USER_OFF)  # mov ecx,[localUser global]
    c.extend([0x85, 0xC9])                      # test ecx,ecx
    jz_no_check = curto(0x74)                   # jz nocheck (sem global: não confere)
    c.extend([0x8B, 0x09])                      # mov ecx,[ecx]
    c.extend([0x85, 0xC9])                      # test ecx,ecx
    jcc(0x84, "luaResult")                      # jz luaResult (eax = -1)
    aqui(jz_no_check)
    c.extend([0x8B, 0x35]); u32(b + LUA_STATE_OFF)   # mov esi,[L]
    c.extend([0x8B, 0x7E, 0x08])                # mov edi,[esi+8] (topo da pilha)
    c.extend([0xFF, 0x35]); u32(b + LUA_NAME_OFF)    # push [nome]
    c.extend([0xFF, 0x35]); u32(b + LUA_LEN_OFF)     # push [tamanho]
    c.extend([0xFF, 0x35]); u32(b + LUA_TEXT_OFF)    # push [texto]
    c.append(0x56)                              # push esi
    c.extend([0xFF, 0x15]); u32(b + FUNC_OFF)   # call [func] (luaL_loadbuffer)
    c.extend([0x83, 0xC4, 0x10])                # add esp,0x10
    c.extend([0x85, 0xC0])                      # test eax,eax
    jcc(0x85, "luaErr")                         # jnz luaErr
    c.extend([0x6A, 0x00, 0x6A, 0x00, 0x6A, 0x00])   # push 0; push 0; push 0
    c.append(0x56)                              # push esi
    c.extend([0xFF, 0x15]); u32(b + PCALL_OFF)  # call [pcall]
    c.extend([0x83, 0xC4, 0x10])                # add esp,0x10
    c.extend([0x85, 0xC0])                      # test eax,eax
    jcc(0x84, "luaTop")                         # jz luaTop
    # erro: a mensagem (string no topo da pilha) vai para o bloco, até 255
    labels["luaErr"] = len(c)
    c.append(0x50)                              # push eax
    c.extend([0x8B, 0x56, 0x08])                # mov edx,[esi+8]
    c.extend([0x83, 0x7A, 0xF0, 0x04])          # cmp dword [edx-0x10],4 (string)
    jne_no_msg = curto(0x75)                    # jne noMsg
    c.extend([0x8B, 0x4A, 0xF8])                # mov ecx,[edx-8] (TString)
    c.extend([0x8B, 0x41, 0x0C])                # mov eax,[ecx+0xC] (tamanho)
    c.append(0x3D); u32(0xFF)                   # cmp eax,0xFF
    c.extend([0x76, 0x05])                      # jbe +5
    c.append(0xB8); u32(0xFF)                   # mov eax,0xFF
    c.extend([0x56, 0x57])                      # push esi; push edi
    c.extend([0x8D, 0x71, 0x10])                # lea esi,[ecx+0x10]
    c.append(0xBF); u32(b + LUA_ERROR_OFF)      # mov edi,erro
    c.extend([0x8B, 0xC8])                      # mov ecx,eax
    c.extend([0xFC, 0xF3, 0xA4])                # cld; rep movsb
    c.extend([0xC6, 0x07, 0x00])                # mov byte [edi],0
    c.extend([0x5F, 0x5E])                      # pop edi; pop esi
    aqui(jne_no_msg)
    c.append(0x58)                              # pop eax
    labels["luaTop"] = len(c)
    c.extend([0x89, 0x7E, 0x08])                # mov [esi+8],edi (volta o topo)
    labels["luaResult"] = len(c)
    c.append(0xA3); u32(b + RESULT_OFF)         # mov [result],eax
    labels["finish"] = len(c)
    c.extend([0xC7, 0x05]); u32(b + FUNC_OFF); u32(0)    # mov dword [func],0
    c.extend([0xC7, 0x05]); u32(b + STATUS_OFF); u32(1)  # mov dword [status],1
    labels["done"] = len(c)
    c.append(0x9D)                              # popfd
    c.append(0x61)                              # popad
    c.extend(original)                          # mov eax,[x] (a instrução que o jmp cobriu)
    c.append(0xE9); u32(trigger + 5 - (b + len(c) + 4))  # jmp trigger+5

    for at, label in fixups:
        c[at:at + 4] = struct.pack("<i", labels[label] - (at + 4))
    return bytes(c)


def _conferir() -> None:
    """Monta e desmonta o stub: nenhum byte inválido, todo salto cai em instrução."""
    b, trigger = 0x014F0000, 0x00B2822F
    original = b"\xA1\x44\x33\x22\x11"
    code = build_code(b, trigger, original)
    assert len(code) <= MARKER_OFF, f"gate code too big: {len(code)}"
    assert code[-10:-5] == original
    assert code[-5:] == jmp_rel32(b + len(code) - 5, trigger + 5)
    assert build_code(b, trigger, original) == code
    try:
        import capstone
    except ImportError:
        print(f"stub: {len(code)} bytes (capstone ausente: sem desmontagem)")
        return
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    instrucoes = list(md.disasm(code, b))
    assert sum(i.size for i in instrucoes) == len(code), "byte inválido no stub"
    inicios = {i.address for i in instrucoes}
    for i in instrucoes:
        if i.mnemonic.startswith("j") and i.op_str.startswith("0x"):
            alvo = int(i.op_str, 16)
            assert alvo in inicios or alvo == trigger + 5, f"salto solto: {i}"
        print(f"{i.address - b:03X}  {i.mnemonic} {i.op_str}")
    print(f"stub: {len(code)} bytes, {len(instrucoes)} instruções, saltos conferidos")


if __name__ == "__main__":
    _conferir()
