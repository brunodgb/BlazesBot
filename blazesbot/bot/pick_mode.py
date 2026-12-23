"""O MODO DE PICK DO TIME -- o submenu "Pick Mode:" do menu do personagem.

DEPENDÊNCIA CRUZADA (promovido em 25/10/2026 de `bot/time_do_app.py`):
  * o APP põe o time em "Free" (`time_do_app` chama `pick_mode_free`);
  * o PCP põe o time em "Golden" (`pcp/loot.ligar_a_distribuicao_dourada`),
    com outro `deslocamento` dentro do MESMO submenu;
  * a CWC põe o time em "Dice" (`dice`) e rola cada dado (`rolar_os_dados`).
Mexer aqui mexe nos três. Subiu inteiro, sem deixar nada para trás: a
mecânica (clique direito no retrato, hover, prova pela região, clique) é a
mesma para qualquer item do submenu. Fica em `bot/` e não em `core/` porque
recebe o `BotContext` (coords, input) e o `sup` do supervisor.
"""

from __future__ import annotations

# ===========================================================================
# PICK MODE: FREE -- o submenu que só abre com o mouse por cima
# ===========================================================================
#
# *"O líder deve clicar com o botão direito em si, como é feito com o 'Leave the
# team', mas tem que passar o mouse em cima do 'Pick Mode:' (pois o clique fecha
# o menu) e selecionar a opção 'Free', pois por padrão vem como 'Dice', o que
# não é interessante para os APP."* -- usuário, 15/09/2026.
#
# *"Estar como Free é primordial, pois senão os itens que caírem dos mobs não
# vão ser recolhidos."*
#
# O CLIQUE FECHA, O HOVER ABRE -- medido pelo usuário na mão. O bot nunca move o
# cursor físico, então o hover é `WM_MOUSEMOVE` sintético
# (`Input.passar_o_mouse`), o mesmo movimento que `_prime_cursor` já mandava
# antes de cada clique. Se o cliente ignorar o movimento sintético para abrir
# submenu, não há atalho: sem submenu não há "Free", e o bot desiste e registra.
#
# COMO SE SABE QUE O SUBMENU ABRIU, sem template: ele não existe em disco --
# `menu_leave_team.png` e `menu_team_up.png` são carregados pelo código e também
# não existem, e é por isso que aquelas coordenadas medidas são o mecanismo de
# verdade. Aqui a prova é a REGIÃO MUDAR entre o quadro de antes e o de depois
# do hover (`vision.regiao_mudou`): uma caixa opaca aparecendo sobre a cena 3D
# muda a região inteira.
#
# SEM PROVA, NENHUM CLIQUE. Clicar às cegas no meio da tela é o pior lugar para
# isso -- e errar a linha do submenu selecionaria "Dice" ou "Teamlead".

# Onde fica "Pick Mode:" no menu do próprio personagem.
#
# MESMA COLUNA do "Leave the team" (`coords.menu_leave_team`, x=82) -- os dois
# são linhas do mesmo menu. A diferença é só a altura, e ela vem do print do
# usuário: "Leave the team" é a 2ª linha e "Pick Mode:" é a 4ª, 24 px abaixo.
DESLOCAMENTO_DO_PICK_MODE = (0, 24)

# Do item "Pick Mode:" para dentro do submenu.
#
# SÓ EM X, e isso não é economia: no print do usuário o submenu abre ALINHADO
# com a linha, e "Free" é o PRIMEIRO item -- na mesma altura do hover. Deduzir
# a altura do "Free" seria um segundo palpite, e errá-lo selecionaria "Dice".
# Mantendo o Y do hover, o único número medido é o quanto andar para a direita.
DESLOCAMENTO_DO_FREE = (150, 0)

# A região onde o submenu aparece, relativa ao ponto do hover.
# (dx, dy, largura, altura) -- cobre a caixa inteira com folga.
REGIAO_DO_SUBMENU = (100, -10, 110, 60)

# TETO da espera pelo menu e pelo submenu aparecerem. TETO, não gasto: quem
# espera PERGUNTA (`espera.ate`) e sai no instante em que a região muda.
TETO_DO_MENU = 0.8
PASSO_DO_MENU = 0.06

# Tentativas de abrir o submenu antes de desistir nesta montagem.
TENTATIVAS_DO_PICK_MODE = 2


# PELO JOGO PRIMEIRO (05/12/2026, do WBOT): `c2s_team_set_attrib(1, n)` pelo
# ClientGate, sem menu, hover nem imagem. O clique abaixo fica de RESERVA, e é
# o único caminho de modo sem valor medido (o "Golden" do PCP).
PICK_MODE_PELO_JOGO = True   # medido 05/12/2026: o chat confirmou "Dice" e "Free"


def _pelo_jogo(ctx, modo: str) -> bool:
    """`True` = o jogo aceitou o pedido do modo pelo ClientGate."""
    from ..core.client_gate import get_gate
    from ..core.client_gate_commands import PICK_MODE

    if not PICK_MODE_PELO_JOGO or modo not in PICK_MODE:
        return False
    gate, erro = get_gate(ctx.pid)
    ok, erro = (gate.team_pick_mode(PICK_MODE[modo], ctx=ctx) if gate is not None
                else (False, erro))
    if ok:
        ctx.log.info("Pick Mode: '%s' pelo jogo (ClientGate).", modo)
    else:
        ctx.log.info("Pick Mode: pelo jogo falhou (%s); vou pelo menu.", erro)
    return ok


