"""O MAPA GRANDE (tecla M) — mirar uma coordenada e mandar o JOGO andar até ela.

Medido ao vivo na conta01 em 16/10/2026 (`docs/decisoes/navegacao.md`, seção
"Mapa grande com mira pela memória"). O que este módulo sabe sobre o JOGO:

  * CLIQUE DIREITO NO MAPA = AUTO-PATH: o jogo contorna muralha e portão
    ("Right-click on map to walk to destination"). A linha reta do minimapa
    travou numa muralha a 147 unidades; o mapa tirou o personagem dela.
  * A COORDENADA SOB O CURSOR ESTÁ NA MEMÓRIA, numa std::string curta (MSVC,
    SSO: texto, tamanho em +0x10, capacidade 15 em +0x14) com o texto "x,y" — o
    `mmp` do RaaskiBot. Ela segue o WM_MOUSEMOVE POSTADO (nunca o cursor
    físico). O endereço não está fixo no exe (nenhuma cadeia estática comum a 8
    clientes, 21/10/2026): é achado por VARREDURA POR DIFERENÇA
    (`achar_o_cursor`, ~1,5 s pela assinatura, 82 candidatas, 1 muda) e
    guardado por PID enquanto o cliente vive.
  * MIRA POR SECANTE: posta o mouse, lê a coordenada, corrige o pixel por eixo;
    converge em 2 passos (~0,15 s) em qualquer mapa, sem tabela de região.
  * CLIQUE RECUSADO (em cima do ícone de uma placa, p. ex.) -> espiral em volta.
  * DESTINO EM OUTRO MAPA: a mira não converge (a leitura gruda na borda). As
    PLACAS de passagem do mapa (`placas`) dizem por onde sair: lê-se a
    coordenada de cada uma com o mesmo cursor e vai-se à mais perto do destino.

Nada aqui sabe que ecossistema existe: recebe o `ctx` da conta por duck typing
(`input.passar_o_mouse`, `right_click`, `press`, `tick`, `memory`, `hwnd`, `pid`).
"""
from __future__ import annotations

import math
import re
import struct
import threading
import time
from pathlib import Path

import cv2
import numpy as np
from pymem.pattern import pattern_scan_all

from . import janelas_da_ui
from .vision import capture_window

# Interruptor geral: desligado, quem usa volta ao caminho antigo.
USAR_O_MAPA_GRANDE = True
# Candidatas do cursor pela assinatura da SSO no heap privado (~1,5 s); False
# volta à regex do `pattern_scan_all` em toda a memória (~25 s), a reserva.
VARREDURA_POR_ASSINATURA = True

# A string do cursor: SSO de capacidade 15, texto "x,y" (pode ter sinal).
_FORMA = re.compile(rb"^(-?\d{1,5}),(-?\d{1,5})$")
_PADRAO_DA_VARREDURA = rb"-?\d{1,5},-?\d{1,5}\x00"

