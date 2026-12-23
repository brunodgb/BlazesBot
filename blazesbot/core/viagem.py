"""Planejador de viagem: de uma estação a outra pelas linhas de transporte (P10, 07/12/2026).

Grafo com dois tipos de aresta, sobre os dados de `core/estacoes_do_mundo` (WBOT):
  * a LINHA (`traffic:Station?from=A&to=B` no NPC de A), filtrada pelo nível;
  * o trecho A PÉ entre duas estações da mesma ZONA (`dados_do_mundo.ZONAS`, o
    retângulo da cidade); chegar por uma linha põe o personagem junto do NPC da
    estação de chegada (`hollow/mapa_hollow`). Estação fora de zona conhecida só
    se liga por linha: andar pelo mapa aberto não é planejado.

Custo LEXICOGRÁFICO: (saltos de transporte, preço, distância a pé). Nenhum peso
"andar x teleporte" entra sem medição -- os 60/3000/150 do WBOT não foram medidos
aqui. shortcut: o trecho a pé presume a zona andável de ponta a ponta; quando um
caminho medido reprovar, use a grade do `data.evp` (`tools/grade_do_evp`).

Ainda não dirige nada: as rotas do Hollow e da BC seguem fixas. Mora em `core/`
porque só importa `core/` (regra dos imports, AGENTS.md).
"""
from __future__ import annotations

import heapq
import math
from typing import NamedTuple

from .dados_do_mundo import ZONAS, Zona
from .estacoes_do_mundo import ESTACOES, LINHAS, Estacao, Linha


class Trecho(NamedTuple):
    de: int
    para: int
    linha: Linha | None      # None = a pé


def _a_pe(a: Estacao, b: Estacao) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def _zona(est: Estacao, zonas) -> int | None:
    return next((z.id for z in zonas if z.cena == est.cena
                 and z.esquerda <= est.x <= z.direita and z.baixo <= est.y <= z.cima), None)


def planejar(de: int, para: int, nivel: int, *, estacoes: dict[int, Estacao] = ESTACOES,
             linhas: list[Linha] = LINHAS, zonas=None) -> list[Trecho] | None:
    """Os trechos da estação `de` até `para` para um personagem de `nivel`; `None` = sem rota."""
    if de not in estacoes or para not in estacoes:
        return None
    saidas: dict[int, list[Linha]] = {}
    for linha in linhas:
        if linha.nivel_min <= nivel <= linha.nivel_max and linha.para in estacoes:
            saidas.setdefault(linha.de, []).append(linha)
    zonas = list(ZONAS.values() if isinstance(ZONAS, dict) else ZONAS) if zonas is None else zonas
    zona_de = {eid: _zona(est, zonas) for eid, est in estacoes.items()}
    por_zona: dict[int, list[int]] = {}
    for eid, z in zona_de.items():
        if z is not None:
            por_zona.setdefault(z, []).append(eid)

    melhor = {de: (0, 0, 0.0)}
    veio: dict[int, Trecho] = {}
    fila = [(0, 0, 0.0, de)]
    while fila:
        saltos, preco, pe, atual = heapq.heappop(fila)
        if atual == para:
            break
        if (saltos, preco, pe) > melhor[atual]:
            continue
        vizinhos = [(lin.para, (saltos + 1, preco + lin.preco, pe), lin)
                    for lin in saidas.get(atual, [])]
        vizinhos += [(eid, (saltos, preco, pe + _a_pe(estacoes[atual], estacoes[eid])), None)
                     for eid in por_zona.get(zona_de[atual], []) if eid != atual]
        for prox, custo, lin in vizinhos:
            if custo < melhor.get(prox, (math.inf, math.inf, math.inf)):
                melhor[prox] = custo
                veio[prox] = Trecho(atual, prox, lin)
                heapq.heappush(fila, (*custo, prox))
    if para not in melhor:
        return None
    rota, no = [], para
    while no != de:
        rota.append(veio[no])
        no = veio[no].de
    return rota[::-1]


def _teste() -> None:
    e = {1: Estacao(1, 0, 0, 0, "", "A"), 2: Estacao(1, 10, 0, 0, "", "A2"),
         3: Estacao(2, 0, 0, 0, "", "B"), 4: Estacao(3, 0, 0, 0, "", "C")}
    ls = [Linha(2, 3, 1, 99, 100), Linha(3, 4, 1, 99, 100), Linha(1, 4, 50, 99, 900)]
    z = [Zona(1, 1, -5, 5, 15, -5, 0, 0, "A")]
    baixo = planejar(1, 4, 10, estacoes=e, linhas=ls, zonas=z)
    assert [(t.de, t.para, t.linha is None) for t in baixo] == [(1, 2, True), (2, 3, False), (3, 4, False)]
    assert [(t.de, t.para) for t in planejar(1, 4, 60, estacoes=e, linhas=ls, zonas=z)] == [(1, 4)]
    assert planejar(4, 1, 60, estacoes=e, linhas=ls, zonas=z) is None
    assert planejar(1, 4, 10, estacoes=e, linhas=ls, zonas=[]) is None   # sem zona, sem a pé


_teste()
