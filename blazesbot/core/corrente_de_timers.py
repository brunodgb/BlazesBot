"""A SEGUNDA CORRENTE DE TIMERS -- a busca por id que trava o cliente fora da cave.

=========================================================================
O QUE É (engenharia reversa de 21/12/2026, client.exe ver.6403)
=========================================================================

Todo `EvProcessTimer` nasce pela fábrica rva `0x680A60`, que chama o construtor
rva `0x680450`. Ele dá ao timer um id sequencial (`++[0x011BF510]`, em
`timer+0x48`) e engata no FIM de uma corrente global um nó embutido em
`timer+0x50`:

    nó+0x0 dono (a cabeça)   nó+0x4 próximo   nó+0x8 anterior   nó+0xC o timer

A cabeça mora em `0x011BF5EC` (`[cabeça] == cabeça`, `+4` primeiro, `+8`
último). O jogo para um timer pelo id varrendo a corrente desde o mais antigo
(rva `0x67FCB0`), em 28 lugares, e destrói pelo rva `0x67F7B0`, que desliga o
nó com os vizinhos que ele tem. Os órfãos do Zelador (`core/limpeza_de_timers`)
nunca são destruídos -- ninguém mais os segura --, então nunca saem daqui:
681 mil na conta01 depois de 67 h, e a busca linear comia 66% dos segundos
lentos fora da cave. Medição: docs/decisoes/fps-do-cliente.md.

=========================================================================
A LIMPEZA
=========================================================================

Sai da corrente o timer parado (mesmo critério do Zelador) que JÁ NÃO ESTÁ na
lista por quadro: a fábrica põe todo timer novo nela, e o jogo só o tira de lá
quando ele termina (`+0x20`) -- então parado e fora da lista é órfão, e órfão
nunca é destruído. Só o construtor (rva `0x6804B2`) e o stop (rva `0x67F310`)
gravam o callback: timer parado nunca volta a valer, e a busca por id dele não
tinha o que parar.

Com TODAS as threads suspensas, os que ficam são religados entre si (só os
`próximo`/`anterior` deles). Dos que saem, só os da BORDA -- vizinhos de um que
fica -- recebem o estado "solto" que o próprio jogo usa (`dono = próximo =
anterior = o nó`): se um dia forem destruídos, o desligamento não escreve em
ninguém vivo. Os do meio continuam apontando só para outros que saíram. Nada é
liberado. Antes de gravar, com o jogo pausado: nenhuma thread pode estar dentro
de código que anda na corrente (`FAIXAS_QUE_ANDAM_NA_CORRENTE`); os vizinhos de
cada um que fica têm de ser os da foto; os de borda têm de continuar parados.
Qualquer divergência aborta sem gravar.

DEPENDÊNCIA CRUZADA: a pausa, a leitura e o critério de "parado" vêm de
`core/limpeza_de_timers.py` (o Zelador), que é quem chama este módulo depois
da limpeza dele. Mexer no critério de lá mexe aqui.
"""
from __future__ import annotations

import ctypes
import itertools
import struct
import threading
import time

from . import limpeza_de_timers as lt

LIMPEZA_DA_CORRENTE_ATIVADA = True

# Limpa quando há mais que isto para tirar. Reusa o limiar do Zelador (custo
# por item medido lá); a busca por id anda nó a nó como o laço por quadro.
REMOVIVEIS_PARA_LIMPAR = lt.ITENS_PARA_LIMPAR
# Thread pega dentro da corrente: solta o jogo, espera e tenta de novo.
QUANTAS_TENTATIVAS = 5
ESPERA_ENTRE_TENTATIVAS = 0.05

RVA_CABECA = 0xDBF5EC            # VA 0x011BF5EC
OFF_NO = 0x50                    # o nó dentro do timer
RVA_BUSCA = 0x67FCB0
ASSINATURA_BUSCA = bytes.fromhex(
    "e8abffffff8b480485c9742c3b0874288b490c85c974218b542404eb038d4900"
    "39514874148b415485c0740c3b415074078b480c85c975e8c3")
RVA_INSERCAO = 0x6804B8
ASSINATURA_INSERCAO = bytes.fromhex(
    "a110f51b0183c001a310f51b01894748897f5ce890f7ffff8b008b56088b4e04")
# Código que lê ou escreve a corrente: inicialização + busca, desligamento e
# construtor. Thread parada aqui dentro = religar agora pode quebrá-la.
FAIXAS_QUE_ANDAM_NA_CORRENTE = ((0x67FC60, 0x67FCF0), (0x67F7B0, 0x67F800),
                                (0x680450, 0x680506))

