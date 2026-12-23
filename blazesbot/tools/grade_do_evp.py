"""Grade andável de uma cena, à mão (o bot gera sozinho as de `conhecimento/cenas.json`).

Uso: python -m blazesbot.tools.grade_do_evp <cena> <mapa> [<mapa>...] [--evp CAMINHO]
Ex.: python -m blazesbot.tools.grade_do_evp world4 "Holy Spirit Temple" "Moon Dragon Harbor"
Cena de cada mapa: `uiUserGetSceneResID()` no jogo e a linha do
`local/common/table/scenes.csv` (17 = world2, Cloud Island; 56 = world4, Jade
City). Mapa novo validado: acrescente em `conhecimento/cenas.json` para ir a
todos. Formato e validação: `blazesbot/core/grade_andavel.py`.
"""
from __future__ import annotations

import sys
from pathlib import Path

from ..core.grade_andavel import gerar

EVP_PADRAO = Path(r"D:\Program Files (x86)\TalismanOnline\data.evp")


def main(args: list[str]) -> None:
    evp = EVP_PADRAO
    if "--evp" in args:
        i = args.index("--evp")
        evp, args = Path(args[i + 1]), args[:i] + args[i + 2:]
    for mapa, nota in gerar(evp, args[0], args[1:]).items():
        print(f"{mapa}: {'sem censo' if nota is None else f'{nota:.1%} dos pontos do censo andáveis'}")


if __name__ == "__main__":
    main(sys.argv[1:])
