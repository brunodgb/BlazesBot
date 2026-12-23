"""A FORMAÇÃO NO CHEFE: Fada <-> atacantes <-> chefe, nunca o chefe no meio.

Usuário, 10/12/2026 (Passo 2), sobre a morte da Fada conta12 no Hollow Demon
Ghost (09/12/2026 20:10:36: 11 s de luta, 49 curas, vida mínima 1,5%, a 14 u da
conta01): o chefe ficou ENTRE a conta que atacava e a Fada. Regra pedida:
  * quem ATACA, vendo o chefe mais perto da Fada do que ele próprio, anda na
    direção da Fada até ficar entre os dois (o chefe vem atrás de quem tem o
    aggro e passa a ser a entidade mais distante da Fada);
  * a FADA, ao mesmo tempo, recua na linha do chefe (para longe dele, nunca
    cruzando por ele), um passo por olhada, até o alcance máximo da cura do
    centro do time (`DISTANCIA_DA_FADA`, abaixo do alcance medido da cura,
    `fada_montagem.ALCANCE_DA_CURA`). Dali o atacante que vem para o lado dela
    fecha a formação.
As posições vêm da memória de cada conta (`fila_da_rota.posicoes`) e o chefe, da
lista de entidades da própria conta. Sem leitura de alguma delas: não mexe ("não
sei" não move ninguém).

Também mora aqui o `kite` (`HollowBot.Kite` do FaustoBot), que saiu de
`hollow/combate._kite` em 10/12/2026 por falta de linhas lá: é a mesma pergunta
(onde ficar em relação ao chefe).

DEPENDÊNCIA CRUZADA: quem usa é `luta_de_cave.matar_chefe` (atacante e kite) e
`luta_de_cave.curar_como_fada` com `no_chefe` (Fada). As marcas de quem é Fada
curandeira e de quem não ataca chegam por parâmetro (são da Hollow,
`hollow/time_hollow.PROP_CURANDEIRA`/`PROP_FRACO`). O andador entra duck-typed
(`passo_ate`).
"""
from __future__ import annotations

import math
import time

from ..core.lista_de_entidades import ler
from ..core.rota import distancia
from . import fila_da_rota
from .context import BotContext
from .coordenador_de_grupo import CoordenadorDeGrupo
from .fada_montagem import ALCANCE_DA_CURA

Ponto = tuple[int, int]

# A Fada fica a isto do centro do time, do lado oposto ao chefe: o alcance medido
# da cura menos uma folga para o time andar sem sair dele. NÃO medida: a folga.
DISTANCIA_DA_FADA = ALCANCE_DA_CURA - 4
# O atacante para a isto da Fada, entre ela e o chefe. NÃO medido.
LADO_DA_FADA = 10
# "O chefe no meio": ele está mais perto da Fada que o atacante por mais que isto
# (colado no atacante, a distância é a mesma: não é sanduíche). NÃO medido.
MARGEM_DA_FORMACAO = 1
# Cada recuo da Fada, para longe do chefe. NÃO medido.
RECUO_DA_FADA = 5
# A Fada volta ao posto quando está a mais que isto dele. NÃO medido.
FOLGA_DO_POSTO = 2
# O atacante não anda trechos menores que isto (`passo_ate`).
MENOR_TRECHO = 2
# Uma olhada na formação a cada isto; cada passo de minimapa espera isto.
OLHADA_DA_FORMACAO = 0.8
ESPERA_DO_PASSO = 0.2
# `Kite` do FaustoBot.
ESPERA_DO_PASSO_DE_KITE = 0.2


def _unitario(de: Ponto, para: Ponto) -> tuple[float, float] | None:
    dx, dy = para[0] - de[0], para[1] - de[1]
    d = math.hypot(dx, dy)
    return None if d == 0 else (dx / d, dy / d)


def _somar(p: Ponto, u: tuple[float, float], k: float) -> Ponto:
    return (round(p[0] + u[0] * k), round(p[1] + u[1] * k))


