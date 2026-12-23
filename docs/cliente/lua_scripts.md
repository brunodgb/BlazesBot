# Frente LUA (scripts): todo o Lua do cliente, extraído, descompilado e catalogado (21/12/2026)

Cliente `client.exe` ver.6403 e `data.evp`. Trabalho **estático**: nada foi lido de processo vivo, nada foi
executado, nada foi escrito no jogo. Marcas: **OBSERVADO** (visto no byte, no bytecode ou na desmontagem),
**INFERIDO** (deduzido, sem prova direta), **DESCONHECIDO** (não resolvido). Este relatório complementa
`lua.md` (a rodada 1, que olhou o lado C++: registro das 1.044 funções `ui*`); aqui está o lado dos **scripts**.

## 0. Resumo (o que mudou em relação à rodada 1)

1. **Todos os 489 scripts Lua do pacote foram extraídos e descompilados, 0 falhas.** Ninguém os tinha aberto antes:
   a rodada 1 só despejava constantes por heurística. Agora cada função tem corpo legível em
   `dados/lua/src/<caminho>.txt` (4,1 MB de bytecode, 135 telas de UI entre eles). OBSERVADO.
2. **O formato é o `luac` do Lua 5.0 padrão** com assinatura `1B 'w' 'p' 's'` e versão `0x10` em vez de `1B 'L' 'u' 'a' 0x50`
   (mesmos tamanhos de campo: op 6, A 8, B 9, C 9 bits, `double`, número de teste `3.14159265358979e7`).
   Traz **linhas, nomes de locais e nomes de upvalues**, por isso a descompilação sai com nomes. OBSERVADO.
3. **Anti-robô lido por inteiro**: tela, eventos, resposta (`uiAntiRobotAnswer(i)`, `i` = 1 a 4), escada de punição e
   a **sobrescrita do servidor internacional** (`euramerican`: `AutoAskFlag = 0`, `LoginAskFlag = 0`). Seção 6.
4. **Venda e compra no NPC, rolagem, loot, uso de item, reviver, entrada no jogo**: o roteiro exato que a própria
   UI do jogo segue, com a assinatura de cada função confirmada pelos scripts. Seção 5.
5. **Um achado de higiene:** `uiBusinessAddSaleItem` tem assinatura `(int)` e o jogo chama com **1** argumento
   (`objectId`); o bot chama com **2** (`npc, item`). Funciona porque os argumentos são lidos do topo da pilha
   (regra 2.1 do `lua.md`): o `npc` da esquerda é ignorado. Seção 5.1.
6. **264 eventos** e **326 constantes `EV_*`/`UI_*`** (260 com valor recuperado do exe, 66 definidas em Lua) catalogados.
7. Os scripts de servidor que vêm no pacote (IA de mob e de cena, tabelas de `area_*`, `npclocation`, `dungeon_base`,
   `npc.lua`) agora são legíveis. Seção 8. Úteis para saber **o que acontece quando um boss morre**.
8. **Não decifrado:** os 170 `ui/*.dat` (layout das janelas). Não são Lua nem XML visível; seção 3.4.

## 1. Método e limites

| passo | o que foi feito | arquivo |
|---|---|---|
| extração | `entradas()` + `_abrir()` (TEA + zlib, tipo 5) do leitor `grade_andavel.py`; entradas de tipo 1 saem cruas | `scripts/lua_extrair.py` -> `dados/lua/raw/` |
| leitura do bytecode | desserializador de `luac` 5.0 (cabeçalho de 22 bytes, função: fonte, linha, nups, params, vararg, maxstack, linhas, locais, upvalues, constantes, protótipos, código) | `scripts/lua50.py` |
| desmontagem | `lua50.py dis <arq>` (opcodes 5.0, constantes anotadas) | idem |
| pseudo-descompilação | `lua50.py src <arq>`: uma linha por atribuição/chamada, saltos como `goto Lpc`, nomes de locais do próprio bytecode | `dados/lua/src/**.txt` |
| catálogo | agregação por tela: handlers, eventos, chamadas `ui*`, widgets, SAPI | `scripts/lua_catalogo.py`, `lua_analise.py`, `lua_handlers.py`, `lua_md.py`, `lua_md2.py` |
| constantes | varredura capstone do registro de globais Lua do exe (`pushnumber`/`pushstring` + `setglobal`) | `scripts/lua_constantes.py`, `lua_constantes2.py` -> `dados/lua/ev_valores.tsv` |

**Validação (OBSERVADO).** (a) O leitor decodifica 489/489 arquivos até o último byte. (b) Valores de `anti_robot.lua`,
`fishing.lua`, `stall.lua`, `battle.lua` batem com o que `regras.md` tinha tirado por heurística
(`MaxAskCount 3`, `AnswerTimeLimit 180`, `FishingLastTime 15000`, `MinStallInterval 80`, `DeBuffWeakTime 30000`,
`Ectype_MinRiderLevel 7`). (c) As assinaturas `uiTaskAcceptTask(taskid, 1)`, `uiBusinessSale(npcObjectId)`,
`uiTeamInviteByName(nome)` etc., vistas nos scripts, batem com `lua_assinaturas.tsv`.

**Limites do pseudo-descompilador (para quem for ler `src/`):**
- Não estrutura `if/while`: a condição aparece como `if <cond> then goto Lxx end` e os alvos como `::Lxx::`.
  O sentido do salto é o do bytecode; leia "se X, pule".
- `and`/`or` viram cadeias de `if` + `goto`. `for` numérico: a linha `-- for i = ...` mostra `inicio-passo`
  (o compilador guarda `início - passo`); a variável é o registrador indicado.
- Chamada com vários retornos sai como `_tN = f(...)` e os valores seguintes como `_tN#2`, `_tN#3`...
- Chamada com número variável de argumentos sai com `...` no fim.
- Métodos: `obj:Metodo(args)`. `self` é o primeiro parâmetro das funções de widget.
- É **leitura**, não recompilável. Para dúvida de detalhe use `lua50.py dis`.

## 2. Inventário dos 489 Lua

| grupo | arquivos | tamanho | o que são |
|---|---|---|---|
| `ui/` | 132 | 1.832 KB | uma por janela (`frm_*`, `lay_*`, `chat_ex`, `shortcut_ex`, `system_menu_ex`) mais a base: `api_global`, `default_theme`, `default_hint`, `lastscript`, `http_event_register_*` |
| `local/euramerican/ui/` | 3 | 48 KB | variantes do servidor internacional: `frm_create_ex`, `frm_coliseumroominfo_ex`, `lastscript` |
| `script/` | 46 | 256 KB | `stage/` (login e criação de personagem: cena 3D e câmera), `npclocation*`, `dungeon/` (base de dungeon PvP), `game_script_base`, `lua_class_inc*` |
| `local/common/config/` | 26 | 103 KB | regras: anti_robot, battle, stall, fishing, guild, pve, run, god... |
| `local/euramerican/config/` | 16 | 85 KB | sobrescritas do servidor internacional (anti_robot, battle, dungeon, item, run, stall...) |
| `local/common/table/` | 149 | 145 KB | `area_*.lua`: um por cena, carrega o mapa de render (`RenderLoad("maps/fb001/fb001.xml")`) |
| `local/common/userhelp/` | 19 | 168 KB | sistema de dicas/tutorial (`engine/`, `task/`, `ui/`) |
| `local/common/script/help/` | 2 | 5 KB | `help.lua`, `help_levelup.lua` |
| `local/server/**` e `local/euramerican/script` | 96 (95 em `local/server` + 1) | ~1,5 MB | IA de mob e de cena (`CAI_<id>`), `npc.lua` (base de IA), `ectype_*`, `world_event/*`, `share.lua` |

Mais 170 `ui/*.dat` + `local/euramerican/ui/*.dat` (layouts, seção 3.4). 42 telas têm `.dat` e **não têm `.lua`**
(`frm_newteam`, `frm_groups`, `frm_pet`, `frm_petskill`, `frm_mall`, `frm_message`, `frm_gameguard`, `frm_worldmap`...):
quem trata os cliques delas é o C++ (OBSERVADO que não há Lua; INFERIDO que o C++ trata).
Tabela completa em `dados/lua/indice.tsv`.

## 3. Como a UI em Lua funciona

### 3.1 Carga e convenções (OBSERVADO)
- `include("caminho.lua")` e `require` são funções do jogo (registradas no exe, `BC24B0`/`BC22A0`); caminho `?;?.lua`.
  Ex.: `api_global.lua` faz `include("ui/http_event_register_define.lua")`.
- Cada janela é um widget nomeado por **caminho com ponto**: `layWorld.frmAntiRobotEx`, `layWorld.frmItemEx.wtBag0.btItem5`.
  `uiGetglobal("layWorld.frmX")` devolve o widget (nil se não existe); `SAPI.GetChild(w, "nome")`, `SAPI.GetSibling`, `SAPI.GetParent` navegam.
- Handlers são **globais com o caminho no nome**: `layWorld_frmAntiRobotEx_btOk_OnLClick`, `..._OnLoad`, `..._OnShow`,
  `..._OnUpdate(self, delta)`, `..._OnEvent(self, event, args)`. O jogo liga o handler ao widget pelo nome.
- Eventos do motor: o widget chama `self:RegisterScriptEventNotify("EVENT_X")` no `OnLoad` e recebe em `OnEvent`.
  264 eventos distintos (seção 9.1).
- Estado por widget: `w:Set("chave", v)` / `w:Get("chave")` (usado para guardar `npcOid`, `dropId`, `End`...).
- Texto: `LAN("chave")` e `uiLanString("chave")` (tradução). **`ILan` não existe nos scripts** (a string `ILan` só aparece
  como parte de `AILanguage` no `npc.lua`); `ClientGate` é do bot, não do jogo.
- Classes: `class()` / `LClass_*` / `EvUiLuaClass_*` (`api_global.lua`, `lua_class_inc*.lua`).
- Constantes `EV_*` e `UI_*`: 260 vêm do exe, 66 são definidas nos próprios scripts (`dados/lua/ev_valores.tsv`).
- Caminho de botão de bolsa (`local/common/userhelp/engine/system_data.lua`):
  `"layWorld.frmItemEx.wtBag" .. bag .. ".btItem" .. (line * Local_Item_MaxCol + col)`.

**UTILIDADE PARA O BOT:** os nomes de handler e de widget são estáveis (derivam do layout). Para ler "a janela X está
aberta" o `getVisible()` do widget por caminho já é o padrão; o catálogo da seção 4 lista os caminhos reais de cada tela.

### 3.2 `api_global.lua` (SAPI) (OBSERVADO)
Helpers: `SAPI.GetChild/GetSibling/GetParent`, `SAPI.Equal`, `SAPI.ExistInTable`, `SAPI.GetIndexInTable`, `SAPI.SplitString`,
`SAPI.Trim`, `SAPI.AddDefaultMessageBoxCallBack(form, cb, nil, arg)`, `SAPI.AddDefaultInputBoxCallBack`,
`SAPI.AddDefaultPopupMenuCallBack`, `SAPI.AddWidgetCallBack`, `SAPI.GetMoneyShowStyle/GetMoneyFromShowStyle`,
`SAPI.SetGameCursor`, `SAPI.DoDragAction`, `SAPI.GetPartyName`, `SAPI.GetGodTitle`. Tudo isso é Lua puro sobre as `ui*`.

### 3.3 Link `task:locate` (HTTP event) (OBSERVADO)
`ui/http_event_register_api.lua` define `RemoteCommandCallBack.Receive(message)`: aceita texto no formato
`protocolo:endereco?type=T&args`; `http_event_register_task.lua` registra
`BindCallBack("task", "locate", "default", f)` com `f` = `uiTaskActiveLocate(mapid, px, py, hint)`.
É o mecanismo do link clicável de missão no chat e nos textos (o `GURL` da rodada 1). Não é execução remota:
só despacha os callbacks que o próprio script registrou. INFERIDO que o texto do link vem do servidor ou da tabela de missão.

### 3.4 Os `ui/*.dat` (DESCONHECIDO)
170 arquivos, 1,3 MB, começam com `00 00 80 3F` (float 1.0) e o resto tem aparência de dado cifrado/comprimido (sem strings legíveis).
112 vinham em TEA+zlib no pacote (tipo 5) e já saíram com esse cabeçalho; 58 vinham crus (tipo 1). Os `.dat` de tabela
(`item.dat` etc.) têm outro formato (cabeçalho com o nome da classe), então **não é o mesmo leitor**. Não achei o carregador no exe
(não há string `.dat` de UI em `strings.tsv`). Sem isso não há a árvore de widgets nem os rótulos; para os caminhos de widget
use o que os scripts citam (`dados/lua/telas.tsv`, coluna `widgets_uiGetglobal`).

## 4. Catálogo por tela

Gerado de `telas.tsv` (uma linha por script de UI). "chamadas" exclui as genéricas (`uiGetglobal`, `uiLanString`,
`uiInfo`, `uiClientMsg`, `uiMessageBox`, `uiRegisterEscWidget`, `uiGetChild`, `uiError`, `uiGetWidgetRect`, `uiGetMyInfo`...).
Tabela completa de handlers com argumentos: `dados/lua/handlers.tsv`; pseudo-fonte: `dados/lua/src/<arquivo>.txt`.

