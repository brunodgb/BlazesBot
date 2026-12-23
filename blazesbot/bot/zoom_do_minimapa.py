"""Leva o zoom do minimapa ao PADRÃO, venha de onde vier.

=================================================================
POR QUE ISTO IMPORTA MAIS DO QUE PARECE
=================================================================

O bot move o personagem clicando DENTRO do minimapa, e converte coordenada de
jogo em pixel por `zones.MINIMAP_SCALE` (1,7 px por unidade). Esse número foi
MEDIDO com o jogo no zoom em que ele abre -- o padrão --, porque estes botões
nunca tinham sido usados.

Se o usuário mexer no zoom, a escala real deixa de ser 1,7 e todo clique de
movimento passa do alvo (ou fica curto). Não dá erro, não aparece no log: o
personagem simplesmente para de chegar onde deveria.

=================================================================
COMO SE CHEGA AO PADRÃO SEM SABER DE ONDE SE ESTÁ
=================================================================

São cinco níveis, o padrão no meio, e os botões PARAM no extremo. Então não é
preciso ler o zoom atual: basta ir até o batente e voltar o que se sabe.
`CLIQUES_ATE_O_BATENTE` afasta até o máximo de onde quer que esteja, e
`CLIQUES_DO_BATENTE_ATE_O_PADRAO` traz de volta ao meio.

É a mesma ideia do botão da barra de atalhos: quando o controle tem batente, não
se precisa reconhecer o estado -- basta encostar nele.

DEPENDÊNCIA CRUZADA (subiu de `UIDoJogo` em 02/11/2026, a pedido do usuário:
*"sempre que precisar do mini mapa fazer aquele reset"*; `ui_do_jogo` importa
`navegacao`, então o `Navigator` não alcançava o método). Usam: início da run do
BC e da HH, `Navigator.follow_path`, `retorno_ao_spot.voltar` e
`ColeiraDoPCP.recolher`. O APP e a Fada passam por aqui SÓ pelo `voltar`
(`posicao_fixa.ir_ao_spot`, `fada_montagem`, `morte`). Os cliques de minimapa do
executor do APP (trava de posição, shuffle) NÃO passam: ele não recebe
`BotContext` de propósito.
"""
from __future__ import annotations

import time

# ZOOM DO MINIMAPA -- cinco níveis, o padrão no meio.
#
# Do padrão até um extremo são 2 cliques; de um extremo ao outro, 4. Os botões
# PARAM no batente, e é isso que permite padronizar sem ler o estado atual.
#
# CINCO cliques até o batente e não quatro: quatro bastam vindo de qualquer
# nível, e o quinto é a folga para um clique engolido pelo cliente. Custa 0,05 s
# e a alternativa é ficar um nível fora do padrão sem ninguém perceber.
CLIQUES_ATE_O_BATENTE = 5
CLIQUES_DO_BATENTE_ATE_O_PADRAO = 2
ENTRE_CLIQUES_DE_ZOOM = 0.025
# VALIDADE do último reset, por janela (usuário, 02/11/2026: *"se mudou faz pouco
# tempo, não precisa ficar alterando de novo"*; se o jogador mexer no zoom dentro
# dela, é por conta dele). Decisão, não medição: relogar já volta ao padrão.
VALIDADE_DO_RESET = 600.0

_feito_em: dict[int, float] = {}


def padronizar(ctx) -> None:
    """Encosta no batente e volta ao meio, se o último reset já venceu."""
    agora = time.monotonic()
    feito = _feito_em.get(ctx.hwnd)
    if feito is not None and agora - feito < VALIDADE_DO_RESET:
        return
    for _ in range(CLIQUES_ATE_O_BATENTE):
        ctx.click(ctx.coords.minimap_zoom_out)
        ctx.tick(ENTRE_CLIQUES_DE_ZOOM)
    for _ in range(CLIQUES_DO_BATENTE_ATE_O_PADRAO):
        ctx.click(ctx.coords.minimap_zoom_in)
        ctx.tick(ENTRE_CLIQUES_DE_ZOOM)
    _feito_em[ctx.hwnd] = time.monotonic()
    ctx.log.debug("Zoom do minimapa padronizado")


def no_padrao(ctx) -> bool:
    """O último a mexer no zoom desta janela foi `padronizar` (e não o zoom out do Hollow)."""
    return ctx.hwnd in _feito_em


def esquecer_o_reset(ctx) -> None:
    """Invalida o último reset: quem mexeu no zoom sabe que ele não está mais no meio.

    DEPENDÊNCIA CRUZADA: `andador_de_cave.py`, que põe o minimapa no zoom out máximo.
    Sem isto, o `startBc` entraria na BC com o reset ainda "válido" e fora do padrão.
    """
    _feito_em.pop(ctx.hwnd, None)
