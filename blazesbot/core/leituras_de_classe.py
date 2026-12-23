"""Leituras do personagem que o combate por classe usa: Break Point, passiva e sentado.

Porte de `PlayerReader.cs` do FaustoBot (`BreakPoint`, `SinPassive`, `IsSitting`),
código testado no jogo. Ponteiros medidos: `docs/PONTEIROS.md` (jog-22 e jog-23).

    jogador +0x3E0: Break Point do Monk, 0 a 5.
    jogador +0x3E4: passiva do Assassin, 0 a 9.
    jogador +0x290: regeneração (short com sinal); sentar soma 100.

Mora fora de `core/memory.py` porque aquele arquivo está no teto da catraca.

É A LEITURA DO `Memory.is_sitting` desde 25/11/2026 (a Fairy Tsuki69 marca -300 de pé e
-200 sentada, e o 200 fixo a lia sempre de pé). Antes ele comparava com 200, e a base em pé
muda de personagem para personagem (FaustoBot, 03/11/2026: 100 -> 200 na FausTOP,
0 -> 100 na ASSchineer, -100 -> 0 na IceFeeIings). Com a comparação fixa, quem senta
em 100 parece em pé, e a tecla de sentar, que é INTERRUPTOR, o levanta.

Desde 07/12/2026 a regeneração é RESERVA: quem decide é a ação atual
(`sentado_pela_acao`, o mesmo teste do jogo para a tecla X). Medição abaixo.

Só lê. Leitura que falha devolve `None`.
"""
from __future__ import annotations

from .memory import OFF_SIT, PLAYER_BASE

# A ação atual do personagem, do jeito do tratador da tecla X (SitOrStand) no
# próprio cliente: `[[[jogador]+0x8C0]+8]`, byte +8; 2 = sentado. Achado pelo
# WBOT (v2.96, `sit_de`); a assinatura casou no nosso client.exe em 0x877500,
# com o jogador = o nosso `PLAYER_BASE` (0x0114514C, o `local_user` do ClientGate).
# Ação nula (ponteiro 0) = parado, ou seja, NÃO sentado (o WBOT lê assim).
# MEDIDO 07/12/2026 (P6), 7 contas, 6 min, ~5.000 amostras lado a lado com a
# regeneração: 1.083/1.083 "sentado" iguais (a Fairy Tsuki69 inclusive), ação nula
# só com a regeneração dizendo "de pé" (1.858/1.858), 1 divergência num instante
# de troca. É A LEITURA DO `is_sitting` desde então; a regeneração ficou de reserva.
SENTADO_PELA_ACAO = True
OFF_ACAO_ATUAL = 0x8C0
ACAO_SENTADO = 2

OFF_BREAK_POINT = 0x3E0
OFF_PASSIVA_DO_ASSASSIN = 0x3E4
# A máscara 0x124 do RaaskiBot: com a passiva nestes valores, o Assassin gasta.
PASSIVAS_DE_GASTAR = (2, 5, 8)
SOMA_DE_SENTAR = 100


def _ler_campo(memoria, deslocamento: int) -> int | None:
    return memoria.read_int(memoria._player_field(deslocamento) or 0)


def break_point(memoria) -> int | None:
    """O Break Point do Monk (0 a 5)."""
    return _ler_campo(memoria, OFF_BREAK_POINT)


def passiva_do_assassin(memoria) -> int | None:
    """A conta de skills do Assassin (0 a 9); a 3ª, 6ª e 9ª saem com buff (REGRAS-DO-JOGO)."""
    return _ler_campo(memoria, OFF_PASSIVA_DO_ASSASSIN)


def assassin_deve_gastar(memoria) -> bool | None:
    """`SinPassiveSpend`: a próxima skill do Assassin é a com buff."""
    passiva = passiva_do_assassin(memoria)
    return None if passiva is None else passiva in PASSIVAS_DE_GASTAR


class LeitorDeSentado:
    """`IsSitting`: a base é o menor valor visto neste personagem.

    Uma instância por conta. A base recomeça quando o objeto do personagem muda,
    que é o que acontece a cada login.
    """

    def __init__(self, memoria) -> None:
        self.memoria = memoria
        self._campo: int | None = None
        self._base = 0

    def sentado(self) -> bool | None:
        campo = self.memoria._player_field(OFF_SIT)
        bruto = self.memoria.read_int(campo or 0)
        if bruto is None:
            return None
        regeneracao = (bruto & 0xFFFF ^ 0x8000) - 0x8000
        if campo != self._campo:
            self._campo, self._base = campo, regeneracao
        elif regeneracao < self._base:
            self._base = regeneracao
        acao = sentado_pela_acao(self.memoria) if SENTADO_PELA_ACAO else None
        return acao if acao is not None else regeneracao >= self._base + SOMA_DE_SENTAR


def sentado_pela_acao(memoria) -> bool | None:
    """Sentado pela ação atual (o teste do próprio jogo para a tecla X). `None` = não li."""
    jogador = memoria.read_uint(PLAYER_BASE)
    if not jogador:
        return None                      # sem personagem: não é "de pé"
    elo = jogador + OFF_ACAO_ATUAL
    for deslocamento in (8, 8):
        ponteiro = memoria.read_uint(elo)
        if ponteiro is None:
            return None
        if ponteiro == 0:
            return False                 # sem ação = parado
        elo = ponteiro + deslocamento
    acao = memoria.read_byte(elo)
    return None if acao is None else acao == ACAO_SENTADO


__all__ = ["LeitorDeSentado", "assassin_deve_gastar", "break_point", "passiva_do_assassin",
           "sentado_pela_acao"]
