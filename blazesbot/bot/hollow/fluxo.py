"""O fluxo da rotina do Hollow: os estados, o guarda dos blocos, os blocos do LW e a morte no SSC.

Saiu de `routine.py` em 21/11/2026, sem mudança de comportamento, porque ele
chegou ao teto de linhas do portão. Os blocos do LW e da quest de Super Skill
são o porte de `HollowBot.LwOnly`, `Lw` e `SuperSkill` do FaustoBot e entram na
`HollowRoutine` como mixin: usam o estado dela (`self.ctx`, `self.andador`,
`self.combat`, `_chegou`, `_definir_etapa`...).
"""
from __future__ import annotations

import time
from collections.abc import Callable
from enum import Enum, auto
from functools import wraps
from typing import TYPE_CHECKING, Any

from ...core import stone_city
from ...core.caixas_do_reviver import ok_da_caixa_de_reviver, ok_do_convite_da_fada
from ...core.leituras_de_classe import assassin_deve_gastar
from ...core.rota import distancia
from .. import caminho_do_jogo, dialogo_pela_memoria, quests_do_dia, soul_bell
from ..andador_de_cave import ESPERA_DA_SKILL_DE_VELOCIDADE
from ..conversa_com_npc import TETO_DO_TELEPORTE
from ..coordenador_de_grupo import AbortoDoGrupo, CoordenadorDeGrupo
from ..morte import morte_confirmada
from ..navegacao import Navigator
from ..registro_de_luta import luta_registrada
from ..ui_do_jogo import UIDoJogo
from .andador import ErroDeCave, MorteNaCave, etapa_do_lw, fracas_do_grupo
from .combate import CombateHollow
from .conversa import PASSO_DA_CHEGADA
from .mapa_hollow import (
    ALCANCE_DE_MDV,
    BOSS_HOLLOW,
    BOSS_LW,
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
    LINK_CLEAR_WATER_DAM,
    LUGAR_DE_MDV,
    LUGAR_ENTRADA_DO_SSC,
    NPCS,
    PONTOS,
    RAIO_DO_MDV,
    ROTAS,
    dentro_do_ssc,
    em_clear_water_dam,
    lugar_lido,
)
from .time_hollow import (
    ENTRADA_DO_SSC,
    PROP_CURANDEIRA,
    PROP_FADA,
    PROP_FRACO,
    PROP_SO_LW,
    na_entrada_do_ssc,
    prop,
)

if TYPE_CHECKING:
    from .routine import HollowRoutine


class HollowState(Enum):
    """Os blocos da rotina; entre parênteses, a etapa gravada (`self._etapa`)."""

    DECIDIR = auto()            # o MainLoop: qual bloco roda agora
    HOLLOW_START = auto()       # (0) Stone City, time, Courage Merchant, Panda MDV
    AT_MDV = auto()             # (2) Mystic Believer, Transport Fay
    AT_CLEAR = auto()           # (3) porta do SSC
    AT_SSC = auto()             # (4) rota toHollow e a cave
    LW_START = auto()           # LW sem o Hollow (LwOnly)
    LW_GET = auto()             # pega a quest do LW no Mystic Believer
    LW_AT_STONE = auto()        # (7) Return Charm até Stone City
    LW_STONE_LAUREL = auto()    # (8) preparo em Stone City e teleporte a Laurel
    LW_AT_LAUREL = auto()       # (9) rota toLw e entrada no LW
    LW_AT_LW = auto()           # (10) Ice Mirror Faerie
    LW_TURN_IN = auto()         # (11) entrega no Mystic Believer
    SUPER_SKILL = auto()        # (12) Energy Charm e Arcane Warrior
    FAY_DE_STONE = auto()       # com a quest: Stone City -> Clear Water Dam
    FIM = auto()                # zera a etapa; `startBc` devolve o controle


class _Fase(Enum):
    """Onde o `MainLoop` está: só o Hollow repete, LW e Super Skill rodam uma vez."""

    HOLLOW = auto()
    LW = auto()
    SUPER_SKILL = auto()
    FIM = auto()


# Só os blocos em que o personagem está dentro de uma instância.
ESTADOS_DENTRO_DO_HOLLOW = frozenset({HollowState.AT_SSC, HollowState.LW_AT_LW})



def _guard_da_cave(bloco: Callable[[HollowRoutine], None]) -> Callable[[HollowRoutine], None]:
    """O `Guard` e os `catch` do `Run`: o que encerra um bloco sem ser defeito."""
    @wraps(bloco)
    def rodar(self: HollowRoutine) -> None:
        try:
            bloco(self)
        except ErroDeCave as exc:
            self._falhar(exc)
        except MorteNaCave:
            self._parar_de_vez("morreu no Hollow; parando o bot.")
        except AbortoDoGrupo as exc:
            self._lider_saiu(exc.motivo)
    return rodar


