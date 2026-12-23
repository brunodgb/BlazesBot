# Frente regras: linguagem CExpr_*, tabelas de regras e comparação com REGRAS-DO-JOGO.md

Data: 21/12/2026. Alvo: client.exe ver.6403. Legenda: [OBS] = visto em desmontagem, bytes ou arquivo extraído;
[INF] = inferido.

## 1. Resumo

- As 390 classes `CExpr_*` com construtor achado são nós de uma linguagem de expressões em texto. Cada uma tem
  nome (string do construtor), vtable e um `eval` em `vtable[1]`. Tabela completa gerada:
  `dados/regras_expr.tsv` (classe, nome, vtable, eval, tamanho do eval). Script: `scripts/regras_expr.py`.
- As expressões NÃO estão no client.exe: moram nas tabelas do `data.evp` (CSV e `.dat`). O bot já lê o
  `data.evp` (TEA + zlib, `core/grade_andavel.py`). Reusei esse leitor (somente leitura) em
  `scripts/regras_evp.py` e extraí 722 arquivos para `dados/evp/` (CSV, Lua compilado, ini) e 6 tabelas
  binárias cruas para `dados/evp_raw/` (effect.dat, skill.dat, npc.dat, item.dat, task.dat, npc_rebirth.dat).
- `effect.csv` (1.865 efeitos) tem cabeçalho com nome de campo e coluna de tipo `expr`/`action`:
  é a melhor fonte de fórmula legível. Skill, NPC e item só existem em `.dat` binário (sem nomes de campo);
  ler esses exige o loader `CGameResTable*` (ver pedir_ghidra).
- `local/euramerican/language/*.csv` (skill_desc, effect_desc, item_desc, task_desc, message*) traz as
  descrições do jogo em inglês, com fórmulas embutidas entre `$...$`. É a fonte mais barata de regra de skill.

## 2. Como uma expressão é avaliada [OBS]

- Base: `ev_base::EvExprManager::ExprCall` (vtable 0x00E9A1C4, 4 virtuais) e `CGameExpression` (0x00E9A1D8,
  13 virtuais). Todo `CExpr_*` herda: o construtor chama `0x0060B290(nome)` e grava a própria vtable.
  Há ~780 chamadas a 0x0060B290 e ~1.170 ponteiros para a vtable base: é a mesma árvore de classes de nó.
- Assinatura do `eval` (vtable[1]): `bool __thiscall eval(this, args*, nargs, out*)` retornando `ret 0x10`
  (3 argumentos de pilha + this). Retorna `al=1` se avaliou, `al=0` se faltou contexto.
- Contexto: `0x0061B060` devolve um singleton (cria com `new 0x108` na 1ª chamada, global 0x0106BDF0).
  Em `ctx+0xD8` fica o modo (dword) e em `ctx+0xDC` o ponteiro do ator. Modos 1 e 3..12 = "ator disponível".
  Modo 2 = contexto de posição pura (lê `ctx+0xE8/0xEC/0xF0`). Qualquer outro modo = `eval` falha (al=0).
  Esse bloco `cmp ecx,1/3/4/5...12` se repete em praticamente todo eval (Distance, AddHate, ActorDPS, IsInDungeon).
- Argumentos: cada argumento é um objeto com `+0` e `+4`; `0x00A19BF0` converte para inteiro e `0x00A19C90`
  para float; `0x00A1D630` grava o resultado (int/float) na saída.
- Exemplos desmontados:
  - `ActorDPS` (eval 0x0061D870): `(int16 [ator+0xF0] / 100.0) * (int32 [ator+0xEC] + int32 [ator+0xE8])`,
    arredondado (0x00AD9B20). Constante 100.0 em 0x00F84BD8.
  - `Distance` (eval 0x0061E710): exige 2 argumentos; posição própria = floats `[ator+0x810]`/`[ator+0x814]`
    (os mesmos X/Y do bot, jog-04/05); `sqrt((x-a)^2+(y-b)^2)` (0x00AD9580 = sqrt). Sem divisão por 20 no eval:
    o argumento chega em unidade crua do mundo. [OBS]
  - `AddHate` (eval 0x00623280): com 2 argumentos; lê id do alvo e valor (negado se `args+4` byte != 0);
    chama virtual `+0xB0` do ator (é NPC?) e, se o contexto `+0xC8` não é 0, chama virtual `+0x15C(alvo, valor, 2)`.
    Ou seja, só funciona em NPC no servidor; no cliente (cliente-lado, ctx+0xC8 = 0) vira no-op. [INF]
  - `IsInDungeon` (eval 0x00625C70): checa o modo, chama virtual `+0xA8` do ator, resolve 0x006E1F90 e devolve
    `[x+0x40]` ou `[x+0x44]` conforme o tipo de cena.
