"""
Mapa da Bewitcher Cave: waypoints medidos no jogo, com o nome da área de cada um.

=========================================================================
POR QUE O CAMINHO MORA NO CÓDIGO E NÃO NA CONFIGURAÇÃO
=========================================================================

O caminho da cave é PROPRIEDADE DO JOGO, não preferência de quem usa. Não existe
tela para editá-lo e não faz sentido existir: um waypoint errado não deixa o bot
"mais lento", ele faz o personagem bater na parede da pirâmide do Secret Altar
até o tempo estourar.

Enquanto ele morava no `config.json`, um caminho antigo gravado numa execução
anterior continuava sendo usado depois de o caminho certo ser medido -- e era
impossível perceber, porque tudo parecia configurado. Foi o que aconteceu: o
config guardava os 38 waypoints herdados do T-R0XX, de outra época, enquanto os
57 medidos no jogo naquele momento estavam só na documentação.

Agora o código é a única fonte. Trocar de caminho é editar este arquivo, e todas
as contas passam a usar o novo na hora.

=========================================================================
O QUE A ÁREA DE CADA WAYPOINT RESOLVE
=========================================================================

A cave é dividida em áreas com nome próprio (Centipede Zone, Man-eater Tribe,
Bloodsucker Zone, Skull Tomb, Secret Altar, Secret Cemetery). Guardar a área
junto do waypoint dá três coisas que coordenada sozinha não dá:

  1. CONFERIR onde o bot está. A memória diz "Secret Altar"; o waypoint atual
     também diz "Secret Altar". Se discordarem, algo saiu do roteiro.
  2. Saber onde está SEM a memória. Quando a leitura do nome do lugar falha --
     e ela já falhou duas vezes em produção -- a coordenada ainda diz a área.
  3. Reagir a lag e rollback. Voltando a uma coordenada anterior, o bot descobre
     em que área caiu e retoma pelo waypoint certo daquela área, em vez de
     insistir num destino do outro lado da cave.

=========================================================================
O SECRET ALTAR É DIFERENTE
=========================================================================

O Secret Altar é uma pirâmide: tem escadas, e o caminho é ESTREITO. Clicar num
ponto qualquer lá dentro não produz movimento -- o jogo recusa o trajeto. Os
waypoints daquele trecho foram medidos passo a passo justamente por isso, e é
por isso que a retomada de rota dentro dele volta ao começo da área em vez de
tentar um atalho: atalho ali não existe.
"""
from __future__ import annotations

from ...core import rota
from ...core.lugares import AREAS_BC
from ...core.rota import NA_ROTA as NA_ROTA
from ...core.rota import Retomada as Retomada
from ...core.rota import Waypoint as Waypoint
from ...core.rota import como_lista as como_lista
from ...core.rota import distancia as distancia
from ...core.rota import mais_proximos as mais_proximos
from ...core.rota import montar as _wp
from ...core.rota import vizinhos_na_rota as vizinhos_na_rota

# REEXPORTAÇÃO PROPOSITAL (a forma `X as X` é o que diz isso ao ruff).
#
# Estes nomes moram em `core/rota.py` desde 01/09/2026, mas o código da BC os
# chama por `mapa_bc.` -- e continuar assim é o objetivo: a promoção não deve
# aparecer em nenhum ponto de chamada. `Waypoint` e `_wp` são o modelo; os outros
# são a regra de rota que não precisa de dado nenhum da cave.
# REEXPORTAÇÃO PROPOSITAL, parte 2: Stone City e o Transport Fay.
#
# Eles não são da Bewitcher Cave -- a cidade é o ponto de partida das DUAS caves,
# e é o mesmo Fay no mesmo ponto que leva às duas. Subiram para
# `core/stone_city.py` em 02/09/2026, quando a HH precisou deles e importar de
# `bc/` estaria proibido. Ver o cabeçalho de lá.
from ...core.stone_city import NOME_DE_STONE_CITY as NOME_DE_STONE_CITY
from ...core.stone_city import PONTO_DE_FALAR_COM_A_FAY as PONTO_DE_FALAR_COM_A_FAY
from ...core.stone_city import (
    PRECISAO_NO_PONTO_DA_FAY as PRECISAO_NO_PONTO_DA_FAY,
)
from ...core.stone_city import (
    SEGUNDOS_POR_TENTATIVA_NA_FAY as SEGUNDOS_POR_TENTATIVA_NA_FAY,
)
from ...core.stone_city import (
    TENTATIVAS_DE_ENCOSTAR_NA_FAY as TENTATIVAS_DE_ENCOSTAR_NA_FAY,
)
from ...core.stone_city import (
    X_MAXIMO_DENTRO_DA_CAVE as X_MAXIMO_DENTRO_DA_CAVE,
)
from ...core.stone_city import Y_DE_STONE_CITY as Y_DE_STONE_CITY
from ...core.stone_city import esta_em_stone_city as esta_em_stone_city
from ...core.stone_city import nome_e_stone_city as nome_e_stone_city
from ...core.stone_city import (
    posicao_esta_em_stone_city as posicao_esta_em_stone_city,
)

# ---------------------------------------------------------------------------
# Pontos de referência
# ---------------------------------------------------------------------------

# Coordenada da ENTRADA da cave, em Ghost Din Woods, ao lado do Skull Herald.
# É o único lugar de onde a entrada pode ser tentada.
ENTRADA_EM_GHOST_DIN = (1395, -635)

