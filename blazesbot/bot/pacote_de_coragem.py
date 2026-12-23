"""Usar os `package_courage` da bolsa: clique DIREITO no ícone de cada um.

=========================================================================
DEPENDÊNCIA CRUZADA (22/10/2026) -- QUEM USA, DE ONDE VEIO, O QUE NÃO SUBIU
=========================================================================

Nasceu em `bot/bc/routine.py` (`_usar_package_courage`, pós-boss do BC) e subiu
para `bot/` quando o PCP precisou do MESMO gesto. Quem usa:

  * BC  -- `BossRushRoutine._do_boss`, pós-boss e a pé, SEM condição (sempre abre).
  * PCP -- `PCPRoutine._do_preparar_dentro`, SÓ com `PCPConfig.usar_pacote_de_coragem`
           marcada; desmarcada, o pacote fica na bolsa.

Mexer aqui mexe nos dois. O destino é `bot/` e não `core/` porque o módulo fala
com o `BotContext` (tecla, clique postado, memória, parada) -- decisão pelos
imports, como manda o CLAUDE.md. NÃO subiu: a ordem dentro de cada rotina (o BC
cata o loot do chão ANTES; o PCP usa depois da cura e dos buffs) e a decisão de
usar ou não, que é de cada ecossistema. Quem não usar o pacote por escolha
nunca chama esta função.

O contador comum de pacotes abertos (`core/stats_diarias.registrar_pacotes`) é
gravado AQUI, então vale para os dois sem que nenhum precise lembrar.

=========================================================================
O GESTO
=========================================================================

Abre o inventário com a tecla JÁ configurada (`keys.inventory`), acha TODOS os
`package_courage` na tela por template em COR e clica com o botão DIREITO no
centro de cada um -- o jogo usa o item e ele some da bolsa. É um COMPLEMENTO do
fluxo, nunca derruba a run. O personagem tem de estar A PÉ: montado, o jogo
IGNORA o uso de item sem devolver erro nenhum.

UM PACOTE POR SLOT (fato do usuário, 26/10/2026): o Package of Courage NÃO
empilha. Cada ícone achado é um pacote, então a contagem de matches é a de
pacotes, sem ler quantidade nem tratar pilha; não há nada a fazer por dúvida
sobre empilhamento.

UMA CAPTURA, TODOS OS CLIQUES. No inventário os slots NÃO se mexem: usar um item
não faz os outros subirem, então as coordenadas colhidas numa captura continuam
válidas durante a rajada inteira. Quem desloca slot é a GRADE DE VENDA do NPC,
que é outra coisa. O laço é: captura, clica em todos, reconfere capturando de
novo; ainda achou, repete; não achou, acabou.

O CASAMENTO É EM COR. O ícone é pequeno (27x33 px) e a bolsa está cheia de
ícones de mesma forma em cores diferentes: em cinza eles marcam até 0.99 contra
o template e passam por qualquer limiar que ainda aceite o item verdadeiro; em
cor ficam em 0.88 ou menos, e o item real fica em 0.97 para cima.

TRÊS TRAVAS, DA MAIS FORTE PARA A MAIS FRACA. A busca varre a janela INTEIRA (a
bolsa pode ser arrastada para qualquer canto), então um falso positivo é possível
fora dela, e fora dela o clique direito cai na cena 3D, que neste jogo FAZ O
PERSONAGEM ANDAR:

  1. BOLSA ABERTA, pelo JOGO (`frmItemEx:getVisible()`), ANTES do clique. Quando a leitura
     não responde neste cliente, o passo segue -- avisando que segue às cegas.
  2. POSIÇÃO, entre um clique e o seguinte. Mudou de lugar = caiu no chão: para.
  3. PROGRESSO, por rodada. Se a contagem de matches não cai depois de uma
     rajada, aquela rajada não usou nada; duas dessas e desiste.
"""
from __future__ import annotations

import time
from pathlib import Path

from ..core import (
    bolsa_pela_memoria,
    diario,
    espera,
    janelas_da_ui,
    stats_diarias,
    vision,
)

