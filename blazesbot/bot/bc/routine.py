"""
Rotina boss-rush da Bewitcher Cave, como máquina de estados CONSCIENTE DE ONDE ESTÁ.

=========================================================================
O CICLO
=========================================================================

    SITUAR ......... olha onde o personagem está e entra no estado certo
    PREPARAR ....... pet, buffs, câmera
    ATE_A_ENTRADA .. Transport Fay -> Ghost Din Woods -> caminha até o
                     Skull Herald, na coordenada (1395,-635)
    ENTRAR ......... monta o time de reset, View Reset, e insiste em entrar
                     A CADA ~1 SEGUNDO enquanto continuar do lado de fora
    CURAR .......... sai do time e cura, se fizer falta -- já DENTRO da cave
    ATE_O_ALTAR .... 58 waypoints até o patamar do Altar Stone (218,45)
    ENTRAR_NO_COVIL  Altar Stone -> "Secret Cemetery"
    ATE_OS_GUARDAS . (187,-405) -> (104,-406)
    GUARDAS ........ desmonta, mata os quatro mobs (sem AoE) e senta 4 s
    ATE_O_BOSS ..... (80,-406)
    BOSS ........... luta, com as duas fases
    SAIR ........... (81,-398) -> Skull Herald -> "Leave Bewitcher Cave"
    MANUTENCAO ..... se a bolsa apertou (espaço livre abaixo da folga):
                     cidade, venda, recompra
    -> volta a ATE_A_ENTRADA

Ignorar todos os mobs do caminho é o ponto do desenho: nenhum mob do trajeto é
atacado, o que reduz drasticamente o tempo por run e o risco de morrer em pack.
Só morrem os quatro guardas do covil e o boss.

=========================================================================
A REGRA QUE MUDOU TUDO: NUNCA AGIR SEM SABER ONDE ESTÁ
=========================================================================

Antes, cada estado assumia que o anterior terminou onde deveria. Isso quebra na
primeira interferência -- e interferência é a regra, não a exceção: lag, rollback,
o próprio jogador clicando no mapa, um teleporte que não pegou.

Agora TODO estado começa perguntando onde o personagem está
(`RastreadorDeLocal`) e, quando a resposta não é o esperado, se corrige antes de
executar qualquer clique. Isso vale dentro e fora da cave:

  * fora da rota da cave  -> retoma pelo waypoint mais próximo (respeitando a
                             geometria apertada do Secret Altar);
  * saiu da coordenada da entrada durante as tentativas -> volta para ela;
  * está dentro da cave quando esperava estar fora -> pula direto para a
                             travessia, sem tentar entrar de novo;
  * está na cidade quando esperava estar em Ghost Din Woods -> refaz o
                             transporte.

E o mais importante: NADA disso depende de o nome do lugar ser legível. Ele já
falhou duas vezes em produção; a coordenada nunca falhou.

=========================================================================
DECISÕES DE TEMPO
=========================================================================

* A entrada é DISPUTADA. A tentativa custa ~1 s (ver `ui_service`), e não os 10
  a 14 s da versão anterior -- nesse tempo outra conta entra no seu lugar.
* A CURA acontece DEPOIS de entrar, não antes de sair. A espera para entrar
  regenera vida de graça; curar antes gastaria poção que a espera devolveria.
* O PET não é alimentado dentro da cave (exige desmontar). Se a comida está perto
  de vencer, ele é alimentado ANTES de entrar.
"""
from __future__ import annotations

import time
from enum import Enum, auto

from ...config import CAVE_BC
from ...core import (
    calibracao,
    catador,
    diario,
    espera,
    logmodo,
)
from ...core.bolsa_pela_memoria import avisar_se_a_venda_nao_liberou, poucas_vagas
from ...core.caixas_do_reviver import ok_da_caixa_de_reviver
from ...core.client_gate import reset_success_log_for_run
from ...core.loot_do_boss import catar_os_cadaveres
from ...core.lugares import LUGAR_FORA_DA_CAVE
from ...core.rota import em_rodizio
from ...core.vision import capture_window, frame_is_blank
from .. import (
    caminho_do_jogo,
    hotbar,
    mana_da_cave,
    pedido_de_entrada,
    prova_de_travamento,
    zoom_do_minimapa,
)
from ..context import BotContext, Disconnected, FarmDesligado, StopRequested
from ..destravar_pelo_chao import destravar_pelo_chao
from ..esconder import EsconderOsJogadores
from ..espera_do_reseter import esperar_o_reseter
from ..navegacao import Navigator
from ..pacote_de_coragem import usar_os_pacotes_de_coragem
from ..rotina_de_cave import FALHAS_EM_SEQUENCIA, UMA_HORA_SEM_FECHAR_RUN, RotinaDeCave
from ..team import TeamService
from ..watchdog import DcReason, Watchdog
from . import mapa_bc, mob_encostado, rota_da_fay, runs_desde_a_venda, sonda_da_entrada
from .combat import CombatEngine
from .identidade_do_boss import NOME_DO_BOSS
from .localizacao import RastreadorDeLocal
from .ui_service import TOLERANCIA_DO_NPC_DA_ENTRADA, UIService
from .vendor import VendorService

# Nome que o jogo mostra do lado de FORA da cave, na porta dela.
# Vem do catálogo para não existirem duas grafias do mesmo nome: é o mesmo lugar
# que `localizacao.py` força quando o X denuncia o nome preso.
LOCAL_DA_ENTRADA = LUGAR_FORA_DA_CAVE

# ===========================================================================
# O ORÇAMENTO DA DISPUTA -- seis tentativas em dez segundos
# ===========================================================================
#
#     10,00 s / 6 tentativas ............ 1,667 s por volta
#     ação mecânica medida .............. 1,060 s   (é do jogo, não encurta)
#     ----------------------------------------------
#     para reconhecer e reagir ..........   0,607 s
#
# Os dois números abaixo dividem esses 0,607 s, e a soma deles é o que não pode
# passar de 0,60. Não é preferência, é a aritmética da meta.
#
# JANELA: por quanto tempo perguntar "entrei?" depois de mandar o pedido.
#
# 0,25 -> 0,12 em 13/10/2026 (pedido do usuário: mais tentativas por segundo),
# o mesmo corte que a HH fez (`hh/entrada.TETO_DA_ENTRADA`). Medido nos logs de
# 11-13/10, 67 entradas confirmadas: p50 1 ms, 17 (25%) acima de 120 ms, máximo
# 264 ms. A janela inteira era paga nas ~17.600 tentativas que NÃO entram (263 ms
# cada, metade do custo da volta). A entrada lenta não se perde: o topo da volta
# seguinte lê "Já estou dentro da cave", e a trava `ui_service._ainda_estou_fora`
# impede o clique no link se ela chegar no meio dos dois cliques.
#
# 0,12 -> 0,001 em 12/11/2026 (usuário), com a entrada por ClientGate: a pergunta
# vai uma vez e a próxima tentativa sai na hora (~4,3 -> ~8,3 por segundo). Ganho
# NÃO medido: a disputa durou o mesmo em n=6 x 7, como no A/B abaixo. O orçamento
# acima descreve o clique legado. Ver `docs/decisoes/cliques-e-resolucao.md`.
JANELA_DE_RECONHECIMENTO = 0.001

# A/B AO VIVO da janela acima (auditoria de 01/11/2026; usuário: entrar "é pura
# sorte", a vaga é de quem pede na hora certa). Em 155 mil tentativas, 99,7%
# dormem os 0,12 s inteiros sem entrar; com 0 a pergunta vai UMA vez e a próxima
# tentativa sai na hora (~3 -> ~5 por segundo). Troca a cada 10 min do relógio
# (`core.rota.em_rodizio`); a linha "DENTRO da cave" diz qual valeu. Métrica:
# tentativas e segundos de disputa por entrada. Vazio volta à constante.
# Resultado (01/11/2026, 3,3 h): 0,12 -> n=16, 67 s de disputa, 218 tentativas;
# 0 -> n=15, 79 s, 345 tentativas. 35% mais tentativas por segundo e nenhum
# ganho: não é sorteio por clique. Ficou o 0,12 até 12/11/2026 (nota acima).
JANELAS_EM_TESTE: tuple[float, ...] = ()

# PASSO: de quanto em quanto tempo perguntar, dentro da janela. A pergunta é uma
# leitura de memória (posição e nome do lugar), custa microssegundos -- por isso
# dá para repeti-la doze vezes por janela em vez de esperar cego.
PASSO_DO_RECONHECIMENTO = 0.04

# E O INTERVALO ENTRE TENTATIVAS quase desaparece: a janela de reconhecimento já
# é a espera, e ela termina no instante em que a resposta chega. Isto aqui é só
# uma folga mínima para o cliente respirar entre duas rajadas de cliques -- com o
# jitter de sempre, porque cadência perfeitamente regular é assinatura.
#
# Era 0,35 s, somados a outros 0,35 s dormidos dentro da tentativa depois do
# clique no link. Os dois eram cegos: entrar em 50 ms só era percebido 700 ms
# depois.
#
# 13/11/2026: o número mora em `bot/pedido_de_entrada` -- um só para todas as
# caves (era 0,025 aqui e 0,02 na HH).
ESPERA_ENTRE_TENTATIVAS = pedido_de_entrada.ENTRE_PEDIDOS

# Teto de tempo insistindo na entrada. Duas horas é muito de propósito: o caminho
# de volta até a porta custa teleporte, caminhada e moedas, então abandonar é
# sempre pior que insistir. O que interrompe de verdade é parar o bot, cair a
# conexão ou o personagem sair do lugar.
MAX_SEGUNDOS_ENTRADA = 1 * 60 * 60.0

# De quanto em quanto tempo o log conta como vai a disputa. Era a cada 15
# tentativas; com um pedido por quadro seriam 4 linhas por segundo. O intervalo
# é o mesmo de todas as caves (`pedido_de_entrada`).

# QUANDO TIRAR A PROVA DA PORTA (`prova_de_travamento.guardar`). Era na 15ª
# tentativa de toda abertura do bot, e a varredura do heap PARA o laço:
# medido 24/10/2026, 10 a 17 s sem nenhum clique, 5 vezes no dia -- era o
# "para de tentar por uns segundos" que o usuário viu. A prova só serve para
# porta TRAVADA de verdade; 900 tentativas são ~5 min a 0,33 s por tentativa
# (medido no mesmo dia), contra ~100 s de disputa média.
#
# POR TEMPO desde 14/11/2026: com o pedido pela memória a disputa faz ~22
# tentativas/s, e as 900 chegavam aos 41 s de TODA disputa -- o laço parava
# ~10 s com a porta funcionando (medido: uma janela de 10 s a 3,1 pedidos/s,
# contra 22/s nas vizinhas). Os 300 s são os "~5 min" que as 900 queriam dizer.
TETO_DE_DISPUTA_SEM_PROVA = 300.0

# Quantas tentativas de clique no Altar Stone por CICLO, antes do vai-e-volta.
#
# O ritmo é: este número de tentativas, vai-e-volta por (231,45), este número de
# tentativas de novo, e assim por diante. O vai-e-volta é o descanso ENTRE ciclos --
# ele não substitui as tentativas, ele as reinicia.
#
# Ver a contagem em `_do_entrar_no_covil`: ela REINICIA depois de cada vai-e-volta.
# Sem reiniciar, o contador ficava acima do limite para sempre e o personagem
# passava a andar entre as duas coordenadas fazendo uma tentativa por viagem.
TENTATIVAS_ANTES_DE_DESENCALHAR = 6

# A precisão exigida no patamar mora em `mapa_bc.PRECISAO_NO_PATAMAR_DO_ALTAR`.
# Ela saiu daqui porque o `ui_service` também precisa dela: os dois lados -- quem
# ANDA até o ponto e quem CONFERE antes de clicar -- têm que ler o mesmo número
# por construção. Ver o comentário lá, e o incidente da tolerância 3.

# Orçamento do ajuste fino do patamar: quantos `goto` apertados tentamos e por
# quanto tempo cada um.
#
# MAIS TENTATIVAS, CADA UMA MAIS CURTA (era 4 x 8 s = até 32 s). O caso normal é
# andar 1 ou 2 unidades, medido em 1 a 2 segundos -- oito segundos por tentativa
# era orçamento para um trajeto que não existe. O teto novo é 18 s com 50% mais
# chances, e cada falha volta ao laço mais rápido.
TENTATIVAS_DE_ENCOSTAR_NO_ALTAR = 6
# 1,5 -> 2,5 em 01/11/2026: com o teto valendo de verdade, 9 de 41 ajustes
# estouraram e só 3 eram rollback; o ajuste bom leva até 2,0 s (bloco abaixo).
SEGUNDOS_POR_TENTATIVA_NO_ALTAR = 2.5

# O 1,5 s acima NUNCA valeu: `Navigator.goto` faz `max(5.0, ...)` no teto, e o
# log mostrava "teto 5s". Medido em 31/10-01/11/2026 (conta01, ~120 ajustes): o
# ajuste que dá certo leva 0,5 a 2,0 s (mediana 1,2 s); o que falha (~14%) é
# ROLLBACK do servidor logo na chegada -- o personagem sai de (224,44) para
# (193..204, 33..43) e fica PARADO ali (o log repete "sem progresso ... distância
# 18" três vezes com o mesmo número), e o laço gastava 5 s + a espera até o
# `Rollback no ajuste fino` agir. Não é o clique: a mesma posição de partida e o
# mesmo clique dão certo nos outros 86%. `True` = chama `follow_path` direto, que
# respeita o teto de verdade; `False` = o `goto` de sempre (piso de 5 s).
AJUSTE_FINO_RESPEITA_O_TETO = True

# Quão perto do ponto do boss conta como "estou no waypoint".
#
# É o primeiro passo da sequência que autoriza sair da cave, e ele é conferido a
# cada volta do estado BOSS -- que se repete quando a luta não fecha. Frouxo de
# propósito: o personagem se mexe durante a luta, e exigir precisão aqui faria o
# bot refazer a caminhada por dois passos de deslocamento. É o mesmo valor que o
# SITUAR usa para reconhecer o ponto do boss.
TOLERANCIA_DO_PONTO_DO_BOSS = 15

# ===========================================================================
# VENDA DE DENTRO: O RETORNO SÓ FUNCIONA FORA DE BATALHA
# ===========================================================================
#
# Regra do usuário (13/11/2026): boss morto, Gun Witch encostado => sai pela
# porta; nada encostado => a flag baixa sozinha e o retorno funciona. Medido
# no log do Bob: ~220 retornos de dentro fora de batalha, todos chegaram; o
# único EM batalha falhou 3/3 e virou laço de 2 h (`docs/decisoes/venda.md`).
#
# Raio do "encostado": `bc/mob_encostado.RAIO` (um número, um lugar).
# Quanto esperar a flag baixar sem mob encostado. A queda depois do boss morto
# é bimodal, ~9,9 s na maioria e ~1,85 s no resto (481 runs,
# `docs/REGRAS-DO-JOGO.md`); 20 s é o dobro da moda lenta. Estourou: porta.
TETO_PARA_SAIR_DE_BATALHA_ANTES_DO_RETORNO = 20.0

# ===========================================================================
# USO DO PACKAGE_COURAGE (pós-boss, ANTES de ativar a montaria e sair)
# ===========================================================================
#
# O gesto (abrir a bolsa, achar os `package_courage` em cor e clicar com o
# botão DIREITO em cada um) subiu para `bot/pacote_de_coragem.py` em
# 22/10/2026, porque o PCP usa o MESMO gesto (e só se o usuário marcar a caixa).
# Os números medidos (limiar, rodadas, tempos) moram lá. O BC chama sem condição.


# Carinha amarela no fim da barra de digitação do chat. Ela SÓ existe com o chat
# aberto, e é por isso que o template é ela e não a barra inteira: ao lado do
# `say:` fica o texto digitado, que muda -- um template com texto variável
# envelhece na primeira mensagem. Ver `core/esconder_jogadores.py`.

