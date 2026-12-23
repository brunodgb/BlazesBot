"""O APRENDIZ DE ROTAS — a telemetria das voltas ao spot (`data/map_telemetry.json`).

Pedido do usuário (16/10/2026): *"cada caminhada bem-sucedida salva num banco
local, para refinar as rotas com o tempo"*; e, no mesmo dia, abolir os ~25 s da
varredura do cursor do mapa *"conforme a telemetria e os logs"*. Guarda o que
AJUDA e nada mais (council de 16/10/2026: nome do lugar, texto bruto e cada
movimento do mouse são ruído):

  * CALIBRAÇÕES: pixel do mapa grande <-> coordenada, com a escala da secante.
    Viram o CHUTE inicial da próxima mira (`chute`) — só ponto de partida.
  * PASSAGENS: placa que CRUZOU de mapa numa volta que chegou ao spot, e quantas
    vezes. O bot se alimenta delas (usuário, 21/10/2026: *"aprender com o
    próprio jogo"*): vista de novo no mapa, a aprendida vence o custo.
  * VOLTAS: de onde, até onde, se chegou, quanto levou, quanto foi varredura e
    os resultados de cada trecho — é o que diz se a varredura pesa e onde trava.
  * LUGARES e LIGAÇÕES (21/10/2026, usuário: *"qualquer informação seja
    registrada para que o bot aprenda o mais rápido e o mais preciso"*): o
    `observar`, chamado em todo `ctx.tick` de qualquer modo (até online sem
    APP, com o usuário andando), lê SÓ MEMÓRIA — posição e nome do lugar. Por
    lugar, a caixa de coordenadas já vista; a cada troca de nome, a ligação
    (de, para, ponto de saída, de entrada e o salto entre eles). Bruto de
    propósito: a borda que oscila e o teleporte aparecem como são, e quem for
    usar decide.

DOIS ARQUIVOS (21/10/2026): VOLTAS, LIGAÇÕES e cada calibração e passagem vão,
uma linha por evento e SEM LIMITE, para `data/mundo.jsonl` (o histórico, que
se junta com o de outro PC só concatenando); o `map_telemetry.json` guarda só o
que o bot consulta jogando — as calibrações recentes, as passagens e a caixa
dos lugares —, pequeno sempre.

`core/`: não sabe de ecossistema; só arquivo. Escrita ATÔMICA e com trava (as
contas rodam em threads do mesmo processo). Nunca levanta: telemetria que
derruba a volta é pior que telemetria nenhuma.
"""
from __future__ import annotations

import json
import math
import os
import threading
import time
from pathlib import Path

ARQUIVO = Path("data") / "map_telemetry.json"
# O HISTÓRICO SEM LIMITE (usuário, 21/10/2026: *"salve tudo"*, uma semana no PC
# do amigo e depois junta): uma linha por evento, só ACRESCENTADA — custa o
# mesmo com 10 ou 10 milhões de linhas. O `ARQUIVO` fica só com o que o bot
# consulta jogando (calibrações recentes, passagens, lugares), pequeno sempre.
HISTORICO = Path("data") / "mundo.jsonl"
MAXIMO_DE_CALIBRACOES = 50
# Chute só de calibração PERTO do destino (o mesmo mapa, quase certamente) e com
# a mesma janela: um chute de outro mapa pode cair fora da imagem do mapa, onde
# a leitura não muda — e isso imita a "borda" que a mira usa para dizer "fora".
DISTANCIA_MAXIMA_DO_CHUTE = 400
# A MESMA placa (ou o mesmo spot) entre aberturas do mapa. Medido 21/10/2026: a
# mesma placa leu IGUAL em todas — (1137, 503) 5x, (610, 505) e (782, 716) 3x;
# 3 u cobrem 1-2 px de deslocamento do modelo (0,8-1,1 px por unidade).
MESMA_COORDENADA = 3
# O observador: de quanto em quanto tempo lê (montado anda ~11 u/s: 0,5 s dá a
# borda com ~6 u de erro) e quanto junta antes de gravar a caixa dos lugares.
PASSO_DO_OBSERVADOR = 0.5
GRAVAR_LUGARES_A_CADA = 60.0
# Ligação que o BOT pode usar: andando (até ~6 u por leitura) ou cruzando placa
# (~30 u: "To Forgotten Land" de Torn Land (782, 716) x "To Torn Land" de
# Forgotten Land (763, 739)). Acima disso é teleporte, morte ou NPC de
# transporte (usuário, 21/10/2026: *"faz sentido para o jogador, não para o
# bot"*) — gravada igual, marcada `andando: false`, e o planejador a ignora.
SALTO_MAXIMO_ANDANDO = 100

