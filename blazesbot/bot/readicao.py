"""A READIÇÃO NA HORA: o líder do APP convida quem acabou de faltar no time.

Pedido do usuário em 29/11/2026: *"já aconteceu de eu tirar a fada do team e
quando adiciono ela de volta demora bastante para enviar o team pelo jogo,
sendo que quando é pela memória é super rápido"*. O convite pelo ClientGate
entra em ~1 s (log de 28/11/2026); a demora era de QUANDO o líder olha: a
conferência roda uma vez por volta da macro (~21 s) e respeita a cadência de
30 s (`time_do_app.CADENCIA_DAS_CONFERENCIAS`).

A regra: o pulso do time pergunta aqui, no máximo a cada `PASSO_DA_OLHADA`, se
há um membro DE PÉ que passou a FALTAR no time do jogo (leitura da memória,
sem clique). Mudou -> o líder confere na hora, UMA vez. Se a conta não aceitar,
fica para a cadência normal: insistir a cada olhada travaria a macro em
convites de 4 s. Quem volta de empréstimo tem o reconvite próprio
(`emprestimo.hora_de_reconvidar`), com teto.

O TIME PARTIDO (22/12/2026). Duas contas sem time ao mesmo tempo podem formar
dois times; aí cada coroa convidava os do outro lado e o jogo recusa quem já tem
time: ficava partido para sempre. Quem está em outro time não é convidado
(`em_outro_time`), e o grupo MENOR sai do dele (`juntar_o_time_partido`): a coroa
do outro lado convida cada um assim que ele fica livre.

DEPENDÊNCIA: chamado por `time_do_app.montar_se_for_a_hora`; usa os ajudantes
de leitura de lá (import tardio, para não fazer ciclo).
"""
from __future__ import annotations

import time
from typing import Any

from ..core import presenca_do_time
from ..core.client_gate import get_gate
from . import emprestimo, mural

# Cadência da olhada no time pela memória. Decisão de projeto, não medida: é
# uma leitura de memória por segundo, e o convite leva ~1 s.
PASSO_DA_OLHADA = 1.0

# Olhadas seguidas vendo o time partido antes de sair do meu. Decisão de projeto,
# não medida: a lista do outro lado pode estar atrasada enquanto o time se forma.
OLHADAS_PARA_SAIR = 5


def _time_publicado(login: str) -> set[str]:
    """Os nicks do time do jogo de `login`, como ele publicou. Vazio = não sei."""
    nicks = ((presenca_do_time.ler(login) or {}).get("nicks")
             or (mural.estado_da_conta(login) or {}).get("nicks") or ())
    return {n.strip().lower() for n in nicks if n and n.strip()}


def _nick(sup: Any, login: str) -> str:
    return (sup._nick_do_login(login) or "").strip().lower()


def em_outro_time(sup: Any, login: str) -> bool:
    """`login` já está num time do jogo sem mim? O jogo recusaria o meu convite."""
    dele = _time_publicado(login)
    return len(dele) > 1 and _nick(sup, sup.account.login) not in dele


def juntar_o_time_partido(sup: Any, memoria: Any) -> bool:
    """Sai do meu time quando o nosso está partido e o meu grupo é o que cede.

    Cede o MENOR; empatou, cede quem não tem o primeiro da ordem do time. Só com
    os dois grupos formados por gente nossa: time com estranho não se desfaz.
    """
    from .time_do_app import _nicks_no_time

    meu = set(_nicks_no_time(memoria) or ())
    ordem = [_nick(sup, x) for x in sup._membros_do_time()]

    def peso(grupo: set[str]) -> tuple[int, int]:
        return len(grupo), -min(ordem.index(n) for n in grupo)

    cede = len(meu) > 1 and meu <= set(ordem) and any(
        len(dele) > 1 and dele <= set(ordem) and not dele & meu and peso(dele) > peso(meu)
        for dele in map(_time_publicado, sup._membros_do_time()))
    sup._olhadas_partido = getattr(sup, "_olhadas_partido", 0) + 1 if cede else 0
    if sup._olhadas_partido < OLHADAS_PARA_SAIR:
        return False
    sup._olhadas_partido = 0
    gate, erro = get_gate(sup.pid)
    ctx = getattr(sup, "_ctx_atual", None)
    saiu, erro = gate.team_leave(ctx=ctx) if gate is not None else (False, erro)
    sup.log.warning("Time do APP: o time se partiu em dois; saio do grupo menor para "
                    "a outra coroa me chamar (%s).", "saí" if saiu else erro)
    return bool(saiu)


def _faltando_de_pe(sup: Any, memoria: Any) -> set[str] | None:
    """Logins do time que estão de pé e fora do time do jogo. `None` = não sei."""
    from .time_do_app import _esta_de_pe, _nicks_no_time

    presentes = _nicks_no_time(memoria)
    if presentes is None:
        return None
    faltando = set()
    for login in sup._membros_do_time():
        if login == sup.account.login:
            continue
        nick = (sup._nick_do_login(login) or "").strip().lower()
        if (nick and nick not in presentes and _esta_de_pe(login)
                and not em_outro_time(sup, login)):
            faltando.add(login)
    return faltando


def hora_de_conferir(sup: Any, memoria: Any) -> bool:
    """O líder deve conferir o time AGORA, fora da cadência?"""
    if emprestimo.hora_de_reconvidar(sup.config, sup.account.login):
        return True
    agora = time.monotonic()
    if agora < getattr(sup, "_proxima_olhada_no_time", 0.0) or memoria is None:
        return False
    sup._proxima_olhada_no_time = agora + PASSO_DA_OLHADA
    if juntar_o_time_partido(sup, memoria):
        return False
    from .time_do_app import sou_quem_convida

    if not sou_quem_convida(sup, memoria):
        return False            # seguidora: quem convida é o líder do jogo
    faltando = _faltando_de_pe(sup, memoria)
    if faltando is None:
        return False
    novos = faltando - getattr(sup, "_faltando_visto", set())
    sup._faltando_visto = faltando
    if novos:
        sup.log.info("Time do APP: %s de pé e fora do time — convidando já.",
                     ", ".join(sorted(novos)))
    return bool(novos)