# DA FAY AO SKULL HERALD PELO MENOR CAMINHO (usuário, 28/11/2026: o auto-path do
# jogo dá volta). O teleporte da Fay deixa SEMPRE em (1372,-417) (105 trajetos
# `ate_a_entrada`, 31/10-07/11). O auto-path leva p50 27,7 s (29 s em 28/11
# 08:57); esta rota tem 223 u (a reta, 219 u), ~19 s montado a ~11,9 u/s.
# FORA DA CAVE: não entra em `_todos_os_waypoints` (a caixa da cave).
# Como saiu: A* só com custo de parede na grade andável da cena `world` do
# `data.evp` (106 blocos; 725 de 731 pontos do censo de Ghost Din Woods
# andáveis), simplificado como `core/desvio_de_mobs._simplificar` (passo
# máximo 25 u, cada ponto visível do anterior sem encostar em parede);
# (1386,-505) virou (1388,-498)+(1388,-514): a reta raspava o obstáculo 4x4 de
# (1380..1383, -502..-499). Ignora os mobs, de propósito: o auto-path atravessa
# o mesmo bosque.
CHEGADA_DA_FAY = (1372, -417)
# Até onde da chegada da Fay a rota vale. Os pousos do censo caíram a até 5 u
# de (1372,-417); mais longe que isto o personagem já andou, e o auto-path do
# jogo assume.
PERTO_DA_CHEGADA_DA_FAY = 8
CAMINHO_DA_FAY_A_ENTRADA: tuple[tuple[int, int], ...] = (
    (1378, -435), (1378, -460), (1378, -485), (1388, -498), (1388, -514), (1389, -530),
    (1395, -555), (1395, -580), (1395, -605), ENTRADA_EM_GHOST_DIN,
)

# Onde o personagem aparece ao entrar na instância. Serve de confirmação: se a
# posição saltou para perto daqui, entrou -- mesmo que o nome do lugar não leia.
CHEGADA_NA_CAVE = (423, 53)

# Último waypoint antes de clicar no Altar Stone. Chegar AQUI é pré-requisito:
# o clique no Altar Stone é posicional e SÓ acerta a partir deste ponto.
#
# "Só a partir deste ponto" é literal, e a rota não garantia isso sozinha: o
# Secret Altar é área apertada, e nela `seguir_rota` aceita 8 unidades de folga
# (`TRICKY_TOLERANCE`). Chegar a 8 unidades daqui é chegar num lugar de onde o
# clique não funciona. Por isso existe a aproximação de precisão em
# `routine._do_entrar_no_covil`, com a tolerância abaixo.
ULTIMO_ANTES_DO_ALTAR = (218, 45)

# Quão perto de (220,43) o clique no Altar Stone ainda acerta.
#
# ESTE NÚMERO JÁ FOI 3, E 3 TRAVOU A RUN. O erro vale registrado porque é fácil de
# repetir: (220,43) está em `WAYPOINTS_PROBLEMATICOS` -- ou seja, está medido que o
# personagem NÃO consegue encostar nele --, e a navegação alarga a tolerância de
# chegada para `TRICKY_TOLERANCE` justamente ali. Então:
#
#     `goto((220,43), tolerance=3)`  devolvia True a 5,4 unidades
#     `na_posicao_de_clicar(..., 3)` recusava as mesmas 5,4 unidades
#
# Um lado dizia "cheguei", o outro dizia "não cheguei", sobre o mesmo ponto e o
# mesmo instante. Laço garantido, e o log mostrou seis falhas seguidas em um
# segundo. Aparece assim:
#
#     17:15:38  waypoint 1/1 alcançado | posição (213, 43)
#     17:15:38  Estou em (213, 43), a 5 unidades — longe demais para clicar
#
# A LIÇÃO: a tolerância do clique não pode ser escolhida à parte da tolerância de
# chegada do MESMO waypoint. Então ela não é escolhida -- é DERIVADA. Ver a função
# abaixo, que consulta a mesma `tolerancia_do_waypoint` que a navegação usa.
#
# E a evidência empírica está do lado da folga: com 10 a 12 unidades o portal
# abria e as runs entravam no covil. O que resolve o clique que não pega não é
# exigir precisão que a geometria não permite -- é o vai-e-volta por (231,45).
# Precisão EXIGIDA para o clique no Altar Stone acontecer.
#
# Mora AQUI, e não em quem usa, pela mesma lição da `tolerancia_do_altar()` logo
# abaixo: quem ANDA até o ponto (`routine._encostar_exato_no_patamar`) e quem
# CONFERE antes de clicar (`ui_service.entrar_no_covil_do_boss`) precisam ler o
# mesmo número por construção. Dois números escolhidos à parte foi exatamente o
# que travou a run no incidente da tolerância 3.
#
# No espaço de coordenadas INTEIRAS, qualquer valor < 1 só aceita a posição
# exata -- 1 já deixaria (217,45) passar. 0.9 é < 1 e não cola no float da
# leitura.
#
# ESTE NÚMERO É UM PORTÃO, NÃO UM CONSELHO: medido no log de dev, TODA entrada
# que abriu o diálogo aconteceu com o personagem exatamente em (218,45), e
# nenhuma das 11 tentativas fora do ponto abriu. Estar exato não BASTA (26
# falhas no ponto certo), mas fora dele não se tenta.
PRECISAO_NO_PATAMAR_DO_ALTAR = 2.0

