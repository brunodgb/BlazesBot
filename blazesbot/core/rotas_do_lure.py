"""AS ROTAS DO DR LURE: o circuito que o lure percorre em volta de cada chefe.

Três chefes de cave pedem um personagem fugindo em círculo, montado, para o
chefe segui-lo e não resetar: Flower Aroma, Ding Yin e Cinnabar Asura (usuário,
06/12/2026, `docs/REGRAS-DO-JOGO.md`). O RaaskiBot chama a função de "DR Lure".

DE ONDE VÊM OS PONTOS: `FaustoBot/v2/src/MFXBot.App/data/caves.json`, chave
`routes`, linhas 14 a 18 (iguais às do FaustoBot v1). O FaustoBot extraiu do
montador de rotas do RaaskiBot (código em 0x537003-0x537e00, 16/10/2026).
Coordenadas do mapa grande, as mesmas da memória (`memory.position`). Os pontos
foram conferidos número a número contra o JSON em 06/12/2026.

DOIS CIRCUITOS para o Ding Yin ("Spot 1" e "Spot 2", o segundo chamado de
"Arena" no JSON) e para o Cinnabar Asura (o comum e o "perto do teleporte"). No
RaaskiBot o jogador escolhe no rádio; aqui vale o circuito que passa mais perto
de onde o personagem está (usuário: "o próprio bot analisa qual é o boss").

NÃO MEDIDO no BlazesBot: nenhum dos circuitos rodou aqui. Ding Yin e Cinnabar
Asura nem têm arena medida.

DEPENDÊNCIA CRUZADA: o Damage (`bot/damage/lure.py`) usa. Mora no `core/`
porque é fato do jogo (onde se anda em volta de cada chefe) e não importa nada
do `bot/`. Funções puras: quem chama passa a posição e as entidades.
"""
from __future__ import annotations

import math
from collections.abc import Iterable
from typing import NamedTuple

Ponto = tuple[int, int]

# O nome do chefe (como aparece na lista de entidades) -> os circuitos dele.
ROTAS: dict[str, dict[str, tuple[Ponto, ...]]] = {
    "Flower Aroma": {
        "Flower Aroma": (
            (1096, 1732), (1097, 1727), (1101, 1718), (1100, 1711), (1097, 1704),
            (1088, 1700), (1081, 1698), (1076, 1696), (1073, 1702), (1066, 1701),
            (1059, 1700), (1052, 1703), (1045, 1704), (1044, 1710), (1040, 1717),
            (1043, 1723), (1046, 1728), (1050, 1733), (1054, 1737), (1061, 1734),
            (1066, 1729), (1071, 1726), (1077, 1725), (1082, 1727), (1087, 1730),
        ),
    },
    "Ding Yin": {
        "Ding Yin Spot 1": (
            (626, 2464), (630, 2460), (633, 2456), (637, 2455), (642, 2455),
            (647, 2455), (652, 2455), (657, 2455), (661, 2456), (666, 2456),
            (671, 2460), (671, 2467), (671, 2475), (664, 2477), (657, 2478),
            (650, 2479), (644, 2479), (637, 2479), (631, 2479), (627, 2476),
            (623, 2471),
        ),
        "Ding Yin Spot 2": (
            (648, 2411), (656, 2411), (666, 2412), (667, 2395), (657, 2384),
            (640, 2383), (629, 2394), (628, 2412), (639, 2411),
        ),
    },
    "Cinnabar Asura": {
        "Cinnabar Asura": (
            (1410, 371), (1403, 375), (1395, 381), (1391, 387), (1391, 394),
            (1395, 400), (1401, 405), (1407, 408), (1414, 407), (1420, 403),
            (1425, 398), (1425, 391), (1425, 385), (1425, 379), (1421, 373),
        ),
        "Cinnabar Asura perto do teleporte": (
            (1394, 331), (1383, 349), (1387, 369), (1409, 376), (1429, 374),
            (1437, 352), (1428, 328), (1409, 326),
        ),
    },
}

CHEFES_DO_LURE = tuple(ROTAS)


class Rota(NamedTuple):
    chefe: str
    nome: str
    pontos: tuple[Ponto, ...]


def chefe_do_lure(entidades: Iterable) -> tuple[str, Ponto] | None:
    """O chefe de lure à vista (nome e posição), ou None.

    `entidades` são as `lista_de_entidades.Entidade`: conta a que tem o nome de
    um dos chefes, não é jogador e não está morta (como o `FindByName` do
    FaustoBot, que pega a primeira com o nome).
    """
    for e in entidades:
        if (e.nome in ROTAS and not getattr(e, "jogador", False)
                and (getattr(e, "hp_pct", None) is None or e.hp_pct > 0)):
            return e.nome, (e.x, e.y)
    return None


def rota_mais_perto(chefe: str, eu: Ponto) -> Rota:
    """Entre os circuitos do `chefe`, o que tem um ponto mais perto de mim."""
    nome, pontos = min(ROTAS[chefe].items(),
                       key=lambda kv: min(math.dist(eu, p) for p in kv[1]))
    return Rota(chefe, nome, pontos)


def ponto_mais_perto(rota: Rota, eu: Ponto) -> int:
    """O índice do ponto do circuito mais perto de mim (onde o lure começa)."""
    return min(range(len(rota.pontos)), key=lambda i: math.dist(eu, rota.pontos[i]))


if __name__ == "__main__":   # autoverificação: python -m blazesbot.core.rotas_do_lure
    from types import SimpleNamespace as E

    assert [len(p) for r in ROTAS.values() for p in r.values()] == [25, 21, 9, 15, 8]
    morto = E(nome="Ding Yin", jogador=False, hp_pct=0, x=1, y=1)
    vivo = E(nome="Ding Yin", jogador=False, hp_pct=80, x=650, y=2400)
    jogador = E(nome="Flower Aroma", jogador=True, hp_pct=100, x=0, y=0)
    assert chefe_do_lure([morto, jogador]) is None
    assert chefe_do_lure([morto, vivo]) == ("Ding Yin", (650, 2400))
    assert rota_mais_perto("Ding Yin", (650, 2400)).nome == "Ding Yin Spot 2"
    assert rota_mais_perto("Ding Yin", (650, 2470)).nome == "Ding Yin Spot 1"
    aroma = rota_mais_perto("Flower Aroma", (1040, 1716))
    assert ponto_mais_perto(aroma, (1040, 1716)) == 14
    print("ok")
