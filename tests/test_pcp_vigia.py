"""A vigia do PCP: o que aborta a run e, principalmente, o que NUNCA aborta.

Contrato, não espelho: o time inteiro pode perder uma run por um aborto falso, e
a conta pode ficar horas parada por um aborto que não vem. Então vale provar que
(1) o teto de estágio, o morto há muito e o travado abortam, (2) "não sei"
(leitura ausente) nunca conta, e (3) o travado NÃO dispara em batalha, em barreira
de equipe nem fora da cave. A vigia não lê nada: tudo chega por argumento.
"""
from __future__ import annotations

from types import SimpleNamespace

from blazesbot.bot.pcp import mapa_pcp
from blazesbot.bot.pcp.routine import ESTADOS_QUE_PODEM_TRAVAR, PCPRoutine, PCPState
from blazesbot.bot.pcp.vigia import AbortoDaRun, VigiaDoPCP, categoria_da_falha

DENTRO = (300, -40)       # dentro da caixa da cave
FORA = (-700, 700)        # em Cloud Island


def _ver(vigia, agora, **leitura):
    padrao = {"hp": 100, "pos": DENTRO, "em_batalha": False}
    return vigia.avaliar(agora, **{**padrao, **leitura})


def test_estagio_que_passou_do_teto_aborta_e_antes_do_teto_nao():
    vigia = VigiaDoPCP()
    estagio = ("coral", 600.0, 1000.0)
    assert _ver(vigia, 1599.0, estagio=estagio) is None
    assert _ver(vigia, 1600.0, estagio=estagio) == "stage [coral] over 600s"


def test_morto_aborta_com_90s_dentro_e_20s_fora_da_cave():
    dentro, fora = VigiaDoPCP(), VigiaDoPCP()
    assert _ver(dentro, 0.0, hp=0) is None and _ver(fora, 0.0, hp=0, pos=FORA) is None
    assert _ver(dentro, 30.0, hp=0) is None            # 30 s morto dentro: espera
    assert _ver(fora, 30.0, hp=0, pos=FORA) == "dead for 30s"
    assert _ver(dentro, 90.0, hp=0) == "dead for 90s"


def test_reviver_zera_a_contagem_do_morto():
    vigia = VigiaDoPCP()
    _ver(vigia, 0.0, hp=0)
    assert _ver(vigia, 80.0, hp=100) is None            # de pé: zera
    assert _ver(vigia, 85.0, hp=0) is None              # morreu de novo: recomeça
    assert _ver(vigia, 170.0, hp=0) is None             # só 85 s desde a nova morte


def test_leitura_ausente_nunca_conta_como_morto_nem_como_parado():
    vigia = VigiaDoPCP()
    for agora in range(0, 400, 2):
        assert _ver(vigia, float(agora), hp=None, pos=None, em_batalha=None,
                    vale_travado=True) is None


def test_parado_120s_fora_de_batalha_aborta_e_andar_destrava():
    vigia = VigiaDoPCP()
    assert _ver(vigia, 0.0, vale_travado=True) is None
    assert _ver(vigia, 119.0, vale_travado=True) is None
    assert _ver(vigia, 121.0, vale_travado=True) == "stuck for 120s"
    andando = VigiaDoPCP()
    for agora in range(0, 300, 2):                      # anda 1 unidade a cada 2 s
        pos = (DENTRO[0] + agora // 2 % 2, DENTRO[1])
        assert _ver(andando, float(agora), pos=pos, vale_travado=True) is None


def test_parado_nunca_dispara_em_batalha_nem_na_espera_nem_fora_da_cave():
    for leitura in ({"em_batalha": True}, {"em_batalha": None},
                    {"vale_travado": False}, {"pos": FORA}):
        vigia = VigiaDoPCP()
        padrao = {"vale_travado": True, **leitura}
        for agora in range(0, 400, 2):
            assert _ver(vigia, float(agora), **padrao) is None, leitura


def test_responde_no_maximo_uma_vez_por_segundo():
    vigia = VigiaDoPCP()
    estagio = ("yechun", 10.0, 0.0)
    assert _ver(vigia, 1.0, estagio=estagio) is None   # ainda no teto
    assert _ver(vigia, 1.2, estagio=("yechun", 0.0, 0.0)) is None   # < 1 s: nem olha
    assert _ver(vigia, 2.5, estagio=("yechun", 0.0, 0.0)) == "stage [yechun] over 0s"


def test_o_aborto_da_vigia_e_desfecho_de_estagio_e_a_categoria_e_estavel():
    assert AbortoDaRun in PCPRoutine.ABORTOS_DE_ESTADO
    assert categoria_da_falha("stage [coral] over 600s") == "estagio:coral"
    assert categoria_da_falha("dead for 93s") == "morto"
    assert categoria_da_falha("stuck for 120s") == "parado"
    assert categoria_da_falha("aborto da equipe: leader gone") == "equipe"
    assert categoria_da_falha("morri na limpeza 'First step'") == "morte"


def test_o_travado_nao_vale_na_entrada_nem_na_saida():
    assert PCPState.SAIR not in ESTADOS_QUE_PODEM_TRAVAR
    assert PCPState.ENTRAR not in ESTADOS_QUE_PODEM_TRAVAR
    assert PCPState.LIMPEZA_1 in ESTADOS_QUE_PODEM_TRAVAR


def _rotina(estado):
    rotina = object.__new__(PCPRoutine)
    rotina.state, rotina._tempo_inicio_estagio = estado, 50.0
    rotina.ctx = SimpleNamespace(settings=SimpleNamespace(
        pcp=SimpleNamespace(fase1_segundos=90, fase2_segundos=80)))
    return rotina


def test_o_teto_da_fase_acompanha_os_segundos_da_conta_e_os_bosses_usam_a_tabela():
    assert _rotina(PCPState.LIMPEZA_1)._estagio_vigiado() == (
        "phase", mapa_pcp.teto_da_fase(90), 50.0)
    assert _rotina(PCPState.LIMPEZA_2)._estagio_vigiado()[1] == mapa_pcp.teto_da_fase(80)
    assert _rotina(PCPState.SUB_BOSS_CORAL_GOBLIN)._estagio_vigiado() == (
        "coral", mapa_pcp.TETOS_DE_ESTAGIO["coral"], 50.0)
    assert _rotina(PCPState.BOSS_YE_CHUN)._estagio_vigiado()[0] == "yechun"
    assert _rotina(PCPState.SAIR)._estagio_vigiado() is None
