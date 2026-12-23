"""A GRADE ANDÁVEL de cada mapa, lida do `data.evp` do próprio jogo (só leitura).

Quem usa: `core/desvio_de_mobs` (a rota própria da volta ao spot) lê
`data/grades/<cena>.npy` + `.json`. Este módulo GERA esses arquivos -- na
abertura do bot (`garantir`, em segundo plano, para as cenas de
`conhecimento/cenas.json` que faltam neste PC) ou à mão
(`python -m blazesbot.tools.grade_do_evp`). A grade NÃO vai no pacote: sai do
`data.evp` de cada PC (é arquivo do jogo, e são ~9 MB).

Formato (docs/decisoes/hh.md, 03/11/2026; refeito em 26/11/2026 e conferido:
reproduz a `world2.npy` antiga byte a byte): `data.evp` = cabeçalho de 64
bytes, tabela no u32 em +60. Tabela e arquivos: 64 primeiros bytes em TEA
(chave do `client.exe`, 32 rodadas), resto zlib; a tabela tem antes 8 bytes de
tamanhos. Entrada: u32 tamanho, nome, u32 deslocamento, u32 gravado, u32 final,
u32 tipo, 8 zeros, 16 de hash. Bloco de colisão
`maps/<cena>/<cena>_SXXYYY.blb` (S=1: x negativo; XX bloco de x; YYY bloco de y;
256 u cada): zlib e, dentro, PackBits -> 256x256 (0 andável, 1 parede). Grade:
linha = y + dlinha, coluna = x + dcoluna; 255 = sem bloco.
"""
from __future__ import annotations

import json
import logging
import struct
import threading
import zlib
from pathlib import Path

import numpy as np

from .raiz import raiz_do_bot

PASTA = Path("data") / "grades"
# Que mapa (nome da memória, `Memory.location()`) fica em que cena do jogo.
# Versionado e enviado no pacote (`tools/empacotar.AO_LADO`).
CENAS = raiz_do_bot() / "conhecimento" / "cenas.json"
# Grade nova só vale se pelo menos isto dos pontos do censo cair em chão
# andável. Medido em 26/11/2026: 98-100% em 7 mapas do world4; com o y
# invertido (parse errado), 0%.
MINIMO_VALIDO = 0.90

CHAVE = (0x98DFF541, 0x2B4805C2, 0x01AF979B, 0xD8144BA5)
DELTA, M, LADO = 0x9E3779B9, 0xFFFFFFFF, 256
log = logging.getLogger(__name__)


def _tea(dados: bytes) -> bytes:
    k0, k1, k2, k3 = CHAVE
    saida = bytearray()
    for i in range(0, len(dados) - len(dados) % 8, 8):
        v0, v1 = struct.unpack_from("<II", dados, i)
        soma = 0xC6EF3720
        for _ in range(32):
            v1 = (v1 - ((((v0 << 4) & M) + k2) ^ ((v0 + soma) & M) ^ ((v0 >> 5) + k3))) & M
            v0 = (v0 - ((((v1 << 4) & M) + k0) ^ ((v1 + soma) & M) ^ ((v1 >> 5) + k1))) & M
            soma = (soma - DELTA) & M
        saida += struct.pack("<II", v0, v1)
    return bytes(saida) + dados[len(saida):]


def _abrir(dados: bytes) -> bytes:
    return zlib.decompress(_tea(dados[:64]) + dados[64:])


def entradas(evp: Path) -> dict[str, tuple[int, int]]:
    """nome (minúsculo) -> (deslocamento, gravado)."""
    with evp.open("rb") as f:
        f.seek(60)
        f.seek(struct.unpack("<I", f.read(4))[0])
        a, b = struct.unpack("<II", f.read(8))
        t = _abrir(f.read(min(a, b)))
    i = 4 + struct.unpack_from("<I", t, 0)[0] + 12
    saida = {}
    while i + 4 <= len(t) and 0 < (tam := struct.unpack_from("<I", t, i)[0]) < 400:
        off, grav = struct.unpack_from("<II", t, i + 4 + tam)
        saida[t[i + 4:i + 4 + tam].decode("latin-1").lower()] = (off, grav)
        i += 4 + tam + 40
    return saida


def _packbits(dados: bytes) -> bytes:
    saida, i = bytearray(), 0
    while i < len(dados) and len(saida) < LADO * LADO:
        c = dados[i]
        if c & 0x80:
            saida += bytes([dados[i + 1]]) * ((c & 0x7F) + 1)
            i += 2
        else:
            saida += dados[i + 1:i + 2 + c]
            i += c + 2
    return bytes(saida)


