"""ROTA SEGURA: o caminho até o spot que passa LONGE dos mobs, na grade real do mapa.

Fase 2/3 da volta segura (usuário, 07/11/2026): *"analisar onde tem maior
concentração de mob e evitar aquela área, passar por onde tem menos"*. Ao vivo
(23:07:20) uma conta reviveu na cidade, voltou SOZINHA pelo auto-path do jogo e
morreu em (-71,1128); na ida do arranque as 5 chegaram ao spot com 40-61% de vida.

  * GRADE: a área andável do mapa, extraída do `data.evp` do cliente
    (`docs/decisoes/hh.md`, 03/11/2026, vale para qualquer cena). Fica em
    `data/grades/<cena>.npy` (0 andável) + `<cena>.json` com os mapas que ela
    cobre e o deslocamento: linha = y + `dlinha`, coluna = x + `dcoluna`.
    Cloud Island = cena `world2`, linha = y - 256, coluna = x + 1024 (99,74% de
    385 posições reais andáveis, 07/11/2026).
  * MOBS: `core/censo_de_mobs` (`data/mobs/<mapa>.json`): centro `cx,cy` e
    andança `r` de cada mob.
  * CUSTO: passo andável = 1; perto de parede (< `FOLGA_DA_PAREDE`) mais caro;
    dentro de `AGGRO + r` de um mob, mais caro quanto mais perto. `AGGRO` = p90 do
    início da perseguição medido na HH (21,1 u; 26 u ou mais quase nada vem).
  * WAYPOINTS: o A* simplificado em pontos a no máximo `PASSO_MAXIMO` u, cada um
    visível do anterior sem encostar em parede -- todos cabem no clique do
    minimapa (`retorno_ao_spot.LIMIAR_DO_MINIMAPA` = 35).

Medido com o censo de 07/11 23:34 (spot (-96,1165), revive (-145,1014)): auto-path
real 307 u com 38% do trajeto dentro do aggro; rota segura 218 u com 27%.

Sem grade do mapa, ou sem caminho: `None`, e quem chama segue no auto-path.
Quem usa: `bot/retorno_ao_spot._voltar`.
"""
from __future__ import annotations

import heapq
import itertools
import json
import math
from pathlib import Path

import numpy as np

from . import censo_de_mobs

# Interruptor: False = nunca planeja (a volta é só pelo auto-path do jogo).
# DESLIGADO (07/11/2026 23:46, ao vivo): com o censo só no spot, o A* contornou
# o aglomerado por área NUNCA VISTA (oeste/sul) e 2 contas morreram lá (Yellow
# Robe Monster, Psychic) -- área desconhecida não é área segura. Ver hh/time-do-app.
# RELIGADA em 08/11/2026 16:41 depois da borda + chão andado: ao vivo, do
# nascimento (-145,1014) ao spot em 60 s, chegou com 50% (11 s de batalha na
# costa leste); antes, 16 de 23 voltas da mesma origem falhavam.
ROTA_SEGURA = True

