"""LIMPEZA DOS TIMERS PARADOS -- o FPS que cai com o tempo de cliente aberto.

=========================================================================
O VAZAMENTO (medido no processo em 30/10/2026)
=========================================================================

A cada quadro o cliente percorre uma `std::list<SmartPtr<ev_base::EvProcess>>`
(método rva `0x6807E0`, chamado em rva `0x5F2B6D` com `this = dono + 0xC8`) e
chama `update` em cada processo vivo. O jogo "para" um `EvProcessTimer`
zerando o callback (`+0x44`, `vfunc[2]` = rva `0x67F310`) mas NÃO o termina:
com duração infinita (`+0x3C = 0xFFFFFFFF`) ele fica na lista para sempre.
Medido: 471 mil timers na conta01 depois de 2 dias, 99,99% parados; o quadro
saía a 22 fps. Cresce 0,3/s (conta parada) a 2,4/s (combate na HH).

=========================================================================
A LIMPEZA
=========================================================================

Marcar o timer como terminado (`+0x20 = 1`) faria o jogo removê-lo, mas a
remoção é `std::list::remove` (rva `0x67FFB0`), que varre a lista INTEIRA a
cada item: 471 mil de uma vez congelam o cliente. Reprovado.

O que se faz: com TODAS as threads do processo suspensas, a corrente vira
`sentinela -> vivos -> sentinela` (só os `next`/`prev` desses nós são
reescritos) e o tamanho `[this+8]` recebe o novo número. Os parados NÃO são
liberados: ficam órfãos e válidos (memória perdida, inofensiva), para um
iterador em andamento continuar andando em memória boa. Antes de gravar, com o
jogo pausado, tudo é revalidado; qualquer divergência aborta sem gravar.
Resultado medido na conta01: 22,4 -> 61,0 fps, pausa de 68 ms.

"Parado" exige TUDO: vtable do `EvProcessTimer`, callback 0, duração infinita,
sem sucessor (`+0x28`), não terminado, e a contagem do `__RefCounter` em 1 (só
a lista o segura -- ninguém mais vai tocar nele). Os `FOLGA_DOS_NOVOS` mais
novos ficam sempre: um timer recém-criado pode ganhar o callback um instante
depois de entrar na lista.

O PONTEIRO: `[ADDR_DONO]` é o dono da lista em todos os 10 clientes medidos
(e `[ADDR_DONO + 4]` repete o mesmo valor -- conferido como coerência).
O cliente não tem ASLR; ainda assim os bytes do método e da chamada são
conferidos antes de qualquer coisa: versão diferente = recusa, sem gravar.

DEPENDÊNCIA CRUZADA: `_Win32` (abrir, módulo, ler, escrever) vem de
`core/patch_do_cliente.py`, do pet bug. Aqui se acrescenta só a suspensão das
threads. O porquê completo: docs/decisoes/fps-do-cliente.md.
"""
from __future__ import annotations

import ctypes
import itertools
import struct
import threading
import time
from dataclasses import dataclass

from . import reciclagem_do_chat, vazamento_do_chat
from .patch_do_cliente import _Win32

LIMPEZA_ATIVADA = True

# Limpa quando a lista passa disto. Medido 30/10/2026: ~62 ns por item por
# quadro (471 mil = +29 ms); 10 mil = ~0,6 ms, e a HH com ~11 mil rodava a 62 fps.
ITENS_PARA_LIMPAR = 10_000
# De quanto em quanto tempo o supervisor pergunta o tamanho (só uma leitura).
INTERVALO_DA_CONFERENCIA = 300.0
FOLGA_DOS_NOVOS = 500
# Teto de nós lidos: acima disto a lista não é a que se conhece.
MAXIMO_DE_NOS = 3_000_000