class BlocosDoLw:
    """`LwOnly`, `Lw` e `SuperSkill`."""

    # O contrato com a `HollowRoutine`: o que estes blocos usam dela.
    ctx: Any
    cfg: Any
    andador: Any
    combat: Any
    conversa: Any
    equipe: Any
    loja: Any
    quests: Any
    time: Any
    state: HollowState
    _etapa: int
    _e_lider: bool
    _lw_solo: bool
    _so_ajudante: bool
    _chegou: Any
    _definir_etapa: Any
    _entrar_no_lw: Any
    _fada_so_cura: Any
    _garantir_o_time_no_lw: Any
    _liberar: Any
    _porta_do_lw: Any
    _porta_do_lw_precisa: Any
    _preparar_em_stone: Any
    _retornar: Any
    _stone_e_time: Any
    _teleportar_para_mdv: Any
    _time_na_porta_do_lw: Any; _time_no_inicio_do_lw: Any  # noqa: E702
    _perto_do_mystic_believer: Any; _quest_no_mystic: Any  # noqa: E702

    @_guard_da_cave
    def _do_lw_start(self) -> None:
        """`LwOnly`: o caminho até o Mystic Believer, sem ter feito o Hollow."""
        self._time_no_inicio_do_lw()
        self._etapa = etapa_do_lw(self.ctx, self._etapa, self._so_ajudante)  # vale o lugar
        if self._etapa < ETAPA_LW_AT_STONE:
            self.ctx.log.info("LW: começando.")
            # Etapa 2 = já em MDV; qualquer outra (até sobra de um Hollow parado na SSC)
            # recomeça pela cidade.
            if self._etapa != ETAPA_AT_MDV:     # sem esperar o time: ele se faz na porta
                self._preparar_em_stone()
                if self._lw_solo:
                    self.time.sair(dismiss=False)
                self.andador.ir_direto_ao_fim("courageMerchant")
                self.andador.andar("pandaMdv")
                self._definir_etapa(ETAPA_AT_MDV)
                self._teleportar_para_mdv()
            self._chegou("Hollow: em MDV.", ETAPA_AT_MDV, sincronizar=False)
            self._perto_do_mystic_believer()    # de longe, sem a rota nem o ajuste
        self._entrar_no_lw()

    @_guard_da_cave
    def _do_lw_get(self) -> None:
        """`Lw`, `_state < 7`: pega a quest do LW no Mystic Believer."""
        if self._so_ajudante:
            self.ctx.log.info("LW: conta só como ajudante; não pega a quest.")
        else:
            self.ctx.log.info("LW: em MDV, pegando a quest.")
            self._quest_no_mystic(NPCS["mysticBelieverLW"], BOSS_LW)
        self._definir_etapa(ETAPA_LW_AT_STONE)
        self.state = HollowState.LW_AT_STONE

    @_guard_da_cave
    def _do_lw_at_stone(self) -> None:
        """`Lw`, `_state <= 7`: Guild Token e Return Charm até Stone City (`voltar_a_stone`)."""
        if not self.andador.em_stone():
            self._retornar()    # Guild Token e Return Charm, conferindo a chegada
        self._chegou("LW: em Stone City.", ETAPA_LW_AT_STONE, sincronizar=False)
        self._definir_etapa(ETAPA_LW_STONE_LAUREL)
        self.state = HollowState.LW_STONE_LAUREL

    @_guard_da_cave
    def _do_lw_stone_laurel(self) -> None:
        """`Lw`, `_state <= 8`: preparo em Stone City e teleporte para Laurel."""
        self.ctx.log.info("LW: em Stone City, indo para Laurel.")
        self._preparar_em_stone()
        self._definir_etapa(ETAPA_LW_AT_LAUREL)
        self.ctx.log.info("Teleportando para Laurel.")
        self.conversa.teleportar_para("teleToLaurel", "teleFay", TETO_DO_TELEPORTE)
        self.state = HollowState.LW_AT_LAUREL

    @_guard_da_cave
    def _do_lw_at_laurel(self) -> None:
        """`Lw`, `_state <= 9`: rota toLw, porta do LW e entrada, sem esperar o time."""
        self._chegou("LW: em Laurel.", ETAPA_LW_AT_LAUREL, sincronizar=False)
        self._garantir_o_time_no_lw()
        self.combat._apertar(self.ctx.settings.keys.speed_skill, ESPERA_DA_SKILL_DE_VELOCIDADE)
        self.andador.andar("toLw")
        if self._porta_do_lw_precisa():
            self._porta_do_lw()
        self._definir_etapa(ETAPA_LW_AT_LW)
        self.ctx.log.info("Teleportando para o LW.")
        self.conversa.teleportar_para("teleToLw", "toLw", None, self._time_na_porta_do_lw)
        self.state = HollowState.LW_AT_LW

    @_guard_da_cave
    def _do_lw_at_lw(self) -> None:
        """`Lw`, `_state <= 10`: rota toIceMirror e o Ice Mirror Faerie."""
        combat = self.combat
        self._chegou("LW: no LW.", ETAPA_LW_AT_LW, on_wait=self._time_na_porta_do_lw)
        self.andador.andar("toIceMirror")
        self.equipe.get_ready("", on_wait=combat.conferir)
        combat.desmontar()
        if self._fada_so_cura():
            combat.curar_como_fada(self.equipe, no_chefe=True)
        else:
            combat.matar_chefe(BOSS_LW)
            combat.limpar_em_volta()
            if self._e_lider:
                self._liberar(PROP_CURANDEIRA)
        self.equipe.get_ready("", on_wait=combat.conferir)
        self._definir_etapa(ETAPA_LW_TURN_IN)
        self.state = HollowState.LW_TURN_IN

    @_guard_da_cave
    def _do_lw_turn_in(self) -> None:
        """`Lw`, fim: Stone City, Panda MDV e a entrega no Mystic Believer."""
        self._preparar_em_stone()
        if not self._so_ajudante:   # sem quest, nada a entregar: o ajudante fica em Stone
            quests_do_dia.soul_bell_para_o_hollow_junto(self)   # a do Hollow que vai junto
            self.andador.ir_direto_ao_fim("courageMerchant")
            self.andador.andar("pandaMdv")
            self._teleportar_para_mdv()   # e sem esperar ninguém (usuário, 28/11/2026)
            self._chegou("LW: em MDV, entregando a quest.", ETAPA_LW_TURN_IN, sincronizar=False)
            self._perto_do_mystic_believer()
            if self._quest_no_mystic(NPCS["mysticBelieverLW"], "Quest Reward"):
                quests_do_dia.marcar(self.cfg, quests_do_dia.LW)   # 1x por dia
            quests_do_dia.entregar_o_hollow_junto(
                self, NPCS["mysticBelieverDeliverHollow"], TETO_DO_TELEPORTE)
        self._definir_etapa(ETAPA_INICIO)
        self.state = HollowState.DECIDIR

    @_guard_da_cave
    def _do_super_skill(self) -> None:
        """`SuperSkill`: Energy Charm e a quest no Arcane Warrior."""
        ctx, combat, andador = self.ctx, self.combat, self.andador
        ctx.log.info("Começando a quest da Super Skill.")
        combat.montar()
        d = andador.distancia(PONTOS["nearMysticBeliever"])
        if d is not None and round(d) < ALCANCE_DE_MDV:
            andador.andar("teleFayMdv")
            self._definir_etapa(ETAPA_SUPER_SKILL)
            ctx.log.info("Teleportando para Stone City.")
            self.conversa.teleportar_para("teleToStone", "teleFayMdv", TETO_DO_TELEPORTE)
        else:
            self._preparar_em_stone()
            andador.ir_direto_ao_fim("courageMerchant")
        self._definir_etapa(ETAPA_SUPER_SKILL)
        combat.montar()
        andador.ajustar_ate(PONTOS["stoneImmortalLee"])
        self.loja.comprar_energy_charm(NPCS["immortalLee"])
        andador.andar("toArcaneWarrior")
        self.quests.quest(NPCS["arcaneWarriorGet"], "Strong Energy Charm")
        if not self.conversa.fechar_dialogo():   # sem gate, o Esc de antes
            combat.esc()
        if self.quests.quest(NPCS["arcaneWarriorDeliver"], "Quest Reward"):
            quests_do_dia.marcar(self.cfg, quests_do_dia.SUPER_SKILL)   # 1x por dia
        self._definir_etapa(ETAPA_INICIO)
        self.state = HollowState.DECIDIR


