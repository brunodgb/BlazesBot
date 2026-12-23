# SISTEMAS do jogo no client.exe 6403 (frente `sistemas`, 21/12/2026)

Alvo: `bin/client.exe` ver.6403, PE32 x86, base 0x400000, sem ASLR (VA = RVA + 0x400000). Trabalho **só estático**: nada ao vivo, nenhuma leitura de processo, nada escrito no jogo.
Rótulos: **OBSERVADO** (visto na desmontagem/decompilação/tabela), **INFERIDO** (dedução), **DESCONHECIDO** (sem prova).
Cada achado útil termina com `UTILIDADE PARA O BOT:` (o que melhoraria ou arriscaria; nada foi implementado).
Nenhum arquivo de credencial foi lido. Nada deste relatório vale para o bot antes de prova ao vivo (regra do projeto).

## 0. Material novo desta frente

| arquivo | conteúdo |
|---|---|
| `dados/relatorios/sistemas.md` | este relatório |
| `dados/sistemas/msgs_registradas.tsv` | 66 registros `id -> handler, nome` das mensagens de jogo `game_system` (pet, missão, correio, leilão, calendário, cena, criatura), com o VA da função registradora |
| `dados/sistemas/eventos_por_sistema.tsv` | os 708 eventos `cev/sev/c2s/s2c` classificados por sistema (ordinal, nome, direção, assinatura, objeto, funções que os citam) |
| `dados/sistemas/c/*.c` | 49 funções descompiladas (Ghidra) citadas abaixo |
| `scripts/sistemas_msgs.py`, `sistemas_nomes.py`, `sistemas_refs.py`, `sistemas_fstr.py`, `sistemas_eventos.py`, `sistemas_ghidra.bat` | extratores (Py 3.10 + `ferramentas/pylib`) |

Limite honesto: a classificação por sistema dos 708 eventos é por **regex no nome** (132 ficaram em "outros": movimento, loot, ranking, skill, dungeon). Revise à mão antes de contar com os números.

## 1. Mecanismos comuns (leia antes dos sistemas)

### 1.1 DOIS canais de rede, não um (CONFERIR antes de cruzar com rede2/rede3)

| canal | como chega | exemplos | ids |
|---|---|---|---|
| **A. eventos** `cev_*/sev_*/c2s_*/s2c_*` (708, 354 por direção) | dentro dos comandos `0x3FF s2c_event` / `0x402 s2c_sys_event` como `u16 id remoto + args`; C2S pelo emissor `A71B60..A71C70` (um por aridade: `A71B60`, `A71B80`, `A71BA0`, `A71BD0`, `A71C00`, `A71C30`, `A71C70`) recebendo o **objeto do evento** (`0x105D128...`) | time, troca, loja NPC, banco, barraca, guilda, pesca, pet (C2S), calendário (C2S) | ordinal da ordem do CRT; id de fio real = DESCONHECIDO (prova ao vivo, `rede2_ids_vivo.py`) |
| **B. mensagens de `game_system`** | comando `0x1 game_system` = `u8 sistema` + `u16 msg`, despachado por `4551D0 -> 576740` num canal por nome (`574D60(1,"game_system",...)`); registro `4551B0(id, this, handler, nome, dflt)` | **pet 0xC9..0xD4, missão 0x51..0x57, correio 0x579/0x57A, leilão 0x12D..0x12F, `tb_*` 0x65/0x66, calendário 0x65, cena 0x0B/0x0C/0x0E/0x15/0x2F/0x30, criatura 0x0F..0x36, `s2c_dmglist` 0x18** | **ids reais OBSERVADOS** em `dados/sistemas/msgs_registradas.tsv` |

- OBSERVADO: `0x65` aparece duas vezes (`s2c_tb_list` em `9160B0` e `s2c_calendar_update_data` em `9DE2E0`): o que separa é o **byte de sistema**, que o registro não mostra no push (vem do canal/objeto `this`). O mapa completo "byte de sistema -> sistema" é DESCONHECIDO.
- OBSERVADO: no C2S, missão (aceitar/entregar) também usa o canal B (`455200(sistema, 0x54|0x52)` + `9F90C0` por campo + `74C160`), **não** a camada de eventos (ver 2.11).
- OBSERVADO: `cev_misc_takebus_by_station` (objeto `0x1075A18`, ordinal 347) **não é emitido por código nenhum**: o único `imm` com o VA do objeto está em `E602C5` (init do evento). Fecha a lacuna da SÍNTESE: o ônibus/teleporte por estação anda por **GHTTP** (2.10), não por esse evento.

### 1.2 Sistemas achados por nome (registro de gerenciadores)

`47C610(nome)` devolve o gerenciador do sistema. Nomes e nº de chamadas estáticas (OBSERVADO, `sistemas_nomes.py`): `dungeon` 64, `business` 24, `guild` 22, `skill` 18, `user_trade` 16, `ectype` 14, `battle` 7, `friend` 6, `murder` 2, `inherence` 1, `auction` 1, `worldevent` 1. `574D60` só cria o canal `game_system` (7 chamadas: `7FB4DB`, `80A34E`, `886CD1` ...). Os Lua `ui*` checam o sistema pelo nome antes de agir (`uiBusinessBuy` -> `47C610("business")`; `uiUserTradRequest` -> `47C610("user_trade")`) e devolvem **false sem erro** se ele não existe (OBSERVADO em `009304E0.c`, `00999D10.c`).

### 1.3 GHTTP = `hlink` enviado como texto ao servidor

`74C170 sendGhttp` (já na SÍNTESE: mensagem `0x40A`, string). OBSERVADO: `CAutoWalk::_ChangeScene` (`85A7C0`) monta `"traffic:Station?from=%d&to=%d"` e a entrega a `74C170`. Os mesmos esquemas aparecem como `hlink="String:<esquema>:<ação>?args"` nos textos de diálogo: `task:TryAccept/TryFinish/Doing/locate`, `npc_shop:buy/sale?owner_table_id=`, `traffic:Station?from=`, `busline:line?id=`, `bank:pwd?pwd=set`, `bank:show`, `pet:NA`, `auction:NA`, `auction_get:NA`, `mail:NA`, `card:NA`, `sethome:home?npc=`, `local:busstation`, `local:specialnpclist`, `identify/smithing/enchant/...`, `life_skill:skill?index=`. INFERIDO: o esquema decide se é tratado localmente (`local:`) ou mandado ao servidor.
UTILIDADE PARA O BOT: o bot já usa `traffic:Station` (`conversa_com_npc.py`, `bc/ui_service.py`); aqui ganha a **prova de que o cliente faz o mesmo** na viagem automática entre cenas, e a lista de esquemas disponíveis para novos comandos (todos precisam de prova ao vivo e do gate de conexão do `LUA_QUE_DERRUBA_A_CONEXAO`).

### 1.4 Objeto do jogador local e constantes (OBSERVADO nas decompilações)

`767120` = jogador local (CGameNpc do usuário). Campos vistos (offset no objeto):

| offset | uso | onde |
|---|---|---|
| `+0x7F8` | ponteiro da cena; `[cena+0x150]` e `[cena+0x154]` ids de cena/recurso | `85A200`, `8532C0`, `957660` |
| `+0x810/+0x814` | posição (float x, y) | distâncias NPC (`8A0CE0`, `97F960`) |
| `+0x838` / `+0x83C` | contêineres de item (equipar exige ambos não nulos) | `955A90`, `957660` |
| `+0x840` | CSkillContainer (já na SÍNTESE) | |
| `+0x8B4` | **flag "montado"** (`uiUserIsRide` = `[user+0x8B4] != 0`) | `98C9B0`, `7F9710` |
| `+0x8C0` -> `+8` -> byte `+8` | ação atual (tipos 9/0xA = melee/range) | `7F9710` |
| `+0xF30/+0xF34` | id do próprio usuário (u64, "evidSelf") | `98A730` |
| `+0x1088` -> `+0xDC` | dinheiro no banco (`CItemBank`) | `919930` |

