"""A MONTAGEM DA FADA LIVRE: liga as peças do jogo ao laço (`laco.FadaLivre`).

Mesma divisão da `fada_montagem` do APP: o laço não conhece `BotContext` nem
supervisor; quem sabe abrir a memória, o teclado e o caminho do jogo é este
arquivo. `sup` é o `AccountSupervisor`, `ctx` o `BotContext` da conta (como na
HH, o laço roda DENTRO do `_operate`, que já tem os dois).

QUEDA É QUEDA COMO QUALQUER OUTRA: `ctx.tick` levanta `Disconnected` pelo
watchdog e a exceção SOBE até o laço de sessão, que reloga e devolve a conta
para esta mesma função (regra base de todo ecossistema, `AGENTS.md`).
"""
from __future__ import annotations

import math

import win32gui

from ...core import lista_de_entidades
from ...core.coords import coords_for_window
from ...core.pocas_do_chao import VigiaDasPocas
from ...core.time_pelo_jogo import membros_do_time
from ...core.zones import coord_para_pixel_do_minimapa
from .. import caminho_do_jogo, fada_pet, retorno_ao_spot, zoom_do_minimapa
from ..context import Disconnected, FarmDesligado, StopRequested
from ..fada_montagem import _ciclo_da_morte_da_fada
from . import ding_yin, fuga, laco

NOME_DA_FUNCAO = "fada_livre"
# Respiro quando ela não consegue nem começar: sem ele, uma falha de leitura vira
# laço quente (a conta gira sem dormir, sem curar e sem cair).
PASSO_ENTRE_TENTATIVAS = 2.5


def _continua(sup) -> bool:
    return (not sup.stop_event.is_set()
            and sup.config.funcao_ativa_da_conta(sup.account) == NOME_DA_FUNCAO
            and not sup._freio_da_morte
            and bool(win32gui.IsWindow(sup.hwnd)))


def operar(sup, ctx, anunciado: str | None) -> str | None:
    """Um giro do `_operate` com a Fada livre ligada. Devolve o `anunciado` novo.

    Vem ANTES do modo APP no despacho: o usuário ligou esta função NESTA conta, e
    a convocação de um líder do APP não vale para quem tem função própria. Sem
    memória legível ela espera, como as outras funções.
    """
    # Sem memória legível, ou com a função já trocada (config com duas ligadas
    # antes do normalizador): espera, em vez de girar quente.
    if (not ctx.memory.critical_ok()
            or sup.config.funcao_ativa_da_conta(sup.account) != NOME_DA_FUNCAO):
        ctx.tick(PASSO_ENTRE_TENTATIVAS)
        return anunciado
    if anunciado != NOME_DA_FUNCAO:
        sup._status("Fada livre: curo e revivo o time pelo painel")
    rodar(sup, ctx)
    return NOME_DA_FUNCAO


