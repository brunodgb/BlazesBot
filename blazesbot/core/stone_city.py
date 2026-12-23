"""Stone City e o NPC de transporte: o que as DUAS caves usam da cidade.

=========================================================================
POR QUE ISTO SUBIU PARA O `core/`
=========================================================================

Nasceu dentro de `bot/bc/mapa_bc.py`, onde a Bewitcher Cave era a única cave que
existia. Com a chegada da HH ficou evidente o que sempre foi verdade: **o
Transport Fay e Stone City não são da Bewitcher Cave.** A cidade é o ponto de
partida das duas, e é o MESMO NPC no MESMO ponto que leva às duas -- só o destino
escolhido no diálogo difere:

    Bewitcher Cave   Fay -> "Ghost Din Woods"                (Need 7, nível 48)
    HH               Fay -> "West Suburb of Stone City"       (Need 5, nível 20)

Deixar isso em `mapa_bc` obrigaria `bot/hh/entrada.py` a importar de `bc/`, o que
`tests/test_ecossistemas.py` reprova -- e com razão: seria a HH dependendo da
Bewitcher Cave para saber onde fica um NPC de cidade.

**DEPENDÊNCIA CRUZADA: mexer aqui mexe nas duas caves.** `mapa_bc` reexporta
todos estes nomes, então o código da BC continua chamando pelos nomes de sempre.

Mora no `core/` porque é dado e função pura sobre coordenadas: não conhece
`BotContext` e não precisa.

O QUE NÃO SUBIU, e por quê: o **Rich Man**, o vendedor de Stone City. Ele é o
vendedor da BC; a HH vende no `Roaming Apothecary`, do lado de fora da cave dela.
Vendedor é escolha do ecossistema, não da cidade.
"""
from __future__ import annotations

import math

from .zones import MAP_DISTANCE_THRESHOLD

Ponto = tuple[int, int]

# ---------------------------------------------------------------------------
# O NPC de transporte
# ---------------------------------------------------------------------------

# Par (texto de busca no painel de arredores, nome para confirmar a leitura).
NPC_DE_TRANSPORTE = ("Fay", "Transport Fay")

# Onde PARAR para falar com o Transport Fay: UMA unidade ao lado dele, não em
# cima. A Fay está em (178, -518) -- é o que o painel de arredores promete --, e
# o ponto era esse até 27/10/2026. Medido nos logs de 24-27/10, o clique no ponto
# padrão de NPC a partir de cada posição final:
#   (178, -518), em cima dela: 0 de 6 abriram (4 a 9 cliques perdidos e a
#                viagem refeita);
#   (178, -517): 15 de 16;  (179, -517): 5 de 5.
# É a mesma relação da entrada da BC (`mapa_bc.ENTRADA_EM_GHOST_DIN`, uma
# unidade ao lado do Skull Herald, precisão 0), que é onde o ponto padrão de
# NPC foi medido.
PONTO_DE_FALAR_COM_A_FAY: Ponto = (178, -517)

# ALCANCE DO TRANSPORTE PELA MEMÓRIA (usuário, 21/11/2026): o `traffic:Station`
# da Fay sai de longe, sem diálogo nem ponto exato. Medido na conta01, andando
# pelo `uiWorldMap_AutoWalk` e mandando o comando: NÃO saiu a 20,2 e 10,6 u, SAIU
# a 7,8 u (antes, pelo log: 3 e 5 u). 7 = abaixo do último "sim".
# `uiNpcDialogCheckDistance` NÃO serve de régua aqui: deu false até a 1,0 u.
# Dependência cruzada: BC (`bc/ui_service`), HH (`hh/entrada`) e Hollow (`hollow/fluxo`) passam estes
# números a `UIDoJogo.viajar_pelo_transporte`.
POSICAO_DA_FAY: Ponto = (178, -518)
ALCANCE_DA_FAY = 7.0