Constantes (valores lidos do `.rdata`): `0xE8D070` = **200.0** (double; distância máxima de interação com NPC: compra, aceitar e entregar missão); `0xE8D158` = **60.0** (double; chegada à estação no `CAutoWalk::Tick`); `0x103D354` = `0x10397F0` = **20.0** (float; escala tile -> mundo do `uiWorldMap_AutoWalk` e do `CAutoWalk`). Unidade da distância: DESCONHECIDA (coordenadas do mundo, não tiles).
UTILIDADE PARA O BOT: 200 é o teto real de "perto o bastante" para Buy/Accept/Finish; o bot que chega com folga evita o `MSG_NPC_INTERACTIVE_DIS_TOO_LONG` (que também **zera `[ctx+0x138]`**, o NPC do diálogo). O campo `+0x8B4` é um segundo caminho para "montado" além do Lua.

### 1.5 Convites unificados ("Remind")

Classes `OnRemind*` (RTTI `CStorageCallBack`): `OnRemindTeamByInvite` (CGameSystemTeamClt), `OnRemindRequestTrade` (UserTradeClt), `OnRemindNewTrade` (CGSStallCltUI), `OnRemindRequestFriend` (**CGSRelationClt**, o sistema de relações/intimidade), `OnRemindOtherAddYou` (FriendClt), `OnRemindRequestGuild` (GsGuildClt), `OnRemindRequestDuel` (**CGsBattleClt**), `OnRemindRequestCallFriend` (GsItemClt), `OnRemindRequestInvite` (Dungeon/Ectype), `OnRemindRequestDungeonTeam`, `OnRemindSchoolNotify*`, `OnRemindCalendarEventSyncFromOther`. OBSERVADO (RTTI). INFERIDO: todo convite entra por uma fila de lembretes com a mesma UI de aceitar/recusar.
UTILIDADE PARA O BOT: um único ponto de leitura (a fila de lembretes) detectaria convite de time, troca, duelo, guilda e "call friend" que o bot hoje ignora ou trata por imagem; DESCONHECIDO onde fica a fila em memória.

## 2. Sistemas

### 2.1 Party / time (convite, aceitar, sair, líder, fila)

- **Classes (OBSERVADO, RTTI):** `CGameSystemTeamClt` vtable `0xEC0A94` (18 virtuais), `CGameSystemTeamShared` `0xEC07DC`, `CSsjxTeamClient` `0xEC0A34` (23), dados `CTeamData` `0xE9EB50` e `CSsjxTeamData` `0xE9EB5C`; **fila/procura de time** = `CGameSystemTeamBuild` `0xEAA3EC` / `CGameSystemTeamBuildClt` `0xECAF6C`.
- **Rede, canal A (OBSERVADO, nomes/assinaturas; emissores = funções que citam o objeto):**
  - C2S: `c2s_team_invite_by_id(I)` `0x880530` (obj `0x106D488`), `invite_by_name(s)` `0x880A50`, `see_member(I)` `0x880560`, `elevate_captain(I)` `0x880590`, `banish_by_id(I)` `0x8805C0`, `dismiss` `0x8805F0`, `leave` `0x880610`, `agree_invite(I)` `0x8818A0` (obj `0x106D680`), `refuse_invite(I)` `0x8818E0`, `set_attrib(ii)` `0x8804F0`; `EV_C2S_CaptainAssign(dds)` (atribuir loot, ordinal 216).
  - S2C: `s2c_team_message(S)`, `s2c_team_by_invite(Is)`, `s2c_add_team_member(I)`, `s2c_del_team_member(I)`, `s2c_team_clear_all`, `s2c_team_update_one_member(m)`, `s2c_team_update_some_member(m)`, `s2c_team_set_attrib(ii)`, `s2c_online_member`, `s2c_offline_member`; comando de fio `0x3FD s2c_update_team` -> handler `766CC0` -> `87FDE0` (rede3).
  - Cada emissor é uma função curta de 1 linha `A71B80(0, objeto, 0x49, args)` (OBSERVADO em `0x880530`). `I` = identificador de usuário (u64, INFERIDO pelo uso de `+0xF30/+0xF34`).
- **Fila (TeamBuild):** mensagens do canal B `s2c_tb_list` (0x65, handler `915C50`) e `s2c_tb_finish` (0x66, handler `914A90`), registro `9160B0`; textos `msg_tb_type_task`, `msg_tb_type_fb`, `msg_tb_select_type`, `msg_tb_already_inteam`, `msg_tb_nouser`. INFERIDO: quadro de procura de grupo por tipo (missão ou dungeon "fb"). **Não** é `s2c_waiting` (`0x3FB`, fila de login).
- **Lua (OBSERVADO, impl):** `uiTeamHaveTeam` `0x9892C0`, `uiTeamGetCount` `0x989570`, `uiTeamIsCaptain` `0x989400`, `uiTeamCanInviteByName` `0x988F70`, `uiTeamInviteByName` `0x989100` (só líder), `uiTeamGetMemberInfo` `0x98A730`, `uiTeamGetMemberPetInfo` `0x9896D0`, `uiGetPartyInfo` `0x91E700`, `uiWorldMap_GetSelfTeamOtherPlayerInfo` `0x9CB8A0` (posição dos companheiros), `uiLootBody_GetTeamUserNameList` `0x9B1020`, `uiInterfaceSetTeamSmall`.
- **Estado em memória:** `98A730` obtém o time por `47C610("...")` + vtable `+0x40`, compara o id do usuário com `+0xF30/+0xF34` e itera membros (vetor com contagem em `[time+0x2A8]`, cada membro com id u64 em `+8/+0xC` e campo `+0x38`); o layout que o bot usa (nome em `time+0x144`, passo `0x88`) está em `docs/PONTEIROS.md`. Eu **não** reconciliei os dois.
- **"Party" nas tabelas = classe/seita (门派), não "time"** (`m_Party` no item, `need_party` em `traffic_line`, `uiGetPartyInfo` = classe). INFERIDO. `CExpr_Party/PartyHP/PartyMP/PartyDPS/UserParty/UserPartyIndex` têm significado DESCONHECIDO (não decompilei).
- **Time de dungeon / sala de cave (OBSERVADO):** 84 eventos (`cev/sev_dungeon_team_*`, `*_room_*`, `ectype_room_*`, `lineup_*`) — classes `CDungeonTeamOperator_Clt` `0xECA93C`, `CGsDungeonClt` `0xECA1CC`, `CGsEctypeClt` `0xEDA6EC`; Lua `uiDungeon*`/`uiEctype*` (`uiEctypeInviteOtherPlayer` `0x9887A0`, `uiEctypeAnswerInvite` `0x9887C0`). Formação (`lineup`): **`lineup.csv`/`lineup_pos.csv` ausentes do `data.evp`** (`csv_loaders.tsv`) -> sistema de formação provavelmente morto neste servidor (INFERIDO).
- UTILIDADE PARA O BOT: (a) o líder pode ser lido pelo Lua `uiTeamIsCaptain` como contraprova da memória; (b) `c2s_team_elevate_captain/dismiss/leave` existem como eventos separados: "sair do time e aceitar o convite do outro" (porteira da BC, REGRAS 221) é `leave` + `agree_invite(inviter)` — duas mensagens, sem passar pela UI; (c) risco: nenhum emissor foi provado ao vivo; chamar o emissor direto sem a UI pode divergir do estado local.

### 2.2 Troca entre jogadores (trade)

