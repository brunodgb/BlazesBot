"""Comprar do NPC pela MEMÓRIA (interface Lua do jogo), sem clicar na loja.

POR QUE EXISTE (usuário, 22/11/2026: "toda e qualquer interação com NPC tem que
ser pela memória (...) diminuir os cliques ao mínimo necessário"). A compra por
clique abre o diálogo, clica a opção, acha a janela Buy por imagem e clica o
item e o botão. O jogo expõe o mesmo pela interface (`docs/LUA-DO-CLIENTE.md`,
seção "Loja, bolsa e NPC sem tela"):

    npc_shop:buy?owner_table_id=T&owner_object_id=N   abre a loja (GHTTP)
    NNpcShopExInfo                                     o que a loja vende
    layWorld_frmNpcShopEx_btnCustom_OnRClick(botão)    marca o item (= o clique)
    layWorld_frmNpcShopEx_btBuy(nil)                   compra e fecha

Só funções da própria tela: `uiBusiness*` com argumento adivinhado não (em
22/11/2026 um `uiTask*` assim derrubou a conexão). A prova é o DINHEIRO, que caiu,
ou o ITEM, que aumentou na bolsa: logo depois de vender, o crédito da venda chega no
meio da conferência e esconde o gasto (7 de 38 compras da HH em 22/12/2026). None = nada foi comprado, o chamador pode comprar pelos cliques; False =
o Buy FOI apertado e o dinheiro não confirmou, e comprar de novo na mesma hora
arriscaria pagar duas vezes.

DEPENDÊNCIA CRUZADA: o Hollow (`conversa_com_npc.Loja`: Return Charm no Rich Man,
Energy Charm no Immortal Lee), a BC (`bc/vendor.buy_supplies`: Return Charm) e a
HH (`hh/vendedor.repor_pocoes`: a poção mais forte da loja, `o_ultimo`). Mora em
`bot/` porque comprar é sobre o JOGO.
"""
from __future__ import annotations

from ..core import bolsa_pela_memoria, espera
from ..core.client_gate import USE_FAUSTO_LOGIC, get_gate
from .dialogo_pela_memoria import id_do_npc

# Caminho fora de uso vira interruptor, não comentário: False = só cliques.
COMPRAR_PELA_MEMORIA = True

TETO_DA_LOJA = 2.0
TETO_DO_DINHEIRO = 2.0
PASSO_DA_COMPRA = 0.05
# Teto e passo da procura do item na lista da loja (sem medição: a 1ª tentativa
# no Rich Man, 23/11/2026, não achou o item, e não se sabe se a lista demora).
TETO_DO_ITEM_NA_LOJA = 1.5
PASSO_DO_ITEM_NA_LOJA = 0.25

_LOJA_ABERTA = 'uiGetglobal("layWorld.frmNpcShopEx"):getVisible()'
_DINHEIRO = '(function() local a, b = uiGetMyInfo("Money") return (a or 0) + (b or 0) end)()'
# Acha o item pelo nome, marca `vezes` (como o clique direito no item) e compra.
# Devolve o índice achado (base 0) ou "sem:<itens na loja>:<nomes>" -- o
# diagnóstico de 23/11/2026, quando o Return Charm não foi achado no Rich Man e
# ninguém sabia se a lista vinha vazia ou com outro nome.
# `NNpcShopExInfo` é uma tabela de PÁGINAS de itens (`{1={...}, 2={}, 3={}}`,
# medido no Rich Man em 23/11/2026); `RealCount` é o índice dentro da página.
# Só a página 1 é a que abre: item em outra página devolve "pag<N>" e a compra
# segue pelos cliques.
_COMPRAR = (
    "(function() local k, n, s = -1, 0, '' "
    "for p, pg in pairs(NNpcShopExInfo or {}) do for _, it in pairs(pg) do n = n + 1 "
    "local c = uiItemGetItemClassInfoByTableIndex(it.TableID) "
    "s = s .. '|' .. tostring(c and c.Name) "
    "if c and c.Name == %(item)s then if p ~= 1 then return 'pag' .. p end "
    "k = it.RealCount break end end if k >= 0 then break end end "
    "if k < 0 then return 'sem:' .. n .. ':' .. s end "
    'local b = uiGetglobal("layWorld.frmNpcShopEx.btnCustom" .. (k + 1)) '
    "for i = 1, %(vezes)d do layWorld_frmNpcShopEx_btnCustom_OnRClick(b) end "
    "layWorld_frmNpcShopEx_btBuy(nil) "
    "return k end)()"
)
# O ÚLTIMO da página 1 cujo nome começa com `item`: as poções de vida têm o mesmo
# ícone em todos os níveis e a mais forte é a última da grade (usuário, 03/11/2026).
_COMPRAR_O_ULTIMO = (
    "(function() local k, n, s = -1, 0, '' "
    "for p, pg in pairs(NNpcShopExInfo or {}) do for _, it in pairs(pg) do n = n + 1 "
    "local c = uiItemGetItemClassInfoByTableIndex(it.TableID) "
    "s = s .. '|' .. tostring(c and c.Name) "
    "if p == 1 and c and c.Name and string.find(c.Name, %(item)s, 1, true) == 1 "
    "and it.RealCount > k then k = it.RealCount end end end "
    "if k < 0 then return 'sem:' .. n .. ':' .. s end "
    'local b = uiGetglobal("layWorld.frmNpcShopEx.btnCustom" .. (k + 1)) '
    "for i = 1, %(vezes)d do layWorld_frmNpcShopEx_btnCustom_OnRClick(b) end "
    "layWorld_frmNpcShopEx_btBuy(nil) "
    "return k end)()"
)


