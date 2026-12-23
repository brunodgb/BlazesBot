# Frente funcoes: mapa de funcoes do client.exe ver.6403 (21/12/2026)

Somente leitura, estatico. Marcas: OBSERVADO (lido no codigo/dado), INFERIDO (deduzido), DESCONHECIDO.
Entregaveis: `dados/funcoes/mapa.tsv` (todas as funcoes), `dados/funcoes/indice_subsistemas.md`,
`dados/funcoes/pontos_de_entrada.tsv`, `dados/funcoes/lote_ghidra.tsv` + `dados/funcoes/resumos.md`
(lote decompilado), `dados/c/*.c` (decompilacoes novas). Scripts: `scripts/funcoes_*.py`.

## 1. Em uma tela

- **66.725 funcoes** (o `funcoes.tsv` tem 66.726 linhas contando o cabecalho). Todas estao em `mapa.tsv` com subsistema, classe, nome proposto, confianca e evidencia.
- **Subsistema atribuido a todas**; 5.780 (8,7%) ficaram `desconhecido` por falta de evidencia, e nao foram forcadas.
- **Nome proposto (diferente de `sub_<VA>`) em 32.237 funcoes**; 16.644 trazem classe. Confianca: alta 11.861, media 9.845, baixa 45.019 (a maior parte da baixa e propagacao por vizinhanca/chamada).
- **Funclets de excecao** (`Unwind@`, `Catch_All@`, 20.126 deles, 30% da lista do Ghidra) foram ligados a funcao dona: 16.819 com dono provado pelo codigo (secao 3). Eles nao sao codigo de jogo; contar so as 46.599 restantes para qualquer estatistica de "funcoes de verdade".
- **Validacao honesta da propagacao** (secao 4): 89,0% das funcoes escondidas e re-rotuladas voltam ao subsistema certo. Isso vale para a faixa `baixa`; e otimista (os vizinhos de uma classe conhecida costumam ser da mesma classe).
- **Lote decompilado:** 379 funcoes relevantes ao bot (combate, alvo/objetos, movimento, bolsa/venda, grupo, login, rede). `dados/c/` foi de 473 para 1.202 arquivos; so as 379 do lote final foram resumidas (`resumos.md`).

## 2. Como o mapa foi montado (reproduzivel)

Ordem: `funcoes_extrair.py` (9 s) -> `funcoes_mapa.py` (20 s) -> `funcoes_entradas.py` -> Ghidra `scripts\ghidra.bat ler <VAs de dados\funcoes\lote_novos.txt>` -> `funcoes_resumo.py` -> `funcoes_indice.py`. Os intermediarios `feat.pkl`/`lab.pkl` e os logs foram apagados no fim; `funcoes_extrair.py` os regenera.

1. **Extracao** (capstone, todo o `.text`): por funcao, chamadas diretas e saltos-cauda (call/jmp rel32), imports (IAT), strings, vtables e globais de `.data` referenciados. O Ghidra so exporta a *contagem* de chamadores/chamados; o grafo de chamadas foi refeito aqui.
2. **Sementes de evidencia** (cada uma com sua confianca):

| fonte de nome/subsistema | funcoes | conf. | exemplo |
|---|---|---|---|
| slot de vtable RTTI (`Classe::vfN`; slot 0 = destrutor provavel) | 6.016 | alta | `CEffectClass::vf3` |
| funcao que grava/usa a vtable (ctor/dtor) | 3.448 | alta | `CTrafficManager_Clt::ctor_ou_dtor?` |
| nome que o Ghidra reconheceu (CRT/STL) | 783 | alta | `_malloc`, `write_char` |
| `assert` com caminho do `.cpp` na string (213 caminhos `game_ss\...`, `engine\...`) | 417 | alta | `game_ai::fn_00430B10` |
| prefixo de log `[Classe::Metodo]` na string (a funcao diz o proprio nome) | 548 | alta | `CSkillContainer::UseSkill_PreTime` |
| implementacao da API Lua `ui*` (1.045 nomes) e metodos de widget | 484 (+196) | alta | `lua::uiSkill_GetMyTrumpSkillMaskValue` |
| handler de opcode de rede (`rede3_opcodes`, `rede2_cmds`) | 36 | alta | `net::cmd_sys_close_reason` |
| funcao que cita um evento C2S/S2C (`rede2_event_refs`) | 143 (+5 genericas) | media | `ev::c2s_cev_use_a_item` |
| strings fortes (texto de Lua VM, zlib, `EvUi*`, `ui*`, `.csv`) e imports | ~2.000 | media | strings de `lstrlib` |
| strings de dominio (skill, item, guild...) | muitas | baixa | |
| padrao de funcao minuscula (getter/setter/thunk/`ret0`) | milhares | alta no nome, subsistema herdado | `get_0x20`, `thunk_timeGetTime` |