- **Classe:** `CGameSystemUserTradeClt` `0xEC27DC` (16 virtuais). Gate `47C610("user_trade")`.
- **Fluxo C2S (OBSERVADO):** `uiUserTradRequest` `0x999D10` -> `8AAEF0` (abre confirmação) -> callback `8AABB0` (só age se `param_2==1`, ou seja OK) -> `c2s_request_trade(d)` (obj `0x1073FC0`); depois `agree/refuse_request_trade(d)` `0x8A9520/0x8A9470`, `change_trade_money(d)` `0x8AA150`, `change_trade_point(d)`, `add_trade_item(d)` `0x8AB020`, `del_trade_item(d)` `0x8AA070`, `lock_trade_items` `0x8AA220`, `confirm_trade` `0x8AA290`, `cancel_trade` `0x8A95C0`.
- **S2C:** `request_trade(d)`, `begin_trade(di)`, `change_trade_money`, `change_trade_point`, `add_trade_item(m)`, `add_trade_self_trade_item_res(db)`, `del_trade_item`, `lock_trade`, `other_lock_trade`, `unlock_trade`, `other_unlock_trade`, `cancel_trade`, `finish_trade` (ordinais 303..315).
- **Lua:** `uiUserTradRequest(Ex)`, `uiUserTradeAddItem` `0x999BF0`, `RemoveItem`, `SetMoney`, `Lock` `0x999C80`, `Confirm` `0x999CB0`, `Cancel` `0x999CE0`, `GetUserTradeInfo` `0x99A3E0`, `GetMyTradeItemList`, `GetOtherTradeItemList`.
- Protocolo em duas fases (travar, depois confirmar; o outro lado também trava/destrava): OBSERVADO pelos nomes `lock/other_lock/unlock/other_unlock`.
- Item com `m_bCanTrade=0`: 3.273 dos 10.263 itens (`item.csv`).
- UTILIDADE PARA O BOT: o bot não negocia hoje; se um dia fizer entrega entre contas (ex.: passar item para a conta de venda), o caminho Lua existe, mas **exige o outro jogador aceitar a confirmação** (`OnRemindRequestTrade`) e a dupla trava. Risco alto de estado preso (cancelar sempre ao falhar).

### 2.3 Loja de NPC, compra e venda

- **Classes:** `CGameSystemBusiness` `0xEA3C8C`, `CGameSystemBusinessClt` `0xEC258C` (16), regra `CBusinessRule/Clt` `0xEBEF18/24`; entradas de NPC `CNpcShopEntry` `0xE9FA58`. Gate `47C610("business")`.
- **Tabela:** `npc_shop.csv` (161 linhas; colunas `ID, OwnerID, Name, SaleAgio, SaleItems, LimitItems`; `OwnerID` pode ter vários NPCs separados por `;`).
- **Venda (OBSERVADO):** `uiBusinessSale(npcObjectId)` `0x930CE0` -> `8A08D0` (sistema `business`) -> **`c2s_sale_items(dm)`** (obj `0x1073AF8`; `8A08D0` é a única função que cita o evento). Sem jogador local o Lua loga `LOG_DEF_RETURN_ERROR(pUser) ... UiGlobal_BusinessSale` (linha 0x22F) e retorna false.
- **Compra (OBSERVADO, `008A0CE0.c`):** `uiBusinessBuy` `0x9304E0` -> `8A0CE0(this, npcObjectId)`: se a lista de compra (`[this+0x23C]` = contagem; nós em `[this+0x238]`, lista em `+0x234`) está **vazia, retorna 1 sem enviar**; senão acha o NPC por objectId (`47D3F0`), confere a distância <= 200,0 e monta o blob = `u32 contagem` + `u32` por item (`[nó+8]`) e envia **`c2s_buy_items(dm)`** (obj `0x1073AB0`). Dica: `uiBusinessAddBuyItem` `0x931850` (4 args) enche a lista.
- **S2C:** `s2c_open_npc_shop(ddd)`, `s2c_open_npc_limit_shop(dddm)`, `s2c_open_sale_ui(dd)`; loja de pontos: `c2s_buy_items_from_point_shop(iiiidi)` `0x8A4FE0`/`0x91F530`, `point_shop_query_point/open`, `s2c_point_shop_*`.
- **hlink do diálogo:** `npc_shop:sale?owner_table_id=` e `npc_shop:buy?owner_table_id=` (strings `0xEA3B08/0xEA3B64`).
- Item vendável por NPC: `m_bCanShop=1` em 2.658 itens; `m_bPointShop=1` em 2.308 (`item.csv`).
- UTILIDADE PARA O BOT: o tamanho da lista é limitado só por `uiBusinessAddSaleItem`; (a) `Sale` com NPC fora de 200 não envia; (b) "sai sem vender nada" (lista vazia) é **silencioso** no caminho de compra: o bot deve conferir a contagem da lista antes de confiar no retorno true; (c) o evento tem o mesmo formato (`d` NPC + `m` blob), então a venda em lote é uma única mensagem por NPC.

### 2.4 Bolsa, banco, armazém e banco de guilda

- **Classes:** `CItemBags` `0xE9285C` (21 virtuais), `CItemBag` `0xE93078`, `CItemContainer` `0xE92FA4` (22), `CItemBank` `0xEA431C` (21), `CGsBank/CGsBankClt` `0xEA42AC/0xEC7574`, UI `CUiBank*` (`0xEC76BC..0xEC7824`), `CNpcBankEntry`; guilda: `CGuildBank` `0xEA71CC` (21), `CGuildBankHistory`, `CUiGuildBank` `0xEC7FE4`.
- **Rede (canal A, OBSERVADO):** bolsa S2C `sev_bag_item_update/exchange_grid/removed/added` (ccc..m); banco C2S `cev_update_bank_item(m)` (`8C7B70`, `8C7CA0`), `cev_update_bank_money(bd)` (`0x919930`), `cev_bank_pwd_valid(dddd)` (`0x919A30`), `cev_bank_set_pwd(dddddd)`; banco S2C `sev_bank_data(md)`, `item_update/exchange_grid/removed/added`, `money_updated(d)`, `timelimit(m)`, `sev_bank_pw`, `set_pw`, `set_pw_ret(s)`; bolsa extra `cev_item_ultrabank(ccci)` `91896A`, `cev_item_ultrabag(dd)`; guilda: `cev_update_guildbank_item/money`, `sev_guildbank_*`, `cev_guildbank_history_query`.
- **`uiBank_ChangeBankMoney(int, bool)` `0x919930` (OBSERVADO):** `valor-1 < 3999999999` (limite de 4 bilhões); com bool = 0 confere `[[user+0x1088]+0xDC] >= valor` (dinheiro no banco, ou seja **sacar**); com bool != 0 confere o dinheiro do jogador (`444D00`) (**depositar**); se faltar dinheiro mostra mensagem (`4F0410` + `57AD60`) e **não envia**; senão emite `cev_update_bank_money(bd)` (obj `0x1074AA8`, ordinal 317; `b` = depositar, `d` = valor). Saldo no jogador: `[user+0x1088]` (CItemBank) `+0xDC`.
- **Senha do banco:** `cev_bank_pwd_valid` e `cev_bank_set_pwd` (`dddddd`: o formato sugere a senha como 6 u32; INFERIDO); `sev_bank_pw` pede a senha; hlinks `bank:pwd?pwd=set` e `bank:show`. Lua `uiBank_ValidBankPass` `0x919A30`, `uiBank_SetBankPass` `0x919C80`.
- **Lua do banco:** `uiBank_GetBankMoney` `0x9186C0`, `GetItemCount` `0x918D80`, `ItemPutInDefaultBank` `0x9198D0`, `TakeOutBankItem` `0x918C80`, `FindEmptyCoord` `0x918DD0`, bolsas extras (`GetUltraBagCount`, `GetUltraBagEndTime`, `ItemPutInUltraBank`). Chaves de dados do usuário no servidor: `bankmoney`, `ultraBag0/1`, `ultraBank%d` (OBSERVADO em `472FE0`).
- Item que não pode ir ao banco: `m_bCanBank=0` em 922 de 10.263 itens.
- UTILIDADE PARA O BOT: guardar dinheiro/itens no banco é viável por Lua (`uiBank_ChangeBankMoney` é checado localmente antes de enviar, então devolve cedo sem erro de rede), mas exige o NPC de banco aberto e a senha validada; o saldo `[[user+0x1088]+0xDC]` é um **terceiro ponto de leitura** para "dinheiro" (além do `money` do jogador) — DESCONHECIDO o offset do dinheiro do jogador em `444D00`.