# A RESERVA POR CLIQUE CONTINUA EXATA (item 8, 15/11/2026). A folga acima vale
# para o caminho pelo ClientGate, que abre o diálogo de dentro do jogo. O
# clique na cena 3D foi medido com o personagem NO ponto: antes dele o bot
# encosta na precisão de antes do afrouxamento (`b52fb41`).
PRECISAO_DA_RESERVA_NO_PATAMAR_DO_ALTAR = 0.7

# Até onde o rollback joga o personagem para trás, ainda dentro da pirâmide. Os
# medidos ficam entre 20 e 28 unidades de (218,45); o covil, destino do altar,
# fica a ~450. Qualquer coisa entre os dois serve; é o mesmo 100 do
# `ui_service.SALTO_DO_ALTAR`, que separa o teleporte de um passo.
ALCANCE_DO_ROLLBACK_NO_ALTAR = 100


def rollback_no_altar(pos: tuple[int, int] | None) -> bool:
    """O interact no Altar Stone revelou um rollback?

    Medido na conta01 (11/12/2026 02:26): a memória dizia (220,45) e o interact
    trouxe a posição do servidor, (198,43), com o jogo repetindo "Failed to
    auto-path [Secret Altar(199,42)->Secret Altar(218,45)]". Daí a reserva por
    clique só gastava tempo (~11 s em reta contra a pirâmide); a resposta é a
    rotina voltar pela rota (`routine._voltar_ao_altar_pela_rota`).
    """
    return (pos is not None and NA_ROTA < distancia(pos, ULTIMO_ANTES_DO_ALTAR)
            <= ALCANCE_DO_ROLLBACK_NO_ALTAR)


# Quanto esperar a posição do rollback aparecer depois de o comando do altar
# falhar. Log de 09 a 11/12/2026: nos 52 casos em que o comando falhou, os 52
# eram rollback, e a posição recuada apareceu no log entre 2,4 e 3,2 s depois
# (um caso em 4,6 s). Esse é o limite de cima: o log só a registrava quando a
# reserva começava a andar, e o "Failed to auto-path" do jogo mostra que o
# cliente já sabe a posição no próprio interact. Sai assim que ela aparece.
TETO_DO_ROLLBACK_NO_ALTAR = 3.5
PASSO_DO_ROLLBACK_NO_ALTAR = 0.05


def esperar_rollback_no_altar(ctx) -> bool:
    """True assim que a memória mostrar o rollback (`rollback_no_altar`)."""
    from ...core import espera

    if not espera.ate(lambda: rollback_no_altar(ctx.memory.position()),
                      ctx=ctx, teto=TETO_DO_ROLLBACK_NO_ALTAR,
                      passo=PASSO_DO_ROLLBACK_NO_ALTAR, o_que="rollback_no_altar"):
        return False
    ctx.log.warning("Rollback no Altar Stone: estou em %s. Sem reserva por clique; "
                    "volto pela rota.", ctx.memory.position())
    return True


def tolerancia_do_altar() -> int:
    """A MESMA tolerância que a navegação usa para chegar em (218,45).

    Função e não constante porque o valor depende de `TRICKY_TOLERANCE`, que mora
    no módulo de navegação -- e importar navegação aqui criaria ciclo. Resolvendo
    na chamada, os dois lados leem o mesmo número por construção.
    """
    from ..navegacao import TOLERANCIA_ROTA, TRICKY_TOLERANCE

    return tolerancia_do_waypoint(
        Waypoint(*ULTIMO_ANTES_DO_ALTAR, "Secret Altar"),
        TOLERANCIA_ROTA, TRICKY_TOLERANCE,
    )

# Ponto do VAI-E-VOLTA que destrava o clique no Altar Stone.
#
# Acontece de o personagem estar em (218,45) e o Altar Stone não responder ao
# clique. Sair para cá, esperar, e voltar resolve -- é o mesmo tipo de problema do
# waypoint 43 da travessia: o que trava não é a distância, é o estado em que o
# cliente/servidor deixou o personagem naquele ponto. Mudar de lugar e voltar
# refaz esse estado.
PONTO_PARA_DESENCALHAR_O_ALTAR = (231, 45)

# Quanto esperar no ponto de vai-e-volta antes de retornar.
SEGUNDOS_DESENCALHANDO_O_ALTAR = 3

# Onde o personagem aparece dentro do covil do boss.
CHEGADA_NO_COVIL = (187, -405)

# Onde os quatro mobs de guarda são mortos, antes de encostar no boss.
POSICAO_DOS_GUARDAS = (104, -406)

# Onde a luta contra o boss acontece.
POSICAO_DO_BOSS = (80, -406)

# Onde fica o Skull Herald que tira o personagem da cave.
POSICAO_DA_SAIDA = (81, -398)

