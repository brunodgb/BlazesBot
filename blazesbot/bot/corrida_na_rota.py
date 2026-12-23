"""A CORRIDA NA ROTA DE CAVE: andar os nós sem parar, com a escolta a 4 u.

Usuário, 10/12/2026 (Passo 1): *"a conta forte sempre 4u à frente da conta
fraca"*, e a fraca *"deve correr continuamente na máxima velocidade possível
sem parar, apenas modulando o avanço para nunca ultrapassar a conta forte"*.

POR QUE NÃO O ANDADOR DE SEMPRE: o `andador_de_cave._no_do_minimapa` clica o nó
gravado e espera o personagem PARAR nele (tolerância 0) antes do seguinte, e a
fila velha (`deixar_abrir`, 12 u) segurava a fraca parada no começo de cada nó.
Com 58 nós, seriam 58 paradas. Aqui o clique é RELATIVO à posição atual (o mesmo
de `andar_ate_o_no`) e o nó seguinte é clicado a `ANTECIPACAO` u do atual, com o
personagem ainda andando: a corrida não para.

A ESCOLTA (`escolta`) é um "segura agora?" lido a cada passo, pela memória das
outras contas do grupo (`fila_da_rota.posicoes`):
  * quem tem alguém na FRENTE (a fraca; a forte que segue a líder) segura o passo
    enquanto estiver a menos de `DISTANCIA_DA_ESCOLTA` dela, e solta na hora em
    que a distância abre -- nunca ultrapassa;
  * a forte da frente segura enquanto alguma fraca viva passar de
    `FRACA_LONGE_NA_ESCOLTA`, e solta só quando ela volta a `FRACA_PERTO_NA_ESCOLTA`
    (a folga impede o liga-desliga). Sem fraca no time, nada segura: o mesmo
    trajeto serve aos dois casos.
Segurar por mais de `fila_da_rota.TETO_DA_FILA` larga a escolta: conta travada ou
morta não prende a outra.

DEPENDÊNCIA CRUZADA: quem usa é `andador_de_cave.tentar_andar` (`rotas_corridas`,
`ROTAS_CORRIDAS`) e `hollow/andador.na_fila` (monta a `escolta`). O andador entra
duck-typed (`ctx`, `segurar`, `_posicao`, `_morto`, `_clicar_no_minimapa`,
`resetar_o_cursor`, `parar_aqui`, `ajustar_ate`, `andar_ate_o_no`,
`preparar_o_minimapa`). O que NÃO subiu: quem é fraca e quem vai na frente
(regra da Hollow, `na_fila`) e os cliques gravados (só valem da origem do nó).
"""
from __future__ import annotations

import time
from collections.abc import Callable

from ..core.rota import distancia
from . import fila_da_rota, zoom_do_minimapa
from .context import BotContext

# Usuário, 10/12/2026: a forte 4 u à frente da fraca.
DISTANCIA_DA_ESCOLTA = 4
# A forte para com a fraca além disto e volta a andar a esta distância. NÃO medidos:
# a folga entre os dois evita o liga-desliga; o "volta" fica acima dos 4 u da
# fraca, senão as duas se esperariam. Ao vivo, 10/12/2026, com 7/5: a conta01 segurou
# o passo 26 vezes numa toHollow de 53 s, e cada parada travava a Fada atrás (usuário:
# "acelerar um pouco o andar da conta forte ... ficar na velocidade da conta fraca").
FRACA_LONGE_NA_ESCOLTA = 10
FRACA_PERTO_NA_ESCOLTA = 8
# A esta distância do nó, o seguinte já é clicado (o personagem não chega a parar).
# NÃO medido: os nós da toHollow ficam a 4-7 u um do outro.
ANTECIPACAO = 3
# O último nó é exato (o ajuste fecha); até ele, a tolerância da rota.
TOLERANCIA_DO_ULTIMO = 1
# O minimapa só leva a menos de 61 m (`andador_de_cave.ALCANCE_DO_MINIMAPA`). Nó mais
# longe (a porta do SSC fica a 63 u do nó 1) é clicado na direção dele, a esta
# distância, e o clique se repete pelo caminho. Ao vivo, 10/12/2026: o "nó longe
# demais" travava a toHollow no nó 1 e a limpeza começava na porta. O 1º nó gravado
# clicava a 60 px; NÃO medido além disso.
ALCANCE_DO_CLIQUE = 61
CLIQUE_NA_DIRECAO = 56
PASSO_DA_CORRIDA = 0.02
# Sem sair do lugar por isto depois do clique: clica de novo. NÃO medido.
TETO_SEM_ANDAR = 0.6
# Teto de cada nó: 8 s mais o tempo de andar a distância (2 m/s), como o andador.
TETO_BASE_DO_NO = 8.0
METROS_POR_SEGUNDO = 2.0
# A reserva, quando a corrida não chega: o andar com parada do andador.
TOLERANCIA_DA_RESERVA = 5


