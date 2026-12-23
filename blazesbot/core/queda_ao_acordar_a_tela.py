"""O JOGO FECHAVA QUANDO A TELA ACORDAVA. São DOIS defeitos, e os dois se corrigem em memória.

1. NA `d3d8.dll` DO WINDOWS. Com o monitor desligado o jogo para de desenhar, e o Windows avisa cada
   programa para devolver memória de vídeo (`D3DKMTRegisterTrimNotification`). A DLL repassa o aviso a uma
   função do driver SEM conferir se ela existe. Com o driver da NVIDIA ela é 0: o `client.exe` morre com
   `c000041d`. Conserto: existe, chama como antes; não existe, tira os dois argumentos da pilha e segue.
2. NO PRÓPRIO JOGO. Ao acender, a placa tem de ser reiniciada (`Reset`). Se uma tentativa falha, o jogo
   escreve "D3D8::RenderScene error." e manda `WM_CLOSE` para a própria janela: fecha sem deixar erro no
   Windows. Conserto: ignora a falha, e o quadro seguinte tenta de novo.

Nada no disco muda. Medição em `docs/decisoes/queda-ao-acordar-a-tela.md`.
"""
from __future__ import annotations

import re
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from .patch_do_cliente import NOME_DO_MODULO, PAGE_EXECUTE_READWRITE, _Win32

ATIVADO = True
CADENCIA_DO_VIGIA = 10.0


@dataclass(frozen=True)
class Conserto:
    """`antes`/`depois` cercam o trecho e têm de casar num lugar só; `original` vira `novo`, do mesmo tamanho."""
    modulo: str
    antes: bytes
    original: bytes
    novo: bytes
    depois: bytes
    # Onde o trecho fica no módulo, aprendido na 1ª busca: a conferência de toda volta lê só ali.
    rva: list[int] = field(default_factory=list)

    def achar(self, imagem: bytes, trecho: bytes) -> list[int]:
        return [m.start(1) for m in re.finditer(self.antes + b"(" + trecho + b")" + self.depois, imagem, re.DOTALL)]


# push eax / push [esi+?] / mov esi,[esi+?]  |  mov ecx,esi / call [guarda] / call esi  |  o fim da rotina.
# Vira: test esi,esi / jz +4 / call esi / jmp +2 / pop ecx / pop ecx. Os `?` variam com a versão do Windows.
DO_WINDOWS = Conserto("d3d8.dll", rb"\x50\xFF\xB6....\x8B\xB6....", rb"\x8B\xCE\xFF\x15....\xFF\xD6",
                      bytes.fromhex("85F67404FFD6EB025959"), rb"\x8B\x4D.\x33\xCD\x5E\xE8")
# test eax,eax  |  jge (desenhou)  |  o registro do erro e o WM_CLOSE. `jge` vira `jmp`.
DO_JOGO = Conserto(NOME_DO_MODULO, rb"\x85\xC0", rb"\x7D\x36", b"\xEB\x36",
                   rb"\x8B\x0D....\x85\xC9\x75\x04\x33\xC0\xEB\x07\x8B\x01\x8B\x50\x08\xFF\xD2\x68....\x50\xE8...."
                   rb"\x8B\x86....\x83\xC4\x08\x6A\x00\x6A\x00\x6A\x10\x50\xFF\x15")
CONSERTOS = (DO_JOGO, DO_WINDOWS)

CORRIGIDO, JA_ESTAVA, SEM_MODULO = "corrigido", "já estava corrigido", "d3d8 ainda não carregada"

_VIGIA: list[threading.Thread] = []


def aplicar(pid: int, pecas=None, consertos: Iterable[Conserto] = CONSERTOS) -> str:
    """Corrige o processo `pid`. Devolve o pior resultado entre os consertos; nunca levanta."""
    j = pecas if pecas is not None else _Win32()
    handle = j.abrir(pid)
    if not handle:
        return "sem permissão (o bot precisa rodar como administrador)"
    try:
        resultados = [_consertar(j, pid, handle, c) for c in consertos]
    finally:
        j.fechar(handle)
    ruins = [r for r in resultados if r not in (CORRIGIDO, JA_ESTAVA)]
    return (ruins or [r for r in resultados if r == CORRIGIDO] or [JA_ESTAVA])[0]


def _consertar(j, pid: int, handle: int, c: Conserto) -> str:
    mod = j.modulo(pid, c.modulo)
    if mod is None:
        return SEM_MODULO
    base, tamanho = mod
    if c.rva and j.ler(handle, base + c.rva[0], len(c.novo)) == c.novo:
        return JA_ESTAVA
    imagem = j.ler(handle, base, tamanho)
    if not imagem:
        return f"não consegui ler {c.modulo}"
    prontos = c.achar(imagem, re.escape(c.novo))
    if len(prontos) == 1:
        c.rva[:] = prontos
        return JA_ESTAVA
    sitios = c.achar(imagem, c.original)
    if len(sitios) != 1:
        return f"esta versão de {c.modulo} é diferente ({len(sitios)} lugares): não mexi"
    c.rva[:] = sitios
    return _escrever(j, handle, base + sitios[0], c.novo)


def _escrever(j, handle: int, endereco: int, novo: bytes) -> str:
    antiga = j.proteger(handle, endereco, len(novo), PAGE_EXECUTE_READWRITE)
    if antiga is None:
        return "o Windows não liberou a escrita"
    try:
        escreveu = j.escrever(handle, endereco, novo)
    finally:
        j.proteger(handle, endereco, len(novo), antiga)
    if not escreveu or j.ler(handle, endereco, len(novo)) != novo:
        return "a escrita não pegou"
    return CORRIGIDO


def iniciar_vigia(pids: Callable[[], Iterable[int]], log) -> None:
    """Liga, uma vez por processo, o vigia que corrige todo `client.exe` aberto, com ou sem conta no bot."""
    if not ATIVADO or _VIGIA:
        return
    t = threading.Thread(target=_vigiar, args=(pids, log), daemon=True, name="vigia-da-tela")
    _VIGIA.append(t)
    t.start()


def conferir(abertos: Iterable[int], antes: dict[int, str], log, pecas=None) -> dict[int, str]:
    """Uma volta do vigia. Reconfere TODAS as janelas: assim falha passageira tenta de novo e um jogo novo com o PID
    de um que fechou não fica sem conserto. Log só quando o resultado daquela janela muda."""
    agora = {pid: aplicar(pid, pecas) for pid in sorted(abertos)}
    for pid, resultado in agora.items():
        anterior = antes.get(pid)
        if resultado in (anterior, SEM_MODULO) or (anterior == CORRIGIDO and resultado == JA_ESTAVA):
            continue
        certo = resultado in (CORRIGIDO, JA_ESTAVA)
        (log.info if certo else log.warning)("Jogo fechar ao acordar a tela (PID %d): %s", pid, resultado)
    return agora


def _vigiar(pids, log) -> None:
    antes: dict[int, str] = {}
    parar = threading.Event()            # nunca é setado: o vigia vive com o processo
    while True:
        try:
            antes = conferir(pids(), antes, log)
        except Exception as exc:         # o vigia nunca morre por um cliente
            log.warning("Vigia da tela: %s", exc)
        parar.wait(CADENCIA_DO_VIGIA)
