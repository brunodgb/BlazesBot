# Frente: tabelas (data.evp, CGameResTable*)

Gerado em 21/12/2026. Distinção: OBSERVADO = bytes/arquivos que vi e extraí; INFERIDO = hipótese ainda sem desmontagem ou prova ao vivo.

## 1. Pacote .evp (OBSERVADO; já estava no bot, `core/grade_andavel.py`)

- `data.evp` (1,6 GB, 34.356 entradas): cabeçalho de 64 B, u32 em +60 aponta a tabela de entradas.
- Tabela e entradas: os **64 primeiros bytes em TEA** (chave do client.exe, 32 rodadas) e o resto em zlib.
- Cada entrada da tabela: `u32 tam, nome, u32 off, u32 gravado, u32 final, u32 tipo, 8 zeros, 16 hash`.
- NOVO nesta frente: o campo **tipo** decide o armazenamento. **tipo 5** = TEA(64 B) + zlib (CSV, LUA, e 117 `.dat`). **tipo 1** = bytes crus, sem TEA nem zlib (70 `.dat`, entre eles `item.dat`, `skill.dat`, `effect.dat`, `task.dat`, `model.dat`, `path.dat`). `grade_andavel._abrir` aplicado a tipo 1 dá "incorrect header check"; basta ler `gravado` bytes.
- Lacuna: `map_region.csv`, `scz001/scz001a/npc.csv`, `spve001/spve001/npc.csv` falham no zlib (entradas de 24 a poucas centenas de bytes; provável `final` < 64 B ou tipo diferente). Não investigado.
- `ucfile.evp` (249 KB) não foi aberto nesta frente.

## 2. Extração (OBSERVADO)

`scripts/tabelas_extrair.py` extrai as 576 entradas `...\table\*.{csv,dat,lua,txt,ini}` para `dados/tabelas/local/...` (573 ok, 3 erros acima). Usa o leitor do bot (importa `blazesbot.core.grade_andavel`). Auxiliares: `tabelas_evp.py` (lista/lê uma entrada), `tabelas_hex.py`, `tabelas_str.py` (strings + xrefs), `tabelas_sonda.py`, `tabelas_npc.py`.

CSV: GBK (alguns com BOM UTF-8). Cabeçalho em 2 ou 3 linhas (tipo da coluna, descrição em chinês, nome em inglês). Texto de interface aparece como `$L:chave$` (tabela de tradução em outro arquivo, não rastreada).

## 3. Tabelas em CSV legível (OBSERVADO) — o que existe

| arquivo (`local/common/table/`) | conteúdo |
|---|---|
| `scenes.csv` | cena -> xml/snw, pasta de npc, `RegionTable`, `PKTable`, `AreaTable` |
| `reborn_<cena>.csv` | **áreas de nascimento dos mobs**: retângulos `x1 y1 x2 y2;...`, ponto `pos`, pasta do grupo (`xiaorenguowc/`) |
| `area_<cena>.csv` | regiões nomeadas com retângulos (música, zona) |
| `main/<pasta>/npc.csv` e `<cena>/.../npc.csv` | **posição fixa de NPC**: `typeid,posx,posy,dir` |
| `npc_shop.csv` | loja: id, dono (NPC), nome, `SaleAgio`, lista de itens à venda, itens raros |
| `traffic_station.csv`, `traffic_line.csv` | estações de viagem (cena, x, y) e linhas (de, para, nível, tarifa, exigência) |
| `map_zone.csv`, `map_continent.csv` | zonas do minimapa-múndi, retângulos, escala, fundo |
| `ride.csv` | montaria: modelo, **velocidade**, pose |
| `effect.csv`, `attrib.csv`, `itemsuit.csv`, `itemegg.csv`, `compose.csv`, `ectype.csv`, `dungeon.csv`, `bus_*.csv`, `actor.csv`, `ui.csv`, `pose_info.csv`... | efeitos/buffs, atributos de equipamento, conjuntos, ovos, fusão, cave (nível mínimo, ponto de nascimento), classes iniciais |

Nota: a lista de itens de `npc_shop.csv` e `itemsuit.csv` referencia ids de tipo de item; os nomes e preços estão em `item.dat`.

