"""RELATÓRIO PARA IA: os maiores ofensores, ranqueados, com o arquivo a abrir.

    python -m blazesbot.tools.relatorio_ia [--pasta logs] [--desde "AAAA-MM-DD HH:MM"]
                                           [--retroativo] [--dados data]

Lê o que o bot já grava e escreve `<pasta>/ia/RELATORIO.md`:

  * `ia/diagnostico.jsonl` (+ arquivo morto): os eventos de `core/diagnostico_ia`;
  * `latencia/latencia.jsonl` (+ arquivo morto): as esperas e os desfechos do
    `core/cronometro`, pelo leitor que já existe (`core/relatorio_de_latencia`);
  * `<dados>/estrategias/*.json`: as estratégias por conta (`core/estrategias`);
  * o FONTE (AST): em que arquivo e linha mora cada `espera.ate(o_que=...)` e
    qual é o teto dela -- sem custo nenhum em execução.

`--retroativo` (ou pasta sem `ia/`): monta os eventos a partir de
`dev/blazes-dev.jsonl`, com as mesmas regras (WARNING/ERROR por ponto, rajada
por segundo). Serve para log antigo e para a pasta de log de um amigo. Sem
estado nem cadeia, mas com o ranking e os arquivos.

O relatório RANQUEIA, não conserta e não muda número nenhum: teto que estoura
ou que sobra aparece como dado, e quem decide é quem lê
(`docs/decisoes/auto-consciencia.md`, seção 4).
"""
from __future__ import annotations

import argparse
import ast
import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

from ..core import diagnostico_ia as d
from ..core import relatorio_de_latencia as latencia

# Peso de cada categoria na soma por arquivo. Aviso sem classificação pesa
# pouco: WARNING operacional (poção bebida, servidor fora) não é defeito.
PESOS = {d.ERRO_LOGICA: 10, d.LOOP_IMPRODUTIVO: 10, d.DESYNC_MEMORIA: 5,
         d.GARGALO_TEMPO: 3, d.OPORTUNIDADE_MELHORIA: 2, d.AVISO: 1}
# Teto das ocorrências de UM ponto na soma: um flood não esconde o resto.
TETO_DE_OCORRENCIAS_NO_PESO = 100
OFENSORES_NO_RELATORIO = 30
LINHAS_POR_TABELA = 15
# Filtros de LISTAGEM (não mudam o bot): amostra mínima e fração.
AMOSTRA_MINIMA = 20
FRACAO_DE_TETO_QUE_E_PROBLEMA = 0.2
FRACAO_DO_TETO_QUE_E_FOLGA = 0.25

RAIZ_DO_FONTE = Path(__file__).resolve().parents[1]


class Ponto:
    """Um ponto de código somado: quantas vezes, em quais contas, desde quando."""

    def __init__(self, categoria: str, codigo: dict, ecossistema: str) -> None:
        self.categoria = categoria
        self.codigo = dict(codigo)
        self.ecossistema = ecossistema
        self.ocorrencias = 0
        self.contas: set[str] = set()
        self.primeira = self.ultima = ""
        self.exemplo = self.dica = ""
        self.estado: dict = {}
        self.pico = 0

    @property
    def peso(self) -> int:
        return PESOS.get(self.categoria, 1) * min(self.ocorrencias,
                                                 TETO_DE_OCORRENCIAS_NO_PESO)

    def viu(self, ts: str, conta: str | None, vezes: int = 1) -> None:
        self.ocorrencias += vezes
        if conta:
            self.contas.add(conta)
        if not self.primeira or ts < self.primeira:
            self.primeira = ts
        if ts > self.ultima:
            self.ultima = ts


def _linhas(caminho: Path):
    """Os registros JSON de um arquivo (`.gz` ou não); linha ruim é pulada."""
    abrir = gzip.open if caminho.suffix == ".gz" else open
    try:
        with abrir(caminho, "rt", encoding="utf-8", errors="replace") as fh:
            for linha in fh:
                if linha.startswith("{"):
                    try:
                        yield json.loads(linha)
                    except ValueError:
                        continue
    except (OSError, EOFError, ValueError):
        return   # .gz truncado (arquivo de amigo cortado): fica o que deu para ler