ADDR_DONO = 0x117B2D8          # [ADDR_DONO] = dono; lista em dono + 0xC8
OFF_LISTA_NO_DONO = 0xC8
RVA_METODO = 0x6807E0
ASSINATURA_METODO = bytes.fromhex("6aff680871e30064a1000000005083ec2853555657")
RVA_CHAMADA = 0x5F2B66
ASSINATURA_CHAMADA = bytes.fromhex("518d8ec8000000e86edc0800")
RVA_VT_REFCOUNTER = 0xB1727C   # __RefCounter<SmartPtr<EvProcess>>
RVA_VT_TIMER = 0xB172D4        # ev_base::EvProcessTimer
INFINITO = 0xFFFFFFFF

TH32CS_SNAPTHREAD = 0x4
THREAD_SUSPEND_RESUME = 0x0002
THREAD_GET_CONTEXT = 0x0008
FALHA = 0xFFFFFFFF

_TRAVAS: dict[int, threading.Lock] = {}


class _THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
                ("th32ThreadID", ctypes.c_ulong), ("th32OwnerProcessID", ctypes.c_ulong),
                ("tpBasePri", ctypes.c_long), ("tpDeltaPri", ctypes.c_long),
                ("dwFlags", ctypes.c_ulong)]


class _Win32Timers(_Win32):
    def __init__(self) -> None:
        super().__init__()
        k = ctypes.WinDLL("kernel32")  # instância própria: tipar sem mexer na global
        self._snap = k.CreateToolhelp32Snapshot
        self._snap.restype = ctypes.c_void_p
        self._abrir_thread = k.OpenThread
        self._abrir_thread.restype = ctypes.c_void_p
        self._suspender = k.Wow64SuspendThread
        self._suspender.restype = ctypes.c_ulong
        self._suspender.argtypes = [ctypes.c_void_p]
        self._retomar = k.ResumeThread
        self._retomar.restype = ctypes.c_ulong
        self._retomar.argtypes = [ctypes.c_void_p]
        self._fechar_h = k.CloseHandle
        self._fechar_h.argtypes = [ctypes.c_void_p]
        self._t1, self._tn = k.Thread32First, k.Thread32Next

    def suspender_tudo(self, pid: int) -> list:
        """Suspende as threads do processo; devolve os handles suspensos."""
        snap = self._snap(TH32CS_SNAPTHREAD, 0)
        if not snap or snap == ctypes.c_void_p(-1).value:
            return []
        suspensas = []
        try:
            te = _THREADENTRY32()
            te.dwSize = ctypes.sizeof(te)
            ok = self._t1(ctypes.c_void_p(snap), ctypes.byref(te))
            while ok:
                if te.th32OwnerProcessID == pid:
                    # Com leitura de contexto se der: `corrente_de_timers` confere o EIP.
                    h = (self._abrir_thread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT,
                                            False, te.th32ThreadID)
                         or self._abrir_thread(THREAD_SUSPEND_RESUME, False, te.th32ThreadID))
                    if h and self._suspender(h) != FALHA:
                        suspensas.append(h)
                    elif h:
                        self._fechar_h(h)
                ok = self._tn(ctypes.c_void_p(snap), ctypes.byref(te))
        except BaseException:
            self.retomar(suspensas)   # nunca deixar o jogo congelado
            raise
        finally:
            self._fechar_h(ctypes.c_void_p(snap))
        return suspensas

    def retomar(self, handles: list) -> None:
        for h in handles:
            self._retomar(h)
            self._fechar_h(h)


@dataclass
class Resultado:
    tamanho: int = 0
    removidos: int = 0
    pausa_ms: float = 0.0
    erro: str | None = None
    simulados: int = 0     # parados achados numa SIMULAÇÃO (`gravar=False`)

    @property
    def ok(self) -> bool:
        return self.erro is None

    def __str__(self) -> str:
        if self.erro:
            return self.erro
        if self.simulados:
            return (f"SIMULAÇÃO: {self.simulados} de {self.tamanho} parado(s), nada "
                    f"gravado; jogo pausado {self.pausa_ms:.0f} ms")
        if not self.removidos:
            return f"lista com {self.tamanho} timer(s); nada a limpar"
        return (f"{self.removidos} timer(s) parado(s) desligado(s) da lista "
                f"({self.tamanho} -> {self.tamanho - self.removidos}), "
                f"jogo pausado {self.pausa_ms:.0f} ms")


