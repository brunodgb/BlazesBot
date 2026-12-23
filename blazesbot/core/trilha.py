"""A TRILHA -- cada coordenada que o personagem pisa num trajeto de rota de cave.

Pedido do usuário (31/10/2026): *"cada coordenada, cada X e Y que altera, que é
passada dentro da cave, salve isso em um json a parte ... para poder tomar
decisões de melhorias do caminho em fatos reais"*.

POR QUE UMA THREAD, E NÃO O LAÇO DA NAVEGAÇÃO
---------------------------------------------
O laço de `Navigator.follow_path` lê a posição só quando PRECISA (até
`POLL_MOVIMENTO` = 0,6 s entre leituras). Uma parada de meio segundo cabe
inteira entre duas leituras e some do log -- foi exatamente o que impediu provar
a parada do waypoint em 31/10/2026 só com o log de dev. Aqui uma thread lê a
memória a cada `PASSO_DA_AMOSTRA` e grava SÓ quando a coordenada muda: o
intervalo entre duas linhas `p` é o tempo parado, sem depender do laço.

O QUE SAI (`logs/trilha/AAAA-MM-DD.jsonl`, uma linha por registro, `t` em
segundos desde o início do trajeto):

    {"k":"ini", "id", "conta", "fase", "id_run", "ts", "mapa", "tol", "tols", "de", "rota":[[x,y],...]}
    {"k":"p",   "id", "t", "x", "y"}                 -- a coordenada MUDOU
    {"k":"ev",  "id", "t", "e":"clique"|"skill"|..., ...dados}
    {"k":"ev",  "id", "t", "e":"batalha", "v":true|false}  -- a flag de combate MUDOU
    {"k":"buraco", "id", "t", "dur"}                 -- o amostrador ficou sem rodar
    {"k":"fim", "id", "t", "ok"}                    -- ok=False: saiu por exceção

`id` amarra as linhas de um trajeto (várias contas escrevem no mesmo arquivo).
Quem lê é `blazesbot.tools.analisar_trilha` (relatório e `--ao-vivo`).

SÓ MEDE: nunca levanta, nunca manda nada ao jogo, nunca decide. Ler a posição de
outra thread é seguro pelo mesmo motivo do `core/pet.py`: `Memory.position` é
leitura de ponteiro sem estado guardado. `core/`: não sabe de ecossistema --
quem liga é o mapa da cave (`GRAVAR_TRILHA` no `mapa_bc` e no `mapa_hh`).
"""
from __future__ import annotations

import json
import queue
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from . import logmodo

# INTERRUPTOR -- `False` desliga a gravação inteira (nenhuma thread, nenhum arquivo).
GRAVAR_TRILHA = True

# 20 Hz. A leitura custa ~1 ms (`Navigator.position`, latência medida: mediana
# 0,93 ms, máx 3,5 ms) e a montaria com a skill anda até 15 u/s: 0,75 u entre
# amostras, abaixo da unidade inteira que a memória devolve.
PASSO_DA_AMOSTRA = 0.05

PASTA = Path("logs") / "trilha"

# Uma volta do amostrador mais longa que isto vira linha `buraco`: a thread
# ficou sem rodar (processo ocupado) -- e aí a trilha não viu o que houve.
BURACO_DO_AMOSTRADOR = 0.2

_ATIVAS: dict[str, _Gravacao] = {}
_TRAVA = threading.Lock()

# NENHUM I/O NA THREAD DO BOT NEM NO AMOSTRADOR (31/10/2026). Na 1ª versão cada
# linha era escrita e `flush`ada dentro de uma trava: 545 "paradas" da primeira
# noite eram o amostrador preso no disco (o personagem andava 7-11 u no buraco),
# e o evento de clique, que roda no laço da navegação, disputava a mesma trava.
# Agora quem lê só enfileira; uma thread escritora grava em lote.
_FILA: queue.SimpleQueue = queue.SimpleQueue()
_ESCRITORA: list[threading.Thread] = []


def _escrever_para_sempre() -> None:
    while True:
        lote = [_FILA.get()]
        while True:
            try:
                lote.append(_FILA.get_nowait())
            except queue.Empty:
                break
        try:
            PASTA.mkdir(parents=True, exist_ok=True)
            with open(PASTA / f"{time.strftime('%Y-%m-%d')}.jsonl", "a",
                      encoding="utf-8") as f:
                f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lote))
        except Exception:
            pass


