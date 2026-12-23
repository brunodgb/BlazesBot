"""VOLTAR PARA STONE CITY por item — Guild Token primeiro, Return Charm depois.

DEPENDÊNCIA CRUZADA (21/10/2026): nasceu em `bot/bc/vendor.py` (VendorBC), para a
venda da BC; subiu para cá quando a HH também precisou — a largada fora da rota
(usuário: *"caso não esteja dentro da rota quando começa a função, usar o Guild
Token ou o Return Charm"*). Quem usa: `JanelaDeVenda.voltar_para_a_cidade`
(`bot/vendedor.py`), herdado pela BC e pela HH. O que NÃO subiu: o Rich Man e a
compra da pedra, que são da rota da BC.

Mexer aqui mexe nas duas caves.
"""
from __future__ import annotations

import time

from ..core import diario, espera
from ..core.bolsa_pela_memoria import estado_do_item, usar_pelo_nome
from ..core.client_gate import USE_FAUSTO_LOGIC
from . import caminho_do_jogo
from .vendedor import (
    ESPERA_ENTRE_TENTATIVAS_DE_RETORNO,
    RECARGA_GUILD_TOKEN,
    TENTATIVAS_DA_PEDRA,
    TENTATIVAS_DO_TOKEN,
)

# `ESPERA_ENTRE_TENTATIVAS_DE_RETORNO` virou TETO por tentativa: 1 s cego e
# depois confere a chegada a cada 0,25 s, saindo no instante em que está em
# Stone City (usuário, 21/11/2026). Antes eram os 8 s inteiros parado: o log de
# 21/11 01:09 mostra ~7 s sem fazer nada depois do Guild Token.
ESPERA_CEGA_DO_RETORNO = 1.0
PASSO_DA_CHEGADA_DO_RETORNO = 0.25

# O GUILD TOKEN EM RECARGA, DITO PELO JOGO (30/11/2026). Com o token em recarga
# o bot apertava as 4 tentativas (8 s cada) antes da pedra: 26 de 94 retornos de
# 28 a 30/11 perderam ~32 s assim (log de dev). A máscara de recarga do item
# (`core/bolsa_pela_memoria.estado_do_item`) diz isso antes de apertar. Não é a
# "contagem" interna que o usuário mandou não esperar (23/11): é o próprio jogo.
# Só pula o token quando o ACHOU na bolsa, a recarga dele não acaba dentro das
# tentativas (2 de 94 retornos chegaram pelo token na 2ª, no fim da recarga) e há
# pedra na bolsa (a conta02 estava com 0). Fora disso, tenta como antes.
RECARGA_DO_TOKEN_PELA_MEMORIA = True
# SEM TECLA (pedido do usuário, 11/12/2026): o item sai pelo jogo
# (`uiItemReleaseItem`, `core/bolsa_pela_memoria.usar_pelo_nome`), e a tecla vira
# reserva: item não achado, gate ausente ou uso que não levou a Stone City. Não
# medido ao vivo para o token nem para o charm (a Teleport Stone do PCP usa o
# mesmo caminho). False = só a tecla, como antes.
RETORNO_PELO_JOGO = True
NOME_DO_GUILD_TOKEN = "Guild Token"
NOME_DA_PEDRA_DE_RETORNO = "Stone City Return Charm"
# A recarga GLOBAL (~1 s depois de qualquer skill ou item; série da conta09,
# 30/11/2026) aparece no token também: relê até ela passar.
TETO_DA_RECARGA_GLOBAL = 1.5
PASSO_DA_RECARGA_GLOBAL = 0.3
# Máscara em 1 pode ser "indisponível", não "acabou de usar": a skill 201 da
# conta09 ficou em 1 a série inteira (30/11/2026). Daí para cima, não se sabe.
MASCARA_INDISPONIVEL = 0.99


