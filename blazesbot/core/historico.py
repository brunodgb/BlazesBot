"""Um histórico em disco, com print — o que as telas de Quedas e de Mortes têm em comum.

=========================================================================
DEPENDÊNCIA CRUZADA (promovido de `core/quedas.py` em 13/10/2026)
=========================================================================

Quem usa: `core/quedas.py` (Histórico de Quedas) e `core/mortes.py` (Histórico
de Mortes). As duas telas são a mesma coisa com evento diferente -- uma linha
por evento num JSONL, um print opcional com miniatura, retenção por dias --, e
duas cópias disto seriam duas chances de só uma ser corrigida. MEXER AQUI MEXE
NAS DUAS TELAS.

O que NÃO subiu, e por quê: as FRASES de cada evento (o que aconteceu, o que
ele fazia) e o RELATÓRIO de suporte -- isso é sobre o evento, e cada histórico
traduz o seu. Também ficou em `quedas.py` a captura das últimas linhas de log:
ela é instalada uma vez e serve a quem quiser ler, sem ser parte do arquivo.

Ele não importa NADA de `blazesbot.bot`. Core não depende de bot.
"""
from __future__ import annotations

import base64
import contextlib
import json
import os
import threading
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any

# Qualidade do JPEG. O print aqui é para OLHO HUMANO ler um aviso, não para
# casamento de template -- compressão não atrapalha nada. Medido no
# `diagnostico_do_link`: o mesmo quadro em PNG dá 1,4 MB; em JPEG 85 fica na
# casa das centenas de KB, com o texto do aviso perfeitamente legível.
QUALIDADE_DO_JPEG = 85

# Largura da MINIATURA, gravada ao lado do print inteiro.
#
# Ela existe por uma restrição da web, não por estética: a página roda em
# `file://` e o WebView2 bloqueia `<img src>` apontando para outro arquivo
# local. A imagem tem que viajar embutida (data URI), e mandar o print inteiro
# de 30 quedas seriam megabytes por carregamento. A miniatura fica na casa dos
# 15 KB; o print inteiro só é pedido quando o usuário CLICA nela.
LARGURA_DA_MINIATURA = 320


# ===========================================================================
# FRASES COMUNS
# ===========================================================================


def frase_do_tempo(segundos: float | None) -> str:
    """"2 h 14 min", "37 min", "48 s" — nunca "8073.4"."""
    if not segundos or segundos <= 0:
        return ""
    s = int(segundos)
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min"
    return f"{s // 3600} h {(s % 3600) // 60:02d} min"


def frase_do_quando(carimbo: float, hoje: date | None = None) -> str:
    """"Hoje, 03:47:12" / "Ontem, 22:10:05" / "11/08, 04:02:59".

    `hoje` é injetável para o teste não depender do calendário da máquina.
    """
    quando = datetime.fromtimestamp(carimbo)
    referencia = hoje or date.today()
    dias = (referencia - quando.date()).days
    hora = quando.strftime("%H:%M:%S")
    if dias == 0:
        return f"Hoje, {hora}"
    if dias == 1:
        return f"Ontem, {hora}"
    return f"{quando.strftime('%d/%m')}, {hora}"


def onde(local: str | None, pos: list | None) -> str:
    """"no covil (80, -406)" — o lugar em palavras e a coordenada atrás."""
    coord = f"({pos[0]}, {pos[1]})" if pos and len(pos) == 2 else ""
    if local and coord:
        return f"{local} {coord}"
    return local or coord


# ===========================================================================
# O PRINT
# ===========================================================================


def nome_da_miniatura(nome: str) -> str:
    return nome.replace(".jpg", "-mini.jpg")


def salvar_print(quadro: Any, destino: Path) -> bool:
    """Grava o quadro em JPEG, mais a miniatura ao lado. Devolve se conseguiu.

    Quadro em branco NÃO vira print: `capture_window` devolve sucesso mesmo
    produzindo tela preta, e um retângulo preto no cartão diria ao usuário
    "a tela estava assim", que é mentira.
    """
    if quadro is None:
        return False
    try:
        import cv2

        from .vision import frame_is_blank

        if frame_is_blank(quadro):
            return False
        destino.parent.mkdir(parents=True, exist_ok=True)
        parametros = [int(cv2.IMWRITE_JPEG_QUALITY), QUALIDADE_DO_JPEG]
        if not cv2.imwrite(str(destino), quadro, parametros):
            return False

        altura, largura = quadro.shape[:2]
        if largura > LARGURA_DA_MINIATURA:
            escala = LARGURA_DA_MINIATURA / largura
            mini = cv2.resize(
                quadro, (LARGURA_DA_MINIATURA, max(1, int(altura * escala))),
                interpolation=cv2.INTER_AREA)
        else:
            mini = quadro
        cv2.imwrite(str(destino.parent / nome_da_miniatura(destino.name)),
                    mini, parametros)
        return True
    except Exception:
        return False


# Cache do `data:` URI por CAMINHO. O JPEG é IMUTÁVEL depois de escrito (o nome
# carrega o carimbo de tempo), então reencodar é trabalho jogado fora.
#
# Sem o cache, `listar()` relia e reencodava em base64 a miniatura de CADA queda
# retida a CADA abertura da aba: com 3 dias de retenção e várias contas são
# dezenas ou centenas de registros, ~20 KB de texto cada, montados em Python e
# depois embutidos num literal JS executado por `webview.Invoke` na THREAD DE UI
# do WebView2. A janela congelava por segundos a cada abertura, e o custo crescia
# com o tempo de operação.
#
# A CHAVE É O CAMINHO, não o nome: com duas pastas, a queda e a morte da mesma
# conta no mesmo segundo têm o mesmo nome de arquivo.
#
# Limitado para o cache não virar o próximo vazamento: a poda remove arquivos,
# e entradas órfãs saem quando o teto é atingido.
_MAX_EMBUTIDAS_EM_CACHE = 120
_EMBUTIDAS: dict[str, str] = {}


