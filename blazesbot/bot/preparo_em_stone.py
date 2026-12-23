"""A volta a Stone City e o preparo lá, antes de uma cave.

Guild Token ou Return Charm (`bot/retorno_a_cidade`), descanso, montaria, venda se
a bolsa estiver cheia e reposição do Return Charm gasto.

DEPENDÊNCIA CRUZADA: nasceu em `bot/hollow/conversa.py` e subiu em 15/12/2026 para a
CWC usar. Quem usa: `bot/hollow/conversa.preparo_em_stone` (que passa o Rich Man e o
ponto da compra do Hollow) e `bot/cwc/viagem.py`. Mexer aqui mexe nos dois.
`descansar`, `montar` e `limpar` chegam como funções: são do combate.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from types import SimpleNamespace

from ..core.bolsa_pela_memoria import quantos_na_bolsa, vagas_na_bolsa
from ..core.lugares import ALCANCE_DO_RICH_MAN, POSICAO_DO_RICH_MAN
from ..core.rota import Ponto, distancia
from . import caminho_do_jogo, retorno_a_cidade, venda_pela_memoria
from .andador_de_cave import (
    TETO_PELO_CAMINHO_DO_JOGO,
    Andador,
    AtalhoDeCharmErrado,
    ErroDeCave,
)
from .context import BotContext
from .conversa_com_npc import NOME_DO_RETURN_CHARM, AcaoDeNpc, Loja
from .navegacao import Navigator

# Casas livres exigidas antes de sair de Stone (usuário, 30/11/2026).
MINIMO_DE_VAGAS = 5


def voltar_a_stone(ctx: BotContext, nav: Navigator, limpar: Callable[[], object]) -> bool:
    """Volta a Stone City: Guild Token primeiro, Return Charm de reserva.

    É o `bot/retorno_a_cidade.voltar` da BC e da HH (especificação do Hollow,
    21/11/2026), que desmonta, confere Stone City depois de cada uso e conta as
    pedras gastas. Devolve se gastou Return Charm: aí o Rich Man repõe. Pedra
    gasta sem chegar é atalho errado ou estoque zerado: o Hollow para.
    """
    limpar()    # em combate o item de retorno não funciona
    janela = SimpleNamespace(ctx=ctx, nav=nav, _guild_token_usado_em=0.0, _pedras_gastas=0)
    if retorno_a_cidade.voltar(janela):
        return janela._pedras_gastas > 0
    if janela._pedras_gastas:
        raise AtalhoDeCharmErrado(
            "usei o Return Charm e não cheguei a Stone City (atalho errado ou sem estoque).")
    raise ErroDeCave("não cheguei a Stone City pelo Guild Token.")


def preparo_em_stone(ctx: BotContext, andador: Andador, loja: Loja, nav: Navigator,
                     quem: str, compra: AcaoDeNpc, ponto_do_rich: Ponto,
                     descansar: Callable[[], object], montar: Callable[[], object],
                     voltar: Callable[[], bool], repor: bool) -> bool:
    """`CaveKit.StonePrep` com as peças da BC e da HH (especificação, 21/11/2026).

    Fora de Stone City, `voltar` (Guild Token, depois Return Charm). Já em Stone
    City nenhum item de retorno. Descansa, monta e só vai ao Rich Man se o Return
    Charm foi gasto (`repor`): o FaustoBot ia sempre, porque as rotas gravadas
    saem de perto dele, e o personagem ia ao Rich sem precisar (usuário,
    22/11/2026); agora a 1ª rota vai direto pelo caminho do jogo
    (`Andador.ir_direto_ao_fim`). Devolve se ainda falta repor.
    Não vende e não anda até a Transport Fay: o FaustoBot também não, aqui.
    """
    if not caminho_do_jogo.em_stone_city(ctx):    # a caixa errava a oeste (Laurel)
        repor = voltar() or repor
    descansar()
    montar()
    _abrir_vagas(ctx, andador, nav, quem, compra.npc, ponto_do_rich)
    # SÓ REPÕE O QUE GASTOU (usuário, 28/11/2026: "o return charm só deve ser
    # comprado se for usado um Return Charm"). A regra de 23/11 repunha também
    # com a bolsa vazia, e a conta02, que voltou pelo Guild Token, comprou
    # mesmo assim. A bolsa fica só no log.
    # E SÓ SE NÃO TEM NENHUM (usuário, 29/11/2026: *"a conta tem que ter pelo
    # menos 1 return charm [...] mas é só se realmente não tem nenhum"*): bolsa
    # lida pela memória com ZERO também compra. "Não sei" (`None`) não compra.
    estoque = quantos_na_bolsa(ctx, NOME_DO_RETURN_CHARM)
    if estoque is not None:
        ctx.log.info("Return Charm na bolsa: %s%s", estoque, " (gastei uma: repondo)" if repor
                     else " (nenhum: comprando 1)" if estoque == 0 else "")
    repor = repor or estoque == 0
    if repor:
        _ate_o_rich(ctx, andador, nav, compra.npc, ponto_do_rich)
        # Ao alcance do Rich, o diálogo abre pela memória dali, sem a rota
        # `richMan` (usuário, 21/11/2026). A rota fica para a reserva por clique
        # na cena 3D, que precisa do ponto exato.
        distancia_ao_rich = _distancia_ao_rich(ctx)
        perto = distancia_ao_rich is not None and distancia_ao_rich <= ALCANCE_DO_RICH_MAN
        ctx.log.info("Return Charm: a %s u do Rich Man%s",
                     "?" if distancia_ao_rich is None else f"{distancia_ao_rich:.1f}",
                     ", compro daqui, sem a rota richMan" if perto else "; vou pela rota richMan")
        if not perto:
            andador.andar("richMan")
        repor = not loja.comprar_return_charm(compra)
        if repor and perto:
            andador.andar("richMan")
            repor = not loja.comprar_return_charm(compra)
    return repor


def _abrir_vagas(ctx: BotContext, andador: Andador, nav: Navigator, quem: str,
                 rich: str, ponto_do_rich: Ponto) -> None:
    """Menos de `MINIMO_DE_VAGAS` casas livres: vende no Rich Man como a BC, com o
    slot inicial da BC (`bc.vendor`), pela memória. "Não sei" (`None`) não vende."""
    vagas = vagas_na_bolsa(ctx)
    ctx.log.info("Casas livres na bolsa: %s", "?" if vagas is None else vagas)
    if vagas is None or vagas >= MINIMO_DE_VAGAS:
        return
    _ate_o_rich(ctx, andador, nav, rich, ponto_do_rich)
    janela = SimpleNamespace(ctx=ctx, NOME_DO_VENDEDOR=rich,
                             _config_da_venda=lambda: ctx.settings.bc.vendor)
    vendidos = venda_pela_memoria.vender(janela)
    depois = vagas_na_bolsa(ctx)
    nivel = logging.INFO if depois is not None and depois >= MINIMO_DE_VAGAS else logging.WARNING
    ctx.log.log(nivel, "%s: vendi %s no Rich Man; casas livres %s -> %s (mínimo %s)",
                quem, "?" if vendidos is None else vendidos, vagas, depois,
                MINIMO_DE_VAGAS)


def _distancia_ao_rich(ctx: BotContext) -> float | None:
    eu = ctx.memory.position()
    return None if eu is None else distancia(eu, POSICAO_DO_RICH_MAN)


def _ate_o_rich(ctx: BotContext, andador: Andador, nav: Navigator, rich: str,
                ponto_do_rich: Ponto) -> None:
    """Caminho do jogo primeiro, como a venda da BC; Surroundings e o stoneCharm de reserva."""
    desfecho = caminho_do_jogo.andar(ctx, POSICAO_DO_RICH_MAN, teto=TETO_PELO_CAMINHO_DO_JOGO,
                                     perto=ALCANCE_DO_RICH_MAN)
    distancia_ao_rich = _distancia_ao_rich(ctx)
    ctx.log.info("Rich Man pelo caminho do jogo: %s, a %s u", desfecho,
                 "?" if distancia_ao_rich is None else f"{distancia_ao_rich:.1f}")
    if distancia_ao_rich is not None and distancia_ao_rich <= ALCANCE_DO_RICH_MAN:
        return
    if (not nav.travel_via_surroundings(rich, confirmar_nome=rich)
            and not andador.ajustar_ate(ponto_do_rich)):
        raise ErroDeCave("não cheguei ao Rich Man em Stone City.")


__all__ = ["MINIMO_DE_VAGAS", "preparo_em_stone", "voltar_a_stone"]
