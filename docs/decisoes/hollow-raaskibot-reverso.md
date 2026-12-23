# Hollow: de onde vem, no RaaskiBot

> **Fonte:** `D:\Versoes do Bot\FaustoBot\docs\hollow-lw.md` e
> `src/MFXBot.Core/Caves/HollowBot.cs`. O FaustoBot fez a engenharia reversa do
> RaaskiBot (Ghidra, 16 a 29/10/2026; log da janela e posição das contas ao vivo,
> 14 e 18/10/2026), montou o bot a partir dela e o testou no jogo
> (`CONTINUAR-NO-CLAUDE-CODE.md`, seção 7.2). Este caderno guarda só o mapa entre
> as funções do RaaskiBot e a rotina. O que a rotina faz e as decisões do porte:
> `docs/decisoes/hollow.md`.

## Funções

| RaaskiBot | Papel | No FaustoBot |
|---|---|---|
| `FUN_0046ebac` | a rotina inteira, etapas de 0 a 12; a etapa fica em `+0x3F0` | `HollowBot.MainLoop` e `HollowRun` |
| `FUN_004a42a4` | Laurel e LW (etapas 8 a 11) | `HollowBot.Lw` |
| `FUN_0049f528` | preparo em Stone City | `CaveKit.StonePrep` |
| `FUN_004a0680` | Courage Merchant, com `exchangeSb` | `HollowBot.CourageExchange` |
| `FUN_004a1d8c` | conversa de quest conferida (`Correct quest!`, `Incorrect quest! Trying again...`, `Ok I gotta keep moving...`) | `QuestTalker` |
| `FUN_0049275c` | procura e mata o alvo pelo nome | `HollowBot.KillBoss` |
| `FUN_00493a34` | limpeza dos mobs | `HollowBot.ClearMobs` |
| `FUN_00492fb0` | kite a 16 m do chefe | `HollowBot.Kite` |
| `FUN_004a2b68` | cura da fada até o "ready" | `HollowBot.FairyHeal` |
| `FUN_004a36a4` | `Checking team hp` | `HollowBot.CheckTeamHp` |
| `FUN_0048399c` | andador de rotas; espera a líder nos nós 1 a 11 da `toHollow` | `RouteWalker` e `HollowBot.FollowLeader` |
| `FUN_004a1708` | WaitForTeamSync | `TeamCoordinator` |
| `FUN_004a3f40` | GetReady | `TeamCoordinator` |
| `FUN_0047aec8` | exceção de cave, `System: Pathing exception!` | `HollowBot.Guard` |
| `FUN_00595308` | Start da líder: acerta os membros (`[X] is not in the char list. Skipping.`) | `BotManager.ClaimHollowTeam` |
| `FUN_00497a44` | a líder prepara o BC (`startBc`) | `HollowBot.MainLoop` |

## Etapas vistas nos logs

Em `Waiting for team to be at state: N`: 2 `AT MDV`, 3 `AT CLEAR`, 4 `AT SSC`,
7 `LW AT STONE`, 9 `LW_AT_LAUREL`, 10 `LW_AT_LW`, 11 `LW AT MDV - TURN IN`. A 8
(`LW_AT_STONE -> LAUREL`) e a 12 (Super Skill) são gravadas, mas não têm espera do
time.

## Chaves do script

| chave | significado |
|---|---|
| `memberType` | `leader` ou `member` |
| `teamMembers` | na líder, os membros; no membro, o 1º nome é a líder |
| `hollowRun` / `hollowRunTimes` | faz o Hollow / quantas runs |
| `lwRun` | faz o LW |
| `superSkillQuest` | faz a quest de Super Skill |
| `exchangeSb` | troca a Soul Bell no Courage Merchant |
| `kiteMode` | luta do `hollowKite` |
| `weakChar` | espera sentado em `hollowWeakChar` (`I won't attack.`) |
| `fairyHealOnly` | a fada só cura |
| `hollowSafeHp` | HP mínimo do time antes do chefe (padrão 100) |
| `autoResetState` | zera etapa e run no Start |
| `startBc` | encadeia o BC ao terminar |
| `currentState` / `currentRun` / `shouldDeliverHollowQuest` | progresso gravado para retomar |
