"""Mapa da HH (Black Wind Camp Dungeon): waypoints, bosses e a rota de chegada.

=========================================================================
DE ONDE VIERAM ESTES NÚMEROS
=========================================================================

Do bot de terceiros em Lua/UoPilot que roda esta cave HOJE, em produção, na
máquina do usuário (`D:\\Versoes do Bot\\OutrosBots\\HH - cave full - ARVV3N`,
módulos `hh.lua` e `farmer.lua`). Eram 66 waypoints medidos passo a passo, cada um
com clique de minimapa calibrado à mão. HOJE TAMBÉM SÃO 66 (65 nos trechos e 1 na
saída), mas não os mesmos: o usuário remediu a rota em 07/09/2026 e mexeu na
entrada do trecho 3 em 10/09 -- ver `tests/test_mapa_hh.CONTAGEM_OFICIAL`.

**ISSO NÃO É PALPITE E NÃO É ARREDONDAMENTO.** É a medição de um bot que
funciona, e é a fonte mais forte disponível sem remedir a cave inteira. A
dissecação completa -- incluindo o que daquele bot foi REPROVADO e não passou --
está em `docs/decisoes/hh.md`.

O que veio da TELA, lido nas capturas do usuário em 01/09/2026 e não do Lua: o
nome da zona externa, o caminho de chegada (Fay -> West Suburb -> Mutual Quest
Woman -> Elite Axe Monk Soldier), a coordenada de conversa e o vendedor.

=========================================================================
POR QUE O CAMINHO MORA NO CÓDIGO E NÃO NA CONFIGURAÇÃO
=========================================================================

Mesmo motivo do `mapa_bc.py`: o caminho é PROPRIEDADE DO JOGO, não preferência
de quem usa. Um waypoint errado não deixa o bot "mais lento" -- ele faz o
personagem bater na parede até o tempo estourar. Na BC, enquanto o caminho morou
no `config.json`, uma rota antiga gravada numa execução anterior continuou sendo
usada depois de a certa ser medida, e era impossível perceber porque tudo parecia
configurado.

=========================================================================
AS ÁREAS DE DENTRO -- MEDIDAS NO LOG EM 26/09/2026
=========================================================================

O bot Lua nunca lê o nome do lugar. Aqui cada waypoint carrega a área que
`Memory.location()` devolve ali: 22.701 leituras do log com a posição dentro da
caixa da cave, votadas pelos nomes lidos a até 6 unidades de cada waypoint.

    Happiness Hall Dungeon ....... a entrada, de (80,42) a (216,186)
    Happiness Hall Visitor Room .. de (232,190) ao boss 1, e o começo do 2
    Happiness Hall Cella ......... de (354,134) a (427,152)
    Happiness Hall Main Hall ..... de (460,152) a (448,184), e o fim do 4
    Happiness Hall Subway ........ de (448,218) ao boss 3, e o começo do 4

A ENTRADA É A EXCEÇÃO: ali o ponteiro devolve o nome de FORA (`Black Wind Camp
Dungeon`), e o rótulo vem da TELA. E O NOME NÃO DECIDE DENTRO OU FORA: ao sair,
a memória segura `Happiness Hall Main Hall` na porta, do lado de fora (2.299 de
2.358 eventos ali). Quem decide é a coordenada. Ver `docs/decisoes/hh.md` §9.
"""
from __future__ import annotations

from ...core import lugares, rota, stone_city
from ...core.cave_ids import MAPA_DA_HH_E_DO_LW

# REEXPORTAÇÃO PROPOSITAL (a forma `X as X` é o que diz isso ao ruff): a HH
# chama estes nomes por `mapa_hh.`, igual à BC por `mapa_bc.`. A regra mora em
# `core/rota.py`; aqui ficam só os dados desta cave.
from ...core.rota import Retomada as Retomada
from ...core.rota import Waypoint as Waypoint
from ...core.rota import distancia as distancia
from ...core.rota import mais_proximos as mais_proximos
from ...core.rota import montar as _wp
from ...core.rota import vizinhos_na_rota as vizinhos_na_rota
from ...core.zones import MAP_DISTANCE_THRESHOLD

# ---------------------------------------------------------------------------
# Nomes de lugar
# ---------------------------------------------------------------------------

# A zona de FORA da cave, lida da tela em 01/09/2026 (o rótulo do canto superior
# direito do cliente). É onde ficam o NPC de entrada e o vendedor. O LW tem o mesmo.
LUGAR_FORA_DA_HH = MAPA_DA_HH_E_DO_LW

# O grupo do painel de arredores naquele lugar. Serve para conferir que o painel
# abriu no lugar certo antes de confiar no resultado da busca.
GRUPO_DOS_ARREDORES = "Outside Black Wind Camp"

# O QUE "HH" SIGNIFICA: **Happiness Hall**.
#
# Lido no link do diálogo do NPC da entrada em 03/09/2026 -- "Enter Happiness
# Hall". A sigla é do usuário e do bot em Lua; o jogo escreve o nome inteiro
# nesse link, e em nenhum outro lugar.
#
# NÃO É O NOME DO LUGAR. A ZONA se chama `Black Wind Camp Dungeon`;
# `Happiness Hall` é o nome da INSTÂNCIA, e dentro dela cada sala se chama
# `Happiness Hall <sala>` (ver o cabeçalho e `lugares.AREAS_HH`).
NOME_DA_INSTANCIA = "Happiness Hall"

# Marcador de área NÃO medida. Nenhum waypoint o carrega desde 26/09/2026; fica
# para o waypoint novo que nascer sem medição -- feio e visível de propósito.
AREA_INTERNA_NAO_MEDIDA = "HH (área não medida)"

# AS ÁREAS DE DENTRO (a medição está no cabeçalho). As quatro salas são o que
# `Memory.location()` devolve, e moram no catálogo (`lugares.AREAS_HH`) para
# existir uma grafia só. A da CHEGADA é o rótulo da TELA, lido no print do
# usuário de 03/09/2026: ali o ponteiro devolve o nome de fora. Em 03/09 só a
# entrada tinha sido vista, e dela saiu a conclusão errada de que o ponteiro
# nunca dava nome de sala -- a sala só aparece depois de pisar nela.
ROTULO_DE_TELA_DA_CHEGADA = "Happiness Hall Dungeon"
(AREA_DA_VISITOR_ROOM, AREA_DA_CELLA, AREA_DA_SAIDA,
 AREA_DO_SUBWAY) = lugares.AREAS_HH