def _u32(b: bytes, o: int = 0) -> int:
    return struct.unpack_from("<I", b, o)[0]


class _Leitor:
    def __init__(self, j, handle: int, base: int) -> None:
        self.j, self.h, self.base = j, handle, base

    def u32(self, endereco: int) -> int:
        b = self.j.ler(self.h, endereco, 4)
        if not b or len(b) < 4:
            raise OSError(f"leitura falhou em {endereco:#x}")
        return _u32(b)

    def bloco(self, endereco: int, n: int) -> bytes:
        b = self.j.ler(self.h, endereco, n)
        if not b or len(b) < n:
            raise OSError(f"leitura falhou em {endereco:#x}")
        return b

    def parado(self, no: int, *, pausado: bool = False) -> bool:
        """O nó guarda um `EvProcessTimer` parado que só a lista segura?

        `pausado`: aceita contagem 2. O laço do jogo faz AddRef no item que está
        processando (rva 0x680856) e a pausa costuma pegá-lo no meio -- medido
        30/10/2026 (aborto falso na Igni002). Fora dele ninguém segura um timer
        que na foto tinha contagem 1, então 2 com o jogo pausado é o iterador.
        """
        rc = self.u32(no + 0xC)
        rcb = self.bloco(rc, 12)
        if (_u32(rcb) != self.base + RVA_VT_REFCOUNTER
                or _u32(rcb, 4) not in ((1, 2) if pausado else (1,))):
            return False
        t = self.bloco(_u32(rcb, 8), 0x48)
        return (_u32(t) == self.base + RVA_VT_TIMER and _u32(t, 0x44) == 0
                and _u32(t, 0x3C) == INFINITO and _u32(t, 0x28) == 0 and t[0x20] == 0)


def _localizar(j, handle: int, base: int) -> tuple[_Leitor, int] | str:
    """(leitor, this) ou o motivo da recusa. Confere versão e ponteiro."""
    if j.ler(handle, base + RVA_METODO, len(ASSINATURA_METODO)) != ASSINATURA_METODO:
        return "assinatura do método da lista não confere (versão diferente do cliente?)"
    if j.ler(handle, base + RVA_CHAMADA, len(ASSINATURA_CHAMADA)) != ASSINATURA_CHAMADA:
        return "assinatura da chamada não confere (versão diferente do cliente?)"
    r = _Leitor(j, handle, base)
    dono = r.u32(ADDR_DONO)
    if not dono or r.u32(ADDR_DONO + 4) != dono:
        return "ponteiro do dono da lista vazio ou incoerente (cliente ainda carregando?)"
    return r, dono + OFF_LISTA_NO_DONO


def tamanho(pid: int, pecas=None) -> int | None:
    """Quantos processos a lista tem agora (só leitura), ou None."""
    j = pecas if pecas is not None else _Win32Timers()
    handle = j.abrir(pid)
    if not handle:
        return None
    try:
        mod = j.modulo(pid)
        if mod is None:
            return None
        achado = _localizar(j, handle, mod[0])
        if isinstance(achado, str):
            return None
        r, this = achado
        return r.u32(this + 8)
    except OSError:
        return None
    finally:
        j.fechar(handle)


