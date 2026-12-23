"""A rotina do PCP (Purple Cloud Palace): fases de limpeza, dois bosses e saída.

=========================================================================
O CICLO COMPLETO
=========================================================================

    SITUAR ................. Onde estou? Dentro do PCP ou fora (Cloud Island)?
    PREPARAR ............... Montaria e preparo para viagem
    CORREIO ................ Manda os itens marcados ao destinatário (se for a hora)
    VIAJAR ................. Deslocamento até a entrada em Cloud Island (-715, 691)
    REUNIR ................. Sincronização do grupo ("gathering")
    CONFIGURAR_SAQUE ....... Líder ativa modo "Golden" (distribuição por dados)
    ENTRAR ................. Fala com "Soul of Flood Dragon" -> "to enter the cave"
    PREPARAR_DENTRO ........ Poções, buffs e verificação de pet dentro da instância
    LIMPEZA_1 .............. Fase 1 (90 s) ancorada pela Coleira do PCP (raio 4)
    LIMPEZA_2 .............. Fase 2 (80 s, configurável) com a mesma Coleira
    LIMPAR_SERVOS_1 ........ Varredura de Specter Servants no centro da fase 2
    SUB_BOSS_CORAL_GOBLIN .. Combate contra o Coral Goblin na arena (259, -12)
    LIMPAR_SERVOS_2 ........ Varredura de Specter Servants pós-sub-boss
    BOSS_YE_CHUN ........... Combate contra Ye Chun na arena (259, -12)
    WRAP_UP ................ Espera saída de combate (5 s) e dispersão de drops (2 s)
    LOOT ................... Coleta de itens
    SAIR ................... Fala com "Soul of Flood Dragon" -> "to leave PCP"
    MANUTENCAO ............. Venda, descarte e preparação para o próximo ciclo
    RECUPERAR .............. Ponto de restauração em caso de morte ou desvio

Lógica do `RaaskiBot.exe` (engenharia reversa 07 e 15/10/2026), reescrita com as
peças do BlazesBot; números do Raaski em `mapa_pcp`, "a medir". O
supervisor DESPACHA esta rotina para a conta com `pcp_farm` (ramo ao lado da HH
em `AccountSupervisor._operate`). As limpezas e os servos agem no jogo
(`pcp/combate.py`), e os dois bosses também (Coral Goblin e Ye Chun); a manutenção de
entrada (cura, buffs, pet, comida, pacote de Courage) também; o dado do loot age
(`pcp/loot.py`: rola ou abandona pela imagem, com equipe); o correio (`pcp/correio.py`)
é a última etapa, antes de a próxima run viajar (plano em `docs/decisoes/pcp.md`).
"""
from __future__ import annotations

import time
from collections.abc import Callable
from contextlib import nullcontext
from enum import Enum, auto
from types import SimpleNamespace

from ...core.client_gate import reset_success_log_for_run
from ...core.rota import distancia
from ..context import BotContext
from ..esconder import EsconderOsJogadores
from ..espera_do_reseter import montar_com_o_reset
from ..morte import anotar_morte_da_cave
from ..navegacao import Navigator
from ..pacote_de_coragem import usar_os_pacotes_de_coragem
from ..rotina_de_cave import RotinaDeCave
from ..team import TeamService
from . import mapa_pcp, reviver
from .combate import CAIU, MORRI, CombatePCP
from .correio import CorreioDoPCP
from .entrada import EntradaDoPCP
from .equipe import (
    AbortoDaEquipe,
    Sincronia,
    da_conta,
)
from .loot import DadoDoPCP, ligar_a_distribuicao_dourada
from .vigia import AbortoDaRun, VigiaDoPCP, categoria_da_falha

# A CONTA SOLO ENTRA COM A CONTA DE RESET em time -- SÓ PARA TESTE (usuário,
# 30/11/2026): o PCP é impossível sozinho, exige líder + 4. Ligado, a conta sem
# time definido monta time com o `reset_nick` antes de entrar e o desfaz lá dentro
# (como a HH solo); desligado, a conta solo vai sozinha, como antes. Desligado
# depois do teste ao vivo da conta01 com o Igni002 (30/11/2026, `docs/decisoes/pcp.md`).
PCP_SOLO_COM_O_RESET = False


class PCPState(Enum):
    """Os estados da máquina de estados do PCP."""

    SITUAR = auto()
    PREPARAR = auto()
    CORREIO = auto()
    VIAJAR = auto()
    REUNIR = auto()
    CONFIGURAR_SAQUE = auto()
    ENTRAR = auto()
    PREPARAR_DENTRO = auto()
    LIMPEZA_1 = auto()
    LIMPAR_SERVOS_1 = auto()
    LIMPEZA_2 = auto()
    SUB_BOSS_CORAL_GOBLIN = auto()
    LIMPAR_SERVOS_2 = auto()
    BOSS_YE_CHUN = auto()
    WRAP_UP = auto()
    LOOT = auto()
    SAIR = auto()
    MANUTENCAO = auto()
    RECUPERAR = auto()


