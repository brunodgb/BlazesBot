"""
Padrões de byte do client.exe (curinga = -1), layout do bloco e a RESOLUÇÃO
das assinaturas (`resolver`): tudo que o ClientGate precisa saber do binário.

`resolver` é pura (recebe a imagem lida e devolve endereços ou o motivo da
recusa): nada é injetado sem que a assinatura case UMA vez nesta versão do
cliente e o endereço resolvido caia dentro da imagem.
"""
from __future__ import annotations

import re
import struct

# ---------------------------------------------------------------------------
# Constantes do client.exe (32 bits, base fixa 0x00400000)
# ---------------------------------------------------------------------------

IMAGE_BASE = 0x00400000
BLOCK_SIZE = 0x1000
MARKER = b"MFXGat2"
OLD_MARKER = b"MFXGate"
RAASKI_MARKER = b"RaaskiGate"
MAX_ARGS = 8

# Layout do bloco alocado no processo do cliente (igual ao ClientGate.cs do
# FaustoBot v2: os dois programas reconhecem e reusam o bloco um do outro).
MARKER_OFF = 0x100
ORIGINAL_OFF = 0x108
FUNC_OFF = 0x110        # escrito por ÚLTIMO: é o gatilho do pedido (0 = livre)
THIS_OFF = 0x114
RESULT_OFF = 0x118
ARGC_OFF = 0x11C
STATUS_OFF = 0x130      # 2 = pedido pendente, 1 = executado
PCALL_OFF = 0x134       # modo Lua: lua_pcall
MODE_OFF = 0x138        # 0 = chamada normal, 1 = Lua
LUA_STATE_OFF = 0x140   # modo Lua: lua_State*
LUA_TEXT_OFF = 0x144    # modo Lua: ponteiro do texto
LUA_LEN_OFF = 0x148     # modo Lua: tamanho do texto
LUA_NAME_OFF = 0x14C    # modo Lua: ponteiro do nome do chunk
LOCAL_USER_OFF = 0x150  # modo Lua: endereço do global do personagem (0 = não confere)
ARGS_OFF = 0x160
SCRATCH_OFF = 0x180
CHUNK_NAME_OFF = 0x1F0
CHUNK_NAME = b"=MFX\0"
TEXT_OFF = 0x200
LUA_ERROR_OFF = 0xE00   # mensagem de erro do Lua (até 255 + NUL)
MAX_TEXT = LUA_ERROR_OFF - TEXT_OFF - 1
# Só nosso (o C# não usa esta faixa): endereço do bloco ANTIGO que este bloco
# substituiu e que ainda precisa de VirtualFreeEx. Persistido no próprio bloco
# para sobreviver à queda do bot entre a troca do desvio e a liberação.
ORFAO_OFF = 0xFF0

PAGE_EXECUTE_READWRITE = 0x40
PROCESS_VM_OPERATION = 0x0008
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400

# ---------------------------------------------------------------------------
# Padrões de byte do client.exe (curinga = -1)
# ---------------------------------------------------------------------------

GAME_CLIENT_PATTERN = [
    0x8B, 0x76, 0x08, 0x83, 0xEC, 0x08, 0x8B, 0xC4, 0x89, 0x64, 0x24, -1,
    0x68, -1, -1, -1, -1, 0x6A, 0x00, 0xC6, 0x00, 0x64, 0x89, 0x70, 0x04,
    0xE8, -1, -1, -1, -1, 0x8B, 0xC8, 0xE8, -1, -1, -1, -1, 0x8B, 0xC8, 0xE8,
]
SEND_HTTP_PATTERN = [
    0x85, 0xC0, 0x74, 0x11, 0x8D, 0x44, 0x24, 0x0C, 0x50, 0xE8, -1, -1, -1, -1,
    0x8B, 0xC8, 0xE8, -1, -1, -1, -1, 0x8B, 0x8C, 0x24,
]
TRIGGER_PATTERN = [
    0xA1, -1, -1, -1, -1, 0x83, 0xC0, 0x01, -1, -1, -1, -1, -1,
    0x25, 0x07, 0x00, 0x00, 0x80,
]
TRIGGER_HOOKED_PATTERN = [
    0xE9, -1, -1, -1, -1, 0x83, 0xC0, 0x01, -1, -1, -1, -1, -1,
    0x25, 0x07, 0x00, 0x00, 0x80,
]
WORLD_SYSTEMS_PATTERN = [
    0x8B, 0x81, 0x40, 0x01, 0x00, 0x00, 0x8B, 0x00, 0x53, 0x55, 0x56, 0x57, 0x8D, 0xB9, 0x3C, 0x01, 0x00, 0x00,
]

