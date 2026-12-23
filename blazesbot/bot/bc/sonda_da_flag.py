"""SONDA do que segura a flag de combate depois do boss morto -- só LOG.

Medido (auditoria 01/11/2026, 481 runs): do "BOSS MORTO" até a flag de combate
cair passam ~9,9 s em 82% das runs e ~1,9 s em 18% (bimodal), fora os 2,5 s de
confirmação: ~12,4 s fixos por run, e ninguém sabe o que segura a flag. Esta
sonda amostra, durante essa espera, só o que o bot JÁ sabe ler da memória, e
fecha com UMA linha INFO. Não decide nada e não manda tecla.
"""

from __future__ import annotations

import time

from ...core import vizinhanca

# Interruptor: desligar apaga a sonda inteira (nenhuma leitura extra).
SONDAR_A_FLAG_DO_BOSS_MORTO = True
# PASSO: ~4 Hz para flag/alvo/HP/MP/pet (leituras baratas).
PASSO_DA_SONDA = 0.25
# PASSO: a varredura de entidades custa dezenas de leituras; 1 Hz basta para
# dizer se há mob vivo perto (ponytail: não medido, ajuste pelo custo no log).
PASSO_DA_VARREDURA = 1.0


def _ler(f, padrao=None):
    try:
        return f()
    except Exception:
        return padrao


class SondaDaFlag:
    """Uma por luta de boss; `amostrar()` a cada golpe, `fechar()` no fim."""

    def __init__(self, ctx, inicio: float) -> None:
        self.ctx, self.inicio = ctx, inicio
        self.proxima = self.proxima_varredura = 0.0
        self.vida0: float | None = None
        self.vida_min: float | None = None
        self.vida_ant: float | None = None
        self.dano = False
        self.alvos: dict[int, str] = {}
        self.max_mobs, self.perto = 0, None
        self.ant: dict | None = None
        self.queda: float | None = None
        self.na_queda = ""
        self.pet = None
        self.amostras = 0
        self.dita = False

    def _ler_tudo(self, agora: float) -> dict:
        mem = self.ctx.memory
        alvo = _ler(mem.alvo_atual) or {}
        s = {"flag": _ler(mem.in_battle), "alvo": alvo.get("id") or 0,
             "alvo_hp": alvo.get("hp"), "vida": _ler(mem.vida_pct),
             "mana": _ler(mem.mana_pct), "pet": _ler(mem.pet_active)}
        if alvo.get("id"):
            self.alvos[alvo["id"]] = (f"{alvo.get('nome')!r} nv{alvo.get('nivel')} "
                                      f"hp {alvo.get('hp')}")
        if agora >= self.proxima_varredura:
            self.proxima_varredura = agora + PASSO_DA_VARREDURA
            s["mobs"], s["dist"] = vizinhanca.contar(mem)
            self.max_mobs = max(self.max_mobs, s["mobs"])
            if s["dist"] is not None:
                self.perto = s["dist"] if self.perto is None else min(self.perto, s["dist"])
        elif self.ant:
            s["mobs"], s["dist"] = self.ant.get("mobs"), self.ant.get("dist")
        return s

    def amostrar(self) -> None:
        agora = time.monotonic()
        if self.dita or agora < self.proxima:
            return
        self.proxima = agora + PASSO_DA_SONDA
        s = self._ler_tudo(agora)
        self.amostras += 1
        self.pet = s["pet"]
        vida = s["vida"]
        if vida is not None:
            self.vida0 = vida if self.vida0 is None else self.vida0
            self.vida_min = vida if self.vida_min is None else min(self.vida_min, vida)
            if self.vida_ant is not None and vida < self.vida_ant - 0.5:
                self.dano = True
            self.vida_ant = vida
        self.ctx.log.debug(
            "SONDA +%.2fs flag=%s alvo=#%s(hp %s) vida=%s mana=%s pet=%s mobs=%s@%s",
            agora - self.inicio, s["flag"], s["alvo"], s["alvo_hp"], vida,
            s["mana"], s["pet"], s.get("mobs"), s.get("dist"))
        if s["flag"] is False and self.queda is None:
            self.queda = agora - self.inicio
            self.na_queda = self._mudou(self.ant, s)
            self._dizer()
        self.ant = s

    @staticmethod
    def _mudou(antes: dict | None, agora: dict) -> str:
        if not antes:
            return "sem amostra anterior"
        dif = [f"{k} {antes.get(k)}->{agora.get(k)}"
               for k in ("alvo", "alvo_hp", "mobs", "pet")
               if antes.get(k) != agora.get(k)]
        for k in ("vida", "mana"):
            a, b = antes.get(k), agora.get(k)
            if a is not None and b is not None and abs(a - b) >= 0.5:
                dif.append(f"{k} {a:.0f}->{b:.0f}")
        return ", ".join(dif) or "nada mudou"

    def fechar(self) -> None:
        """A luta acabou sem a sonda ter visto a flag cair? Diz isso, uma vez."""
        self._dizer()

    def _dizer(self) -> None:
        if self.dita:
            return
        self.dita = True
        queda = ("a flag NÃO caiu na janela da sonda" if self.queda is None
                 else f"flag caiu {self.queda:.2f}s depois do boss morto")
        dano = ("sem leitura de vida" if self.vida0 is None else
                f"{'HP CAIU' if self.dano else 'sem dano'} "
                f"({self.vida0:.0f}%->{self.vida_min:.0f}% mín)")
        alvos = "; ".join(f"#{i} {d}" for i, d in self.alvos.items()) or "nenhum"
        mobs = (f"até {self.max_mobs} mob(s) vivo(s) a <={vizinhanca.RAIO}"
                + (f", mais perto {self.perto:.0f}" if self.perto is not None else ""))
        self.ctx.log.info(
            "SONDA DA FLAG: %s | %s | alvos vistos: %s | %s | pet=%s | "
            "ao cair: %s | %s amostras",
            queda, dano, alvos, mobs, self.pet, self.na_queda or "-",
            self.amostras)
