# Frente LUA: a integração Lua do client.exe (ver.6403)

Data: 21/12/2026. Tudo por desmontagem estática (capstone) de `bin/client.exe`.
Nada foi lido da memória viva. Ghidra não foi usado.
Marcas: **[OBS]** = visto na desmontagem/bytes; **[INF]** = deduzido.

Arquivos gerados em `dados/` (scripts em `scripts/lua_*.py`):

| arquivo | conteúdo |
|---|---|
| `lua_nomes.tsv` | 1.045 nomes `ui[A-Z]*` achados no .rdata + onde são referenciados |
| `lua_tabela.tsv` | nome, endereço da referência, impl (função C++ do jogo), trampolim |
| `lua_assinaturas.tsv` | nome, impl, trampolim, tipo (T/D/RAW), assinatura decodificada |
| `lua_lista.tsv` | assinatura decodificada cruzada com a ficha de `docs/LUA-FUNCOES.md` (args documentados, texto, prova) |
| `lua_metodos_todos.tsv`, `lua_metodos_blocos.txt` | métodos das classes de widget/objeto (`SetText`, `getVisible`...) |
| `lua_api_thunks.txt`, `lua_wrappers.txt` | tabela de thunks da API do Lua e dos 173 trampolins |
| `lua_arquivos_strings.txt` | os .lua que o exe carrega |

## 1. Versão e bibliotecas padrão

- **[OBS]** String `$Lua: Lua 5.0 Copyright (C) 1994-2003 Tecgraf, PUC-Rio` em `0xF2B9F0`. É Lua 5.0 estático, compilado dentro do exe (thunks de API em `0xBB77C0..0xBB7C50`, núcleo em `0xBB9E00..0xBBBF00`, 16 bytes por thunk).
- **[OBS]** Tabelas `luaL_reg` {nome, cfunction} das bibliotecas padrão, achadas varrendo pares (ptr-string, ptr-código):
  - base `0xF2C5F8`: error getmetatable setmetatable getfenv setfenv next ipairs pairs print tonumber tostring type assert unpack rawequal rawget rawset pcall xpcall collectgarbage gcinfo loadfile dofile loadstring **require (BC22A0)** **include (BC24B0)** (include não existe no Lua 5.0 puro; é do jogo).
  - math `0xF2BBB0` (abs sin cos ... mod pow deg rad random randomseed), string `0xF2BED0` (len sub lower upper char rep byte format dump find gfind gsub), table `0xF2BDF8` (concat foreach foreachi getn setn sort insert remove), io `0xF2C210` (**input output lines close flush open popen read tmpfile type write**), os `0xF2C2D0` (clock date difftime **execute exit** getenv remove rename setlocale time tmpname), coroutine `0xF2C6D0`.
  - Não há `debug`. Confere com o que `docs/LUA-DO-CLIENTE.md` mediu ao vivo (`io.open` existe, `debug` não).
- **[OBS]** `require`/`include` usam o caminho `?;?.lua` (`0xF2C8DC`).
- **[OBS]** Scripts de config que o exe carrega por nome (strings `config/*.lua`, com mensagem "Can not load the common/local X.lua script"): attr, chat, item, battle, misc, guild, school, anti_robot, stall, murder, insult, dungeon, god, title, concentrate, run, guildwar, pve, consign, fishing, relation, citywar, peach, floorectype, global, skill, camera; mais `script/stage/{login,create_role,*_create_role}.lua`, `script/help/help.lua`, `ai/*.lua`, `table/npc.lua`, `userhelp/main.lua`. Há versão "common" e "local" de cada (duas camadas). Ficam dentro do `data.evp`, não no exe. São a fonte das fórmulas/regras de cada sistema (frente das tabelas/CExpr deve abri-los).

## 2. Como as funções `ui*` são registradas  [OBS]

Cada registro é uma sequência fixa (exemplo em `0x92B1E4`, `uiAreaGetNearNpcList`):

```
lua_pushstring(L, "uiNome")             ; 0xBB77D0 (thunk de pushstring)
p = lua_newuserdata(L, 4)               ; 0xBB79F0
*p = <impl>                             ; mov [eax], impl   (função do jogo)
lua_pushcclosure(L, <trampolim>, 1)     ; 0xBB7A00, com 1 upvalue (o userdata)
lua_settable(L, LUA_GLOBALSINDEX)       ; 0xBB7980, índice 0xFFFFD8EF
```