def _token_em_recarga(ctx) -> bool:
    """True = vale pular o token: o jogo o mostra com recarga que não acaba nas
    tentativas, e há pedra na bolsa. A recarga é ~10 min (`RECARGA_GUILD_TOKEN`;
    conta01 30/11: falhou 610 s depois do uso, saiu aos 619 s)."""
    if not RECARGA_DO_TOKEN_PELA_MEMORIA:
        return False
    lido = None

    def pronto() -> bool:
        nonlocal lido
        lido = estado_do_item(ctx, NOME_DO_GUILD_TOKEN)
        return lido is None or lido[1] <= 0

    espera.ate(pronto, ctx=ctx, teto=TETO_DA_RECARGA_GLOBAL,
               passo=PASSO_DA_RECARGA_GLOBAL, o_que="retorno_a_cidade.recarga_do_token")
    ctx.log.debug("Guild Token pelo jogo (quantidade, recarga): %s", lido)
    if lido is None or lido[0] == 0 or not 0 < lido[1] < MASCARA_INDISPONIVEL:
        return False
    falta = lido[1] * RECARGA_GUILD_TOKEN
    if falta <= TENTATIVAS_DO_TOKEN * ESPERA_ENTRE_TENTATIVAS_DE_RETORNO:
        return False
    pedras = estado_do_item(ctx, NOME_DA_PEDRA_DE_RETORNO)
    if not pedras or pedras[0] == 0:
        return False
    ctx.log.info("O Guild Token ainda está recarregando (faltam uns %s s). Vou direto "
                 "para a pedra de retorno.", round(falta))
    return True


def tem_como_voltar(ctx) -> bool:
    """Há como tentar o retorno: tecla de token ou de pedra, ou o item pelo jogo."""
    k = ctx.settings.keys
    return bool(k.guild_token or k.stone_charm or (RETORNO_PELO_JOGO and USE_FAUSTO_LOGIC))


