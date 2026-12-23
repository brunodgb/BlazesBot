"""VOLTA AO SPOT — de onde estiver até uma coordenada, em qualquer mapa por perto.

Medido ao vivo na conta01 em 16/10/2026 (ver `core/mapa_grande.py` e
`docs/decisoes/navegacao.md`, "Mapa grande com mira pela memória"):

  * LONGE (> `LIMIAR_DO_MINIMAPA`): mapa grande — mira pela memória e clique
    direito; o JOGO contorna muralha e portão. Spot em OUTRO mapa: vai pela
    placa de passagem mais perto dele e re-mira do outro lado.
  * PERTO: o auto-path do jogo terminou ~28 unidades antes do spot em todas as
    voltas, e o mapa recusa andar tão perto (~30, RaaskiBot). A reta final é
    cliques ENCADEADOS no minimapa (fecha em ~2 unidades).
  * MONTARIA (usuário, 16/10/2026): monta SÓ no começo, e só fora de combate;
    no caminho NUNCA troca — montado escapa mais rápido, a pé segue a pé.
  * PARADO É O PIOR CASO (usuário): até o 1º passo o jogo calcula a rota (3 s);
    depois, parado > 0,8 s reemite na hora. Combate não para o auto-path.

Resultados: morte + Jackstraw + volta de 105 u em 19 s montado (30 s a pé);
travessia Forgotten Land -> Wuhua Tribe (319 u) em 47 s. Quem desmonta no fim é
quem chama (`morte.voltar_ao_ponto`).
"""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

from ..core import aprendiz_de_rotas, desvio_de_mobs, lugar_pelo_jogo, mapa_grande
from ..core.zones import coord_para_pixel_do_minimapa
from . import caminho_do_jogo, zoom_do_minimapa

LIMIAR_DO_MINIMAPA = desvio_de_mobs.ZONA_DO_SPOT  # 35; um número, uma casa
# PASSO 4 (17/10/2026): o mapa grande com mira também no `Navigator.goto` (BC,
# HH, PCP), no lugar da tabela `ZONAS`, que recusa região não cadastrada.
# DESLIGADO até ser validado ao vivo nesses ecossistemas — decisão do usuário:
# primeiro o APP, depois o resto. Ligado, `ZONAS` vira reserva.
MAPA_GRANDE_NO_NAVIGATOR = False
CHEGOU = 2
PARTIDA = caminho_do_jogo.PARTIDA            # um número, uma casa (16/11/2026)
PARADO = 0.8
TETO_DE_UM_TRECHO_PELO_MAPA = 120.0
ABERTURAS_SEM_PROGRESSO = 3
PROGRESSO_MINIMO = 5
TETO_PARA_MONTAR = 3.0
# Passos de laço que PERGUNTAM (montou? andou?), não esperas cegas.
PASSO_DA_MONTARIA = 0.2
PASSO_DO_ACOMPANHAMENTO = caminho_do_jogo.PASSO_DO_ACOMPANHAMENTO
# ROTA SEGURA (07/11/2026): waypoint alcançado a esta distância; sem chegar
# perto do waypoint por este tempo, a rota é largada e o auto-path assume.
CHEGOU_NO_WAYPOINT = 4
TETO_POR_WAYPOINT = 12.0

# PELO CAMINHO DO JOGO (usuário, 15/11/2026, "AutoWalk, aprendendo"): a volta
# tenta antes o `uiWorldMap_AutoWalk` pelo ClientGate. Medido na conta10 em
# Cloud Island: 104 u em ~26 s, contra 41-44 s da rota segura no mesmo trecho
# (`docs/LUA-DO-CLIENTE.md`). Ele não desvia de mobs: luta ou morte no caminho
# suspende o AutoWalk DAQUELA conta por `AUTOWALK_SUSPENSO_POR` e a rota segura
# volta a valer. Comando que não sai ou personagem que não anda em `PARTIDA`:
# a rota segura assume na hora.
VOLTA_PELO_AUTOWALK = True
# O trecho longo (o que abria o mapa grande) vai pela coordenada na memória;
# False = o mapa grande de antes. Ver `_um_trecho_pela_memoria`.
TRECHO_PELA_MEMORIA = True
# A rota própria (waypoints pelo minimapa) antes do caminho do jogo; False = a
# ordem de antes (caminho do jogo primeiro). Ver `_voltar`.
CAMINHO_PROPRIO_PRIMEIRO = True
AUTOWALK_SUSPENSO_POR = 2 * 60 * 60.0   # não medido; a janela das mortes seguidas
SUSPENSOES = Path("data") / "autowalk_suspenso.json"


