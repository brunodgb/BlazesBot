"""A equipe do PCP: quem é líder, membro ou Fada, e o protocolo de prontidão.

Contrato, não espelho: a regra de papéis (uma conta só em uma equipe, líder que
está na lista de outro não lidera) e o protocolo de aborto do membro -- "team" e
"leader gone" -- sobre o MURAL de verdade, com duas contas simuladas. Nada aqui
depende do jogo; o que depende dele está em "Validar ao vivo" no TAREFAS.md.
"""
from __future__ import annotations

import logging
import time
from types import SimpleNamespace

import pytest

from blazesbot.bot import mural
from blazesbot.bot.pcp.equipe import (
    FADA,
    LIDER,
    MEMBRO,
    ROTULO_NA_ENTRADA,
    ROTULO_TIME_FECHADO,
    Sincronia,
    da_conta,
    lider_da_fada,
    logins_da_equipe,
)
from blazesbot.config import Account, BotConfig


def _config(**contas):
    """`contas`: login -> dict de campos. `lista` vira o time_logins."""
    cfg = BotConfig()
    for login, campos in contas.items():
        conta = Account(login=login, pcp_farm=campos.get("pcp", True),
                        enabled=campos.get("ativa", True))
        conta.settings.app.time_logins = list(campos.get("lista", []))
        conta.settings.app.fada = campos.get("fada", False)
        cfg.accounts.append(conta)
    return cfg


def _conta(cfg, login):
    return next(c for c in cfg.accounts if c.login == login)


def test_cada_conta_tem_um_papel_na_equipe_do_lider():
    cfg = _config(tank={"lista": ["dps1", "dps2", "fada"]}, dps1={}, dps2={},
                  fada={"pcp": False, "fada": True}, solo={})
    assert da_conta(cfg, _conta(cfg, "tank"))[1] == LIDER
    assert da_conta(cfg, _conta(cfg, "dps2"))[1] == MEMBRO
    assert da_conta(cfg, _conta(cfg, "fada"))[1] == FADA
    assert da_conta(cfg, _conta(cfg, "solo")) is None
    assert logins_da_equipe(cfg, _conta(cfg, "fada")) == ["tank", "dps1", "dps2", "fada"]
    assert lider_da_fada(cfg, _conta(cfg, "fada")).login == "tank"
    assert lider_da_fada(cfg, _conta(cfg, "dps1")) is None


def test_conta_listada_nao_lidera_e_conta_inativa_nao_entra():
    cfg = _config(a={"lista": ["b"]}, b={"lista": ["c"]}, c={},
                  d={"lista": ["e"]}, e={"ativa": False})
    assert da_conta(cfg, _conta(cfg, "b"))[1] == MEMBRO     # b está na lista de a
    assert da_conta(cfg, _conta(cfg, "c")) is None          # a lista de b é ignorada
    assert da_conta(cfg, _conta(cfg, "d")) is None          # e inativa: sem equipe


def test_fada_sem_a_marca_nao_e_convocada():
    cfg = _config(tank={"lista": ["x"]}, x={"pcp": False, "fada": False})
    assert da_conta(cfg, _conta(cfg, "x")) is None


# -- o protocolo ---------------------------------------------------------------

def _ctx(conta):
    return SimpleNamespace(
        account=conta, log=logging.getLogger("teste.pcp"),
        memory=SimpleNamespace(max_hp=lambda: 100, position=lambda: (0, 0)),
        raise_if_stopped=lambda: None, tick=time.sleep)


@pytest.fixture
def duas_contas():
    cfg = _config(tank={"lista": ["dps"]}, dps={})
    equipe = da_conta(cfg, _conta(cfg, "tank"))[0]
    lider = Sincronia(_ctx(_conta(cfg, "tank")), equipe, LIDER)
    membro = Sincronia(_ctx(_conta(cfg, "dps")), equipe, MEMBRO)
    yield lider, membro
    for login in ("tank", "dps"):
        mural.esquecer_estado(login)


def _nada():
    return None


def test_membro_segue_o_lider_ate_a_liberacao(duas_contas):
    lider, membro = duas_contas
    lider.abrir_epoca()
    assert membro.adotar_epoca(0.2, _nada)
    membro.ficar_pronto(ROTULO_NA_ENTRADA)
    assert lider.esperar_membros(ROTULO_NA_ENTRADA, 0.2, _nada)
    assert not membro.esperar_liberacao(ROTULO_TIME_FECHADO, 0.1, _nada)
    lider.liberar(ROTULO_TIME_FECHADO)
    assert membro.esperar_liberacao(ROTULO_TIME_FECHADO, 0.2, _nada)
    assert membro.vigiar() is None


