"""Espera o processo antigo do bot sair e abre o bot de novo (só no DEV).

Quem chama: `core/reinicio_seguro._relancar`, num processo destacado, logo antes
de o processo antigo sair. Uso: `python -m blazesbot.tools.relancar_o_bot <pid>
[--iniciar]`.

NUNCA FECHA O JOGO: só espera. Confere os `client.exe` antes e depois e anota em
`logs/dev/relancar.txt` -- a mesma prova do `reabrir` da `live-game-test`.
"""
from __future__ import annotations

import subprocess
import sys
import time

import psutil

from ..core.clientes_abertos import client_pids
from ..core.raiz import raiz_do_bot

TETO_DA_SAIDA = 60.0  # o processo antigo sai com `os._exit`: é instantâneo


def _clientes() -> set[int]:
    """Só para a prova no registro: falhar aqui não pode impedir a reabertura."""
    try:
        return client_pids()
    except OSError:
        return set()


def main(argv: list[str]) -> int:
    pid, iniciar = int(argv[0]), "--iniciar" in argv
    raiz = raiz_do_bot()
    registro = raiz / "logs" / "dev" / "relancar.txt"
    registro.parent.mkdir(parents=True, exist_ok=True)

    def anotar(texto: str) -> None:
        with open(registro, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {texto}\n")

    antes = _clientes()
    try:
        psutil.Process(pid).wait(timeout=TETO_DA_SAIDA)
    except psutil.NoSuchProcess:
        pass
    except psutil.TimeoutExpired:
        anotar(f"o PID {pid} não saiu em {TETO_DA_SAIDA:.0f}s; NÃO reabri (dois "
               "bots disputariam as contas)")
        return 1
    sumiram = antes - _clientes()
    novo = subprocess.Popen(
        [sys.executable, "-m", "blazesbot.web_app"] + (["--iniciar"] if iniciar else []),
        cwd=raiz, creationflags=subprocess.CREATE_NEW_CONSOLE)
    anotar(f"PID {pid} saiu; bot reaberto (PID {novo.pid}, iniciar={iniciar}); "
           f"clientes antes={sorted(antes)} sumiram={sorted(sumiram) or 'nenhum'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
