"""Quantos de um item há na bolsa, pela MEMÓRIA (interface Lua do jogo), sem tela.

Medido em 23/11/2026 na conta01 (`docs/LUA-DO-CLIENTE.md`, "Loja, bolsa e NPC
sem tela"): as bolsas por `uiItemGetItemBagCount`/`uiItemGetItemBagInfoByIndex`,
cada casa por `uiItemGetItemInfoByCoord(bolsa, linha, coluna)` (ObjectId,
TableId), o nome por `uiItemGetItemClassInfoByTableIndex(t).Name` e a pilha por
`uiItemGetBagItemInfoByObjectId(o).Count` (o Soul Bell empilha até 250). Só
getters.

Quem usa: o Hollow (`bot/soul_bell.py`, Soul Bell, Courage e Hero Badge). Mora no
`core/` porque só importa `core/` e a pergunta é sobre o JOGO.
"""
from __future__ import annotations

import time

from .client_gate import USE_FAUSTO_LOGIC, get_gate

_CONTAR = (
    "(function() local n = 0 for b = 0, uiItemGetItemBagCount() - 1 do "
    "local r, c = uiItemGetItemBagInfoByIndex(b) "
    "for i = 0, (r or 0) - 1 do for j = 0, (c or 0) - 1 do "
    "local o, t = uiItemGetItemInfoByCoord(b, i, j) "
    "if t then local k = uiItemGetItemClassInfoByTableIndex(t) "
    "if k and %s then local x = uiItemGetBagItemInfoByObjectId(o) "
    "n = n + ((x and x.Count) or 1) end end end end end return n end)()"
)


def quantos_na_bolsa(ctx, nome: str, prefixo: bool = False) -> int | None:
    """Soma das pilhas do item `nome` em todas as bolsas; None = sem leitura.
    `prefixo`: o nome só COMEÇA assim (a poção é "Healing Potion (lvl 8)", 13/12/2026)."""
    if not USE_FAUSTO_LOGIC:
        return None
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return None
    texto = '"' + nome.replace("\\", "\\\\").replace('"', '\\"') + '"'
    igual = f"string.sub(k.Name or '', 1, {len(nome)}) == {texto}" if prefixo else f"k.Name == {texto}"
    valor, _erro = gate.lua_value(_CONTAR % igual, ctx=ctx)
    return int(valor) if (valor or "").isdigit() else None


# Casas livres: `uiItemGetItemBagInfoByIndex(b)` devolve linhas, colunas, casas
# OCUPADAS (pilha conta 1), "é a aba Quest" e "Expand Bag inutilizável" (Expired
# ou não ativada). Medido em 11 contas em 30/11/2026: a ocupação bateu com a
# varredura casa a casa em todas; o 2º flag, confirmado pelo usuário.
_VAGAS = (
    "(function() local v, o = 0, 0 for b = 0, uiItemGetItemBagCount() - 1 do "
    "local r, c, n, quest, fora = uiItemGetItemBagInfoByIndex(b) "
    "if r and c and not quest and not fora then "
    "v = v + r * c - (n or 0) o = o + (n or 0) end "
    "end return v .. '/' .. o end)()"
)


# A última leitura de casas livres de cada conta (login), para o painel. A tela
# NÃO lê a Lua a cada atualização: mostra o que o bot já leu (fim de run, venda,
# Hollow). Conta que nunca leu (APP) fica sem valor.
_ULTIMA_VAGA: dict[str, int] = {}


def ultima_vaga(login: str) -> int | None:
    """Casas livres da última leitura desta conta; None = ainda não leu."""
    return _ULTIMA_VAGA.get(login)


