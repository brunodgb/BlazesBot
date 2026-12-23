"""Como se chega na HH: do Stone City até dentro da Black Wind Camp Dungeon.

=========================================================================
O CAMINHO, MEDIDO NA TELA EM 01/09/2026
=========================================================================

    Stone City
      └─ NPC "Transport Fay"                    (o MESMO da Bewitcher Cave)
           └─ a lista de destinos ROLADA até o fim
                └─ link "West Suburb of Stone City"   (Need 5, nível 20)
                     └─ TP
                          └─ Arredores, aba NPC, busca "Mutual"
                               └─ "Mutual Quest Woman [-358,-288]"
                                    └─ andar até (-342,-288)
                                         └─ "Elite Axe Monk Soldier"
                                              └─ dentro da cave

O bot em Lua NÃO faz esta rota: ele clica o traço de missão em (743,251) e
assume que o personagem já está por perto -- só funciona porque o usuário
posiciona à mão antes de ligar o script. Ver `docs/decisoes/hh.md`, seção 2.

=========================================================================
NADA AQUI É MÁQUINA NOVA
=========================================================================

Cada passo acima é uma coisa que `bot/ui_do_jogo.py` já sabe fazer, porque a BC
faz o mesmo três vezes por run. Este módulo só diz QUAIS nomes:

    viajar_pelo_transporte   o Fay, o link, o ponto, como saber que chegou
    buscar_npc               "Mutual"
    ir_para_resultado         o pathfinding do jogo caminha
    encostar_no_ponto        (-342,-288), sem clicar de fora dele
    falar_com_npc            o Elite Axe Monk Soldier
    clicar_link              o link de entrar

A ÚNICA capacidade que a HH obrigou a existir é a ROLAGEM da lista do diálogo
(`rolar_o_dialogo`), porque o destino dela não cabe na primeira tela. E ela
depende de um template que ainda falta recortar --
`data/templates/dialogo_seta_baixo.png`. Sem ele a entrada RECUSA e diz isso no
log, em vez de clicar num pixel adivinhado: clique fora da janela cai na cena 3D
e faz o personagem andar, saindo da coordenada de onde o NPC responde.
"""
from __future__ import annotations

from ...core import halo, stone_city
from ...core.cave_ids import CAVE_HH, QUEST_DO_LW
from ...core.client_gate import (
    USE_FAUSTO_LOGIC,
    clientgate_interagir,
    get_gate,
    log_success_once_per_run,
)
from ...core.lista_de_entidades import ler as ler_entidades
from .. import caminho_do_jogo, dialogo_pela_memoria, pedido_de_entrada
from ..context import BotContext
from ..navegacao import Navigator
from ..pedido_de_entrada import PedidoDeEntrada
from ..ui_do_jogo import FALHAS_ANTES_DE_REDESCOBRIR, UIDoJogo
from . import mapa_hh

# Links dentro dos diálogos, localizados por imagem.
#
# RECORTADOS PELO USUÁRIO em 03/09/2026, dos prints que ficaram em
# `data/templates/entrada/` como evidência de onde cada um saiu:
#
#   link_west_suburb.png   151x18, de `completa1.png` (diálogo do Fay em Stone
#                          City, com a lista de destinos ainda sem rolar)
#   link_enter_hh.png      126x20, de `completa2.png` (diálogo do Elite Axe
#                          Monk Soldier) -- o texto é "Enter Happiness Hall"
#
# O `link_west_suburb` veio com uma faixa da linha DE CIMA, e ela foi cortada: o
# que está acima do link na lista do Fay muda conforme a rolagem, e conteúdo
# variável dentro do template baixa o escore justamente na hora de casar.
LINK_WEST_SUBURB = "link_west_suburb.png"
LINK_ENTRAR_HH = "link_enter_hh.png"
# O link do diálogo do `Servant Child`, DENTRO da cave.
LINK_SAIR_HH = "link_leave_hh.png"

# Quantas vezes refazer a caminhada pelo painel de arredores antes de desistir
# de acertar a coordenada de conversa. Três: a primeira resolve no caso normal,
# e insistir sem limite prenderia a run na porta.
TENTATIVAS_DE_POSICIONAR = 3

# Quantas vezes reabrir o painel de arredores e reclicar no NPC da porta.
#
# Regra do usuário, 08/09/2026: o painel pode desviar, parar no meio ou não
# chegar, e a resposta é refazer -- não falhar o estado inteiro e recomeçar a
# viagem desde Stone City.
#
# TRÊS, e não "para sempre": painel que não leva a lugar nenhum não se resolve
# insistindo. Três voltas cobrem o caso normal (uma trava de pathfinding) e
# ainda devolvem o controle para a rotina em tempo de ela tentar outra coisa.
TENTATIVAS_DE_CHEGAR_PELA_MUTUAL = 3
# IDA DIRETA PARA A VENDA (usuário, 30/11/2026): a largada SEMPRE vende primeiro e só
# depois vai à frente da HH, então a 1ª tentativa vai ao `PONTO_DA_VENDA` e não à
# Mutual (-358,-288), a 2ª andada do minimapa é cortada no meio e o passo 3 da ida
# sai (quem põe na entrada é `_vender_e_limpar_na_largada`). False = o de antes.
IR_DIRETO_PARA_A_VENDA = True
# Onde se corta a última andada do minimapa: fração da distância que ela tinha ao
# começar. NÃO medido.
CORTE_DA_ULTIMA_ANDADA = 0.5