# Precisão EXIGIDA no ponto da saída, e ela é UMA SÓ.
#
# TERCEIRA VEZ que este erro aparece, e as duas anteriores estão documentadas
# logo acima (`PRECISAO_NO_PATAMAR_DO_ALTAR`) e logo abaixo
# (`PRECISAO_NO_PONTO_DO_VENDEDOR`): quem ANDA até o ponto e quem CONFERE antes
# de clicar liam números DIFERENTES, escolhidos à parte.
#
#     `_do_sair` .............. andava só se `distancia > 8`
#     `na_posicao_de_clicar` .. clicava se `distancia <= 12` (o default)
#
# E o detalhe que transformou isso em falha intermitente: o waypoint do boss
# (80,-406) fica a **8,06 unidades** daqui. Os 8 do portão passavam 0,06 unidades
# ABAIXO dessa distância.
#
#   * parado exatamente no waypoint do boss -> 8,06 > 8 -> ANDA, e sai da cave;
#   * tendo derivado 1-2 unidades na luta, ex. (84,-405) -> 7,62 -> NÃO anda,
#     e 7,62 <= 12 -> CLICA assim mesmo, de um lugar de onde o clique não pega.
#
# Ou seja: funcionava ou não conforme onde a luta do boss terminasse, sem
# nenhuma mudança de código. Medido no `logs/dev/blazes-dev.jsonl` de
# 13/08/2026: personagem em (84,-405), clique direito em (616,326) repetido, o
# diálogo nunca abrindo, `Não saí da cave (falha 2168)` e subindo.
#
# < 1 para que, no espaço de coordenadas inteiras, só a célula exata passe --
# mesma escolha dos outros dois pontos, e pelo mesmo motivo: as coordenadas de
# tela do `cave_exit_npc` foram medidas COM o personagem em (81,-398).
PRECISAO_NO_PONTO_DA_SAIDA = 2.0
# A reserva por clique, exata: ver `PRECISAO_DA_RESERVA_NO_PATAMAR_DO_ALTAR`.
PRECISAO_DA_RESERVA_NO_PONTO_DA_SAIDA = 0.7

# Orçamento para encostar no ponto da saída. Mesmo desenho do patamar do Altar
# Stone: o passo real é de 1 a 2 unidades e leva 1 a 2 s, e o trecho aqui é
# curto (8 unidades desde o waypoint do boss).
TENTATIVAS_DE_ENCOSTAR_NA_SAIDA = 6
SEGUNDOS_POR_TENTATIVA_NA_SAIDA = 1.8


# Coordenada de onde o personagem PARA para falar com o NPC vendedor (Rich Man),
# em Stone City. Não é onde o NPC está -- é de onde o clique nele acerta.
#
# Era (153,-492); o usuário remediu e mudou para cá. As coordenadas de tela do
# `vendor_npc` foram medidas COM O PERSONAGEM AQUI, então as duas andam juntas:
# mexer nesta sem remedir aquela põe o clique na parede.
POSICAO_DO_VENDEDOR = (158, -494)

# Precisão EXIGIDA no ponto do vendedor, e ela é UMA SÓ.
#
# Mora aqui pela mesma lição de `PRECISAO_NO_PATAMAR_DO_ALTAR`: quem ANDA até o
# ponto (`VendorService.travel_to_vendor`) e quem CONFERE antes de clicar
# (`_open_npc`) precisam ler o mesmo número por construção. Antes eram dois --
# a chegada aceitava 4 unidades e o clique aceitava 12 --, e 12 unidades de
# folga é outro lugar, com o NPC girado na tela.
#
# < 1 para que, no espaço de coordenadas inteiras, só a célula exata passe.
PRECISAO_NO_PONTO_DO_VENDEDOR = 0.7


# ---------------------------------------------------------------------------
# Waypoints
# ---------------------------------------------------------------------------

# `Waypoint` e `_wp` (o `montar`) vivem em `core/rota.py` desde 01/09/2026: a
# chegada do ecossistema HH os transformou em modelo compartilhado, e um
# ecossistema não importa do outro. Os nomes continuam disponíveis AQUI para todo
# o código da BC que já os usa -- ver o cabeçalho de `core/rota.py`.


