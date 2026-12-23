# O Lua da interface do cliente: o que dá para comandar e ler pelo ClientGate

**O que é.** A interface do Talisman Online é escrita em Lua 5.0, e o
`ClientGate` roda Lua nesse estado (`gate.run_lua`, `gate.lua_value`). Este
arquivo é o inventário do que a ENGINE expõe ao Lua: as funções `ui*`. Cada uma
é uma forma de comandar o jogo ou de ler um dado dele sem tela, sem clique e
sem imagem. Levantado ao vivo em 14/11/2026 (conta conta02).

**Números.** 10.172 funções globais no total; 1.045 são da engine (`ui[A-Z]...`).
O resto são as telas do jogo (`layWorld_frm..._On...`), que também podem ser
chamadas (é o que o `ClickButton` do FaustoBot faz).

**Fatos medidos do ambiente Lua.**
- `_VERSION` = "Lua 5.0" (não tem `#tabela`: usa `table.getn`; não tem `debug`).
- `io.open` EXISTE e escreve em disco: um trecho Lua despeja qualquer volume de
  dado num arquivo, sem o limite de 254 caracteres do `lua_value`. É assim que
  a sonda lê tabelas inteiras (passo `despejo`).
- `os` existe.

**Como levantar a assinatura de uma função.** Sonda `comando` com um passo
`["despejo", "uiFuncao(args)"]`: devolve todos os retornos, tabelas inclusive.
Função chamada com argumento errado só gera erro de Lua (o `pcall` do stub
segura); mesmo assim, função que AGE (vender, soltar item, sair do time) só se
testa em conta de teste.

**Regra de manutenção.** Função usada pelo bot entra na tabela "Retornos já
medidos" com o retorno real, no mesmo passo. Para regerar a lista: o trecho Lua
está em `docs/decisoes/client-gate-analisar.md`, seção do Lua.

## Retornos já medidos (14/11/2026, sonda `comando`, passo `despejo`)

| chamada | retorno medido | serve para |
|---|---|---|
| `uiTeamHaveTeam()` | `false` (boolean) | estou em time? |
| `uiTeamIsCaptain()` | `false` (boolean) | sou o líder? |
| `uiHotkeyGetHotkeyGroupList()` + `uiHotkeyGetHotkeyInfo(acao)` + `uiHotkeyGetHotkeyCodeInfo(acao, i)` | grupos (`$msg_shortcut1`...) e, por grupo, as AÇÕES como texto (`SitOrStand()`, `ToggleItem()`, `MainShortcut(1)`, `Shortcut(16,24)`, `OnlyShowNpc()`); a descrição (`$msg_shortcut71`); e para i = 0, 1 o código virtual do Windows e shift, ctrl, alt (`ToggleItem()` = 73, `MainShortcutS(1)` = 49 + alt). 101 ações na conta13 (12/12/2026, assinaturas do WBOT `60_integra.lua`) | o Keys Setting do jogo contra as teclas do bot (`core/teclas_do_jogo`, só avisa) |
| `uiUserIsDead()` | `false` | morte, sem ler tela |
| `uiUserIsRide()` | `true` | montado? |
| `uiUserGetTargetInfo()` | `id, nome, nome, é_npc?, nível, ?, ?, userdata, hp, hp_max, {..}, mp, mp_max, {}, 0` (alvo "Mutual Quest Woman": `1053728 ... 70 ... 100 | 100`) | alvo atual |
| `uiUserGetTargetDistance()` | `310.16` (número; unidade BRUTA, ÷ 20 = unidade da posição: 12/12/2026, conta11 e conta09 148,9/20 = 7,44 contra 7,28 pela posição inteira da memória; a 3ª conta deu 10,5 × 7,3, leituras em chamadas separadas com o alvo andando) | distância ao alvo |
| `uiAreaGetCurrentAreaInfo()` | `"Black Wind Camp Dungeon"` | nome da sub-área, o mesmo texto da memória, mas NUNCA preso (07/12/2026: 1.800 de 1.800 certas contra 925 da memória). USADO por `core/lugar_pelo_jogo` |
| `uiAreaGetNearNpcList()` | `"Outside Black Wind Camp", {96, 98, 99, 103, 107, 113, 394, 414, 1007}` | arredores (ids de tabela dos NPCs da área) |
| `uiAreaGetNearNpcInfo(idDeTabela)` | `id, nome, x, y` (o `id` é o MESMO id de tabela, não o id do objeto). 12/12/2026, conta13 em Stone City: 47 NPCs da ZONA INTEIRA (`102 Rich Man 153,-493`, `2062 Transport Fay 178,-518`, `7313 Courage Herald 229,-510`...). Onde a memória também vê (~15 m), a posição bate: Old Attendant 277,-501, Ascetic Fuhu 274,-529, Panda 287,-501, Shopman 282,-504, Warehouse Man 269,-498. Não traz NPC sem nome de tabela (o `Teleport Stele` da memória não aparece) | onde fica o NPC de um tipo, sem coordenada gravada (para cave nova; ainda sem uso no bot) |
| `uiWorldMap_GetSelfCurSceneInfo()` | `1, -342, -288, -0.1225` (cena, x, y, direção) | posição e direção. A CENA é o id da cave lá dentro (3 HH, 8 BC; o mesmo de `cave_ids`) e o mapa fora (1, 17, 56); troca no instante do teleporte. `uiWorldMap_GetCurrentZoneInfo()` volta VAZIO dentro de cave (07/12/2026) |
| `uiWorldMap_GetCurrentZoneInfo()` | `{Id=2, Name="Black Wind Camp", AreaLeft=-819, AreaTop=-802, AreaRight=-11, AreaBottom=-208, ContinentId=1, BackGroundImg="map_ciyunsi"}` | zona e os limites dela |
| `uiUserGetSceneResID()` | `1` | id da cena |
| `uiGetglobal("layWorld.frmItemEx"):getVisible()` | `true`/`false` | janela aberta? (qualquer `frm*`) |

Medidos em 15/11/2026 (sonda `comando`, conta10 em Cloud Island, no spot do APP):

| chamada | retorno medido | serve para |
|---|---|---|
| `uiUserCanRevive()` | `false` (vivo); `true` morta (conta02, 10/12/2026) | posso reviver? |
| `uiUserRevive()` | sem argumento, `true` — é o que o "Ok" comum da caixa de morte chama (escuta na conta02 morta, 10/12/2026: `uiUserIsDead()` `true`, `uiGetAutoReviveTimeLeft()` 238, `uiUserGetDeadPunish()` 340000/31595/0) | o "Ok" comum pelo jogo: `core/reviver_pelo_jogo.reviver` (APP, `REVIVER_PELO_JOGO`); Saddle e Jackstraw continuam no clique |
| `uiTeamHaveTeam()` | `true` (no time do APP) | estou em time? (bateu com o painel) |
| `uiWorldMap_GetCurrentZoneInfo()` | `{Id=45, Name="Cloud Island", ContinentId=17, AreaLeft=-1051, AreaRight=82, AreaTop=471, AreaBottom=1601, ...}` | o `ContinentId` que o AutoWalk pede |
| `uiWorldMap_AutoWalk(continente, x, y)` | sem retorno; o personagem ANDA pelo caminho do próprio jogo | caminhar sem minimapa nem clique |
| `uiTaskActiveLocate(cena, x, y, hint)` | sem retorno; ANDA pelo auto path dos nós do mapa (07/12/2026, xAther: 20 u em ~2 s, parou a 1 u, ida e volta; `hint` aceitou texto qualquer) | reserva para travas de obstáculo. NÃO resolve o "Navegação travada em (187,-405)" da BC: aquilo é o 1º clique logo depois do teleporte do Altar Stone (65 de 453 chegadas em 3 dias), que o destravar já resolve em ~1,3 s |

**`uiWorldMap_AutoWalk`.** Assinatura tirada de `ui/frm_worldmap_ex.lua` (a tela
do mapa chama `uiWorldMap_AutoWalk(UI_WorldMap_CurShowMapContinentId,
math.floor(PosX), math.floor(PosY))`). Medido: do spot (-78,1094) ao ponto de
renascer (-145,1014), 104 u em linha reta, em ~26 s, e de volta em ~26 s,
~7 u/s pelo caminho do jogo (contorna por (-125,995)); a volta ao spot do APP
pela rota segura leva 41-44 s no mesmo trecho. Para no ponto alcançável mais
perto quando o alvo não é andável ((-100,1070) parou em (-91,1079)). Não desvia
de mobs (o teste não pegou luta). A pé; montaria não testada.

Medidos em 26/11/2026 (sonda `comando`, conta14/2, convite de time):

| chamada | retorno medido | serve para |
|---|---|---|
| `uiUserGetRemindCount()` | `1` com o "!" do convite, `0` sem | quantos lembretes (o "!") |
| `uiGetglobal('layWorld.lbMinRemindGroup.btMinRemind1'):getVisible()` | `true` com o "!" | o "!" está na tela? |
| `frmHelpPromptEx_TemplateBtnMinRemind_OnLClick(uiGetglobal('layWorld.lbMinRemindGroup.btMinRemind1'))` | abre a caixa do convite (o lembrete sai da lista) | abrir o "!" sem clique |
| `uiTeamInviteByName('Igni003')` | `true`, o convite chega | convidar pelo nome (do líder) |
| `uiTeamIsCaptain()` / `uiTeamCanInviteByName(nome)` | `true` / `true` no líder | posso convidar? |

**A caixa de mensagem não aceita por Lua.** O Ok dela
(`___laySystem__MessageBox__Ok_OnLClick` -> `Theme_MessageBox_Ok_OnLClick(self)`)
faz `uiFindMessageBoxByForm(SAPI.GetParent(self))` e
`SAPI.CallWidgetCallBackFunction(caixa, "Ok")`: só o callback Lua, que a caixa
do convite (criada pela engine) não tem. O frame da caixa tem nome numérico
dinâmico ("14028", "14047"), sem pai, e o filho Ok não se acha por
`SAPI.GetChild`. O aceite vai pela engine (`ClientGate.team_accept`,
`docs/PONTEIROS.md` seção 5.1). **`uiGetChild` com uma STRING no lugar do
widget derrubou o cliente** (o `pcall` não segura falha nativa): função C só
com o tipo de argumento já visto funcionando. `SAPI` é uma TABELA
(`SAPI.GetChild(w, nome)`, não `SAPI(w)`); widgets têm `MockOnLClick`,
`getName`, `getParent`.

Sem argumento certo ainda (voltaram vazio): `uiTeamGetCount()`,
`uiTeamGetMemberInfo(i)`, `uiAreaGetNearNpcInfo(i)`,
`uiUserGetCurrentCombatPetInfo()`, `uiCharGetCurrentCharacterInfo()`.

Escuta de 11/12/2026 (conta16 sem pet, 30 s; conta09 no APP, 20 s; as duas
com `--janelas`, 1036/0 restauradas): a própria interface chama
`uiUserGetCurrentCombatPetInfo()` SEM argumento e recebe NADA (`n=0`), mesmo com a
conta09 de pet fora. `uiPet_GetMy*`, `uiPet_GetMySmallPetData` e
`uiUserGetCurrentNonCombatPetInfo` não foram chamadas nem com `frmCombatPetEx` e
`frmAllPetEx` abertas. Vida e felicidade do pet pelo Lua seguem sem caminho.
`uiSkill_ReleaseSkill(211|212|215, 0, 1)` -> `true` confirmado de novo (31 chamadas
da barra em 20 s).