# O template (o arquivo em `data/templates/item/`). Foi renomeado de
# `packege_courage` (grafia errada) para `package_courage` a pedido do usuário.
TEMPLATE_PACKAGE_COURAGE = "package_courage.png"

# PELO JOGO (12/12/2026): os pacotes pelo TableId e `Local_Item_UseItemDispatcher:Use`, sem abrir a
# bolsa nem capturar. Catálogo do jogo: 10312 "(2)", 10313 "(5)", 13235 "(x30)",
# 13236 "(x15)". O template casa 1,000 com o ícone `ic_it045`, que é do (2) E do
# (x30): a imagem não distingue os dois, o TableId sim. O template fica de reserva.
USAR_PELO_JOGO = True
PACOTES_DE_COURAGE = (10312, 10313, 13235, 13236)

# Rodadas de "procurar -> clicar em todos -> reconferir". Uma captura, todos os
# cliques; se numa rodada não achar mais nenhum item, para antes.
RODADAS_DE_USO_DO_PACKAGE = 5

# Se a captura do inventário vier preta/None por estas vezes seguidas, NÃO é
# "sumiu" -- é "não consegui ver". Abandona sem confirmar e segue o fluxo
# normal (Q7 do grilling).
CAPTURAS_INVALIDAS_PACKAGE = 3

# Limiar do casamento EM COR do ícone do item. Remedido com o template atual
# (`package_courage.png`, 27x33, recortado à mão e SEM PERDA):
#
#   item VERDADEIRO com ruído e variação de brilho ..... 0.971 a 0.999
#   item de MESMA FORMA e cor diferente (matiz girado) . 0.583 a 0.878
#
# Sobra um vão limpo entre 0.88 e 0.97, e 0.92 fica no meio dele. Em cinza esse
# vão não existe (os mesmos distratores marcam 0.932 a 0.989): por isso
# `load_color` + `colorido=True`.
LIMIAR_DO_PACKAGE_EM_COR = 0.92

# Quanto esperar a bolsa CONFIRMAR que abriu, lendo a memória. `bag_open()` é uma
# leitura de ponteiro, não de imagem. ERA 2.0, E OS DOIS SEGUNDOS ERAM GASTOS
# INTEIROS, TODA RUN (medido: `bag_open()` nunca respondeu True neste cliente). A
# trava continua porque vale de graça SE a leitura voltar a funcionar, mas não se
# paga esperar por ela: as travas 2 e 3 é que seguram o passo. Desde 12/12/2026 a
# pergunta é ao jogo (`_bolsa_aberta`), que responde; o teto não foi remedido.
SEGUNDOS_ESPERANDO_A_BOLSA = 0.2

# De quanto em quanto tempo perguntar se a bolsa já abriu. A leitura custa
# microssegundos; esperar às cegas é que era caro.
PASSO_DA_ESPERA_DA_BOLSA = 0.050

# Depois que a MEMÓRIA confirma a bolsa aberta, o quanto esperar o DESENHO dela:
# o estado muda antes de a janela estar pintada, e capturar no meio da pintura faz
# o template não casar. Também é a espera antes de cada reconferência -- ali ela
# cobre o item SUMINDO da bolsa depois do uso.
ASSENTAMENTO_DA_BOLSA = 0.140

# 1ª OLHADA VAZIA NÃO É "NÃO TEM" (13/10/2026): no PC fraco de um amigo, 3 runs
# seguidas abriram a bolsa e ~0,6 s depois concluíram "nenhum package" com UM
# quadro; a 4ª achou 2. A bolsa ainda estava sendo desenhada. Na 1ª rodada, quadros
# novos até o item aparecer. PROVISÓRIO.
TETO_DA_PRIMEIRA_OLHADA_DO_PACKAGE = 1.5

# Entre um clique direito e o seguinte. Curto porque os cliques vão POSTADOS na
# mesma fila (FIFO) e o jogo os processa na ordem enviada; existe para não emendar
# dois cliques no mesmo milissegundo.
ENTRE_CLIQUES_NO_PACKAGE = 0.050