# Estados que ocorrem DENTRO da instância do PCP
ESTADOS_DENTRO_DO_PCP = frozenset({
    PCPState.PREPARAR_DENTRO,
    PCPState.LIMPEZA_1,
    PCPState.LIMPAR_SERVOS_1,
    PCPState.LIMPEZA_2,
    PCPState.SUB_BOSS_CORAL_GOBLIN,
    PCPState.LIMPAR_SERVOS_2,
    PCPState.BOSS_YE_CHUN,
    PCPState.WRAP_UP,
    PCPState.LOOT,
    PCPState.SAIR,
})


# Onde a regra de "travado" (120 s sem sair do lugar, fora de batalha) vale: dentro
# da cave e fora de entrada/saída. Barreira de equipe NÃO conta (`_guard(esperando)`).
ESTADOS_QUE_PODEM_TRAVAR = ESTADOS_DENTRO_DO_PCP - {PCPState.SAIR}

# Estados que têm teto de estágio SÓ pela vigia (os demais já têm o próprio laço
# com teto: entrada, saída, servos, viagem e reunião).
ESTAGIO_DO_ESTADO = {
    PCPState.CORREIO: "mail",
    PCPState.SUB_BOSS_CORAL_GOBLIN: "coral",
    PCPState.BOSS_YE_CHUN: "yechun",
}


# Estados em que o membro vigia a época do líder ("team") e a presença dele
# ("leader gone"). Antes de REUNIR ainda não adotou época; em SAIR/MANUTENCAO o
# líder pode já ter seguido adiante sem que isso seja aborto.
ESTADOS_COM_VIGIA_DA_EQUIPE = frozenset({
    PCPState.REUNIR,
    PCPState.CONFIGURAR_SAQUE,
    PCPState.ENTRAR,
    PCPState.PREPARAR_DENTRO,
    PCPState.LIMPEZA_1,
    PCPState.LIMPAR_SERVOS_1,
    PCPState.LIMPEZA_2,
    PCPState.SUB_BOSS_CORAL_GOBLIN,
    PCPState.LIMPAR_SERVOS_2,
    PCPState.BOSS_YE_CHUN,
    PCPState.WRAP_UP,
    PCPState.LOOT,
})