# Padrões adicionais do FaustoBot (RaaskiBot v4.13)
LOCAL_USER_PATTERN = [
    0x83, 0xEC, 0x1C, 0x53, 0x56, 0x57, 0x8B, 0xD9, 0x33, 0xFF, 0xE8,
]
UI_SCRIPT_PATTERN = [
    0xA1, -1, -1, -1, -1, 0x8B, 0x48, 0x18, 0x51, 0x89, 0x35, -1, -1, -1, -1, 0xE8,
]
LUA_LOAD_BUFFER_PATTERN = [
    0x8B, 0x4C, 0x24, 0x24, 0x50, 0x51, 0x57, 0x56, 0xE8, -1, -1, -1, -1, 0x83, 0xC4, 0x2C, 0x85, 0xC0,
]
# Loot pelo jogo (campos +0x18/+0x1C/+0x20/+0x30/+0x40/+0xB4 do resolver do
# RaaskiBot v4.13, como no ClientGate.cs do FaustoBot). Conferidos em 15/11/2026:
# um achado cada no client.exe atual.
LOOT_OPEN_PATTERN = [
    0x8B, 0x4C, 0x24, 0x0C, 0x83, 0xEC, 0x08, 0x8B, 0xC4, 0x68, -1, -1, -1, -1, 0x6A, 0x00, 0xC6, 0x00, 0x64,
    0x89, 0x48, 0x04, 0xE8, -1, -1, -1, -1, 0x8B, 0xC8, 0xE8,
]
LOOT_TAKE_PATTERN = [
    0x8B, 0x4C, 0x24, 0x1C, 0x83, 0xEC, 0x08, 0x8B, 0xC4, 0xC6, 0x00, 0x64, 0x89, 0x68, 0x04, 0x83, 0xEC, 0x08,
    0x8B, 0xC4, 0x68, -1, -1, -1, -1, 0x6A, 0x00, 0xC6, 0x00, 0x64, 0x89, 0x48, 0x04, 0xE8, -1, -1, -1, -1,
    0x8B, 0xC8, 0xE8,
]
LOOT_CLOSE_PATTERN = [
    0xC7, 0x86, 0xF4, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x74, 0x1D, 0x83, 0xEC, 0x08, 0x8B, 0xC4, 0x68,
    -1, -1, -1, -1, 0x53, 0xC6, 0x00, 0x64, 0x89, 0x48, 0x04, 0xE8, -1, -1, -1, -1, 0x8B, 0xC8, 0xE8,
]
LOOT_BODY_PATTERN = [0x8B, 0x8D, 0xCC, 0x08, 0x00, 0x00, 0xE8, -1, -1, -1, -1, 0x8D, 0x8E, 0x30, 0x01, 0x00, 0x00]
LUA_PCALL_PATTERN = [
    0x83, 0xE8, 0x01, 0x50, 0x56, 0xE8, -1, -1, -1, -1, 0x33, 0xC9, 0x85, 0xC0, 0x0F, 0x94, 0xC1,
]
# Aceite do convite de time pelo jogo (ClientGate.cs do FaustoBot v2,
# `ResolveTeam`; RaaskiBot v4.13 FUN_00543438). A função de "concordar" é a
# que leva o evento `c2s_team_agree_invite` em +0x2B; o std::map dos convites
# pendentes está em +0xC dela. A lista de lembretes (o "!") mora no sistema
# "misc", no deslocamento lido do REMIND_LIST_PATTERN (+2) menos 8.
TEAM_AGREE_PATTERN = [
    0x83, 0xEC, 0x08, 0x56, 0x8D, 0x44, 0x24, 0x10, 0x8B, 0xF1, 0x50, 0xB9, -1, -1, -1, -1, 0xE8, -1, -1, -1, -1,
    0x8D, 0x44, 0x24, 0x10, 0x50, 0xC6, 0x44, 0x24, 0x08, 0x49,
]
REMIND_LIST_PATTERN = [0x8B, 0x80, 0x28, 0x01, 0x00, 0x00, 0x8B, 0x4C, 0x24, 0x2C, 0x64, 0x89, 0x0D]
# Depois do aceite o lembrete fica na lista e o "!" na tela: apagar o nó e
# avisar a interface (`RemindErase` + `FireRemind` do FaustoBot v2).
REMIND_ERASE_PATTERN = [0x8D, 0x46, 0x10, 0x50, 0x8B, 0xCB, 0xFF, 0xD2, 0x56, 0x57, 0x8D, 0x44, 0x24, 0x18, 0x50,
                        0x8B, 0xCF, 0xE8]
