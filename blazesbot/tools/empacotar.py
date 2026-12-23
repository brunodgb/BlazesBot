"""GERA O PACOTE PARA ENTREGAR A OUTRA PESSOA — `.exe` + ZIP.

    python -m blazesbot.tools.empacotar

Sai um `entrega/BlazesBot-<data>.zip`: quem recebe descompacta e clica no
`BlazesBot.exe`. Não precisa de Python, nem de `1-INSTALAR.bat`, nem de npm.

=========================================================================
PASTA, E NÃO UM ARQUIVO SÓ -- a decisão que manda em todo o resto
=========================================================================

O PyInstaller sabe gerar um `.exe` único, e seria o mais bonito de mandar. Ele
não serve aqui, por dois motivos que não são de gosto:

1. **O BOT ESCREVE EM `data/`.** É lá que ficam o `config.json` com as contas, o
   placar de calibração e as estatísticas do dia. No modo arquivo-único, tudo
   que vem embutido é descompactado numa pasta TEMPORÁRIA que o Windows apaga
   ao fechar -- a configuração do usuário sumiria a cada partida.
2. **21 MB de template.** Eles seriam descompactados A CADA PARTIDA, e o
   usuário não poderia acrescentar um PNG na pasta de deletar, que é justamente
   o que a janela de escolha existe para deixá-lo fazer.

Então o `.exe` fica ao lado de `data/` e `dist/`, e é a pasta inteira que vai no
ZIP. Para quem recebe, a diferença é descompactar antes de clicar.

=========================================================================
O QUE NÃO VAI JUNTO
=========================================================================

**`data/config.json` NUNCA ENTRA.** Ele tem os logins e as senhas cifradas de
quem empacotou. `BotConfig.load` já trata arquivo ausente criando configuração
vazia, então quem recebe começa limpo, cadastrando as contas dele.

Também ficam de fora `logs/`, `data/memory/` (dumps de diagnóstico),
`data/stats_diarias.json` e `data/calibracao.json` -- medições da máquina de
quem empacotou, que não descrevem a de ninguém mais.
"""
from __future__ import annotations

import datetime as _dt
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from ..core.atualizador import ARQUIVO_DA_VERSAO
from ..core.raiz import raiz_do_bot

RAIZ = raiz_do_bot()
SAIDA = RAIZ / "entrega"
NOME = "BlazesBot"

# O que o `.exe` precisa ter DENTRO (é lido, nunca escrito).
#
# `i18n` e o ícone da janela resolvem o caminho pelo `__file__` deles, então o
# destino no bundle tem que ser o MESMO caminho relativo da origem.
EMBUTIDOS = [
    ("blazesbot/locales", "blazesbot/locales"),
    ("web/public/favicon.ico", "web/public"),
]

# O que fica AO LADO do `.exe` (é lido e escrito, ou o usuário mexe).
AO_LADO = ["dist", "data/templates", "conhecimento"]

# O PACOTE É PÚBLICO desde 27/10/2026 (release no GitHub), e `data/templates`
# levava DADO PESSOAL, conferido no ZIP antes da primeira publicação:
#   * `aprendidos/` -- recortes do NICK dos personagens de quem empacota
#     (`block_<nick>.png`); o `LearnedCrops` do amigo grava os dele.
#   * prints de TELA CHEIA em `entrada/` (nick, guild, chat com nomes de outros
#     jogadores). São a EVIDÊNCIA de onde cada recorte saiu, nenhum é carregado:
#     template é recorte (o maior usado tem 9 KB), print passa de 100 KB.
#   * `.claude-flow/` -- resto de ferramenta de IA, não é do bot.
FORA_DOS_TEMPLATES = {"aprendidos", ".claude-flow", "prova_cheat_engine.png"}
# ponytail: corte por TAMANHO; um template legítimo acima disto sumiria do
# pacote -- o `_avisar_que_falta` da biblioteca diria no log qual.
MAIOR_TEMPLATE_BYTES = 60_000

# jurigged e as dependências dele: atualização ao vivo, só no DEV
# (`core/recarga_ao_vivo.py`); no .exe ela nunca liga.
FORA = ["matplotlib", "pytest", "PIL.ImageQt",
        "jurigged", "ovld", "codefind", "blessed", "watchdog"]


def _pyinstaller() -> list[str]:
    return [sys.executable, "-m", "PyInstaller"]


