"""Dá para trocar este arquivo COM O BOT RODANDO, ou só reiniciando? (só lê AST)

Quem usa: `core/recarga_ao_vivo.py`, a cada commit novo, arquivo por arquivo.
A pergunta é conservadora de propósito (usuário, 24/11/2026: *"desde que não
quebre o bot"*): o que a troca a quente não garante vira REINÍCIO em ponto
seguro (`core/reinicio_seguro.py`). Erro para o lado do reinício custa ~2 s;
erro para o lado da troca custa um bot quebrado calado horas depois.

A QUENTE só quando a mudança é:
  * corpo de função ou de método, com a MESMA assinatura e os mesmos
    decoradores;
  * função, método ou classe NOVOS;
  * constante de módulo que nenhum outro comando do próprio módulo lê na
    carga (default de argumento, outra constante derivada dela).

REINÍCIO quando muda: import, assinatura, decorador, base de classe, qualquer
`__init__`/`__new__`/`__post_init__`, linha de classe que não é método, algo
removido, ou qualquer comando de módulo que não seja def/class/atribuição.

O que este módulo NÃO sabe e o `recarga_ao_vivo` confere em tempo de execução:
outro módulo que copiou a constante (`from x import NOME`), atributo
`self.X` novo que os objetos vivos não têm, e função em execução numa thread.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field

# Métodos que só rodam ao CRIAR o objeto: mudá-los não alcança os objetos vivos.
METODOS_DE_CRIACAO = frozenset({"__init__", "__new__", "__post_init__",
                                "__init_subclass__", "__set_name__"})


@dataclass(frozen=True)
class Veredito:
    """`reinicio` = o motivo (str) ou None, quando dá para trocar a quente."""

    reinicio: str | None
    funcoes: tuple[str, ...] = ()          # "f" ou "Classe.metodo", corpo mudado
    constantes: tuple[str, ...] = ()       # nomes de módulo reatribuídos
    # "Classe.metodo" -> nomes X lidos como `self.X` (métodos mudados ou novos)
    lidos_de_self: dict[str, frozenset[str]] = field(default_factory=dict)


def _chave(no: ast.stmt) -> tuple:
    if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return ("def", no.name)
    if isinstance(no, ast.Assign) and all(isinstance(t, ast.Name) for t in no.targets):
        return ("var", tuple(t.id for t in no.targets))
    if isinstance(no, ast.AnnAssign) and isinstance(no.target, ast.Name):
        return ("var", (no.target.id,))
    if (isinstance(no, ast.Expr) and isinstance(no.value, ast.Constant)
            and isinstance(no.value.value, str)):
        return ("doc",)
    return ("outro", ast.dump(no))


def _indice(corpo: list[ast.stmt]) -> dict[tuple, ast.stmt] | None:
    """Os comandos por chave; None se uma chave repete (não sei casar: reinício)."""
    indice: dict[tuple, ast.stmt] = {}
    for no in corpo:
        chave = _chave(no)
        if chave in indice and chave[0] != "doc":
            return None
        indice[chave] = no
    return indice


def _sem_corpo(no: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    return ast.dump(ast.Module(body=[type(no)(
        name=no.name, args=no.args, body=[ast.Pass()],
        decorator_list=no.decorator_list, returns=no.returns,
        type_params=getattr(no, "type_params", []))], type_ignores=[]))


def _lidos_de_self(no: ast.AST) -> frozenset[str]:
    return frozenset(
        n.attr for n in ast.walk(no)
        if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load)
        and isinstance(n.value, ast.Name) and n.value.id == "self")


class _Comparacao:
    def __init__(self) -> None:
        self.funcoes: list[str] = []
        self.constantes: list[str] = []
        self.lidos: dict[str, frozenset[str]] = {}

    def corpo(self, velho: list[ast.stmt], novo: list[ast.stmt],
              classe: str | None) -> str | None:
        """Compara dois corpos (módulo ou classe); devolve o motivo de reinício."""
        iv, inv = _indice(velho), _indice(novo)
        if iv is None or inv is None:
            return "nome definido duas vezes no mesmo bloco"
        onde = f"{classe}." if classe else ""
        for chave in iv.keys() - inv.keys():
            if chave[0] != "doc":
                return f"removido: {onde}{chave[1] if chave[0] != 'outro' else 'comando'}"
        for chave, no in inv.items():
            antigo = iv.get(chave)
            if antigo is not None and ast.dump(antigo) == ast.dump(no):
                continue
            motivo = self._um(chave, antigo, no, classe, onde)
            if motivo:
                return motivo
        return None

    def _um(self, chave, antigo, no, classe, onde) -> str | None:
        tipo = chave[0]
        if tipo == "doc":
            return None
        if tipo == "outro":
            return f"comando de {'classe' if classe else 'módulo'} mudou ou entrou"
        if tipo == "var":
            if classe:
                return f"atributo de classe {onde}{chave[1][0]} mudou"
            self.constantes.extend(chave[1])
            return None
        if isinstance(no, ast.ClassDef):
            return self._classe(antigo, no, onde)
        if classe and no.name in METODOS_DE_CRIACAO:
            return f"{onde}{no.name} mudou (objetos vivos não o rodam de novo)"
        if antigo is not None and (not isinstance(antigo, type(no))
                                   or _sem_corpo(antigo) != _sem_corpo(no)):
            return f"assinatura ou decorador de {onde}{no.name} mudou"
        nome = f"{onde}{no.name}"
        self.funcoes.append(nome)
        if classe:
            self.lidos[nome] = _lidos_de_self(no)
        return None

    def _classe(self, antigo, no: ast.ClassDef, onde: str) -> str | None:
        if onde:
            return f"classe aninhada {onde}{no.name} mudou"
        if antigo is None:
            return None  # classe nova: ninguém vivo a usa ainda
        if not isinstance(antigo, ast.ClassDef):
            return f"{no.name} trocou de tipo"
        if (ast.dump(ast.Tuple(antigo.bases + antigo.decorator_list, ast.Load()))
                != ast.dump(ast.Tuple(no.bases + no.decorator_list, ast.Load()))
                or [ast.dump(k) for k in antigo.keywords] != [ast.dump(k) for k in no.keywords]):
            return f"base ou decorador da classe {no.name} mudou"
        return self.corpo(antigo.body, no.body, no.name)


def _lidos_na_carga(arvore: ast.Module) -> set[str]:
    """Nomes lidos por comando que roda NA CARGA: default de argumento e o lado
    direito de atribuições de módulo. Constante lida aqui não se propaga sozinha."""
    nomes: set[str] = set()
    for no in arvore.body:
        if isinstance(no, (ast.Assign, ast.AnnAssign)) and no.value is not None:
            nomes |= {n.id for n in ast.walk(no.value) if isinstance(n, ast.Name)}
    for no in ast.walk(arvore):
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for d in no.args.defaults + [d for d in no.args.kw_defaults if d]:
                nomes |= {n.id for n in ast.walk(d) if isinstance(n, ast.Name)}
        if isinstance(no, ast.ClassDef):
            for item in no.body:
                if isinstance(item, (ast.Assign, ast.AnnAssign)) and item.value is not None:
                    nomes |= {n.id for n in ast.walk(item.value) if isinstance(n, ast.Name)}
    return nomes


def classificar(velho: str, novo: str) -> Veredito:
    """O veredito para trocar o fonte `velho` (o que está carregado) pelo `novo`."""
    try:
        av, an = ast.parse(velho), ast.parse(novo)
    except SyntaxError as erro:
        return Veredito(reinicio=f"não compila: {erro}")
    def imports(arvore: ast.Module) -> list[str]:
        return sorted(ast.dump(n) for n in arvore.body
                      if isinstance(n, (ast.Import, ast.ImportFrom)))
    if imports(av) != imports(an):
        return Veredito(reinicio="imports mudaram")
    comp = _Comparacao()
    motivo = comp.corpo(av.body, an.body, None)
    if motivo:
        return Veredito(reinicio=motivo)
    copiadas = sorted(set(comp.constantes) & _lidos_na_carga(an))
    if copiadas:
        return Veredito(reinicio=f"constante lida na carga do módulo: {', '.join(copiadas)}")
    return Veredito(reinicio=None, funcoes=tuple(comp.funcoes),
                    constantes=tuple(comp.constantes), lidos_de_self=comp.lidos)


__all__ = ["METODOS_DE_CRIACAO", "Veredito", "classificar"]
