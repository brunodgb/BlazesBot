"""AS OPÇÕES DO DAMAGE, a função de quem bate (05/12/2026).

Irmã da Fada livre (`opcoes_da_fada_livre.py`): mora fora do `config.py` pelo
mesmo motivo (herdado da catraca de tamanho, e este bloco não depende dele).
Quem usa: `config.AccountSettings.damage`, a ponte web (`web_damage`) e o laço
(`bot/damage/`).

O QUE É: uma função da conta, exclusiva como BC, HH, PCP, Hollow, APP e Fada
livre. O jogador (ou outra pessoa) conduz o personagem; o bot só bate no que
está na mira, toma poção em batalha e revive conforme `reviver_direto`. Vale
para toda classe, a Fairy também. Porquê: `docs/decisoes/damage.md`.

DEPENDÊNCIA CRUZADA: `ataques_da_funcao` é a regra dos ataques próprios do
Hollow (`luta_de_cave._ataques`, usuário, 09/11/2026) e do Damage. Mexer nela
mexe nos dois.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Padrões anunciados ao usuário em 05/12/2026; a tela muda. O da vida fica acima
# do `potions.battle_hp_pct` (15) porque aqui não há aborto de luta antes dela.
POCAO_DE_VIDA_PADRAO = 30
POCAO_DE_MANA_PADRAO = 20
AOE_ATE_MANA_PADRAO = 1
# DR Lure: até quantos u o chefe pode ficar para o lure seguir o circuito. O 24 é
# o padrão do RaaskiBot/FaustoBot (`DrLureBot.cs:38`, faixa 1-50); não medido aqui.
LURE_DISTANCIA_PADRAO = 24
# Espera entre as teclas da volta de ataque. Subiu do `hollow/combate.py` em
# 05/12/2026 (DEPENDÊNCIA CRUZADA: Hollow e Damage leem daqui).
ESPERA_DA_TECLA = 0.1


def ataques_da_funcao(proprios: list[str], globais: list[str]) -> list[str]:
    """A lista própria, se tiver alguma tecla; senão, a global inteira.

    Com as casas vazias no meio (Monk/Assassin usam a posição).
    """
    return proprios if any(t and t.strip() for t in proprios) else globais


@dataclass
class DamageConfig:
    """Os números do Damage. Uma função por conta: `enabled` liga e as outras saem."""

    enabled: bool = False
    # Com alguma preenchida, substitui `keys.attack_skills` inteira (como no Hollow).
    ataques: list[str] = field(default_factory=lambda: [""] * 4)
    usar_aoe: bool = False
    aoe_ate_mana: int = AOE_ATE_MANA_PADRAO   # % de mana abaixo da qual o AoE não sai
    # Em batalha: poção de vida (tecla global `keys.battle_hp_potion`) e de mana
    # (tecla própria: não existe tecla global de mana) abaixo destes %.
    pocao_de_vida_pct: int = POCAO_DE_VIDA_PADRAO
    pocao_de_mana_pct: int = POCAO_DE_MANA_PADRAO
    tecla_mana_em_batalha: str = ""
    # Ligado: morreu, revive na hora pelo Jackstraw (ou o "Ok" comum sem ele).
    # Desligado: só aceita a Fada e a Saddle, e espera sem limite.
    reviver_direto: bool = False
    # "Boss Aroma DR": sai andando da skill do chão que rouba mana (`bot/damage/pocas.py`).
    boss_aroma_dr: bool = False
    # "DR Lure" (usuário, 06/12/2026): em vez de bater, gira montado pelo circuito do
    # chefe (`core/rotas_do_lure.py`) e só segue quando ele está a até `lure_distancia` u.
    lure: bool = False
    lure_distancia: int = LURE_DISTANCIA_PADRAO


def normalizar(cfg: DamageConfig) -> DamageConfig:
    """Põe cada número na faixa e as teclas no formato. Idempotente; devolve `cfg`."""
    def _faixa(valor: object, minimo: int, maximo: int, padrao: int) -> int:
        try:
            return max(minimo, min(maximo, int(valor)))
        except (TypeError, ValueError):
            return padrao

    cfg.enabled = bool(cfg.enabled)
    cfg.usar_aoe = bool(cfg.usar_aoe)
    cfg.reviver_direto = bool(cfg.reviver_direto)
    cfg.boss_aroma_dr = bool(cfg.boss_aroma_dr)
    cfg.lure = bool(cfg.lure)
    cfg.lure_distancia = _faixa(cfg.lure_distancia, 1, 50, LURE_DISTANCIA_PADRAO)
    lista = cfg.ataques if isinstance(cfg.ataques, list) else []
    cfg.ataques = ([str(t or "").strip() for t in lista] + [""] * 4)[:4]
    cfg.tecla_mana_em_batalha = str(cfg.tecla_mana_em_batalha or "").strip()
    cfg.aoe_ate_mana = _faixa(cfg.aoe_ate_mana, 1, 100, AOE_ATE_MANA_PADRAO)
    cfg.pocao_de_vida_pct = _faixa(cfg.pocao_de_vida_pct, 1, 99, POCAO_DE_VIDA_PADRAO)
    cfg.pocao_de_mana_pct = _faixa(cfg.pocao_de_mana_pct, 1, 99, POCAO_DE_MANA_PADRAO)
    return cfg
