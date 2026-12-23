"""A COLETA DE PETS -- o Fix 1 do pet bug sem o vazamento de pets órfãos.

=========================================================================
O DEFEITO, MEDIDO EM 24/10/2026
=========================================================================

O Fix 1 NOPa `mov [edi+0x10A8], ecx` (0x9CFA0B): o dono nunca registra o id do
small pet. Só que é ESSE campo que o cliente lê para apagar o pet quando ele
sai da visão -- dois caminhos, os dois em `CGSSceneMgrClt`:

    0x9CFAF1  pet sai da visão:   if (dono+0x10A8) RemoveEntity(dono+0x10A8, 1)
    0x9D00DF  dono sai da visão:  if (dono+0x10A8) RemoveEntity(dono+0x10A8, 1)

Com o campo sempre 0, pet nenhum é apagado: fica na cena para sempre. Medido
nos 9 clientes, árvore de entidades em `[0x1144BEC]+0x164`:

    Igni001/002 (Stone, 41 h)   4847 / 4883   -- ~4600 pets, 3140 num ponto só
    APP no mesmo spot (30 h)    952 / 963     -- AMOGUS repetido 262x
    BC (troca de mapa)          59

e o cliente fica lento na mesma proporção (CPU num núcleo inteiro).

=========================================================================
A CORREÇÃO: o id vai para uma TABELA NOSSA, não para o personagem
=========================================================================

    0x9CFA0B (o Fix 1)  `call guardar`     -> tabela[dono.id] = pet.id
    0x9CFAF1 / 0x9D00DF `call buscar`      -> ULTIMO = tabela.tirar(dono.id)
    0x9CFB0A / 0x9D00FF `mov ecx,[ULTIMO]` -> o id que vai para RemoveEntity

O cliente volta a apagar o pet exatamente como no jogo original, e `+0x10A8`
continua ZERO para todo o resto -- `GetPet` (0x4578F0) e o religar do pet
(0x9D096E) seguem sem achar pet nenhum, que é o que o Fix 1 protege.

O QUE NÃO SE REDIRECIONOU, e por quê: 0x9D096E, "dono entrou na visão ->
SetMaster(pet, dono)". É VÍNCULO, não remoção -- redirecionar religaria o pet
ao dono, que é justamente o que o Fix 1 impede.

Custo: zero por quadro. Só os três eventos de pet passam pela tabela (2048
linhas, varredura linear de microssegundos). Tabela cheia: sobrescreve em
rodízio -- o pior caso é um pet não apagado, que é o comportamento de antes.

=========================================================================
A LIMPEZA -- para o que já vazou, e como rede de segurança
=========================================================================

Gancho na entrada de 0x00B35DC0 (Render3DEnvironment, uma vez por quadro, na
thread do jogo): o Python escreve uma lista de (id, dono) e o cave chama
`RemoveEntity(id, 1)` -- o mesmo caminho vanilla de "saiu da visão" -- depois
de revalidar DENTRO do jogo que o id existe, é CGameNpc e tem aquele dono. Sai
TODO pet de terceiro (cópias e o atual, que volta ao reentrar na visão; é só
visual, local) e as cópias do PRÓPRIO pet, nunca o atual (`eu+0x10A8`, gravado
pelo SetPet que o patch não toca).

AO VIVO, 24-25/10/2026: 16.640 pets removidos em 9 clientes (Igni003 3816 ->
165, Igni001 4847 -> 255), zero pulados, zero quedas, pet próprio preservado
nas 4 contas que têm. Nada vai para o servidor: o caminho não envia pacote.

Engenharia reversa completa: `docs/decisoes/pet-bug-engenharia-reversa.md`,
seção "A COLETA". DEPENDÊNCIA CRUZADA: as peças Win32 vêm de
`core/patch_do_cliente._Win32`, e `patch_do_cliente._patchar` usa
`reconhece_o_desvio` daqui para não chamar o Fix 1 desviado de RECUSADO.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as w
import struct
import threading
import time
from dataclasses import dataclass

from .memory import ADDR_ENTITY_SCAN_BASE, OFF_MAX_HP, PLAYER_BASE, Memory
from .patch_do_cliente import PAGE_EXECUTE_READWRITE, _Win32

# INTERRUPTOR: desligado, nenhum cliente novo recebe o desvio nem a limpeza. O
# que já foi escrito num cliente aberto fica até ele fechar.
COLETA_ATIVADA = True

# --- endereços do client.exe (sem ASLR) ---------------------------
SITIO_GUARDAR = 0x009CFA0B          # o Fix 1
SITIO_PET_SAI = 0x009CFAF1
SITIO_PET_SAI_ID = 0x009CFB0A
SITIO_DONO_SAI = 0x009D00DF
SITIO_DONO_SAI_ID = 0x009D00FF
GANCHO_DO_QUADRO = 0x00B35DC0
ORIGINAIS_DO_QUADRO = bytes.fromhex("6aff68b0b7e300")   # push -1 ; push 0xE3B7B0
LOOKUP_ENTIDADE = 0x0047D460        # mgr->Find(id, 0), thiscall, ret 8
REMOVE_ENTIDADE = 0x009D0030        # cena->RemoveEntity(id, flag), ret 8
P_GERENTE = 0x01144BEC
P_CENA = 0x0113FC14
VT_CENA = 0x00ED8FA4                # CGSSceneMgrClt
VT_NPC = 0x00E9FE44                 # CGameNpc -- o small pet é um
OFF_DONO_DO_PET = 0xFAC             # gravado por SetMaster (0x6552D0)
OFF_PET_DO_DONO = 0x10A8
OFF_TAMANHO_DA_ARVORE = 0x164       # std::map de entidades em gerente+0x158
HP_DE_PET = 243                     # a barra de todo small pet medido

NOPS_DO_FIX_1 = b"\x90" * 6
ORIGINAIS = {
    SITIO_PET_SAI: bytes.fromhex("83bfa810000000"),
    SITIO_PET_SAI_ID: bytes.fromhex("8b8fa8100000"),
    SITIO_DONO_SAI: bytes.fromhex("399ea8100000"),
    SITIO_DONO_SAI_ID: bytes.fromhex("8b8ea8100000"),
}

# --- o cave: um bloco por cliente, achado pela MARCA -------------------------
TAM_CAVE = 0x10000
C_LIMPEZA, C_GUARDAR, C_BUSCAR_EDI, C_BUSCAR_ESI = 0x000, 0x400, 0x500, 0x600
D_QUADROS, D_PEDIDO, D_REMOVIDOS, D_PULADOS = 0x1000, 0x1004, 0x1008, 0x100C
D_MARCA, D_ULTIMO, D_CURSOR = 0x1010, 0x1018, 0x101C
D_GUARDADOS, D_COLETADOS = 0x1020, 0x1024
D_LISTA, MAX_LISTA = 0x2000, 3072
D_TABELA, LINHAS_DA_TABELA = 0x8000, 2048          # potência de 2 (rodízio)
MARCA = b"PETCLEAN"

# --- a limpeza ----------------------------------------------------------------
LOTE = 150                 # pedidos por quadro: 150 x 25 lotes não engasgou
# CADÊNCIA, não espera: espalha as destruições (o jogo apaga 3-5 s depois do
# pedido), em vez de despejar 4800 no mesmo tique da cena.
CADENCIA_DOS_LOTES = 1.0
# Em segundo plano o cliente desenha ~2 quadros/s (medido 25/10/2026).
TETO_DO_LOTE = 10.0
TETO_DO_PRIMEIRO_QUADRO = 1.5
PASSO_DA_PERGUNTA = 0.05
SLOTS_DO_ARRAY = 16384

_TRAVA = threading.Lock()


@dataclass
class Resultado:
    instalou: bool = False
    ja_estava: bool = False
    removidos: int = 0
    erro: str | None = None

    @property
    def ok(self) -> bool:
        return self.erro is None

    def __str__(self) -> str:
        if self.erro:
            return self.erro
        if self.removidos:
            return f"{self.removidos} pet(s) removido(s)"
        return "coleta instalada agora" if self.instalou else "coleta já estava"


# ===========================================================================
# Montador mínimo (x86, 32 bits) -- rótulos em duas passadas
# ===========================================================================
_OP = {"jz": (b"\x0F\x84", 6), "jnz": (b"\x0F\x85", 6),
       "jmp": (b"\xE9", 5), "call": (b"\xE8", 5)}


def _rel32(distancia: int) -> bytes:
    """Deslocamento de salto: em 32 bits a conta dá a volta em 4 GB."""
    return struct.pack("<I", distancia & 0xFFFFFFFF)


def _montar(base: int, prog: list) -> bytes:
    """`prog`: bytes, rótulo (str) ou (op, alvo) com alvo absoluto ou rótulo."""
    rotulos, pos = {}, 0
    for it in prog:
        if isinstance(it, str):
            rotulos[it] = pos
        else:
            pos += _OP[it[0]][1] if isinstance(it, tuple) else len(it)
    out = b""
    for it in prog:
        if isinstance(it, str):
            continue
        if isinstance(it, tuple):
            op, tam = _OP[it[0]]
            alvo = it[1] if isinstance(it[1], int) else base + rotulos[it[1]]
            out += op + _rel32(alvo - (base + len(out) + tam))
        else:
            out += it
    return out


def _i(v: int) -> bytes:
    return struct.pack("<I", v)


def _codigo_limpeza(cave: int) -> bytes:
    """O cave do quadro: consome a lista de pedidos e volta para o jogo."""
    d = lambda off: _i(cave + off)  # noqa: E731
    return _montar(cave + C_LIMPEZA, [
        b"\x9C\x60", b"\xFF\x05" + d(D_QUADROS),
        b"\x8B\x3D" + d(D_PEDIDO), b"\x85\xFF", ("jz", "sai"),
        b"\xBE" + d(D_LISTA),
        "laco",
        b"\x8B\x0D" + _i(P_GERENTE), b"\x85\xC9", ("jz", "fim"),
        b"\x6A\x00\xFF\x36", ("call", LOOKUP_ENTIDADE),
        b"\x85\xC0", ("jz", "pula"),
        b"\x81\x38" + _i(VT_NPC), ("jnz", "pula"),
        b"\x8B\x56\x04", b"\x39\x90" + _i(OFF_DONO_DO_PET), ("jnz", "pula"),
        b"\x8B\x0D" + _i(P_CENA), b"\x85\xC9", ("jz", "fim"),
        b"\x81\x39" + _i(VT_CENA), ("jnz", "fim"),
        b"\x6A\x01\xFF\x36", ("call", REMOVE_ENTIDADE),
        b"\xFF\x05" + d(D_REMOVIDOS), ("jmp", "proximo"),
        "pula", b"\xFF\x05" + d(D_PULADOS),
        "proximo", b"\x83\xC6\x08\x4F", ("jnz", "laco"),
        "fim", b"\xC7\x05" + d(D_PEDIDO) + _i(0),
        "sai", b"\x61\x9D", ORIGINAIS_DO_QUADRO,
        ("jmp", GANCHO_DO_QUADRO + len(ORIGINAIS_DO_QUADRO)),
    ])


def _codigo_guardar(cave: int) -> bytes:
    """Chamado no Fix 1 (edi = dono, ecx = id do pet): tabela[dono.id] = pet."""
    d = lambda off: _i(cave + off)  # noqa: E731
    return _montar(cave + C_GUARDAR, [
        b"\x9C\x60", b"\x8B\x47\x08", b"\x85\xC0", ("jz", "fim"),
        b"\xBE" + d(D_TABELA), b"\xBA" + _i(LINHAS_DA_TABELA), b"\x33\xDB",
        "laco",
        b"\x39\x06", ("jz", "achou"),                 # a linha deste dono
        b"\x85\xDB", ("jnz", "prox"),
        b"\x83\x3E\x00", ("jnz", "prox"),
        b"\x8B\xDE",                                  # 1ª linha vazia
        "prox", b"\x83\xC6\x08\x4A", ("jnz", "laco"),
        b"\x85\xDB", ("jnz", "usa"),
        b"\x8B\x1D" + d(D_CURSOR), b"\x8D\x53\x01",   # cheia: rodízio
        b"\x89\x15" + d(D_CURSOR),
        b"\x81\xE3" + _i(LINHAS_DA_TABELA - 1), b"\xC1\xE3\x03",
        b"\x81\xC3" + d(D_TABELA),
        "usa", b"\x8B\xF3",
        "achou", b"\x89\x06", b"\x89\x4E\x04", b"\xFF\x05" + d(D_GUARDADOS),
        "fim", b"\x61\x9D\xC3",
    ])


def _codigo_buscar(cave: int, onde: int, dono: bytes) -> bytes:
    """ULTIMO = tabela.tirar(dono.id); devolve ZF como `cmp [dono+0x10A8], 0`."""
    d = lambda off: _i(cave + off)  # noqa: E731
    return _montar(cave + onde, [
        b"\x9C\x60", b"\xC7\x05" + d(D_ULTIMO) + _i(0),
        dono, b"\x85\xC0", ("jz", "fim"),             # mov eax, [reg+8]
        b"\xBE" + d(D_TABELA), b"\xBA" + _i(LINHAS_DA_TABELA),
        "laco", b"\x39\x06", ("jz", "achou"),
        b"\x83\xC6\x08\x4A", ("jnz", "laco"), ("jmp", "fim"),
        "achou", b"\x8B\x4E\x04", b"\x89\x0D" + d(D_ULTIMO),
        b"\xC7\x06" + _i(0), b"\xC7\x46\x04" + _i(0),
        b"\xFF\x05" + d(D_COLETADOS),
        "fim", b"\x61\x9D", b"\x83\x3D" + d(D_ULTIMO) + b"\x00", b"\xC3",
    ])


def _desvio(sitio: int, alvo: int, tamanho: int) -> bytes:
    return b"\xE8" + _rel32(alvo - (sitio + 5)) + b"\x90" * (tamanho - 5)


def _desvios(cave: int) -> dict[int, bytes]:
    """O que cada sítio passa a ter, com a coleta instalada."""
    ultimo = b"\x8B\x0D" + _i(cave + D_ULTIMO)       # mov ecx, [ULTIMO]
    return {
        SITIO_GUARDAR: _desvio(SITIO_GUARDAR, cave + C_GUARDAR, 6),
        SITIO_PET_SAI: _desvio(SITIO_PET_SAI, cave + C_BUSCAR_EDI, 7),
        SITIO_PET_SAI_ID: ultimo,
        SITIO_DONO_SAI: _desvio(SITIO_DONO_SAI, cave + C_BUSCAR_ESI, 6),
        SITIO_DONO_SAI_ID: ultimo,
    }


# ===========================================================================
# Win32: o que o `_Win32` do pet bug não tem
# ===========================================================================
class _Win32Coleta(_Win32):
    def __init__(self) -> None:
        super().__init__()
        k = ctypes.WinDLL("kernel32")   # privado: não retipar o compartilhado
        self._alocar = k.VirtualAllocEx
        self._alocar.restype = ctypes.c_void_p
        self._alocar.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t,
                                 w.DWORD, w.DWORD]
        self._abrir_thread = k.OpenThread
        self._abrir_thread.restype = w.HANDLE

        self._liberar = k.VirtualFreeEx
        self._liberar.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD]

    def alocar(self, handle: int, tamanho: int) -> int | None:
        return self._alocar(handle, None, tamanho, 0x3000, PAGE_EXECUTE_READWRITE)

    def liberar(self, handle: int, endereco: int) -> None:
        self._liberar(handle, endereco, 0, 0x8000)   # MEM_RELEASE

    def dword(self, handle: int, endereco: int) -> int | None:
        b = self.ler(handle, endereco, 4)
        return struct.unpack("<I", b)[0] if b and len(b) == 4 else None

    def threads(self, pid: int) -> list[int]:
        class _TE(ctypes.Structure):
            _fields_ = [("dwSize", w.DWORD), ("u", w.DWORD), ("tid", w.DWORD),
                        ("pid", w.DWORD), ("b", w.LONG), ("d", w.LONG),
                        ("f", w.DWORD)]
        snap = self.k32.CreateToolhelp32Snapshot(0x4, 0)
        if snap in (0, -1, 0xFFFFFFFF):
            return []
        try:
            te = _TE()
            te.dwSize = ctypes.sizeof(te)
            ids, ok = [], self.k32.Thread32First(snap, ctypes.byref(te))
            while ok:
                if te.pid == pid:
                    ids.append(te.tid)
                ok = self.k32.Thread32Next(snap, ctypes.byref(te))
            return ids
        finally:
            self.k32.CloseHandle(snap)

    def _gravar(self, handle: int, sitio: int, dados: bytes) -> bool:
        antiga = self.proteger(handle, sitio, len(dados), PAGE_EXECUTE_READWRITE)
        if antiga is None:
            return False
        try:
            return self.escrever(handle, sitio, dados)
        finally:
            self.proteger(handle, sitio, len(dados), antiga)
            self.k32.FlushInstructionCache(w.HANDLE(handle),
                                           ctypes.c_void_p(sitio), len(dados))

    def escrever_parado(self, handle: int, pid: int,
                        trocas: dict[int, tuple[bytes, bytes]]) -> str | None:
        """Suspende o processo e troca TODOS os sítios de uma vez, ou nenhum.

        `trocas`: sítio -> (esperado, novo). Recusa (devolve o motivo) se uma
        thread não parou, se algum byte não é o esperado, ou se alguma thread
        está NO MEIO de um sítio. Escrita que falha no meio desfaz as feitas.
        """
        hts = []
        try:
            ids = self.threads(pid)
            for tid in ids:
                ht = self._abrir_thread(0x0002 | 0x0008 | 0x0040, False, tid)
                if not ht:
                    return f"não abri a thread {tid}"
                hts.append(ht)
                if self.k32.Wow64SuspendThread(ht) in (-1, 0xFFFFFFFF):
                    hts.pop()
                    self.k32.CloseHandle(ht)
                    return f"não suspendi a thread {tid}"
            if not ids:
                return "não listei as threads do cliente"
            for ht in hts:
                ctx = (ctypes.c_ubyte * 0x2CC)()
                struct.pack_into("<I", ctx, 0, 0x00010001)   # WOW64_CONTEXT_CONTROL
                if not self.k32.Wow64GetThreadContext(ht, ctypes.byref(ctx)):
                    return "não li o contexto de uma thread"
                eip = struct.unpack_from("<I", ctx, 0xB8)[0]
                for sitio, (esperado, _) in trocas.items():
                    if sitio < eip < sitio + len(esperado):
                        return "thread no meio de um sítio"
            for sitio, (esperado, _) in trocas.items():
                atual = self.ler(handle, sitio, len(esperado))
                if atual != esperado:
                    return (f"0x{sitio:X} tem {atual.hex() if atual else '<nada>'}"
                            f", esperava {esperado.hex()}")
            feitas = []
            for sitio, (esperado, novo) in trocas.items():
                if not self._gravar(handle, sitio, novo):
                    for s, antigo in feitas:
                        self._gravar(handle, s, antigo)
                    return f"escrita recusada em 0x{sitio:X} (desfeitas as anteriores)"
                feitas.append((sitio, esperado))
            return None
        finally:
            for ht in hts:
                self.k32.ResumeThread(ht)
                self.k32.CloseHandle(ht)


# ===========================================================================
# Achar, criar e instalar
# ===========================================================================
def _cave_do_salto(j, handle: int, sitio: int, opcode: int) -> int | None:
    """O cave para onde aponta o salto/chamada em `sitio`, se for nosso."""
    b = j.ler(handle, sitio, 5)
    if not b or len(b) != 5 or b[0] != opcode:
        return None
    alvo = (sitio + 5 + struct.unpack("<i", b[1:5])[0]) & 0xFFFFFFFF
    for inicio in (C_LIMPEZA, C_GUARDAR):
        cave = alvo - inicio
        if j.ler(handle, cave + D_MARCA, len(MARCA)) == MARCA:
            return cave
    return None


def reconhece_o_desvio(j, handle: int) -> bool:
    """Os CINCO sítios deste cliente estão desviados para a coleta?"""
    cave = _cave_do_salto(j, handle, SITIO_GUARDAR, 0xE8)
    return cave is not None and all(
        j.ler(handle, s, len(b)) == b for s, b in _desvios(cave).items())


def _cave_existente(j, handle: int) -> int | None:
    return (_cave_do_salto(j, handle, SITIO_GUARDAR, 0xE8)
            or _cave_do_salto(j, handle, GANCHO_DO_QUADRO, 0xE9))


def _cave(j, handle: int) -> tuple[int | None, bool]:
    """(cave, é_novo): o que já existe, ou um novo com a MARCA."""
    cave = _cave_existente(j, handle)
    if cave:
        return cave, False
    cave = j.alocar(handle, TAM_CAVE)
    if not cave:
        return None, False
    if not j.escrever(handle, cave + D_MARCA, MARCA):
        j.liberar(handle, cave)
        return None, False
    return cave, True


# Uma trava POR CLIENTE: a limpeza de um segura a dele por minutos, e o login
# de outra conta (que instala a coleta) não pode esperar por isso.
_TRAVAS: dict[int, threading.Lock] = {}


def _trava(pid: int) -> threading.Lock:
    with _TRAVA:
        return _TRAVAS.setdefault(pid, threading.Lock())


def _abrir(pid: int, pecas):
    """(peças, handle) -- handle 0 se o PID não é mais um client.exe."""
    j = pecas if pecas is not None else _Win32Coleta()
    handle = j.abrir(pid)
    if handle and j.modulo(pid) is None:   # PID reciclado por outro programa
        j.fechar(handle)
        handle = 0
    return j, handle


def instalar(pid: int, log, pecas=None) -> Resultado:
    """Troca o NOP do Fix 1 pela coleta. Exige o Fix 1 aplicado. NUNCA LEVANTA."""
    if not COLETA_ATIVADA:
        return Resultado(erro="coleta DESLIGADA (coleta_de_pets.COLETA_ATIVADA)")
    try:
        with _trava(pid):
            j, handle = _abrir(pid, pecas)
            if not handle:
                return Resultado(erro=f"PID {pid}: sem permissão ou não é o client.exe")
            try:
                return _instalar(j, handle, pid, log)
            finally:
                j.fechar(handle)
    except Exception as exc:
        return Resultado(erro=f"coleta falhou: {exc!r}")


def _instalar(j, handle: int, pid: int, log) -> Resultado:
    if reconhece_o_desvio(j, handle):
        return Resultado(ja_estava=True)
    if j.ler(handle, SITIO_GUARDAR, 6) != NOPS_DO_FIX_1:
        return Resultado(erro="o Fix 1 não está aplicado (6 NOPs) neste cliente; "
                              "a coleta só entra no lugar dele")
    cave, novo = _cave(j, handle)
    if not cave:
        return Resultado(erro="não consegui alocar o cave")
    codigos = ((C_GUARDAR, _codigo_guardar(cave)),
               (C_BUSCAR_EDI, _codigo_buscar(cave, C_BUSCAR_EDI, b"\x8B\x47\x08")),
               (C_BUSCAR_ESI, _codigo_buscar(cave, C_BUSCAR_ESI, b"\x8B\x46\x08")))
    motivo = None
    if not all(j.escrever(handle, cave + onde, codigo) for onde, codigo in codigos):
        motivo = "não consegui escrever o cave"
    else:
        esperados = {**ORIGINAIS, SITIO_GUARDAR: NOPS_DO_FIX_1}
        trocas = {s: (esperados[s], b) for s, b in _desvios(cave).items()}
        motivo = _com_insistencia(lambda: j.escrever_parado(handle, pid, trocas))
    if motivo:
        if novo:
            j.liberar(handle, cave)   # nada aponta para ele: não vaza 64 KB
        return Resultado(erro=f"coleta NÃO instalada: {motivo}")
    log.info("COLETA DE PETS: Fix 1 desviado para a tabela em 0x%X.", cave)
    return Resultado(instalou=True)


def _com_insistencia(tentar, vezes: int = 20) -> str | None:
    """Repete enquanto o motivo for uma thread no meio de um sítio."""
    motivo = None
    for _ in range(vezes):
        motivo = tentar()
        if motivo != "thread no meio de um sítio":
            return motivo
        time.sleep(PASSO_DA_PERGUNTA)
    return motivo


def _esperar_mudar(ler, de, teto: float) -> bool:
    """Pergunta `ler()` até sair de `de`, ou o teto. True = mudou."""
    limite = time.time() + teto
    while ler() == de:
        if time.time() >= limite:
            return False
        time.sleep(PASSO_DA_PERGUNTA)
    return True


# ===========================================================================
# A limpeza
# ===========================================================================
def tamanho_da_arvore(memoria: Memory) -> int | None:
    """Quantas entidades o cliente tem carregadas. A métrica da faxina."""
    gerente = memoria.read_uint(P_GERENTE)
    return memoria.read_uint(gerente + OFF_TAMANHO_DA_ARVORE) if gerente else None


def candidatos(memoria: Memory) -> list[tuple[int, int]]:
    """(id, dono) de todo pet a remover: os de terceiros e as cópias do meu.

    O MEU PET ATUAL nunca entra. Sem saber qual é (`eu+0x10A8` zerado, ou ele
    não está entre os meus), nenhum pet meu entra.
    """
    eu = memoria.read_uint(PLAYER_BASE) or 0
    meu_id = memoria.read_uint(eu + 8) if eu else None
    if not meu_id:
        # Sem saber quem sou (carregando mapa), não sei qual pet é meu: nada.
        return []
    meu_pet = memoria.read_uint(eu + OFF_PET_DO_DONO) or 0
    lista, vistos, meus = [], set(), []
    for i in range(SLOTS_DO_ARRAY):
        obj = memoria.read_uint(ADDR_ENTITY_SCAN_BASE + 4 * i)
        if obj is None:
            break
        if not obj or obj in vistos or memoria.read_uint(obj) != VT_NPC:
            continue
        vistos.add(obj)
        dono = memoria.read_uint(obj + OFF_DONO_DO_PET) or 0
        pet = memoria.read_uint(obj + 8) or 0
        if not dono or not pet or memoria.read_int(obj + OFF_MAX_HP) != HP_DE_PET:
            continue
        (meus if dono == meu_id else lista).append((pet, dono))
    if meu_pet and any(p == meu_pet for p, _ in meus):
        lista += [(p, d) for p, d in meus if p != meu_pet]
    return list(dict.fromkeys(lista))


def _instalar_o_gancho_do_quadro(j, handle: int, pid: int, cave: int) -> str | None:
    if _cave_do_salto(j, handle, GANCHO_DO_QUADRO, 0xE9) == cave:
        return None
    if not j.escrever(handle, cave + C_LIMPEZA, _codigo_limpeza(cave)):
        return "não consegui escrever o cave do quadro"
    salto = b"\xE9" + _rel32(cave + C_LIMPEZA - (GANCHO_DO_QUADRO + 5))
    salto += b"\x90" * (len(ORIGINAIS_DO_QUADRO) - 5)
    return _com_insistencia(lambda: j.escrever_parado(
        handle, pid, {GANCHO_DO_QUADRO: (ORIGINAIS_DO_QUADRO, salto)}))


def limpar(pid: int, log, pecas=None) -> Resultado:
    """Remove os pets de `candidatos` pela thread do jogo. NUNCA LEVANTA."""
    if not COLETA_ATIVADA:
        return Resultado(erro="coleta DESLIGADA (coleta_de_pets.COLETA_ATIVADA)")
    try:
        memoria = Memory(pid)
        try:
            lista = candidatos(memoria)
        finally:
            memoria.close()
        if not lista:
            return Resultado()
        with _trava(pid):
            j, handle = _abrir(pid, pecas)
            if not handle:
                return Resultado(erro=f"PID {pid}: sem permissão ou não é o client.exe")
            try:
                return _pedir(j, handle, pid, lista, log)
            finally:
                j.fechar(handle)
    except Exception as exc:
        return Resultado(erro=f"limpeza falhou: {exc!r}")


def _pedir(j, handle: int, pid: int, lista, log) -> Resultado:
    cave, novo = _cave(j, handle)
    if not cave:
        return Resultado(erro="não consegui alocar o cave")
    motivo = _instalar_o_gancho_do_quadro(j, handle, pid, cave)
    if motivo:
        if novo:
            j.liberar(handle, cave)
        return Resultado(erro=f"gancho do quadro NÃO instalado: {motivo}")
    quadros = lambda: j.dword(handle, cave + D_QUADROS)  # noqa: E731
    if not _esperar_mudar(quadros, quadros(), TETO_DO_PRIMEIRO_QUADRO):
        return Resultado(erro="o cliente não está desenhando quadros "
                              "(minimizado?); limpeza adiada")
    pedido = lambda: j.dword(handle, cave + D_PEDIDO)  # noqa: E731
    antes = j.dword(handle, cave + D_REMOVIDOS) or 0
    for i in range(0, len(lista), LOTE):
        lote = lista[i:i + LOTE]
        if not (j.escrever(handle, cave + D_LISTA,
                           b"".join(struct.pack("<II", p, d) for p, d in lote))
                and j.escrever(handle, cave + D_PEDIDO, _i(len(lote)))):
            log.warning("LIMPEZA DE PETS: não consegui escrever o pedido; parei.")
            break
        if not _esperar_mudar(pedido, len(lote), TETO_DO_LOTE) or pedido() is None:
            log.warning("LIMPEZA DE PETS: lote não consumido em %.0fs; parei.",
                        TETO_DO_LOTE)
            break
        time.sleep(CADENCIA_DOS_LOTES)
    return Resultado(removidos=(j.dword(handle, cave + D_REMOVIDOS) or 0) - antes)


def estado(pid: int, pecas=None) -> dict[str, int] | None:
    """Os contadores do cave, para o conferidor. `None` = sem cave."""
    j, handle = _abrir(pid, pecas)
    if not handle:
        return None
    try:
        cave = _cave_existente(j, handle)
        if not cave:
            return None
        return {nome: j.dword(handle, cave + off) or 0 for nome, off in (
            ("guardados", D_GUARDADOS), ("coletados", D_COLETADOS),
            ("removidos_pela_limpeza", D_REMOVIDOS), ("quadros", D_QUADROS))}
    finally:
        j.fechar(handle)
