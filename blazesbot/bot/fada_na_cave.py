"""A FADA NA ENTRADA DA CAVE: desce da montaria e cura quem precisa.

Usuário, 10/12/2026 (Passo 3): ao entrar na cave, a Fada ficava montada ou
parada com alguém do time apanhando logo na entrada. Regra: assim que entra, ela
olha a vida de todo o time (e a dela); quem estiver abaixo do limite, ela DESCE
da montaria, cura até o time estabilizar e volta a montar (na cave anda-se
sempre montado, usuário, 29/11/2026).

QUANDO OLHA: antes de cada nó da rota da cave (`fila_da_rota.na_rota`). No nó 0,
a entrada, o limite é o HP seguro da conta (o mesmo do descanso de antes da
run); andando, é `VIDA_PARA_DESCER_NA_ROTA`, para não parar o time por um
arranhão. Com 58 nós na toHollow, a olhada é a cada ~1 s de corrida.

A vida das outras contas vem da memória delas (`CoordenadorDeGrupo.ctx_of`); sem
leitura, a conta não entra na conta ("não sei" não para ninguém). A cura em si é
a de sempre da Fada do Hollow (`combate._curar_os_membros`: clica o retrato e
cura até 98%), mais a dela própria.

DEPENDÊNCIA CRUZADA: quem usa é `fila_da_rota.na_rota` (a rota da Hollow). A
rotina entra duck-typed: `ctx`, `cfg.hollow_safe_hp`, `equipe`, `combat`
(`e_fada`, `desmontar`, `montar`, `conferir`, `_curar_os_membros`, `clicar_em_mim`,
`_apertar`, `hp`). O que NÃO subiu: quem é Fada e a tecla de cura (da conta).
"""
from __future__ import annotations

import time

from ..core.lista_de_entidades import Entidade, ler
from ..core.rota import distancia
from .coordenador_de_grupo import CoordenadorDeGrupo
from .fada_montagem import ALCANCE_DA_CURA
from .fada_perto_do_aliado import contas_por_nick

# Interruptor (usuário, 10/12/2026): "nao deveria nunca curar no caminho". Ao vivo,
# a Fada desceu no nó 46 com 48% e morreu em 4 s; revivida, curou na entrada, foi a
# pé atrás da líder e morreu de novo. A cura de antes da run
# (`combate.curar_e_esperar_o_time`) já cobre a entrada.
CURAR_NA_ROTA = False
# Andando pela rota, a Fada só desce com alguém abaixo disto. NÃO medido.
VIDA_PARA_DESCER_NA_ROTA = 80
# A Fada cura até a vida de todos passar disto (o `VIDA_ATE_CURAR` do combate).
VIDA_CURADA = 98
VIDA_CHEIA = 100
# Teto da cura de uma parada: Fada sem mana ou aliado fora de alcance não prende a
# rota. NÃO medido.
TETO_DA_CURA_NA_ROTA = 45.0
PASSO_DA_CURA_NA_ROTA = 0.3
# Passo entre dois toques da cura em si mesma (a `ESPERA_DA_TECLA` do combate).
PASSO_DA_CURA_EM_MIM = 0.1
# Teto da cura em si mesma até a vida cheia. NÃO medido.
TETO_DA_CURA_EM_MIM = 15.0
# Passado esse teto sem encher, por quanto tempo os aliados vêm antes dela. NÃO medido.
TETO_DA_VEZ_DOS_ALIADOS = 5.0
# O campo da config da cave com a barra em que a Fada passa na frente (só a CWC tem).
BARRA_DA_PROPRIA_VIDA = "fairy_self_heal_below_hp"
# Fada híbrida no chefe: teto da cura de UM personagem até a vida cheia. Aliado que
# a cura não enche (fora de alcance, sem mana) não tira a Fada da luta. 15 s a
# pedido do usuário (12/12/2026; eram 10). NÃO medido.
TETO_DA_CURA_NO_CHEFE = 15.0
# Do clique no retrato até a mira estar nele: pergunta a cada passo, até o teto (o
# combate esperava 0,3 s cegos, `combate.ESPERA_DO_RETRATO_DO_MEMBRO`). NÃO medido.
TETO_DA_MIRA_NO_RETRATO = 0.5
PASSO_DA_MIRA_NO_RETRATO = 0.05
# Retrato que não pegou: a Fada esquece esse aliado por este tempo e segue atacando,
# em vez de soltar e remirar o chefe a cada volta. NÃO medido.
TETO_DO_ESQUECIMENTO_DO_ALIADO = 5.0
# Crítico = abaixo desta fração da barra "começar a curar" (usuário, 12/12/2026: com a
# barra em 50%, quem cai a 25% passa na frente de todos).
FRACAO_DO_CRITICO = 0.5


