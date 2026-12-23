"""Atualização ao vivo do código do bot, disparada pelo COMMIT (só no DEV).

O USUÁRIO (24/11/2026): *"existe alguma forma de fazer atualizações em tempo
real, para que não precise ficar reabrindo o bot? só aqui no nosso ambiente
DEV"* -- *"desde que não quebre o bot e nem faça ter testes errados"*.

O GATILHO É O COMMIT, NUNCA O SALVAR. Um vigia olha o HEAD a cada
`PASSO_DO_VIGIA`; commit novo traz o código que JÁ passou pelo portão. O fonte
vem do próprio commit (`git show`), nunca do disco: a árvore é compartilhada com
outras sessões, e a edição pela metade da vizinha nunca chega ao bot.

Para cada arquivo do bot que o commit mexeu:
  * `core/recarga_classificador.classificar` decide pelo AST se a troca a
    quente é segura; aqui se conferem as três coisas que só o processo vivo
    responde: outro módulo copiou a constante (`from x import NOME`), um
    método mudado lê `self.X` que os objetos vivos não têm, e a função mudada
    está EM EXECUÇÃO numa thread (aí espera até `TETO_DA_FUNCAO_VIVA`).
  * Seguro: o `jurigged` troca o código das funções no lugar (os objetos
    continuam os mesmos, com o estado deles). Senão, ou na dúvida:
    `core/reinicio_seguro.pedir`, que reinicia o processo em ponto seguro.

O QUE VAI PARA O LOG (para nenhuma análise misturar código velho e novo): toda
aplicação sai em `blazes.recarga` com o hash do commit -- "aplicado a quente" ou
"reinício pedido" --, e o processo novo diz em que commit nasceu.

SEGURAR (teste ao vivo de outra sessão): enquanto `ARQUIVO_PARA_SEGURAR`
existir, nada é aplicado; os commits acumulam e saem juntos quando ele some.

Interruptor `RECARGA_AO_VIVO`. Nunca liga no `.exe` (`sys.frozen`). Sem o
`jurigged` instalado (é dependência só de dev), todo commit do bot reinicia.
"""
from __future__ import annotations

import ast
import importlib
import inspect
import logging
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import reinicio_seguro
from .raiz import raiz_do_bot
from .recarga_classificador import METODOS_DE_CRIACAO, Veredito, classificar

_log = logging.getLogger("blazes.recarga")

RECARGA_AO_VIVO = True
PASSO_DO_VIGIA = 3.0         # s entre olhadas no HEAD (um `git rev-parse`)
TETO_DA_FUNCAO_VIVA = 60.0   # s esperando a função mudada sair de execução
PASSO_DA_FUNCAO_VIVA = 0.5   # s entre perguntas "ela ainda está rodando?"
ARQUIVO_PARA_SEGURAR = Path("data/dev/SEGURAR_RECARGA")
PACOTE = "blazesbot/"

_ligado = False


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=raiz_do_bot(), capture_output=True,
                          check=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout


def _fonte(commit: str, caminho: str) -> str:
    return _git("show", f"{commit}:{caminho}").decode("utf-8").replace("\r\n", "\n")


def _modulo_de(caminho: str):
    """O módulo carregado deste arquivo, pelo CAMINHO (o `web_app` é `__main__`)."""
    alvo = (raiz_do_bot() / caminho).resolve()
    for modulo in list(sys.modules.values()):
        arquivo = getattr(modulo, "__file__", None)
        if arquivo and Path(arquivo).resolve() == alvo:
            return modulo
    return None


def _relevante(caminho: str) -> bool:
    """O que o processo do bot carrega: o pacote, o `main.py` da raiz e o `dist/`."""
    return (caminho.startswith((PACOTE, "dist/"))
            or (caminho.endswith(".py") and "/" not in caminho))


