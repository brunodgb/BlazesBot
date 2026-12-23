"""A MONTAGEM DO DAMAGE: liga as peças do jogo ao laço (`laco.Damage`).

Mesma divisão da Fada livre: o laço não conhece `BotContext` nem supervisor.
`sup` é o `AccountSupervisor`, `ctx` o `BotContext` da conta (o laço roda DENTRO
do `_operate`, que já tem os dois).

QUEDA É QUEDA COMO QUALQUER OUTRA: `ctx.tick` levanta `Disconnected` pelo
watchdog e a exceção SOBE até o laço de sessão, que reloga e devolve a conta
para esta mesma função (regra base de todo ecossistema, `AGENTS.md`).
"""
from __future__ import annotations

import logging
import math
import time

import win32gui

from ...core import lista_de_entidades
from ...core.caixas_do_reviver import (
    ok_da_caixa_de_reviver,
    ok_da_saddle,
    ok_do_convite_da_fada,
)
from ...core.coords import coords_for_window
from ...core.identidade import CLASSES_SEM_MANA
from ...core.pocas_do_chao import RAIO_DA_ARENA, Rastro
from ...core.rotas_do_lure import CHEFES_DO_LURE
from ...core.target_hybrid import esperar_o_alvo_trocar
from ...core.vision import capture_window
from .. import retorno_ao_spot
from ..context import Disconnected, FarmDesligado, StopRequested
from . import laco, lure

NOME_DA_FUNCAO = "damage"
# Respiro quando a conta não consegue nem começar (sem memória legível).
PASSO_ENTRE_TENTATIVAS = 2.5
# Morto: de quanto em quanto tempo procura a caixa (Jackstraw/Ok, ou Fada/Saddle).
# A mesma cadência do convite no `CicloDaMorte` (`morte.CADENCIA_DO_CONVITE`).
CADENCIA_DO_REVIVER = 0.5
# Morto com o chefe parado (soltando o AoE) na arena: quanto, no máximo, segura
# o reviver até ele andar. A parada longa do Flower Aroma dura 11,3 a 13,4 s
# (15 ciclos, 06/12/2026, `docs/REGRAS-DO-JOGO.md`); o usuário pediu esperar
# "até ele começar a se mexer". O teto só cobre o chefe parado de vez (reset).
TETO_DO_ATRASO_DO_REVIVER = 30.0
# DR Lure: quanto a tentativa de montar segura a conta (o padrão do Navigator é 12 s).
TETO_DE_MONTAR = 3.0
# Revivido, quantos TABs no máximo para achar o alvo de antes (o chefe está perto).
TENTATIVAS_DE_REMIRAR = 6


def _continua(sup) -> bool:
    return (not sup.stop_event.is_set()
            and sup.config.funcao_ativa_da_conta(sup.account) == NOME_DA_FUNCAO
            and bool(win32gui.IsWindow(sup.hwnd)))


def operar(sup, ctx, anunciado: str | None) -> str | None:
    """Um giro do `_operate` com o Damage ligado. Devolve o `anunciado` novo."""
    if (not ctx.memory.critical_ok()
            or sup.config.funcao_ativa_da_conta(sup.account) != NOME_DA_FUNCAO):
        ctx.tick(PASSO_ENTRE_TENTATIVAS)
        return anunciado
    if anunciado != NOME_DA_FUNCAO:
        sup._status("Damage: bato no que está na mira")
    rodar(sup, ctx)
    return NOME_DA_FUNCAO


_avisados: set[str] = set()


def _seguro(fn, padrao=None):
    try:
        return fn()
    except (Disconnected, StopRequested, FarmDesligado):
        raise                    # queda e parada sobem ao laço de sessão
    except Exception:
        nome = getattr(fn, "__qualname__", repr(fn))
        if nome not in _avisados:   # uma vez por leitura: falha calada esconde o cadáver
            _avisados.add(nome)
            logging.getLogger(__name__).warning("DAMAGE: leitura %s falhou.", nome,
                                                exc_info=True)
        return padrao


class _Chefe:
    """O último alvo atacável que esteve na mira, e o rastro dele.

    NÃO zera com a mira vazia (achado da revisão, 06/12/2026): morrer numa volta
    sem mira desligava o atraso do reviver. Quem sumiu da lista não atrasa nada.
    """

    def __init__(self) -> None:
        self.id = 0
        self.rastro = Rastro()