- Dois sufixos úteis: classes `*Clt` do nome (ex. `PosCheckClt`, `HelpEntryWait`, `UiShow`, `PlaySound`) são só
  do cliente (UI/tutorial/som); as outras existem nos dois lados. A sintaxe é de chamada de função
  (`AddHp(10)`, `AddDmg(3,10)`, `If(...)`, `;` separa comandos, `$...$` embute expressão em texto de descrição).
- Famílias (nomes do construtor): Atributo (Add Str/Con/Dex/Wis/Hp/Mp/Armor/Dodge/Parry/CHit/Dmg/DeltaDmg...),
  Efeito (AddEffect, RemoveEffect, ToggleEffect, HaveEffect, GetEffectCount), Skill (SkillAddCdTime,
  SkillAddPreTime, SkillAddLoadingTime, SkillAddUseMp, SkillAddMaxTargetCount/Range, SkillAddTargetRadius,
  SkillAddDamage, SkillAddCriticalRate/Damage), Monstro (MonsterGetHp/Exp/Nimbus/DPS/Armor), Ódio (AddHate,
  AddHateRate, AddUltraHate, AddUltraHateRate, RemoveFromHateList), Regeneração (AddHpReg, AddHpRegEx, AddMpReg,
  AddMpEnergyReg, ...Rate), PK/assassinato (UserPkState, AddPk, GetPk, NoPKValue, BeMurderedEx, CanBeMurderedEx,
  GetMurderedState, GetMurderedCountEx, ForceMurderDead), Dungeon (IsInDungeon, IsInEctype, IsInScene,
  DungeonTeamLevel/Rank, AddDungeonTeamScore, AddUserDungeonScore, IsSameFactionInDungeon, IsInArena),
  Pet (PetLevel, PetLevelUp, CanFeed, CanReleasePet, CanRecallPet, AddSmallPetExp..., GetPetClose, AddPetClose),
  Pesca (FishingGetCurDayCnt), Montaria (Ride, UnRide, IsRide, IsRideHost, RideSpeedRate, MaAn*), Tempo
  (Now, Day, DayOfWeek, GetServerHour), Mundo (Distance, ObjectDistance, FindObject, Area, AreaPos).

## 3. Onde estão os scripts [OBS]

| arquivo no data.evp | formato | conteúdo |
|---|---|---|
| `local\common\table\effect.csv` | CSV UTF-8, 68 colunas, cabeçalho de tipos e nomes | 1.865 efeitos com fórmula (`expr`/`action`) |
| `local\common\table\effect.dat` / `skill.dat` / `npc.dat` / `item.dat` / `task.dat` | binário `CGameResTable*`, gravado cru (sem zlib) | tabelas serializadas, campos sem nome; começa com `00 00 <len> "CGameResTableXxx"` |
| `local\common\table\dungeon.csv` e `local\euramerican\table\dungeon.csv` | CSV | dungeons PvP/PvE (protect, husong, 3c, guildwar) com `CreatureEnterContidion` |
| `local\euramerican\table\ectype.csv` (nome `ectype.csv` em `common/table`) | CSV | as 28 instâncias de cave: nível, ponto de nascimento, ponto de saída, `Limit`, `MinChr`, `MaxChr` |
| `local\common\config\*.lua` | Lua 5.0 compilado (assinatura `1b 77 70 73`, formato da engine) | murder, battle, anti_robot, fishing, guild, pve, stall, concentrate... |
| `local\euramerican\config\*.lua` | idem | override do servidor internacional (anti_robot, battle, dungeon, item) |
| `local\server\*\table\**\ai\*.lua` e `common\table\npc.lua` | Lua compilado | IA por NPC (`CAI_<id>`) e por cena; callbacks `OnFirstBeAttacked`, `OnEnterBattle`, `OnLeaveBattle`, `OnRunaway`, `OnHpLower`, `OnDead`, `OnEnterView`... |
| `local\euramerican\language\*.csv` | CSV | descrições (skill_desc 668 linhas, effect_desc, item_desc, task_desc) com `$fórmula$` |
| `script\dungeon\*.lua`, `script\*npclocation*.lua` | Lua compilado | scripts das dungeons PvP e posições de NPC |

