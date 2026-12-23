"""A Fada livre longe do chefe de AOE: ela NUNCA pode morrer (usuário, 05/12/2026).

Só vale para os chefes de `ARENAS`. Por ora é só o Flower Aroma: "cada boss pode
ter uma mecânica diferente e nem todos vão precisar fugir" (usuário). Chefe novo
entra aqui, com a arena medida.

O AOE alcança mais que qualquer skill (usuário): quem bate sempre toma. A fada só
escapa ficando longe, e com o morto longe do chefe ela fica ainda mais longe.

MEDIDO NA FAUSTOP (sonda `entidades` pela conta01, 05/12/2026, 586 leituras em
3 min): o chefe é puxado em círculo por quem faz o lure, a ~16 u do centro da
arena, a 3,3 u/s na mediana (máx. 9,3). A FausTOP anda a ~6,5 u/s, fica a ~14 u
do centro, no lado OPOSTO ao chefe, a 21-37 u dele (p10-p90, mínimo 13,3). O
centro (1069,1716) bate com o da rota "Flower Aroma" do DR Lure (caves.json do
FaustoBot, 1070,1717).

O QUE ELA FAZ AQUI: entre os pontos da arena até `RAIO_MAXIMO` do centro, vai ao
mais longe de onde o chefe VAI ESTAR (posição + velocidade, daqui a 0, 1,5 e
3 s), sem passar mais perto dele no caminho do que já está, e só por onde
alguém já andou. Reproduzindo a gravação (reta até o ponto, 6,5 / 5 / 4 u/s):
mínimo 20,2 / 17,7 / 17,1 u; a FausTOP, 13,3. Sem teto de raio ela ia para a
BORDA, que é o trilho por onde o lure arrasta o chefe, e ele vinha por cima
dela (mínimo 9,1 u a 5 u/s). Os números oscilam com cada ajuste (3 min de
amostra): afinar pelo log da luta, não pelo replay.

CHEFE PARADO = AOE POSSÍVEL (usuário: "o AOE forte dele, o boss sempre fica
parado"). Medido: as duas quedas de 1/3 da vida da FausTOP vieram 1,2 e 1,5 s
depois de ele parar; nem toda parada solta o AOE (21 paradas em 3 min, 2
golpes). Parado, a fuga fica urgente: ela anda já para o ponto mais longe. Mas
ele fica parado 46% do tempo (o lure para muito), então parado NÃO impede o
preparo de quem já está a `DISTANCIA_PARA_LANCAR`: com isso ela pode lançar em
56% das leituras do replay; proibindo, 15%.

A ARENA é onde alguém andou (`Arena.limites`), a DodgeMachine inclusive: é ela
quem faz o lure pela borda e nunca morre (usuário). A rota dela sozinha não é a
borda: a FausTOP andou fora dela em 140 de 586 leituras. A grade do data.evp
desta cave (cena `sfb056`) não abre com o leitor de `core/grade_andavel` (zlib
recusa).

AS POÇAS DO CHÃO (usuário, 05/12/2026: "elas dão slow e fica exposta a morte"):
além de roubar a mana do reviver, deixam a fada lenta. Ponto dentro de poça não
vale; ela dentro de uma = fuga urgente; o caminho não atravessa poça (a não ser
saindo da que está). A detecção é a do Damage, `core/pocas_do_chao`.

NÃO MEDIDO (conferir na 1ª luta, pelo log "FADA livre: fujo"):
* o raio do AOE. A FausTOP perdeu 1/3 da vida a 17 u e a 23 u. Por isso foge abaixo
  de `DISTANCIA_DE_FUGA` e só começa um preparo (cura 1,5 s, reviver 5 s) acima
  de `DISTANCIA_PARA_LANCAR`;
* o alcance real do reviver em u (tooltip 150; o FaustoBot usa 49).
"""
from __future__ import annotations

import math
from typing import NamedTuple

from ...core.pocas_do_chao import (
    RAIO_DA_POCA,
    Chefe,
    Rastro,
    perto_demais,
)