**Skill sem tecla, pela barra (11/12/2026, conta02, Tamer):** a tecla `1`..`9`,`0`
é o botão `btShortcut1..10` do `layWorld.frmSystemButtonEx.MainBarShortcutGroupN`
visível (`uiHotkeyGetHotkeyCodeInfo('MainShortcut(i)', 0)` = 48+i). Cada botão diz
o que guarda: `b:Get(EV_UI_SHORTCUT_TYPE_KEY)` (1 = skill, 2 = item;
`EV_SHORTCUT_OBJECT_SKILL`=1, `_ITEM`=2) e `b:Get(EV_UI_SHORTCUT_CLASSID_KEY)` (o
índice da skill: 601, 602, 605, 624 na conta02). `Shortcut_TemplateShortcutShortcutButton_Process(btShortcut4, true)` USOU a skill
624: a máscara dela foi de 0 a 0,77 em 0,3 s. `uiSkill_ReleaseSkill(605, 0, 1)` fora
de combate devolveu `true` e a máscara da 605 ficou em 0 (não saiu; sem alvo?).
COM ALVO (mesmo dia): `Process(btShortcut1, false)` -> 601 a 0,97; `ReleaseSkill(605,0,1)`
-> 605 a 0,62. A TECLA chama `uiSkill_ReleaseSkill(classe, 0, 1)` direto (escuta da
conta09: a `Shortcut_*` não é chamada). O bot usa isso desde 11/12/2026 em
`core/hotbar.usar_pelo_jogo`, pelo `BotContext.press`, só para botão de SKILL.

## Loja, bolsa e NPC sem tela (medido em 14/11/2026, conta02 no Roaming Apothecary)

Nada abaixo precisa de diálogo aberto, janela aberta, clique ou imagem. Tudo foi
chamado pela sonda `comando` (passos `despejo`, `lua` e `ghttp`).

### Leituras

| chamada | retorno medido | o que é |
|---|---|---|
| `uiGetMyInfo("Money")` | `452698, 109177` | dinheiro: o 1º é o livre (unbound), o 2º o bound. Comprar no NPC gastou o 2º |
| `uiItemGetItemBagCount()` | `4` | quantas bolsas |
| `uiItemGetItemBagInfoByIndex(0)` | `5, 6, 18, false, false` | bolsa 0: 5 x 6, 18 itens |
| `uiItemGetItemBagInfoByIndex(b)` (b = 0..3, 11 contas, 30/11/2026) | `linhas, colunas, ocupadas, eQuest, flag2` | o 3º valor é o nº de CASAS ocupadas (pilha conta 1): bateu com a varredura casa a casa em todas as bolsas das 11 contas. Índice 0 = bolsa principal; 1 = aba **Quest** (`eQuest=true`; itens de missão, conferidos pelo Quest Trace); 2 e 3 = Expand Bag 1 e 2 (só existem nas contas que já tiveram). `flag2`: `false` na conta01 com as duas Expand Bag "Permanent" na tela; `true` na conta08, cujas Expand Bag (30 e 2 itens) NÃO apareceram com a bolsa aberta. `flag2=true` = Expand Bag inutilizável (Expired ou não ativada): confirmado pelo usuário em 30/11/2026, só a conta01 tem as Expand Bag em uso (90 casas); as demais contas têm só a principal. "Limited Time" ainda não foi vista. Casas livres = soma de `linhas*colunas - ocupadas` só das bolsas com `eQuest=false` e `flag2=false` |
| `uiItemGetItemInfoByCoord(0, 0, 2)` | `7765910, 369` | (bolsa, linha, coluna) -> ObjectId do item, TableId. Vazio = sem retorno |
| `uiItemGetBagItemInfoByObjectId(obj).Count` | `1` (Soul Bell da conta01, 23/11/2026) | tamanho da pilha (o Soul Bell empilha até 250). Soma por nome: `core/bolsa_pela_memoria.quantos_na_bolsa` (medido: Soul Bell 1, Return Charm 0) |
| `uiItemGetBagItemInfoByObjectId(obj)` | tabela: `TableId, Bind, IsLocked, Type, Level, EquipNeedLevel, NextUseTick, Color, ...` (`Color` 0 branco, 1 verde, 2 azul, 3 dourado; escuta na conta02, 10/12/2026) | tudo do item, a raridade inclusive |
| `uiItemGetEquipedItemInfoByObjectId(obj)` | a mesma tabela, para o item EQUIPADO (`obj` de `uiItemGetCurEquipItemByPart(parte)`); a de bolsa devolve nil para equipado | Nível e reforço (13/12/2026, WizzOfBlazes e conta01, conferido com a dica do jogo): `UpdateLevel` = o "(level N)" da dica (Steel Power Blade 70, Ice Shield 36, Howling Wind Sword 89; item que cai do chão vem 1), `MaxUpdateLevel` = "Maximum enhancing level" (70, 50, 90), `SmithingLevel` = o +N da arma (6, 11; talismã assistente só tem nível), `EnchantAttribId` != 0 = encantado (491 na +11). O deletador nunca apaga item com nível > 1, reforço, encanto ou gema (`core/raridade_do_item._PRECIOSO`) |
| `uiGetWidgetRect(layWorld.frmItemEx.wtBag<g>.btItem<i>)` | `x, y, 32, 32` em pixels do cliente, os mesmos da captura (conta02, 11/12/2026: os retângulos caíram nos quadrados da foto). `wtBag0` principal e `wtBag1` aba Quest em x=147; `wtBag2`/`wtBag3` as Expand Bag em x=407; 31 botões cada; o botão dá o `ObjectId` em `Get(EV_UI_SHORTCUT_OBJECTID_KEY)` | o item que está num ponto da tela: `core/raridade_do_item.cor_no_ponto` (filtro de cor do deletador) |
| `uiItemDeleteItem(obj)` | `true` — o "Ok" da caixa "Are you sure to delete [Ice Shield] ?" chama isto com o `ObjectId` (escuta na conta02 enquanto o deletador apagava 2 itens, 11/12/2026). APAGA SEM VOLTA | o deletador sem arrastar nem clicar: LIGADO (`core/raridade_do_item`, `APAGAR_PELO_JOGO`). Chamado direto apaga sem caixa: 2 Purple Cowry na conta02, 13/12/2026, ~0,3 s cada, conferido por `uiItemCheckBagItemExist`. ATENÇÃO: `uiGetBagItemInfoByTableIndex` dá o ObjectId de UMA pilha só, sempre a mesma; se ela é preservada (dourada, travada), as outras do tipo não aparecem por aqui. Por isso a imagem roda depois do jogo, na mesma volta (conta02, 13/12/2026: 6 Purple Cowry presos atrás de 1 dourado) |
| `uiItemGetItemClassInfoByTableIndex(369).Name` | `"Healing Potion (lvl 8)"` | nome e ficha de um tipo de item (`Value`, `CanTrade`, `CanDrop`, `Icon`, `InitCount`...). `Icon` é o nome do arquivo do ícone (`ic_iwea06`), que está em `ui\textures\<Icon>.dds` dentro do `data.evp` (DXT5 32×32, sai com o leitor de `core/grade_andavel.entradas`/`_abrir`). Ícone NÃO identifica sozinho: Cherry Belt e Blue Jade Belt usam `ic_igir03`; o par ícone + nome, ou o TableId, sim. Varrer `t = a..b` num laço Lua dá o catálogo inteiro (12/12/2026, conta14: 799 tipos em 1..1000, 1685 em 9000..12000). Os 264 templates de `data/templates/deletar/` casaram 243 com nota ≥ 0,95 contra os 2.690 ícones 32×32 |
| `uiNpcGetDataByObjectId(1053394)` | `"Roaming Apothecary", 4653, 30, 100, 100, ...` | nome, TableId do NPC, nível, hp |
| `uiNpcDialogGetNpcTableInfoByObjectId(obj)` | `4653, 1` | TableId do NPC (é o `owner_table_id` dos comandos `npc_shop:`) |
| `uiNpcDialogCheckDistance(obj)` | `true` | estou perto o bastante para falar com ele? |
| `uiBusinessCheckSaleDistance(obj)` | `true` | perto o bastante para VENDER? |
| `uiBusinessCheckBuyDistance(obj)` | `false` com a loja fechada, `true` com ela aberta | idem para comprar |
| `uiBusinessGetCanSaleItems(obj)` | `{{Money=18000, ObjectId=7765908}, {Money=1921, ObjectId=7765910}}` | TUDO que a bolsa tem de vendável a este NPC, com o valor da pilha |
| `uiBusinessGetUserItemInfoByObjectId(item)` | `{TableId=369, Count=61, SalePrice=1921}` | pilha: quantas unidades e quanto vale |
| `uiBusinessGetSaleItems(obj)` | `{8092604, ...}` | a lista de venda montada (sobrevive entre vendas; não é recompra) |
| `NNpcShopExInfo` (global, com a loja aberta) | `{1={ {RealType="Normal", RealCount=4, Price=525, TableID=369, ...}, ... }, 2={}, 3={}}` | o que o NPC vende, **por PÁGINA** (corrigido em 23/11/2026 no Rich Man: a lista de itens é um nível abaixo, e o código que a lia direto achava nomes `nil`); `RealCount` é o índice (base 0) dentro da página. A tabela fica com a última loja aberta depois de fechar. No Rich Man o item é "Stone City Return Charm" (página 1, `TableID` 1089, 1.000) |
| `uiGetglobal("layWorld.frmNpcShopEx"):Get("NpcObjectId")` / `:Get("NpcId")` | `1053394` / `4653` | de quem é a loja aberta |

### Receitas que funcionaram

**Vender, sem abrir nada** (perto do NPC; `uiBusinessCheckSaleDistance` diz se dá):

    uiBusinessAddSaleItem(npcObjectId, itemObjectId)   -- true; repete por item
    uiBusinessSale(npcObjectId)                        -- true; vende a lista

Medido: dinheiro livre 452.698 -> 454.619 (+1.921, o valor da pilha) em menos
de 1 s. `uiBusinessRemoveSaleItem(npc, item)` só tira da lista; NÃO desfaz
venda já feita.

**Abrir a loja de compra, sem interact e sem diálogo:**

    npc_shop:buy?owner_table_id=<TableId do NPC>&owner_object_id=<ObjectId>   (GHTTP)

A janela `frmNpcShopEx` abre (`getVisible()` -> true). Roaming Apothecary:
`owner_table_id=4653`. Rich Man (FaustoBot): 102. O `sale` no lugar do `buy`
abre a janela de venda.

**Comprar** (com a loja aberta), pelas funções da própria tela:

    local b = uiGetglobal("layWorld.frmNpcShopEx.btnCustom5")   -- 5º item da loja
    for i = 1, N do layWorld_frmNpcShopEx_btnCustom_OnRClick(b) end   -- N unidades
    layWorld_frmNpcShopEx_btBuy(nil)                                   -- confirma e fecha

`btnCustomK` é o K-ésimo item (`:Get("COUNT")` = K-1, `:Get("TYPE")` = "Normal").
Medido: 1 compra de "Healing Potion (lvl 8)" = 525 de dinheiro bound e 5
poções; 12 de uma vez = 6.300. `uiBusinessAddBuyItem` direto devolveu `false`
em sete formas de argumento: a assinatura ainda não é conhecida, por isso o
caminho pelas funções da tela.

**Item pelo começo do nome, o último da loja** (`compra_pela_memoria`,
`o_ultimo=True`): as poções de vida têm o mesmo ícone em todos os níveis e a
mais forte é a última da grade, então vale o maior `RealCount` da página 1 com
`string.find(nome, "Healing Potion", 1, true) == 1`. Ainda não medido no jogo.

### ERRO COMETIDO: texto com acento dentro do Lua (13/12/2026)