THREAD_GET_CONTEXT = 0x0008
WOW64_CONTEXT_CONTROL = 0x00010001
TAMANHO_DO_CONTEXTO = 0x2CC
OFF_EIP = 0xB8

_k32 = ctypes.WinDLL("kernel32")
_contexto = _k32.Wow64GetThreadContext
_contexto.argtypes = [ctypes.c_void_p, ctypes.c_void_p]


def _eip(handle) -> int | None:
    ctx = (ctypes.c_ubyte * TAMANHO_DO_CONTEXTO)()
    struct.pack_into("<I", ctx, 0, WOW64_CONTEXT_CONTROL)
    if not _contexto(handle, ctypes.byref(ctx)):
        return None
    return struct.unpack_from("<I", ctx, OFF_EIP)[0]


def _alguem_na_corrente(handles: list, base: int) -> bool | None:
    """Alguma thread parada dentro do código da corrente? None = contexto ilegível."""
    for h in handles:
        eip = _eip(h)
        if eip is None:
            return None
        if any(base + a <= eip < base + b for a, b in FAIXAS_QUE_ANDAM_NA_CORRENTE):
            return True
    return False


def _removivel(t: bytes, base: int) -> bool:
    """Bloco de 0x60 do timer: parado e não terminado (critério do Zelador)."""
    return (lt._u32(t) == base + lt.RVA_VT_TIMER and lt._u32(t, 0x44) == 0
            and lt._u32(t, 0x3C) == lt.INFINITO and lt._u32(t, 0x28) == 0
            and t[0x20] == 0)


def _na_lista_por_quadro(r: lt._Leitor, this: int) -> set[int] | str:
    """Os timers que a lista por quadro segura (endereço do objeto)."""
    sent = r.u32(this + 4)
    timers: set[int] = set()
    no = r.u32(sent)
    for voltas in itertools.count():   # conta voltas: um ciclo não faria o set crescer
        if no == sent:
            break
        timers.add(r.u32(r.u32(no + 0xC) + 8))
        no = r.u32(no)
        if voltas > lt.MAXIMO_DE_NOS:
            return "a lista por quadro não termina"
    return timers


def _foto(r: lt._Leitor, cabeca: int, na_lista: set[int]):
    """(ordem dos nós, os que saem) ou o motivo; com o jogo rodando."""
    ordem: list[int] = []
    saem: set[int] = set()
    anterior, no = cabeca, r.u32(cabeca + 4)
    while no != cabeca:
        t = r.bloco(no - OFF_NO, 0x60)
        if (lt._u32(t, 0x50) != cabeca or lt._u32(t, 0x58) != anterior
                or lt._u32(t, 0x5C) != no - OFF_NO):
            return f"layout inesperado no nó {no:#x}"
        ordem.append(no)
        if _removivel(t, r.base) and no - OFF_NO not in na_lista:
            saem.add(no)
        anterior, no = no, lt._u32(t, 0x54)
        if len(ordem) > lt.MAXIMO_DE_NOS:
            return "a corrente não termina"
    saem.difference_update(ordem[-lt.FOLGA_DOS_NOVOS:])
    return ordem, saem


def limpar(pid: int, *, gravar: bool = True, pecas=None) -> lt.Resultado:
    """Tira da corrente por id os órfãos parados. NUNCA LEVANTA."""
    if not LIMPEZA_DA_CORRENTE_ATIVADA:
        return lt.Resultado(erro="limpeza da corrente DESLIGADA "
                                 "(corrente_de_timers.LIMPEZA_DA_CORRENTE_ATIVADA)")
    j = pecas if pecas is not None else lt._Win32Timers()
    with lt._TRAVAS.setdefault(pid, threading.Lock()):
        handle = j.abrir(pid)
        if not handle:
            return lt.Resultado(erro=f"sem permissão para abrir o PID {pid}")
        try:
            mod = j.modulo(pid)
            if mod is None:
                return lt.Resultado(erro=f"não achei o client.exe no PID {pid}")
            base = mod[0]
            if (j.ler(handle, base + RVA_BUSCA, len(ASSINATURA_BUSCA)) != ASSINATURA_BUSCA
                    or j.ler(handle, base + RVA_INSERCAO,
                             len(ASSINATURA_INSERCAO)) != ASSINATURA_INSERCAO):
                return lt.Resultado(erro="assinatura da corrente por id não confere "
                                         "(versão diferente do cliente?)")
            achado = lt._localizar(j, handle, base)
            if isinstance(achado, str):
                return lt.Resultado(erro=achado)
            r, this = achado
            cabeca = base + RVA_CABECA
            if r.u32(cabeca) != cabeca:
                return lt.Resultado(erro="corrente por id ainda não existe")
            return _limpar(j, pid, r, this, cabeca, gravar)
        except Exception as exc:
            return lt.Resultado(erro=f"falhou: {exc}")
        finally:
            j.fechar(handle)


