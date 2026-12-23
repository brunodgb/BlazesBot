"""DIAGNÓSTICO PARA IA: o log bruto vira poucos EVENTOS classificados e agrupados.

O desenho inteiro, a linha de base medida e o que foi recusado estão em
`docs/decisoes/auto-consciencia.md`. Aqui fica o que o código precisa dizer.

=========================================================================
O QUE ISTO FAZ
=========================================================================

Um `logging.Handler` no logger `blazes` (anexado por `main.setup_logging`):

  * todo registro WARNING ou acima -- ou marcado no ponto de origem com
    `extra={"ia": "<CATEGORIA>", "dica": "esperado X, veio Y"}` -- vira um
    evento em `logs/ia/diagnostico.jsonl`, com o ponto exato do código
    (`arquivo`, `linha`, `funcao`, `cadeia` de chamadas), o estado da conta
    lido da memória naquele instante e as últimas linhas de log dela;
  * LAÇO IMPRODUTIVO sai sozinho: a mesma thread logando no mesmo ponto mais
    de `LINHAS_POR_SEGUNDO_QUE_E_LACO` vezes num segundo. Medido em 15/11/2026:
    o maior pico legítimo do dia foi 35 por segundo; os dois defeitos do dia
    passaram de 950;
  * ANTI-FLOOD: a 1ª ocorrência de uma chave (conta, arquivo, linha,
    categoria) grava a linha completa; as repetições dentro de
    `JANELA_DA_REPETICAO` só somam e viram UMA linha de resumo.

=========================================================================
O QUE ISTO NÃO PODE FAZER
=========================================================================

  * LEVANTAR: handler de log nunca derruba quem está logando.
  * PESAR NO CAMINHO QUENTE: registro que não vira evento custa uma busca em
    dicionário e uma soma (medir: `python -m blazesbot.core.diagnostico_ia`).
  * SEGURAR AS OUTRAS CONTAS: a trava larga do `logging.Handler` fica
    desligada; só a contagem corre sob trava (curta). A leitura do estado e o
    disco ficam fora dela.
  * LER TELA, CHAMAR O CLIENTGATE OU PEGAR TRAVA DO BOT ao ler o estado: quem
    loga pode estar segurando uma. É memória, e mais nada.

A escrita é SÍNCRONA de propósito: o evento mais valioso é o que antecede um
travamento, e uma fila em memória o perderia. Quem limita o volume é o
anti-flood.

DEPENDÊNCIA CRUZADA: `core/`, não sabe de ecossistema. Reusa
`ArquivoDeLogLimitado` (teto de linhas e arquivo morto), `quedas` (as últimas
linhas de cada conta) e `logmodo` (fase e run da thread). Quem usa:
`main.setup_logging` (liga), `bot/context.BotContext` (registra a memória da
conta), `core/estrategias` e qualquer ponto que chame `anotar`.
"""
from __future__ import annotations

import atexit
import hashlib
import json
import logging
import os
import sys
import threading
import time
import traceback
import weakref
from collections.abc import Callable
from pathlib import Path

from . import logmodo, quedas
from .log_limitado import ArquivoDeLogLimitado

# Interruptor: False = o handler não é anexado e `anotar` não faz nada.
# Só no código-fonte (ambiente de teste); no `.exe` dos amigos fica desligado
# (usuário, 23/11/2026). O `sys.frozen` do PyInstaller já está posto no import.
DIAGNOSTICO_PARA_IA = not getattr(sys, "frozen", False)

VERSAO_DO_FORMATO = 1
PASTA = Path("logs") / "ia"
ARQUIVO = PASTA / "diagnostico.jsonl"
# Teto do arquivo quente (a poda manda o resto para `logs/ia/arquivo/`).
LINHAS_NO_ARQUIVO = 4000

# Repetição da mesma chave dentro disto só soma (política de anti-flood: no
# pior caso um ponto em laço o dia inteiro dá 1 + 288 linhas).
JANELA_DA_REPETICAO = 300.0
# De quanto em quanto tempo as janelas vencidas são colhidas (preguiçoso: na
# passagem de um evento, sem thread própria).
VARREDURA_DAS_JANELAS = 60.0
# Corte medido (15/11/2026): pico legítimo 35 linhas/s, defeitos 952 a 1.275.
LINHAS_POR_SEGUNDO_QUE_E_LACO = 100