def _livres_e_ocupadas(ctx) -> tuple[int, int] | None:
    """(casas livres, casas ocupadas) nas bolsas utilizáveis, sem a aba Quest."""
    if not USE_FAUSTO_LOGIC:
        return None
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return None
    valor, _erro = gate.lua_value(_VAGAS, ctx=ctx)
    livres, _, ocupadas = (valor or "").partition("/")
    if not (livres.isdigit() and ocupadas.isdigit()):
        return None
    _ULTIMA_VAGA[ctx.account_login] = int(livres)
    return int(livres), int(ocupadas)


def vagas_na_bolsa(ctx) -> int | None:
    """Casas livres nas bolsas utilizáveis (sem a aba Quest); None = sem leitura.

    Quem usa: o preparo em Stone do Hollow (`bot/preparo_em_stone`)
    e `poucas_vagas`.
    """
    lido = _livres_e_ocupadas(ctx)
    return None if lido is None else lido[0]


def ocupadas_na_bolsa(ctx) -> int | None:
    """Casas ocupadas nas bolsas utilizáveis (pilha conta 1); None = sem leitura.

    Substitui `Memory.bag_count` onde a contagem DECIDE ou confere: aquela lia
    57 fixo com ~87 itens no PC do Bob. Quem usa: `bot/venda_pela_memoria`.
    """
    lido = _livres_e_ocupadas(ctx)
    return None if lido is None else lido[1]


# Casas livres com que a BC e a HH vão vender antes da meta de runs (usuário,
# 30/11/2026: "se [...] ficou com 5 ou menos slots vazios ao terminar a run,
# deve ir vender"). Uma run da BC ocupa ~4,15 casas (`docs/REGRAS-DO-JOGO.md`).
VAGAS_PARA_VENDER = 5


def poucas_vagas(ctx) -> int | None:
    """As casas livres, se forem `VAGAS_PARA_VENDER` ou menos; None = há folga ou sem leitura.

    Quem usa: o gatilho de venda da BC (`bc/routine._hora_de_vender`) e da HH
    (`hh/manutencao.precisa_vender`); a contagem de runs continua sendo o principal.
    """
    vagas = vagas_na_bolsa(ctx)
    return vagas if vagas is not None and vagas <= VAGAS_PARA_VENDER else None


def avisar_se_a_venda_nao_liberou(ctx) -> bool:
    """Depois de uma venda: a bolsa continua com `VAGAS_PARA_VENDER` ou menos?

    `True` avisa no log e cala a antecipação por bolsa até a próxima venda: com a
    bolsa cheia de item que não vende (ou protegido), ela mandaria vender TODA run.
    """
    vagas = poucas_vagas(ctx)
    if vagas is not None:
        ctx.log.warning("Depois da venda a bolsa ainda tem só %s casa(s) livre(s): o "
                        "resto não vende ou está protegido. Até a próxima venda, "
                        "só a contagem de runs decide.", vagas)
    return vagas is not None


# O ObjectId da 1ª casa com o item `nome` (0 = não tem).
_ACHAR = (
    "(function() for b = 0, uiItemGetItemBagCount() - 1 do "
    "local r, c = uiItemGetItemBagInfoByIndex(b) "
    "for i = 0, (r or 0) - 1 do for j = 0, (c or 0) - 1 do "
    "local o, t = uiItemGetItemInfoByCoord(b, i, j) "
    "if t then local k = uiItemGetItemClassInfoByTableIndex(t) "
    "if k and k.Name == %s then return o end end end end end return 0 end)()"
)


# Quantas unidades do TIPO do item `nome` há na bolsa e quanto da recarga dele
# ainda falta, numa chamada: "quantidade/fração". Medido em 30/11/2026 (escuta da
# interface, `docs/LUA-DO-CLIENTE.md`): `uiGetBagItemInfoByTableIndex(t)` dá a
# quantidade do tipo na bolsa toda (o Guild Token, item único, lê 1);
# `uiItemGetBagItemMaskValueByObjectId(o)` dá de 1 (acabou de usar) a 0 (pronto).
_ESTADO = (
    "(function() for b = 0, uiItemGetItemBagCount() - 1 do "
    "local r, c = uiItemGetItemBagInfoByIndex(b) "
    "for i = 0, (r or 0) - 1 do for j = 0, (c or 0) - 1 do "
    "local o, t = uiItemGetItemInfoByCoord(b, i, j) "
    "if t then local k = uiItemGetItemClassInfoByTableIndex(t) "
    "if k and k.Name == %s then return (uiGetBagItemInfoByTableIndex(t) or 1) .. '/' .. "
    "(uiItemGetBagItemMaskValueByObjectId(o) or 0) end end end end end return '0/0' end)()"
)