REMIND_FIRE_PATTERN = [
    0x3B, 0x41, 0x08, 0x7D, 0x25, 0x50, 0xE8, -1, -1, -1, -1, 0xE8, -1, -1, -1, -1, 0x8B, 0x10, 0x8B, 0xC8, 0x8B,
    0x42, 0x5C, 0x68, -1, -1, -1, -1, 0xFF, 0xD0, 0x8B, 0xC8, 0xE8,
]
# Disparo de ação (05/12/2026, do WBOT v2.100): os 156 eventos de ação do
# cliente saem por `gestor() -> [vt] -> dispara(evento, EvParam)`, todos com o
# MESMO gestor. O sítio que dispara "TargetSelf" entrega os três; o TAB é o
# mesmo disparo com "TargetNearestEnemy" e {'i', 1}. Medição: PONTEIROS §3.5.
ACTION_FIRE_PATTERN = [
    0xE8, -1, -1, -1, -1, 0x8B, 0x10, 0x8B, 0xC8, 0x8B, 0x42, -1, 0xFF, 0xD0,
    0x68, -1, -1, -1, -1, 0x8B, 0xC8, 0xE8,
]
# Envio de evento SEM EvParam (`ret 8`), 0x20 antes do `send_event`: o
# `c2s_team_leave` sai por ele. Os bytes conferem que é ele mesmo.
SEND0_PATTERN = [0x8B, 0x44, 0x24, 0x08, 0x8B, 0x54, 0x24, 0x04, 0x6A, 0x00, 0x50, 0x52, 0x51, 0xE8]
SEND0_ANTES_DO_SEND_EVENT = 0x20
RTTI_TEAM_CLIENT = ".?AVCSsjxTeamClient@@"
RTTI_TEAM_REMIND = (".?AV?$CStorageCallBack@VCGameSystemTeamClt@@$1?OnRemindTeamByInvite@1@QAEXAAV?$"
                    "CValueList@VCValueStdErr@aide@@@aide@@@Z@aide@@")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _u32(data: bytes | None, off: int = 0) -> int | None:
    if data is None or off < 0 or off + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, off)[0]


def _i32(data: bytes | None, off: int = 0) -> int | None:
    if data is None or off < 0 or off + 4 > len(data):
        return None
    return struct.unpack_from("<i", data, off)[0]


def _find_all(image: bytes, pattern: list[int]) -> list[int]:
    """Todas as ocorrências do padrão (inclusive sobrepostas).

    Vai pelo motor de regex (C): a varredura byte a byte em Python custava a
    maior parte do 1,34 s medido na instalação (13/11/2026).
    """
    expressao = re.compile(b"".join(
        b"." if b < 0 else re.escape(bytes([b & 0xFF])) for b in pattern), re.S)
    achados: list[int] = []
    # `search` a partir do achado + 1 (e não `finditer` com lookahead): acha os
    # sobrepostos e deixa o motor usar o prefixo literal do padrão.
    m = expressao.search(image)
    while m:
        achados.append(m.start())
        m = expressao.search(image, m.start() + 1)
    return achados


def _find(image: bytes, pattern: list[int]) -> int | None:
    """O padrão na imagem; só vale com exatamente 1 achado."""
    achados = _find_all(image, pattern)
    return achados[0] if len(achados) == 1 else None


def _global_do_getter(image: bytes, getter: int) -> int | None:
    """`mov eax,[global]; ret` (A1 xx xx xx xx C3) -> o endereço do global."""
    if getter < 0 or getter + 6 > len(image):
        return None
    if image[getter] != 0xA1 or image[getter + 5] != 0xC3:
        return None
    return _u32(image, getter + 1)


def _string_ref_object(image: bytes, base: int, text: str) -> int:
    """Endereço do objeto que referencia o texto (push texto; mov ecx, obj)."""
    needle = text.encode("ascii") + b"\0"
    from_ = 0
    while True:
        at = image.find(needle, from_)
        if at < 0:
            return 0
        va = base + at
        hit = _find(image, [0x68, *struct.pack("<I", va), 0xB9])
        if hit is not None:
            obj = _u32(image, hit + 6)
            if obj:
                return obj
        from_ = at + 1