def _vida(ctx) -> float | None:
    try:
        return ctx.memory.vida_pct()
    except Exception:   # cliente da outra conta fechou
        return None


def feridos(rotina, limite: float) -> dict[str, int]:
    """Quem do time (ela inclusive) está vivo e abaixo de `limite`% de vida."""
    contas = {rotina.ctx.account.login: rotina.ctx}
    for nome in rotina.equipe.others():
        outro = CoordenadorDeGrupo.ctx_of(nome)
        if outro is not None:
            contas[nome] = outro
    saida = {}
    for nome, ctx in contas.items():
        vida = _vida(ctx)
        if vida is not None and 0 < vida < limite:
            saida[nome] = round(vida)
    return saida


def _dar_a_vez_aos_aliados(combat) -> None:
    """Venceu o teto da cura em si sem encher: os aliados vêm antes por um tempo. Só
    na cave com a barra; no Hollow ela segue sem essa pausa."""
    if hasattr(combat.cfg, BARRA_DA_PROPRIA_VIDA):
        combat._vez_dos_aliados_ate = time.monotonic() + TETO_DA_VEZ_DOS_ALIADOS


def _e_a_vez_dos_aliados(combat) -> bool:
    return time.monotonic() < getattr(combat, "_vez_dos_aliados_ate", 0.0)


def curar_a_mim(combat, cura: str, parar=lambda: False) -> bool:
    """Fada abaixo de `VIDA_CURADA`: mira em si e cura até a vida CHEIA, antes de
    voltar ao time (usuário, 20/12/2026: a klmjm quase morreu curando os outros).
    True = curou. Teto: sem mana a Fada não fica presa em si.

    Cave com a barra `fairy_self_heal_below_hp` (CWC, usuário, 22/12/2026): ela só
    passa na frente dos aliados abaixo da barra; acima dela, cura-se quando ninguém à
    vista precisa. Sem a barra (Hollow), nada muda.

    DEPENDÊNCIA CRUZADA: chamada por `curar_quem_precisa` (Hollow na rota) e por
    `luta_de_cave.curar_como_fada`/`_curar_os_membros` (Hollow e CWC).
    """
    vida = combat.hp()   # uma leitura só: sem a barra, abaixo de VIDA_CURADA é sempre "primeiro eu"
    if not cura or not 0 < vida < VIDA_CURADA or parar():
        return False
    barra = getattr(combat.cfg, BARRA_DA_PROPRIA_VIDA, None)
    primeiro_eu = barra is None or (not _e_a_vez_dos_aliados(combat) and (
        vida < barra or combat.falta_vida_para_reviver(vida)))
    if not primeiro_eu and combat.aliado_ferido():
        return False
    combat.clicar_em_mim()
    fim = time.monotonic() + TETO_DA_CURA_EM_MIM
    while 0 < combat.hp() < VIDA_CHEIA and not parar():
        if time.monotonic() >= fim:
            _dar_a_vez_aos_aliados(combat)
            break
        if not primeiro_eu and combat.aliado_ferido():
            break
        combat.conferir()
        combat._apertar(cura, PASSO_DA_CURA_EM_MIM)
    return True


def curar_quem_precisa(rotina, no: int) -> bool:
    """Fada: alguém abaixo do limite -> desce, cura e monta de novo. `True` = curou."""
    combat, ctx = rotina.combat, rotina.ctx
    if not CURAR_NA_ROTA or not combat.e_fada:
        return False
    limite = rotina.cfg.hollow_safe_hp if no == 0 else VIDA_PARA_DESCER_NA_ROTA
    ruins = feridos(rotina, limite)
    if not ruins:
        return False
    onde = "na entrada da cave" if no == 0 else f"no nó {no + 1} da rota"
    ctx.log.info("Fada: %s, vida baixa em %s (limite %s%%); desço da montaria e curo.",
                 onde, ", ".join(f"{n} {v}%" for n, v in ruins.items()), limite)
    combat.desmontar()
    cura = (ctx.settings.keys.heal_skill or "").strip()
    inicio = time.monotonic()
    while ruins and time.monotonic() - inicio < TETO_DA_CURA_NA_ROTA:
        combat.conferir()
        combat._curar_os_membros(rotina.equipe, cura)
        curar_a_mim(combat, cura)
        ruins = feridos(rotina, VIDA_CURADA if no == 0 else limite)
        if ruins:
            ctx.tick(PASSO_DA_CURA_NA_ROTA)
    if ruins:
        ctx.log.warning("Fada: curei %.0f s e ainda falta [%s]; sigo a rota.",
                        time.monotonic() - inicio, ", ".join(ruins))
    else:
        ctx.log.info("Fada: time curado em %.1f s; monto e sigo.", time.monotonic() - inicio)
    combat.montar()
    return True


