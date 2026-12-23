"""No ponto do Purple, depois do boss morto: não ataca o mob PARADO de longe.

Pedido do usuário (07/11/2026): *"no purple tem alguns mobs que ficam parados e
acabam sendo atacados pelo tab rápido (...) apenas ignorar eles após matar todos
os mobs que estão colados no personagem"*.

MEDIDO (observador ao vivo, memória a cada 0,2 s, 07/11/2026 10:26-10:51, as duas
contas, ponto do Purple): no instante do TAB o mob COLADO (veio bater) estava a
0-9 u do personagem (n=55, p50 4,1 u); o PARADO (Elite Axe Monk Soldier, Elite Monk
Ranger a 100%) a 14-33 u, e o bot andava até ele e matava -- 11 s num só no conta01
(10:30:55), ~25 s numa fila deles na conta06 (10:33:45-10:34:09). Nada entre
9 e 14 u: o corte fica em `DISTANCIA_DO_OCIOSO`.

A REAÇÃO, em ordem:
  1. Alvo novo a 100% e longe: F1+TAB (o TAB depois da morte é CÍCLICO e pode ter
     pulado um colado; do F1 ele pega o mais perto).
  2. O mais perto também é parado e longe: só F1 (mira em mim) e não bate. Sem
     ninguém batendo, a flag baixa e a luta acaba. Com um colado ainda batendo, a
     regra da "mira em mim" (5 s) dá F1+TAB e o TAB pega ele.

AS TRAVAS (para nunca largar o que importa):
  * SÓ COM O PURPLE MORTO PELO NOME nesta luta (`MorteDoAlvo`, zerado por luta):
    o boss nunca é ignorado.
  * Nome de boss nunca é ignorado.
  * A VIDA DO PERSONAGEM CAIU desde o último F1 e o mais perto (depois do
    F1+TAB) ainda é um parado longe: é ranged batendo de longe, ataca ESTE.
  * No máximo `SOLTAR_POR_LUTA` F1 de "ignorar" por luta; depois disso, ataca.
    Era 3 e acabou cedo: a "mira em mim" (5 s) gasta um por volta, e ao vivo
    (conta06, 15:31:15) o 4º TAB foi num Soldier a 30 u, ~13 s a mais.

Dependência: `routine._matar_ate_sair_de_batalha` constrói o `AlvoParado` por
aqui; `bot/alvo_parado.py` só recebe o gancho `ocioso` e não sabe da HH.
"""
from __future__ import annotations

import math

from ..alvo_parado import LIMITE_DO_MOB_NA_HH, AlvoParado
from . import bosses, mapa_hh
from .dupla import AndouParaAtacar

# Interruptor: False = ataca tudo que o TAB pegar, como antes de 07/11/2026.
# DESLIGADO (07/11/2026, log 15:45-19:58): Purple da conta06 67,5 -> 66,5 s (nada),
# F1 por luta 2,3 -> 5,5, e às 17:05:27 (conta01) ignorou o Soldier do canto com um
# Monk Ranger VIVO batendo de longe: ~11 s parado. "Mais perto" não separa quem
# luta de quem está parado; falta saber QUEM ESTÁ ATACANDO o personagem (lista de
# entidades, como a do FaustoBot), a medir com as contas no ar.
IGNORAR_OCIOSOS_NO_PURPLE = False

# ÚLTIMO BOSS MORTO: MOB LONGE ENCERRA A LUTA (usuário, 14/11/2026: "em HH mobs
# acima de 5u não ataque (...) no last de HH tem 6 ou 8 mobs que ficam parados
# sempre no mesmo lugar, e o bot acaba sempre atacando eles, sendo que já
# poderia ter saído antes da cave"). O que mudou desde 07/11 e torna isto
# possível: a saída é por comando (`RequestLeaveEctype`) e funciona EM BATALHA
# (medido 14/11: conta02 saiu de (385,175) em combate para a porta). Não é
# mais preciso sair de batalha para ir embora -- então, com o Purple morto pelo
# nome, o primeiro alvo novo a mais de `DISTANCIA_PARA_ATACAR` encerra a luta;
# a rotina cata o loot do boss e sai. Mob colado (até 5 u) ainda é morto antes.
# As 5 u são o número do usuário; o colado medido em 07/11 ficava a 0-9 u.
# 5 -> 0 em 15/11/2026 (usuário, escolha "Sair na hora": "ao matar o boss,
# pegar o loot dele e já sair"): às 16:59 a conta02 matou 6 colados por 15 s
# depois de o Purple cair. Agora QUALQUER alvo novo que não é boss encerra.
ENCERRAR_COM_O_PURPLE_MORTO = True
DISTANCIA_PARA_ATACAR = 0.0


