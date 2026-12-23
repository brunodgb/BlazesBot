"""Lint de Lua 5.0 para o texto que o bot injeta pelo ClientGate.

O Lua do cliente é 5.0 (`_VERSION`, `docs/LUA-DO-CLIENTE.md`): `#t`, o operador
`%`, `goto`, `string.match` e `string.gmatch` não existem lá, e o erro só aparece
ao vivo, como `nil` calado no `lua_value`. Regra 7 do `build.py` do WBOT (P9 do
plano de 07/12/2026), aplicada aos literais passados a `lua_value`/`run_lua`.

Extrai, de cada `.py` de `blazesbot/`, o 1º argumento dessas chamadas: literal,
f-string (o `{...}` vira `0`), modelo com `%`/`.format` (os campos viram `0`) ou
nome de uma constante do mesmo arquivo. Antes de procurar, tira as strings e os
comentários do Lua (o `%` de padrão e o `#` dentro de texto são legítimos).

    python -m blazesbot.tools.lint_lua      # lista os problemas; sai 1 se houver
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CHAMADAS = {"lua_value", "run_lua"}
PROIBIDOS = [
    (re.compile(r"#"), "operador # (Lua 5.0 usa table.getn)"),
    (re.compile(r"%"), "operador % (Lua 5.0 usa math.mod)"),
    (re.compile(r"\bgoto\b"), "goto"),
    (re.compile(r"\bstring\s*\.\s*(match|gmatch)\b"), "string.match/gmatch (Lua 5.0 usa string.find/gfind)"),
]
_LONGO = re.compile(r"\[(=*)\[.*?\]\1\]", re.S)
_COMENTARIO = re.compile(r"--[^\n]*")
_CAMPO_PCT = re.compile(r"%(\([A-Za-z_]\w*\))?[sdi]")


def sem_texto(lua: str) -> str:
    """O código Lua sem strings e sem comentários (cada um vira um espaço)."""
    lua = _LONGO.sub(" ", re.sub(r"--\[(=*)\[.*?\]\1\]", " ", lua, flags=re.S))
    saida, i = [], 0
    while i < len(lua):
        c = lua[i]
        if c in "'\"":
            j = i + 1
            while j < len(lua) and lua[j] != c:
                j += 2 if lua[j] == "\\" else 1
            saida.append(" ")
            i = j + 1
        elif lua.startswith("--", i):
            fim = lua.find("\n", i)
            i = len(lua) if fim < 0 else fim
        else:
            saida.append(c)
            i += 1
    return _COMENTARIO.sub(" ", "".join(saida))


def problemas(lua: str) -> list[str]:
    codigo = sem_texto(lua)
    return [motivo for regex, motivo in PROIBIDOS if regex.search(codigo)]


def _texto(no: ast.AST, constantes: dict[str, str]) -> str | None:
    """O Lua de uma expressão Python, com os campos de formatação trocados por `0`."""
    if isinstance(no, ast.Constant) and isinstance(no.value, str):
        return no.value
    if isinstance(no, ast.JoinedStr):
        return "".join(p.value if isinstance(p, ast.Constant) else "0" for p in no.values)
    if isinstance(no, ast.Name):
        return constantes.get(no.id)
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add):
        a, b = _texto(no.left, constantes), _texto(no.right, constantes)
        return None if a is None and b is None else (a or "0") + (b or "0")
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Mod):
        modelo = _texto(no.left, constantes)
        return None if modelo is None else _CAMPO_PCT.sub("0", modelo).replace("%%", "%")
    if (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute)
            and no.func.attr == "format"):
        modelo = _texto(no.func.value, constantes)
        if modelo is None:
            return None
        return re.sub(r"\{[^{}]*\}", "0", modelo).replace("{{", "{").replace("}}", "}")
    return None


def literais(fonte: str) -> list[tuple[int, str]]:
    """(linha, Lua) de cada chamada `lua_value`/`run_lua` do arquivo."""
    arvore = ast.parse(fonte)
    constantes: dict[str, str] = {}
    for no in ast.walk(arvore):
        if isinstance(no, ast.Assign) and len(no.targets) == 1 and isinstance(no.targets[0], ast.Name):
            texto = _texto(no.value, constantes)
            if texto is not None:
                constantes[no.targets[0].id] = texto
    achados = []
    for no in ast.walk(arvore):
        if not (isinstance(no, ast.Call) and no.args):
            continue
        nome = no.func.attr if isinstance(no.func, ast.Attribute) else getattr(no.func, "id", "")
        if nome in CHAMADAS and (texto := _texto(no.args[0], constantes)) is not None:
            achados.append((no.lineno, texto))
    return achados


def varrer(raiz: Path = RAIZ) -> list[str]:
    erros = []
    for arquivo in sorted(raiz.rglob("*.py")):
        for linha, lua in literais(arquivo.read_text(encoding="utf-8")):
            for motivo in problemas(lua):
                erros.append(f"{arquivo.relative_to(raiz.parent)}:{linha}: {motivo}")
    return erros


assert problemas("local t={} return #t") == ["operador # (Lua 5.0 usa table.getn)"]
assert problemas("return string.find(s, '%d+#') -- 10 % 3") == []
assert problemas("return string.gmatch(s, 'x')")
assert literais("g.lua_value(f'uiX({a})')\nT = 'x %% y'\ng.run_lua(T % ())") == [
    (1, "uiX(0)"), (3, "x % y")]

if __name__ == "__main__":
    achados = varrer()
    print("\n".join(achados) or "Lua 5.0: nenhum problema.")
    sys.exit(1 if achados else 0)
