"""A CATRACA DA ESPERA CEGA: o número de `FIXO` pode cair, nunca subir.

=============================================================================
POR QUE UMA CATRACA, E NÃO UMA PROIBIÇÃO
=============================================================================

Proibir espera cega quebraria o bot: existem esperas que **não têm o que
perguntar** -- o `hold` entre o KEYDOWN e o KEYUP (o jogo ignora tecla de
duração zero), o respiro antes do botão Sell (o cliente ainda está digerindo 24
cliques), a cadência de uma skill. Essas são exceções justificadas, e cada uma
tem a justificativa escrita no código.

O que não pode acontecer é a lista CRESCER sem ninguém perceber. Espera cega
nova é a forma mais fácil de "resolver" um defeito de sincronismo, e a mais cara
de descobrir depois: ela não dá erro, só come APM para sempre.

Então a catraca: mexeu e o número caiu, o teste atualiza o piso (e a próxima
pessoa não pode voltar atrás). Mexeu e subiu, o teste reprova e pergunta o que
foi que não deu para perguntar.

=============================================================================
A SAÍDA QUANDO A ESPERA É INEVITÁVEL
=============================================================================

Não é burlar o teste -- é ler `core/espera.py`. Se existe QUALQUER observável
(memória, template, posição, o campo mexer), a espera vira `espera.ate(...)` e
some daqui sozinha, porque deixa de ser FIXO. Se não existe mesmo, suba o número
NESTE arquivo, no mesmo commit, com a justificativa na mensagem.

O catálogo completo, com a natureza de cada tempo, é `docs/TEMPOS.md` (gerado).
"""
from __future__ import annotations

import functools
from collections import Counter

import pytest

from blazesbot.core.indice_de_tempos import extrair

