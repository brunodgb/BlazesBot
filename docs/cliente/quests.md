# Frente quests: tarefas, dialogos, drops, economia

Gerado em 21/12/2026. Somente leitura, estatico. Marcas: OBSERVADO (visto em arquivo ou codigo), INFERIDO (hipotese consistente, sem prova ao vivo), DESCONHECIDO.
Nada ao vivo, nenhuma credencial lida. Ferramentas novas em `scripts/quests_*.py`; saidas em `dados/quests/`.

## 0. Arquivos gerados (`dados/quests/`)

| arquivo | linhas | conteudo |
|---|---|---|
| `tarefas.csv` | 2.219 | todas as tarefas do `task.dat`: nivel, faixa de aceite, `once`, `day_num`, NPC que oferece e que entrega, alvos (matar/coletar/usar), recompensas (exp, nimbus, ouro, ouro preso, itens) |
| `tarefas_diarias.csv` | 375 | subconjunto com `day_num > 0` |
| `tarefas_por_cave.csv` | 45 | tarefas que pedem matar chefe de HH (16), BC (24) ou CWC (5) |
| `drops_por_npc.csv` | 2.281 | NPC com `DropType > 0`: tipo, probabilidades de cor, itens "bons" que podem cair |
| `drops_chefes.csv` | 481 | idem, so chefes (DropType 2,3,5,6,7,8 ou IsBoss), com a pasta de spawn quando existe |
| `drops_itens_bons_tabela.csv` | 75 | `good_item_drop.csv` com nome de item e `m_Value` |
| `drops_classes_equip.csv` | 526 | `item_drop_class.csv` (classes de equipamento) com nomes |
| `cenas_chefes.csv` | 218 | chefes encontrados em arquivos `npc.csv` de spawn, por cena |
| `caves_spawns.csv` | 64 | composicao de spawn de BC (28 tipos) e CWC (36); HH nao tem spawn no cliente |
| `precos_item.csv` | 10.263 | todo item: `m_Value`, flags (trade/shop/drop/bank/task), pilha, ForceBind, lojas que vendem |
| `lojas.csv` | 160 | `npc_shop.csv`: donos (NPC), agio, itens vendidos com `m_Value` |
| `compose.csv`, `decompose.csv` | 165 / 30 | fusao e decomposicao com nomes |
| `instancias_ectype.csv`, `instancias_dungeon.csv` | 27 / 4 | nivel minimo, jogadores, tempo ocioso das cavernas |
| `dialogos.csv` + `talk/*.xml` | 1.009 | dialogos de NPC (extraidos do `data.evp`), com tipos de link |

Scripts: `quests_gerar.py` (gera tudo), `quests_caves.py`, `quests_talk_extrair.py` (precisa Python 3.10 + `ferramentas/pylib`), `quests_resumo.py`, `quests_consulta.py` (consulta CSV), `quests_linha.py`, `quests_cols.py`.

## 1. Tarefas (`task.dat`)

OBSERVADO. 2.219 tarefas. Colunas ja decodificadas em `dat_colunas2.md`; aqui o que aprendi ao cruzar com NPC e texto:

