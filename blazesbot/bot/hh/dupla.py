"""As regras da Dupla (boss 2 da HH): a parada antes dela e o "andou, solta".

PARADA ANTES DA DUPLA (usuário, 24/11/2026): *"uma parada de 1 segundo 2
waypoints antes do último, para deixar os mobs chegarem no personagem (...)
essa parada não desmonta nem faz nada"*. Os mobs da Dupla são melee e vêm até o
personagem; chegando junto com eles no ponto, a luta começa com todos colados.
O ponto anda junto com `mapa_hh.CAMINHO_ATE_O_BOSS_2` (comparação EXATA). Quem
usa: `routine._do_ate_o_boss`, embrulhando o `ao_chegar` da rota.

ANDOU PARA ATACAR, SOLTA. Pedido do usuário (24/11/2026): *"em HH no segundo boss caso o personagem ande
mais que 4px para atacar, faça ele parar de atacar, pois na dupla de boss eles
vem até você e são todos melee, então se precisou andar é pq são mobs longe e
que não precisam ser atacados"*.

A RÉGUA É O DESLOCAMENTO DO PERSONAGEM, não a distância do alvo: a de distância
(`mob_ocioso.NAO_ATACAR_LONGE`) foi reprovada em 15/11/2026 porque largava quem
batia de longe. Aqui a âncora é a minha posição quando o alvo entra na mira;
andei mais que `DESLOCAMENTO_MAXIMO` com esse alvo, ele estava longe -> F1 (só
solta, não bate). Mob que já apanhou vem até mim e o TAB o pega de novo, colado.

As travas: só no ponto da Dupla; boss pelo nome nunca é solto; a mira em mim
não conta; só leitura pela memória. Um F1 por alvo (o id solto não repete).

Dependência: `mob_ocioso.alvo_parado_da_hh` liga isto como `vigia` do
`bot/alvo_parado.AlvoParado`, que só sabe chamar o gancho a cada leitura.
"""
from __future__ import annotations

import math
import time

from ...core.loot_do_boss import cadaveres_dos_bosses, catar_so_pela_memoria
from ...core.memory import ESCALA_DE_INIMIGO
from ..context import FarmDesligado, StopRequested
from . import bosses, mapa_hh

# (waypoint, segundos) parado montado, sem tecla. 0 s = sem parada, como antes.
# (408,148) desde 24/11/2026: o usuário moveu o waypoint e pediu a parada nele.
# 0 s desde 24/11/2026: o usuário quer medir a Dupla sem a parada.
PARADA_ANTES_DA_DUPLA: tuple[tuple[int, int], float] = ((408, 148), 0.0)


def com_parada(ctx, ao_chegar):
    """O `ao_chegar` da rota com a parada antes da Dupla na frente."""
    ponto, segundos = PARADA_ANTES_DA_DUPLA

    def gancho(waypoint) -> None:
        if segundos and tuple(getattr(waypoint, "pos", waypoint)) == ponto:
            ctx.log.info("HH: parado %.1fs em %s esperando os mobs chegarem "
                         "(antes da Dupla)", segundos, ponto)
            ctx.tick(segundos)
        ao_chegar(waypoint)
    return gancho

# Interruptor: False = ataca tudo que o TAB pegar na Dupla, como antes.
PARAR_SE_ANDAR_NA_DUPLA = True
# Em unidades da posição da memória. O usuário pediu ~4 e deixou calcular.
# MEDIDO (observar, 0,2 s, conta02, 4 Duplas, 24/11/2026 16:56-17:17): os 22
# mobs mortos colados andaram 0,0 u; o jitter da posição inteira é 1,0 u; os
# Lecher longe (17-23 u, 100% de vida) fizeram andar 3,2-4,1 u. Fica 2,0.
DESLOCAMENTO_MAXIMO = 2.0

# LOOT EM BATALHA NA DUPLA (usuário, 25/11/2026: "como é o que mais demora para
# sair de batalha, por causa dos mobs bugados, já coleta os loots mesmo em
# batalha, caso não tenha mais nenhum mob colado"). MEDIDO (log de dev, 554
# Duplas, 23-25/11/2026): a luta segue p50 8,1 s, p90 21,5 s depois de os dois
# bosses caírem, quase sempre um Lecher longe segurando a flag. Com os dois
# corpos na tabela e nenhum inimigo vivo a `DISTANCIA_DO_COLADO`, o loot PELA
# MEMÓRIA roda dentro da luta (provado em batalha no Purple, 25/11 01:43:51:
# bolsa 27 -> 30) e a luta segue esperando a flag. Só pela memória: o clique
# anda até o corpo e chamaria o laço de luta de dentro dele. False = loot só
# depois da luta, como antes.
CATAR_EM_BATALHA_NA_DUPLA = True
# Colado 0-9 u e parado 14-33 u (Purple, 07/11/2026); na Dupla os Lecher longe
# ficavam a 17-23 u (24/11/2026). É o corte de `mob_ocioso.DISTANCIA_DO_OCIOSO`.
DISTANCIA_DO_COLADO = 12.0
# A tabela inteira (512 slots) a cada leitura do laço (~6/s) pesaria a luta toda;
# uma olhada por segundo. Não medido: 1 s some perto dos 8,1 s de espera (p50).
PASSO_DA_OLHADA = 1.0