def escolta(ctx: BotContext, frente: list[str], fracas: list[str]) -> Callable[[], bool]:
    """O "segura agora?" desta conta. `frente`: quem vai na frente dela (fraca ou
    forte de trás); `fracas`: quem ela não deixa para trás (a forte da frente)."""
    estado = {"segurando": False}

    def segurar() -> bool:
        eu = ctx.memory.position()
        if eu is None:
            return False
        if frente:
            perto = [distancia(p, eu) for p in fila_da_rota.posicoes(frente).values()]
            return bool(perto) and min(perto) < DISTANCIA_DA_ESCOLTA
        longe = [distancia(p, eu) for p in fila_da_rota.posicoes(fracas).values()]
        limiar = FRACA_PERTO_NA_ESCOLTA if estado["segurando"] else FRACA_LONGE_NA_ESCOLTA
        estado["segurando"] = bool(longe) and max(longe) > limiar
        return estado["segurando"]

    return segurar


class _Placar:
    """O que a corrida mediu, para a linha do fim (a prova no log)."""

    def __init__(self) -> None:
        self.inicio = time.monotonic()
        self.seguradas = 0
        self.segurado = 0.0
        self.cliques = 0
        self.reservas = 0


def correr(andador, nome: str, nos: list[tuple[int, int]],
           antes_do_no: Callable[[int], None] | None) -> bool:
    """Os nós de `nome` sem parar; o último, exato. `False` = travou num nó."""
    ctx = andador.ctx
    if zoom_do_minimapa.no_padrao(ctx):   # o clique relativo vale 1 px por metro
        andador.preparar_o_minimapa()
    eu = andador._posicao()
    i = 0 if eu is None else min(range(len(nos)), key=lambda k: distancia(eu, nos[k]))
    placar = _Placar()
    marco = placar.inicio
    ctx.log.info("Rota %s: corrida de %s nós, do nó %s, sem parar no caminho.",
                 nome, len(nos), i + 1)
    while i < len(nos):
        ctx.wait_if_paused()
        if andador._morto():
            return False
        if antes_do_no is not None:
            antes_do_no(i)
        ultimo = i == len(nos) - 1
        if not _ate_o_no(andador, nos[i], TOLERANCIA_DO_ULTIMO if ultimo else ANTECIPACAO,
                         placar):
            placar.reservas += 1
            teto = TETO_BASE_DO_NO + (andador.distancia(nos[i]) or 0) / METROS_POR_SEGUNDO
            if not andador.andar_ate_o_no(nos[i], TOLERANCIA_DA_RESERVA, teto):
                ctx.log.warning("Rota %s: travei tentando chegar no nó %s/%s (%s, %s).",
                                nome, i + 1, len(nos), *nos[i])
                return False
        if ultimo:
            andador.ajustar_ate(nos[i])
        # A mesma linha da BC (`navegacao`), para acompanhar e para o `relatorio_da_rota`.
        ctx.log.debug("waypoint %s/%s alcançado em %.1fs%s | posição %s", i + 1, len(nos),
                      time.monotonic() - marco, "", andador._posicao())
        marco = time.monotonic()
        i += 1
    ctx.log.info("Rota %s: corrida feita em %.1f s | %s cliques | segurei o passo %s vez(es), "
                 "%.1f s | %s nó(s) pela reserva.", nome, time.monotonic() - placar.inicio,
                 placar.cliques, placar.seguradas, placar.segurado, placar.reservas)
    return True


