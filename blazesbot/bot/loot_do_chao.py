"""LOOT DO CHÃO DO APP (macro e Fada do APP): todo mob que morre perto tem o corpo aberto pelo jogo.

Pedido do usuário (01/12/2026): o personagem do APP pega sozinho, por memória,
qualquer loot que dropar. Usa `core/loot_pela_memoria` (a mesma mecânica medida
nos bosses da HH, 15/11/2026), sem filtro de nome: corpo = NPC sem dono com vida 0.

DEPENDÊNCIA CRUZADA: mora em `bot/` porque o executor do APP (`app/executor`,
via supervisor) e a Fada do APP (`fada_ociosa`) usam. Mexer aqui mexe nos dois.
Livre e PCP não usam.

NÃO MEDIDO em mob comum: o alcance do pedido (RAIO_DOS_CORPOS) e quanto tempo o
corpo fica na lista. O log "APP loot" é a medição. Cada corpo é tentado UMA vez.

Gatilho: a flag POR CONTA `usar_catador` (a mesma do BC/HH, "catar loot do chão").
Desligada, o laço não faz nada. Três erros seguidos do evento
suspendem o método por um tempo (`core/estrategias`).
"""
from __future__ import annotations

import time

from ..core import estrategias, loot_pela_memoria
from ..core.client_gate import get_gate

CHAVE_DA_ESTRATEGIA = "loot.app_pela_memoria"
# Espera da lista de itens do corpo. Corpo vazio (o pet já catou) gasta o teto
# inteiro: com 1,5 s, 318 de 373 corpos levaram 1,7 s cada. Medido 01/12/2026
# (4 contas, 55 corpos com item): o ciclo inteiro com item (abrir, lista, pedir,
# 0,4 s de bolsa, fechar) levou 0,6-1,0 s, então a lista sai em <= 0,5 s.
TETO_DA_LISTA_DO_APP = 0.7
# Teto da memória de corpos já tentados (ids se reciclam).
MAXIMO_DE_CORPOS_LEMBRADOS = 500


class LootDoChao:
    def __init__(self, ctx_atual):
        self._ctx_atual = ctx_atual    # função: devolve o BotContext ou None
        self._tentados: set[int] = set()

    def cuidar(self) -> None:
        """Uma varredura por volta; nunca levanta (complemento da macro)."""
        agora = time.monotonic()  # só para medir a duração
        ctx = self._ctx_atual()
        if ctx is None or not ctx.settings.usar_catador:
            return
        if len(self._tentados) > MAXIMO_DE_CORPOS_LEMBRADOS:
            self._tentados.clear()
        est = estrategias.da_conta(ctx.account_login)
        if not est.vale(CHAVE_DA_ESTRATEGIA):
            return
        try:
            gate, _erro = get_gate(ctx.pid)
            r = loot_pela_memoria.catar(ctx, gate, None, ignorar=self._tentados,
                                        teto_da_lista=TETO_DA_LISTA_DO_APP)
        except Exception as exc:
            ctx.log.warning("APP loot: %s", exc)
            return
        if r.erro:
            est.resultado(CHAVE_DA_ESTRATEGIA, False, time.monotonic() - agora)
        elif r.corpos:
            est.resultado(CHAVE_DA_ESTRATEGIA, True, time.monotonic() - agora)
            ctx.log.info("APP loot: %s (%.1fs)", r, time.monotonic() - agora)