class PCPRoutine(RotinaDeCave):
    """A rotina de farm automatizado da dungeon Purple Cloud Palace."""

    NOME = "PCP"
    CAVE = "pcp"
    LARGADA = "largada do PCP"
    PASSO_DENTRO = 0.05
    PASSO_FORA = 0.3
    ESTADO_INICIAL = PCPState.SITUAR
    ESTADO_DE_RECUPERAR = PCPState.RECUPERAR
    ESTADOS_DENTRO_DA_CAVE = ESTADOS_DENTRO_DO_PCP
    ESTADOS_DE_BOSS = frozenset({PCPState.SUB_BOSS_CORAL_GOBLIN, PCPState.BOSS_YE_CHUN})
    # Aborto da equipe e da vigia são desfecho (vão para RECUPERAR sem traceback).
    ABORTOS_DE_ESTADO = (AbortoDaEquipe, AbortoDaRun)

    def __init__(self, ctx: BotContext) -> None:
        self.ctx = ctx
        self.nav = Navigator(ctx, mapa_pcp)
        self.combat = CombatePCP(ctx, self.nav)
        # O PORTÃO DA MONTARIA LUTA quando o jogo recusa montar em batalha, como
        # na BC. Faltava (30/11/2026, conta01): atacada no caminho de Cloud Island
        # até a porta, ficou ~90 s insistindo na montaria, sem bater, e a vida caiu
        # de 100% para 46%.
        self.nav.destravar_o_combate = self.combat.limpar_o_combate
        self.dado = DadoDoPCP(ctx)
        self.ui = EntradaDoPCP(ctx, self.nav)
        self.correio = CorreioDoPCP(ctx, self.nav, self.ui)
        # O `nick_do_reset` é o que deixa a conta SEM time definido entrar com a
        # conta de reset (usuário, 30/11/2026), como a HH e o Hollow.
        self.team = TeamService(ctx, nick_do_reset=lambda: ctx.settings.reset_nick)
        self.esconder = EsconderOsJogadores(ctx)
        self.state: PCPState = PCPState.SITUAR
        self._tempo_inicio_estagio: float = 0.0
        self._voltas_no_estado: int = 0
        self._ultimo_estado: PCPState | None = None
        self.vigia = VigiaDoPCP()
        # A equipe de 5 (líder/membro). `None` = conta solo, como antes.
        self.sinc: Sincronia | None = None
        # O ciclo da morte (`bot/morte.py`), montado na 1ª morte de cada `run()`.
        self._ciclo_da_morte = None
        self._sem_reviver = False   # o ciclo puxou o freio: o reviver não pega
        self._motivo_da_falha = ""  # o texto do último `_falhar`, para o RECUPERAR

    def _ao_comecar(self) -> None:
        """Resolve a equipe a cada `run()`: a lista pode ter mudado na tela."""
        achado = da_conta(self.ctx.config, self.ctx.account)
        self.sinc = Sincronia(self.ctx, *achado) if achado else None
        self._ciclo_da_morte = None   # a Fada pode ter mudado com a lista
        self.ctx.apply_camera()       # a pose da BC/HH, como na largada delas

    def run(self, *args, **kwargs) -> None:
        try:
            super().run(*args, **kwargs)
        finally:
            if self.sinc is not None:
                self.sinc.fechar()

    def _guard(self, esperando: bool = False) -> None:
        """Verifica interrupções, pausas e o watchdog entre cada volta do ciclo.

        Com equipe: republica o estado no mural e, se for membro, vigia a época
        do líder (aborto "team") e a presença dele ("leader gone"). Depois, a vigia
        do PCP (teto do estágio, morto há muito, travado). `esperando`: a conta
        está numa barreira da equipe, parada de propósito -- não vale "travado".
        """
        self.ctx.raise_if_stopped()
        self.ctx.wait_if_paused()
        self.ctx.check_watchdog()
        if self.sinc is not None:
            self.sinc.publicar()
            if self.state in ESTADOS_COM_VIGIA_DA_EQUIPE:
                motivo = self.sinc.vigiar()
                if motivo:
                    raise AbortoDaEquipe(motivo)
        if self.state is not PCPState.RECUPERAR:   # a recuperação é dona da morte
            self._vigiar_a_run(esperando)

    def _vigiar_a_run(self, esperando: bool) -> None:
        """Pergunta à vigia; ela responde no máximo uma vez por segundo."""
        memoria = self.ctx.memory

        def ler(leitura):
            try:
                return leitura()
            except Exception:
                return None   # leitura que explode é "não sei", e não conta

        motivo = self.vigia.avaliar(
            time.time(), hp=ler(memoria.hp), pos=ler(memoria.position),
            em_batalha=ler(memoria.in_battle), estagio=self._estagio_vigiado(),
            vale_travado=not esperando and self.state in ESTADOS_QUE_PODEM_TRAVAR)
        if motivo:
            raise AbortoDaRun(motivo)

    def _estagio_vigiado(self) -> tuple[str, float, float] | None:
        """`(chave, teto, início)` do estágio que só a vigia limita, ou `None`."""
        cfg = self.ctx.settings.pcp
        fase = {PCPState.LIMPEZA_1: cfg.fase1_segundos,
                PCPState.LIMPEZA_2: cfg.fase2_segundos}.get(self.state)
        if fase is not None:
            return "phase", mapa_pcp.teto_da_fase(fase), self._tempo_inicio_estagio
        chave = ESTAGIO_DO_ESTADO.get(self.state)
        if chave is None:
            return None
        return chave, mapa_pcp.TETOS_DE_ESTAGIO[chave], self._tempo_inicio_estagio

    def _agir_na_espera(self) -> None:
        """O que a conta faz a cada pergunta de uma espera da equipe."""
        self._guard(esperando=True)
        self.sinc.aceitar_convites()

    # O TEXTO DO LOG É TEMPLATE FIXO (30/11/2026): `"PCP: " + mensagem` com os
    # valores em `*args`, e não f-string. O catálogo de tradução
    # (`locales/logs.json`) casa pelo template exato; com `"PCP: %s"` e o texto
    # inteiro no argumento, nenhuma linha do PCP saía em inglês nem espanhol.
    def _falhar(self, mensagem: str, *args, proximo: PCPState = PCPState.RECUPERAR) -> None:
        """Registra falha de estágio e direciona para o estado de recuperação."""
        self.ctx.log.warning("PCP: " + mensagem, *args)
        self._motivo_da_falha = mensagem % args if args else mensagem
        self._falhou = True   # a bolinha amarela: `RotinaDeCave._apurar_o_problema`
        self.state = proximo

    def _ir_para(self, estado: PCPState, motivo: str = "", *args) -> None:
        """Transição explícita de estado com registro em log (template + `args`)."""
        if motivo:
            self.ctx.log.info("PCP: " + motivo, *args)
        self.state = estado
        self._tempo_inicio_estagio = time.time()

    def _com_reset(self) -> bool:
        """Conta sem time definido (solo) e com conta de reset: o reset faz o time.

        SÓ PARA TESTE (`PCP_SOLO_COM_O_RESET`): o PCP de verdade é líder + 4.
        """
        return (PCP_SOLO_COM_O_RESET and self.sinc is None
                and bool(self.ctx.settings.reset_nick.strip()))

    # -- a largada fora da rota (`RotinaDeCave._voltar_a_rota_na_largada`) ----
    def _janela_de_venda(self):
        # O retorno do PCP é Teleport Stone > Guild Token > Return Charm (`correio.partir`).
        return SimpleNamespace(voltar_para_a_cidade=self.correio.partir)

    def _fora_da_rota(self) -> bool | None:
        """Nem dentro do PCP, nem em Cloud Island, nem numa zona de partida da
        viagem: a viagem não tem de onde partir (o `StonePrep` do FaustoBot).
        Sem posição não decide. Stone City pelo jogo a base já confere."""
        pos = self.ctx.memory.position()
        if pos is None:
            return None
        return not (mapa_pcp.dentro_do_pcp(pos) or mapa_pcp.na_cloud_island(pos)
                    or mapa_pcp.perna_da_posicao(pos) is not None)

    # =========================================================================
    # Despachantes de Estado (_do_<estado em minúsculas>)
    # =========================================================================

    def _do_situar(self) -> None:
        """Descobre onde a conta está (dentro ou fora do PCP) para retomar."""
        ctx = self.ctx
        pos = ctx.memory.position()
        if pos is None:
            # Sem leitura não se age: o laço repete após o passo entre estados.
            ctx.log.info("PCP: sem leitura de posição; aguardando para me situar")
            return

        # Já dentro: como o Raaski ("Started inside the cave. Leaving before
        # starting a run"), sai e recomeça -- não sabemos em que fase estava.
        if mapa_pcp.dentro_do_pcp(pos):
            self._ir_para(PCPState.SAIR, "Situado DENTRO do PCP em %s; saindo para recomeçar", pos)
            return

        self._ir_para(PCPState.PREPARAR, "Situado em %s; iniciando preparação", pos)

    def _do_preparar(self) -> None:
        """Prepara montaria e condições de viagem até a entrada em Cloud Island."""
        # Cada run começa SEM time (o Raaski sai dele no começo), e o líder
        # convida de novo na reunião. Conta solo não mexe no time dela.
        if self.sinc is not None and self.team.estado_do_time is True:
            self.team.sair_do_time()
        self._ir_para(PCPState.CORREIO, "Preparação concluída; vendo se é hora do correio")

    def _do_correio(self) -> None:
        """Se é a hora, vai ao Post Officer e volta à rota da viagem; depois viaja.

        Sem time (o `_do_preparar` acabou de sair dele). O mural bate durante a
        ida, porque a visita bloqueia por minutos sem passar pelo `_guard`.
        Falha do correio NÃO derruba a run -- só perdê-la na volta (fora da rota
        da viagem, sem como voltar a Stone City) derruba.
        """
        with self._mural_batendo():
            voltou = self.correio.rodar(self._guard)
        self.vigia.zerar()
        if not voltou:
            self._falhar("o correio me deixou fora da rota da viagem")
            return
        self._ir_para(PCPState.VIAJAR, "Correio resolvido; iniciando viagem para Cloud Island")

    def _do_viajar(self) -> None:
        """Da cidade a Cloud Island (pernas) e ao ponto do NPC de entrada."""
        pos = self.ctx.memory.position()
        if pos is None:
            return
        if mapa_pcp.dentro_do_pcp(pos):
            self._ir_para(PCPState.SAIR, "DENTRO do PCP em %s; saindo antes de viajar", pos)
            return
        if (mapa_pcp.perna_da_posicao(pos) in mapa_pcp.PERNAS_QUE_A_PEDRA_PULA
                and self.correio.pela_pedra()
                and mapa_pcp.perna_da_posicao(self.ctx.memory.position()) is None):
            self.correio.partir()   # a pedra caiu fora da rota: Guild Token/Return Charm
        if not mapa_pcp.na_cloud_island(self.ctx.memory.position()):
            if not mapa_pcp.VIAGEM_PELAS_PERNAS:
                self._falhar("fora de Cloud Island (%s) e a viagem pelas pernas está desligada", pos)
                return
            if not self.ui.viajar_para_cloud_island():
                self._falhar("a viagem até Cloud Island não completou")
                return
        if not self.ui.ir_ate_a_entrada():
            self._falhar("não parei no ponto do Soul of Flood Dragon")
            return
        self._ir_para(PCPState.REUNIR, "Na entrada em Cloud Island; reunindo equipe")

    def _do_reunir(self) -> None:
        """Reúne a equipe na entrada, fecha o time e libera a entrada."""
        if self.sinc is not None:
            problema = self.sinc.reunir(self._agir_na_espera)
            if problema:
                self._falhar(problema)
                return
        elif self._com_reset():
            problema = montar_com_o_reset(self.ctx, self.team,
                                          onde="no portão do time do PCP")
            if problema:
                self._falhar(problema)
                return
        self._ir_para(PCPState.CONFIGURAR_SAQUE, "Equipe sincronizada no ponto de encontro")

    def _do_configurar_saque(self) -> None:
        """O líder com "Golden" marcado põe o time em Golden (se o ponto foi medido).

        Conta solo não tem time e o membro não mexe no modo: só o líder. Falhar aqui
        NÃO derruba a run -- o time fica no modo que estiver (o padrão é Dice) e as
        fases continuam rolando o dado (`Sincronia.golden` fica falso).
        """
        if (self.sinc is not None and self.sinc.eh_lider
                and self.ctx.settings.pcp.distribuicao_dourada):
            self.sinc.golden = ligar_a_distribuicao_dourada(self.ctx)
            self.sinc.publicar(forcar=True)
        self._ir_para(PCPState.ENTRAR, "Distribuição configurada; iniciando entrada")

    def _do_entrar(self) -> None:
        """Fala com o 'Soul of Flood Dragon' até a POSIÇÃO provar que está dentro."""
        ctx = self.ctx
        reset_success_log_for_run(ctx)
        limite = time.time() + mapa_pcp.TETOS_DE_ESTAGIO["entering"]
        falhas = 0
        while time.time() < limite:
            self._guard()
            pos = ctx.memory.position()
            if mapa_pcp.dentro_do_pcp(pos):
                self._ir_para(PCPState.PREPARAR_DENTRO, "DENTRO do PCP em %s", pos)
                return
            if pos is not None and distancia(
                    pos, mapa_pcp.PONTO_ENTRADA_CLOUD_ISLAND) > mapa_pcp.PRECISAO_NO_PONTO_DO_NPC:
                self.ui.ir_ate_a_entrada()   # derivou: clique de longe erra o NPC
            # Cliques que saíram ou não, quem decide é a coordenada (topo da volta).
            falhas = 0 if self.ui.tentar_entrar() else falhas + 1
            if falhas >= mapa_pcp.TENTATIVAS_DE_ENCOSTAR:
                self._falhar("a mecânica de entrada falhou (diálogo/link/template)")
                return
        self._falhar("não entrei no PCP no teto do estágio 'entering'")

    def _do_preparar_dentro(self) -> None:
        """A manutenção de entrada: cura, buffs, pet, comida e pacote de Courage."""
        if self.sinc is not None:
            self.sinc.todos_dentro(self._agir_na_espera)
        elif self._com_reset():
            # Como a HH solo: a conta de reset já cumpriu o papel; desfazer agora
            # é a troca de time que reseta a cave para a próxima run.
            self.team.sair_do_time()
        # A pose da BC/HH a cada run (usuário, 28/11/2026): só o clique de reserva
        # da viagem (`entrada.ir_ate_o_link`) a aplicava, e a viagem é pela memória.
        self.ctx.apply_camera()
        # Cura (até 120 s), pet (até 10 s) e pacote bloqueiam sem passar pelo
        # `_guard`: o mural bate por fora, e a vigia recomeça do zero ao acabar.
        with self._mural_batendo():
            self._manutencao_de_entrada()
        self.vigia.zerar()
        self.ctx.stats.begin_run()
        self._ir_para(
            PCPState.LIMPEZA_1,
            "Iniciando Limpeza 1 (teto %ss, coleira %.0f)",
            self.ctx.settings.pcp.fase1_segundos, mapa_pcp.RAIO_COLEIRA_SPOT)

    def _manutencao_de_entrada(self) -> None:
        """O que a conta faz ao entrar, com o que o BC e a HH já têm (sem tecla nova).

        A ordem é a da HH (`_do_preparar_dentro`): CURAR primeiro (buff em quem vai
        morrer é buff perdido), BUFFS (o EnterBuff do Raaski), PET (invoca se o
        `summon_on_login` pede e ele sumiu), COMIDA (o `PetFeeder` decide pela grade
        e só alimenta se venceu) e, POR ÚLTIMO, o pacote de Courage -- só com a caixa
        `usar_pacote_de_coragem` marcada, e a pé (montado o jogo ignora o item). O
        pacote fica para depois porque o que a conta ganhou no dado da run anterior
        já está na bolsa. As poções de batalha (HP do motor, MP do bloco do PCP)
        agem dentro de cada luta (`CombatePCP._lutar`), não aqui.
        """
        ctx, combat = self.ctx, self.combat
        combat.curar_ao_entrar()
        combat.apply_buffs()
        if ctx.settings.pet.summon_on_login:
            combat.ensure_pet()
        combat.feed_pet()
        self._abrir_pacotes()

    def _abrir_pacotes(self) -> None:
        """Pacote de Courage: com a caixa marcada, abre TODO pacote que estiver na bolsa.

        Chamado na entrada, depois de cada dado que rolou item (Coral, servos da
        arena, Ye Chun) e no fim da run: o usuário pediu "sempre que tiver no
        inventário" (26/10/2026). A pé -- montado o jogo ignora o item --; sem
        pacote a rodada custa só a olhada da bolsa. Desmarcada, nem toca na bolsa.
        O mural bate por fora (a abertura bloqueia sem passar pelo `_guard`).
        """
        if not self.ctx.settings.pcp.usar_pacote_de_coragem:
            return
        with self._mural_batendo():
            if self.combat._preparar_para_agir("usar o pacote de Courage"):
                usar_os_pacotes_de_coragem(self.ctx)
        self.vigia.zerar()

    def _mural_batendo(self):
        """O mural da equipe bate enquanto uma chamada longa bloqueia (conta solo: nada)."""
        return self.sinc._batendo() if self.sinc is not None else nullcontext()

    def _do_limpeza_1(self) -> None:
        """Fase 1: `fase1_segundos` no spot (325, -49), preso à coleira de raio 4."""
        self._limpar_o_spot(mapa_pcp.FASE_1, self.ctx.settings.pcp.fase1_segundos,
                            PCPState.LIMPEZA_2, "Limpeza 1 concluída; iniciando Limpeza 2")

    def _do_limpeza_2(self) -> None:
        """Fase 2: `fase2_segundos` no spot (277, -28). Depois dela, os servos."""
        self._limpar_o_spot(mapa_pcp.FASE_2, self.ctx.settings.pcp.fase2_segundos,
                            PCPState.LIMPAR_SERVOS_1,
                            "Limpeza 2 concluída; limpando servos")

    def _limpar_o_spot(self, fase: mapa_pcp.Fase, segundos: float,
                       proximo: PCPState, motivo: str) -> None:
        """Uma limpeza: luta por tempo, morrer revive e continua, e a equipe se alinha."""
        prazo = time.time() + segundos

        def lutar() -> bool:
            restante = prazo - time.time()
            return restante > 0 and self.combat.limpar_o_spot(
                fase.rotulo, fase.centro, restante, self._guard) == MORRI

        if not self._revivendo_se_morrer(f"a limpeza {fase.rotulo!r}", lutar):
            return
        if self.sinc is not None:
            # O `GetReady(rótulo da fase, 180)` do Raaski; a Fada só segue.
            self.sinc.barreira(fase.rotulo, self._agir_na_espera, so_membros=True)
        self._rolar_o_dado(f"fim da fase {fase.rotulo!r}", so_sem_golden=True)
        self._ir_para(proximo, motivo)

    def _rolar_o_dado(self, motivo: str, *, esperar_a_janela: bool = False,
                      so_sem_golden: bool = False) -> None:
        """O `RollLootPcp` do Raaski: rola ou abandona as janelas de dado abertas.

        Conta solo não tem time e portanto não tem dado. `so_sem_golden`: em Golden
        só o boss cai no dado, então as fases e a varredura não rolam (os quatro
        pontos do Raaski); com o modo Golden não aplicado (`Sincronia.golden`
        falso) elas rolam, porque o jogo está no modo de dado padrão.
        `_guard` entra em cada rodada: o mural continua batendo e a vigia olhando.
        """
        if self.sinc is None or (so_sem_golden and self.sinc.lider_em_golden()):
            return
        if esperar_a_janela:
            self.dado.esperar_a_janela(self._guard, mapa_pcp.PAUSA_DROPS_POS_BOSS)
        r = self.dado.distribuir(self._guard)
        if r.total:
            self.ctx.log.info(
                "PCP: dado (%s): %d rolado(s), %d abandonado(s), %d sem imagem",
                motivo, len(r.rolados), len(r.abandonados), r.desconhecidos)
        if r.rolados:
            # Só o que se rola pode ter vindo para a bolsa: sem rolado, nada a abrir.
            self._abrir_pacotes()

    def _do_limpar_servos_1(self) -> None:
        """ClearSpecterServants no centro da fase 2, antes do Coral Goblin."""
        self._varrer_os_servos(mapa_pcp.FASE_2.centro, PCPState.SUB_BOSS_CORAL_GOBLIN,
                               "Servos varridos; avançando para o Coral Goblin")

    def _varrer_os_servos(self, centro: tuple[int, int], proximo: PCPState,
                          motivo: str, rolar_o_dado: bool = False) -> None:
        mortes = 0

        def lutar() -> bool:
            nonlocal mortes
            caidos, morri = self.combat.limpar_servos(centro, self._guard)
            mortes += caidos
            return morri

        if self._revivendo_se_morrer("a varredura dos Specter Servants", lutar):
            self._rolar_o_dado("servos da arena", so_sem_golden=rolar_o_dado)
            self._ir_para(proximo, motivo + " (%s servo(s) mortos)", mortes)

    def _do_sub_boss_coral_goblin(self) -> None:
        """Combate contra o Sub-boss Coral Goblin na arena (259, -12)."""
        self._enfrentar_o_boss(mapa_pcp.CORAL_GOBLIN, PCPState.LIMPAR_SERVOS_2,
                               "Coral Goblin derrotado; limpando servos")

    def _enfrentar_o_boss(self, nome: str, proximo: PCPState, motivo: str,
                          com_break_soul: bool = False) -> None:
        """KillCaveBoss: chega à arena, alinha a equipe, e luta até o boss cair.

        Passar do prazo de 15 min NÃO é falha (o Raaski loga "Gave up on X after
        15min - moving on." e segue); quem aborta um estágio parado é o teto do
        estágio, na vigia. Morrer é falha.
        """
        arena = mapa_pcp.ARENA_BOSSES
        self.combat.ir_ate(nome, arena, so_se_longe=True)
        if self.sinc is not None:
            # Chegar juntos: o tanker só puxa o boss com o time por perto. A Fada
            # só segue (barreira só de membros), como nas fases.
            self.sinc.barreira(nome, self._agir_na_espera, so_membros=True)
        prazo = time.time() + mapa_pcp.MAX_SEGUNDOS_BOSS   # absoluto: vale após reviver
        resultado = ""
        voltas = 0

        def lutar() -> bool:
            nonlocal resultado, voltas
            voltas += 1
            # Reviveu no boss (o `ClearAggroNearBoss` do FaustoBot): primeiro o que
            # está em volta, senão o aggro derruba de novo antes de o boss cair.
            if voltas > 1 and mapa_pcp.LIMPAR_OS_VIZINHOS_DA_ARENA and self.combat.limpar_os_vizinhos(
                    arena, mapa_pcp.RAIO_DO_AGGRO_AO_REVIVER,
                    mapa_pcp.TETO_DO_AGGRO_AO_REVIVER, self._guard, exceto=(nome,))[1]:
                return True
            resultado = self.combat.matar_o_boss(
                nome, arena, self._guard, prazo=prazo, com_break_soul=com_break_soul)
            return resultado == MORRI

        if self._revivendo_se_morrer(f"o {nome}", lutar):
            if resultado == CAIU:
                self._ir_para(proximo, motivo)
            else:
                self._ir_para(proximo, "desisti do %s no prazo; sigo adiante", nome)

    def _do_limpar_servos_2(self) -> None:
        """ClearSpecterServants na arena (259, -12), antes do Ye Chun."""
        self._varrer_os_servos(mapa_pcp.ARENA_BOSSES, PCPState.BOSS_YE_CHUN,
                               "Servos varridos; iniciando combate final contra Ye Chun",
                               rolar_o_dado=True)
        if self.state is PCPState.BOSS_YE_CHUN and mapa_pcp.LIMPAR_OS_VIZINHOS_DA_ARENA:
            self._limpar_os_vizinhos_da_arena()

    def _limpar_os_vizinhos_da_arena(self) -> None:
        """Antes do Ye Chun, como o FaustoBot: os peixes do Coral e o resto perto.

        `ClearNearbyMobs` (Specter Shark/Fish a até 5, no máximo 10) e
        `ClearMobsNear` (qualquer um a até 10, menos o Ye Chun, por 15 s). Morrer
        revive e repete, como as outras etapas; a run perdida já chamou `_falhar`.
        """
        arena, combat = mapa_pcp.ARENA_BOSSES, self.combat

        def lutar() -> bool:
            _, morri = combat.limpar_os_vizinhos(
                arena, mapa_pcp.RAIO_DOS_PEIXES_DO_CORAL,
                mapa_pcp.TETOS_DE_ESTAGIO["clearing"], self._guard,
                nomes=mapa_pcp.PEIXES_DO_CORAL, max_mortes=mapa_pcp.MAX_MORTES_DOS_PEIXES)
            return morri or combat.limpar_os_vizinhos(
                arena, mapa_pcp.RAIO_ANTES_DO_YE_CHUN, mapa_pcp.TETO_ANTES_DO_YE_CHUN,
                self._guard, exceto=(mapa_pcp.YE_CHUN,))[1]

        self._revivendo_se_morrer("os vizinhos da arena", lutar)

    def _do_boss_ye_chun(self) -> None:
        """Combate contra o Boss Final Ye Chun na arena (259, -12), com Break Soul."""
        self._enfrentar_o_boss(mapa_pcp.YE_CHUN, PCPState.WRAP_UP,
                               "Ye Chun derrotado! Iniciando wrap-up",
                               com_break_soul=True)

    def _do_wrap_up(self) -> None:
        """Os drops do Ye Chun caem: com equipe, rola o dado já (sem Golden ou com).

        É o 1º dos dois `RollLootPcp` incondicionais do Raaski em volta do Ye Chun.
        Conta solo não tem dado: fica a pausa cega dos drops de antes.
        """
        if self.sinc is None:
            self.ctx.tick(mapa_pcp.PAUSA_DROPS_POS_BOSS)
        self._rolar_o_dado("Ye Chun morto", esperar_a_janela=True)
        self._ir_para(PCPState.LOOT, "Wrap up concluído; coletando saque")

    def _do_loot(self) -> None:
        """O `GetReady("Ye Chun Killed")` do Raaski e o 2º dado incondicional."""
        if self.sinc is not None:
            self.sinc.barreira("Ye Chun Killed", self._agir_na_espera, so_membros=True)
        self._rolar_o_dado("fim da run")
        self._abrir_pacotes()
        self._ir_para(PCPState.SAIR, "Saque coletado; saindo da instância")

    def _do_sair(self) -> None:
        """Fala com o 'Soul of Flood Dragon' dentro até a POSIÇÃO provar que saiu."""
        ctx = self.ctx
        limite = time.time() + mapa_pcp.TETOS_DE_ESTAGIO["exit"]
        falhas = 0
        while mapa_pcp.dentro_do_pcp(ctx.memory.position()):
            self._guard()
            if time.time() >= limite:
                self._falhar("não saí do PCP no teto do estágio 'exit'")
                return
            if not self.ui.ir_ate_a_saida():
                falhas += 1
            elif self.ui.tentar_sair():
                break
            else:
                falhas += 1
            if falhas >= mapa_pcp.TENTATIVAS_DE_ENCOSTAR:
                self._falhar("a mecânica de saída falhou (ponto/diálogo/link/template)")
                return
        if ctx.stats.run_started_at:
            # `fechar_run` também grava no histórico diário (Estatísticas).
            ctx.fechar_run(ok=True)
            ctx.runs_completed += 1
        self._ir_para(PCPState.MANUTENCAO, "Fora do PCP")

    def _do_manutencao(self) -> None:
        """Executa manutenção de bolsas e reseta o ciclo para nova run."""
        if self.sinc is not None:
            self.sinc.encerrar_ciclo(abortado=False)
        self._ir_para(PCPState.SITUAR, "Manutenção concluída; reiniciando ciclo do PCP")

    def _do_recuperar(self) -> None:
        """Recupera o personagem após falha, queda ou morte (o `RecoverPcp`).

        A ORDEM é a do Raaski: a equipe cai JÁ (aborto do líder zera a época, e o
        membro vê "team"), depois, MORTO, revive; só então fecha a run e ressitua
        -- e o SITUAR de quem está dentro da cave manda SAIR (o `ExitCave`).
        Morto não fala com o NPC: o reviver vem antes de tudo.
        """
        ctx = self.ctx
        ctx.log.info("PCP: executando rotina de recuperação")
        self.vigia.zerar()
        if self.sinc is not None:
            self.sinc.encerrar_ciclo(abortado=True)
        if ctx.snapshot().dead and not self._reviver_na_cave("a recuperação",
                                                              para_continuar=False):
            return   # segue em RECUPERAR: a volta seguinte tenta de novo
        if ctx.stats.run_started_at:
            ctx.fechar_run(ok=False, motivo=categoria_da_falha(self._motivo_da_falha))
        self._motivo_da_falha = ""
        self._ir_para(PCPState.SITUAR, "Recuperação concluída; ressituando")

    # =========================================================================
    # Morte e reviver (bot/morte.py + a Fada)
    # =========================================================================

    def _revivendo_se_morrer(self, onde: str, lutar: Callable[[], bool]) -> bool:
        """Roda `lutar()` (`True` = morri); revive e repete, com teto por etapa.

        `True` = terminou sem a morte vencer. `False` = a run está perdida (já
        chamou `_falhar`): o interruptor está desligado, o reviver não deu certo,
        ou a etapa já reviveu `MAX_REVIVERES_POR_ESTAGIO` vezes.
        """
        for tentativa in range(mapa_pcp.MAX_REVIVERES_POR_ESTAGIO + 1):
            if not lutar():
                return True
            if tentativa == mapa_pcp.MAX_REVIVERES_POR_ESTAGIO or not (
                    mapa_pcp.REVIVAR_E_CONTINUAR_NA_CAVE
                    and self._reviver_na_cave(onde)):
                break
        self._falhar("morri em %s", onde)
        return False

    def _reviver_na_cave(self, onde: str, para_continuar: bool = True) -> bool:
        """O ciclo da morte (Fada, convite ou Ok), depois cura e buffs.

        `True` = de pé DENTRO da cave. O relógio do estágio anda o tempo gasto
        aqui (a vigia mede o estágio PARADO, não o que reviveu). Reviveu FORA da
        cave (um Jackstraw leva ao ponto de nascimento, que pode ser lá fora): a
        run está perdida, `False`. O reviver que não pega em 3 tentativas
        DESLIGA a função da conta (`_desligar_a_funcao`).
        """
        ctx = self.ctx
        comeco = time.time()
        ctx.log.warning("PCP: morri em %s -- ciclo da morte (Fada, convite ou Ok).",
                        onde)
        self._sem_reviver = False
        # O mural bate até a cura e os buffs acabarem: o líder que levanta e toma
        # 2+ poções (15 s cada) sem publicar deixa o mural passar dos 30 s e
        # derruba os membros com "leader gone".
        with self._mural_batendo():
            seguiu = self._ciclo().resolver()
            if seguiu and not self._sem_reviver and not ctx.snapshot().dead:
                self._curar_e_buffar_ao_voltar(para_continuar)
        if not seguiu or self._sem_reviver:
            self._desligar_a_funcao(
                f"o personagem morreu em {onde} e o reviver não o pôs de pé "
                "(nem a Fada, nem o Jackstraw, nem o Ok da morte). Veja o log, "
                "levante-o à mão e ligue o PCP de novo.")
        if ctx.snapshot().dead:
            ctx.log.warning("PCP: ainda morto depois do ciclo da morte.")
            return False
        self._morte_anotada = False    # de pé: a próxima morte é outra
        self.vigia.zerar()
        self._tempo_inicio_estagio += time.time() - comeco
        pos = ctx.memory.position()
        if pos is not None and not mapa_pcp.dentro_do_pcp(pos):
            ctx.log.warning("PCP: revivi FORA da cave (%s); a run está perdida.", pos)
            return False
        return True

    def _curar_e_buffar_ao_voltar(self, para_continuar: bool) -> None:
        """Cura e buffs de quem acabou de reviver e vai voltar à luta."""
        pos = self.ctx.memory.position()
        if para_continuar and (pos is None or mapa_pcp.dentro_do_pcp(pos)):
            self.combat.curar_ao_entrar()
            self.combat.apply_buffs()   # o EnterBuff do Raaski: buffs após reviver

    def _ciclo(self):
        """O ciclo da morte desta conta, montado uma vez por `run()`."""
        if self._ciclo_da_morte is None:
            self._ciclo_da_morte = reviver.montar(
                self.ctx, fada_do_time=self._login_da_fada,
                a_cada_espera=self._guard,
                anotar_no_historico=self._anotar_a_morte,
                puxar_o_freio=self._puxar_o_freio)
        return self._ciclo_da_morte

    def _login_da_fada(self) -> str:
        fada = self.sinc.equipe.fada if self.sinc is not None else None
        return fada.login if fada is not None else ""

    def _anotar_a_morte(self, _posicao, _em_batalha, _vizinhanca) -> None:
        """Uma morte, um cartão: o laço comum (`_vigiar_a_morte`) pode já ter anotado."""
        if not self._morte_anotada:
            self._morte_anotada = True
            anotar_morte_da_cave(self.ctx, self.NOME, self._fase_viva)

    def _puxar_o_freio(self) -> None:
        self._sem_reviver = True


__all__ = ["ESTADOS_DENTRO_DO_PCP", "PCPRoutine", "PCPState"]
