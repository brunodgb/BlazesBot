"""Comandos de interação e comunicação do ClientGate com o jogo.

Cada comando é UMA sessão do gate (`gate._sessao()`: trava + conferência do
bloco) e uma ou mais chamadas (`gate._call_locked`). Entrada inválida é
recusada AQUI, com `(False, motivo)`, antes de qualquer escrita no jogo.

Comando novo entra neste arquivo, no mesmo molde:
- GHTTP (`Nome:valor?args`)       -> `send_command`
- evento do cliente ("pacote")    -> `post_event(this, evento, tipo, argumento)`
- função da engine                -> `gate.call(func, this, args)`
- interface do jogo               -> `run_lua` / `lua_value`
"""
from __future__ import annotations

from .client_gate_memory import logger
from .client_gate_patterns import (
    CHUNK_NAME,
    CHUNK_NAME_OFF,
    LUA_ERROR_OFF,
    MAX_TEXT,
    SCRATCH_OFF,
    TEXT_OFF,
    _u32,
)

LUA_FORA_DO_JOGO = 0xFFFFFFFF   # o stub devolve -1 se o personagem não está no jogo
LUA_ERRSYNTAX = 3

# FUNÇÕES QUE DERRUBAM A CONEXÃO: o `run_lua` (e o `lua_value`, que passa por
# ele) recusa o trecho que as cita. Medido em 22/11/2026: `uiTaskAcceptTask(2791)`
# chamada direto, com argumento adivinhado, desconectou a conta01 (o vigia matou
# o cliente e relogou; ~9 min de fila). Aceitar quest vai pelo botão da própria
# tela (`docs/LUA-DO-CLIENTE.md`, "NPC sem clique"). Nova função que derrubar
# entra aqui, no mesmo passo.
LUA_QUE_DERRUBA_A_CONEXAO = ("uiTaskAcceptTask",)


def _std_string(gate, at: int, max_len: int) -> str:
    p = gate._proc
    size = p.u32(at + 0x10)
    if size is None or size > max_len:
        return ""
    cap = p.u32(at + 0x14)
    if cap is None:
        return ""
    data = p.u32(at) if cap >= 16 else at
    if size == 0 or not data:
        return ""
    raw = p.ler(data, size)
    if raw is None:
        return ""
    return raw.decode("latin-1", errors="ignore")


def _team_system(gate) -> int | None:
    """Localiza o sistema de time pelo nome, sem depender da vtable."""
    return _game_system(gate, "team")


def _game_system(gate, procurado: str) -> int | None:
    """Sistema do mundo pelo nome ("team", "misc"...), no std::string em +0xF8."""
    p = gate._proc
    if gate.game_client_global == 0:
        logger.error("[pid %s] sistema de time: game_client_global == 0", gate._pid)
        return None
    world = p.u32(gate.game_client_global + 4)
    if world is None or world == 0:
        logger.error(
            "[pid %s] sistema de time: world == 0 (gc+%#x)",
            gate._pid, gate.game_client_global + 4)
        return None
    if gate.world_systems == 0:
        logger.error("[pid %s] sistema de time: WorldSystems não resolvido", gate._pid)
        return None
    head = p.u32(world + 4 + gate.world_systems)
    if head is None or head == 0:
        logger.error("[pid %s] sistema de time: head == 0 (world=%#x)", gate._pid, world)
        return None
    node = p.u32(head)
    if node is None or node == 0:
        logger.error("[pid %s] sistema de time: first node == 0 (head=%#x)", gate._pid, head)
        return None
    for _ in range(200):
        if node == head or node == 0:
            break
        raw = p.ler(node, 12)
        if raw is None:
            logger.error("[pid %s] sistema de time: leitura do node %#x falhou", gate._pid, node)
            break
        next_node = _u32(raw, 0)
        sys_ = _u32(raw, 8)
        if sys_:
            nome = _std_string(gate, sys_ + 0xF8, 0x40)
            if nome == procurado:
                return sys_
        node = next_node
    logger.error(
        "[pid %s] sistema de time: lista varrida sem achar '%s' "
        "(gc=%#x, world=%#x, head=%#x)",
        gate._pid, procurado, gate.game_client_global, world, head)
    return None