# -- a largada (especificação do Hollow, usuário, 21/11/2026) ------------------

def rota_da_largada(local: str | None, com_a_quest: bool, etapa: int,
                    retomada: bool) -> HollowState:
    """A matriz da especificação: o primeiro bloco, pelo lugar lido na memória.

    Nas 6 localizações (Stone City, Moon Dragon Village e as 4 de Clear Water Dam)
    o bloco escolhido não usa Guild Token nem Return Charm; fora delas, o bloco
    volta a Stone City pelo Guild Token e depois pelo Return Charm. A etapa AT_SSC
    gravada, fora das 6, é a retomada de dentro do SSC.
    """
    if local == LUGAR_ENTRADA_DO_SSC and com_a_quest:
        return HollowState.AT_SSC
    em_stone = stone_city.nome_e_stone_city(local)
    em_cwd = em_clear_water_dam(local)
    # Etapa AT_CLEAR/AT_SSC gravada = a quest foi pega neste ciclo, mas só na
    # `retomada` (relogin com o Hollow ligado). Numa largada nova a etapa pode ser
    # de outro dia, e quem diz se há quest é o modal (conta01, 22/11/2026: a etapa
    # 4 de um teste antigo passou por cima do "Não" e o time foi ao SSC sem a quest).
    com_a_quest = com_a_quest or (retomada and etapa in (ETAPA_AT_CLEAR, ETAPA_AT_SSC))
    # Voltar para dentro do SSC só na retomada: largada nova com a etapa 4 velha
    # e o "Sim" do modal saiu de "Bewitcher Cave" direto para AT_SSC (conta01,
    # 23/11/2026 00:19). Fora das 6 e sem retomada, o bloco volta a Stone City.
    if (etapa == ETAPA_AT_SSC and com_a_quest and retomada
            and not (em_stone or em_cwd or local == LUGAR_DE_MDV)):
        return HollowState.AT_SSC
    if local == LUGAR_DE_MDV:
        return HollowState.AT_MDV
    if em_cwd and com_a_quest:
        return HollowState.AT_CLEAR
    if com_a_quest and not em_cwd:
        return HollowState.FAY_DE_STONE
    return HollowState.HOLLOW_START