# ---------------------------------------------------------------------------
# A rota de CHEGADA -- Stone City até o NPC da entrada
# ---------------------------------------------------------------------------
#
# O bot Lua NÃO faz esta rota: ele clica o traço de missão em (743, 251) e assume
# que o personagem já está por perto -- só funciona porque o usuário posiciona o
# personagem à mão antes de ligar o script. O caminho abaixo é o que o usuário
# ditou e as capturas confirmaram.

# O MESMO NPC de transporte da BC. Par (texto de busca, nome para confirmar).
NPC_DE_TRANSPORTE = ("Fay", "Transport Fay")

# O destino no diálogo do Fay. **SÓ APARECE ROLANDO A LISTA ATÉ O FIM.**
#
# É a diferença que mais importa contra a BC: `Ghost Din Woods` (Need 7, nível
# 48) está na parte visível do diálogo, e `West Suburb of Stone City` (Need 5,
# nível 20) não está -- sem rolar, a lista mostra de `Sky Village` a `Star Town`.
# Procurar o template sem rolar nunca acha, e desistir em 3 tentativas é o
# comportamento de `clicar_link`. Logo: rolar é um PASSO, não um detalhe.
#
# E a rolagem tem de ser conferida pelo APARECIMENTO DO LINK, nunca por um número
# fixo de cliques na seta -- clique cego na seta é exatamente o vício do bot Lua
# (`miniMapMinimize`: 5 cliques de 500 ms, incondicional, toda run).
DESTINO_DO_TRANSPORTE = "West Suburb of Stone City"

# O NPC que o painel de arredores encontra depois do teleporte. Ele fica em
# (-358, -288); é o pathfinding do JOGO que caminha até lá, e é por isso que não
# existem waypoints medidos deste trecho -- não precisam existir.
NPC_PARA_BUSCAR = ("Mutual", "Mutual Quest Woman")
POSICAO_DA_MUTUAL = (-358, -288)

# A COORDENADA DE CONVERSA. Daqui o personagem fica de frente para o NPC da
# entrada.
#
# O painel de arredores caminha até PERTO (aceita folga por construção), e clicar
# de onde ele largar é o defeito já medido na BC em 25/08/2026: a 2 passos, o
# clique do NPC caiu no White Eagle que estava no caminho, o diálogo não abriu, e
# a rotina concluiu a coisa errada. Então: **não se clica de fora do ponto.**
#
# MEDIDA NA TELA em 03/09/2026, e não mais ditada de memória: o rótulo do canto
# superior direito do print da entrada (`data/templates/entrada/completa2.png`,
# com o diálogo do Elite Axe Monk Soldier aberto) diz
# `Black Wind Camp Dungeon [-342,-288]`.
#
# CONFIRMAÇÃO CRUZADA: o bot Lua usa `entrance = {-342, -286}`, a 2 unidades
# daqui. A medição da tela e o bot que roda hoje concordam.
PONTO_DA_ENTRADA = (-342, -288)

# O ponto de onde se vende, no `Roaming Apothecary`.
#
# NÃO É O DA ENTRADA -- são dois pontos a ~6 unidades um do outro, e o bot ANDA
# de um para o outro. Medido pelo usuário em 09/09/2026: *"o personagem precisa
# andar até a coordenada X e Y -343, -294 para poder vender os itens e depois ir
# para o -342,-288 para entrar"*. Era o MESMO ponto até então (§29).
#
# A ORDEM É INEGOCIÁVEL: vende AQUI, depois volta para `PONTO_DA_ENTRADA` --
# `tentar_entrar_na_hh` recusa o clique de fora da entrada (folga de 1,5), então
# entrar sem voltar seria a rajada inteira sem um clique sair. Quem faz a volta é
# `HHRoutine._vender_e_limpar_na_largada`.
PONTO_DA_VENDA = (-343, -294)

# Folga aceita para considerar que já se está no ponto de conversa.
PRECISAO_NO_PONTO_DA_ENTRADA = 1.5

# A que distância de um waypoint da rota (`Navigator.seguir_rota`) ele conta
# como alcançado e o clique vai para o próximo. UMA POR CAVE (pedido do usuário,
# 27/10/2026). 3 é TESTE do usuário; era o 7 comum (`navegacao.TOLERANCIA_ROTA`).
# O waypoint de `WAYPOINTS_PROBLEMATICOS` continua com 8 (`TRICKY_TOLERANCE`).
TOLERANCIA_DA_ROTA = 3

# Grava cada coordenada e a flag de combate dos trajetos em `logs/trilha/`
# (`core/trilha.py`; pedido do usuário, 03/11/2026, para limpar a run). Só mede.
GRAVAR_TRILHA = True

# O NPC com quem se fala para entrar na cave.
NPC_DA_ENTRADA = "Elite Axe Monk Soldier"

# O vendedor, do lado de FORA da cave. Nível 30.
#
# É a venda da BC com outro NPC: a janela é a mesma (mesma moldura, mesma grade,
# mesma paginação 1/3, mesmo par Sell/Cancel), então a máquina de vender vale sem
# alteração -- muda o texto de busca e o link. Por isso isto é dado de rota, e
# não um módulo de venda novo.
NPC_VENDEDOR = ("Roaming", "Roaming Apothecary")

# Ponto de spawn DENTRO da cave, logo depois de entrar.
#
# Vem do Lua (`insidexY = {55, 33}`) e NÃO foi conferido na tela. É por ele que o
# bot reconhece "já estou dentro" sem tentar entrar de novo -- o mesmo papel do
# `SITUAR` da BC. Enquanto não for medido, quem usar isto trata como indício e
# confirma pela caixa da cave, não como igualdade exata.
CHEGADA_NA_HH = (55, 33)


