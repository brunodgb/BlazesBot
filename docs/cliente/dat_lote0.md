# dat lote 0: colunas nomeadas das 6 tabelas decodificadas

Somente leitura de arquivos (CSV + client.exe). Nada tocado no jogo vivo.
Arquivos: `dados/tabelas/dat/_nomes_<t>.tsv` (nomes vindos dos leitores de CSV do exe, ja existiam), `_nomes_extra_<t>.tsv` (nomes dos campos que o leitor nao nomeia, com confianca e evidencia), `<t>_nomeado.csv` (novo; gerado por `scripts/colnome_csv.py`, nao sobrescreve `<t>.csv`).

Regra do nomeado: coluna `f_XXXX` com entrada em `_nomes_extra` troca pelo nome (texto entre parenteses cortado; duplicata vira `Nome_f_XXXX`). Entrada DESCONHECIDO fica como `f_XXXX`.

| tabela | colunas | renomeadas pelo extra | `f_XXXX` restantes |
|---|---|---|---|
| item | 211 | 39 | 78 (+ varias `f_d4_*`) |
| skill | 139 | 30 | 14 |
| effect | 148 | 22 | 81 |
| task | 103 | 4 | 4 (+ `f_d4_*`) |
| npc | 154 | 30 | 26 |
| model | 41 | 8 | 0 |

Confianca no total do extra: 58 CONFIRMADO (leitor/disasm + dado), 106 INFERIDO (perfil de valor), 13 DESCONHECIDO. Leia a coluna `confianca` antes de usar um nome.

## item (10.263 registros)
- Configura todo item do jogo: equipamento, consumivel, material, quest item.
- Colunas-chave (OBSERVADO): `m_Type` (0..338, categoria), `m_ItemLevel`, `m_EquipNeedLevel`, `m_bCanTrade/CanShop/CanDrop/CanDelete/CanBank`, `m_MaxCount` (pilha), `CDTime`, `TargetRange`, `m_pEquipCondition/Action` (expressoes).
- `Name` vem VAZIO no `.dat` (texto em outra tabela de strings, nao achada).
- Linhas reais: ID 684 type 6 lvl 52, trade 1; ID 12815 type 3 lvl 78, trade 0; ID 6507 type 183 lvl 0, pilha 200.
- Bot: decidir o que vender/guardar/largar (`m_bCanTrade`, `m_bCanShop`, `m_Type`, pilha) sem depender de imagem. INFERIDO: o mapa `m_Type` -> categoria ainda precisa ser provado ao vivo.

## skill (1.503 registros)
- Cada skill: custo, recarga, alcance, alvo, tempo de conjuracao, efeitos disparados.
- Colunas-chave: `CDTime` (ms, recarga propria), `PublicCDTime` (recarga global, ms), `LoadingTime`, `PoseTime`, `UseMp` (expressao), `TargetRange`, `TargetCount`, `IsPassive`, `SkillMaxLevel`, `LoadingCount/LoadingPeriod` (canalizacao), `DamageMin/DamageMax` (expressoes).
- Linhas reais: ID 1874 CD 30000 alcance 300 alvos 5 publico 1000; ID 1270 CD 5000 alcance 40 publico 1000; ID 223 CD 5000 alcance 300, UseMp = expressao `PartyDPS`/`MWLev`.
- Bot: tabela de recarga/alcance/custo por skill para a rotacao e a "skill pronta por memoria". INFERIDO: unidade de `TargetRange` (mesma escala de `AttRange` do NPC); nao medido ao vivo.
- `LoadingTime_f_0040`/`LoadingTime2` sao INFERIDOS (membros 0x40/0x44), nao confirmados.

