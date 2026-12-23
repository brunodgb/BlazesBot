"""
Camada de memória do ClientGate: o handle do client.exe e a trava entre processos.

DEPENDÊNCIA CRUZADA (reuso, não cópia): as peças Win32 são as de
`coleta_de_pets._Win32Coleta` (que estende `patch_do_cliente._Win32`):
alocar/liberar, ler/escrever, módulo e a troca com as threads PARADAS
(`escrever_parado`). Mexer lá mexe aqui, na coleta de pets e no pet bug.
O que NÃO veio de lá, e por quê: `_Win32.abrir` pede PROCESS_ALL_ACCESS; o
gate abre com o mínimo (VM_OPERATION|VM_WRITE|VM_READ|QUERY_INFORMATION, igual
ao ClientGate.cs) e guarda o handle enquanto o cliente viver.

Até 13/11/2026 cada chamada abria o processo de novo pelo pymem
(`set_debug_privilege` + `open`): medido, ~2 handles vazados NO BOT por chamada
(299 -> 5.507 em ~2.600 chamadas). Na disputa da porta da HH são ~150
chamadas/s. Um handle por gate acaba com isso.
"""
from __future__ import annotations

import ctypes
import logging
from ctypes import wintypes as w

import psutil

from .client_gate_patterns import (
    BLOCK_SIZE,
    MARKER,
    MARKER_OFF,
    OLD_MARKER,
    PAGE_EXECUTE_READWRITE,
    PROCESS_QUERY_INFORMATION,
    PROCESS_VM_OPERATION,
    PROCESS_VM_READ,
    PROCESS_VM_WRITE,
    _u32,
)
from .coleta_de_pets import _com_insistencia, _Win32Coleta

# SÓ FALHA É LOGADA AQUI (12/11/2026). O sucesso saía a cada chamada, e na
# disputa da porta são 3 chamadas por tentativa: ~2.900 linhas por entrada e
# 503 MB de log no dia. Quem chama já registra o envio uma vez por run.
logger = logging.getLogger("blazes.client_gate")

DIREITOS = (PROCESS_VM_OPERATION | PROCESS_VM_WRITE | PROCESS_VM_READ
            | PROCESS_QUERY_INFORMATION)
STILL_ACTIVE = 259
WAIT_OBJECT_0, WAIT_ABANDONED = 0x00, 0x80

# Teto da espera pela trava entre processos. Tem de cobrir o pior comando de
# quem a segura: `interact` = 2 chamadas x (0,5 s de slot + 2 s de execução).
TETO_DA_TRAVA = 6.0

_k = ctypes.WinDLL("kernel32", use_last_error=True)   # privado: não retipar o compartilhado
_k.CreateMutexW.restype = w.HANDLE
_k.CreateMutexW.argtypes = [ctypes.c_void_p, w.BOOL, w.LPCWSTR]
_k.WaitForSingleObject.restype = w.DWORD
_k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
_k.ReleaseMutex.argtypes = [w.HANDLE]
_k.CloseHandle.argtypes = [w.HANDLE]
_k.OpenProcess.restype = w.HANDLE
_k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
_k.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]

MEM_COMMIT, MEM_PRIVATE = 0x1000, 0x20000


class _Regiao(ctypes.Structure):   # MEMORY_BASIC_INFORMATION (Python de 64 bits)
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", w.DWORD), ("PartitionId", w.WORD),
                ("RegionSize", ctypes.c_size_t), ("State", w.DWORD),
                ("Protect", w.DWORD), ("Type", w.DWORD)]


_k.VirtualQueryEx.restype = ctypes.c_size_t
_k.VirtualQueryEx.argtypes = [w.HANDLE, ctypes.c_void_p,
                              ctypes.POINTER(_Regiao), ctypes.c_size_t]