def _limpar(j, pid: int, r: lt._Leitor, this: int, cabeca: int,
            gravar: bool) -> lt.Resultado:
    na_lista = _na_lista_por_quadro(r, this)
    if isinstance(na_lista, str):
        return lt.Resultado(erro=f"ABORTADO antes de pausar: {na_lista}")
    foto = _foto(r, cabeca, na_lista)
    if isinstance(foto, str):
        return lt.Resultado(erro=f"ABORTADO antes de pausar: {foto}")
    ordem, saem = foto
    res = lt.Resultado(tamanho=len(ordem))
    if not saem or (gravar and len(saem) <= REMOVIVEIS_PARA_LIMPAR):
        return res     # a simulação conta sempre: serve de diagnóstico
    ficam = [n for n in ordem if n not in saem]
    borda = [n for i, n in enumerate(ordem) if n in saem and (
        i == 0 or i == len(ordem) - 1
        or ordem[i - 1] not in saem or ordem[i + 1] not in saem)]
    for _ in range(QUANTAS_TENTATIVAS):
        suspensas = j.suspender_tudo(pid)
        inicio = time.perf_counter()
        try:
            if not suspensas:
                return lt.Resultado(tamanho=len(ordem), erro="não consegui pausar o jogo")
            dentro = _alguem_na_corrente(suspensas, r.base)
            if dentro is None:
                return lt.Resultado(tamanho=len(ordem), erro="ABORTADO: sem acesso ao "
                                    "contexto de uma thread do jogo (EIP ilegível)")
            if not dentro:
                erro = _revalidar_e_gravar(j, r, cabeca, ordem, ficam, borda, gravar)
                if erro:
                    return lt.Resultado(tamanho=len(ordem), erro=erro)
                if gravar:
                    res.removidos = len(saem)
                else:
                    res.simulados = len(saem)
                return res
        finally:
            j.retomar(suspensas)
            res.pausa_ms = (time.perf_counter() - inicio) * 1000
        time.sleep(ESPERA_ENTRE_TENTATIVAS)   # solto: a thread sai da corrente
    return lt.Resultado(tamanho=len(ordem),
                        erro="ABORTADO: o jogo estava sempre dentro da corrente")


def _revalidar_e_gravar(j, r: lt._Leitor, cabeca: int, ordem: list[int],
                        ficam: list[int], borda: list[int],
                        gravar: bool) -> str | None:
    """Com o jogo pausado. Devolve o motivo do aborto, ou None."""
    conhecidos = set(ordem)
    novos: list[int] = []
    no = r.u32(cabeca + 8)
    while no != cabeca and no not in conhecidos:
        novos.append(no)
        if len(novos) > 100_000:
            return "ABORTADO: fim da corrente irreconhecível"
        no = r.u32(no + 8)
    novos.reverse()
    if ordem and r.u32(cabeca + 4) != ordem[0]:
        return "ABORTADO: a cabeça da corrente mudou"
    cauda = novos[0] if novos else cabeca
    posicao = {n: i for i, n in enumerate(ordem)}
    for n in itertools.chain(ficam, borda):
        i = posicao[n]
        esperado_prox = ordem[i + 1] if i + 1 < len(ordem) else cauda
        esperado_ant = ordem[i - 1] if i else cabeca
        if r.u32(n + 4) != esperado_prox or r.u32(n + 8) != esperado_ant:
            return f"ABORTADO: o nó {n:#x} mudou"
    for n in borda:
        if not _removivel(r.bloco(n - OFF_NO, 0x60), r.base):
            return f"ABORTADO: {n - OFF_NO:#x} deixou de estar parado"
    if not gravar:
        return None
    for a, b in itertools.pairwise([cabeca, *ficam, *novos, cabeca]):
        if not (j.escrever(r.h, a + 4, struct.pack("<I", b))
                and j.escrever(r.h, b + 8, struct.pack("<I", a))):
            return f"escrita falhou em {a:#x} (corrente coerente até aqui)"
    for n in borda:
        if not j.escrever(r.h, n, struct.pack("<III", n, n, n)):
            return f"escrita falhou ao soltar {n:#x}"
    return None


if __name__ == "__main__":  # diagnóstico manual, elevado: python -m ... <pid> [--gravar]
    import sys

    print(limpar(int(sys.argv[1]), gravar="--gravar" in sys.argv))
