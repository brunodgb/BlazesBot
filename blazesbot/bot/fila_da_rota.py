"""A FILA NA ROTA DE CAVE: quem vai na frente, e a forte que espera a fraca.

Promovido de `bot/hollow/andador.py` em 29/11/2026 (regra de reuso e promoção do
`AGENTS.md`): o pacote `hollow/` está no teto de linhas e de módulos, e nada
aqui é da Hollow -- são posições lidas da memória de cada conta do grupo
(`CoordenadorDeGrupo.ctx_of`) e esperas com teto. O que NÃO subiu, e por quê:
as marcas (`PROP_*`) e o `na_fila`, que decide quem é fraca e quem anda a rota
da Hollow, continuam no andador -- são regra da Hollow.

DEPENDÊNCIA CRUZADA: quem usa é `hollow/andador.na_fila`. Mexer aqui mexe na fila
da `toHollow`. Também mora aqui, por falta de espaço no `hollow/` (teto de linhas),
uma regra da Hollow: `repuxar_a_limpeza` (líder morta na limpeza, 06/12/2026), que
usa da `HollowRoutine` o `_ponto_da_cave`, `_ha_fada_viva`, `_reviver_na_cave`,
`_vigiar_a_morte`, `_marcar_a_limpeza` e `_resgate`.

Regra da fila (usuário, 28/11/2026): *"sempre as contas fortes [...] e caso
comece a ficar para trás, ela espera a conta fraca"*. Na ida pela rota, desde
10/12/2026, quem segura o passo é a escolta de 4 u da corrida
(`bot/corrida_na_rota.escolta`), lida a cada passo e sem parar no nó; aqui ficam
as posições, a passagem da fraca antes da limpeza e o resgate.
Posição pela memória da outra conta, não pela lista de entidades, que o F12 da
largada esvazia.
"""
from __future__ import annotations

import time

from ..core.rota import distancia
from . import fada_na_cave
from .context import BotContext
from .coordenador_de_grupo import CoordenadorDeGrupo
from .morte import morte_confirmada

# A forte do resgate para quando a fraca passa disto, e "perto" da fraca morta é
# isto. Era 25; em 30/11/2026 a fraca chegou a 34 m e caiu a 31-34% de vida em duas
# runs seguidas. Na ida pela rota vale a escolta de 4 u (`corrida_na_rota`).
FRACA_LONGE_DEMAIS = 15
# Teto de cada espera, por nó: conta travada ou morta não prende a outra. NÃO medido.
TETO_DA_FILA = 30.0
PASSO_DA_FILA = 0.1
# A forte, no nó antes da limpeza, espera a fraca passar e chegar ao ponto seguro.
# NÃO medidos: o teto cobre ~3 nós a pé; "chegou" é a tolerância da rota (7 u).
TETO_DA_PASSAGEM_DA_FRACA = 45.0
PERTO_DO_PONTO_SEGURO = 7


def hp_de(ctx: BotContext) -> int | None:
    try:
        return ctx.memory.hp()
    except Exception:   # cliente da outra conta fechou
        return None


def posicoes(nomes: list[str]) -> dict[str, tuple[int, int]]:
    """A posição de cada conta viva (pela memória dela). Morta ou sem leitura fica de fora."""
    vivas = {}
    for nome in nomes:
        outro = CoordenadorDeGrupo.ctx_of(nome)
        if outro is None or morte_confirmada(lambda o=outro: hp_de(o)):
            continue
        pos = outro.memory.position()
        if pos is not None:
            vivas[nome] = pos
    return vivas


def deixar_as_fracas_passarem(ctx: BotContext, fracas: list[str],
                              seguro: tuple[int, int]) -> None:
    """A forte para no nó antes da limpeza até toda fraca viva chegar ao ponto seguro.

    Usuário, 05/12/2026: a forte fica um pouco parada no waypoint anterior ao da
    limpeza, deixa as fracas passarem, e só então vai matar os mobs. Sem fraca no
    time, não espera nada.
    """
    if not fracas:
        return
    fim = time.monotonic() + TETO_DA_PASSAGEM_DA_FRACA
    ctx.log.info("Hollow: deixo a conta fraca [%s] passar antes da limpeza.", ", ".join(fracas))
    while ctx.memory.hp() != 0:
        faltam = [n for n, p in posicoes(fracas).items()
                  if distancia(p, seguro) > PERTO_DO_PONTO_SEGURO]
        if not faltam:
            return
        if time.monotonic() >= fim:
            ctx.log.warning("Hollow: esperei %.0f s a conta fraca [%s] passar e sigo para a limpeza.",
                            TETO_DA_PASSAGEM_DA_FRACA, ", ".join(faltam))
            return
        ctx.tick(PASSO_DA_FILA)