def test_lider_nao_segue_sem_o_membro_pronto(duas_contas):
    lider, _ = duas_contas
    lider.abrir_epoca()
    assert not lider.esperar_membros(ROTULO_NA_ENTRADA, 0.1, _nada)
    # No "All in cave" o teto é desistência: segue sem os ausentes.
    assert lider.esperar_membros("All in cave", 0.1, _nada,
                                 seguir_sem_os_ausentes=True)


def test_aborto_do_lider_derruba_o_membro_com_team(duas_contas):
    lider, membro = duas_contas
    lider.abrir_epoca()
    assert membro.adotar_epoca(0.2, _nada)
    lider.encerrar_ciclo(abortado=True)
    assert membro.vigiar() == "team"


def test_lider_que_some_derruba_o_membro_com_leader_gone(duas_contas):
    lider, membro = duas_contas
    lider.abrir_epoca()
    assert membro.adotar_epoca(0.2, _nada)
    mural.esquecer_estado("tank")
    assert membro.vigiar() == "leader gone"


def test_quem_chega_depois_do_time_fechado_espera_a_proxima_epoca(duas_contas):
    lider, membro = duas_contas
    lider.abrir_epoca()
    lider.liberar(ROTULO_TIME_FECHADO)
    assert not membro.adotar_epoca(0.1, _nada)
    lider.abrir_epoca()
    assert membro.adotar_epoca(0.2, _nada)


def test_membro_nao_readota_a_epoca_que_ja_correu(duas_contas):
    lider, membro = duas_contas
    lider.abrir_epoca()
    assert membro.adotar_epoca(0.2, _nada)
    membro.encerrar_ciclo(abortado=False)
    assert not membro.adotar_epoca(0.1, _nada)


def test_conta_que_farma_bc_ou_hh_nao_e_a_fada_do_pcp():
    cfg = _config(tank={"lista": ["f"]}, f={"pcp": False, "fada": True})
    _conta(cfg, "f").bc_farm = True
    assert da_conta(cfg, _conta(cfg, "f")) is None


def test_o_estado_do_lider_nao_vence_enquanto_o_convite_bloqueia(duas_contas, monkeypatch):
    """`montar_o_time` bloqueia por dezenas de segundos: a batida mantém o estado."""
    from blazesbot.bot.pcp import equipe

    lider, _ = duas_contas
    monkeypatch.setattr(equipe, "CADENCIA_DA_PUBLICACAO", 0.05)
    publicacoes = []
    original = mural.publicar_estado
    monkeypatch.setattr(mural, "publicar_estado",
                        lambda *a, **k: (publicacoes.append(1), original(*a, **k)))
    with lider._batendo():
        time.sleep(0.4)
    assert len(publicacoes) >= 3


def test_aborto_da_equipe_no_guard_do_topo_vira_recuperar_sem_sair_do_laco():
    """O membro vê o aborto no `_guard` do topo da volta, não só no handler."""
    from enum import Enum

    from blazesbot.bot.pcp.equipe import AbortoDaEquipe
    from blazesbot.bot.rotina_de_cave import RotinaDeCave

    class Estado(Enum):
        A = 1
        R = 2

    class Rotina(RotinaDeCave):
        NOME = "T"
        ESTADO_INICIAL = Estado.A
        ESTADO_DE_RECUPERAR = Estado.R
        ABORTOS_DE_ESTADO = (AbortoDaEquipe,)

        def __init__(self, ctx):
            self.ctx = ctx
            self.esconder = SimpleNamespace(prender=lambda motivo: None)
            self.combat = SimpleNamespace(cuidar_da_comida_no_laco=lambda **k: None)
            self.abortou, self.voltas, self.recuperou = False, 0, False

        def _guard(self):
            if not self.abortou:
                self.abortou = True
                raise AbortoDaEquipe("team")

        def _falhar(self, mensagem, proximo=None):
            self._falhou = True
            self.state = Estado.R

        def _do_a(self):
            raise AssertionError("o estado A não podia rodar depois do aborto")

        def _do_r(self):
            self.recuperou = True

        def _vigiar_a_morte(self):
            return None

    ctx = SimpleNamespace(
        log=logging.getLogger("teste.pcp"), tick=lambda *_: None, runs_completed=0,
        memory=SimpleNamespace(hp=lambda: 100, position=lambda: (0, 0)))
    rotina = Rotina(ctx)
    rotina.run(should_continue=lambda: not rotina.recuperou)
    assert rotina.recuperou
