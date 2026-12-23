"""O VAZAMENTO DO TEXTO das mensagens de sistema: estanca e limpa (13/12/2026).

Cada mensagem de sistema com 16 letras ou mais (na porta da cave, a recusa
"Scenario just reached maximum amount limit") deixava no cliente uma cópia
órfã do texto: ~88 bytes, um por recusa, 734 MB numa conta de um dia.

A CAUSA (desmontagem da imagem do cliente, `docs/decisoes/hh.md`): o tratador
`s2c_system_chat` (0x7CA060) guarda o texto num `CValueImp<std::string>`
(vtable 0xEB4078), que não tem destrutor. A lista que o segura (0x77B510 e
0x77B5A0) solta o objeto com `free` direto, e o buffer do texto fica.

O CONSERTO (`aplicar`): os dois `call free` passam por um trecho de 36 bytes na
folga do fim do `.text`, que solta o buffer antes do objeto, só quando o objeto
é aquele tipo e o texto está fora dele (capacidade >= 16). Troca com o processo
suspenso, conferindo os bytes originais (`escrever_parado`).

A LIMPEZA (`limpar`): solta as cópias que já tinham vazado, chamando o `free`
do próprio jogo numa thread criada no cliente. A análise é sobre uma CÓPIA
CONGELADA da memória (`PssCaptureSnapshot`, 0,1 s): o jogo não é suspenso, e o
bot morrendo no meio não deixa nada preso. Só solta bloco que é um bloco LFH de
88 bytes EM USO, contém exatamente a recusa, e não tem nenhum dword guardando o
INÍCIO dele, em DUAS cópias (a segunda cobre o ponteiro que na primeira ainda
estava só num registrador). Órfão num instante é órfão para sempre, então
soltar depois é seguro.

Reprovado com medição (conta01, 13/12/2026), para não voltar:
  - varrer a memória com o jogo rodando: em 35 s o chat soltava linhas vivas,
    que pareciam sem dono (oscilação de 7 mil blocos): `free` duplo;
  - dono = ponteiro para qualquer ponto de dentro: número coincidente prendia
    1,5 milhão de 6,2, contra 81 mil pelo início.

A cópia congelada aparece na lista de processos como um `client.exe` com ZERO
threads enquanto existe: `bot/watchdog.client_pids` a ignora.

DEPENDÊNCIA CRUZADA: `_Win32Coleta` vem de `core/coleta_de_pets.py`; quem chama
`cuidar` são o `Zelador` (`core/limpeza_de_timers.py`) e a aba Entrar em cave,
os mesmos dois que reciclam o chat: vale para TODA conta que o bot roda.
"""
from __future__ import annotations

import contextlib
import ctypes
import logging
import struct
import sys
import threading
import time
from ctypes import wintypes

import numpy as np
import psutil

from .coleta_de_pets import _Win32Coleta

# Interruptores: False = o cliente volta a vazar / as órfãs ficam onde estão.
ESTANCAR_O_VAZAMENTO = True
LIMPAR_AS_ORFAS = True

BASE_DA_IMAGEM = 0x00400000
FREE = 0x00AD9971
CAVE = 0x00E86FD4                        # 44 zeros depois do fim do .text
VTABLE_DO_VALOR = 0x00EB4078             # aide::CValueImp<std::string>
SITIOS = (0x0077B55A, 0x0077B5CE)        # os dois `call free` do objeto

TEXTO_DA_RECUSA = (b"Scenario just reached maximum amount limit."
                   b"  Please try later again.\0")
TAMANHO_DO_BLOCO = 88                    # 8 de cabeçalho + 80 do buffer
ASSINATURA_DO_LFH = b"\xc0\xd0\xe0\xf0"  # _HEAP_USERDATA_HEADER.Signature