def esperar_as_fracas(ctx: BotContext, fracas: list[str]) -> None:
    """A forte para enquanto alguma fraca viva está além de `FRACA_LONGE_DEMAIS`."""
    if not fracas:
        return
    fim, avisei = time.monotonic() + TETO_DA_FILA, False
    while True:
        eu = ctx.memory.position()
        if ctx.memory.hp() == 0 or eu is None:
            return
        longe = {n: distancia(p, eu) for n, p in posicoes(fracas).items()
                 if distancia(p, eu) > FRACA_LONGE_DEMAIS}
        if not longe:
            return
        if time.monotonic() >= fim:
            ctx.log.warning("Hollow: esperei %.0f s a conta fraca [%s] e sigo.",
                            TETO_DA_FILA, ", ".join(longe))
            return
        if not avisei:
            ctx.log.info("Hollow: esperando a conta fraca [%s] (a %.0f m).",
                         ", ".join(longe), max(longe.values()))
            avisei = True
        ctx.tick(PASSO_DA_FILA)


# ============================================================================
# O RESGATE DA CONTA FRACA (usuário, 29/11/2026)
# ============================================================================
# *"o ideal é apertar o jackstraw e a conta forte fazer o caminho inverso e ir lá
# buscar a fada para ela chegar novamente no lugar"*. Só a FRACA é resgatada (a
# forte faz o caminho sozinha). Quando: com a líder andando a rota (montada), na
# hora; parada na área de luta, depois da limpeza e antes do chefe.
#
# O PROTOCOLO é a marca `PROP_RESGATE` da líder: "" = resgate possível; o login da
# fraca = "estou indo te buscar, revive"; "-" = janela fechada (o chefe vem aí).
# A fraca morta espera a marca com o nome dela e revive pela ordem de sempre
# (Fada, Saddle, Jackstraw, "Ok" -- `_reviver_na_cave` da rotina). Revivida, FICA
# PARADA onde reviveu (a entrada, 1507,-1479) até a líder chegar: a líder volta a
# rota inteira até ela, e só juntas refazem a rota (usuário, 04/12/2026: sozinha, a
# fraca morreu de novo duas vezes no caminho). Sem a marca até o teto, ou com "-",
# segue o morto de hoje.
#
# A VOLTA É PELOS NÓS DA ROTA AO CONTRÁRIO, com o clique relativo à posição atual
# (`andar_ate_o_no`): os cliques gravados só valem na ida. Medido no mapa: os 12
# nós da `toHollow` são de minimapa, a no máximo 60 u um do outro.
#
# NA CAVE ANDA-SE SEMPRE MONTADO (usuário, 29/11/2026): a pé, só da limpeza ao chefe.
#
# A ROTINA (duck-typed, a `HollowRoutine`) dá: `ctx`, `equipe`, `_e_lider`,
# `_lider`, `cfg.conta_fraca`, `combat.montar`, `andador.andar_ate_o_no`, `_reviver_na_cave`,
# `_morri_em` e `_resgate()` -> (nós da rota, fracas do grupo, entrada da cave).