def _arquivos(pasta: Path, nome: str) -> list[Path]:
    """O arquivo morto (mais velho primeiro) e depois o quente."""
    morto = sorted((pasta / "arquivo").iterdir()) if (pasta / "arquivo").is_dir() else []
    quente = [pasta / nome] if (pasta / nome).exists() else []
    # Durante a compressão o `.jsonl` e o `.jsonl.gz` coexistem: lê só o `.gz`.
    nomes = {a.name for a in morto}
    return [a for a in morto if a.is_file() and f"{a.name}.gz" not in nomes] + quente


def eventos_do_diagnostico(pasta: Path, desde: str) -> tuple[dict, set[str]]:
    """Os pontos somados de `ia/diagnostico.jsonl` e as versões do bot vistas."""
    pontos: dict[tuple, Ponto] = {}
    versoes: set[str] = set()
    for caminho in _arquivos(pasta / "ia", "diagnostico.jsonl"):
        for e in _linhas(caminho):
            if e.get("origem") == "sessao":
                versoes.add(str(e.get("versao")))
                continue
            if e.get("ts", "") < desde or "categoria" not in e:
                continue
            codigo = e.get("codigo") or {}
            chave = (e.get("ponto") or f"{codigo.get('arquivo')}:{codigo.get('linha')}",
                     e["categoria"])
            ponto = pontos.get(chave)
            if ponto is None:
                ponto = pontos[chave] = Ponto(e["categoria"], codigo,
                                              e.get("ecossistema") or "")
            repeticao = e.get("origem") == "repeticao"
            ponto.viu(e.get("desde") or e["ts"] if repeticao else e["ts"],
                      e.get("conta"), int(e.get("repeticoes") or 0) if repeticao else 1)
            if repeticao:
                ponto.viu(e.get("ate") or e["ts"], None, 0)
                ponto.pico = max(ponto.pico, int(e.get("pico_por_segundo") or 0))
                continue
            ponto.codigo.update(codigo)   # a linha mais nova vence
            ponto.exemplo = ponto.exemplo or e.get("modelo") or e.get("msg") or ""
            ponto.dica = ponto.dica or e.get("dica") or ""
            ponto.estado = ponto.estado or e.get("estado") or {}
            ponto.pico = max(ponto.pico, int(e.get("limiar_por_segundo") or 0))
    return pontos, versoes


def eventos_do_log_de_dev(pasta: Path, desde: str) -> dict:
    """O mesmo ranking, montado do log bruto (`dev/blazes-dev.jsonl`)."""
    pontos: dict[tuple, Ponto] = {}
    rajada: dict[tuple, list] = {}

    def ponto_de(o: dict, categoria: str) -> Ponto:
        arquivo = d._relativo(o.get("arquivo") or "?")
        chave = (f"{arquivo}:{o.get('linha')}", categoria)
        if chave not in pontos:
            pontos[chave] = Ponto(categoria, {"arquivo": arquivo, "linha": o.get("linha"),
                                              "funcao": o.get("funcao")},
                                  d._ecossistema(arquivo))
            pontos[chave].exemplo = (o.get("msg") or "")[:200]
        return pontos[chave]

    for caminho in _arquivos(pasta / "dev", "blazes-dev.jsonl"):
        for o in _linhas(caminho):
            ts = o.get("ts", "")
            if ts < desde:
                continue
            conta = o.get("conta")
            if o.get("nivel") in ("WARNING", "ERROR", "CRITICAL"):
                erro = o["nivel"] != "WARNING" or bool(o.get("exc"))
                ponto_de(o, d.ERRO_LOGICA if erro else d.AVISO).viu(ts, conta)
            chave = (conta, o.get("thread"), o.get("arquivo"), o.get("linha"))
            cont = rajada.get(chave)
            if cont is None or cont[0] != ts[:19]:
                rajada[chave] = [ts[:19], 1]
                continue
            cont[1] += 1
            if cont[1] >= d.LINHAS_POR_SEGUNDO_QUE_E_LACO:
                laco = ponto_de(o, d.LOOP_IMPRODUTIVO)
                if cont[1] == d.LINHAS_POR_SEGUNDO_QUE_E_LACO:
                    laco.viu(ts, conta)   # um por segundo em rajada
                laco.pico = max(laco.pico, cont[1])
    return pontos