# Depois de fechar o inventário. Nada depende deste tempo: é só o mínimo para a
# tecla não emendar na próxima ação.
DEPOIS_DE_FECHAR_A_BOLSA = 0.050

# Logins que já tiveram o quadro da bolsa guardado nesta sessão: UM por conta.
_QUADRO_SALVO: set[str] = set()


def _esperar_o_package(ctx, template) -> list:
    """1ª rodada sem item: pergunta com capturas novas até
    `TETO_DA_PRIMEIRA_OLHADA_DO_PACKAGE` -- a bolsa pode estar sendo
    desenhada. Nada aparecendo, guarda UM quadro por sessão em
    `logs/package/`: bolsa com mais itens que a tela mostra também dá 0."""
    achados: list = []
    visto: list = []

    def _apareceu() -> bool:
        quadro = vision.capture_window(ctx.hwnd)
        if vision.frame_is_blank(quadro):
            return False
        visto[:] = [quadro]
        achados[:] = vision.find_all_templates(
            quadro, template, threshold=LIMIAR_DO_PACKAGE_EM_COR,
            colorido=True)
        return bool(achados)

    desfecho = espera.ate(pergunta=_apareceu, ctx=ctx,
                          teto=TETO_DA_PRIMEIRA_OLHADA_DO_PACKAGE,
                          passo=PASSO_DA_ESPERA_DA_BOLSA,
                          o_que="package_na_bolsa")
    if achados:
        ctx.log.info("package_courage apareceu na bolsa depois de %.2f s",
                     desfecho.segundos)
    elif visto and ctx.account_login not in _QUADRO_SALVO:
        _QUADRO_SALVO.add(ctx.account_login)
        import cv2
        arquivo = (Path("logs") / "package"
                   / f"{time.strftime('%Y%m%d-%H%M%S')}-{ctx.account_login}.png")
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        if cv2.imwrite(str(arquivo), visto[0]):
            ctx.log.info("Nenhum package_courage em %.1f s; quadro da bolsa "
                         "em %s", desfecho.segundos, arquivo)
    return achados


def _bolsa_aberta(ctx) -> bool:
    """A bolsa está na tela, pelo jogo (`frmItemEx:getVisible()`, medido 5/5 em
    30/11/2026 no deletador). `bag_open()` nunca respondeu True neste cliente."""
    return janelas_da_ui.visivel_pelo_jogo(ctx, "layWorld.frmItemEx") is True


def _abrir_a_bolsa(ctx, tecla: str) -> None:
    """Abre o inventário com a `tecla`, a menos que ele já esteja aberto.

    Já aberto: não reabre (evitaria fechar sem querer), mas o chamador SEMPRE
    fecha no fim. Trava 1: a bolsa abriu mesmo? `_bolsa_aberta` junta
    "fechada" e "não consegui ler" (as duas dão False), então a espera é o que
    separa as duas na prática; nos dois casos o passo segue, mas o log diz que
    segue às cegas. NÃO HÁ ESPERA FIXA depois da tecla: este laço PERGUNTA.
    """
    if _bolsa_aberta(ctx):
        ctx.log.info("Inventário já está aberto; usando package_courage sem reabrir")
        return
    ctx.log.info("Abrindo o inventário para usar o(s) package_courage")
    ctx.press(tecla)
    limite = time.time() + SEGUNDOS_ESPERANDO_A_BOLSA
    while time.time() < limite:
        ctx.raise_if_stopped()
        if _bolsa_aberta(ctx):
            return
        ctx.tick(PASSO_DA_ESPERA_DA_BOLSA)
    ctx.log.warning(
        "Não consegui confirmar pela memória que a bolsa abriu em "
        "%.0fs. Sigo, mas sem essa garantia: se a tecla de inventário "
        "não pegou, o que está na tela é a cena 3D e qualquer match é "
        "falso.", SEGUNDOS_ESPERANDO_A_BOLSA)


