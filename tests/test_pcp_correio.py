"""O correio do PCP: quando sai de casa e quando NÃO sai.

Contrato, não espelho: o que a janela do jogo responde (anexar, Enviar) está no
TAREFAS.md como validação ao vivo. Aqui só a regra que não depende do jogo --
a hora de mandar, as condições para nem sair, o desligamento por falhas e o que
a rotina faz com o retorno.
"""
from __future__ import annotations

import logging
from contextlib import nullcontext
from types import SimpleNamespace

from blazesbot.bot.pcp import mapa_pcp
from blazesbot.bot.pcp.correio import CorreioDoPCP, minimo_para_mandar
from blazesbot.bot.pcp.routine import PCPRoutine, PCPState
from blazesbot.bot.pcp.vigia import VigiaDoPCP


def test_o_intervalo_derruba_o_minimo_para_um():
    assert minimo_para_mandar(4, 180, 10) == 4
    assert minimo_para_mandar(4, 180, 180) == 1
    assert minimo_para_mandar(4, 0, 9999) == 4          # intervalo 0 = só pelo limite


def _correio(*, ligado=True, destinatario="Mula", dado=("A.png",), correio=("A.png",),
             charm="7", recortes=True, na_bolsa=2):
    c = object.__new__(CorreioDoPCP)
    c.ctx = SimpleNamespace(
        log=logging.getLogger("teste.correio"),
        settings=SimpleNamespace(
            keys=SimpleNamespace(stone_charm=charm, guild_token=""),
            pcp=SimpleNamespace(
                correio_ligado=ligado, correio_destinatario=destinatario,
                lista_dado=list(dado), correio_lista=list(correio),
                correio_limite=2, correio_a_cada_min=180,
                usar_pedra_de_teleporte=False, usar_pacote_de_coragem=False)),
        templates=SimpleNamespace(load=lambda n: object() if recortes else None,
                                  load_color=lambda n: object()))
    c._ultimo_envio, c._falhas_seguidas, c._avisados = 0.0, 0, set()
    c.visitas = []
    c._contar = lambda modelos: [("A.png", (1, 1))] * na_bolsa
    c._visitar = lambda guard, modelos, n: (c.visitas.append(n), True)[1]
    return c


def test_sem_hora_ou_sem_condicao_nem_sai_de_casa():
    import time
    for correio in (_correio(ligado=False), _correio(destinatario=" "),
                    _correio(correio=()), _correio(dado=()),
                    _correio(recortes=False)):
        correio._ultimo_envio = time.time()
        assert correio.rodar(lambda: None) is True
        assert correio.visitas == []


def test_abaixo_do_limite_e_antes_do_intervalo_nao_manda():
    import time
    c = _correio(na_bolsa=1)
    c._ultimo_envio = time.time()
    assert c.rodar(lambda: None) is True and c.visitas == []


def test_no_limite_manda_e_depois_do_intervalo_basta_um():
    import time
    c = _correio(na_bolsa=2)
    c._ultimo_envio = time.time()
    c.rodar(lambda: None)
    assert c.visitas == [2]
    c = _correio(na_bolsa=1)
    c._ultimo_envio = time.time() - 181 * 60
    c.rodar(lambda: None)
    assert c.visitas == [1]


def test_duas_visitas_sem_enviar_desligam_o_correio():
    import time
    c = _correio(na_bolsa=5)
    c._ultimo_envio = time.time()
    c._falhas_seguidas = mapa_pcp.FALHAS_SEGUIDAS_PARA_DESLIGAR_O_CORREIO
    c.rodar(lambda: None)
    assert c.visitas == []


def test_a_rotina_so_viaja_se_o_correio_deixou_em_stone_city():
    rotina = object.__new__(PCPRoutine)
    rotina.vigia = VigiaDoPCP()
    rotina._mural_batendo = nullcontext
    rotina._guard = lambda *a, **k: None
    destinos: list[object] = []
    rotina._ir_para = lambda estado, *a: destinos.append(estado)
    rotina._falhar = lambda *a, **k: destinos.append("falhou")
    rotina.correio = SimpleNamespace(rodar=lambda guard: True)
    rotina._do_correio()
    rotina.correio = SimpleNamespace(rodar=lambda guard: False)
    rotina._do_correio()
    assert destinos == [PCPState.VIAJAR, "falhou"]


def test_a_viagem_parte_da_perna_da_zona_da_posicao():
    # Contrato estrutural: uma zona por perna, e a posição escolhe a perna.
    assert len(mapa_pcp.ZONAS_DA_VIAGEM) == len(mapa_pcp.PERNAS_DA_VIAGEM)
    assert mapa_pcp.perna_da_posicao((100, -500)) == 0       # Stone City
    assert mapa_pcp.perna_da_posicao((593, 1227)) == 2       # Peace Island
    assert mapa_pcp.perna_da_posicao((-136, 1016)) is None   # Cloud Island: fora da rota
    assert mapa_pcp.perna_da_posicao(None) is None


def test_voltar_so_gasta_return_charm_fora_da_rota():
    gastou = []

    def _correio_em(pos):
        c = _correio()
        c.ctx.memory = SimpleNamespace(position=lambda: pos)
        c._janela_de_venda = lambda: SimpleNamespace(
            voltar_para_a_cidade=lambda: gastou.append(pos) or True)
        return c

    assert _correio_em((593, 1227))._voltar() is True      # Peace Island: na rota
    assert _correio_em((-136, 1016))._voltar() is True     # Cloud Island: já lá
    assert gastou == []
    assert _correio_em((5000, 5000))._voltar() is True     # fora da rota: Return Charm
    assert gastou == [(5000, 5000)]


def test_pedra_so_vale_depois_da_recarga_e_so_grava_se_saltou():
    import time

    def _em(usada_ha_min, saltou):
        c = _correio()
        pcp = c.ctx.settings.pcp
        pcp.usar_pedra_de_teleporte = True
        pcp.teleport_stone_usada_em = time.time() - usada_ha_min * 60
        c.ctx.config = SimpleNamespace(save=lambda: None)
        usos, planob = [], []
        c._usar_a_teleport_stone = lambda: usos.append(1) or saltou
        c._janela_de_venda = lambda: SimpleNamespace(
            voltar_para_a_cidade=lambda: planob.append(1) or True)
        antes = pcp.teleport_stone_usada_em
        assert c.partir() is True
        return usos, planob, pcp.teleport_stone_usada_em != antes

    assert _em(0, True) == ([], [1], False)          # recarga em curso: plano B
    assert _em(59, True) == ([], [1], False)
    assert _em(61, True) == ([1], [], True)          # pronta e saltou: grava
    assert _em(61, False) == ([1], [1], False)       # pronta, nao saltou: plano B, nao grava
    assert _em(0, True)[0] == [] and _em(10**6, True)[0] == [1]  # nunca usada = pronta
