"""O combate do PCP: o motor de `bot/combate.py` mais as fases de limpeza e os servos.

=========================================================================
O QUE ESTA CLASSE ACRESCENTA AO MOTOR
=========================================================================

`CombatEngine` sabe LUTAR (rotação, TAB confirmado pela troca do id, morte do
alvo pela memória, F1+TAB, descer da montaria, poção). O PCP acrescenta o que é
dele, e é o mesmo que o BC e a HH fazem com a cave deles: a caixa ("estou fora?"),
o roteiro e a coleira.

  * `limpar_o_spot` -- uma FASE de limpeza (KillPhaseAt do Raaski): fica no spot
    por `segundos` e SÓ SAI POR TEMPO. Não sai por "zerou": os mobs vêm em onda, e
    a flag de combate baixa entre elas. É por isso que não usa
    `atacar_ate_sair_de_combate`, que termina quando a flag desliga e não tem
    onde pendurar a coleira.
  * `limpar_servos` -- o ClearSpecterServants: mata até `maxMortes` Specter
    Servants, um de cada vez.
  * `matar_o_boss` -- o KillCaveBoss: acha o boss pelo TAB, luta até ele cair
    (Coral Goblin e Ye Chun), com a Break Soul só no Ye Chun.
  * a COLEIRA, `bot/pcp/coleira.py`, que anda de volta em batalha.

O laço (`_lutar`) é um só para os três e compõe peças do motor, sem inventar
leitura: o alvo, a morte e o "alvo parado" vêm da MEMÓRIA
(`TargetHybrid`/`MorteDoAlvo`/`AlvoParado`); nenhuma posição é escrita
(`write_position` é proibido) e o cursor físico não se mexe.

DEPENDÊNCIA CRUZADA: usa métodos privados do motor (`_trocar_de_alvo`,
`_alvo_morreu`, `_tem_alvo`, `_proxima_skill`, `_descer_para_lutar`), como o
`hh/routine` e o destravamento já fazem. Mudar a assinatura deles no motor mexe
aqui. O QUE NÃO SUBIU: nada -- o laço por tempo e a coleira são do PCP.

TRADUÇÃO DOS TEMPLATES DO RAASKI: "Dead Target.bmp" é `_alvo_morreu` (HP da
struct), e "Target Full Hp.bmp" por 3 s é o `AlvoParado` (5 s sem perder vida).
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field

from ...core.zones import distancia_linear
from ..alvo_parado import AlvoParado
from ..combate import (
    CADENCIA_DA_LEITURA_DO_ALVO,
    PASSO_DA_VIGIA_DE_COMBATE,
)
from ..context import GameState
from ..mira_por_nome import MiraPorNome
from . import mapa_pcp
from .coleira import ColeiraDoPCP

# Por que um laço de luta terminou.
MORRI = "morri"            # o personagem morreu
TEMPO = "tempo"            # o prazo da fase / do servo / do wrap-up
SAIU_DE_COMBATE = "saiu"   # (wrap-up) a flag de combate baixou
CAIU = "caiu"              # (servo) o alvo morreu
PERDI = "perdi"            # (servo) a mira deixou de ser o servo


@dataclass
class _Luta:
    """O relógio de UM laço de luta. Nada atravessa de um laço para o outro."""

    parado: AlvoParado
    state: GameState | None = None
    proxima_manutencao: float = 0.0
    proxima_leitura: float = 0.0
    proximo_ataque: float = 0.0
    ultimo_tab: float = field(default_factory=time.time)


class CombatePCP(MiraPorNome):
    """O motor de `bot/combate.py` mais a caixa, as fases, os servos e os bosses."""

    # Break Soul: o boss em cuja luta ela vale (`None` = fora de boss) e quando
    # pode sair de novo. A bandeira `_na_segunda_fase_do_boss` do motor NÃO serve:
    # ela muda o veredito de morte do alvo (`segunda_fase=`).
    _break_soul_em: str | None = None
    _proximo_break_soul: float = 0.0

    def _esta_fora_da_cave(self) -> bool:
        """Cloud Island responde. Ver o motor para o padrão ("não sei" passa)."""
        return mapa_pcp.posicao_esta_fora_do_pcp(self.ctx.memory.position())

    # ==================================================================
    # As fases de limpeza
    # ==================================================================

    def limpar_o_spot(self, rotulo: str, centro: tuple[int, int], segundos: float,
                      a_cada_passo: Callable[[], None]) -> str:
        """Vai ao centro e luta `segundos` ali, preso à coleira. Devolve o motivo.

        `MORRI` ou `TEMPO` (e, no fim, o wrap-up de `WRAP_UP_FIGHT_S`).
        `a_cada_passo` roda a cada `SEGUNDOS_ENTRE_MANUTENCOES` e é onde a rotina
        pendura o `_guard`: parar/pausar, o watchdog e o pulso da equipe no mural
        (um laço de 90 s sem isso deixa o mural passar dos 30 s e o membro
        abortar com "leader gone"); uma exceção dele sobe e encerra a fase.
        """
        ctx = self.ctx
        ctx.log.info("PCP: %s -- %.0fs em %s, coleira de raio %.0f",
                     rotulo, segundos, centro, mapa_pcp.RAIO_COLEIRA_SPOT)
        self.ir_ate(rotulo, centro)
        coleira = ColeiraDoPCP(ctx, centro)
        self.reancorar_o_alvo(f"início de {rotulo}")

        prazo = time.time() + segundos
        motivo = self._lutar(rotulo, coleira, a_cada_passo,
                             lambda: TEMPO if time.time() >= prazo else None)
        if motivo == MORRI:
            return motivo
        # WrapUpFight: até 5 s para a flag baixar, SEM parar de lutar -- com o
        # bando ainda de pé, ficar parado esperando seria apanhar de graça.
        fim_do_wrap = time.time() + mapa_pcp.WRAP_UP_FIGHT_S
        return self._lutar(
            f"{rotulo} (fim)", coleira, a_cada_passo,
            lambda: (TEMPO if time.time() >= fim_do_wrap
                     else SAIU_DE_COMBATE if self._ler_flag_de_combate() is False
                     else None))

    def ir_ate(self, rotulo: str, centro: tuple[int, int],
               so_se_longe: bool = False) -> None:
        """Anda ao centro (teto `FOLGA_DA_FASE`, ANTES de desmontar) e desce.

        A folga é o teto da CAMINHADA; o relógio da luta só começa depois de
        chegar. `so_se_longe`: perto do centro (o "> 10" do Raaski) só desce.
        """
        pos = self.ctx.memory.position()
        perto = (so_se_longe and pos is not None and distancia_linear(pos, centro)
                 <= mapa_pcp.DISTANCIA_PARA_ANDAR_ATE_O_BOSS)
        if not perto and not self.nav.goto(
                centro, tolerance=int(mapa_pcp.RAIO_COLEIRA_SPOT / 2),
                max_seconds=mapa_pcp.FOLGA_DA_FASE, usar_mapa=False):
            self.ctx.log.warning("PCP: não cheguei ao centro de %s (%s); luto de "
                                 "onde estou e a coleira puxa.", rotulo, centro)
        self._descer_para_lutar(rotulo)

    # ==================================================================
    # ClearSpecterServants
    # ==================================================================

    def limpar_servos(self, centro: tuple[int, int],
                      a_cada_passo: Callable[[], None]) -> tuple[int, bool]:
        """Mata Specter Servants, um de cada vez. Devolve `(mortes, morri)`.

        Para quando a memória não lista mais nenhum servo, quando a busca pelo TAB
        não acha, ou com `MAX_MORTES_NA_LIMPEZA_DE_SERVOS` mortes.
        """
        ctx = self.ctx
        coleira = ColeiraDoPCP(ctx, centro)
        prazo = time.time() + mapa_pcp.TETOS_DE_ESTAGIO["clearing"]
        mortes = 0
        while mortes < mapa_pcp.MAX_MORTES_NA_LIMPEZA_DE_SERVOS:
            ctx.raise_if_stopped()
            a_cada_passo()
            if ctx.snapshot().dead:
                return mortes, True
            if time.time() >= prazo:
                ctx.log.warning("PCP: servos -- teto de %.0fs do estágio "
                                "'clearing'; sigo com %d morte(s).",
                                mapa_pcp.TETOS_DE_ESTAGIO["clearing"], mortes)
                return mortes, False
            if self._vivos_de(mapa_pcp.SPECTER_SERVANT) == []:
                break
            if not self._mirar_em(mapa_pcp.SPECTER_SERVANT,
                                  mapa_pcp.SEGUNDOS_DE_BUSCA_DO_SERVO):
                ctx.log.info("PCP: servos -- nenhum à vista pelo TAB em %.0fs.",
                             mapa_pcp.SEGUNDOS_DE_BUSCA_DO_SERVO)
                break
            fim_do_servo = time.time() + mapa_pcp.SEGUNDOS_DE_LUTA_POR_SERVO
            motivo = self._lutar(
                "Specter Servant", coleira, a_cada_passo,
                lambda: TEMPO if time.time() >= fim_do_servo else None,
                nome=mapa_pcp.SPECTER_SERVANT, ao_morrer_o_alvo=True)
            if motivo == MORRI:
                return mortes, True
            if motivo == CAIU:
                mortes += 1
        ctx.log.info("PCP: servos -- %d morte(s) na varredura.", mortes)
        return mortes, False

    # ==================================================================
    # Os vizinhos da arena (ClearNearbyMobs/ClearMobsNear/ClearAggroNearBoss)
    # ==================================================================

    def limpar_os_vizinhos(self, centro: tuple[int, int], raio: float, teto: float,
                           a_cada_passo: Callable[[], None], *,
                           nomes: tuple[str, ...] = (), exceto: tuple[str, ...] = (),
                           max_mortes: int | None = None) -> tuple[int, bool]:
        """Mata, um de cada vez, os mobs vivos a até `raio` do `centro`. `(mortes, morri)`.

        A lista vem da MEMÓRIA (`inimigos_proximos`, a escala 100 de HP de mob);
        `nomes` restringe, `exceto` tira (o boss que ainda vai ser puxado). A mira
        é a do TAB por nome (`_mirar_em`); não achou pelo TAB, para -- o FaustoBot
        também desiste do que não seleciona. Teto em segundos, e `max_mortes`.
        """
        ctx = self.ctx
        coleira = ColeiraDoPCP(ctx, centro)
        prazo = time.time() + teto
        mortes = 0
        while max_mortes is None or mortes < max_mortes:
            ctx.raise_if_stopped()
            a_cada_passo()
            if ctx.snapshot().dead:
                return mortes, True
            if time.time() >= prazo:
                break
            alvo = self._vizinho(centro, raio, nomes, exceto)
            if alvo is None:
                break
            if not self._mirar_em(alvo, mapa_pcp.SEGUNDOS_DE_BUSCA_DO_SERVO):
                ctx.log.info("PCP: vizinhos -- %s a até %.0f, mas o TAB não o achou.",
                             alvo, raio)
                break
            motivo = self._lutar(alvo, coleira, a_cada_passo,
                                 lambda: TEMPO if time.time() >= prazo else None,
                                 nome=alvo, ao_morrer_o_alvo=True)
            if motivo == MORRI:
                return mortes, True
            if motivo == CAIU:
                mortes += 1
        ctx.log.info("PCP: vizinhos -- %d morte(s) a até %.0f de %s.", mortes, raio, centro)
        return mortes, False

    def _vizinho(self, centro: tuple[int, int], raio: float,
                 nomes: tuple[str, ...], exceto: tuple[str, ...]) -> str | None:
        """O nome do mob vivo mais perto do centro, dentro do raio, ou `None`."""
        try:
            mobs = self.ctx.memory.inimigos_proximos()
        except Exception as exc:
            self.ctx.log.debug("Não li os vizinhos: %s", exc)
            return None

        def serve(nome: str) -> bool:
            n = nome.lower()
            return (bool(nome) and (not nomes or any(x.lower() in n for x in nomes))
                    and not any(x.lower() in n for x in exceto))

        perto = sorted(
            (distancia_linear(e["pos"], centro), e["nome"]) for e in mobs
            if e["hp"] > 0 and serve(e.get("nome") or "")
            and distancia_linear(e["pos"], centro) <= raio)
        return perto[0][1] if perto else None

    # ==================================================================
    # KillCaveBoss: Coral Goblin (sub-boss) e Ye Chun
    # ==================================================================

    def matar_o_boss(self, nome: str, centro: tuple[int, int],
                     a_cada_passo: Callable[[], None], *, prazo: float,
                     com_break_soul: bool = False) -> str:
        """Acha o boss pelo TAB e luta até ele cair. Devolve o motivo.

        `CAIU`: derrotado -- ou presumido (o Raaski: "not found after 3 tries -
        assuming it's already down"), e SÓ quando a memória também não o lista
        vivo: boss que a memória vê vivo e o TAB não alcança é buscado de novo, não
        abandonado. `TEMPO`: passou o `prazo` (o Raaski loga "Gave up ... moving
        on" e SEGUE; quem aborta é o teto do estágio, na vigia). `MORRI`.

        `prazo` é absoluto (`time.time()`): sobrevive a um reviver no meio da
        luta, que chama isto de novo. A morte vem do HP da struct
        (`MorteDoAlvo`), e o laço é o das fases, então a coleira, o AoE, a poção
        e o pulso da equipe (`a_cada_passo`) valem aqui também -- uma luta de
        15 min sem o pulso deixava o mural envelhecer e o membro abortar.
        """
        ctx = self.ctx
        self.ir_ate(nome, centro, so_se_longe=True)
        coleira = ColeiraDoPCP(ctx, centro)
        self._break_soul_em = nome if com_break_soul else None
        self._proximo_break_soul = 0.0
        sem_achar = 0
        try:
            while True:
                ctx.raise_if_stopped()
                a_cada_passo()
                if ctx.snapshot().dead:
                    return MORRI   # o TAB de um morto não acha o boss: não "presumo"
                if time.time() >= prazo:
                    ctx.log.warning("PCP: desisti do %s no prazo; sigo adiante.", nome)
                    return TEMPO
                if not self._mirar_em(nome, mapa_pcp.SEGUNDOS_DE_BUSCA_DO_SERVO):
                    sem_achar += 1
                    if not self._vivos_de(nome) and (
                            sem_achar >= mapa_pcp.TENTATIVAS_DE_ACHAR_O_BOSS):
                        ctx.log.warning("PCP: %s não achado em %d tentativas; "
                                        "presumo derrotado.", nome, sem_achar)
                        return CAIU
                    continue
                sem_achar = 0
                motivo = self._lutar(
                    nome, coleira, a_cada_passo,
                    lambda: TEMPO if time.time() >= prazo else None,
                    nome=nome, ao_morrer_o_alvo=True)
                if motivo == MORRI:
                    return motivo
                if motivo == TEMPO:
                    ctx.log.warning("PCP: desisti do %s no prazo; sigo adiante.", nome)
                    return motivo
                if motivo == CAIU and not self._vivos_de(nome):
                    return CAIU
                # PERDI a mira, ou caiu e a memória ainda lista outro: acha de novo.
        finally:
            self._break_soul_em = None

    def _usar_break_soul(self) -> bool:
        """A Break Soul, SÓ no boss que a pediu e com a mira nele. `True` = apertou."""
        nome = self._break_soul_em
        agora = time.time()
        tecla = (self.ctx.settings.keys.break_soul or "").strip() if nome else ""
        if not tecla or agora < self._proximo_break_soul or not self._mira_e(nome):
            return False
        self._proximo_break_soul = agora + mapa_pcp.SEGUNDOS_ENTRE_BREAK_SOUL
        self.ctx.log.info("PCP: Break Soul no %s", nome)
        self.ctx.press(tecla)
        return True

    # ==================================================================
    # O laço de luta (um só, das fases, dos servos e dos bosses)
    # ==================================================================

    def _lutar(self, rotulo: str, coleira: ColeiraDoPCP,
               a_cada_passo: Callable[[], None], fim: Callable[[], str | None],
               *, nome: str | None = None, ao_morrer_o_alvo: bool = False) -> str:
        """Bate, troca de alvo e volta ao spot até `fim()` dar um motivo.

        `ao_morrer_o_alvo`: o laço é de UM alvo (o servo) -- a morte dele
        encerra (`CAIU`) em vez de dar TAB, e perder a mira (ou ela deixar de ser
        o `nome`) encerra com `PERDI`.
        """
        ctx = self.ctx
        luta = _Luta(parado=AlvoParado(ctx.log, sem_nome_na_hora=False))
        self._morte.esquecer()
        self._ultima_leitura_do_alvo = self._ultima_info_do_alvo = None
        while True:
            ctx.raise_if_stopped()
            agora = time.time()
            motivo = fim()
            if motivo:
                return motivo
            if agora >= luta.proxima_manutencao:
                luta.proxima_manutencao = agora + mapa_pcp.SEGUNDOS_ENTRE_MANUTENCOES
                luta.state = ctx.snapshot()
                if luta.state.dead:
                    ctx.log.error("PCP: morri em %s", rotulo)
                    return MORRI
                self.maintain(luta.state, em_luta=True)
                self._pocao_de_mana(luta.state)
                a_cada_passo()
            if coleira.recolher():
                # Chegou: o alvo de antes é o que arrastou o personagem. Mira nova.
                self.reancorar_o_alvo(f"de volta ao spot em {rotulo}")
                luta.ultimo_tab = time.time()
                continue
            if agora >= luta.proxima_leitura:
                luta.proxima_leitura = agora + CADENCIA_DA_LEITURA_DO_ALVO
                motivo = self._cuidar_do_alvo(luta, rotulo, nome, ao_morrer_o_alvo)
                if motivo:
                    return motivo
            if agora >= luta.proximo_ataque:
                luta.proximo_ataque = agora + ctx.cave.attack_delay
                self._golpear(luta)
            ctx.tick(PASSO_DA_VIGIA_DE_COMBATE)

    def _cuidar_do_alvo(self, luta: _Luta, rotulo: str, nome: str | None,
                        ao_morrer_o_alvo: bool) -> str | None:
        """TAB quando não há alvo ou ele morreu; F1+TAB quando está parado."""
        agora = time.time()
        if not self._tem_alvo():
            if ao_morrer_o_alvo:
                return PERDI
            if agora - luta.ultimo_tab >= mapa_pcp.SEGUNDOS_ENTRE_TABS_SEM_ALVO:
                luta.ultimo_tab = agora
                self._trocar_de_alvo()
            return None
        if self._alvo_morreu():
            if ao_morrer_o_alvo:
                return CAIU
            luta.ultimo_tab = agora
            self._trocar_de_alvo()
            return None
        if nome and not self._mira_e(nome):
            return PERDI
        if luta.parado.parado(self._ultima_info_do_alvo, agora):
            luta.ultimo_tab = agora
            self.reancorar_o_alvo(f"alvo parado em {rotulo}")
        return None

    def _mira_e(self, nome: str) -> bool:
        """A mira é `nome`? Nome ilegível conta como sim: "não sei" não larga o alvo."""
        info = self._ultima_info_do_alvo
        lido = (info.entidade or {}).get("nome") if info is not None else None
        return not lido or nome.lower() in lido.lower()

    def _golpear(self, luta: _Luta) -> None:
        """UMA tecla da rotação, com AoE (o bando vem junto). Sem alvo, não."""
        memoria = self.ctx.memory
        ident = memoria.id_do_alvo()
        # `None` = não sei: ataca, porque bot mudo é pior que o defeito.
        if ident is not None and (ident == 0 or memoria.estou_mirando_em_mim(ident)):
            return
        if self._usar_break_soul():
            return
        tecla = self._proxima_skill(luta.state, usar_aoe=True)
        if tecla is not None:
            self.ctx.press(tecla)

    def _pocao_de_mana(self, state) -> None:
        """A poção de mana em batalha, SÓ do bloco do PCP (BC e HH não têm).

        Tecla vazia = não usa; classe sem MP (`max_mp` zerado) também não.
        """
        cfg = self.ctx.settings.pcp
        tecla = (cfg.tecla_pocao_de_mana or "").strip()
        if not tecla or not state.max_mp or state.mp is None:
            return
        if state.mp_pct <= cfg.mana_em_batalha_pct:
            self.ctx.log.info("PCP: mana %.0f%% em batalha -- poção de mana",
                              state.mp_pct)
            self.ctx.press(tecla)


__all__ = ["CAIU", "MORRI", "PERDI", "SAIU_DE_COMBATE", "TEMPO", "CombatePCP"]
