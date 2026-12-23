"""QUANDO TROCAR DE ALVO NO APP — a régua de `ExecutorDeMacro._alvo_intocavel`.

Mora no `core/` porque o executor do APP só importa do core
(`tests/test_ecossistemas.py`) e porque o critério 2 é MECÂNICA DO JOGO (o mob
que reseta), não escolha do ecossistema.

Dois critérios; qualquer um troca (o abandono e a marca para o TAB seguinte não
pegar o mesmo mob continuam no executor, `_largar_o_alvo_inalcancavel`):

1. **4 LINHAS SEM ENTRAR EM BATALHA** (decisão do usuário, 01/09/2026): *"se em
   4 linhas não entrar na batalha, você para a macro e dá TAB novamente"*. A
   régua antiga, por dano, dependia de ler a vida do alvo — que falha com o mob
   do penhasco, o mob longe e a entidade que some do array — e ficava cega no
   caso que existia para pegar. `None` (sem leitura de combate) NÃO larga.

2. **NO MÁXIMO 6 LINHAS CONTRA O MESMO ALVO, COM A VIDA LIDA E SEM BAIXAR**
   (pedido do usuário, 18-19/10/2026, visto ao vivo na conta01): o MOB QUE
   RESETA — puxado longe da origem, ele para de atacar e de tomar dano e fica
   parado até sumir (ou fica longe: "Target is out of attack range"). O
   personagem CONTINUA em batalha (outros mobs batem nele), então o critério 1
   não o pega. A pergunta é só ao que é EXATO: o hp da MEMÓRIA, mesmo `id`.
   Sem leitura NÃO decide (o contrato de 01/09 vale onde a vida não se lê).

   *"No máximo 6 skills [...] caso tenha menos de 6 cadastrado na macro, troca
   no fim da macro"*: `min(LINHAS_SEM_TIRAR_VIDA, linhas da macro)`.

   A CONTAGEM ATRAVESSA AS VOLTAS (19/10/2026): a 1ª versão olhava só no fim
   da macro inteira (20 linhas na conta01) e recomeçava a cada volta — e as
   voltas contra o Blue Wolf Fighter eram cortadas antes (cura, aborto), então
   nunca chegava lá. Agora só recomeça quando o alvo PERDE vida ou TROCA.
   Batalha não é exigida: vida lida e parada por 6 linhas é alvo inválido.

   NO LAÇO DE PRODUÇÃO (19/10/2026): com `LACO_SIMPLES = True` o executor nunca
   passa por `_alvo_intocavel` — a régua estava pendurada só no laço complexo e
   não disparou uma vez (log da conta01: Blue Wolf Fighter 100/100 por 5+ voltas
   de 20 linhas, vida do personagem em 44%). `_uma_volta_simples` chama
   `nao_perde_vida` depois de CADA linha e, EM BATALHA, o TAB do alvo largado
   sai no topo da volta seguinte (o ramo calmo, que adquire alvo, só roda fora
   de batalha). O critério 1 não foi junto: ele lê `_linha_da_rotacao`, que o
   laço simples não escreve, e lá quem cobre "sem batalha" é `_preciso_de_alvo`.

   "NÃO BAIXOU" É CONTRA A ÚLTIMA LEITURA, não contra a menor já vista
   (19/10/2026): o mob que reseta regenera, e com a menor como referência o dano
   real depois da regeneração (100 → 80 com a menor em 11) contava como "parado".
   Vida que SOBE (regeneração) não zera a contagem; vida que DESCE zera.
"""
from __future__ import annotations

import time

from . import vizinhanca
from .zones import distancia_linear

TROCAR_O_ALVO_QUE_NAO_PERDE_VIDA = True
# Número do usuário (19/10/2026): *"no máximo 6 skills"*.
LINHAS_SEM_TIRAR_VIDA = 6


def _seguro(funcao):
    try:
        return funcao() if funcao is not None else None
    except Exception:
        return None


def alvo_intocavel(executor, linhas_sem_batalha: int) -> bool:
    linha = executor._linha_da_rotacao
    if linha >= linhas_sem_batalha and executor._ler_em_batalha() is False:
        executor.log.info(
            "APP: %d linhas da macro e nem entrei em batalha — as teclas estão "
            "indo para o vazio. Paro a volta e troco de alvo.", linha)
        return True
    return nao_perde_vida(executor)


