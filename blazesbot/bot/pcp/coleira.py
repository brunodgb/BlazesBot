"""A COLEIRA DO PCP: raio 4 em volta do centro da fase, e ANDA EM BATALHA.

=========================================================================
POR QUE É PRÓPRIA (decisão do usuário, 22/10/2026)
=========================================================================

O APP tem uma coleira (`core/coleira_do_ponto` + o perímetro do
`app/executor.py`) e ela não serve aqui por desenho: o raio dela é 14, e a trava
de posição do APP NÃO anda em batalha (`ANDAR_SO_FORA_DE_BATALHA`). No PCP o
bando de mobs da fase está sempre em cima do personagem, e o RaaskiBot volta ao
centro com ele em batalha (raio 4, `+0x10` da struct da fase). Esta é a coleira
do PCP, e só dele: nada em `core/coleira_do_ponto.py`, no APP ou na trava mudou.

Reaproveita do `core/` o que é SOBRE O JOGO e não sobre o ecossistema:
`estourou_o_perimetro` (a pergunta "passou do raio?", com "não sei" = não
anda) e `volta_ao_ponto` (o clique no minimapa e a espera que PERGUNTA a
distância e repete o clique perdido).

=========================================================================
A POLÍTICA (a que é do PCP)
=========================================================================

  * "Não sei" onde estou NÃO anda: andar sem saber onde se está é como o bot se
    perde. Sem centro de minimapa também não.
  * Anda com a luta no ar (`mapa_pcp.COLEIRA_ANDA_EM_BATALHA`). Desligado, só
    recolhe com a flag de combate baixa.
  * TEM DESISTÊNCIA: personagem preso numa parede não chega nunca, e a 1ª
    coleira do APP matou personagem por insistir. Três recolhimentos seguidos sem
    chegar calam a coleira por `SEGUNDOS_DE_DESISTENCIA_DA_COLEIRA`; o bot volta
    a lutar onde está.
  * O recolhimento que ANDOU para mais perto (1 unidade ou mais) conta como
    progresso, não como falha: "não chegou a 1" deu falsa parede no APP.

DEPENDÊNCIA CRUZADA: lê `core/volta_ao_ponto` e `core/coleira_do_ponto`, que o
APP e a Fada também usam; aqui só se LÊ o `core/`, nada dele foi alterado.
Quem pede a volta e engata o alvo novo depois de chegar é o `CombatePCP`.
"""
from __future__ import annotations

import time

from ...core import coleira_do_ponto, volta_ao_ponto
from ...core.zones import distancia_linear
from .. import zoom_do_minimapa
from ..context import BotContext
from . import mapa_pcp

# O quanto a distância tem de cair para o recolhimento valer como progresso.
PROGRESSO_MINIMO = 1.0


class ColeiraDoPCP:
    """A coleira de UMA fase: o centro dela e o estado de desistência."""

    def __init__(self, ctx: BotContext, centro: tuple[int, int],
                 raio: float = mapa_pcp.RAIO_COLEIRA_SPOT) -> None:
        self.ctx = ctx
        self.centro = centro
        self.raio = raio
        self._falhas_seguidas = 0
        self._calada_ate = 0.0

    def distancia(self) -> float | None:
        """A quantas unidades do centro. `None` = não sei."""
        pos = self.ctx.memory.position()
        return None if pos is None else distancia_linear(pos, self.centro)

    def _clicar(self, x: int, y: int) -> None:
        # UM clique: no minimapa cada clique é uma ORDEM de andar calculada da
        # posição ATUAL (`volta_ao_ponto`).
        self.ctx.right_click((x, y), repetir=False)

    def _reclicar(self) -> bool:
        return volta_ao_ponto.mandar_andar(
            self.ctx.memory.position(), self.centro,
            self.ctx.coords.minimap_center, self._clicar)

    def _continuar(self) -> bool:
        self.ctx.raise_if_stopped()
        return True

    def _deve_recolher(self) -> float | None:
        """A distância, se é para recolher agora. `None` = não."""
        if time.time() < self._calada_ate:
            return None
        distancia = coleira_do_ponto.estourou_o_perimetro(
            self.ctx.memory.position(), self.centro, self.raio)
        if distancia is None:
            return None
        if (not mapa_pcp.COLEIRA_ANDA_EM_BATALHA
                and self.ctx.memory.in_battle() is not False):
            return None   # "não sei" também não anda: sem a luta provada baixa
        return distancia

    def recolher(self) -> bool:
        """Fora do raio, manda andar de volta e espera chegar. `True` = chegou.

        Tudo o mais devolve `False`: dentro do raio, não sei, calada, sem como
        andar, ou não chegou -- e quem chama segue lutando.
        """
        distancia = self._deve_recolher()
        if distancia is None:
            return False
        log = self.ctx.log
        log.info("PCP: coleira -- a %.1f do centro %s (raio %.0f); voltando.",
                 distancia, self.centro, self.raio)
        zoom_do_minimapa.padronizar(self.ctx)
        if not self._reclicar():
            log.warning("PCP: coleira -- sem como andar (sem posição ou sem "
                        "centro do minimapa).")
            return False
        chegou = volta_ao_ponto.esperar_chegar(
            self.distancia, self._reclicar, volta_ao_ponto.SEGUNDOS_PARA_CHEGAR,
            mapa_pcp.PASSO_DA_ESPERA_DA_COLEIRA, continuar=self._continuar,
            anotar=lambda m: log.info("PCP: coleira -- %s", m))
        return self._apurar(chegou, distancia)

    def _apurar(self, chegou: bool, antes: float) -> bool:
        """Conta a falha, ou perdoa o progresso. `True` = chegou."""
        if chegou:
            self._falhas_seguidas = 0
            return True
        depois = self.distancia()
        if depois is not None and depois <= antes - PROGRESSO_MINIMO:
            self._falhas_seguidas = 0
            return False
        self._falhas_seguidas += 1
        if self._falhas_seguidas >= mapa_pcp.RECOLHIMENTOS_SEGUIDOS_PARA_DESISTIR:
            self._falhas_seguidas = 0
            self._calada_ate = (time.time()
                                + mapa_pcp.SEGUNDOS_DE_DESISTENCIA_DA_COLEIRA)
            self.ctx.log.error(
                "PCP: coleira -- %d recolhimentos seguidos sem chegar ao "
                "centro; pode haver parede no caminho. Luto onde estou e só "
                "volto a medir em %.0fs.",
                mapa_pcp.RECOLHIMENTOS_SEGUIDOS_PARA_DESISTIR,
                mapa_pcp.SEGUNDOS_DE_DESISTENCIA_DA_COLEIRA)
        return False


__all__ = ["ColeiraDoPCP"]
