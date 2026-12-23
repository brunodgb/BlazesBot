"""A COR DO ITEM NA BOLSA, pelo jogo -- o filtro de raridade do deletador (12/12/2026).

Pedido do usuário: quem escolhe O QUE apagar continua sendo a IMAGEM, porque o
desenho e o nome são o que ele reconhece na janela de seleção. A cor só
RESTRINGE: três caixas por lista (branco, verde, azul), as três marcadas por
padrão. Dourado nunca, porque o jogo não deixa apagar (`docs/REGRAS-DO-JOGO.md`).
O mesmo ícone serve para várias cores (o `Armor78.png` casa na armadura branca e
na azul), por isso a cor é lida do item que está NAQUELE quadrado.

Como o ponto da tela vira item (medido na conta02, 11/12/2026): as grades da
bolsa são `layWorld.frmItemEx.wtBag0..3` (0 a principal, 1 a aba Quest, 2 e 3
as Expand Bag), cada quadrado um `btItem<N>` com `uiGetWidgetRect` em pixels do
cliente, os mesmos da captura (os retângulos caíram em cima dos quadrados na
foto), e o `ObjectId` em `Get(EV_UI_SHORTCUT_OBJECTID_KEY)`. A cor é
`uiItemGetBagItemInfoByObjectId(id).Color` (0 branco, 1 verde, 2 azul,
3 dourado) e `uiItemGetItemClassInfoByTableIndex(TableId).CanDelete` diz se o
jogo deixa apagar.

NÃO SEI A COR (jogo sem resposta, ponto sem quadrado): apaga só se as três
caixas estão marcadas, que é o que o deletador fazia antes do filtro. Com
alguma desmarcada, não apaga: apagar é sem volta.

DEPENDÊNCIA CRUZADA: quem usa é `bot/deletador.py` (APP, BC e HH) e a
configuração (`config.py`, `web_lixo.py`), que normaliza as caixas por aqui.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

FILTRO_DE_COR_PELO_JOGO = True
# W4, deletador por TableId (13/12/2026): anota no log o item do jogo sob cada
# casamento da imagem, sem mudar a decisão. Monta o mapa modelo -> TableId com
# dado real e compara as duas fontes no mesmo instante antes de apagar pelo jogo.
ANOTAR_O_ITEM_DO_JOGO = True
# Passo 2 do W4: com o mapa aprendido, lista pelo jogo o que apagaria na bolsa
# (`LIXO/JOGO`), ao lado da imagem e no mesmo instante. Ainda não apaga nada.
LISTAR_PELO_JOGO = True
# Passo 3: apaga pelo jogo (`uiItemDeleteItem(obj)`, o que o Ok da caixa chama)
# os TableIds do mapa e a imagem só cuida do resto. DESLIGADO até o LIXO/JOGO
# bater com a imagem nas contas (apagar não tem volta).
APAGAR_PELO_JOGO = True
# Freio por limpeza, o mesmo número do caminho por imagem (`MAXIMO_DE_EXCLUSOES`).
MAXIMO_PELO_JOGO = 20
# Teto para o item apagado sumir da bolsa; sai no instante em que some.
TETO_DO_ITEM_SUMIR = 1.5
PASSO_DO_ITEM_SUMIR = 0.05
# O mapa modelo -> TableIds, aprendido das linhas LIXO/MAPA. Um ícone pode valer
# por vários TableIds (cores, níveis), por isso cada modelo guarda um conjunto.
ARQUIVO_DO_MAPA = Path("data") / "lixo_por_tabela.json"
_TRAVA_DO_MAPA = threading.Lock()

BRANCO, VERDE, AZUL, DOURADO = 0, 1, 2, 3
CORES_APAGAVEIS = (BRANCO, VERDE, AZUL)
NOMES = {BRANCO: "branco", VERDE: "verde", AZUL: "azul", DOURADO: "dourado"}

# ITEM PRECIOSO NUNCA VAI EMBORA, qualquer que seja a cor (usuário, 13/12/2026: o
# Ice Shield azul lvl 36 apagaria na HH). Medido na WizzOfBlazes e na conta01:
# `UpdateLevel` é o nível que a dica mostra (Steel Power Blade 70, Ice Shield 36,
# Howling Wind Sword 89; o que cai do chão vem 1), `SmithingLevel` é o +N (6, 11) e
# `EnchantAttribId` != 0 é encantado (a +11 tem 491). Gema conta junto. `bi` = a
# ficha da instância (`uiItemGetBagItemInfoByObjectId`).
_PRECIOSO = (
    "((bi.UpdateLevel or 1) > 1 or (bi.SmithingLevel or 0) > 0 "
    "or (bi.EnchantAttribId or 0) ~= 0 or (bi.GemmyAttribId1 or 0) ~= 0 "
    "or (bi.GemmyAttribId2 or 0) ~= 0)")

_ITEM_NO_PONTO = (
    "(function() for g = 0, 3 do "
    "local W = uiGetglobal('layWorld.frmItemEx.wtBag' .. g) "
    "if W and W:getVisible() then for i = 0, 99 do "
    "local b = uiGetglobal('layWorld.frmItemEx.wtBag' .. g .. '.btItem' .. i) "
    "if b and b:getVisible() then local x, y, w, h = uiGetWidgetRect(b) "
    "if x and w and {x} >= x and {x} < x + w and {y} >= y and {y} < y + h then "
    "local o = b:Get(EV_UI_SHORTCUT_OBJECTID_KEY) "
    "local bi = o and o > 0 and uiItemGetBagItemInfoByObjectId(o) "
    "if not bi then return '' end "
    "local ci = uiItemGetItemClassInfoByTableIndex(bi.TableId) "
    "return tostring(bi.Color) .. '|' "
    ".. tostring(ci and ci.CanDelete and not bi.IsLocked and not " + _PRECIOSO + ") .. '|' "
    ".. tostring(bi.TableId) .. '|' .. tostring(bi.IsLocked) .. '|' "
    ".. tostring(ci and ci.Name) .. ' nivel ' .. tostring(bi.UpdateLevel) "
    ".. ' +' .. tostring(bi.SmithingLevel) "
    "end end end end end return '' end)()")


def normalizar_cores(valor) -> list[int]:
    """As caixas marcadas, só branco/verde/azul. Ausente = as três (o padrão)."""
    if valor is None:
        return list(CORES_APAGAVEIS)
    try:
        return sorted({int(c) for c in valor} & set(CORES_APAGAVEIS))
    except (TypeError, ValueError):
        return list(CORES_APAGAVEIS)


def cor_no_ponto(ctx, ponto: tuple[int, int]) -> tuple[int, bool, str] | None:
    """(cor, o jogo deixa apagar, "TableId|IsLocked|Nome") do item sob `ponto`.

    None = não sei."""
    from .client_gate import (  # tarde: config.py importa este módulo
        USE_FAUSTO_LOGIC,
        get_gate,
    )
    try:
        gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
        if gate is None:
            return None
        codigo = _ITEM_NO_PONTO.format(x=int(ponto[0]), y=int(ponto[1]))
        valor, _erro = gate.lua_value(codigo, ctx=ctx)
    except Exception:  # sem leitura vale a regra do "não sei", nunca derruba a limpeza
        return None
    cor, _, resto = (valor or "").partition("|")
    deixa, _, item = resto.partition("|")
    return (int(cor), deixa == "true", item) if cor.isdigit() else None


def pode_apagar(ctx, ponto: tuple[int, int], hh: bool, modelo: str = "") -> bool:
    """O item que a imagem achou em `ponto` pode ir embora pelas caixas de cor?"""
    if not FILTRO_DE_COR_PELO_JOGO:
        return True
    bloco = ctx.settings.hh if hh else ctx.settings.app
    cores = normalizar_cores(getattr(bloco, "cores_apagaveis", None))
    lido = cor_no_ponto(ctx, ponto)
    if lido is None:
        if len(cores) < len(CORES_APAGAVEIS):
            ctx.log.info("Não li a cor do item em %s e há cor desmarcada: "
                         "não apago.", ponto)
        return len(cores) == len(CORES_APAGAVEIS)
    cor, o_jogo_deixa, item = lido
    if ANOTAR_O_ITEM_DO_JOGO:
        ctx.log.info("LIXO/MAPA modelo=%s em %s -> TableId|IsLocked|Nome=%s cor=%s deixa=%s",
                     modelo, ponto, item, cor, o_jogo_deixa)
        table_id, _, resto = item.partition("|")
        _aprender(_chave(hh, modelo), table_id, resto.partition("|")[2].split(" nivel ")[0])
    if o_jogo_deixa and cor in cores:
        return True
    ctx.log.info("Item em %s é %s%s: não apago.", ponto, NOMES.get(cor, cor),
                 "" if o_jogo_deixa else " e não pode ir (o jogo não deixa, travado ou reforçado)")
    return False


# O que a bolsa tem de cada TableId da lista: "t|n|cor|travado|deixa|nome;" por tipo
# presente. `uiGetBagItemInfoByTableIndex(t)` dá a soma do tipo e o ObjectId de UMA
# pilha, sem abrir a bolsa (medido, `docs/LUA-DO-CLIENTE.md`); a cor e a trava são
# dessa pilha.
_NA_BOLSA = (
    "(function() local s = '' for _, t in pairs({%s}) do "
    "local n, o = uiGetBagItemInfoByTableIndex(t) "
    "if n and n > 0 and o then local bi = uiItemGetBagItemInfoByObjectId(o) "
    "local ci = uiItemGetItemClassInfoByTableIndex(t) "
    "s = s .. t .. '|' .. n .. '|' .. tostring(bi and bi.Color) .. '|' "
    ".. tostring(bi and bi.IsLocked) .. '|' "
    ".. tostring(bi and ci and ci.CanDelete and not " + _PRECIOSO + ") .. '|' "
    ".. tostring(ci and ci.Name) .. ';' end end return s end)()")


def _chave(hh: bool, modelo: str) -> str:
    return f"{'hh' if hh else 'app'}/{modelo}"


def _ler_o_mapa() -> dict[str, list[int]]:
    try:
        return json.loads(ARQUIVO_DO_MAPA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _aprender(chave: str, table_id: str, nome: str = "") -> None:
    """Guarda `table_id` no conjunto do modelo, e o nome do jogo dele em `_nomes`
    (a tela mostra). Contas rodam em threads: trava."""
    if not table_id.isdigit() or not chave.rpartition("/")[2]:
        return
    with _TRAVA_DO_MAPA:
        mapa = _ler_o_mapa()
        ids = set(mapa.get(chave, []))
        nomes = mapa.setdefault("_nomes", {})
        if int(table_id) in ids and (not nome or nomes.get(table_id) == nome):
            return
        mapa[chave] = sorted(ids | {int(table_id)})
        if nome and nome != "nil":
            nomes[table_id] = nome
        ARQUIVO_DO_MAPA.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_DO_MAPA.write_text(json.dumps(mapa, indent=1, sort_keys=True),
                                   encoding="utf-8")


def nomes_do_jogo(hh: bool, modelo: str) -> list[str]:
    """Os nomes que o jogo dá aos TableIds aprendidos do modelo (vazio = ainda não sei)."""
    mapa = _ler_o_mapa()
    nomes = mapa.get("_nomes", {})
    return sorted({nomes[str(t)] for t in mapa.get(_chave(hh, modelo), []) if str(t) in nomes})


def listar_pelo_jogo(ctx, modelos, hh: bool) -> int | None:
    """Loga o que o caminho pelo jogo apagaria agora (`LIXO/JOGO`) e, com
    `APAGAR_PELO_JOGO`, apaga. Devolve quantos apagou; None = não decidiu."""
    if not LISTAR_PELO_JOGO:
        return None
    mapa = _ler_o_mapa()
    ids = sorted({t for m in modelos for t in mapa.get(_chave(hh, m), [])})
    if not ids:
        return None
    from .client_gate import USE_FAUSTO_LOGIC, get_gate  # tarde: ver `cor_no_ponto`
    try:
        gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
        valor = gate.lua_value(_NA_BOLSA % ",".join(map(str, ids)), ctx=ctx)[0] if gate else None
    except Exception:  # só lê: nunca derruba a limpeza
        valor = None
    if valor is None:
        ctx.log.info("LIXO/JOGO sem leitura (%s tipos no mapa)", len(ids))
        return None
    cores = normalizar_cores(getattr(ctx.settings.hh if hh else ctx.settings.app,
                                     "cores_apagaveis", None))
    apagados = 0
    for linha in filter(None, valor.split(";")):
        t, n, cor, travado, deixa, nome = (linha.split("|", 5) + [""] * 6)[:6]
        apaga = deixa == "true" and travado != "true" and cor.isdigit() and int(cor) in cores
        ctx.log.info("LIXO/JOGO %s TableId=%s (%s) x%s cor=%s travado=%s pode_ir=%s",
                     "apagaria" if apaga else "preserva", t, nome, n, cor, travado, deixa)
        if apaga and APAGAR_PELO_JOGO and apagados < MAXIMO_PELO_JOGO:
            apagados += _apagar_o_tipo(ctx, gate, int(t), cores, MAXIMO_PELO_JOGO - apagados)
    return apagados if APAGAR_PELO_JOGO else None


# O ObjectId de uma pilha do tipo, SÓ se ela pode ir embora agora (0 = não): o jogo
# deixa, não está travada e a cor está marcada. Conferido a cada pilha, não uma vez
# por tipo: a cor e a trava são da pilha.
_PILHA_APAGAVEL = (
    "(function() local n, o = uiGetBagItemInfoByTableIndex(%d) "
    "if not (n and n > 0 and o) then return 0 end "
    "local bi = uiItemGetBagItemInfoByObjectId(o) local ci = uiItemGetItemClassInfoByTableIndex(%d) "
    "if bi and ci and ci.CanDelete and not bi.IsLocked and not " + _PRECIOSO + " "
    "and ({%s})[bi.Color] then return o end "
    "return 0 end)()")


def _apagar_o_tipo(ctx, gate, t: int, cores, maximo: int) -> int:
    """Apaga, pilha a pilha, o TableId `t` e confere que cada uma sumiu da bolsa."""
    marcadas = ", ".join(f"[{c}] = true" for c in cores)
    apagados = 0
    while apagados < maximo:
        valor, _erro = gate.lua_value(_PILHA_APAGAVEL % (t, t, marcadas), ctx=ctx)
        if not (valor or "").isdigit() or int(valor) == 0:
            break
        obj = int(valor)
        gate.run_lua(f"uiItemDeleteItem({obj})", ctx=ctx)
        if not _sumiu(ctx, gate, obj):
            ctx.log.warning("LIXO/JOGO mandei apagar TableId=%s (obj %s) e ele não saiu da "
                            "bolsa em %.1f s: paro este tipo.", t, obj, TETO_DO_ITEM_SUMIR)
            break
        apagados += 1
        ctx.log.info("Item deletado pelo jogo: TableId=%s (obj %s)", t, obj)
    return apagados


def _sumiu(ctx, gate, obj: int) -> bool:
    limite = time.monotonic() + TETO_DO_ITEM_SUMIR
    while time.monotonic() < limite:
        valor, erro = gate.lua_value(f"uiItemCheckBagItemExist({obj})", ctx=ctx)
        if valor == "false" or (valor is None and erro is None):   # nil sai None
            return True
        ctx.tick(PASSO_DO_ITEM_SUMIR)
    return False
