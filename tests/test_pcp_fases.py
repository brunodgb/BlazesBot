"""As limpezas e os bosses do PCP: a coleira própria e o laço de luta por tempo.

Contrato, não espelho: o que não pode quebrar sem o personagem morrer ou o time
abortar -- a coleira ANDA em batalha mas NUNCA sem saber onde está, DESISTE de
parede, e o laço sai por TEMPO (não por "zerou"), bate o pulso da equipe a cada
passo e devolve a morte. Nada aqui depende do jogo; o que depende dele está em
"Validar ao vivo" no TAREFAS.md.
"""
from __future__ import annotations

import logging
import time
from types import SimpleNamespace

import pytest

from blazesbot.bot.pcp import combate, mapa_pcp
from blazesbot.bot.pcp.coleira import ColeiraDoPCP
from blazesbot.bot.pcp.combate import CAIU, MORRI, TEMPO, CombatePCP
from blazesbot.core import volta_ao_ponto

CENTRO = (325, -49)


class _Jogo:
    """Um mundo mínimo: posição, flag de combate e cliques que (às vezes) andam."""

    def __init__(self, pos, em_batalha=True, obedece=True):
        self.pos, self.em_batalha, self.obedece = pos, em_batalha, obedece
        self.cliques = []
        self.teclas = []
        self.hp = 100
        self.pulsos = 0
        self.entidades = []   # o que `entidades_vivas()` devolve

    def ctx(self):
        memoria = SimpleNamespace(
            position=lambda: self.pos, in_battle=lambda: self.em_batalha,
            id_do_alvo=lambda: 7, estou_mirando_em_mim=lambda _i: False,
            entidades_vivas=lambda: self.entidades)
        return SimpleNamespace(
            memory=memoria, hwnd=1, click=lambda _p: None,
            coords=SimpleNamespace(minimap_center=(100, 100),
                                   minimap_zoom_out=(1, 1), minimap_zoom_in=(1, 2)),
            right_click=self._clicar, raise_if_stopped=lambda: None,
            log=logging.getLogger("teste.pcp"), tick=lambda _s: None,
            press=lambda tecla, *a: self.teclas.append(tecla),
            cave=SimpleNamespace(attack_delay=0.0),
            settings=SimpleNamespace(
                keys=SimpleNamespace(break_soul="F9"),
                pcp=SimpleNamespace(tecla_pocao_de_mana="", mana_em_batalha_pct=30)),
            snapshot=lambda: SimpleNamespace(
                dead=self.hp == 0, mp=1, max_mp=1, mp_pct=100.0))

    def _clicar(self, _ponto, repetir=True):
        self.cliques.append(repetir)
        if self.obedece:
            self.pos = CENTRO


@pytest.fixture(autouse=True)
def _rapido(monkeypatch):
    """A espera de chegada e o wrap-up são TETOS: aqui encurtam, a regra é a mesma."""
    monkeypatch.setattr(volta_ao_ponto, "SEGUNDOS_PARA_CHEGAR", 0.2)
    monkeypatch.setattr(mapa_pcp, "WRAP_UP_FIGHT_S", 0.1)


# -- a coleira ---------------------------------------------------------------

def test_coleira_anda_em_batalha_e_um_clique_so():
    jogo = _Jogo(pos=(CENTRO[0] + 10, CENTRO[1]))
    assert ColeiraDoPCP(jogo.ctx(), CENTRO).recolher() is True
    assert jogo.cliques == [False]   # repetir=False: cada clique é uma ordem de andar


def test_coleira_nao_anda_dentro_do_raio_nem_sem_saber_onde_esta():
    dentro = _Jogo(pos=(CENTRO[0] + 3, CENTRO[1]))
    assert ColeiraDoPCP(dentro.ctx(), CENTRO).recolher() is False
    sem_leitura = _Jogo(pos=None)
    assert ColeiraDoPCP(sem_leitura.ctx(), CENTRO).recolher() is False
    assert dentro.cliques == sem_leitura.cliques == []


