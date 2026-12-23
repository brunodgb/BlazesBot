"""A PROVA DE QUEM TRAVOU: o quadro da tela e as janelas que a MEMÓRIA vê na frente.

Pedido do usuário (23/10/2026): o bot tem de funcionar em qualquer PC sem um
print por computador. No log de um amigo a venda travou atrás de uma caixa que
ninguém viu (a do item precioso, segundo ele) e a porta da BC ficou 6h46 sem
abrir o diálogo — e não sobrou imagem de nada. Aqui, no primeiro travamento de
cada tipo, o bot grava o quadro em `logs/avisos/` e loga os NOMES das janelas de
1º nível desenhadas naquele instante (`core/janelas_da_ui.janelas_visiveis`):
é assim que a caixa que só nasce quando aparece ensina o próprio nome, em
qualquer PC. Uma vez por conta e motivo em cada execução do bot (a varredura
custa ~8 s e o travamento se repete).

Quem usa: a venda (`bot/vendedor.py`), o guarda de janela na frente
(`bot/ui_do_jogo.py`) e a porta da BC (`bot/bc/routine.py`).
"""
from __future__ import annotations

import time
from pathlib import Path

import cv2

from ..core import janelas_da_ui
from ..core.vision import capture_window

_JA_GUARDADAS: set[tuple[str, str]] = set()


def guardar(ctx, motivo: str) -> None:
    """Quadro + janelas visíveis, uma vez por (conta, motivo). Nunca levanta."""
    chave = (ctx.account_login, motivo)
    if chave in _JA_GUARDADAS:
        return
    _JA_GUARDADAS.add(chave)
    try:
        visiveis = janelas_da_ui.janelas_visiveis(ctx.memory)
    except Exception as exc:
        visiveis = [f"(leitura falhou: {exc})"]
    arquivo = None
    try:
        quadro = capture_window(ctx.hwnd)
        if quadro is not None:
            arquivo = (Path("logs") / "avisos"
                       / f"{time.strftime('%Y%m%d-%H%M%S')}-{ctx.account_login}-{motivo}.png")
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            if not cv2.imwrite(str(arquivo), quadro):
                arquivo = None
    except Exception:
        arquivo = None
    ctx.log.warning("PROVA (%s): janelas na tela pela memória = %s; quadro em %s",
                    motivo, visiveis, arquivo or "(sem captura)")
