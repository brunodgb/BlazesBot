# Síntese da engenharia reversa do client.exe 6403 para o BlazesBot

Origem: 8 frentes (inventario, rede, lua, tabelas, mundo, ui, regras, motor) e o verificador adversarial.
Legenda: CONF = confirmado, PARC = parcial (mecanismo visto, uso não provado), REFUT = refutado (descartado).
Regra do bot: nada vale antes de provado ao vivo no log ou no jogo. Todo item abaixo é só leitura até a prova.
Limite desta síntese: a checagem "já está nos docs do bot?" usou o que os verificadores apuraram. Não reabri o `rg` nos docs.

## 1. Ranking (top 15)

Ordem: valor x risco x esforço. "Ghidra" diz se precisa de pedido novo.

### 1. Resolver janela pela árvore de UI, sem varrer o heap (CONF)
- Problema: `core/janelas_da_ui.achar` varre o heap por 1,5 a 3 s e precisa de cache por (pid,hwnd). Janela que nasce depois some até nova varredura.
- Caminho: gerenciador fixo `0x12CE2E0`; `+0x7C` = lista de camadas (nó: next +0, prev +4, widget* +8); filhos em `[w+0x1F4]+0x14`; nome em `+0x20C` (size `+0x21C`, cap `+0x220`); pai em `+0x1F8`.
- Evidência: BDDC90/C5DB90/BE1060 desmontados e conferidos pelo verificador. 11.083 widgets andados num cliente (pid 61184), 8 camadas.
- Arquivo: `blazesbot/core/janelas_da_ui.py` (scan atual vira reserva).
- Prova ao vivo: resolver `layWorld.frmDialogerEx` e outras 5 janelas em 3+ clientes; comparar endereço e tempo (ms) com o scan. Só com `0x12CE2E0` igual em todos.
- Ressalva: provado em 1 cliente. PONTEIROS int-16 chama `0x12CE2E0` de "morta" e `0x12CE340` de "rebase +0x60"; `0x12CE340` é `mgr+0x60`, o rótulo precisa ser reconciliado.
- Ghidra: não (pedir só `0xBDDC90`, `0xBD3850` por segurança).

### 2. Queda de conexão por memória (EV_NetClientTcp) (PARC)
- Problema: `avaliar_saude`/watchdog detectam queda por imagem e janela; a imagem erra calada e chega depois.
- Caminho: `[[[0x1144BE8]+4]+0x20]` = objeto (vtable `0xF2361C`); `+0xF4` estado (3 ok, 4 desconectado); `+0x15C` motivo (3 timeout 180 s, 4 recv, 6 seq, 7 datasize, 8 read); ponteiro 0 = sem conexão.
- Evidência: 7B0DC9, 74D310, B107C0 (vtable[12]) conferidos. Que `[gc+4]+0x20` seja o mesmo `this` de 74ECB0 é inferido.
- Arquivo: `blazesbot/bot/watchdog.py` + leitor em `core/memory.py`.
- Prova: ler em 11 clientes logados (esperado 3) e em um derrubado de propósito (live-login-test). Usar só como sinal extra (N leituras), nunca derrubar relogin sozinho. Medir se login e seleção de char dão estado diferente.
- Ghidra: sim, `0xB12510`, `0xB128B0`, `0xB11910`, `0xB11AA0`.

### 3. Skill pronta pela memória (recarga própria e global) (PARC)
- Problema: o bot só tem MaskValue via Lua; a barra decide por tempo fixo.
- Caminho: `[jog+0x840]` (CSkillContainer, vtable `0xE957DC`); mapa de skills `+0x154`; por skill: byte `+0x10` flag, ushort `+0x12` id, dword `+0x18` tick final; global `+0x23C` fim, `+0x240` duração.
- Correção do verificador: o relógio é `timeGetTime` (stub `0x9F26F0` = jmp IAT `0xE874C4`), não GetTickCount. O bot lê com `winmm.timeGetTime` na mesma máquina; "impossível de fora" está errado. Regra "pronta = flag 0 ou tick >= fim" é incompleta: flag 0 com fim futuro (skill 215) é promovida a 1 pela função; há desvio de nível/requisito (`0x9B9FA0`).
- Arquivo: novo leitor em `core/memory.py`, uso em `bot/luta_de_cave.py` e APP.
- Prova: comparar no mesmo instante com `uiSkill_GetMySkillMaskValue` em skills de recarga curta e longa; medir deriva em ms.
- Ghidra: sim, `0x9BA190`, `0x5D89B0`, `0x5D48C0`, `0x5D3480`.

