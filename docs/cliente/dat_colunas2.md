# Colunas f_xxxx com dado, rodada 3 tarefa C (client.exe 6403)

Somente leitura de arquivos (exe, CSV exportados, decompilados). Nada ao vivo. OBSERVADO = visto em disasm/dado; INFERIDO = deduzido; DESCONHECIDO = nao achado.
Saida por tabela: `dados/tabelas/dat/_nomes_extra2_<item|effect|skill|npc|task>.tsv` (offset, nome, confianca, evidencia). Gerador: `scripts/c2_gerar.py` (cobre toda coluna f_* do CSV cru com dado; item 66, effect 33, skill 34, npc 73, task 68; nenhuma ficou sem entrada). Ferramentas: `c2_sitios.py` (site do CSV -> offset), `c2_perfil.py`, `c2_cruza.py`, `c2_str.py`, `c2_func.py`.

## Metodo novo (vale para todas as tabelas)
- O "site" de uma coluna `f_<tipo>_<VA>` e o ENDERECO DE RETORNO da chamada no serializer. O offset do campo e o ultimo `lea [reg+disp]` antes do `call`. `c2_sitios.py <va:tam>` lista site -> offset. Isso resolveu vecA/vecB/vecstr/exprlist de item, npc, task e skill.
- Sub-objeto de execucao (SReleaseParam) tem **tres loaders**, um por tabela: effect `0x54D2F0` (chamado em 0x5563FB), skill `0x54F710` (0x555EB4), item `0x552070` (0x558831). Mesma logica (conferido nos flags 4/5/6); diferem em campos: PublicCDTime so no skill, TypeCDId em skill e item. K = base do sub-objeto: item 0x33C, skill 0x168, effect 0x74; coluna nao-expr = K + membro; coluna expr = so o membro.

## Correcao importante (CONFIRMADO, disasm 0x54D83D..0x54D967)
- Membro `0x40` (expr) = coluna **PreTime** (ms), nao LoadingTime. Membro `0x44` (expr) = coluna **LoadingTime** (ms). Os nomes antigos (skill `f_0040 LoadingTime`, `f_0044 LoadingTime2`; item idem) estavam trocados.
- Dado: skill 311 Revive f_0040 = 5000, skill 2/11 Collect = 3000, item pocao f_0040 = 1000/1500 (tempo de conjuracao/preparo). Effect: `f_0044` = duracao; **141 de 146** descricoes "lasting N seconds/minutes" batem exatamente (5 divergem); 864000000 (10 dias) = sem fim.
- `LoadingCount` (membro 0x48) e `LoadingPeriod` (0x4C) vem das colunas de mesmo nome; effect 6 Healing: 5 ticks x AddHp 50 = "increase 250 HP, 10 s". Tick = slot `LoadingSelf` (f_01B4).

- **CORRIGIDO (rodada 4, OBSERVADO em 0x54FBEF..0x54FC64):** no loader de skill `0x54F710` a coluna `FanShapedDegree` (string 0xE8EF64) e lida com `atoi`, validada 0..180 (erro "FanShapedDegree is err !", 0xE8EF48), dividida por 180.0 e multiplicada por pi (0xEDC744) e gravada em `[obj+0x2D0]` = skill `f_0438`. Logo **`f_0438` e FanShapedDegree (radianos), NAO `PreTime`**. O nome `PreTime` que `_nomes_skill.tsv`/cabecalho do `skill.csv` dao a `f_0438` (e provavelmente `LoadingTime` a `f_033C`, flag 0/1 que o relatorio da rodada 3 ja notou) veio de pareamento deslocado em uma coluna (a string empurrada antes da chamada pertence a leitura SEGUINTE). Consequencia pratica: no `skill.csv` a coluna chamada `PreTime` vale 0 mesmo quando `f_0040` = 5000; **ler `f_0040` para tempo de preparo, nunca a coluna `PreTime`**. Nao auditei as demais colunas da faixa 0x2D0..0x440 por esse deslocamento (PENDENTE; vale para item/effect tambem).

