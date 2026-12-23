"""SONDA de quem é chamado ao entrar no Secret Cemetery -- só LOG.

Usuário (03/11/2026): os mobs que vieram até o boss são os mais próximos da
entrada. A posição do personagem na linha está perfeita e, montado, ele não ataca:
falta saber QUEM anda e QUANDO. Numa thread, para não atrasar a largada, lê a tabela
de entidades durante `JANELA_DA_SONDA` e fecha com UMA linha INFO: cada mob que
andou, em que instante começou e onde o personagem estava, mais alvo, pet e flag na
chegada. Não decide nada e não manda tecla. Ler de outra thread é seguro pelo mesmo
motivo de `core/trilha.py`.
"""

from __future__ import annotations

import threading
import time

from ...core.vizinhanca import _e_mob_vivo
from ...core.zones import distancia_linear

# Interruptor: desligar apaga a sonda inteira (nenhuma thread, nenhuma leitura).
SONDAR_A_ENTRADA = True
# TETO da observação: ~10 s de linha + o começo da luta, quando os mobs chegariam.
JANELA_DA_SONDA = 20.0
# PASSO entre varreduras: resolve "em que trecho da linha ele começou a andar".
PASSO_DA_SONDA = 0.5
# Mob parado não muda de coordenada; 3 u é a tolerância da rota, acima do ruído.
ANDOU_A_PARTIR_DE = 3.0
# A MESMA ENTRADA DA TABELA VIRA OUTRO MOB (medido, 03/11/2026): sobra do mapa anterior
# e mob que sai de alcance dão "Gun Witch (219,44)->(148,-387)" em 0,5 s. Passo maior que
# isto entre duas varreduras não é andar, é outra identidade: o personagem montado com a
# skill anda 15 u/s, e a varredura vem a cada ~0,5 s.
SALTO_QUE_E_OUTRO_MOB = 10.0
# Longe assim do personagem é sobra do mapa anterior: o covil inteiro cabe em 110 u.
LONGE_DEMAIS = 150.0


def _ler(f):
    try:
        return f()
    except Exception as exc:
        return f"?{type(exc).__name__}"


def _observar(ctx) -> None:
    mem = ctx.memory
    alvo = _ler(mem.alvo_atual)
    estado = (f"alvo {alvo.get('nome')!r}" if isinstance(alvo, dict) else "sem alvo",
              f"pet={_ler(mem.pet_active)}", f"batalha={_ler(mem.in_battle)}")
    inicio = time.monotonic()
    vistos: list[dict] = []
    abertos: dict[int, dict] = {}
    pior = 0.0
    parar = threading.Event()
    while (agora := time.monotonic() - inicio) < JANELA_DA_SONDA:
        eu = mem.position()
        lidos = mem.entidades_vivas()
        pior = max(pior, time.monotonic() - inicio - agora)
        for e in lidos:
            if (not _e_mob_vivo(e) or e.get("pos") is None or eu is None
                    or distancia_linear(e["pos"], eu) > LONGE_DEMAIS):
                continue
            atual = abertos.get(e["obj"])
            if atual is None or distancia_linear(e["pos"], atual["ate"]) > SALTO_QUE_E_OUTRO_MOB:
                atual = {"nome": e.get("nome"), "de": e["pos"], "t": None}
                abertos[e["obj"]] = atual
                vistos.append(atual)
            atual["ate"] = e["pos"]
            atual["nome"] = atual["nome"] or e.get("nome")
            if atual["t"] is None and distancia_linear(e["pos"], atual["de"]) >= ANDOU_A_PARTIR_DE:
                atual["t"], atual["eu"] = agora, eu
        parar.wait(PASSO_DA_SONDA)
    andaram = sorted((m for m in vistos if m["t"] is not None), key=lambda m: m["t"])
    ctx.log.info(
        "SONDA DA ENTRADA: %s mob(s) vistos, %s andaram%s | %s | varredura até %.0f ms",
        len(vistos), len(andaram),
        "".join(f" | {m['nome']!r} {m['de']}->{m['ate']} desde +{m['t']:.1f}s, eu em {m['eu']}"
                for m in andaram),
        ", ".join(estado), pior * 1000)


def iniciar(ctx) -> None:
    """Dispara a observação em segundo plano. Nunca levanta."""
    if not SONDAR_A_ENTRADA:
        return

    def rodar() -> None:
        try:
            _observar(ctx)
        except Exception as exc:
            ctx.log.debug("Sonda da entrada parou: %s", exc)

    threading.Thread(target=rodar, daemon=True, name="sonda-da-entrada").start()