def voltar(janela) -> bool:
    """Teleporta para Stone City. Guild Token primeiro, pedra depois.

    `janela` é a `JanelaDeVenda` da conta: dá o `ctx`, o `nav` e guarda o uso do
    token e as pedras gastas.

    Os dois são ITENS, e item exige estar A PÉ: montado o jogo simplesmente
    ignora a tecla, sem avisar. Era assim que o bot "usava" a pedra e
    continuava no mesmo lugar.

    Não confundir com o teleporte por NPC (Transport Fay), que funciona montado
    -- ali é diálogo, não item.
    """
    ctx = janela.ctx
    k = ctx.settings.keys

    if not janela.nav.ensure_dismounted(timeout=6.0):
        ctx.log.warning("Não desmontei; o item de retorno seria ignorado")

    pelo_jogo = RETORNO_PELO_JOGO and USE_FAUSTO_LOGIC
    if not tem_como_voltar(ctx):
        ctx.log.warning(
            "Nenhuma tecla de retorno configurada (Guild Token nem pedra); "
            "não há como chegar a Stone City.")
        return False

    # =================================================================
    # O DESTINO É CONFERIDO, NÃO PRESUMIDO
    # =================================================================
    #
    # A versão anterior confirmava o teleporte pelo SALTO DE POSIÇÃO e
    # devolvia True para qualquer salto -- inclusive um que caísse em outro
    # lugar. E o retorno era IGNORADO pelo chamador (`self.voltar_para_a_
    # cidade()` sem `if`). Fora de Stone City o `travel_to_vendor` procurava
    # o Rich pelo painel de arredores, não achava, e o personagem ficava
    # andando em laço -- o sintoma relatado em 18/08/2026.
    #
    # Agora quem decide é `esta_em_stone_city`, conferida DEPOIS DE CADA USO do
    # item.
    #
    # RESSALVA REGISTRADA A PEDIDO: essa função é COORDENADA **OU** NOME, e
    # o nome é a leitura com oito episódios de travamento registrados em
    # `bot/bc/localizacao.py` (o cliente às vezes não reescreve o campo ao
    # sair da instância). Reutilizá-la aqui foi decisão do usuário, e é
    # defensável -- o teleporte é troca de mapa de verdade, que é justamente
    # o que reescreve o campo. Mas se o laço voltar, é o PRIMEIRO lugar a
    # olhar.
    # A ZONA DITA PELO JOGO MANDA (28/11/2026, `caminho_do_jogo.em_stone_city`): o
    # Guild Token da conta01 pousou em Stone (~(241,-477), fora da caixa) com o nome
    # preso em 'Moon Dragon Village', e o bot apertou o token mais 3 vezes e gastou
    # o Return Charm; a conta02 em Wei's Village "já estava" em Stone pela caixa.
    def em_stone() -> bool:
        return caminho_do_jogo.em_stone_city(ctx)

    def chegou() -> bool:
        if em_stone():
            ctx.log.info("Cheguei em Stone City (posição %s, nome %r)",
                         ctx.memory.position(), ctx.memory.location())
            return True
        return False

    if chegou():
        return True

    # Token PRIMEIRO e SEM consultar a recarga interna. Decisão do usuário:
    # "não deve esperar pois às vezes pode ter ocorrido uma falha na
    # contagem". Apertar na recarga não faz nada além de gastar o tempo da
    # tentativa, e o item não é consumido -- então tentar é barato.
    tentativas = []
    if ((k.guild_token or pelo_jogo)
            and not ((k.stone_charm or pelo_jogo) and _token_em_recarga(ctx))):
        tentativas += [(NOME_DO_GUILD_TOKEN, k.guild_token)] * TENTATIVAS_DO_TOKEN
    if k.stone_charm or pelo_jogo:
        tentativas += [(NOME_DA_PEDRA_DE_RETORNO, k.stone_charm)] * TENTATIVAS_DA_PEDRA

    usou_a_pedra = pedra_pela_tecla = False
    feitas = 0
    comando_sem_efeito: set[str] = set()   # usou pelo jogo e não chegou: vai pela tecla
    sem_o_item: set[str] = set()           # o jogo leu a bolsa e o item não está lá
    for numero, (nome_do_item, tecla) in enumerate(tentativas, 1):
        ctx.raise_if_stopped()
        if nome_do_item in sem_o_item:
            continue
        usado = (usar_pelo_nome(ctx, nome_do_item)
                 if pelo_jogo and not (tecla and nome_do_item in comando_sem_efeito)
                 else None)
        if usado is False:
            ctx.log.info("Retorno: o jogo não mostra %s na bolsa; não uso.", nome_do_item)
            sem_o_item.add(nome_do_item)
            continue
        if usado is None and not tecla:
            continue   # sem gate e sem tecla: nada a fazer nesta tentativa
        feitas += 1
        if nome_do_item == NOME_DO_GUILD_TOKEN:
            janela._guild_token_usado_em = time.time()
        else:
            janela._pedras_gastas += 1
            usou_a_pedra = True
            pedra_pela_tecla = pedra_pela_tecla or usado is None
        ctx.log.info("Retorno %s/%s: usando o %s %s", numero, len(tentativas), nome_do_item,
                     "pelo jogo (sem tecla)" if usado else f"pela tecla {tecla}")
        if not usado:
            ctx.press(tecla)
        ctx.tick(ESPERA_CEGA_DO_RETORNO)
        espera.ate(em_stone, ctx=ctx,
                   teto=ESPERA_ENTRE_TENTATIVAS_DE_RETORNO - ESPERA_CEGA_DO_RETORNO,
                   passo=PASSO_DA_CHEGADA_DO_RETORNO, o_que="retorno_a_cidade.chegada")
        if chegou():
            return True
        if usado:
            comando_sem_efeito.add(nome_do_item)

    # =================================================================
    # A PEDRA FALHOU ⇒ É DIAGNÓSTICO, NÃO AZAR
    # =================================================================
    #
    # Palavra do usuário: a pedra NÃO tem recarga e é garantida, basta ter
    # sido comprada. Então usá-la e não chegar em Stone City só tem duas
    # explicações -- estoque zerado ou TECLA CONFIGURADA ERRADA --, e as duas
    # exigem intervenção. Repetir em silêncio esconderia um erro de
    # configuração.
    pos, nome = ctx.memory.position(), ctx.memory.location()
    pedras = estado_do_item(ctx, NOME_DA_PEDRA_DE_RETORNO) if usou_a_pedra else None
    if pedras is not None and pedras[0] == 0:
        ctx.log.error(
            "Usei a pedra de retorno e NÃO cheguei em Stone City: o jogo não mostra "
            "nenhuma %s na bolsa. Compre mais (posição %s, nome %r).",
            NOME_DA_PEDRA_DE_RETORNO, pos, nome)
    elif pedra_pela_tecla:
        ctx.log.error(
            "Usei a pedra de retorno %s vez(es) e NÃO cheguei em Stone City "
            "(posição %s, nome %r). A pedra não tem recarga: provável TECLA "
            "DE RETORNO CONFIGURADA ERRADA, ou estoque zerado. Confira a aba "
            "Teclas desta conta.", TENTATIVAS_DA_PEDRA, pos, nome)
    elif usou_a_pedra:
        ctx.log.error(
            "Usei a pedra de retorno pelo jogo e NÃO cheguei em Stone City (posição "
            "%s, nome %r): em combate, montado ou o item não pegou.", pos, nome)
    else:
        ctx.log.error(
            "Fiz %s de %s tentativas de retorno e não cheguei em Stone City "
            "(posição %s, nome %r). Sem tecla e sem o item pelo jogo, nada é tentado.",
            feitas, len(tentativas), pos, nome)
    diario.registrar_evento(
        ctx.account_login, "acao-sem-efeito",
        f"retorno para Stone City falhou em {feitas} tentativas"
        + ("; pedra usada (suspeita de tecla errada)" if pedra_pela_tecla else ""),
        pos, nome,
    )
    return False