`L` vem de `[this+0x94]`. As funções `ui*` ficam espalhadas em ~dezenas de funções de registro entre `0x92A000` e `0x9A6000`.

Ao chamar do Lua, o trampolim (cfunction) faz `touserdata(L, upvalue1)` (`0xFFFFD8EE`), pega o ponteiro da impl e chama:
- **RAW** (trampolim `0x6ECD40`, 151 funções): `impl(L)` direto, devolve a contagem de retornos. A própria impl lê com `lua_to*` e empurra com `lua_push*`.
- **D** (trampolins sem helper: `0x6ED0C0` bool, `0x66F930` int, `0x8FD1A0` void, etc.): `impl()` sem argumentos; o trampolim empurra o retorno pelo tipo (bool/int/double/string/void).
- **T** (templates, 685 funções, 173 trampolins distintos no total): o trampolim chama um helper por assinatura (`0x5F0A50`, `0x676D70`, `0x95EF50`...), que converte cada argumento do Lua para um **variant** e o extrai tipado (int/float/double/bool/str/ptr), chama `impl(args)` e empurra o retorno.

Resultado: **1.044 funções registradas** (a 1.045ª, `uiGlobal_ItemSetSuitJuju`, é só nome numa mensagem de log `0x9FC0B0`, não é função Lua). `lua_assinaturas.tsv` cobre as 1.044.

### 2.1 O variant e as regras de argumento  [OBS]

`0xBB8C00` converte o valor da pilha Lua num variant de 0x3C bytes: double em +0, bool em +8, std::string em +0x10, tabela em +0x28, ponteiro em +0x34, **tag em +0x38** (0 nil, 1 número, 2 bool, 3 string, 4 tabela, 5 ponteiro/userdata). Extratores (todos retornam o valor padrão sem erro se a tag não bate):

| VA | tipo C++ |
|---|---|
| `BB8D10`, `BB8D90` | int (truncado) |
| `BB8D30`, `BB8D50`, `BB8D70` | u8, i16, u32 |
| `BB8DD0`, `BB8DF0` | float, double |
| `BB8E10` | bool (tag 2) |
| `BB8E30` | ponteiro (tag 5) |
| `BB8FA0/8FD0/9000/9030` | const char* (tag 3) |
| `BB9090` | std::string por cópia (tag 3) |

Consequências, todas **[OBS]** no código dos helpers `676D70` e `95EF50`:

1. **Os argumentos são lidos relativos ao TOPO da pilha.** Em função de N parâmetros, o parâmetro k é lido do índice `k - N` (loop `lea ecx,[esi-2]` em `95EF50`, `push -1` em `676D70`). Argumento a MAIS (os da esquerda) é ignorado. Argumento a MENOS desloca os que existem para os parâmetros do FIM, e os do início ficam em 0.
2. As variáveis de saída são zeradas antes (`xor esi,esi; mov [esp+14],esi; mov [esp+18],esi`), então argumento ausente ou de tipo errado vira **0**, sem erro Lua. (Para `str`, o valor inicial do ponteiro não foi verificado em todos os helpers: **[INF]** que fique nulo.)
3. **[INF]** Isso explica o que `docs/LUA-DO-CLIENTE.md` registra como "`uiTaskAcceptTask(2791)` só com o id derrubou a conexão": a assinatura é `(int,int)->bool`, então `uiTaskAcceptTask(2791)` vira `(0, 2791)`. Não testado ao vivo, mas é coerente.

### 2.2 Validação da decodificação (contra o que o bot já mediu)

