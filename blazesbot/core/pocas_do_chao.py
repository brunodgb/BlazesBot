"""A SKILL DO CHÃO DO FLOWER AROMA: achar as áreas e um ponto fora delas.

O chefe (Flower Aroma) solta no chão, em cima de cada jogador, uma área pequena
que drena a mana de quem fica dentro; pode soltar mais de uma de cada vez.
Andar 6 a 7 u costuma bastar para sair (usuário, 05/12/2026).

MEDIDO AO VIVO (05/12/2026, conta11, sonda `entidades` + `observar`):
* Cada área é uma ENTIDADE da lista do jogo SEM NOME e SEM DONO, que nasce em
  grupo (2 a 6) no instante do golpe, uma na posição de cada jogador, e some
  depois de ~4 s ou ~12 s (duas durações; 0 a 16 u de mim).
* 23:40:17 uma nasceu a 1 u: a mana foi de 21,7% a 0 em ~4 s; andando ~7 u o
  personagem saiu de todas.
* Uma entidade sem nome e sem dono ficou os 150 s inteiros a 35 u: não é poça.
  Por isso só conta quem NASCEU depois da 1ª leitura e tem até
  `IDADE_MAXIMA_DA_POCA`. Quem chama alimenta a vigia em TODA volta, também
  fora da luta, para o objeto do mapa que entra na vista virar "fixo" antes.
* A ARENA (sessão da Fada livre, 05/12/2026, 586 amostras): centro (1070, 1717),
  raio andável de 12 a 31 u conforme a direção; a borda é o trilho do boss, e
  passar de ~16 u do centro encurralava a Fada no replay.

NÃO MEDIDO: o raio exato da área (só se viu o dreno a 1 u e o alívio a 7-8 u).
`RAIO_DA_POCA` vem da frase do usuário. Em 06/12/2026 a mana da conta11
ficou em ~7% (mediana) a luta inteira, e o dreno não deu régua; o círculo no
vídeo tem ~220 px de largura. O usuário pediu para andar mais: a fuga para a
`FOLGA_DA_FUGA` além do raio, em linha reta e do lado do chefe.

DEPENDÊNCIA CRUZADA: o Damage (`bot/damage/laco.py`) usa; a Fada livre pode usar.
Mora no `core/` porque é fato do jogo e não importa nada do `bot/`.
Funções puras: quem chama passa as entidades e a posição; nada aqui lê memória.

CHEFE E RASTRO (promovidos de `bot/fada_livre/fuga.py`, 06/12/2026): a leitura
do chefe com velocidade e há quanto tempo está parado. DEPENDÊNCIA CRUZADA:
a Fada livre (`fuga.py`, a fuga do AOE) e o Damage (atrasar o reviver enquanto
o chefe está parado) usam; mexer em `PARADO_E_AOE`/`JANELA_DA_VELOCIDADE` muda
os dois. Ficou na Fada a geometria da fuga (arena, previsão, pontos seguros).
"""
from __future__ import annotations

import math
import time
from collections.abc import Iterable
from typing import NamedTuple

# Usuário: "andando uns 6/7 u normalmente já sai".
RAIO_DA_POCA = 6.0
# Até onde a fuga anda, e quanto além do raio o ponto de chegada tem de ficar de
# todas as poças (usuário, 06/12/2026: "pode andar mais"; raio não medido).
DISTANCIA_DA_FUGA = 10.0
FOLGA_DA_FUGA = 2.0
# As poças medidas viveram ~4 s e ~12 s; acima disto a entidade é fixa do mapa.
IDADE_MAXIMA_DA_POCA = 15.0
DIRECOES_DA_FUGA = 16
# A arena do Flower Aroma (medida pela sessão da Fada livre, ver acima).
CENTRO_DA_ARENA = (1070, 1717)
RAIO_DA_ARENA = 31.0             # o maior raio andável medido: fora disto não é a arena


Ponto = tuple[int, int]
# Parado por isto (s), o chefe pode estar soltando o AOE (golpe medido 1,2 s depois).
PARADO_E_AOE = 0.3
# A velocidade do chefe sai do último segundo de leituras.
JANELA_DA_VELOCIDADE = 1.0


class Chefe(NamedTuple):
    pos: Ponto
    vel: tuple[float, float]   # u/s
    parado: float = 0.0        # s sem sair do lugar

    @property
    def soltando_aoe(self) -> bool:
        return self.parado >= PARADO_E_AOE

    def daqui_a(self, t: float) -> tuple[float, float]:
        return self.pos[0] + self.vel[0] * t, self.pos[1] + self.vel[1] * t


class Rastro:
    """As últimas posições do chefe: a velocidade e há quanto tempo está parado."""

    def __init__(self) -> None:
        self._vistos: list[tuple[float, Ponto]] = []
        self._parado_desde: float | None = None

    def ver(self, pos: Ponto, agora: float | None = None) -> Chefe:
        agora = time.monotonic() if agora is None else agora
        if self._vistos and agora - self._vistos[-1][0] > JANELA_DA_VELOCIDADE:
            self._vistos = []             # sumiu de vista: a parada de antes não vale
        if not self._vistos or self._vistos[-1][1] != pos:
            self._parado_desde = agora
        self._vistos = [v for v in self._vistos if agora - v[0] <= JANELA_DA_VELOCIDADE]
        self._vistos.append((agora, pos))
        t0, p0 = self._vistos[0]
        parado = agora - (self._parado_desde or agora)
        if agora - t0 <= 0:
            return Chefe(pos, (0.0, 0.0), parado)
        vel = ((pos[0] - p0[0]) / (agora - t0), (pos[1] - p0[1]) / (agora - t0))
        return Chefe(pos, vel, parado)