# ---------------------------------------------------------------------------
# Os quatro bosses
# ---------------------------------------------------------------------------
#
# Os RÓTULOS vêm dos comentários do `hh.lua`. **Eles NÃO estão medidos**: o bot
# Lua nunca compara nome de alvo, então nenhum destes nomes foi lido do jogo. O
# usuário confirmou que são os certos, então entram como ESPERADO e a leitura de
# `TargetHybrid` confirma no primeiro contato. Divergência é log, nunca bloqueio.

BOSS_1 = "Fa-Yuan"
BOSS_2 = "Dupla"              # dois bosses juntos
BOSS_3 = "Green Robmaster"
BOSS_4 = "Purple"             # o último

# "Vários", quando o ponto não tem um número fixo de alvos.
#
# É o caso dos pontos de MOB RANGED: o que espera lá é um punhado deles, e a
# luta acaba quando a flag de combate baixa, não quando um alvo conhecido morre.
VARIOS = -1

# ONDE A AoE NÃO FUNCIONA, e por quê.
#
# Regra do usuário, 03/09/2026: *"no primeiro boss e no 3 (Green Robmaster) tem
# mobs ranged, então o AOE não irá funcionar, de resto pode usar o AOE sem
# problemas"*. A skill de área do bot é de curta distância; mob ranged fica
# parado longe atirando, e a área passa embaixo dele sem tocar em nada.
#
# Não é economia de tecla: girar AoE contra quem está fora do alcance é gastar
# o tempo da rotação sem dano nenhum, e a luta se arrasta até o teto.
PONTOS_SEM_AOE: frozenset[str] = frozenset({BOSS_1, BOSS_3})


# ONDE OS MOBS BLOQUEIAM A PASSAGEM.
#
# Vem do bot em Lua, e ele para nesse ponto em dois lugares diferentes:
# `travel.lua` (*"em 232,188 matando os mobs que bloqueiam"*) e `hh.lua`
# (*"ataca mobs em 232,188 até não ter alvo, depois senta"*).
#
# NÃO É O MESMO QUE `WAYPOINTS_PROBLEMATICOS`: aquele alarga a tolerância de
# chegada de pontos onde a geometria não deixa encostar. Este é sobre MOBS.
#
# A DIFERENÇA CONTRA O LUA, e ela é medida: ele mata ali sempre que está a pé,
# porque não lê a flag de combate. Nós lemos -- então só paramos se o combate
# JÁ começou, e o ponto não custa nada na volta em que está limpo, que é a
# maioria delas.
#
# ANDA JUNTO COM A ROTA (comparação EXATA, em `bloqueia_a_passagem`): era
# (232,188) até o usuário passar o waypoint para (232,190) em 18/09/2026.
WAYPOINTS_QUE_BLOQUEIAM: tuple[tuple[int, int], ...] = ((232, 190),)


def bloqueia_a_passagem(pos: tuple[int, int]) -> bool:
    """Este waypoint é um dos que costumam ter mob barrando o caminho?"""
    return tuple(pos) in WAYPOINTS_QUE_BLOQUEIAM


def usa_aoe(rotulo: str) -> bool:
    """A skill de área serve neste ponto?"""
    return rotulo not in PONTOS_SEM_AOE


def e_pacote_de_mobs(rotulo: str) -> bool:
    """O ponto é um PACOTE de mobs, e não um boss (ou dois) conhecido?

    O laço da luta é o mesmo para os quatro pontos desde 25/10/2026 (todo boss
    da HH vem com mobs), alvo parado inteiro incluído. O que muda é só o
    rótulo do log ("o pacote do ...").
    """
    return ALVOS_POR_PONTO.get(rotulo, 1) == VARIOS


# QUANTOS ALVOS tem cada ponto de boss.
#
# O `hh.lua` chama o segundo de "Dupla" e o comentário diz "dupla de boss" --
# são DOIS no mesmo ponto. Isso muda o combate: matar o primeiro não encerra a
# luta, e sem um TAB depois da morte o segundo nunca é adquirido. É o mesmo
# mecanismo que a fase dos guardas da Bewitcher Cave usa
# (`combate.TABS_NOS_GUARDAS`).
#
# Conta os BOSSES, não os mobs: todo ponto da HH tem mobs comuns em volta
# (usuário, 25/10/2026), e por isso os quatro trocam de alvo a cada morte.
ALVOS_POR_PONTO: dict[str, int] = {
    # MOBS RANGED, em número indeterminado -- medido pelo usuário no jogo em
    # 03/09/2026. O rótulo "Fa-Yuan" veio do comentário do bot em Lua e ficou
    # como NOME DO PONTO; o que espera lá não é um boss único.
    BOSS_1: VARIOS,
    BOSS_2: 2,
    # Idem: o "Green Robmaster" do Lua é um ponto de mobs ranged.
    BOSS_3: VARIOS,
    BOSS_4: 1,
}

# Quantos TABs dar depois de cada morte, num ponto com mais de um alvo.
#
# DOIS e não um: o primeiro pode pegar o cadáver que ainda está selecionado. É o
# mesmo motivo de `TABS_NOS_GUARDAS` ser 3 para quatro Gun Witch.
TABS_ENTRE_OS_ALVOS_DO_PONTO = 2

# Orçamento de TAB num ponto de PACOTE (número indeterminado de mobs).
#
# NÃO É TETO -- `combate.TAB_ATE_SAIR_DE_COMBATE_NOS_GUARDAS` mantém a troca
# liberada enquanto a flag de combate estiver alta. Este número é o PISO que
# liga o ramo de "morreu, troca de alvo" dentro do laço de ataque; quem encerra
# a fase é a saída de combate, não a contagem.
#
# Vale o mesmo `2` da Dupla de propósito: um piso maior não compra nada (a flag
# já libera), e um piso zero desligaria a troca -- que é justamente o defeito
# que a mudança de 06/09/2026 corrigiu.
TABS_NO_PACOTE = TABS_ENTRE_OS_ALVOS_DO_PONTO