Assinatura que eu extraí x o que `docs/LUA-FUNCOES.md` tem como `medido`/WBOT:
`uiTaskActiveLocate (int,int,int,str)` x "(cena, x, y, hint)"; `uiHotkeySetHotkeyCode (str,int,int,bool,bool,bool)` x "(evento, i, code, shift, ctrl, alt)"; `uiHotkeyGetHotkeyCodeInfo (str,int)` x "(evento, i)"; `uiItemGetItemInfoByCoord (int,int,int)` x "(bolsa, linha, coluna)"; `uiTaskGetCanAcceptTaskInfo (int,int,bool)` x "(0, EV_LIST_TASK_ALL, false)"; `uiSkill_ReleaseSkill (int,var,int)` x "(idx,0,1)"; `uiTeamInviteByName (str)->bool`; `uiGetBagItemInfoByTableIndex (int)` retornando 2 valores x "n, objectId"; `uiAreaGetNearNpcInfo (int)` empurrando 7 valores (u32,4 int,2 bool) x "id,nome,x,y,continente,true,1,false". Nenhuma divergência nas ~10 conferidas. Limites: `var` = tipo variante qualquer (extrator `BB9B60`); "RAW:" lista as chamadas de API que a impl faz, não a assinatura (precisa da frente Ghidra); o tipo de retorno de impls que empurram sozinhas (`impl(L,..)`) é a contagem de pushes vista na impl e nos callees próximos (pode estar incompleta).

## 3. Cruzamento com os docs do bot

- Os 1.044 nomes têm ficha em `docs/LUA-FUNCOES.md`, mas **881 fichas têm o argumento como "?"**. `dados/lua_lista.tsv` traz a assinatura para as 881 (coluna 3). É a maior contribuição desta frente: dá para preencher a coluna "argumentos" e "retorno" sem testar a função.
- 22 nomes com ficha ou citados em scripts **não existem neste exe** (nem como string): `uiWar_*` (14: AllowGuildJoinDefendGuilds, CancelJoinInAttackGuilds, CancelJoinInDefendGuilds, CheckIsCityGuildByGuildName, CheckSelfGuildIsCityGuild, CheckSelfIsGuildLeader, GetAttackGuildNameList, GetDefendGuildNameList, GetRequestGuildNameList, GetWarAttackerFlag, GetWarUpdateInfo, JoinInAttackGuilds, JoinInDefendGuilds), `uiActiveRidePairFriend`, `uiAddRidePairFriend`, `uiGetRidePairFriendInfo`, `uiRefreshRidePairFriend_Req`, `uiRemoveRidePairFriend`, `uiGetPetDataIdByCurrentSelect`, `uiShortcutActive`, `uiDragIn`, `uiDragNull`, `uiEditorAttrSetAttributeEx`, `uiRoot`. Em ver.6403 chamar isso é erro Lua ("attempt to call a nil value"), não cliente caído. As fichas devem ser marcadas "não existe na 6403" (são de scripts de outra versão em `TalismanOnline-scripts`).
- `uiSendTestEvent` está no exe em `0xF2EDC4` mas fora da tabela `ui[A-Z]` (nome tratado à parte); `uiChatAddFilter` e `uiSkill_NormalAttack` são registradas normalmente.

## 4. Métodos de objeto (classes `lua_class_interface` / widgets)  [OBS]

Além das `ui*`, os widgets e alguns objetos têm métodos registrados por `0xBF08D0..0xBF0F50` (par `push impl; push "nome"; push L; call`). 23 blocos em `lua_metodos_blocos.txt`:

- **Base de todo widget (85 métodos)**: RegisterScriptEventNotify Disable Enable Show Hide ShowDirect HideDirect ShowModal Refresh Close SetFocus ... `getParent` `getEnable` **`getVisible`** isFadingIn/Out ... MoveTo/SetSize/SetTransparency ... IsHovered IsFocus IsCaptured IsDraged IsKeyInput MockOnLClick SetFlicker* HintAutoPosition... (é o `frmItemEx:getVisible()` que o bot já usa).
- **Classes derivadas** (cada uma re-registra a base e acrescenta): botão (SetNormalImage..., SetDefCDTime SetCDText ClearCurCDTime AddMaskValue LockMaskValue = a máscara de recarga do ícone), editbox/rich (InsertRichText SetRichTextFile AppendText SetMaxNumber...), listbox/lista de colunas (getSelectLine getLineItemText getLineCount InsertLine...), combobox (AddItem SelectItem getSelectItemIndex), árvore (Expand Shrink getSelectItem...), scrollbar, barra de progresso (getValue getMax SetValue), model view 3D (SetModel PlayPose LoadSkin ReplaceSkin SetCamera*...), hint (SetRichTextEx...), imagem/texto (GetRect SetColor...), menu (AddMenuItem getMenuText).
- **Objeto de criatura** (`0x4513B7`): `GetObjectId IsUser IsUserPet IsNpc IsDead IsSit IsRide AddAttrKeyFrame HaveAttrKeyFrame DelAttrKeyFrame`. **[INF]** é o objeto devolvido por `uiUserGetSelfPtr()` (`0x98C960`, "()->nil" nas minhas contas) e pelas funções `*Ptr*`; nenhuma tela citou, não testado.
- **GURL** (`0x922A48`): `GetProtocol GetAddress GetValueCount GetName GetValue` (parser dos links `task:locate`...).
- **Bloco `0x9E44EF`**: `Register Find Open Close IsOpen IsSystemClosed SetActive Sleep` (**[INF]** gerenciador de janelas/UI; "Sleep" e "IsSystemClosed" não aparecem em nenhum doc).

