"""Reinício do processo do bot em PONTO SEGURO, sem fechar o jogo (só no DEV).

O USUÁRIO (24/11/2026): *"a ideia é nunca precisar reabrir mesmo em mudança
grande, mas daí você tem que saber comandar para não quebrar o bot enquanto ele
está rodando"*. A troca a quente (`core/recarga_ao_vivo.py`) cobre a mudança
pequena; a grande pede o processo novo, e é este módulo que o faz sozinho:

  1. `pedir(motivo)` arma o pedido. A partir daí as rotinas de cave devolvem o
     controle no próximo ponto seguro -- ENTRE estados, onde o `should_continue`
     já é consultado (`bot/rotina_de_cave.run`), e NUNCA no boss nem no último
     trecho da HH (`RotinaDeCave._pode_reiniciar_agora`) -- e esperam na largada em vez
     de começar de novo. A APP, a fada e a conta ociosa seguem rodando: a APP
     não pode parar, e cortar a macro entre teclas não estraga nada.
  2. Quando nenhuma cave está no meio de um estado (ou o teto vence), sobe o
     relançador (`tools/relancar_o_bot.py`, processo destacado) e este processo
     sai com `os._exit`. O relançador espera o PID morrer -- o mutex de
     instância única só solta aí -- e abre `blazesbot.web_app` de novo, com
     `--iniciar` se o bot estava rodando.
  3. OS CLIENTES DO JOGO NUNCA FECHAM: são filhos deste processo, e o Windows
     não mata filho quando o pai sai (não há Job Object no projeto). É o mesmo
     desfecho do `reabrir` da `live-game-test`, que mata só o Python. O
     relançador confere os PIDs antes e depois.

O que a run em andamento perde e o que não perde: a HH retoma pelo progresso
gravado (`hh/progresso.py`), a BC situa e a contagem de venda está em disco
(`bc/runs_desde_a_venda.py`).
"""
from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable

from .raiz import raiz_do_bot

_log = logging.getLogger("blazes.recarga")

# TETO (não medido, ajustável): de quanto em quanto a espera pelo ponto seguro
# avisa no log. NÃO reinicia mesmo assim: reiniciar com a conta no boss a mata
# (xAther, 28 e 29/11/2026), e o usuário proibiu (29/11/2026).
TETO_DA_ESPERA = 600.0
# O pedido de fora (o `reabrir` da `live-game-test`): cria este arquivo e espera
# o `ARQUIVO_PRONTO`, que sai quando nenhuma cave está fora de ponto seguro. Aí
# quem pediu fecha e reabre o processo; apagar o pedido antes disso desarma.
ARQUIVO_DO_PEDIDO = "data/dev/PEDIR_REINICIO"
ARQUIVO_PRONTO = "data/dev/PONTO_SEGURO_OK"
PASSO_DA_ESPERA = 1.0

_pedido = threading.Event()
_trava = threading.Lock()
_caves_no_meio = 0
_motivo = ""
_bot_rodando: Callable[[], bool] = bool  # bool() é False: sem dono, não inicia


def configurar(bot_rodando: Callable[[], bool]) -> None:
    """Quem sabe se há supervisor vivo (decide o `--iniciar` do relançamento)."""
    global _bot_rodando
    _bot_rodando = bot_rodando


def pendente() -> bool:
    return _pedido.is_set()


def pedir(motivo: str) -> None:
    """Arma o reinício (idempotente: o primeiro motivo fica)."""
    global _motivo
    with _trava:
        if _pedido.is_set():
            return
        _motivo = motivo
        _pedido.set()
    _log.warning("RECARGA AO VIVO: reinício pedido (%s). As caves param no "
                 "próximo ponto seguro; a APP segue.", motivo)
    threading.Thread(target=_coordenar, daemon=True, name="reinicio-seguro").start()


def esperar_na_largada(tick: Callable[[float], None]) -> None:
    """A cave não começa de novo com o reinício armado: espera ele acontecer."""
    while _pedido.is_set():
        tick(PASSO_DA_ESPERA)


def cave_entrou(entrou: bool) -> None:
    """Uma rotina de cave começou (True) ou parou (False) de rodar estados.

    Enquanto alguma roda, não é ponto seguro. Par obrigatório: quem chama com
    True chama com False num `finally`.
    """
    global _caves_no_meio
    with _trava:
        _caves_no_meio += 1 if entrou else -1


def _esperar_o_ponto_seguro() -> None:
    inicio = aviso = time.monotonic()
    while _caves_no_meio > 0:
        time.sleep(PASSO_DA_ESPERA)
        if time.monotonic() - aviso >= TETO_DA_ESPERA:
            aviso = time.monotonic()
            _log.warning("RECARGA AO VIVO: %s cave(s) ainda no boss ou no último "
                         "trecho da HH após %.0fs; sigo esperando.", _caves_no_meio,
                         aviso - inicio)


def _coordenar() -> None:
    _esperar_o_ponto_seguro()
    _relancar()


def pedido_de_fora() -> None:
    """Uma olhada no `ARQUIVO_DO_PEDIDO` (chamada pelo vigia da recarga)."""
    pedido = raiz_do_bot() / ARQUIVO_DO_PEDIDO
    if not pedido.exists() or _pedido.is_set():
        return
    _pedido.set()
    _log.warning("RECARGA AO VIVO: reabertura pedida de fora. As caves param no "
                 "próximo ponto seguro (fora do boss); a APP segue.")
    threading.Thread(target=_segurar_ate_reabrir, args=(pedido,), daemon=True,
                     name="reinicio-de-fora").start()


def _segurar_ate_reabrir(pedido) -> None:
    pronto = raiz_do_bot() / ARQUIVO_PRONTO
    _esperar_o_ponto_seguro()
    pronto.write_text("ok", encoding="utf-8")
    _log.warning("RECARGA AO VIVO: ponto seguro alcançado; pode reabrir.")
    while pedido.exists():       # quem pediu fecha este processo
        time.sleep(PASSO_DA_ESPERA)
    pronto.unlink(missing_ok=True)
    _pedido.clear()              # desistiu: as caves voltam a rodar
    _log.warning("RECARGA AO VIVO: pedido de fora retirado; as caves seguem.")


def _relancar() -> None:
    try:
        rodando = bool(_bot_rodando())
    except Exception:  # na dúvida, liga: a APP não pode ficar parada
        rodando = True
    comando = [sys.executable, "-m", "blazesbot.tools.relancar_o_bot", str(os.getpid())]
    if rodando:
        comando.append("--iniciar")
    _log.warning("RECARGA AO VIVO: reiniciando o processo do bot agora (%s; "
                 "iniciar=%s). Os clientes do jogo continuam abertos.", _motivo, rodando)
    try:
        subprocess.Popen(comando, cwd=raiz_do_bot(), close_fds=True,
                         creationflags=subprocess.DETACHED_PROCESS
                         | subprocess.CREATE_NEW_PROCESS_GROUP)
    except OSError as erro:
        _log.error("RECARGA AO VIVO: o relançador não subiu (%s); o bot segue "
                   "com o código antigo. Reabra à mão.", erro)
        with _trava:
            _pedido.clear()
        return
    logging.shutdown()
    os._exit(0)


__all__ = ["ARQUIVO_DO_PEDIDO", "ARQUIVO_PRONTO", "PASSO_DA_ESPERA", "TETO_DA_ESPERA",
           "cave_entrou", "configurar", "esperar_na_largada", "pedido_de_fora",
           "pedir", "pendente"]