### 4. Buffs por memória, do jogador e do alvo (PARC)
- Problema: sem leitor Python; `buff_count` (RVA `0x00C20980`) sem medição; buff do alvo/mob não tem fonte.
- Caminho: `[ent+0x840]+0x1CC/0x1D0` cabeça da lista, `+0x1D4` quantidade; nó `+8` chave, `+0xC` objeto; ushort `+0` = id do efeito. Efeitos ocultos (byte `[classe+0x9A5]!=0`) não entram, como no Lua.
- Evidência: listas iguais por dois caminhos num cliente; `2001` só no cliente montado; mob com 6 efeitos. Faixa `0x925227` do relato começa no meio de instrução; usar `0x925245`.
- Arquivo: `core/memory.py` (substitui `buff_count`), `core/lista_de_entidades.py`.
- Prova: Purple Crystal ativo/inativo, montar/desmontar, buff no alvo comparado ao `uiGetMyInfo("EffectList")`. Precisa mapa id para significado antes de decidir.
- Ghidra: sim, `0x9252xx` (ramos EffectList, Gold, MountId).

### 5. Detectar pergunta anti-robô e conta travada, só pausar e avisar (PARC)
- Problema: nenhum tratamento. Se o servidor oficial ligar `AutoAskFlag`/`LoginAskFlag`, a conta fica parada ou bloqueada sem aviso.
- Caminho: janelas `frmAntiRobotEx`, `frmAntiRobotAlertEx`, `frmLockUserEx`; `uiAntiRobotGetData`; eventos `EVENT_AntiRobotRefreshQuestion`, `EVENT_LockUser`. Constantes (inferidas pela ordem): comum MaxAskCount 3, AskInterval 30/60, AnswerTimeLimit 180, LockDuration 10; internacional Version 2, AskInterval 15/60, AnswerTimeLimit 300.
- Evidência: strings, fonte `anti_robot_client.cpp`, `anti_robot.lua` e `ui/frm_anti_robot_ex.lua` extraídos. `frm_anti_robot_ex` NÃO existe no exe (só no evp). Não há prova de que o servidor oficial ligue o recurso. docs do bot só catalogam `CGSAntiRobot*` e as 2 funções ui (já conhecido em parte).
- Arquivo: `blazesbot/bot/watchdog.py` + `docs/LUA-FUNCOES.md`.
- Prova: só quando a pergunta aparecer; antes, ler o estado de visibilidade da janela (item 1/6) e logar. Nunca responder sozinho. Decompilar `anti_robot.lua` (Lua compilado, `1b 77 70 73`) para ver os flags booleanos.
- Ghidra: sim, `0x6C4820`, `0x8F03A0`.

### 6. Visibilidade exata: bit0 de `+0x240` no widget e em todos os pais (CONF)
- Problema: o bot descartou bit0 como "pisca" (PONTEIROS int-26); usa relógio `+0x33C` (só Form) ou Lua com gate vivo.
- Caminho: `getVisible` = `0xBE3790`: `test [ecx+0x240],1`, sobe por `[ecx+0x1F8]` até a raiz. `getEnable` `0xBE3760` exige bit7. `0x4187` = visível+habilitado.
- Evidência: desmontagem conferida. O "pisca" antigo segue sem explicação medida (hipótese de pai ignorado é inferida).
- Arquivo: `core/janelas_da_ui.py`, `docs/PONTEIROS.md` int-26.
- Prova: amostrar o mesmo form várias vezes na abertura e no fechamento, lado a lado com `visivel_pelo_jogo`.
- Ghidra: não.