Lua compilado: dumpei constantes com `scripts/regras_luac.py` (heurística: strings 0x04 e doubles 0x03).
Não decodifica o fluxo, só as constantes na ordem do arquivo; por isso valores booleanos e a associação
chave-valor são inferidos pela ordem.

Colunas de `effect.csv` que importam (índice: nome interno): 11 `m_pEffectEndAction`, 12 `AttackDisappear`,
14 `MoveDisappear`, 15 `DieDisappear`, 32 `Benefit`, 33 `TargetType`, 38 `TargetCount`, 39 `TargetRange`,
40 `TargetRadius`, 41-44 `BeforeLoading*` (temporárias; é onde ficam `AddMove(-1)`, `AddHate`), 45 `LoadingTime`
(ms), 46 `LoadingCount`, 47 `LoadingPeriod`, 48-51 `Loading*`, 52 `CriticalRate`, 53-56 `Launch*`.
Convenção observada: `AddMove(-1)` e `AddAtt(-1)` são contadores de bloqueio (atordoamento = os dois), `AddBeAtt(-1)`
= não pode ser atacado.

Ordem dos campos de skill/efeito dentro do `.dat` (visto como strings em .rdata 0x00E8E600 a 0x00E8F400, a
lista de nomes que o loader registra, em ordem inversa de declaração): `SkillType, SkillParty, SeriesIndex,
SkillCareer, SkillCamp, StudyCondition, StudyNeedKungfu, UseMp, AddCondition, SkillMaxLevel, IsPassive,
IsStopAttack, IsLineupSkill, ActiveLevel, ReleaseCondition, DamageMin, DamageMax, CDTime, IsRepeat,
PublicCDTime, TypeCDId, RealDmgTime, ReleaseType, GroupType, TargetType, Benefit, TargetCondition,
GroundTargetCondition, TargetRadius, TargetLineLength, TargetLinewidth, FanShapedDegree, PreTime, LoadingTime,
LoadingCount, LoadingPeriod, PushDelayTime, ExecuteMissRate, ExpressionMissRate, BreakType, TargetCount,
TargetRange, Launch*/Loading*/BeforeLoading*.` Isto é a lista de colunas de skill [OBS], mas os valores só saem
com o loader (não decodifiquei `skill.dat`).

## 4. Fórmulas e regras extraídas

### 4.1 Cura e regeneração [OBS, de skill_desc.csv]
- Healing Spell (309): cura `HealPS(MWLev(309))*1.5+20`; Cure Spell (310): `(HealPS(MWLev(310))*1.5+20)/5` a cada 2 s
  por 10 s; versões melhoradas multiplicam por `(1+SkillLevel*0.06)`. Revive Spell (311): cura `PartyHP(MWLev,3)*0.3`
  ao reviver. `HealPS` é `CExpr_GetHealPerSecond` (eval 0x00604A40). Coincide com os 678/135 do doc do bot.
- Purple Crystal (318): chance de reviver `MWLev(318)*0.5 %`; melhorada `+SkillLevel(350)*4 %`.
- Born of Fire (Saddle, 711): chance de 20% de disparar o reviver; recarga de 5 min depois de disparar; não
  funciona em nome vermelho; exige montaria +10.
- Wind Controlling (709): +30% de velocidade por 30 s; montaria +6 ou mais.
- Break Soul (714): reduz 2000 de defesa física e 500 de defesa de todos os atributos, dura 60 s; exige montaria +12.
- Thorn Totem (1417..1434, níveis 1 a 5): até 5 inimigos, dano `ActorDPS*(0.5+0.1*(n-1))+(300,325,355,390,430)`,
  lentidão de 30% a 70% por 4 s.
- Thorn Crack (603): dano `ActorDPS*1.5` mín/máx, lentidão de 50% por 5 s (melhorada: `50+nível*5`%). Eagle Swoop
  (615): `ActorDPS*3`, recarga maior. Poison Thorn (515): lentidão de 50% por 5 s.

