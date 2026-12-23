"""Monta a BASE do censo de mobs que vai a todos no pacote (`conhecimento/mobs`).

Uso:
  python -m blazesbot.tools.juntar_conhecimento --online --commit   (o de todo dia)
  python -m blazesbot.tools.juntar_conhecimento <zip-de-logs> --de <nome> [...]
  python -m blazesbot.tools.juntar_conhecimento            (só refaz a base)

`--online` (28/11/2026) baixa da caixa (`cloudflare/conhecimento`) o pacote de
cada PC (`core/envio_de_conhecimento`), confere a forma de cada coisa (vem de
fora: o que não tem a forma do censo cai) e grava em
`data/contribuicoes/pc-<id>/` -- censo (substitui o anterior), `mundo.jsonl`
(acrescenta) e grade só se for DIFERENTE da daqui (guardada à parte, nunca
troca a `data/grades`). Fonte envenenada sai apagando a pasta dela e refazendo.
`--commit` grava só `conhecimento/mobs`, pelo portão.

O amigo manda o `BlazesBot-logs.zip` de sempre; desde 26/11/2026 ele leva o
`data/mobs` de quem mandou (`core/zip_dos_logs.JUNTO_DOS_LOGS`). Cada
contribuição fica em `data/contribuicoes/<nome>/` -- a mais nova de cada pessoa
substitui a anterior, porque o `data/mobs` de cada um já é acumulado. A base é
REFEITA do zero a cada vez (o `data/mobs` daqui + todas as contribuições), então
rodar duas vezes não conta nada em dobro. Depois: commit de `conhecimento/` e o
pacote de sempre (`tools/empacotar`).
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
import zlib
from pathlib import Path

from ..core import censo_de_mobs, envio_de_conhecimento

CONTRIBUICOES = Path("data") / "contribuicoes"
TETO_DO_PEDIDO_A_CAIXA = 120
# Coordenada de mapa maior que isto é lixo (os mapas medidos vão a ~±3.000 u).
LIMITE_DE_COORDENADA = 1_000_000
# Tetos do que vem de fora, já descomprimido (o censo do dev tem 2 MB, a maior
# grade 5,5 MB, o pacote leva no máximo 4 MB do mundo).
MAXIMO_DO_PACOTE = 200 * 1024 * 1024
MAXIMO_DA_GRADE = 16 * 1024 * 1024
MAXIMO_DE_GRADES = 20
MAXIMO_DE_LINHAS = 200_000     # 4 MB do mundo dão ~22 mil


def receber(zipe: Path, nome: str) -> int:
    """Guarda o `data/mobs` do zip como a contribuição de `nome`. Quantos mapas."""
    destino = CONTRIBUICOES / nome
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    n = 0
    with zipfile.ZipFile(zipe) as z:
        for item in z.namelist():
            partes = Path(item).parts
            if (len(partes) == 3 and partes[:2] == ("data", "mobs")
                    and re.fullmatch(r"[A-Za-z0-9_-]{1,80}\.json", partes[2])):
                (destino / partes[2]).write_bytes(z.read(item))
                n += 1
    return n


def refazer_a_base() -> dict[str, int]:
    """`conhecimento/mobs` = o `data/mobs` daqui + cada contribuição. Mobs por mapa."""
    fontes = [censo_de_mobs.PASTA] + sorted(p for p in CONTRIBUICOES.glob("*") if p.is_dir())
    por_arquivo: dict[str, list[dict]] = {}
    for pasta in fontes:
        for arquivo in pasta.glob("*.json"):
            try:
                por_arquivo.setdefault(arquivo.name, []).append(
                    json.loads(arquivo.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
    if not por_arquivo:      # rodado de outra pasta: não apaga a base versionada
        raise SystemExit(f"nenhum censo em {censo_de_mobs.PASTA.resolve()} nem em "
                         f"{CONTRIBUICOES.resolve()}; rode da raiz do bot")
    base = censo_de_mobs.PASTA_BASE
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    contagem = {}
    for nome, dados in sorted(por_arquivo.items()):
        junto = censo_de_mobs.juntar(*dados)
        (base / nome).write_text(json.dumps(junto, ensure_ascii=False), encoding="utf-8")
        contagem[junto["mapa"] or nome] = len(junto["mobs"])
    return contagem


def _pedir(caminho: str, metodo: str = "GET") -> bytes:
    token = os.environ.get("BLAZES_CONHECIMENTO_TOKEN", "")
    if not (envio_de_conhecimento.URL and token):
        raise SystemExit("falta a URL da caixa (core/envio_de_conhecimento.URL) "
                         "ou a variável BLAZES_CONHECIMENTO_TOKEN")
    pedido = urllib.request.Request(f"{envio_de_conhecimento.URL}{caminho}", method=metodo,
                                    headers={"Authorization": f"Bearer {token}",
                                             "User-Agent": "BlazesBot"})
    with urllib.request.urlopen(pedido, timeout=TETO_DO_PEDIDO_A_CAIXA) as resposta:
        return resposta.read()


def _abrir(dados: bytes, maximo: int, wbits: int) -> bytes:
    """Descomprime com teto (31 = gzip): pacote de fora pode ser uma bomba."""
    d = zlib.decompressobj(wbits)
    saida = d.decompress(dados, maximo)
    if d.unconsumed_tail:
        raise ValueError(f"descomprimido passa de {maximo // (1 << 20)} MB")
    return saida


def _numero(v: object) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool) and abs(v) < LIMITE_DE_COORDENADA


def _valor_simples(v: object, fundo: int = 0) -> bool:
    """Campo do `mundo.jsonl`: número, booleano, texto curto ou lista curta disso."""
    if v is None or isinstance(v, bool):
        return True
    if isinstance(v, int | float):     # o `quando` é carimbo Unix: não é coordenada
        return math.isfinite(v) and abs(v) < 1e13
    if isinstance(v, str):
        return len(v) <= 120
    return isinstance(v, list) and fundo == 0 and len(v) <= 8 and all(
        _valor_simples(x, 1) for x in v)


def _censo_limpo(d: object) -> dict | None:
    """Só o que tem a forma do censo (`core/censo_de_mobs`); o resto cai."""
    if not isinstance(d, dict) or not isinstance(d.get("mobs"), dict):
        return None
    mobs = {f"{m['nome']}@{m['cx']},{m['cy']}": {k: m[k] for k in ("nome", "cx", "cy", "r", "n")}
            for m in d["mobs"].values()
            if isinstance(m, dict) and isinstance(m.get("nome"), str) and len(m["nome"]) < 80
            and all(_numero(m.get(k)) for k in ("cx", "cy", "r", "n"))}
    andado = {}
    for chave, valor in (d.get("andado") if isinstance(d.get("andado"), dict) else {}).items():
        partes = str(chave).split(",")
        if (len(partes) == 2 and all(p.lstrip("-").isdigit() for p in partes)
                and isinstance(valor, list) and len(valor) == 2 and all(_numero(v) for v in valor)):
            andado[chave] = valor
    mapa = d.get("mapa") if isinstance(d.get("mapa"), str) else ""
    return {"mapa": mapa[:80], "mobs": mobs, "andado": andado}


def _guardar_pacote(pacote: object) -> str:
    """Grava a contribuição do pacote em `CONTRIBUICOES/pc-<id>/`. O nome usado."""
    if not isinstance(pacote, dict):
        raise ValueError("pacote não é um objeto")
    pc = str(pacote.get("pc", ""))
    if not re.fullmatch(r"[0-9a-f]{32}", pc):
        raise ValueError("pacote sem pc válido")
    destino = CONTRIBUICOES / f"pc-{pc}"
    destino.mkdir(parents=True, exist_ok=True)
    mobs = pacote.get("mobs") if isinstance(pacote.get("mobs"), dict) else {}
    if mobs:                       # o censo novo substitui o anterior deste PC
        for velho in destino.glob("*.json"):
            velho.unlink()
    for nome, dados in mobs.items():
        limpo = _censo_limpo(dados)
        if limpo and re.fullmatch(r"[A-Za-z0-9_-]{1,80}\.json", str(nome)):
            (destino / nome).write_text(json.dumps(limpo, ensure_ascii=False), encoding="utf-8")
    campos = envio_de_conhecimento.CAMPOS
    mundo = pacote.get("mundo") if isinstance(pacote.get("mundo"), list) else []
    linhas = [json.dumps({k: d[k] for k in campos[d["tipo"]] if k in d}, ensure_ascii=False)
              for d in mundo[:MAXIMO_DE_LINHAS]
              if isinstance(d, dict) and isinstance(d.get("tipo"), str) and d["tipo"] in campos
              and all(_valor_simples(v) for v in d.values())]
    if linhas:
        with (destino / "mundo.jsonl").open("a", encoding="utf-8") as f:
            f.write("\n".join(linhas) + "\n")
    grades = pacote.get("grades") if isinstance(pacote.get("grades"), dict) else {}
    for cena, g in list(grades.items())[:MAXIMO_DE_GRADES]:
        if not (re.fullmatch(r"[A-Za-z0-9_-]{1,40}", str(cena)) and isinstance(g, dict)):
            continue
        npy = _abrir(base64.b64decode(str(g.get("npy", ""))), MAXIMO_DA_GRADE, zlib.MAX_WBITS)
        local = envio_de_conhecimento.PASTA_DAS_GRADES / f"{cena}.npy"
        igual = local.exists() and hashlib.sha256(local.read_bytes()).digest() == hashlib.sha256(npy).digest()
        if igual:
            continue
        # Grade diferente da daqui = outro cliente do jogo: guarda e avisa, nunca troca.
        (destino / "grades").mkdir(exist_ok=True)
        (destino / "grades" / f"{cena}.npy").write_bytes(npy)
        meta = g.get("meta") if isinstance(g.get("meta"), dict) else {}
        meta = {k: meta[k] for k in ("dlinha", "dcoluna") if _numero(meta.get(k))} | {
            "cena": cena, "mapas": [m[:80] for m in meta.get("mapas", []) if isinstance(m, str)][:20]}
        (destino / "grades" / f"{cena}.json").write_text(json.dumps(meta), encoding="utf-8")
        print(f"  ATENÇÃO: grade '{cena}' de {destino.name} difere da daqui; guardada à parte")
    return destino.name


def baixar_da_caixa() -> int:
    """Traz cada pacote da caixa para `CONTRIBUICOES` e apaga o que entrou."""
    n = 0
    for item in json.loads(_pedir("/lista")):
        chave = str(item.get("chave", "")) if isinstance(item, dict) else ""
        if not re.fullmatch(r"env:[0-9a-f]{32}:\d{13}", chave):
            continue
        try:
            pacote = json.loads(_abrir(_pedir(f"/envio?chave={chave}"), MAXIMO_DO_PACOTE, 31))
            nome = _guardar_pacote(pacote)
        except urllib.error.URLError:
            raise                  # sem rede: fica na caixa para a próxima
        except Exception as erro:  # pacote ruim não pode prender os de trás
            print(f"{chave}: descartado ({type(erro).__name__}: {erro})")
        else:
            print(f"{chave}: {nome}")
            n += 1
        _pedir(f"/envio?chave={chave}", "DELETE")
    return n


def commitar() -> None:
    """Commit SÓ de `conhecimento/mobs` (pathspec), pelo portão de sempre."""
    caminho = str(censo_de_mobs.PASTA_BASE)
    subprocess.run(["git", "add", "--", caminho], check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet", "--", caminho]).returncode == 0:
        print("base sem mudança: nada a commitar")
        return
    # O que vem de fora entra na base de todos: o resumo fica no relato.
    subprocess.run(["git", "diff", "--cached", "--stat", "--", caminho], check=False)
    subprocess.run(["git", "commit", "-m",
                    "chore(conhecimento): base do censo refeita com o que chegou da caixa",
                    "--", caminho], check=True)


def main(args: list[str]) -> None:
    online = "--online" in args
    commit = "--commit" in args
    args = [a for a in args if a not in ("--online", "--commit")]
    if online:
        print(f"caixa: {baixar_da_caixa()} pacote(s)")
    while args:
        zipe, args = Path(args[0]), args[1:]
        if len(args) < 2 or args[0] != "--de":
            raise SystemExit("uso: <zip> --de <nome>")
        nome, args = args[1], args[2:]
        print(f"{nome}: {receber(zipe, nome)} mapa(s) de {zipe}")
    contagem = refazer_a_base()
    print(f"base refeita: {len(contagem)} mapas, {sum(contagem.values())} pontos de mob")
    if commit:
        commitar()


if __name__ == "__main__":
    main(sys.argv[1:])