def curar_no_seguro(rotina, parar) -> None:
    """Fada fraca parada no ponto seguro da limpeza sem a vida cheia: desce e se cura.

    Usuário, 10/12/2026: *"quando a fada nao estiver com a vida cheia e chegar no
    waypoint dela, ela pode descer da montaria e começar a se curar"*. Para quando a
    vida enche, a líder marca o fim da limpeza (`parar`) ou o teto vence. Não monta de
    novo: do ponto seguro ao chefe se vai a pé.
    """
    combat, ctx = rotina.combat, rotina.ctx
    cura = (ctx.settings.keys.heal_skill or "").strip()
    if not (combat.e_fada and cura) or combat.hp() >= VIDA_CHEIA or parar():
        return
    ctx.log.info("Fada: no ponto seguro com %s%% de vida; desço da montaria e me curo.", combat.hp())
    combat.desmontar()
    combat.clicar_em_mim()
    fim = time.monotonic() + TETO_DA_CURA_NA_ROTA
    while 0 < combat.hp() < VIDA_CHEIA and not parar() and time.monotonic() < fim:
        combat.conferir()
        combat._apertar(cura, PASSO_DA_CURA_EM_MIM)


# -- a Fada híbrida no chefe (usuário, 12/12/2026) ------------------------------
#
# *"a fada vai começar atacando e quando algum aliado ficar com a vida abaixo do que
# foi configurado a fada cura aquele personagem até ficar com 100% de vida e pode
# voltar a atacar"*. Opção `fairy_hybrid` da Hollow, barra
# `fairy_hybrid_heal_below_hp`. Ela luta como a Fada de dano (ponto de luta, sem a
# marca de curandeira, sai do chefe pela morte dele); só a cura no meio é dela.
# DEPENDÊNCIA CRUZADA: quem chama é `luta_de_cave.matar_chefe`, a cada volta do
# laço. O `combat` entra duck-typed (`ctx`, `cfg`, `e_fada`, `hp`, `conferir`,
# `_apertar`, `_companheiros`, `_jogador`, `_id_do_alvo`, `clicar_em_mim`,
# `clicar_no_membro`, `soltar_alvo`); guarda `_hibrida_falhou` nele.


def _quem_vejo(combat) -> tuple[Entidade | None, dict[str, Entidade]]:
    """(eu, jogadores por nick em minúsculas) numa leitura só da lista de entidades."""
    lista = ler(combat.ctx.memory)
    eu = next((e for e in lista if e.eu), None)
    return eu, {e.nome.lower(): e for e in lista if e.jogador and not e.eu}


def _abaixo_da_barra(combat, grupo: CoordenadorDeGrupo, barra: int) -> list[tuple[int, str, int]]:
    """(slot, nick, vida) de quem está vivo e abaixo da barra; slot 0 = a própria Fada.

    Só entra quem está ao alcance da cura (`ALCANCE_DA_CURA`, medido): mais longe,
    a cura do jogo anda até o aliado e pode levar a Fada para o AoE do chefe. A vida
    vem da memória da conta do aliado e, de outro PC, da lista de entidades. Sem
    leitura não entra; quem a cura não pegou há pouco também não (`_falhou`).
    """
    saida = []
    vida_eu = combat.hp()
    if (0 < vida_eu < getattr(combat.cfg, BARRA_DA_PROPRIA_VIDA, barra)
            and not _e_a_vez_dos_aliados(combat)):
        saida.append((0, _meu_nick(combat), vida_eu))
    eu, perto = _quem_vejo(combat)
    if eu is None:
        return saida
    por_nick = contas_por_nick(grupo)
    falhou = _falhou(combat)
    agora = time.monotonic()
    for slot, nick, _ in combat._companheiros():
        entidade = perto.get(nick.lower())
        if (entidade is None or falhou.get(nick, 0) > agora
                or distancia((eu.x, eu.y), (entidade.x, entidade.y)) > ALCANCE_DA_CURA):
            continue
        outro = por_nick.get(nick.lower())
        vida = _vida(outro) if outro is not None else None
        if vida is None:
            vida = entidade.hp_pct
        if vida is not None and 0 < vida < barra:
            saida.append((slot, nick, round(vida)))
    # Ela primeiro (Fada morta não cura ninguém), depois o mais ferido.
    return sorted(saida, key=lambda alvo: (alvo[0] != 0, alvo[2]))