def _rtti_vtable(image: bytes, base: int, nome: str) -> int:
    """Vtable da classe pelo RTTI (`RttiVtable` do FaustoBot): o TypeDescriptor
    único com o nome em +8, o CompleteObjectLocator que aponta para ele em +0xC
    (com +0 e +4 zerados) e a vtable logo depois do ponteiro para o locator.
    Só vale com UM achado; senão 0."""
    needle = nome.encode("ascii") + b"\0"
    at = image.find(needle)
    if at < 8 or image.find(needle, at + 1) >= 0:
        return 0
    td = struct.pack("<I", base + at - 8)
    vtables = []
    off = image.find(td)
    while off >= 0:
        if off % 4 == 0 and off >= 0xC and image[off - 0xC:off - 4] == bytes(8):
            col = struct.pack("<I", base + off - 0xC)
            p = image.find(col)
            while p >= 0:
                if p % 4 == 0:
                    vtables.append(base + p + 4)
                p = image.find(col, p + 1)
        off = image.find(td, off + 1)
    return vtables[0] if len(vtables) == 1 else 0


def _resolver_aceite_de_time(image: bytes, base: int, dentro) -> dict[str, int]:
    """Endereços do aceite pelo jogo; 0 no que faltar (o aceite fica desligado)."""
    agree = _string_ref_object(image, base, "c2s_team_agree_invite")
    r = {"team_agree": 0, "team_pending": 0}
    for h in _find_all(image, TEAM_AGREE_PATTERN):
        if agree and _u32(image, h + 0x2B) == agree:
            r["team_agree"] = dentro(base + h)
            r["team_pending"] = dentro(_u32(image, h + 0xC))
    m = _find(image, REMIND_LIST_PATTERN)
    lista = _u32(image, m + 2) if m is not None else None
    r["remind_list_off"] = lista - 8 if lista else 0
    r["vt_team_client"] = dentro(_rtti_vtable(image, base, RTTI_TEAM_CLIENT))
    r["vt_team_remind"] = dentro(_rtti_vtable(image, base, RTTI_TEAM_REMIND))
    e = _find(image, REMIND_ERASE_PATTERN)
    r["remind_erase"] = dentro(base + e + 0x16 + _i32(image, e + 0x12)) if e is not None else 0
    f = _find(image, REMIND_FIRE_PATTERN)
    r["ui_root"] = dentro(base + f + 0x10 + _i32(image, f + 0xC)) if f is not None else 0
    r["fire_event"] = dentro(base + f + 0x25 + _i32(image, f + 0x21)) if f is not None else 0
    r["remind_event"] = (_u32(image, f + 0x18) or 0) if f is not None else 0
    return r


def _resolver_time_e_acao(image: bytes, base: int, send_event: int,
                          dentro) -> dict[str, int]:
    """Sair do time, Pick Mode e o TAB pelo jogo; 0 no que faltar (o comando
    fica desligado e o bot segue pelo clique/tecla)."""
    r = {
        "ev_team_leave": dentro(_string_ref_object(image, base, "c2s_team_leave")),
        "ev_team_attrib": dentro(_string_ref_object(image, base, "c2s_team_set_attrib")),
        "ev_target_nearest": dentro(_string_ref_object(image, base, "TargetNearestEnemy")),
        "send_event0": 0, "action_manager": 0, "action_vt": 0, "action_fire": 0,
    }
    s0 = send_event - base - SEND0_ANTES_DO_SEND_EVENT
    if send_event and 0 <= s0 and all(
            b < 0 or image[s0 + k] == b for k, b in enumerate(SEND0_PATTERN)):
        r["send_event0"] = base + s0
    alvo = _string_ref_object(image, base, "TargetSelf")
    achados = {
        (dentro(base + h + 5 + _i32(image, h + 1)), image[h + 11],
         dentro(base + h + 0x1A + _i32(image, h + 0x16)))
        for h in _find_all(image, ACTION_FIRE_PATTERN)
        if alvo and _u32(image, h + 15) == alvo and h + 0x1A <= len(image)
    }
    if len(achados) == 1:   # mais de um jeito de disparar = não se escolhe
        r["action_manager"], r["action_vt"], r["action_fire"] = achados.pop()
    return r


