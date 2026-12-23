"""A barra de atalhos tem que estar na PÁGINA 1 -- a regra, sem contexto.

=========================================================================
POR QUE ISTO EXISTE
=========================================================================

O jogo tem três páginas de barra de atalhos, e uma bola verde no meio do
rodapé mostra em qual está: 1, 2 ou 3. As teclas que o usuário configurou no
bot (skills, montaria, pet, poções, inventário) apontam para os slots da
PÁGINA 1. Com a barra em outra página a MESMA tecla dispara outra coisa -- e o
bot não tem como perceber, porque ele aperta a tecla e segue.

=========================================================================
POR QUE ISTO MORA NO `core/`
=========================================================================

**DEPENDÊNCIA CRUZADA -- leia antes de mexer.**

Isto nasceu em `bot/hotbar.py`, no farm da cave. Mas a pergunta que ele
responde é sobre o JOGO ("em que página está a barra?"), não sobre o que um
ecossistema faz -- e o modo APP precisa da mesma resposta. Enquanto morava no
`bc/`, o `supervisor` tentava importá-lo de `bot/` e falhava calado: 44 vezes
no log de 31/08 a 01/09/2026 o modo APP rodou com a barra na página que
estivesse, apertando slots errados sem ninguém perceber (era só um
`log.warning` dentro de um `except`).

- **Quem usa:** `bot/bc/hotbar.garantir_pagina_1` (o farm, com recarga) e
  `bot/supervisor._rodar_modo_app` (a macro de teclado, sem `BotContext`).
- **O que NÃO subiu, e por quê:** `garantir_pagina_1` fica no `bc/`, porque
  depende de `BotContext` -- e `core/` nunca importa de `bot/`. A recarga
  (`RECARGA`, `_ultimo_reset`) é estado do farm e fica junto dela.

=========================================================================
POR QUE CLICAR EM VEZ DE LER
=========================================================================

Dá para LER a página: a bola tem o dígito, e medindo os prints do usuário a
máscara da tinta (os pixels azuis sobre o verde) separa 1, 2 e 3 com folga
grande -- margem de 0,60 a 0,77. Casar a bola INTEIRA não serve: a moldura
dourada domina a correlação e a margem cai para 0,037, que é o mesmo tipo de
margem que produziu falso positivo no `package_courage`.

Mas ler não se paga aqui, e o motivo é uma propriedade do botão: ele SOBE e
PARA no 1. De 3 vai 3→2→1; de 2 vai 2→1→1; no 1 fica no 1. Clicar duas vezes
leva para a página 1 de qualquer lugar, inclusive já estando nela, sem efeito
colateral. Com isso a leitura só serviria para economizar dois cliques -- e
não existiria reconhecimento que pudesse errar.

São dois cliques (~60 ms) contra ~11 ms de leitura, mais três templates, uma
regra de cor e uma margem para dar errado.

O QUE SE PERDE, e vale saber: o log não diz em que página a barra ESTAVA, só
que o bot corrigiu. Se um dia interessar medir a frequência do problema, é só
ler o dígito antes de clicar -- as medições estão aqui em cima.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from .client_gate import USE_FAUSTO_LOGIC, get_gate

# Três páginas: do pior caso (página 3) até a 1 são dois cliques para cima.
CLIQUES_PARA_VOLTAR_A_PAGINA_1 = 2

# Entre um clique e o outro. Curto porque os cliques vão POSTADOS na mesma fila
# (FIFO): o jogo os processa na ordem enviada, sem um atropelar o outro.
ENTRE_CLIQUES = 0.025

# ===========================================================================
# DEPOIS DE CHEGAR NA PÁGINA 1, ANTES DE DEVOLVER
# ===========================================================================
#
# "O cliente processou a mensagem" NÃO É "a barra já está desenhada na página
# 1". A mensagem é tratada no WndProc; a barra troca no quadro seguinte. Quem
# apertava um slot no mesmo instante apertava contra a página velha.
#
# MEDIDO NO LOG EM 27/08/2026 (`logs/dev/blazes-dev.jsonl`, conta `conta01`, três
# ocorrências idênticas):
#
#     -0.0s  Barra de atalhos na página 1 por tecla (invocar o pet)
#     +0.0s  Alimentando o pet (a cada 56 min)     <- '6' no mesmo instante
#
# Zero milissegundo entre a troca de página e o slot. Os outros consumidores
# sobrevivem a isso porque INSISTEM e CONFEREM (a montaria repete a tecla até a
# memória confirmar, a poção até o HP subir); os dois que apertam UMA vez e
# acreditam -- comida do pet e buffs -- comiam a corrida em silêncio.
#
# O NÚMERO NÃO É MEDIDO AINDA. É o menor valor que ainda é maior que um quadro
# em qualquer máquina razoável (60 fps = 16,7 ms), e é pago no MOMENTO-CHAVE, não
# no laço: `garantir_pagina_1` roda algumas vezes por run.
#
# COMO MEDIR: aperte a página 3, chame `ir_para_a_pagina_1` e leia o dígito da
# bola (o cabeçalho deste módulo tem as máscaras) baixando este valor até o
# dígito voltar a sair errado.
ASSENTAR_A_PAGINA = 0.08

# PERGUNTAR ANTES DE AGIR (14/12/2026): o jogo diz qual página está visível
# (`MainBarShortcutGroup1..3`, o mesmo Lua de `usar_pelo_jogo`). Medido na
# Igni004: "1" na página 1. Já na 1, nada se clica nem se aperta; sem leitura
# (gate fora, erro), age como sempre. False = sempre age, como antes.
PAGINA_PELO_JOGO = True
_PAGINA_VISIVEL = (
    "(function() for g = 1, 3 do "
    "local G = uiGetglobal('layWorld.frmSystemButtonEx.MainBarShortcutGroup' .. g) "
    "if G and G:getVisible() then return g end end return 0 end)()"
)


def pagina_pelo_jogo(pid: int | None, freio=None) -> int | None:
    """A página visível da barra (1..3) pelo jogo; `None` = não sei."""
    if not (PAGINA_PELO_JOGO and USE_FAUSTO_LOGIC and pid):
        return None
    gate, _erro = get_gate(pid)
    if gate is None:
        return None
    if freio is None:
        from .tab_pelo_jogo import _SemBotContext  # o freio sem BotContext
        freio = _SemBotContext()
    valor, _erro = gate.lua_value(_PAGINA_VISIVEL, ctx=freio)
    return int(valor) if valor in ("1", "2", "3") else None


def ir_para_a_pagina_1(
    clicar: Callable[[tuple[int, int]], None],
    ponto: tuple[int, int],
    esperar: Callable[[float], None] | None = None,
    apertar: Callable[[str], None] | None = None,
    tecla: str = "",
    pid: int | None = None,
    freio=None,
) -> str:
    """Leva a barra para a página 1. Devolve como foi, para o log.

    Com `pid`, pergunta antes ao jogo (`pagina_pelo_jogo`): já na página 1
    devolve `"já estava"` sem tocar em nada; depois de agir, confere de novo.

    DOIS CAMINHOS, e o de tecla é melhor por ir DIRETO ao destino. O clique
    precisa de dois toques justamente porque só sabe subir um degrau por vez
    (3→2→1); a tecla da página 1 é um toque, sempre, de onde quer que esteja.

    O clique continua sendo o padrão porque não depende de configuração: quem
    não tiver a tecla configurada segue com o comportamento medido de sempre.

    Recebe FUNÇÕES em vez de um contexto para poder ser usada pelo modo APP,
    que roda fora do `BotContext` -- é isso que o faz funcionar justamente
    quando a leitura de memória não funciona.
    """
    def _esperar(segundos: float) -> None:
        if esperar is not None:
            esperar(segundos)
        else:
            time.sleep(segundos)

    antes = pagina_pelo_jogo(pid, freio) if pid else None
    if antes == 1:
        return "já estava"

    if tecla and apertar is not None:
        apertar(tecla)
        como = "tecla"
    else:
        for i in range(CLIQUES_PARA_VOLTAR_A_PAGINA_1):
            clicar(ponto)
            if i + 1 < CLIQUES_PARA_VOLTAR_A_PAGINA_1:
                _esperar(ENTRE_CLIQUES)
        como = "clique"
    # ASSENTA ANTES DE DEVOLVER -- ver `ASSENTAR_A_PAGINA`. Sem isto quem
    # aperta um slot logo depois aperta contra a página velha.
    _esperar(ASSENTAR_A_PAGINA)
    if antes is None:
        return como
    depois = pagina_pelo_jogo(pid, freio)
    return f"{como}, da página {antes}" + ("" if depois in (1, None) else
                                            f" (o jogo ainda mostra a {depois})")


# ===========================================================================
# SKILL SEM TECLA (pedido do usuário, 11/12/2026)
# ===========================================================================
#
# A tecla `1`..`9`,`0` é o botão `btShortcut1..10` da barra principal visível, e
# apertá-la faz o jogo chamar `uiSkill_ReleaseSkill(<classe do botão>, 0, 1)`
# (escuta da conta09, 11/12/2026). O bot chama o mesmo, pelo ClientGate, SÓ
# quando o botão guarda uma SKILL: item fica na tecla, porque o gate que estoura
# o tempo depois de rodar faria a tecla de reserva gastar o item de novo (na
# skill, o segundo uso cai na recarga). Medido ao vivo na conta02 com alvo:
# 601 pelo botão e 605 pelo índice saíram (máscara 0 -> ~0,6-0,97).
# False = só a tecla, como antes.
SKILL_PELO_JOGO = True
# Tecla cujo botão NÃO é skill (poção, item, vazio) vai direto pela tecla por
# este tempo: a poção de emergência não espera o gate (até 2 s com o cliente
# congelado). Não é medição de jogo: é quanto a barra pode mudar sem o bot ver.
RELER_O_BOTAO_DEPOIS_DE = 60.0
_nao_e_skill: dict[tuple[int, str], float] = {}

_SKILL_DO_BOTAO = (
    "(function() for g = 1, 3 do "
    "local G = uiGetglobal('layWorld.frmSystemButtonEx.MainBarShortcutGroup' .. g) "
    "if G and G:getVisible() then local b = SAPI.GetChild(G, 'btShortcut%d') "
    "if b and b:Get(EV_UI_SHORTCUT_TYPE_KEY) == EV_SHORTCUT_OBJECT_SKILL then "
    "local c = b:Get(EV_UI_SHORTCUT_CLASSID_KEY) "
    "if c and c ~= 0 then uiSkill_ReleaseSkill(c, 0, 1) return 1 end end "
    "return 0 end end return 0 end)()"
)


def usar_pelo_jogo(ctx, tecla: str) -> bool:
    """Usa a skill da tecla pelo jogo. True = usou; False = vá pela tecla.

    shortcut: só as teclas padrão da barra principal (`1`..`0`); tecla
    remapeada no jogo ou de outra barra vai pela tecla, até medir as outras.
    """
    if not (SKILL_PELO_JOGO and USE_FAUSTO_LOGIC and len(tecla) == 1 and tecla.isdigit()):
        return False
    # A skill de velocidade é a única que vale MONTADO, e o jogo devolve "usei" por
    # este caminho sem aplicar o efeito (15/12/2026: a tecla 8 da conta01, "acionada"
    # no log e a skill parada desde 11/12). Vai sempre pela tecla, como antes.
    if tecla == (getattr(ctx.settings.keys, "speed_skill", "") or ""):
        return False
    chave = (ctx.pid, tecla)
    if time.monotonic() - _nao_e_skill.get(chave, -RELER_O_BOTAO_DEPOIS_DE) < RELER_O_BOTAO_DEPOIS_DE:
        return False
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return False
    valor, _erro = gate.lua_value(_SKILL_DO_BOTAO % (int(tecla) or 10), ctx=ctx)
    if valor == "0":
        _nao_e_skill[chave] = time.monotonic()
    return valor == "1"
