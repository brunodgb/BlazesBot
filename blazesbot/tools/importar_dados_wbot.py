"""Gera `core/dados_do_mundo.py` e `core/estacoes_do_mundo.py` a partir das tabelas do WBOT.

Uso: python -m blazesbot.tools.importar_dados_wbot [--wbot PASTA_DADOS]

O WBOT (`D:\\Versoes do Bot\\WBOT`, v2.100) extraiu do cliente oficial as caves
(NPC de entrada e de saída, nome, nível), as estações de transporte, as linhas
entre elas (nível e preço) e as zonas com o nível dos monstros. Aqui só se LÊ
os `.lua` dele (nada do WBOT roda) e se escreve Python puro em `core/`.

FORA, de propósito: `WBOT_MAPAS` (x0/y0 corrompidos em 5 cenas), os bancos de
quest e o bestiário (P14 do plano), e tudo `_N` (Nimbus 003, outro servidor).

Antes de gravar, o gerador CONFERE os dados contra o que o BlazesBot já mediu
no jogo (caves de `core/cave_ids.py`, Fay de Stone City de `core/stone_city.py`).
Divergiu: não grava nada e diz o quê. Plano e porquê:
`D:\\Versoes do Bot\\WBOT\\Descobertas\\10-plano-para-aprovacao.md` (P2).
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

DADOS_PADRAO = Path(r"D:\Versoes do Bot\WBOT\wbot-main\wbot\src\dados")
CORE = Path(__file__).resolve().parent.parent / "core"

_TOKEN = re.compile(r'\s+|--[^\n]*|"(?:\\.|[^"\\])*"|-?\d+(?:\.\d+)?|[A-Za-z_]\w*|[{}\[\]=,]')


def _tokens(texto: str) -> list[str]:
    saida, pos = [], 0
    while pos < len(texto):
        achou = _TOKEN.match(texto, pos)
        if not achou:
            raise ValueError(f"Lua inesperado na posição {pos}: {texto[pos:pos + 40]!r}")
        pos = achou.end()
        tok = achou.group()
        if not tok.isspace() and not tok.startswith("--"):
            saida.append(tok)
    return saida


def _valor(toks: list[str], i: int):
    tok = toks[i]
    if tok == "{":
        return _tabela(toks, i + 1)
    if tok.startswith('"'):
        return re.sub(r"\\(.)", r"\1", tok[1:-1]), i + 1
    if re.fullmatch(r"-?\d+", tok):
        return int(tok), i + 1
    if re.fullmatch(r"-?\d+\.\d+", tok):
        return float(tok), i + 1
    raise ValueError(f"valor Lua não suportado: {tok!r}")


def _tabela(toks: list[str], i: int):
    """`{...}` com chaves `[n] =` vira dict; sem chave, lista. Misto é erro."""
    lista, dic = [], {}
    while toks[i] != "}":
        if toks[i] == "[":
            chave, i = _valor(toks, i + 1)
            if toks[i] != "]" or toks[i + 1] != "=":
                raise ValueError(f"esperava '] =' depois de [{chave}]")
            dic[chave], i = _valor(toks, i + 2)
        else:
            item, i = _valor(toks, i)
            lista.append(item)
        if toks[i] == ",":
            i += 1
    if lista and dic:
        raise ValueError("tabela Lua mista (lista e chaves) não suportada")
    return (dic if dic else lista), i + 1


def ler_tabelas(arquivo: Path) -> dict[str, object]:
    """Todas as atribuições `NOME = {...}` de nível superior do arquivo."""
    toks = _tokens(arquivo.read_text(encoding="utf-8"))
    tabelas, i = {}, 0
    while i < len(toks):
        if toks[i + 1] != "=":
            raise ValueError(f"{arquivo.name}: esperava 'NOME =' em {toks[i]!r}")
        tabelas[toks[i]], i = _valor(toks, i + 2)
    return tabelas


def _caves(dados: Path) -> dict[str, object]:
    t = ler_tabelas(dados / "WBOT_CAVES.lua")
    nomes = ler_tabelas(dados / "WBOT_CAVE_NOMES.lua")["WBOT_CAVE_NOMES"]
    nivel = ler_tabelas(dados / "WBOT_FOLLOW_DADOS.lua")["WBOT_CAVE_NIVEL"]
    for cena, entradas in t["WBOT_CAVES"].items():
        for e in entradas:
            if e[0] != cena:
                raise ValueError(f"cave {cena}: id do link {e[0]} difere da cena")
    return {"entradas": t["WBOT_CAVES"], "saidas": t["WBOT_CAVES_SAIDA"],
            "nomes": nomes, "nivel": nivel}


def conferir(caves: dict, viagem: dict) -> list[str]:
    """O que o BlazesBot já mediu tem de bater com a tabela. Devolve as divergências."""
    from ..core import cave_ids, stone_city
    erros = []
    for nome in ("CAVE_HH", "CAVE_BC", "CAVE_PCP", "CAVE_CWC", "CAVE_SSC", "CAVE_LW"):
        if getattr(cave_ids, nome) not in caves["entradas"]:
            erros.append(f"{nome}={getattr(cave_ids, nome)} sem entrada na tabela do WBOT")
    estacoes, linhas = viagem["WBOT_ESTACOES"], viagem["WBOT_LINHAS"]
    for cmd in (stone_city.COMANDO_DA_FAY_PARA_GHOST_DIN,
                stone_city.COMANDO_DA_FAY_PARA_CLEAR_WATER_DAM,
                stone_city.COMANDO_DA_FAY_PARA_WEST_SUBURB):
        de, para = (int(v) for v in re.findall(r"=(\d+)", cmd))
        if not any(ln[0] == de and ln[1] == para for ln in linhas):
            erros.append(f"{cmd}: linha {de}->{para} ausente")
        for est in (de, para):
            if est not in estacoes or estacoes[est][4] != "Transport Fay":
                erros.append(f"{cmd}: estação {est} não é uma Transport Fay")
    return erros


def _linhas_py(itens, fmt) -> str:
    return "".join(f"    {fmt(*item)},\n" for item in itens)


def _cabecalho(titulo: str) -> str:
    return (f'"""{titulo}\n\nGERADO por `python -m blazesbot.tools.importar_dados_wbot`: não edite à mão,\n'
            f"rode o gerador. Fonte: tabelas do WBOT v2.100 (`src/dados`), extraídas do\n"
            f"cliente OFICIAL; extraído em {date.today():%d/%m/%Y}. Nomes vêm como o jogo\n"
            f"escreve (há espaço no fim em alguns: compare com `.strip()`).\n\n"
            f"Coordenadas: x, y do jogo (as da memória), `mapa`/`cena` = ContinentId do Lua\n"
            f"(1 = mundo principal, 17 = Cloud Island, 56 = Jade City). Nada\n"
            f"aqui foi medido ao vivo pelo BlazesBot, salvo o que o gerador confere\n"
            f"(`tools/importar_dados_wbot.conferir`): dado de referência até um item medir.\n"
            f'"""\nfrom __future__ import annotations\n\nfrom typing import NamedTuple\n\n')


