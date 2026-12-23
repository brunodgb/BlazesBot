"""O LIMITE DO DIA DAS QUESTS DO HOLLOW: 3 Hollow, 1 LW e 1 Super Skill. 05/12/2026.

Regra do usuário (05/12/2026; `docs/REGRAS-DO-JOGO.md`): a conta que pega quests
faz por dia no máximo 3x a quest do Hollow, 1x a do LW e 1x a da Super Skill, e
NÃO repete o Hollow como ajudante depois das 3 -- só repete quem está configurado
para não pegar quests (`HollowConfig.pegar_quests` desligado). Motivo: reaberto
várias vezes, o bot da conta01 fez as 3 e seguia para uma quarta, com a fada já a
caminho do SSC.

A contagem é a RESERVA gravada no `HollowConfig` (dia do JOGO AAAA-MM-DD, `hoje`): o jogo só
mostra o contador do Hollow com a quest na lista (`fluxo._sincronizar_o_contador`).
O LW e a Super Skill o jogo responde (`feita_pelo_jogo`): a quest feita hoje sai da
lista do que se pode aceitar, e assim conta até a entrega feita na mão (usuário,
05/12/2026). Dia novo zera tudo sozinho.

Saiu de `hollow/fluxo.py` (no teto de linhas, com o pacote `hollow/` no teto de
módulos) -- como a `fila_da_rota` e a `soul_bell`. Nada aqui importa o Hollow.
DEPENDÊNCIA CRUZADA: quem usa é `hollow/fluxo` (contador e entregas) e
`hollow/routine._do_decidir` (o que roda hoje).

HOLLOW E LW NA MESMA IDA (usuário, 10/12/2026): na última run do Hollow, com o LW
ligado, as duas quests se pegam no MDV, o LW vem direto do SSC (Return Charm) e as
duas se entregam juntas no MDV, no fim do LW. As funções recebem a `HollowRoutine`
(como a `soul_bell`) e usam só o que ela já expõe. As runs antes da última seguem
como antes.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any

from . import dialogo_pela_memoria, soul_bell
from .coordenador_de_grupo import CoordenadorDeGrupo

# O Hollow só se pega 3x por dia (regra do jogo).
LIMITE_DO_HOLLOW = 3
# O Hollow (e o LW, que nunca contou) entra nas estatísticas como run? Usuário,
# 10/12/2026: não; quem mostra os Hollow é o selo da lista de contas.
HOLLOW_CONTA_COMO_RUN = False
LW, SUPER_SKILL = "lw_feito_data", "ss_feito_data"   # campos do `HollowConfig`
NOMES = {LW: "LW", SUPER_SKILL: "Super Skill"}
# O nome e o id no jogo (`docs/REGRAS-DO-JOGO.md`, usuário, 05/12/2026).
NO_JOGO = {LW: ("Western Evil Spirits", 2790),
           SUPER_SKILL: ("Reputation Quest of Jade Scarp (II)", 2542)}


# O dia das quests é o do JOGO, não o do computador: a meia-noite do jogo é 5h em
# Brasília, UTC-3 (usuário, 12/12/2026; `docs/REGRAS-DO-JOGO.md`). Fixo em UTC-8,
# para valer igual em qualquer PC, em qualquer fuso.
FUSO_DO_JOGO = timezone(timedelta(hours=-8))


def hoje() -> str:
    """O dia do JOGO (AAAA-MM-DD): vira à meia-noite dele, 5h em Brasília."""
    return datetime.now(FUSO_DO_JOGO).date().isoformat()


def virar_o_dia(cfg: Any) -> None:
    """Dia novo: a reserva do Hollow volta a zero."""
    if cfg.quests_feitas_data != hoje():
        cfg.quests_feitas_hoje, cfg.quests_feitas_data = 0, hoje()


def limite_do_hollow(cfg: Any) -> bool:
    return cfg.quests_feitas_data == hoje() and cfg.quests_feitas_hoje >= LIMITE_DO_HOLLOW


def soul_bells_que_faltam(rotina: Any) -> int:
    """Soul Bells para as entregas que ainda faltam hoje: uma por entrega, a pendente inclusa.

    Usuário, 10/12/2026: *"pega a quantidade de Soul Bell para a quantidade de vezes
    que vai rodar"*, descontadas as quests já entregues hoje (1 entregue e a 2ª pronta,
    com 3 marcadas: 2). O que está na bolsa conta (`soul_bell.garantir`). Com cada
    run carregando a sua, a conferência do chefe morto (`refazer_o_ssc`) tem Soul Bell.
    """
    cfg = rotina.cfg
    virar_o_dia(cfg)
    pela_sessao = max(1, cfg.hollow_run_times) - rotina._run + (1 if rotina._turn_in else 0)
    pelo_dia = min(max(1, cfg.hollow_run_times), LIMITE_DO_HOLLOW) - cfg.quests_feitas_hoje
    return max(1, min(pela_sessao, pelo_dia))


def contar_o_hollow(cfg: Any) -> None:
    """Entregou a quest do Hollow: a reserva do dia sobe."""
    virar_o_dia(cfg)
    cfg.quests_feitas_hoje += 1


def entregar_o_hollow(rotina: Any, acao: Any) -> None:
    """Entrega a quest do Hollow no Mystic Believer; entregou, a reserva do dia sobe.

    Sem a entrega confirmada a quest também sai da fila: o próximo MDV não a repete."""
    if rotina._quest_no_mystic(acao, "Quest Reward"):
        contar_o_hollow(rotina.cfg)
    rotina._turn_in = False
    rotina.cfg.should_deliver_quest = False
    rotina._salvar()


def _com_a_quest_do_lw(ctx: Any) -> bool | None:
    return dialogo_pela_memoria.tem_a_quest(ctx, NO_JOGO[LW][1])


def pegar_o_lw_junto(rotina: Any, acao: Any, chefe: str) -> None:
    """No MDV, antes da última run do Hollow: pega também a quest do LW."""
    ctx, cfg = rotina.ctx, rotina.cfg
    if not (cfg.lw_run and not rotina._so_ajudante
            and rotina._run + 1 >= max(1, cfg.hollow_run_times)):
        return
    if _com_a_quest_do_lw(ctx) or ja_feita(ctx, cfg, LW):
        return
    ctx.log.info("Hollow: última run; pego também a quest do LW, para entregar as duas "
                 "juntas no fim.")
    rotina._quest_no_mystic(acao, chefe)
    if not _com_a_quest_do_lw(ctx):
        ctx.log.info("Hollow: não peguei a quest do LW; o LW fica para depois do Hollow, "
                     "como antes.")


def direto_ao_lw(rotina: Any) -> bool:
    """Chefe da última run morto e a quest do LW na lista: o Hollow acaba aqui.

    `True` faz o `_do_decidir` ir ao LW sem a volta ao MDV (`hollow/andador.etapa_do_lw`
    põe a etapa pelo lugar: do SSC, Return Charm até Stone City). Sem leitura da
    lista, `False`: a volta ao MDV de antes."""
    cfg = rotina.cfg
    if not (cfg.lw_run and rotina._run >= max(1, cfg.hollow_run_times)
            and _com_a_quest_do_lw(rotina.ctx)):
        return False
    rotina.ctx.log.info("Hollow: chefe da última run morto e a quest do LW na lista; "
                        "volto pelo item e vou direto ao LW. As duas entregas ficam para o MDV.")
    return True


def soul_bell_para_o_hollow_junto(rotina: Any) -> None:
    """Em Stone City, a caminho da entrega do LW: a Soul Bell da entrega do Hollow.

    A da última run foi gasta na entrega da run anterior; garantir aqui poupa a
    segunda ida a Stone e a segunda chegada ao MDV (`buscar_em_stone`)."""
    if rotina._turn_in and rotina.cfg.exchange_sb:
        soul_bell.garantir(rotina)


def entregar_o_hollow_junto(rotina: Any, acao: Any, teto_do_teleporte: float) -> None:
    """No MDV, depois da entrega do LW: a do Hollow que ficou da última run."""
    if not rotina._turn_in:
        return
    ctx, cfg = rotina.ctx, rotina.cfg
    if (cfg.exchange_sb and soul_bell.quantas(ctx) == 0
            and not soul_bell.buscar_em_stone(rotina, teto_do_teleporte)):
        ctx.log.warning("Hollow: sem Soul Bell para entregar a quest do Hollow junto com a "
                        "do LW; ela fica para a próxima ida ao MDV.")
        return
    ctx.log.info("Hollow: entregando a quest do Hollow junto com a do LW.")
    entregar_o_hollow(rotina, acao)


# As runs do dia (usuário, 10/12/2026: "tem que descontar sim as quests que ja foram
# feitas"): o número marcado na aba é o do DIA. A líder começa a contagem pelas
# entregues hoje (mais a pendente) e publica; o membro, que não tem a quest, copia.
PROP_RUNS_DO_DIA = "runsDoDia"
# Quanto o membro espera a líder publicar as runs na largada. NÃO medido.
TETO_DAS_RUNS_DA_LIDER = 30.0
PASSO_DAS_RUNS_DA_LIDER = 0.5


def hollow_acabou(rotina: Any) -> bool:
    """Sem mais Hollow hoje: as runs marcadas já feitas, ou as 3 do jogo entregues."""
    ctx, cfg = rotina.ctx, rotina.cfg
    _alinhar_as_runs(rotina)
    if rotina._run >= max(1, cfg.hollow_run_times) and not rotina._turn_in:
        ctx.log.info("Hollow: as %s run(s) marcadas para hoje já foram feitas; não repito o "
                     "Hollow.", max(1, cfg.hollow_run_times))
        return True
    # Religada com a última quest pronta e a do LW na lista (11/12/2026): LW primeiro,
    # as duas entregas juntas no MDV (`entregar_o_hollow_junto`).
    if rotina._turn_in and direto_ao_lw(rotina):
        rotina._hollow_feito = True
        return True
    if not cfg.pegar_quests or rotina._turn_in or not limite_do_hollow(cfg):
        return False
    ctx.log.info("Hollow: as %s quests de hoje já foram feitas; não repito o Hollow.",
                 cfg.quests_feitas_hoje)
    return True


def _alinhar_as_runs(rotina: Any) -> None:
    ctx, cfg = rotina.ctx, rotina.cfg
    if not rotina._e_lider:
        fim = time.monotonic() + TETO_DAS_RUNS_DA_LIDER
        while (marca := CoordenadorDeGrupo.prop_of(rotina._lider, PROP_RUNS_DO_DIA)) is None:
            if time.monotonic() >= fim:
                return
            ctx.tick(PASSO_DAS_RUNS_DA_LIDER)
        if marca.isdigit() and int(marca) > rotina._run:
            ctx.log.info("Hollow: a líder já fez %s run(s) hoje; sigo a contagem dela.", marca)
            rotina._run = cfg.current_run = int(marca)
        return
    # Uma vez por sessão: o `join` de cada `run()` cria a equipe nova. Um booleano
    # ficava True na rotina reaproveitada ao religar (11/12/2026: run 0, uma run a mais).
    if cfg.pegar_quests and getattr(rotina, "_runs_alinhadas", None) is not rotina.equipe:
        rotina._runs_alinhadas = rotina.equipe
        _quest_pronta_na_largada(rotina)
        virar_o_dia(cfg)
        feitas = cfg.quests_feitas_hoje + (1 if rotina._turn_in else 0)
        if feitas > rotina._run:
            ctx.log.info("Hollow: %s run(s) de hoje já feitas (%s entregue(s)); conto daqui.",
                         feitas, cfg.quests_feitas_hoje)
            rotina._run = cfg.current_run = feitas
    rotina.equipe.set_prop(PROP_RUNS_DO_DIA, str(rotina._run))


def _quest_pronta_na_largada(rotina: Any) -> None:
    """Bot reaberto com a quest do Hollow já completa: é para entregar, não refazer."""
    ctx = rotina.ctx
    if (rotina._turn_in or not rotina._com_a_quest or not soul_bell.quantas(ctx)
            or dialogo_pela_memoria.pode_entregar(ctx, ID_DO_HOLLOW) is not True):
        return
    ctx.log.info("Hollow: a quest do Hollow já está completa; vou entregar.")
    rotina._turn_in = rotina.cfg.should_deliver_quest = True
    rotina._com_a_quest = False


def marcar(cfg: Any, quest: str) -> None:
    """Entregou a quest do LW ou da Super Skill hoje."""
    setattr(cfg, quest, hoje())


def ja_feita(ctx: Any, cfg: Any, quest: str) -> bool:
    """A quest do LW ou da Super Skill já entregue hoje por uma conta que pega quests.

    O jogo decide quando responde; sem leitura, vale a marca da última entrega.
    """
    if not cfg.pegar_quests:
        return False
    pelo_jogo = feita_pelo_jogo(ctx, quest)
    if pelo_jogo is False or (pelo_jogo is None and getattr(cfg, quest) != hoje()):
        return False
    marcar(cfg, quest)
    ctx.log.info("%s: a quest de hoje já foi feita (%s); não repito.", NOMES[quest],
                 "pelo jogo" if pelo_jogo else "pela marca")
    return True


def feita_pelo_jogo(ctx: Any, quest: str) -> bool | None:
    """Fora do que se pode aceitar e fora das quests em andamento = entregue hoje.

    `None` = sem leitura de uma das duas listas.
    """
    nome, quest_id = NO_JOGO[quest]
    aceitavel = dialogo_pela_memoria.pode_aceitar(ctx, nome)
    if aceitavel is not False:
        return None if aceitavel is None else False
    andamento = dialogo_pela_memoria.tem_a_quest(ctx, quest_id)
    return None if andamento is None else not andamento


# A RUN SEM O CHEFE MORTO NÃO CONTA (usuário, 10/12/2026). Ao vivo a corrida travou
# na porta, o chefe não morreu e a conta01 foi ao MDV entregar uma quest incompleta.
# Regra do jogo: a 2791 só fica completa com o chefe morto E uma Soul Bell na bolsa;
# medido na conta01 com 1 Soul Bell: `uiTaskCanFinishTask(2791)` "false" com o chefe
# vivo e "true" logo depois dele morrer. Interruptor: desligado, a run conta como antes.
REFAZER_SEM_O_CHEFE = True
ID_DO_HOLLOW = 2791
# Quantas vezes seguidas o time refaz o SSC antes de seguir como antes. NÃO medido.
REFACOES_DO_SSC = 2
PROP_VEREDITO_DO_SSC = "vereditoSsc"
# Quanto o membro espera o veredito da líder no fim da cave. NÃO medido: a líder
# fecha a cave quase junto com o time ("AT_SSC levou" com 2 s de diferença).
TETO_DO_VEREDITO = 120.0
PASSO_DO_VEREDITO = 0.5


def refazer_o_ssc(rotina: Any) -> bool:
    """Fim da cave: `True` = o chefe não morreu; o time refaz o SSC e a run não conta.

    Só a líder com a quest e com Soul Bell confere (sem a Soul Bell o jogo diz "não"
    com o chefe morto: aí é "não sei" e segue como antes). Ela publica o veredito com
    a run e a tentativa na chave; o membro espera a chave dele, e sem ela segue como
    antes. Quem chama fica em AT_SSC: a corrida recomeça do nó mais perto.
    """
    if not REFAZER_SEM_O_CHEFE:
        return False
    feitas = getattr(rotina, "_refeitas_do_ssc", 0)
    chave = f"{rotina._run}:{feitas}:"
    refazer = (_veredito_da_lider(rotina, feitas, chave) if rotina._e_lider
               else _esperar_o_veredito(rotina, chave))
    rotina._refeitas_do_ssc = feitas + 1 if refazer else 0
    if refazer:
        rotina.ctx.log.warning("Hollow: o chefe não morreu (a quest não ficou completa); "
                               "a run não conta e refaço o SSC (%s/%s).", feitas + 1, REFACOES_DO_SSC)
    return refazer


def _veredito_da_lider(rotina: Any, feitas: int, chave: str) -> bool:
    ctx, refazer = rotina.ctx, False
    if rotina._com_a_quest and not rotina._ajudante:
        sinos = soul_bell.quantas(ctx)
        pode = dialogo_pela_memoria.pode_entregar(ctx, ID_DO_HOLLOW) if sinos else None
        if pode is None:
            ctx.log.info("Hollow: não deu para conferir se o chefe morreu (Soul Bell na bolsa: "
                         "%s); sigo como antes.", sinos)
        elif pode is False and feitas >= REFACOES_DO_SSC:
            ctx.log.warning("Hollow: a quest segue incompleta depois de %s refeita(s); sigo "
                            "como antes.", feitas)
        refazer = pode is False and feitas < REFACOES_DO_SSC
    rotina.equipe.set_prop(PROP_VEREDITO_DO_SSC, chave + ("refazer" if refazer else "ok"))
    return refazer


def _esperar_o_veredito(rotina: Any, chave: str) -> bool:
    ctx, fim = rotina.ctx, time.monotonic() + TETO_DO_VEREDITO
    while time.monotonic() < fim:
        marca = CoordenadorDeGrupo.prop_of(rotina._lider, PROP_VEREDITO_DO_SSC) or ""
        if marca.startswith(chave):
            return marca.endswith("refazer")
        ctx.tick(PASSO_DO_VEREDITO)
    ctx.log.warning("Hollow: a líder não disse em %.0f s se o chefe morreu; sigo como antes.",
                    TETO_DO_VEREDITO)
    return False
