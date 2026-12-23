"""O DR LURE DO DAMAGE: girar montado em volta do chefe para ele não resetar.

Pedido do usuário (06/12/2026): Flower Aroma, Ding Yin e Cinnabar Asura têm a
mesma mecânica -- um personagem foge em círculo, montado, para o chefe segui-lo;
se os 5 do time morrem, o chefe volta com a vida cheia. O time é sempre 1 lure,
1 Fada e 3 que batem. O RaaskiBot tem isso como "DR Lure"; o usuário quis a
função na aba Damage, com o chefe reconhecido sozinho.

COMO O RAASKIBOT FAZ (`FaustoBot/v2/src/MFXBot.Core/Caves/DrLureBot.cs`, a
reimplementação do FaustoBot, lida em 06/12/2026):
* começa pelo ponto do circuito mais perto e anda ponto a ponto;
* antes de ir ao ponto seguinte, espera o chefe chegar a até `distance` u
  (padrão 24): o lure não foge para longe demais e o chefe não o perde;
* toma poção de batalha a cada volta.

O QUE MUDOU AQUI, E POR QUÊ:
* O chefe sai da lista de entidades pelo nome (o "Auto" do RaaskiBot), e o
  circuito é o que passa mais perto de mim quando o chefe tem dois
  (`core/rotas_do_lure.rota_mais_perto`); no RaaskiBot o jogador escolhe.
* O caminho é FLUIDO: o ponto seguinte é mirado quando faltam
  `CHEGOU_NO_PONTO` u para o atual, sem parar em cada ponto (o `AdjustExact`
  do FaustoBot para em cada um; aqui a travessia nunca para em waypoint, regra
  do projeto). O personagem só fica parado quando o chefe está longe demais.
* Anda pelo clique no minimapa (`retorno_ao_spot.passo_pelo_minimapa`), montado
  (dentro de cave anda-se sempre montado).
* Morte: o mesmo reviver do Damage (Fada/Saddle, ou direto), sem o atraso do
  chefe parado (o lure não tem alvo na mira); revivido, monta e volta ao ponto
  do circuito mais perto.

NÃO MEDIDO: nenhum circuito rodou no BlazesBot. Os números (`CHEGOU_NO_PONTO`,
`PASSO_DO_LURE`, os 24 u) vêm do FaustoBot ou são estimativa; conferir na 1ª
luta pelo log ("DR Lure: ...") e pela distância do chefe nas amostras.

TUDO CHEGA POR INJEÇÃO (`laco.Pecas`), como o laço do Damage; quem monta é
`montagem.py`. O lure herda do `Damage` só a poção (`_beber`).
"""
from __future__ import annotations

import math
import time

from ...core.opcoes_do_damage import DamageConfig
from ...core.rotas_do_lure import Rota, chefe_do_lure, ponto_mais_perto, rota_mais_perto
from ..morte import morte_confirmada
from .laco import Damage

# A quantos u do ponto do circuito o lure já mira o seguinte (caminho fluido).
# Os pontos do Flower Aroma e do Ding Yin ficam a ~5 u uns dos outros.
CHEGOU_NO_PONTO = 3.0
# De quanto em quanto tempo o clique no minimapa é renovado rumo ao ponto.
PASSO_DO_LURE = 0.15
# Sem chefe à vista (ou sem a minha posição): quanto dorme antes de olhar de novo.
PASSO_SEM_CHEFE = 0.5
# Desmontado: entre duas tentativas de montar, anda a pé. O jogo não deixa montar
# em batalha (`docs/REGRAS-DO-JOGO.md`), e esperar a montaria parado perto do chefe
# é morrer (revisão de 06/12/2026).
CADENCIA_DE_MONTAR = 5.0


class Lure(Damage):
    """Gira pelo circuito do chefe à vista enquanto o "DR Lure" está ligado."""

    def __init__(self, pecas) -> None:
        super().__init__(pecas)
        self.rota: Rota | None = None
        self.indice = 0
        self.sem_chefe_avisado = False
        self.segurando = False
        self.montar_depois = 0.0

    def rodar(self) -> None:
        p = self.p
        p.log.info("DAMAGE: DR Lure ligado — giro pelo circuito do chefe.")
        while p.continuar():
            cfg = p.config()
            if not cfg.lure:           # desligou: quem roda agora é o laço do Damage
                return
            if morte_confirmada(p.vida_pct):
                self._morrer_no_lure(cfg)
                continue
            leitura = p.ler()
            achado = chefe_do_lure(leitura.entidades) if leitura.eu is not None else None
            if achado is None:
                if not self.sem_chefe_avisado:
                    p.log.info("DAMAGE: DR Lure — não vejo Flower Aroma, Ding Yin nem "
                               "Cinnabar Asura; espero um deles aparecer.")
                    self.sem_chefe_avisado = True
                p.dormir(PASSO_SEM_CHEFE)
                continue
            self.sem_chefe_avisado = False
            chefe, chefe_pos = achado
            self._escolher_a_rota(chefe, leitura.eu)
            if p.em_batalha() is True:
                self._beber(cfg)
            if (p.montado() is False and p.em_batalha() is not True
                    and time.monotonic() >= self.montar_depois):
                p.montar()
                self.montar_depois = time.monotonic() + CADENCIA_DE_MONTAR
            self._passo(cfg, leitura.eu, chefe_pos)
            p.dormir(PASSO_DO_LURE)

    def _escolher_a_rota(self, chefe: str, eu: tuple[int, int]) -> None:
        if self.rota is not None and self.rota.chefe == chefe:
            return
        self.rota = rota_mais_perto(chefe, eu)
        self.indice = ponto_mais_perto(self.rota, eu)
        self.p.log.info("DAMAGE: DR Lure — %s, circuito \"%s\", começo pelo ponto %d (%s).",
                        chefe, self.rota.nome, self.indice, self.rota.pontos[self.indice])

    def _passo(self, cfg: DamageConfig, eu: tuple[int, int], chefe_pos: tuple[int, int]) -> None:
        """Mira o ponto do circuito; passa ao seguinte só com o chefe perto o bastante."""
        p, rota = self.p, self.rota
        ponto = rota.pontos[self.indice]
        if math.dist(eu, ponto) <= CHEGOU_NO_PONTO:
            distancia = math.dist(eu, chefe_pos)
            if distancia > cfg.lure_distancia:
                if not self.segurando:
                    p.log.info("DAMAGE: DR Lure — o chefe está a %.0f u (máx. %d); espero no ponto.",
                               distancia, cfg.lure_distancia)
                    self.segurando = True
                return                 # chegou e o chefe ficou para trás: fica parado
            self.segurando = False
            self.indice = (self.indice + 1) % len(rota.pontos)
            ponto = rota.pontos[self.indice]
        if not p.andar(ponto):
            p.log.warning("DAMAGE: DR Lure — sem a minha posição; não andei.")

    def _morrer_no_lure(self, cfg: DamageConfig) -> None:
        p = self.p
        p.log.warning("DAMAGE: DR Lure — morri. %s", "Revivo na hora (Jackstraw ou Ok)."
                      if cfg.reviver_direto else "Espero a Fada ou a Saddle, sem limite.")
        if p.reviver(cfg.reviver_direto, False):
            self.montar_depois = 0.0   # revivido: tenta montar já (fora de batalha)
            self.rota = None           # volta ao ponto do circuito mais perto de onde reviveu
