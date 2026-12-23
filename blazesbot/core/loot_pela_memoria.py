"""Pegar o loot de um corpo pelo JOGO (ClientGate), sem clique e sem imagem.

POR QUE EXISTE (usuário, 15/11/2026): "ainda fica muito item no chão (...) o
principal são os boss, então tem que garantir os loots dos boss (...) se der para
pegar o loot por memória, seria ainda mais perfeito". O catador por clique depende
de clicar no cadáver na cena 3D e de achar o botão "Pick up all" por imagem.

COMO FUNCIONA (porte do `TreasureBox.LootBody` do FaustoBot v2, que é o
`FUN_00567124` do RaaskiBot v4.13):

    1. evento ABRIR o loot do corpo (`gate.loot_event(ev_loot_open, corpo)`);
    2. a lista de itens do corpo aparece em `[[corpo + loot_body_off] + 8]`, uma
       lista ligada de nós de 12 bytes (`próximo, ?, ponteiro`), e `[ponteiro]` é
       o id do item; espera ela aparecer, perguntando a cada 50 ms;
    3. evento PEGAR para cada item (`loot_event(ev_loot_take, corpo, item)`);
    4. 400 ms e evento FECHAR.

"Corpo" é uma entidade NPC com vida 0 na lista de entidades do jogo
(`lista_de_entidades.ler`): o id dela é o id do corpo. Lista vazia depois de
abrir = sem drop para este personagem (corpo vazio, ou de outro jogador).

SÓ CORPOS DE BOSS (usuário, 15/11/2026: "pega só os itens dos boss, é melhor,
pq no geral o resto é muito lixo"): quem chama passa os nomes, e corpo com
outro nome não é aberto.

NÃO DERRUBA NADA: tudo devolve contagens, e quem chama segue pelos cliques se a
memória não pegou.

DEPENDÊNCIA CRUZADA: mora no `core/` porque é sobre o jogo (abrir um corpo e
pegar os itens), não sobre uma cave. Quem usa: `core/loot_do_boss.py` (só bosses) e
`bot/loot_do_chao.py` (todo mob).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

from . import espera, lista_de_entidades
from .bolsa_pela_memoria import vagas_na_bolsa

# Interruptor: False = o catador segue só pelos cliques.
PEGAR_LOOT_PELA_MEMORIA = True

# A lista de itens aparecer depois do evento de abrir (FaustoBot: 1.500 ms,
# perguntando a cada 50 ms).
TETO_DA_LISTA = 1.5
PASSO_DA_LISTA = 0.05
# Entre os pedidos de item e o evento de fechar: o FaustoBot dá 400 ms fixos;
# aqui é teto -- sai assim que a lista do corpo esvaziar.
TETO_ANTES_DE_FECHAR = 0.4
# Limite de nós lidos na lista de um corpo (FaustoBot: 64).
MAXIMO_DE_ITENS = 64
# Corpos mais longe que isto nem são tentados (unidades de mundo). O FaustoBot
# usa 30 para a Treasure Box; o alcance do pedido no servidor não foi medido aqui.
RAIO_DOS_CORPOS = 30.0


@dataclass
class Resultado:
    corpos: int = 0          # corpos abertos
    pedidos: int = 0         # itens pedidos
    erro: str | None = None
    bolsa: tuple = ()        # (antes, depois), pela memória: a prova do loot

    def __str__(self) -> str:
        if self.erro:
            return f"loot pela memória falhou: {self.erro}"
        bolsa = f" | bolsa {self.bolsa[0]} -> {self.bolsa[1]}" if self.bolsa else ""
        return f"{self.corpos} corpo(s), {self.pedidos} item(ns) pedido(s){bolsa}"


def itens_do_corpo(memoria, endereco: int, deslocamento: int) -> list[int]:
    """Os ids dos itens listados no corpo (vazio se o loot não está aberto)."""
    loot = memoria.read_uint(endereco + deslocamento) if deslocamento else None
    cabeca = memoria.read_uint(loot + 8) if loot else None
    no = memoria.read_uint(cabeca) if cabeca else None
    itens: list[int] = []
    for _ in range(MAXIMO_DE_ITENS):
        if not no or no == cabeca:
            break
        proximo, ponteiro = memoria.read_uint(no), memoria.read_uint(no + 8)
        if proximo is None:
            break
        no = proximo
        item = memoria.read_uint(ponteiro) if ponteiro else None
        if item:
            itens.append(item)
    return itens


def corpos_perto(memoria, nomes: tuple[str, ...] | None,
                 raio: float = RAIO_DOS_CORPOS,
                 ignorar: set[int] | None = None) -> list:
    """Corpos (NPC com vida 0) chamados `nomes`, a até `raio`, do mais perto.

    `nomes=None` = qualquer mob (o APP). `ignorar` = ids já tentados.
    """
    entidades = lista_de_entidades.ler(memoria)
    eu = next((e for e in entidades if e.eu), None)
    if eu is None:
        return []
    corpos = []
    for e in entidades:
        if e.jogador or e.eu or e.dono or e.hp_pct != 0 or not e.nome.strip():
            continue
        if (nomes is not None and e.nome.strip() not in nomes) or (
                ignorar is not None and e.id in ignorar):
            continue
        distancia = math.hypot(e.x - eu.x, e.y - eu.y)
        if distancia <= raio:
            corpos.append((distancia, e))
    corpos.sort(key=lambda c: c[0])
    return [c[1] for c in corpos]


def catar_corpo(ctx, gate, corpo,
                teto_da_lista: float = TETO_DA_LISTA) -> tuple[int, str | None]:
    """Abre, pede cada item e fecha. Devolve (pedidos, erro).

    A LISTA DO CORPO NÃO SE ATUALIZA antes de fechar (medido 15/11/2026,
    conta02, três bosses): os itens pedidos continuavam listados e a bolsa
    subia exatamente o número deles. A prova do loot é a bolsa, não a lista.
    """
    ok, erro = gate.loot_event(gate.ev_loot_open, corpo.id, ctx=ctx)
    if not ok:
        return 0, erro
    itens: list[int] = []
    limite = time.monotonic() + teto_da_lista
    while not itens and time.monotonic() < limite:
        ctx.tick(PASSO_DA_LISTA)
        itens = itens_do_corpo(ctx.memory, corpo.endereco, gate.loot_body_off)
    antes = ctx.memory.bag_count()
    pedidos = sum(1 for item in itens
                  if gate.loot_event(gate.ev_loot_take, corpo.id, item, ctx=ctx)[0])
    if pedidos and antes is not None:
        # Pergunta pela BOLSA (a lista do corpo fica velha até fechar).
        espera.ate(lambda: (ctx.memory.bag_count() or 0) >= antes + pedidos,
                   ctx=ctx, teto=TETO_ANTES_DE_FECHAR, passo=PASSO_DA_LISTA,
                   o_que="loot_pela_memoria.fechar")
    gate.loot_event(gate.ev_loot_close, corpo.id, ctx=ctx)
    return pedidos, None


def catar(ctx, gate, nomes: tuple[str, ...] | None,
          raio: float = RAIO_DOS_CORPOS,
          ignorar: set[int] | None = None,
          teto_da_lista: float = TETO_DA_LISTA) -> Resultado:
    """Cata os corpos chamados `nomes` (os bosses) a até `raio`.

    `nomes=None` = todo corpo (APP). Com `ignorar`, cada corpo tentado entra no
    conjunto e não é aberto de novo.
    """
    if not PEGAR_LOOT_PELA_MEMORIA:
        return Resultado(erro="desligado (PEGAR_LOOT_PELA_MEMORIA)")
    if gate is None or not (gate.ev_loot_open and gate.ev_loot_take
                            and gate.ev_loot_close and gate.loot_body_off):
        return Resultado(erro="o loot pelo jogo não foi achado neste cliente")
    r = Resultado()
    antes = ctx.memory.bag_count()
    corpos = corpos_perto(ctx.memory, nomes, raio)
    if corpos and vagas_na_bolsa(ctx) == 0:   # pela Lua; "não sei" não avisa
        ctx.log.warning("Loot pela memória: a bolsa está CHEIA (0 casas livres); "
                        "o item que não empilha fica no chão.")
    for corpo in corpos:
        if ignorar is not None:
            ignorar.add(corpo.id)
        pedidos, erro = catar_corpo(ctx, gate, corpo, teto_da_lista)
        if erro:
            r.erro = erro
            break
        r.corpos += 1
        r.pedidos += pedidos
    r.bolsa = (antes, ctx.memory.bag_count())
    return r