### 7. Tabela das caves a partir de `ectype.csv` (CONF)
- Problema: nível de entrada vem do WBOT, parcial. Abaixo do nível a porta não responde e o bot fica pedindo.
- Caminho: `local\common\table\ectype.csv`: SceneResID, ReqLev, BornPos, ExitPos, MaxChr. HH (cena 3) nv25 nasce (55,33) sai (-343,-289); BC (cena 8) nv45 (423,53)/(1395,-630); CWC (cena 18) nv65; cena 19 nv10; cenas 2 e 26 nv15; cena 15 exige `GetItemCount(4178)>=1`. São 27 linhas, não 28.
- Arquivo: novo leitor ao lado de `core/grade_andavel.py`; `conhecimento/`.
- Prova: conferir ReqLev contra caves já medidas (Snake nv15, Bamboo nv10) e contra `uiGetEctypeLevRange`.
- Ghidra: não. Valor baixo para as caves já usadas.

### 8. MoveRange/ViewRange/Courage por mob no `npc.dat` (PARC, depende de Ghidra)
- Problema: o raio de movimento do mob é medido pelo censo; a tabela do jogo tem o número.
- Caminho: campos em .rdata `0xE9117C..0xE911B4` (MoveRange `0xE91184`, ViewRange `0xE911A0`, ControlRange, Courage, EscapeDistance, FollowDistance, PatrolPath, IsBoss, IsActive). Valores por mob NÃO extraídos; `.dat` é tipo 1 (cru) sem nomes de campo.
- Arquivo: `core/censo_de_mobs.py`, `core/desvio_de_mobs.py`.
- Prova: decodificar 3 mobs e comparar com o raio medido pelo censo. Unidade desconhecida.
- Ghidra: sim, `0x568967` (carga do npc.dat), `0x569a4a`, `0x56cdcb`, `0x564A80`, `0x563270`, `0x542a70`.

### 9. Prazo de reset da instância: 5 min, não 1 min (PARC, só medição)
- Caminho: `ectype.csv` coluna "tempo ocioso" `Limit=5` em todas as linhas (unidade minutos é inferida). Doc já registra medição 2,4 a 5,8 min (REGRAS-DO-JOGO l.219), que cabe em 5.
- Arquivo: `blazesbot/bot/bc/` (reset de time), `docs/REGRAS-DO-JOGO.md`.
- Prova: time todo fora; voltar aos 65 s, 3 min, 5,5 min; ver se boss/mobs renascem. Não mudar espera sem medir.
- Ghidra: não (opcional `CGsDungeonClt` `0x00ECA1CC`).

### 10. Texto do diálogo de NPC pela memória (PARC)
- Problema: o bot só sabe que o diálogo abriu (`dialog_open`).
- Caminho: `edtdialogerTest` `+0x454/+0x458` lista de SLine (vtable `0xEB7700`); SItem (vtable `0xEB76B8`) string em `item+0x10`, size `+0x20`. Texto lido ao vivo com prefixo "A:" e quebrado em linhas.
- Aviso: o bot já lê RichText de `frmTaskEx.edtTest` (`core/janela_de_quest.py`, offsets `+0x2A4`, vtable `0xED77AC`, string em `item+0x18`). Offsets diferentes, conferir qual vale em cada EditBox. Item de link e nome do NPC (`lbdialogerNpcName`) não observados.
- Arquivo: `bot/rajada_de_npc.py`, `bot/dialogo_pela_memoria.py`.
- Ghidra: sim, `0xC1AA80`, layout de `SItem`, `0xBEEC90`.

### 11. Preencher assinaturas das fichas Lua com argumento "?" (PARC)
- Problema: 881 fichas em `docs/LUA-FUNCOES.md` sem tipo de argumento.
- Caminho: importar `dados/lua_lista.tsv` (coluna assinatura). Marcar como "não existe na 6403" as 24 reais (não 22): 13 `uiWar_*`, 5 `RidePairFriend`, `uiGetPetDataIdByCurrentSelect`, `uiShortcutActive`, `uiDragIn`, `uiDragNull`, `uiEditorAttrSetAttributeEx`, `uiRoot` (esta é cadeia nativa do FaustoBot, não função Lua).
- Risco: assinatura estática, RAW incompleto. Rotular "estática, não medida". Só documentação.
- Nota: o porquê do deslocamento de argumentos (lidos pelo topo da pilha, `0x676DC7`, `0x95EFC7`) vira frase em `docs/LUA-DO-CLIENTE.md`; a regra em si já existe (LUA_QUE_DERRUBA_A_CONEXAO).
- Ghidra: não.