- **Quem oferece e quem entrega.** O NPC tem duas listas: `f_vecA_565680` (oferece) e `f_vecA_56568D` (entrega). OBSERVADO na tarefa 2615: Song-er (1007) so aparece na lista de oferta, o Cemetery Guard (8656) so na de entrega, e o texto da tarefa diz "turn in at Cemetery Guard". Antes as duas colunas estavam sem nome. Tarefas de cadeia (1865 -> 1866) aparecem deslocadas em uma posicao entre as duas listas, coerente.
- **`once`/`day_num`.** `once=1` em 1.629 tarefas (uma vez na vida, INFERIDO), `once=0` em 590 (repetiveis). `day_num > 0` em 375: 319 com 1 por dia, 14 com 2, 23 com 3, 1 com 5, 18 com 20. INFERIDO que `day_num` e o limite diario de conclusoes (bate com o texto "so 1 vez por dia" da quest da BC no `REGRAS-DO-JOGO.md`); o horario de virada do dia nao esta no cliente.
- **Alvos.** `f_vecA_55F887/894` = matar (npc, qtd); `55F8D5/8E2` = coletar (item, qtd); `55F8A1` = usar item; `55F935/942` = item de quest dropado por NPC (par npc>item). Confirmado: pares de contagem iguais.
- **Recompensa.** As 10 expressoes `f_expr_518293[_N]` sao pequenas chamadas: `AddExp`, `AddNimbus`, `AddMoney`, `ExchangeBindMoney`, `AddItemEx(item, ?, ?, qtd[, ?])`, `AddItem(item, qtd)`, `AddCredit`, `AddEffect`, `AddGuildContribute` e outras raras. Parser em `quests_gerar.py`. O significado do 2o e 3o argumento do `AddItemEx` (provavel cor e bind) e do 5o (em 2601 vale 10) e INFERIDO/DESCONHECIDO. Quando a mesma recompensa aparece 2 ou 3 vezes no CSV (ex. tarefa 969) sao expressoes repetidas de slots diferentes; nao verifiquei se somam.
- **Moeda.** `AddMoney` e `ExchangeBindMoney` (ouro preso). A unidade exata (cobre/prata/ouro) e DESCONHECIDA aqui.
- **Itens-chave.** `AddItemEx(10311)` = Courage Badge (`m_Value` 0, `CanShop` 0, `CanTrade` 1, `CanDrop` 1, sem bind, pilha 200). Hero Badge 10314: `CanTrade` 0. Guard Token 15415: preso (`ForceBind` 1), nao negociavel, nao descartavel.

### 1.1 Cadeia do Courage Badge (relevante ao bot)

OBSERVADO nos dados:

| tarefa | oferece/entrega | nivel | limite | pede | da |
|---|---|---|---|---|---|
| 2600 | Courage Herald 7313/7314 | 20+ | 1/dia | matar 159 Soul of Snake Demon | 10311 + 10.000 ouro |
| **2601** | Courage Herald 7313 (cena 1, pos 231,-510; INFERIDO que e Stone City) | 50+ | 1/dia | matar **4502** Blaze Skull Marshal (BC) | 1 Courage Badge + 20.000 ouro |
| 2602 | Courage Herald | 70+ | 1/dia | matar 5169 Reviviscent Green Robe Master (CWC) | 1 Courage Badge + 35.000 ouro |
| 2611 | Courage Herald | todos | repetivel | 200 Courage Badge | 1 Hero Badge (10314) |
| 2612 | Courage Herald | todos | repetivel | 1 Hero Badge | 2 Courage Badge |
| 2875 | Smart Apprentice 554 | 20+ | repetivel | 1 Guard Token (15415) | Package of Courage Badge (5) (10313) |

- Os "Package of Courage Badge" (10312 = 2, 10313 = 5) tem `OtherParam = v=1;s=1|i=10311;%=2/5;b=2`: abrem e dao 2 ou 5 Courage Badge (INFERIDO pelo formato; `i=` item, `%=` quantidade). Isso explica o `package_courage` do `REGRAS-DO-JOGO.md`.
- Guard Token vem de cadeias "Revitalize Central Plains" (2856, 2870-2872; NPC TO Herald 555; `once=1` cada, niveis 20/40/60/70) e e trocado em 554 por pacotes, Soul Bell, Elite Refinery Charm etc. (2874-2880). A origem do token por drop de mob nao aparece nas tabelas de drop do cliente: DESCONHECIDO.
- Courage Badge nao tem preco (`m_Value=0`), nao se compra, mas `m_bCanTrade=1`.

UTILIDADE PARA O BOT: a 2601 (BC) e a 2602 (CWC) estao confirmadas por dados com ids de NPC e de boss; o bot ja sabe da 2601 por observacao, agora ha o id do alvo (4502) e o limite (`day_num=1`). Ha outras tarefas diarias que o mesmo kill do 4502 cumpre (secao 1.2). Antes de qualquer automacao: validar ao vivo, e conferir se a tarefa diaria so conta com o 4502 morto dentro da BC.

### 1.2 Tarefas diarias ligadas as cavernas do bot (`tarefas_por_cave.csv`)

OBSERVADO (todas tem `once=0`; algumas sao sazonais, o cliente nao diz qual esta ativa):

