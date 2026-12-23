"""VOLTAR AO PONTO: a ordem de andar pelo minimapa, e a régua do "já cheguei".

Promovido para o `core/` em 07/09/2026, quando a **Fada** passou a precisar da
mesma coisa que o APP já fazia: *"a fada deve voltar ao ponto inicial para
evitar zonas de risco"* (usuário).

O que mora aqui é só a MECÂNICA, e ela é a mesma para quem quer que ande:
converter a coordenada do destino em pixel do minimapa a partir de onde o
personagem está, e mandar UM clique direito. A POLÍTICA -- de quanto em quanto
tempo perguntar, quando é seguro andar, o que fazer se não chegar -- fica com
quem chama, porque ali ela é diferente: o APP não anda em batalha, a Fada não
anda com alguém na fila de cura.

CLIQUE ÚNICO, e isso não é economia: no minimapa cada clique é uma ordem
calculada da posição ATUAL. Repetir com o pixel velho manda o personagem para um
lugar que já não é o destino.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from contextlib import contextmanager

from .zones import coord_para_pixel_do_minimapa, distancia_linear

# Quanto o personagem pode estar fora do ponto e ainda contar como "chegou".
#
# É o número que o APP já usava (`executor.TOLERANCIA_POSICAO`, medido em campo:
# 28 correções em 7 h de farm, nenhuma com o personagem parado no lugar certo).
# Ele mora aqui agora porque passou a ser lido por dois lados -- e número lido
# por dois lados mora num lugar só.
#
# UM, e não zero: a coordenada do jogo oscila em ±1 sem o personagem andar, e
# com tolerância zero a trava mandaria clique a cada leitura.
TOLERANCIA = 1

# ===========================================================================
# POSIÇÃO PERFEITA DO TIME -- 29/11/2026 (flag `app.posicao_perfeita`, do líder)
# ===========================================================================
#
# Ligada, "cheguei" deixa de ser "a 1 unidade" e vira "na MESMA coordenada
# inteira". O que muda é só isto: a tolerância cai a 0 e o clique FINO (até
# `ALCANCE_DO_AJUSTE_FINO`) sai a 1 px por unidade. O QUANDO andar (fora de
# batalha, fila da Fada vazia, perímetro) continua com cada chamador.
#
# MEDIDO AO VIVO (conta11, time do APP em Holy Spirit Temple, 29/11/2026):
# com 1 px por unidade -- o `AdjustExact` do FaustoBot -- 7 de 7 ajustes de 1 a
# 11 unidades pararam em CIMA do alvo, sempre no centro da célula (bruto
# x.5, y.5), então o time inteiro fica na MESMA coordenada bruta. Com a escala
# de 1,7 do `zones` (boa para andar longe) 1 de 8 passou do alvo e parou uma
# unidade além. `uiWorldMap_AutoWalk` chega à célula, mas para num ponto
# qualquer dentro dela (bruto 346.779/1999.686 e 346.806/1999.256) e custa ~1 s
# de partida: reprovado para o ajuste fino. Em repouso as 5 contas do time
# não oscilaram em 225 leituras cada (45 s): tolerância 0 não vira clique a
# cada leitura. Porquê e números: `docs/decisoes/posicao-perfeita.md`.
PIXELS_POR_UNIDADE_NO_AJUSTE_FINO = 1.0
ALCANCE_DO_AJUSTE_FINO = 4.0

# A flag mora no LÍDER e vale para a thread da conta que a ligou: o executor, a
# cura e a Fada de uma conta rodam na MESMA thread do supervisor dela, e várias
# contas dividem o processo -- por isso não é uma variável de módulo.
_perfeicao = threading.local()


@contextmanager
def perfeicao(ligada: Callable[[], bool]):
    """Dentro do bloco, ESTA thread anda em posição perfeita quando `ligada()`.

    FUNÇÃO, e não bool: mudar a flag na interface vale na volta seguinte.
    """
    anterior = getattr(_perfeicao, "ligada", None)
    _perfeicao.ligada = ligada
    try:
        yield
    finally:
        _perfeicao.ligada = anterior


def perfeita() -> bool:
    """A flag do líder está ligada para esta thread? Erro de leitura = não."""
    try:
        return bool((getattr(_perfeicao, "ligada", None) or (lambda: False))())
    except Exception:
        return False


def tolerancia() -> int:
    """A distância que ainda conta como "cheguei": 0 em posição perfeita."""
    return 0 if perfeita() else TOLERANCIA


_tolerancia_da_thread = tolerancia  # `cheguei` tem um parâmetro de mesmo nome


def pixel_do_clique(atual: tuple[int, int], destino: tuple[int, int],
                    centro: tuple[int, int]) -> tuple[int, int]:
    """O pixel do minimapa que manda ir de `atual` a `destino`.

    Perto e em posição perfeita: 1 px por unidade (Y sobe para cima). Longe, ou
    sem a flag: a escala de sempre do `zones`.
    """
    if perfeita() and distancia_linear(atual, destino) <= ALCANCE_DO_AJUSTE_FINO:
        k = PIXELS_POR_UNIDADE_NO_AJUSTE_FINO
        return (int(centro[0] + round((destino[0] - atual[0]) * k)),
                int(centro[1] - round((destino[1] - atual[1]) * k)))
    return coord_para_pixel_do_minimapa(atual, destino, centro)

# Teto da caminhada de volta ao ponto.
#
# *"Em no máximo 5 segundos é para chegar no ponto inicial, mas vai
# verificando: se chegar antes, pode começar a se curar antes"* -- usuário,
# sobre a cura. É a MESMA pergunta física do recolhimento do perímetro
# (quanto tempo leva para voltar andando), então é o MESMO número -- e número
# lido por dois lados mora num lugar só.
#
# TETO, NÃO GASTO: quem espera PERGUNTA a posição e sai no instante em que
# chega.
SEGUNDOS_PARA_CHEGAR = 5.0

# ===========================================================================
# A CADA CLIQUE DE ANDAR, CONFERIR; SE NÃO ANDOU PARA LÁ, REPETIR -- 16/10/2026
# ===========================================================================
#
# Medido com o `DIAG: CAMINHADA` do APP (14-16/10, ~1.500 cliques): o jogo às
# vezes NÃO OBEDECE o clique no minimapa. Em toda conta o personagem fica
# parado; na conta01, que já vinha andando atrás do bando, ele SEGUIU andando
# para fora -- 106 cliques terminaram MAIS LONGE da base (o "andar a esmo"). O
# motivo dentro do jogo não está provado; o clique seguinte é obedecido.
# Porquê completo em `docs/decisoes/coleira-do-ponto.md`.
#
# DEPENDÊNCIA CRUZADA: quem usa hoje é o APP (`executor._esperar_chegar_na_base`,
# trava de posição e perímetro; `cura._voltar_ao_ponto`, desde 18/10/2026). Subiu porque é sobre o CLIQUE DO JOGO, não
# sobre o APP; a política (andar em batalha ou não, o teto) segue com quem chama.
#
# `False` = um clique só e espera, como era.
RECLICAR_A_CAMINHADA = True

# Quanto a distância pode SUBIR acima da melhor já vista antes de o clique ser
# dado como desobedecido. Dobro do ruído de ±1 da coordenada (`TOLERANCIA`).
MARGEM_DE_AFASTAMENTO = 2.0

# Sem melhorar 1 unidade nesse tempo, o clique se perdeu (ou o trecho de um
# clique limitado acabou). Pior latência medida de clique postado ~0,3 s
# (`docs/decisoes/stuttering-mouse.md`) + 1 unidade a 4,8 u/s (p10 de 1.069
# chegadas medidas; mediana 5,5 u/s) ~0,2 s.
SEGUNDOS_SEM_PROGRESSO = 0.6

# Em posição perfeita, quanto o personagem tem de seguir no ponto para valer
# como chegada: um passo da leitura (a 5,5 u/s ele anda 1 unidade em ~0,18 s).
PASSO_DA_CONFIRMACAO_DO_REPOUSO = 0.2

# Teto de recliques por caminhada -- o reclique é repetição, não laço infinito.
RECLIQUES_POR_CAMINHADA = 3


def _parado_no_ponto(distancia: Callable[[], float | None]) -> bool:
    """Em posição perfeita: ainda no ponto depois de `SEGUNDOS_PARA_CONFIRMAR`?"""
    time.sleep(PASSO_DA_CONFIRMACAO_DO_REPOUSO)
    d = distancia()
    return d is not None and d <= tolerancia()


def esperar_chegar(distancia: Callable[[], float | None],
                   reclicar: Callable[[], bool],
                   teto: float,
                   passo: float,
                   continuar: Callable[[], bool] = lambda: True,
                   desistir: Callable[[], bool] = lambda: False,
                   anotar: Callable[[str], None] = lambda _m: None,
                   a_cada_passo: Callable[[], None] = lambda: None) -> bool:
    """Espera chegar PERGUNTANDO a distância, e repete o clique perdido.

    `True` = chegou (dentro de `TOLERANCIA`). Distância subindo acima da melhor
    vista, ou parada sem melhorar, é clique desobedecido: `reclicar()` manda de
    novo da posição ATUAL, até `RECLIQUES_POR_CAMINHADA`. `desistir()` é
    perguntado antes de cada reclique (o APP: "a batalha começou?"); `True`
    encerra a espera. O teto é AVISO, não gasto. `a_cada_passo` roda antes de
    cada fatia de espera (a cura do APP põe ali o pulso do time).
    """
    fim = time.time() + teto
    melhor: float | None = None
    melhorou_em = time.time()
    recliques = 0
    while time.time() < fim and continuar():
        d = distancia()
        if d is not None and d <= tolerancia():
            # PERFEITA: passar pelo ponto andando não é chegar. Confirma parado.
            if not perfeita() or _parado_no_ponto(distancia):
                return True
            continue
        if d is not None and RECLICAR_A_CAMINHADA:
            agora = time.time()
            if melhor is None or d <= melhor - 1.0:
                melhor, melhorou_em = d, agora
            afastou = d > melhor + MARGEM_DE_AFASTAMENTO
            parou = agora - melhorou_em >= SEGUNDOS_SEM_PROGRESSO
            if (afastou or parou) and recliques < RECLIQUES_POR_CAMINHADA:
                if desistir():
                    return False
                recliques += 1
                anotar(f"CAMINHADA reclique {recliques} "
                       f"({'afastou' if afastou else 'parado'}): "
                       f"dist={d:.1f}, melhor={melhor:.1f}.")
                if not reclicar():
                    return False
                melhor, melhorou_em = d, time.time()
        a_cada_passo()
        time.sleep(passo)
    return False


def cheguei(pos_atual: tuple[int, int] | None,
            destino: tuple[int, int] | None,
            tolerancia: int | None = None) -> bool | None:
    """`True` = estou no ponto. `None` = não dá para saber.

    As três respostas são distintas de propósito: quem chama usa `None` para
    NÃO agir, e tratá-lo como `False` faria o bot andar às cegas.
    """
    if pos_atual is None or destino is None:
        return None
    return distancia_linear(pos_atual, destino) <= (
        tolerancia if tolerancia is not None else _tolerancia_da_thread())


def mandar_andar(pos_atual: tuple[int, int] | None,
                 destino: tuple[int, int] | None,
                 centro_do_minimapa: tuple[int, int] | None,
                 clicar_direito) -> bool:
    """Manda o personagem andar até `destino`. `False` = não havia como.

    `clicar_direito(x, y)` é injetado -- este módulo não sabe o que é janela nem
    o que é `Input`, e continua assim.
    """
    if pos_atual is None or destino is None or centro_do_minimapa is None:
        return False
    pixel = pixel_do_clique(pos_atual, destino, centro_do_minimapa)
    clicar_direito(pixel[0], pixel[1])
    return True