# Da entrada da cave até o Altar Stone. Medido no jogo, waypoint por waypoint.
#
# ALISADA EM 31/10/2026 pela trilha (`logs/trilha/`, 137 trajetos; pedido do
# usuário: "retas e curvas suaves, sem andar mais que o necessário"). Saíram os
# pontos na MESMA reta dos vizinhos -- (397,64), (350,115), (227,165), (146,-38),
# (276,48), (222,80), (128,0) -- e o "V" (322,156)+(312,178), trocado pelo
# corte pisado (313,160)+(309,164). O outro V, (254,-44), é PAREDE e voltou.
# (382,76)+(373,79) viraram (376,79); (162,168), nunca pisado, virou (163,167).
# Números: `docs/decisoes/navegacao.md`.
CAMINHO_ATE_O_ALTAR: tuple[Waypoint, ...] = _wp([
    (407, 55, "Bewitcher Cave"),
    (376, 79, "Bewitcher Cave"),
    (360, 104, "Centipede Zone"),
    (338, 134, "Centipede Zone"),
    (332, 156, "Centipede Zone"),
    # O corte do "V" antigo, pisado na prova de 31/10/2026. y=163 é PAREDE aqui
    # (o jogo: `Failed to auto-path [(317,158)->(300,163)]` e
    # `[(300,167)->(296,163)]`): o clique no minimapa erra ±1 u, então os
    # pontos ficam no MEIO do chão -- (296,165), não na borda (296,164).
    (313, 160, "Bewitcher Cave"),
    (309, 164, "Bewitcher Cave"),
    (296, 165, "Bewitcher Cave"),
    (277, 164, "Bewitcher Cave"),
    (259, 164, "Bewitcher Cave"),
    (242, 164, "Bewitcher Cave"),
    (208, 164, "Bewitcher Cave"),
    (194, 164, "Bewitcher Cave"),
    (177, 163, "Bewitcher Cave"),
    (163, 167, "Bewitcher Cave"),
    (143, 161, "Bewitcher Cave"),
    (132, 147, "Bewitcher Cave"),
    (120, 132, "Man-eater Tribe"),
    (111, 116, "Man-eater Tribe"),
    (108, 98, "Man-eater Tribe"),
    (97, 81, "Man-eater Tribe"),
    (82, 65, "Bewitcher Cave"),
    (86, 50, "Bewitcher Cave"),
    (99, 40, "Bewitcher Cave"),
    (104, 25, "Bewitcher Cave"),
    (120, 11, "Bewitcher Cave"),
    (132, -4, "Bloodsucker Zone"),
    (160, -74, "Bloodsucker Zone"),
    (170, -89, "Bewitcher Cave"),
    (188, -98, "Bewitcher Cave"),
    (204, -99, "Bewitcher Cave"),
    (224, -92, "Bewitcher Cave"),
    (231, -66, "Bewitcher Cave"),
    # A VOLTA É OBRIGATÓRIA: (231,-66) direto para (282,-74) bate em parede
    # (prova ao vivo de 31/10/2026, conta01 presa 90 s em (231,-66)).
    (254, -44, "Bewitcher Cave"),
    (282, -74, "Bewitcher Cave"),
    # Medido depois, para contornar a geometria antes do Skull Tomb. A reta de
    # (282,-74) direto para (344,-37) bate em parede: o cliente aceita o clique,
    # o personagem não sai do lugar e o detector de travamento dispara. Isso
    # aparece em TODAS as execuções dos logs, sempre neste mesmo waypoint:
    #   "sem progresso indo para (344, -37) (waypoint 43/57, distância 71)"
    # e a chegada custava 10.6s contra 2-3s dos vizinhos. Descer para y=-83
    # primeiro muda o ÂNGULO de aproximação -- a distância continua ~71, então o
    # que resolve não é encurtar o trecho, é sair de trás do obstáculo.
    (290, -83, "Bewitcher Cave"),
    (344, -37, "Skull Tomb"),
    (353, 5, "Skull Tomb"),
    (311, 51, "Secret Altar"),
    (258, 49, "Secret Altar"),
    (258, 80, "Secret Altar"),
    (190, 80, "Secret Altar"),
    (188, 44, "Secret Altar"),
    (200, 46, "Secret Altar"),
    (204, 40, "Secret Altar"),
    (204, 22, "Secret Altar"),
    (242, 22, "Secret Altar"),
    (238, 44, "Secret Altar"),
    (226, 44, "Secret Altar"),
    (220, 44, "Secret Altar"),
    (218, 45, "Secret Altar"),
])

# Dentro do covil, da chegada até o boss.
# A LINHA RETA ENTRE OS MOBS DO SECRET CEMETERY, desenhada pelo usuário (01/11/2026:
# "essa linha reta [tem de] ser seguida à risca para nunca chamar esses mobs"). Eles
# não andam, e quem passa no meio não os chama; PARAR ali dá tempo de chamar. Os pontos
# antigos (156,-406) e (125,-406) saíram: o clique para (156) ia a 4 u dela e, ~0,2 s
# depois, o da troca de waypoint vinha colado, o jogo ignorava, e o personagem parava
# ~0,6 s em (159,-406) até o reclique: 104 de 202 trajetos. Com (158,-406) o clique que
# cai em x~160 já está dentro da tolerância de 3 (conta, a conferir na trilha).
CAMINHO_ATE_O_BOSS: tuple[Waypoint, ...] = _wp([
    (184, -406, "Secret Cemetery"),
    (158, -406, "Secret Cemetery"),
    (132, -406, "Secret Cemetery"),
    (104, -406, "Secret Cemetery"),
])

# Do ponto dos guardas até o boss. Separado porque no meio há uma luta.
CAMINHO_DOS_GUARDAS_AO_BOSS: tuple[Waypoint, ...] = _wp([
    (74, -406, "Secret Cemetery"),
])

# "IR DIRETO AO BOSS" (`bc.matar_guardas` desligado): o mesmo caminho, sem a
# parada em (104,-406), terminando no ponto do boss -- UM trajeto, montado,
# como a rota `gunWitch` + `boss` do RaaskiBot no modo "Standard".
CAMINHO_DIRETO_AO_BOSS: tuple[Waypoint, ...] = CAMINHO_ATE_O_BOSS + _wp([
    (*POSICAO_DO_BOSS, "Secret Cemetery"),
])


def comecar_na_linha(caminho: tuple[Waypoint, ...], pos: tuple[int, int] | None) -> int:
    """Por qual waypoint da linha começar: o primeiro à frente de quem anda para x
    menor. Na retomada, voltar a um ponto já passado atravessaria os mobs de novo.

    Waypoint a até `TOLERANCIA_DA_ROTA` em x já conta como alcançado (21/11/2026):
    a chegada do altar é (187,-405), e mirar em (184,-406) dava um clique de 3 u
    que mal movia o personagem -- 0,4-0,5 s parado até o reclique (trilha)."""
    if pos is None:
        return 0
    return next((i for i, wp in enumerate(caminho) if wp.x < pos[0] - TOLERANCIA_DA_ROTA),
                len(caminho) - 1)

# Do boss até o NPC de saída.
CAMINHO_DO_BOSS_A_SAIDA: tuple[Waypoint, ...] = _wp([
    (81, -398, "Secret Cemetery"),
])