### 2.5 Equipamento e durabilidade

- **Equipar (OBSERVADO):** `uiItemEquipItem` `0x955A90` / `uiItemEquipItemByPart(item, parte)` `0x957660` (parte 0..0x12 = **19 partes**; maior que 0x12 -> false) exigem `[user+0x838] != 0` (e `[user+0x83C]` na versão por parte), item existente (`583A60`), e delegam a `7DDB20(item, parte|-1, 0)` que emite **`cev_equip_a_item(ccccd)`**; `cev_unequip_a_item(cccc)` por `955BC0`. Usar item: `7DDD30` faz um `switch` pelo "tipo de uso" `[classe_do_item+0x548]` (0..0xC) e emite `cev_use_a_item(cccmd)`; grava `timeGetTime()` em `[item+0x138]` (último uso, OBSERVADO).
- **S2C:** `sev_equipment_changed(im)`, `equiped(im)`, `unequiped(i)`, `sev_item_refresh_equipment(m)`, `sev_item_other_equipment_data(dm)` (ver equipamento alheio, `cev_item_see_equipment(d)`); `s2c_chr_equipment_changed` (canal B, 0x0F, handler `802EB0`).
- **Classe:** `CCreatureEquipments` `0xE94BD8`; instâncias `CItemSignEntry` (sign/unsign), `CItemSuitCastEntry`, `CItemSafeSmith8Entry`...; tabelas `itemsuit.csv`/`itemsuitpart.csv`.
- **Durabilidade:** o campo **existe só como dado de classe**: `m_MaxHardiness` (`item.dat +0x11C`): 3.476 itens com valor (2.234 com 3000, 1.239 com 100, 3 com 1000, 1 com 300; 6.786 com 0). Exposto ao Lua só como campo `MaxHardiness` da **classe** do item (`964310`, tabela de campos estáticos; **não** é a instância). **Não existe** no exe nenhuma string de reparo/desgaste (`repair`, `durab`, `hardiness` além desses 2 nomes). **Valor atual da durabilidade e sistema de reparo: DESCONHECIDO (aparentemente ausente no cliente).** Não confundir com `smithing`/`CItemSmithingEntry` (forja).
- UTILIDADE PARA O BOT: nenhuma leitura de desgaste é possível pelo cliente conhecido; se uma peça quebrar, só o servidor sabe. Se o bot um dia trocar equipamento por conjunto (ex.: set de vida x set de dano), `uiItemEquipItemByPart` cobre as 19 partes com 1 chamada Lua cada (cada uma emite um evento; sem prova ao vivo).

### 2.6 Montaria (Saddle / MaAn / Break Soul) e ônibus

- **"MaAn" = 马鞍 (sela)** (INFERIDO: pinyin + texto da skill). Fecha o `?` da ficha `uiUserReviveWithMaAn`: **revive pela habilidade da sela** (Born of Fire, skill 711).
- **Estado (OBSERVADO):** `[user+0x8B4] != 0` = montado (`uiUserIsRide` `0x98C9B0`). `CExpr_IsRide` / `IsRideHost` / `Ride` / `UnRide` / `RideSpeedRate` / `MaAnRide` / `MaAnCanRide` / `MaAnEquip` / `MaAnSkillLevel` / `MaAnPreTime` (expressões de skill/efeito).
- **Rede (canal A):** `cev_unride` (`7F9710`, `7FA210`); `cev_item_maan_addtelent/putinfo/getout/setdefault` e `sev_item_maan_putinto/getout/setdeault/addtelent` (sela como item com talentos); `cev_item_rider_smith(dd)` (`9A80F0`) e `cev_item_rider_speed(dd)` (`95BDA0`) (forja e velocidade da sela); `sev_item_rider_speed`; `sev_refresh_user_extra_maancnt`; `event_maanskill_refresh`, `event_user_extra_maan_changed`, `extraMaan`/`ExtraMaanLocked` (desbloqueio de sela extra); revive: `sev_user_maan_revive_request(s)` -> resposta `cev_user_maan_revive_response(b)` por **`7F8180`** (decompilado: envia `A71B80(0, 0x1064820, 0x62, 1)`, **sempre aceita**), chamada por `uiUserReviveWithMaAn` `0x98FC50`.
- **Mecanismo da regra "montado ignora skill" (OBSERVADO em `007F9710.c`):** o tratador de uso de skill, estando montado (`[user+0x8B4]`), exige o byte `[X+0x161] != 0`, onde `X = 5CB740()` (objeto da skill em uso; INFERIDO que seja a linha do `skill.dat`, porque `+0x161` bate com a **coluna `IsRide`**, `_nomes_skill.tsv f_0161`, que o loader `555510` preenche); se for 0, mostra a mensagem de montaria (`4F0410` + `57AD60`) e **não envia nada**. Exceção: skill `[+4] == 0x2C8` (712, "Single Riding Skill", invoca a montaria padrão) vai por outro caminho (`7F7B60` + `A71B60`) mesmo montado. `skill.dat`: 263 de 1.503 skills têm `IsRide=1` (as de sela: 703..708 Vigour/Swift Pace, 709 **Wind Controlling**, 719/720/722, 726 "神龙灵传" (teleporte: grava 5 pontos, 10 usos por dia, INFERIDO do texto), 727/728 Full Speed, 4072..4079, 4081). Isso explica a regra do `REGRAS-DO-JOGO.md` l.96 ("só a skill de velocidade funciona montado").
- **Tabelas:** `ride.csv` (359 modelos: `model, speed, ride_pose, move_type`; velocidade 157 nas primeiras linhas), `bus_path.csv` (24 trajetos: nível 70..99, `NeedMoney`, `NpcId`, `IsFly`, modelo `npc238`, `MoveSpeed 300`, `TakeCondition` expressão), `bus_dots.csv` (24 rotas com pontos "x y z;..." ignorando bloqueio), `bus_station.csv` (**0 linhas de dados**; só cabeçalho). Msg do canal B `0x2B s2c_creature_bus_line_changed` (`8057F0`); dado do usuário `busid`; `CBusMoveToAction`/`CActionBusMoveTo` (ação tipo 0xE da SÍNTESE). INFERIDO: ônibus voador pago só existe a partir do nível 70 e `bus_station` está desligado.
- **Texto das skills de sela (`textos/skill.csv`):** 711 Born of Fire (20% de chance de reviver, recarga 5 min, proibida com nome vermelho, "montaria +10"), 714 Break Soul (-2000 defesa física, -500 atributos, 60 s, "montaria +12"), 318 Purple Crystal.
- UTILIDADE PARA O BOT: (1) `skill.dat[IsRide]` dá, por skill, a resposta exata a "isto funciona montado?"; hoje a regra está só em texto; (2) a sela exige `+10` / `+12` (INFERIDO: nível da sela, `rider_smith`); (3) montaria é flag em `+0x8B4` (leitura de memória barata); (4) risco: `7F8180` aceita sempre; se o bot chamar `uiUserReviveWithMaAn` na hora errada gasta a recarga de 5 min sem querer.

### 2.7 Pet (de combate) e comida (fome/happy)