QUADROS_NA_CADEIA = 6
ULTIMAS_LINHAS_NO_ESTADO = 8
TAMANHO_DA_MENSAGEM = 500
TAMANHO_DO_MODELO = 300
# Faxina do contador de rajada: a cada tantos registros, some o que parou.
REGISTROS_ENTRE_FAXINAS = 50_000

ERRO_LOGICA = "ERRO_LOGICA"
GARGALO_TEMPO = "GARGALO_TEMPO"
DESYNC_MEMORIA = "DESYNC_MEMORIA"
LOOP_IMPRODUTIVO = "LOOP_IMPRODUTIVO"
OPORTUNIDADE_MELHORIA = "OPORTUNIDADE_MELHORIA"
AVISO = "AVISO"   # WARNING ainda sem classificação no ponto de origem

_local = threading.local()
_FONTES: dict[str, list[Callable[[], object]]] = {}
_RELATIVOS: dict[str, str] = {}
_captura: Captura | None = None


class _Janela:
    """Uma chave em contagem: quando abriu, quantas repetiu, o que resumir."""

    __slots__ = ("ate", "base", "inicio", "pico", "repeticoes")

    def __init__(self, inicio: float, base: dict) -> None:
        self.inicio = self.ate = inicio
        self.base = base
        self.repeticoes = 0
        self.pico = 0


def _relativo(caminho: str) -> str:
    """`blazesbot/...` a partir do caminho absoluto (ou o nome do arquivo)."""
    rel = _RELATIVOS.get(caminho)
    if rel is None:
        limpo = caminho.replace("\\", "/")
        corte = limpo.rfind("/blazesbot/")
        if corte >= 0:
            rel = limpo[corte + 1:]
        elif limpo.startswith("blazesbot/"):
            rel = limpo            # no pacote (.exe) o caminho já vem relativo
        else:
            rel = limpo.rsplit("/", 1)[-1]
        _RELATIVOS[caminho] = rel
    return rel


def _ecossistema(relativo: str) -> str:
    """Onde o código mora, pelo caminho: `bot/<pasta>/` dá a pasta."""
    partes = relativo.split("/")
    if len(partes) >= 4 and partes[1] == "bot":
        return partes[2]
    return partes[1] if len(partes) >= 3 else "raiz"


def _quando(instante: float) -> str:
    return (time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(instante))
            + f".{int(instante * 1000) % 1000:03d}")


def _quadro_de_origem(caminho: str, linha: int):
    """O quadro de quem logou (para a cadeia e o nome qualificado), ou None."""
    quadro = sys._getframe(2)
    for _ in range(30):
        if quadro is None:
            return None
        if quadro.f_lineno == linha and quadro.f_code.co_filename == caminho:
            return quadro
        quadro = quadro.f_back
    return None


def _cadeia(quadro) -> list[str]:
    """Quem chamou quem, de baixo para cima, só quadros do projeto."""
    cadeia: list[str] = []
    quadro = quadro.f_back if quadro is not None else None
    while quadro is not None and len(cadeia) < QUADROS_NA_CADEIA:
        codigo = quadro.f_code
        # O embrulho da medição (`core/instrumentacao`) aparece entre cada
        # chamada e não diz nada: fica de fora.
        if "blazesbot" in codigo.co_filename and not codigo.co_filename.endswith(
                "instrumentacao.py"):
            nome = getattr(codigo, "co_qualname", codigo.co_name)
            cadeia.append(f"{_relativo(codigo.co_filename)}:{quadro.f_lineno}:{nome}")
        quadro = quadro.f_back
    return cadeia


def _aberta(memoria) -> bool:
    """O `Memory` ainda tem o processo aberto? (`close` zera o handle do pymem)."""
    pm = getattr(memoria, "pm", None)
    return pm is None or bool(getattr(pm, "process_handle", True))


