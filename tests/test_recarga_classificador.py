"""CONTRATO de segurança da atualização ao vivo (`core/recarga_classificador`).

A troca a quente só pode acontecer quando ela alcança o processo vivo; o resto
tem de virar reinício. Não depende do jogo.
"""
from blazesbot.core.recarga_classificador import classificar

BASE = '''
import math
LIMITE = 2.0
ROTA = (LIMITE, 1)

def f(x):
    return x * LIMITE

class C:
    def __init__(self):
        self.a = 1
    def m(self):
        return self.a
'''


def test_corpo_de_funcao_e_constante_sao_a_quente():
    v = classificar(BASE, BASE.replace("x * LIMITE", "x + 1").replace("return self.a", "return 2"))
    assert v.reinicio is None and set(v.funcoes) == {"f", "C.m"}


def test_init_assinatura_e_import_pedem_reinicio():
    assert classificar(BASE, BASE.replace("self.a = 1", "self.a = 2")).reinicio
    assert classificar(BASE, BASE.replace("def f(x):", "def f(x, y=0):")).reinicio
    assert classificar(BASE, BASE.replace("import math", "import os")).reinicio


def test_constante_lida_na_carga_pede_reinicio():
    assert "LIMITE" in classificar(BASE, BASE.replace("LIMITE = 2.0", "LIMITE = 3.0")).reinicio


def test_remocao_pede_reinicio():
    assert classificar(BASE, BASE.replace("def f(x):\n    return x * LIMITE\n", "")).reinicio


def test_lidos_de_self_vao_para_a_conferencia_viva():
    v = classificar(BASE, BASE.replace("return self.a", "return self.zz"))
    assert v.reinicio is None and v.lidos_de_self["C.m"] == {"zz"}