def resolver(image: bytes, base: int) -> dict[str, int] | str:
    """Endereços do cliente a partir da imagem lida, ou o MOTIVO da recusa.

    Obrigatórios (sem eles não há gate): gameClient, sendGhttp e o gatilho.
    Opcionais (ficam 0 e só desligam o comando que dependia deles): Lua,
    WorldSystems, LocalUser, convite de time. Todo endereço de código ou de
    global tem de cair DENTRO da imagem; fora dela é assinatura que casou em
    lixo, e chamar isso derrubaria o jogo.
    """
    fim = base + len(image)

    def dentro(endereco: int | None) -> int:
        return endereco if endereco is not None and base <= endereco < fim else 0

    def destino(m: int | None, rel_em: int, proxima: int) -> int:
        """Alvo de um `call rel32`: base + m + proxima + rel."""
        rel = _i32(image, m + rel_em) if m is not None else None
        return dentro(base + m + proxima + rel) if rel is not None else 0

    m1 = _find(image, GAME_CLIENT_PATTERN)
    if m1 is None:
        return "gameClient not found in this client"
    getter = m1 + 0x1E + (_i32(image, m1 + 0x1A) or 0)
    gc_global = dentro(_global_do_getter(image, getter))
    r = {
        "game_client_getter": base + getter,
        "game_client_global": gc_global,
        "ev_interactive": dentro(_u32(image, m1 + 0xD)),
        "event_dispatcher": destino(m1, 0x21, 0x25),
        "send_event": destino(m1, 0x28, 0x2C),
        "send_ghttp": destino(_find(image, SEND_HTTP_PATTERN), 0x11, 0x15),
    }
    if not (gc_global and r["event_dispatcher"] and r["send_event"]):
        return "gameClient not found in this client"
    if not r["send_ghttp"]:
        return "sendGhttp not found in this client"

    # WorldSystems (lista de sistemas do mundo: team, misc, skill, etc.)
    ws = _find(image, WORLD_SYSTEMS_PATTERN)
    r["world_systems"] = (_u32(image, ws + 0xE) or 0) if ws is not None else 0

    # Lua da interface: sem ele só não roda Lua (o resto funciona)
    r["lua_load_buffer"] = destino(_find(image, LUA_LOAD_BUFFER_PATTERN), 9, 0xD)
    r["lua_pcall"] = destino(_find(image, LUA_PCALL_PATTERN), 6, 0xA)
    m5 = _find(image, UI_SCRIPT_PATTERN)
    r["ui_script"] = dentro(_u32(image, m5 + 1)) if m5 is not None else 0
    # LocalUser: o `call` no fim do padrão vai para um getter `mov eax,[g]; ret`;
    # o que interessa é o ENDEREÇO do global (o stub lê [g] para saber se o
    # personagem está no jogo). Até 13/11/2026 lia-se 4 bytes do meio do getter.
    m6 = _find(image, LOCAL_USER_PATTERN)
    r["local_user"] = 0
    if m6 is not None:
        lu = m6 + 0xF + (_i32(image, m6 + 0xB) or 0)
        r["local_user"] = dentro(_global_do_getter(image, lu))

    # Loot pelo jogo: opcional, como o Lua (sem ele o catador segue pelos cliques).
    m = _find(image, LOOT_OPEN_PATTERN)
    r["ev_loot_open"] = dentro(_u32(image, m + 0xA)) if m is not None else 0
    r["loot_dispatcher"] = destino(m, 0x17, 0x1B)
    m = _find(image, LOOT_TAKE_PATTERN)
    r["ev_loot_take"] = dentro(_u32(image, m + 0x15)) if m is not None else 0
    r["send_event2"] = destino(m, 0x29, 0x2D)
    m = _find(image, LOOT_CLOSE_PATTERN)
    r["ev_loot_close"] = dentro(_u32(image, m + 0x12)) if m is not None else 0
    m = _find(image, LOOT_BODY_PATTERN)
    r["loot_body_off"] = (_u32(image, m + 2) or 0) if m is not None else 0

    r["ev_team_invite"] = dentro(
        _string_ref_object(image, base, "c2s_team_invite_by_name"))
    r.update(_resolver_aceite_de_time(image, base, dentro))
    r.update(_resolver_time_e_acao(image, base, r["send_event"], dentro))

    t = _find(image, TRIGGER_PATTERN)
    if t is not None:
        r["trigger"], r["hooked"] = t, 0
        return r
    th = _find(image, TRIGGER_HOOKED_PATTERN)
    if th is None:
        return "trigger point not found in this client"
    r["trigger"], r["hooked"] = th, 1
    return r