# Entre uma tentativa do painel e a seguinte. Curto: o custo da volta é o
# trajeto que o jogo faz, não esta espera.
ENTRE_TENTATIVAS_DA_MUTUAL = 1.0

# Quanto tempo dar a cada tentativa de encostar no ponto exato.
SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR = 1.8

# ===========================================================================
# ONDE A CAMINHADA DA SAÍDA PARA -- e é um número DIFERENTE do de clicar
# ===========================================================================
#
# `mapa_hh.PRECISAO_NO_PONTO_DA_SAIDA` (1,5) responde *"posso clicar daqui?"* e
# é generosa porque protege do outro NPC que mora perto. Esta responde *"onde eu
# quero parar?"*, e a resposta medida é **em cima do ponto**.
#
# MEDIDO EM 11/09/2026, cruzando a posição em que a perna fina parou com o
# desfecho, nas 122 saídas do log de produção:
#
#     (527, 124)  saiu 50, falhou  0 --   0%   <- o ponto medido
#     (527, 125)  saiu  8, falhou  1 --  11%
#     (526, 123)  saiu  1, falhou  4 --  80%
#     (527, 123)  saiu  8, falhou 48 --  86%   <- UMA unidade de folga
#
# Uma unidade em Y multiplica a falha por oitenta -- e (527,123) está a
# distância 1,0 do alvo, ou seja DENTRO da folga de 1,5: a navegação parava ali
# e declarava chegada. Custo no log: 29 runs seguidas sem sair da cave, entre
# 01h e 04h, cada uma gastando 5 min em 18 tentativas.
#
# 0,9 PORQUE A POSIÇÃO É INTEIRA. `Memory.position()` devolve inteiros, então
# abaixo de 1,0 tudo quer dizer *só o ponto exato*; o fio de folga cobre uma
# leitura futura com casa decimal.
#
# E EXIGIR O PONTO NÃO TRAVA A ROTINA, porque quem exige é só a caminhada:
# `encostar_no_ponto` desiste em `TENTATIVAS_DE_POSICIONAR` e devolve False sem
# impedir o clique, que segue sob a régua de 1,5. O pior caso novo é o
# comportamento antigo.
#
# MORA AQUI, e não em `mapa_hh`, porque é irmão dos dois de cima: o mapa diz
# ONDE o ponto fica, este arquivo diz QUANTO se insiste em parar nele.
#
# A tabela inteira e o custo do defeito: `docs/decisoes/hh.md` §32.
MIRA_NO_PONTO_DA_SAIDA = 0.9

# Teto da espera pela troca de mapa depois de clicar no link de entrar.
#
# Mesmo valor do teleporte da Fay na BC, e pelo mesmo motivo: estourar o teto
# vira AVISO e a rotina segue -- quem descobre que não entrou é a leitura de
# posição do passo seguinte, que já existe e não custa nada.
# A CONFIRMAÇÃO DE UMA TENTATIVA DE ENTRADA -- os dois números são do BC.
#
# Eram 2,0 s de teto com passo de 0,08 s, e isso custava a disputa: enquanto o
# bot esperava dois segundos para descobrir que a instância estava cheia,
# ninguém estava tentando de novo. A vaga é disputada com outros jogadores.
#
# Os valores abaixo vêm da aritmética medida da BC (`bc/routine.py`, o bloco do
# orçamento da disputa): um quarto de segundo cobre a ida e volta do servidor
# com folga, e perguntar é uma leitura de MEMÓRIA -- posição --, que custa
# microssegundos. Por isso dá para perguntar seis vezes por janela em vez de
# esperar cego.
#
# Entrou, sai na hora. Não entrou, a janela fecha e a tentativa seguinte começa.
#
# =========================================================================
# 0,25 -> 0,12 EM 11/09/2026, E O NÚMERO SAIU DO LOG
# =========================================================================
#
# Medido nos logs de dev de 09 e 10/09/2026, 221 entradas confirmadas aqui:
#
#     p50 ......    0 ms        acima de 100 ms ...  16 (7,2%)
#     p90 ......    0 ms        acima de 250 ms ...  12 (5,4%)
#     p99 ....... 288 ms        máximo ........... 294 ms
#
# NOVE EM DEZ CONFIRMAM EM ZERO -- quando a entrada pega, o personagem já está
# dentro na primeira leitura, porque a troca de mapa aconteceu durante os
# cliques. O que o teto de 0,25 s fazia era pagar a janela INTEIRA nas 61.928
# tentativas que não entraram: **4,3 horas de espera** na amostra.
#
# As entradas que levam mais que a janela caem no ramo "Já estou dentro da HH"
# no topo da volta seguinte (`_do_entrar`), que lê a posição antes de clicar.
# 0,06 -> 0,04 e passo 0,04 -> 0,02 em 12/11/2026 (usuário): com a entrada por
# ClientGate o teto é o maior gasto fixo da volta. Com 0,06, 5 de 9 entradas
# já caíram nesse ramo, sem prejuízo. O 0,04 ainda NÃO rodou: conferir no log.
TETO_DA_ENTRADA = 0.04
PASSO_DA_ESPERA_DA_ENTRADA = 0.02