def _clicar_em_todos(ctx, centros: list, posicao_inicial) -> str | None:
    """Clique direito em cada centro. Devolve o motivo de parar, ou `None`.

    Trava 2: a posição é conferida a CADA clique (microssegundos), não só no fim
    da rajada -- é o que impede os cliques restantes de empurrarem o personagem
    para mais longe depois do primeiro que caiu no chão.
    """
    for alvo in centros:
        ctx.right_click(alvo)
        ctx.tick(ENTRE_CLIQUES_NO_PACKAGE)
        agora = ctx.memory.position()
        if (posicao_inicial is not None and agora is not None
                and agora != posicao_inicial):
            motivo = (f"o clique em {alvo} moveu o personagem de "
                      f"{posicao_inicial} para {agora} -- caiu no CHÃO, não "
                      "num item")
            ctx.log.error("PARANDO o uso do package_courage: %s", motivo)
            diario.registrar_evento(
                ctx.account_login, "package-clique-no-chao",
                motivo, agora, ctx.memory.location())
            return motivo
    ctx.park_cursor()  # sai do slot antes da próxima olhada
    return None


def _contar_os_abertos(ctx, abertos: int) -> int:
    """Grava no contador comum do dia e devolve `abertos`. Nunca levanta."""
    if abertos > 0:
        try:
            stats_diarias.registrar_pacotes(stats_diarias.chave(ctx.account), abertos)
        except Exception as exc:
            ctx.log.warning("Não gravei o contador de pacotes de Courage: %s", exc)
    return abertos


def usar_os_pacotes_de_coragem(ctx) -> int:
    """Usa TODOS os `package_courage`, pelo jogo primeiro. Devolve quantos abriu.

    Pelo jogo (`_usar_pelo_jogo`): sem bolsa, sem imagem, pelo TableId. Sem
    leitura, ou com pacote sobrando, a imagem (`_usar_pela_imagem`) faz o resto.
    """
    feito = _usar_pelo_jogo(ctx)
    if feito is not None and not feito[1]:
        return feito[0]
    return (feito[0] if feito else 0) + _usar_pela_imagem(ctx)


def _usar_pelo_jogo(ctx) -> tuple[int, bool] | None:
    """`(usados, sobrou)` pelo `Local_Item_UseItemDispatcher:Use`; `None` = sem leitura.

    Espera o pacote cair na bolsa até `TETO_DA_PRIMEIRA_OLHADA_DO_PACKAGE`
    (depois do boss ele aparece em ~0,5 s). A prova do efeito vai ao log: os
    pacotes que sumiram e a pilha de Courage Badge antes e depois.
    """
    if not USAR_PELO_JOGO:
        return None
    antes = bolsa_pela_memoria.quantos_na_bolsa(ctx, "Courage Badge")
    resposta: list = []

    def _usou_ou_desistiu() -> bool:
        resposta[:] = [bolsa_pela_memoria.usar_todos_por_tabela(ctx, PACOTES_DE_COURAGE)]
        return resposta[0] is None or resposta[0] != (0, False)

    espera.ate(pergunta=_usou_ou_desistiu, ctx=ctx,
               teto=TETO_DA_PRIMEIRA_OLHADA_DO_PACKAGE,
               passo=PASSO_DA_ESPERA_DA_BOLSA, o_que="package_pelo_jogo")
    feito = resposta[0] if resposta else None
    if feito is None:
        ctx.log.info("package_courage pelo jogo sem leitura; vai pela imagem.")
        return None
    usados, sobrou = feito
    ctx.log.info(
        "package_courage pelo jogo: %s usado(s), Courage Badge %s -> %s%s",
        usados, antes, bolsa_pela_memoria.quantos_na_bolsa(ctx, "Courage Badge"),
        "; sobrou pacote, vai pela imagem" if sobrou else "")
    _contar_os_abertos(ctx, usados)
    return usados, sobrou


