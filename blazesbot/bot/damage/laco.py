"""O LAÇO DO DAMAGE: bate no que está na mira, bebe poção em batalha e revive.

Pedido do usuário (05/12/2026): função só para quem bate, que não aparece para
a Fada. Quem conduz o personagem é o jogador (ou outro); o bot NÃO anda atrás de
ninguém nem troca de alvo -- só bate no alvo que está na mira.

AS REGRAS DO USUÁRIO QUE ESTE LAÇO CUMPRE:
* Ataques próprios como no Hollow: com alguma tecla na lista desta função, ela
  substitui a global inteira; sem nenhuma, valem as da aba Teclas.
* Poção de vida e de mana dentro de batalha, cada uma abaixo do seu %.
* Morte, com "reviver direto" LIGADO: revive na hora pelo Jackstraw ou, sem ele,
  pelo "Ok" comum; ignora Fada e Saddle (é para chefe perto do começo da cave).
  DESLIGADO: só a Fada ou a Saddle revivem, e espera sem limite (o próprio jogo
  revive em ~5 min). Nunca revive de outro jeito: a cave tem as suas regras.
* Revivido, volta a mirar o MESMO alvo de antes e segue batendo ali mesmo.
* Com o "Boss Aroma DR", não revive enquanto o alvo de antes está parado
  (soltando o AoE): espera ele voltar a andar (usuário, 06/12/2026).
* "Boss Aroma DR" (`core/pocas_do_chao.py`): saindo da skill do chão que rouba mana.

TUDO CHEGA POR INJEÇÃO (`Pecas`), como na Fada livre: este arquivo não abre
memória nem conhece supervisor. Quem monta é `montagem.py`.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, NamedTuple

from ...core.opcoes_do_damage import ESPERA_DA_TECLA, DamageConfig, ataques_da_funcao
from ...core.pocas_do_chao import (
    RAIO_DA_POCA,
    VigiaDasPocas,
    perto_demais,
    ponto_de_fuga,
)
from ..morte import morte_confirmada

# Sem alvo na mira: quanto dorme antes de olhar de novo.
PASSO_SEM_ALVO = 0.25
# A fuga da poça segue UM destino em linha reta até chegar (a esta distância, u)
# ou até este teto (s); recalcular a cada volta fazia zigue-zague (usuário, 06/12/2026).
CHEGOU_NA_FUGA = 1.5
TETO_DA_FUGA = 5.0


class Leitura(NamedTuple):
    """O que o laço precisa saber numa volta. `None` = não deu para ler."""

    alvo: int                      # id do alvo atacável na mira; 0 = nenhum
    alvo_pos: tuple[int, int] | None
    eu: tuple[int, int] | None
    entidades: list                # `lista_de_entidades.Entidade`, para as poças


@dataclass
class Pecas:
    log: Any
    config: Callable[[], DamageConfig]
    vida_pct: Callable[[], float | None]
    mana_pct: Callable[[], float | None]
    em_batalha: Callable[[], bool | None]
    sem_mana: Callable[[], bool]
    ler: Callable[[], Leitura]
    apertar: Callable[[str], None]
    ataques_globais: Callable[[], list[str]]
    tecla_aoe: Callable[[], str]
    tecla_vida: Callable[[], str]
    reviver: Callable[[bool, bool], bool]    # reviver direto; vigiar o chefe parado
    depois_de_reviver: Callable[[int], None]  # o argumento: o alvo de antes
    fugir: Callable[[tuple[int, int]], None]
    continuar: Callable[[], bool]
    dormir: Callable[[float], bool]
    # Só o DR Lure (`lure.py`) usa: montado agora?, montar, um passo rumo ao ponto.
    montado: Callable[[], bool | None] = lambda: None
    montar: Callable[[], None] = lambda: None
    andar: Callable[[tuple[int, int]], bool] = lambda xy: False


class Damage:
    def __init__(self, pecas: Pecas) -> None:
        self.p = pecas
        self.ultimo_alvo = 0
        self.vigia = VigiaDasPocas()
        self.destino: tuple[int, int] | None = None   # a fuga em curso
        self.fuga_ate = 0.0

    def rodar(self) -> None:
        p = self.p
        p.log.info("DAMAGE: bato no que está na mira.")
        while p.continuar():
            cfg = p.config()
            if cfg.lure:               # o DR Lure ligou: quem roda agora é `lure.py`
                return
            if morte_confirmada(p.vida_pct):
                self._morrer(cfg)
                continue
            leitura = p.ler()
            # A vigia vê TODA volta (fora da luta também), para o objeto do mapa
            # que entra na vista virar "fixo" antes; fugir, só em batalha.
            pocas = self.vigia.ativas(leitura.entidades) if cfg.boss_aroma_dr else []
            if leitura.eu is not None and self._fugindo(leitura, pocas):
                continue
            if not leitura.alvo:
                self.ultimo_alvo = 0      # mira vazia: depois de reviver não se procura um morto
                p.dormir(PASSO_SEM_ALVO)
                continue
            self.ultimo_alvo = leitura.alvo
            if p.em_batalha() is True:
                self._beber(cfg)
            self._volta_de_ataque(cfg)

    def _morrer(self, cfg: DamageConfig) -> None:
        p = self.p
        alvo = self.ultimo_alvo
        self.destino = None        # a fuga de antes da morte não vale depois de reviver
        p.log.warning("DAMAGE: morri. %s", "Revivo na hora (Jackstraw ou Ok)."
                      if cfg.reviver_direto else "Espero a Fada ou a Saddle, sem limite.")
        if p.reviver(cfg.reviver_direto, cfg.boss_aroma_dr):
            p.depois_de_reviver(alvo)

    def _fugindo(self, leitura: Leitura, pocas: list) -> bool:
        """Anda para o destino da fuga; começa uma se estou numa poça em batalha."""
        p, eu = self.p, leitura.eu
        if p.em_batalha() is not True:   # fora da luta não se foge (nem se termina a fuga)
            self.destino = None
            return False
        if self.destino is not None and (
                math.dist(eu, self.destino) <= CHEGOU_NA_FUGA
                or time.monotonic() > self.fuga_ate
                or perto_demais(self.destino, pocas)):   # nasceu poça no destino
            self.destino = None
        if self.destino is None:
            if not (pocas and perto_demais(eu, pocas)):
                return False
            self.destino = ponto_de_fuga(eu, pocas, leitura.alvo_pos)
            self.fuga_ate = time.monotonic() + TETO_DA_FUGA
            p.log.info("DAMAGE: skill do chão a menos de %.0f u — saio em linha reta para %s.",
                       RAIO_DA_POCA, self.destino)
        p.fugir(self.destino)
        return True

    def _beber(self, cfg: DamageConfig) -> None:
        p = self.p
        vida = p.vida_pct()
        if vida is not None and vida <= cfg.pocao_de_vida_pct and p.tecla_vida():
            p.apertar(p.tecla_vida())
        if p.sem_mana() or not cfg.tecla_mana_em_batalha:
            return
        mana = p.mana_pct()
        if mana is not None and mana <= cfg.pocao_de_mana_pct:
            p.apertar(cfg.tecla_mana_em_batalha)

    def _volta_de_ataque(self, cfg: DamageConfig) -> None:
        p = self.p
        mana = p.mana_pct()
        if (cfg.usar_aoe and p.tecla_aoe()
                and (p.sem_mana() or (mana is not None and mana >= cfg.aoe_ate_mana))):
            p.apertar(p.tecla_aoe())
            p.dormir(ESPERA_DA_TECLA)
        teclas = [t for t in ataques_da_funcao(cfg.ataques, p.ataques_globais()) if t and t.strip()]
        if not teclas:             # nenhuma tecla de ataque: sem isto o laço gira quente
            p.dormir(PASSO_SEM_ALVO)
        for tecla in teclas:
            p.apertar(tecla)
            if not p.dormir(ESPERA_DA_TECLA):
                return
