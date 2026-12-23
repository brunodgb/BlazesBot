"""ESTRATÉGIAS POR CONTA: "vale tentar o método primário agora?"

O desenho e o porquê de cada número estão em
`docs/decisoes/auto-consciencia.md`, seção 8.

Para pontos que têm MÉTODO PRIMÁRIO E RESERVA e decidem raramente (segundos a
minutos entre uma decisão e outra; NUNCA dentro de laço de combate ou de
navegação). O bot já fazia isto à mão, um arquivo por caso
(`data/autowalk_suspenso.json`, a poção vazia lembrada 30 min); esta é a peça
comum:

    est = estrategias.da_conta(login)
    if est.vale("venda.pela_memoria"):
        vendidos = vender_pela_memoria(...)
        est.resultado("venda.pela_memoria", vendidos is not None, segundos)
    if vendidos is None:
        vendidos = vender_pelos_cliques(...)      # a reserva de sempre

`FALHAS_PARA_SUSPENDER` falhas SEGUIDAS suspendem a chave por
`SUSPENSAO_INICIAL`. Vencido o prazo, `vale` volta a dizer sim (a tentativa de
prova): deu certo, zera; falhou, suspende de novo pelo dobro, até
`SUSPENSAO_MAXIMA`. Ao suspender, sai um evento no `diagnostico_ia` com o
ponto do código que chamou -- "este método não funciona nesta conta" passa a
ser um fato escrito, e não sete runs presas.

O QUE ISTO NÃO FAZ: não muda teto, não muda tecla, não reordena métodos. A
ordem entre primário e reserva é regra do projeto (`MEMÓRIA PRIMEIRO`);
suspender não é apagar -- o primário volta a ser tentado sozinho.

Os números são POLÍTICA de operação, não medição do jogo, e repetem os que o
código já usava: "3 vezes seguidas" (venda, perímetro), 30 min (poção vazia),
2 h (AutoWalk).

`core/`: não sabe de ecossistema. Um arquivo por conta
(`data/estrategias/<login>.json`): nenhuma conta espera a outra. Escrita
atômica; arquivo ilegível começa vazio; nada aqui levanta.
"""
from __future__ import annotations

import atexit
import json
import os
import threading
import time
from pathlib import Path

from . import diagnostico_ia

# Interruptor: False = `vale` sempre diz sim (as médias seguem sendo anotadas).
ESTRATEGIAS_ADAPTATIVAS = True

PASTA = Path("data") / "estrategias"
FALHAS_PARA_SUSPENDER = 3
SUSPENSAO_INICIAL = 1800.0
SUSPENSAO_MAXIMA = 7200.0
# Média móvel: quanto a amostra nova pesa (0,2 = as ~10 últimas mandam).
PESO_DA_AMOSTRA_NOVA = 0.2
# O arquivo é regravado quando a suspensão muda, ou no máximo a cada isto.
GRAVAR_NO_MAXIMO_A_CADA = 30.0

_CONTAS: dict[str, Estrategias] = {}
_TRAVA_DAS_CONTAS = threading.Lock()


def _novo() -> dict:
    return {"n": 0, "falhas_seguidas": 0, "suspensoes": 0, "suspensa_ate": 0,
            "sucesso_ema": None, "segundos_ema": None}


def _saneado(lido: dict) -> dict:
    """Os campos de `_novo()` com o tipo certo; o que não converte volta ao inicial."""
    estado = _novo()
    for campo, inicial in estado.items():
        valor = lido.get(campo, inicial)
        try:
            if inicial is None:
                estado[campo] = None if valor is None else float(valor)
            else:
                estado[campo] = type(inicial)(valor)
        except (TypeError, ValueError):
            pass
    if "ultima" in lido:
        estado["ultima"] = lido["ultima"]
    return estado


def _media(antiga: float | None, nova: float) -> float:
    if antiga is None:
        return nova
    return antiga + PESO_DA_AMOSTRA_NOVA * (nova - antiga)


