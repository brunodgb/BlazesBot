"""Limpa `logs/avisos/` na abertura do bot: guarda só os prints mais novos de cada tipo.

Os prints de prova (`bot/prova_de_travamento.py`, `bot/team.py`, `bot/login_avisos.py`,
`bot/aceitador_de_convite.py`) não tinham limite: medido em 01/11/2026, 600 arquivos e
363 MB no PC do usuário (344 só de `erro-de-senha`) e 76 MB no PC do Bob, que é o mais
fraco. Para diagnóstico, o caso recente basta. O tipo é o que vem depois da hora no
nome: `AAAAMMDD-HHMMSS-conta-motivo.png`. Nome fora desse padrão não é tocado.
"""
from __future__ import annotations

import logging
import re
from collections import defaultdict
from pathlib import Path

# INTERRUPTOR -- `False` não apaga nada.
LIMPAR_AVISOS = True

# Por conta e motivo. Um travamento novo é comparável com os últimos sem precisar da
# pilha inteira, e 5 quadros de ~1,6 MB não pesam em nenhum PC.
AVISOS_POR_TIPO = 5

PASTA = Path("logs") / "avisos"
_NOME = re.compile(r"^(\d{8}-\d{6})-(.+)\.(png|jpg)$")

_log = logging.getLogger(__name__)


def limpar(pasta: Path = PASTA, por_tipo: int = AVISOS_POR_TIPO) -> int:
    """Apaga os excedentes e devolve quantos apagou. Nunca levanta."""
    if not LIMPAR_AVISOS:
        return 0
    apagados = 0
    try:
        grupos: dict[str, list[tuple[str, Path]]] = defaultdict(list)
        for arquivo in pasta.iterdir():
            achado = _NOME.match(arquivo.name)
            if achado and arquivo.is_file():
                grupos[achado[2]].append((achado[1], arquivo))
        for arquivos in grupos.values():
            for _, velho in sorted(arquivos, reverse=True)[por_tipo:]:
                velho.unlink(missing_ok=True)
                apagados += 1
    except OSError as exc:
        _log.debug("Limpeza de logs/avisos parou: %s", exc)
    if apagados:
        _log.info("Limpeza de logs/avisos: %s print(s) antigo(s) apagado(s)", apagados)
    return apagados


__all__ = ["AVISOS_POR_TIPO", "LIMPAR_AVISOS", "limpar"]