class UltimoBossFeito(Exception):
    """O Purple caiu e o alvo novo está longe: a luta acabou (`CombateHH`)."""


# Corte medido: colado 0-9 u, parado 14-33 u (07/11/2026).
DISTANCIA_DO_OCIOSO = 12.0

# NO PONTO DE CADA BOSS, MOB LONGE NÃO SE ATACA (usuário, 15/11/2026: "em vez
# de 5u para distância de não atacar, pode baixar para 2u, com exceção do 3º
# boss que pode ser 6u"). Números do usuário. Mob comum além do alcance leva só
# F1 (a flag baixa sozinha se ele não bate); boss nunca é ignorado; se a vida
# cair desde o F1, é ranged batendo e ele é atacado. Só nas lutas dos 4 pontos
# de boss -- trajeto e cura seguem como antes. False = ataca tudo, como antes.
# DESLIGADO (15/11/2026, 22:03-23:03, conta02): a luta DOBROU -- Fa-Yuan 32 ->
# 73 s, Dupla 33 -> 52 s, Green Robmaster 39 -> 89,5 s (p50); 159 F1 de "não
# ataco" e 29 "ranged batendo" em 1 h. Os ignorados estavam a 3-20 u (só 6 a
# 3 u), então 3 u não muda o quadro: cada F1 espera, e quem bate de longe
# segura a flag. Falta saber QUEM ESTÁ ATACANDO (mesma conclusão de 07/11).
NAO_ATACAR_LONGE = False
ALCANCE_DE_ATAQUE = 2.0
ALCANCE_NO_BOSS = {mapa_hh.BOSS_3: 6.0}
_PONTOS_DE_BOSS = (mapa_hh.BOSS_1, mapa_hh.BOSS_2, mapa_hh.BOSS_3, mapa_hh.BOSS_4)

# Quantos F1 de "ignorar" por luta, no máximo.
SOLTAR_POR_LUTA = 10

# Queda da vida do personagem (em %) que prova que alguém está batendo.
QUEDA_QUE_PROVA_DANO = 1.0