# A limpeza roda uma vez por cliente, só no que vazou SEM o conserto (este bot o
# achou sem ele) e já cresceu: limpo ele tem 775-850 MB (medido 13/12/2026).
# Cliente que já estava consertado (outra abertura do bot, ou consertado desde
# que nasceu) não é varrido de novo: 13/12/2026, cada reabertura refazia a
# varredura nos dois clientes grandes (34 a 49 s, a cópia inteira da memória)
# para soltar ~2,5 mil blocos, uns 220 KB.
MB_QUE_PEDE_LIMPEZA = 1000
BLOCOS_POR_LOTE = 20_000
TENTATIVAS_DE_LIMPEZA = 3                # cada uma varre a memória toda
ENTRE_LOTES = 0.05
PEDACO = 0x1000000
TOPO_DA_MEMORIA = 0xFFFE0000             # daqui para cima não há o que consultar

_log = logging.getLogger("blazes.vazamento")
_ja_limpos: set[int] = set()
_conferidos: set[int] = set()            # já se sabe se o conserto estava lá
_a_limpar: set[int] = set()              # achados sem o conserto, por este processo
_em_limpeza: set[int] = set()
_ja_avisados: set[int] = set()           # cliente onde o conserto não entrou
_falhas: dict[int, int] = {}
_uma_limpeza = threading.Lock()          # uma varredura por vez no processo


@contextlib.contextmanager
def _trava_do_cliente(pid: int):
    """Mutex NOMEADO por cliente: dois processos (bot e linha de comando) nunca
    trocam bytes nem soltam blocos no mesmo cliente. Sem a trava, rende False."""
    k = ctypes.WinDLL("kernel32")
    k.CreateMutexW.restype = wintypes.HANDLE
    h = wintypes.HANDLE(k.CreateMutexW(None, False, f"Local\\BlazesBot.Vazamento.{pid}"))
    peguei = bool(h) and k.WaitForSingleObject(h, 0) in (0, 0x80)   # 0x80: dono morreu
    try:
        yield peguei
    finally:
        if peguei:
            k.ReleaseMutex(h)
        if h:
            k.CloseHandle(h)


def _call(de: int, para: int) -> bytes:
    # módulo 2^32: o bloco alocado num cliente LAA pode ficar acima de 2 GB
    return b"\xe8" + struct.pack("<I", (para - (de + 5)) & 0xFFFFFFFF)


def _codigo_da_cave() -> bytes:
    """`free(obj)` que antes solta o buffer de um `CValueImp<std::string>`."""
    jmp_final = CAVE + 31
    return (b"\x8b\x44\x24\x04"          # mov eax,[esp+4]
            b"\x85\xc0\x74\x17"          # test eax,eax ; je fim
            b"\x81\x38" + struct.pack("<I", VTABLE_DO_VALOR) +   # cmp [eax],vtable
            b"\x75\x0f"                  # jne fim
            b"\x83\x78\x1c\x10\x72\x09"  # cmp [eax+1C],16 ; jb fim (texto curto)
            b"\xff\x70\x08"              # push [eax+8] (o buffer)
            + _call(CAVE + 25, FREE) +
            b"\x59"                      # pop ecx
            b"\xe9" + struct.pack("<i", FREE - (jmp_final + 5)))  # fim: jmp free


def _trocas() -> dict[int, tuple[bytes, bytes]]:
    cave = _codigo_da_cave()
    trocas = {CAVE: (bytes(len(cave)), cave)}
    for sitio in SITIOS:
        trocas[sitio] = (_call(sitio, FREE), _call(sitio, CAVE))
    return trocas


def _abrir(pid: int, win: _Win32Coleta) -> int | None:
    modulo = win.modulo(pid)
    if not modulo or modulo[0] != BASE_DA_IMAGEM:
        return None
    return win.abrir(pid) or None


def consertado(pid: int) -> bool | None:
    """O conserto já está neste cliente? Sem abrir, `None` (não sei)."""
    win = _Win32Coleta()
    h = _abrir(pid, win)
    if h is None:
        return None
    try:
        return all(win.ler(h, s, len(novo)) == novo for s, (_, novo) in _trocas().items())
    finally:
        win.fechar(h)