def _montar_no_comeco(ctx, log) -> None:
    tecla = ctx.settings.keys.mount
    memoria = ctx.memory
    if not tecla or memoria.is_mounted() or memoria.in_battle():
        return
    ctx.press(tecla)
    fim = time.monotonic() + TETO_PARA_MONTAR
    while time.monotonic() < fim and not memoria.is_mounted():
        ctx.tick(PASSO_DA_MONTARIA)
    log.info("Volta ao spot: %s.", "montado" if memoria.is_mounted()
             else "não montou em 3 s — sigo a pé")


def _sempre() -> bool:
    return True


def _esperar_andando(ctx, alvo, teto, destino=None, continuar=_sempre) -> str:
    posicao = ctx.memory.position
    ultimo, desde, inicio, andou = posicao(), time.monotonic(), time.monotonic(), False
    while time.monotonic() - inicio < teto:
        ctx.tick(PASSO_DO_ACOMPANHAMENTO)
        if not continuar():
            return "cancelada"
        if mapa_grande._morto(ctx):
            return "morreu"
        atual = posicao()
        if atual and math.dist(atual, alvo) <= CHEGOU:
            return "chegou"
        if destino is not None and atual and math.dist(atual, destino) <= 3:
            return "na placa"
        if atual != ultimo:
            ultimo, desde, andou = atual, time.monotonic(), True
        elif time.monotonic() - desde > (PARADO if andou else PARTIDA):
            return "parou" if andou else "não saiu do lugar"
    return "teto"


def _um_trecho_pela_memoria(ctx, alvo, restante: float, continuar=_sempre) -> str | None:
    """O trecho longo pela COORDENADA na memória (`caminho_do_jogo.andar`).

    É o mesmo caminho do jogo que o clique no mapa grande dispara, sem abrir o
    mapa, sem captura e sem "clique recusado" (usuário, 26/11/2026: "hoje não
    precisa mais abrir o mapa múndi, dá para mandar as coordenadas direto por
    memória"). `None` = o comando não saiu ou o personagem não andou (ex.:
    destino em outro mapa): o mapa grande assume."""
    if not TRECHO_PELA_MEMORIA:
        return None

    def vigiar() -> str | None:
        if not continuar():
            return "cancelada"
        return "morreu" if mapa_grande._morto(ctx) else None

    desfecho = caminho_do_jogo.andar(ctx, alvo, teto=min(TETO_DE_UM_TRECHO_PELO_MAPA, restante),
                                     perto=CHEGOU, vigiar=vigiar)
    return None if desfecho in (None, caminho_do_jogo.NAO_ANDOU) else desfecho


