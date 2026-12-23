"""A tela declara a morte quando a memória está MUDA para este alvo, não só num vão.

Dependência: usada por `combate.CombatEngine._alvo_morreu`, no ramo
`SO_A_MEMORIA_DECLARA_MORTE`. Não importa nada do combate.

A regra "só a memória declara morte" (combate.py) parte de uma premissa: a
memória sem resposta é um vão de UM ciclo, e no ciclo seguinte ela responde.
Medido em 07/11/2026 (log de 05 a 07/11, fase boss): em ~13% dos alvos a memória
NUNCA acha a entidade (`ALVO #<id> 100% alvo novo`, sem `(hp/max, nv)`). O mob
morre normal na barra, e o bot fica com "a tela acha que morreu, mas só a memória
declara morte" até o TAB segurado: conta01 206 casos em 93 runs, conta06 93 em
42, p50 7,0 s cada, ~11 s por run. Nenhum desses ids voltou a ter vida acima de
0% no dia inteiro (0 em 299).

A exceção é estreita: o falso positivo medido do `EnemyDead.png` (20/08/2026) era
com o mob VIVO a 35% de barra, e aqui se exige a barra em exatamente 0,0%, o
marcador casado (quem chama só chega aqui assim), o MESMO id e a memória muda
para ele, sem interrupção, por `SEGUNDOS_DE_ZERO`.
"""
from __future__ import annotations

# Interruptor: False = a tela nunca declara morte, como antes de 07/11/2026.
MORTE_PELA_TELA_COM_MEMORIA_MUDA = True

# TETO: quanto tempo a barra fica em 0,0% com a memória muda antes de valer.
# A barra vai de 100% a 0,0% em ~1,5 s e nenhum id zerado voltou (0 em 299).
SEGUNDOS_DE_ZERO = 1.0

# Leituras mais espaçadas que isto (a cadência é 0,15 s) querem dizer que a
# memória respondeu no meio, e aí a contagem recomeça.
VAO_MAXIMO_ENTRE_LEITURAS = 0.5


class ZeroNaTela:
    """O relógio da barra em 0,0% com a memória muda, de UM alvo por vez."""

    def __init__(self) -> None:
        self._id: int | None = None
        self._desde = 0.0
        self._ultima = 0.0

    def confirmou(self, target_id: int | None, vida: float, agora: float) -> bool:
        """`True` = pode declarar a morte deste alvo pela tela."""
        if not MORTE_PELA_TELA_COM_MEMORIA_MUDA or target_id is None or vida > 0.0:
            self._id = None
            return False
        if target_id != self._id or agora - self._ultima > VAO_MAXIMO_ENTRE_LEITURAS:
            self._id, self._desde = target_id, agora
        self._ultima = agora
        return agora - self._desde >= SEGUNDOS_DE_ZERO


if __name__ == "__main__":
    z = ZeroNaTela()
    passos = [k * 0.15 for k in range(8)]          # 0,0 .. 1,05 s
    assert not any(z.confirmou(7, 0.0, t) for t in passos[:-1])
    assert z.confirmou(7, 0.0, passos[-1])
    assert not z.confirmou(8, 0.0, 1.2)            # id novo recomeça
    assert not z.confirmou(8, 0.0, 2.0)            # vão > 0,5 s recomeça
    assert not z.confirmou(8, 0.02, 2.1)           # barra com vida zera
    print("ok")
