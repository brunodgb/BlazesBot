"""A cura entre os bosses da HH: fora de combate, antes de montar.

=========================================================================
A REGRA (usuário, 25/10/2026)
=========================================================================

Depois de cada ponto -- menos o último, que sai da cave e a entrada seguinte já
cura --, assim que a luta acaba e ANTES da montaria: vida abaixo de
`hh.cura_abaixo_pct` cura até `hh.cura_ate_pct`. Matar tudo e sair de batalha
criou o lugar seguro; logo depois monta e segue. `cura_abaixo_pct = 0` desliga.
Na mesma parada: pet (se caiu) e comida (se vencida) ANTES da vida, e a mana
por último; montar é sempre o passo final (21/11/2026).

Substitui, NA HH, o top-up fixo de 50% (`CombatEngine.curar_antes_do_boss`), que
curava ao CHEGAR no ponto seguinte -- onde os mobs puxam para o combate. A BC
segue com ele. A cura da entrada da cave (`curar_ao_entrar`) não muda.

A ORDEM: Super Skill (uma vez por episódio, recarga longa), skill de cura (a
Fada), e por último a poção, parado 15 s -- andar cancela o efeito.

=========================================================================
COMBATE NO MEIO DA CURA
=========================================================================

Apanhar cancela a poção. Então: interrompe, mata até sair de batalha, retoma a
cura UMA vez. Voltou o combate de novo: mata e segue com a vida que tiver -- a
cura fica para depois do próximo boss. A exceção é a VIDA CRÍTICA (abaixo de
`VIDA_CRITICA_PCT`): aí insiste em curar-e-matar até passar do `cura_abaixo_pct`,
sair da zona de perigo, e não até o alvo. Tudo dentro do teto da entrada
(`potions.max_heal_seconds`).

Mora aqui, e não no motor, porque é regra DESTA cave e porque `combate.py` está
no teto da catraca de tamanho. Usa do motor só as peças prontas.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from ...core.pet import invocar_se_caiu
from .. import hotbar, mana_da_cave
from ..combate import SEGUNDOS_DA_POCAO_DE_VIDA, SEGUNDOS_DEPOIS_DA_SUPER_SKILL
from .mapa_hh import BOSS_1, BOSS_2, BOSS_3

# "Abaixo de 15% é vida crítica" -- o número do usuário (25/10/2026). Também vai
# para o log sempre que aparece depois de um boss: é um parâmetro a mais para
# ler as mortes.
VIDA_CRITICA_PCT = 15.0

# Fatia da espera da Super Skill e da poção: relê a vida (sai cedo no alvo) e a
# flag de combate (sai cedo se apanhar). Mesmo passo de `FATIA_DA_ESPERA_DA_POCAO`.
FATIA_DA_ESPERA = 0.5

CHEGOU, COMBATE, ESGOTOU = "chegou", "combate", "esgotou"

# Mana (%) que o trajeto até o próximo boss SEMPRE devolve antes de o combate
# engatar, pelo boss que acabou de cair: o MÍNIMO medido. A mana sobe ~0,95%/s
# igual montada e sentada e para em batalha (`docs/REGRAS-DO-JOGO.md`), e o
# mínimo da conta vale na CHEGADA (usuário, 21/11/2026). Sonda `observar`
# 21/11/2026, conta02, 3 amostras, a 0,5 s: depois do Fa-Yuan +6 a +11 (n=9),
# do Dupla +6 a +7 (n=9), do Green Robmaster +9 a +17 (n=10).
MANA_GANHA_NO_TRAJETO = {BOSS_1: 6.0, BOSS_2: 6.0, BOSS_3: 9.0}


class CuraEntreBosses:
    """`matar(motivo)` é o laço de mobs da rotina (`_matar_ate_sair_de_batalha`)."""

    def __init__(self, ctx, combat, matar: Callable[[str], bool]) -> None:
        self.ctx = ctx
        self.combat = combat
        self._matar = matar
        self._super_skill_usada = False

    def curar(self, rotulo: str) -> None:
        """Pet (se caiu), comida (se vencida), vida e, POR ÚLTIMO, a mana.

        Ordem do usuário (21/11/2026): pet e comida primeiro, depois a cura de
        vida; a invocação gasta mana, então a mana senta no fim, e montar é
        sempre o passo seguinte (quem monta é a rotina).
        """
        invocar_se_caiu(self.ctx, self.combat.ensure_pet)
        self.combat.feed_pet()
        self._curar_vida(rotulo)
        mana_da_cave.antes_do_proximo_boss(
            self.ctx, rotulo, MANA_GANHA_NO_TRAJETO.get(rotulo, 0.0))

    def _curar_vida(self, rotulo: str) -> None:
        ctx = self.ctx
        abaixo, ate = ctx.settings.hh.cura_abaixo_pct, ctx.settings.hh.cura_ate_pct
        vida = self._vida()
        if vida is None or not abaixo or vida >= abaixo:
            return

        ctx.log.info("HH: vida %.0f%% depois do %s (abaixo de %s%%) -- curando "
                     "até %s%% antes de montar", vida, rotulo, abaixo, ate)
        self._super_skill_usada = False
        limite = time.time() + ctx.settings.potions.max_heal_seconds
        motivo = f"combate na cura depois do {rotulo}"

        for _vez in range(2):   # a cura e a retomada UMA vez
            if self._tentar(ate, limite) != COMBATE:
                self._fim(rotulo, ate)
                return
            if not self._matar(motivo):
                return   # morreu ou não saiu de batalha: curar aqui não cabe

        vida = self._vida()
        if vida is not None and vida < VIDA_CRITICA_PCT:
            ctx.log.warning("HH: vida CRÍTICA (%.0f%%) depois de dois combates "
                            "na cura -- insisto até passar de %s%%", vida, abaixo)
            while (vida := self._vida()) is not None and vida < abaixo:
                if time.time() >= limite or self._tentar(abaixo, limite) != COMBATE:
                    break
                if not self._matar(motivo):
                    return
        self._fim(rotulo, ate)

    def avisar_vida_critica(self, rotulo: str) -> None:
        """Vida CRÍTICA no fim da luta vai para o log, nos quatro pontos."""
        vida = self._vida()
        if vida is not None and 0 < vida < VIDA_CRITICA_PCT:
            self.ctx.log.warning("HH: vida CRÍTICA depois do %s: %.0f%% (abaixo "
                                 "de %.0f%%)", rotulo, vida, VIDA_CRITICA_PCT)

    def _tentar(self, alvo: float, limite: float) -> str:
        """Super Skill, skill de cura, poção -- até `alvo`, o combate ou o teto."""
        ctx, k = self.ctx, self.ctx.settings.keys
        if not self.combat._preparar_para_agir("curar entre os bosses"):
            return ESGOTOU
        hotbar.garantir_pagina_1(ctx, "curar entre os bosses")
        # A skill em si mesmo precisa de alvo: F1. Fora de combate é seguro.
        self.combat.auto_selecionar()

        if k.super_skill and not self._super_skill_usada:
            self._super_skill_usada = True
            ctx.log.info("HH: Super Skill de cura")
            ctx.press(k.super_skill)
            if r := self._esperar(alvo, SEGUNDOS_DEPOIS_DA_SUPER_SKILL, limite):
                # Saiu antes do teto: a SS ainda canaliza, e só o ESC cancela
                # (`bot/sonda_da_cura.py`). A poção não tem o que cancelar.
                self.combat.largar_a_mira("cancelar o casting da Super Skill")
                return r
        if k.heal_skill:
            if self.combat.curar_com_skill(alvo):
                return CHEGOU
            if ctx.memory.in_battle() is True:
                return COMBATE

        while (vida := self._vida()) is not None and vida < alvo:
            if not k.hp_potion or time.time() >= limite:
                return ESGOTOU
            ctx.log.info("HH: poção de HP (vida %.0f%%, alvo %s%%) -- parado até "
                         "%.0fs", vida, alvo, SEGUNDOS_DA_POCAO_DE_VIDA)
            ctx.press(k.hp_potion)
            if r := self._esperar(alvo, SEGUNDOS_DA_POCAO_DE_VIDA, limite):
                return r
        return CHEGOU if vida is not None else ESGOTOU

    def _esperar(self, alvo: float, segundos: float, limite: float) -> str | None:
        """Parado até `segundos`: `CHEGOU`, `COMBATE`, ou None (deu o tempo)."""
        ctx = self.ctx
        fim = min(time.time() + segundos, limite)
        while time.time() < fim:
            ctx.raise_if_stopped()
            ctx.tick(FATIA_DA_ESPERA)
            if ctx.memory.in_battle() is True:
                ctx.log.info("HH: entrei em combate no meio da cura")
                return COMBATE
            vida = self._vida()
            if vida is not None and vida >= alvo:
                return CHEGOU
        return None

    def _vida(self) -> float | None:
        estado = self.ctx.snapshot()
        return estado.hp_pct if estado.max_hp else None

    def _fim(self, rotulo: str, ate: float) -> None:
        vida = self._vida()
        registrar = (self.ctx.log.info if vida is not None and vida >= ate
                     else self.ctx.log.warning)
        registrar("HH: cura depois do %s terminou em %s (alvo %s%%)", rotulo,
                  f"{vida:.0f}%" if vida is not None else "vida ilegível", ate)


# A POÇÃO NA PORTA (usuário, 22/12/2026, depois do teste de 18 runs na conta02):
# beber enquanto disputa a vaga. A porta segue recebendo os mesmos pedidos e sentar
# não impede a entrada. Medição e o que ela NÃO provou: `docs/decisoes/hh.md`.
POCAO_NA_PORTA = True
# Folga sobre os 15 s do efeito: beber antes de ele acabar gasta a poção à toa.
ENTRE_POCOES_NA_PORTA = SEGUNDOS_DA_POCAO_DE_VIDA + 0.5
OLHADA_NA_PORTA = 0.5
# Duas a três enchem quem chega com 40 a 60%; mais que isso é apanhar sem parar.
MAXIMO_DE_POCOES_NA_PORTA = 4
VIDA_QUE_PROVA_O_EFEITO = 2.0


class PocaoNaPorta:
    """Bebe poção de vida ENTRE os pedidos de entrada, sem nenhuma espera.

    `cuidar` roda a cada volta da disputa e só olha de meio em meio segundo.
    `relatar`, no fim do preparo, escreve a linha que mede se compensa."""

    def __init__(self, ctx) -> None:
        self.ctx = ctx
        self._comeco: float | None = None

    def cuidar(self, comeco: float) -> None:
        agora, memoria = time.time(), self.ctx.memory
        if comeco != self._comeco:                      # outra ida à porta
            self._comeco, self._visto, self._bebida_em = comeco, 0.0, 0.0
            self._pocoes, self._parar = 0, not POCAO_NA_PORTA
            self._antes, self._ao_beber = (memoria.vida_pct(), memoria.mana_pct()), 0.0
        if agora - self._visto < OLHADA_NA_PORTA:
            return
        self._visto = agora
        vida = memoria.vida_pct()
        self._depois = (vida, memoria.mana_pct())
        if (self._parar or vida is None or vida >= self.ctx.settings.potions.hp_pct
                or agora - self._bebida_em < ENTRE_POCOES_NA_PORTA
                or self._pocoes >= MAXIMO_DE_POCOES_NA_PORTA
                # Em batalha e montado o jogo ignora a poção; "não sei" não bebe.
                or memoria.in_battle() is not False or memoria.is_mounted()):
            return
        if self._pocoes and vida < self._ao_beber + VIDA_QUE_PROVA_O_EFEITO:
            self._parar = True
            self.ctx.log.info("HH porta: a poção não subiu a vida (%.0f%%); paro de beber aqui.", vida)
            return
        if self.ctx.press(self.ctx.settings.keys.hp_potion):
            self._bebida_em, self._ao_beber = agora, vida
            self._pocoes += 1

    def relatar(self) -> None:
        """Uma linha por run. "total" é o número que decide: porta + preparo."""
        if self._comeco is None or not self._visto:
            return
        porta, preparo = self._visto - self._comeco, time.time() - self._visto
        def pct(valor):
            return "?" if valor is None else f"{valor:.0f}%"
        self.ctx.log.info(
            "HH porta/POÇÃO: total %.0fs = porta %.0fs + preparo %.0fs | %d poção(ões) na "
            "porta | vida %s -> %s | mana %s -> %s", porta + preparo, porta, preparo, self._pocoes,
            pct(self._antes[0]), pct(self._depois[0]), pct(self._antes[1]), pct(self._depois[1]))
        self._comeco = None