O ClientGate recusa chunk que não é ASCII (`Lua chunk must be ASCII`,
`core/client_gate_commands.py`), e quem lê com `except` → "não sei" nem vê o
erro. Um `' nível '` dentro da leitura do deletador calou o filtro de cor e a
trava de item evoluído por 16 minutos na conta02. Texto do Lua: só ASCII;
confira com `texto.encode("ascii")` antes de commitar e rode a expressão uma vez
pela sonda `comando`.

### ERRO COMETIDO NA MEDIÇÃO (para não repetir)

`uiBusinessGetCanSaleItems` lista tudo que o NPC ACEITA comprar, não o que o
bot DEVE vender. O item de 1.921 era a pilha de 61 poções de vida da conta, no
slot (0,0,2), e foi vendida no teste. Recomprada pelo mesmo NPC (65 poções,
6.825 de bound). Regra para a venda pela API: a lista de venda sai da MESMA
regra de slots protegidos e de itens a manter que a venda por clique usa;
`CanSaleItems` serve só para saber o que é vendável e por quanto.

### ERRO COMETIDO: `uiTaskAcceptTask(id)` DERRUBA A CONEXÃO (22/11/2026)

Na conta01, com a janela da quest 2791 aberta (`frmTaskEx`, `DailogID` =
`EV_TASK_DLG_TRYACCEPT`), `uiTaskAcceptTask(2791)` devolveu sem erro e, segundos
depois, o servidor cortou a conexão ("conexão interrompida"; o vigia fechou o
cliente e relogou). A quest NÃO entrou. A assinatura certa não é só o id. Regra:
função `uiTask*`/`uiBusiness*` que AGE só se chama pela função da própria tela
(`layWorld_frm<Janela>_<botão>`), que monta os argumentos, ou por GHTTP já medido;
nunca com argumento adivinhado. **Travado no código (23/11/2026):** o `run_lua`
(e o `lua_value`) recusa o trecho que cita uma função de
`client_gate_commands.LUA_QUE_DERRUBA_A_CONEXAO`, sem tocar no jogo
(`tests/test_trava_do_lua.py`). Função nova que derrubar entra nessa tupla.

## NPC sem clique: transporte e quest por GHTTP (medido em 22/11/2026, conta01)

Toda opção do diálogo de NPC é um link do texto rico cujo `hlink` é o próprio
comando GHTTP: o clique só faz `uiPost(hlink)`. Depois do `interact` no NPC,
mandar o comando pelo gate faz o mesmo, sem clique.

| comando | efeito medido |
|---|---|
| `traffic:Station?from=56&to=57` (Panda from Moon Dragon Village, a 1,4 u) | Stone City (286,-500) -> MDV (1451,1337) em menos de 2 s; o diálogo fecha sozinho |
| `task:TryAccept?id=2791&npc=<id do Mystic Believer>` | abre a janela da quest (`frmTaskEx`: `TaskID`=2791, `DailogID`=`EV_TASK_DLG_TRYACCEPT`); NÃO aceita sozinho |
| `layWorld_frmTaskEx_btAction_OnLClick(uiGetglobal("layWorld.frmTaskEx.btAction"))` (Lua, com a janela acima aberta) | ACEITOU: a 2791 entrou na lista em menos de 1 s (`Name="Hollow Demon Ghost "`, `LimitPerDay={Max=3, Current=0}`); a janela continua visível, então esconder depois |
| o `CloseDialog` do FaustoBot (`frmTaskEx:Hide()` e `frmDialogerEx:Hide()`) | fecha o diálogo e a janela da quest sem clique |
| `(function() for _, r in pairs(uiTaskGetTaskList() or {}) do for _, t in pairs(r) do if t.Id == 2791 then return 1 end end end return 0 end)()` | `1`/`0`: tenho a quest? (numa expressão só, dentro do limite do `lua_value`) |
| `uiTaskGetTaskList()` | as quests em andamento, por região: `{Moon Dragon Village={1={Id=2800, Name="Blood Oath Rings VIII", ...}}}` |
| `uiGetglobal("layWorld.frmDialogerEx"):getVisible()` | diálogo de NPC aberto? (`Get("NpcWord")` voltou vazio) |
| `uiNpcDialogGetNpcInfo()` | com o diálogo aberto: `1053337 \| "Panda from Moon Dragon Village" \| "ic_npc126"` |

Pares de estação (FaustoBot/RaaskiBot; medidos aqui só os marcados): Altar da BC
27->28 (medido), Fay de Stone City -> Ghost Din 32->29 (medido), Panda 56->57
(medido), Fay de MDV -> Clear Water Dam 57->31, MDV -> Stone City 57->56, Fay de
Stone City -> Laurel 32->15. Quests: Hollow 2791, LW 2790, Super Skill 2542,
troca de Hero Badge 2612 no Courage Herald (npc 1053350; a escuta da conta01 em
04/12/2026 pegou `task:TryAccept?id=2612&npc=1053350` e `task:TryFinish?id=2612&npc=1053350`,
com `uiTaskAcceptTask(2612, 1)` e `uiTaskFinishTask(2612)`), quest diária da BC
2601 no mesmo Courage Herald (escuta da conta01 em 12/12/2026: `task:TryAccept?id=2601&npc=1053356`
e `uiTaskAcceptTask(2601, 1)` = `true`; a entrega pelo bot, `task:TryFinish?id=2601&npc=<id>`,
foi confirmada pela lista no mesmo dia),
troca de coragem 2809 (`task:TryFinish?id=Q&npc=N` para entregar: medido na conta01
em 28/11/2026, entregue e confirmada pela lista em 1,4 s. A janela "Accomplish"
leva ~0,8 s para se desenhar depois do comando; o botão apertado antes dela não
faz nada, então se reaperta até a lista confirmar, em `dialogo_pela_memoria.quest`).

**Ler os destinos de qualquer NPC sem clique** (27/11/2026, conta16 na Fay de
Stone City): envolver `layWorld_frmDialogerEx_OnEvent` (só Lua) guardando os
argumentos, `interact` no NPC e despejar o 3º argumento (`{1=id do NPC, 2=texto
rico XML}`): cada link é `<Item ... text="Destino" hlink="String:<GHTTP>"/>`,
com o nível exigido em vermelho quando falta nível. Restaurar a função no fim.
Passos em `scratchpad/passos_hlink_fay.json` da sessão (sonda `comando`).
Fay de Stone City (estação 32): Sky Village 13, Sand Village 14, Ancient Laurel
Ground 15, Whorl Mountain 24, Snow Village 25, Vast Mountain 26, Ghost Din Woods
29, Star Town 30, Clear Water Dam 31, West Suburb of Stone City 75, Beauty
Village 77, Arm Broken Bluff 90 (`traffic:Station?from=32&to=N`).
Voltas medidas: West Suburb 75->32 e Clear Water Dam 31->32 deixam a 1-2 u da
Fay de Stone; a Fay de West Suburb (zona "Black Wind Camp") dá 75->32 e 75->77;
a de Clear Water Dam ("Dai's Field", chegada (2730,-373)) dá 31->30 e 31->32.
Rota do PCP (conta02, 27/11/2026, todas confirmadas pela posição): Panda
(`Panda from Moon Dragon Village`, interact + 56->57) -> MDV (1451,1337);
`Dolphin Administrator` (1184,1355) `busline:line?id=18` -> Peace Island
(661,1264); `Flying Administrator (Peace Island)` (670,1261) `busline:line?id=1`
-> South Rock (365,970); `Flying Administrator (South Rock)` (364,976)
`busline:line?id=8` -> Cloud Island (-136,1016). O `busline` saiu SEM interact e
não salta: o personagem viaja (~15 u/s, 37 a 63 s). Outras linhas lidas: South
Rock -> Birdie 2, Bull 3, Peace 9, Coconut 15; Peace -> MDV 17; Cloud -> South Rock 16.

## Mirar por id: `uiUserSetTarget` -- PROVADO em 07/12/2026

PROVA (conta09, APP em Jade City, pausa de teste): TAB pelo jogo até o mob A,
id guardado num global; TAB até o mob B; `uiUserSetTarget(A)` e a mira voltou a A,
no `uiUserGetTargetInfo()` e no `TARGET_ID` da memória (290733483 -> 290524614);
`uiUserSetTarget(B)` e voltou a B. A função não devolve valor (`tostring` dela dá
erro: use em `lua`, não em `valor`). `uiUserGetTargetInfo()` = id, nome, nome, ?,
nível, ?, ?, userdata, hp%, ... USADO por `core/tab_pelo_jogo.mirar` (o
`mesmo_alvo` do APP). A medição de 30/11 abaixo falhou porque o alvo de
partida já era o pedido.

### 30/11/2026, conta01, PCP (inconclusivo)

O `TargetById` do FaustoBot chama `uiUserSetTarget(<id>)` e confere a mira. Sonda
`comando`, dentro do PCP: `uiUserSetTarget(363008516)` (Specter Servant) e dois
Specter Shark, ids da lista de entidades, devolveram `true`; o `TARGET_ID`
(`["mem","0xD5CB80"]`) ficou no próprio personagem, mas já estava nele ANTES da 1ª
chamada, com o bot lutando. Pode ser o oráculo errado, ou o id esperado ser outro.
Medir de novo conferindo pelo campo `alvo` da sonda `estado`.

## Usar item da bolsa sem tela: `uiItemReleaseItem` (30/11/2026, conta01)

`uiItemReleaseItem(<ObjectId>, 0)` usa o item sem abrir a bolsa: a Fighting Healing
Potion da conta01 foi de 242 para 241 (`uiItemGetBagItemInfoByObjectId(o).Count`).
O ObjectId sai da varredura por nome (`core/bolsa_pela_memoria.usar_pelo_nome`). A
Os pacotes de Courage (TableId 10312 "(2)", 10313 "(5)", 13235 "(x30)", 13236
"(x15)"; a pilha de Courage Badge é o 10311) NÃO saem por aqui: na conta01, 12/12/2026,
`uiItemReleaseItem(<pacote>, 0)` devolveu `false` 7 vezes e o pacote ficou. A escuta
mostrou que o clique direito da bolsa não chama nenhuma `ui*` com o ObjectId; o
`ui\frm_item_ex.lua` do jogo usa `Local_Item_UseItemDispatcher:Use` (o mesmo do
WBOT). É ele que `core/bolsa_pela_memoria.usar_todos_por_tabela` chama
(`bot/pacote_de_coragem._usar_pelo_jogo`, o template de reserva); o ObjectId vem de
`uiGetBagItemInfoByTableIndex(t)` e o sumiço por `uiItemCheckBagItemExist`. Prova: a
linha "package_courage pelo jogo" do log. MEDIDO 12/12/2026 na conta01: com a espera da
recarga do item (`uiItemGetBagItemMaskValueByObjectId` a 0) e o `Use` reenviado a cada
0,5 s até 3 s, 5 de 5 bosses usaram o pacote pelo jogo de 0,5 a 1,1 s depois da morte,
sem abrir a bolsa; sem isso, logo após o último golpe o jogo ignorava o `Use` calado
(1 em cada 2 a 4). O clique direito da bolsa chama o mesmo `Use(obj)`, de 1 argumento. A
Guild Token e Return Charm saem por aqui desde 11/12/2026 (`bot/retorno_a_cidade`,
tecla de reserva). MEDIDO 11/12/2026 na conta02: `uiItemReleaseItem(<id do Guild
Token>, 0)` levou de Happiness Hall Main Hall (-342,-288) a Stone City (241,-477) em
menos de 1,4 s; a máscara do token foi a 0,997 (recarga começou). Return Charm não medido. A Teleport Stone usada assim DENTRO da BC não saltou (instância); o salto fora da cave
ainda não foi medido. A pedra é item único: `Count` lê 0.

