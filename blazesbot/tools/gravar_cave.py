"""GRAVADOR DE CAVE: grava, só lendo, o que o jogador faz numa cave jogada à mão.

Para que serve: aprender uma cave nova (a CWC, 14/12/2026) antes de virar
função do bot. O usuário joga; isto grava o caminho, os mobs, os chefes e o
alvo de cada conta, para a rota e os chefes serem tirados do log depois.

Só LÊ (memória, lista de entidades e o lugar pelo ClientGate). Não manda tecla
nem clique. Roda ELEVADO (o client.exe é admin). Freio: arquivo `PARAR` na
pasta de saída, ou o teto em segundos.

    python -m blazesbot.tools.gravar_cave <pasta> <teto_s> <login> [<login> ...]

Saída, por conta, `<pasta>/<login>.jsonl`, uma linha por evento:
  estado  a cada PASSO: pos, hp, mp, montado, combate, alvo (id, nome, nível, hp, pos)
  lugar   quando cena/área/zona mudam (pelo jogo)
  mob     primeira vez que um mob/NPC aparece: id, nome, nível, pos, hp%
  sumiu   o mob saiu da lista ou chegou a hp 0: última pos e hp%
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from pathlib import Path

from ..bot.watchdog import client_pids
from ..core import lista_de_entidades, lugar_pelo_jogo
from ..core.client_gate import get_gate
from ..core.memory import Memory
from ..core.raiz import raiz_do_bot

PASSO = 0.5          # s entre leituras do estado
PASSO_LENTO = 1.0    # s entre leituras do lugar (gate) e da lista de entidades


class _Freio:
    """O `ctx` mínimo que o ClientGate pede; o freio de verdade é o arquivo PARAR."""

    def raise_if_stopped(self) -> None:
        pass

    def tick(self, segundos: float) -> None:
        time.sleep(segundos)


def _ler(fn):
    try:
        return fn()
    except Exception as exc:  # leitura que falha vira dado, não queda
        return f"erro: {exc}"


def _pid_da_conta(login: str) -> int:
    contas = json.loads((raiz_do_bot() / "data" / "config.json").read_text(encoding="utf-8"))["accounts"]
    nick = next((c.get("last_char_name") for c in contas if c.get("login") == login), None)
    for pid in client_pids():
        m = Memory(pid)
        try:
            if _ler(m.char_name) == nick:
                return pid
        finally:
            m.close()
    raise SystemExit(f"conta '{login}' (nick {nick}) não achada entre os clientes")


class Gravador:
    def __init__(self, login: str, pid: int, pasta: Path) -> None:
        self.login, self.pid, self.m = login, pid, Memory(pid)
        self.arq = (pasta / f"{login}.jsonl").open("a", encoding="utf-8")
        self.lugar: tuple | None = None
        self.mobs: dict[int, lista_de_entidades.Entidade] = {}
        self.vistos: set[int] = set()
        self.ultimo_lento = 0.0

    def _anotar(self, tipo: str, **dados) -> None:
        dados = {"t": round(time.time(), 2), "tipo": tipo, **dados}
        self.arq.write(json.dumps(dados, ensure_ascii=False) + "\n")

    def passo(self) -> None:
        m = self.m
        alvo = _ler(m.alvo_atual)
        if isinstance(alvo, dict):
            alvo = {k: alvo.get(k) for k in ("id", "nome", "nivel", "hp", "max_hp", "pos")}
        self._anotar("estado", pos=_ler(m.position), hp=_ler(m.hp), max_hp=_ler(m.max_hp),
                     mp=_ler(m.mp), montado=_ler(m.is_mounted), combate=_ler(m.in_battle),
                     alvo=alvo)
        if time.time() - self.ultimo_lento >= PASSO_LENTO:
            self.ultimo_lento = time.time()
            self._lugar()
            self._entidades()
        self.arq.flush()

    def _lugar(self) -> None:
        gate, erro = get_gate(self.pid)
        texto, erro = gate.lua_value(lugar_pelo_jogo._EXPRESSAO, ctx=_Freio()) if gate else (None, erro)
        lugar = lugar_pelo_jogo._interpretar(texto)
        local = _ler(self.m.location)
        chave = (lugar[:3] if lugar else erro, local)
        if chave != self.lugar:
            self.lugar = chave
            self._anotar("lugar", lugar=lugar._asdict() if lugar else None, erro=erro,
                         local_memoria=local)

    def _entidades(self) -> None:
        todos = lista_de_entidades.ler(self.m)
        if not self.mobs and not hasattr(self, "_contou"):
            self._contou = True
            self._anotar("entidades", total=len(todos), amostra=[(e.nome, e.jogador, e.dono) for e in todos[:8]])
        vivos = {e.id: e for e in todos if e.mob}
        if not vivos:
            return  # leitura falhou: não declara todo mundo sumido
        for ident, e in vivos.items():
            if ident not in self.vistos:
                self.vistos.add(ident)
                self._anotar("mob", id=ident, nome=e.nome, nivel=e.nivel, pos=[e.x, e.y], hp_pct=e.hp_pct)
        for ident, e in self.mobs.items():
            agora = vivos.get(ident)
            if agora is None or (agora.hp_pct == 0 and e.hp_pct != 0):
                fim = agora or e
                self._anotar("sumiu", id=ident, nome=e.nome, pos=[fim.x, fim.y], hp_pct=fim.hp_pct,
                             morreu=agora is not None)
        self.mobs = {i: e for i, e in vivos.items() if e.hp_pct != 0}

    def fechar(self) -> None:
        self.arq.close()
        self.m.close()


def main(argv: list[str]) -> None:
    pasta, teto, logins = Path(argv[0]), float(argv[1]), argv[2:]
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "gravador.pid").write_text(str(os.getpid()))
    gravadores = [Gravador(login, _pid_da_conta(login), pasta) for login in logins]
    fim = time.time() + teto
    try:
        while time.time() < fim and not (pasta / "PARAR").exists():
            for g in gravadores:
                try:
                    g.passo()
                except Exception:
                    g._anotar("erro", trace=traceback.format_exc())
            time.sleep(PASSO)
    finally:
        for g in gravadores:
            g.fechar()
        (pasta / "gravador.fim").write_text("ok")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BaseException:
        Path(sys.argv[1], "gravador.erro").write_text(traceback.format_exc(), encoding="utf-8")
        raise
