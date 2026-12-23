"""A espera depois da skill de cura: pergunta a vida, em vez de dormir 12 s.

A espera de 12 s depois da Super Skill (`combate.SEGUNDOS_DEPOIS_DA_SUPER_SKILL`)
nunca tinha sido medida. A sonda olha a vida a cada `PASSO_DA_SONDA` e loga UMA
linha no fim. Medido em 01/11/2026 (34 curas, conta01, HP inicial ~75%): 100% em
mediana 6,2 s, p90 7,0, max 7,4; 34 de 34 chegaram (~0,24 s por 1% de vida).
Os 12 s sobravam ~5,8 s por run. Agora os 12 s sao TETO: chegou a 100%, segue
(`ENCERRAR_EM_100`). O final continua 100%, como antes; o MOMENTO da cura nao muda.

A SUPER SKILL CANALIZA (usuario, 01/11/2026): segue em casting depois dos 100%,
e a montaria nao sobe enquanto isso; tentar montar nao a interrompe, so ESC
cancela, na hora. Medido sem o ESC: saiu aos 6,3 s e "Nao conseguiu montar em
6s", 9 s insistindo. Por isso quem chama com a Super Skill passa `cancelar`
(`largar_a_mira`: so aperta com alvo confirmado -- sem alvo, ESC abre o menu; o
alvo aqui e o proprio personagem, do F1). Pocao e a cura da fada (que so sobe a
vida no fim do casting) nao tem o que cancelar.

A POCAO DA ENTRADA USA A MESMA SAIDA (03/11/2026, usuario: conta06 enche na
metade da ultima pocao): o teto e os 15 s dela, e nao ha casting para cancelar.

Dependencia: usada por `combate.CombatEngine` (curar_ao_entrar e o top-up
pre-boss). Nao importa nada do combate; recebe o `ctx`.
"""

from __future__ import annotations

import time

# Interruptor (01/11/2026): False = ctx.tick(segundos), identico a antes.
SONDAR_A_CURA = True

# Interruptor: False = cumpre os 12 s inteiros, so medindo.
ENCERRAR_EM_100 = True

# PASSO: cadencia da leitura. 0,25 s e o pedido da medicao; a leitura e de
# memoria (snapshot), sem captura de tela.
PASSO_DA_SONDA = 0.25

# Interruptor (07/11/2026): True = quem passa `parar_em` (a pocao da entrada,
# `combate.curar_ao_entrar`) sai ao cruzar o minimo; False = ate 100%, como antes.
# Buff e montaria (parados) NAO cortam o efeito; so andar corta (usuario,
# 07/11/2026): a vida segue subindo durante eles, ate o 1o passo.
POCAO_PARA_NO_MINIMO = True

_ALVOS_PCT = (92.0, 100.0)  # 92% = minimo de iniciar a cave; 100% = cheio


def esperar_sondando(ctx, segundos: float, cancelar=None,
                     parar_em: float = 100.0) -> None:
    """Espera ate `segundos`, saindo ao chegar a `parar_em`; loga a curva da vida.

    `cancelar(motivo)` e chamado so se saiu ANTES do teto (a skill ainda canaliza).

    `parar_em` < 100 so para a POCAO da entrada (07/11/2026): o laco de pocoes
    ja sai em `hp >= minimo`, mas a ultima pocao esperava ate 100% -- medido
    no conta06 (189 curas): do cruzamento de 92% ao fim da sonda p50 4,1 s,
    p90 6,1 s. Buff e montaria nao cortam o efeito, so andar (usuario,
    07/11/2026): a vida segue subindo durante eles (ver "preparo feito (HP N%)").
    """
    if parar_em >= 100.0 or not POCAO_PARA_NO_MINIMO:
        parar_em = 100.0
    alvos = tuple(sorted(set(_ALVOS_PCT) | {parar_em}))
    if not SONDAR_A_CURA:
        ctx.tick(segundos)
        return
    t0 = time.monotonic()
    fim = t0 + segundos
    curva: list[tuple[float, float]] = []
    chegou: dict[float, float] = {}
    while True:
        agora = time.monotonic()
        pct = ctx.snapshot().hp_pct
        t = agora - t0
        if not curva or curva[-1][1] != pct:
            curva.append((t, pct))
        for alvo in alvos:
            if pct >= alvo and alvo not in chegou:
                chegou[alvo] = t
        restante = fim - agora
        if restante <= 0 or (ENCERRAR_EM_100 and parar_em in chegou):
            break
        ctx.tick(min(PASSO_DA_SONDA, restante))
    ctx.log.info(
        "Sonda da cura (%.0fs): HP inicial %.0f%%; 92%% %s; 100%% %s; final "
        "%.0f%%; curva(t:hp) %s",
        segundos, curva[0][1], _quando(chegou, 92.0), _quando(chegou, 100.0),
        curva[-1][1], " ".join(f"{t:.1f}:{p:.0f}" for t, p in curva),
    )
    if cancelar is not None and ENCERRAR_EM_100 and parar_em in chegou:
        cancelar("cancelar o casting da Super Skill")