| arquivo | handlers | eventos registrados | chamadas ui* de acao/leitura (n) |
|---|---|---|---|
| `local/euramerican/ui/frm_coliseumroominfo_ex.lua` | 22 | CloseDungeonRoom, DungeonInvite, EnterDungeonRoom, RefreshDungeonChat, RefreshDungeonDetail | uiDungeonAnswerInvite:2, uiDungeonChangePos:2, uiInterfaceGetUserConfig:1, uiDungeonInviteOtherPlayer:1, uiDungeonLeaveRoom:1, uiGetServerLocalTime:1, uiDungeonBeginRoom:1 |
| `local/euramerican/ui/frm_create_ex.lua` | 29 | CEV_ITEM_SMITHING_RESULT, CEV_ITEM_SMITHING_SHOW, bag_item_removed, bag_item_update | uiItemSmithing_GetItemInfo:12, uiItemSmithing_GetStringChangeFont_RichText:12, uiItemGetBagItemInfoByObjectId:4, uiItemSmithing_CheckLuckItem:4, uiItemSmithing_GetItemSmithingData:1, uiGetBagItemInfoByType:1, uiItemGetItemCoordByObjectId:1 |
| `local/euramerican/ui/lastscript.lua` | 0 |  |  |
| `ui/api_global.lua` | 2 |  | uiGetGameCursor:2, uiGetImage:1, uiGetGameModelInfo:1, uiGetMoneyShowStyle:1 |
| `ui/area_hint_ex.lua` | 6 | EVENT_SelfAreaChanged, EVENT_SelfEnterWarArea, EVENT_SelfLeaveWarArea |  |
| `ui/chat_ex.lua` | 72 | BeginChat, EVENT_BuyFacePack, EVENT_SelfEnterWorld, EVENT_SendChannelChanged, EVENT_SetPrivySendName, EVENT_SetSendChannel, event_chat_received | uiChatGetChannelPageInfo:4, uiChatIsValidChannel:4, uiChatGetChannelInfo:4, uiChatIsEmptyItem:4, uiGetConfigureEntry:3, uiChatIsValidChannelPage:2, uiChatGetParam:2 |
| `ui/default_hint.lua` | 1 |  | uiItemGetEquipedItemHintByPart:1 |
| `ui/default_theme.lua` | 33 |  | uiFindInputBoxByForm:5, uiFindMessageBoxByForm:4, uiEditorAttrSetAttributeEx:3, uiIsKeyPressed:2, uiShortcutActive:2, uiDragIn:1, uiDragOut:1 |
| `ui/frm_actpet_ex.lua` | 10 | CEV_COMBAT_PET_RECALLED, CEV_PET_CURRENT_COMBAT_PET_CHANGED, CEV_PET_VIEW_COMBATPET | uiPet_GetMyCurrentCombatPetSkillRichTextByIndex:2, uiPet_GetMyCurrentCombatPetPetDataInfo:1, uiPet_GetMyCurrentCombatPetSkillInfo:1 |
| `ui/frm_add_extend_bag.lua` | 8 | EVENT_ItemUseIndirect | uiItemReleaseItem:1, uiItemGetItemCommonBagInfoByIndex:1, uiItemGetItemBagCount:1, uiItemGetItemSystemInfo:1 |
| `ui/frm_addbag_ex.lua` | 6 | CEV_BANK_ULTRABAGSELECT | uiBank_GetUltraBagMaxCountLineCol:2, uiBank_GetUltraBagCount:1, uiBank_GetUltraBagEndTime:1, uiGetServerTime:1, uiBank_UltraSelect:1 |
| `ui/frm_addrelation_confirm_ex.lua` | 7 | event_relation_req_created, event_relation_req_type_changed | uiRelationResChangeRelationType:4, uiRelationGetTypeNameByType:3, uiRelationResCreateRelation:2, uiRelationGetOneRelation:1, uiRelationGetTypeIntimateRange:1 |
| `ui/frm_addrelation_ex.lua` | 5 | EVENT_LocalGurl | uiRelationReqCreateRelation:1 |
| `ui/frm_alern.lua` | 3 | EVENT_SelfEnterWorld | uiGetConfigureEntry:1 |
| `ui/frm_almaintegral.lua` | 12 | EVENT_SelfEnterScene, RefreshGuildWarData | uiGuild_GetGuildData:2, uiGuildWar_GetGuildWarMemberKillRecord:2, uiGuildWar_SendGuildWarMemberKillRecord:2, uiGuild_GuildDataQuery:1, uiGuildWar_SendGuildWarKillRecord:1, uiGuildWar_GetGuildWarKillRecord:1 |
| `ui/frm_anti_robot_ex.lua` | 18 | EVENT_AntiRobotRefreshQuestion, EVENT_LockUser, EVENT_UnlockUser, RefreshAntiRobotQuestion | uiAntiRobotGetData:2, uiAntiRobotAnswer:1 |
| `ui/frm_apart_ex.lua` | 9 | EVENT_ItemUseIndirect | uiSchoolGetTeacherSchoolInfo:2, uiSchoolGetTeacherSchoolStudentInfo:1, uiSchoolGetMySchoolInfo:1, uiSchoolGetMySchoolStudentInfo:1, uiSchoolLeaveSchoolbyItem:1, uiSchoolKickStudentbyItem:1 |
| `ui/frm_argescale_pve.lua` | 17 | EVENT_LocalGurl, EVENT_SelfEnterScene, Event_UpdatePevInfo, Event_UpdatePveRank | uiPveUpdateRank:3, uiPveUpdateInfo:2, uiPveGetRebornAreaIdList:1, uiPevGetRebornAreaInfo:1, uiPveGetBossIdList:1, uiPevGetBossInfo:1, uiPveGetConfig:1 |
| `ui/frm_auto_bar.lua` | 31 | EVENT_SelfEnterWorld, EVENT_ToggleAutoBar, bag_item_added, bag_item_removed | uiGetUserConfig:3, uiGetBagItemInfoByTableIndex:2, uiItemCheckBagItemExist:2, uiSetUserConfig:2, uiItemGetBagItemInfoByObjectId:1, uiItemGetBagItemMaskValueByObjectId:1, uiItemGetBagItemHintByObjectId:1 |
| `ui/frm_bank_setmoney_ex.lua` | 3 |  | uiBank_ChangeBankMoney:1 |
| `ui/frm_blend_ex.lua` | 18 | CEV_ITEM_FUSE_RESULT, bag_item_removed, bag_item_update, cev_item_fuse_show | uiItemFuse_GetItemInfo:4, uiItemFuse_Item_Fuse:3, uiItemFuse_GetResultItemInfo:2, uiItemFuse_Check_Item_IsTrump:2, uiItemGetBagItemInfoByObjectId:1, uiItemUpdate_GetItemObjectIdByCoord:1, uiItemFuse_Check_Item_Fuse:1 |
| `ui/frm_blessingscard.lua` | 9 | EVENT_ItemUseIndirect | uiItemGetBagItemInfoByObjectId:1, uiConnectionGetConnectionList:1, uiConnectionGetConnectionInfoByEvId:1, uiItemReleaseItem:1 |
| `ui/frm_boss_ex.lua` | 10 | EVENT_LocalGurl, RefreshSpcNpcList | uiNpcGetSpcNpcSurviveInfo:3, uiNpcRequestRefreshSpcNpc:1, uiHelpGetHelpConfig:1 |
| `ui/frm_build_ex.lua` | 20 | CEV_ITEM_IDENTIFY_RESULT, CEV_ITEM_IDENTIFY_SHOW, EVENT_SelfEnterWorld, bag_item_removed, bag_item_update | uiItemIdentify_GetItemInfo:5, uiItemIdentify_CheckItemToIdentify:1, uiItemGetBagItemInfoByObjectId:1, uiItemIdentify_ItemSureIdentify:1, uiItemUpdate_GetItemObjectIdByCoord:1, uiItemIdentify_ItemIdentify_Resultmsg:1 |
| `ui/frm_business_ex.lua` | 41 | bag_item_added, bag_item_exchange_grid, bag_item_removed, bag_item_update, event_open_npc_shop, event_open_sale_shop, event_pvp_point_update | uiBusinessGetUserItemInfoByObjectId:7, uiBusinessGetShopItemHint:4, uiBusinessGetItemInfo:3, uiBusinessRemoveSaleItem:3, uiBusinessAddSaleItem:3, uiBusinessGetNpcShopInfo:2, uiBusinessAddBuyItem:2 |
| `ui/frm_businessptop_ex.lua` | 17 | event_add_self_trade_item_res, event_add_trade_item, event_begin_trade, event_cancel_trade, event_change_trade_money, event_change_trade_point, event_ | uiBusinessGetUserItemInfoByObjectId:4, uiUserTradGetOtherInfo:2, uiUserTradeCancel:2, uiUserTradeGetItemHintByObjectId:2, uiUserTradAgree:1, uiUserTradRefuse:1, uiUserTradeGetUserTradeInfo:1 |
| `ui/frm_buy.lua` | 8 | Cre ShowAttrib Changed |  |
| `ui/frm_buy_ex.lua` | 49 | Cre ShowAttrib Changed, EVENT_AuctionBrowseUpdate, EVENT_AuctionUpdate, EVENT_SelfEnterWorld, EVENT_UserAuctionRep, EVENT_UserCancelAuctionRep, EVENT_ | uiAuctionGetItemInfoByObjectId:8, uiAuctionSetSaleItemObjectId:7, uiAuctionGetItemInfo:5, uiAuctionSetSaleDuration:5, uiAuctionGetAuctionInfo:4, uiAuctionGetItemHintByObjectId:4, uiAuctionSetBrowseItemType:4 |
| `ui/frm_calendar.lua` | 31 | EVENT_CalendarEventCreateRep, EVENT_CalendarEventDeleteRep, EVENT_CalendarEventStart, EVENT_CalendarEventSyncFromOther, EVENT_CalendarNewDay, EVENT_Ca | uiGetServerLocalTime:4, uiCalendarGetEventDetailsTypeInfo:1, uiCalendarGetScheduleData:1, uiGetMonthInfo:1, uiCalendarGetCalendarInfo:1, uiCalendarGetEventIdList:1, uiCalendarGetEventInfo:1 |
| `ui/frm_change_ex.lua` | 29 | EVENT_LocalGurl, Event_Item_WeaponMirage_Succ, bag_item_added, bag_item_removed, bag_item_update, event_skycityweaponmirageopen_refresh | uiGetBagItemInfoByTableIndex:4, uiItemGetBagItemInfoByObjectId:4, uiWeaponMirageGetMaterialCount:2, uiWeaponMirage:2, uiSetWeaponMirageData:2, uiItemCheckWeaponMirageMatched:2, uiReqSkyCityWeaponMirageOpen:1 |
| `ui/frm_character_active.lua` | 17 | DisconnectServer, ReceiveRoleInfoList, ReceiveServerInfoList, SelectCharRenameRequest, SelectCharRenameResult | uiCharGetRoleCount:3, uiCharGetRoleInfo:2, uiCharEnterGame:2, uiBank_TimeGetDate:1, uiGetPartyInfo:1, uiCharSetRoleFreezeState:1, uiCharSetRoleDeleteState:1 |
| `ui/frm_citywar_ex.lua` | 16 | CEV_WAR_RECV_UPDATE_WAR_DATA, CEV_WAR_RECV_WAR_INFO | uiWar_CheckSelfIsGuildLeader:7, uiGuild_GetGuildData:3, uiWar_CheckSelfGuildIsCityGuild:3, uiWar_GetAttackGuildNameList:2, uiWar_GetDefendGuildNameList:2, uiWar_GetRequestGuildNameList:2, uiWar_GetWarUpdateInfo:1 |
| `ui/frm_coliseum_ex.lua` | 19 | BeginDungeonRoom, EnterDungeonRoom, RefreshDungeonDetail, RefreshDungeonRoomInfo, ShowDungeonTeam | uiGetDungeonInfo:7, uiDungeonEnterRoom:2, uiGetDungeonIsOpen:2, uiDungeonEnterMyRoom:1, uiDungeonRoomList:1 |
| `ui/frm_coliseumrakings_ex.lua` | 9 | RefreshDungeonRankings, event_get_pve_rank_info, event_get_pvp_rank_info | uiDungeonRank_GetPVPRank:2, uiDungeonRank_GetPVERank:2, uiGetDungeonIsOpen:1, uiDungeonRank_GetDungeonRankInfo:1 |
| `ui/frm_coliseumroominfo_ex.lua` | 22 | CloseDungeonRoom, DungeonInvite, EnterDungeonRoom, RefreshDungeonChat, RefreshDungeonDetail | uiDungeonAnswerInvite:2, uiDungeonChangePos:2, uiInterfaceGetUserConfig:1, uiDungeonInviteOtherPlayer:1, uiDungeonLeaveRoom:1, uiDungeonBeginRoom:1, uiDungeonReady:1 |
| `ui/frm_combat_pet_ex.lua` | 7 | EVENT_SelfPetRefresh | uiUserGetCurrentCombatPetInfo:2, uiSkill_GetCurrentCombatPetBuffHint:1, uiSkill_GetEffectClassInfo:1, uiUserSetTarget:1, uiShowPopmenuCurrentCombatPet:1 |
| `ui/frm_concentrate.lua` | 10 | EVENT_OnConcentrateFlagChanged, EVENT_SelfEquipmentChanged, EVENT_SelfEquipmentEquiped, EVENT_SelfEquipmentUnequiped, EVENT_ToggleConcentrate, EVENT_U | uiConcentrateCanConcentrate:1, uiConcentrateGetData:1, uiItemGetCurEquipItemByPart:1, uiGetBagItemInfoByType:1, uiConcentrateStart:1, uiConcentrateStop:1, uiItemGetEquipedItemHintByPart:1 |
| `ui/frm_count_down.lua` | 2 |  |  |
| `ui/frm_create_ex.lua` | 28 | CEV_ITEM_SMITHING_RESULT, CEV_ITEM_SMITHING_SHOW, bag_item_removed, bag_item_update | uiItemSmithing_GetItemInfo:14, uiItemSmithing_GetStringChangeFont_RichText:12, uiItemSmithing_CheckLuckItem:4, uiItemGetBagItemInfoByObjectId:3, uiItemSmithing_GetItemSmithingData:1, uiGetBagItemInfoByType:1, uiItemGetItemCoordByObjectId:1 |
| `ui/frm_createroom_ex.lua` | 10 |  | uiGetDungeonIsOpen:6, uiGetDungeonSetting:3, uiDungeonCreateRoom:1 |
| `ui/frm_dakong_ex.lua` | 18 | CEV_REFRESH_STICKHOLE, EVENT_LocalGurl | uiItemGetCanStickHoleCnt:1, uiItemGetStickHoleCnt:1, uiItemGetStickHoleCost:1, uiItemStickHole:1, uiItemCanItemDragIn:1, uiItemGetBagItemHintByObjectId:1, uiItemSmithing_GetStringChangeFont_RichText:1 |
| `ui/frm_dead_ex.lua` | 7 | CEV_MAAN_REVIVE, EVENT_SelfDie, EVENT_SelfEnterWorld, EVENT_SelfRevive | uiUserIsDead:5, uiUserCanRevive:2, uiUserCanReviveWithItem:2, uiUserReviveWithItem:2, uiUserExcludeItemTypeForAutoRevive:2, uiUserRevive:1, uiIsUserHaveCacheAction:1 |
| `ui/frm_dengjipai.lua` | 1 | EVENT_LocalGurl, EVENT_Peach_RefreshRegistrationList, EVENT_Peach_RegistrationResult | uiNpcDialogCheckDistance:1, uiPeachRegister:1, uiPeachUnRegister:1, uiPeachRefreshRegistrationList:1, uiPeachGetRegistrationList:1 |
| `ui/frm_dialoger_ex.lua` | 7 | EVENT_SelfEnterScene, event_interactive_with_npc | uiPost:3, uiGetBagItemInfoByType:1, uiNpcDialogGetNpcInfo:1, uiNpcDialogCheckDistance:1 |
| `ui/frm_disguise_ex.lua` | 4 | CEV_ITEM_CHANGEHEADPIC_SHOW | uiItemGetChangeHeadPicDesc:1, uiItemUseChangeHeadPic:1 |
| `ui/frm_entrusthall.lua` | 36 | EVENT_LocalGurl, RefreshConsignList, RefreshMyAccConsignList, event_add_release_consign | uiConsignGetConfig:9, uiItemGetBagItemHintByTableId:6, uiConsignViewConsign:4, uiConsignGetReleaseCnt:3, uiConsignGetReceiveCnt:3, uiConsignGetTaskDetailInfo:2, uiConsignTaskCanFinish:1 |
| `ui/frm_entrustissue.lua` | 19 | EVENT_SelfLevelUp, event_update_task | uiConsignGetConfig:4, uiTaskGetTaskList:1, uiConsignIsTaskConsign:1, uiTaskCanFinishTask:1, uiConsignSendConsign:1, uiConsignCanItemDragIn:1, uiItemGetBagItemInfoByObjectId:1 |
| `ui/frm_fishbait.lua` | 1 | EVENT_USER_FISHING_ROD_USED, EVENT_USER_NEED_FISHBAIT, bag_item_removed, bag_item_update | uiItemGetBagItemInfoByObjectId:4, uiFishingUseFishBait:2, uiItemGetBagItemHintByObjectId:1, uiFishingTakeOutFishBait:1, uiGetBagItemInfoByTableIndex:1 |
| `ui/frm_freeshop_ex.lua` | 50 | EVENT_OtherStallStateChanged, EVENT_RefreshOtherStallSlogan, EVENT_RefreshStallSlogan, EVENT_SelfStallStateChanged, EVENT_StallTradeRecordBuy, EVENT_S | uiStallGetOtherSaleItemInfo:8, uiBusinessGetUserItemInfoByObjectId:5, uiStallIsStall:3, uiStallClose:3, uiItemGetBagItemInfoByObjectId:2, uiStallGetStallInfo:2, uiStallGetSaleItemList:2 |
| `ui/frm_friends_ex.lua` | 45 | EVENT_UpdateConnectionData, ToggleConnection, event_relation_intimate_changed, event_relation_refresh | uiConnectionAddConnection:6, uiRelationGetRelationTypeLev:4, uiRelationGetTypeNameByType:4, uiTeamCanInviteByName:3, uiChatSetPrivateName:3, uiTeamInviteByName:3, uiConnectionGetConnectionList:3 |
| `ui/frm_game_guard.lua` | 4 | EVENT_AuctionBidDiamondCheckPic | uiAuctionBidDiamondCheckPic:1, uiAuctionGetBidDiamondCheckPic:1 |
| `ui/frm_gem_sign.lua` | 14 | EVENT_LocalGurl | uiItemStoneCanSigned:1, uiItemGetBagItemHintByObjectId:1, uiItemStoneSigned:1 |
| `ui/frm_gemrefine_ex.lua` | 30 | CEV_REFRESH_REFINESTONE, CEV_REFRESH_UPDATESTONE, EVENT_LocalGurl | uiItemGetBagItemHintByObjectId:4, uiItemGetStoneQuality:3, uiItemGetBagItemInfoByObjectId:3, uiItemCanStoneRUDragIn:2, uiItemGetSameItemInBagCount:2, uiItem_GetRefineStoneResult:2, uiItem_GetUpdateStoneResult:2 |
| `ui/frm_gemstone_inlay.lua` | 31 | CEV_REFRESH_STICKHOLE, CEV_REFRESH_STONE, EVENT_LocalGurl | uiItemGetBagItemInfoByObjectId:2, uiItemGetBagItemHintByObjectId:2, uiItemSmithing_GetStringChangeFont_RichText:2, uiItemGetCanStickHoleCnt:1, uiItemGetStickHoleCnt:1, uiItemGetHoleState:1, uiNpcDialogCheckDistance:1 |
| `ui/frm_guild_ex.lua` | 20 | CEV_GUILD_CREATE_UI_SHOW, CEV_GUILD_HOUSEHOLD_UPDATE, CEV_GUILD_MEMBER_DATA_CHANGED, CEV_GUILD_MEMBER_TO_LEFT, CEV_GUILD_ONPOPMENU_MEMBER_INFO, CEV_GU | uiGuild_GetMemberInfoByName:5, uiGuild_CheckSetOfficial:2, uiGuild_OfficialToName:2, uiGuild_SetMemberOfficial:2, uiGuild_SetMemberHouseHold:2, uiGuild_GetMemberHouseHold:1, uiGetServerTime:1 |
| `ui/frm_guildindexpage_ex.lua` | 35 |  | uiGuild_GetMemberInfoByName:6, uiGuild_GetGuildData:4, uiGuild_GuildDataQuery:1, uiGetConfigureEntry:1, uiGuild_GetMemberHouseHold:1, uiSkill_StringToRichText:1, uiGuild_SetBulletin:1 |
| `ui/frm_guildpk_ex.lua` | 42 | EVENT_LocalGurl, RefreshGuildWarData | uiGuild_GetMemberInfoByName:4, uiGuildWar_SendGuildWarKillRecord:3, uiGuildWar_SendGuildWarMemberKillRecord:2, uiGuildWar_IsOpen:2, uiGuildWar_SendDeclareGuildList:2, uiGuildWar_SendCanDeclareGuild:2, uiGuildWar_SendGuildWarTopKillRecord:2 |
| `ui/frm_guildregister_ex.lua` | 18 | CEV_GUILD_REFRESH_REQ_LIST, EVENT_LocalGurl | uiGuild_GetSelfAboutRegister:2, uiGuild_ReqFreshRequestList:2, uiGuild_GetRequestList:1, uiGuild_RegisterReqList:1, uiGuild_UnRegisterReqList:1, uiGuild_InviteFromList:1, uiNpcDialogCheckDistance:1 |
| `ui/frm_guildshare_ex.lua` | 6 | EVENT_LocalGurl, RefreshCityInfo | uiCityWar_ReqCityInfo:3, uiCityWar_GetCityInfo:3, uiCityWar_GetCitys:1, uiCityWar_GetMyGuildName:1, uiCityWar_SetBundGuild:1 |
| `ui/frm_guildwarehouse_ex.lua` | 30 | CEV_GUILD_BANK_DATA_CHANGED, CEV_GUILD_RECV_BANK_HISTORY, CEV_GUILD_RECV_GUILD_BANK_DATA, CEV_GUILD_SELF_REAL_DESTROY | uiGuild_QueryGuildBankHistory:6, uiGuild_GetGuildBankMaxPageLineCol:3, uiGuild_GetGuildBankInfo:2, uiGuild_GetGuildBankItemByLineCol:2, uiGuild_ItemPutInGuildBank:2, uiGuild_GetGuildHistoryData:2, uiBank_TimeGetDate:2 |
| `ui/frm_help_ex.lua` | 2 |  | uiHelpGetHelpMenuList:2, uiGetCommonPath:1 |
| `ui/frm_help_prompt_ex.lua` | 14 | ConfigChange, EVENT_LocalGurl, EVENT_NewHelpPrompt, EVENT_RemindRefresh | uiHelpGetHelpConfig:4, uiUserCallRemind:1, uiUserGetRemindCount:1, uiPost:1, uiGetCurrentURL:1 |
| `ui/frm_help_prompt_review.lua` | 5 | EVENT_NewHelpPrompt | uiHelpGetHelpConfig:1 |
| `ui/frm_input_information.lua` | 11 | EVENT_ItemUseIndirect, EVENT_SelfEnterWorld | uiItemGetBagItemInfoByObjectId:2, uiChatGetFaceList:1, uiChatCreateFace:1, uiChatGetFaceInfo:1, uiChatSendChatMessage:1, uiChatGetSendItemCount:1 |
| `ui/frm_item_ex.lua` | 76 | Cre ShowAttrib Changed, EVENT_BagContainerRefresh, EVENT_LocalGurl, EVENT_SelfEnterWorld, EVENT_SelfEquipmentChanged, EVENT_SelfEquipmentEquiped, EVEN | uiItemGetItemBagInfoByIndex:6, uiClearDrag:6, uiItemGetBagItemInfoByObjectId:5, uiItemMoveItem:3, uiGetServerTime:3, uiItemDivideItem:2, uiItemUnequip:2 |
| `ui/frm_item_use_ex.lua` | 12 |  | uiSetGameCursor:17, uiGetGameCursor:9, uiItemReleaseItem:2, uiItemGetBagItemInfoByObjectId:1, uiItemCheckBagItemEquipCondition:1, uiItemCheckBagItemGemmyItem:1, uiItemCheckBagItemGemmyClear:1 |
| `ui/frm_itembreak_ex.lua` | 7 |  | uiItemGetBagItemInfoByObjectId:2 |
| `ui/frm_itemlook_ex.lua` | 16 | EVENT_ItemSeeOtherEquipShow, EVENT_OtherLeaveWorld, EVENT_SelfEnterWorld | uiSeeEquipGetCurEquipItemByPart:1, uiSeeEquipGetCurEquipModelByPart:1, uiSeeEquipGetEquipParamByPart:1, uiSeeEquipGetCurModel:1, uiSeeEquipGetCurAppearance:1, uiSeeEquipGetEquipedItemHintByPart:1, uiSeeEquipGetOtherObjectId:1 |
| `ui/frm_itempoint_ex.lua` | 8 | CEV_ITEMPOINTS_SHOW | uiItemPoints_CheckItemPointsByItemObjectId:1, uiItemGetBagItemInfoByObjectId:1, uiItemGetBagItemHintByObjectId:1, uiItemPoints_DoItemPointsItemByObjectid:1 |
| `ui/frm_itemroll_ex.lua` | 11 | CEV_NPC_DROP_ITEM_ROLL_ITEM | uiRollItem_GetItemInfo:2, uiRollItem_RollItem:1, uiRollItem_GetRollItemTimeLimit:1 |
| `ui/frm_key_settings.lua` | 15 | EventHotkeyCodeCleared | uiHotkeyGetHotkeyInfo:3, uiIsKeyPressed:3, uiHotkeyGetHotkeyCodeInfo:2, uiHotkeySetHotkeyCode:2, uiHotkeyLoadDefaultSettings:1, uiHotkeySave:1, uiHotkeyBindRole:1 |
| `ui/frm_killertip_ex.lua` | 9 | EVENT_ItemMurder_PopmenuUsed, EVENT_ItemUseIndirect, EVENT_SelfEnterWorld, Event_MurderEx_UseSkill_Before | uiMurder_MurderUserByName:1, uiGetConfigureEntry:1, uiSkill_MurderEx_Use:1, uiSkill_ReleaseSkill:1 |
| `ui/frm_lookfreeshop_ex.lua` | 2 |  | uiStallCheckDistance:1 |
| `ui/frm_mail_ex.lua` | 31 | EVENT_SelfEnterWorld, EVENT_SendMailResult, EVENT_UpdateConnectionData, EVENT_UpdateMail, EVENT_ViewMail | uiGetConfigureEntry:4, uiMailDeleteMail:3, uiMailGetList:2, uiMailSendMail:2, uiMailDialogCheckDistance:1, uiMailCanWriteContent:1, uiMailGreateHint:1 |
| `ui/frm_mailtext_ex.lua` | 11 |  | uiMailSetReaded:1, uiMailGetItem:1, uiMailGetMoney:1, uiMailDeleteMail:1, uiMailDialogCheckDistance:1, uiMailGreateHint:1, uiCreateRichText:1 |
| `ui/frm_make_ex.lua` | 15 | CEV_ACTION_SELF_MOVE, CEV_GAMESTAGE_GAME_ONKEYDOWN, CEV_ITEM_RECV_COMPOSE_BEGIN, CEV_ITEM_RECV_COMPOSE_END, CEV_ITEM_RECV_COMPOSE_LIST, CEV_USER_LIFES | uiItemCompose_GetItemComposeInfo:3, uiItemCompose_GetItemBaseInfo:3, uiItemCompose_StopComposeItem:3, uiItemCompose_SendComposeItem:3, uiSkill_GetSkillBaseInfoByIndex:1, uiItemCompose_GetComposeSkillInfo:1, uiItemCompose_GetItemRichTextByIndex:1 |
| `ui/frm_makestone_ex.lua` | 16 | CEV_ITEM_ENCHANT_RESULT, CEV_ITEM_ENCHANT_SHOW, bag_item_removed, bag_item_update | uiItemGetBagItemInfoByObjectId:3, uiSkill_StringToRichText:3, uiItemGetBagItemHintByObjectId:3, uiItemEnchant_GetEnchantResultItemInfo:2, uiItemEnchant_CheckEnchantItem:2, uiItemEnchant_CheckAccompanyItem:2, uiItemEnchant_CheckCrystalItem:2 |
| `ui/frm_mem_state.lua` | 3 | EVENT_TargetRefresh, TargetChanged | uiDebugShowMemoryUsed:1 |
| `ui/frm_nearby_user_npc.lua` | 24 | EVENT_SelfEnterWorld, EVENT_SelfRegionChanged, RefreshAroundUser | uiAreaRefreshNearPlayerData:2, uiGetListBoxPickItem:1, uiShowPopmenuPlayer:1, uiAreaGetNearPlayerList:1, uiAreaGetNearPlayerInfo:1, uiGetPartyInfo:1, uiAreaGetNearNpcList:1 |
| `ui/frm_needteach_ex.lua` | 10 | RefreshRequestTeacherList | uiSchoolGetRegisterSchoolCount:1, uiSchoolGetRegisterSchoolInfo:1, uiGetPartyInfo:1, uiSchoolGetTeacherSchoolInfo:1, uiSchoolRequestEnterSchool:1, uiSchoolRegisterSchool:1, uiSchoolUnregisterSchool:1 |
| `ui/frm_newcitywar_ex.lua` | 24 | EVENT_LocalGurl, RefreshCityInfo, RefreshKillRecordInfo, war:NA | uiCityWar_ReqCityInfo:7, uiCityWar_IsGuildLeader:5, uiCityWar_GetGuildLeaderName:4, uiCityWar_GetMyGuildName:3, uiCityWar_ReqKillRecord:2, uiNpcDialogGetNpcTableInfo:1, uiCityWar_GetCitys:1 |
| `ui/frm_newplay_ex.lua` | 26 | EVENT_SelfLevelUp, EVENT_UserHelpDataChenged | uiGetCommonPath:2, uiUserHelpGetSystemPtr:2, uiTaskGetCanAcceptTaskInfo:1 |
| `ui/frm_pet_ex.lua` | 14 | CEV_PET_RECV_DATA_CHANGED, CEV_PET_RECV_PETVIEW_SHOW | uiPet_GetMyPetDataInfo:5, uiSetImageSourceRect:2, uiGetPetDataIdByCurrentSelect:2, uiPet_SavePet:1, uiPet_CarryPet:1, uiPet_FreePet:1, uiPet_CheckNpcShowUiDistance:1 |
| `ui/frm_pointcard_ex.lua` | 6 | EVENT_UserCardSave, EVENT_UserUseCardRep | uiPointCardCheckDistance:1, uiPointCardUsePointCard:1 |
| `ui/frm_pointshop.lua` | 34 | EVENT_LocalGurl, EVENT_ToggleCrystalShop, EVENT_TogglePointShop, point_changed, point_shop_update | uiPointShopGetItemInfo:6, uiGetConfigureEntry:5, uiGetItemInfo:5, uiPointShopGetTypeInfo:3, uiPointShopIsActive:3, uiPointShopGetInfo:2, uiOpenUrl:2 |
| `ui/frm_pointshop_api.lua` | 0 |  | uiPointShopGetInfo:1 |
| `ui/frm_practice_ex.lua` | 22 | CEV_ITEM_UPTATE_WEAPON_BEGIN, CEV_ITEM_UPTATE_WEAPON_END, EVENT_LocalGurl, Practice, bag_item_added, bag_item_update | uiItemGetCurEquipItemByPart:6, uiItemUnequip:3, uiItemEquipItemByPartIgnoreTime:3, uiItemUpdate_ItemUpdateStart:3, uiItemIsCommandBagFull:2, uiItemUpdate_GenTrumpInfoAboutUpdate:2, uiItemUpdate_GetItemInfo:2 |
| `ui/frm_question.lua` | 9 | event_misc_ask_and_answer | uiAskAndAnswer_GetInfo:1, uiAskAndAnswer_SendAnswer:1 |
| `ui/frm_race.lua` | 2 | sev_run_info_notify | uiRunIsOpen:1, uiRunGetPathInfo:1 |
| `ui/frm_relation_addpoint_ex.lua` | 7 | CEV_ITEM_RELATIONADDINTIMATE_SHOW | uiItemGetBagItemInfoByObjectId:1, uiRelationReqAddIntimate:1 |
| `ui/frm_riderspeed_ex.lua` | 14 | CEV_REFRESH_RIDERSPEED, EVENT_LocalGurl | uiItemCanRiderSpeedDragIn:2, uiItemGetBagItemHintByObjectId:2, uiItemGetBagItemInfoByObjectId:2, uiItemRiderSpeed:1 |
| `ui/frm_saddle.lua` | 45 | CEV_REFRESH_MAAN, CEV_REFRESH_MAAN_PUTINTO, EVENT_ItemUseIndirect, EVENT_ItemUseRider, EVENT_LocalGurl, EVENT_SelfEquipmentEquiped, EVENT_SelfEquipmen | uiSkill_ItemMaAnGetSkillRichText:3, uiItemMaAnGetInfo:3, uiSkill_GetSkillBaseInfoByIndex:3, uiGetExtraMaanCnt:2, uiUserIsInArena:2, uiItemMaAnGetPutCost:2, uiItemGetBagItemInfoByObjectId:2 |
| `ui/frm_self_ex.lua` | 17 | CEV_USER_HEADPIC_CHANGED, EVENT_SelfRefresh, event_cre_pkmode_changed | uiShowPopmenuPlayer:1, uiUserSetTarget:1, uiSkill_GetEffectClassInfo:1, uiSkill_GetMyEffectInfo:1, uiSkill_GetMyEffectHint:1, uiSkill_RemoveMyEffect:1 |
| `ui/frm_sign.lua` | 14 | EVENT_LocalGurl | uiItemCanSigned:1, uiItemGetBagItemHintByObjectId:1, uiItemSigned:1 |
| `ui/frm_sign_delete.lua` | 14 | EVENT_LocalGurl | uiItemCanUnsigned:1, uiItemGetBagItemHintByObjectId:1, uiItemUnsigned:1 |
| `ui/frm_skill_ex.lua` | 26 | EVENT_LocalGurl, EVENT_SelfEnterWorld, EVENT_USER_FISHINGCNT_CHANGED, EVENT_USER_FISHINGEXP_CHANGED, ToggleMagicWeapon, UserSkillRefresh, equipment it | uiSkill_GetSkillBaseInfoByIndex:4, uiSkill_GetMyTrumpSkillIndexInfo:3, uiSkill_GetMyTrumpItemRichText:3, uiSkill_GetMyTrumpSkillRichText:3, uiSkill_StringToRichText:2, uiSkill_GetMyTrumpSkillMaskValue:2, uiSkill_GetMyTrumpItemInfo:1 |
| `ui/frm_skill_use_ex.lua` | 1 |  | uiSetGameCursor:3, uiGetGameCursor:3, uiItemGetBagItemInfoByObjectId:1, uiSkill_GetSkillBaseInfoByIndex:1, uiSkill_ReleaseSkill:1 |
| `ui/frm_smallpet_ex.lua` | 12 | CEV_NONCOMBAT_PET_RECALLED, CEV_PET_SMALLPET_DATA_CHANGED, CEV_PET_VIEW_SMALLPET | uiPet_SmallPetAddPoint:4, uiPet_GetMySmallPetData:1, uiPet_GetMySmallPetSkillInfo:1, uiPet_GetMySmallPetSkillRichTextByIndex:1, uiPet_SmallPetRename:1 |
| `ui/frm_smallpetskill.lua` | 10 | EVENT_ItemUseIndirect | uiItemGetBagItemInfoByObjectId:1, uiPet_GetMySmallPetSkillInfo:1, uiItemReleaseItem:1 |
| `ui/frm_suit_cast.lua` | 16 | EVENT_LocalGurl | uiItemGetBagItemInfoByObjectId:2, uiItemGetBagItemHintByObjectId:2, uiItemCanEquipSuitCast:1, uiItemCanJujuDragIn:1, uiItemSetSuitJuju:1 |
| `ui/frm_supercreate.lua` | 14 | EVENT_LocalGurl, bag_item_added, bag_item_removed, bag_item_update, money change | uiItemGetBagItemInfoByObjectId:1, uiItemSafeSmithing_GetSafeSmithInfo:1, uiItemSafeSmithing_SureSafeSmith:1, uiItemSmithing_GetItemInfo:1, uiItemSafeSmithing_CheckSmith:1 |
| `ui/frm_target_ex.lua` | 7 | EVENT_TargetRefresh, TargetChanged | uiUserGetTargetInfo:2, uiSkill_GetTargetBuffHint:1, uiSkill_GetEffectClassInfo:1, uiGetAttenuation:1, uiShowPopmenuTarget:1 |
| `ui/frm_task_ex.lua` | 9 | event_show_task_dialog | uiTaskGetSelectedRewardItem:2, uiTaskCheckDistance:2, uiTaskAcceptTask:1, uiTaskGetTaskInfo:1, uiTaskFinishTask:1, uiTaskGetRewardItemIndex:1, uiTaskSelectRewardItem:1 |
| `ui/frm_task_list_ex.lua` | 26 | EVENT_SelfEnterWorld, EVENT_SelfLevelUp, ToggleTask, event_update_task | uiTaskGetCanAcceptTaskInfo:4, uiTaskHaveTraceTask:4, uiConsignIsTaskConsign:2, uiTaskGetTaskInfo:2, uiTaskGetTraceTaskList:2, uiConsignIsTrace:2, uiConsignTrace:2 |
| `ui/frm_teach.lua` | 1 |  | uiSchoolGetTeacherSchoolInfo:1, uiShowPopmenuPlayer:1 |
| `ui/frm_teach_ex.lua` | 26 | RefreshSchoolInformation, ToggleSchool | uiGetListBoxPickItem:4, uiGetServerTime:3, uiSchoolGetConfig:3, uiSchoolGetTeacherSchoolInfo:2, uiSchoolGetMySchoolInfo:2, uiChatSetPrivateName:2, uiConnectionShowPopmenuPlayer:2 |
| `ui/frm_teachpoint_ex.lua` | 8 | EVENT_OpenTeacherPointChange | uiSchoolGetMySchoolInfo:1, uiSchoolGetTeacherPointChangeInfo:1, uiSchoolCheckPointChangeDistance:1, uiSchoolChangeTeacherPoint:1 |
| `ui/frm_team_ex.lua` | 7 | EVENT_TeamRefresh | uiTeamGetMemberInfo:4, uiUserSetTarget:2, uiTeamGetMemberPetInfo:2, uiShowPopmenuPlayer:1, uiSkill_GetEffectClassInfo:1, uiSkill_GetUserEffectHint:1, uiSkill_GetBaseEffectHint:1 |
| `ui/frm_top10_ex.lua` | 14 | RefreshRankResult, ToggleRank, sev_rank_error_code | uiRankUpdateLevelRank:4, uiRankUpdateGodLevelRank:3, uiRankUpdateMainTrumpRank:3, uiRankUpdateDefendEquipRank:3, uiGetListBoxPickItem:3, uiRankGetRankInfo:2, uiRankGetLevelRankData:2 |
| `ui/frm_user_ex.lua` | 44 | Cre GodLevelUp, Cre ShowAttrib Changed, EV_UpdateCredit, ToggleAttribute, cre enter world, sev_refresh_god_stored_info, sev_refresh_practise_param | uiUseGodItemMinLevel:2, uiSkill_MiscAction:1, uiCreateRichText:1, uiSkill_GetMySkillRichText:1, uiSkill_GetSkillBaseInfoByIndex:1, uiGetPartyInfo:1, uiCanUseGodSystem:1 |
| `ui/frm_warebag_ex.lua` | 12 | CEV_BANK_RECVITEM_UPDATE_ULTRABAG, CEV_BANK_RECVITEM_UPDATE_ULTRAITEM, CEV_BANK_RECV_DATA | uiBank_GetUltraBagEndTime:2, uiGetServerTime:2, uiBank_GetUltraBagMaxCountLineCol:2, uiBank_GetBankUltraItemInfoByLineCol:2, uiBank_GetUltraBagCount:1, uiBank_TimeGetDate:1, uiBank_TakeOutBankItem:1 |
| `ui/frm_warehouse_ex.lua` | 15 | CEV_BANK_RECVITEM_UPDATE_DEFAULT, CEV_BANK_RECV_DATA, CEV_BANK_RECV_MONEY_UPDATE, EVENT_SelfEnterWorld | uiBank_GetBankDefaultLineCol:4, uiBank_GetBankItemInfoByLineCol:3, uiBank_GetUltraBagCount:3, uiBank_GetUltraBagMaxCountLineCol:2, uiGetServerTime:2, uiGuild_NpcDialogCheckDistance:1, uiBank_GetBankSystemInfo:1 |
| `ui/frm_world_map_ex.lua` | 25 | AddMapNote, ClearAllMapNote, EVENT_ON_USER_AUTO_WALK, EVENT_USER_ZONE_CHANGED, EVENT_WORLDMAP_CHANGED_VISIBLE, ToggleWorldMap | uiWorldMap_GetAllZoneInfo:4, uiGetNowSecond:4, uiWorldMap_GetAllContinentInfo:3, uiWorldMap_AutoWalk:3, uiWorldMap_CheckWorldMapCanShow:2, uiWorldMap_ContinentCanAutoWalkById:2, uiWorldMap_GetSelfCurSceneInfo:2 |
| `ui/frm_worldmap_ex.lua` | 25 | AddMapNote, ClearAllMapNote, EVENT_ON_USER_AUTO_WALK, EVENT_USER_ZONE_CHANGED, EVENT_WORLDMAP_CHANGED_VISIBLE, ToggleWorldMap | uiWorldMap_GetAllZoneInfo:4, uiGetNowSecond:4, uiWorldMap_GetAllContinentInfo:3, uiWorldMap_AutoWalk:3, uiWorldMap_CheckWorldMapCanShow:2, uiWorldMap_ContinentCanAutoWalkById:2, uiWorldMap_PlayWorldMapSound:2 |
| `ui/http_event_register_api.lua` | 4 |  | uiMessage:5, uiPost:1 |
| `ui/http_event_register_define.lua` | 0 |  |  |
| `ui/http_event_register_task.lua` | 1 |  | uiTaskActiveLocate:1 |
| `ui/itembook.lua` | 3 | EVENT_OPEN_BOOK_TO_SHOW | uiModel_GetModelInfo:1 |
| `ui/lastscript.lua` | 0 |  |  |
| `ui/lay_login.lua` | 2 | ReceiveRoleInfoList |  |
| `ui/lay_new_character2.lua` | 31 | EVENT_EnterStage, EVENT_LeaveStage, NewCharChanged, ReceiveRoleInfoList | uiCharSelectCharacter:4, uiCharStopTurn:4, uiIsCharacterAllowed:2, uiCharGetCurrentCharacterAttributeInfo:2, uiCharSelectCharacterAttribute:2, uiCharGetCurrentCharacterInfo:1, uiCharPreCharacterAttribute:1 |
| `ui/lay_select_character.lua` | 5 | ReceiveServerInfoList |  |
| `ui/lay_select_character2.lua` | 10 | EVENT_EnterStage, ReceiveRoleInfoList, ReceiveServerInfoList, SelectCharChanged | uiCharGetRoleCount:2, uiCharGetRoleInfo:2, uiIsKeyPressed:2, uiIsEnableDelRole:1, uiCharSelectRole:1, uiCharDeleteRole:1, uiCharStageReturn:1 |
| `ui/lay_world.lua` | 16 | EVENT_NewHelpPrompt, EVENT_SelfLevelUp | uiRankToggleRank:1, uiSchoolToggleSchool:1, uiUserToggleStall:1, uiConsignGetConfig:1, uiOpenUrl:1 |
| `ui/lay_world_ex.lua` | 27 | EVENT_NewHelpPrompt, EVENT_SelfEnterWorld, EVENT_SelfLevelUp, EVENT_SelfRefresh, EVENT_UpdateMail | uiAreaGetCurrentAreaInfo:2, uiMailGetList:2, uiMiniMapDraw:1, uiMiniMapUserMove:1, uiUserToggleWorldMap:1, uiWorldMap_GetSelfCurSceneInfo:1, uiUserGetAreaPkColor:1 |
| `ui/lay_world_koren.lua` | 1 |  |  |
| `ui/loot_body_ex.lua` | 18 | CEV_NPC_DROP_ITEM_LOOTALL, CEV_NPC_DROP_ITEM_LOOTBODYONE, CEV_NPC_DROP_ITEM_VIEWDROPITEM | uiLootBody_GetBodyItemInfo:3, uiLootBody_GetViewItemInfo:2, uiLootBody_LootOne:2, uiLootBody_GetGoldString:1, uiLootBody_CancelViewDropItem:1, uiLootBody_GetTeamUserNameList:1, uiGetPopupMenu:1 |
| `ui/lua_class_inc_ex.lua` | 1 |  |  |
| `ui/new_player_help.lua` | 20 | EVENT_ShowUiHelpHint, EVENT_ShowUiKeyWordHelpHint, EVENT_UserHelpDataChenged, EV_FirstEnterWorld | uiUserHelpGetSystemPtr:5, uiUserHelpGetCurrentCaptureId:4, uiUserHelpCloseCapture:3, uiSetToTop:1, uiConvertByType:1, uiFindHyperLinkRectInEditBox:1, uiFindItemRectInTree:1 |
| `ui/release_progress_ex.lua` | 7 | EVENT_ReleaseProgressBegin, EVENT_ReleaseProgressEnd, EVENT_ReleaseProgressSynchronizRate |  |
| `ui/scene_hint_ex.lua` | 4 | EVENT_MouseMoveLeaveCreature, EVENT_MouseMoveOnCreature | uiCreatureGetDataByObjectId:1 |
| `ui/shortcut_ex.lua` | 72 | CEV_COMBAT_PET_RECALLED, CEV_COMBAT_PET_RELEASED, CEV_PET_RECV_DATA_CHANGED, ConfigChange, EVENT_GlobalDragOut, EVENT_SelfEnterWorld, EVENT_Shortcut_U | uiHotkeyGetHotkeyName:5, uiSkill_ReleaseCurrentCombatPetSkill:3, uiSkill_MiscAction:2, uiCreateRichText:2, uiGetBagItemInfoByTableIndex:2, uiItemCheckBagItemExist:2, uiSkill_GetSkillBaseInfoByIndex:2 |
| `ui/system_assistant_userhelp.lua` | 2 | EVENT_ON_USER_AUTO_WALK, EVENT_OtherStallStateChanged, EVENT_SelfDie, EVENT_SelfEnterWorld, EVENT_SelfEquipmentChanged, EVENT_SelfEquipmentEquiped, EV | uiUserHelpGetSystemPtr:5, uiItemGetItemInfoByCoord:3, uiGetBagItemInfoByTableIndex:2, uiTaskIsFinished:1, uiTaskIsDoing:1, uiTaskCanFinishTask:1, uiItemGetItemCoordByObjectId:1 |
| `ui/system_menu_ex.lua` | 49 | ToggleSystem | uiInterfaceGetUserConfig:6, uiInterfaceGetDefaultConfig:6, uiGetConfigureEntry:4, uiVideoGetUserConfig:2, uiVideoGetDefaultConfig:2, uiAudioSetSoundVolumeRate:2, uiAudioSetMusicVolumeRate:2 |
| `ui/warehouse_pass_ex.lua` | 11 | CEV_BANK_NEED_PASS, CEV_BANK_SET_PASS, CEV_BANK_SET_PASS_RESULT | uiBank_ValidBankPass:1, uiBank_SetBankPass:1 |