class Estrategias:
    """As chaves de UMA conta. Use `da_conta(login)`, que guarda uma por login."""

    def __init__(self, conta: str, pasta: Path | None = None) -> None:
        self.conta = conta
        self._arquivo = Path(pasta or PASTA) / f"{conta}.json"
        self._trava = threading.Lock()
        self._chaves: dict[str, dict] = self._ler()
        self._gravado_em = 0.0
        self._sujo = False

    def _ler(self) -> dict[str, dict]:
        """O arquivo da conta. Chave que não é dict some; campo que falta volta
        com o valor inicial (arquivo editado à mão ou de outra versão)."""
        try:
            dados = json.loads(self._arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(dados, dict):
            return {}
        return {str(k): _saneado(v) for k, v in dados.items() if isinstance(v, dict)}

    def _gravar(self) -> None:
        """Atômico (`.tmp` + `os.replace`). Falhou (arquivo aberto por um
        antivírus, disco)? Fica sujo e a próxima chamada tenta de novo."""
        temporario = self._arquivo.with_suffix(".tmp")
        try:
            self._arquivo.parent.mkdir(parents=True, exist_ok=True)
            temporario.write_text(json.dumps(self._chaves, ensure_ascii=False, indent=1),
                                  encoding="utf-8")
            os.replace(temporario, self._arquivo)
            self._sujo, self._gravado_em = False, time.time()
        except OSError:
            pass

    def vale(self, chave: str) -> bool:
        """Vale tentar o primário desta chave agora?"""
        if not ESTRATEGIAS_ADAPTATIVAS:
            return True
        with self._trava:
            estado = self._chaves.get(chave)
            try:
                return estado is None or float(estado.get("suspensa_ate") or 0) <= time.time()
            except (TypeError, ValueError):
                return True   # valor ilegível no arquivo: tenta o primário

    def suspensa_ate(self, chave: str) -> float:
        """Até quando a chave está suspensa (0 = não está). Para o log de quem usa."""
        with self._trava:
            ate = (self._chaves.get(chave) or {}).get("suspensa_ate") or 0
        return ate if ESTRATEGIAS_ADAPTATIVAS and ate > time.time() else 0.0

    def resultado(self, chave: str, ok: bool, segundos: float | None = None, *,
                  categoria: str = diagnostico_ia.OPORTUNIDADE_MELHORIA) -> None:
        """Anota o desfecho de UMA tentativa do primário."""
        agora = time.time()
        prazo = 0.0
        with self._trava:
            estado = self._chaves.setdefault(chave, _novo())
            estado["n"] += 1
            estado["ultima"] = agora
            estado["sucesso_ema"] = _media(estado["sucesso_ema"], 1.0 if ok else 0.0)
            if segundos is not None:
                estado["segundos_ema"] = _media(estado["segundos_ema"], segundos)
            mudou = False
            if ok:
                mudou = bool(estado["suspensoes"] or estado["suspensa_ate"])
                estado["falhas_seguidas"] = estado["suspensoes"] = 0
                estado["suspensa_ate"] = 0
            else:
                estado["falhas_seguidas"] += 1
                if estado["falhas_seguidas"] >= FALHAS_PARA_SUSPENDER:
                    prazo = min(SUSPENSAO_INICIAL * 2 ** estado["suspensoes"],
                                SUSPENSAO_MAXIMA)
                    estado["suspensoes"] += 1
                    estado["suspensa_ate"] = agora + prazo
                    mudou = True
            falhas = estado["falhas_seguidas"]
            self._sujo = True
            if mudou or agora - self._gravado_em >= GRAVAR_NO_MAXIMO_A_CADA:
                self._gravar()
        if prazo and ESTRATEGIAS_ADAPTATIVAS:
            diagnostico_ia.anotar(
                categoria,
                f"estratégia {chave!r} falhou {falhas} vezes seguidas nesta conta: "
                f"primário suspenso por {prazo / 60:.0f} min, a reserva assume",
                conta=self.conta, profundidade=1,
                dados={"chave": chave, "falhas_seguidas": falhas,
                       "suspensa_por_s": prazo})

    def gravar_se_sujo(self) -> None:
        with self._trava:
            if self._sujo:
                self._gravar()


def da_conta(conta: str) -> Estrategias:
    """As estratégias da conta (uma instância por login, para o processo todo)."""
    with _TRAVA_DAS_CONTAS:
        estrategias = _CONTAS.get(conta)
        if estrategias is None:
            estrategias = _CONTAS[conta] = Estrategias(conta)
        return estrategias


@atexit.register
def gravar_tudo() -> None:
    """Grava o que está pendente. Também para quem sai por `os._exit`."""
    for estrategias in list(_CONTAS.values()):
        try:
            estrategias.gravar_se_sujo()
        except Exception:
            pass