_TRAVA = threading.Lock()
# Por conta: (instante, posição, lugar) da última leitura; e as caixas ainda não
# gravadas, {lugar: [min_x, max_x, min_y, max_y, amostras]}.
_ULTIMA: dict[str, tuple[float, tuple[int, int], str]] = {}
_CAIXAS: dict[str, list] = {}
_GRAVADO_EM = [0.0]
_TRAVA_DO_OBSERVADOR = threading.Lock()


def _vazio() -> dict:
    return {"versao": 1, "calibracoes": [], "passagens": [], "lugares": {}}


def _ler() -> dict:
    try:
        dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        if not isinstance(dados, dict) or dados.get("versao") != 1:
            return _vazio()
        for chave, padrao in _vazio().items():
            dados.setdefault(chave, padrao)
        return dados
    except Exception:
        return _vazio()


def _gravar(dados: dict) -> None:
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    temporario = ARQUIVO.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    os.replace(temporario, ARQUIVO)


def _anotar(tipo: str, registro: dict) -> None:
    """Uma linha no histórico sem limite. Nunca levanta."""
    try:
        linha = json.dumps({"tipo": tipo, **registro}, ensure_ascii=False) + "\n"
        with _TRAVA:
            HISTORICO.parent.mkdir(parents=True, exist_ok=True)
            with HISTORICO.open("a", encoding="utf-8") as arquivo:
                arquivo.write(linha)
    except Exception:
        pass


def _mexer(funcao) -> None:
    try:
        with _TRAVA:
            dados = _ler()
            funcao(dados)
            _gravar(dados)
    except Exception:
        pass


def calibracao(pixel, mundo, escala, janela) -> None:
    """Uma mira que ACERTOU: vira chute das próximas."""
    registro = {"pixel": list(pixel), "mundo": list(mundo),
                "escala": [round(e, 4) for e in escala],
                "janela": list(janela), "quando": round(time.time())}
    _anotar("calibracao", registro)

    def mexer(dados):
        dados["calibracoes"].append(registro)
        dados["calibracoes"] = dados["calibracoes"][-MAXIMO_DE_CALIBRACOES:]
    _mexer(mexer)


def chute(destino, janela) -> dict | None:
    """A calibração mais perto do destino, com a mesma janela, ou None."""
    try:
        with _TRAVA:
            candidatas = [c for c in _ler()["calibracoes"]
                          if list(c.get("janela", [])) == list(janela)]
    except Exception:
        return None
    if not candidatas:
        return None
    melhor = min(candidatas, key=lambda c: math.dist(c["mundo"], destino))
    return melhor if math.dist(melhor["mundo"], destino) <= DISTANCIA_MAXIMA_DO_CHUTE else None


def passagem(placa, alvo) -> None:
    """A placa usada para chegar a `alvo` estando em outro mapa."""
    _anotar("passagem", {"placa": list(placa), "alvo": list(alvo),
                         "quando": round(time.time())})

    def mexer(dados):
        for p in dados["passagens"]:
            if p["placa"] == list(placa) and p["alvo"] == list(alvo):
                p["vezes"], p["ultima"] = p.get("vezes", 1) + 1, round(time.time())
                return
        dados["passagens"].append({"placa": list(placa), "alvo": list(alvo),
                                   "vezes": 1, "ultima": round(time.time())})
    _mexer(mexer)