## 5. Fluxos que importam ao bot (o roteiro que a própria UI segue)

### 5.1 Venda e compra no NPC (`ui/frm_business_ex.lua`) (OBSERVADO)
Eventos: `event_open_npc_shop` (loja de compra), `event_open_sale_shop` (loja de venda). Janelas `layWorld.frmNpcShopEx` e `layWorld.frmSaleShopEx`.

| etapa | chamada vista no script | assinatura (`lua_assinaturas.tsv`) |
|---|---|---|
| dados da loja | `uiBusinessGetNpcShopInfo(NpcId, NpcObjectId)` | `(int,int)` |
| item da loja | `uiBusinessGetItemInfo(NpcId, NpcObjectId, EV_NPC_SHOP_ITEM_NORMAL (=1) ou _LIMIT (=2), idx)` | `(int,int,int,int)->bool` |
| pôr no carrinho | `uiBusinessAddBuyItem(NpcId, NpcObjectId, tipo, idx)` / `uiBusinessRemoveBuyItem(NpcId, NpcObjectId, idx)` | `(int,int,int,int)->bool` |
| comprar | `uiBusinessBuy(NpcObjectId)` | `(int)->bool` |
| distância | `uiBusinessCheckBuyDistance()`, `uiBusinessCheckSaleDistance()` (chamadas a cada `OnUpdate`) | `()->bool` |
| o que a bolsa pode vender | `uiBusinessGetCanSaleItems()` e `uiBusinessGetSaleItems()` (**sem argumento**) | RAW |
| pôr na lista de venda | `uiBusinessAddSaleItem(objectId)` / `uiBusinessRemoveSaleItem(objectId)` | **`(int)->bool`** |
| vender | `uiBusinessSale(NpcObjectId)` | `(int)->bool` |

- `EV_NPC_SHOP_ITEM_ALL = 3`, `_NORMAL = 1`, `_LIMIT = 2` (exe `0x00933BE3`). Item limitado tem `LimitItemList.Count/MaxCount`.
- O script confirma uma janela de confirmação (`uiMessageBox`) antes de pôr item de valor na lista de venda.
- **Discrepância de uso (OBSERVADO):** o jogo chama `uiBusinessAddSaleItem(dragObjectid)` com 1 argumento; `venda_pela_memoria.py` chama
  `uiBusinessAddSaleItem(N, item)`. Pela regra de leitura do topo da pilha (`lua.md` 2.1) o `N` é ignorado. Funciona hoje, mas é
  acaso: a chamada fiel é `uiBusinessAddSaleItem(item)`.
- O teto de "por volta de 24 itens" anotado no bot **não aparece em nenhum script** (não há constante de limite na venda);
  deve estar no C++ ou no servidor. DESCONHECIDO.

**UTILIDADE PARA O BOT:** (1) alinhar as chamadas de venda às assinaturas reais (risco hoje: nenhum, mas uma mudança de ordem de
argumentos no cliente quebraria calada). (2) Antes de `uiBusinessSale`, o próprio jogo checa a distância com
`uiBusinessCheckSaleDistance()`: dá uma pergunta barata de "estou perto o bastante" sem andar. (3) A compra por comando
(`AddBuyItem` + `Buy`) está inteira nos scripts e nunca foi usada pelo bot (ele só vende).

### 5.2 Leilão (`ui/frm_buy_ex.lua`) (OBSERVADO)
`uiAuctionBrowseItem`, `uiAuctionSetBrowseItemType(tipo, cor)`, `uiAuctionSetBidPrice/SetBidEvId`, `uiAuctionBidItem(bool)`,
`uiAuctionSetSaleItemObjectId/SetSaleDuration/SetSalePrice(base, avista)`, `uiAuctionSaleItem()`, `uiAuctionSaleDiamond()`,
`uiAuctionSaleCancel(pagina)`, `uiAuctionGetHandlingCharge()` (taxa). Constantes `EV_AUCTION_BROWSE_TYPE_*` (ex.: `ALL = 1026`).
**Captcha do leilão:** `ui/frm_game_guard.lua` escuta `EVENT_AuctionBidDiamondCheckPic`, mostra uma imagem
(`uiAuctionGetBidDiamondCheckPic()`) e o jogador digita o texto (`uiAuctionBidDiamondCheckPic(text)`). INFERIDO que é um segundo teste
anti-robô, só no lance de diamante.
**UTILIDADE PARA O BOT:** só importa se um dia o bot tocar o leilão; nesse caso é mais um ponto em que a automação para.

### 5.3 Loot e rolagem (`ui/loot_body_ex.lua`, `ui/frm_itemroll_ex.lua`) (OBSERVADO)
- Eventos: `CEV_NPC_DROP_ITEM_VIEWDROPITEM`, `_LOOTBODYONE`, `_LOOTALL`, `CEV_NPC_DROP_ITEM_ROLL_ITEM`.
- Loot é do **corpo do NPC**, não de item no chão: `uiLootBody_GetViewItemInfo(NpcOid)` lista, `uiLootBody_CanLoot(NpcOid)`,
  **`uiLootBody_LootOne(NpcOid, dropId)`**, `uiLootBody_CancelViewDropItem(NpcOid)` ao fechar, `uiLootBody_AssignItem(a, b, nome)` (líder reparte).
- "Pegar tudo" (`btPickAll`) liga a flag `UI_LootBody_IsLootAll`; o `OnUpdate` pega **um item por ciclo de update**, pulando os que já marcou
  (`item.IsLoot`). O servidor espera um `LootOne` por drop.
- Rolagem: janelas `layWorld.lbLayerRollItem.frmRollItem0..9` (10, `UI_ITEMROLL_FROM_COUNT = 10`). O botão `btRoll` guarda `bRoll=true` e
  esconde a janela; o botão `btCancel` guarda `false`. **O `OnHide` é quem envia:** `uiRollItem_RollItem(bRoll, npcOid, dropId)`.
  A barra de tempo usa `uiRollItem_GetRollItemTimeLimit(npcOid, dropId)`. Assinatura `(bool,int,int)`.

**UTILIDADE PARA O BOT:** `uiRollItem_RollItem(true, npcOid, dropId)` direto dispensa o clique no botão e funciona mesmo com a janela fora
da tela; `false` é "passar". Precisa do par `(npcOid, dropId)` que o evento `CEV_NPC_DROP_ITEM_ROLL_ITEM` entrega à janela (hoje o bot
só aperta o botão). Prova ao vivo pendente.

### 5.4 Usar item, auto-uso e barra (`ui/frm_item_use_ex.lua`, `ui/frm_auto_bar.lua`) (OBSERVADO)
- O caminho de uso de item é `Local_Item_UseItemDispatcher:Use(objectId)`: confere `LClass_ItemFreezeManager:IsFreezed(id)` (recarga local
  do item), pega `uiItemGetBagItemInfoByObjectId`, despacha por `Type` e termina em **`uiItemReleaseItem(objectId, param)`**
  `(int,var)->bool`. Item `BIND_EQUIP` (valor 3) pede confirmação por caixa de mensagem antes (`MSG_ITEM_USE_CONFIRM`).
- `frm_auto_bar.lua` é o **auto-uso de buff do próprio jogo**: a cada `OnUpdate` (se a chave `Switch` está ligada) lê `uiGetMyInfo("EffectList")`,
  e para cada par `(itemId, buffId)` configurado, se o buff **não está** na lista e `uiItemCanUseItem(itemId)` é verdadeiro, chama o
  `Use`. Itens entram na barra por arrastar da bolsa (`EV_UI_SHORTCUT_OWNER_AUTO_BAR`) e a barra reage a `bag_item_added/removed`.
- Atalho de skill (`shortcut_ex.lua`): `uiShortcutSetData/GetData`, `uiSkill_MiscAction(objectid)` (ações fixas: sentar, ataque normal,
  prática, fusão, concentração, autouso, ligadas às constantes `EV_UI_SHORTCUT_OBJECTID_MISC_*`), `uiSkill_ReleaseCurrentCombatPetSkill`,
  `uiSkill_SwitchCurrentCombatPetSkillAutoRelease(id)` (**pet de combate com auto-uso de skill**). Skill do personagem: `frm_skill_use_ex`
  usa `uiSkill_ReleaseSkill(id, param, op)`. Teclas: `uiHotkeySetHotkeyCode`, `uiHotkeySave/Load/BindRole/BindAccount` (`frm_key_settings.lua`).
- Valores úteis: `EV_ITEM_BIND_*` (0 nenhum, 1 preso, 2 ao pegar, 3 ao equipar), `EV_ITEM_TYPE_NODEAD = 90`, `EV_ITEM_TYPE_NODEAD_SUPER = 109`.

**UTILIDADE PARA O BOT:** o jogo já sabe repor buff de item sozinho (auto-bar). Se o bot hoje reaplica comida/pergaminho por timer, dá para
**conferir pela lista de efeitos** (`uiGetMyInfo("EffectList")`) em vez de por tempo, ou até configurar a barra. Precisa medir o formato de `EffectList`.
O `IsFreezed` indica que o cliente guarda uma recarga local por item (convém ler antes de usar poção em sequência).

### 5.5 Morte e reviver (`ui/frm_dead_ex.lua`) (OBSERVADO)
Eventos `EVENT_SelfDie`, `EVENT_SelfRevive`, `CEV_MAAN_REVIVE`, `EVENT_SelfEnterWorld`. A janela decide a cada `OnUpdate`:
- reviver livre depois de contagem: `uiGetCanReviveTimeLeft()` e `uiUserCanRevive()` -> **`uiUserRevive()`** `()->bool`;
- por item: `uiUserCanReviveWithItem(EV_ITEM_TYPE_NODEAD)` (90) ou `..._SUPER` (109) -> `uiUserReviveWithItem(tipo)`;
- pela montaria ("MaAn"): `uiUserReviveWithMaAn()`;
- **`uiUserExcludeItemTypeForAutoRevive(tipo)`**: o jogador pode recusar o auto-reviver por aquele tipo de item (existe um auto-reviver por item);
- punição de morte: `uiUserGetDeadPunish()` (3 valores) e textos `user_dead_dialog1..8`.
**UTILIDADE PARA O BOT:** o bot já mede `uiUserRevive`. Novo: o jogo oferece reviver por item sem esperar a contagem e um sinal de recusa do auto-reviver;
isso é o que decide se uma conta morta volta sozinha.

### 5.6 Missão e diálogo de NPC (`ui/frm_task_ex.lua`, `ui/frm_dialoger_ex.lua`, `ui/frm_task_list_ex.lua`) (OBSERVADO)
`uiTaskAcceptTask(taskid, 1)` (**2 argumentos, o segundo é `1`**), `uiTaskFinishTask(taskid)`, `uiTaskSelectRewardItem(idx)`,
`uiTaskCheckDistance()`, `uiTaskGetTaskInfo(taskid)`, `uiTaskGetTaskDialogNpcInfo()`, `uiNpcDialogCheckDistance()`. Eventos:
`event_show_task_dialog`, `event_interactive_with_npc`, `EV_TASK_DLG_ACCEPT/TRYACCEPT/TRYFINISH` (valores não recuperados).
Confirma a hipótese da rodada 1: `uiTaskAcceptTask(2791)` com 1 argumento vira `(0, 2791)` (argumentos lidos do topo) e por isso derrubou a conexão.
**UTILIDADE PARA O BOT:** qualquer chamada nova de missão deve usar **sempre a aridade do script** (`taskid, 1`). Antes de aceitar/entregar o jogo
confere a distância ao NPC por `uiTaskCheckDistance()`.

