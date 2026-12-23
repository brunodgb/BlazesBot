"""A COORDENADA FIXA DO APP -- quando ela vira a base da trava. 16/10/2026.

Pedido do usuário: *"sem a coordenada fixa, funciona como hoje; com a
coordenada fixa ela se torna a coordenada padrão daquele personagem ou do time
caso seja o líder -- o líder sempre manda"*. As regras, todas dele:

    SÓ COM "Travar posição"  -- quem chama já conferiu `app.travar_posicao`
    LÍDER OU SOLO            -- o membro de um time usa a âncora do líder, e a
                                fixa dele só vale quando ele joga SOZINHO
    PELA DISTÂNCIA, NÃO PELO LUGAR (17/10/2026, revendo a regra do mesmo
                                mapa): o nome do lugar oscila no caminho, e
                                outra região perto também se alcança. Até
                                `LIMIAR_PARA_IR` começa direto; até
                                `DISTANCIA_MAXIMA_PARA_IR` vai ao spot pelo mapa
                                grande ANTES da macro; acima, o APP desta conta
                                NÃO começa (*"aproxime-se ou apague a
                                coordenada fixa"*). O lugar fica só gravado.

Quem a escolhe é a tela (`web_posicao_fixa.py`); aqui só se decide se ela vale
neste arranque. A âncora do líder continua saindo da base, então o time inteiro
recebe a fixa do líder pelo caminho de sempre (`time_do_app.publicar_a_ancora`).
"""
from __future__ import annotations

import math

import win32gui

from . import emprestimo

# 35 é o limite do minimapa da volta (`retorno_ao_spot.LIMIAR_DO_MINIMAPA`);
# 1000 é número de TESTE do usuário (17/10/2026), a decidir pelo uso.
LIMIAR_PARA_IR = 35
DISTANCIA_MAXIMA_PARA_IR = 1000
# A volta mais longa medida: 532 u com travessia em 108,5 s (25,7 s de varredura).
TETO_DA_IDA_NO_ARRANQUE = 300.0

# O TIME ANTES DA VIAGEM (usuário, 07/11/2026): *"ao começar, a primeira coisa
# o leader montar o team, antes mesmo de voltar ao lugar"*. Ao vivo (23:01-23:07):
# as 5 contas viajavam SOZINHAS pelo auto-path (líder chegou com 54%, um membro
# com 40%), e só no spot o líder convidava; os membros esperavam até 64 s PARADOS
# apanhando, e uma morreu. Ligado, o arranque só ANOTA o destino
# (`sup._spot_depois_do_time`) e `ir_depois_do_time` viaja depois de o time
# estar montado. False = viaja no arranque, como antes.
TIME_ANTES_DA_VIAGEM = True


def app_continua(sup, app) -> bool:
    """O APP desta conta ainda deve rodar? Desligar pela tela vale NA HORA.

    DEPENDÊNCIA CRUZADA: o `continuar` do executor da macro
    (`supervisor._rodar_modo_app`) e a ida ao spot do arranque (`ir_ao_spot`,
    21/10/2026: desligado no meio da ida, o mapa seguia clicando por 20 s)."""
    return (
        not sup.stop_event.is_set()
        # O freio da morte vence até a convocação do líder.
        and not sup._freio_da_morte
        # Ou a caixa desta conta, OU a convocação do líder. É isto que faz o
        # seguidor parar quando o líder desliga o modo APP.
        and (app.enabled or sup._lider_do_time() is not None)
        # Janela fechada: parar de mandar tecla para um destino que não existe
        # mais. Quem decide reabrir o cliente é o laço de vida.
        and bool(win32gui.IsWindow(sup.hwnd))
    )


def tem_posicao_fixa(app) -> bool:
    return app._posicao_fixa_x is not None and app._posicao_fixa_y is not None


def aplicar_no_arranque(sup, app, memoria, log) -> bool:
    """Põe a coordenada fixa como base. `False` = não vale agora (fotografa a atual)."""
    if not tem_posicao_fixa(app):
        return False
    # O RELOGIN NÃO É ARRANQUE (mesma trava da foto, `capturar_a_base_do_app`):
    # a decisão do arranque fica -- reavaliar aqui deixaria uma fixa recusada
    # por outro mapa voltar a valer quando o lugar não lê depois da queda.
    if sup._base_do_app_capturada:
        return True
    if sup._dono_da_macro().login != sup.account.login:
        log.info("Trava de posição: sou membro do time -- a minha coordenada "
                 "fixa só vale sozinho; a base vem do líder.")
        return False
    app._base_pos_x, app._base_pos_y = app._posicao_fixa_x, app._posicao_fixa_y
    sup.config.save()
    sup._base_do_app_capturada = True
    log.info("Trava de posição: base = coordenada fixa (%s, %s).",
             app._posicao_fixa_x, app._posicao_fixa_y)
    # A ÂNCORA SAI ANTES DA VIAGEM (18/10/2026): os membros esperam por ela só
    # `ESPERA_PELA_RESPOSTA` (4 s), e a ida do líder leva dezenas de segundos —
    # publicada depois, eles desistiam e ficavam onde estavam.
    from .time_do_app import publicar_a_ancora

    publicar_a_ancora(sup, (app._posicao_fixa_x, app._posicao_fixa_y))
    ir_ao_spot_ou_anotar(sup, (app._posicao_fixa_x, app._posicao_fixa_y), log)
    return True


