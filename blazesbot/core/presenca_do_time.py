"""A batida de presença: quem do time está de pé, vivo e onde (26/11/2026).

Cada conta bate aqui várias vezes por segundo com a própria posição, a vida e o
estado de batalha. Todas as contas rodam NESTE processo, então ler a batida de
um companheiro é ler um dicionário: não há rede, não há arquivo.

POR QUE NÃO O `mural.publicar_estado`. Aquele estado vale 30 s e sai uma vez por
volta da macro -- trinta segundos para saber que um personagem ficou sozinho
com 20% de vida é tarde demais (decisão do usuário: saber "rapidamente"). E ele
é SUBSTITUÍDO por quem publica: duas fontes escrevendo nele apagariam o campo
uma da outra. Aqui a batida é só desta pergunta.

QUEM PARA DE BATER SAI EM `TETO_DA_BATIDA_SEGUNDOS`: é a rede de segurança da
conta que travou sem cair. A saída normal é imediata -- quem sai do modo chama
`sair` no `finally`.

Não sabe de ecossistema nenhum (core): recebe logins e números. Quem decide o
que fazer com "estou sozinho" é `bot/sozinho.py`.
"""
from __future__ import annotations

import math
import threading
import time

# Quanto uma batida vale. A SAÍDA NORMAL NÃO ESPERA POR ELE: quem cai ou para
# chama `sair` no `finally`, na hora. Este teto é só para a conta TRAVADA, e é
# o da batida longa da Fada (`mural.TETO_DA_BATIDA_LONGA`, 15 s), não os 5 s
# propostos no grilling (Q23): a revisão de 26/11/2026 mostrou que a limpeza da
# bolsa e o teleporte passam de 5 s sem pulso, e o companheiro "sumia" ao lado
# de quem estava com 20% -- derrubando-o com companhia. Não medido.
TETO_DA_BATIDA_SEGUNDOS = 15.0

_LOCK = threading.Lock()
_BATIDAS: dict[str, tuple[float, dict]] = {}


def _chave(login: str) -> str:
    return (login or "").strip().lower()


def bater(login: str, *, pos: tuple[int, int] | None, vida_pct: float | None,
          em_batalha: bool | None, no_time: bool | None = None,
          alvo_id: int | None = None, nicks: list[str] | None = None) -> None:
    """Esta conta está de pé AGORA. `None` em qualquer campo = não sei.

    `no_time` = está num time do jogo com mais alguém; é o que impede uma conta
    sem time de criar outro quando o companheiro já tem um. `alvo_id` = o mob
    selecionado: no reativo, quem ajuda procura o mob de quem foi atacado.
    `nicks` = quem está no time do jogo desta conta (`readicao.em_outro_time`).
    """
    if not login:
        return
    with _LOCK:
        _BATIDAS[_chave(login)] = (time.monotonic(), {
            "login": _chave(login), "pos": pos, "vida_pct": vida_pct,
            "em_batalha": em_batalha, "no_time": no_time, "alvo_id": alvo_id,
            "nicks": nicks})


def renovar(login: str) -> None:
    """Mantém viva a última batida (mesmos dados) de quem está ocupado sem pulso."""
    with _LOCK:
        par = _BATIDAS.get(_chave(login))
        if par is not None:
            _BATIDAS[_chave(login)] = (time.monotonic(), par[1])


def sair(login: str) -> None:
    """A conta saiu do modo (parou, caiu, foi relogar): deixa de contar NA HORA."""
    with _LOCK:
        _BATIDAS.pop(_chave(login), None)


def ler(login: str) -> dict | None:
    """A última batida da conta, ou `None` se ela não bate há tempo demais."""
    with _LOCK:
        par = _BATIDAS.get(_chave(login))
    if par is None or time.monotonic() - par[0] > TETO_DA_BATIDA_SEGUNDOS:
        return None
    return par[1]


def online(eu: str, membros: list[str]) -> list[dict] | None:
    """Os membros com o bot rodando e vivos, longe ou perto, batida velha ou não.

    "Rodando" = ainda no registro: quem para ou cai sai por `sair` na hora, então
    a idade da batida não importa aqui. `None` = não sei (sem a minha batida).
    """
    if ler(eu) is None:
        return None
    with _LOCK:
        batidas = {k: par[1] for k, par in _BATIDAS.items()}
    return [b for login in membros if _chave(login) != _chave(eu)
            and (b := batidas.get(_chave(login))) is not None
            and not (b["vida_pct"] is not None and b["vida_pct"] <= 0)]


def companheiros(eu: str, membros: list[str], raio: float) -> list[dict] | None:
    """Os membros que estão comigo: de pé, vivos e a até `raio` de mim.

    `None` = não sei (a minha própria batida ou posição não existe) -- e quem
    não sabe não age. Companheiro de posição ou vida ILEGÍVEL conta como
    presente: "não sei onde ele está" não pode virar "estou sozinho", que é o
    que derruba a conta.
    """
    meu = ler(eu)
    if meu is None or meu["pos"] is None:
        return None
    juntos = []
    for login in membros:
        if _chave(login) == _chave(eu):
            continue
        batida = ler(login)
        if batida is None:
            continue
        if batida["vida_pct"] is not None and batida["vida_pct"] <= 0:
            continue    # morto não ajuda ninguém
        if batida["pos"] is not None and math.dist(batida["pos"], meu["pos"]) > raio:
            continue    # longe (morreu e está na cidade, voltando a pé)
        juntos.append(batida)
    return juntos