def _falhou(combat) -> dict[str, float]:
    """nick -> até quando a Fada não tenta de novo (o retrato não pegou)."""
    if not hasattr(combat, "_hibrida_falhou"):
        combat._hibrida_falhou = {}
    return combat._hibrida_falhou


def _mirar(combat, slot: int, nick: str) -> int | None:
    """Clica o retrato e devolve o id de quem ficou na mira, se for ele mesmo."""
    if slot == 0:
        combat.clicar_em_mim()
        eu, _ = _quem_vejo(combat)
        mira = None if eu is None else eu.id
    else:
        combat.clicar_no_membro(slot, 0)
        entidade = _quem_vejo(combat)[1].get(nick.lower())
        mira = None if entidade is None else entidade.id
    if mira is None:
        return None
    fim = time.monotonic() + TETO_DA_MIRA_NO_RETRATO
    while combat._id_do_alvo() != mira and time.monotonic() < fim:
        combat.ctx.tick(PASSO_DA_MIRA_NO_RETRATO)
    return mira if combat._id_do_alvo() == mira else None


def _motivo_para_largar(combat, grupo: CoordenadorDeGrupo, barra: int, critico: float,
                        slot: int, vida: int | None, vezes: dict[str, int]) -> tuple[str, int] | None:
    """Curando um aliado, quem passa na frente dele: (nick, vida) ou `None`.

    1. Ela mesma abaixo da barra: Fada viva vem antes de tudo (usuário, 12/12/2026).
    2. Outro aliado crítico (abaixo de `critico`) enquanto este não é.
    A cura dela mesma nunca é largada. Aliado só passa na frente se ainda tem vez
    nesta parada (`_tem_vez`); ela, sempre (ver `_tem_vez`).
    """
    if slot == 0:
        return None
    eu = combat.hp()
    if (0 < eu < getattr(combat.cfg, BARRA_DA_PROPRIA_VIDA, barra)
            and not _e_a_vez_dos_aliados(combat) and _tem_vez(vezes, 0, _meu_nick(combat))):
        return (_meu_nick(combat), eu)
    if vida is not None and vida < critico:
        return None
    return next(((n, v) for s, n, v in _abaixo_da_barra(combat, grupo, critico)
                 if s and s != slot and _tem_vez(vezes, s, n)), None)


def _meu_nick(combat) -> str:
    return combat.ctx.char_name or "eu"


def _tem_vez(vezes: dict[str, int], slot: int, nick: str) -> bool:
    """Aliado: uma vez por parada. Ela: sempre, enquanto estiver abaixo da barra.

    13/12/2026: com duas vezes, a Fada gastou as duas se curando (28% -> 43% -> 53%),
    caiu a 3% curando a líder sem poder largar a cura, voltou a atacar e morreu, e o
    time caiu atrás. A parada sem fim só acontece se ela não sair de baixo da barra,
    e aí parar de se curar é morrer.
    """
    return slot == 0 or vezes.get(nick, 0) < 1


def _encher(combat, grupo: CoordenadorDeGrupo, slot: int, nick: str, cura: str,
            barra: int, critico: float,
            vezes: dict[str, int]) -> tuple[int | None, tuple[str, int] | None]:
    """Cura UM personagem até a vida cheia ou o teto: (última vida lida, quem passou
    na frente). Sem a mira nele (o retrato não pegou), não aperta a cura: ela sairia
    no chefe."""
    mira = _mirar(combat, slot, nick)
    if mira is None:
        _falhou(combat)[nick] = time.monotonic() + TETO_DO_ESQUECIMENTO_DO_ALIADO
        return None, None

    def ler_vida():
        if slot == 0:
            return combat.hp()
        agora = combat._jogador(nick)
        return None if agora is None else agora.hp_pct

    fim = time.monotonic() + TETO_DA_CURA_NO_CHEFE
    vida = ler_vida()
    while vida is not None and 0 < vida < VIDA_CHEIA and time.monotonic() < fim:
        if combat._id_do_alvo() != mira:
            break
        na_frente = _motivo_para_largar(combat, grupo, barra, critico, slot, vida, vezes)
        if na_frente is not None:
            return vida, na_frente
        combat.conferir()
        combat._apertar(cura, PASSO_DA_CURA_EM_MIM)
        vida = ler_vida()
    if slot == 0 and vida is not None and vida < VIDA_CHEIA and time.monotonic() >= fim:
        _dar_a_vez_aos_aliados(combat)
    return vida, None