# A que distância de um waypoint da rota (`Navigator.seguir_rota`) ele conta
# como alcançado e o clique vai para o próximo. UMA POR CAVE (pedido do usuário,
# 27/10/2026); 7 é o `navegacao.TOLERANCIA_ROTA` de sempre. 5 -> 3 em 31/10/2026
# (usuário, pela trilha): trocando de waypoint com 4-8 u ainda por andar, o jogo
# ignorou 1,7-4,3% dos cliques (parada de ~0,7 s); com menos de 4 u, 0 de 463.
TOLERANCIA_DA_ROTA = 3

# A/B AO VIVO da tolerância acima (pedido do usuário, 31/10/2026: "testar 3, 5 e 7
# e ver qual roda melhor"). Não vazio, troca a cada `JANELA_DO_RODIZIO` minutos do
# relógio, a mesma para todas as contas (`core.rota.tolerancia_da_rota`); a
# trilha grava a usada em cada trajeto (`tol`). Vazio volta a valer a constante.
# 2ª rodada (31/10/2026, 22h): 3 x MISTA. 5 perdeu em tudo; 7 andava ~1 s mais
# rápido no aberto mas tinha 5x mais rollback na escada, por causa dos
# `WAYPOINTS_EXATOS` usando a base -- agora eles ficam em `TOLERANCIA_DOS_EXATOS`,
# e "7" aqui é 7 no aberto com a escada em 3.
# Resultado (01/11/2026, 1h30 de rodízio): a mista não ganhou -- `ate_o_altar`
# mediana 112,8 s (n=8) contra 107,3 s do 3 (n=6). Rollback real: 0 nas duas (os
# "saltos" contados antes eram picos de UMA leitura da posição, não rollback).
# O 3 ficou pelo tempo; detalhe em `docs/decisoes/navegacao.md`.
TOLERANCIAS_EM_TESTE: tuple[int, ...] = ()
JANELA_DO_RODIZIO = 10   # minutos do relógio por tolerância (não é espera)

# Grava cada coordenada dos trajetos de rota em `logs/trilha/` (`core/trilha.py`;
# pedido do usuário, 31/10/2026). Só mede. A HH liga o mesmo nome.
GRAVAR_TRILHA = True

# Áreas onde a geometria é apertada e a tolerância de waypoint precisa ser
# maior. O Secret Altar é uma pirâmide com escadas: encostar é o normal ali.
AREAS_APERTADAS = frozenset({"Secret Altar", "Man-eater Tribe"})

# Waypoints onde o personagem encosta com frequência, medidos na prática.
WAYPOINTS_PROBLEMATICOS: tuple[tuple[int, int], ...] = (
    (120, 132),    # entrada da Man-eater Tribe, corredor estreito
    (224, -92),    # curva fechada antes da subida
    (190, 45),     # base da escada do Secret Altar
    (205, 26),     # degrau intermediário
    (220, 43),     # patamar do Altar Stone
)

# Waypoints de área apertada que usam a tolerância NORMAL (31/10/2026, trilha):
# com 8, a troca saía a 7-8 u e o jogo a ignorava -- 17 de 41 trajetos pararam
# EM CIMA de (204,40) antes de seguir para (204,22). O personagem chega a 0 u
# dali em todos. Vazio desliga.
#
# (258,80) é o topo do degrau do corredor y=80, e é o ROLLBACK histórico em
# (259-260,69-71): com 8 a troca para (190,80) saía em (260,73), ainda no
# degrau; o cliente andava até (193,72) e o servidor, sem caminho de (260,70)
# até o destino (`Failed to auto-path [(260,70)->(242,71)]`, chat do jogo nas
# runs de 31/10/2026), puxava de volta 7 s de caminho.
WAYPOINTS_EXATOS: frozenset[tuple[int, int]] = frozenset({(204, 40), (258, 80)})
# Fixa, independente da base da rota: A/B de 31/10/2026, com base 5 e 7 os
# EXATOS herdavam 5/7 e voltavam os rollbacks em (200,40)/(200,30) -- 7 e 8
# por 5 e 6 trajetos, contra 0 com 3.
TOLERANCIA_DOS_EXATOS = 3


# ---------------------------------------------------------------------------
# Reconhecimento de onde o personagem está
# ---------------------------------------------------------------------------

# `distancia` vem de `core/rota.py` (importada no topo). Nome curto usado
# internamente neste módulo.
_distancia = distancia


def _todos_os_waypoints() -> tuple[Waypoint, ...]:
    return (CAMINHO_ATE_O_ALTAR + CAMINHO_DIRETO_AO_BOSS
            + CAMINHO_DOS_GUARDAS_AO_BOSS + CAMINHO_DO_BOSS_A_SAIDA
            + (Waypoint(*CHEGADA_NA_CAVE, "Bewitcher Cave"),
               Waypoint(*CHEGADA_NO_COVIL, "Secret Cemetery")))


TODOS_OS_WAYPOINTS: tuple[Waypoint, ...] = _todos_os_waypoints()


# Caixa que contém TODO o interior da cave, com folga.
#
# CALCULADA DOS WAYPOINTS, não digitada à mão. Antes era
# `((55, -420), (440, 195))`, escrito por medição, e isso tinha dois defeitos:
# podia divergir da rota sem ninguém notar, e mexer num waypoint não atualizava a
# caixa. Agora os waypoints são a única fonte -- eles são o próprio interior da
# cave medido passo a passo, então o retângulo que os envolve É a cave.
#
# LIMITAÇÃO HONESTA: coordenada de jogo não é única no mundo -- outras regiões
# também têm pontos aqui dentro. Esta caixa só serve para os lugares que a
# rotina pisa: Stone City (y <= -490), Ghost Din Woods (x ~ 1395) e a cave.
# Nenhum deles conflita. Não use isto como "estou na cave" absoluto; use junto
# com o nome do lugar ou com a última transição conhecida.
FOLGA_DA_CAIXA = 25