class _Gravacao:
    def __init__(self, conta: str, memoria) -> None:
        self.id = uuid.uuid4().hex[:8]
        self.conta = conta
        self.memoria = memoria
        self.inicio = time.monotonic()
        self.parar = threading.Event()
        with _TRAVA:
            if not _ESCRITORA:
                _ESCRITORA.append(threading.Thread(target=_escrever_para_sempre,
                                                   daemon=True, name="trilha-escrita"))
                _ESCRITORA[0].start()

    def gravar(self, registro: dict, quando: float | None = None) -> None:
        t = (time.monotonic() if quando is None else quando) - self.inicio
        _FILA.put({"id": self.id, "t": round(t, 3), **registro})

    def amostrar(self) -> None:
        anterior, batalha, volta = None, None, time.monotonic()
        while not self.parar.is_set():
            lido_em = time.monotonic()
            if lido_em - volta > BURACO_DO_AMOSTRADOR:
                self.gravar({"k": "buraco", "dur": round(lido_em - volta, 3)}, volta)
            volta = lido_em
            try:
                pos = self.memoria.position()
            except Exception:
                pos = None
            if pos is not None and pos != anterior:
                anterior = pos
                self.gravar({"k": "p", "x": pos[0], "y": pos[1]}, lido_em)
            try:
                flag = self.memoria.in_battle()
            except Exception:
                flag = None
            if flag is not None and flag != batalha:
                batalha = flag
                self.gravar({"k": "ev", "e": "batalha", "v": flag}, lido_em)
            self.parar.wait(PASSO_DA_AMOSTRA)

    def fechar(self, ok: bool) -> None:
        self.parar.set()
        self.gravar({"k": "fim", "ok": ok})


@contextmanager
def gravando(ctx, mapa, rota, comecar_em: int = 0, apertada: int | None = None,
             tol: int | None = None):
    """Grava a trilha do bloco `with`, se o `mapa` da cave pedir (`GRAVAR_TRILHA`).

    `rota` são os waypoints (com `.x`/`.y`); `comecar_em`, o índice de partida;
    `apertada`, a tolerância das áreas apertadas -- com ela a trilha grava a
    tolerância de CADA waypoint, a mesma que a navegação usa (`tols`); `tol`,
    a base que ela usou (no A/B de tolerância não é a constante do mapa).
    O trajeto segue igual com ou sem gravação.
    """
    conta = getattr(ctx, "account_login", None) or "?"
    gravacao = None
    if GRAVAR_TRILHA and getattr(mapa, "GRAVAR_TRILHA", False):
        try:
            gravacao = _Gravacao(conta, ctx.memory)
            contexto = logmodo.contexto_atual()
            gravacao.gravar({
                "k": "ini", "conta": conta, "fase": contexto.get("fase"),
                "id_run": contexto.get("id_run"),
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                "mapa": getattr(mapa, "__name__", "?").rsplit(".", 1)[-1],
                "tol": tol if tol is not None else getattr(mapa, "TOLERANCIA_DA_ROTA", None),
                "tols": _tolerancias(mapa, rota, apertada, tol),
                "de": comecar_em, "rota": [[w.x, w.y] for w in rota],
            })
            threading.Thread(target=gravacao.amostrar, daemon=True,
                             name=f"trilha-{conta}").start()
            with _TRAVA:
                _ATIVAS[conta] = gravacao
        except Exception:
            gravacao = None
    ok = False
    try:
        yield
        ok = True
    finally:
        if gravacao is not None:
            with _TRAVA:
                _ATIVAS.pop(conta, None)
            try:
                gravacao.fechar(ok)
            except Exception:
                pass


def _tolerancias(mapa, rota, apertada: int | None,
                 tol: int | None = None) -> list[int] | None:
    base = tol if tol is not None else getattr(mapa, "TOLERANCIA_DA_ROTA", None)
    if base is None or apertada is None or not hasattr(mapa, "tolerancia_do_waypoint"):
        return None
    return [mapa.tolerancia_do_waypoint(w, base, apertada) for w in rota]


def evento(ctx, nome: str, **dados) -> None:
    """Marca um evento do laço na trilha ativa da conta. Sem trilha, não faz nada."""
    gravacao = _ATIVAS.get(getattr(ctx, "account_login", None) or "?")
    if gravacao is None:
        return
    try:
        gravacao.gravar({"k": "ev", "e": nome, **dados})
    except Exception:
        pass


__all__ = ["GRAVAR_TRILHA", "PASSO_DA_AMOSTRA", "evento", "gravando"]