### 4.2 Atordoamento, invulnerabilidade, ódio [OBS, de effect.csv]
- Atordoamento e congelamento: `AddMove(-1);AddAtt(-1)` (efeitos 31, 37, 223, 225, 401, 402, 414, 421, 502...);
  congelar sem atordoar: só `AddMove(-1)` (211); silêncio: só `AddAtt(-1)` (269, 274).
- Imunidade: `AddBeAtt(-1)` nos efeitos 2072 "Revive Protection" (20 s, some ao atacar), 2094 e 2207 "Revive Weak"
  (10 s e 30 s, também `AddMove(-1);AddAtt(-1)`, só arena), 7630 "Revive Punishment" (10 s), 2110 "Invincible"
  (`EffParam1` s, arena). Qual deles o jogo aplica ao reviver NÃO foi confirmado.
- Ódio: `AddHate(alvo, valor)`: 428 e 1001 forçam ataque ao próprio (5.000.000 e 500.000), 8029 tira 5.000.000, 8030
  dá 5.000, 12101 dá 100. `AddHateRate(-0.5)` reduz 50% (713, 5000), `AddHateRate(1,0)` dobra (7621, 8139).
  `AddUltraHate(EffParam1)` soma ódio por skill de suporte (427 "Compassion", 606, 1240, 7721=4000, 12010=2400)
  e `AddUltraHate(-EffParam1)` tira (525, 8222). Ódio é lista por mob (`AddHate`, `RemoveFromHateList`).
- Teleporte por efeito: `Teleport(x,y,cena)` (12 efeitos, ex. 2723 "Disguise", 9969..9978, 10222/10270).