# ONDE O BOT PARA PARA LUTAR: o último waypoint do trecho correspondente.
#
# Não confundir com a coordenada do BOSS. Nos comentários do `hh.lua` o autor
# anotou "Boss 1: Fa-Yuan (273, 138)" e "Boss 2: Dupla (410, 135)", mas os
# trechos terminam 2,24 unidades antes -- em (271, 137) e (408, 136). Nos bosses
# 3 e 4 os dois valores coincidem.
#
# QUEM MANDA É O WAYPOINT, e a diferença tem explicação simples: a anotação é
# onde o boss ESTÁ, e o waypoint é de onde se bate nele. Usar a anotação como
# destino mandaria o bot tentar entrar dentro do boss, que é o tipo de clique
# que não produz movimento e acorda o detector de travamento sem haver trava.

# A anotação do bot Lua, guardada porque é a única pista de onde o boss está de
# verdade -- útil no dia em que a leitura de entidades por perto entrar na HH.
COORDENADA_ANOTADA_NO_LUA = {
    BOSS_1: (273, 138),
    BOSS_2: (410, 135),
    BOSS_3: (551, 192),
    BOSS_4: (527, 108),
}

# Depois de matar o boss 1, o bot volta a este ponto antes de seguir.
#
# NÃO É ATALHO, e o comentário do Lua explica por quê: *"a cave e sinuosa, o
# atalho direto pra 274,139 caia na parede e travava o char"* (`hh.lua:283`).
PONTO_DEPOIS_DO_BOSS_1 = (274, 139)

# Onde a Fada estaciona durante a luta do boss, no modo HH+Fada.
# Adicionado na V1.2 do bot Lua ("Adicionado posição fixa da fada no boss").
POSICAO_DA_FADA_NO_BOSS = (185, 133)


# ---------------------------------------------------------------------------
# Os waypoints
# ---------------------------------------------------------------------------
#
# Cada linha é `(x, y, área, clique_calibrado)`. O quarto item é o `via` do Lua:
# RESERVA, para quando o motor de navegação desistir. Ver `core/rota.py`.

_E, _V, _C, _M, _S = (ROTULO_DE_TELA_DA_CHEGADA, AREA_DA_VISITOR_ROOM,
                      AREA_DA_CELLA, AREA_DA_SAIDA, AREA_DO_SUBWAY)

# Da chegada dentro da cave até o boss 1 (Fa-Yuan).
CAMINHO_ATE_O_BOSS_1: tuple[Waypoint, ...] = _wp([
    (80, 42, _E),
    (107, 47, _E),
    (124, 49, _E),
    (141, 75, _E),
    (165, 82, _E),
    (188, 104, _E),
    (188, 140, _E),
    (188, 176, _E),
    (216, 186, _E),
    (232, 190, _V),
    (250, 190, _V),
    (274, 190, _V),
    (280, 172, _V),
    (300, 176, _V),
    (300, 204, _V),
    (316, 204, _V),
    (320, 184, _V),
    (322, 166, _V),
    (322, 142, _V),
    (300, 141, _V),
    (282, 138, _V),
    (272, 136, _V),
])

# Do boss 1 até o boss 2 (a dupla). Cliques calibrados manualmente.
CAMINHO_ATE_O_BOSS_2: tuple[Waypoint, ...] = _wp([
    (288, 139, _V),
    (306, 140, _V),
    (316, 142, _V),
    (336, 134, _V),
    (354, 134, _C),
    (366, 136, _C),
    (368, 162, _C),
    (368, 173, _C),
    (368, 192, _C),
    (379, 190, _C),
    # A ESQUERDA DO SALÃO (usuário, 03/11/2026): evita os mobs do outro lado. x=383 e
    # não o 384 do desenho: os pilares ocupam x=385-386, e assim a folga é 2 (grade
    # de colisão, `docs/decisoes/hh.md`). De (383,158) corta em diagonal até (398,150):
    # 8 u a menos que o canto. Antes: (392,190) e (390,150).
    (383, 190, _C),
    (383, 158, _C),
    (398, 150, _C),
    (408, 148, _C,),
    (408, 128, _C,),
])

# Do boss 2 até o boss 3 (Green Robmaster).
CAMINHO_ATE_O_BOSS_3: tuple[Waypoint, ...] = _wp([
    # (414,136) É A TERCEIRA VERSÃO desta entrada, medida em 10/09/2026 porque
    # "começou a travar". A anterior, (420,136), ficava a 6,3 do ponto seguinte
    # -- dentro da tolerância de chegada (7) --, e esta está a 12,2.
    (412, 136, _C),
    (426, 136, _C),
    (427, 152, _C),
    (460, 152, _M),
    (458, 168, _M),
    (448, 184, _M),
    (448, 218, _S),
    (484, 218, _S),
    (516, 212, _S),
    (544, 196, _S),
    (552, 188, _S),
])

# Do boss 3 até o boss 4 (Purple). ANDA PARA TRÁS no começo: o trecho volta
# sobre o caminho do boss 3 antes de subir. Não é erro de medição.
CAMINHO_ATE_O_BOSS_4: tuple[Waypoint, ...] = _wp([
    (524, 208, _S),
    (490, 216, _S),
    (454, 220, _S),
    (448, 212, _S),
    (448, 184, _M),
    (448, 174, _M),
    (462, 168, _M),
    (462, 150, _M),
    (448, 138, _M),
    (448, 114, _M),
    (460, 108, _M),
    (473, 103, _M),
    (478, 108, _M),
    (508, 108, _M),
    (526, 108, _M),
])

# Do boss 4 até o ponto de onde se sai da cave pelo NPC.
# O NPC QUE TIRA DA CAVE, e o que ele responde.
#
# MEDIDO pelo usuário em 03/09/2026, no print do ponto de saída: o diálogo se
# chama "Servant Child" e o texto é *"Don't beat me. I'm just a servant of here,
# if you want to leave here, I can help you..."*, com o link verde
# "Leave Happiness Hall".
#
# O bot em Lua não tem o nome: ele dá TRÊS cliques direitos às cegas em alturas
# diferentes (`farmer.exitCave`) porque não sabe ler a tela. Nós lemos.
NPC_DA_SAIDA = "Servant Child"

# DE ONDE SE FALA COM ELE. Remedido pelo usuário em 04/09/2026: era (529,119),
# passou a (527,124) porque dali a MONTARIA do personagem não fica na frente do
# NPC. O clique é posicional na cena 3D, então mover o ponto move o clique --
# os dois foram remedidos juntos (ver `coords.hh_exit_npc`).
PONTO_DA_SAIDA = (527, 124)

