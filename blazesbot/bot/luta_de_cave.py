"""O combate de uma cave de boss, como o FaustoBot luta.

Porte das peças de combate de `Caves/CaveKit.cs` (`AttackRound`, `SearchTarget`,
`ReleaseTarget`, `Clear`, `ClearRadius`, `Rest`, `Mount`, `Dismount`, `Sit`), de
`Caves/HollowBot.cs` (`ClearMobs`, `KillBoss`, `Kite`, `FairyHeal`) e de
`Bot/PetCare.cs` (`SummonAndFeed`). Código testado no jogo: a ordem, as teclas, os
tempos e as mensagens são os dele. Do `CombatEngine` vem só a comida do pet.

ATAQUES PRÓPRIOS (usuário, 09/11/2026): a lista da cave vence a global inteira, e
o AoE entra em toda volta quando marcado, chefe inclusive.

SENTADO O PERSONAGEM AGE NORMALMENTE: o sentar é interruptor, e só sai depois da
leitura dizer que está em pé.

DEPENDÊNCIA CRUZADA: nasceu em `hollow/combate.py` e subiu em 15/12/2026. Quem usa
é `hollow/combate.CombateHollow`; mexer aqui mexe no Hollow. Não subiram: a
limpeza do LW, a conta fraca na limpeza e a cura na entrada do SSC.

CONTRATO com a cave: `perigo` (`Perigo`: chefe, ponto da luta, raio do kite),
`hp_seguro()`, `chefes_do_break_soul`, `_puxando()` e `cfg` com `ataques`,
`usar_aoe`, `aoe_ate_mana`, `kite_mode`, `fairy_heal_only`, `fairy_hybrid`,
`fairy_hybrid_heal_below_hp`, `use_bp_hp`, `use_bp_mana`, `tecla_mana` e
`tecla_mana_em_batalha`. As esperas pelo time e o "ready" chegam da rotina.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from ..core.identidade import (
    CLASSE_ASSASSIN,
    CLASSE_FAIRY,
    CLASSE_MONK,
    CLASSE_WIZARD,
    CLASSES_SEM_MANA,
)
from ..core.leituras_de_classe import LeitorDeSentado, break_point
from ..core.lista_de_entidades import Entidade, jogadores, ler, por_id
from ..core.opcoes_do_damage import ESPERA_DA_TECLA, ataques_da_funcao
from ..core.rota import distancia
from . import fada_na_cave
from .andador_de_cave import Andador
from .combate import CombatEngine
from .context import BotContext
from .coordenador_de_grupo import CoordenadorDeGrupo
from .fada_perto_do_aliado import Perigo, VigiaDaCura, chegar_perto, contas_por_nick
from .fada_reviver import (
    JANELA_DE_TENTATIVAS,
    MAXIMO_DE_TOQUES,
    PASSO_DA_ESPERA,
    TETO_DO_FEITICO,
)
from .formacao_no_chefe import Formacao
from .morte import morte_confirmada
from .rotacao_do_assassin import RotacaoDoAssassin

# O recado da líder que libera a fada e os personagens fracos.
PRONTO = "ready"

BREAK_POINT_CHEIO = 5

# 25/11/2026 (decisoes/hollow.md): desligados, o Hollow aperta a lista inteira, como a BC.
MONK_PELO_BREAK_POINT = False          # Monk: 1 tecla por volta pelo Break Point (FaustoBot)
SOLTAR_A_TECLA_NA_HORA = False         # hold=0, o `Keyboard.Send` do FaustoBot
ROTACAO_DO_ASSASSIN = True             # forte no buff, e a próxima se a passiva não andar

ESPERA_DO_ESC = 0.1
ESPERA_DO_RETRATO = 0.1
VEZES_DE_SOLTAR_O_ALVO = 20

ESPERA_DO_TAB_NA_BUSCA = 0.25
PASSO_DE_SAIR_DE_COMBATE = 0.1

# `ClearMobs`: 9 voltas no primeiro alvo, depois uma volta por segundo, soltando o
# alvo a cada 5.
ESPERA_DO_PRIMEIRO_TAB = 0.1
VOLTAS_DE_ABERTURA = 9
ESPERA_DA_VOLTA_DE_ABERTURA = 0.5
ESPERA_DA_VOLTA_DE_LIMPEZA = 1.0
ESPERA_DO_TAB_NA_LIMPEZA = 0.25
VOLTAS_ATE_SOLTAR_O_ALVO = 4
VEZES_SO_COM_MOB_PRESO = 3
ESPERA_DE_PARAR_NO_FIM_DA_LIMPEZA = 0.5

# Mob que não perde vida: 10 s de ataque e ainda com 80% ou mais.
SEGUNDOS_DE_MOB_PRESO = 10.0
VIDA_DE_MOB_PRESO = 80

# `ClearRadius`.
TETO_DA_LIMPEZA_COM_RAIO = 90.0
SEGUNDOS_DE_RAIO_VAZIO = 3.0
PASSO_COM_O_RAIO_VAZIO = 0.2
TABS_SEM_ACHAR_NO_RAIO = 15

# O sentar é interruptor, e a poção senta sozinha 0,4 a 0,8 s depois de usada: um X
# nesse intervalo levantaria.
SEGUNDOS_ENTRE_SENTAR = 2.0
ESPERA_DE_SENTAR = 0.1

# `Rest`.
ESPERA_DE_PARAR_PARA_DESCANSAR = 0.1
ESPERA_ANTES_DE_DESCANSAR = 0.5
ESPERA_DA_POCAO = 0.5
ESPERA_ANTES_DA_SUPER_SKILL = 1.0
ESPERA_DA_SUPER_SKILL = 1.0
PASSO_DO_DESCANSO = 0.1
VOLTAS_DO_DESCANSO = 145
MENOS_VOLTAS_COM_MANA_BAIXA = 5
MAIS_VOLTAS_COM_VIDA_CHEIA = 5
MENOS_VOLTAS_DO_WIZARD = 20
ESPERA_DE_PARAR_DEPOIS_DE_DESCANSAR = 0.5

# `Mount` e `Dismount`.
PASSO_DE_ESPERAR_O_COMBATE = 0.1
TENTATIVAS_DE_MONTAR = 10
ESPERA_DA_TECLA_DE_MONTAR = 0.5
VEZES_DE_ESPERAR_MONTAR = 60
PASSO_DE_ESPERAR_MONTAR = 0.1
ESPERA_DE_PARAR_AO_MONTAR = 0.1
ESPERA_DEPOIS_DE_PARAR_AO_MONTAR = 0.5
ESPERA_DEPOIS_DE_MONTAR = 0.5
VEZES_DE_ESPERAR_DESMONTAR = 20
PASSO_DE_ESPERAR_DESMONTAR = 0.1

TENTATIVAS_DE_ACHAR_O_CHEFE = 100
# Chegou e o chefe não aparece no TAB: desiste e segue (usuário, 10/12/2026: "se
# chegar la e nao encontrar o hollow em 10 segundos, dai sim pode voltar para Stone").
TETO_DE_ACHAR_O_CHEFE = 10.0

# `FairyHeal`.
ESPERA_DO_RETRATO_DO_MEMBRO = 0.3
ESPERA_DE_PARAR_DEPOIS_DE_CURAR = 0.1
ESPERA_DA_FADA_SEM_CURA = 0.5
VIDA_ATE_CURAR = 98
# Mana do reviver da Fada (medido, docs/REGRAS-DO-JOGO.md): abaixo disto nem toca.
CUSTO_DO_REVIVER = 1168

# `SummonAndFeed`.
ESPERA_DE_INVOCAR = 0.25
VEZES_DE_ESPERAR_O_PET = 60
PASSO_DE_ESPERAR_O_PET = 0.1
ESPERA_ANTES_DA_COMIDA = 0.2
ESPERA_DA_PRIMEIRA_COMIDA = 0.1
ESPERA_DA_SEGUNDA_COMIDA = 1.5


class _VigiaDeMobPreso:
    """O mob que apanha e não perde vida (o Grave Patrolman sobreposto aos dele)."""

    def __init__(self) -> None:
        self.id = 0
        self.desde = 0.0

    def preso(self, alvo: Entidade) -> bool:
        agora = time.monotonic()
        if alvo.id != self.id:
            self.id, self.desde = alvo.id, agora
            return False
        return (agora - self.desde >= SEGUNDOS_DE_MOB_PRESO
                and alvo.hp_pct is not None and alvo.hp_pct >= VIDA_DE_MOB_PRESO)


class LutaDeCave(CombatEngine):
    """O combate de uma conta numa cave de boss. A cave herda e implementa `hp_seguro`."""

    # Chefes em que a tecla de Break Soul é apertada a cada volta.
    chefes_do_break_soul: tuple[str, ...] = ()

    def __init__(self, ctx: BotContext, andador: Andador, cfg, perigo: Perigo) -> None:
        super().__init__(ctx)
        self.andador = andador
        self.cfg = cfg
        # Chefe, ponto da luta e raio (a distância do kite). Cave com vários chefes
        # troca o `perigo` antes de cada um.
        self.perigo = perigo
        self._leitor_de_sentado = LeitorDeSentado(ctx.memory)
        self._ultimo_sentar = -SEGUNDOS_ENTRE_SENTAR
        self._avisou_sem_reviver = False
        self._avisados_da_fada: set[str] = set()   # um aviso por morto (revisão)
        self._assassin = RotacaoDoAssassin(self)

    # -- leituras e o básico ------------------------------------------------

    def conferir(self) -> None:
        """`CaveKit.Tick`: parar, pausar e a morte (`MorteNaCave`)."""
        self.andador.conferir()

    def hp_seguro(self) -> int:
        """O HP (%) abaixo do qual a Fada não se arrisca: é da config da cave."""
        raise NotImplementedError

    def _puxando(self, grupo: CoordenadorDeGrupo, no_chefe: bool) -> bool:
        """Fada que não pode curar nem virar os mobs para ela agora (só revive)."""
        return False

    com_kite = fada_na_cave.com_kite   # Fada híbrida = kite sempre (13/12/2026)

    @property
    def e_fada(self) -> bool:
        return self.ctx.memory.classe() == CLASSE_FAIRY

    def hp(self) -> int:
        """`CaveKit.Hp`: sem leitura, 100."""
        vida = self.ctx.memory.vida_pct()
        return 100 if vida is None else int(vida)

    def mp(self) -> int:
        """`CaveKit.Mp`: sem leitura, 100."""
        mana = self.ctx.memory.mana_pct()
        return 100 if mana is None else int(mana)

    def _id_do_alvo(self) -> int:
        return self.ctx.memory.id_do_alvo() or 0

    def _alvo(self) -> Entidade | None:
        """`Target.CurrentEntity`: pela lista, onde o chefe também está."""
        return por_id(self.ctx.memory, self._id_do_alvo())

    def hp_do_alvo(self) -> int:
        """`CaveKit.TargetHp`: a lista e, fora dela, o quadro de alvo; sem os dois, 0."""
        alvo = self._alvo()
        if alvo is not None and alvo.hp_pct is not None:
            return alvo.hp_pct
        quadro = self.ctx.memory.alvo_atual()
        return 0 if quadro is None else int(quadro["pct"] * 100)

    def _sem_mana(self) -> bool:
        """`CaveKit.NoMana`."""
        return self.ctx.memory.classe() in CLASSES_SEM_MANA

    def _apertar(self, tecla: str, espera: float) -> None:
        """`CaveKit.Key`: tecla vazia não aperta nem espera."""
        tecla = (tecla or "").strip()
        if not tecla:
            return
        self.ctx.press(tecla, hold=0) if SOLTAR_A_TECLA_NA_HORA else self.ctx.press(tecla)
        if espera > 0:
            self.ctx.tick(espera)

    def esc(self) -> None:
        """`CaveKit.Esc`."""
        self._apertar("ESC", ESPERA_DO_ESC)

    def clicar_em_mim(self) -> None:
        """`CaveKit.ClickSelf`."""
        self.ctx.click(self.ctx.coords.own_portrait)
        self.ctx.tick(ESPERA_DO_RETRATO)

    def clicar_no_membro(self, slot: int, espera: float) -> None:
        """`CaveKit.ClickMember`, pelos retratos medidos em `core/coords.py`."""
        ponto = getattr(self.ctx.coords, f"team_member_{slot}", None)
        if ponto is None:
            return
        self.ctx.click(ponto)
        self.ctx.tick(espera)

    def soltar_alvo(self) -> None:
        """`CaveKit.ReleaseTarget`: Esc enquanto houver alvo."""
        memoria = self.ctx.memory
        for _ in range(VEZES_DE_SOLTAR_O_ALVO):
            hp = memoria.hp()
            if self._id_do_alvo() == 0 or hp is None or hp <= 0:
                return
            self.ctx.wait_if_paused()
            self.esc()

    # -- atacar --------------------------------------------------------------

    def _ataques(self) -> list[str]:
        """A lista do Hollow, se tiver tecla; senão, a global. Com as casas vazias (Monk/Assassin)."""
        return ataques_da_funcao(self.cfg.ataques, self.ctx.settings.keys.attack_skills)

    def volta_de_ataque(self) -> None:
        """`CaveKit.AttackRound`, com os ataques próprios e o AoE opcional."""
        memoria = self.ctx.memory
        # AOE ATÉ A MANA (usuário, 29/11/2026): abaixo do limite da aba Hollow, só
        # os ataques comuns -- a mesma regra do `aoe_until_mana_pct` da BC.
        if self.cfg.usar_aoe and self.mp() >= self.cfg.aoe_ate_mana:
            self._apertar(self.ctx.settings.keys.aoe_skill, ESPERA_DA_TECLA)
        ataques = self._ataques()
        classe = memoria.classe()
        if (MONK_PELO_BREAK_POINT and classe == CLASSE_MONK
                and (ponto := break_point(memoria)) is not None):
            self._apertar(self._ataque(ataques, ponto == BREAK_POINT_CHEIO),
                          ESPERA_DA_TECLA)
            return
        if ROTACAO_DO_ASSASSIN and classe == CLASSE_ASSASSIN and self._assassin.volta(ataques):
            return
        for tecla in ataques:
            self._apertar(tecla, ESPERA_DA_TECLA)

    @staticmethod
    def _ataque(ataques: list[str], o_segundo: bool) -> str:
        """A 1ª ou a 2ª tecla da lista; a que não existe é tecla vazia."""
        indice = 1 if o_segundo else 0
        return (ataques[indice] or "") if indice < len(ataques) else ""

    def procurar_alvo(self, nome: str, tentativas: int, teto: float | None = None) -> bool:
        """`CaveKit.SearchTarget`: TAB até o alvo ter o nome (ou `teto` segundos)."""
        memoria = self.ctx.memory
        if memoria.hp() == 0:
            return False
        self.ctx.log.info("Procurando [%s].", nome)
        fim = None if teto is None else time.monotonic() + teto
        for _ in range(tentativas):
            if fim is not None and time.monotonic() >= fim:
                self.ctx.log.warning("Não achei [%s] em %.0f s; sigo.", nome, teto)
                return False
            self.conferir()
            alvo = self._alvo()
            if alvo is not None and alvo.nome.lower() == nome.lower():
                self.ctx.log.info("Achei [%s].", nome)
                return True
            self._apertar(self.ctx.settings.keys.next_target, ESPERA_DO_TAB_NA_BUSCA)
        return False

    # -- limpar --------------------------------------------------------------

    def limpar(self) -> None:
        """`CaveKit.Clear`: desmonta, solta o alvo e bate até sair de combate."""
        memoria = self.ctx.memory
        self.desmontar()
        if self._id_do_alvo() != 0:
            self.esc()
        while memoria.in_battle() is True:
            self.conferir()
            alvo = self._alvo()
            if alvo is not None and alvo.eu:
                self.esc()
                self.ctx.log.info("Saindo da batalha: a mira estava em mim; ESC.")
            self.volta_de_ataque()
            self.ctx.tick(PASSO_DE_SAIR_DE_COMBATE)

    def limpar_mobs(self, time_em_combate: Callable[[], bool]) -> None:
        """`HollowBot.ClearMobs`: abertura no primeiro alvo e depois até o time sair.

        `time_em_combate`: eu ou alguém do time ainda em combate (`TeamInBattle`).
        """
        ctx = self.ctx
        if self._id_do_alvo() != 0:
            self.soltar_alvo()
        self._apertar(ctx.settings.keys.next_target, ESPERA_DO_PRIMEIRO_TAB)
        for _ in range(VOLTAS_DE_ABERTURA):
            self.conferir()
            self.volta_de_ataque()
            if self._id_do_alvo() != 0 and self.hp_do_alvo() == 0:
                self.esc()
            ctx.tick(ESPERA_DA_VOLTA_DE_ABERTURA)
        self._limpar_ate_o_time_sair(time_em_combate)
        self.andador.parar_aqui(ESPERA_DE_PARAR_NO_FIM_DA_LIMPEZA)
        ctx.log.info("Mobs limpos.")

    def _limpar_ate_o_time_sair(self, time_em_combate: Callable[[], bool]) -> None:
        """O `do { } while (TeamInBattle())`, em que `continue` reavalia a condição."""
        ctx = self.ctx
        voltas = so_com_preso = 0
        presos: set[int] = set()
        vigia = _VigiaDeMobPreso()
        primeira = True
        while primeira or time_em_combate():
            primeira = False
            self.conferir()
            if self._id_do_alvo() == 0 or self.hp_do_alvo() == 0:
                self._apertar(ctx.settings.keys.next_target, ESPERA_DO_TAB_NA_LIMPEZA)
            alvo = self._alvo()
            if alvo is not None and not alvo.jogador and not alvo.eu:
                if alvo.id in presos:
                    self.soltar_alvo()
                    so_com_preso += 1
                    if so_com_preso >= VEZES_SO_COM_MOB_PRESO:
                        return
                    ctx.tick(ESPERA_DA_VOLTA_DE_LIMPEZA)
                    continue
                if vigia.preso(alvo):
                    self._deixar_de_lado(alvo, presos)
                    continue
            so_com_preso = 0
            self.volta_de_ataque()
            ctx.tick(ESPERA_DA_VOLTA_DE_LIMPEZA)
            if voltas < VOLTAS_ATE_SOLTAR_O_ALVO:
                voltas += 1
            else:
                self.soltar_alvo()
                voltas = 0

    def _deixar_de_lado(self, alvo: Entidade, presos: set[int]) -> None:
        presos.add(alvo.id)
        self.ctx.log.info("[%s] não perdeu HP em %.0fs (%s%%); parando de atacar.",
                          alvo.nome, SEGUNDOS_DE_MOB_PRESO, alvo.hp_pct)
        self.soltar_alvo()

    def limpar_raio(self, centro: tuple[int, int], raio: int, exceto: str | None = None) -> None:
        """`CaveKit.ClearRadius`: mata os mobs do raio até ele ficar vazio por 3 s.
        `exceto`: o chefe da sala, que anda até o raio e não é mob de limpeza."""
        ctx, presos, vigia = self.ctx, set(), _VigiaDeMobPreso()
        fim = time.monotonic() + TETO_DA_LIMPEZA_COM_RAIO
        vazio_desde: float | None = None
        tabs = 0

        def no_raio(e: Entidade) -> bool:
            return (not e.jogador and not e.eu and e.dono == 0
                    and (e.hp_pct or 0) > 0 and e.id not in presos
                    and (exceto is None or e.nome.strip() != exceto)
                    and distancia((e.x, e.y), centro) <= raio)

        while time.monotonic() < fim:
            self.conferir()
            if not any(no_raio(e) for e in ler(ctx.memory)):
                agora = time.monotonic()
                vazio_desde = agora if vazio_desde is None else vazio_desde
                if agora - vazio_desde >= SEGUNDOS_DE_RAIO_VAZIO:
                    break
                ctx.tick(PASSO_COM_O_RAIO_VAZIO)
                continue
            vazio_desde = None
            alvo = self._alvo()
            if alvo is None or not no_raio(alvo):
                tabs += 1
                if tabs > TABS_SEM_ACHAR_NO_RAIO:
                    ctx.log.info("não consegui pegar no Tab os mobs a até %s m; seguindo.",
                                 raio)
                    break
                if self._id_do_alvo() != 0:
                    self.soltar_alvo()
                self._apertar(ctx.settings.keys.next_target, ESPERA_DO_TAB_NA_BUSCA)
                continue
            tabs = 0
            if vigia.preso(alvo):
                self._deixar_de_lado(alvo, presos)
                continue
            self.volta_de_ataque()
            ctx.tick(ESPERA_DA_VOLTA_DE_LIMPEZA)
        if self._id_do_alvo() != 0:
            self.soltar_alvo()
        self.andador.parar_aqui(ESPERA_DE_PARAR_NO_FIM_DA_LIMPEZA)
        ctx.log.info("Mobs limpos.")

    def esperar_sair_de_combate(self) -> None:
        """`CaveKit.WaitLeaveBattle`."""
        self.ctx.log.info("Esperando sair da batalha...")
        while self.ctx.memory.in_battle() is True:
            self.conferir()
            self.ctx.tick(PASSO_DE_SAIR_DE_COMBATE)
        self.ctx.log.info("Fora da batalha.")

    # -- descansar -----------------------------------------------------------

    def sentar(self) -> None:
        """`CaveKit.Sit`: no máximo uma vez a cada 2 s, contando as poções."""
        if time.monotonic() - self._ultimo_sentar < SEGUNDOS_ENTRE_SENTAR:
            return
        self._apertar(self.ctx.settings.keys.sit, ESPERA_DE_SENTAR)
        self._ultimo_sentar = time.monotonic()

    def _beber(self, tecla: str) -> None:
        """Poção de descanso: ela senta sozinha, e por isso conta como sentar."""
        if (tecla or "").strip():
            self._ultimo_sentar = time.monotonic()
        self._apertar(tecla, ESPERA_DA_POCAO)

    def descansar(self, limite_hp: int, limite_mp: int) -> None:
        """`CaveKit.Rest`: para, sai de combate, desmonta, senta, bebe e espera encher."""
        ctx = self.ctx
        memoria, teclas = ctx.memory, ctx.settings.keys
        classe = memoria.classe()
        sem_mana, fada = classe in CLASSES_SEM_MANA, classe == CLASSE_FAIRY
        if memoria.vida_pct() is None or memoria.hp() == 0:
            return
        if self.hp() >= limite_hp and (sem_mana or self.mp() >= limite_mp):
            return
        self.andador.parar_aqui(ESPERA_DE_PARAR_PARA_DESCANSAR)
        ctx.tick(ESPERA_ANTES_DE_DESCANSAR)
        self.esperar_sair_de_combate()
        self.desmontar()
        self._leitor_de_sentado.sentado()    # em pé: esta leitura vira a base
        if memoria.in_battle() is not True:
            self.sentar()
        if fada:
            self.clicar_em_mim()
        hp_baixo = self.hp() < limite_hp
        if hp_baixo:
            self._beber(teclas.hp_potion)
        mp_baixo = not sem_mana and self.mp() < limite_mp
        if mp_baixo:
            self._beber(self.cfg.tecla_mana)
        mago = hp_baixo and classe == CLASSE_WIZARD
        if mago:
            ctx.tick(ESPERA_ANTES_DA_SUPER_SKILL)
            self._apertar(teclas.super_skill, ESPERA_DA_SUPER_SKILL)
        while self.hp() < 100 or (not sem_mana and self.mp() < limite_mp):
            self.conferir()
            voltas = (VOLTAS_DO_DESCANSO
                      - (MENOS_VOLTAS_COM_MANA_BAIXA if mp_baixo else 0)
                      + (0 if hp_baixo else MAIS_VOLTAS_COM_VIDA_CHEIA)
                      - (MENOS_VOLTAS_DO_WIZARD if mago else 0))
            self._esperar_encher(voltas, limite_mp, sem_mana, fada)
            hp_baixo = self.hp() < 100
            if hp_baixo:
                self._beber(teclas.hp_potion)
            mp_baixo = not sem_mana and self.mp() < limite_mp
            if mp_baixo:
                self._beber(self.cfg.tecla_mana)
            if mago:
                self._apertar(teclas.super_skill, ESPERA_DA_SUPER_SKILL)
        self.andador.parar_aqui(ESPERA_DE_PARAR_DEPOIS_DE_DESCANSAR)

    def _esperar_encher(self, voltas: int, limite_mp: int, sem_mana: bool,
                        fada: bool) -> None:
        """O laço interno do `Rest`: combate limpa, em pé senta, a fada se cura."""
        ctx = self.ctx
        memoria = ctx.memory
        for _ in range(voltas):
            self.conferir()
            if memoria.in_battle() is True:
                self.limpar()
                return
            if (self._leitor_de_sentado.sentado() is not True and not fada
                    and memoria.in_battle() is not True):
                self.sentar()
            if self.hp() > 99 and (sem_mana or self.mp() >= limite_mp):
                return
            if fada and self.hp() < 100:
                alvo = self._alvo()
                if alvo is None or not alvo.eu:
                    self.clicar_em_mim()
                self._apertar(ctx.settings.keys.heal_skill, 0)
            ctx.tick(PASSO_DO_DESCANSO)

    # -- montaria ------------------------------------------------------------

    def montar(self, desistir_em_combate: bool = False) -> bool:
        """`CaveKit.Mount`."""
        ctx = self.ctx
        memoria, tecla = ctx.memory, ctx.settings.keys.mount

        def pronto() -> bool:
            return memoria.is_mounted() or (
                desistir_em_combate and memoria.in_battle() is True)

        if memoria.is_mounted() or memoria.hp() == 0 or not tecla:
            return memoria.is_mounted()
        while memoria.in_battle() is True:
            if desistir_em_combate:
                return False
            self.conferir()
            ctx.tick(PASSO_DE_ESPERAR_O_COMBATE)
        for _ in range(TENTATIVAS_DE_MONTAR):
            self.conferir()
            if pronto():
                break
            self._apertar(tecla, ESPERA_DA_TECLA_DE_MONTAR)
            for _ in range(VEZES_DE_ESPERAR_MONTAR):
                ctx.tick(PASSO_DE_ESPERAR_MONTAR)
                if pronto():
                    break
            self.andador.parar_aqui(ESPERA_DE_PARAR_AO_MONTAR)
            ctx.tick(ESPERA_DEPOIS_DE_PARAR_AO_MONTAR)
        ctx.tick(ESPERA_DEPOIS_DE_MONTAR)
        return memoria.is_mounted()

    def desmontar(self) -> bool:
        """`CaveKit.Dismount`."""
        ctx = self.ctx
        memoria, tecla = ctx.memory, ctx.settings.keys.mount
        if not tecla:
            return not memoria.is_mounted()
        while memoria.is_mounted() and (memoria.hp() or 0) > 0:
            ctx.wait_if_paused()
            self._apertar(tecla, ESPERA_DA_TECLA)
            for _ in range(VEZES_DE_ESPERAR_DESMONTAR):
                if not memoria.is_mounted():
                    break
                ctx.tick(PASSO_DE_ESPERAR_DESMONTAR)
        return not memoria.is_mounted()

    # -- o chefe -------------------------------------------------------------

    def matar_chefe(self, nome: str, grupo: CoordenadorDeGrupo | None = None) -> bool:
        """`HollowBot.KillBoss`: até ficar sem alvo ou o alvo morrer; depois sai de combate.

        Devolve se o chefe MORREU de fato: sair por mira perdida (`_id_do_alvo() ==
        0`) com ele vivo não é morte, e o aviso "o chefe morreu" faria o morto
        clicar o "Ok" comum com o chefe vivo e perder a quest (revisão, 23/11/2026).
        """
        ctx = self.ctx
        memoria, teclas = ctx.memory, ctx.settings.keys
        formacao = Formacao(ctx, self.andador, nome, grupo, fada=False)   # 10/12/2026
        self.procurar_alvo(nome, TENTATIVAS_DE_ACHAR_O_CHEFE, TETO_DE_ACHAR_O_CHEFE)
        morto = False
        while True:
            self.conferir()
            if fada_na_cave.curar_no_chefe(self, grupo, nome):   # Fada híbrida (12/12/2026)
                self.procurar_alvo(nome, TENTATIVAS_DE_ACHAR_O_CHEFE, TETO_DE_ACHAR_O_CHEFE)
            if nome in self.chefes_do_break_soul:
                self._apertar(teclas.break_soul, ESPERA_DA_TECLA)
            if self.com_kite():
                formacao.kite(self.perigo.raio)
            formacao.vigiar()   # o chefe nunca entre mim e a Fada
            if self.hp() <= self.cfg.use_bp_hp:
                self._apertar(teclas.battle_hp_potion, ESPERA_DA_TECLA)
            if not self._sem_mana() and self.mp() <= self.cfg.use_bp_mana:
                self._apertar(self.cfg.tecla_mana_em_batalha, ESPERA_DA_TECLA)
            self.volta_de_ataque()
            if self._id_do_alvo() != 0 and self.hp_do_alvo() == 0:
                morto = True
                break
            if self._id_do_alvo() == 0:
                morto = not self._chefe_vivo_na_lista(nome)
                break
        while memoria.in_battle() is True:
            self.conferir()
            self.volta_de_ataque()
        formacao.resumo()
        return morto

    def _chefe_vivo_na_lista(self, nome: str) -> bool:
        """O chefe aparece vivo na lista de entidades? Sem leitura, "vivo" (não arrisca
        o reviver às cegas)."""
        try:
            entidades = ler(self.ctx.memory)
        except Exception:
            return True
        return any(e.nome.lower() == nome.lower() and (e.hp_pct is None or e.hp_pct > 0)
                   for e in entidades)

    # -- a fada --------------------------------------------------------------

    def _jogador(self, nome: str) -> Entidade | None:
        """O jogador com esse nome, se estiver na lista de entidades."""
        return next((e for e in ler(self.ctx.memory)
                     if e.jogador and e.nome.lower() == nome.lower()), None)

    def _companheiros(self) -> list[tuple[int, str, bool]]:
        """`Fairy.PartyOf`: (slot a partir de 1, nome, se está perto), na ordem dos quadros."""
        memoria = self.ctx.memory
        nomes = memoria.companheiros_de_time(self.ctx.char_name) or []
        perto = jogadores(memoria)
        return [(i, n, n.lower() in perto) for i, n in enumerate(nomes, 1)]

    def curar_como_fada(self, grupo: CoordenadorDeGrupo, no_chefe: bool) -> None:
        """`HollowBot.FairyHeal`: cura o time e a si mesma até a líder mandar "ready"."""
        ctx = self.ctx
        teclas = ctx.settings.keys
        cura = (teclas.heal_skill or "").strip()
        if not cura:
            ctx.log.warning("fada sem a tecla de cura; só esperando a líder.")
        formacao = Formacao(ctx, self.andador, self.perigo.chefe, grupo if no_chefe else None, fada=True,
                             posto=self.perigo.posto)
        while grupo.message != PRONTO:
            self.conferir()
            formacao.vigiar()
            puxando = self._puxando(grupo, no_chefe)
            if not no_chefe and not puxando:   # cura o time sem alvo (o que ela não vê)
                self._apertar(teclas.super_skill, ESPERA_DA_SUPER_SKILL)
            if not puxando:   # vira os mobs para ela (usuário)
                self._curar_os_membros(grupo, cura)
            self._reviver_os_mortos(grupo, depois_do_chefe=False)
            fada_na_cave.curar_a_mim(self, cura, lambda: grupo.message == PRONTO)
            if not cura:
                ctx.tick(ESPERA_DA_FADA_SEM_CURA)
        if no_chefe:   # o "ready" do chefe é a morte dele: sem HP seguro a cumprir
            self._reviver_os_mortos(grupo, depois_do_chefe=True)
            formacao.resumo()
        ctx.log.info("Fada: a líder mandou o \"ready\"; seguindo.")
        grupo.clear_message()

    def _curar_os_membros(self, grupo: CoordenadorDeGrupo, cura: str) -> None:
        for slot, nome, perto in self._companheiros():
            if grupo.message == PRONTO:
                return
            self.conferir()
            if not perto and not chegar_perto(self, grupo, nome, lambda: (
                    grupo.message == PRONTO or self.hp() < self.hp_seguro()),
                    self.perigo):
                continue
            fada_na_cave.curar_a_mim(self, cura, lambda: grupo.message == PRONTO)
            self.clicar_no_membro(slot, ESPERA_DO_RETRATO_DO_MEMBRO)
            agora = self._jogador(nome)
            if agora is None or not 0 < (agora.hp_pct or 0) < 100:
                continue
            vigia = VigiaDaCura(self.ctx, nome)
            while (agora is not None and 0 < (agora.hp_pct or 0) <= VIDA_ATE_CURAR
                   and self._id_do_alvo() == agora.id and grupo.message != PRONTO):
                self.conferir()
                if fada_na_cave.curar_a_mim(self, cura, lambda: grupo.message == PRONTO):
                    break   # a mira foi para ela: o membro volta na próxima passada
                self._apertar(cura, ESPERA_DA_TECLA)
                agora = self._jogador(nome)
                vigia.conferir(agora.hp_pct if agora is not None else None)
            self.soltar_alvo()
            self.andador.parar_aqui(ESPERA_DE_PARAR_DEPOIS_DE_CURAR)

    # -- o reviver da fada (usuário, 23/11/2026) -------------------------------

    def _mortos_do_time(self, grupo: CoordenadorDeGrupo) -> list[tuple[int, str, BotContext]]:
        """(slot, nome, ctx) de quem está morto: a vida vem da memória da conta dele."""
        por_nick = contas_por_nick(grupo)
        mortos = []
        for slot, nome, _perto in self._companheiros():
            outro = por_nick.get(nome.lower())
            if outro is None and f"nick:{nome}" not in self._avisados_da_fada:
                self._avisados_da_fada.add(f"nick:{nome}")
                self.ctx.log.info("Fada: [%s] do painel não casa com o nick de nenhuma conta "
                                  "do time; não sei se está morto.", nome)
            if outro is not None and morte_confirmada(outro.memory.hp):
                mortos.append((slot, nome, outro))
        return mortos

    def _reviver_os_mortos(self, grupo: CoordenadorDeGrupo, depois_do_chefe: bool) -> None:
        """Com o chefe vivo, só com o HP da fada acima do seguro; depois dele, sempre."""
        if not depois_do_chefe and self.hp() < self.hp_seguro():
            return
        for slot, nome, outro in self._mortos_do_time(grupo):
            if not depois_do_chefe and grupo.message == PRONTO:
                return
            self.reviver_aliado(slot, nome, outro)
            self.soltar_alvo()

    def reviver_aliado(self, slot: int, nome: str, outro: BotContext) -> bool:
        """Retrato do morto, a tecla de reviver e a espera dele levantar (contrato de
        `bot/fada_reviver`: 3 toques em 10 s, 8 s de feitiço). Sem tecla, avisa uma vez."""
        ctx = self.ctx
        tecla = (ctx.settings.keys.revive_skill or "").strip()
        if not tecla:
            if not self._avisou_sem_reviver:
                self._avisou_sem_reviver = True
                ctx.log.warning("Fada: [%s] está morto e não há tecla de reviver (Editar "
                                "conta > Teclas); ele se revive sozinho.", nome)
            return False
        mana = ctx.memory.mp()
        if mana is not None and mana < CUSTO_DO_REVIVER:
            if f"mana:{nome}" not in self._avisados_da_fada:
                self._avisados_da_fada.add(f"mana:{nome}")
                ctx.log.info("Fada: mana %s < %s; não revivo [%s] agora.", mana,
                             CUSTO_DO_REVIVER, nome)
            return False
        self._avisados_da_fada.discard(f"mana:{nome}")
        fim = time.monotonic() + JANELA_DE_TENTATIVAS
        for toque in range(1, MAXIMO_DE_TOQUES + 1):
            if time.monotonic() >= fim:
                break
            self.conferir()
            self.clicar_no_membro(slot, ESPERA_DO_RETRATO_DO_MEMBRO)
            ctx.log.info("Fada: revivendo [%s] (slot %s, toque %s).", nome, slot, toque)
            self._apertar(tecla, 0)
            if self._esperar_levantar(outro):
                ctx.log.info("Fada: [%s] está de pé.", nome)
                return True
        ctx.log.warning("Fada: [%s] não levantou em %s s.", nome, JANELA_DE_TENTATIVAS)
        return False

    def _esperar_levantar(self, outro: BotContext) -> bool:
        limite = time.monotonic() + TETO_DO_FEITICO
        while time.monotonic() < limite:
            self.conferir()
            if (outro.memory.hp() or 0) > 0:
                return True
            self.ctx.tick(PASSO_DA_ESPERA)
        return False

    # -- pet -----------------------------------------------------------------

    def _pet_presente(self) -> bool:
        """`GameClient.Pet`: a entidade NPC cujo dono é o personagem."""
        memoria = self.ctx.memory
        meu_id = memoria.meu_id()
        return bool(meu_id) and any(
            not e.jogador and e.dono == meu_id for e in ler(memoria))

    def invocar_e_alimentar(self) -> None:
        """`PetCare.SummonAndFeed`: pet fora de cena, invoca e dá a comida duas vezes."""
        ctx = self.ctx
        memoria, teclas = ctx.memory, ctx.settings.keys
        if not teclas.pet_summon or self._pet_presente() or not memoria.hp():
            return
        estava_montado = memoria.is_mounted()
        if estava_montado and not self.desmontar():
            return
        ctx.log.info("Invocando o pet...")
        self._apertar(teclas.pet_summon, ESPERA_DE_INVOCAR)
        for _ in range(VEZES_DE_ESPERAR_O_PET):
            if self._pet_presente():
                break
            ctx.tick(PASSO_DE_ESPERAR_O_PET)
        if self._pet_presente():
            ctx.log.info("pet invocado.")
            ctx.tick(ESPERA_ANTES_DA_COMIDA)
            # Aqui o `Press` e o `Sleep` são separados: sem a tecla, as esperas valem.
            ctx.press(teclas.pet_food, hold=0)
            ctx.tick(ESPERA_DA_PRIMEIRA_COMIDA)
            ctx.press(teclas.pet_food, hold=0)
            ctx.tick(ESPERA_DA_SEGUNDA_COMIDA)
        else:
            ctx.log.info("pet não apareceu em 6 s.")
        if estava_montado:
            self.montar()


__all__ = ["PRONTO", "LutaDeCave"]
