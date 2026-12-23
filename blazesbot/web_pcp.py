"""As opções do PCP na ponte web: o que a tela lê e o que ela grava.

`web_app.py` só delega (catraca de tamanho e `test_a_ponte_web_expoe_tudo`): a
conversão e os limites do `PCPConfig` moram aqui.

A escrita NÃO assume padrão para chave ausente -- mantém o valor atual. Um
payload parcial (o editor ainda sem a aba PCP, ou uma versão antiga da tela)
não pode zerar a configuração do PCP em silêncio.
"""
from __future__ import annotations

import dataclasses
from typing import Any

from .config import PCPConfig, normalizar_modelos

# (mínimo, máximo) de cada inteiro. Tela impõe, o servidor também: a ponte
# recebe qualquer coisa que o JavaScript mandar.
LIMITES = {
    "fase1_segundos": (10, 600),
    "fase2_segundos": (10, 600),
    "correio_limite": (1, 500),
    "correio_a_cada_min": (1, 1440),
    "mana_em_batalha_pct": (1, 99),
    "hp_batalha_pct": (1, 99),
}


def ler(pcp: PCPConfig) -> dict[str, Any]:
    """O bloco `pcp` do editor da conta: todo campo do `PCPConfig`."""
    return dataclasses.asdict(pcp)


def _inteiro(nome: str, bruto: object, atual: int, limites: dict[str, tuple[int, int]]) -> int:
    try:
        valor = int(bruto)  # type: ignore[call-overload]
    except (TypeError, ValueError, OverflowError):
        return atual
    minimo, maximo = limites.get(nome, (0, 10**9))
    return max(minimo, min(maximo, valor))


def _flutuante(bruto: object, atual: float) -> float:
    if bruto is None or (isinstance(bruto, str) and not bruto.strip()):
        return atual
    try:
        return float(bruto)
    except (TypeError, ValueError, OverflowError):
        return atual


def aplicar_campos(alvo: Any, dados: dict[str, Any], limites: dict[str, tuple[int, int]]) -> None:
    """Aplica `dados` nos campos da dataclass `alvo`. Chave ausente mantém o atual.

    Dependência cruzada: PCP e Hollow (`web_hollow`) gravam por aqui.
    """
    for campo in dataclasses.fields(alvo):
        nome = campo.name
        if nome not in dados:
            continue
        bruto, atual = dados[nome], getattr(alvo, nome)
        if isinstance(atual, bool):
            valor: object = bool(bruto)
        elif isinstance(atual, int):
            valor = _inteiro(nome, bruto, atual, limites)
        elif isinstance(atual, float):
            valor = _flutuante(bruto, atual)
        elif isinstance(atual, list):
            valor = normalizar_modelos(bruto)
        else:
            valor = str(bruto or "").strip()
        setattr(alvo, nome, valor)


def gravar(pcp: PCPConfig, dados: dict[str, Any]) -> None:
    """Aplica o bloco `pcp` do editor em `pcp`. Chave ausente mantém o atual."""
    aplicar_campos(pcp, dados, LIMITES)
    pcp.tecla_pocao_de_mana = pcp.tecla_pocao_de_mana.upper()
