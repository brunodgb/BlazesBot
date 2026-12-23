"""A FAXINA DE PETS: uma thread que mantém a coleta de pé e limpa o que passou.

Ver `core/coleta_de_pets.py` para o defeito e a correção. Aqui fica só o
QUANDO, para todas as contas, a cada `CADENCIA_DA_FAXINA` segundos:

  1. Fix 1 ligado e o cliente sem a coleta (um cliente aberto antes desta
     versão, ou o patch foi reaplicado) -> instala.
  2. A árvore de entidades passou de `LIMITE_DE_ENTIDADES` -> limpeza RADICAL:
     sai todo pet de terceiro e toda cópia do próprio, menos o atual.
     Pedido do usuário (25/10/2026): *"para casos extremos como os de mais de
     2000/3000 entidades eu preciso que seja mais radical"*.

POR QUE NÃO NO SENTINELA (`bot/sentinela.py`): ele é proibido de ler memória do
jogo e precisa voltar em segundos para perceber queda; a limpeza espera
quadros do cliente. Thread própria, com handle próprio aberto e fechado a cada
conferência -- nada compartilhado com a thread do bot.
"""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass

from ..core import coleta_de_pets
from ..core.memory import Memory, MemoryError_

log = logging.getLogger("blazes.faxina_de_pets")

FAXINA_ATIVADA = True

# Uma volta a cada 5 min. O vazamento medido sem a coleta foi de ~50
# entidades/h por cliente (24-25/10/2026); 5 min é folga de sobra.
CADENCIA_DA_FAXINA = 300.0

# Acima disto, limpeza radical. Medido 25/10/2026: depois de limpar, Stone
# lotado fica em 165-275 e o spot do APP em 12-26; o caso extremo era 4800.
LIMITE_DE_ENTIDADES = 1000


@dataclass
class _Conta:
    login: str
    fonte: Callable[[], tuple[int | None, int | None]]
    em_sessao: Callable[[], bool]
    fix_1: Callable[[], bool]


class Faxina:
    def __init__(self) -> None:
        self._contas: dict[str, _Conta] = {}
        self._cadeado = threading.Lock()
        self._parar = threading.Event()
        self._thread: threading.Thread | None = None

    def vigiar(self, login: str, fonte, em_sessao, fix_1) -> None:
        """Põe a conta na faxina. Idempotente; a fonte é função (pid troca)."""
        with self._cadeado:
            self._contas[login] = _Conta(login, fonte, em_sessao, fix_1)
            if self._thread is None or not self._thread.is_alive():
                self._parar = threading.Event()
                self._thread = threading.Thread(
                    target=self._rodar, args=(self._parar,),
                    name="faxina-de-pets", daemon=True)
                self._thread.start()

    def esquecer(self, login: str) -> None:
        with self._cadeado:
            self._contas.pop(login, None)
            if not self._contas:
                self._parar.set()
                self._thread = None

    def _rodar(self, parar: threading.Event) -> None:
        while not parar.wait(CADENCIA_DA_FAXINA):
            with self._cadeado:
                contas = list(self._contas.values())
            for conta in contas:
                # Esquecida no meio da volta (a limpeza leva minutos): pula.
                with self._cadeado:
                    if parar.is_set() or self._contas.get(conta.login) is not conta:
                        continue
                try:
                    self._conferir(conta)
                except Exception:
                    log.exception("Faxina de pets falhou em %s", conta.login)

    def _conferir(self, conta: _Conta) -> None:
        pid, _ = conta.fonte()
        if not FAXINA_ATIVADA or not pid or not conta.em_sessao():
            return
        if conta.fix_1():
            r = coleta_de_pets.instalar(pid, log)
            if r.instalou or not r.ok:
                (log.info if r.ok else log.warning)(
                    "COLETA DE PETS (%s): %s", conta.login, r)
        try:
            memoria = Memory(pid)
        except MemoryError_:
            return   # cliente fechou entre a fonte e a abertura: o sentinela cuida
        try:
            entidades = coleta_de_pets.tamanho_da_arvore(memoria)
        finally:
            memoria.close()
        if entidades is None or entidades <= LIMITE_DE_ENTIDADES:
            return
        r = coleta_de_pets.limpar(pid, log)
        (log.info if r.ok else log.warning)(
            "LIMPEZA DE PETS (%s): %d entidades > %d -> %s",
            conta.login, entidades, LIMITE_DE_ENTIDADES, r)


# Uma faxina por processo, como o `sentinela.SENTINELA`.
FAXINA = Faxina()
vigiar = FAXINA.vigiar
esquecer = FAXINA.esquecer
