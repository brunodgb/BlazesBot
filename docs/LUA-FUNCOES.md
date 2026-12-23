# Catálogo das funções do jogo (Talisman Online)

**O que é.** Toda função do cliente que já se achou, usada pelo bot ou não, para
que ninguém tenha de procurar de novo: as 1.045 funções `ui*` da engine que o
Lua da interface enxerga, mais as que aparecem nos scripts do jogo e não estavam
na lista, os comandos GHTTP, as funções de tela (`layWorld_*`), as constantes
Lua e as funções nativas do `client.exe`. Montado em 07/12/2026 a pedido do
usuário ("documente todas as funções do jogo que encontrar, até as que não
usamos"), cada ficha conferida contra a fonte por um segundo leitor.

**Como ler a ficha.**
- `?` = nenhuma fonte mostra. Não chute: descubra com a sonda `escuta` (a
  própria interface chama com os argumentos certos) antes de chamar à mão.
- "(pelo nome)" = o que faz foi deduzido só do nome. Não é fato.
- **efeito**: `lê` ou `AGE` (muda algo no jogo ou no servidor). `⚠ derrubou` =
  já derrubou a conexão ou o cliente (`docs/LUA-DO-CLIENTE.md`, seções de erro).
  Para funções `(pelo nome)`, o efeito também é dedução pelo prefixo
  (Get/Is/Check/Can = lê).
- **prova**, da mais forte à mais fraca: `medido` (retorno real anotado em
  `docs/LUA-DO-CLIENTE.md` ou `docs/decisoes/`), `bot` (usada pelo nosso
  código), `WBOT`, `Fausto` (usada por esses bots, que rodam em produção),
  `tela` (só citada nos scripts compilados da interface, em
  `D:\Versoes do Bot\TalismanOnline-scripts`), `nome` (só o nome existe).
- **onde**: script da interface que a cita e/ou o `arquivo:linha` mais forte
  (caminhos relativos a `D:\Versoes do Bot\`).

**Regras que valem para usar qualquer uma** (`docs/LUA-DO-CLIENTE.md`):
função C (`ui*`, método de widget) só com o TIPO de argumento já visto
funcionando, porque argumento errado mata o cliente e o `pcall` não segura;
para AGIR, prefira a função da própria tela ou um GHTTP já medido.

**Manutenção.** Função medida ou posta em uso: atualize a ficha aqui (prova,
assinatura, retorno) no mesmo passo, além da tabela de retornos de
`docs/LUA-DO-CLIENTE.md`. Endereço nativo: a fonte oficial é
`docs/PONTEIROS.md`; aqui fica a cópia de consulta. O levantamento se refaz
com uma varredura por `ui[A-Z]...` em WBOT, FaustoBot, `blazesbot/`, `docs/` e
nos scripts extraídos do `data.evp`.

**Números (07/12/2026).** 1.068 funções `ui*` com ficha (1.045 da lista ao
vivo + 23 citadas nos scripts do jogo fora dela); 892 citadas por alguma tela
do jogo; ~170 com assinatura vista em alguma fonte; o resto com `?`.

## Índice

- [Parte 1 — o que não é `ui*`](#parte-1--o-que-não-é-ui) (GHTTP, telas, constantes, nativas)
- [Parte 2 — funções `ui*` por família](#parte-2--funções-ui-por-família)

## Parte 1 — o que não é `ui*`

### 1. Comandos GHTTP (`Nome:valor?args`)

**Como mandar.** Três caminhos, mesmo efeito:
- Python: `ClientGate.send_command(texto, ctx=)` chama `sendGhttp(gameClient, texto)` (nativa 0x0074C170).
- Lua: `uiPost(link)`, link SEM o prefixo `String:` (é o que o clique no diálogo faz).
- Diálogo aberto: `layWorld_frmDialogerEx_edtdialogerTest_OnHyperLink(editbox, 0, link)` (WBOT).

Regras do texto (FaustoBot `ClientGate.SendCommand`): precisa de `:`, até 100 caracteres, o `?` (se houver) depois do `:`. O link vem do `hlink="String:<comando>"` do texto rico do diálogo (`&amp;` vira `&`). Sem o NPC "falado" o servidor pode recusar (WBOT 32_caverun) e o WBOT avisa que mandar sem diálogo aberto "pode desconectar"; o BlazesBot manda direto por `send_command` com `Interact` antes onde precisa.

| item | forma de chamar | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|
| `RequestIntoEctype` | `RequestIntoEctype:cave?id=N` (WBOT usa a forma curta `RequestIntoEctype?id=<cena>`). Ids medidos no BlazesBot: HH 3, BC 8, PCP 45. Ids só do Fausto/WBOT (não medidos aqui, `core/cave_ids.py`): LW 10, SSC 15, CWC 18. Lista completa do RaaskiBot/Fausto (`CaveEnter.Caves`, tabela 0x00C6CC2C do RaaskiBot): SC 2, HH 3, FP 4, RC 5, LC 6, TC 7, BC 8, LW 10, SSS 13, SSC 15, SFC 16, CWC 18, BV 19, ECC 20, MW 22, DS 23, PL 30, DR 33, PRS 34, WP 44, PCP 45, MMC 73, SP 74. O WBOT/`core/dados_do_mundo.ENTRADAS_DE_CAVE` (29 caves, gerado do WBOT, não medido) traz o NPC de entrada de cada uma | Pede entrada na cave/instância N. O bot faz `Interact` no NPC e repete o pedido até chegar (o Fausto repete a cada 20 ms até o personagem ficar a 101 m ou mais de onde estava) | AGE ⚠ derrubou: cada pedido RECUSADO ("Scenario just reached maximum amount limit") vaza ~0,6 a 1 KB no cliente 32 bits e o `client.exe` caiu aos ~2 GB em 14/11/2026 (conta02 e conta01, dumps; a cadência de cada queda não está anotada). O teste controlado de vazamento rodou a 61/s. Pedido para `id=999` e `Foo:bar` não vazam. Teto físico pelo `send_command`: 1 pedido por quadro (~60/s a 60 FPS). Desde 11/12/2026 a `Rajada` manda N pelo `uiPost` no mesmo quadro, alvo 120/s em toda cave, com a reciclagem do chat. WBOT: mandar o link sem diálogo aberto "pode desconectar" | medido (HH, BC, PCP: `pcp.md` l.622 entrou por comando); LW/SSC/CWC: Fausto | `docs\decisoes\clientgate-continuar-daqui.md` (seção 1), `hh.md` l.3229; `bot/pedido_de_entrada.py` l.156, `core/cave_ids.py`; Fausto `NpcCommands.cs`, `CaveEnter.cs` |
| `RequestLeaveEctype` | `RequestLeaveEctype:cave?id=N` (BC 8, HH 3, PCP 45; WBOT: `RequestLeaveEctype?id=<cena>`) | Tira o personagem da cave de onde estiver, sem NPC, sem diálogo, inclusive em batalha | AGE | medido (HH conta01: porta em < 0,4 s, retorno True; BC na rotina). PCP 45: a nota de 13/11/2026 diz "ainda não rodou"; `pcp.md` l.623 anota depois "saída por comando em 0,5 s". Em batalha (HH): `hh.md` l.3438, de (385,175) à porta em < 0,4 s | `docs\decisoes\client-gate-analisar.md` l.155-180; `bot/pedido_de_entrada.py` l.126, `bot/hh/mob_ocioso.py` |
| `traffic:Station` | `traffic:Station?from=A&to=B` (ids de estação) | Teleporta pela estação de um NPC de transporte (Fay, Panda, Altar). Depois do `interact` no NPC; o diálogo fecha sozinho. WBOT: o link só vai com o diálogo aberto, pelo tratador do clique (comentário v1.142). O "par existe e <= 10 da estação" que aparece nas notas do WBOT é regra do SIMULADOR dele (`08-testes` l.87), não medida no jogo; a distância medida aqui foi 1,4 u (Panda) e 1-2 u (voltas) | AGE | medido: 56->57 (Panda de Moon Dragon Village, Stone City -> MDV em < 2 s), 27->28 (Altar da BC), 32->29 (Fay Stone City -> Ghost Din), voltas 75->32 e 31->32. Lidos do diálogo da Fay de Stone City (27/11/2026, não todos viajados): 32->13 Sky Village, 14 Sand Village, 15 Ancient Laurel Ground, 24 Whorl Mountain, 25 Snow Village, 26 Vast Mountain, 29 Ghost Din Woods, 30 Star Town, 31 Clear Water Dam, 75 West Suburb of Stone City, 77 Beauty Village, 90 Arm Broken Bluff. Fay de West Suburb: 75->32, 75->77. Fay de Clear Water Dam: 31->30, 31->32 | `docs\LUA-DO-CLIENTE.md` l.173-222; `core/stone_city.py` l.93-101; `bot/pcp/mapa_pcp.py`; Fausto `NpcCommands.cs` (57->31, 57->56, 57->71 Black Iron, 68->69 Floating Soul da sala 1 do CWC -> Butcher Hell, lido na memória em 10/11/2026; 57->71 também lido do diálogo da Fay de MDV; 32->15 Laurel). WBOT: grafo de estações com nível mínimo/máximo e preço em `WBOT_LINHAS`/`WBOT_ESTACOES` (`07-time-follow-viagem.md` l.45-46, dado de referência) |
| `busline:line?id=N` | `busline:line?id=N` | Linha de ônibus/voo. NÃO precisa de `interact` e NÃO salta: o personagem viaja (~15 u/s, 37 a 63 s) | AGE | medido (rota do PCP, conta02 27/11/2026, posição conferida): 18 Dolphin Administrator -> Peace Island; 1 Flying Administrator (Peace Island) -> South Rock; 8 Flying Administrator (South Rock) -> Cloud Island. Lidas, não viajadas: South Rock -> Birdie 2, Bull 3, Peace 9, Coconut 15; Peace -> MDV 17; Cloud -> South Rock 16 | `docs\LUA-DO-CLIENTE.md` l.215-222; `bot/pcp/mapa_pcp.py` l.262; Fausto `NpcCommands.cs` |
| `task:TryAccept` | `task:TryAccept?id=Q&npc=<ObjectId do NPC>` (`id=Q` só, no WBOT) | Abre a janela da quest (`frmTaskEx`, `TaskID`=Q, `DailogID`=`EV_TASK_DLG_TRYACCEPT`). NÃO aceita sozinho: o aceite é `layWorld_frmTaskEx_btAction_OnLClick` (seção 2) | AGE. ⚠ derrubou só pelo caminho Lua: WBOT diz que aceitar por `uiPost`/`uiTaskAcceptTask` derruba o cliente no oficial; BlazesBot mediu `uiTaskAcceptTask(2791)` derrubando a conexão (22/11/2026). Por `send_command` depois do `interact` o TryAccept abriu a janela sem queda. WBOT: o `TryAccept` com o objeto do NPC SEM diálogo aberto também derrubava (v1.31, retirado; `05-quests.md` l.282); o WBOT aceita por clique real no `btAction` | medido | `docs\LUA-DO-CLIENTE.md` l.160-190; `bot/dialogo_pela_memoria.py` l.268; ids: Hollow 2791, LW 2790, Super Skill 2542, Hero Badge 2612 (npc 1053350), coragem 2809 |
| `task:TryFinish` | `task:TryFinish?id=Q&npc=<ObjectId>` | Abre a janela de entrega ("Accomplish", demora ~0,8 s para desenhar). Entrega confirmada pela lista de quests em 1,4 s | AGE | medido (conta01 28/11/2026: 2809 e 2791; escuta da conta01 04/12/2026 pegou TryAccept e TryFinish da 2612) | `docs\LUA-DO-CLIENTE.md` l.190-200; `bot/dialogo_pela_memoria.py` |
| `task:locate` | `task:locate?px=<x>&py=<y>&hint=<npc>&mapid=<m>` (WBOT cita `&npcid=&taskid=` em alguns textos; o BlazesBot mediu que o texto de `uiTaskGetCanAcceptTaskInfo` NÃO traz `taskid`/`npcid`) | Link de "ir até" dentro do texto das quests. Uso real: `uiTaskActiveLocate(cena,x,y,hint)` = "auto path" | lê o destino; o clique/`uiTaskActiveLocate` AGE (anda; assinatura `(cena,x,y,hint)` só no WBOT) | medido só como TEXTO (07/12/2026, 0 ocorrências de taskid); uso como comando: WBOT | `docs\LUA-DO-CLIENTE.md` l.298-301; `WBOT\Descobertas\02-api-do-jogo.md` l.184; `05-quests.md` l.428 |
| `npc_shop:buy` | `npc_shop:buy?owner_table_id=<TableId do NPC>&owner_object_id=<ObjectId>` | Abre a janela de compra do NPC (`frmNpcShopEx`) sem interact e sem diálogo | AGE (abre janela) | medido (Roaming Apothecary 4653, 14/11/2026). Rich Man 102 e Immortal Lee 4755: Fausto | `docs\LUA-DO-CLIENTE.md` l.131-137; `bot/compra_pela_memoria.py` l.83; Fausto `NpcCommands.cs` |
| `npc_shop:sale` | `npc_shop:sale?owner_table_id=T&owner_object_id=N` | Abre a janela de VENDA (`frmSaleShopEx`) | AGE (abre janela) | medido (venda pela memória na conta01; alcance medido em 21/11/2026 com `uiBusinessCheckSaleDistance`: a janela abre de 5,0 a 8,5 u do Rich Man, não a 10,0 e 12,5 u, e a 12,5 u o comando é ACEITO mas a janela não abre; `venda.md` l.1039) | `bot/venda_pela_memoria.py` l.85; `docs\LUA-DO-CLIENTE.md` l.137 |
| `NpcDialog:duel` | `NpcDialog:duel?npc=<ObjectId>` | Duelo com NPC (Souls do CWC "Yes!"; quests de duelo do WBOT, ex. 507, 559, 1428-1432) | AGE | medido na CWC (19/12/2026): o mesmo link serve para entrar (Soul of X Guardian) e para sair (Floating Soul da sala), 5 salas de 5, 0,6-0,8 s cada; também Fausto (`NpcCommands.cs`) e WBOT (`WBOT_QDUELO`, quests não medidas) | `WBOT\Descobertas\05-quests.md` l.238; Fausto `NpcCommands.cs` l.42-48 |
| `NpcDialog:Step2`, `NpcDialog:Ready` | links do diálogo de chefe de rota de cave (Snake Cave etc.) | "Falar" com o chefe que só nasce/vira inimigo depois da fala (`Ready` = falar com chefe) | AGE | WBOT | `WBOT\Descobertas\06-caves.md` l.116; `02-api-do-jogo.md` l.83 |
| `NpcDialog:traffic1`, `:pilar`, `:pilar2`, `:chuansong` | links de transporte preferidos do diálogo (o 1º com "traffic"/"station" na falta) | Abre a opção de transporte do NPC (o destino vem em `traffic:Station`) | AGE (pelo nome) | WBOT | `WBOT\Descobertas\05-quests.md` l.108 |
| `guildterrenter` / `guildterrleave` | `guildterrenter:NA?NA=0` e `guildterrleave:NA?NA=0` (NPC Janitor of Guild Demesne, npc 4566 / 4567) | Entrar/sair do território da guilda: cena 1 (244,-477) -> 9; cena 9 (336,101) -> 1 | AGE | WBOT (rota fixa `WBOT_ROTAS_NPC`) | `WBOT\Descobertas\07-time-follow-viagem.md` l.29 |

---

### 2. Funções de tela (`layWorld_*` e afins) e métodos de widget

**Funções globais de tela.** Toda janela `frmX` tem `layWorld_frmX_<botão>`; chamar uma é "clicar o botão" sem tela. Padrão do Fausto (`ClickButton(frame, button)`): confere que `layWorld.<frame>` está visível, chama `layWorld_<frame>_<button>(nil)` e confere que fechou. O `self` de handlers `_OnLClick` é o widget (ex. `uiGetglobal("layWorld.frmTaskEx.btAction")`).

| item | forma de chamar | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|
| `layWorld_frmTaskEx_btAction_OnLClick` | `layWorld_frmTaskEx_btAction_OnLClick(uiGetglobal("layWorld.frmTaskEx.btAction"))` com a janela da quest aberta | Aperta o botão de ação da quest (aceitar). A janela continua visível: esconder depois | AGE | medido (2791 entrou na lista em < 1 s) | `docs\LUA-DO-CLIENTE.md` l.183; `bot/dialogo_pela_memoria.py` l.168 |
| `layWorld_frmNpcShopEx_btnCustom_OnRClick` | `layWorld_frmNpcShopEx_btnCustom_OnRClick(b)`, `b = uiGetglobal("layWorld.frmNpcShopEx.btnCustomK")` (K-ésimo item da loja; `:Get("COUNT")` = K-1, `:Get("TYPE")` = "Normal"); N chamadas = N unidades | Marca/compra 1 unidade do item (clique direito) | AGE | medido (1 compra de Healing Potion lvl 8 = 525 bound e 5 poções; 12 de uma vez = 6.300) | `docs\LUA-DO-CLIENTE.md` l.139-149; `bot/compra_pela_memoria.py` l.58 |
| `layWorld_frmNpcShopEx_btBuy` | `layWorld_frmNpcShopEx_btBuy(nil)` | Confirma a compra e fecha a loja | AGE | medido | idem |
| `layWorld_frmSaleShopEx_btCancel` | `layWorld_frmSaleShopEx_btCancel(nil)` | Cancela/fecha a janela de venda (usado no fim da venda pela memória) | AGE (fecha janela) | bot | `bot/venda_pela_memoria.py` l.78, 107 |
| `layWorld_frmSaleShopEx_btSell` | `ClickButton("frmSaleShopEx","btSell")` = `layWorld_frmSaleShopEx_btSell(nil)` | Vende o que está na lista (botão Sell) | AGE (pelo nome do botão) | Fausto (`RichMan.cs` l.264) | Fausto `ClientGate.cs` l.386 |
| `layWorld_frmDialogerEx_edtdialogerTest_OnHyperLink` | `layWorld_frmDialogerEx_edtdialogerTest_OnHyperLink(ed, 0, link)`, `ed = SAPI.GetChild(uiGetglobal("layWorld.frmDialogerEx"),"edtdialogerTest")`, pcall, com o diálogo aberto | Clica um link do diálogo pelo tratador do jogo (transporte, entrar/sair de cave, aceitar). Também EMBRULHADO pelo WBOT só para log | AGE | WBOT (30_cave, 32_caverun, 41_follow, 42_viagem). BlazesBot não usa | `WBOT\Descobertas\02-api-do-jogo.md` l.191 |
| `layWorld_frmDialogerEx_OnEvent` | embrulhar a global guardando os argumentos; o 3º argumento é `{1=id do NPC, 2=texto rico XML}`; restaurar a original no fim | Entrega o texto do diálogo com os `hlink="String:<GHTTP>"` de cada opção, sem clique | lê (o embrulho é só Lua) | medido (Fay de Stone City, conta16, 27/11/2026) | `docs\LUA-DO-CLIENTE.md` l.202-211; `core/stone_city.py` l.92 |
| `layWorld_frmLootBodyEx_btPickAll_OnLClick` | `layWorld_frmLootBodyEx_btPickAll_OnLClick(btPickAll)` (pcall) | "Pegar tudo" do corpo | AGE | WBOT (23_quest_extras l.386) | `WBOT\Descobertas\02-api-do-jogo.md` l.202 |
| `frmHelpPromptEx_TemplateBtnMinRemind_OnLClick` | `frmHelpPromptEx_TemplateBtnMinRemind_OnLClick(uiGetglobal('layWorld.lbMinRemindGroup.btMinRemind1'))` | Abre a caixa do convite pelo "!" (o lembrete sai da lista). Não tem o prefixo `layWorld_` | AGE | medido (conta14/2, 26/11/2026) | `docs\LUA-DO-CLIENTE.md` l.71 |
| `___laySystem__MessageBox__Ok_OnLClick` -> `Theme_MessageBox_Ok_OnLClick(self)` | internamente `uiFindMessageBoxByForm(SAPI.GetParent(self))` e `SAPI.CallWidgetCallBackFunction(caixa,"Ok")` | Ok da caixa de mensagem. NÃO funciona por Lua na caixa do convite (criada pela engine, sem callback Lua; o frame tem nome numérico dinâmico e o filho Ok não se acha por `SAPI.GetChild`) | tentativa falhou; o aceite vai pela nativa `team_agree` (seção 4) | medido | `docs\LUA-DO-CLIENTE.md` l.75-86 |
| `Shortcut_TemplateShortcutShortcutButton_Process` | `Shortcut_TemplateShortcutShortcutButton_Process(botão, emSi)`; botão = `SAPI.GetChild(grupo,"btShortcut"..i)` de `layWorld.frmSystemButtonEx.MainBarShortcutGroup1..3` (o visível) ou `layWorld.ShortcutGroup1..4`. `emSi`: a Fay passa "é em mim mesmo", a montaria passa `true`, `WBOT_Usar` repassa o que recebe | Aperta um botão da barra de atalhos (skill/poção/montaria) pelo mesmo caminho da tecla; cuida de alvo, recarga e item. É a função do `shortcut_ex.lua` do jogo | AGE | WBOT (02_movimento, 10_caca, 12_fay). Zero uso no BlazesBot | `WBOT\Descobertas\02-api-do-jogo.md` l.185 |
| `Local_Item_UseItemDispatcher:Use` | `Local_Item_UseItemDispatcher:Use(objectId[, false])` (objeto global, não `ui*`; pcall) | Usa item da bolsa por ObjectId sem tecla nem clique (reequipar talismã; item de quest) | AGE | WBOT (13_enc l.281, 20_quest l.1502). Zero uso no BlazesBot (o bot usa `uiItemReleaseItem`) | `WBOT\Descobertas\02-api-do-jogo.md` l.213 |
| `Local_Skill_UseSkillDispatcher:IsProcessing` / `:Target` | `:IsProcessing()` -> boolean; `:Target(objectId)` | Skill que abre o cursor de alvo: depois do `Shortcut_...Process`, se `IsProcessing()`, `:Target(id)` conclui a conjuração no companheiro (Fada do WBOT) | lê / AGE | WBOT (12_fay l.158-165) | `WBOT\Descobertas\02-api-do-jogo.md` l.214 |
| `TemplateChatChannelPage_OnEvent_ChatReceived` | tratador de evento de cada aba de chat; argumentos `(aba, {7})` (7 = canal de sistema) | Recebe a mensagem de chat. O TEXTO não passa pelo Lua (montado no nativo). Medido com 613 tratadores `layWorld_*_OnEvent*` embrulhados: 6 chamadas por pedido de entrada recusado (uma por aba) | lê (embrulho) | medido (15/11/2026) | `docs\decisoes\clientgate-continuar-daqui.md` l.60-100 |
| `layWorld_wtLayerChatEx_frmChatInput_ebInput_OnUpdateText` (e variante `layWorld_wtChatEx_...`) | global embrulhada pelo WBOT | Entrada do chat: o WBOT trata `-wbot`, `-bot`, `-interface` para não irem ao servidor | AGE (só Lua) | WBOT (00_base l.291) | `WBOT\Descobertas\02-api-do-jogo.md` l.310 |
| `layWorld_frmWorldMapEx_ToggleWorldMap` | global embrulhada pelo WBOT (tecla M) | Abre/fecha o mapa; na cave o jogo não o abre sem imagem, o WBOT força | AGE (só Lua) | WBOT (52_mapa l.233) | `WBOT\wbot-main\wbot\src\52_mapa.lua` |
| `layWorld_frmMapEx_lbUserPos_OnUpdate` | global embrulhada por ~60 quadros no login do WBOT | Chamada pelo jogo a todo quadro no mundo; serve de gancho de "entrei no mundo" | AGE (só Lua) | WBOT (frm_wbot_fila.lua) | `WBOT\Descobertas\01-arquitetura-e-ciclo.md` l.236 |
| `layWorld_wtWBotTick_OnUpdate` | tratador `OnUpdate` do widget do próprio WBOT | Tick do WBOT dentro do jogo | só WBOT | WBOT | `WBOT\Descobertas\01-arquitetura-e-ciclo.md` |
| `lay_select_character2` | NÃO é função: é o nome da tela de personagens (layer). Plaquinha na tela -> índice da lista: Center 0, Right 1, Left 2 (o comentário do WBOT; MEDIDO 07/12/2026 na conta17 com 3 personagens, clicando cada plaquinha e lendo `uiCharGetCurrentRoleIndex()`, igual partindo da seleção 0, 1 e 2) | medido, bot | lê | `core/login_pelo_lua.INDICE_DA_POSICAO`; WBOT | `WBOT\v2.100\ui\frm_wbot_fila.lua` l.11 |

**Caminhos de widget (`uiGetglobal("<caminho>")`) citados.**

| widget | uso | prova | onde |
|---|---|---|---|
| `layWorld.frmItemEx` | bolsa: `:getVisible()`, `:Show()`/`:Hide()` | medido (seis janelas na conta16 e com a tecla da bolsa) | `core/janelas_da_ui.py` l.106-122; `bot/deletador.py` |
| `layWorld.frmNpcShopEx` (+ `.btnCustomK`) | loja aberta: `:getVisible()`, `:Get("NpcObjectId")`, `:Get("NpcId")`, `:Hide()` | medido | `docs\LUA-DO-CLIENTE.md` l.118; `bot/compra_pela_memoria.py` |
| `layWorld.frmSaleShopEx` (+ `.btSell`) | janela de venda: `:getVisible()` | bot | `bot/venda_pela_memoria.py` l.63 |
| `layWorld.frmTaskEx` (+ `.btAction`, `.edtTest`) | `:getVisible()`, `:Get("TaskID")`, `:Get("DailogID")`, `:Hide()`; `edtTest` é lido pela MEMÓRIA (std::string, 3ª linha = requisição da quest) | medido / bot | `bot/dialogo_pela_memoria.py` l.166-175; `core/janela_de_quest.py` |
| `layWorld.frmDialogerEx` (+ `.edtdialogerTest`) | diálogo de NPC: `:getVisible()`, `:Hide()`; `:Get("NpcWord")` voltou vazio | medido | `docs\LUA-DO-CLIENTE.md` l.187 |
| `layWorld.lbMinRemindGroup.btMinRemind1` | o "!" do convite: `:getVisible()` = true com convite | medido (26/11/2026) | `docs\LUA-DO-CLIENTE.md` l.70 |
| `layWorld.frmLootBodyEx` (+ `.btPickAll`) | janela de loot do corpo: `:getVisible()` | Fausto (PcpBot l.1334) / WBOT | idem |
| `layWorld.lbLayerRollItem.frmRollItem1..10` | janelas de rolagem (dice) de item: `:getVisible()`. O botão de rolar liga `bRoll` e esconde a janela; o `OnHide` é que manda `uiRollItem_RollItem`. `bot/pick_mode.rolar_os_dados` aperta o botão; aceito ao vivo sem janela aberta, rolagem de item de verdade não vista (19/12/2026) | Fausto (PcpBot l.1269) | Fausto `PcpBot.cs` |
| `layWorld.frmWorldMapEx` | mapa grande: `:getVisible()`; o BlazesBot lê o objeto na memória (`core/mapa_grande.py`) | bot | `core/mapa_grande.py` l.85 |
| `layWorld.frmAllEx` (+ `.frmAction`) | janela-mãe ("C"); aba Act onde o WBOT põe botões. O Lua não cria widget DENTRO dela | WBOT | `WBOT\Descobertas\01-arquitetura-e-ciclo.md` l.185 |
| `layWorld.frmSystemButtonEx.MainBarShortcutGroup1..3` / `layWorld.ShortcutGroup1..4` (+ `.btShortcutN`) | barras de atalho; o 1º grupo visível é o ativo; tecla 0 = botão 10 | WBOT | `WBOT\Descobertas\04-personagem-combate-loot.md` l.198-199 |
| `layWorld.frmChatChannelMain`, `layWorld.frmChannel`, `layWorld.frmChatChannelPage1.ebDisplay` | chat: `ebDisplay` tem `getLineCount`, `RemoveLine`, `RemoveAllLines`; guarda ~500 linhas. Esvaziar NÃO libera a memória do vazamento (reprovado) | medido | `docs\decisoes\clientgate-continuar-daqui.md` l.70-96 |
| `layWorld.frmTeamEx.frmMember1` | painel do 1º membro do time. Fausto: o controle usa o mesmo bit "visível" das flags quando há time (0x4187/0x4186), lido pela MEMÓRIA, não pelo Lua | Fausto (nota de engenharia reversa) | `FaustoBot\docs\engenharia-reversa.md` l.59 |
| `layWorld.lbReleaseProgressEx` | nome de uma janela da interface. O BlazesBot a cita só como EXEMPLO de nome de layout achado na memória (+0x20C do objeto da janela, vtable 0xF33CC4); uso real: ? (o "barra de canalização" é suposição pelo nome) | nome | `docs\decisoes\memoria-primeiro.md` l.231 |
| `laySelectChar.frmGameWatting` (+ `.lbWaitNumber`) | fila do servidor: `:getVisible()` = `true` na fila; `lbWaitNumber:getText()` = posição como texto (`"76"`, medido 07/12/2026 na conta17 em fila da Ruby Lotus; o `lua_value` lê direto, sem a busca binária do Fausto). Na fila `uiCharGetRoleCount(true)` = 0 | medido | `core/login_pelo_lua.py`; Fausto `LoginBot.Client.cs` l.326 |
| `laySelectChar.lbLayerSelectChar`, `...1`, `...2` (+ `.frmPin`) | PIN visível na tela de personagens | bot | `core/login_pelo_lua.py` l.28-40 |
| `laySelectChar.lbLayerSelectChar2.frServies.lstServers` | lista de servidores: `getLineCount()` = 6, `getLineItemText(i, 0)` = nome, `(i, 1)` = status (`"Online"`), `(i, 2)` = `"[ + + + ]"`, `(i, 3)` vazio; `getSelectLine()` = linha marcada (base 0); `SetSelect(i)` marca (a imagem vê o realce na mesma linha). Medido 07/12/2026; USADO na escolha do servidor do login | medido, bot | `core/login_pelo_lua.py` (`escolher_servidor`); `lay_select_character.lua` |
| `layLogin.frmLogin.edtUsername` | usuário do login: `:SetText(txt)`. O Fausto roda esse Lua com `outOfGame: true` (não confere o `local_user`, que vale 0 fora do mundo); `lstServers:getLineCount()` idem | Fausto | `LoginBot.Client.cs` l.207 |
| `layLogin`, `laySelectChar`, `layWorld`, `layLogin.frmLogin`, `laySelectChar.lbLayerSelectChar`, `laySelectChar.lbLayerSelectChar2` | `uiGetglobal(n):getVisible()` responde fora do mundo. Na fila: `laySelectChar` e `lbLayerSelectChar2` `true`, os outros `false` (07/12/2026). O `lbLayerSelectChar2` fica visível também na fila, então sozinho não prova a lista de servidores | medido | scratchpad do teste |
| `laySelectChar_lbLayerSelectChar_frServies_btServiesOk_OnLClick` | o Ok da lista de servidores, global da tela (constante de `lay_select_character.lua`). NÃO usado: o handler pode depender do `this` do evento; o Ok segue por clique | tela | `lay_select_character.lua` |
| `layWorld.frmWBot`, `frmWBotAct`, `frmWBotMapa`, `wtWBotTick` | janelas e widget do PRÓPRIO WBOT (criados por XML injetado) | WBOT | `WBOT\v2.100\ui\frm_wbot.lua` |

**Métodos de widget usados.**

| método | forma de chamar | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|
| `getVisible` | `w:getVisible()` | janela na tela? (`true`/`false`); responde com o cliente minimizado | lê | medido | `docs\LUA-DO-CLIENTE.md` l.45 |
| `Show` / `Hide` | `w:Show()`, `w:Hide()` | abre/fecha a janela. Abrir faz a tela chamar as getters dela (útil na escuta) | AGE | medido (`:Show()`/`:Hide()` em seis janelas) | `docs\LUA-DO-CLIENTE.md` l.270; `bot/dialogo_pela_memoria.py` l.166 |
| `Get` | `w:Get("TaskID")`, `w:Get("NpcObjectId")`, `w:Get("COUNT")`, `w:Get(EV_UI_SHORTCUT_CLASSID_KEY)` | lê um campo do widget | lê | medido (TaskID, NpcObjectId, NpcId, COUNT, TYPE); `NpcWord` voltou vazio | `docs\LUA-DO-CLIENTE.md` l.118, 145 |
| `Set` | `w:Set(?)`: não achei a ocorrência citada nas fontes (grep `:Set(` em docs, bot e fontes do WBOT: 0 casos); assinatura ? | ? | ? | nome | ? |
| `getText` | `w:getText()` | texto do widget (ex.: nº da fila) | lê | Fausto / WBOT | `LoginBot.Client.cs` l.326 |
| `getSelectLine` | `lista:getSelectLine()` | linha marcada da lista, base 0 (`0` com a Ruby Lotus marcada, `5` com a Light in the Darkness) | lê | medido | `core/login_pelo_lua.py`; `lay_select_character.lua` |
| `getLineCount` / `getLineItemText` | `lista:getLineCount()`, `lista:getLineItemText(linha, coluna)` | quantas linhas; texto da célula (base 0 nas duas) | lê | medido | `core/login_pelo_lua.py` |
| `SetSelect` | `lista:SetSelect(linha)` | marca a linha (o realce aparece na tela) | AGE | medido | `core/login_pelo_lua.py`; Fausto `LoginBot.Client.cs` l.116 |
| `SetText` | `w:SetText(txt)` | escreve texto (campo de login; no WBOT, na própria interface) | AGE | Fausto / WBOT | `LoginBot.Client.cs` l.207 |
| `getLine` / `getLineCount` | `editbox:getLine(0)`; `lista:getLineCount()` | linha de um editbox (a "linha" que `uiChatSendChatMessage` pede); nº de linhas | lê | WBOT / Fausto | `WBOT\Descobertas\02-api-do-jogo.md` l.334 |
| `getName` / `getParent` | `w:getName()`; `SAPI.GetParent(w)` | nome e pai do widget | lê | medido (existem) | `docs\LUA-DO-CLIENTE.md` l.85 |
| `MockOnLClick` | existe no widget; uso/assinatura: ? | ? | ? | medido (só a existência) | `docs\LUA-DO-CLIENTE.md` l.85 |
| `RegisterScriptEventNotify` | `self:RegisterScriptEventNotify("<evento>")` no widget `wtWBotTick`; o evento cai em `...OnEvent` com `arg[1..]` | Escuta eventos: `bag_item_added` (arg[2..4] = bolsa, linha, coluna), `bag_item_update`, `event_interactive_with_npc` (arg[1]=npc, arg[2]=texto rico), `event_show_task_dialog` (arg[1]=`EV_TASK_DLG_*`, arg[2]=id da quest), `event_update_task`, `event_chat_received` (arg[1]=canal), `CEV_ITEM_UPTATE_WEAPON_BEGIN/_END` (grafia do jogo) | lê | WBOT (90_tick l.416-438). BlazesBot não cria widget: lê o diálogo embrulhando `frmDialogerEx_OnEvent` | `WBOT\Descobertas\02-api-do-jogo.md` l.294-304 |
| `RemoveAllLines` / `RemoveLine` | em `ebDisplay` do chat | apaga linhas da aba | AGE | medido (REPROVADO como remédio: apagou 1.838 linhas e as `SLine` não caíram) | `docs\decisoes\clientgate-continuar-daqui.md` l.96 |
| `SetChecked`/`getChecked`/`SetNormalImage`/`SetHintText`/`SetHintRichText`/`SetBackgroundImage` | métodos da UI do PRÓPRIO WBOT (caixas, ícones) | só a janela do WBOT | AGE (só na UI do WBOT) | WBOT | `WBOT\v2.100\ui\frm_wbot.lua` |
| `SAPI.GetChild` | `SAPI.GetChild(w, nome)` (`SAPI` é TABELA, não função) | filho de um widget pelo nome | lê | medido (a caixa do convite NÃO se acha assim) / WBOT (uso geral) | `docs\LUA-DO-CLIENTE.md` l.84 |
| `SAPI.GetParent` | `SAPI.GetParent(w)` | pai do widget | lê | medido / WBOT | idem |
| `SAPI.Equal` / `SAPI.GetImage` | `(a,b)` -> boolean; `(Icon)` -> id de imagem | compara widgets; id de imagem de um ícone | lê | WBOT | `WBOT\Descobertas\02-api-do-jogo.md` l.269 |
| `SAPI.CallWidgetCallBackFunction` | `(widget, "Ok")` | chama o callback Lua do widget (só se existir) | AGE | medido (inútil na caixa do convite) | `docs\LUA-DO-CLIENTE.md` l.79 |
| `SAPI.GetSibling` | citado como "testar"; assinatura: ? | ? | ? | nome | `docs\decisoes\clientgate-continuar-daqui.md` l.74 |

---

### 3. Constantes e globais Lua

**Constantes `EV_*`** (globais numéricas do jogo; o WBOT lê com `WBOT_Constante(nome, padrão)`, que cai no padrão se a global falta).

| item | valor / forma | o que é | efeito | prova | onde |
|---|---|---|---|---|---|
| `EV_PARTY_FM`, `EV_PARTY_QC`, `EV_PARTY_BH`, `EV_PARTY_XQ`, `EV_PARTY_EM` | `FM=1, QC=2, BH=3, XQ=4, EM=0` | Classe: FM Monk, QC Assassin, BH Fairy, XQ Tamer, EM Wizard (mapa do WBOT `WBOT_TIME_CLASSES`). Vem de `uiTeamGetMemberInfo` (9º campo, WBOT) e do 2º retorno de `uiGetMyInfo("Role")` (WBOT). No BlazesBot o 9º campo valeu `0` em quase todos e `3` na Tsuki69: NÃO bateu com a classe da memória (Wizard 4, Fairy 2, Tamer 6 é outra numeração) | lê | medido (valores, 06/12/2026) | `docs\LUA-DO-CLIENTE.md` l.293, 285 |
| `EV_LIST_TASK_ALL` | `0` | argumento de `uiTaskGetCanAcceptTaskInfo(0, EV_LIST_TASK_ALL, false)` | lê | medido (valor); a receita devolve o MESMO texto que sem argumento (67.691 caracteres) | `docs\LUA-DO-CLIENTE.md` l.293, 298 |
| `EV_TASK_DLG_TRYACCEPT`, `EV_TASK_DLG_TRYFINISH` | valores: ? | tipo de diálogo da janela da quest (`DailogID`, grafia do jogo) e `arg[1]` do evento `event_show_task_dialog` | lê | medido (nome do campo `DailogID`); WBOT | `docs\LUA-DO-CLIENTE.md` l.182; `WBOT 20_quest.lua` l.848 |
| `EV_UI_SHORTCUT_TYPE_KEY`, `_CLASSID_KEY`, `_OBJECTID_KEY`, `_OWNER_KEY`, `_OWNER_ITEM`, `_OWNER_EQUIP`, `_OBJECTID_MISC_SIT` | valores: ? (padrão do WBOT para `OBJECTID_MISC_SIT`: 1) | chaves de `bt:Get(...)` de um botão de atalho (tipo, classe, objeto, dono) e id do "sentar" em `uiSkill_MiscAction(EV_UI_SHORTCUT_OBJECTID_MISC_SIT or 1)`. Botão vazio: `Get(CLASSID_KEY) == 0` | lê | WBOT | `WBOT\Descobertas\02-api-do-jogo.md` l.187, 305 |
| `EV_SHORTCUT_OBJECT_ITEM`, `EV_SHORTCUT_OBJECT_SKILL` | valores: ? | tipo do objeto do atalho (item/skill) | lê | WBOT | idem l.305 |
| `EV_EQUIP_PART_{AMULET1,AMULET2,CLOAK,CLOTHING,CUFF,GLOVE,HELM,KNEEPAD,MAINTRUMP,PANTS,RING1,RING2,SASH,SHOES,SHOULDER,SUBTRUMP1,SUBTRUMP2,WEAPON}` | valores: ? (BlazesBot mediu `uiItemGetCurEquipItemByPart(0)` = arma, índice base 0) | parte do equipamento para `uiItemGetCurEquipItemByPart`/`uiItemEquipItemByPart`/`uiItemUnequip` | lê | WBOT; medido só `0 = arma` | `docs\LUA-DO-CLIENTE.md` l.302 |
| `EV_ITEM_TYPE_{AMULET,CLOTHING,CUFF,GLOVE,KNEEPAD,MAINTRUMP,RING,SASH,SHOES,SUBTRUMP}` | valor da GLOBAL do jogo: ? (não medido). Valores de QUEDA do WBOT (usados só se a global falta): MAINTRUMP 1, SUBTRUMP 2, CLOTHING 3, GLOVE 4, SHOES 5, CUFF 6, KNEEPAD 7, SASH 8, RING 9, AMULET 10 | tipo do item (`m_Type` da tabela de itens, via `classInfo.Type`) | lê | WBOT (padrões em `WBOT_EQ_PARTES`; as constantes em si não foram lidas no jogo) | `WBOT 11_loot.lua` l.98-103 e l.194 |
| `EV_ITEM_COLOR_{WHITE,GREEN,BLUE,GOLDEN}` | valor da global: ? Padrões do WBOT: WHITE 0, GREEN 1, BLUE 2, GOLDEN 3 (cores "plus" 4-7 não têm constante usada) | cor/qualidade (`Color` da instância, `uiItemGetBagItemInfoByObjectId`) | lê | WBOT (padrões; não medido no jogo) | `WBOT 11_loot.lua` l.104-105, l.199 |
| `EV_ITEM_BINDTYPE_BINDED` | valor: ? | comparado com `uiItemUpdate_GetItemBindType(oid)` | lê | WBOT (13_enc) | idem |
| `EV_NPC_BODY_DROP_TYPE_GOLD` | valor: ? | `Type` de um item de corpo que é ouro (`uiLootBody_GetViewItemInfo`) | lê | WBOT (11_loot l.434, 15_best l.362) | idem |
| `EV_CHANNEL_SYS` | valor: ? | canal de sistema do chat (o 7 nos tratadores de chat) | lê (pelo nome) | nome (1 citação: "constante `EV_CHANNEL_SYS`, assinaturas não levantadas"; que ela valha 7 é suposição pelo `(aba, {7})` do chat) | `docs\decisoes\clientgate-continuar-daqui.md` l.186 |

**Globais e tabelas Lua.**

| item | forma | o que é | efeito | prova | onde |
|---|---|---|---|---|---|
| `_VERSION` | `"Lua 5.0"` | versão; sem `#tabela`, sem `debug` (WBOT testa `debug and debug.getinfo` e cai em "ui/" se faltar) | lê | medido | `docs\LUA-DO-CLIENTE.md` l.14 |
| `io.open`, `os` | `io.open(arquivo,"w")` | EXISTE e escreve em disco: despeja tabelas grandes sem o limite de 254 caracteres do `lua_value` (passo `despejo` da sonda); o WBOT grava cfg/log/arquivos de coordenação | AGE (disco) | medido / WBOT | `docs\LUA-DO-CLIENTE.md` l.15-19; `WBOT 00_base.lua` |
| `_G`, `getfenv(0)`, `dofile`, `pcall`, `string.find/gsub/gfind`, `table.getn`, `math.mod`, `os.date/time/clock` | padrão Lua 5.0 | infraestrutura que o WBOT usa | lê | WBOT | `WBOT\Descobertas\02-api-do-jogo.md` l.309 |
| `NNpcShopExInfo` | tabela global, com a loja aberta: `{1={ {RealType="Normal", RealCount=4, Price=525, TableID=369, ...}, ...}, 2={}, 3={}}` | o que o NPC vende, POR PÁGINA (a lista é um nível abaixo; ler direto dava nomes `nil`). `RealCount` = índice base 0 na página. Fica com a última loja aberta depois de fechar | lê | medido (corrigido 23/11/2026 no Rich Man) | `docs\LUA-DO-CLIENTE.md` l.117; `bot/compra_pela_memoria.py` l.45-51 |
| `SaleShopExInfo` | tabela global: `SaleShopExInfo[p][i].ObjectId` (página p, item i, base 1; `table.getn`) | a GRADE da janela de venda, na ordem; base da lista de venda pela memória (do `sell_start_slot` em diante) | lê | medido (conta02 e conta01, 14-15/11/2026) | `bot/venda_pela_memoria.py` l.10-16, 70 |
| `UI_WorldMap_CurShowMapContinentId` | global | continente do mapa mostrado; a tela do mapa chama `uiWorldMap_AutoWalk(UI_WorldMap_CurShowMapContinentId, floor(x), floor(y))` | lê | tela (assinatura tirada de `ui/frm_worldmap_ex.lua`) | `docs\LUA-DO-CLIENTE.md` l.56 |
| `SAPI` | TABELA (`SAPI.GetChild(w,nome)`, não `SAPI(w)`) | API de widgets da interface (seção 2) | lê | medido | `docs\LUA-DO-CLIENTE.md` l.84 |
| `Local_Item_UseItemDispatcher`, `Local_Skill_UseSkillDispatcher` | objetos globais | despachantes de uso de item e de skill (seção 2) | AGE | WBOT | `WBOT\Descobertas\02-api-do-jogo.md` l.213-214 |
| Handlers globais `layWorld_*`, `TemplateChatChannelPage_OnEvent_*`, `Shortcut_Template*` | funções globais (10.172 no total, das quais ~9.100 são de tela) | as telas do jogo, chamáveis (seção 2) | AGE | medido | `docs\LUA-DO-CLIENTE.md` l.9-11 |
| Escuta (técnica) | trocar a global `uiX` por função Lua que chama a original com os mesmos args (`arg`, `arg.n`, `pk(...) return arg end`, `unpack(r)`), anota e devolve igual; restaura no fim | descobre assinatura sem adivinhar (função C com tipo de argumento errado derruba o cliente) | lê | medido (1.036 `ui*` escutadas, 0 sobrando, FPS 29,9 antes/durante) | `docs\LUA-DO-CLIENTE.md` l.252-271 |
| Funções que DERRUBARAM (consolidado; só `uiTaskAcceptTask` está na trava) | `uiTaskAcceptTask(2791)` (conexão cortada; `client_gate_commands.LUA_QUE_DERRUBA_A_CONEXAO = ("uiTaskAcceptTask",)`, o `run_lua`/`lua_value` recusam); `uiGetChild` com STRING no lugar do widget (cliente derrubado, `pcall` não segura); WBOT: `uiUserHelpInteractiveByClassId` com OBJETOS e `uiPost("task:TryAccept")`/`uiPost` sem diálogo aberto | o que NÃO chamar | AGE ⚠ derrubou | medido (as duas do BlazesBot) / WBOT (as demais, por comentário de versão) | `docs\LUA-DO-CLIENTE.md` l.82-83, 160-171; `WBOT\Descobertas\02-api-do-jogo.md` l.332 |

---

### 4. Funções NATIVAS do `client.exe` (endereços)

**4a. Resolvidas pelo ClientGate** (assinaturas em `core/client_gate_patterns.py`; valores medidos ao vivo pela sonda `gate` em 13/11/2026, pid 44028; iguais em todos os clientes desta versão). Convenção Win32 32 bits.

| item | endereço | assinatura / chamada | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| `_trigger` (gatilho) | 0x00B2822F | `mov eax,[contador]; add eax,1; ...; and eax,0x80000007` | Os 5 bytes viram `jmp bloco`; o stub injetado roda 1x por quadro na thread do jogo e executa o pedido do Python | AGE (patch de código) | medido | `docs\PONTEIROS.md` 5.1 |
| `game_client_getter` | 0x00758700 | `A1 xx xx xx xx C3`, sem argumentos | devolve o gameClient | lê | medido | idem |
| `game_client_global` | 0x01144BE8 (dado) | `[global]` | objeto gameClient; `this` do `sendGhttp` e do despachante | lê | medido | idem |
| `event_dispatcher` | 0x0074C100 | `despachante = event_dispatcher(gameClient)` | pega o despachante de eventos | lê | medido | idem |
| `send_event` | 0x00A71B80 | `sendEvent(this, 0, evento, tipo, argumento)`, ret 0x10 (1 EvParam) | envia evento: interact (tipo 0x64) e convite de time (tipo 0x73), abrir corpo, loot | AGE | medido (WBOT `envia`) | idem; `core/client_gate_commands.py` |
| `send_event2` | 0x00A71BA0 | `[0, evento, 'i', 1, 'i', n]`, ret 0x18 (2 EvParam) | envia evento com 2 args (Pick Mode; pegar item do corpo) | AGE | medido (Pick Mode: chat "Pick mode has been set to Dice/Free", 05/12/2026) | `docs\PONTEIROS.md` 3.5 |
| `send0` (envio sem argumento) | 0x00A71B60 | `send_event - 0x20`; ret 8; bytes `8B 44 24 08 8B 54 24 04 6A 00 50 52 51 E8` | envia evento sem argumento (sair do time) | AGE | medido (WBOT `envia0`; `uiTeamHaveTeam` true -> false) | idem |
| `send_ghttp` | 0x0074C170 | `sendGhttp(gameClient, texto)`, thiscall | manda o comando GHTTP `Nome:valor?args` (seção 1) | AGE | medido | `docs\PONTEIROS.md` 5.1; Fausto `ClientGate.cs` l.198 |
| `lua_load_buffer` | 0x00BBBC90 | `luaL_loadbuffer(L, texto, tamanho, nome)`, cdecl | compila o trecho Lua no estado da interface | AGE | medido | `docs\PONTEIROS.md` 5.1 |
| `lua_pcall` | 0x00BBAB60 | `lua_pcall(L, 0, 0, 0)`, cdecl | roda o trecho (modo Lua do bloco; `pcall` NÃO segura falha nativa: `uiGetChild` com string derrubou o cliente) | AGE | medido | idem; `docs\LUA-DO-CLIENTE.md` l.82 |
| `ui_script` | 0x012CE33C (dado) | `L = [[[ui_script]+0x18]+0x94]`; pronto quando `[L+8] > 0` | estado Lua da interface | lê | medido | idem |
| `local_user` | 0x0114514C (dado) | getter `A1 ... C3`; `[local_user]` | 0 = fora do jogo (o Lua não roda). É o `PLAYER_BASE` | lê | medido | idem |
| `world_systems` | offset 0x13C | `[[gameClient_global+4]+4+0x13C]` | lista de sistemas do mundo; o de nome "team" (std::string em `sistema+0xF8`) recebe convite | lê | medido | idem |
| `ev_interactive` | 0x0106EE40 (objeto) | WBOT `inter_evt` = `EV_C2S_Interactive {'d', id}` | evento "interagir com NPC/objeto" (clique num NPC). `ClientGate.interact` = `send_event(disp, 0, ev_interactive, 0x64, objectId)`. Mais seguro que `uiUserHelpInteractiveByClassId` com objetos (derrubava a conexão) | AGE | medido | idem; `core/client_gate_commands.py` l.305 |
| `ev_team_invite` | 0x0106D4D0 (objeto) | `c2s_team_invite_by_name` | convite de time por nome (`ClientGate.team_invite`, nome latin-1 até 0x20) | AGE | medido | idem |
| `c2s_team_leave` | 0x0106D638 (objeto) | `send0`, pelo sistema "team" | sair do time (`team_leave`) | AGE | medido (05/12/2026) | `docs\PONTEIROS.md` 3.5 |
| `c2s_team_set_attrib` | 0x0106D710 (objeto) | `send_event2(..., 'i', 1, 'i', n)` | Pick Mode: n=1 Free, 2 Dice, 3 Teamlead (o "Golden" do PCP ainda por medir) | AGE | medido (1, 2); 3: só WBOT | idem |
| `c2s_team_agree_invite` | 0x0106D680 (objeto) | evento do aceite | aceite de convite | AGE | medido | idem |
| `team_agree` | 0x008818A0 | thiscall `(sistema "team"+0x128, a, b)` | aceita o convite (a, b) pela engine (a caixa do convite não aceita por Lua) | AGE | medido (3 aceites na conta16: `uiTeamHaveTeam` false -> true, chat "You joined [Igni002] team.") | `docs\PONTEIROS.md` 5.1 |
| `team_pending` | 0x011709D4 (dado) | `std::map`: `[+4]` cabeça, `[+8]` tamanho; chave (a, b) em `nó+0x10` | convites pendentes. `0x011709DC` = contagem (1 com convite, 0 sem) = "flag" do Fausto (RVA 0xD709DC) | lê | medido | idem |
| `vt_team_client` / `vt_team_remind` | 0x00EC0A34 / 0x00EC0894 | RTTI `.?AVCSsjxTeamClient@@` / `CStorageCallBack<...OnRemindTeamByInvite...>` | conferência do cliente de time (`team+0x128`) e do lembrete | lê | medido | idem |
| `remind_erase`, `ui_root`, `fire_event`, `remind_event` | ? (a doc diz só "resolvidos, não zero") | `REMIND_ERASE_PATTERN`, `REMIND_FIRE_PATTERN` | apagar o lembrete (o "!") e avisar a interface | AGE | medido (`uiUserGetRemindCount` 1 -> 0) | `docs\PONTEIROS.md` 5.1 |
| `remind_list_off` | offset 0x120 | `sistema "misc"+0x120` | lista de lembretes; nó: `+8` objeto, `+0x14` dados, `+0x18` tipo (2 = convite de time) | lê | medido | idem |
| caixa de confirmação aberta | VA 0x012CE3BC (= base 0x00400000 + RVA 0x00ECE3BC; a versão anterior desta linha trazia o RVA como se fosse VA) | dado | 0 com o "!", 1 com a caixa do convite aberta; com caixa aberta o aceite NÃO vai pela memória | lê | medido | `aceitador_de_convite.CAIXA_ABERTA_RVA` |
| `ev_loot_open`, `ev_loot_take`, `ev_loot_close`, `loot_dispatcher`, `loot_body_off` | ? (resolvidos por `LOOT_*_PATTERN`; valores não anotados) | `loot_event`: abrir `sendEvent(desp,0,ev,0x64,corpo)`; pegar `send_event2(desp,0,ev,0x64,corpo,0x64,item)`; fechar. `LootEvent` do Fausto | abre, pega e fecha o loot do corpo sem clique (só corpos de boss) | AGE | medido (bolsa 20->22, 22->24, 27->29, 25->26 nos 4 bosses da HH, 15/11/2026; a lista do corpo não se atualiza antes de fechar) | `core/loot_pela_memoria.py`; `docs\decisoes\clientgate-continuar-daqui.md` l.268 |
| `target_nearest` (TAB) | objeto 0x01145EF0; gestor 0x009F6AA0; disparo 0x00A00E90 | `gestor()` -> `[vt+0x5C]` -> `dispara(evento, {'i', 1})`, ret 0xC; `ACTION_FIRE_PATTERN` | TAB do jogo sem tecla (o mesmo caminho do `uiSkill_NormalAttack`, que fica em 0x009B4F68) | AGE | medido (15 chamadas trocaram o alvo todas as vezes; 800 sem vazamento) | `docs\PONTEIROS.md` 3.5; `core/tab_pelo_jogo.py` |
| `SitOrStand` (tecla X) | 0x00877500 | tratador do evento; `cmp eax,2; sete cl` | testa se a ação atual é Sit (tipo 2). Leitura do BlazesBot: `[[[0x0114514C]+0x8C0]+8]`, byte +8 == 2 | lê | medido (7 contas, ~5.000 amostras: 1.083/1.083 iguais à regeneração) | `docs\PONTEIROS.md` l.712 |
| `LOOKUP_ENTIDADE` | 0x0047D460 | `mgr->Find(id, 0)`, thiscall, ret 8 | acha a entidade por id (cave de limpeza de pets) | lê | bot | `core/coleta_de_pets.py` l.88 |
| `REMOVE_ENTIDADE` | 0x009D0030 | `cena->RemoveEntity(id, flag)`, ret 8 | remove a entidade da cena (limpa pet bugado) | AGE | bot | `core/coleta_de_pets.py` l.89 |
| gancho do quadro `Render3DEnvironment` | 0x00B35DC0 | entrada, uma vez por quadro; caverna própria de 64 KB | desvio de código para rodar a limpeza de pets na thread do jogo | AGE (patch) | bot | `core/coleta_de_pets.py` l.47, 86 |
| Pet Fix 1 / 2 / 3 | 0x009CFA0B ("guardar"), 0x00457A02 ("limpar"), 0x0044B897 (6 bytes NOP) | patch por assinatura única | evitam o bug do pet (o BlazesBot desvia o Fix 1 para tabela própria; Fix 3 desligado) | AGE (patch) | bot | `docs\PONTEIROS.md` "Pet Fix 1/2/3"; `core/patch_do_cliente.py` |
| sítios do cave de pets | 0x009CFAF1 (pet sai), 0x009CFB0A (id do pet), 0x009D00DF (dono sai), 0x009D00FF (id do dono) | `coleta_de_pets.SITIO_*` | pontos de gravação da coleta | lê | bot | `core/coleta_de_pets.py` l.81-85 |
| limitador de quadros (FPS) | método 0x00B28160; ctor 0x00B1DE98; fundo 0x00B2821B; `add edi,0x64` em 0x00B28226; vtable 0x00F24974, slot 0x00F24990 | intervalo em `obj+0x3C` (30 -> 16), validade `obj+0x15C` | limita os FPS (o jogo usa 100 ms gravados no código = 10 fps) | AGE (patch) | bot | `docs\decisoes\fps-do-cliente.md`; `core/fps_do_cliente.py` |
| lista de timers (`EvProcessTimer`) | método 0x00A807E0; chamada 0x009F2B66 (constante `RVA_CHAMADA = 0x5F2B66`; o docstring de `limpeza_de_timers.py` diz 0x5F2B6D: divergência de 7 bytes no próprio código); vtables 0x00F1727C (RefCounter) e 0x00F172D4 (Timer); referências legadas 0x00A7F310 (callback, vfunc[2]) / 0x00A7FFB0 (`std::list::remove`) / 0x00A80856 (PONTEIROS tmr-14: "morto/não medido") | dono `[0x0117B2D8]`, lista em `dono+0xC8`; timer parado: `+0x20,+0x28,+0x3C,+0x44` | `std::list::remove` percorre a lista inteira por remoção: com milhares de timers parados derruba o FPS. O Zelador limpa sozinho desde 31/10/2026 | AGE | medido (68% do tempo em 0x6807E0 RVA) | `docs\decisoes\fps-do-cliente.md` l.84-128; `core/limpeza_de_timers.py` |
| chat do sistema (recebimento) | `s2c_system_chat` -> 0x007CA060 -> `CChannel::vtbl[4]` 0x007C0E30 -> `BeginMessage` 0x007D7DB0 / `AppendString` 0x007D80F0 (cria `SItem` SEMPRE) / `EndLine` 0x007D8A20 (cria a `SLine` se a lista não descartou) | RE estática de UM agente (sem verificador cético, cota esgotada) | caminho da mensagem recusada que vaza. Remédio medido: gravar 1 no byte `C+0x4C` (via `clt=[0x01148294]`, `mgr=clt+0x144`, listbox padrão `[mgr+0x20]`) | lê / AGE (1 byte) | medido (L1 56.531 -> 1; reciclagem a cada 300 s) | `docs\decisoes\clientgate-continuar-daqui.md` l.120-160; `core/reciclagem_do_chat.py`; `docs\PONTEIROS.md` seção 6 |
| `uiChatAddFilter` / `uiChatDelFilter` (nativas) | 0x0093FA70 / 0x0093DCF0 | `cdecl(página, canal)`; recusa se o canal está na ForbidChange da página | adiciona/tira canal do filtro de uma aba | AGE | medido (REPROVADO como remédio do vazamento) | idem |
| rotina de alocação que caiu | `client.exe+0x68A922` (RVA) | dump da conta02 14/11/2026 | falha de acesso com ponteiro nulo, de dentro da máquina Lua, por falta de memória | - | medido | `docs\decisoes\clientgate-continuar-daqui.md` l.21 |

**4b. Só no perfil do WBOT** (`wbot_client.py`, perfil `OFICIAL_2026`; o WBOT faz patch no `client.exe` e injeta o canal `uiSendTestEvent("WBOT...")`; resolvidos por assinatura no cliente vivo e conferidos em 05/12/2026 contra o ClientGate).

| item | endereço | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|
| `uiSendTestEvent` (tratador nativo, `teste`) | 0x00BF52D0 | com texto `TargetNe...` dispara o TAB; o WBOT estende: texto `WBOT<x>...` vira comando nativo (tabela abaixo) | AGE | WBOT | `wbot_client.py` |
| `WBOTI<objectId>` | usa `inter_evt` 0x0106EE40, `envia` 0x00A71B80, `rede` 0x0088C680 | `EV_C2S_Interactive {'d', id}` = clique num NPC/objeto | AGE | WBOT (BlazesBot tem o mesmo no `interact`) | `WBOT\Descobertas\02-api-do-jogo.md` l.279 |
| `WBOTV<corpoId>` | `ver_evt` 0x0106F230, `ver_envio` 0x00876AAF | `EV_C2S_ViewDropItem {'d', id}` = abre o corpo (pede o loot) | AGE | WBOT | idem l.280 |
| `WBOTL` | `sair_evt` 0x0106D638, `envia0` 0x00A71B60, canal `time_rede` | `c2s_team_leave` sem argumento | AGE | WBOT; absorvido no BlazesBot (`team_leave`) e medido | idem l.281 |
| `WBOTF<n>` | `attrib_evt` 0x0106D710 (vem do `PONTEIROS.md` 3.5, achado pela string; o perfil `OFICIAL_2026` do `wbot_client.py` v2.100 NÃO traz `attrib_evt`, só os perfis 2023 e 6403) | `c2s_team_set_attrib(1, n)` Pick Mode | AGE | WBOT; absorvido e medido (1, 2) | idem l.282 |
| `WBOTY<id64>` / `WBOTY0` | tratador `convite` 0x00880150 (do `s2c_team_by_invite`) | arma/desarma o aceite do convite DESSE id; o tratador manda `c2s_team_agree_invite {'I', ponteiro}` sem abrir a caixa | AGE | WBOT; absorvido como `team_accept` | idem l.283 |
| `WBOTW`/`WBOTW1`/`WBOTW0` | `cam` `[0x01170054]+0x48`; `cam_site` 0x0080B005 | câmera livre (o client troca o "FreeXXX" do `CCamera` por `WBOTW`) | AGE | WBOT; BlazesBot: só registrado | idem l.284 |
| `WBOTC`, `WBOTE<x>,<y>`+`WBOTK`, `WBOTER<dx>,<dy>`+`WBOTK` | `diag` = cave+0xE00 (contadores `diag[letra-'A']`, texto em `diag+0x10`) | o Python do WBOT faz clique DIREITO/ESQUERDO por PostMessage no centro ou em (x,y) | AGE | WBOT | idem l.286-288 |
| `WBOTEN<nome>` + `WBOTN` | tratador do X (SitOrStand) | o Python lê "sentado" (`[[cre+0x8c0]+8]` byte+8 == 2) e grava `ui/wbot_sit_<nome>.txt` | lê | WBOT | idem l.289 |
| `WBOTR`, `WBOTP`, `WBOTQ`, `WBOTA/B/D/E<err>` | `chat` 0x0093ED40 (`uiChatSendChatMessage`; chat_orig `6aff68a420e200`) | recarregar a janela e o Lua do WBOT; marcas do carregador; fila de login viva (`TickCount` em `diag+0xF0`) | só WBOT | WBOT | idem l.285, 290-292 |
| carregador de UI do WBOT | `doc_ctor` 0x00A73570, `doc_parse` 0x00A731A0 (`ParseString`), `doc_dtor` 0x00A73CE0, `ui_carrega` 0x00C92F60, `ui_mgr` 0x012CE3CC, `cp` 0x012CE31C, `mesmo_nome` 0x012CE314 | lê o XML da janela do WBOT e a cria no jogo | AGE (patch) | WBOT | `wbot_client.py` l.20-40 |
| `uiSkill_NormalAttack` (assinatura do patch) | 0x009B4F68 (bytes `8b425cffd06880c914018bc8e817bf0400`) | ataque básico; a mesma sequência (gestor -> `[vt+0x5C]` -> disparo) é a do TAB | AGE | WBOT; `docs\PONTEIROS.md` | `wbot_client.py` |
| `pushstring` (comando de console "ui pushstring") | 0x00CB2D40 (só no perfil 2023); sítios no perfil `OFICIAL_2026`: 0x00CBF21E (`push edi; lea ecx,[esp+0x68]`) / 0x00CBF2DC (`call 0xC92F60`) | carrega a UI do WBOT por texto | AGE (patch) | WBOT | `wbot_client.py` l.15-25 |

**4c. Handlers de nome citado no `client_symbols.tsv`** (nomes tirados de strings de log do cliente; o FaustoBot diz "nada é chamado pelo bot": apoio de engenharia reversa). Os endereços do `client.exe` que o Blazes já usa estão em 4a.

| item | endereço | o que faz (pelo nome) | efeito | prova | onde |
|---|---|---|---|---|---|
| `CCamera::Tick` | 0x0085C980 | tick da câmera (pelo nome) | ? | nome | `FaustoBot\docs\client_symbols.tsv` |
| `CPresent::Event_TargetCreature` | 0x00814490 | evento de mirar criatura (pelo nome) | ? | nome | idem |
| `SSceneClass::GetAreaUser` | 0x00709BB0 | área do usuário (pelo nome) | ? | nome | idem |
| `CAutoWalk::_WalkToThePosInSelfScene` | 0x008532C0 | andar até a posição na própria cena (pelo nome; origem `game_client\present\auto_walk.cpp`) | ? | nome | idem |
| `CUserOperation::UserMoveTo` | 0x00877F00 | mover o usuário (pelo nome) | ? | nome | idem |
| `CPresentCreature::Ride` / `UnRide` | 0x00840310 / 0x0083FA40 | montar / desmontar (pelo nome) | ? | nome | idem |
| `UiLayerLogin::Event_LoginFail` | 0x007A2590 | evento de falha de login (pelo nome) | ? | nome | idem |
| `CGSSceneMgrClt::RC_UserEnterScene` | 0x009D0660 | usuário entra na cena (pelo nome) | ? | nome | idem |

Lista completa (509 funções, todas só "nome") na seção 4d abaixo.

**4c-bis. Flags de interface do FaustoBot (`UiStateReader.cs`)** (dados lidos da memória, não funções; endereços = base 0x00400000 + RVA do Fausto; medidos pelo Fausto em 08/11/2026 com sondas dele, não pelo BlazesBot).

| item | endereço | o que é | efeito | prova | onde |
|---|---|---|---|---|---|
| `ConfirmBoxFlag` | 0x012CE3BC | 0 -> 1 com uma caixa de confirmação aberta (caixa do Jackstraw na tela de morte, caixa de trade); a caixa de morte sozinha (`layWorld_frmDeadEx`) NÃO liga. Ao lado do erro de login (+0xECE35C RVA). É a mesma usada pelo BlazesBot em `aceitador_de_convite.CAIXA_ABERTA_RVA` | lê | Fausto + bot (convite medido) | `FaustoBot\v2\src\MFXBot.Core\Memory\UiStateReader.cs` l.30-35 |
| `LootWindowFlag` | VA 0x0105B998 (RVA 0xC5B998) | 0 -> 1 com a janela `layWorld_frmLootBodyEx` na tela (5 aberturas, 08/11/2026) | lê | Fausto | idem l.37-40 |
| `UiPointer` | VA 0x012DB924 (RVA 0xEDB924) | ponteiro de UI do leitor do Fausto; uso além do nome: ? | lê | Fausto (só a constante) | idem l.22 |
| ponteiro VA 0x012CE3D8 (RVA 0xECE3D8; o BlazesBot o cita em `memoria-primeiro.md` como "janela do topo") | dado | última janela clicada ou aberta, não só o diálogo (não serve para "diálogo aberto") | lê | Fausto | idem l.46-49 |
| bit "visível" do controle `layWorld_frmDialogerEx` | achado por varredura pelo nome (flags 0x18 depois do `std::string` do nome) | 0x4187 aberto / 0x4186 fechado | lê | Fausto | idem l.50 |

**Fora do `client.exe`** (para não confundir): endereços do tipo `FUN_0046ebac` (Hollow), `FUN_0047830c`, `FUN_004b9c70`, `FUN_004b6e68`, `FUN_004b8160`, `FUN_004b0274`, `FUN_004bae7c`, `FUN_004bd4c8` (PCP), `FUN_0056675c` (SendCommand), `FUN_00545e88` (ClickButton), `FUN_0056c4e0` (CloseDialog), `0x00404100` (`TfrmMain::btnPatchClick`) e `0x00403ca4` (rotina de patch por processo) são do **RaaskiBot.exe**, não do jogo.

**4d. Lista completa do client_symbols.tsv** (509 endereços; classe: método endereço; prova: nome; "o que faz" só pelo nome, efeito ?; fonte: FaustoBot/docs/client_symbols.tsv).

- CAction: Serialize 0x004284e0
- CActionBeatenDown: Serialize 0x00428c60
- CActionBusMoveTo_imp: Serialize 0x00428ea0
- CActionBySpeedMoveTo_imp: Serialize 0x00428fd0
- CActionFishing: Serialize 0x00429210
- CActionMoveTo_imp: Serialize 0x00428590
- CActionPassive: Serialize 0x004290f0
- CActionPlayPose: Serialize 0x004287d0
- CActionPractice: Serialize 0x00428b40
- CActionPrePose: Serialize 0x004288f0
- CActionRelease: Serialize 0x0042e950
- CActionSetPos: Serialize 0x004286b0
- CActionThrow: Serialize 0x00428d80
- CAreaEffect: Init 0x00834c50
- CAutoWalk: EvaluateStepCost 0x00854180; Event_UserAutoWalk 0x0085a200; Init 0x0085a910; QueryNeiborPositions 0x008586e0; Tick 0x0085ada0; _ChangeScene 0x0085a7c0; _FindNearestStation 0x00853e40; _FindOneStation 0x00852840; _GetAutoWalkPrice 0x008546f0; _GetNearestStationNpc 0x00852930; _GetScenePath 0x00859d70; _WalkToTheNearestStation 0x00854360; _WalkToThePosInSelfScene 0x008532c0
- CBusMoveToAction: Init 0x00823fc0; SetCurStep 0x00824310; Tick 0x00824390; _CheckSpeed 0x00824140
- CBySpeedMoveToAction: Init 0x008246a0; SetCurStep 0x00824f90; Tick 0x00825010
- CCamera: Init 0x0085d870; PlayTargetCameraEff 0x0085bb10; Tick 0x0085c980; _CollisionDetect 0x0085bd40
- CDungeonRoom: AddTeammate 0x006e18c0; CheckAddTeammate 0x006e1360; DelTeammate 0x006e1000; Serialize 0x006e0ba0; SerializeSimple 0x006e03d0
- CDynamicNumber: Init 0x00865120; Render 0x00865370; _CheckShowFlag 0x00862ea0; _LoadCharacter 0x00864d00
- CEctypeRoom: AddTeammate 0x00746ea0; CheckAddTeammate 0x00746ae0; DelTeammate 0x00746780; Serialize 0x00746310; SerializeSimple 0x00745940
- CEllipseMissile: Init 0x0082eeb0
- CFishingAction: Init 0x00825360; SetCurStep 0x008254e0; Tick 0x00825610
- CGSAntiRobot: Init 0x006c4820
- CGSAntiRobotClt: Init 0x008f03a0
- CGSCityWar: Init 0x00740af0; ReloadScript 0x00740e70; _GetSettings 0x00744790
- CGSCityWarClt: AcceptDefendCity 0x009ed970; CancelRegisterAttackCity 0x009ed370; CancelRegisterDefendCity 0x009ed770; Event_RefreshCityInfo 0x009edd70; Event_RefreshCityWarInfo 0x009ead90; Event_SendCityWarKillRecord 0x009ecf00; Init 0x009ec280; IsGuildLeader 0x009eaa50; RegisterAttackCity 0x009ed170; RegisterDefendCity 0x009ed570; ReqCityInfo 0x009edbd0; SetBundGuild 0x009eb1b0
- CGSConcentrate: CanConcentrate 0x007143f0; GetConcentrateExpPerMinute 0x00713dd0; GetConcentrateNimbusPerMinute 0x00713f30; GetMaxConcentrateCnt 0x00713d00; Init 0x007140a0
- CGSConcentrateClt: Concentrate 0x009d0d30; Init 0x009d0f30
- CGSConsign: CanItemConsign 0x00735a30; Init 0x007340f0; ReloadScript 0x00734470; _GetSettings 0x00735040
- CGSConsignClt: Event_RefreshConsignList 0x009e6820; Event_RefreshSelfConsignInfo 0x009e61d0; Init 0x009e5090; ReleaseConsign 0x009e5210; ReleaseDiamondConsign 0x009e53b0; Tick 0x009e50f0
- CGSFishing: Init 0x00736110; IsFishingArea 0x00735e80; ReloadScript 0x00736480; _GetSettings 0x00736970
- CGSFishingClt: Event_ActionBegin 0x009e6dd0; Event_ActionEnd 0x009e6ec0; Event_FishingExpChange 0x009e7020; Init 0x009e70a0
- CGSFloorEctype: Init 0x0074b300
- CGSFloorEctypeClt: Init 0x009f2450
- CGSGod: Init 0x006eb430
- CGSGodClt: Init 0x00917610
- CGSGuildWar: Init 0x00715960; ReloadScript 0x00715640
- CGSGuildWar::SGuildKillRecord: Serialize 0x00715490
- CGSGuildWar::SGuildMemberKillRecord: Serialize 0x00715370
- CGSGuildWar::SGuildWarPair: Serialize 0x00715260
- CGSGuildWarClt: Event_GetGuildWarKillRecord 0x009d7a00; Event_GetGuildWarMember 0x009d4f40; Event_GetGuildWarMemberKillRecord 0x009d6090; Event_GetGuildWarMemberTopKillRecord 0x009d6320; Event_RefreshDeclareGuildList 0x009d7660; Event_SendCanDeclareGuild 0x009d5e90; Init 0x009d2580
- CGSInsult: Init 0x006c9670
- CGSInsultClt: Event_CreSetBinder 0x00903430; Event_PresentCreEnterScene 0x00903520; Init 0x00903640; Tick 0x009036f0
- CGSPVE: Init 0x00731120; ReloadScript 0x007314a0; _GetSettings 0x00731fb0
- CGSPVEClt: Event_GetPVEInfoRet 0x009dd610; Event_GetPVERankRet 0x009dda10; Init 0x009dc010
- CGSPeach: Init 0x00748670; ReloadScript 0x007489e0; _GetSettings 0x0074a040
- CGSPeachClt: EVENT_RefreshRegistrationList 0x009f2100; Init 0x009f1b70
- CGSRank: Init 0x006c1890
- CGSRankClt: Event_GetGodLevRankRet 0x008e8660; Event_GetLevRankRet 0x008e8480; Init 0x008e6600
- CGSRelation: Init 0x0073dcf0; ReloadScript 0x0073a620; _GetSettings 0x0073cd50
- CGSRelationClt: CanChangeRelationType 0x009e9b00; Event_RefreshRelaiton 0x009e92e0; Init 0x009e7530
- CGSRun: GetPathPathNodeTotalCount 0x00714830; GetRunPathName 0x007147b0; Init 0x007148b0; ReloadScript 0x00714c30; _GetSettings 0x00714f90
- CGSRunClt: Init 0x009d11b0
- CGSScene: Init 0x0070deb0; LoadSceneFile 0x0070c960; OnEvent0 0x0070ad10; OnEvent1 0x0070ae20; OnEvent2 0x0070af40; OnEvent3 0x0070b060; OnEvent4 0x0070b190; OnEvent5 0x0070b2c0; OnEvent6 0x0070b3f0; OnEvent7 0x0070b520; OnEvent8 0x0070b660; OnTimer 0x0070a660; RegisterEventNotify 0x0070ab00
- CGSSceneMgr: _CreateScene 0x007135c0; _LoadSceneClass 0x00712070; _LoadSceneClassArea 0x0070a1f0; _OnCreateScene 0x0070a580
- CGSSceneMgrClt: Init 0x009d0a20; RC_CreSkillHide 0x009cf510; RC_CreSkillHideGridLeave 0x009d0390; RC_UserEnterScene 0x009d0660; RC_UserGridLeave 0x009d02c0; _CreatureEnterGrid 0x009cfb30
- CGSSchool: Init 0x006c35f0
- CGSSchoolClt: GetSelfSchool 0x008ecf10; GetTeacher 0x008ec0a0; GetTeacherSchool 0x008ed160; GetUserSchoolState 0x008eaad0; Init 0x008ea960; IsUserHasTeacher 0x008eacb0
- CGSStall: CanStall 0x006c78f0; Init 0x006c73f0
- CGSStallClt: AddStallItem 0x008fef00; DelStallItem 0x008ff9f0; Init 0x008fed90
- CGSStallCltUI: Event_SloganChanged 0x00900b00; Event_StallTradeHistory 0x00901870
- CGSTitle: Init 0x006f2760
- CGSTitleClt: Init 0x009cd670
- CGSTitleCltUI: OnLClick_Ok 0x009cd9d0; OnLClick_Title 0x009cdb00; OnLClick_TitleClass 0x009cdce0; OnShow 0x009ce270
- CGSWorldEventClt: Init 0x00917f60
- CGsBattle: Init 0x006966a0
- CGsGuild: Init 0x006badf0
- CGsSkillClt: Init 0x007fb0f0; _GetSettings 0x007fab90
- CHotKeyManager: BindCode 0x0078c7c0; FindHotKey 0x0078ab30; UpdateCode 0x0078fcd0
- CHud: Init 0x00849290; RefreshBlood 0x008444a0; RefreshName 0x00845220; Render2D 0x00846660; SetSpeakContent 0x008443d0; SetSpeakContent 0x00844a60; _SetLevel 0x008463e0; _SetStallSlogan 0x00844bb0
- CHudNpc: Init 0x00849ee0; Render 0x00849a10; Tick 0x008498f0; _CheckShowFlag 0x00849fc0; _Refresh3DHud 0x00849b10
- CHudPet: Init 0x0084a7f0; Render 0x0084a620; _CheckShowFlag 0x0084a690
- CHudUser: Init 0x0084ac90; Render 0x0084ac20; _CheckShowFlag 0x0084b070
- CInputD3D8: Init 0x00b33da0
- CKeyboard: Init 0x00b33940
- CLeadAction: Init 0x00827050; Tick 0x00826c20; _DynamicLinkAttack 0x00826590; _DynamicLinkCheckTarget 0x00826200; _TrackTarget 0x00825e60
- CMeleeAction: Init 0x00828c90; SetCurStep 0x008285d0; Tick 0x00827890; _GetActionResult 0x00828a00; _PlayWalkPose 0x008279c0
- CMemoryPackFile: CheckMemory 0x00ba6340
- CMouse: Init 0x00b33af0; Tick 0x00b33cb0
- CMoveToAction: Init 0x00829080; SetCurStep 0x008295d0; Tick 0x00829680; _CheckSpeed 0x00829360
- CNormalPack: Create 0x00bae980; ReadFileTable 0x00bb3690; ReadFileTable_101 0x00bb66c0; Save 0x00bb50a0; WriteFileTable 0x00bb48c0; _ReadFileBlock 0x00bb33b0; _ReadFileBlock_101 0x00bb3250; _ReadFreeBlock 0x00bb35d0; _ReadFreeBlock_101 0x00bb3510; _ReadPackUserInfo 0x00bb0860; _ReadPackUserInfo_101 0x00bb0710; _Repair_101 0x00bb6520; _WriteFileBlock 0x00baf570; _WriteFreeBlock 0x00baf640; _WritePackUserInfo 0x00baea30
- CNormalWeapon: DrawIn 0x00830c80; DrawOut 0x00830b30; Init 0x008315b0; OnPlayPose 0x008317a0; OnPlayPoseInTime 0x00831a50; OnStopPose 0x00830dd0; SetPath 0x00831d20; Tick 0x00830ec0
- CObjectAction: Serialize 0x0042f210; Set 0x0042efd0; _ActionInit 0x00429ac0; _ActionTick 0x0042cf00; _CreateAction 0x0042ec20; _SetAction 0x0042edc0
- CObjectAi: _AiCommandInit 0x00431370; _AiCommandTick 0x00431e80
- CParabolaMissile: Init 0x0082faa0; OnReachTarget 0x0082f650
- CPathWeapon: Init 0x00833bb0; OnPlayPose 0x00832ee0; OnPlayPoseInTime 0x008330c0; OnStopPose 0x00832ae0; Render 0x008328c0; SetPath 0x008332f0; SetState 0x008326b0; Tick 0x00833f80; _TickPosition 0x00832210
- CPlayPoseAction: Init 0x00829cd0; SetCurStep 0x00829b30
- CPointingMissile: Init 0x0082fe60; Tick 0x008300d0
- CPracticeAction: Init 0x0082a0e0; Render 0x0082a290; SetCurStep 0x0082aff0; Tick 0x0082c1a0; _CheckItemLevel 0x0082a610
- CPrePoseAction: Init 0x0082c410; SetCurStep 0x0082c7e0; Tick 0x0082c5f0
- CPresent: Event_CreatureEnterScene 0x00817960; Event_CreatureLeaveScene 0x008196b0; Event_SkillDamageList 0x0081e000; Event_SkillEffectAdded 0x00819880; Event_TargetCreature 0x00814490; Init 0x0081ec80; OnAction 0x0081e5b0; Render 0x0081c5f0; SetScene 0x008169e0; _CameraTick 0x00810d00; _HitTest 0x0081a440; _LoadResource 0x0081d2c0; _OnCreatureDataChange 0x00818320; _OnMouse 0x0080f620; _SkillDamageShow 0x0081d720; _bus_move_to_action_begin 0x00812d00; _fishing_action_begin 0x008130a0; _lead_action_begin 0x00812700; _melee_action_begin 0x00811f00; _move_to_action_begin 0x00811b00; _play_pose_action_begin 0x00811d00; _practice_action_begin 0x00812b00; _preskill_action_begin 0x00812300; _range_action_begin 0x00812500; _sit_action_begin 0x00812900; _throw_action_begin 0x00812100
- CPresentAction: GetReleaseParam 0x0082cdc0
- CPresentCreature: AddAndPlayEffectInTime 0x0083cdb0; AddEffect 0x0083d180; Equip 0x00839610; EquipChange 0x0083a7c0; GetBodyPos 0x00836ef0; GetEffect 0x0083b0a0; GetNearestHitPos 0x00838c00; Init 0x0083cb60; OnAction 0x0083f4a0; OnBuffer 0x008408e0; OnDataChange 0x00840f00; OnGraphOpt 0x0083db50; PlayPose 0x0083ddf0; PlayPoseInTime 0x00838e30; RefreshEquitEff 0x0083d520; RemoveEffect 0x0083ba20; RemoveSchemeEffect 0x0083bcc0; Render 0x0083aad0; Ride 0x00840310; SetVisible 0x00836fc0; ShutdownEffect 0x0083b750; StopPose 0x00839180; Tick 0x0083fef0; UnRide 0x0083fa40; Unequip 0x0083a420; Unequip 0x00840f00; _BufferRefresh 0x00840cc0; _DrawInWeapon 0x00836e40; _DrawOutWeapon 0x00836d90; _MakePosDir 0x00837270; _OnModelChange 0x0083e710
- CPresentEvent: Event_AddCreEff 0x00860310; Event_CreChangeAppearance 0x00860800; Event_CreatureEnterBattle 0x00861180; Event_CreatureLeaveBattle 0x008613c0; Event_NoPKValueChange 0x00860a90; Event_UserHeadPicChanged 0x00860b30; Init 0x00861eb0; OnEvent_SkillEffectAdded 0x00861600; OnEvent_SkillEffectRemoved 0x008618a0; RecvEvent_GmShowHide 0x00860600
- CPresentNpc: Init 0x008420e0; IsNeedHitTest 0x00841fe0; OnDataChange 0x00841df0; Tick 0x00841cc0; _CheckCanLoot 0x00841f00; _OnModelChange 0x00841d20
- CPresentScene: AddEffect 0x00823890; AddMouseEffect 0x00821ca0; GetEffect 0x008220e0; RemoveEffect 0x00822950; ShutdownEffect 0x00822300; Tick 0x00822cc0
- CPresentUser: GetRealPoseName 0x008429b0; Init 0x008426a0; _LoadAppearance 0x00842db0; _OnModelChange 0x00843300
- CPresentWeapon: Init 0x00834950; Render 0x008344b0; Tick 0x008343c0; _OnPose 0x00834580
- CRangeAction: Init 0x0082d9e0; SetCurStep 0x0082df80; _EllipseMissileAttack 0x0082d5f0; _ParabolaMissileAttack 0x0082dc70; _PathAttack 0x0082d1f0; _TrackMissileAttack 0x0082d3e0
- CRegionMgr: Init 0x00870f00; MoveTo 0x0086f8f0; _AddRegionCache 0x0086db30; _OnMoveToNewRegion 0x0086e310
- CSceneMgr: GetRegionInfo 0x0086c080; Init 0x00870df0; _AddNpcInfo 0x0086d080; _AddRegionInfo 0x0086ece0; _BuildRegionInfoMap 0x0086fe10; _BuildSceneInfoMap 0x00870860
- CSceneObject: Init 0x0082e900; Render 0x0082eb30; Tick 0x0082eac0; _TickPosition 0x0082eba0
- CSitAction: Init 0x0082e2f0; SetCurStep 0x0082e470; Tick 0x0082e580
- CThrowAction: Init 0x00827ae0; SetCurStep 0x00827c80; Tick 0x00827dc0
- CTrackMissile: Init 0x008304b0; Tick 0x00830740; _OnTrack 0x00830430
- CUiCharacter: Event_CreatureEnterScene 0x0077f550; Event_CreatureModelChange 0x0077f7a0; Event_DeadPunish 0x00780aa0; FollowTarget 0x007808a0; OnEvent_CreBeAttack 0x0077f8b0; Tick 0x00783280; _CreatureBloodRefresh 0x0077f3b0; _FindTargetHeadIcon 0x00781c10
- CUiHelp: Event_CreatureAccpetTask 0x00785800; Event_CreatureFinishTask 0x00785920; OnItemLevelup 0x00785750
- CUiHotkeySetting: Init 0x00790610; LoadVirtualKey 0x0078e340; SetConfigType 0x00790700
- CUiInterfaceSetting: GetDefaultConfig 0x00792ed0; GetUserConfig 0x00790f40
- CUiKeySetting: Init 0x007998d0; Load 0x007997c0; _InsertNewKeySettingLine 0x00797fc0; _LoadVirtualKey 0x00797d30; _OnKeySettingDown 0x007970e0; _OnKeySettingUp 0x00798c90; _SetNewKey 0x007981d0; _VirtualKeyTranslate 0x00795c30
- CUiLevelUpGuide: _UpdateDungeonEditBox 0x00785c10; _UpdateMonsterEditBox 0x00785b50; _UpdateTaskEditBox 0x00785ef0
- CUiSystemMenu: Init 0x007bd020
- CUserOperation: Init 0x00878740; PushAction 0x00877e30; Tick 0x00878020; UserMoveTo 0x00877f00
- D3D8: SetIndices 0x00b2b8a0; SetStream 0x00b2b7b0
- EV_Actor: Build 0x00b71510
- EV_ActorInstance: Create 0x00b50270
- EV_SkelSkin: LinkActor 0x00b63fb0
- EvEngineActor: Load 0x00b45b60; LoadFromFile 0x00b42780
- EvRenderStreamD3d: CreateStream 0x00b3a020; CreateStream 0x00b3a100; LockGroup 0x00b395e0; ReleaseStream 0x00b392d0; ReleaseStream 0x00b393b0; UnlockGroup 0x00b38ed0
- SActionResult: Serialize 0x00428a80
- SAntiRobotQuestion: Serialize 0x006c44e0
- SCityWarUserKillRecord: Serialize 0x0073f800
- SConsign: Serialize 0x00733d30
- SDelRelation: Serialize 0x00738b20
- SDungeonTeammate: Serialize 0x006e02f0
- SEctypeTeammate: Serialize 0x00745860
- SHotKey: UpdateCode 0x00789ed0
- SHotKeyCode: LoadFromString 0x0078eb90
- SPVERank: Serialize 0x00730710
- SPVERebornAreaInfo: Serialize 0x00730940
- SPeachUserInfo: Serialize 0x00747ef0
- SRankDungeonLine: Serialize 0x006c1530
- SRankEquipGroup: Serialize 0x006c1050
- SRankEquipLine: Serialize 0x006c0d10
- SRankEquipPage: Serialize 0x006c0f60
- SRankLevLine: Serialize 0x006c1300
- SRankLevPage: Serialize 0x006c16d0
- SRelation: Serialize 0x00738890
- SReqTeacherPage: Serialize 0x006c2c20
- SReqTeacherPageLine: Serialize 0x006c2a60
- SSceneClass: GetAreaPK 0x00709e50; GetAreaReborn 0x00709d00; GetAreaTrigger 0x00709fb0; GetAreaUser 0x00709bb0
- SSchoolLine: Serialize 0x006c2620
- SSchoolPage: Serialize 0x006c2800
- SStall: Serialize 0x006c6960
- SStallTalkPage: Serialize 0x006c6ff0
- SStallTalkPageItem: Serialize 0x006c58b0
- SUserRelation: Serialize 0x0073d110
- UiLayerLogin: Event_LoginFail 0x007a2590
- UiLayerSelectCharacter: Init 0x007a8a60
- UiLayerSelectCharacter1: Init 0x007ab060
- UiLayerSelectCharacterBase: Event_ConnectServer 0x007a7ee0; OnClick_SelSvrOk 0x007a7fd0
- UiLayerWorld: ExecuteEvent 0x007af540; Init 0x007b0840; OnHint_NetStatus 0x007b0cf0
- ev_audio2::EV_AudioImp: LoadMp3 0x00403e60; LoadOgg 0x004037b0; LoadSound 0x00402d50; Play 0x00404e80; _InitDS 0x00401aa0; _Play 0x00404420; _SetMusicVolume 0x00405330; _SetSoundVolume 0x004051f0; _ShutdownMusic 0x00402970; _ThreadFunction 0x00402970; _TickDS 0x004025a0
- ev_audio2::EV_SoundData: Init 0x0040cdb0
- ev_audio2::EV_SoundInstance: IsPlaying 0x0040c770; Restore 0x00404d40; Restore 0x0040cbe0; SetVolume 0x0040c610; SetVolume 0x0040cb20; Stop 0x0040c930; Suspend 0x0040cb20; Tick 0x0040c500
- ev_audio2::EV_WavFile: Save 0x0040d260; SetData 0x0040cfd0

## Parte 2 — funções `ui*` por família

### uiItem (153)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| `uiItem_CheckCanUseItemUi` | ? | ? | check can use item ui (pelo nome) | lê (pelo nome) | nome | - |
| `uiItem_GetRefineCost` | ? | ? | get refine cost (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItem_GetRefineStoneResult` | ? | ? | get refine stone result (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItem_GetUpdateStoneResult` | ? | ? | get update stone result (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItem_Rider_CheckItemToIdentify` | ? | ? | rider check item to identify (pelo nome) | lê (pelo nome) | nome | - |
| `uiItem_Rider_GetItemInfo` | ? | ? | rider get item info (pelo nome) | lê (pelo nome) | nome | - |
| `uiItem_Rider_Smith` | ? | ? | rider smith (pelo nome) | AGE (pelo nome) | nome | - |
| `uiItemCanEquipSuitCast` | ? | ? | can equip suit cast (pelo nome) | lê (pelo nome) | tela | frm_suit_cast.lua |
| `uiItemCanItemDragIn` | ? | ? | can item drag in (pelo nome) | lê (pelo nome) | tela | frm_dakong_ex.lua, frm_gemstone_inlay.lua |
| `uiItemCanJujuDragIn` | ? | ? | can juju drag in (pelo nome) | lê (pelo nome) | tela | frm_suit_cast.lua |
| `uiItemCanRiderSpeedDragIn` | ? | ? | can rider speed drag in (pelo nome) | lê (pelo nome) | tela | frm_riderspeed_ex.lua |
| `uiItemCanSigned` | ? | ? | can signed (pelo nome) | lê (pelo nome) | tela | frm_sign.lua |
| `uiItemCanStoneDragIn` | ? | ? | can stone drag in (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemCanStoneRUAmuletDragIn` | ? | ? | can stone r u amulet drag in (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemCanStoneRUDragIn` | ? | ? | can stone r u drag in (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemCanStoneRUNimbusDragIn` | ? | ? | can stone r u nimbus drag in (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemCanUnsigned` | ? | ? | can unsigned (pelo nome) | lê (pelo nome) | tela | frm_sign_delete.lua |
| `uiItemCanUseItem` | ? | ? | can use item (pelo nome) | lê (pelo nome) | tela | frm_auto_bar.lua |
| `uiItemCheckBagItemEnchantClear` | ? | ? | check bag item enchant clear (pelo nome) | lê (pelo nome) | tela | frm_item_use_ex.lua |
| `uiItemCheckBagItemEquipCondition` | ? | ? | check bag item equip condition (pelo nome) | lê (pelo nome) | tela | frm_item_use_ex.lua |
| `uiItemCheckBagItemExist` | (obj) | true (medido) | Confere se o item ainda está na bolsa. | lê | medido | LUA-DO-CLIENTE.md:282; frm_auto_bar.lua |
| `uiItemCheckBagItemFishingHookItem` | ? | ? | check bag item fishing hook item (pelo nome) | lê (pelo nome) | tela | frm_item_use_ex.lua |
| `uiItemCheckBagItemGemmyClear` | ? | ? | check bag item gemmy clear (pelo nome) | lê (pelo nome) | tela | frm_item_use_ex.lua |
| `uiItemCheckBagItemGemmyItem` | ? | ? | check bag item gemmy item (pelo nome) | lê (pelo nome) | tela | frm_item_use_ex.lua |
| `uiItemCheckEquipedByPart` | ? | ? | check equiped by part (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemCheckSameBagItemByCoord` | ? | ? | check same bag item by coord (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemCheckTransToBinded` | ? | ? | check trans to binded (pelo nome) | lê (pelo nome) | tela | frm_item_use_ex.lua |
| `uiItemCheckWeaponMirageMatched` | ? | ? | check weapon mirage matched (pelo nome) | lê (pelo nome) | tela | frm_change_ex.lua |
| `uiItemCompose_GetComposeSkillInfo` | ? | ? | compose get compose skill info (pelo nome) | lê (pelo nome) | tela | frm_make_ex.lua |
| `uiItemCompose_GetItemBaseInfo` | ? | ? | compose get item base info (pelo nome) | lê (pelo nome) | tela | frm_make_ex.lua |
| `uiItemCompose_GetItemComposeInfo` | ? | ? | compose get item compose info (pelo nome) | lê (pelo nome) | tela | frm_make_ex.lua |
| `uiItemCompose_GetItemRichTextByIndex` | ? | ? | compose get item rich text by index (pelo nome) | lê (pelo nome) | tela | frm_make_ex.lua |
| `uiItemCompose_SendComposeItem` | ? | ? | compose send compose item (pelo nome) | AGE (pelo nome) | tela | frm_make_ex.lua |
| `uiItemCompose_StopComposeItem` | ? | ? | compose stop compose item (pelo nome) | AGE (pelo nome) | tela | frm_make_ex.lua |
| `uiItemDeleteItem` | (objectId) | ? | Apaga o item da bolsa (1 argumento). | AGE | WBOT | 02-api-do-jogo.md:56 |
| `uiItemDivideItem` | ? | ? | divide item (pelo nome) | AGE (pelo nome) | tela | frm_item_ex.lua |
| `uiItemEnchant_CheckAccompanyItem` | ? | ? | enchant check accompany item (pelo nome) | lê (pelo nome) | tela | frm_makestone_ex.lua |
| `uiItemEnchant_CheckCrystalItem` | ? | ? | enchant check crystal item (pelo nome) | lê (pelo nome) | tela | frm_makestone_ex.lua |
| `uiItemEnchant_CheckEnchantItem` | ? | ? | enchant check enchant item (pelo nome) | lê (pelo nome) | tela | frm_makestone_ex.lua |
| `uiItemEnchant_EnchantTheItem` | ? | ? | enchant enchant the item (pelo nome) | AGE (pelo nome) | tela | frm_makestone_ex.lua |
| `uiItemEnchant_GetEnchantResultItemInfo` | ? | ? | enchant get enchant result item info (pelo nome) | lê (pelo nome) | tela | frm_makestone_ex.lua |
| `uiItemEquipItem` | ? | ? | equip item (pelo nome) | AGE (pelo nome) | nome | - |
| `uiItemEquipItemByPart` | (oid, parte) | ? | Equipa o item na parte indicada. | AGE | WBOT | frm_item_ex.lua; 04-personagem-combate-loot.md:358 |
| `uiItemEquipItemByPartIgnoreTime` | ? | ? | equip item by part ignore time (pelo nome) | AGE (pelo nome) | tela | frm_practice_ex.lua |
| `uiItemFuse_Check_Item_Fuse` | ? | ? | fuse check item fuse (pelo nome) | lê (pelo nome) | tela | frm_blend_ex.lua |
| `uiItemFuse_Check_Item_IsTrump` | ? | ? | fuse check item is trump (pelo nome) | lê (pelo nome) | tela | frm_blend_ex.lua |
| `uiItemFuse_GetItemInfo` | ? | ? | fuse get item info (pelo nome) | lê (pelo nome) | tela | frm_blend_ex.lua |
| `uiItemFuse_GetItemObjectIdByWidget` | ? | ? | fuse get item object id by widget (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemFuse_GetResultItemInfo` | ? | ? | fuse get result item info (pelo nome) | lê (pelo nome) | tela | frm_blend_ex.lua |
| `uiItemFuse_Item_Fuse` | ? | ? | fuse item fuse (pelo nome) | AGE (pelo nome) | tela | frm_blend_ex.lua |
| `uiItemFuse_Item_Fuse_ResultMsg` | ? | ? | fuse item fuse result msg (pelo nome) | lê (pelo nome) | tela | frm_blend_ex.lua |
| `uiItemGetBagItemHintByObjectId` | (id) | string do tooltip | Texto do tooltip do item da bolsa (WBOT conta elementos de amuleto nele). | lê | WBOT | frm_auto_bar.lua; 11_loot.lua:176 |
| `uiItemGetBagItemHintByTableId` | ? | ? | get bag item hint by table id (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua, frm_gemstone_inlay.lua |
| `uiItemGetBagItemInfoByObjectId` | (obj) | tabela: TableId, Bind, IsLocked, Type, Level, EquipNeedLevel, NextUseTick, Count, Color... | Ficha do item da bolsa; .Count = pilha (medido). .Color 0 branco, 1 verde, 2 azul, 3 dourado vem só do WBOT, não medido. | lê | medido | LUA-DO-CLIENTE.md:106-107; bolsa_pela_memoria.py:7 |
| `uiItemGetBagItemMaskValueByCoord` | (bolsa, linha, col) | 0..1 (medido) | Mesma máscara de recarga, pela casa da bolsa. | lê | medido | LUA-DO-CLIENTE.md:281; frm_item_ex.lua |
| `uiItemGetBagItemMaskValueByObjectId` | (obj) | 0..1 (medido) | Máscara de recarga do item (igual à de skill; a recarga global vale para item). | lê | medido | LUA-DO-CLIENTE.md:280; frm_auto_bar.lua |
| `uiItemGetCanStickHoleCnt` | ? | ? | get can stick hole cnt (pelo nome) | lê (pelo nome) | tela | frm_dakong_ex.lua, frm_gemstone_inlay.lua |
| `uiItemGetCDInfoByObjectId` | ? | ? | get c d info by object id (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemGetChangeHeadPicDesc` | ? | ? | get change head pic desc (pelo nome) | lê (pelo nome) | tela | frm_disguise_ex.lua |
| `uiItemGetCurAppearance` | ? | ? | get cur appearance (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemGetCurEquipItemByPart` | (parte) | objectId, classe (ex.: 11746600, 4; parte 0 = arma) | O que está equipado na parte. WBOT passa constante EV_EQUIP_PART_* (MAINTRUMP, SUBTRUMP1, SUBTRUMP2). | lê | medido | LUA-DO-CLIENTE.md:302; 13_enc.lua:71 |
| `uiItemGetCurEquipModelByPart` | ? | ? | get cur equip model by part (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemGetCurModel` | ? | ? | get cur model (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemGetDefaultModelByPart` | ? | ? | get default model by part (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemGetEquipedItemHintByPart` | ? | ? | get equiped item hint by part (pelo nome) | lê (pelo nome) | tela | default_hint.lua, frm_concentrate.lua |
| `uiItemGetEquipedItemInfoByObjectId` | (obj) | a mesma ficha de `uiItemGetBagItemInfoByObjectId`, para item equipado (UpdateLevel = nível, SmithingLevel = +N) | ficha do equipado | lê | medido | LUA-DO-CLIENTE.md (uiItemGetEquipedItemInfoByObjectId) |
| `uiItemGetEquipLinkByPart` | ? | ? | get equip link by part (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemGetEquipParamByPart` | ? | ? | get equip param by part (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemGetHoleState` | ? | ? | get hole state (pelo nome) | lê (pelo nome) | tela | frm_gemstone_inlay.lua |
| `uiItemGetItemBagCount` | () | 4 (medido) | Quantas bolsas o personagem tem. | lê | medido | LUA-DO-CLIENTE.md:102; bolsa_pela_memoria.py:18 |
| `uiItemGetItemBagInfoByIndex` | (bolsa) índice base 0 | linhas, colunas, ocupadas, eQuest, flag2 | Tamanho e ocupação da bolsa; 1 = aba Quest; flag2=true = Expand Bag inutilizável. | lê | medido | LUA-DO-CLIENTE.md:103-104; system_data.lua |
| `uiItemGetItemClassInfoByTableIndex` | (tableId) | tabela de classe {Icon, Name, Value, CanTrade, CanDrop, InitCount...} | Nome e ficha de um tipo de item pelo TableId. | lê | medido | LUA-DO-CLIENTE.md:108; bolsa_pela_memoria.py:6 |
| `uiItemGetItemClassPtrByIndex` | ? | ? | get item class ptr by index (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemGetItemCommonBagInfoByIndex` | ? | ? | get item common bag info by index (pelo nome) | lê (pelo nome) | tela | frm_add_extend_bag.lua |
| `uiItemGetItemCoordByObjectId` | ? | ? | get item coord by object id (pelo nome) | lê (pelo nome) | tela | system_data.lua, frm_create_ex.lua |
| `uiItemGetItemInfoByCoord` | (bolsa, linha, coluna) base 0 | objectId, tableId (vazio = sem retorno) | Item numa casa da bolsa. | lê | medido | LUA-DO-CLIENTE.md:105; bolsa_pela_memoria.py:21 |
| `uiItemGetItemSystemInfo` | ? | ? | get item system info (pelo nome) | lê (pelo nome) | tela | system_data.lua, frm_add_extend_bag.lua |
| `uiItemGetMaAnRiderHintByIndex` | ? | ? | get ma an rider hint by index (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemGetMainWeaponNeedLevel` | ? | ? | get main weapon need level (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemGetPublicCDInfo` | ? | ? | get public c d info (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemGetSameItemInBag` | ? | ? | get same item in bag (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemGetSameItemInBagCount` | ? | ? | get same item in bag count (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemGetStickHoleCnt` | ? | ? | get stick hole cnt (pelo nome) | lê (pelo nome) | tela | frm_dakong_ex.lua, frm_gemstone_inlay.lua |
| `uiItemGetStickHoleCost` | ? | ? | get stick hole cost (pelo nome) | lê (pelo nome) | tela | frm_dakong_ex.lua |
| `uiItemGetStoneHint` | ? | ? | get stone hint (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemGetStoneQuality` | ? | ? | get stone quality (pelo nome) | lê (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemGetWeaponMirageHint` | ? | ? | get weapon mirage hint (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemGetWeaponMirageModel` | ? | ? | get weapon mirage model (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemIdentify_CheckItemToIdentify` | ? | ? | identify check item to identify (pelo nome) | lê (pelo nome) | tela | frm_build_ex.lua |
| `uiItemIdentify_GetItemInfo` | ? | ? | identify get item info (pelo nome) | lê (pelo nome) | tela | frm_build_ex.lua |
| `uiItemIdentify_GetItemObjectIdByWidget` | ? | ? | identify get item object id by widget (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemIdentify_ItemIdentify_Resultmsg` | ? | ? | identify item identify resultmsg (pelo nome) | lê (pelo nome) | tela | frm_build_ex.lua |
| `uiItemIdentify_ItemSureIdentify` | ? | ? | identify item sure identify (pelo nome) | AGE (pelo nome) | tela | frm_build_ex.lua |
| `uiItemIsCommandBagFull` | ? | ? | is command bag full (pelo nome) | lê (pelo nome) | tela | frm_practice_ex.lua |
| `uiItemMaAn_SetModelView` | ? | ? | ma an set model view (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnFindMaAn` | ? | ? | ma an find ma an (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetInfo` | ? | ? | ma an get info (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetPutCost` | ? | ? | ma an get put cost (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetRiderInfo` | ? | ? | ma an get rider info (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetSkillCnt` | ? | ? | ma an get skill cnt (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetSkillInfo` | ? | ? | ma an get skill info (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetSpecificSkillInfo` | ? | ? | ma an get specific skill info (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetSpecificTalentInfo` | ? | ? | ma an get specific talent info (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnGetTalentInfo` | ? | ? | ma an get talent info (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnIsExpand` | ? | ? | ma an is expand (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemMaAnPlusOpen` | ? | ? | ma an plus open (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnSendAddTelent` | ? | ? | ma an send add telent (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnSendGetOutMaAn` | ? | ? | ma an send get out ma an (pelo nome) | lê (pelo nome) | tela | frm_item_ex.lua |
| `uiItemMaAnSendPutIntoMaAn` | ? | ? | ma an send put into ma an (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnSendPutIntoMaAnIsSameType` | ? | ? | ma an send put into ma an is same type (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnSendSelectDefault` | ? | ? | ma an send select default (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| `uiItemMaAnState` | ? | ? | ma an state (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| `uiItemMoveItem` | ? | ? | move item (pelo nome) | AGE (pelo nome) | tela | frm_item_ex.lua |
| `uiItemPoints_CheckItemPointsByItemObjectId` | ? | ? | points check item points by item object id (pelo nome) | lê (pelo nome) | tela | frm_itempoint_ex.lua |
| `uiItemPoints_DoItemPointsItemByObjectid` | ? | ? | points do item points item by objectid (pelo nome) | AGE (pelo nome) | tela | frm_itempoint_ex.lua |
| `uiItemPutInFromBank` | ? | ? | put in from bank (pelo nome) | AGE (pelo nome) | tela | frm_item_ex.lua |
| `uiItemRefineStone` | ? | ? | refine stone (pelo nome) | AGE (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemReleaseItem` | (objectId, 0) | ? | Usa o item da bolsa sem abrir a tela. conta01: Fighting Healing Potion 242 para 241. Teleport Stone dentro da BC não saltou. | AGE | medido | LUA-DO-CLIENTE.md:244; bolsa_pela_memoria.py:199 |
| `uiItemRiderSpeed` | ? | ? | rider speed (pelo nome) | AGE (pelo nome) | tela | frm_riderspeed_ex.lua |
| `uiItemSafeSmithing_CheckSmith` | ? | ? | safe smithing check smith (pelo nome) | lê (pelo nome) | tela | frm_supercreate.lua |
| `uiItemSafeSmithing_GetSafeSmithInfo` | ? | ? | safe smithing get safe smith info (pelo nome) | lê (pelo nome) | tela | frm_supercreate.lua |
| `uiItemSafeSmithing_SureSafeSmith` | ? | ? | safe smithing sure safe smith (pelo nome) | AGE (pelo nome) | tela | frm_supercreate.lua |
| `uiItemSetStone` | ? | ? | set stone (pelo nome) | AGE (pelo nome) | tela | frm_gemstone_inlay.lua |
| `uiItemSetSuitJuju` | ? | ? | set suit juju (pelo nome) | AGE (pelo nome) | tela | frm_suit_cast.lua |
| `uiItemSigned` | ? | ? | signed (pelo nome) | AGE (pelo nome) | tela | frm_sign.lua |
| `uiItemSmithing_CheckItemToSmithing` | ? | ? | smithing check item to smithing (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua |
| `uiItemSmithing_CheckLuckItem` | ? | ? | smithing check luck item (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua |
| `uiItemSmithing_GetItemInfo` | ? | ? | smithing get item info (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua, frm_supercreate.lua |
| `uiItemSmithing_GetItemObjectIdByWidget` | ? | ? | smithing get item object id by widget (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemSmithing_GetItemSmithingData` | ? | ? | smithing get item smithing data (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua |
| `uiItemSmithing_GetSmithingItemInfo` | ? | ? | smithing get smithing item info (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua |
| `uiItemSmithing_GetSmithingItemSuccessRate` | ? | ? | smithing get smithing item success rate (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua |
| `uiItemSmithing_GetStringChangeFont_RichText` | ? | ? | smithing get string change font rich text (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua, frm_dakong_ex.lua |
| `uiItemSmithing_ItemSmithing_Resultmsg` | ? | ? | smithing item smithing resultmsg (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua |
| `uiItemSmithing_ItemSureSmithing` | ? | ? | smithing item sure smithing (pelo nome) | AGE (pelo nome) | tela | frm_create_ex.lua |
| `uiItemStickHole` | ? | ? | stick hole (pelo nome) | AGE (pelo nome) | tela | frm_dakong_ex.lua |
| `uiItemStoneCanSigned` | ? | ? | stone can signed (pelo nome) | lê (pelo nome) | tela | frm_gem_sign.lua |
| `uiItemStoneSigned` | ? | ? | stone signed (pelo nome) | AGE (pelo nome) | tela | frm_gem_sign.lua |
| `uiItemTakeOutStone` | ? | ? | take out stone (pelo nome) | AGE (pelo nome) | tela | frm_gemstone_inlay.lua |
| `uiItemUnequip` | (parte, -1, -1, -1) | ? | Desequipa a parte e manda para a 1a casa livre da bolsa (-1 = automático). | AGE | WBOT | frm_item_ex.lua; 13_enc.lua:176 |
| `uiItemUnsigned` | ? | ? | unsigned (pelo nome) | AGE (pelo nome) | tela | frm_sign_delete.lua |
| `uiItemUpdate_CheckUpdateWeaponItem` | (oid) | boolean (false = não pode encantar) | Confere se o talismã pode ser encantado. | lê | WBOT | 13_enc.lua:39; frm_practice_ex.lua |
| `uiItemUpdate_GenTrumpInfoAboutUpdate` | ? | ? | update gen trump info about update (pelo nome) | lê (pelo nome) | tela | frm_practice_ex.lua |
| `uiItemUpdate_GetBagTrumpInfo` | ? | ? | update get bag trump info (pelo nome) | lê (pelo nome) | tela | frm_practice_ex.lua |
| `uiItemUpdate_GetItemBindType` | (oid) | compara com EV_ITEM_BINDTYPE_BINDED | Tipo de vínculo do item no encantamento. | lê | WBOT | 02-api-do-jogo.md; frm_practice_ex.lua |
| `uiItemUpdate_GetItemInfo` | (oid) | nome, _, _, nimbus, maxNimbus, rich (6o = hint em texto rico) | Ficha do talismã na janela de encantamento. | lê | WBOT | 13_enc.lua:191; 04-personagem-combate-loot.md:355 |
| `uiItemUpdate_GetItemObjectIdByCoord` | ? | ? | update get item object id by coord (pelo nome) | lê (pelo nome) | tela | frm_create_ex.lua, frm_blend_ex.lua |
| `uiItemUpdate_GetItemObjectIdByWidget` | ? | ? | update get item object id by widget (pelo nome) | lê (pelo nome) | nome | - |
| `uiItemUpdate_GetTrumpTypeInfo` | ? | ? | update get trump type info (pelo nome) | lê (pelo nome) | tela | frm_practice_ex.lua |
| `uiItemUpdate_ItemUpdateStart` | (oid) | ? | Inicia o encantamento do talismã (igual ao OK da janela Enhance Talisman). | AGE | WBOT | 13_enc.lua:8; frm_practice_ex.lua |
| `uiItemUpdate_ItemUpdateStop` | ? | ? | update item update stop (pelo nome) | AGE (pelo nome) | tela | frm_practice_ex.lua |
| `uiItemUpdateStone` | ? | ? | update stone (pelo nome) | AGE (pelo nome) | tela | frm_gemrefine_ex.lua |
| `uiItemUseChangeHeadPic` | ? | ? | use change head pic (pelo nome) | AGE (pelo nome) | tela | frm_disguise_ex.lua |

### uiUser (82)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiUserAddAttr | ? | ? | adiciona ponto de atributo (pelo nome) | AGE | nome | nenhuma tela citou |
| uiUserAttrChange | ? | ? | mudança de atributo (pelo nome) | ? | nome | nenhuma tela citou |
| uiUserAttrModify | ? | ? | modifica atributo (pelo nome) | ? | nome | nenhuma tela citou |
| uiUserCallRemind | ? | ? | chama o lembrete do usuário, o "!" (pelo nome) | AGE | tela | frm_help_prompt_ex.lua |
| uiUserCanRevive | `()` | `false` vivo (boolean); morto ainda não medido | diz se posso reviver agora | lê | medido | LUA-DO-CLIENTE.md:51; reviver_pelo_jogo.py; WBOT 02-api-do-jogo.md:163 |
| uiUserCanReviveWithItem | ? | ? | diz se posso reviver com item (pelo nome) | lê | tela | frm_dead_ex.lua |
| uiUserCanTransferItem | ? | ? | diz se posso transferir item (pelo nome) | lê | nome | nenhuma tela citou |
| uiUserCurrentCombatPetAttack | ? | ? | pet de combate: modo atacar (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserCurrentCombatPetDefence | ? | ? | pet de combate: modo defender (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserCurrentCombatPetPassive | ? | ? | pet de combate: modo passivo (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserCurrentCombatPetRecall | ? | ? | recolhe o pet de combate (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserCurrentCombatPetRelease | ? | ? | solta/chama o pet de combate (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserCurrentCombatPetReturn | ? | ? | pet de combate volta ao dono (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserExcludeItemTypeForAutoRevive | ? | ? | tira um tipo de item do auto-reviver (pelo nome) | AGE | tela | frm_dead_ex.lua |
| uiUserGetAreaPkColor | ? | ? | cor de PK da área (pelo nome) | lê | tela | lay_world_ex.lua |
| uiUserGetCurrentCombatPetData | ? | ? | dados do pet de combate atual (pelo nome) | lê | tela | shortcut_ex.lua |
| uiUserGetCurrentCombatPetInfo | `()` | voltou vazio (a doc diz só "sem argumento certo ainda"; o motivo não está registrado) | info do pet de combate atual (pelo nome); argumento certo ainda não achado | lê | medido | LUA-DO-CLIENTE.md:88-90; frm_combat_pet_ex.lua |
| uiUserGetCurrentNonCombatPetInfo | ? | ? | info do pet que não é de combate (pelo nome) | lê | tela | frm_item_use_ex.lua |
| uiUserGetDeadPunish | ? | ? | punição de morte (pelo nome) | lê | tela | frm_dead_ex.lua |
| uiUserGetFollowNpcInfo | ? | ? | info do NPC que segue o personagem (pelo nome) | lê | nome | nenhuma tela citou |
| uiUserGetNpcTargetInfo | ? | ? | info do NPC alvo (pelo nome) | lê | tela | expression.lua, system_data.lua |
| uiUserGetRemindConfig | ? | ? | configuração dos lembretes (pelo nome) | lê | nome | nenhuma tela citou |
| uiUserGetRemindCount | `()` | `1` com o "!" do convite, `0` sem | quantos lembretes (o "!") há | lê | medido | LUA-DO-CLIENTE.md:69; frm_help_prompt_ex.lua |
| uiUserGetSceneResID | `()` | `1` (número, id da cena) | id da cena atual; cruza com `scenes.csv` (17 = world2, 56 = world4) | lê | medido | LUA-DO-CLIENTE.md:44; grade_do_evp.py:5 |
| uiUserGetSelfPtr | ? | ? | ponteiro do próprio personagem (pelo nome) | lê | tela | expression.lua |
| uiUserGetTargetDistance | `()` (WBOT chama dentro de pcall) | `310.16` (número; escala própria, unidade a conferir) | distância ao alvo atual | lê | medido | LUA-DO-CLIENTE.md:39; WBOT 10_caca.lua:301 (pcall) |
| uiUserGetTargetInfo | `()` | `id, nome, nome, é_npc?, nível, ?, ?, userdata (WBOT lê como ícone), hp, hp_max, {..}, mp, mp_max, {}, 0`; `id==0` = sem alvo | tudo sobre o alvo atual; no bot, base de `tab_pelo_jogo`; 1ª fonte do NOME do alvo (`nome_do_alvo`) | lê | medido | LUA-DO-CLIENTE.md:38; frm_target_ex.lua; WBOT 03_alvo.lua:27 |
| uiUserHelpActiveCapture | ? | ? | ativa a captura da ajuda de novato (pelo nome) | AGE | tela | new_player_help.lua |
| uiUserHelpCloseCapture | ? | ? | fecha a captura da ajuda de novato (pelo nome) | AGE | tela | new_player_help.lua |
| uiUserHelpFindNpcCountByTableId | ? | ? | quantos NPCs daquele id de tabela (pelo nome) | lê | tela | expression.lua |
| uiUserHelpFindNpcObjectIdListByTableId | `(tableId)` (pcall) | objectId (número) ou tabela de objectIds dos NPCs daquele tipo na cena | acha os NPCs/objetos do tipo; base de rota do WBOT | lê | WBOT | Descobertas/02-api-do-jogo.md:107; testes/prelude.lua:92 |
| uiUserHelpGetCaptureInfo | ? | ? | info da captura da ajuda (pelo nome) | lê | tela | new_player_help.lua |
| uiUserHelpGetCaptureList | ? | ? | lista de capturas da ajuda (pelo nome) | lê | tela | new_player_help.lua |
| uiUserHelpGetCurrentCaptureId | ? | ? | id da captura atual da ajuda (pelo nome) | lê | tela | new_player_help.lua |
| uiUserHelpGetDistanceByClassId | ? | ? | distância até o NPC do tipo (pelo nome) | lê | tela | expression.lua |
| uiUserHelpGetSystemPtr | ? | ? | ponteiro do sistema de ajuda (pelo nome) | lê | tela | frm_newplay_ex.lua, new_player_help.lua |
| uiUserHelpHideNpcHelpHint | ? | ? | esconde a dica de ajuda do NPC (pelo nome) | AGE | tela | expression.lua, main.lua |
| uiUserHelpInteractiveByClassId | `(tableId do NPC)` | nenhum | fala com o NPC mais próximo daquele tipo; WBOT usa em produção e enfileira | AGE ⚠ derrubou (WBOT: com OBJETO no lugar do tipo derrubava a conexão; PONTEIROS.md:800) | WBOT | Descobertas/02-api-do-jogo.md:82 e :189; expression.lua |
| uiUserHelpShowNpcHelpHint | ? | ? | mostra a dica de ajuda dos NPCs (pelo nome) | AGE | tela | expression.lua |
| uiUserHelpShowOneNpcHelpHint | ? | ? | mostra a dica de um NPC (pelo nome) | AGE | tela | expression.lua |
| uiUserHelpShowUiHelpHint | ? | ? | mostra dica de ajuda da interface (pelo nome) | AGE | tela | expression.lua |
| uiUserHelpShowUiKeyWordHelpHint | ? | ? | mostra dica de palavra-chave (pelo nome) | AGE | tela | expression.lua |
| uiUserHelpShowUiTaskItemHelpHint | ? | ? | mostra dica de item de tarefa (pelo nome) | AGE | tela | expression.lua |
| uiUserIsDead | `()` | `false` (boolean) | personagem morto? sem ler tela | lê | medido | LUA-DO-CLIENTE.md:36; WBOT 90_tick.lua:10 |
| uiUserIsInArena | ? | ? | está na arena? (pelo nome) | lê | tela | frm_item_ex.lua, frm_saddle.lua |
| uiUserIsInArenaWar | ? | ? | está em guerra de arena? (pelo nome) | lê | nome | nenhuma tela citou |
| uiUserIsRide | `()` | `true` montado (boolean) | montado? | lê | medido | LUA-DO-CLIENTE.md:37 (o WBOT não usa: detecta montaria por efeito 2001, 04-personagem-combate-loot.md:79) |
| uiUserResetCamera | ? | ? | reseta a câmera (pelo nome) | AGE | tela | lay_world_ex.lua |
| uiUserRevive | `()` sem argumento | nenhum | revive o personagem; WBOT chama a cada 3 s quando `uiUserCanRevive()` é true. Bot só mede, ainda não troca o clique | AGE | WBOT | Descobertas/02-api-do-jogo.md:163; reviver_pelo_jogo.py:4 |
| uiUserReviveWithItem | ? | ? | revive usando item (pelo nome); só citada na decisão de reviver por comando | AGE | tela | frm_dead_ex.lua; docs/decisoes/damage.md:99 |
| uiUserReviveWithMaAn | ? | ? | revive pela opção "MaAn" (significado ?); só citada na decisão | AGE | tela | frm_dead_ex.lua; docs/decisoes/damage.md:99 |
| uiUserSetTarget | `(objectId)`; `0` limpa a mira. Roda em `lua`, não em `valor` | nenhum (`tostring` dela dá erro) | mira o objeto por id; confirmar relendo `uiUserGetTargetInfo` e o TARGET_ID da memória | AGE | medido | LUA-DO-CLIENTE.md:224 (provado 07/12/2026); tab_pelo_jogo.py:106; FaustoBot TargetById.cs:7 |
| uiUserToggleAttribute | ? | ? | abre/fecha a janela de atributos (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserToggleCalendar | ? | ? | abre/fecha o calendário (pelo nome) | AGE | tela | frm_calendar.lua, lay_world_ex.lua |
| uiUserToggleConnection | ? | ? | abre/fecha a janela de conexão/amigos (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserToggleCrystalShop | ? | ? | abre/fecha a loja de cristal (pelo nome) | AGE | nome | nenhuma tela citou |
| uiUserToggleDungeon | ? | ? | abre/fecha a janela de dungeon (pelo nome) | AGE | tela | lay_world_ex.lua |
| uiUserToggleGuild | ? | ? | abre/fecha a janela de guilda (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserToggleItem | `()` sem argumento | nenhum | abre/fecha a bolsa. FaustoBot só chama se `uiGetglobal("layWorld.frmItemEx"):getVisible()` estiver falso | AGE | Fausto | BagButton.cs:14; PcpBot.cs:1763 |
| uiUserTogglePointShop | ? | ? | abre/fecha a loja de pontos (pelo nome) | AGE | nome | nenhuma tela citou |
| uiUserToggleSkill | ? | ? | abre/fecha a janela de skills (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserToggleStall | ? | ? | abre/fecha a barraca (pelo nome) | AGE | tela | lay_world.lua |
| uiUserToggleSystem | ? | ? | abre/fecha o menu do sistema (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserToggleTask | ? | ? | abre/fecha a janela de tarefas (pelo nome) | AGE | tela | shortcut_ex.lua |
| uiUserToggleWorldMap | ? | ? | abre/fecha o mapa-múndi (pelo nome) | AGE | tela | lay_world_ex.lua |
| uiUserTradAgree | ? | ? | aceita o pedido de troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |
| uiUserTradCheckDistance | ? | ? | confere a distância para trocar (pelo nome) | lê | tela | frm_businessptop_ex.lua |
| uiUserTradGetOtherInfo | ? | ? | info do outro jogador na troca (pelo nome) | lê | tela | frm_businessptop_ex.lua |
| uiUserTradRefuse | ? | ? | recusa o pedido de troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |
| uiUserTradRequest | ? | ? | pede troca a um jogador (pelo nome) | AGE | nome | nenhuma tela citou |
| uiUserTradRequestEx | ? | ? | pede troca (variante Ex, pelo nome) | AGE | tela | frm_friends_ex.lua |
| uiUserTradeAddItem | ? | ? | põe item na troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |
| uiUserTradeCancel | ? | ? | cancela a troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |
| uiUserTradeConfirm | ? | ? | confirma a troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |
| uiUserTradeGetItemHintByObjectId | ? | ? | texto de dica do item da troca (pelo nome) | lê | tela | frm_businessptop_ex.lua |
| uiUserTradeGetItemInfoByObjectId | ? | ? | info do item da troca (pelo nome) | lê | tela | frm_businessptop_ex.lua |
| uiUserTradeGetMyTradeItemList | ? | ? | lista dos meus itens na troca (pelo nome) | lê | nome | nenhuma tela citou |
| uiUserTradeGetOtherTradeItemList | ? | ? | lista dos itens do outro na troca (pelo nome) | lê | tela | frm_businessptop_ex.lua |
| uiUserTradeGetUserTradeInfo | ? | ? | info geral da troca (pelo nome) | lê | tela | frm_businessptop_ex.lua |
| uiUserTradeLock | ? | ? | trava minha oferta na troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |
| uiUserTradeRemoveItem | ? | ? | tira item da troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |
| uiUserTradeSetMoney | ? | ? | define o dinheiro da troca (pelo nome) | AGE | tela | frm_businessptop_ex.lua |

### uiGuild (72)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiGuildWar_AddGuildWarMember | ? | ? | add guild war member da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_DeclareGuildWar | ? | ? | declare guild war da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetCanDeclareGuildList | ? | ? | lê: can declare guild list da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetDeclareGuildList | ? | ? | lê: declare guild list da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetDeclareGuildWarMoney | ? | ? | lê: declare guild war money da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetGuildWarKillRecord | ? | ? | lê: guild war kill record da guerra de guilda (pelo nome) | lê | tela | frm_almaintegral.lua, frm_guildpk_ex.lua |
| uiGuildWar_GetGuildWarMemberInfo | ? | ? | lê: guild war member info da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetGuildWarMemberKillRecord | ? | ? | lê: guild war member kill record da guerra de guilda (pelo nome) | lê | tela | frm_almaintegral.lua, frm_guildpk_ex.lua |
| uiGuildWar_GetGuildWarMemberKillState | ? | ? | lê: guild war member kill state da guerra de guilda (pelo nome) | lê | nome | - |
| uiGuildWar_GetGuildWarTopKillRecord | ? | ? | lê: guild war top kill record da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetGuildWarType | ? | ? | lê: guild war type da guerra de guilda (pelo nome) | lê | nome | - |
| uiGuildWar_GetLastGuildWarTime | ? | ? | lê: last guild war time da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetNextGuildWarTime | ? | ? | lê: next guild war time da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_GetTopKillerNum | ? | ? | lê: top killer num da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_IsInGuildWarTime | ? | ? | confere: is in guild war time da guerra de guilda (pelo nome) | lê | nome | - |
| uiGuildWar_IsOpen | ? | ? | confere: is open da guerra de guilda (pelo nome) | lê | tela | frm_guildpk_ex.lua |
| uiGuildWar_RemoveGuildWarMember | ? | ? | remove guild war member da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_SendCanDeclareGuild | ? | ? | pede ao servidor: can declare guild da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_SendDeclareGuildList | ? | ? | pede ao servidor: declare guild list da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_SendGuildWarKillRecord | ? | ? | pede ao servidor: guild war kill record da guerra de guilda (pelo nome) | AGE | tela | frm_almaintegral.lua, frm_guildpk_ex.lua |
| uiGuildWar_SendGuildWarMemberInfo | ? | ? | pede ao servidor: guild war member info da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_SendGuildWarMemberKillRecord | ? | ? | pede ao servidor: guild war member kill record da guerra de guilda (pelo nome) | AGE | tela | frm_almaintegral.lua, frm_guildpk_ex.lua |
| uiGuildWar_SendGuildWarTopKillRecord | ? | ? | pede ao servidor: guild war top kill record da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_SendGuildWarType | ? | ? | pede ao servidor: guild war type da guerra de guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuildWar_UserEnterDungeon | ? | ? | user enter dungeon da guerra de guilda (pelo nome) | AGE | tela | frm_guildpk_ex.lua |
| uiGuildWar_UserLeaveDungeon | ? | ? | user leave dungeon da guerra de guilda (pelo nome) | AGE | nome | - |
| uiGuild_AddGuildBund | ? | ? | add guild bund da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_AddMember | ? | ? | add member da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_ChangGuildBankMoney | ? | ? | chang guild bank money da guilda (pelo nome) | AGE | tela | frm_guildwarehouse_ex.lua |
| uiGuild_ChangeLeader | ? | ? | change leader da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_CheckApplyGuildWarTime | ? | ? | confere: check apply guild war time da guilda (pelo nome) | lê | tela | frm_newcitywar_ex.lua |
| uiGuild_CheckCanTransferItem | ? | ? | confere: check can transfer item da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_CheckItemTimeLimit | ? | ? | confere: check item time limit da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_CheckSetOfficial | ? | ? | confere: check set official da guilda (pelo nome) | lê | tela | frm_guild_ex.lua |
| uiGuild_CheckUserItemIsValued | ? | ? | confere: check user item is valued da guilda (pelo nome) | lê | tela | frm_buy_ex.lua, frm_guildwarehouse_ex.lua |
| uiGuild_CreateNewGuild | ? | ? | create new guild da guilda (pelo nome) | AGE | tela | frm_guild_ex.lua |
| uiGuild_DelGuildBund | ? | ? | del guild bund da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_GetBundGuildsInfo | ? | ? | lê: bund guilds info da guilda (pelo nome) | lê | tela | frm_guildindexpage_ex.lua |
| uiGuild_GetGuildBankInfo | ? | ? | lê: guild bank info da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_GetGuildBankItemByLineCol | ? | ? | lê: guild bank item by line col da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_GetGuildBankMaxPageLineCol | ? | ? | lê: guild bank max page line col da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_GetGuildBankMoney | ? | ? | lê: guild bank money da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_GetGuildData | ? | ? | lê: guild data da guilda (pelo nome) | lê | tela | frm_almaintegral.lua, frm_citywar_ex.lua |
| uiGuild_GetGuildHistoryData | ? | ? | lê: guild history data da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_GetHouseHoldNameList | ? | ? | lê: house hold name list da guilda (pelo nome) | lê | tela | frm_guildindexpage_ex.lua |
| uiGuild_GetMemberHouseHold | ? | ? | lê: member house hold da guilda (pelo nome) | lê | tela | frm_guild_ex.lua, frm_guildindexpage_ex.lua |
| uiGuild_GetMemberInfoByName | ? | ? | lê: member info by name da guilda (pelo nome) | lê | tela | frm_guild_ex.lua, frm_guildindexpage_ex.lua |
| uiGuild_GetRepute | ? | ? | lê: repute da guilda (pelo nome) | lê | nome | - |
| uiGuild_GetRequestList | ? | ? | lê: request list da guilda (pelo nome) | lê | tela | frm_guildregister_ex.lua |
| uiGuild_GetSelfAboutRegister | ? | ? | lê: self about register da guilda (pelo nome) | lê | tela | frm_guildregister_ex.lua |
| uiGuild_GetValuedItemTradeTimeLimit | ? | ? | lê: valued item trade time limit da guilda (pelo nome) | lê | tela | frm_guildwarehouse_ex.lua |
| uiGuild_GuildDataQuery | ? | ? | guild data query da guilda (pelo nome) | AGE | tela | frm_almaintegral.lua, frm_guildindexpage_ex.lua |
| uiGuild_InviteFromList | ? | ? | invite from list da guilda (pelo nome) | AGE | tela | frm_guildregister_ex.lua |
| uiGuild_InviteInTeam | ? | ? | invite in team da guilda (pelo nome) | AGE | tela | frm_guild_ex.lua |
| uiGuild_ItemPutInGuildBank | ? | ? | item put in guild bank da guilda (pelo nome) | AGE | tela | frm_guildwarehouse_ex.lua |
| uiGuild_NpcDialogCheckDistance | ? | ? | confere: npc dialog check distance da guilda (pelo nome) | lê | tela | frm_warehouse_ex.lua |
| uiGuild_OfficialToName | ? | ? | converte: official to name da guilda (pelo nome) | lê | tela | frm_guild_ex.lua |
| uiGuild_PopPopmenu | ? | ? | pop popmenu da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_QueryGuildBankHistory | ? | ? | query guild bank history da guilda (pelo nome) | AGE | tela | frm_guildwarehouse_ex.lua |
| uiGuild_RegisterPopupUser | ? | ? | register popup user da guilda (pelo nome) | AGE | tela | frm_guildregister_ex.lua |
| uiGuild_RegisterReqList | ? | ? | register req list da guilda (pelo nome) | AGE | tela | frm_guildregister_ex.lua |
| uiGuild_RemoveMember | ? | ? | remove member da guilda (pelo nome) | AGE | tela | frm_guild_ex.lua, frm_guildindexpage_ex.lua |
| uiGuild_ReqFreshRequestList | ? | ? | req fresh request list da guilda (pelo nome) | AGE | tela | frm_guildregister_ex.lua |
| uiGuild_SetBulletin | ? | ? | set bulletin da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_SetDestroy | ? | ? | set destroy da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_SetHouseHoldName | ? | ? | set house hold name da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_SetMemberHouseHold | ? | ? | set member house hold da guilda (pelo nome) | AGE | tela | frm_guild_ex.lua |
| uiGuild_SetMemberOfficial | ? | ? | set member official da guilda (pelo nome) | AGE | tela | frm_guild_ex.lua |
| uiGuild_SetMemberTitle | ? | ? | set member title da guilda (pelo nome) | AGE | tela | frm_guildindexpage_ex.lua |
| uiGuild_TakeOutGuildBankItem | ? | ? | take out guild bank item da guilda (pelo nome) | AGE | tela | frm_guildwarehouse_ex.lua |
| uiGuild_TakeOutGuildBankItemByCoord | ? | ? | take out guild bank item by coord da guilda (pelo nome) | AGE | tela | frm_item_ex.lua |
| uiGuild_UnRegisterReqList | ? | ? | un register req list da guilda (pelo nome) | AGE | tela | frm_guildregister_ex.lua |

### uiGet (58)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| `uiGetAccount` | ? | ? | conta logada (pelo nome) | lê | nome | - |
| `uiGetAttenuation` | ? | ? | atenuação (pelo nome) | lê | tela | frm_target_ex.lua |
| `uiGetAutoHintPosition` | ? | ? | posição automática da dica (pelo nome) | lê | nome | - |
| `uiGetAutoReviveTimeLeft` | ? | ? | tempo que falta para o renascer automático (pelo nome) | lê | tela | frm_dead_ex.lua |
| `uiGetBagItemInfoByTableIndex` | (tableId) | `n, objectId`; `0` sem o item | quantas unidades de um tipo há na bolsa comum + ObjectId de uma pilha. Não vê a aba Quest (WBOT) | lê | medido | 20_quest.lua:1085, system_data.lua |
| `uiGetBagItemInfoByType` | ? | ? | info de item da bolsa por tipo (pelo nome) | lê | tela | frm_create_ex.lua, frm_concentrate.lua |
| `uiGetCanReviveTimeLeft` | () | segundos que faltam (segundo o WBOT) | quanto falta para poder reviver | lê | WBOT | 90_tick.lua:65 (via 02-api-do-jogo.md:228), frm_dead_ex.lua |
| `uiGetChild` | ? (a forma (w, nome) é do `SAPI.GetChild`, outra função) | ? | acha o filho de um widget (pelo nome) | lê ⚠ derrubou: com STRING no lugar do widget derrubou o cliente (LUA-DO-CLIENTE.md:82; reset-de-time.md:715) | medido | LUA-DO-CLIENTE.md:82, api_global.lua |
| `uiGetCommonPath` | ? | ? | caminho comum de arquivos (pelo nome) | lê | tela | frm_help_ex.lua, frm_newplay_ex.lua |
| `uiGetConfigureEntry` | ("game","TrumpNimbusLock") | `"true"`/`"false"` (texto) | lê uma entrada da configuração do jogo; o WBOT lê TrumpNimbusLock | lê | WBOT | 13_enc.lua:222, chat_ex.lua |
| `uiGetCurDrag` | ? | ? | nome do widget de origem do arrastar atual (pelo nome; WBOT cita uiGetglobal(drag) em outra chamada) | lê | tela | shortcut_ex.lua |
| `uiGetCurrentPoint` | ? | ? | ponto atual (pelo nome) | lê | nome | - |
| `uiGetCurrentURL` | ? | ? | endereço web atual da janela de ajuda (pelo nome) | lê | tela | frm_help_prompt_ex.lua |
| `uiGetDefaultHint` | ? | ? | dica padrão (pelo nome) | lê | tela | frm_task_ex.lua, frm_task_list_ex.lua |
| `uiGetDungeonInfo` | ? | ? | info de masmorra (pelo nome) | lê | tela | frm_coliseum_ex.lua |
| `uiGetDungeonIsOpen` | ? | ? | se a masmorra está aberta (pelo nome) | lê | tela | frm_coliseum_ex.lua, frm_coliseumrakings_ex.lua |
| `uiGetDungeonSetting` | ? | ? | configuração da masmorra (pelo nome) | lê | tela | frm_createroom_ex.lua |
| `uiGetEctypeInfo` | ? | ? | info de cave/ectype (pelo nome) | lê | nome | - |
| `uiGetEctypeIsOpen` | ? | ? | se o ectype está aberto (pelo nome) | lê | nome | - |
| `uiGetEctypeLevRange` | ? | ? | faixa de nível do ectype (pelo nome) | lê | nome | - |
| `uiGetEctypeSetting` | ? | ? | configuração do ectype (pelo nome) | lê | nome | - |
| `uiGetEditBoxAutoSizeRect` | ? | ? | retângulo de auto-tamanho de caixa de texto (pelo nome) | lê | nome | - |
| `uiGetExtraMaanCnt` | ? | ? | contagem extra da montaria (pelo nome) | lê | tela | frm_saddle.lua |
| `uiGetGameCursor` | ? | ? | cursor do jogo (pelo nome) | lê | tela | api_global.lua, frm_item_ex.lua |
| `uiGetGameModelInfo` | ? | ? | info de modelo 3D do jogo (pelo nome) | lê | tela | api_global.lua |
| `uiGetGameViewRect` | () | `vx, vy, vw, vh` | área de desenho do jogo (o WBOT usa para limitar o arrasto de janela) | lê | WBOT | 02-api-do-jogo.md:151, chat_ex.lua |
| `uiGetGodGainExp` | ? | ? | ganho de EXP de divindade (pelo nome) | lê | tela | frm_user_ex.lua |
| `uiGetGodGainNp` | ? | ? | ganho de NP de divindade (pelo nome) | lê | tela | frm_user_ex.lua |
| `uiGetImage` | ? | ? | imagem de um widget/recurso (pelo nome) | lê | tela | api_global.lua |
| `uiGetItemInfo` | ? | ? | info de item (pelo nome) | lê | tela | frm_pointshop.lua |
| `uiGetKeyCode` | ? | ? | código de tecla (pelo nome) | lê | nome | - |
| `uiGetKeyName` | ? | ? | nome de tecla (pelo nome) | lê | tela | chat_ex.lua, default_theme.lua |
| `uiGetListBoxItemRect` | ? | ? | retângulo de um item de lista (pelo nome) | lê | nome | - |
| `uiGetListBoxPickItem` | ? | ? | item escolhido de uma lista (pelo nome) | lê | tela | frm_friends_ex.lua, frm_guildindexpage_ex.lua |
| `uiGetMaanAttrib` | ? | ? | atributos da montaria (pelo nome) | lê | tela | frm_saddle.lua |
| `uiGetMoneyShowStyle` | ? | ? | estilo de exibição de dinheiro (pelo nome) | lê | tela | api_global.lua |
| `uiGetMonthInfo` | ? | ? | info do mês do calendário (pelo nome) | lê | tela | frm_calendar.lua |
| `uiGetMousePosition` | () | `mx, my` | posição do mouse (o WBOT detecta "jogador mexeu") | lê | WBOT | 50_ui.lua:145, chat_ex.lua |
| `uiGetMyInfo` | (chave) | "Hp" `hp, max`; "MpSp" `mana, max`; "Exp" `nível, xp, xp do nível`; "Money" `livre, bound`; "Role" `nome, ?, ?, ícone` (o 2º/3º NÃO são a classe, LUA-DO-CLIENTE.md:289); "EffectList" tabela de ids; "Np" `np, max`, "ObjectId", "PhyDamage", "Str", "Dex", "Con", "Wit", "Pk", "Tire". "Mp" e "Level" voltam nil. "Authority" (GM) só citado pelo WBOT, não medido | lê dados do próprio personagem pela chave | lê | medido | LUA-DO-CLIENTE.md:101,289,290; compra_pela_memoria.py:40, expression.lua |
| `uiGetNowMSecond` | ? | ? | hora atual em milissegundos (pelo nome) | lê | nome | - |
| `uiGetNowSecond` | ? | ? | hora atual em segundos (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| `uiGetNowTimeString` | ? | ? | hora atual em texto (pelo nome) | lê | nome | - |
| `uiGetPartyInfo` | (0) | `"Wizard", ""` (classe) | classe/party | lê | medido | LUA-DO-CLIENTE.md:294, frm_argescale_pve.lua |
| `uiGetPetDataIdByCurrentSelect` | ? | ? | id de dados do pet selecionado (pelo nome) | lê | tela | frm_pet_ex.lua |
| `uiGetPopupMenu` | ? | ? | menu popup (pelo nome) | lê | tela | frm_top10_ex.lua, loot_body_ex.lua |
| `uiGetRoleName` | ? | ? | nome do personagem (pelo nome) | lê | nome | - |
| `uiGetScriptSaveInfo` | ? | ? | info de gravação de script (pelo nome) | lê | nome | - |
| `uiGetServerLocalTime` | () | segundos (ex.: `1796063620`) | relógio do servidor | lê | medido | LUA-DO-CLIENTE.md:296, frm_coliseumroominfo_ex.lua |
| `uiGetServerName` | ? | ? | nome do servidor (pelo nome) | lê | nome | - |
| `uiGetServerTime` | ? | ? | hora do servidor (pelo nome) | lê | tela | frm_addbag_ex.lua, frm_argescale_pve.lua |
| `uiGetSexInfo` | ? | ? | sexo do personagem (pelo nome) | lê | nome | - |
| `uiGetStoneLevel` | ? | ? | nível de pedra (pelo nome) | lê | nome | - |
| `uiGetStringWidth` | ? | ? | largura de um texto na fonte (pelo nome) | lê | tela | chat_ex.lua |
| `uiGetUserCommonConfigEntry` | ? | ? | entrada de configuração comum do usuário (pelo nome) | lê | nome | - |
| `uiGetUserConfig` | (chave) | string (segundo o WBOT) | lê config do usuário por chave (par de uiSetUserConfig; só vai a disco/servidor quando o personagem sai direito) | lê | WBOT | 00_base.lua:127, frm_auto_bar.lua |
| `uiGetUserConfigEntry` | ? | ? | entrada de configuração do usuário (pelo nome) | lê | nome | - |
| `uiGetWidgetLocalRect` | ? | ? | retângulo local de um widget (pelo nome) | lê | tela | chat_ex.lua, frm_item_ex.lua |
| `uiGetWidgetRect` | (widget) | `x, y, w, h` (1 a 4 retornos) | posição e tamanho de um widget (o WBOT clica no centro: x+w/2, y+h/2) | lê | WBOT | 20_quest.lua:1004, chat_ex.lua |

### uiSkill (45)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| `uiSkillIsSkillActive` | ? | ? | se a skill está ativa (pelo nome) | lê | nome | - |
| `uiSkill_AddLifeSkillLevel` | ? | ? | sobe o nível de skill de vida (pelo nome) | AGE | nome | - |
| `uiSkill_AddTalentLevelByIndex` | ? | ? | sobe o nível de talento pelo índice (pelo nome) | AGE | tela | frm_skill_ex.lua |
| `uiSkill_CheckCanUseSkillUi` | ? | ? | confere se pode usar a skill pela UI (pelo nome) | lê | nome | - |
| `uiSkill_DeleteMyLifeSkillByIndex` | ? | ? | apaga skill de vida pelo índice (pelo nome) | AGE | tela | frm_skill_ex.lua |
| `uiSkill_ExistSkill` | ? | ? | se a skill existe (pelo nome) | lê | nome | - |
| `uiSkill_GetAllAllowSkillInfo` | ? | ? | info de todas as skills permitidas (pelo nome) | lê | nome | - |
| `uiSkill_GetBaseEffectHint` | ? | ? | texto de dica de efeito base (pelo nome) | lê | tela | frm_friends_ex.lua, frm_team_ex.lua |
| `uiSkill_GetCurrentCombatPetBuffHint` | ? | ? | dica de buff do pet de combate atual (pelo nome) | lê | tela | frm_combat_pet_ex.lua |
| `uiSkill_GetCurrentCombatPetSkillHint` | ? | ? | dica de skill do pet de combate atual (pelo nome) | lê | tela | shortcut_ex.lua |
| `uiSkill_GetCurrentCombatPetSkillMaskValue` | ? | ? | recarga da skill do pet de combate atual (pelo nome) | lê | tela | shortcut_ex.lua |
| `uiSkill_GetEffectClassInfo` | (efeitoId) | `1215, "ic_pet_exp", false, true, "Defense Increase"` (id, ícone, ?, ?, nome) | nome/ícone do buff ou debuff pelo id (o WBOT reconhece montaria pelo ícone) | lê | medido | LUA-DO-CLIENTE.md:287, frm_combat_pet_ex.lua |
| `uiSkill_GetMyEffectHint` | ? | ? | dica de um efeito meu (pelo nome) | lê | tela | frm_self_ex.lua |
| `uiSkill_GetMyEffectInfo` | (efeito) | `16, 0, 0` (buffs de pet, sem prazo; 2º/3º a conferir) | dados de um efeito meu | lê | medido | LUA-DO-CLIENTE.md:288, frm_self_ex.lua |
| `uiSkill_GetMyLifeSkillInfo` | ? | ? | info das minhas skills de vida (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_GetMySkillMaskValue` | (idx) | `0`..`1`: fração da recarga que FALTA (0 = pronta, 1 = acabou de usar/indisponível) | skill pronta? sem olhar a barra (WBOT chama com `classe` no nome do parâmetro; índice base não confirmado) | lê | medido | LUA-DO-CLIENTE.md:277; 10_caca.lua:41, shortcut_ex.lua |
| `uiSkill_GetMySkillMaskValueInfo` | ? | ? | info da máscara de recarga das minhas skills (pelo nome) | lê | nome | - |
| `uiSkill_GetMySkillRichText` | ? | ? | texto rico das minhas skills (pelo nome) | lê | tela | frm_user_ex.lua, shortcut_ex.lua |
| `uiSkill_GetMyTrumpItemInfo` | ? | ? | info do item talismã (trump) (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_GetMyTrumpItemRichText` | ? | ? | texto rico do item talismã (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_GetMyTrumpSkillIndexInfo` | ? | ? | info do índice de skill do talismã (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_GetMyTrumpSkillMaskValue` | ? | ? | recarga da skill do talismã (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_GetMyTrumpSkillRichText` | ? | ? | texto rico da skill do talismã (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_GetSelfSkillInfoByIndex` | ? | ? | info de skill própria pelo índice (pelo nome) | lê | tela | expression.lua |
| `uiSkill_GetSkillBaseInfoByIndex` | (idx) | tabela `{Name="Water Fling", IsPassive=false, StrImage=..., m_ReleaseParam.TargetType=1}` | nome e dados básicos da skill pelo índice | lê | medido | LUA-DO-CLIENTE.md:279, frm_make_ex.lua |
| `uiSkill_GetSkillStudyHint` | ? | ? | dica de estudo da skill (pelo nome) | lê | nome | - |
| `uiSkill_GetTargetBuffHint` | ? | ? | dica dos buffs do alvo (pelo nome) | lê | tela | frm_target_ex.lua |
| `uiSkill_GetUserEffectHint` | ? | ? | dica de efeito de um usuário (pelo nome) | lê | tela | frm_team_ex.lua |
| `uiSkill_GetWeaponTalentLevelInItem` | ? | ? | nível de talento da arma no item (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_IsExcludeLifeSkill` | ? | ? | se a skill de vida é excluída (pelo nome) | lê | tela | frm_skill_ex.lua |
| `uiSkill_ItemMaAnGetSkillRichText` | ? | ? | texto rico da skill da montaria (pelo nome) | lê | tela | frm_saddle.lua |
| `uiSkill_MiscAction` | (1)  (ou `EV_UI_SHORTCUT_OBJECTID_MISC_SIT or 1`) | o WBOT chama com pcall e ignora o retorno | ação diversa da barra; `1` = sentar (WBOT) | AGE | WBOT | 41_follow.lua:1488 (via 02-api-do-jogo.md:187), frm_item_ex.lua |
| `uiSkill_MurderEx_Use` | ? | ? | usa a skill de assassinato (killer) (pelo nome) | AGE | tela | frm_killertip_ex.lua |
| `uiSkill_NormalAttack` | () | nenhum | ataque básico; o WBOT chama 1x/s quando nenhuma skill está pronta | AGE | WBOT | 10_caca.lua:365 |
| `uiSkill_ReleaseCurrentCombatPetSkill` | ? | ? | solta a skill do pet de combate atual (pelo nome) | AGE | tela | shortcut_ex.lua |
| `uiSkill_ReleaseSkill` | (idx, 0, 1) | `true` | usa a skill pelo índice, sem tecla (é o que a barra chama; 211, 212, 215). Não testado pelo bot | AGE | medido | LUA-DO-CLIENTE.md:278, frm_killertip_ex.lua |
| `uiSkill_RemoveMyEffect` | ? | ? | remove um efeito meu (pelo nome) | AGE | tela | frm_self_ex.lua |
| `uiSkill_RequestStudySkill` | ? | ? | pede ao servidor para estudar a skill (pelo nome) | AGE | nome | - |
| `uiSkill_ShowItemFuseUI` | ? | ? | abre a tela de fusão de item (pelo nome) | AGE | tela | frm_skill_ex.lua |
| `uiSkill_ShowPracticeUI` | ? | ? | abre a tela de prática (pelo nome) | AGE | tela | frm_skill_ex.lua |
| `uiSkill_Sit` | ? | ? | senta (pelo nome) | AGE | nome | - |
| `uiSkill_StringToRichText` | ? | ? | converte texto em texto rico (pelo nome) | lê | tela | frm_guildindexpage_ex.lua, frm_makestone_ex.lua |
| `uiSkill_StudySkillStop` | ? | ? | para o estudo de skill (pelo nome) | AGE | nome | - |
| `uiSkill_SwitchCurrentCombatPetSkillAutoRelease` | ? | ? | liga/desliga o uso automático da skill do pet de combate (pelo nome) | AGE | tela | shortcut_ex.lua |
| `uiSkill_UseTheSkillByIndex` | ? | ? | usa a skill pelo índice (pelo nome) | AGE | nome | - |

### uiInterface (43)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| `uiInterfaceCancelSettings` | ? | ? | cancela as mudanças pendentes da janela de configuração (pelo nome) | AGE | nome |  |
| `uiInterfaceEnsureSettings` | ()  sem argumentos (WBOT) | ? | recarrega o chat; o WBOT usa para desfazer o embrulho de chat e ao fim do -interface | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:48 |
| `uiInterfaceGetDefaultConfig` | ? | ? | lê a configuração de interface padrão (pelo nome) | lê | tela | system_menu_ex.lua |
| `uiInterfaceGetUserConfig` | ("interface.<grupo>.<nome>") | vários valores, um por opção do grupo | lê a configuração de interface do usuário (medido, escuta 13/12/2026) | lê | medido | LUA-DO-CLIENTE.md (uiInterfaceGetUserConfig); system_menu_ex.lua |
| `uiInterfaceRestore` | ? | ? | restaura a configuração de interface (pelo nome) | AGE | tela | system_menu_ex.lua |
| `uiInterfaceSetAlwaysShowActionBar` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): barra de ação sempre visível (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:25 |
| `uiInterfaceSetBuySmall` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): aviso pequeno de pedido de compra (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:44 |
| `uiInterfaceSetCalendarSmall` | ? | ? | liga/desliga aviso pequeno de calendário (pelo nome) | AGE | tela | system_menu_ex.lua |
| `uiInterfaceSetCombat` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar info de combate flutuante (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:35 |
| `uiInterfaceSetDodgeParryMiss` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar esquiva/aparar/erro no combate (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:36 |
| `uiInterfaceSetDungeonTeamSmall` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): aviso pequeno de grupo de masmorra (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:47 |
| `uiInterfaceSetEffect` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar efeitos no combate (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:33 |
| `uiInterfaceSetEffectRemove` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar remoção de efeitos no combate (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:34 |
| `uiInterfaceSetFightInfoFloatType` | ("msg_float_info3") no WBOT; string, chave de idioma do modo "Arc" | ? | escolhe o tipo do texto flutuante de combate | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:32 |
| `uiInterfaceSetFriendSmall` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): aviso pequeno de amigo (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:46 |
| `uiInterfaceSetGuildSmall` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): aviso pequeno de guilda (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:43 |
| `uiInterfaceSetHitPoint` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar dano/cura (HP) no combate (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:37 |
| `uiInterfaceSetHpMpLow` | ? | ? | opção de aviso de HP/MP baixo (pelo nome) | AGE | nome |  |
| `uiInterfaceSetLockActionBar` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): travar a barra de ação (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:24 |
| `uiInterfaceSetMapVisibleRate` | (100) no WBOT; número, escala ? | ? | define a visibilidade do mapa; WBOT põe 100 | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:9 |
| `uiInterfaceSetOpenUserFloatFightInfo` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): ligar o texto flutuante de combate (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:31 |
| `uiInterfaceSetShowBlood` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar barra de vida (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:15 |
| `uiInterfaceSetShowFaction` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar facção (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:19 |
| `uiInterfaceSetShowFactionDuty` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar cargo da facção (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:20 |
| `uiInterfaceSetShowHelpPrompt` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar dicas de ajuda (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:22 |
| `uiInterfaceSetShowLeftDownActionBar` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar barra de ação inferior esquerda (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:28 |
| `uiInterfaceSetShowLevel` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar nível acima dos personagens (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:14 |
| `uiInterfaceSetShowName` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar nomes (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:11 |
| `uiInterfaceSetShowNpcBlood` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar vida de NPC (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:18 |
| `uiInterfaceSetShowNpcName` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar nome de NPC (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:13 |
| `uiInterfaceSetShowPetMasterName` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar dono do pet (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:17 |
| `uiInterfaceSetShowRight1ActionBar` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar barra de ação direita 1 (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:26 |
| `uiInterfaceSetShowRight2ActionBar` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar barra de ação direita 2 (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:27 |
| `uiInterfaceSetShowRightDownActionBar` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar barra de ação inferior direita (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:29 |
| `uiInterfaceSetShowSelfName` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar o próprio nome (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:12 |
| `uiInterfaceSetShowSmallPet` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar pet pequeno (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:21 |
| `uiInterfaceSetShowTalk` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar balão de fala (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:16 |
| `uiInterfaceSetTargetDamage` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar dano no alvo (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:38 |
| `uiInterfaceSetTargetPetDamage` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): mostrar dano no pet alvo (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:39 |
| `uiInterfaceSetTeachSmall` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): aviso pequeno de mestre/aprendiz (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:41 |
| `uiInterfaceSetTeamSmall` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): aviso pequeno de grupo (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:42 |
| `uiInterfaceSetTouchSmall` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): aviso pequeno de contato (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:45 |
| `uiInterfaceSetUse3DHud` | (bool) no WBOT: (true/false) | ? (WBOT ignora) | liga/desliga opção de interface (Interface Settings): usar HUD 3D (pelo nome) | AGE | WBOT | system_menu_ex.lua; WBOT 60_integra.lua:10 |

### uiAuction (29)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| `uiAuctionBidDiamondCheckPic` | ? | ? | envia a resposta da imagem de verificação do lance em diamante (pelo nome) | AGE | tela | frm_game_guard.lua |
| `uiAuctionBidItem` | ? | ? | dá lance em item do leilão (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionBrowseItem` | ? | ? | pede a lista de itens do leilão com os filtros atuais (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionGetAuctionInfo` | ? | ? | dados gerais do leilão (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetBidDiamondCheckPic` | ? | ? | imagem de verificação do lance em diamante (pelo nome) | lê | tela | frm_game_guard.lua |
| `uiAuctionGetBidItemInfo` | ? | ? | dados de um item em que há lance (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetBrowseItemInfo` | ? | ? | dados de um item da lista de busca (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetHandlingCharge` | ? | ? | taxa de serviço do leilão (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetItemHintByObjectId` | ? | ? | texto de dica do item pelo ObjectId (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetItemInfo` | ? | ? | dados de um item do leilão (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetItemInfoByObjectId` | ? | ? | dados de um item do leilão pelo ObjectId (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetSaleCondition` | ? | ? | condições para pôr item à venda (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionGetSaleItemInfo` | ? | ? | dados de um item de uma venda própria no leilão (pelo nome) | lê | tela | frm_buy_ex.lua |
| `uiAuctionSaleCancel` | ? | ? | cancela uma venda no leilão (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSaleDiamond` | ? | ? | põe diamante à venda no leilão (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSaleItem` | ? | ? | põe item à venda no leilão (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBidEvId` | ? | ? | define o id do lance (leilão) (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBidPrice` | ? | ? | define o preço do lance (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBrowseCanUse` | ? | ? | filtro de busca: só o que o personagem pode usar (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBrowseColor` | ? | ? | filtro de busca: cor/qualidade (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBrowseItemType` | ? | ? | filtro de busca: tipo de item (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBrowseLevel` | ? | ? | filtro de busca: nível (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBrowseName` | ? | ? | filtro de busca: nome (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetBrowsePage` | ? | ? | define a página da busca (pelo nome) | AGE | nome |  |
| `uiAuctionSetBrowseParty` | ? | ? | filtro de busca: grupo/classe (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetSaleDiamondIndex` | ? | ? | define o índice do diamante a vender (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetSaleDuration` | ? | ? | define a duração da venda (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetSaleItemObjectId` | ? | ? | define o ObjectId do item a vender (pelo nome) | AGE | tela | frm_buy_ex.lua |
| `uiAuctionSetSalePrice` | ? | ? | define o preço de venda (pelo nome) | AGE | tela | frm_buy_ex.lua |

### uiStall (28)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| `uiStallAddOtherTalk` | ? | ? | adiciona fala na conversa da barraca de outro jogador (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallAddStallItem` | ? | ? | põe item na própria barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallAddTalk` | ? | ? | adiciona fala na conversa da própria barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallBuyStallItem` | ? | ? | compra item da barraca de outro jogador (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallCheckDistance` | ? | ? | confere a distância até a barraca de outro jogador (pelo nome) | lê | tela | frm_lookfreeshop_ex.lua |
| `uiStallClear` | ? | ? | limpa o estado da própria barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallClearTalkList` | ? | ? | limpa a lista de conversa da barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallClose` | ? | ? | fecha a própria barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallCloseOtherStall` | ? | ? | fecha a janela da barraca de outro jogador (pelo nome) | AGE | nome |  |
| `uiStallGetItemHint` | ? | ? | texto de dica de item da barraca (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetOtherSaleItemInfo` | ? | ? | dados de um item da barraca de outro jogador (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetOtherSaleItemList` | ? | ? | lista de itens da barraca de outro jogador (pelo nome) | lê | tela | system_data.lua, frm_freeshop_ex.lua |
| `uiStallGetOtherSlogan` | ? | ? | slogan da barraca de outro jogador (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetOtherStallOwnerInfo` | ? | ? | dados do dono da barraca vista (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetOtherTalkList` | ? | ? | conversa da barraca de outro jogador (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetSaleItemInfo` | ? | ? | dados de um item da própria barraca (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetSaleItemList` | ? | ? | lista de itens da própria barraca (pelo nome) | lê | tela | system_data.lua, frm_freeshop_ex.lua |
| `uiStallGetSlogan` | ? | ? | slogan da própria barraca (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetStallInfo` | ? | ? | dados da própria barraca (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallGetTalkList` | ? | ? | conversa da própria barraca (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallIsOpen` | ? | ? | diz se a barraca está aberta (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| `uiStallIsStall` | ? | ? | diz se o personagem está em modo barraca (pelo nome) | lê | tela | system_data.lua, frm_freeshop_ex.lua |
| `uiStallOpen` | ? | ? | abre a própria barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallOtherIsStall` | ? | ? | diz se o outro jogador está em modo barraca (pelo nome) | lê | tela | system_data.lua, frm_freeshop_ex.lua |
| `uiStallRemoveStallItem` | ? | ? | tira item da própria barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallSetSlogan` | ? | ? | define o slogan da barraca (pelo nome) | AGE | tela | frm_freeshop_ex.lua |
| `uiStallViewOtherStall` | ? | ? | abre a barraca de outro jogador para ver (pelo nome) | AGE | nome |  |
| `uiStallViewOtherTalkList` | ? | ? | abre a conversa da barraca de outro jogador (pelo nome) | AGE | tela | frm_freeshop_ex.lua |

### uiTask (28)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiTaskAcceptTask | (id) ou (id, 1); o 2º argumento não está explicado | ? | Aceita a quest. Só o id derrubou a conexão (uiTaskAcceptTask(2791), 22/11/2026, conta01): o gate devolveu sem erro e o servidor cortou. O bot aceita pelo botão da própria tela | AGE ⚠ derrubou (LUA-DO-CLIENTE.md l.160; client_gate_commands.py:30) | medido | dialogo_pela_memoria.py:165, frm_task_ex.lua |
| uiTaskActiveLocate | (cena, x, y, hint) | sem retorno útil (o `run_lua` volta ok) | Anda sozinho até o ponto pelo auto path do jogo (o do link task:locate; o WBOT usa quando o `AutoWalk` em reta trava). Medido 07/12/2026, xAther a pé em (-342,-288), cena 1, hint qualquer texto: 20 u em ~2 s, parou a 1 u do destino, ida e volta | AGE | medido | 05-quests.md:166, http_event_register_task.lua |
| uiTaskAddTraceTask | ? | ? | Passa a acompanhar a quest no rastreador (pelo nome) | AGE (pelo nome) | tela | frm_task_list_ex.lua |
| uiTaskCanFinishTask | (id) | boolean (`true` medido) | O objetivo da quest já está cumprido e dá para entregar | lê | medido | dialogo_pela_memoria.py:219, system_data.lua, frm_entrustissue.lua |
| uiTaskCancelTask | ? | ? | Abandona a quest (pelo nome) | AGE (pelo nome) | tela | frm_task_list_ex.lua |
| uiTaskChangeTaskRate | ? | ? | Muda a taxa/nível de uma quest (uso exato desconhecido) (pelo nome) | AGE (pelo nome) | nome | - |
| uiTaskCheckDistance | ? | ? | Confere a distância até o NPC da quest (pelo nome) | lê (pelo nome) | tela | frm_task_ex.lua |
| uiTaskClearLocatePoint | ? | ? | Apaga o ponto de localização marcado da quest (pelo nome) | AGE (pelo nome) | tela | frm_task_list_ex.lua |
| uiTaskFinishTask | (id) | boolean (`false` = falhou, o WBOT tenta a outra recompensa) | Entrega a quest. Com recompensa a escolher, chamar antes uiTaskSelectRewardItem. O bot entrega pelo botão da janela, não por esta | AGE | WBOT | 05-quests.md:271, frm_task_ex.lua |
| uiTaskGetCanAcceptTaskInfo | () ou (0, EV_LIST_TASK_ALL, false) | texto rico (~95 KB) por região: nome da quest + NPC [x,y]; sem taskid nem npcid nos links | O que ainda se pode aceitar (lista da janela T). A feita hoje e a em andamento somem; achar por nome com string.find(s, nome, 1, true) | lê | medido | LUA-DO-CLIENTE.md:298, frm_newplay_ex.lua, frm_task_list_ex.lua |
| uiTaskGetRewardItemHint | ? | ? | Dica (tooltip) do item de recompensa (pelo nome) | lê (pelo nome) | tela | frm_task_ex.lua, frm_task_list_ex.lua |
| uiTaskGetRewardItemIndex | ? | ? | Índice do item de recompensa (pelo nome); base não mostrada | lê (pelo nome) | tela | frm_task_ex.lua |
| uiTaskGetRewardItemRect | ? | ? | Retângulo do item de recompensa na tela (pelo nome) | lê (pelo nome) | nome | - |
| uiTaskGetSelectedRewardItem | ? | ? | Recompensa escolhida no momento (pelo nome) | lê (pelo nome) | tela | frm_task_ex.lua |
| uiTaskGetTaskDialogNpcInfo | ? | ? | Dados do NPC do diálogo da quest (pelo nome) | lê (pelo nome) | tela | expression.lua, frm_task_ex.lua |
| uiTaskGetTaskInfo | (id) | tabela {Id, Name, Level, IsOnceTask, Description, Detail={...}}; o WBOT lê também NeedSelectReward | Ficha da quest | lê | medido | 20_quest.lua:76, frm_task_ex.lua, frm_task_list_ex.lua |
| uiTaskGetTaskList | () | tabela por região: {Moon Dragon Village={1={Id=2800, Name="...", ...}}} | Quests em andamento (a mesma lista da janela T). Cada t tem Id e Name; LimitPerDay={Max,Current} nas diárias | lê | medido | dialogo_pela_memoria.py:176, frm_entrustissue.lua, frm_task_list_ex.lua |
| uiTaskGetTaskRate | ? | ? | Taxa/progresso da quest (pelo nome) | lê (pelo nome) | nome | - |
| uiTaskGetTaskTraceInfo | ? | ? | Dados de uma quest no rastreador (pelo nome) | lê (pelo nome) | tela | expression.lua |
| uiTaskGetTaskTraceTableInfo | ? | ? | Tabela de dados do rastreador de quest (pelo nome) | lê (pelo nome) | tela | task.lua, ui_task_trump.lua |
| uiTaskGetTraceTaskContent | () | texto rico das quests acompanhadas, com "(done)" e links task:locate?px=..&py=..&mapid=.. | Progresso e destino das quests acompanhadas | lê | medido | LUA-DO-CLIENTE.md:301, frm_task_list_ex.lua |
| uiTaskGetTraceTaskList | ? | ? | Lista das quests acompanhadas (pelo nome) | lê (pelo nome) | tela | frm_task_list_ex.lua |
| uiTaskHaveTraceTask | ? | ? | Há quest acompanhada? (pelo nome) | lê (pelo nome) | tela | frm_task_list_ex.lua |
| uiTaskIsDoing | (id) | boolean (`false` medido para 2790/2542/2791, feitas ou não) | Quest em andamento? Não serviu para saber "feita hoje" (05/12/2026) | lê | medido | LUA-DO-CLIENTE.md:299, system_data.lua, system_assistant_userhelp.lua |
| uiTaskIsFinished | (id) | boolean (`false` medido para 2790/2542/2791, feitas ou não) | Quest já concluída? O WBOT compara com == true para pré-requisito; no bot não serve para "feita hoje" (05/12/2026) | lê | medido | LUA-DO-CLIENTE.md:299, system_data.lua, system_assistant_userhelp.lua |
| uiTaskRemoveTraceTask | ? | ? | Tira a quest do rastreador (pelo nome) | AGE (pelo nome) | tela | frm_task_list_ex.lua |
| uiTaskSelectRewardItem | (idx), idx base 0 (WBOT) | ? | Escolhe a recompensa antes de uiTaskFinishTask | AGE | WBOT | 05-quests.md:265, frm_task_ex.lua |
| uiTaskTraceTaskIsTrace | ? | ? | A quest está no rastreador? (pelo nome) | lê (pelo nome) | tela | expression.lua, frm_task_list_ex.lua |

### uiSchool (26)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiSchoolAcceptStudent | ? | ? | Mestre aceita um aluno (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolChangeTeacherPoint | ? | ? | Troca pontos de mestre (pelo nome) | AGE (pelo nome) | tela | frm_teachpoint_ex.lua |
| uiSchoolCheckPointChangeDistance | ? | ? | Confere a distância para a troca de pontos (pelo nome) | lê (pelo nome) | tela | frm_teachpoint_ex.lua |
| uiSchoolGetConfig | ? | ? | Configuração do sistema de escola (pelo nome) | lê (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolGetMySchoolInfo | ? | ? | Dados da minha escola (pelo nome) | lê (pelo nome) | tela | frm_apart_ex.lua, frm_teach_ex.lua |
| uiSchoolGetMySchoolStudentInfo | ? | ? | Dados dos alunos da minha escola (pelo nome) | lê (pelo nome) | tela | frm_apart_ex.lua, frm_teach_ex.lua |
| uiSchoolGetRegisterSchoolCount | ? | ? | Quantidade de escolas registradas (pelo nome) | lê (pelo nome) | tela | frm_needteach_ex.lua |
| uiSchoolGetRegisterSchoolInfo | ? | ? | Dados de uma escola registrada (pelo nome) | lê (pelo nome) | tela | frm_needteach_ex.lua |
| uiSchoolGetTeacherPointChangeInfo | ? | ? | Dados da troca de pontos de mestre (pelo nome) | lê (pelo nome) | tela | frm_teachpoint_ex.lua |
| uiSchoolGetTeacherSchoolInfo | ? | ? | Dados da escola do mestre (pelo nome) | lê (pelo nome) | tela | frm_apart_ex.lua, frm_needteach_ex.lua |
| uiSchoolGetTeacherSchoolStudentInfo | ? | ? | Dados dos alunos da escola do mestre (pelo nome) | lê (pelo nome) | tela | frm_apart_ex.lua, frm_teach_ex.lua |
| uiSchoolInviteStudent | ? | ? | Convida um aluno (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolInviteStudentResponse | ? | ? | Responde a um convite de aluno (pelo nome) | AGE (pelo nome) | nome | - |
| uiSchoolKickStudent | ? | ? | Expulsa um aluno (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolKickStudentbyItem | ? | ? | Expulsa um aluno usando item (pelo nome) | AGE (pelo nome) | tela | frm_apart_ex.lua |
| uiSchoolLeaveSchool | ? | ? | Sai da escola (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolLeaveSchoolbyItem | ? | ? | Sai da escola usando item (pelo nome) | AGE (pelo nome) | tela | frm_apart_ex.lua |
| uiSchoolRegisterSchool | ? | ? | Registra a escola (pelo nome) | AGE (pelo nome) | tela | frm_needteach_ex.lua |
| uiSchoolReportGrade | ? | ? | Reporta a nota/progresso do aluno (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolRequestEnterSchool | ? | ? | Pede para entrar numa escola (pelo nome) | AGE (pelo nome) | tela | frm_needteach_ex.lua, frm_teach_ex.lua |
| uiSchoolShowPopmenuPlayer | ? | ? | Mostra o menu de contexto de um jogador da escola (pelo nome) | AGE (pelo nome) | nome | - |
| uiSchoolShowTeacherList | ? | ? | Mostra a lista de mestres (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolToggleSchool | ? | ? | Abre/fecha a janela de escola (pelo nome) | AGE (pelo nome) | tela | lay_world.lua |
| uiSchoolUnregisterSchool | ? | ? | Cancela o registro da escola (pelo nome) | AGE (pelo nome) | tela | frm_needteach_ex.lua |
| uiSchoolUpdateMySchool | ? | ? | Atualiza os dados da minha escola (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |
| uiSchoolUpdateTeacherSchool | ? | ? | Atualiza os dados da escola do mestre (pelo nome) | AGE (pelo nome) | tela | frm_teach_ex.lua |

### Fora da lista ao vivo (23): citadas nos scripts do jogo, ausentes na varredura de 14/11/2026
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiActiveRidePairFriend | ? | ? | Ativa o amigo de montaria em par (sela) (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| uiAddRidePairFriend | ? | ? | Adiciona amigo de montaria em par (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| uiDragIn | ? | ? | Evento de arrastar para dentro de uma área da interface (pelo nome) | AGE (pelo nome) | tela | default_theme.lua |
| uiDragNull | ? | ? | Evento de arrastar sem destino (pelo nome) | AGE (pelo nome) | tela | default_theme.lua |
| uiEditorAttrSetAttributeEx | ? | ? | Define um atributo do editor de interface (pelo nome) | AGE (pelo nome) | tela | default_theme.lua |
| uiGetRidePairFriendInfo | ? | ? | Dados do amigo de montaria em par (pelo nome) | lê (pelo nome) | tela | frm_saddle.lua |
| uiRefreshRidePairFriend_Req | ? | ? | Pede atualização dos amigos de montaria em par (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| uiRemoveRidePairFriend | ? | ? | Remove amigo de montaria em par (pelo nome) | AGE (pelo nome) | tela | frm_saddle.lua |
| uiRoot | () | ? (raiz da interface, pelo nome) | No FaustoBot: uiRoot() -> [vtable+0x5C]() -> fireEvent(remindEvent), atualiza os lembretes da interface (cadeia nativa lida na memória) | AGE (dispara um evento de atualização; é cadeia nativa na memória, não chamada Lua confirmada) | Fausto | ClientGate.cs:179 |
| uiShortcutActive | ? | ? | Ativa um atalho (pelo nome) | AGE (pelo nome) | tela | default_theme.lua |
| uiWar_AllowGuildJoinDefendGuilds | ? | ? | Permite que uma guilda entre na defesa da guerra de cidade (pelo nome) | AGE (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_CancelJoinInAttackGuilds | ? | ? | Cancela a entrada na lista de ataque (pelo nome) | AGE (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_CancelJoinInDefendGuilds | ? | ? | Cancela a entrada na lista de defesa (pelo nome) | AGE (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_CheckIsCityGuildByGuildName | ? | ? | A guilda (pelo nome) é a dona da cidade? (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_CheckSelfGuildIsCityGuild | ? | ? | Minha guilda é a dona da cidade? (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_CheckSelfIsGuildLeader | ? | ? | Sou o líder da guilda? (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_GetAttackGuildNameList | ? | ? | Lista de guildas atacantes (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_GetDefendGuildNameList | ? | ? | Lista de guildas defensoras (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_GetRequestGuildNameList | ? | ? | Lista de guildas que pediram para entrar (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_GetWarAttackerFlag | ? | ? | Marcador de quem ataca na guerra (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_GetWarUpdateInfo | ? | ? | Dados atualizados da guerra de cidade (pelo nome) | lê (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_JoinInAttackGuilds | ? | ? | Entra na lista de guildas atacantes (pelo nome) | AGE (pelo nome) | tela | frm_citywar_ex.lua |
| uiWar_JoinInDefendGuilds | ? | ? | Entra na lista de guildas defensoras (pelo nome) | AGE (pelo nome) | tela | frm_citywar_ex.lua |

### uiConsign (23)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiConsignAccept | ? | ? | Aceita uma encomenda do salão de encomendas (pelo nome) | AGE (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignCanItemDragIn | ? | ? | O item pode ser arrastado para a encomenda? (pelo nome) | lê (pelo nome) | tela | frm_entrustissue.lua |
| uiConsignCancel | ? | ? | Cancela uma encomenda (pelo nome) | AGE (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignDimondCnt | ? | ? | Quantidade de diamantes da encomenda (grafia "Dimond" do jogo) (pelo nome) | lê (pelo nome) | nome | - |
| uiConsignDimondVal | ? | ? | Valor em diamantes da encomenda (grafia "Dimond" do jogo) (pelo nome) | lê (pelo nome) | nome | - |
| uiConsignFinish | ? | ? | Conclui/entrega uma encomenda (pelo nome) | AGE (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignGetCanConsignList | ? | ? | Lista do que se pode encomendar (pelo nome) | lê (pelo nome) | nome | - |
| uiConsignGetConfig | ? | ? | Configuração do sistema de encomendas (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua, frm_entrustissue.lua |
| uiConsignGetConsignList | ? | ? | Lista de encomendas do salão (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignGetMyAccConsign | ? | ? | Minhas encomendas aceitas (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua, frm_task_list_ex.lua |
| uiConsignGetReceiveCnt | ? | ? | Quantas encomendas recebi (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignGetReleaseCnt | ? | ? | Quantas encomendas publiquei (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignGetResult | ? | ? | Resultado de uma encomenda (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignGetTaskDetailInfo | ? | ? | Detalhe de uma encomenda (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignGetTaskInfo | ? | ? | Dados de uma encomenda (pelo nome) | lê (pelo nome) | tela | frm_task_list_ex.lua |
| uiConsignIsTaskConsign | ? | ? | A quest é uma encomenda? (pelo nome) | lê (pelo nome) | tela | frm_entrustissue.lua, frm_task_list_ex.lua |
| uiConsignIsTrace | ? | ? | A encomenda está sendo acompanhada? (pelo nome) | lê (pelo nome) | tela | frm_task_list_ex.lua |
| uiConsignPrizeOrder | ? | ? | Ordem/ordenação de prêmios da encomenda (pelo nome) | lê (pelo nome) | nome | - |
| uiConsignSendConsign | ? | ? | Publica uma encomenda (pelo nome) | AGE (pelo nome) | tela | frm_entrustissue.lua |
| uiConsignSendConsignDiamond | ? | ? | Publica uma encomenda paga em diamantes (pelo nome) | AGE (pelo nome) | nome | - |
| uiConsignTaskCanFinish | ? | ? | A encomenda já pode ser concluída? (pelo nome) | lê (pelo nome) | tela | frm_entrusthall.lua |
| uiConsignTrace | ? | ? | Passa a acompanhar a encomenda (pelo nome) | AGE (pelo nome) | tela | frm_task_list_ex.lua |
| uiConsignViewConsign | ? | ? | Abre/vê uma encomenda (pelo nome) | AGE (pelo nome) | tela | frm_entrusthall.lua |

### uiChar (22)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCharCreateCharacter | ? | ? | Cria personagem novo (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua, lay_select_character2.lua |
| uiCharDeleteRole | ? | ? | Apaga um personagem (pelo nome) | AGE (pelo nome) | tela | lay_select_character2.lua |
| uiCharEnterGame | uiCharEnterGame() | ? | Entra no jogo com o personagem selecionado (botão Enter Game); medido 07/12/2026: no mundo 1,6 s depois | AGE | medido | frm_character_active.lua; login_pelo_lua.py:126; LoginBot.Client.cs:151 |
| uiCharGetCurrentCharacterAttributeInfo | ? | ? | Atributos do personagem em criação (pelo nome) | lê (pelo nome) | tela | lay_new_character2.lua |
| uiCharGetCurrentCharacterInfo | ? | vazio quando chamada sem argumento; argumento certo ainda desconhecido (LUA-DO-CLIENTE.md:90) | Info do personagem em criação (pelo nome) | lê (pelo nome) | medido | lay_new_character2.lua; LUA-DO-CLIENTE.md:90 |
| uiCharGetCurrentRoleIndex | uiCharGetCurrentRoleIndex() | número; `0` com o único personagem selecionado (medido 07/12/2026, base 0) | Diz qual personagem está selecionado na tela de personagens | lê | bot | frm_character_active.lua; login_pelo_lua.py:11 |
| uiCharGetRoleCount | uiCharGetRoleCount(true) | número de personagens (`1` medido 07/12/2026, conta de 1 personagem) | Conta os personagens na tela de seleção; o sentido do argumento true não está documentado | lê | medido | frm_character_active.lua, lay_new_character2.lua, lay_select_character2.lua; login_pelo_lua.py:8 |
| uiCharGetRoleInfo | uiCharGetRoleInfo(i, true) | nome, ?, ?, preso (>0 = bloqueado, WBOT), renomear, congelado; i base 0 (medido: `i=0` -> "IgniFay001", sem bloqueio) | Ficha de um personagem da tela de seleção | lê | medido | frm_character_active.lua, lay_select_character2.lua; login_pelo_lua.py:9 |
| uiCharGetServerList | ? | ? | Lista de servidores (pelo nome) | lê (pelo nome) | nome | - |
| uiCharNextCharacterAttribute | ? | ? | Próximo atributo/aparência na criação (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua |
| uiCharPreCharacterAttribute | ? | ? | Atributo/aparência anterior na criação (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua |
| uiCharRename | ? | ? | Renomeia personagem (pelo nome) | AGE (pelo nome) | tela | frm_character_active.lua |
| uiCharSelectCharacter | ? | ? | Escolhe a classe/personagem na criação (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua |
| uiCharSelectCharacterAttribute | ? | ? | Escolhe atributo/aparência na criação (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua |
| uiCharSelectRole | uiCharSelectRole(i) | ? | Seleciona o personagem de índice i (base 0) na tela de seleção; em 1 s `uiCharGetCurrentRoleIndex()` já devolve `i` (medido 07/12/2026, conta17 com 3 personagens: 0→2 e 0→1) | AGE | medido, bot | lay_select_character2.lua; login_pelo_lua.py:13 |
| uiCharSendActiveRoleOperator | ? | ? | Envia operação sobre personagem na tela de ativação (pelo nome) | AGE (pelo nome) | tela | frm_character_active.lua |
| uiCharSetRoleDeleteState | ? | ? | Marca/desmarca personagem para exclusão (pelo nome) | AGE (pelo nome) | tela | frm_character_active.lua |
| uiCharSetRoleFreezeState | ? | ? | Congela/descongela personagem (pelo nome) | AGE (pelo nome) | tela | frm_character_active.lua |
| uiCharStageReturn | uiCharStageReturn() | ? | Volta da seleção de personagem para o formulário de login (Fausto chama quando está na fila) | AGE | Fausto | frm_character_active.lua, lay_new_character2.lua, lay_select_character2.lua; LoginBot.Client.cs:368 |
| uiCharStartTurnLeft | ? | ? | Gira o modelo na criação para a esquerda (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua |
| uiCharStartTurnRight | ? | ? | Gira o modelo na criação para a direita (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua |
| uiCharStopTurn | ? | ? | Para o giro do modelo na criação (pelo nome) | AGE (pelo nome) | tela | lay_new_character2.lua |

### uiBank (21)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiBank_ChangeBankMoney | ? | ? | Deposita/saca dinheiro do banco (pelo nome) | AGE (pelo nome) | tela | frm_bank_setmoney_ex.lua |
| uiBank_CheckSameBagItemByCoord | ? | ? | Confere item igual na bolsa por coordenada (pelo nome) | lê (pelo nome) | nome | - |
| uiBank_FindEmptyCoord | ? | ? | Acha coordenada vazia no banco (pelo nome) | lê (pelo nome) | nome | - |
| uiBank_GetBagItemCount | ? | ? | Conta itens da bolsa do banco (pelo nome) | lê (pelo nome) | tela | frm_warehouse_ex.lua |
| uiBank_GetBankDefaultLineCol | ? | ? | Linhas/colunas do banco padrão (pelo nome) | lê (pelo nome) | tela | frm_warehouse_ex.lua |
| uiBank_GetBankItemInfoByLineCol | ? | ? | Item do banco por linha/coluna (pelo nome) | lê (pelo nome) | tela | frm_warehouse_ex.lua |
| uiBank_GetBankMoney | ? | ? | Dinheiro guardado no banco (pelo nome) | lê (pelo nome) | tela | frm_warehouse_ex.lua |
| uiBank_GetBankSystemInfo | ? | ? | Info geral do sistema de banco (pelo nome) | lê (pelo nome) | tela | frm_warehouse_ex.lua |
| uiBank_GetBankUltraItemInfoByLineCol | ? | ? | Item da bolsa extra do banco por linha/coluna (pelo nome) | lê (pelo nome) | tela | frm_warebag_ex.lua, frm_warehouse_ex.lua |
| uiBank_GetItemCount | ? | ? | Conta itens do banco (pelo nome) | lê (pelo nome) | tela | system_data.lua |
| uiBank_GetUltraBagCount | ? | ? | Quantidade de bolsas extras do banco (pelo nome) | lê (pelo nome) | tela | frm_addbag_ex.lua, frm_warebag_ex.lua, frm_warehouse_ex.lua |
| uiBank_GetUltraBagEndTime | ? | ? | Quando expira a bolsa extra (pelo nome) | lê (pelo nome) | tela | frm_addbag_ex.lua, frm_warebag_ex.lua, frm_warehouse_ex.lua |
| uiBank_GetUltraBagMaxCountLineCol | ? | ? | Linhas/colunas máximas da bolsa extra (pelo nome) | lê (pelo nome) | tela | frm_addbag_ex.lua, frm_warebag_ex.lua, frm_warehouse_ex.lua |
| uiBank_ItemPutInDefaultBank | ? | ? | Guarda item da bolsa no banco padrão (pelo nome) | AGE (pelo nome) | tela | frm_warehouse_ex.lua |
| uiBank_ItemPutInDefaultBankFromBank | ? | ? | Move item dentro do banco padrão (pelo nome) | AGE (pelo nome) | tela | frm_warehouse_ex.lua |
| uiBank_ItemPutInUltraBank | ? | ? | Guarda item na bolsa extra do banco (pelo nome) | AGE (pelo nome) | tela | frm_warebag_ex.lua |
| uiBank_SetBankPass | ? | ? | Define a senha do banco (pelo nome) | AGE (pelo nome) | tela | warehouse_pass_ex.lua |
| uiBank_TakeOutBankItem | ? | ? | Tira item do banco (pelo nome) | AGE (pelo nome) | tela | frm_warebag_ex.lua, frm_warehouse_ex.lua |
| uiBank_TimeGetDate | ? | ? | Converte tempo em data (pelo nome) | lê (pelo nome) | tela | frm_character_active.lua, frm_freeshop_ex.lua, frm_guildwarehouse_ex.lua, frm_warebag_ex.lua |
| uiBank_UltraSelect | ? | ? | Seleciona bolsa extra (pelo nome) | AGE (pelo nome) | tela | frm_addbag_ex.lua |
| uiBank_ValidBankPass | ? | ? | Valida a senha do banco (pelo nome) | AGE (pelo nome) | tela | warehouse_pass_ex.lua |

### uiChat (21)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiChatAddFilter | uiChatAddFilter(página, canal) | ? | Põe um canal no filtro de uma aba do chat. Argumentos (página, canal) pela RE estática de um agente, não verificada. Chamada ao vivo com (7,7) contra o vazamento de SLine: reprovada (não liberou SLine) | AGE | medido | chat_ex.lua; clientgate-continuar-daqui.md:62,107 |
| uiChatCreateFace | ? | ? | Cria/insere carinha (emoji) no chat (pelo nome) | AGE (pelo nome) | tela | chat_ex.lua, frm_input_information.lua |
| uiChatDelFilter | uiChatDelFilter(página, canal) | ? | Tira um canal do filtro de uma aba do chat. Chamada ao vivo com (1,7): 1ª rodada inconclusiva (a conta entrou na cave no meio); sentido de Add/Del ainda sem prova | AGE | medido | chat_ex.lua; clientgate-continuar-daqui.md:115 |
| uiChatFindItemRectByTableId | ? | ? | Acha o retângulo de um item no chat pelo id de tabela (pelo nome) | lê (pelo nome) | nome | - |
| uiChatGetChannelInfo | uiChatGetChannelInfo(id) | _id, _, nome (id 1..30, pelo WBOT) | Ficha de um canal de chat; o WBOT varre 1..30 atrás do canal do time | lê | WBOT | chat_ex.lua; 07-time-follow-viagem.md:170 |
| uiChatGetChannelPageInfo | ? | 6 valores (RE estática, não verificada; o 6º = ForbidChange da página); não mudou depois do AddFilter/DelFilter, ou seja, devolve a configuração e não o estado | Informação das abas/páginas do chat (pelo nome) | lê | tela | chat_ex.lua; chat_ex.lua; citado em clientgate-continuar-daqui.md |
| uiChatGetFaceInfo | ? | ? | Info de uma carinha do chat (pelo nome) | lê (pelo nome) | tela | chat_ex.lua, frm_input_information.lua |
| uiChatGetFaceList | ? | ? | Lista de carinhas do chat (pelo nome) | lê (pelo nome) | tela | chat_ex.lua, frm_input_information.lua |
| uiChatGetFacePackNum | ? | ? | Quantidade de pacotes de carinhas (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatGetFacePackOutDate | ? | ? | Validade de um pacote de carinhas (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatGetFacePackState | ? | ? | Estado de um pacote de carinhas (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatGetItemHintByRichItem | ? | ? | Dica (tooltip) de um item colado no chat (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatGetLastChatMessage | uiChatGetLastChatMessage(canal) | {EvUiRichText__SLine}, 0 | Última linha de um canal do chat (canal 1..18, pela RE estática). Pela RE monta tabela com todas as SLine, então com 363 mil linhas pode travar o cliente (previsão, não medido); também liga a reciclagem de linhas do canal | lê | medido | chat_ex.lua; chat_ex.lua; LUA-DO-CLIENTE.md:303 |
| uiChatGetParam | ? | ? | Parâmetro do chat (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatGetSendItemCount | ? | ? | Quantos itens estão anexados à mensagem a enviar (pelo nome) | lê (pelo nome) | tela | chat_ex.lua, frm_input_information.lua |
| uiChatIsEmptyItem | ? | ? | Diz se o item anexado está vazio (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatIsValidChannel | ? | ? | Diz se o canal é válido (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatIsValidChannelPage | ? | ? | Diz se a aba do canal é válida (pelo nome) | lê (pelo nome) | tela | chat_ex.lua |
| uiChatSendChatMessage | uiChatSendChatMessage(canal, nome, msg, linha) | ? | Manda mensagem no chat (WBOT usa assim para falar no canal do time). "linha" é o objeto de eb:getLine(0) de uma caixa de texto; nome vazio ("") para canal | AGE | WBOT | chat_ex.lua, frm_input_information.lua; 02-api-do-jogo.md:130; chat_ex.lua |
| uiChatSetPrivateName | ? | ? | Define o destinatário do sussurro (pelo nome) | AGE (pelo nome) | tela | chat_ex.lua, frm_friends_ex.lua, frm_teach_ex.lua |
| uiChatSetSendChannel | ? | ? | Define o canal de envio (pelo nome) | AGE (pelo nome) | tela | chat_ex.lua |

### uiRelation (19)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiRelationCanDirectDelete | ? | ? | Diz se a relação pode ser apagada direto (pelo nome) | lê (pelo nome) | tela | frm_friends_ex.lua |
| uiRelationCheckChangeType | ? | ? | Confere se dá para mudar o tipo da relação (pelo nome) | lê (pelo nome) | nome | - |
| uiRelationDeleteRelation | ? | ? | Apaga uma relação (amigo etc.) (pelo nome) | AGE (pelo nome) | tela | frm_friends_ex.lua |
| uiRelationGetEffectIDByRelation | ? | ? | Id de efeito de uma relação (pelo nome) | lê (pelo nome) | tela | frm_friends_ex.lua |
| uiRelationGetIntimateRange | ? | ? | Faixa de intimidade (pelo nome) | lê (pelo nome) | tela | frm_friends_ex.lua |
| uiRelationGetMyInfo | ? | ? | Info das minhas relações (pelo nome) | lê (pelo nome) | tela | frm_friends_ex.lua |
| uiRelationGetOneRelation | ? | ? | Dados de uma relação (pelo nome) | lê (pelo nome) | tela | frm_addrelation_confirm_ex.lua, frm_friends_ex.lua |
| uiRelationGetRelationTypeLev | ? | ? | Nível do tipo de relação (pelo nome) | lê (pelo nome) | tela | frm_friends_ex.lua |
| uiRelationGetTypeIntimateRange | ? | ? | Faixa de intimidade de um tipo de relação (pelo nome) | lê (pelo nome) | tela | frm_addrelation_confirm_ex.lua |
| uiRelationGetTypeNameByRelation | ? | ? | Nome do tipo a partir da relação (pelo nome) | lê (pelo nome) | nome | - |
| uiRelationGetTypeNameByType | ? | ? | Nome do tipo a partir do número do tipo (pelo nome) | lê (pelo nome) | tela | frm_addrelation_confirm_ex.lua, frm_friends_ex.lua |
| uiRelationGetTypeRange | ? | ? | Faixa de um tipo de relação (pelo nome) | lê (pelo nome) | nome | - |
| uiRelationRecoverRelation | ? | ? | Recupera relação apagada (pelo nome) | AGE (pelo nome) | tela | frm_friends_ex.lua |
| uiRelationReqAddIntimate | ? | ? | Pede para somar pontos de intimidade (pelo nome) | AGE (pelo nome) | tela | frm_relation_addpoint_ex.lua |
| uiRelationReqChangeRelationType | ? | ? | Pede mudança do tipo de relação (pelo nome) | AGE (pelo nome) | nome | - |
| uiRelationReqCreateRelation | ? | ? | Pede para criar relação com outro jogador (pelo nome) | AGE (pelo nome) | tela | frm_addrelation_ex.lua |
| uiRelationReqRefresh | ? | ? | Pede ao servidor a lista de relações atualizada (pelo nome) | lê (pelo nome; só pede a lista, não altera relação) | tela | frm_friends_ex.lua |
| uiRelationResChangeRelationType | ? | ? | Responde ao pedido de mudar o tipo de relação (pelo nome) | AGE (pelo nome) | tela | frm_addrelation_confirm_ex.lua |
| uiRelationResCreateRelation | ? | ? | Responde ao pedido de criar relação (pelo nome) | AGE (pelo nome) | tela | frm_addrelation_confirm_ex.lua |

### uiDungeon (18)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiDungeonAnswerInvite | ? | ? | Responde a convite de sala de coliseu (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonBeginRoom | ? | ? | Inicia a sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonChangePos | ? | ? | Muda a posição na sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonChat | ? | ? | Chat da sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonCreateRoom | ? | ? | Cria sala (pelo nome) | AGE (pelo nome) | tela | frm_createroom_ex.lua |
| uiDungeonEnterMyRoom | ? | ? | Volta para a minha sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseum_ex.lua |
| uiDungeonEnterRoom | ? | ? | Entra numa sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseum_ex.lua |
| uiDungeonInviteOtherPlayer | ? | ? | Convida outro jogador para a sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonKickPlayer | ? | ? | Expulsa jogador da sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonLeaveRoom | ? | ? | Sai da sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonRank_GetDungeonRankInfo | ? | ? | Info do ranking de dungeon (pelo nome) | lê (pelo nome) | tela | frm_coliseumrakings_ex.lua |
| uiDungeonRank_GetPVERank | ? | ? | Ranking PVE (pelo nome) | lê (pelo nome) | tela | frm_coliseumrakings_ex.lua |
| uiDungeonRank_GetPVPRank | ? | ? | Ranking PVP (pelo nome) | lê (pelo nome) | tela | frm_coliseumrakings_ex.lua |
| uiDungeonReady | ? | ? | Marca pronto na sala (pelo nome) | AGE (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonRoomDetail | ? | ? | Detalhes da sala (pelo nome) | lê (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonRoomDetailTeam1 | ? | ? | Detalhes do time 1 da sala (pelo nome) | lê (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonRoomDetailTeam2 | ? | ? | Detalhes do time 2 da sala (pelo nome) | lê (pelo nome) | tela | frm_coliseumroominfo_ex.lua |
| uiDungeonRoomList | ? | ? | Lista de salas (pelo nome) | lê (pelo nome) | tela | frm_coliseum_ex.lua |

### uiVideo (18)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiVideoCancelSettings | ? | ? | Descarta as mudanças de vídeo ainda não aplicadas (pelo nome) | AGE | nome | - |
| uiVideoEnsureSettings | ? | ? | Aplica/garante as configurações de vídeo (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoGetDefaultConfig | ? | ? | Config de vídeo padrão (pelo nome) | lê | tela | system_menu_ex.lua |
| uiVideoGetDisplayModeCount | ? | ? | Quantidade de modos de tela (pelo nome) | lê | tela | system_menu_ex.lua |
| uiVideoGetDisplayModeInfo | ? | ? | Dados de um modo de tela (pelo nome) | lê | nome | - |
| uiVideoGetDisplayModeTable | ? | ? | Tabela dos modos de tela (pelo nome) | lê | tela | system_menu_ex.lua |
| uiVideoGetUserConfig | ? | ? | Config de vídeo atual do usuário (pelo nome) | lê | tela | system_menu_ex.lua |
| uiVideoSetCameraDistance | ? | ? | Muda a distância da câmera (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetCameraLock | ? | ? | Liga/desliga trava da câmera (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetColorDepth | ? | ? | Muda a profundidade de cor (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetFullScreen | ? | ? | Alterna tela cheia (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetRefreshRate | ? | ? | Muda a taxa de atualização (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetResolution | ? | ? | Muda a resolução (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetScreenUserCount | ? | ? | Limite de jogadores visíveis na tela (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetShadowLevel | ? | ? | Muda o nível de sombra (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetTextureLevel | ? | ? | Muda o nível de textura (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiVideoSetUiScaleActive | ? | ? | Liga/desliga escala da interface (pelo nome) | AGE | nome | - |
| uiVideoSetUiScaleRate | ? | ? | Define o fator de escala da interface (pelo nome) | AGE | nome | - |

### uiRank (17)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiRankGetDefendEquipHintByRank | ? | ? | Dica (hint) do ranking de equipamento de defesa por posição (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankGetDefendEquipRankData | ? | ? | Dados do ranking de equipamento de defesa (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankGetGodLevelRankData | ? | ? | Dados do ranking de nível divino (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankGetGuildRankData | ? | ? | Dados do ranking de guildas (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankGetLevelRankData | ? | ? | Dados do ranking de nível (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankGetMainTrumpHintByRank | ? | ? | Dica do ranking de talismã principal por posição (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankGetMainTrumpRankData | ? | ? | Dados do ranking de talismã principal (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankGetRankInfo | ? | ? | Info geral de ranking (pelo nome) | lê | tela | frm_top10_ex.lua |
| uiRankShowPopmenuPlayer | ? | ? | Abre menu de contexto de um jogador do ranking (pelo nome) | AGE | tela | frm_top10_ex.lua |
| uiRankToggleRank | ? | ? | Abre/fecha a janela de ranking (pelo nome) | AGE | tela | lay_world.lua |
| uiRankUpdateDefendEquipRank | ? | ? | Pede ao servidor o ranking de equipamento de defesa (pelo nome) | AGE | tela | frm_top10_ex.lua |
| uiRankUpdateGodLevelRank | ? | ? | Pede ao servidor o ranking de nível divino (pelo nome) | AGE | tela | frm_top10_ex.lua |
| uiRankUpdateGuildRank | ? | ? | Pede ao servidor o ranking de guildas (pelo nome) | AGE | tela | frm_top10_ex.lua |
| uiRankUpdateLevelRank | ? | ? | Pede ao servidor o ranking de nível (pelo nome) | AGE | tela | frm_top10_ex.lua |
| uiRankUpdateLevelRankByName | ? | ? | Pede ranking de nível filtrando por nome (pelo nome) | AGE | tela | frm_top10_ex.lua |
| uiRankUpdateLevelRankByRank | ? | ? | Pede ranking de nível a partir de uma posição (pelo nome) | AGE | tela | frm_top10_ex.lua |
| uiRankUpdateMainTrumpRank | ? | ? | Pede ao servidor o ranking de talismã principal (pelo nome) | AGE | tela | frm_top10_ex.lua |

### uiSet (17)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiSetAutoHintPosition | ? | ? | Posição automática da dica (pelo nome) | AGE | nome | - |
| uiSetCursor | ? | ? | Troca o cursor do mouse (pelo nome) | AGE | nome | - |
| uiSetDefaultHintWidget | ? | ? | Define o widget de dica padrão (pelo nome) | AGE | nome | - |
| uiSetEventProcessed | ? | ? | Marca o evento atual como tratado (corta a propagação) (pelo nome) | AGE | tela | chat_ex.lua, frm_task_list_ex.lua, frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiSetGameCursor | ? | ? | Troca o cursor do jogo (pelo nome) | AGE | tela | frm_item_use_ex.lua, frm_skill_use_ex.lua |
| uiSetGenerateItemHint | ? | ? | Define gerador de dica de item (pelo nome) | AGE | nome | - |
| uiSetGodPractiseParam | ? | ? | Define parâmetro de prática divina (pelo nome) | AGE | tela | frm_user_ex.lua |
| uiSetImageFlipX | ? | ? | Espelha imagem no eixo X (pelo nome) | AGE | nome | - |
| uiSetImageFlipY | ? | ? | Espelha imagem no eixo Y (pelo nome) | AGE | nome | - |
| uiSetImageRenderOffset | ? | ? | Desloca o desenho da imagem (pelo nome) | AGE | nome | - |
| uiSetImageRotateZ | ? | ? | Gira a imagem de um widget (usada no mapa) (pelo nome) | AGE | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiSetImageSourceRect | ? | ? | Define o recorte da imagem de um widget (pelo nome) | AGE | tela | frm_pet_ex.lua, frm_pointshop.lua |
| uiSetText | ? | ? | Define o texto de um widget (pelo nome) | AGE | nome | - |
| uiSetToModal | ? | ? | Torna a janela modal (pelo nome) | AGE | tela | frm_pointshop.lua |
| uiSetToTop | ? | ? | Traz a janela para frente (pelo nome) | AGE | tela | chat_ex.lua, new_player_help.lua |
| uiSetUserConfig | uiSetUserConfig(k, v) | ? (nota do WBOT diz "nenhum"; não medido) | Grava uma configuração do usuário (chave, valor). WBOT usa só como reserva: o valor só vai a disco/servidor quando o personagem sai direito | AGE | WBOT | 00_base.lua:136, frm_wbot.lua:138 |
| uiSetWeaponMirageData | ? | ? | Define dados da ilusão (mirage) de arma (pelo nome) | AGE | tela | frm_change_ex.lua |

### uiCity (16)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCityWar_AcceptDefendCity | ? | ? | Aceita defender a cidade na guerra de cidades (pelo nome) | AGE | tela | frm_newcitywar_ex.lua |
| uiCityWar_CancelRegisterAttackCity | ? | ? | Cancela inscrição de ataque à cidade (pelo nome) | AGE | tela | frm_newcitywar_ex.lua |
| uiCityWar_CancelRegisterDefendCity | ? | ? | Cancela inscrição de defesa da cidade (pelo nome) | AGE | tela | frm_newcitywar_ex.lua |
| uiCityWar_GetCityInfo | ? | ? | Dados de uma cidade da guerra de cidades (pelo nome) | lê | tela | frm_guildshare_ex.lua, frm_newcitywar_ex.lua |
| uiCityWar_GetCitys | ? | ? | Lista das cidades da guerra (pelo nome) | lê | tela | frm_guildshare_ex.lua, frm_newcitywar_ex.lua |
| uiCityWar_GetGuildLeaderName | ? | ? | Nome do líder da guilda dona da cidade (pelo nome) | lê | tela | frm_newcitywar_ex.lua |
| uiCityWar_GetKillRecord | ? | ? | Registro de abates da guerra (pelo nome) | lê | tela | frm_newcitywar_ex.lua |
| uiCityWar_GetLastGuildWarTime | ? | ? | Hora da última guerra de guildas (pelo nome) | lê | nome | - |
| uiCityWar_GetMyGuildName | ? | ? | Nome da minha guilda (pelo nome) | lê | tela | frm_guildshare_ex.lua, frm_newcitywar_ex.lua |
| uiCityWar_GetNextGuildWarTime | ? | ? | Hora da próxima guerra de guildas (pelo nome) | lê | tela | frm_newcitywar_ex.lua |
| uiCityWar_IsGuildLeader | ? | ? | Sou líder de guilda? (pelo nome) | lê | tela | frm_newcitywar_ex.lua |
| uiCityWar_RegisterAttackCity | ? | ? | Inscreve a guilda para atacar a cidade (pelo nome) | AGE | tela | frm_newcitywar_ex.lua |
| uiCityWar_RegisterDefendCity | ? | ? | Inscreve a guilda para defender a cidade (pelo nome) | AGE | tela | frm_newcitywar_ex.lua |
| uiCityWar_ReqCityInfo | ? | ? | Pede ao servidor os dados da cidade (pelo nome) | AGE | tela | frm_guildshare_ex.lua, frm_newcitywar_ex.lua |
| uiCityWar_ReqKillRecord | ? | ? | Pede ao servidor o registro de abates (pelo nome) | AGE | tela | frm_newcitywar_ex.lua |
| uiCityWar_SetBundGuild | ? | ? | Vincula (bund) uma guilda (pelo nome) | AGE | tela | frm_guildshare_ex.lua, frm_newcitywar_ex.lua |

### uiEctype (16)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiEctypeAnswerInvite | ? | ? | Responde convite de sala de dungeon (pelo nome) | AGE | nome | - |
| uiEctypeBeginRoom | ? | ? | Inicia a sala de dungeon (pelo nome) | AGE | nome | - |
| uiEctypeChangePos | ? | ? | Troca de posição/vaga na sala (pelo nome) | AGE | nome | - |
| uiEctypeChat | ? | ? | Chat da sala de dungeon (pelo nome) | AGE | nome | - |
| uiEctypeCreateRoom | ? | ? | Cria sala de dungeon (pelo nome) | AGE | nome | - |
| uiEctypeEnterMyRoom | ? | ? | Entra na minha sala (pelo nome) | AGE | nome | - |
| uiEctypeEnterRoom | ? | ? | Entra numa sala (pelo nome) | AGE | nome | - |
| uiEctypeInviteOtherPlayer | ? | ? | Convida outro jogador para a sala (pelo nome) | AGE | nome | - |
| uiEctypeKickPlayer | ? | ? | Expulsa jogador da sala (pelo nome) | AGE | nome | - |
| uiEctypeLeaveRoom | ? | ? | Sai da sala (pelo nome) | AGE | nome | - |
| uiEctypeReady | ? | ? | Marca pronto na sala (pelo nome) | AGE | nome | - |
| uiEctypeRequestPopmenu | ? | ? | Pede menu de contexto de jogador da sala (pelo nome) | AGE | nome | - |
| uiEctypeRoomDetail | ? | ? | Detalhes de uma sala (pelo nome) | lê | nome | - |
| uiEctypeRoomDetailTeam1 | ? | ? | Detalhes do time 1 da sala (pelo nome) | lê | nome | - |
| uiEctypeRoomDetailTeam2 | ? | ? | Detalhes do time 2 da sala (pelo nome) | lê | nome | - |
| uiEctypeRoomList | ? | ? | Lista de salas (pelo nome) | lê | nome | - |

### uiBusiness (15)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiBusinessAddBuyItem | ? | false (7 formas de argumento) | Põe item na lista de compra. Argumento chutado (7 formas) devolveu false; assinatura ainda desconhecida. A tela compra por layWorld_frmNpcShopEx_btBuy | AGE | medido | LUA-DO-CLIENTE.md, frm_business_ex.lua |
| uiBusinessAddSaleItem | uiBusinessAddSaleItem(npcObjectId, itemObjectId) | true | Põe uma pilha da bolsa na lista de venda do NPC; repete por item. Para de aceitar por volta do 24º (visto 15/11) | AGE | medido | venda_pela_memoria.py:76, frm_business_ex.lua |
| uiBusinessBuy | ? | ? | Confirma a compra da lista (pelo nome) | AGE | tela | frm_business_ex.lua |
| uiBusinessCheckBuyDistance | uiBusinessCheckBuyDistance(obj) | false com a loja fechada, true com ela aberta | Perto o bastante para comprar? | lê | medido | LUA-DO-CLIENTE.md, frm_business_ex.lua |
| uiBusinessCheckSaleDistance | uiBusinessCheckSaleDistance(obj) | true | Perto o bastante do NPC para vender? | lê | medido | clientgate.md:44, frm_business_ex.lua |
| uiBusinessGetCanSaleItems | uiBusinessGetCanSaleItems(obj) | {{Money=18000, ObjectId=7765908}, ...} | Tudo que a bolsa tem de vendável a este NPC, com o valor da pilha. Lista o que ele ACEITA, não o que o bot deve vender (vendeu poções por engano em 14/11). Veio vazio minutos depois na mesma conta | lê | medido | venda_pela_memoria.py, frm_business_ex.lua |
| uiBusinessGetItemInfo | ? | ? | Dados de um item da loja (pelo nome) | lê | tela | frm_business_ex.lua |
| uiBusinessGetNpcShopInfo | ? | ? | Dados da loja do NPC (pelo nome) | lê | tela | frm_business_ex.lua |
| uiBusinessGetSaleItemHint | ? | ? | Dica de item da lista de venda (pelo nome) | lê | tela | frm_business_ex.lua |
| uiBusinessGetSaleItems | uiBusinessGetSaleItems(obj) | {8092604, ...} | A lista de venda montada; sobrevive entre vendas, não é recompra | lê | medido | LUA-DO-CLIENTE.md, frm_business_ex.lua |
| uiBusinessGetShopItemHint | ? | ? | Dica de item da loja (pelo nome) | lê | tela | frm_business_ex.lua |
| uiBusinessGetUserItemInfoByObjectId | uiBusinessGetUserItemInfoByObjectId(item) | {TableId=369, Count=61, SalePrice=1921} | Dados da pilha na bolsa: TableId, Count e SalePrice | lê | medido | venda_pela_memoria.py:74, frm_business_ex.lua |
| uiBusinessRemoveBuyItem | ? | ? | Tira item da lista de compra (pelo nome) | AGE | tela | frm_business_ex.lua |
| uiBusinessRemoveSaleItem | uiBusinessRemoveSaleItem(npc, item) (receita do LUA-DO-CLIENTE.md) | ? | Tira item da lista de venda; NÃO desfaz venda já feita | AGE | tela | frm_business_ex.lua |
| uiBusinessSale | uiBusinessSale(npcObjectId) | true; +1.921 de dinheiro em menos de 1 s | Vende a lista montada ao NPC | AGE | medido | venda_pela_memoria.py:77, frm_business_ex.lua |

### uiLineup (15)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiLineup_AgreeOtherJoinCamp | ? | ? | aceitar que outro jogador entre no acampamento/formação (pelo nome) | AGE | nome | - |
| uiLineup_CampReadyToMatch | ? | ? | marcar o acampamento como pronto para a partida (pelo nome) | AGE | nome | - |
| uiLineup_ChangeCampMap | ? | ? | trocar o mapa do acampamento (pelo nome) | AGE | nome | - |
| uiLineup_ChangeCampTactic | ? | ? | trocar a tática do acampamento (pelo nome) | AGE | nome | - |
| uiLineup_ChangeTeamArms | ? | ? | trocar a arma/tropa do time na formação (pelo nome) | AGE | nome | - |
| uiLineup_CreateCamp | ? | ? | criar um acampamento de formação (pelo nome) | AGE | nome | - |
| uiLineup_GetLineupAllCampsInfo | ? | ? | lista os acampamentos de formação (pelo nome) | lê | nome | - |
| uiLineup_GetLineupAllMapInfo | ? | ? | lista os mapas de formação (pelo nome) | lê | nome | - |
| uiLineup_GetLineupClassData | ? | ? | dados de classe da formação (pelo nome) | lê | nome | - |
| uiLineup_GetLineupMyCampInfo | ? | ? | info do meu acampamento (pelo nome) | lê | nome | - |
| uiLineup_GetLineupPosData | ? | ? | dados de posição na formação (pelo nome) | lê | nome | - |
| uiLineup_JoinCamp | ? | ? | entrar num acampamento (pelo nome) | AGE | nome | - |
| uiLineup_LeaveCamp | ? | ? | sair do acampamento (pelo nome) | AGE | nome | - |
| uiLineup_ShowMyCamp | ? | ? | mostrar o meu acampamento (pelo nome) | lê | nome | - |
| uiLineup_TeamMove | ? | ? | mover o time na formação (pelo nome) | AGE | nome | - |

### uiMail (14)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiMailCanSendItem | ? | ? | diz se dá para anexar item no correio (pelo nome) | lê | tela | frm_mail_ex.lua |
| uiMailCanWriteContent | ? | ? | diz se dá para escrever o texto da carta (pelo nome) | lê | tela | frm_mail_ex.lua |
| uiMailDeleteMail | ? | ? | apaga uma carta do correio (pelo nome) | AGE | tela | frm_mail_ex.lua, frm_mailtext_ex.lua |
| uiMailDialogCheckDistance | ? | ? | confere a distância do NPC do correio (pelo nome) | lê | tela | frm_mail_ex.lua, frm_mailtext_ex.lua |
| uiMailGetItem | ? | ? | pega o item anexado da carta (pelo nome) | AGE | tela | frm_mailtext_ex.lua |
| uiMailGetItemInfo | ? | ? | info do item anexado (pelo nome) | lê | nome | - |
| uiMailGetItemObjectIdByWidget | ? | ? | id do objeto do item a partir do widget (pelo nome) | lê | nome | - |
| uiMailGetList | ? | ? | lista as cartas (pelo nome) | lê | tela | frm_mail_ex.lua, lay_world_ex.lua |
| uiMailGetMail | ? | ? | lê o conteúdo de uma carta (pelo nome) | lê | nome | - |
| uiMailGetMoney | ? | ? | pega o dinheiro anexado da carta (pelo nome) | AGE | tela | frm_mailtext_ex.lua |
| uiMailGreateHint | ? | ? | monta a dica (hint) da carta (pelo nome) | lê | tela | frm_mail_ex.lua, frm_mailtext_ex.lua |
| uiMailMailViewMail | ? | ? | abre a carta para ver (pelo nome) | lê | nome | - |
| uiMailSendMail | ? | ? | envia uma carta (pelo nome) | AGE | tela | frm_mail_ex.lua |
| uiMailSetReaded | ? | ? | marca a carta como lida (pelo nome) | AGE | tela | frm_mailtext_ex.lua |

### uiPoint (14)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiPointCardCheckDistance | ? | ? | confere a distância do NPC de cartão de pontos (pelo nome) | lê | tela | frm_pointcard_ex.lua |
| uiPointCardUsePointCard | ? | ? | usa um cartão de pontos (pelo nome) | AGE | tela | frm_pointcard_ex.lua |
| uiPointShopGetCurCrystal | ? | ? | saldo de cristal da loja de pontos (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopGetCurFuli | ? | ? | saldo de "fuli" (bônus) da loja de pontos (pelo nome) | lê | nome | - |
| uiPointShopGetCurPoint | ? | ? | saldo de pontos da loja de pontos (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopGetInfo | ? | ? | info geral da loja de pontos (pelo nome) | lê | tela | frm_pointshop.lua, frm_pointshop_api.lua |
| uiPointShopGetItemCountInType | ? | ? | quantos itens há num tipo da loja (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopGetItemInfo | ? | ? | info de um item da loja (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopGetTypeCount | ? | ? | quantos tipos a loja tem (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopGetTypeInfo | ? | ? | info de um tipo da loja (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopIsActive | ? | ? | diz se a loja de pontos está ativa (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopItemHint | ? | ? | dica (hint) de um item da loja (pelo nome) | lê | tela | frm_pointshop.lua |
| uiPointShopOnBuy | ? | ? | compra um item da loja de pontos (pelo nome) | AGE | tela | frm_pointshop.lua |
| uiPointShopSetModelView | ? | ? | ajusta o modelo 3D exibido na loja (pelo nome) | lê | tela | frm_pointshop.lua |

### uiPet (13)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiPet_CarryPet | ? | ? | leva o pet consigo (pelo nome) | AGE | tela | frm_pet_ex.lua |
| uiPet_CheckNpcShowUiDistance | ? | ? | confere a distância do NPC para abrir a tela de pet (pelo nome) | lê | tela | frm_pet_ex.lua |
| uiPet_FreePet | ? | ? | solta/libera um pet (pelo nome) | AGE | tela | frm_pet_ex.lua |
| uiPet_GetMyCurrentCombatPetPetDataInfo | ? | ? | dados do pet de combate atual (pelo nome) | lê | tela | frm_actpet_ex.lua |
| uiPet_GetMyCurrentCombatPetSkillInfo | ? | ? | skills do pet de combate atual (pelo nome) | lê | tela | frm_actpet_ex.lua |
| uiPet_GetMyCurrentCombatPetSkillRichTextByIndex | ? | ? | texto rico da skill do pet de combate pelo índice (base ?) (pelo nome) | lê | tela | frm_actpet_ex.lua |
| uiPet_GetMyPetDataInfo | ? | ? | dados dos meus pets (pelo nome) | lê | tela | frm_pet_ex.lua |
| uiPet_GetMySmallPetData | ? | ? | dados do pet pequeno (pelo nome) | lê | tela | frm_smallpet_ex.lua |
| uiPet_GetMySmallPetSkillInfo | ? | ? | skills do pet pequeno (pelo nome) | lê | tela | frm_smallpet_ex.lua, frm_smallpetskill.lua |
| uiPet_GetMySmallPetSkillRichTextByIndex | ? | ? | texto rico da skill do pet pequeno pelo índice (base ?) (pelo nome) | lê | tela | frm_smallpet_ex.lua |
| uiPet_SavePet | ? | ? | guarda o pet (pelo nome) | AGE | tela | frm_pet_ex.lua |
| uiPet_SmallPetAddPoint | ? | ? | distribui ponto de atributo no pet pequeno (pelo nome) | AGE | tela | frm_smallpet_ex.lua |
| uiPet_SmallPetRename | ? | ? | renomeia o pet pequeno (pelo nome) | AGE | tela | frm_smallpet_ex.lua |

### uiWorld (12)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiWorldMap_AutoWalk | (continente, x, y) | sem retorno | o personagem ANDA até (x,y) pelo caminho do próprio jogo; a tela do mapa chama com a coordenada inteira (floor); ~7 u/s a pé (montaria não testada); para no ponto alcançável mais perto; não desvia de mobs | AGE | medido, bot | LUA-DO-CLIENTE.md:54-65; caminho_do_jogo.py:137, frm_world_map_ex.lua |
| uiWorldMap_CheckWorldMapCanShow | ? | ? | diz se o mapa-múndi pode abrir (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiWorldMap_ContinentCanAutoWalkById | (id do continente?) | ? | diz se o continente aceita AutoWalk (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiWorldMap_GetAllContinentInfo | ? | ? | lista todos os continentes (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiWorldMap_GetAllZoneInfo | () | lista de tabelas {Id, ContinentId, AreaLeft, AreaRight, AreaTop, AreaBottom} | lista as zonas; o WBOT escolhe a MENOR zona que contém o ponto (x,y) | lê | WBOT | 02_movimento (WBOT); 02-api-do-jogo.md:234, frm_world_map_ex.lua |
| uiWorldMap_GetContinentInfoById | (id do continente?) | ? | info de um continente pelo id (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiWorldMap_GetCurrentContinentInfo | ? | ? | info do continente atual (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiWorldMap_GetCurrentZoneInfo | () | {Id=45, Name="Cloud Island", ContinentId=17, AreaLeft, AreaRight, AreaTop, AreaBottom, BackGroundImg}; VAZIO dentro de cave | zona atual e seus limites; o nome é certo no mesmo instante (a memória fica presa no mapa anterior); dá o ContinentId que o AutoWalk pede | lê | medido | caminho_do_jogo.py:46, frm_world_map_ex.lua |
| uiWorldMap_GetSelfCurSceneInfo | () | cena, x, y, direção (ex.: 1, -342, -288, -0.1225) | posição e direção; a cena é o id da cave dentro (3 HH, 8 BC) e o mapa fora (1, 17, 56) | lê | medido | lugar_pelo_jogo.py:14, frm_world_map_ex.lua |
| uiWorldMap_GetSelfTeamOtherPlayerInfo | () | lista {Name, PosX, PosY, ContinentId, EctypeId} só dos OUTROS do time; medido fora de cave (EctypeId=0); dentro de cave NÃO medido e o WBOT diz que erra | posição dos companheiros sem chegar perto | lê | medido | LUA-DO-CLIENTE.md:292, frm_world_map_ex.lua |
| uiWorldMap_GetZoneInfoById | (id da zona?) | ? | info de uma zona pelo id (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |
| uiWorldMap_PlayWorldMapSound | ? | ? | toca o som do mapa-múndi (pelo nome) | lê | tela | frm_world_map_ex.lua, frm_worldmap_ex.lua |

### uiHotkey (11)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiHotkeyBindAccount | ? | ? | liga a tecla à conta (pelo nome) | AGE | tela | frm_key_settings.lua |
| uiHotkeyBindRole | ? | ? | liga a tecla ao personagem (pelo nome) | AGE | tela | frm_key_settings.lua |
| uiHotkeyGetHotkeyCodeInfo | (evento, i) | code, shift, ctrl, alt (i = 0 ou 1; code = tecla virtual do Windows) | lê a tecla ligada ao evento no slot i (índice base 0) | lê | WBOT | 60_integra.lua:98, frm_key_settings.lua |
| uiHotkeyGetHotkeyGroupList | () | titulos, eventos[titulo] = {evento,...} | lista os grupos de atalhos e seus eventos | lê | WBOT | 60_integra.lua:55, 02-api-do-jogo.md:159, frm_key_settings.lua |
| uiHotkeyGetHotkeyInfo | (evento) | descrição do atalho (ex.: "$msg_shortcut64") | lê a descrição do evento de atalho | lê | WBOT | 60_integra.lua:59, frm_key_settings.lua |
| uiHotkeyGetHotkeyName | (evento) | nome da tecla (ex.: "SHIFT+R") | lê o nome da tecla ligada ao evento | lê | WBOT | 02_movimento.lua:180, shortcut_ex.lua |
| uiHotkeyIsBindRole | ? | ? | diz se a tecla é por personagem (pelo nome) | lê | tela | frm_key_settings.lua |
| uiHotkeyLoad | ? | ? | carrega os atalhos (pelo nome) | AGE | tela | frm_key_settings.lua |
| uiHotkeyLoadDefaultSettings | ? | ? | volta os atalhos ao padrão (pelo nome) | AGE | tela | frm_key_settings.lua |
| uiHotkeySave | () | ? | grava os atalhos do cliente | AGE | WBOT | 60_integra.lua:66, 02-api-do-jogo.md:208, frm_key_settings.lua |
| uiHotkeySetHotkeyCode | (evento, i, code, shift, ctrl, alt) | boolean (false = o jogo recusou, ex.: tecla já usada) | regrava a tecla do evento no slot i (0 ou 1, base 0); code 0 e flags false = tira a tecla | AGE | WBOT | 60_integra.lua:60, frm_key_settings.lua |

### uiNpc (10)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiNpcDialogCheckDistance | (obj) | true | estou perto o bastante para falar com o NPC? (medido true; mas na Stone City deu false até a 1,0 u, então não serve de régua de distância) | lê | medido | LUA-DO-CLIENTE.md:111; stone_city.py:61, frm_dengjipai.lua |
| uiNpcDialogGetNpcInfo | () | com o diálogo aberto: id, nome, ícone (1053337, "Panda from Moon Dragon Village", "ic_npc126") | info do NPC do diálogo aberto | lê | medido | LUA-DO-CLIENTE.md:188, frm_dialoger_ex.lua |
| uiNpcDialogGetNpcInfoByObjectId | (obj?) | ? | info do NPC pelo id do objeto (pelo nome) | lê | tela | frm_buy_ex.lua |
| uiNpcDialogGetNpcTableInfo | ? | ? | info de tabela do NPC do diálogo (pelo nome) | lê | tela | expression.lua, frm_newcitywar_ex.lua |
| uiNpcDialogGetNpcTableInfoByObjectId | (obj) | 4653, 1 (TableId do NPC, e um segundo valor) | TableId do NPC; é o owner_table_id dos comandos npc_shop: | lê | medido | compra_pela_memoria.py:77, expression.lua |
| uiNpcGetDataByObjectId | (obj) | "Roaming Apothecary", 4653, 30, 100, 100, ... (nome, TableId, nível, hp) | dados do NPC pelo id do objeto | lê | medido | LUA-DO-CLIENTE.md:109 |
| uiNpcGetInfoByTableId | ? | ? | info do NPC pelo TableId (pelo nome) | lê | tela | task.lua, ui_judge_trump.lua |
| uiNpcGetRelatedTaskListByObjectId | (obj?) | ? | lista quests ligadas ao NPC; o WBOT só a cita como alternativa ao evento de diálogo, sem chamada (pelo nome) | lê | WBOT | 05-quests.md:528 |
| uiNpcGetSpcNpcSurviveInfo | ? | ? | info de sobrevivência de NPC especial/boss (pelo nome) | lê | tela | frm_boss_ex.lua |
| uiNpcRequestRefreshSpcNpc | ? | ? | pede ao servidor a atualização do NPC especial/boss (pelo nome) | AGE | tela | frm_boss_ex.lua |

### uiTitle (10)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiTitle_CancelCurTitle | ? | ? | tira o título atual (pelo nome) | AGE | nome | - |
| uiTitle_CancelCurTitle_NoBuff | ? | ? | tira o título atual sem o buff (pelo nome) | AGE | nome | - |
| uiTitle_ChangeCurTitle | ? | ? | troca o título atual (pelo nome) | AGE | nome | - |
| uiTitle_ChangeCurTitle_NoBuff | ? | ? | troca o título atual sem o buff (pelo nome) | AGE | nome | - |
| uiTitle_GetAllTitleClassInfo | ? | ? | lista as classes de título (pelo nome) | lê | nome | - |
| uiTitle_GetCurTitle | ? | ? | título atual (pelo nome) | lê | nome | - |
| uiTitle_GetCurTitle_NoBuff | ? | ? | título atual sem o buff (pelo nome) | lê | nome | - |
| uiTitle_GetTitleByClassId | ? | ? | títulos de uma classe (pelo nome) | lê | nome | - |
| uiTitle_GetTitleInfoById | ? | ? | info de um título pelo id (pelo nome) | lê | nome | - |
| uiTitle_TitleToShow | ? | ? | título a exibir (pelo nome) | lê | nome | - |

### uiCalendar (9)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCalendarCreateUserEvent | ? | ? | cria evento do usuário no calendário (pelo nome) | AGE | tela | frm_calendar.lua |
| uiCalendarDeleteUserEvent | ? | ? | apaga evento do usuário (pelo nome) | AGE | tela | frm_calendar.lua |
| uiCalendarGetCalendarInfo | ? | ? | info do calendário (pelo nome) | lê | tela | frm_calendar.lua |
| uiCalendarGetEventDetailsTypeInfo | ? | ? | tipos de detalhe do evento (pelo nome) | lê | tela | frm_calendar.lua |
| uiCalendarGetEventIdList | ? | ? | lista de ids de evento (pelo nome) | lê | tela | frm_calendar.lua |
| uiCalendarGetEventInfo | ? | ? | info de um evento (pelo nome) | lê | tela | frm_calendar.lua |
| uiCalendarGetNameList | ? | ? | lista de nomes do calendário (pelo nome) | lê | nome | - |
| uiCalendarGetScheduleData | ? | ? | dados da agenda (pelo nome) | lê | tela | frm_calendar.lua |
| uiCalendarSyncEventFromOther | ? | ? | sincroniza evento vindo de outro (pelo nome) | AGE | tela | frm_calendar.lua |

### uiIs (8)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiIsCharacterAllowed | ? | ? | Nome de personagem é permitido (pelo nome) | lê | tela | lay_new_character2.lua |
| uiIsCrystalShopOpen | ? | ? | Loja de cristal está aberta (pelo nome) | lê | tela | frm_pointshop.lua |
| uiIsEnableDelRole | ? | ? | Pode apagar personagem (pelo nome) | lê | tela | lay_select_character2.lua |
| uiIsFuliShopOpen | ? | ? | Loja Fuli está aberta (pelo nome) | lê | nome | ? |
| uiIsKeyPressed | ? | ? | Tecla está pressionada (pelo nome) | lê | tela | default_theme.lua, frm_item_ex.lua |
| uiIsSkyCityWeaponMirageOpen | ? | ? | Miragem de arma da Sky City está aberta (pelo nome) | lê | tela | frm_item_ex.lua |
| uiIsSkyCityWingOpen | ? | ? | Asa da Sky City está aberta (pelo nome) | lê | nome | ? |
| uiIsUserHaveCacheAction | ? | ? | Usuário tem ação em cache (pelo nome) | lê | tela | frm_dead_ex.lua |

### uiLoot (8)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiLootBody_AssignItem | ? | ? | Atribui item do corpo (pelo nome) | AGE | tela | loot_body_ex.lua |
| uiLootBody_CanLoot | ? | ? | Pode lootar (pelo nome); WBOT só cita no texto. | lê | WBOT | expression.lua |
| uiLootBody_CancelViewDropItem | (corpoId) | nenhum | Fecha a vista do corpo. | AGE | WBOT | loot_body_ex.lua |
| uiLootBody_GetBodyItemInfo | (corpoId, dropId) | img, nome | Ícone e nome de um item do corpo. | lê | WBOT | loot_body_ex.lua, 02-api-do-jogo.md:57 |
| uiLootBody_GetGoldString | ? | ? | Texto do ouro do corpo (pelo nome); WBOT só cita no texto. | lê | WBOT | loot_body_ex.lua |
| uiLootBody_GetTeamUserNameList | ? | ? | Nomes do time para o loot (pelo nome); WBOT só cita no texto. | lê | WBOT | loot_body_ex.lua |
| uiLootBody_GetViewItemInfo | (corpoId) | count, lista de {Id, Type, IsLoot}; Type EV_NPC_BODY_DROP_TYPE_GOLD = ouro | Itens do corpo aberto (aberto antes por uiSendTestEvent("WBOTV"..id)). | lê | WBOT | loot_body_ex.lua, 02-api-do-jogo.md:57 |
| uiLootBody_LootOne | (corpoId, itemId) | nenhum | Pega um item (ou ouro) do corpo. | AGE | WBOT | loot_body_ex.lua, 02-api-do-jogo.md:57 |

### uiSee (8)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiSeeEquipGetCurAppearance | ? | ? | Aparência atual do equipamento visto (pelo nome) | lê | tela | frm_itemlook_ex.lua |
| uiSeeEquipGetCurEquipItemByPart | ? | ? | Item equipado por parte, no personagem visto (pelo nome) | lê | tela | frm_itemlook_ex.lua |
| uiSeeEquipGetCurEquipModelByPart | ? | ? | Modelo equipado por parte, no personagem visto (pelo nome) | lê | tela | frm_itemlook_ex.lua |
| uiSeeEquipGetCurModel | ? | ? | Modelo atual do personagem visto (pelo nome) | lê | tela | frm_itemlook_ex.lua |
| uiSeeEquipGetDefaultModelByPart | ? | ? | Modelo padrão por parte (pelo nome) | lê | nome | ? |
| uiSeeEquipGetEquipParamByPart | ? | ? | Parâmetros do equipamento por parte (pelo nome) | lê | tela | frm_itemlook_ex.lua |
| uiSeeEquipGetEquipedItemHintByPart | ? | ? | Dica do item equipado por parte (pelo nome) | lê | tela | frm_itemlook_ex.lua |
| uiSeeEquipGetOtherObjectId | ? | ? | Id do objeto do outro jogador visto (pelo nome) | lê | tela | frm_itemlook_ex.lua |

### uiGift (7)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiGiftGetGiftStateBagInfoById | ? | ? | Info do estado da bolsa de presente por id (pelo nome) | lê | nome | ? |
| uiGiftGetGiftStateInfoById | ? | ? | Info do estado do presente por id (pelo nome) | lê | nome | ? |
| uiGiftGetUserGiftStateInfo | ? | ? | Estado dos presentes do usuário (pelo nome) | lê | nome | ? |
| uiGiftPickBag | ? | ? | Pega uma bolsa de presente (pelo nome) | AGE | nome | ? |
| uiGiftPickItem | ? | ? | Pega um item de presente (pelo nome) | AGE | nome | ? |
| uiGiftResGetGiftBagInfoById | ? | ? | Info de recurso da bolsa de presente por id (pelo nome) | lê | nome | ? |
| uiGiftResGetGiftItemInfoById | ? | ? | Info de recurso do item de presente por id (pelo nome) | lê | nome | ? |

### uiPve (7)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiPveGetBossIdList | ? | ? | Lista de ids de chefe do PVE (pelo nome) | lê | tela | frm_argescale_pve.lua |
| uiPveGetConfig | ? | ? | Configuração do PVE (pelo nome) | lê | tela | frm_argescale_pve.lua |
| uiPveGetRankCount | ? | ? | Quantidade de registros do ranking PVE (pelo nome) | lê | tela | frm_argescale_pve.lua |
| uiPveGetRankRecordInfo | ? | ? | Registro do ranking PVE (pelo nome) | lê | tela | frm_argescale_pve.lua |
| uiPveGetRebornAreaIdList | ? | ? | Lista de áreas de renascimento do PVE (pelo nome) | lê | tela | frm_argescale_pve.lua |
| uiPveUpdateInfo | ? | ? | Pede atualização das infos do PVE (pelo nome) | AGE | tela | frm_argescale_pve.lua |
| uiPveUpdateRank | ? | ? | Pede atualização do ranking PVE (pelo nome) | AGE | tela | frm_argescale_pve.lua |

### uiTeam (7)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiTeamCanInviteByName | (nome) | boolean (true no líder) | Posso convidar este nome? | lê | medido | frm_friends_ex.lua |
| uiTeamGetCount | () | 6 com 5 no time (a conferir o que conta a mais) | Tamanho do time. | lê | medido | system_data.lua, system_assistant_userhelp.lua |
| uiTeamGetMemberInfo | (i)  i=0 é o próprio, 1..4 os outros | guid(texto), id, é_líder, {efeitos}, conectado (medido 22/12/2026), ícone, nome, nível, ?, HP, HP_MAX, MP, MP_MAX | Painel de um membro do time: HP, buffs, nome, nível. | lê | medido | frm_team_ex.lua, time_pelo_jogo.py:3 |
| uiTeamGetMemberPetInfo | (i) | 0, false, 0, 0 (sem pet chamado) | Pet do companheiro. | lê | medido | frm_team_ex.lua |
| uiTeamHaveTeam | () | boolean | Estou em time? | lê | medido | PONTEIROS.md:770 |
| uiTeamInviteByName | (nome) | true; o convite chega | Convida o jogador pelo nome (só o líder). | AGE | medido | frm_friends_ex.lua, convite_pelo_jogo.py:4 |
| uiTeamIsCaptain | () | boolean | Sou o líder? | lê | medido | LUA-DO-CLIENTE.md:35 |

### uiArea (6)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiAreaGetCurrentAreaInfo | () | nome da sub-área (string), ex.: "Black Wind Camp Dungeon" | Nome da sub-área atual; igual ao texto da memória, mas nunca preso (1.800/1.800 certas em 07/12/2026). | lê | medido | lay_world_ex.lua |
| uiAreaGetNearNpcInfo | (tableId) | id, nome, x, y, continente, ... (ex.: 1022, "Desert Roarer - Zhao Zhang", 586, 1898, 56, true, 1, false); {} fora da área | Dados de um NPC da lista de uiAreaGetNearNpcList; só responde id que está na lista da zona atual. | lê | medido | frm_nearby_user_npc.lua, 02-api-do-jogo.md:94 |
| uiAreaGetNearNpcList | () | nome da área (string), {ids de tabela dos NPCs} | Lista os NPCs dos arredores da zona atual. | lê | medido | frm_nearby_user_npc.lua, 21_quest_rota.lua:309 |
| uiAreaGetNearPlayerInfo | ? | ? | Info de um jogador próximo (pelo nome) | lê | tela | frm_nearby_user_npc.lua |
| uiAreaGetNearPlayerList | ? | ? | Lista de jogadores próximos (pelo nome) | lê | tela | frm_nearby_user_npc.lua |
| uiAreaRefreshNearPlayerData | ? | ? | Atualiza os dados dos jogadores próximos (pelo nome) | AGE | tela | frm_nearby_user_npc.lua |

### uiConcentrate (6)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiConcentrateCanConcentrate | ? | ? | Pode concentrar (pelo nome) | lê | tela | frm_concentrate.lua |
| uiConcentrateGetData | ? | ? | Dados da concentração (pelo nome) | lê | tela | frm_concentrate.lua |
| uiConcentrateIsOpen | ? | ? | Concentração está aberta (pelo nome) | lê | nome | ? |
| uiConcentrateStart | ? | ? | Inicia a concentração (pelo nome) | AGE | tela | frm_concentrate.lua |
| uiConcentrateStop | ? | ? | Para a concentração (pelo nome) | AGE | tela | frm_concentrate.lua |
| uiConcentrateToggleConcentrate | ? | ? | Liga/desliga a concentração (pelo nome) | AGE | tela | frm_user_ex.lua |

### uiConnection (6)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiConnectionAddConnection | ? | ? | Adiciona uma conexão (amigo) (pelo nome) | AGE | tela | frm_friends_ex.lua |
| uiConnectionGetConnectionInfoByEvId | (id) | nick, nível, time, zona, online, mortes, vingança | Dados de um contato da lista; medido em 22/12/2026 (nick) | lê | tela | frm_blessingscard.lua, frm_friends_ex.lua |
| uiConnectionGetConnectionList | (EV_CONNECTION_FRIEND, _ENEMY ou _BLOCK = 2) | tabela de ids | Amigos, inimigos ou Block list; medido em 22/12/2026 (Block) | lê | tela | frm_blessingscard.lua, frm_friends_ex.lua |
| uiConnectionRemoveConnection | (nick, EV_CONNECTION_*) | bool | Tira o contato da lista. USADO por `convite_pelo_jogo.desbloquear` | AGE | tela | frm_friends_ex.lua |
| uiConnectionShowPopmenuPlayer | ? | ? | Abre o menu de contexto de uma conexão (pelo nome) | AGE | tela | frm_friends_ex.lua, frm_teach_ex.lua |
| uiConnectionShowUiByConnection | ? | ? | Abre a tela de uma conexão (pelo nome) | AGE | nome | ? |

### uiWeapon (6)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiWeaponMirage | ? | ? | Aplica a miragem de arma (pelo nome) | AGE | tela | frm_change_ex.lua |
| uiWeaponMirageDataReq | ? | ? | Pede os dados da miragem de arma (pelo nome) | AGE | tela | frm_item_ex.lua |
| uiWeaponMirageGetMaterialCount | ? | ? | Quantidade de material da miragem (pelo nome) | lê | tela | frm_change_ex.lua |
| uiWeaponMirageRefresh | ? | ? | Atualiza a miragem de arma (pelo nome) | AGE | tela | frm_item_ex.lua |
| uiWeaponMirageSel | ? | ? | Seleciona uma miragem (pelo nome) | AGE | tela | frm_item_ex.lua |
| uiWeaponMirageSelfModel | ? | ? | Modelo do próprio personagem na miragem (pelo nome) | AGE | tela | frm_item_ex.lua |

### uiAudio (5)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiAudioGetDefaultConfig | ? | ? | Config de áudio padrão (pelo nome) | lê | tela | system_menu_ex.lua |
| uiAudioGetUserConfig | ? | ? | Config de áudio do usuário (pelo nome) | lê | tela | system_menu_ex.lua |
| uiAudioSet3DSound | ? | ? | Liga/desliga som 3D (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiAudioSetMusicVolumeRate | ? | ? | Volume da música (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiAudioSetSoundVolumeRate | ? | ? | Volume dos efeitos sonoros (pelo nome) | AGE | tela | system_menu_ex.lua |

### uiFind (5)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiFindExVarChangeRate | ? | ? | Taxa de mudança de variável extra (pelo nome) | lê | nome | ? |
| uiFindHyperLinkRectInEditBox | (editbox, chave) | l, t, r, b, achou (WBOT: no oficial "nunca acha") | Retângulo de um hiperlink dentro de uma caixa de texto. | lê | WBOT | new_player_help.lua, 02-api-do-jogo.md:86 |
| uiFindInputBoxByForm | ? | ? | Acha a caixa de entrada do form (pelo nome) | lê | tela | default_theme.lua |
| uiFindItemRectInTree | ? | ? | Retângulo de um item dentro de uma árvore (pelo nome) | lê | tela | expression.lua, new_player_help.lua |
| uiFindMessageBoxByForm | (form), ex.: SAPI.GetParent(self) | ? | Acha a caixa de mensagem dona do form. | lê | tela | default_theme.lua |

### uiFishing (5)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiFishingGetCurDayCnt | ? | ? | Pescas feitas hoje (pelo nome) | lê | tela | frm_skill_ex.lua |
| uiFishingGetLevData | ? | ? | Dados do nível de pesca (pelo nome) | lê | tela | frm_skill_ex.lua |
| uiFishingGetOneDayMaxCnt | ? | ? | Máximo de pescas por dia (pelo nome) | lê | tela | frm_skill_ex.lua |
| uiFishingTakeOutFishBait | ? | ? | Tira a isca (pelo nome) | AGE | tela | frm_fishbait.lua |
| uiFishingUseFishBait | ? | ? | Usa a isca (pelo nome) | AGE | tela | frm_fishbait.lua |

### uiShow (5)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiShowPopmenuCurrentCombatPet | ? | ? | Abre o menu do pet de combate atual (pelo nome) | AGE | tela | frm_combat_pet_ex.lua |
| uiShowPopmenuNpc | ? | ? | Abre o menu de um NPC (pelo nome) | AGE | tela | chat_ex.lua |
| uiShowPopmenuPlayer | ? | ? | Abre o menu de um jogador (pelo nome) | AGE | tela | chat_ex.lua, frm_freeshop_ex.lua |
| uiShowPopmenuTarget | ? | ? | Abre o menu do alvo (pelo nome) | AGE | tela | frm_target_ex.lua |
| uiShowPopupMenu | ? | ? | Abre um menu pop-up (pelo nome) | AGE | tela | frm_top10_ex.lua, loot_body_ex.lua |

### uiCreature (4)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCreatureAddAttrEvent | ? | ? | Registra evento de atributo de criatura (pelo nome) | lê | nome | ? |
| uiCreatureFindRelVar | ? | ? | Acha variável relativa de criatura (pelo nome) | lê | nome | ? |
| uiCreatureGetDataByObjectId | ? | ? | Dados de uma criatura pelo id do objeto (pelo nome) | lê | tela | scene_hint_ex.lua |
| uiCreatureIsNpcObjectId | ? | ? | O id do objeto é de NPC (pelo nome) | lê | nome | ? |

### uiPeach (4)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiPeachGetRegistrationList | ? | ? | Lista de inscritos (pêssego) (pelo nome) | lê | tela | frm_dengjipai.lua |
| uiPeachRefreshRegistrationList | ? | ? | Atualiza a lista de inscritos (pelo nome) | AGE | tela | frm_dengjipai.lua |
| uiPeachRegister | ? | ? | Inscreve-se (pelo nome) | AGE | tela | frm_dengjipai.lua |
| uiPeachUnRegister | ? | ? | Cancela a inscrição (pelo nome) | AGE | tela | frm_dengjipai.lua |

### uiRoll (3)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiRollItem_GetItemInfo | (npcOid, dropId) | ?, nome (2º retorno é o nome do item) | Info do item de uma janela de roll (frmRollItem1..10; npcOid/dropId vêm de f:Get). | lê | Fausto | frm_itemroll_ex.lua, PcpBot.cs:1291 |
| uiRollItem_GetRollItemTimeLimit | ? | ? | Tempo limite do roll (pelo nome) | lê | tela | frm_itemroll_ex.lua |
| uiRollItem_RollItem | ? | ? | Rola (dados) pelo item (pelo nome) | AGE | tela | frm_itemroll_ex.lua |

### uiAnti (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiAntiRobotAnswer | ? | ? | Envia a resposta do anti-robô (pelo nome) | AGE | tela | frm_anti_robot_ex.lua |
| uiAntiRobotGetData | ? | ? | Dados da pergunta anti-robô (pelo nome) | lê | tela | frm_anti_robot_ex.lua |

### uiAsk (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiAskAndAnswer_GetInfo | ? | ? | Info da pergunta (pelo nome) | lê | tela | frm_question.lua |
| uiAskAndAnswer_SendAnswer | ? | ? | Envia a resposta (pelo nome) | AGE | tela | frm_question.lua |

### uiCheck (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCheckCanBuyStallItem | ? | ? | Pode comprar item da barraca (pelo nome) | lê | tela | frm_freeshop_ex.lua |
| uiCheckCanStallItem | ? | ? | Pode pôr item na barraca (pelo nome) | lê | tela | frm_freeshop_ex.lua |

### uiDebug (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiDebugShowCreatureAttr | ? | ? | Mostra atributos da criatura (debug) (pelo nome) | AGE | nome | ? |
| uiDebugShowMemoryUsed | ? | ? | Mostra memória usada (debug) (pelo nome) | AGE | tela | frm_mem_state.lua |

### uiFormat (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiFormatLocalTime | ? | ? | Formata hora local em texto (pelo nome) | lê | tela | frm_item_ex.lua |
| uiFormatTime | ? | ? | Formata tempo em texto (pelo nome) | lê | tela | frm_coliseumroominfo_ex.lua, frm_add_extend_bag.lua |

### uiHelp (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiHelpGetHelpConfig | ? | ? | lê a configuração da ajuda (pelo nome) | lê | tela | frm_boss_ex.lua, frm_help_prompt_ex.lua |
| uiHelpGetHelpMenuList | ? | ? | lista o menu de ajuda (pelo nome) | lê | tela | frm_help_ex.lua |

### uiMessage (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiMessage | ? | ? | mostra uma mensagem (pelo nome) | AGE | tela | frm_pointshop.lua, http_event_register_api.lua |
| uiMessageBox | ? | ? | abre caixa de mensagem/confirmação (pelo nome) | AGE | tela | frm_auto_bar.lua, frm_blend_ex.lua (usada em dezenas de telas) |

### uiMini (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiMiniMapDraw | ? | ? | desenha o minimapa (pelo nome). A doc a lista entre as funções quentes de desenho deixadas fora da escuta | AGE | tela | lay_world_ex.lua; só citada na lista de funções quentes de LUA-DO-CLIENTE.md:267 e escuta.py (nenhum uso pelo bot) |
| uiMiniMapUserMove | ? | ? | movimento do usuário pelo minimapa (pelo nome) | AGE | tela | lay_world_ex.lua |

### uiPev (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiPevGetBossInfo | ? | ? | lê dados de chefe do PvE (pelo nome) | lê | tela | frm_argescale_pve.lua |
| uiPevGetRebornAreaInfo | ? | ? | lê dados da área de renascimento do PvE (pelo nome) | lê | tela | frm_argescale_pve.lua |

### uiRequest (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiRequestExitGame | ? | ? | pede para sair do jogo (pelo nome) | AGE | tela | system_menu_ex.lua |
| uiRequestPopmenu | ? | ? | pede abrir menu popup (pelo nome) | AGE | tela | frm_coliseumroominfo_ex.lua |

### uiRun (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiRunGetPathInfo | ? | ? | lê info do percurso da corrida (pelo nome) | lê | tela | frm_race.lua |
| uiRunIsOpen | ? | ? | diz se a corrida está aberta (pelo nome) | lê | tela | frm_race.lua |

### uiShortcut (2)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiShortcutGetData | ? | ? | lê dado de atalho (pelo nome) | lê | tela | shortcut_ex.lua |
| uiShortcutSetData | ? | ? | grava dado de atalho (pelo nome) | AGE | tela | shortcut_ex.lua |

### uiCan (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCanUseGodSystem | ? | ? | diz se pode usar o sistema "God" (pelo nome) | lê | tela | frm_user_ex.lua |

### uiClear (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiClearDrag | uiClearDrag() (sem argumentos; WBOT a guarda com `if uiClearDrag then`) | nada usado | cancela o item/atalho que está sendo arrastado; WBOT chama ao fim de um arrastar-e-soltar | AGE | WBOT | frm_item_ex.lua; WBOT\wbot-main\wbot\src\11_loot.lua:65 |

### uiClient (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiClientMsg | uiClientMsg(texto, true) (2º argumento `true` em todos os usos do WBOT; sentido: ?) | nada usado | mostra texto na linha de sistema do cliente | AGE | WBOT | frm_blend_ex.lua, frm_build_ex.lua; WBOT\Descobertas\02-api-do-jogo.md:19 |

### uiConvert (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiConvertByType | ? | ? | converte valor por tipo (pelo nome) | lê | tela | expression.lua, new_player_help.lua |

### uiCopy (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCopyText | ? | ? | copia texto para a área de transferência (pelo nome) | AGE | tela | frm_top10_ex.lua |

### uiCreate (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiCreateRichText | ? | ? | cria texto rico (pelo nome) | AGE | tela | frm_mail_ex.lua, frm_user_ex.lua |

### uiDrag (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiDragOut | ? | ? | arrasta para fora / solta o item arrastado (pelo nome) | AGE | tela | frm_item_ex.lua, shortcut_ex.lua |

### uiEnable (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiEnableErrorBox | ? | ? | liga/desliga a caixa de erro (pelo nome) | AGE | nome | nenhuma tela cita |

### uiError (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiError | ? | ? | registra/mostra erro (pelo nome) | AGE | tela | api_global.lua, default_theme.lua |

### uiEscape (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiEscapeHit | ? | ? | trata a tecla ESC (pelo nome) | AGE | tela | frm_task_list_ex.lua |

### uiGetglobal (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiGetglobal | uiGetglobal("layWorld.frmX") ou caminho com filho, ex. "layWorld.frmNpcShopEx.btnCustom"..n (btnCustom1 = 1º item, base 1) | objeto widget; com ele: :getVisible() -> true/false, :Get("NpcObjectId"), :Show(), :Hide() | acha um widget da interface pelo caminho com pontos | lê (Show/Hide e cliques por cima dele AGEM) | medido | chat_ex.lua, default_hint.lua; LUA-DO-CLIENTE.md:45 |

### uiInfo (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiInfo | ? | ? | mostra aviso de informação (pelo nome) | AGE | tela | api_global.lua, chat_ex.lua |

### uiInput (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiInputBox | ? | ? | abre caixa de digitação (pelo nome) | AGE | tela | frm_coliseum_ex.lua, frm_friends_ex.lua |

### uiLan (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiLanString | uiLanString(chave), ex. "msg_task_finish_coor", "Arc" | string traduzida do idioma do cliente | traduz uma chave de texto do jogo | lê | WBOT | api_global.lua, chat_ex.lua; WBOT\Descobertas\02-api-do-jogo.md:79 |

### uiLogin (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiLoginDo | ? | ? | executa o login (pelo nome) | AGE | nome | nenhuma tela cita |

### uiModel (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiModel_GetModelInfo | ? | ? | lê info de modelo 3D (pelo nome) | lê | tela | frm_item_use_ex.lua, itembook.lua |

### uiMove (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiMoveToTop | ? | ? | traz a janela para o topo (pelo nome) | AGE | tela | chat_ex.lua |

### uiMurder (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiMurder_MurderUserByName | ? | ? | ataca/assassina jogador pelo nome (pelo nome) | AGE | tela | frm_killertip_ex.lua |

### uiNet (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiNetGetData | uiNetGetData() (sem argumentos) | 77 a 154 (ping em ms com o servidor) | lê a latência com o servidor | lê | medido | shortcut_ex.lua; LUA-DO-CLIENTE.md:295 |

### uiOpen (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiOpenUrl | ? | ? | abre endereço web no navegador (pelo nome) | AGE | tela | frm_pointshop.lua, lay_world.lua |

### uiPost (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiPost | uiPost(link): 1 argumento, string do hlink sem prefixo, ex. "task:TryAccept?id=<q>&npc=<objId>", "NpcDialog:Step2" | ? | envia ao servidor o comando GHTTP de um link do diálogo (é o que o clique do texto rico faz) | AGE ⚠ derrubou (WBOT: comentário v1.77/1.82 diz que uiPost/uiTaskAcceptTask derrubavam o client no oficial; o BlazesBot usa o hlink pelo gate, LUA-DO-CLIENTE.md:176). Com `RequestIntoEctype:cave?id=N` NÃO derrubou: N `uiPost` num trecho saem no mesmo quadro (BC, conta01, 11/12/2026: 4 por quadro = 121 pedidos/s, 120,6 recusas/s, 0 erro em 2 min); é a `Rajada` de `bot/pedido_de_entrada.py` | WBOT | frm_dialoger_ex.lua, http_event_register_api.lua; WBOT\Descobertas\02-api-do-jogo.md:83 |

### uiRegister (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiRegisterEscWidget | ? | ? | registra a janela para fechar com ESC (pelo nome) | AGE | tela | chat_ex.lua, frm_actpet_ex.lua |

### uiReq (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiReqSkyCityWeaponMirageOpen | ? | ? | pede abrir a miragem de arma da Cidade Celeste (pelo nome) | AGE | tela | frm_change_ex.lua, frm_item_ex.lua |

### uiSelect (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiSelectServer | ? | ? | escolhe o servidor (pelo nome) | AGE | nome | nenhuma tela cita |

### uiSend (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiSendTestEvent | uiSendTestEvent(texto), ex. "TargetNearestEnemy" (TAB); "WBOT..." só existe com o desvio do WBOT | ? | dispara um evento de teste do cliente; "TargetNearestEnemy" é o TAB. Textos "WBOTx" são comandos do desvio do WBOT, não do jogo | AGE | WBOT | WBOT\Descobertas\01-arquitetura-e-ciclo.md:37, :87 |

### uiUse (1)
| função | assinatura | retorno | o que faz | efeito | prova | onde |
|---|---|---|---|---|---|---|
| uiUseGodItemMinLevel | ? | ? | nível mínimo para usar item "God" (pelo nome) | lê | tela | frm_user_ex.lua |