def _blb(bruto: bytes) -> np.ndarray:
    z = bruto.find(b"\x78\x9c")
    g = _packbits(zlib.decompressobj().decompress(bruto[z:]))
    if len(g) != LADO * LADO:
        raise ValueError(f".blb com {len(g)} bytes")
    return np.frombuffer(g, np.uint8).reshape(LADO, LADO)


def montar(evp: Path, cena: str) -> tuple[np.ndarray, int, int, int]:
    """(grade, dlinha, dcoluna, blocos) da cena."""
    blocos = {}
    with evp.open("rb") as f:
        for nome, (off, grav) in entradas(evp).items():
            if not (nome.startswith(f"maps\\{cena}\\") and nome.endswith(".blb")):
                continue
            s = nome.rsplit("_", 1)[-1][:-4]
            f.seek(off)
            blocos[(int(s[1:3]) * (-1 if s[0] == "1" else 1), int(s[3:6]))] = _blb(_abrir(f.read(grav)))
    if not blocos:
        raise ValueError(f"cena '{cena}' sem blocos .blb no data.evp")
    x0, y0 = min(b[0] for b in blocos), min(b[1] for b in blocos)
    g = np.full(((max(b[1] for b in blocos) - y0 + 1) * LADO,
                 (max(b[0] for b in blocos) - x0 + 1) * LADO), 255, np.uint8)
    for (bx, by), b in blocos.items():
        g[(by - y0) * LADO:(by - y0 + 1) * LADO, (bx - x0) * LADO:(bx - x0 + 1) * LADO] = b
    return g, -y0 * LADO, -x0 * LADO, len(blocos)


def validar(g: np.ndarray, dlinha: int, dcoluna: int, mapa: str) -> float | None:
    """Fração dos pontos do censo do mapa (mobs e chão andado) em célula 0."""
    from . import censo_de_mobs

    d = censo_de_mobs.ler(mapa)
    pts = [(m["cx"], m["cy"]) for m in d.get("mobs", {}).values() if "cx" in m]
    pts += [tuple(int(v) for v in k.split(",")) for k in d.get("andado", {})]
    dentro = [g[round(y) + dlinha, round(x) + dcoluna] == 0 for x, y in pts
              if 0 <= round(y) + dlinha < g.shape[0] and 0 <= round(x) + dcoluna < g.shape[1]]
    return sum(dentro) / len(pts) if pts else None


def gerar(evp: Path, cena: str, mapas: list[str]) -> dict[str, float | None]:
    """Monta, valida e grava a grade da cena, só com os mapas que passaram
    (ou que ainda não têm censo para conferir). Devolve a nota de cada mapa."""
    g, dl, dc, n = montar(evp, cena)
    notas = {m: validar(g, dl, dc, m) for m in mapas}
    aceitos = [m for m, v in notas.items() if v is None or v >= MINIMO_VALIDO]
    if not aceitos:
        return notas
    PASTA.mkdir(parents=True, exist_ok=True)
    # ATÔMICO: bot fechado no meio de ~9 MB não deixa grade pela metade.
    with open(PASTA / f"{cena}.npy.tmp", "wb") as f:
        np.save(f, g)
    (PASTA / f"{cena}.npy.tmp").replace(PASTA / f"{cena}.npy")
    (PASTA / f"{cena}.json").write_text(json.dumps({
        "cena": cena, "mapas": aceitos, "arquivo": f"{cena}.npy", "dlinha": dl, "dcoluna": dc,
        "fonte": f"data.evp maps/{cena} ({n} blocos); validação pelo censo: "
                 + ", ".join(f"{m} {'?' if v is None else f'{v:.0%}'}" for m, v in notas.items()),
    }, ensure_ascii=False), encoding="utf-8")
    return notas


def garantir(pasta_do_jogo: str | Path) -> None:
    """Gera, em segundo plano, a grade de cada cena de `CENAS` que falta aqui."""
    def trabalho() -> None:
        evp = Path(pasta_do_jogo) / "data.evp"
        try:
            cenas = json.loads(CENAS.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        for cena, mapas in cenas.items():
            if (PASTA / f"{cena}.json").exists() or not evp.exists():
                continue
            try:
                notas = gerar(evp, cena, mapas)
                log.info("Grade andável '%s' gerada do data.evp: %s", cena, notas)
            except Exception as erro:
                log.warning("Grade andável '%s' não gerada (%s)", cena, erro)

    threading.Thread(target=trabalho, name="grade-andavel", daemon=True).start()