class AndouParaAtacar:
    """O gancho `vigia` do `AlvoParado`, de UMA luta."""

    def __init__(self, combat, rotulo: str | None) -> None:
        self._combat = combat
        self._ativo = PARAR_SE_ANDAR_NA_DUPLA and rotulo == mapa_hh.BOSS_2
        self._bosses = set(bosses.nomes_do_boss(mapa_hh.BOSS_2))
        self._id: int | None = None
        self._ancora: tuple | None = None
        self._soltos: set[int] = set()
        # Uma tentativa por luta; o sucesso fica em `combat.loot_catado_em_batalha`
        # e a rotina pula o loot de depois (`routine._catar_o_loot`).
        self._catar = (CATAR_EM_BATALHA_NA_DUPLA and rotulo == mapa_hh.BOSS_2
                       and combat.ctx.settings.usar_catador)
        self._proxima_olhada = 0.0

    def avaliar(self, info) -> str | None:
        """'soltar' (só F1) se andei além do limite com este alvo; senão None."""
        self._catar_se_ninguem_colado()
        if (not self._ativo or getattr(info, "sou_eu", False)
                or not info.pela_memoria):
            return None
        eu = self._combat.ctx.memory.position()
        if info.target_id != self._id:
            self._id, self._ancora = info.target_id, eu
            return None
        nome = (info.entidade or {}).get("nome")
        if (not (eu and self._ancora) or nome in self._bosses
                or info.target_id in self._soltos):
            return None
        andei = math.dist(eu, self._ancora)
        if andei <= DESLOCAMENTO_MAXIMO:
            return None
        self._soltos.add(info.target_id)
        self._combat.ctx.log.info(
            "HH: na Dupla andei %.1f u para atacar %s: é mob longe, não ataco (F1).",
            andei, nome or f"#{info.target_id}")
        return "soltar"

    def _catar_se_ninguem_colado(self) -> None:
        """Os dois bosses mortos e nenhum inimigo vivo colado: cata agora."""
        agora = time.monotonic()
        if not self._catar or not self._bosses or agora < self._proxima_olhada:
            return
        self._proxima_olhada = agora + PASSO_DA_OLHADA
        # PELO CORPO NA TABELA, não pela mira: às 02:35:59 (25/11/2026) o Callet
        # Head Young morreu sem estar na mira e a morte pelo nome nunca chegou.
        ctx = self._combat.ctx
        entidades = ctx.memory.entidades_vivas()
        corpos = cadaveres_dos_bosses(entidades, tuple(self._bosses))
        colados = [f"{e['nome']} {e['hp']}% a {e['distancia']:.0f} u" for e in entidades
                   if e["max_hp"] == ESCALA_DE_INIMIGO and e["hp"] > 0
                   and e["distancia"] <= DISTANCIA_DO_COLADO]
        # UMA linha por motivo novo: o porquê de ainda não catar (a medição).
        motivo = (f"corpos na tabela: {[c['nome'] for c in corpos]}"
                  if len(corpos) < len(self._bosses) else f"vivos colados: {colados}")
        if len(corpos) < len(self._bosses) or colados:
            if corpos and motivo != getattr(self, "_motivo", None):
                self._motivo = motivo
                ctx.log.info("HH: Dupla, loot em batalha ainda não (%s).", motivo)
            return
        self._catar = False
        ctx.log.info("HH: Dupla morta e nenhum mob vivo a %.0f u: cato o loot "
                     "em batalha.", DISTANCIA_DO_COLADO)
        try:   # falhou: a rotina cata depois da luta, como antes
            self._combat.loot_catado_em_batalha = catar_so_pela_memoria(
                ctx, tuple(bosses.nomes_do_boss(mapa_hh.BOSS_2)), "HH")
        except (StopRequested, FarmDesligado):
            raise
        except Exception as exc:
            ctx.log.warning("HH: loot em batalha falhou (cato depois): %s", exc)


__all__ = ["DESLOCAMENTO_MAXIMO", "PARADA_ANTES_DA_DUPLA", "PARAR_SE_ANDAR_NA_DUPLA",
           "AndouParaAtacar", "com_parada"]