class _Vigia:
    def __init__(self) -> None:
        self.aplicado = _git("rev-parse", "HEAD").decode().strip()
        # Sujos ao abrir: o carregado veio do DISCO, não do commit -- a base é
        # desconhecida, e mudança neles vira reinício.
        status = _git("status", "--porcelain", "--", "blazesbot", "main.py", "dist")
        self.sujos = {linha[3:].strip().strip('"') for linha in
                      status.decode("utf-8", "replace").splitlines()}
        self.arquivos: dict[str, object] = {}   # caminho -> CodeFile do jurigged
        self.codetools = None   # vem na 1ª troca a quente: ver `_carregar_o_jurigged`
        _log.info("RECARGA AO VIVO: vigia ligado no commit %s (%d arquivo(s) do "
                  "bot sujos ao abrir).", self.aplicado[:8], len(self.sujos))

    def _carregar_o_jurigged(self) -> None:
        """Só quando há troca a quente a fazer, não na abertura (22/12/2026).

        O import dele sobe um terminal inteiro (`blessed`) e ocupava ~7 s de thread
        disputando o GIL com as contas, que estavam subindo na mesma hora.
        """
        try:
            self.codetools = importlib.import_module("jurigged.codetools")
        except Exception as erro:   # sem ele, o commit reinicia em ponto seguro
            _log.warning("RECARGA AO VIVO: jurigged não carregou (%r); o commit vai "
                         "reiniciar em ponto seguro (pip install jurigged).", erro)

    # -- o laço ----------------------------------------------------------
    def rodar(self) -> None:
        while True:
            time.sleep(PASSO_DO_VIGIA)
            try:
                self._uma_volta()
            except Exception:
                _log.exception("RECARGA AO VIVO: falha no vigia; sigo olhando")

    def _uma_volta(self) -> None:
        reinicio_seguro.pedido_de_fora()
        if reinicio_seguro.pendente() or ARQUIVO_PARA_SEGURAR.exists():
            return
        head = _git("rev-parse", "HEAD").decode().strip()
        if head == self.aplicado:
            return
        _AST_POR_ARQUIVO.clear()
        mudados = [linha.split("\t") for linha in _git(
            "diff", "--name-status", "--no-renames", self.aplicado, head
        ).decode("utf-8").splitlines()]
        mudados = [(s, c) for s, c in mudados if _relevante(c)]
        motivo, trocas = self._planejar(head, mudados)
        if motivo is None:
            motivo = self._esperar_funcoes_paradas(trocas)
        if motivo is not None:
            reinicio_seguro.pedir(f"commit {head[:8]}: {motivo}")
            return
        if trocas:
            motivo = self._aplicar(trocas)
            if motivo is not None:
                reinicio_seguro.pedir(f"commit {head[:8]}: {motivo}")
                return
            _log.info("RECARGA AO VIVO: commit %s aplicado a quente: %s", head[:8],
                      "; ".join(f"{c}: {', '.join(v.funcoes + v.constantes) or 'nada'}"
                                for c, _, _, v in trocas))
        self.aplicado = head

    # -- decidir -----------------------------------------------------------
    def _planejar(self, head: str, mudados) -> tuple[str | None, list]:
        trocas = []
        for status, caminho in mudados:
            if status != "M" or not caminho.endswith(".py"):
                return f"{caminho} ({status})", []
            if caminho in self.sujos:
                return f"{caminho} estava sujo ao abrir o bot", []
            modulo = _modulo_de(caminho)
            if modulo is None:
                continue  # não carregado: o import futuro já lê o novo
            if modulo.__name__ == "__main__":
                return f"{caminho} é o módulo principal do processo", []
            velho, novo = _fonte(self.aplicado, caminho), _fonte(head, caminho)
            veredito = classificar(velho, novo)
            motivo = veredito.reinicio or self._conferir_vivo(modulo, velho, veredito)
            if motivo:
                return f"{caminho}: {motivo}", []
            if self.codetools is None:
                self._carregar_o_jurigged()
            if self.codetools is None:
                return "jurigged ausente", []
            trocas.append((caminho, velho, novo, veredito))
        return None, trocas

    def _conferir_vivo(self, modulo, velho: str, v: Veredito) -> str | None:
        nome = modulo.__name__
        # Os objetos vivos nasceram do fonte CARREGADO, não do disco (que já é o novo).
        _AST_POR_ARQUIVO[modulo.__file__] = ast.parse(velho)
        for outro in list(sys.modules.values()):
            arq = getattr(outro, "__file__", None) or ""
            if outro is modulo or "blazesbot" not in arq:
                continue
            for c in v.constantes:
                if c in vars(outro) and _importa_de(arq, nome, c):
                    return f"{c} copiada por {outro.__name__}"
        for qual, lidos in v.lidos_de_self.items():
            classe = getattr(modulo, qual.split(".")[0], None)
            if not isinstance(classe, type):
                continue  # classe nova: nenhum objeto vivo
            faltam = lidos - _atributos_conhecidos(classe)
            if faltam:
                return f"{qual} lê self.{', self.'.join(sorted(faltam))}, que os objetos vivos não têm"
        return None

    def _esperar_funcoes_paradas(self, trocas) -> str | None:
        codigos = {}
        for caminho, _, _, v in trocas:
            modulo = _modulo_de(caminho)
            for qual in v.funcoes:
                cod = _codigo_de(modulo, qual)
                if cod is not None:
                    codigos[cod] = f"{caminho}:{qual}"
        if not codigos:
            return None
        inicio = time.monotonic()
        while True:
            vivas = _em_execucao(codigos)
            if not vivas:
                return None
            if time.monotonic() - inicio > TETO_DA_FUNCAO_VIVA:
                return f"em execução há mais de {TETO_DA_FUNCAO_VIVA:.0f}s: {', '.join(sorted(vivas))}"
            time.sleep(PASSO_DA_FUNCAO_VIVA)

    # -- aplicar -----------------------------------------------------------
    def _aplicar(self, trocas) -> str | None:
        self.erros: list[str] = []
        for caminho, velho, novo, _ in trocas:
            modulo = _modulo_de(caminho)
            arquivo = modulo.__file__
            cf = self.arquivos.get(caminho)
            if cf is None:
                cf = self.codetools.CodeFile(arquivo, modulo.__name__, source=velho)
                cf.associate(modulo)
                cf.activity.register(
                    lambda e, c=caminho: self.erros.append(f"{c}: {e!r}")
                    if isinstance(e, BaseException) else None)
                self.arquivos[caminho] = cf
            try:
                cf.merge(self.codetools.CodeFile(arquivo, modulo.__name__, source=novo),
                         order="new")
            except Exception as erro:
                self.erros.append(f"{caminho}: {erro!r}")
            cf.root.stash()
        return f"a troca falhou ({'; '.join(self.erros)})" if self.erros else None