# -- aceite do convite de time pelo jogo ---------------------------------------
# Porte do `TeamAccept` do FaustoBot v2 (RaaskiBot v4.13 FUN_00543438): lê os
# lembretes de convite (o "!") na lista do sistema "misc", confere que o jogo
# ainda tem o convite pendente e chama `c2s_team_agree_invite(a, b)` no cliente
# do time (sistema "team" + 0x128, vtable conferida). Sem tela, sem clique.

def _time_e_lembretes(gate) -> tuple[int, int] | None:
    """(cliente do time, lista de lembretes) se tudo resolveu; senão None."""
    if not (gate.team_agree and gate.team_pending and gate.remind_list_off
            and gate.vt_team_client and gate.vt_team_remind):
        return None
    team, misc = _game_system(gate, "team"), _game_system(gate, "misc")
    if team is None or misc is None or gate._proc.u32(team + 0x128) != gate.vt_team_client:
        return None
    return team + 0x128, misc + gate.remind_list_off


def convites_de_time(gate) -> list[tuple[str, int, int]] | None:
    """Convites de time na lista de lembretes: (quem convidou, a, b), até 32,
    só os que o jogo ainda tem pendentes. Só LÊ memória. None = não resolveu."""
    alvo = _time_e_lembretes(gate)
    if alvo is None:
        return None
    pendentes = _chaves_pendentes(gate)
    return [(q, a, b) for q, a, b, _ in _lembretes_de_time(gate, alvo[1])
            if (a, b) in pendentes]


def _lembretes_de_time(gate, lista: int) -> list[tuple[str, int, int, int]]:
    """Lembretes de convite de time (vtable + tipo 2): (quem, a, b, nó)."""
    p = gate._proc
    head = p.u32(lista + 4)
    node = p.u32(head) if head else None
    achados: list[tuple[str, int, int, int]] = []
    for _ in range(32):
        if not node or node == head:
            break
        raw = p.ler(node, 0x1C)
        if raw is None:
            break
        atual = node
        node, obj, f14, tipo = _u32(raw, 0), _u32(raw, 8), _u32(raw, 0x14), _u32(raw, 0x18)
        if not obj or tipo != 2 or p.u32(obj) != gate.vt_team_remind:
            continue
        q = p.u32(f14) if f14 else None
        quem = p.u32(q) if q else None
        chave = p.u32(q + 8) if q else None
        nome_obj = p.u32(quem + 8) if quem else None
        if not (chave and nome_obj):
            continue
        a, b = p.u32(chave + 8) or 0, p.u32(chave + 0xC) or 0
        achados.append((_std_string(gate, nome_obj + 8, 0x40), a, b, atual))
    return achados


def _apagar_lembrete(gate, lista: int, a: int, b: int, *, ctx) -> None:
    """O "!" fica na tela depois do aceite: apaga o nó do lembrete e avisa a
    interface (`RemindErase` + `FireRemind` do FaustoBot v2). Sem os endereços,
    só não limpa -- o time já entrou. Sem a espera de 150 ms do FaustoBot:
    medido 26/11/2026, o jogo NÃO tira o lembrete sozinho (1,5 s depois do
    aceite ele seguia na lista)."""
    if not (gate.remind_erase and gate.ui_root and gate.fire_event and gate.remind_event):
        return
    no =next((n for _, x, y, n in _lembretes_de_time(gate, lista) if (x, y) == (a, b)), None)
    if no is None:
        return
    _, erro = gate._call_locked(gate.remind_erase, lista,
                                [gate._block + SCRATCH_OFF, lista, no], ctx=ctx)
    raiz = None if erro else gate._call_locked(gate.ui_root, 0, [], ctx=ctx)[0]
    vt = gate._proc.u32(raiz) if raiz else None
    fn = gate._proc.u32(vt + 0x5C) if vt else None
    if not fn or not gate.image_base <= fn < gate.image_base + gate._image_size:
        return
    alvo, erro = gate._call_locked(fn, raiz, [], ctx=ctx)
    if alvo and not erro:
        gate._call_locked(gate.fire_event, alvo, [gate.remind_event], ctx=ctx)


def ha_convite_pendente(gate) -> bool:
    """O jogo ainda guarda um convite de time sem resposta? Só LÊ memória."""
    return bool(_chaves_pendentes(gate))


