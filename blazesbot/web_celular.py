"""A porta do CELULAR: os comandos do painel `I:\\Celular`, cumpridos por este processo.

Quem chama é a central do celular, um programa SEM administrador que roda ao lado. Ela lê o endereço e a chave em
`data/celular.json` e pede aqui; como o BlazesBot já é administrador, a ordem sai com esse privilégio sem a central
precisar dele.

A LISTA DE ORDENS É FIXA (`_ORDENS`) e só alcança o que os botões da tela já fazem, pelos mesmos métodos da `Api`, que é
onde moram as recusas (ferramenta em uso, Return Charm). Nunca entra aqui ordem que rode programa,
leia arquivo ou toque em senha. Quando a tela do PC faria uma PERGUNTA, o celular recebe "responda no computador": a
escolha continua sendo do usuário.

Só escuta em 127.0.0.1, com chave nova a cada abertura. No `.exe` nunca abre: é ferramenta do PC do desenvolvedor.
Regras: `docs/INVARIANTES.md`, seção "A porta do celular".
"""
from __future__ import annotations

import functools
import json
import logging
import os
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .core.raiz import raiz_do_bot

_log = logging.getLogger("blazes.celular")

PORTA_DO_CELULAR = True
TAMANHO_MAXIMO = 2000          # bytes; a maior ordem tem menos de 200
PRAZO_DA_LEITURA = 5.0         # s para o pedido chegar inteiro

_RESPONDA_NO_PC = "O Hollow tem uma pergunta para você. Inicie pelo computador."
_DETALHES = ("run_now", "alvo_nome", "alvo_hp", "alvo_hp_max", "bolsa_livre")
_uma_por_vez = threading.RLock()


def um_por_vez(funcao: Any) -> Any:
    """Para o `_App.iniciar`: PC e celular chamam de threads diferentes, e dois ao mesmo tempo criariam dois bots."""
    @functools.wraps(funcao)
    def esperar_a_vez(*args: Any, **kwargs: Any) -> Any:
        with _uma_por_vez:
            return funcao(*args, **kwargs)
    return esperar_a_vez


def retrato(app: Any) -> dict[str, Any]:
    """O que a tela do celular desenha. Sem senha, sem imagem: é pedido a cada 3 s."""
    ao_vivo = app.estado()
    config = app.config
    lideres = config.lideres_do_time_do_app()
    no_ar = {c["uid"]: c for c in ao_vivo["contas"]}
    contas = []
    for c in config.accounts:
        vivo = no_ar.get(c.uid, {})
        contas.append({
            "uid": c.uid,
            "login": c.login,
            "ativa": c.enabled,
            "funcao": config.funcao_ativa_da_conta(c),
            "segue": (lideres.get((c.login or "").strip().lower(), "")
                      or getattr(config.lider_da_cave(c), "login", "")),
            "conectada": bool(vivo.get("conectada")),
            "problema": str(vivo.get("parada") or vivo.get("problema") or ""),
            **{k: vivo.get(k) for k in _DETALHES},
        })
    return {"rodando": ao_vivo["rodando"], "pausado": ao_vivo["pausado"], "contas": contas}


def _iniciar(api: Any, _: dict[str, Any]) -> dict[str, Any]:
    # A tela do PC pergunta o que fazer com estas contas antes de iniciar (`portaoDosItens`).
    pendentes = api.contas_sem_itens_para_apagar()
    if pendentes:
        quem = ", ".join(str(c.get("nick") or c.get("login")) for c in pendentes)
        return {"ok": False, "erro": f"Falta escolher os itens para apagar de {quem}. Inicie pelo computador."}
    return api.iniciar()


_ORDENS = {
    "iniciar": _iniciar,
    "parar": lambda api, _: api.parar(),
    "pausar": lambda api, _: api.pausar(),
    "retomar": lambda api, _: api.retomar(),
}


def cumprir(api: Any, pedido: Any) -> str:
    """Cumpre uma ordem. Devolve o erro para mostrar no celular, ou vazio."""
    ordem = _ORDENS.get(str(pedido.get("ordem"))) if isinstance(pedido, dict) else None
    if ordem is None:
        return "O BlazesBot não conhece esse comando."
    _log.info("CELULAR: %s", pedido["ordem"])
    try:
        with _uma_por_vez:
            r = ordem(api, pedido)
    except Exception:
        _log.exception("CELULAR: a ordem falhou")
        return "O BlazesBot não conseguiu fazer isso. O motivo está no log."
    if r.get("ok"):
        return ""
    if r.get("ajudantes"):
        return _RESPONDA_NO_PC
    return str(r.get("erro") or "\n".join(r.get("erros") or []) or "O BlazesBot recusou o comando.")


def criar_servidor(app: Any, api: Any, chave: str) -> ThreadingHTTPServer:
    """Servidor em 127.0.0.1, numa porta livre escolhida pelo Windows."""

    class Porta(BaseHTTPRequestHandler):
        timeout = PRAZO_DA_LEITURA

        def _responder(self, codigo: int, corpo: dict[str, Any]) -> None:
            dados = json.dumps(corpo).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _e_a_central(self) -> bool:
            """Chave certa, endereço certo e nada de navegador: página de site também alcança 127.0.0.1."""
            certo = (self.headers.get("Host") == f"127.0.0.1:{self.server.server_address[1]}"
                     and "Origin" not in self.headers
                     and secrets.compare_digest(self.headers.get("X-Chave", "").encode(), chave.encode()))
            if not certo:
                self._responder(403, {})
            return certo

        def do_GET(self) -> None:
            if self._e_a_central():
                try:
                    self._responder(200, retrato(app))
                except OSError:
                    pass  # a central desistiu de esperar

        def do_POST(self) -> None:
            if not self._e_a_central():
                return
            try:
                tamanho = int(self.headers.get("Content-Length", ""))
                if not 0 < tamanho <= TAMANHO_MAXIMO:
                    raise ValueError(tamanho)
                pedido = json.loads(self.rfile.read(tamanho))
            except (ValueError, OSError):
                self._responder(400, {})
                return
            self._responder(200, {"erro": cumprir(api, pedido)})

        def log_message(self, *_: Any) -> None:
            """Calado: um pedido a cada 3 s encheria o console."""

    class Servidor(ThreadingHTTPServer):
        allow_reuse_address = False   # no Windows, `True` deixaria outro programa dividir a porta

    return Servidor(("127.0.0.1", 0), Porta)


def abrir(app: Any, api: Any) -> None:
    """Sobe a porta e grava onde ela está. Falhar aqui nunca impede o bot de abrir."""
    if not PORTA_DO_CELULAR or getattr(sys, "frozen", False):
        return
    try:
        chave = secrets.token_urlsafe(32)
        servidor = criar_servidor(app, api, chave)
        destino = raiz_do_bot() / "data" / "celular.json"
        temporario = destino.with_suffix(".tmp")
        temporario.write_text(json.dumps({"porta": servidor.server_address[1], "chave": chave}), encoding="ascii")
        os.replace(temporario, destino)
        threading.Thread(target=servidor.serve_forever, name="porta-do-celular", daemon=True).start()
    except OSError as exc:
        _log.warning("CELULAR: a porta não abriu: %s", exc)