def limpar(pid: int, *, gravar: bool = True, pecas=None) -> Resultado:
    """Desliga da lista os timers parados. NUNCA LEVANTA: devolve o motivo."""
    if not LIMPEZA_ATIVADA:
        return Resultado(erro="limpeza DESLIGADA (limpeza_de_timers.LIMPEZA_ATIVADA)")
    j = pecas if pecas is not None else _Win32Timers()
    with _TRAVAS.setdefault(pid, threading.Lock()):
        handle = j.abrir(pid)
        if not handle:
            return Resultado(erro=f"sem permissão para abrir o PID {pid} "
                                  "(o bot precisa rodar como administrador)")
        try:
            mod = j.modulo(pid)
            if mod is None:
                return Resultado(erro=f"não achei o client.exe no PID {pid}")
            achado = _localizar(j, handle, mod[0])
            if isinstance(achado, str):
                return Resultado(erro=achado)
            return _limpar(j, pid, *achado, gravar)
        except Exception as exc:
            return Resultado(erro=f"falhou: {exc}")
        finally:
            j.fechar(handle)


def _foto(r: _Leitor, sent: int) -> tuple[list[int], set[int]] | str:
    """Todos os nós em ordem e os parados, com o jogo rodando."""
    ordem: list[int] = []
    parados: set[int] = set()
    anterior, no = sent, r.u32(sent)
    while no != sent:
        if r.u32(no + 4) != anterior:
            return f"layout inesperado no nó {no:#x}"
        ordem.append(no)
        if r.parado(no):
            parados.add(no)
        anterior, no = no, r.u32(no)
        if len(ordem) > MAXIMO_DE_NOS:
            return "a lista não termina"
    parados.difference_update(ordem[-FOLGA_DOS_NOVOS:])
    return ordem, parados


def _limpar(j, pid: int, r: _Leitor, this: int, gravar: bool) -> Resultado:
    sent = r.u32(this + 4)
    foto = _foto(r, sent)
    if isinstance(foto, str):
        return Resultado(erro=f"ABORTADO antes de pausar: {foto}")
    ordem, parados = foto
    res = Resultado(tamanho=len(ordem))
    if not parados:
        return res
    vivos = [n for n in ordem if n not in parados]
    conhecidos = set(ordem)

    suspensas = j.suspender_tudo(pid)
    inicio = time.perf_counter()
    try:
        if not suspensas:
            return Resultado(tamanho=len(ordem), erro="não consegui pausar o jogo")
        # Novos no fim desde a foto (de trás para frente até um conhecido).
        novos: list[int] = []
        no = r.u32(sent + 4)
        while no != sent and no not in conhecidos:
            novos.append(no)
            if len(novos) > 100_000:
                return Resultado(tamanho=len(ordem), erro="ABORTADO: fim da lista irreconhecível")
            no = r.u32(no + 4)
        novos.reverse()
        # Cada vivo com OS MESMOS vizinhos da foto: pega também um nó que o jogo
        # tenha inserido no meio (ele seria descartado calado pela corrente nova).
        posicao = {n: i for i, n in enumerate(ordem)}
        cauda = novos[0] if novos else sent
        if ordem and r.u32(sent) != ordem[0]:
            return Resultado(tamanho=len(ordem), erro="ABORTADO: a cabeça da lista mudou")
        for v in vivos:
            i = posicao[v]
            esperado_next = ordem[i + 1] if i + 1 < len(ordem) else cauda
            esperado_prev = ordem[i - 1] if i else sent
            if r.u32(v) != esperado_next or r.u32(v + 4) != esperado_prev:
                return Resultado(tamanho=len(ordem), erro=f"ABORTADO: o nó {v:#x} mudou")
        for p in list(parados)[:2000]:
            if not r.parado(p, pausado=True):
                return Resultado(tamanho=len(ordem), erro=f"ABORTADO: {p:#x} deixou de estar parado")
        corrente = [sent, *vivos, *novos, sent]
        if gravar:
            for a, b in itertools.pairwise(corrente):
                if not (j.escrever(r.h, a, struct.pack("<I", b))
                        and j.escrever(r.h, b + 4, struct.pack("<I", a))):
                    # Meio caminho: a corrente nova ainda é coerente até aqui,
                    # mas o tamanho não -- registra e para.
                    return Resultado(tamanho=len(ordem), erro=f"escrita falhou em {a:#x}")
            if not j.escrever(r.h, this + 8, struct.pack("<I", len(corrente) - 2)):
                return Resultado(tamanho=len(ordem), erro="corrente religada, mas o tamanho não gravou")
            res.removidos = len(parados)
        else:
            res.simulados = len(parados)
    finally:
        j.retomar(suspensas)
        res.pausa_ms = (time.perf_counter() - inicio) * 1000
    return res