# QUANTAS ESPERAS CEGAS CADA MÓDULO TINHA EM 11/09/2026, medido pelo mesmo
# extrator que gera o `docs/TEMPOS.md`. Só entram os módulos do caminho quente
# -- onde espera cega custa APM; o resto do projeto (ferramentas) não
# entra na catraca porque ali o relógio não disputa com o jogo.
TETO_DE_ESPERAS_CEGAS = {
    # 36 -> 37 em 30/09/2026: NÃO é espera nova -- o extrator não via o prefixo
    # CONFIRMACAO_ (S06-06), e `CONFIRMACAO_DE_SAIDA_DE_COMBATE` passou a contar.
    "blazesbot/bot/combate.py": 37,
    "blazesbot/bot/navegacao.py": 27,   # 28 -> 27 em 13/10/2026: painel Surroundings virou pergunta
    "blazesbot/bot/app/executor.py": 15,
    "blazesbot/bot/ui_do_jogo.py": 12,   # 14 -> 12 em 13/10/2026: clicar_link sem 0,75 s e ESPERA_ANTES_DE_CONFERIR (P1)
    # 8 -> 7 + 1 em 25/09/2026: a confirmação espaçada do slot vazio mudou de
    # arquivo junto com a leitura (`bot/leitura_do_slot.py`); o total não mudou.
    "blazesbot/bot/vendedor.py": 6,
    "blazesbot/bot/leitura_do_slot.py": 1,
    "blazesbot/core/inputs.py": 7,
    # 7 -> 5 + 2 em 22/10/2026: o uso do package_courage subiu para
    # `bot/pacote_de_coragem.py` (PCP usa o mesmo gesto), levando as duas esperas
    # (`ENTRE_CLIQUES_NO_PACKAGE`, `DEPOIS_DE_FECHAR_A_BOLSA`); o total não mudou.
    # 4 -> 3 em 13/11/2026: `ESPERA_ENTRE_TENTATIVAS` virou a cadência única das
    # caves (`bot/pedido_de_entrada.ENTRE_PEDIDOS`); o total não mudou.
    "blazesbot/bot/bc/routine.py": 3,
    "blazesbot/bot/pacote_de_coragem.py": 2,
    "blazesbot/bot/bc/vendor.py": 6,
    "blazesbot/bot/hh/routine.py": 3,
    "blazesbot/bot/hh/entrada.py": 1,
    # ENTRARAM EM 25/09/2026 (auditoria global): o time é montado a CADA run de
    # BC e HH, e os `tick` literais dele somam ~4-5 s por run; o login é o
    # caminho do relogin. Estavam fora da catraca e podiam crescer sem aviso. A
    # conversão em perguntas vem depois de medir o observável de cada passo.
    # 20 -> 18 + 2 em 30/09/2026: o aceitador de convite saiu para módulo
    # próprio (E9) levando duas esperas; o total não mudou.
    "blazesbot/bot/team.py": 14,   # 18 -> 17 em 13/10/2026: caixa do nick virou pergunta
    "blazesbot/bot/aceitador_de_convite.py": 2,
    # 29 -> 26 + 4 em 27/09/2026: as constantes do login mudaram para o
    # login_states.py (a mesma espera, em outra casa); o total não mudou.
    # 26 -> 25 em 27/09/2026: a espera da fila virou fatiada (o Parar vale).
    # 25 -> 20 em 06/10/2026: o login confere os campos pela imagem e não
    # redimensiona mais a janela (ver `docs/decisoes/cliques-e-resolucao.md`).
    # 20 -> 19 em 11/10/2026: `sleep(1.75)` após clicar Ok virou
    # `espera.ate(_saida_da_lista)` — a saída da lista de servidores é
    # observável pela memória (det.state != SERVER_LIST), não cega.
    # 18 -> 17 + 1 em 13/10/2026: o `sleep(1.25)` depois do OK virou pergunta
    # (o formulário sumiu?) e só sobra cego SEM captura, já no login_states
    # (`ESPERA_CEGA_DEPOIS_DO_OK`); o total não mudou.
    # 17 -> 7 + 10 em 13/10/2026: os tratadores de aviso saíram para o
    # `login_avisos.py` (divisão do login.py no teto), com as esperas deles;
    # o total não mudou.
    "blazesbot/bot/login.py": 7,
    # 10 -> 5 em 13/10/2026: o fechamento de 4 caixas (erro de senha x2,
    # conexão interrompida, servidor ocupado, falha de conexão) pergunta se a
    # caixa sumiu (`LoginStateDetector.esperar_sair_da_tela`).
    "blazesbot/bot/login_avisos.py": 5,
    # 4 -> 5 em 13/10/2026: `SEGUNDOS_DO_AVISO_NA_TELA`, a persistência do
    # aviso desconhecido antes do clique. Sem observável: "é caixa de
    # passagem?" só o tempo responde (como `SEGUNDOS_CONECTANDO`).
    # 6 -> 5 + 1 em 13/10/2026: `ESPERA_PELO_SERVIDOR_FORA_DO_AR` mudou para o
    # login_lista.py (a mesma espera, em outra casa); o total não mudou.
    "blazesbot/bot/login_states.py": 5,
    "blazesbot/bot/login_lista.py": 1,
    # 0 -> 1 em 06/10/2026: a pausa entre os degraus do arrasto que aumenta a
    # janela do jogo abaixo de 1024x768. 1 -> 0 em 23/10/2026: o arrasto subiu
    # para `core/janelas.arrastar_o_cliente`, que recebe a espera como função.
    # 2 -> 0 em 15/10/2026: o esqueleto do PCP perdeu as duas esperas (o
    # `tick(1.0)` do situar -- o laço já repete -- e o `tick(0.3)` da coleira,
    # que o `goto` substitui). O pcp/routine.py não tem espera cega.
}

