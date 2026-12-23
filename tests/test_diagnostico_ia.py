"""CONTRATO do diagnóstico para IA (`core/diagnostico_ia.py`).

Não espelha o código: trava as LEIS do desenho (`docs/decisoes/auto-consciencia.md`).
  * anti-flood: repetição não vira linha repetida;
  * laço improdutivo sai sozinho, e log normal não vira evento;
  * o handler nunca derruba quem loga;
  * uma conta não some dentro da janela da outra;
  * o evento aponta o ponto do código.
"""
from __future__ import annotations

import json
import logging

import pytest

from blazesbot.core import diagnostico_ia as d


@pytest.fixture
def captura(tmp_path):
    """Um handler isolado, num logger que não é o do bot."""
    handler = d.Captura(tmp_path / "diagnostico.jsonl")
    raiz = logging.getLogger("teste_ia")
    raiz.setLevel(logging.DEBUG)
    raiz.propagate = False
    raiz.addHandler(handler)
    yield handler
    raiz.removeHandler(handler)
    handler.close()
    d._FONTES.clear()


def _linhas(handler) -> list[dict]:
    handler.fechar_janelas()
    caminho = handler._arquivo.baseFilename
    with open(caminho, encoding="utf-8") as fh:
        return [json.loads(linha) for linha in fh if linha.strip()]


def test_dez_mil_avisos_iguais_viram_duas_linhas(captura):
    log = logging.getLogger("teste_ia.conta1")
    for i in range(10_000):
        log.warning("Não conseguiu montar em %ss", i)

    eventos = [e for e in _linhas(captura) if e["categoria"] == d.AVISO]

    assert len(eventos) == 2
    assert eventos[0]["origem"] == "log" and eventos[0]["repeticoes"] == 1
    assert eventos[1]["origem"] == "repeticao"
    assert eventos[1]["repeticoes"] == 9_999


def test_rajada_do_mesmo_ponto_vira_laco_improdutivo(captura):
    log = logging.getLogger("teste_ia.conta1")
    for _ in range(3 * d.LINHAS_POR_SEGUNDO_QUE_E_LACO):
        log.info("em batalha e a pé: matando antes de andar")

    lacos = [e for e in _linhas(captura) if e["categoria"] == d.LOOP_IMPRODUTIVO]

    assert lacos and lacos[0]["origem"] == "rajada"
    assert lacos[0]["codigo"]["arquivo"].endswith("test_diagnostico_ia.py")


