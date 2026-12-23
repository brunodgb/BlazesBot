"""A Fada chega perto do companheiro que ela não vê (log do Bob, 29/11/2026).

DEPENDÊNCIA CRUZADA: nasceu para o Hollow (`luta_de_cave._curar_os_membros`,
com `mapa_hollow.PERIGO_DO_HOLLOW`) e mora em `bot/` porque não sabe de cave: o
chefe, o ponto da luta e o raio chegam no `Perigo`. `contas_por_nick` também
serve ao reviver da Fada do Hollow (`_mortos_do_time`). Mexer aqui mexe nos dois.

O `_curar_os_membros` pulava o companheiro fora da lista de entidades da Fada:
clicar no retrato de quem está fora de vista não cura. Nas lutas ruins do Bob o
tanque ficou "não visto" em 34 a 175 amostras e caiu a 61%, 50%, 26% e à morte
(28/11 15:08); visto, ele estava a 13-22 u. Quando o Bob andou com a Fada na mão,
ela voltou a curar. Aqui ela anda na direção dele, pelo minimapa, até ele entrar
na lista; dali a própria cura do jogo a leva até o alcance.

O AoE do Hollow é largo: ela nunca para mais perto dele do que já estava, nem a
menos do raio do `Perigo` (16 u no Hollow). O `hollowSafe` já fica a ~14 u do `hollowFight`,
por isso o piso é o menor dos dois, e não 16 fixo.

A cura apertada que não faz efeito com o companheiro À VISTA (o outro caso que o
Bob descreveu) só é LOGADA por `VigiaDaCura`: o log ainda não mostrou esse caso,
e andar por um falso positivo puxaria a Fada para dentro do AoE.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import dataclass

from ..core.lista_de_entidades import jogadores, ler
from .context import BotContext
from .coordenador_de_grupo import CoordenadorDeGrupo

Ponto = tuple[int, int]

# A medir na próxima run do Bob: quanto ela anda atrás de um companheiro sumido.
TETO_DE_CHEGAR_PERTO = 8.0
PASSO_DE_CHEGAR_PERTO = 0.2
# O trecho até o companheiro, em pedaços, para achar até onde dá sem entrar no AoE.
PEDACOS_DO_TRECHO = 20
# A medir: cura sem a mana cair nem a vida subir por este tempo vira uma linha no log.
TETO_DA_CURA_SEM_EFEITO = 2.0


def contas_por_nick(grupo: CoordenadorDeGrupo) -> dict[str, BotContext]:
    """As outras contas do time por nick, em minúsculas. Conta de outro PC fica de fora."""
    saida = {}
    for login in grupo.others():
        outro = CoordenadorDeGrupo.ctx_of(login)
        if outro is not None:
            nick = (outro.char_name or outro.account.last_char_name or "").strip().lower()
            saida[nick] = outro
    return saida


@dataclass(frozen=True)
class Perigo:
    """O chefe de quem a Fada não se aproxima: o nome, onde ele luta e o raio do AoE."""
    chefe: str
    ponto_da_luta: Ponto
    raio: int
    posto: Ponto | None = None   # onde a Fada fica na luta; `None` = onde estiver


def _chefe(perigo: Perigo, *memorias) -> Ponto:
    """O chefe pela lista da Fada, depois pela do companheiro; sem ver, o ponto da luta."""
    for memoria in memorias:
        try:
            e = next((e for e in ler(memoria) if e.nome.lower() == perigo.chefe.lower()), None)
        except Exception:
            e = None
        if e is not None:
            return (e.x, e.y)
    return perigo.ponto_da_luta


def destino_seguro(eu: Ponto, alvo: Ponto, chefe: Ponto, raio: int) -> Ponto | None:
    """Até onde ela anda de `eu` para `alvo` sem passar do piso do chefe; `None` = nem um passo."""
    piso = min(raio, math.dist(eu, chefe))
    melhor = None
    for i in range(1, PEDACOS_DO_TRECHO + 1):
        t = i / PEDACOS_DO_TRECHO
        p = (round(eu[0] + t * (alvo[0] - eu[0])), round(eu[1] + t * (alvo[1] - eu[1])))
        if math.dist(p, chefe) < piso - 0.5:   # meio u: o arredondamento do ponto
            break
        melhor = p
    return melhor if melhor != (round(eu[0]), round(eu[1])) else None


def chegar_perto(combate, grupo: CoordenadorDeGrupo, nome: str,
                 desistir: Callable[[], bool], perigo: Perigo) -> bool:
    """Anda até `nome` entrar na lista de entidades da Fada. True = ele está à vista."""
    ctx, andador = combate.ctx, combate.andador
    outro = contas_por_nick(grupo).get(nome.lower())
    if outro is None:
        return False
    limite, andando = time.monotonic() + TETO_DE_CHEGAR_PERTO, False
    while time.monotonic() < limite:
        combate.conferir()
        if nome.lower() in jogadores(ctx.memory):
            break
        eu, alvo = ctx.memory.position(), outro.memory.position()
        if desistir() or eu is None or alvo is None:
            break
        chefe = _chefe(perigo, ctx.memory, outro.memory)
        destino = destino_seguro(eu, alvo, chefe, perigo.raio)
        if destino is None:
            ctx.log.info("Fada: [%s] fora de vista e não dá para chegar sem entrar no AoE "
                         "(chefe a %.0f u).", nome, math.dist(eu, chefe))
            break
        if not andando:
            ctx.log.info("Fada: [%s] fora de vista; indo de %s para %s (ele em %s, chefe "
                         "a %.0f u).", nome, eu, destino, alvo, math.dist(eu, chefe))
        if not andador.passo_ate(destino, 0, PASSO_DE_CHEGAR_PERTO):
            break
        andando = True
    if andando:
        andador.parar_aqui(0)   # sem espera: o clique no retrato que vem depois já espera
    visto = nome.lower() in jogadores(ctx.memory)
    if andando:
        ctx.log.info("Fada: [%s] %s.", nome, "à vista" if visto else "continua fora de vista")
    return visto


class VigiaDaCura:
    """Só LOGA a cura apertada sem efeito: a mana não cai e a vida do alvo não sobe."""

    def __init__(self, ctx: BotContext, nome: str) -> None:
        self.ctx, self.nome = ctx, nome
        self._mana = ctx.memory.mp()
        self._vida: float | None = None
        self._desde = time.monotonic()
        self._avisou = False

    def conferir(self, vida: float | None) -> None:
        mana = self.ctx.memory.mp()
        if self._vida is None:
            self._vida = vida
        if mana is not None and self._mana is not None and mana > self._mana:
            self._mana = mana   # a regeneração sobe a base sem contar como efeito
        if ((mana is not None and self._mana is not None and mana < self._mana)
                or (vida or 0) > (self._vida or 0)):
            self._mana, self._vida, self._desde = mana, vida, time.monotonic()
            return
        parado = time.monotonic() - self._desde
        if not self._avisou and parado >= TETO_DA_CURA_SEM_EFEITO:
            self._avisou = True
            self.ctx.log.info("Fada: cura em [%s] sem efeito há %.1f s (mana %s, vida %s%%); "
                              "só registro, não ando.", self.nome, parado, mana, vida)
