"""A FADA ESCOLHE SOZINHA QUEM CURAR, pelo painel do time do jogo (01/12/2026).

Pedido do usuário: *"em vez dos aliados pedirem para ser curados, ela já saber
quem e quando curar de forma mais eficiente"*.

ANTES, a fila era só o que as vítimas publicavam no mural, e em batalha a vítima
só avisava no CRÍTICO (metade do "pedir cura", `supervisor.avisar_a_fada`).
Medido em 01/12/2026: WizzOfBlazes4 desceu de 95% a 70% e WizzOfBlazes5 ficou em
50% em batalha, abaixo do "pedir" do líder (86%) e acima do crítico (43%), e a
Fada não sabia de nenhum dos dois.

AGORA, a cada `PASSO_DA_LEITURA_DO_TIME`, a Fada lê o painel do time
(`core/time_pelo_jogo.vidas_do_time`) e põe na fila do mural quem está abaixo do
"pedir cura" do líder. De quem já está na fila, atualiza a vida pelo painel: é o
número que `FadaDoTime._curar` confere para parar. O resto do laço NÃO muda:
ordem de chegada com o crítico na frente, clique conferido pelo id, desistência,
Cure Spell. A leitura roda dentro do `dormir` da Fada, que é chamado em toda
espera (no laço e no meio da cura), por isso `fada.py` não foi tocado.

O QUE FICA DE FORA, E POR QUÊ:
- MORTO (HP 0) não entra na fila de cura. O reviver continua pelo aviso da
  própria vítima (`morte.py`), que sabe da morte na hora pela memória dela e
  decide entre esperar a Fada e o Jackstraw; marcar a morte daqui brigaria com
  essa decisão.
- Quem a Fada largou (`mural.fada_desistiu_de`) não volta pela leitura: vai de
  poção, como antes, até a desistência vencer.
- Só a Fada do APP, no laço próprio (`fada_montagem`, sem `so_montar`).
"""
from __future__ import annotations

import time
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from ..core.time_pelo_jogo import vidas_do_time

CURA_PELO_PAINEL_DO_JOGO = True
# Uma leitura custa uma chamada do gate (~11 ms medidos em 13/11/2026); a Fada
# dorme em fatias de 0,02 a 0,34 s, e a vida no APP cai ~4% por segundo no pior
# trecho medido (01/12/2026): 0,3 s basta para nada passar despercebido.
PASSO_DA_LEITURA_DO_TIME = 0.3


class FilaPeloPainel:
    """Põe na fila de cura quem o painel do time mostra abaixo do "pedir"."""

    def __init__(self, *, pid: int, log: Any, meu_login: str,
                 membros_do_time: Callable[[], list[str]],
                 nick_de: Callable[[str], str], pedir_pct: Callable[[], float],
                 mural: Any, relogio: Any) -> None:
        self._pid = pid
        self._log = log
        self._meu = (meu_login or "").strip().lower()
        self._membros_do_time = membros_do_time
        self._nick_de = nick_de
        self._pedir_pct = pedir_pct
        self._mural = mural
        self._relogio = relogio
        self._proxima = 0.0
        self.entradas = 0

    def atualizar(self) -> None:
        if not CURA_PELO_PAINEL_DO_JOGO or time.monotonic() < self._proxima:
            return
        self._proxima = time.monotonic() + PASSO_DA_LEITURA_DO_TIME
        vidas = vidas_do_time(self._pid, self._relogio)
        if not vidas:
            return
        pedir = self._pedir_pct()
        for login in self._membros_do_time():
            if not login or login.strip().lower() == self._meu:
                continue
            nick = (self._nick_de(login) or "").strip()
            hp, maximo = vidas.get(nick.lower(), (0, 0))
            if hp <= 0 or maximo <= 0:
                continue                      # morto, ou fora do painel
            pct = min(100.0, hp * 100.0 / maximo)
            if self._mural.pedido_de(login) is not None:
                self._mural.pedir_cura(login, pct)   # mantém a ordem de chegada
            elif pct < pedir and not self._mural.fada_desistiu_de(login):
                self._mural.pedir_cura(login, pct)
                self.entradas += 1
                self._log.info("FADA: %s está com %.0f%% de vida no painel do time. "
                               "Entra na fila de cura.", nick, pct)


def dormir_com_leitura(dormir: Callable[[float], bool], fila: FilaPeloPainel,
                       log: Any) -> Callable[[float], bool]:
    """O `dormir` da Fada que, antes de cada espera, lê o painel do time."""
    def _dormir(segundos: float) -> bool:
        try:
            fila.atualizar()
        except Exception as exc:              # leitura nunca derruba a Fada
            log.debug("FADA: leitura do painel do time falhou: %s", exc)
        return dormir(segundos)
    return _dormir


def vidas_atuais(pid: int, dormir: Callable[[float], Any]) -> list[dict] | None:
    """[{"nome", "hp"}] dos outros membros com o hp ATUAL (10º retorno de
    `uiTeamGetMemberInfo`), no formato de `Memory.vida_do_time`.

    Troca de fonte de 07/12/2026: a struct do time (`OFF_MEMBRO_HP`, 0x34) é a
    vida MÁXIMA (`docs/PONTEIROS.md`), e a Fada dividia máximo por máximo
    (sempre ~100%, falso "curado"). O painel do jogo traz as duas, medido em
    06/12/2026 (7 membros, 3 contas).
    """
    relogio = SimpleNamespace(raise_if_stopped=lambda: None, tick=dormir)
    vidas = vidas_do_time(pid, relogio)
    return None if vidas is None else [{"nome": n, "hp": hp} for n, (hp, _m) in vidas.items()]
