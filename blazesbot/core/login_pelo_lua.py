"""A TELA DE PERSONAGENS PELO LUA DO JOGO -- ler e entrar sem imagem (P11/K7, 07/12/2026).

O ClientGate roda Lua sem personagem no mundo com `out_of_game=True` (o usuário
autorizou em 07/12/2026 para melhorar o login). Aqui moram as perguntas e o único
comando que age, no jeito em produção no WBOT (`frm_wbot_fila.lua`) e no FaustoBot
(`LoginBot.Client.cs`):

  * `uiCharGetRoleCount(true)` -> quantos personagens;
  * `uiCharGetRoleInfo(i, true)` -> nome, _, _, preso, renomear, congelado
    (o índice começa em 0);
  * `uiCharGetCurrentRoleIndex()` -> o selecionado;
  * `laySelectChar.frmGameWatting` (fila) e `laySelectChar.*.frmPin` (PIN) visíveis;
  * `uiCharSelectRole(i)` e `uiCharEnterGame()` -- AGEM.

A ESCOLHA É PELA POSIÇÃO da conta (Left/Center/Right), como o usuário a
configura (regra dele, 07/12/2026: "se coloco a posição é para entrar no char
com aquela posição"). A posição vira índice por `INDICE_DA_POSICAO`, medido; o
nome no índice é só para o log e para o nick guardado acompanhar a troca.

Não toca a tela de usuário e senha: só a de personagens.
"""
from __future__ import annotations

from typing import NamedTuple

from .client_gate import get_gate

# Só LÊ e o login registra no log, ao lado do clique por imagem (medição).
LER_A_SELECAO_PELO_LUA = True
# AGE: seleciona e entra pelo jogo; a imagem vira reserva. LIGADO em 07/12/2026
# depois do teste ao vivo na conta17 (docs/decisoes/login-e-relogin.md).
ENTRAR_PELO_LUA = True

# Plaquinha -> índice do jogo. MEDIDO 07/12/2026 na conta17 (3 personagens):
# clique na plaquinha com as coordenadas do login e `uiCharGetCurrentRoleIndex()`,
# o mesmo partindo da seleção 0, 1 e 2 (a ordem não gira). É o mapa do WBOT.
INDICE_DA_POSICAO = {"Center": 0, "Right": 1, "Left": 2}

_PINS = ("lbLayerSelectChar", "lbLayerSelectChar1", "lbLayerSelectChar2")
# Lua 5.0. preso/renomear/congelado saem como texto (tostring): o tipo que o
# jogo devolve não foi medido, e comparar booleano com número quebra a chamada.
_SELECAO = (
    "(function() local function vis(n) local w=uiGetglobal(n) "
    "if w and w:getVisible() then return '1' end return '0' end "
    "local n=uiCharGetRoleCount(true) or 0 "
    "local s=tostring(n)..'|'..tostring(uiCharGetCurrentRoleIndex())..'|'.."
    "vis('laySelectChar.frmGameWatting')..'|'.."
    + "..".join(f"vis('laySelectChar.{p}.frmPin')" for p in _PINS)
    + " for i=0,n-1 do local nome,a,b,preso,ren,cong=uiCharGetRoleInfo(i,true) "
    "s=s..'|'..tostring(nome)..'^'..tostring(preso)..'^'..tostring(ren)"
    "..'^'..tostring(cong) end return s end)()"
)
_NAO = ("nil", "false", "0")


class Personagem(NamedTuple):
    indice: int
    nome: str
    bloqueado: bool          # preso, a renomear ou congelado: o jogo não deixa entrar


class Selecao(NamedTuple):
    personagens: list[Personagem]
    atual: int | None
    na_fila: bool
    pin: bool

    def na_posicao(self, posicao: str) -> Personagem | None:
        """O personagem da plaquinha `posicao`, ou None (posição inválida ou vazia)."""
        i = INDICE_DA_POSICAO.get(posicao)
        return self.personagens[i] if i is not None and i < len(self.personagens) else None