# COM QUE PRECISÃO É PRECISO ESTAR NELE ANTES DE CLICAR.
#
# Era PRECISAO_NO_PONTO_DA_ENTRADA (1.5). Com ClientGate + clicar_link na saída,
# o personagem perto já basta: 3.0.
PRECISAO_NO_PONTO_DA_SAIDA = 3.0

# ONDE O PERSONAGEM APARECE DEPOIS DE SAIR.
#
# É o mesmo ponto da porta -- sair devolve o personagem para a frente da cave,
# que é o que faz a run seguinte começar sem viagem. O Lua confirma pelo mesmo
# par (`farmer.exitCave`: `local outside = {-342, -288}`).
PONTO_FORA_DA_HH = PONTO_DA_ENTRADA

# A SAÍDA É A PÉ (usuário, 03/11/2026), como na BC: o NPC atende com a flag alta, e
# montar para andar 16 u e descer para falar só custava tempo. A montaria volta
# fora da cave, no trajeto seguinte. False = monta, matando antes se em batalha.
SAIDA_A_PE = True


CAMINHO_ATE_A_SAIDA: tuple[Waypoint, ...] = _wp([
    # A PRIMEIRA ÁREA MEDIDA (03/09/2026, print do usuário); o log de 26/09
    # confirma `Happiness Hall Main Hall` nas 970 leituras daqui. O par exato
    # mudou de (529,119) para (527,124) em 04/09/2026 -- ver `PONTO_DA_SAIDA`.
    (*PONTO_DA_SAIDA, AREA_DA_SAIDA),
])

# Os quatro trechos na ordem em que são percorridos, com o rótulo do boss que
# fecha cada um. É esta tupla que a rotina percorre -- e é ela que garante que
# adicionar um quinto boss é uma linha aqui, não um `if` novo na máquina de
# estados.
# O PONTO DE LUTA DE CADA TRECHO É O ÚLTIMO WAYPOINT DELE, e agora isso é
# DERIVADO em vez de declarado duas vezes.
#
# POR QUE DERIVADO, E NÃO DECLARADO (04 e 07/09/2026)
#
# Havia `POSICAO_DO_BOSS_1..4` escritos à mão, separados dos caminhos. Eles
# divergiram DUAS vezes quando o usuário ajustou waypoints no jogo:
#
#   04/09  um waypoint comentado deixou o ponto do trecho 1 apontando para uma
#          coordenada que já não existia na rota;
#   07/09  os ajustes de (271,137)->(272,136), (408,136)->(408,131) e
#          (527,108)->(526,108) deixaram três pontos 1,4 / 5,0 / 1,0 unidades
#          atrás do fim do caminho.
#
# NENHUMA DAS DUAS APARECEU COMO ERRO -- as diferenças cabiam na tolerância de
# chegada, então o sintoma era comportamento estranho no jogo, não exceção.
#
# Um número lido por dois lados mora num lugar só. O lugar é o CAMINHO: ele é o
# que o usuário edita quando remede a rota no jogo.
def _fim_do_caminho(caminho: tuple[Waypoint, ...]) -> tuple[int, int]:
    """O ponto de luta de um trecho: o último waypoint dele."""
    return caminho[-1].pos


TRECHOS_DOS_BOSSES: tuple[tuple[str, tuple[Waypoint, ...], tuple[int, int]], ...] = (
    (BOSS_1, CAMINHO_ATE_O_BOSS_1,
     _fim_do_caminho(CAMINHO_ATE_O_BOSS_1)),
    (BOSS_2, CAMINHO_ATE_O_BOSS_2,
     _fim_do_caminho(CAMINHO_ATE_O_BOSS_2)),
    (BOSS_3, CAMINHO_ATE_O_BOSS_3,
     _fim_do_caminho(CAMINHO_ATE_O_BOSS_3)),
    (BOSS_4, CAMINHO_ATE_O_BOSS_4,
     _fim_do_caminho(CAMINHO_ATE_O_BOSS_4)),
)


def _todos_os_waypoints() -> tuple[Waypoint, ...]:
    return (CAMINHO_ATE_O_BOSS_1 + CAMINHO_ATE_O_BOSS_2
            + CAMINHO_ATE_O_BOSS_3 + CAMINHO_ATE_O_BOSS_4
            + CAMINHO_ATE_A_SAIDA)


TODOS_OS_WAYPOINTS: tuple[Waypoint, ...] = _todos_os_waypoints()


# ---------------------------------------------------------------------------
# Os limites úteis do minimapa
# ---------------------------------------------------------------------------
#
# `travel.lua:37` recusa clique fora de 895..965 em X e 75..158 em Y, encurtando
# o passo pela metade até caber. Mas esse corte vale só para o clique CALCULADO:
# os `via` são calibrados à mão e podem passar por fora dele.
LIMITES_DO_MINIMAPA = ((895, 965), (75, 158))

# Os `via` que fogem da caixa acima. VAZIO desde 16/09/2026.
#
# Eram DOIS, (893, 101) e (890, 107), no começo do trecho do boss 4 -- aquele
# trecho anda PARA TRÁS sobre o caminho do boss 3, e um passo para trás no
# minimapa cai à esquerda do centro. Os dois saíram junto com os `via` que a
# remedição deixou órfãos (ver o cabeçalho do `via` em `core/rota.py`).
#
# A LISTA CONTINUA EXISTINDO porque a exceção é legítima e volta com a próxima
# calibração de um trecho que anda para trás. Vazia ela também é resposta: hoje
# nenhum `via` precisa passar cru pelo corte.
VIA_FORA_DOS_LIMITES: tuple[tuple[int, int], ...] = ()