# Espera depois de postar o mouse antes de ler (medido: 0,12-0,15 s bastam).
ESPERA_DA_LEITURA = 0.15
# Mira: passos máximos e o que é "acertou" (unidades de mundo).
PASSOS_DA_MIRA = 10
ERRO_ACEITO_NA_MIRA = 1
# Margem da janela para o mouse postado (o mapa nunca encosta na borda).
MARGEM_DA_TELA = 60
# Espiral do clique recusado: anéis em pixels, 8 ângulos, quanto esperar o
# primeiro passo em cada ponto. Medido: o pé da placa e ±8 px recusam; 8 px além
# andou em 0,34 s; um clique aceito anda em 0,12-0,65 s.
ANEIS_DA_ESPIRAL = (8, 16, 24)
ESPERA_PELO_PRIMEIRO_PASSO = 1.2
PASSO_DO_PRIMEIRO_PASSO = 0.12
# Abrir/fechar: o M é INTERRUPTOR, então o estado é perguntado antes de apertar
# — à MEMÓRIA desde 21/10/2026 (`MAPA_PELA_MEMORIA`, abaixo); a TELA é a reserva,
# pelo texto fixo do rodapé do mapa ("Right-click on map to walk to
# destination."). Medido 17/10/2026: casa 0,983-1,000 aberto (6 prints, 4 mapas,
# 2 tamanhos de janela) e no máximo 0,421 fechado. Independe do cursor: com o
# endereço velho ou ainda não achado, perguntar pela leitura fazia o M alternar.
MODELO_DO_MAPA_ABERTO = Path("data") / "templates" / "mapa" / "mapa_aberto.png"
LIMIAR_DO_MAPA_ABERTO = 0.9
TETO_PARA_ABRIR = 3.0
PASSO_PARA_ABRIR = 0.3
# MAPA ABERTO PELA MEMÓRIA (21/10/2026, ao vivo em 8 clientes, M apertado ~40x):
# a janela é um objeto de vtable 0xF33CC4 (classe genérica de janela) com o nome
# "layWorld.frmWorldMapEx" em +0x20C; existe desde que o cliente sobe e é o MESMO
# a cada reabertura. Em +0x33C, um relógio (GetTickCount) que só anda enquanto
# a janela é desenhada: atraso -2 a 66 ms ABERTO, >= 643 ms 0,6 s depois de
# fechar. Reprovados: o bit 0 de +0x240 (pisca com o mapa aberto) e +0x8 (3/4
# aberto x 2 fechado em 5 contas, sobrepôs em 2). Achar: 1,4-3 s, uma vez por
# PID. A tela fica de reserva (janela não achada); desligado, só a tela.
# A leitura de janela pela memória subiu para `core/janelas_da_ui.py` (23/10/2026).
MAPA_PELA_MEMORIA = True
NOME_DA_JANELA = "layWorld.frmWorldMapEx"
# Placa de passagem: modelo em cor (a tábua laranja, 32x13) e o pé do poste,
# 25 px abaixo do centro da tábua. Casou 0,986-1,0 em 9/9 placas de 5 mapas.
MODELO_DA_PLACA = Path("data") / "templates" / "mapa" / "placa_de_passagem.png"
LIMIAR_DA_PLACA = 0.9
PE_DA_PLACA = 25

# O endereço do cursor por CLIENTE: (pid, hwnd) — o Windows recicla PID e hwnd
# separados, e o par repetido em outro cliente é bem menos provável.
_ENDERECO_POR_PID: dict[tuple[int, int], int] = {}
_TRAVAS: dict[int, threading.Lock] = {}
_TRAVA_DAS_TRAVAS = threading.Lock()
_MODELO = None
_MODELO_ABERTO = None
_PROVAS_GUARDADAS: set[int] = set()
_JANELA_POR_PID: dict[tuple[int, int], int] = {}
# Para a telemetria: a escala da última mira que acertou e quanto levou a
# última varredura, por janela (cada conta na sua thread).
ULTIMA_ESCALA: dict[int, tuple[float, float]] = {}
ULTIMA_VARREDURA: dict[int, float] = {}


def trava_da_janela(hwnd: int) -> threading.Lock:
    """UM dono do mapa por janela: dois mouses postados no mesmo cliente
    corrompem a leitura (medido 16/10/2026, dois scripts ao mesmo tempo)."""
    with _TRAVA_DAS_TRAVAS:
        return _TRAVAS.setdefault(hwnd, threading.Lock())


def ler_o_cursor(memoria, endereco: int | None) -> tuple[int, int] | None:
    """A coordenada de mundo sob o cursor do mapa, ou None (endereço inválido)."""
    if not endereco:
        return None
    try:
        bruto = memoria.pm.read_bytes(endereco, 24)
    except Exception:
        return None
    tamanho, capacidade = struct.unpack_from("<II", bruto, 16)
    if capacidade != 15 or not 3 <= tamanho <= 11:
        return None
    casou = _FORMA.match(bruto[:tamanho])
    return (int(casou.group(1)), int(casou.group(2))) if casou else None


