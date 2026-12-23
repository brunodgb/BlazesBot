"""O portão de commit testa O QUE VAI SER COMMITADO -- e só isso.

A razão de existir está em `blazesbot/tools/portao_de_commit.py`: 22 commits
entraram por cima de uma suíte vermelha, e várias sessões editam a mesma árvore.
O que se trava aqui é o que tornaria o portão inútil ou injusto se regredisse.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from blazesbot.tools import portao_de_commit as portao

RAIZ = Path(__file__).resolve().parents[1]


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def test_exporta_o_INDICE_e_nao_a_edicao_nao_preparada(tmp_path):
    """A edição da vizinha, não preparada, NÃO entra no que é testado."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "a.txt").write_text("preparado", encoding="utf-8")
    _git(repo, "add", "a.txt")
    (repo / "a.txt").write_text("edição da vizinha", encoding="utf-8")

    destino = tmp_path / "exportado"
    portao.exportar(destino, repositorio=repo)

    assert (destino / "a.txt").read_text(encoding="utf-8") == "preparado"


def test_o_ruff_reprova_ANTES_do_pytest(monkeypatch):
    """S14-07 da auditoria: nome indefinido (F821) não é pego por nenhum teste
    estático do portão. O ruff vem primeiro e, vermelho, o pytest nem roda."""
    chamadas = []

    def falso(cmd, **_kw):
        chamadas.append(cmd)
        return subprocess.CompletedProcess(cmd, 1)

    monkeypatch.setattr(portao, "exportar", lambda destino: None)
    monkeypatch.setattr(portao.subprocess, "run", falso)
    assert portao.rodar_o_portao() == 1
    assert len(chamadas) == 1 and "ruff" in chamadas[0], chamadas


def test_o_portao_roda_a_suite_INTEIRA():
    """Teste fora do portão apodrece calado: 67 vermelhos em 23/12/2026."""
    rodados = [t for lote in portao.lotes(RAIZ) for t in lote]
    existem = [p.relative_to(RAIZ).as_posix()
               for p in (RAIZ / "tests").rglob("test_*.py")]
    assert sorted(rodados) == sorted(existem)


def _suite(tmp_path, corpo: str) -> bool:
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(corpo, encoding="utf-8")
    return portao._rodar_a_suite(tmp_path, tmp_path)


def test_um_teste_vermelho_REPROVA(tmp_path):
    assert _suite(tmp_path, "def test_x():\n    assert False\n") is False


def test_a_suite_verde_passa_e_nao_herda_o_GIT_do_hook(tmp_path, monkeypatch):
    """Com o GIT_INDEX_FILE do hook, um teste escreveria no índice do commit."""
    monkeypatch.setenv("GIT_INDEX_FILE", "indice-do-commit")
    assert _suite(tmp_path, "import os\n\n\ndef test_x():\n"
                            "    assert 'GIT_INDEX_FILE' not in os.environ\n") is True


def test_sem_teste_nenhum_o_portao_REPROVA(tmp_path):
    assert portao._rodar_a_suite(tmp_path, tmp_path) is False


def test_o_hook_chama_o_portao():
    hook = (RAIZ / ".githooks" / "pre-commit").read_text(encoding="utf-8")
    assert "blazesbot.tools.portao_de_commit" in hook


def test_o_portao_tem_teto():
    assert 0 < portao.TETO_DO_PORTAO_DE_COMMIT <= 600