# Waypoints onde o caminho fica bloqueado por mob, medidos na prática.
#
# O ponto é tratado como caso especial em DOIS lugares do bot Lua
# (`hh.lua:280` e `travel.lua:91`): é onde os mobs seguram o personagem e ele
# fica parado sem conseguir andar. O Lua resolve matando o que estiver ali.
#
# ELE ANDA JUNTO COM A ROTA, e a comparação é EXATA (`w in problematicos`, em
# `navegacao.follow_path`): duas unidades bastam para a tolerância larga deste
# ponto deixar de ser aplicada, em silêncio e sem erro nenhum.
WAYPOINTS_PROBLEMATICOS: tuple[tuple[int, int], ...] = (
    (232, 190),
    # Trecho 3, waypoint 10/11 (07/11/2026): o conta01 para em (540, 198), a 4-5 u,
    # em 36 de 100 passagens (p90 4,6 s) até o "sem progresso" relançar.
    (544, 196),
)


# ---------------------------------------------------------------------------
# A caixa que envolve o interior da cave
# ---------------------------------------------------------------------------
#
# CALCULADA DOS WAYPOINTS, nunca digitada à mão -- mesma regra do `mapa_bc`:
# waypoint e caixa não podem divergir sem ninguém notar.

FOLGA_DA_CAIXA = 25


def _caixa_dos_waypoints() -> tuple[tuple[int, int], tuple[int, int]]:
    # COM O PONTO DE CHEGADA (27/10/2026): sem ele o x mínimo era 80 - 25 = 55,
    # a chegada (55,33) ficava NA BORDA, e a conta parada em (53,35) -- dentro
    # da cave -- era lida como "longe" na largada e gastava 10 Guild Tokens.
    # A BC já conta a chegada na caixa (`mapa_bc._todos_os_waypoints`).
    pontos = [(wp.x, wp.y) for wp in TODOS_OS_WAYPOINTS] + [CHEGADA_NA_HH]
    xs = [x for x, _ in pontos]
    ys = [y for _, y in pontos]
    return ((min(xs) - FOLGA_DA_CAIXA, min(ys) - FOLGA_DA_CAIXA),
            (max(xs) + FOLGA_DA_CAIXA, max(ys) + FOLGA_DA_CAIXA))


CAIXA_DA_HH = _caixa_dos_waypoints()   # ((x min, y min), (x max, y max))


def posicao_esta_na_caixa_da_hh(pos: tuple[int, int] | None) -> bool:
    """A coordenada cai dentro do retângulo que envolve a cave inteira?"""
    if pos is None:
        return False
    (xmin, ymin), (xmax, ymax) = CAIXA_DA_HH
    return xmin <= pos[0] <= xmax and ymin <= pos[1] <= ymax


# QUÃO PERTO DE (55,33) AINDA CONTA COMO "ACABEI DE ENTRAR".
#
# A entrada sempre deposita no mesmo par -- é padrão do jogo, confirmado pelo
# usuário em 03/09/2026 -- e o log leu (55,34) um segundo depois. O primeiro
# waypoint da rota fica a 26 unidades (80,42), então qualquer régua abaixo disso
# separa "acabei de entrar" de "já estou andando pela cave".
#
# `rota.NA_ROTA` é a régua que o `core/rota.py` já usa para separar "escorreguei
# um pouco" de "saí da rota". É a mesma pergunta, e uma régua só evita
# divergência muda. Número novo, nenhum.
TOLERANCIA_DA_CHEGADA = rota.NA_ROTA


# ONDE A FAY DEPOSITA. Medido pelo usuário em 04/09/2026.
#
# NÃO É PORTÃO DE DECISÃO, e é por isso que fica só documentado: o usuário foi
# explícito -- *"é importante que se eu já tiver nessa localização você faça o
# dali pra frente, MESMO QUE O X E Y NÃO ESTEJA CERTO"*. Quem decide a etapa
# ali é o NOME do lugar; a coordenada varia porque o teleporte espalha.
CHEGADA_DA_FAY = (-255, -484)

# O CAMINHO ATÉ DE ONDE SE ABRE O PAINEL DE ARREDORES, depois do teleporte.
#
# Medido pelo usuário em 08/09/2026, e ele acrescentou o segundo ponto no mesmo
# dia: *"apos isso voce vai para as coordenadas X: -292, Y: -496, ai sim voce
# ira usar o Surroundings e filtrar pelo Mutual"*.
#
# POR QUE UM CAMINHO, E NÃO UM PONTO: o teleporte ESPALHA a chegada, e o painel
# de arredores é clique POSICIONAL -- abrir de onde o teleporte largou dá
# resultado diferente a cada run. E são DOIS porque um clique de minimapa
# alcança ~17,6 unidades (`zones.ALCANCE_DO_MINIMAPA`) e daqui até (-292,-496)
# há 25,3: trajeto longo em linha reta é onde o personagem encosta na geometria.
#
# LISTA ORDENADA de propósito: um terceiro ponto é uma linha de DADO aqui.
CAMINHO_ATE_OS_ARREDORES: tuple[tuple[int, int], ...] = (
    (-268, -488),
    (-292, -496),
)

# Com que precisão é preciso estar em cada um deles.
#
# FOLGADA de propósito, e diferente da precisão da porta (1,5): aqui o ponto não
# protege um clique na CENA 3D -- protege a abertura de um PAINEL, que não
# depende de onde exatamente o personagem está, só de ele estar na região certa
# do mapa. Apertar aqui custaria tentativas de reposicionamento por nada.
PRECISAO_PARA_ABRIR_OS_ARREDORES = 12


# ===========================================================================
# EM QUE ETAPA DA VIAGEM O PERSONAGEM ESTÁ
# ===========================================================================
#
# A pergunta é "de onde eu continuo", e ela tem de ser respondida por NOME E
# COORDENADA juntos -- regra do usuário, 04/09/2026: *"é importante verificar a
# localização por ponteiro e a coordenada por ponteiro, fazer a verificação
# dupla para saber onde está e de onde deve começar o bot, pois tem coisas que
# não fazem sentido dependendo da localização"*.
#
# POR QUE NENHUM DOS DOIS BASTA SOZINHO:
#
#   * O NOME NÃO SEPARA DENTRO DE FORA. Medido no log de 03/09/2026:
#     `Memory.location()` devolve `Black Wind Camp Dungeon` tanto em (-343,-288)
#     quanto em (55,33). Em 673 menções do log é a única string. Os nomes
#     `Happiness Hall Dungeon` e `Happiness Hall Main Hall` que aparecem no
#     canto da TELA não são o que o ponteiro devolve.
#   * A COORDENADA NÃO SEPARA AS ETAPAS DE FORA. West Suburb e a vizinhança da
#     cave são regiões distintas do mundo, e o teleporte da Fay espalha o ponto
#     de chegada -- por isso o usuário mandou decidir por nome ali.
#
# A DIVISÃO DE TRABALHO, então: a COORDENADA responde "dentro ou fora" (é a
# leitura que nunca falhou em nenhum log, inclusive nos episódios de nome
# preso), e o NOME responde "quão longe da cave eu estou, do lado de fora".

