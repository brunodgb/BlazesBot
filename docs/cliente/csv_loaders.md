# Loaders CSV do client.exe 6403 (Tarefa A, 21/12/2026)

Somente leitura (estatico). Tabela por classe: `dados/tabelas/csv_loaders.tsv` (classe, arquivo, cab_linhas, codificacao, chave, vence, registros, evidencia). Scripts: `scripts/csvl_mapa.py`, `csvl_init.py`, `csvl_strs.py`, `csvl_gerar.py`, `csvl_tsv.py` (Python 3.10, `PYTHONPATH=ferramentas/pylib`). Descompilados novos em `dados/c/` (A378E0, A37820, A37950, A38D00, A3ACB0, A3B220, A3FD30, A400F0, 5B9B40..5BBB30, 6DB9B0, 63F520, 74F630 e os Load listados abaixo).

## 1. Como o exe le um CSV (OBSERVADO)

Todas as tabelas CSV passam pelo mesmo caminho, `Load(this, path, ...)` = `FUN_00535930` e instancias irmas (uma por classe, mesmo corpo):

1. `FUN_00A3B220(path)`: confere `exists` no VFS (vtable+0x1C), abre (vtable+4) e chama `FUN_00A3ACB0`, que le o arquivo inteiro, sem conversao de bytes (`FUN_00A400F0` copia caracteres), e `FUN_00A38D00`, o parser (`ev_base::EvCsv`/`EvTable`): separador `,` (`[this+4]`), aspas `"` so no INICIO da celula (aspa no meio de celula nao quotada = "Table format error"), `""` dentro de aspas = aspa literal, fim de linha CR, LF, CRLF ou LFCR. Matriz de ponteiros `[this+0x28]`, linhas `[this+0x30]`, colunas = maior numero de celulas `[this+0x34]`.
2. **Cabecalho**: `FUN_00A378E0("ID")` (`DAT_00E8D488` = `"ID\0"`) -> `FUN_00A37820` varre as linhas em ordem e, em cada linha, TODAS as colunas, ate achar a 1a celula IGUAL (byte a byte) a chave. O indice dessa linha `k` e a linha dos nomes ingles; **dados = linhas k+1..fim**. Logo `cab_linhas = k+1`, nao ha contagem fixa por tabela. Se nao acha, devolve -1 e o Load falha. Chave `"STRID"` em vez de `"ID"` so em 3 classes: UILocate (0x55AF70), UIItemSlot (0x55B390), EventEffect (0x55B780). Todas as outras: `ID`.
3. **Por linha de dado**: a celula da coluna-chave nao pode ser vazia; para chave `ID` faz `atol()` e **ignora a linha se o valor for 0** (`0x535930` linhas 83-88). Chave duplicada: se `[this+0x8E]` ligado e `p4==0`, loga `Res Table '%s': ID '%d' dup.` e o registro e **reaproveitado/sobrescrito**; senao cria. Depois chama o leitor de linha da classe, `vtable+0xC` (`(**(code**)(vtbl+0xC))(linha, registro, flag)`), que le as colunas POR NOME (nome ingles da linha de cabecalho). Falha -> `Res Table '%s': Error, line = %d, id = '%d'` e o Load devolve false.
4. **Coluna-chave** = a coluna onde o nome casou (`*param_4` em `A37820`); nos 41 CSV e a coluna 0.
5. Registros efetivos = linhas de dado com chave nao vazia e (ID) `atol != 0`. Consequencia nova: **AiPriority tem 6 (7 linhas, 1 com ID=0)** e **Pose tem 61 (62 linhas, `POSE_none` ID=0 e ignorada)**. `dat_tabelas.md` dava 7 e 62.

Contagem recalculada por mim reproduz o catalogo: 35 das 41 que consegui casar com o catalogo batem em cabecalho e registros; AiPriority e Pose diferem pela regra do ID=0 (as 6 restantes nao casaram no regex de comparacao; os valores novos estao no TSV). IDs unicos == registros em todas (nenhum duplicado).