RESGATAR_A_FRACA = True
PROP_RESGATE = "resgate"
JANELA_FECHADA = "-"
# "juntas:<fraca>" = a líder chegou onde a fraca revivida espera: as duas saem.
JUNTAS = "juntas:"
# Teto da líder esperando a fraca reviver, e da fraca esperando a líder chamar.
# Decisão de projeto, não medida: o reviver só é permitido depois de uma contagem
# e o jogo revive sozinho em ~5 min (`hollow/fluxo.TETO_DE_REVIVER_SOZINHO`).
TETO_DO_RESGATE = 360.0
PASSO_DO_RESGATE = 0.5
# Cada nó da volta: a tolerância e o teto da ida (`hollow/andador`, 5 u e ~20 s).
# Montar que falhou (o jogo cancela a montaria sozinho; andar destrava) prende a rota
# até ~60 s: os próximos nós seguem sem tentar. NÃO medido.
NOS_SEM_TENTAR_MONTAR = 5
TOLERANCIA_NA_VOLTA = 5
TETO_POR_NO_NA_VOLTA = 20.0
# Cada perna do resgate em trechos abaixo do alcance do clique de minimapa (61 u,
# `andador_de_cave.ALCANCE_DO_MINIMAPA`), com o teto de dois nós. NÃO medidos.
PASSO_ATE_O_PONTO = 50
TETO_ATE_O_PONTO = 40.0
# A líder morta na limpeza puxa os mobs de novo no máximo isto por run; depois, o
# morto de sempre. NÃO medido: damage fraco demais ou Fada sem mana girariam sem fim.
REPUXADAS_POR_RUN = 2


def _morta(nome: str) -> bool:
    outro = CoordenadorDeGrupo.ctx_of(nome)
    return outro is not None and morte_confirmada(lambda: hp_de(outro))


def _perto(ctx: BotContext, nome: str) -> bool:
    eu, pos = ctx.memory.position(), posicoes([nome]).get(nome)
    return eu is not None and pos is not None and distancia(eu, pos) <= FRACA_LONGE_DEMAIS


def _ir_ate(rotina, ponto: tuple[int, int]) -> bool:
    """Líder: até `ponto` em trechos de `PASSO_ATE_O_PONTO` (o clique de minimapa só
    alcança 61 u, e da entrada (1507, -1479) ao 1º nó (1444, -1480) são 63 u)."""
    ctx = rotina.ctx
    fim = time.monotonic() + TETO_ATE_O_PONTO
    while time.monotonic() < fim:
        eu = ctx.memory.position()
        if eu is None or ctx.memory.hp() == 0:
            return False
        d = distancia(eu, ponto)
        if d <= TOLERANCIA_NA_VOLTA:
            return True
        k = min(1.0, PASSO_ATE_O_PONTO / d)
        alvo = (round(eu[0] + (ponto[0] - eu[0]) * k), round(eu[1] + (ponto[1] - eu[1]) * k))
        if not rotina.andador.andar_ate_o_no(alvo, TOLERANCIA_NA_VOLTA, TETO_POR_NO_NA_VOLTA):
            ctx.tick(PASSO_DO_RESGATE)
    return False


def _esperar_a_lider_chegar(rotina) -> None:
    """Fraca revivida: PARADA onde reviveu até a líder marcar `JUNTAS` (usuário, 04/12/2026).

    A marca, e não a posição, decide: a líder pisa na entrada e já sai andando, e
    uma leitura a cada 0,5 s podia perder a passagem (revisão, 05/12/2026).
    """
    ctx, lider = rotina.ctx, rotina._lider
    eu = (ctx.account.login or "").lower()
    ctx.log.info("Resgate: revivi em %s; fico parada até a líder [%s] chegar.",
                 ctx.memory.position(), lider)
    fim = time.monotonic() + TETO_DO_RESGATE
    while (marca := CoordenadorDeGrupo.prop_of(lider, PROP_RESGATE)) == eu:
        if ctx.memory.hp() == 0:
            return
        if time.monotonic() >= fim:
            ctx.log.warning("Resgate: a líder não chegou em %.0f s; sigo a rota sozinha.",
                            TETO_DO_RESGATE)
            return
        ctx.tick(PASSO_DO_RESGATE)
    if marca == JUNTAS + eu:
        ctx.log.info("Resgate: a líder chegou; refazemos a rota juntas.")
    else:
        ctx.log.warning("Resgate: a líder desistiu do resgate; sigo a rota.")


