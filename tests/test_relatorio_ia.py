"""CONTRATO do relatório para IA (`tools/relatorio_ia.py`), no modo retroativo.

Trava o que o relatório promete (`docs/decisoes/auto-consciencia.md`, seção 7):
laço improdutivo e erro sobem acima de aviso, e o ponto do código aparece com
a pasta -- também quando o log veio do pacote, com o caminho relativo.
"""
from __future__ import annotations

import json

from blazesbot.core import diagnostico_ia as d
from blazesbot.tools import relatorio_ia


def _registro(ts, nivel, arquivo, linha, msg, conta="conta1"):
    return json.dumps({"ts": ts, "nivel": nivel, "conta": conta, "msg": msg,
                       "arquivo": arquivo, "linha": linha, "funcao": "f",
                       "thread": "supervisor-conta1"})


def _pasta_com_log(tmp_path, linhas):
    (tmp_path / "dev").mkdir()
    (tmp_path / "dev" / "blazes-dev.jsonl").write_text("\n".join(linhas), encoding="utf-8")
    return tmp_path


def test_laco_e_erro_sobem_acima_de_aviso(tmp_path):
    rajada = [_registro("2026-11-15 16:59:20.900", "INFO",
                        r"D:\bot\blazesbot\bot\navegacao.py", 1589, "matando até sair")
              ] * (2 * d.LINHAS_POR_SEGUNDO_QUE_E_LACO)
    avisos = [_registro(f"2026-11-15 17:00:{s:02d}.000", "WARNING",
                        r"blazesbot\bot\app\cura.py", 471, "bebi poção") for s in range(5)]
    erro = [_registro("2026-11-15 17:05:00.000", "ERROR",
                      r"blazesbot\core\teclado_mudo.py", 334, "TAB sem resposta")]
    pasta = _pasta_com_log(tmp_path, avisos + rajada + erro)

    pontos = relatorio_ia.eventos_do_log_de_dev(pasta, "")
    ordem = sorted(pontos.values(), key=lambda p: -p.peso)

    assert {p.categoria for p in ordem[:2]} == {d.LOOP_IMPRODUTIVO, d.ERRO_LOGICA}
    laco = next(p for p in ordem if p.categoria == d.LOOP_IMPRODUTIVO)
    assert laco.codigo["arquivo"] == "blazesbot/bot/navegacao.py"
    assert laco.pico == 2 * d.LINHAS_POR_SEGUNDO_QUE_E_LACO
    aviso = next(p for p in ordem if p.categoria == d.AVISO)
    assert aviso.codigo["arquivo"] == "blazesbot/bot/app/cura.py"   # caminho do pacote
    # Peso documentado: erro e laço valem 10 por ocorrência, aviso vale 1.
    assert aviso.ecossistema == "app" and aviso.ocorrencias == 5


def test_o_relatorio_sai_inteiro_de_uma_pasta_so_com_log_de_dev(tmp_path):
    pasta = _pasta_com_log(tmp_path, [_registro(
        "2026-11-15 17:05:00.000", "ERROR", r"blazesbot\bot\hh\vendedor.py", 10, "falhou")])

    texto = relatorio_ia.montar(pasta, tmp_path / "data")

    assert "`blazesbot/bot/hh/vendedor.py:10`" in texto
    assert "## 1. Arquivos a abrir primeiro" in texto and "## 4. Estratégias" in texto


def test_gz_truncado_e_arquivo_duplicado_na_compressao_nao_quebram(tmp_path):
    import gzip

    morto = tmp_path / "dev" / "arquivo"
    morto.mkdir(parents=True)
    linha = _registro("2026-11-14 10:00:00.000", "ERROR", r"blazesbot\bot\bc\combat.py", 385, "x")
    cheio = gzip.compress((linha + "\n").encode("utf-8") * 50)
    (morto / "blazes-dev-2026-11-14.jsonl.gz").write_bytes(cheio[: len(cheio) // 2])
    (morto / "blazes-dev-2026-11-13.jsonl").write_text(linha, encoding="utf-8")
    (morto / "blazes-dev-2026-11-13.jsonl.gz").write_bytes(gzip.compress(linha.encode("utf-8")))

    pontos = relatorio_ia.eventos_do_log_de_dev(tmp_path, "")

    (ponto,) = pontos.values()
    assert ponto.codigo["arquivo"] == "blazesbot/bot/bc/combat.py"
    assert ponto.ocorrencias >= 1                 # o 13 entrou uma vez só
