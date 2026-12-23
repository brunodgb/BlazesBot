# Colunas sem nome nas tabelas .dat (client.exe 6403)

Somente leitura de arquivos. Nenhum acesso ao jogo vivo. Nomes por tabela: `dados/tabelas/dat/_nomes_extra_<t>.tsv` (gerado por `scripts/colnome_gerar.py`).

## Método
1. Loaders CSV do exe (npc 55CD20, item 556EC0, skill 555510, subobjeto 54D2F0/54F710, effect 5561D0, task 55F9E0, model 5415F0, npc_rebirth 56BE50) extraídos para blocos nome -> deslocamento (`scripts/colnome_loader.py`).
2. Casamento coluna sem nome x bloco do loader (`colnome_casar.py`). Subobjeto `SReleaseParam` fica em K diferente por registro: skill 0x168, effect 0x74, item 0x33C. Colunas d1/d4/str/float = K + membro; colunas expr/exprs = só o membro (sem K).
3. Cruzamento com dados: ids em outras tabelas, perfis de valor, comparação com nomes conhecidos.

## Achado principal
Courage, MoveRange, ViewRange, ControlRange, IsBoss, IsActive, PatrolPath, FollowDistance, EscapeDistance, IsPatrol, LifeCycle, Circle (respawn) NÃO são colunas do `npc.csv`. São do loader `npc_rebirth.csv` (0x56BE50, serializer 0x56B340). Decodificado em `dados/tabelas/dat/npc_rebirth.csv`: 5477 registros, chave npcId (5450 existem em npc), 146 IsBoss, 76 com Underling, 1367 SpecialEvent, 508 PatrolPath. Offsets (struct): 04 npcId, 0C AIType, 28 AIScript, 44 Circle, 48 Date, 64 Faction, 68 IsPatrol, 6C IsActive, 6D IsBoss, 70 ViewRange, 74 ControlRange, 78 MoveRange, 7C FollowDistance, 80 Courage, 84 EscapeDistance, 88 LifeCycle, 8C Underling, 98 SpecialEvent, A4 RelatedNpc, B4/B5/B6 OnEnterView/OnLeaveView/TriggerUpdateEvent, B8 MinusFreeseTime, BC BornPoseTime, C0 PatrolPath.
Também: `npc_skills.csv` (Skills 0x98 e PetSkills 0xA4 do npc, 1586 entradas; Skills = probabilidade 0..1; DefaultAttack bate com skill.ID em 99%).

## OBSERVADO (confirmado por loader/disasm + dado)
- NPC: `f_0008` = Type bruto do CSV (o `Type`@0x10 é derivado). `f_00B4..f_00C4` = elemArm[0..4]. `f_00DC` = Exp inteira (o `Exp`@0xE8 é float sempre 0). `f_0220..f_0260` = EffectResist[1..16]. Func (vecstr), Foods.
- Skill: `f_01F8` CDTime; `f_01B0_2`/`f_01B4_2` = LoadingCount/LoadingPeriod; TargetType, Benefit, Special, Special2, BreakType nos sítios 554D54/6E/88/A2/E15.
- Effect: `f_00BC` LoadingCount, `f_00C0` LoadingPeriod (ms), `f_0248` flag.
- Item: m_Type (rec+8), m_WeaponType (+0x14), m_UseType (+0x114), DefaultColor (+0xA28), LoadingTime/CDTime exprs, LoadingCount.
- Task: lev, dif, once, day_num, day_rate, accept_min/max_lev, time_limit, rate, mask, accept_req (offsets do loader).
- Model: name, e os campos do loader.

## INFERIDO
- 12 slots de ação (exprs) em skill/effect/item, membros 0x1A4..0x1D0, ordem do loader: BeforeLoading{Self,Target,TmpSelf,TmpTarget}, Loading*, Launch*. Evidência de conteúdo (AddHp em LaunchTarget, AddEffect/Ride em LaunchSelf). Em effect, `f_01AC` (1041 linhas de AddMove/AddArmor/AddHpReg) cai no slot BeforeLoadingTmpSelf: nome estranho.
- Duration do effect = `f_0044` (ms; 244 = 3 h). Item `f_0538` TypeCDId. NPC `f_02A0/02A4` (Coor y/cena), BloodColorBound, listas de task/life skill, subobjeto de item (K+membro) por equivalência com skill.
- Quase todo campo de graph_* (pose, effect, missile).

## Nomes existentes duvidosos
- Skill/effect/item `LoadingTime` @ d1 (K+0x1D4): é flag 0/1 (loader 0x54DA07), não o tempo. O tempo real está nas exprs `f_0040`/`f_0044`.
- Skill `LoadingCount`/`LoadingPeriod` nomeados em exprs 0x1B0/0x1B4: errados. Reais: `f_01B0_2`, `f_01B4_2` (membros 0x48/0x4C). Em 0x1B0/0x1B4 ficam slots de ação (LoadingSelf/BeforeLoadingTmpTarget conforme a ordem).
- NPC `Exp`@0xE8 é sempre 0; o valor real é `f_00DC`.

## DESCONHECIDO
- Skill: `f_016C/016D/016E` (flags, 016E=1 em 1133/1503), `f_d4_5551DF`, exprlist 555302/30C/316/320/362 (provável StudyCondition), `f_vecD_5554BE`.
- Item: `f_0340..0342` (flags membros 4-6), `f_0062..64`, mapeamento exato de `f_expr_51AE73_2..6` (5 armaduras elementais).
- Task: `f_0008` (11..100, 55 valores, fora de qualquer loader), grupos de recompensa `5129B0*`/`5129CC*`/`51826F*`/`518293*` (nomes reward_fix/reward_select/party_reward/kill_npc/get_item prováveis, não mapeados).
- Npc: `f_0264..f_0298` (14 dwords sem coluna CSV, parecem lixo de memória). Courage e BornPoseTime em npc_rebirth têm semântica inferida.
- Model: quase tudo zero/constante.

## Limites
- Nada testado ao vivo. Estruturas de serializer não lidas: effect `004A2300.c`.
- Confiança INFERIDO em offset de subobjeto depende de K medido (skill-effect = 0xF4, item-skill = 0x1D4, coerentes).
