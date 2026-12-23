"""O CANAL DO LOG da tela: o handler que as threads do bot alimentam, a fila,
o histórico que permite refiltrar por conta, e o cursor que a web puxa a
cada ~300 ms.

Saiu do `web_app.py` em 06/10/2026 por responsabilidade (o teto de linhas
do `tests/test_quality_gates_python.py` pediu a divisão). Nada mudou de
comportamento: o `_App` só delega `puxar_log`/`limpar_log` para cá.
"""
from __future__ import annotations

import logging
from collections import deque
from itertools import islice
from typing import Any

from .core import i18n

# Linhas guardadas em memória para permitir refiltrar por conta.
MAX_LINHAS_GUARDADAS = 12000


class _LogHandler(logging.Handler):
    """Enfileira o log para a web, marcando de qual conta veio.

    O nome do logger é sempre `blazes.<login>`, então dá para separar as linhas
    por conta. O handler só dá `append`
    numa `deque` -- operação atômica, sem thread -- e a web puxa em lote.
    """

    def __init__(self, fila: deque[tuple[str, str]]) -> None:
        super().__init__()
        self.fila = fila
        self.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            partes = record.name.split(".", 1)
            conta = partes[1] if len(partes) > 1 else ""
            self.fila.append((conta, self._formatar(record)))
        except Exception:
            pass

    def _formatar(self, record: logging.LogRecord) -> str:
        """Como `self.format(record)`, mas troca o TEMPLATE da mensagem pela
        tradução quando existe uma para `i18n.idioma_atual_do_log()`.

        NUNCA mexe no `record`: outro handler no mesmo logger (o log de dev,
        por exemplo) recebe o MESMO objeto e tem que continuar vendo o PT-BR
        original -- por isso a tradução é uma string calculada aqui, não uma
        mutação em `record.msg`. Sem entrada no catálogo, ou em PT-BR, o
        caminho é idêntico ao de antes desta função existir.
        """
        if i18n.idioma_atual_do_log() == i18n.IDIOMA_PADRAO:
            return self.format(record)
        template = i18n.traduzir_mensagem_de_log(str(record.msg))
        if template == str(record.msg):
            return self.format(record)
        try:
            mensagem = template % record.args if record.args else template
        except Exception:
            return self.format(record)
        hora = self.formatter.formatTime(record, self.formatter.datefmt)
        return f"{hora}  {mensagem}"


class CanalDoLog:
    """A fila das threads, o histórico (janela de `MAX_LINHAS_GUARDADAS`) e
    a contagem por conta. Um por interface."""

    def __init__(self) -> None:
        self.fila: deque[tuple[str, str]] = deque(maxlen=40000)
        self._historico: deque[tuple[str, str]] = deque(maxlen=MAX_LINHAS_GUARDADAS)
        self._contagem_por_conta: dict[str, int] = {}
        self._total = 0

    def guardar(self, conta: str, linha: str) -> None:
        self.fila.append((conta, linha))

    def esquecer_conta(self, login: str) -> None:
        """Conta removida: tira o contador dela (senão o dict só cresce)."""
        self._contagem_por_conta.pop(login, None)

    def puxar(self, desde: Any) -> dict[str, Any]:
        """Drena a fila nova e devolve as linhas novas desde o índice pedido.

        Se o histórico já descartou o `desde` (corte de `MAX_LINHAS_GUARDADAS`),
        devolve tudo o que tem -- o frontend refaz a tela inteira.
        """
        while self.fila:
            conta, linha = self.fila.popleft()
            self._historico.append((conta, linha))
            self._total += 1
            if conta:
                self._contagem_por_conta[conta] = (
                    self._contagem_por_conta.get(conta, 0) + 1
                )

        try:
            desde_i = int(desde)
        except (TypeError, ValueError):
            desde_i = 0
        # ================================================================
        # O CURSOR É ABSOLUTO; A DEQUE É UMA JANELA. TRADUZIR É OBRIGATÓRIO.
        # ================================================================
        #
        # `_total` só cresce (é o número da última linha já enfileirada, de
        # sempre). `_historico` é uma deque com `maxlen=MAX_LINHAS_GUARDADAS`:
        # passado esse teto, ela DESCARTA pela frente e o índice 0 dela deixa de
        # ser a linha 0 da execução.
        #
        # A versão anterior comparava o cursor absoluto direto com
        # `len(self._historico)`:
        #
        #     corte = desde_i if 0 <= desde_i <= len(self._historico) else 0
        #
        # Enquanto o total era menor que o teto, os dois coincidiam e funcionava.
        # NA LINHA 12 001 ele quebra PARA SEMPRE: `desde_i` continua subindo,
        # `len(_historico)` fica preso em 12 000, a condição passa a ser sempre
        # falsa e `corte` vira 0 -- o histórico INTEIRO é devolvido a cada poll de
        # 300 ms, indefinidamente.
        #
        # ISSO É A CAUSA DO CONGELAMENTO DA INTERFACE APÓS HORAS, e explica o
        # sintoma exato relatado: o bot continua rodando (as threads dele não
        # passam por aqui) e só a janela morre. Cada retorno de método `js_api` do
        # pywebview é embutido num literal JS e executado por `evaluate_js`, que
        # chama `webview.Invoke(...)` -- ou seja ~2 MB de script na THREAD DE UI
        # do WebView2, 3,3 vezes por segundo. E o backoff do frontend nunca liga,
        # porque com linhas voltando sempre ele acha que há novidade sempre.
        #
        # A tradução: quantas linhas já saíram pela frente da deque é
        # `_total - len(_historico)`. O cursor do frontend menos isso é a posição
        # dentro da janela. `max(0, ...)` cobre o frontend atrasado (as linhas que
        # ele perdeu não existem mais); `min(..., len)` cobre o cursor à frente do
        # total, que é o poll ocioso e deve devolver vazio.
        descartadas = self._total - len(self._historico)
        corte = max(0, min(desde_i - descartadas, len(self._historico)))
        # `islice` sobre a deque EVITA a cópia integral que `list(self._historico)`
        # fazia a cada poll de 300 ms. Com 12 000 linhas acumuladas, aquela cópia
        # alocava ~3,6 MB por poll x 3,3 polls/s = ~12 MB/s de pressão de GC —
        # era a causa primária do congelamento progressivo da interface após horas.
        novas = [{"conta": c, "linha": l}
                 for c, l in islice(self._historico, corte, None)]
        return {"linhas": novas, "total": self._total,
                "por_conta": dict(self._contagem_por_conta)}

    def limpar(self) -> None:
        self.fila.clear()
        self._historico.clear()
        self._contagem_por_conta.clear()
        self._total = 0
