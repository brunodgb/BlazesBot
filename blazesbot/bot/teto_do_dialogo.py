"""O teto da espera do diálogo de NPC: aprende com a abertura E com a falha.

DEPENDÊNCIA CRUZADA (extraído de `bot/ui_do_jogo.py` em 29/09/2026, sem mudar
comportamento, porque o arquivo estourou a catraca de tamanho): quem usa é a
`UIDoJogo` -- todo clique de NPC do BC e da HH passa por ela. O CONTADOR de
falhas seguidas (`_dialogos_seguidos_sem_abrir`) NÃO veio junto: é estado da
instância da UI, e o degrau é calculado lá (`UIDoJogo._afrouxar_o_teto`). Aqui
fica só o que é do módulo: os números e a memória das aberturas.
"""
from __future__ import annotations

import math
from collections import deque

# ===========================================================================
# TETO DA ESPERA DO DIÁLOGO -- ajustado pelo que foi MEDIDO, não chutado
# ===========================================================================
#
# O PROBLEMA, medido no `logs/dev/blazes-dev.jsonl` da entrada na cave:
#
#     cliques DIREITOS       272
#       não abriram diálogo  167   (61%)
#     cliques ESQUERDOS      105
#
# Sessenta e um por cento das tentativas eram jogadas fora. Havia duas
# explicações possíveis e o log não separava as duas: ou o clique errou o NPC
# (nada a fazer), ou o diálogo ABRIU e o teto de 0,35 s expirou antes -- e aí a
# tentativa foi desperdiçada por impaciência.
#
# POR QUE UM TETO FIXO NÃO RESOLVE NENHUM DOS DOIS LADOS: curto demais joga
# fora tentativa boa; longo demais paga o teto inteiro em toda tentativa que
# nunca ia abrir. E o valor certo depende da máquina e de quantos clientes estão
# abertos -- não existe número universal para cravar aqui.
#
# ENTÃO O TETO APRENDE. Começa PERMISSIVO (não se joga fora tentativa por causa
# de um palpite) e vai apertando conforme as aberturas de verdade são
# cronometradas: fica um pouco acima da pior abertura já vista. Se o diálogo
# sempre abre em 120 ms, o teto desce sozinho e as falhas ficam baratas; se de
# vez em quando ele demora 700 ms, o teto sobe e essas tentativas param de ser
# desperdiçadas.
#
# 0,65 -> 0,60 em 30/09/2026 (decisão delegada pelo usuário: "a mais otimizada"):
# o inicial ficava ACIMA do `LIMITE_MAXIMO_DA_ESPERA_DO_DIALOGO` (0,60), o teto
# que o próprio aprendizado aceita. Agora é igual a ele -- sem número novo.
LIMITE_INICIAL_DA_ESPERA_DO_DIALOGO = 0.60

# Piso: o valor que valia antes. Abaixo disto não se aperta nem com evidência --
# a medição é por captura de tela, que tem granularidade própria.
LIMITE_MINIMO_DA_ESPERA_DO_DIALOGO = 0.180

# Teto do teto. Passado disto, o diálogo não vai abrir mesmo, e insistir só
# atrasa a tentativa seguinte -- que na disputa da cave é o que importa.
LIMITE_MAXIMO_DA_ESPERA_DO_DIALOGO = 0.60

# Folga sobre a pior abertura observada. O dobro (2,0) dá espaço para uma variação sem
# reabrir a porta para o teto inteiro.
FOLGA_SOBRE_O_PIOR_DIALOGO = 2.0

# Quantas aberturas guardar. Poucas de propósito: o que interessa é a condição
# ATUAL da máquina (quantos clientes abertos, quanto o servidor está demorando),
# não a média histórica.
MEMORIA_DE_ABERTURAS_DO_DIALOGO = 12

_ABERTURAS_DO_DIALOGO: deque[float] = deque(maxlen=MEMORIA_DE_ABERTURAS_DO_DIALOGO)

