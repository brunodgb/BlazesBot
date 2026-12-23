"""As funções próprias da conta na ponte web: Fada livre e Damage, um bloco cada.

Existe para o `web_app.py` (no teto de tamanho) ler e gravar as duas numa linha
só. A lógica de cada uma mora em `web_fada_livre` e `web_damage`.
"""
from __future__ import annotations

from typing import Any

from . import web_damage, web_fada_livre


def ler(st) -> dict[str, Any]:
    """Os blocos `fada_livre` e `damage` do editor. `st` é o `AccountSettings`."""
    return {"fada_livre": web_fada_livre.ler(st.fada_livre),
            "damage": web_damage.ler(st.damage)}


def gravar(st, dados: dict[str, Any]) -> None:
    """Aplica os dois blocos do editor no `AccountSettings` vivo."""
    web_fada_livre.gravar(st.fada_livre, dados.get("fada_livre", {}))
    web_damage.gravar(st.damage, dados.get("damage", {}))
