"""Os nomes de verdade dos bosses da HH, como a MEMÓRIA os devolve.

`mapa_hh.BOSS_1..BOSS_4` são os RÓTULOS do bot em Lua -- comentários do autor
original, nunca conferidos no jogo. Estes aqui foram medidos no log de produção
de 05/09/2026, e fecham a pendência que `docs/decisoes/hh.md` §9 listava desde
01/09 ("os nomes exatos dos 4 bosses").

O porquê medido, com a tabela de mortos por trecho, está em
`docs/decisoes/hh.md` §14.

=========================================================================
ISTO É EVIDÊNCIA POSITIVA, NUNCA PORTÃO
=========================================================================

O motor mede (`combate.py`, "NÃO EXISTE MAIS CONFERÊNCIA DO ALVO POR NOME") que
o nome não pode BARRAR nada: o campo guarda texto em algumas entidades e
ponteiro em outras. Na HH o lixo foi ~2,6% (`'#994199914'`).

Serve para AFIRMAR ("vi o Fa-Yuan cair, o trecho está feito") e não para NEGAR
("não vi, logo não morreu"). Quem consulta precisa de um caminho alternativo --
na rotina ele é o contrato de POSIÇÃO (`ponto_do_boss.py`).
"""
from __future__ import annotations

from ...core.loot_do_boss import cadaveres_dos_bosses
from . import mapa_hh

# Teto da ida até o boss que ficou no lugar dele (24 a 27 u, 22/12/2026).
TETO_DA_BUSCA = 15.0

# Nome do rótulo do Lua -> nomes que a memória devolve naquele ponto.
#
# O PURPLE ENTROU EM 25/10/2026: 20 "ALVO MORREU: Buddhist Monk Purple Moon"
# nos logs de dev, sempre o mesmo texto. Sem ele, todo fim de luta a mais de 15
# unidades do ponto (perseguindo mob) virava "rollback" -- 22 vezes nos logs --
# e o bot voltava ao ponto limpo e esperava 5 s antes de sair da cave.
NOMES_DOS_BOSSES: dict[str, tuple[str, ...]] = {
    mapa_hh.BOSS_1: ("Fa-Yuan",),
    # A "Dupla" do Lua é literalmente DOIS bosses com nome, o que confirma
    # `ALVOS_POR_PONTO[BOSS_2] = 2`.
    mapa_hh.BOSS_2: ("Zaton", "Callet Head Young"),
    # O rótulo do Lua erra o espaço: "Green Robmaster".
    mapa_hh.BOSS_3: ("Green Robe Master",),
    mapa_hh.BOSS_4: ("Buddhist Monk Purple Moon",),
}


def nomes_do_boss(rotulo: str) -> tuple[str, ...]:
    """Os nomes que a memória devolve para o boss deste ponto.

    Tupla vazia = NÃO MEDIDO, e quem chama tem de tratar isso como "não sei",
    nunca como "não é ele".
    """
    return NOMES_DOS_BOSSES.get(rotulo, ())


def medido(rotulo: str) -> bool:
    """Este ponto já teve o nome do boss medido no jogo?"""
    return bool(nomes_do_boss(rotulo))


def resolver_o_silencio(rotina, rotulo: str) -> bool:
    """Ninguém veio atacar no ponto: a tabela do jogo diz por quê.

    Queda ou reinício do bot no meio da luta: o boss vivo volta para o lugar dele
    e não ataca mais. Silêncio lido como "limpo" perdia o boss e o loot do que já
    tinha caído (22/12/2026, Dupla, 3 vezes). True = fui até um boss vivo, volte
    ao ponto e lute; uma busca por trecho. Só cadáver: cata aqui e devolve False.
    """
    ctx, nomes = rotina.ctx, nomes_do_boss(rotulo)
    entidades = ctx.memory.entidades_vivas()
    vivo = next((e for e in entidades if e.get("nome") in nomes and (e.get("hp") or 0) > 0), None)
    if vivo and rotina.fui_buscar != rotulo:
        rotina.fui_buscar = rotulo
        ctx.log.info("HH: ninguém veio atacar, mas %s está vivo em %s, a %.0f u: vou buscar.",
                     vivo["nome"], vivo["pos"], vivo["distancia"])
        # DE COSTAS PELA ROTA, não em reta: há parede entre o ponto e a sala dele
        # (medido na 1ª tentativa: 10 s em reta sem sair do lugar).
        rota = [w.pos for w in mapa_hh.TRECHOS_DOS_BOSSES[rotina.progresso.trecho][1]]
        perto = min(range(len(rota)), key=lambda i: mapa_hh.distancia(rota[i], vivo["pos"]))
        rotina.nav.follow_path(rota[perto:-1][::-1] or rota[-1:], max_seconds=TETO_DA_BUSCA)
        return True
    if cadaveres_dos_bosses(entidades, nomes):
        rotina._catar_o_loot(rotulo)
    return False


__all__ = ["NOMES_DOS_BOSSES", "medido", "nomes_do_boss", "resolver_o_silencio"]