# -- consultas ao processo vivo ----------------------------------------------
_AST_POR_ARQUIVO: dict[str, ast.Module] = {}


def _arvore(arquivo: str) -> ast.Module | None:
    if arquivo not in _AST_POR_ARQUIVO:
        try:
            _AST_POR_ARQUIVO[arquivo] = ast.parse(Path(arquivo).read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            return None
    return _AST_POR_ARQUIVO[arquivo]


def _importa_de(arquivo: str, modulo: str, nome: str) -> bool:
    """`arquivo` faz `from <modulo> import nome` (absoluto ou relativo)?"""
    arvore = _arvore(arquivo)
    if arvore is None:
        return True  # sem ler, na dúvida: copiou
    pacote_do_arquivo = Path(arquivo).with_suffix("").parts
    for no in ast.walk(arvore):
        if not isinstance(no, ast.ImportFrom) or not any(
                a.name in (nome, "*") for a in no.names):
            continue
        if no.level == 0:
            origem = no.module or ""
        else:
            base = list(pacote_do_arquivo[pacote_do_arquivo.index("blazesbot"):-no.level])
            origem = ".".join(base + ([no.module] if no.module else []))
        if origem == modulo:
            return True
    return False


def _atributos_conhecidos(classe: type) -> set[str]:
    """O que um objeto vivo da classe tem: membros da classe e `self.X = ...`
    gravados em qualquer método dela ou das bases do projeto."""
    conhecidos = set(dir(classe))
    for base in classe.__mro__:
        try:
            arquivo = inspect.getsourcefile(base)
        except TypeError:
            continue
        arvore = _arvore(arquivo) if arquivo and "blazesbot" in arquivo else None
        if arvore is None:
            continue
        for no in arvore.body:
            if isinstance(no, ast.ClassDef) and no.name == base.__name__:
                conhecidos |= {
                    n.attr for n in ast.walk(no) if isinstance(n, ast.Attribute)
                    and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name)
                    and n.value.id == "self"}
    return conhecidos


def _codigo_de(modulo, qual: str):
    obj = modulo
    for parte in qual.split("."):
        obj = inspect.getattr_static(obj, parte, None)
        if obj is None:
            return None
    obj = getattr(obj, "fget", None) or getattr(obj, "__func__", None) or obj
    obj = inspect.unwrap(obj) if callable(obj) else obj
    return getattr(obj, "__code__", None)


def _em_execucao(codigos: dict) -> set[str]:
    """Quais dos códigos (e das funções aninhadas neles) têm frame vivo agora."""
    alvos = {}
    for cod, nome in codigos.items():
        pilha = [cod]
        while pilha:
            c = pilha.pop()
            alvos[c] = nome
            pilha += [k for k in c.co_consts if hasattr(k, "co_code")]
    vivas = set()
    eu = threading.get_ident()
    for ident, frame in sys._current_frames().items():
        while frame is not None and ident != eu:
            if frame.f_code in alvos:
                vivas.add(alvos[frame.f_code])
            frame = frame.f_back
    return vivas


def ligar() -> None:
    """Liga o vigia uma vez por processo. No `.exe` ou com o interruptor desligado, nada."""
    global _ligado
    if _ligado or not RECARGA_AO_VIVO or getattr(sys, "frozen", False):
        return
    _ligado = True
    try:
        vigia = _Vigia()
    except (OSError, subprocess.CalledProcessError) as erro:
        _log.warning("RECARGA AO VIVO: sem git (%s); vigia desligado.", erro)
        return
    threading.Thread(target=vigia.rodar, daemon=True, name="recarga-ao-vivo").start()


__all__ = ["ARQUIVO_PARA_SEGURAR", "METODOS_DE_CRIACAO", "PASSO_DO_VIGIA",
           "RECARGA_AO_VIVO", "TETO_DA_FUNCAO_VIVA", "ligar"]