### 4.3 Distância, alcance, recarga
- `Distance` e `ObjectDistance`: euclidiana em unidade crua (sem divisão por 20 dentro do eval). Alcance de skill é
  campo `TargetRange` (WORD) do `.dat`; recarga é `CDTime` e `PublicCDTime` (recarga pública compartilhada),
  `TypeCDId` agrupa recargas por tipo. Modificadores de talento/anel: `SkillAddCdTime`, `SkillAddPreTime`,
  `SkillAddLoadingTime`, `SkillAddUseMp`, `SkillAddMaxTargetRange` (usados em skill_desc ex. 2604: "reduz o cooling em
  `SkillLevel(252)*2` s"). A UNIDADE de `TargetRange` frente à unidade `u` do bot NÃO está medida.

### 4.4 PK e assassinato [OBS, dead_punish.csv e murder.lua]
- `Murder_Enable`, `Murder_BeMurderedCountPerDay` = 3, `Murder_ApplyMinLevel` = 10, `Murder_BeMurderedMinLevel` = 20,
  recompensa de assassinato entre 10.000 (`Murder_RewardMinMoney`) e 10.000.000 (`Murder_RewardMaxMoney`) de moedas
  (ordem das constantes do bytecode; a associação chave-valor é [INF]).
- `battle.lua`: `PkPunish_GoldRate` 0/10/20, `PkPunish_ExpRate` 2/8, `DeBuffWeakTime` = 30000 ms,
  `Ectype_MinRiderLevel` = 7, `PkAreasID` = 144,145,155 (só no common; no euramerican não existe).
- `dead_punish.csv` (por estado PK: branco, amarelo, vermelho), colunas exp;nimbus;dinheiro:
  PK 0/4;4;10/10;10;20, skill (reviver por skill) 1;1;0 em todos, auto (reviver automático) 2;2;0, assassinato
  0.5;0.5;0/5, assassinato-ex 1;1;0. `dead_punish.ini` dá a escala (Skill 1, Auto 2, PK 5, Murder 1). A unidade
  (por cento do nível?) é [INF].

### 4.5 Dungeon e instância [OBS, ectype.csv, game_config.lua, dungeon.lua]
- `ectype.csv`: 28 linhas, colunas `ReqLev, BornPos, ExitPos, ExitScene, ReqItem, Limit, MinChr, MaxChr, EnterContidion`.
  Todas têm `Limit = 5`, `MinChr = 0`, `MaxChr = 5`. Cabeçalho do `Limit`: "分钟 空转时间" (minutos de tempo ocioso).
  `SceneResID` bate com o "número da cave" do bot: 2 Cloud Snake (nível 15), 3 HH (nível 25, nasce em (55,33),
  sai em (-343,-289)), 8 BC (nível 45, nasce (423,53), sai (1395,-630)), 18 CWC (nível 65, sai (1655,1008)),
  19 Bamboo Valley (nível 10, nasce (672,29), sai (398,181)), 26 (nível 15). Nível de entrada de todas: ver tabela.
  Cena 15 (Wenzhudong, nível 60) exige `GetItemCount(4178)>=1` (item de entrada). Cena 13 Qixingtai (nível 55) tem
  eventos `OnEnterBattle/OnLeaveBattle/OnTimer`.
- `game_config.lua`: `MaxEctypeNum` 200, `UserCreateEctypeNum` 10, `MaxEctypeExistTime` 720, `NpcAssignRate` 1, `TeamExp`
  bônus por tamanho de time 1.05, 1.1, 1.15, 1.2 (2 a 5 membros; a correspondência 2->1.05 é [INF] pela ordem).
  O doc do bot já cita esses 4 e a leitura "200/10/720/1" como inferida.
- `dungeon.lua` (euramerican): nível mínimo para criar time de arena 15, até 10 membros, bônus semanal.
- Ectype scripts: `ectype_mgr.lua`/`ectype_class.lua` (Lua): `CEctype13` troca de posição de criaturas quando os
  NPCs 4613/4614 entram em batalha, `CEctype15` faz NPC 4840/4837 e sorteio 66% de spawn (4859/4860/4861). É só
  lógica dessas duas instâncias.

Tabela completa de cave [OBS]: `dados/evp/local/common/table/ectype.csv` (colunas ID, SceneResID, ReqLev, BornPos,
ExitPos). Exemplos: cena 2 nv15, 3 nv25, 8 nv45, 10 nv35, 13 nv55, 15 nv60, 18 nv65, 19 nv10, 26 nv15.

### 4.6 Pesca, anti-robô, pet e outros [OBS]
- `fishing.lua`: áreas de pesca 90..96, `FishingLastTime` 15000 ms, `ShowFishLastTime` 1000, `OneDayMaxFishingCnt` 99,
  `MaxFishingExp` 2100, tabela de exp por nível 75/225/450/750/1125/1575/2100; nível de pesca sobe a cada 10 níveis
  de personagem (1, 10, 20, ..., 70).
- `anti_robot.lua` (common): `MaxAskCount` 3, `AskInterval` 30 a 60, `AnswerTimeLimit` 180 s, `LockDuration` 10 (min),
  bloqueio/expulsão (`BlockAccount`, `KickUser`) por erros diários 3/360/2880. Override internacional: `Version 2`,
  `AskInterval` 15 a 60, `AnswerTimeLimit` 300 s, `LoginAskFlag`, `AutoAskFlag`. UI: `frmAntiRobotEx` (4 checkboxes
  `ckb1..ckb4`, botão Ok, `uiAntiRobotGetData`, `uiAntiRobotAnswer`), alerta `frmAntiRobotAlertEx.btHint` piscando,
  e a janela `frmLockUserEx` (motivo e tempo restante) com os eventos `EVENT_AntiRobotRefreshQuestion`,
  `EVENT_LockUser`, `EVENT_UnlockUser`. Valores dos flags booleanos não decodificados (ordem de constantes).
- `stall.lua`: nível mínimo de barraca 10, `MinStallInterval` 80, `CanBuyWhenStall` 0. `consign.lua`: 3 anúncios/dia,
  nível 15/30. `concentrate.lua`: `OpenFlag` 0 (concentração desligada), nível 30, `ConcentrateMinLev` 30.
  `guild.lua`: nível máx 10, criação 500.000, capacidade 40/55/70/85/100/115/130. `relation.lua`: +3000 intimidade/dia.
  `chat.lua`: `Frequency` 0, 60, 1800 (limite de chat mundial). `pve.lua`: evento PVE a cada dia (19h e 21h, 7260 s).
- Pet: `CExpr_CanFeed`, `CanReleasePet`, `CanRecallPet`, `CanPetLevelUp`, `AddTiredValue`, `AddPetClose` existem; o
  limite da regra (felicidade 1 por 10 min) NÃO está nas expressões.

### 4.7 IA de monstro (VCAIObject, CAIMonster, VCFsm)
- Classes: `CAIObject` (vtable 0x00EA1694), `CAIMonster` (0x00EA19DC), `CAICombatantPet`, `CAINonCombatantPet`,
  `CAIPlant`, `CAIDoor`, `CAIDefendTower`, `CAIUnderling`, `CAICommonNpc`, `CAINull` e `CFsm` (0x00EA12DC, 6 virtuais).
  `CAIMgr` (16 virtuais) gerencia. `ai_cmd_info.csv` define as 7 ordens de IA com prioridade de execução/fila:
  `AI_Attack` 4/4, `AI_MoveTo_XX` 3/3, `AI_Follow` 4/4, `AI_MoveTo` 1/1 (só executa ela), `AI_Funk` 5/5, `AI_Bus` 6/6.
- Parâmetros por NPC (nomes dos campos do `npc.dat`, vistos em .rdata 0x00E90EEC.. e ordem): `npcId, AIType, AIScript,
  Circle, Date, IsBoss, IsActive, IsPatrol, BornAlwaysDefinePos, ViewRange, ControlRange, MoveRange, Courage,
  IsDefaultPatrol, LifeCycle, IsCyclicPatrol, EscapeDistance, FollowDistance, PatrolPath, Underling,
  UnderlingFollowDistance, SpecialEvent, RelatedNpc, TriggerUpdateEvent, BornPoseTime, MinusFreeseTime`. Estes são
  o equivalente do "leash" (`MoveRange`), da visão/aggro (`ViewRange`, `IsActive`), da coragem (`Courage`, quando
  foge, callback `OnRunaway`) e da fuga (`EscapeDistance`). VALORES por mob não extraídos (campos no binário sem
  nome; falta o loader).
- Scripts: `local/server/common/table/npc.lua` define `CAIObject` com callbacks `OnFirstBeAttacked, OnEnterBattle,
  OnLeaveBattle, OnRunaway, OnHpLower, OnRecvDamage, OnDead, OnEnterView, OnLeaveView, OnArrive, OnArrivePoint,
  OnSpecialState, OnUpdate, OnBeCaptured...` e ~250 classes `CAI_<npcId>` (bosses e missões). `OnLeaveBattle` do
  chefe é onde o servidor reseta. `ciyunsihuanxidian.lua` (HH): `CAI_264.OnDead` cria o NPC 5470 em (531,113).
- Respawn: `reborn_<cena>.csv` lista por cena as áreas e pontos de reviver (HH: áreas
  `0 -5 258 256` e `244 -46 621 293`, ponto (55,31)) e `nNpcRebirthType`. `npc_rebirth.dat` guarda os tempos de
  renascimento (não decodificado).

## 5. Comparação com docs/REGRAS-DO-JOGO.md

### 5.1 Regras NOVAS (não estão no doc)
1. Tempo ocioso de instância = 5 min por cave (`ectype.csv Limit = 5`, "空转时间" minutos), igual para as 28 caves. [OBS
   o valor; INF que o motor o usa assim]. Consistente com a medição do doc (prazo da vaga entre 2,4 e 5,8 min).
2. Cada cave aceita 0 a 5 personagens (`MinChr 0`, `MaxChr 5`). Time maior que 5 não entra junto. [OBS]
3. Nível de entrada por cave está na tabela (a tela e o servidor recusam abaixo disso, mensagem
   `ecypt_enter*` em `EnterError*`). Isso explica o "não vem resposta nenhuma" abaixo do nível. [OBS tabela; INF causa]
4. Anti-robô: o servidor pergunta (4 caixas de seleção) a cada 30 a 60 min na versão comum e 15 a 60 na
   internacional, com prazo de 180 s (comum) ou 300 s (internacional); errar bloqueia a conta (10 min, 60 min,
   depois expulsa/bloqueia a conta), `MaxAskCount` 3. [OBS config; INF que o servidor oficial usa estes valores]
5. Born of Fire (Saddle) só dispara com 20% de chance, recarga 5 min, não vale em nome vermelho. Purple Crystal tem
   chance `nível*0,5 %`. [OBS descrição]
6. Break Soul: -2000 defesa física e -500 defesa de atributos por 60 s. A recarga NÃO está na descrição. [OBS]
7. Efeitos de morte/reviver: Revive Protection (invulnerável 20 s, some ao atacar), Revive Weak 10/30 s,
   Revive Punishment 10 s. [OBS efeito; INF qual é aplicado]
8. Perda de experiência ao reviver: por skill 1, automático 2, PK 4/10 (amarelo/vermelho), assassinato 0,5. [OBS
   tabela; unidade INF]
9. Assassinato: exige nível 10 para aplicar e 20 do alvo, no máximo 3 vezes por dia por alvo. [OBS]
10. Estados de controle são contadores (`AddMove(-1)`, `AddAtt(-1)`, `AddBeAtt(-1)`): vários atordoamentos se somam
    e só saem todos juntos. [OBS texto; INF a soma]
11. Ódio: existem taunts de ódio fixo (5.000.000), redução (-50%), dobro (x2) e ódio por cura/suporte
    (`AddUltraHate`). Cura da Fada gera ódio (`AddUltraHate` 427/606/1240...). Confirma, com mecanismo, o que o
    doc diz sobre a Fada fraca puxar mobs ao curar. [OBS efeitos]
12. Thorn Totem: dano, número de alvos (5) e lentidão por nível. [OBS]
13. `Ectype_MinRiderLevel` = 7: montaria nível 7 para entrar numa instância (battle.lua). [OBS constante; INF o uso]
14. Pesca: 15 s por lance, 99 por dia, áreas 90 a 96. [OBS]

### 5.2 Regras que CONTRADIZEM ou pedem ajuste no doc
- Linha 219: "com todos do time FORA, a instância fica aberta só 1 minuto". O dado de tabela é 5 min de ociosidade e a
  própria medição (2,4 a 5,8 min) cabe nos 5 e não nos 1. O "1 minuto" pode ser o aviso de 60 s de expulsão
  (linha 218), outro mecanismo. Sugerir: registrar 5 min como ociosidade da instância e 60 s como expulsão ao
  desfazer o time. [INF, não medido]
- Linha 222: o WBOT espera 65 s fora (sem time) para reabrir a instância. Se a ociosidade é 5 min, 65 s não reseta.
  Contradição possível, ainda a medir. [INF]
- Linha 249: Purple Crystal "dá por 20 minutos uma chance de reviver". A descrição diz chance `MWLev*0,5%`; os 20
  minutos de duração não aparecem na descrição (podem estar no efeito). Não contradiz, só não confirma.
- Linha 248: "a Saddle skill revive no lugar sem perder Exp". A descrição traz só 20% de chance: não é garantido.
  O bot que espera a caixa da Saddle depois de morrer deve tratar ausência como normal (80%). [OBS descrição]
- Linha 45: "Break Soul, recarga de 1 minuto, veio do Raaski". A descrição dá 60 s de DURAÇÃO, não de recarga. Pode ser
  que a "1 minuto" que se lembra seja a duração. Recarga não achada. [INF]

## 6. Em aberto
- Decodificar `skill.dat`, `npc.dat`, `effect.dat`, `item.dat` (formato de campos sem nome). Precisa do loader
  `CGameResTableSkill/Npc/Effect` (serialização por tipo: tags 0x17 int/float, 0x18 string).
- Valores por mob de `MoveRange`, `ViewRange`, `Courage`, `IsActive`, `EscapeDistance` (leash e aggro) e tempos de
  `npc_rebirth.dat`.
- Recarga e alcance de skill por id (`CDTime`, `PublicCDTime`, `TargetRange`) e a unidade de `TargetRange`.
- Se o servidor oficial usa os mesmos parâmetros de `anti_robot.lua`; ao vivo não se testou.
- Qual efeito de Revive aplica; o que dispara `OnLeaveBattle` do chefe da HH.
- Cobertura: li o eval de apenas ~6 classes `CExpr_*` das 390. As demais ficam pelo nome e pelo uso nas tabelas.

## 7. Arquivos gerados (em Descobertas/)
- `scripts/regras_expr.py`, `regras_evp.py`, `regras_extrair.py`, `regras_extrair_raw.py`, `regras_luac.py`,
  `regras_csv.py`, `regras_linha.py`, `regras_effect.py`, `regras_desc.py`, `regras_str.py`, `regras_strrange.py`,
  `regras_find.py`, `regras_hex.py`, `regras_raw.py`.
- `dados/regras_expr.tsv` (390 classes), `dados/regras_evp_lista.txt` (34.356 entradas do data.evp),
  `dados/evp/` (722 arquivos extraídos), `dados/evp_raw/` (6 tabelas binárias).