PASTA_DAS_GRADES = Path("data") / "grades"
AGGRO = 21.0            # u, p90 do início da perseguição (HH, montado)
PESO_DO_MOB = 40.0      # custo extra no centro do aggro (cai ao quadrado até a borda)
FOLGA_DA_PAREDE = 2     # células
PESO_DA_PAREDE = 3.0
PASSO_MAXIMO = 25       # u entre waypoints (o minimapa alcança 35)
# O clique do minimapa erra 1 u (`docs/REGRAS-DO-JOGO.md`): waypoint na quina
# (366,1986) caía na parede, e o jogo mandava dar a volta (11 u para trás, visto
# ao vivo em 22/12/2026; a conta08 travou no mesmo ponto às 04:48).
FOLGA_DO_WAYPOINT = 3   # células até a parede
AFASTA_ATE = 4          # u que um waypoint pode sair do lugar
MARGEM = 80             # u em volta de início e fim no recorte do A*
MINIMO_DE_LEITURAS = 3  # mob visto menos que isto não conta
# CHÃO CONHECIDO (correção de 07/11/2026 23:46, 2 mortes em área nunca vista):
# a rota só passa onde alguma conta já pisou (`censo_de_mobs`, "andado"), alargado
# por `ALCANCE_DO_CONHECIDO`; fora disso o passo custa `CUSTO_DO_DESCONHECIDO` a
# mais, e se menos de `MINIMO_CONHECIDO` do caminho for chão conhecido não há rota.
# Chão onde se pisou EM COMBATE custa até `PESO_DO_COMBATE` a mais.
ALCANCE_DO_CONHECIDO = 3
CUSTO_DO_DESCONHECIDO = 30.0
MINIMO_CONHECIDO = 0.95
PESO_DO_COMBATE = 15.0
# PELA BORDA DA ILHA (usuário, 08/11/2026): *"passar mais pela borda da ilha até
# chegar perto do spot e daí ir pelo minimapa"*. A faixa até `FAIXA_DA_BORDA` u
# do mar conta como chão conhecido; mais para dentro, cada `FAIXA_DA_BORDA` u
# custa `PESO_DO_INTERIOR` a mais. 56 u = p90 da distância ao mar na trilha da
# praia que o usuário andou (08/11 16:12, 459 amostras, 0 batalha; mediana 37).
PELA_BORDA = True
FAIXA_DA_BORDA = 56.0
PESO_DO_INTERIOR = 30.0
# Perto do spot vale o minimapa (`retorno_ao_spot` usa este número): ali não se
# exige chão conhecido -- o spot É o aglomerado.
ZONA_DO_SPOT = 35
# PERIGO PELO MAIOR, NÃO PELA SOMA: o censo guardava mob por id e o id muda a cada
# respawn (8159 "mobs" em Cloud Island), então somar fazia o mesmo mob renascido
# valer dezenas de vezes e a rota fugia de trilha andada sem batalha. Desde
# 21/11/2026 o censo agrupa por ponto de nascimento; o maior segue valendo.
PERIGO_PELO_MAIOR = True
# MENOR CAMINHO PRIMEIRO, DESVIO DEPOIS (usuário, 26/11/2026): "o caminho ideal
# é sempre o menor e depois o mais seguro (...) se der para desviar de um mob ou
# outro, melhor, mas o desviar é secundário". O A* também traça o menor caminho
# andável (só parede pesa); o que desvia só vale se for no máximo
# `TOLERANCIA_DO_DESVIO` mais longo. Ao vivo no mesmo dia, do renascer do Moon
# Dragon Harbor: pelos waypoints 69 s e 0 s de luta; pelo caminho do jogo 78 s e
# 9 s de luta. ERA 10%: em 22/12/2026 o desvio 9% mais longo ganhava no caminho do
# renascer ao spot do templo e serpenteava (458 graus de viradas contra 260), com
# os mesmos 85% do trajeto dentro do aggro. O usuário viu como "vai e volta".
MENOR_CAMINHO_PRIMEIRO = True
TOLERANCIA_DO_DESVIO = 0.05
_MARES: dict[str, np.ndarray] = {}

_GRADES: dict[str, tuple] = {}


def _grade_do_mapa(mapa: str):
    """(grade, dlinha, dcoluna) da cena que cobre `mapa`, ou None."""
    if mapa in _GRADES:
        return _GRADES[mapa]
    achado = None
    for meta in PASTA_DAS_GRADES.glob("*.json"):
        try:
            m = json.loads(meta.read_text(encoding="utf-8"))
            if mapa in m.get("mapas", ()):
                achado = (np.load(PASTA_DAS_GRADES / m["arquivo"]), int(m["dlinha"]), int(m["dcoluna"]))
                break
        except (OSError, ValueError, KeyError):
            continue
    if achado is not None:   # "sem grade" não fica: `grade_andavel.garantir` pode estar gerando
        _GRADES[mapa] = achado
    return achado


def _distancia_do_mar(mapa: str, grade) -> np.ndarray:
    """Distância (u) de cada célula ao mar: o bloqueado que encosta na borda da grade."""
    import cv2

    if mapa not in _MARES:
        _n, rotulo = cv2.connectedComponents((grade != 0).astype(np.uint8), connectivity=4)
        bordas = np.unique(np.concatenate([rotulo[0], rotulo[-1], rotulo[:, 0], rotulo[:, -1]]))
        mar = np.isin(rotulo, bordas[bordas != 0])
        _MARES[mapa] = cv2.distanceTransform((~mar).astype(np.uint8), cv2.DIST_L2, 3)
    return _MARES[mapa]


def _censo(mapa: str):
    """(mobs [(cx, cy, r)], andado {(x, y): (vezes, em_combate)})."""
    dados = censo_de_mobs.ler(mapa)   # a base do pacote + o aprendido aqui
    mobs =[(m["cx"], m["cy"], m.get("r", 0.0)) for m in dados.get("mobs", {}).values()
            if m.get("n", 0) >= MINIMO_DE_LEITURAS and "cx" in m]
    andado = {tuple(int(v) for v in k.split(",")): tuple(n) for k, n in dados.get("andado", {}).items()}
    return mobs, andado


