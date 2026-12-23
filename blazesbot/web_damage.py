"""As opções do Damage na ponte web: o que a tela lê e o que ela grava.

Irmão de `web_fada_livre`. Chave ausente mantém o atual. O `enabled` NUNCA vem da
tela por aqui: quem liga e desliga a função é `definir_funcao`, o ponto único de
escrita das funções exclusivas (`BotConfig.definir_funcao_da_conta`).
Porquê da função: `docs/decisoes/damage.md`.
"""
from __future__ import annotations

import dataclasses
from typing import Any

from .core.opcoes_do_damage import DamageConfig, normalizar
from .web_pcp import aplicar_campos

LIMITES = {
    "aoe_ate_mana": (1, 100),
    "pocao_de_vida_pct": (1, 99),
    "pocao_de_mana_pct": (1, 99),
    "lure_distancia": (1, 50),
}


def ler(cfg: DamageConfig) -> dict[str, Any]:
    """O bloco `damage` do editor (sem o `enabled`)."""
    return {k: v for k, v in dataclasses.asdict(cfg).items() if k != "enabled"}


def gravar(cfg: DamageConfig, dados: dict[str, Any]) -> None:
    """Aplica o bloco `damage` do editor em `cfg`, no objeto vivo da rotina.

    Os ataques ficam POR CASA (vazio no meio vale: Monk/Assassin usam a posição),
    e por isso não passam pelo `aplicar_campos`, que limpa lista como nome de modelo.
    """
    aplicar_campos(cfg, {k: v for k, v in dados.items() if k not in ("enabled", "ataques")},
                   LIMITES)
    if isinstance(dados.get("ataques"), list):
        cfg.ataques = dados["ataques"]
    normalizar(cfg)
