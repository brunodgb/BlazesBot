"""ANDAR PELO CAMINHO DO JOGO: `uiWorldMap_AutoWalk` pelo ClientGate, sem tela.

O jogo traça e anda o caminho até uma coordenada -- o mesmo pathfinding que o
painel Surroundings usa ao clicar num resultado, mas sem abrir painel, sem
digitar e sem captura de tela (usuário, 16/11/2026: "conseguir chegar a esses
NPCs sem ter que abrir a janela de surroundings e digitar (...) desde que seja
100% funcional e realmente mais rápida").

Medido: Igni003 em Stone City, (270, -539) -> (158, -494), a pé: chegou a 2 u
em 37,6 s. Na volta ao spot do APP (sessão B, 15/11): 104 u em ~26 s, contra
41-44 s da rota segura. A ida ao vendedor da BC pelo Surroundings (conta01, 12
idas em 16/11) leva ~10 s da busca à chegada, ~1,5-2 s deles de painel e
digitação.

Quem chama decide o que fazer com o desfecho; aqui não há reserva. `None` = o
caminho do jogo nem saiu (sem gate, sem continente, comando recusado): a
reserva de quem chama assume na hora.

DEPENDÊNCIA CRUZADA: `bot/` (usa o `ctx` e o ClientGate). Quem usa:
`bot/bc/vendor.py` (antes do Surroundings). A volta ao spot do APP
(`bot/retorno_ao_spot._pelo_autowalk`) tem o mesmo laço com regras do APP por
cima (luta longe do spot e morte suspendem) e deve passar a usar este.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable

from ..core import espera, lugar_pelo_jogo
from ..core.client_gate import get_gate
from ..core.stone_city import NOME_DE_STONE_CITY, esta_em_stone_city
from ..core.zones import MAP_DISTANCE_THRESHOLD

# Interruptor: False = quem chama vai direto pela reserva.
CAMINHO_DO_JOGO = True

# TODA CAMINHADA FORA DA CAVE PELO CAMINHO DO JOGO (usuário, 21/11/2026): o
# `Navigator.goto` fora de instância (`usar_mapa=True`) anda por aqui, perto ou
# longe, sem tecla M, sem tela e sem clique no minimapa. Não chegou: o caminho
# antigo do `goto` (mapa-múndi pela tela, minimapa) assume.
GOTO_PELO_CAMINHO_DO_JOGO = True


def zona_atual(ctx) -> str | None:
    """Nome da zona dito pelo JOGO (`uiWorldMap_GetCurrentZoneInfo().Name`), ou None.

    O nome da memória (`Memory.location`) fica preso depois de renascer: em
    27/11/2026 a xAther, viva em (241,-479), lia 'Cloud Palace' na memória e
    'Stone City' aqui, e a largada da HH gastou 7 itens de retorno por isso.
    Dentro de cave a zona é vazia (None). Lê por `core/lugar_pelo_jogo`.
    Dependência cruzada: `rotina_de_cave._voltar_a_rota_na_largada` (todas as caves).
    """
    lugar = lugar_pelo_jogo.ler(ctx.pid, ctx)
    return lugar.zona if lugar is not None else None


def nome_do_lugar(ctx) -> str | None:
    """A sub-área dita pelo JOGO; sem resposta dele, `Memory.location()`.

    No lugar do `ctx.memory.location()` onde o nome DECIDE: o da memória fica
    preso a cada troca de cena (`core/lugar_pelo_jogo`, medido 07/12/2026).
    """
    return lugar_pelo_jogo.nome_do_lugar(ctx.memory, ctx.pid, ctx)


def em_stone_city(ctx) -> bool:
    """Stone City pela zona do JOGO; sem resposta dele, a coordenada OU o nome.

    A coordenada sozinha errou a oeste: a conta02 em Laurel (-590,-843) e em
    Wei's Village (-355,-640) "estava em Stone City" e andou rotas da cidade dali
    (28/11/2026). E o nome da memória fica preso: o Guild Token da conta01 pousou
    em Stone com 'Moon Dragon Village' na memória, e o bot gastou o Return Charm.
    Dependência cruzada: `retorno_a_cidade` (todas as caves) e o Hollow.
    """
    zona = zona_atual(ctx)
    if zona is not None:
        return zona == NOME_DE_STONE_CITY
    memoria = ctx.memory
    return esta_em_stone_city(memoria.position(), memoria.location())

# Chegou ao raio `perto`: um clique no próprio lugar (centro do minimapa) para o
# AutoWalk ali mesmo. False = o jogo termina o trajeto até o ponto.
PARAR_AO_CHEGAR = True


def _parar_aqui(ctx) -> None:
    """UM clique no centro do minimapa (a própria posição) corta o AutoWalk.

    Usuário, 21/11/2026: chegando no raio, parar ali, sem o auto path do
    mapa-múndi terminar o trajeto até o ponto (o NPC já está ao alcance).
    """
    if PARAR_AO_CHEGAR:
        ctx.right_click(ctx.coords.minimap_center, repetir=False, andar=True)


def no_goto(nav, alvo: tuple[int, int], tolerancia: float, limite: float) -> bool:
    """O trecho do `Navigator.goto` fora da cave. True = chegou a `tolerancia`."""
    if not GOTO_PELO_CAMINHO_DO_JOGO:
        return False
    # PERTO VAI PELO MINIMAPA (usuário, 21/11/2026: "do Rich até a Fay pode só
    # usar o minimapa (...) só porque eles são bem próximos"): abaixo do mesmo
    # limiar de sempre do `goto` (`zones.MAP_DISTANCE_THRESHOLD`, 50 u).
    atual = nav.position()
    if atual is not None and math.dist(atual, alvo) <= MAP_DISTANCE_THRESHOLD:
        return False
    nav.garantir_montaria_para_andar(f"andar pelo caminho do jogo até {alvo}")
    return andar(nav.ctx, alvo, teto=max(5.0, limite - time.time()),
                 perto=tolerancia) == CHEGOU

# Parado este tempo sem ter saído do lugar = o AutoWalk não pegou; depois de
# andar, parado este tempo = parou (chegou onde o jogo achou que era). Mesmo
# valor medido da volta ao spot (`retorno_ao_spot.PARTIDA`).
PARTIDA = 3.0
PASSO_DO_ACOMPANHAMENTO = 0.15

CHEGOU, PAROU, NAO_ANDOU, TETO = "chegou", "parou", "não andou", "teto"


def andar(ctx, alvo: tuple[int, int], *, teto: float, perto: float,
          vigiar: Callable[[], str | None] | None = None) -> str | None:
    """Anda até `alvo` pelo caminho do jogo e acompanha pela posição.

    `perto` = distância que conta como chegada. `vigiar()` roda a cada volta e
    devolve um desfecho para encerrar (ex.: "luta"), ou None para seguir.
    """
    if not CAMINHO_DO_JOGO:
        return None
    gate, _erro = get_gate(ctx.pid)
    if gate is None:
        return None
    continente = _continente(ctx, gate)
    if continente is None:
        ctx.log.debug("Caminho do jogo: o jogo não disse o continente em %.0fs; "
                      "fica a reserva.", TETO_DO_CONTINENTE)
        return None
    ok, _erro = gate.run_lua(f"uiWorldMap_AutoWalk({continente.strip()}, "
                             f"{int(alvo[0])}, {int(alvo[1])})", ctx=ctx)
    if not ok:
        return None
    desfecho = None
    try:
        desfecho = _acompanhar(ctx, alvo, teto, perto, vigiar)
        return desfecho
    finally:
        # Parou sozinho (PAROU/NÃO ANDOU) não precisa; em qualquer outra saída
        # -- chegou, teto, vigiar, Parar do usuário, exceção -- o AutoWalk ainda
        # anda, e o clique no próprio lugar o corta (revisão de 21/11/2026).
        if desfecho not in (PAROU, NAO_ANDOU):
            try:
                _parar_aqui(ctx)
            except Exception:
                pass


# LOGO DEPOIS DE UM POUSO o jogo ainda não diz o continente (30/11/2026, conta01,
# PCP: a perna 2 saiu da chegada em MDV, o AutoWalk desistiu calado em 33 ms e o
# clique de reserva no mapa-múndi não andou; 1 min depois, o mesmo getter deu 17).
# Pergunta até o teto em vez de desistir na primeira leitura vazia.
TETO_DO_CONTINENTE = 3.0
PASSO_DO_CONTINENTE = 0.25


def _continente(ctx, gate) -> str | None:
    """O `ContinentId` do jogo, perguntado até `TETO_DO_CONTINENTE`; `None` = não disse."""
    lido: list[str] = []

    def disse() -> bool:
        valor, _erro = gate.lua_value("uiWorldMap_GetCurrentZoneInfo().ContinentId",
                                      ctx=ctx)
        valor = (valor or "").strip()
        if valor.isdigit():
            lido.append(valor)
            return True
        return False

    espera.ate(disse, ctx=ctx, teto=TETO_DO_CONTINENTE, passo=PASSO_DO_CONTINENTE,
               o_que="continente do caminho do jogo")
    return lido[0] if lido else None


def _acompanhar(ctx, alvo, teto, perto, vigiar) -> str:
    """Acompanha o AutoWalk pela posição até um desfecho."""
    posicao = ctx.memory.position
    inicio = ultimo_movimento = time.monotonic()
    anterior, andou = posicao(), False
    while time.monotonic() - inicio < teto:
        ctx.raise_if_stopped()
        if vigiar is not None and (desfecho := vigiar()):
            return desfecho
        agora = posicao()
        if agora and math.dist(agora, alvo) <= perto:
            return CHEGOU
        if agora and agora != anterior:
            anterior, andou, ultimo_movimento = agora, True, time.monotonic()
        if time.monotonic() - ultimo_movimento > PARTIDA:
            return PAROU if andou else NAO_ANDOU
        ctx.tick(PASSO_DO_ACOMPANHAMENTO)
    return TETO