def buscar_a_fraca(rotina, ate: int | None = None) -> None:
    """Líder: fraca morta -> pede o reviver e vai buscá-la pela rota ao contrário.

    `ate` = o nó em que a líder está indo (na rota); `None` = no fim (depois da
    limpeza). Volta até ela (revivida no lugar) ou, sem achá-la na rota, até a
    coordenada EXATA da entrada, onde o "Ok" revive (usuário, 04/12/2026); marca
    `JUNTAS` e anda de novo até ali, esperando-a a cada nó.
    """
    if not RESGATAR_A_FRACA or not rotina._e_lider:
        return
    ctx = rotina.ctx
    if CoordenadorDeGrupo.prop_of(ctx.account.login, PROP_RESGATE) == JANELA_FECHADA:
        return
    nos, fracas, entrada = rotina._resgate()
    morta = next((f for f in fracas if _morta(f)), None)
    if morta is None:
        return
    ate = len(nos) if ate is None else ate
    ctx.log.warning("Resgate: a conta fraca [%s] morreu; peço o reviver e vou buscá-la.",
                    morta)
    rotina.equipe.set_prop(PROP_RESGATE, morta.lower())
    try:
        fim = time.monotonic() + TETO_DO_RESGATE
        while _morta(morta):
            if time.monotonic() >= fim:
                ctx.log.warning("Resgate: [%s] não reviveu em %.0f s; sigo sem ela.",
                                morta, TETO_DO_RESGATE)
                return
            ctx.tick(PASSO_DO_RESGATE)
        rotina.combat.montar()   # na cave anda-se SEMPRE montado (usuário, 29/11/2026)
        # import aqui: a corrida importa este módulo
        from . import corrida_na_rota
        i = corrida_na_rota.voltar(rotina.andador, nos[:ate], lambda: _perto(ctx, morta))
        if not _perto(ctx, morta):   # não estava na rota: está na entrada
            ctx.log.info("Resgate: vou até a entrada %s buscar [%s].", entrada, morta)
            _ir_ate(rotina, entrada)
            i = -1
        rotina.equipe.set_prop(PROP_RESGATE, JUNTAS + morta.lower())
        esperar_as_fracas(ctx, [morta])
        for j in range(i + 1, ate):
            esperar_as_fracas(ctx, [morta])
            _ir_ate(rotina, nos[j])
        ctx.log.info("Resgate: [%s] de volta comigo.", morta)
    finally:
        rotina.equipe.set_prop(PROP_RESGATE, "")


def na_rota(rotina, antes_do_no):
    """O `antes_do_no` da rota com o resgate na frente (líder montada, na hora) e a
    Fada que desce e cura quem precisa (`fada_na_cave`, usuário, 10/12/2026).

    Antes de cada nó, quem está a pé monta (usuário, 10/12/2026: *"nenhum
    personagem pode andar sem montaria ate chegar no waypoint de limpeza"*); em
    combate o jogo não deixa montar, e a corrida não espera o combate acabar."""
    # A Fada no ponto seguro da limpeza se cura (`andador.na_fila` chama; usuário, 10/12/2026).
    rotina.andador.no_seguro = lambda parar: fada_na_cave.curar_no_seguro(rotina, parar)
    pular = [0]   # nós sem tentar montar depois de uma tentativa que falhou

    def antes(no: int) -> None:
        buscar_a_fraca(rotina, no)
        if pular[0]:
            pular[0] -= 1
        elif not rotina.ctx.memory.is_mounted() and not rotina.combat.montar(
                desistir_em_combate=True):
            pular[0] = NOS_SEM_TENTAR_MONTAR
        fada_na_cave.curar_quem_precisa(rotina, no)
        antes_do_no(no)
    return antes


def depois_da_limpeza(rotina) -> None:
    """Líder, parada na área de luta: o último resgate, e a janela fecha."""
    if not rotina._e_lider:
        return
    try:
        buscar_a_fraca(rotina)
    finally:
        rotina.equipe.set_prop(PROP_RESGATE, JANELA_FECHADA)


