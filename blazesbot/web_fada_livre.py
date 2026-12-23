"""As opções da Fada livre na ponte web: o que a tela lê e o que ela grava.

Irmão de `web_pcp` e `web_hollow`. Chave ausente mantém o atual. O `enabled` NUNCA
vem da tela por aqui: quem liga e desliga a função é `definir_funcao`, o ponto
único de escrita das funções exclusivas (`BotConfig.definir_funcao_da_conta`).
Porquê da função: `docs/decisoes/fada-livre.md`.
"""
from __future__ import annotations

import dataclasses
from typing import Any

from .core.opcoes_da_fada_livre import FadaLivreConfig, normalizar
from .web_pcp import aplicar_campos

# As faixas da tela; a ORDEM entre elas (crítico < abaixo <= até, sentar < levantar)
# é de `normalizar`.
LIMITES = {
    "curar_abaixo_pct": (2, 99),
    "curar_ate_pct": (2, 100),
    "critico_pct": (1, 98),
    "sentar_abaixo_pct": (1, 98),
    "levantar_em_pct": (2, 99),
    "distancia_ding_yin": (10, 40),
}


def _da_tela(chave: str) -> bool:
    """O `enabled` é do `definir_funcao`; a coordenada fixa (`_posicao_fixa_*`) é do
    `web_posicao_fixa`, gravada na hora. Nenhum dos dois passa pelo editor."""
    return chave != "enabled" and not chave.startswith("_")


def ler(cfg: FadaLivreConfig) -> dict[str, Any]:
    """O bloco `fada_livre` do editor (sem o `enabled` e sem a coordenada fixa)."""
    return {k: v for k, v in dataclasses.asdict(cfg).items() if _da_tela(k)}


def gravar(cfg: FadaLivreConfig, dados: dict[str, Any]) -> None:
    """Aplica o bloco `fada_livre` do editor em `cfg`, no objeto vivo da rotina."""
    aplicar_campos(cfg, {k: v for k, v in dados.items() if _da_tela(k)}, LIMITES)
    normalizar(cfg)