### 5.7 Time e convite (`ui/frm_friends_ex.lua`, `ui/frm_team_ex.lua`) (OBSERVADO)
Só estas aparecem nos scripts: `uiTeamInviteByName(nome)`, `uiTeamCanInviteByName(nome)`, `uiTeamGetMemberInfo(i)`, `uiTeamGetCount()`,
`uiTeamGetMemberPetInfo`. O evento é `EVENT_TeamRefresh`. **Não há Lua para aceitar convite**: `frm_newteam` e `frm_groups` só têm `.dat`
(C++). Concorda com o bot (aceite pela engine). Dungeon: `DungeonInvite`, `EnterDungeonRoom`, `uiRequestPopmenu(time, idx)` na sala de coliseu.
**UTILIDADE PARA O BOT:** o aceite de convite não tem caminho Lua; manter o que já funciona (engine).

### 5.8 Anti-robô (ver seção 6) e quedas
Para queda de conexão aparece só o evento `DisconnectServer` (`frm_character_active.lua`) e `EVENT_UpdateConnectionData`; a lógica de queda/relogin
**não está em Lua** (está no C++ e no bot).

### 5.9 Seleção de personagem, entrada no jogo, saída (`ui/lay_select_character2.lua`, `lay_new_character2.lua`, `frm_character_active.lua`, `system_menu_ex.lua`) (OBSERVADO)
- Eventos: `ReceiveServerInfoList`, `ReceiveRoleInfoList`, `SelectCharChanged`, `EVENT_EnterStage`, `EVENT_LeaveStage`, `SelectCharRenameRequest/Result`.
- Lista: `uiCharGetRoleCount(bool)`, `uiCharGetRoleInfo(i, bool)`, `uiCharGetCurrentRoleIndex()`. Escolha: **`uiCharSelectRole(i)`** (base 0, o script usa `index-1`).
  Entrada: **`uiCharEnterGame()`**. Voltar: `uiCharStageReturn()`. Criar/excluir: `uiCharCreateCharacter(nome)`, `uiCharDeleteRole()` (**só com CTRL e SHIFT apertados**, `uiIsKeyPressed`).
  Renomear: `uiCharRename(nome)`. Congelar/apagar: `uiCharSetRoleFreezeState`, `uiCharSetRoleDeleteState`, `uiCharSendActiveRoleOperator`.
- Sair: `uiRequestExitGame()` (botão de sair do menu de sistema). O botão **"voltar para seleção de personagem"** do menu de sistema só faz
  `uiClientMsg("request new version")` (**um stub**); no 6403 não há volta à seleção por esse menu.
- A cena de login (`script/stage/login.lua`) é só câmera/iluminação: `ActorAdd("logint","sdl_abc123")`, `CameraSetProjParams(35, 1.333, 5, 10000)`,
  música `thematic.ogg`. Conta/senha **não passam por Lua**: `lay_login.lua` tem 8 linhas (só trata o evento do botão de vídeo) e o formulário é C++.
**UTILIDADE PARA O BOT:** `uiCharSelectRole(i)` + `uiCharEnterGame()` (já medidos) são exatamente o caminho da UI. `uiCharDeleteRole` exige duas teclas físicas: uma
trava natural contra apagar personagem por engano. Relogin continua sendo C++ + bot; não há atalho Lua para a tela de usuário/senha.

### 5.10 Compra por loja de estoque, barraca e troca (`frm_freeshop_ex`, `frm_businessptop_ex`) (OBSERVADO)
Barraca: `uiStallOpen/Close/Clear`, `uiStallAddStallItem(bolsa, preco?)`, `uiStallSetSlogan`, `uiStallGetSaleItemList`. Troca entre jogadores:
`uiUserTradRequestEx`, `uiUserTradAgree/Refuse`, `uiUserTradeAddItem/RemoveItem/SetMoney/Lock/Confirm/Cancel`; eventos `event_request_trade`,
`event_begin_trade`, `event_lock_trade`, `event_finish_trade`. **Nada disso é usado pelo bot hoje.**

## 6. Anti-robô por inteiro (OBSERVADO, exceto onde marcado)

**Tela (`ui/frm_anti_robot_ex.lua`).** Três janelas: `frmAntiRobotEx` (a pergunta), `frmAntiRobotAlertEx` (aviso piscante com o tempo restante) e
`frmLockUserEx` (conta travada). Eventos: `EVENT_AntiRobotRefreshQuestion`, `RefreshAntiRobotQuestion`, `EVENT_LockUser`, `EVENT_UnlockUser`.
1. Chega o evento -> `uiAntiRobotGetData()` devolve 7 valores: **[1] texto da pergunta, [2] imagem (ou nil), [3..6] as 4 respostas, [7] tempo em segundos**
   (ordem lida de como a tela usa `text#N`; a assinatura C++ empurra 5 textos e 1 inteiro).
2. A janela se põe em posição **aleatória** dentro da área de jogo (`math.random` em `OnShow`), as 4 caixas começam desmarcadas e o `btOk` desabilitado.
3. Marcar uma caixa (`ckb1..ckb4`) habilita o `btOk`. O prazo é `os.clock() + tempo` e a tela mostra `msg_anti_robot1` (m:s).
4. `btOk`: percorre `i = 1..4`, acha a marcada e chama **`uiAntiRobotAnswer(i)`** (`(int)->bool`, **índice de 1 a 4**); se `true`, esconde as duas janelas.
5. `EVENT_LockUser` traz `args[1]` = duração do bloqueio; `frmLockUserEx` mostra o contador e `EVENT_UnlockUser` esconde.

**Regras no pacote (`local/common/config/anti_robot.lua`, comum a todos):**
`OpenFlag 1`, `AutoAskFlag 1`, `MaxAskCount 3`, `AskInterval 1800 s`, `AnswerTimeLimit 180 s`, `LockDuration 600 s`, `LockAskInterval 300 s`,
`TimeoutAnswerWrongFlag 1` (**não responder no prazo conta como errado**).
Resposta certa (`OnAnswerOk`): exp e "nimbus" por faixa de nível (nível < 10: 300/150; 10..29: 800/400; 30..59: 1200/600; 60+: 1800/900), ignorando pergunta de GM (`IsGMAsk`).
**Escada de punição (`OnAnswerWrong`)**, contada por dia (`IncOneDayWrongCnt`): errou com `nAskCnt == 1` -> pergunta de novo (`AskUser`);
senão zera o contador de perguntas e: **1º erro do dia = `LockUser` 10 min; 2º = `BlockAccount` 60 min + `KickUser`; 3º = 360 min + chute; 4º ou mais = 2.880 min (2 dias) + chute.**

**Sobrescrita do servidor internacional (`local/euramerican/config/anti_robot.lua`):**
`Version 2`, `AskInterval = 15*60`, `AnswerTimeLimit = 300`, **`LoginAskFlag = 0`, `AutoAskFlag = 0`**.
INFERIDO que o `local` carrega **depois** do `common` na mesma máquina virtual e por isso vence (o exe carrega os dois: `0x6C4850` chama `0x4DF360` (caminho comum)
e depois `0x4DF330` (caminho `euramerican`); mesma ordem que a rodada 4 achou nos CSV). Se isso vale, no servidor internacional **a pergunta automática periódica
e a pergunta no login estão desligadas**: sobraria a pergunta disparada por GM/denúncia. **Isto não foi provado e a decisão é do servidor**: o cliente só recebe a pergunta.

**UTILIDADE PARA O BOT:** (1) O que o bot deve fazer ao ver `frmAntiRobotEx` visível é **parar e avisar**, não responder: um erro (ou prazo vencido) vira 10 min
de trava e, repetido no dia, banimento de 1 a 48 h. (2) O detector barato é `layWorld.frmAntiRobotEx:getVisible()` (ou o evento). (3) Se o servidor oficial é
mesmo `euramerican`, a chance de a pergunta aparecer sozinha é baixa; vale **olhar o log de meses atrás** para ver se alguma vez a janela apareceu.

## 7. Configuração do pacote (`config/*.lua`)

Valores que os scripts definem na raiz (`common` e `euramerican`, este sobrescreve). A tabela é gerada do pseudo-fonte; funções (fórmulas de exp,
penalidade) estão em `dados/lua/src/local/**/config/*.txt`.

| arquivo | constantes de topo (valor como no pseudo-fonte) |
|---|---|
| `local/common/config/activity.lua` | OpenFlag=1 |
| `local/common/config/anti_robot.lua` | Version=1; OpenFlag=1; AutoAskFlag=1; MaxAskCount=3; AskInterval=(30 * 60); AnswerTimeLimit=180; LockDuration=(10 * 60); LockAskInterval=(5 * 60); TimeoutAnswerWrongFlag=1 |
| `local/common/config/battle.lua` | PkPunish_DropMainTrump=false; PkPunish_DropSubTrump=false; DeBuffWeakTime=30000; Ectype_MinRiderLevel=7 |
| `local/common/config/camera.lua` | CameraEffect=0; ShakeRadian=0; EffectIntensity=0; EffectSpeed=0 |
| `local/common/config/chat.lua` |  |
| `local/common/config/citywar.lua` | OpenFlag=1; State=0; BeginTime=0; LastTime=7200; BroadcastEndFlag=0; MaxDefendCityCount=5; MaxBundCityCount=5; CityMoney=3000000; MaxTopKiller=50; ForbitRegEffectId=7500 |
| `local/common/config/concentrate.lua` | OpenFlag=0; ConcentrateMinLev=30 |
| `local/common/config/consign.lua` | OpenFlag=0; OneDayMaxRelease=3; OneDayMaxReceive=3; MinReleaseLevel=15; MinReceiveLevel=30; HandlingCharge=100 |
| `local/common/config/fishing.lua` | OpenFlag=1; FishingLastTime=15000; ShowFishLastTime=1000; MaxFishingExp=2100; OneDayMaxFishingCnt=99 |
| `local/common/config/floorectype.lua` | OpenFlag=1 |
| `local/common/config/global.lua` |  |
| `local/common/config/god.lua` | OpenFlag=1; GodSysNeedMinLevel=10; GodPowerRecoverPerMinute=1; PractiseConsumeGodPowerPerHour=20; ZxMinUseLev=0 |
| `local/common/config/guild.lua` | GuildMaxLevel=10; GuildCreateNeedMoney=500000; GuildTerrEnable=true; GuildTerrApplyMemberCount=1; GuildTerrApplyMoney=2000000; GuildTerrSceneId=9; GuildTerrContriMoney_Rate=30; GuildTerrContri_EveryDay=600; GuildBankHistoryCount=500; GuildOpTimeMgrNeed=1; GuildOpTimeSenatorNeed=86400; GuildOpTimeLeaderNeed=86400; GuildMaxBundCount=3 |
| `local/common/config/guildwar.lua` | OpenFlag=1; DeclareGuildMinLevel=3; TopKiller=50; DungeonIdx=4; GuildWarState=0; GuildWarBeginTime=0; GuildWarLastTime=3600 |
| `local/common/config/insult.lua` | OpenFlag=1 |
| `local/common/config/misc.lua` | AnswerRightCount=15 |
| `local/common/config/murder.lua` | Murder_Enable=true; Murder_BeMurderedCountPerDay=3; Murder_ApplyMinLevel=10; Murder_BeMurderedMinLevel=20; Murder_RewardMaxMoney=10000000; Murder_RewardMinMoney=10000; Murder_BeMurCntPerDay_Ex=3 |
| `local/common/config/peach.lua` | OpenFlag=1; State=0; BeginTime=0; SceneObjId=0; BeginImmediate=0; LastTime=7200; SceneResId=29; PeachAreaId=2; PeachMaxUserCount=300; PeachEffect=2723; PeachGridSize=10 |
| `local/common/config/pve.lua` | OpenFlag=1; PVEState=0; PVEBeginTime=0; PVELastTime=7260; PVESceneObjId=0; NpcLevel=0; BroadcastEndFlag=0; PVESceneResId=21 |
| `local/common/config/relation.lua` | OpenFlag=1; MaxDelRelationTime=((2 * 24) * 3600); MaxAddIntimatePerDay=3000; RelationDelLimit=300 |
| `local/common/config/run.lua` | OpenFlag=1; MatchLastTime=(120 * 60); MatchBeginTime=0; MatchState=0; TransportNpc1=0; Door1=0; TransportNpc2=0; Door2=0; Match1MaxSendMedia=5; Match2MaxSendMedia=5 |
| `local/common/config/school.lua` | OpenFlag=1; MinStduentReqLev=5; MaxStduentReqLev=20; MinTeacherLev=30; MaxUngraduateStduentCnt=5; TeacherAwardExpRate=0.1; TeacherAwardNimbusRate=0.4; StudentAwardExpRate=0.05; StudentAwardNimbusRate=0.2; GraduateLev=30; AlertReportTimeInterval=(((7 * 24) * 60) * 60); SchoolExpPunishRate=0.05; UserForbidTimeDuration=((6 * 60) * 60); CanAcceptStudent=1 |
| `local/common/config/skill.lua` |  |
| `local/common/config/stall.lua` | OpenFlag=1; MinStallLevel=10; CanBuyWhenStall=0; MaxSloganTextSize=24; MaxStallTalkPageItemSize=255; MaxStallTalkPageItemCount=32; MinStallInterval=80 |
| `local/common/config/stock.lua` | OpenFlag=1; ExchangeBindDiamondRate=0.5; MoneyCharge=0.02; DiamondCharge=0.02 |
| `local/common/config/title.lua` | OpenFlag=0 |
| `local/euramerican/config/anti_robot.lua` | Version=2; AskInterval=(15 * 60); AnswerTimeLimit=300; LoginAskFlag=0; AutoAskFlag=0 |
| `local/euramerican/config/battle.lua` | PkPunish_DropMainTrump=false; PkPunish_DropSubTrump=false; DeBuffWeakTime=30000; Ectype_MinRiderLevel=7 |
| `local/euramerican/config/chat.lua` |  |
| `local/euramerican/config/citywar.lua` | OpenFlag=1; State=0; BeginTime=0; LastTime=7200; BroadcastEndFlag=0; MaxDefendCityCount=5; MaxBundCityCount=5; CityMoney=3000000; MaxTopKiller=50; ForbitRegEffectId=7500 |
| `local/euramerican/config/concentrate.lua` | OpenFlag=1; ConcentrateMinLev=30 |
| `local/euramerican/config/consign.lua` | OpenFlag=1; OneDayMaxRelease=3; OneDayMaxReceive=3; MinReleaseLevel=26; MinReceiveLevel=26; HandlingCharge=100 |
| `local/euramerican/config/dungeon.lua` | DungeonEnable=true; DungeonDebug=false; DungeonTeamCreateNeedLevel=15; DungeonTeamMaxMemberCount=10; DungeonTeamScoreClearWeekDay=0; DungeonTeamScoreClearClock=0; DungeonTeamWeekBonusCount_PvP=20; DungeonTeamWeekBonusCount_PvE=20; DungeonAutoPairInterval=((3 * 60) * 1000) |
| `local/euramerican/config/global.lua` |  |
| `local/euramerican/config/god.lua` | OpenFlag=1; GodSysNeedMinLevel=10; GodPowerRecoverPerMinute=1; PractiseConsumeGodPowerPerHour=20; ZxMinUseLev=0 |
| `local/euramerican/config/guildwar.lua` |  |
| `local/euramerican/config/item.lua` | ItemMaxSmithingLevel=12; ItemSmithing_FailCounter_Enable=true; ItemSmithing_FailCounter_MaxAdd=20; ItemSmithing_TrumpEffect="eff_wlev10"; ItemSmithing_TrumpLink="root"; ItemSmithing_ArmorEffect="eff_alev10"; ItemSmithing_ArmorLink="root"; CanSeeOtherEquipment=true; ItemEffectSmithingLevel=10; ItemRiderEffect="eff_ridelev10"; ItemRiderEffectLink="root"; ItemEffectSmithingLevelTrumpHigh=20; ItemSmithing_TrumpEffectHigh="eff_weapon12" |
| `local/euramerican/config/peach.lua` | OpenFlag=1; State=0; BeginTime=0; SceneObjId=0; BeginImmediate=0; LastTime=3600; SceneResId=29; PeachAreaId=2; PeachMaxUserCount=300; PeachEffect=2723; PeachGridSize=10 |
| `local/euramerican/config/pve.lua` | OpenFlag=1; PVEState=0; PVEBeginTime=0; PVELastTime=7260; PVESceneObjId=0; TransportNpc1=0; BroadcastEndFlag=0; PVESceneResId=21 |
| `local/euramerican/config/run.lua` | OpenFlag=1; MatchLastTime=(120 * 60); MatchBeginTime=0; MatchState=0; TransportNpc1=0; Door1=0; TransportNpc2=0; Door2=0; TransportNpc3=0; TransportNpc4=0; Match1MaxSendMedia=5; Match2MaxSendMedia=5 |
| `local/euramerican/config/school.lua` | KickStudentDayCnt=5; LeaveSchoolDayCnt=3 |
| `local/euramerican/config/stall.lua` | CanBuyWhenStall=1; MaxSloganTextSize=30 |
| `local/server/common/config/game_server.lua` |  |
| `local/server/common/config/npc_drop.lua` |  |

Pontos já cruzados com `regras.md`: pesca (`FishingLastTime 15000`, áreas 90..96, `OneDayMaxFishingCnt 99`), barraca (`MinStallInterval 80`, `CanBuyWhenStall 0`),
`DeBuffWeakTime 30000`, `Ectype_MinRiderLevel 7`. **Novo:** `local/euramerican/config/dungeon.lua` e `item.lua` só existem na versão internacional.
INFERIDO que o exe contém também as classes do servidor (`CGsGuild`, `CGsBattle`, `CGsDungeon`: strings "[CGsGuild::Init] Load guild.lua ERROR!"), por isso carrega
esses `config` no próprio cliente.

## 8. Scripts de servidor, IA e cena embutidos

### 8.1 IA de mob e de cena (`local/server/**/ai/*.lua`) (OBSERVADO)
Cada arquivo define classes `CAI_<id>` (herdam `CAIObject`) onde `<id>` é o **id do NPC na tabela**, e registra `AITable[id]`. Callbacks vistos:
`ctor, OnCreate, OnDead, OnEnterView, OnLeaveBattle, OnEnterBattle, OnFirstBeAttacked, OnHpLower, OnArrive, OnInteractive, OnTaskAccept, OnTaskFinish,
OnSpecialState, OnStartDuel, OnEndDuel, OnUpdate, OnRunaway`. A base está em `local/server/common/table/npc.lua` (5.855 linhas de pseudo-fonte).
Exemplo da rodada anterior revalidado: `ciyunsihuanxidian` (HH): `CAI_264.OnDead` faz `CreateNpc(self.ObjID, 5470, 531, 113, 12)`.

