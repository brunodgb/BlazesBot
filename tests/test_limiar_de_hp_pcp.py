"""O HP de batalha do PCP é próprio da conta de PCP; as outras seguem o global."""
from __future__ import annotations

from blazesbot.config import Account


def _conta(pcp_farm: bool) -> Account:
    conta = Account(pcp_farm=pcp_farm)
    conta.settings.potions.battle_hp_pct = 15
    conta.settings.pcp.hp_batalha_pct = 30
    return conta


def test_conta_de_pcp_usa_o_limiar_proprio():
    assert _conta(True).limiar_de_hp_em_batalha() == 30


def test_conta_fora_do_pcp_segue_o_global():
    assert _conta(False).limiar_de_hp_em_batalha() == 15


def test_fada_do_pcp_usa_o_limiar_do_pcp_so_enquanto_atua():
    conta = _conta(False)
    conta.fada_do_pcp_agora = True
    assert conta.limiar_de_hp_em_batalha() == 30
    conta.fada_do_pcp_agora = False
    assert conta.limiar_de_hp_em_batalha() == 15