def _ler(memoria, chefe: _Chefe) -> laco.Leitura:
    """O alvo atacável na mira, a minha posição e a lista, numa leitura só.

    O rastro do chefe vê ele em TODA volta: na hora da morte já se sabe se ele
    estava parado (sem histórico, a 1ª leitura do morto diria "andando").
    """
    entidades = _seguro(lambda: lista_de_entidades.ler(memoria), []) or []
    eu = _seguro(memoria.position)
    ident = _seguro(memoria.id_do_alvo) or 0
    alvo = next((e for e in entidades if e.id == ident), None) if ident else None
    if alvo is not None:
        # Jogador na mira NÃO se ataca (aliado em área de PK vira agressão).
        atacavel = not alvo.jogador and (alvo.hp_pct is None or alvo.hp_pct > 0)
        alvo_pos = (alvo.x, alvo.y)
        if atacavel and alvo.nome in CHEFES_DO_LURE:
            chefe.id = alvo.id     # só os chefes do AoE parado (revisão de 06/12/2026)
    else:
        quadro = _seguro(memoria.alvo_atual) if ident else None   # só mob passa aqui
        atacavel, alvo_pos = quadro is not None and (quadro.get("pct") or 0) > 0, None
    visto = next((e for e in entidades if e.id == chefe.id), None) if chefe.id else None
    if visto is not None:
        chefe.rastro.ver((visto.x, visto.y))
    return laco.Leitura(ident if atacavel else 0, alvo_pos, eu, entidades)


def _chefe_parado(memoria, chefe: _Chefe) -> bool:
    """O `chefe` está na arena comigo e parado (soltando o AoE)?"""
    if not chefe.id:
        return False
    entidades = _seguro(lambda: lista_de_entidades.ler(memoria), []) or []
    alvo = next((e for e in entidades if e.id == chefe.id), None)
    if alvo is None:
        return False
    eu = _seguro(memoria.position)
    if eu is not None and math.dist(eu, (alvo.x, alvo.y)) > RAIO_DA_ARENA:
        return False
    return chefe.rastro.ver((alvo.x, alvo.y)).soltando_aoe


def _reviver(sup, ctx, continuar, direto: bool, chefe: _Chefe | None) -> bool:
    """Até ficar de pé. Direto: Jackstraw, senão o Ok. Senão: só Fada ou Saddle.

    `chefe` (o alvo de antes; None = não vigiar): enquanto ele está parado, soltando o
    AoE, o reviver espera ele andar -- reviver ao lado dele parado é morrer de
    novo (usuário, 06/12/2026). Teto: `TETO_DO_ATRASO_DO_REVIVER` por morte.
    """
    memoria, log = ctx.memory, ctx.log
    reserva = coords_for_window(sup.hwnd).revive_ok if direto else None
    atraso_desde = None
    while continuar():
        vida = _seguro(memoria.vida_pct)
        if vida is not None and vida > 0:
            log.info("DAMAGE: de pé de novo.")
            return True
        # O rastro vê o chefe em TODA volta: a parada se mede entre leituras.
        if chefe is not None and _chefe_parado(memoria, chefe):
            if atraso_desde is None:
                atraso_desde = time.monotonic()
                log.info("DAMAGE: o chefe está parado (AoE); revivo quando ele andar.")
            if time.monotonic() - atraso_desde < TETO_DO_ATRASO_DO_REVIVER:
                ctx.tick(laco.PASSO_SEM_ALVO)
                continue
        if direto:
            # Só o 1º clique pode ir às cegas (sem captura): clique esquerdo em
            # personagem de pé anda (`morte.CicloDaMorte._reviver_sozinho`).
            ponto = ok_da_caixa_de_reviver(sup.hwnd, reserva, log, ctx=ctx,
                                           aceitar_saddle=False)
            reserva = None
        else:
            ponto = ok_do_convite_da_fada(sup.hwnd, log)
            if ponto is None:
                quadro = capture_window(sup.hwnd)
                ponto = ok_da_saddle(quadro) if quadro is not None else None
        if ponto is not None:
            ctx.wait_if_paused()
            ctx.input.left_click(ponto[0], ponto[1])
        ctx.tick(CADENCIA_DO_REVIVER)
    return False


