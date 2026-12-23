"""As opções da CWC (Chill Wind Cave) de uma conta: `settings.cwc`.

O time NÃO mora aqui: é `settings.app.time_logins` da líder (aba Time), como no
Hollow (`bot/cwc/routine.contas_da_cwc`).
`guardioes`: "Earth", "Fire", "Water", "Wood", "Metal" marcados nesta conta.

DEPENDÊNCIA CRUZADA: `config.py` lê e grava, `bot/cwc` e `web_cwc.py` usam.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CwcConfig:
    lider_de_fora: bool = False
    ficar_sem_atacar: bool = False
    kite_mode: bool = False
    guardioes: list[str] = field(default_factory=list)
    safe_hp: int = 90
    use_hp_potion: int = 60
    use_mana_potion: int = 40
    use_bp_hp: int = 40
    use_bp_mana: int = 30
    tecla_mana: str = ""
    tecla_mana_em_batalha: str = ""
    ataques: list[str] = field(default_factory=list)
    usar_aoe: bool = False
    aoe_ate_mana: int = 30
    # A Fada: só cura, dano ou híbrida, como no Hollow (usuário, 19/12/2026). As duas
    # ligadas: "só cura" vence. Os nomes são os que `bot/fada_na_cave.py` lê.
    fairy_heal_only: bool = True
    fairy_hybrid: bool = False
    fairy_hybrid_heal_below_hp: int = 70
    # Abaixo disto a Fada (só cura ou híbrida) cura a si mesma antes dos aliados. Só a
    # CWC tem este campo; o Hollow segue nos 98% (usuário, 22/12/2026).
    fairy_self_heal_below_hp: int = 50
    # O dia do jogo da última tentativa de pegar a quest da CWC (a tela não mexe).
    quest_tentada_em: str = ""