def fonte_de_estado(conta: str, memoria) -> None:
    """Registra um `Memory` da conta (referência fraca: some com a sessão).

    UMA CONTA TEM VÁRIOS: além do da sessão, contextos curtos nascem e fecham
    no meio dela (a limpeza da bolsa, a morte, o time). Por isso guarda-se a
    lista, e a leitura usa o mais NOVO que ainda está vivo e aberto -- o curto
    que fechou não apaga o da sessão (revisão de 16/11/2026).
    """
    try:
        ref = weakref.ref(memoria)
    except TypeError:
        ref = lambda: memoria   # noqa: E731 -- objeto sem referência fraca
    vivas = [r for r in _FONTES.get(conta, ()) if (m := r()) is not None and _aberta(m)]
    _FONTES[conta] = [*vivas[-7:], ref]


def _memoria_de(conta: str):
    for ref in reversed(_FONTES.get(conta, ())):
        memoria = ref()
        if memoria is not None and _aberta(memoria):
            return memoria
    return None


def _conta_de(nome_do_logger: str) -> str:
    """A conta do registro: o logger dela, ou a da thread (logger de módulo)."""
    sufixo = nome_do_logger.partition(".")[2]
    if sufixo in _FONTES:
        return sufixo
    return logmodo.contexto_atual().get("conta") or sufixo


def _ler_estado(conta: str) -> dict:
    """O estado da conta AGORA. Só memória; qualquer erro vira um campo."""
    estado: dict = {}
    contexto = logmodo.contexto_atual()
    for campo in ("fase", "id_run"):
        if contexto.get(campo):
            estado[campo] = contexto[campo]
    memoria = _memoria_de(conta)
    if memoria is not None:
        try:
            estado["viva"] = memoria.alive()
            estado["vida_pct"] = memoria.vida_pct()
            estado["posicao"] = memoria.position()
            estado["em_batalha"] = memoria.in_battle()
            estado["montado"] = memoria.is_mounted()
            estado["bolsa"] = memoria.bag_count()
            # SEM VARRER (21/11/2026): alvo trocado desde a última leitura
            # custaria a varredura das entidades aqui dentro do log, e quem loga
            # pode nem ser a thread dona do cache do alvo. Fica só o id.
            alvo = memoria.alvo_atual(varrer=False)
            if alvo:
                estado["alvo"] = {k: alvo.get(k) for k in
                                  ("id", "nome", "hp", "max_hp", "pos") if k in alvo}
            elif alvo_id := memoria.id_do_alvo():
                estado["alvo"] = {"id": alvo_id}
        except Exception as exc:
            estado["erro"] = repr(exc)[:200]
    ultimas = quedas.ultimas_linhas(conta)[-ULTIMAS_LINHAS_NO_ESTADO:]
    if ultimas:
        estado["ultimas"] = ultimas
    return estado


