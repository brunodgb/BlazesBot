"""PAUSA DE TESTE: pausa UMA conta por um arquivo, sem a interface.

=========================================================================
PARA QUE SERVE
=========================================================================

O teste ao vivo feito pela IA (skill `live-game-test`) precisa tirar o bot de
cima de UMA conta enquanto manda as próprias teclas -- e a IA não alcança o
botão Pausar da janela, que além disso é GLOBAL (pausa todas as contas). Este
módulo é o canal: um arquivo `data/pausa_de_teste/<login>` cujo conteúdo é o
instante (epoch, segundos) até quando a pausa vale.

ARRENDAMENTO, NÃO INTERRUPTOR. A pausa vence sozinha: um teste que morreu no
meio não deixa a conta parada para sempre. Quem testa renova o prazo enquanto
trabalha e apaga o arquivo ao terminar. Prazo acima de `PRAZO_MAXIMO` é cortado
nele -- um número absurdo escrito à mão não vira pausa eterna.

NUNCA DESFAZ A PAUSA DO USUÁRIO. O supervisor combina as duas por OU
(`PausaDaConta`): apagar o arquivo só solta o que o arquivo prendeu.

Dependência cruzada: usado por `bot/supervisor.py` (a leitura) e pelo script
da skill `.claude/skills/live-game-test/scripts/sonda.py` (a escrita).
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from .raiz import raiz_do_bot

# Teto do arrendamento, em segundos. Não é medição de jogo: é o limite de quanto
# um teste esquecido pode segurar uma conta parada.
PRAZO_MAXIMO = 600.0


def arquivo_da_pausa(login: str) -> Path:
    return raiz_do_bot() / "data" / "pausa_de_teste" / login


def pausada(login: str) -> bool:
    """`True` enquanto o arrendamento daquela conta não venceu. Nunca levanta."""
    try:
        ate = float(arquivo_da_pausa(login).read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return False
    agora = time.time()
    return agora < min(ate, agora + PRAZO_MAXIMO)


def pausar(login: str, segundos: float) -> None:
    caminho = arquivo_da_pausa(login)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    # ATÔMICO: `write_text` trunca antes de escrever, e uma leitura nesse
    # instante via vazio = "não pausada" -- a conta soltaria uma tecla no meio
    # do teste ao RENOVAR o prazo. Escreve ao lado e troca de uma vez.
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(f"{time.time() + min(segundos, PRAZO_MAXIMO):.1f}",
                          encoding="ascii")
    os.replace(temporario, caminho)


def soltar(login: str) -> None:
    arquivo_da_pausa(login).unlink(missing_ok=True)


class PausaDaConta:
    """A pausa global (botão da interface) OU a pausa de teste desta conta.

    Imita só `is_set()`, que é tudo o que o supervisor e o `BotContext`
    perguntam à pausa.
    """

    def __init__(self, global_: threading.Event, login: str) -> None:
        self._global = global_
        self._login = login

    def is_set(self) -> bool:
        return self._global.is_set() or pausada(self._login)


if __name__ == "__main__":
    _login = "__autoteste__"
    soltar(_login)
    assert not pausada(_login)
    pausar(_login, 5)
    assert pausada(_login)
    assert PausaDaConta(threading.Event(), _login).is_set()
    arquivo_da_pausa(_login).write_text(f"{time.time() - 1}", encoding="ascii")
    assert not pausada(_login), "prazo vencido tem de soltar"
    arquivo_da_pausa(_login).write_text("lixo", encoding="ascii")
    assert not pausada(_login)
    soltar(_login)
    print("ok")
