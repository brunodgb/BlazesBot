"""Vender ao NPC pela MEMÓRIA (interface Lua do jogo), sem clicar nos slots.

POR QUE EXISTE (usuário, 14/11/2026: "tudo que der para ser feito pelo
ClientGate, faça"). A venda por clique dá até 90 cliques em passadas de 24 e
confere por imagem se o slot esvaziou. O jogo expõe ao Lua da interface a
mesma operação que esses cliques fazem (`docs/LUA-DO-CLIENTE.md`, seção
"Loja, bolsa e NPC sem tela"):

    npc_shop:sale?owner_table_id=T&owner_object_id=N   abre a janela de venda
    SaleShopExInfo                                     a GRADE dela, na ordem
    uiBusinessAddSaleItem(N, item)                     põe o item na lista
    uiBusinessSale(N)                                  vende a lista

A PROTEÇÃO É A MESMA DA VENDA POR CLIQUE, e é a regra que não pode mudar:
vende-se do slot `sell_start_slot` EM DIANTE da grade da janela de venda; os
slots 1..N-1 nunca entram na lista. A grade é lida de `SaleShopExInfo`, que é
de onde a própria janela desenha os slots -- não de `uiBusinessGetCanSaleItems`
à parte, para a ordem ser exatamente a que o clique veria. (Em 14/11/2026 um
teste que vendeu "tudo que o NPC aceita" levou a pilha de poções de uma conta.)

Tudo acontece DENTRO do jogo, num trecho Lua só: ler a grade, montar a lista e
vender. Qualquer passo que falhe devolve `None` e a venda segue pelos cliques.

DEPENDÊNCIA CRUZADA: BC (`bc/vendor`) e HH (`hh/vendedor`) usam este mixin.
Mora fora de `bot/vendedor.py` porque aquele arquivo está no teto de linhas.
O Hollow também chama `vender` (`bot/preparo_em_stone._abrir_vagas`).

A BOLSA DAQUI É A DA LUA (30/11/2026): "bolsa N -> N" são casas ocupadas por
`core/bolsa_pela_memoria.ocupadas_na_bolsa`. A `Memory.bag_count` de antes
mostrava "30 -> 30" na conta01 com a venda saindo, e a espera da bolsa baixar
estourava o teto à toa.
"""
from __future__ import annotations

import time

from ..core import espera, estrategias
from ..core.bolsa_pela_memoria import ocupadas_na_bolsa
from ..core.client_gate import USE_FAUSTO_LOGIC, get_gate
from .dialogo_pela_memoria import id_do_npc

# Caminho fora de uso vira interruptor, não comentário: False = só cliques.
VENDER_PELA_MEMORIA = True
CHAVE_DA_ESTRATEGIA = "venda.pela_memoria"

# A janela de venda abrir depois do comando, e a bolsa refletir a venda.
TETO_DA_JANELA_DE_VENDA = 2.0
# Quando o Cancel pega, a janela some em 0,06 s (614 vendas, 19 a 22/12/2026: p99
# 0,14 s). Em 38% delas o 1º foi ignorado, e a espera de 2 s só atrasava o 2º.
TETO_DE_CADA_CANCEL = 0.4
CANCELS_DA_VENDA = 5
TETO_DA_BOLSA_DEPOIS_DA_VENDA = 2.0
PASSO_DA_VENDA_PELA_MEMORIA = 0.05

# VENDER ATÉ ESVAZIAR (usuário, 15/11/2026: "é importante que venda todos os
# que tem para vender (...) tem que ter uma confirmação se vendeu tudo").
# Medido na conta01 (BC) em 15/11/2026: o `uiBusinessAddSaleItem` para de
# aceitar no 24º item ("24 de 44") e a bolsa caía só 10 por venda (60 -> 50,
# seis vendas seguidas); com UMA passada, sobravam até 34 vendáveis. Cada
# passada reabre a janela e reconta a grade; a última conta é a confirmação.
# Teto: 44 vendáveis (o maior medido) a 10 por passada = 5; 8 dá folga.
MAXIMO_DE_PASSADAS = 8
# Passadas seguidas sem a grade diminuir antes de desistir (a 1ª pode ser a
# grade ainda velha, logo depois da venda anterior).
PASSADAS_SEM_PROGRESSO = 2

_JANELA_ABERTA = 'uiGetglobal("layWorld.frmSaleShopEx"):getVisible()'

# Um trecho só, dentro do jogo: percorre a grade na ordem das páginas, pula os
# protegidos, lista o resto, vende e fecha a janela. Devolve
# "listados/total/TableIds dos vendáveis que estavam na grade".
_VENDER = (
    "(function() local n, v, ids = 0, 0, '' "
    "for p = 1, table.getn(SaleShopExInfo) do "
    "for i = 1, table.getn(SaleShopExInfo[p]) do n = n + 1 "
    "local o = SaleShopExInfo[p][i].ObjectId "
    "if n >= %(primeiro)d then "
    "local t = uiBusinessGetUserItemInfoByObjectId(o) "
    "ids = ids .. ((t and t.TableId) or '?') .. ',' "
    "if uiBusinessAddSaleItem(%(npc)d, o) then v = v + 1 end end end end "
    "if v > 0 then uiBusinessSale(%(npc)d) end "
    "layWorld_frmSaleShopEx_btCancel(nil) "
    'return v .. "/" .. n .. "/" .. ids end)()'
)