class OciososDoPurple:
    """O gancho `ocioso` do `AlvoParado`, de UMA luta."""

    def __init__(self, combat, rotulo: str | None = None) -> None:
        self._combat = combat
        self._nomes = bosses.nomes_do_boss(mapa_hh.BOSS_4)
        self._bosses = {n for p in _PONTOS_DE_BOSS for n in bosses.nomes_do_boss(p)}
        # A luta de pacote chega como "o pacote do <rótulo>" (`routine._lutar_no_ponto`).
        rotulo = rotulo.removeprefix("o pacote do ") if rotulo else None
        self._alcance = (ALCANCE_NO_BOSS.get(rotulo, ALCANCE_DE_ATAQUE)
                         if rotulo in _PONTOS_DE_BOSS else None)
        self._reancorei = False
        self._soltos = 0
        self._vida_no_f1: float | None = None

    def avaliar(self, info) -> str | None:
        """'trocar' (F1+TAB), 'soltar' (só F1) ou None (segue atacando)."""
        longe = self._longe_com_o_purple_morto(info)
        if longe is not None:
            raise UltimoBossFeito(
                f"Purple morto e {info.entidade.get('nome')} a {longe:.0f} u: "
                "não ataco, cato o loot e saio")
        fora = self._fora_do_alcance(info)
        if fora is not None:
            return self._soltar_ou_atacar(info, f"a {fora:.0f} u (alcance {self._alcance:.0f} u)")
        if not self._vale(info):
            return None
        ctx = self._combat.ctx
        vida = ctx.snapshot().hp_pct
        if not self._reancorei:
            self._reancorei = True
            ctx.log.info("HH: %s a 100%% e longe, com o Purple morto: F1+TAB "
                         "para o mais perto.", info.entidade.get("nome"))
            return "trocar"
        if self._vida_no_f1 is not None and vida < self._vida_no_f1 - QUEDA_QUE_PROVA_DANO:
            ctx.log.info("HH: a vida caiu desde o F1 (%.0f%% -> %.0f%%) e o mais "
                         "perto é %s longe: ranged batendo, ataco.",
                         self._vida_no_f1, vida, info.entidade.get("nome"))
            self._vida_no_f1 = None
            return None
        self._soltos += 1
        self._vida_no_f1 = vida
        ctx.log.info("HH: %s parado a 100%% e longe, com o Purple morto: ignoro "
                     "(F1, %d de %d).", info.entidade.get("nome"), self._soltos,
                     SOLTAR_POR_LUTA)
        return "soltar"

    def _fora_do_alcance(self, info) -> float | None:
        """A distância do mob comum além do alcance deste ponto de boss."""
        if (not NAO_ATACAR_LONGE or self._alcance is None or self._soltos >= SOLTAR_POR_LUTA
                or getattr(info, "sou_eu", False) or not info.pela_memoria):
            return None
        ent = info.entidade or {}
        # Sem nome é "não sei", nunca "não é o boss".
        if not self._bosses or not ent.get("nome") or ent.get("nome") in self._bosses:
            return None
        pos, eu = ent.get("pos"), self._combat.ctx.memory.position()
        if not (pos and eu):
            return None
        distancia = math.dist(pos, eu)
        return distancia if distancia > self._alcance else None

    def _soltar_ou_atacar(self, info, onde: str) -> str | None:
        """Só F1 no mob longe; ataca se a vida caiu desde o último F1 (ranged)."""
        ctx = self._combat.ctx
        vida = ctx.snapshot().hp_pct
        nome = info.entidade.get("nome")
        if (self._vida_no_f1 is not None and vida is not None
                and vida < self._vida_no_f1 - QUEDA_QUE_PROVA_DANO):
            ctx.log.info("HH: a vida caiu desde o F1 (%.0f%% -> %.0f%%) e %s está %s: "
                         "ranged batendo, ataco.", self._vida_no_f1, vida, nome, onde)
            self._vida_no_f1 = None
            return None
        self._soltos += 1
        self._vida_no_f1 = vida
        ctx.log.info("HH: %s %s: não ataco (F1, %d de %d).", nome, onde,
                     self._soltos, SOLTAR_POR_LUTA)
        return "soltar"

    def _longe_com_o_purple_morto(self, info) -> float | None:
        """A distância do alvo novo, se ele é o motivo de encerrar a luta."""
        if (not ENCERRAR_COM_O_PURPLE_MORTO or getattr(info, "sou_eu", False)
                or not info.pela_memoria):
            return None
        ent = info.entidade or {}
        if not self._nomes or ent.get("nome") in self._nomes:
            return None
        if not all(self._combat._morte.caiu(n) for n in self._nomes):
            return None
        pos, eu = ent.get("pos"), self._combat.ctx.memory.position()
        if not (pos and eu):
            return None
        distancia = math.dist(pos, eu)
        return distancia if distancia >= DISTANCIA_PARA_ATACAR else None

    def _vale(self, info) -> bool:
        if (not IGNORAR_OCIOSOS_NO_PURPLE or self._soltos >= SOLTAR_POR_LUTA
                or getattr(info, "sou_eu", False) or not info.pela_memoria):
            return False
        ent = info.entidade or {}
        if not self._nomes or ent.get("nome") in self._nomes:
            return False
        morte = self._combat._morte
        if not all(morte.caiu(n) for n in self._nomes):
            return False
        pos, eu = ent.get("pos"), self._combat.ctx.memory.position()
        cheio = ent.get("hp") is not None and ent.get("hp") >= ent.get("max_hp", 100)
        longe = bool(pos and eu) and math.dist(pos, eu) > DISTANCIA_DO_OCIOSO
        if not (cheio and longe):
            self._reancorei = False  # um colado/ferido: o próximo parado reancora
            return False
        return True


def alvo_parado_da_hh(combat, so_a_mira_em_mim: bool,
                      rotulo: str | None = None) -> AlvoParado:
    """O `AlvoParado` da luta da HH; `rotulo` = o ponto de boss (alcance de ataque)."""
    ponto = rotulo.removeprefix("o pacote do ") if rotulo else None
    return AlvoParado(combat.ctx.log, LIMITE_DO_MOB_NA_HH,
                      so_a_mira_em_mim=so_a_mira_em_mim,
                      ocioso=OciososDoPurple(combat, rotulo).avaliar,
                      soltar=combat.auto_selecionar,
                      vigia=AndouParaAtacar(combat, rotulo).avaliar,
                      sem_nome_na_hora=ponto not in _PONTOS_DE_BOSS)
