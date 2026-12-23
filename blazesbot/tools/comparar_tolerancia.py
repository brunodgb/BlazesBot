"""JULGA A MÉTRICA DO RAASKIBOT contra o `find_template`, nos MESMOS quadros.

Para cada modelo da `data/templates` (raiz + subpastas de categoria) e cada
quadro real salvo (PNG de 1024x768 em `logs/`, por padrão), mede as duas notas
no MESMO instante:

    ccoeff     o que o bot usa hoje: `TM_CCOEFF_NORMED` em cinza (`find_template`)
    tolerância a do RaaskiBot: fração de pixels com |dB|,|dG|,|dR| <= 32
               (`core/vision/tolerancia.casar_por_tolerancia`)

A FONTE ANTIGA É A REFERÊNCIA. "Presente" = ccoeff >= LIMIAR_CCOEFF (o
`DEFAULT_THRESHOLD`). Para cada modelo:

    concorda    a tolerância diz o mesmo em todos os quadros
    DISCORDA    lista os quadros -- é ali que um dos dois erra, e quem decide
                qual é o olho humano no PNG, não esta ferramenta
    margem      menor nota "presente" menos maior nota "ausente", em cada
                métrica. Margem maior = vão mais limpo para escolher limiar

O VEREDITO da tolerância por modelo: REPROVADA se discorda em algum quadro ou
se a margem dela é menor que a do ccoeff; SEM DADOS se nenhum quadro tem o
modelo presente; VER À MÃO se o ccoeff não vê o modelo em quadro nenhum e a
tolerância vê em algum. A reprovação usa o limiar 0,9 do RaaskiBot: modelo
com margem da tolerância MAIOR que a do ccoeff pode sair reprovado só pelo
corte -- leia as duas colunas de margem, não só o veredito. Também mede o custo (ms por busca na tela inteira).

Só leitura: nada aqui muda o bot. Código de saída 1 se algum modelo foi
reprovado ou ilegível, ou se nenhum foi aprovado -- "aprovado em tudo o que
tem dado" é o único caso que autoriza conversar sobre usar a tolerância para
decidir.

    python -m blazesbot.tools.comparar_tolerancia [pasta_dos_quadros] [--modelo nome.png]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from blazesbot.core.raiz import raiz_do_bot
from blazesbot.core.vision.templates import (
    DEFAULT_THRESHOLD,
    SUBPASTAS_DE_CATEGORIA,
)
from blazesbot.core.vision.tolerancia import casar_por_tolerancia

LIMIAR_CCOEFF = DEFAULT_THRESHOLD
# O limiar mais usado no RaaskiBot (nome do alvo, Pickup All, Map).
LIMIAR_TOLERANCIA = 0.9
TAMANHO_DO_QUADRO = (1024, 768)


def _modelos(raiz: Path, so: str | None) -> list[Path]:
    pastas = [raiz] + [raiz / s for s in SUBPASTAS_DE_CATEGORIA]
    achados = sorted(p for d in pastas if d.is_dir() for p in d.iterdir()
                     if p.suffix.lower() in (".png", ".bmp"))
    return [p for p in achados if so is None or p.name == so]


def _quadros(pasta: Path) -> list[tuple[str, np.ndarray]]:
    saida = []
    for p in sorted(pasta.rglob("*.png")):
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is not None and (img.shape[1], img.shape[0]) == TAMANHO_DO_QUADRO:
            saida.append((str(p.relative_to(pasta)), img))
    return saida


def _ccoeff(cinza: np.ndarray, modelo_cinza: np.ndarray) -> float:
    r = cv2.matchTemplate(cinza, modelo_cinza, cv2.TM_CCOEFF_NORMED)
    return float(np.nan_to_num(r).max())


def _margem(notas: list[float], presente: list[bool]) -> float | None:
    sim = [n for n, p in zip(notas, presente) if p]
    nao = [n for n, p in zip(notas, presente) if not p]
    if not sim or not nao:
        return None
    return min(sim) - max(nao)


def julgar(modelo_path: Path, quadros: list[tuple[str, np.ndarray, np.ndarray]]) -> dict:
    cor = cv2.imread(str(modelo_path), cv2.IMREAD_UNCHANGED)
    if cor is None:
        return {"modelo": modelo_path.name, "veredito": "ILEGÍVEL"}
    if cor.ndim == 2:
        cor = cv2.cvtColor(cor, cv2.COLOR_GRAY2BGR)
    cinza = cv2.cvtColor(cor[..., :3], cv2.COLOR_BGR2GRAY)

    cc, tol, t_cc, t_tol = [], [], 0.0, 0.0
    for _nome, quadro, quadro_cinza in quadros:
        t0 = time.perf_counter()
        cc.append(_ccoeff(quadro_cinza, cinza))
        t1 = time.perf_counter()
        r = casar_por_tolerancia(quadro, cor)
        t2 = time.perf_counter()
        tol.append(r[2] if r else 0.0)
        t_cc += t1 - t0
        t_tol += t2 - t1

    presente = [n >= LIMIAR_CCOEFF for n in cc]
    discorda = [q[0] for q, p, n in zip(quadros, presente, tol)
                if p != (n >= LIMIAR_TOLERANCIA)]
    m_cc, m_tol = _margem(cc, presente), _margem(tol, presente)
    if not any(presente):
        # Discordar aqui é a tolerância VER algo que o ccoeff não vê: falso
        # positivo dela ou falha dele -- só o PNG responde.
        veredito = "VER À MÃO" if discorda else "SEM DADOS"
    elif discorda or (m_tol is not None and m_cc is not None and m_tol < m_cc):
        # Margem indefinida (presente em todos os quadros) não reprova: sem
        # quadro "ausente" não há vão para comparar, só a concordância.
        veredito = "REPROVADA"
    else:
        veredito = "aprovada"
    n = max(len(quadros), 1)
    return {
        "modelo": modelo_path.name, "veredito": veredito,
        "presentes": sum(presente), "discorda": discorda,
        "margem_cc": m_cc, "margem_tol": m_tol,
        "ms_cc": 1000 * t_cc / n, "ms_tol": 1000 * t_tol / n,
    }


_QUADROS_DO_PROCESSO: list[tuple[str, np.ndarray, np.ndarray]] = []


def _carregar_no_processo(pasta: str) -> None:
    _QUADROS_DO_PROCESSO.extend(
        (n, q, cv2.cvtColor(q, cv2.COLOR_BGR2GRAY)) for n, q in _quadros(Path(pasta)))


def _julgar_no_processo(modelo_path: Path) -> dict:
    # A busca exata da tolerância na tela inteira custa ~1 s por quadro em modelo
    # de fundo escuro (a âncora casa em centenas de milhares de posições): em
    # série a rodada passa de uma hora. Um processo por modelo.
    return julgar(modelo_path, _QUADROS_DO_PROCESSO)


def _fmt(v: float | None) -> str:
    return "  —  " if v is None else f"{v:+.3f}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pasta", nargs="?", default=str(raiz_do_bot() / "logs"))
    ap.add_argument("--modelo", default=None, help="só este arquivo de modelo")
    a = ap.parse_args(argv)

    n_quadros = len(_quadros(Path(a.pasta)))
    if not n_quadros:
        print(f"nenhum quadro {TAMANHO_DO_QUADRO} em {a.pasta}")
        return 1
    modelos = _modelos(raiz_do_bot() / "data" / "templates", a.modelo)
    print(f"{n_quadros} quadros x {len(modelos)} modelos | "
          f"limiar ccoeff {LIMIAR_CCOEFF} | limiar tolerância {LIMIAR_TOLERANCIA}\n")
    print(f"{'modelo':42s} {'veredito':10s} pres  margem_cc margem_tol  ms_cc  ms_tol",
          flush=True)

    reprovados = aprovados = 0
    processos = max(1, (os.cpu_count() or 2) - 4)
    with ProcessPoolExecutor(processos, initializer=_carregar_no_processo,
                             initargs=(a.pasta,)) as pool:
        resultados = list(pool.map(_julgar_no_processo, modelos))
    for r in resultados:
        if r["veredito"] == "ILEGÍVEL":
            print(f"{r['modelo']:42s} ILEGÍVEL")
            reprovados += 1
            continue
        reprovados += r["veredito"] in ("REPROVADA", "VER À MÃO")
        aprovados += r["veredito"] == "aprovada"
        print(f"{r['modelo']:42s} {r['veredito']:10s} {r['presentes']:4d}  "
              f"{_fmt(r['margem_cc'])}    {_fmt(r['margem_tol'])}   "
              f"{r['ms_cc']:5.1f}  {r['ms_tol']:6.1f}")
        for q in r["discorda"]:
            print(f"    discorda em {q}")
    # SEM DADOS não aprova nada: sem nenhum "aprovada" (ou sem modelo algum,
    # `--modelo` com nome errado) a rodada não autoriza conversa nenhuma.
    return 1 if reprovados or not aprovados else 0


if __name__ == "__main__":
    sys.exit(main())