ETAPA_DENTRO = "dentro da cave"
ETAPA_NA_PORTA = "na porta da cave"
ETAPA_NA_VIZINHANCA = "já passei do teleporte"
ETAPA_PERTO_DA_CAVE = "perto da cave"
ETAPA_LONGE = "longe, viagem completa"

# OS LUGARES ENTRE OS ARREDORES E A PORTA, medidos em `data/mundo.jsonl` (as
# ligações de área da conta01, 4 viagens): Stone City -> West Suburb of Stone
# City -> Outside Black Wind Camp -> Black Wind Camp -> Black Wind Camp Dungeon
# (a porta). `Black Wind Camp` fica a 53-206 unidades da porta. `Happiness Hall
# Main Hall` é o nome de DENTRO que fica preso ao sair (as 186 leituras dele com
# X negativo estão a até 6 unidades da porta). Daqui se VOLTA para a porta --
# minimapa ou arredores -- e nunca se refaz a viagem (usuário, 31/10/2026).
LUGARES_PERTO_DA_CAVE: frozenset[str] = frozenset({
    "Black Wind Camp", "Black Wind Camp Dungeon", "Happiness Hall Main Hall",
})

# Os lugares de onde NÃO é preciso usar a Fay -- o personagem já está do outro
# lado do teleporte e o painel de arredores alcança a cave.
#
# `West Suburb of Stone City` é onde a Fay deposita; `Outside Black Wind Camp`
# fica mais perto ainda. Os dois levam à MESMA ação (arredores → NPC da porta),
# e é por isso que são uma lista e não dois ramos.
LUGARES_DEPOIS_DO_TELEPORTE: frozenset[str] = frozenset({
    DESTINO_DO_TRANSPORTE,   # "West Suburb of Stone City"
    GRUPO_DOS_ARREDORES,     # "Outside Black Wind Camp"
})

# Quão perto da porta ainda conta como "estou nela".
#
# Generoso de propósito, e diferente de `PRECISAO_NO_PONTO_DA_ENTRADA` (1,5):
# esta régua responde *"preciso viajar?"* e aquela responde *"posso clicar?"*.
# Sair da cave devolve o personagem PERTO da porta, não nela -- então 30
# unidades evitam uma viagem inteira, e o ajuste fino de coordenada fica com
# `garantir_coordenada_da_entrada`, que é quem clica.
RAIO_DA_PORTA = 30


def etapa_pelo_lugar(nome: str | None,
                     pos: tuple[int, int] | None) -> str:
    """De onde o bot continua, lendo NOME e COORDENADA juntos.

    A ORDEM DAS PERGUNTAS É A DECISÃO. A coordenada vem primeiro porque a
    implicação é lógica, não estatística: estar na caixa da instância PROVA que
    o personagem está dentro, e nenhum nome desmente isso.

    `ETAPA_LONGE` é o padrão, e é o desfecho seguro: manda fazer a viagem
    inteira, que funciona de qualquer lugar. Um nome desconhecido (`Wei's
    Village`, `Bothy`, um mapa novo) cai aqui, e "não sei" custa uma viagem --
    nunca um clique no lugar errado.
    """
    if posicao_esta_na_caixa_da_hh(pos):
        return ETAPA_DENTRO

    if pos is not None and distancia(pos, PONTO_DA_ENTRADA) <= RAIO_DA_PORTA:
        return ETAPA_NA_PORTA

    # PERTO DA CAVE: pelo nome, ou ao alcance do minimapa. A conta06 derivou
    # para 40 unidades da porta em 31/10/2026 e foi mandada procurar a Fay fora
    # de Stone City por 2 h. Nome preso em Stone City não conta (a ligação
    # `Happiness Hall Main Hall -> Stone City` existe no `mundo.jsonl`).
    if pos is not None and not stone_city.posicao_esta_em_stone_city(pos) and (
            nome in LUGARES_PERTO_DA_CAVE
            or distancia(pos, PONTO_DA_ENTRADA) <= MAP_DISTANCE_THRESHOLD):
        return ETAPA_PERTO_DA_CAVE

    # DAQUI PARA BAIXO QUEM DECIDE É O NOME. A coordenada já provou que o
    # personagem não está dentro nem na porta; o que falta é saber se ele já
    # passou do teleporte -- e isso a coordenada não diz, porque a Fay espalha
    # o ponto de chegada.
    if nome in LUGARES_DEPOIS_DO_TELEPORTE:
        return ETAPA_NA_VIZINHANCA

    return ETAPA_LONGE


def acabei_de_entrar(pos: tuple[int, int] | None) -> bool:
    """O personagem está no ponto onde a entrada deposita?

    É o portão do PREPARO COMPLETO. Regra do usuário, 04/09/2026: *"as
    verificações são somente na entrada da cave, se tiver no meio da cave não
    deve ser verificado nada, então só naquele waypoint inicial você faz as
    verificações e usa os buffs"*.
    """
    if pos is None:
        return False
    return distancia(pos, CHEGADA_NA_HH) <= TOLERANCIA_DA_CHEGADA


def esta_dentro_da_hh(pos: tuple[int, int] | None) -> bool:
    """Dentro da cave, pelo SINAL DA COORDENADA.

    É a mesma regra que o bot Lua usa, e ela é forte aqui: fora da cave o X e o Y
    são NEGATIVOS (a entrada é (-342, -288), o vendedor fica por ali); dentro,
    ambos são positivos. `if ptr.getX() > 0 and ptr.getY() > 0` aparece em três
    lugares do `farmer.lua` e é como ele reconhece que reviveu dentro da cave e
    não deve tentar entrar de novo.

    NÃO É "estou na HH" absoluto -- coordenada de jogo não é única no mundo.
    Serve para os lugares que esta rotina pisa, e sempre junto com o nome do
    lugar ou com a última transição conhecida.
    """
    if pos is None:
        return False
    return pos[0] > 0 and pos[1] > 0


