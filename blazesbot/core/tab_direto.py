"""TAB DIRETO: o próximo alvo sai no instante em que o HP zera, sem esperar a
flag de combate baixar. TESTE A/B do ecossistema APP -- 08/11/2026.

POR QUE EXISTE. Medido em 25 h de log (50 mil abates) e confirmado ao vivo
(observar, 0,2 s): o ciclo por abate é 5,9 s, e 1,5 s dele (24%) é o jogo
baixando a flag depois de o mob morrer. O laço simples só dá TAB fora de
batalha, porque pet, comida, trava de posição, bolsa e cura exigem estar fora
dela. O usuário autorizou o A/B em 08/11/2026: *"pode testar, se não
funcionar, retornamos como estava"*.

O QUE NÃO MUDA. Toda tarefa de fora de batalha que estiver DEVIDA devolve o
caminho antigo (espera a flag, cuida, depois TABa) -- e "não sei" também. O
TAB direto só sai quando nada espera por ele. Falhou o TAB (sem mob vivo ao
alcance), o caminho antigo segue como sempre.

DEPENDÊNCIA CRUZADA: usado só por `bot/app/executor.py` (que só importa
`core/`). Lê atributos internos do executor de propósito -- é o mesmo
contrato das tarefas que ele já tem; mexer neles lá mexe aqui.

REVERTER: esvaziar `CONTAS` (ou apagar a chamada no executor).
"""

from __future__ import annotations

import time

from . import diagnostico_fino, volta_ao_ponto

# Contas que dão o TAB direto. 1ª rodada (só conta09, 08/11 13:18-13:38):
# o time não ganhou (10,8 -> 11,0 mobs/min) -- as 4 batem no mesmo mob e quem
# TABa antes espera as outras. 2ª rodada: o time atacante inteiro. Vazio =
# comportamento antigo em todas.
# 2ª rodada (as 4, 13:40-14:00) REPROVADA: o time caiu para 6,8 mobs/min e
# duas contas ficaram com TAB mudo. Desligado em 08/11/2026.
# 3ª rodada (08/11 14:12): a 2ª foi CONTAMINADA -- as 2 contas mudas eram o
# cursor parado no minimapa (`inputs.TIRAR_O_CURSOR_DO_MINIMAPA`), não o TAB.
# Resultado (14:15-14:35): time 11,0 -> 12,2 mobs/min (+11%), 0 TAB mudo, 0
# morte, MAS 12 pedidos de cura (vida mínima 56%) contra ~0 no controle e 21
# "SOB ATAQUE" contra 0. Pelo critério combinado (sem mais cura que o
# controle) REPROVADO; desligado até o usuário decidir a troca.
CONTAS: frozenset[str] = frozenset()


def tentar(executor) -> bool:
    """`True` = TAB saiu e há alvo VIVO: a volta encerra sem esperar a flag."""
    # A conta é o sufixo do logger ("blazesbot.<login>"), a mesma régua do
    # `core/log_json.py`; o APP não preenche o contexto do `logmodo`.
    if executor.log.name.split(".", 1)[-1] not in CONTAS:
        return False
    if _algo_espera_sair_de_batalha(executor):
        return False
    comeco = time.time()
    if not (executor._garantir_alvo(forcar=True, urgente=True)
            and executor._tenho_alvo_vivo()):
        return False
    # O topo da volta seguinte não TABa de novo se a flag baixar no meio: com
    # alvo vivo e luta na volta anterior, `_preciso_de_alvo` mantém o alvo.
    executor._lutava_na_volta_anterior = True
    diagnostico_fino.anotar(
        executor.log, "TAB DIRETO: alvo novo %.2fs depois de o alvo cair, "
        "sem esperar a flag.", time.time() - comeco)
    return True


def _algo_espera_sair_de_batalha(ex) -> bool:
    """Alguma tarefa de fora de batalha está devida? Na dúvida, `True`."""
    vida = ex._vida_pct() if ex._vida_pct else None
    pedir = ex.cura._pedir_pct() if ex.cura is not None else 0
    if vida is None or vida < pedir:
        return True
    if ex._pet_ativo is not None and ex._pet_ativo() is False:
        return True
    if ex._pet_feeder.esta_com_fome(ex._feed_every_minutes()):
        return True
    a_cada = ex._voltas_por_limpeza() if ex._limpar_a_bolsa else 0
    if a_cada > 0 and (ex.voltas_completas + ex.voltas_abortadas + 1) % a_cada == 0:
        return True
    if ex._travar_posicao and ex._base_pos is not None:
        pos = ex._posicao_atual() if ex._posicao_atual else None
        if volta_ao_ponto.cheguei(pos, ex._base_pos) is not True:
            return True
    return False
