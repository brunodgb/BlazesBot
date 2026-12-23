# dat_geral: as 54 tabelas CGameResTable* (21/12/2026)

Scripts: `scripts/dat_geral.py` (driver), `scripts/dat_geral_emu.py` (emulador geral, Python 3.10, reusa `Emu` de `dat_emu.py`), `scripts/dat_geral_mapa.py` (classe->csv pelo exe). Status: `dados/relatorios/dat_geral_status.tsv`.

## OBSERVADO
- So 6 das 54 classes tem Serialize real (vtable+0x8 com 349-1214 bytes): Effect, Item, Model, Npc, Skill, Task. As outras 48 tem `ret 4` (stub) em vtable+0x4 e +0x8: **nao existe formato .dat para elas**.
- Essas 48 sao carregadas de **CSV puro** do data.evp (`local\common\table\*.csv`, `local\euramerican\*.csv`, `...\table\*.csv`), GBK ou UTF-8, a linha de cabecalho traz nome (chines) e tipo. vtable+0xC e o leitor de linha (le colunas por nome, ex.: Actor 0x548C50).
- Regressao das 6 com o emulador geral: registros e bytes batem com o cabecalho e com o relatorio anterior (1864 / 10263 / 2527 / 5871 / 1503 / 2219; lidos == corpo).
- 368 CSVs de `local\` exportados em UTF-8 para `dados/tabelas/csv/` (inclui `euramerican/language/{item,skill,effect,task}_desc.csv`: sao os NOMES/descricoes que as colunas `Name` vazias do .dat nao trazem; `message*.csv`, `replace_text.csv`).
- Ausentes do pacote (string existe no exe, arquivo nao esta no data.evp): gift_item, gift_bag, lineup, lineup_pos, stone_exp, traffic_autowalk.
- `CGameResTableLanAgent`: Serialize e copia de caminho; a classe carrega os CSV de `language\` (10 arquivos).
- `CNpcRebirthTable` (fora das 54, vtable E90524): bytes 674924/674924 lidos, mas sem o laco por registro (cabecalho diz 5477): parcial.

## INFERIDO
- classe->csv pela tabela ALIAS em dat_geral.py (nome + string `table/x.csv`); `dat_geral_mapa.py` confirma so parte (heuristica de ctor), e erra Exp.
- Linhas de dado = linhas nao vazias - 1 (1 cabecalho); nao conferido contra o leitor de linha de cada classe.

## DESCONHECIDO / proximo passo
- Nomes de coluna em ingles por tabela: estao nas strings empurradas antes de `call 0xA37A00` no leitor de linha (vtable+0xC). Nao extraidos.
- Os 6 `.dat` ja tem as colunas sem nome (ver dat.md); os nomes em ingles vem dos CSVs `*_desc`/leitores CSV.
