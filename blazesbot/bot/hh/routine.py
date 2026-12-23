"""A rotina da HH: quatro bosses em sequência, e o reset que os faz renascer.

=========================================================================
O CICLO
=========================================================================

    SITUAR ............ onde estou? Dentro da cave, na porta, ou em Stone City?
    PREPARAR .......... câmera, CAP e montaria. NADA que exija estar a pé
    ATE_A_PORTA ....... Fay -> West Suburb -> Mutual -> (-342,-288), e o PET
    ENTRAR ............ o time é montado AQUI, e a porta é disputada
    PREPARAR_DENTRO ... poção, buffs, pet, comida, montaria -- nesta ordem
    ATE_O_BOSS ........ um trecho de waypoints; repete para os 4 bosses
    BOSS .......... luta, loot
    SAIR .......... pelo NPC, de volta para fora
    MANUTENCAO .... vender, deletar, desfazer e refazer o time
    RECUPERAR ..... morreu ou algo saiu do roteiro

FORA DA CAVE NÃO SE PREPARA NADA que dependa de estar a pé. É regra do
usuário (03/09/2026) e é o que a BC já faz: buff, poção e comida de pet moram no
`PREPARAR_DENTRO`, depois que a instância abriu. A única exceção é o PET, que é
conferido uma vez ao CHEGAR na porta -- e conferido de novo lá dentro, porque a
tela de carregamento é justamente onde ele some.

A DIFERENÇA DE FORMA CONTRA A BC é que os quatro bosses são um LAÇO sobre
`mapa_hh.TRECHOS_DOS_BOSSES`, e não quatro pares de estados. Acrescentar um
quinto boss é uma linha de dados, não dois estados novos e mais um `if`.

=========================================================================
O RESET -- REGRA DO JOGO, NÃO DO BOT
=========================================================================

Sem desfazer e refazer o time, os bosses NÃO RENASCEM e a run seguinte não tem o
que matar. Dois modos, e a diferença é o que a segunda conta faz depois de entrar:

    "solo"   a conta de reset aceita o convite, o personagem entra, o time é
             DESFEITO e a cave é feita sozinha. A reset nunca entra. É
             exatamente o que a BC já faz.

    "fada"   AS DUAS entram. A Fada acompanha e cura. O desfaz-refaz acontece
             FORA, depois de sair -- e só então dá para entrar de novo.

O modo muda ONDE o ciclo de time acontece, não o que ele é: em "solo" ele fecha
no `ENTRAR`; em "fada", no `MANUTENCAO`. Ver `docs/decisoes/hh.md`, seção 4.

=========================================================================
NADA AQUI É MOTOR
=========================================================================

Andar é `bot/navegacao.py`, lutar é `bot/combate.py`, operar janela é
`bot/ui_do_jogo.py`, vender é `VendorService`, catar é `core/catador.py`,
deletar é `bot/app/deletador.py`, o pet é `core/pet.py`, o time é
`bot/team.py` e a coordenação com a Fada é o `bot/mural.py`. Esta rotina é a
ORDEM em que essas coisas acontecem nesta cave, e mais nada.
"""
from __future__ import annotations

import time
from enum import Enum, auto

from ...config import CAVE_HH, MODO_FADA_DA_HH
from ...core import catador, esconder_jogadores, logmodo
from ...core.caixas_do_reviver import ok_da_caixa_de_reviver
from ...core.client_gate import reset_success_log_for_run
from ...core.loot_do_boss import catar_os_cadaveres
from ...core.pet import invocar_se_caiu
from ...core.rota import RAIO_DA_AREA
from ...core.vision import capture_window
from .. import caminho_do_jogo, mana_da_cave, mural, pedido_de_entrada, zoom_do_minimapa
from ..context import BotContext, FarmDesligado, StopRequested
from ..esconder import EsconderOsJogadores
from ..espera_do_reseter import esperar_o_reseter
from ..navegacao import Navigator
from ..rotina_de_cave import UMA_HORA_SEM_FECHAR_RUN, RotinaDeCave
from ..team import TeamService
from . import bosses, dupla, mapa_hh
from .combate import CombateHH
from .cura_entre_bosses import CuraEntreBosses, PocaoNaPorta
from .entrada import EntradaDaHH, etapa_conferida
from .manutencao import ManutencaoDaHH
from .mob_ocioso import alvo_parado_da_hh
from .ponto_do_boss import VETOS_ANTES_DE_DESISTIR, do_trecho, verificar_morte_do_boss
from .progresso import ProgressoDaCave
from .vendedor import VendedorDaHH

# ---------------------------------------------------------------------------
# Tempos e tetos
# ---------------------------------------------------------------------------

# Teto da rajada de tentativas de entrar. UMA HORA, e é o número do BC.
#
# Não é generosidade: a instância pode estar cheia, e desistir devolve o
# personagem para o começo do ciclo sem ter feito nada. Uma hora de tentativa
# custa quase zero (a tentativa é clique e leitura de memória) e ainda entra;
# desistir em 5 minutos custa a run inteira. Regra do usuário, 03/09/2026:
# *"tem que ficar fazendo as tentativas para entrar, como é feito em BC, pois
# são várias e várias tentativas até conseguir entrar"*.
MAX_SEGUNDOS_NA_PORTA = 1 * 60 * 60.0

# Entre uma tentativa de entrada e a seguinte. É o RESTO do orçamento da
# disputa, não um gasto: a tentativa em si (dois cliques mais a confirmação
# curta) é que leva o tempo. 0,025 -> 0,02 em 12/11/2026 (usuário): os 20 ms
# do CaveEnter do FaustoBot. Ganho NÃO medido; ver `docs/decisoes/hh.md`.
ENTRE_TENTATIVAS_DE_ENTRAR = pedido_de_entrada.ENTRE_PEDIDOS

# De quanto em quanto tempo a disputa escreve uma linha no log. Era a cada 15
# tentativas; com o ClientGate isso dava uma linha a cada ~3 s (773 em 37 min,
# 13/11/2026). Por tempo, o volume não cresce com a cadência; a linha traz N e T.
SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA = pedido_de_entrada.SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA

# Teto de um trecho de waypoints até um boss. O trecho mais longo tem 22
# waypoints; com montaria isso é bem menos de um minuto.
MAX_SEGUNDOS_POR_TRECHO = 5 * 60.0

# Quanto esperar entre estados DENTRO da cave.
#
# Curto de propósito: lá dentro os mobs vêm atrás, e folga de tempo é dano
# tomado. Fora: 0,15 s como a BC (era 0,4 sem medição; hh.md, 07/11/2026).
PASSO_DENTRO_DA_CAVE = 0.05
PASSO_FORA_DA_CAVE = 0.15

# Quanto esperar, num ponto de batalha, para a flag de combate LIGAR.
#
# Número do usuário, 03/09/2026: *"sempre que tiver em um waypoint de ataque
# deve esperar no máximo 5 segundos para entrar em batalha, caso não entre em
# batalha pode continuar para os próximos waypoints"*. E ele confirmou que vale
# no ponto do BOSS também.
#
# É O QUE TORNA BARATO REFAZER UM TRECHO JÁ LIMPO -- e é por isso que existe.
# Depois de uma morte o bot volta pelo começo da perna; num ponto onde não
# sobrou nada, cinco segundos de silêncio dizem "aqui já foi" e ele segue.
#
# O QUE ISSO CUSTA, e está escrito para aparecer no log quando acontecer: um
# boss VIVO que demore mais de 5 s para agredir é pulado, e a run perde esse
# boss. O usuário foi avisado e escolheu assim -- ver `docs/decisoes/hh.md`.
SEGUNDOS_PARA_ENGAJAR = 5.0

# Teto para conseguir sair da cave pelo NPC.
#
# Bem menor que o da ENTRADA (uma hora) porque a natureza é outra: entrar
# disputa vaga com outros jogadores e depende deles saírem; sair não depende de
# ninguém -- se não sai, é o clique que está errando o NPC, e insistir cinco
# minutos já dá dezenas de tentativas. Passou disso, RECUPERAR se situa de novo.
MAX_SEGUNDOS_PARA_SAIR = 5 * 60.0

# Entre uma tentativa de sair e a seguinte. Maior que o da entrada porque cada
# tentativa aqui inclui um diálogo inteiro (abrir, achar o link, clicar), e não
# dois cliques guardados.
ENTRE_TENTATIVAS_DE_SAIR = 1.0

# Quanto o personagem pode estar longe do ponto do boss e ainda contar como
# "no ponto".
#
# MESMO VALOR DO BC (`routine.TOLERANCIA_DO_PONTO_DO_BOSS`), e pelo mesmo
# motivo: o pathfinding para onde para, e exigir a coordenada exata faria o bot
# voltar a andar por uma unidade de arredondamento.
TOLERANCIA_DO_PONTO = 15


# O botão "Pick up all" (template, limiar, busca) mora em `core/catador.py`
# desde 30/09/2026 (T3-05): era a mesma cópia da BC, já divergida.


class State(Enum):
    SITUAR = auto()
    PREPARAR = auto()
    ATE_A_PORTA = auto()
    ENTRAR = auto()
    PREPARAR_DENTRO = auto()
    ATE_O_BOSS = auto()
    BOSS = auto()
    SAIR = auto()
    MANUTENCAO = auto()
    RECUPERAR = auto()


# Estados que acontecem DENTRO da instância, com os mobs vindo atrás.
ESTADOS_DENTRO_DA_CAVE = frozenset({
    State.PREPARAR_DENTRO, State.ATE_O_BOSS, State.BOSS, State.SAIR})