def _chefe_vivo(combat, nome: str) -> bool:
    """O chefe aparece vivo? Lista vazia é leitura que falhou (`ler` devolve `[]`):
    "não sei" = vivo, para a cura nunca virar um "o Hollow morreu" falso."""
    lista = ler(combat.ctx.memory)
    if not lista:
        return True
    return any(e.nome.lower() == nome.lower() and (e.hp_pct is None or e.hp_pct > 0)
               for e in lista)


def _proximo(combat, grupo: CoordenadorDeGrupo, barra: int, vezes: dict[str, int],
             largados: set[str]) -> tuple[int, str, int] | None:
    """O primeiro da fila (ela, depois o mais ferido) que ainda tem vez nesta parada;
    sem ninguém abaixo da barra, quem foi largado no meio volta até encher."""
    for limite, so in ((barra, None), (VIDA_CHEIA, largados)):
        alvo = next(((s, n, v) for s, n, v in _abaixo_da_barra(combat, grupo, limite)
                     if _tem_vez(vezes, s, n) and (so is None or n in so)), None)
        if alvo is not None:
            return alvo
    return None


def com_kite(combat) -> bool:
    """Kite no chefe: a opção da conta ou a Fada híbrida, sempre.

    Ela ataca de longe; sem o kite andou até o chefe e apanhou de perto (usuário,
    13/12/2026). DEPENDÊNCIA CRUZADA: `hollow/routine._cave` (ponto de largada) e
    `luta_de_cave.matar_chefe` (`formacao.kite`) leem daqui, não de `kite_mode`.
    """
    cfg = combat.cfg
    return cfg.kite_mode or (combat.e_fada and cfg.fairy_hybrid and not cfg.fairy_heal_only)


def curar_no_chefe(combat, grupo: CoordenadorDeGrupo | None, nome: str) -> bool:
    """Fada híbrida: alguém abaixo da barra -> para de atacar e cura um por vez até encher.

    A fila é ela primeiro, depois o mais ferido, e é relida a cada cura: quem caiu
    no meio entra. Crítico (abaixo de `FRACAO_DO_CRITICO` da barra) passa na frente
    de quem está sendo curado; ela abaixo da barra também (usuário, 12/12/2026).
    Cada aliado tem uma vez por parada (largado no meio não gasta a vez); ela, quantas
    precisar (`_tem_vez`). Quem ainda precisar entra na próxima volta do chefe.

    `True` = a mira saiu do chefe e ele segue vivo (ou não sei): quem chama mira o
    chefe de novo. Chefe sumido da lista: `False`, e o laço do chefe dá o veredito.
    """
    cfg, ctx = combat.cfg, combat.ctx
    cura = (ctx.settings.keys.heal_skill or "").strip()
    if (grupo is None or not cfg.fairy_hybrid or cfg.fairy_heal_only or not cura
            or not combat.e_fada):
        return False
    barra = cfg.fairy_hybrid_heal_below_hp
    critico = barra * FRACAO_DO_CRITICO
    chefe = combat._id_do_alvo()
    vezes: dict[str, int] = {}
    largados: set[str] = set()
    while (alvo := _proximo(combat, grupo, barra, vezes, largados)) is not None:
        slot, nick, vida = alvo
        vezes[nick] = vezes.get(nick, 0) + 1
        largados.discard(nick)
        if slot and vida < critico:
            ctx.log.info("Fada híbrida: [%s] crítico com %s%% de vida (abaixo de %s%%); "
                         "passa na frente.", nick, vida, round(critico))
        else:
            ctx.log.info("Fada híbrida: [%s] com %s%% de vida (barra %s%%); paro de atacar "
                         "e curo.", nick, vida, barra)
        depois, na_frente = _encher(combat, grupo, slot, nick, cura, barra, critico, vezes)
        ctx.log.info("Fada híbrida: [%s] %s%% -> %s%%.", nick, vida,
                     "?" if depois is None else round(depois))
        if na_frente is not None:
            vezes[nick] -= 1   # largado no meio: volta à fila, atrás de quem passou na frente
            largados.add(nick)
            ctx.log.info("Fada híbrida: largo a cura de [%s]: [%s] com %s%% passa na frente.",
                         nick, na_frente[0], round(na_frente[1]))
    if not vezes or (chefe and combat._id_do_alvo() == chefe):
        return False   # ninguém na fila, ou nenhum retrato pegou: a mira nunca saiu do chefe
    combat.soltar_alvo()
    vivo = _chefe_vivo(combat, nome)
    if vivo:
        ctx.log.info("Fada híbrida: volto a atacar o chefe.")
    else:
        ctx.log.info("Fada híbrida: o chefe não aparece mais vivo; não miro de novo.")
    return vivo