# O botão "Pick up all" (template, limiar, busca) subiu para `core/catador.py`
# em 30/09/2026 (T3-05): é do jogo, não da cave. É o SUMIÇO dele que diz "pegou
# tudo" -- palavras do usuário.

# ===========================================================================
# CANDIDATOS DO `ADDR_LOOT_WINDOW`, para a calibração
# ===========================================================================
#
# O endereço em uso é herdado do GhostBot na versão antiga do cliente e nunca
# foi confirmado nesta versão -- é por isso que `loot_window_open()` não decide
# nada e vai só para o log.
#
# O candidato `+0x60` é o deslocamento MEDIDO entre as duas versões
# (`core/rebase.py`), e é o mesmo padrão que já explicou três endereços
# "quebrados neste cliente".
#
# O gabarito é o botão "Pick up all" na tela, que é o único lugar do bot onde a
# resposta certa está desenhada. Ver `_provar_a_janela_de_loot`.
CANDIDATOS_DA_JANELA_DE_LOOT = (0x0105B958, 0x0105B9B8)
# Limiar do casamento da carinha. Alto porque ela é um ícone pequeno e fixo: no
# quadro real ela casou a 1.00 e não casou em NENHUM outro lugar da tela, mesmo
# a 0.95. Um limiar frouxo aqui é pior que um apertado -- falso positivo faria o
# bot achar que o chat está aberto e apertar Enter, ABRINDO o que estava fechado.



# DUAS PERGUNTAS DIFERENTES sobre a mesma coordenada, e por isso dois números.
#
# 1. "ESTOU PERTO DA ENTRADA?" -- decide se dá para pular o transporte e ir direto
#    tentar entrar, em vez de refazer o trajeto por Stone City. É uma pergunta
#    grossa, e 12 unidades respondem bem.
TOLERANCIA_DA_ENTRADA = 12

# 2. "POSSO CLICAR NO SKULL HERALD?" -- o diálogo dele só abre de (1395,-635).
#    Aqui 12 é frouxo demais: a 12 unidades o clique já cai no chão, o personagem
#    anda, e a tentativa seguinte erra por estar ainda mais longe.
#
#    O número mora no `ui_service`, junto do clique que ele protege, e é o mesmo
#    que `garantir_coordenada_da_entrada` usa. Importar em vez de repetir: dois
#    valores para a mesma pergunta divergiriam em silêncio, e o sintoma seria o bot
#    achando que pode clicar enquanto a outra metade do código sabe que não.
LIMITE_PARA_VOLTAR = TOLERANCIA_DO_NPC_DA_ENTRADA

# DESVIO NA PORTA NÃO REFAZ O PREPARO (30/10/2026, padronizado com a HH). Ligado,
# cada desvio fazia View Reset + desobstruir (cliques ESQUERDOS de UI, que andam
# se errarem) e apagava o ponto do NPC e do link, forçando a redescoberta por
# imagem (~0,8 s) -- 962 desvios só na conta01 de 27 a 30/10. Voltar à coordenada
# exata devolve a mesma câmera, então os pontos aprendidos continuam valendo; a
# redescoberta segue existindo depois de `FALHAS_ANTES_DE_REDESCOBRIR` falhas.
REPREPARAR_A_ENTRADA_NO_DESVIO = False

# Os ~8 u do boss ao Skull Herald da saída vão A PÉ (31/10/2026, pedido do
# usuário). Montar custava 1,3-2,3 s para um trecho de 1-2 s; o boss já está
# morto, então a regra "nunca a pé na cave" (que é para CHEGAR no boss) não
# se aplica. False volta a montar.
#
# DESLIGADO na prova ao vivo do mesmo dia: a espiral do Skull Herald MONTA antes
# de clicar (regra do usuário de 13/10/2026, `espiral_de_dialogo`: clique direito
# em monstro ataca, montado é ignorado). A montaria só mudou de lugar e saiu
# mais cara: boss -> fora da cave 6,8 s a pé contra 5,3 s montado.
#
# RELIGADO (07/11/2026, ideia do usuário, conta medida ao vivo): o "Leave" deixa em
# (1395,-629), a 6 u da entrada (ATE_A_ENTRADA levou 0,0 s, conta01 21:56:03) --
# os 220 u da trilha eram o caminho da FAY, não o da saída. Montado, a run paga a
# montaria no boss (1,3-2,3 s), monta de novo FORA para 1 waypoint de 6 u
# ("montando antes de percorrer 1 waypoint(s)", 21:56:06) e desmonta ao entrar
# para curar (~1 s). A pé paga só ~0,55 s a mais nos ~8 u até o Skull Herald.
# Agora a montaria deixa de ser exigida do SAIR até entrar de novo (a espiral
# também vai a pé; clique direito em NPC só abre o diálogo -- REGRAS-DO-JOGO); a
# venda (viagem à cidade), o SITUAR e o preparo de dentro religam.
SAIDA_A_PE = True

# As RODADAS DE LIMPEZA DOS GUARDAS saíram junto com a contagem de mortes.
#
# Elas existiam para garantir que os quatro guardas estivessem com HP ZERO antes de
# ir para a coordenada do boss -- uma rodada só podia terminar com um guarda vivo
# se a mira se perdesse. Isso pressupunha ler o endereço e o HP de cada guarda, que
# é justamente o que o fluxo por flag de combate não faz.
#
# Quem responde "acabou" agora é a flag desligar de forma confirmada. Não há mais o
# que repetir: ou a flag baixou (todos caíram) ou o prazo estourou, e nesse caso
# repetir a fase não ajudaria -- o problema seria a flag, não a mira.


class State(Enum):
    SITUAR = auto()
    PREPARAR = auto()
    ATE_A_ENTRADA = auto()
    ENTRAR = auto()
    PREPARAR_DENTRO = auto()
    ATE_O_ALTAR = auto()
    ENTRAR_NO_COVIL = auto()
    ATE_OS_GUARDAS = auto()
    GUARDAS = auto()
    ATE_O_BOSS = auto()
    BOSS = auto()
    SAIR = auto()
    MANUTENCAO = auto()
    RECUPERAR = auto()


# Estados que acontecem DENTRO da instância, com os mobs da cave vindo atrás.
# Ali o bot corre com pausas mínimas entre estados; fora da cave não há pressa e
# folga de tempo é preferível.
ESTADOS_DENTRO_DA_CAVE = frozenset({
    State.PREPARAR_DENTRO, State.ATE_O_ALTAR, State.ENTRAR_NO_COVIL,
    State.ATE_OS_GUARDAS, State.GUARDAS, State.ATE_O_BOSS, State.BOSS,
    State.SAIR,
})
# A PAUSA ENTRE ESTADOS, dentro e fora da cave. Eram literais no laço; quem as
# aplica agora é o laço comum, `bot/rotina_de_cave.py`.
PASSO_DENTRO_DA_CAVE = 0.06
PASSO_FORA_DA_CAVE = 0.15


# Quantas rodadas de "não vendeu ⇒ roda mais uma run de BC ⇒ tenta de novo"
# antes de desligar o BC da conta. Número do usuário (18/08/2026).
#
# A run de BC no meio não é espera: ela troca de mapa, e é a troca de mapa que
# reescreve o nome do lugar -- a leitura que fica presa na área anterior e faz o
# bot achar que não está em Stone City. Ver `bot/bc/localizacao.py`.
RODADAS_DE_VENDA_ANTES_DE_DESLIGAR = 3

# FREIO DA TRAVESSIA (01/11/2026). `_falhar(SITUAR)` seguido de `_succeed(ATE_O_ALTAR)`
# zera `consecutive_failures`, então "Falhei na travessia" nunca escalava: nos logs
# do Bob foram 3297, 1490 e 38 falhas seguidas sem chegar ao covil (76 e 164 min
# vai-e-volta wp9<->wp11, HP caindo até morrer, 3 mortes); na conta01, 107 (a
# parede de 31/10) e 11. As 11 que se resolveram sozinhas ficam abaixo do teto.
# Contador PRÓPRIO, zerado só pela chegada ao covil (travessia com sucesso) ou
# pelo próprio freio. Estourou: volta à cidade (Guild Token/Return Charm) e a
# run recomeça. Interruptor: False = comportamento de antes.
FREIO_DA_TRAVESSIA = True
FALHAS_DE_TRAVESSIA_ATE_SAIR = 15   # TETO: cada falha custa de 1 a 198 s medidos