# A REDESCOBERTA PERGUNTA EM VEZ DE DORMIR (30/09/2026, P1 da auditoria). O
# `clicar_link` dormia 0,75 s cegos depois do clique; agora a mesma janela é um
# TETO, e a espera termina no instante em que a posição entra na HH. Mesmo
# número, sem o gasto fixo -- e o `esperar_entrar` da rotina, logo depois,
# confirma em 0 ms.
TETO_DA_ENTRADA_NA_REDESCOBERTA = 0.75

# A CONFIRMAÇÃO DA SAÍDA é mais generosa que a da entrada, e de propósito.
#
# A entrada é DISPUTADA: esperar ali é tempo em que ninguém está tentando de
# novo, e por isso a janela é de 0,25 s. A saída não disputa nada -- acontece
# uma vez por run, com a cave vazia --, e o que ela paga é a troca de mapa
# inteira. Repetir o diálogo antes de o servidor responder gastaria dois
# cliques na cena 3D com a tela ainda carregando.
TETO_DA_SAIDA = 3.0

# Teto da espera pelo teleporte do Fay.
TETO_DO_TELEPORTE = 2.0
PASSO_DA_ESPERA_DO_TELEPORTE = 0.08


def etapa_conferida(ctx: BotContext, pos, em_andamento: bool) -> str:
    """`mapa_hh.etapa_pelo_lugar`, sem confundir a cave do LW com a HH.

    O LW usa o MESMO mapa (nome e coordenada iguais; `docs/REGRAS-DO-JOGO.md`). Medido
    em 26/11/2026: a conta02, ligada na HH dentro do LW, achou que estava na HH e saiu
    andando a rota dela. Dentro, SEM run da HH em andamento e com a quest do LW na
    lista, o personagem está no LW: vale a viagem completa, que volta a Stone City.
    O preço aceito: abrir o bot já dentro da HH com a quest do LW na lista também faz
    a viagem (uma run), em vez de retomar ali.

    NO PONTO DE CHEGADA DA HH é a HH (28/11/2026): o reinício caiu entre entrar
    (`entrei_na_cave`) e o preparo de dentro (`a_run_comecou`), a conta02
    estava em (55,33) e a "viagem completa" tentou andar até a Fay de dentro da
    instância, em laço. A HH chega em (55,33) em 397 de 397 entradas (log de
    26-28/11); o LW nasce perto de (92,46), a 39 u.
    """
    etapa = mapa_hh.etapa_pelo_lugar(caminho_do_jogo.nome_do_lugar(ctx), pos)
    na_chegada_da_hh = (pos is not None and mapa_hh.distancia(pos, mapa_hh.CHEGADA_NA_HH)
                        <= mapa_hh.TOLERANCIA_DA_CHEGADA)
    if (etapa == mapa_hh.ETAPA_DENTRO and not em_andamento and not na_chegada_da_hh
            and dialogo_pela_memoria.tem_a_quest(ctx, QUEST_DO_LW)):
        ctx.log.warning("HH: dentro do mapa da HH, sem run em andamento e com a quest do "
                        "LW na lista: estou na cave do LW, não na HH. Viagem completa.")
        return mapa_hh.ETAPA_LONGE
    return etapa