def _chaves_pendentes(gate) -> set[tuple[int, int]]:
    """Chaves (a, b) do std::map de convites pendentes (até 64 nós)."""
    p = gate._proc
    head, tamanho = p.u32(gate.team_pending + 4), p.u32(gate.team_pending + 8)
    if not head or not tamanho or tamanho > 0x40:
        return set()
    chaves: set[tuple[int, int]] = set()
    pilha = [(p.u32(head + 4), 0)]
    while pilha:
        node, fundo = pilha.pop()
        if not node or node == head or fundo > 0x20:
            continue
        raw, k = p.ler(node, 0xC), p.ler(node + 0x10, 8)
        if raw is None:
            continue
        if k is not None:
            chaves.add((_u32(k, 0), _u32(k, 4)))
        pilha += [(_u32(raw, 0), fundo + 1), (_u32(raw, 8), fundo + 1)]
    return chaves


def aceitar_convite_de_time(gate, de: list[str], *, ctx) -> tuple[str | None, str | None]:
    """Aceita o 1º convite pendente de um nome de `de`.

    O nome vem do lembrete (o "!"). Com a CAIXA aberta o lembrete já saiu da
    lista (medido 26/11/2026: conta16 recebe o convite direto em caixa, e a
    conta15 depois de abrir o "!"), e só sobra a chave no mapa de pendentes:
    `"*"` em `de` aceita esse convite quando ele é o ÚNICO pendente -- quem
    chama garante de quem é (o anúncio do mural). Devolve (quem convidou ou
    "*", None), (None, None) sem convite, ou (None, erro)."""
    nomes = {n.strip().lower() for n in de if n.strip()}
    with gate._sessao(ctx) as erro:
        if erro:
            return None, erro
        alvo = _time_e_lembretes(gate)
        if alvo is None:
            return None, "team accept not resolved in this client (or not in game)"
        escolhido = next(((q, a, b) for q, a, b in convites_de_time(gate) or []
                          if q.lower() in nomes), None)
        pendentes = _chaves_pendentes(gate)
        if escolhido is None and "*" in nomes and len(pendentes) == 1:
            escolhido = ("*", *next(iter(pendentes)))
        if escolhido is None:
            return None, None
        quem, a, b = escolhido
        _, erro = gate._call_locked(gate.team_agree, alvo[0], [a, b], ctx=ctx)
        if erro:
            return None, erro
        _apagar_lembrete(gate, alvo[1], a, b, ctx=ctx)
        return quem, None


def _codificar(texto: str, codificacao: str) -> bytes | None:
    """O cliente é ANSI (1 byte por caractere); o que não cabe é recusado."""
    try:
        return texto.encode(codificacao)
    except UnicodeEncodeError:
        return None


def send_command(gate, command: str, *, ctx) -> tuple[bool, str | None]:
    """Envia ``Name:value?args`` ao sendGhttp do cliente."""
    colon = command.find(":")
    question = command.find("?")
    text = _codificar(command, "ascii")
    if (text is None or colon < 1 or len(command) > 100
            or (question >= 0 and question < colon)):
        return False, "the command must look like Name:value?args, up to 100 chars"
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        gc = gate._proc.u32(gate.game_client_global)
        if gc is None or gc == 0:
            return False, "not ready"
        at = gate._block + TEXT_OFF
        result, error = gate._call_locked(
            gate.send_ghttp, gc, [at], ctx=ctx, buffers=((at, text + b"\0"),))
        return result != 0, error


def loot_event(gate, event_obj: int, body: int, item: int | None = None,
               *, ctx) -> tuple[bool, str | None]:
    """Evento de loot (tipos 5 e 6 do portão do RaaskiBot, `LootEvent` do FaustoBot).

    O despachante do loot é um getter sem argumentos; o evento vai por
    `sendEvent(desp, 0, evento, 0x64, corpo)` ou, para pegar um item,
    `sendEvent2(desp, 0, evento, 0x64, corpo, 0x64, item)`. Sem a conferência
    "personagem no jogo" o despachante pode ser nulo: recusado aqui.
    """
    if not (gate.loot_dispatcher and gate.send_event and event_obj and body
            and (item is None or gate.send_event2)):
        return False, "loot not resolved in this client"
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        if gate.local_user and not gate._proc.u32(gate.local_user):
            return False, "not in game"
        despachante, erro = gate._call_locked(gate.loot_dispatcher, 0, [], ctx=ctx)
        if not despachante:
            return False, erro or "not ready"
        if item is None:
            res, erro = gate._call_locked(
                gate.send_event, despachante, [0, event_obj, 0x64, body], ctx=ctx)
        else:
            res, erro = gate._call_locked(
                gate.send_event2, despachante,
                [0, event_obj, 0x64, body, 0x64, item], ctx=ctx)
        return erro is None, erro


