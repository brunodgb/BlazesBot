"""O PORTÃO DE COMMIT: a suíte INTEIRA roda sobre O QUE VAI SER COMMITADO.

=========================================================================
POR QUE EXISTE
=========================================================================

Entre 20 e 25/09/2026, 22 commits entraram por cima de uma suíte vermelha
(`vendedor.py` acima do teto da catraca de tamanho). A regra "rode a suíte
inteira" estava escrita; faltava o que a torna impossível de pular.

ATÉ 23/12/2026 rodavam só 12 arquivos daqui, e o resto apodreceu calado: 67
testes vermelhos no HEAD, no meio dos quais um retrocesso de verdade não
apareceria. Defeito consertado não volta: o teste que o prende roda em TODO commit.

=========================================================================
POR QUE O ÍNDICE, E NÃO A ÁRVORE DE TRABALHO
=========================================================================

Várias sessões editam esta árvore ao mesmo tempo (`CLAUDE.md`, regra 0b). Um
portão que rodasse na árvore de trabalho reprovaria o commit de uma sessão pela
edição NÃO PREPARADA da vizinha -- medido em 25/09/2026: sete arquivos de outra
sessão desatualizaram o `docs/TEMPOS.md` enquanto esta trabalhava.

Então o portão exporta o ÍNDICE para uma pasta temporária e roda os testes LÁ.
`git checkout-index` respeita o `GIT_INDEX_FILE` que o próprio git monta num
`git commit -- <caminhos>`: o que é testado é exatamente o que vai ser gravado.

=========================================================================
USO
=========================================================================

    python -m blazesbot.tools.portao_de_commit
        O hook (`.githooks/pre-commit`). Sai com o código do ruff ou do pytest.

    python -m blazesbot.tools.portao_de_commit --regenerar <arquivos...>
        Regenera os índices GERADOS (`docs/TEMPOS.md`, `docs/INTERRUPTORES.md`)
        sobre HEAD + os seus arquivos -- sem a edição da vizinha -- e copia o
        resultado para a árvore. Commite os dois junto com os seus arquivos.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

# A suíte em N processos (73 s em série, 35 s em 4, com 8 contas), abaixo da prioridade
# normal: as contas farmam nesta mesma máquina durante o commit.
PROCESSOS_DO_PORTAO = 4

# O teto é a garantia de que um teste preso não segura o commit para sempre -- a
# lição do pytest que rodou 119 h.
TETO_DO_PORTAO_DE_COMMIT = 300

INDICES_GERADOS = ("docs/TEMPOS.md", "docs/INTERRUPTORES.md")
GERADORES = ("blazesbot.core.indice_de_tempos", "blazesbot.core.indice_de_constantes")


def exportar(destino: Path, *, repositorio: Path = RAIZ,
             env: dict[str, str] | None = None) -> None:
    """Grava em `destino` o conteúdo do ÍNDICE (o que vai ser commitado)."""
    subprocess.run(
        ["git", "checkout-index", "--all", f"--prefix={destino.as_posix()}/"],
        cwd=repositorio, env=env, check=True)


def lotes(pasta: Path) -> list[list[str]]:
    """Todo arquivo de teste de `pasta`, repartido entre os processos."""
    testes = sorted(p.relative_to(pasta).as_posix()
                    for p in (pasta / "tests").rglob("test_*.py"))
    return [testes[i::PROCESSOS_DO_PORTAO] for i in range(PROCESSOS_DO_PORTAO)
            if testes[i::PROCESSOS_DO_PORTAO]]


def _rodar_a_suite(pasta: Path, saidas: Path) -> bool:
    """A suíte de `pasta` em paralelo; imprime só o que reprovou. `True` = verde."""
    # O git do hook exporta GIT_INDEX_FILE/GIT_DIR: herdados, o teste que chama o
    # git num repositório temporário escreveria no índice DESTE commit.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    limite = time.monotonic() + TETO_DO_PORTAO_DE_COMMIT
    rodando = []
    for i, lote in enumerate(lotes(pasta)):
        saida = saidas / f"lote-{i}.txt"
        with saida.open("wb") as destino:
            rodando.append((saida, subprocess.Popen(
                [sys.executable, "-m", "pytest", "-q", "--tb=short",
                 "-p", "no:cacheprovider", *lote],
                cwd=pasta, env=env, stdout=destino, stderr=subprocess.STDOUT,
                creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)))
    verde = bool(rodando)
    try:
        for saida, processo in rodando:
            try:
                codigo = processo.wait(max(0.0, limite - time.monotonic()))
            except subprocess.TimeoutExpired:
                print(f"portão: passou de {TETO_DO_PORTAO_DE_COMMIT} s -- reprovado.")
                return False
            texto = saida.read_text(encoding="utf-8", errors="replace").strip()
            print(texto if codigo else texto.splitlines()[-1], flush=True)
            verde = verde and codigo == 0
    finally:
        for _saida, processo in rodando:
            if processo.poll() is None:
                processo.kill()
                processo.wait()
    return verde


def rodar_o_portao() -> int:
    with (tempfile.TemporaryDirectory(prefix="portao-") as pasta,
          tempfile.TemporaryDirectory(prefix="portao-saida-") as saidas):
        exportar(Path(pasta))
        # Nome indefinido (F821) num ramo de erro raro: nenhum teste estático
        # abaixo pega. O ruff leva <0,5 s sobre o índice (medido em 29/09/2026).
        lint = subprocess.run([sys.executable, "-m", "ruff", "check", "."],
                              cwd=pasta)
        if lint.returncode:
            print("portão: REPROVADO pelo ruff (`python -m ruff check --fix .`; "
                  "sem ruff: `pip install -r requirements-dev.txt`).")
            return lint.returncode
        print("portão: a suíte inteira sobre o índice (o que vai ser "
              "commitado)...", flush=True)
        verde = _rodar_a_suite(Path(pasta), Path(saidas))
    if not verde:
        print("portão: REPROVADO. O commit não foi feito. O teste acima prende algo "
              "que já funcionava: conserte o código. A mudança é intencional? "
              "Ajuste ou apague o teste NESTE commit e diga na mensagem. (Índice "
              "velho? `python -m blazesbot.tools.portao_de_commit --regenerar "
              "<seus arquivos>`.)")
    return 0 if verde else 1


def regenerar(arquivos: list[str]) -> int:
    """Índices gerados sobre HEAD + `arquivos`, sem a edição de mais ninguém."""
    with tempfile.TemporaryDirectory(prefix="indices-") as pasta:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(pasta) / "indice")}
        subprocess.run(["git", "read-tree", "HEAD"], cwd=RAIZ, env=env, check=True)
        if arquivos:
            subprocess.run(["git", "add", "-A", "--", *arquivos],
                           cwd=RAIZ, env=env, check=True)
        arvore = Path(pasta) / "arvore"
        exportar(arvore, env=env)
        for gerador in GERADORES:
            subprocess.run([sys.executable, "-m", gerador], cwd=arvore,
                           check=True, stdout=subprocess.DEVNULL)
        for indice in INDICES_GERADOS:
            shutil.copyfile(arvore / indice, RAIZ / indice)
    print("regenerados sobre HEAD + os seus arquivos:", ", ".join(INDICES_GERADOS))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--regenerar", nargs="*", metavar="ARQUIVO",
                        help="regenera os índices gerados sobre HEAD + ARQUIVOs")
    args = parser.parse_args(argv)
    if args.regenerar is not None:
        return regenerar(args.regenerar)
    return rodar_o_portao()


if __name__ == "__main__":
    raise SystemExit(main())
