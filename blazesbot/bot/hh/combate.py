"""O motor de combate da HH: o de `bot/combate.py` que SABE ONDE FICA A CAVE.

===========================================================================
POR QUE ESTE ARQUIVO EXISTE
===========================================================================

`CombatEngine._preparar_para_agir` tem um veto desde 25/08/2026 -- regra do
usuário: *"fora da cave BC ele só vai sair da mount caso o pet não esteja
ativo; de resto, alimentar o PET, usar qualquer coisa que dependa tirar a
montaria vai ser feito naquele momento que entra na cave"*.

Esse veto pergunta `self._esta_fora_da_cave()`, e o motor responde `False`
("não sei") de propósito: **cada cave responde com a caixa dela**. A BC
respondia desde sempre (`bc/combat.CombateBC`). **A HH nunca respondeu** -- ela
usava o motor cru, então em toda a rotina de fora da cave o veto perguntava,
ouvia "não sei", e deixava passar.

Consequência medida no log de 11/09/2026: 17 desmontes na porta da cave, todos
logo depois da venda, cada um custando descer, invocar e subir de novo.

Relato do usuário em 13/09/2026:

> *"ao lado de fora da cave HH tem vezes que está saindo da montaria, mas no
> geral não deve sair, eu tenho notado principalmente depois de vender os itens
> acaba sendo pressionado o botão da montaria e ele desce... nem 3/4 segundos
> depois é ativo a montaria novamente"*

Os 3 a 4 segundos são exatamente o que o log mede: desmonte às 08:47:36,2 e
`Pet ativo` às 08:47:40,4.

===========================================================================
DEPENDÊNCIA CRUZADA
===========================================================================

  * QUEM USA: `hh/routine.py`, no lugar do `CombatEngine` cru.
  * ESPELHO de `bc/combat.py`, que faz a mesma coisa com a caixa da BC. As duas
    caves respondem a mesma pergunta com o mapa delas, e é só isso que este
    arquivo acrescenta ao motor.
  * O QUE **NÃO** SUBIU: nada. A regra do veto já mora no motor; o que faltava
    aqui era a HH dizer onde fica a cave dela.
"""
from __future__ import annotations

import time

from ..combate import CombatEngine, FimDeCombate
from .mob_ocioso import UltimoBossFeito

# ===========================================================================
# A PROVA DE ESTAR FORA DA HH
# ===========================================================================
#
# É o outro lado de `mapa_hh.esta_dentro_da_hh`, e a regra é a mesma -- a do
# SINAL DA COORDENADA, que o bot em Lua usa em três lugares do `farmer.lua`:
# dentro da cave X e Y são positivos; fora (a porta em (-342,-288), o vendedor
# em (-343,-294)) os dois são negativos.
#
# MAS NÃO É A NEGAÇÃO DELA, e a diferença é o ponto: `not esta_dentro_da_hh(pos)`
# devolve True para `pos is None`, ou seja transformaria "não consegui ler" em
# "provei que está fora". Aqui `None` responde False, porque "não sei" não é
# "não está" -- exatamente como `mapa_bc.posicao_esta_fora_da_cave` documenta.
#
# E A DIREÇÃO DO ERRO É ESCOLHIDA: sem leitura o veto não se aplica e a ação
# passa. Um desmonte a mais fora da cave custa segundos; um buff que não sai
# dentro dela custa a run.
#
# MORA AQUI E NÃO EM `mapa_hh` porque tem UM leitor só, o método abaixo -- e
# `mapa_hh` está encostado na catraca de tamanho.


def posicao_esta_fora_da_hh(pos: tuple[int, int] | None) -> bool:
    """A coordenada AFIRMA que o personagem não está na instância da HH."""
    if pos is None:
        return False
    return pos[0] < 0 and pos[1] < 0


class CombateHH(CombatEngine):
    """O motor de `bot/combate.py` mais a caixa desta cave."""

    # O ÚLTIMO BOSS DA RUN JÁ CAIU (usuário, 15/11/2026): daí em diante nenhum
    # golpe na HH. A saída é por comando e funciona em batalha; a ida ao corpo
    # para o loot chamava o laço de luta ("em batalha e a pé: matando") e ele
    # matava os Elite Axe Monk Soldier parados nas laterais da sala do Purple
    # (conta02, 15/11 01:31:40 a 01:32:31: três mortos, 236 golpes). Ligado
    # pela rotina ao vencer o último trecho; desligado ao sair da cave.
    ultimo_boss_feito = False
    # O loot do ponto já saiu em batalha (`hh/dupla.py`); zerado por luta de ponto.
    loot_catado_em_batalha = False

    def comecar_luta_de_ponto(self) -> None:
        """Começo de cada luta de ponto: esquece as mortes do episódio anterior e
        zera `ultimo_boss_feito`.

        A flag só voltava a False em batalha do lado de FORA. A conta01 saiu da
        cave sem apanhar na porta (21/11/2026 15:50) e, na run seguinte, chegou
        ao Fa-Yuan com a flag da run anterior: "em batalha com o último boss já
        morto: não luto" e "Não conseguiu montar em 6s" no meio do pacote.
        """
        self._morte.esquecer()   # por episódio; ver `hh/bosses.py`
        self.ultimo_boss_feito = False
        self.loot_catado_em_batalha = False

    def _esta_fora_da_cave(self) -> bool:
        """A coordenada da HH responde. Ver o motor para o padrão."""
        return posicao_esta_fora_da_hh(self.ctx.memory.position())

    def nao_luto_fora_da_cave(self, motivo: str) -> bool:
        """Do lado de FORA da cave não há luta (usuário, 14/11/2026).

        A saída por comando pode acontecer em batalha. A flag de combate ainda
        fica alta por alguns segundos do lado de fora, e a navegação ("em
        batalha e a pé: matando antes de andar") chamava o laço de luta: F1+TAB
        pegava os Axe Monk Soldier da porta e matava um atrás do outro (conta01,
        19:52:26 a 19:52:43: três mortos, 39 golpes). Fora da cave a flag baixa
        sozinha; ninguém ali precisa morrer.
        """
        if self._esta_fora_da_cave():
            self.ultimo_boss_feito = False
            # UMA linha por saída da cave: eram 17.392 só na conta01 em 14/11.
            if not getattr(self, "_avisei_fora", False):
                self._avisei_fora = True
                self.ctx.log.info("HH: em batalha do lado de FORA da cave (%s): não "
                                  "luto aqui; a flag baixa sozinha.", motivo)
            return True
        self._avisei_fora = False
        if self.ultimo_boss_feito:
            self.ctx.log.info("HH: em batalha com o último boss já morto (%s): "
                              "não luto; a saída é por comando.", motivo)
            return True
        return False

    def atacar_ate_sair_de_combate(self, *args, **opcoes) -> FimDeCombate:
        """O laço do motor, mais um fim que só a HH tem: o último boss morto e
        o alvo novo longe (`mob_ocioso.UltimoBossFeito`). A luta termina como
        vencida, ainda em batalha -- a saída da cave é por comando."""
        inicio = time.monotonic()
        try:
            return super().atacar_ate_sair_de_combate(*args, **opcoes)
        except UltimoBossFeito as feito:
            self.ctx.log.info("HH: %s.", feito)
            return FimDeCombate(True, str(feito), time.monotonic() - inicio, 0)


__all__ = ["CombateHH", "posicao_esta_fora_da_hh"]