- **Classes:** `CGameSystemPet` `0xEC113C`, `CGameSystemPetClt` `0xEC133C` (52 virtuais), `CUiPet` `0xEB78CC`, `CUiCtrlPet` `0xEB787C`, `CHudPet` `0xEBEC70`, IA `CAICombatantPet` `0xEA18C4`, `CAINonCombatantPet` `0xEA17AC`, tabela `CGameResTablePet`/`CGameResTableSmallPet`; NPC/pet = `CGameNpc` (110 virtuais).
- **Mensagens do canal B (OBSERVADO, `dados/sistemas/msgs_registradas.tsv`, registrador `893590`):** `0xC9 s2c_update_pet` (`88EB90`), `0xCA update_pet_one` (`88FBE0`), `0xCB pet_die`, `0xCC update_opshow`, `0xCD update_puppet`, `0xCE update_oppuppetshow`, `0xCF update_pet_hpmp` (`88EBE0`), `0xD0 update_pet_exp` (`88ED60`), **`0xD1 update_pet_enjoyrate` (`88F910`)**, `0xD2 update_pet_skill_auto`, `0xD3 update_pet_dps_arm`, `0xD4 update_pet_closerate` (`88FAF0`); também `0x1A s2c_update_pet_data` e `0x28 s2c_small_pet_changed` (criatura).
- **C2S (canal A, OBSERVADO):** `EV_C2S_ReCallPet(d)`, `PetCommand(dd)` (ataque/defesa/passivo: `uiUserCurrentCombatPetAttack` `0x991780`, `Defence` `0x992080`, `Passive` `0x9923B0`, `Recall` `0x991080`, `Release` `0x991400`, `Return` `0x991D40`), `RenamePet(s)`, `SavePet`, `FreePet(i)` `0x9B2500`, `FreeCurrentPet`, `CarryPet(i)` `0x9B24A0` (valida e emite `0x69`), `ReleasePet`, `RecallPet`, `smallpet_autoloot(i)`, `CEV_PetSkillAutoChanged(d)`, `EV_PetCommand(dd)`, `EV_PetUseSKill(dd)`, `EV_PetSkillAutoRelease(dii)`; S2C `EV_S2C_NpcBeTamed`, `EV_NpcBeTamedShow`, `sev_petuseskill_begin/end`, `EV_S2C_PetView`.
- **Fome / "happy" = `EnjoyRate` (OBSERVADO em `0x659120`, tratador do pet por tipo de atualização `0xC9/0xCA/0xCD/0xCE`):**
  - byte `pet+0xFCC` (`param_1[0x3F3]`) é o **enjoyrate (0..100)** (confirmado também em `uiPet_GetMySmallPetData` `0x9B2600`, que o lê ao lado do literal `100` = máximo; e em `65F800`, onde `==100` -> "cheio").
  - A cada tick (`0xCA`), se o relógio global `DAT_0117B2C8` passou **600** desde `[pet+0xFD8]` (`param_1[0x3F6]`) e o valor > 0, **desce 1** (mínimo 0) e grava o instante: **-1 de happy a cada 600 unidades do relógio** (unidade: segundos, INFERIDO pelo uso em `+0xE34/+0xE38`; SÍNTESE chama o relógio de "segundos Unix").
  - Com enjoyrate = 0, grava o instante em `[pet+0xFE4]` (`param_1[0x3F9]`) e, passados **60** (`0x3C`) com o mestre presente (`[pet+0xFA8]`), mostra `msg_pet_enjoyrate_zero_info` e chama a virtual `+0x78`/`+0xE0` (INFERIDO: **recolhe/solta o pet**; o texto aponta o mesmo).
  - `[pet+0xE30]` != 0 (pet morto) sai sem tocar nos contadores.
  - Lua `uiPet_GetMyCurrentCombatPetPetDataInfo` `0x9B3550` devolve `EnjoyRate` e `MaxEnjoyRate` (strings `0xED71D8/E8`).
- **Comer (OBSERVADO, `65F800 CGameSystemPet::CanFeed`):** retorno **0 = pode**, 1 = não é pet/alimentável, 2 = item **não é do tipo `0x46`** (`[linha_item+8] != 0x46`; INFERIDO: `0x46` = tipo "comida de pet"), 3 = esta comida não consta na lista `Foods` do tipo de pet (`CExpr_CanFeed`, lista em `005CAF40`), 4 = pet inválido/não é o atual, **5 = enjoyrate já em 100** (`param_3[0x3F3] == 100`, "cheio"). Mensagens: `msg_petfeed_full`, `msg_petfeed_pet_notmatch`, `msg_petfeed_tar_invalid` (em `962180`), `CExpr_AddEnjoy` (efeito de comida).
- **Pet "pequeno" (`small pet`, o companheiro; não é a classe Fairy):** `uiPet_GetMySmallPetData` lê `+0x3C4` (id de linha), `+0x3C8`, `+0xFF4`, `+0xFF8..+0x1004` (4 dwords), `+0x1044` (byte: `3 - valor`); `small_pet.csv` tem 35 níveis (`LEV, NEXT_LEV_EXP, NEXT_LEV_TIME` em horas: 120 exp/2 h no nível 1... até o 35); `CExpr_AddSmallPetExp/Rate/Random`, `CanAddSmallPetEffect`; textos `msg_small_pet_*` (renomear, mudar aparência).
- **Tabela:** `pet.csv` (5 linhas: ID 1..5 `Type`, fórmulas `Hp/Mp/Att/Dam/Arm/Dodge` por `MonsterGetHp(Level)` etc.: ex. tipo 1 = 1,5*HP, 0,8*DPS, 1,35*Armadura).
- UTILIDADE PARA O BOT: **o "happy" cai 1 a cada 10 min** (600 u se segundos), e **chega a 0 em ~16 h 40 min** a partir de 100; com 0 o pet some em 60 u. Isso dá o ritmo mínimo certo para a comida (hoje por medição). Ler `pet+0xFCC` (byte) por memória elimina o tempo fixo; `CanFeed==5` confirma "não precisa alimentar" sem gastar a comida. DESCONHECIDO: ponteiro do pet atual (`[user+0x...]`) — o bot já tem o caminho do pet em `PONTEIROS.md`; só falta ligar o offset `+0xFCC` e provar ao vivo.

### 2.8 Fada (a classe Fairy que cura) e revive

- **No bot "Fada" = classe Fairy** (`PONTEIROS.md`: Fairy(2) cura o time); **não** é o "pet pequeno" (esse é `small pet`, 2.7). Cobertura da RE para o papel de curandeira:
  - **Leitura do time:** `uiTeamGetMemberInfo(i)` `0x98A730` (HP, MP, flags, nível, classe), `uiTeamGetMemberPetInfo` `0x9896D0`, `uiWorldMap_GetSelfTeamOtherPlayerInfo` `0x9CB8A0` (posições sem estar perto), evento S2C `s2c_team_update_one_member(m)` / `update_some_member(m)`.
  - **Ódio da cura (OBSERVADO na SÍNTESE):** curar soma `AddUltraHate`; o servidor aplica.
  - **Reviver aliado (handshake):** `user_accept_revive` (C2S ordinal 8, sem args; emissores `780730`, `98F9B0`); `sev_user_revive_request(s)` (S2C, o `s` é o nome de quem revive) -> o cliente responde `cev_user_revive_response(b)` por **`7F81C0`**; variante sela `sev_user_maan_revive_request(s)` -> `cev_user_maan_revive_response(b)` (`7F8180`, aceita sempre). `uiUserReviveWithMaAn` `0x98FC50`.
  - **Mensagem de dano:** `0x18 s2c_dmglist` (canal B, handler `7FA730`, registro `7FB0F0`) é a lista de dano/cura por golpe (INFERIDO pelo nome; formato não decompilado).