class Captura(logging.Handler):
    """O handler. Um por processo; ver o topo do módulo."""

    def __init__(self, arquivo: Path | None = None) -> None:
        super().__init__(logging.NOTSET)
        self._trava = threading.Lock()
        self._rajada: dict[tuple, list] = {}     # (thread, arquivo, linha) -> [s, n, janela]
        self._janelas: dict[tuple, _Janela] = {}
        self._varrida_em = 0.0
        self._desde_a_faxina = 0
        self._falhas = 0
        destino = Path(arquivo or ARQUIVO)
        destino.parent.mkdir(parents=True, exist_ok=True)
        self._arquivo = ArquivoDeLogLimitado(
            destino, encoding="utf-8", maximo=LINHAS_NO_ARQUIVO,
            folga=LINHAS_NO_ARQUIVO, arquivar=True)
        self._arquivo.setFormatter(logging.Formatter("%(message)s"))

    def handle(self, record: logging.LogRecord):
        """O `handle` do `logging`, SEM a trava larga dele: ver "O que isto não
        pode fazer". A exclusão que importa é a `_trava`, dentro do `emit`."""
        passou = self.filter(record)
        if isinstance(passou, logging.LogRecord):
            record = passou
        if passou:
            self.emit(record)
        return passou

    # -- caminho quente -----------------------------------------------------

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if getattr(_local, "dentro", False):
                return
            chave = (record.thread, record.pathname, record.lineno)
            segundo = int(record.created)
            laco = None
            with self._trava:
                cont = self._rajada.get(chave)
                if cont is None or cont[0] != segundo:
                    if cont is not None and cont[2] is not None:
                        cont[2].pico = max(cont[2].pico, cont[1])
                    self._rajada[chave] = [segundo, 1, None]
                else:
                    cont[1] += 1
                    if cont[1] == LINHAS_POR_SEGUNDO_QUE_E_LACO:
                        laco = cont
                self._desde_a_faxina += 1
                if self._desde_a_faxina >= REGISTROS_ENTRE_FAXINAS:
                    self._faxina(segundo)
            marca = getattr(record, "ia", None)
            if laco is None and marca is None and record.levelno < logging.WARNING:
                return
            _local.dentro = True
            try:
                if laco is not None:
                    janela = self._evento(record, LOOP_IMPRODUTIVO, "erro", "rajada")
                    # Sob a trava, e só agora: enquanto `_evento` lia a memória
                    # e o disco, o segundo pode ter virado com `laco[2]` ainda
                    # vazio -- e o pico daquele segundo se perdia.
                    with self._trava:
                        laco[2] = janela
                        if janela is not None and self._rajada.get(chave) is not laco:
                            self._dobrar_o_pico(laco)
                if marca is not None or record.levelno >= logging.WARNING:
                    erro = record.levelno >= logging.ERROR or bool(record.exc_info)
                    self._evento(
                        record, str(marca) if marca else (ERRO_LOGICA if erro else AVISO),
                        "erro" if erro else ("aviso" if record.levelno >= logging.WARNING
                                             else "info"), "log",
                        discriminador=getattr(record, "discriminador", None))
            finally:
                _local.dentro = False
        except Exception:
            self._falhou("emit")   # handler de log NUNCA derruba quem está logando

    def _falhou(self, onde: str) -> None:
        """Falha do PRÓPRIO diagnóstico: conta, e grava a 1ª como evento.

        Sem isto o diagnóstico ficava cego calado. Uma linha só por processo
        (mais seria flood do defeito que já está registrado), com categoria
        para o `relatorio_ia` mostrá-la."""
        self._falhas += 1
        if self._falhas > 1:
            return
        try:
            self._gravar({"v": VERSAO_DO_FORMATO, "ts": _quando(time.time()),
                          "severidade": "erro", "categoria": ERRO_LOGICA,
                          "ponto": "diagnostico-ia", "origem": "falha_interna",
                          "codigo": {"arquivo": "blazesbot/core/diagnostico_ia.py",
                                     "funcao": onde},
                          "msg": "o diagnóstico para IA falhou e pode ter perdido eventos",
                          "exc": traceback.format_exc()[-1500:]})
        except Exception:
            pass   # nem o disco responde: não há a quem contar

    def _faxina(self, segundo: int) -> None:
        """Tira do contador de rajada quem não loga há um minuto (sob a trava)."""
        self._desde_a_faxina = 0
        for chave in [c for c, v in self._rajada.items() if v[0] < segundo - 60]:
            self._dobrar_o_pico(self._rajada.pop(chave))

    @staticmethod
    def _dobrar_o_pico(cont: list) -> None:
        """Leva a contagem do segundo do contador para o pico da janela do laço."""
        if cont[2] is not None:
            cont[2].pico = max(cont[2].pico, cont[1])

    # -- evento -------------------------------------------------------------

    def _evento(self, record, categoria: str, severidade: str, origem: str,
                quadro=None, conta: str | None = None,
                discriminador: str | None = None) -> _Janela | None:
        """Grava a 1ª ocorrência da chave; as seguintes só somam na janela.

        `discriminador` separa eventos do MESMO ponto de código que não são o
        mesmo fato (ex.: a chave da estratégia suspensa, uma por NPC)."""
        agora = record.created
        conta = conta if conta is not None else _conta_de(record.name)
        chave = (conta, record.pathname, record.lineno, categoria, discriminador)
        with self._trava:
            janela = self._janelas.get(chave)
            if janela is not None and agora - janela.inicio < JANELA_DA_REPETICAO:
                janela.repeticoes += 1
                janela.ate = agora
                # A varredura também roda aqui: um ponto que só repete (nenhuma
                # chave nova) não pode segurar o resumo das janelas vencidas.
                colhidas = []
                if agora - self._varrida_em >= VARREDURA_DAS_JANELAS:
                    self._varrida_em = agora
                    colhidas = self._colher(agora, poupar=chave)
            else:
                colhidas = None
        if colhidas is not None:
            for vencida in colhidas:
                self._resumir(vencida)
            return janela
        with self._trava:
            janela = self._janelas.get(chave)
            if janela is not None and agora - janela.inicio < JANELA_DA_REPETICAO:
                janela.repeticoes += 1   # outra thread abriu no intervalo
                janela.ate = agora
                return janela
            vencidas = [janela] if janela is not None else []
            relativo = _relativo(record.pathname)
            nova = self._janelas[chave] = _Janela(agora, {
                "conta": conta or None, "ecossistema": _ecossistema(relativo),
                "severidade": severidade, "categoria": categoria})
            if agora - self._varrida_em >= VARREDURA_DAS_JANELAS:
                self._varrida_em = agora
                vencidas += self._colher(agora, poupar=chave)
        # Daqui em diante, FORA da trava: memória do jogo e disco.
        try:
            self._gravar_a_primeira(nova, record, origem, quadro, conta, relativo, agora)
        finally:
            for vencida in vencidas:
                self._resumir(vencida)
        return nova

    def _gravar_a_primeira(self, nova: _Janela, record, origem: str, quadro,
                           conta: str, relativo: str, agora: float) -> None:
        """A linha completa da 1ª ocorrência de uma janela."""
        if quadro is None:
            quadro = _quadro_de_origem(record.pathname, record.lineno)
        funcao = (getattr(quadro.f_code, "co_qualname", None)
                  if quadro is not None else None) or record.funcName
        modelo = str(record.msg)[:TAMANHO_DO_MODELO]
        nova.base["codigo"] = {"arquivo": relativo, "linha": record.lineno,
                               "funcao": funcao}
        nova.base["ponto"] = hashlib.blake2s(
            f"{relativo}|{funcao}|{modelo}".encode("utf-8", "replace"),
            digest_size=5).hexdigest()
        linha = {"v": VERSAO_DO_FORMATO, "ts": _quando(agora), **nova.base,
                 "origem": origem}
        linha["codigo"] = {**nova.base["codigo"], "cadeia": _cadeia(quadro)}
        try:
            linha["msg"] = record.getMessage()[:TAMANHO_DA_MENSAGEM]
        except Exception:
            # Log com formatação quebrada (args a mais, tipo errado) é DEFEITO a
            # registrar, não motivo para perder o evento.
            linha["msg"] = f"{modelo} | args={record.args!r}"[:TAMANHO_DA_MENSAGEM]
            linha["dica"] = "a mensagem de log não formata com os argumentos dados"

        linha["modelo"] = modelo
        dica = getattr(record, "dica", None)
        if dica and "dica" not in linha:
            linha["dica"] = str(dica)[:TAMANHO_DA_MENSAGEM]
        dados = getattr(record, "dados", None)
        if dados is not None:
            linha["dados"] = dados
        if origem == "rajada":
            linha["limiar_por_segundo"] = LINHAS_POR_SEGUNDO_QUE_E_LACO
        if record.exc_info:
            linha["exc"] = logging.Formatter().formatException(record.exc_info)[-1500:]
        linha["estado"] = _ler_estado(conta)
        linha["repeticoes"] = 1
        self._gravar(linha)

    def _colher(self, agora: float, poupar=None) -> list[_Janela]:
        """Tira as janelas vencidas (sob a trava) e devolve as que têm o que dizer."""
        vencidas = [c for c, j in self._janelas.items()
                    if c != poupar and agora - j.inicio >= JANELA_DA_REPETICAO]
        colhidas = [self._janelas.pop(c) for c in vencidas]
        if colhidas:
            for cont in self._rajada.values():
                if cont[2] in colhidas:
                    self._dobrar_o_pico(cont)
        return colhidas

    def _resumir(self, janela: _Janela) -> None:
        """A linha de resumo de uma janela que repetiu (ou mediu um pico).

        `repeticoes` aqui = as ocorrências DEPOIS da 1ª (que já saiu na linha
        completa com `repeticoes: 1`). Total da janela = 1 + este número; é
        assim que o `relatorio_ia` soma."""
        if not janela.repeticoes and not janela.pico:
            return
        linha = {"v": VERSAO_DO_FORMATO, "ts": _quando(janela.ate), **janela.base,
                 "origem": "repeticao", "repeticoes": janela.repeticoes,
                 "desde": _quando(janela.inicio), "ate": _quando(janela.ate)}
        if janela.pico:
            linha["pico_por_segundo"] = janela.pico
        self._gravar(linha)

    def _gravar(self, linha: dict) -> None:
        texto = json.dumps(linha, ensure_ascii=False, default=str)
        self._arquivo.handle(logging.LogRecord(
            "blazes.ia", logging.INFO, "", 0, texto, None, None))

    def fechar_janelas(self) -> None:
        """Resume o que está aberto (encerramento do processo, ou teste)."""
        with self._trava:
            abertas = list(self._janelas.values())
            self._janelas.clear()
            for cont in self._rajada.values():
                self._dobrar_o_pico(cont)
        for janela in abertas:
            try:
                self._resumir(janela)
            except Exception:
                pass

    def close(self) -> None:
        try:
            self.fechar_janelas()
            self._arquivo.close()
        finally:
            super().close()