def test_log_normal_nao_vira_evento(captura):
    log = logging.getLogger("teste_ia.conta1")
    for i in range(d.LINHAS_POR_SEGUNDO_QUE_E_LACO // 2):
        log.info("waypoint %s alcançado", i)
        log.debug("leitura %s", i)

    assert _linhas(captura) == []


def test_fonte_de_estado_que_explode_nao_derruba_quem_loga(captura):
    class MemoriaQuebrada:
        def alive(self):
            raise OSError("processo morreu")

    quebrada = MemoriaQuebrada()
    d.fonte_de_estado("conta1", quebrada)

    logging.getLogger("teste_ia.conta1").error("falhou")   # não pode levantar

    (evento,) = _linhas(captura)
    assert "processo morreu" in evento["estado"]["erro"]
    assert evento["categoria"] == d.ERRO_LOGICA and evento["severidade"] == "erro"


def test_cada_conta_tem_a_sua_janela(captura):
    for conta in ("conta1", "conta2"):
        for _ in range(5):
            logging.getLogger(f"teste_ia.{conta}").warning("mesmo ponto")

    completas = [e for e in _linhas(captura) if e["origem"] == "log"]

    assert sorted(e["conta"] for e in completas) == ["conta1", "conta2"]


def test_dez_contas_ao_mesmo_tempo_nao_embaralham_o_arquivo(captura):
    import threading

    vezes = d.LINHAS_POR_SEGUNDO_QUE_E_LACO - 20   # abaixo do corte: não é laço

    def conta(nome):
        log = logging.getLogger(f"teste_ia.{nome}")
        for _ in range(vezes):
            log.warning("mesmo ponto, contas diferentes")

    threads = [threading.Thread(target=conta, args=(f"c{i}",)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    eventos = _linhas(captura)   # cada linha tem de ser JSON inteiro

    assert sorted(e["conta"] for e in eventos if e["origem"] == "log") == sorted(
        f"c{i}" for i in range(10))
    assert all(e["repeticoes"] == vezes - 1
               for e in eventos if e["origem"] == "repeticao")
    assert len(eventos) == 20


def test_o_evento_aponta_o_codigo_e_leva_a_marca(captura):
    def quem_chama():
        logging.getLogger("teste_ia.conta1").info(
            "imagem=%s memória=%s", True, False,
            extra={"ia": d.DESYNC_MEMORIA, "dica": "esperado iguais"})

    quem_chama()

    (evento,) = _linhas(captura)
    assert evento["categoria"] == d.DESYNC_MEMORIA
    assert evento["dica"] == "esperado iguais"
    assert evento["modelo"] == "imagem=%s memória=%s"
    assert evento["codigo"]["funcao"].endswith("quem_chama")
    # A cadeia só leva quadros de dentro do pacote `blazesbot/`: o teste, que
    # mora fora dele, fica de fora (a cadeia cheia se confere ao vivo).
    assert evento["codigo"]["cadeia"] == []
    assert len(evento["ponto"]) == 10


def test_anotar_direto_aponta_quem_chamou(captura, monkeypatch):
    monkeypatch.setattr(d, "_captura", captura)

    d.anotar(d.OPORTUNIDADE_MELHORIA, "primário suspenso", conta="conta1",
             dados={"chave": "venda.pela_memoria"})

    (evento,) = _linhas(captura)
    assert evento["origem"] == "codigo" and evento["conta"] == "conta1"
    assert evento["codigo"]["funcao"].endswith("test_anotar_direto_aponta_quem_chamou")
    assert evento["dados"] == {"chave": "venda.pela_memoria"}


def test_contexto_curto_que_fecha_nao_apaga_o_estado_da_sessao(captura):
    """A limpeza da bolsa, a morte e o time abrem contextos curtos da MESMA
    conta: o que fechou não pode tirar o estado do evento."""
    class Memoria:
        def __init__(self, vida):
            self.vida = vida
            self.pm = type("Pm", (), {"process_handle": 1})()

        def alive(self):
            return True

        def vida_pct(self):
            return self.vida

        def position(self):
            return (1, 2)

        def in_battle(self):
            return False

        def is_mounted(self):
            return False

        def bag_count(self):
            return 10

        def alvo_atual(self, varrer=True):
            return None

        def id_do_alvo(self):
            return 0

    da_sessao, curta = Memoria(80), Memoria(55)
    d.fonte_de_estado("conta1", da_sessao)
    d.fonte_de_estado("conta1", curta)
    curta.pm.process_handle = None            # o contexto curto fechou

    logging.getLogger("teste_ia.conta1").warning("algo")

    (evento,) = _linhas(captura)
    assert evento["estado"]["vida_pct"] == 80


def test_log_com_formatacao_quebrada_ainda_grava_a_primeira(captura):
    # Direto ao handler: pelo logger, o capturador do pytest é quem levantaria.
    captura.handle(logging.LogRecord("teste_ia.conta1", logging.WARNING, __file__, 5,
                                     "texto sem placeholder", (1, 2), None))

    (evento,) = _linhas(captura)
    assert evento["origem"] == "log" and "args=(1, 2)" in evento["msg"]
    assert "não formata" in evento["dica"]


def _registro(created, linha=10, nivel=logging.WARNING, nome="teste_ia.conta1"):
    r = logging.LogRecord(nome, nivel, __file__, linha, "repete", None, None)
    r.created = created
    return r


def test_ponto_que_so_repete_tem_o_resumo_gravado_sem_chave_nova(captura):
    captura.handle(_registro(1000.0))
    captura.handle(_registro(1001.0))
    # Passada a janela, outra repetição do MESMO ponto abre a nova janela e,
    # na varredura seguinte, a antiga é resumida -- sem esperar o encerramento.
    captura.handle(_registro(1000.0 + d.JANELA_DA_REPETICAO + 1))
    captura.handle(_registro(1000.0 + d.JANELA_DA_REPETICAO + d.VARREDURA_DAS_JANELAS + 2))
    caminho = captura._arquivo.baseFilename
    with open(caminho, encoding="utf-8") as fh:
        antes_de_fechar = [json.loads(linha) for linha in fh if linha.strip()]

    assert [e["origem"] for e in antes_de_fechar].count("repeticao") == 1


def test_o_pico_do_laco_vai_para_o_resumo(captura):
    for _ in range(250):
        captura.handle(_registro(5000.0, linha=20, nivel=logging.INFO))

    lacos = [e for e in _linhas(captura) if e["categoria"] == d.LOOP_IMPRODUTIVO]

    assert max(e.get("pico_por_segundo", 0) for e in lacos) == 250


def test_duas_estrategias_suspensas_no_mesmo_ponto_saem_as_duas(captura, monkeypatch):
    monkeypatch.setattr(d, "_captura", captura)

    for npc in ("Rich", "Roaming Apothecary"):
        d.anotar(d.OPORTUNIDADE_MELHORIA, "suspenso", conta="conta1",
                 dados={"chave": f"dialogo.pelo_interact.{npc}"})

    chaves = sorted(e["dados"]["chave"] for e in _linhas(captura) if e["origem"] == "codigo")
    assert chaves == ["dialogo.pelo_interact.Rich", "dialogo.pelo_interact.Roaming Apothecary"]


def test_falha_do_proprio_diagnostico_deixa_rastro_uma_vez(captura, monkeypatch):
    """Cego calado é o pior modo de falha: a 1ª falha interna vira linha."""
    def explode(*_a, **_k):
        raise RuntimeError("defeito no diagnóstico")

    monkeypatch.setattr(captura, "_evento", explode)
    log = logging.getLogger("teste_ia.conta1")
    log.warning("um")
    log.warning("dois")   # não pode levantar nem gravar de novo

    (falha,) = _linhas(captura)
    assert falha["origem"] == "falha_interna" and "defeito no diagnóstico" in falha["exc"]


def test_discriminador_pelo_extra_separa_fatos_do_mesmo_ponto(captura):
    log = logging.getLogger("teste_ia.conta1")
    for npc in ("Rich", "Rich", "Apothecary"):
        log.warning("falhou com %s", npc, extra={"discriminador": npc})

    completas = [e["msg"] for e in _linhas(captura) if e["origem"] == "log"]
    assert completas == ["falhou com Rich", "falhou com Apothecary"]
