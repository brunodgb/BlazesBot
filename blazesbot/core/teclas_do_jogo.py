"""As teclas do bot e o Keys Setting do JOGO, conferidos na chegada ao mundo.

TRÊS COISAS (14/12/2026, pedido do usuário):

1. `sincronizar` AJUSTA o jogo: tira a tecla do PK (`ChangePkMode()`, CTRL+X no
   padrão, ao lado do X de sentar) e das páginas 2 e 3 da barra. A página 1
   NUNCA. Só grava (`uiHotkeySave`) se mudou algo. Medido na Igni004: as seis
   trocas devolveram `true` e o jogo gravou só o arquivo da própria conta
   (`misc\\account\\<login>\\account_key_setting.dat`).
2. `sincronizar` LÊ a tecla de cada função do jogo (`INTERFACE`) e a põe em
   `keys`: o usuário não cadastra mais essas teclas, troca no jogo e o bot
   acompanha. Tecla com Shift/Ctrl/Alt fica vazia, porque o modificador postado
   não chega ao jogo (medido 14/12/2026: SHIFT+2 postado disparou só o 2).
3. `conferir` AVISA quando uma tecla da barra cadastrada no bot (skill, poção,
   montaria...) não faz nada no jogo. Essa não muda nada.

FONTE (12/12/2026, do WBOT `60_integra.lua`): `uiHotkeyGetHotkeyGroupList()`
devolve os grupos e as ações; `uiHotkeyGetHotkeyCodeInfo(acao, i)` devolve, para
as duas teclas (i = 0, 1) da ação, o código virtual do Windows e os
modificadores (shift, ctrl, alt). Medido ao vivo na conta13: 101 ações, com os
padrões do jogo (`ToggleItem()` = 73 'I', `TargetNearestEnemy()` = 9 TAB,
`SitOrStand()` = 88 'X', `OnlyShowNpc()` = 123 F12, `MainShortcut(1..0)` = 1..0).

O QUE SE CONFERE. Os atalhos da barra são de cada um: deles só se cobra que a
tecla faça ALGUMA coisa no jogo. As funções de `INTERFACE` não se conferem: vêm
do próprio jogo.

O retorno do Lua tem teto de 254 caracteres (`client_gate_commands.lua_value`),
por isso a comparação roda no jogo e volta só o que diverge.
"""
from __future__ import annotations

from . import esconder_jogadores
from .client_gate import USE_FAUSTO_LOGIC, get_gate
from .inputs import VK_CODES, Input
from .tab_pelo_jogo import _SemBotContext  # o freio sem BotContext, mesmo uso

CONFERIR_AS_TECLAS = True
# Interruptores (14/12/2026): False = o bot deixa o Keys Setting como está /
# volta a usar as teclas gravadas no config para as funções do jogo.
AJUSTAR_O_JOGO = True
TECLAS_PELO_JOGO = True

QUALQUER = "*"

# Ações que o bot deixa SEM tecla no jogo. A página 1 fica de fora de propósito.
SEM_TECLA = ("ChangePkMode()", "MainShortcutPage(2)", "MainShortcutPage(3)")

# Campo de `KeyBinds` -> (rótulo para o usuário, ação do jogo de onde vem a tecla).
# Estes campos saíram da aba Teclas: quem os preenche é `sincronizar`.
INTERFACE = {
    "sit": ("Sentar", "SitOrStand()"),
    "next_target": ("Próximo alvo", "TargetNearestEnemy()"),
    "self_target": ("Selecionar a si mesmo", "TargetSelf()"),
    "follow": ("Seguir", "FollowTarget()"),
    "inventory": ("Inventário", "ToggleItem()"),
    "friend_list": ("Lista de amigos", "ToggleConnection()"),
    "hide_players": ("Esconder jogadores", "OnlyShowNpc()"),
    "hotbar_page_1": ("Barra de atalhos p.1", "MainShortcutPage(1)"),
}
ATALHOS = {
    "aoe_skill": "AoE", "super_skill": "Super Skill", "break_soul": "Break Soul",
    "heal_skill": "Cura", "revive_skill": "Reviver", "cure_spell": "Cure Spell",
    "hp_potion": "Poção de HP", "battle_hp_potion": "HP de batalha",
    "pet_food": "Comida de pet", "stone_charm": "Pedra de retorno",
    "mount": "Montaria", "speed_skill": "Skill de velocidade",
    "guild_token": "Guild Token", "pet_summon": "Invocar pet",
}

