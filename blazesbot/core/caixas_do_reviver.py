"""ONDE CLICAR PARA REVIVER — as caixas que o jogo abre na morte, lidas na tela.

=========================================================================
DEPENDÊNCIA CRUZADA (promovido de `bot/morte.py` em 13/10/2026)
=========================================================================

Quem usa: o ciclo da morte do APP (`bot/morte.py`), o RECUPERAR do BC
(`bot/bc/routine.py`), o RECUPERAR da HH (`bot/hh/routine.py`),
o convite da Fada (`ok_do_convite_da_fada`, que o supervisor e o PCP chamam)
e a morte dentro do SSC do Hollow (`bot/hollow/fluxo.py`, `MorteNoSsc`: o convite e a
caixa de reviver depois do chefe morto).
MEXER AQUI MEXE NOS CINCO ECOSSISTEMAS (APP, BC, HH, PCP e Hollow).

Subiu porque os imports só pedem `core/` (âncoras, visão, espera) e a pergunta
é sobre o JOGO: que caixa está aberta e onde fica o "Ok" dela. Saiu do
`morte.py` quando ele passou do teto de 800 linhas. O que NÃO subiu: o ciclo
(esperar a Fada, contar falhas, voltar ao ponto) -- isso é o que o bot FAZ com
a resposta, e fica em `bot/morte.py`.

=========================================================================
AS QUATRO CAIXAS
=========================================================================

  * a da SADDLE SKILL ("Born of Fire", 16/10/2026) -- abre por cima da comum,
    revive no lugar sem perder Exp; APP e HH a aceitam (`aceitar_saddle`);

  * a do reviver comum ("4 minutes later, you will revive...") -- logo depois
    da morte ela diz "Revive will be permitted in N seconds" e não há "Ok" que
    funcione; o template não casa nela (0,41), e é assim que se sabe;
  * a do JACKSTRAW ("Your jackstraw can revive you...") -- abre POR CIMA da
    comum quando o personagem tem o item, e revive no ponto de nascimento sem
    perder Exp;
  * a do convite da Fada -- MESMA fileira Ok/Cancel da do Jackstraw (0,976), por
    isso as duas são separadas pelo TEXTO.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from . import espera
from .coords import ANCHOR_THRESHOLD, TEMPLATE_ANCHORS
from .vision import TemplateLibrary, capture_window, find_template

# TETO da espera pelo Jackstraw DEPOIS DA CONTAGEM, quando o "Ok" comum já está
# clicável e a caixa do item ainda não veio. Não é espera cega: pergunta a cada
# `PASSO_PELO_JACKSTRAW` e sai no instante em que ela aparece. Número do usuário
# (13/10/2026): *"é importante o uso do item para não perder XP (...) se tem o
# item é só um clique"* -- clicar o comum antes de o Jackstraw abrir custa a Exp
# que o item existe para poupar. Quem não tem o item paga estes 2 s por morte.
ESPERA_PELO_JACKSTRAW = 2.0

# Passo entre duas perguntas pela caixa do Jackstraw. O mesmo do ciclo da morte
# (`bot/morte.PASSO_DA_ESPERA`), que pergunta pela vida no mesmo instante: cada
# pergunta é uma captura e um template, e 0,3 s faz ~7 delas nos 2 s.
PASSO_PELO_JACKSTRAW = 0.3

# Do CENTRO do template do convite até o "Ok" dele.
#
# `find_template` devolve o centro do casamento; o template é a fileira dos dois
# botões (recortada de `data/templates/entrada/reviveu.png`), e o "Ok" fica à
# esquerda do centro dela. Medido no recorte: template de 240x30, "Ok" centrado
# em (50, 14) dentro dele, centro em (120, 15).
DO_CENTRO_ATE_O_OK = (-70, -1)

# Limiar do casamento do convite. Mais exigente que o limiar geral de telas
# (0.85 é o do login) porque o custo do falso positivo aqui é um clique numa
# janela que talvez seja a OUTRA -- e a outra tira o personagem do spot.
LIMIAR_DO_CONVITE = 0.9

# SÓ OS BOTÕES CASAM, nunca a faixa entre eles (06/12/2026, Damage no Flower
# Aroma). O recorte do template pegou, entre o "Ok" e o "Cancel", o texto da
# caixa de morte que fica ATRÁS do convite. Com o convite numa altura diferente
# da do recorte, o texto de trás muda e o template inteiro casou 0,80: o
# convite ficou 25 s na tela sem clique. Medido no vídeo da sonda `observar`:
# os dois botões casam 0,95 e 0,97 com o convite; sem convite (só a caixa de
# morte, ou de pé) o "Ok" casa até 0,72 e o "Cancel" até 0,11.
# (y0, y1, x0, x1) dentro do template de 240x30.
BOTAO_OK_DO_CONVITE = (4, 26, 4, 74)
BOTAO_CANCEL_DO_CONVITE = (4, 26, 150, 236)
# Folga na procura do "Cancel" em volta de onde ele tem de estar.
FOLGA_DO_CANCEL = 3

_BIBLIOTECA: TemplateLibrary | None = None
_CONVITE = None            # o template do convite, carregado UMA vez
_AVISOU_SEM_CONVITE = False


def _ok_da_ancora(quadro, chave: str) -> tuple[int, int] | None:
    """O "Ok" da caixa `chave` de `TEMPLATE_ANCHORS`, achada no quadro, ou None."""
    global _BIBLIOTECA
    if _BIBLIOTECA is None:
        _BIBLIOTECA = TemplateLibrary(Path("data") / "templates")
    nome, deslocamentos = TEMPLATE_ANCHORS[chave]
    template = _BIBLIOTECA.load(nome)
    if quadro is None or template is None:
        return None
    caixa = find_template(quadro, template, threshold=ANCHOR_THRESHOLD)
    if caixa is None:
        return None
    dx, dy = deslocamentos["ok"]
    return caixa[0] + dx, caixa[1] + dy


def ok_do_jackstraw(quadro) -> tuple[int, int] | None:
    """O "Ok" da caixa do JACKSTRAW, ou None se ela não está na tela.

    O item revive no ponto de nascimento mais próximo SEM perder Exp -- melhor
    que o "Ok" comum, que revive no lugar perdendo mais. Achado pelo TEXTO
    (`TEMPLATE_ANCHORS["jackstraw"]`): a fileira de botões é igual à do convite
    da Fada, e quem procura o convite usa isto para não confundir os dois.
    """
    return _ok_da_ancora(quadro, "jackstraw")


def ok_da_saddle(quadro) -> tuple[int, int] | None:
    """O "Ok" da caixa da SADDLE SKILL (Born of Fire), ou None.

    Revive NO LUGAR e sem perder Exp, pela sela da montaria. Só o APP aceita
    (`aceitar_saddle`), na ordem do usuário (16/10/2026): *"depois do Jackstraw e
    antes do Ok comum"* -- corrigido no mesmo dia: ANTES do Jackstraw, por
    ser de graça (ver `_a_melhor_caixa`). Mesma fileira Ok/Cancel do convite.

    A ÂNCORA (`TEMPLATE_ANCHORS["saddle"]`), medida no print de morte de
    16/10/2026: a moldura é a do Jackstraw, então o recorte é na MESMA janela
    (390,189, 196x18) e o "Ok" no mesmo deslocamento (-50,+137). O texto casa
    1,0 nela, 0,46 no Jackstraw e 0,61 na comum; o convite da Fada casa 0,976.
    """
    return _ok_da_ancora(quadro, "saddle")


def outra_caixa_de_reviver(quadro) -> bool:
    """Há na tela uma caixa do JOGO com a fileira Ok/Cancel do convite da Fada?

    O "Delete Confirm" do deletador entrou em 06/12/2026: desde que o convite
    casa só pelos botões, os dele casam 0,997/0,986, e o Ok ali APAGA o item.
    """
    return (ok_do_jackstraw(quadro) is not None or ok_da_saddle(quadro) is not None
            or _ok_da_ancora(quadro, "delete_confirm") is not None)


def ok_do_convite_da_fada(hwnd: int, log=None) -> tuple[int, int] | None:
    """Onde clicar para ACEITAR o reviver da Fada, ou `None` se não há convite.

    PROMOVIDO de `AccountSupervisor.achar_o_convite_de_reviver` (22/10/2026): o
    PCP precisa da mesma pergunta e não tem o supervisor. O supervisor segue com
    o método, que agora só chama esta função.

    ESTA É A ÚNICA LEITURA DE TELA DO CICLO DA MORTE, e ela existe porque as
    duas janelas ficam a 133 px uma da outra: a de trás ("revive at birth
    place") tira o personagem do spot e cobra mais Exp. Clique cego ali é
    caro demais; o template é o que separa uma da outra.

    O ponto devolvido é o do "Ok" do convite, calculado a partir de ONDE o
    template casou -- e não de uma coordenada fixa. Assim o clique acompanha
    a janela em vez de depender da aritmética de quem recortou o print.
    """
    global _CONVITE, _AVISOU_SEM_CONVITE
    if _CONVITE is None:
        _CONVITE = TemplateLibrary(
            Path("data") / "templates" / "entrada").load("convite_reviver.png")
        if _CONVITE is None:
            if log is not None and not _AVISOU_SEM_CONVITE:
                _AVISOU_SEM_CONVITE = True
                log.warning(
                    "Sem o template do convite de reviver — não vou clicar às "
                    "cegas numa tela com dois Ok.")
            return None
    quadro = capture_window(hwnd)
    if quadro is None:
        return None
    # AS CAIXAS DO JACKSTRAW E DA SADDLE TÊM A MESMA FILEIRA Ok/Cancel (o
    # template casa ~0,976 nelas, 13 e 16/10/2026): com o texto, não é a Fada.
    if outra_caixa_de_reviver(quadro):
        return None
    centro = _centro_pelos_botoes(quadro, _CONVITE)
    if centro is None:
        return None
    return (centro[0] + DO_CENTRO_ATE_O_OK[0],
            centro[1] + DO_CENTRO_ATE_O_OK[1])


def _centro_pelos_botoes(quadro, convite) -> tuple[int, int] | None:
    """Centro do template do convite, casando o "Ok" e depois o "Cancel" ao lado."""
    y0, y1, x0, x1 = BOTAO_OK_DO_CONVITE
    achou = find_template(quadro, convite[y0:y1, x0:x1], threshold=LIMIAR_DO_CONVITE)
    if achou is None:
        return None
    # Canto do template inteiro, a partir do centro do "Ok".
    canto = (achou[0] - (x1 - x0) // 2 - x0, achou[1] - (y1 - y0) // 2 - y0)
    cy0, cy1, cx0, cx1 = BOTAO_CANCEL_DO_CONVITE
    f = FOLGA_DO_CANCEL
    regiao = (canto[0] + cx0 - f, canto[1] + cy0 - f, cx1 - cx0 + 2 * f, cy1 - cy0 + 2 * f)
    if find_template(quadro, convite[cy0:cy1, cx0:cx1], threshold=LIMIAR_DO_CONVITE,
                     region=regiao) is None:
        return None
    altura, largura = convite.shape[:2]
    return canto[0] + largura // 2, canto[1] + altura // 2


def ok_da_caixa_de_reviver(hwnd: int, reserva: tuple[int, int] | None,
                           log=None, ctx=None,
                           aceitar_saddle: bool = False,
                           pelo_jogo: Callable[[], bool] | None = None,
                           ) -> tuple[int, int] | None:
    """Onde clicar para reviver SOZINHO: Saddle (APP e HH), Jackstraw, "Ok" comum.

    A ORDEM É DO USUÁRIO (13/10/2026): *"se tem fada o aceitar da fada é
    prioridade, se não o jack é prioridade e por último o ok comum"*. A Fada é
    resolvida antes de chegar aqui (`CicloDaMorte._esperar_a_fada`).

    13/10/2026: toda janela do jogo se move (usuário). As caixas são achadas
    pelo texto. SEM captura vale `reserva` (o ponto fixo de sempre): não sei não
    cancela, e recusar deixaria a conta morta -- `None` aí é "não clique às
    cegas", o que as repetições pedem. Com captura e sem caixa, None -- quem
    chama não clica (a caixa já pode ter fechado, e clique esquerdo em
    personagem vivo anda); a morte é relida no ciclo seguinte.

    `ctx` (o `BotContext`, ou o mínimo que `espera.ate` pede) liga a espera
    pelo Jackstraw depois da contagem -- ver `ESPERA_PELO_JACKSTRAW`. Sem ele,
    a decisão é só a do quadro de agora.

    `pelo_jogo` (11/12/2026): quando a resposta seria o "Ok" COMUM, ele é
    tentado antes -- `True` = o jogo já reviveu e não há o que clicar (`None`).
    Saddle e Jackstraw nunca passam por ele: a ordem do usuário continua.
    """
    def comum_ou_jogo(ponto):
        return None if ponto is not None and pelo_jogo and pelo_jogo() else ponto

    quadro = capture_window(hwnd)
    if quadro is None:
        return comum_ou_jogo(reserva)
    melhor = _a_melhor_caixa(quadro, aceitar_saddle)
    if melhor is None:
        comum = _ok_da_ancora(quadro, "revive")
        if comum is None or ctx is None:
            return comum_ou_jogo(comum)
        melhor = _esperar_a_melhor_caixa(hwnd, ctx, aceitar_saddle)
        if melhor is None:
            if log is not None:
                log.info("Sem Saddle nem Jackstraw em %.0fs depois da contagem "
                         "— Ok comum.", ESPERA_PELO_JACKSTRAW)
            return comum_ou_jogo(comum)
    nome, ok = melhor
    if log is not None:
        log.info("%s na tela — aceito (Ok em %s).", nome, ok)
    return ok


def _a_melhor_caixa(quadro, aceitar_saddle: bool):
    """(nome, Ok) da caixa que vence no quadro, ou None.

    A SADDLE VEM ANTES DO JACKSTRAW (correção do usuário, 16/10/2026): *"é algo
    de graça, enquanto o jackstraw é um item que gasta 1x a cada vez"*. Só no
    APP e na HH (`aceitar_saddle`); a BC segue Jackstraw → Ok comum.
    """
    if aceitar_saddle:
        saddle = ok_da_saddle(quadro)
        if saddle is not None:
            return "Saddle skill (revive no lugar, de graça, sem perder Exp)", saddle
    jackstraw = ok_do_jackstraw(quadro)
    if jackstraw is not None:
        return "Jackstraw (revive no ponto de nascimento, sem perder Exp)", jackstraw
    return None


def _esperar_a_melhor_caixa(hwnd: int, ctx, aceitar_saddle: bool):
    """Pergunta pela Saddle/Jackstraw até `ESPERA_PELO_JACKSTRAW`. Sai no instante
    em que uma aparece (elas abrem POR CIMA da comum, às vezes depois dela);
    `None` = nenhuma veio (sem o item, ou a skill não está disponível)."""
    achado: list = []

    def apareceu() -> bool:
        melhor = _a_melhor_caixa(capture_window(hwnd), aceitar_saddle)
        if melhor is not None:
            achado.append(melhor)
        return melhor is not None

    espera.ate(apareceu, ctx=ctx, teto=ESPERA_PELO_JACKSTRAW,
               passo=PASSO_PELO_JACKSTRAW, o_que="saddle/jackstraw")
    return achado[0] if achado else None
