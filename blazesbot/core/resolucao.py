"""Resolução em que o jogo DESENHA, que nem sempre é o tamanho do cliente.

Medido em 06/10/2026 (notebook de tela 1366x768): o jogo pede um cliente do
tamanho de `[Graph] W x H` do `config.ini` dele, mas o Windows não deixa uma
janela com moldura passar da altura da tela, e o cliente fica 1024x749. O jogo
NÃO refaz o layout: ESTICA o quadro de 1024x768 para dentro do cliente (âncora
do login em y=453 = 464*749/768; erro 8,1 contra "esticado" e 16,2 contra
"centrado"). O bot inteiro pensa em pixels do JOGO, então só a CAPTURA
converte: o quadro é ampliado para a resolução do jogo (`captura.py`). Ampliada
com INTER_LINEAR, a âncora volta para (538, 464) com score 0,917 (era 0,856).

O CLIQUE NÃO CONVERTE, e isso é medido, não esquecido: a 749 o jogo lê o
lParam do mouse em pixels DELE, sem esticar. Clique cru em (616, 422) caiu no
campo de senha duas vezes em duas; o reduzido para (616, 412) caiu fora dele
(06/10/2026, PID 58776, letra digitada após cada clique).

DEPENDÊNCIA CRUZADA: captura, `Input.client_size` e `coords_for_window` passam
por aqui -- mexer aqui mexe no bot inteiro, em todo ecossistema.
"""
from __future__ import annotations

import configparser
import ctypes
import os
from ctypes import wintypes
from pathlib import Path

import win32gui
import win32process

_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

# pid -> config.ini do jogo (None: não deu para achar). O pid não troca de exe.
_config_por_pid: dict[int, Path | None] = {}
# config.ini -> (mtime, (W, H)). O jogo regrava o arquivo ao mudar a resolução.
_render_por_config: dict[Path, tuple[float, tuple[int, int] | None]] = {}
# (pid, cliente) -> resolução lida NA PRIMEIRA VEZ que esta janela teve este
# tamanho. O config.ini é um só para a instalação: depois, outro cliente que
# troca de resolução o regrava, e a janela daqui não mudou. Trocar a resolução
# NESTA janela muda o tamanho do cliente -- chave nova, leitura nova.
_render_por_janela: dict[tuple[int, tuple[int, int]], tuple[int, int] | None] = {}


def _config_do_processo(pid: int) -> Path | None:
    if pid in _config_por_pid:
        return _config_por_pid[pid]
    caminho = None
    kernel32 = ctypes.windll.kernel32
    processo = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if processo:
        try:
            tamanho = wintypes.DWORD(1024)
            buffer = ctypes.create_unicode_buffer(tamanho.value)
            if kernel32.QueryFullProcessImageNameW(
                    processo, 0, buffer, ctypes.byref(tamanho)):
                caminho = Path(buffer.value).with_name("config.ini")
        finally:
            kernel32.CloseHandle(processo)
    _config_por_pid[pid] = caminho
    return caminho


def _ler_render(config: Path) -> tuple[int, int] | None:
    try:
        mtime = os.stat(config).st_mtime
    except OSError:
        return None
    guardado = _render_por_config.get(config)
    if guardado is not None and guardado[0] == mtime:
        return guardado[1]
    render = None
    try:
        # strict=False: o config.ini do jogo repete chaves (`3DSound` no [Debug]).
        ini = configparser.ConfigParser(strict=False, interpolation=None)
        ini.read(config, encoding="latin-1")
        largura = int(ini.get("Graph", "W").strip('"'))
        altura = int(ini.get("Graph", "H").strip('"'))
        if largura > 0 and altura > 0:
            render = (largura, altura)
    except (configparser.Error, ValueError, OSError):
        pass
    _render_por_config[config] = (mtime, render)
    return render


def tamanhos(hwnd: int) -> tuple[tuple[int, int], tuple[int, int]]:
    """(cliente real, resolução do jogo). Iguais em quase toda máquina.

    Só diferem quando o cliente é MENOR que `[Graph] W x H` E a janela não cabe
    no monitor -- o Windows encolheu a janela, o caso medido. Cliente maior que
    o config (janela maximizada) não foi medido e fica como estava: pixels do
    cliente.
    """
    esq, topo, dir_, baixo = win32gui.GetClientRect(hwnd)
    cliente = (dir_ - esq, baixo - topo)
    if cliente[0] <= 0 or cliente[1] <= 0:
        return cliente, cliente
    try:
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        render = _render_da_janela(pid, cliente)
    except Exception:
        render = None
    if (render is None or render == cliente
            or cliente[0] > render[0] or cliente[1] > render[1]):
        return cliente, cliente
    # ESPREMIDO SÓ QUANDO A JANELA NÃO CABE NO MONITOR (13/10/2026). O
    # `config.ini` é UM para todos os clientes da instalação e guarda o último
    # tamanho escolhido em QUALQUER um; e janela arrastada pelo usuário cabe na
    # tela e o jogo a redesenha no tamanho real (medido nos prints de
    # Dimensoes). Antes, uma janela arrastada menor que o config virava "1366x768
    # espremido" (log de 13/10 03:38: mira da saída em (787,326) = conta de
    # 1366x768), e o minimapa era clicado fora do lugar -- a travessia da cave
    # ficou indo e voltando. O caso medido de 06/10 (janela 1040x788 num
    # monitor de 768) não cabe e continua espremido.
    if _cabe_no_monitor(hwnd):
        return cliente, cliente
    return cliente, render


def resolucao_do_jogo(hwnd: int) -> tuple[int, int] | None:
    """O `[Graph] W x H` do `config.ini` -- o "Screen Size" do menu do jogo.
    `None` = não deu para ler. Usado por `bot/tamanho_da_janela.py`."""
    try:
        config = _config_do_processo(win32process.GetWindowThreadProcessId(hwnd)[1])
    except Exception:
        return None
    return _ler_render(config) if config is not None else None


def _render_da_janela(pid: int, cliente: tuple[int, int]) -> tuple[int, int] | None:
    chave = (pid, cliente)
    if chave not in _render_por_janela:
        config = _config_do_processo(pid)
        _render_por_janela[chave] = _ler_render(config) if config is not None else None
    return _render_por_janela[chave]


def _cabe_no_monitor(hwnd: int) -> bool:
    """A janela inteira (com moldura) cabe no monitor dela? Falhou = não sei,
    e não sei mantém o comportamento de antes (espremido pelo config)."""
    try:
        import win32api
        import win32con

        esq, topo, dir_, baixo = win32gui.GetWindowRect(hwnd)
        monitor = win32api.MonitorFromWindow(hwnd, win32con.MONITOR_DEFAULTTONEAREST)
        m_esq, m_topo, m_dir, m_baixo = win32api.GetMonitorInfo(monitor)["Monitor"]
    except Exception:
        return False
    return dir_ - esq <= m_dir - m_esq and baixo - topo <= m_baixo - m_topo