# Lua 5.0: sem `#` e sem `%` (`tools/lint_lua.py`). `{pares}` = vk, "ação" ou "*".
_LUA = (
    '(function() local p = {%s} local acao = {} '
    'local t, e = uiHotkeyGetHotkeyGroupList() '
    'for _, g in ipairs(t or {}) do for _, ev in ipairs((e or {})[g] or {}) do '
    'for i = 0, 1 do local c, s, k, a = uiHotkeyGetHotkeyCodeInfo(ev, i) c = tonumber(c) '
    'if c and c > 0 and not s and not k and not a then acao[c] = ev end end end end '
    'local r = {} local i = 1 '
    'while p[i] do local tem = acao[p[i]] or "" '
    'if not ((p[i + 1] == "*" and tem ~= "") or tem == p[i + 1]) then '
    'table.insert(r, p[i] .. "=" .. tem) end i = i + 2 end '
    'if table.getn(r) == 0 then return "OK" end return table.concat(r, ";") end)()'
)
# Tira as teclas de `SEM_TECLA` (as duas de cada) e grava só se tirou alguma.
_AJUSTE = (
    '(function() local n = 0 for _, ev in ipairs({%s}) do for i = 0, 1 do '
    'local c = uiHotkeyGetHotkeyCodeInfo(ev, i) c = tonumber(c) '
    'if c and c > 0 and uiHotkeySetHotkeyCode(ev, i, 0, false, false, false) '
    'then n = n + 1 end end end if n > 0 then uiHotkeySave() end return n end)()'
)
# Por ação: o código da tecla simples; "+" = só com Shift/Ctrl/Alt; "" = nenhuma.
_LER = (
    '(function() local r = {} for _, ev in ipairs({%s}) do local t = "" '
    'for i = 0, 1 do local c, s, k, a = uiHotkeyGetHotkeyCodeInfo(ev, i) c = tonumber(c) '
    'if c and c > 0 then if not s and not k and not a then t = c break end t = "+" end end '
    'table.insert(r, t) end return table.concat(r, ";") end)()'
)
_NOME_DO_VK = {vk: nome for nome, vk in VK_CODES.items()}


def _cobrancas(keys) -> list[tuple[str, str, int, str]]:
    """(rótulo, tecla, código virtual, ação esperada) de cada tecla configurada."""
    pedidos = [(rot, getattr(keys, campo, ""), QUALQUER) for campo, rot in ATALHOS.items()]
    if not TECLAS_PELO_JOGO:
        pedidos += [(rot, getattr(keys, campo, ""), quer)
                    for campo, (rot, quer) in INTERFACE.items()]
    pedidos += [(f"Skill de ataque {i}", k, QUALQUER)
                for i, k in enumerate(getattr(keys, "attack_skills", []) or [], 1)]
    pedidos += [(f"Buff {i}", k, QUALQUER)
                for i, k in enumerate(getattr(keys, "buffs", []) or [], 1)]
    saida = []
    for rotulo, tecla, quer in pedidos:
        tecla = str(tecla or "").strip().upper()
        if tecla in VK_CODES:
            saida.append((rotulo, tecla, VK_CODES[tecla], quer))
    return saida


def _expressao(cobrancas) -> str:
    pares = ", ".join(f'{vk}, "{quer}"' for _, _, vk, quer in cobrancas)
    return _LUA % pares