### 12. Posição fixa de NPC por typeid (`npc.csv`) (PARC)
- Caminho: `main/<pasta>/npc.csv` e `<cena>/npc.csv` (typeid,posx,posy,dir), ex.: `main/chengdu/npc.csv` `4376,286,-529,12`. Hoje vem copiado do WBOT.
- Arquivo: `core/estacoes_do_mundo.py`, `core/lugares.py`.
- Prova: comparar com a posição lida em memória; NPC pode ser reposicionado por script Lua.
- Ghidra: não.

### 13. `uiNpcGetSpcNpcSurviveInfo`: lista de chefes especiais (PARC, hipótese)
- Caminho: impl `0x96EC30`, tabelas com ID, Name, Level, Status, Desc, Detail, Type. Sem ficha nem uso no bot. Significado de Status é inferido; `uiNpcRequestRefreshSpcNpc` pede ao servidor (AGE).
- Prova: sonda `despejo` em conta de teste, com freio. Só então migrar decisão por imagem.
- Arquivo: `bot/bc`, `docs/LUA-FUNCOES.md`. Ghidra: sim, `0x96EC30`.

### 14. Tela ativa (login, seleção, mundo) pelas camadas de UI (PARC, hipótese)
- Caminho: bit0 efetivo de `layLogin`, `laySelectChar`, `layCreateChar*`, `layWorld` pelo gerenciador (item 1/6). Só `layWorld` e `$laySystem` foram vistos, no mundo. Nunca medido na tela de login.
- Arquivo: `bot/login_states.py`. Prova: live-login-test. Reforço da imagem, não substituto.
- Ghidra: não.

### 15. Diagnóstico de client.exe zumbi no relatório da IA (CONF)
- Problema: 4 client.exe com 0 threads (PIDs 4520, 33484, 41128, 49768), ~1,2 GB cada, seguram ~4,8 GB. O watchdog os ignora de propósito; ninguém vê o gasto. Dono do handle: `WattSeal-windows.exe` (PID 44416, acesso 0x1000), via DuplicateHandle (exige elevação; não refeito pelo verificador).
- Arquivo: `blazesbot/tools/relatorio_ia.py` (sem referência a client/zumbi hoje). Só leitura; nunca fechar processo.
- Prova: listar os 4 e a memória. Nomear o dono só sob demanda.
- Ghidra: não.

Fora do top 15 (valor menor, mantidos como notas): lag por contadores `+0x168/+0x16C/+0x180/+0xFC` (ruidoso, RTT só a cada ~30 s); fila de envio `+0x124` (quase sempre 0); morte por `+0xE30` (hp<=0 já decide, `0x4457C0` mede cadáver vencido, não morte); estado de ação CAction (sentado/andando já em uso; canalização da SS é inferida); tipo de NPC `+0xEF6`/TableId `+0xF2C` (inferido); recarga de item por Lua; `uiRollItem_RollItem` (já documentado); NPCs por TableId; experimento de FPS com EffectLevel/PostEffect/distâncias (hipótese, config.ini compartilhado, risco com `core/resolucao.py`); viagem de ônibus (`cev_misc_takebus_by_station` sem função Lua; pode exigir pacote, fora das regras); `npc.dat` HP/nível (bot já lê HP direto; só alarme); `reborn_<cena>.csv` (retângulos da cena inteira, só valida spot).

### Descartado (REFUT)
- "Restringir receitas ao Lua 5.0": já documentado (`LUA-DO-CLIENTE.md` l.3/14/325) e travado por `tools/lint_lua.py`.
- "Velocidade por montaria (`ride.csv`)": arquivo do bot apontado não existe, unidade e ponteiro do modelo não provados.
- "Saddle só com 20%, encurtar espera": `ESPERA_PELO_JACKSTRAW` já sai quando a caixa aparece, e a BC nem aceita Saddle; encurtar arrisca clicar o Ok comum e perder Exp.

## 2. Para os docs do bot

