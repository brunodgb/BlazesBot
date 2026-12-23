"""O ANEL DE TENTATIVA em volta de um ponto de clique.

=========================================================================
POR QUE ISTO EXISTE
=========================================================================

Todo clique de NPC deste bot é POSICIONAL na cena 3D: a coordenada de tela foi
medida com o personagem parado num ponto do mundo, e só vale a partir dele. Mas
o bot não para no ponto EXATO -- ele para dentro de uma folga (1,5 unidades de
mundo na entrada e na saída da HH), porque exigir a casa decimal travaria a
rotina num laço sem saída.

E a folga tem preço na tela. Medido na BC em 25/08/2026: cinco unidades de mundo
moveram o Rich Man quase 300 px. Dentro de 1,5 unidades o NPC ainda passeia
dezenas de pixels -- e a mira, que é um ponto só, às vezes cai ao lado dele.

Relato do usuário, 09/09/2026, sobre a saída da HH: *"às vezes o botão direito
falha, acredito que por uma pequena diferença de posicionamento... seria
interessante pegar como base onde está o clique direito atualmente e criar uma
pequena área em volta de tentativa"*.

=========================================================================
A ORDEM É DO MAIS PERTO PARA O MAIS LONGE
=========================================================================

O primeiro ponto é SEMPRE a mira medida, sem deslocamento: no caminho feliz
nada muda, nem em custo nem em comportamento. Só quando ela falha é que os
vizinhos entram, e os quatro lados vêm antes das quatro diagonais -- que estão
√2 vezes mais longe.

=========================================================================
QUEM USA ISTO PARA SE O PERSONAGEM SAIU DO LUGAR
=========================================================================

CORRIGIDO EM 13/10/2026 (dono do jogo): clique DIREITO no chão NÃO faz o
personagem andar -- só o ESQUERDO anda. O texto antigo dizia o contrário. A
conferência continua valendo como rede barata: se a posição mudou por outro
motivo, a cena se reprojetou e todo vizinho seguinte mira um enquadramento que
não existe mais. Por isso `UIDoJogo.falar_com_npc` abandona o anel quando a
posição da memória muda, e quem chama reposiciona e tenta de novo.

=========================================================================
A ESPIRAL (`espiral`) -- 13/10/2026, Altar Stone e saída da BC
=========================================================================

O anel tem 8 pontos por volta: na 5ª volta (70 px) eles ficam a ~55 px um do
outro e passam ao lado do NPC. A espiral põe pontos a cada `PASSO_DA_ESPIRAL`
também AO LONGO de cada volta, então nenhum ponto da área fica a mais de ~14 px
de uma mira -- menos que metade do sprite. Motivo medido pelo usuário no PC de
um amigo: o meio do Altar Stone a ~57 px da mira e o do Skull Herald da saída
a ~70 px (leitura visual, aproximada); `RAIO_DA_ESPIRAL` cobre os dois com folga.
Os dois números são em pixels de 1024x768 e escalam pela altura (o mundo 3D
escala pela altura da tela: `coords.Anchor.WORLD`).
"""
from __future__ import annotations

import math

# Quanto anda o anel a cada volta, em pixels da tela.
#
# NÚMERO DE OBSERVAÇÃO DE CAMPO, não de medição instrumentada -- a mesma
# natureza de `ESPERA_ANTES_DO_SELL` em `bot/vendedor.py`. Não há como medir "de
# quanto a mira erra" sem uma sessão de amostragem com o NPC na tela; o que se
# sabe é a ordem de grandeza: erro de alguns pixels, não de centenas (erro
# grande não seria "às vezes", seria sempre).
#
# ESCOLHIDO PARA COBRIR SEM ATRAVESSAR: 14 px é menor que a metade de um sprite
# de NPC deste cliente, então o vizinho ainda cai sobre o NPC quando a mira
# errou por pouco -- e uma volta inteira varre uma janela de 28x28 px em volta
# da mira. Se a saída continuar falhando, é ESTE número que se mexe, e o teste
# `test_halo_do_clique_no_npc.py` diz o que ele não pode violar.
PASSO_DO_HALO = 14


def pontos_em_volta(base: tuple[int, int], passo: int = PASSO_DO_HALO,
                    voltas: int = 1) -> list[tuple[int, int]]:
    """A mira, e depois os vizinhos dela -- do mais perto para o mais longe.

    `passo <= 0` ou `voltas <= 0` devolvem só a mira: desligar o anel não pode
    exigir um caminho de código diferente de quem chama.
    """
    x, y = base
    pontos = [base]
    if passo <= 0:
        return pontos
    for volta in range(1, voltas + 1):
        r = passo * volta
        pontos.extend([
            (x, y - r), (x, y + r), (x - r, y), (x + r, y),          # os lados
            (x - r, y - r), (x + r, y - r),                          # as quinas
            (x - r, y + r), (x + r, y + r),
        ])
    return pontos


PASSO_DA_ESPIRAL = 20
RAIO_DA_ESPIRAL = 100


def espiral(base: tuple[int, int], passo: int = PASSO_DA_ESPIRAL,
            raio: int = RAIO_DA_ESPIRAL) -> list[tuple[int, int]]:
    """A mira e voltas DENSAS em volta dela, do mais perto para o mais longe.

    Cada volta começa no topo e anda no sentido horário, com um ponto a cada
    ~`passo` px. `passo <= 0` devolve só a mira.
    """
    x, y = base
    pontos = [base]
    if passo <= 0:
        return pontos
    for volta in range(1, raio // passo + 1):
        r = passo * volta
        n = max(8, round(2 * math.pi * r / passo))
        pontos.extend((round(x + r * math.sin(2 * math.pi * i / n)),
                       round(y - r * math.cos(2 * math.pi * i / n)))
                      for i in range(n))
    return pontos


__all__ = ["PASSO_DA_ESPIRAL", "PASSO_DO_HALO", "RAIO_DA_ESPIRAL", "espiral",
           "pontos_em_volta"]