def aplicar(pid: int, desfazer: bool = False) -> str | None:
    """Liga (ou desfaz) o conserto. None = como pedido; senão o motivo."""
    win = _Win32Coleta()
    h = _abrir(pid, win)
    if h is None:
        return "não abriu o cliente (ou a base não é 0x400000)"
    try:
        with _trava_do_cliente(pid) as peguei:
            if not peguei:
                return "outro programa está mexendo neste cliente"
            trocas = _trocas()
            if desfazer:                 # a cave fica: sem os calls ninguém a usa
                trocas = {s: (novo, velho) for s, (velho, novo) in trocas.items() if s != CAVE}
            trocas = {s: t for s, t in trocas.items() if win.ler(h, s, len(t[1])) != t[1]}
            # Confere ANTES de suspender: num cliente de outra versão a recusa
            # não pode parar o jogo a cada minuto.
            for sitio, (esperado, _) in trocas.items():
                if win.ler(h, sitio, len(esperado)) != esperado:
                    return f"o cliente tem outros bytes em 0x{sitio:X} (versão nova?)"
            return win.escrever_parado(h, pid, trocas) if trocas else None
    finally:
        win.fechar(h)


@contextlib.contextmanager
def _copia_congelada(h: int):
    """Handle de leitura de uma cópia da memória do cliente num instante."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.PssCaptureSnapshot.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                                     ctypes.POINTER(wintypes.HANDLE)]
    k.PssQuerySnapshot.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                   wintypes.DWORD]
    k.PssFreeSnapshot.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.GetCurrentProcess.restype = wintypes.HANDLE
    foto, copia = wintypes.HANDLE(), wintypes.HANDLE()
    erro = k.PssCaptureSnapshot(h, 0x1, 0, ctypes.byref(foto))     # VA_CLONE
    if erro:
        raise OSError(f"o Windows não copiou a memória do cliente (erro {erro})")
    try:
        erro = k.PssQuerySnapshot(foto, 1, ctypes.byref(copia), ctypes.sizeof(copia))
        if erro:
            raise OSError(f"não li a cópia da memória (erro {erro})")
        yield copia.value
    finally:
        k.PssFreeSnapshot(k.GetCurrentProcess(), foto)


def _regioes(h: int):
    """TODA memória onde um ponteiro pode estar: (base, fim, é privada).

    FALHA FECHADO: consulta que falha no meio levanta -- um dono não visto faria
    um bloco vivo parecer órfão.
    """
    import pymem.memory

    e = 0
    while e < TOPO_DA_MEMORIA:
        try:
            m = pymem.memory.virtual_query(h, e)
            base, tam = int(m.BaseAddress or 0), int(m.RegionSize)
        except Exception as erro:
            raise OSError(f"não consultei a memória em 0x{e:X}: {erro}") from erro
        if tam <= 0:
            raise OSError(f"região vazia em 0x{e:X}")
        if m.State == 0x1000 and not m.Protect & 0x101:   # commit; sem NOACCESS/GUARD
            yield base, base + tam, m.Type == 0x20000
        e = base + tam


def _pedacos(win: _Win32Coleta, h: int):
    """(endereço, bytes, é privada) de tudo que `_regioes` lista."""
    for base, fim, privada in _regioes(h):
        for e in range(base, fim, PEDACO):
            dados = win.ler(h, e, min(PEDACO, fim - e))
            if not dados:
                raise OSError(f"não li a memória em 0x{e:X}")
            yield e, dados, privada


def _candidatos(win: _Win32Coleta, h: int) -> np.ndarray:
    """Endereços (o que o `malloc` devolveu) dos blocos EM USO com a recusa."""
    texto = np.frombuffer(TEXTO_DA_RECUSA, dtype=np.uint8)
    achados: list[np.ndarray] = []
    for inicio, dados, privada in _pedacos(win, h):
        if not privada:
            continue
        octetos = np.frombuffer(dados, dtype=np.uint8)
        p = dados.find(ASSINATURA_DO_LFH)
        while p >= 0:
            ub = p - 0x0C
            if ub >= 0 and p % 4 == 0 and p + 16 <= len(dados):
                sub = struct.unpack_from("<I", dados, ub)[0]
                n, mapa = struct.unpack_from("<II", dados, p + 8)
                s = win.ler(h, sub, 0x1C) if sub > 0x10000 else None
                # O `_HEAP_SUBSEGMENT` tem de confirmar bloco, contagem e tamanho.
                if (s and len(s) == 0x1C and mapa == inicio + p + 16 and 0 < n <= 0x4000
                        and struct.unpack_from("<I", s, 4)[0] == inicio + ub
                        and struct.unpack_from("<H", s, 0x18)[0] == n
                        and struct.unpack_from("<H", s, 0x14)[0] * 8 == TAMANHO_DO_BLOCO):
                    bytes_do_mapa = (n + 31) // 32 * 4
                    em_uso = np.unpackbits(octetos[p + 16:p + 16 + bytes_do_mapa],
                                           bitorder="little")[:n].astype(bool)
                    primeiro = (p + 16 + bytes_do_mapa + 7) // 8 * 8
                    comeco = primeiro + np.arange(len(em_uso)) * TAMANHO_DO_BLOCO + 8
                    comeco = comeco[em_uso & (comeco + len(texto) <= len(octetos))]
                    if len(comeco):
                        linhas = octetos[comeco[:, None] + np.arange(len(texto))]
                        achados.append(comeco[(linhas == texto).all(axis=1)] + inicio)
            p = dados.find(ASSINATURA_DO_LFH, p + 4)
    if not achados:
        return np.empty(0, dtype=np.uint32)
    return np.unique(np.concatenate(achados).astype(np.uint32))


def _sem_dono(win: _Win32Coleta, h: int, alvo: np.ndarray) -> np.ndarray:
    """Os endereços de `alvo` que NENHUM dword guarda."""
    tem_dono = np.zeros(len(alvo), dtype=bool)
    for _, dados, _ in _pedacos(win, h):
        v = np.frombuffer(dados, dtype="<u4", count=len(dados) // 4)
        v = v[(v >= alvo[0]) & (v <= alvo[-1])]
        i = np.searchsorted(alvo, v)
        tem_dono[i[alvo[i] == v]] = True
    return alvo[~tem_dono]


def _uma_olhada(win: _Win32Coleta, h: int) -> tuple[np.ndarray, int]:
    with _copia_congelada(h) as copia:
        alvo = _candidatos(win, copia)
        if not len(alvo):
            return alvo, 0
        return _sem_dono(win, copia, alvo), len(alvo)


def orfas(win: _Win32Coleta, h: int) -> tuple[np.ndarray, int]:
    """(blocos que podem ser soltos, quantos blocos com a recusa há em uso)."""
    primeiras, _ = _uma_olhada(win, h)
    if not len(primeiras):
        return primeiras, 0
    agora, em_uso = _uma_olhada(win, h)
    return np.intersect1d(primeiras, agora, assume_unique=True), em_uso


def _codigo_do_lote(base: int) -> bytes:
    """Rotina de thread: recebe `[n, p0, p1, ...]` e chama `free` em cada um."""
    return (b"\x56\x53"                  # push esi ; push ebx
            b"\x8b\x74\x24\x0c"          # mov esi,[esp+0C] (a lista)
            b"\x8b\x1e\x83\xc6\x04"      # mov ebx,[esi] ; add esi,4
            b"\x85\xdb\x74\x0e"          # volta: test ebx,ebx ; jz fim
            b"\xff\x36" + _call(base + 17, FREE) +
            b"\x59\x83\xc6\x04\x4b"      # pop ecx ; add esi,4 ; dec ebx
            b"\xeb\xee"                  # jmp volta
            b"\x31\xc0\x5b\x5e\xc2\x04\x00")   # fim: xor eax ; pop ; ret 4


def liberar(win: _Win32Coleta, h: int, enderecos: np.ndarray) -> int:
    """Chama o `free` do jogo para cada endereço. Devolve quantos foram."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateRemoteThread.restype = wintypes.HANDLE
    k.CreateRemoteThread.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t,
                                     ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
                                     ctypes.c_void_p]
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    bloco = win.alocar(h, 0x100 + 4 * (BLOCOS_POR_LOTE + 1))
    soltos, preso = 0, False
    try:
        lista = bloco + 0x100 if bloco else 0
        if not bloco or not win.escrever(h, bloco, _codigo_do_lote(bloco)):
            raise OSError("não consegui montar a limpeza dentro do cliente")
        for i in range(0, len(enderecos), BLOCOS_POR_LOTE):
            lote = enderecos[i:i + BLOCOS_POR_LOTE].astype("<u4")
            if not win.escrever(h, lista, struct.pack("<I", len(lote)) + lote.tobytes()):
                break
            t = k.CreateRemoteThread(h, None, 0, bloco, lista, 0, None)
            if not t:
                break
            preso = k.WaitForSingleObject(t, 30_000) != 0
            k.CloseHandle(t)
            if preso:                    # não liberar o código com a thread viva
                break
            soltos += len(lote)
            time.sleep(ENTRE_LOTES)
        if soltos < len(enderecos):      # parcial não conta como limpo
            raise OSError(f"soltei só {soltos} de {len(enderecos)}")
        return soltos
    finally:
        if bloco and not preso:
            win.liberar(h, bloco)


