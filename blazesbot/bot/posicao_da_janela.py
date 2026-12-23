"""ONDE CADA JANELA DO JOGO FICA NA TELA -- salvar todas, restaurar ao abrir.

Pedido do usuário (23/10/2026): cada conta mora num lugar certo da tela, em
dois monitores. Um botão grava a posição de TODAS as janelas abertas de uma
vez (`Account.janela_x/janela_y`), e cada abertura do cliente -- religar
depois da queda ou iniciar o BlazesBot -- a devolve lá.

POSIÇÃO "NORMAL" DO WINDOWS (`GetWindowPlacement`), e não `GetWindowRect`: ela
vale também com a janela MINIMIZADA (o `GetWindowRect` daria -32000), e a
mesma API restaura sem desminimizar. Com dois monitores a coordenada já diz qual
monitor; se ele não existir mais, a janela fica onde o Windows a abriu.

SÓ MOVE, NUNCA REDIMENSIONA: o jogo deixa de atualizar a imagem depois do
primeiro redimensionamento (`login_targeting.garantir_area_cliente_minima`).
A largura e a altura de agora vão junto, intactas.
"""
from __future__ import annotations

import logging

import win32api
import win32con
import win32gui

_log = logging.getLogger("blazes")


def posicao_de(hwnd: int) -> tuple[int, int] | None:
    """O canto superior esquerdo da posição normal da janela, ou `None`."""
    try:
        if not hwnd or not win32gui.IsWindow(hwnd):
            return None
        esq, topo, _dir, _baixo = win32gui.GetWindowPlacement(hwnd)[4]
        return esq, topo
    except Exception:
        return None


def restaurar(hwnd: int, x: int | None, y: int | None) -> bool:
    """Leva a janela para (x, y), sem mudar o tamanho. Falha tolerada."""
    if x is None or y is None or not hwnd:
        return False
    try:
        flags, mostrar, minimo, maximo, (esq, topo, dir_, baixo) = (
            win32gui.GetWindowPlacement(hwnd))
        largura, altura = dir_ - esq, baixo - topo
        novo = (x, y, x + largura, y + altura)
        # O monitor dessa posição ainda existe? Senão, deixa onde está.
        if not win32api.MonitorFromRect(novo, win32con.MONITOR_DEFAULTTONULL):
            _log.info("Posição salva da janela (%s, %s) está fora dos monitores "
                      "de agora: janela mantida", x, y)
            return False
        if (esq, topo) == (x, y):
            return True
        win32gui.SetWindowPlacement(hwnd, (flags, mostrar, minimo, maximo, novo))
        return True
    except Exception as exc:
        _log.debug("Não consegui restaurar a posição da janela: %s", exc)
        return False


def salvar_todas(manager, config) -> dict:
    """Grava a posição de cada conta com janela aberta agora. Uma gravação só."""
    salvas = []
    for sup in list(getattr(manager, "supervisors", None) or []):
        pos = posicao_de(sup.hwnd) if sup.is_alive() else None
        if pos is None:
            continue
        sup.account.janela_x, sup.account.janela_y = pos
        salvas.append(sup.account.login)
    if salvas:
        config.save()
    return {"ok": bool(salvas), "salvas": salvas}


def remover_todas(config) -> dict:
    """Esquece as posições de TODAS as contas: a janela volta a abrir onde o
    Windows a puser. As que estão abertas agora não se mexem."""
    removidas = [c.login for c in config.accounts if c.janela_x is not None]
    for c in config.accounts:
        c.janela_x = c.janela_y = None
    if removidas:
        config.save()
    return {"ok": True, "removidas": removidas}
