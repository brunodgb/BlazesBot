"""A imagem do jogo com a TELA APAGADA, copiada de dentro do client.exe.

Com a tela desligada pelo Windows o jogo continua desenhando, mas o Windows para
de repassar o quadro à janela: BitBlt e PrintWindow devolvem a última imagem para
sempre, e ela não é preta, então parecia boa (8 h paradas em 19/12/2026). O quadro
de verdade fica na placa (`backbuffer`); a rotina daqui o copia para a memória
comum do jogo, na thread dele, pelo ClientGate, e o bot lê de lá.

Quem usa: `core/vision/captura.py`, no começo das duas capturas. Porquê e medição:
`docs/decisoes/queda-ao-acordar-a-tela.md`.
"""
from __future__ import annotations

import ctypes
import logging
import struct
import threading
import time
from ctypes import wintypes as w
from types import SimpleNamespace

import numpy as np
import win32gui
import win32process

from . import client_gate

ATIVADO = True

# client.exe + RVA: ponteiro do objeto do jogo. A vtable confere a versão do cliente.
APP_RVA = 0xEBEA70
APP_VTABLE_RVA = 0xB258FC
APP_DISPOSITIVO = 0x2B070        # objeto do jogo -> IDirect3DDevice8

# Ao acender, a janela ainda mostra a foto velha por até ~4 s (medido, 11 janelas).
TETO_DA_FOTO_VELHA = 6.0
# O vigia de queda fotografa DENTRO da espera do gate, na mesma thread: sem prazo
# a trava esperaria por ela mesma para sempre.
TETO_DA_TRAVA_DA_FOTO = 0.3
CADENCIA_DO_REGISTRO = 60.0

logger = logging.getLogger("blazes.captura")

# -- a tela está apagada? ---------------------------------------------------

_GUID_CONSOLE_DISPLAY_STATE = struct.pack(
    "<IHH8s", 0x6FE69556, 0x704A, 0x47A0, bytes.fromhex("8f24c28d936fda47"))
_DEVICE_NOTIFY_CALLBACK = 2
_APAGADA = 0

_estado = {"tela": 1, "acendeu": -TETO_DA_FOTO_VELHA}
_registro: list = []             # segura a assinatura viva: o Windows guarda só o ponteiro
_proxima_tentativa = [0.0]
_registrar = threading.Lock()


class _Assinatura(ctypes.Structure):
    _fields_ = [("funcao", ctypes.c_void_p), ("contexto", ctypes.c_void_p)]


@ctypes.WINFUNCTYPE(w.ULONG, ctypes.c_void_p, w.ULONG, ctypes.c_void_p)
def _tela_mudou(_contexto, _tipo, aviso):
    tela = ctypes.c_uint32.from_address(aviso + 20).value   # GUID (16) + tamanho (4)
    if _estado["tela"] == _APAGADA and tela != _APAGADA:
        _estado["acendeu"] = time.monotonic()
    _estado["tela"] = tela
    return 0


def _pedir_o_aviso() -> None:
    """Inscreve `_tela_mudou` no Windows. Falhou: avisa e tenta de novo mais tarde."""
    with _registrar:
        if _registro or time.monotonic() < _proxima_tentativa[0]:
            return
        _proxima_tentativa[0] = time.monotonic() + CADENCIA_DO_REGISTRO
        try:
            assinatura = _Assinatura(ctypes.cast(_tela_mudou, ctypes.c_void_p), None)
            alca = ctypes.c_void_p()
            erro = ctypes.WinDLL("powrprof").PowerSettingRegisterNotification(
                _GUID_CONSOLE_DISPLAY_STATE, _DEVICE_NOTIFY_CALLBACK,
                ctypes.byref(assinatura), ctypes.byref(alca))
        except (OSError, AttributeError) as exc:
            erro = exc
        if erro:
            logger.warning("Não sei quando a tela apaga (erro do Windows: %s)", erro)
            return
        _registro.extend((assinatura, alca))