def _segurar(andador, desde: float | None) -> bool:
    """A escolta manda segurar? Passado o teto da fila, larga (conta travada)."""
    segurar = getattr(andador, "segurar", None)
    if segurar is None or not segurar():
        return False
    if desde is not None and time.monotonic() - desde > fila_da_rota.TETO_DA_FILA:
        andador.segurar = None
        andador.ctx.log.warning("Escolta: segurei o passo %.0f s e a outra conta não "
                                "veio; sigo sem a escolta.", fila_da_rota.TETO_DA_FILA)
        return False
    return True


def _ate_o_no(andador, no: tuple[int, int], perto: float, placar: _Placar) -> bool:
    """Até `perto` u do nó sem parar: clica uma vez e só repete parado."""
    ctx = andador.ctx
    fim = time.monotonic() + TETO_BASE_DO_NO + (andador.distancia(no) or 0) / METROS_POR_SEGUNDO
    clicado_em, ultima, mexeu_em, segurando = None, None, time.monotonic(), None
    while time.monotonic() < fim:
        ctx.wait_if_paused()
        eu, agora = andador._posicao(), time.monotonic()
        if eu is None or andador._morto():
            return False
        d = distancia(eu, no)
        if d <= perto:
            return True
        if eu != ultima:
            ultima, mexeu_em = eu, agora
        if _segurar(andador, segurando):
            if segurando is None:   # para onde está até a escolta soltar
                segurando, clicado_em = agora, None
                placar.seguradas += 1
                andador.parar_aqui(0.0)
            fim = max(fim, agora + TETO_BASE_DO_NO)
        else:
            if segurando is not None:
                placar.segurado += agora - segurando
                segurando = None
            if clicado_em is None or (agora - max(clicado_em, mexeu_em) > TETO_SEM_ANDAR):
                escala = 1.0 if d < ALCANCE_DO_CLIQUE else CLIQUE_NA_DIRECAO / d
                andador._clicar_no_minimapa(round((no[0] - eu[0]) * escala),
                                            round((eu[1] - no[1]) * escala))
                andador.resetar_o_cursor()
                clicado_em, placar.cliques = time.monotonic(), placar.cliques + 1
        ctx.tick(PASSO_DA_CORRIDA)
    return False


def voltar(andador, nos: list[tuple[int, int]], chegou: Callable[[], bool]) -> int:
    """Resgate: os `nos` de trás para a frente sem parar, até `chegou()`.

    Usuário, 10/12/2026: *"para voltar buscar ela no inicio a conta conta01 deveria
    ir mais rapido e nao parando em cada waypoint"*. A escolta fica desligada na
    volta: a fraca revivida está longe e a escolta seguraria a líder parada.
    Devolve o índice onde parou; -1 = passou do começo da rota sem achar.
    """
    segurar, andador.segurar = getattr(andador, "segurar", None), None
    placar, i = _Placar(), len(nos) - 1
    try:
        while i >= 0 and not chegou() and not andador._morto():
            if not _ate_o_no(andador, nos[i], ANTECIPACAO, placar):
                andador.andar_ate_o_no(nos[i], TOLERANCIA_DA_RESERVA, TETO_BASE_DO_NO)
            i -= 1
    finally:
        andador.segurar = segurar
    return i