def nao_perde_vida(executor) -> bool:
    """Critério 2: `min(6, linhas da macro)` linhas sem o hp (memória) baixar.

    Estado em `executor._regua_da_vida` = [id, última leitura do hp, linhas
    contadas], que sobrevive entre voltas; recomeça quando o alvo perde vida ou
    troca."""
    if not TROCAR_O_ALVO_QUE_NAO_PERDE_VIDA:
        return False
    alvo = _seguro(executor._alvo_atual)
    if alvo is None or alvo.get("hp") is None or alvo.get("id") is None:
        return False
    regua = getattr(executor, "_regua_da_vida", None)
    hp = alvo["hp"]
    if regua is None or regua[0] != alvo["id"] or hp < regua[1] or hp <= 0:
        executor._regua_da_vida = [alvo["id"], hp, 1]
        return False
    regua[1] = hp
    regua[2] += 1
    janela = min(LINHAS_SEM_TIRAR_VIDA, max(1, len(list(executor._fonte()))))
    if regua[2] < janela:
        return False
    executor._regua_da_vida = None
    # Segunda prova do teclado mudo em batalha -- ver `TecladoMudo.macro_sem_efeito`.
    mudo = getattr(executor, "_teclado_mudo", None)
    if mudo is not None:
        mudo.macro_sem_efeito(time.time())
    executor.log.info(
        "APP: %d linhas contra '%s' e a vida não baixou (%s/100) — mob que "
        "resetou ou fora de alcance. Paro a volta e troco de alvo.",
        janela, alvo.get("nome") or "?", hp)
    return True


def diagnosticar(executor) -> None:
    """SÓ MEDE: o alvo que não perde vida é o mob MAIS PERTO, ou está longe?

    conta01, 19/10/2026: 20 voltas (~75 s) presas num Asura 100/100 -- a régua o
    marcava, o único TAB da volta não trocava o id e outro mob batia. Se ele for
    o mais perto, o TAB provavelmente o re-escolhe e a saída é excluí-lo; se for
    longe, o TAB não está girando. A resposta decide a correção."""
    alvo = _seguro(executor._alvo_atual) or {}
    eu = _seguro(executor._posicao_atual)
    pos = alvo.get("pos")
    dist = (f"{distancia_linear(pos, eu):.1f}"
            if pos is not None and eu is not None else "?")
    quantos, mais_perto = vizinhanca.contar_pelo_injetado(executor._mobs_por_perto)
    executor.log.info(
        "DIAG: ALVO QUE NÃO PERDE VIDA: id=%s pos=%s eu=%s distância=%s | mobs "
        "vivos em volta=%s, o mais perto a %s | batalha=%s",
        alvo.get("id"), pos, eu, dist, quantos,
        "?" if mais_perto is None else f"{mais_perto:.1f}",
        _seguro(executor._ler_em_batalha))


# QUANTOS TABs DEPOIS DO F1 para sair do alvo travado. O gesto é do usuário
# (19/10/2026): *"usar o F1 (auto selecionar) e depois um novo TAB"* -- o ESC
# não serve, ele fecha janelas antes de largar a mira. O SEGUNDO TAB existe
# porque o F1 mira o próprio personagem e o TAB dali pega o mais perto, que
# pode ser justamente o travado (estava COLADO na conta01); dali o TAB GIRA para
# o próximo mob (o usuário: "vai para o próximo").
TABS_DEPOIS_DO_F1 = 2


def sair_do_alvo_travado(executor, tecla_de_largar: str, espera: float) -> bool:
    """Em batalha, com o alvo marcado por `nao_perde_vida`: F1 e TAB até sair
    dele. `True` = outro mob vivo selecionado.

    conta01, 19/10/2026: o laço era UM TAB por volta, o id não mudava, a marca
    caía no `_garantir_alvo` e a régua gastava mais 6 linhas no MESMO mob -- 20
    voltas, ~75 s, com outro mob batendo. Agora a marca SÓ CAI quando o id muda:
    sem troca, a volta seguinte repete o F1+TAB em vez de rodar a macro nele."""
    travado = executor._inalcancavel_id
    executor.input.key(tecla_de_largar)
    if not executor._dormir(espera):
        executor._inalcancavel_id = travado
        return False
    for tab in range(1, TABS_DEPOIS_DO_F1 + 1):
        if not executor._garantir_alvo(forcar=True, urgente=True):
            break
        novo = executor._ler_id_do_alvo()
        if novo and novo != travado:
            executor._inalcancavel_id = None
            executor.log.info(
                "APP: saí do alvo travado (id %s) com %r + %d TAB(s); novo alvo "
                "id %s.", travado, tecla_de_largar, tab, novo)
            return True
    executor._inalcancavel_id = travado
    executor.log.warning(
        "APP: %r + %d TAB(s) não saíram do alvo travado (id %s, agora %s); "
        "repito na volta seguinte em vez de rodar a macro nele.",
        tecla_de_largar, TABS_DEPOIS_DO_F1, travado, executor._ler_id_do_alvo())
    return False
