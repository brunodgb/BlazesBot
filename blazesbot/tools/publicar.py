"""PUBLICA O ÚLTIMO PACOTE COMO RELEASE — é daí que os amigos se atualizam.

    python -m blazesbot.tools.publicar

Pega o ZIP mais novo de `entrega/` e a `versao.txt` que o `empacotar` gravou
na pasta ao lado, e cria a release `<versao>` em `core.atualizador.REPOSITORIO`
(repositório PÚBLICO só de entregas, separado do código-fonte). Usa o GitHub
CLI (`gh`), que faz a autenticação: nenhum token mora neste repositório.

Preparação, uma vez só, na máquina de quem publica:

    winget install GitHub.cli
    gh auth login
    gh repo create brunodgb/BlazesBot-releases --public --add-readme

O `--add-readme` não é enfeite: release precisa de um commit para pendurar a
tag, e `gh release create` recusa repositório vazio.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from ..core.atualizador import ARQUIVO_DA_VERSAO, NOME, REPOSITORIO
from ..core.raiz import raiz_do_bot

# Recém-instalado pelo winget, o `gh` só entra no PATH de janela NOVA -- e o
# terminal do VS Code herda o PATH de quando o VS Code abriu (27/10/2026).
_GH_PADRAO = Path(r"C:\Program Files\GitHub CLI\gh.exe")


def _gh() -> str | None:
    return shutil.which("gh") or (str(_GH_PADRAO) if _GH_PADRAO.exists() else None)


def main() -> int:
    entrega = raiz_do_bot() / "entrega"
    gh = _gh()
    if gh is None:
        print("O GitHub CLI nao esta instalado. Rode: winget install GitHub.cli"
              "\ne depois: gh auth login")
        return 1
    try:
        versao = (entrega / NOME / ARQUIVO_DA_VERSAO).read_text(
            encoding="utf-8").strip()
    except OSError:
        print("Nao achei entrega/BlazesBot/versao.txt. Gere o pacote antes.")
        return 1
    zipes = sorted(entrega.glob(f"{NOME}-*.zip"),
                   key=lambda p: p.stat().st_mtime)
    if not zipes:
        print("Nao achei o ZIP em entrega/. Gere o pacote antes.")
        return 1
    print(f"Publicando {zipes[-1].name} como {versao} em {REPOSITORIO}...")
    retorno = subprocess.run(
        [gh, "release", "create", versao, str(zipes[-1]),
         "--repo", REPOSITORIO, "--title", f"{NOME} {versao}",
         "--notes", "Atualizacao do BlazesBot."]).returncode
    if retorno != 0:
        print("\nA publicacao falhou (mensagem acima). Se o repositorio nao "
              f"existe, crie:\n  gh repo create {REPOSITORIO} --public "
              "--add-readme")
        return 1
    print("\nPublicado. Os amigos veem o aviso na proxima vez que abrirem.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