class VigiaDasPocas:
    """Lembra quando cada entidade sem nome e sem dono apareceu."""

    def __init__(self) -> None:
        self._nascimento: dict[int, float] = {}
        self._fixas: set[int] | None = None   # as da 1ª leitura: do mapa, não do golpe

    def ativas(self, entidades: Iterable, agora: float | None = None) -> list[tuple[int, int]]:
        """Posições das poças vivas agora. `entidades`: `lista_de_entidades.Entidade`."""
        agora = time.monotonic() if agora is None else agora
        candidatas = {e.id: (e.x, e.y) for e in entidades
                      if not e.jogador and not e.dono and not (e.nome or "").strip()}
        if self._fixas is None:
            self._fixas = set(candidatas)
            return []
        for ident in list(self._nascimento):
            if ident not in candidatas:
                del self._nascimento[ident]
        pocas = []
        for ident, pos in candidatas.items():
            if ident in self._fixas:
                continue
            nasceu = self._nascimento.setdefault(ident, agora)
            if agora - nasceu <= IDADE_MAXIMA_DA_POCA:
                pocas.append(pos)
            else:
                self._fixas.add(ident)   # viveu demais: objeto do mapa
        return pocas


def perto_demais(eu: tuple[int, int], pocas: list[tuple[int, int]]) -> bool:
    return any(math.dist(eu, p) < RAIO_DA_POCA for p in pocas)


def _reta_livre(eu: tuple[int, int], p: tuple[int, int],
                pocas: list[tuple[int, int]]) -> bool:
    """A reta até `p` não entra em poça nova (a de onde estou saindo não conta)."""
    outras = [q for q in pocas if math.dist(eu, q) >= RAIO_DA_POCA]
    return not any(perto_demais((eu[0] + (p[0] - eu[0]) * k / 10, eu[1] + (p[1] - eu[1]) * k / 10),
                                outras) for k in range(1, 11))


def ponto_de_fuga(eu: tuple[int, int], pocas: list[tuple[int, int]],
                  alvo: tuple[int, int] | None) -> tuple[int, int]:
    """Para onde andar EM LINHA RETA, a `DISTANCIA_DA_FUGA`, para sair das poças.

    Usuário (06/12/2026): "andar reto, para o lado que não tem a skill no chão e
    que fique mais perto do boss, para conseguir atacar". Entre os pontos que
    ficam a `RAIO_DA_POCA + FOLGA_DA_FUGA` de todas as poças e cuja reta não
    atravessa outra, o mais perto do alvo (sem alvo, do centro da arena). Se
    nenhum serve, o mais longe da poça mais perto.
    """
    candidatos = []
    for i in range(DIRECOES_DA_FUGA):
        ang = 2 * math.pi * i / DIRECOES_DA_FUGA
        p = (round(eu[0] + DISTANCIA_DA_FUGA * math.cos(ang)),
             round(eu[1] + DISTANCIA_DA_FUGA * math.sin(ang)))
        candidatos.append((p, min(math.dist(p, q) for q in pocas)))
    fora = [c for c in candidatos
            if c[1] >= RAIO_DA_POCA + FOLGA_DA_FUGA and _reta_livre(eu, c[0], pocas)]
    if not fora:
        return max(candidatos, key=lambda c: c[1])[0]
    referencia = alvo if alvo is not None else CENTRO_DA_ARENA
    return min(fora, key=lambda c: math.dist(c[0], referencia))[0]


if __name__ == "__main__":   # autoverificação: python -m blazesbot.core.pocas_do_chao
    from types import SimpleNamespace as E

    vigia = VigiaDasPocas()
    fixa = E(id=1, jogador=False, dono=0, nome="", x=35, y=0)
    assert vigia.ativas([fixa], 0.0) == []
    nova = E(id=2, jogador=False, dono=0, nome="", x=1, y=0)
    boss = E(id=3, jogador=False, dono=0, nome="Flower Aroma", x=20, y=0)
    assert vigia.ativas([fixa, nova, boss], 1.0) == [(1, 0)]
    assert vigia.ativas([fixa, nova, boss], 1.0 + IDADE_MAXIMA_DA_POCA + 1) == []
    assert perto_demais((0, 0), [(1, 0)]) and not perto_demais((0, 0), [(8, 0)])
    fuga = ponto_de_fuga((0, 0), [(1, 0)], (20, 0))      # do lado do alvo, fora da poça
    assert math.dist(fuga, (1, 0)) >= RAIO_DA_POCA + FOLGA_DA_FUGA, fuga
    assert math.dist(fuga, (20, 0)) < 20, fuga
    # Poça em mim e outra do lado do alvo: a reta não atravessa a outra.
    fuga = ponto_de_fuga((0, 0), [(0, 0), (6, 0)], (20, 0))
    assert _reta_livre((0, 0), fuga, [(0, 0), (6, 0)]), fuga
    assert min(math.dist(fuga, q) for q in [(0, 0), (6, 0)]) >= RAIO_DA_POCA + FOLGA_DA_FUGA, fuga
    print("ok")