def post_event(gate, this_ptr: int, event_obj: int, kind: int, arg: int,
               *, ctx) -> tuple[bool, str | None]:
    """``sendEvent(this, 0, evento, tipo, argumento)`` com o gate já resolvido."""
    if not (this_ptr and event_obj):
        return False, "event not resolved in this client"
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        result, error = gate._call_locked(
            gate.send_event, this_ptr, [0, event_obj, kind, arg], ctx=ctx)
        return result != 0, error


def interact(gate, object_id: int, *, ctx) -> tuple[bool, str | None]:
    """Aciona o evento de interação para um NPC/objeto."""
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        if not gate.ev_interactive:
            return False, "interactive event not found in this client"
        gc = gate._proc.u32(gate.game_client_global)
        if gc is None or gc == 0:
            return False, "not ready"
        dispatcher, error = gate._call_locked(gate.event_dispatcher, gc, [], ctx=ctx)
        if dispatcher == 0:
            return False, f"event dispatcher falhou: {error}"
        result, error = gate._call_locked(
            gate.send_event,
            dispatcher,
            [0, gate.ev_interactive, 0x64, object_id],
            ctx=ctx,
        )
        return result != 0, error


def team_invite(gate, name: str, *, ctx) -> tuple[bool, str | None]:
    """Envia convite ``c2s_team_invite_by_name`` pelo sistema de time."""
    text = _codificar(name, "latin-1") if name else None
    if text is None or len(name) > 0x20:
        return False, "invalid char name"
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        if not gate.ev_team_invite:
            return False, "team invite event not found in this client"
        sys_ = _team_system(gate)
        if sys_ is None:
            return False, "team system not found (not in game?)"
        text_ptr = gate._block + SCRATCH_OFF + 0x10
        result, error = gate._call_locked(
            gate.send_event,
            sys_,
            [0, gate.ev_team_invite, 0x73, text_ptr],
            ctx=ctx,
            buffers=((text_ptr, text + b"\0"),),
        )
        return result != 0, error


# Pick Mode = `c2s_team_set_attrib(1, n)` (WBOT v2.66). Os três valores vêm do
# WBOT; o "Golden" do PCP ainda não foi medido e segue pelo clique.
PICK_MODE = {"Free": 1, "Dice": 2, "Teamlead": 3}
ATRIBUTO_PICK_MODE = 1
EVPARAM_INT = 0x69   # 'i'


def _pelo_time(gate, func: int, evento: int, params: list[int], *, ctx,
               nome: str) -> tuple[bool, str | None]:
    """Um evento `c2s_team_*` pelo SISTEMA de time, o mesmo `this` do convite.

    O WBOT mediu (v2.62) que o `leave` pelo canal global era ignorado pelo
    servidor; pelo sistema de time, aceito.
    """
    if not (func and evento):
        return False, f"{nome} not resolved in this client"
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        sys_ = _team_system(gate)
        if sys_ is None:
            return False, "team system not found (not in game?)"
        _res, erro = gate._call_locked(func, sys_, [0, evento, *params], ctx=ctx)
        return erro is None, erro


def team_leave(gate, *, ctx) -> tuple[bool, str | None]:
    """Sai do time (`c2s_team_leave`, envio sem EvParam)."""
    return _pelo_time(gate, gate.send_event0, gate.ev_team_leave, [], ctx=ctx,
                      nome="team leave")


def team_pick_mode(gate, modo: int, *, ctx) -> tuple[bool, str | None]:
    """Pick Mode do time: `set_attrib(1, modo)` com dois EvParam inteiros."""
    if not isinstance(modo, int) or not 1 <= modo <= 8:
        return False, "pick mode must be an int from 1 to 8"
    return _pelo_time(gate, gate.send_event2, gate.ev_team_attrib,
                      [EVPARAM_INT, ATRIBUTO_PICK_MODE, EVPARAM_INT, modo],
                      ctx=ctx, nome="team pick mode")


