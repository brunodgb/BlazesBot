"""Histórico de quedas do jogo — o que a tela "Histórico de Quedas" mostra.

=========================================================================
PARA QUE SERVE
=========================================================================

Quando o cliente do jogo cai, o bot mata a janela e religa. Até aqui isso
acontecia em silêncio: de manhã o usuário via "relogins: 7" e nada mais. Esta
tela responde, para cada queda, as quatro perguntas que ele faz:

    QUANDO foi          data e hora exatas
    O QUE aconteceu     o jogo fechou / a janela sumiu / perdeu a conexão
    O QUE ele fazia     "estava lutando contra o chefe", e onde
    COMO estava a tela  o print, quando é possível tirar um

=========================================================================
POR QUE ESTE MÓDULO VIVE NO CORE
=========================================================================

A interface (web) só mostra: o "corpo" fica lá, e o resto mora aqui. Gravar, podar, traduzir para português
de gente e montar o relatório de suporte acontece tudo aqui; lá em cima só se
desenha.

Ele também não importa NADA de `blazesbot.bot` -- quem chama traduz o motivo
para uma das chaves de `MOTIVOS`. Core não depende de bot.

=========================================================================
A ORDEM QUE NÃO PODE SER TROCADA
=========================================================================

`AccountSupervisor._encerrar_caido` MATA o cliente -- é a única situação em que
o bot fecha o jogo. O registro e o print têm que sair ANTES disso, senão não há
mais janela para fotografar nem processo para consultar.

E o print só existe numa das três quedas. Nas outras duas (processo encerrado,
janela sumiu) a janela já morreu quando a queda é detectada: o cartão sai sem
print, sem inventar explicação.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import deque
from datetime import date
from pathlib import Path
from typing import Any

from . import historico

# Reexportados: `bot/espera_do_reseter.py` e quem mais lia daqui continuam
# lendo daqui. A casa deles agora é `core/historico.py`.
from .historico import (  # noqa: F401
    _EMBUTIDAS,
    frase_do_quando,
    frase_do_tempo,
    nome_da_miniatura,
)

# ===========================================================================
# RETENÇÃO
# ===========================================================================

# Por TEMPO, e não por contagem: a pergunta é "o que aconteceu essa noite", e
# ela não tem número fixo de respostas. Três dias cobrem o fim de semana.
DIAS_GUARDADOS = 3

PASTA = Path("logs") / "quedas"
ARQUIVO = PASTA / "quedas.jsonl"

# O arquivo, os prints e a poda: `core/historico.py`, o mesmo do Histórico de
# Mortes.
_HISTORICO = historico.Historico(PASTA, ARQUIVO, DIAS_GUARDADOS)

# Linhas de log guardadas por conta. NÃO aparecem na tela (ver `FASES`); vão
# para o arquivo e para o relatório de suporte.
LINHAS_DE_LOG_GUARDADAS = 20

# ===========================================================================
# TRADUÇÃO PARA PORTUGUÊS DE GENTE
# ===========================================================================

# As três quedas que o watchdog reconhece. A chave é passada por quem chama;
# assim o core não importa `bot.watchdog`.
MOTIVOS: dict[str, str] = {
    "processo": "O jogo fechou sozinho",
    "janela": "A janela do jogo desapareceu",
    "conexao": "O jogo perdeu a conexão com o servidor",
    # O QUARTO MOTIVO, desde 08/09/2026. Só o vigia global o produz: processo
    # vivo, janela existindo, nenhuma caixa na tela -- e o laço de mensagens do
    # cliente parado por 18 s seguidos. Ver `bot/sentinela.py`.
    "travou": "O jogo congelou e parou de responder",
    # `core/teclado_mudo.py`: a janela vive, mas nenhuma tecla faz efeito.
    "teclado mudo": "O jogo parou de receber os comandos do bot",
    # Achado S05-06 (auditoria, 13/10/2026): o cliente que morre NO LOGIN (fechou
    # sozinho, travou na tela de senha, aviso que não fecha) não deixava cartão.
    "login": "O jogo fechou durante o login",
    # `bot/sozinho.py` (26/11/2026): o bot tirou do jogo a conta que ficou
    # sozinha no spot, antes de ela morrer.
    "sozinho": "Ficou sozinha no spot e o bot a tirou do jogo",
}
MOTIVO_DESCONHECIDO = "O jogo parou de responder"

# O QUE ELE ESTAVA FAZENDO, derivado da FASE da rotina.
#
# ESTA É A GARANTIA DE QUE NADA DE DEV VAZA PARA A TELA, e é por isso que a
# frase NÃO vem da última linha de log. Log é texto livre: fala de waypoint,
# flag de combate, teto do diálogo, endereço de memória, coordenada de clique.
# Um filtro sobre texto livre é lista negra -- só protege do que se lembrou de
# proibir. Aqui a fonte é um conjunto FECHADO de nomes de fase, e cada frase foi
# escrita à mão: não existe caminho pelo qual um endereço de memória chegue à
# tela.
FASES: dict[str, str] = {
    "LOGIN": "Estava entrando no jogo (login)",
    "SITUAR": "Estava se localizando no mapa",
    "PREPARAR": "Estava se preparando (montaria e bichinho)",
    "ATE_A_ENTRADA": "Estava indo até a entrada da caverna",
    "ENTRAR": "Estava tentando entrar na caverna",
    # Estado da HH: Fay -> West Suburb -> Mutual -> porta.
    "ATE_A_PORTA": "Estava indo até a porta da caverna",
    # O nome antigo do PREPARAR_DENTRO do BC (até 26/09/2026): quedas já
    # gravadas ainda o trazem.
    "CURAR": "Estava se curando",
    "PREPARAR_DENTRO": "Estava se preparando dentro da caverna (vida, buffs e bichinho)",
    "ATE_O_ALTAR": "Estava atravessando a caverna até o Altar",
    "ENTRAR_NO_COVIL": "Estava abrindo a passagem para o covil do chefe",
    "ATE_OS_GUARDAS": "Estava indo até os quatro guardas",
    "GUARDAS": "Estava lutando contra os quatro guardas",
    "ATE_O_BOSS": "Estava indo até o chefe",
    "BOSS": "Estava lutando contra o chefe",
    "SAIR": "Estava saindo da caverna",
    "MANUTENCAO": "Estava vendendo os itens na cidade",
    "RECUPERAR": "Estava se recuperando de um problema",
}
FASE_DESCONHECIDA = "Estava começando a rodar"


def frase_do_motivo(chave: str | None) -> str:
    return MOTIVOS.get(chave or "", MOTIVO_DESCONHECIDO)


def frase_da_fase(fase: str | None) -> str:
    return FASES.get((fase or "").upper(), FASE_DESCONHECIDA)


# ===========================================================================
# AS ÚLTIMAS LINHAS DE LOG DE CADA CONTA
# ===========================================================================


class CapturaDeLog(logging.Handler):
    """Guarda as últimas linhas de cada conta, para a hora da queda.

    Uma `deque` por conta, com `maxlen` -- custo constante e sem crescimento.
    As interfaces têm filas parecidas, mas elas são DELAS: a queda é gravada
    pelo supervisor, numa thread que não conhece interface nenhuma, e depender
    da fila da interface deixaria o registro vazio quando o bot roda sem interface.
    """

    def __init__(self, maximo: int = LINHAS_DE_LOG_GUARDADAS) -> None:
        super().__init__()
        self._maximo = maximo
        self._por_conta: dict[str, deque[str]] = {}
        self._trava = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        try:
            partes = record.name.split(".", 1)
            conta = partes[1] if len(partes) > 1 else ""
            linha = (f"{time.strftime('%H:%M:%S', time.localtime(record.created))}"
                     f" [{record.levelname}] {record.getMessage()}")
            with self._trava:
                fila = self._por_conta.get(conta)
                if fila is None:
                    fila = deque(maxlen=self._maximo)
                    self._por_conta[conta] = fila
                fila.append(linha)
        except Exception:
            # Handler de log NUNCA derruba quem está logando.
            pass

    def ultimas(self, conta: str) -> list[str]:
        with self._trava:
            return list(self._por_conta.get(conta, ()))


_captura: CapturaDeLog | None = None


def instalar_captura_de_log() -> CapturaDeLog:
    """Anexa a captura ao logger `blazes`. Idempotente."""
    global _captura
    if _captura is None:
        _captura = CapturaDeLog()
        _captura.setLevel(logging.DEBUG)
        logging.getLogger("blazes").addHandler(_captura)
    return _captura


def ultimas_linhas(conta: str) -> list[str]:
    return _captura.ultimas(conta) if _captura is not None else []


# ===========================================================================
# GRAVAR
# ===========================================================================


def imagem_embutida(nome: str | None) -> str | None:
    """O JPEG das quedas como `data:` URI, para o `<img>` da web.

    `PASTA` é lida AQUI, na chamada, e não presa no `_HISTORICO`: é o que deixa
    o teste de S13-05 apontar a pasta para outro lugar.
    """
    return historico.imagem_embutida(PASTA, nome)


def registrar(
    *,
    conta: str,
    personagem: str | None = None,
    motivo: str,
    fase: str | None = None,
    posicao: tuple[int, int] | None = None,
    local: str | None = None,
    run: int | None = None,
    segundos_rodando: float | None = None,
    relogin: int | None = None,
    pid: int | None = None,
    quadro: Any = None,
    agora: float | None = None,
) -> dict[str, Any]:
    """Grava UMA queda. Chamado ANTES de o cliente ser encerrado.

    `quadro` é a captura que DETECTOU a queda (o watchdog já a tem na mão).
    Passar `None` é o caso normal das quedas em que a janela já morreu -- o
    registro sai sem print, e isso não é erro.

    Nunca levanta: uma falha ao gravar o histórico não pode atrapalhar o
    relogin, que é o que devolve a conta ao ar.
    """
    carimbo = agora if agora is not None else time.time()
    registro: dict[str, Any] = {
        "quando": carimbo,
        "conta": conta,
        "personagem": personagem,
        "motivo": motivo,
        "fase": fase,
        "posicao": list(posicao) if posicao else None,
        "local": local,
        "run": run,
        "segundos_rodando": segundos_rodando,
        "relogin": relogin,
        "pid": pid,
        "log": ultimas_linhas(conta),
        "print": None,
    }
    try:
        _HISTORICO.gravar(registro, quadro, carimbo, conta or "conta")
    except Exception:
        logging.getLogger("blazes").debug(
            "Não consegui gravar o histórico de quedas", exc_info=True)
    return registro


def registrar_retorno(*, conta: str, funcao: str | None = None,
                      agora: float | None = None) -> None:
    """A conta que caiu VOLTOU: login concluído, de volta à função (usuário,
    22/10/2026). Vira a última linha do cartão da queda -- não é cartão novo.

    Fica no MESMO arquivo, com `tipo: "retorno"`, e é casado com a queda na
    leitura (`listar`). Se o bot fecha antes de voltar, não há linha, e o cartão
    fica sem o "voltou". Nunca levanta, como `registrar`.
    """
    carimbo = agora if agora is not None else time.time()
    registro = {"tipo": "retorno", "quando": carimbo, "conta": conta,
                "funcao": funcao or None}
    try:
        _HISTORICO.gravar(registro, None, carimbo, conta or "conta")
    except Exception:
        logging.getLogger("blazes").debug(
            "Não consegui gravar o retorno no histórico de quedas", exc_info=True)


def sem_retorno(conta: str) -> bool:
    """A última linha desta conta no arquivo é uma queda ainda sem o "voltou"?

    Pergunta ao ARQUIVO, não a uma marca na memória do supervisor: a marca
    morria com o Parar->Iniciar e com a reabertura do bot entre a queda e o
    relogin, e o cartão ficava sem o "voltou" (medido em 27-28/11/2026: 15
    quedas seguidas sem retorno, todas com o bot reaberto no meio).
    Nunca levanta: na dúvida, `False` (não inventa retorno).
    """
    try:
        registros = _HISTORICO.listar(conta)
    except Exception:
        return False
    return bool(registros) and registros[0].get("tipo") != "retorno"


def _casar_retornos(registros: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tira as linhas de retorno e pendura cada uma na queda dela.

    A queda dela é a ÚLTIMA queda da mesma conta antes do retorno -- várias
    quedas seguidas sem voltar (relogin falhando) dão um só retorno, na última.
    """
    quedas_: list[dict[str, Any]] = []
    ultima_por_conta: dict[str, dict[str, Any]] = {}
    for r in sorted(registros, key=lambda r: r.get("quando", 0)):
        if r.get("tipo") == "retorno":
            queda = ultima_por_conta.pop(r.get("conta"), None)
            if queda is not None:
                queda["voltou"] = {"quando": r.get("quando"), "funcao": r.get("funcao")}
            continue
        queda = dict(r)
        quedas_.append(queda)
        ultima_por_conta[r.get("conta")] = queda
    return quedas_