# O MURO ENTRE O RICH E A FAY (usuário, 28/11/2026: "vai e volta 3x"). A reta do
# Rich (~(156,-499)) à Fay bate no muro de x <= 172, y -512..-507 (grade da cena
# `world` do `data.evp`); o clique do minimapa empurrava contra ele e o
# `follow_path` relançava ("sem progresso", posição indo a OESTE). Vindo do lado
# do Rich (x < `X_DO_FIM_DO_MURO`, y >= `Y_DA_FRENTE_DO_MURO`), passa antes por
# `DESVIO_ATE_A_FAY`, a leste do muro: com a troca de waypoint a 7 u
# (`ALCANCE_DA_FAY`), a reta seguinte ainda fica >= 3 células longe dele.
X_DO_FIM_DO_MURO = 173
Y_DA_FRENTE_DO_MURO = -506
DESVIO_ATE_A_FAY: Ponto = (181, -503)


def desvio_ate_a_fay(pos: Ponto | None) -> Ponto | None:
    """O ponto a passar antes da Fay, se a reta de `pos` até ela bate no muro.

    Só no alcance do minimapa (`zones.MAP_DISTANCE_THRESHOLD`): mais longe, o
    `goto` vai pelo caminho do jogo, que já contorna o muro.
    """
    if (pos is None or pos[0] >= X_DO_FIM_DO_MURO or pos[1] < Y_DA_FRENTE_DO_MURO
            or math.dist(pos, POSICAO_DA_FAY) > MAP_DISTANCE_THRESHOLD):
        return None
    return DESVIO_ATE_A_FAY

# O GHTTP de cada destino da Fay (o `hlink` do link do diálogo; o clique só faz
# `uiPost` dele). Lidos do texto rico do diálogo, pelo evento do
# `layWorld_frmDialogerEx_OnEvent`, sem clique (conta16, 27/11/2026): a Fay de
# Stone City é a estação 32; Ghost Din 29, Clear Water Dam 31, West Suburb 75
# (Laurel 15, Star Town 30, Beauty Village 77, Arm Broken Bluff 90). O link
# continua de reserva (`UIDoJogo.viajar_pelo_transporte`).
# Dependência cruzada: BC (Ghost Din), HH (West Suburb) e Hollow (Clear Water Dam).
COMANDO_DA_FAY_PARA_GHOST_DIN = "traffic:Station?from=32&to=29"
COMANDO_DA_FAY_PARA_CLEAR_WATER_DAM = "traffic:Station?from=32&to=31"
COMANDO_DA_FAY_PARA_WEST_SUBURB = "traffic:Station?from=32&to=75"

# Folga aceita para considerar que já se está no ponto de falar com ela: NENHUMA,
# como na entrada da BC (pedido do usuário, 27/10/2026). Era 1,5, e o raio de 1,5
# em volta do ponto antigo contém o próprio NPC -- é onde o ajuste pelo minimapa
# parava nas falhas. Antes disso, em 25/08/2026, a 2 passos o ponto padrão de NPC
# caía no White Eagle que estava no caminho e a rotina gastava o item de retorno.
#
# SÓ PARA A RESERVA POR CLIQUE desde 13/11/2026: o diálogo da Fay abre primeiro
# pela memória (`bot/dialogo_pela_memoria.py`, ClientGate), de onde o painel de
# arredores largar o personagem -- medido a 7 unidades dela. Este ponto e esta
# precisão só entram quando o gate não abre o diálogo.
PRECISAO_NO_PONTO_DA_FAY = 0

# Quantas vezes tentar encostar no ponto exato antes de desistir da viagem.
TENTATIVAS_DE_ENCOSTAR_NA_FAY = 6
SEGUNDOS_POR_TENTATIVA_NA_FAY = 1.8


# ---------------------------------------------------------------------------
# Reconhecer a cidade
# ---------------------------------------------------------------------------

Y_DE_STONE_CITY = -490

NOME_DE_STONE_CITY = "Stone City"

# O X MÁXIMO QUE PODE EXISTIR NUMA INSTÂNCIA.
#
# Regra dada de fora e ela vale por si: acima de 500 em X não existe nada dentro
# de cave. Serve aqui para separar Stone City de Ghost Din Woods, que fica em
# (1395,-635) -- o Y dele também passa pelo corte da cidade, e quem separa os
# dois é o X.
X_MAXIMO_DENTRO_DA_CAVE = 500


def nome_e_stone_city(local: str | None) -> bool:
    """O jogo está DIZENDO que o personagem está em Stone City?

    Sinal COMPLEMENTAR ao da coordenada, e não substituto -- ver
    `esta_em_stone_city`.
    """
    return bool(local) and NOME_DE_STONE_CITY.lower() in str(local).lower()


