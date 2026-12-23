"""A rotina do Hollow, do LW e da quest de Super Skill.

Porte de `FaustoBot/src/MFXBot.Core/Caves/HollowBot.cs`, código testado no jogo
(`CONTINUAR-NO-CLAUDE-CODE.md`, seção 7.2): o comportamento é o dele, a estrutura
é a do BlazesBot. Cada `_do_*` é um bloco da cascata de `HollowRun`/`Lw`, e as
mensagens de log em inglês são as dele. Estado do porte: `docs/decisoes/hollow.md`.

O QUE MUDA POR SER AQUI:

  * papéis: `settings.app.time_logins` (como o PCP), e o nome da conta nas esperas
    é o LOGIN; só onde o jogo fala (lista de entidades) entra o nick;
  * `startBc` troca a função da conta e devolve o controle: o supervisor despacha a
    BC, e o Hollow não importa `bc/`;
  * morte FORA do SSC desliga a função, com o motivo na tela; dentro do SSC o morto
    espera o Hollow morrer (`fluxo.py`, `MorteNoSsc`). `TeamAbort` também desliga, mas só com a
    função já desligada na líder: se ela só caiu, o membro espera e retoma;
  * o Pet Fix do `Run` não está aqui: o supervisor o aplica ao abrir a sessão;
  * o `Delete` do Início é o `deletador` comum: a lista escolhida na conta é o
    interruptor (vazia, nem abre a bolsa).
"""
from __future__ import annotations

from ...config import CAVE_HOLLOW
from ...core.rota import distancia
from .. import caminho_do_jogo, emprestimo, fila_da_rota, quests_do_dia, soul_bell
from ..aceite_continuo import ligar as aceitar_sempre
from ..context import BotContext, FarmDesligado, StopRequested
from ..coordenador_de_grupo import AoEsperar, CoordenadorDeGrupo
from ..deletador import limpar_a_bolsa
from ..esconder import EsconderOsJogadores
from ..navegacao import Navigator
from ..rotina_de_cave import RotinaDeCave
from .andador import (
    TETO_PELO_CAMINHO_DO_JOGO,
    Andador,
    AtalhoDeCharmErrado,
    ErroDeCave,
    MorteNaCave,
    etapa_do_lw,
    na_fila,
)
from .combate import PRONTO, PreparoParaALuta, curar_e_esperar_o_time
from .conversa import (
    ConversaComNpc,
    ConversaDeQuest,
    Loja,
    preparo_em_stone,
    voltar_a_stone,
)
from .fluxo import (
    ESPERA_DA_SKILL_DE_VELOCIDADE,
    ESTADOS_DENTRO_DO_HOLLOW,
    TETO_DO_TELEPORTE,
    BlocosDoLw,
    CombateHollowRegistrado,
    HollowState,
    LargadaDoHollow,
    MorteNoSsc,
    _Fase,
    _guard_da_cave,
    _morto_confirmado,
)
from .mapa_hollow import (
    BOSS_HOLLOW,
    ETAPA_AT_CLEAR,
    ETAPA_AT_MDV,
    ETAPA_AT_SSC,
    ETAPA_INICIO,
    ETAPA_LW_AT_LAUREL,
    ETAPA_LW_AT_LW,
    ETAPA_LW_AT_STONE,
    ETAPA_LW_STONE_LAUREL,
    ETAPA_LW_TURN_IN,
    ETAPA_SUPER_SKILL,
    NPCS,
    PONTOS,
)
from .time_hollow import (
    DESTINO_DIRETO,
    DESTINO_PENDENTE,
    DESTINO_STONE,
    PROP_CURANDEIRA,
    PROP_DESTINO,
    PROP_FADA,
    PROP_FRACO,
    PROP_HOLLOW,
    PROP_HP_SEGURO,
    PROP_LW,
    PROP_SO_LW,
    EntradaNoSsc,
    TimeDoHollow,
    arrumar_o_so_lw,
    papel,
    prop,
    publicar,
    reclamar_o_time,
)

# A pausa entre estados, herdada do PCP. O `MainLoop` do HollowBot não tem pausa:
# ela é da estrutura daqui, onde o laço comum captura a exceção do estado e tenta
# de novo; sem pausa, um estado que falha na hora giraria sem freio.
PASSO_DENTRO_DA_CAVE = 0.05
PASSO_FORA_DA_CAVE = 0.3

TENTATIVAS_DA_PORTA_DO_SSC = 5

# O caminho do jogo para a esta distância do ponto da quest no Mystic Believer e a conversa
# sai pela memória dali. Era 5 u; 2 u porque o ponto é exato (usuário, 12/12/2026). Não medido.
PERTO_DO_PONTO_DA_QUEST = 2.0
# O `interact` do ClientGate faz o JOGO andar até o NPC; a quest sai pela memória
# antes de ele chegar, e o personagem seguia andando (usuário, 23/11/2026: "continua
# querendo se aproximar mais do NPC"). Para no lugar depois dela. Não medido.
PARADA_DEPOIS_DA_QUEST = 0.2
ESPERA_DA_PORTA_DO_SSC = 1.0