def _ler_divergencias(texto: str, cobrancas) -> list[str]:
    """Do "vk=ação;vk=ação" do jogo, as frases para o log (uma por tecla errada)."""
    if texto == "OK":
        return []
    por_vk: dict[int, list[tuple[str, str, str]]] = {}
    for rotulo, tecla, vk, quer in cobrancas:
        por_vk.setdefault(vk, []).append((rotulo, tecla, quer))
    frases = []
    for item in texto.split(";"):
        vk, _, tem = item.partition("=")
        if not vk.isdigit():
            continue                      # o fim cortado pelo teto de 254 caracteres
        for rotulo, tecla, quer in por_vk.get(int(vk), []):
            if quer == QUALQUER and tem:
                continue
            if quer != QUALQUER and tem == quer:
                continue
            faz = f"faz {tem}" if tem else "não faz nada"
            frases.append(f"{rotulo} ({tecla}): no jogo esta tecla {faz}")
    return frases


def divergencias(pid: int, keys) -> list[str] | None:
    """As teclas que não fazem no jogo o esperado (`[]` = todas batem; `None` = não li)."""
    cobrancas = _cobrancas(keys)
    if not cobrancas:
        return []
    gate, _erro = get_gate(pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return None
    texto, _erro = gate.lua_value(_expressao(cobrancas), ctx=_SemBotContext())
    if not texto:
        return None
    return _ler_divergencias(texto, cobrancas)


def conferir(pid: int, keys, log) -> bool | None:
    """Confere e avisa uma vez no log da conta. Quem chama não decide nada com isso."""
    if not CONFERIR_AS_TECLAS:
        return None
    erros = divergencias(pid, keys)
    if erros:
        log.warning("Algumas teclas do bot não batem com o Keys Setting do jogo: %s. "
                    "Acerte no jogo (System > Keys Setting) ou na aba de teclas do bot.",
                    "; ".join(erros))
    elif erros == []:
        log.info("Teclas do bot conferidas com o Keys Setting do jogo: todas batem.")
    return None if erros is None else not erros


def _lista_lua(itens) -> str:
    return ", ".join(f'"{x}"' for x in itens)


def _ler_as_teclas(texto: str) -> dict[str, str] | None:
    """Do "88;9;+;;..." do jogo, campo -> tecla ("" = sem tecla; "+" = o bot não aperta:
    combinação ou código fora de `VK_CODES`)."""
    valores = texto.split(";")
    if len(valores) != len(INTERFACE):
        return None
    saida = {}
    for campo, v in zip(INTERFACE, valores, strict=True):
        saida[campo] = "+" if v == "+" else _NOME_DO_VK.get(int(v), "+") if v.isdigit() else ""
    return saida


def sincronizar(pid: int, keys, log, so_se_mudou: bool = False) -> bool | None:
    """Ajusta o Keys Setting e põe em `keys` a tecla de cada função do jogo.

    `None` = não consegui ler: `keys` fica com as últimas teclas conhecidas
    (as gravadas no config, que são as da última leitura). `so_se_mudou` = a
    releitura no meio da sessão: o log só fala se alguma tecla mudou.
    """
    if not TECLAS_PELO_JOGO and not AJUSTAR_O_JOGO:
        return None
    gate, _erro = get_gate(pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return None
    freio = _SemBotContext()
    if AJUSTAR_O_JOGO:
        tirei, _erro = gate.lua_value(_AJUSTE % _lista_lua(SEM_TECLA), ctx=freio)
        if tirei and tirei != "0":
            log.info("Keys Setting do jogo: tirei %s tecla(s) da troca de PK e das páginas "
                     "2 e 3 da barra. A página 1 continua como estava.", tirei)
    if not TECLAS_PELO_JOGO:
        return None
    texto, erro = gate.lua_value(_LER % _lista_lua(a for _, a in INTERFACE.values()), ctx=freio)
    lidas = _ler_as_teclas(texto or "")
    if lidas is None:
        log.warning("Não consegui ler as teclas do jogo (%s); sigo com as últimas "
                    "conhecidas.", erro or texto or "sem resposta")
        return None
    mudou = False
    for campo, tecla in lidas.items():
        nova = "" if tecla == "+" else tecla
        mudou = mudou or getattr(keys, campo) != nova
        setattr(keys, campo, nova)
    if so_se_mudou and not mudou:
        return True
    log.info("Teclas lidas do jogo: %s.", ", ".join(
        f"{INTERFACE[c][0]} {t or '-'}" for c, t in lidas.items() if t != "+"))
    combinadas = [INTERFACE[c][0] for c, t in lidas.items()
                  if t == "+" and c != "hotbar_page_1"]    # a página 1 sem tecla vai por clique
    if combinadas:
        log.warning("No jogo, estas funções têm uma tecla que o bot não consegue apertar "
                    "(com SHIFT, CTRL ou ALT, ou fora da lista do bot): %s. Ponha uma "
                    "tecla simples em System > Keys Setting.", ", ".join(combinadas))
    return True


def atualizar(pid: int, hwnd: int, keys, config, farms: bool, log,
              so_se_mudou: bool = False) -> list[str]:
    """Lê as teclas do jogo, grava o config se alguma mudou e, em conta de farm,
    prende a tecla nova de esconder jogadores. Devolve os campos que mudaram.

    NUNCA LEVANTA: falha vira aviso e a sessão segue com as últimas teclas.

    DEPENDÊNCIA CRUZADA (14/12/2026): recebe PEÇAS, e não `sup` nem `ctx`, para
    servir aos dois lados. Chamam: a chegada ao mundo
    (`bot/chegada_ao_mundo.conferir_as_teclas`, login e relogin), a saída da
    cave (`bot/rotina_de_cave`, BC, HH, Hollow e PCP) e a limpeza da bolsa do
    APP (`bot/chegada_ao_mundo.limpeza_que_rele_as_teclas`). Mexer aqui mexe em
    todos. O porquê dos pontos: `docs/decisoes/sistema.md`, 14/12/2026.

    O esconder jogadores foi preso no começo da sessão com a tecla do config;
    se a do jogo é outra, prende-se a nova também.
    """
    antes = {campo: getattr(keys, campo) for campo in INTERFACE}
    try:
        sincronizar(pid, keys, log, so_se_mudou=so_se_mudou)
        mudou = [campo for campo, tecla in antes.items() if getattr(keys, campo) != tecla]
        if mudou:
            config.save()
        # shortcut: a tecla antiga fica presa até o próximo relogin (outro cliente);
        # só acontece quando o usuário troca a tecla no jogo. Soltar = keyup, se doer.
        if "hide_players" in mudou and farms and keys.hide_players:
            esconder_jogadores.prender_a_tecla(
                keys.hide_players, Input(hwnd).segurar_para_sempre, log)
        return mudou
    except Exception as exc:
        log.warning("Não consegui conferir as teclas com o jogo (a sessão segue): %s", exc)
        return []


assert _ler_as_teclas("88;9;112;80;73;70;123;+") == {
    "sit": "X", "next_target": "TAB", "self_target": "F1", "follow": "P",
    "inventory": "I", "friend_list": "F", "hide_players": "F12", "hotbar_page_1": "+"}
assert _ler_as_teclas("88;9;;;73;70;123;80")["follow"] == ""
assert _ler_as_teclas("88;9;112;80;73;70;123;999")["hotbar_page_1"] == "+"
assert _ler_as_teclas("88;9") is None and _ler_as_teclas("") is None
assert "%" not in _AJUSTE % _lista_lua(SEM_TECLA) and "#" not in _LER

_COB =[("Inventário", "I", 73, "ToggleItem()"), ("Skill de ataque 1", "1", 49, QUALQUER),
        ("Cura", "9", 57, QUALQUER)]
assert _ler_divergencias("OK", _COB) == []
assert _ler_divergencias("73=ToggleWorldMap();57=", _COB) == [
    "Inventário (I): no jogo esta tecla faz ToggleWorldMap()",
    "Cura (9): no jogo esta tecla não faz nada"]
assert _ler_divergencias("73=ToggleWorldMap();5", _COB) == [
    "Inventário (I): no jogo esta tecla faz ToggleWorldMap()"]
assert '73, "ToggleItem()"' in _expressao(_COB) and "%" not in _expressao(_COB)