def estado_do_item(ctx, nome: str) -> tuple[int, float] | None:
    """(quantidade, recarga que falta de 0 a 1) do item `nome`; None = sem leitura.

    Sem o item: `(0, 0.0)`. CUIDADO: logo depois de qualquer skill ou item a
    recarga GLOBAL (~1 s) aparece aqui também (medido: conta01 lutando, Guild Token
    0,898 e Return Charm 0,435); quem decide "em recarga" relê depois dela. Quem
    usa: o retorno a Stone City (`bot/retorno_a_cidade`).
    """
    if not USE_FAUSTO_LOGIC:
        return None
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return None
    texto = '"' + nome.replace("\\", "\\\\").replace('"', '\\"') + '"'
    valor, _erro = gate.lua_value(_ESTADO % texto, ctx=ctx)
    quantidade, _, recarga = (valor or "").partition("/")
    try:
        return int(quantidade), float(recarga)
    except ValueError:
        return None


def usar_pelo_nome(ctx, nome: str) -> bool | None:
    """Usa o item `nome` da bolsa pelo jogo (`uiItemReleaseItem(obj, 0)`), sem tela.

    Medido em 30/11/2026 na conta01: `uiItemReleaseItem(<ObjectId>, 0)` gastou uma
    Fighting Healing Potion (pilha 242 -> 241) sem abrir a bolsa (é o que o
    FaustoBot usa para o pacote de Courage). `True` = o jogo aceitou a chamada
    (o EFEITO quem confere é quem chama: a pedra, pelo salto da posição);
    `False` = não tem o item; `None` = sem gate/leitura. Quem usa: a Teleport
    Stone do PCP (`pcp/correio.CorreioDoPCP._usar_a_teleport_stone`).
    """
    if not USE_FAUSTO_LOGIC:
        return None
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return None
    texto = '"' + nome.replace("\\", "\\\\").replace('"', '\\"') + '"'
    valor, _erro = gate.lua_value(_ACHAR % texto, ctx=ctx)
    if not (valor or "").isdigit():
        return None
    if int(valor) == 0:
        return False
    ok, _erro = gate.run_lua(f"uiItemReleaseItem({int(valor)}, 0)", ctx=ctx)
    return True if ok else None   # falha do gate: "não sei", não "sem o item"


# O ObjectId de um item da bolsa cujo TableId está na lista (0 = nenhum). O TableId
# é a identidade exata do tipo: o ícone não serve (o Package of Courage Badge (2) e
# o (x30) usam o mesmo `ic_it045`; catálogo em `docs/LUA-DO-CLIENTE.md`).
_UM_DOS = (
    "(function() for _, t in pairs({%s}) do local n, o = uiGetBagItemInfoByTableIndex(t) "
    "if n and n > 0 and o then return o end end return 0 end)()"
)
# Quanto se espera o item usado sumir da bolsa. Teto, não espera fixa: sai no
# instante em que `uiItemCheckBagItemExist` dá falso. No pacote, quando sai, some em ~0,5 s;
# o Guild Token saltou em menos de 1,4 s (11/12/2026).
TETO_DO_ITEM_SUMIR = 3.0
# De quanto em quanto o `Use` sai de novo enquanto o item continua na bolsa.
REENVIO_DO_USO = 0.5
PASSO_DO_ITEM_SUMIR = 0.05
# Quanto se espera a recarga do item zerar antes do uso (a global é ~1 s).
TETO_DA_RECARGA_DO_ITEM = 1.5
# Freio do laço: mais que isto numa chamada é leitura errada, não bolsa cheia.
MAXIMO_DE_USOS = 30


