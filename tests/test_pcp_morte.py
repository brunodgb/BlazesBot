"""Morte e reviver no PCP: o que decide se a run continua, recomeça ou a conta para.

Contrato, não espelho: morrer na luta revive e CONTINUA (com teto de reviveres por
etapa), revive FORA da cave perde a run, o reviver que não pega DESLIGA a função da
conta (não insiste a noite toda), e o interruptor desligado devolve o
comportamento antigo (a morte derruba a run). O ciclo da morte em si (Fada, convite,
Jackstraw, Ok) é o do APP e tem a validação ao vivo no TAREFAS.md.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest

from blazesbot.bot.context import FarmDesligado
from blazesbot.bot.pcp import mapa_pcp
from blazesbot.bot.pcp.routine import PCPRoutine, PCPState
from blazesbot.bot.pcp.vigia import VigiaDoPCP

DENTRO = (300, -40)
FORA = (-700, 700)


class _Ciclo:
    """O `CicloDaMorte` falso: devolve o que o teste mandar."""

    def __init__(self, resolve=True, freio=None):
        self.resolve, self.freio, self.chamadas = resolve, freio, 0

    def resolver(self):
        self.chamadas += 1
        if self.freio:
            self.freio()
        return self.resolve


def _rotina(pos=DENTRO, morto_depois=False, ciclo=None):
    rotina = object.__new__(PCPRoutine)
    estado = {"morto": morto_depois}
    rotina.ctx = SimpleNamespace(
        log=logging.getLogger("teste.pcp"),
        snapshot=lambda: SimpleNamespace(dead=estado["morto"]),
        memory=SimpleNamespace(position=lambda: pos),
        config=SimpleNamespace(definir_funcao_da_conta=lambda *a: None,
                               save=lambda: None),
        account=SimpleNamespace(), motivo_da_parada=None)
    rotina.sinc, rotina.vigia = None, VigiaDoPCP()
    rotina.combat = SimpleNamespace(curar_ao_entrar=lambda: False,
                                    apply_buffs=lambda: None)
    rotina._tempo_inicio_estagio = 100.0
    rotina._sem_reviver = False
    rotina._ciclo_da_morte = ciclo or _Ciclo()
    rotina.state = PCPState.LIMPEZA_1
    rotina.falhas = []
    rotina._falhar = lambda msg, *a: rotina.falhas.append(msg % a if a else msg)
    return rotina


def test_morreu_e_reviveu_continua_a_etapa_com_teto_de_reviveres():
    rotina = _rotina()
    mortes = iter([True, False])          # morre uma vez, depois vence
    assert rotina._revivendo_se_morrer("a limpeza", lambda: next(mortes)) is True
    assert rotina._ciclo_da_morte.chamadas == 1 and rotina.falhas == []

    sempre = _rotina()                     # morre em toda tentativa
    assert sempre._revivendo_se_morrer("o boss", lambda: True) is False
    assert sempre._ciclo_da_morte.chamadas == mapa_pcp.MAX_REVIVERES_POR_ESTAGIO
    assert len(sempre.falhas) == 1 and "morri em o boss" in sempre.falhas[0]


def test_interruptor_desligado_a_morte_derruba_a_run_sem_reviver(monkeypatch):
    monkeypatch.setattr(mapa_pcp, "REVIVAR_E_CONTINUAR_NA_CAVE", False)
    rotina = _rotina()
    assert rotina._revivendo_se_morrer("a limpeza", lambda: True) is False
    assert rotina._ciclo_da_morte.chamadas == 0 and len(rotina.falhas) == 1


def test_de_pe_dentro_da_cave_devolve_o_tempo_gasto_ao_relogio_do_estagio():
    rotina = _rotina()
    assert rotina._reviver_na_cave("a limpeza") is True
    assert rotina._tempo_inicio_estagio >= 100.0   # o estágio não envelhece revivendo


def test_reviveu_fora_da_cave_ou_ainda_morto_a_run_esta_perdida():
    assert _rotina(pos=FORA)._reviver_na_cave("a limpeza") is False
    assert _rotina(morto_depois=True)._reviver_na_cave("a limpeza") is False


def test_reviver_que_nao_pega_desliga_a_funcao_da_conta():
    desligadas = []
    rotina = _rotina()
    rotina.ctx.config.definir_funcao_da_conta = lambda conta, f: desligadas.append(f)
    rotina._ciclo_da_morte = _Ciclo(
        resolve=False, freio=lambda: setattr(rotina, "_sem_reviver", True))
    rotina.NOME = "PCP"
    with pytest.raises(FarmDesligado):
        rotina._reviver_na_cave("o Ye Chun")
    assert desligadas == [""]                      # função vazia = conta parada
    assert "reviver" in rotina.ctx.motivo_da_parada   # e o motivo vai para a tela


def test_cura_e_buffs_depois_de_reviver_com_o_mural_batendo():
    # Poção leva 15 s: sem a batida, o líder levantado passa dos 30 s sem publicar
    # e os membros abortam com "leader gone".
    batendo, eventos = [], []

    class _Sinc:
        from contextlib import contextmanager

        @contextmanager
        def _batendo(self):
            batendo.append(True)
            yield
            batendo.pop()

    rotina = _rotina()
    rotina.sinc = _Sinc()
    rotina.combat = SimpleNamespace(
        curar_ao_entrar=lambda: eventos.append(("cura", bool(batendo))),
        apply_buffs=lambda: eventos.append(("buffs", bool(batendo))))
    assert rotina._reviver_na_cave("a limpeza") is True
    assert eventos == [("cura", True), ("buffs", True)]