3. **Propagacao** (ate 6 rodadas, sempre confianca `baixa`): uma funcao sem evidencia herda o subsistema dos que ela chama, dos que a chamam e dos vizinhos de endereco (o linker poe a mesma unidade de compilacao lado a lado). Regras que evitam deriva: chamadores de camada fina (Lua, widgets, expressoes, tabelas) nao rotulam o que chamam; helpers chamados por 5 ou mais subsistemas viram `utilitario_comum` (123 funcoes); `crt_stl` e `desconhecido` nao votam.
4. **Funclets de excecao** ficam com o subsistema do dono, e os destrutores que eles chamam entram como pista do dono.

## 3. Achado de metodo: dono dos funclets de excecao (OBSERVADO)

O dono empurra o endereco de um *stub* (`mov eax,FuncInfo; jmp __CxxFrameHandler3`, 7.846 stubs, achados por varredura de `B8 imm32 E9`). O `FuncInfo` (magico `0x1993052x`) aponta a tabela de unwind e a de try; cada acao e um funclet. Resultado: 16.819 funclets ligados ao dono. INFERIDO: o resto (~3.300) sao funclets de funcoes que usam SEH sem esse padrao. Para o bot e indiferente; serve a quem for ler o codigo (um `Unwind@` nunca e logica).

## 4. Validacao

`VALID=1 py -3 scripts/funcoes_mapa.py`: esconde 1/8 das sementes de alta confianca (1.151 funcoes, fora `crt_stl`), roda a propagacao e confere. Resultado: 1.123 re-rotuladas (97,6%), 999 certas = **89,0% das rotuladas, 86,8% do total**. Limites (INFERIDO): as escondidas tem vizinhos da mesma classe; em regioes sem nenhuma semente (ex.: bibliotecas de terceiros) a taxa e pior. Por isso a propagacao nunca passa de `baixa` e nenhum numero deste relatorio trata `baixa` como fato.

Erros reais achados e corrigidos no caminho (ficam como aviso para quem ler o TSV):
- O codigo de Lua VM (`0xBB0000`-`0xBD0000`: `loop in settable`, `too many captures`...) e da biblioteca de widgets `EvUi*` cairam em movimento/bolsa por regex de palavra solta; agora tem regra propria.
- `CBufferT` (regex de template) casava `Buff` e virava combate; corrigido.
- Rotina que cita varios eventos (ex.: `0x758DF0`, que cita `user_move_to`, `user_tt` e `0x10645E0`) **nao** e a funcao do evento; ela e o envio generico com cifra (secao 6). O mapa nomeia essas 5 como `ev_generico_*` em confianca baixa.
- Ainda ha ruido: o lote tem poucos itens de confianca media por string fraca que nao sao do subsistema (ex.: `00D86052`, `00D9272E`/`00D927AF`, textos de parser e de D3D marcados como login). Conferir o codigo antes de usar o nome.

## 5. Subsistemas (numeros de `dados/funcoes/estatistica.txt`)

Totais incluem funclets de excecao. Descricao e pontos de entrada de cada um: `dados/funcoes/indice_subsistemas.md`.