| arquivo | classes CAI_<id> | callbacks | chamadas de API do servidor |
|---|---|---|---|
| `server/common/table/banghuijingji/banghuijingji/ai/guild_war.lua` | 7001, 7002, 7003, 7004, 7005, 7006, 7007, 7008, 7009, 7015, 7016, 7017, 7018, 7019, 7035 | OnCreate, OnDead, OnEnterView, OnSpecialState, OnUpdate, ctor | CreateNpcInDungeon, Say |
| `server/common/table/haidaochaoxue/ai/haidaochaoxue.lua` | 6518, 6519, 6520, 6525, 6598, 6700, 6707, 6750, 6751, 6752, 6753, 6754, 6755, 6756, 6757, 6758, 6760, 6761, 6762, 6765, 6766, 6767, 6768, 6769, 6770, 6771, 6772, 8640, 8641, 8642, 9000, 9001, 9002, 9007, 9024, 9028, 9035, 9049, 9050, 9051, 9052, 9053, 9054, 9055, 9056, 9057, 9059, 9060, 9061, 9064, 9065, 9066, 9067, 9068, 9069, 9070, 9071, 9074, 9075, 9076 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnHpLower, OnLeaveBattle, OnSpecialState, OnUpdate, ctor | CreateNpc, CreateNpcRandom, Say |
| `server/common/table/main/beifangxinshoucun/ai/beifangxinshoucun.lua` | 5368, 5369, 5371 | OnCreate, ctor |  |
| `server/common/table/main/chengdu/ai/chengdu.lua` | 5308, 5309 | OnInteractive, ctor |  |
| `server/common/table/main/chujjc/ai/chujjc.lua` | 5290, 5291 | OnCreate, ctor |  |
| `server/common/table/main/feileiling/ai/feileiling.lua` | 5605, 5630, 5653, 5656 | OnArrive, OnCreate, OnDead, OnHpLower, OnInteractive, OnSpecialState, OnTaskAccept, OnUpdate, ctor | CreateMyEnemy, CreateNpcAtMyPos, Say |
| `server/common/table/main/jingshiyuyingdi/ai/jingshiyuyingdi.lua` | 5602, 5608, 5610, 5629 | OnArrive, OnDead, OnInteractive, OnTaskAccept, OnTaskFinish, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/main/lijiangcun/ai/lijiangcun.lua` | 5503, 5507, 5508, 5509, 5510, 5532, 5541 | OnArrive, OnDead, OnEndDuel, OnHpLower, OnInteractive, OnStartDuel, ctor | CreateNpc, Say |
| `server/common/table/main/ningbiya/ai/ninbiya.lua` | 3104, 5370, 5372 | OnCreate, OnInteractive, ctor | Say |
| `server/common/table/main/xueshan/ai/xueshan.lua` | 9419, 9422 | OnCreate, OnDead, OnInteractive, OnLeaveBattle | CreateNpc, Say |
| `server/common/table/qingluoshanmogong/qingluoshanmogong/ai/cdc.lua` | 4323, 4324, 4325 | AddChild, ClearChild, OnCreate, OnDead, OnHpLower, OnLeaveBattle, ctor | CreateNpc, Say |
| `server/common/table/qiyundong/qiyundong/ai/qiyundong.lua` | 5550, 5551, 5559 | OnDead, OnInteractive, OnSpecialState, ctor | CreateNpc, Say |
| `server/common/table/sbp002/sbp002/ai/sbp002.lua` | 5214, 5317, 5351 | OnCreate, ctor |  |
| `server/common/table/scz003/scz003/ai/scz003.lua` | 7540, 7541, 7554, 7561 | OnCreate, OnDead | CreateNpcRandom |
| `server/common/table/scz004/scz004/ai/scz004.lua` | 7511, 7542, 7555, 7563 | OnCreate, OnDead | CreateNpcRandom |
| `server/common/table/scz005/scz005/ai/scz005.lua` | 7536, 7537, 7556, 7565 | OnCreate, OnDead | CreateNpcRandom |
| `server/common/table/sd002/sd002/ai/liyingqiong.lua` | 6666 | OnArrive, OnCreate, OnInteractive, OnSpecialState, ctor | CreateNpcInDungeonEx, Say |
| `server/common/table/sd002/sd002/ai/monster.lua` | 6664, 6665, 6800, 6802, 6803, 6804, 6805, 6806, 6807, 6809, 6810, 6811, 6812 | CreateSubNpc, OnCreate, OnDead, OnHpLower, OnSpecialState, ctor | CreateNpcInDungeonEx, CreateSubNpc, Say |
| `server/common/table/sfb015/sfb015/ai/sfb015.lua` | 8664, 9201, 9205, 9208, 9209, 9212, 9215, 9218, 9219, 9220, 9221, 9224, 9225, 9226, 9227, 9228, 9229, 9236, 9237, 9238, 9239, 9240, 9244, 9245, 9246, 9247, 9248, 9250, 9251, 9252, 9253, 9254, 9255, 9260, 9281, 9283, 9284, 9285, 9286, 9287, 9288, 9292, 9295, 9296, 9298, 9299, 9300, 9301, 9302, 9305, 9306, 9307, 9308, 9311, 9316, 9317, 9327, 9329, 9330, 9331, 9332, 9333, 9334, 9335, 9336, 9347, 9354, 9355, 9356, 9357, 9358, 9359, 9360, 9361, 9362, 9367, 9368, 9369, 9370, 9371, 9372, 9373, 9374, 9375, 9376, 9378, 9381, 9382, 9383, 9384, 9385, 9386, 9387, 9388, 9392, 9393, 9394, 9395, 9396, 9397, 9398, 9406, 9407, 9408, 9409, 9411, 9414 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnHpLower, OnLeaveBattle, OnRecvDamage, OnSpecialState, OnUpdate, ctor | CreateMyEnemy, CreateNpc, CreateNpcRandom, Say |
| `server/common/table/sfb020/sfb020/ai/sfb020.lua` | 2850, 2851, 2852, 2856, 2857, 2859, 2860, 2867 | CreateMonsterGroup, OnCreate_toRelated, OnDead, OnDead_toRelated, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, OnSpecialState, ResumeInit, ctor | CreateMonsterGroup, CreateNpc, Say |
| `server/common/table/sfb039/01/ai/zygfb_01.lua` | 1602, 1604, 1605, 1606, 1607, 1608, 1609, 1613, 1665, 1666, 1667, 1668, 1669, 1670, 1671, 1672, 1673, 1674, 1675, 1676, 1677, 1678, 1679, 1753 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnInteractive, OnLeaveBattle, OnUpdate, ctor | CreateNpc, CreateNpcRandom |
| `server/common/table/sfb039/02/ai/zygfb_02.lua` | 1637, 1638, 1639, 1643, 1645, 1646, 1647, 1648, 1650, 1651, 1652, 1653, 1654, 1655, 1656, 1657, 1658, 1659, 1660, 1661, 1662, 1663, 1664, 1680, 1681, 1682, 1683, 1684, 1685, 1686, 1687, 1688, 1689, 1690, 1691, 1692, 1693, 1694, 1696 | OnCreate, OnDead, OnEffectAdd, OnEnterBattle, OnLeaveBattle, OnSpecialState, OnUpdate, ctor | CreateNpc, CreateNpcEx, CreateNpcRandom |
| `server/common/table/sfb039/03/ai/zygfb_03.lua` | 1551, 1552, 1553, 1554, 1555, 1556, 1557, 1558, 1559, 1562, 1564, 1565, 1566, 1567, 1568, 1571, 1572, 1573, 1574, 1575, 1576, 1587 | OnArrive, OnCreate, OnDead, OnEffectAdd, OnEnterBattle, OnHpLower, OnLeaveBattle, OnRecvDamage, OnUpdate, ctor | CreateNpc, CreateNpcEx, CreateNpcRandom, Say |
| `server/common/table/sfb039/04/ai/zygfb_04.lua` | 1697, 1698, 1699, 1700, 1701, 1702, 1703, 1704, 1705, 1709, 1710, 1711, 1712 | OnCreate, OnDead, OnEffectAdd, OnEnterBattle, OnHpLower, OnLeaveBattle, OnRecvDamage, OnUpdate, ctor | CreateNpcEx, CreateNpcRandom, Say |
| `server/common/table/sfb043a/sfb043a/ai/sfb043a.lua` | 3538, 3539, 3540, 3542, 3543, 3544, 3545, 3546, 3547, 3548, 3549, 3550, 3551, 3552, 3554, 3555, 3556, 3557, 3564, 3568, 3569, 3570, 3583, 3584, 3585, 3586, 3587, 3588, 3589, 3590, 3591, 3592, 3593, 3594, 3595, 3596, 3597, 3600, 3601, 3602, 3606, 3607, 3608, 3609, 3610, 3611, 3612, 3613, 3614, 3615, 3616, 3617, 3618, 3619, 3620, 3621, 3622, 3623, 3626, 3627, 3628, 3629, 3630, 3631, 3632, 3639, 3640, 3645, 3646, 3647, 3648, 3655, 3656, 3657, 3659, 3660, 3662, 3665, 3680, 3681, 8564 | OnArrive, OnCreate, OnDead, OnEffectAdd, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, OnRecvDamage, OnUpdate, ctor | CreateMyEnemy, CreateNpc, CreateNpcRandom, Say |
| `server/common/table/sfb043b/sfb043b/ai/sfb043b.lua` | 3508, 3509, 3510, 3511, 3512, 3513, 3514, 3518, 3519, 3520, 3521, 3522, 3523, 3524, 3525, 3526, 3527, 3529, 3530, 3531, 3532, 3533, 3577, 3579, 3641, 3642, 3643, 3666, 3669, 3671, 3672, 3673, 3674 | OnCreate, OnDead, OnEffectAdd, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, OnRecvDamage, OnUpdate, ctor | CreateNpc, CreateNpcRandom, Say |
| `server/common/table/sfb054/axiuluowaiwei/ai/axiuluowaiwei.lua` | 11044, 11045, 11046, 11047, 11048, 11050, 11051, 11053, 11054, 11055, 11056, 11061, 11063 | OnCreate, OnDead, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, ctor | CreateNpc, Say |
| `server/common/table/sfb054/gangfenggu/ai/gangfenggu.lua` | 2700, 2764, 2766, 2772, 2773, 2774, 2777, 11034, 11121, 11131, 11134, 11135, 11136, 11148, 11156, 11229, 11230, 11234 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnHpLower, OnInteractive, OnTaskAccept, OnUpdate, ctor | CreateMyEnemy, CreateNpc, CreateNpcEx, CreateNpcRandom, Say |
| `server/common/table/sfb054/yiwangzhidi/ai/yiwangzhidi.lua` | 11001, 11002, 11013, 11017, 11018, 11021, 11022, 11027, 11029, 11036, 11043, 11184, 11195, 11201, 11204 | OnArrive, OnArrivePoint, OnBeCaptured, OnCreate, OnEffectAdd, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, OnTaskAccept, OnUpdate, ctor | CreateMyEnemy, CreateNpc, CreateNpcEx, Say |
| `server/common/table/sfb055/axiuluodown/ai/axiuluodown.lua` | 11067, 11068, 11074, 11081, 11096, 11105, 11107 | OnArrive, OnCreate, OnEnterBattle, OnInteractive, OnLeaveBattle, OnTaskAccept, OnUpdate, ctor | CreateMyEnemy, CreateNpc, Say |
| `server/common/table/sfb055/axiuluoup/ai/axiuluoup.lua` | 11065, 11066, 11088, 11090, 11104, 11106 | OnCreate, OnDead, OnHpLower, OnInteractive, OnLeaveBattle, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/sfb056/jimoyu/ai/jimoyu.lua` | 1714, 1715, 1717, 1718, 1719, 1722, 1723, 3764, 3767, 3769, 3770, 3771, 3772, 3773, 3778, 3779, 3781, 3783, 3786, 3787, 3789, 3790, 3793, 3795, 3796, 3802, 3804, 3805, 3806, 3807, 3810, 3812, 3813, 3819, 3820, 3823, 3825, 3826, 3827, 3828, 3833, 3834, 3835, 3841, 3842, 3845, 3846, 3847, 3848, 3850, 3853, 3856, 3857 | OnCreate, OnDead, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, OnUpdate, ctor | CreateNpc, CreateNpcEx, CreateNpcRandom, Say |
| `server/common/table/sfb077/xingchentai/ai/xingchentai.lua` | 3829, 9416, 9500 | OnDead, OnEnterBattle, OnInteractive, OnLeaveBattle, OnTaskAccept, OnUpdate, ctor | CreateNpc, CreateNpcEx, Say |
| `server/common/table/sptfb/sptfb_a/ai/sptfb.lua` | 8422, 8423, 8424, 8425, 8426, 8427, 8428, 8429, 8430, 8438, 8439, 8440, 8441, 8442 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnLeaveBattle, OnUpdate, ctor |  |
| `server/common/table/spve001/spve001c/ai/snake.lua` | 5406, 5407 | OnDead, ctor |  |
| `server/common/table/spve001/spve001d/ai/boss.lua` | 5363 | OnCreate, OnDead, OnEnterBattle, OnEnterView, OnSpecialState, OnUpdate, ctor | CreateNpc |
| `server/common/table/spve001/spve001e/ai/flower.lua` | 5379, 5380, 5383, 5411, 5412, 5413, 5414, 5415 | OnCreate, OnDead, OnEnterView, OnSpecialState, ctor | CreateNpc |
| `server/common/table/spve001/spve001f/ai/boss.lua` | 5374 | OnDead, OnEnterBattle, ctor | Say |
| `server/common/table/wanzhujian/wanzhujian/ai/wanzhujian.lua` | 5339, 5340, 5341, 5342 | OnInteractive, ctor | Say |
| `server/common/table/world2/anledao/ai/anledao.lua` | 6203, 6206, 6211, 6217, 6301, 6406, 6470, 6472, 6484, 6485 | OnArrive, OnArrivePoint, OnBeCaptured, OnCreate, OnDead, OnEnterBattle, OnInteractive, OnSpecialState, OnTaskAccept, OnTaskFinish, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/world2/eguixia/ai/eguixia.lua` | 5465 | OnDead |  |
| `server/common/table/world2/feihongdao/ai/feihongdao.lua` | 6264, 6310, 6311 | OnArrive, OnArrivePoint, OnBeCaptured, ctor | Say |
| `server/common/table/world2/funiudao/ai/funiudao.lua` | 6275, 6282, 6307, 6314, 6315, 6316, 6424, 6480, 6495 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnSpecialState, OnTaskAccept, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/world2/nanmingjiao/ai/nanmingjiao.lua` | 6367, 6414, 6430, 6439, 6443 | OnArrive, OnCreate, OnEndDuel, OnHpLower, OnInteractive, OnSpecialState, OnStartDuel, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/world2/tongyedao/ai/tongyedao.lua` | 6286, 6287, 6292, 6309, 6348, 6398, 6450, 6463 | OnArrivePoint, OnBeCaptured, OnCreate, OnDead, OnHpLower, OnSpecialState, OnTaskAccept, ctor | CreateNpc, Say |
| `server/common/table/world2/yuelongcun/ai/yuelongcun.lua` | 6411, 6431, 6432, 6433, 6434, 6435, 6453, 6454, 6455, 6456 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnLeaveBattle | Say |
| `server/common/table/world2/ziyundao/ai/ziyundao.lua` | 6325, 6329, 6334, 6335, 6337, 6338, 6347, 6399, 6507 | OnArrive, OnArrivePoint, OnBeCaptured, OnCreate, OnDead, OnEndDuel, OnEnterBattle, OnHpLower, OnInteractive, OnStartDuel, OnTaskAccept, OnUpdate, ctor | CreateMyEnemy, CreateNpc, Say |
| `server/common/table/world2/ziyungong/ai/ziyungong.lua` | 6352, 6369, 6370, 6380, 6390, 6391, 6392, 6393, 6394, 6498, 6499, 6500, 6501, 6502 | OnArrive, OnArrivePoint, OnBeCaptured, OnCreate, OnDead, OnEndDuel, OnEnterBattle, OnHpLower, OnInteractive, OnStartDuel, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/world4/guhuangdg/ai/guhuangdg.lua` | 1871, 1880, 2124, 2125, 2126, 2144, 2155, 2156, 2288, 2290, 2291, 2292, 2408, 2409, 2410, 2412, 2457, 2458, 2482, 2618 | OnArrive, OnCreate, OnDead, OnEffectAdd, OnEnterBattle, OnHpLower, OnInteractive, OnTaskAccept, OnTaskFinish, OnUpdate, ctor | CreateNpc, CreateNpcRandom, Say |
| `server/common/table/world4/guhuangql/ai/guhuangql.lua` | 1836, 1855, 1895, 2164, 2175, 2196, 2620, 2645, 2646, 2647, 2648, 2691, 2692 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnTaskAccept, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/world4/guhuangrh/ai/guhuangrh.lua` | 1788, 1819, 2503, 2504, 2505, 2506, 2508, 2519, 2670, 2680, 2681, 2682, 2683, 2684 | OnArrive, OnCreate, OnDead, OnInteractive, OnTaskAccept, OnTaskFinish, OnUpdate, ctor | CreateNpc, CreateNpcEx, CreateNpcRandom, Say |
| `server/common/table/world4/guhuangyq/ai/guhuangyq.lua` | 1772, 1807, 1809, 1813, 1816, 1898, 2420, 2425, 2483, 2486, 2488, 2523, 2524, 2525, 2638, 2640, 2641, 2642, 2643, 2644 | OnArrive, OnCreate, OnDead, OnEndDuel, OnHpLower, OnInteractive, OnRecvDamage, OnStartDuel, OnTaskAccept, OnTaskFinish, OnUpdate, ctor | CreateMonster, CreateMyEnemy, CreateNpc, CreateNpcRandom, Say |
| `server/common/table/world4/lubu/ai/lubu.lua` | 1184, 1185 | OnCreate, OnEnterBattle, OnLeaveBattle, ctor | CreateNpc, Say |
| `server/common/table/world4/xiaorenguojia/ai/xiaorenguojia.lua` | 472, 481, 482, 483, 484, 485, 486, 487, 489, 491, 1362 | OnCreate, OnDead, OnEndDuel, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, OnStartDuel, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/world4/xiaorenguowc/ai/xiaorenguowc.lua` | 1129, 1318, 1323, 1478, 1479, 1492, 1764, 2707, 2708, 2720, 2727 | OnArrive, OnArrivePoint, OnBeCaptured, OnCreate, OnDead, OnEnterBattle, OnHpLower, OnLeaveBattle, OnSpecialState, OnTaskAccept, OnUpdate, ctor | CreateNpc, Say |
| `server/common/table/xuanshizhijie/xuanshizhijie/ai/xuanshizhijie.lua` | 5659, 5693 | OnEnterBattle, ctor | Say |
| `server/common/table/yinfengdong/yinfengdong/ai/yinfengdong.lua` | 5158, 5159, 5161, 5162, 5163, 5164, 5165, 5166, 5167, 5168, 5169, 5172, 5173, 5174, 5175, 5176, 5177, 5178, 5179, 5180, 5181, 5192 | OnCreate, OnDead, OnEnterBattle, OnHpLower, OnInteractive, OnSpecialState, ctor | CreateNpc, CreateNpcDis, Say |
| `server/common/table/youanmilin/youanmilin/ai/youanmilin.lua` | 5675, 5681, 5682, 5684 | OnArrive, OnCreate, OnDead, OnHpLower, OnInteractive, OnSpecialState, OnTaskAccept, OnUpdate, ctor | CreateMyEnemy, CreateNpc, Say |
| `server/common/table/yunlingshanshexue/yunlingshanshexue/ai/yunlingshanshexue.lua` | 157 | CreateMonsterGroup, OnCreate, OnDead, OnInteractive, OnSpecialState, OnUpdate, ResumeInit, ctor | CreateMonsterGroup, CreateNpc, Say |
| `server/euramerican/table/ciyunsihuanxidian/ciyunsihuanxidian/ai/ciyunsihuanxidian.lua` | 264 | OnDead, ctor | CreateNpc |
| `server/euramerican/table/guihuashanfuben/guihuashanfuben/ai/guihuashanfuben.lua` | 4681 | OnDead, ctor | CreateNpc |
| `server/euramerican/table/qingluoshanmogong/qingluoshanmogong/ai/qingluoshanmogong.lua` |  | OnDead | CreateNpc |
| `server/euramerican/table/qixingtai/qixingtai/ai/qixingtai.lua` | 4615 | OnDead | CreateNpc |
| `server/euramerican/table/sfb019/ai/sfb019.lua` | 8706, 8707, 8708, 8709, 8710, 8711, 8712, 8716, 8717, 8718, 8719, 8720, 8721, 8722, 8723, 8724, 8725, 8726, 8727, 8728, 8729, 8730, 8731, 8732, 8733, 8734, 8735, 8736, 8737, 8738, 8739, 8740, 8741, 8743, 8744, 8745, 8747, 8748, 8749, 8750, 8753, 8754, 8760, 8762, 8766, 8769, 8770, 8771, 8772, 8773, 8777, 8778, 8779, 8780, 8781, 8783, 8785, 8792, 8793, 8794, 8795, 8803, 8807, 8823, 8824, 8825, 8826, 8827, 8828, 8829, 8831, 8832, 8833, 8834, 8846, 8847, 8851, 8858, 8859, 8861, 8862, 9706, 9707, 9708, 9709, 9710, 9711, 9712, 9716, 9717, 9718, 9720, 9721, 9722, 9724, 9726, 9728, 9730, 9732, 9734, 9735, 9736, 9737, 9738, 9739, 9740, 9741, 9743, 9744, 9745, 9747, 9748, 9749, 9750, 9753, 9754, 9760, 9762, 9766, 9769, 9770, 9771, 9772, 9773, 9777, 9778, 9779, 9780, 9781, 9783, 9785, 9792, 9793, 9794, 9795, 9803, 9807, 9823, 9824, 9825, 9826, 9827, 9828, 9829, 9831, 9832, 9833, 9834, 9846, 9847, 9851, 9858, 9859, 9861, 9862 | OnArrive, OnCreate, OnDead, OnEnterBattle, OnHpLower, OnInteractive, OnLeaveBattle, OnRecvDamage, OnSpecialState, OnUpdate, ctor | CreateNpc, CreateNpcRandom, Say |
| `server/euramerican/table/spve001/spve001c/ai/snake.lua` | 5406, 5407 | OnDead, ctor | CreateNpc |
| `server/euramerican/table/spve001/spve001d/ai/boss.lua` | 5363, 5463, 5491 | OnCreate, OnDead, OnEnterBattle, OnEnterView, OnSpecialState, OnUpdate, ctor | CreateNpc, CreateNpcRandom |
| `server/euramerican/table/spve001/spve001e/ai/flower.lua` | 5379 | OnDead, ctor | CreateNpc, CreateNpcRandom |
| `server/euramerican/table/spve001/spve001f/ai/boss.lua` | 5354, 5374 | OnDead, OnEnterBattle, ctor | CreateNpcRandom, Say |
| `server/euramerican/table/yunlingshanshexue/yunlingshanshexue/ai/yunlingshanshexue.lua` | 157 | CreateMonsterGroup, OnCreate, OnDead, OnInteractive, OnSpecialState, OnUpdate, ResumeInit, ctor | CreateMonsterGroup, CreateNpc, Say |

### 8.2 API do motor chamada por esses scripts (INFERIDO como "API do servidor")
Chamadas `Nome(` em scripts de `local/**` sem definicao nos scripts (= API do motor): `Accept`(5), `ActiveAI`(6), `ActiveNpcRebornArea`(57), `ActivePatrol`(122), `AddAllEnemyEffect`(5), `AddCameraPos`(1), `AddChild`(12), `AddCreEff`(2), `AddDefaultInputBoxCallBack`(2), `AddDefaultMessageBoxCallBack`(4), `AddDefaultPopupMenuCallBack`(1), `AddEffcet`(2), `AddEffect`(597), `AddEffectEx`(4), `AddExp`(1), `AddGodSkill`(4), `AddItem`(36), `AddKillActor`(1), `AddNimbus`(5), `AddPathNpc`(456), `AddSceneEffect`(1), `AddTeacherPoint`(3), `AddTeamToHateList`(14), `AddToHateList`(148), `AddToHateList_Ex`(116), `AddUserExp`(1), `AddUserNimbus`(1), `AddWidgetCallBack`(7), `AntiAddUserExp`(4), `AntiAddUserNimbus`(4), `AppendText`(1), `AskUser`(1), `AutoAddSmithingGem`(2), `Begin`(4), `BeginGuildWar`(1), `BeginIteratorSceneCreature`(1), `BeginPVE`(1), `BeginRun`(2), `BlockAccount`(3), `BroadcastMedia`(24), `BroadcastMediaEx`(1), `Bulletin`(11), `CalcAvgLevel`(3), `CallWidgetCallBackFunction`(1), `CanFinish`(5), `CanLoot`(4), `CanNotLoot`(1), `CanTransDefender`(3), `CenterMsg`(4), `CheckDistance`(4), `CheckDoingTask`(60), `CheckEffect`(20), `CheckPlayerDoingTask`(1), `CheckStopUseSkill`(3), `CheckUseSkill`(374), `CheckUseSkillEx`(11), `CheckUserDoingTask`(86), `CheckUserHaveItem`(9), `ChuanSong`(1), `Clear`(1), `ClearAskCount`(1), `ClearChild`(15), `ClearPose`(4), `ControlActiveNpcRebornArea`(4), `CopyHateList`(122), `CopyHateList_Ex`(61), `CreSetPositionById`(47), `CreateActiveNpc`(3), `CreateCodeItemAddMailByDBId`(2), `CreateCodeItemAddMailToDungeonTeam`(5), `CreateCondition_TaskSelectNpc`(1), `CreateDesc`(16), `CreateItemAndMail`(93), `CreateItemAndMailToTeacher`(11), `CreateMonster`(7), `CreateMonsterGroup`(20), `CreateMyEnemy`(133), `CreateNewDataByFormat`(3), `CreateNpc`(1155), `CreateNpcAtMyPos`(10), `CreateNpcDis`(1), `CreateNpcEx`(59), `CreateNpcInDungeon`(37), `CreateNpcInDungeonEx`(347), `CreateNpcRandom`(182), `CreateProcessAcceptTask`(2), `CreateProcessAddTrace`(1), `CreateProcessDoTask`(4), `CreateProcessExcutor`(5), `CreateProcessFinishTask`(2), `CreateProcessKillDropNpc`(1), `CreateProcessKillDropNpc_Buy`(1), `CreateProcessKillDropNpc_KillNpc`(1), `CreateProcessKillDropNpc_Normal`(1), `CreateProcessKillDropNpc_PickNpc`(1), `CreateProcessKillNpc`(1), `CreateProcessKillNpc_Normal`(1), `CreateProcessRelatedNpc`(1), `CreateProcessRelatedNpc_Catch`(1), `CreateProcessRelatedNpc_Convoy`(1), `CreateProcessRelatedNpc_Duel`(1), `CreateProcessRelatedNpc_Guard`(1), `CreateProcessSkip`(4), `CreateProcessSkip_HeadId`(2), `CreateProcessUseItem`(1), `CreateProcessUseItem_Normal`(2), `CreateProcessUseItem_Pos`(1), `CreateProcessUseItem_ToGetItem`(1), `CreateProcessUseItem_ToNpc`(1), `CreateProcessUseItem_ToNpc_GetItem`(1), `CreateSceneNpc`(547), `CreateSubNpc`(3), `CreateTask`(5), `DeleActiveNpc`(5), `Delete`(10), `DialogId`(5), `DialogType`(7), `Die`(109), `DisActiveAI`(1), `DisActivePatrol`(79)

### 8.3 Outros (OBSERVADO)
- `script/npclocation*.lua`: tabelas `NpcLocation[i] = {a, x, y, b}` (ex.: `{24, 388, -160, 1}`) e, nas dungeons PvP, rotas de patrulha como texto `"611 138;623 159;..."`,
  listas de ids de spawn (`SpawnNpcCount`, `SpawnBossCount`). Pela frente `pacote.md` o registro é `{npc_typeid, x, y, direcao}` (`a` = tipo de NPC, `b` = direção).
- `script/dungeon/dungeon_base.lua`: constantes de dungeon (`EV_DUNGEON_BEGIN 1`, `END 2`, `1SEC_TIMER 3`, `ACTOR_DEAD 20`, `ACTOR_REVIVE 21`, `MASS_CREATE 50`...;
  facções `1, 2, 4 (observador), 8 (neutro)`; `DUNGEON_PVE = 1`).
- `local/common/table/area_*.lua` (149): cada cena define `OnAreaLoaded` (`RenderLoad("maps/<cena>/<cena>.xml")`) e `OnAreaClosing`; prefixos `area_pk_*` são as versões PvP.
- `local/server/common/script/ectype/ectype_mgr.lua` e `ectype_class.lua`: gerente e classe base de instância (já resumidos em `regras.md`).
- `local/server/common/config/world_event/*.lua` (6): eventos de mundo (nomes em pinyin: `gui_ying_nie`, `kongquehe_diyuyanmoi`, `nv_cun_bao_dong`...).

**UTILIDADE PARA O BOT:** (1) `CAI_<id>.OnDead` diz o que nasce quando um mob morre (HH: NPC 5470 em (531,113)); um `grep OnDead` por cena responde "o que vem depois do boss"
sem esperar ao vivo. (2) As rotas de patrulha e as listas de spawn de `npclocation` dão posições de referência por cena (precisam de prova ao vivo e de decifrar `a`/`b`).

## 9. Eventos e chamadas

### 9.1 Eventos (264) (OBSERVADO)
Os nomes com `CEV_`, `EVENT_`, `event_` e os soltos (`DisconnectServer`, `AfterInit`, `BeginChat`...). Tabela gerada de `dados/lua/eventos.tsv`:

