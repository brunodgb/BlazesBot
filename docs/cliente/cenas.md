# Frente CENAS: mundo, cavernas, portais, chefes (client.exe ver.6403)

Data: 21/12/2026. Trabalho 100% estático (pacote `data.evp` aberto só para leitura; nenhum processo lido). Prefixo `cenas`.
Legenda: **OBSERVADO** = visto em dado/código. **INFERIDO** = deduzido, com a prova indicada. **DESCONHECIDO** = não achado nos arquivos.
Linhas `UTILIDADE PARA O BOT:` dizem o que poderia melhorar ou arriscar; nada foi implementado.

Scripts (todos em `scripts/`, prefixo `cenas_`): `cenas_evp.py` (leitor do data.evp sem numpy), `cenas_lua.py` (bytecode Lua do servidor),
`cenas_01_cenas.py` … `cenas_17_bosses.py`. Saídas em `dados/cenas/` (lista na seção 11).

## 0. Resumo executivo

1. **O pacote do cliente traz a lista de spawn de mobs da BC e da CWC, mas NÃO a da HH.** BC: 290 NPCs colocados com x,y (`local/euramerican/table/yaorendongfu/yaorendongfu/npc.csv`).
   CWC: 110 (`common/table/yinfengdong/yinfengdong/npc.csv`). HH: o arquivo da pasta existe e está vazio (só o cabeçalho). OBSERVADO.
2. **O pacote também traz o script de IA do servidor** (bytecode Lua 5.0, assinatura `1B 'wps'`), 88 arquivos. Decodifiquei: para a CWC mostra a mecânica
   dos 5 guardiões e do último chefe; para a HH só 1 classe (Purple Moon morre e cria o NPC 5470); para a BC não há script. OBSERVADO.
3. **Os números que o `docs/REGRAS-DO-JOGO.md` mede ao vivo batem com o pacote**: porta da HH (-343,-287), porta da BC (1396,-635), CWC: Tang (423,392), Green Robe Master (377,623),
   ponto de nascimento da HH (55,33), saída do Skull Herald na BC (83,-397), cena 3/8/18. Isso valida o método (seção 9).
4. **Achado de código do bot (INFERIDO por leitura, não rodei o bot):** `core/grade_andavel.montar` lê o sufixo do `.blb` como `y = int(s[3:6])`, mas o sufixo é `[sinal x][x 2 dígitos][sinal y][y 2 dígitos]`.
   Cena com bloco de y negativo (BC `fb005`: blocos `000101`, `000102`) sairia com a grade deformada. Confirmei a convenção em **452/452 blocos** do pacote (170 com y negativo). Seção 3.2.
5. **`PatrolPath` do `npc_rebirth` está em unidades do mundo × 20.** Prova: 173 de 199 patrulhas com posição colocada começam a ≤ 12 u dela com escala 20; com escala 1 ou 100, 0 de 199. Seção 6.3.
6. **`RequestIntoEctype:...?id=N` usa o id da CENA (scenes.csv), não o id do ectype.** HH `id=3`, BC `id=8`, CWC `id=18` (do `npc_talk_<NPC>.xml`). É por isso que o bot diz "cave 18". OBSERVADO.
7. **Cada cena tem ponto de renascimento próprio, e a CWC tem 6** (um por sala). Seção 5.

## 1. O que é uma "cena" no cliente

`local/common/table/scenes.csv` (cabeçalho de 1 linha, aspas em tudo, linhas terminadas em `\r` sozinho: abrir com `newline=''`). 45 cenas. Colunas
(OBSERVADO pelo cabeçalho; o rótulo `MiniMap` está deslocado, na prática é o `.xml` de blocos):

| coluna | conteúdo | exemplo (HH, ID 3) |
|---|---|---|
| ID | id da cena (o mesmo que o `RequestIntoEctype ?id=` e `uiUserGetSceneResID()`) | 3 |
| Name | chave de texto | `Scenestable_ciyunsihuanxidian` |
| (4ª, sem nome) | nome chinês | 慈云寺 |
| GridSize | 300 em todas | 300 |
| Type | 1 mundo, 2 caverna/instância, 3 e 4 especiais (guilda, arena, dungeon). INFERIDO pelos valores | 2 |
| MiniMap | `maps/<pasta>/<arq>.xml` (descritor de blocos) | `maps/fb002/fb002.xml` |
| File | `maps/<pasta>/<arq>.snw` (cena de arte) | `maps/fb002/fb002.snw` |
| Monster | `table/npc_assign_<pasta>.csv` (não existe em CSV; só o `.lua` de editor) | |
| Directory | pasta de `npc.csv` (spawns) | `table/ciyunsihuanxidian/` |
| RegionTable | tabela de renascimento | `table/reborn_fb002.csv` |
| PKTable / AreaTable | áreas PK / áreas nomeadas | `table/area_fb002.csv` |
| NpcId | NPC porta de entrada da caverna (HH 278, BC 4484, CWC 5146) | 278 |

Tabela completa: `dados/cenas/cenas.csv` (45 linhas, com nome em inglês, pasta, ectype ligado, nascimento, saída).

`ectype.csv` (`local/common/table/ectype.csv`, 27 instâncias, cabeçalho de 3 linhas; chave `ID`) liga cena a regras de entrada:
`SceneResID` = ID da cena, `ReqLev`, `BornPos`, `ExitPos`, `ExitScene` (cena de volta), `ReqItem`, `Limit` (minutos "de espaço vazio", 5 em quase todas),
`MinChr`/`MaxChr` (0 e 5 em todas), `Event`, `EnterContidion` (expressão), `EnterError1..6`. Completo em `dados/cenas/ectypes.csv`.
Nenhuma das 3 cavernas-alvo tem condição de entrada além do nível. Só a Spider Catacomb (60) pede item (`GetItemCount(4178)>=1`) e a Seven Stars Stage tem mensagem de erro própria. OBSERVADO.