def _interpretar(texto: str | None) -> Selecao | None:
    partes = (texto or "").split("|")
    if len(partes) < 4 or not partes[0].isdigit():
        return None
    try:
        atual = int(partes[1])
    except ValueError:
        atual = None
    pin = any(c == "1" for c in partes[3])
    itens = [item.split("^") for item in partes[4:]]
    # Resposta inteira ou nada: nome com '|'/'^' ou o corte de 254 caracteres
    # do lua_value deslocariam os índices -- e o índice é o que se seleciona.
    if len(itens) != int(partes[0]) or any(len(c) != 4 for c in itens):
        return None
    personagens = [Personagem(i, c[0], any(m not in _NAO for m in c[1:]))
                   for i, c in enumerate(itens)]
    return Selecao(personagens, atual, partes[2] == "1", pin)


def ler(pid: int, ctx=None) -> tuple[Selecao | None, str | None]:
    """A tela de personagens como o jogo a vê. `(None, motivo)` = não deu para ler."""
    gate, erro = get_gate(pid)
    if gate is None:
        return None, erro
    texto, erro = gate.lua_value(_SELECAO, ctx=ctx, out_of_game=True)
    selecao = _interpretar(texto)
    return selecao, (None if selecao else (erro or f"resposta inesperada: {texto!r}"))


# A LISTA DE SERVIDORES pelo texto da própria lista (07/12/2026, conta17):
# `getLineItemText(i, 0)` = nome, `(i, 1)` = status ("Online"), `getSelectLine()`
# = a linha marcada (a tela do jogo usa, lay_select_character.lua) e
# `SetSelect(i)` marca (FaustoBot; a imagem viu o realce na mesma linha). O Ok
# continua por clique. Escolhe por igualdade exata e única do nome; o resto, a
# imagem decide como antes.
SERVIDOR_PELO_LUA = True
_LISTA = 'uiGetglobal("laySelectChar.lbLayerSelectChar2.frServies.lstServers")'
_SERVIDORES = (
    f"(function() local l={_LISTA} local n=l:getLineCount() "
    "local s=tostring(n)..'|'..tostring(l:getSelectLine()) for i=0,n-1 do "
    "s=s..'|'..tostring(l:getLineItemText(i,0))..'^'..tostring(l:getLineItemText(i,1)) "
    "end return s end)()"
)


class ListaDeServidores(NamedTuple):
    linhas: list[tuple[str, str]]      # (nome, status), na ordem da tela
    marcada: int | None

    def indice_de(self, nome: str) -> int | None:
        alvo = (nome or "").strip().casefold()
        achados = [i for i, (n, _s) in enumerate(self.linhas) if alvo and n.strip().casefold() == alvo]
        return achados[0] if len(achados) == 1 else None


def _interpretar_servidores(texto: str | None) -> ListaDeServidores | None:
    partes = (texto or "").split("|")
    if len(partes) < 2 or not partes[0].isdigit():
        return None
    itens = [p.split("^") for p in partes[2:]]
    if len(itens) != int(partes[0]) or any(len(c) != 2 for c in itens):
        return None   # resposta cortada (254 caracteres) ou nome com '|'/'^'
    marcada = int(partes[1]) if partes[1].lstrip("-").isdigit() else None
    return ListaDeServidores([(c[0], c[1]) for c in itens], marcada)


def ler_servidores(pid: int, ctx=None) -> tuple[ListaDeServidores | None, str | None]:
    gate, erro = get_gate(pid)
    if gate is None:
        return None, erro
    texto, erro = gate.lua_value(_SERVIDORES, ctx=ctx, out_of_game=True)
    lista = _interpretar_servidores(texto)
    return lista, (None if lista else (erro or f"resposta inesperada: {texto!r}"))


def escolher_servidor(pid: int, nome: str, ctx) -> tuple[int | None, str, bool]:
    """(linha marcada e CONFERIDA, motivo, mexeu na seleção). Linha None = a imagem decide."""
    lista, erro = ler_servidores(pid, ctx)
    if lista is None:
        return None, f"não li a lista ({erro})", False
    indice = lista.indice_de(nome)
    if indice is None:
        return None, f"{nome!r} não está, ou não é único, em {[n for n, _ in lista.linhas]}", False
    status = lista.linhas[indice][1]
    if status != "Online":
        return None, f"{nome!r} com status {status!r}", False
    if lista.marcada == indice:
        return indice, f"{nome!r} já marcado na linha {indice}", False
    gate, erro = get_gate(pid)
    if gate is None:
        return None, f"gate: {erro}", False
    ok, erro = gate.run_lua(f"{_LISTA}:SetSelect({int(indice)})", ctx=ctx, out_of_game=True)
    if not ok:
        return None, f"SetSelect: {erro}", True
    lista, erro = ler_servidores(pid, ctx)   # prova NOVA, nunca o quadro de antes
    if lista is None or lista.marcada != indice or lista.indice_de(nome) != indice:
        return None, "a marcação não ficou na linha pedida", True
    return indice, f"{nome!r} marcado na linha {indice}", True