def ir_ao_spot_ou_anotar(sup, alvo, log) -> None:
    """Com `TIME_ANTES_DA_VIAGEM`, só anota o destino; senão viaja já."""
    if TIME_ANTES_DA_VIAGEM:
        sup._spot_depois_do_time = alvo
        log.info("Spot %s anotado: viajo depois de o time estar montado.", alvo)
    else:
        ir_ao_spot(sup, alvo, log)


def ir_depois_do_time(sup, log) -> None:
    """A viagem anotada no arranque, agora que o time foi montado."""
    alvo = getattr(sup, "_spot_depois_do_time", None)
    sup._spot_depois_do_time = None
    if alvo is not None:
        ir_ao_spot(sup, alvo, log)


def ir_ao_spot(sup, alvo, log, continuar=None) -> None:
    """Longe do spot no arranque: vai até ele, ou PARA o APP desta conta.

    DEPENDÊNCIA CRUZADA (18/10/2026, usuário: *"é muito importante que todos
    voltem para o spot"*): o líder (spot fixo, aqui), os membros de dano (âncora
    do líder, `supervisor._rodar_modo_app`) e a Fada (`fada_montagem`) passam
    por esta mesma porta, com o mesmo limite e a mesma recusa. `continuar`: a
    pergunta "ainda devo ir?"; padrão a da macro (`app_continua`), a Fada passa
    a do laço dela."""
    from . import retorno_ao_spot

    if continuar is None:
        def continuar() -> bool:
            return app_continua(sup, sup.account.settings.app)
    from .context import BotContext
    from .navegacao import Navigator

    ctx = BotContext(config=sup.config, account=sup.account, pid=sup.pid,
                     hwnd=sup.hwnd, stop_event=sup.stop_event,
                     pause_event=sup.pause_event)
    ctx.parada_extra = continuar          # parada imediata, 08/11/2026
    try:
        chegou = _ir(sup, ctx, alvo, log, retorno_ao_spot, Navigator, continuar)
        # VOLTANDO DA HOLLOW longe demais: espera o Devolver e tenta de novo.
        while emprestimo.esperar_o_devolver(sup, log):
            chegou = _ir(sup, ctx, alvo, log, retorno_ao_spot, Navigator, continuar)
        if chegou:      # posição lida e no spot: os damage voltam a atacar
            emprestimo.chegou(sup.account.login, log)
    finally:
        ctx.close()


def _ir(sup, ctx, alvo, log, retorno_ao_spot, Navigator, continuar) -> bool:
    """`True` = está no spot (posição lida perto, ou a ida terminou)."""
    try:
        atual = ctx.memory.position()
    except Exception:
        atual = None
    if not atual:
        return False
    distancia = math.dist(atual, alvo)
    if distancia <= LIMIAR_PARA_IR:
        return True
    if distancia > DISTANCIA_MAXIMA_PARA_IR:
        emprestimo.marcar_se_longe(sup.config, sup.account.login)
        sup._motivo_do_freio = emprestimo.motivo_longe(sup) or (
            f"longe do spot ({distancia:.0f} unidades, limite "
            f"{DISTANCIA_MAXIMA_PARA_IR}): aproxime-se do spot (em time, o do "
            "líder) ou apague a coordenada fixa, e Inicie de novo.")
        log.error("Trava de posição: %s", sup._motivo_do_freio)
        sup._freio_da_morte = True          # o mesmo freio: online e PARADA
        return False
    log.info("Trava de posição: estou a %.0f unidades do spot %s — vou até ele "
             "antes da macro.", distancia, alvo)
    try:
        retorno_ao_spot.voltar(ctx, alvo, log, TETO_DA_IDA_NO_ARRANQUE, continuar)
        if not continuar():
            log.info("Trava de posição: APP desligado durante a ida — ida cancelada.")
            return False
        Navigator(ctx, exigir_montaria=False).ensure_dismounted(permitir_em_batalha=True)
        return True
    except Exception as exc:
        log.warning("Trava de posição: a ida ao spot falhou (%s) — a coleira segue.", exc)
        return False