# O TOTAL do projeto inteiro, incluindo o que não está na tabela acima.
#
# 250 -> 251 em 19/09/2026, e a subida tem nome: `tools/empacotar.py` espera 3 s
# entre as tentativas de apagar a pasta da entrega anterior. Ela é cega só para
# o extrator, que enxerga o `time.sleep` e não o laço em volta: a PERGUNTA é o
# próprio `shutil.rmtree` da volta seguinte, e o que se espera é o Windows
# soltar o handle do `.exe` de 9 MB que o antivírus está varrendo -- evento sem
# observável nenhum do lado de cá. E é ferramenta de empacotar, não caminho
# quente: ali o relógio não disputa com o jogo.
# 251 -> 252 em 22/09/2026: `login.ESPERA_PELO_SERVIDOR_FORA_DO_AR`, os 30 s
# entre uma ida à lista de servidores e a seguinte quando o servidor da conta
# não está nela.
#
# NÃO TEM OBSERVÁVEL, e é por isso que ela é cega de verdade: durante a espera a
# tela é a de LOGIN, e a única forma de saber se o servidor voltou é autenticar
# de novo e abrir a lista -- que é exatamente o custo que a espera existe para
# não pagar. Sem ela o laço deu 854 idas em 9 minutos, sete contas
# reautenticando duas vezes por segundo contra um servidor fora do ar.
# 252 -> 251 em 25/09/2026, e a DESCIDA tem nome: a saída do BC era `tick(1.5)`
# cego depois do clique no link e virou pergunta (`esperar_a_chegada`, mesmo teto).
# 251 -> 250 em 26/09/2026: o número real já era 250 e a folga de um deixou
# passar, calado, um LIMIAR de log que o nome fazia parecer espera. Desde então
# o total também aperta sozinho (`test_a_catraca_APERTA_quando_o_numero_cai`).
# 250 -> 251 em 27/09/2026, e a SUBIDA tem nome: a conta que relogou no
# personagem ERRADO fica online e parada (`supervisor._operate`, achado C4) --
# ela espera o usuário agir, e isso não tem observável; a queda é conferida a
# cada volta pelo watchdog, como no ramo ocioso ao lado (mesmos 2,5 s).
# 251 -> 250 em 27/09/2026: a espera da fila do login virou fatiada (A13).
# 250 -> 251 em 29/09/2026, e NÃO é espera nova: o hold de 0,10 s do
# `BotContext.press` morava no default do parâmetro, onde o extrator não vê,
# e virou `context.TEMPO_SEGURANDO_A_TECLA` (A3). A mesma espera, agora contada.
# 251 -> 252 em 30/09/2026: o mesmo `CONFIRMACAO_DE_SAIDA_DE_COMBATE` (S06-06),
# que o extrator passou a enxergar. A espera já existia; agora é contada.
# 252 -> 247 em 06/10/2026: as cinco esperas que saíram do login.py.
# 247 -> 248 em 06/10/2026, e NÃO é espera nova: o `config.launch_delay`
# virou `supervisor.ESPERA_DEPOIS_DE_LANCAR` (pedido do usuário), que o
# extrator enxerga. A mesma espera de 8 s, agora contada.
# 248 -> 249 em 06/10/2026: a pausa do arrasto da janela (login_targeting).
# 249 -> 251 em 11/09/2026: o PCP entrou como novo ecossistema (bot/pcp/).
# Duas esperas fixas: hold do KEYUP entre skills e passo entre loots.
# 251 -> 250 em 11/10/2026: o `sleep(1.75)` do `_do_server` virou
# `espera.ate(_saida_da_lista)` (memória-primeiro: det.state).
# 248 -> 247 em 13/10/2026: o `sleep(1.0)` depois do clique na linha do
# servidor virou `espera.ate(_realcou)` (captura nova até o realce).
# 247 -> 248 em 13/10/2026: `SEGUNDOS_DO_AVISO_NA_TELA` (ver login_states).
# 248 -> 247 em 13/10/2026: os 8 s cegos de `ESPERA_DEPOIS_DE_LANCAR` saíram;
# a primeira tela do login virou `espera.ate` (`TETO_DA_PRIMEIRA_TELA`).
# 247 -> 242 em 13/10/2026: as 5 esperas dos avisos do login (login_avisos).
# 242 -> 240 em 13/10/2026: os 0,75 s do clicar_link e os 0,15 s da redescoberta.
# 240 -> 238 em 15/10/2026: as duas esperas do esqueleto do PCP saíram.
# 238 -> 239 em 15/10/2026, e a SUBIDA tem nome: `pcp/fada.ESPERA_ENTRE_PASSADAS`,
# o recuo da Fada do PCP depois de uma passada que falhou. Sem ele a falha
# repetida (template ausente, viagem recusada) viraria laço apertado de log; o
# que a espera aguarda é só o Parar (a pergunta), e não há observável de que
# a causa da falha passou.
# 239 -> 241 em 17/10/2026, e as DUAS subidas têm nome (core/mapa_grande.py):
# `ESPERA_DA_LEITURA` (o jogo atualizar a coordenada sob o cursor depois do
# WM_MOUSEMOVE postado — a leitura É a pergunta, e ela só vale depois de o jogo
# processar a mensagem) e `ESPERA_DO_PRIMEIRO_M` (1ª abertura do mapa num
# cliente, antes de existir o cursor que confere o estado). Os outros 6 tempos
# do módulo são passos de laço que perguntam.
# 241 -> 240 em 17/10/2026: `ESPERA_DO_PRIMEIRO_M` saiu — o estado do mapa
# passou a ser perguntado à TELA (rodapé do mapa), também na 1ª vez do cliente.
# 240 -> 241 em 23/10/2026, e a SUBIDA tem nome: `rotina_de_cave.PAUSA_DO_DEGRAU_LENTO`,
# o vai-e-volta da janela da cave presa. Lento DE PROPÓSITO (usuário: "bem
# lentamente"); entre um degrau e outro o jogo não tem o que responder.
# 241 -> 242 em 31/10/2026, e a SUBIDA tem nome:
# `limpeza_de_timers.INTERVALO_DA_CONFERENCIA` (5 min), a cadência do vigia em
# segundo plano que lê o tamanho da lista de timers do cliente. Não espera
# efeito nenhum (não há o que perguntar) e roda fora do caminho quente.
# 237 -> 238 em 09/11/2026, e a SUBIDA tem nome:
# `coordenador_de_grupo.ESPERA_DA_ETAPA`, os 2 s do WaitForTeamSync depois de
# marcar a etapa e antes de conferir o time. Porte fiel do TeamCoordinator do
# FaustoBot: não há observável do que estes 2 s aguardam.
# 238 -> 245 em 09/11/2026, e a SUBIDA tem nome: `hollow/andador.py`, porte fiel
# do FaustoBot, cujos tempos são a especificação (código testado no jogo): pausas
# entre clique e efeito de interface, sem leitura que responda antes.
# 245 -> 268 em 09/11/2026, e a SUBIDA tem nome: `hollow/conversa.py`, porte fiel
# do FaustoBot, cujos tempos são a especificação (código testado no jogo): pausas
# entre clique e efeito de interface, sem leitura que responda antes.
# 268 -> 301 em 09/11/2026, e a SUBIDA tem nome: `hollow/combate.py`, porte fiel
# do FaustoBot, cujos tempos são a especificação (código testado no jogo): a
# cadência entre as teclas e as pausas do descanso e da montaria.
# 301 -> 306 em 09/11/2026, e a SUBIDA tem nome: `hollow/time_hollow.py`, porte
# fiel do FaustoBot, cujos tempos são a especificação: as pausas do menu do retrato
# e da Block List, sem leitura que responda antes.
# 306 -> 307 em 09/11/2026: os 500 ms depois do clique no "Free", do `SetPickModeFree`.
# 307 -> 313 em 09/11/2026, e a SUBIDA tem nome: `hollow/routine.py`, porte fiel do
# HollowBot, cujos tempos são a especificação: os 5, 7 e 10 s da cave, o 1 s da porta do
# SSC e os 3 s do Return Charm, sem leitura que responda antes.
# 313 -> 315 em 09/11/2026, e a SUBIDA tem nome: `hollow/andador.py`, o `StartChecks`
# do FaustoBot: 150 ms entre os cliques de zoom e 1 s da janela restaurada. O zoom do
# minimapa nao tem leitura em memoria; sao os tempos da fonte testada no jogo.
# 315 -> 312 em 15/11/2026: `hollow/time_hollow.py` convida pelo `time_do_app`, e as
# pausas da Block List do FaustoBot (menu da linha, Team up, ESC) saíram.
# 312 -> 310 em 21/11/2026: `hollow/conversa.py` volta a Stone City pelo
# `bot/retorno_a_cidade` (confere a chegada); saíram os 3 s fixos do Return Charm
# no preparo e os 100 ms depois da tecla.
# 310 -> 309 em 21/11/2026: `hollow/fluxo.py`, LW AT STONE sem os 3 s entre Return
# Charms (o `voltar_a_stone` confere a chegada).
# 309 -> 311 em 25/11/2026, e a SUBIDA tem nome: `fada_sem_parar.RECARGA_DA_CURE_SPELL`
# (1,5 s, CD do tooltip) e `SEGUNDOS_PARA_RELANCAR_A_CURE_SPELL` (8 s, decisão do
# usuário: renova o efeito de 10 s antes de acabar).
# Não há leitura de recarga de skill na memória que responda antes.
# 311 -> 312 em 06/12/2026, com nome: `fada_livre/laco.RECARGA_DO_PURPLE_CRYSTAL`
# (5 min, recarga da skill dita pelo usuário); mesmo caso da Cure Spell acima.
# 312 -> 313 em 21/12/2026, com nome: `cwc/routine.ESPERA_DA_FADA_ATRAS` (5 s,
# número do usuário): a Fada sai depois que a primeira conta partiu e já puxou os
# mobs. Não há leitura de "mobs puxados"; a Fada cura durante a espera.
# 313 -> 314 em 21/12/2026, com nome: `corrente_de_timers.ESPERA_ENTRE_TENTATIVAS`
# (50 ms). Com o jogo solto, o EIP da thread não tem como ser perguntado; a
# pergunta é a própria conferência do EIP na pausa seguinte. Roda na thread do
# Zelador, fora do caminho quente, e só quando uma thread caiu dentro da corrente.
TETO_GERAL = 314