def _abrir_a_janela(ctx, gate, tabela: str, npc: int) -> str | None:
    """Abre a janela de venda por comando. Devolve o erro, ou None se abriu."""
    ok, erro = gate.send_command(
        f"npc_shop:sale?owner_table_id={tabela}&owner_object_id={npc}", ctx=ctx)
    if ok and espera.ate(
            lambda: gate.lua_value(_JANELA_ABERTA, ctx=ctx)[0] == "true",
            ctx=ctx, teto=TETO_DA_JANELA_DE_VENDA,
            passo=PASSO_DA_VENDA_PELA_MEMORIA, o_que="venda_pela_memoria.janela"):
        return None
    return erro or "sem resposta"


def _garantir_a_janela_fechada(ctx, gate) -> None:
    """A Sell some de vez antes de a rotina seguir. Medido no vídeo (28/11/2026,
    conta02): ela ficava ABERTA por cima do inventário e o deletador não achava
    os itens -- o `btCancel` da `_VENDER` roda uma vez e não confere."""
    for _ in range(CANCELS_DA_VENDA):
        if espera.ate(lambda: gate.lua_value(_JANELA_ABERTA, ctx=ctx)[0] != "true",
                      ctx=ctx, teto=TETO_DE_CADA_CANCEL,
                      passo=PASSO_DA_VENDA_PELA_MEMORIA,
                      o_que="venda_pela_memoria.fechar"):
            return
        ctx.log.debug("Venda pela memória: a janela de venda continua aberta; "
                      "cancelo de novo.")
        gate.lua_value("layWorld_frmSaleShopEx_btCancel(nil)", ctx=ctx)
    ctx.log.warning("Venda pela memória: a janela de venda não fechou.")


def _passada(ctx, gate, primeiro: int, npc: int) -> tuple[int, int, str] | None:
    """Lista até 24, vende e fecha. Devolve (listados, vendáveis na grade, TableIds)."""
    antes = ocupadas_na_bolsa(ctx)
    placar, erro = gate.lua_value(_VENDER % {"primeiro": primeiro, "npc": npc},
                                  ctx=ctx)
    try:
        listados, total, ids = (placar or "").split("/", 2)
        listados, total = int(listados), int(total)
    except ValueError:
        ctx.log.warning("Venda pela memória: o trecho de venda falhou (%s); vou "
                        "pelos cliques.", erro or placar)
        return None
    if listados and antes is not None:
        # Zero é leitura válida (bolsa vazia); só `None` é "sem leitura".
        espera.ate(lambda: (lido := ocupadas_na_bolsa(ctx)) is not None
                   and lido <= antes - listados,
                   ctx=ctx, teto=TETO_DA_BOLSA_DEPOIS_DA_VENDA,
                   passo=PASSO_DA_VENDA_PELA_MEMORIA,
                   o_que="venda_pela_memoria.bolsa")
    return listados, max(0, total - (primeiro - 1)), ids.rstrip(",")


def _ligada(janela) -> bool:
    return (VENDER_PELA_MEMORIA and USE_FAUSTO_LOGIC
            and janela._config_da_venda().sell_start_slot >= 1)


def pode_vender_pela_memoria(janela) -> bool:
    """A próxima venda vai pela memória? Quem anda até o NPC pergunta isto: pela
    memória a janela abre por comando e não precisa do ponto exato (21/11/2026)."""
    return _ligada(janela) and estrategias.da_conta(
        janela.ctx.account_login).vale(CHAVE_DA_ESTRATEGIA)


def vender(janela) -> int | None:
    """Vende do slot configurado em diante, em passadas, até a grade não ter
    mais vendável. Devolve quantos itens saíram da bolsa (pela memória), ou
    None se a venda pela memória não pôde ser feita.

    Passa por `core/estrategias`: três falhas seguidas nesta conta e a venda
    vai direto pelos cliques por um tempo, com nova tentativa sozinha depois.
    """
    if not _ligada(janela):
        return None
    ctx = janela.ctx
    est =estrategias.da_conta(ctx.account_login)
    if not est.vale(CHAVE_DA_ESTRATEGIA):
        ctx.log.info("Venda pela memória suspensa nesta conta (falhou %s vezes "
                     "seguidas); vou pelos cliques.", estrategias.FALHAS_PARA_SUSPENDER)
        return None
    comeco = time.monotonic()
    vendidos, desfecho = _vender_em_passadas(janela)
    # Só conta o que o método TENTOU: NPC fora da lista ou gate ausente não é
    # falha da venda pela memória (revisão de 16/11/2026). INCOMPLETA SEM
    # progresso nenhum é falha; COM progresso é sucesso -- suspender aí trocaria
    # 2 s de venda pela memória por ~90 cliques que deixam os mesmos itens (o
    # clique já falhou igual na conta01). O WARNING e o evento mostram o que sobrou.
    if desfecho != NAO_TENTOU:
        ok = desfecho == CONFIRMADA or (desfecho == INCOMPLETA and (vendidos or 0) > 0)
        est.resultado(CHAVE_DA_ESTRATEGIA, ok, time.monotonic() - comeco)
    return vendidos