## O que importa ao bot (alcance, duracao, custo, tipo)
| quer saber | coluna | tabela | confianca |
|---|---|---|---|
| tempo de conjuracao | f_0040 PreTime (ms) | skill (K-livre), item | CONFIRMADO |
| duracao do efeito | f_0044 LoadingTime (ms) | effect | CONFIRMADO (141/146 com texto) |
| recarga | f_01F8 CDTime (ms), TypeCDId (grupo; item f_0538), PublicCDTime so skill | skill/item | CONFIRMADO |
| raio/area | TargetRadius expr f_02C4; TargetRange f_05A8 (item) / f_02E0 (effect); TargetCount | todas | CONFIRMADO (loader) |
| quem pode ser alvo | f_d4_554D54 TargetType: skill 1=inimigo, 2=area/chao, 3=morto (revive), 4=NPC/bau, 6=erva, 8=item raro, 9=bandeira, 11=pet proprio; effect 10=dono; f_d4_554D6E Benefit 0 hostil/1 benefico | skill/effect/item | CONFIRMADO nome; valores INFERIDO |
| condicao de alvo | f_024C TargetCondition (ex IsUser, IsMyPet, CanMove) | skill/effect/item | CONFIRMADO |
| categoria do efeito | f_d4_554D88 Special: 4=faint, 8=escudo/absorve, 12=veneno/queimadura, 15=revive/aggro | effect | nome CONFIRMADO, valores INFERIDO |
| dano/cura imediato | slot LaunchTarget f_01C8 (skill: AddHp -50000000 = dano) | skill | CONFIRMADO |
| efeito no proprio usuario | LaunchSelf f_01C4 (item: Ride, AddHp, AutoTeleport) | item/skill | CONFIRMADO |
| tick (DoT/HoT) | LoadingSelf f_01B4 (effect/item) | effect/item | INFERIDO (forte) |
| buffs persistentes | BeforeLoadingTmpSelf f_01AC (AddStr/AddArmor/AddHpReg) em effect | effect | INFERIDO |
| tipo de skill | f_d4_5551DF SkillType (+8): 2 combate (1440), 3 coleta, 4 fabricar, 5 decompor, 1 outro (52) | skill | CONFIRMADO (loader + serializer) |
| exige arma | f_exprlist_555362 ReleaseCondition (WeaponType==N) | skill | CONFIRMADO |
| talentos | f_vecD_5554BE Talents (+0x858) | skill | CONFIRMADO |
| tipo de uso do item | f_d4_51ADBE m_UseType, f_d4_51AD90 m_Type, f_d4_51ADA7 m_WeaponType | item | CONFIRMADO |
| armadura elemental do item | f_expr_51AE73_2..6 = Fogo/Agua/Veneno/Luz/Terra (ItemGetMagicArmor 1..5; offsets 0x2BC..0x2CC) | item | CONFIRMADO |
| skills de trump (fabao) | f_vecA_51B1F3/200/20D = arrTrumpSkills/FinalSkills/Talents (+0xA44/A54/A64) | item | CONFIRMADO |
| posicao fixa do NPC | Coor (x), f_02A0 (y, int32 com sinal), f_02A4 (cena) | npc | INFERIDO |
| skills da NPC | f_d4_507ADF/B0E/B1E = contagem, skillId, prob (usar `npc_skills.csv`) | npc | INFERIDO |
| drop de NPC | NAO esta nas colunas f_ do npc: `DropType` (0 em 3590, 1, 4, 2, 6...) ja tem nome; as tabelas de drop sao `good_item_drop.csv`, `item_drop_class.csv`, `item_drop_color.csv`. Ligar DropType a elas = pendente |  |  |

