"""Importação e exportação de macros do APP pela interface web."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import MINIMO_DE_ESPERA_DO_APP_MS, PASSOS_DO_APP, Account

MARCA_DO_ARQUIVO = "blazesbot-macro-app"
VERSAO_DO_ARQUIVO = 1


def _numero(valor: Any, padrao: int) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError, OverflowError):
        return padrao


def _macro_normalizada(dados: Any) -> dict[str, Any]:
    if not isinstance(dados, dict):
        raise ValueError("A macro do arquivo está inválida.")
    passos_brutos = dados.get("steps")
    if not isinstance(passos_brutos, list):
        raise ValueError("O arquivo não contém uma sequência de macro válida.")
    passos = []
    for bruto in passos_brutos[:PASSOS_DO_APP]:
        if not isinstance(bruto, dict):
            bruto = {}
        tecla = str(bruto.get("key") or "").strip().upper()[:32]
        delay = max(MINIMO_DE_ESPERA_DO_APP_MS,
                    _numero(bruto.get("delay_ms"), 800))
        passos.append({"key": tecla, "delay_ms": delay})
    while len(passos) < PASSOS_DO_APP:
        passos.append({"key": "", "delay_ms": 800})
    espera_tab = max(MINIMO_DE_ESPERA_DO_APP_MS,
                     _numero(dados.get("espera_depois_do_tab_ms"), 1000))
    return {"steps": passos, "espera_depois_do_tab_ms": espera_tab}


def _dialogo(salvar: bool, sugestao: str = "") -> str:
    try:
        import tkinter as tk
        from tkinter import filedialog

        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        tipos = [("Macro do APP", "*.json"), ("Todos os arquivos", "*.*")]
        if salvar:
            caminho = filedialog.asksaveasfilename(
                title="Exportar macro do APP", defaultextension=".json",
                initialfile=sugestao, filetypes=tipos, parent=raiz)
        else:
            caminho = filedialog.askopenfilename(
                title="Importar macro do APP", filetypes=tipos, parent=raiz)
        raiz.destroy()
        return caminho or ""
    except Exception:
        return ""


def exportar(conta: Account, dados: Any) -> dict[str, Any]:
    try:
        macro = _macro_normalizada(dados)
    except ValueError as exc:
        return {"ok": False, "erro": str(exc)}
    pessoa = (conta.last_char_name or conta.login or "conta").strip()
    nome = re.sub(r"[^\w.-]+", "-", pessoa, flags=re.UNICODE).strip("-.") or "conta"
    caminho = _dialogo(True, f"macro-{nome}.json")
    if not caminho:
        return {"ok": False, "erro": "", "cancelado": True}
    conteudo = {
        "blazesbot": MARCA_DO_ARQUIVO,
        "versao": VERSAO_DO_ARQUIVO,
        "conta": pessoa,
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        **macro,
    }
    try:
        Path(caminho).write_text(
            json.dumps(conteudo, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        return {"ok": False, "erro": f"Não consegui gravar o arquivo: {exc}"}
    return {"ok": True, "arquivo": caminho}


def importar() -> dict[str, Any]:
    caminho = _dialogo(False)
    if not caminho:
        return {"ok": False, "erro": "", "cancelado": True}
    try:
        arquivo = Path(caminho)
        if arquivo.stat().st_size > 100_000:
            return {"ok": False, "erro": "O arquivo de macro é grande demais."}
        bruto = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"ok": False, "erro": f"Não consegui ler o arquivo: {exc}"}
    if (not isinstance(bruto, dict)
            or bruto.get("blazesbot") != MARCA_DO_ARQUIVO
            or bruto.get("versao") != VERSAO_DO_ARQUIVO):
        return {"ok": False, "erro": "Esse arquivo não é uma macro do BlazesBot compatível."}
    try:
        macro = _macro_normalizada(bruto)
    except ValueError as exc:
        return {"ok": False, "erro": str(exc)}
    return {"ok": True, "conta": str(bruto.get("conta") or ""), **macro}
