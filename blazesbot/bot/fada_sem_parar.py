"""A CURA CONTÍNUA da Fada: Cure Spell em quem pede, sem ninguém parar de atacar.

Decisão do usuário em 25/11/2026. Com a flag do LÍDER ligada
(`app.cura_sem_parar`), quem fica abaixo do "pedir cura" publica o pedido e
SEGUE NA MACRO (`supervisor.cura_sem_parar`). A Fada responde com a Cure Spell:
instantânea, CD de 1,5 s, cura por 10 s, e o recast reinicia os 10 s (regra do
jogo, `docs/REGRAS-DO-JOGO.md`). Por isso ela não insiste em ninguém: lança,
passa à próxima da fila e só volta à mesma pessoa aos 8 s, quando o efeito já
rendeu quase tudo e o recast só renova os 10 s (usuário, 25/11/2026).

O RESTO DA FADA NÃO MUDA. Em batalha ela se defende (`_me_defender`), a
auto-cura, os mortos e o descanso são os de sempre, e quem está CRÍTICO recebe a
Healing Spell (`FadaDoTime._curar`) como hoje -- a vítima é que não para.

Sem a flag ou sem a tecla `cure_spell`, `curar` é exatamente o `_curar` antigo.
"""

from __future__ import annotations

import time
from collections.abc import Callable

# Fatos da skill no jogo (tooltip da Cure Spell, 25/11/2026), não medição do bot.
RECARGA_DA_CURE_SPELL = 1.5
# O efeito dura 10 s; relançar aos 8 s renova antes de acabar (usuário).
SEGUNDOS_PARA_RELANCAR_A_CURE_SPELL = 8.0


class CuraSemParar:
    """O estado da cura contínua de UMA Fada: a flag, a tecla e quem já tem o efeito."""

    def __init__(self, ligado: Callable[[], bool], apertar: Callable[[], None]) -> None:
        self.ligado = ligado
        self.apertar = apertar
        self.ultima: dict[str, float] = {}   # login -> quando recebeu a Cure Spell


def _modo(fada) -> CuraSemParar | None:
    modo = getattr(fada, "sem_parar", None)
    return modo if modo is not None and modo.ligado() else None


def _com_efeito(modo: CuraSemParar, login: str) -> bool:
    quando = modo.ultima.get(login.strip().lower())
    return quando is not None and time.monotonic() - quando < SEGUNDOS_PARA_RELANCAR_A_CURE_SPELL


def fila(fada, fila_de_cura: list[str]) -> list[str]:
    """A fila sem quem ainda está sob a Cure Spell. Crítico nunca sai: vai de Healing Spell."""
    modo = _modo(fada)
    if modo is None:
        return fila_de_cura
    return [x for x in fila_de_cura if fada._ha_critico([x]) or not _com_efeito(modo, x)]


def curar(fada, login_vitima: str, nick: str) -> bool:
    """Cura quem já está selecionado. `False` = é para parar."""
    modo = _modo(fada)
    if modo is None or fada._ha_critico([login_vitima]):
        return fada._curar(login_vitima, nick)
    fada.log.info("FADA: Cure Spell em %s (cura contínua).", nick)
    modo.apertar()
    modo.ultima[login_vitima.strip().lower()] = time.monotonic()
    fada.curas += 1
    return fada._dormir(RECARGA_DA_CURE_SPELL)
