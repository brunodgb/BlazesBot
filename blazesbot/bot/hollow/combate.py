"""O combate do Hollow: a base de `bot/luta_de_cave.py` e o que é só dele.

Só do Hollow: a limpeza do LW, a conta fraca parada na limpeza (e a Fada fraca que
não vira os mobs para ela) e a cura na entrada do SSC. `cfg` é o `HollowConfig`.
"""
from __future__ import annotations

from typing import Any

from ..context import BotContext
from ..coordenador_de_grupo import CoordenadorDeGrupo
from ..luta_de_cave import PRONTO, LutaDeCave
from .andador import PROP_CONTA_FRACA, PROP_LIMPEZA, Andador
from .mapa_hollow import BOSS_HOLLOW, PERIGO_DO_HOLLOW

RAIO_DA_LIMPEZA_DO_LW = 5
PASSO_DA_LIMPEZA = 0.2


class CombateHollow(LutaDeCave):
    """O combate de uma conta no Hollow."""

    chefes_do_break_soul = (BOSS_HOLLOW,)

    def __init__(self, ctx: BotContext, andador: Andador, cfg) -> None:
        super().__init__(ctx, andador, cfg, PERIGO_DO_HOLLOW)

    def hp_seguro(self) -> int:
        return self.cfg.hollow_safe_hp

    def _puxando(self, grupo: CoordenadorDeGrupo, no_chefe: bool) -> bool:
        """Fada fraca com a limpeza refeita ("0"): só revive; curar quem tem o
        aggro viraria os mobs para ela (06/12/2026)."""
        return (not no_chefe and self.cfg.conta_fraca
                and grupo.prop_of(grupo.leader, PROP_LIMPEZA) == "0")

    def limpar_em_volta(self) -> None:
        """`HollowBot.ClearNearby`: só os mobs perto de onde a Ice Mirror Faerie morreu."""
        centro = self.ctx.memory.position()
        if centro is not None:
            self.limpar_raio(centro, RAIO_DA_LIMPEZA_DO_LW)


class PreparoParaALuta:
    """O descanso e a limpeza do SSC com conta fraca, como mixin da `HollowRoutine`."""

    # O contrato com a `HollowRoutine`: o que este mixin usa dela.
    ctx: Any
    cfg: Any
    combat: Any
    equipe: Any
    _e_lider: bool
    _lider: str

    def _descansar(self) -> None:
        self.combat.descansar(self.cfg.use_hp_potion, self.cfg.use_mana_potion)

    def _descansar_ate_o_hp_seguro(self) -> None:
        """Antes do boss, cada conta se cura sozinha até o HP seguro dela.

        O `Rest` do FaustoBot aqui usa o limite da poção (0-1%), e a líder esperava o
        HP do time em pé e calada: o Wizard da conta01 levou ~5 min de 79% a 100%
        (22/11/2026). Sem fada no time, a cura tem de ser rápida (usuário): senta,
        bebe e usa a Super Skill do Wizard.
        """
        limite = max(self.cfg.hollow_safe_hp, self.cfg.use_hp_potion)
        if self.combat.hp() < limite:
            self.ctx.log.info("HP em %s%%, abaixo do seguro (%s%%): descansando.",
                              self.combat.hp(), limite)
        self.combat.descansar(limite, self.cfg.use_mana_potion)

    # -- a conta fraca na limpeza (usuário, 28/11/2026) ----------------------------
    # "Caso a flag 'conta fraca' esteja ativa ela não vai fazer nada no waypoint de
    # limpar os mobs [...] e caso for fada ela só vai curar quando as contas fracas
    # saírem de batalha [...] logo antes da equipe começar a atacar."

    def _marcar_a_limpeza(self, feita: bool) -> None:
        """A líder publica: "0" ao chegar no SSC, "1" ao fim da limpeza (mesmo morta)."""
        if self._e_lider:
            self.equipe.set_prop(PROP_LIMPEZA, "1" if feita else "0")

    def _esperar_a_limpeza(self, pronto: Any) -> None:
        """Conta fraca parada até a limpeza da líder acabar e nenhuma fraca estar em
        batalha. O "ready" da líder também solta: ele só sai depois da limpeza."""
        self.ctx.log.info("Conta fraca: não faço nada na limpeza; espero ela acabar.")
        while not pronto():
            self.combat.conferir()
            if CoordenadorDeGrupo.prop_of(self._lider, PROP_LIMPEZA) == "1" and not self._fraca_em_batalha():
                return
            self.ctx.tick(PASSO_DA_LIMPEZA)

    def _fraca_em_batalha(self) -> bool:
        fracas = [CoordenadorDeGrupo.ctx_of(n) for n in self.equipe.others()
                  if CoordenadorDeGrupo.prop_of(n, PROP_CONTA_FRACA) == "1"]
        return any(c is not None and c.memory.in_battle() is True
                   for c in [self.ctx, *fracas])


# A CURA NA ENTRADA DO SSC (usuário, 29/11/2026): cada um até o HP seguro da aba
# Hollow, todos esperam todos. Rótulo POR RUN (um fixo deixaria a liberação da run
# anterior valer). Teto de projeto, não medido (o Wizard sem Fada levou ~5 min
# para encher, 22/11/2026); passado ele, a líder segue com quem chegou.
TETO_DA_ESPERA_DO_TIME_NO_SSC = 360.0


def curar_e_esperar_o_time(rotina: Any) -> None:
    """Na entrada do SSC: cura até o HP seguro e espera o time inteiro pronto."""
    rotina.ctx.log.info("SSC: curando até o HP seguro (%s%%) antes de começar a run.",
                        rotina.cfg.hollow_safe_hp)
    if not rotina._time_em_combate():   # bot reaberto na limpeza: a luta vem antes (10/12/2026)
        rotina._descansar_ate_o_hp_seguro()
    rotina.equipe.get_ready(f"curado no SSC, run {rotina._run}.{getattr(rotina, '_refeitas_do_ssc', 0)}",
                            give_up_seconds=TETO_DA_ESPERA_DO_TIME_NO_SSC,
                            on_wait=rotina.combat.conferir)
    rotina.combat.montar(desistir_em_combate=True)   # na cave, SEMPRE montado (29/11/2026)


__all__ = [
    "PRONTO",
    "RAIO_DA_LIMPEZA_DO_LW",
    "CombateHollow",
    "PreparoParaALuta",
    "curar_e_esperar_o_time",
]