# ===========================================================================
# O TETO TAMBÉM APRENDE COM A FALHA -- 07/09/2026
# ===========================================================================
#
# MEDIDO NO LOG DE PRODUÇÃO (13 h, conta `conta01`): a partir das 08:14 o teto
# congelou em 427 ms e ficou IDÊNTICO por 3 h 51 min e 13.449 tentativas
# seguidas, com ZERO entradas na cave. Teto adaptativo que não se mexe é a
# assinatura de uma realimentação que morreu.
#
# A CAUSA É ESTRUTURAL, não é o número: a amostra só entra quando o diálogo
# ABRE. Se a latência real sobe acima do teto, toda tentativa é reprovada, e
# uma tentativa reprovada não produz amostra. **A medição que levantaria o teto
# só pode ser feita pelo sucesso que o próprio teto impede.**
#
# A auditoria inteira das 13 h: `docs/decisoes/madrugada-07-09-2026.md`.
#
# ENTÃO A FALHA TAMBÉM PASSA A INFORMAR. Falhas CONSECUTIVAS afrouxam o teto,
# em degraus, até um limite de desespero; qualquer abertura zera a contagem e
# devolve o teto aprendido. É a única saída que não depende de sorte.
#
# POR QUE 5 FALHAS: é o mesmo número de `FALHAS_ANTES_DE_REDESCOBRIR`, e pela
# mesma razão -- abaixo disso é ruído normal de disputa (o clique erra o NPC, o
# servidor engasga), acima disso é padrão. Nas horas saudáveis nunca houve 5
# falhas seguidas sem uma abertura no meio.
FALHAS_SEGUIDAS_ANTES_DE_AFROUXAR = 5

# Quanto o teto dobra a cada degrau de falhas.
FATOR_DE_AFROUXAMENTO = 2.0

# O teto do desespero. Passado daqui não é mais latência: é NPC errado, cliente
# preso ou tecla que não chega -- e nenhum deles se resolve esperando.
#
# 1,2 s, e o número é do council (06/09/2026): *"teto duro de 1,0-1,2 s, não
# 2 s, para um NPC competitivo"*. Bate com o medido -- o maior teto que o
# aprendizado já produziu foi 650 ms (o `LIMITE_INICIAL` da época), e o dobro disso
# cobre qualquer abertura legítima com folga. Passado daí não é lentidão, e
# esperar 2 s só faz a conta perder a disputa duas vezes.
TETO_DO_DESESPERO = 1.2

# O DEGRAU MÁXIMO -- existe porque o `**` ESTOUROU EM PRODUÇÃO: o contador só
# zera quando um diálogo ABRE, chegou a 5.120 na saída da HH em 11/09/2026, e
# `2.0 ** 1024` matou o estado 962x numa hora. Passado o degrau em que o teto já alcança `TETO_DO_DESESPERO` o `min` vence sempre, então limitar aqui
# não muda espera nenhuma -- só tira a capacidade de estourar. DERIVADO do pior
# caso, o teto partindo do piso. Porquê medido: `docs/decisoes/hh.md` §33.
DEGRAUS_ATE_O_DESESPERO = math.ceil(math.log(
    TETO_DO_DESESPERO / LIMITE_MINIMO_DA_ESPERA_DO_DIALOGO,
    FATOR_DE_AFROUXAMENTO))


def limite_da_espera_do_dialogo() -> float:
    """O teto de agora, derivado das aberturas já cronometradas."""
    if not _ABERTURAS_DO_DIALOGO:
        return LIMITE_INICIAL_DA_ESPERA_DO_DIALOGO
    alvo = max(_ABERTURAS_DO_DIALOGO) * FOLGA_SOBRE_O_PIOR_DIALOGO
    return min(LIMITE_MAXIMO_DA_ESPERA_DO_DIALOGO,
               max(LIMITE_MINIMO_DA_ESPERA_DO_DIALOGO, alvo))

# Diálogo aparecer na REDESCOBERTA, depois de cada clique direito. Era `tick(1.3)`
# fixo, quatro vezes -- 5,2 s por tentativa no pior caso. O teto continua largo
# porque ali o clique pode ter errado o NPC de verdade, mas quando acerta a volta
# termina na primeira leitura.
LIMITE_DA_ESPERA_DO_DIALOGO_LENTA = 0.65

# Folga da REDESCOBERTA sobre o teto normal. Ali o clique pode ter errado o NPC
# de verdade, então cabe esperar mais -- mas não um valor fixo e cego.
#
# Medido no log: `Diálogo NÃO abriu em 1300 ms (teto)` e, no clique seguinte, no
# MESMO ponto, `Diálogo abriu em 314 ms`. Os 1300 ms não compraram nada: o
# diálogo daquele clique não ia abrir. Como é o mesmo diálogo e o mesmo cliente,
# a latência real já está medida -- basta dar folga sobre ela.
FOLGA_DA_REDESCOBERTA = 1.5


def limite_da_espera_do_dialogo_lenta() -> float:
    """Teto da redescoberta: o teto normal com folga, limitado ao valor antigo."""
    return min(LIMITE_DA_ESPERA_DO_DIALOGO_LENTA,
               limite_da_espera_do_dialogo() * FOLGA_DA_REDESCOBERTA)