def _um_trecho_pelo_mapa(ctx, alvo, log, restante: float, continuar=_sempre,
                         usadas: list | None = None) -> str:
    """Abre o mapa, mira (ou escolhe a placa), clica até andar e acompanha.

    Antes, a coordenada pela memória (`_um_trecho_pela_memoria`); o mapa só
    abre quando ela não sai.

    O MAPA SEMPRE FECHA (`finally`, conferido pela tela): Parar, erro de captura
    ou de leitura no meio deixariam o mapa aberto em cima do jogo."""
    pela_memoria = _um_trecho_pela_memoria(ctx, alvo, restante, continuar)
    if pela_memoria is not None:
        return pela_memoria
    destino = aceito = assinatura = None
    with mapa_grande.trava_da_janela(ctx.hwnd):
        try:
            if not mapa_grande.abrir(ctx):
                log.warning("Volta ao spot: o mapa grande não abriu (tela).")
                return "mapa não abriu"
            endereco = mapa_grande.o_cursor(ctx, log)
            if endereco is None:
                log.warning("Volta ao spot: não achei a coordenada sob o cursor do mapa.")
                return "sem cursor"
            pixel, como = _mirar_com_chute(ctx, endereco, alvo)
            if pixel is None:
                achadas = mapa_grande.placas(ctx, endereco, alvo, ctx.memory.position())
                log.info("Volta ao spot: %s — placas (coordenada, custo, pixel) %s.", como,
                         [(p["mundo"], round(p["custo"]), p["pixel"]) for p in achadas])
                if achadas:
                    # O conjunto de placas IDENTIFICA o mapa: mudou no trecho
                    # seguinte, a placa cruzou (é o que vira passagem aprendida).
                    assinatura = tuple(sorted(tuple(p["mundo"]) for p in achadas))
                    escolhida = _a_aprendida(achadas, alvo, log) or achadas[0]
                    pixel, destino = escolhida["pixel"], escolhida["mundo"]
                elif mapa_grande._MODELO is None:
                    log.warning("Volta ao spot: sem o modelo da placa em %s.",
                                mapa_grande.MODELO_DA_PLACA)
            if pixel and not continuar():
                return "cancelada"
            aceito = mapa_grande.clicar_ate_andar(ctx, pixel, log, continuar) if pixel else None
        finally:
            mapa_grande.fechar(ctx)
    if aceito is None:
        return "clique recusado"
    resultado = _esperar_andando(ctx, alvo, min(TETO_DE_UM_TRECHO_PELO_MAPA, restante),
                                 destino, continuar)
    if usadas is not None:
        usadas.append((destino, assinatura))
    return resultado


def _a_aprendida(achadas, alvo, log):
    """A placa visível que já levou a este spot numa volta que chegou, ou None."""
    for placa in aprendiz_de_rotas.passagens(alvo):
        for achada in achadas:
            if math.dist(achada["mundo"], placa) <= aprendiz_de_rotas.MESMA_COORDENADA:
                log.info("Volta ao spot: placa %s já levou a este spot — vou por ela.",
                         achada["mundo"])
                return achada
    return None


def _aprender_as_passagens(usadas, alvo) -> None:
    """Uma volta que CHEGOU: grava cada placa que cruzou de mapa — a do trecho
    seguinte já não vê o mesmo conjunto de placas (ou já mira o spot)."""
    for i, (placa, assinatura) in enumerate(usadas):
        seguinte = usadas[i + 1][1] if i + 1 < len(usadas) else None
        if placa is not None and seguinte != assinatura:
            aprendiz_de_rotas.passagem(placa, alvo)


def _mirar_com_chute(ctx, endereco, alvo):
    """Mira partindo da calibração aprendida; "fora" COM chute é reconferido SEM
    ele (um chute de outro mapa pode imitar a borda). Acertou: vira calibração."""
    janela = ctx.input.client_size()
    chute = aprendiz_de_rotas.chute(alvo, janela)
    pixel, como = mapa_grande.mirar(ctx, endereco, alvo, chute)
    if pixel is None and chute is not None:
        pixel, como = mapa_grande.mirar(ctx, endereco, alvo)
    if pixel is not None:
        escala = mapa_grande.ULTIMA_ESCALA.get(ctx.hwnd)
        if escala:
            aprendiz_de_rotas.calibracao(pixel, alvo, escala, janela)
    return pixel, como


