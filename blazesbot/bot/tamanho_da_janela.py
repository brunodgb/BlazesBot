"""A janela do jogo volta ao tamanho do "Screen Size" quando sai dele.

=========================================================================
O CASO (conta01, 25/10/2026)
=========================================================================

Às 19:58 o cliente passou de 1024x768 para 1016x768 sem ninguém saber como (o
usuário pode ter arrastado sem querer). O "Screen Size" do jogo continuou
1024*768. Até as 23:41 o bot "se perdia todo", dentro e fora da cave; o usuário
abriu Graphics, clicou Default e depois Cancel -- o jogo reaplicou 1024x768 na
janela -- e o bot voltou a rodar perfeito na hora.

Pelo usuário, arrastar a janela faz a interface acompanhar (o minimapa segue
no canto superior direito), e é por isso que `core/resolucao.py` trata janela
que cabe no monitor como "o jogo desenha no tamanho do cliente". Mesmo assim o
1016 quebrou a navegação. Em vez de adivinhar qual parte do jogo não
acompanhou, o bot faz o que resolveu: devolve a janela ao tamanho do jogo.

Decisão do usuário (26/10/2026): pode mudar o tamanho sozinho, com aviso no log.

=========================================================================
O QUE NÃO MEXE
=========================================================================

  * Janela que NÃO CABE no monitor (o notebook de 768 de altura, 06/10/2026):
    lá `client_size` já devolve o tamanho do jogo, e não há o que igualar.
  * Uma tentativa por (janela, tamanho errado): se o Windows não deixar, o bot
    não briga com ele a cada clique.
  * Só a janela conferida como o jogo (`Input._janela_confiavel`).

DEPENDÊNCIA CRUZADA: chamado por `BotContext.coords`, que todo ecossistema usa.
"""
from __future__ import annotations

import time

from ..core.resolucao import resolucao_do_jogo

_tentados: set[tuple[int, tuple[int, int]]] = set()


def conferir(ctx, antes: tuple[int, int] | None,
             agora: tuple[int, int]) -> tuple[int, int]:
    """Registra a troca de tamanho e, se a janela saiu do tamanho do jogo,
    devolve-a a ele. Devolve o tamanho que vale depois disso."""
    if antes is not None:
        # A troca era calada (17/10/2026, log de um amigo: 1024x749 -> 1280x600).
        ctx.log.info("Cliente do jogo mudou de %sx%s para %sx%s", *antes, *agora)
    alvo = resolucao_do_jogo(ctx.hwnd)
    if alvo is None or alvo == agora or (ctx.hwnd, agora) in _tentados:
        return agora
    _tentados.add((ctx.hwnd, agora))
    if not ctx.input._janela_confiavel():
        return agora
    ctx.log.warning(
        "A janela do jogo está em %sx%s, mas o Screen Size do jogo é %sx%s -- foi "
        "assim que o bot se perdeu em 25/10/2026. Devolvo a janela ao tamanho "
        "do jogo.", *agora, *alvo)
    try:
        _arrastar(ctx.hwnd, agora, alvo)
    except Exception as exc:
        ctx.log.warning("Não consegui devolver a janela ao tamanho do jogo: %s", exc)
        return agora
    depois = ctx.input.client_size()
    ctx.log.info("Janela do jogo agora em %sx%s (era %sx%s).", *depois, *agora)
    return depois


def _arrastar(hwnd: int, de: tuple[int, int], para: tuple[int, int]) -> None:
    """Os mesmos degraus lentos do vai-e-volta de `RotinaDeCave`."""
    import win32gui

    from ..core.janelas import arrastar_o_cliente
    from .rotina_de_cave import DEGRAUS_DO_VAI_E_VOLTA, PAUSA_DO_DEGRAU_LENTO

    esq, topo, dir_, baixo = win32gui.GetWindowRect(hwnd)
    _, _, largura, altura = win32gui.GetClientRect(hwnd)
    moldura = ((dir_ - esq) - largura, (baixo - topo) - altura)
    arrastar_o_cliente(hwnd, esq, topo, de, para, moldura, DEGRAUS_DO_VAI_E_VOLTA,
                       lambda _: time.sleep(PAUSA_DO_DEGRAU_LENTO))
