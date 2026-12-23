"""Os NÚMEROS da lista de servidores: leitura (nome e status) e escolha.

DEPENDÊNCIA CRUZADA (saiu do `login_states.py` em 13/10/2026, sem mudar um
número): o `login_states.py` passou do teto de 800 linhas da catraca de
tamanho. Quem usa: o `LoginStateDetector` (leitura -- `linha_do_servidor`,
`servidor_offline`) e o `LoginSequence._do_server` (escolha -- tentativas,
tetos, a espera de servidor fora do ar). Os MÉTODOS de leitura ficaram no
detector, que é quem tem os templates.
"""


# ===========================================================================
# O STATUS DO SERVIDOR NA LISTA -- "Online" x "Offline"
# ===========================================================================
#
# MEDIDO no print 1:1 de 22/09/2026, o MESMO recorte nas quatro linhas da lista
# ("Light in the Darkness" Offline, os outros três Online):
#
#     linha Offline (a real) ....... 1.000
#     linhas Online ................ 0.713   (as três, idênticas)
#
# Margem de +0.287, e o limiar fica no meio. O template foi recortado da linha
# SELECIONADA (fundo azul do realce), que é o único estado em que o bot faz esta
# pergunta -- ele seleciona a linha antes de olhar.
TEMPLATE_SERVIDOR_OFFLINE = "server_offline.png"
LIMIAR_DO_OFFLINE = 0.85

# Do NOME do servidor até a coluna de status, e a largura da busca: o nome
# centra em x=345 e o status ocupa 476-509 no mesmo print. A janela é generosa
# porque "Online" tem 6 letras e "Offline" tem 7.
DO_NOME_ATE_O_STATUS = 147
LARGURA_DA_BUSCA_DO_STATUS = 120

# ===========================================================================
# A POLÍTICA DA LISTA DE SERVIDORES -- quantas vezes insistir, quanto esperar
# ===========================================================================
#
# Mora aqui, junto das medições da MESMA tela, e não em `login.py`: são três
# números sobre como lidar com a lista, e o `LoginSequence` só os consome.

# Cliques na linha antes de desistir da seleção -- clique engolido é comum aqui.
TENTATIVAS_DE_SELECAO = 3

# Voltas à mesma tela antes de sair pelo Cancel -- a REDE do reconhecimento do
# nome, para o Ok engolido e a captura cega.
VOLTAS_NA_LISTA_DE_SERVIDORES = 3

# ESCOLHA DO SERVIDOR: limite do usuário (13/10/2026) da lista na tela até o
# clique no Ok, MESMO em PC fraco. Estourar só vira aviso no log -- a linha
# "Escolha do servidor: ..." é a medição.
LIMITE_DA_ESCOLHA_DO_SERVIDOR = 3.0
# Depois do clique na linha, a tela é PERGUNTADA (captura nova a cada passo)
# até o realce cair na linha certa. Substitui a espera cega de 1,0 s seguida de
# conferência no quadro de ANTES do clique. 3 cliques x 0,8 s cabem nos 3 s.
# PROVISÓRIO: a medir no PC fraco pela linha do log.
TETO_DO_REALCE_DO_SERVIDOR = 0.8
PASSO_DO_REALCE_DO_SERVIDOR = 0.05
# Antes de concluir "o servidor NÃO está na lista", quadros novos por até este
# teto: decidir com UM quadro na chegada da lista (linhas talvez ainda não
# desenhadas) deu 60 Cancels + 30 s cada em 13/10/2026. PROVISÓRIO.
TETO_DO_NOME_NA_LISTA = 0.6

# Entre uma ida à lista e a seguinte com o servidor fora do ar. Era 30 s (854
# idas em 9 min martelavam o servidor de autenticação, medido em 22/09/2026);
# o usuário mandou tentativas seguidas em 01/12/2026, então 1 s. Para voltar a
# espaçar, suba este número. Ver `docs/decisoes/login-e-relogin.md`.
ESPERA_PELO_SERVIDOR_FORA_DO_AR = 1.0