def _lua_texto(texto: str) -> str:
    return '"' + texto.replace("\\", "\\\\").replace('"', '\\"') + '"'


def comprar(ctx, nome_do_npc: str, item: str, vezes: int,
            o_ultimo: bool = False) -> bool | None:
    """Compra `item` (`vezes` marcações). Com `o_ultimo`, `item` é o começo do nome
    e vale o último da loja. True = comprou, provado; False = apertou Buy (ou não se
    sabe) e não confirmou; None = nada foi comprado."""
    if not (COMPRAR_PELA_MEMORIA and USE_FAUSTO_LOGIC):
        return None
    npc = id_do_npc(ctx, nome_do_npc)
    gate, _erro = get_gate(ctx.pid) if npc is not None else (None, None)
    if gate is None:
        return None
    tabela, erro = gate.lua_value(f"uiNpcDialogGetNpcTableInfoByObjectId({npc})", ctx=ctx)
    dinheiro = gate.lua_value(_DINHEIRO, ctx=ctx)[0]
    if not (tabela or "").isdigit() or not (dinheiro or "").isdigit():
        ctx.log.info("Compra pela memória: sem a tabela do %s ou o dinheiro (%s); "
                     "vou pelos cliques.", nome_do_npc, erro or tabela)
        return None
    tinha = bolsa_pela_memoria.quantos_na_bolsa(ctx, item, prefixo=o_ultimo)
    gate.send_command(f"npc_shop:buy?owner_table_id={tabela}&owner_object_id={npc}", ctx=ctx)
    if not espera.ate(lambda: gate.lua_value(_LOJA_ABERTA, ctx=ctx)[0] == "true", ctx=ctx,
                      teto=TETO_DA_LOJA, passo=PASSO_DA_COMPRA, o_que="compra_pela_memoria.loja"):
        ctx.log.info("Compra pela memória: a loja do %s não abriu por comando; vou pelos "
                     "cliques.", nome_do_npc)
        return None
    modelo = _COMPRAR_O_ULTIMO if o_ultimo else _COMPRAR
    # A lista da loja pode chegar depois de a janela ficar visível: procura de
    # novo até o teto. Achar já compra, então só repete enquanto não achou.
    resposta: list = [None, None]

    def achou() -> bool:
        resposta[:] = gate.lua_value(modelo % {"item": _lua_texto(item), "vezes": vezes},
                                     ctx=ctx)
        return not (resposta[0] or "sem").startswith(("sem", "pag"))
    espera.ate(achou, ctx=ctx, teto=TETO_DO_ITEM_NA_LOJA, passo=PASSO_DO_ITEM_NA_LOJA,
               o_que="compra_pela_memoria.item")
    indice, erro = resposta

    def comprou() -> bool:
        if int(gate.lua_value(_DINHEIRO, ctx=ctx)[0] or dinheiro) < int(dinheiro):
            return True
        tem = bolsa_pela_memoria.quantos_na_bolsa(ctx, item, prefixo=o_ultimo)
        return tinha is not None and tem is not None and tem > tinha
    gastou = espera.ate(
        comprou, ctx=ctx, teto=TETO_DO_DINHEIRO, passo=PASSO_DA_COMPRA,
        o_que="compra_pela_memoria.dinheiro")
    depois = gate.lua_value(_DINHEIRO, ctx=ctx)[0]
    ctx.log.info("Compra pela memória: %s x%s no %s (índice %s) -> %s | dinheiro %s -> %s",
                 item, vezes, nome_do_npc, indice or erro,
                 "comprado" if gastou else "NÃO confirmado", dinheiro, depois)
    if not gastou and gate.lua_value(_LOJA_ABERTA, ctx=ctx)[0] == "true":
        gate.run_lua('uiGetglobal("layWorld.frmNpcShopEx"):Hide()', ctx=ctx)
    if not gastou and (indice or "").startswith(("sem", "pag")):
        return None   # o item não foi achado: o Buy não foi apertado
    return bool(gastou)