def test_interruptor_desligado_so_recolhe_com_a_luta_provada_baixa(monkeypatch):
    monkeypatch.setattr(mapa_pcp, "COLEIRA_ANDA_EM_BATALHA", False)
    longe = (CENTRO[0] + 10, CENTRO[1])
    em_luta = _Jogo(pos=longe, em_batalha=True)
    assert ColeiraDoPCP(em_luta.ctx(), CENTRO).recolher() is False
    nao_sei = _Jogo(pos=longe, em_batalha=None)
    assert ColeiraDoPCP(nao_sei.ctx(), CENTRO).recolher() is False
    livre = _Jogo(pos=longe, em_batalha=False)
    assert ColeiraDoPCP(livre.ctx(), CENTRO).recolher() is True
    assert em_luta.cliques == nao_sei.cliques == []


def test_coleira_desiste_de_parede_e_para_de_mandar_andar():
    jogo = _Jogo(pos=(CENTRO[0] + 10, CENTRO[1]), obedece=False)
    coleira = ColeiraDoPCP(jogo.ctx(), CENTRO)
    for _ in range(mapa_pcp.RECOLHIMENTOS_SEGUIDOS_PARA_DESISTIR):
        assert coleira.recolher() is False
    antes = len(jogo.cliques)
    assert coleira.recolher() is False
    assert len(jogo.cliques) == antes   # calada: lutou onde estava


# -- o laço de luta ------------------------------------------------------------

def _combate(jogo, monkeypatch):
    motor = CombatePCP.__new__(CombatePCP)
    motor.ctx = jogo.ctx()
    motor.nav = SimpleNamespace(goto=lambda *a, **k: True)
    for nome, valor in {
            "_descer_para_lutar": lambda *a, **k: True,
            "reancorar_o_alvo": lambda *a, **k: None,
            "maintain": lambda *a, **k: None,
            "_tem_alvo": lambda *a: True,
            "_alvo_morreu": lambda *a: False,
            "_proxima_skill": lambda *a, **k: "F2",
            "_ler_flag_de_combate": lambda *a: True}.items():
        monkeypatch.setattr(CombatePCP, nome, valor, raising=False)
    monkeypatch.setattr(combate, "PASSO_DA_VIGIA_DE_COMBATE", 0.01)
    return motor


def test_a_fase_sai_por_tempo_com_mob_vivo_e_bate_o_pulso_da_equipe(monkeypatch):
    monkeypatch.setattr(mapa_pcp, "SEGUNDOS_ENTRE_MANUTENCOES", 0.05)
    jogo = _Jogo(pos=CENTRO)
    pulsos = []
    motivo = _combate(jogo, monkeypatch).limpar_o_spot(
        "First step", CENTRO, 0.3, lambda: pulsos.append(1))
    assert motivo == TEMPO          # o bando continua de pé: só o relógio encerra
    assert len(pulsos) >= 2         # o mural não envelhece durante a fase
    assert "F2" in jogo.teclas      # e o personagem bateu


def test_a_morte_no_meio_da_fase_e_devolvida(monkeypatch):
    jogo = _Jogo(pos=CENTRO)
    jogo.hp = 0
    motivo = _combate(jogo, monkeypatch).limpar_o_spot(
        "First step", CENTRO, 5.0, lambda: None)
    assert motivo == MORRI


def test_sem_servo_na_memoria_nao_gasta_tab_nem_golpe(monkeypatch):
    jogo = _Jogo(pos=CENTRO)
    motor = _combate(jogo, monkeypatch)
    monkeypatch.setattr(CombatePCP, "_vivos_de", lambda self, nome: [])
    assert motor.limpar_servos(CENTRO, lambda: None) == (0, False)
    assert jogo.teclas == []


