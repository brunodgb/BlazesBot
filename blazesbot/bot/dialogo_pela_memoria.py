"""Abrir o diálogo de um NPC pela MEMÓRIA (ClientGate), sem clique na cena 3D.

POR QUE EXISTE (usuário, 13/11/2026): o clique direito no NPC é posicional na
cena 3D -- depende da resolução, da câmera e de o personagem estar num ponto
exato; é por isso que cada NPC tinha um "ponto de falar" com precisão 0. O
`interact` do ClientGate dispara, de DENTRO do jogo, o mesmo evento que esse
clique dispara: basta o id do NPC, que sai da lista de entidades quando ele
está carregado (perto). Sem clique 3D não há enquadramento a acertar, e a
precisão de X e Y passa a valer só para a reserva por clique.

O link do diálogo continua sendo clicado por quem chama: o diálogo é interface
2D, achada por imagem, e não depende da posição do personagem.

DEPENDÊNCIA CRUZADA: mora em `bot/` porque serve a todos os ecossistemas -- o
Transport Fay (BC e HH, via `UIDoJogo._viajar_pelo_transporte`) e o Altar Stone
e o Skull Herald da BC (`bc/ui_service`, que pede o id por aqui). Veio de
`bc/ui_service._id_do_npc`. NÃO subiu: `hh/entrada._id_do_npc_entrada` e
`pcp/entrada._id_do_npc_entrada`, que escolhem o NPC por regra própria da cave.
O Hollow usa `viajar` (Panda e Transport Fay por `traffic:Station`), `quest` e
`fechar` (22/11/2026); o PCP usa `viajar_direto` e `viajar` nas pernas da
viagem a Cloud Island (27/11/2026). Mexer aqui mexe na BC, na HH, no Hollow e no PCP.
Mora fora de `ui_do_jogo.py` só porque aquele arquivo está no teto de linhas.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from ..core import espera, estrategias
from ..core.client_gate import USE_FAUSTO_LOGIC, clientgate_interagir, get_gate
from ..core.lista_de_entidades import ler as ler_entidades
from ..core.rota import distancia

# "O DIÁLOGO ABRIU?" PELA MEMÓRIA (pedido do usuário, 11/12/2026). Nos logs de
# medição: 1550 discordâncias imagem F / memória T contra 13 ao contrário, todas
# em transição (a memória chega antes). Ela já decidia a espera do interact
# (abaixo) e vetava o clique no link desde 31/10/2026. Responde com o cliente
# minimizado, onde a imagem diz "não sei". False = a imagem volta a decidir.
DIALOGO_PELA_MEMORIA = True


def aberto(ctx, pela_imagem: bool | None) -> bool | None:
    """A resposta de `UIDoJogo.dialogo_esta_aberto`: memória; `None` dela = imagem."""
    if not DIALOGO_PELA_MEMORIA:
        return pela_imagem
    try:
        pela_memoria = ctx.memory.dialog_open()
    except Exception:
        pela_memoria = None
    return pela_imagem if pela_memoria is None else pela_memoria


FOLGA_DO_LUGAR_DO_NPC = 2   # unidades do mapa


def id_do_npc(ctx, nome: str, lugar: tuple[int, int] | None = None) -> int | None:
    """Id de um NPC na lista de entidades, ou None. Com nome repetido, o mais perto
    (há uma "Floating Soul" em cada sala da CWC).

    `lugar`: para o NPC que vem SEM NOME (o portal da CWC, ao vivo, 19/12/2026).
    """
    try:
        entidades = ler_entidades(ctx.memory)
        eu = ctx.memory.position() or (0, 0)
        mesmos = [e for e in entidades if not e.jogador and e.nome.strip() == nome]
        if mesmos:
            return min(mesmos, key=lambda e: distancia(eu, (e.x, e.y))).id
        for e in entidades:
            if (lugar is not None and not e.jogador and not e.dono and not e.nome.strip()
                    and max(abs(e.x - lugar[0]), abs(e.y - lugar[1])) <= FOLGA_DO_LUGAR_DO_NPC):
                return e.id
        ctx.log.debug(
            "BC entidades: %d no total; exemplos=%s",
            len(entidades),
            [e.nome for e in entidades[:8]])
    except Exception:
        pass
    return None


def abrir(ui, nome_do_npc: str, o_que: str, limite: float) -> bool:
    """`interact` no NPC e o diálogo CONFERIDO aberto dentro de `limite` s.

    `ui` é o `UIDoJogo` da conta (dono da conferência do diálogo). False = não
    achou o NPC, o gate não está disponível ou o diálogo não abriu: o chamador
    segue pela reserva (encostar no ponto e clicar).
    """
    if not USE_FAUSTO_LOGIC:
        return False
    ctx = ui.ctx
    npc_id = id_do_npc(ctx, nome_do_npc)
    if npc_id is None:
        ctx.log.info("%s: %s não está na lista de entidades; vou pelo clique.",
                     o_que, nome_do_npc)
        return False
    # `core/estrategias`, UMA CHAVE POR NPC: um NPC longe demais para o
    # interact não tira o caminho dos outros. NPC fora da lista (acima) não
    # conta: o método nem chegou a ser tentado.
    est, chave = estrategias.da_conta(ctx.account_login), f"dialogo.pelo_interact.{nome_do_npc}"
    if not est.vale(chave):
        ctx.log.info("%s: interact em %s suspenso nesta conta; vou pelo clique.",
                     o_que, nome_do_npc)
        return False
    comeco = time.monotonic()
    gate, erro = get_gate(ctx.pid)
    if gate is None:   # gate ausente também não conta: o interact não foi tentado
        ctx.log.warning("%s: ClientGate indisponível (%s); vou pelo clique.",
                        o_que, erro)
        return False
    if clientgate_interagir(gate, ctx, npc_id, o_que):
        if ui._esperar_o_dialogo(limite) is True:
            # Uma linha por conversa (não por tentativa): é a prova, no log, de
            # que a viagem não passou pelo clique na cena 3D.
            ctx.log.info("%s: diálogo de %s aberto pela memória (npc_id=%s)",
                         o_que, nome_do_npc, npc_id)
            est.resultado(chave, True, time.monotonic() - comeco)
            return True
        ctx.log.info("%s: interact saiu e o diálogo de %s não abriu; vou pelo clique.",
                     o_que, nome_do_npc)
    est.resultado(chave, False, time.monotonic() - comeco)
    return False


# Prazo para a POSIÇÃO confirmar uma viagem pedida por comando. O teleporte do
# altar e o da Fay confirmam em ~0,4 s (medido 13/11/2026); estourou, quem
# chamou segue pela reserva (clicar no link do diálogo, que ficou aberto).
TETO_DA_VIAGEM_POR_COMANDO = 2.0
PASSO_DA_VIAGEM_POR_COMANDO = 0.05


# Quanto esperar o diálogo abrir entre o interact e o comando. Não é condição
# (o comando sai de qualquer jeito): o FaustoBot dá 100 ms fixos aqui; isto é o
# mesmo intervalo, saindo antes se o diálogo já abriu.
TETO_ENTRE_INTERACT_E_COMANDO = 0.3
PASSO_ENTRE_INTERACT_E_COMANDO = 0.03


def viajar(ui, nome_do_npc: str, comando: str, chegou: Callable[[], bool],
           o_que: str, desistir: Callable[[], bool] | None = None) -> bool:
    """Interact no NPC e, em seguida, o comando de viagem dele.

    É a ordem do `NpcTalker` do FaustoBot (Interact, 100 ms, comando), e o
    comando é o que o clique no link do diálogo dispara
    (`traffic:Station?from=A&to=B`): sem procurar o link por imagem. True só
    com `chegou` confirmando; em False o diálogo fica como está, para a reserva
    clicar no link.

    O QUE FOI MEDIDO NO ALTAR DA BC (14/11/2026), e por que a ordem é esta:
    - o comando SOZINHO, do ponto final da rota (224,44), não moveu o
      personagem em 2 s; do começo da cave, também não;
    - esperar o diálogo CONFERIDO antes do comando custou caro: o interact fez
      o personagem andar até (199,42) e a entrada no covil levou 9 s (eram 2 s
      com interact + clique no link).
    """
    ctx = ui.ctx
    if not USE_FAUSTO_LOGIC:
        return False
    npc_id = id_do_npc(ctx, nome_do_npc)
    gate, _erro = get_gate(ctx.pid) if npc_id is not None else (None, None)
    if gate is None or not clientgate_interagir(gate, ctx, npc_id, o_que):
        return False
    espera.ate(lambda: ctx.memory.dialog_open() is True, ctx=ctx,
               teto=TETO_ENTRE_INTERACT_E_COMANDO,
               passo=PASSO_ENTRE_INTERACT_E_COMANDO,
               o_que="dialogo_antes_do_comando")
    if viajar_direto(ctx, comando, chegou, o_que, desistir):
        ui.fechar_dialogo()
        return True
    ctx.log.warning("%s: interact + %s não moveu o personagem; vou pelo link",
                    o_que, comando)
    return False


def viajar_direto(ctx, comando: str, chegou: Callable[[], bool], o_que: str,
                  desistir: Callable[[], bool] | None = None) -> bool:
    """Só o comando de viagem, SEM interact e sem diálogo. True = `chegou`.

    Ainda SEM medição que prove de onde isto funciona sozinho: no altar da BC
    falhou do ponto final da rota (ver `viajar`). Fica para os lugares onde o
    log mostrar que funciona. False não é falha: quem chamou segue adiante.

    `desistir` encerra a espera antes do teto quando já se sabe que a viagem
    não vem (o rollback revelado pelo interact no altar da BC).
    """
    gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return False
    ok, _err = gate.send_command(comando, ctx=ctx)
    if ok and espera.ate(lambda: chegou() or (desistir is not None and desistir()),
                         ctx=ctx, teto=TETO_DA_VIAGEM_POR_COMANDO,
                         passo=PASSO_DA_VIAGEM_POR_COMANDO,
                         o_que="viagem_por_comando") and chegou():
        ctx.log.info("%s: viagem confirmada por %s", o_que, comando)
        return True
    return False


# QUEST E DIÁLOGO SEM CLIQUE (medido na conta01, 22/11/2026; `docs/LUA-DO-CLIENTE.md`,
# seção "NPC sem clique"). `task:TryAccept`/`TryFinish` é o link do diálogo: abre a
# janela da quest (`frmTaskEx`, `TaskID`); o botão dela, pela função da própria tela,
# aceita ou entrega. NUNCA `uiTaskAcceptTask(id)` direto: derrubou a conexão.
FECHAR_O_DIALOGO = ('local f = uiGetglobal("layWorld.frmTaskEx") if f then f:Hide() end '
                    'local d = uiGetglobal("layWorld.frmDialogerEx") if d then d:Hide() end')
BOTAO_DA_QUEST = ('layWorld_frmTaskEx_btAction_OnLClick('
                  'uiGetglobal("layWorld.frmTaskEx.btAction"))')
# Só VISÍVEL: o `Hide` do `fechar` deixa o `TaskID` antigo na janela, e o 2º aceite
# da mesma quest no mesmo cliente "via" a janela antes de ela abrir, apertava o botão
# cedo demais e a quest não entrava (conta01, 23/11/2026 02:17 e 19:05: "aberta" em
# 0,5 s, contra 0,8 s medidos da janela de verdade).
TASK_ID_DA_JANELA = ('(function() local f = uiGetglobal("layWorld.frmTaskEx") '
                     'return f:getVisible() and f:Get("TaskID") end)()')
QUEST_NA_LISTA = ("(function() for _, r in pairs(uiTaskGetTaskList() or {{}}) do "
                  "for _, t in pairs(r) do if t.Id == {id} then return 1 end end end "
                  "return 0 end)()")
# Busca literal (4º argumento) do nome na lista do que se pode aceitar (texto rico).
PODE_ACEITAR = ("(function() local s = uiTaskGetCanAcceptTaskInfo() or '' "
                "return string.find(s, '{nome}', 1, true) and 1 or 0 end)()")
# Contador do jogo (`LimitPerDay={Max,Current}`, medido "0/3" na conta01, 23/11/2026):
# só existe com a quest NA LISTA. "x" = na lista sem limite; "-" = fora da lista.
# Retorno curto (o limite do `lua_value` é 254 caracteres).
FEITAS_HOJE = ("(function() for _, r in pairs(uiTaskGetTaskList() or {{}}) do "
               "for _, t in pairs(r) do if t.Id == {id} then local l = t.LimitPerDay "
               "return l and (l.Current .. '/' .. l.Max) or 'x' end end end return '-' end)()")
# A janela da quest abriu 0,8 s depois do TryAccept, e a lista mudou antes de 1 s
# depois do botão (conta01, 22/11/2026).
TETO_DA_JANELA_DE_QUEST = 2.0
TETO_DA_LISTA_DE_QUESTS = 2.0
PASSO_DA_QUEST = 0.1
# Voltas de `PASSO_DA_QUEST` entre um aperto e outro do botão da janela de quest
# (~0,4 s). NÃO medido: a janela da entrega levou ~0,8 s para se desenhar depois do
# `TryFinish` (vídeo, 28/11/2026).
VOLTAS_ENTRE_APERTOS = 4


def fechar(ctx) -> bool:
    """Fecha o diálogo do NPC e a janela de quest SEM clique (`CloseDialog` do FaustoBot)."""
    gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
    return gate is not None and gate.run_lua(FECHAR_O_DIALOGO, ctx=ctx)[0]


def tem_a_quest(ctx, quest_id: int) -> bool | None:
    """A quest está na lista de quests do personagem? `None` = sem leitura."""
    gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return None
    valor, _erro = gate.lua_value(QUEST_NA_LISTA.format(id=quest_id), ctx=ctx)
    return None if valor not in ("0", "1") else valor == "1"


def pode_entregar(ctx, quest_id: int) -> bool | None:
    """O objetivo da quest está cumprido (`uiTaskCanFinishTask`)? `None` = sem leitura."""
    gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return None
    valor, _erro = gate.lua_value(f"tostring(uiTaskCanFinishTask({quest_id}))", ctx=ctx)
    return None if valor not in ("true", "false") else valor == "true"


def pode_aceitar(ctx, nome_da_quest: str) -> bool | None:
    """A quest está na lista do que ainda se pode aceitar (`uiTaskGetCanAcceptTaskInfo`)?

    A quest diária feita hoje SAI dessa lista, e a em andamento também (medido em
    4 contas, 05/12/2026). `None` = sem leitura.
    """
    gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return None
    valor, _erro = gate.lua_value(PODE_ACEITAR.format(nome=nome_da_quest), ctx=ctx)
    return None if valor not in ("0", "1") else valor == "1"


def feitas_hoje(ctx, quest_id: int) -> tuple[int, int] | None:
    """(feitas, máximo) do dia, lido do jogo. `None` = sem leitura ou quest fora da lista."""
    gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return None
    valor, _erro = gate.lua_value(FEITAS_HOJE.format(id=quest_id), ctx=ctx)
    feitas, _, maximo = (valor or "").partition("/")
    return (int(feitas), int(maximo)) if feitas.isdigit() and maximo.isdigit() else None


def quest(ui, nome_do_npc: str, quest_id: int, entregar: bool, o_que: str) -> bool:
    """Pega (ou entrega) a quest pela memória. True = a lista de quests confirmou.

    Já com a quest (pegar) ou já sem ela (entregar): nada a fazer, True. False =
    sem gate, NPC fora da lista ou a lista não confirmou: quem chamou segue pela
    reserva (clique na opção e no botão).
    """
    ctx = ui.ctx
    antes = tem_a_quest(ctx, quest_id)
    if antes is None:
        return False
    if antes is not entregar:
        ctx.log.info("%s: quest %s %s; nada a fazer.", o_que, quest_id,
                     "já entregue" if entregar else "já na lista")
        return True
    npc_id = id_do_npc(ctx, nome_do_npc)
    gate, _erro = get_gate(ctx.pid) if npc_id is not None else (None, None)
    if gate is None or not clientgate_interagir(gate, ctx, npc_id, o_que):
        return False
    espera.ate(lambda: ctx.memory.dialog_open() is True, ctx=ctx,
               teto=TETO_ENTRE_INTERACT_E_COMANDO, passo=PASSO_ENTRE_INTERACT_E_COMANDO,
               o_que="dialogo_antes_da_quest")
    acao = "TryFinish" if entregar else "TryAccept"
    gate.send_command(f"task:{acao}?id={quest_id}&npc={npc_id}", ctx=ctx)
    def na_janela() -> bool:
        return gate.lua_value(TASK_ID_DA_JANELA, ctx=ctx)[0] == str(quest_id)

    janela = espera.ate(na_janela, ctx=ctx, teto=TETO_DA_JANELA_DE_QUEST,
                        passo=PASSO_DA_QUEST, o_que="janela_da_quest")
    # O PORQUÊ DA FALHA vai para o log (23/11/2026: o aceite falhou na conta01 sem
    # dizer se a janela não abriu ou se o botão não pegou).
    ctx.log.debug("%s: quest %s, janela da quest %s", o_que, quest_id,
                  "aberta" if janela else "NÃO abriu")
    # O BOTÃO SE REAPERTA até a lista confirmar (28/11/2026): a entrega da troca de
    # coragem nunca confirmou pela memória. No vídeo da conta01, o botão saiu às
    # 16:47:50.385 e a janela "Accomplish" só se desenhou por volta de 51.2 -- o
    # aperto único caía antes dela, e o clique de reserva custava mais ~2,5 s.
    volta = [0]

    def apertar() -> None:
        volta[0] += 1
        if (volta[0] - 1) % VOLTAS_ENTRE_APERTOS == 0 and na_janela():
            gate.run_lua(BOTAO_DA_QUEST, ctx=ctx)

    feito = espera.ate(lambda: tem_a_quest(ctx, quest_id) is not entregar, ctx=ctx,
                       teto=TETO_DA_LISTA_DE_QUESTS, passo=PASSO_DA_QUEST,
                       o_que="lista_de_quests", agir=apertar if janela else None)
    fechar(ctx)
    ctx.log.info("%s: quest %s %s pela memória (%s): antes=%s, depois=%s.", o_que,
                 quest_id, "entregue" if entregar else "pega",
                 "confirmada" if feito else "NÃO confirmada",
                 "com" if antes else "sem", "com" if bool(feito) != entregar else "sem")
    return bool(feito)