def target_nearest(gate, *, ctx) -> tuple[bool, str | None]:
    """O TAB do jogo: `gestor() -> [vt] -> dispara(TargetNearestEnemy, {'i', 1})`.

    Três chamadas na thread do jogo (~3 quadros). Fora do jogo é recusado: o
    gestor pode não existir, e na tela de login o TAB é outra coisa.
    """
    if not (gate.action_manager and gate.action_vt and gate.action_fire
            and gate.ev_target_nearest and gate.local_user):
        return False, "target nearest not resolved in this client"
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        p = gate._proc
        if not p.u32(gate.local_user):
            return False, "not in game"
        gestor, erro = gate._call_locked(gate.action_manager, 0, [], ctx=ctx)
        if not gestor:
            return False, erro or "action manager not ready"
        vt = p.u32(gestor)
        func = p.u32(vt + gate.action_vt) if vt else None
        if not func or not gate.image_base <= func < gate.image_base + gate._image_size:
            return False, "action dispatcher outside client.exe"
        despachante, erro = gate._call_locked(func, gestor, [], ctx=ctx)
        if not despachante:
            return False, erro or "action dispatcher not ready"
        _res, erro = gate._call_locked(
            gate.action_fire, despachante,
            [gate.ev_target_nearest, EVPARAM_INT, 1], ctx=ctx)
        return erro is None, erro


def _lua_state(gate) -> int:
    """``[[[UiScript]+0x18]+0x94]``, só se a pilha do Lua já existe (``[L+8] > 0``)."""
    p = gate._proc
    script = p.u32(gate.ui_script)
    meio = p.u32(script + 0x18) if script else None
    estado = p.u32(meio + 0x94) if meio else None
    return estado if estado and p.u32(estado + 8) else 0


def run_lua(gate, code: str, *, ctx,
            out_of_game: bool = False) -> tuple[bool, str | None]:
    """Roda um trecho de Lua no estado da interface (luaL_loadbuffer + lua_pcall).

    ``out_of_game=True`` dispensa a conferência "personagem no jogo" (telas de
    login). Erro do Lua volta como texto; a pilha do Lua é restaurada pelo stub.
    """
    if not (gate.lua_load_buffer and gate.lua_pcall and gate.ui_script):
        return False, "Lua not found in this client"
    if not (out_of_game or gate.local_user):
        # Sem o global do personagem o stub não confere "está no jogo"; rodar
        # assim seria Lua na tela de login achando que está no mundo.
        return False, "local user not found in this client (can't check char in game)"
    text = _codificar(code, "ascii")
    if text is None:
        return False, "Lua chunk must be ASCII"
    if not text or len(text) > MAX_TEXT:
        return False, "Lua chunk empty or too long"
    proibida = next((f for f in LUA_QUE_DERRUBA_A_CONEXAO if f in code), None)
    if proibida:
        return False, f"blocked: {proibida} disconnects the account"
    with gate._sessao(ctx) as erro:
        if erro:
            return False, erro
        estado = _lua_state(gate)
        if not estado:
            return False, "UI script not ready"
        b = gate._block
        status, error = gate._call_locked(
            gate.lua_load_buffer, 0, [], ctx=ctx,
            buffers=((b + TEXT_OFF, text + b"\0"),
                     (b + CHUNK_NAME_OFF, CHUNK_NAME),
                     (b + LUA_ERROR_OFF, b"\0")),
            lua=(gate.lua_pcall, estado, b + TEXT_OFF, len(text),
                 b + CHUNK_NAME_OFF, 0 if out_of_game else gate.local_user),
        )
        if error:
            return False, error
        if status == 0:
            return True, None
        if status == LUA_FORA_DO_JOGO:
            return False, "char not in game"
        raw = gate._proc.ler(b + LUA_ERROR_OFF, 256) or b""
        msg = raw.split(b"\0", 1)[0].decode("latin-1")
        if status == LUA_ERRSYNTAX:
            return False, f"Lua error (syntax): {msg}"
        return False, msg or "Lua error"


def lua_value(gate, expression: str, *, ctx,
              out_of_game: bool = False) -> tuple[str | None, str | None]:
    """Valor de uma expressão Lua, como texto: ``(valor | None, erro | None)``.

    O valor sai pelo canal de erro: ``error("\\1" .. tostring(v), 0)``. ``nil``
    vira ``(None, None)``. Limite: 254 caracteres (o que o stub copia).
    """
    ok, msg = run_lua(
        gate, "local v = (" + expression + ') error("\\1" .. tostring(v), 0)', ctx=ctx,
        out_of_game=out_of_game)
    if ok:
        return None, "no value"
    if msg and msg.startswith("\x01"):
        valor = msg[1:]
        return (None if valor == "nil" else valor), None
    return None, msg