def planejar(mapa, inicio, fim) -> list[tuple[int, int]] | None:
    """Waypoints de `inicio` até `fim` (inclusive), ou None. Nunca levanta."""
    if not ROTA_SEGURA or not isinstance(mapa, str):
        return None
    try:
        return _planejar(mapa, (int(inicio[0]), int(inicio[1])), (int(fim[0]), int(fim[1])))
    except Exception:
        return None


def _planejar(mapa, inicio, fim):
    import cv2

    achado = _grade_do_mapa(mapa)
    if achado is None:
        return None
    grade, dl, dc = achado
    x0 = min(inicio[0], fim[0]) - MARGEM
    y0 = min(inicio[1], fim[1]) - MARGEM
    largura = abs(inicio[0] - fim[0]) + 2 * MARGEM
    altura = abs(inicio[1] - fim[1]) + 2 * MARGEM
    l0, c0 = y0 + dl, x0 + dc
    if l0 < 0 or c0 < 0 or l0 + altura > grade.shape[0] or c0 + largura > grade.shape[1]:
        return None
    livre = grade[l0:l0 + altura, c0:c0 + largura] == 0
    parede = cv2.distanceTransform(livre.astype(np.uint8), cv2.DIST_L2, 3)
    so_parede = np.ones(livre.shape, np.float32) + np.where(parede < FOLGA_DA_PAREDE, PESO_DA_PAREDE, 0)
    custo = so_parede.copy()
    yy, xx = np.mgrid[y0:y0 + altura, x0:x0 + largura]
    mobs, andado = _censo(mapa)
    pisado = np.zeros(livre.shape, np.uint8)
    combate = np.zeros(livre.shape, np.float32)
    passo = censo_de_mobs.CELULA
    for (x, y), (n, em_combate) in andado.items():
        linha, coluna = y - y0, x - x0
        if 0 <= linha < altura - passo and 0 <= coluna < largura - passo:
            pisado[linha:linha + passo, coluna:coluna + passo] = 1
            combate[linha:linha + passo, coluna:coluna + passo] = em_combate / max(n, 1)
    nucleo = np.ones((2 * ALCANCE_DO_CONHECIDO + 1,) * 2, np.uint8)
    conhecido = cv2.dilate(pisado, nucleo) > 0
    perto_do_spot = np.hypot(xx - fim[0], yy - fim[1]) <= ZONA_DO_SPOT
    conhecido |= perto_do_spot
    if PELA_BORDA:
        mar = _distancia_do_mar(mapa, grade)[l0:l0 + altura, c0:c0 + largura]
        conhecido |= mar <= FAIXA_DA_BORDA
        custo += (PESO_DO_INTERIOR * np.clip(mar / FAIXA_DA_BORDA - 1, 0, None)).astype(np.float32)
    custo += np.where(conhecido, 0, CUSTO_DO_DESCONHECIDO).astype(np.float32)
    custo += (PESO_DO_COMBATE * cv2.dilate(combate, nucleo)).astype(np.float32)
    perigo = np.zeros(livre.shape, np.float32)
    # SÓ O RECORTE QUE O AGGRO TOCA (15/11/2026). Era a janela inteira para
    # cada mob do censo: Cloud Island tem ~45 mil, e o plano levava 48 s numa
    # volta de 104 u (WizzOfBlazes parada ~1 min antes de andar). Fora do
    # raio o mob soma 0 -- o resultado é o mesmo, sem a conta inútil.
    # Cada renascimento entra no censo como mob novo no mesmo lugar (Cloud
    # Island: 86 mil leituras, 10,7 mil posições): pelo MAIOR, repetir a mesma
    # posição não muda nada, então cada uma é calculada uma vez.
    for cx, cy, r in (set(mobs) if PERIGO_PELO_MAIOR else mobs):
        raio = AGGRO + r
        c1, c2 = max(0, int(cx - raio) - x0), min(largura, int(cx + raio) + 2 - x0)
        l1, l2 = max(0, int(cy - raio) - y0), min(altura, int(cy + raio) + 2 - y0)
        if c1 >= c2 or l1 >= l2:
            continue
        d = np.hypot(xx[l1:l2, c1:c2] - cx, yy[l1:l2, c1:c2] - cy)
        este = np.where(d < raio, PESO_DO_MOB * ((raio - d) / raio) ** 2, 0).astype(np.float32)
        janela = perigo[l1:l2, c1:c2]
        perigo[l1:l2, c1:c2] = np.maximum(janela, este) if PERIGO_PELO_MAIOR else janela + este
    # ANDADO SEM BATALHA É PROVA; o censo é histórico (08/11/2026: a trilha da
    # praia, 0 batalha, era evitada pelo perigo de mobs renascidos).
    sem_batalha = cv2.dilate(((pisado > 0) & (combate == 0)).astype(np.uint8), nucleo) > 0
    custo += np.where(sem_batalha, 0, perigo).astype(np.float32)
    a, b = (inicio[1] - y0, inicio[0] - x0), (fim[1] - y0, fim[0] - x0)
    caminho = _astar(livre, custo, a, b)
    if caminho is not None and sum(conhecido[p] for p in caminho) < MINIMO_CONHECIDO * len(caminho):
        caminho = None       # chão desconhecido demais para o desvio
    curto = _astar(livre, so_parede, a, b) if MENOR_CAMINHO_PRIMEIRO else None
    if curto is not None and (caminho is None or _comprimento(caminho)
                              > (1 + TOLERANCIA_DO_DESVIO) * _comprimento(curto)):
        pontos = [(c + x0, l + y0) for l, c in curto]
        return _afastar_da_parede(_esticar(pontos, livre, x0, y0), livre, parede, x0, y0)
    if caminho is None:
        return None          # sem caminho: o auto-path assume
    pontos = [(c + x0, l + y0) for l, c in caminho]
    return _afastar_da_parede(_simplificar(pontos, livre, conhecido, x0, y0),
                              livre, parede, x0, y0)