Ponto = tuple[int, int]


class Arena(NamedTuple):
    centro: Ponto
    # Até onde ela anda a partir do centro, em `DIRECOES` direções (0 = +x,
    # girando para +y): o raio que alguém de fato andou, menos `FOLGA_DA_PAREDE`.
    limites: tuple[float, ...]


DIRECOES = 16
FOLGA_DA_PAREDE = 2.0
# Chave em minúsculas: o nome do chefe na lista de entidades.
ARENAS: dict[str, Arena] = {
    # Raios: o maior visto em cada direção (5 jogadores, a DodgeMachine do lure
    # inclusive, x 586 leituras + a rota do DR Lure, 05/12/2026). A arena é
    # redonda e pequena (usuário), mas não em volta deste centro: o lado +y (direções 3 e 4) só foi andado até 12-14 u.
    "flower aroma": Arena(centro=(1070, 1717), limites=tuple(r - FOLGA_DA_PAREDE for r in (
        31.1, 30.0, 23.6, 14.4, 12.2, 21.1, 25.8, 27.9,
        30.0, 28.2, 24.4, 22.8, 17.3, 22.5, 26.6, 30.6))),
}

# A medir (ver acima). Abaixo disto ela larga tudo e anda.
DISTANCIA_DE_FUGA = 25.0
# Preparo de cura ou de reviver só começa com o chefe a pelo menos isto.
DISTANCIA_PARA_LANCAR = 28.0
# Teto do centro para fora (replay: 14 -> mín. 18,5 a 6,5 u/s e 17,6 a 4 u/s;
# 16 -> 20,2 e 17,1; 22 -> 20,4 e 16,6; sem teto -> 17,5 e 11,8).
RAIO_MAXIMO = 16.0
# Encurralada (perto e sem ponto melhor sem chegar mais perto), o caminho pode
# passar até a isto do chefe: atravessar de lado é melhor que esperar ele chegar.
PISO_DA_ESCAPADA = 8.0
# Longe o bastante, só anda se o ponto novo for ao menos isto mais longe: a
# FausTOP muda de lugar a cada ~5 s, não a cada leitura.
GANHO_MINIMO = 2.0
# Daqui a quanto o chefe é conferido (s); a velocidade sai do último segundo.
PREVISAO = (0.0, 1.5, 3.0)
PASSO_DO_RAIO = 4.0
RAIOS_EM_VOLTA_DO_MORTO = (8.0, 16.0, 24.0)
# Pedaços do trecho até o ponto, para conferir que o caminho não chega perto.
PEDACOS_DO_TRECHO = 10
# Chegou ao ponto do reviver (u).
CHEGOU_AO_PONTO = 3.0


class Perigo(NamedTuple):
    """O chefe de AOE à vista: a arena dele, ele (com velocidade) e onde eu estou."""

    arena: Arena
    chefe: Chefe
    eu: Ponto
    pocas: tuple[Ponto, ...] = ()   # `core.pocas_do_chao.VigiaDasPocas.ativas`


def arena_de(nome: str) -> Arena | None:
    return ARENAS.get((nome or "").strip().lower())


def longe(p: Ponto, chefe: Chefe) -> float:
    """A menor distância de `p` ao chefe agora e nos próximos segundos."""
    return min(math.dist(p, chefe.daqui_a(t)) for t in PREVISAO)


def _no_raio(centro: Ponto, i: int, r: float) -> Ponto:
    a = 2 * math.pi * i / DIRECOES
    return round(centro[0] + r * math.cos(a)), round(centro[1] + r * math.sin(a))


def _pontos_da_arena(arena: Arena) -> list[Ponto]:
    pontos = [arena.centro]
    for i, limite in enumerate(arena.limites):
        limite = min(limite, RAIO_MAXIMO)
        r = PASSO_DO_RAIO
        while r < limite:
            pontos.append(_no_raio(arena.centro, i, r))
            r += PASSO_DO_RAIO
        pontos.append(_no_raio(arena.centro, i, limite))
    return pontos


