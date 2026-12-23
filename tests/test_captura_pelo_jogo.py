"""Segurança: o que roda dentro do jogo, e nunca passar foto velha por imagem."""
import struct
from types import SimpleNamespace

import numpy as np
import pytest

from blazesbot.core import captura_pelo_jogo as c
from blazesbot.core.vision import captura


def test_todo_salto_da_rotina_cai_em_instrucao():
    capstone = pytest.importorskip("capstone")
    instrucoes = list(capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32).disasm(c.ROTINA, 0))
    assert sum(i.size for i in instrucoes) == len(c.ROTINA) <= c._PARAMETROS
    inicios = {i.address for i in instrucoes}
    assert all(int(i.op_str, 16) in inicios for i in instrucoes if i.mnemonic.startswith("j"))


def test_cliente_de_outra_versao_nao_e_tocado():
    memoria = {0x400000 + c.APP_RVA: 0x5000, 0x5000: 0xDEAD, 0x5000 + c.APP_DISPOSITIVO: 0x9000}
    gate = SimpleNamespace(image_base=0x400000, _proc=SimpleNamespace(u32=memoria.get))
    assert c._dispositivo(gate) == 0
    memoria[0x5000] = 0x400000 + c.APP_VTABLE_RVA
    assert c._dispositivo(gate) == 0x9000


def test_cliente_morto_com_a_trava_na_mao_nao_trava_a_conta(monkeypatch):
    import threading
    gate = SimpleNamespace(_sync=threading.Lock(), descartavel=lambda: True)
    monkeypatch.setattr(c.client_gate, "_GATES", {7: gate})
    monkeypatch.setattr(c.win32gui, "IsWindow", lambda _h: True)
    monkeypatch.setattr(c.win32process, "GetWindowThreadProcessId", lambda _h: (1, 7))
    monkeypatch.setattr(c.client_gate, "get_gate", lambda _pid: pytest.fail("fecharia o gate morto"))
    with gate._sync:
        assert c.foto_pelo_jogo(1) is None


def test_tela_apagada_nunca_devolve_a_foto_da_janela(monkeypatch):
    velha = np.random.default_rng(1).integers(0, 255, (768, 1024, 3), np.uint8)
    monkeypatch.setattr(captura, "_cascata", lambda _capturar: velha)
    monkeypatch.setattr(captura, "_raw_capture", lambda *_: velha)
    monkeypatch.setattr(c, "tela_apagada", lambda: True)
    monkeypatch.setattr(c, "foto_pelo_jogo", lambda _hwnd: None)
    assert captura.capture_window(1) is None
    assert captura.capture_window_isolado(1) is None


def test_aviso_do_windows_liga_e_segura_um_pouco_depois_de_acender(monkeypatch):
    import ctypes
    estado = {"tela": 1, "acendeu": -c.TETO_DA_FOTO_VELHA}
    monkeypatch.setattr(c, "_estado", estado)
    monkeypatch.setattr(c, "_registro", [None])
    agora = [1000.0]
    monkeypatch.setattr(c.time, "monotonic", lambda: agora[0])

    def avisar(tela):
        aviso = ctypes.create_string_buffer(bytes(16) + struct.pack("<II", 4, tela))
        c._tela_mudou(None, 0, ctypes.addressof(aviso))
        return c.tela_apagada()

    assert not c.tela_apagada()
    assert avisar(0)
    assert avisar(1)
    agora[0] += c.TETO_DA_FOTO_VELHA
    assert not c.tela_apagada()