def limpar(pid: int, teto: int | None = None) -> str:
    """Varre e solta as cópias órfãs (no máximo `teto`). Devolve o resumo.

    O handle fica aberto da varredura ao último `free`: com ele o Windows não dá
    o mesmo PID a outro cliente. Levanta se não puder limpar AGORA.
    """
    motivo = aplicar(pid)                # sem o conserto não se chama `free` nenhum
    if motivo:
        raise OSError(motivo)
    win = _Win32Coleta()
    h = _abrir(pid, win)
    if h is None:
        raise OSError("não abriu o cliente")
    try:
        with _uma_limpeza, _trava_do_cliente(pid) as peguei:
            if not peguei:
                raise OSError("outra limpeza está rodando neste cliente")
            t0 = time.monotonic()
            alvo, em_uso = orfas(win, h)
            if teto is not None:
                alvo = alvo[:teto]
            soltos = liberar(win, h, alvo) if len(alvo) else 0
            return (f"{em_uso} cópias em uso, {len(alvo)} sem dono, {soltos} soltas "
                    f"em {time.monotonic() - t0:.0f} s")
    finally:
        win.fechar(h)


def _limpar_em_segundo_plano(pid: int) -> None:
    try:
        _log.info("Limpando a memória que o jogo deixou presa (cliente %s): %s",
                  pid, limpar(pid))
        _ja_limpos.add(pid)              # só o que terminou; falha tenta de novo
    except Exception as erro:            # limpeza nunca derruba a conta
        _falhas[pid] = _falhas.get(pid, 0) + 1
        _log.warning("Não consegui limpar a memória do cliente %s: %s", pid, erro)
    finally:
        _em_limpeza.discard(pid)