BC (alvo 4502 Blaze Skull Marshal, ultimo chefe, fase 2):
- 2601 In the Name of Courage (50+, 1/dia): Courage Badge + 20.000 ouro. Oferece/entrega: Courage Herald.
- 493 Ancient Catacomb Key (55+, **3/dia**): Catacomb Key (4178). Loo's Graves Keeper (512/511/4864).
- 1349 Soul Harvest IV (40+, 1/dia): 10.000 exp + Soul Bell Chip (2357). Soul Messenger (737).
- 1135 Festival Fighting III (70+, 1/dia, evento): pede tambem 4613/4614/4615 (Seven Stars); Package of Courage Badge (5).
- 981 Mystic Easter Egg (50+, 1/dia, evento Pascoa): pede 4502 + 6 Powerful Cemetery Guard.
- 2615 Summon Soul of Blue Fire Whip Skeleton (45-54, **2/dia**): pede 4497 + 4498 + 4501 + 4502 (os quatro, 1 cada). Oferece Song-er (1007); entrega o Cemetery Guard (8656, aparece depois do 4502 cair, segundo o texto). Da Moon Cake (3478) + 5.000 ouro preso.
- 2616 Defeat Soul of Blue Fire Whip Skeleton (55+, 2/dia): 4497, 4498, 4501, 4502, 8655 (Soul of Blue Fire Skeleton Beast). Da Advanced Energy Stone, Loving Heart Chip, Arcane Debris + 10.000 ouro preso.
- 280/2751/2761 Christmas Blessing (evento): 4497, 4500, 4502.

HH (Black Wind Camp Happiness Hall, ids de instancia 260-277 e 5473):
- 1026 Soul Harvest I (25+, 1/dia): matar 264 Buddhist Monk Purple Moon (ultimo chefe): 10.000 exp + Soul Bell Chip.
- 1783 Defeat Soul of Buddhist Monk Purple Moon (35-59, 1/dia): 260, 263, 266, 262, 264 e 5473. Song-er.
- 477 Battle in Mercy Temple (23+, 3/dia) e 478 Battle in Happiness Hall (28+, 3/dia): 6 a 8 de cada Elite + chefes 260/263 ou 262/264/266; exp e ouro altos para o nivel.

CWC (Chill Wind Cave): 2602 (acima), 1651/1653/1655 (uma vez), 1649.

UTILIDADE PARA O BOT: o time que ja mata o 4502 na BC tambem completa 493 (3 entregas), 1349 e 2601 no mesmo run se os tres estiverem aceitos antes. E uma melhoria de recompensa por run, nao de tempo. Risco: aceitar/entregar exige falar com NPC (login/relogin, janela de dialogo) e o jogo so aceita `day_num` por dia; sem prova ao vivo de como o contador conta por conta ou por time.

### 1.3 Outras diarias

- 312 das 375 aceitam nivel 80 a 99. As maiores recompensas de exp (ate 20.295.000 + 16.312.500 nimbus, tarefa 4151, 82+) e de ouro preso (4167, 64.000) sao eventos/serie de nivel 82-85 (`oferece` em NPC 16398/16432), nao ligadas as caves do bot. Sao dailies de nivel alto: nao verifiquei o que pedem alem de "kill" por ID sem nome.
- `[Daily] Lady Fei Appears` (765, 99): 65.000 ouro, a diaria de ouro em dinheiro vivo mais alta com nome legivel.

## 2. Dialogos de NPC (`talk/*.xml`)