def gerar_caves(caves: dict) -> str:
    r = repr
    corpo = _cabecalho("Caves e zonas do mundo: NPC de entrada e saída, nome, nível pedido; zonas com o nível dos monstros.")
    corpo += ("\nclass EntradaDeCave(NamedTuple):\n    \"\"\"NPC que abre a cave (`RequestIntoEctype:cave?id=<cena>`), do lado de fora.\"\"\"\n\n"
              "    npc_tipo: int\n    npc_nome: str\n    mapa: int\n    x: int\n    y: int\n\n\n"
              "class SaidaDeCave(NamedTuple):\n    \"\"\"NPC de saída, DENTRO da cave (coordenada da instância).\"\"\"\n\n"
              "    npc_tipo: int\n    npc_nome: str\n    x: int\n    y: int\n\n\n"
              "class Zona(NamedTuple):\n    \"\"\"Retângulo da zona (`cima > baixo`: y cresce para cima) e o nível dos monstros.\"\"\"\n\n"
              "    id: int\n    cena: int\n    esquerda: int\n    cima: int\n    direita: int\n    baixo: int\n"
              "    nivel_min: int\n    nivel_max: int\n    nome: str\n\n\n")
    corpo += "# cena da cave -> NPCs de entrada (1 a 3; o id da cave é a própria cena)\nENTRADAS_DE_CAVE: dict[int, tuple[EntradaDeCave, ...]] = {\n"
    for cena, ents in caves["entradas"].items():
        itens = ", ".join(f"EntradaDeCave({e[1]}, {r(e[2])}, {e[3]}, {e[4]}, {e[5]})" for e in ents)
        corpo += f"    {cena}: ({itens},),\n"
    corpo += "}\n\n# cena da cave -> NPCs de saída lá dentro\nSAIDAS_DE_CAVE: dict[int, tuple[SaidaDeCave, ...]] = {\n"
    for cena, sais in caves["saidas"].items():
        itens = ", ".join(f"SaidaDeCave({s[0]}, {r(s[1])}, {s[2]}, {s[3]})" for s in sais)
        corpo += f"    {cena}: ({itens},),\n"
    corpo += "}\n\n# cena da cave -> nome em inglês (texto do link de entrada)\nNOME_DA_CAVE: dict[int, str] = {\n"
    corpo += "".join(f"    {c}: {r(n)},\n" for c, n in caves["nomes"].items())
    corpo += "}\n\n# cena da cave -> nível mínimo para entrar (ectype.csv)\nNIVEL_DA_CAVE: dict[int, int] = {\n"
    corpo += "".join(f"    {c}: {n},\n" for c, n in caves["nivel"].items())
    corpo += "}\n\nZONAS: tuple[Zona, ...] = (\n"
    corpo += _linhas_py(caves["zonas"], lambda *z: f"Zona({', '.join(r(v) for v in z)})")
    return corpo + ")\n"


