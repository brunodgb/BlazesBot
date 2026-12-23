"""O zip da pasta `logs/` pronto para enviar, feito com o bot aberto.

Pedido do usuário (24/11/2026): o amigo tinha de FECHAR o BlazesBot para zipar
os logs; o zip do Windows recusa arquivo em uso, e o bot segura os logs abertos
(FileHandler). O próprio processo lê esses arquivos sem erro (o Python abre
com compartilhamento de leitura e escrita), então o zip sai daqui.

DISCO CHEIO (24/11/2026, 1ª versão): sem retorno na tela, o usuário clicou
várias vezes; os zips juntos (1,5 GB de logs) encheram o D: e as contas caíram
com `[Errno 28] No space left on device`. Por isso: um zip por vez (trava), a
conta de espaço ANTES de começar e o temporário apagado se der errado.

Quem usa: `web_app.Api.abrir_pasta_logs` (botões das abas Log e Diagnóstico).
"""
from __future__ import annotations

import logging
import shutil
import subprocess
import threading
import zipfile
from pathlib import Path

from .raiz import raiz_do_bot

PASTA_DOS_LOGS = Path("logs")
# Na pasta do PRÓPRIO bot (no `.exe`, a pasta dele), ao lado de `logs/` e nunca
# dentro; um só: o novo substitui o anterior.
ZIP_DOS_LOGS = raiz_do_bot() / "BlazesBot-logs.zip"
# Espaço que sobra livre DEPOIS do zip, para o bot seguir gravando log e
# `data/`. Não medido: margem de segurança, não de desempenho.
RESERVA_DE_DISCO = 500 * 1024 * 1024
# O CENSO DE MOBS VAI JUNTO (26/11/2026, usuário: "pegar as informações de quem
# usa o bot para complementar"): o amigo já manda este zip; o
# `tools/juntar_conhecimento` tira dele o `data/mobs` e junta na base que vai a
# todos. Só posições de mob e de chão andado por mapa: nada de conta.
JUNTO_DOS_LOGS = (Path("data") / "mobs",)
_MB = 1024 * 1024

log = logging.getLogger(__name__)
_um_por_vez = threading.Lock()


def zipar(pasta: Path = PASTA_DOS_LOGS, destino: Path = ZIP_DOS_LOGS,
          extras: tuple[Path, ...] = ()) -> Path:
    """Grava `destino` com tudo de `pasta` (e de `extras`, com o caminho relativo
    à pasta do bot); arquivo que some ou trava é pulado."""
    temporario = destino.with_suffix(".tmp")
    arquivos = sorted(pasta.rglob("*")) + [a for e in extras if e.is_dir() for a in sorted(e.rglob("*"))]
    try:
        with zipfile.ZipFile(temporario, "w", zipfile.ZIP_DEFLATED) as z:
            for arquivo in arquivos:
                if not arquivo.is_file():
                    continue
                try:
                    z.write(arquivo, arquivo.relative_to(pasta.parent))
                except OSError as erro:
                    if erro.errno == 28:  # disco cheio: não adianta seguir
                        raise
                    log.warning("Zip dos logs: pulei %s (%s)", arquivo, erro)
        temporario.replace(destino)
    except BaseException:
        temporario.unlink(missing_ok=True)
        raise
    return destino


def _tamanho(pasta: Path) -> int:
    return sum(a.stat().st_size for a in pasta.rglob("*") if a.is_file())


def mostrar() -> dict:
    """Zipa os logs e abre o Explorer com o zip selecionado.

    Volta `{"ok": True, "mb"}` ou `{"ok": False, "erro": "ocupado" |
    "sem_espaco" (com `precisa_mb`, `livre_mb`) | "falha"}`.
    """
    if not _um_por_vez.acquire(blocking=False):
        return {"ok": False, "erro": "ocupado"}
    try:
        PASTA_DOS_LOGS.mkdir(exist_ok=True)
        # O antigo sai ANTES: o espaço dele conta para o novo.
        ZIP_DOS_LOGS.unlink(missing_ok=True)
        # Pior caso: o zip do tamanho dos arquivos (log já comprimido não encolhe).
        precisa = _tamanho(PASTA_DOS_LOGS) + RESERVA_DE_DISCO
        livre = shutil.disk_usage(PASTA_DOS_LOGS.resolve()).free
        if livre < precisa:
            log.warning("Zip dos logs: sem espaço (precisa %d MB, livre %d MB)",
                        precisa // _MB, livre // _MB)
            return {"ok": False, "erro": "sem_espaco",
                    "precisa_mb": precisa // _MB, "livre_mb": livre // _MB}
        zipe = zipar(PASTA_DOS_LOGS, ZIP_DOS_LOGS, JUNTO_DOS_LOGS).resolve()
        # Linha pronta, e não lista: com espaço no caminho a lista vira
        # `"/select,D:\Versoes do Bot\..."` entre aspas, que o Explorer não
        # entende -- abria em Documentos (24/11/2026).
        subprocess.Popen(f'explorer /select,"{zipe}"')
        return {"ok": True, "mb": round(zipe.stat().st_size / _MB, 1)}
    except Exception:
        log.exception("Zip dos logs falhou")
        return {"ok": False, "erro": "falha"}
    finally:
        _um_por_vez.release()


__all__ = ["PASTA_DOS_LOGS", "RESERVA_DE_DISCO", "ZIP_DOS_LOGS", "mostrar", "zipar"]