def passo_pelo_minimapa(ctx, destino) -> bool:
    """UM clique no minimapa rumo a `destino`, sem esperar chegar (quem chama relê).

    Anda também dentro de cave, onde o caminho do jogo não sabe o continente
    (Damage no Flower Aroma, 06/12/2026: 3 s perdidos por volta e a fuga da skill
    do chão nunca saiu). Mesmo passo da `fada_livre/montagem.passo_ate`, que
    ainda tem a cópia dela. `False` = sem posição para mirar.
    """
    eu = ctx.memory.position()
    if not eu:
        return False
    zoom_do_minimapa.padronizar(ctx)   # a escala do clique é a do zoom padrão
    ctx.right_click(coord_para_pixel_do_minimapa(eu, destino, ctx.coords.minimap_center),
                    repetir=False, andar=True)
    return True


def _reta_final(ctx, alvo) -> str:
    """Um clique no minimapa e acompanha um pouco: o laço reemite (encadeado)."""
    atual = ctx.memory.position()
    if not atual:
        return "seguindo"            # sem leitura (carregando): o laço pergunta de novo
    centro = ctx.coords.minimap_center
    ctx.right_click(coord_para_pixel_do_minimapa(atual, alvo, centro), repetir=False, andar=True)
    resultado = _esperar_andando(ctx, alvo, 0.6)
    return "seguindo" if resultado in ("teto", "parou", "não saiu do lugar") else resultado


def voltar(ctx, alvo, log, teto: float = 180.0, continuar=_sempre) -> bool:
    """Leva o personagem até `alvo`. `True` = chegou (±`CHEGOU`).

    `continuar() == False` corta a volta no próximo passo (o APP desligado pela
    tela no meio da ida do arranque, `posicao_fixa.app_continua`).

    Toda volta vai para a telemetria (`aprendiz_de_rotas.volta`), inclusive a
    interrompida: é ela que diz quanto a varredura pesa e onde trava."""
    atual = ctx.memory.position()
    if not atual:
        return False
    if math.dist(atual, alvo) <= CHEGOU:
        return True
    zoom_do_minimapa.padronizar(ctx)   # a reta final anda pelo minimapa
    trechos: list[str] = []
    inicio, chegou, usadas = time.monotonic(), False, []
    mapa_grande.ULTIMA_VARREDURA.pop(ctx.hwnd, None)
    try:
        chegou = _voltar(ctx, alvo, log, teto, trechos, continuar, usadas)
        return chegou
    finally:
        # A PLACA SÓ VIRA PASSAGEM SE A VOLTA CHEGOU, e só a que CRUZOU de mapa:
        # uma errada no caminho não muda o mapa (21/10/2026, Forgotten Land ->
        # "To Torn Land" em vez de Wuhua). Várias, numa volta de 2+ mapas.
        if chegou:
            _aprender_as_passagens(usadas, alvo)
        aprendiz_de_rotas.volta(
            ctx.account_login, atual, alvo, chegou, time.monotonic() - inicio,
            mapa_grande.ULTIMA_VARREDURA.get(ctx.hwnd), trechos)


