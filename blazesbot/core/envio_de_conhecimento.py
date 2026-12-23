"""O ENVIO DO CONHECIMENTO: o que o bot aprendeu neste PC vai para a caixa online.

Pedido do usuário (28/11/2026): *"fazer o envio e a união disso tudo de forma
online, para automatizar o processo, pois quero sempre unir aqui e commitar para
ter a base mais completa possível"*, com o envio LIGADO por padrão, e *"o
data\\grades seja enviado e também o mundo.jsonl, para juntar tudo em uma base
de conhecimento só"*. Substitui o "exportar e enviar" à mão de 26/11/2026.

Um PACOTE por envio (uma escrita na caixa), gzip de JSON:
  * `mobs`: o `data/mobs` daqui inteiro (cada um já é acumulado; o novo
    substitui o anterior na junção).
  * `mundo`: só as linhas NOVAS do `data/mundo.jsonl` desde o último envio aceito,
    e de cada linha só os campos de `CAMPOS` -- lista BRANCA. O `conta` (login)
    nunca sai; `tests/test_envio_de_conhecimento.py` trava isso.
  * `grades`: a grade de `data/grades` só quando o hash dela mudou (é tirada do
    `data.evp`: muda só com o cliente do jogo). zlib + base64, ~77 KB cada.
Junto, só um id aleatório do PC (`uuid4`, em `ESTADO`) e a versão do bot.

Só o `.exe` envia (`sys.frozen`): no PC do desenvolvedor, que roda o fonte, é
lá que tudo se JUNTA (`tools/juntar_conhecimento --online`). Uma vez a cada
`A_CADA`, em segundo plano, e nunca levanta: sem rede, fica para a próxima.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import logging
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
import zlib
from pathlib import Path

# Interruptor: False = não envia nada.
ENVIAR_CONHECIMENTO = True
# A caixa (Cloudflare Worker, `cloudflare/conhecimento/`, no ar desde 28/11/2026).
# Vazia = não envia.
URL = "https://blazes-conhecimento.blazesbot.workers.dev"
ESTADO = Path("data") / "envio_de_conhecimento.json"
PASTA_DOS_MOBS = Path("data") / "mobs"
PASTA_DAS_GRADES = Path("data") / "grades"
MUNDO = Path("data") / "mundo.jsonl"
# Um envio por dia (a caixa recusa outro do mesmo PC antes de 12 h).
A_CADA = 20 * 3600
# De quanto em quanto tempo a thread confere se já é hora (não medido: só não
# pode passar de `A_CADA`, e uma hora não custa nada).
PASSO_DA_CONFERENCIA = 3600
# TETO da conversa com a caixa: o pacote tem 1-3 MB, numa conexão lenta.
TETO_DO_ENVIO = 120
# No máximo isto do `mundo.jsonl` por envio (o do dev tem 12 MB); o resto vai
# nos próximos. Fica bem abaixo dos 25 MiB por valor da caixa (KV).
MUNDO_POR_ENVIO = 4 * 1024 * 1024
# Os ÚNICOS campos que saem de cada tipo de linha do `mundo.jsonl`.
CAMPOS = {
    "volta": ("tipo", "inicio", "alvo", "distancia", "chegou", "segundos",
              "varredura", "trechos", "quando"),
    "ligacao": ("tipo", "de", "para", "saida", "entrada", "salto", "andando", "quando"),
    "calibracao": ("tipo", "escala", "janela", "mundo", "pixel", "quando"),
    "passagem": ("tipo", "alvo", "placa", "quando"),
}

log = logging.getLogger(__name__)


def _ler_estado() -> dict:
    try:
        estado = json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        estado = {}
    estado.setdefault("pc", uuid.uuid4().hex)
    estado.setdefault("grades", {})
    return estado


def _gravar_estado(estado: dict) -> None:
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    tmp = ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(estado), encoding="utf-8")
    tmp.replace(ESTADO)


def _mobs() -> dict:
    saida = {}
    for arquivo in sorted(PASTA_DOS_MOBS.glob("*.json")):
        try:
            saida[arquivo.name] = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return saida


def _mundo(desde: int) -> tuple[list[dict], int]:
    """As linhas inteiras a partir do byte `desde` (até `MUNDO_POR_ENVIO`), só
    com os campos de `CAMPOS`, e o byte onde parou."""
    try:
        tamanho = MUNDO.stat().st_size
    except OSError:
        return [], 0
    if desde > tamanho:          # arquivo recomeçado
        desde = 0
    with MUNDO.open("rb") as f:
        f.seek(desde)
        bruto = f.read(MUNDO_POR_ENVIO)
    corte = bruto.rfind(b"\n") + 1
    linhas = []
    for linha in bruto[:corte].splitlines():
        try:
            d = json.loads(linha)
        except ValueError:
            continue
        campos = CAMPOS.get(d.get("tipo")) if isinstance(d, dict) else None
        if campos:
            linhas.append({k: d[k] for k in campos if k in d})
    return linhas, desde + corte


def _grades(enviadas: dict) -> dict:
    saida = {}
    for meta in sorted(PASTA_DAS_GRADES.glob("*.json")):
        try:
            npy = meta.with_suffix(".npy").read_bytes()
            info = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        hash_ = hashlib.sha256(npy).hexdigest()
        if enviadas.get(meta.stem) != hash_:
            saida[meta.stem] = {"meta": info, "sha256": hash_,
                                "npy": base64.b64encode(zlib.compress(npy, 6)).decode()}
    return saida


def montar(estado: dict) -> tuple[dict, int]:
    """O pacote deste envio e o byte do `mundo.jsonl` que ele cobre."""
    from .atualizador import versao_local

    mundo, ate = _mundo(int(estado.get("mundo_ate", 0)))
    return {"versao": 1, "pc": estado["pc"], "bot": versao_local(),
            "mobs": _mobs(), "mundo": mundo, "grades": _grades(estado["grades"])}, ate


def enviar_agora() -> bool:
    """Monta e manda um pacote. True só com a caixa aceitando (2xx)."""
    estado = _ler_estado()
    pacote, ate = montar(estado)
    corpo = gzip.compress(json.dumps(pacote, ensure_ascii=False).encode("utf-8"))
    pedido = urllib.request.Request(f"{URL}/enviar", data=corpo, method="POST", headers={
        "Content-Type": "application/octet-stream", "User-Agent": "BlazesBot",
        "X-PC": estado["pc"]})
    try:
        with urllib.request.urlopen(pedido, timeout=TETO_DO_ENVIO):
            pass
    except urllib.error.HTTPError as erro:
        log.info("Envio do conhecimento recusado pela caixa (HTTP %s)", erro.code)
        if erro.code == 429:     # já mandou hoje: tenta amanhã
            estado["enviado_em"] = time.time()
            _gravar_estado(estado)
        return False
    except Exception as erro:
        log.info("Envio do conhecimento ficou para depois (%s)", erro)
        return False
    estado["enviado_em"] = time.time()
    estado["mundo_ate"] = ate
    estado["grades"].update({c: g["sha256"] for c, g in pacote["grades"].items()})
    _gravar_estado(estado)
    log.info("Conhecimento enviado: %d mapa(s) de mobs, %d linha(s) do mundo, "
             "%d grade(s), %d KB", len(pacote["mobs"]), len(pacote["mundo"]),
             len(pacote["grades"]), len(corpo) // 1024)
    return True


def garantir() -> None:
    """Na abertura do `.exe`: em segundo plano, envia sempre que passar `A_CADA`
    (o bot fica aberto dias; conferir só na abertura deixaria de mandar)."""
    if not (ENVIAR_CONHECIMENTO and URL and getattr(sys, "frozen", False)):
        return

    def trabalho() -> None:
        while True:
            try:
                if time.time() - float(_ler_estado().get("enviado_em", 0)) >= A_CADA:
                    enviar_agora()
            except Exception:
                log.exception("Envio do conhecimento falhou")
            time.sleep(PASSO_DA_CONFERENCIA)

    threading.Thread(target=trabalho, name="envio-de-conhecimento", daemon=True).start()