## 2. Codificacao

- OBSERVADO: `client_engine.ini` -> `DefaultCodePage`/`DefaultResourceCodePage` = `local/local_and_language.ini:language:pagecode/pagecoderes`; o ini do pacote traz `language="utf8"`, `pagecode="UTF-8"`, `pagecoderes="UTF-8"`, `local="euramerican"`, `path="euramerican"`. Leitura em `FUN_009F8880` (strings 0xEDB384/0xEDB3A8).
- OBSERVADO: o parser nao converte bytes (copia e compara em bytes). A conversao e dos consumidores, nao do CSV.
- OBSERVADO: `FUN_00A3E440` faz o sniff de BOM do arquivo: `EF BB BF` -> `FUN_00A19900` (UTF-8), `FE FF` -> `FUN_00A19870`, `FF FE` -> `FUN_00A147D0`, senao volta ao inicio. INFERIDO que o EvCsv usa esse caminho (sem ele, `"` apos a BOM daria "Table format error", e os 12 CSV com BOM carregam no jogo).
- **CORRIGIDO (rodada 4):** os 12 BOM abaixo nao sao todos verificaveis em disco. `dados/tabelas/csv/` tem o BOM REMOVIDO em todos os arquivos (0 de 368). Em `dados/tabelas/local/` (copia crua) so 8 dos 12 existem e tem BOM (attrib, compose, decompose, itemegg, itemsuit, itemsuitpart, traffic_line, traffic_station). exp, force, good_item_drop e item_drop_class: sem copia crua em disco; BOM = INFERIDO (nao reverificado). Consumidor que le `csv/` nao precisa tirar BOM; quem le `local/` precisa.
- OBSERVADO nos dados (41 CSV): 12 tem BOM UTF-8 (attrib, exp, force, good_item_drop, compose, decompose, item_drop_class, itemegg, itemsuit, itemsuitpart, traffic_line, traffic_station); 3 sao UTF-8 valido sem BOM (ai_cmd_info, head_pic, relation); 26 trazem bytes nao-UTF-8 (GBK): 16 so na linha de comentario chines ANTES da linha de nomes (nunca lida pela chave) e 10 tambem em celulas de DADO (DeadPunish 3, DropColorClass 21, Dungeon 3, Ectype 2, EventEffect 4, ItemModelPreViewInfo 208, UIItemSlot 13, UILocate 44, WeaponMirage 7, GuildBuilding 5). O rotulo "gbk" de `dat_tabelas.md` = "falhou UTF-8 estrito", nao codepage declarada. A coluna `codificacao` do TSV diz o caso de cada tabela.
- DESCONHECIDO: como o codec UTF-8 trata uma celula de DADO com byte invalido (`FUN_00A3FD30` le multibyte pelo codec, vtable +0x2C/+0x30); afeta as 10 tabelas acima (texto de exibicao; chaves numericas nao sao afetadas). Quem consome deve decodificar GBK nessas celulas ou conferir o byte no jogo.

## 3. Qual arquivo vence (common x euramerican)

Raiz dos prefixos (OBSERVADO em `FUN_0074F630`/`FUN_005677A0`): `P1="local\euramerican\language\"` (global 0x1020BEC), `P2="local\euramerican\"` (0x1020C08, getter `FUN_004DF330`), `P3="local\common\"` (0x1020C24, getter `FUN_004DF360`). Identificacao P2/P3 e por consistencia: os que usam `4DF360` (compose, decompose, attrib, itemegg, itemsuit, traffic_*) so existem em `common/table`; os que usam P2 (`push 0x1020C08` em model_info, `push edi` em exp/god_exp/small_pet/dead_punish) so existem em `euramerican`.