def _voltar(ctx, alvo, log, teto: float, trechos: list[str], continuar=_sempre,
            usadas: list | None = None) -> bool:
    posicao = ctx.memory.position
    atual = posicao()
    if not atual:
        return False
    log.info("Volta ao spot: de %s até %s (%.0f unidades).", atual, alvo,
             math.dist(atual, alvo))
    _montar_no_comeco(ctx, log)
    # CAMINHO PRÓPRIO PRIMEIRO (usuário, 26/11/2026: "o ideal é sempre ter um
    # caminho sem ele"): os waypoints pelo minimapa; o caminho do jogo pela
    # memória só se a rota não existe ou travou. Ao vivo no mesmo dia, do
    # renascer do Moon Dragon Harbor: waypoints 69 s sem luta, jogo 78 s com 9 s.
    propria = _pela_rota_segura(ctx, atual, alvo, log, continuar, trechos) if CAMINHO_PROPRIO_PRIMEIRO else False
    if propria is None:
        return False         # parada ou morte no meio: o caminho do jogo não entra
    if not propria:
        pelo_jogo = _pelo_autowalk(ctx, alvo, log, continuar, teto)
        if pelo_jogo:
            trechos.append(f"autowalk: {pelo_jogo}")
        if pelo_jogo == "chegou":
            return True
        if not CAMINHO_PROPRIO_PRIMEIRO and pelo_jogo not in ("parou", "luta"):
            _pela_rota_segura(ctx, atual, alvo, log, continuar, trechos)
    atual = posicao() or atual
    inicio, melhor, sem_progresso = time.monotonic(), math.dist(atual, alvo), 0
    reta_desde = None
    while time.monotonic() - inicio < teto and sem_progresso < ABERTURAS_SEM_PROGRESSO:
        if not continuar():
            return False
        if mapa_grande._morto(ctx):
            return False
        atual = posicao()
        if not atual:
            return False
        distancia = math.dist(atual, alvo)
        if distancia <= CHEGOU:
            return True
        if distancia <= LIMIAR_DO_MINIMAPA:
            reta_desde = reta_desde or time.monotonic()
            if _reta_final(ctx, alvo) == "chegou":
                return True
            if time.monotonic() - reta_desde > 20.0:     # 20 s sem fechar: reavalia
                reta_desde, sem_progresso = None, sem_progresso + 1
            continue
        reta_desde = None
        restante = teto - (time.monotonic() - inicio)
        resultado = _um_trecho_pelo_mapa(ctx, alvo, log, restante, continuar, usadas)
        trechos.append(resultado)
        depois = posicao()
        nova = math.dist(depois, alvo) if depois else distancia
        log.info("Volta ao spot: trecho pelo mapa — %s; %s a %.0f unidades.",
                 resultado, depois, nova)
        if resultado == "chegou":
            return True
        if nova < melhor - PROGRESSO_MINIMO:
            melhor, sem_progresso = nova, 0
        else:
            sem_progresso += 1
    final = posicao()
    log.warning("Volta ao spot: desisto em %s a %s unidades (%d trechos sem progresso).",
                final, round(math.dist(final, alvo)) if final else "?", sem_progresso)
    return False


def _nomes_do_lugar(ctx) -> list[str]:
    """Onde procurar a grade do mapa: a sub-área do jogo e a zona dele; o nome da
    memória por último (ele fica preso na troca de cena). A volta da Fada ao APP em 09/12/2026 (313 u em Moon Dragon
    Harbor, que tem grade) foi direto ao AutoWalk: o nome lido naquela hora não
    tinha grade, e a falha não deixava rastro."""
    try:
        lugar = lugar_pelo_jogo.ler(ctx.pid, ctx)
    except Exception:
        lugar = None
    nomes = [lugar.area, lugar.zona] if lugar is not None else []
    # A memória por ÚLTIMO, sempre: a grade world4 chama de "Moon Dragon Harbor"
    # o que o jogo chama de "Jade City Harbor" (10/12/2026: a volta da Fada caiu
    # no AutoWalk, 48 s, contra 37 s da rota própria até 07/12).
    nomes.append(ctx.memory.location())
    return list(dict.fromkeys(n for n in nomes if isinstance(n, str) and n))


def _planejar(ctx, atual, alvo, log):
    """A rota própria pelo primeiro nome que tem grade e caminho, ou None (com aviso)."""
    nomes = _nomes_do_lugar(ctx)
    for nome in nomes:
        rota = desvio_de_mobs.planejar(nome, atual, alvo)
        if rota:
            return rota
    log.info("Volta ao spot: sem rota própria em %s (sem grade do mapa ou sem "
             "caminho); vou pelo caminho do jogo.", nomes or "?")
    return None