### 2.1 `docs/REGRAS-DO-JOGO.md` (cada linha com evidência; marcar INFERIDO quando for o caso)
- Anti-robô existe no jogo: perguntas periódicas com prazo e bloqueio de conta (`anti_robot.lua`, `frm_anti_robot_ex.lua`). Se o servidor oficial usa, NÃO sabido. Constantes pela ordem: AskInterval 15/60 a 30/60, AnswerTimeLimit 180 a 300 s, MaxAskCount 3. INFERIDO.
- Tempo ocioso de instância: `ectype.csv` `Limit=5` nas 27 caves (provável minutos). Bate com a medição 2,4 a 5,8 min. INFERIDO.
- Capacidade: MaxChr 5 nas caves. Entrada: HH nv25, BC nv45, CWC nv65, cena 19 nv10, cenas 2 e 26 nv15; cena 15 exige item 4178. Fonte: `ectype.csv`.
- Saddle (Born of Fire, skill 711): 20% de chance de reviver, recarga de 5 min, não vale com nome vermelho, montaria +10. Purple Crystal (318): chance `MWLev*0.5%`. Break Soul (714): -2000 defesa física, -500 atributos, dura 60 s. Fonte: `skill_desc.csv` (texto de descrição; taxa real pode diferir em `effect.csv`).
- Perda ao morrer (`dead_punish.csv`, exp;nimbus;dinheiro): skill 1;1;0, automático 2;2;0, PK branco 0, amarelo 4;4;10, vermelho 10;10;20, assassinato 0,5;0,5;0. Unidade percentual INFERIDA.
- Ódio: curar/suporte soma `AddUltraHate`; taunt via `AddHate` (5.000.000/500.000). Confirma por mecanismo a regra da Fada fraca puxando mob. O servidor aplica; no cliente é no-op (INFERIDO).
- Revive Protection (2072) 20 s e some ao atacar; Revive Weak 10/30 s; Revive Punishment 10 s. Qual deles o jogo aplica ao reviver NÃO confirmado.
- Instância global: MaxEctypeNum 200, UserCreateEctypeNum 10, MaxEctypeExistTime 720; bônus de time TeamExp 1,05/1,1/1,15/1,2 (2 a 5 membros, mapeamento por ordem). INFERIDO.
- Pesca: 15 s por lance, 99/dia (`fishing.lua`). Assassinato: nível 10 aplica, 20 recebe, 3 por dia. INFERIDO.
- O cliente exige `game.exe` (`Please run [game.exe]`); argumentos `console` e `-showversion` existem.
- Servidor oficial: sem anti-trapaça visível no exe além de `netmsg.dll` carregado da memória (módulo "Pb", só pelos nomes).