def imagem_embutida(pasta: Path, nome: str | None) -> str | None:
    """O JPEG de `pasta` como `data:` URI, para o `<img>` da web.

    A página roda em `file://` e o WebView2 recusa `<img src>` apontando para
    outro arquivo local -- a imagem precisa viajar embutida.
    """
    if not nome:
        return None
    # SÓ O NOME (S13-05 da auditoria): absoluto ou com `..`, o `pasta / nome`
    # lia qualquer arquivo do disco e o devolvia à página.
    caminho = pasta / Path(nome).name
    chave = str(caminho)
    em_cache = _EMBUTIDAS.get(chave)
    if em_cache is not None:
        return em_cache
    try:
        dados = caminho.read_bytes()
        uri = "data:image/jpeg;base64," + base64.b64encode(dados).decode()
        if len(_EMBUTIDAS) >= _MAX_EMBUTIDAS_EM_CACHE:
            _EMBUTIDAS.clear()
        _EMBUTIDAS[chave] = uri
        return uri
    except OSError:
        return None


# ===========================================================================
# O ARQUIVO
# ===========================================================================


class Historico:
    """Um JSONL de eventos numa pasta, com os prints ao lado e retenção por dias."""

    def __init__(self, pasta: Path, arquivo: Path, dias: int) -> None:
        self.pasta = pasta
        self.arquivo = arquivo
        self.dias = dias
        # UMA TRAVA POR ARQUIVO (achado C9, 27/09/2026). Numa onda, as 7 contas
        # caem no mesmo segundo e todas gravam; a poda de uma lia a lista, a
        # outra fazia o append, e a reescrita da primeira apagava o cartão da
        # segunda, calada. A aba da interface também poda (`listar`), de outra
        # thread. Reentrante porque `gravar` poda com ela na mão.
        self.trava = threading.RLock()

    def gravar(self, registro: dict[str, Any], quadro: Any,
               carimbo: float, sufixo: str) -> None:
        """Print (se houver), a linha no JSONL, e a poda. LEVANTA no erro de disco
        -- quem chama decide engolir (o registro nunca derruba quem registra)."""
        nome = f"{datetime.fromtimestamp(carimbo).strftime('%Y%m%d-%H%M%S')}-{sufixo}.jpg"
        if salvar_print(quadro, self.pasta / nome):
            registro["print"] = nome

        self.pasta.mkdir(parents=True, exist_ok=True)
        with self.trava:
            with self.arquivo.open("a", encoding="utf-8") as f:
                f.write(json.dumps(registro, ensure_ascii=False) + "\n")
            self.podar(agora=carimbo)

    def carregar(self) -> list[dict[str, Any]]:
        if not self.arquivo.exists():
            return []
        registros = []
        try:
            for linha in self.arquivo.read_text(encoding="utf-8").splitlines():
                if not linha.strip():
                    continue
                try:
                    registros.append(json.loads(linha))
                except ValueError:
                    continue          # linha truncada por escrita concorrente
        except OSError:
            return []
        return registros

    def podar(self, agora: float | None = None) -> int:
        """Apaga o que passou de `dias`. Devolve quantos saíram.

        Apaga a LINHA e o JPEG juntos -- histórico sem imagem seria meio registro,
        e imagem sem histórico seria lixo que ninguém encontra.
        """
        corte = (agora if agora is not None else time.time()) - self.dias * 86400
        with self.trava:
            registros = self.carregar()
            ficam = [r for r in registros if r.get("quando", 0) >= corte]
            if len(ficam) == len(registros):
                return 0
            try:
                # ATÔMICO: `write_text` trunca antes de escrever, e o processo que
                # morre no meio levaria o histórico inteiro. O `.tmp` + replace
                # deixa quem lê ver o arquivo velho ou o novo, nunca a metade.
                temporario = self.arquivo.with_suffix(".jsonl.tmp")
                temporario.write_text(
                    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ficam),
                    encoding="utf-8")
                os.replace(temporario, self.arquivo)
            except OSError:
                return 0
            # OS JPEGs SÓ DEPOIS DO REPLACE (BAIXO 7 da revisão, 29/09/2026): no
            # Windows o replace FALHA com o arquivo aberto por outro leitor, e
            # apagar antes deixava os cartões vencidos sem imagem até a poda seguinte.
            vivos = {r.get("print") for r in ficam}
            for r in registros:
                nome = r.get("print")
                if nome and nome not in vivos:
                    with contextlib.suppress(OSError):
                        (self.pasta / nome).unlink(missing_ok=True)
                        (self.pasta / nome_da_miniatura(nome)).unlink(missing_ok=True)
            return len(registros) - len(ficam)

    def listar(self, conta: str | None = None) -> list[dict[str, Any]]:
        """Os registros crus, do mais recente para o mais antigo. Poda antes."""
        self.podar()
        with self.trava:  # quem lê também segura: o replace da poda
            registros = self.carregar()
        if conta:
            registros = [r for r in registros if r.get("conta") == conta]
        registros.sort(key=lambda r: r.get("quando", 0), reverse=True)
        return registros

    def contas(self) -> list[str]:
        """Logins que aparecem no histórico, para o seletor da tela."""
        with self.trava:
            vistos = {r.get("conta") for r in self.carregar() if r.get("conta")}
        return sorted(vistos)

    def miniatura(self, nome: str | None) -> str | None:
        """A miniatura do print `nome`, embutida -- é só ela que vai na listagem."""
        return imagem_embutida(self.pasta, nome_da_miniatura(nome) if nome else None)