def dentro(arena: Arena, p: Ponto) -> bool:
    """O ponto está onde já se andou (limite da direção mais perto)."""
    c = arena.centro
    i = round(math.atan2(p[1] - c[1], p[0] - c[0]) / (2 * math.pi) * DIRECOES) % DIRECOES
    return math.dist(p, c) <= arena.limites[i]


def _trecho(eu: Ponto, p: Ponto) -> list[Ponto]:
    """Os pontos do trecho eu -> p, sem o começo (eu)."""
    return [(round(eu[0] + t * (p[0] - eu[0])), round(eu[1] + t * (p[1] - eu[1])))
            for t in (i / PEDACOS_DO_TRECHO for i in range(1, PEDACOS_DO_TRECHO + 1))]


def _mais_perto_no_caminho(eu: Ponto, p: Ponto, chefe: Ponto) -> float:
    """A menor distância ao chefe no trecho eu -> p."""
    return min(math.dist(q, chefe) for q in _trecho(eu, p))


def _caminho_dentro(arena: Arena, eu: Ponto, p: Ponto) -> bool:
    """O trecho inteiro passa onde já se andou: a reta não corta o lado estreito."""
    return all(dentro(arena, q) for q in _trecho(eu, p))


def _caminho_sem_poca(eu: Ponto, p: Ponto, pocas: tuple[Ponto, ...]) -> bool:
    """O trecho não entra em poça (a de onde ela sai não conta)."""
    saindo = [q for q in pocas if math.dist(eu, q) < RAIO_DA_POCA]
    outras = [q for q in pocas if q not in saindo]
    return not outras or not any(perto_demais(q, outras) for q in _trecho(eu, p))


def melhor_ponto(eu: Ponto, chefe: Chefe, arena: Arena,
                 morto: Ponto | None = None, alcance: float = 0.0,
                 piso: float | None = None, pocas: tuple[Ponto, ...] = ()) -> Ponto | None:
    """O ponto mais longe do chefe a que dá para ir sem chegar mais perto dele.

    Com `morto`, só vale ponto a até `alcance` dele e a `DISTANCIA_PARA_LANCAR`
    do chefe (o reviver é preparo de 5 s parada). `piso`: o mais perto do chefe
    que o caminho pode passar (padrão: onde ela está). None = nenhum.
    """
    if piso is None:
        piso = min(math.dist(eu, chefe.pos), DISTANCIA_PARA_LANCAR)
    candidatos = _pontos_da_arena(arena) + [eu]
    if morto is not None:
        candidatos += [_no_raio(morto, i, r) for r in RAIOS_EM_VOLTA_DO_MORTO
                       for i in range(DIRECOES)]
        candidatos = [c for c in candidatos if dentro(arena, c) or c == eu]
        candidatos = [c for c in candidatos if math.dist(c, morto) <= alcance
                      and longe(c, chefe) >= DISTANCIA_PARA_LANCAR]
    # Fora da arena (o chefe a jogou ali, ou o respawn), qualquer trecho vale.
    fora = not dentro(arena, eu)
    validos = [c for c in candidatos
               if not perto_demais(c, list(pocas))
               and (c == eu or (_mais_perto_no_caminho(eu, c, chefe.pos) >= piso - 0.5
                                and (fora or _caminho_dentro(arena, eu, c))
                                and _caminho_sem_poca(eu, c, pocas)))]
    if not validos:
        return None
    return max(validos, key=lambda c: (round(longe(c, chefe)), -math.dist(c, eu)))