def instalar() -> Captura | None:
    """Anexa a captura ao logger `blazes`. Idempotente; None se desligado."""
    global _captura
    if not DIAGNOSTICO_PARA_IA:
        return None
    if _captura is None:
        from .atualizador import versao_local

        _captura = Captura()
        logging.getLogger("blazes").addHandler(_captura)
        atexit.register(_captura.fechar_janelas)
        _captura._gravar({"v": VERSAO_DO_FORMATO, "ts": _quando(time.time()),
                          "origem": "sessao", "versao": versao_local() or "fonte",
                          "pid": os.getpid()})
    return _captura


def descarregar() -> None:
    """Resume as janelas abertas. Para quem sai por `os._exit` (sem atexit)."""
    if _captura is not None:
        _captura.fechar_janelas()


def anotar(categoria: str, dica: str, *, conta: str | None = None,
           severidade: str = "aviso", dados: dict | None = None,
           profundidade: int = 0) -> None:
    """Evento direto, de quem não está logando. O ponto é o de quem chamou
    (`profundidade` = quantos quadros acima, para auxiliares)."""
    captura = _captura
    if captura is None or getattr(_local, "dentro", False):
        return
    try:
        quadro = sys._getframe(1 + profundidade)
        registro = logging.LogRecord(
            f"blazes.{conta}" if conta else "blazes", logging.WARNING,
            quadro.f_code.co_filename, quadro.f_lineno, dica, None, None,
            func=quadro.f_code.co_name)
        registro.dica, registro.dados = dica, dados
        _local.dentro = True
        try:
            captura._evento(registro, categoria, severidade, "codigo", quadro, conta,
                            discriminador=(dados or {}).get("chave"))
        finally:
            _local.dentro = False
    except Exception:
        captura._falhou("anotar")   # diagnóstico nunca derruba quem o chama


def medir_custo(registros: int = 200_000) -> float:
    """Nanossegundos por registro que NÃO vira evento (o caminho quente)."""
    import tempfile

    with tempfile.TemporaryDirectory() as pasta:
        captura = Captura(Path(pasta) / "medida.jsonl")
        try:
            registro = logging.LogRecord("blazes.medida", logging.INFO, __file__,
                                         1, "linha %s", (1,), None)
            comeco = time.perf_counter_ns()
            for i in range(registros):
                # Um segundo novo a cada 50: o contador nunca chega ao corte.
                registro.created = float(i // 50)
                captura.emit(registro)
            return (time.perf_counter_ns() - comeco) / registros
        finally:
            captura.close()


if __name__ == "__main__":   # diagnóstico manual: python -m blazesbot.core.diagnostico_ia
    sys.stdout.write(f"custo por registro sem evento: {medir_custo():.0f} ns\n")