| subsistema | funcoes | alta | media | baixa | leitura |
|---|---|---|---|---|---|
| crt_stl | 11.345 | 2.307 | 962 | 8.076 | CRT, STL, undecorator; quase todo funclet sem dono |
| ui_widgets | 5.914 | 1.299 | 2.289 | 2.326 | `EvUi*`, camadas `UiLayer*`, `CUi*` |
| desconhecido | 5.780 | 0 | 0 | 5.780 | sem evidencia |
| social | ~5.500 | 566 | 439 | ~4.500 | time, guilda, chat, escola, lineup (inflado por propagacao; ver nota) |
| motor_base | ~4.900 | 719 | 1.130 | ~3.000 | `ev_base`: processos, timers, log, smart ptr |
| render_gfx | ~4.400 | 801 | 332 | ~3.200 | D3D8, efeitos, materiais, cena BLS |
| arquivo_pacote | ~4.300 | 378 | 99 | ~3.800 | PackFile, EvFile, buffers |
| lua_script | ~3.400 | 657 | 1.591 | ~1.150 | VM Lua, `EvLuaScript`, API `ui*` |
| item_bolsa | ~2.100 | 144 | 196 | ~1.770 | `CItem*`, bolsa, equipamento |
| comercio | ~2.000 | 362 | 423 | ~1.240 | leilao, barraca, loja de NPC, banco, troca |
| objetos_criatura | ~1.900 | 318 | 110 | ~1.480 | `CGameCreature/User/Npc`, `CPresent*` |
| combate_skill | ~1.800 | 255 | 271 | ~1.280 | `CSkillContainer`, `SReleaseParam`, missil, efeito |
| npc_ia | ~1.700 | 459 | 70 | ~1.200 | IA, acoes, pets |
| login_stage | ~1.300 | 438 | 131 | ~730 | `CGameStage*`, `UiLayerLogin/SelectCharacter/CreateCharacter` |
| rede | ~700 | 136 | 87 | ~490 | `EV_NetClient*`, handlers de opcode |
| movimento_nav | ~550 | 89 | 14 | ~450 | `CAutoWalk`, `CMoveToAction`, `CTrafficManager` |
| demais | ver estatistica.txt | | | | tabelas_dados, expressoes, dungeon, quest, mundo_cena, cripto, matematica, input, audio, antirobo, ui_telas, memoria, depuracao |

Nota: `social` e `ui_widgets` incham porque suas classes tem muitos listeners (`CConcreteListener`) e a propagacao os puxa; nao use esses totais como tamanho do sistema.

## 6. Funcoes lidas a mao (decompilado conferido por mim)

Todas em `dados/c/<VA>.c`. O restante do lote (379) tem so o resumo gerado por regra em `resumos.md`; **esse resumo nao e leitura humana**.

- **`0x758DF0`** (404 B) e **`0x74DBA0`/`0x74D040`**: envio generico de evento de aplicacao. Se o objeto-evento e `0x10645E0`, `0x105D128` (`user_move_to`) ou `0x105D3B0` (`user_tt`), registra a amostra (`8FA5D0(pkt,0x408,ev,1)`) e dispara o evento em `0xEAEC88`; depois cifra o payload a partir do byte 2 em blocos de 8 com TEA de 32 rodadas (chave fixa no codigo: `E2359984`, `2C49DDB6`, `F8285B1F`, `9E3A5D8D`; **nao** e a chave do `data.evp`). OBSERVADO; CONFIRMA `rede2.md` secao 2.4 e acrescenta `758DF0` ao grupo. UTILIDADE PARA O BOT: confirma que movimento e `user_tt` passam por um rastro (INFERIDO anti-cheat); qualquer envio direto de pacote (fora de cogitacao hoje) nao pode pular esse caminho.
- **`0x75D250` (e copias `766C00`, `76E380`, `777DC0`)** `sys_close_reason`: le um u32 (motivo) por `9FA230`; se ok, chama o singleton `9F6AA0` (vtable+0x5C) e grava o motivo com `A00E90(&0x1143AC0, 0x73, motivo)`. OBSERVADO. UTILIDADE PARA O BOT: `0x1143AC0` e onde cai o motivo de fechamento enviado pelo servidor; candidato a leitor de "por que caiu" (complementa o estado `EV_NetClientTcp` da SINTESE). Falta provar ao vivo.
- **`0x76E320`** `s2c_enter_game`: le campo (`A08790`), chama `74F120("gs_game")`, e grava `A00E90(&0x1143FD0, 0x70, valor)`. OBSERVADO: troca de estagio para `gs_game` acontece aqui. UTILIDADE PARA O BOT: ponto exato para saber que o login terminou (reserva do watchdog).
- **`0x7771E0`** `CGameStageSelectChar2::SelectChar(this, indice)`: `[this+0x438]` guarda o indice do personagem escolhido; aceita `-1..2` (`indice+1 <= 3`), senao loga `nRoleIndex [=%d] error!`. OBSERVADO. UTILIDADE PARA O BOT: confirma 3 slots (Left/Center/Right) e que a posicao e um indice `0..2` em `[stage+0x438]`; permite ler qual char o cliente escolheu sem imagem.
- **`0x802060`** (2.915 B, `cev_use_a_skill`): monta uma acao de liberar skill. Valida estado de `[this+0x130]==1` e `[usuario+0x6A4]` (-3 sai, -2/-1/0/6/7 caminhos distintos), cria `CObjectAction` tipo 9 (`42EFD0`), preenche o alvo conforme `[skill+0x20C]` (0 = si mesmo, 1/3 = criatura, 2 = lista de alvos) com x/y em `[criatura+0x810]`/`[+0x814]`, e despacha pelo evento `0x10645E0`. Le `[[jogador+0x840]+0x234]` (campo do `CSkillContainer`, INFERIDO: skill corrente). INFERIDO em parte (nao li as 2.915 B inteiras). UTILIDADE PARA O BOT: confirma `+0x840` = `CSkillContainer` e que x/y de criatura estao em `+0x810/+0x814`; o `+0x6A4` do usuario e um estado de "modo de uso" ainda DESCONHECIDO.
- **`0x5D8170` `CSkillContainer::UseSkill_PreTime`** e **`0x5D8590` `..._LoadingTime`**: gemeas (233/235 linhas); avaliam a expressao do skill (`Expr Error! (Skill = %s)`) e usam `[this+0x864]`, `[+0x1A8]` (PreTime) / `[+0x1AC]` (LoadingTime). OBSERVADO (so o cabecalho e as strings); confirma, pelo nome das funcoes, a separacao tempo de preparo x tempo de carga.
- **`0x85ADA0` `CAutoWalk::Tick`**: maquina de estados em `[this+0x14]` (0, 1 = andando ate a estacao `[this+0x3C]`, 2 = sem acao; qualquer outro valor loga `false`). So olha distancia ate a estacao mais proxima. OBSERVADO. UTILIDADE PARA O BOT: `CAutoWalk` e o sistema de **onibus/estacao de transporte (`CNpcBusStation`, `TrafficAutoWalk`)**, nao a navegacao livre; nao serve de substituto do Navigator.

