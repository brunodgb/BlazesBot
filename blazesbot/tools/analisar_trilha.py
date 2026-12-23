"""ANALISAR A TRILHA -- onde, coordenada a coordenada, a rota da cave perde tempo.

    python -m blazesbot.tools.analisar_trilha [--conta conta01] [--desde 2026-10-31] [--ultimos 20]
    python -m blazesbot.tools.analisar_trilha --ao-vivo [--conta conta01]

Lê `logs/trilha/*.jsonl` (gravado por `core/trilha.py`). SÓ APONTA: nada aqui
muda rota, tolerância ou tempo -- o mesmo contrato do `relatorio_da_rota`, que
olha o par de waypoints pelo log de dev; este olha a COORDENADA.

PARADA = duas coordenadas seguidas com `LIMIAR_DA_PARADA` ou mais entre elas E
andando menos de `VELOCIDADE_DE_PARADA` nesse intervalo, depois do personagem já
ter andado e antes do fim do trajeto. A trilha só grava quando a coordenada MUDA,
então o intervalo entre duas linhas é o tempo parado. O intervalo longo com o
personagem ANDANDO não é parada: é buraco na amostra (31/10/2026: 545 assim na
1ª noite, o amostrador preso no disco) -- sai contado à parte.
Para cada parada sai: o waypoint para onde ia (do último clique), onde parou,
quanto durou, e a CAUSA provável --

  * `skill`     a skill de velocidade saiu até `JANELA_DA_CAUSA` antes;
  * `sem clique` o último clique foi há mais de `JANELA_DA_CAUSA` (o trecho clicado
                 acabou antes do bot clicar de novo);
  * `clique`    houve clique logo antes e mesmo assim parou (clique engolido,
                 destino recusado, obstáculo);

e quanto o bot levou para clicar de novo depois de o personagem parar.
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import math
import statistics
import time
from pathlib import Path

from ..bot.navegacao import JANELA_ADIANTE
from ..core.trilha import PASTA

# Parâmetros da ANÁLISE, não do bot (janela de leitura, não espera do jogo).
LIMIAR_DA_PARADA = 0.3
# Menos da metade do trecho montado mais lento medido na BC (~8 u/s).
VELOCIDADE_DE_PARADA = 3.0
JANELA_DA_CAUSA = 1.0
LINHAS = 15
# Entre perguntas ao arquivo no `--ao-vivo` ("tem linha nova?"); não é espera do jogo.
PASSO_DO_AO_VIVO = 0.2


def _ler(arquivos, conta: str | None) -> dict[str, dict]:
    trajetos: dict[str, dict] = {}
    for arq in arquivos:
        with open(arq, encoding="utf-8") as f:
            for linha in f:
                _somar(trajetos, linha, conta)
    return trajetos


def _somar(trajetos: dict, linha: str, conta: str | None) -> dict | None:
    try:
        r = json.loads(linha)
    except ValueError:
        return None
    if r.get("k") == "ini":
        if conta and r.get("conta") != conta:
            return None
        trajetos[r["id"]] = {**r, "p": [], "ev": [], "buracos": [], "fim": None}
        return trajetos[r["id"]]
    tr = trajetos.get(r.get("id"))
    if tr is None:
        return None
    if r["k"] == "p":
        tr["p"].append((r["t"], r["x"], r["y"]))
    elif r["k"] == "ev":
        tr["ev"].append(r)
    elif r["k"] == "buraco":
        tr["buracos"].append(r["dur"])
    elif r["k"] == "fim":
        tr["fim"] = r["t"]
    return tr


def buracos_na_amostra(tr: dict) -> int:
    """Intervalos longos com o personagem ANDANDO: a trilha não viu o que houve."""
    return sum(1 for (t0, x0, y0), (t1, x1, y1) in itertools.pairwise(tr["p"][1:])
               if t1 - t0 >= LIMIAR_DA_PARADA
               and math.dist((x0, y0), (x1, y1)) / (t1 - t0) >= VELOCIDADE_DE_PARADA)


def paradas(tr: dict) -> list[dict]:
    pts, cliques = tr["p"], [e for e in tr["ev"] if e["e"] == "clique"]
    skills = [e["t"] for e in tr["ev"] if e["e"] == "skill"]
    rota = tr["rota"]
    saida = []
    for (t0, x0, y0), (t1, x1, y1) in itertools.pairwise(pts[1:]):
        if (t1 - t0 < LIMIAR_DA_PARADA
                or math.dist((x0, y0), (x1, y1)) / (t1 - t0) >= VELOCIDADE_DE_PARADA):
            continue
        antes = [c for c in cliques if c["t"] <= t0]
        depois = [c for c in cliques if t0 < c["t"] <= t1]
        ultimo = antes[-1] if antes else None
        if any(t0 - JANELA_DA_CAUSA <= s <= t0 + 0.1 for s in skills):
            causa = "skill"
        elif ultimo is None or t0 - ultimo["t"] > JANELA_DA_CAUSA:
            causa = "sem clique"
        else:
            causa = "clique"
        i = ultimo["i"] if ultimo else tr.get("de", 0)
        wp = rota[min(i, len(rota) - 1)]
        saida.append({
            "t": t0, "dur": round(t1 - t0, 2), "pos": (x0, y0), "wp": i + 1,
            "alvo": wp, "dist": round(math.dist((x0, y0), wp), 1), "causa": causa,
            "reacao": round(depois[0]["t"] - t0, 2) if depois else None,
        })
    return saida


def chegadas(tr: dict) -> dict[int, float]:
    """Waypoint (1-based) -> instante em que a navegação o daria por alcançado.

    A MESMA regra de `Navigator._avancar_indice`: o anel de CADA waypoint (`tols`,
    8 nas áreas apertadas) e o salto de até `JANELA_ADIANTE` waypoints
    atravessados. Waypoint saltado recebe o instante do salto.
    """
    rota, pts = tr["rota"], tr["p"]
    tols = tr.get("tols") or [tr.get("tol") or 5] * len(rota)
    i, saida = tr.get("de", 0), {}
    for t, x, y in pts:
        while i < len(rota):
            alvo = next((j for j in range(i, min(i + 1 + JANELA_ADIANTE, len(rota)))
                         if math.dist((x, y), rota[j]) <= tols[j]), None)
            if alvo is None:
                break
            for j in range(i, alvo + 1):
                saida[j + 1] = t
            i = alvo + 1
    return saida


def _descrever(p: dict) -> str:
    reacao = f"re-clique {p['reacao']:.2f}s depois" if p["reacao"] is not None else "sem re-clique"
    return (f"  wp {p['wp']:3d} {tuple(p['alvo'])}  parado {p['dur']:.2f}s em {p['pos']} "
            f"(a {p['dist']} u)  causa: {p['causa']}, {reacao}")


def relatorio(trajetos: dict) -> None:
    if not trajetos:
        print(f"Nenhum trajeto em {PASTA}.")
        return
    por_wp = collections.defaultdict(list)
    tempos = collections.defaultdict(list)
    for tr in trajetos.values():
        for p in paradas(tr):
            por_wp[(tr["mapa"], tr["fase"], p["wp"])].append(p)
        ch = chegadas(tr)
        for wp, t in ch.items():
            if wp - 1 in ch:
                tempos[(tr["mapa"], tr["fase"], wp)].append(t - ch[wp - 1])
    total = sum(len(v) for v in por_wp.values())
    perdido = sum(p["dur"] for v in por_wp.values() for p in v)
    print(f"{len(trajetos)} trajeto(s), {total} parada(s) >= {LIMIAR_DA_PARADA}s, "
          f"{perdido:.1f}s parados no total")
    furos = sum(buracos_na_amostra(tr) for tr in trajetos.values())
    sem_rodar = [d for tr in trajetos.values() for d in tr["buracos"]]
    print(f"Saúde da amostra: {furos} buraco(s) com o personagem andando; "
          f"amostrador sem rodar {len(sem_rodar)}x"
          + (f" (máx {max(sem_rodar):.2f}s)" if sem_rodar else "") + "\n")
    print("PARADAS POR WAYPOINT (mais tempo perdido primeiro)")
    for (mapa, fase, wp), ps in sorted(por_wp.items(),
                                       key=lambda kv: -sum(p["dur"] for p in kv[1]))[:LINHAS]:
        causas = collections.Counter(p["causa"] for p in ps)
        print(f"  {mapa}/{fase} wp {wp:3d} {tuple(ps[0]['alvo'])}: {len(ps)}x, "
              f"{sum(p['dur'] for p in ps):.1f}s  {dict(causas)}")
    print("\nTRECHOS MAIS LENTOS (mediana do waypoint anterior até este)")
    for (mapa, fase, wp), ts in sorted(tempos.items(),
                                       key=lambda kv: -statistics.median(kv[1]))[:LINHAS]:
        print(f"  {mapa}/{fase} wp {wp:3d}: mediana {statistics.median(ts):.2f}s "
              f"máx {max(ts):.2f}s ({len(ts)} passagens)")
    ultimo = list(trajetos.values())[-1]
    print(f"\nÚLTIMO TRAJETO ({ultimo['conta']}, {ultimo['ts']}, {ultimo['fase']}):")
    for p in paradas(ultimo):
        print(_descrever(p))


def _arquivo_de_hoje() -> Path:
    return PASTA / f"{time.strftime('%Y-%m-%d')}.jsonl"


def ao_vivo(conta: str | None) -> None:
    """Segue o arquivo do dia (troca na meia-noite) e imprime chegadas, paradas e resumo."""
    arquivo = _arquivo_de_hoje()
    print(f"Seguindo {PASTA} (Ctrl+C para sair)")
    while not arquivo.exists():
        time.sleep(PASSO_DO_AO_VIVO)
        arquivo = _arquivo_de_hoje()
    trajetos: dict[str, dict] = {}
    vistos: dict[str, tuple[int, int]] = {}
    f = open(arquivo, encoding="utf-8")
    f.seek(0, 2)
    pedaco = ""
    while True:
        pedaco += f.readline()
        if not pedaco.endswith("\n"):
            novo = _arquivo_de_hoje()
            if not pedaco and novo != arquivo and novo.exists():
                f.close()
                arquivo, f = novo, open(novo, encoding="utf-8")
                print(f"(virou o dia: seguindo {arquivo})")
            time.sleep(PASSO_DO_AO_VIVO)
            continue
        linha, pedaco = pedaco, ""
        tr = _somar(trajetos, linha, conta)
        if tr is None:
            continue
        if not tr["p"] and not tr["ev"] and tr["fim"] is None:
            print(f"\n== {tr['conta']} {tr['fase']} ({len(tr['rota'])} waypoints, "
                  f"tol {tr['tol']}, do {tr['de'] + 1})")
        ch, ps = chegadas(tr), paradas(tr)
        n_ch, n_ps = vistos.get(tr["id"], (0, 0))
        for wp in sorted(ch)[n_ch:]:
            print(f"  {ch[wp]:6.2f}s  wp {wp}")
        for p in ps[n_ps:]:
            print(f"  {p['t']:6.2f}s  PARADA" + _descrever(p)[1:])
        vistos[tr["id"]] = (len(ch), len(ps))
        if tr["fim"] is not None:
            print(f"== fim em {tr['fim']:.1f}s, {len(ps)} parada(s), "
                  f"{sum(p['dur'] for p in ps):.1f}s parados")
            trajetos.pop(tr["id"], None)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--conta")
    ap.add_argument("--desde", help="AAAA-MM-DD")
    ap.add_argument("--ultimos", type=int, help="só os N trajetos mais recentes")
    ap.add_argument("--ao-vivo", action="store_true")
    a = ap.parse_args()
    if a.ao_vivo:
        ao_vivo(a.conta)
        return
    arquivos = sorted(p for p in PASTA.glob("*.jsonl") if not a.desde or p.stem >= a.desde)
    trajetos = _ler(arquivos, a.conta)
    if a.ultimos:
        trajetos = dict(list(trajetos.items())[-a.ultimos:])
    relatorio(trajetos)


if __name__ == "__main__":
    main()