def rodar(sup, ctx) -> None:
    """Roda a Fada livre até a função ser desligada, a conta parar ou cair."""
    log = ctx.log
    teclas = sup.account.settings.keys
    if not (teclas.heal_skill or "").strip():
        log.warning("FADA livre: falta a tecla da cura (Editar conta > Teclas > "
                    "Magias de Suporte). Sem ela eu não curo ninguém.")
        ctx.tick(PASSO_ENTRE_TENTATIVAS)
        return
    pontos = coords_for_window(sup.hwnd)
    memoria = ctx.memory

    def continuar() -> bool:
        return _continua(sup)

    def dormir(segundos: float) -> bool:
        ctx.tick(segundos)
        return continuar()

    def tecla(nome: str):
        return (lambda: ctx.press(nome)) if (nome or "").strip() else None

    def clicar_no_retrato(slot: int) -> bool:
        ponto = getattr(pontos, f"team_member_{slot + 1}", None)
        if ponto is None:
            return False
        ctx.wait_if_paused()
        ctx.input.left_click(ponto[0], ponto[1])
        return True

    def posicoes() -> dict[str, tuple[int, int]] | None:
        vistos = lista_de_entidades.jogadores(memoria)
        if not vistos:
            return None
        achados = {nick: (e.x, e.y) for nick, e in vistos.items()}
        eu = next((e for e in vistos.values() if e.eu), None)
        if eu is not None:
            achados[""] = (eu.x, eu.y)
        return achados

    vigia_das_pocas = VigiaDasPocas()

    def chefe() -> tuple[str, tuple[int, int], list[tuple[int, int]]] | None:
        """O chefe de AOE de `fuga.ARENAS` (ou o Ding Yin) à vista e vivo (hp desconhecido conta como
        vivo) e as poças do chão. A vigia lê em TODA volta: a 1ª leitura marca os
        objetos do mapa como fixos (contrato de `core/pocas_do_chao`)."""
        entidades = lista_de_entidades.ler(memoria)
        pocas = vigia_das_pocas.ativas(entidades)
        for e in entidades:
            if (e.mob and (fuga.arena_de(e.nome) or ding_yin.e_ele(e.nome))
                    and (e.hp_pct is None or e.hp_pct > 0)):
                return e.nome, (e.x, e.y), pocas
        return None

    def passo_ate(destino: tuple[int, int]) -> bool:
        """UM clique no minimapa rumo a `destino`, sem esperar chegar (o laço relê)."""
        eu = memoria.position()
        if eu is None:
            return False
        zoom_do_minimapa.padronizar(ctx)   # a escala do clique é a do zoom padrão
        ctx.right_click(coord_para_pixel_do_minimapa(eu, destino, ctx.coords.minimap_center),
                        repetir=False, andar=True)
        return True

    navegador = []

    def desmontar() -> None:
        if not navegador:
            from ..navegacao import Navigator

            navegador.append(Navigator(ctx))
        navegador[0].ensure_dismounted(timeout=6.0)

    lugar: list[tuple[int, int] | None] = [None]

    def guardar_lugar(forcar: bool = False) -> None:
        """O lugar onde ela está agora: para onde volta se morrer.

        O MOVIMENTO CONTÍNUO atualiza; um SALTO (o respawn do Jackstraw) não: sem
        isso, uma volta que falhou regravava o ponto de nascimento no lugar da morte.
        """
        cfg = sup.account.settings.fada_livre
        if cfg._posicao_fixa_x is not None and cfg._posicao_fixa_y is not None:
            lugar[0] = (cfg._posicao_fixa_x, cfg._posicao_fixa_y)
            return                   # com coordenada fixa, é para lá que ela volta se morrer
        try:
            pos = memoria.position()
        except Exception:
            return
        if pos and (forcar or lugar[0] is None
                    or math.dist(pos, lugar[0]) <= laco.SALTO_QUE_NAO_E_ANDAR):
            lugar[0] = pos

    def andar_ate(xy, perto, vigiar) -> bool:
        desfecho = caminho_do_jogo.andar(ctx, xy, teto=laco.TETO_DA_CAMINHADA,
                                         perto=perto, vigiar=vigiar)
        if desfecho is None:     # o caminho do jogo não respondeu: o par mapa/minimapa
            chegou = bool(retorno_ao_spot.depois_de_reviver(
                sup, xy, continuar, laco.TETO_DA_CAMINHADA))
        else:
            chegou = desfecho == caminho_do_jogo.CHEGOU
        guardar_lugar(forcar=True)   # andou de propósito: o lugar novo vale
        return chegou

    cuidar_do_pet = fada_pet.montar_o_cuidado_do_pet(
        sup, memoria, ctx.input, log, dormir)
    ciclo = _ciclo_da_morte_da_fada(sup, memoria, ctx.input, lugar, continuar, dormir,
                                    livre=True)

    avisados: set[str] = set()

    def seguro(fn, padrao=None):
        try:
            return fn()
        except (Disconnected, StopRequested, FarmDesligado):
            raise                    # queda e parada sobem ao laço de sessão
        except Exception as erro:
            chave = f"{getattr(fn, '__qualname__', fn)}:{type(erro).__name__}"
            if chave not in avisados:   # a fuga do chefe depende disto: não calar
                avisados.add(chave)
                log.warning("FADA livre: leitura falhou (%s): %r", chave, erro)
            return padrao

    pecas = laco.Pecas(
        log=log,
        config=lambda: sup.account.settings.fada_livre,
        membros=lambda: seguro(lambda: membros_do_time(sup.pid, ctx)),
        minha_vida_pct=lambda: seguro(memoria.vida_pct),
        minha_mana_pct=lambda: seguro(memoria.mana_pct),
        meu_nick=lambda: seguro(memoria.char_name),
        em_batalha=lambda: seguro(memoria.in_battle),
        esta_sentado=lambda: seguro(memoria.is_sitting),
        esta_montada=lambda: bool(seguro(memoria.is_mounted, False)),
        posicoes=lambda: seguro(posicoes),
        clicar_no_retrato=clicar_no_retrato,
        auto_selecionar=lambda: ctx.press(teclas.self_target),
        apertar_cura=lambda: ctx.press(teclas.heal_skill),
        apertar_sentar=lambda: ctx.press(teclas.sit),
        desmontar=desmontar,
        andar_ate=andar_ate,
        continuar=continuar,
        dormir=dormir,
        apertar_cure_spell=tecla(teclas.cure_spell),
        apertar_reviver=tecla(teclas.revive_skill),
        # A tecla é da aba Fada e pode mudar com ela rodando: lida a cada aperto.
        apertar_purple_crystal=lambda: ctx.press(
            sup.account.settings.fada_livre.tecla_purple_crystal),
        cuidar_do_pet=cuidar_do_pet,
        ciclo_da_morte=ciclo,
        guardar_lugar=guardar_lugar,
        chefe=lambda: seguro(chefe),
        passo_ate=lambda xy: bool(seguro(lambda: passo_ate(xy), False)),
        zona=lambda: seguro(lambda: caminho_do_jogo.zona_atual(ctx)),
    )
    if pecas.apertar_reviver is None:
        log.info("FADA livre: sem tecla de reviver configurada — só curo.")
    anterior = ctx.parada_extra
    ctx.parada_extra = continuar    # desligar a função corta a caminhada e a espera
    try:
        laco.FadaLivre(pecas).rodar()
    except FarmDesligado:
        log.info("FADA livre: função desligada — volto a ficar online.")
    finally:
        ctx.parada_extra = anterior
    if not win32gui.IsWindow(sup.hwnd):
        raise Disconnected("janela do cliente fechada durante a Fada livre")