def _usar_pela_imagem(ctx) -> int:
    """Abre o inventário e usa TODOS os `package_courage`. Devolve quantos abriu.

    COMPLEMENTO: nunca derruba a run. Sem tecla de inventário ou sem o template o
    passo é pulado (devolve 0). "Aberto" é pacote que SUMIU da bolsa: a contagem
    da 1ª rodada menos a última contagem VÁLIDA, e clique que caiu no chão não
    conta. É um piso: o que ainda estava lá quando uma trava parou o passo não
    entra.
    """
    tecla = ctx.settings.keys.inventory
    if not tecla:
        ctx.log.warning(
            "Sem tecla de inventário configurada; pulando o uso do "
            "package_courage")
        return 0

    # EM COR. `load` devolveria cinza, e cinza não distingue ícone de item.
    template = ctx.templates.load_color(TEMPLATE_PACKAGE_COURAGE)
    if template is None:
        ctx.log.warning(
            "Template %s não encontrado; pulando o uso do package_courage",
            TEMPLATE_PACKAGE_COURAGE)
        return 0

    _abrir_a_bolsa(ctx, tecla)
    ctx.park_cursor()  # o tooltip de um item sob o cursor cobre os packages
    # Posição de referência da trava 2. `None` desliga a trava em vez de
    # bloquear o passo: sem leitura de memória não dá para conferir.
    posicao_inicial = ctx.memory.position()

    cliques = 0
    primeiro = ultimo = vistos_antes = None  # 1ª rodada com item / última válida / rodada anterior
    capturas_invalidas = 0
    rodadas_sem_progresso = 0
    rodada = 0
    motivo_final = "não achei mais nenhum"

    for rodada in range(1, RODADAS_DE_USO_DO_PACKAGE + 1):
        ctx.raise_if_stopped()
        # Assenta o DESENHO antes de olhar: na 1ª rodada é a janela terminando de
        # pintar; nas seguintes é o item SUMINDO depois do uso.
        ctx.tick(ASSENTAMENTO_DA_BOLSA)
        quadro = vision.capture_window(ctx.hwnd)
        if vision.frame_is_blank(quadro):
            # Captura preta/vazia NÃO é "item não está mais lá": é "não
            # consegui ver". Só decreta sumiço com frame válido.
            capturas_invalidas += 1
            if capturas_invalidas >= CAPTURAS_INVALIDAS_PACKAGE:
                motivo_final = (
                    f"{capturas_invalidas} capturas inválidas seguidas -- "
                    "seguindo SEM confirmar")
                break
            continue

        capturas_invalidas = 0
        centros = vision.find_all_templates(
            quadro, template,
            threshold=LIMIAR_DO_PACKAGE_EM_COR, colorido=True)
        if not centros and rodada == 1:
            centros = _esperar_o_package(ctx, template)
        ultimo = len(centros)
        if not centros:
            # Frame válido e nenhum item: acabaram (ou o boss não dropou).
            break
        if primeiro is None:
            primeiro = ultimo

        # -- trava 3: a rodada anterior teve efeito? -------------------
        if vistos_antes is not None and ultimo >= vistos_antes:
            rodadas_sem_progresso += 1
            ctx.log.warning(
                "Cliquei em %s package_courage e ainda vejo %s; rodada sem "
                "efeito %s de 2", vistos_antes, ultimo, rodadas_sem_progresso)
            if rodadas_sem_progresso >= 2:
                motivo_final = (
                    "duas rodadas seguidas sem a contagem cair -- provável "
                    "falso positivo do template")
                break
        else:
            rodadas_sem_progresso = 0
        vistos_antes = ultimo

        ctx.log.info("Usando %s package_courage (rodada %s/%s) em %s",
                     ultimo, rodada, RODADAS_DE_USO_DO_PACKAGE, centros)
        cliques += ultimo
        parou = _clicar_em_todos(ctx, centros, posicao_inicial)
        if parou:
            motivo_final = parou
            break
    else:
        motivo_final = f"teto de {RODADAS_DE_USO_DO_PACKAGE} rodadas"

    abertos = 0 if primeiro is None else max(0, primeiro - (ultimo or 0))
    ctx.log.info(
        "package_courage: %s clique(s) em %s rodada(s), %s aberto(s) (%s). "
        "Fechando o inventário.", cliques, rodada, abertos, motivo_final)
    ctx.press(tecla)
    ctx.tick(DEPOIS_DE_FECHAR_A_BOLSA)
    return _contar_os_abertos(ctx, abertos)
