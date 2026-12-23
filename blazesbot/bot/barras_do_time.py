"""AS BARRAS DE CURA APRENDIDAS do APP -- só com a Fada offline.

Pedido do usuário (15/11/2026): "aprender as barras, mas só se a Fada está
offline, pois estando online é melhor seguir à risca o que o usuário
cadastrou". Medido nos logs do mesmo dia, com as barras da líder em 80/100:
sem poção a conta sentava 30 s ~140 vezes por noite (~70 min parada), e com
poção fraca cada cura levava 60-75 s (5 poções de 15 s).

O QUE SE APRENDE, por time (a chave é o login da líder, dona das barras): um
DESCONTO em pontos de vida nas duas barras da cura do APP (`CuraDoApp`, poção e
sentar). Ele cresce `PASSO_DO_DESCONTO` a cada `TEMPO_SEM_MORTE` sem nenhuma
morte no time, e volta a zero na primeira morte de qualquer conta do time
(`morreu`, chamado pelo ciclo da morte). Com a Fada do time online, as barras
são as cadastradas, sem desconto.

DEPENDÊNCIA CRUZADA: `supervisor` (as duas barras da `CuraDoApp`) e
`regeneracao_aprendida.ligar_ao_ciclo` (a morte). As barras da Fada (pedido e
aviso) não passam por aqui. Nunca levanta.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

from . import mural

# INTERRUPTOR: False = sempre as barras cadastradas, como antes.
APRENDER_AS_BARRAS = True

ARQUIVO = Path("data") / "barras_aprendidas.json"
# NÃO MEDIDOS: a morte devolve as barras cadastradas, então errar custa uma morte.
TEMPO_SEM_MORTE = 30 * 60.0
PASSO_DO_DESCONTO = 10.0
# Os pisos são as barras que as outras contas do usuário usam (30/90 em 15/11),
# com o "parar" um pouco abaixo: menos que isso o desconto não desce.
PISO_DO_PEDIR = 30.0
PISO_DO_PARAR = 80.0

_TRAVA = threading.Lock()


def _ler() -> dict:
    try:
        dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(dados: dict) -> None:
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    temporario = ARQUIVO.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    os.replace(temporario, ARQUIVO)


def _fada_online(sup) -> bool:
    try:
        fada = sup._fada_do_meu_time()
        return bool(fada) and bool(mural.fada_de_pe(fada))
    except Exception:
        return False


def _desconto(sup) -> float:
    """O desconto de agora deste time, subindo um passo se já é hora."""
    lider = sup._dono_da_macro().login
    agora = time.time()
    with _TRAVA:
        dados = _ler()
        reg = dados.get(lider) or {}
        desconto = float(reg.get("desconto", 0.0))
        desde = float(reg.get("desde", agora))
        if "desde" not in reg or agora - desde >= TEMPO_SEM_MORTE:
            if "desde" in reg:
                desconto += PASSO_DO_DESCONTO
                sup.log.info("Barras do time (líder %s, Fada offline): %.0f min sem "
                             "morte; desconto agora %.0f pontos.", lider,
                             (agora - desde) / 60, desconto)
            dados[lider] = {"desconto": desconto, "desde": agora}
            _gravar(dados)
    return desconto


def _barra(sup, campo: str, piso: float) -> float:
    cadastrada = float(getattr(sup._dono_da_macro().settings.app, campo))
    if not APRENDER_AS_BARRAS or _fada_online(sup):
        return cadastrada
    try:
        return max(min(piso, cadastrada), cadastrada - _desconto(sup))
    except Exception as exc:
        sup.log.warning("Barras do time: não consegui aprender (%s).", exc)
        return cadastrada


def pedir(sup) -> float:
    """A barra que dispara a cura: a do líder, menos o aprendido sem Fada."""
    return _barra(sup, "cura_pedir_pct", PISO_DO_PEDIR)


def parar(sup) -> float:
    """Até onde curar: a do líder, menos o aprendido sem Fada."""
    return _barra(sup, "cura_parar_pct", PISO_DO_PARAR)


def morreu(sup) -> None:
    """Uma conta do time morreu: as barras voltam às cadastradas. Nunca levanta."""
    try:
        lider = sup._dono_da_macro().login
        with _TRAVA:
            dados = _ler()
            antes = float((dados.get(lider) or {}).get("desconto", 0.0))
            dados[lider] = {"desconto": 0.0, "desde": time.time()}
            _gravar(dados)
        if antes:
            sup.log.info("Barras do time (líder %s): alguém morreu; de volta às "
                         "cadastradas (o desconto era %.0f).", lider, antes)
    except Exception as exc:
        sup.log.warning("Barras do time: não consegui registrar a morte (%s).", exc)