class Processo:
    """O client.exe de um PID: UM handle de direitos mínimos, aberto uma vez."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self._j = _Win32Coleta()
        self.handle = _k.OpenProcess(DIREITOS, False, pid) or 0
        if not self.handle:
            logger.warning("[pid %s] OpenProcess falhou (erro %s do Windows)",
                           pid, ctypes.get_last_error())

    def vivo(self) -> bool:
        """O handle é do processo ORIGINAL: PID reciclado aparece aqui como morto."""
        if not self.handle:
            return False
        codigo = w.DWORD(0)
        return bool(_k.GetExitCodeProcess(self.handle, ctypes.byref(codigo))
                    and codigo.value == STILL_ACTIVE)

    def fechar(self) -> None:
        if self.handle:
            _k.CloseHandle(self.handle)
            self.handle = 0

    # -- leitura/escrita ---------------------------------------------------

    def ler(self, endereco: int, tamanho: int) -> bytes | None:
        """Os `tamanho` bytes INTEIROS, ou None (leitura parcial não serve)."""
        dados = self._j.ler(self.handle, endereco, tamanho)
        return dados if dados is not None and len(dados) == tamanho else None

    def u32(self, endereco: int) -> int | None:
        return _u32(self.ler(endereco, 4))

    def escrever(self, endereco: int, dados: bytes) -> bool:
        return bool(self._j.escrever(self.handle, endereco, bytes(dados)))

    def alocar(self, tamanho: int) -> int:
        return self._j.alocar(self.handle, tamanho) or 0

    def liberar(self, endereco: int) -> None:
        """VirtualFreeEx(MEM_RELEASE) de um bloco que NADA mais mira."""
        self._j.liberar(self.handle, endereco)

    def e_bloco_de_gate(self, endereco: int) -> bool:
        """`endereco` é a BASE de uma alocação nossa: 4 KB privados RWX com o marcador.

        Conferido ANTES de todo VirtualFreeEx de endereço que veio de fora da
        chamada em curso (campo persistido no bloco, cache de outra sessão):
        MEM_RELEASE num endereço que o jogo já realocou derrubaria o cliente.
        """
        r = _Regiao()
        if not _k.VirtualQueryEx(self.handle, endereco, ctypes.byref(r), ctypes.sizeof(r)):
            return False
        return (r.BaseAddress == endereco and r.AllocationBase == endereco
                and r.RegionSize == BLOCK_SIZE and r.State == MEM_COMMIT
                and r.Type == MEM_PRIVATE and r.Protect == PAGE_EXECUTE_READWRITE
                and self.ler(endereco + MARKER_OFF, len(MARKER)) in (MARKER, OLD_MARKER))

    def modulo(self) -> tuple[int, int] | None:
        """(base, tamanho) do client.exe; None = este PID não é um cliente."""
        # O snapshot do Toolhelp falha de vez em quando (ERROR_BAD_LENGTH): 2 tentativas.
        return self._j.modulo(self.pid) or self._j.modulo(self.pid)

    def trocar_parado(self, sitio: int, esperado: bytes, novo: bytes) -> str | None:
        """Troca `esperado` por `novo` com TODAS as threads do jogo suspensas.

        Devolve None ou o motivo. Recusa se o sítio não tem o esperado (outro
        programa mexeu) e insiste enquanto houver thread no meio dos 5 bytes.
        """
        return _com_insistencia(lambda: self._j.escrever_parado(
            self.handle, self.pid, {sitio: (bytes(esperado), bytes(novo))}))

    def imagem(self, base: int) -> bytes | None:
        """A imagem do client.exe na memória (páginas ilegíveis ficam zeradas).

        Uma leitura só; se alguma página recusar, cai para blocos de 64 KB e,
        dentro do bloco recusado, página a página (como o ReadImage do C#).
        """
        pe = self.u32(base + 0x3C)
        tamanho = self.u32(base + pe + 0x50) if pe is not None else None
        if not tamanho or tamanho > 0x4000000:
            return None
        inteira = self.ler(base, tamanho)
        if inteira is not None:
            return inteira
        imagem = bytearray(tamanho)
        for off in range(0, tamanho, 0x10000):
            n = min(0x10000, tamanho - off)
            parte = self.ler(base + off, n)
            if parte is not None:
                imagem[off:off + n] = parte
                continue
            for p in range(off, off + n, 0x1000):
                pagina = self.ler(base + p, min(0x1000, off + n - p))
                if pagina is not None:
                    imagem[p:p + len(pagina)] = pagina
        return bytes(imagem)

    def caminho_do_exe(self) -> str | None:
        try:
            return psutil.Process(self.pid).exe()
        except (psutil.Error, OSError):
            return None


class TravaEntreProcessos:
    """Mutex NOMEADO por PID do cliente: bot e sonda dividem o mesmo bloco.

    O bloco tem UM slot de pedido. Dois processos escrevendo nele ao mesmo
    tempo trocam argumento de um com função do outro. `with trava as pegou`:
    `pegou` False = outro processo segurou além do teto (o chamador desiste).
    Sem conseguir criar o mutex segue SEM ele (bot mudo é pior), avisando uma vez.
    """

    def __init__(self, pid: int) -> None:
        self._h = _k.CreateMutexW(None, False, f"Local\\BlazesBot.ClientGate.{pid}")
        if not self._h:
            logger.warning("[pid %s] trava entre processos indisponível (erro %s)",
                           pid, ctypes.get_last_error())

    def __enter__(self) -> bool:
        if not self._h:
            self._pegou = False
            return True
        resposta = _k.WaitForSingleObject(self._h, int(TETO_DA_TRAVA * 1000))
        # ABANDONED = o dono morreu segurando: a trava é nossa do mesmo jeito.
        self._pegou = resposta in (WAIT_OBJECT_0, WAIT_ABANDONED)
        return self._pegou

    def __exit__(self, *exc) -> None:
        if self._pegou:
            _k.ReleaseMutex(self._h)

    def fechar(self) -> None:
        if self._h:
            _k.CloseHandle(self._h)
            self._h = 0


def raaski_aberto() -> bool:
    """RaaskiBot rodando? Na dúvida, SIM: não se mexe no desvio de um bot vivo."""
    try:
        return any((p.info["name"] or "").lower() == "raaskibot.exe"
                   for p in psutil.process_iter(["name"]))
    except Exception:
        return True
