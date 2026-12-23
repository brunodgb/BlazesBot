"""Histórico de mortes do personagem — o que a tela "Histórico de Mortes" mostra.

É a irmã do Histórico de Quedas (`core/quedas.py`), com o mesmo desenho: para
cada morte, QUANDO foi, ONDE o bot estava (BC, HH ou APP), O QUE ele fazia e
onde, e COMO estava a tela -- o print tirado na hora em que a morte foi vista,
com a caixa de reviver do jogo ainda aberta.

O arquivo, os prints e a poda são os mesmos das quedas: `core/historico.py`.
As frases da fase também (`quedas.frase_da_fase`) -- a rotina é a mesma, e uma
segunda tabela divergiria na primeira fase nova.

NADA DE DEV NA TELA, como nas quedas: o NOME do alvo e a vizinhança (quem estava
por perto) vão para o arquivo e para o relatório de suporte, nunca para o
cartão. O nome lido da memória ainda erra em ~2,6% das leituras
(`core/registro_de_mortes.py`), e a vizinhança é texto de diagnóstico.

Quem chama: `bot/morte.py` (o ciclo da morte do APP e a vigia do laço das
caves). Core não importa bot.
"""
from __future__ import annotations

import logging
import time
from datetime import date
from pathlib import Path
from typing import Any

from . import historico, quedas

# A mesma janela das quedas: a pergunta é a mesma, "o que aconteceu essa noite".
DIAS_GUARDADOS = quedas.DIAS_GUARDADOS

PASTA = Path("logs") / "mortes"
ARQUIVO = PASTA / "mortes.jsonl"

_HISTORICO = historico.Historico(PASTA, ARQUIVO, DIAS_GUARDADOS)

# Onde o bot estava quando o personagem morreu. A chave é passada por quem chama.
MODOS: dict[str, str] = {
    "BC": "Morreu na BC",
    "HH": "Morreu na HH",
    "APP": "Morreu no modo APP",
}
MODO_DESCONHECIDO = "O personagem morreu"

# O APP não tem fases de cave: a macro roda num ponto só.
FAZENDO_NO_APP = "Estava farmando no ponto com a macro"
FAZENDO_NO_APP_EM_COMBATE = "Estava em combate no ponto da macro"


def frase_do_modo(modo: str | None) -> str:
    return MODOS.get((modo or "").upper(), MODO_DESCONHECIDO)


def frase_do_fazendo(registro: dict[str, Any]) -> str:
    if (registro.get("modo") or "").upper() == "APP":
        return (FAZENDO_NO_APP_EM_COMBATE if registro.get("em_batalha") is True
                else FAZENDO_NO_APP)
    return quedas.frase_da_fase(registro.get("fase"))


def registrar(
    *,
    conta: str,
    personagem: str | None = None,
    modo: str,
    fase: str | None = None,
    posicao: tuple[int, int] | None = None,
    local: str | None = None,
    run: int | None = None,
    em_batalha: bool | None = None,
    alvo: str | None = None,
    vizinhanca: str | None = None,
    pid: int | None = None,
    quadro: Any = None,
    agora: float | None = None,
) -> dict[str, Any]:
    """Grava UMA morte. Chamado quando a morte é VISTA, antes de reviver.

    Antes de reviver porque é aí que o print mostra a caixa do jogo e a posição
    ainda é a do lugar onde caiu.

    Nunca levanta: falhar em gravar o histórico não pode atrapalhar o reviver.
    """
    carimbo = agora if agora is not None else time.time()
    registro: dict[str, Any] = {
        "quando": carimbo,
        "conta": conta,
        "personagem": personagem,
        "modo": modo,
        "fase": fase,
        "posicao": list(posicao) if posicao else None,
        "local": local,
        "run": run,
        "em_batalha": em_batalha,
        "alvo": alvo,
        "vizinhanca": vizinhanca,
        "pid": pid,
        "log": quedas.ultimas_linhas(conta),
        "print": None,
    }
    try:
        _HISTORICO.gravar(registro, quadro, carimbo, conta or "conta")
    except Exception:
        logging.getLogger("blazes").debug(
            "Não consegui gravar o histórico de mortes", exc_info=True)
    return registro


def amigavel(registro: dict[str, Any],
             hoje: date | None = None) -> dict[str, Any]:
    """O registro cru + os campos já em português, com os MESMOS nomes de campo
    do cartão das quedas -- é o que deixa a tela ser uma só."""
    return {
        **registro,
        "quando_texto": historico.frase_do_quando(registro.get("quando", 0), hoje),
        "motivo_texto": frase_do_modo(registro.get("modo")),
        "fazendo_texto": frase_do_fazendo(registro),
        "onde_texto": historico.onde(registro.get("local"), registro.get("posicao")),
        "print_caminho": (str(PASTA / registro["print"])
                          if registro.get("print") else None),
        "print_mini": _HISTORICO.miniatura(registro.get("print")),
    }


def imagem_embutida(nome: str | None) -> str | None:
    """O print INTEIRO, pedido quando o usuário clica na miniatura."""
    return historico.imagem_embutida(PASTA, nome)


def listar(conta: str | None = None, hoje: date | None = None
           ) -> list[dict[str, Any]]:
    """As mortes dos últimos dias, da mais recente para a mais antiga."""
    return [amigavel(r, hoje) for r in _HISTORICO.listar(conta)]


def contas_com_mortes() -> list[str]:
    return _HISTORICO.contas()


def relatorio(registros: list[dict[str, Any]]) -> str:
    """O texto do botão "Copiar relatório". Leva TUDO, como o das quedas: fase
    crua, coordenadas, o nome do alvo, a vizinhança e as linhas de log."""
    if not registros:
        return "Nenhuma morte nos últimos %d dias." % DIAS_GUARDADOS

    partes = [f"HISTÓRICO DE MORTES ({len(registros)} nos últimos "
              f"{DIAS_GUARDADOS} dias)", ""]
    for r in registros:
        partes.append(f"=== {r.get('quando_texto', '')} — conta "
                      f"{r.get('conta') or '?'}"
                      + (f" ({r['personagem']})" if r.get("personagem") else ""))
        partes.append(f"{r.get('motivo_texto', '')}.")
        onde = r.get("onde_texto") or ""
        partes.append(f"{r.get('fazendo_texto', '')}"
                      + (f", em {onde}" if onde else "") + ".")
        detalhe = [
            f"modo={r.get('modo')}",
            f"fase={r.get('fase')}",
            f"run={r.get('run')}",
            f"em_batalha={r.get('em_batalha')}",
            f"alvo={r.get('alvo')}",
            f"pid={r.get('pid')}",
        ]
        partes.append("  [técnico] " + " | ".join(detalhe))
        if r.get("vizinhanca"):
            partes.append(f"  [vizinhança] {r['vizinhanca']}")
        if r.get("print_caminho"):
            partes.append(f"  [print] {r['print_caminho']}")
        linhas = r.get("log") or []
        if linhas:
            partes.append(f"  [últimas {len(linhas)} linhas de log]")
            partes.extend(f"    {x}" for x in linhas)
        partes.append("")
    return "\n".join(partes)