- UTILIDADE PARA O BOT: o pedido de reviver chega por um evento com o **nome do curandeiro**; o bot pode saber qual Fairy está ressuscitando quem sem imagem (precisa achar o ouvinte do evento em memória; DESCONHECIDO). O reviver da Fairy em batalha (REGRAS 246) usa o preparo `f_0040` do skill (RODADA4).

### 2.9 Pesca

- **Classes:** `CGSFishing` `0xEAD58C`, `CGSFishingClt` `0xED9F94` (17 virtuais), `CFishingAction` `0xEBBCBC`, `CActionFishing` `0xE8A2DC` (ação tipo `0x11`).
- **C2S (OBSERVADO):** `cev_begin_fishing(dd)` (obj `0x11422A0`; emitido por `9E6BC0` com `A71BA0(0, obj, 100, p1, 100, p2)`, e por `9E6D10`, `9E71A0`), `cev_get_fish(d)` `9E6C00`, `cev_fishing_rod_used(d)` `9E71A0`, `cev_item_fishinghook_used(cccccc)` (item de anzol, `962180`); **S2C:** `sev_fishing_success(w)`; canal B `0x33 s2c_cre_fishing_exp_change` (`809AA0`).
- **Lua:** `uiFishingGetCurDayCnt` `0x94A900` (pescas de hoje), `uiFishingGetOneDayMaxCnt` `0x94A920`, `uiFishingGetLevData` `0x94A930`, `uiFishingUseFishBait(int)` `0x94A9C0` (**só grava** `[thunk_735D30()+0x144] = id da isca`, retorna 0; **local**, não envia), `uiFishingTakeOutFishBait` `0x94A9E0`; `CExpr_FishingGetCurDayCnt`. Chaves do usuário: `fishexp`, `fishingcnt`; limite diário por **configuração do servidor** `OneDayMaxFishingCnt` (`736970`); a REGRAS-DO-JOGO diz 99/dia, 15 s por lance (`fishing.lua`).
- UTILIDADE PARA O BOT: o contador do dia está no Lua (`uiFishingGetCurDayCnt` vs `GetOneDayMaxCnt`); a isca é uma escolha local lida depois pelo `cev_begin_fishing`. Pesca não está no escopo do boss-rush; só registra o mecanismo.

### 2.10 Mapa-múndi, teleporte (estações), auto-walk

- **Classes:** `CAutoWalk` `0xEBF288` (4 virtuais), `CTrafficManager` `0xE9E668`, `CTrafficManager_Clt` `0xEB00B0` (13), tabelas `CGameResTableTrafficLine` `0xE9E6F4`, `CGameResTableTrafficStation` `0xE9E6C8`, `CGameResTableTrafficAutoWalk` `0xEBF318`; UI `CUiMap` `0xEB7788`, `CUiMinimapHint`.
- **Tabelas (OBSERVADO, `dados/tabelas/csv/common/table`):** `traffic_station.csv` (230 estações: `ID, Name, cena, PosX, PosY`; 54 só na cena 1), `traffic_line.csv` (270 linhas: `from, to, need_party, min_lev, max_lev, fare, need_exp (condição), exec_exp`; 55 com condição: `CanEnterCity(n)=1`, `CheckTaskFinished(id)=1`, `IsAttackState=0`, `UserPkState<2`, `IsSameFactionInDungeon`; tarifas mais comuns 1 (47), 500 (46), 3000 (23)). **`traffic_autowalk.csv` não está no `data.evp`** (`csv_loaders.tsv`): a rota nova (`UseNewAutoWalk`) não tem tabela; o cliente anda por A* no mapa de bloqueio e por estações.
- **Linhas dentro de caves (OBSERVADO):** cena 8 (BC) tem 2 linhas "神秘墓穴入口 <-> 神秘墓穴出口" (entrada e saída do Mystic Tomb; nível 45; tarifa 50) e a cena 18 (CWC) tem 14 linhas entre os guardiões elementais e "混沌之影"/"人间地狱" (nível 66; tarifa 25).
- **Auto-walk (OBSERVADO, `auto_walk.cpp`):** `Event_UserAutoWalk` `85A200` (entrada: cena/x/y), `_FindNearestStation` `853E40`, `_GetScenePath` `859D70`, `EvaluateStepCost` `854180`, `_WalkToTheNearestStation` `854360`, `_GetAutoWalkPrice` `8546F0` (soma `[linha+0x18]` = tarifa de cada trecho entre estações), `OnLClickOk_AutoWalk` `854C00` (confirma o preço: `msg_auto_walk3/4`), `_ChangeScene` `85A7C0` (**GHTTP `traffic:Station?from=%d&to=%d`**, estado `[auto+0x14]=2`), `Tick` `85ADA0` (estado `[auto+0x14]`: 0 ocioso, 1 andando até a estação mais próxima `[auto+0x3C]` com chegada < 60 após escala 20, 2 aguardando troca de cena), `_WalkToThePosInSelfScene` `8532C0` (**A* em grade de 0x101x0x101 sobre o mapa de bloqueio** `pBlockMap`/`g_mapPathNodeMgr`, e depois emite `user_auto_walk(iff)` objeto `0x105D248`; **única função que o emite**).
- **Lua:** `uiWorldMap_AutoWalk(cena, x, y)` `0x9C3320` (OBSERVADO: multiplica x e y por **20,0** e chama `9F6AA0(...)->vtable+0x5C` + `A00ED0(&0x116FEA8, ...)`: dispara o evento local `UserAutoWalk`), `uiWorldMap_ContinentCanAutoWalkById`, `GetAllZoneInfo`, `GetSelfCurSceneInfo`; hlink `task:locate?px=&py=&hint=&mapid=` (rastreio) -> `uiTaskActiveLocate` `0x97FDD0` (`msg_auto_walk_hint`).
- **Canal B:** `0x0B/0x15 s2c_user_enter_scene/leave_scene`, `0x0C/0x0E grid_enter/leave`, `0x17 s2c_walk_block` (`803890`), `0x22 s2c_creature_set_position`.
- UTILIDADE PARA O BOT: (1) o custo exato de uma viagem (`_GetAutoWalkPrice`) é a soma das tarifas de `traffic_line.csv`; (2) o mapa de bloqueio do A* é o mesmo que o bot lê em `grade_andavel`; (3) **só `user_auto_walk` anda sozinho dentro da cena**; `user_move_to` é o clique; (4) as linhas de teleporte de BC e CWC existem e podem encurtar o trajeto (BC: entrada <-> saída do túmulo, 50 de ouro, nível 45) — **só depois de prova ao vivo** e sem violar "nunca para em waypoint"; (5) `traffic_autowalk.csv` ausente: não esperar essa rota.

### 2.11 Missão e rastreio

