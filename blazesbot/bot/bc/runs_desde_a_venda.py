"""Quantas runs de BC a conta fez desde a última venda, gravado em disco.

O USUÁRIO (24/11/2026): *"se a cada 8 runs de BC a conta vai limpar, esse
número recomeça e acaba lotando o inventário, já que ele pode ter feito 7 runs
e voltou para 0 runs quando reabriu"*. A contagem vivia só na memória
(`BossRushRoutine._runs_na_ultima_venda`) e zerava a cada reabertura do bot e a
cada religada do BC; a bolsa do jogo, não. Agora a rotina grava a contagem a
cada fim de run e na venda, e lê de volta ao começar.

SEM PRAZO DE VALIDADE, de propósito: a bolsa não esvazia com o tempo. Valor
velho só adianta uma venda (o usuário vendeu à mão com o bot fechado), nunca
lota a bolsa. Um arquivo por conta: `data/bc_venda/<login>.json`.

Arquivo ilegível ou ausente = 0, como antes desta gravação existir.
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

_log = logging.getLogger(__name__)

PASTA = Path("data/bc_venda")


def _arquivo(login: str) -> Path:
    return PASTA / f"{login}.json"


def ler(login: str) -> int:
    """As runs desde a última venda gravadas para a conta; 0 sem registro."""
    try:
        dados = json.loads(_arquivo(login).read_text(encoding="utf-8"))
        return max(0, int(dados["runs"]))
    except FileNotFoundError:
        return 0
    except (OSError, ValueError, KeyError, TypeError) as erro:
        _log.warning("Contagem de venda do BC de %s ilegível (%s); começando "
                     "do zero", login, erro)
        return 0


def gravar(login: str, runs: int) -> None:
    """Grava atômico (tmp + replace). Falha só avisa: o farm não para por isso."""
    arquivo = _arquivo(login)
    try:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        tmp = arquivo.with_suffix(".tmp")
        tmp.write_text(json.dumps({"runs": int(runs), "gravado_em": time.time()}),
                       encoding="utf-8")
        tmp.replace(arquivo)
    except OSError as erro:
        _log.warning("Não gravei a contagem de venda do BC de %s: %s", login, erro)


__all__ = ["PASTA", "gravar", "ler"]
