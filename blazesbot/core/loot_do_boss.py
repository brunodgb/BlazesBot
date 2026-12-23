"""O loot do boss de cave: achar o cadáver pelo nome, ir até ele e catar ali.

DEPENDÊNCIA CRUZADA: nasceu na HH (`bot/hh/`) e subiu em 07/12/2026 para a BC
pegar o drop do último boss do mesmo jeito. Quem usa: `bot/hh/routine`,
`bot/hh/dupla` e `bot/bc/routine`; mexer aqui mexe nas duas caves. `cave` separa
o log e a suspensão do método por conta. A história abaixo é a medição da HH.

=========================================================================
O RELATO E O DEFEITO (Zé, 02/11/2026)
=========================================================================

*"o personagem não pegava os itens do chão"*. Mob comum da HH não dropa; o boss
sim. O loot sai com clique DIREITO no cadáver, e o anel do catador fica em volta
do PERSONAGEM, com raio de 40 px, quando 5 unidades de mundo já são ~300 px
(`bc/vendor.py`). Na HH o boss morre no meio do pacote, e a luta pode acabar a 15
unidades do ponto.

=========================================================================
O QUE O USUÁRIO DISSE DO JOGO (02/11/2026)
=========================================================================

  * O loot do boss fica mais de 30 s: dá para catar depois da luta. A cura vem
    depois do loot porque pode levar até `potions.max_heal_seconds`.
  * Dá para pegar MONTADO: quem andou até o cadáver não desce para clicar. A cura
    desce sozinha, se precisar (`_preparar_para_agir`).
    Desde 15/11/2026 a ida até o cadáver é A PÉ: subir para catar e descer
    logo depois para curar era a ordem errada (relato do usuário).
  * Clique direito em mob VIVO dá um ataque básico nele. A grade para de clicar
    quando isso acontece, mata o que veio e tenta o cadáver mais uma vez.

=========================================================================
A MESMA GEOMETRIA DO RAASKIBOT, SEM A ESCRITA
=========================================================================

O RaaskiBot (`AutoPick`, `RaaskiBot_area_logica_bot.md` §5a) escreve a posição do
cadáver igual à do personagem e clica em grade em volta do centro da tela. Aqui
`write_position` é PROIBIDO e o bot anda de verdade: é o personagem que vai até o
cadáver, e a grade fica igual.

A GRADE NÃO É MEDIDA NESTE CLIENTE: parte da do Raaski (dx -20..+10, dy -50..+70,
com a câmera a 200) e foi alargada porque a parada tem tolerância e a câmera
daqui é outra. Sai no primeiro clique que mostrar o botão, e o log diz qual foi:
a primeira rodada é a medição.

NÃO DERRUBA A RUN e NÃO MEXE NA BC: a BC segue com o anel em volta dos pés, onde o
boss dela cai.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterable

from . import catador, estrategias, loot_pela_memoria
from .client_gate import get_gate

CHAVE_DA_ESTRATEGIA = "loot.pela_memoria"   # + "." + a cave

# Deslocamentos da grade, em pixels de 1024x768 (cena 3D: escala pela altura).
GRADE_DX = range(-40, 41, 20)
GRADE_DY = range(-60, 81, 20)

# A partir de quantas unidades do cadáver o personagem precisa andar. Uma unidade
# cabe na grade; ir até ele custa montar (~2,4 s no log).
DISTANCIA_PARA_ANDAR = 1

# Teto da ida até o cadáver. Só para a run não prender numa ida que não chega.
TETO_DA_IDA = 10.0

# Passadas por cadáver: a segunda só existe se um mob vivo interrompeu a primeira.
PASSADAS_POR_CADAVER = 2


def cadaveres_dos_bosses(entidades: Iterable[dict],
                         nomes: tuple[str, ...]) -> list[dict]:
    """O cadáver mais perto de cada boss de `nomes`, com `hp == 0`.

    `entidades` vem ordenada por distância (`Memory.entidades_vivas`, que apesar
    do nome traz quem está em zero). O nome só AFIRMA: nome ilegível vira
    "não achei", e quem chama cai no clique em volta dos pés.
    """
    achados: dict[str, dict] = {}
    for entidade in entidades:
        nome = entidade.get("nome")
        if nome in nomes and entidade.get("hp") == 0 and nome not in achados:
            achados[nome] = entidade
    return list(achados.values())


def pontos_da_grade(centro: tuple[int, int],
                    escala: float = 1.0) -> list[tuple[int, int]]:
    """A grade em volta de `centro`, do mais perto para o mais longe."""
    deslocamentos = sorted(((dx, dy) for dx in GRADE_DX for dy in GRADE_DY),
                           key=lambda d: math.hypot(*d))
    return [(centro[0] + round(dx * escala), centro[1] + round(dy * escala))
            for dx, dy in deslocamentos]


def sem_mob_vivo_na_mira(memoria) -> bool:
    """Posso seguir com o clique direito? Não, se ele já pegou um mob vivo.

    A mira num mob vivo vem antes da flag de combate, que só sobe com o golpe.
    `None` nas leituras não interrompe: "não sei" não bloqueia.
    """
    if memoria.in_battle() is True:
        return False
    alvo = memoria.alvo_atual()
    return not (alvo and (alvo.get("hp") or 0) > 0)


def catar_os_cadaveres(ctx, nav, nomes: tuple[str, ...], boss_caiu: bool,
                       localizar_botao: Callable[[], tuple[int, int] | None],
                       matar: Callable[[str], bool] | None, cave: str) -> None:
    """Vai a cada cadáver de boss e cata. Sem cadáver achado, cata nos pés se a
    memória viu o boss cair; sem nenhum dos dois, não há o que clicar.

    PELA MEMÓRIA PRIMEIRO (15/11/2026): abre o corpo do boss pelo jogo e pede
    cada item (`core/loot_pela_memoria`), sem clique nem imagem e só nos corpos
    dos bosses. Os cliques abaixo só rodam se a memória não conseguiu.

    `matar=None` (BC): a grade não para por mob nem pela flag de combate -- lá
    não sobra mob depois do boss e a flag demora a baixar.
    """
    comeco = time.monotonic()
    if _catar_pela_memoria(ctx, nomes, comeco, cave):
        return
    cadaveres = cadaveres_dos_bosses(ctx.memory.entidades_vivas(), nomes)
    if not cadaveres and not boss_caiu:
        return
    if not cadaveres:
        ctx.log.info("%s loot: o boss caiu e o cadáver de %s não está na tabela; "
                     "cato em volta dos pés.", cave, ", ".join(nomes))

    # Cadáver nenhum vira uma passada só, sem ir a lugar nenhum.
    for cadaver in cadaveres or [None]:
        nome = cadaver["nome"] if cadaver else "sem cadáver"
        for _passada in range(PASSADAS_POR_CADAVER):
            if cadaver is not None:
                _ir_ate_o_cadaver(ctx, nav, cadaver, cave)
            resultado = catador.catar(
                ponto_do_loot=ctx.coords.loot,
                localizar_botao=localizar_botao,
                clicar_direito=ctx.right_click,
                clicar_esquerdo=ctx.click,
                esperar=ctx.tick,
                log=ctx.log,
                pontos=pontos_da_grade(ctx.coords.loot, ctx.coords.escala_do_mundo),
                pode_clicar=(lambda: sem_mob_vivo_na_mira(ctx.memory)) if matar else None,
            )
            ctx.log.info("%s catador: %s (%s, %.1fs depois de a luta acabar)",
                         cave, resultado, nome, time.monotonic() - comeco)
            if matar is None or resultado.motivo != catador.MOTIVO_INTERROMPIDO:
                break
            # O clique pegou um mob vivo, ou um mob chegou. Sem matar, a passada
            # seguinte para no primeiro clique.
            if not matar(f"mob vivo no loot de {nome}"):
                return


def catar_so_pela_memoria(ctx, nomes: tuple[str, ...], cave: str) -> bool:
    """Só o loot pela memória, sem clique: o da Dupla em batalha (`hh/dupla.py`)."""
    return _catar_pela_memoria(ctx, nomes, time.monotonic(), cave)


def _catar_pela_memoria(ctx, nomes: tuple[str, ...], comeco: float,
                        cave: str) -> bool:
    """Cata os corpos dos bosses pelo jogo. True = feito (os cliques não rodam).

    Corpo aberto pela memória = feito, mesmo sem item (corpo vazio para este
    personagem). Medido 15/11/2026 (conta02, três bosses): a bolsa subiu
    exatamente o que foi pedido. Nenhum corpo de boss achado ou o loot pelo
    jogo indisponível = False, e a rotina segue pelos cliques.

    Passa por `core/estrategias`: três ERROS seguidos nesta conta e o loot vai
    direto pelos cliques por um tempo. Corpo não achado não é erro do método.
    """
    est = estrategias.da_conta(ctx.account_login)
    chave = f"{CHAVE_DA_ESTRATEGIA}.{cave}"
    if not est.vale(chave):
        ctx.log.info("%s loot pela memória suspenso nesta conta; vou pelos cliques.", cave)
        return False
    inicio = time.monotonic()
    gate, _erro = get_gate(ctx.pid)
    r = loot_pela_memoria.catar(ctx, gate, nomes)
    # Conta só quando o método rodou de verdade: gate presente e com o loot
    # resolvido, e algum corpo aberto ou o erro do próprio evento. Gate ausente,
    # cliente sem o loot achado ou corpo nenhum por perto não são falha dele.
    tentou = gate is not None and bool(getattr(gate, "ev_loot_open", 0))
    if loot_pela_memoria.PEGAR_LOOT_PELA_MEMORIA and tentou and (r.erro or r.corpos):
        est.resultado(chave, not r.erro, time.monotonic() - inicio)
    ctx.log.info("%s loot pela memória: %s (%s, %.1fs depois de a luta acabar)",
                 cave, r, ", ".join(nomes), time.monotonic() - comeco)
    return not r.erro and r.corpos > 0


def _ir_ate_o_cadaver(ctx, nav, cadaver: dict, cave: str) -> None:
    """Anda até o cadáver, montado. Não chegou: cata de onde está."""
    atual = ctx.memory.position()
    alvo = cadaver["pos"]
    distancia = (math.hypot(alvo[0] - atual[0], alvo[1] - atual[1])
                 if atual else cadaver["distancia"])
    ctx.log.info("%s loot: cadáver de %s em %s, a %.1f unidades.",
                 cave, cadaver["nome"], alvo, distancia)
    if distancia <= DISTANCIA_PARA_ANDAR:
        return
    # A PÉ (usuário, 15/11/2026): montar para ir ao corpo e desmontar logo
    # depois para a cura é ordem sem sentido; a montaria só sobe quando a run
    # segue para o próximo ponto. O corpo fica a poucas unidades.
    exigia, nav._exigir_montaria = nav._exigir_montaria, False
    try:
        chegou = nav.goto(alvo, tolerance=DISTANCIA_PARA_ANDAR,
                          max_seconds=TETO_DA_IDA, usar_mapa=False)
    finally:
        nav._exigir_montaria = exigia
    if not chegou:
        ctx.log.info("%s loot: não cheguei ao cadáver de %s; estou em %s.",
                     cave, cadaver["nome"], ctx.memory.position())
