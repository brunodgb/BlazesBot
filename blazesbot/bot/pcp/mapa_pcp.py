"""Mapa do PCP (Purple Cloud Palace): coordenadas, fases, tetos e nomes.

=============================================================================
DE ONDE VÊM OS NÚMEROS -- LEIA ANTES DE CONFIAR NELES
=============================================================================

TODO número deste arquivo é **do RaaskiBot, A MEDIR**. Vêm da
engenharia reversa estática do `RaaskiBot.exe` (07/10 e 15/10/2026: dados
estáticos em `FUN_00452988`, tetos em `FUN_0041CEA8`, geometria em
`Npc_Init`/`Citymap_Init`); nada foi medido ao vivo no cliente. São os
valores INICIAIS (decisão do usuário, 15/10/2026): a medição ao vivo os troca
aqui, e só aqui -- cada número mora num lugar só. Porquê e o que medir:
`docs/decisoes/pcp.md`.

Lembrete da regra do `+0x60`: coordenada do Raaski pode estar noutra base; se
uma não responder no cliente, teste antes de descartar.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from ...config import PCPConfig
from ...core import rota
from ...core.rota import Waypoint

Ponto = tuple[int, int]

# A PASTA DE IMAGENS DO LOOT DO PCP: um PNG por item que o PCP sabe reconhecer na
# janela de dado (o recorte do ÍCONE, sem nada que mude). É própria do PCP, fora do
# git como todo `data/`, e a escolha de quais rolam o dado é por conta, na janela
# de itens do Deletar (3ª lista, `web_lixo.LISTAS["pcp"]`). Item que não está aqui
# é ABANDONADO. Como cadastrar: `bot/pcp/loot.py`.
PASTA_DO_LOOT = Path("data") / "templates" / "loot_pcp"


# O pacote de Courage do dado (arquivo de `loot_pcp/`). Com `usar_pacote_de_coragem`
# ligada ele é ABERTO na bolsa, não mandado (decisão do usuário, 26/10/2026).
ITEM_PACOTE_DE_COURAGE = "Package of Courage Badge 5x.png"


def itens_indisponiveis_para_correio(pcp: PCPConfig) -> list[str]:
    """Itens de Dado que NÃO podem ir por correio agora (o pacote, se for aberto)."""
    return [ITEM_PACOTE_DE_COURAGE] if pcp.usar_pacote_de_coragem else []


def itens_do_correio(pcp: PCPConfig) -> list[str]:
    """Os itens que vão por correio: marcados Correio E marcados Dado.

    Com `usar_pacote_de_coragem` ligada o pacote de Courage fica de fora, mesmo
    marcado: ele é aberto, não enviado.

    Item que saiu do Dado não vai por correio (nem vem para a bolsa), e o filtro
    na LEITURA impede a escolha antiga de ressuscitar se o Dado voltar a ser
    marcado. Dono da marcação: `web_lixo.guardar`.
    """
    no_dado = set(pcp.lista_dado) - set(itens_indisponiveis_para_correio(pcp))
    return [n for n in pcp.correio_lista if n in no_dado]


# Monstros e Bosses da instância (lista de nomes de alvo do Raaski, 0xC13D50)
CORAL_GOBLIN = "Coral Goblin"
YE_CHUN = "Ye Chun"
SPECTER_SERVANT = "Specter Servant"

# NPCs de entrada e saída
NPC_ENTRADA = "Soul of Flood Dragon"
NPC_SAIDA = "Soul of Flood Dragon"
NPC_NOME = "Soul of Flood Dragon"
GATILHO_ENTRADA = "to enter the cave"
GATILHO_SAIDA = "to leave PCP"

# Ordem dos bosses enfrentados na arena. O Coral Goblin é SUB-BOSS (decisão do
# usuário, 15/10/2026): alvo único com `MorteDoAlvo`, não mob de limpeza.
BOSSES_EM_SEQUENCIA: tuple[str, ...] = (
    CORAL_GOBLIN,
    YE_CHUN,
)

NOMES_DOS_BOSSES: dict[str, tuple[str, ...]] = {
    "sub_boss": (CORAL_GOBLIN,),
    "boss_final": (YE_CHUN,),
}


def nomes_do_boss(rotulo: str) -> tuple[str, ...]:
    """Retorna os nomes que a memória devolve para o boss deste estágio."""
    return NOMES_DOS_BOSSES.get(rotulo, ())


# ---------------------------------------------------------------------------
# As duas FASES -- são LIMPEZAS de mobs num spot, não fases de boss
# ---------------------------------------------------------------------------

class Fase(NamedTuple):
    """Uma fase de limpeza: onde ficar e por quanto tempo."""

    rotulo: str      # o rótulo do sync do fim da fase (GetReady do Raaski)
    centro: Ponto
    segundos: float  # TETO da fase (a luta sai por tempo, não por "zerou")


# Segundos: fase 1 = 90 (padrão e perfis reais). Fase 2 = 80 -- o padrão da tela
# do Raaski é 50, mas 6 dos 7 perfis reais usam 80; começa em 80, configurável
# (decisão do usuário, 15/10/2026). A medição ao vivo decide. O DONO do número
# é `PCPConfig` (a conta pode trocá-lo): aqui fica o PADRÃO, lido de lá.
TEMPO_LIMPEZA_1: float = float(PCPConfig.fase1_segundos)
TEMPO_LIMPEZA_2: float = float(PCPConfig.fase2_segundos)

FASE_1 = Fase("First step", (325, -49), TEMPO_LIMPEZA_1)
FASE_2 = Fase("Second step", (277, -28), TEMPO_LIMPEZA_2)
FASES: tuple[Fase, ...] = (FASE_1, FASE_2)

# Coleira PRÓPRIA do PCP (decisão do usuário, 15/10/2026): raio 4, como no
# Raaski (`+0x10` da struct da fase, copiado para `bot+0x714`). A "5" do
# RaaskiBot é `maxMortes` do ClearSpecterServants, NÃO raio. Não é a coleira do
# APP (`core/coleira_do_ponto`): aquela não anda em batalha, esta pode.
RAIO_COLEIRA_SPOT: float = 4.0

# INTERRUPTOR: a coleira do PCP anda de volta MESMO EM BATALHA (decisão do
# usuário, 22/10/2026; o Raaski faz isso). Desligado, ela só recolhe com a flag de
# combate baixa -- o caminho de volta se a medição mostrar que arrastar o bando
# até o spot custa mais do que ficar brigando fora dele.
COLEIRA_ANDA_EM_BATALHA: bool = True

# Desistência da coleira: o personagem preso numa parede não chega nunca, e três
# recolhimentos seguidos sem chegar calam a coleira por um tempo -- o mesmo que a
# 1ª coleira do APP não tinha (travamento permanente). Valores do perímetro do
# APP (`app/executor.py`), A MEDIR no spot do PCP; o PCP não importa de `app/`.
RECOLHIMENTOS_SEGUIDOS_PARA_DESISTIR: int = 3
SEGUNDOS_DE_DESISTENCIA_DA_COLEIRA: float = 60.0
# Cadência do "já cheguei?" da volta ao spot (o mesmo passo do APP).
PASSO_DA_ESPERA_DA_COLEIRA: float = 0.1

# Cadência da manutenção da luta (poção, cura, pulso da equipe): o 1 s que o motor
# usa nas lutas dele.
SEGUNDOS_ENTRE_MANUTENCOES: float = 1.0
# Sem alvo na mira, um TAB a cada 3 s (o "re-TAB periódico" do KillPhaseAt).
SEGUNDOS_ENTRE_TABS_SEM_ALVO: float = 3.0

# ClearSpecterServants: máximo de mortes por varredura (`maxMortes`), 3 s para
# achar o servo pelo TAB e 60 s de luta por servo (`KillNamedTarget`).
MAX_MORTES_NA_LIMPEZA_DE_SERVOS: int = 5
SEGUNDOS_DE_BUSCA_DO_SERVO: float = 3.0
SEGUNDOS_DE_LUTA_POR_SERVO: float = 60.0

# OS VIZINHOS DA ARENA, como o FaustoBot v2 (`PcpBot.cs`, provado lá, A MEDIR
# aqui): depois dos servos do Coral, os Specter Shark/Fish a até 5 do ponto (no
# máximo 10, `ClearNearbyMobs`) e qualquer mob a até 10, menos o Ye Chun, por
# 15 s (`ClearMobsNear`); ao reviver no boss, o que estiver a até 7 por 30 s
# (`ClearAggroNearBoss`). Desligado = só os servos, como antes.
LIMPAR_OS_VIZINHOS_DA_ARENA = True
PEIXES_DO_CORAL: tuple[str, ...] = ("Specter Shark", "Specter Fish")
RAIO_DOS_PEIXES_DO_CORAL: float = 5.0
MAX_MORTES_DOS_PEIXES: int = 10
RAIO_ANTES_DO_YE_CHUN: float = 10.0
TETO_ANTES_DO_YE_CHUN: float = 15.0
RAIO_DO_AGGRO_AO_REVIVER: float = 7.0
TETO_DO_AGGRO_AO_REVIVER: float = 30.0

# A que distância de um waypoint da rota (`Navigator.seguir_rota`) ele conta
# como alcançado e o clique vai para o próximo. UMA POR CAVE (pedido do usuário,
# 27/10/2026); 7 é o `navegacao.TOLERANCIA_ROTA` de sempre.
TOLERANCIA_DA_ROTA = 7

# ---------------------------------------------------------------------------
# Coordenadas do Mundo (X, Y)
# ---------------------------------------------------------------------------

# Arena dos bosses (Coral Goblin e Ye Chun), coleira de raio 4
ARENA_BOSSES: Ponto = (259, -12)

# Para onde o NPC de entrada leva (chegada dentro da cave)
CHEGADA_NA_CAVE: Ponto = (351, -60)

# Andar de volta dentro da cave (polilinha `pcp` do Citymap do Raaski)
ROTA_DE_VOLTA_NA_CAVE: tuple[Ponto, ...] = (
    (352, -61), (324, -49), (277, -28), (259, -12),
)

# "Dentro da cave": caixa x [123, 372] e y [-96, 78]. O Raaski ainda exclui os
# retângulos da tabela de zonas de viagem (2.4 da pesquisa); aqui só a caixa.
CAIXA_DENTRO_DA_CAVE: tuple[int, int, int, int] = (123, 372, -96, 78)

# Cloud Island (fora da cave): x [-829, -29] e y [590, 1220]
CAIXA_CLOUD_ISLAND: tuple[int, int, int, int] = (-829, -29, 590, 1220)

# Entrada do PCP em Cloud Island (junto ao Soul of Flood Dragon) e o clique no
# minimapa que a marca
PONTO_ENTRADA_CLOUD_ISLAND: Ponto = (-715, 691)
CLIQUE_ENTRADA_MINIMAPA: Ponto = (919, 115)

# Ponto intermediário: a menos de 100 dele, vai a ele primeiro
PONTO_INTERMEDIARIO_CLOUD_ISLAND: Ponto = (-225, 1017)
RAIO_DO_PONTO_INTERMEDIARIO: int = 100

# Onde o Flying Administrator deixa o personagem em Cloud Island
CHEGADA_DA_VIAGEM: Ponto = (-136, 1016)

# Onde o personagem aparece depois de "to leave PCP"
PONTO_DE_SAIDA: Ponto = (-719, 685)

# Distância ao ponto de entrada acima da qual monta antes de andar
DISTANCIA_PARA_MONTAR: int = 20

# Raio máximo membro<->líder no encontro da entrada
RAIO_DO_ENCONTRO: int = 10

# Rota de viagem Stone City -> Cloud Island (NPC por NPC): só referência de
# destino; o BlazesBot viaja com `Navigator` + painel de arredores.
ROTA_DE_VIAGEM: tuple[tuple[str, str], ...] = (
    ("Stone City", "to go to MDV"),
    ("MDV", "to swim to Peace Island"),
    ("Peace Island", "to fly to South Rock"),
    ("South Rock", "to fly to Cloud Island"),
)

# As PERNAS da viagem, na ordem: (NPC que se procura no painel de arredores,
# template do link do diálogo, em `data/templates/entrada/`). NPCs e textos do
# Raaski (`ROTA_DE_VIAGEM` acima traz o texto de cada link); os PNG são
# RECORTADOS PELO USUÁRIO neste cliente -- ver `docs/decisoes/pcp.md`, "Entrada,
# saída e viagem". Sem o PNG a perna RECUSA e diz isso no log.
PERNAS_DA_VIAGEM: tuple[tuple[str, str], ...] = (
    ("Panda MDV", "link_viagem_mdv.png"),
    # Em MDV é o "Dolphin Administrator" (lista de entidades, conta02 27/11/2026);
    # o "Flying Administrator" do Raaski não existe lá.
    ("Dolphin Administrator", "link_viagem_peace_island.png"),
    ("Flying Administrator", "link_viagem_south_rock.png"),
    ("Flying Administrator", "link_viagem_cloud_island.png"),
)

# A ZONA de cada perna, na ordem de `PERNAS_DA_VIAGEM`: a caixa (x0, x1, y0, y1) onde
# o personagem tem de estar para PARTIR dela. É o `TravelRoute` do Raaski (0x004B2714,
# vetor 0xC13D80): escolhe a perna pelo retângulo que contém a posição, então quem
# aparece na Peace Island (Teleport Stone gravada lá, por exemplo) só faz os saltos
# que faltam. INICIAIS DO RAASKI, A MEDIR (cliente anterior).
#   Stone City | MDV | Peace Island | South Rock
ZONAS_DA_VIAGEM: tuple[tuple[int, int, int, int], ...] = (
    (-28, 371, -715, -300),
    (1296, 1495, 1297, 1481),
    (545, 721, 1155, 1344),
    (313, 415, 907, 1017),
)

# INTERRUPTOR: a viagem parte da perna da ZONA em que a conta está, e o correio só
# volta a Stone City (Return Charm) se a conta ficou fora da rota. Desligado, a
# viagem sempre recomeça na perna 1 e o correio sempre volta a Stone City (o
# comportamento de antes de 26/10/2026).
RETOMAR_A_VIAGEM_PELA_POSICAO: bool = True

# CADA PERNA PELA MEMÓRIA (medido ao vivo na conta02, 27/11/2026): o nome do NPC
# na lista de entidades, a posição dele e o GHTTP do link (o `hlink` lido do texto
# rico do diálogo). O caminho do jogo leva até o NPC e o comando sai dali, sem
# painel, sem clique na cena e sem template. Medido: o `busline` saiu SEM interact
# a 2 u (MDV) e a 9,5 u (Peace Island); o Panda saiu com interact + comando. As
# linhas de ônibus não SALTAM: o personagem viaja (~15 u/s; 37 s, 45 s e 63 s por
# perna). Volta (não usada): Cloud Island 16, South Rock 9, Peace Island 17.
# Interruptor: desligado, só o painel + link (o caminho de antes).
VIAGEM_PELA_MEMORIA: bool = True
PERNAS_PELA_MEMORIA: tuple[tuple[str, Ponto, str], ...] = (
    ("Panda from Moon Dragon Village", (287, -500), "traffic:Station?from=56&to=57"),
    ("Dolphin Administrator", (1184, 1355), "busline:line?id=18"),
    ("Flying Administrator (Peace Island)", (670, 1261), "busline:line?id=1"),
    ("Flying Administrator (South Rock)", (364, 976), "busline:line?id=8"),
)
# Até onde o caminho do jogo leva antes do comando (o busline saiu a 9,5 u).
ALCANCE_DO_NPC_DA_VIAGEM: float = 5.0
# Mais longe do NPC do que isto depois do comando = a viagem partiu. O interact
# anda ATÉ o NPC (aproxima), então só a partida afasta.
PARTIU_DO_NPC: float = 15.0
# Afastou-se ao menos isto (parado, a posição não varia) = o ônibus já saiu: não
# manda o 2º comando. 3 s depois do comando o busline já tinha andado ~48 u.
JA_SAINDO_DO_NPC: float = 3.0
# Teto (AVISO) para chegar na zona da perna seguinte: a perna mais longa levou 63 s.
TETO_DO_VOO: float = 120.0
# Onde cada perna POUSA (uma sonda ao vivo por perna, igual ao `arrive` do Raaski). Só a caixa
# da zona não basta: o voo entra nela antes de pousar ((715,1297), (413,920),
# (-29,970) na 1ª rodada do bot) e a perna seguinte tentava montar no ar ("Não
# conseguiu montar em 6s", 8 a 9 s perdidos por perna).
POUSOS_DAS_PERNAS: tuple[Ponto, ...] = ((1451, 1337), (661, 1264), (365, 970), (-136, 1016))
RAIO_DO_POUSO: float = 10.0

# Correios e NPCs de transporte achados no Citymap/`TravelRoute` do Raaski (Ghidra,
# 26/10/2026). INICIAIS, A MEDIR: servem para conferir o que o painel de
# arredores achou, não para andar (o bot usa o painel + o pathfinding do jogo).
# Cloud Island NÃO tem Post Officer na tabela do Raaski.
POST_OFFICERS_INICIAIS: dict[str, Ponto] = {
    "Stone City": (268, -537),
    "MDV": (1436, 1341),
    "Peace Island": (593, 1227),
}
FLYING_ADMINISTRATOR_PEACE_ISLAND_INICIAL: Ponto = (670, 1261)

# INTERRUPTOR: viajar de Stone City a Cloud Island pelas pernas acima. Desligado,
# a conta tem de já estar em Cloud Island (posicionada à mão) e a rotina avisa.
VIAGEM_PELAS_PERNAS: bool = True

# Links do Soul of Flood Dragon (PNG também a recortar)
LINK_ENTRAR_PCP = "link_enter_pcp.png"
LINK_SAIR_PCP = "link_leave_pcp.png"

# Tolerância (unidades) ao ponto de conversa com o NPC; a da HH, a medir aqui
PRECISAO_NO_PONTO_DO_NPC: float = 1.5
TENTATIVAS_DE_ENCOSTAR: int = 3
SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR: float = 1.8

# Troca de mapa = a posição SALTA. Acima disto desde o clique no link, valeu.
SALTO_DE_TROCA_DE_MAPA: int = 50

# ---------------------------------------------------------------------------
# Tetos (segundos) -- TETO é aviso/saída, nunca espera fixa
# ---------------------------------------------------------------------------

# Tetos por estágio, da tabela `map<string,int>` do Raaski (bot+0x5D4). A fase
# de limpeza ("phase") tem teto próprio: segundos da fase + FOLGA_DA_FASE.
TETOS_DE_ESTAGIO: dict[str, float] = {
    "travel": 600.0,
    "entrance": 300.0,
    "gathering": 1800.0,
    "team": 600.0,
    "entering": 600.0,
    "clearing": 180.0,
    "coral": 600.0,
    "yechun": 1200.0,
    "exit": 300.0,
    "mail": 900.0,
    "waiting-relog": 900.0,
}
FOLGA_DA_FASE: float = 120.0


def teto_da_fase(segundos: float) -> float:
    """Teto do estágio 'phase': segundos da fase + folga do Raaski (120 s) + o
    wrap-up de 5 s, que o Raaski não contava e a fase daqui paga no fim."""
    return segundos + FOLGA_DA_FASE + WRAP_UP_FIGHT_S

# Tetos de UMA espera por troca de mapa (AVISO, não gasto fixo: a espera sai no
# instante em que a posição confirma). Perna da viagem, entrada e saída.
TETO_DA_PERNA: float = 30.0
TETO_DA_TROCA_ENTRADA: float = 3.0
TETO_DA_TROCA_SAIDA: float = 3.0

# Teto de combate contra boss (899 999 ms em KillCaveBoss): passou, segue adiante
MAX_SEGUNDOS_BOSS: float = 15 * 60.0

# Tentativas de achar o boss antes de presumi-lo morto
TENTATIVAS_DE_ACHAR_O_BOSS: int = 3

# Só anda até a arena se estiver a mais disto dela (o "anda ao boss se > 10" do
# KillCaveBoss do Raaski); perto, só desce da montaria e luta.
DISTANCIA_PARA_ANDAR_ATE_O_BOSS: float = 10.0

# Break Soul: SÓ no Ye Chun, a cada 60 s (o contador do Raaski passa de 59 s).
# A tecla é a de cave que já existe (`keys.break_soul`); a recarga da própria
# skill recusa o que sair antes da hora.
SEGUNDOS_ENTRE_BREAK_SOUL: float = 60.0

# Duração do wrap up para garantir que o grupo saiu de combate (WrapUpFight)
WRAP_UP_FIGHT_S: float = 5.0

# Depois da morte do Ye Chun os drops caem e a janela de dado abre (o Sleep 2000
# do Raaski). Com equipe isto é TETO de uma pergunta ("já há janela de dado?",
# `loot.esperar_a_janela`), e sai no instante em que ela aparece; sem equipe (conta
# solo, sem dado) é a pausa cega de antes.
PAUSA_DROPS_POS_BOSS: float = 2.0

# ---------------------------------------------------------------------------
# O DADO: a janela "Dice" do PCP (RollLootPcp do Raaski, `FUN_004B8E70`)
# ---------------------------------------------------------------------------
#
# TUDO daqui é do Raaski ou palpite declarado, A MEDIR -- ninguém viu a
# janela de dado ao vivo no BlazesBot. O reconhecimento é por IMAGEM: a memória
# não tem leitor de dado (`dice`/`diceMode` existem no esquema do servidor do Raaski
# e ninguém os lê; roteiro de medição em `docs/decisoes/pcp.md`, seção E9).

# O recorte do TÍTULO da janela ("Dice_Window.bmp" do Raaski, 27x11, convertido sem
# perda para PNG). Fica em `data/templates/janela/` (fora do git); sem ele o passo
# RECUSA e diz o nome no log. O que o bot procura NO QUADRO INTEIRO: a janela do
# dado aparece em até 8 posições empilhadas, e a busca no quadro todo dispensa
# supor onde elas ficam em cada resolução.
TEMPLATE_DA_JANELA_DE_DADO = "janela_de_dado_titulo.png"
LIMIAR_DA_JANELA_DE_DADO: float = 0.90   # o 0x3F666666 do Raaski

# Onde clicar, a partir do canto superior esquerdo do título achado (Raaski:
# Roll = +22,+45; Abandon = +121,+45). A UI do jogo não escala, então não passa por
# `coords._from_base`: o ponto é relativo a algo achado na tela.
BOTAO_ROLAR: Ponto = (22, 45)
BOTAO_ABANDONAR: Ponto = (121, 45)

# Onde procurar o ÍCONE do item, a partir do mesmo canto: (dx, dy, largura, altura).
# O Raaski olha um recorte de 50x32 a ~(-20,-22) do canto, mas só se sabe isso por
# subtração de tabelas; aqui a janela é GENEROSA (as janelas empilhadas ficam a 140 px
# na vertical e 220 na horizontal, então esta não alcança a vizinha). Aperta quando
# medir.
REGIAO_DO_ICONE: tuple[int, int, int, int] = (-60, -50, 160, 90)

# Correlação mínima do ícone contra os modelos de `loot_pcp/`. É o limiar do
# deletador (0,85, medido para ícone de bolsa: o vão limpo ia de 0,71 a 0,89) --
# emprestado, a medir com o ícone da janela de dado.
LIMIAR_DO_ICONE_NO_DADO: float = 0.85

# Decisão do usuário (22/10/2026): item que NÃO está na pasta é ABANDONADO e o log
# diz onde ficou o recorte. `False` deixa a janela como está (expira sozinha).
ABANDONA_O_ITEM_DESCONHECIDO = True

# Quantas janelas, todas de item desconhecido, na MESMA foto, fazem desconfiar da
# GEOMETRIA (ícone fora do recorte) em vez do catálogo: o bot não abandona nenhuma
# e avisa. Sem isto um deslocamento errado abandonaria o dado inteiro.
MINIMO_DE_DESCONHECIDOS_PARA_DESCONFIAR = 3

# Só loga o que FARIA, sem clicar. É o modo da primeira rodada ao vivo se o usuário
# quiser ver as decisões antes de o bot agir.
CLICAR_NO_DADO = True

# Tetos (nunca gasto): rodadas por passada (uma janela por rodada, foto nova a
# cada uma, porque as outras se reacomodam quando uma fecha), tempo da passada
# inteira, e quanto esperar a janela clicada SUMIR antes de tentar de novo.
MAXIMO_DE_RODADAS_DO_DADO = 16
TETO_DO_DADO: float = 30.0
TETO_DA_JANELA_FECHAR: float = 1.5
PASSO_DO_DADO: float = 0.1

# ---------------------------------------------------------------------------
# Correio (a ÚLTIMA etapa do ciclo) -- NADA daqui foi medido neste cliente
# ---------------------------------------------------------------------------
# A sequência é a do `MailPcp` do Raaski (0x004BC17C, Ghidra 26/10/2026): Teleport
# Stone ou Return Charm até o Post Officer mais perto, "to send some items", aba de
# envio, anexos, enviar, volta. Cada número e cada recorte abaixo é PRIMEIRA
# VERSÃO: o usuário recorta as imagens em `data/templates/` e mede ao vivo.

# Liga/desliga o correio INTEIRO sem apagar o caminho (interruptor, não comentário).
CORREIO_ATIVADO = True
NPC_CORREIO = "Post Officer"
# O link do diálogo ("to send some items" no Raaski): `data/templates/entrada/`.
LINK_CORREIO = "link_correio.png"
# Recortes da janela do correio, em `data/templates/correio/` (fora do git): o
# título (prova de que abriu), a aba de envio, o campo do destinatário, o botão
# Enviar e, opcional, o fechar. A Teleport Stone é ícone de bolsa em COR.
TEMPLATE_DA_JANELA_DO_CORREIO = "correio/janela_do_correio.png"
TEMPLATE_DA_ABA_ENVIAR = "correio/aba_enviar.png"
TEMPLATE_DO_CAMPO_DESTINATARIO = "correio/campo_destinatario.png"
TEMPLATE_DO_BOTAO_ENVIAR = "correio/botao_enviar.png"
TEMPLATE_DO_FECHAR_O_CORREIO = "correio/botao_fechar.png"
TEMPLATE_DA_TELEPORT_STONE = "item/teleport_stone.png"
# O nome do item no jogo, para usá-lo pela interface Lua (`bolsa_pela_memoria`).
NOME_DA_TELEPORT_STONE = "Teleport Stone"
LIMIAR_DA_JANELA_DO_CORREIO: float = 0.85
LIMIAR_DA_TELEPORT_STONE: float = 0.90
# Anexar um item é CLICAR nele na bolsa com a janela do correio aberta. Qual
# botão o jogo aceita não foi medido: `True` = direito (o "usar" do item), `False`
# = esquerdo. Decisão do usuário (26/10/2026): ESQUERDO até ser conferido no jogo.
# Trocar é virar este interruptor.
ANEXAR_COM_O_BOTAO_DIREITO = False
# Itens por carta (o limite de anexos do jogo é um chute) e cartas por visita.
MAXIMO_DE_ANEXOS_POR_CARTA: int = 4
MAXIMO_DE_CARTAS: int = 5
# Visitas seguidas que não enviaram nada desligam o correio até a rotina
# recomeçar: sem isso, recorte errado vira uma viagem inútil a cada run.
FALHAS_SEGUIDAS_PARA_DESLIGAR_O_CORREIO: int = 2
# Tetos (nunca gasto) das perguntas: a janela abrir, cada clique fazer efeito e
# a Teleport Stone teleportar.
TETO_DA_JANELA_DO_CORREIO: float = 5.0
TETO_DO_PASSO_DO_CORREIO: float = 3.0
TETO_DA_TELEPORT_STONE: float = 8.0
# RECARGA da Teleport Stone: 1 hora, INDIVIDUAL por conta (cada conta tem a sua
# pedra). Numero dito pelo usuario (26/10/2026), nao medido. O horario do ultimo
# uso fica em `PCPConfig.teleport_stone_usada_em` (config.json), entao sobrevive
# a reinicio e a relogin; so e gravado depois que a posicao SALTOU.
RECARGA_DA_TELEPORT_STONE: float = 3600.0
PASSO_DO_CORREIO: float = 0.1

# Recortes de ícone desconhecido guardados para o usuário cadastrar (renomear e
# mover para `loot_pcp/`). Teto para a pasta não crescer sem fim.
SUBPASTA_DOS_DESCONHECIDOS = "desconhecidos"
MAXIMO_DE_DESCONHECIDOS_GUARDADOS = 40

# Onde fica o item "Golden" no submenu "Pick Mode:" do menu do personagem, relativo
# ao ponto do hover (como `pick_mode.DESLOCAMENTO_DO_FREE`, que é o 1º item, em
# (150, 0)). NÃO MEDIDO: `None` = o líder não tenta mudar o modo (o padrão do jogo é
# "Dice") e as fases continuam rolando o dado. Preencher com um print do submenu
# aberto; ver `docs/decisoes/pcp.md`, seção E9.
DESLOCAMENTO_DO_MODO_DOURADO: Ponto | None = None

# Teto de desistência da espera por membros nos sincronismos (180 s)
TIMEOUT_SINCRONIZACAO: float = 180.0

# Vigia do Raaski (1 s): morto por mais que isto aborta a run
SEGUNDOS_MORTO_DENTRO: float = 90.0
SEGUNDOS_MORTO_FORA: float = 20.0

# Caixa de confirmação presa (DC) por mais que isto: ESC e relogin (58 s)
TIMEOUT_DC_CONFIRM: float = 58.0

# Personagem parado (action != 1) por mais que isto, fora de entering/exit (120 s)
TIMEOUT_TRAVADO: float = 120.0

# "Parado" aqui = a posição não saiu de uma âncora por pelo menos isto (a memória
# do BlazesBot não tem o `action` do Raaski; é a posição que prova o travamento).
DESLOCAMENTO_QUE_DESTRAVA: float = 1.0

# A vigia responde no máximo uma vez por isto (o tique de 1 s do Raaski).
SEGUNDOS_ENTRE_VIGIAS: float = 1.0

# Pet Food a cada 30 minutos
MINUTOS_ENTRE_COMIDAS_DO_PET: int = 30

# INTERRUPTOR: morrer no meio de uma luta (fase, servos, boss) revive DENTRO da cave,
# volta ao spot e CONTINUA com o tempo que sobrou (o `ReviveInCave` do Raaski).
# Desligado, a morte derruba a run (RECUPERAR), como era antes da etapa E7.
REVIVAR_E_CONTINUAR_NA_CAVE: bool = True

# Quantas vezes a MESMA etapa pode reviver e continuar antes de desistir da run:
# spot que mata em sequência vira armadilha, e insistir é gastar Exp à toa.
MAX_REVIVERES_POR_ESTAGIO: int = 3

# O PCP NÃO para a conta por morrer N vezes seguidas (o APP para: 3 em 2 h). O
# contador do `CicloDaMorte` só informa; este número alto é o "sem freio". Decisão
# do usuário em aberto -- ver `docs/decisoes/pcp.md` (E7).
MORTES_SEGUIDAS_PARA_PARAR: int = 99


# ---------------------------------------------------------------------------
# Perguntas de posição (a memória responde; "não sei" nunca bloqueia)
# ---------------------------------------------------------------------------

def _na_caixa(pos: Ponto | None, caixa: tuple[int, int, int, int]) -> bool:
    if pos is None:
        return False
    x0, x1, y0, y1 = caixa
    return x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1


def dentro_do_pcp(pos: Ponto | None) -> bool:
    """A coordenada está na caixa da cave? Sem leitura: não."""
    return _na_caixa(pos, CAIXA_DENTRO_DA_CAVE)


# As pernas que a Teleport Stone pula (usuário, 30/11/2026): gravada em Peace Island
# (a perna 3), quem parte de Stone City ou MDV salta direto para lá quando a pedra
# está marcada na aba PCP e fora da recarga. `routine._do_viajar`.
PERNAS_QUE_A_PEDRA_PULA: tuple[int, ...] = (0, 1)


def perna_da_posicao(pos: Ponto | None) -> int | None:
    """Índice (de `PERNAS_DA_VIAGEM`) da perna que parte desta posição, ou `None`.

    `None` = a posição não é de nenhuma zona da rota (ou sem leitura): quem chama
    decide (a viagem recomeça da perna 0; o correio volta a Stone City).
    """
    for i, caixa in enumerate(ZONAS_DA_VIAGEM):
        if _na_caixa(pos, caixa):
            return i
    return None


def na_cloud_island(pos: Ponto | None) -> bool:
    """A coordenada está na caixa de Cloud Island? Sem leitura: não."""
    return _na_caixa(pos, CAIXA_CLOUD_ISLAND)


def chegou_da_perna(i: int, pos: Ponto | None) -> bool:
    """A perna `i` terminou? = a posição está no pouso medido dela (`POUSOS_DAS_PERNAS`)."""
    return pos is not None and rota.distancia(pos, POUSOS_DAS_PERNAS[i]) <= RAIO_DO_POUSO


def posicao_esta_fora_do_pcp(pos: Ponto | None) -> bool:
    """A coordenada AFIRMA que o personagem não está na cave (usada pelo motor
    de combate). Só Cloud Island prova "fora": caixa nenhuma prova que "não é
    a cave" em outro lugar do mundo, e "não sei" não bloqueia.
    """
    return na_cloud_island(pos)


# ---------------------------------------------------------------------------
# Contrato do `Navigator` com o mapa
# ---------------------------------------------------------------------------

# Nenhum waypoint problemático conhecido ainda (a rota do PCP não foi medida).
WAYPOINTS_PROBLEMATICOS: tuple[Ponto, ...] = ()


def tolerancia_do_waypoint(wp: Waypoint, base: int, apertada: int) -> int:
    """Tolerância de chegada; o PCP não tem área apertada declarada."""
    return rota.tolerancia_do_waypoint(
        wp, base, apertada, problematicos=WAYPOINTS_PROBLEMATICOS)


# ---------------------------------------------------------------------------
# Exportação pública
# ---------------------------------------------------------------------------

__all__ = [
    "ALCANCE_DO_NPC_DA_VIAGEM",
    "ARENA_BOSSES",
    "BOSSES_EM_SEQUENCIA",
    "CAIXA_CLOUD_ISLAND",
    "CAIXA_DENTRO_DA_CAVE",
    "CHEGADA_DA_VIAGEM",
    "CHEGADA_NA_CAVE",
    "CLIQUE_ENTRADA_MINIMAPA",
    "COLEIRA_ANDA_EM_BATALHA",
    "CORAL_GOBLIN",
    "DESLOCAMENTO_QUE_DESTRAVA",
    "DISTANCIA_PARA_ANDAR_ATE_O_BOSS",
    "DISTANCIA_PARA_MONTAR",
    "FASES",
    "FASE_1",
    "FASE_2",
    "FLYING_ADMINISTRATOR_PEACE_ISLAND_INICIAL",
    "FOLGA_DA_FASE",
    "GATILHO_ENTRADA",
    "GATILHO_SAIDA",
    "JA_SAINDO_DO_NPC",
    "LIMPAR_OS_VIZINHOS_DA_ARENA",
    "LINK_ENTRAR_PCP",
    "LINK_SAIR_PCP",
    "MAX_MORTES_DOS_PEIXES",
    "MAX_MORTES_NA_LIMPEZA_DE_SERVOS",
    "MAX_REVIVERES_POR_ESTAGIO",
    "MAX_SEGUNDOS_BOSS",
    "MINUTOS_ENTRE_COMIDAS_DO_PET",
    "MORTES_SEGUIDAS_PARA_PARAR",
    "NOMES_DOS_BOSSES",
    "NOME_DA_TELEPORT_STONE",
    "NPC_ENTRADA",
    "NPC_NOME",
    "NPC_SAIDA",
    "PARTIU_DO_NPC",
    "PASSO_DA_ESPERA_DA_COLEIRA",
    "PAUSA_DROPS_POS_BOSS",
    "PEIXES_DO_CORAL",
    "PERNAS_DA_VIAGEM",
    "PERNAS_PELA_MEMORIA",
    "PERNAS_QUE_A_PEDRA_PULA",
    "PONTO_DE_SAIDA",
    "PONTO_ENTRADA_CLOUD_ISLAND",
    "PONTO_INTERMEDIARIO_CLOUD_ISLAND",
    "POST_OFFICERS_INICIAIS",
    "POUSOS_DAS_PERNAS",
    "PRECISAO_NO_PONTO_DO_NPC",
    "RAIO_ANTES_DO_YE_CHUN",
    "RAIO_COLEIRA_SPOT",
    "RAIO_DOS_PEIXES_DO_CORAL",
    "RAIO_DO_AGGRO_AO_REVIVER",
    "RAIO_DO_ENCONTRO",
    "RAIO_DO_PONTO_INTERMEDIARIO",
    "RAIO_DO_POUSO",
    "RECOLHIMENTOS_SEGUIDOS_PARA_DESISTIR",
    "RETOMAR_A_VIAGEM_PELA_POSICAO",
    "REVIVAR_E_CONTINUAR_NA_CAVE",
    "ROTA_DE_VIAGEM",
    "ROTA_DE_VOLTA_NA_CAVE",
    "SALTO_DE_TROCA_DE_MAPA",
    "SEGUNDOS_DE_BUSCA_DO_SERVO",
    "SEGUNDOS_DE_DESISTENCIA_DA_COLEIRA",
    "SEGUNDOS_DE_LUTA_POR_SERVO",
    "SEGUNDOS_ENTRE_BREAK_SOUL",
    "SEGUNDOS_ENTRE_MANUTENCOES",
    "SEGUNDOS_ENTRE_TABS_SEM_ALVO",
    "SEGUNDOS_ENTRE_VIGIAS",
    "SEGUNDOS_MORTO_DENTRO",
    "SEGUNDOS_MORTO_FORA",
    "SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR",
    "SPECTER_SERVANT",
    "TEMPO_LIMPEZA_1",
    "TEMPO_LIMPEZA_2",
    "TENTATIVAS_DE_ACHAR_O_BOSS",
    "TENTATIVAS_DE_ENCOSTAR",
    "TETOS_DE_ESTAGIO",
    "TETO_ANTES_DO_YE_CHUN",
    "TETO_DA_PERNA",
    "TETO_DA_TROCA_ENTRADA",
    "TETO_DA_TROCA_SAIDA",
    "TETO_DO_AGGRO_AO_REVIVER",
    "TETO_DO_VOO",
    "TIMEOUT_DC_CONFIRM",
    "TIMEOUT_SINCRONIZACAO",
    "TIMEOUT_TRAVADO",
    "VIAGEM_PELAS_PERNAS",
    "VIAGEM_PELA_MEMORIA",
    "WAYPOINTS_PROBLEMATICOS",
    "WRAP_UP_FIGHT_S",
    "YE_CHUN",
    "ZONAS_DA_VIAGEM",
    "Fase",
    "chegou_da_perna",
    "dentro_do_pcp",
    "na_cloud_island",
    "nomes_do_boss",
    "perna_da_posicao",
    "posicao_esta_fora_do_pcp",
    "teto_da_fase",
    "tolerancia_do_waypoint",
]