class HHRoutine(RotinaDeCave):
    """Executa ciclos de boss-rush na HH até parada ou desconexão.

    O LAÇO é o de `bot/rotina_de_cave.py`, comum às duas caves. Daqui saem o
    que ele pergunta (os atributos abaixo) e o que é regra da HH (os ganchos
    `_anunciar_a_largada`, `_antes_do_laco` e `_a_cada_volta`).
    """

    NOME = "HH"
    CAVE = CAVE_HH
    TETO_SEM_FECHAR_RUN = UMA_HORA_SEM_FECHAR_RUN
    LARGADA = "largada da HH"
    PASSO_DENTRO = PASSO_DENTRO_DA_CAVE
    PASSO_FORA = PASSO_FORA_DA_CAVE
    ESTADO_INICIAL = State.SITUAR
    ESTADO_DE_RECUPERAR = State.RECUPERAR
    ESTADOS_DENTRO_DA_CAVE = ESTADOS_DENTRO_DA_CAVE
    ESTADOS_DE_BOSS = frozenset({State.BOSS})   # e o último trecho: ver a base

    def __init__(self, ctx: BotContext) -> None:
        self.ctx = ctx
        self.nav = Navigator(ctx, mapa_hh)
        self.combat = CombateHH(ctx, self.nav)
        self.pocao_na_porta = PocaoNaPorta(ctx)
        self.cura = CuraEntreBosses(ctx, self.combat,
                                    self._matar_ate_sair_de_batalha)
        # Rollbacks seguidos no trecho atual. Ver `_do_boss`.
        self._vetos_de_rollback, self.fui_buscar = 0, ""   # ver `bosses.resolver_o_silencio`
        self._boss_caiu = False   # lido em `_lutar_no_ponto`, usado no veredito
        self._onde_a_luta_acabou: tuple[int, int] | None = None   # idem
        self._recuar_no_trecho = False   # ver `_rota_pelo_boss_anterior`
        # LIGA O PORTÃO DA MONTARIA NO COMBATE, e esta linha faltava.
        #
        # Em batalha o jogo RECUSA montar, e o portão insiste sem teto. Sem esta
        # ligação `_diagnosticar_o_portao` lia a flag, concluía "estou em
        # batalha" e só sabia dizer *"não tenho destravamento ligado; sigo
        # insistindo"* -- o bot ficava apertando a tecla da montaria contra uma
        # recusa do jogo até os mobs morrerem por conta própria.
        #
        # Medido no log de 03/09/2026, 23:44: **41 segundos** parado no meio da
        # cave, com o trem de mobs em cima. É o mesmo defeito que custou 24
        # minutos à BC em 31/08 e que a linha gêmea (`bc/routine.py`) conserta
        # lá desde então.
        #
        # A ROTINA É QUEM PODE FAZER A LIGAÇÃO: `combate` já importa
        # `navegacao`, e o contrário faria ciclo.
        # O DESTRAVAMENTO PASSA PELA MIRA NA HH, e é por isso que o gancho
        # aponta para um método daqui e não direto para o motor: a coreografia
        # de `limpar_o_combate` é compartilhada com o BC e não pode ganhar um
        # F1 que só a HH pediu.
        self.nav.destravar_o_combate = self._destravar_o_combate
        # E TAMBÉM QUANDO O TRAJETO TRAVA -- isto é decisão DESTA cave.
        #
        # Regra do usuário, 04/09/2026: *"é importante não deixar ficar sem
        # progresso, arranjar uma forma de continuar a cave, mas sem pular a
        # morte dos boss, pois aqui em HH, junto com os boss, tem vários mobs
        # que precisam ser mortos"*. Matar é continuar.
        #
        # O BC NÃO LIGA ESTE, e a diferença é regra dele: nunca sair da montaria
        # antes do waypoint dos Gun Witch. Ver `bot/navegacao.py`, o bloco dos
        # dois ganchos.
        self.nav.matar_quando_o_trajeto_trava = (
            self._matar_ate_sair_de_batalha)
        # CONGELAMENTO DO PERSONAGEM: mexer na montaria força o servidor a
        # reagir. Só a HH liga -- no BC nunca aconteceu em run nenhuma. Ver
        # `docs/decisoes/hh.md` §23.
        self.nav.congelamento.ligado = True
        self.ui = EntradaDaHH(ctx, self.nav)
        self.vendedor = VendedorDaHH(ctx, self.nav)
        # O QUE ACONTECE FORA DA CAVE, entre uma run e a seguinte: descarte do
        # lixo e venda. Mora em `hh/manutencao.py` -- são decisões que não
        # falam com a máquina de estados nem sabem em que trecho a run parou.
        self.manutencao = ManutencaoDaHH(ctx, self.vendedor)
        # O F12 PRESO, em `bot/esconder.py`. A HH só segurava a tecla durante a
        # rajada da porta -- e soltava depois. §31.
        self.esconder = EsconderOsJogadores(ctx)
        self.team = TeamService(
            ctx, nick_do_reset=lambda: ctx.settings.reset_nick)
        self.state = State.SITUAR
        # O PROGRESSO DOS TRECHOS TEM DONO, e é `hh/progresso.py`.
        #
        # Eram três campos soltos aqui (`_trecho`, `_trechos_feitos`,
        # `_run_em_andamento`), lidos e escritos em seis lugares sem nenhum que
        # declarasse "a run começou" ou "acabou" -- e foi dessa dispersão que
        # nasceu o `IndexError` em SITUAR de 05/09/2026.
        self.progresso = ProgressoDaCave(len(mapa_hh.TRECHOS_DOS_BOSSES), f"data/hh_progresso/{ctx.account_login}.json")
        self._voltas_no_estado = 0
        self._ultimo_estado: State | None = None
        # Se a morte desta vez já foi contada no placar.
        self._contou_a_morte = False

    # ==================================================================
    # O laço é o de `bot/rotina_de_cave.py`; aqui, os ganchos da HH
    # ==================================================================

    def _anunciar_a_largada(self) -> None:
        ctx = self.ctx
        ctx.log.info(
            "Iniciando HH (Black Wind Camp Dungeon) | reset: %s (%s) | "
            "montaria %s%% | venda a partir do slot %s",
            ctx.settings.hh.modo_do_reset,
            ctx.settings.reset_nick or "sem conta de reset",
            ctx.settings.mount_speed_pct,
            ctx.settings.hh.vendor.sell_start_slot,
        )

    def _antes_do_laco(self) -> None:
        # LIGAR A HH ZERA A LIMPA DA LARGADA. A rotina é guardada pelo
        # supervisor e sobrevive a desligar/ligar o farm; sem isto, só a
        # primeira largada da sessão limpava a bolsa.
        self.manutencao.a_hh_comecou()

    def _a_cada_volta(self) -> None:
        self._contar_a_volta()
        pos = self.ctx.memory.position()   # fora da cave não se cura: `_do_recuperar`
        self.nav.cuidar_da_vida_no_trajeto = mapa_hh.posicao_esta_na_caixa_da_hh(pos)

    def _janela_de_venda(self):
        return self.vendedor

    def _fora_da_rota(self) -> bool | None:
        """Etapa "longe" (nem dentro, nem na porta, nem depois do teleporte) e
        fora de Stone City. Nome ilegível não decide."""
        from ...core.stone_city import esta_em_stone_city

        pos, nome = self.ctx.memory.position(), caminho_do_jogo.nome_do_lugar(self.ctx)
        if not nome:
            return None
        return (mapa_hh.etapa_pelo_lugar(nome, pos) == mapa_hh.ETAPA_LONGE
                and not esta_em_stone_city(pos, nome))

    def _guard(self) -> None:
        """A parada e a queda respondem ENTRE estados, sempre."""
        self.ctx.raise_if_stopped()
        self.ctx.wait_if_paused()
        self.ctx.check_watchdog()

    def _contar_a_volta(self) -> None:
        """Quantas voltas seguidas no mesmo estado.

        Um estado que não avança não é erro por si -- a porta da cave é
        disputada e repetir ali é o normal. Hoje o contador só serve para o
        aviso de HH sem conta de reset sair uma vez por estado
        (`_garantir_o_time`). (S11-03: prometia um log que não existe.)
        """
        if self.state is self._ultimo_estado:
            self._voltas_no_estado += 1
        else:
            self._voltas_no_estado = 0
            self._ultimo_estado = self.state

    def _ir_para(self, estado: State, motivo: str = "", *args: object) -> None:
        if motivo:
            self.ctx.log.info("HH: " + motivo, *args)
        self.state = estado

    def _falhar(self, mensagem: str, *args: object,
                proximo: State = State.RECUPERAR) -> None:
        self.ctx.log.warning("HH: " + mensagem, *args)
        self._falhou = True   # a bolinha amarela: `RotinaDeCave._apurar_o_problema`
        self.state = proximo

    # ==================================================================
    # SITUAR -- onde estou?
    # ==================================================================

    def _do_situar(self) -> None:
        """Descobre em que ponto do ciclo a conta está, e entra por ali.

        QUEM RESPONDE É `mapa_hh.etapa_pelo_lugar`, lendo NOME e COORDENADA
        juntos -- a regra da verificação dupla que o usuário pediu em
        04/09/2026. As quatro etapas e o porquê de cada régua estão lá; aqui só
        se obedece.

        SEM LEITURA DE POSIÇÃO NÃO SE DECIDE NADA: sem saber onde está, qualquer
        escolha é chute, e chute aqui significa clicar no NPC errado ou andar
        para o lado oposto. Espera a leitura voltar.

        O NOME, ESSE, PODE FALTAR. Ele só refina o lado de FORA (já passei do
        teleporte?), e o desfecho de não saber é a viagem completa -- que
        funciona de qualquer lugar. Bloquear por falta de nome seria trocar uma
        viagem a mais por uma conta parada.
        """
        ctx, self.nav._exigir_montaria = self.ctx, True  # relogin/RECUPERAR: monta
        pos = ctx.memory.position()
        if pos is None:
            ctx.log.info("HH: sem leitura de posição; aguardando para me situar")
            ctx.tick(1.0)
            return

        etapa = etapa_conferida(ctx, pos, self.progresso.em_andamento)  # o LW é igual

        if etapa == mapa_hh.ETAPA_DENTRO:
            self._retomar_dentro_da_cave(pos)
            return

        self._ir_para(State.PREPARAR, "%s (%s); preparando", etapa, pos)

    def _retomar_dentro_da_cave(self, pos: tuple[int, int]) -> None:
        """Já estou dentro: descobre por qual trecho continuar.

        =================================================================
        O TRECHO EM ANDAMENTO GANHA DA DISTÂNCIA
        =================================================================

        Quem morre no trecho 3 revive no começo da cave, e dali um waypoint do
        trecho 1 fica mais perto que qualquer coisa do 3 -- os quatro trechos se
        cruzam no mapa. Escolher pela distância refaria os bosses já mortos, e
        encontraria as salas vazias: o reset só acontece na SAÍDA.

        Então a distância só decide quando NÃO HÁ run em andamento, que é o caso
        de abrir o bot com o personagem já dentro da cave. Nesse caso ele não
        tem como saber o que já foi feito, e os 5 s de espera em cada ponto de
        batalha (`SEGUNDOS_PARA_ENGAJAR`) é que resolvem: ponto limpo não
        engaja, e o bot segue.
        """
        if self.progresso.em_andamento:
            # ===========================================================
            # "TODOS OS TRECHOS FEITOS" É UM ESTADO LEGÍTIMO
            # ===========================================================
            #
            # `_avancar_o_trecho` deixa `_trecho == len(TRECHOS)` no intervalo
            # entre matar o último boss e sair da cave. Nesse intervalo não há
            # trecho para retomar -- há uma SAÍDA pendente.
            #
            # Sem este ramo a linha de baixo indexava a tupla fora do fim e
            # estourava `IndexError`. Medido no log de 05/09/2026: o usuário
            # desligou a HH às 20:02:14 com "os quatro feitos, saindo" e religou
            # às 20:02:35 -- SITUAR estourou ONZE vezes em dez segundos, cada
            # uma virando `exceção em SITUAR` -> RECUPERAR -> SITUAR.
            #
            # POR QUE O ESTADO ATRAVESSA O DESLIGA/LIGA: a rotina é guardada em
            # `supervisor._rotina_da_hh` de propósito -- recriá-la a cada volta
            # do laço externo faria a run voltar ao primeiro boss. O preço é que
            # `_trecho` sobrevive, e quem lê tem de estar preparado.
            if self.progresso.acabou():
                self._ir_para(
                    State.SAIR,
                    "de volta DENTRO da cave em %s; os %s trechos já estão feitos -- o que falta é sair",
                    pos, self.progresso.total)
                return

            rotulo = mapa_hh.TRECHOS_DOS_BOSSES[self.progresso.trecho][0]
            self._ir_para(
                State.PREPARAR_DENTRO,
                "de volta DENTRO da cave em %s; a run continua no trecho do %s (%s de %s já feitos)",
                pos, rotulo, self.progresso.feitos, self.progresso.total)
            return

        melhor, menor = 0, float("inf")
        for i, (_rotulo, caminho, _ponto) in enumerate(mapa_hh.TRECHOS_DOS_BOSSES):
            _indice, dist = mapa_hh.mais_proximos(pos, caminho)[0]
            if dist < menor:
                melhor, menor = i, dist

        self.progresso.pular_para(melhor)
        rotulo = mapa_hh.TRECHOS_DOS_BOSSES[melhor][0]
        # PASSA PELO PREPARO, e não direto para o trecho. Quem chega aqui ou
        # morreu e reviveu dentro, ou abriu o bot com a run em andamento -- nos
        # dois casos a vida, os buffs e o pet estão em estado desconhecido, que é
        # exatamente o que o preparo resolve. E ele começa curando.
        self._ir_para(
            State.PREPARAR_DENTRO,
            "já estou DENTRO da cave em %s; retomando no trecho do %s (waypoint a %.0f unidades)",
            pos, rotulo, menor)

    # ==================================================================
    # PREPARAR -- pet, buffs, poção, cap, montaria
    # ==================================================================

    def _do_preparar(self) -> None:
        """FORA DA CAVE SÓ ACONTECE O QUE NÃO DÁ PARA FAZER DENTRO.

        =================================================================
        O QUE SAIU DAQUI, E POR QUÊ
        =================================================================

        Regra do usuário, 03/09/2026: *"o uso de SS, o uso de buff, o uso de
        poção de cura, qualquer coisa que precisar é só depois que entrar na
        cave e não fora, como é feito no bot BC"*. É a mesma regra que a
        Bewitcher Cave já seguia desde 25/08/2026 -- ver `bc.routine._do_preparar_dentro`.

        Buff, poção e comida de pet foram para `_do_preparar_dentro`. Os dois
        motivos são medidos e valem igual aqui:

          * TUDO ISSO EXIGE ESTAR A PÉ, e montado o jogo IGNORA a tecla sem
            devolver erro -- o bot "aperta e nada acontece". Desmontar no meio
            do trajeto custa a descida, a ação e a remontagem.
          * ENTRAR É DISPUTADO e pode levar até uma hora de tentativa. Nesse
            intervalo o personagem regenera de graça: curar antes é gastar
            poção que a espera ia devolver.

        FICA AQUI: a câmera e a montaria para viajar. A VENDA SAIU daqui em
        09/09/2026 -- ela tem dois gatilhos, e nenhum é este. Ver §27.
        O PET é OLHADO em `_do_ate_a_porta` -- única verificação que acontece
        fora, e só ao CHEGAR na porta (regra do usuário na mesma data). Quem o
        invoca é `_do_preparar_dentro`: invocar é desmontar.
        """
        ctx = self.ctx

        # A CÂMERA NA POSE PADRÃO, e é a primeira coisa do preparo.
        #
        # Mesma exigência da BC (`BossRushRoutine._do_preparar`): todo clique de
        # NPC e todo clique de minimapa deste ecossistema é POSICIONAL na cena
        # 3D. Com a câmera fora do padrão, a coordenada certa aponta para o lugar
        # errado -- e o bot em Lua sabia disso, chamava `setCamera(380, 0, 40)`
        # no começo de cada run. A diferença é que aqui a pose é lida da memória
        # e conferida (`Memory.camera_na_pose_certa`), em vez de escrita às
        # cegas sobre um ponteiro resolvido no início do script.
        ctx.apply_camera()

        # MONTARIA PARA VIAJAR. A regra do usuário é curta: *"a montaria você
        # irá sempre que precisar, dentro e fora da cave"* -- e só desce para
        # atacar. Aqui é o começo de um trajeto, então sobe.
        self.nav.garantir_montaria_para_andar("ir até a porta da HH")

        self._ir_para(State.ATE_A_PORTA, "indo para a porta da cave")


    # ==================================================================
    # ATE_A_PORTA
    # ==================================================================

    def _do_ate_a_porta(self) -> None:
        """Stone City -> West Suburb -> a coordenada de conversa.

        JÁ ESTAR NA PORTA É O CASO NORMAL a partir da segunda run: sair da cave
        devolve o personagem ali perto. Conferir antes evita uma viagem inteira
        (dois painéis e um teleporte) para chegar onde já se está.
        """
        ctx = self.ctx
        pos = ctx.memory.position()
        etapa = mapa_hh.etapa_pelo_lugar(caminho_do_jogo.nome_do_lugar(ctx), pos)

        # NA PORTA OU PERTO DELA SÓ SE VOLTA À PORTA (usuário, 31/10/2026): a falha
        # tenta de novo DAQUI, nunca pelos arredores do teleporte nem pela Fay.
        if etapa in (mapa_hh.ETAPA_NA_PORTA, mapa_hh.ETAPA_PERTO_DA_CAVE):
            chegou = self.ui.voltar_para_a_porta(pos)
        else:
            # O TELEPORTE DA FAY SÓ SE EU AINDA NÃO PASSEI POR ELE: estando onde
            # ela deposita, ou mais perto, quem responde é o NOME do lugar e não o
            # X e Y. Refazer o teleporte dali levaria o personagem de volta para
            # Stone City, para LONGE da cave. Ver `docs/decisoes/hh.md` §17.
            if etapa != mapa_hh.ETAPA_NA_VIZINHANCA:
                # A FAY SÓ EXISTE EM STONE CITY: fora dela, pedra de volta ou desliga.
                self._voltar_a_rota_na_largada()
                if not self.ui.viajar_para_a_hh():
                    self._falhar("não consegui viajar para a HH")
                    return
            chegou = self.ui.ir_ate_o_npc_da_hh()
        if not chegou:
            self._falhar("%s: não cheguei na porta da cave", etapa)
            return

        self._vender_e_limpar_na_largada()
        self._conferir_o_pet_na_porta()
        self._ir_para(State.ENTRAR, "na porta da cave")

    def _vender_e_limpar_na_largada(self) -> None:
        """Na porta, ANTES da rajada: vende, apaga o lixo e VOLTA para a entrada.

        A ORDEM É A DE §25 (vender e depois deletar) e o MOMENTO é o de §27: o
        ponto de venda fica a ~6 unidades da porta, então este é o único
        instante em que o personagem está a um passo dele e ainda não começou a
        disputar vaga na instância.

        A VOLTA NÃO É ENFEITE (§29): vende em (-343,-294), entra em (-342,-288),
        e `tentar_entrar_na_hh` recusa o clique de fora da entrada. É barata --
        `encostar_no_ponto` sai na hora se já estiver dentro da folga.
        """
        self.manutencao.vender_ao_comecar()
        self.manutencao.descartar_o_lixo_ao_comecar()
        if not self.ui.garantir_coordenada_da_entrada():
            self.ctx.log.warning(
                "HH: vendi mas não voltei para %s; a rajada de entrada vai "
                "recusar o clique até eu chegar lá.", mapa_hh.PONTO_DA_ENTRADA)

    def _conferir_o_pet_na_porta(self) -> None:
        """OLHA o pet na porta e ANOTA. Não invoca, porque invocar é desmontar.

        Regra do usuário, 03/09/2026: *"o pet também pode verificar fora da
        cave, mas só ao chegar na frente da cave, antes não precisa"*. A
        verificação continua; o que saiu foi a AÇÃO.

        POR QUE SÓ OLHAR (13/09/2026): invocar exige estar a pé, então este
        método descia, invocava e subia de novo -- 17 vezes no log de 11/09,
        sempre logo depois da venda. E não se perde nada: `_do_preparar_dentro`
        confere o pet assim que a instância abre, num desmonte que ele já paga
        pelos buffs. Avisa aqui, conserta no ponto seguro -- o padrão de
        `Navigator._vigiar_o_pet`. Ver `docs/decisoes/hh.md` §34.
        """
        ctx = self.ctx
        if not ctx.settings.pet.summon_on_login:
            return
        if ctx.memory.pet_active() is False:
            ctx.log.info(
                "HH: o pet está caído na porta. NÃO desço da montaria para "
                "invocá-lo aqui -- isso fica para o preparo dentro da cave, "
                "que já desmonta para os buffs.")

    # ==================================================================
    # ENTRAR -- a vaga é disputada
    # ==================================================================

    def _do_entrar(self) -> None:
        """Monta o time, tenta entrar em rajada, e confirma pela POSIÇÃO.

        O TIME É MONTADO AQUI, não antes: mexer na lista no meio do caminho não
        adianta e o convite podia expirar durante o teleporte.

        F12 PRESO DURANTE A RAJADA. Daqui saem cliques na cena 3D disputando a
        vaga, e um jogador parado na frente do NPC engole todos eles.

        =================================================================
        A RAJADA É A DO BC, E A FORMA DELA É O PONTO
        =================================================================

        Regra do usuário, 03/09/2026: *"tem que ficar fazendo as tentativas para
        entrar, como é feito em BC, pois são várias e várias tentativas até
        conseguir entrar, pois pode estar cheio a cave"*.

        Quatro coisas vieram de lá, e cada uma resolve um jeito de a disputa
        fracassar:

          * TETO DE UMA HORA em vez de cinco minutos. Desistir devolve o
            personagem ao começo do ciclo sem ter feito nada.
          * CONFIRMAÇÃO CURTA (0,12 s, ver `entrada.TETO_DA_ENTRADA`) em vez de
            dois segundos. Enquanto o bot esperava, ninguém estava tentando.
          * VOLTAR À COORDENADA quando o personagem deriva. Fora do ponto de
            conversa todo clique erra o NPC, e cada erro empurra mais.
          * REDESCOBRIR SÓ NA FALHA MECÂNICA. Instância cheia é a razão normal
            de não entrar; redescobrir por causa dela custaria segundos por
            tentativa.

        E o fracasso do teto volta para `ATE_A_PORTA`, não para `RECUPERAR`:
        uma hora na porta sem entrar não é queda nem morte -- é a cave cheia, e
        a resposta certa é refazer o caminho e tentar de novo.
        """
        ctx = self.ctx
        if not self._garantir_o_time():
            return

        reset_success_log_for_run(ctx)
        self.ui.preparar_entrada()
        comeco = time.time()
        limite = comeco + MAX_SEGUNDOS_NA_PORTA
        tentativa, proxima_linha = 0, comeco + SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA

        # REAFIRMA A TECLA PRESA -- o mesmo que o BC faz antes de cada
        # tentativa de entrada. Tecla fisicamente presa repete sozinha, e
        # reafirmar é o que devolve o esconder depois de um relogin (janela
        # E REAFIRMA antes da rajada, como o BC faz. §31.
        self.esconder.prender("entrar na HH")

        # nova, estado zerado). Ver `esconder_jogadores.prender_a_tecla`.
        esconder_jogadores.prender_a_tecla(
            ctx.settings.keys.hide_players, ctx.segurar_para_sempre, ctx.log)

        with esconder_jogadores.segurado(
                tecla=ctx.settings.keys.hide_players,
                segurar=ctx.key_down, soltar=ctx.key_up, log=ctx.log):
            while time.time() < limite:
                self._guard()
                tentativa += self.ui.pedido.ultimos or 1   # pedidos, não voltas (Rajada)

                # ANTES DE CLICAR: ainda estou onde a cave pode ser aberta?
                pos = ctx.memory.position()

                # Entrei numa tentativa anterior e só descobri agora. Acontece
                # quando o servidor demora mais que a janela de confirmação.
                if mapa_hh.esta_dentro_da_hh(pos):
                    ctx.log.info(
                        "Já estou dentro da HH em %s (tentativa %s, %.0fs de "
                        "disputa)", pos, tentativa, time.time() - comeco)
                    self._entrou()
                    return

                # DERIVA. Um mob que empurra, um clique que escorregou, e o
                # personagem sai da coordenada de conversa -- daí em diante todo
                # clique erra o NPC, e cada erro faz o personagem andar mais.
                # Voltar é mais barato que insistir de longe. Igual ao BC.
                if pos is not None and mapa_hh.distancia(
                        pos, mapa_hh.PONTO_DA_ENTRADA
                ) > mapa_hh.PRECISAO_NO_PONTO_DA_ENTRADA:
                    self.ui.garantir_coordenada_da_entrada()
                    self.ui.pedido.esquecer()   # andou: refaz o Interact
                    continue

                self.pocao_na_porta.cuidar(comeco)   # bebe em paralelo, sem esperar
                # `False` = a MECÂNICA falhou (o diálogo não abriu, o clique não
                # pegou). `True` = os dois cliques saíram e o pedido foi feito.
                cliques_sairam = self.ui.tentar_entrar_na_hh()

                if not self.ui.pedido.enviou and self.ui.esperar_entrar():
                    ctx.log.info(
                        "DENTRO da HH na tentativa %s (%.0fs de disputa)",
                        tentativa, time.time() - comeco)
                    self._entrou()
                    return

                # SÓ A FALHA MECÂNICA CONTA para a redescoberta do NPC e do
                # link. Instância cheia é a razão NORMAL de não entrar, e
                # redescobrir por causa dela custaria segundos por tentativa no
                # meio da disputa.
                if not cliques_sairam:
                    self.ui.registrar_falha_de_entrada()

                if time.time() >= proxima_linha:
                    proxima_linha = time.time() + SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA
                    ctx.log.info(
                        "Ainda do lado de fora da HH depois de %s tentativas "
                        "(%.0fs). A instância deve estar cheia; continuo.",
                        tentativa, time.time() - comeco)

                self.ui.pedido.pausar()   # `ENTRE_TENTATIVAS_DE_ENTRAR`

        self._falhar(
            "não entrei na HH em %.0f min (%s tentativas)", MAX_SEGUNDOS_NA_PORTA / 60, tentativa, proximo=State.ATE_A_PORTA)

    def _entrou(self) -> None:
        """Dentro. No modo solo, o time é desfeito AQUI.

        A CONTAGEM DA RUN NÃO COMEÇA AQUI, e sim no `_do_preparar_dentro` --
        mesmo desenho da BC. A disputa da porta pode ter levado uma hora e o
        preparo leva mais alguns segundos; contar a run a partir daí é o que
        torna o tempo por run comparável entre uma volta e outra.
        """
        ctx = self.ctx
        # O CRONÔMETRO DO PREPARO começa aqui e congela no `begin_run`.
        ctx.stats.begin_preparo()
        # ENTRADA NOVA, INSTÂNCIA NOVA: os quatro bosses estão vivos de novo.
        self.progresso.entrei_na_cave()
        self.nav._exigir_montaria = True  # dentro, a montaria volta (ver `_saiu`)
        # E UM ID DE RUN NO JSON DE DEV, como no BC: é o que agrupa os registros
        # desta ida à cave. Faltava -- todo registro da HH saía com `id_run` nulo.
        logmodo.nova_run(ctx.account_login)
        # ZOOM DO MINIMAPA NO PADRÃO, como a BC faz na entrada. A navegação
        # converte coordenada em pixel por uma escala medida NAQUELE zoom; com
        # outro zoom o clique cai além do alvo, dentro da parede, e o personagem
        # não sai do lugar sem erro nenhum. Faltava aqui: medido em 25/10/2026
        # num testador (1920x1080) preso 15 min entre (274,190) e (280,172), e o
        # log nunca mostrou "Zoom do minimapa padronizado".
        zoom_do_minimapa.padronizar(self.ctx)

        if ctx.settings.hh.modo_do_reset != MODO_FADA_DA_HH:
            # SOLO: a conta de reset já cumpriu o papel dela. Desfazer agora é o
            # que faz os bosses renascerem para a PRÓXIMA run -- e é o mesmo
            # desenho da BC.
            if ctx.settings.reset_nick:
                self.team.sair_do_time()
        else:
            ctx.log.info("HH+Fada: mantendo o time; ela entra junto e acompanha")

        # AVISA A FADA. Ela espera na porta e NÃO entra primeiro: cada entrada
        # abre uma cópia da instância, e entrar antes do líder gastaria a dela
        # numa cópia onde ele não está. Ver `bot/hh/fada.py`.
        self._publicar_onde_estou(dentro=True)
        self._ir_para(State.PREPARAR_DENTRO, "dentro da cave; preparando")

    # ==================================================================
    # PREPARAR_DENTRO -- tudo que exige estar a pé, num lugar só
    # ==================================================================

    def _do_preparar_dentro(self) -> None:
        """O PREPARO DE ENTRADA. É o `_do_preparar_dentro` da BC, com os mesmos motivos.

        =================================================================
        A ORDEM, E POR QUE ELA É ESTA
        =================================================================

            1. PET      -- e é AQUI que ele é invocado. A porta só OLHA (ver
                           `_conferir_o_pet_na_porta`): invocar é desmontar, e
                           fora da cave não se desmonta
            2. COMIDA   -- o cronômetro dela começa a valer daqui (`PetFeeder`)
            3. CURAR    -- antes dos buffs, porque buff em personagem que vai
                           morrer é buff desperdiçado
            4. BUFFS    -- com a vida já cheia
            4b. MANA    -- conta marcada senta até 100%, por último (gasta-se acima)
            5. MONTAR   -- e é AQUI que os cronômetros da run começam

        É a ordem da BC, ponto por ponto. O usuário pediu a checagem de pet em
        primeiro lugar; a LEITURA acontece antes, na porta
        (`_conferir_o_pet_na_porta`), e a invocação espera por aqui, onde o
        desmonte já está pago -- por isso a sequência mantém a da BC, que existe
        porque cada passo depende do estado que o anterior deixa.

        =================================================================
        DEPOIS DAQUI SÓ SE CURA EM EMERGÊNCIA
        =================================================================

        Regra do usuário, 03/09/2026: *"curas em outros momentos só se for
        realmente necessário, pois a cave de HH é bem mais fraca que a cave de
        BC"*. O que sobra no meio da run é o portão de emergência que a
        navegação já aplica em qualquer trajeto (`potions.emergency_pct`), e
        nada mais.
        """
        ctx = self.ctx

        # ===============================================================
        # NO MEIO DA CAVE NÃO SE VERIFICA NADA
        # ===============================================================
        #
        # Regra do usuário, 04/09/2026: *"as verificações são somente na entrada
        # da cave, se tiver no meio da cave não deve ser verificado nada, então
        # só naquele waypoint inicial você faz as verificações e usa os buffs"*.
        #
        # O motivo é o mesmo que tirou o preparo de FORA da cave, um degrau
        # adiante: tudo isto exige estar A PÉ, e a pé no meio da cave é o trem
        # de mobs encostando. Quem chega aqui sem ser pela porta é quem morreu e
        # reviveu dentro, ou quem abriu o bot com a run em andamento -- e nos
        # dois casos o que urge é voltar a andar, não beber poção parado.
        #
        # A MONTARIA NÃO É "VERIFICAÇÃO", e por isso continua: é a condição para
        # andar, e a pé o personagem não chega no boss. Regra medida.
        if not mapa_hh.acabei_de_entrar(ctx.memory.position()):
            ctx.log.info(
                "HH: retomando no meio da cave -- só garanto pet e montaria. Buff, "
                "poção e comida ficam para a próxima entrada.")
            self._montar_para_andar("atravessar a cave")
            ctx.stats.begin_run()
            self.progresso.a_run_comecou()
            rotulo = mapa_hh.TRECHOS_DOS_BOSSES[self.progresso.trecho][0]
            self._ir_para(State.ATE_O_BOSS, "seguindo para o %s", rotulo)
            return

        self.nav.destravar_ao_entrar("entrada na HH")   # 0. DESTRAVAR

        # 1. PET.
        if ctx.settings.pet.summon_on_login:
            self.combat.ensure_pet()

        # 2. COMIDA DO PET (a pé; o `PetFeeder` ancora no vencimento).
        self.combat.feed_pet()

        # 3 e 4. VIDA E BUFFS; 4b. MANA (conta marcada) por último: o preparo
        #    acima gasta mana.
        self.combat.curar_ao_entrar()
        self.combat.apply_buffs()
        mana_da_cave.na_largada(ctx, self.NOME)

        # 5. MONTARIA. O portão INSISTE até confirmar: dentro da cave não se
        #    anda a pé, porque a pé não se chega no boss.
        self._montar_para_andar("atravessar a cave")

        # A RUN PASSA A CONTAR AQUI, e começa mesmo que algo acima tenha
        # falhado: amarrar a contagem ao sucesso do preparo faria a run com
        # problema sumir das estatísticas, e é justamente ela que interessa.
        ctx.stats.begin_run()
        self.progresso.a_run_comecou()

        self.pocao_na_porta.relatar()
        rotulo = mapa_hh.TRECHOS_DOS_BOSSES[self.progresso.trecho][0]
        self._ir_para(State.ATE_O_BOSS,
                      "preparo feito (HP %.0f%%); indo para o %s", ctx.snapshot().hp_pct, rotulo)

    def _garantir_o_time(self) -> bool:
        """Monta o time de reset, se houver conta configurada.

        SEM `reset_nick` A CAVE SÓ RENDE NA PRIMEIRA RUN, e isso é dito no log em
        vez de silenciosamente aceito: quem ligou a HH sem conta de reset
        provavelmente não sabe que os bosses não renascem.
        """
        ctx = self.ctx
        nick = self.team.nick_do_reset()
        if not nick:
            if self._voltas_no_estado == 0:
                ctx.log.warning(
                    "HH sem conta de reset configurada: os bosses NÃO renascem "
                    "sem desfazer e refazer o time, então da segunda run em "
                    "diante a cave vem vazia.")
            return True

        # `estado_do_time` E NÃO `in_team`, e a diferença é o `None`: aqui o
        # desfecho de "não sei" é o mesmo de "não estou" -- tentar montar.
        # Montar estando em time é barato; entrar sem reset é achar a cave
        # vazia da segunda run em diante.
        #
        # E ESTA LINHA JÁ DERRUBOU O BOT, com `in_team()` numa `@property`.
        # Ver `docs/decisoes/hh.md` §19.
        # ... a menos que a última saída tenha FALHADO: aí o time é o da run
        # anterior, e `montar_time` sai dele antes (S11-04).
        if self.team.estado_do_time is True and not self.team._saida_falhou:
            return True

        # O PORTÃO DO RESETER -- único ponto de trava da HH, e AQUI porque este
        # é o instante em que o reseter é NECESSÁRIO: travar mais cedo pararia
        # a conta por um problema que só afeta a entrada, perdendo até a
        # travessia já feita. E depois do `estado_do_time`, porque quem já está
        # em time não precisa de convite. A trava é a MESMA do BC
        # (`bot/espera_do_reseter.py`). Ver `docs/decisoes/hh.md` §19.
        esperar_o_reseter(ctx, onde="no portão do time da HH")

        if self.team.montar_time():
            return True

        self._falhar("não consegui montar time com %s", nick)
        return False

    # ==================================================================
    # ATE_O_BOSS -- o laço dos quatro trechos
    # ==================================================================

    def _do_ate_o_boss(self) -> None:
        """Percorre o trecho atual, montado, sem parar para limpar mobs.

        A LIMPEZA A PÉ SAIU (25/10/2026, decisão do usuário): a HH anda sempre
        montada até o boss, e montado o personagem não para. O que sobra é a
        passagem bloqueada (`_ao_chegar_no_waypoint`), que só age em combate.
        """
        ctx = self.ctx
        rotulo, caminho, ponto = mapa_hh.TRECHOS_DOS_BOSSES[self.progresso.trecho]

        ctx.log.info("HH: indo para o %s (trecho %s/%s, %s waypoints)",
                     rotulo, self.progresso.trecho + 1,
                     len(mapa_hh.TRECHOS_DOS_BOSSES), len(caminho))

        # A CÂMERA ANTES DE CADA TRECHO. O clique de minimapa é calculado a
        # partir do centro dele, mas o `via` calibrado de cada waypoint foi
        # medido com a câmera na pose padrão -- e é justamente nas curvas onde o
        # cálculo falha que o `via` entra. Câmera fora do padrão faz a reserva
        # apontar para o lugar errado exatamente quando ela é necessária.
        ctx.apply_camera()

        self._montar_para_andar(f"trecho do {rotulo}")

        # POR QUAL WAYPOINT COMEÇAR -- e quase nunca é o primeiro. O trecho é
        # REFEITO sempre que a run volta para cá (boss longe do ponto, rollback,
        # personagem arrastado na luta), e nesses casos ele está no FIM do
        # trecho. Clicar o waypoint 1 dali manda o minimapa em LINHA RETA por
        # cima das paredes da mansão -- medido em 08/09/2026. `comecar_em` em vez
        # de FATIAR: a rota inteira preserva o waypoint anterior, candidato do
        # destravamento. Ver `docs/decisoes/hh.md` §16.
        if self._recuar_no_trecho:
            caminho, onde = self._rota_pelo_boss_anterior(caminho)
        else:
            caminho, onde = self._rota_ate_o_trecho(caminho)
        if onde.indice > 0:
            ctx.log.info("HH: retomando o trecho do %s pelo waypoint %s/%s -- %s",
                         rotulo, onde.indice + 1, len(caminho), onde.motivo)

        if not self.nav.seguir_rota(caminho,
                                    max_seconds=MAX_SEGUNDOS_POR_TRECHO,
                                    comecar_em=onde.indice,
                                    ao_chegar=dupla.com_parada(ctx, self._ao_chegar_no_waypoint)):
            self._recuar_no_trecho = True
            self._falhar("não cheguei no %s", rotulo)
            return
        self._recuar_no_trecho = False

        # DESMONTA ANTES DE LUTAR: montado o jogo recusa as skills.
        #
        # `permitir_em_batalha=True` porque este É um ponto de luta -- e chegar
        # nele já em combate é o normal na HH. Sem a exceção, `ensure_dismounted`
        # recusa e só escreve "Em combate: ignorando o pedido para desmontar".
        self.nav.ensure_dismounted(permitir_em_batalha=True)
        ctx.log.info("HH: no ponto do %s (%s)", rotulo, ponto)
        self._ir_para(State.BOSS)

    def _rota_pelo_boss_anterior(self, caminho: tuple) -> tuple[tuple, mapa_hh.Retomada]:
        """Trecho que FALHOU recomeça do ponto do boss anterior.

        Regra do usuário (25/10/2026, a escada do trecho 3): o waypoint 1 do
        Green Robmaster fica no pé da escada; um lag largou a `conta01` no canto
        ao lado dela, a 5 unidades do waypoint 2, de onde nenhum clique chega
        à escada -- 42 min presa repetindo o mesmo ciclo. Quem destrava é
        voltar ao último waypoint do trecho anterior e refazer o trecho desde
        o waypoint 1. Vale para todo trecho com boss antes.
        """
        trecho = self.progresso.trecho
        if trecho == 0:
            return self._rota_ate_o_trecho(caminho)
        anterior = mapa_hh.TRECHOS_DOS_BOSSES[trecho - 1][1][-1]
        self.ctx.log.info("HH: o trecho falhou na volta anterior -- recomeço do "
                          "ponto do boss anterior %s", anterior.pos)
        return (anterior,) + caminho, mapa_hh.Retomada(
            0, 0.0, "recuo pelo ponto do boss anterior", None)

    def _rota_ate_o_trecho(self, caminho: tuple) -> tuple[tuple, mapa_hh.Retomada]:
        """O trecho atual -- ou, LONGE DELE, a cave inteira até ele.

        Quem morre no meio da run revive na ENTRADA, e o trecho em andamento
        continua sendo o mesmo (`_retomar_dentro_da_cave`). Só que o waypoint
        mais perto do trecho 4 fica a ~410 unidades da entrada, do outro lado
        das paredes: o minimapa ia em linha reta, travava em (148, 58) e o
        ciclo ATE_O_BOSS -> RECUPERAR -> SITUAR girou 17+ minutos (log do Zé,
        25/10/2026). Os trechos são ENCADEADOS (o fim de um é o começo do
        seguinte), então a rota de verdade é refazer os anteriores andando --
        os bosses deles já estão mortos, o reset só vem na saída.

        A régua é `rota.RAIO_DA_AREA`: acima dela "o bot está fora da rota".
        Abaixo (o normal, chegando do boss anterior a ~35) nada muda. E é
        GEOMETRIA a cada volta, não bandeira: preso no caminho, a volta
        seguinte acha de novo o trecho anterior mais perto.
        """
        pos = self.ctx.memory.position()
        onde = mapa_hh.onde_retomar(pos, caminho)
        feitos = self.progresso.trecho
        if feitos == 0 or onde.distancia <= RAIO_DA_AREA:
            return caminho, onde
        inteiro = tuple(wp for _r, trecho, _p in
                        mapa_hh.TRECHOS_DOS_BOSSES[:feitos + 1] for wp in trecho)
        pela_cave = mapa_hh.onde_retomar(pos, inteiro)
        if pela_cave.distancia >= onde.distancia:
            return caminho, onde
        self.ctx.log.info(
            "HH: longe do trecho atual (%s); refaço a rota da cave desde os "
            "trechos já feitos -- %s", onde.motivo, pela_cave.motivo)
        return inteiro, pela_cave

    def _ao_chegar_no_waypoint(self, waypoint: tuple[int, int]) -> None:
        """Nos pontos que costumam ter mob barrando, limpa ANTES de seguir.

        =================================================================
        O PONTO É UM SÓ, E ELE VEM DO BOT EM LUA
        =================================================================

        O ponto de `WAYPOINTS_PROBLEMATICOS` aparece em dois arquivos do
        instrução: matar os mobs que bloqueiam antes de continuar. É uma
        passagem estreita, e um mob parado nela faz a navegação bater na
        geometria e chamar o destravamento em círculo.

        SÓ SE O COMBATE JÁ COMEÇOU, e essa é a diferença contra o Lua. Ele mata
        ali sempre que está a pé, porque não lê a flag; nós lemos. Numa volta em
        que o ponto está limpo isto não custa uma leitura de tela nem um clique
        -- só a pergunta à memória, que é o que a regra "memória primeiro" torna
        barata.

        MONTADO NÃO PARA. Em batalha não se monta, então chegar aqui montado já
        significa que não há combate -- mas a conferência fica explícita porque
        montado o jogo IGNORA a tecla de skill sem devolver erro, e girar a
        rotação sem dano é a armadilha silenciosa de sempre.
        """
        ctx = self.ctx
        if not mapa_hh.bloqueia_a_passagem(waypoint):
            return
        if ctx.memory.is_mounted():
            return
        if ctx.memory.in_battle() is not True:
            return

        ctx.log.info(
            "HH: cheguei no %s em combate -- é o ponto onde os mobs bloqueiam a "
            "passagem. Limpando antes de seguir.", waypoint)
        try:
            self._matar_ate_sair_de_batalha(f"passagem em {waypoint}")
        except StopRequested:
            raise
        except Exception as exc:
            ctx.log.warning(
                "HH: limpeza da passagem falhou (segue a run): %s", exc)

    # ==================================================================
    # BOSS
    # ==================================================================

    def _do_boss(self) -> None:
        """Luta pelo laço de mobs, cata o loot, e HONRA o desfecho.

        A luta em si é `_lutar_no_ponto` (desde 25/10/2026 o laço de mobs nos
        quatro pontos, e não mais `lutar_contra_um_boss` -- ver lá).

        Uma versão antiga desta função passava
        `alvo_esperado` com os rótulos de comentário do bot em Lua, nomes que
        nunca foram medidos. O portão de nome devolvia `acabaram` na primeira
        leitura e a luta terminava SEM UM GOLPE, reportando vitória.

        =================================================================
        E O DESFECHO É HONRADO
        =================================================================

        A versão anterior descartava o `fim`: avançava o trecho sempre. Morrer
        no boss 2 fazia o bot seguir para o boss 3 -- morto, sem vida, sem pet.
        Agora derrota manda para RECUPERAR, que é quem sabe se o personagem
        reviveu dentro ou fora da cave.
        """
        ctx = self.ctx
        alvo = do_trecho(self.progresso.trecho, TOLERANCIA_DO_PONTO)
        rotulo, ponto = alvo.rotulo, alvo.ponto

        # NÃO SE ESPERA COMBATE DE LONGE. Absorvido do `BossRushRoutine._do_boss`:
        # se o personagem não está no ponto, ele volta a andar em vez de ficar
        # parado esperando uma flag que não vai ligar.
        #
        # Sem leitura de posição segue: recusar aqui travaria a run, e quem
        # decide então é a flag de combate ligar ou não.
        pos = ctx.memory.position()
        if pos is not None and mapa_hh.distancia(pos, ponto) > TOLERANCIA_DO_PONTO:
            # EM BATALHA NÃO SE ANDA -- MATA-SE. Este ramo era um beco sem
            # saída: `ATE_O_BOSS` começa exigindo montaria, e em batalha o jogo
            # RECUSA montar -- o bot apertava a tecla contra a recusa para
            # sempre (medido em 04/09/2026). Não muda de estado: a volta
            # seguinte relê a posição e decide de novo.
            #
            # A MONTARIA É ESCUDO AQUI TAMBÉM: montado, o caminho de volta é
            # ANDAR, e andar montado funciona com a flag alta.
            #
            # `is True` e não `not ...`: ilegível NÃO autoriza sair batendo.
            # Ver `docs/decisoes/hh.md` §13.
            if ctx.memory.in_battle() is True and not ctx.memory.is_mounted():
                ctx.log.info(
                    "HH: fora do ponto do %s (%s, o ponto é %s), EM BATALHA e "
                    "A PÉ. Não dá para andar nem montar assim -- matando até "
                    "sair de combate.", rotulo, pos, ponto)
                # Perto de BOSS a mira pode ser ele: só a metade "mira em mim"
                # do alvo parado (`bot/alvo_parado.py`).
                self._matar_ate_sair_de_batalha(
                    f"voltar ao ponto do {rotulo}",
                    so_a_mira_em_mim=not mapa_hh.e_pacote_de_mobs(rotulo))
                return

            ctx.log.info(
                "HH: não estou no ponto do %s (estou em %s, o ponto é %s). Volto "
                "a andar antes de esperar o combate.", rotulo, pos, ponto)
            self._ir_para(State.ATE_O_BOSS)
            return

        # O TOP-UP DE 50% AO CHEGAR SAIU (25/10/2026, usuário): a cura da HH é
        # depois da luta anterior, antes de montar (`hh/cura_entre_bosses.py`),
        # onde não há mob para puxar. A BC continua com `curar_antes_do_boss`.
        if ctx.snapshot().dead:
            self._falhar("morri antes de encostar no %s", rotulo)
            return

        # CINCO SEGUNDOS PARA A FLAG LIGAR, e é isto que torna barato refazer um
        # trecho já limpo depois de uma morte: ponto vazio não engaja.
        if not self.combat.esperar_entrar_em_combate(
                rotulo, limite=SEGUNDOS_PARA_ENGAJAR, pocao_na_espera=False):
            if ctx.snapshot().dead:
                self._falhar("morri esperando o %s engajar", rotulo)
                return
            # SILÊNCIO SÓ VALE COMO "LIMPO" SE EU ESTIVER NO PONTO.
            #
            # Longe dele, não engajar não prova nada -- prova só que o
            # personagem está longe. Creditar ali foi o defeito #2 da auditoria.
            if not alvo.estou_nele(ctx.memory.position()):
                self._falhar(
                    "o %s não engajou, mas eu estou a %.0f unidades do ponto -- refazendo o trecho", rotulo, alvo.distancia_de(ctx.memory.position()) or -1, proximo=State.ATE_O_BOSS)
                return
            if bosses.resolver_o_silencio(self, rotulo):
                self._ir_para(State.ATE_O_BOSS, "voltando ao ponto com o %s atrás", rotulo)
                return
            ctx.log.info(
                "HH: o %s não engajou em %.0fs, e eu ESTOU no ponto -- está "
                "limpo, sigo para o trecho seguinte. (Se ele estava VIVO e só "
                "demorou, esta run perde este boss; é a regra escolhida.)",
                rotulo, SEGUNDOS_PARA_ENGAJAR)
            self._avancar_o_trecho(rotulo)
            return

        if not self._lutar_no_ponto(rotulo):
            return

        # A DUPLA VALIDAÇÃO, e o "aqui" da leitura de posição É o conserto:
        # antes a rotina creditava o boss quando a CAMINHADA de volta ao ponto
        # dava certo, o que sob rollback lia vitória sem ninguém ter morrido.
        # Regra e medição em `ponto_do_boss.verificar_morte_do_boss`.
        veredito = verificar_morte_do_boss(
            alvo, self._onde_a_luta_acabou, self._boss_caiu)
        ctx.log.info("HH: %s", veredito.motivo)

        if veredito.creditar:
            self._vetos_de_rollback = 0
            # COMIDA já montado: só se URGENTE (a normal é na cura, `cura_entre_bosses`).
            self.combat.feed_pet(em_transito=True)
            self._avancar_o_trecho(rotulo)
            return

        # ROLLBACK: a cave CONTINUA ATIVA e o trecho não avança. Quem refaz o
        # caminho é o `ATE_O_BOSS` -- monta, retoma a rota pelo waypoint mais
        # perto (`onde_retomar`) e termina na coordenada exata do boss, andando
        # pelo mapa. A vigilância de combate na volta é do ramo do topo daqui.
        self._vetos_de_rollback += 1
        if self._vetos_de_rollback >= VETOS_ANTES_DE_DESISTIR:
            self._vetos_de_rollback = 0
            self._falhar("%s rollbacks seguidos no %s; paro de insistir e me situo de novo", VETOS_ANTES_DE_DESISTIR, rotulo)
            return
        self._ir_para(State.ATE_O_BOSS,
                      "rollback no %s (%s de %s); refazendo o trecho",
                      rotulo, self._vetos_de_rollback, VETOS_ANTES_DE_DESISTIR)

    def _vi_o_boss_cair(self, rotulo: str) -> bool:
        """A memória confirmou a morte do boss DESTE ponto, pelo nome?

        Ponto de dois bosses exige os DOIS. Ver `hh/bosses.py`.
        """
        # `_morte` é `core/target_hybrid.MorteDoAlvo`, que já decide a morte e
        # agora lembra o NOME de quem caiu. Chega-se a ela pelo motor porque a
        # catraca não deixa `combate.py` crescer nem uma linha.
        nomes = bosses.nomes_do_boss(rotulo)
        morte = self.combat._morte
        if not nomes or not all(morte.caiu(n) for n in nomes):
            return False
        self.ctx.log.info("HH: a memória confirmou a morte de %s -- o %s está "
                          "feito.", ", ".join(nomes), rotulo)
        return True

    def _matar_ate_sair_de_batalha(self, motivo: str, *,
                                   usar_aoe: bool = False,
                                   so_a_mira_em_mim: bool = False) -> bool:
        """O CORE LOOP de combate da HH: bate e troca de alvo até sair.

        SEM PAUSA ENTRE A MORTE E O TAB SEGUINTE, que é a regra global de
        combate da HH: `atacar_ate_sair_de_combate` com `tabs_ao_morrer > 0` lê
        o HP a cada `CADENCIA_DA_LEITURA_DO_ALVO` e, na leitura em que o alvo
        cai, troca NA HORA -- dentro do mesmo laço que gira a rotação. É a
        mecânica da luta do segundo boss, que o usuário apontou como ideal.
        Isto substituiu `combate.limpar_o_combate` na HH; ela continua sendo do
        BC e não foi tocada.
        ALVO SUMIDO COM A FLAG ALTA NÃO ENCERRA A LUTA: apanhar de algo que o
        TAB não pegou continua sendo luta. Quem protege disso virar eternidade é
        o teto (`cave.max_fight_seconds`), não a contagem de alvos.

        Ver `docs/decisoes/hh.md` §14 e §20.
        """
        ctx = self.ctx
        if self.combat.nao_luto_fora_da_cave(motivo):
            return True
        self._mirar_o_primeiro_mob(motivo)
        # DESMONTAR AQUI EXIGE `permitir_em_batalha`: `ensure_dismounted()`
        # recusa descer com a flag de combate alta, e chegar no ponto já em
        # combate é o NORMAL na HH. Sem a exceção, os pontos de pacote lutavam
        # MONTADOS, com dano zero (medido em 07/09/2026).
        #
        # E O GESTO É `_descer_para_lutar`, não a chamada com a flag: ele também
        # força a barra de atalhos na página 1. Ver `docs/decisoes/hh.md` §15.
        self.combat._descer_para_lutar(motivo)
        fim = self.combat.atacar_ate_sair_de_combate(
            motivo,
            usar_aoe=usar_aoe,
            limite=float(ctx.cave.max_fight_seconds),
            tabs_ao_morrer=mapa_hh.TABS_NO_PACOTE,
            # A FLAG BAIXOU, O GOLPE PARA (25/10/2026). Bater nos 2,5 s da
            # confirmação puxava o mob seguinte: em 50 de 492 lutas dos logs a
            # flag voltou e a luta se estendeu, mediana 25 s (até 119 s). A
            # insistência é da virada de fase do boss da BC; na HH sempre há
            # mob em volta para convidar. Mob que ainda bate religa a flag.
            atacar_na_confirmacao=False,
            # TAB QUE NAO SAI DO CADAVER: F1 + TAB. Medido em 4,4% das mortes.
            ao_falhar_o_tab=self.combat.reancorar_o_alvo,
            # ALVO PARADO (3 s o mob, 5 s a mira em mim) e o Purple: `hh/mob_ocioso.py`.
            alvo_parado=alvo_parado_da_hh(self.combat, so_a_mira_em_mim, motivo),
        )
        ctx.log.info("HH: %s -- %s", motivo, fim.resumo())
        return fim.saiu_de_combate

    def _destravar_o_combate(self, motivo: str) -> bool:
        """O remédio do portão da montaria: o laço de luta DA HH.

        Era `limpar_o_combate` (o do BC: um por vez, pausa depois de cada
        morte). Ao vivo em 25/10/2026 ele levou 46 s para 7 mortes, ~5,6 s
        entre uma e outra -- a leitura dele só via o alvo já morto. O laço da
        HH lê a cada passo e troca na hora; F1+TAB só quando o TAB NÃO
        funcionou e a mira ficou no cadáver. Ver `docs/decisoes/hh.md` §20.
        """
        return self._matar_ate_sair_de_batalha(f"destravar em {motivo}")

    def _montar_para_andar(self, motivo: str) -> None:
        """Em batalha e a pé, MATA antes de montar -- o jogo recusa a montaria.

        Sem isto o portão gastava 13 s (dois tetos de 6 s) apertando a tecla
        contra a recusa antes de chamar o destravamento (log de 25/10/2026).
        """
        mem = self.ctx.memory
        invocar_se_caiu(self.ctx, self.combat.ensure_pet)
        if mem.in_battle() is True and not mem.is_mounted():
            self.ctx.log.info("HH: em batalha e a pé antes de montar (%s) -- "
                              "matando primeiro", motivo)
            self._matar_ate_sair_de_batalha(f"antes de montar ({motivo})")
        self.nav.garantir_montaria_para_andar(motivo)

    def _mirar_o_primeiro_mob(self, motivo: str) -> None:
        """AUTO-SELEÇÃO + TAB para abrir a luta. Sem condição nenhuma.

        TODA entrada de combate da HH passa por aqui -- pacote, boss e o
        destravamento do portão da montaria. Chegar num ponto de luta com a mira
        em qualquer coisa é o normal aqui, e conferir cada caso possível custa
        leitura e acerta menos que simplesmente reancorar.

        DENTRO da luta quem troca de alvo é a MORTE do alvo. A única exceção é o
        TAB que não sai do cadáver, e ela é reação a falha medida, não pergunta.

        Ver `docs/decisoes/hh.md` §14 e §20.
        """
        self.combat.reancorar_o_alvo(f"início de {motivo}")

    def _montar_ao_sair_do_combate(self, motivo: str) -> None:
        """Montaria no instante em que a luta acaba, e não no trecho seguinte.

        Regra do usuário, 06/09/2026: *"somente após sair oficialmente de
        batalha, o bot deve invocar a montaria e retomar a navegação"*.

        Antes disso a montaria só subia no começo de `ATE_O_BOSS` -- ou seja,
        depois do loot e da contabilidade do trecho, tudo a pé. O portão já sabe
        não fazer nada quando já está montado, então em batalha nenhuma isto
        custa uma tecla a mais.
        """
        invocar_se_caiu(self.ctx, self.combat.ensure_pet)
        self.nav.garantir_montaria_para_andar(motivo)

    def _lutar_no_ponto(self, rotulo: str) -> bool:
        """A luta deste ponto: UM ritual para os quatro (25/10/2026).

        Até 25/10/2026 boss usava `lutar_contra_um_boss` e pacote o laço de
        mobs; o boss saiu de lá porque nunca vem sozinho (ver o corpo).

        `_matar_ate_sair_de_batalha` -- o laço de ataque com TAB a cada morte.
        Até 06/09/2026 o pacote era `limpar_o_combate`, que para três segundos
        depois de cada morte antes de trocar; a parada é medição do BC e não
        vale aqui.

        E SEM AoE nos pontos ranged (`mapa_hh.PONTOS_SEM_AOE`): a skill de área
        é de curta distância, o mob ranged fica parado longe atirando, e a área
        passa embaixo dele. Girar AoE ali é gastar o tempo da rotação sem dano.

        OS DOIS CAMINHOS TERMINAM IGUAL: só saem quando a flag de combate cai.
        """
        self.combat.comecar_luta_de_ponto()   # por episódio; ver `hh/bosses.py`
        invocar_se_caiu(self.ctx, self.combat.ensure_pet, desmontar=True)

        # TODO BOSS DA HH VEM COM MOBS EM VOLTA (usuário, 25/10/2026), então os
        # quatro pontos lutam pelo MESMO laço: TAB a cada morte até a flag cair.
        # O Purple usava `lutar_contra_um_boss` com zero TAB: o F1+TAB inicial
        # pegava um mob comum, ele morria, e a mira ficava no cadáver -- 240 s
        # apanhando do boss e dos mobs sem trocar de alvo (log do Zé).
        #
        # E O ALVO PARADO VALE INTEIRO AQUI TAMBÉM (5 s sem perder vida ->
        # F1+TAB). Medido ao vivo em 25/10/2026 21:28: na Dupla o Elite Callet
        # ficou 55 s a 100% na mira, sem tomar dano, até um TAB manual do
        # usuário. Largar o boss custa pouco -- ele segue vivo e a flag alta, e
        # o TAB da morte seguinte o traz de volta. Ver `docs/decisoes/hh.md`.
        pacote = mapa_hh.e_pacote_de_mobs(rotulo)
        venceu = self._matar_ate_sair_de_batalha(
            f"o pacote do {rotulo}" if pacote else rotulo,
            usar_aoe=mapa_hh.usa_aoe(rotulo))
        self.cura.avisar_vida_critica(rotulo)
        # A morte do boss pelo nome é lida AGORA: um combate dentro da cura
        # passa por `atacar_ate_sair_de_combate`, que zera o registro de mortes.
        self._boss_caiu = venceu and self._vi_o_boss_cair(rotulo)
        # Lida ANTES da ida ao cadáver: o veredito pergunta onde a luta ACABOU.
        self._onde_a_luta_acabou = self.ctx.memory.position()
        if venceu:
            # O LOOT VEM ANTES DA CURA (prazo de 30 s+). Depois do ÚLTIMO, não há luta.
            self.combat.ultimo_boss_feito = self.progresso.feitos >= self.progresso.total - 1
            self._catar_o_loot(rotulo)
            # Cura e montaria só ENTRE os bosses: o SAIR é a pé (~3 s/run).
            if self.progresso.trecho < len(mapa_hh.TRECHOS_DOS_BOSSES) - 1:
                self.cura.curar(rotulo)
                if self.ctx.snapshot().dead:
                    self._falhar("morri na cura depois do %s", rotulo)
                    return False
                self.manutencao.limpar_entre_bosses(rotulo)
                self._montar_ao_sair_do_combate(f"sair do {rotulo}")
            return True
        if self.ctx.snapshot().dead:
            self._falhar("não venci o %s: personagem morreu", rotulo)
        else:
            self._falhar("não saí de batalha no %s", rotulo)
        return False

    def _avancar_o_trecho(self, rotulo: str) -> None:
        """Fecha este trecho e vai para o próximo pendente -- ou para a saída.

        A CONTAGEM É DO `ProgressoDaCave`; aqui fica só o que a rotina faz com
        a resposta dele.
        """
        self._vetos_de_rollback, self.fui_buscar = 0, ""
        seguinte = self.progresso.marcar_feito_e_avancar()
        if seguinte is None:
            self._ir_para(State.SAIR,
                          "%s foi o último; os quatro feitos, saindo", rotulo)
            return
        self._ir_para(
            State.ATE_O_BOSS,
            "indo para o %s", mapa_hh.TRECHOS_DOS_BOSSES[seguinte][0])

    # A CURA ENTRE OS BOSSES SAIU, e a ausência é a decisão.
    #
    # Ela sentava alguns segundos quando `precisa_curar` dizia que sim, no
    # intervalo entre um trecho e o seguinte. Dois motivos para tirar:
    #
    #   * ERA O TERCEIRO MOMENTO DE CURA NO MESMO PONTO. `curar_antes_do_boss`
    #     já faz o top-up no começo do trecho seguinte, e o intervalo entre os
    #     dois é o tempo de andar -- curar duas vezes ali é pagar duas.
    #   * SENTAR FOI MEDIDO E REPROVADO NA BC (ver `sentar_para_recuperar`):
    #     quatro segundos parado não recuperavam o suficiente para mudar a luta.
    #
    # E a regra do usuário (03/09/2026) é justamente essa: *"curas em outros
    # momentos só se for realmente necessário, pois a cave de HH é bem mais
    # fraca que a cave de BC"*. O que sobrou são dois momentos: a entrada, e o
    # top-up antes de encostar em cada boss.

    def _catar_o_loot(self, rotulo: str) -> None:
        """Recolhe o loot do boss deste ponto, para quem não tem pet com auto-pick.

        `usar_catador` é POR CONTA: o usuário tem contas com o pet certo e contas
        sem ele, e um interruptor global obrigaria a escolha errada para metade
        delas.
        """
        ctx = self.ctx
        if not ctx.settings.usar_catador or self.combat.loot_catado_em_batalha:
            return   # o da Dupla pode já ter saído em batalha (`hh/dupla.py`)

        # NUNCA DERRUBA A RUN. Falhar em catar custa itens; levantar aqui
        # custaria a run inteira, com o boss já morto e a instância gasta.
        try:
            catar_os_cadaveres(ctx, self.nav, bosses.nomes_do_boss(rotulo),
                               self._boss_caiu, self._onde_esta_o_pick_up_all,
                               self._matar_ate_sair_de_batalha, "HH")
        except (StopRequested, FarmDesligado):    # parada imediata, 08/11/2026
            raise
        except Exception as exc:
            ctx.log.warning("HH: catador falhou (segue a run): %s", exc)

    def _onde_esta_o_pick_up_all(self) -> tuple[int, int] | None:
        """Onde está o botão de recolher, se estiver na tela.

        É ELE, E SÓ ELE, que autoriza um clique esquerdo -- o esquerdo na cena
        3D faz o personagem ANDAR, e andar no ponto do boss é sair da rota.
        """
        ctx = self.ctx
        return catador.achar_pick_up_all(ctx.templates, capture_window(ctx.hwnd))

    # ==================================================================
    # SAIR
    # ==================================================================

    def _do_sair(self) -> None:
        """Vai até o ponto de saída e SAI de verdade, pelo `Servant Child`.

        =================================================================
        ANTES ESTE ESTADO NÃO SAÍA DA CAVE
        =================================================================

        Ele andava até (529,119) e declarava a run concluída -- sem falar com
        NPC nenhum. O personagem ficava dentro, e a "run seguinte" começava a
        tentar entrar numa cave em que já estava.

        =================================================================
        O PADRÃO É O DA ENTRADA, E NÃO O DO LUA
        =================================================================

        Um clique direito no NPC (`coords.hh_exit_npc`), o diálogo conferido, e
        o link "Leave Happiness Hall" achado por TEMPLATE. O bot em Lua dá três
        cliques direitos às cegas em alturas diferentes porque não sabe ler a
        tela; um clique que erra o NPC cai no chão, e clique no chão faz o
        personagem ANDAR -- saindo do ponto de onde o NPC é alcançável.

        INSISTE ATÉ A POSIÇÃO CONFIRMAR, e é a mesma forma da entrada: quem diz
        que saiu é a coordenada, não o clique ter saído. O Lua também confere
        assim (`farmer.exitCave`), e refaz o diálogo quando a espera passa.

        A PÉ PARA FALAR: `falar_com_npc` já garante isso, e é o mesmo motivo de
        sempre -- montado o jogo ignora a interação sem devolver erro.
        """
        self.nav._exigir_montaria = not mapa_hh.SAIDA_A_PE
        # DEPOIS DO ÚLTIMO BOSS NÃO SE CURA (usuário, 30/10/2026): a cave já
        # acabou, e a cura é feita na entrada da próxima (`curar_ao_entrar`).
        # Medido no log da conta06 às 22:23:41: HP 16% abortou este trajeto
        # e o RECUPERAR desmontou e bebeu 4 poções em 62 s antes de sair.
        self.nav.cuidar_da_vida_no_trajeto = self.nav.usar_velocidade = False
        try:
            chegou = self.ui.sair_pela_memoria() or self.nav.seguir_rota(
                mapa_hh.CAMINHO_ATE_A_SAIDA, max_seconds=MAX_SEGUNDOS_POR_TRECHO)
            if not chegou:
                self._falhar("não cheguei no ponto de saída")
                return
            if not self._falar_com_o_npc_da_saida():
                return
        finally:
            self.nav.cuidar_da_vida_no_trajeto = self.nav.usar_velocidade = True
            self.nav._exigir_montaria = True

        self._saiu()

    def _falar_com_o_npc_da_saida(self) -> bool:
        """Insiste no diálogo de saída até a POSIÇÃO dizer que saiu."""
        ctx = self.ctx
        limite = time.time() + MAX_SEGUNDOS_PARA_SAIR
        tentativa = 0

        while time.time() < limite:
            self._guard()
            tentativa += 1

            # JÁ SAÍ? Pode ter saído na tentativa anterior e a confirmação ter
            # fechado antes da resposta do servidor.
            if not mapa_hh.esta_dentro_da_hh(ctx.memory.position()):
                return True

            # CHEGA PRIMEIRO, DEPOIS CLICA. A navegação declara o trecho
            # concluído dentro da tolerância de rota (7), e sete unidades já
            # bastam para o clique pegar o NPC errado -- ver
            # `garantir_coordenada_da_saida`.
            self.ui.garantir_coordenada_da_saida()

            if self.ui.tentar_sair_da_hh() and self.ui.esperar_sair():
                ctx.log.info("HH: fora da cave na tentativa %s", tentativa)
                return True

            ctx.log.info(
                "HH: tentativa %s de sair não confirmou; refazendo o diálogo "
                "do %s", tentativa, mapa_hh.NPC_DA_SAIDA)
            ctx.tick(ENTRE_TENTATIVAS_DE_SAIR)

        self._falhar(
            "não saí da cave em %.0f min (%s tentativas)", MAX_SEGUNDOS_PARA_SAIR / 60, tentativa)
        return False

    def _saiu(self) -> None:
        """Fora. A run fecha aqui, e o progresso da cave é esquecido.

        O PORQUÊ de esquecer está em `progresso.sai_da_cave`.
        """
        ctx = self.ctx
        # `fechar_run` também grava no histórico diário: é o que faz a HH
        # aparecer nas Estatísticas (antes só a BC gravava).
        ctx.fechar_run(ok=True)
        # O CONTADOR DE RUNS, como na BC e no PCP. É ele que zera o vigia da
        # cave presa (`rotina_de_cave._vigiar_o_progresso`): sem esta linha a HH
        # nunca "fechava run" para o vigia, e a conta parava sozinha a cada 2 h
        # rodando normal (conta01, 25/10/2026 16:42, logo depois de uma run boa).
        ctx.runs_completed += 1
        self.progresso.sai_da_cave()
        self.nav._exigir_montaria = False  # na porta: 0,5 s a pé; ver hh.md 07/11
        self._publicar_onde_estou(dentro=False)
        self._ir_para(State.MANUTENCAO, "run concluída")

    # ==================================================================
    # MANUTENCAO -- vender, deletar, e o ciclo de time
    # ==================================================================

    def _do_manutencao(self) -> None:
        """Vender se precisar, e refazer o time para os bosses renascerem.

        NO MODO FADA O CICLO DE TIME É AQUI, e não no `ENTRAR`: as duas
        atravessaram a cave juntas, então o time só pode ser desfeito depois de
        sair. Desfaz, refaz, e só então a próxima entrada tem bosses.
        """
        ctx = self.ctx

        # A ORDEM É VENDER E DEPOIS DELETAR -- regra do usuário, 09/09/2026:
        # *"ele deveria vender logo antes de deletar os itens, pois assim já
        # limpa um pouco do inventario e facilita na hora de deletar"*.
        #
        # ERA O CONTRÁRIO, e o risco da inversão está escrito em
        # `docs/decisoes/hh.md` §24: lixo que o NPC não compra parado no slot
        # configurado trava a passada da venda, porque ela clica sempre na mesma
        # posição contando que os itens SUBAM.
        if self.manutencao.precisa_vender():
            self.manutencao.vender()
            # SÓ CONTA COMO FEITA SE PÔDE ACONTECER. Ver `hh.md` §21.
            if self.manutencao.a_venda_esta_impedida:
                ctx.log.error(
                    "HH: a venda NÃO aconteceu; não conto como feita e tento "
                    "de novo na próxima run.")
            else:
                self.manutencao.anotar_a_venda()

        # UMA LIMPA POR RUN. §22.
        if self.manutencao.precisa_descartar():
            self.manutencao.descartar_o_lixo()
            self.manutencao.anotar_o_descarte()

        if ctx.settings.hh.modo_do_reset == MODO_FADA_DA_HH:
            self._reciclar_o_time()

        self._ir_para(State.PREPARAR, "manutenção feita; próxima run")



    def _publicar_onde_estou(self, *, dentro: bool) -> None:
        """Conta à Fada se o líder está dentro da cave.

        É o único sinal que ela precisa do líder, e ele existe porque a ordem de
        entrada importa: a Fada espera este aviso para entrar atrás.

        NUNCA LEVANTA. O mural é conveniência entre contas; falhar em publicar
        faz a Fada esperar o teto dela e entrar de qualquer forma -- que é o
        comportamento certo, e está documentado lá.
        """
        try:
            mural.publicar_estado(self.ctx.account_login,
                                  dentro_da_hh=bool(dentro))
        except Exception as exc:
            self.ctx.log.debug("HH: não publiquei o estado no mural (%s)", exc)

    def _reciclar_o_time(self) -> None:
        """Desfaz e refaz o time. É o que faz os bosses renascerem.

        REGRA DO JOGO, não do bot -- e por isso não é opcional no modo fada.
        """
        ctx = self.ctx
        if not ctx.settings.reset_nick.strip():
            return
        ctx.log.info("HH+Fada: desfazendo o time para os bosses renascerem")
        self.team.sair_do_time()

    # ==================================================================
    # RECUPERAR
    # ==================================================================

    def _do_recuperar(self) -> None:
        """Algo saiu do roteiro. Volta a se situar, sem inventar.

        MORTE ENTRA AQUI. O personagem morto revive dentro ou fora da cave, e
        `_do_situar` já sabe distinguir os dois pela coordenada -- que é
        exatamente o que o bot em Lua faz com `if ptr.getX() > 0`.
        """
        ctx = self.ctx
        estado = ctx.snapshot()
        if estado.dead:
            # A RUN CONTA COMO PERDIDA UMA VEZ SÓ.
            #
            # `_do_recuperar` volta a cada 2 s enquanto o personagem está morto,
            # e fechar a run em todas inflava o contador de falhas -- uma
            # morte apareceria como dezenas de runs perdidas no placar.
            if not self._contou_a_morte:
                self._contou_a_morte = True
                ctx.log.warning("HH: personagem morto; aguardando o revive")
                ctx.fechar_run(ok=False)
            # RENASCER NA HORA (usuário, 13/12/2026): Saddle > Jackstraw > "Ok"
            # comum. Sem ponto de reserva: esta volta repete, e a
            # repetição nunca clica às cegas.
            ok = ok_da_caixa_de_reviver(ctx.hwnd, None, ctx.log, ctx=ctx,
                                        aceitar_saddle=True)
            if ok is not None:
                ctx.click(ok)
            ctx.tick(2.0)
            return

        self._contou_a_morte = False

        # VIVO, MAS ALGO SAIU DO ROTEIRO. O caso mais comum aqui é o trajeto ter
        # sido abortado por HP crítico (`Navigator._manutencao_em_movimento`
        # devolve um motivo quando a vida cai abaixo de `emergency_pct`).
        # Bosses feitos (`_do_sair`) ou FORA DA CAVE (usuário, 31/10): NÃO cura.
        if not self.progresso.acabou() and self.nav.cuidar_da_vida_no_trajeto:
            self._curar_em_emergencia()

        # O TRECHO EM ANDAMENTO NÃO É JOGADO FORA: quem caísse no trecho 3
        # voltaria a fazer o 1 e encontraria a sala vazia -- os bosses só
        # renascem no reset, que acontece na SAÍDA. Quem decide por onde
        # continuar é `_retomar_dentro_da_cave`.
        self._ir_para(State.SITUAR, "recuperando: vou me situar de novo")

    def _curar_em_emergencia(self) -> None:
        """Cura fora da rotina, e só quando a vida realmente pede.

        PARA CURAR TEM QUE ESTAR FORA DE BATALHA, e a saída é MATANDO --
        `limpar_o_combate`, que já existia no motor. Estourando o teto dela sem
        sair de batalha, NÃO trava: a cura é pulada e a volta seguinte tenta.

        E SÓ ABAIXO DA EMERGÊNCIA (`potions.emergency_pct`, não o limiar
        normal): os mobs da HH são fracos e a run passaria o tempo bebendo. É o
        mesmo número que faz a navegação abortar o trajeto, e por isso o mesmo
        que trouxe o bot até este estado.

        Ver `docs/decisoes/hh.md`, seção 12.
        """
        ctx = self.ctx
        pct = ctx.memory.vida_pct()
        if pct is None or pct > ctx.settings.potions.emergency_pct:
            return

        if ctx.memory.in_battle() is True:
            ctx.log.warning(
                "HH: vida em %.0f%% e ainda EM BATALHA. Não dá para curar assim "
                "-- matando até sair de combate.", pct)
            if not self._matar_ate_sair_de_batalha("curar em emergência",
                                                   so_a_mira_em_mim=True):
                ctx.log.warning(
                    "HH: não saí de batalha no teto; deixo a cura para a volta "
                    "seguinte em vez de travar aqui.")
                return

        ctx.log.info("HH: vida em %.0f%% (emergência é %s%%); curando",
                     pct, ctx.settings.potions.emergency_pct)
        self.combat.curar_ao_entrar()


__all__ = ["ESTADOS_DENTRO_DA_CAVE", "HHRoutine", "State"]