def frase_do_retorno(queda: dict[str, Any]) -> str | None:
    """'Voltou a ficar online às 03:12:40, rodando BC (4min depois)'."""
    voltou = queda.get("voltou")
    if not voltou:
        return None
    quando = voltou.get("quando", 0)
    hora = time.strftime("%H:%M:%S", time.localtime(quando))
    funcao = voltou.get("funcao")
    depois = frase_do_tempo(quando - queda.get("quando", quando))
    return (f"Voltou a ficar online às {hora}"
            + (f", rodando {funcao}" if funcao else ", só logada")
            + (f" ({depois} depois)" if depois else ""))


# ===========================================================================
# PODAR, LER
# ===========================================================================


def podar(agora: float | None = None) -> int:
    """Apaga o que passou de `DIAS_GUARDADOS`. Devolve quantos saíram."""
    return _HISTORICO.podar(agora)


def amigavel(registro: dict[str, Any],
             hoje: date | None = None) -> dict[str, Any]:
    """O registro cru + os campos já em português, prontos para desenhar.

    A tradução acontece AQUI e não na interface: traduzir em dois lugares
    divergiria na primeira frase que
    alguém ajustasse.
    """
    pos = registro.get("posicao")
    return {
        **registro,
        "quando_texto": frase_do_quando(registro.get("quando", 0), hoje),
        "motivo_texto": frase_do_motivo(registro.get("motivo")),
        "fazendo_texto": frase_da_fase(registro.get("fase")),
        "onde_texto": historico.onde(registro.get("local"), pos),
        "rodando_texto": frase_do_tempo(registro.get("segundos_rodando")),
        "voltou_texto": frase_do_retorno(registro),
        "print_caminho": (str(PASTA / registro["print"])
                          if registro.get("print") else None),
        # Só a MINIATURA vai na listagem. O print inteiro é pedido à parte,
        # quando o usuário clica -- 30 quedas com o print inteiro seriam megabytes
        # embutidos em cada carregamento da tela.
        "print_mini": imagem_embutida(
            nome_da_miniatura(registro["print"]) if registro.get("print")
            else None),
    }