class Formacao:
    """A vigia de uma conta durante a luta com o chefe `chefe`."""

    def __init__(self, ctx: BotContext, andador, chefe: str,
                 grupo: CoordenadorDeGrupo | None, fada: bool,
                 marca_da_fada: str = "healer", marcas_sem_ataque: tuple[str, ...] = ("weak",),
                 colado: int = 0, posto: Ponto | None = None) -> None:
        """`colado`: o atacante se corrige a isto do CHEFE, do lado da Fada, em vez de ir
        para perto dela (na CWC o corredor é curvo: aquele ponto caía na parede, e perto da
        Fada o chefe a acerta). `posto`: para onde a Fada volta. Os dois são da CWC."""
        self.colado, self.posto = colado, posto
        self.ctx, self.andador, self.chefe, self.grupo, self.fada = ctx, andador, chefe, grupo, fada
        self.marca_da_fada, self.marcas_sem_ataque = marca_da_fada, marcas_sem_ataque
        self._proxima = 0.0
        self._fora_de_forma = False
        self.correcoes = 0
        self.menor_chefe_fada: float | None = None

    # -- leituras -------------------------------------------------------------

    def _marcada(self, nome: str, chave: str) -> bool:
        return CoordenadorDeGrupo.prop_of(nome, chave) == "1"

    def _chefe(self) -> Ponto | None:
        try:
            e = next((e for e in ler(self.ctx.memory)
                      if e.nome.lower() == self.chefe.lower()), None)
        except Exception:   # lista ilegível: "não sei"
            return None
        return None if e is None or (e.hp_pct is not None and e.hp_pct <= 0) else (e.x, e.y)

    def _outros(self) -> list[str]:
        return [] if self.grupo is None else list(self.grupo.others())

    # -- a vigia --------------------------------------------------------------

    def vigiar(self) -> None:
        """Uma olhada (no máximo a cada `OLHADA_DA_FORMACAO`); corrige se preciso."""
        agora = time.monotonic()
        if agora < self._proxima or self.grupo is None:
            return
        self._proxima = agora + OLHADA_DA_FORMACAO
        eu, chefe = self.ctx.memory.position(), self._chefe()
        if eu is None or chefe is None:
            return
        if self.fada:
            self._como_fada(eu, chefe)
        else:
            self._como_atacante(eu, chefe)

    def _como_atacante(self, eu: Ponto, chefe: Ponto) -> None:
        fadas = fila_da_rota.posicoes([n for n in self._outros()
                                       if self._marcada(n, self.marca_da_fada)])
        if not fadas:
            return
        nome, fada = min(fadas.items(), key=lambda kv: distancia(kv[1], eu))
        chefe_fada, eu_fada = distancia(chefe, fada), distancia(eu, fada)
        self._anotar(chefe_fada)
        errado = chefe_fada + MARGEM_DA_FORMACAO < eu_fada
        if not errado:
            self._fora_de_forma = False
            return
        u = _unitario(fada, chefe)
        if u is None:
            return
        do_chefe = chefe_fada - self.colado if self.colado else LADO_DA_FADA
        alvo = _somar(fada, u, max(chefe_fada / 2, do_chefe) if self.colado
                      else min(do_chefe, chefe_fada / 2))
        self._avisar("Formação: o chefe está entre mim e a Fada [%s] (chefe a %.0f u dela, "
                     "eu a %.0f u); vou para o lado dela, em %s.", nome, chefe_fada, eu_fada, alvo)
        self.andador.passo_ate(alvo, MENOR_TRECHO, ESPERA_DO_PASSO)

    def _como_fada(self, eu: Ponto, chefe: Ponto) -> None:
        time_ = fila_da_rota.posicoes([n for n in self._outros()
                                       if not self._marcada(n, self.marca_da_fada)
                                       and not any(self._marcada(n, m) for m in self.marcas_sem_ataque)])
        if not time_:
            return
        cx = round(sum(p[0] for p in time_.values()) / len(time_))
        cy = round(sum(p[1] for p in time_.values()) / len(time_))
        centro, chefe_eu = (cx, cy), distancia(chefe, eu)
        self._anotar(chefe_eu)
        u = _unitario(chefe, eu)   # recua na linha do chefe: nunca anda na direção dele
        if u is None or chefe_eu + MARGEM_DA_FORMACAO >= distancia(centro, eu):
            self._fora_de_forma = False
            self._voltar_ao_posto(eu, chefe, centro)
            return
        ponto = _somar(eu, u, RECUO_DA_FADA)
        if distancia(ponto, centro) > DISTANCIA_DA_FADA:   # sem sair do alcance da cura
            self._fora_de_forma = False
            return
        self._avisar("Formação: o chefe está a %.0f u de mim e o time a %.0f u; recuo para "
                     "%s, sem sair do alcance da cura.", chefe_eu, distancia(centro, eu), ponto)
        self.andador.passo_ate(ponto, MENOR_TRECHO, ESPERA_DO_PASSO)

    def _voltar_ao_posto(self, eu: Ponto, chefe: Ponto, centro: Ponto) -> None:
        """A cura do jogo leva a Fada para perto do aliado, e ela não voltava."""
        posto = self.posto
        if (posto is not None and distancia(eu, posto) > FOLGA_DO_POSTO
                and distancia(posto, chefe) > distancia(eu, chefe)
                and distancia(posto, centro) <= ALCANCE_DA_CURA):
            self.ctx.log.debug("Formação: volto ao posto %s (chefe a %.0f u de mim).",
                               posto, distancia(eu, chefe))
            self.andador.passo_ate(posto, MENOR_TRECHO, ESPERA_DO_PASSO)

    def _anotar(self, chefe_fada: float) -> None:
        if self.menor_chefe_fada is None or chefe_fada < self.menor_chefe_fada:
            self.menor_chefe_fada = chefe_fada

    def _avisar(self, msg: str, *args) -> None:
        """Uma linha por episódio fora de forma; os passos seguintes só no DEBUG."""
        if not self._fora_de_forma:
            self.correcoes += 1
            self.ctx.log.info(msg, *args)
        else:
            self.ctx.log.debug(msg, *args)
        self._fora_de_forma = True

    def resumo(self) -> None:
        if self.grupo is None:
            return
        self.ctx.log.info("Formação no chefe: %s correção(ões); o chefe chegou a %s u da Fada.",
                          self.correcoes, "?" if self.menor_chefe_fada is None
                          else f"{self.menor_chefe_fada:.0f}")

    # -- o kite (`HollowBot.Kite`) -------------------------------------------

    def kite(self, raio: int) -> None:
        """Com o chefe a menos de `raio` m, recua na linha dele."""
        eu, chefe = self.ctx.memory.position(), self._chefe()
        if eu is None or chefe is None:
            return
        dx, dy = eu[0] - chefe[0], eu[1] - chefe[1]
        tamanho = math.hypot(dx, dy)
        if int(tamanho) >= raio:
            return
        if dx == 0 and dy == 0:
            dx, tamanho = 1, 1.0
        fator = (raio - tamanho) / tamanho
        longe = (int(eu[0] + fator * dx), int(eu[1] + fator * dy))
        self.andador.passo_ate(longe, -1, ESPERA_DO_PASSO_DE_KITE)