### As 27 instâncias (`ectype.csv` x `scenes.csv` x `npc_talk`)

Coluna "NPC porta" = quem tem o link `RequestIntoEctype ?id=<cena>` e onde está (cena:x,y). "npcs" = NPCs colocados que o pacote traz. `bbox` = caixa dos pontos andáveis (x_min,y_min,x_max,y_max).
**ectype_id ≠ cena**: o bot e o jogo usam a CENA.

| ectype | cena | nome | pasta | nível | nasce (x,y,z) | saída (cena) | NPC porta | npcs | bbox |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2 | Cloud Mountain Snake Cave | fb001 | 15 | 472,-208,0 | -166,-208,0 (1) | 165 Elite Ghost Captain @1:-172,-208 | 0 | 11,-256,511,255 |
| **2** | **3** | **Black Wind Camp Happiness Hall (HH)** | fb002 | **25** | 55,33,0 | -343,-289,0 (1) | 278 Elite Axe Monk Soldier @1:-343,-287 | **0** | 28,24,767,255 |
| 3 | 5 | Tiger Mountain Rattan Cave | fb004 | 15 | 43,-447,4 | -206,-824,4 (1) | 404 Ancient Rattan @1:-211,-825 | 0 | 19,-484,233,239 |
| 4 | 6 | Lotus Cave | sxfb001 | 10 | 53,36,0 | 396,1147,0 (1) | 3130 Monk Prentice @1:397,1151 | 123 | 22,16,233,477 |
| 5 | 4 | Whorl Mountain Fantasy Palace | fb003 | 40 | 105,-191,0 | -1206,-1994,0 (1) | 4335 Skull Herald (sem pos. no pacote) | 246 | -238,-211,511,511 |
| 6 | 7 | Tide Cave | sxfb002 | 20 | 128,38,0 | 390,1154,0 (1) | 3324 Fairy Prentice @1:391,1154 | 150 | 14,18,255,511 |
| **7** | **8** | **Vast Mountain Bewitcher Cave (BC)** | fb005 | **45** | 423,53,0 | 1395,-630,0 (1) | 4484 (texto "Altar Stone", nome no .dat "Skull Herald") @1:1396,-635 | **290** | 16,-442,511,255 |
| 8 | 10 | Laurel Mountain Laurel Wonderland | sfb007 | 35 | 92,46,0 | -353,-902,0 (1) | 4670 Scrapped Machine Man @1:-349,-904 | 176 | 23,25,447,487 |
| 10 | 13 | Seven Stars Stage | sfb006 | 55 | 150,60,0 | 2710,-451,4 (1) | 4777 Seven Stars Stage Child @1:2711,-453 | 241 | -1280,0,255,767 |
| 11 | 15 | Spider Catacomb | sfb08 | 60 | 1507,-1480,0 | 2401,-413,0 (1) | 4848 Spider Catacomb Child @1:2402,-412 | 182 | 256,-1536,1791,-1 |
| 12 | 16 | Simen Mountain Silver Fox Cave | sfb09 | 61 | 410,532,0 | 1511,1751,0 (17) | 4938 Sir Moon Dragon @17:1512,1756 | 169 | 256,512,511,1023 |
| **13** | **18** | **Barbarian Mountain Chill Wind Cave (CWC)** | sfb010 | **65** | 208,53,0 | 1655,1008,0 (17) | 5146 Sir Iron Palm @17:1655,1014 (do `common/.../world2/baimanshan/npc.csv`) | **110** | 38,25,511,700 |
| 14 | 19 | Bamboo Valley | sfb011 | 10 | 672,29,0 | 398,181,0 (1) | 41 White Cloud Master @1:397,185 | 59 | 512,0,767,255 |
| 15 | 20 | Ease Cloud Cave | sfb012 | 25 | 684,528,0 | -812,-45,0 (1) | 5543 Hollow Swordsman @1:-809,-42 | 85 | 512,512,767,767 |
| 16 | 22 | Murk Woods | sfb013 | 30 | 565,1345,1 | -1501,-136,4 (1) | 5676 Teleport Priest @1:-1506,-137 | 108 | 256,1280,1023,1791 |
| 17 | 23 | Dark Stone Area | sfb014 | 35 | -550,1994,1 | -1762,226,10 (1) | 5694 Ghost Flame @1:-1762,226 | 103 | -768,1536,-513,2047 |
| 19 | 34 | Peacock River Sorrow Cave | sfb015 | 70 | -96,635,0 | 1428,800,8 (17) | 8066 (sem pos.) | 151 | -1792,512,-1,2303 |
| 20 | 26 | (sem texto) sfb020 | sfb020 | 15 | 820,-1506,2 | -166,-208,0 (1) | 2876/6066 | 95 | 768,-1536,1023,-1281 |
| 21 | 30 | Pirate Lair | sfb016 | 71 | 715,-1463,0 | 319,1430,0 (17) | 6511 Olive Stone | 225 | 512,-1536,1023,-1025 |
| 22 | 44 | West Palace Organization | sfb019 | 75 | 717,-162,0 | -275,2212,4 (56) | 8848 | 188 | 512,-512,1023,511 |
| 23/24 | 73/74 | Peak of Meteorolite Mountain / Saturn Palace | sfb043a/b | 82/83 | 4488,1333,0 / 5970,453,0 | -150,2858,0 (56) | 1927 @56:-150,2858 | 109/45 | |
| 25 | 75 | (sem texto) Dark Cave | sfb0062 | 83 | -678,577,0 | 370,3006,0 (56) | 31001 @56:351,3012 | 0 | |
| 26 | 45 | Purple Cloud Palace | sfb039 | 84 | 351,-61,14 | -720,685,8 (17) | 1742 | 370 | 4 sub-cenas `01..04`, grade não montada |
| 27 | 33 | Devil Realm | sfb056 | 86 | 468,346,11 | 509,519,9 (32) | 11096 @32:508,520 | 95 | 97,23,1535,2503 |