def listar(conta: str | None = None, hoje: date | None = None
           ) -> list[dict[str, Any]]:
    """As quedas dos últimos dias, da mais recente para a mais antiga.

    `conta=None` (o padrão da tela) traz todas -- é a pergunta real, "o que
    aconteceu essa noite", que atravessa contas.
    """
    quedas_ = _casar_retornos(_HISTORICO.listar(conta))
    quedas_.sort(key=lambda r: r.get("quando", 0), reverse=True)
    return [amigavel(r, hoje) for r in quedas_]


def contas_com_quedas() -> list[str]:
    """Logins que aparecem no histórico, para o seletor da tela."""
    return _HISTORICO.contas()


# ===========================================================================
# RELATÓRIO DE SUPORTE
# ===========================================================================


def relatorio(registros: list[dict[str, Any]]) -> str:
    """O texto do botão "Copiar relatório". Leva TUDO.

    Este botão existe para chegar ao desenvolvedor, então ele carrega o que a
    tela esconde de propósito: fase crua, coordenadas, PID e as linhas de log.
    Levar só o que está na tela faria o dev receber o mesmo que já viu no print
    do usuário e ter que pedir o arquivo assim mesmo.
    """
    if not registros:
        return "Nenhuma queda nos últimos %d dias." % DIAS_GUARDADOS

    partes = [f"HISTÓRICO DE QUEDAS ({len(registros)} nos últimos "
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
            f"fase={r.get('fase')}",
            f"run={r.get('run')}",
            f"relogin={r.get('relogin')}",
            f"pid={r.get('pid')}",
            f"rodando={r.get('rodando_texto') or '-'}",
            f"motivo_bruto={r.get('motivo')}",
        ]
        partes.append("  [técnico] " + " | ".join(detalhe))
        if r.get("voltou_texto"):
            partes.append(f"  [retorno] {r['voltou_texto']}.")
        if r.get("print_caminho"):
            partes.append(f"  [print] {r['print_caminho']}")
        linhas = r.get("log") or []
        if linhas:
            partes.append(f"  [últimas {len(linhas)} linhas de log]")
            partes.extend(f"    {x}" for x in linhas)
        partes.append("")
    return "\n".join(partes)