def test_a_varredura_conta_so_os_servos_que_cairam_e_para_quando_acabam(monkeypatch):
    jogo = _Jogo(pos=CENTRO)
    motor = _combate(jogo, monkeypatch)
    vivos = iter([[1], [1], []])
    monkeypatch.setattr(CombatePCP, "_vivos_de", lambda self, nome: next(vivos))
    monkeypatch.setattr(CombatePCP, "_mirar_em", lambda self, nome, segundos: True)
    monkeypatch.setattr(CombatePCP, "_alvo_morreu", lambda self: True)
    monkeypatch.setattr(CombatePCP, "_ultima_info_do_alvo", None, raising=False)
    assert motor.limpar_servos(CENTRO, lambda: None) == (2, False)


# -- os bosses -------------------------------------------------------------------

def test_boss_nao_achado_com_a_memoria_vazia_e_presumido_derrotado(monkeypatch):
    jogo = _Jogo(pos=CENTRO)
    motor = _combate(jogo, monkeypatch)
    monkeypatch.setattr(CombatePCP, "_mirar_em", lambda self, nome, segundos: False)
    prazo = time.time() + 5
    assert motor.matar_o_boss("Coral Goblin", CENTRO, lambda: None, prazo=prazo) == CAIU
    assert jogo.teclas == []   # nunca bateu em ninguém


def test_boss_que_a_memoria_ve_vivo_nao_e_presumido_derrotado(monkeypatch):
    jogo = _Jogo(pos=CENTRO)
    jogo.entidades = [{"nome": "Coral Goblin", "hp": 100}]
    motor = _combate(jogo, monkeypatch)
    monkeypatch.setattr(CombatePCP, "_mirar_em", lambda self, nome, segundos: False)
    prazo = time.time() + 0.2
    # O TAB não o alcança, mas ele está vivo: busca até o prazo, não vai embora.
    assert motor.matar_o_boss("Coral Goblin", CENTRO, lambda: None, prazo=prazo) == TEMPO


def _lutar_o_boss(monkeypatch, com_break_soul):
    jogo = _Jogo(pos=CENTRO)
    motor = _combate(jogo, monkeypatch)
    monkeypatch.setattr(CombatePCP, "_mirar_em", lambda self, nome, segundos: True)
    motivo = motor.matar_o_boss("Ye Chun", CENTRO, lambda: None,
                                prazo=time.time() + 0.3,
                                com_break_soul=com_break_soul)
    return motivo, jogo.teclas


def test_a_break_soul_so_sai_na_luta_que_a_pediu_e_uma_vez_por_minuto(monkeypatch):
    motivo, teclas = _lutar_o_boss(monkeypatch, com_break_soul=True)
    assert motivo == TEMPO
    assert teclas.count("F9") == 1      # no começo; a próxima é só 60 s depois
    _, sem_pedir = _lutar_o_boss(monkeypatch, com_break_soul=False)
    assert "F9" not in sem_pedir and "F2" in sem_pedir   # as fases não a gastam


def test_morto_na_busca_do_boss_nao_o_presume_derrotado(monkeypatch):
    jogo = _Jogo(pos=CENTRO)
    jogo.hp = 0
    motor = _combate(jogo, monkeypatch)
    monkeypatch.setattr(CombatePCP, "_mirar_em", lambda self, nome, segundos: False)
    prazo = time.time() + 5
    assert motor.matar_o_boss("Coral Goblin", CENTRO, lambda: None, prazo=prazo) == MORRI


def test_a_morte_no_boss_e_devolvida(monkeypatch):
    jogo = _Jogo(pos=CENTRO)
    jogo.hp = 0
    motor = _combate(jogo, monkeypatch)
    monkeypatch.setattr(CombatePCP, "_mirar_em", lambda self, nome, segundos: True)
    prazo = time.time() + 5
    assert motor.matar_o_boss("Ye Chun", CENTRO, lambda: None, prazo=prazo) == MORRI