## Escuta: a própria interface entrega a assinatura (30/11/2026)

**O jeito seguro de descobrir argumento.** Função C com argumento de tipo errado
derruba o cliente (lição de 26/11), então não se adivinha argumento. Em vez
disso, troca-se a global `uiX` por uma função Lua que chama a original com os
MESMOS argumentos, devolve os MESMOS retornos e anota as duas coisas; quem
chama é a interface do jogo, com argumentos que ela mesma monta. No fim, a
original volta para o lugar. Medido: 1.036 funções `ui*` escutadas ao mesmo
tempo, 1.036 restauradas, 0 sobrando, FPS 29,9 antes e durante (conta16);
25 s na conta09 em combate no APP, sem efeito na macro.

Detalhes que importam no Lua 5.0: varargs chegam em `arg` (com `arg.n`); o
retorno se guarda com `local function pk(...) return arg end` e volta com
`unpack(r)`, que respeita o `n` (retornos com `nil` no meio não se perdem); o
envoltório guarda a original numa tabela global e não envolve duas vezes; as
quentes de desenho (`uiGetCurDrag`, `uiGetWidgetRect`, `uiMiniMapDraw`,
`uiGetImage`, `uiLanString`, `uiGetglobal`, `uiGetChild`...) ficam de fora;
guarda-se só até 12 conjuntos de argumentos DISTINTOS por função. Abrir uma
janela com `uiGetglobal("layWorld.frmX"):Show()` (e `:Hide()` depois, só se
estava fechada) faz a tela chamar as getters dela.

Achado assim (só leitura, retornos reais):

| chamada | retorno medido | serve para |
|---|---|---|
| `uiSkill_GetMySkillMaskValue(idx)` | `0`..`1`: fração da recarga que FALTA (1 = acabou de usar ou indisponível, 0 = pronta). Série a cada ~0,4 s na conta09: a recarga global (~1 s) aparece igual em todas as skills (`0,902 -> 0,435 -> 0`); a 212 tem a própria (~43 s, caindo ~0,023/s); a 201 fica em `1` | skill pronta? sem imagem da barra |
| `uiSkill_ReleaseSkill(idx, 0, 1)` | `true` (é o que a barra de atalhos chama quando a tecla é apertada: 211, 212, 215) | AGE: usar skill pelo índice, sem tecla. **Não vale para a skill de velocidade da montaria** (15/12/2026): montado, o jogo devolve "usei" e o efeito não vem; essa vai sempre pela tecla (`core/hotbar.usar_pelo_jogo`) |
| `uiSkill_GetSkillBaseInfoByIndex(idx)` | `{Name="Water Fling", IsPassive=false, StrImage=..., m_ReleaseParam.TargetType=1}` | nome da skill pelo índice |
| `uiItemGetBagItemMaskValueByObjectId(obj)` | `0`..`1`, igual à máscara de skill (a recarga global vale para item também) | item pronto para usar? |
| `uiItemGetBagItemMaskValueByCoord(bolsa, linha, col)` | idem, pela casa | idem |
| `uiItemCheckBagItemExist(obj)` | `true` | o item ainda está na bolsa? |
| `uiGetBagItemInfoByTableIndex(tableId)` | `154, 9788926` (Pet Food, conta09); `0` sem o item | QUANTAS unidades de um tipo na bolsa toda + o ObjectId de uma pilha, numa chamada só |
| `uiTeamGetCount()` | `6` com 5 no time (a conferir o que conta a mais) | tamanho do time |
| `uiTeamGetMemberInfo(i)` | `i=0` é o próprio personagem; `1..4` os outros: `guid(texto), id, é_líder, {efeitos}, CONECTADO (`online` em `frm_team_ex.lua`; 22/12/2026: `false` nas 2 contas caídas, com a última vida parada), ícone, NICK, NÍVEL, ?, HP, HP_MAX, MP, MP_MAX` (ex.: `..., "WizzOfBlazes", 76, 0, 5814, 6363, 10537, 11734`); `i` fora do time: sem retorno | vida, mana, líder e buffs de cada companheiro, sem tela. USADO pela Fada do APP (`core/time_pelo_jogo`): 80 de 80 iguais à memória da vítima no mesmo segundo (01/12/2026); morto fica com HP 0. Conferido 06/12/2026 (3 contas): o 3º é `true` só no líder; o 5º é `true` em todos (online, hipótese); o 9º é `0` em quase todos e `3` na Tsuki69 -- NÃO é a classe (a memória dava 4 para Wizards com 0 ali); o HP_MAX (11º) é igual ao HP do membro que a memória do time (`vida_do_time`) devolve, logo a memória guarda o MÁXIMO, não a vida atual |
| `uiTeamGetMemberPetInfo(i)` | `0, false, 0, 0` (sem pet chamado) | pet do companheiro |
| `uiSkill_GetEffectClassInfo(efeito)` | `1215, "ic_pet_exp", false, true, "Defense Increase"` | nome do buff/debuff pelo id |
| `uiSkill_GetMyEffectInfo(efeito)` | `16, 0, 0` (buffs de pet, sem prazo) | dados de um efeito meu (o 2º/3º valor a conferir com buff de prazo) |
| `uiGetMyInfo(chave)` | `"Hp"` -> `7527, 7527`; `"Exp"` -> `76, 24302355, 26100000` (nível, xp, xp do nível); `"Money"`; `"Role"` -> `"WizzOfBlazes5", 0, 0, "ic_pe005"`; `"PhyDamage"`, `"Str"`, `"Dex"`, `"Con"`, `"Wit"`, `"Pk"`, `"Tire"`, `"Np"`. `"Mp"` e `"Level"` voltam `nil`. `"MpSp"` -> `15380, 15490` (mana e mana máx; bateu com o `mana_pct` da memória, 06/12/2026). `"ObjectId"` -> o id do personagem. `"Role"`: o 2º e o 3º NÃO são a classe (`0, 0` em dois Wizards de classe 4 na memória; `4, 1` na xAther, classe 6) | atributos do personagem |
| `uiGetMyInfo("EffectList")` | lista de ids de efeito: `{714, 17, 1224, ..., 2001, 711}` | buffs ativos. `2001` = MONTADO: presente na conta01 montada, ausente nas duas a pé, igual ao `is_mounted` da memória (06/12/2026, 3 contas); o 4º campo do `uiTeamGetMemberInfo` traz a mesma lista do companheiro |
| `uiAreaGetNearNpcInfo(tableId)` | `1022, "Desert Roarer - Zhao Zhang", 586, 1898, 56, true, 1, false` em Jade City; `{}` fora da área do NPC | id, nome, x, y e continente de um NPC da lista de `uiAreaGetNearNpcList()` (06/12/2026). Só responde para id que ESTÁ na lista da zona atual; receita: percorrer a lista e chamar para cada id. Lua 5.0: sem `#`, use `table.insert`. Conferiu `core/dados_do_mundo.py`/`estacoes_do_mundo.py` (07/12/2026): Skull Herald da BC a 1 unidade, Fay de Vast Mountain e de Ghost Din, Second Prince e Qian Duohuan exatos |
| `uiWorldMap_GetSelfTeamOtherPlayerInfo()` | `{ {Name, PosX, PosY, ContinentId, EctypeId}, ... }`, só os OUTROS do time | posição dos companheiros sem chegar perto. Medido fora de cave (`EctypeId=0`). DENTRO da cave o companheiro SOME da lista (tabela vazia), e `EctypeId` nunca passou de 0: medido em 07/12/2026, conta13 lendo a xAther a cada 20 s por 10 min, vazio exatamente entre as entradas na HH (08:19:08, 08:25:09) e a saída (08:23:48) do log. Para "o companheiro está na cave" vale a AUSÊNCIA, não o `EctypeId` |
| `EV_PARTY_*`, `EV_LIST_TASK_ALL` | `FM=1, QC=2, BH=3, XQ=4, EM=0`; `EV_LIST_TASK_ALL=0` | constantes globais do Lua (06/12/2026) |
| `uiGetPartyInfo(0)` | `"Wizard", ""` | classe |
| `uiNetGetData()` | `77`..`154` | PING em ms (latência com o servidor) |
| `uiGetServerLocalTime()` | `1796063620` | relógio do servidor (segundos) |
| `uiTaskCanFinishTask(id)` | `true` | a quest já pode ser entregue (objetivo cumprido) |
| `uiTaskGetCanAcceptTaskInfo()` | texto rico (~95 KB) por região: nome da quest + NPC `[x,y]` | o que ainda se pode aceitar; a diária feita hoje e a em andamento somem (`string.find(s, nome, 1, true)`, 05/12/2026). Por ID NÃO dá (07/12/2026, conta09): `uiTaskGetCanAcceptTaskInfo(0, EV_LIST_TASK_ALL, false)`, a receita do WBOT, devolve o MESMO texto (67.691 caracteres) e os links são `task:locate?px=&py=&hint=&mapid=`, sem `taskid` nem `npcid` (0 ocorrências): fica a busca pelo nome |
| `uiTaskIsFinished(id)` / `uiTaskIsDoing(id)` | `false` para 2790/2542/2791, feitas ou não | não servem para "feita hoje" (05/12/2026) |
| `uiTaskGetTaskInfo(id)` | `{Id, Name, Level, IsOnceTask, Description, Detail={...}}` | ficha da quest |
| `uiTaskGetTraceTaskContent()` | texto rico das quests acompanhadas, com "(done)" e os `task:locate?px=..&py=..&mapid=..` | progresso e destino da quest |
| `uiItemGetCurEquipItemByPart(parte)` | `11746600, 4` (parte 0 = arma) | o que está equipado |
| `uiChatGetLastChatMessage(canal)` | `{EvUiRichText__SLine}, 0` | última linha de um canal do chat |
| `uiInterfaceGetUserConfig("interface.<grupo>.<nome>")` | vários retornos, um por opção do grupo: `interface.basic.help` -> `false`; `interface.basic.misc` -> `1`; `interface.basic.display` -> 12 booleanos; `interface.advanced.actionbar` -> 6 booleanos; `interface.advanced.messagebox` -> 8; `interface.advanced.floatinfo` -> `true, "msg_float_info3", true...` (10). Escuta na conta13 com o usuário abrindo Sistema -> Interface à mão, 13/12/2026: 12 chamadas, 2/0 restauradas. `uiInterfaceGetDefaultConfig` não foi chamada nesse caminho. O `Show()` cru da janela não lê as opções | conferir as opções de interface (nomes, barras, efeitos) pela leitura, sem abrir a janela. A ordem de cada retorno ainda não está ligada ao rótulo da tela |

## Os scripts da interface do jogo (data.evp)

Os `.lua` da interface e as tabelas do jogo estão dentro do `data.evp` do
cliente (`C:\Program Files (x86)\TalismanOnline\data.evp`; formato em
`docs/decisoes/hh.md`, seção do mapa de colisão). Extraídos em 14/11/2026 para
`D:\Versoes do Bot\TalismanOnline-scripts` (5.431 arquivos; fora do
repositório), junto com o leitor `evp_tool.py` (`listar`, `extrair`, `buscar`).