def _comprimento(caminho) -> float:
    return sum(math.dist(p, q) for p, q in itertools.pairwise(caminho))


def _astar(livre, custo, a, b):
    if not (livre[a] and livre[b]):
        return None
    altura, largura = livre.shape
    dist, pai, fila = {a: 0.0}, {}, [(0.0, a)]
    passos = ((-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
              (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414))
    while fila:
        _f, u = heapq.heappop(fila)
        if u == b:
            caminho = [b]
            while caminho[-1] != a:
                caminho.append(pai[caminho[-1]])
            return caminho[::-1]
        for dl, dc, w in passos:
            v = (u[0] + dl, u[1] + dc)
            if not (0 <= v[0] < altura and 0 <= v[1] < largura) or not livre[v]:
                continue
            nd = dist[u] + w * float(custo[v])
            if nd < dist.get(v, math.inf):
                dist[v], pai[v] = nd, u
                heapq.heappush(fila, (nd + math.hypot(v[0] - b[0], v[1] - b[1]), v))
    return None


def _esticar(pontos, livre, x0, y0):
    """O menor caminho em RETAS: vai ao ponto mais longe à vista e parte cada reta
    em passos de até `PASSO_MAXIMO`. O A* de 8 direções faz degraus; simplificado
    de 25 em 25 u, cada degrau virava curva."""
    saida = [pontos[0]]
    for a, b in itertools.pairwise(_simplificar(pontos, livre, livre, x0, y0, len(pontos))):
        partes = math.ceil(math.dist(a, b) / PASSO_MAXIMO)
        saida += [(round(a[0] + (b[0] - a[0]) * i / partes),
                   round(a[1] + (b[1] - a[1]) * i / partes)) for i in range(1, partes + 1)]
    return saida


def _afastar_da_parede(rota, livre, parede, x0, y0):
    """Tira da parede cada waypoint do meio: vai ao ponto com mais folga (até
    `FOLGA_DO_WAYPOINT`) e mais perto dele que os dois vizinhos ainda enxergam."""
    rota = list(rota)
    lado = range(-AFASTA_ATE, AFASTA_ATE + 1)
    for i in range(1, len(rota) - 1):
        def nota(p, wp=rota[i]):
            folga = min(float(parede[p[1] - y0, p[0] - x0]), FOLGA_DO_WAYPOINT)
            return -folga, math.dist(p, wp)

        perto = sorted(((rota[i][0] + dx, rota[i][1] + dy) for dx in lado for dy in lado
                        if math.hypot(dx, dy) <= AFASTA_ATE), key=nota)
        rota[i] = next((p for p in perto if _visivel(rota[i - 1], p, livre, x0, y0)
                        and _visivel(p, rota[i + 1], livre, x0, y0)), rota[i])
    return rota


def _visivel(p, q, permitido, x0, y0) -> bool:
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1]))) or 1
    return all(permitido[round(p[1] + (q[1] - p[1]) * i / n) - y0,
                         round(p[0] + (q[0] - p[0]) * i / n) - x0] for i in range(n + 1))


def _simplificar(pontos, livre, conhecido, x0, y0, alcance=PASSO_MAXIMO):
    permitido = livre & conhecido
    saida, i = [pontos[0]], 0
    while i < len(pontos) - 1:
        j = min(len(pontos) - 1, i + alcance)
        while j > i + 1 and not _visivel(pontos[i], pontos[j], permitido, x0, y0):
            j -= 1
        saida.append(pontos[j])
        i = j
    return saida