def lugar_conferido(ctx: Any, local: str | None, pos: Any) -> str | None:
    """O nome do lugar, salvo quando a posição o desmente.

    conta01, 23/11/2026 02:05: no MDV, em (1447, 1345), a memória dizia "Stone
    City"; a largada foi pelo bloco de Stone e o Hollow tentou andar 2.200 u até
    o Panda. Nome desmentido vira MDV (perto do Mystic Believer) ou "não sei", e
    "não sei" volta a Stone City pelo Guild Token ou pela pedra.

    Bob, 25/11/2026 00:10:04: as duas contas paradas na entrada do SSC liam "Jail
    of Screw Bay" (a área da porta, nome preso); a largada foi AT_CLEAR, a rota da
    porta saiu de dentro da cave e a fada morreu. No ponto de nascer, vale a posição.
    """
    if na_entrada_do_ssc(pos) or dentro_do_ssc(pos):   # do nascer ao chefe (10/12/2026)
        if local != LUGAR_ENTRADA_DO_SSC:
            ctx.log.info("Hollow: o nome do lugar diz %r, mas estou dentro do SSC "
                         "em %s; vale a posição.", local, pos)
        return LUGAR_ENTRADA_DO_SSC
    if not stone_city.nome_desmentido_pela_posicao(pos, local):
        return local
    novo = LUGAR_DE_MDV if distancia(pos, PONTOS["nearMysticBeliever"]) <= RAIO_DO_MDV else None
    ctx.log.warning("Hollow: o nome do lugar diz %r, mas estou em %s; vale a posição: %s.",
                    local, pos, novo or "lugar desconhecido")
    return novo