class EntradaDaHH(UIDoJogo):
    """As portas da Black Wind Camp Dungeon.

    Herda de `UIDoJogo` exatamente como `bc.ui_service.UIService`: a máquina de
    operar janela do jogo é a mesma, e aqui ficam só os nomes desta cave.
    """

    def __init__(self, ctx: BotContext,
                 navigator: Navigator | None = None) -> None:
        # O navegador nasce com o MAPA DA HH quando não vem pronto -- ver o
        # construtor equivalente de `bc/ui_service.py`.
        super().__init__(ctx, navigator or Navigator(ctx, mapa_hh))
        # Coordenadas aprendidas na primeira tentativa de entrada, para as
        # seguintes custarem dois cliques em vez de duas buscas por imagem. Ver
        # `UIDoJogo.preparar_entrada` para o porquê de serem esquecidas.
        self._ponto_npc_entrada = None
        self._ponto_link_entrada = None
        self._falhas_rapidas = 0
        # A conversa com o NPC e o pedido pela memória: `bot/pedido_de_entrada`.
        self.pedido = PedidoDeEntrada(ctx, CAVE_HH, "HH")

    # ==================================================================
    # Stone City -> West Suburb of Stone City
    # ==================================================================

    def viajar_para_a_hh(self) -> bool:
        """Vai até o Fay e teleporta para `West Suburb of Stone City`.

        `rolar=True` é a diferença contra a BC, e é obrigatória: sem rolar, a
        lista do Fay mostra de `Sky Village` a `Star Town` e o destino da HH não
        está lá. Ver `UIDoJogo.rolar_o_dialogo`.
        """
        ctx = self.ctx
        busca, confirma = stone_city.NPC_DE_TRANSPORTE
        busca = ctx.settings.hh.route.transport_search_text or busca

        return self.viajar_pelo_transporte(
            busca=busca,
            confirma=confirma,
            link=LINK_WEST_SUBURB,
            # O Fay é o MESMO NPC da BC, no MESMO ponto de Stone City: o
            # número mora num lugar só. Ver `stone_city.PONTO_DE_FALAR_COM_A_FAY`.
            ponto_do_npc=stone_city.PONTO_DE_FALAR_COM_A_FAY,
            precisao=stone_city.PRECISAO_NO_PONTO_DA_FAY,
            tentativas=stone_city.TENTATIVAS_DE_ENCOSTAR_NA_FAY,
            segundos_por_tentativa=stone_city.SEGUNDOS_POR_TENTATIVA_NA_FAY,
            chegou=self._chegou_no_west_suburb,
            teto_do_teleporte=TETO_DO_TELEPORTE,
            passo_da_espera=PASSO_DA_ESPERA_DO_TELEPORTE,
            rolar=True,
            # Pela memória até o alcance (medido) e o GHTTP do destino dali, sem
            # diálogo nem rolagem; o link rolado fica de reserva.
            comando=stone_city.COMANDO_DA_FAY_PARA_WEST_SUBURB,
            posicao_do_npc=stone_city.POSICAO_DA_FAY,
            alcance_do_npc=stone_city.ALCANCE_DA_FAY,
        )

    def _chegou_no_west_suburb(self) -> bool:
        """Cheguei no destino do teleporte?

        A PERGUNTA É PELA COORDENADA, não pelo nome do lugar -- o campo de nome
        tem falha medida de ficar preso na área anterior (ver `core/lugares.py`).

        E a coordenada que responde é a da entrada: chegar em `West Suburb` põe o
        personagem na região da porta da HH, onde X e Y são negativos e da ordem
        de -300. Em Stone City o Y é abaixo de -490
        (`core.stone_city.Y_DE_STONE_CITY`), então sair de lá já é resposta
        suficiente.
        """
        pos = self.ctx.memory.position()
        if pos is None:
            return False
        return not stone_city.posicao_esta_em_stone_city(pos)

    # ==================================================================
    # West Suburb -> a coordenada de conversa
    # ==================================================================

    def ir_ate_o_npc_da_hh(self) -> bool:
        """Do teleporte até (-342,-288), de frente para o Elite Axe Monk Soldier.

        =================================================================
        TRÊS PASSOS, E CADA UM EXISTE POR UM MOTIVO DIFERENTE
        =================================================================

        1. MINIMAPA pelo `CAMINHO_ATE_OS_ARREDORES` -- (-268,-488) e depois
           (-292,-496), nesta ordem. O teleporte
           da Fay espalha o ponto de chegada, e o painel de arredores é clique
           POSICIONAL: abrir de onde o teleporte largou dá resultado diferente a
           cada run. Andar até um ponto fixo torna a busca repetível.

        2. PAINEL DE ARREDORES até PERTO da `Mutual Quest Woman` -- é o
           pathfinding do próprio jogo, que atravessa a geometria que um clique
           de minimapa não atravessa.

        3. MINIMAPA no último trecho (`garantir_coordenada_da_entrada`): clicar de
           onde o painel largar é o defeito de 25/08/2026. Com `IR_DIRETO_PARA_A_VENDA`
           (30/11/2026) este passo é feito DEPOIS da venda, e a ida termina nela.

        =================================================================
        O PASSO 2 NÃO É UMA TENTATIVA SÓ
        =================================================================

        Regra do usuário, 08/09/2026: *"se o bot desviar, parar no meio do
        caminho ou não chegar na porta de HH, o sistema deve abortar a espera,
        reabrir o Surroundings, clicar em Mutual novamente"*.

        Antes disto `ir_para_resultado` devolvia `False` e a rotina falhava o
        estado inteiro -- ou seja, voltava para `RECUPERAR`, se situava e refazia
        a viagem desde Stone City. O laço abaixo refaz só o que falhou.

        A CADA VOLTA O PAINEL É FECHADO ANTES DE REABRIR. Painel aberto por cima
        engole o clique seguinte, e o sintoma é uma busca que "não encontra" o
        NPC que está na lista.

        Separado de `tentar_entrar_na_hh` de propósito, igual à BC: o time de
        reset é montado SÓ ao chegar aqui, e repetir a tentativa de entrada não
        deve refazer a caminhada inteira.
        """
        ctx = self.ctx

        if not self._ir_ao_ponto_de_abrir_os_arredores():
            return False

        if not self._chegar_perto_da_mutual():
            return False

        # Direto para a venda: a entrada exata vem DEPOIS dela, em
        # `HHRoutine._vender_e_limpar_na_largada` (ver `IR_DIRETO_PARA_A_VENDA`).
        if not IR_DIRETO_PARA_A_VENDA and not self.garantir_coordenada_da_entrada():
            return False

        ctx.log.info("Na porta da HH, posição %s | montado: %s",
                     ctx.memory.position(), ctx.memory.is_mounted())
        return True

    def _ir_ao_ponto_de_abrir_os_arredores(self) -> bool:
        """Anda pelo minimapa até o ponto fixo de onde o painel é aberto.

        ESPERA A TROCA DE MAPA ANTES DE CLICAR. O teleporte tem tela de
        carregamento, e clique no minimapa durante ela é clique perdido -- o
        `viajar_para_a_hh` já confirma a saída de Stone County por coordenada,
        mas a confirmação é da POSIÇÃO, não do fim do desenho. Reconfirmar aqui
        que a leitura responde é o que separa "cheguei" de "posso clicar".
        """
        ctx = self.ctx
        if not self.esperar_a_chegada(
                chegou=lambda: ctx.memory.position() is not None,
                teto=TETO_DO_TELEPORTE,
                passo=PASSO_DA_ESPERA_DO_TELEPORTE,
                o_que="leitura de posição depois do teleporte"):
            ctx.log.warning(
                "Sem leitura de posição depois do teleporte; sigo mesmo assim "
                "-- o painel de arredores ainda pode funcionar daqui.")

        # UM PONTO POR VEZ, NA ORDEM. `encostar_no_ponto` confirma a parada de
        # cada um antes de o seguinte ser clicado -- e é isso que faz o caminho
        # ser um caminho, e não dois cliques na esperança de que o segundo
        # encontre o personagem onde o primeiro devia ter parado.
        #
        # O PRIMEIRO QUE FALHA ABORTA. Não faz sentido clicar no ponto 2 tendo
        # errado o ponto 1: a direção do clique é calculada a partir de onde o
        # personagem ESTÁ, então errar o primeiro faz o segundo apontar para
        # lugar nenhum.
        total = len(mapa_hh.CAMINHO_ATE_OS_ARREDORES)
        for i, ponto in enumerate(mapa_hh.CAMINHO_ATE_OS_ARREDORES, 1):
            precisao = mapa_hh.PRECISAO_PARA_ABRIR_OS_ARREDORES
            if IR_DIRETO_PARA_A_VENDA and i == total:
                # No MEIO da última andada já sai para a venda: o AutoWalk assume o
                # movimento sem o personagem parar no ponto (30/11/2026).
                atual = ctx.memory.position()
                if atual is not None:
                    precisao = max(precisao, CORTE_DA_ULTIMA_ANDADA
                                   * mapa_hh.distancia(atual, ponto))
            if not self.encostar_no_ponto(
                    alvo=ponto,
                    precisao=precisao,
                    tentativas=TENTATIVAS_DE_POSICIONAR,
                    segundos_por_tentativa=SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR,
                    o_que=f"ir ao ponto {i}/{total} dos arredores"):
                ctx.log.warning(
                    "Não cheguei no ponto %s/%s do caminho dos arredores (%s); "
                    "o painel daqui daria resultado diferente.", i, total, ponto)
                return False
        return True

    def _chegar_perto_da_mutual(self) -> bool:
        """Painel de arredores até a porta, INSISTINDO enquanto não chegar.

        Devolve `False` só quando as tentativas acabam -- e aí a rotina falha o
        estado, que é o certo: painel que não leva a lugar nenhum não se resolve
        insistindo para sempre.
        """
        ctx = self.ctx
        busca, confirma = mapa_hh.NPC_PARA_BUSCAR
        busca = ctx.settings.hh.route.npc_search_text or busca

        for tentativa in range(1, TENTATIVAS_DE_CHEGAR_PELA_MUTUAL + 1):
            self._guardar()
            ctx.log.info("Procurando a %s (porta da HH) -- tentativa %s de %s",
                         confirma, tentativa, TENTATIVAS_DE_CHEGAR_PELA_MUTUAL)

            # PAINEL LIMPO ANTES DE ABRIR. Da segunda volta em diante pode
            # haver painel meio aberto da volta anterior, e ele engole o clique.
            if tentativa > 1:
                self.fechar_dialogo()

            # 1ª tentativa PELA MEMÓRIA (usuário, 21/11/2026): caminho do jogo
            # até a Mutual, sem painel; o Surroundings só nas seguintes.
            if tentativa == 1:
                self.nav.goto(mapa_hh.PONTO_DA_VENDA if IR_DIRETO_PARA_A_VENDA
                              else mapa_hh.POSICAO_DA_MUTUAL)
            else:
                with self.trajeto_pelo_painel("NPC da porta da HH"):
                    info = self.buscar_npc(busca, confirmar=confirma)
                    if info is not None:
                        destino = info.get("coords") or mapa_hh.POSICAO_DA_MUTUAL
                        self.ir_para_resultado(
                            confirma, coords=destino,
                            max_seconds=180.0 * ctx.settings.time_factor)

            # QUEM DECIDE É A DISTÂNCIA, não o que o painel devolveu. O painel
            # pode dizer que levou e largar o personagem no meio do caminho --
            # é o "desviar ou parar no meio" do relato.
            pos = ctx.memory.position()
            if pos is not None and mapa_hh.distancia(
                    pos, mapa_hh.PONTO_DA_ENTRADA) <= mapa_hh.RAIO_DA_PORTA:
                ctx.log.info("Cheguei na região da porta (%s)", pos)
                return True

            ctx.log.warning(
                "O painel não me levou à porta (estou em %s, a porta é %s). "
                "Fechando os painéis e tentando de novo.",
                pos, mapa_hh.PONTO_DA_ENTRADA)
            ctx.tick(ENTRE_TENTATIVAS_DA_MUTUAL)

        ctx.log.error(
            "Não cheguei na porta da HH pelo painel de arredores em %s "
            "tentativas.", TENTATIVAS_DE_CHEGAR_PELA_MUTUAL)
        return False

    def _guardar(self) -> None:
        """Parada e queda respondem ENTRE as tentativas do painel."""
        self.ctx.raise_if_stopped()
        self.ctx.check_watchdog()

    def garantir_coordenada_da_entrada(self) -> bool:
        """Põe o personagem em (-342,-288) ANTES de qualquer clique no NPC.

        Conferido SEMPRE, e não só quando algo deu errado: SAIR da cave devolve o
        personagem perto da porta, mas não na coordenada exata, então "quase lá"
        é o estado normal a partir da segunda run.
        """
        return self.encostar_no_ponto(
            alvo=mapa_hh.PONTO_DA_ENTRADA,
            precisao=mapa_hh.PRECISAO_NO_PONTO_DA_ENTRADA,
            tentativas=TENTATIVAS_DE_POSICIONAR,
            segundos_por_tentativa=SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR,
            o_que=f"falar com o {mapa_hh.NPC_DA_ENTRADA}",
        )

    def voltar_para_a_porta(self, pos: tuple[int, int] | None) -> bool:
        """Perto da cave: VOLTA para a porta, sem viagem (usuário, 31/10/2026).

        Ao alcance do minimapa vai direto (`garantir_coordenada_da_entrada`);
        além dele, pelo painel de arredores até a Mutual e depois o ajuste fino.
        NUNCA pelo `CAMINHO_ATE_OS_ARREDORES`: aquele ponto fica a ~200 unidades,
        do lado do teleporte, e andar até ele é se afastar da porta.
        """
        if (pos is not None and mapa_hh.distancia(pos, mapa_hh.PONTO_DA_ENTRADA)
                > mapa_hh.MAP_DISTANCE_THRESHOLD
                and not self._chegar_perto_da_mutual()):
            return False
        return self.garantir_coordenada_da_entrada()

    # ==================================================================
    # A porta
    # ==================================================================

    def tentar_entrar_na_hh(self) -> bool:
        """Uma tentativa de entrar. Devolve se o comando/clique saiu.

        NÃO CONFIRMA A ENTRADA, e é deliberado: quem confirma é o laço da rotina,
        lendo a posição em fatias curtas. É o mesmo desenho da BC, e ele existe
        porque a vaga na instância é disputada -- dormir aqui esperando a troca
        de mapa é tempo em que ninguém está tentando de novo.

        O caminho é a MEMÓRIA: fala com o NPC pelo jogo (Interact) e manda o
        comando via ClientGate. O diálogo legado por imagem é só a RESERVA de
        quando a memória não consegue enviar (`PedidoDeEntrada.pedir`).
        """
        ctx = self.ctx
        if not self.na_posicao_de_clicar(
                mapa_hh.PONTO_DA_ENTRADA,
                tolerancia=mapa_hh.PRECISAO_NO_PONTO_DA_ENTRADA,
                o_que="entrar na HH"):
            return False

        if self.pedido.pedir(lambda: self._id_do_npc_entrada(ctx)):
            return True
        return self._entrar_legacy()

    def _id_do_npc_entrada(self, ctx) -> int | None:
        """Id do NPC 'Elite Axe Monk Soldier' na lista de entidades, ou None."""
        alvo = mapa_hh.NPC_DA_ENTRADA
        try:
            entidades = ler_entidades(ctx.memory)
            npcs = [e for e in entidades if not e.jogador and bool(e.nome.strip())]
            for e in entidades:
                if e.nome.strip() == alvo:
                    return e.id
            ctx.log.debug(
                "HH entidades: %d no total, %d NPCs/mobs; exemplos=%s",
                len(entidades), len(npcs),
                [e.nome for e in npcs[:8]])
        except Exception:
            pass
        return None

    def _id_do_npc_saida(self) -> int | None:
        """Id do NPC 'Servant Child' (saída da HH) na lista de entidades, ou None."""
        alvo = mapa_hh.NPC_DA_SAIDA
        try:
            entidades = ler_entidades(self.ctx.memory)
            for e in entidades:
                if not e.jogador and e.nome.strip() == alvo:
                    return e.id
            self.ctx.log.debug(
                "HH entidades: %d no total; exemplos=%s",
                len(entidades), [e.nome for e in entidades[:8]])
        except Exception:
            pass
        return None

    def _entrar_legacy(self) -> bool:
        if (self._ponto_npc_entrada is not None
                and self._ponto_link_entrada is not None
                and self._falhas_rapidas < FALHAS_ANTES_DE_REDESCOBRIR):
            return self._entrar_rapido()
        return self._entrar_descobrindo()

    def _entrar_descobrindo(self) -> bool:
        """A primeira tentativa: acha o NPC e o link por imagem e GUARDA os dois."""
        ctx = self.ctx
        ponto_npc = self._ponto_padrao_do_npc()
        if self.falar_com_npc(ponto_npc) is None:
            ctx.log.warning("Não abri o diálogo do %s", mapa_hh.NPC_DA_ENTRADA)
            return False

        if not self._ainda_estou_fora():
            self.fechar_dialogo()
            return False

        ponto_link = self.clicar_link(LINK_ENTRAR_HH)
        if ponto_link is None:
            self.fechar_dialogo()
            return False
        self.esperar_a_chegada(
            chegou=lambda: mapa_hh.esta_dentro_da_hh(ctx.memory.position()),
            teto=TETO_DA_ENTRADA_NA_REDESCOBERTA,
            passo=PASSO_DA_ESPERA_DA_ENTRADA,
            o_que="Entrada na HH (redescoberta)", em_disputa=True)

        self._ponto_npc_entrada = ponto_npc
        self._ponto_link_entrada = ponto_link
        self._falhas_rapidas = 0
        return True

    def _entrar_rapido(self) -> bool:
        """As seguintes: repete os dois cliques guardados, com o diálogo conferido.

        Cerca de 1 segundo por volta, contra 10 a 14 da redescoberta. Ver
        `bot/ui_do_jogo.py` para a conta inteira.
        """
        return self._abrir_dialogo_e_clicar(
            self._ponto_npc_entrada, self._ponto_link_entrada,
            "entrar na HH", esperar_depois=0.0,
            ainda_vale=self._ainda_estou_fora)

    def _ainda_estou_fora(self) -> bool:
        """Continuo do lado de fora da cave? Chamado ENTRE os dois cliques.

        =================================================================
        O BOT ENTRAVA E SAÍA NA MESMA VOLTA
        =================================================================

        Regra do usuário, 03/09/2026: *"se for Black Wind Camp Dungeon e X acima
        de 0 entrou na cave e precisa parar as tentativas na hora, pois no mesmo
        ângulo que entra, ele sai"*.

        O par de cliques não é atômico -- entre o direito e o do link há a
        espera do diálogo. Quando uma tentativa acertava, o personagem entrava,
        e a tentativa seguinte clicava com direito no mesmo ângulo: dentro da
        cave aquele ângulo é o NPC de SAÍDA. O diálogo abria (a conferência
        dizia "pode clicar") e o clique no link caía em "Leave Happiness Hall".

        A leitura é de MEMÓRIA -- uma coordenada -- e custa microssegundos. É o
        que torna barato perguntar entre dois cliques.

        SEM LEITURA, SEGUE. `esta_dentro_da_hh(None)` é False, e "não sei" não
        pode bloquear a entrada: bot mudo na porta é pior que o defeito.
        """
        if mapa_hh.esta_dentro_da_hh(self.ctx.memory.position()):
            self.ctx.log.info(
                "Entrei na cave entre os dois cliques -- PARO a tentativa aqui. "
                "Clicar no link agora seria clicar em sair.")
            return False
        return True

    def registrar_falha_de_entrada(self) -> None:
        """Uma tentativa rápida não entrou. Cinco seguidas mandam redescobrir."""
        self._falhas_rapidas += 1

    def esquecer_entrada(self) -> None:
        """Apaga as coordenadas aprendidas.

        Chamado quando o personagem SAI do lugar: a posição mudou, e um ponto de
        NPC velho aponta para o chão -- clicar no chão faz o personagem andar,
        saindo justamente da coordenada de onde a cave pode ser aberta.
        """
        self._ponto_npc_entrada = None
        self._ponto_link_entrada = None
        self._falhas_rapidas = 0

    # ==================================================================
    # A saída
    # ==================================================================

    def garantir_coordenada_da_saida(self) -> bool:
        """Põe o personagem em (527,124) ANTES de qualquer clique no NPC.

        Espelho de `garantir_coordenada_da_entrada`, e existe pelo mesmo motivo
        -- com uma consequência pior. Medido pelo usuário em 04/09/2026: há
        **outro NPC por perto**, e o clique de longe abre o diálogo DELE. O
        personagem então caminha até esse outro NPC, saindo do único ponto de
        onde o `Servant Child` é alcançável, e a saída deixa de acontecer.

        MIRA NO PONTO EXATO, E NÃO NA FOLGA DE QUEM CLICA: a régua aqui é
        `MIRA_NO_PONTO_DA_SAIDA` (0,9), porque em 122 saídas medidas parar em
        (527,124) falhou 0 de 50 vezes e parar em (527,123) -- uma unidade, que
        cabia na folga de 1,5 -- falhou 48 de 56. Andar essa unidade a mais é o
        conserto inteiro.
        """
        return self.encostar_no_ponto(
            alvo=mapa_hh.PONTO_DA_SAIDA,
            precisao=MIRA_NO_PONTO_DA_SAIDA,
            tentativas=TENTATIVAS_DE_POSICIONAR,
            segundos_por_tentativa=SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR,
            o_que=f"falar com o {mapa_hh.NPC_DA_SAIDA}",
        )

    def sair_pela_memoria(self) -> bool:
        """Sai de onde estiver, por comando. False = a rotina segue pelo NPC."""
        def fora() -> bool:
            pos = self.ctx.memory.position()
            return pos is not None and not mapa_hh.esta_dentro_da_hh(pos)
        return pedido_de_entrada.sair(self.ctx, CAVE_HH, "HH", fora)

    def tentar_sair_da_hh(self) -> bool:
        """Uma tentativa de sair pelo NPC. Devolve se o clique no link saiu.

        Ordem:

          1. MEMÓRIA: ClientGate interact no Servant Child (abre o diálogo sem
             imagem) + clicar_link no link de saída.
          2. LEGADO: `falar_com_npc` (imagem) + `clicar_link` (caminho atual).

        Quem confirma a saída é o laço da rotina, lendo a posição -- igual à
        entrada.
        """
        ctx = self.ctx
        # NÃO SE CLICA DE FORA DO PONTO. É a mesma regra da entrada, e aqui ela
        # protege de um erro pior: o clique de longe pega OUTRO NPC.
        if not self.na_posicao_de_clicar(
                mapa_hh.PONTO_DA_SAIDA,
                tolerancia=mapa_hh.PRECISAO_NO_PONTO_DA_SAIDA,
                o_que="sair da HH"):
            return False

        # 1. MEMÓRIA: ClientGate interact + clicar_link.
        if USE_FAUSTO_LOGIC:
            npc_id = self._id_do_npc_saida()
            if npc_id is not None:
                gate, _erro = get_gate(self.ctx.pid)
                if gate is not None:
                    if clientgate_interagir(gate, ctx, npc_id,
                                            "saída da HH"):
                        if self.clicar_link(LINK_SAIR_HH) is not None:
                            log_success_once_per_run(
                                ctx,
                                "HH saída: ClientGate interact (npc_id=%s)",
                                npc_id)
                            return True
                        self.fechar_dialogo()

        # A RESERVA POR CLIQUE É EXATA (item 8, 15/11/2026): a folga de
        # `PRECISAO_NO_PONTO_DA_SAIDA` é do ClientGate; o clique de imagem volta
        # à mira de 0,9 da coordenada.
        if not self.garantir_coordenada_da_saida():
            return False

        # 2. LEGADO (imagem): `falar_com_npc` + `clicar_link`.
        #
        # COM ANEL DE TENTATIVA em volta da mira medida (`core/halo.py`).
        #
        # Relato do usuário, 09/09/2026: o clique direito da saída *"às vezes
        # falha, acredito que por uma pequena diferença de posicionamento"*. É o
        # preço da folga de `PRECISAO_NO_PONTO_DA_SAIDA` (1,5 unidades de
        # mundo): dentro dela o NPC ainda passeia dezenas de pixels na tela, e
        # uma mira de um ponto só cai ao lado dele de vez em quando.
        #
        # AQUI E NÃO EM `falar_com_npc` PARA TODO MUNDO: a saída acontece uma
        # vez por run, com a cave vazia e ninguém disputando -- é onde um punhado
        # de cliques a mais não custa nada. A rajada de entrada é o oposto
        # (centenas de tentativas por minuto), e ligá-lo lá seria multiplicar o
        # trabalho de um caminho que já funciona.
        if self.falar_com_npc(ctx.coords.hh_exit_npc,
                              halo_px=halo.PASSO_DO_HALO) is None:
            ctx.log.warning("Não abri o diálogo do %s", mapa_hh.NPC_DA_SAIDA)
            return False

        # SEM O SONO CEGO DE 0,75 s (achado P1, 29/09/2026): o `esperar_sair`
        # que vem depois PERGUNTA pela posição, com teto de `TETO_DA_SAIDA`.
        # Medido em 28-29/09: 325 de 325 saídas confirmadas em <= 1 ms DEPOIS
        # dos 0,75 s, então a troca de mapa cabe inteira no teto de 3 s.
        if self.clicar_link(LINK_SAIR_HH) is None:
            ctx.log.warning(
                "O diálogo do %s abriu mas não achei o link %r",
                mapa_hh.NPC_DA_SAIDA, LINK_SAIR_HH)
            self.fechar_dialogo()
            return False
        return True

    def esperar_sair(self) -> bool:
        """Espera posição conhecida fora da HH depois do clique no link.

        A régua é a POSIÇÃO virar a de fora da cave, e não o nome do lugar: o
        Lua usa o mesmo par (`farmer.exitCave`), e a coordenada é a leitura que
        nunca falhou nos logs.
        """
        def fora() -> bool:
            pos = self.ctx.memory.position()
            return pos is not None and not mapa_hh.esta_dentro_da_hh(pos)

        return self.esperar_a_chegada(
            chegou=fora,
            teto=TETO_DA_SAIDA,
            passo=PASSO_DA_ESPERA_DA_ENTRADA,
            o_que="Saída da HH",
        )

    def esperar_entrar(self) -> bool:
        """Espera a troca de mapa depois do clique. Sai no instante em que entra."""
        return self.esperar_a_chegada(
            chegou=lambda: mapa_hh.esta_dentro_da_hh(self.ctx.memory.position()),
            teto=TETO_DA_ENTRADA,
            passo=PASSO_DA_ESPERA_DA_ENTRADA,
            o_que="Entrada na HH",
            em_disputa=True,
        )