def _ponto(base: tuple[int, int], desloc: tuple[int, int]) -> tuple[int, int]:
    return (base[0] + desloc[0], base[1] + desloc[1])


def pick_mode_free(sup, ctx, deslocamento: tuple[int, int] = DESLOCAMENTO_DO_FREE,
                   modo: str = "Free") -> bool:
    """Põe o modo de pick do time em Free. `True` = cliquei no Free.

    NUNCA LEVANTA e nunca clica sem prova. Falhar aqui custa o loot dividido no
    dado; clicar errado custa o modo trocado para pior.

    DEPENDÊNCIA CRUZADA: `deslocamento` e `modo` existem para o PCP (22/10/2026),
    que escolhe outro item do MESMO submenu ("Golden") com a mesma mecânica de
    hover, prova pela região e clique. Os padrões são os do APP e o comportamento
    dele não mudou. `sup` só precisa de `stop_event` e `log`, o que o `ctx` também
    tem -- o PCP passa o próprio `ctx` nos dois.
    """
    from ..core import espera
    from ..core.vision import capture_window, regiao_mudou

    if _pelo_jogo(ctx, modo):
        return True
    item = _ponto(ctx.coords.menu_leave_team, DESLOCAMENTO_DO_PICK_MODE)
    alvo = _ponto(item, deslocamento)
    regiao = (item[0] + REGIAO_DO_SUBMENU[0], item[1] + REGIAO_DO_SUBMENU[1],
              REGIAO_DO_SUBMENU[2], REGIAO_DO_SUBMENU[3])

    def _apareceu(antes, onde) -> bool:
        """A região MUDOU desde `antes`? É a pergunta que substitui a espera.

        Sem template para o menu de contexto (nenhum existe em disco), a prova
        de que algo abriu é a região deixar de ser o que era.
        """
        return regiao_mudou(antes, capture_window(ctx.hwnd), onde)

    regiao_do_menu = (ctx.coords.own_portrait[0], ctx.coords.own_portrait[1],
                      160, 120)

    for tentativa in range(1, TENTATIVAS_DO_PICK_MODE + 1):
        if sup.stop_event.is_set():
            return False
        try:
            sem_menu = capture_window(ctx.hwnd)
            ctx.right_click(ctx.coords.own_portrait)
            if not espera.ate(lambda: _apareceu(sem_menu, regiao_do_menu),
                              ctx=ctx, teto=TETO_DO_MENU, passo=PASSO_DO_MENU,
                              o_que="o menu do próprio personagem abrir"):
                sup.log.info("Pick Mode: o menu não abriu (tentativa %s de %s).",
                             tentativa, TENTATIVAS_DO_PICK_MODE)
                continue

            antes = capture_window(ctx.hwnd)
            if not ctx.input.passar_o_mouse(item[0], item[1]):
                sup.log.info("Pick Mode: a janela recusou o movimento do mouse.")
                return False

            if not espera.ate(lambda: _apareceu(antes, regiao),
                              ctx=ctx, teto=TETO_DO_MENU, passo=PASSO_DO_MENU,
                              o_que="o submenu do Pick Mode abrir"):
                sup.log.info(
                    "Pick Mode: o submenu não abriu com o mouse por cima "
                    "(tentativa %s de %s).", tentativa, TENTATIVAS_DO_PICK_MODE)
                continue

            sup.log.info("Pick Mode: submenu aberto; clicando em '%s' em %s.",
                         modo, alvo)
            ctx.click(alvo)
            return True
        except Exception as exc:
            sup.log.warning("Pick Mode: falhou (%s).", exc)
            return False

    sup.log.warning(
        "Pick Mode: desisti depois de %s tentativas. O time fica no modo que "
        "estiver -- se for 'Dice', o loot dos mobs não é recolhido.",
        TENTATIVAS_DO_PICK_MODE)
    return False


def dice(ctx) -> bool:
    """Põe o saque do time em Dice, só pelo jogo: sem ponto medido para o menu."""
    return _pelo_jogo(ctx, "Dice")


# O botão de rolar das janelas de dado abertas (`frm_itemroll_ex.lua` do cliente): marca
# `bRoll` e esconde a janela, e é o esconder que manda o pedido. Volta "N/item/item".
_ROLAR = (
    "(function() local n, s = 0, '' for i = 1, 10 do "
    "local f = uiGetglobal('layWorld.lbLayerRollItem.frmRollItem' .. i) "
    "if f and f:getVisible() then "
    "local _, nome = uiRollItem_GetItemInfo(f:Get('npcOid'), f:Get('dropId')) "
    "n = n + 1 s = s .. '/' .. tostring(nome) "
    "layWorld_lbLayerRollItem_frmRollItem_btRoll_OnLClick({getParent = function() return f end}) "
    "end end return n .. s end)()"
)


def rolar_os_dados(ctx) -> int:
    """Rola TODAS as janelas de dado abertas, sem clique. Devolve quantas foram."""
    from ..core.client_gate import get_gate

    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return 0
    valor, erro = gate.lua_value(_ROLAR, ctx=ctx)
    if valor is None:
        ctx.log.debug("Dado: o jogo não respondeu (%s).", erro)
        return 0
    quantos, *itens = valor.split("/")
    if itens:
        ctx.log.info("Dado: rolei %s item(ns): %s.", quantos, ", ".join(itens))
    return len(itens)
