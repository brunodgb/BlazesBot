"""Troca o dicionário do web/dev-local/_stub.js pelo i18n atual (mesma lógica do montar_dist_teste.py).

O stub é de 17/10/2026: sem isto, chave i18n nova aparece crua no preview.
Uso (da raiz): python -I web/preview/stub_i18n.py .
"""
import json
import sys
from pathlib import Path

raiz = Path(sys.argv[1])
por_chave = json.loads((raiz / "blazesbot/locales/traducoes.json").read_text(encoding="utf-8"))
idiomas = ("pt-br", "en", "es")
por_idioma = {i: {k: v.get(i) or v.get("pt-br", k) for k, v in por_chave.items()} for i in idiomas}

alvo = raiz / "web/dev-local/_stub.js"
linhas = alvo.read_text(encoding="utf-8").split("\n")
i = next(n for n, l in enumerate(linhas) if l.startswith("  const C = "))
resto = linhas[i][len("  const C = "):]
c, fim = json.JSONDecoder().raw_decode(resto)
c["traducoes"] = por_idioma
linhas[i] = "  const C = " + json.dumps(c, ensure_ascii=False) + resto[fim:]
alvo.write_text("\n".join(linhas), encoding="utf-8")
print("ok chaves:", len(por_chave))