# A SUPER SKILL DA ENTRADA INSISTE (usuario, 22/11/2026). Todo item ou skill
# deixa uma mini recarga que engole a tecla seguinte. Medido no log de
# 21-22/11/2026: as 19 falhas da SS (todas conta01) vieram 0,2-0,4 s depois da
# comida do pet, e as 220 curas sem a comida antes funcionaram. Por isso
# `curar_ao_entrar` espera a barreira da comida (`core/pet.esperar_a_comida`), e
# a insistencia abaixo fica como rede de seguranca. Numeros do usuario.
CADENCIA_DOS_APERTOS_DA_SS = 1.0
TETO_DA_SS = 5.0
# "Pegou" = DUAS subidas de 1% (usuario); uma so pode ser regeneracao. Confirmou,
# para de conferir: quem segue e `esperar_sondando`, ate 100%.
SUBIDAS_PARA_CONFIRMAR_A_SS = 2
# SS que so subiu uma vez na janela: espera ate isto pela 2a subida antes de
# desistir. Pegou no ultimo aperto -> sem pocao.
TETO_PARA_VER_SE_AINDA_CURA = 2.0


def insistir_na_super_skill(ctx, tecla: str) -> bool:
    """Aperta a SS a cada `CADENCIA` ate a vida subir; `True` = pegou.

    Apertar de novo enquanto ela canaliza e inofensivo (usuario, 22/11/2026),
    mas nao aperta depois da 1a subida. Le a vida da memoria a cada
    `PASSO_DA_SONDA`.
    """
    t0 = time.monotonic()
    base = ctx.snapshot().hp_pct
    subidas = apertos = 0
    proximo_aperto = t0
    fim = t0 + TETO_DA_SS
    while True:
        ctx.raise_if_stopped()
        agora = time.monotonic()
        if subidas == 0 and agora < fim and agora >= proximo_aperto:
            apertos += 1
            ctx.log.info("Usando a Super Skill de cura (aperto %s)", apertos)
            ctx.press(tecla)
            proximo_aperto = agora + CADENCIA_DOS_APERTOS_DA_SS
        pct = ctx.snapshot().hp_pct
        if pct >= base + 1.0:
            subidas += 1
        base = pct if pct >= base + 1.0 or pct < base else base
        if subidas >= SUBIDAS_PARA_CONFIRMAR_A_SS or pct >= 100.0:
            ctx.log.info("Super Skill pegou no aperto %s (%.1f s)",
                         apertos, time.monotonic() - t0)
            return True
        prazo = fim + (TETO_PARA_VER_SE_AINDA_CURA if subidas else 0.0)
        if agora >= prazo:
            break
        ctx.tick(PASSO_DA_SONDA)
    ctx.log.warning("Super Skill nao saiu em %s apertos (%.0f s); indo para a "
                    "pocao", apertos, TETO_DA_SS)
    return False


def _quando(chegou: dict[float, float], alvo: float) -> str:
    return f"em {chegou[alvo]:.2f}s" if alvo in chegou else "nao chegou"