def para_onde_fugir(eu: Ponto, chefe: Chefe, arena: Arena,
                    pocas: tuple[Ponto, ...] = ()) -> Ponto | None:
    """Para onde andar agora, ou None (fica). Perto demais anda; longe, só se valer."""
    agora = longe(eu, chefe)
    na_poca = perto_demais(eu, list(pocas))
    perto = urgente(eu, chefe, pocas)
    alvo = melhor_ponto(eu, chefe, arena, pocas=pocas)
    if perto and (alvo is None or (not na_poca and longe(alvo, chefe) <= agora + 1)):
        # ENCURRALADA: parada, o chefe chega nela. Atravessa passando de lado.
        alvo = melhor_ponto(eu, chefe, arena, piso=PISO_DA_ESCAPADA, pocas=pocas)
    if alvo is None or alvo == eu:
        return None
    depois = longe(alvo, chefe)
    if na_poca or (perto and depois > agora + 1):
        return alvo   # na poça qualquer ponto fora dela serve (ela já não vale)
    return alvo if depois >= agora + GANHO_MINIMO else None


def urgente(eu: Ponto, chefe: Chefe, pocas: tuple[Ponto, ...] = ()) -> bool:
    """Perto demais agora ou daqui a pouco, ele parado (o AOE forte) ou ela na poça."""
    return (longe(eu, chefe) < DISTANCIA_DE_FUGA or chefe.soltando_aoe
            or perto_demais(eu, list(pocas)))


def pode_lancar(eu: Ponto, chefe: Chefe) -> bool:
    """Começar um preparo (cura 1,5 s, reviver 5 s) aqui é seguro."""
    return longe(eu, chefe) >= DISTANCIA_PARA_LANCAR


def _autoconferir() -> None:
    a = ARENAS["flower aroma"]
    c = a.centro
    parado = (0.0, 0.0)
    # Chefe a leste: ela vai para oeste, longe, e dentro da arena.
    chefe = Chefe((c[0] + 16, c[1]), parado)
    p = para_onde_fugir((c[0] + 4, c[1]), chefe, a)
    assert p is not None and p[0] < c[0] and math.dist(p, chefe.pos) >= 30 and dentro(a, p), p
    # Já no ponto mais longe: fica.
    assert para_onde_fugir(melhor_ponto(p, chefe, a), chefe, a) is None
    # O chefe chega pelo lado dela: não passa mais perto dele no caminho.
    eu = (c[0] + 10, c[1] + 10)
    chefe = Chefe((c[0] + 16, c[1] + 6), parado)
    p = para_onde_fugir(eu, chefe, a)
    assert p is not None and _mais_perto_no_caminho(eu, p, chefe.pos) >= math.dist(eu, chefe.pos) - 0.5
    # A previsão: o chefe vindo para oeste a 6 u/s faz o oeste valer menos.
    indo = Chefe((c[0] + 16, c[1]), (-6.0, 0.0))
    assert longe((c[0] - 18, c[1]), indo) < longe((c[0] - 18, c[1]), Chefe(indo.pos, parado))
    # Reviver: ponto ao alcance do morto e longe do chefe; impossível dá None.
    morto = (c[0] - 10, c[1])
    p = melhor_ponto((c[0] - 18, c[1]), Chefe((c[0] + 16, c[1]), parado), a, morto, 30.0)
    assert p is not None and math.dist(p, morto) <= 30.0
    assert melhor_ponto(c, Chefe((c[0] + 1, c[1]), parado), a, (c[0] + 2, c[1]), 3.0) is None
    # Na poça: sai dela, mesmo já longe do chefe; e o ponto escolhido fica fora.
    eu = melhor_ponto((c[0] - 4, c[1]), Chefe((c[0] + 16, c[1]), parado), a)
    poca = (eu,)
    p = para_onde_fugir(eu, Chefe((c[0] + 16, c[1]), parado), a, poca)
    assert p is not None and not perto_demais(p, list(poca)), (eu, p)
    # O rastro: 5 u em 1 s para +x; depois parado 0,5 s = AOE possível.
    r = Rastro()
    r.ver((0, 0), 10.0)
    assert r.ver((5, 0), 11.0).vel == (5.0, 0.0)
    assert r.ver((5, 0), 11.5).soltando_aoe and pode_lancar((5, 40), r.ver((5, 0), 11.6))
    assert not r.ver((5, 0), 30.0).soltando_aoe   # sumiu e voltou: parado do zero
    assert not pode_lancar((5, 20), r.ver((5, 0), 11.7))


_autoconferir()