### 2.2 `docs/PONTEIROS.md` (RVA = VA no 6403, sem ASLR; todos a medir ao vivo antes de usar)
| id | endereço | significado | estado |
|---|---|---|---|
| ui-mgr | `0x12CE2E0` | gerenciador de UI; `+0x7C` lista de camadas; `+0x60` = `0x12CE340` (corrigir rótulo "rebase") | observado, 1 cliente |
| ui-w-filhos | widget `+0x1F4` | contêiner; lista de filhos em `cont+0x14` | observado |
| ui-w-pai | widget `+0x1F8` | pai | observado |
| ui-w-nome | widget `+0x20C` (size `+0x21C`, cap `+0x220`) | std::string do nome | observado |
| ui-w-flags | widget `+0x240` | bit0 visível, bit7 habilitado; `0x4187` = visível+habilitado; getVisible exige bit0 em todos os pais | observado (reabre int-26) |
| ui-foco | `0x12CE3D8` foco; `0x12CE3DC` captura; `0x12CE3E0` hover; `0x12CE3E4` arrasto; `0x12CE3E8` teclado | globais de estado da UI (`0x12CE3E0` é hover, hoje "reprovada") | observado |
| ui-richtext | edit `+0x454/+0x458` | lista de SLine (vtable `0xEB7700`); SItem vtable `0xEB76B8`, string `+0x10` | observado, offsets divergem de `janela_de_quest` |
| net-gc | `[0x1144BE8]` -> `+4` -> `+0x20` | EV_NetClientTcp (vtable `0xF2361C`) | observado; cadeia inferida em 1 ponto |
| net-estado | obj `+0xF4` | 3 ok, 4 desconectado | observado |
| net-motivo | obj `+0x15C` | motivo da queda 3 timeout, 4 recv, 6 seq, 7 datasize, 8 read | observado |
| net-stats | obj `+0x168/+0x16C` pacotes, `+0x178/+0x17C` bytes, `+0x180` RTT (~30 s), `+0xFC` último recv, `+0x124` fila de envio, `+0x154` teto | estatísticas | observado, uso incerto |
| skill-container | `[ent+0x840]` | CSkillContainer (vtable `0xE957DC`); `+0x154` mapa de skills (`+0x15C` cabeça, `+0x160` qtd); skill: `+0x10` flag, `+0x12` id, `+0x18` fim (timeGetTime); `+0x23C` fim global, `+0x240` duração | observado |
| efeitos | `[ent+0x840]+0x1CC/+0x1D0` cabeça, `+0x1D4` qtd | lista de efeitos; id ushort `+0` do objeto; filtro `[classe+0x9A5]` | observado (substitui jog-33/34 sem medição) |
| morto | ent `+0xE30` byte, `+0xE34/+0xE38` segundos Unix (prazo do cadáver), relógio global `0x117B2C8` | estado de morte | observado, jogador morto não visto |
| acao | `[jog+0x8C0]` -> `+8` -> byte `+8`: Practice 1, Sit 2, PlayPose 3, PrePose 4, Clear 6, MoveTo 7, SetPos 8, Melee 9, Range 0xA, BeatenDown 0xB, Throw 0xC, Born 0xD, BusMoveTo 0xE, Passive 0x10, Fishing 0x11 | tipos de CAction | observado em parte |
| npc-tipo | NPC `+0xEF6` (2 mob, 3 pet/fada), `+0xF9C`/`+0x107A` = 1 em pet, `[NPC+0xF2C]` -> linha de tabela | tipo e TableId | INFERIDO |
| frame-loop | `0xB28160`; contador `0x12BFEA0`; relógio `timeGetTime` stub `0x9F26F0`; Sleep stub `0x9F2870` | laço de quadro (Sleep(1) pós-quadro em 7 de 8 voltas) | observado |
| tick-prof | `0x74E9E0`; contadores `0x11444E8/EC/F0/F4`, `0x114434C`, `0x1144348` | profilador "client tick time" | semântica não desmontada |
| tabelas-dat | carga `0x564A80`, `0x563270`; globais `[0x105ee00]`, `[0x105ee04]` | tabelas item/skill/npc/task/effect | qual é qual NÃO conferido |
| expr | contexto `0x61B060`, modo `ctx+0xD8`, ator `ctx+0xDC`; ActorDPS `0x61D870`, Distance `0x61E710`, AddHate `0x623280` | avaliador CExpr | observado |
| sendghttp | `0x74C170` | escreve msg `0x40A`; id extra `[0x1144354]` a cada 30 envios (não 18) | observado |

Para `docs/LUA-DO-CLIENTE.md`: o cliente roda Lua 5.0, bibliotecas base/math/string/table/io/os/coroutine, mais `require`/`include`, sem `debug` (já documentado).

## 3. Lacunas e próximos passos da RE

Prioridade de prova ao vivo (somente leitura):
1. Medir a árvore de UI e o bit0 em 3+ clientes, incluindo um em login/seleção de char (itens 1, 6, 14).
2. Ler `EV_NetClientTcp` em cliente logado e em cliente derrubado de propósito (item 2).
3. Skill pronta contra `uiSkill_GetMySkillMaskValue` com `timeGetTime` (item 3).
4. Buffs por memória contra `EffectList`, incluindo o alvo (item 4).