def usar_todos_por_tabela(ctx, ids: tuple[int, ...]) -> tuple[int, bool] | None:
    """Usa, um a um, os itens da bolsa com TableId em `ids`, sem abrir a bolsa.

    Devolve `(usados, sobrou)`: `usados` = quantos SUMIRAM da bolsa depois do
    `Local_Item_UseItemDispatcher:Use(obj)` (o efeito, não a chamada); `sobrou` = ainda há
    item da lista (montado o jogo ignora o uso calado). `None` = sem gate/leitura
    antes de usar qualquer um. Quem usa: o pacote de Courage
    (`bot/pacote_de_coragem`), com o template de reserva.
    """
    if not USE_FAUSTO_LOGIC:
        return None
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return None
    lista = ",".join(str(int(t)) for t in ids)
    usados = 0
    for _ in range(MAXIMO_DE_USOS):
        valor, _erro = gate.lua_value(_UM_DOS % lista, ctx=ctx)
        if not (valor or "").isdigit():
            return None if usados == 0 else (usados, True)
        obj = int(valor)
        if obj == 0:
            return usados, False
        _esperar_a_recarga(ctx, gate, obj)
        ok, _erro = gate.run_lua(f"Local_Item_UseItemDispatcher:Use({obj})", ctx=ctx)
        if not ok:
            return None if usados == 0 else (usados, True)
        if not _sumiu(ctx, gate, obj):
            return usados, True
        usados += 1
    return usados, True


def _esperar_a_recarga(ctx, gate, obj: int) -> None:
    """Espera a recarga do item zerar, até `TETO_DA_RECARGA_DO_ITEM`.

    Medido na conta01 (12/12/2026): logo depois do último golpe no boss, o `Use`
    do pacote era ignorado calado (7 de 7), e o MESMO `Use(obj)` do clique da
    bolsa, ~2 s depois, funcionava. A recarga global (~1 s) também vale para item
    (`uiItemGetBagItemMaskValueByObjectId`: 1 = acabou de usar, 0 = pronto).
    """
    limite = time.monotonic() + TETO_DA_RECARGA_DO_ITEM
    while time.monotonic() < limite:
        valor, _erro = gate.lua_value(f"uiItemGetBagItemMaskValueByObjectId({obj})", ctx=ctx)
        try:
            if float(valor) <= 0:
                return
        except (TypeError, ValueError):
            return   # sem leitura: tenta o uso do mesmo jeito
        ctx.tick(PASSO_DO_ITEM_SUMIR)


def _sumiu(ctx, gate, obj: int) -> bool:
    """O item `obj` saiu da bolsa até `TETO_DO_ITEM_SUMIR`? Reenvia o `Use` a cada
    `REENVIO_DO_USO`: na conta01 (12/12/2026) 1 de 4 pacotes ficou ignorado até
    ~1,7 s depois da morte do boss com a recarga já zerada, e o clique da bolsa
    aos 2 s funcionou. Item que não empilha não tem como ser usado duas vezes."""
    agora = time.monotonic()
    limite, reenvio = agora + TETO_DO_ITEM_SUMIR, agora + REENVIO_DO_USO
    while True:
        valor, erro = gate.lua_value(f"uiItemCheckBagItemExist({obj})", ctx=ctx)
        if valor == "false" or (valor is None and erro is None):   # nil sai None
            return True
        agora = time.monotonic()
        if agora >= limite:
            return False
        if agora >= reenvio:
            gate.run_lua(f"Local_Item_UseItemDispatcher:Use({obj})", ctx=ctx)
            reenvio = agora + REENVIO_DO_USO
        ctx.tick(PASSO_DO_ITEM_SUMIR)
