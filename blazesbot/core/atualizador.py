"""ATUALIZAÇÃO PELO GITHUB — o `.exe` dos amigos se troca sozinho.

=========================================================================
O CAMINHO, DE PONTA A PONTA
=========================================================================

1. Quem empacota (`tools/empacotar.py`) grava `versao.txt` ao lado do `.exe`
   e publica o ZIP como RELEASE em `REPOSITORIO` (público, só ZIPs), com a
   MESMA string como tag (`tools/publicar.py`).
2. O app, ao abrir, pergunta à API qual é a última release (`verificar`). Tag
   MAIS NOVA que a `versao.txt` local = há versão nova (`mais_nova`).
3. No botão, `preparar` baixa e descompacta TUDO numa pasta temporária e
   confere o pacote ANTES de fechar qualquer coisa. Só então `aplicar` solta o
   `atualizar.bat` e o app sai.
4. O `.bat` espera o processo morrer, copia por cima e reabre o `.exe`. Um
   `.exe` não consegue sobrescrever a si mesmo enquanto roda -- por isso existe
   o intermediário.

=========================================================================
POR QUE RELEASE, E NÃO COMMIT NUMA PASTA (decisão do usuário, 27/10/2026)
=========================================================================

O ZIP tem dezenas de MB. Commitado, cada versão ficaria no histórico do git
para sempre, e o GitHub recusa arquivo acima de 100 MB no git. Release é o
lugar feito para binário. Público porque privado obrigaria o `.exe` a levar um
token -- e qualquer um extrai um token de dentro de um `.exe`.

=========================================================================
O QUE A CÓPIA NUNCA TOCA
=========================================================================

`data/config.json` (contas e senhas), `calibracao.json`, `stats_diarias.json`,
`logs/`. O ZIP não traz nenhum deles, e a cópia é `/E` sem expurgo: o que o
amigo acrescentou (um PNG na pasta de deletar) sobrevive. Só `_internal/` e
`dist/` são ESPELHADOS (`/MIR`) -- são saída de build pura, e um `.pyd` velho
esquecido ali é o tipo de mistura de versões que ninguém testou.

Rodando do código-fonte não existe `versao.txt`, e tudo aqui responde "não há
atualização": o `git` já é o atualizador de quem tem o fonte.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path

from .raiz import raiz_do_bot

REPOSITORIO = "brunodgb/BlazesBot-releases"
NOME = "BlazesBot"
ARQUIVO_DA_VERSAO = "versao.txt"
# TETO da conversa com a API e do download. A API responde em menos de 1 s; o
# ZIP, numa conexão lenta, leva bem mais -- daí os dois números.
TETO_DA_API = 10
TETO_DO_DOWNLOAD = 300
_API = f"https://api.github.com/repos/{REPOSITORIO}/releases/latest"
_FORMATO = re.compile(r"v\d{4}\.\d{2}\.\d{2}-\d{4}")

# O `.bat` é ESTÁTICO: os caminhos chegam como ARGUMENTO, nunca escritos no
# texto. Argumento viaja em Unicode; um `.bat` gravado com "C:\Users\João"
# dentro quebra na página de código do console.
#   %1 = PID a esperar   %2 = pasta nova   %3 = pasta do .exe
#   %4 = pasta temporária inteira -- APAGADA no fim, com sucesso ou não
#        (pedido do usuário, 27/10/2026: nada baixado fica na máquina).
# A espera tem TETO (60 s): se o processo não morre, o .bat desiste e anota --
# nunca fica pendurado para sempre, elevado, sem ninguém ver.
# Quem espera é o `Wait-Process` do PowerShell, e não um laço de `tasklist |
# find` com `timeout`: desacoplado não há console, e medido em 27/10/2026 o
# `timeout.exe` sai na hora ("não há suporte para o redirecionamento de
# entrada") e o `find.exe` fica preso para sempre. Utilitários pelo CAMINHO
# ABSOLUTO: com o Git no PATH, `find` era o do Git.
_BAT = r"""@echo off
setlocal
set "PID=%~1"
set "ORIGEM=%~2"
set "DESTINO=%~3"
set "TEMPORARIA=%~4"
set "W=%SystemRoot%\System32"
set "LOG=%DESTINO%\logs\atualizacao.txt"
if not exist "%DESTINO%\logs" mkdir "%DESTINO%\logs"
echo %date% %time% atualizando de "%ORIGEM%" >> "%LOG%"
"%W%\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command "Wait-Process -Id %PID% -Timeout 60 -ErrorAction SilentlyContinue; if (Get-Process -Id %PID% -ErrorAction SilentlyContinue) { exit 1 }" <nul >nul 2>&1
if errorlevel 1 (
    echo %date% %time% ERRO: o BlazesBot nao fechou em 60 s. Nada foi copiado. >> "%LOG%"
    goto :limpar
)
"%W%\robocopy.exe" "%ORIGEM%\_internal" "%DESTINO%\_internal" /MIR /R:3 /W:1 /NFL /NDL /NJH /NJS >> "%LOG%"
if errorlevel 8 goto :falhou
"%W%\robocopy.exe" "%ORIGEM%\dist" "%DESTINO%\dist" /MIR /R:3 /W:1 /NFL /NDL /NJH /NJS >> "%LOG%"
if errorlevel 8 goto :falhou
"%W%\robocopy.exe" "%ORIGEM%" "%DESTINO%" /E /XD "%ORIGEM%\_internal" "%ORIGEM%\dist" /R:3 /W:1 /NFL /NDL /NJH /NJS >> "%LOG%"
if errorlevel 8 goto :falhou
echo %date% %time% ok >> "%LOG%"
start "" /D "%DESTINO%" "%DESTINO%\BlazesBot.exe"
goto :limpar
:falhou
echo %date% %time% ERRO: a copia falhou (robocopy ^>= 8). Reabrindo assim mesmo. >> "%LOG%"
rem REABRE MESMO NA FALHA (usuario, 27/10/2026): fechado e calado e o pior
rem desfecho; aberto, o BlazesBot ao menos mostra a caixa de erro dele.
start "" /D "%DESTINO%" "%DESTINO%\BlazesBot.exe"
:limpar
rem Este .bat mora DENTRO da pasta temporaria. O `(goto)` encerra o .bat
rem antes do `rd`, que entao apaga a pasta com ele dentro.
cd /d "%DESTINO%"
(goto) 2>nul & rd /s /q "%TEMPORARIA%"
"""


def versao_local() -> str | None:
    """A `versao.txt` ao lado do `.exe`, ou None (código-fonte).

    SÓ O `.exe` EMPACOTADO se atualiza (usuário, 27/10/2026): pelo
    `3-INICIAR-WEB.bat` o código já é o de agora. O `frozen` garante isso
    mesmo se uma `versao.txt` for parar na raiz do fonte por engano.
    """
    if not getattr(sys, "frozen", False):
        return None
    try:
        return (raiz_do_bot() / ARQUIVO_DA_VERSAO).read_text(
            encoding="utf-8").strip() or None
    except OSError:
        return None


def _ultima_release() -> dict | None:
    """Tag e ZIP da última release, ou None (sem rede, limite da API...)."""
    pedido = urllib.request.Request(_API, headers={
        "Accept": "application/vnd.github+json", "User-Agent": NOME})
    try:
        with urllib.request.urlopen(pedido, timeout=TETO_DA_API) as resposta:
            dados = json.load(resposta)
    except Exception:
        return None
    zipe = next((a for a in dados.get("assets", [])
                 if str(a.get("name", "")).lower().endswith(".zip")), None)
    if not dados.get("tag_name") or zipe is None:
        return None
    return {"tag": str(dados["tag_name"]),
            "url": str(zipe["browser_download_url"]),
            "tamanho": int(zipe.get("size", 0))}


def mais_nova(remota: str | None, local: str | None) -> bool:
    """A online é MAIS NOVA que a local? Diferente não basta.

    Um `.exe` do `21-GERAR-EXE.bat` mandado na mão é mais novo que a última
    release, e "diferente" o rebaixaria para a versão velha (usuário,
    27/10/2026). A versão é `vAAAA.MM.DD-HHMM` (`tools/empacotar`): largura fixa
    e zeros à esquerda, então a ordem do texto é a ordem do tempo. Fora desse
    formato, na dúvida, não oferece.
    """
    if not (remota and local and _FORMATO.fullmatch(remota)
            and _FORMATO.fullmatch(local)):
        return False
    return remota > local


def verificar() -> dict:
    """`{"disponivel", "local", "remota"}`. Nunca levanta."""
    local = versao_local()
    if local is None:
        return {"disponivel": False, "local": None, "remota": None}
    release = _ultima_release()
    remota = release["tag"] if release else None
    return {"disponivel": mais_nova(remota, local),
            "local": local, "remota": remota}


def preparar() -> Path:
    """Baixa e descompacta a última release. Devolve a pasta com o `.exe`.

    Tudo o que pode falhar falha AQUI, com o app ainda aberto: tamanho
    diferente do que a API anunciou, ZIP corrompido, pacote sem `.exe`.
    """
    release = _ultima_release()
    if release is None:
        raise RuntimeError("não consegui falar com o GitHub")
    pasta = Path(tempfile.mkdtemp(prefix="blazesbot-atualizacao-"))
    try:
        return _baixar_e_conferir(release, pasta)
    except BaseException:
        shutil.rmtree(pasta, ignore_errors=True)    # nada baixado fica para trás
        raise


def _baixar_e_conferir(release: dict, pasta: Path) -> Path:
    zipe = pasta / "pacote.zip"
    pedido = urllib.request.Request(release["url"], headers={"User-Agent": NOME})
    with urllib.request.urlopen(pedido, timeout=TETO_DO_DOWNLOAD) as resposta, \
            zipe.open("wb") as saida:
        shutil.copyfileobj(resposta, saida)
    if release["tamanho"] and zipe.stat().st_size != release["tamanho"]:
        raise RuntimeError("o download veio incompleto")
    with zipfile.ZipFile(zipe) as z:
        z.extractall(pasta / "novo")
    zipe.unlink()                                   # já descompactado, sai
    origem = pasta / "novo" / NOME
    if not (origem / f"{NOME}.exe").exists():
        raise RuntimeError("o pacote baixado não tem o BlazesBot.exe")
    return origem


def atualizar_e_sair(parar: Callable[[], None]) -> dict:
    """O botão inteiro: prepara, para as contas, solta o `.bat` e SAI.

    `os._exit`, e não só fechar a janela: com contas rodando sobra thread do
    supervisor viva, o processo não morre e o `.bat` esperaria à toa. O meio
    segundo é para a resposta chegar à tela antes.
    """
    try:
        origem = preparar()
    except Exception as exc:
        return {"ok": False, "erro": str(exc)}
    parar()
    # `os._exit` pula o atexit: o que está pendente no diagnóstico e nas
    # estratégias por conta é gravado AGORA (revisão de 16/11/2026).
    from . import diagnostico_ia, estrategias

    diagnostico_ia.descarregar()
    estrategias.gravar_tudo()
    aplicar(origem)
    threading.Timer(0.5, os._exit, args=(0,)).start()
    return {"ok": True}


def aplicar(origem: Path) -> None:
    """Solta o `atualizar.bat` desacoplado. Quem chama SAI logo em seguida."""
    temporaria = origem.parent.parent
    bat = temporaria / "atualizar.bat"
    bat.write_text(_BAT, encoding="ascii")
    subprocess.Popen(
        ["cmd", "/c", str(bat), str(os.getpid()), str(origem),
         str(raiz_do_bot()), str(temporaria)],
        # ENTRADA E SAÍDA PRÓPRIAS, nunca as do app. MEDIDO em 27/10/2026, ao
        # vivo: herdando os canais do BlazesBot, o `.bat` gravava a 1ª linha do
        # log e MORRIA quando o app saía -- nada copiado, nada reaberto. Com
        # DEVNULL, o mesmo teste (pai saindo por `os._exit`) troca e reabre.
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=(subprocess.DETACHED_PROCESS
                       | subprocess.CREATE_NEW_PROCESS_GROUP),
        close_fds=True)