def _caixa_dos_waypoints() -> tuple[tuple[int, int], tuple[int, int]]:
    xs = [wp.x for wp in TODOS_OS_WAYPOINTS]
    ys = [wp.y for wp in TODOS_OS_WAYPOINTS]
    return ((min(xs) - FOLGA_DA_CAIXA, min(ys) - FOLGA_DA_CAIXA),
            (max(xs) + FOLGA_DA_CAIXA, max(ys) + FOLGA_DA_CAIXA))


CAIXA_DA_CAVE = _caixa_dos_waypoints()   # ((x min, y min), (x max, y max))

# O X MÁXIMO QUE PODE EXISTIR DENTRO DA CAVE.
#
# Regra dada de fora, e ela vale por si: acima de 500 em X não existe nada dentro
# da cave. O waypoint mais a leste é a chegada, em x=423, então a caixa calculada
# já para bem antes disso -- esta verificação existe para o caso de alguém
# adicionar um waypoint errado e esticar a caixa até onde ela não deveria chegar.
assert CAIXA_DA_CAVE[1][0] <= X_MAXIMO_DENTRO_DA_CAVE, (
    f"a caixa da cave chegou a x={CAIXA_DA_CAVE[1][0]}, além do limite de "
    f"{X_MAXIMO_DENTRO_DA_CAVE}. Algum waypoint está com a coordenada errada."
)


def posicao_esta_na_caixa_da_cave(pos: tuple[int, int] | None) -> bool:
    """A coordenada cai dentro do retângulo que envolve a cave inteira?"""
    if pos is None:
        return False
    (xmin, ymin), (xmax, ymax) = CAIXA_DA_CAVE
    return xmin <= pos[0] <= xmax and ymin <= pos[1] <= ymax


# Folga exigida para a coordenada CONTRADIZER o nome lido da memória. Estar um
# passo fora da caixa não prova nada -- a caixa já tem folga e coordenada de jogo
# tem ruído. Só um afastamento claro autoriza desmentir a memória.
MARGEM_PARA_CONTRADIZER = 40


def x_contradiz_a_cave(pos: tuple[int, int] | None) -> bool:
    """Só a REGRA DO X: acima de 500 não existe cave nenhuma.

    Separada de `posicao_esta_fora_da_cave` porque as duas respondem perguntas
    diferentes e têm consequências diferentes:

      * a caixa responde "não estou na cave", e pode ser satisfeita por Stone
        City (que sai pelo Y);
      * o X responde "não estou na cave E estou na faixa de Ghost Din Woods",
        porque é o único lugar da rotina com X nessa ordem de grandeza. É essa
        precisão a mais que autoriza FORÇAR o nome do lugar para Ghost Din Woods
        quando a memória insiste numa área da cave.

    Nunca responde True sem posição: "não sei" não é "não está".
    """
    return pos is not None and pos[0] > X_MAXIMO_DENTRO_DA_CAVE


# Y a partir do qual se está em Stone City. O número não é escolhido aqui: é o
# que este arquivo já afirmava na caixa da cave ("Stone City (y <= -490)").
# `Y_DE_STONE_CITY`, `NOME_DE_STONE_CITY`, `nome_e_stone_city`,
# `esta_em_stone_city` e `posicao_esta_em_stone_city` vêm de
# `core/stone_city.py` (importados no topo): a cidade é das duas caves.


def posicao_esta_fora_da_cave(pos: tuple[int, int] | None) -> bool:
    """A coordenada AFIRMA que o personagem não está na instância.

    NÃO é o contrário de `posicao_esta_na_caixa_da_cave`. Ali `None` responde
    False porque "não sei" não é "não está"; aqui `None` responde False pelo
    mesmo motivo. As duas perguntas convivem, e nenhuma delas responde "sim"
    sem informação.

    A implicação vale num sentido só, e é isso que torna esta função utilizável
    como veto: estar LONGE da caixa prova que não está na cave, porque a caixa
    contém a instância inteira. Estar dentro da caixa não prova o contrário --
    coordenada de jogo se repete pelo mundo.

    Os dois lugares que a rotina pisa fora da cave passam com folga: a entrada
    em Ghost Din Woods tem x ≈ 1395, quase mil unidades além do limite, e Stone
    City tem y ≈ -500, trinta abaixo dele.
    """
    if pos is None:
        return False

    # A REGRA DO X, explícita. Ela já está contida na caixa (que termina em
    # x=448), mas fica escrita porque é o critério mais simples e mais forte que
    # existe aqui: acima de 500 em X não há cave nenhuma. É o que resolve o caso
    # de arranque -- personagem em (1392,-624) com a memória jurando 'Secret
    # Cemetery'. Deixar a regra visível vale mais que economizar duas linhas.
    if x_contradiz_a_cave(pos):
        return True

    (xmin, ymin), (xmax, ymax) = CAIXA_DA_CAVE
    m = MARGEM_PARA_CONTRADIZER
    return (pos[0] < xmin - m or pos[0] > xmax + m
            or pos[1] < ymin - m or pos[1] > ymax + m)