def _pela_rota_segura(ctx, atual, alvo, log, continuar, trechos) -> bool | None:
    """Anda a rota própria (`core.desvio_de_mobs`: o menor caminho, desviando de
    mob quando sai quase de graça), waypoint a waypoint pelo minimapa. `True` =
    chegou; sem grade do mapa ou travou: `False` e o caminho do jogo assume;
    parada ou morte: `None` (a volta acaba aqui -- revisão de 27/11/2026: com
    `False` o AutoWalk saía com o personagem morto e se suspendia por 2 h)."""
    rota = _planejar(ctx, atual, alvo, log)
    if not rota:
        return False
    log.info("Volta ao spot: rota segura com %d waypoints (desvia dos mobs do censo).",
             len(rota) - 1)
    for wp in rota[1:]:
        limite = time.monotonic() + TETO_POR_WAYPOINT
        while True:
            if not continuar() or mapa_grande._morto(ctx):
                trechos.append("rota segura: parada")
                return None
            agora = ctx.memory.position()
            if agora and math.dist(agora, wp) <= CHEGOU_NO_WAYPOINT:
                break
            if time.monotonic() > limite:
                log.info("Volta ao spot: rota segura travou em %s indo para %s; "
                         "sigo pelo caminho do jogo.", agora, wp)
                trechos.append("rota segura: travou")
                return False
            _reta_final(ctx, wp)
    trechos.append("rota segura: chegou")
    return True


def _suspensoes() -> dict:
    try:
        dados = json.loads(SUSPENSOES.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _suspender_o_autowalk(conta: str, motivo: str, log) -> None:
    dados = _suspensoes()
    dados[conta] = time.time() + AUTOWALK_SUSPENSO_POR
    try:
        SUSPENSOES.parent.mkdir(parents=True, exist_ok=True)
        temporario = SUSPENSOES.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados), encoding="utf-8")
        os.replace(temporario, SUSPENSOES)
    except OSError as exc:
        log.warning("Volta ao spot: não gravei a suspensão do AutoWalk (%s).", exc)
    log.info("Volta ao spot: %s no AutoWalk — rota segura nas próximas %.0f h.",
             motivo, AUTOWALK_SUSPENSO_POR / 3600)


def _pelo_autowalk(ctx, alvo, log, continuar, teto: float) -> str | None:
    """A volta pelo caminho do jogo. `None` = não tentou ou não saiu (rota segura).

    "chegou"; "parou" (perto: a reta final fecha); "luta"/"morreu" (suspende
    esta conta); "não andou" (rota segura na hora). O laço é o de
    `bot/caminho_do_jogo.andar` (16/11/2026); aqui ficam as regras do APP.
    """
    conta = ctx.account_login or ""
    if not VOLTA_PELO_AUTOWALK or _suspensoes().get(conta, 0) > time.time():
        return None
    log.info("Volta ao spot: pelo caminho do jogo (AutoWalk) até %s.", alvo)
    inicial = ctx.memory.position()

    def vigiar() -> str | None:
        if not continuar():
            return "parada"
        if mapa_grande._morto(ctx):
            _suspender_o_autowalk(conta, "morri", log)
            return "morreu"
        agora = ctx.memory.position()
        # LUTA SÓ CONTA LONGE DO SPOT (16/11/2026): o spot É área de mob, e chegar
        # nele em batalha é o normal -- a 1ª volta real suspendeu o AutoWalk por
        # isso. Perto, o caminho do jogo segue (combate não o para). E só depois
        # de começar a andar: renascer em luta não conta.
        if (agora and agora != inicial and ctx.memory.in_battle() is True
                and math.dist(agora, alvo) > LIMIAR_DO_MINIMAPA):
            _suspender_o_autowalk(conta, "entrei em luta", log)
            return "luta"
        return None

    # Metade do teto: sobra para a reta final.
    desfecho = caminho_do_jogo.andar(ctx, alvo, teto=teto / 2, perto=CHEGOU,
                                     vigiar=vigiar)
    if desfecho == caminho_do_jogo.NAO_ANDOU:
        log.info("Volta ao spot: o AutoWalk não andou em %.0f s; rota segura.",
                 caminho_do_jogo.PARTIDA)
    return caminho_do_jogo.PAROU if desfecho == caminho_do_jogo.TETO else desfecho


