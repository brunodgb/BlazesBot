"""A varredura do convite não procura mais o modelo legado com nick embutido.

Achado A17 da auditoria de 27/09/2026: `state_team_invite.png` foi recortado
com o nick de quem convidava dentro, então nunca reconhece convite de estranho
-- o caso que a varredura da conta de reset existe para cobrir -- e custava uma
busca no quadro inteiro por passada. `PROCURAR_O_CONVITE_LEGADO` é o interruptor.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace

from blazesbot.bot import aceitador_de_convite as mod


def _procurados(monkeypatch) -> list[str]:
    carregados: list[str] = []

    def carregar(nome):
        carregados.append(nome)
        return object()

    aceitador = mod.InviteAcceptor.__new__(mod.InviteAcceptor)
    aceitador.ctx = SimpleNamespace(templates=SimpleNamespace(load=carregar),
                                    log=logging.getLogger("teste.convite"),
                                    coords=SimpleNamespace(confirm_ok=(437, 335)))
    monkeypatch.setattr(mod, "find_template", lambda *_a, **_k: None)
    assert aceitador._achar_caixa(object()) is None
    return carregados


def test_so_o_modelo_de_TEXTO_e_procurado(monkeypatch):
    assert mod.PROCURAR_O_CONVITE_LEGADO is False
    assert mod.INVITE_TEMPLATE not in _procurados(monkeypatch)


def test_LIGADO_volta_a_procurar_o_legado_depois_do_texto(monkeypatch):
    monkeypatch.setattr(mod, "PROCURAR_O_CONVITE_LEGADO", True)
    procurados = _procurados(monkeypatch)
    assert procurados.index(mod.INVITE_TEXT_TEMPLATE) < procurados.index(
        mod.INVITE_TEMPLATE)