# ===========================================================================
# O NOME DO SERVIDOR NA LINHA -- para NÃO depender de índice fixo
# ===========================================================================
#
# `Coords.server_rows` é uma lista ESTÁTICA, e a lista do jogo MUDA: servidor
# entra em manutenção e some da tela, e todos os índices abaixo dele deslocam.
# Em 22/09/2026 isso fez a conta entrar em OUTRO servidor.
#
# A saída é ler o NOME de cada linha. MEDIDO em CINCO prints 1:1 de 22/09/2026 --
# listas de 4 e de 3 servidores, e três da mesma lista com uma seleção diferente
# em cada, para o recorte ser cobrado NOS DOIS ESTADOS. Cada template contra
# cada linha dos cinco:
#
#     pior ACERTO ......... 0.999
#     melhor FALSO ........ 0.442
#     margem .............. +0.557   (limiar 0.80: +0.358 do falso, +0.199 do acerto)
#
# DOIS ACHADOS que mudaram o recorte, os dois medidos e nenhum suposto:
#
#   1. O ESTADO NÃO IMPORTA. Recorte do selecionado x do não selecionado dá
#      margem de +0.586 x +0.581 -- 0.005 de diferença. `TM_CCOEFF_NORMED`
#      normaliza o contraste, então o mesmo template serve para os dois fundos e
#      NÃO é preciso binarizar nem guardar duas versões por servidor.
#   2. LARGURA FIXA É MELHOR que recorte ajustado ao texto de cada nome: o pior
#      acerto subiu de 0.971 para 0.999. O recorte tem 140 px (o centro ± 70) e a
#      busca 160 (± 80) -- os 20 px de folga absorvem o deslize da janela, que
#      variou 3 px entre os prints.
LIMIAR_DO_NOME_DO_SERVIDOR = 0.80

# 2ª LEITURA: o nome que VENCE a linha (19/10/2026). Num PC com a fonte do
# Windows SEM SUAVIZAÇÃO (texto branco, "pixelado") o recorte suavizado do nome
# certo cai abaixo de 0,80 e o bot concluía "não está na lista" -> Cancel em
# laço. Medido nos prints dele (JPEG, a pior condição) e no PNG daqui, cada
# linha contra os 5 recortes:
#     nome certo ........ 0,759-0,833 (dele)   0,999-1,000 (daqui)
#     nome errado ....... máx 0,383   (dele)   máx 0,413   (daqui)
#     folga do vencedor . mín 0,393   (dele)   mín 0,586   (daqui)
# Aceita a linha quando o nome pedido passa do piso E vence os outros nomes
# conhecidos pela folga. Sem outro recorte para comparar, não aceita.
NOTA_MINIMA_DO_VENCEDOR = 0.60
FOLGA_DO_VENCEDOR = 0.20

# FOLGA EM Y DA BUSCA, e este número consertou o defeito de 23/09/2026.
#
# A região era a ALTURA DA LINHA (20 px) e o recorte tem 17: sobravam 3 px, ou
# seja o topo do texto tinha de cair numa janela de 4 posições. O centro real da
# primeira linha ficou 2 px abaixo do que a âncora calcula, e isso bastou --
# medido no quadro que o próprio bot salvou, o texto casava a 1.000 com o topo
# em y=320 e a região ia só até 319. Um pixel.
#
# A região passa a ser derivada da ALTURA DO RECORTE, e não da linha:
#
#     folga   pior acerto   erros
#       0        0.386        5     <- o que estava no código
#       2        0.999        0
#       6        0.999        0     <- escolhido
#      14        0.999        0
#
# 6 fica no meio do platô: três vezes o erro observado, e longe dos 20 px que
# seriam necessários para alcançar o texto da linha VIZINHA -- que é o limite
# real desta folga.
FOLGA_EM_Y_DA_BUSCA = 6


# Meia-largura da busca em torno do CENTRO do nome, e não coluna absoluta: o
# ponto da linha já vem resolvido por âncora/resolução, então derivar dele faz a
# busca acompanhar. 80 px cobre o nome mais largo medido (279-408, centro 344).
MEIA_LARGURA_DO_NOME = 80