# `RAIO_DA_AREA` e `NA_ROTA` vêm de `core/rota.py` (importados no topo): a
# retomada de rota subiu para lá com a chegada da HH, e um número lido por dois
# lados mora num lugar só.


def area_da_posicao(pos: tuple[int, int] | None) -> str | None:
    """Área da cave em que esta coordenada cai, pelo waypoint mais próximo."""
    return rota.area_pelo_waypoint_mais_proximo(pos, TODOS_OS_WAYPOINTS)


# ---------------------------------------------------------------------------
# Retomada de rota -- a REGRA mora em `core/rota.py`; aqui só os dados da BC
# ---------------------------------------------------------------------------
#
# `Retomada`, `mais_proximos`, `vizinhos_na_rota` e `como_lista` são importados
# direto do core (topo do arquivo) porque não precisam de dado nenhum da cave. Os
# dois abaixo precisam -- as áreas apertadas e os waypoints problemáticos --, e é
# só isso que estes invólucros fazem.
#
# Por que invólucro e não passar os dados nos nove pontos de chamada da
# navegação: assim a assinatura que a navegação usa não muda, e a `mapa_hh` tem
# um par idêntico com os dados DELA. Um dia, quando a navegação também subir, é
# o mapa que ela recebe que responde -- e nada nos dois lados precisa mudar.


def onde_retomar(
    pos: tuple[int, int] | None,
    caminho: tuple[Waypoint, ...],
    indice_esperado: int = 0,
) -> Retomada:
    """Por qual waypoint a rota deve continuar. Ver `core.rota.onde_retomar`."""
    return rota.onde_retomar(
        pos, caminho, indice_esperado,
        areas_apertadas=AREAS_APERTADAS,
        area_da_posicao=area_da_posicao,
    )


def houve_rollback(
    indice_atual: int,
    pos: tuple[int, int] | None,
    caminho: tuple[Waypoint, ...],
    folga: int = 1,
) -> int | None:
    """O personagem voltou muito na rota? Ver `core.rota.houve_rollback`."""
    return rota.houve_rollback(indice_atual, pos, caminho, folga)


def tolerancia_do_waypoint(wp: Waypoint, base: int, apertada: int) -> int:
    """Tolerância de chegada, maior nas áreas de geometria apertada da BC."""
    if wp.pos in WAYPOINTS_EXATOS:
        return min(base, TOLERANCIA_DOS_EXATOS)
    return rota.tolerancia_do_waypoint(
        wp, base, apertada,
        areas_apertadas=AREAS_APERTADAS,
        problematicos=WAYPOINTS_PROBLEMATICOS,
    )


def descrever(pos: tuple[int, int] | None,
              local_lido: str | None = None) -> str:
    """Uma linha de texto dizendo onde o personagem está. Para o log.

    Junta as duas fontes de propósito: o nome lido da memória e a área deduzida
    da coordenada. Quando as duas discordam, é isso que aparece no log -- e a
    discordância é o sinal mais valioso que existe para depurar a rota.
    """
    if pos is None:
        return f"posição ilegível (memória diz {local_lido or '?'})"
    area = area_da_posicao(pos)
    partes = [f"{pos}"]
    if local_lido:
        partes.append(f"memória={local_lido!r}")
    if area:
        partes.append(f"área por coordenada={area!r}")
    elif posicao_esta_na_caixa_da_cave(pos):
        partes.append("dentro da caixa da cave, mas FORA da rota")
    if local_lido and area and local_lido != area:
        partes.append("DIVERGEM")
    return " | ".join(partes)


# Verificação de sanidade das áreas declaradas: um nome digitado errado aqui
# faria o reconhecimento por coordenada apontar para uma área que não existe no
# catálogo, e a divergência com a memória seria permanente e silenciosa.
_desconhecidas = {wp.area for wp in TODOS_OS_WAYPOINTS} - set(AREAS_BC)
if _desconhecidas:  # pragma: no cover - erro de digitação em tempo de import
    raise RuntimeError(
        f"áreas de waypoint fora do catálogo de lugares: {sorted(_desconhecidas)}"
    )

# O CAMINHO ATÉ O ALTAR TEM QUE TERMINAR EXATAMENTE EM (218,45).
#
# É o único ponto de onde o clique no Altar Stone acerta, e a rota é o que leva o
# personagem até ele. Se alguém acrescentar um waypoint depois deste, ou mexer nas
# coordenadas do último, a travessia passa a terminar num lugar de onde o portal
# não abre -- e o sintoma seria "o portal do altar não confirmou" repetido para
# sempre, sem nada apontando para a causa. Melhor não subir do que farmar assim.
if CAMINHO_ATE_O_ALTAR[-1].pos != ULTIMO_ANTES_DO_ALTAR:  # pragma: no cover
    raise RuntimeError(
        f"o último waypoint até o altar é {CAMINHO_ATE_O_ALTAR[-1].pos} e tinha "
        f"que ser {ULTIMO_ANTES_DO_ALTAR}: é o único ponto de onde o clique no "
        f"Altar Stone funciona."
    )

if CAMINHO_ATE_O_ALTAR[-1].area != "Secret Altar":  # pragma: no cover
    raise RuntimeError(
        f"o último waypoint até o altar está marcado como "
        f"{CAMINHO_ATE_O_ALTAR[-1].area!r} e tinha que ser 'Secret Altar'"
    )