Outras instâncias do `ectype.csv` sem spawn no pacote: 9 (Sorrow Temple, dungeon `protect.lua`), 18 (Guild Demesne). Cena 12 (`sd002`, "Jade Scarp") e 14 (`s3c01`, Group Arena) são dungeons de `dungeon.csv` (scripts `script/dungeon/husong.lua`, `3c.lua`).

Mensagens de fim de caverna (`message.csv`, `msg_media_killboss*`): "defeated the last BOSS <nome> in <caverna>!" para Snake (Soul of Snake Demon), Rattan (Evil Tao Beard), **HH (Buddhist Monk Purple Moon)**, Laurel (Poison Dragon General),
Fantasy Palace (Evil Blade), **BC (Blaze Skull Marshal)**, Seven Stars (Golden Star Tao Guo), Spider (Super Battle Spider), Silver Fox (Hong's Wife), **CWC (Reviviscent Green Robe Master)**, Purple Cloud (5 chefes), Peacock (5 chefes, último Tan Wu Chen). OBSERVADO.
UTILIDADE PARA O BOT: o servidor transmite essa frase (`BroadcastMedia(...,3)` no `OnDead` da classe 5169 da CWC, OBSERVADO na IA). É um sinal de "chefe final morreu" independente da memória, mas ainda não provado que chega ao cliente do grupo; testar ao vivo antes de usar.

## 2. Formato dos arquivos de cena (o que cada um é)

| arquivo | formato | uso |
|---|---|---|
| `maps/<p>/<p>.xml` | XML gb2312: `<boundless blwidth="40" centerx centery w h ...>` + `<block file id x y/>` | descreve a grade de blocos de 256x256 u. `w`,`h` = nº de blocos; `centerx/centery` (hex, com sinal 32 bits) = bloco da origem (0,0) |
| `maps/<p>/<arq>_<sufixo>.blb` | magic `0x0ADFC3`, zlib + PackBits, 256x256 bytes (0 andável, 1 parede) | colisão. 1 célula = 1 u, sem inverter y. Formato já em `docs/decisoes/hh.md` |
| `maps/<p>/<arq>_<sufixo>.blc` | 100 KB a 1 MB | **DESCONHECIDO** (provável malha/altura do terreno; não decodifiquei) |
| `maps/<p>/<p>.snw` | binário: cabeçalho (nome da cena, céu), lista de texturas de terreno, nomes de objetos `.eva` e transformações | cena de ARTE (terreno, árvores, prédios, água, céu). Só strings: não achei spawn, portal ou gatilho aqui. INFERIDO |
| `scene/texture/minimap/<p>/<bloco>_<0..3>.dds` | DXT5, 256x256 px cada | minimapa: 4 tiles por bloco, ordem linha a linha (0 TL, 1 TR, 2 BL, 3 BR), 512x512 px por bloco = 2 px por unidade. Montei PNG das 3 cavernas |
| `local/common/table/area_<p>.csv` | cabeçalho de 3 linhas; `Area` = retângulos `x1 y1 x2 y2;` | regiões nomeadas (nome na barra do jogo / `uiAreaGetCurrentAreaInfo`) |
| `local/common/table/reborn_<p>.csv` | idem; `area` = retângulos, `pos` = `x y dir;` | renascimento: cada região tem o seu ponto de revive |
| `local/common/table/<dir>/npc.csv` e `local/euramerican/table/<dir>/npc.csv` | `typeid,posx,posy,dir` | spawn de mobs/NPC por cena (união dos dois, seção 6.1) |
| `local/common/talk/npc_talk_<id>.xml` | XML de diálogo com `hlink="String:RequestIntoEctype:<texto>?id=<cena>"` | portas das cavernas. Verbos presentes: `NpcDialog` 105, `RequestLeaveEctype` 52, `RequestIntoEctype` 36 |
| `local/server/{common,euramerican}/table/<dir>/**/ai/*.lua` | **bytecode Lua 5.0** com assinatura `1B 77 70 73` ("wps"), versão `0x10` | IA do servidor por classe `CAI_<npcId>`; decodificado (seção 7) |
| `traffic_station.csv` / `traffic_line.csv` | cabeçalho de 3 linhas | 230 estações de teleporte e 270 linhas com tarifa e nível |

Dimensões das 3 cavernas-alvo (xml `w`x`h` blocos, origem `centerx,centery`; extremos = blocos x 256; OBSERVADO):

| caverna | pasta | blocos | origem (bloco) | x | y | células andáveis | caixa andável |
|---|---|---|---|---|---|---|---|
| HH | fb002 | 3x1 | (0,0) | 0..767 | 0..255 | 41.980 de 196.608 | (28,24)-(767,255) |
| BC | fb005 | 2x3 (5 blocos usados) | (0,2) | 0..511 | -512..255 | 82.833 de 393.216 | (16,-442)-(511,255) |
| CWC | sfb010 | 2x3 (5 blocos) | (0,0) | 0..511 | 0..767 | 49.292 de 393.216 | (38,25)-(511,700) |

PNG de colisão em `dados/cenas/grades/<pasta>.pgm` (branco = andável, cinza = parede) e minimapa em `dados/cenas/minimapas/<pasta>_completo.png` com marcas (chefes magenta, nascimento verde, renascimento ciano).
UTILIDADE PARA O BOT: nenhum arquivo traz portal dentro da cena (nem `.snw`, nem `.xml`); a entrada e a saída são só por NPC (diálogo) e a cena de retorno vem do `ectype.csv` (`ExitScene`, `ExitPos`).

### 2.1 Validação da grade contra posições conhecidas (OBSERVADO, `mapas_validacao.csv`)

Fração dos pontos que caem em célula andável (tolerância 0 / vizinha 1):

| tipo de ponto | cena | andável |
|---|---|---|
| NPCs colocados | BC (290) | 290/290 |
| NPCs colocados | CWC (110) | 110/110 |
| chefes | BC (10), CWC (14), HH (3 do REGRAS) | 10/10, 14/14, 3/3 |
| nascimento (`BornPos`) | HH, BC, CWC | 3/3 |
| renascimento | HH, BC, CWC (1+1+6) | 8/8 |
Também 100% nas cenas 4, 6, 7, 10, 13, 15, 16, 19 a 23, 26, 33, 34, 44, 73 a 75. Exceção: cena 45 (4 sub-cenas em pastas separadas, não montei). `world2` (5680/6984) e `world4` (2082/2109) exigem o xml da cena grande e não são alvo aqui.

## 3. Mapa de cena: o achado do sufixo do `.blb`

### 3.1 Convenção
Sufixo `XYYZZZ` do `.blb` = `[sinal x][x, 2 dígitos][sinal y][y, 2 dígitos]` + 1 dígito sempre `0` do 6º caractere. O bloco do xml `(x,y)` está em `(x - centerx, y - centery)` em blocos. **452 de 452 blocos** de todas as cenas
casam (`cenas_13_nomebloco.py`); 170 deles têm y negativo. Exemplo BC: `000102` = (0,-2), `000101` = (0,-1), `001101` = (1,-1), `000000` = (0,0), `001000` = (1,0).

### 3.2 O bot (INFERIDO, só leitura de código)
`blazesbot/core/grade_andavel.py:109-111`: `blocos[(int(s[1:3]) * (-1 if s[0] == "1" else 1), int(s[3:6]))]` trata o sinal só do x. Para `000101`, `s[3:6]` = `101` vira y = 101 em vez de -1.
As grades hoje gravadas (`world2`, `world4`) não têm bloco de y negativo (extremos y ≥ 256 e ≥ 1536 pelo xml), então não foram afetadas e a validação delas passou. A BC (y de -512 a 255) seria a primeira com o defeito.
UTILIDADE PARA O BOT: antes de gerar a grade de BC/CWC/HH, usar `centerx/centery` do `.xml` em vez do nome do arquivo (ou decodificar o sinal do y). A grade correta das 3 cavernas já está em `dados/cenas/grades/*.pgm` e nas funções de `scripts/cenas_05_mapas.py` (`montar`).
A HH (fb002) e a CWC (sfb010) têm y ≥ 0 e não são afetadas.

## 4. Áreas nomeadas (`area_*.csv`, 409 áreas; `dados/cenas/areas.csv`)

Retângulos `x1 y1 x2 y2` em coordenadas do jogo. As três cavernas (nomes do inglês do jogo):

**HH (cena 3, `area_fb002`)** — 6 áreas: 1 Happiness Hall Dungeon `14 4 257 231`; 2 Visitor Room `248 82 364 276`; 3 Cella `364 117 434 205`; 4 Hovel `364 204 434 236`; 5 Main Hall `432 82 511 190; 504 73 570 147`; 6 Subway `439 188 530 245; 525 151 600 227`.
Cruzamento com as posições de chefe do REGRAS (usuário): Fa-Yuan (273,138) cai na Visitor Room; Dupla (410,135) na Cella; Purple (527,108) na Main Hall; Green Robmaster (551,192) na Subway. INFERIDO (mesmo sistema de coordenadas; as 4 caem dentro de retângulos distintos).

**BC (cena 8, `area_fb005`)** — 7 áreas: Centipede Zone `319 89 512 255`; Man-eater Tribe `0 96 125 256`; Bloodsucker Zone (3 retângulos entre x 0..210, y -246..10); Skull Tomb `333 -256 512 8`; Secret Altar `172 -8 277 102`;
Bewitcher Cave (5 retângulos, o miolo); Secret Cemetery `1 -511 256 -252`. NPCs colocados por área: Bewitcher Cave 56, Secret Altar 43, Bloodsucker 40, Centipede 38, Skull Tomb 38, Cemetery 38, Man-eater 37.

**CWC (cena 18, `area_sfb010`)** — 4 áreas: The End of Chill Wind Cave `-1 -1 257 257`; Butcher Hell `0 255 257 513`; Dream Paradise `255 255 513 513`; Five Elements Palace `255 511 513 769`.
NPCs colocados: Butcher Hell 45, Dream Paradise 27, The End 21, Five Elements 17. Ordem do REGRAS: The End → Butcher Hell → Dream Paradise → Five Elements Palace, e as caixas de x/y acompanham (y crescente).
UTILIDADE PARA O BOT: o nome da área vem de `uiAreaGetCurrentAreaInfo()` (REGRAS) e esta tabela dá o retângulo: dá para saber "em que sala estou" pela posição, sem depender do nome do mapa na memória, que fica preso.

## 5. Renascimento (`reborn_*.csv`, 181 linhas; `dados/cenas/renascimento.csv`)

Formato: cada linha tem retângulos e o ponto `x y dir` onde quem morre naquela região renasce. OBSERVADO.
- **HH:** 1 região (todo o mapa), revive em **(55,31)**, dir 0. Nascimento do ectype (55,33).
- **BC:** 1 região (5 retângulos), revive em **(433,52)**, dir 12. Nascimento (423,53).
- **CWC:** 6 pontos por sala, revive em: (210,50) The End; (338,633); (371,663); (414,645); (350,590); (414,600), dir mostrado na tabela. Mais 1 região de evento (`kr2013ny80`, sem ponto).
UTILIDADE PARA O BOT: a morte na CWC devolve o personagem à sala, não à porta (INFERIDO: o campo é de renascimento da cena; falta provar ao vivo com a caixa "revive at the closest birth place" do REGRAS linha 165).
Isso muda a decisão "correr de volta" de quem morreu no último chefe: o ponto (414,600) está a ~30 u do covil (377,623).

## 6. NPCs, chefes, respawn

### 6.1 Spawns que o pacote traz (`dados/cenas/npc_colocados.csv`, 24.178 linhas únicas)
Fonte: `table/<dir>/npc.csv` (`typeid,posx,posy,dir`). Eu **uno** `common` e `euramerican`, e não deixo o segundo sobrepor o primeiro: a porta da CWC (NPC 5146 em (1655,1014)) só existe no `common/world2/baimanshan` e a `ExitPos` do ectype 13 é (1655,1008), colada nela.
Se o `euramerican` sobrepusesse, a porta desapareceria. INFERIDO (o loader real do npc.csv não foi lido; pode ser o servidor que decide).
Por cena: HH 0; BC 290; CWC 110; BC e CWC são lidas em `euramerican` e `common` respectivamente.

### 6.2 BC: tipos, níveis e posições (OBSERVADO; mobs comuns têm ViewRange 200, ControlRange 10000, MoveRange 0, respawn `Circle` 86400)
| npc | nome | nível | HP | n | x | y |
|---|---|---|---|---|---|---|
| 4468 | Altar Guard | 49 | 10.516 | 33 | 189..319 | 9..70 |
| 4460 | Wing Centipede | 45 | 8.748 | 26 | 266..463 | 67..161 |
| 4469 | Gun Witch | 50 | 10.995 | 26 | 99..276 | -425..59 |
| 4464 | Bloodsucker | 48 | 10.052 | 23 | 24..80 | -172..-25 |
| 4461 | Evil Centipede | 45 | 8.748 | 22 | 229..495 | 115..212 |
| 4466 / 4467 | Fire Eye Skull / Sway Fire Elf | 48/49 | 10.052/10.516 | 21/21 | 193..437 / 393..468 | -131..-14 / -94..-18 |
| 4462 / 4463 / 4465 | Poleax Aborigine / Bow Aborigine / Poison Rattan | 46/46/47 | | 18/15/18 | 33..162 | -43..199 |
| 4470 | Cemetery Guard | 50 | 10.995 | 16 | 113..177 | -433..-380 |
| 4474..4477 | "Powerful ..." (Bow Aborigine, Bloodsucker, Fire Elf, Cemetery Guard) | 47..50 | | 9/9/6/9 | por zona | |
| 4471 | **Treasure Box** | 50 | 274.890 | 5 | (416,213), (74,227), (172,-220), (56,-402), (389,-149) | HP 274 mil, ViewRange 60, evento `OnDead` |
| 4483 | **Skull Herald** (NPC de saída, "Leave Bewitcher Cave") | 30 | 3.440 | 2 | **(430,53)** e **(83,-397)** | |
| 4485 / 4486 | Altar Stone | 30 | 3.440 | 1/1 | (217,45), (190,-406) | |

**Chefes da BC (título 1, elite ×48..120):** (todos `Circle` 86400, View 220, Control 800 (rainha 500), Move 100)
| npc | nome | nível | HP | posição | área | eventos |
|---|---|---|---|---|---|---|
| 4498 | Viper War Giant | 47 | 115.244 | (47,206) | Man-eater Tribe | |
| 4497 | Four-hand Yaksha Countess | 46 | 137.532 | (420,210) | Centipede Zone | OnCreate, OnLeaveBattle |
| 4500 | Blue Fire Whip Skeleton | 49 | 184.044 | (459,-208) | Skull Tomb | OnHpLower 1:10, OnDead |
| 4494 | **Bloodsucker Queen** | 49 | 315.504 | (146,-213) | Bloodsucker Zone | **OnHpLower 2:60**, OnLeaveBattle 1:30 |
| 4503 | **Blaze Skull Marshal (fase 1)** | **50** | 247.401 | (75,-405) | Secret Cemetery | **OnHpLower 1:10**, OnDead |
| 4502 | Blaze Skull Marshal (fase 2) | **51** | 344.688 | criado na troca (sem posição no pacote) | Secret Cemetery | OnDead, OnCreate |

Isso bate com o REGRAS ("Blaze Skull Marshal tem duas fases: fase 1 nível 50, fase 2 nível 51"): a fase 1 tem um gatilho `OnHpLower` (1:10) e existe um 2º NPC de nível 51. A criação da fase 2 e a posição dela **não estão no pacote** (a BC não tem script de IA). INFERIDO.
Como o chefe final é `4503`/`4502` o bot pode identificar por id, não por nome. O 4484 tem nome diferente em duas tabelas ("Altar Stone" no texto, "Skull Herald" no `.dat`): usar id.

### 6.3 CWC: tipos, chefes e patrulhas (`bosses_cavernas.csv`, `patrulhas.csv`)

| npc | nome | nível | HP | posição colocada | área | observação |
|---|---|---|---|---|---|---|
| 5167 | **Taoist Xindzi** | 67 | 1.297.134 | (92,155) | The End | `OnDead` cria o NPC 5182 (Floating Soul) em (93,158) dir 8 (o teleporte para a sala seguinte). Patrulha: nós brutos `1840,3040;1800,2840;1760,2500...` = (92,152) -> (90,142) -> (88,125)... |
| 5166 | **Fallen Libardo** | 68 | 1.603.802 | (126,427) | Butcher Hell | `IsBoss=1`; `OnDead` faz Disappear do **Happiness Gate 5451** (249,401) |
| 5168 | **Angel Warrior Tang** | 69 | 1.238.959 | (423,392) | Dream Paradise | `OnDead` faz Disappear do **Happiness Gate 5452** (391,467). Parado, bate com o REGRAS |
| 5169 | **Reviviscent Green Robe Master** (último) | 70 | 2.268.000 | (377,623) | Five Elements Palace | `OnCreate`: **ModifyAttackFlag(self, 0)** (nasce intocável); `OnDead`: `BroadcastMedia` "killboss70". View 100 |
| 5161 Metal / 5162 Wood / 5163 Water / 5164 Fire / 5165 Earth Guardian | guardiões | 70 | 11.340 cada | (336,572) / (312,637) / (364,693) / (436,663) / (432,584) | Five Elements | ver seção 7 |
| 5172..5176 | Soul of <Metal..Earth> Guardian (NPC de teleporte à sala) | 70 | 22.680 | (364,603) / (353,624) / (371,646) / (397,636) / (396,608) | | `OnInteractive`: `CreSetPositionById(jogador, x, y, 1)` |
| 5177..5181 e 5183 | Floating Soul (NPC de volta) | 66 | 20.136 | (354,590) (337,628) (369,662) (412,643) (410,598); 5183 em (141,290) | | idem |
| 5184..5188 | Heavy Armored Beast (5 mobs "boss") | 65 | 29.295 | (73,53) (147,31) (181,68) (174,46) (128,54) | The End | **`IsBoss=1`, `Circle` 300 (respawn 5 min)**, Underling `5189:2` (2 Evil Crossbowman), patrulha |
| 5158 -> 5159 -> 5160 | Butterfly Pupa -> Larva -> Seven Color Butterfly | 69 | | (314..421, 359..450) | Dream Paradise | cadeia: Pupa `OnHpLower` cria 5159 e some; 5159 `OnDead` cria 5160 |

Cruzamento com o REGRAS (usuário): Tang (423,392) = igual; Green Robe Master (377,620) = (377,623); Xindzi (84,102) = dentro da patrulha (92,152) a (88,125) e adiante; Libardo (135,436) ≈ (126,427); os 5 guardiões e as 5 almas batem com "Soul of <elemento> Guardian" e "Floating Soul". OBSERVADO.

**Escala da patrulha:** `PatrolPath` = `x,y,z,ordem;...` com x,y em unidade × 20. Teste (`cenas_16_patrulhas.py`): primeiro nó ≤ 12 u de uma posição colocada: escala 20 = 173/199; escala 1 = 0/199; escala 100 = 0/199. OBSERVADO. 508 mobs têm patrulha (`patrulhas.csv`).
Os valores `ViewRange`/`ControlRange`/`MoveRange` (200/10000/0 nos mobs, 220/800/100 nos chefes de BC, 250/1000 nos chefes da CWC) **podem estar na mesma escala**: se forem ×20, a visão do mob seria 10 u e o leash 40 a 50 u
(HIPÓTESE; não medida). DESCONHECIDO. Ao vivo: medir a que distância um mob comum começa a atacar.
UTILIDADE PARA O BOT: leash ControlRange 800 nos chefes versus 10000 nos mobs comuns: se for ×20, chefe solta o alvo a ~40 u e o mob comum nunca solta. Isso conversa com o "aggro é a regra" do REGRAS, mas precisa de medição.

### 6.4 HH
O pacote **não** traz spawn da HH. O que existe: a classe `CAI_264` (Buddhist Monk Purple Moon, nível 30, HP 19.656, `OnDead`): ao morrer cria o NPC **5470 Black Wind Guarder** (nível 70, HP 5.670, não anda) em **(531,113)**, dir 12.
Essa posição é a 4 u do Purple do REGRAS (527,108) e dentro da Main Hall. O `msg_media_killboss30` confirma "last BOSS Buddhist Monk Purple Moon in Happiness Hall". INFERIDO: id 264 = Purple.
Ids por nome (INFERIDO, sem coordenada no pacote): Fa-Yuan 263 (nível 27, HP 16.713) e 92 (nível 32), Green Robe Master 262 (29, 18.643), Purple Moon 264 (30, 19.656) e 39/9346. Os 4 chefes do REGRAS estão em `bosses_cavernas.csv` com fonte "posição do usuário".
HH lista mobs ViewRange 200 e ControlRange 2000 (chefes 263/262/264). Mobs comuns da HH: DESCONHECIDOS (servidor).
Porta de saída: NPC 417 Servant Child (`Leave Happiness Hall`, não aparece posição) e 279 Elite Axe Monk Soldier (a saída pela porta, em (-343,-287)).

### 6.5 Respawn (coluna `Circle` do `npc_rebirth`, em segundos; INFERIDO pelo nome e pelo uso)
- Chefes e mobs de caverna: 86400 (1 dia). Na prática não renascem dentro da run. A instância é nova a cada run.
- Heavy Armored Beast (CWC) 300 s; 5163... guardiões 86400; Skull Herald 0 (não renasce).
- `LifeCycle` (vida de invocado): 3600 no Soul of Purple Moon (5473), 15 no Skeleton Fighter (5193); 0 = permanente.
UTILIDADE PARA O BOT: para boss-rush o respawn do mapa é irrelevante dentro da cave (instância nova). Só conta o tempo de vida do invocado (ex.: Skeleton Fighter some em 15 s) e o respawn de 300 s dos 5 Heavy Armored Beast da CWC.

## 7. IA do servidor (bytecode Lua) — mecânica de chefe

### 7.1 Como li
Formato: `1B 77 70 73` + versão `0x10` + endian + tamanhos (int 4, size_t 4, instr 4, OP 6, A 8, B 9, C 9, número 8) + número de teste (`3.14159265358979e13`).
Função: fonte, linha, nups, nparams, vararg, maxstack, lineinfo, locvars, upvalues, **constantes tipadas (4 string, 3 double, 1 bool, 0 nil)**, protos, código. Instrução (Lua 5.0): `op` bits 0-5, `C` 6-14, `B` 15-23, `A` 24-31, `Bx` 6-23.
Cada arquivo = `CAI_<npcId> = class(CAIObject)` com handlers `OnCreate`, `OnDead`, `OnHpLower`, `OnEnterBattle`, `OnArrive`, `OnInteractive`, `OnSpecialState`, `OnUpdate`. Extraí as chamadas por execução linear simbólica
(INFERIDO: ignora desvios; as chamadas listadas existem, a ordem/condição pode não ser exata). 88 arquivos, 949 classes, 1.877 criações de NPC, `dados/cenas/ai/*.txt`, `ai_chamadas.csv`, `ai_spawns.csv`, `ai_classes.csv`.
Funções mais usadas: `CreateNpc` 1.151, `Say` 1.092, `GetNpcIdByTypeId` 956, `AddEffect` 573, `Disappear` 559, `SetTriggerUpdateEvent` 463, `CheckUseSkill` 374, `GotoState` 356, `CreateNpcInDungeonEx` 347, `CreateNpcRandom` 179, `ActivePatrol` 122, `ModifyAttackFlag` 93, `CreSetPositionById` 39.
Assinaturas observadas: `CreateNpc(dono, typeid, x, y, dir)`; `CreateNpcInDungeonEx(dono, typeid, dungeon, x, y, dir, nivel, ?, ?)`; `CreateNpcRandom(dono, typeid, n, raio)`; `CreateMyEnemy(dono, typeid, dist, n)`; `CreSetPositionById(jogador, x, y, 1)`; `CheckUseSkill(npc, skill, 0, 0)`.

### 7.2 CWC: o encontro dos 5 guardiões (OBSERVADO na IA)
- Cada guardião, ao morrer (`OnDead`), consulta os 4 outros (`GetNpcIdByTypeId` + `IsDead`). Quando os 5 estão mortos faz `ModifyAttackFlag(5169, 1)`: o Reviviscent Green Robe Master passa a poder ser atacado. Nasce com a flag 0 (`OnCreate` do 5169).
  Confere com o REGRAS ("o último chefe só perde vida depois que os 5 guardiões morrem").
- Habilidades do guardião (`OnHpLower`, uma por faixa 0/20/40/60/80% de vida, alternando duas skills; `OnEnterBattle` usa a 3ª). Nomes pelo `textos/skill.csv`:
  Metal 5161: 1268 Healing Spell (cura 3.000), 1265 Purple Shield (escudo 60 s, absorve 2.000), 1266 Thunder Faint (atordoa 3 s, ao entrar em combate).
  Wood 5162: 1272 Shadowy Walk (esquiva +50% por 15 s), 1271 Dragon Cry (atordoa até 5 alvos).
  Fire 5164: 1278 Sobering Spell (tira atordoamento/veneno), 1277 Earth Faint (atordoa 3 s em área).
  Earth 5165: 1282 Heart Lotus (lentidão 50% no alcance 200, vê invisível, 20 s), 1281 Buddha Quake (atordoa 5 s em área).
  Water 5163: sem habilidade no `OnHpLower`; só participa da checagem de morte.
- As 5 almas (`OnInteractive`) levam o jogador à sala (`CreSetPositionById` com coordenada fixa) e os 5 Floating Soul levam de volta. Exemplo: alma 5172 -> sala do Metal.
- Libardo e Tang: ao morrer eliminam os Happiness Gate (5451 em (249,401), 5452 em (391,467)): são barreiras entre as salas. Xindzi: cria o Floating Soul 5182 (portal) na sala dele.
UTILIDADE PARA O BOT: o gatilho "boss liberado" é `ModifyAttackFlag`, ou seja, algo do servidor visto como flag de ataque do NPC; a memória do NPC (`+0x...`, ainda não mapeado) poderia dizer "atacável". Até lá, o sinal do REGRAS (vida < 100%) é o que existe.
Os atordoamentos em área (1266/1271/1277/1281) vêm dos guardiões: o bot que não resiste a atordoamento perde tempo ali; o `Sobering Spell` do Fire guardião remove atordoamento do PRÓPRIO guardião (o alvo é ele).

### 7.3 HH e BC
HH: só a classe 264 (seção 6.4). BC: o pacote não traz script da BC, então a troca de fase do Blaze Skull Marshal (4503 -> 4502) e a criação do "Treasure Box" são inferidas só pelos eventos do `npc_rebirth` (`OnHpLower:1:10` e `OnDead`).
O `server/euramerican/table/ciyunsihuanxidian/.../ciyunsihuanxidian.lua` tem 551 bytes. O jogo "euramerican" usa uma versão enxuta; os scripts completos das caves de nível alto (ex.: `sfb019`, 198 KB) estão no `euramerican`.

## 8. Portais e teleportes

1. **Cavernas:** `RequestIntoEctype:<texto>?id=<cena>` no diálogo do NPC porta; sair: `RequestLeaveEctype:<texto>?id=<cena>`. `portas_dialogo.csv` (88 linhas) lista NPC, cena, posição e link. OBSERVADO.
   Portas relevantes: HH 278 @ (1:-343,-287); BC 4484 @ (1:1396,-635); CWC 5146 @ (17:1655,1014). Saídas: HH 417/279; BC 4483 (dentro, em (430,53) e (83,-397)); CWC 5147 Buddha Lotus (210,55) e (389,600).
2. **Estações de teleporte** (`traffic_station.csv`/`traffic_line.csv`): 230 estações `(cena,x,y)` e 270 linhas `de -> para`, com `need_party`, nível mín/máx, `fare` (ex.: Tianhua Village -> Yucheng, 10 de ouro, nível 1-99) e expressão. Exportados em `portais_estacoes.csv` e `portais_linhas.csv`.
   O `AutoWalk` do cliente (classe `CAutoWalk`, `_ChangeScene`) usa essas estações para atravessar cenas. Já documentado no PONTEIROS/decisões como `TrafficAutoWalk`; a tabela de linhas é fonte nova.
3. **Ônibus voador** (`bus_station.csv`, `bus_path.csv` 27 linhas, `bus_dots.csv` 25 rotas): NPC 6400.. leva da Anle ao Nanming etc.; montaria `npc238`, 200 de ouro, nível 70-99. OBSERVADO.
4. **Teleporte dentro da cena pela IA:** `CreSetPositionById` (39 chamadas), sobretudo CWC (alma-guardião). Itens `EV_ITEM_TYPE_TELEPORTPOS`/`AUTOTELEPORT` existem no cliente (strings); a lista de ids não foi extraída.
5. **Minimapa e mapa-múndi:** `map_continent.csv` (2 continentes, ids 1 e 17, `snedtarea` = caixa em coordenadas do jogo), `map_zone.csv` (64 zonas com caixa e fundo `map_<nome>.dds`). `map_region.csv` está cifrado/corrompido (1 linha de lixo). OBSERVADO.
UTILIDADE PARA O BOT: `traffic_line` dá custo e nível de cada teleporte (fonte para uma decisão "ir de teleporte versus a pé" no trajeto até a porta); os `npc_talk` dão a posição exata das portas.

## 9. Conferência cruzada com a documentação do bot (o que bateu)

| dado do bot (REGRAS-DO-JOGO / decisões) | pacote | resultado |
|---|---|---|
| HH = cena 3 (`fb002`), BC = cena 8, CWC = cena 18 | `scenes.csv`, `ectype.csv`, `npc_talk` | igual |
| porta da HH (-342,-288), Axe Monk Soldier | NPC 278 Coor (-343,-287); `ExitPos` (-343,-289) | igual (±1) |
| porta da BC (1395,-635), Skull Herald | NPC 4484 Coor (1396,-635) | igual |
| Skull Herald de saída da BC em (81,-398) | NPC 4483 @ (83,-397) | igual (±2) |
| Tang parado (423,392) | colocado (423,392) | igual |
| Green Robe Master (~377,620) | (377,623) | igual |
| CWC: áreas na ordem The End -> Butcher Hell -> Dream Paradise -> Five Elements | `area_sfb010.csv` | igual |
| fase 1 nível 50 / fase 2 nível 51 do Blaze Skull Marshal | NPCs 4503 (L50) e 4502 (L51) | igual |
| "5 guardiões mortos libera o último chefe" | `ModifyAttackFlag` no `OnDead` | igual |
| nomes de áreas HH (Main Hall, Subway) | `area_fb002.csv` | igual |
| HH limite de pessoas 5 | `MaxChr` 5 | igual |
| nível mínimo 25 / 45 / 65 | `ReqLev` | igual |

## 10. Pendências (todas dependem de prova ao vivo ou de dado que não está no pacote)

1. ALTA: escala de `ViewRange`/`ControlRange`/`MoveRange` (se ×20 como o PatrolPath): medir o raio de agro de um mob comum e de um chefe.
2. ALTA: spawns da HH (mobs, Dupla, Fa-Yuan, Green): só o servidor sabe; o bot precisa do censo ao vivo (`data/mobs/`).
3. MÉDIA: posição e criação da fase 2 do Blaze Skull Marshal (4502): provavelmente `CreateNpc` no servidor, sem script no pacote.
4. MÉDIA: provar que a morte na CWC revive no ponto da sala (`reborn_sfb010.csv`) e não na porta.
5. MÉDIA: o `.blc` (100 KB a 1 MB por bloco): conteúdo desconhecido; pode ter altura/colisão dos objetos.
6. BAIXA: orientação do minimapa em relação ao y do mundo não provada (a correlação entre luminância/escuro e a grade foi inconclusiva; as marcas de chefe caem em formações coerentes na BC).
7. BAIXA: `map_region.csv` ilegível; `sfb039` (4 sub-cenas) sem grade; `npc_assign_*.csv` não existe (só `.lua` de editor).
8. BAIXA: validar o `euramerican` x `common` do `npc.csv` no loader (usei união).

## 11. Arquivos gerados (`dados/cenas/`)

| arquivo | linhas | conteúdo |
|---|---|---|
| `cenas.csv` | 45 | cena, nome, pasta, tipo, npc porta, ectype, nascimento, saída |
| `ectypes.csv` | 27 | regras de entrada e saída, nível, jogadores, eventos |
| `areas.csv` | 409 | áreas nomeadas com retângulos |
| `renascimento.csv` | 181 | regiões e ponto de revive |
| `mapas.csv` | 45 | dimensões, origem, células andáveis, caixa andável |
| `mapas_validacao.csv` | ~180 | fração de pontos em célula andável por cena e tipo |
| `npc_colocados.csv` | 24.178 | spawn por cena (typeid, x, y, dir, nome, nível, HP, flags) |
| `bosses.csv` | 867 | **boss -> cena -> área -> x,y -> respawn**, patrulha, motivo, fonte |
| `bosses_cavernas.csv`, `bosses_isboss.csv` | 678 / 232 | as duas listas que formam `bosses.csv` |
| `cavernas_areas.csv` | | NPCs colocados por área de cada caverna |
| `patrulhas.csv` | 508 | nós de patrulha (brutos e na escala 20) |
| `portais_estacoes.csv`, `portais_linhas.csv` | 230 / 270 | teleportes |
| `portas_dialogo.csv`, `hlinks_verbos.csv` | 88 / 4 | NPC porta, links `RequestIntoEctype`/`Leave` |
| `ai/*.txt`, `ai_chamadas.csv`, `ai_spawns.csv`, `ai_classes.csv` | 88 / 1.877 / 949 | IA do servidor decodificada |
| `grades/{fb002,fb005,sfb010}.pgm`, `minimapas/{...}_completo.png` | | colisão e minimapa das 3 cavernas |

Heurística de `bosses.csv` (INFERIDO): chefe de caverna = `IsBoss=1`, ou título 1 com `EliteRate1` ≥ 20 (multiplicador de vida), ou classe de IA com `OnDead` em NPC de título 1. Pega bem a CWC e a BC; em cenas com muitos elites (Pirate Lair 189, Purple Cloud 162) a lista inclui
mini-chefes. Para uma decisão por cena, filtrar por `hp` e por `motivo`.
Os 47 `IsBoss` sem local (bosses do mundo e de eventos) aparecem com `fonte=sem-local-nos-arquivos`.
O nome de cena de 12 cenas aparece como `?chave` porque a mensagem não existe no `mensagens.csv` (ex.: `?world2`, `?Scenestable_sfb020`).