_FILA = ('(function() local f=uiGetglobal("laySelectChar.frmGameWatting") '
         'if not (f and f:getVisible()) then return nil end '
         'return uiGetglobal("laySelectChar.frmGameWatting.lbWaitNumber"):getText() end)()')


def posicao_na_fila(pid: int, ctx=None) -> int | None:
    """Posição na fila do servidor (texto do `lbWaitNumber`, "76" medido em 07/12/2026); None fora dela."""
    gate, _erro = get_gate(pid)
    if gate is None:
        return None
    texto, _erro = gate.lua_value(_FILA, ctx=ctx, out_of_game=True)
    return int(texto) if texto and texto.strip().isdigit() else None


def entrar(pid: int, posicao: str, ctx, dormir) -> tuple[bool, str]:
    """Seleciona o personagem da `posicao` e entra, conferindo antes. Nunca entra noutro."""
    if not ENTRAR_PELO_LUA:
        return False, "ENTRAR_PELO_LUA desligado"
    selecao, erro = ler(pid, ctx)
    if selecao is None:
        return False, f"não li a seleção ({erro})"
    if selecao.na_fila or selecao.pin:
        return False, "fila ou PIN na tela"
    alvo = selecao.na_posicao(posicao)
    if alvo is None or alvo.bloqueado:
        return False, f"posição {posicao!r} vazia, inválida ou bloqueada"
    indice = alvo.indice
    gate, erro = get_gate(pid)
    if gate is None:
        return False, f"gate: {erro}"
    if selecao.atual != indice:
        ok, erro = gate.run_lua(f"uiCharSelectRole({int(indice)})", ctx=ctx, out_of_game=True)
        if not ok:
            return False, f"uiCharSelectRole: {erro}"
        dormir(1.0)   # o WBOT espera 1 s antes de conferir (frm_wbot_fila.lua l.158-162)
    # Releitura logo antes de entrar, SEMPRE: o EnterGame age no selecionado do
    # momento, e fila ou PIN podem ter aparecido desde a primeira leitura.
    selecao, erro = ler(pid, ctx)
    if selecao is None or selecao.na_fila or selecao.pin:
        return False, "a tela mudou antes de entrar (fila, PIN ou leitura falhou)"
    if selecao.atual != indice or selecao.na_posicao(posicao) != alvo:
        return False, "a seleção não ficou no personagem pedido"
    ok, erro = gate.run_lua("uiCharEnterGame()", ctx=ctx, out_of_game=True)
    return (True, f"entrando em {alvo.nome!r} ({posicao}, índice {indice})") if ok else (False, f"uiCharEnterGame: {erro}")


assert _interpretar("2|0|0|000|Igni001^0^false^nil|Outro^1^false^false") == Selecao(
    [Personagem(0, "Igni001", False), Personagem(1, "Outro", True)], 0, False, False)
assert _interpretar("1|0|1|010|A^0^nil^nil").na_fila and _interpretar("1|0|1|010|A^0^0^0").pin
_S = _interpretar("3|0|0|000|Igni^0^0^0|Sin^0^0^0|Monk^0^0^0")
assert [_S.na_posicao(p).nome for p in ("Center", "Right", "Left")] == ["Igni", "Sin", "Monk"]
assert _interpretar("2|0|0|000|Igni^0^0^0|Sin^0^0^0").na_posicao("Left") is None   # vazia
assert _S.na_posicao("Meio") is None
assert _interpretar("") is None
_L = _interpretar_servidores("2|1|Ruby Lotus (NEW)^Online|Light in the Darkness^Online")
assert _L == ListaDeServidores([("Ruby Lotus (NEW)", "Online"), ("Light in the Darkness", "Online")], 1)
assert _L.indice_de("light in the darkness") == 1 and _L.indice_de("Ruby Lotus") is None
assert _interpretar_servidores("3|0|A^Online|B^Onl") is None
assert _interpretar("2|0|0|000|Igni001^0^0^0|Ou") is None          # cortada nos 254
assert _interpretar("1|0|0|000|Ig|ni^0^0^0") is None                 # nome com '|'