NAO_TENTOU, FALHOU, INCOMPLETA, CONFIRMADA = "nao_tentou", "falhou", "incompleta", "confirmada"


def _vender_em_passadas(janela) -> tuple[int | None, str]:
    """O corpo da venda pela memória: (vendidos ou None, desfecho)."""
    ctx = janela.ctx
    primeiro = janela._config_da_venda().sell_start_slot
    npc = id_do_npc(ctx, janela.NOME_DO_VENDEDOR)
    gate, _erro = get_gate(ctx.pid) if npc is not None else (None, None)
    if gate is None:
        return None, NAO_TENTOU
    tabela, erro = gate.lua_value(
        f"uiNpcDialogGetNpcTableInfoByObjectId({npc})", ctx=ctx)
    if not (tabela or "").isdigit():
        ctx.log.info("Venda pela memória: sem a tabela do %s (%s); vou pelos "
                     "cliques.", janela.NOME_DO_VENDEDOR, erro or tabela)
        return None, FALHOU

    bolsa_antes = ocupadas_na_bolsa(ctx)
    ultimo, sem_progresso, listados_total, ids = None, 0, 0, ""
    for numero in range(1, MAXIMO_DE_PASSADAS + 1):
        erro = _abrir_a_janela(ctx, gate, tabela, npc)
        if erro:
            if numero == 1:
                ctx.log.info("Venda pela memória: a janela de venda do %s não "
                             "abriu por comando (%s); vou pelos cliques.",
                             janela.NOME_DO_VENDEDOR, erro)
                return None, FALHOU
            ctx.log.warning("Venda pela memória: a janela não reabriu na "
                            "passada %s (%s).", numero, erro)
            break
        r = _passada(ctx, gate, primeiro, npc)
        if r is None:
            if numero == 1:
                return None, FALHOU
            break
        listados, vendaveis, ids = r
        listados_total += listados
        ctx.log.info("Venda pela memória, passada %s: %s vendável(is) na grade, "
                     "%s listado(s) | bolsa %s", numero, vendaveis, listados,
                     ocupadas_na_bolsa(ctx))
        if vendaveis == 0:
            break
        sem_progresso = sem_progresso + 1 if ultimo is not None and vendaveis >= ultimo else 0
        if sem_progresso >= PASSADAS_SEM_PROGRESSO:
            break
        ultimo = vendaveis
    else:
        vendaveis = None  # estourou o teto de passadas sem a confirmação

    _garantir_a_janela_fechada(ctx, gate)
    bolsa_depois = ocupadas_na_bolsa(ctx)
    if vendaveis == 0:
        ctx.log.info("Venda pela memória CONFIRMADA: nenhum vendável sobrou na "
                     "grade (protegidos: slots 1..%s) | bolsa %s -> %s",
                     primeiro - 1, bolsa_antes, bolsa_depois)
    else:
        ctx.log.warning("Venda pela memória INCOMPLETA: %s vendável(is) ainda na "
                        "grade depois de %s passada(s) (TableId: %s) | bolsa %s -> %s",
                        "?" if vendaveis is None else vendaveis, numero, ids,
                        bolsa_antes, bolsa_depois)
    desfecho = CONFIRMADA if vendaveis == 0 else INCOMPLETA
    if None in (bolsa_antes, bolsa_depois):
        return listados_total, desfecho
    return max(0, bolsa_antes - bolsa_depois), desfecho


class VendaPelaMemoria:
    """Mixin de `JanelaDeVenda`: a venda sai pela memória; os cliques são a reserva."""

    def sell_from_slot(self, ja_aberta: bool = False) -> int:
        vendidos = vender(self)
        if vendidos is None:
            # A reserva clica no NPC na tela: ela, sim, precisa do ponto exato.
            if not self._antes_dos_cliques():
                return 0
            return super().sell_from_slot(ja_aberta)
        # O que quem chama lê depois da venda (ver `JanelaDeVenda.sell_from_slot`).
        self.a_janela_abriu = True
        self.sell_fora_da_tela = False
        return vendidos

    def _antes_dos_cliques(self) -> bool:
        """Gancho: preparar a venda por cliques. A BC encosta no ponto exato."""
        return True