# O NOME PRESO EM "STONE CITY" (conta01, 23/11/2026 02:05): no MDV, em
# (1447, 1345), a memória dizia "Stone City" -- o cliente não reescreveu o nome
# -- e o Hollow tentou andar 2.200 u até o Panda. Longe assim da Fay, a posição
# desmente o nome. 600 u é limite largo, não borda medida: Stone City North
# (313, -382) fica a ~190 u da Fay; Sky Village (165, 518) a ~1.040 u; MDV a
# ~2.200 u.
DISTANCIA_QUE_DESMENTE_O_NOME = 600


def nome_desmentido_pela_posicao(pos: Ponto | None, local: str | None) -> bool:
    """O nome diz Stone City, mas a posição está longe demais da cidade?"""
    if pos is None or not nome_e_stone_city(local):
        return False
    dx, dy = pos[0] - POSICAO_DA_FAY[0], pos[1] - POSICAO_DA_FAY[1]
    return (dx * dx + dy * dy) ** 0.5 > DISTANCIA_QUE_DESMENTE_O_NOME


def posicao_esta_em_stone_city(pos: Ponto | None) -> bool:
    """A coordenada AFIRMA que o personagem está em Stone City?

    DOIS limites, e o segundo não é redundante: Ghost Din Woods fica em
    (1395,-635), e o Y dele também passa por `Y_DE_STONE_CITY`. Quem separa os
    dois é o X.

    Confere contra os pontos medidos:

        vendedor  (158,-494)  -> True
        Fay       (178,-518)  -> True
        boss      ( 80,-406)  -> False   (y acima do corte)
        saída     ( 81,-398)  -> False
        Ghost Din (1395,-635) -> False   (x além do limite)

    Nunca responde True sem posição: "não sei" não é "está".

    A caixa é larga demais a OESTE: Laurel (-590,-843) e Wei's Village
    (-355,-640) passam pelos dois cortes (28/11/2026). Quem tem o gate pergunta a
    zona ao jogo primeiro (`bot/caminho_do_jogo.em_stone_city`).
    """
    if pos is None:
        return False
    return pos[1] <= Y_DE_STONE_CITY and pos[0] <= X_MAXIMO_DENTRO_DA_CAVE


def esta_em_stone_city(pos: Ponto | None, local: str | None = None) -> bool:
    """Está em Stone City? Vale a COORDENADA **ou** o NOME.

    =======================================================================
    POR QUE OS DOIS, quando o resto do projeto usa só a coordenada
    =======================================================================

    A caixa de coordenada é, por construção, um LIMITE INFERIOR: ela foi
    derivada de dois pontos medidos (o vendedor e a Fay), e Stone City é uma
    CIDADE -- tem muito mais chão que isso. Medido no log de 14/08/2026, duas
    partidas com 19 segundos de diferença:

        (205,-498) -> reconhecida, vendeu antes de sair
        (237,-484) -> NÃO reconhecida, foi direto para a Fay com a bolsa cheia

    As duas são Stone City; o jogo dizia isso nas duas. A segunda ficava 6
    unidades acima do corte de `y <= -490`.

    O NOME cobre o resto da cidade. A falha conhecida dele é FICAR PRESO num
    nome antigo -- e o caso medido é ficar preso numa área da CAVE estando fora
    dela, não o contrário. Um "Stone City" lido é sinal positivo confiável.

    E o custo de errar é assimétrico, o que autoriza ser permissivo aqui:

      * deixar de reconhecer  -> sai para a cave com a bolsa cheia, que é o que
                                 trava o bot (o defeito medido acima);
      * reconhecer por engano -> a viagem até o vendedor procura o NPC pelo
                                 painel de arredores, não acha, devolve False,
                                 e a rotina segue para o farm com um aviso.

    O nome PRESO EM "STONE CITY" longe da cidade também existe (23/11/2026, no
    MDV): `nome_desmentido_pela_posicao` o descarta.
    """
    if nome_desmentido_pela_posicao(pos, local):
        return posicao_esta_em_stone_city(pos)
    return posicao_esta_em_stone_city(pos) or nome_e_stone_city(local)