def diagnostico_ia_desligado_no_exe() -> bool:
    """REGRA (usuário, 23/11/2026): no `.exe` o diagnóstico para IA fica SEMPRE
    desligado -- no PC do Bob ele fazia o BlazesBot fechar. Importa o módulo do
    jeito que o `.exe` importa (`sys.frozen` posto) e lê o interruptor.
    Travado também por `tests/test_diagnostico_ia_no_exe.py` (portão)."""
    import importlib

    from ..core import diagnostico_ia

    sys.frozen = True
    try:
        return not importlib.reload(diagnostico_ia).DIAGNOSTICO_PARA_IA
    finally:
        del sys.frozen
        importlib.reload(diagnostico_ia)


def _conferir() -> None:
    if not diagnostico_ia_desligado_no_exe():
        raise SystemExit(
            "O diagnóstico para IA está LIGADO para o .exe. Regra: no .exe ele\n"
            "fica sempre desligado (fechava o BlazesBot no PC do Bob). Veja\n"
            "`DIAGNOSTICO_PARA_IA` em blazesbot/core/diagnostico_ia.py.")
    if not (RAIZ / "dist" / "v3.html").exists():
        raise SystemExit(
            "Não achei `dist/v3.html`. Rode `npm run build` antes: o .exe\n"
            "leva a tela JÁ COMPILADA, e quem recebe não tem npm.")
    try:
        subprocess.run([*_pyinstaller(), "--version"], check=True,
                       capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise SystemExit(
            "PyInstaller não está instalado neste ambiente. Instale com:\n"
            f"  {sys.executable} -m pip install pyinstaller") from None


def _limpar_a_saida_anterior() -> None:
    """A pasta da entrega anterior sai ANTES de o PyInstaller começar.

    MEDIDO em 19/09/2026: a primeira execução depois de mexer na pasta falhava
    e a segunda passava, sempre. O PyInstaller escreve por cima do que está lá,
    e o `.exe` de 9 MB recém-gravado costuma estar com um handle aberto --
    antivírus varrendo, Explorer gerando miniatura, um shell parado dentro da
    pasta. Apagar primeiro, com espera, troca "falha misteriosa uma vez sim,
    uma não" por uma mensagem que diz o que fazer.
    """
    pasta = SAIDA / NOME
    for tentativa in range(3):
        if not pasta.exists():
            return
        try:
            shutil.rmtree(pasta)
            return
        except OSError as erro:
            if tentativa == 2:
                raise SystemExit(
                    f"Não consegui apagar a entrega anterior:\n  {pasta}\n"
                    f"  {erro}\n\nFeche o que estiver usando a pasta (Explorer,"
                    " terminal, o próprio .exe) e rode de novo.") from None
            print(f"  ... a pasta anterior está presa, tentando de novo "
                  f"({tentativa + 1}/2)")
            time.sleep(3)


def _construir() -> Path:
    """Roda o PyInstaller. Devolve a pasta com o `.exe` dentro."""
    _limpar_a_saida_anterior()
    trabalho = RAIZ / "build" / "empacotar"
    comando = [
        *_pyinstaller(), "--noconfirm", "--clean",
        "--name", NOME,
        "--distpath", str(SAIDA),
        "--workpath", str(trabalho),
        "--specpath", str(trabalho),
        # SEM CONSOLE -- *"preferia que fosse só o bot aberto"* (19/09/2026).
        #
        # O terminal era a rede de segurança: sem ele, `sys.stdout` é `None` e o
        # log do bot não tem para onde ir. Quem assumiu esse papel foi o ponto
        # de partida (`tools/iniciar_exe.py`), que manda a saída para
        # `logs/console.txt` e transforma queda em CAIXA DE MENSAGEM. Tirar o
        # console sem isso é voltar ao "não abre e não diz nada".
        "--windowed",
        # ADMINISTRADOR. O bot lê a memória do cliente do jogo; sem elevação,
        # `Memory` falha na primeira conta e o resto não acontece.
        "--uac-admin",
        # O MESMO ÍCONE DO RESTO DO BOT. `web/public/favicon.ico` é o que a
        # janela já usa (`config.ICONE_DO_APP`) e o que a aba do navegador
        # mostra -- sem esta linha o Explorer mostraria o ícone genérico do
        # PyInstaller, e o arquivo entregue não pareceria o programa.
        #
        # Ele tem os SETE tamanhos que o Windows pede (16, 20, 24, 32, 40, 48 e
        # 64, todos 32 bits): a lista grande importa porque cada lugar puxa um
        # -- 16 na barra de tarefas, 32 no Explorer em "Ícones médios", 48 em
        # "Ícones grandes". Faltando o tamanho, o Windows reduz outro na mão e
        # o resultado é o ícone borrado.
        "--icon", str(RAIZ / "web" / "public" / "favicon.ico"),
    ]
    for origem, destino in EMBUTIDOS:
        comando += ["--add-data", f"{RAIZ / origem}{os_sep()}{destino}"]
    for modulo in FORA:
        comando += ["--exclude-module", modulo]
    comando.append(str(RAIZ / "blazesbot" / "tools" / "iniciar_exe.py"))

    print("  PyInstaller:", " ".join(comando[2:6]), "...")
    # SEM `check=True`: ele levanta `CalledProcessError`, e o traceback dele
    # enterra a mensagem que o PyInstaller acabou de escrever -- que é a única
    # que diz o que houve.
    if subprocess.run(comando).returncode != 0:
        raise SystemExit(
            "\nO PyInstaller falhou. O motivo está nas linhas acima.")
    return SAIDA / NOME


def os_sep() -> str:
    """O separador do `--add-data`: `;` no Windows, `:` no resto."""
    return ";" if sys.platform == "win32" else ":"


def _fora_do_pacote(pasta: str, nomes: list[str]) -> set[str]:
    """O `ignore` do `copytree`: o que não vai junto. Ver `FORA_DOS_TEMPLATES`."""
    fora = set(shutil.ignore_patterns("*.md", "*.bmp", "*.jpg", "*.jpeg")(
        pasta, nomes))
    if "templates" not in Path(pasta).parts:     # o `dist/` tem JS de 380 KB
        return fora
    for nome in nomes:
        caminho = Path(pasta) / nome
        if nome in FORA_DOS_TEMPLATES or (
                caminho.is_file() and caminho.stat().st_size > MAIOR_TEMPLATE_BYTES):
            fora.add(nome)
    return fora


def _copiar_o_que_fica_ao_lado(pasta: Path) -> None:
    for relativo in AO_LADO:
        origem = RAIZ / relativo
        destino = pasta / relativo
        if not origem.exists():
            print(f"  ! {relativo}: não existe aqui, pulei")
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        if destino.exists():
            shutil.rmtree(destino)
        shutil.copytree(origem, destino, ignore=_fora_do_pacote)
        print(f"  + {relativo}")
    (pasta / "logs").mkdir(exist_ok=True)


def _remover_ajudantes_antigos(pasta: Path) -> None:
    """Remove os dois arquivos auxiliares de versões anteriores da entrega."""
    for nome in ("COMO USAR.txt", "Criar Atalho na Area de Trabalho.bat"):
        (pasta / nome).unlink(missing_ok=True)


def _gravar_versao(pasta: Path) -> str:
    """Carimba o pacote. A MESMA string vira a tag da release
    (`tools/publicar.py`), e é ela que o app compara (`core/atualizador`)."""
    versao = _dt.datetime.now().strftime("v%Y.%m.%d-%H%M")
    (pasta / ARQUIVO_DA_VERSAO).write_text(versao, encoding="utf-8")
    return versao


def _zipar(pasta: Path) -> Path:
    dia = _dt.date.today().strftime("%Y-%m-%d")
    alvo = SAIDA / f"{NOME}-{dia}.zip"
    if alvo.exists():
        alvo.unlink()
    with zipfile.ZipFile(alvo, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arquivo in sorted(pasta.rglob("*")):
            if arquivo.is_file():
                z.write(arquivo, Path(NOME) / arquivo.relative_to(pasta))
    return alvo


def main() -> int:
    print("BlazesBot -- empacotando para entrega\n")
    _conferir()
    pasta = _construir()
    print("\n  o que fica ao lado do .exe:")
    _copiar_o_que_fica_ao_lado(pasta)
    _remover_ajudantes_antigos(pasta)
    print(f"  versao: {_gravar_versao(pasta)}")
    alvo = _zipar(pasta)
    mb = alvo.stat().st_size / (1024 * 1024)
    print("\n" + "=" * 72)
    print(f"  PACOTE PRONTO PARA ENTREGA: {alvo.name} ({mb:.1f} MB)")
    print("=" * 72)
    print(f"Caminho do arquivo: {alvo}\n")
    print("ATENCAO - COMO ENVIAR PARA SEU AMIGO:")
    print("  1. Envie SEMPRE o arquivo ZIP gerado (nunca apenas o BlazesBot.exe solto).")
    print("  2. Quem recebe:")
    print("     - Clica com o botao direito no arquivo .zip e escolhe 'Extrair Tudo...'")
    print(f"     - Entra na pasta extraida e clica em {NOME}.exe.")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
