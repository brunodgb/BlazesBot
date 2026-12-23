"""As opções da CWC na ponte web: o que a tela lê e o que ela grava.

Irmão de `web_hollow`. Chave ausente mantém o atual.
"""
from __future__ import annotations

import dataclasses
from typing import Any

from .config import Account, BotConfig
from .core.opcoes_da_cwc import CwcConfig
from .web_hollow import _casas
from .web_pcp import aplicar_campos

LIMITES = {
    "safe_hp": (1, 100),
    "use_hp_potion": (1, 99),
    "use_mana_potion": (1, 99),
    "use_bp_hp": (1, 99),
    "use_bp_mana": (1, 99),
    "aoe_ate_mana": (1, 100),
    "fairy_hybrid_heal_below_hp": (1, 99),   # 100 curaria a cada arranhão
    "fairy_self_heal_below_hp": (1, 99),
}
LISTAS = ("guardioes", "ataques")


def ler(cwc: CwcConfig) -> dict[str, Any]:
    """O bloco `cwc` do editor da conta: todo campo do `CwcConfig`."""
    return dataclasses.asdict(cwc)


def bloco_do_editor(config: BotConfig, conta: Account) -> dict[str, Any]:
    """`ler`, mais o que a tela precisa: líder ou membro (a dica do topo muda)."""
    lider = config.lider_do_hollow(conta, "cwc_farm")
    return {**ler(conta.settings.cwc), "e_membro": lider is not None}


def _textos(bruto: object) -> list[str]:
    """Sem espaços, vazios nem repetidos, na ordem da tela."""
    lista = bruto if isinstance(bruto, list | tuple) else []
    return list(dict.fromkeys(t for x in lista if (t := str(x or "").strip())))


def gravar(cwc: CwcConfig, dados: dict[str, Any]) -> None:
    """Aplica o bloco `cwc` do editor em `cwc`, no objeto vivo."""
    aplicar_campos(cwc, {k: v for k, v in dados.items() if k not in LISTAS}, LIMITES)
    if "guardioes" in dados:
        # Só aqui: a janela abre sem carregar a automação (`tests/test_abertura_leve.py`).
        from .bot.cwc.mapa_cwc import GUARDIOES

        marcados = {t.lower() for t in _textos(dados["guardioes"])}
        nomes = (g.mob.split()[0] for g in GUARDIOES)
        cwc.guardioes = [n for n in nomes if n.lower() in marcados]
    if "ataques" in dados:
        cwc.ataques = _casas(dados["ataques"])
    cwc.tecla_mana = cwc.tecla_mana.upper()
    cwc.tecla_mana_em_batalha = cwc.tecla_mana_em_batalha.upper()