200 dos nomes de método não são citados em nenhum doc do bot (lista em `lua_metodos_blocos.txt`).

## 5. Funções registradas de interesse para o bot (assinaturas novas)

Fonte: `lua_lista.tsv`. Todas **[OBS]** na assinatura; o significado dos campos é **[INF]** pelo nome e pelos strings que a impl empurra, e só vale depois de medir ao vivo (regra do bot).

| função | assinatura | observação |
|---|---|---|
| `uiRollItem_RollItem` | `(bool,int,int)` | rolar o dado de um item; hoje o bot aperta o botão `bRoll` (`bot/pick_mode.rolar_os_dados`) e o `OnHide` da janela é quem chama isto |
| `uiRollItem_GetRollItemTimeLimit` | `(int,int)` -> `double,int,u32` | tempo restante do roll, mesmos 2 ids de `uiRollItem_GetItemInfo(npcOid, dropId)` |
| `uiNpcGetSpcNpcSurviveInfo` | `()` -> lista de tabelas `{ID, Name, Level, Status, Desc, Detail, Type}` | **[OBS]** as 7 chaves são strings empurradas em `0x96ED8D..0x96EF60`; usada por `frm_boss_ex.lua`. `uiNpcRequestRefreshSpcNpc()` pede atualização ao servidor |
| `uiPevGetBossInfo` | `(int)` -> `str,int` | chefe de PvE (`frm_argescale_pve.lua`) |
| `uiUserHelpFindNpcCountByTableId` | `(int)` -> `u32` | quantos NPCs daquele TableId na cena |
| `uiUserHelpGetDistanceByClassId` | `(int)` -> `int` | distância até o NPC do tipo (unidade não medida) |
| `uiItemGetCDInfoByObjectId` | `(int)` -> `u32,u32` | recarga de um item da bolsa (poção) |
| `uiItemGetPublicCDInfo` | `()` -> `u32,u32` | recarga pública dos itens |
| `uiSkill_GetMySkillMaskValueInfo` | `(int)` -> `int,int` | irmã da `GetMySkillMaskValue` (que o bot já mediu) |
| `uiMailGetList` / `GetMail(int)` / `GetItem(int)` / `GetMoney(int)` / `DeleteMail(int)` / `SetReaded(int)` / `SendMail(str,str,str,int,int)->bool` / `CanSendItem(int)` | | correio inteiro por comando |
| `uiWorldMap_AutoWalk (int,int,int)`, `uiTaskActiveLocate (int,int,int,str)` | | já usadas pelo bot; confirmam a assinatura |
| `uiUserGetDeadPunish` | `()` -> `u32,u32,u32` | o bot só anotou (340000/31595/0) |
| `uiGetServerTime`, `uiGetNowSecond`, `uiGetNowMSecond` | `()` -> `double` | relógio do servidor/cliente |
| `uiIsKeyPressed (str)->bool`, `uiGetKeyCode (str)->int`, `uiGetMousePosition ()->int,int` | | |

## 6. Em aberto

- `RAW:` (151 funções) só têm a lista de chamadas de API da impl; o tipo exato do que devolvem precisa de decompilação (VAs em `pedir_ghidra`).
- Qual classe C++ é cada um dos 23 blocos de métodos (a ordem de registro sugere botão, scrollbar, listbox, etc.; não confirmei pelos RTTI).
- Efeito do argumento ausente ('shift') só foi lido no código; nenhuma chamada foi feita.
- `io.popen` e `os.execute` existem no Lua do jogo; não são úteis ao bot e não devem ser usados.