def esperar_o_resgate(rotina) -> bool:
    """Fraca morta: espera a líder vir buscar e revive. `True` = de pé, refaz a rota."""
    if not RESGATAR_A_FRACA or rotina._e_lider or not rotina.cfg.conta_fraca:
        return False
    ctx, lider = rotina.ctx, rotina._lider
    eu = (ctx.account.login or "").lower()
    ctx.log.warning("Resgate: morri; espero a líder vir me buscar.")
    fim = time.monotonic() + TETO_DO_RESGATE
    while (marca := CoordenadorDeGrupo.prop_of(lider, PROP_RESGATE)) != eu:
        if marca == JANELA_FECHADA or time.monotonic() >= fim:
            ctx.log.info("Resgate: a líder não vem; sigo como morto.")
            return False
        ctx.tick(PASSO_DO_RESGATE)
    rotina._morri_em = time.monotonic()   # o teto do reviver conta daqui
    rotina._reviver_na_cave(esperar_a_fada=True, as_cegas=False)
    rotina.combat.montar()   # revivida na entrada: refaz a rota montada
    _esperar_a_lider_chegar(rotina)
    return True


def repuxar_a_limpeza(rotina, andar):
    """Líder morta na limpeza, antes de soltar a Fada: o caminho que puxa os mobs de novo.

    Usuário, 06/12/2026: com um damage só, a morte dele reseta os mobs perto do
    chefe; *"a fada revive, a conta forte vai até o waypoint anterior e volta para o
    waypoint de limpeza, aí continua normalmente"*. Antes, revivida, ela ia direto
    ao chefe com os mobs de pé e fechava a run sem matá-lo (conta01, 21:58).
    `_ponto_da_cave == 0` = a Fada ainda está no laço de cura, que é onde ela revive.
    Devolve `None` quando não é o caso (segue o morto de sempre, `_morto_ate_o_fim`).
    """
    if not (rotina._e_lider and rotina._ponto_da_cave == 0 and rotina._ha_fada_viva()):
        return None
    ctx = rotina.ctx
    ctx.log.warning("Hollow: morri na limpeza; espero a Fada reviver e puxo os mobs de novo.")
    rotina._morri_em = time.monotonic()   # o teto do reviver conta daqui
    rotina._vigiar_a_morte()   # o Histórico de Mortes, como no `_morreu_no_ssc`
    rotina._reviver_na_cave(esperar_a_fada=True, as_cegas=False)
    rotina._vigiar_a_morte()   # de pé: destrava o histórico para a próxima morte
    # "0": a Fada fraca para de curar até o fim da nova limpeza; quem ela cura com o
    # aggro puxa os mobs para ela (usuário, 06/12/2026). O `_cave` grava o "1".
    rotina._marcar_a_limpeza(False)
    nos = rotina._resgate()[0]

    def puxar() -> bool:
        rotina.combat.montar()   # na cave anda-se SEMPRE montado (usuário, 29/11/2026)
        if rotina.andador.andar_ate_o_no(nos[-2], TOLERANCIA_NA_VOLTA, TETO_POR_NO_NA_VOLTA):
            ctx.log.info("Hollow: no nó anterior %s; volto ao da limpeza.", nos[-2])
            return rotina.andador.andar_ate_o_no(nos[-1], TOLERANCIA_NA_VOLTA,
                                                 TETO_POR_NO_NA_VOLTA)
        # Fora do alcance do minimapa (revivida no começo da cave pelo "Ok" comum).
        ctx.log.info("Hollow: longe da limpeza; refaço a rota inteira.")
        return andar()
    return puxar


def rota_e_cave(rotina, andar, cave, morte: type[BaseException]) -> None:
    """A rota e a cave da run; a fraca resgatada refaz as duas (`morte` = a da cave);
    a líder morta na limpeza puxa os mobs de novo e refaz a cave (`repuxar_a_limpeza`)."""
    if rotina._e_lider:
        rotina.equipe.set_prop(PROP_RESGATE, "")
    caminho, repuxadas = andar, 0
    while True:
        na_cave = False
        try:
            if not caminho():
                rotina.ctx.log.info("Travei no caminho.")
            na_cave = True
            cave()
            return
        except morte:
            caminho = andar
            if esperar_o_resgate(rotina):
                continue
            puxar = (repuxar_a_limpeza(rotina, andar)
                     if na_cave and repuxadas < REPUXADAS_POR_RUN else None)
            if puxar is None:
                if repuxadas:   # a Fada fraca não fica sem curar pelo "0" da repuxada
                    rotina._marcar_a_limpeza(True)
                raise
            caminho, repuxadas = puxar, repuxadas + 1