| evento | onde aparece |
|---|---|
| `AddMapNote` | `frm_world_map_ex.lua`, `frm_worldmap_ex.lua` |
| `AfterInit` | `system_data.lua` |
| `BeginChat` | `chat_ex.lua` |
| `BeginDungeonRoom` | `frm_coliseum_ex.lua` |
| `CEV_ACTION_SELF_MOVE` | `frm_make_ex.lua` |
| `CEV_BANK_NEED_PASS` | `warehouse_pass_ex.lua` |
| `CEV_BANK_RECVITEM_UPDATE_DEFAULT` | `system_data.lua`, `frm_warehouse_ex.lua` |
| `CEV_BANK_RECVITEM_UPDATE_ULTRABAG` | `frm_warebag_ex.lua` |
| `CEV_BANK_RECVITEM_UPDATE_ULTRAITEM` | `frm_warebag_ex.lua` |
| `CEV_BANK_RECV_DATA` | `system_data.lua`, `frm_warebag_ex.lua`, `frm_warehouse_ex.lua` |
| `CEV_BANK_RECV_MONEY_UPDATE` | `frm_warehouse_ex.lua` |
| `CEV_BANK_SET_PASS` | `warehouse_pass_ex.lua` |
| `CEV_BANK_SET_PASS_RESULT` | `warehouse_pass_ex.lua` |
| `CEV_BANK_ULTRABAGSELECT` | `frm_addbag_ex.lua` |
| `CEV_COMBAT_PET_RECALLED` | `frm_actpet_ex.lua`, `shortcut_ex.lua` |
| `CEV_COMBAT_PET_RELEASED` | `shortcut_ex.lua` |
| `CEV_GAMESTAGE_GAME_ONKEYDOWN` | `frm_make_ex.lua` |
| `CEV_GUILD_BANK_DATA_CHANGED` | `frm_guildwarehouse_ex.lua` |
| `CEV_GUILD_CREATE_UI_SHOW` | `frm_guild_ex.lua` |
| `CEV_GUILD_HOUSEHOLD_UPDATE` | `frm_guild_ex.lua` |
| `CEV_GUILD_MEMBER_DATA_CHANGED` | `frm_guild_ex.lua` |
| `CEV_GUILD_MEMBER_TO_LEFT` | `frm_guild_ex.lua` |
| `CEV_GUILD_ONPOPMENU_MEMBER_INFO` | `frm_guild_ex.lua` |
| `CEV_GUILD_RECV_BANK_HISTORY` | `frm_guildwarehouse_ex.lua` |
| `CEV_GUILD_RECV_GUILD_BANK_DATA` | `frm_guildwarehouse_ex.lua` |
| `CEV_GUILD_REFRESH_REQ_LIST` | `frm_guildregister_ex.lua` |
| `CEV_GUILD_SELF_LEFT` | `frm_guild_ex.lua` |
| `CEV_GUILD_SELF_REAL_DESTROY` | `frm_guild_ex.lua`, `frm_guildwarehouse_ex.lua` |
| `CEV_ITEMPOINTS_SHOW` | `frm_itempoint_ex.lua` |
| `CEV_ITEM_CHANGEHEADPIC_SHOW` | `frm_disguise_ex.lua` |
| `CEV_ITEM_ENCHANT_RESULT` | `frm_makestone_ex.lua` |
| `CEV_ITEM_ENCHANT_SHOW` | `frm_makestone_ex.lua` |
| `CEV_ITEM_FUSE_RESULT` | `frm_blend_ex.lua` |
| `CEV_ITEM_IDENTIFY_RESULT` | `frm_build_ex.lua` |
| `CEV_ITEM_IDENTIFY_SHOW` | `frm_build_ex.lua` |
| `CEV_ITEM_RECV_COMPOSE_BEGIN` | `frm_make_ex.lua` |
| `CEV_ITEM_RECV_COMPOSE_END` | `frm_make_ex.lua` |
| `CEV_ITEM_RECV_COMPOSE_LIST` | `frm_make_ex.lua` |
| `CEV_ITEM_RELATIONADDINTIMATE_SHOW` | `frm_relation_addpoint_ex.lua` |
| `CEV_ITEM_SMITHING_RESULT` | `frm_create_ex.lua`, `frm_create_ex.lua` |
| `CEV_ITEM_SMITHING_SHOW` | `frm_create_ex.lua`, `frm_create_ex.lua` |
| `CEV_ITEM_UPTATE_WEAPON_BEGIN` | `frm_practice_ex.lua` |
| `CEV_ITEM_UPTATE_WEAPON_END` | `frm_practice_ex.lua` |
| `CEV_MAAN_REVIVE` | `frm_dead_ex.lua` |
| `CEV_NONCOMBAT_PET_RECALLED` | `frm_smallpet_ex.lua` |
| `CEV_NPC_DROP_ITEM_LOOTALL` | `loot_body_ex.lua` |
| `CEV_NPC_DROP_ITEM_LOOTBODYONE` | `loot_body_ex.lua` |
| `CEV_NPC_DROP_ITEM_ROLL_ITEM` | `frm_itemroll_ex.lua` |
| `CEV_NPC_DROP_ITEM_VIEWDROPITEM` | `loot_body_ex.lua` |
| `CEV_PET_CURRENT_COMBAT_PET_CHANGED` | `frm_actpet_ex.lua` |
| `CEV_PET_RECV_DATA_CHANGED` | `frm_pet_ex.lua`, `shortcut_ex.lua` |
| `CEV_PET_RECV_PETVIEW_SHOW` | `frm_pet_ex.lua` |
| `CEV_PET_SMALLPET_DATA_CHANGED` | `frm_smallpet_ex.lua` |
| `CEV_PET_VIEW_COMBATPET` | `frm_actpet_ex.lua` |
| `CEV_PET_VIEW_SMALLPET` | `frm_smallpet_ex.lua` |
| `CEV_REFRESH_MAAN` | `frm_saddle.lua` |
| `CEV_REFRESH_MAAN_PUTINTO` | `frm_saddle.lua` |
| `CEV_REFRESH_REFINESTONE` | `frm_gemrefine_ex.lua` |
| `CEV_REFRESH_RIDERSPEED` | `frm_riderspeed_ex.lua` |
| `CEV_REFRESH_STICKHOLE` | `frm_dakong_ex.lua`, `frm_gemstone_inlay.lua` |
| `CEV_REFRESH_STONE` | `frm_gemstone_inlay.lua` |
| `CEV_REFRESH_UPDATESTONE` | `frm_gemrefine_ex.lua` |
| `CEV_USER_HEADPIC_CHANGED` | `frm_self_ex.lua` |
| `CEV_USER_LIFESKILL_COMPOSE_REFRESH` | `frm_make_ex.lua` |
| `CEV_WAR_RECV_UPDATE_WAR_DATA` | `frm_citywar_ex.lua` |
| `CEV_WAR_RECV_WAR_INFO` | `frm_citywar_ex.lua` |
| `ClearAllMapNote` | `frm_world_map_ex.lua`, `frm_worldmap_ex.lua` |
| `CloseDungeonRoom` | `frm_coliseumroominfo_ex.lua`, `frm_coliseumroominfo_ex.lua` |
| `ConfigChange` | `frm_help_prompt_ex.lua`, `shortcut_ex.lua` |
| `Cre GodLevelUp` | `frm_user_ex.lua` |
| `Cre ShowAttrib Changed` | `frm_buy.lua`, `frm_buy_ex.lua`, `frm_item_ex.lua`, `frm_user_ex.lua` |
| `DisconnectServer` | `frm_character_active.lua` |
| `DungeonInvite` | `frm_coliseumroominfo_ex.lua`, `frm_coliseumroominfo_ex.lua` |
| `EVENT_AntiRobotRefreshQuestion` | `frm_anti_robot_ex.lua` |
| `EVENT_AuctionBidDiamondCheckPic` | `frm_game_guard.lua` |
| `EVENT_AuctionBrowseUpdate` | `frm_buy_ex.lua` |
| `EVENT_AuctionUpdate` | `frm_buy_ex.lua` |
| `EVENT_BagContainerRefresh` | `frm_item_ex.lua` |
| `EVENT_BuyFacePack` | `chat_ex.lua` |
| `EVENT_CalendarEventCreateRep` | `frm_calendar.lua` |
| `EVENT_CalendarEventDeleteRep` | `frm_calendar.lua` |
| `EVENT_CalendarEventStart` | `frm_calendar.lua` |
| `EVENT_CalendarEventSyncFromOther` | `frm_calendar.lua` |
| `EVENT_CalendarNewDay` | `frm_calendar.lua` |
| `EVENT_CalendarUpdateOne` | `frm_calendar.lua` |
| `EVENT_EnterStage` | `lay_new_character2.lua`, `lay_select_character2.lua` |
| `EVENT_GlobalDragOut` | `shortcut_ex.lua` |
| `EVENT_ItemMurder_PopmenuUsed` | `frm_killertip_ex.lua` |
| `EVENT_ItemSeeOtherEquipShow` | `frm_itemlook_ex.lua` |
| `EVENT_ItemUseIndirect` | `frm_add_extend_bag.lua`, `frm_apart_ex.lua`, `frm_blessingscard.lua`, `frm_input_information.lua`, `frm_item_use_ex.lua` ... |
| `EVENT_ItemUseRider` | `frm_saddle.lua` |
| `EVENT_LeaveStage` | `lay_new_character2.lua` |
| `EVENT_LocalGurl` | `frm_addrelation_ex.lua`, `frm_argescale_pve.lua`, `frm_boss_ex.lua`, `frm_change_ex.lua`, `frm_dakong_ex.lua` ... |
| `EVENT_LockUser` | `frm_anti_robot_ex.lua` |
| `EVENT_MouseMoveLeaveCreature` | `scene_hint_ex.lua` |
| `EVENT_MouseMoveOnCreature` | `scene_hint_ex.lua` |
| `EVENT_NewHelpPrompt` | `frm_help_prompt_ex.lua`, `frm_help_prompt_review.lua`, `lay_world.lua`, `lay_world_ex.lua` |
| `EVENT_ON_USER_AUTO_WALK` | `system_data.lua`, `frm_world_map_ex.lua`, `frm_worldmap_ex.lua`, `system_assistant_userhelp.lua` |
| `EVENT_OPEN_BOOK_TO_SHOW` | `itembook.lua` |
| `EVENT_OnConcentrateFlagChanged` | `frm_concentrate.lua` |
| `EVENT_OpenTeacherPointChange` | `frm_teachpoint_ex.lua` |
| `EVENT_OtherLeaveWorld` | `frm_itemlook_ex.lua` |
| `EVENT_OtherStallStateChanged` | `system_data.lua`, `frm_freeshop_ex.lua`, `system_assistant_userhelp.lua` |
| `EVENT_Peach_RefreshRegistrationList` | `frm_dengjipai.lua` |
| `EVENT_Peach_RegistrationResult` | `frm_dengjipai.lua` |
| `EVENT_RefreshOtherStallSlogan` | `frm_freeshop_ex.lua` |
| `EVENT_RefreshStallSlogan` | `frm_freeshop_ex.lua` |
| `EVENT_ReleaseProgressBegin` | `release_progress_ex.lua` |
| `EVENT_ReleaseProgressEnd` | `release_progress_ex.lua` |
| `EVENT_ReleaseProgressSynchronizRate` | `release_progress_ex.lua` |
| `EVENT_RemindRefresh` | `frm_help_prompt_ex.lua` |
| `EVENT_SelfAreaChanged` | `area_hint_ex.lua` |
| `EVENT_SelfDie` | `system_data.lua`, `frm_dead_ex.lua`, `system_assistant_userhelp.lua` |
| `EVENT_SelfEnterScene` | `frm_almaintegral.lua`, `frm_argescale_pve.lua`, `frm_dialoger_ex.lua` |
| `EVENT_SelfEnterWarArea` | `area_hint_ex.lua` |
| `EVENT_SelfEnterWorld` | `system_data.lua`, `chat_ex.lua`, `frm_alern.lua`, `frm_auto_bar.lua`, `frm_build_ex.lua` ... |
| `EVENT_SelfEquipmentChanged` | `system_data.lua`, `frm_concentrate.lua`, `frm_item_ex.lua`, `system_assistant_userhelp.lua` |
| `EVENT_SelfEquipmentEquiped` | `system_data.lua`, `frm_concentrate.lua`, `frm_item_ex.lua`, `frm_saddle.lua`, `system_assistant_userhelp.lua` |
| `EVENT_SelfEquipmentUnequiped` | `system_data.lua`, `frm_concentrate.lua`, `frm_item_ex.lua`, `frm_saddle.lua`, `system_assistant_userhelp.lua` |
| `EVENT_SelfLeaveWarArea` | `area_hint_ex.lua` |
| `EVENT_SelfLevelUp` | `system_data.lua`, `frm_entrustissue.lua`, `frm_newplay_ex.lua`, `frm_task_list_ex.lua`, `lay_world.lua` ... |
| `EVENT_SelfPetRefresh` | `frm_combat_pet_ex.lua` |
| `EVENT_SelfRefresh` | `frm_self_ex.lua`, `lay_world_ex.lua` |
| `EVENT_SelfRegionChanged` | `frm_nearby_user_npc.lua` |
| `EVENT_SelfRevive` | `frm_dead_ex.lua` |
| `EVENT_SelfStallStateChanged` | `system_data.lua`, `frm_freeshop_ex.lua`, `system_assistant_userhelp.lua` |
| `EVENT_SendChannelChanged` | `chat_ex.lua` |
| `EVENT_SendMailResult` | `frm_mail_ex.lua` |
| `EVENT_SetPrivySendName` | `chat_ex.lua` |
| `EVENT_SetSendChannel` | `chat_ex.lua` |
| `EVENT_Shortcut_Update` | `shortcut_ex.lua` |
| `EVENT_ShowUiHelpHint` | `new_player_help.lua` |
| `EVENT_ShowUiKeyWordHelpHint` | `new_player_help.lua` |
| `EVENT_StallTradeRecordBuy` | `frm_freeshop_ex.lua` |
| `EVENT_StallTradeRecordSell` | `frm_freeshop_ex.lua` |
| `EVENT_TargetRefresh` | `frm_mem_state.lua`, `frm_target_ex.lua` |
| `EVENT_TeamRefresh` | `system_data.lua`, `frm_team_ex.lua`, `system_assistant_userhelp.lua` |
| `EVENT_ToggleAutoBar` | `frm_auto_bar.lua` |
| `EVENT_ToggleCalendar` | `frm_calendar.lua` |
| `EVENT_ToggleConcentrate` | `frm_concentrate.lua` |
| `EVENT_ToggleCrystalShop` | `frm_pointshop.lua` |
| `EVENT_TogglePointShop` | `frm_pointshop.lua` |
| `EVENT_USER_FISHINGCNT_CHANGED` | `frm_skill_ex.lua` |
| `EVENT_USER_FISHINGEXP_CHANGED` | `frm_skill_ex.lua` |
| `EVENT_USER_FISHING_ROD_USED` | `frm_fishbait.lua` |
| `EVENT_USER_NEED_FISHBAIT` | `frm_fishbait.lua` |
| `EVENT_USER_ZONE_CHANGED` | `frm_world_map_ex.lua`, `frm_worldmap_ex.lua` |
| `EVENT_UnlockUser` | `frm_anti_robot_ex.lua` |
| `EVENT_UpdateConcentrateCnt` | `frm_concentrate.lua` |
| `EVENT_UpdateConnectionData` | `frm_friends_ex.lua`, `frm_mail_ex.lua` |
| `EVENT_UpdateMail` | `frm_mail_ex.lua`, `lay_world_ex.lua` |
| `EVENT_UserAuctionRep` | `frm_buy_ex.lua` |
| `EVENT_UserCancelAuctionRep` | `frm_buy_ex.lua` |
| `EVENT_UserCardSave` | `frm_pointcard_ex.lua` |
| `EVENT_UserHelpDataChenged` | `frm_newplay_ex.lua`, `new_player_help.lua` |
| `EVENT_UserUseCardRep` | `frm_buy_ex.lua`, `frm_pointcard_ex.lua` |
| `EVENT_UserViewAuction` | `frm_buy_ex.lua` |
| `EVENT_ViewMail` | `frm_mail_ex.lua` |
| `EVENT_WORLDMAP_CHANGED_VISIBLE` | `frm_world_map_ex.lua`, `frm_worldmap_ex.lua` |
| `EV_EXCUTE_EVENT_KEY_DOWN` | `chat_ex.lua` |
| `EV_FirstEnterWorld` | `new_player_help.lua` |
| `EV_TASK_DLG_ACCEPT` | `frm_task_ex.lua` |
| `EV_TASK_DLG_TRYACCEPT` | `frm_task_ex.lua` |
| `EV_TASK_DLG_TRYFINISH` | `frm_task_ex.lua` |
| `EV_UpdateCredit` | `frm_user_ex.lua` |
| `EnterDungeonRoom` | `frm_coliseumroominfo_ex.lua`, `frm_coliseum_ex.lua`, `frm_coliseumroominfo_ex.lua` |
| `EventHotkeyCodeCleared` | `frm_key_settings.lua` |
| `Event_Item_WeaponMirage_Succ` | `frm_change_ex.lua` |
| `Event_MurderEx_UseSkill_Before` | `frm_killertip_ex.lua` |
| `Event_UpdatePevInfo` | `frm_argescale_pve.lua` |
| `Event_UpdatePveRank` | `frm_argescale_pve.lua` |
| `KeySettingChange` | `shortcut_ex.lua` |
| `MainShortcutPage` | `shortcut_ex.lua` |
| `NewCharChanged` | `lay_new_character2.lua` |
| `PetShortcut` | `shortcut_ex.lua` |
| `Practice` | `frm_practice_ex.lua` |
| `ReceiveRoleInfoList` | `frm_character_active.lua`, `lay_login.lua`, `lay_new_character2.lua`, `lay_select_character2.lua` |
| `ReceiveServerInfoList` | `frm_character_active.lua`, `lay_select_character.lua`, `lay_select_character2.lua` |
| `RefreshAntiRobotQuestion` | `frm_anti_robot_ex.lua` |
| `RefreshAroundUser` | `frm_nearby_user_npc.lua` |
| `RefreshCityInfo` | `frm_guildshare_ex.lua`, `frm_newcitywar_ex.lua` |
| `RefreshConsignList` | `frm_entrusthall.lua` |
| `RefreshDungeonChat` | `frm_coliseumroominfo_ex.lua`, `frm_coliseumroominfo_ex.lua` |
| `RefreshDungeonDetail` | `frm_coliseumroominfo_ex.lua`, `frm_coliseum_ex.lua`, `frm_coliseumroominfo_ex.lua` |
| `RefreshDungeonRankings` | `frm_coliseumrakings_ex.lua` |
| `RefreshDungeonRoomInfo` | `frm_coliseum_ex.lua` |
| `RefreshGuildWarData` | `frm_almaintegral.lua`, `frm_guildpk_ex.lua` |
| `RefreshKillRecordInfo` | `frm_newcitywar_ex.lua` |
| `RefreshMyAccConsignList` | `frm_entrusthall.lua` |
| `RefreshOtherStall` | `system_data.lua`, `frm_freeshop_ex.lua`, `system_assistant_userhelp.lua` |
| `RefreshOtherStallTalk` | `frm_freeshop_ex.lua` |
| `RefreshRankResult` | `frm_top10_ex.lua` |
| `RefreshRequestTeacherList` | `frm_needteach_ex.lua` |
| `RefreshRidePairFriend` | `frm_saddle.lua` |
| `RefreshSchoolInformation` | `frm_teach_ex.lua` |
| `RefreshSpcNpcList` | `frm_boss_ex.lua` |
| `RefreshStall` | `system_data.lua`, `frm_freeshop_ex.lua`, `system_assistant_userhelp.lua` |
| `RefreshStallTalk` | `frm_freeshop_ex.lua` |
| `SelectCharChanged` | `lay_select_character2.lua` |
| `SelectCharRenameRequest` | `frm_character_active.lua` |
| `SelectCharRenameResult` | `frm_character_active.lua` |
| `ShowDungeonTeam` | `frm_coliseum_ex.lua` |
| `TargetChanged` | `system_data.lua`, `frm_mem_state.lua`, `frm_target_ex.lua`, `system_assistant_userhelp.lua` |
| `ToggleAttribute` | `frm_user_ex.lua` |
| `ToggleConnection` | `frm_friends_ex.lua` |
| `ToggleItem` | `frm_item_ex.lua` |
| `ToggleMagicWeapon` | `frm_skill_ex.lua` |
| `ToggleRank` | `frm_top10_ex.lua` |
| `ToggleSchool` | `frm_teach_ex.lua` |
| `ToggleStall` | `frm_freeshop_ex.lua` |
| `ToggleSystem` | `system_menu_ex.lua` |
| `ToggleTask` | `frm_task_list_ex.lua` |
| `ToggleWorldMap` | `frm_world_map_ex.lua`, `frm_worldmap_ex.lua` |
| `UserSkillRefresh` | `frm_skill_ex.lua` |
| `WeaponMirageRefresh` | `frm_item_ex.lua` |
| `bag_item_added` | `system_data.lua`, `frm_auto_bar.lua`, `frm_business_ex.lua`, `frm_change_ex.lua`, `frm_concentrate.lua` ... |
| `bag_item_before_add` | `frm_item_ex.lua` |
| `bag_item_before_remove` | `frm_item_ex.lua` |
| `bag_item_exchange_grid` | `system_data.lua`, `frm_business_ex.lua`, `frm_item_ex.lua`, `system_assistant_userhelp.lua` |
| `bag_item_removed` | `system_data.lua`, `frm_create_ex.lua`, `frm_auto_bar.lua`, `frm_blend_ex.lua`, `frm_build_ex.lua` ... |
| `bag_item_update` | `system_data.lua`, `frm_create_ex.lua`, `frm_blend_ex.lua`, `frm_build_ex.lua`, `frm_business_ex.lua` ... |
| `cev_item_fuse_show` | `frm_blend_ex.lua` |
| `cre enter world` | `frm_user_ex.lua` |
| `equipment item changed` | `frm_skill_ex.lua` |
| `equipment item equiped` | `frm_skill_ex.lua` |
| `equipment item unequiped` | `frm_skill_ex.lua` |
| `event_add_release_consign` | `frm_entrusthall.lua` |
| `event_add_self_trade_item_res` | `frm_businessptop_ex.lua` |
| `event_add_trade_item` | `frm_businessptop_ex.lua` |
| `event_begin_trade` | `frm_businessptop_ex.lua` |
| `event_cancel_trade` | `frm_businessptop_ex.lua` |
| `event_change_trade_money` | `frm_businessptop_ex.lua` |
| `event_change_trade_point` | `frm_businessptop_ex.lua` |
| `event_chat_received` | `chat_ex.lua` |
| `event_cre_pkmode_changed` | `frm_self_ex.lua` |
| `event_del_trade_item` | `frm_businessptop_ex.lua` |
| `event_finish_trade` | `frm_businessptop_ex.lua` |
| `event_get_pve_rank_info` | `frm_coliseumrakings_ex.lua` |
| `event_get_pvp_rank_info` | `frm_coliseumrakings_ex.lua` |
| `event_interactive_with_npc` | `frm_dialoger_ex.lua` |
| `event_lock_trade` | `frm_businessptop_ex.lua` |
| `event_misc_ask_and_answer` | `frm_question.lua` |
| `event_open_npc_shop` | `system_data.lua`, `frm_business_ex.lua` |
| `event_open_sale_shop` | `frm_business_ex.lua` |
| `event_other_lock_trade` | `frm_businessptop_ex.lua` |
| `event_other_unlock_trade` | `frm_businessptop_ex.lua` |
| `event_pvp_point_update` | `frm_business_ex.lua` |
| `event_relation_intimate_changed` | `frm_friends_ex.lua` |
| `event_relation_refresh` | `frm_friends_ex.lua` |
| `event_relation_req_created` | `frm_addrelation_confirm_ex.lua` |
| `event_relation_req_type_changed` | `frm_addrelation_confirm_ex.lua` |
| `event_request_trade` | `frm_businessptop_ex.lua` |
| `event_show_task_dialog` | `system_data.lua`, `frm_task_ex.lua` |
| `event_skycityweaponmirageopen_refresh` | `frm_change_ex.lua`, `frm_item_ex.lua` |
| `event_unlock_trade` | `frm_businessptop_ex.lua` |
| `event_update_task` | `system_data.lua`, `frm_entrustissue.lua`, `frm_task_list_ex.lua`, `system_assistant_userhelp.lua` |
| `money change` | `frm_supercreate.lua` |
| `point_changed` | `frm_pointshop.lua` |
| `point_shop_update` | `frm_pointshop.lua` |
| `sev_rank_error_code` | `frm_top10_ex.lua` |
| `sev_refresh_god_stored_info` | `frm_user_ex.lua` |
| `sev_refresh_practise_param` | `frm_user_ex.lua` |
| `sev_run_info_notify` | `frm_race.lua` |
| `war:NA` | `frm_newcitywar_ex.lua` |