## Flags e constantes (CONFIRMADO, loader)
- Membros 4/5/6 do sub-objeto: `ReleaseType==2`, `ReleaseType==3`, `ReleaseType in {1,2}` (loader 0x54D34A, 0x54D4A8..0x54D4CF, igual em 54F710/552070). Skill f_016C/016D/016E, item f_0340/0341/0342, effect f_0078/0079/007A. Effect: todo registro e tipo 3 (f_0079 = 1 em 1864/1864).
- Effect `f_0070..0073`: constantes do loader (0,0,0,1; `0x5563BC..0x5563C8`); `f_0073` = 1 sempre.
- Item `f_0110` = 1 fixo (`0x557DE5`); `f_0062/63/64` = 0 fixos (sem dado, por isso nao entram).
- `f_0510` (item) / `f_0248` (effect) = flag "coluna LoadingTime diferente de '0'" (0x54D9FE).

## Task (INFERIDO em sua maior parte)
- `f_0008` = coluna **force** (loader 0x55FC9C): agrupa missoes por regiao/serie (force 42 = lev 71-75; 30 = lev 50-57; 15 = eventos). Semantica exata DESCONHECIDA.
- `f_vecA_55F887/894` kill_npc_id/num (+0x264/0x274); `55F8D5/8E2` get_item_id/num (+0x2C4/0x2D4); `55F8A1` use_item_id (+0x284); `55F935/942` item_drop_npcid/item_drop_id (+0x30C/0x31C); `55F865` accept_party (+0x250, 6 = todas); `55F8BB`/`55F9C9` use_item_readme/trace_readme (chaves table_useitem_N / table_killnpc_N). Pares de contagem iguais (785=785, 856=856) confirmam.
- 10 slots `f_expr_518293[_2.._10]` + `f_d4_51826F`: o helper 0x518250 le (inteiro, expr) em +0x180..0x210. O CONTEUDO mostra slot 1 = condicoes (CheckTaskFinished 1130, GetTaskItemSpace) + AddExp; slots 2-8 = AddExp, AddNimbus, AddMoney/ExchangeBindMoney em ordem descendente de uso; slot 9-10 raros (GuildChangeRepute). A ligacao 1:1 com os nomes do loader (consign, accept_req ... reward_select) **nao bate com o conteudo**; fica INFERIDO. Para o bot, ler o conteudo da expr (AddExp/AddNimbus/AddMoney/AddItemEx) em vez de confiar no nome do slot.
- `f_d4_512986` = qtd de entradas da recompensa por classe (5/10/20; confere com quantas `f_d4_5129B0_N`/`f_expr_5129CC_N` existem); cada entrada = (codigo de classe 0..4, AddItemEx do item daquela classe; ids 12528..12557 = 5 classes x 6).

## NPC
- `EffectResist` 18 floats (0x21C..0x260): bosses (IsBoss=135) resistem mais nos indices 2,3,4,14 (15-35% vs 5-6%); indexacao por `effect.m_DeBuffWeakType` NAO provada (faint 5/6/7 quase 0 nos bosses).
- `f_0264..f_0298` (14 dwords): o serializer le 32 dwords (0x21C..0x298) mas o loader CSV so escreve ate 0x260; valores repetidos (15, 0x8B0678, floats soltos) = lixo de memoria do gerador. INFERIDO, sem significado.
- `f_vecA_5656BC` LifeSkill = ids 11/12/14/15/18/19/24 que casam com skill.csv (Colher Erva, Minerar, Pocao, Amuleto, Decompor, Cozinha, Pedra magica).

## Ainda DESCONHECIDO
- Semantica numerica de item `GemmyType` (permutacoes de 1..10), skill `SkillType=1`, task `force`, os 14 dwords de npc, mapeamento exato slot-task x nome do loader, `EffectResist[k]` x efeito.
- Nao ha prova ao vivo de nada aqui; TargetType/Special/Benefit vem de amostra de texto.