- **Classes:** `CGameSystemTask` `0xE9EE1C`, `CGameSystemTaskClt` `0xEC0DB4` (35 virtuais), `CUserTask` `0xE9EEAC`, `STaskInfo` `0xE8D4B0`, `CTaskEntry`; tabelas `task.dat`, `task_desc.csv`.
- **Rede, canal B (OBSERVADO, registro `886B60`):** S2C `0x51 s2c_task_update` (`885140`), `0x52 task_accept_task` (`882680`), `0x53 finish_task` (`8826D0`), `0x54 cancel_task` (`882720`), `0x55 update_one` (`8866D0`), `0x56 show_dialog` (`8851C0`), `0x57 update_consign` (`886750`). Evento A: `cev_task_rate_changed(ddi)` (`97EF89`, `uiTaskChangeTaskRate`).
- **C2S, canal B (OBSERVADO):** **aceitar** = `uiTaskAcceptTask(id, byte)` `0x97F810`: se `[ctx+0x144]` é 0 ou 3 confere NPC e distância (< 200); **senão pula a checagem** e emite `455200(sistema, 0x54)` + `u32 id` + `u32 [ctx+0x138]` (NPC do diálogo) + `u8 [ctx+0x144]` + `u8 param_2` por `74C160`. **Entregar** = `uiTaskFinishTask(id)` `0x97F960`: exige NPC do diálogo (`[ctx+0x138]`), distância < 200 e, se a quest tem recompensa a escolher, `[ctx+0x148] != -1` (senão `msg_task_warn_select`); emite `455200(sistema, 0x52)` + `u32 id` + `u32 [ctx+0x138]` + `u32 [ctx+0x148]` (índice da recompensa). `ctx = 47C610("task")` (string `0xE9D3BC`, nome INFERIDO). **Os ids C2S `0x54`/`0x52` são do canal B de saída; não coincidem em significado com os S2C homônimos**.
- **hlink:** `task:TryAccept?id=%d&npc=%d`, `task:TryFinish?id=&npc=`, `task:Doing?id=&npc=`, `task:locate?px=&py=&hint=&mapid=[&npcid=&taskid=]`; ícones `ic_task_can_accept/doing/can_finish`.
- **Expressões:** `AcceptTask`, `CanAcceptTask`, `CheckTaskDoing/Finished/CanFinish`, `GetTaskItemSpace`, `WeekTask`, `MonthTask`; recompensa `reward_fix`/`reward_fix_exp`.
- **Lua:** `uiTaskGetTaskList` `0x982B60`, `GetTaskInfo` `0x984A40`, `GetCanAcceptTaskInfo` `0x97F710`, `CanFinishTask` `0x97EB20`, `IsDoing/IsFinished`, `AddTraceTask/RemoveTraceTask`, `GetTraceTaskContent` `0x9809A0`, `SelectRewardItem` `0x97F1D0`.
- **Hipótese ligada ao registro do projeto:** `LUA-FUNCOES.md` diz que `uiTaskAcceptTask(2791)` só com o id derrubou a conexão. **INFERIDO (não provado):** com 1 argumento, `param_2` vem de pilha não inicializada (`undefined1 param_2` em `0097F810.c`) e `[ctx+0x144]` pode estar fora de {0,3} (sem diálogo aberto) — nesse caso a função **não checa NPC nem distância** e envia o pacote com `[ctx+0x138]=0`, que o servidor não aceita. Chamar com 2 argumentos e com o diálogo do NPC aberto reproduz o caminho que o próprio jogo usa.
- UTILIDADE PARA O BOT: os dois layouts de pacote (accept `u32,u32,u8,u8`; finish `u32,u32,u32`) e as constantes (200 de distância; `[ctx+0x138]` NPC, `[ctx+0x144]` modo, `[ctx+0x148]` recompensa) explicam o "derruba a conexão" e dão um teste de bancada: **chamar `uiTaskAcceptTask(id, 0)` com o diálogo aberto** em conta de teste com freio. O estado `[ctx+0x138]` é lido pelo bot? DESCONHECIDO; vale como contraprova de "diálogo aberto".

### 2.12 Chat

- **Classes:** `CGameSystemChatClt` `0xEB8294` (18 virtuais), `CGameSystemChatShared` `0xE913A4`, `CFriendChannel` `0xEB7FF4`, `IChatItem`, `CChatItem_Item` `0xE91390`, `CChatItem_UserName` `0xE91408` (sem teto, SÍNTESE).
- **Rede:** `c2s_chat(isS)` (obj `0x105FBA0`, emissor `0x93ED40`/`7C8880`), `c2s_chat_with_item(isSim)` (`0x105FBE8`); S2C `s2c_chat(ccdsS)`, `s2c_chat_with_item(ccdsSim)`, `s2c_system_chat(cS)`, `s2c_system_chat_with_item`, `s2c_system_chat_center(cS)`, `s2c_listen_chat(ccssS)`; comando `0x3FA s2c_bulletin` (aviso global).
- **`uiChatSendChatMessage(canal, destino, texto)` `0x93ED40` (OBSERVADO):** exige `pSysChatClt`, `IsValidChannel(canal)` e `pChannel != NULL` (logs `UiGlobal_ChatSendChatMessage`, linhas 0x30B, 0x323, 0x308) e emite `A71BD0` (sem item) ou `A71C30` (com item anexado).
- **Lua:** `uiChatGetLastChatMessage` `0x91E930`, `GetChannelInfo` `0x93C2E0`, `SetSendChannel`, `SetPrivateName`, `AddFilter`/`DelFilter`.
- UTILIDADE PARA O BOT: o canal de time já é usado (WBOT); o log do cliente para canal inválido é explícito (útil no `logs/`). Nada de novo exceto a assinatura `isS`: **canal, nome do destinatário e texto**.

### 2.13 Amigos e relações

- **Classes:** `CGameSystemFriendClt` `0xEC22F4` (17 virtuais), `Shared` `0xEC223C`; gate `47C610("friend")`. Pedido de amizade: `CGSRelationClt` (`OnRemindRequestFriend`). Tabela `relation.csv` (4 tipos de laço, até 8 etapas no último): `relation_zhiyou` (知友, teto 3000), `relation_zhiji` (知己, 13.100), `relation_zhiyin` (知音, 41.000), `relation_jiebai` (结拜, 356.700): limiares de **intimidade** com ids 3000..3017 (títulos/efeitos; INFERIDO).
- **S2C:** `s2c_friend_add_user(dd)`, `del_user`, `update_user(m)`, `update_all_user(m)`, `other_add_you(s)`; reminders `OnRemindRequestFriend`, `OnRemindOtherAddYou`; `CExpr_GetFriendsNum`; `cev_item_callfriend_use(cccs)`/`callfriend_response(sdffb)` e `sev_item_callfriend_request(sdff)` (item "chamar amigo": teleporta o aliado até você; `sdff` = nome + cena + x,y, INFERIDO).
- **C2S de adicionar amigo: DESCONHECIDO** (não existe `c2s_friend_*` nos 354 C2S; INFERIDO que vai por menu pop-up (`popmenu.csv`, 50 linhas) ou por comando de chat).
- UTILIDADE PARA O BOT: baixa. O "call friend" move uma conta até a outra (nome + coordenadas): **risco de deslocar conta de farm** (regra do projeto).

### 2.14 Guilda (e guerras)

- **Classes:** `CGsGuild` `0xEA5BE4` / `CGsGuildClt` `0xEC814C`, `CGuildBank` `0xEA71CC`, UI `CUiGuild*` (`0xEC8504..0xEC8B64`), guerra `CGSGuildWar/Clt` `0xEAB7FC/0xED93C4`, cidade `CGSWorldEvent` `0xEAA734`; gate `47C610("guild")`.
- **Eventos (OBSERVADO, 75 no total):** criação/destruição/convite/resposta/expulsar/sair/dados/boletim/título/oficial/família, território (`cev_guildterr_contribute(d)`, `sev_guildterr_*`), banco, ranking, guerra de guilda (`cev_declare_guild_war` ... `sev_send_guild_war_*`), cidade (`cev_accept_defend_city`, `cev_cancel_register_*`).
- **Tabelas:** `guild_building.csv` (7 prédios; 天元鼎 etc.; níveis, tempo e custo de upgrade), `guild_repute_set.csv`; `CExpr_Guild*` (Level, Official, Point, Contribute, TodayGuildContribute, Repute...). Chaves do usuário: `guild`, `gterr`, `gcontrib`, `lastGuildOp`.
- UTILIDADE PARA O BOT: nenhum uso atual; o bot não depende de guilda. Só catalogado.

### 2.15 Relógio, calendário, evento e recompensa diária