def _remirar(sup, ctx, continuar, alvo: int) -> None:
    """Desmonta (a morte revive montada) e volta a mirar o `alvo` pelo TAB."""
    memoria, log = ctx.memory, ctx.log
    if _seguro(memoria.is_mounted, False):
        from ..navegacao import Navigator

        Navigator(ctx).ensure_dismounted(timeout=6.0)
    if not alvo or _seguro(memoria.id_do_alvo) == alvo:
        return
    teclas = sup.account.settings.keys
    for _ in range(TENTATIVAS_DE_REMIRAR):
        if not continuar():
            return
        antes = _seguro(memoria.id_do_alvo) or 0
        ctx.press(teclas.next_target)
        novo = esperar_o_alvo_trocar(lambda: _seguro(memoria.id_do_alvo), antes,
                                     dormir=ctx.tick, continuar=continuar)
        if novo == alvo:
            log.info("DAMAGE: mirei de novo o alvo de antes.")
            return
    log.warning("DAMAGE: não achei o alvo de antes em %d TABs; bato no que ficou na mira.",
                TENTATIVAS_DE_REMIRAR)


def _montar(ctx) -> None:
    """Monta (o DR Lure gira montado: dentro de cave anda-se sempre montado)."""
    from ..navegacao import Navigator

    if not Navigator(ctx).ensure_mounted(timeout=TETO_DE_MONTAR):
        ctx.log.warning("DAMAGE: DR Lure — não consegui montar (tecla da montaria?).")


def rodar(sup, ctx) -> None:
    """Roda o Damage (ou o DR Lure) até a função ser desligada, a conta parar ou cair."""
    memoria, teclas, log = ctx.memory, sup.account.settings.keys, ctx.log

    def continuar() -> bool:
        return _continua(sup)

    chefe = _Chefe()    # o último alvo, visto em toda volta (atraso do reviver)

    def dormir(segundos: float) -> bool:
        ctx.tick(segundos)
        return continuar()

    def fugir(destino) -> None:
        # Um passo pelo minimapa e o laço relê: enquanto a poça estiver perto,
        # a volta seguinte clica de novo (o caminho do jogo não anda em cave).
        if not retorno_ao_spot.passo_pelo_minimapa(ctx, destino):
            log.warning("DAMAGE: sem a minha posição; não saí da skill do chão.")
        ctx.tick(laco.PASSO_SEM_ALVO)

    pecas = laco.Pecas(
        log=log,
        config=lambda: sup.account.settings.damage,
        vida_pct=lambda: _seguro(memoria.vida_pct),
        mana_pct=lambda: _seguro(memoria.mana_pct),
        em_batalha=lambda: _seguro(memoria.in_battle),
        sem_mana=lambda: _seguro(memoria.classe) in CLASSES_SEM_MANA,
        ler=lambda: _ler(memoria, chefe),
        apertar=lambda tecla: ctx.press(tecla),
        ataques_globais=lambda: teclas.attack_skills,
        tecla_aoe=lambda: (teclas.aoe_skill or "").strip(),
        tecla_vida=lambda: (teclas.battle_hp_potion or "").strip(),
        reviver=lambda direto, vigiar: _reviver(sup, ctx, continuar, direto,
                                                chefe if vigiar else None),
        depois_de_reviver=lambda alvo: _remirar(sup, ctx, continuar, alvo),
        fugir=fugir,
        continuar=continuar,
        dormir=dormir,
        montado=lambda: _seguro(memoria.is_mounted),
        montar=lambda: _montar(ctx),
        andar=lambda xy: retorno_ao_spot.passo_pelo_minimapa(ctx, xy),
    )
    anterior = ctx.parada_extra
    ctx.parada_extra = continuar    # desligar a função corta a espera e a caminhada
    try:
        # Cada laço devolve quando o "DR Lure" muda; o outro assume na hora.
        while continuar():
            (lure.Lure if pecas.config().lure else laco.Damage)(pecas).rodar()
    except FarmDesligado:
        log.info("DAMAGE: função desligada — volto a ficar online.")
    finally:
        ctx.parada_extra = anterior
    if not win32gui.IsWindow(sup.hwnd):
        raise Disconnected("janela do cliente fechada durante o Damage")