def depois_de_reviver(sup, base, continuar, teto: float) -> bool:
    """Anda de volta ao ponto inicial depois de reviver.

    DEPENDÊNCIA CRUZADA: a conta de macro (`montar_para_o_app`) e a Fada do APP
    (`fada_montagem`, 25/11/2026), que o Jackstraw põe no ponto de nascimento.

    QUEM CAMINHA É O `Navigator`, o mesmo do BC e da HH: ele escolhe
    mapa-múndi para longe e minimapa para perto, sabe destravar quem encostou
    em pedra e sabe refazer o clique com desvio. Escrever caminhada nova aqui
    seria a terceira implementação de andar no projeto -- e a única testada
    em horas de campo é essa.

    O APP não tem waypoints: o destino é o ponto inicial e a referência é a
    posição atual, que é exatamente o que o `goto` faz.
    """
    from .context import BotContext

    if base is None:
        sup.log.warning("Sem ponto inicial salvo — não sei para onde "
                        "voltar. Fico onde nasci.")
        return True
    ctx = BotContext(
        config=sup.config, account=sup.account, pid=sup.pid, hwnd=sup.hwnd,
        stop_event=sup.stop_event, pause_event=sup.pause_event)
    ctx.parada_extra = continuar          # parada imediata, 08/11/2026
    try:
        from .navegacao import Navigator

        # A PÉ, E COM TETO. As duas coisas foram medidas no mesmo
        # defeito de 06/09/2026: sem `exigir_montaria=False` o portão da
        # montaria insiste para sempre (315 tentativas, 33 min parado numa
        # conta que não tem montaria), e sem teto a volta ficaria tentando
        # a noite inteira em vez de contar a falha e deixar o laço seguir.
        nav = Navigator(ctx, exigir_montaria=False)
        try:
            if mapa_grande.USAR_O_MAPA_GRANDE:   # reserva: o goto de sempre
                return voltar(ctx, base, sup.log, teto, continuar)
            return nav.goto(base, max_seconds=teto)
        finally:
            # DESCE DA MONTARIA AO FIM DA VOLTA, chegando ou não (16/10/2026,
            # usuário: *"em cima da montaria o jogo não deixa usar nenhuma
            # skill"*). O `Navigator` monta quando há tecla; a conta01 chegou
            # montada às 00:26, a macro não saiu ("You are in riding status,
            # you can't operate") e ela morreu às 00:30. Sem chegar, a
            # coleira do APP termina a pé -- ela não monta. Em batalha
            # também: no spot, desmontar é para lutar (mesma exceção da BC).
            try:
                if not nav.ensure_dismounted(permitir_em_batalha=True):
                    sup.log.warning("Não consegui descer da montaria ao fim "
                                    "da volta — a macro pode não sair.")
            except Exception as exc:
                sup.log.warning("Falhei ao descer da montaria (%s).", exc)
    except Exception as exc:
        sup.log.warning("Falhei ao voltar para o ponto (%s).", exc)
        return False
    finally:
        ctx.close()


def pelo_navigator(nav, alvo) -> bool | None:
    """O trecho longo do `Navigator.goto` pelo mapa grande (`None` = desligado).

    O `Navigator` monta antes (o portão dele) e faz a reta final pelo minimapa
    depois; aqui é só o trecho em que o JOGO traça o caminho."""
    if not MAPA_GRANDE_NO_NAVIGATOR:
        return None
    nav.garantir_montaria_para_andar(f"atravessar pelo mapa grande até {alvo}")
    resultado = _um_trecho_pelo_mapa(nav.ctx, alvo, nav.ctx.log, TETO_DE_UM_TRECHO_PELO_MAPA)
    nav.ctx.log.info("Mapa grande (Navigator): %s até %s.", resultado, alvo)
    return resultado in ("chegou", "parou", "na placa", "teto")