def gerar_estacoes(viagem: dict) -> str:
    r = repr
    corpo = _cabecalho("Estações de transporte e as linhas entre elas (nível e preço).\n\n"
                       "Comando de viagem: `traffic:Station?from=<id>&to=<id>` no diálogo do NPC da\n"
                       "estação de origem (medido na Fay de Stone City, `core/stone_city.py`).")
    corpo += ("\nclass Estacao(NamedTuple):\n    cena: int\n    x: int\n    y: int\n"
              "    npc_tipo: int\n    npc_nome: str\n    nome: str\n\n\n"
              "class Linha(NamedTuple):\n    \"\"\"Linha DIRIGIDA (a volta é outra linha). `nivel_max` 99 = sem teto.\"\"\"\n\n"
              "    de: int\n    para: int\n    nivel_min: int\n    nivel_max: int\n    preco: int\n\n\n")
    corpo += "# id da estação -> estação\nESTACOES: dict[int, Estacao] = {\n"
    corpo += "".join(f"    {i}: Estacao({', '.join(r(v) for v in e)}),\n"
                     for i, e in viagem["WBOT_ESTACOES"].items())
    corpo += "}\n\nLINHAS: tuple[Linha, ...] = (\n"
    corpo += _linhas_py(viagem["WBOT_LINHAS"], lambda *ln: f"Linha({', '.join(r(v) for v in ln)})")
    return corpo + ")\n"


def main(args: list[str]) -> int:
    dados = Path(args[args.index("--wbot") + 1]) if "--wbot" in args else DADOS_PADRAO
    viagem = ler_tabelas(dados / "WBOT_FOLLOW_DADOS.lua")
    caves = _caves(dados)
    caves["zonas"] = viagem["WBOT_ZONAS"]
    erros = conferir(caves, viagem)
    if erros:
        print("NADA GRAVADO; o WBOT diverge do que o BlazesBot mediu:\n  " + "\n  ".join(erros))
        return 1
    (CORE / "dados_do_mundo.py").write_text(gerar_caves(caves), encoding="utf-8", newline="\n")
    (CORE / "estacoes_do_mundo.py").write_text(gerar_estacoes(viagem), encoding="utf-8", newline="\n")
    print(f"caves {len(caves['entradas'])}, saídas {len(caves['saidas'])}, nomes {len(caves['nomes'])}, "
          f"níveis {len(caves['nivel'])}, zonas {len(caves['zonas'])}, "
          f"estações {len(viagem['WBOT_ESTACOES'])}, linhas {len(viagem['WBOT_LINHAS'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