## 7. Pontos de entrada por area do bot (todos `alta` ou `media`; lista completa por subsistema em `indice_subsistemas.md`)

Todos os VAs abaixo vem de `mapa.tsv`. Nome entre crases = proposta, nao nome original (exceto prefixo de log, que e o proprio texto do jogo).

**Combate/skill.** `0x5D8170` `CSkillContainer::UseSkill_PreTime`; `0x5D8590` `UseSkill_LoadingTime`; `0x5E5A40` (cria `CReleaseAction::Init`, chama as duas anteriores); `0x802060`/`0x801BD0`/`0x801DE0` `ev::c2s_cev_use_a_skill`; `0x7F9710` `ev::c2s_cev_skill_pick_auto_pick` (2.754 B); `0x7F8890` `cev_stop_use_a_skill`; `0x780730` `user_accept_revive`; classes ricas: `SReleaseParam` (96 metodos), `CSkillContainer` (60), `CSkillClass` (51), `CEffectClass` (27), `CRangeAction`, `CMeleeAction`. UTILIDADE PARA O BOT: `UseSkill_*` sao os lugares onde nasce o gate de "skill pronta"; a SINTESE ja pede `0x9BA190/0x5D89B0/0x5D48C0`, e `0x5D8170`/`0x5D8590` devem entrar no pedido ao Ghidra para provar a recarga (`CDTime` x `f_0040`).

**Alvo/objetos.** classes `CGameCreature`, `CGameUser`, `CGameNpc`, `CPresent*`; acoes `CObjectAction::Set` (`0x42EFD0`, tipo de acao em `[acao+0x50]`), `game_ai::*` (`0x430B10`, `0x432DE0`, valida `eAiCmd`). UTILIDADE PARA O BOT: o alvo vive em acoes/IA; a leitura de HP/id do alvo continua a do `TargetHybrid`.

**Movimento.** `CMoveToAction::_CheckSpeed` (`0x829360`), `CBusMoveToAction::_CheckSpeed` (`0x824140`), `CAutoWalk::{Event_UserAutoWalk 0x85A200, _FindNearestStation 0x853E40, QueryNeiborPositions 0x8586E0, _GetScenePath 0x859D70, EvaluateStepCost 0x854180, _GetAutoWalkPrice 0x8546F0}`, `CTrafficManager_Clt` (vtable `0xEB00B0`), `ev::c2s_cev_lineup_team_move_to` (`0x9D92C0`). UTILIDADE PARA O BOT: `_CheckSpeed` confere a velocidade do movimento (INFERIDO: checagem anti-cheat de deslocamento); relevante para qualquer teste de velocidade/montaria.