class LargadaDoHollow:
    """O começo do Hollow pela `location()`, a quest da conta e a Fay de Stone."""

    # O contrato com a `HollowRoutine`: o que estes blocos usam dela.
    CAVE: str
    ctx: Any
    cfg: Any
    nav: Navigator
    state: HollowState
    _etapa: int
    _run: int
    _com_a_quest: bool
    _turn_in: bool
    _e_lider: bool
    _lider: str
    _definir_etapa: Any
    _salvar: Any
    _stone_e_time: Any
    andador: Any
    combat: Any
    equipe: Any
    quests: Any
    _quest_no_mystic: Any

    @property
    def _so_ajudante(self) -> bool:
        """`pegar_quests` desligado: a conta nunca pega nem entrega quest."""
        return not self.cfg.pegar_quests

    @property
    def _ajudante(self) -> bool:
        """Esta run vai sem quest: ajudante da config, ou o limite do dia chegou."""
        return self._so_ajudante or self._limite_do_dia()

    def _reler_a_quest(self) -> None:
        """Na entrada da sessão: a conta está com a quest do Hollow? Lê a memória."""
        ctx = self.ctx
        if self._so_ajudante:
            self._com_a_quest = True    # vai como quem já tem a quest, sem ter
            ctx.log.info("Hollow: conta só como ajudante: não pega quests.")
            return
        quest_id = NPCS["mysticBelieverGetHollow"].quest
        tem = dialogo_pela_memoria.tem_a_quest(ctx, quest_id)
        if tem is None:
            ctx.log.info("Hollow: sem leitura da lista de quests; trato como sem a quest.")
        # Com a quest já cumprida e por entregar, ela ainda está na lista: não é a próxima.
        self._com_a_quest = bool(tem) and not self._turn_in
        self._sincronizar_o_contador(quest_id, tem)

    def _sincronizar_o_contador(self, quest_id: int, na_lista: bool | None) -> None:
        """O contador do dia: o `Current` do jogo (quest na lista) vence a reserva."""
        cfg = self.cfg
        quests_do_dia.virar_o_dia(cfg)
        feitas = dialogo_pela_memoria.feitas_hoje(self.ctx, quest_id)
        if feitas is not None:
            cfg.quests_feitas_hoje = feitas[0]
        self.ctx.log.info("Hollow: quests do dia: %s/%s (%s).", cfg.quests_feitas_hoje,
                          feitas[1] if feitas else quests_do_dia.LIMITE_DO_HOLLOW,
                          "jogo" if feitas else "reserva")
        self._salvar()
        if na_lista is False and not self._turn_in and self._limite_do_dia():
            self._avisar_o_limite()

    def _limite_do_dia(self) -> bool:
        return quests_do_dia.limite_do_hollow(self.cfg)

    def _avisar_o_limite(self) -> None:
        """O limite do dia está CONFIRMADO (jogo ou reserva): a run em curso vai como
        ajudante, e não há outra (`quests_do_dia.hollow_acabou`). Não é estado:
        `_ajudante` relê o limite a cada consulta, e o dia novo o desfaz sozinho."""
        self._com_a_quest = True
        self.ctx.log.info("Hollow: limite diário do jogo (%s/%s); hoje não pego mais a quest.",
                          self.cfg.quests_feitas_hoje, quests_do_dia.LIMITE_DO_HOLLOW)

    def _pegar_a_proxima_quest(self) -> None:
        """No MDV, depois de entregar: pega a quest da próxima run, se o dia ainda deixa."""
        quests_do_dia.pegar_o_lw_junto(self, NPCS["mysticBelieverLW"], BOSS_LW)  # na última
        if self._ajudante:
            self.ctx.log.info("Hollow: ajudante; sigo sem pegar a quest.")
            self._com_a_quest = True
            return
        if self._com_a_quest:
            self.ctx.log.info("Hollow: já estou com a quest; direto para a Transport Fay.")
            return
        if self._limite_do_dia():   # o Mystic Believer não oferece mais: nem tenta
            return self._avisar_o_limite()
        quest_id = NPCS["mysticBelieverGetHollow"].quest
        self._quest_no_mystic(NPCS["mysticBelieverGetHollow"], BOSS_HOLLOW)
        tem = dialogo_pela_memoria.tem_a_quest(self.ctx, quest_id)
        self._com_a_quest = bool(tem)
        if tem is None:
            self.ctx.log.info("Hollow: sem leitura da lista de quests; esta run vai sem a quest.")
        self._sincronizar_o_contador(quest_id, tem)
        if tem is False and not self._limite_do_dia():
            # Só o limite CONFIRMADO vira ajudante; outra falha da conversa tenta de
            # novo na próxima run (revisão, 23/11/2026).
            self.ctx.log.info("Hollow: a quest não entrou e o limite do dia não está "
                              "confirmado; esta run vai sem ela, a próxima tenta de novo.")

    def _rotear_a_largada(self) -> None:
        """A primeira decisão da sessão: `location()` e a resposta do modal."""
        ctx = self.ctx
        local = self._lugar_de_largada()
        retomada = self.CAVE in ctx.caves_em_andamento
        self.state = rota_da_largada(local, self._com_a_quest, self._etapa, retomada)
        ctx.log.info("Hollow: largada em [%s], com a quest: %s, etapa gravada %s%s -> %s.",
                     local or "?", "sim" if self._com_a_quest else "não", self._etapa,
                     " (retomada)" if retomada else "", self.state.name)

    def _lugar_de_largada(self) -> str | None:
        """Cada conta larga pela PRÓPRIA `location()` (23/11/2026).

        Antes o membro lia a da líder, para o time inteiro cair no mesmo bloco e não
        travar as esperas de etapa. Essas esperas saíram: quem pega a quest vai por
        Stone City e MDV, quem já tem (ou é ajudante) e está em Clear Water Dam vai
        direto à porta do SSC, e o time se junta dentro da cave (`EntradaNoSsc`).
        """
        return lugar_conferido(self.ctx, lugar_lido(self.ctx), self.ctx.memory.position())

    def _chegou_em_clear_water_dam(self) -> bool:
        return em_clear_water_dam(caminho_do_jogo.nome_do_lugar(self.ctx), self.ctx.memory.position())

    def _esperando_em_stone(self) -> None:
        """`on_wait` das esperas de Stone City (`andador.conferir_a_espera_em_stone`)."""
        self.combat.conferir()
        self.andador.conferir_a_espera_em_stone(self.equipe.ativos() if self._e_lider else [self._lider])

    @_guard_da_cave
    def _do_fay_de_stone(self) -> None:
        """Com a quest: Stone City, time, e a Transport Fay direto a Clear Water Dam."""
        ctx = self.ctx
        self._stone_e_time()
        if self.cfg.exchange_sb and not self._ajudante:   # a Soul Bell da conferência do chefe
            soul_bell.garantir(self, quests_do_dia.soul_bells_que_faltam(self))
        self._definir_etapa(ETAPA_AT_CLEAR)
        ctx.log.info("Teleportando para Clear Water Dam.")
        busca, confirma = stone_city.NPC_DE_TRANSPORTE
        if not UIDoJogo(ctx, self.nav).viajar_pelo_transporte(
                busca=busca, confirma=confirma, link=LINK_CLEAR_WATER_DAM,
                ponto_do_npc=stone_city.PONTO_DE_FALAR_COM_A_FAY,
                precisao=stone_city.PRECISAO_NO_PONTO_DA_FAY,
                tentativas=stone_city.TENTATIVAS_DE_ENCOSTAR_NA_FAY,
                segundos_por_tentativa=stone_city.SEGUNDOS_POR_TENTATIVA_NA_FAY,
                chegou=self._chegou_em_clear_water_dam,
                teto_do_teleporte=TETO_DO_TELEPORTE,
                passo_da_espera=PASSO_DA_CHEGADA, rolar=True,  # o link é a reserva
                comando=stone_city.COMANDO_DA_FAY_PARA_CLEAR_WATER_DAM,
                posicao_do_npc=stone_city.POSICAO_DA_FAY,
                alcance_do_npc=stone_city.ALCANCE_DA_FAY):
            raise ErroDeCave("a Transport Fay de Stone City não me levou a Clear Water Dam.")
        self.state = HollowState.AT_CLEAR