# A extração parseia o projeto inteiro (~2 s) e o código não muda durante a
# rodada: uma vez por processo basta. Refazer por caso custava ~44 s por commit.
@functools.cache
def _por_arquivo() -> Counter:
    contagem: Counter = Counter()
    for tempo in extrair():
        if tempo.natureza == "FIXO":
            contagem[tempo.arquivo] += 1
    return contagem


@pytest.mark.parametrize("arquivo,teto", sorted(TETO_DE_ESPERAS_CEGAS.items()))
def test_o_modulo_nao_ganhou_espera_cega_nova(arquivo, teto):
    """Subiu? Diga o que não deu para perguntar -- ver `core/espera.py`."""
    atual = _por_arquivo()[arquivo]
    assert atual <= teto, (
        f"{arquivo}: {atual} esperas CEGAS, contra {teto} em 11/09/2026. "
        f"Toda espera com observável deve virar `espera.ate(...)`; se esta não "
        f"tem observável nenhum, suba o número em "
        f"`tests/test_catraca_da_espera_cega.py` no mesmo commit, com o porquê "
        f"na mensagem.")


def test_o_projeto_inteiro_nao_ganhou_espera_cega_nova():
    atual = sum(_por_arquivo().values())
    assert atual <= TETO_GERAL, (
        f"{atual} esperas cegas no projeto, contra {TETO_GERAL} em "
        f"11/09/2026. A conta subiu em algum módulo fora da tabela.")


def test_a_catraca_APERTA_quando_o_numero_cai():
    """O piso não pode ficar folgado: quem converteu uma espera trava o ganho.

    Este teste é o que impede a catraca de virar enfeite. Ele reprova quando um
    módulo tem MENOS espera cega do que a tabela diz -- e o conserto é baixar o
    número, no mesmo commit da conversão.
    """
    contagem = _por_arquivo()
    folgados = {arq: (teto, contagem[arq])
                for arq, teto in TETO_DE_ESPERAS_CEGAS.items()
                if contagem[arq] < teto}
    # O TOTAL TAMBÉM: folga no geral é por onde uma espera nova entra calada
    # em qualquer módulo fora da tabela.
    if sum(contagem.values()) < TETO_GERAL:
        folgados["TETO_GERAL"] = (TETO_GERAL, sum(contagem.values()))
    assert not folgados, (
        "estes módulos têm MENOS espera cega que a tabela: "
        + ", ".join(f"{arq} (tabela {teto}, real {real})"
                    for arq, (teto, real) in folgados.items())
        + ". Baixe os números — o ganho só fica travado depois disso.")
