"""MEDE, lado a lado, o diálogo de NPC pela IMAGEM e pela MEMÓRIA. Não decide nada.

=========================================================================
POR QUE (24/10/2026)
=========================================================================

`Memory.dialog_open()` lê a cadeia do diálogo (16774 fechado, 16775 aberto) e está
"EM VALIDAÇÃO" desde 02/09/2026 com UM evento observado -- quem decide é o
template de `UIDoJogo.dialogo_esta_aberto`. Pela regra MEMÓRIA PRIMEIRO a memória
só passa a decidir DEPOIS de medida contra a fonte antiga no MESMO instante.

A evidência externa que motivou medir agora: o RaaskiBot decide a conversa com
NPC SÓ pela memória. Em `TeleportTo` (`FUN_0048613c`) ele clica e repete até
`dialogWindow == 0x4187` -- e 0x4187 é 16775, a mesma constante. Depois espera
200 ms (`SleepMs(0xC8)`) antes de clicar no link: a memória provavelmente vira
ANTES do diálogo estar clicável. Isso prova o SIGNIFICADO do valor, não a
cadeia de sete níveis daqui (ele pega a base de outro lugar). Por isso: medir.

=========================================================================
O QUE SAI NO LOG
=========================================================================

  * a matriz imagem {T, F, ?} x memória {T, F, ?} a cada `RESUMO_A_CADA`
    comparações, com as discordâncias ESTÁVEIS (a memória já estava no mesmo
    valor havia `ESTAVEL_HA_S`) separadas das de transição;
  * a VANTAGEM da memória: quanto tempo antes da imagem ela acusou o diálogo
    aberto (mediana, p95, máximo) -- é o que diz quanto esperar depois dela, se
    um dia ela decidir;
  * `imagem ? / memória T|F`: as respostas que hoje se perdem (cliente
    minimizado, quadro preto) e que a memória daria;
  * o ALVO selecionado quando o diálogo abre: o RaaskiBot confere o retrato do
    NPC no quadro do alvo depois do clique, o que supõe que o clique direito
    seleciona o NPC. Se a memória mostrar o nome do NPC aí, a identidade sai da
    memória; se mostrar um jogador, é o "jogador na frente do NPC".

CRITÉRIO PARA A MEMÓRIA PASSAR A DECIDIR (combinar com o usuário antes): milhares
de comparações com ZERO discordância estável, e a vantagem medida virando a
espera depois da memória. Ver `docs/decisoes/memoria-primeiro.md`.
"""
from __future__ import annotations

import time
from collections import Counter

# INTERRUPTOR -- `False` desliga a medição inteira (nenhuma leitura a mais).
MEDIR_DIALOGO_PELA_MEMORIA = True

# Parâmetros do INSTRUMENTO, não do bot: mudam só o que o log mostra.
RESUMO_A_CADA = 500
DISCORDANCIAS_DETALHADAS = 10
ESTAVEL_HA_S = 1.0
ALVOS_DETALHADOS = 20
ALVO_A_CADA = 100

_ROTULO = {True: "T", False: "F", None: "?"}


class MedicaoDoDialogo:
    """Uma por `UIDoJogo` (por conta). Só lê a memória e escreve no log."""

    def __init__(self, ctx) -> None:
        self.ctx = ctx
        self.matriz: Counter[tuple[str, str]] = Counter()
        self.estaveis = 0
        self.detalhadas = 0
        self.vantagens: list[float] = []
        self.aberturas = 0
        self._memoria_anterior: bool | None = None
        self._memoria_mudou_em = time.monotonic()
        self._memoria_abriu_em: float | None = None
        self._imagem_anterior: bool | None = None

    def comparar(self, pela_imagem: bool | None) -> None:
        if not MEDIR_DIALOGO_PELA_MEMORIA:
            return
        try:
            pela_memoria = self.ctx.memory.dialog_open()
        except Exception:
            pela_memoria = None
        if pela_memoria not in (True, False):
            pela_memoria = None
        agora = time.monotonic()
        if pela_memoria != self._memoria_anterior:
            self._memoria_mudou_em = agora
            self._memoria_abriu_em = agora if pela_memoria is True else None
            self._memoria_anterior = pela_memoria

        self.matriz[(_ROTULO[pela_imagem], _ROTULO[pela_memoria])] += 1
        if (pela_imagem is not None and pela_memoria is not None
                and pela_imagem != pela_memoria):
            self._discordou(pela_imagem, pela_memoria, agora)

        if pela_imagem is True and self._imagem_anterior is not True:
            self._abriu(agora)
        self._imagem_anterior = pela_imagem

        if sum(self.matriz.values()) % RESUMO_A_CADA == 0:
            self._resumir()

    def _discordou(self, imagem: bool, memoria: bool, agora: float) -> None:
        estavel = agora - self._memoria_mudou_em >= ESTAVEL_HA_S
        self.estaveis += estavel
        if self.detalhadas < DISCORDANCIAS_DETALHADAS:
            self.detalhadas += 1
            self.ctx.log.info(
                "MEDIÇÃO/DIÁLOGO discordância: imagem=%s memória=%s (memória "
                "nesse valor há %.2f s, %s)", imagem, memoria,
                agora - self._memoria_mudou_em,
                "ESTÁVEL" if estavel else "transição")

    def _abriu(self, agora: float) -> None:
        self.aberturas += 1
        if self._memoria_abriu_em is not None:
            self.vantagens.append(agora - self._memoria_abriu_em)
        if self.aberturas <= ALVOS_DETALHADOS or self.aberturas % ALVO_A_CADA == 0:
            try:
                alvo = self.ctx.memory.alvo_atual()
            except Exception:
                alvo = None
            self.ctx.log.info(
                "MEDIÇÃO/DIÁLOGO abriu (nº %s): memória %s; alvo selecionado %s",
                self.aberturas,
                "já acusava" if self._memoria_abriu_em is not None else "NÃO acusava",
                "nenhum" if not alvo else f"{alvo.get('nome')!r}")

    def _resumir(self) -> None:
        total = sum(self.matriz.values())
        celulas = " ".join(f"{i}/{m}={n}" for (i, m), n in sorted(self.matriz.items()))
        v = sorted(self.vantagens)
        vantagem = ("sem abertura medida" if not v else
                    f"n={len(v)} mediana={v[len(v) // 2]:.3f}s "
                    f"p95={v[min(len(v) - 1, int(len(v) * 0.95))]:.3f}s max={v[-1]:.3f}s")
        self.ctx.log.info(
            "MEDIÇÃO/DIÁLOGO %s comparações [imagem/memória] %s | discordâncias "
            "ESTÁVEIS: %s | vantagem da memória: %s | VEREDITO: %s",
            total, celulas, self.estaveis, vantagem,
            "REPROVADA (há discordância estável)" if self.estaveis else
            "sem discordância estável até aqui")