def cuidar(pid: int) -> None:
    """Liga o conserto neste cliente e, uma vez, limpa o que já tinha vazado."""
    if not ESTANCAR_O_VAZAMENTO or pid in _em_limpeza:
        return                           # quem está limpando já aplicou
    if pid not in _conferidos and (estava := consertado(pid)) is not None:
        _conferidos.add(pid)             # confere uma vez, antes de consertar
        if not estava:
            _a_limpar.add(pid)           # vazou sem o conserto: este é quem limpa
    motivo = aplicar(pid)
    if motivo:
        if pid not in _ja_avisados:      # tenta de novo a cada minuto, avisa uma vez
            _ja_avisados.add(pid)
            _log.warning("Não consegui ligar o conserto de memória no cliente %s: %s",
                         pid, motivo)
        return
    if (LIMPAR_AS_ORFAS and pid in _a_limpar and pid not in _ja_limpos
            and _falhas.get(pid, 0) < TENTATIVAS_DE_LIMPEZA
            and psutil.Process(pid).memory_info().private >> 20 >= MB_QUE_PEDE_LIMPEZA):
        _em_limpeza.add(pid)
        threading.Thread(target=_limpar_em_segundo_plano, args=(pid,), daemon=True,
                         name=f"limpeza-{pid}").start()


if __name__ == "__main__":
    # `python -m blazesbot.core.vazamento_do_chat <pid> aplicar|desfazer|limpar [N]`
    logging.basicConfig(level=logging.INFO)
    pid_, acao = int(sys.argv[1]), sys.argv[2]
    if acao in ("aplicar", "desfazer"):
        print(acao, aplicar(pid_, desfazer=acao == "desfazer") or "ok")
    elif acao == "limpar":
        print(limpar(pid_, int(sys.argv[3]) if len(sys.argv) > 3 else None))