# ============================================================================
# A MORTE DENTRO DO SSC: o morto espera o Hollow morrer e não desliga a função.
#
# Decisão do usuário (23/11/2026). Antes, `MorteNaCave` em qualquer bloco ia para
# `_parar_de_vez`. Agora, no estado AT_SSC, a rotina captura a exceção no próprio
# `_do_at_ssc` e entra em `MorteNoSsc._morreu_no_ssc`, que DEVOLVE o controle ao
# fluxo quando o Hollow morre (sair, Stone, MDV, entrega, nova quest). Fora do SSC
# (e no LW) a morte continua desligando a função, como antes.
#
# POR QUE AQUI E NÃO NO `_guard_da_cave`: o bloco abandonado (`_cave`) não tem como
# ser retomado, mas o que vem depois dele em `_do_at_ssc` (fechar a run, contar,
# voltar ao DECIDIR) é exatamente o que o morto precisa fazer quando o Hollow cai.
# Capturar dentro do bloco deixa o fluxo seguir sem estado novo.
#
# O QUE O MORTO FAZ (HOLLOW VIVO): NADA. Não clica no "Ok" comum nem no Jackstraw:
# eles revivem no início da cave e ele perderia a quest. O convite da Fada ele
# aceita (ela o põe no pé dela, perto do chefe). Vivo de novo (Fada, ou os ~5 min
# do jogo), também espera calado: lutar de volta não foi pedido nem medido.
#
# O QUE O MORTO FAZ (HOLLOW MORTO): revive pela ordem Fada, Saddle, Jackstraw, "Ok"
# comum (`ok_da_caixa_de_reviver(aceitar_saddle=True)`). Com Fada viva no time espera
# o convite dela até `PRAZO_DA_FADA_PARA_REVIVER` (regra do usuário, REGRAS-DO-JOGO).
#
# TODOS MORTOS (time ativo + eu, ou a conta solo): revive pela mesma ordem, SEM o
# ponto fixo de reserva (nada de clique às cegas com o chefe vivo) e PARA a função
# dentro da cave, esperando o usuário. A decisão é publicada (`PROP_TODOS_MORTOS`)
# antes de reviver: quem revive primeiro deixa o grupo e os outros não veriam mais
# o morto.
#
# O SINAL "o Hollow morreu" é `PROP_HOLLOW_MORTO`, publicada por quem sai do
# `matar_chefe(BOSS_HOLLOW)` (e zerada no começo de cada run). Quem for o morto lê
# a prop de qualquer membro. A líder morta ANTES do "go" cumpre sozinha o papel
# dela (liberar a Fada, esperar os vivos e dar o "go"), senão o time vivo esperaria
# por ela para sempre.
#
# NÃO REUSA `CicloDaMorte`/`FadaDoTime` (acoplados ao APP): usa `core/caixas_do_reviver`
# e `bot/morte.morte_confirmada`.
#
# DEPENDÊNCIA CRUZADA: lê as props do `time_hollow` e o `CoordenadorDeGrupo`.
# ============================================================================

# As marcas que as contas publicam (`set_prop`), zeradas no começo de cada run.
PROP_HOLLOW_MORTO = "hollowDead"
PROP_TODOS_MORTOS = "teamDead"

# Quanto o morto espera a Fada reviver antes de usar o Saddle/Jackstraw/Ok: "no
# máximo 1 minuto" (usuário, docs/REGRAS-DO-JOGO.md).
PRAZO_DA_FADA_PARA_REVIVER = 60.0
# Cadência do morto que espera (leitura de memória e, no máximo, uma captura).
PASSO_DO_MORTO = 1.0
PASSO_DO_REVIVER = 0.5
# Teto para reviver, contado desde a MORTE. A caixa só aceita o "Ok" depois da
# contagem ("Revive will be permitted in N seconds") e o jogo revive sozinho em
# ~5 min (docs/REGRAS-DO-JOGO.md); 330 s cobre isso com folga. NÃO medido como
# borda (era 120 s, menor que a contagem: revisão de 23/11/2026).
TETO_DE_REVIVER_SOZINHO = 330.0


def _ler_hp(ctx: Any) -> int | None:
    try:
        return ctx.memory.hp()
    except Exception:
        return None


def _morto_confirmado(ctx: Any) -> bool:
    """A regra do projeto: vida `<= 0` em duas leituras seguidas."""
    return morte_confirmada(lambda: _ler_hp(ctx))


def _instante(nome: str, chave: str) -> float:
    """O instante (`time.time()`) que a conta publicou na marca; 0 = nenhum."""
    try:
        return float(CoordenadorDeGrupo.prop_of(nome, chave) or 0)
    except (TypeError, ValueError):
        return 0.0


def hollow_morreu(ctx: Any, grupo: CoordenadorDeGrupo, desde: float) -> bool:
    """Alguém do time (eu inclusive) publicou, DEPOIS de `desde`, que o chefe caiu.

    As marcas são instantes, não "1": a de outra conta que ainda não entrou nesta
    run (ou não zerou) é velha e não vale -- senão o morto clicaria o "Ok" com o
    chefe vivo (revisão, 23/11/2026). Mesmo processo, mesmo relógio.
    """
    return any(_instante(nome, PROP_HOLLOW_MORTO) > desde
               for nome in (ctx.account.login, *grupo.others()))