Lacunas da RE:
- Layout de `item.dat`, `skill.dat`, `effect.dat`, `task.dat`, `npc.dat`, `npc_rebirth.dat`, `model.dat`, `path.dat` (entradas tipo 1, cruas; `grade_andavel._abrir` falha com "incorrect header check"). Preço, recarga, alcance e MoveRange dependem disso.
- 3 CSV falham no zlib (`map_region.csv`, `scz001/scz001a/npc.csv`, `spve001/spve001/npc.csv`); `ucfile.evp` não aberto; chaves `$L:...$` sem tabela de tradução.
- Se o servidor oficial usa anti-robô; valores dos flags de `anti_robot.lua`.
- Origem do `netmsg.dll` (`LoadPbDllFromMemory`).
- Ids de fio de cada `cev_/sev_` (catálogo de 708 usa a ordem do CRT) e o algoritmo de compressão (`0xA844F0`).
- Semântica do profilador de tick e do efeito de EffectLevel/PostEffect/DynamicModelDistance no FPS.
- Duração real do `Sleep(1)` dentro do cliente (hipótese "relógio grosso" de `fps-do-cliente.md` segue sem confirmação; o cliente não importa `timeBeginPeriod`).
- Origem dos +170 a +260 MB privados do cliente de 45 h; EvObject/EvArchive em alta; `CChatItem_Item/UserName` sem teto (~33/h, custo desprezível).
- Função Lua que dispara `cev_misc_takebus_by_station` (não achada).
- Itens não verificados pelo verificador: métodos de widget (`BF08D0..BF0F50`), lista de `.lua` carregados, formato `.dat`, contagem de tipos do evp, hierarquia por RTTI, tipos de CAction, +0xEF6/+0xF2C.
- Detalhes a corrigir nos relatórios: 13 DLLs importadas (não 14); 24 fichas Lua ausentes (não 22); 27 caves (não 28); `sendGhttp` a cada 30 envios (não 18); build string em `0xEAB02AC`.

### Lista consolidada de pedir_ghidra (sem duplicatas)
Rede: `0xB12510`, `0xB128B0`, `0xB11910`, `0xB11AA0`, `0xB0B5B0`, `0xA844F0`, `0xA84500`, `0xB0FD10`, `0xA06E60`, `0xA0787B`, `0x75CDF0`, `0x74DB60`, `0xB12CE0`, `0xB10B70`, `0x7B0CF0`.
Inventário: `0x74E9E0` (função inteira), `0x7BE4E0`, `0x7BDE40`, `0x77A170`, `0x758780`, `0xD72A5A`, `0x8F3C51`, `0x6C4820`, `0x8F03A0`.
Lua: `0x96EC30`, `0x9B4990`, `0x9B4510`, `0x956A90`, `0x955540`, `0x9B4DE0`, `0x94B3D0`, `0x94C8F0`, `0x97F810`, `0x9E44EF`.
Tabelas: `0x568F80..0x5690D0`, `0x568CF5`, `0x568967`, `0x568B11`, `0x54B147`, `0x568F0E`, `0x569A4A`, `0x56CDCB`, `0x564A80`, `0x563270`, `0x542A70`, `0x4084A0`, `0x40B810`.
Mundo: `0x9BA190`, `0x5D89B0`, `0x5D48C0`, `0x5D3480`, `0x44B3A0`, `0x4457E0`, `0x4457C0`, `0x9252xx` (EffectList, Gold, MountId).
UI: `0xC59370` (EvUiMessageBox, vtable `0xF30394`), `0xC1AA80`, layout de `SItem` (`0xEB76B8`), `0xBDDC90`, `0xBD3850`, `0xBD0060`, `0xBF6F50` e `0x12CE330`, `0xBEEC90`.
Regras: loaders `CGameResTableSkill`/`Npc`/`Effect` (achar por `rtti.tsv`), `CAIMonster` (`0xEA19DC`), `CFsm` (`0xEA12DC`), `0x61E490` (`CExpr_UserPkState`), `0x629CB0` (`CanBeMurderedEx`), `0x60B290`, `EvExprManager::ExprAnalyser` (`0xF141C0`), `CGsDungeonClt` (`0xECA1CC`), `CGsMurderClt` (`0xEC9D9C`).
Motor: `0xA00E90`, `0x9F6AA0` e `vtable[+0x50]`, `0x680830..0x680A30`, ctor/dtor de `EvArchive` (`0xF157BC`) e `CChatItem_Item` (`0xF87CC8`).