class Zelador:
    """Confere a lista de UMA conta de tempos em tempos e limpa acima do limite.

    Roda numa thread própria (daemon) enquanto a sessão daquele PID existir; o
    supervisor cria um por login (`AccountSupervisor._zelar_dos_timers`).
    """

    def __init__(self, pid: int, log) -> None:
        self.pid, self.log = pid, log
        self._parar = threading.Event()
        self._thread = threading.Thread(target=self._laco, daemon=True,
                                        name=f"timers-{pid}")

    @classmethod
    def da_sessao(cls, anterior: Zelador | None, pid: int, log) -> Zelador:
        """Para o da sessão anterior (se houver) e inicia um para este PID."""
        if anterior is not None:
            anterior.parar()
        novo = cls(pid, log)
        novo.iniciar()
        return novo

    def iniciar(self) -> None:
        self._thread.start()

    def parar(self) -> None:
        self._parar.set()

    def _laco(self) -> None:
        sem_conferir_timers = 0.0
        while not self._parar.wait(reciclagem_do_chat.RECICLAR_O_CHAT_A_CADA):
            # O vazamento do chat (`core/reciclagem_do_chat`) pega carona aqui:
            # mesma sessão, cadência própria; um erro de um não cala o outro.
            try:
                linhas, feito = reciclagem_do_chat.reciclar(self.pid)
                if feito == "reciclagem pedida":
                    self.log.info("CHAT DO CLIENTE: reciclagem pedida (%s linhas na lista)", linhas)
                elif linhas is None:
                    self.log.warning("CHAT DO CLIENTE: %s", feito)
            except Exception as exc:  # o vigia não pode morrer calado
                self.log.warning("CHAT DO CLIENTE: conferência falhou: %s", exc)
            try:
                vazamento_do_chat.cuidar(self.pid)
            except Exception as exc:
                self.log.warning("Conserto de memória do jogo falhou: %s", exc)
            sem_conferir_timers += reciclagem_do_chat.RECICLAR_O_CHAT_A_CADA
            if sem_conferir_timers < INTERVALO_DA_CONFERENCIA:
                continue
            sem_conferir_timers = 0.0
            try:
                n = tamanho(self.pid)
                if n is not None and n > ITENS_PARA_LIMPAR:
                    res = limpar(self.pid)
                    (self.log.info if res.ok else self.log.warning)("TIMERS DO CLIENTE: %s", res)
            except Exception as exc:  # o vigia não pode morrer calado
                self.log.warning("TIMERS DO CLIENTE: conferência falhou: %s", exc)
            # Os órfãos daqui ainda moram na corrente por id; ela tira os dela.
            try:
                from . import (
                    corrente_de_timers,  # importa este módulo: só aqui, sem ciclo
                )
                res = corrente_de_timers.limpar(self.pid)
                if res.removidos:
                    self.log.info("CORRENTE DE TIMERS POR ID: %s", res)
                elif res.erro and not any(p in res.erro for p in ("ainda não existe", "dono")):
                    # Só o cliente carregando (corrente ou dono ainda vazios) fica calado.
                    self.log.warning("CORRENTE DE TIMERS POR ID: %s", res)
            except Exception as exc:
                self.log.warning("CORRENTE DE TIMERS POR ID: conferência falhou: %s", exc)


if __name__ == "__main__":  # diagnóstico manual, elevado: python -m ... <pid> [--gravar]
    import sys

    alvo = int(sys.argv[1])
    print("tamanho:", tamanho(alvo))
    print(limpar(alvo, gravar="--gravar" in sys.argv))
