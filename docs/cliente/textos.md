# Textos (nomes e descrições) — de onde vêm

Frente TEXTOS, 21/12/2026. Só leitura: tudo saiu do `data.evp` e dos CSVs já gerados em `dados/tabelas/dat/`.
Legenda: **OBSERVADO** = visto nos dados; **INFERIDO** = deduzido; **DESCONHECIDO** = não achei.

## 1. Onde ficam (OBSERVADO)

Os textos NÃO estão nos `.dat`. Estão em CSVs de idioma dentro do `data.evp`, pasta `local\euramerican\language\`
(idioma "euramerican" = inglês; `local\common\table\local_and_language.ini` aponta `local = path = "euramerican"`,
`language = "utf8"`). Entradas tipo 5 (TEA + zlib, mesma abertura do `.dat`), depois de abertas são UTF-8 com BOM.
Lista completa do pacote (34.356 entradas): `dados/tabelas/textos/_evp_lista.tsv`.

| arquivo (`local\euramerican\language\`) | bytes abertos | linhas | conteúdo |
|---|---|---|---|
| `item_desc.csv` | 541.784 | 5.437 | `ID, Name, Desc` |
| `item_desc_76-80.csv` | 87.842 | 778 | idem, itens novos (nível 76-80) |
| `skill_desc.csv` | 95.409 | 668 | `ID, Name, Desc, TalentDesc` |
| `effect_desc.csv` | 125.710 | 1.056 | `ID, Name, Desc` |
| `task_desc.csv` | 772.239 | 1.449 | `ID, name, desc, talk_pre, talk_accept, talk_doing, talk_finish, task_failed` |
| `task_desc_76-80.csv` | 384.931 | 856 | idem, quests novas |
| `itemsuit_desc.csv` | 26.619 | 174 | `ID, Name, Action1_hint..Action10_hint` (bônus de conjunto) |
| `message_table.csv` | 285.659 | 6.103 | `STRID, LAN, Remark`: **nomes de NPC (`npc_N`, 3.615), títulos (`name_N`, 212)**, ajuda, estações, cenas |
| `message.csv` / `message_script.csv` / `message_ui.csv` / `message_xml.csv` | 212 / 145 / 70 / 224 KB | 2.984 / 1.126 / 1.911 / 1.168 | mensagens de sistema, falas de script, textos de UI (chave numérica), falas de NPC e ajuda |
| `replace_text.csv` | 16.176 | 270 | `ID, Prefix, Content`: textos de emote (`$N`, `$n`) |

Cada CSV tem uma linha de cabeçalho "marca" em chinês (`程序员标记不用翻译` = "marca do programador, não traduzir") e depois a linha
de nomes de coluna. As linhas de dados têm largura fixa (colunas vazias no fim).
Os nomes dos CSVs aparecem como string no exe (`item_desc.csv`, `skill_desc.csv`, `task_desc.csv`, `effect_desc.csv`,
`message_*.csv`, `itemsuit_desc.csv`, `replace_text.csv`; endereços `0xE909A8..0xE90E20`, `0xE94598`, `0xEB84A4`) e também
`item_desc_table_split` / `skill_desc_table_split` / `task_desc_table_split` (0xE909B8, 0xE90A68, 0xE90AC8), coerente com as
partilhas `_76-80`. Não decompilei o CGameResTableLanAgent (0x5321D0 é um `ret`; 0x541280 só limpa uma lista): a regra abaixo vem
dos dados, não do código.

## 2. Regra da chave

**skill, item, effect, task (OBSERVADO):** o texto liga-se por **ID numérico igual ao do `.dat`**.
`skill_desc.ID == skill.dat.ID` (666 de 666 batem), `effect_desc.ID` (1.054 de 1.054), `item_desc` + `item_desc_76-80`
(6.064 de 6.092 batem; 28 IDs só existem no texto), `task_desc` + `_76-80` (2.145 batem; 155 só no texto).
A coluna `Name`/`Desc`/`desc` do `.dat` é sempre vazia; o `.dat` não guarda texto.
Quando `item_desc` e `_76-80` repetem o ID (119 IDs), `_76-80` é mais novo e o gerador o usa (os nomes divergem de verdade:
ex. 8557 "Jade City Identify Plate (Iron)" → "Royal Castle ID (Iron)"). Nenhuma sobrescrita troca inglês por chinês.

**NPC (OBSERVADO):** o texto vem de `message_table.csv`, chave **`npc_<ID do NPC>`** (ID = coluna `ID` de `npc.dat`, não o ModelID).
- `message_table["npc_<ID>"]` existe para 3.332 NPCs; onde `npc.dat.Name` já era texto, 3.117 conferem e 210 diferem
  (o `.dat` traz uma versão mais velha, ex. "Asura Hades Patrol -1" × "-2"; o texto de `message_table` vence).
- `npc.dat.Name` = `table_npc_N` (843 NPCs) é só um **marcador sem texto**: o `N` NÃO é o ID do NPC (vários NPCs diferentes
  compartilham `table_npc_2803`: IDs 2082..2086, e o texto real deles aparece em `npc_<ID>`: "Wu Yumao", "Meng Hao"...). Nenhuma chave
  `table_npc_N` nem `npc_N` (com o N da chave) existe nos 5 `message*.csv`. Só 5 desses 843 têm texto por `npc_<ID>`.
  Os 838 restantes ficam com a chave crua (é o `table_npc_NNNNN` que o jogo mostra e que o usuário viu na memória). INFERIDO:
  o cliente cai na chave quando não acha texto.
- Título do NPC: `npc.dat.NpcTitleStr` é texto cru (830 NPCs) ou `table_name_N` (165). Nos 165, o `N` também não serve; o texto real
  está em `message_table["name_<ID do NPC>"]` (157 achados).
- `model.dat` e `item.dat` têm poucas colunas com `table_...` (11 `table_npc_*` e 6 `table_pet*` em `model.f_0008`; 5
  `table_card_val_year` em `item.OtherParam`): nenhuma resolve em `message*.csv`.
- Chaves de quest em `task.dat` (`table_interview_N`, `table_useitem_N`, `table_killnpc_N`; 29 ocorrências): existem `interview_N`
  (37) e `useitem_N` (36) em `message_table`, mas as chaves do `.dat` não casam por sufixo direto; não fechei essa ligação (DESCONHECIDO).

Validação contra `dados/tabelas/npc_basico.csv` (2.292 linhas, `id_u16`): **2.292 de 2.292 nomes batem**. O `id_u16` do
`npc_basico` é o **ModelID** do NPC (2.119 batem por ModelID; só 173 batem também por ID, por coincidência). Vários NPCs podem
dividir um ModelID; o nome conferiu em pelo menos um deles em todos os casos.

## 3. Arquivos gerados (`dados/tabelas/textos/`)

`item.csv`, `skill.csv`, `effect.csv`, `task.csv`, `npc.csv`, `itemsuit.csv`, `replace_text.csv`, `mensagens.csv`
(todas as 13.291 chaves dos 5 `message*.csv`: `arquivo, chave, texto`), `_evp_lista.tsv`. Todos UTF-8 com BOM.
`npc.csv`: `id, nome, fonte, name_dat, model_id, nivel, hp, titulo`; `fonte` diz de onde veio o nome
(`message_table[npc_ID]` | `dat.Name` | `chave_sem_texto` | `vazio`).

## 4. Cobertura (contra os IDs de cada `.dat`)

| tabela | no `.dat` | com nome | em inglês (sem CJK) | observação |
|---|---|---|---|---|
| skill | 1.503 | 666 (44%) | 662 | 4 nomes em chinês |
| effect | 1.864 | 1.054 (57%) | 1.052 | muitos efeitos têm nome, sem `Desc` |
| item | 10.263 | 6.058 (59%) | 5.991 | 67 nomes em chinês (`_76-80`); **4.205 itens sem texto** |
| task | 2.219 | 2.145 (97%) | 2.029 | 153 em chinês; 155 IDs só no texto |
| npc | 5.871 | 4.475 (76%) | 4.404 | 838 só com a chave; 558 com Name vazio sem texto |

Ver `fonte` de NPC: 3.220 por `message_table`, 1.255 só pelo `.dat`.

## 5. O que falta / DESCONHECIDO

- **4.205 itens sem nome** em qualquer CSV de idioma (IDs de 559 a 16.298, concentrados em 9.000-16.000; têm ícone e atributos
  normais no `.dat`, p.ex. 10183, 12752, 15289). Não achei outra fonte de texto. Hipóteses não testadas: o servidor manda o nome;
  ou o cliente mostra vazio/ID. O jogo ao vivo pode confirmar (ler o nome de um item 10183 por memória/Lua).
- 837 skills (de 1.503) e 810 efeitos (de 1.864) sem texto algum; causa DESCONHECIDA (podem ser internos, não confirmado).
- 558 NPCs com `Name` vazio e sem `npc_<ID>` (132 dos 578 vazios têm texto por `npc_<ID>`), 838 NPCs só com a chave.
- Nomes em chinês residuais: item 67, skill 4, effect 2, task 153, npc 71 (texto não traduzido na origem).
- Defeito de codificação em `npc.csv` do `.dat` (frente anterior): alguns `Name` com texto chinês aparecem como mojibake
  (ex. NPC 743: `5绾ч挀楸�` no `.dat` × `5级钓鱼` em `message_table`), porque foi decodificado em GBK. O gerador de textos prefere
  `message_table` quando existe; os poucos sem texto ali continuam errados.
- `message_xml` (falas `npctalkN`, ajuda) não foi ligado às quests/NPCs; `common\talk\*.xml` (1.009 arquivos) são as falas.
- A ligação `table_interview_N`/`useitem_N` de `task.dat`, e `CGameResTableLanAgent` não foi decompilado.

## 6. Reproduzir

`py310 = C:\Users\bruno\AppData\Local\Programs\Python\Python310\python.exe` (precisa do `blazesbot.core.grade_andavel` só para ler o formato)

1. `scripts/txt_listar.py` — lista o `data.evp`.
2. `scripts/txt_extrair.py` — abre os CSVs de idioma em `dados/tmp/lang/` (necessário para o passo 3; **não apagar**).
3. `scripts/txt_gerar.py` — gera `dados/tabelas/textos/*.csv` e imprime a cobertura.
4. `scripts/txt_validar.py` — confere com `npc_basico.csv` e as duplicatas.
Apoio: `txt_lib.py`; sondas `txt_cobertura.py`, `txt_sonda_*.py`, `txt_olhar.py`.
