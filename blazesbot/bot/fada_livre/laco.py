"""O LAÇO DA FADA LIVRE: lê o painel do time, escolhe e age, sem ninguém pedir.

O ecossistema novo da Fairy (01/12/2026, grilling com o usuário). Diferente da
Fada do APP, ela NÃO usa o mural: o painel do time do jogo é a única fonte, então
cura e revive todo mundo do time, seja conta do BlazesBot ou não. Nada a mais é
publicado, nada é pedido.

TUDO CHEGA POR INJEÇÃO (`Pecas`), como na `FadaDoTime`: este arquivo não abre
memória nem conhece supervisor. Quem monta é `montagem.py`. As regras de QUEM
atender são as funções puras do começo do arquivo (`escolher`, `deve_trocar`);
depois vêm o QUANDO e o COMO.

AS REGRAS DO USUÁRIO QUE ESTE LAÇO CUMPRE:
* Healing Spell é o foco; a Cure Spell entra no MESMO alvo a cada ~8 s e nunca
  faz a Fada trocar de alvo só para isso.
* Sem ponto fixo: ela anda até o aliado (ou o morto) que está longe e FICA ali.
* Em batalha ela se cura até 100%; com a vida cheia, cura os outros.
* Não senta, a menos que a mana caia abaixo de `sentar_abaixo_pct`; aí senta até
  `levantar_em_pct`. Nunca levanta pela tecla: o bot só senta.
* Montada, desmonta antes de lançar skill (montada o jogo ignora a tecla).
* Cura quem está abaixo de `curar_abaixo`, o de MENOR vida primeiro, ela inclusive
  fora de batalha. O crítico só faz largar a cura em andamento (nunca um ferido
  comum), e o morto também, se o foco em reviver estiver ligado.
* MORTO = HP 0 por 2 s seguidos (o jogo mostra zero de passagem em troca de mapa).
  Com o foco em reviver ele passa na frente; sem ele, só quando ninguém está
  abaixo de `curar_abaixo`. Até 3 tentativas, 20 s no mínimo entre elas.
* A própria morte e a volta ao lugar onde morreu são do `CicloDaMorte`
  (`fada_montagem._ciclo_da_morte_da_fada(livre=True)`).
* CHEFE DE AOE À VISTA (`fuga.ARENAS`, hoje só o Flower Aroma): ela NUNCA pode
  morrer (usuário, 05/12/2026). Fica longe dele pelo minimapa, se cura e revive
  só de um ponto seguro, e espera o reviver mesmo em batalha (o reviver da
  Fairy funciona em batalha; andar cancela o preparo -- usuário).
* "Só reviver" não cura os outros, mas ela se cura (usuário, 05/12/2026).
* "Usar Purple Crystal" (usuário, 06/12/2026): sempre nela mesma, de novo quando
  o buff acaba (20 min ou a morte) e a recarga de 5 min já passou.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, NamedTuple

from ...core import volta_ao_ponto
from ...core.opcoes_da_fada_livre import FadaLivreConfig
from ...core.time_pelo_jogo import Membro
from .. import fada_ociosa, posicao_fixa
from . import ding_yin, fuga

# Medido no jogo (docs/REGRAS-DO-JOGO.md, "Morte e reviver"): HP 0 aparece de
# passagem em troca de mapa, carga e respawn.
PRAZO_PARA_CONFIRMAR_A_MORTE = 2.0
# Usuário (Q4, 01/12/2026): "pode tentar 3x, mas com pelo menos 20 segundos entre
# cada tentativa".
MAXIMO_DE_TENTATIVAS = 3
PRAZO_ENTRE_TENTATIVAS = 20.0


class Alvo(NamedTuple):
    """Alguém do time. `slot` é o retrato no painel; None = a própria Fada."""

    nick: str
    slot: int | None
    pct: float
    morto: bool


class Numeros(NamedTuple):
    abaixo: float
    ate: float
    critico: float
    foco_em_reviver: bool
    somente_reviver: bool = False


def feridos(alvos: list[Alvo], n: Numeros) -> list[Alvo]:
    """Vivos abaixo do `curar_abaixo`, o de menor vida primeiro. Só reviver: só ela."""
    return sorted((a for a in alvos if not a.morto and a.pct < n.abaixo
                   and (a.slot is None or not n.somente_reviver)),
                  key=lambda a: a.pct)


def escolher(alvos: list[Alvo], n: Numeros, reviveis: list[Alvo]) -> tuple[str, Alvo] | None:
    """`("curar" | "reviver", alvo)` ou None. `reviveis` já passou pelas tentativas."""
    lista = feridos(alvos, n)
    if reviveis and (n.foco_em_reviver or not lista):
        return "reviver", reviveis[0]
    if lista:
        return "curar", lista[0]
    return None


def deve_trocar(atual: Alvo, alvos: list[Alvo], n: Numeros,
                reviveis: list[Alvo]) -> bool:
    """A cura em andamento em `atual` larga por outro? Só por crítico ou morto em foco."""
    if reviveis and n.foco_em_reviver:
        return True
    if atual.pct < n.critico:
        return False
    return any(a.nick != atual.nick and a.pct < n.critico
               for a in alvos if not a.morto)


def cura_terminou(atual: Alvo | None, n: Numeros) -> bool:
    """O alvo morreu, sumiu ou chegou no `curar_ate`."""
    return atual is None or atual.morto or atual.pct >= n.ate


# A espera entre dois giros do laço (a mesma da Fada do APP: `PASSO_DA_FADA`).
PASSO_DO_LACO = 0.1
# Entre dois apertos da cura (o da Fada do APP, medido em campo).
PASSO_ENTRE_CURAS = 0.34
# O teto de uma cura num alvo; estourou, ela desiste dele por um tempo.
TETO_DA_CURA_SEGUNDOS = 20.0
PRAZO_DA_DESISTENCIA = 10.0
# A Cure Spell dura 10 s; relançar aos ~8 s renova antes de acabar (usuário:
# "7.5 / 8 segundos"). Primeira vez só depois disto na MESMA cura.
PRAZO_PARA_RELANCAR_A_CURE_SPELL = 7.8
# O feitiço de reviver prepara por 5 s (tooltip do jogo) mais folga.
TETO_DO_FEITICO = 8.0
PASSO_DA_ESPERA = 0.2
# O PURPLE CRYSTAL (usuário, 06/12/2026, ditos e não medidos): o buff dura 20 min
# e some quando ela revive por ele; a skill recarrega em 5 min.
DURACAO_DO_PURPLE_CRYSTAL = 1200.0
RECARGA_DO_PURPLE_CRYSTAL = 300.0
# De quanto em quanto tempo se lê o painel do time (uma chamada do gate, ~11 ms).
PASSO_DA_LEITURA_DO_TIME = 0.15
# ALCANCES, A MEDIR (docs/decisoes/fada-livre.md): os tooltips dizem Healing 250,
# Cure 300 e Reviver 150; a Fada do APP usa 26 u por escolha e o jogo cura até
# ~59 u (RaaskiBot). Aqui, com margem: andar até entrar nestes números.
ALCANCE_DA_CURA = 45
ALCANCE_DO_REVIVER = 30
# Chega perto do aliado até esta fração do alcance, para não ficar na borda.
FRACAO_DO_ALCANCE_AO_CHEGAR = 0.6
TETO_DA_CAMINHADA = 25.0
# Mais que isto entre duas voltas não é andar: é o respawn (ver `guardar_lugar`).
SALTO_QUE_NAO_E_ANDAR = 60
PRAZO_SEM_TENTAR_QUEM_ESTA_LONGE = 6.0
# FUGA DO CHEFE DE AOE (`fuga.py`). Um passo pelo minimapa a cada leitura.
PASSO_DA_FUGA = 0.15
# A medir: até onde ela anda atrás do ponto seguro para reviver/curar alguém.
TETO_DA_CAMINHADA_NA_FUGA = 6.0
# Sem ponto seguro ao alcance do aliado agora: tenta de novo depois disto.
PRAZO_SEM_PONTO_SEGURO = 2.0


@dataclass
class Pecas:
    """Tudo o que o laço precisa do mundo, injetado."""

    log: Any
    config: Callable[[], FadaLivreConfig]
    membros: Callable[[], list[Membro] | None]
    minha_vida_pct: Callable[[], float | None]
    minha_mana_pct: Callable[[], float | None]
    meu_nick: Callable[[], str | None]
    em_batalha: Callable[[], bool | None]
    esta_sentado: Callable[[], bool | None]
    esta_montada: Callable[[], bool]
    posicoes: Callable[[], dict[str, tuple[int, int]] | None]   # nick minúsculo -> (x, y); "" = eu
    clicar_no_retrato: Callable[[int], bool]
    auto_selecionar: Callable[[], None]
    apertar_cura: Callable[[], None]
    apertar_sentar: Callable[[], None]
    desmontar: Callable[[], None]
    andar_ate: Callable[[tuple[int, int], float, Callable[[], str | None]], bool]
    continuar: Callable[[], bool]
    dormir: Callable[[float], bool]
    apertar_cure_spell: Callable[[], None] | None = None
    apertar_reviver: Callable[[], None] | None = None
    apertar_purple_crystal: Callable[[], None] | None = None
    cuidar_do_pet: Callable[[], None] | None = None
    ciclo_da_morte: Any = None
    # Lugar onde ela estava na última volta VIVA: é para lá que volta se morrer.
    guardar_lugar: Callable[[], None] | None = None   # sem argumento: só a volta normal
    # O chefe de AOE à vista, (nome, (x, y), poças do chão vivas), ou None; e UM
    # passo pelo minimapa.
    chefe: Callable[[], tuple[str, tuple[int, int], list[tuple[int, int]]] | None] | None = None
    passo_ate: Callable[[tuple[int, int]], bool] | None = None
    # O nome do mapa dito pelo jogo (`caminho_do_jogo.zona_atual`), ou None.
    zona: Callable[[], str | None] | None = None


@dataclass
class _Estado:
    """O que o laço lembra entre giros."""

    morto_desde: dict[str, float] = field(default_factory=dict)
    tentativas: dict[str, int] = field(default_factory=dict)
    ultima_tentativa: dict[str, float] = field(default_factory=dict)
    sem_tentar_ate: dict[str, float] = field(default_factory=dict)
    avisou: set[str] = field(default_factory=set)
    sentada_por_mana: bool = False
    proximo_cuidado: float = 0.0
    proxima_conferencia_do_ponto: float = 0.0
    curas: int = 0
    revives: int = 0
    rastro: fuga.Rastro = field(default_factory=fuga.Rastro)
    destino_da_fuga: tuple[int, int] | None = None
    ultima_cure_em_mim: float = -1e9
    crystal_lancado_em: float = -1e9
    crystal_vale_ate: float = -1e9
    # O mapa da coordenada fixa, aprendido quando ela está nela: (fixa, zona).
    zona_da_fixa: tuple[tuple[int, int], str] | None = None
    ultimo_log_dr: dict[str, float] = field(default_factory=dict)


class FadaLivre:
    def __init__(self, pecas: Pecas) -> None:
        self.p = pecas
        self.log = pecas.log
        self.e = _Estado()
        self.dr = ding_yin.ReviverDoDingYin(self)

    # -- o laço -----------------------------------------------------------

    def rodar(self) -> None:
        """Roda até mandarem parar. `False` do ciclo da morte = o freio foi puxado."""
        p = self.p
        self.log.info("FADA livre iniciada.")
        try:
            while p.continuar():
                ciclo = p.ciclo_da_morte
                if ciclo is not None and ciclo.estou_morto():
                    if not ciclo.resolver():
                        return
                    self.e.crystal_vale_ate = -1e9   # morreu: o buff do Crystal acabou
                    continue
                if p.guardar_lugar is not None:
                    p.guardar_lugar()
                if not self._uma_volta():
                    return
                if not p.dormir(PASSO_DO_LACO):
                    return
        finally:
            self.log.info("FADA livre encerrada — %d cura(s), %d reviver(es).",
                          self.e.curas, self.e.revives)

    def _uma_volta(self) -> bool:
        """Um giro. `False` = é para parar."""
        p, cfg = self.p, self.p.config()
        n = self._numeros(cfg)
        # NUNCA MORRER: o chefe de AOE perto (ou parado, soltando) vem antes de tudo.
        perigo = self._perigo()
        if (perigo is not None and fuga.urgente(perigo.eu, perigo.chefe, perigo.pocas)
                and self._fugir(perigo)):
            self._cure_spell_em_mim()
            return p.dormir(PASSO_DA_FUGA)
        if perigo is None or fuga.pode_lancar(perigo.eu, perigo.chefe):
            self._purple_crystal(cfg)
        alvos = self._ler_alvos()
        if alvos is None:
            return p.dormir(PASSO_DA_FUGA if perigo else 1.0)
        if self._falta_mana(cfg):
            return self._descansar(PASSO_DA_FUGA if perigo else 0.5)
        # EM BATALHA ELA CUIDA DE SI PRIMEIRO; vida cheia, cuida dos outros. Com o
        # chefe de AOE, a Healing Spell (1,5 s parada) só num ponto seguro.
        eu = next((a for a in alvos if a.slot is None), None)
        if p.em_batalha() is True and eu is not None and eu.pct < 100.0:
            if perigo is None or fuga.pode_lancar(perigo.eu, perigo.chefe):
                return self._me_curar()
            self._cure_spell_em_mim()
        if perigo is not None and self._fugir(perigo):
            return p.dormir(PASSO_DA_FUGA)   # sem pressa: um lugar melhor longe dele
        agora = time.monotonic()
        validos = [a for a in alvos if self.e.sem_tentar_ate.get(a.nick.lower(), 0) <= agora]
        acao = escolher(validos, n, self._reviveis(alvos, agora))
        if acao is None:
            return self._ociosa(cfg, perigo is None)
        quem, alvo = acao
        if quem == "reviver" and ding_yin.dr_ligado(cfg) and eu is not None and eu.pct < 100.0:
            # COM FLAG DR ela só sai para reviver de vida cheia (usuário, 06/12/2026).
            if perigo is None or fuga.pode_lancar(perigo.eu, perigo.chefe):
                return self._me_curar()
            return p.dormir(PASSO_DA_FUGA)
        return (self._curar(alvo, cfg, n) if quem == "curar" else self._reviver(alvo))

    # -- leitura ----------------------------------------------------------

    @staticmethod
    def _numeros(cfg: FadaLivreConfig) -> Numeros:
        return Numeros(float(cfg.curar_abaixo_pct), float(cfg.curar_ate_pct),
                       float(cfg.critico_pct), bool(cfg.foco_em_reviver),
                       bool(cfg.somente_reviver))

    def _ler_alvos(self) -> list[Alvo] | None:
        """O time inteiro, ela inclusive. None = sem leitura do painel."""
        p = self.p
        membros = p.membros()
        if membros is None:
            if "painel" not in self.e.avisou:
                self.e.avisou.add("painel")
                self.log.warning("FADA livre: não consigo ler o painel do time.")
            return None
        agora = time.monotonic()
        membros = [m for m in membros if m.nick.strip()]
        no_painel = {m.nick.lower() for m in membros}
        for estado in (self.e.morto_desde, self.e.tentativas, self.e.ultima_tentativa):
            for chave in [c for c in estado if c not in no_painel]:
                del estado[chave]         # quem saiu do painel volta do zero
        alvos = []
        vida = p.minha_vida_pct()
        meu = (p.meu_nick() or "").strip()
        if vida is not None and meu:
            alvos.append(Alvo(meu, None, float(vida), False))
        for m in membros:
            if m.hp_max <= 0:
                self.e.morto_desde.pop(m.nick.lower(), None)
                continue                  # sem leitura desse membro: não é "crítico"
            chave = m.nick.lower()
            if m.morto:
                desde = self.e.morto_desde.setdefault(chave, agora)
                morto = agora - desde >= PRAZO_PARA_CONFIRMAR_A_MORTE
            else:
                self.e.morto_desde.pop(chave, None)
                self.e.tentativas.pop(chave, None)
                self.e.ultima_tentativa.pop(chave, None)
                morto = False
            if m.morto and not morto:
                continue                  # zero de passagem: ainda não vale
            alvos.append(Alvo(m.nick, m.slot, m.vida_pct, morto))
        return alvos

    def _alvo_agora(self, nick: str) -> Alvo | None:
        alvos = self._ler_alvos() or []
        return next((a for a in alvos if a.nick.lower() == nick.lower()), None)

    # -- mana -------------------------------------------------------------

    def _falta_mana(self, cfg: FadaLivreConfig) -> bool:
        """Sentada por mana: abaixo de `sentar_abaixo_pct` até `levantar_em_pct`."""
        mana = self.p.minha_mana_pct()
        if mana is None:
            return False
        if self.e.sentada_por_mana:
            self.e.sentada_por_mana = mana < cfg.levantar_em_pct
        else:
            self.e.sentada_por_mana = mana < cfg.sentar_abaixo_pct
        return self.e.sentada_por_mana

    def _descansar(self, espera: float) -> bool:
        """Senta (só senta) e espera a mana subir. Em batalha não senta."""
        p = self.p
        if p.em_batalha() is not True and p.esta_sentado() is False:
            self.log.info("FADA livre: mana baixa — sento até recuperar.")
            p.apertar_sentar()
        return p.dormir(espera)

    def _ociosa(self, cfg: FadaLivreConfig, sem_chefe: bool) -> bool:
        """Nada a fazer: volta à coordenada fixa, cuida do pet no ritmo de sempre e espera."""
        p = self.p
        if sem_chefe:
            self._voltar_ao_fixo(cfg)
        if (p.cuidar_do_pet is not None and p.em_batalha() is not True
                and time.monotonic() >= self.e.proximo_cuidado):
            self.e.proximo_cuidado = time.monotonic() + fada_ociosa.SEGUNDOS_ENTRE_CUIDADOS
            p.cuidar_do_pet()
        return p.dormir(PASSO_DA_LEITURA_DO_TIME)

    def _voltar_ao_fixo(self, cfg: FadaLivreConfig) -> None:
        """UM clique pelo minimapa rumo à coordenada fixa, de 3 em 3 s (a cadência da
        Fada do APP). Não espera chegar: alguém ferido no caminho é atendido na hora.
        Em batalha também (usuário, 06/12/2026); com o chefe de AOE à vista, não: a
        fuga manda no lugar dela."""
        p = self.p
        agora = time.monotonic()
        if (not posicao_fixa.tem_posicao_fixa(cfg) or p.passo_ate is None
                or agora < self.e.proxima_conferencia_do_ponto):
            return
        self.e.proxima_conferencia_do_ponto = agora + fada_ociosa.SEGUNDOS_ENTRE_CONFERENCIAS_DO_PONTO
        fixa = (cfg._posicao_fixa_x, cfg._posicao_fixa_y)
        eu = (p.posicoes() or {}).get("")
        if eu is None:
            return                        # sem saber onde estou: não anda
        zona = p.zona() if p.zona is not None else None
        if volta_ao_ponto.cheguei(eu, fixa) is not False:
            if zona:
                self.e.zona_da_fixa = (fixa, zona)   # nela: aprende o mapa dela
            return
        if not self._no_mapa_da_fixa(eu, fixa, zona):
            return
        self.e.avisou.discard("fixa_longe")
        self.log.info("FADA livre: volto à coordenada fixa %s (estou em %s, a %.0f u).",
                      fixa, eu, math.dist(eu, fixa))
        p.passo_ate(fixa)

    def _no_mapa_da_fixa(self, eu: tuple[int, int], fixa: tuple[int, int],
                         zona: str | None) -> bool:
        """Volta de QUALQUER distância, mas só no mesmo mapa (usuário, 06/12/2026).

        Perto (`posicao_fixa.LIMIAR_PARA_IR`) vale sem perguntar. Mais longe, só com
        o mapa da fixa já aprendido (ela esteve nela) e o jogo dizendo o mesmo mapa
        agora: coordenada parecida em outro mapa não é caminho. Pelo minimapa
        sempre (`passo_ate`): dentro de cave não há caminho automático.
        """
        if math.dist(eu, fixa) <= posicao_fixa.LIMIAR_PARA_IR:
            return True
        sabido = self.e.zona_da_fixa
        if sabido is not None and sabido[0] == fixa and zona == sabido[1]:
            return True
        if "fixa_longe" not in self.e.avisou:
            self.e.avisou.add("fixa_longe")
            self.log.warning(
                "FADA livre: a coordenada fixa %s está a %.0f u e não sei se é este mapa "
                "(%s; o da fixa: %s). Não ando até lá.", fixa, math.dist(eu, fixa),
                zona or "mapa sem leitura",
                sabido[1] if sabido and sabido[0] == fixa else "ainda não estive nela")
        return False

    # -- fuga do chefe de AOE (`fuga.py`) -----------------------------------

    def _perigo(self) -> fuga.Perigo | None:
        """O chefe de `fuga.ARENAS` à vista. None = sem chefe, sem peças ou sem leitura."""
        p = self.p
        if p.chefe is None or p.passo_ate is None or not p.config().fugir_do_aroma:
            return None
        visto = p.chefe()
        if visto is None:
            return None
        nome, pos, pocas = visto
        arena = fuga.arena_de(nome)
        eu = (p.posicoes() or {}).get("")
        if arena is None or eu is None:
            return None
        return fuga.Perigo(arena, self.e.rastro.ver(pos), eu, tuple(pocas))

    def _fugir(self, perigo: fuga.Perigo) -> bool:
        """Um passo para longe do chefe, se valer. True = andou."""
        destino = fuga.para_onde_fugir(perigo.eu, perigo.chefe, perigo.arena, perigo.pocas)
        if destino is None or not self.p.passo_ate(destino):
            return False
        anterior = self.e.destino_da_fuga
        if anterior is None or math.dist(anterior, destino) > fuga.CHEGOU_AO_PONTO:
            self.log.info("FADA livre: fujo do chefe, a %.0f u%s%s, de %s para %s.",
                          math.dist(perigo.eu, perigo.chefe.pos),
                          " e parado" if perigo.chefe.soltando_aoe else "",
                          ", de uma poça" if fuga.perto_demais(perigo.eu, list(perigo.pocas))
                          else "", perigo.eu, destino)
        self.e.destino_da_fuga = destino
        return True

    def _cure_spell_em_mim(self) -> None:
        """A Cure Spell é instantânea: andando, ela se cura com ela (a cada ~8 s)."""
        p = self.p
        agora = time.monotonic()
        if (p.apertar_cure_spell is None or p.esta_montada()
                or agora - self.e.ultima_cure_em_mim < PRAZO_PARA_RELANCAR_A_CURE_SPELL
                or (p.minha_vida_pct() or 100.0) >= 100.0):
            return
        self.e.ultima_cure_em_mim = agora
        p.auto_selecionar()
        p.apertar_cure_spell()

    def _purple_crystal(self, cfg: FadaLivreConfig) -> None:
        """O Purple Crystal em si mesma: quando o buff acabou e a recarga passou.

        shortcut: sem leitura do buff, o prazo é do relógio; reaberto com a skill em
        recarga e o buff já gasto, ela acha que está protegida por até 20 min. Ler o
        buff pelo `uiTeamGetMemberInfo(0)` quando o nome dele for medido.
        """
        p = self.p
        agora = time.monotonic()
        if (not cfg.usar_purple_crystal or not cfg.tecla_purple_crystal
                or p.apertar_purple_crystal is None
                or agora < self.e.crystal_vale_ate
                or agora - self.e.crystal_lancado_em < RECARGA_DO_PURPLE_CRYSTAL):
            return
        self._desmontar()
        p.auto_selecionar()
        p.apertar_purple_crystal()
        self.e.crystal_lancado_em = agora
        self.e.crystal_vale_ate = agora + DURACAO_DO_PURPLE_CRYSTAL
        self.log.info("FADA livre: Purple Crystal em mim (vale %.0f min ou até eu "
                      "reviver por ele).", DURACAO_DO_PURPLE_CRYSTAL / 60)

    def _chegar_seguro(self, alvo: Alvo, alcance: float) -> bool:
        """Com o chefe de AOE, vai a um ponto ao alcance de `alvo` e longe dele.

        True = está lá e pode lançar. Sem ponto seguro agora, espera
        `PRAZO_SEM_PONTO_SEGURO` e o laço tenta de novo (ela nunca entra no AOE).
        """
        p = self.p
        limite = time.monotonic() + TETO_DA_CAMINHADA_NA_FUGA
        while p.continuar() and time.monotonic() < limite:
            perigo = self._perigo()
            if perigo is None:
                return True               # o chefe sumiu: a regra de sempre
            ele = (perigo.eu if alvo.slot is None
                   else (p.posicoes() or {}).get(alvo.nick.lower()))
            if ele is None:
                break
            ponto = fuga.melhor_ponto(perigo.eu, perigo.chefe, perigo.arena, ele, alcance,
                                      pocas=perigo.pocas)
            if ponto is None:
                break
            if math.dist(perigo.eu, ponto) <= fuga.CHEGOU_AO_PONTO:
                if fuga.pode_lancar(perigo.eu, perigo.chefe):
                    return True
                break                     # no ponto e ainda perto dele: não lança
            if not p.passo_ate(ponto) or not p.dormir(PASSO_DA_FUGA):
                break
        self.log.info("FADA livre: sem lugar seguro para atender %s agora.", alvo.nick or "mim")
        self.e.sem_tentar_ate[alvo.nick.lower()] = time.monotonic() + PRAZO_SEM_PONTO_SEGURO
        return False

    def _largar_pelo_chefe(self) -> bool:
        """No meio de uma cura ou de um reviver: o chefe chegou perto. True = largar."""
        perigo = self._perigo()
        if perigo is None:
            return False
        na_poca = fuga.perto_demais(perigo.eu, list(perigo.pocas))
        if not na_poca and fuga.longe(perigo.eu, perigo.chefe) >= fuga.DISTANCIA_DE_FUGA:
            return False
        self.log.info("FADA livre: largo o que fazia; %s.", "caí numa poça" if na_poca
                      else f"o chefe está a {math.dist(perigo.eu, perigo.chefe.pos):.0f} u")
        return True

    # -- cura -------------------------------------------------------------

    def _me_curar(self) -> bool:
        """Em batalha, abaixo de 100%: seleciona a si mesma e cura."""
        p = self.p
        self._desmontar()
        p.auto_selecionar()
        p.apertar_cura()
        return p.dormir(PASSO_ENTRE_CURAS)

    def _selecionar(self, alvo: Alvo) -> bool:
        if alvo.slot is None:
            self.p.auto_selecionar()
            return True
        return self.p.clicar_no_retrato(alvo.slot)

    def _curar(self, alvo: Alvo, cfg: FadaLivreConfig, n: Numeros) -> bool:
        """Healing Spell no alvo até `curar_ate`; Cure Spell no meio, no mesmo alvo."""
        p = self.p
        if not self._chegar_perto(alvo, ALCANCE_DA_CURA):
            return True
        self._desmontar()
        if not self._selecionar(alvo):
            self._desistir(alvo.nick)
            return True
        self.log.info("FADA livre: curando %s até %.0f%% (vida %.0f%%).",
                      alvo.nick or "mim", n.ate, alvo.pct)
        comeco = ultima_cure = time.monotonic()
        while p.continuar() and time.monotonic() - comeco < TETO_DA_CURA_SEGUNDOS:
            if self._morri():
                return True
            alvos = self._ler_alvos()
            atual = next((a for a in alvos or [] if a.nick.lower() == alvo.nick.lower()), None)
            if alvos is None or cura_terminou(atual, n):
                self.e.curas += 1
                return True
            if p.em_batalha() is True and any(
                    a.slot is None and a.pct < 100.0 for a in alvos):
                return True               # a regra suprema: se cura antes
            if self._falta_mana(cfg) or self._largar_pelo_chefe():
                return True
            if deve_trocar(atual, alvos, n, self._reviveis(alvos, time.monotonic())):
                self.log.info("FADA livre: largo %s por um caso mais urgente.",
                              alvo.nick or "mim")
                return True
            agora = time.monotonic()
            if (cfg.cure_spell_intercalada and p.apertar_cure_spell is not None
                    and agora - ultima_cure >= PRAZO_PARA_RELANCAR_A_CURE_SPELL):
                ultima_cure = agora
                p.apertar_cure_spell()
            else:
                p.apertar_cura()
            if not p.dormir(PASSO_ENTRE_CURAS):
                return False
        self._desistir(alvo.nick)
        self.log.warning("FADA livre: desisti de %s depois de %.0f s sem chegar a %.0f%%.",
                         alvo.nick or "mim", TETO_DA_CURA_SEGUNDOS, n.ate)
        return True

    def _morri(self) -> bool:
        ciclo = self.p.ciclo_da_morte
        return ciclo is not None and bool(ciclo.estou_morto())

    def _desistir(self, nick: str) -> None:
        self.e.sem_tentar_ate[nick.lower()] = time.monotonic() + PRAZO_DA_DESISTENCIA

    # -- reviver ----------------------------------------------------------

    def _reviveis(self, alvos: list[Alvo], agora: float) -> list[Alvo]:
        """Os mortos que podem ser tentados agora (fora de vista e de castigo não)."""
        return [a for a in alvos if a.morto and self._pode_reviver(a, agora)
                and self.e.sem_tentar_ate.get(a.nick.lower(), 0) <= agora]

    def _pode_reviver(self, a: Alvo, agora: float) -> bool:
        """Tem tecla e ainda há tentativa: até 3, com 20 s no mínimo entre elas."""
        chave = a.nick.lower()
        return (self.p.apertar_reviver is not None
                and self.e.tentativas.get(chave, 0) < MAXIMO_DE_TENTATIVAS
                and agora - self.e.ultima_tentativa.get(chave, -1e9)
                >= PRAZO_ENTRE_TENTATIVAS)

    def _reviver(self, alvo: Alvo) -> bool:
        p = self.p
        if p.config().ding_yin:
            return self.dr.reviver(alvo, self.dr.chefe())   # nunca entra na arena a pé
        if not self._chegar_perto(alvo, ALCANCE_DO_REVIVER):
            return True
        self._desmontar()
        if not self._selecionar(alvo):
            self._desistir(alvo.nick)
            return True
        if self._largar_pelo_chefe():
            return True                   # desmontar e selecionar levaram tempo: ele chegou
        chave = alvo.nick.lower()
        self.e.tentativas[chave] = self.e.tentativas.get(chave, 0) + 1
        self.e.ultima_tentativa[chave] = time.monotonic()
        self.e.revives += 1
        self.log.info("FADA livre: revivendo %s (tentativa %d de %d).",
                      alvo.nick, self.e.tentativas[chave], MAXIMO_DE_TENTATIVAS)
        p.apertar_reviver()
        limite = time.monotonic() + TETO_DO_FEITICO
        while p.continuar() and time.monotonic() < limite:
            if self._morri():
                return True
            atual = self._alvo_agora(alvo.nick)
            if atual is not None and not atual.morto:
                self.log.info("FADA livre: %s está de pé.", alvo.nick)
                return True
            if self._perigo() is not None:
                # O reviver funciona em batalha (usuário): contra o chefe de AOE ela
                # espera o preparo até o fim, e só larga se ele chegar perto.
                if self._largar_pelo_chefe():
                    return True
            elif p.em_batalha() is True:
                self.log.info("FADA livre: entrei em batalha esperando %s levantar.",
                              alvo.nick)
                return True
            if not p.dormir(PASSO_DA_ESPERA):
                return False
        return True

    # -- andar e montaria -------------------------------------------------

    def _chegar_perto(self, alvo: Alvo, alcance: float) -> bool:
        """Entra no alcance andando, e FICA onde parou. `False` = não deu agora."""
        if self._perigo() is not None:
            return self._chegar_seguro(alvo, alcance)
        if alvo.slot is None:
            return True
        pos = self.p.posicoes()
        if not pos:
            return True                   # "não sei" não impede de tentar
        eu, ele = pos.get(""), pos.get(alvo.nick.lower())
        chave = f"longe:{alvo.nick.lower()}"
        if eu is None:
            return True
        if ele is None:
            if chave not in self.e.avisou:
                self.e.avisou.add(chave)
                self.log.info("FADA livre: %s está fora de vista; volto a ele quando "
                              "aparecer.", alvo.nick)
            self.e.sem_tentar_ate[alvo.nick.lower()] = (
                time.monotonic() + PRAZO_SEM_TENTAR_QUEM_ESTA_LONGE)
            return False
        self.e.avisou.discard(chave)
        distancia = math.dist(eu, ele)
        if distancia <= alcance:
            return True
        if self.p.config().ding_yin:
            # No Ding Yin ela não sai da área segura atrás de ferido (usuário: lá
            # não há cura dos outros; o reviver tem o caminho próprio).
            self.e.sem_tentar_ate[alvo.nick.lower()] = (
                time.monotonic() + PRAZO_SEM_TENTAR_QUEM_ESTA_LONGE)
            return False
        self.log.info("FADA livre: %s está a %.0f u; ando até ele.", alvo.nick, distancia)
        self._desmontar()
        chegou = self.p.andar_ate(
            ele, alcance * FRACAO_DO_ALCANCE_AO_CHEGAR,
            lambda: "luta" if self.p.em_batalha() is True else None)
        if not chegou:
            self.e.sem_tentar_ate[alvo.nick.lower()] = (
                time.monotonic() + PRAZO_SEM_TENTAR_QUEM_ESTA_LONGE)
        return chegou

    def _desmontar(self) -> None:
        if self.p.esta_montada():
            self.p.desmontar()