### 9.2 Cobertura das funções `ui*` pelos scripts (OBSERVADO)
- **892** nomes `ui*` distintos são chamados pelos scripts; **869** estão registradas no exe e **23 não existem** na 6403
  (`uiWar_*` x13, `uiAddRidePairFriend`, `uiRemoveRidePairFriend`, `uiActiveRidePairFriend`, `uiGetRidePairFriendInfo`, `uiRefreshRidePairFriend_Req`,
  `uiGetPetDataIdByCurrentSelect`, `uiShortcutActive`, `uiDragIn`, `uiDragNull`, `uiEditorAttrSetAttributeEx`). Confirma a lista da rodada 1 e mostra que os
  scripts do pacote **ainda as chamam** (código de guerra de guilda e de montaria em par que, se alcançado, daria erro Lua "chamada de nil"). `uiRoot` (citada na rodada 1) não é chamada por script.
- **175** funções registradas **nunca são chamadas por nenhum script** (`dados/lua/ui_nao_chamadas_por_script.txt`): só o C++ ou o bot as usam.
- Ranking de uso e assinatura: `dados/lua/ui_uso.tsv`. As mais usadas: `uiGetglobal` (1.110 chamadas), `uiLanString` (609), `uiInfo` (163), `uiGetMyInfo` (130), `uiClientMsg` (114).

### 9.3 Funções que **agem** (verbos no nome), com assinatura (OBSERVADO)
Filtro por verbo (Accept, Send, Buy, Sale, Release, Revive, Answer, Invite, Enter, Select, Roll, Loot...). A coluna "chamadas" é o total nos scripts.
Todo envio ao servidor acontece **dentro** da implementação C++ de cada uma: o Lua não monta pacote (seção 11).

