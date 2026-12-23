"""A fonte da interface Vue, lida pelos testes de guarda da interface.

Até a troca de 29/09/2026 esses testes liam o legado (`web/main.js`,
`web/index.html`). Cada garantia deles foi REESCRITA contra a Vue -- nunca
apagada (`docs/INVARIANTES.md`, "A migração para Vue") -- e este módulo é o
lugar único de onde eles leem o código novo.

Não começa com `test_` de propósito: o pytest não o coleta, só é importado.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# A tela do app é a VERSÃO 3 (`web/v3.html`, a página que a janela abre). A v1
# (`web/src`) e a v2 (`web/src-v2`) saíram em 13/10/2026, a pedido do usuário;
# até ali estes testes ainda liam a v1, que o app já não abria.
SRC = RAIZ / "web" / "src-v3"
DIST = RAIZ / "dist"


def ler(caminho: str) -> str:
    """Um arquivo pelo caminho relativo à raiz do projeto."""
    return (RAIZ / caminho).read_text(encoding="utf-8")


def arquivos(base: Path = SRC) -> list[Path]:
    """Todo `.vue` e `.js` da Vue, em ordem estável."""
    return sorted(list(base.rglob("*.vue")) + list(base.rglob("*.js")))


def componente(nome: str) -> str:
    """Um arquivo da Vue pelo NOME, onde quer que ele more em `web/src-v3`."""
    achados = [p for p in arquivos() if p.name == nome]
    assert len(achados) == 1, f"{nome}: esperava 1 arquivo em web/src-v3, achei {achados}"
    return achados[0].read_text(encoding="utf-8")


def sem_comentarios(texto: str) -> str:
    """Sem os comentários: eles CITAM o defeito que consertaram, e buscar a
    citação reprovaria justamente a documentação que impede a volta dele."""
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$|\s//\s.*$", "", texto)


def tudo(com_comentarios: bool = False) -> str:
    """O código da Vue inteiro, concatenado."""
    texto = "\n".join(p.read_text(encoding="utf-8") for p in arquivos())
    return texto if com_comentarios else sem_comentarios(texto)


def estilos() -> str:
    """Todo o CSS que a Vue carrega: o compartilhado, a camada dela e o
    `<style>` de cada componente."""
    partes = [ler("web/src-v3/style.css"), ler("web/src-v3/estilo.css")]
    for p in SRC.rglob("*.vue"):
        partes += re.findall(r"<style[^>]*>(.*?)</style>", p.read_text(encoding="utf-8"), re.S)
    return "\n".join(partes)


def bloco_css(css: str, seletor: str) -> str:
    """O corpo da PRIMEIRA regra com aquele seletor exato."""
    marca = seletor + " {"
    assert marca in css, f"a regra `{seletor}` não existe"
    return css.split(marca, 1)[1].split("}", 1)[0]


def template(texto: str) -> str:
    """Só o `<template>` de um SFC."""
    casou = re.search(r"<template>(.*)</template>", texto, re.S)
    assert casou, "o componente não tem <template>"
    return casou.group(1)


def dicionario() -> dict:
    return json.loads(ler("blazesbot/locales/traducoes.json"))


CHAMADA_DE_TRADUCAO = re.compile(r"""\bt\(\s*["']([a-z][a-z0-9_]*)["']""")
PROPRIEDADE_DE_TRADUCAO = re.compile(
    r"""\b(?:i18n|rotulo|titulo|ajuda|dica|descricao)\s*:\s*["']([a-z][a-z0-9_]*)["']""")
# Chave no formato do dicionário: palavra_palavra (sem o formato, é texto solto).
FORMATO_DE_CHAVE = re.compile(r"^[a-z]+(_[a-z0-9]+)+$")


LITERAL = re.compile(r"""["'`]([a-z][a-z0-9_]*)["'`]""")
# O nome do método da ponte tem o mesmo formato (`chamar("lixo_da_conta")`).
METODO_DA_PONTE = re.compile(r"""\bchamar\(\s*["'][^"']*["']""")


def chaves_de_traducao(base: Path = SRC) -> dict[str, set[str]]:
    """Toda chave de i18n que a Vue usa -> os arquivos onde ela aparece.

    Três formas: a chamada `t("chave")`, as tabelas cujas propriedades são
    chaves por convenção (`rotulo:`, `ajuda:`...) e QUALQUER literal no formato
    de chave que comece por uma família do dicionário (`explica_`, `dica_`...)
    -- é assim que entram a reserva `t(k.dica || "dica_sem_tecla")` e as tabelas
    montadas à mão (`EXPLICACOES` do APP), que as duas primeiras não viam. O
    comentário sai inteiro, até o fim da linha: ele cita chave de exemplo sem
    usá-la.
    """
    familias = {c.split("_", 1)[0] for c in dicionario() if "_" in c}
    usadas: dict[str, set[str]] = {}
    for arq in arquivos(base):
        texto = re.sub(r"<!--.*?-->", "", arq.read_text(encoding="utf-8"), flags=re.S)
        texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
        texto = re.sub(r"(?m)//.*$", "", texto)
        de_familia = [s for s in LITERAL.findall(METODO_DA_PONTE.sub("", texto))
                      if s.split("_", 1)[0] in familias]
        for chave in (CHAMADA_DE_TRADUCAO.findall(texto) + PROPRIEDADE_DE_TRADUCAO.findall(texto)
                      + de_familia):
            if FORMATO_DE_CHAVE.match(chave):
                usadas.setdefault(chave, set()).add(arq.relative_to(RAIZ).as_posix())
    return usadas


def bundle_do_dist() -> str | None:
    """Todo o JavaScript COMPILADO do `dist/` (o que o app de fato roda), ou
    `None` quando o `dist/` não existe (clone novo, portão de commit)."""
    assets = sorted((DIST / "assets").glob("*.js")) if (DIST / "assets").exists() else []
    return "\n".join(p.read_text(encoding="utf-8") for p in assets) or None


def constantes_do_formulario() -> dict[str, float]:
    """As constantes numéricas exportadas por `web/src-v3/editor/formulario.js`."""
    texto = ler("web/src-v3/editor/formulario.js")
    return {nome: float(valor) for nome, valor in
            re.findall(r"export const ([A-Z_]+) = (\d+(?:\.\d+)?);", texto)}