def passagens(alvo) -> list[list[int]]:
    """As placas aprendidas para chegar a `alvo`, da mais usada para a menos."""
    try:
        with _TRAVA:
            todas = _ler()["passagens"]
    except Exception:
        return []
    daqui = [p for p in todas if math.dist(p["alvo"], alvo) <= MESMA_COORDENADA]
    return [p["placa"] for p in sorted(daqui, key=lambda p: -p.get("vezes", 1))]


def observar(conta: str, memoria) -> None:
    """Uma leitura de posição e lugar (no máximo a cada `PASSO_DO_OBSERVADOR`).
    Nunca levanta e não manda nada ao jogo.

    DEPENDÊNCIA CRUZADA (07/11/2026): também chama `censo_de_mobs.observar` --
    o mesmo ponto de toda espera de toda conta (`BotContext.tick`), sem pôr uma
    linha a mais no `context.py` (no teto de 800). O censo tem passo próprio."""
    from . import censo_de_mobs
    from .memory import Memory

    censo_de_mobs.observar(conta, memoria)

    agora = time.monotonic()
    anterior = _ULTIMA.get(conta)
    if not isinstance(memoria, Memory) or (anterior and agora - anterior[0] < PASSO_DO_OBSERVADOR):
        return                      # memória falsa (testes) não suja o arquivo real
    try:
        posicao, lugar = memoria.position(), memoria.location()
    except Exception:
        return
    if not posicao or not isinstance(lugar, str) or not lugar:
        return
    posicao = (int(posicao[0]), int(posicao[1]))
    with _TRAVA_DO_OBSERVADOR:
        _ULTIMA[conta] = (agora, posicao, lugar)
        caixa = _CAIXAS.setdefault(lugar, [posicao[0], posicao[0], posicao[1], posicao[1], 0])
        caixa[:4] = [min(caixa[0], posicao[0]), max(caixa[1], posicao[0]),
                     min(caixa[2], posicao[1]), max(caixa[3], posicao[1])]
        caixa[4] += 1
        mudou = anterior is not None and anterior[2] != lugar
        if not mudou and agora - _GRAVADO_EM[0] < GRAVAR_LUGARES_A_CADA:
            return
        caixas = dict(_CAIXAS)
        _CAIXAS.clear()
        _GRAVADO_EM[0] = agora
    ligacao = None
    if mudou:
        salto = math.dist(anterior[1], posicao)
        ligacao = {"conta": conta, "de": anterior[2], "para": lugar,
                   "saida": list(anterior[1]), "entrada": list(posicao),
                   "salto": round(salto, 1), "andando": salto <= SALTO_MAXIMO_ANDANDO,
                   "quando": round(time.time())}
    _gravar_o_mundo(caixas, ligacao)


def _gravar_o_mundo(caixas: dict, ligacao: dict | None) -> None:
    def mexer(dados):
        for lugar, (x0, x1, y0, y1, n) in caixas.items():
            velho = dados["lugares"].get(lugar)
            if velho:
                x0, x1 = min(x0, velho["x"][0]), max(x1, velho["x"][1])
                y0, y1 = min(y0, velho["y"][0]), max(y1, velho["y"][1])
                n += velho.get("amostras", 0)
            dados["lugares"][lugar] = {"x": [x0, x1], "y": [y0, y1], "amostras": n,
                                       "ultima": round(time.time())}
    if caixas:
        _mexer(mexer)
    if ligacao:
        _anotar("ligacao", ligacao)


def volta(conta: str, inicio, alvo, chegou: bool, segundos: float,
          varredura: float | None, trechos: list[str]) -> None:
    """Uma volta inteira: o que mede se a varredura pesa e onde trava."""
    _anotar("volta", {
        "conta": conta, "inicio": list(inicio), "alvo": list(alvo),
        "distancia": round(math.dist(inicio, alvo), 1), "chegou": chegou,
        "segundos": round(segundos, 1),
        "varredura": round(varredura, 1) if varredura is not None else None,
        "trechos": trechos, "quando": round(time.time())})