| funcao | assinatura (rodada 1) | chamadas nos scripts | tela exemplo |
|---|---|---|---|
| `uiAntiRobotAnswer` | `(int)->bool` | 1 | `frm_anti_robot_ex.lua` |
| `uiAskAndAnswer_SendAnswer` | `(int)->void` | 1 | `frm_question.lua` |
| `uiAuctionBidItem` | `(bool)->bool` | 3 | `frm_buy_ex.lua` |
| `uiAuctionSaleDiamond` | `()->bool` | 1 | `frm_buy_ex.lua` |
| `uiAuctionSaleItem` | `()->bool` | 1 | `frm_buy_ex.lua` |
| `uiAuctionSetBidEvId` | `(str)->bool` | 2 | `frm_buy_ex.lua` |
| `uiAuctionSetBidPrice` | `(int)->bool` | 2 | `frm_buy_ex.lua` |
| `uiAuctionSetBrowseColor` | `(int)->bool` | 1 | `frm_buy_ex.lua` |
| `uiAuctionSetBrowseItemType` | `(int,int)->bool` | 4 | `frm_buy_ex.lua` |
| `uiAuctionSetBrowseLevel` | `(int,int)->bool` | 2 | `frm_buy_ex.lua` |
| `uiAuctionSetBrowseName` | `(str)->bool` | 1 | `frm_buy_ex.lua` |
| `uiAuctionSetBrowseParty` | `(int)->bool` | 2 | `frm_buy_ex.lua` |
| `uiAuctionSetSaleDiamondIndex` | `(int)->bool` | 1 | `frm_buy_ex.lua` |
| `uiAuctionSetSaleDuration` | `(int)->bool` | 5 | `frm_buy_ex.lua` |
| `uiAuctionSetSaleItemObjectId` | `(int)->bool` | 7 | `frm_buy_ex.lua` |
| `uiAuctionSetSalePrice` | `(int,int)->bool` | 2 | `frm_buy_ex.lua` |
| `uiAudioSet3DSound` | `(bool)->bool` | 2 | `system_menu_ex.lua` |
| `uiAudioSetMusicVolumeRate` | `(double)->bool` | 2 | `system_menu_ex.lua` |
| `uiAudioSetSoundVolumeRate` | `(double)->bool` | 2 | `system_menu_ex.lua` |
| `uiBank_SetBankPass` | `(str,str,str)->bool` | 1 | `warehouse_pass_ex.lua` |
| `uiBank_UltraSelect` | `(int,int)->void` | 1 | `frm_addbag_ex.lua` |
| `uiBusinessAddBuyItem` | `(int,int,int,int)->bool` | 2 | `frm_business_ex.lua` |
| `uiBusinessAddSaleItem` | `(int)->bool` | 3 | `frm_business_ex.lua` |
| `uiBusinessBuy` | `(int)->bool` | 1 | `frm_business_ex.lua` |
| `uiBusinessRemoveBuyItem` | `(int,int,int)->bool` | 1 | `frm_business_ex.lua` |
| `uiBusinessRemoveSaleItem` | `(int)->bool` | 3 | `frm_business_ex.lua` |
| `uiBusinessSale` | `(int)->bool` | 1 | `frm_business_ex.lua` |
| `uiCalendarCreateUserEvent` | `(str,str,str,bool,int,int,int)->bool` | 1 | `frm_calendar.lua` |
| `uiCalendarDeleteUserEvent` | `(int)->bool` | 1 | `frm_calendar.lua` |
| `uiCharCreateCharacter` | `(str)->bool` | 2 | `lay_new_character2.lua` |
| `uiCharDeleteRole` | `()->bool` | 1 | `lay_select_character2.lua` |
| `uiCharEnterGame` | `()->bool` | 2 | `frm_character_active.lua` |
| `uiCharRename` | `(str)->bool` | 1 | `frm_character_active.lua` |
| `uiCharSelectCharacter` | `(int,int)->bool` | 4 | `lay_new_character2.lua` |
| `uiCharSelectCharacterAttribute` | `(str,int)->bool` | 2 | `lay_new_character2.lua` |
| `uiCharSelectRole` | `(int)->bool` | 1 | `lay_select_character2.lua` |
| `uiCharSendActiveRoleOperator` | `()->bool` | 1 | `frm_character_active.lua` |
| `uiCharSetRoleDeleteState` | `(int,bool)->bool` | 1 | `frm_character_active.lua` |
| `uiCharSetRoleFreezeState` | `(int,bool)->bool` | 1 | `frm_character_active.lua` |
| `uiCharStageReturn` | `()->bool` | 3 | `frm_character_active.lua` |
| `uiChatAddFilter` | `(int,int)->bool` | 1 | `chat_ex.lua` |
| `uiChatCreateFace` | `(int)->void  rawset*1` | 2 | `chat_ex.lua` |
| `uiChatGetSendItemCount` | `(str)->int` | 2 | `chat_ex.lua` |
| `uiChatSendChatMessage` | `(int,str,str)->bool` | 2 | `chat_ex.lua` |
| `uiChatSetPrivateName` | `(str)->bool` | 6 | `frm_friends_ex.lua` |
| `uiChatSetSendChannel` | `(int)->bool` | 1 | `chat_ex.lua` |
| `uiCityWar_AcceptDefendCity` | `(str,str)->void` | 1 | `frm_newcitywar_ex.lua` |
| `uiCityWar_SetBundGuild` | `(str)->void` | 2 | `frm_guildshare_ex.lua` |
| `uiClearDrag` | `()->void/n?` | 6 | `frm_item_ex.lua` |
| `uiConcentrateToggleConcentrate` | `(int)->bool` | 1 | `frm_user_ex.lua` |
| `uiConnectionAddConnection` | `(str,int)->bool` | 6 | `frm_friends_ex.lua` |
| `uiConnectionRemoveConnection` | `(str,int)->bool` | 2 | `frm_friends_ex.lua` |
| `uiConsignAccept` | `(str)->int` | 1 | `frm_entrusthall.lua` |
| `uiConsignFinish` | `()->void/n?` | 1 | `frm_entrusthall.lua` |
| `uiConsignGetReleaseCnt` | `()->int` | 3 | `frm_entrusthall.lua` |
| `uiConsignSendConsign` | `(int,int,int,int,str,int,int,int,bool)->int` | 1 | `frm_entrustissue.lua` |
| `uiCreateRichText` | `(str,str)->nil` | 5 | `shortcut_ex.lua` |
| `uiDragOut` | `()->bool` | 3 | `default_theme.lua` |
| `uiDungeonAnswerInvite` | `(str,bool)->bool` | 4 | `frm_coliseumroominfo_ex.lua` |
| `uiDungeonCreateRoom` | `(str,int,int,str)->int` | 1 | `frm_createroom_ex.lua` |
| `uiDungeonEnterMyRoom` | `()->void/n?` | 1 | `frm_coliseum_ex.lua` |
| `uiDungeonEnterRoom` | `(int,str)->void` | 2 | `frm_coliseum_ex.lua` |
| `uiDungeonInviteOtherPlayer` | `(str)->bool` | 2 | `frm_coliseumroominfo_ex.lua` |
| `uiDungeonKickPlayer` | `(str)->void` | 2 | `frm_coliseumroominfo_ex.lua` |
| `uiDungeonLeaveRoom` | `()->void/n?` | 2 | `frm_coliseumroominfo_ex.lua` |
| `uiFishingUseFishBait` | `(int)->int` | 2 | `frm_fishbait.lua` |
| `uiGetAutoReviveTimeLeft` | `RAW:push_int*1` | 1 | `frm_dead_ex.lua` |
| `uiGetCanReviveTimeLeft` | `RAW:push_int*1` | 1 | `frm_dead_ex.lua` |
| `uiGuildWar_AddGuildWarMember` | `(str)->int` | 1 | `frm_guildpk_ex.lua` |
| `uiGuildWar_RemoveGuildWarMember` | `(str)->int` | 1 | `frm_guildpk_ex.lua` |
| `uiGuildWar_SendCanDeclareGuild` | `()->void/n?` | 2 | `frm_guildpk_ex.lua` |
| `uiGuildWar_SendDeclareGuildList` | `()->void/n?` | 2 | `frm_guildpk_ex.lua` |
| `uiGuildWar_SendGuildWarKillRecord` | `()->void/n?` | 4 | `frm_guildpk_ex.lua` |
| `uiGuildWar_SendGuildWarMemberInfo` | `()->void/n?` | 1 | `frm_guildpk_ex.lua` |
| `uiGuildWar_SendGuildWarMemberKillRecord` | `(str)->bool` | 4 | `frm_almaintegral.lua` |
| `uiGuildWar_SendGuildWarTopKillRecord` | `()->void/n?` | 2 | `frm_guildpk_ex.lua` |
| `uiGuildWar_SendGuildWarType` | `()->void/n?` | 1 | `frm_guildindexpage_ex.lua` |
| `uiGuildWar_UserEnterDungeon` | `()->int` | 1 | `frm_guildpk_ex.lua` |
| `uiGuild_AddGuildBund` | `(str)->void` | 1 | `frm_guildindexpage_ex.lua` |
| `uiGuild_AddMember` | `(str)->void` | 1 | `frm_guildindexpage_ex.lua` |
| `uiGuild_CreateNewGuild` | `(str,bool)->bool` | 1 | `frm_guild_ex.lua` |
| `uiGuild_GetRequestList` | `RAW:` | 1 | `frm_guildregister_ex.lua` |
| `uiGuild_InviteFromList` | `(str)->int` | 1 | `frm_guildregister_ex.lua` |
| `uiGuild_InviteInTeam` | `(str)->void` | 1 | `frm_guild_ex.lua` |
| `uiGuild_RegisterPopupUser` | `(str)->int` | 1 | `frm_guildregister_ex.lua` |
| `uiGuild_RemoveMember` | `(str)->void` | 2 | `frm_guild_ex.lua` |
| `uiGuild_ReqFreshRequestList` | `()->int` | 2 | `frm_guildregister_ex.lua` |
| `uiGuild_SetBulletin` | `(str)->void` | 1 | `frm_guildindexpage_ex.lua` |
| `uiGuild_SetDestroy` | `(bool)->void` | 1 | `frm_guildindexpage_ex.lua` |
| `uiGuild_SetHouseHoldName` | `(str,int)->void` | 1 | `frm_guildindexpage_ex.lua` |
| `uiGuild_SetMemberHouseHold` | `(str,str,bool)->void` | 2 | `frm_guild_ex.lua` |
| `uiGuild_SetMemberOfficial` | `(str,int)->void` | 2 | `frm_guild_ex.lua` |
| `uiGuild_SetMemberTitle` | `(str,str)->void` | 1 | `frm_guildindexpage_ex.lua` |
| `uiHotkeyLoadDefaultSettings` | `()->bool` | 1 | `frm_key_settings.lua` |
| `uiHotkeySetHotkeyCode` | `(str,int,int,bool,bool,bool)->bool` | 2 | `frm_key_settings.lua` |
| `uiInterfaceEnsureSettings` | `()->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetBuySmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetCalendarSmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetCombat` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetDodgeParryMiss` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetDungeonTeamSmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetEffect` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetEffectRemove` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetFriendSmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetGuildSmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetHitPoint` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetLockActionBar` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetMapVisibleRate` | `(double)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetTeachSmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetTeamSmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetTouchSmall` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiInterfaceSetUse3DHud` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiItemCompose_SendComposeItem` | `(int)->void` | 3 | `frm_make_ex.lua` |
| `uiItemDeleteItem` | `(int)->bool` | 1 | `frm_item_ex.lua` |
| `uiItemEquipItemByPart` | `(int,int)->bool` | 2 | `frm_item_ex.lua` |
| `uiItemEquipItemByPartIgnoreTime` | `(int,int)->bool` | 3 | `frm_practice_ex.lua` |
| `uiItemMaAnPlusOpen` | `()->bool` | 1 | `frm_saddle.lua` |
| `uiItemMaAnSendAddTelent` | `(int,int,int)->bool` | 1 | `frm_saddle.lua` |
| `uiItemMaAnSendGetOutMaAn` | `(int,int,int,int,int,int)->bool` | 1 | `frm_item_ex.lua` |
| `uiItemMaAnSendPutIntoMaAn` | `(int,int,int)->bool` | 2 | `frm_saddle.lua` |
| `uiItemMaAnSendPutIntoMaAnIsSameType` | `(int,int,int)->bool` | 1 | `frm_saddle.lua` |
| `uiItemMaAnSendSelectDefault` | `(int,int,int)->bool` | 1 | `frm_saddle.lua` |
| `uiItemMaAn_SetModelView` | `(int,int,int)->bool` | 1 | `frm_saddle.lua` |
| `uiItemMoveItem` | `(int,int,int,int,int,int)->bool` | 3 | `frm_item_ex.lua` |
| `uiItemReleaseItem` | `(int,var)->bool` | 5 | `frm_item_use_ex.lua` |
| `uiItemSetStone` | `(int,int,int)->bool` | 1 | `frm_gemstone_inlay.lua` |
| `uiItemSetSuitJuju` | `(int,int)->bool` | 1 | `frm_suit_cast.lua` |
| `uiItemUnequip` | `(int,int,int,int)->bool` | 6 | `frm_practice_ex.lua` |
| `uiItemUseChangeHeadPic` | `(int)->bool` | 1 | `frm_disguise_ex.lua` |
| `uiLootBody_AssignItem` | `(int,int,str)->void` | 1 | `loot_body_ex.lua` |
| `uiLootBody_LootOne` | `(int,int)->void` | 2 | `loot_body_ex.lua` |
| `uiMailCanSendItem` | `(int)->bool` | 1 | `frm_mail_ex.lua` |
| `uiMailDeleteMail` | `(int)->void` | 4 | `frm_mail_ex.lua` |
| `uiMailSendMail` | `(str,str,str,int,int)->bool` | 2 | `frm_mail_ex.lua` |
| `uiMailSetReaded` | `(int)->void` | 1 | `frm_mailtext_ex.lua` |
| `uiMiniMapUserMove` | `(int,int,int,int,float,int,int)->void` | 1 | `lay_world_ex.lua` |
| `uiMurder_MurderUserByName` | `(str,int,bool,int)->bool` | 1 | `frm_killertip_ex.lua` |
| `uiNpcRequestRefreshSpcNpc` | `()->void/n?` | 1 | `frm_boss_ex.lua` |
| `uiOpenUrl` | `(str)->void` | 3 | `frm_pointshop.lua` |
| `uiPet_SmallPetAddPoint` | `(str)->void` | 4 | `frm_smallpet_ex.lua` |
| `uiPet_SmallPetRename` | `(str)->void` | 1 | `frm_smallpet_ex.lua` |
| `uiPointCardUsePointCard` | `(str,str)->bool` | 1 | `frm_pointcard_ex.lua` |
| `uiPointShopOnBuy` | `(int,int,int)->bool` | 1 | `frm_pointshop.lua` |
| `uiPointShopSetModelView` | `(int)->bool` | 1 | `frm_pointshop.lua` |
| `uiRankToggleRank` | `(int)->bool` | 1 | `lay_world.lua` |
| `uiRankUpdateDefendEquipRank` | `(int)->bool` | 3 | `frm_top10_ex.lua` |
| `uiRelationDeleteRelation` | `(str)->bool` | 1 | `frm_friends_ex.lua` |
| `uiRelationReqAddIntimate` | `(str,int,int)->bool` | 1 | `frm_relation_addpoint_ex.lua` |
| `uiRelationReqCreateRelation` | `(str)->bool` | 1 | `frm_addrelation_ex.lua` |
| `uiRelationResCreateRelation` | `(str,int)->bool` | 2 | `frm_addrelation_confirm_ex.lua` |
| `uiReqSkyCityWeaponMirageOpen` | `()->void/n?` | 2 | `frm_change_ex.lua` |
| `uiRequestExitGame` | `()->void/n?` | 1 | `system_menu_ex.lua` |
| `uiRequestPopmenu` | `(int,int)->void` | 2 | `frm_coliseumroominfo_ex.lua` |
| `uiRollItem_RollItem` | `(bool,int,int)->void` | 1 | `frm_itemroll_ex.lua` |
| `uiSchoolAcceptStudent` | `(str)->bool` | 1 | `frm_teach_ex.lua` |
| `uiSchoolInviteStudent` | `(str)->bool` | 1 | `frm_teach_ex.lua` |
| `uiSchoolKickStudent` | `(str)->bool` | 1 | `frm_teach_ex.lua` |
| `uiSchoolKickStudentbyItem` | `(str,int)->bool` | 1 | `frm_apart_ex.lua` |
| `uiSchoolLeaveSchool` | `()->bool` | 1 | `frm_teach_ex.lua` |
| `uiSchoolLeaveSchoolbyItem` | `(int)->bool` | 1 | `frm_apart_ex.lua` |
| `uiSchoolRequestEnterSchool` | `(str)->bool` | 2 | `frm_needteach_ex.lua` |
| `uiSchoolToggleSchool` | `(int)->bool` | 1 | `lay_world.lua` |
| `uiSetEventProcessed` | `(bool)->void` | 14 | `chat_ex.lua` |
| `uiSetGameCursor` | `(int)->bool` | 20 | `frm_item_use_ex.lua` |
| `uiSetGodPractiseParam` | `(bool,bool,bool,bool)->bool` | 1 | `frm_user_ex.lua` |
| `uiSetImageRotateZ` | `(float)->void` | 2 | `frm_world_map_ex.lua` |
| `uiSetImageSourceRect` | `(int,int,int,int)->void` | 3 | `frm_pet_ex.lua` |
| `uiSetToModal` | `()->void` | 1 | `frm_pointshop.lua` |
| `uiSetToTop` | `()->void` | 2 | `chat_ex.lua` |
| `uiSetUserConfig` | `(str,str)->void` | 2 | `frm_auto_bar.lua` |
| `uiSetWeaponMirageData` | `(int)->void  push_int*1` | 2 | `frm_change_ex.lua` |
| `uiShortcutSetData` | `(i16,i16,i16,int,int)->bool` | 1 | `shortcut_ex.lua` |
| `uiSkill_AddTalentLevelByIndex` | `(int)->void` | 1 | `frm_skill_ex.lua` |
| `uiSkill_DeleteMyLifeSkillByIndex` | `(int)->void` | 1 | `frm_skill_ex.lua` |
| `uiSkill_MurderEx_Use` | `(bool)->void` | 1 | `frm_killertip_ex.lua` |
| `uiSkill_ReleaseCurrentCombatPetSkill` | `(int)->bool` | 3 | `shortcut_ex.lua` |
| `uiSkill_ReleaseSkill` | `(int,var,int)->bool` | 2 | `frm_killertip_ex.lua` |
| `uiSkill_RemoveMyEffect` | `(int)->bool` | 1 | `frm_self_ex.lua` |
| `uiSkill_SwitchCurrentCombatPetSkillAutoRelease` | `(int)->void` | 1 | `shortcut_ex.lua` |
| `uiStallAddOtherTalk` | `(str)->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallAddStallItem` | `(int,int)->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallAddTalk` | `(str)->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallBuyStallItem` | `(int,int)->bool` | 2 | `frm_freeshop_ex.lua` |
| `uiStallClear` | `()->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallClearTalkList` | `()->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallClose` | `()->bool` | 3 | `frm_freeshop_ex.lua` |
| `uiStallOpen` | `()->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallRemoveStallItem` | `(int)->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallSetSlogan` | `(str)->bool` | 1 | `frm_freeshop_ex.lua` |
| `uiStallViewOtherTalkList` | `()->bool` | 2 | `frm_freeshop_ex.lua` |
| `uiTaskAcceptTask` | `(int,int)->bool` | 1 | `frm_task_ex.lua` |
| `uiTaskActiveLocate` | `(int,int,int,str)->void  push_bool*1` | 1 | `http_event_register_task.lua` |
| `uiTaskAddTraceTask` | `(int)->void  push_bool*1` | 1 | `frm_task_list_ex.lua` |
| `uiTaskFinishTask` | `(int)->bool` | 1 | `frm_task_ex.lua` |
| `uiTaskRemoveTraceTask` | `(int)->void  push_bool*1` | 1 | `frm_task_list_ex.lua` |
| `uiTaskSelectRewardItem` | `(int)->void  push_int*1` | 1 | `frm_task_ex.lua` |
| `uiTeamInviteByName` | `(str)->bool` | 3 | `frm_friends_ex.lua` |
| `uiUseGodItemMinLevel` | `()->int` | 2 | `frm_user_ex.lua` |
| `uiUserCallRemind` | `(int)->bool` | 1 | `frm_help_prompt_ex.lua` |
| `uiUserCanRevive` | `()->bool` | 2 | `frm_dead_ex.lua` |
| `uiUserCanReviveWithItem` | `(int)->bool` | 2 | `frm_dead_ex.lua` |
| `uiUserCurrentCombatPetAttack` | `()->void/n?` | 2 | `shortcut_ex.lua` |
| `uiUserCurrentCombatPetDefence` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserCurrentCombatPetPassive` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserCurrentCombatPetRecall` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserCurrentCombatPetRelease` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserCurrentCombatPetReturn` | `()->void/n?` | 2 | `shortcut_ex.lua` |
| `uiUserExcludeItemTypeForAutoRevive` | `(int)->void` | 2 | `frm_dead_ex.lua` |
| `uiUserHelpActiveCapture` | `(int)->void  push_bool*1` | 1 | `new_player_help.lua` |
| `uiUserHelpCloseCapture` | `(int)->void  push_bool*1` | 3 | `new_player_help.lua` |
| `uiUserHelpInteractiveByClassId` | `(int)->void` | 2 | `expression.lua` |
| `uiUserResetCamera` | `()->void/n?` | 1 | `lay_world_ex.lua` |
| `uiUserRevive` | `()->bool` | 1 | `frm_dead_ex.lua` |
| `uiUserReviveWithItem` | `(int)->bool` | 2 | `frm_dead_ex.lua` |
| `uiUserReviveWithMaAn` | `()->bool` | 1 | `frm_dead_ex.lua` |
| `uiUserSetTarget` | `(int)->void` | 4 | `frm_team_ex.lua` |
| `uiUserToggleAttribute` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserToggleCalendar` | `()->void/n?` | 2 | `frm_calendar.lua` |
| `uiUserToggleConnection` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserToggleDungeon` | `()->void/n?` | 1 | `lay_world_ex.lua` |
| `uiUserToggleGuild` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserToggleItem` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserToggleSkill` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserToggleStall` | `()->void/n?` | 1 | `lay_world.lua` |
| `uiUserToggleSystem` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserToggleTask` | `()->void/n?` | 1 | `shortcut_ex.lua` |
| `uiUserToggleWorldMap` | `()->void/n?` | 1 | `lay_world_ex.lua` |
| `uiUserTradAgree` | `(int)->bool` | 1 | `frm_businessptop_ex.lua` |
| `uiUserTradRefuse` | `(int)->bool` | 1 | `frm_businessptop_ex.lua` |
| `uiUserTradRequestEx` | `(var)->bool` | 1 | `frm_friends_ex.lua` |
| `uiUserTradeAddItem` | `(int)->bool` | 1 | `frm_businessptop_ex.lua` |
| `uiUserTradeConfirm` | `()->bool` | 1 | `frm_businessptop_ex.lua` |
| `uiUserTradeLock` | `()->bool` | 1 | `frm_businessptop_ex.lua` |
| `uiUserTradeRemoveItem` | `(int)->bool` | 1 | `frm_businessptop_ex.lua` |
| `uiUserTradeSetMoney` | `(int)->bool` | 1 | `frm_businessptop_ex.lua` |
| `uiVideoEnsureSettings` | `()->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetCameraDistance` | `(int)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetCameraLock` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetColorDepth` | `(int)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetFullScreen` | `(bool)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetRefreshRate` | `(int)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetResolution` | `(int,int)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetScreenUserCount` | `(int)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetShadowLevel` | `(int)->bool` | 1 | `system_menu_ex.lua` |
| `uiVideoSetTextureLevel` | `(int)->bool` | 1 | `system_menu_ex.lua` |
| `uiWorldMap_AutoWalk` | `(int,int,int)->void` | 6 | `frm_world_map_ex.lua` |

### 9.4 Constantes (OBSERVADO)
`dados/lua/ev_valores.tsv` (constante, valor, origem: `exe@VA` ou `lua:arquivo`). Exemplos: `EV_PARTY_EM 0, FM 1, BH 3` (classes), `EV_ITEM_BIND_* 0..3`,
`EV_ITEM_TYPE_NODEAD 90 / _SUPER 109`, `EV_NPC_SHOP_ITEM_NORMAL 1 / LIMIT 2 / ALL 3`, `EV_AUCTION_BROWSE_TYPE_ALL 1026`. Usadas pelos scripts e **sem valor**
(16): `EV_INTERFACE_REGISTER, EV_PARTY_ALL, EV_PARTY_TJ, EV_PET_STATE_CARRYING, EV_PET_MAX_PET_COUNT, EV_UI_SHORTCUT_OWNER_SUITCAST,
EV_TASK_DLG_TRYACCEPT, EV_TASK_DLG_ACCEPT, EV_TASK_DLG_TRYFINISH, UI_BANK*_ALLOWED_MAX_*, UI_ULTRABANK_ALLOWED_MAX_COUNT, UI_LOOTBODY_SHOW_ITEM_COUNT,
UI_CREATE_AUTO_ADD_GEM_MAX_LEVEL, UI_ITEMROLL_FROM_COUNT (=10 pelo próprio script)`. Os 74 `EV_UI_SHORTCUT_*` de chave de widget são texto definido em Lua.

## 10. O que o Lua **não** faz
- Não há login por Lua (usuário/senha, conexão, relogin): `lay_login.lua` tem 8 linhas e não chama nenhuma `uiLogin*`. Detecção de queda e relogin são C++ + bot.
- Não há aceite de convite de time, nem seleção de personagem além de `uiCharSelectRole`/`uiCharEnterGame`.
- `io.open`, `io.popen`, `os.execute` existem na máquina Lua (lua.md); **nenhum script do pacote os chama** (busca por texto no pseudo-fonte: 0 ocorrências nas telas e config).

## 11. Mensagens ao servidor via Lua
**OBSERVADO:** nenhum script monta pacote. Todo efeito de rede é uma chamada `ui*` cujo corpo está no C++ (impl no `lua_assinaturas.tsv`). Os pares (função Lua -> opcode)
estão na frente de rede (`rede2.md`, `rede3.md`); aqui só se conecta pelo nome: `uiAntiRobotAnswer` -> família `sev_ar_*` (480-486), `uiBusinessSale/Buy`, `uiLootBody_LootOne`,
`uiRollItem_RollItem`, `uiTaskAcceptTask`, `uiTeamInviteByName`, `uiUserRevive`, `uiCharEnterGame`, `uiItemReleaseItem`. A tabela 9.3 é a superfície completa de comandos.
**DESCONHECIDO:** o id de pacote de cada uma (depende da prova ao vivo de rede, ver RODADA4).

## 12. Pendências
1. **Decifrar os `ui/*.dat`** (layout dos widgets: nomes, posições, hierarquia). Achar o carregador no exe (procurar a leitura de `ui/*.dat` a partir de `lay_world`).
2. **Confirmar a ordem de carga `common` -> `euramerican`** das configs Lua por emulação do `0x6C4850` (hoje INFERIDO por analogia com os CSV).
3. Valores das `EV_TASK_DLG_*`.
4. Prova ao vivo (só leitura, nada a escrever): `uiAntiRobotGetData()` (ver se devolve 7 valores), `uiGetMyInfo("EffectList")` (formato), `LClass_ItemFreezeManager`.
5. As 175 funções registradas e nunca chamadas por script merecem ficha (podem ser comandos úteis só para o bot).
6. `userhelp/` (19 scripts de dicas) não foi lido em detalhe: define gatilhos de ajuda por estado do jogo e pode listar condições úteis.

## 13. Arquivos gerados (todos em `Descobertas/`)
- `dados/lua/raw/` (659 arquivos: 489 `.lua` + `.dat` de UI), `dados/lua/src/` (pseudo-fonte `.txt`), `dados/lua/indice.tsv`, `telas.tsv`, `handlers.tsv`,
  `eventos.tsv`, `ui_uso.tsv`, `ui_nao_chamadas_por_script.txt`, `ev_constantes.tsv`, `ev_valores.tsv`.
- Scripts: `lua50.py` (leitor/desmontador/pseudo-descompilador), `lua_extrair.py`, `lua_catalogo.py`, `lua_analise.py`, `lua_handlers.py`, `lua_md.py`, `lua_md2.py`,
  `lua_constantes.py`, `lua_constantes2.py`, `lua_montar.py`, `lua_evp_lista.py`, `lua_dat_tipos.py`.
- Execução: `python scripts/lua50.py src <arquivo.lua>` (Python do bot; o capstone das constantes pede Python 3.10 com `PYTHONPATH=ferramentas/pylib`).

## 14. Regras de jogo lidas nos scripts (valores exatos)

Fonte: `dados/lua/src/`. O texto do script é **OBSERVADO**. Que o servidor real rode exatamente estes arquivos, e que
`euramerican` sobrescreva `common`, é **INFERIDO**. Nada foi provado ao vivo.

**Correção a relatórios anteriores (OBSERVADO).** `pacote.md` (3.1) e `cenas.md` (7.3) dizem que o pacote não traz IA da
**BC**. Traz: as classes `CAI_4471/4494/4497/4498/4500/4503/8698` estão em `local/server/common/table/npc.lua`
(a busca anterior procurou a pasta `yaorendongfu`, não os ids dos NPCs). Os relatórios originais não foram editados.

### 14.1 Como ler os gatilhos de vida
`npc_rebirth.dat`, coluna `SpecialEvent`, traz `OnHpLower:<n>:<pct>` (ex.: `4:80`, `2:60`, `1:10`). **INFERIDO:** `n` disparos a
partir de `pct`, em passos iguais (`4:80` = 80, 60, 40, 20; `2:60` = 60, 30). Bate com as faixas testadas no código.
O `rate` que o script recebe é a vida em %. O significado de `OnDead:1:60` e `OnLeaveBattle:1:30` é DESCONHECIDO.

### 14.2 BC (Bewitcher Cave)

| NPC (id, nível, HP) | gatilho | o que faz |
|---|---|---|
| Four-hand Yaksha Countess (4497, 46, 137.532) | ao nascer | cria 18 Horrific Spider Spawn (4488, HP 3.438) em posições fixas, x 389..483, y 179..233 |
| | sai de combate | apaga os 18 e recria os 18 |
| Viper War Giant (4498, 47, 115.244; `AttackFlag` 0) | conversa, evento `Ready` | cria Viper Witch Doctor (4499, HP 60.023), põe o time na lista de ódio dos dois, libera o ataque no gigante (`ModifyAttackFlag 1`) |
| Blue Fire Whip Skeleton (4500, 49, 184.044) | vida 10% | cena de morte com modelo 4475; depois de mais de 5 s cria Blue Fire Skeleton Beast (4501, nível 50, HP 192.423) com o mesmo ódio e some |
| | morte | também cria o 4501 |
| Blaze Skull Marshal (4503, 50, 247.401) | vida 10% | cena de morte; depois de mais de 4 s cria a fase 2 (4502, nível 51, HP 344.688) e some |
| | morte | também cria o 4502 |
| Blaze Skull Marshal fase 2 (4502) | morte | cria Cemetery Guard (8656) em (89,-414) |
| Bloodsucker Queen (4494, 49, 315.504) | 30% < vida <= 60% | invoca 4 Warp Bloodsucker (4489, 4490, 4491, 4492; HP 251) com o ódio copiado |
| | vida <= 30% | invoca mais 4 |
| | sai de combate | apaga os 8 |
| Treasure Box (4471, 5 no mapa) | `OnDead` (o modo de abrir é DESCONHECIDO) | cria 3 Hunks (4472, nível 49, HP 13.146) que atacam quem matou |
| NPC sem nome (8698, em (148,-434), não atacável) | existe na cena | dá ao Marshal (4503 e 4502) o efeito 10196 "Boss Power Reduce": **30% menos HP e ataque**; reaplicado ao sair de combate |

Invocados (também em `npc.lua`):

| NPC | gatilho | o que faz |
|---|---|---|
| Horrific Spider Spawn (4488) | vida <= 10% | usa 1172 Spawn Explosion, cria Powerful Evil Centipede (4473, nível 46, HP 9.168) e morre |
| Warp Bloodsucker (4489..4492) | entra em combate | depois de mais de 15 usa a skill 1171; depois de mais de 16 some (explode) |
| Viper Witch Doctor (4499) | morte | o Viper War Giant volta ao posto, deixa de ser atacável e a conversa é destravada |
| Blue Fire Skeleton Beast (4501) | ao surgir | faz a pose por mais de 4 e entra em combate |

A unidade de `dwNow` nesses tempos (e nos 4 e 5 das cenas de morte) é INFERIDA como segundos.

UTILIDADE PARA O BOT: a BC tem chefe final em duas fases e um segundo chefe que vira outro aos 10%. O Treasure Box solta
3 elites. Vale conferir ao vivo se o 8698 aparece sempre e o que o faz aparecer (DESCONHECIDO: ele está no `npc.csv` fixo).

### 14.3 CWC (Chill Wind Cave, `yinfengdong.lua`)

| NPC | gatilho | o que faz |
|---|---|---|
| Butterfly Pupa (5158, HP 16.519) | vida <= 20% | cria Larva (5159, nível 69, HP 27.532) e some |
| Larva (5159) | morte | cria o NPC 5160 e some |
| Skeleton (5192, nível 66, HP 20.136) | ao surgir | depois de mais de 2 cria Skeleton Fighter (5193) com o mesmo ódio e some |
| 5 guardiões (5161..5165, HP 11.340) | morte | se os 5 estão mortos, libera o ataque no 5169 |
| Green Robe Master (5169, 70, 2.268.000) | ao nascer | `ModifyAttackFlag(0)`: não atacável |
| | morte | anúncio `msg_media_killboss70` (só se quem matou é jogador e não GM) |
| Angel Warrior Tang (5168) | morte | some o portão 5452 (391,467) |
| Fallen Libardo (5166) | morte | some o portão 5451 (249,401) |
| Taoist Xindzi (5167) | morte | cria Floating Soul (5182) em (93,158) |

Habilidades dos guardiões (uma por disparo de vida; a de entrada em combate vem em `OnEnterBattle`):

| guardião | ao entrar em combate | 80% | 60% | 40% | 20% |
|---|---|---|---|---|---|
| Metal 5161 | 1266 Thunder Faint (atordoa 3 s) | 1265 Purple Shield (absorve 2.000, 60 s) | 1268 Healing Spell (+3.000) | 1265 | 1268 |
| Wood 5162 | 1271 Dragon Cry (atordoa até 5) | 1271 | 1272 Shadowy Walk (+50% esquiva, 15 s) | 1271 | 1272 |
| Water 5163 | nada | nada | nada | nada | nada |
| Fire 5164 | 1277 Earth Faint (área, 3 s) | 1277 | 1278 Sobering Spell | 1277 | 1278 |
| Earth 5165 | 1281 Buddha Quake (área, 5 s) | 1281 | 1282 Heart Lotus (lentidão 50%, 20 s) | 1281 | 1282 |

As faixas no código são `<=20`, `20<v<=40`, `40<v<=60`, `60<v<80` e `80<v<100`. A última não dispara com `4:80` (INFERIDO).
Almas: falar com 5172..5176 e escolher `duel` leva a (354,587), (334,628), (369,664), (414,644) e (412,596), uma por
vez (`dwTar` guarda o ocupante). Os 5177..5181 liberam a alma e devolvem o jogador a (369,606), (355,623), (371,644),
(395,634) e (394,609). No 5180 o script testa a variável errada (`dwNpc5174Id` no lugar de `dwNpc5175Id`, OBSERVADO).

### 14.4 HH (Happiness Hall)
Só há `CAI_264` (Buddhist Monk Purple Moon): ao morrer cria o Black Wind Guarder (5470) em (531,113). `npc.lua` define um
`CAI_264.OnDead` vazio; a versão que cria o 5470 está em `euramerican`. Para 262 e 263 não há classe nem `SpecialEvent`.
**Sem fases, habilidades por vida ou invocação em Lua** nos ids de HH casados por nome (262, 263, 264, 92, 39, 9346, 5473),
procurados em todos os `local/server/**`. O `npc.csv` da HH está vazio, então os ids dos mobs comuns são DESCONHECIDOS.

Skills dos chefes na tabela do cliente (`tabelas/dat/npc_skills.csv`; sem gatilho por % de vida). O número entre parênteses é
a coluna `valor` (INFERIDO: chance de uso; 0 = só por script).

| chefe | skills |
|---|---|
| HH 262 | 1127 Green Robe Master Flying Bomb (1), 1128 Poison Rain (1) |
| HH 263 | 1131 Fa Yuan Bright Rain (1), 1132 Fa Yuan Fire Ball (1) |
| HH 264 | 1134 Xiao Yue Attack Skill (1), 1135 Xiao Yue Bright Rain (1) |
| BC 4494 | 1183 Bloody Skill (1), 1184 Mobs Madly Dancing (1) |
| BC 4497 | nenhuma linha na tabela |
| BC 4498 / 4499 | 1173 Rush (1), 1174 Light Blade (1) / 1175 Cure Spell (1) |
| BC 4500 / 4501 | 1176 Black Dragon Wave, 1177 Metamorphosis (1) / 1178 Sleep Wave, 1179 Tornado (1) |
| BC 4503 / 4502 | 1180 Blaze Skull Rush, 1181 sem nome (1) / 1182 Eruptiveness, 1185 Fire Circle (1) |
| CWC 5161 / 5162 | 1265 (0), 1266 (0,15), 1267 Sheen Slice (0,1), 1268 (0) / 1269 Rush Faint, 1270 Poison Bash (0,15), 1271, 1272 (0) |
| CWC 5163 | 1273 Rapid Crack, 1274 Heavy Crack, 1275 Shadow Crack, 1276 Fire Trap (0,2) |
| CWC 5164 / 5165 | 1277, 1278 (0), 1279 Fire Barb, 1280 Fire Dragon (0,12) / 1281, 1282 (0), 1283 Giant Attack, 1284 Giant Burst (0,1) |
| CWC 5166 | 1298 Pick Pockets, 1299 Ghost Birth, 1311 Nerve Turning (0,15) |
| CWC 5167 | 1301 alvo único, 1302 em grupo, 1303 atordoamento único (0,15) |
| CWC 5168 | 1304 reduz defesa em grupo, 1305 único, 1306 reduz velocidade em grupo (0,15) |
| CWC 5169 | 1307 Slow Down, 1308 HP Infusion, 1309 único (0,15) |

### 14.5 Outras instâncias com classe de ectype (`ectype_class.lua`)
O `nTypeId` é o **id da cena** (13 = `sfb006` Seven Stars Stage, 15 = `sfb08` Spider Catacomb), não o id do ectype.csv
(13 seria a CWC). OBSERVADO: no `npc.csv`, o 4615 está na cena 13 e o 4837 e o 4840 na cena 15 (4613 e 4614 não aparecem em nenhum).

| cena | regra |
|---|---|
| Seven Stars Stage | com 4613 ou 4614 em combate, os dois trocam de posição a cada 60 s; a skill 1240 do Golden Star Tao Guo (4615) o teleporta para (-1142,91) se o sorteio 1..100 cai em 34..65, (-1134,106) se 67..99, e (-1151,109) nos demais |
| Spider Catacomb | Super Battle Spider (4840) em combate cria uma aranha a cada 30 s (4859, 4860 ou 4861); Millenary Iron Scorpion (4837) cria 3 Glass Scorpion (4862) a cada 15 s |

A IA das demais instâncias de nível alto (`sfb015`, `sfb019`, `sfb039`, `sfb043`, `sfb054`..`sfb077`) não foi interpretada aqui;
a lista de chamadas está em `dados/cenas/ai_chamadas.csv`.

### 14.6 Dungeons PvP e de equipe (`script/dungeon/`)

| id | arquivo | condição de fim |
|---|---|---|
| 1 defesa (`protect.lua`) | ondas até `TD_MaxSpawnLevel = 100`, 5 s entre ondas | vence ao limpar as 100; perde se o protegido morre ou o nível médio é 0. Nível dos mobs = média do grupo, mínimo (maior nível - 5) |
| 2 escolta (`husong.lua`) | protegido = NPC 6666 | perde se ele morre; nenhum script chama a vitória (busca por `EndDungeon` em `src/`), INFERIDO no C++ |
| 3 `3c.lua` | 3.600 s | derrubar o protetor inimigo vence. No tempo: maior pontuação; no empate o código dá a vitória a quem abateu **menos** mobs (provável defeito), depois sorteio. Cada onda são 3 levas de 12 mobs (6 por lado); pausa 60 s (onda < 10), 80 s (10..50), 120 s (> 50); brinde com chance 1/900 por segundo |
| guerra de guilda (`guildwar.lua`) | portas abrem aos 300 s; morto revive na hora | o script da dungeon não encerra; `config/guildwar.lua` chama `EndGuildWar()` passado `GuildWarLastTime` (terça e quinta a partir das 20h, INFERIDO 1 = segunda) |

### 14.7 Anti-robô, PK, concentração

Anti-robô: valores e punições na seção 6 (`MaxAskCount 3`, intervalo 1800 s, prazo 180 s; euramerican 900 s e 300 s, com
`AutoAskFlag` e `LoginAskFlag` em 0).

`battle.lua` (as listas têm 3 faixas de punição de PK):

| chave | common | euramerican |
|---|---|---|
| perda de ouro / exp / nimbus | {0,10,20} / {0,2,8} / {0,2,8} | iguais |
| chance de largar equipamento | {0,0,15} | {0,0,0} |
| largar talismã principal ou secundário | não | não |
| `DeBuffWeakTime` | 30.000 | 30.000 |
| `Ectype_MinRiderLevel` | 7 | 7 |

Em instância, quando um mob acerta o jogador pelas costas (`OnNpcBackAttackUser`), o **jogador** leva o efeito 9 (Slow, velocidade -50%)
com chance de 29% (`random(1,100) < 30`). Alvo do efeito INFERIDO pelo nome da função e pela ordem dos argumentos.

UTILIDADE PARA O BOT: em fuga ou puxada dentro de instância, apanhar de costas pode deixar o personagem lento.

`concentrate.lua` (meditação, nível mínimo 30):

| regra | common | euramerican |
|---|---|---|
| `OpenFlag` | 0 (desligada) | 1 |
| contagem máxima | (nível-30)*40+40, teto 400 | mesma, teto 320 |
| +40 ao subir de nível | níveis 30..39 | 30..37 |
| exp/min | 1,8*n*d*(nivItem+1)*(1+a^3/1000)/nivel | 0,75*n*d*(nivItem+1)*(1+a^2/100)/nivel |

`n = 50*(1+nivel/10)+5` (para nimbus, `n/6`); `d` pela cor do item 0..4 = 0,8 / 0,9 / 1 / 1,1 / 1,2; `a` = nível de
forja do item, entre 1 e 12. No nível limite do servidor a exp vira 0 e o nimbus é multiplicado por 1,5. Liga o efeito
2279, desmonta o personagem; área proibida aplica o 2280.

### 14.8 Corrida (`run.lua`)

| regra | common | euramerican |
|---|---|---|
| abertura (dia 1 = segunda, INFERIDO) | dias 1, 3 e 5 às 20h | dia 1 às 19h, dia 3 às 13h, dia 5 às 7h |
| duração | 7.200 s | 7.200 s |
| nível <= 40 | missão 1673, sai de (338,-479), 52 pontos | igual |
| nível > 40 | missão 1674, sai de (126,-528), 146 pontos | mesma saída; missão 1685 (41..50), 1686 (51..60) ou 1687 (61+) |
| prêmio aos 5 primeiros | 50.000 (baixa) ou 100.000 (alta) de nimbus, com anúncio | igual |

A largada sai no tique seguinte de `On1MinTimer` (cerca de 1 min depois da abertura). Efeito 2303 durante a corrida;
cancelar a missão tira o jogador (`SetUserRunInfo 255,255`). A rota é feita de NPCs-marco criados na abertura, com
bifurcações sorteadas entre dois desvios.

## 15. Conferência de 15 afirmações contra `src/` e TSV

| # | afirmação | onde | resultado |
|---|---|---|---|
| 1 | 264 eventos | `eventos.tsv` (265 linhas com cabeçalho) | confere |
| 2 | 892 `ui*` chamadas, 869 registradas, 23 não | `ui_uso.tsv` | confere |
| 3 | 13 `uiWar_*` entre as inexistentes | `ui_uso.tsv` | confere |
| 4 | 175 registradas nunca chamadas | `ui_nao_chamadas_por_script.txt` | confere |
| 5 | 326 constantes: 260 do exe, 66 de Lua | `ev_valores.tsv` | confere |
| 6 | anti-robô devolve 7 valores (texto, imagem, 4 respostas, tempo) | `frm_anti_robot_ex` L26..L41 | confere |
| 7 | rolagem enviada no `OnHide` | `frm_itemroll_ex` L92..L106 | confere (`bRoll` ausente vira `false`) |
| 8 | `uiTaskAcceptTask(taskid, 1)` | `frm_task_ex` L24 | confere |
| 9 | `uiCharSelectRole(index - 1)` | `lay_select_character2` L65 | confere |
| 10 | excluir personagem exige CTRL e SHIFT | `lay_select_character2` L70 | confere |
| 11 | voltar à seleção é um stub | `system_menu_ex` L1056 | confere |
| 12 | venda chama `uiBusinessAddSaleItem` com 1 argumento | `frm_business_ex` L1177, L1259, L1361 | confere |
| 13 | nenhum script usa `io.open`, `io.popen`, `os.execute` | busca em `src/` | confere |
| 14 | `lay_login.lua` não chama `uiLogin*` | `lay_login` | confere |
| 15 | auto-barra lê `EffectList` e usa `uiItemCanUseItem` | `frm_auto_bar` L309, L317 | confere |

Corrigido nesta rodada: 166 para 170 `ui/*.dat`; sentido de `a` e `b` em `NpcLocation`.
