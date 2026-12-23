"""O CENSO DOS MOBS: onde cada mob de cada mapa fica, e até onde ele anda.

Fase 1 da volta segura ao spot (usuário, 07/11/2026): *"evitando passar por
vários mobs (...) analisar onde tem maior concentração de mob e evitar aquela
área"*. Regra do jogo (REGRAS-DO-JOGO): o mob nasce SEMPRE no mesmo ponto e anda
até uma distância dele -- quanto, ninguém sabe. É isso que o censo mede: por mob
(id), o centro das posições vistas e o maior afastamento dele (`r`).

Ligado ao `BotContext.tick` ao lado do `aprendiz_de_rotas` (toda espera de toda
conta), no máximo a cada `PASSO_DO_CENSO` por conta. Só lê memória
(`core.lista_de_entidades`) e grava `data/mobs/<mapa>.json` a cada
`GRAVAR_A_CADA`, somando ao que já havia. Nunca levanta e não manda nada ao jogo.

UM REGISTRO POR PONTO DE NASCIMENTO, não por id (21/11/2026). O id muda a cada
respawn, e guardar por id fez o arquivo crescer sem fim (182 mil "mobs" em
Cloud Island). Ids de mesmo nome a até `MESMO_NASCIMENTO` se fundem; arquivo no
formato antigo (por id) é reagrupado sozinho na gravação seguinte.

Quem usa: `core/desvio_de_mobs` (a fase 2, feita em 07-08/11/2026): a rota
segura da volta ao spot do APP, A* na grade de colisão com custo alto perto dos
mobs e barato no chão já andado.
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
from pathlib import Path

from . import lista_de_entidades
from .raiz import raiz_do_bot

# Interruptor: False = não lê nem grava nada.
#
# Desligado e religado em 21/11/2026 (usuário). Guardado por id, o arquivo só
# crescia (~85 MB; Cloud Island 37 MB, 182 mil ids), e regravá-lo a cada
# `GRAVAR_A_CADA` prendia o GIL e congelava o PROCESSO INTEIRO 1-1,7 s a cada
# 2 min. Agrupado por ponto de nascimento (`_agrupar`): 1.199 pontos, gravação
# de 2-15 ms por mapa. Ver `docs/decisoes/time-do-app.md`, "Censo de mobs".
CENSO_DE_MOBS = True

PASSO_DO_CENSO = 5.0        # s entre leituras da mesma conta
GRAVAR_A_CADA = 120.0       # s entre gravações em disco
# Ids de mesmo nome com centros a até isto são O MESMO mob renascido. Medido em
# 21/11/2026 nos 6 maiores mapas: centro ao vizinho de mesmo nome p90 0,0-0,9 u,
# p99 1,0-3,2 u; a 2 u Cloud Island cai de 182 mil ids para 1.199 pontos.
MESMO_NASCIMENTO = 2.0
# Só a ANDANÇA LIVRE conta: mob ferido ou colado em mim está lutando/perseguindo
# (1ª gravação, 07/11/2026: r de 68 u no Subway da HH era perseguição).
LONGE_DE_MIM = 8.0          # u; mais perto que isto não entra
# O CHÃO ANDADO (07/11/2026): onde a conta pisou, em células de `CELULA` u, com
# quantas vezes e quantas em combate -- a rota segura só passa por chão conhecido
# (às 23:46 ela cortou por área nunca vista e 2 contas morreram lá).
CELULA = 2
PASTA = Path("data") / "mobs"
# A BASE QUE VAI A TODOS (usuário, 26/11/2026: "o ideal é ele ter uma memória
# disso, mesmo que aprendeu no meu computador, quando eu subir a atualização ir
# para todos, e pegar as informações de quem usa o bot também"). Versionada e
# enviada no pacote (`tools/empacotar.AO_LADO`); montada com
# `tools/juntar_conhecimento` a partir do `data/mobs` daqui e dos zips de logs
# dos amigos (o `core/zip_dos_logs` leva o `data/mobs` de cada um). Só leitura:
# o bot grava no `PASTA` local, e `ler` junta os dois.
PASTA_BASE = raiz_do_bot() / "conhecimento" / "mobs"

_TRAVA = threading.Lock()
_ULTIMA: dict[str, float] = {}
_PENDENTE: dict[str, dict] = {}      # mapa -> {id: {"nome", "pts": [(x, y)]}}
_ANDADO: dict[str, dict] = {}        # mapa -> {"x,y": [vezes, em_combate]}
_GRAVADO_EM = [time.monotonic()]


def _arquivo(mapa: str, pasta: Path = PASTA) -> Path:
    return pasta / (re.sub(r"[^A-Za-z0-9_-]+", "_", mapa).strip("_") + ".json")


def juntar(*todos: dict) -> dict:
    """Um censo só a partir de vários do mesmo mapa: mobs reagrupados pelo
    ponto de nascimento (`_agrupar`) e chão andado somado."""
    saida = {"mapa": next((d.get("mapa") for d in todos if d.get("mapa")), ""),
             "mobs": {}, "andado": {}}
    registros = []
    for d in todos:
        registros += [m for m in d.get("mobs", {}).values() if "cx" in m]
        for chave, (n, em_combate) in d.get("andado", {}).items():
            atual = saida["andado"].setdefault(chave, [0, 0])
            atual[0] += n
            atual[1] += em_combate
    saida["mobs"] = _agrupar(registros)
    return saida


def ler(mapa: str) -> dict:
    """O censo do mapa: a base que veio no pacote junto com o aprendido aqui."""
    lidos = []
    for pasta in (PASTA_BASE, PASTA):
        try:
            lidos.append(json.loads(_arquivo(mapa, pasta).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return juntar(*lidos) if lidos else {"mapa": mapa, "mobs": {}, "andado": {}}


def observar(conta: str, memoria) -> None:
    """Uma leitura dos mobs ao redor desta conta. Nunca levanta."""
    from .memory import Memory

    agora = time.monotonic()
    if (not CENSO_DE_MOBS or not isinstance(memoria, Memory)
            or agora - _ULTIMA.get(conta, 0.0) < PASSO_DO_CENSO):
        return
    _ULTIMA[conta] = agora
    try:
        mapa = memoria.location()
    except Exception:
        return
    if not isinstance(mapa, str) or not mapa:
        return
    lista = lista_de_entidades.ler(memoria)
    eu = next((e for e in lista if e.eu), None)
    mobs = [e for e in lista if e.mob and (e.x or e.y) and e.hp_pct == 100
            and (eu is None or math.dist((e.x, e.y), (eu.x, eu.y)) > LONGE_DE_MIM)]
    try:
        em_combate = bool(memoria.in_battle())
    except Exception:
        em_combate = False
    with _TRAVA:
        if eu is not None and (eu.x or eu.y):
            cel = _ANDADO.setdefault(mapa, {}).setdefault(
                f"{eu.x // CELULA * CELULA},{eu.y // CELULA * CELULA}", [0, 0])
            cel[0] += 1
            cel[1] += em_combate
        doma = _PENDENTE.setdefault(mapa, {})
        for e in mobs:
            m = doma.setdefault(e.id, {"nome": e.nome.strip(), "pts": []})
            m["pts"].append((e.x, e.y))
        if agora - _GRAVADO_EM[0] < GRAVAR_A_CADA:
            return
        pendente = dict(_PENDENTE)
        andado = dict(_ANDADO)
        _PENDENTE.clear()
        _ANDADO.clear()
        for mapa_ in andado:
            pendente.setdefault(mapa_, {})
        _GRAVADO_EM[0] = agora
    for mapa_, novos in pendente.items():
        try:
            _gravar(mapa_, novos, andado.get(mapa_, {}))
        except Exception:
            pass


def _resumo(m: dict) -> dict:
    """As posições de UM id viram centro, andança `r` e leituras `n`."""
    pts = m["pts"]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    r = max(math.dist((cx, cy), p) for p in pts)
    return {"nome": m["nome"], "cx": round(cx, 1), "cy": round(cy, 1),
            "r": round(r, 1), "n": len(pts)}


def _agrupar(registros: list[dict]) -> dict:
    """Funde os registros de mesmo nome a até `MESMO_NASCIMENTO` (o 1º é o centro).

    `r` do grupo é o maior alcance visto a partir do centro do grupo, e `n` soma
    as leituras. Grade de `MESMO_NASCIMENTO` u: só as 9 células vizinhas.
    """
    grade: dict[tuple, list[dict]] = {}
    for reg in registros:
        c = (reg["cx"], reg["cy"])
        gx, gy = int(c[0] // MESMO_NASCIMENTO), int(c[1] // MESMO_NASCIMENTO)
        dono = next((g for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                     for g in grade.get((reg["nome"], gx + dx, gy + dy), ())
                     if math.dist(c, (g["cx"], g["cy"])) <= MESMO_NASCIMENTO), None)
        if dono is None:
            grade.setdefault((reg["nome"], gx, gy), []).append(
                {"nome": reg["nome"], "cx": c[0], "cy": c[1],
                 "r": reg.get("r", 0.0), "n": reg.get("n", 0)})
            continue
        alcance = reg.get("r", 0.0) + math.dist(c, (dono["cx"], dono["cy"]))
        dono["r"] = round(max(dono["r"], alcance), 1)
        dono["n"] += reg.get("n", 0)
    return {f"{g['nome']}@{g['cx']},{g['cy']}": g
            for grupo in grade.values() for g in grupo}


def _gravar(mapa: str, novos: dict, andado: dict | None = None) -> None:
    caminho = _arquivo(mapa)
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {"mapa": mapa, "mobs": {}}
    antigos = [m for m in dados["mobs"].values() if "cx" in m]
    dados["mobs"] = _agrupar(antigos + [_resumo(m) for m in novos.values() if m["pts"]])
    chao = dados.setdefault("andado", {})
    for chave, (n, em_combate) in (andado or {}).items():
        atual = chao.setdefault(chave, [0, 0])
        atual[0] += n
        atual[1] += em_combate
    dados["gravado_em"] = time.strftime("%Y-%m-%d %H:%M:%S")
    PASTA.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    tmp.replace(caminho)