OBSERVADO. 1.009 arquivos `npc_talk_*.xml` extraidos do `data.evp` (`local\common\talk\`). Formato: `UiRichText` com `<Line>`/`<Item type="TEXT" text="$L:npctalkNNN_x$" hlink="...">`; os textos reais ficam em `message_xml` (arquivo `mensagens.csv`). Sao **paginas de abertura** de dialogo; o jogo servidor monta as demais.

- Opcoes de resposta = `hlink="String:NpcDialog:<Acao>?npc=$NPC_OBJID"`. Acoes vistas: `task` (menu de tarefas), `Step2` (proximo passo), `duel`, `chuansong` (teleporte), `Run`, `Ready`, `marry_*` (casamento), `RequestIntoEctype:<chave>`, `RequestLeaveEctype:<chave>` (entrar/sair da caverna), `File:local/common/help/*.xml` (ajuda).
- 1.313 NPC tem `DefTalk`; 1.130 apontam para arquivo existente; 183 apontam para 113 arquivos que **nao estao** no pacote (ex. `npc_talk_7601.xml` do Courage Herald). 359 arquivos `xml` nao sao `DefTalk` de ninguem (variantes `_01` e outras, escolhidas por script servidor: `GetFileContent talk/npc_talk_5308_01.xml` em `local/server/.../chengdu.lua`).
- Lua compilado do servidor (`local/server/common/table/npc.lua`, `share.lua`, `*/ai/*.lua`, 80 arquivos) vem no pacote: define classes `CAI_<npcid>`, `CAIBaoHuTask<tarefa>` (escoltar), `CAIBuZhuoTask<tarefa>` (capturar), com ganchos `OnTalk`, `OnTaskAccept`, `OnTaskFinish`, `OnDead`, `OnHpLower`... Existe `CAI_4502` (chefe final da BC), `CAI_4497/4498/4500/4501/4503`, `CAI_8654/8655` e `CAI_8698`. **O corpo das funcoes nao foi decodificado** (so listei as constantes): DESCONHECIDO o que o chefe faz a cada fase.
- Nas tarefas, o que o NPC mostra ao aceitar/entregar vem de `task_desc` (`talk_pre`, `talk_accept`, `talk_doing`, `talk_finish`), ja em `textos/task.csv`.

UTILIDADE PARA O BOT: o bot nao precisa ler dialogo; precisa saber que a tela de dialogo e sempre "pagina + hlinks `NpcDialog:*`", e que o clique em uma opcao e uma acao nomeada (`task`, `Run`, `RequestIntoEctype`) que, em teoria, o cliente expoe por Lua (`uiNpcDialog*`). Hoje isso e feito por imagem; a lista acima e o catalogo do que pode ser pedido por comando, sujeito a prova ao vivo.

## 3. Drops

### 3.1 Como o drop se liga ao NPC (INFERIDO, com evidencia)

- `npc.DropType` (coluna ja nomeada) vale 0..9: 0 em 3.590 NPC; 1: 1.114; 4: 716; 2: 190; 6: 98; 5: 86; 7: 44; 3: 21; 8: 10; 9: 2.
- **DropType = coluna `Type`/`tN` de `item_drop_color.csv` e `good_item_drop.csv`** (`t1..t8`): 1 mob de campo, 2 boss de campo, 3 grande boss de campo, 4 mob de instancia, 5 boss de instancia, 6 grande boss de instancia, 7 boss prata/elite, 8 boss mundial. Os rotulos sao do cabecalho chines das tabelas. Evidencias: DropType 7 so em NPC "Veteran ..." (elites), 3 em "Blaze Skull Marshal 7307" (chefe de campo), BC: 4497/4498 (chefes laterais) = 5 e 4502/4501 (finais) = 6, HH: 264 Purple Moon (ultimo) = 6, 260/261 = 5; mobs da BC = 4. O valor 9 (2 NPC, ex. Blood Wing Beast) nao tem linha em nenhuma tabela: DESCONHECIDO.
- `item_drop_color.csv` (21 linhas): por tipo e faixa de nivel, probabilidades White/Green/Blue/Golden (e 4 colunas extras vazias). Valores acima de 1 (ex. branco 2, 4, 8 em chefes) sao INFERIDOS como "numero de rolagens", nao probabilidade. Colunas `Attenuation_*`: DESCONHECIDO.
- `good_item_drop.csv` (75 linhas): item bom, e a probabilidade por tipo e faixa de nivel (`minlev..maxlev`). INFERIDO: probabilidade por morte.
- `item_drop_class.csv` (526 classes, 501 com itens): "1 nivel N de armas/roupa/etc" ligando a listas de IDs de item (`14,0;34,0;54,0`). O elo com o NPC nao esta no cliente (ID da classe nao aparece em `npc.dat`, nem `DropType` aponta para ela, pois so vai a 9): a escolha da classe e do servidor. DESCONHECIDO.

Chain pronta para qualquer chefe: `drops_chefes.csv`. Exemplo (OBSERVADO):

- **4502 Blaze Skull Marshal** (BC, lv 51, DropType 6, HP 344.688): cores: branco 2, verde 1, azul 0,4, dourado 0,02. 19 itens "bons" possiveis, soma das probabilidades 0,3588: Level 5 Gem Bag 0,10 (e 2 variantes a 0,05), Green Identify Gem 0,03, Pet Food x5 0,03, Refinery Charm (Elite) 0,02, Medium Ruby 0,012, Golden Light Pill 0,012, Apothecary Pill 0,012, Blue Identify Gem 0,0075, Titanium Stone 0,002, Golden Identify Gem 0,0003, etc. O pacote de Courage Badge nao esta em nenhuma tabela de drop: vem de outro mecanismo do servidor (DESCONHECIDO) ou de tarefa.
- 4501 (fase final do outro chefe), 4497 e 4498 (laterais, tipo 5): ver o CSV; probabilidades menores.
- O chefe da BC existe como duas formas: 4503 (no `npc.csv` da cena, HP 247.401, **DropType 0**) e 4502 (HP 344.688, DropType 6, o que as tarefas pedem). Idem 4500 (HP 184.044, drop 0) e 4501 (192.423, drop 6). INFERIDO: o servidor troca a forma na virada de fase; combina com o relato do usuario de que a Break Soul so vale na 2a fase. Nao provado.

UTILIDADE PARA O BOT: a tabela diz que o butim da BC e quase todo "gem bag", pet food e cristais com probabilidade baixa por kill; nada indica item raro de grande valor garantido. O dado serve para decidir o que vale a pena guardar e para prever o que a venda vai receber. O que cai de fato precisa ser medido no log de venda.

### 3.2 `IsBoss` nao e o criterio de chefe

OBSERVADO: `npc_rebirth.IsBoss` = 1 em 146 NPC, mas os chefes finais da BC (4497, 4498, 4501, 4502) e da CWC (5167-5169) tem `IsBoss = 0`; so o 5166 tem 1. Criterio melhor para "chefe": `DropType` 2, 3, 5, 6, 7 ou 8 (481 NPC em `drops_chefes.csv`) mais `EliteRate1` alto (20 ou 120 nos chefes, 3,5 nos elites, 1 nos mobs). INFERIDO que `EliteRate1` multiplica o HP (HP bruto do chefe lv 51 e 344.688 na tabela e a razao 120 nao foi conferida); se o bot usa `IsBoss` em algum lugar, vale checar.

### 3.3 Alcance de visao e de perseguicao (`npc_rebirth`)

OBSERVADO no `caves_spawns.csv`: mobs comuns da BC e da CWC tem `ViewRange = 200` e `ControlRange = 10000` (praticamente sem limite de perseguicao); chefes tem `ViewRange 220-250` e `ControlRange 500-1000`. Altar Stone, Skull Herald e NPC de cena: ControlRange 80000. INFERIDO: ViewRange = raio de aggro em unidades do jogo; ControlRange = distancia maxima da origem antes de desistir. Falta prova ao vivo (pendencia 1 da RODADA4). UTILIDADE PARA O BOT: o "aggro e a regra" do `REGRAS-DO-JOGO.md` tem sustentacao numerica (200 u de visao e perseguicao quase infinita para mobs); explicaria por que passar em linha reta chama mobs e por que e preciso entrar montado. Risco: unidade nao verificada contra as coordenadas do minimapa.

## 4. Cavernas (`instancias_ectype.csv`, `caves_spawns.csv`)

OBSERVADO (`ectype.csv`):

| cave | id | nivel minimo | jogadores | espera ocioso |
|---|---|---|---|---|
| HH: Black Wind Camp Happiness Hall | 2 | 25 | 0..5 | 5 min |
| BC: Vast Mountain Bewitcher Cave | 7 | 45 | 0..5 | 5 min |
| CWC: Barbarian Mountain Chill Wind Cave | 13 | 65 | 0..5 | 5 min |

A coluna `Limit` (min) chama-se "idle time": INFERIDO que a instancia e fechada depois de 5 min vazia, o que combina com o "entrar num time novo reseta a cave". `dungeon.csv` (4 linhas: Protect Master Ku, Convoy Lady Lee (fechada), Group Arena, Guild PK, com `JoinLimit` 3, 3, 2, 3 entradas por dia e script Lua proprio) nao inclui as tres cavernas do bot; o limite diario delas, se existir, fica no servidor: DESCONHECIDO.

- **BC (`yaorendongfu`)**: 28 tipos de spawn. Chefes laterais 4497 (420,210) e 4498 (47,206), 4494 Bloodsucker Queen (146,-213); forma 1 do chefe final 4503 em (75,-405); 4500 em (459,-208); NPC de saida Skull Herald 4483 (x2: 430,53 e outro); 26 Gun Witch (4469), 16 Cemetery Guard (4470) + 9 Powerful, Altar Stone 4485/4486. A posicao do 4503 (75,-405) e do Skull Herald perto da base combinam com as coordenadas medidas no `REGRAS-DO-JOGO.md` (boss em 80,-406). OBSERVADO o spawn inicial; o servidor pode mover/trocar.
- **CWC (`yinfengdong`)**: 36 tipos; chefes 5167 Taoist Xindzi (92,155), 5168 Angel Warrior Tang (423,392), 5166 Fallen Libardo (126,427), 5169 Reviviscent Green Robe Master (377,623); 5 Heavy Armored Beast (5184-5188) lv 65. HP dos chefes 1,2 a 1,6 milhao.
- **HH**: o `npc.csv` da cena esta vazio (so o cabecalho). Os mobs e chefes (ids 255-277, 5473) vem do servidor; so sei os ids pelas tarefas e pelo texto de ajuda `help_fuben_3`. Chefes do texto: Monk Mao Tai (260), Loong Fei (261), Fa Yuan (263), Callet Head Young, Monk Zhi Tong, Green Robe Master (262), Zaton (266), Buddhist Monk Purple Moon (264, ultimo, DropType 6, lv 30, HP 19.656).
- HH, caminho verificado: a tabela de monstros da cena (`table/npc_assign_fb002.lua`) e so a tela de edicao que le esse `npc.csv` vazio; a composicao nao esta no cliente. OBSERVADO no Lua de servidor `local/server/euramerican/table/ciyunsihuanxidian/.../ciyunsihuanxidian.lua`: `CAI_264:OnDead` faz `CreateNpc` do 5470 (Black Wind Guarder) com os numeros 531, 113 (INFERIDO: posicao), ou seja, ao morrer o Purple Moon surge esse NPC perto de onde o `REGRAS-DO-JOGO.md` poe o Purple (527,108). UTILIDADE PARA O BOT: o NPC 5470 aparecendo pode servir de prova de que o ultimo chefe da HH morreu; medir ao vivo antes.

## 5. Economia: precos e lojas

### 5.1 Preco base e venda

- `item.dat`: `m_Value` (offset `+0x34`) e o valor base, com 10.155 de 10.263 itens > 0; `m_bCanShop` 2.658; `m_bCanTrade` 6.990; `m_bCanDrop` = 0 em 397 itens; `m_bTaskItem` 854; pilha em `m_MaxCount`.
- **Venda ao NPC.** OBSERVADO no codigo (`FUN_005AC260`, `dados/c/005AC260.c`, chamada por `FUN_00693C60`, que alimenta o `SalePrice` de `uiBusinessGetUserItemInfoByObjectId`, `0x932440`):
  `SalePrice = m_Value * 0,3 * mult * (quantidade / m_InitCount)`, convertido para inteiro (minimo 1).
  - `0,3` = float em `0xEA41BC`.
  - A razao de quantidade so entra se o item e empilhavel (template `+0x5F` = `m_bCountable`), `m_InitCount` (`+0x118`) > 0 e a quantidade (byte `+0x88` da instancia) e diferente dele. Nao ha durabilidade nesta conta.
  - `mult` = double `+8` de uma linha de tabela escolhida pelo `u16 +0x76` da instancia (`FUN_005A9EC0`, tabela do gerenciador `pGsItem +0x118`); vale 1 quando o campo e 0. Qual e a tabela: DESCONHECIDO.
  - Item com `+0x64 == 1` usa o valor do global `ItemSalePrice` (`0x10629E0`, registrado na secao `game` em `0x7E56F7`; preenchido em tempo de execucao).
- **Confere com a medicao** de `docs/LUA-DO-CLIENTE.md` (`TableId=369, Count=61, SalePrice=1921`): `525 * 0,3 * 61 / 5 = 1921,5` -> 1921. CONFIRMADO para esse ponto. `m_Value` e o valor do LOTE (`m_InitCount`: 5 nas pocoes), nao da unidade.
- `precos_item.csv` traz `venda_npc_por_unidade(estimada)` = `m_Value * 0,3 / m_InitCount` (sem `mult`). Para o ouro real de uma pilha, leia o `SalePrice` pela API Lua.

UTILIDADE PARA O BOT: da para prever o ouro de uma pilha so com o ID e a quantidade. Nao trocar a leitura de `SalePrice` pela conta sem comparar os dois em outros itens (empilhavel e nao empilhavel).
- A decisao "vale vender?" do bot pode usar flags sem imagem: `m_bCanTrade`, `m_bCanShop`, `m_bTaskItem`, `m_bCanDelete`, `ForceBind` (itens presos). OBSERVADO que Courage Badge, Return Charm (`m_Value` 3, `CanShop` 0), Pet Food e Guard Token tem `m_Value` de 0 a 3.

### 5.2 Lojas (`lojas.csv`, `npc_shop.csv`)

OBSERVADO: 160 lojas. Colunas: ID, dono(s) NPC (lista), chave de nome, `SaleAgio` (fator de preco de compra: 1 em 107 lojas; 2, 5, 8, 10, 20, 30 e 100 em outras, provavelmente lojas de moeda alternativa/promocao), itens vendidos e `LimitItems` (raros). 300 itens distintos sao vendidos em alguma loja; os potes de HP (369 Healing Potion lvl 8, `m_Value` 525) estao em 11 lojas. A conta exata do preco de compra (`m_Value * SaleAgio`?) nao foi decompilada: INFERIDO.

UTILIDADE PARA O BOT: `lojas.csv` responde "qual NPC vende X em qual cidade" sem imagem; combinando com `Coor/Coor_cena` do `npc_nomeado.csv` da para mapear a rota de compra. Nao verifiquei a cena de cada dono.

### 5.3 Fusao, decomposicao, forja

- `compose.csv` (165 receitas): produto (item:taxa), materiais e quantidades, habilidade exigida (`NeedSkill` 14 = pocao, etc.). Ex.: pocao de HP lvl 1 = 2 Red Grass.
- `decompose.csv` (30 faixas): por cor e faixa de nivel, saida de cristais (`Green Crystal lvl N`) com probabilidade (1 e 0,01). `item.DecomposeId` so tem valor em 9 itens.
- Forja: `item_smithing.csv` (taxa de sucesso por nivel, 14 linhas), `data_itemsmith.csv` (bonus de dano/defesa), `item_refine.csv` (46 linhas, custo em ouro e nimbus), `item_hole_info.csv` (furos por cor e nivel de forja). Script `item.lua` do cliente: `ItemMaxSmithingLevel = 12`, contador de falhas com acrescimo `0..5` e teto `20`.
- `itemegg.csv` (846 linhas): tabela de caixas/presentes com grupo, item, probabilidade e chance de cor. NAO decodifiquei o significado de `RewardType`.

## 6. Pendencias e riscos

1. MEDIA ao vivo: comparar `SalePrice` com a formula em mais itens (inclusive equipamento) e achar a tabela do multiplicador `+0x76`.
2. ALTA ao vivo: conferir `day_num` por conta na BC (a 2601, a 493 e a 1349 dividem o kill do 4502) e ver se o NPC aceita as tres no mesmo dia.
3. MEDIA: decodificar o corpo Lua de `CAI_4502` e `CAI_4497..4501` (hoje so listei as constantes).
4. MEDIA: achar a origem real do pacote de Courage Badge que cai da BC (nao esta em `good_item_drop`).
5. MEDIA: significado do 2o, 3o e 5o argumento do `AddItemEx`; `force`, `mask`, `accept_req`, `day_rate` do `task.dat`.
6. BAIXA: elo `item_drop_class` -> NPC (servidor); valor `DropType = 9`.
7. Seguranca: nada aqui automatiza dialogo, aceita ou entrega; qualquer uso exige prova ao vivo, e o `CAIBuZhuo`/`CAIBaoHu` mostram que o servidor valida as tarefas.