def todos_mortos(ctx: Any, grupo: CoordenadorDeGrupo) -> bool:
    """Eu e cada outro que está na cave, mortos em duas leituras.

    Conta caída (`ctx_of` `None`) NÃO conta como morta: sem leitura não se prova
    nada, e parar o time por isso seria pior. Os "só LW" esperam fora da cave.
    """
    if not _morto_confirmado(ctx):
        return False
    for nome in grupo.others():
        if prop(nome, PROP_SO_LW):
            continue
        outro = CoordenadorDeGrupo.ctx_of(nome)
        if outro is None or not _morto_confirmado(outro):
            return False
    return True


class MorteNoSsc:
    """O morto dentro do SSC, como mixin da `HollowRoutine`."""

    # O contrato com a `HollowRoutine`: o que este bloco usa dela.
    ctx: Any
    equipe: Any
    _e_lider: bool
    _lider: str
    _ponto_da_cave: int
    _mortos_fora: set[str]
    _entrei_no_ssc_em: float
    _morri_em: float
    _liberou_a_fada: bool
    combat: Any
    _ativos: Any
    _guard: Any
    _liberar: Any
    _parar_de_vez: Any
    _vigiar_a_morte: Any

    # -- os avisos do time ---------------------------------------------------

    def _zerar_os_avisos_de_morte(self) -> None:
        """Começo de cada run no SSC: nenhum sinal anterior a este instante vale."""
        self._entrei_no_ssc_em = time.time()
        self.equipe.set_prop(PROP_HOLLOW_MORTO, "0")
        self.equipe.set_prop(PROP_TODOS_MORTOS, "0")

    def _avisar_o_hollow_morto(self) -> None:
        """Quem saiu do `matar_chefe(BOSS_HOLLOW)`: o morto lê e revive."""
        self.equipe.set_prop(PROP_HOLLOW_MORTO, f"{time.time():.3f}")

    # -- a líder e os mortos antes do "go" -----------------------------------

    def _dispensar_os_mortos(self) -> None:
        """Líder: quem já está morto sai das esperas, senão o "go" nunca sai."""
        for membro in self._ativos():
            outro = CoordenadorDeGrupo.ctx_of(membro)
            if outro is not None and _morto_confirmado(outro):
                self.ctx.log.info("[%s] está morto: não espero por ele.", membro)
                self.equipe.set_away(membro, True)
                self._mortos_fora.add(membro.lower())

    def _resgate(self) -> tuple[list[tuple[int, int]], list[str], tuple[int, int]]:
        """Para o resgate da fraca (`bot/fila_da_rota`): nós da toHollow, fracas e a entrada."""
        return [(x, y) for x, y, _, _ in ROTAS["toHollow"]], fracas_do_grupo(self.equipe), ENTRADA_DO_SSC

    def _devolver_os_mortos(self) -> None:
        for membro in self._mortos_fora:
            self.equipe.set_away(membro, False)
        self._mortos_fora.clear()

    def _papel_da_lider(self) -> None:
        """Líder no chão antes do "go": libera a Fada e espera os vivos por ela."""
        if self._ponto_da_cave < 1:
            self._liberar(PROP_FADA)
            self._ponto_da_cave = 1
        if self._ponto_da_cave < 2:
            self._dispensar_os_mortos()
            self.equipe.get_ready("", on_wait=self._guard)
            self._ponto_da_cave = 2

    # -- o laço do morto -----------------------------------------------------

    def _morto_ate_o_fim(self) -> None:
        """A morte no SSC até o fim da luta. Revivido com o Hollow VIVO (pela Fada,
        no pé dela), volta a lutar (revisão, 23/11/2026: parado, o time podia ficar
        só com a Fada e ele, esperando para sempre)."""
        self._liberou_a_fada = False
        while self._morreu_no_ssc():
            try:
                if self.combat.matar_chefe(BOSS_HOLLOW, self.equipe):
                    self._avisar_o_hollow_morto()
                break
            except MorteNaCave:
                continue
        if self._e_lider and not self._liberou_a_fada:
            self._liberar(PROP_CURANDEIRA, PROP_FRACO)  # o fim do `_cave` que ela perdeu

    def _morreu_no_ssc(self) -> bool:
        """Volta de pé: True = o Hollow está vivo (volta a lutar); False = morreu."""
        ctx = self.ctx
        self._morri_em = time.monotonic()
        ctx.log.warning("Hollow: morri dentro do SSC; não desligo a função, espero o "
                        "Hollow morrer (sem clicar no reviver comum).")
        while True:
            self._guard()
            self._vigiar_a_morte()
            if self._e_lider:
                self._papel_da_lider()
            hp = _ler_hp(ctx)
            hollow_morto = hollow_morreu(ctx, self.equipe, self._entrei_no_ssc_em)
            if hp is not None and hp > 0:
                if not hollow_morto:
                    ctx.log.info("Hollow: estou de pé de novo com o Hollow vivo; volto a lutar.")
                return not hollow_morto
            if hp is not None and _morto_confirmado(ctx):
                if hollow_morto:
                    ctx.log.info("Hollow: o Hollow morreu; revivo.")
                    if self._e_lider:   # a Fada só sai do laço de cura pelo PRONTO dela
                        self._liberar(PROP_CURANDEIRA, PROP_FRACO)
                        self._liberou_a_fada = True
                    self._reviver_na_cave(esperar_a_fada=True, as_cegas=True)
                    return False
                if self._o_time_todo_morreu():
                    self._reviver_e_parar()
                self._aceitar_so_a_fada()
            ctx.tick(PASSO_DO_MORTO)

    def _o_time_todo_morreu(self) -> bool:
        grupo = self.equipe
        if any(_instante(nome, PROP_TODOS_MORTOS) > self._entrei_no_ssc_em
               for nome in grupo.others()):
            return True
        if todos_mortos(self.ctx, grupo):
            grupo.set_prop(PROP_TODOS_MORTOS, f"{time.time():.3f}")
            return True
        return False

    def _aceitar_so_a_fada(self) -> None:
        """Hollow vivo: o único clique do morto é o convite da Fada."""
        ctx = self.ctx
        ponto = ok_do_convite_da_fada(ctx.hwnd, ctx.log)
        if ponto is not None:
            ctx.log.info("Hollow: convite de reviver da Fada na tela; aceito.")
            ctx.click(ponto)

    def _reviver_e_parar(self) -> None:
        """Todos mortos: revive pela ordem, sem reserva às cegas, e para na cave."""
        self.ctx.log.warning("Hollow: o time todo morreu com o Hollow vivo; revivo e paro.")
        self._reviver_na_cave(esperar_a_fada=False, as_cegas=False)
        self._parar_de_vez(
            "o time todo morreu dentro do SSC com o Hollow vivo. A conta fica online e "
            "parada dentro da cave: ligue o Hollow de novo quando quiser.")

    def _ha_fada_viva(self) -> bool:
        """Fada do time, de pé e que não é a líder (ela luta e não revive)."""
        lider = (self._lider or "").lower()
        for nome in self.equipe.others():
            if nome.lower() == lider or not prop(nome, PROP_FADA):
                continue
            outro = CoordenadorDeGrupo.ctx_of(nome)
            if outro is not None and (_ler_hp(outro) or 0) > 0:
                return True
        return False

    def _reviver_na_cave(self, esperar_a_fada: bool, as_cegas: bool) -> None:
        """Fada (convite), Saddle, Jackstraw, "Ok" comum; volta com o personagem de pé."""
        ctx = self.ctx
        reserva = ctx.coords.revive_ok if as_cegas else None
        fada_viva = esperar_a_fada and self._ha_fada_viva()
        inicio = time.monotonic()
        while True:
            self._guard()
            hp = _ler_hp(ctx)
            if hp is not None and hp > 0:
                ctx.log.info("Hollow: revivi.")
                return
            passou = time.monotonic() - inicio
            if time.monotonic() - self._morri_em >= TETO_DE_REVIVER_SOZINHO:
                self._parar_de_vez(
                    f"não consegui reviver em {TETO_DE_REVIVER_SOZINHO:.0f} s dentro do "
                    "SSC. A conta fica online e parada: reviva à mão e ligue o Hollow.")
            convite = ok_do_convite_da_fada(ctx.hwnd, ctx.log)
            if convite is not None:
                ctx.click(convite)
            elif not (fada_viva and passou < PRAZO_DA_FADA_PARA_REVIVER):
                ponto = ok_da_caixa_de_reviver(ctx.hwnd, reserva, ctx.log, ctx=ctx,
                                               aceitar_saddle=True)
                if ponto is not None:
                    ctx.click(ponto)
            ctx.tick(PASSO_DO_REVIVER)