- São 489 `.lua`: `ui\frm_*.lua` (uma por janela), `local\common\table\`
  (tabelas), `local\common\config\`, `script\`.
- Estão COMPILADOS (bytecode Lua 5.0, cabeçalho `\x1bwps`), não em texto. As
  constantes aparecem legíveis: dá para ver quais funções `ui*` cada tela chama
  e em que ordem (foi assim que a venda foi achada em `ui\frm_business_ex.lua`:
  `uiBusinessGetCanSaleItems` -> `uiBusinessAddSaleItem` -> `uiBusinessSale`),
  mas não os argumentos. Sem descompilador, a assinatura sai da sonda ou das
  funções da própria tela (`layWorld_frm<Janela>_<botão>...`), que já montam os
  argumentos certos.
- Toda janela `frmX` tem as suas funções globais `layWorld_frmX_...`
  (10.172 funções no total). Chamar uma delas é "clicar o botão" sem tela.

## Funções da engine por família (1045)

Só os nomes. A ficha de cada uma (assinatura, retorno, lê ou age, prova e onde
aparece), e também GHTTP, `layWorld_*`, constantes e funções nativas, está em
**`docs/LUA-FUNCOES.md`** (07/12/2026).

### uiItem (153)

`uiItemCanEquipSuitCast` `uiItemCanItemDragIn` `uiItemCanJujuDragIn` `uiItemCanRiderSpeedDragIn` `uiItemCanSigned` `uiItemCanStoneDragIn` `uiItemCanStoneRUAmuletDragIn` `uiItemCanStoneRUDragIn` `uiItemCanStoneRUNimbusDragIn` `uiItemCanUnsigned` `uiItemCanUseItem` `uiItemCheckBagItemEnchantClear` `uiItemCheckBagItemEquipCondition` `uiItemCheckBagItemExist` `uiItemCheckBagItemFishingHookItem` `uiItemCheckBagItemGemmyClear` `uiItemCheckBagItemGemmyItem` `uiItemCheckEquipedByPart` `uiItemCheckSameBagItemByCoord` `uiItemCheckTransToBinded` `uiItemCheckWeaponMirageMatched` `uiItemCompose_GetComposeSkillInfo` `uiItemCompose_GetItemBaseInfo` `uiItemCompose_GetItemComposeInfo` `uiItemCompose_GetItemRichTextByIndex` `uiItemCompose_SendComposeItem` `uiItemCompose_StopComposeItem` `uiItemDeleteItem` `uiItemDivideItem` `uiItemEnchant_CheckAccompanyItem` `uiItemEnchant_CheckCrystalItem` `uiItemEnchant_CheckEnchantItem` `uiItemEnchant_EnchantTheItem` `uiItemEnchant_GetEnchantResultItemInfo` `uiItemEquipItem` `uiItemEquipItemByPart` `uiItemEquipItemByPartIgnoreTime` `uiItemFuse_Check_Item_Fuse` `uiItemFuse_Check_Item_IsTrump` `uiItemFuse_GetItemInfo` `uiItemFuse_GetItemObjectIdByWidget` `uiItemFuse_GetResultItemInfo` `uiItemFuse_Item_Fuse` `uiItemFuse_Item_Fuse_ResultMsg` `uiItemGetBagItemHintByObjectId` `uiItemGetBagItemHintByTableId` `uiItemGetBagItemInfoByObjectId` `uiItemGetBagItemMaskValueByCoord` `uiItemGetBagItemMaskValueByObjectId` `uiItemGetCDInfoByObjectId` `uiItemGetCanStickHoleCnt` `uiItemGetChangeHeadPicDesc` `uiItemGetCurAppearance` `uiItemGetCurEquipItemByPart` `uiItemGetCurEquipModelByPart` `uiItemGetCurModel` `uiItemGetDefaultModelByPart` `uiItemGetEquipLinkByPart` `uiItemGetEquipParamByPart` `uiItemGetEquipedItemHintByPart` `uiItemGetEquipedItemInfoByObjectId` `uiItemGetHoleState` `uiItemGetItemBagCount` `uiItemGetItemBagInfoByIndex` `uiItemGetItemClassInfoByTableIndex` `uiItemGetItemClassPtrByIndex` `uiItemGetItemCommonBagInfoByIndex` `uiItemGetItemCoordByObjectId` `uiItemGetItemInfoByCoord` `uiItemGetItemSystemInfo` `uiItemGetMaAnRiderHintByIndex` `uiItemGetMainWeaponNeedLevel` `uiItemGetPublicCDInfo` `uiItemGetSameItemInBag` `uiItemGetSameItemInBagCount` `uiItemGetStickHoleCnt` `uiItemGetStickHoleCost` `uiItemGetStoneHint` `uiItemGetStoneQuality` `uiItemGetWeaponMirageHint` `uiItemGetWeaponMirageModel` `uiItemIdentify_CheckItemToIdentify` `uiItemIdentify_GetItemInfo` `uiItemIdentify_GetItemObjectIdByWidget` `uiItemIdentify_ItemIdentify_Resultmsg` `uiItemIdentify_ItemSureIdentify` `uiItemIsCommandBagFull` `uiItemMaAnFindMaAn` `uiItemMaAnGetInfo` `uiItemMaAnGetPutCost` `uiItemMaAnGetRiderInfo` `uiItemMaAnGetSkillCnt` `uiItemMaAnGetSkillInfo` `uiItemMaAnGetSpecificSkillInfo` `uiItemMaAnGetSpecificTalentInfo` `uiItemMaAnGetTalentInfo` `uiItemMaAnIsExpand` `uiItemMaAnPlusOpen` `uiItemMaAnSendAddTelent` `uiItemMaAnSendGetOutMaAn` `uiItemMaAnSendPutIntoMaAn` `uiItemMaAnSendPutIntoMaAnIsSameType` `uiItemMaAnSendSelectDefault` `uiItemMaAnState` `uiItemMaAn_SetModelView` `uiItemMoveItem` `uiItemPoints_CheckItemPointsByItemObjectId` `uiItemPoints_DoItemPointsItemByObjectid` `uiItemPutInFromBank` `uiItemRefineStone` `uiItemReleaseItem` `uiItemRiderSpeed` `uiItemSafeSmithing_CheckSmith` `uiItemSafeSmithing_GetSafeSmithInfo` `uiItemSafeSmithing_SureSafeSmith` `uiItemSetStone` `uiItemSetSuitJuju` `uiItemSigned` `uiItemSmithing_CheckItemToSmithing` `uiItemSmithing_CheckLuckItem` `uiItemSmithing_GetItemInfo` `uiItemSmithing_GetItemObjectIdByWidget` `uiItemSmithing_GetItemSmithingData` `uiItemSmithing_GetSmithingItemInfo` `uiItemSmithing_GetSmithingItemSuccessRate` `uiItemSmithing_GetStringChangeFont_RichText` `uiItemSmithing_ItemSmithing_Resultmsg` `uiItemSmithing_ItemSureSmithing` `uiItemStickHole` `uiItemStoneCanSigned` `uiItemStoneSigned` `uiItemTakeOutStone` `uiItemUnequip` `uiItemUnsigned` `uiItemUpdateStone` `uiItemUpdate_CheckUpdateWeaponItem` `uiItemUpdate_GenTrumpInfoAboutUpdate` `uiItemUpdate_GetBagTrumpInfo` `uiItemUpdate_GetItemBindType` `uiItemUpdate_GetItemInfo` `uiItemUpdate_GetItemObjectIdByCoord` `uiItemUpdate_GetItemObjectIdByWidget` `uiItemUpdate_GetTrumpTypeInfo` `uiItemUpdate_ItemUpdateStart` `uiItemUpdate_ItemUpdateStop` `uiItemUseChangeHeadPic` `uiItem_CheckCanUseItemUi` `uiItem_GetRefineCost` `uiItem_GetRefineStoneResult` `uiItem_GetUpdateStoneResult` `uiItem_Rider_CheckItemToIdentify` `uiItem_Rider_GetItemInfo` `uiItem_Rider_Smith`

### uiUser (82)

`uiUserAddAttr` `uiUserAttrChange` `uiUserAttrModify` `uiUserCallRemind` `uiUserCanRevive` `uiUserCanReviveWithItem` `uiUserCanTransferItem` `uiUserCurrentCombatPetAttack` `uiUserCurrentCombatPetDefence` `uiUserCurrentCombatPetPassive` `uiUserCurrentCombatPetRecall` `uiUserCurrentCombatPetRelease` `uiUserCurrentCombatPetReturn` `uiUserExcludeItemTypeForAutoRevive` `uiUserGetAreaPkColor` `uiUserGetCurrentCombatPetData` `uiUserGetCurrentCombatPetInfo` `uiUserGetCurrentNonCombatPetInfo` `uiUserGetDeadPunish` `uiUserGetFollowNpcInfo` `uiUserGetNpcTargetInfo` `uiUserGetRemindConfig` `uiUserGetRemindCount` `uiUserGetSceneResID` `uiUserGetSelfPtr` `uiUserGetTargetDistance` `uiUserGetTargetInfo` `uiUserHelpActiveCapture` `uiUserHelpCloseCapture` `uiUserHelpFindNpcCountByTableId` `uiUserHelpFindNpcObjectIdListByTableId` `uiUserHelpGetCaptureInfo` `uiUserHelpGetCaptureList` `uiUserHelpGetCurrentCaptureId` `uiUserHelpGetDistanceByClassId` `uiUserHelpGetSystemPtr` `uiUserHelpHideNpcHelpHint` `uiUserHelpInteractiveByClassId` `uiUserHelpShowNpcHelpHint` `uiUserHelpShowOneNpcHelpHint` `uiUserHelpShowUiHelpHint` `uiUserHelpShowUiKeyWordHelpHint` `uiUserHelpShowUiTaskItemHelpHint` `uiUserIsDead` `uiUserIsInArena` `uiUserIsInArenaWar` `uiUserIsRide` `uiUserResetCamera` `uiUserRevive` `uiUserReviveWithItem` `uiUserReviveWithMaAn` `uiUserSetTarget` `uiUserToggleAttribute` `uiUserToggleCalendar` `uiUserToggleConnection` `uiUserToggleCrystalShop` `uiUserToggleDungeon` `uiUserToggleGuild` `uiUserToggleItem` `uiUserTogglePointShop` `uiUserToggleSkill` `uiUserToggleStall` `uiUserToggleSystem` `uiUserToggleTask` `uiUserToggleWorldMap` `uiUserTradAgree` `uiUserTradCheckDistance` `uiUserTradGetOtherInfo` `uiUserTradRefuse` `uiUserTradRequest` `uiUserTradRequestEx` `uiUserTradeAddItem` `uiUserTradeCancel` `uiUserTradeConfirm` `uiUserTradeGetItemHintByObjectId` `uiUserTradeGetItemInfoByObjectId` `uiUserTradeGetMyTradeItemList` `uiUserTradeGetOtherTradeItemList` `uiUserTradeGetUserTradeInfo` `uiUserTradeLock` `uiUserTradeRemoveItem` `uiUserTradeSetMoney`

### uiGuild (72)

`uiGuildWar_AddGuildWarMember` `uiGuildWar_DeclareGuildWar` `uiGuildWar_GetCanDeclareGuildList` `uiGuildWar_GetDeclareGuildList` `uiGuildWar_GetDeclareGuildWarMoney` `uiGuildWar_GetGuildWarKillRecord` `uiGuildWar_GetGuildWarMemberInfo` `uiGuildWar_GetGuildWarMemberKillRecord` `uiGuildWar_GetGuildWarMemberKillState` `uiGuildWar_GetGuildWarTopKillRecord` `uiGuildWar_GetGuildWarType` `uiGuildWar_GetLastGuildWarTime` `uiGuildWar_GetNextGuildWarTime` `uiGuildWar_GetTopKillerNum` `uiGuildWar_IsInGuildWarTime` `uiGuildWar_IsOpen` `uiGuildWar_RemoveGuildWarMember` `uiGuildWar_SendCanDeclareGuild` `uiGuildWar_SendDeclareGuildList` `uiGuildWar_SendGuildWarKillRecord` `uiGuildWar_SendGuildWarMemberInfo` `uiGuildWar_SendGuildWarMemberKillRecord` `uiGuildWar_SendGuildWarTopKillRecord` `uiGuildWar_SendGuildWarType` `uiGuildWar_UserEnterDungeon` `uiGuildWar_UserLeaveDungeon` `uiGuild_AddGuildBund` `uiGuild_AddMember` `uiGuild_ChangGuildBankMoney` `uiGuild_ChangeLeader` `uiGuild_CheckApplyGuildWarTime` `uiGuild_CheckCanTransferItem` `uiGuild_CheckItemTimeLimit` `uiGuild_CheckSetOfficial` `uiGuild_CheckUserItemIsValued` `uiGuild_CreateNewGuild` `uiGuild_DelGuildBund` `uiGuild_GetBundGuildsInfo` `uiGuild_GetGuildBankInfo` `uiGuild_GetGuildBankItemByLineCol` `uiGuild_GetGuildBankMaxPageLineCol` `uiGuild_GetGuildBankMoney` `uiGuild_GetGuildData` `uiGuild_GetGuildHistoryData` `uiGuild_GetHouseHoldNameList` `uiGuild_GetMemberHouseHold` `uiGuild_GetMemberInfoByName` `uiGuild_GetRepute` `uiGuild_GetRequestList` `uiGuild_GetSelfAboutRegister` `uiGuild_GetValuedItemTradeTimeLimit` `uiGuild_GuildDataQuery` `uiGuild_InviteFromList` `uiGuild_InviteInTeam` `uiGuild_ItemPutInGuildBank` `uiGuild_NpcDialogCheckDistance` `uiGuild_OfficialToName` `uiGuild_PopPopmenu` `uiGuild_QueryGuildBankHistory` `uiGuild_RegisterPopupUser` `uiGuild_RegisterReqList` `uiGuild_RemoveMember` `uiGuild_ReqFreshRequestList` `uiGuild_SetBulletin` `uiGuild_SetDestroy` `uiGuild_SetHouseHoldName` `uiGuild_SetMemberHouseHold` `uiGuild_SetMemberOfficial` `uiGuild_SetMemberTitle` `uiGuild_TakeOutGuildBankItem` `uiGuild_TakeOutGuildBankItemByCoord` `uiGuild_UnRegisterReqList`

### uiGet (58)

`uiGetAccount` `uiGetAttenuation` `uiGetAutoHintPosition` `uiGetAutoReviveTimeLeft` `uiGetBagItemInfoByTableIndex` `uiGetBagItemInfoByType` `uiGetCanReviveTimeLeft` `uiGetChild` `uiGetCommonPath` `uiGetConfigureEntry` `uiGetCurDrag` `uiGetCurrentPoint` `uiGetCurrentURL` `uiGetDefaultHint` `uiGetDungeonInfo` `uiGetDungeonIsOpen` `uiGetDungeonSetting` `uiGetEctypeInfo` `uiGetEctypeIsOpen` `uiGetEctypeLevRange` `uiGetEctypeSetting` `uiGetEditBoxAutoSizeRect` `uiGetExtraMaanCnt` `uiGetGameCursor` `uiGetGameModelInfo` `uiGetGameViewRect` `uiGetGodGainExp` `uiGetGodGainNp` `uiGetImage` `uiGetItemInfo` `uiGetKeyCode` `uiGetKeyName` `uiGetListBoxItemRect` `uiGetListBoxPickItem` `uiGetMaanAttrib` `uiGetMoneyShowStyle` `uiGetMonthInfo` `uiGetMousePosition` `uiGetMyInfo` `uiGetNowMSecond` `uiGetNowSecond` `uiGetNowTimeString` `uiGetPartyInfo` `uiGetPetDataIdByCurrentSelect` `uiGetPopupMenu` `uiGetRoleName` `uiGetScriptSaveInfo` `uiGetServerLocalTime` `uiGetServerName` `uiGetServerTime` `uiGetSexInfo` `uiGetStoneLevel` `uiGetStringWidth` `uiGetUserCommonConfigEntry` `uiGetUserConfig` `uiGetUserConfigEntry` `uiGetWidgetLocalRect` `uiGetWidgetRect`

### uiSkill (45)

`uiSkillIsSkillActive` `uiSkill_AddLifeSkillLevel` `uiSkill_AddTalentLevelByIndex` `uiSkill_CheckCanUseSkillUi` `uiSkill_DeleteMyLifeSkillByIndex` `uiSkill_ExistSkill` `uiSkill_GetAllAllowSkillInfo` `uiSkill_GetBaseEffectHint` `uiSkill_GetCurrentCombatPetBuffHint` `uiSkill_GetCurrentCombatPetSkillHint` `uiSkill_GetCurrentCombatPetSkillMaskValue` `uiSkill_GetEffectClassInfo` `uiSkill_GetMyEffectHint` `uiSkill_GetMyEffectInfo` `uiSkill_GetMyLifeSkillInfo` `uiSkill_GetMySkillMaskValue` `uiSkill_GetMySkillMaskValueInfo` `uiSkill_GetMySkillRichText` `uiSkill_GetMyTrumpItemInfo` `uiSkill_GetMyTrumpItemRichText` `uiSkill_GetMyTrumpSkillIndexInfo` `uiSkill_GetMyTrumpSkillMaskValue` `uiSkill_GetMyTrumpSkillRichText` `uiSkill_GetSelfSkillInfoByIndex` `uiSkill_GetSkillBaseInfoByIndex` `uiSkill_GetSkillStudyHint` `uiSkill_GetTargetBuffHint` `uiSkill_GetUserEffectHint` `uiSkill_GetWeaponTalentLevelInItem` `uiSkill_IsExcludeLifeSkill` `uiSkill_ItemMaAnGetSkillRichText` `uiSkill_MiscAction` `uiSkill_MurderEx_Use` `uiSkill_NormalAttack` `uiSkill_ReleaseCurrentCombatPetSkill` `uiSkill_ReleaseSkill` `uiSkill_RemoveMyEffect` `uiSkill_RequestStudySkill` `uiSkill_ShowItemFuseUI` `uiSkill_ShowPracticeUI` `uiSkill_Sit` `uiSkill_StringToRichText` `uiSkill_StudySkillStop` `uiSkill_SwitchCurrentCombatPetSkillAutoRelease` `uiSkill_UseTheSkillByIndex`

### uiInterface (43)

`uiInterfaceCancelSettings` `uiInterfaceEnsureSettings` `uiInterfaceGetDefaultConfig` `uiInterfaceGetUserConfig` `uiInterfaceRestore` `uiInterfaceSetAlwaysShowActionBar` `uiInterfaceSetBuySmall` `uiInterfaceSetCalendarSmall` `uiInterfaceSetCombat` `uiInterfaceSetDodgeParryMiss` `uiInterfaceSetDungeonTeamSmall` `uiInterfaceSetEffect` `uiInterfaceSetEffectRemove` `uiInterfaceSetFightInfoFloatType` `uiInterfaceSetFriendSmall` `uiInterfaceSetGuildSmall` `uiInterfaceSetHitPoint` `uiInterfaceSetHpMpLow` `uiInterfaceSetLockActionBar` `uiInterfaceSetMapVisibleRate` `uiInterfaceSetOpenUserFloatFightInfo` `uiInterfaceSetShowBlood` `uiInterfaceSetShowFaction` `uiInterfaceSetShowFactionDuty` `uiInterfaceSetShowHelpPrompt` `uiInterfaceSetShowLeftDownActionBar` `uiInterfaceSetShowLevel` `uiInterfaceSetShowName` `uiInterfaceSetShowNpcBlood` `uiInterfaceSetShowNpcName` `uiInterfaceSetShowPetMasterName` `uiInterfaceSetShowRight1ActionBar` `uiInterfaceSetShowRight2ActionBar` `uiInterfaceSetShowRightDownActionBar` `uiInterfaceSetShowSelfName` `uiInterfaceSetShowSmallPet` `uiInterfaceSetShowTalk` `uiInterfaceSetTargetDamage` `uiInterfaceSetTargetPetDamage` `uiInterfaceSetTeachSmall` `uiInterfaceSetTeamSmall` `uiInterfaceSetTouchSmall` `uiInterfaceSetUse3DHud`

### uiAuction (29)

`uiAuctionBidDiamondCheckPic` `uiAuctionBidItem` `uiAuctionBrowseItem` `uiAuctionGetAuctionInfo` `uiAuctionGetBidDiamondCheckPic` `uiAuctionGetBidItemInfo` `uiAuctionGetBrowseItemInfo` `uiAuctionGetHandlingCharge` `uiAuctionGetItemHintByObjectId` `uiAuctionGetItemInfo` `uiAuctionGetItemInfoByObjectId` `uiAuctionGetSaleCondition` `uiAuctionGetSaleItemInfo` `uiAuctionSaleCancel` `uiAuctionSaleDiamond` `uiAuctionSaleItem` `uiAuctionSetBidEvId` `uiAuctionSetBidPrice` `uiAuctionSetBrowseCanUse` `uiAuctionSetBrowseColor` `uiAuctionSetBrowseItemType` `uiAuctionSetBrowseLevel` `uiAuctionSetBrowseName` `uiAuctionSetBrowsePage` `uiAuctionSetBrowseParty` `uiAuctionSetSaleDiamondIndex` `uiAuctionSetSaleDuration` `uiAuctionSetSaleItemObjectId` `uiAuctionSetSalePrice`

### uiStall (28)

`uiStallAddOtherTalk` `uiStallAddStallItem` `uiStallAddTalk` `uiStallBuyStallItem` `uiStallCheckDistance` `uiStallClear` `uiStallClearTalkList` `uiStallClose` `uiStallCloseOtherStall` `uiStallGetItemHint` `uiStallGetOtherSaleItemInfo` `uiStallGetOtherSaleItemList` `uiStallGetOtherSlogan` `uiStallGetOtherStallOwnerInfo` `uiStallGetOtherTalkList` `uiStallGetSaleItemInfo` `uiStallGetSaleItemList` `uiStallGetSlogan` `uiStallGetStallInfo` `uiStallGetTalkList` `uiStallIsOpen` `uiStallIsStall` `uiStallOpen` `uiStallOtherIsStall` `uiStallRemoveStallItem` `uiStallSetSlogan` `uiStallViewOtherStall` `uiStallViewOtherTalkList`

### uiTask (28)

`uiTaskAcceptTask` `uiTaskActiveLocate` `uiTaskAddTraceTask` `uiTaskCanFinishTask` `uiTaskCancelTask` `uiTaskChangeTaskRate` `uiTaskCheckDistance` `uiTaskClearLocatePoint` `uiTaskFinishTask` `uiTaskGetCanAcceptTaskInfo` `uiTaskGetRewardItemHint` `uiTaskGetRewardItemIndex` `uiTaskGetRewardItemRect` `uiTaskGetSelectedRewardItem` `uiTaskGetTaskDialogNpcInfo` `uiTaskGetTaskInfo` `uiTaskGetTaskList` `uiTaskGetTaskRate` `uiTaskGetTaskTraceInfo` `uiTaskGetTaskTraceTableInfo` `uiTaskGetTraceTaskContent` `uiTaskGetTraceTaskList` `uiTaskHaveTraceTask` `uiTaskIsDoing` `uiTaskIsFinished` `uiTaskRemoveTraceTask` `uiTaskSelectRewardItem` `uiTaskTraceTaskIsTrace`

### uiSchool (26)

`uiSchoolAcceptStudent` `uiSchoolChangeTeacherPoint` `uiSchoolCheckPointChangeDistance` `uiSchoolGetConfig` `uiSchoolGetMySchoolInfo` `uiSchoolGetMySchoolStudentInfo` `uiSchoolGetRegisterSchoolCount` `uiSchoolGetRegisterSchoolInfo` `uiSchoolGetTeacherPointChangeInfo` `uiSchoolGetTeacherSchoolInfo` `uiSchoolGetTeacherSchoolStudentInfo` `uiSchoolInviteStudent` `uiSchoolInviteStudentResponse` `uiSchoolKickStudent` `uiSchoolKickStudentbyItem` `uiSchoolLeaveSchool` `uiSchoolLeaveSchoolbyItem` `uiSchoolRegisterSchool` `uiSchoolReportGrade` `uiSchoolRequestEnterSchool` `uiSchoolShowPopmenuPlayer` `uiSchoolShowTeacherList` `uiSchoolToggleSchool` `uiSchoolUnregisterSchool` `uiSchoolUpdateMySchool` `uiSchoolUpdateTeacherSchool`

### uiConsign (23)

`uiConsignAccept` `uiConsignCanItemDragIn` `uiConsignCancel` `uiConsignDimondCnt` `uiConsignDimondVal` `uiConsignFinish` `uiConsignGetCanConsignList` `uiConsignGetConfig` `uiConsignGetConsignList` `uiConsignGetMyAccConsign` `uiConsignGetReceiveCnt` `uiConsignGetReleaseCnt` `uiConsignGetResult` `uiConsignGetTaskDetailInfo` `uiConsignGetTaskInfo` `uiConsignIsTaskConsign` `uiConsignIsTrace` `uiConsignPrizeOrder` `uiConsignSendConsign` `uiConsignSendConsignDiamond` `uiConsignTaskCanFinish` `uiConsignTrace` `uiConsignViewConsign`

### uiChar (22)

`uiCharCreateCharacter` `uiCharDeleteRole` `uiCharEnterGame` `uiCharGetCurrentCharacterAttributeInfo` `uiCharGetCurrentCharacterInfo` `uiCharGetCurrentRoleIndex` `uiCharGetRoleCount` `uiCharGetRoleInfo` `uiCharGetServerList` `uiCharNextCharacterAttribute` `uiCharPreCharacterAttribute` `uiCharRename` `uiCharSelectCharacter` `uiCharSelectCharacterAttribute` `uiCharSelectRole` `uiCharSendActiveRoleOperator` `uiCharSetRoleDeleteState` `uiCharSetRoleFreezeState` `uiCharStageReturn` `uiCharStartTurnLeft` `uiCharStartTurnRight` `uiCharStopTurn`

### uiBank (21)

`uiBank_ChangeBankMoney` `uiBank_CheckSameBagItemByCoord` `uiBank_FindEmptyCoord` `uiBank_GetBagItemCount` `uiBank_GetBankDefaultLineCol` `uiBank_GetBankItemInfoByLineCol` `uiBank_GetBankMoney` `uiBank_GetBankSystemInfo` `uiBank_GetBankUltraItemInfoByLineCol` `uiBank_GetItemCount` `uiBank_GetUltraBagCount` `uiBank_GetUltraBagEndTime` `uiBank_GetUltraBagMaxCountLineCol` `uiBank_ItemPutInDefaultBank` `uiBank_ItemPutInDefaultBankFromBank` `uiBank_ItemPutInUltraBank` `uiBank_SetBankPass` `uiBank_TakeOutBankItem` `uiBank_TimeGetDate` `uiBank_UltraSelect` `uiBank_ValidBankPass`

### uiChat (21)

`uiChatAddFilter` `uiChatCreateFace` `uiChatDelFilter` `uiChatFindItemRectByTableId` `uiChatGetChannelInfo` `uiChatGetChannelPageInfo` `uiChatGetFaceInfo` `uiChatGetFaceList` `uiChatGetFacePackNum` `uiChatGetFacePackOutDate` `uiChatGetFacePackState` `uiChatGetItemHintByRichItem` `uiChatGetLastChatMessage` `uiChatGetParam` `uiChatGetSendItemCount` `uiChatIsEmptyItem` `uiChatIsValidChannel` `uiChatIsValidChannelPage` `uiChatSendChatMessage` `uiChatSetPrivateName` `uiChatSetSendChannel`

### uiRelation (19)

`uiRelationCanDirectDelete` `uiRelationCheckChangeType` `uiRelationDeleteRelation` `uiRelationGetEffectIDByRelation` `uiRelationGetIntimateRange` `uiRelationGetMyInfo` `uiRelationGetOneRelation` `uiRelationGetRelationTypeLev` `uiRelationGetTypeIntimateRange` `uiRelationGetTypeNameByRelation` `uiRelationGetTypeNameByType` `uiRelationGetTypeRange` `uiRelationRecoverRelation` `uiRelationReqAddIntimate` `uiRelationReqChangeRelationType` `uiRelationReqCreateRelation` `uiRelationReqRefresh` `uiRelationResChangeRelationType` `uiRelationResCreateRelation`

### uiDungeon (18)

`uiDungeonAnswerInvite` `uiDungeonBeginRoom` `uiDungeonChangePos` `uiDungeonChat` `uiDungeonCreateRoom` `uiDungeonEnterMyRoom` `uiDungeonEnterRoom` `uiDungeonInviteOtherPlayer` `uiDungeonKickPlayer` `uiDungeonLeaveRoom` `uiDungeonRank_GetDungeonRankInfo` `uiDungeonRank_GetPVERank` `uiDungeonRank_GetPVPRank` `uiDungeonReady` `uiDungeonRoomDetail` `uiDungeonRoomDetailTeam1` `uiDungeonRoomDetailTeam2` `uiDungeonRoomList`

### uiVideo (18)

`uiVideoCancelSettings` `uiVideoEnsureSettings` `uiVideoGetDefaultConfig` `uiVideoGetDisplayModeCount` `uiVideoGetDisplayModeInfo` `uiVideoGetDisplayModeTable` `uiVideoGetUserConfig` `uiVideoSetCameraDistance` `uiVideoSetCameraLock` `uiVideoSetColorDepth` `uiVideoSetFullScreen` `uiVideoSetRefreshRate` `uiVideoSetResolution` `uiVideoSetScreenUserCount` `uiVideoSetShadowLevel` `uiVideoSetTextureLevel` `uiVideoSetUiScaleActive` `uiVideoSetUiScaleRate`

### uiRank (17)

`uiRankGetDefendEquipHintByRank` `uiRankGetDefendEquipRankData` `uiRankGetGodLevelRankData` `uiRankGetGuildRankData` `uiRankGetLevelRankData` `uiRankGetMainTrumpHintByRank` `uiRankGetMainTrumpRankData` `uiRankGetRankInfo` `uiRankShowPopmenuPlayer` `uiRankToggleRank` `uiRankUpdateDefendEquipRank` `uiRankUpdateGodLevelRank` `uiRankUpdateGuildRank` `uiRankUpdateLevelRank` `uiRankUpdateLevelRankByName` `uiRankUpdateLevelRankByRank` `uiRankUpdateMainTrumpRank`

### uiSet (17)

`uiSetAutoHintPosition` `uiSetCursor` `uiSetDefaultHintWidget` `uiSetEventProcessed` `uiSetGameCursor` `uiSetGenerateItemHint` `uiSetGodPractiseParam` `uiSetImageFlipX` `uiSetImageFlipY` `uiSetImageRenderOffset` `uiSetImageRotateZ` `uiSetImageSourceRect` `uiSetText` `uiSetToModal` `uiSetToTop` `uiSetUserConfig` `uiSetWeaponMirageData`

### uiCity (16)

`uiCityWar_AcceptDefendCity` `uiCityWar_CancelRegisterAttackCity` `uiCityWar_CancelRegisterDefendCity` `uiCityWar_GetCityInfo` `uiCityWar_GetCitys` `uiCityWar_GetGuildLeaderName` `uiCityWar_GetKillRecord` `uiCityWar_GetLastGuildWarTime` `uiCityWar_GetMyGuildName` `uiCityWar_GetNextGuildWarTime` `uiCityWar_IsGuildLeader` `uiCityWar_RegisterAttackCity` `uiCityWar_RegisterDefendCity` `uiCityWar_ReqCityInfo` `uiCityWar_ReqKillRecord` `uiCityWar_SetBundGuild`

### uiEctype (16)

`uiEctypeAnswerInvite` `uiEctypeBeginRoom` `uiEctypeChangePos` `uiEctypeChat` `uiEctypeCreateRoom` `uiEctypeEnterMyRoom` `uiEctypeEnterRoom` `uiEctypeInviteOtherPlayer` `uiEctypeKickPlayer` `uiEctypeLeaveRoom` `uiEctypeReady` `uiEctypeRequestPopmenu` `uiEctypeRoomDetail` `uiEctypeRoomDetailTeam1` `uiEctypeRoomDetailTeam2` `uiEctypeRoomList`

### uiBusiness (15)

`uiBusinessAddBuyItem` `uiBusinessAddSaleItem` `uiBusinessBuy` `uiBusinessCheckBuyDistance` `uiBusinessCheckSaleDistance` `uiBusinessGetCanSaleItems` `uiBusinessGetItemInfo` `uiBusinessGetNpcShopInfo` `uiBusinessGetSaleItemHint` `uiBusinessGetSaleItems` `uiBusinessGetShopItemHint` `uiBusinessGetUserItemInfoByObjectId` `uiBusinessRemoveBuyItem` `uiBusinessRemoveSaleItem` `uiBusinessSale`

### uiLineup (15)

`uiLineup_AgreeOtherJoinCamp` `uiLineup_CampReadyToMatch` `uiLineup_ChangeCampMap` `uiLineup_ChangeCampTactic` `uiLineup_ChangeTeamArms` `uiLineup_CreateCamp` `uiLineup_GetLineupAllCampsInfo` `uiLineup_GetLineupAllMapInfo` `uiLineup_GetLineupClassData` `uiLineup_GetLineupMyCampInfo` `uiLineup_GetLineupPosData` `uiLineup_JoinCamp` `uiLineup_LeaveCamp` `uiLineup_ShowMyCamp` `uiLineup_TeamMove`

### uiMail (14)

`uiMailCanSendItem` `uiMailCanWriteContent` `uiMailDeleteMail` `uiMailDialogCheckDistance` `uiMailGetItem` `uiMailGetItemInfo` `uiMailGetItemObjectIdByWidget` `uiMailGetList` `uiMailGetMail` `uiMailGetMoney` `uiMailGreateHint` `uiMailMailViewMail` `uiMailSendMail` `uiMailSetReaded`

### uiPoint (14)

`uiPointCardCheckDistance` `uiPointCardUsePointCard` `uiPointShopGetCurCrystal` `uiPointShopGetCurFuli` `uiPointShopGetCurPoint` `uiPointShopGetInfo` `uiPointShopGetItemCountInType` `uiPointShopGetItemInfo` `uiPointShopGetTypeCount` `uiPointShopGetTypeInfo` `uiPointShopIsActive` `uiPointShopItemHint` `uiPointShopOnBuy` `uiPointShopSetModelView`

### uiPet (13)

`uiPet_CarryPet` `uiPet_CheckNpcShowUiDistance` `uiPet_FreePet` `uiPet_GetMyCurrentCombatPetPetDataInfo` `uiPet_GetMyCurrentCombatPetSkillInfo` `uiPet_GetMyCurrentCombatPetSkillRichTextByIndex` `uiPet_GetMyPetDataInfo` `uiPet_GetMySmallPetData` `uiPet_GetMySmallPetSkillInfo` `uiPet_GetMySmallPetSkillRichTextByIndex` `uiPet_SavePet` `uiPet_SmallPetAddPoint` `uiPet_SmallPetRename`

### uiWorld (12)

`uiWorldMap_AutoWalk` `uiWorldMap_CheckWorldMapCanShow` `uiWorldMap_ContinentCanAutoWalkById` `uiWorldMap_GetAllContinentInfo` `uiWorldMap_GetAllZoneInfo` `uiWorldMap_GetContinentInfoById` `uiWorldMap_GetCurrentContinentInfo` `uiWorldMap_GetCurrentZoneInfo` `uiWorldMap_GetSelfCurSceneInfo` `uiWorldMap_GetSelfTeamOtherPlayerInfo` `uiWorldMap_GetZoneInfoById` `uiWorldMap_PlayWorldMapSound`

### uiHotkey (11)

`uiHotkeyBindAccount` `uiHotkeyBindRole` `uiHotkeyGetHotkeyCodeInfo` `uiHotkeyGetHotkeyGroupList` `uiHotkeyGetHotkeyInfo` `uiHotkeyGetHotkeyName` `uiHotkeyIsBindRole` `uiHotkeyLoad` `uiHotkeyLoadDefaultSettings` `uiHotkeySave` `uiHotkeySetHotkeyCode`

### uiNpc (10)

`uiNpcDialogCheckDistance` `uiNpcDialogGetNpcInfo` `uiNpcDialogGetNpcInfoByObjectId` `uiNpcDialogGetNpcTableInfo` `uiNpcDialogGetNpcTableInfoByObjectId` `uiNpcGetDataByObjectId` `uiNpcGetInfoByTableId` `uiNpcGetRelatedTaskListByObjectId` `uiNpcGetSpcNpcSurviveInfo` `uiNpcRequestRefreshSpcNpc`

### uiTitle (10)

`uiTitle_CancelCurTitle` `uiTitle_CancelCurTitle_NoBuff` `uiTitle_ChangeCurTitle` `uiTitle_ChangeCurTitle_NoBuff` `uiTitle_GetAllTitleClassInfo` `uiTitle_GetCurTitle` `uiTitle_GetCurTitle_NoBuff` `uiTitle_GetTitleByClassId` `uiTitle_GetTitleInfoById` `uiTitle_TitleToShow`

### uiCalendar (9)

`uiCalendarCreateUserEvent` `uiCalendarDeleteUserEvent` `uiCalendarGetCalendarInfo` `uiCalendarGetEventDetailsTypeInfo` `uiCalendarGetEventIdList` `uiCalendarGetEventInfo` `uiCalendarGetNameList` `uiCalendarGetScheduleData` `uiCalendarSyncEventFromOther`

### uiIs (8)

`uiIsCharacterAllowed` `uiIsCrystalShopOpen` `uiIsEnableDelRole` `uiIsFuliShopOpen` `uiIsKeyPressed` `uiIsSkyCityWeaponMirageOpen` `uiIsSkyCityWingOpen` `uiIsUserHaveCacheAction`

### uiLoot (8)

`uiLootBody_AssignItem` `uiLootBody_CanLoot` `uiLootBody_CancelViewDropItem` `uiLootBody_GetBodyItemInfo` `uiLootBody_GetGoldString` `uiLootBody_GetTeamUserNameList` `uiLootBody_GetViewItemInfo` `uiLootBody_LootOne`

### uiSee (8)

`uiSeeEquipGetCurAppearance` `uiSeeEquipGetCurEquipItemByPart` `uiSeeEquipGetCurEquipModelByPart` `uiSeeEquipGetCurModel` `uiSeeEquipGetDefaultModelByPart` `uiSeeEquipGetEquipParamByPart` `uiSeeEquipGetEquipedItemHintByPart` `uiSeeEquipGetOtherObjectId`

### uiGift (7)

`uiGiftGetGiftStateBagInfoById` `uiGiftGetGiftStateInfoById` `uiGiftGetUserGiftStateInfo` `uiGiftPickBag` `uiGiftPickItem` `uiGiftResGetGiftBagInfoById` `uiGiftResGetGiftItemInfoById`

### uiPve (7)

`uiPveGetBossIdList` `uiPveGetConfig` `uiPveGetRankCount` `uiPveGetRankRecordInfo` `uiPveGetRebornAreaIdList` `uiPveUpdateInfo` `uiPveUpdateRank`

### uiTeam (7)

`uiTeamCanInviteByName` `uiTeamGetCount` `uiTeamGetMemberInfo` `uiTeamGetMemberPetInfo` `uiTeamHaveTeam` `uiTeamInviteByName` `uiTeamIsCaptain`

### uiArea (6)

`uiAreaGetCurrentAreaInfo` `uiAreaGetNearNpcInfo` `uiAreaGetNearNpcList` `uiAreaGetNearPlayerInfo` `uiAreaGetNearPlayerList` `uiAreaRefreshNearPlayerData`

### uiConcentrate (6)

`uiConcentrateCanConcentrate` `uiConcentrateGetData` `uiConcentrateIsOpen` `uiConcentrateStart` `uiConcentrateStop` `uiConcentrateToggleConcentrate`

### uiConnection (6)

`uiConnectionAddConnection` `uiConnectionGetConnectionInfoByEvId` `uiConnectionGetConnectionList` `uiConnectionRemoveConnection` `uiConnectionShowPopmenuPlayer` `uiConnectionShowUiByConnection`

### uiWeapon (6)

`uiWeaponMirage` `uiWeaponMirageDataReq` `uiWeaponMirageGetMaterialCount` `uiWeaponMirageRefresh` `uiWeaponMirageSel` `uiWeaponMirageSelfModel`

### uiAudio (5)

`uiAudioGetDefaultConfig` `uiAudioGetUserConfig` `uiAudioSet3DSound` `uiAudioSetMusicVolumeRate` `uiAudioSetSoundVolumeRate`

### uiFind (5)

`uiFindExVarChangeRate` `uiFindHyperLinkRectInEditBox` `uiFindInputBoxByForm` `uiFindItemRectInTree` `uiFindMessageBoxByForm`

### uiFishing (5)

`uiFishingGetCurDayCnt` `uiFishingGetLevData` `uiFishingGetOneDayMaxCnt` `uiFishingTakeOutFishBait` `uiFishingUseFishBait`

### uiShow (5)

`uiShowPopmenuCurrentCombatPet` `uiShowPopmenuNpc` `uiShowPopmenuPlayer` `uiShowPopmenuTarget` `uiShowPopupMenu`

### uiCreature (4)

`uiCreatureAddAttrEvent` `uiCreatureFindRelVar` `uiCreatureGetDataByObjectId` `uiCreatureIsNpcObjectId`

### uiPeach (4)

`uiPeachGetRegistrationList` `uiPeachRefreshRegistrationList` `uiPeachRegister` `uiPeachUnRegister`

### uiRoll (3)

`uiRollItem_GetItemInfo` `uiRollItem_GetRollItemTimeLimit` `uiRollItem_RollItem`

### uiAnti (2)

`uiAntiRobotAnswer` `uiAntiRobotGetData`

### uiAsk (2)

`uiAskAndAnswer_GetInfo` `uiAskAndAnswer_SendAnswer`

### uiCheck (2)

`uiCheckCanBuyStallItem` `uiCheckCanStallItem`

### uiDebug (2)

`uiDebugShowCreatureAttr` `uiDebugShowMemoryUsed`

### uiFormat (2)

`uiFormatLocalTime` `uiFormatTime`

### uiHelp (2)

`uiHelpGetHelpConfig` `uiHelpGetHelpMenuList`

### uiMessage (2)

`uiMessage` `uiMessageBox`

### uiMini (2)

`uiMiniMapDraw` `uiMiniMapUserMove`

### uiPev (2)

`uiPevGetBossInfo` `uiPevGetRebornAreaInfo`

### uiRequest (2)

`uiRequestExitGame` `uiRequestPopmenu`

### uiRun (2)

`uiRunGetPathInfo` `uiRunIsOpen`

### uiShortcut (2)

`uiShortcutGetData` `uiShortcutSetData`

### uiCan (1)

`uiCanUseGodSystem`

### uiClear (1)

`uiClearDrag`

### uiClient (1)

`uiClientMsg`

### uiConvert (1)

`uiConvertByType`

### uiCopy (1)

`uiCopyText`

### uiCreate (1)

`uiCreateRichText`

### uiDrag (1)

`uiDragOut`

### uiEnable (1)

`uiEnableErrorBox`

### uiError (1)

`uiError`

### uiEscape (1)

`uiEscapeHit`

### uiGetglobal (1)

`uiGetglobal`

### uiInfo (1)

`uiInfo`

### uiInput (1)

`uiInputBox`

### uiLan (1)

`uiLanString`

### uiLogin (1)

`uiLoginDo`

### uiModel (1)

`uiModel_GetModelInfo`

### uiMove (1)

`uiMoveToTop`

### uiMurder (1)

`uiMurder_MurderUserByName`

### uiNet (1)

`uiNetGetData`

### uiOpen (1)

`uiOpenUrl`

### uiPost (1)

`uiPost`

### uiRegister (1)

`uiRegisterEscWidget`

### uiReq (1)

`uiReqSkyCityWeaponMirageOpen`

### uiSelect (1)

`uiSelectServer`

### uiSend (1)

`uiSendTestEvent`

### uiUse (1)

`uiUseGodItemMinLevel`

## Venda pela memória no bot (14/11/2026)

`bot/venda_pela_memoria.py` (mixin de `JanelaDeVenda`, usado por BC e HH):
abre a janela de venda por `npc_shop:sale`, lê a grade em `SaleShopExInfo` e,
num trecho Lua só, lista do slot `sell_start_slot` em diante, vende e fecha. Os
cliques ficaram de reserva.

Medido na rotina:
- conta02 (HH, protegidos 1..2): "4 de 6 listados, bolsa 24 -> 20",
  "3 de 5, 24 -> 21", "2 de 4, 21 -> 19", "0 de 2, 18 -> 18". A proteção
  geométrica vale igual à do clique.
- conta01 (`sell_start_slot` = 1): lista todos ("17 de 17") e a contagem da
  bolsa lida pela memória quase não muda (30 -> 30; uma vez 35 -> 31). Minutos
  depois `uiBusinessGetCanSaleItems` devolveu vazio para a mesma conta. Ainda
  NÃO se sabe se a venda saiu e a contagem da bolsa é que não reflete, ou se
  esses itens não vendem; a venda por clique tinha o mesmo sintoma nessa conta
  ("O Sell falhou 3 vezes seguidas e a bolsa continua com 30 itens"). Conferir
  pelo dinheiro antes e depois (`uiGetMyInfo("Money")`).
- conta01, 15/11/2026, uma passada por venda: `uiBusinessAddSaleItem` para de
  aceitar no 24º ("24 de 44", seis vendas seguidas) e a bolsa caía só 10 por
  venda (60 -> 50). Sobravam até 34 vendáveis e o bot ia para a cave.
  Desde então a venda é em PASSADAS (`MAXIMO_DE_PASSADAS`): cada uma reabre a
  janela, reconta a grade do slot protegido em diante e vende até 24; para
  quando a grade não tem mais vendável (log "Venda pela memória CONFIRMADA")
  ou depois de duas passadas sem a grade diminuir (WARNING "INCOMPLETA" com os
  TableId do que ficou). Validado em 15/11/2026 14:21 na conta01: 33
  vendáveis, passadas de 24, 9 e 0, CONFIRMADA, bolsa 49 -> 30. Os 30 que
  ficam na bolsa não aparecem na grade de venda (o NPC não os compra).