- **Dungeon** (`FUN_006DD770`) e **RelationIntimate** (`FUN_0073DFE0`): montam `P2 + "table/<x>.csv"` (call `4DF330` em 0x6DD7D2 e 0x73E028), testam `exists()` (vtable+0x1C, `test al,al`) e SO se nao existir tentam `P3 + ...` (call `4DF360` em 0x6DD854 e 0x73E0B2). **Vence `local/euramerican/table/`; `common/` e so fallback** e nunca e lido enquanto o primeiro existir. Ambas as copias existem no data.evp. Dungeon: cab 3, 4 registros nas duas. Relation: cab 1, 4 registros nas duas; as celulas `Lev1..` diferem (valem as do euramerican).
- Nenhuma outra tabela tem arquivo nos dois diretorios (testado: candidatos euramerican/table, euramerican/, common/table, common/ para as 41; so Dungeon e Relation acham 2).
- OBSERVADO: Load das tabelas montado em `FUN_005677A0` usa o prefixo por registrador: `edi`=P2 (euramerican), `ebx`=param_4 (common, e como as `table/*.csv` de common resolvem), `esi`=P1. `ip_special.csv`: `FUN_00559750` tenta `P2+ip_special.csv` e, se nao existe, o nome relativo (VFS padrao).
- Assimetria: `exists()` consulta o VFS (`CEvPackAndAnsiManager`, 41 virtuais); o pack e `data.evp`. O diretorio `local/euramerican` solto na pasta do jogo existe (DESCONHECIDO se o VFS prefere arquivo solto a pack; nao abri). Se alguem editar CSV solto, a ordem pack x solto e INFERIDO.

## 4. Os 6 CSV ausentes do data.evp

Nenhum dos nomes existe no indice do data.evp (34.356 entradas). `ucfile.evp` (243 KB) usa outro formato de indice; nao decifrei, DESCONHECIDO se tem esses arquivos.

| classe | string no exe | uso |
|---|---|---|
| Gift | `table/gift_item.csv` (0xE90560) | init 0x5677A0: ctor 0x54A790, `exists()` com 2 prefixos, **sem Load** no init (OBSERVADO) |
| GiftBag | `table/gift_bag.csv` (0xE9054C) | ctor 0x54A820, idem, sem Load |
| StoneExp | `stone_exp.csv` (0xE90900) | path montado em 0x56933D, ctor em 0x56936C, o path e SOBRESCRITO por `table/ui.csv` antes do proximo Load: **nunca carrega** (OBSERVADO) |
| Lineup / LineupPos | `table/lineup.csv` (0xEAC5BC), `table/lineup_pos.csv` (0xEAC5F0) | `FUN_0072F0C0` (xrefs 0x72F2E1/0x72F387 e 0x72F120/0x72F1A2), dois prefixos. Falha derruba o init do subsistema de formacao, nao o cliente (INFERIDO) |
| TrafficAutoWalk | `table/traffic_autowalk.csv` (0xEBF4A4) | `FUN_00081EC80`/0x85AC19, construtor 0x85A910 (nao lido a fundo) |

Conclusao: faltar esses CSV nao e erro do cliente: Gift, GiftBag e StoneExp nunca sao carregados pelo init; Lineup e AutoWalk sao subsistemas opcionais (INFERIDO). Hipotese de que o servidor entrega ficou sem apoio no codigo lido.

## 5. Pendencias e limites

- Loader de Lineup, TrafficAutoWalk, GuildBuilding/GuildReputeSet (carregados em `FUN_008DD0A0`, strings `guild_building.csv` 0xEA5F5C e `guild_repute_set.csv` 0xEA5F1C), IpSpecial (`0x53A750/0x53AA70`) e LanAgent nao foram lidos: marcados INFERIDO (mesmo molde generico).
- BOM: o sniff existe (0xA3E440); nao provei qual chamada o liga ao EvCsv.
- Chaves e contagens sao de calculo estatico do algoritmo no pacote real, nao de execucao do jogo. Nada ao vivo foi feito.
- Os 6 `.dat` (Effect, Item, Model, Npc, Skill, Task) nao entram aqui: tem Serialize proprio.
