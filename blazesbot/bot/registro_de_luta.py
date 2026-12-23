"""Uma luta com a barra na página 1 e uma linha de log no começo e outra no fim.

Pedido do usuário (24/11/2026), depois do log do Bob em que a Assassin só deu
ataque básico no Hollow e a fada não curou no chefe: o log não dizia que tecla
saiu, em que página estava a barra, quanto de vida o time perdeu nem a que
distância a fada ficou.

- **Página 1 antes de lutar** (`hotbar.garantir_pagina_1`, `forcar=True`), como o
  BC faz antes de toda luta (`bot/combate.py`, `_descer_para_lutar`).
- **Teclas**: as que o jogo de fato recebeu, contadas por `Input.ao_apertar`
  (tecla recusada pela trava da janela não conta).
- **Time**: uma amostra por segundo, numa thread que só lê memória: a minha
  vida e, de cada companheiro, a vida e a distância pela lista de entidades.
  Companheiro fora da lista é "não visto" (não dá para clicar nem curar).

Mora em `bot/` e não no Hollow porque não sabe de ecossistema nenhum (só `core/`
e `bot/hotbar`); hoje só o Hollow usa (`hollow/fluxo.CombateHollowRegistrado`).
Só observa: nenhuma decisão do combate passa por aqui.
"""
from __future__ import annotations

import threading
import time
from collections import Counter
from contextlib import contextmanager

from ..core.lista_de_entidades import jogadores
from ..core.rota import distancia
from .hotbar import garantir_pagina_1

# Cadência da amostra do time. Só de log: não muda nada no jogo.
PASSO_DA_AMOSTRA = 1.0


class _Amostras:
    """Mínimos e máximos do time durante uma luta."""

    def __init__(self) -> None:
        self.minha_vida: float | None = None
        self.vida: dict[str, int] = {}
        self.dist: dict[str, tuple[int, int]] = {}
        self.nao_visto: Counter[str] = Counter()
        self.total = 0

    def amostrar(self, ctx) -> None:
        memoria = ctx.memory
        self.total += 1
        vida = memoria.vida_pct()
        if vida is not None:
            self.minha_vida = vida if self.minha_vida is None else min(self.minha_vida, vida)
        eu = memoria.position()
        vistos = jogadores(memoria)
        for nome in memoria.companheiros_de_time(ctx.char_name) or []:
            outro = vistos.get(nome.lower())
            if outro is None:
                self.nao_visto[nome] += 1
                continue
            if outro.hp_pct is not None:
                self.vida[nome] = min(self.vida.get(nome, 100), outro.hp_pct)
            if eu is not None:
                d = int(distancia((outro.x, outro.y), eu))
                menor, maior = self.dist.get(nome, (d, d))
                self.dist[nome] = (min(menor, d), max(maior, d))

    def _membro(self, nome: str) -> str:
        menor, maior = self.dist.get(nome, ("?", "?"))
        return (f"{nome}: vida min {self.vida.get(nome, '?')}%, dist {menor}-{maior} u, "
                f"não visto {self.nao_visto[nome]}/{self.total}")

    def resumo(self) -> str:
        nomes = sorted({*self.vida, *self.dist, *self.nao_visto})
        membros = ", ".join(self._membro(n) for n in nomes) or "nenhum"
        return f"minha vida min {self.minha_vida}% | time: {membros}"


@contextmanager
def luta_registrada(ctx, rotulo: str, detalhes: str):
    """Página 1, a linha de começo (`detalhes`: teclas e classe) e a de fim."""
    garantir_pagina_1(ctx, f"luta: {rotulo}", forcar=True)
    ctx.log.info("LUTA [%s] começou | %s", rotulo, detalhes)
    apertadas: Counter[str] = Counter()
    amostras = _Amostras()
    anterior = ctx.input.ao_apertar

    def ao_apertar(nome: str) -> None:
        apertadas[nome] += 1
        if anterior is not None:
            anterior(nome)

    parar = threading.Event()

    def amostrar() -> None:
        while not parar.wait(PASSO_DA_AMOSTRA):
            try:
                amostras.amostrar(ctx)
            except Exception:   # leitura de memória: amostra perdida, luta segue
                pass

    ctx.input.ao_apertar = ao_apertar
    threading.Thread(target=amostrar, name=f"luta-{rotulo}", daemon=True).start()
    inicio = time.monotonic()
    try:
        yield
    finally:
        parar.set()
        ctx.input.ao_apertar = anterior
        ctx.log.info("LUTA [%s] acabou em %.0fs | teclas %s | %s", rotulo,
                     time.monotonic() - inicio, dict(apertadas) or "nenhuma",
                     amostras.resumo())


__all__ = ["luta_registrada"]