class CombateHollowRegistrado(CombateHollow):
    """O `CombateHollow` com a barra na página 1 e o log de cada luta
    (`bot/registro_de_luta`). Mora aqui porque `combate.py` e `routine.py` estão no
    teto de 800 linhas e o pacote no teto de 7 módulos."""

    def _luta(self, rotulo: str):
        teclas, memoria = self.ctx.settings.keys, self.ctx.memory
        detalhes = (f"classe {memoria.classe()} | ataques {self._ataques()} | "
                    f"AoE {teclas.aoe_skill or '-'} (usar={self.cfg.usar_aoe}) | "
                    f"cura {teclas.heal_skill or '-'} | "
                    f"passiva do Assassin gastar={assassin_deve_gastar(memoria)}")
        return luta_registrada(self.ctx, rotulo, detalhes)

    def limpar_mobs(self, time_em_combate: Callable[[], bool]) -> None:
        with self._luta("limpeza"):
            super().limpar_mobs(time_em_combate)

    def matar_chefe(self, nome: str, grupo: CoordenadorDeGrupo | None = None) -> bool:
        with self._luta(nome):
            return super().matar_chefe(nome, grupo)

    def curar_como_fada(self, grupo: CoordenadorDeGrupo, no_chefe: bool) -> None:
        with self._luta("cura no chefe" if no_chefe else "cura"):
            super().curar_como_fada(grupo, no_chefe)
