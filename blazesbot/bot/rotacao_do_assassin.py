"""A volta de ataque do Assassin no Hollow: o ataque forte no buff, com saída quando a tecla não sai.

A passiva do Assassin (jogador +0x3E4, 0 a 9) conta as skills: a 3ª, a 6ª e a 9ª saem com
+50%, +75% e +100% de dano (`docs/REGRAS-DO-JOGO.md`). Com ela em 2, 5 ou 8, a próxima skill
é a do buff, e vai a casa 2 da lista (ataque forte); fora disso vai a casa 1 (ataque fraco),
e o forte fica por último, guardado para o buff.

A PROVA DE QUE A SKILL SAIU É A PASSIVA ANDAR. Tecla cadastrada errada, que não é skill, ou
skill em recarga não mexe nela -- e a vez passa para a próxima tecla da lista. Sem isso, o
porte do FaustoBot prendeu o Assassin do Bob no Z com a passiva parada em "buff" (Z 242x,
3 51x, só ataque básico; `docs/decisoes/hollow.md`, 25/11/2026).

Sem alvo vivo nenhuma skill sai, então ali só se aperta a primeira tecla, sem esperar a
passiva -- senão cada volta pagaria o teto de todas as teclas.
"""
from __future__ import annotations

import time

from ..core.leituras_de_classe import PASSIVAS_DE_GASTAR, passiva_do_assassin

# TETO, NÃO MEDIDO: sai no instante em que a passiva muda. Medir pelo log do Bob/conta01.
TETO_DA_PASSIVA_ANDAR = 0.4
PASSO_DA_PASSIVA = 0.05


def ordem_das_teclas(ataques: list[str], buff: bool) -> list[str]:
    """As teclas a tentar, na ordem, sem vazias nem repetidas."""
    casas = [(t or "").strip() for t in ataques] + ["", ""]
    fraco, forte, resto = casas[0], casas[1], casas[2:]
    ordem = [forte, fraco, *resto] if buff else [fraco, *resto, forte]
    return list(dict.fromkeys(t for t in ordem if t))


class RotacaoDoAssassin:
    """Uma por `CombateHollow`; lembra as teclas já avisadas para não encher o log."""

    def __init__(self, combate) -> None:
        self.combate = combate
        self._avisadas: set[str] = set()

    def volta(self, ataques: list[str]) -> bool:
        """Aperta até uma skill sair. False = sem leitura da passiva (vale a lista comum)."""
        combate = self.combate
        antes = passiva_do_assassin(combate.ctx.memory)
        if antes is None:
            return False
        teclas = ordem_das_teclas(ataques, antes in PASSIVAS_DE_GASTAR)
        if not teclas:
            return True
        if combate.hp_do_alvo() <= 0:
            combate._apertar(teclas[0], PASSO_DA_PASSIVA)
            return True
        for tecla in teclas:
            combate._apertar(tecla, 0)
            if self._passiva_andou(antes):
                return True
            if tecla not in self._avisadas:
                self._avisadas.add(tecla)
                combate.ctx.log.info(
                    "Assassin: a tecla '%s' não fez a passiva andar (passiva %s); "
                    "tentando a próxima da lista.", tecla, antes)
        return True

    def _passiva_andou(self, antes: int) -> bool:
        ctx = self.combate.ctx
        limite = time.monotonic() + TETO_DA_PASSIVA_ANDAR
        while time.monotonic() < limite:
            ctx.tick(PASSO_DA_PASSIVA)
            if passiva_do_assassin(ctx.memory) != antes:
                return True
        return False
