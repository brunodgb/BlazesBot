"""UM BlazesBot por pasta: abrir de novo avisa o aberto, não abre outro.

MEDIDO em 29/09/2026. Com um bot aberto desde a meia-noite, o usuário abriu o
`3-INICIAR-WEB.bat` de novo (13:57, duas vezes, e 14:38) e a janela nova ficou
BRANCA. O console mostrou o porquê:

    [pywebview] WebView2 initialization failed with exception:
      (0x80010108) ... RPC_E_DISCONNECTED
      em CoreWebView2Environment.CreateCoreWebView2ControllerAsync

O segundo processo não teve WebView2 próprio: com o mesmo perfil, ele se liga
ao navegador do WebView2 do PRIMEIRO -- e a ligação caiu. E a janela branca
nem é o pior: os dois processos carregam a mesma `config.json` e os dois a
GRAVAM ao fechar (o `finally` de `run()`), o segundo reinicia os arquivos de
log do primeiro (`setup_logging`), e os dois poderiam dar "Iniciar" nas mesmas
contas.

Por isso o guarda vem ANTES do log e da janela, e quem chega depois só avisa
o aberto (piscando na barra de tarefas -- roubar foco é proibido) e sai, sem
gravar nada. O guarda mora em `blazesbot/core/instancia_unica.py`.
"""

from __future__ import annotations

import ctypes
import inspect
import uuid
from pathlib import Path

import pytest

import blazesbot.web_app as web_app
from blazesbot.core import instancia_unica

pytestmark = pytest.mark.skipif(not hasattr(ctypes, "windll"), reason="mutex nomeado é do Windows")


def _fechar(handle: int) -> None:
    ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(handle))


def test_a_segunda_tomada_do_MESMO_nome_e_recusada():
    nome = f"Local\\BlazesBot-teste-{uuid.uuid4().hex}"
    primeira = instancia_unica.tomar_a_instancia(nome)
    try:
        assert primeira, "a primeira instância tem de conseguir o mutex"
        assert instancia_unica.tomar_a_instancia(nome) is None, (
            "a segunda abriu mesmo com a primeira aberta -- é a janela branca")
    finally:
        _fechar(primeira)
    # Fechada a primeira, a vaga volta: o guarda não pode ficar preso.
    depois = instancia_unica.tomar_a_instancia(nome)
    assert depois, "com a primeira fechada, abrir de novo tem de funcionar"
    _fechar(depois)


def test_o_nome_e_POR_PASTA_do_bot():
    """Duas cópias do bot em pastas diferentes são dois bots; a MESMA pasta é
    a mesma `config.json`. O caminho no Windows não diferencia caixa."""
    a = instancia_unica.nome_do_mutex(Path(r"D:\Versoes do Bot\BlazesBot22"))
    assert a == instancia_unica.nome_do_mutex(Path(r"d:\versoes do bot\blazesbot22"))
    assert a != instancia_unica.nome_do_mutex(Path(r"D:\Versoes do Bot\BlazesBot21"))
    assert a.startswith("Local\\BlazesBot-")


def test_quem_chega_depois_NAO_liga_o_log_NEM_abre_a_janela(monkeypatch):
    """O segundo processo não pode tocar em nada do primeiro: nem nos arquivos
    de log, nem na janela, nem na `config.json` (que `run()` grava ao sair)."""
    import main

    chamadas = []
    monkeypatch.setattr(main, "require_admin", lambda: chamadas.append("admin"))
    monkeypatch.setattr(main, "setup_logging", lambda **_: chamadas.append("log"))
    monkeypatch.setattr(web_app, "run", lambda: chamadas.append("run"))
    monkeypatch.setattr(instancia_unica, "tomar_a_instancia", lambda _nome: None)
    monkeypatch.setattr(instancia_unica, "avisar_a_janela_aberta",
                        lambda: chamadas.append("aviso") or True)

    with pytest.raises(SystemExit) as saida:
        web_app._main()

    assert chamadas == ["admin", "aviso"], chamadas
    assert saida.value.code == 2, "código próprio: o `.bat` mostra a mensagem e pausa"


class _Kernel32Falso:
    """`CreateMutexW` que falha (handle nulo), para os ramos de erro."""

    class _Funcao:
        restype = argtypes = None

        def __call__(self, *_args):
            return None

    def __init__(self):
        self.CreateMutexW = self._Funcao()


@pytest.mark.parametrize(("erro", "esperado"), [
    (5, None),   # ACCESS_DENIED: o mutex é de um processo de outra integridade
    (87, 0),     # qualquer outra falha: abre como sempre abriu, sem o guarda
])
def test_os_ramos_de_ERRO_do_mutex(monkeypatch, capsys, erro, esperado):
    monkeypatch.setattr(instancia_unica.ctypes, "WinDLL", lambda *_a, **_k: _Kernel32Falso())
    monkeypatch.setattr(instancia_unica.ctypes, "get_last_error", lambda: erro)

    assert instancia_unica.tomar_a_instancia("Local\\qualquer") == esperado
    if esperado == 0:
        assert "não consegui conferir" in capsys.readouterr().out


def test_a_struct_do_aviso_tem_o_tamanho_da_API():
    """`FLASHWINFO` tem 32 bytes em 64 bits (UINT, HWND, DWORD, UINT, DWORD).
    Tamanho errado e o `FlashWindowEx` não faz nada -- sem erro nenhum."""
    esperado = 32 if ctypes.sizeof(ctypes.c_void_p) == 8 else 20
    assert ctypes.sizeof(instancia_unica._FLASHWINFO) == esperado


def test_a_primeira_instancia_segue_o_caminho_de_sempre(monkeypatch):
    import main

    chamadas = []
    monkeypatch.setattr(main, "require_admin", lambda: chamadas.append("admin"))
    monkeypatch.setattr(main, "setup_logging", lambda **_: chamadas.append("log"))
    monkeypatch.setattr(web_app, "run", lambda: chamadas.append("run"))
    monkeypatch.setattr(instancia_unica, "tomar_a_instancia", lambda _nome: 1234)
    monkeypatch.setattr(web_app, "_MUTEX_DA_INSTANCIA", None)

    web_app._main()

    assert chamadas == ["admin", "log", "run"], chamadas
    assert web_app._MUTEX_DA_INSTANCIA == 1234, (
        "o handle tem de ficar VIVO até o processo sair -- solto, o mutex some")


def test_o_guarda_vem_depois_do_admin_e_antes_do_log():
    """Antes do admin, o processo sem elevação (que só relança o elevado)
    pegaria a vaga; depois do log, o estrago nos arquivos já estaria feito."""
    fonte = inspect.getsource(web_app._main)
    assert (fonte.index("require_admin()") < fonte.index("tomar_a_instancia(")
            < fonte.index("setup_logging(") < fonte.index("run()"))