- **Classes:** `CGameSystemCalendar/Clt` `0xEACC6C/0xED982C` (31 virtuais), genéricas `ev_base::EvCalendar` `0xF17140`, `EvCalendarEvent` `0xF1703C`; tabela `calendar_event_type.csv` (15 tipos, só **textura**: `ic_day0xx`; sem descrição).
- **Rede:** S2C canal B `0x65 s2c_calendar_update_data` (`9DDFF0`, registro `9DE2E0`); eventos C2S `EV_C2S_CalendarEventCreate(iiiisssb)` `934EA0`, `DeleteEvent(d)` `935550`, `SyncToOther(ds)`, `SyncFromOther(sd)` `935300`; S2C `EV_S2C_CalendarEventCreate(si)`, `DeleteRep`, `SyncToOtherRep`, `SyncFromOther(ssssd)`, `DoDelete(sd)`.
- **Lua:** `uiCalendarGetCalendarInfo`, `GetEventIdList`, `GetEventInfo`, `GetScheduleData`, `CreateUserEvent`, `uiUserToggleCalendar`. O calendário é **agenda do jogador + agenda do servidor**; o servidor empurra a agenda por `0x65` (canal B, sistema calendário).
- **Relógio:** `0x3FE cmd_s2c_update_server_time` (u32; o cliente responde com o mesmo id) e global `0x117B2C8` (relógio de jogo em segundos, usado nos timers do pet, cadáver e anti-robô); `s2c_user_day_change` `0x34` (canal B, `8033E0`) = **virada do dia** (zera contadores `oneday*`).
- **Contadores por dia (OBSERVADO em `472FE0`):** chaves do usuário `onedayaccemailcnt`, `onedaycommmailcnt`, `onedaydelitemcnt`, `onedaybidcnt`, `onedayconsumefromnpc`, `onedayaccstucnt`, `fishingcnt`, `checkdaytime`; limites do servidor `OneDayMaxReceive/Release` (encomenda), `OneDayMaxFishingCnt`, `OneDayMaxDelItemCount`, `OneDayAcceptStudentMaxCnt`. Outras chaves úteis: `tired`/`tiredct`/`healthy` (anti-vício), `onlinetime`, `lastlevuptime`, `busid`, `dscore_pvp/pve`, `pvepoint`, `canrevivetime`, `dietime`.
- **Recompensa diária:** **não há sistema de check-in/online no exe** (sem strings `daily/signin/welfare/online reward`). O que existe é o **presente de novato** `NewPlayGift` (`Event_C2S_NewPlayGiftPickItem/PickBag`, `Event_S2C_NewPlayGiftStateSyncDataAll`, Lua `uiGiftPickBag/PickItem`, `uiGiftGetUserGiftStateInfo`), mas **`gift_item.csv` e `gift_bag.csv` estão ausentes do `data.evp`** (`csv_loaders.tsv`): INFERIDO desligado neste servidor.
- UTILIDADE PARA O BOT: a virada do dia chega como mensagem (`0x34`), o que permite zerar contadores do bot (quests por dia: Hollow 3x, LW 1x, SS 1x) **no mesmo instante do servidor** em vez de por relógio local; DESCONHECIDO o fuso. `canrevivetime`/`dietime` são chaves de dado do usuário sobre morte.

### 2.16 Outros sistemas catalogados (sem prioridade para o bot)

- **Barraca (`stall`):** `CGSStall/Clt` `0xEA838C/0xEC9B0C`, UI `0xEC9C24`; eventos `cev_open_stall` `8FE9D0`, `close_stall`, `clear_stall`, `add/del_stall_item(dd/d)` `8FEF00/8FF9F0`, `view_other_stall(d)`, `buy_stall_item(ddi)` `8FFB90`, `sev_refresh_stall(dm)`, `stall_trade_history`; `s2c_stall_state_changed` `0x1E`, `stall_slogan_changed` `0x1F`; Lua `uiStall*` (28 funções). `8FFB90` (comprar, `cev_buy_stall_item`) sai sem enviar (mostra aviso) se um campo-byte `+0xE94` do objeto achado por `47D380` for 0 (significado DESCONHECIDO).
- **Leilão:** `CGameSystemAuction/_Clt` `0xEC28FC/0xEC299C`; canal B `0x12D s2c_update_auc`, `0x12E browse`, `0x12F browse_one`; Lua `uiAuction*` (27); **correio:** `CGameSystemMail/_Clt`, canal B `0x579 mail_update`, `0x57A mail_update_one`; **encomenda (consign):** `CGSConsign/Clt`, `cev_release/cancel/view/receive/finish_consign`.
- **Escola (mestre/aluno):** `CGSSchool/Clt` `0xEA7A94/0xEC8F94`; **duelo/PK:** `CGsMurder/Clt` `0xEA86FC/0xEC9D9C`, `cev_duel_invite(d)`; **ranking:** 18 eventos `cev_get_*_rank*`; **anti-robô:** ver `rede3.md` §4.
- UTILIDADE PARA O BOT: nenhuma direta; o risco é o bot cair em estado de **barraca ou trade preso** se um aviso de convite aparecer (item 1.5).

## 3. Resumo das UTILIDADES, em ordem de valor

1. **Montado x skill** (`skill.dat[IsRide]`, 263 skills; `[user+0x8B4]`): troca regra de texto por tabela; prova: ler o campo em 3 skills de ataque e 3 de sela e conferir com o Lua em conta montada.
2. **Happy do pet** (`pet+0xFCC`; -1 a cada 600, 0 em ~16 h 40 min; `CanFeed==5` = cheio): prova: ler o byte em cliente com pet e comparar com `uiPet_GetMyCurrentCombatPetPetDataInfo.EnjoyRate`.
3. **Aceitar/entregar quest**: layouts de pacote e distância 200; teste de bancada com 2 argumentos e diálogo aberto (conta de teste, com freio).
4. **Teleporte e auto-walk**: tarifas por `traffic_line.csv`, condições por expressão; linhas internas de BC (50 de ouro) e CWC (25).
5. **Banco**: `uiBank_ChangeBankMoney` valida local; saldo `[[user+0x1088]+0xDC]`.
6. **Venda/compra em lote por NPC**: evento único `dm`; lista vazia silenciosa.
7. **Revive**: handshake com o nome de quem revive; `uiUserReviveWithMaAn` aceita sempre.
8. **Virada do dia** `0x34` e relógio `0x117B2C8`.

## 4. Pendências (todas ao vivo, ou com endereço)

| pendência | endereço / arquivo |
|---|---|
| Mapa "byte de sistema -> sistema" do canal B | `4551D0 -> 576740`; `574D60` (7 chamadas); `FUN_007586E0` (sistema atual) |
| Ids de fio reais dos eventos de time, troca, banco, loja | `rede2_ids_vivo.py` (elevado) |
| Offset do dinheiro do jogador (`444D00`) e do ponteiro do pet atual | `0x444D00`, `0x65F410` |
| `ctx = 47C610("task")`: confirmar nome e o layout `+0x138/+0x144/+0x148` | `0x97F810`, `0x97F960`, string `0xE9D3BC` |
| Tipo de item `0x46` = comida de pet? (e `0x5E/0x82/0xDC/0xEA/0x6A/0x6B` em `962180`) | `0x962180`, `item.csv m_SubType` |
| Ouvinte do `sev_user_revive_request` e fila de lembretes (`OnRemind*`) | `7F81C0`, RTTI `CStorageCallBack` |
| Sistema de reparo e valor atual de durabilidade | DESCONHECIDO (ausente nas strings) |
| `cev_misc_ask/answer` (`9B1E40`, canal A) | ordinais 345/346 |
| Quem faz `CExpr_Party*` | `0x61A..` não lido |
| Estações `bus_station.csv` vazias: confirmar se o ônibus está ligado | `547DC0`, `bus_*.csv` |

Temporários: apaguei o log do Ghidra da 1ª tentativa e os scripts auxiliares do scratchpad; os `scripts/sistemas_*` ficam como ferramenta.