## effect (1.864 registros)
- Buff/debuff/dano periodico: o que a skill ou item aplica no alvo.
- Colunas-chave: `m_Type` (tipo do efeito; costuma igualar o ID), `m_Level`, `m_DeBuffWeakType`, `Duration`, `LoadingCount/LoadingPeriod` (ticks e periodo em ms), `m_pAddCondition`, `m_pEffectEndAction`, `Launch*/Loading*` (expressoes), `m_pTrigger_*` (gatilhos em ataque, critico, morte, esquiva), `Icon`, `m_bHide`.
- Linhas reais: ID 8018 type 8012 lvl 1 ticks 2; ID 12024 type 10282 lvl 1; ID 2048 type 2048 lvl 1.
- Bot: ligar id de buff lido por memoria a significado (`Icon`, `m_bHide`, tipo); saber duracao esperada. 81 colunas seguem `f_XXXX` (expressoes sem nome no leitor).

## task / quest (2.219 registros)
- Cada quest: nivel, repeticao, janela de nivel, NPC relacionado, requisitos.
- Colunas-chave: `lev`, `dif`, `once` (so uma vez), `day_num` (vezes por dia), `accept_min_lev/max_lev`, `time_limit`, `related_npcid/related_npcnum`, `mask`, `accept_req`, `MSG_TASK_LEV_SHOW`, `desc`, `talk_pre` (textos).
- Linhas reais: ID 358 lvl 77 once 1 niveis 77..99; ID 477 lvl 25 day_num 3, min 23; ID 989 lvl 80 day_num 1.
- Bot: filtrar quests diarias (`day_num > 0`) por nivel da conta. A coluna `f_0008` ficou "desconhecido" (so 4 colunas `f_` sem nome, mas varias `f_d4_*` de objetivo/recompensa nao decifradas).

## npc (5.871 registros)
- Cada tipo de NPC/mob/boss: nivel, HP, defesas, modelo, resistencias.
- Colunas-chave (CONFIRMADO): `ID`, `Name`, `Lev`, `HP`, `MP`, `Dam`, `Dodge`, `Arm`, `ModelID`, `AttRange`, `AttSpeed`, `MovSpeed`, `DefaultAttack` (skill.ID), `Type/TypeBruto`, `EffectResist_1..16`, `elemArm_1..4`, `Coor/Coor_y/Coor_cena`, `DropType`.
- Parte dos nomes e `table_npc_<ID>` (texto placeholder; o nome real vem de outra tabela).
- `ViewRange`, `MoveRange`, `Courage`, `IsBoss`, `Circle` (respawn em s) NAO estao no npc.csv: estao em `npc_rebirth.csv` (chave `npcId`, 5.477 registros, 146 IsBoss). Ver `dat_colunas.md`.
- Linhas reais (HP maior entre IsBoss=1): ID 1314 lvl 76 HP 10.074.415 AttRange 80 MovSpeed 100, View 150 Move 200 respawn 10800; ID 31043 lvl 85 HP 8.076.105; ID 31027 lvl 83 HP 5.807.138.
- Bot: HP total e nivel do boss antes de entrar, lista de bosses por respawn, raio de ataque, resistencias para escolher skill. Unidade de View/Move/Att Range: INFERIDA (mesma escala de coordenadas do jogo), nao medida.

## model (2.527 registros)
- Aparencia e movimento: modelo, skins, arma, animacoes, raio de colisao.
- Colunas-chave: `name`, `dynamic`, `modelRadius`, `moveType`, `moveSpeed`, `deadModel`, `bornModel`, `weapon1/2`, `headIcon`, `modelScale`, `CameraPos`.
- Linhas reais: ID 3261 raio 15 vel 80 dead `eff_mon277_dead`; ID 7011 raio 15 vel 60 dead `eff_boss069_die`; ID 3885 raio 15 vel 100.
- Bot: ligar `npc.ModelID` ao nome do efeito de morte (`eff_bossNNN_die`) e ao `modelRadius` (raio do corpo para distancia de ataque). Pouco uso direto fora isso.

## Ainda DESCONHECIDO
- Nome de skill/item/npc em texto: tabela de strings nao localizada.
- 13 campos marcados DESCONHECIDO no extra; `f_XXXX` restantes na tabela acima (maioria expressoes de effect e flags de item).
- Nenhuma unidade foi provada ao vivo.