def esperas_no_fonte() -> dict[str, dict]:
    """`nome da medida -> {arquivo, linha, teto}`, lido do fonte por AST."""
    achados: dict[str, dict] = {}
    for caminho in sorted(RAIZ_DO_FONTE.rglob("*.py")):
        try:
            arvore = ast.parse(caminho.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        numeros = {alvo.id: no.value.value for no in arvore.body
                   if isinstance(no, ast.Assign) and isinstance(no.value, ast.Constant)
                   and isinstance(no.value.value, (int, float))
                   for alvo in no.targets if isinstance(alvo, ast.Name)}
        relativo = "blazesbot/" + caminho.relative_to(RAIZ_DO_FONTE).as_posix()
        for no in ast.walk(arvore):
            if not isinstance(no, ast.Call):
                continue
            argumentos = {k.arg: k.value for k in no.keywords if k.arg}
            o_que = argumentos.get("o_que")
            if isinstance(o_que, ast.Constant) and isinstance(o_que.value, str):
                teto = argumentos.get("teto")
                valor = (teto.value if isinstance(teto, ast.Constant)
                         else numeros.get(teto.id) if isinstance(teto, ast.Name) else None)
                achados.setdefault(f"espera.{o_que.value}", {
                    "arquivo": relativo, "linha": no.lineno,
                    "teto": valor if isinstance(valor, (int, float)) else None})
            nome = getattr(no.func, "id", getattr(no.func, "attr", ""))
            if (nome in ("cronometrar", "cronometro") and no.args
                    and isinstance(no.args[0], ast.Constant)
                    and isinstance(no.args[0].value, str)):
                achados.setdefault(no.args[0].value, {
                    "arquivo": relativo, "linha": no.lineno, "teto": None})
    return achados


def _onde(nome: str, fonte: dict) -> str:
    achado = fonte.get(nome)
    if achado:
        return f"`{achado['arquivo']}:{achado['linha']}`"
    # `@cronometrar` sem nome usa o caminho do próprio código
    # (`bot.context.BotContext.tick`): o maior prefixo que é arquivo.
    partes = nome.split(".")
    for corte in range(len(partes) - 1, 0, -1):
        if (RAIZ_DO_FONTE.joinpath(*partes[:corte])).with_suffix(".py").is_file():
            return f"`blazesbot/{'/'.join(partes[:corte])}.py` `{'.'.join(partes[corte:])}`"
    return "?"


def _estado_em_uma_linha(estado: dict) -> str:
    partes = []
    for campo, rotulo in (("fase", "fase"), ("vida_pct", "vida %"), ("posicao", "pos"),
                          ("em_batalha", "em batalha"), ("montado", "montado"),
                          ("bolsa", "bolsa"), ("erro", "erro ao ler")):
        if estado.get(campo) is not None:
            partes.append(f"{rotulo} {estado[campo]}")
    alvo = estado.get("alvo")
    if alvo:
        partes.append(f"alvo {alvo.get('nome')} hp {alvo.get('hp')}/{alvo.get('max_hp')}")
    return "; ".join(partes)


def _secao_arquivos(pontos: list[Ponto]) -> list[str]:
    por_arquivo: dict[str, list[Ponto]] = defaultdict(list)
    for p in pontos:
        por_arquivo[p.codigo.get("arquivo") or "?"].append(p)
    ordem = sorted(por_arquivo.items(), key=lambda kv: -sum(p.peso for p in kv[1]))
    saida = ["## 1. Arquivos a abrir primeiro", "",
             "| peso | arquivo | pontos | categorias |", "|---|---|---|---|"]
    for arquivo, ps in ordem[:LINHAS_POR_TABELA]:
        categorias = ", ".join(sorted({p.categoria for p in ps}))
        saida.append(f"| {sum(p.peso for p in ps)} | `{arquivo}` | {len(ps)} | {categorias} |")
    return saida + [""]


def _secao_ofensores(pontos: list[Ponto]) -> list[str]:
    saida = ["## 2. Ofensores por ponto de código", ""]
    for i, p in enumerate(pontos[:OFENSORES_NO_RELATORIO], start=1):
        c = p.codigo
        saida.append(f"### {i}. {p.categoria} · `{c.get('arquivo')}:{c.get('linha')}` · "
                     f"`{c.get('funcao')}` ({p.ecossistema})")
        pico = f" (pico {p.pico} linhas/s)" if p.pico else ""
        saida.append(f"- ocorrências: {p.ocorrencias}{pico} · contas: "
                     f"{', '.join(sorted(p.contas)) or '-'} · {p.primeira[5:16]} a "
                     f"{p.ultima[5:16]}")
        if p.exemplo:
            saida.append(f"- mensagem: {p.exemplo[:220]}")
        if p.dica:
            saida.append(f"- dica: {p.dica}")
        if c.get("cadeia"):
            saida.append("- chamado por: " + " ← ".join(c["cadeia"]))
        estado = _estado_em_uma_linha(p.estado)
        if estado:
            saida.append(f"- estado no 1º evento: {estado}")
        saida.append("")
    return saida


def _secao_gargalos(fonte: dict) -> list[str]:
    duracoes, desfechos = latencia.juntar(), latencia.juntar_desfechos()
    saida = ["## 3. Gargalos de tempo (do `logs/latencia/`)", ""]
    if not duracoes:
        return saida + ["Sem dados de latência nesta pasta.", ""]
    por_total = sorted(duracoes.items(), key=lambda kv: -kv[1].total)
    for titulo, e_espera in (("Esperas nomeadas, por tempo total", True),
                             ("Funções cronometradas, por tempo total "
                              "(as que só dormem ou embrulham outras vêm no topo)", False)):
        saida += [f"### {titulo}", "",
                  "| medida | n | média ms | máx ms | total s | onde |",
                  "|---|---|---|---|---|---|"]
        tabela = [kv for kv in por_total if kv[0].startswith("espera.") == e_espera]
        for nome, j in tabela[:LINHAS_POR_TABELA]:
            saida.append(f"| `{nome}` | {j.n} | {j.media:.1f} | {j.maximo:.0f} | "
                         f"{j.total / 1000:.0f} | {_onde(nome, fonte)} |")
        saida.append("")
    estouram, folgadas = [], []
    for nome, por_motivo in desfechos.items():
        total = sum(por_motivo.values())
        tetos = por_motivo.get("teto", 0)
        if total < AMOSTRA_MINIMA:
            continue
        if tetos / total >= FRACAO_DE_TETO_QUE_E_PROBLEMA:
            estouram.append((tetos, total, nome))
        teto = (fonte.get(nome) or {}).get("teto")
        j = duracoes.get(nome)
        if (teto and j and not tetos
                and j.maximo / 1000 <= teto * FRACAO_DO_TETO_QUE_E_FOLGA):
            folgadas.append((teto, j.maximo / 1000, total, nome))
    saida += ["", "### Esperas que estouram o teto (o efeito não veio a tempo)", "",
              "| espera | no teto | de | onde |", "|---|---|---|---|"]
    for tetos, total, nome in sorted(estouram, reverse=True)[:LINHAS_POR_TABELA]:
        saida.append(f"| `{nome}` | {tetos} ({100 * tetos // total}%) | {total} | "
                     f"{_onde(nome, fonte)} |")
    saida += ["", "### Esperas com teto folgado (nunca estouraram; dado, não ordem)", "",
              "| espera | teto s | máximo visto s | n | onde |", "|---|---|---|---|---|"]
    for teto, maximo, total, nome in sorted(folgadas, key=lambda f: -f[0])[:LINHAS_POR_TABELA]:
        saida.append(f"| `{nome}` | {teto:g} | {maximo:.2f} | {total} | {_onde(nome, fonte)} |")
    return saida + [""]


def _secao_estrategias(dados: Path) -> list[str]:
    saida = ["## 4. Estratégias por conta (`data/estrategias/`)", ""]
    arquivos = sorted((dados / "estrategias").glob("*.json"))
    if not arquivos:
        return saida + ["Nenhuma estratégia gravada ainda.", ""]
    saida += ["| conta | chave | tentativas | sucesso | tempo médio s | suspensa até |",
              "|---|---|---|---|---|---|"]
    agora = time.time()
    for caminho in arquivos:
        try:
            chaves = json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for chave, e in sorted(chaves.items()):
            ate = e.get("suspensa_ate") or 0
            suspensa = time.strftime("%d/%m %H:%M", time.localtime(ate)) if ate > agora else "-"
            segundos = e.get("segundos_ema")
            saida.append(f"| {caminho.stem} | `{chave}` | {e.get('n', 0)} | "
                         f"{100 * (e.get('sucesso_ema') or 0):.0f}% | "
                         f"{'-' if segundos is None else f'{segundos:.2f}'} | {suspensa} |")
    return saida + [""]


# VAI E VOLTA (P13 do plano do WBOT, 07/12/2026): dois pontos de log alternando
# A, B, A, B na mesma conta é laço sem progresso que a "rajada" (mesmo ponto
# repetido) não vê. MEDIDO em 3 dias de log (05-07/12/2026, INFO para cima): 2.931
# corridas de 4 a 7 alternâncias (pares normais), 16 de 8 a 11, e uma cauda até
# 122; de 20 para cima eram todas o mesmo laço do APP ("fiquei sem alvo na linha
# 1 -- corto a volta" x "VOLTA cortada: alvo zerado", a cada ~130 ms).
LIMIAR_DO_VAI_E_VOLTA = 20


def vai_e_volta(registros, limiar: int = LIMIAR_DO_VAI_E_VOLTA) -> dict:
    """{(conta, A, B): [vezes, maior corrida, primeira ts, msg]} das corridas >= limiar."""
    estado: dict = {}
    achados: dict = {}

    def fechar(conta, s) -> None:
        if s["n"] >= limiar:
            a, b = sorted(s["ult"], key=str)
            item = achados.setdefault((conta, a, b), [0, 0, s["ini"], s["msg"]])
            item[0] += 1
            item[1] = max(item[1], s["n"])

    for o in registros:
        if o.get("nivel") == "DEBUG":
            continue
        conta = o.get("conta") or "-"
        ponto = (Path(str(o.get("arquivo", ""))).name, o.get("linha"))
        s = estado.setdefault(conta, {"ult": [], "n": 0, "ini": "", "msg": ""})
        ult = s["ult"]
        if len(ult) == 2 and ponto == ult[0] and ponto != ult[1]:
            if s["n"] == 0:
                s["ini"], s["msg"] = o.get("ts", ""), str(o.get("msg", ""))[:80]
            s["n"] += 1
        else:
            fechar(conta, s)
            s["n"] = 0
        s["ult"] = (ult + [ponto])[-2:]
    for conta, s in estado.items():
        fechar(conta, s)
    return achados


def _secao_vai_e_volta(pasta: Path, desde: str) -> list[str]:
    registros = (o for caminho in _arquivos(pasta / "dev", "blazes-dev.jsonl")
                 for o in _linhas(caminho) if o.get("ts", "") >= desde)
    achados = sorted(vai_e_volta(registros).items(), key=lambda kv: -kv[1][1])
    if not achados:
        return []
    linhas = ["## Vai e volta (dois pontos alternando sem parar)", "",
              f"Corridas de {LIMIAR_DO_VAI_E_VOLTA}+ alternâncias A,B,A,B na mesma conta.", "",
              "| conta | A | B | vezes | maior | primeira | msg |", "|---|---|---|---|---|---|---|"]
    for (conta, a, b), (vezes, maior, ini, msg) in achados[:LINHAS_POR_TABELA]:
        linhas.append(f"| {conta} | {a[0]}:{a[1]} | {b[0]}:{b[1]} | {vezes} | {maior} "
                      f"| {ini[:16]} | {msg.replace('|', '/')} |")
    return linhas + [""]


def montar(pasta: Path, dados: Path, desde: str = "", retroativo: bool = False) -> str:
    """O relatório inteiro, em Markdown."""
    tem_ia = (pasta / "ia" / "diagnostico.jsonl").exists()
    if retroativo or not tem_ia:
        pontos, versoes, origem = eventos_do_log_de_dev(pasta, desde), set(), "log de dev (retroativo)"
    else:
        pontos, versoes = eventos_do_diagnostico(pasta, desde)
        origem = "logs/ia/diagnostico.jsonl"
    ordenados = sorted(pontos.values(), key=lambda p: (-p.peso, -p.ocorrencias))
    # O leitor de latência que já existe lê do caminho do módulo: aponta-se
    # para a pasta pedida (processo de vida curta, só este relatório).
    latencia.PASTA = pasta / "latencia"
    latencia.ARQUIVO = latencia.PASTA / "latencia.jsonl"
    fonte = esperas_no_fonte()
    primeira = min((p.primeira for p in ordenados if p.primeira), default="-")
    ultima = max((p.ultima for p in ordenados if p.ultima), default="-")
    cabecalho = [
        "# Relatório para IA", "",
        f"- gerado em {time.strftime('%Y-%m-%d %H:%M')} de `{pasta}` ({origem})",
        f"- período dos eventos: {primeira[:16]} a {ultima[:16]}"
        + (f" (desde {desde})" if desde else ""),
        f"- pontos de código com evento: {len(ordenados)} · ocorrências: "
        f"{sum(p.ocorrencias for p in ordenados)}"
        + (f" · versão do bot: {', '.join(sorted(versoes))}" if versoes else ""),
        "- `arquivo:linha` vale para a versão do bot que gravou o log; confira a "
        "função se a linha não bater.", ""]
    return "\n".join(cabecalho + _secao_arquivos(ordenados) + _secao_ofensores(ordenados)
                     + _secao_gargalos(fonte) + _secao_vai_e_volta(pasta, desde)
                     + _secao_estrategias(dados)) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--pasta", default="logs", help="a pasta de logs (padrão: logs)")
    parser.add_argument("--dados", default="data", help="a pasta de dados (padrão: data)")
    parser.add_argument("--desde", default="", help='só eventos a partir de "AAAA-MM-DD HH:MM"')
    parser.add_argument("--retroativo", action="store_true",
                        help="monta os eventos do log de dev (log antigo ou de amigo)")
    args = parser.parse_args(argv)
    pasta = Path(args.pasta)
    texto = montar(pasta, Path(args.dados), args.desde, args.retroativo)
    destino = pasta / "ia" / "RELATORIO.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    sys.stdout.write(f"relatório em {destino}\n" + "\n".join(texto.splitlines()[:24]) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


_r = [{"conta": "c", "arquivo": x, "linha": 1, "ts": "t", "msg": x} for x in "ab" * 12]
assert vai_e_volta(_r, limiar=20) == {("c", ("a", 1), ("b", 1)): [1, 22, "t", "a"]}
assert vai_e_volta(_r[:10], limiar=20) == {}