def tela_apagada() -> bool:
    """O Windows desligou o vídeo (ou acabou de religar)? Ele avisa; aqui só se lê."""
    if not _registro:
        _pedir_o_aviso()
    return (_estado["tela"] == _APAGADA
            or time.monotonic() - _estado["acendeu"] < TETO_DA_FOTO_VELHA)


# -- a rotina que roda dentro do jogo ---------------------------------------

# Bloco de parâmetros (ECX): +0 dispositivo, +4 cópia, +8 backbuffer, +C {passo, bits},
# +14 HRESULT, +18 descrição {formato, ..., largura +30, altura +34}.
_PARAMETROS = 0x200              # no mesmo bloco, depois do código
_PASSO, _BITS, _LARGURA, _ALTURA = 0x0C, 0x10, 0x30, 0x34


def rotina() -> bytes:
    """x86: GetBackBuffer -> CopyRects para uma superfície nossa -> solta tudo.

    O backbuffer é SEMPRE solto: preso, ele faria o `Reset` do jogo falhar. A cópia
    fica (memória comum) e não atrapalha o `Reset`, medido; se a cópia falhar ela é
    descartada e recriada na próxima."""
    c, fixups, labels = bytearray(), [], {}

    def e(codigo: str) -> None:
        c.extend(bytes.fromhex(codigo))

    def salto(op: str, label: str) -> None:
        e(op)
        fixups.append((len(c), label))
        c.extend(bytes(4))

    def chamar(metodo: int) -> None:      # o objeto já está em EAX; guarda o HRESULT
        e(f"50 8B 08 FF 51 {metodo * 4:02X} 89 46 14 85 C0")

    e("56 8B F1")                                       # push esi; mov esi,ecx
    e("8D 46 08 50 6A 00 6A 00 8B 06")
    chamar(16)                                          # dev.GetBackBuffer(0, MONO, &bb)
    salto("0F 88", "fim")
    e("83 7E 04 00")                                    # já tenho a cópia?
    salto("0F 85", "copiar")
    e("8D 46 18 50 8B 46 08")
    chamar(8)                                           # bb.GetDesc(&descrição)
    salto("0F 88", "soltar")
    e("8D 46 04 50 FF 76 18 FF 76 34 FF 76 30 8B 06")
    chamar(27)                                          # dev.CreateImageSurface(l, a, f, &cópia)
    salto("0F 88", "soltar")
    labels["copiar"] = len(c)
    e("6A 00 FF 76 04 6A 00 6A 00 FF 76 08 8B 06")
    chamar(28)                                          # dev.CopyRects(bb, 0, 0, cópia, 0)
    salto("0F 88", "descartar")
    e("6A 10 6A 00 8D 46 0C 50 8B 46 04")
    chamar(9)                                           # cópia.LockRect(&{passo, bits}, 0, só leitura)
    salto("0F 88", "descartar")
    e("8B 46 04 50 8B 08 FF 51 28")                     # cópia.UnlockRect()
    salto("E9", "soltar")
    labels["descartar"] = len(c)
    e("8B 46 04 50 8B 08 FF 51 08 C7 46 04 00 00 00 00")   # cópia.Release(); cópia = 0
    labels["soltar"] = len(c)
    e("8B 46 08 50 8B 08 FF 51 08 C7 46 08 00 00 00 00")   # bb.Release(); bb = 0
    labels["fim"] = len(c)
    e("8B 46 14 5E C3")                                 # devolve o HRESULT
    for onde, label in fixups:
        c[onde:onde + 4] = struct.pack("<i", labels[label] - onde - 4)
    return bytes(c)


ROTINA = rotina()
# O endereço do bloco fica pendurado na própria janela: o bot reaberto reusa o
# bloco e a cópia (3 MB) em vez de deixar outro para trás a cada reinício.
_PROPRIEDADE = "BlazesBot.Foto.1"
_u = ctypes.WinDLL("user32")
_u.GetPropW.argtypes, _u.GetPropW.restype = [w.HWND, w.LPCWSTR], ctypes.c_void_p
_u.SetPropW.argtypes = [w.HWND, w.LPCWSTR, ctypes.c_void_p]

