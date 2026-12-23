"""O CICLO DA MORTE DO PCP: a peça do APP (`bot/morte.py`), montada para a cave.

=========================================================================
O QUE É REAPROVEITADO, E O QUE É DO PCP
=========================================================================

`CicloDaMorte` já sabe tudo o que o jogo exige de quem morre: avisa o time pelo
mural, espera a Fada (60 s, esticando se ela começar a conjurar), aceita o convite
dela, e senão se revive sozinho (Jackstraw, depois o "Ok" comum), confirmando
pela VIDA que levantou. A Fada do PCP é a mesma `FadaQueSegue`/`FadaDoTime` da HH
e já atende a fila de mortos do mural (filtrada pela equipe), então ninguém
precisa ser recadastrado.

O QUE ESTE MÓDULO PÕE de seu: só a MONTAGEM -- de onde vêm a vida, a briga, a
Fada, os cliques --, e três escolhas do PCP:

  * a Fada só vale se ela está de pé no mural E o morto está DENTRO da cave
    (fora dela, `SEGUNDOS_MORTO_FORA` = 20 s corta antes dos 60 s de espera);
  * NÃO há regeneração sentada nem volta ao ponto aqui (`parar_pct=0`,
    `voltar_ao_ponto` devolve `True`): quem volta ao spot é a própria luta, que
    anda ao centro pelo `Navigator` (monta, se longe) e desce antes de lutar -- é
    o "montar ao reviver" do Raaski; e a cura é a do motor
    (`curar_ao_entrar`), chamada pela rotina;
  * SEM FREIO POR N MORTES (`mapa_pcp.MORTES_SEGUIDAS_PARA_PARAR`): o PCP não
    decide parar a conta por morrer, e a pergunta está em aberto com o usuário.
    O freio SÓ puxa quando o reviver não pega em 3 tentativas no mesmo cadáver.

DEPENDÊNCIA CRUZADA: usa `bot/morte.CicloDaMorte`, `core/caixas_do_reviver` e o
mural -- peças que o APP, o BC e a HH também usam. Aqui só se CHAMA; nada delas
foi alterado, e o convite da Fada subiu para `core/caixas_do_reviver` por causa
deste módulo.
"""
from __future__ import annotations

from collections.abc import Callable

from ...core import vizinhanca
from ...core.caixas_do_reviver import ok_da_caixa_de_reviver, ok_do_convite_da_fada
from .. import mural
from ..context import BotContext
from ..morte import CicloDaMorte
from . import mapa_pcp


def montar(ctx: BotContext, *, fada_do_time: Callable[[], str],
           a_cada_espera: Callable[[], None],
           anotar_no_historico: Callable[[object, object, str], None],
           puxar_o_freio: Callable[[], None]) -> CicloDaMorte:
    """O ciclo da morte desta conta, na cave.

    `fada_do_time`: o login da Fada da equipe ("" = sem Fada). `a_cada_espera`: o
    `_guard` da rotina, que roda a cada passo de espera -- é o que mantém o mural
    da equipe vivo (um líder morto esperando a Fada por um minuto sem publicar
    derruba os membros com "leader gone") e a vigia atenta (morto há 90 s aborta).
    """
    def esperar(segundos: float) -> bool:
        a_cada_espera()
        ctx.tick(segundos)
        return True

    def a_fada() -> str:
        fada = fada_do_time()
        morto_dentro = not mapa_pcp.posicao_esta_fora_do_pcp(ctx.memory.position())
        return fada if fada and morto_dentro and mural.fada_de_pe(fada) else ""

    def clicar_no_convite() -> None:
        ponto = ok_do_convite_da_fada(ctx.hwnd, ctx.log)
        if ponto is not None:
            ctx.click(ponto)

    def clicar_no_ok_da_morte(as_cegas: bool = True) -> None:
        # Jackstraw antes do Ok comum (ordem do usuário); a Saddle é só do APP.
        reserva = ctx.coords.revive_ok if as_cegas else None
        ponto = ok_da_caixa_de_reviver(ctx.hwnd, reserva, ctx.log, ctx=ctx)
        if ponto is not None:
            ctx.click(ponto)

    return CicloDaMorte(
        log=ctx.log,
        meu_login=ctx.account.login,
        mural=mural,
        vida_pct=ctx.memory.vida_pct,
        em_batalha=ctx.memory.in_battle,
        esta_sentado=ctx.memory.is_sitting,
        apertar_sentar=lambda: ctx.press(ctx.settings.keys.sit),
        fada_do_time=a_fada,
        sou_a_fada=lambda: False,
        convite_na_tela=lambda: ok_do_convite_da_fada(ctx.hwnd, ctx.log) is not None,
        clicar_no_convite=clicar_no_convite,
        clicar_no_ok_da_morte=clicar_no_ok_da_morte,
        voltar_ao_ponto=lambda: True,
        onde_estou=ctx.memory.position,
        vizinhanca=lambda: vizinhanca.resumo(ctx.memory),
        parar_pct=lambda: 0.0,
        continuar=lambda: not ctx.stop_event.is_set(),
        dormir=esperar,
        nick=lambda: ctx.char_name or ctx.account.last_char_name,
        puxar_o_freio=puxar_o_freio,
        anotar_no_historico=anotar_no_historico,
        mortes_para_parar=lambda: mapa_pcp.MORTES_SEGUIDAS_PARA_PARAR,
    )


__all__ = ["montar"]