# ---------------------------------------------------------------------------
# Retomada de rota -- a REGRA mora em `core/rota.py`; aqui só os dados da HH
# ---------------------------------------------------------------------------
#
# O par abaixo é o espelho de `mapa_bc.onde_retomar` / `tolerancia_do_waypoint`, e
# é assim que a HH usa o mesmo motor de rota da BC sem importar nada dela.
#
# A DIFERENÇA CONTRA A BC, E ELA É DE PROPÓSITO: aqui NÃO se passa
# `areas_apertadas` nem `area_da_posicao`. As áreas estão medidas desde
# 26/09/2026, mas nenhuma é APERTADA -- o recuo "volte ao início da área" é da
# pirâmide do Secret Altar, que a HH não tem --, e `area_da_posicao` só mudaria o
# rótulo da retomada. Ela volta ao waypoint mais próximo, que é o certo aqui.


def onde_retomar(
    pos: tuple[int, int] | None,
    caminho: tuple[Waypoint, ...],
    indice_esperado: int = 0,
) -> Retomada:
    """Por qual waypoint a rota deve continuar. Ver `core.rota.onde_retomar`."""
    return rota.onde_retomar(pos, caminho, indice_esperado)


def houve_rollback(
    indice_atual: int,
    pos: tuple[int, int] | None,
    caminho: tuple[Waypoint, ...],
    folga: int = 1,
) -> int | None:
    """O personagem voltou muito na rota? Ver `core.rota.houve_rollback`."""
    return rota.houve_rollback(indice_atual, pos, caminho, folga)


def tolerancia_do_waypoint(wp: Waypoint, base: int, apertada: int) -> int:
    """Tolerância de chegada, maior nos waypoints onde os mobs seguram o char.

    A HH não tem área apertada declarada -- tem o ponto de
    `WAYPOINTS_PROBLEMATICOS`, onde o bot Lua trata bloqueio de mob em dois
    lugares distintos.
    """
    return rota.tolerancia_do_waypoint(
        wp, base, apertada, problematicos=WAYPOINTS_PROBLEMATICOS)


def como_lista(caminho: tuple[Waypoint, ...]) -> list[tuple[int, int]]:
    """Só as coordenadas, para quem não precisa da área."""
    return rota.como_lista(caminho)


def area_medida() -> bool:
    """TODAS as áreas internas já foram medidas?

    Existe para que quem depende da área PERGUNTE em vez de descobrir na hora
    errada. Verdade desde 26/09/2026; um waypoint NOVO sem medição volta a
    torná-la falsa, e é esse o aviso -- ver o cabeçalho do módulo.

    RESPONDE PELO CONJUNTO, e não ponto a ponto, porque é assim que ela é usada:
    o recuo "volte ao começo da área" só faz sentido quando se sabe onde CADA
    área começa.
    """
    return all(wp.area != AREA_INTERNA_NAO_MEDIDA for wp in TODOS_OS_WAYPOINTS)


def areas_medidas() -> dict[tuple[int, int], str]:
    """Os waypoints cuja área foi MEDIDA, e o nome de cada um.

    É o inventário do que já se sabe, para o teste travar e para quem for medir
    o resto saber por onde continuar.
    """
    return {wp.pos: wp.area for wp in TODOS_OS_WAYPOINTS
            if wp.area != AREA_INTERNA_NAO_MEDIDA}


__all__ = [
    "AREA_DA_SAIDA",
    "AREA_INTERNA_NAO_MEDIDA",
    "BOSS_1",
    "BOSS_2",
    "BOSS_3",
    "BOSS_4",
    "CAIXA_DA_HH",
    "CAMINHO_ATE_A_SAIDA",
    "CAMINHO_ATE_OS_ARREDORES",
    "CAMINHO_ATE_O_BOSS_1",
    "CAMINHO_ATE_O_BOSS_2",
    "CAMINHO_ATE_O_BOSS_3",
    "CAMINHO_ATE_O_BOSS_4",
    "CHEGADA_DA_FAY",
    "CHEGADA_NA_HH",
    "COORDENADA_ANOTADA_NO_LUA",
    "DESTINO_DO_TRANSPORTE",
    "ETAPA_DENTRO",
    "ETAPA_LONGE",
    "ETAPA_NA_PORTA",
    "ETAPA_NA_VIZINHANCA",
    "ETAPA_PERTO_DA_CAVE",
    "FOLGA_DA_CAIXA",
    "GRUPO_DOS_ARREDORES",
    "LIMITES_DO_MINIMAPA",
    "LUGARES_DEPOIS_DO_TELEPORTE",
    "LUGARES_PERTO_DA_CAVE",
    "LUGAR_FORA_DA_HH",
    "NPC_DA_ENTRADA",
    "NPC_DA_SAIDA",
    "NPC_DE_TRANSPORTE",
    "NPC_PARA_BUSCAR",
    "NPC_VENDEDOR",
    "PONTO_DA_ENTRADA",
    "PONTO_DEPOIS_DO_BOSS_1",
    "PONTO_FORA_DA_HH",
    "POSICAO_DA_FADA_NO_BOSS",
    "POSICAO_DA_MUTUAL",
    "PRECISAO_NO_PONTO_DA_ENTRADA",
    "PRECISAO_PARA_ABRIR_OS_ARREDORES",
    "RAIO_DA_PORTA",
    "ROTULO_DE_TELA_DA_CHEGADA",
    "TODOS_OS_WAYPOINTS",
    "TRECHOS_DOS_BOSSES",
    "VIA_FORA_DOS_LIMITES",
    "WAYPOINTS_PROBLEMATICOS",
    "Waypoint",
    "acabei_de_entrar",
    "area_medida",
    "areas_medidas",
    "como_lista",
    "distancia",
    "esta_dentro_da_hh",
    "etapa_pelo_lugar",
    "posicao_esta_na_caixa_da_hh",
]
