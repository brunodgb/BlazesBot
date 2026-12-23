# Frente PACOTE: inventario completo do data.evp e do ucfile.evp (client.exe ver.6403)

Data: 21/12/2026. Trabalho 100% estatico e somente leitura (nenhum processo lido, nenhum arquivo do jogo alterado).
Legenda: [OBS] = conferido por mim nos bytes ou por cruzamento com dado ja medido. [INF] = deduzido. [DESC] = nao decifrado.

Entregas (tudo em `RAIZ = C:\Program Files (x86)\TalismanOnline\Descobertas`):

| arquivo | conteudo |
|---|---|
| `dados/pacote/indice.tsv` | as 34.356 entradas: caminho, categoria, tamanho final, tamanho gravado, armazenamento, 16 primeiros bytes, se foi extraida, descricao |
| `dados/pacote/arquivos/` | 2.207 textuais extraidos preservando caminho (lua compilado, xml, ini, txt e TODOS os csv, inclusive `local\`), 9,7 MB |
| `dados/pacote/lua_dis/` | desmontagem de 489 scripts Lua compilados (`.lua.txt`) + `resumo.tsv` (funcoes, instrucoes, strings), 12 MB |
| `dados/pacote/path/*.tsv` | grafo de nos de caminho de 7 cenas (id, x, y, tipo, vizinhos) |
| `dados/pacote/npclocation_nomes.tsv` | posicao fixa de NPC/mob/boss das cenas fb001, fb002 (HH), fb004 e eventos, com nome/nivel/HP |
| `dados/pacote/spawns.tsv`, `spawns_resumo.tsv` | 24.261 spawns de 143 `npc.csv` (typeid, x, y, dir) com nome/nivel/HP |
| `dados/pacote/cavernas.tsv` | as 27 instancias (ectype): nivel minimo, ponto de nascer, ponto de saida, cena, tabela de area, NPC da porta |
| `dados/pacote/areas.tsv`, `reborn.tsv`, `zonas.tsv` | sub-areas nomeadas por cena (retangulos), pontos de renascer, zonas do mapa-mundi |
| `dados/pacote/teleportes.tsv`, `voos.tsv` | 270 linhas de teleporte entre 230 estacoes (preco, nivel) e 24 voos com a rota |
| `dados/pacote/ucfile/`, `ucfile_indice.tsv`, `ucfile_dis/` | conteudo do `ucfile.evp` |
| `dados/pacote/indice_bruto.tsv` | saida crua do extrator (entrada do `pacote_indice.py`) |
| `scripts/pacote_*.py` | extrator, leitor de uma entrada, desmontador Lua, decodificador de `path.dat`, e os geradores acima |

## 0. O que decidir primeiro

1. **Defeito no bot: bloco de colisao com y negativo** (secao 6.3). `grade_andavel` le o y como positivo. Afeta 21 das 48 cenas, inclusive BC (`fb005`) e a principal (`world`). Nao afeta hoje `cenas.json` (world2/world4) nem a HH.
2. **Dois outros limites do mesmo leitor** (secao 1): blocos crus (tipo 1) e arquivos pequenos.
3. **Dados novos prontos para uso:** grafo de rotas `path.dat` (secao 7), spawns e bosses (secao 4), caves (secao 5), teleportes (secao 6.4).

## 1. Contêiner `data.evp` [OBS]

- 1.611.066.876 bytes. Cabecalho de 64 bytes; u32 em `+60` = deslocamento da tabela. A tabela tem 8 bytes de tamanhos (menor dos dois e o tamanho gravado), ja vem TEA+zlib. Registro: `u32 tam_nome, nome (latin-1, barra invertida), u32 off, u32 gravado, u32 final, u32 tipo, 8 zeros, 16 de hash`.
- 34.356 entradas. Tipo **5** = 34.088 (TEA nos primeiros bytes + zlib). Tipo **1** = 268 (bytes crus, sem TEA nem zlib): 70 `.dat` (as 7 tabelas binarias, 7 `path.dat`, `npc_rebirth`, `paths.dat`, e os `ui\*.dat`), **93 `.blb` + 93 `.blc`** (todos os blocos das cenas `sfb054`, `sfb055`, `sfb056`, `sfb077`, `w_ghs`, `w_xsc`) e 12 sons (6 `.wav`, 6 `.ogg`). [OBS]
  UTILIDADE PARA O BOT: `grade_andavel.montar` chama `_abrir` em todo `.blb`; nessas seis cenas o bloco e cru e falha (provado: `sfb055` = "incorrect header check"). Correcao: se `tipo == 1`, usar os `gravado` bytes sem `_abrir`.
- `ucfile.evp` (249.265 B) **nao** e o mesmo formato: e um **ZIP comum** (`PK`), 34 arquivos do launcher/updater: `render.lua` (30 KB, Lua em TEXTO, desenha a janela do launcher), `message.csv` (textos de erro do launcher: "Can't find resource file", "Client Version Error", "Time Out"...), `bg1.jpg`, 30 `.tga` de botao/barra. Nada de jogo, nada de credencial. [OBS]

## 2. Inventario por categoria [OBS] (`indice.tsv`)

| categoria | arquivos | tamanho final | onde |
|---|---|---|---|
| modelo-ator `.eva` | 9.667 | 1,35 GB | `model\actor` 4.435 (1,13 GB), `scene\actor` 5.232 (217 MB) |
| textura `.dds/.tga/.bmp/.ifl` | 18.988 | 1,12 GB | `scene\texture` 7.089 dds, `model\texture` 6.934, `ui\textures` 4.700, `ui\tex_high`, minimapa |
| mapa-camada `.blc` | 490 | 185 MB | `maps\<cena>\*.blc` |
| modelo-pele `.evs` | 1.480 | 53 MB | `model\actor` |
| som `.wav` | 594 | 46 MB | `audio\` |
| dat-caminho | 8 | 32 MB | `local\common\table\{main,world2,world3,world4,sfb054,sfb055,sfb077}\path.dat` + `maps\sfb055\paths.dat` |
| musica `.ogg` | 34 | 20 MB | `music\` |
| dat-tabela | 7 | 14 MB | `item,skill,effect,task,npc,model,npc_rebirth .dat` (tipo 1) |
| cena `.snw` | 48 | 5,3 MB | `maps\<cena>\<cena>.snw` |
| csv | 385 | 5,0 MB | 368 em `local\`, 17 `sn_perf_stat.csv` em `maps\` |
| lua compilado | 489 | 4,3 MB | `local\` 311, `ui\` 132, `script\` 46 |
| dat-ui | 170 | 1,3 MB | `ui\frm_*.dat` 167 + 3 em `local\euramerican\ui` |
| xml | 1.307 | 0,87 MB | `local\common\talk` 1.009, `maps\` 199, `local\common\help` 94 |
| backup `.bak` | 7 | 0,77 MB | `maps\sfb014`, `sfb015`, `sfb016` (copias do editor) |
| colisao `.blb` | 490 | 0,6 MB | `maps\<cena>\*.blb` |
| material `.evm` | 165 | 0,1 MB | `model\material` |
| ini 9, dat 2, txt 16 | 27 | 19 KB | `client_engine.ini`, `client_game.ini`, `local\*.ini`, `misc\*.dat`, logs do editor |

Por pasta raiz: `model` 13.014, `scene` 12.437, `ui` 5.131, `local` 1.828, `maps` 1.268, `audio` 594, `script` 46, `music` 34, `misc` 2, mais `client_engine.ini` e `client_game.ini` na raiz. **Efeitos** (prefixo `eff`, contados dentro das categorias acima): 1.871 `.eva` em `model\actor` (128 MB), 309 texturas em `model\texture`, 31 em `scene\texture`, 5 `.eva` em `scene\actor`, 5 em `ui\textures`, 4 sons. Nao ha shader (`.fx/.vsh/.psh`) no pacote: nenhuma entrada com essas extensoes. [OBS] (os shaders, se existem, estao no `.exe`.)
`client_game.ini` lista os sistemas do jogo (`skill = CGsSkillClt`, `item`, `scene`, `battle`, `chat`, `pet`, `team`, `task`, `drop`, `antirobot = CGSAntiRobotClt`, `stall`...), que casam com as classes do RTTI. [OBS]

## 3. Lua compilado: formato e o que ha nos 489 scripts [OBS]

- **Formato:** Lua **5.0** com assinatura trocada. Cabecalho de 22 bytes `1B 'w' 'p' 's' 10 01 04 04 04 | 06 08 09 09 | 08 | double de teste`: versao 0x10, little-endian, `sizeof(int)=4, size_t=4, Instruction=4`, campos `SIZE_OP=6, SIZE_A=8, SIZE_B=9, SIZE_C=9`, numero 8 bytes. Funcao: source, linedefined, nups, numparams, is_vararg, maxstack, lineinfo, locvars, upvalues, constantes (tipo 3 = double, 4 = string com NUL), protos filhos, codigo. Instrucao 5.0: `A` no topo (bits 24-31), `B` bits 15-23, `C` bits 6-14, `Bx` 18 bits a partir do bit 6; constante em RK = valor >= 250. Conjunto de opcodes = o padrao da 5.0 (`MOVE`..`CLOSURE`, 35 ops). [OBS: os 489 arquivos parseiam ate o ultimo byte, e as constantes/GETGLOBAL/SETGLOBAL saem coerentes (`OnAreaLoaded`, `RenderLoad`, `NpcLocation`...)]
- [OBS] A assinatura `1B 'wps'` esta no proprio `client.exe` (VA `0xF2CE45`, ao lado das strings `Lua`/`main`): e o undump do Lua 5.0 estatico (`lua.md`), com a assinatura trocada. O "Lua 5.1" citado em `rede3.md` para o blob da rede conflita com isso e deve ser lido como [INF] ate alguem conferir (`luaL_loadbuffer` aceitar texto e certo; a versao do bytecode aceito e a 5.0 modificada). [INF]
- Excecao: `ucfile.evp\render.lua` e texto puro.
- Ferramenta: `scripts/pacote_lua.py <pasta> <saida>` grava a desmontagem por arquivo. Nao ha decompilador para fonte; a desmontagem basta para extrair tabelas e nomes de funcoes.

### 3.1 O que vem la dentro (o achado grande desta frente)

1. **`local\server\**` e `local\server\euramerican\**` (95 scripts, ~2 MB):** scripts **do servidor** que acompanham o pacote do cliente: `table\npc.lua` (11.919 instrucoes, AI/tabela de NPC), `table\share.lua`, `config\npc_drop.lua`, `config\world_event\*.lua`, e **AI de chefe por instancia** (`table\<instancia>\<sub>\ai\<nome>.lua`, classe `CAIObject`, tabelas `AITable`/`AIObjTable`, ganchos `OnCreate/OnDead/OnTimer`, chamadas `AddToHateList(_Ex)`, `ActivePatrol`, `CheckUseSkill`, `CreateNpc`, `Disappear`, `CreSetPositionById`, `ModifyAttackFlag`, `BroadcastMedia`, `Say`). Instancias cobertas: sfb015, sfb019, sfb020, sfb039 (4 salas), sfb043a/b, sfb054, sfb055, sfb056, sfb077, `yinfengdong` (CWC), `haidaochaoxue`, `sd002`, `world2/*`, `world4/*`, `spve001/*` e outras. [OBS]
   - **CWC (Chill Wind Cave = `yinfengdong`)**: `local\server\common\table\yinfengdong\yinfengdong\ai\yinfengdong.lua` (1.541 instrucoes, 54 funcoes): mecanica scriptada de chefe (cria e some NPC, troca de alvo por hate, usa skill por condicao, falas). [OBS]
   - **BC (Bewitcher Cave = `yaorendongfu`) e HH (`ciyunsihuanxidian`)**: NAO ha AI de chefe aqui. Da HH so ha um stub de 23 instrucoes (`CAI_264`: ao morrer cria um NPC). Da BC nao ha script de AI nenhum. [OBS: `rg yaorendongfu resumo.tsv` = 0 em `local\server`]
2. **`script\*npclocation*.lua` (46 em `script\`):** tabelas literais `NpcLocation[i] = {npc_typeid, x, y, direcao}`. Ver secao 4.
3. **`local\common\config\*.lua` e `local\euramerican\config\*.lua` (42):** regras de jogo em Lua: `battle.lua` (`PkPunish_DropEquipmentRate`, `Ectype_MinRiderLevel`, `OnNpcBackAttackUser`, `DeBuffWeakTime`), `anti_robot.lua` (`AnswerTimeLimit`, `AskInterval`, `AutoAskFlag`, `LoginAskFlag`, `AntiAddUserExp`...), `concentrate.lua` (meditacao: `ConcentrateMinLev`, exp por minuto), `fishing.lua`, `run.lua` (evento de corrida, 3,3 mil instrucoes), `pve.lua`, `peach.lua`, `citywar.lua`, `guildwar.lua`, `school.lua`, `stall.lua`, `consign.lua`, `item.lua`, `dungeon.lua`, `god.lua`. Sao FUNCOES e constantes (precisam de execucao ou leitura de constantes para os valores), nao tabelas planas.
4. **`local\common\table\{area,reborn,npc_assign}_*.lua`:** so ligam a cena aos CSV (`RenderLoad('maps/fb002/fb002.xml')`, `TableLoad('monster', 'local/common/table/npc.csv', 'ID')`). Sao scripts do **editor de mapa** embutidos no cliente (`OnGridRClick`...), nao logica de jogo. [OBS]
5. **`ui\*.lua` (132) e `local\euramerican\ui`:** logica das telas (`frm_*.lua`). O sistema de UI chama as funcoes `ui*` ja catalogadas em `docs/LUA-DO-CLIENTE.md`. A desmontagem permite achar, por tela, qual `ui*` ela chama.
6. **`script\stage\*.lua` (7) e `script\dungeon\*.lua` (6):** criacao de personagem/login (`login.lua`, `*_create_role.lua`) e instancias PvP (`3c`, `guildwar`, `husong`, `protect`).

UTILIDADE PARA O BOT: o AI do CWC e das caves de nivel alto e a especificacao do que o chefe faz (invoca, some, muda alvo). Pode embasar a decisao de "quando usar AoE / quando focar alvo" sem tentativa e erro. Risco: o servidor real pode divergir deste script (e o pacote do cliente, nao do servidor). Marcar como [INF] ate medir ao vivo.

## 4. Posicao de NPC, mob e boss: tres fontes, todas estaticas [OBS]

### 4.1 `script\*npclocation*.lua` (`npclocation_nomes.tsv`, 1.565 linhas)

`NpcLocation[i] = {typeid, x, y, direcao 0-15}`, ja casado com `tabelas/textos/npc.csv` (nome, nivel, HP). Arquivos: `npclocation_fb001` (Snake Cave, 166 posicoes), **`npclocation_fb002` (HH, 113)**, `npclocation_fb004` (Rattan Cave, 130), `npclocation_fb015`, `npclocation.lua` (120 mobs de campo, bosses do mapa-mundi), eventos (`mlkillmonster`, `newyear`, `xmax`, `duanwu`, `zhongqiu`) e `npclocation_war1/2` (Blood Palace: 299 posicoes cada).

**Prova de coordenada (HH, comparacao com o `mapa_hh.py` do bot):**

| boss | npclocation_fb002 | anotado no bot (`COORDENADA_ANOTADA_NO_LUA`) |
|---|---|---|
| Fa-Yuan (id 263) | (275, 139) | Boss 1 (273, 138) |
| Green Robe Master (262) | (550, 193) | Boss 3 (551, 192) |
| Buddhist Monk Purple Moon (264) | (528, 109) | Boss 4 (527, 108) |
| Zaton (266) + Callet Head Young (280) | (393, 149) + (397, 149) | Boss 2 "Dupla" (410, 135) |

As coordenadas estao na MESMA grade que o bot usa (celula de colisao). [OBS] Tres bosses batem a ~1-2 unidades. O boss 2 (Dupla) NAO bate: a posicao de spawn (393-397, 149) fica a ~15-19 unidades do ponto onde o bot espera (408-410, 135-136). [INF] Explicacoes possiveis: os dois patrulham/vem ate o jogador (campos `MoveRange`/patrulha do `npc_rebirth.dat`), ou o ponto de luta do bot e onde eles chegam no aggro. [DESC] Nao medido.
Demais NPCs da HH: Monk Mao Tai L26 (212,150), Loong Fei L26 (70,106), 8 Elite Axe Monk Soldier perto do boss 4 (516,129), um Elite Axe Monk Soldier (id 279) em (55,30), ao lado do ponto de nascer [INF: nao e o NPC da porta, que e o 278 e fica fora, em (-342,-288)], Servant Child, Locked Up Examinee, e as ondas de Elite (Bandit L25 x20, Mace Fatso L26 x14, Blackshirt Bandit L27 x12, Play Boy L26 x10, Monk Ranger L29 x10, Lecher L27 x10, Fatal Centipede L29 x6, Black Leopard L28 x6, Callet L28 x4, Golden Silkworm Guard L25 x3).
O ponto de nascer da HH (`ectype.csv`: `55,33,0`) fica a 3 unidades do NPC id 279. [OBS]
Todos os 114 pontos (NPCs da HH + ponto de nascer) caem em celula andavel da grade `fb002` (100%). [OBS: `scripts/pacote_valida.py`]

### 4.2 `local\**\npc.csv` por sub-cena (`spawns.tsv`, 24.261 linhas, 143 arquivos)

Cabecalho `typeid,posx,posy,dir`. `local\common\table\<cena>\<sub>\npc.csv` (versao Asia) e `local\euramerican\table\...` (versao do servidor oficial; em caso de conflito a `euramerican` e a que vale para o seu servidor. [INF]). 169 arquivos `*npc.csv` (143 com linhas, 26 so com cabecalho). Nomes das pastas em pinyin; a ponte pasta -> caverna esta em `cavernas.tsv` (secao 5).
- **BC (`yaorendongfu`, 290 spawns, 28 tipos):** Bloodsucker Queen L49 HP 315.504 em (146,-213); Blaze Skull Marshal L50 HP 247.401 em (75,-405); Blue Fire Whip Skeleton L49 em (459,-208); Four-hand Yaksha Countess L46 em (420,210); Viper War Giant L47 em (47,206); 5 Treasure Box; 26 Gun Witch L50 (HP 10.995, ex. (268,51)); 33 Altar Guard; 21 Sway Fire Elf; 23 Bloodsucker; 21 Fire Eye Skull; 16 Cemetery Guard. As 4 Gun Witch e o agrupamento ja citados no bot batem com o tipo e o nome. [OBS]
- **CWC (`yinfengdong`):** Reviviscent Green Robe Master L70 HP 2.268.000 (377,623); Fallen Libardo L68 (126,427); Taoist Xindzi L67 (92,155); Angel Warrior Tang L69 (423,392); 9 Lava Giant; 13 Freak Butcher; 5 Heavy Armored Beast; guardioes Metal/Wood/Water. [OBS]
- **HH:** `local\common\table\ciyunsihuanxidian\npc.csv` esta VAZIO; a HH usa `npclocation_fb002.lua`. [OBS]
- Coordenadas de cena de instancia: x,y na grade da cena (0..W*256, 0..H*256) igual aos `.blb`. Coordenadas da cena principal/continentes: negativas possiveis, mesma base do bot (ver `path.dat`, abaixo).

UTILIDADE PARA O BOT: da para saber ONDE cada boss e cada Gun Witch nasce SEM ler a memoria da entidade: serve para (a) validar `mapa_hh.py`/BC contra o spawn real; (b) planejar a rota do bot ate o spot do boss; (c) saber quantos mobs ha por sala (contagem de tipos) para os orcamentos de TAB; (d) checar se um boss "sumiu" por ter sido pego por outro jogador. Risco: spawn e inicial; mob que patrulha vem de outro lugar.

## 5. Cavernas/instancias: `cavernas.tsv` (27 ectype) [OBS]

Fonte: `local\common\table\ectype.csv` + `scenes.csv` + `local\euramerican\language\message_table.csv`. Colunas relevantes: `ReqLev` (nivel minimo), `BornPos` (onde nasce ao entrar, x,y,z), `ExitPos` (onde reaparece ao sair, no mapa-mundi), `ExitScene`, `MinChr/MaxChr`, `Limit` (minutos de ociosidade), `SceneResID` = o `id` do link `RequestIntoEctype:...?id=<SceneResID>` dos NPC de porta. Os 27:

| ectype | nome | scene id (link) | pasta em `maps\` | nivel min | nasce (x,y) | sai em (x,y) | NPC da porta |
|---|---|---|---|---|---|---|---|
| 1 | Cloud Mountain Snake Cave | 2 | fb001 | 15 | 472,-208 | -166,-208 | 165 |
| **2** | **Black Wind Camp Happiness Hall (HH)** | **3** | **fb002** | 25 | 55,33 | **-343,-289** | 278 |
| 3 | Tiger Mountain Rattan Cave | 5 | fb004 | 15 | 43,-447 | -206,-824 | 404 |
| 4 | Lotus Cave | 6 | sxfb001 | 10 | 53,36 | 396,1147 | 3130 |
| 5 | Whorl Mountain Fantasy Palace | 4 | fb003 | 40 | 105,-191 | -1206,-1994 | 4335 |
| 6 | Tide Cave | 7 | sxfb002 | 20 | 128,38 | 390,1154 | 3324 |
| **7** | **Vast Mountain Bewitcher Cave (BC)** | **8** | **fb005** | 45 | 423,53 | **1395,-630** | 4484 |
| 8 | Laurel Mountain Laurel Wonderland | 10 | sfb007 | 35 | 92,46 | -353,-902 | 4669 |
| 9 | Sorrow Temple | 11 | sd001 | 1 | 665,456 | 150,500 | - |
| 10 | Ichthyoid Cave Seven Stars Stage | 13 | sfb006 | 55 | 150,60 | 2710,-451 | 4777 |
| 11 | Spider Catacomb | 15 | sfb08 | 60 | 1507,-1480 | 2401,-413 | 4848 |
| 12 | Simen Mountain Silver Fox Cave | 16 | sfb09 | 61 | 410,532 | 1511,1751 | 4938 |
| **13** | **Barbarian Mountain Chill Wind Cave (CWC, [INF] sigla lida como Chill Wind Cave)** | **18** | **sfb010** | 65 | 208,53 | 1655,1008 | 5146 |
| 14 | Bamboo Valley | 19 | sfb011 | 10 | 672,29 | 398,181 | 41 |
| 15 | Ease Cloud Cave | 20 | sfb012 | 25 | 684,528 | -812,-45 | 5543 |
| 16 | Murk Woods | 22 | sfb013 | 30 | 565,1345 | -1501,-136 | 5676 |
| 17 | Dark Stone Area | 23 | sfb014 | 35 | -550,1994 | -1762,226 | 5694 |
| 18 | Guild Demesne | 24 | sbha | 35 | 716,-212 | 300,-500 | - |
| 19 | Peacock River Sorrow Cave | 34 | sfb015 | 70 | -96,635 | 1428,800 | 9400 |
| 20 | (sfb020) | 26 | sfb020 | 15 | 820,-1506 | -166,-208 | 165 |
| 21 | Pirate Lair | 30 | sfb016 | 71 | 715,-1463 | 319,1430 | 8637 |
| 22 | West Palace Organization | 44 | sfb019 | 75 | 717,-162 | -275,2212 | 9848 |
| 23/24 | Peak of Meteorolite Mountain (a/b) | 73/74 | sfb043a/b | 82/83 | 4488,1333 / 5970,453 | -150,2858 | 1402 |
| 25 | (anheidongxue) | 75 | sfb0062 | 83 | -678,577 | 370,3006 | 2396 |
| 26 | Purple Cloud Palace | 45 | sfb039 | 84 | 351,-61 | -720,685 | 1742 |
| 27 | Devil Realm | 33 | sfb056 | 86 | 468,346 | 509,519 | 11096 |

Conferencia com o que o bot ja sabe: HH `ExitPos (-343,-289)` = "Servant Child/saida da HH (-342,-288)" do `REGRAS-DO-JOGO`; BC `ExitPos (1395,-630)` = "depois de sair da BC a conta aparece em (1395,-629)"; link `?id=3` (HH), `?id=8` (BC), `?id=2` (Snake Cave, ja observado) e `?id=18` (CWC); nivel minimo HH 25 e BC 45. [OBS]
- O id do link e a COLUNA `SceneResID` (= `scenes.csv` ID), igual ao `uiWorldMap_GetSelfCurSceneInfo` ja medido (3 HH, 8 BC). [OBS] Entao CWC = cena **18**, nao 19.
- 34 dos 1.009 `local\common\talk\npc_talk_<npcTypeId>.xml` (36 ocorrencias) usam `String:RequestIntoEctype:<texto>?id=<scene>`; 52 arquivos usam `String:RequestLeaveEctype`. O link e do tipo `hlink="String:<Funcao>:<param>"`. O arquivo do NPC da porta e `npc_talk_<NPC da porta>.xml` (ex.: `npc_talk_4484.xml` = BC, `npc_talk_278.xml` = HH).
- Cena **BC = `maps\fb005`**, apesar de o mini-mapa/AI referirem `sfb007`: a coluna `File` de `scenes.csv` diz `maps/fb005/fb005.snw`, a `MiniMap` diz `maps/sfb007/sfb007.xml`. Colisao e area ficam em `fb005`. [OBS: `cavernas.tsv` colunas `cena_snw` x `pasta_minimap`] Prova pela grade: os 292 spawns/pontos da BC caem 100% em chao andavel em `fb005` e so 21% em `sfb007`. CWC em `sfb010`: 112 de 112 (100%). [OBS: `pacote_valida.py`]

UTILIDADE PARA O BOT: tabela oficial de nivel minimo, ponto de nascer, ponto de saida e NPC da porta de TODAS as caves, na mesma coordenada que o bot usa. Serve para validar `conhecimento/cenas.json`, confirmar o "ponto certo" da porta (`ExitPos` = onde o personagem reaparece depois de sair, util como ancora de retorno ao bot) e para evitar tentar caves de nivel acima do personagem (nivel de entrada vem do pacote, e o servidor confere de novo). Risco: `ReqLev` e do pacote; o servidor pode ter outro valor.

## 6. Cenas, areas, renascer e mapa-mundi

### 6.1 `areas.tsv` (367 sub-areas, 36 cenas) e `reborn.tsv` (185) [OBS]
`area_<cena>.csv`: `ID, Name, Music, Logo, Area (retangulos "x1 y1 x2 y2;"), ZoneId`. Os nomes batem com o que o jogo mostra (`uiAreaGetCurrentAreaInfo`): HH = `Happiness Hall Dungeon` (14,4,257,231), `Visitor Room` (248,82,364,276), `Cella` (364,117,434,205), `Hovel` (364,204,434,236), `Main Hall` (432,82,511,190 + 504,73,570,147), `Subway` (439,188,530,245 + 525,151,600,227). CWC: `The End of Chill Wind Cave`, `Butcher Hell`, `Dream Paradise`, `Five Elements Palace`. BC tem uma area unica no `area_fb005` (`Vast Mountain Bewitcher Cave`).
`reborn_<cena>.csv`: areas de renascer + `pos` = ponto de renascer `x y z` (HH `55 31 0`; CWC `210 50 13`, `338 633 13`, `371 663 0`, `414 645 2`, `350 590 10`, `414 600 6`; BC `433 52 12`) e o tipo de renascimento de NPC.
UTILIDADE PARA O BOT: a sub-area pela POSICAO resolve o problema de o nome do lugar na memoria ficar preso (REGRAS-DO-JOGO). Em vez de ler o nome, o bot pode classificar `(x,y)` num retangulo de `areas.tsv`. Risco: os retangulos estao na grade do jogo; sobreposicao entre retangulos e possivel (HH: Dungeon e Visitor Room se tocam).

### 6.2 `zonas.tsv` (64 zonas do mapa-mundi) [OBS]
`map_zone.csv`: `retangulo_mundo` (coordenada do jogo) -> `retangulo_mapa` (pixel do mapa-mundi), escala 512x512 e imagem de fundo. Ex.: Stone City = x 47..466, y -369..-740 (o bot usa "Stone City: Y <= -490 e X <= 500", compativel), Black Wind Camp x -548..-153, y -316..-610.
UTILIDADE PARA O BOT: nome da zona pela posicao, sem depender do nome do lugar na memoria (que fica preso apos teleporte).

### 6.3 Arquivos de cena (`maps\<cena>\`) [OBS / INF]
- **`<cena>.xml` (`boundless`)**: indice de blocos. `w`,`h` = tamanho em blocos, `blwidth` (=40.0), `bltile` (=128), `blrate`, `cnt`, `centerx/centery`, e uma linha `block file="<cena>_SXXYYY" id x y`. HH: 3x1 blocos (768x256 celulas). [OBS]
- **`.blb` colisao**: `C3 DF 0A 00` + versao u16 (0x507, ha 0x506/0x505) + 6 bytes + u32 tamanho zlib + u32 tamanho final, depois zlib de PackBits que expande a 256x256 (0 andavel, 1 parede). 490 arquivos; ~471 sao da versao 0x507.
- **Nome do bloco: `<cena>_SXXTYY.blb`, com sinal nos DOIS eixos** (`S`/`T` = 1 significa negativo). `fb005_000101` e o bloco y = -1, nao y = 101. [OBS]
  Prova (`scripts/pacote_valida.py`, com e sem `--sem-sinal-y`):

  | cena | pontos | em bloco e andavel, y com sinal | como o bot le hoje |
  |---|---|---|---|
  | world (nos do `path.dat` main) | 1.866 | 1.866 (100%) | so 455 caem em bloco |
  | fb005 (BC) | 292 | 292 (100%) | so 164 caem em bloco; grade 512x26368 |
  | fb004 | 130 | 129 (99%) | so 54 caem em bloco |
  | fb001 | 166 | 124 de 124 em bloco (42 fora) | nenhum cai em bloco |
  | fb002, sfb010 | 114, 112 | 100% | 100% (y so positivo) |

  Cenas com bloco de y negativo (21 de 48): world, sfb039, w_xsc, scz003/004/005, sfb08, spve001, w_ghs, sbha, sfb016, sfb019, sfb055, fb005, fb001, fb004, sd002, sfb077, fb003, sfb0062, sfb020.
  UTILIDADE PARA O BOT: em `blazesbot/core/grade_andavel.py`, `montar`, o y passa a ser `int(s[4:6]) * (-1 if s[3] == "1" else 1)`. Sem isso nao existe grade certa para a BC nem para Stone City, e o erro e calado (a grade e gerada). Hoje nao quebra porque `cenas.json` so usa world2/world4.
- **`.blc`**: `C3 DF 1A 00` + versao + `0x221` + 2 floats (`1763.8`, `-825.0` na HH) + zlib de PackBits. 185 MB no total, 490 arquivos (um por `.blb`). Camada de 256x256 de valores 0..254, mais lisa que a colisao, que sobrepoe a parede (pares `blb=1` com `blc` 239..254 dominam) [INF: altura/profundidade do terreno ou camada de iluminacao]. Semantica exata [DESC]. Nao e necessaria para andar.
- **`.snw`**: assinatura `C3 DF 2D 00` + `01 01 B4 00`, cabecalho com o nome da cena e depois a cena completa: nome, ceu (`sky\...bmp`), lista de texturas de terreno (`terrain\*.bmp`), agua (`water\...`), nomes dos blocos e a LISTA DE OBJETOS colocados (`fb002\sfb002_qiang001` = paredes, `zhuzi` = pilares, `tizi` = escada, `deng` = lampada, `dx` = ...). Nao traz NPC, spawn nem portal: o que a cena tem de "logico" vem de `area/reborn/npc.csv/npclocation`. [OBS] (varredura de strings em fb002 e sfb019.)
- `weather.xml`: grupos de clima com retangulo (`area left/top/right/bottom` em unidade de mundo grande, ex. 5088..11250; NAO na grade de celulas) e cor de neblina/sol. `bookmark.xml`, `plant.xml`, `bls_objects.xml`, `sn_perf_stat.*`, `block_leak.txt`, `memory_leak.txt`: do editor; sem valor.
- **Minimapa:** `scene\texture\minimap\<cena>\<cena>_<bloco>_<k>.dds` (1.809 arquivos). Nos 12 da HH: DDS 256x256 DXT5 sem mipmap, quatro por bloco de colisao (`k` = 0..3). [OBS] Que `k` seja um quadrante de 128x128 celulas e [INF]. Mais `minimapmask.dds`. Os 112 `.bmp` em `scene\texture\minimap` tem prefixo `424D` (BMP). Uso no jogo: o clique no minimapa e a tela de `uiMiniMap`.

### 6.4 Teleportes e voos (`teleportes.tsv`, `voos.tsv`) [OBS]
`traffic_station.csv` (230 estacoes: cena, x, y) + `traffic_line.csv` (270 linhas: de, para, preco, nivel minimo/maximo, exige grupo). `bus_path.csv` + `bus_dots.csv` = 24 voos com preco, nivel e a rota ponto a ponto (ignora paredes).
Confere com o `REGRAS-DO-JOGO`: Stone City e a estacao 32 em (177,-517) (Transport Fay em (178,-517)); Stone City -> Ghost Din Woods custa 700, nivel 48, chega em (1372,-418); Stone City -> West Suburb custa 500, nivel 20, chega em (-256,-485). Os "Need 7" e "Need 5" da tela sao esses precos divididos por 100. [INF]
UTILIDADE PARA O BOT: ponto de chegada exato de cada teleporte (da para conferir pela posicao que o salto aconteceu) e custo/nivel antes de tentar. Os nomes de destino tambem servem para achar o link certo na lista da Fay.

## 7. `path.dat`: grafo de caminho do jogo (NOVO, decifrado) [OBS]

Arquivos (tipo 1, crus): `local\common\table\{main,world2,world3,world4,sfb054,sfb055,sfb077}\path.dat` e `maps\sfb055\paths.dat` (outro formato, 632 B, assinatura `path` 02 00 01 00; [DESC]).

**Layout verificado nos 7 `path.dat` (o fim do arquivo bate exatamente com o calculo):**
```
u24 BE tamanho(=13) "EvPathNodeSet"
u32 versao (=2)   u32 DIM   u32 NOS
NOS x { u32 id,  i32 x,  i32 y,  u32 tipo,  u32 n,  n x u32 vizinho }
DIM x DIM x u16 : matriz de PROXIMO NO (0xFFFF = sem rota / a propria origem)
```
`DIM` = maior id (ids tem lacunas), `NOS` = quantidade real. Total = cabecalho + nos + `DIM*DIM*2`. [OBS: main 2.646/1.866; world2 2.492/1.448; world3 339/191; world4 1.535/1.136; sfb054 451/365; sfb055 132/103; sfb077 12/12.]
- Grafo simetrico em 100% das arestas (3.982 em `main`); nenhum vizinho inexistente. [OBS]
- Matriz: `M[origem][destino]` com ids de base 1 devolve o proximo no do caminho minimo; em todos os pares testados (3.540 por arquivo, 132 em sfb077) o valor e vizinho real da origem (sfb055/world2/world3/sfb077: 100%; `main`: 3.192/3.540, o resto e destino em componente desconexa = 0xFFFF). [OBS] E uma tabela de Floyd-Warshall pre-calculada: seguir `M` de no em no reconstroi a rota sem A*.
- **Coordenadas = as do bot (mundo/continente):** os nos de `main` ficam colados nos pontos que o bot ja conhece: Transport Fay (178,-517) -> no 2373 em (179,-520); vendedor (158,-494) -> no em (150,-500); saida da HH (-342,-288) -> no em (-347,-294); Skull Herald porta BC (1395,-635) -> no em (1396,-633); Skull Herald saida BC (81,-398) -> no em (84,-398); Elite Ghost Captain (-172,-208) -> no (-169,-208). Distancia 2..10 unidades. [OBS]
- `tipo` do no: varia de 1 a 105 em `main`; alto (85) em Ghost Din Woods, 14 em Stone City, 20 na regiao da HH. [INF: id da regiao/zona do no.]
- Nao ha `path.dat` das cavernas (so de mundo e 3 cenas especiais); dentro de cave o auto-caminho nao funciona (REGRAS-DO-JOGO) e coerente com isso. [INF]
- Os 1.866 nos de `main` caem 100% em celula andavel da grade `world` (com o y com sinal, secao 6.3): o grafo e a grade estao no mesmo sistema de coordenadas. [OBS]
- Script: `scripts/pacote_path.py <entrada> --dump saida.tsv`. TSV de nos em `dados/pacote/path/`.

UTILIDADE PARA O BOT: e o grafo de rotas do jogo, com a tabela de proximo passo pronta. Da uma rota por estradas/nos entre qualquer par de pontos do mundo (inclusive "como chegar de Stone City ao Skull Herald") sem A* sobre a grade, e serve de lista de waypoints (a REGRAS pede waypoints pelo minimapa). Risco: sao nos de estrada/ponte; nao substituem a grade de colisao fina, e entre dois nos o caminho pode exigir desvio local. Antes de usar, comparar a rota com uma travessia medida (regra do bot: medir).

## 8. Tabelas binarias `.dat`, UI e outros formatos

- `item/skill/effect/task/npc/model/npc_rebirth.dat` (tipo 1): ja decifrados nas frentes `dat*`; aqui so listados (assinatura `u24 BE tam` + nome da classe: `CGameResTableItem` etc., `CNpcRebirthTable`).
- **`ui\frm_*.dat` (167) e `local\euramerican\ui\*.dat` (3):** layouts de tela. Comecam por um float 1.0 (`00 00 80 3F`) e o resto parece CIFRADO (entropia alta, sem strings), mesma sequencia de 16 bytes em todos os arquivos. [DESC] Nao decifrado. O jogo as le em memoria; o bot nao precisa do formato (as funcoes Lua `ui*` e o `ClientGate` ja cobrem).
- **`.eva`:** `u24 BE 8` "EV_Actor" + `ff ff ff ff 01` + blocos; (animacao/efeito/modelo de ator). **`.evs`:** "EV_SkelSkin". **`.evm`:** "EV_MaterialLib" com blocos "EV_MtlStandard" (nome do material, cores, texturas). [OBS cabecalhos] Corpo nao decifrado e sem valor para o bot.
- `.dds` (DDS padrao), `.tga` (RLE=0, 32 bits), `.bmp` (BM), `.wav` (RIFF), `.ogg` (OggS): formatos padrao. `scene\texture\water\caustic.ifl`: texto com a lista de quadros de agua.
- `misc\default_key_setting.dat`: texto das teclas (`$msg_shortcut1...`), `misc\virtual_key.dat`: tabela `LBUTTON 0x01 ...` de teclas virtuais.
- `local\common\talk\npc_talk_<id>.xml` (1.009): dialogos de NPC com `hlink="String:<Funcao>:<param>"` (`NpcDialog`, `RequestIntoEctype`, `RequestLeaveEctype`). `local\common\help\*.xml` (94): ajuda.
- `local\*.ini` (7+2): `client_user.ini`, `client_user_common.ini`, `game_special.ini` (semaforo `ExeSemaphoreName`), `rank.ini`, `dead_punish.ini` (`Exp = 1`, `Nimbus = 1` etc.). Ja citados em `inventario.md`.

## 9. Verificacoes que fiz (para o proximo ler com confianca)

1. 34.356 entradas abrem sem erro (so cabeca de 64 B decifrada para o indice; 2.207 textuais inteiros). Tamanho aberto = `final` da tabela em todos os textuais (`estado ok` em `indice_bruto.tsv`).
2. Parse Lua: 489 de 489 chegam ao ultimo byte do arquivo; strings plausiveis (`NpcLocation`, `GetCurrentNpcLocation`, `RenderLoad`).
3. `npclocation_fb002` x `mapa_hh.py`: 3 de 4 bosses a menos de 2,3 unidades. `ectype.csv` x REGRAS-DO-JOGO: ExitPos da HH e BC, link `?id=` da BC (8) e HH (3), nivel das caves.
4. `path.dat`: tamanho do arquivo = `cabecalho + nos + DIM^2*2` nos 7 arquivos; simetria 100%; nos colados em NPCs conhecidos.

## 10. Pendencias (todas ao vivo ou fora do escopo estatico)

- Provar ao vivo que o spawn de `npclocation_fb002`/`npc.csv` bate com a entidade real (boss 2 "Dupla" diverge ~15 unidades).
- Corrigir `grade_andavel.py` (sinal do y, blocos tipo 1, TEA pequeno) e conferir ao vivo a grade da BC. A correcao fica para a sessao principal.
- `fb001`: 42 dos 166 pontos caem fora dos blocos existentes; nao investigado.
- Decifrar a cifra dos `ui\*.dat`, o `.blc` e o `paths.dat` de cena; e o corpo dos `.eva`/`.evs`.
- Os `.lua` de config de jogo (`battle.lua`, `anti_robot.lua`, `concentrate.lua`, `run.lua`...) so foram listados por constantes/funcoes. Ler os valores (`Ectype_MinRiderLevel`, `AskInterval`, `AnswerTimeLimit`) exige a avaliacao de cada funcao.
- O AI de chefe do CWC e das outras instancias foi desmontado mas nao interpretado; falta mapear `CAI_<id>` para o NPC e transformar em regra de combate.
- Auditar os CSV minusculos em `dados/tabelas/csv/` (secao 1) e trocar pelos de `dados/pacote/arquivos/local/`.
- `EvPathNodeSet.tipo`: cruzar com `map_region.csv` (esta vazia na versao do servidor) e `traffic_*.csv` para fechar o significado.
