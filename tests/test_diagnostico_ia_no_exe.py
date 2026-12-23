"""REGRA (usuário, 23/11/2026): no `.exe` o diagnóstico para IA fica SEMPRE
desligado -- no PC do Bob ele fazia o BlazesBot fechar. O `21-GERAR-EXE` e o
`22-PUBLICAR-ATUALIZACAO` recusam empacotar com ele ligado; este teste, no
portão, impede o commit que o religaria."""
import sys

from blazesbot.core import diagnostico_ia
from blazesbot.tools.empacotar import diagnostico_ia_desligado_no_exe


def test_diagnostico_ia_sempre_desligado_no_exe():
    assert diagnostico_ia_desligado_no_exe()
    assert not hasattr(sys, "frozen")


def test_diagnostico_ia_ligado_no_codigo_fonte():
    # O ambiente de teste (`3-INICIAR-WEB`) precisa dele: é onde se testa de verdade.
    assert diagnostico_ia.DIAGNOSTICO_PARA_IA