**Bolsa e venda.** `ev::c2s_cev_use_a_item` (`0x7DDD30`, 1.154 B), `cev_equip_a_item` (`0x7DDB20`), `cev_stop_use_a_item` (`0x7DB640`), `c2s_sale_items` (`0x8A08D0`), `c2s_buy_items` (`0x8A0CE0`), `buy_items_from_point_shop` (`0x8A4FE0`), troca (`0x8AABB0`, `0x8AB020`...), barraca (`0x8FFB90` comprar, `0x8FFB00` ver), `LootBody_One` (`0x894240`/`0x8943F0`), `smallpet_autoloot` (`0x890010`). INFERIDO: estas citam o evento, podem ser emissor ou despachante; UTILIDADE PARA O BOT: se um dia o bot vender por comando (memoria/comando primeiro), `0x8A08D0` e o ponto de partida; precisa prova ao vivo, e o fluxo atual por Lua `ui*` continua a reserva.

**Grupo/time.** `ev::c2s_cev_guild_invite` (`0x8D43F0`), `cev_dungeon_team_create` (`0x90EEF0`), `cev_dungeon_create_room` (`0x903ED0`), `cev_ectype_create_room` (`0x9EE9E0`); handlers `c2s_team_*`/`s2c_*team*` estao nos nomes de pacote (`nomes_de_pacotes_e_eventos.tsv`).

**Login/personagem.** `CGameStageSelectChar2::SelectChar` (`0x7771E0`), `Event_ReceiveRoleInfoList` (`0x777590`), `CGameStageStart` (`0x779400`), `UiLayerLogin::Event_LoginFail` (`0x7A2590`), `UiLayerLogin::vf12` (`0x7A2AC0`, 3.510 B), `ui_layer_login` (`0x7A13A0`, `0x7A1880`), `CGameStageGame` (`0x7682B0`); rede: `s2c_enter_game` (`0x76E320`), `a2c_select_world_ret` (`0x7708A0`, 758 B), `a2c_login_pin_ret` (`0x770750`), `s2c_create_char_ret` (`0x75D1E0`), `s2c_waiting` (`0x76E260`). UTILIDADE PARA O BOT: `Event_LoginFail` e `a2c_*` sao o lado do cliente das falhas de login; DESCONHECIDO ainda o que cada codigo de falha significa (o relogin atual confia em imagem).

**Rede/queda.** `EV_NetClientTcp::vf12` (`0xB107C0`, 317 B), `OnDisconnect` (`0x74ECB0`), `sys_close_reason` (`0x75D250` e copias), ver SINTESE item 2 (estado `+0xF4`, motivo `+0x15C`). Nomes `net::cmd_*` cobrem 36 handlers; `0x74D310` (67 B) ficou sem rotulo por falta de evidencia propria.

## 8. Lote decompilado (379 funcoes)

Selecao: subsistemas do bot, so `alta`/`media`, tamanho 60-4.500 B, fora ctor/dtor/getters/STL, pontuacao por (subsistemas externos que chamam, numero de chamadores, evidencia, palavras como move/skill/buy/login). Cotas: combate 55, objetos 45, bolsa 45, rede 39, movimento 35, comercio 35, login 35, social 30, npc/IA 25, mundo 15, quest 10, dungeon 10. Lista e score em `lote_ghidra.tsv`; resumo de 2 linhas cada em `resumos.md` (linha 1 = identidade e evidencia, linha 2 = forma: assinatura, linhas, chamados nomeados, campos `[obj+0xNN]` mais usados, globais). Decompilacao: 378 de 379 ok; 1 ausente em `dados/c` (ver `resumos.md`).

Os 1.202 arquivos de `dados/c` incluem cerca de 350 decompiladas do primeiro lote (antes de eu corrigir as regras de Lua VM e `EvUi`), que contem ruido de biblioteca e nao foram resumidas.

## 9. Limites e pendencias

- DESCONHECIDO: o nome real da imensa maioria das 45.019 funcoes `baixa`; sao so "provavelmente do subsistema X" (89% de acerto medido na secao 4).
- `social`, `ui_widgets`, `crt_stl` e `desconhecido` absorvem funclets e helpers; nao tire conclusao de tamanho.
- Cada nome `ev::*` e INFERIDO (a funcao cita o objeto do evento; pode enviar ou receber).
- O slot 0 de vtable aparece como `vf0_dtor?` (INFERIDO; padrao MSVC de destrutor deletor).
- O Ghidra nao decompilou funcoes menores que 60 B nem as `baixa` (de proposito); `scripts\ghidra.bat ler <VA>` serve para qualquer uma sob demanda.
- Proximos passos naturais: (1) ler a mao `0x5E5A40`, `0x5D89B0`, `0x9BA190` para a prova de recarga; (2) provar ao vivo `0x1143AC0` (motivo de queda) e `[stage+0x438]` (indice do personagem); (3) ler `0x8A08D0` e `0x8A0CE0` inteiras (venda/compra por comando).
