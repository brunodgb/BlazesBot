"""CONTRATO de segurança da porta do celular (`blazesbot/web_celular.py`).

Ela roda dentro de um processo administrador: sem a chave certa, ou vinda de uma página de navegador, nenhuma ordem
pode ser cumprida; e ordem fora da lista não existe.
"""
import http.client
import json
import threading

import pytest

from blazesbot import web_celular

CHAVE = "chave-do-teste"


class ApiFalsa:
    def __init__(self):
        self.feito = []

    def parar(self):
        self.feito.append("parar")
        return {"ok": True}

    def pausar(self):
        self.feito.append("pausar")
        return {"ok": True}

    def retomar(self):
        self.feito.append("retomar")
        return {"ok": True}

    def contas_sem_itens_para_apagar(self):
        return []

    def iniciar(self):
        return {"ok": False, "ajudantes": [{"uid": "1"}]}

    def definir_senha(self, *_):
        self.feito.append("senha")


@pytest.fixture
def porta():
    api = ApiFalsa()
    servidor = web_celular.criar_servidor(None, api, CHAVE)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield servidor, api
    servidor.shutdown()
    servidor.server_close()


def _pedir(servidor, corpo, **cabecalhos):
    conexao = http.client.HTTPConnection("127.0.0.1", servidor.server_address[1], timeout=5)
    conexao.request("POST", "/", json.dumps(corpo), cabecalhos)
    r = conexao.getresponse()
    return r.status, json.loads(r.read())


def test_so_escuta_neste_computador(porta):
    assert porta[0].server_address[0] == "127.0.0.1"


@pytest.mark.parametrize("cabecalhos", [
    {}, {"X-Chave": "errada"}, {"X-Chave": "é"}, {"X-Chave": CHAVE, "Origin": "null"},
    {"X-Chave": CHAVE, "Host": "site-qualquer.com"},
])
def test_recusa_quem_nao_e_a_central(porta, cabecalhos):
    servidor, api = porta
    assert _pedir(servidor, {"ordem": "parar"}, **cabecalhos)[0] == 403
    assert api.feito == []


def test_cumpre_so_as_ordens_da_lista(porta):
    servidor, api = porta
    for ordem in ("parar", "pausar", "retomar"):
        assert _pedir(servidor, {"ordem": ordem}, **{"X-Chave": CHAVE}) == (200, {"erro": ""})
    for pedido in ({"ordem": "definir_senha", "uid": "1", "valor": "x"}, {"ordem": "__class__"}, ["parar"], None):
        assert _pedir(servidor, pedido, **{"X-Chave": CHAVE})[1]["erro"]
    assert api.feito == ["parar", "pausar", "retomar"]


def test_pergunta_do_hollow_nao_e_respondida_pelo_celular(porta):
    assert "computador" in _pedir(porta[0], {"ordem": "iniciar"}, **{"X-Chave": CHAVE})[1]["erro"]


def test_pedido_grande_demais_e_recusado(porta):
    assert _pedir(porta[0], "x" * web_celular.TAMANHO_MAXIMO, **{"X-Chave": CHAVE})[0] == 400
    assert porta[1].feito == []


def test_no_exe_nunca_abre(monkeypatch):
    monkeypatch.setattr(web_celular.sys, "frozen", True, raising=False)
    monkeypatch.setattr(web_celular, "criar_servidor", lambda *_: pytest.fail("abriu no .exe"))
    web_celular.abrir(None, None)
