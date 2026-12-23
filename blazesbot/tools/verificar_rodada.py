"""VERIFICAR A RODADA -- o log de dev resumido por conta, para fechar uma verificação.

    python -m blazesbot.tools.verificar_rodada [--horas 12 | --desde "AAAA-MM-DD HH:MM"] [--conta X]

SÓ RESUME, não julga: o veredito de "a rodada foi boa" é do usuário, no jogo.
Existe para a verificação (IA ou gente) não ler o log inteiro -- o dia de
06/11/2026 tinha 4.942 registros em 1,8 MB; o resumo cabe em ~3 linhas por conta.

Por conta, na janela pedida: as fases na ordem em que apareceram, a contagem de
cada MARCADOR, as quedas (imagens de `logs/quedas/`, uma por queda) e as
mensagens de ERROR/WARNING mais repetidas, com os números trocados por `#`.

MARCADORES é o único lugar do critério. Descobriu um texto de log que prova (ou
derruba) uma etapa? Uma linha aqui e uma no "Roteiro de verificação por área" de
`docs/TESTING.md`, no mesmo passo. Cada texto abaixo foi conferido no log real
ou no `log.info(...)` que o grava (06/11/2026).
"""
from __future__ import annotations

import argparse
import collections
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

from blazesbot.tools.relatorio_da_rota import registros_do_log

PASTA_DO_LOG = Path("logs/dev")
PASTA_DAS_QUEDAS = Path("logs/quedas")

# nome no resumo -> trecho fixo da mensagem (substring, sem regex)
MARCADORES = {
    "alvo morto": "Alvo caiu em ",
    "boss morto (BC)": "Boss morto há ",
    "run HH concluída": "HH: run concluída",
    "venda concluída": "Venda concluída: ",
    "waypoint": " alcançado em ",
    "caminho concluído": "Caminho concluído: ",
    "fora da HH (cheia?)": "Ainda do lado de fora da HH",
    "TAB sem resposta": "TAB(s) sem resposta",
    "pet caído": "Pet caído;",
    "socorro (poção)": "APP: SOCORRO",
    "pino de janela apagado": "hwnd reciclado",
}
TOP_DE_ALERTAS = 3
NUMERO = re.compile(r"\d+(?:\.\d+)?")
QUEDA = re.compile(r"^(\d{8}-\d{6})-(.+?)\.jpg$")


def quedas(pasta: Path, desde: datetime) -> collections.Counter:
    """Uma imagem por queda (`AAAAMMDD-HHMMSS-conta.jpg`; a `-mini` é a cópia)."""
    contagem = collections.Counter()
    for img in pasta.glob("*.jpg"):
        m = QUEDA.match(img.name)
        if not m or m.group(2).endswith("-mini"):
            continue
        if datetime.strptime(m.group(1), "%Y%m%d-%H%M%S") >= desde:
            contagem[m.group(2)] += 1
    return contagem


def resumir(registros, so_conta: str | None = None) -> dict:
    contas: dict = {}
    for r in registros:
        conta = r.get("conta") or "(sistema)"
        if so_conta and conta != so_conta:
            continue
        c = contas.setdefault(conta, {"fases": {}, "marcas": collections.Counter(),
                                      "alertas": collections.Counter(), "n": 0,
                                      "de": r["ts"], "ate": r["ts"]})
        c["n"] += 1
        c["ate"] = r["ts"]
        if r.get("fase"):
            c["fases"].setdefault(r["fase"], 0)
            c["fases"][r["fase"]] += 1
        msg = str(r.get("msg", ""))
        for nome, trecho in MARCADORES.items():
            if trecho in msg:
                c["marcas"][nome] += 1
        if r.get("nivel") in ("ERROR", "WARNING", "CRITICAL"):
            c["alertas"][(r["nivel"], NUMERO.sub("#", msg)[:110])] += 1
    return contas


def formatar(contas: dict, caidas: collections.Counter) -> list[str]:
    linhas = []
    for conta in sorted(contas, key=lambda k: -contas[k]["n"]):
        c = contas[conta]
        erros = sum(n for (nv, _), n in c["alertas"].items() if nv != "WARNING")
        avisos = sum(n for (nv, _), n in c["alertas"].items() if nv == "WARNING")
        q = caidas.get(conta, 0)
        linhas.append(f"-- {conta}  {c['de']:%H:%M}-{c['ate']:%H:%M}  {c['n']} registros  "
                      f"ERROR {erros}  WARNING {avisos}  quedas {q}")
        if c["fases"]:
            linhas.append("   fases: " + " > ".join(f"{f}({n})" for f, n in c["fases"].items()))
        if c["marcas"]:
            linhas.append("   " + " | ".join(f"{k} {n}" for k, n in c["marcas"].most_common()))
        for (nv, msg), n in c["alertas"].most_common(TOP_DE_ALERTAS):
            linhas.append(f"   {nv} {n}x {msg}")
    sem_log = sorted(set(caidas) - set(contas))
    if sem_log:
        linhas.append("quedas de contas sem registro na janela: "
                      + ", ".join(f"{k} {caidas[k]}" for k in sem_log))
    return linhas


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--horas", type=float, default=12, help="janela até agora (padrão 12)")
    p.add_argument("--desde", help='"AAAA-MM-DD HH:MM"; vence --horas')
    p.add_argument("--conta")
    p.add_argument("--pasta", type=Path, default=PASTA_DO_LOG)
    a = p.parse_args(argv)
    desde = (datetime.strptime(a.desde, "%Y-%m-%d %H:%M") if a.desde
             else datetime.now() - timedelta(hours=a.horas))
    contas = resumir(registros_do_log(a.pasta, desde), a.conta)
    caidas = quedas(PASTA_DAS_QUEDAS, desde)
    if a.conta:
        caidas = collections.Counter({a.conta: caidas.get(a.conta, 0)})
    print(f"desde {desde:%Y-%m-%d %H:%M} | {sum(c['n'] for c in contas.values())} registros "
          f"| {len(contas)} contas | quedas {sum(caidas.values())}")
    print("\n".join(formatar(contas, caidas)) or "nenhum registro na janela")
    return 0


if __name__ == "__main__":
    sys.exit(main())