class BossRushRoutine(RotinaDeCave):
    """Executa ciclos de boss-rush até parada ou desconexão.

    O LAÇO é o de `bot/rotina_de_cave.py`, comum às duas caves. Daqui saem o
    que ele pergunta (os atributos abaixo) e o que é regra do BC (os ganchos
    `_anunciar_a_largada`, `_antes_do_laco` e `_ao_comecar`).
    """

    NOME = "BC"
    CAVE = CAVE_BC
    TETO_SEM_FECHAR_RUN = UMA_HORA_SEM_FECHAR_RUN
    LARGADA = "largada do BC"
    PASSO_DENTRO = PASSO_DENTRO_DA_CAVE
    PASSO_FORA = PASSO_FORA_DA_CAVE
    ESTADO_INICIAL = State.SITUAR
    ESTADO_DE_RECUPERAR = State.RECUPERAR
    ESTADOS_DENTRO_DA_CAVE = ESTADOS_DENTRO_DA_CAVE
    ESTADOS_DE_BOSS = frozenset({State.GUARDAS, State.BOSS})

    def __init__(self, ctx: BotContext) -> None:
        self.ctx = ctx
        self.local = RastreadorDeLocal(ctx.memory, ctx.log, ctx.account_login)
        self.nav = Navigator(ctx, mapa_bc)
        self.combat = CombatEngine(ctx, self.nav)
        # LIGA O PORTAO DA MONTARIA NO COMBATE. Em batalha o jogo recusa montar,
        # e o portao insiste sem teto -- foi assim que a run de 31/08 ficou 24
        # minutos parada no waypoint dos Gun Witch (ver o bloco "DESTRAVAMENTO"
        # no topo de `combat.py`). A rotina e quem pode fazer esta ligacao:
        # `combat` ja importa `navigation`, e o contrario faria ciclo.
        self.nav.destravar_o_combate = self.combat.limpar_o_combate
        # CONGELAMENTO também na BC (usuário, 23/11/2026): a conta01 congelou 12
        # min em Stone City. Era só da HH. Ver `bot/congelamento.py`.
        self.nav.congelamento.ligado = True
        self.vendor = VendorService(ctx, self.nav)
        # O TRUQUE DO F12 subiu para `bot/esconder.py` em 10/09/2026, quando a
        # HH passou a precisar do mesmo. Ver a documentação de transição lá.
        self.esconder = EsconderOsJogadores(ctx)
        # O nick do BC é o padrão do `TeamService`; passar explícito
        # deixa as duas caves simétricas e o leitor sem dúvida.
        self.team = TeamService(
            ctx, nick_do_reset=lambda: ctx.settings.reset_nick)
        # Um navegador só por conta, compartilhado. Ele guarda o cronômetro da
        # tecla da montaria e a recarga da skill de velocidade; duplicá-lo faria
        # dois donos do mesmo interruptor.
        self.ui = UIService(ctx, self.nav)
        self.watchdog = Watchdog(ctx)
        # O watchdog também vive no ctx, para que `tick()` (chamado por todos os
        # laços de combate e navegação) consiga detectar quedas no meio de uma fase
        # sem depender do `_guard()` rodar no topo do laço principal.
        ctx.watchdog = self.watchdog
        self.state = State.SITUAR
        self.consecutive_failures = 0
        # Índice por onde retomar o caminho até o altar. Diferente de zero quando
        # o bot descobre que o personagem já está no meio da cave -- refazer o
        # trajeto do começo seria andar de ré por meia cave.
        self._retomar_altar_em = 0
        # Falhas de travessia sem chegar ao covil; ver `FREIO_DA_TRAVESSIA`.
        self._falhas_de_travessia = 0

        # A SEQUÊNCIA DO BOSS SE COMPLETOU NESTA RUN?
        #
        # É a única autorização para sair da cave, e ela registra um FATO
        # observado: o personagem estava no waypoint do boss, ENTROU em batalha e
        # SAIU de batalha. Nem coordenada nem nome de lugar substituem isso -- o
        # NPC de saída fica a oito unidades do boss, e decidir por distância ali
        # já mandou o bot embora com o boss vivo.
        #
        # Zerado ao entrar na cave: cada instância tem a sua própria sequência.
        #
        # Começa em False quando o bot é ligado. Se o processo for reiniciado com
        # o personagem já dentro do covil e o boss JÁ MORTO, o bot vai ao waypoint
        # do boss, a luta forçada não começa e o bot sai (`_covil_sem_boss`).
        self._boss_derrotado = False

        # Tentativas de abrir o portal do Altar Stone nesta ida. A partir da
        # segunda, cada tentativa é precedida do vai-e-volta por (231,45).
        self._tentativas_no_altar = 0

        # Posição do personagem no clique ANTERIOR no Altar Stone. Serve para
        # saber se ele andou entre uma tentativa e outra -- e só forçar o View
        # Reset quando andou.
        self._posicao_do_ultimo_clique_no_altar: tuple[int, int] | None = None

        # Contagem de runs do gatilho de venda ("vender a cada N runs"). Guarda
        # em que run a última venda aconteceu; a diferença para `ctx.stats.runs`
        # é o que `_seguir_depois_de_sair` compara com `runs_before_selling`.
        # O `_antes_do_laco` refaz a base no começo de cada execução a partir do
        # que está gravado em disco (`bc/runs_desde_a_venda.py`, 24/11/2026).
        self._runs_na_ultima_venda = 0
        # A última venda terminou com a bolsa ainda quase cheia (invendável):
        # a antecipação pela bolsa se cala até a próxima, senão venderia toda run.
        self._venda_nao_liberou = False
        # Rodadas de "não vendeu ⇒ mais uma run de BC ⇒ tenta de novo".
        # POR EXECUÇÃO DO BOT, como a contagem de runs do gatilho ao lado, e
        # zerada quando uma venda dá certo (ver `_do_manutencao`).
        self._rodadas_de_venda_falhas = 0

    # ==================================================================
    # Utilidades
    # ==================================================================

    def _guard(self) -> None:
        """Checa parada e saúde da sessão. Levanta se algo está errado."""
        self.ctx.raise_if_stopped()
        state = self.ctx.snapshot()
        reason = self.watchdog.check(state)
        if reason is not DcReason.NONE:
            raise Disconnected(reason.value)
        if state.dead:
            self.ctx.log.warning("Personagem morto detectado")
            self.state = State.RECUPERAR

    def _falhar(self, message: str, *args: object, next_state: State = State.RECUPERAR) -> None:
        self.consecutive_failures += 1
        self._falhou = True   # a bolinha amarela: `RotinaDeCave._apurar_o_problema`
        self.ctx.log.warning(message + " (falha %s)", *args, self.consecutive_failures)
        self.state = next_state

    def _succeed(self, next_state: State) -> None:
        self.consecutive_failures = 0
        self.state = next_state

    def _situacao(self, marco: str | None = None):
        """Releitura de onde o personagem está, registrada no diário."""
        return self.local.atualizar(marco)

    # ==================================================================
    # SITUAR -- a inteligência que evita refazer o que já está feito
    # ==================================================================

    def _do_situar(self) -> None:
        """Olha onde o personagem está e entra no estado que faz sentido.

        Roda no começo do ciclo e sempre que algo sai do roteiro. É o que evita as
        duas bobagens mais caras:

          * REFAZER o que já está feito. Se o personagem já está em Ghost Din
            Woods na coordenada da entrada, abrir o painel de arredores e
            caminhar até o Skull Herald é gasto puro -- ele já está lá.
          * AGIR DO LUGAR ERRADO. Tentar entrar na cave estando DENTRO dela faz o
            clique cair no chão e o personagem sair andando da rota.

        A decisão é pela COORDENADA, não pelo nome do lugar: a coordenada nunca
        falhou nos logs e o nome já falhou duas vezes.
        """
        ctx = self.ctx
        # Quem chegou aqui vindo do SAIR (falha na entrada -> RECUPERAR -> SITUAR)
        # está a pé (`SAIDA_A_PE`). Na porta, continua a pé; o arranque já
        # chega montado (`_anunciar_a_largada`).
        estava = self.nav._exigir_montaria
        self.nav._exigir_montaria = True  # relogin/RECUPERAR: viagem pode ser longa
        s = self._situacao("situando")

        if not s.confiavel:
            ctx.log.warning(
                "Não consigo ler a posição do personagem; não dá para decidir o "
                "que fazer. Aguardando a memória."
            )
            ctx.tick(1.0)
            return

        ctx.log.info("Situando: %s", s.resumo())

        if s.dentro_da_cave:
            self._situar_dentro_da_cave(s)
            return

        self.local.esperar(LOCAL_DA_ENTRADA)

        if self.local.na_entrada_da_cave(TOLERANCIA_DA_ENTRADA):
            ctx.log.info(
                "Já estou na coordenada da entrada %s — não preciso do painel de "
                "arredores nem caminhar até o NPC. Vou direto tentar entrar.",
                mapa_bc.ENTRADA_EM_GHOST_DIN,
            )
            # Na porta não há viagem: os ~6 u até o Skull Herald seguem como
            # estavam. Medido 28/11/2026 (conta01): falha de time -> SITUAR
            # religava e montava 1,6 s para andar 0,7 s.
            self.nav._exigir_montaria = estava
            self._succeed(State.ENTRAR)
            return

        self._succeed(State.PREPARAR)

    def _situar_dentro_da_cave(self, s) -> None:
        """Já estou dentro: descobre em que trecho e retoma dali.

        A divisão é pela coordenada porque as duas metades da cave ficam em
        pedaços de mapa bem distantes: a travessia principal tem y entre -100 e
        180, e o covil do boss fica todo em y ≈ -400. Não há como confundir.
        """
        ctx = self.ctx
        pos = s.posicao
        ctx.log.info("Estou DENTRO da cave: %s", s.resumo())

        # -- covil do boss -------------------------------------------------
        if s.area == "Secret Cemetery" or (pos and pos[1] <= -350):
            # SÓ SAI SE O BOSS JÁ CAIU NESTA RUN.
            #
            # Esta era a segunda porta para fora da cave, e ela decidia por
            # DISTÂNCIA -- o que aqui não funciona: o NPC de saída está em
            # (81,-398) e o boss em (80,-406), a 8,06 unidades um do outro. Com um
            # raio de 8, um passo do personagem na direção do NPC bastava para o
            # bot achar que a run terminou e ir embora com o boss vivo.
            #
            # Quem responde agora é o registro do que ACONTECEU nesta run, não a
            # coordenada: a sequência waypoint -> entrar em batalha -> sair de
            # batalha.
            #
            # O PONTO DO BOSS TAMBÉM VALE, com o boss caído: (80,-406) fica a
            # 8,06 do NPC e o raio 8 sozinho mandava para "retomando a luta"
            # com o boss morto -- laço de 2 h e BC desligado (Bob, 13/11/2026,
            # retorno de dentro falhou e a MANUTENÇÃO devolveu ao SITUAR). O
            # SAIR já faz o ajuste fino até o NPC.
            if self._boss_derrotado and (
                    mapa_bc.distancia(pos, mapa_bc.POSICAO_DA_SAIDA) <= 8
                    or mapa_bc.distancia(pos, mapa_bc.POSICAO_DO_BOSS)
                    <= TOLERANCIA_DO_PONTO_DO_BOSS):
                ctx.log.info("Estou no covil e o boss já caiu nesta run; saindo")
                self._succeed(State.SAIR)
                return
            if (mapa_bc.distancia(pos, mapa_bc.POSICAO_DO_BOSS)
                    <= TOLERANCIA_DO_PONTO_DO_BOSS):
                ctx.log.info("Estou na posição do boss; retomando a luta")
                self._succeed(State.BOSS)
                return
            if mapa_bc.distancia(pos, mapa_bc.POSICAO_DOS_GUARDAS) <= 15:
                ctx.log.info("Estou na posição dos guardas")
                self._succeed(State.GUARDAS)
                return
            ctx.log.info("Estou no covil, ainda no caminho até os guardas")
            self._succeed(State.ATE_OS_GUARDAS)
            return

        # -- travessia principal -------------------------------------------
        onde = mapa_bc.onde_retomar(pos, mapa_bc.CAMINHO_ATE_O_ALTAR)
        self._retomar_altar_em = onde.indice
        ctx.log.info(
            "Retomando a travessia pelo %s (de %s waypoints) — %s",
            onde.indice + 1, len(mapa_bc.CAMINHO_ATE_O_ALTAR), onde.motivo,
        )
        # Chegou ao patamar do Altar Stone: só falta o portal.
        if onde.indice >= len(mapa_bc.CAMINHO_ATE_O_ALTAR) - 1 and onde.distancia <= 10:
            self._succeed(State.ENTRAR_NO_COVIL)
            return
        self._succeed(State.ATE_O_ALTAR)

    # ==================================================================
    # PREPARAR
    # ==================================================================

    def _do_preparar(self) -> None:
        ctx = self.ctx
        ctx.log.info("Preparando personagem")

        ctx.char_name = ctx.memory.char_name()
        if ctx.start_gold is None:
            ctx.start_gold = ctx.memory.gold()
        if not ctx.stats.started_at:
            ctx.stats.begin_session()
            ctx.stats.gold_start = ctx.start_gold

        ctx.apply_camera()
        ctx.tick(0.2)

        # ==============================================================
        # A SEQUÊNCIA DE INICIALIZAÇÃO, NESTA ORDEM
        # ==============================================================
        #
        # A ordem não é preferência: cada passo depende do estado que o anterior
        # deixa. Montado, o jogo IGNORA a tecla de pet, de comida e de buff, e não
        # devolve erro nenhum -- o bot "aperta e nada acontece". E a montaria tem
        # que ser o último passo, senão os passos seguintes a desfazem.

        # 1. RESET DE ESTADO: desmontar APENAS se necessário para pet/comida.
        #
        # A montaria é toggle (duas teclas rápidas cancelam). Itens/skills são
        # ignorados enquanto montado (sem erro). Só desmonta se:
        #   - pet precisa ser invocado (summon_on_login=True E pet não ativo)
        #   - pet precisa comer (feed_on_start=True E nunca comeu / tempo passou)
        # Se nada disso for necessário, MANTÉM montado — evita ciclo desnecessário.
        # A ÚNICA COISA QUE AINDA DESMONTA FORA DA CAVE: pet inativo.
        #
        # Regra do usuário, 25/08/2026 -- *"fora da cave BC ele só vai sair da
        # mount caso o pet não esteja ativo"*. Comida e buff saíram daqui e
        # foram para o PREPARO DE ENTRADA (`_do_preparar_dentro`), já dentro da cave.
        #
        # A exceção do pet é a certa: entrar sem pet significa invocar lá dentro,
        # e lá dentro parar para invocar é parar com o trem de mobs em cima.
        precisa_do_pet = (ctx.settings.pet.summon_on_login
                          and not ctx.memory.pet_active())
        if precisa_do_pet:
            ctx.log.info("Pet inativo: desmontando para invocar antes de sair")
            if ctx.memory.is_mounted():
                self.nav.ensure_dismounted()
            self.combat.ensure_pet()
        elif ctx.memory.is_mounted():
            ctx.log.info("Montaria ativa e o pet está de pé; mantendo montado")

        # A COMIDA NÃO É DADA AQUI. Mesmo com `feed_on_start`, ela espera o
        # preparo de entrada -- é lá que o personagem já está a pé por causa da
        # cura, e é lá que o desmonte é permitido.

        # 4. MONTARIA de volta, agora que nada mais exige estar a pé.
        montado = self.nav.garantir_montaria_para_andar(
            "sair para a rota depois do preparo")

        # 5. LIBERAÇÃO DO PATHING. O estado só avança aqui, e o log registra com
        #    que estado o deslocamento começa -- é a linha que explica um trajeto
        #    lento depois.
        ctx.log.info(
            "Preparo concluído | montaria=%s | pet=%s — liberando a navegação",
            montado, ctx.memory.pet_active(),
        )
        self._succeed(State.ATE_A_ENTRADA)

    # ==================================================================
    # ATE_A_ENTRADA
    # ==================================================================

    def _do_ate_a_entrada(self) -> None:
        """Vai até a coordenada da entrada da cave.

        O caminho é uma sequência de NPCs, não coordenadas:

            Transport Fay -> "Ghost Din Woods"  (teleporte, custa 7 moedas)
            Skull Herald  -> já é a entrada

        Cada etapa é PULADA se já estiver feita. Estar em Ghost Din Woods dispensa
        o transporte; estar na coordenada da entrada dispensa a caminhada. Fazer
        essas etapas por hábito custava um teleporte e uma travessia por volta.
        """
        ctx = self.ctx
        s = self._situacao("indo para a entrada")

        # Já está na porta: não há nada a fazer aqui.
        if self.local.na_entrada_da_cave(TOLERANCIA_DA_ENTRADA):
            ctx.log.info("Já estou na coordenada da entrada; pulando o trajeto")
            self._succeed(State.ENTRAR)
            return

        # A ALIMENTAÇÃO PRÉ-ENTRADA SAIU DAQUI em 25/08/2026.
        #
        # Ela existia porque "dentro da cave não dá: alimentar exige desmontar, e
        # desmontar no meio da travessia é parar com o trem de mobs em cima" -- e
        # isso continua verdade PARA A TRAVESSIA. Só que a comida não é dada no
        # meio da travessia: ela é dada no PREPARO DE ENTRADA (`_do_preparar_dentro`), com
        # o personagem já dentro, ainda parado e já a pé para curar.
        #
        # Com isso o trajeto até a entrada não desmonta mais por comida --
        # cumprindo a regra de que fora da cave só se desmonta por pet inativo.
        # A cadência não escorrega: o `PetFeeder` ancora no vencimento, então
        # atrasar a refeição não empurra as seguintes.

        ja_em_ghost_din = (s.local == LOCAL_DA_ENTRADA
                           or s.local_lido == LOCAL_DA_ENTRADA)
        if not ja_em_ghost_din:
            ctx.log.info("Local atual: %r — usando o transporte",
                         s.local or "desconhecido")
            if not self.ui.viajar_para_ghost_din_woods():
                # ==================================================
                # "FALHOU" NÃO É "NÃO ESTOU EM STONE CITY" -- 25/08/2026
                # ==================================================
                #
                # Falhar aqui QUASE SEMPRE significa que o personagem não está em
                # Stone City, e o item de retorno é a recuperação certa nesse
                # caso: ele leva para a cidade de qualquer lugar do mundo.
                #
                # Só que "quase sempre" deixou passar o caso medido: dentro de
                # Stone City, o clique no NPC pegava outro alvo (o White Eagle no
                # print do usuário), o diálogo não abria, e esta recuperação
                # gastava o item -- desmontando, usando (já estava na cidade:
                # nada acontece) e remontando. O usuário viu isso e descreveu
                # certo: *"ele desce da montaria, não faz nada, fica um pouco
                # parado, volta para a montaria"*.
                #
                # A POSIÇÃO responde a pergunta que a falha do clique não
                # responde. Estando na cidade, a recuperação certa é tentar de
                # novo -- e o `_encostar_na_fay` agora resolve a causa.
                # SEM TETO, ISTO PRENDEU A conta01 12 MIN (23/11/2026): congelada
                # em Stone City, 16 voltas aqui. Cada falha clica no chão (o que
                # destravou); a cada quarta seguida cai no item de retorno abaixo,
                # cujo teleporte também tira o personagem do lugar.
                quarta = (self.consecutive_failures + 1) % FALHAS_EM_SEQUENCIA == 0
                if mapa_bc.esta_em_stone_city(s.posicao, s.local) and not quarta:
                    destravar_pelo_chao(ctx)
                    ctx.log.warning(
                        "Não abri o transporte, mas ESTOU em Stone City "
                        "(posição %s). Não gasto item de retorno para ir aonde "
                        "já estou -- tentando de novo.", s.posicao)
                    self._falhar("Não abri o diálogo da Fay estando em Stone City",
                               next_state=State.ATE_A_ENTRADA)
                    return

                ctx.log.warning(
                    "Não achei o transporte (estou em %r, %s, fora de Stone City "
                    "ou preso nela). Usando o item de retorno.",
                    s.local or "lugar desconhecido", s.posicao,
                )
                diario.registrar_evento(
                    ctx.account_login, "fora-do-caminho",
                    f"sem transporte disponível em {s.local!r}; "
                    "usando item de retorno",
                    s.posicao, s.local,
                )
                self.vendor.voltar_para_a_cidade()
                self._falhar("Não consegui viajar para Ghost Din Woods",
                           next_state=State.SITUAR)
                return
            self._situacao("depois do transporte")
        else:
            ctx.log.info("Já estou em %s", LOCAL_DA_ENTRADA)

        self.nav.garantir_montaria_para_andar("ir até o NPC da entrada")
        # Da chegada da Fay, o menor caminho; senão (ou se não completou), o de sempre.
        if not (rota_da_fay.andar(ctx, self.nav) or self.ui.ir_ate_o_npc_da_cave()):
            self._falhar("Não cheguei no NPC da entrada da cave")
            return

        # CONFERE a chegada pela coordenada. O painel de arredores caminha até o
        # NPC, mas o trajeto pode ser interrompido -- e tentar entrar de longe faz
        # o clique cair no chão, o que só afasta mais o personagem.
        self._situacao("chegada na entrada")
        if not self.local.na_entrada_da_cave(TOLERANCIA_DA_ENTRADA):
            pos = self.local.situacao.posicao
            distancia = (mapa_bc.distancia(pos, mapa_bc.ENTRADA_EM_GHOST_DIN)
                         if pos else -1)
            ctx.log.warning(
                "O painel me deixou em %s, a %.0f unidades da entrada %s. "
                "Ajustando pelo minimapa.",
                pos, distancia, mapa_bc.ENTRADA_EM_GHOST_DIN,
            )
            if not self.nav.goto(mapa_bc.ENTRADA_EM_GHOST_DIN,
                                 tolerance=TOLERANCIA_DA_ENTRADA,
                                 max_seconds=60.0, usar_mapa=False):
                self._falhar("Não alcancei a coordenada exata da entrada",
                           next_state=State.ATE_A_ENTRADA)
                return

        self._succeed(State.ENTRAR)

    # ==================================================================
    # ENTRAR
    # ==================================================================

    def _voltar_para_a_entrada(self) -> bool:
        """Traz o personagem de volta à coordenada de onde a cave pode ser aberta.

        Acontece de verdade: um clique que não pega no NPC pega no CHÃO, e clicar
        no chão faz o personagem andar. Depois de alguns desses ele está longe
        demais e todas as tentativas seguintes falham -- sem que nada no bot
        percebesse o motivo.
        """
        ctx = self.ctx
        pos = self.local.situacao.posicao
        ctx.log.warning(
            "Saí da coordenada da entrada (estou em %s, a entrada é %s). "
            "Voltando antes de tentar de novo.",
            pos, mapa_bc.ENTRADA_EM_GHOST_DIN,
        )
        diario.registrar_evento(
            ctx.account_login, "fora-da-entrada",
            f"a {mapa_bc.distancia(pos, mapa_bc.ENTRADA_EM_GHOST_DIN):.0f} "
            "unidades da porta da cave" if pos else "posição desconhecida",
            pos, self.local.situacao.local,
        )
        # VOLTA PELO PAINEL DE ARREDORES, e não caminhando pela coordenada.
        #
        # `nav.goto` chegava perto -- tolerância de 6 -- e perto não serve: o
        # diálogo do Skull Herald só abre de (1395,-635). Pior, `goto` anda por
        # clique no chão, que é exatamente o movimento que tira o personagem do
        # lugar quando erra o NPC. Corrigir o desvio com a ferramenta que o causa
        # era o que fazia a run girar em falso na porta da cave.
        #
        # O painel manda caminhar até o NPC, não até um par de números, e pousa no
        # ponto certo -- é assim que o personagem chega ali na primeira vez.
        ok = self.ui.garantir_coordenada_da_entrada()
        if REPREPARAR_A_ENTRADA_NO_DESVIO:
            self.ui.preparar_entrada()
        return ok

    def _reconhecer_entrada(self, posicao_antes) -> bool:
        """Entrei? Responde em fatias curtas, sem espera fixa.

        É AQUI QUE O ORÇAMENTO DA DISPUTA SE CUMPRE. A meta de seis tentativas em
        dez segundos dá 1,667 s por volta; a ação mecânica custa 1,06 s medidos;
        sobram 0,60 s para reconhecer e reagir. Esta função é os 0,60 s.

        Antes havia uma espera fixa de 0,35 s DENTRO da tentativa (depois do clique
        no link) mais UMA leitura, e mais 0,35 s de intervalo entre tentativas.
        Duas esperas cegas somando 0,70 s, e a leitura só acontecia no fim da
        primeira -- ou seja, entrar em 50 ms era descoberto 350 ms depois.

        Agora a leitura é o relógio: `PASSO_DO_RECONHECIMENTO` de cada vez, até
        `JANELA_DE_RECONHECIMENTO`. Entrou, sai na hora; não entrou, a janela fecha
        e a próxima tentativa começa. A leitura é de memória -- posição e nome do
        lugar --, custa microssegundos, e é por isso que dá para repeti-la.

        PELO PONTO COMUM DESDE 25/09/2026 (`UIDoJogo.esperar_a_chegada`, cujo laço
        também dorme só o que falta para o teto). É ele que marca a troca de mapa
        para a comida do pet (`core/pet.trocou_de_mapa`): o laço próprio que
        morava aqui não marcava, e a comida do `_do_preparar_dentro` saía com o pet ainda
        sendo recriado no mapa novo -- a comida queimada que derrubou a
        felicidade de 94 para 45 na HH. `em_disputa`: o teto é a regra na porta.
        """
        def entrou() -> bool:
            self.local.atualizar()
            return self.local.chegou_na_cave(posicao_antes)

        return self.ui.esperar_a_chegada(
            entrou, teto=em_rodizio(JANELAS_EM_TESTE, JANELA_DE_RECONHECIMENTO),
            passo=PASSO_DO_RECONHECIMENTO,
            o_que="Entrada na BC", em_disputa=True)

    def _do_entrar(self) -> None:
        """Entra na cave, insistindo a cada ~1 segundo.

        A BC é DISPUTADA: várias contas tentam ao mesmo tempo e a vaga é de quem
        clica primeiro. Por isso a tentativa foi encurtada para cerca de um
        segundo (ver `ui_service.tentar_entrar_na_cave`) e o laço não dorme mais
        que isso entre elas.

        O TIME É MANTIDO durante todas as tentativas. Ele existe para que a
        instância criada seja NOVA -- sem trocar de time o boss não renasce -- e a
        instância é criada no instante em que a entrada dá certo. Sair do time
        antes disso desperdiçaria o reset. Só depois de confirmar que está dentro
        é que o time é desfeito, porque o boss-rush é solo.
        """
        ctx = self.ctx
        ctx.log.info("Entrando na cave")

        # REAFIRMA O F12 PRESO antes de entrar. Não aborta nada: prender a
        # tecla não abre chat nenhum, então não há o defeito que o truque
        # antigo podia causar. Ver `bot/esconder.py`.
        self.esconder.prender("entrar na cave")

        # O cronômetro da run (RunStats.begin_run) NÃO começa aqui. A disputa
        # da entrada pode levar vários minutos (instância cheia), e o usuário
        # quer o tempo contando só a partir do momento em que o bot CONFIRMA
        # que está dentro. O begin_run foi movido para logo depois do laço,
        # junto com o sair_do_time -- ver abaixo.

        # O PORTÃO DO RESETER vem ANTES do convite, e é o único ponto do BC
        # que segura a entrada -- a run em curso termina inteira e o personagem
        # estaciona no ponto de entrada que ele já conquistou. Travar mais cedo
        # perderia a run atual por causa de um problema que só afeta a PRÓXIMA.
        #
        # A trava mora em `bot/espera_do_reseter.py` desde 08/09/2026, porque a
        # HH precisa da mesma. QUANDO perguntar continua sendo decisão de cave.
        esperar_o_reseter(ctx, onde="na porta da cave")

        # Chegamos na coordenada: é AQUI que o time de reset é montado, e não
        # antes. Mais cedo, o convite podia expirar durante o teleporte.
        #
        # A RESPOSTA IMPORTA, e até 25/09/2026 era descartada. Sem time novo a
        # instância não é nova e o boss não renasce: a run inteira acontece num
        # covil já limpo. A HH já honrava isso (`_do_entrar`); o BC entrava de
        # qualquer jeito.
        #
        # Pedido do usuário: *"é muito importante o reset, então conseguir
        # verificar é o melhor jeito de, em todas as caves, ao entrar estar em
        # um time"*. E hoje dá para verificar: `TeamService.team_size()` lê pelo
        # ponteiro rebaseado e respondeu em 98,6% dos 361 convites medidos.
        #
        # NÃO ENTRAR É O DESFECHO CERTO: a volta seguinte do laço refaz o
        # convite com o personagem parado na porta, que é onde ele já está.
        # Entrar sem time gasta a instância e a run.
        #
        # E A RECUSA CONTA COMO FALHA (MÉDIO 3 da revisão, 29/09/2026): era um
        # `return` que nem andava `consecutive_failures` -- uma causa
        # persistente (reseter recusando convite) girava na porta para sempre,
        # calada. Pelo `_falhar`, entra na escalada que o BC já tem: RECUPERAR
        # e, a cada 4 seguidas, "falhas-em-sequencia" no diário.
        if not self.team.montar_time():
            self._falhar(
                "Não montei time com o reseter; NÃO vou entrar na cave -- sem "
                "time novo a instância não reseta e a run seria num covil já "
                "limpo. Tento de novo na volta seguinte")
            return

        # View Reset e esquecimento das coordenadas da run anterior.
        reset_success_log_for_run(ctx)
        self.ui.preparar_entrada()

        antes = ctx.memory.position()
        limite = time.time() + MAX_SEGUNDOS_ENTRADA
        tentativa = 0
        proxima_linha = (time.time()
                         + pedido_de_entrada.SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA)
        hora_da_prova: float | None = time.time() + TETO_DE_DISPUTA_SEM_PROVA
        # Onde o personagem estava na última volta COMPLETA que mandou o pedido
        # pela memória. Enquanto ele não sair dali, a volta é a enxuta (abaixo).
        pos_conferida = None

        while time.time() < limite:
            ctx.raise_if_stopped()
            tentativa += self.ui.pedido.ultimos or 1   # pedidos, não voltas (Rajada)

            # VOLTA ENXUTA (14/11/2026). Medido: a volta completa custa 45 ms,
            # 22 do pedido e 23 de reconferir tudo (situação, tecla presa,
            # coordenada, janela de reconhecimento). Entrar na cave MUDA a
            # posição em centenas de unidades; enquanto ela for a mesma da
            # última volta completa, nada mudou e só o pedido precisa sair.
            pos = ctx.memory.position()
            if self.ui.pedido.enviou and pos is not None and pos == pos_conferida:
                self.ui.repetir_o_pedido()
            else:
                # ANTES de clicar: continuo onde a cave pode ser aberta?
                #
                # `chegou_na_cave`, e não só `dentro_da_cave` (19/10/2026, PC lento
                # do amigo): o teleporte terminou DEPOIS da janela de
                # `_reconhecer_entrada`, e a memória ficou com o nome de FORA
                # ('Ghost Din Woods') em (423, 53) -- a chegada exata. Pelo nome,
                # "fora"; o bot achou que tinha saído da porta, voltou para ela e
                # nunca saiu do time. A chegada conta pela coordenada.
                s = self._situacao()
                if s.dentro_da_cave or self.local.chegou_na_cave(antes):
                    # Entrou numa tentativa anterior e o bot só descobriu agora.
                    ctx.log.info("Já estou dentro da cave (%s)", s.resumo())
                    break
                if s.posicao is not None:
                    distancia = mapa_bc.distancia(s.posicao,
                                                  mapa_bc.ENTRADA_EM_GHOST_DIN)
                    if distancia > LIMITE_PARA_VOLTAR:
                        self._voltar_para_a_entrada()
                        continue

                # `False` = a MECÂNICA falhou (o diálogo não abriu, o clique não
                # pegou). `True` = os dois cliques saíram e o pedido foi feito.
                cliques_sairam = self.ui.tentar_entrar_na_cave()

                if self._reconhecer_entrada(antes):
                    s = self.local.situacao
                    ctx.log.info(
                        "DENTRO da cave na tentativa %s (%.0fs de disputa, janela "
                        "%.2f) | %s", tentativa, time.time() - (limite - MAX_SEGUNDOS_ENTRADA),
                        em_rodizio(JANELAS_EM_TESTE, JANELA_DE_RECONHECIMENTO),
                        s.resumo(),
                    )
                    self.local.atualizar("entrei na cave")
                    break

                # SÓ A FALHA MECÂNICA CONTA para a redescoberta. Instância cheia é a
                # razão normal de não entrar, e redescobrir por causa dela custava 5 a
                # 10 s no meio da disputa -- ver `ui_service.registrar_falha_de_entrada`.
                if not cliques_sairam:
                    self.ui.registrar_falha_de_entrada()
                pos_conferida = pos if self.ui.pedido.enviou else None

            if time.time() >= proxima_linha:
                proxima_linha = (time.time()
                                 + pedido_de_entrada.SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA)
                ctx.log.info(
                    "Ainda do lado de fora depois de %s tentativas (%s).",
                    tentativa, self.local.situacao.resumo(),
                )
            if hora_da_prova is not None and time.time() >= hora_da_prova:
                hora_da_prova = None
                prova_de_travamento.guardar(ctx, "porta-da-bc")
            self.ui.pedido.pausar()   # `ESPERA_ENTRE_TENTATIVAS`, ver lá
        else:
            self._falhar(
                "Não entrei na cave em %.0f min (%s tentativas)",
                MAX_SEGUNDOS_ENTRADA / 60, tentativa,
                next_state=State.ATE_A_ENTRADA,
            )
            return

        # O CRONÔMETRO DO PREPARO começa aqui, na entrada confirmada, e congela
        # no `begin_run` do `_do_preparar_dentro`.
        ctx.stats.begin_preparo()

        # A instância nova já existe: o reset está consumado e o time pode (e
        # deve) ser desfeito. Só agora -- e é por isso que sair do time é o
        # primeiro passo depois de confirmar a entrada.
        self.team.sair_do_time()

        # O CRONÔMETRO NÃO COMEÇA AQUI -- ele começa no fim do PREPARO DE
        # ENTRADA, quando o personagem monta para sair andando (`_do_preparar_dentro`).
        #
        # Ordem do usuário, 25/08/2026: *"os timers de Tempo do 'estatísticas BC'
        # hoje começam a contar a partir do momento que entrou; vamos mudar,
        # vamos contar a partir do momento que terminar esse processo inicial --
        # se cura, usa as skill, dá comida ao pet e afins; aí no momento que
        # ativar a montaria novamente para andar, você começa a contagem"*.
        #
        # O que ficou de fora da conta: a disputa da entrada (que já estava) e
        # agora também curar, buffar, invocar e alimentar o pet. O tempo medido
        # passa a ser o da RUN, não o do preparo.

        # BARRA DE ATALHOS NA PÁGINA 1, agora que estamos dentro.
        #
        # A entrada é a fronteira certa: tudo o que vem daqui em diante --
        # montar, andar, descer para lutar, curar -- depende das teclas
        # apontarem para os slots da página 1, e a disputa da entrada pode ter
        # levado minutos com o usuário mexendo na janela. `forcar=True` porque
        # a recarga de 10 s não pode engolir justamente esta chamada, que é a
        # que estabelece o estado para a run inteira.
        hotbar.garantir_pagina_1(ctx, "entrada na cave", forcar=True)

        # Nova run: o contexto estruturado ganha um id próprio (correlação) para
        # o JSON de dev agrupar todos os registros desta corrida na cave.
        logmodo.nova_run(ctx.account_login)
        self._retomar_altar_em = 0
        # Instância nova, sequência nova: o boss desta instância ainda está vivo.
        self._boss_derrotado = False
        self._tentativas_no_altar = 0
        # Zoom do minimapa no PADRÃO. A navegação converte coordenada em pixel
        # por uma escala medida NAQUELE zoom; se o usuário mexeu, todo clique de
        # movimento passa do alvo sem dar erro nenhum. Custa 7 cliques por run.
        zoom_do_minimapa.padronizar(self.ctx)
        # A memória do retrocesso é POR RUN, e este é o único lugar que a zera.
        # Zerá-la a cada `follow_path` (como era) anulava a trava: a própria
        # manobra chama `follow_path` por candidato, e cada volta SITUAR ->
        # ATE_O_ALTAR abria outro -- foram seis num minuto no log, e o
        # personagem andou cinco, seis waypoints de ré.
        self.nav.esquecer_retrocessos()
        self._succeed(State.PREPARAR_DENTRO)

    # ==================================================================
    # CURAR (já dentro da cave)
    # ==================================================================

    def _do_preparar_dentro(self) -> None:
        """O PREPARO DE ENTRADA: tudo que exige estar a pé, num lugar só.

        =================================================================
        POR QUE TUDO AQUI, E NÃO ESPALHADO PELO CAMINHO
        =================================================================

        Regra do usuário, 25/08/2026: fora da cave o bot só desmonta se o pet
        estiver inativo; *"de resto, alimentar o PET, usar qualquer coisa que
        dependa tirar a montaria vai ser feito naquele momento que entra na
        cave, que começa se curando e vai fazendo o resto das coisas"*.

        O sintoma que isso corrige: em Stone City, indo ao vendedor e à Fay, o
        bot descia da montaria no meio do trajeto -- cada desmonte custa a
        descida, a ação e a remontagem, com o intervalo da tecla no meio.

        A ORDEM importa e é esta:

            1. PET      -- primeiro (ordem do usuário, 21/11/2026)
            2. COMIDA   -- o cronômetro dela começa a valer daqui (ver `PetFeeder`)
            3. CURAR    -- antes dos buffs, porque buff em personagem que vai
                           morrer é buff desperdiçado
            4. BUFFS    -- com a vida já cheia
            4b. MANA    -- conta marcada senta até 100%, por último: o preparo
                           acima gasta mana (`bot/mana_da_cave.py`)
            5. MONTAR   -- e é AQUI que os cronômetros da run começam

        A BARRA DE ATALHOS já foi garantida na página 1 logo depois da entrada
        (`hotbar.garantir_pagina_1(..., forcar=True)`), que é o passo
        imediatamente anterior a este estado -- não é repetida aqui para não
        pagar dois cliques por run pela mesma garantia.

        POR QUE CURAR AQUI E NÃO ANTES DE ENTRAR: entrar é disputado e pode levar
        muito tempo de tentativa. Nesse intervalo o personagem regenera de graça.
        Curar antes gastaria poção que a espera ia devolver.
        """
        ctx = self.ctx
        self.nav._exigir_montaria = True  # dentro: a travessia é montada (ver SAIDA_A_PE)
        self._situacao("preparo de entrada (a pé)")

        # 0. DESTRAVAR ANTES DE TUDO. Regra do usuário, 16/09/2026: o bug de
        #    estado do jogo *"atrapalha tudo, seja usar a montaria, seja se
        #    curar, seja fazer qualquer ação"*, e andar o tira. Ver
        #    `Navigator.destravar_ao_entrar`.
        self.nav.destravar_ao_entrar("entrada no covil")

        # 1. PET, se a conta pedir e ele não estiver ativo. `ensure_pet` já
        #    confere antes de invocar.
        if ctx.settings.pet.summon_on_login:
            self.combat.ensure_pet()

        # 2. COMIDA DO PET. Aqui, e não antes de entrar: alimentar exige estar a
        #    pé, e a pé fora da cave é exatamente o que a regra nova proíbe. Se a
        #    hora da comida passou lá fora, ela é dada agora -- e a cadência não
        #    escorrega, porque o `PetFeeder` ancora no vencimento e não no
        #    instante em que conseguiu alimentar.
        self.combat.feed_pet()

        # 3 e 4. VIDA E BUFFS.
        self.combat.curar_ao_entrar()
        self.combat.apply_buffs()

        # 4b. MANA (conta marcada): a ÚLTIMA coisa a pé, logo antes de montar --
        #     sentar depois de todo o preparo, que gasta mana (`bot/mana_da_cave.py`).
        mana_da_cave.na_largada(ctx, self.NOME)

        # 5. MONTARIA, e o começo da contagem. O portão INSISTE até confirmar
        #    (ver `Navigator.garantir_montaria_para_andar`): dentro da cave não
        #    se anda a pé, porque a pé não se chega no boss.
        self.nav.garantir_montaria_para_andar("atravessar a cave")

        # ================================================================
        # É AQUI QUE A RUN PASSA A CONTAR
        # ================================================================
        #
        # `begin_run` marca `run_started_at` e zera o cronômetro do boss -- os
        # dois tempos de "estatísticas BC". Ficam de fora: a disputa da entrada
        # e todo o preparo acima.
        #
        # COMEÇA MESMO QUE ALGO ACIMA TENHA FALHADO. Amarrar a contagem ao
        # sucesso do preparo faria a run com problema sumir das estatísticas --
        # e é justamente ela que interessa olhar. O que falhou vira linha de log.
        ctx.stats.begin_run()
        ctx.log.info("Preparo de entrada concluído — a contagem da run começa "
                     "agora | montado=%s | pet=%s",
                     ctx.memory.is_mounted(), ctx.memory.pet_active())

        ctx.apply_camera()
        self._succeed(State.ATE_O_ALTAR)

    # ==================================================================
    # ATE_O_ALTAR
    # ==================================================================

    def _do_ate_o_altar(self) -> None:
        """Atravessa a cave até o patamar do Altar Stone, o mais rápido possível.

        Aqui a velocidade é sobrevivência, não conforto: os mobs da cave vão atrás
        e formam um trem que mata o personagem se ele fica parando. Por isso o
        trajeto é um laço contínuo (ver `Navigator.follow_path`), a montaria é
        conferida antes, e a skill de velocidade entra assim que o personagem
        começa a andar.
        """
        ctx = self.ctx
        # A ROTA VAI INTEIRA, e a retomada é um ÍNDICE. Antes era uma fatia
        # (`CAMINHO_ATE_O_ALTAR[retomar:]`), e a fatia levava embora tudo o que
        # estava atrás do ponto de retomada -- inclusive o waypoint ANTERIOR,
        # que é candidato do destravamento. No log de (205,31) o anterior estava
        # a 10 unidades e não existia na lista que a manobra recebeu.
        rota = mapa_bc.CAMINHO_ATE_O_ALTAR
        s = self._situacao("travessia da cave")

        ctx.log.info(
            "Caminho até o altar: %s waypoints%s | %s",
            len(rota),
            f" (retomando do {self._retomar_altar_em + 1})"
            if self._retomar_altar_em else "",
            s.resumo(),
        )

        # Montaria primeiro: a pé o trajeto dobra de duração e o trem de mobs
        # alcança. É a única espera que vale a pena pagar antes de sair.
        self.nav.garantir_montaria_para_andar("a travessia até o altar")
        ctx.apply_camera()

        if self.nav.seguir_rota(rota, comecar_em=self._retomar_altar_em):
            self._retomar_altar_em = 0
            self._falhas_de_travessia = 0
            self._succeed(State.ENTRAR_NO_COVIL)
        else:
            # Não desiste da run: reavalia onde está e tenta retomar. Sair da
            # instância aqui jogaria fora a travessia já feita e o reset do boss.
            self._falhar("Falhei na travessia até o altar", next_state=State.SITUAR)
            self._frear_a_travessia()

    def _frear_a_travessia(self) -> None:
        """Falhas de travessia não zeradas por `_succeed`: na 12ª, a prova (a prova
        vale uma vez por execução, e 11 ainda se resolvem sozinhas); na
        `FALHAS_DE_TRAVESSIA_ATE_SAIR`-ésima, volta à cidade e recomeça a run."""
        if not FREIO_DA_TRAVESSIA:
            return
        ctx = self.ctx
        self._falhas_de_travessia += 1
        if self._falhas_de_travessia == 12:
            prova_de_travamento.guardar(ctx, "travessia-presa")   # parede ou enxame?
        if self._falhas_de_travessia < FALHAS_DE_TRAVESSIA_ATE_SAIR:
            return
        s = self._situacao("freio da travessia")
        ctx.log.warning(
            "FREIO DA TRAVESSIA: %s falhas sem chegar ao covil. Volto à cidade "
            "e recomeço a run em vez de insistir. | %s",
            self._falhas_de_travessia, s.resumo())
        diario.registrar_evento(
            ctx.account_login, "travessia-presa",
            f"{self._falhas_de_travessia} falhas seguidas na travessia; "
            "voltando à cidade para recomeçar a run", s.posicao, s.local)
        self._falhas_de_travessia = 0
        self._retomar_altar_em = 0
        if not self.vendor.voltar_para_a_cidade():
            ctx.log.warning("FREIO DA TRAVESSIA: não voltei à cidade (sem item, em "
                            "recarga ou interrompido); sigo tentando a travessia.")

    # ==================================================================
    # ENTRAR_NO_COVIL
    # ==================================================================

    def _desencalhar_no_altar(self) -> bool:
        """Vai-e-volta que destrava o clique no Altar Stone.

        Acontece de o personagem estar exatamente em (218,45) e o Altar Stone
        simplesmente não responder. Sair para (231,45), esperar, e voltar resolve.

        É o mesmo tipo de problema do waypoint 43 da travessia: o que trava não é a
        distância nem a coordenada, é o estado em que o cliente e o servidor
        deixaram o personagem naquele ponto. Mudar de lugar e voltar refaz esse
        estado -- e sair e voltar é mais rápido que refazer a pirâmide inteira, que
        é o que o `_falhar` para SITUAR acabaria fazendo.
        """
        ctx = self.ctx
        ctx.log.info(
            "O Altar Stone não respondeu. Saindo para %s, esperando %.0fs e "
            "voltando para %s antes de tentar de novo.",
            mapa_bc.PONTO_PARA_DESENCALHAR_O_ALTAR,
            mapa_bc.SEGUNDOS_DESENCALHANDO_O_ALTAR,
            mapa_bc.ULTIMO_ANTES_DO_ALTAR,
        )

        if not self.nav.goto(mapa_bc.PONTO_PARA_DESENCALHAR_O_ALTAR,
                             tolerance=mapa_bc.tolerancia_do_altar(),
                             max_seconds=30.0, usar_mapa=False):
            ctx.log.warning("Não cheguei em %s para desencalhar",
                            mapa_bc.PONTO_PARA_DESENCALHAR_O_ALTAR)

        ctx.tick(mapa_bc.SEGUNDOS_DESENCALHANDO_O_ALTAR)

        # VOLTA PELA RETA, e não pela rota. O ponto de vai-e-volta fica a 13
        # unidades do patamar -- acima do `NA_ROTA` --, então deixar
        # `_chegar_no_patamar_do_altar` decidir mandaria refazer a pirâmide inteira
        # a cada vai-e-volta. Mas este trecho é conhecido: o personagem acabou de
        # percorrê-lo na ida, agora mesmo, e sem obstáculo.
        if self.nav.goto(mapa_bc.ULTIMO_ANTES_DO_ALTAR,
                         tolerance=mapa_bc.tolerancia_do_altar(),
                         max_seconds=30.0, usar_mapa=False):
            return True

        # A volta pela reta falhou: aí sim vale o caminho longo.
        return self._chegar_no_patamar_do_altar()

    def _chegar_no_patamar_do_altar(self) -> bool:
        """Leva o personagem a (218,45), pela LINHA RETA ou pela ROTA.

        A tolerância é a mesma que a navegação usa para chegar naquele waypoint --
        `mapa_bc.tolerancia_do_altar()`. Ela não é escolhida aqui de propósito: um
        número próprio, mais apertado que o da chegada, produz o laço em que um lado
        diz "cheguei" e o outro diz "não cheguei" sobre a mesma posição. Foi o que
        aconteceu, e está documentado na função que devolve o valor.

        DUAS FORMAS DE CHEGAR, e a segunda existe porque a primeira é cega:

          RETA -- `goto` direto. Serve quando o personagem está a poucas unidades,
                  que é o caso normal ao fim da travessia.
          ROTA -- refazer os waypoints do Secret Altar. É o que resolve o caso do
                  log: o personagem voltou para (193,43) por lag, ficou a 20
                  unidades, e a reta dali atravessa a pirâmide. `goto` não sabe
                  disso -- ele clica no minimapa e o personagem bate na parede,
                  para sempre ("destravando 1" quarenta segundos seguidos).

        A pirâmide NÃO TEM ATALHO: os waypoints dela foram medidos passo a passo por
        isso. Então longe do patamar a resposta não é insistir na reta, é voltar para
        a rota e subir de novo -- que é exatamente o que `onde_retomar` faz na área
        apertada.
        """
        ctx = self.ctx
        atual = ctx.memory.position()
        alvo = mapa_bc.ULTIMO_ANTES_DO_ALTAR
        tolerancia = mapa_bc.tolerancia_do_altar()

        if atual is None:
            return self.nav.goto(alvo, tolerance=tolerancia,
                                 max_seconds=60.0, usar_mapa=False)

        distancia = mapa_bc.distancia(atual, alvo)
        if distancia <= tolerancia:
            return True

        # LONGE demais para a reta: volta pela rota. O limite é o mesmo que separa
        # "estou na rota" de "saí dela" (`mapa_bc.NA_ROTA`), porque é essa a
        # pergunta -- dentro dele a reta é um ajuste de um passo; fora dele o
        # personagem saiu do caminho e precisa reentrar por um waypoint.
        if distancia > mapa_bc.NA_ROTA:
            ctx.log.warning(
                "Estou a %.0f unidades de %s, fora da rota (limite %s). A reta "
                "daqui atravessa a pirâmide, que não tem atalho. Voltando pelos "
                "waypoints do Secret Altar.",
                distancia, alvo, mapa_bc.NA_ROTA,
            )
            return self._voltar_ao_altar_pela_rota(atual)

        ctx.log.info(
            "Estou a %.0f unidades de %s (tolerância %s). Ajustando antes de "
            "clicar.", distancia, alvo, tolerancia,
        )
        if self.nav.goto(alvo, tolerance=tolerancia, max_seconds=30.0,
                         usar_mapa=False):
            return True

        # A reta falhou mesmo de perto: a geometria está no caminho. Mesma resposta.
        ctx.log.warning("A reta até %s não funcionou; voltando pela rota", alvo)
        return self._voltar_ao_altar_pela_rota(ctx.memory.position() or atual)

    def _voltar_ao_altar_pela_rota(self, atual: tuple[int, int]) -> bool:
        """Reentra na rota do altar e percorre o que falta até (218,45).

        É AQUI QUE O LAG E O ROLLBACK SÃO TRATADOS. `onde_retomar` responde por qual
        waypoint reentrar, e na área apertada ela RECUA até o começo da área em vez
        de tentar entrar pelo meio -- porque entrar pelo meio da pirâmide é bater na
        parede. Recuar alguns waypoints para depois subir inteiro é mais rápido que
        insistir num trecho impossível, e é o que faltava no log: o bot voltou para
        (193,43) e continuou mirando (218,45) em linha reta.

        E `seguir_rota` traz o resto de graça: detector de rollback, detector de
        personagem parado (com a manobra dos dois waypoints mais próximos) e a
        tolerância certa de cada área.
        """
        ctx = self.ctx
        onde = mapa_bc.onde_retomar(atual, mapa_bc.CAMINHO_ATE_O_ALTAR)
        ctx.log.info(
            "Reentrando na rota do altar pelo waypoint %s/%s — %s",
            onde.indice + 1, len(mapa_bc.CAMINHO_ATE_O_ALTAR), onde.motivo,
        )
        diario.registrar_evento(
            ctx.account_login, "volta-ao-altar-pela-rota",
            f"de {atual} pelo waypoint {onde.indice + 1}: {onde.motivo}",
            atual, ctx.memory.location(),
        )
        # FATIA a rota, como o `_do_ate_o_altar` faz: `seguir_rota` percorre o que
        # recebe do começo ao fim, e a fatia preserva os `Waypoint` -- ou seja, as
        # áreas e as tolerâncias de cada ponto continuam valendo.
        return self.nav.seguir_rota(
            mapa_bc.CAMINHO_ATE_O_ALTAR[onde.indice:])

    def _encostar_exato_no_patamar(self) -> bool:
        """Último passo até (218,45): encostar de VERDADE, não só a 8 unidades.

        A navegação termina a rota do altar aceitando `TRICKY_TOLERANCE` (8u) --
        o Secret Altar é apertado e exigir folga por waypoint travaria o trajeto.
        Mas o clique no Altar Stone foi medido COM o personagem exatamente em
        (218,45): chegar a 1 unidade de lado (217,45) já cai fora das coordenadas
        do `altar_npc`. Este ajuste fino dá o último passo com tolerância apertada
        (`mapa_bc.PRECISAO_NO_PATAMAR_DO_ALTAR` < 1, que no espaço de coordenadas
        inteiras só aceita a posição exata).

        Devolve True SOMENTE se a leitura final for a posição exata. Quem chama
        não clica sem isso.
        """
        ctx = self.ctx
        alvo = mapa_bc.ULTIMO_ANTES_DO_ALTAR
        precisao = mapa_bc.PRECISAO_NO_PATAMAR_DO_ALTAR

        def encostado() -> bool:
            """Está no ponto AGORA? Sempre por leitura nova, nunca por dedução."""
            p = ctx.memory.position()
            return (p is not None
                    and mapa_bc.distancia(p, alvo) <= precisao)

        atual = ctx.memory.position()
        if atual is None:
            return False
        if mapa_bc.distancia(atual, alvo) <= precisao:
            return True

        ctx.log.info(
            "Ajuste fino do patamar: a %s unidades de %s. Encostando de vez.",
            f"{mapa_bc.distancia(atual, alvo):.0f}", alvo,
        )
        for _ in range(TENTATIVAS_DE_ENCOSTAR_NO_ALTAR):
            ctx.raise_if_stopped()
            # ROLLBACK NO MEIO DO AJUSTE (31/10/2026, ao vivo): o servidor jogou a
            # conta01 de (225,44) para (197,44) e as 6 tentativas seguiram mirando a
            # reta pela pirâmide -- 38 s parada na escada. Fora da rota, devolve na
            # hora: quem chama reentra pelos waypoints (`_voltar_ao_altar_pela_rota`).
            p = ctx.memory.position()
            if p is not None and mapa_bc.distancia(p, alvo) > mapa_bc.NA_ROTA:
                ctx.log.warning(
                    "Rollback no ajuste fino: estou em %s, a %.0f unidades de %s "
                    "(limite %s). Volto pela rota em vez de insistir na reta.",
                    p, mapa_bc.distancia(p, alvo), alvo, mapa_bc.NA_ROTA)
                return False
            if AJUSTE_FINO_RESPEITA_O_TETO:
                chegou = self.nav.follow_path(
                    [alvo], tolerance=precisao,
                    max_seconds=SEGUNDOS_POR_TENTATIVA_NO_ALTAR)
            else:
                chegou = self.nav.goto(
                    alvo, tolerance=precisao,
                    max_seconds=SEGUNDOS_POR_TENTATIVA_NO_ALTAR,
                    usar_mapa=False)
            if chegou and encostado():
                return True

            # O personagem pode estar ainda desacelerando -- e ele PASSA DO
            # PONTO: medido no log, o ajuste terminava em (217,45) e (216,45),
            # do outro lado do alvo, "dentro" do Altar Stone.
            #
            # `wait_until_still` NÃO decide isso. Ela devolve True em duas
            # condições, e uma delas é só "a posição parou de mudar" -- parar em
            # qualquer lugar contava como ter chegado. Era assim que o ajuste
            # dava por encostado a 1 e 2 unidades do alvo, sem avisar: nos três
            # casos do log em que o clique saiu de fora do ponto, o aviso de
            # falha não apareceu. Aqui ela serve só para ESPERAR; quem responde
            # "chegou" é a leitura de posição.
            self.nav.wait_until_still(max_seconds=1.5)
            if encostado():
                return True

        ctx.log.warning(
            "Não consegui encostar exatamente em %s (posição %s). NÃO vou "
            "clicar no Altar Stone de fora do ponto: toda entrada que abriu o "
            "diálogo aconteceu com o personagem exatamente ali.",
            alvo, ctx.memory.position(),
        )
        return False

    def _encostar_exato_na_saida(self) -> bool:
        """Último passo até (81,-398): encostar de VERDADE no ponto do Skull
        Herald da saída.

        Mesmo desenho — e mesmo motivo — de `_encostar_exato_no_patamar`: as
        coordenadas de tela do `cave_exit_npc` foram medidas COM o personagem
        exatamente ali, e o clique é na cena 3D, então a posição faz parte da
        coordenada.

        O QUE ISTO SUBSTITUI, e por que era intermitente: o portão de antes
        andava só quando `distancia > 8`, enquanto quem confere antes de clicar
        aceitava 12. O waypoint do boss fica a **8,06 unidades** daqui — os 8
        passavam 0,06 abaixo dessa distância. Parado exatamente no waypoint do
        boss o bot andava e saía; tendo derivado 1-2 unidades na luta ele não
        andava, clicava de fora, e o diálogo nunca abria. Cara ou coroa decidido
        por onde a luta terminasse. Ver `mapa_bc.PRECISAO_NO_PONTO_DA_SAIDA`.

        Devolve True SOMENTE se a leitura final for a posição exata. Quem chama
        não clica sem isso: aqui o clique perdido não custa só a tentativa —
        cai no chão e o personagem sai andando pelo covil do boss, o que piora
        a tentativa seguinte.
        """
        ctx = self.ctx
        alvo = mapa_bc.POSICAO_DA_SAIDA
        precisao = mapa_bc.PRECISAO_NO_PONTO_DA_SAIDA

        def encostado() -> bool:
            p = ctx.memory.position()
            return p is not None and mapa_bc.distancia(p, alvo) <= precisao

        atual = ctx.memory.position()
        if atual is None:
            # Sem leitura não há o que conferir, e recusar aqui travaria a saída
            # num laço sem saída. Segue e deixa o clique decidir — é o mesmo
            # tratamento que `na_posicao_de_clicar` dá.
            return True
        if encostado():
            return True

        ctx.log.info(
            "Ajuste fino da saída: a %.0f unidades de %s. Encostando de vez.",
            mapa_bc.distancia(atual, alvo), alvo,
        )
        # O MESMO navegador (um só por conta: a recarga da skill de velocidade
        # mora nele), só sem exigir montaria neste trecho.
        exigia = self.nav._exigir_montaria
        # Em batalha o jogo recusa a montaria: aí vai a pé (usuário, 03/11/2026).
        self.nav._exigir_montaria = (exigia and not SAIDA_A_PE
                                     and ctx.memory.in_battle() is not True)
        try:
            return self._encostar_na_saida(alvo, precisao, encostado)
        finally:
            self.nav._exigir_montaria = exigia

    def _encostar_na_saida(self, alvo, precisao, encostado) -> bool:
        ctx = self.ctx
        for _ in range(mapa_bc.TENTATIVAS_DE_ENCOSTAR_NA_SAIDA):
            ctx.raise_if_stopped()
            if self.nav.goto(alvo, tolerance=precisao,
                             max_seconds=mapa_bc.SEGUNDOS_POR_TENTATIVA_NA_SAIDA,
                             usar_mapa=False) and encostado():
                return True
            # `wait_until_still` só ESPERA. Quem responde "chegou" é a leitura de
            # posição — ela devolve True também para "a posição parou de mudar",
            # e parar em qualquer lugar não é ter chegado.
            self.nav.wait_until_still(max_seconds=1.5)
            if encostado():
                return True

        ctx.log.warning(
            "Não consegui encostar exatamente em %s (posição %s). NÃO vou "
            "clicar no Skull Herald de fora do ponto: o clique cairia no chão e "
            "o personagem sairia andando pelo covil do boss.",
            alvo, ctx.memory.position(),
        )
        return False

    def _do_entrar_no_covil(self) -> None:
        """Altar Stone -> Secret Cemetery.

        PRÉ-REQUISITO conferido aqui: estar em (218,45), com a precisão de
        `mapa_bc.tolerancia_do_altar()`. As coordenadas do clique no Altar Stone
        foram medidas COM O PERSONAGEM ALI -- são cliques na cena 3D, então a
        posição faz parte da coordenada. De outro ponto da pirâmide o clique cai na
        parede, ou pior, no chão (e o personagem anda).

        O RITMO É POR CICLOS de `TENTATIVAS_ANTES_DE_DESENCALHAR`:

            6 tentativas de clique -> vai-e-volta -> 6 tentativas -> vai-e-volta ...

        O vai-e-volta é o descanso entre os ciclos, não uma alternativa a tentar.
        """
        ctx = self.ctx
        self._situacao("antes do Altar Stone")

        self._tentativas_no_altar += 1
        desencalhar = self._tentativas_no_altar > TENTATIVAS_ANTES_DE_DESENCALHAR

        if desencalhar:
            # O VAI-E-VOLTA VEM ANTES DA TENTATIVA, não em lugar dela: depois de
            # voltar, esta mesma volta ainda clica no Altar Stone.
            chegou = self._desencalhar_no_altar()

            # E A CONTAGEM REINICIA AQUI. Sem esta linha o contador ficava acima do
            # limite para sempre, e daí TODA volta seguinte virava vai-e-volta: o
            # personagem ficava indo e voltando entre (218,45) e (231,45) fazendo
            # UMA tentativa entre cada par de caminhadas, em vez das seis.
            #
            # Começa em 1, e não em 0, porque o clique desta volta já é a primeira
            # tentativa do ciclo novo -- assim cada ciclo tem exatamente
            # `TENTATIVAS_ANTES_DE_DESENCALHAR` tentativas, e não uma a mais.
            self._tentativas_no_altar = 1
        else:
            chegou = self._chegar_no_patamar_do_altar()

        ctx.log.info(
            "Altar Stone: tentativa %s de %s deste ciclo%s",
            self._tentativas_no_altar, TENTATIVAS_ANTES_DE_DESENCALHAR,
            " (ciclo novo, depois do vai-e-volta)" if desencalhar else "",
        )

        if not chegou:
            self._falhar("Não alcancei o patamar do Altar Stone",
                       next_state=State.SITUAR)
            return

        # A chegada da rota vale com 8 unidades de folga, mas o clique no Altar
        # Stone só acerta de (218,45) EXATO. Garante o último passo antes de
        # clicar -- e se não conseguir, NÃO CLICA.
        #
        # Antes ele clicava assim mesmo. O log de dev mostrou por que isso não
        # se paga: das tentativas fora do ponto, ZERO abriram o diálogo; das que
        # abriram, todas tinham o personagem exatamente ali. Clicar de fora só
        # gasta a tentativa do ciclo -- e é a tentativa que faltou para o ciclo
        # acertar quando o mob saísse da frente.
        if not self._encostar_exato_no_patamar():
            self._falhar("Não encostei em (218,45) para clicar no Altar Stone",
                       next_state=State.ENTRAR_NO_COVIL)
            return

        antes = ctx.memory.position()
        # View Reset forçado só quando o personagem ANDOU desde a tentativa
        # anterior. Parado, a câmera não se mexe, e o reset custa um clique mais
        # a espera dele em cada volta do ciclo -- tempo em que o mob que engoliu
        # o clique continua na frente da pedra. Quando ele andou, forçar é
        # obrigatório: a coordenada do altar_npc só vale com a câmera no padrão.
        andou = antes != self._posicao_do_ultimo_clique_no_altar
        self._posicao_do_ultimo_clique_no_altar = antes
        self.ui.entrar_no_covil_do_boss(forcar_visao=andou)

        depois = self._situacao("depois do Altar Stone")
        # O portal é um teleporte: a confirmação é o SALTO de posição para perto
        # da coordenada de chegada do covil, não a simples mudança de posição --
        # andar um passo também muda a posição.
        chegou = (
            depois.posicao is not None
            and mapa_bc.distancia(depois.posicao, mapa_bc.CHEGADA_NO_COVIL) <= 40
        )
        if chegou or (depois.area == "Secret Cemetery"):
            ctx.log.info("No covil do boss: %s (tentativa %s)",
                         depois.resumo(), self._tentativas_no_altar)
            self._tentativas_no_altar = 0
            self._succeed(State.ATE_OS_GUARDAS)
        else:
            ctx.log.warning("O portal do altar não confirmou (%s -> %s)",
                            antes, depois.posicao)
            self._falhar("Não entrei no covil pelo Altar Stone",
                       next_state=State.ENTRAR_NO_COVIL)

    # ==================================================================
    # ATE_OS_GUARDAS / GUARDAS / ATE_O_BOSS
    # ==================================================================

    def _do_ate_os_guardas(self) -> None:
        sonda_da_entrada.iniciar(self.ctx)
        if not self.ctx.settings.bc.matar_guardas:
            self._direto_ao_boss()
            return
        self._situacao("indo até os guardas")
        self.nav.garantir_montaria_para_andar("ir até os guardas")
        if self.nav.seguir_rota(mapa_bc.CAMINHO_ATE_O_BOSS, comecar_em=mapa_bc.comecar_na_linha(
                mapa_bc.CAMINHO_ATE_O_BOSS, self.nav.position())):
            self._succeed(State.GUARDAS)
        else:
            self._falhar("Não cheguei na posição dos guardas",
                       next_state=State.SITUAR)

    def _direto_ao_boss(self) -> None:
        """"IR DIRETO AO BOSS": UM trajeto montado até o boss, sem parar nos
        Gun Witch -- eles vêm junto e morrem no AoE da luta do boss
        (`combat.fase_do_boss_direto`).

        Sem `curar_antes_do_boss` nem `largar_a_mira` (os dois são da parada
        que este modo pula): quem cura é a poção da própria luta, e a mira é
        posta no boss pelo TAB lá dentro. O ganho de segundos por run é isso.
        """
        self._situacao("indo direto ao boss")
        self.nav.garantir_montaria_para_andar("ir direto ao boss")
        if not self.nav.seguir_rota(mapa_bc.CAMINHO_DIRETO_AO_BOSS, comecar_em=mapa_bc.comecar_na_linha(
                mapa_bc.CAMINHO_DIRETO_AO_BOSS, self.nav.position())):
            self._falhar("Não cheguei no boss pelo caminho direto",
                         next_state=State.SITUAR)
            return
        self.ctx.stats.marcar_chegada_ao_boss()
        self.ctx.log.info("Na posição do boss (direto): %s",
                          self.ctx.memory.position())
        self._succeed(State.BOSS)

    def _do_guardas(self) -> None:
        """FASE 1 -- os quatro mobs que atacam na chegada, pela flag de combate.

        Chega no ponto, NÃO aperta TAB, espera a flag de combate ligar, gira a
        rotação configurada e para quando a flag desligar de forma confirmada. O
        descanso de exatos 4 segundos acontece dentro da fase, logo após a saída de
        combate -- é a última oportunidade da run de recuperar mana de graça,
        porque na frente do boss não dá.

        A CONTAGEM DE MORTES SAIU. Antes este estado insistia em rodadas até os
        quatro guardas estarem com HP zero, lendo o endereço e o HP de cada um. A
        run passou a não depender de ponteiro de alvo: quem responde "acabou" é a
        flag. O efeito colateral é que não existe mais o aviso "só 2 de 4" -- o que
        o log diz agora é quanto tempo a fase levou e quantos golpes saíram.
        """
        ctx = self.ctx
        self._situacao("guardas do covil")
        if not ctx.settings.bc.matar_guardas:
            ctx.log.info("Matar guardas está desligado; seguindo para o boss")
            self._succeed(State.ATE_O_BOSS)
            return

        fim = self.combat.fase_dos_guardas_por_combate()

        if not fim.saiu_de_combate:
            # NÃO trava a run. Ficar preso no covil até o tempo da instância
            # acabar é pior do que encostar no boss com guarda vivo, e o boss
            # ainda pode cair. O que não pode é isso passar despercebido.
            ctx.log.warning(
                "A fase dos guardas não fechou pela flag de combate (%s). "
                "Seguindo para o boss assim mesmo, e registrando.", fim.resumo(),
            )
            diario.registrar_evento(
                ctx.account_login, "guardas-incompletos",
                f"fase por flag de combate terminou por {fim.motivo} "
                f"({fim.segundos:.0f}s, {fim.golpes} golpes)",
                ctx.memory.position(), ctx.memory.location(),
            )
        else:
            # SAIU de batalha nos 4 mobs: é AQUI, e não na frente do boss, que o
            # top-up de HP acontece. No waypoint do boss não se bebe poção -- o
            # boss encosta e o efeito para na hora --, então a vida que faltar
            # precisa ser recuperada agora, parado, fora de combate. Só age se a
            # vida estiver abaixo de `LIMINAR_TOPUP_ANTES_DO_BOSS`; acima disso
            # não gasta nada. (Se a fase não fechou limpa, segue sem top-up: pode
            # ainda estar em combate, e 15 s parado aí é perigo.)
            self.combat.curar_antes_do_boss()

        # LARGAR A MIRA ANTES DE ANDAR -- os dois desfechos passam por aqui.
        #
        # DEPOIS do top-up e nao antes: `curar_antes_do_boss` pode SENTAR, e o
        # ESC no meio disso cancelaria o descanso que acabou de comecar.
        #
        # O cadaver do ultimo Gun Witch fica selecionavel por 7 a 13 s (medido),
        # entao chegar no waypoint do boss com `target_id != 0` e o caso NORMAL,
        # nao a excecao. Quem decide se o ESC sai e a MEMORIA, dentro de
        # `largar_a_mira`: sem alvo confirmado nada e apertado, porque ESC sem
        # mira abre o menu do jogo -- e menu aberto na frente do boss engole o
        # clique na cena 3D.
        self.combat.largar_a_mira("seguir para o waypoint do boss")

        self._succeed(State.ATE_O_BOSS)

    def _do_ate_o_boss(self) -> None:
        ctx = self.ctx
        self._situacao("indo até o boss")

        # TEMPO DE NAVEGAÇÃO: o trajeto terminou (entrada, altar, guardas) e o
        # passo final sobre a coordenada do boss ainda não aconteceu. É aqui que
        # se anota quanto a run levou para chegar -- o combate começa depois.
        ctx.stats.marcar_chegada_ao_boss()

        # A LIMPEZA DA "ROTA SEGURA" ESTÁ EM STANDBY.
        #
        # Ela mirava por nome (`acquire_target(NOME_DOS_GUARDAS)`) e chamava o
        # `fight_boss` antigo -- os dois caminhos por ponteiro de alvo que saíram do
        # fluxo. Manter isto ligado faria exatamente o que a especificação pede para
        # evitar: apertar TAB e decidir por HP de alvo no meio da run.
        #
        # Não vira perda prática: os mobs do caminho já engajam sozinhos, e o
        # combate por flag na fase 1 os inclui. Para voltar, é reativar aqui junto
        # com as funções da seção "EM STANDBY" do `combat.py`.
        #
        # if ctx.settings.route.mode == "safe":
        #     self.combat.acquire_target(NOME_DOS_GUARDAS, attempts=6)
        #     if self.combat._target_selected():
        #         self.combat.fight_boss(watchdog=self.watchdog)

        # `usar_mapa=False`: estamos dentro da instância, e o mapa-múndi não tem
        # a cave. Tentar só abriria e fecharia a tela do mapa.
        if self.nav.goto(mapa_bc.POSICAO_DO_BOSS, tolerance=6, usar_mapa=False,
                         max_seconds=60.0):
            ctx.log.info("Na posição do boss: %s", ctx.memory.position())
            self._succeed(State.BOSS)
        else:
            self._falhar("Não alcancei a posição do boss", next_state=State.SITUAR)

    # ==================================================================
    # BOSS
    # ==================================================================

    def _onde_esta_o_pick_up_all(self) -> tuple[int, int] | None:
        """Onde está o botão "Pick up all", ou `None` se ele não está na tela.

        É a única coisa que autoriza um clique ESQUERDO do catador -- o único
        clique que move o personagem neste jogo. Sem botão visto, sem clique.
        """
        ctx = self.ctx
        if ctx.templates.load(catador.TEMPLATE_PICK_UP_ALL) is None:
            ctx.log.warning("Template %s não encontrado", catador.TEMPLATE_PICK_UP_ALL)
            return None
        quadro = capture_window(ctx.hwnd)
        if quadro is None or frame_is_blank(quadro):
            return None
        ponto = catador.achar_pick_up_all(ctx.templates, quadro)

        # ==============================================================
        # A PROVA DO `ADDR_LOOT_WINDOW` PEGA CARONA AQUI
        # ==============================================================
        #
        # Este é o único lugar do bot onde existe GABARITO DE TELA para "a janela
        # de loot está aberta": o botão "Pick up all" na tela **é** a janela
        # aberta. E `ADDR_LOOT_WINDOW` é um endereço herdado do GhostBot na versão
        # antiga, e nunca foi confirmado nesta -- `loot_window_open()` vai só no
        # log justamente porque ninguém sabe se ele responde.
        #
        # A carona é de graça: a captura e o casamento já aconteceram acima, e a
        # leitura do endereço custa microssegundos. Ver `core/calibracao.py`.
        self._provar_a_janela_de_loot(ponto is not None)
        return ponto

    def _provar_a_janela_de_loot(self, botao_na_tela: bool) -> None:
        """Pontua os candidatos de `ADDR_LOOT_WINDOW` contra o botão na tela.

        COMPLEMENTO: engole tudo. Instrumentação não derruba run.
        """
        if not calibracao.ATIVADA:
            return
        try:
            ctx = self.ctx
            # Ver `calibracao.quem_esta_medindo`: o `BotContext` não tem
            # `id_run`, e pedir com default zerava a contagem de runs.
            conta, id_run = calibracao.quem_esta_medindo()
            for endereco in CANDIDATOS_DA_JANELA_DE_LOOT:
                rotulo = f"{endereco:#010x}"
                if not calibracao.deve_amostrar("janela_de_loot", rotulo):
                    continue
                calibracao.registrar(calibracao.julgar_booleano(
                    prova="janela_de_loot", candidato=rotulo,
                    lido=ctx.memory.candidato_de_endereco_booleano(endereco),
                    na_tela=botao_na_tela, conta=conta, id_run=id_run))
        except Exception as exc:
            try:
                ctx.log.debug("Prova da janela de loot falhou: %s", exc)
            except Exception:
                pass

    def _catar_o_loot(self) -> None:
        """Recolhe o drop do boss, para a conta cujo pet não tem auto pick.

        COMPLEMENTO: nunca derruba a run. Falhar em catar custa itens; levantar
        aqui custaria a run inteira, com o boss já morto e a instância gasta.

        Roda ANTES do `package_courage` porque o `package_courage` abre o
        inventário, e o que está no chão precisa entrar na bolsa antes disso.
        """
        ctx = self.ctx
        if not ctx.settings.usar_catador:
            return
        try:
            # Como na HH: pela memória, e os cliques no cadáver de reserva.
            catar_os_cadaveres(ctx, self.nav, (NOME_DO_BOSS,), True,
                               self._onde_esta_o_pick_up_all, None, "BC")
        except StopRequested:
            raise
        except Exception as exc:
            ctx.log.warning("Catador falhou (segue a run): %s", exc)

    def _usar_package_courage(self) -> None:
        """Pós-boss, a pé: usa TODOS os `package_courage` (ver
        `bot/pacote_de_coragem.py`). COMPLEMENTO -- nunca derruba a run.

        Roda SÓ no ramo de vitória do `_do_boss`, com o personagem ainda no
        waypoint do boss e A PÉ (a montaria ainda não foi ativada). O boss sempre
        dropa este item. Dependência cruzada: o PCP usa a mesma função.
        """
        usar_os_pacotes_de_coragem(self.ctx)

    def _covil_sem_boss(self, fim) -> bool:
        """Covil sem boss: a luta forçada não começou e a memória não o lista vivo.

        Pedido do usuário (21/11/2026). A cave que não resetou, ou o bot reaberto
        com o boss já morto, repetia o BOSS para sempre: sem boss não há combate,
        a luta "não fecha" e o estado se repete. Duas provas independentes
        autorizam sair: TAB + `LIMITE_PARA_A_LUTA_COMECAR` (10 s) de rotação sem
        entrar em combate, E a lista de entidades sem o boss vivo. A lista nunca
        foi medida como sinal de presença do boss, por isso ela só VETA: listar o
        boss vivo mantém a repetição. Lista ilegível (`None`) não veta -- a prova
        da luta basta, e manter a repetição seria o "para sempre" do defeito.
        """
        if fim.motivo != "a luta forçada não começou":
            return False
        ctx = self.ctx
        if self.combat._vivos_de(NOME_DO_BOSS):
            return False
        ctx.log.warning(
            "Covil sem boss: TAB e rotação não entraram em combate e a memória "
            "não lista o %s vivo (cave não resetou ou o bot reabriu com ele "
            "morto). Saindo da cave.", NOME_DO_BOSS)
        diario.registrar_evento(
            ctx.account_login, "covil-sem-boss", fim.resumo(),
            ctx.memory.position(), ctx.memory.location())
        # Reaberto dentro da cave não há run aberta: não conta falha fantasma.
        if ctx.stats.run_started_at:
            ctx.fechar_run(False)
        # Nada mais a fazer nesta instância: libera a trava do `_do_sair`.
        self._boss_derrotado = True
        self._succeed(State.SAIR)
        return True

    def _do_boss(self) -> None:
        """FASE 2 -- o boss, e a saída de combate valendo como vitória.

        Mesma mecânica da fase 1: sem TAB, espera a flag ligar, gira a rotação
        configurada (agora COM AoE), e encerra quando a flag desligar de forma
        confirmada. As duas fases do boss deixam de importar -- a transformação não
        tira o personagem do combate, então ela não precisa mais ser distinguida da
        morte.

        =================================================================
        A SAÍDA DA CAVE É PROIBIDA SEM A SEQUÊNCIA COMPLETA
        =================================================================

        A sequência é: estar no waypoint do boss -> ENTRAR em batalha -> SAIR de
        batalha. Sem os três passos o bot não tenta sair da cave. ÚNICA EXCEÇÃO:
        covil sem boss (`_covil_sem_boss`), onde não há sequência a completar.

        Antes ele saía de qualquer forma, com o raciocínio de que "dentro da
        instância com o boss vivo não há nada a ganhar". O raciocínio está errado
        na ordem dos custos: a instância já foi paga -- time montado, reset
        consumido, travessia inteira feita -- e sair joga tudo isso fora de uma vez.
        Insistir custa tempo; sair custa a run.

        E o motivo mais comum de não fechar deixou de existir: a espera pelo
        engajamento não tem mais prazo, então "o boss estava afastado e demorou"
        não produz falha nenhuma. O que sobra é flag presa, flag ilegível ou morte
        -- e para nenhuma dessas a resposta certa é abandonar a instância.
        """
        ctx = self.ctx
        s = self._situacao("luta contra o boss")

        # PRIMEIRO PASSO DA SEQUÊNCIA: estar no waypoint do boss.
        #
        # Conferido aqui porque este estado se REPETE -- quando a luta não fecha, o
        # bot volta para cá. Sem esta conferência, uma repetição depois de o
        # personagem escorregar ficaria esperando o combate começar no lugar errado,
        # e agora essa espera não tem prazo.
        if (s.posicao is None
                or mapa_bc.distancia(s.posicao, mapa_bc.POSICAO_DO_BOSS)
                > TOLERANCIA_DO_PONTO_DO_BOSS):
            ctx.log.info(
                "Não estou no waypoint do boss (%s, o ponto é %s). Vou até lá "
                "antes de esperar o combate.", s.posicao, mapa_bc.POSICAO_DO_BOSS,
            )
            self._succeed(State.ATE_O_BOSS)
            return

        # "Ir direto ao boss" (`matar_guardas` desligado): mira no boss pelo TAB
        # e só dá vitória com prova -- ver `CombateBC.fase_do_boss_direto`.
        if ctx.settings.bc.matar_guardas:
            fim = self.combat.fase_do_boss_por_combate()
        else:
            fim = self.combat.fase_do_boss_direto()
        venceu = fim.saiu_de_combate

        if venceu:
            # A SEQUÊNCIA SE COMPLETOU. É esta linha, e só ela, que autoriza a
            # saída da cave -- de qualquer estado, inclusive pelo SITUAR.
            self._boss_derrotado = True
            ctx.fechar_run(True)
            ctx.stats.gold_now = ctx.memory.gold()
            ctx.runs_completed += 1
            lucro = ctx.stats.profit
            extra = f", lucro acumulado {lucro}" if lucro is not None else ""
            ctx.log.info(
                "Run %s concluída em %.0fs (%s ok / %s falhas)%s",
                ctx.stats.runs, ctx.stats.last_run_seconds,
                ctx.stats.success, ctx.stats.fail, extra,
            )
            # Pós-boss, ainda no waypoint e a pé.
            #
            # A ORDEM IMPORTA: catar vem ANTES do `package_courage`, porque ele
            # abre o inventário -- e o que está no chão precisa entrar na bolsa
            # antes disso. Foi o próprio usuário que apontou a ordem.
            self._catar_o_loot()
            if not self.combat.coragem_ja_usada:
                self._usar_package_courage()
            if self._hora_de_vender():
                # VENDA DIRETO DAQUI DE DENTRO (pedido do usuário, 27/10/2026):
                # o Guild Token / Return Charm funciona dentro da cave, então ir
                # a pé até o Skull Herald da saída só gastava segundos. A PÉ e
                # sem montar -- item exige estar a pé (`retorno_a_cidade.voltar`
                # desmonta se for preciso). A comida do pet fica para a cidade:
                # o teleporte logo depois a queimaria. Falhou o retorno? A
                # MANUTENÇÃO manda ao SITUAR, que daqui sai pela porta, como antes.
                if self._fora_de_batalha_para_o_retorno():
                    ctx.log.info("Hora de vender: vou à cidade pelo item de retorno "
                                 "daqui mesmo, sem sair pela porta da cave.")
                    self._succeed(State.MANUTENCAO)
                    return
                # Pela porta: fora da cave `_seguir_depois_de_sair` vende.
                self.combat.feed_pet()
                self._succeed(State.SAIR)
                return
            # A 2ª CHANCE DA COMIDA, como na HH: mapa com minutos de vida, pet de
            # volta. POR ÚLTIMO e ANTES DE MONTAR -- regra do usuário, *"faça a
            # ação antes de ativar a montaria"*; o portão da montaria da saída
            # espera a barreira da comida (`core/pet.esperar_a_comida`).
            self.combat.feed_pet()
            self._succeed(State.SAIR)
            return

        # -- não fechou: NÃO sai da cave ---------------------------------
        ctx.log.warning(
            "A luta do boss não fechou pela flag de combate (%s). NÃO vou sair da "
            "cave: a instância já foi gasta, e sair sem a sequência "
            "waypoint -> entrar em batalha -> sair de batalha desperdiça a run.",
            fim.resumo(),
        )
        diario.registrar_evento(
            ctx.account_login, "boss-nao-fechou", fim.resumo(),
            ctx.memory.position(), ctx.memory.location(),
        )

        if self._covil_sem_boss(fim):
            return

        if fim.motivo.startswith("morri") or fim.motivo == "personagem morreu":
            # Morto não há o que insistir: reviver vem primeiro, e quem revive
            # recomeça pelo SITUAR.
            ctx.fechar_run(False)
            self._falhar("Morri na luta do boss", next_state=State.RECUPERAR)
            return

        # Flag presa ou ilegível: repete a FASE, no mesmo lugar. A run continua em
        # pé, e é ela que decide o resultado -- contá-la como perdida aqui faria a
        # estatística mentir a cada repetição.
        self._falhar("A luta do boss não fechou; repetindo no mesmo ponto",
                   next_state=State.BOSS)

    # ==================================================================
    # SAIR
    # ==================================================================

    def _do_sair(self) -> None:
        """Vai até (81,-398) e sai pelo Skull Herald.

        NÃO cura aqui. A cura acontece depois de entrar de novo: a disputa pela
        entrada leva tempo e regenera vida de graça.
        """
        ctx = self.ctx
        # A PÉ DAQUI ATÉ ENTRAR DE NOVO (`SAIDA_A_PE`): saída, espiral e porta.
        self.nav._exigir_montaria = not SAIDA_A_PE
        s = self._situacao("saindo da cave")

        # JÁ ESTOU FORA -- pergunta antes de agir.
        #
        # Acontecia assim: a saída pelo NPC funcionava, mas o cliente não
        # reescrevia o nome do lugar. O bot lia 'Secret Cemetery' em (1395,-629),
        # concluía que não havia saído, andava até o NPC de saída (que fica dentro
        # da cave, inalcançável dali) e clicava de novo. Para sempre.
        #
        # A pergunta não custa nada: a posição já foi lida na linha acima. E a
        # coordenada da saída fica a quase mil unidades da entrada em Ghost Din
        # Woods, então não há como confundir os dois lugares.
        if mapa_bc.posicao_esta_fora_da_cave(s.posicao):
            ctx.log.info("Já estou fora da cave: %s", s.resumo())
            self._seguir_depois_de_sair()
            return

        # A TRAVA DA SEQUÊNCIA. Este é o único lugar do bot que sai da cave, então
        # é aqui que a regra tem que valer -- não só em quem chama.
        #
        # A sequência é: estar no waypoint do boss, ENTRAR em batalha e SAIR de
        # batalha. Sem os três, sair desperdiça uma instância já paga: time
        # montado, reset consumido, travessia inteira feita.
        if not self._boss_derrotado:
            ctx.log.warning(
                "Pediram para sair da cave, mas a sequência do boss não se "
                "completou nesta run (waypoint -> entrar em batalha -> sair de "
                "batalha). Voltando para o boss em vez de sair. | %s", s.resumo(),
            )
            self._succeed(State.BOSS)
            return

        # Chega na coordenada do NPC de saída. É clique posicional: de longe ele
        # cai no chão -- e aqui isso é pior que perder a tentativa, porque o
        # personagem sai andando pelo covil do boss.
        #
        # O PORTÃO NÃO É MAIS ESCOLHIDO AQUI. Ele era `distancia > 8`, e quem
        # confere antes de clicar aceitava 12; os dois números escolhidos à parte
        # são o defeito que `mapa_bc.PRECISAO_NO_PONTO_DA_SAIDA` documenta em
        # detalhe -- o waypoint do boss fica a 8,06 unidades daqui, então os 8
        # passavam raspando e a saída virava cara ou coroa. Agora os dois lados
        # leem a MESMA constante por construção.
        # PELA MEMÓRIA PRIMEIRO (13/11/2026): o comando tira da cave de onde o
        # personagem estiver; o ponto exato só importa para a reserva pelo NPC.
        if not self.ui.sair_pela_memoria():
            if not self._encostar_exato_na_saida():
                self._falhar("Não encostei no ponto da saída", next_state=State.SAIR)
                return
            self.ui.sair_da_cave()
        depois = self._situacao("depois de sair")

        saiu = mapa_bc.posicao_esta_fora_da_cave(depois.posicao)
        if not saiu:
            ctx.log.warning("A saída pelo NPC não confirmou; tentando de novo")
            self._falhar("Não saí da cave", next_state=State.SAIR)
            return

        ctx.log.info("Fora da cave: %s", depois.resumo())
        self._seguir_depois_de_sair()

    def _seguir_depois_de_sair(self) -> None:
        """Vender (por contagem de runs) ou voltar para a entrada.

        Extraído porque `_do_sair` tem duas formas de terminar fora da cave --
        saindo pelo NPC agora, ou descobrindo que já estava fora -- e as duas
        seguem para o mesmo lugar.

        GATILHO de venda é a contagem de runs desde a última venda
        (`runs_before_selling`). O gatilho antigo lia a quantidade de itens na
        bolsa e mostrou-se impreciso; por isso ele saiu e a venda virou por
        contagem.
        """
        if self._hora_de_vender():
            self.nav._exigir_montaria = True  # a viagem da venda é longa
            self._succeed(State.MANUTENCAO)
        else:
            self._succeed(State.ATE_A_ENTRADA)

    def _fora_de_batalha_para_o_retorno(self) -> bool:
        """Dá para usar o retorno daqui? Mob encostado ou flag presa: não (porta)."""
        ctx = self.ctx
        if mob_encostado.ha(ctx, "Hora de vender, em batalha o retorno não "
                                 "funciona; saio pela porta e vendo lá fora"):
            return False
        if espera.ate(lambda: ctx.memory.in_battle() is False, ctx=ctx,
                      teto=TETO_PARA_SAIR_DE_BATALHA_ANTES_DO_RETORNO, passo=0.25,
                      o_que="flag baixar antes do retorno"):
            return True
        ctx.log.info("Hora de vender: nenhum mob encostado, mas a flag de "
                     "combate não baixou em %.0fs. Saio pela porta e vendo "
                     "lá fora.", TETO_PARA_SAIR_DE_BATALHA_ANTES_DO_RETORNO)
        return False

    def _hora_de_vender(self) -> bool:
        """A contagem de runs desde a última venda bateu a meta? Diz no log quando sim."""
        ctx = self.ctx
        alvo = max(1, ctx.settings.vendor.runs_before_selling)
        runs = ctx.stats.runs - self._runs_na_ultima_venda
        runs_desde_a_venda.gravar(ctx.account_login, runs)  # sobrevive a reabrir
        if runs < alvo:
            # A bolsa quase cheia antecipa a meta, se a última venda liberou espaço.
            vagas = None if self._venda_nao_liberou else poucas_vagas(ctx)
            if vagas is None:
                return False
            ctx.log.info("Hora de vender: só %s casa(s) livre(s) na bolsa depois de %s "
                         "run(s) (meta %s). Indo para a cidade.", vagas, runs, alvo)
            return True
        ctx.log.info("Hora de vender: %s run(s) desde a última venda (meta %s). "
                     "Indo para a cidade.", runs, alvo)
        return True

    # ==================================================================
    # MANUTENCAO
    # ==================================================================

    def _do_manutencao(self) -> None:
        ctx = self.ctx
        self.nav._exigir_montaria = True  # cidade e viagem longa: montado (SAIDA_A_PE)
        self._situacao("antes da manutenção")
        ctx.log.info("Manutenção: cidade, venda e recompra")
        ok = self.vendor.run_maintenance()
        self._situacao("depois da manutenção")
        if ok:
            # Venda concluída: a contagem de runs do gatilho recomeça daqui, e as
            # rodadas de nova tentativa ZERAM. Sem zerar, duas falhas separadas
            # por horas de farm somariam e desligariam a conta sem motivo.
            self._runs_na_ultima_venda = ctx.stats.runs
            self._venda_nao_liberou = avisar_se_a_venda_nao_liberou(ctx)
            runs_desde_a_venda.gravar(ctx.account_login, 0)
            self._rodadas_de_venda_falhas = 0
            self._succeed(State.ATE_A_ENTRADA)
            return

        # ================================================================
        # NÃO VENDEU ⇒ MAIS UMA RUN DE BC E TENTA DE NOVO, ATÉ 3 RODADAS
        # ================================================================
        #
        # Desenho do usuário (18/08/2026): "caso não chegue em stone city depois
        # das tentativas, você executa mais uma run de bc e ao terminar tenta de
        # novo ir para stone, e vai fazendo isso até 3x".
        #
        # A RUN DE BC É A MANOBRA DE DESTRAVAMENTO, e isso é mais engenhoso do
        # que parece: a run termina passando pela saída da cave e pela Fay, que é
        # TROCA DE MAPA DE VERDADE -- e o `bot/bc/localizacao.py` registra que só
        # uma troca de mapa reescreve o campo do nome do lugar, que é justamente
        # a leitura que fica presa na área anterior.
        #
        # A RUN EXTRA NÃO CONTA PARA O GATILHO. `_runs_na_ultima_venda` NÃO é
        # atualizado aqui, então `runs >= alvo` continua verdadeiro e o bot volta
        # a tentar vender assim que a run terminar -- em vez de farmar as 8 (ou o
        # que o usuário configurou) outra vez.
        self._rodadas_de_venda_falhas += 1
        if self._rodadas_de_venda_falhas < RODADAS_DE_VENDA_ANTES_DE_DESLIGAR:
            ctx.log.warning(
                "Venda falhou (rodada %s de %s). Rodando mais uma run de BC "
                "para trocar de mapa e tentando de novo — esta run NÃO conta "
                "para o gatilho de venda.",
                self._rodadas_de_venda_falhas,
                RODADAS_DE_VENDA_ANTES_DE_DESLIGAR)
            self._falhar("Manutenção incompleta; mais uma run antes de tentar de "
                       "novo", next_state=State.SITUAR)
            return

        # ================================================================
        # ESGOTOU: DESLIGA O BC DESTA CONTA
        # ================================================================
        #
        # Decisão do usuário: "caso não chegue a vender os itens, o bot deve
        # parar de funcionar, deve ser desligado". Mesmo desfecho que já existe
        # para "sem tecla de retorno": a conta fica ONLINE, LOGADA e com relogin
        # ativo, e o checkbox desmarcado na interface é o sinal de que precisa
        # de intervenção. Não fecha o cliente e não para as outras contas. Os
        # 10 ciclos da venda NÃO desligam mais por conta própria (17/10/2026).
        ctx.log.error(
            "Venda falhou nas %s rodadas, cada uma com uma run de BC no meio. "
            "DESLIGANDO o BC desta conta — ela fica online e logada. Veja no "
            "log acima onde parou: a volta à cidade (tecla de retorno, estoque "
            "de pedras) ou a janela de venda do Rich Man.",
            RODADAS_DE_VENDA_ANTES_DE_DESLIGAR)
        ctx.account.bc_farm = False
        try:
            ctx.config.save()
        except Exception as exc:
            ctx.log.warning("Não consegui salvar a configuração: %s", exc)
        self._falhar("Venda impossível; BC desligado nesta conta",
                   next_state=State.SITUAR)

    # ==================================================================
    # RECUPERAR
    # ==================================================================

    def _do_recuperar(self) -> None:
        """Recuperação após morte ou falhas em sequência."""
        ctx = self.ctx
        state = ctx.snapshot()
        s = self._situacao("recuperando")

        if state.dead:
            # A morte já foi registrada no diário por quem a detectou. Aqui só
            # revive e recomeça pelo começo -- morrer tira o personagem do lugar,
            # então nada do estado anterior vale mais.
            ctx.log.info("Revivendo")
            ok = ok_da_caixa_de_reviver(ctx.hwnd, ctx.coords.revive_ok, ctx.log,
                                        ctx=ctx)
            if ok is not None:   # caixa sumiu: a morte é relida na volta seguinte
                ctx.click(ok)
            ctx.tick(3.0)
            self.combat.ensure_pet()
            self.combat.heal_to_full()
            self._succeed(State.SITUAR)
            return

        if self.consecutive_failures >= FALHAS_EM_SEQUENCIA:
            ctx.log.warning(
                "Quatro falhas seguidas. Reavaliando de onde estou (%s) em vez de "
                "insistir no mesmo passo.", s.resumo(),
            )
            diario.registrar_evento(
                ctx.account_login, "falhas-em-sequencia",
                f"{self.consecutive_failures} falhas; reavaliando",
                s.posicao, s.local,
            )
            self.consecutive_failures = 0
            self.state = State.SITUAR
            return

        # Uma falha isolada não justifica refazer nada: reavalia e segue.
        self.state = State.SITUAR

    # ==================================================================
    # A largada: os ganchos do laço comum, `bot/rotina_de_cave.py`
    # ==================================================================

    def _vender_ao_iniciar_se_estiver_na_cidade(self) -> None:
        """Começou o bot já em Stone City? Então vende ANTES de sair farmando.

        Pedido do usuário: quem para o bot na cidade quase sempre parou ali com
        a bolsa carregada, e sair para a cave sem vender é começar a execução
        com o espaço que ela vai precisar já ocupado.

        =================================================================
        POR QUE NÃO `run_maintenance()`, QUE É A VENDA DE SEMPRE
        =================================================================

        Ela é a ida COMPLETA à cidade, e começa por `voltar_para_a_cidade()` --
        o Guild Token ou a pedra de retorno. Estando já na cidade isso gastaria
        uma pedra (ou a recarga do token) para chegar onde o personagem já
        está. Pior: ela RECUSA a venda quando nenhuma tecla de retorno está
        configurada, e desliga o `bc_farm` da conta -- uma exigência que aqui
        não faz sentido nenhum, porque não há de onde voltar.

        Então o que se chama é `vender_em_ciclos`, o MIOLO da manutenção
        depois do retorno: caminhar até o Rich Man e vender, com os mesmos
        `CICLOS_DE_VENDA` (24/10/2026 -- antes era uma tentativa só, e falhar
        nela seguia para a cave com a bolsa cheia).

        `buy_supplies()` fica de fora pelo mesmo motivo de lá: ele repõe a
        pedra gasta, e aqui não se gastou nenhuma.

        =================================================================
        COMPLEMENTO: NUNCA IMPEDE O BOT DE COMEÇAR
        =================================================================

        Falha na venda vira aviso e a execução segue para o SITUAR normal. Parar
        aqui trocaria "comecei sem vender" por "não comecei", que é pior.
        Parada e desligamento do farm continuam subindo, como em qualquer outro
        ponto do laço.
        """
        ctx = self.ctx
        # COORDENADA **OU** NOME -- e aqui os dois, ao contrário do resto da
        # rotina. A caixa de coordenada é um limite inferior (foi derivada de
        # dois pontos, e a cidade é grande), e medido em produção uma partida em
        # (237,-484) foi direto para a Fay com a bolsa cheia por ficar 6
        # unidades acima do corte. Ver `mapa_bc.esta_em_stone_city`.
        pos = ctx.memory.position()
        local = caminho_do_jogo.nome_do_lugar(ctx)
        if not mapa_bc.esta_em_stone_city(pos, local):
            return

        ctx.log.info(
            "Iniciando em Stone City %s: vou VENDER antes de começar o farm "
            "(não uso item de retorno — já estou na cidade).", pos)
        try:
            # A MESMA venda da manutenção, com os mesmos ciclos (24/10/2026).
            # Botão Sell fora da tela: ela já desligou o farm, e o
            # `raise_if_stopped` faz a parada subir.
            if not self.vendor.vender_em_ciclos(ctx.memory.bag_count()):
                ctx.log.warning(
                    "A venda de início não vendeu. Seguindo para o farm assim "
                    "mesmo.")
                ctx.raise_if_stopped()
                return
            ctx.log.info("Venda de início concluída.")
        except (StopRequested, Disconnected, FarmDesligado):
            raise
        except Exception as exc:
            ctx.log.exception(
                "A venda de início falhou (%s). Seguindo para o farm.", exc)

    def _anunciar_a_largada(self) -> None:
        ctx = self.ctx
        # TODO ARRANQUE MONTA (usuário, 08/11/2026: *"em qualquer outro momento eu
        # preciso da montaria ativa, único momento que não é sair da cave e entrar
        # novamente"*). A rotina sobrevive ao liga/desliga: sem isto, desligar logo
        # depois do SAIR deixava a exigência desligada e a ida a Stone City a pé.
        self.nav._exigir_montaria = True
        ctx.log.info(
            "Iniciando boss-rush | montaria %s%% | rota %s | venda a cada %s "
            "runs (do slot %s) | %s",
            ctx.settings.mount_speed_pct,
            ctx.settings.bc.route.mode,
            ctx.settings.bc.vendor.runs_before_selling,
            ctx.settings.bc.vendor.sell_start_slot,
            self.nav.velocidade.estado_para_log(),
        )

    def _antes_do_laco(self) -> None:
        # A contagem de runs do gatilho de venda CONTINUA de onde parou (usuário,
        # 24/11/2026): reabrir o bot ou religar o BC não esvazia a bolsa do jogo.
        # A base fica `runs` menos o que foi gravado (`bc/runs_desde_a_venda.py`).
        self._runs_na_ultima_venda = (
            self.ctx.stats.runs - runs_desde_a_venda.ler(self.ctx.account_login))
        # As rodadas falhas também são POR EXECUÇÃO (achado A19, 27/09/2026): a
        # rotina nasce uma vez por sessão e `run()` volta a cada religada do BC;
        # sem isto, as 3 falhas que desligaram o BC somavam na execução seguinte
        # e ele desligava de novo depois de UMA rodada.
        self._rodadas_de_venda_falhas = 0

    def _janela_de_venda(self):
        return self.vendor

    def _fora_da_rota(self) -> bool | None:
        """Lugar lido que não é da rota (Stone City, Ghost Din Woods...) nem da
        cave, e coordenada fora de Stone City. Nome ilegível não decide."""
        from ...core.lugares import AREAS_BC, LUGARES_DA_ROTA

        pos, nome = self.ctx.memory.position(), caminho_do_jogo.nome_do_lugar(self.ctx)
        if not nome:
            return None
        return (nome not in LUGARES_DA_ROTA + AREAS_BC
                and not mapa_bc.esta_em_stone_city(pos, nome))

    def _ao_comecar(self) -> None:
        self._vender_ao_iniciar_se_estiver_na_cidade()

        # GARANTIR QUE O PET ESTÁ ATIVO ANTES DE COMEÇAR O FARM.
        #
        # O pet é essencial para o farm (auto-pick e dano), e sem ele a run é
        # desperdício. `ensure_pet()` também roda no PREPARAR, mas esse estado
        # só acontece quando o bot está fora da cave e precisa se preparar. Se
        # o bot começar já dentro (ou o SITUAR pular direto para estados
        # internos), o pet nunca seria verificado -- e um pet caído passaria
        # despercebido até o usuário notar que nada está sendo coletado.
        #
        # Chamada aqui: ANTES do loop, depois da venda inicial (que pode ter
        # movido o personagem), e coberta pelo `ctx.farming = True` (permite
        # que o usuário pare caso a invocação trave). Se a memória não for
        # confiável, `ensure_pet()` invoca UMA vez e segue -- o fallback é
        # melhor que travar na largada.
        if self.ctx.settings.pet.summon_on_login:
            self.combat.ensure_pet()