_SEM_CONTA = SimpleNamespace(raise_if_stopped=lambda: None, tick=time.sleep)


def _bloco(p, hwnd: int) -> int:
    """O bloco com a rotina neste cliente; instala na primeira vez. 0 = não deu."""
    bloco = _u.GetPropW(hwnd, _PROPRIEDADE) or 0
    if bloco and p.ler(bloco, len(ROTINA)) == ROTINA:
        return bloco
    bloco = p.alocar(client_gate.BLOCK_SIZE)
    if not bloco:
        return 0
    pagina = ROTINA.ljust(client_gate.BLOCK_SIZE, b"\0")
    if not p.escrever(bloco, pagina) or not _u.SetPropW(hwnd, _PROPRIEDADE, bloco):
        p.liberar(bloco)
        return 0
    return bloco


def _dispositivo(gate) -> int:
    """O IDirect3DDevice8 do jogo; 0 = outra versão do cliente ou ainda sem vídeo."""
    p = gate._proc
    app = p.u32(gate.image_base + APP_RVA)
    if not app or p.u32(app) != gate.image_base + APP_VTABLE_RVA:
        return 0
    return p.u32(app + APP_DISPOSITIVO) or 0


def _copiar(gate, hwnd: int) -> np.ndarray | None:
    """Pede a cópia e lê o resultado. Só com as travas do gate na mão."""
    p = gate._proc
    dispositivo, bloco = _dispositivo(gate), _bloco(p, hwnd)
    if not dispositivo or not bloco:
        return None
    params = bloco + _PARAMETROS
    # Dispositivo novo (raro: o jogo usa `Reset`, não recria): a cópia antiga é do outro
    # e fica para trás, 3 MB; soltá-la mexeria num objeto que pode já não existir.
    novo = (() if p.u32(params) == dispositivo
            else ((params, struct.pack("<II", dispositivo, 0)),))
    hr, erro = gate._call_locked(bloco, params, [], ctx=_SEM_CONTA, buffers=novo)
    if erro or hr & 0x80000000:
        logger.debug("[pid %s] foto pelo jogo falhou: %s", gate._pid, erro or hex(hr))
        return None
    passo, bits, largura, altura = (
        p.u32(params + o) for o in (_PASSO, _BITS, _LARGURA, _ALTURA))
    dados = p.ler(bits, passo * altura) if bits and passo else None
    if not dados or passo < largura * 4:
        return None
    quadro = np.frombuffer(dados, np.uint8).reshape(altura, passo)
    return quadro[:, :largura * 4].reshape(altura, largura, 4)[:, :, :3].copy()


def foto_pelo_jogo(hwnd: int) -> np.ndarray | None:
    """O quadro atual (BGR), de dentro do jogo. None = sem imagem, nunca foto velha."""
    try:
        return _foto(hwnd)
    except Exception as exc:     # janela fechando no meio: a captura nunca levanta
        logger.debug("[hwnd %s] foto pelo jogo falhou: %s", hwnd, exc)
        return None


def _foto(hwnd: int) -> np.ndarray | None:
    if not win32gui.IsWindow(hwnd):
        return None
    pid = win32process.GetWindowThreadProcessId(hwnd)[1]
    gate = client_gate._GATES.get(pid)
    if gate is None:
        gate, _erro = client_gate.get_gate(pid)
    elif gate.descartavel():
        # NÃO chamar `get_gate` aqui: ele fecha o gate morto, e quem fotografa pode ser
        # a própria thread que está com a trava dele (o vigia de queda). Travava a conta.
        return None
    if gate is None or not gate._sync.acquire(timeout=TETO_DA_TRAVA_DA_FOTO):
        return None
    try:
        with gate._trava as pegou:
            if not pegou or gate._ensure():
                return None
            return _copiar(gate, hwnd)
    finally:
        gate._sync.release()


__all__ = ["ATIVADO", "foto_pelo_jogo", "tela_apagada"]