# `Cave`.
ESPERA_DA_FADA_ANTES_DE_CURAR = 5.0
ESPERA_DOS_MOBS_RESETAREM = 10.0
ESPERA_NO_PONTO_DE_LARGADA = 7.0
PASSO_DE_QUEM_NAO_ATACA = 1.0
DISTANCIA_DO_PASSO_DE_KITE = 2
ESPERA_DO_PASSO_DE_KITE = 1.0
PASSO_DO_HP_DO_TIME = 0.1

DISTANCIA_DA_PORTA_DO_LW = 10

# Até onde o `MainLoop` ainda entra em cada bloco.
ULTIMA_ETAPA_DO_HOLLOW = ETAPA_AT_SSC
ULTIMA_ETAPA_DO_LW = ETAPA_LW_TURN_IN
ETAPAS_DA_SUPER_SKILL = (ETAPA_INICIO, ETAPA_AT_MDV, ETAPA_SUPER_SKILL)
# Os blocos que começam já fora de Stone City: a líder não espera ali quem os usa.
ESTADOS_SEM_STONE = frozenset({HollowState.AT_MDV, HollowState.AT_CLEAR, HollowState.AT_SSC})


class HollowRoutine(EntradaNoSsc, PreparoParaALuta, LargadaDoHollow, BlocosDoLw, MorteNoSsc, RotinaDeCave):
    """Hollow, LW e Super Skill, em grupo ou solo."""

    NOME = "Hollow"
    CAVE = CAVE_HOLLOW
    LARGADA = "largada do Hollow"
    PASSO_DENTRO = PASSO_DENTRO_DA_CAVE
    PASSO_FORA = PASSO_FORA_DA_CAVE
    ESTADO_INICIAL = HollowState.DECIDIR
    ESTADO_DE_RECUPERAR = HollowState.DECIDIR
    ESTADOS_DENTRO_DA_CAVE = ESTADOS_DENTRO_DO_HOLLOW
    ESTADOS_SEM_F12 = ESTADOS_DENTRO_DO_HOLLOW
    FALHAS_SEGUIDAS = 3  # freio do laço sem run fechada: docs/decisoes/hollow.md

    def __init__(self, ctx: BotContext) -> None:
        self.ctx = ctx
        self.cfg = ctx.settings.hollow      # o objeto vivo: a tela edita este mesmo
        self.andador = Andador(ctx)
        self.combat = CombateHollowRegistrado(ctx, self.andador, self.cfg)
        self.conversa = ConversaComNpc(ctx, self.andador)
        self.quests = ConversaDeQuest(ctx, self.conversa)
        self.loja = Loja(ctx, self.conversa)
        self.time = TimeDoHollow(ctx, self.andador)
        self.nav = Navigator(ctx, exigir_montaria=False)   # painel de arredores
        self.esconder = EsconderOsJogadores(ctx)
        self.state = HollowState.DECIDIR
        self.equipe: CoordenadorDeGrupo | None = None
        self._e_lider = True
        self._lider = ""                    # `LeaderName`: "" na líder
        self._membros: list[str] = []
        self._zerar_a_execucao()

    def _zerar_a_execucao(self) -> None:
        self._etapa = ETAPA_INICIO
        self._run = 0
        self._turn_in = False
        self._hollow_feito = False          # os runs acabaram no Mystic Believer
        self._fase = _Fase.HOLLOW
        self._lw_solo = False               # vai sozinho até a porta do LW
        self._lw_fora: set[str] = set()     # na líder: os só LW, fora das esperas
        self._largada = True                # a 1ª decisão vai pela location()
        self._com_a_quest = False           # com a quest da run (ou ajudante: vai como quem tem)
        self._repor = False                 # gastou Return Charm: o Rich Man repõe
        self._falhas_seguidas = 0           # o freio: zera a cada run fechada
        self._ponto_da_cave = 0             # na líder: 1 = Fada liberada, 2 = "go" dado
        self._mortos_fora: set[str] = set()  # na líder: mortos fora das esperas do "go"

    def run(self, *args, **kwargs) -> None:
        try:
            super().run(*args, **kwargs)
        except StopRequested:
            self.ctx.log.info("Hollow parado (%s run(s)).", self._run)
            raise
        finally:
            # Sem sair do grupo, o relogin deixaria a entrada antiga parecendo "leader gone".
            if self.equipe is not None:
                self.equipe.dispose()
                self.equipe = None
            # Função ainda ligada (queda, memória ilegível): não é Start, o progresso fica.
            em_andamento = self.ctx.caves_em_andamento
            if self.ctx.account.cave_ligada == self.CAVE:
                em_andamento.add(self.CAVE)
            else:
                em_andamento.discard(self.CAVE)

    def _guard(self) -> None:
        """Parar, pausar e o watchdog entre estados."""
        self.ctx.raise_if_stopped()
        self.ctx.wait_if_paused()
        self.ctx.check_watchdog()

    def _fechar_a_run_aberta(self) -> None:
        if self.ctx.stats.run_started_at:
            self.ctx.fechar_run(ok=False)

    def _falhar(self, exc: ErroDeCave | str, *args: object) -> None:
        """`Guard`: volta à etapa 0; falhas contam em qualquer etapa até uma run fechar."""
        self.ctx.log.warning("Hollow: erro no caminho (%s).", exc := exc % args if args else exc)
        self._falhas_seguidas += 1
        if isinstance(exc, AtalhoDeCharmErrado):
            return self._parar_de_vez(f"Hollow parado: {exc} Confira o Return Charm no atalho de Cave Shortcuts.")
        if self._falhas_seguidas >= self.FALHAS_SEGUIDAS:
            return self._parar_de_vez(f"Hollow parado: {self._falhas_seguidas} falhas seguidas sem fechar uma run ({exc}).")
        self._falhou = True   # a bolinha amarela: `RotinaDeCave._apurar_o_problema`
        self._fechar_a_run_aberta()
        self._definir_etapa(ETAPA_INICIO)
        self._largada = True    # recomeça pela location(), como na largada
        self.state = HollowState.DECIDIR

    def _parar_de_vez(self, motivo: str) -> None:
        """Morte e `TeamAbort`: a conta fica online e parada, com o motivo na tela."""
        self._vigiar_a_morte()
        self._fechar_a_run_aberta()
        self._desligar_a_funcao(motivo)

    def _lider_saiu(self, motivo: str) -> None:
        """`TeamAbort`. Função ainda ligada na líder = queda: o bloco roda de novo e espera."""
        if self.ctx.config.lider_do_hollow(self.ctx.account) is None:
            self._parar_de_vez(f"Hollow abortado: {motivo}.")
        self.ctx.log.warning("Hollow abortado: %s.", motivo)
        self._fechar_a_run_aberta()

    def resetar_o_estado(self) -> None:
        """`ResetState`, o botão "Reset State". A configuração é zerada por quem chama."""
        self._etapa = ETAPA_INICIO
        self._run = 0
        self._hollow_feito = False
        if self.equipe is not None:
            self.equipe.state = ETAPA_INICIO

    # -- o progresso gravado ----------------------------------------------------

    def _salvar(self) -> None:
        try:
            self.ctx.config.save()
        except Exception as exc:
            self.ctx.log.warning("não consegui gravar o estado do Hollow: %s", exc)

    def _definir_etapa(self, etapa: int) -> None:
        """`SetState`."""
        self._etapa = etapa
        self.equipe.state = etapa
        self.cfg.current_state = etapa
        self._salvar()

    # -- a largada --------------------------------------------------------------

    def _antes_do_laco(self) -> None:
        self.andador.preparar_o_minimapa()

    def _publicar(self) -> None:
        """O que as outras contas consultam (a líder decide quem recebe o "ready")."""
        publicar(self.ctx, self.equipe, self._e_lider, self.combat.e_fada)

    def _a_cada_volta(self) -> None:
        self._publicar()      # o `Refresh`: a configuração é editada ao vivo

    @_guard_da_cave
    def _ao_comecar(self) -> None:
        """`Run`, até o `MainLoop`. O `join` é a cada `run()`: o relogin troca o `ctx`."""
        ctx, cfg = self.ctx, self.cfg
        # Início novo zera; só o relogin lê o progresso gravado (`docs/decisoes/hollow.md`).
        zerar = self.CAVE not in ctx.caves_em_andamento
        self._zerar_a_execucao()
        self._e_lider, lider, self._membros = papel(ctx.config, ctx.account)
        self._lider = "" if self._e_lider else lider
        if self._e_lider and reclamar_o_time(ctx, zerar):
            self._salvar()
        self.equipe = CoordenadorDeGrupo.join(ctx, self._e_lider, lider, self._membros)
        self.equipe.so_esperar(self._ativos)   # a barreira espera quem a rotina convida
        if self._e_lider:
            ctx.log.info("Hollow iniciado como líder (%s).", ", ".join(self._membros))
            if self.combat.e_fada or cfg.weak_char:
                ctx.log.warning("Hollow: na líder ou solo, fada só curando e personagem "
                                "fraco não valem: ninguém libera o \"ready\", ela luta.")
        else:
            ctx.log.info("Hollow iniciado como membro de [%s].", self._lider)
            # SAI DO TIME ANTERIOR JÁ NA LARGADA (usuário, 29/11/2026): a emprestada
            # do APP ficava no time de lá e o convite da líder não entrava.
            self.time.sair_de_time_sem_a_lider(self._lider)
            aceitar_sempre(ctx, self.CAVE, lambda: self.time._no_time_da_lider(self._lider), self.time.aceitador.check_and_accept)
        self._publicar()
        self.equipe.set_prop(PROP_DESTINO, DESTINO_PENDENTE if cfg.hollow_run else DESTINO_STONE)
        if not self._e_lider:   # a etapa só se lê depois que a líder zera o time
            self.equipe.esperar_a_lider()
        self.combat.invocar_e_alimentar()
        self._lw_solo, self._lw_fora = arrumar_o_so_lw(
            ctx, self.equipe, self._e_lider, self._lider, self._membros)
        if self._e_lider:       # `ClaimMember(keepDelete: false)`: membro nunca apaga
            limpar_a_bolsa(ctx, ctx.settings.keys.inventory)
        ctx.apply_camera()      # a pose da BC e da HH (especificação, 21/11/2026)
        self._etapa = ETAPA_INICIO if zerar else cfg.current_state
        self._run = 0 if zerar else cfg.current_run
        self._turn_in = cfg.should_deliver_quest and not self._so_ajudante
        self._reler_a_quest()

    # -- só LW -------------------------------------------------------------------

    def _porta_do_lw_precisa(self) -> bool:
        """`LwDoorNeeded`: alguém é só LW e a líder faz o Hollow."""
        if self._lw_solo:
            return True
        if self._e_lider:
            return self.cfg.hollow_run and any(
                prop(m, PROP_SO_LW) for m in self._membros)
        return prop(self._lider, PROP_HOLLOW) and any(
            prop(m, PROP_SO_LW) for m in self.equipe.others())

    def _porta_do_lw(self) -> None:
        """`LwDoor`: todos a até 10 m, o time refeito com todos e o Pick Mode em Free."""
        if self._e_lider:
            for membro in self._membros:
                if membro.lower() in self._lw_fora:
                    self.equipe.set_away(membro, False)
            self._lw_fora.clear()
        if self._lw_solo:
            self._descansar()
            self.ctx.log.info("Esperando o time na porta do LW...")
        self.equipe.get_ready_near("At LW Door", DISTANCIA_DA_PORTA_DO_LW,
                                  on_wait=self.combat.conferir)
        self._montar_o_time()
        self.equipe.get_ready("LW Team", on_wait=self.combat.conferir)
        if self._e_lider:
            self.time.pick_mode_free()
        self._lw_solo = False

    # -- o MainLoop --------------------------------------------------------------

    def _do_decidir(self) -> None:
        """`MainLoop`: Hollow enquanto houver run, depois LW, depois Super Skill.

        Só o Hollow repete. LW e Super Skill rodam uma vez cada: falha no LW zera
        a etapa e segue para a Super Skill, sem refazer o LW. A fase do `MainLoop`
        é, portanto, um dado separado de `_etapa`.
        """
        cfg = self.cfg
        if self._fase is _Fase.HOLLOW:
            if (cfg.hollow_run and not self._hollow_feito
                    and (self._run < max(1, cfg.hollow_run_times) or self._turn_in)
                    and self._etapa <= ULTIMA_ETAPA_DO_HOLLOW   # 3x por dia: `quests_do_dia`
                    and not quests_do_dia.hollow_acabou(self)):
                self._entrar_no_hollow()
                return
            self._fase = _Fase.LW
        if self._fase is _Fase.LW:
            self._fase = _Fase.SUPER_SKILL
            if cfg.lw_run and self._etapa <= ULTIMA_ETAPA_DO_LW and not quests_do_dia.ja_feita(self.ctx, cfg, quests_do_dia.LW):
                if cfg.hollow_run and self._hollow_feito:  # Hollow que acabou fora do MDV: o LW_START leva lá
                    self._entrar_no_lw()
                else:
                    self.state = HollowState.LW_START
                return
        if self._fase is _Fase.SUPER_SKILL:
            self._fase = _Fase.FIM
            if (cfg.super_skill_quest and not self._so_ajudante
                    and self._etapa in ETAPAS_DA_SUPER_SKILL and not quests_do_dia.ja_feita(self.ctx, cfg, quests_do_dia.SUPER_SKILL)):
                self.state = HollowState.SUPER_SKILL
                return
        self.state = HollowState.FIM

    def _entrar_no_hollow(self) -> None:
        """`HollowRun`, o começo: retoma na etapa gravada."""
        self.ctx.log.info("Hollow: etapa [%s] | run [%s] | entregar a quest: [%s]", self._etapa,
                          self._run, "sim" if self._turn_in else "não")
        if self._largada:
            self._largada = False
            self._rotear_a_largada()
        elif self._etapa < ETAPA_AT_MDV:
            self.ctx.log.info("Hollow: começando.")
            self.state = HollowState.HOLLOW_START
        else:
            self.state = {ETAPA_AT_MDV: HollowState.AT_MDV,
                          ETAPA_AT_CLEAR: HollowState.AT_CLEAR,
                          ETAPA_AT_SSC: HollowState.AT_SSC}[self._etapa]
        if self._ajudante and self.state in (HollowState.HOLLOW_START, HollowState.AT_MDV):
            self.state = HollowState.FAY_DE_STONE     # o ajudante nunca vai ao MDV
        self._marcar_o_destino(DESTINO_DIRETO if self.state in ESTADOS_SEM_STONE
                               else DESTINO_STONE)

    def _entrar_no_lw(self) -> None:
        """`Lw`, o começo: retoma na etapa gravada."""
        self.ctx.log.info("Começando a quest do LW.")
        etapa = self._etapa = etapa_do_lw(self.ctx, self._etapa, self._so_ajudante)
        if etapa < ETAPA_LW_AT_STONE:
            self.state = HollowState.LW_GET
            return
        if etapa == ETAPA_LW_AT_LAUREL:
            self.ctx.log.info("LW: em Stone City, indo para Laurel.")
        self.state = {ETAPA_LW_AT_STONE: HollowState.LW_AT_STONE,
                      ETAPA_LW_STONE_LAUREL: HollowState.LW_STONE_LAUREL,
                      ETAPA_LW_AT_LAUREL: HollowState.LW_AT_LAUREL,
                      ETAPA_LW_AT_LW: HollowState.LW_AT_LW,
                      ETAPA_LW_TURN_IN: HollowState.LW_TURN_IN}[etapa]

    # -- as peças de cada bloco ----------------------------------------------------

    def _voltar(self) -> bool:
        return voltar_a_stone(self.ctx, self.nav, self.combat.limpar)

    def _retornar(self) -> None:
        self._repor = self._voltar() or self._repor

    def _preparar_em_stone(self) -> None:
        self._repor = preparo_em_stone(self.ctx, self.andador, self.loja, self.nav,
                                       self._descansar, self.combat.montar,
                                       self._voltar, self._repor)

    def _ativos(self) -> list[str]:
        """`ActiveMembers` (líder): sem quem espera na porta do LW, a emprestada de volta ao APP e, no LW, quem não marcou o LW ("1"; fora do grupo também: a Fada sai no FIM, 11/12/2026). É também quem a barreira espera."""
        return [m for m in self._membros if m.lower() not in self._lw_fora and not emprestimo.saiu_da_hollow(self.ctx.config, m)
                and not (self.state.name.startswith("LW") and CoordenadorDeGrupo.prop_of(m, PROP_LW) != "1")]

    def _montar_o_time(self) -> None:
        self.time.montar(self._e_lider, self._lider, self._ativos())

    def _chegou(self, rotulo: str, etapa: int, sincronizar: bool = True,
                on_wait: AoEsperar = None) -> None:
        """`Arrived`: monta, espera o time na etapa e confere se há time.

        `sincronizar=False` é o Hollow: cada conta vem por uma rota (com quest por Stone e MDV, sem ela
        direto de Clear Water Dam); o time se junta no SSC (`EntradaNoSsc`). O LW segue sincronizado.
        """
        self._definir_etapa(etapa)
        self.ctx.log.info(rotulo)
        self.ctx.apply_camera()   # volta à pose da BC/HH se a rajada mudou
        if etapa in (ETAPA_AT_SSC, ETAPA_LW_AT_LW):   # o passo curto da BC e da HH (05/12/2026)
            self.nav.destravar_ao_entrar(rotulo)
        self.combat.montar()
        if self._lw_solo or not sincronizar:
            return
        self.equipe.wait_for_team_sync(etapa, on_wait or self.combat.conferir)
        if (self.ctx.memory.tamanho_do_time() or 0) <= 0:
            self._montar_o_time()

    def _stone_e_time(self) -> None:
        """`StoneAndTeam`: Stone City, GetReady, time refeito, GetReady, Pick Mode.

        Só entra no GetReady e no time quem passa por Stone City: o ajudante (ou
        quem já tem a quest) que está em Clear Water Dam vai direto à porta do SSC e
        o time dele se faz lá (`_garantir_o_time`). A líder tira esses das esperas
        (`set_away`) só enquanto dura isto. Se é a líder que não passa por Stone, o
        membro que passa não tem com quem sincronizar: segue para Clear Water Dam.
        """
        self._preparar_em_stone()
        if not self._e_lider:
            if not self._passa_por_stone(self._lider) or self.andador.passou_de_stone(self._lider):
                self.ctx.log.info("Hollow: a líder não passa por Stone City; o time se faz na porta do SSC.")
                return
            self.equipe.get_ready("", on_wait=self._esperando_em_stone)
            self._montar_o_time()
            self.equipe.get_ready("", on_wait=self._esperando_em_stone)
            return
        ativos = self._ativos()
        pulam = [m for m in ativos if not self._passa_por_stone(m) or self.andador.passou_de_stone(m)]
        for membro in pulam:
            self.ctx.log.info("[%s] vai direto à porta do SSC; não espero em Stone City.", membro)
            self.equipe.set_away(membro, True)
        try:
            self.equipe.get_ready("", on_wait=self._esperando_em_stone)
            veem_stone = [m for m in ativos if m not in pulam]
            montar = bool(veem_stone) or not ativos   # só diretos: nada a montar aqui
            if montar:
                self.time.montar(True, self._lider, veem_stone, ativos, novo=True)
            self.equipe.get_ready("", on_wait=self._esperando_em_stone)
        finally:
            for membro in pulam:
                self.equipe.set_away(membro, False)
        if montar:
            self.time.pick_mode_free()

    def _teleportar_para_mdv(self) -> None:
        self.ctx.log.info("Teleportando para MDV.")
        self.conversa.teleportar_para("pandaMdv", "pandaMdv", TETO_DO_TELEPORTE)

    def _perto_do_mystic_believer(self) -> None:
        """A quest pela memória só precisa do NPC na lista de entidades: o caminho
        do jogo para perto do ponto da quest, sem a rota gravada nem
        o ajuste (usuário, 23 e 28/11/2026: "não precisa chegar tão perto"). O ponto é
        o do usuário, ~8 u do NPC. Até 2 vezes: o AutoWalk parou a 64 u (28/11/2026)."""
        alvo = PONTOS["questMysticBeliever"]
        for _ in range(2):
            desfecho = caminho_do_jogo.andar(self.ctx, alvo, teto=TETO_PELO_CAMINHO_DO_JOGO, perto=PERTO_DO_PONTO_DA_QUEST)
            pos = self.ctx.memory.position()
            self.ctx.log.info("Mystic Believer pelo caminho do jogo: %s, a %s u do NPC", desfecho, "?" if pos is None else f"{distancia(pos, PONTOS['nearMysticBeliever']):.1f}")
            if desfecho == "chegou":
                return

    def _quest_no_mystic(self, acao, esperado: str) -> bool:
        """Pela memória de onde parou; não deu, o ajuste até o ponto da quest e a reserva
        por clique, que precisa dele."""
        if self.quests.pela_memoria(acao, esperado):
            self.andador.parar_aqui(PARADA_DEPOIS_DA_QUEST)
            return True
        self.andador.ajustar_ate(PONTOS["questMysticBeliever"])   # o único ponto (12/12/2026)
        return self.quests.quest(acao, esperado)

    def _trocar_o_heroi(self) -> None:
        """Courage Herald (quest 2612): 1 Hero Badge por 200 Courage Badge, só pela memória
        (sem clique medido de reserva). Quando trocar: `bot/soul_bell.garantir`."""
        if self.quests.pela_memoria(NPCS["courageHeraldGet"], ""):
            self.quests.pela_memoria(NPCS["courageHeraldDeliver"], "Quest Reward")

    def _trocar_a_coragem(self) -> None:
        """`CourageExchange`: pega a troca, Esc (fecha a janela que fica em cima) e entrega."""
        self.andador.ir_direto_ao_fim("courageMerchant")
        if self.quests.quest(NPCS["courageMerchantGet"], "Courage Badge 90"):
            if not self.conversa.fechar_dialogo():   # sem gate, o Esc de antes
                self.combat.esc()
            self.quests.quest(NPCS["courageMerchantDeliver"], "Quest Reward")

    def _porta_do_ssc(self) -> None:
        """`SscDoor`: rota toSSC e ajuste exato, até 5 tentativas."""
        tentativa = 1
        while not (self.andador.tentar_andar("toSSC")
                   and self.andador.ajustar_ate(PONTOS["sscDoor"])):
            self.combat.conferir()
            if tentativa >= TENTATIVAS_DA_PORTA_DO_SSC:
                self.ctx.log.info("Desisti de andar até a porta do SSC.")
                raise ErroDeCave("não cheguei na porta do SSC.")
            self.ctx.log.info("Não cheguei na porta do SSC (tentativa %s).", tentativa)
            self.ctx.tick(ESPERA_DA_PORTA_DO_SSC)
            tentativa += 1

    def _time_em_combate(self) -> bool:
        """`TeamInBattle`, sem o só LW que ainda espera na porta do LW."""
        if self.ctx.memory.in_battle() is True:
            return True
        login_da_lider = self.ctx.account.login if self._e_lider else self._lider
        for nome in self.equipe.others():
            if (self._etapa < ETAPA_LW_AT_LW and prop(nome, PROP_SO_LW)
                    and prop(login_da_lider, PROP_HOLLOW)):
                continue
            outro = CoordenadorDeGrupo.ctx_of(nome)
            if outro is not None and outro.memory.in_battle() is True:
                return True
        return False

    def _conferir_o_hp_do_time(self) -> None:
        """`CheckTeamHp`: eu, cada membro no HP seguro dele, e o "ready" às fadas."""
        ctx = self.ctx
        ctx.log.info("Conferindo o HP do time.")
        while self.combat.hp() < self.cfg.hollow_safe_hp:
            self.combat.conferir()
            ctx.tick(PASSO_DO_HP_DO_TIME)
        for membro in self._ativos():
            outro = CoordenadorDeGrupo.ctx_of(membro)
            if outro is None:
                continue
            self._esperar_o_hp_do_membro(membro, outro)
        self._liberar(PROP_FADA)

    def _esperar_o_hp_do_membro(self, membro: str, outro: BotContext) -> None:
        """Até o HP seguro dele; morto não se espera (o chefe vivo não deixa reviver)."""
        ctx = self.ctx
        seguro = CoordenadorDeGrupo.prop_of(membro, PROP_HP_SEGURO)
        limite = int(seguro) if seguro and seguro.isdigit() else 100
        while True:
            if _morto_confirmado(outro):   # duas leituras: zero de passagem não é morte
                ctx.log.info("[%s] está morto: sigo sem esperar o HP dele.", membro)
                return
            vida = outro.memory.vida_pct()
            hp = 100 if vida is None else int(vida)
            if hp >= limite:
                ctx.log.info("[%s] com HP seguro (%s%%).", membro, hp)
                return
            self.combat.conferir()
            ctx.tick(PASSO_DO_HP_DO_TIME)

    def _liberar(self, *marcas: str) -> None:
        """`ReleaseWaiting`: o "ready" no bot de cada membro com alguma das marcas."""
        for membro in self._ativos():
            if any(prop(membro, marca) for marca in marcas):
                self.ctx.log.info("[%s]: pronto, podemos ir.", membro)
                CoordenadorDeGrupo.send(membro, PRONTO)

    def _fada_que_espera(self) -> bool:
        """Fada que cura até o "ready". A líder e a conta solo nunca recebem o recado."""
        return self.combat.e_fada and not self._e_lider

    def _fada_so_cura(self) -> bool:
        return self._fada_que_espera() and self.cfg.fairy_heal_only

    def _cave(self) -> None:
        """`Cave`: limpa, descansa, a líder confere o HP, e cada um no seu ponto."""
        ctx, combat, cfg = self.ctx, self.combat, self.cfg
        combat.desmontar()
        self._ponto_da_cave = 0
        curandeira = self._fada_so_cura()
        if cfg.conta_fraca and not self._e_lider:
            # Nada na limpeza; a fada cura depois dela, antes do chefe (usuário, 28/11/2026).
            self._esperar_a_limpeza(lambda: self.equipe.message == PRONTO)
            if self._fada_que_espera():
                combat.curar_como_fada(self.equipe, no_chefe=False)
        elif curandeira:
            ctx.log.info("Fada: espero 5 s antes de curar...")
            ctx.tick(ESPERA_DA_FADA_ANTES_DE_CURAR)
            combat.curar_como_fada(self.equipe, no_chefe=False)
        else:
            try:
                combat.limpar_mobs(self._time_em_combate)
            finally:   # líder morta na limpeza também solta a fraca (revisão, 29/11/2026)
                self._marcar_a_limpeza(True)
            if self._fada_que_espera():
                combat.curar_como_fada(self.equipe, no_chefe=False)
        fila_da_rota.depois_da_limpeza(self)   # a fraca morta: buscar antes do chefe
        self._descansar_ate_o_hp_seguro()
        if self._e_lider:
            self._conferir_o_hp_do_time()
            self._ponto_da_cave = 1
            self._dispensar_os_mortos()
        self.equipe.get_ready("")
        self._ponto_da_cave = 2
        if self._e_lider:
            ctx.log.info("Esperando 10 s os mobs resetarem...")
        ctx.tick(ESPERA_DOS_MOBS_RESETAREM)
        if curandeira:
            self.andador.ajustar_ate(PONTOS["hollowSafe"])
            ctx.tick(ESPERA_NO_PONTO_DE_LARGADA)
            combat.curar_como_fada(self.equipe, no_chefe=True)
        elif cfg.weak_char and not self._e_lider:
            self._ficar_sem_atacar()
        elif combat.com_kite():
            self.andador.ajustar_ate(PONTOS["hollowKite"])
            ctx.tick(ESPERA_NO_PONTO_DE_LARGADA)
            self.andador.passo_ate(PONTOS["hollowFight"], DISTANCIA_DO_PASSO_DE_KITE,
                                   ESPERA_DO_PASSO_DE_KITE)
            if combat.matar_chefe(BOSS_HOLLOW, self.equipe):
                self._avisar_o_hollow_morto()
        else:
            self.andador.ajustar_ate(PONTOS["hollowFight"])
            if combat.matar_chefe(BOSS_HOLLOW, self.equipe):
                self._avisar_o_hollow_morto()
        if self._e_lider:
            self._liberar(PROP_CURANDEIRA, PROP_FRACO)

    def _ficar_sem_atacar(self) -> None:
        """O personagem fraco: sentado no ponto dele até a líder mandar "ready"."""
        ctx = self.ctx
        self.andador.ajustar_ate(PONTOS["hollowWeakChar"])
        if ctx.memory.in_battle() is not True:
            self.combat.sentar()
        ctx.log.info("Personagem fraco: não vou atacar.")
        while self.equipe.message != PRONTO:
            self.combat.conferir()
            ctx.tick(PASSO_DE_QUEM_NAO_ATACA)
        self.equipe.clear_message()

    # -- os blocos do Hollow ---------------------------------------------------------

    @_guard_da_cave
    def _do_hollow_start(self) -> None:
        """`HollowRun`, `_state < 2`: Stone City, time, Courage Merchant, Panda MDV."""
        # A volta a mais só entrega a quest (eram 4 Soul Bells para 3 runs), SEM o time:
        extra = self._run >= max(1, self.cfg.hollow_run_times)   # a fada foi dispensada (30/11)
        (self._preparar_em_stone if extra else self._stone_e_time)()
        if self.cfg.exchange_sb and not extra:   # Hero Badge e coragem: `bot/soul_bell`
            soul_bell.garantir(self, quests_do_dia.soul_bells_que_faltam(self))   # uma por entrega
        # Sem troca, direto ao Panda, sem passar no Courage Merchant (usuário,
        # 23/11/2026: "se já tem soul bell não precisa ir até o NPC").
        self.andador.ir_direto_ao_fim("pandaMdv")
        self._definir_etapa(ETAPA_AT_MDV)
        self._teleportar_para_mdv()
        self.state = HollowState.AT_MDV

    @_guard_da_cave
    def _do_at_mdv(self) -> None:
        """`HollowRun`, `_state <= 2`: entrega e pega a quest; Clear Water Dam."""
        ctx = self.ctx
        self._chegou("Hollow: em MDV.", ETAPA_AT_MDV, sincronizar=False)
        self._perto_do_mystic_believer()
        if (self._turn_in and self.cfg.exchange_sb and soul_bell.quantas(ctx) == 0
                and not soul_bell.buscar_em_stone(self, TETO_DO_TELEPORTE)):
            return self._parar_de_vez("Hollow parado: sem Soul Bell para entregar a quest, sem Hero Badge e com menos de 90 Courage Badge.")
        if self._turn_in:
            quests_do_dia.entregar_o_hollow(self, NPCS["mysticBelieverDeliverHollow"])
        if self._run >= max(1, self.cfg.hollow_run_times):
            ctx.log.info("Hollow concluído.")     # o LW começa daqui
            self._hollow_feito = True
            self.state = HollowState.DECIDIR
            return
        self._pegar_a_proxima_quest()
        # Direto ao fim da rota pelo caminho do jogo: a rota gravada sai de perto do
        # Mystic e, do ponto da quest, voltava a um nó para trás (usuário, 23/11/2026).
        self.andador.ir_direto_ao_fim("teleFayMdv")
        self._definir_etapa(ETAPA_AT_CLEAR)
        ctx.log.info("Teleportando para Clear Water Dam.")
        self.conversa.teleportar_para("teleToClearWaterDam", "teleFayMdv", TETO_DO_TELEPORTE)
        self.state = HollowState.AT_CLEAR

    @_guard_da_cave
    def _do_at_clear(self) -> None:
        """`HollowRun`, `_state <= 3`: porta do SSC e entrada, com fila sem limite."""
        self._chegou("Hollow: em Clear Water Dam.", ETAPA_AT_CLEAR, sincronizar=False)
        self.combat._apertar(self.ctx.settings.keys.speed_skill, ESPERA_DA_SKILL_DE_VELOCIDADE)
        self._garantir_o_time()
        self._porta_do_ssc()
        # A etapa 4 só se grava DENTRO (`_do_at_ssc`): "etapa 4" quer dizer "na cave".
        self.ctx.log.info("Teleportando para o SSC.")
        self.conversa.teleportar_para("teleToSSC", "toSSC", None, self._time_na_porta_do_lw)   # convida quem chega (10/12)
        self.state = HollowState.AT_SSC

    @_guard_da_cave
    def _do_at_ssc(self) -> None:
        """`HollowRun`, fim: rota toHollow, `Cave()` e a run fechada."""
        ctx = self.ctx
        self._chegou("Hollow: no SSC.", ETAPA_AT_SSC, sincronizar=False)
        self._zerar_os_avisos_de_morte()
        self._marcar_a_limpeza(False)   # o "1" da run anterior não solta a fraca
        self._ponto_da_cave = 0   # o 2 da run anterior: a líder morta acharia que já deu o "go"
        self._mortos_fora.clear()
        # Morte aqui não desliga a função (usuário, 23/11/2026): o morto espera o
        # Hollow morrer e o fluxo segue daqui, como se a cave tivesse acabado.
        try:
            self._esperar_o_time_dentro()
            curar_e_esperar_o_time(self)   # na entrada, antes da rota (`time_hollow`)
            if quests_do_dia.HOLLOW_CONTA_COMO_RUN:
                ctx.stats.begin_run()
            # O resultado não é conferido: quem trava segue para a cave de onde estiver.
            # Voltar à cidade sozinho deixaria o time sem a fada.
            # Quem vai na frente e quem espera: `andador.na_fila` (a conta fraca vai atrás).
            fila_da_rota.rota_e_cave(self, lambda: self.andador.tentar_andar(  # + resgate
                "toHollow", fila_da_rota.na_rota(self, na_fila(
                    ctx, self.equipe, self._e_lider, self._lider, self.andador))),
                self._cave, MorteNaCave)
        except MorteNaCave:
            self._morto_ate_o_fim()
        finally:
            self._devolver_os_mortos()
            if self._e_lider:   # o rótulo liberado vale só para esta run
                self.equipe.esquecer_a_liberacao()
            # O destino também: sem isto a líder leria o da run anterior (revisão,
            # 23/11/2026); o decidir da próxima run o regrava.
            self._marcar_o_destino(DESTINO_PENDENTE)
        if quests_do_dia.refazer_o_ssc(self):   # chefe vivo: a run não conta, refaz daqui
            return
        if quests_do_dia.HOLLOW_CONTA_COMO_RUN:
            ctx.fechar_run(ok=True)
            ctx.runs_completed += 1
        self._falhas_seguidas = 0
        # Só a run COM quest tem o que entregar; a quest foi gasta: a próxima é pega no MDV.
        self._turn_in = self._com_a_quest and not self._ajudante
        self._com_a_quest = self._ajudante
        self._run += 1
        self.cfg.current_run = self._run
        self.cfg.should_deliver_quest = self._turn_in
        self._hollow_feito = quests_do_dia.direto_ao_lw(self)   # e as duas entregas no fim
        self._definir_etapa(ETAPA_INICIO)
        self.state = HollowState.DECIDIR

    def _do_fim(self) -> None:
        """`MainLoop`, fim: zera a etapa; com `startBc`, só a líder passa para a BC. A
        função muda (ou desliga) só em Stone City, pelo item (usuário, 30/11/2026), e com
        o Return Charm gasto reposto (12/12/2026). Quem não é líder fica online, parada."""
        ctx = self.ctx
        self._preparar_em_stone()   # `preparo_em_stone`: volta sem andar e repõe o gasto
        self._definir_etapa(ETAPA_INICIO)
        funcao = ""
        if self.cfg.start_bc and self._e_lider:
            ctx.log.info("Hollow: começando a BC.")
            funcao = "bc"
        ctx.log.info("Hollow concluído.")
        ctx.config.definir_funcao_da_conta(ctx.account, funcao)
        self._salvar()
        raise FarmDesligado("Hollow concluído")


__all__ = ["ESTADOS_DENTRO_DO_HOLLOW", "HollowRoutine", "HollowState"]