## 4. Tabelas binárias `.dat` (item, skill, effect, task, npc, model, path, npc_rebirth)

Formato OBSERVADO do cabeçalho: `00 00 <u8 len> "CGameResTable<Nome>" u32 versão(=1) u32 nº_registros ...`. Registro = fluxo **empacotado** (campos de 1, 4 bytes e strings `u32 len + bytes`; sem alinhamento). Há expressões CExpr embutidas (`0x17 0x03 <i32>`, `0x17 0x05 <float>`, `0x18 0x07 <len|0x80> "AddEffect"`), visíveis em `skill.dat`.

- `item.dat`: 7,3 MB; registro 0 traz string `v=1;s=1|i=6158;smL=7;t=604800;b=2`. Contagem 10.263 (0x2817) no cabeçalho. **Layout não decodificado.**
- `skill.dat`: 825 KB, 1.503 registros (0x05df). **Layout não decodificado.**
- `npc.dat`: 2,9 MB, **5.871** registros (0x16ef). **Nome em inglês puro no registro.** Parser heurístico (INFERIDO, validado parcialmente) abaixo.
- Quem lê: strings `effect.dat/model.dat/npc.dat/task.dat/skill.dat/item.dat/npc_rebirth.dat` em `.rdata` 0xE8E894..0xE90648; referências em 0x54b147, 0x564379, 0x564579, 0x564779, 0x564979, 0x564b79, 0x568f0e, 0x568967, 0x568b11, 0x568cf5, 0x569034, 0x569a4a, 0x56cdcb. O trecho 0x564A80 (função de carga do item: aloca 0x90 B, `call 0x542a70`, guarda o ponteiro em `[0x105ee00]`, chama 0x563270 com o caminho) e 0x568F80..0x5690D0 foi visto. O caminho de CSV (`0x563270`, usa mapa de colunas por nome) e o de `.dat` são parentes; o leitor registro a registro não foi achado. Precisa de descompilação.
- Tabelas CGameResTable* (RTTI 0xE8D5xx..): globais por tabela, p.ex. `[0x105ee00]` (obj de 0x90 B, tabela em +8) e `[0x105ee04]` (+8, usado em 0x568FEF). Qual global é qual tabela NÃO conferido.

### npc.dat: parser heurístico (`scripts/tabelas_npc.py`, saída `dados/tabelas/npc_basico.csv`)

Âncora no fluxo: `u16 ?? | u32 len | nome ASCII | u8 flag | u32 1 | u32 100 | u32 a | u32 0 | u8 0 | u32 nivel | u32 hp | u32 y`.
- 2.292 dos 5.871 registros casam (o resto tem nome fora do padrão ASCII/flag diferente).
- **nível** conferido contra `docs/monstros-do-site.json`: 319 de 340 nomes achados (94%) têm o nível do site entre os candidatos (nome repetido tem variantes).
- **hp**: campo logo após o nível. Valores crescem com o nível (Golden Leopard nv3 = 77, Boa nv11 = 267, Male Aborigine nv15 = 378; boss "Buddha (Exorcism)" nv82 = 472.713). INFERIDO como HP máximo; NÃO provado ao vivo.
- O `u16` antes do tamanho NÃO é um id único (983 valores para 2.292 registros): descartar como id. O id de tabela (o que o jogo dá ao alvo) não foi identificado no registro.

## 5. Onde ficam em memória (INFERIDO, não conferido)

Tabelas por RTTI `CGameResTableXxx` + `USXxx::CGameResTable` (template). O jogo expõe o resultado via Lua (`uiItemGetItemClassInfoByTableIndex`), já usado no bot. Singleton/getter por id: não localizado (frente seguinte, pede Ghidra).

## 6. Em aberto

1. Layout de registro de `item.dat`, `skill.dat`, `effect.dat`, `task.dat`, `npc.dat` (completo), `model.dat`, `path.dat`, `npc_rebirth.dat` (pede o leitor, Ghidra nos VAs abaixo).
2. Tradução das chaves `$L:...$` (arquivo de idioma).
3. `ucfile.evp`.
4. As 3 entradas CSV que falham.
5. Validar `hp_inferido` com leitura ao vivo do alvo (máx HP) de 3 mobs.