def _ler_em(ctx, endereco: int, pixel) -> tuple[int, int] | None:
    ctx.input.passar_o_mouse(int(pixel[0]), int(pixel[1]))
    ctx.tick(ESPERA_DA_LEITURA)
    return ler_o_cursor(ctx.memory, endereco)


def _dois_pontos(ctx) -> tuple[tuple[int, int], tuple[int, int]]:
    largura, altura = ctx.input.client_size()
    return (int(largura * 0.3), int(altura * 0.4)), (int(largura * 0.6), int(altura * 0.65))


def _por_assinatura(memoria) -> list[int]:
    """As SSO "x,y" pela ASSINATURA: dword 15 (capacidade) com o anterior em
    3..11 (tamanho), texto 16 bytes antes, só no heap privado. Medido 21/10/2026
    em 4 clientes: as MESMAS 80-82 candidatas da regex, 0,4-0,5 s de busca +
    0,7-1,2 s de leitura contra 15-28 s; todas moravam em MEM_PRIVATE."""
    achadas = []
    for inicio, bruto in janelas_da_ui.heap(memoria):
        v = np.frombuffer(bruto, dtype="<u4", count=len(bruto) // 4)
        if len(v) < 6:
            continue
        for k in np.nonzero((v[5:] == 15) & (v[4:-1] >= 3) & (v[4:-1] <= 11))[0]:
            desloc, tamanho = int(k) * 4, int(v[k + 4])
            if _FORMA.match(bruto[desloc:desloc + tamanho]) and bruto[desloc + tamanho] == 0:
                achadas.append(inicio + desloc)
    return achadas


def achar_o_cursor(ctx, log=None) -> int | None:
    """VARREDURA POR DIFERENÇA, com o mapa ABERTO. ~1,5 s (a regex: ~25 s)."""
    p1, p2 = _dois_pontos(ctx)
    ctx.input.passar_o_mouse(*p1)
    ctx.tick(ESPERA_DA_LEITURA)
    inicio = time.monotonic()
    if VARREDURA_POR_ASSINATURA:
        brutos = _por_assinatura(ctx.memory)
    else:
        brutos = pattern_scan_all(ctx.memory.pm.process_handle, _PADRAO_DA_VARREDURA,
                                  return_multiple=True) or []
    candidatos = {a: v for a in brutos if (v := ler_o_cursor(ctx.memory, a)) is not None}
    ctx.input.passar_o_mouse(*p2)
    ctx.tick(ESPERA_DA_LEITURA)
    mudaram = [a for a, v in candidatos.items()
               if (n := ler_o_cursor(ctx.memory, a)) is not None and n != v]
    if len(mudaram) > 1:
        # Personagem ANDANDO (21/10/2026: 3 de 3 varreduras deram "2 mudaram"):
        # outra "x,y" segue a posição dele. O cursor VOLTA ao valor de p1; ela não.
        ctx.input.passar_o_mouse(*p1)
        ctx.tick(ESPERA_DA_LEITURA)
        mudaram = [a for a in mudaram if ler_o_cursor(ctx.memory, a) == candidatos[a]]
    ULTIMA_VARREDURA[ctx.hwnd] = time.monotonic() - inicio
    if log is not None:
        log.info("Mapa grande: cursor por diferença em %.1fs — %d candidatas, %d mudaram.",
                 time.monotonic() - inicio, len(candidatos), len(mudaram))
    if len(mudaram) != 1:
        return None
    _ENDERECO_POR_PID[(ctx.pid, ctx.hwnd)] = mudaram[0]
    return mudaram[0]


def o_cursor(ctx, log=None) -> int | None:
    """O endereço guardado deste cliente, VALIDADO; senão varre (mapa aberto)."""
    chave = (ctx.pid, ctx.hwnd)
    endereco = _ENDERECO_POR_PID.get(chave)
    if endereco and ler_o_cursor(ctx.memory, endereco) is not None:
        return endereco
    _ENDERECO_POR_PID.pop(chave, None)
    return achar_o_cursor(ctx, log)


def _mapa_na_memoria(ctx) -> bool | None:
    """O mapa está aberto? Pela MEMÓRIA: o relógio da janela (+`CAMPO_DO_RELOGIO`)
    só anda enquanto ela é desenhada. `None` = janela não achada (vai a tela)."""
    if not MAPA_PELA_MEMORIA:
        return None
    chave = (ctx.pid, ctx.hwnd)
    objeto = _JANELA_POR_PID.get(chave)
    if objeto is None or janelas_da_ui.vtable(ctx.memory, objeto) != janelas_da_ui.VTABLE_DA_JANELA:
        objeto = janelas_da_ui.achar(ctx.memory, NOME_DA_JANELA)
        if objeto is None:
            return None
        _JANELA_POR_PID[chave] = objeto
    return janelas_da_ui.visivel(ctx.memory, objeto)


def _mapa_aberto(ctx) -> tuple[bool | None, str]:
    """(aberto?, de onde): memória primeiro, a tela de reserva."""
    estado = _mapa_na_memoria(ctx)
    return (estado, "memória") if estado is not None else (_mapa_na_tela(ctx), "tela")


def _nota_do_mapa(ctx):
    """(quadro, nota do rodapé do mapa aberto), ou (None, None) sem captura/modelo."""
    global _MODELO_ABERTO
    if _MODELO_ABERTO is None:
        _MODELO_ABERTO = cv2.imread(str(MODELO_DO_MAPA_ABERTO))
    quadro = capture_window(ctx.hwnd)
    if _MODELO_ABERTO is None or quadro is None:
        return None, None
    try:
        r = cv2.matchTemplate(quadro[:, :, :3], _MODELO_ABERTO, cv2.TM_CCOEFF_NORMED)
    except cv2.error:
        return None, None
    return quadro, float(r.max())


def _mapa_na_tela(ctx) -> bool | None:
    """O mapa está aberto? Pela TELA. `None` = sem captura ou sem modelo."""
    _, nota = _nota_do_mapa(ctx)
    return None if nota is None else nota >= LIMIAR_DO_MAPA_ABERTO


def _guardar_a_prova(ctx) -> None:
    """Um quadro por janela em `logs/avisos/`, com a nota no log: o porquê do
    "não abriu" de 21/10/2026 ficou sem prova (tela preta? janela coberta?)."""
    if ctx.hwnd in _PROVAS_GUARDADAS:
        return
    quadro, nota = _nota_do_mapa(ctx)
    if quadro is None:
        return
    _PROVAS_GUARDADAS.add(ctx.hwnd)
    arquivo = (Path("logs") / "avisos"
               / f"{time.strftime('%Y%m%d-%H%M%S')}-{ctx.hwnd}-mapa-nao-visto.png")
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    if cv2.imwrite(str(arquivo), quadro) and getattr(ctx, "log", None) is not None:
        ctx.log.warning("Mapa grande: M apertado e o rodapé não casou (nota %.3f, "
                        "limiar %.2f); quadro em %s", nota, LIMIAR_DO_MAPA_ABERTO, arquivo)


def _apertar_ate(ctx, querer_aberto: bool, dormir) -> bool:
    """Aperta M SÓ se o estado é o contrário do querido, e espera ele virar."""
    estado, fonte = _mapa_aberto(ctx)
    if estado is None:
        return False            # sem leitura não aperta às cegas um interruptor
    if estado is querer_aberto:
        return True
    # Fechar sai mesmo com a função desligada (parada imediata, 08/11/2026):
    # `ctx.input.key` não passa por `raise_if_stopped`.
    if querer_aberto:
        ctx.press("M")
    else:
        ctx.input.key("M", hold=0.10)
    fim = time.monotonic() + TETO_PARA_ABRIR
    while time.monotonic() < fim:
        dormir(PASSO_PARA_ABRIR)
        estado, fonte = _mapa_aberto(ctx)
        if estado is querer_aberto:
            return True
    if querer_aberto and fonte == "tela":
        # DESFAZ O PRÓPRIO APERTO (21/10/2026): o M ABRIU o mapa e a tela não o
        # reconheceu; o fechar via "fechado" e não apertava, o trecho seguinte
        # fechava, o outro reabria — 3 apertos deixaram o mapa aberto 34 s em
        # cima do minimapa. As teclas chegavam (a montaria subiu no mesmo
        # minuto): o cego era a tela, então o 2º M devolve o estado de antes.
        _guardar_a_prova(ctx)
        ctx.press("M")
    return False


def abrir(ctx) -> bool:
    return _apertar_ate(ctx, True, ctx.tick)


def fechar(ctx) -> bool:
    """Fecha conferindo pela tela. Usa `time.sleep`, e não `ctx.tick`: é chamado
    num `finally`, inclusive depois do Parar (`tick` levantaria de novo e o mapa
    ficaria aberto)."""
    return _apertar_ate(ctx, False, time.sleep)


def mirar(ctx, endereco: int, destino, chute=None) -> tuple[tuple[int, int] | None, str]:
    """O pixel do mapa aberto cuja coordenada é `destino` (±1), por secante.

    `chute` = {"pixel", "mundo", "escala"} de uma mira anterior que acertou
    (telemetria): começa perto dela. É só ponto de partida — a leitura do
    cursor decide, então um chute errado custa passos, nunca o destino.
    """
    largura, altura = ctx.input.client_size()
    escala, pixel, anterior = [0.8, -1.1], [largura / 2, altura / 2], None
    if chute:
        escala = [float(chute["escala"][0]) or 0.8, float(chute["escala"][1]) or -1.1]
        pixel = [chute["pixel"][0] + (destino[0] - chute["mundo"][0]) / escala[0],
                 chute["pixel"][1] + (destino[1] - chute["mundo"][1]) / escala[1]]
    # Eixo que anda o pixel e NÃO muda a leitura, com erro sobrando, duas vezes
    # seguidas: a leitura grudou na borda daquele eixo (revisão de 17/10/2026 —
    # antes só se via quando os DOIS eixos grudavam, e gastavam-se os 10 passos).
    grudado = [0, 0]
    for _ in range(PASSOS_DA_MIRA):
        pixel = [min(max(pixel[0], MARGEM_DA_TELA), largura - MARGEM_DA_TELA),
                 min(max(pixel[1], MARGEM_DA_TELA), altura - MARGEM_DA_TELA)]
        lido = _ler_em(ctx, endereco, pixel)
        if lido is None:
            return None, "sem leitura do cursor"
        erro = (destino[0] - lido[0], destino[1] - lido[1])
        if abs(erro[0]) <= ERRO_ACEITO_NA_MIRA and abs(erro[1]) <= ERRO_ACEITO_NA_MIRA:
            ULTIMA_ESCALA[ctx.hwnd] = (escala[0], escala[1])
            return (int(pixel[0]), int(pixel[1])), "ok"
        if anterior is not None:
            mexeu = False
            for eixo in (0, 1):
                dp, dl = pixel[eixo] - anterior[0][eixo], lido[eixo] - anterior[1][eixo]
                if abs(dp) >= 1 and dl != 0:
                    escala[eixo], mexeu = dl / dp, True
                fora = abs(dp) >= 1 and dl == 0 and abs(erro[eixo]) > ERRO_ACEITO_NA_MIRA
                grudado[eixo] = grudado[eixo] + 1 if fora else 0
            if (not mexeu and lido == anterior[1]) or max(grudado) >= 2:
                return None, "destino fora deste mapa (a leitura parou na borda)"
        anterior = (list(pixel), lido)
        pixel = [pixel[0] + erro[0] / escala[0], pixel[1] + erro[1] / escala[1]]
    return None, "a mira não convergiu"


def _morto(ctx) -> bool:
    """Vida LIDA e <= 0; `None` (sem leitura) não é morte."""
    try:
        vida = ctx.memory.vida_pct()
    except Exception:
        return False
    return vida is not None and vida <= 0


def clicar_ate_andar(ctx, pixel, log=None, continuar=None) -> tuple[int, int] | None:
    """Clique direito no mapa aberto; recusado -> espiral. O pixel que andou.
    `continuar() == False` para a espiral antes do próximo clique.

    Uma causa de recusa (REGRAS-DO-JOGO, 08/11/2026): com a estrela roxa já
    marcada, clicar no MESMO lugar não vale -- daí o "desvio (16, 0)" do APP; a
    reta final pelo minimapa (`retorno_ao_spot`) corrige o resto até o spot."""
    posicao = ctx.memory.position
    anel = [(math.cos(a * math.pi / 4), math.sin(a * math.pi / 4)) for a in range(8)]
    candidatos = [pixel] + [(pixel[0] + r * c, pixel[1] + r * s)
                            for r in ANEIS_DA_ESPIRAL for c, s in anel]
    for ponto in candidatos:
        if _morto(ctx) or (continuar is not None and not continuar()):
            return None          # quem chama trata a morte; clicar no mapa não
        ponto = (int(ponto[0]), int(ponto[1]))
        antes, inicio = posicao(), time.monotonic()
        ctx.right_click(ponto, repetir=False)
        while time.monotonic() - inicio < ESPERA_PELO_PRIMEIRO_PASSO:
            ctx.tick(PASSO_DO_PRIMEIRO_PASSO)
            if posicao() != antes:
                if log is not None and ponto != tuple(pixel):
                    log.info("Mapa grande: clique aceito com desvio %s.",
                             (ponto[0] - pixel[0], ponto[1] - pixel[1]))
                return ponto
    if log is not None:
        log.warning("Mapa grande: nenhum clique da espiral andou em volta de %s.", pixel)
    return None


def _ler_confirmado(ctx, endereco: int, pixel) -> tuple[int, int] | None:
    """Duas leituras, repostando o mouse; só vale se baterem. 21/10/2026: as duas
    placas de Forgotten Land, a ~430 px uma da outra, leram ~a mesma coordenada
    perto do personagem (o mouse FÍSICO sobre a janela sobrescreve o postado) e a
    volta foi para "To Torn Land" em vez de "To Wuhua Tribe"."""
    primeira, segunda = _ler_em(ctx, endereco, pixel), _ler_em(ctx, endereco, pixel)
    if primeira and segunda and max(abs(primeira[0] - segunda[0]),
                                    abs(primeira[1] - segunda[1])) <= ERRO_ACEITO_NA_MIRA:
        return primeira
    return None


def placas(ctx, endereco: int, destino, origem=None) -> list[dict]:
    """As placas de passagem do mapa aberto, com a coordenada de cada uma, da
    de menor CUSTO para a de maior: `origem` -> placa -> `destino`.

    A coordenada é do MUNDO, contínua entre mapas (21/10/2026: "To Torn Land" de
    Forgotten Land em (763, 739), "To Forgotten Land" de Torn Land em (782,
    716)). Só a distância placa -> destino empatou em Torn Land (618 x 619) e
    escolheu "To Violent Wind Valley"; somando o trecho até a placa, 887 x 691."""
    global _MODELO
    if _MODELO is None:
        _MODELO = cv2.imread(str(MODELO_DA_PLACA))
    quadro = capture_window(ctx.hwnd)
    if _MODELO is None or quadro is None:
        return []
    resultado = cv2.matchTemplate(quadro[:, :, :3], _MODELO, cv2.TM_CCOEFF_NORMED)
    achadas = []
    while True:
        _, maximo, _, (x, y) = cv2.minMaxLoc(resultado)
        if maximo < LIMIAR_DA_PLACA:
            break
        pe = (x + _MODELO.shape[1] // 2, y + _MODELO.shape[0] // 2 + PE_DA_PLACA)
        mundo = _ler_confirmado(ctx, endereco, pe)
        if mundo is not None:
            custo = math.dist(mundo, destino) + (math.dist(origem, mundo) if origem else 0)
            achadas.append({"pixel": pe, "mundo": mundo, "custo": custo})
        resultado[max(0, y - 20):y + 20, max(0, x - 30):x + 30] = -1
    return sorted(achadas, key=lambda p: p["custo"])
