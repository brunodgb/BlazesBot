# Frente REDE/PROTOCOLO, parte 2 — client.exe ver.6403 (21/12/2026)

Método: Ghidra (funções em `dados/c/<VA>.c`), desmontagem (capstone), emulação do código real (Unicorn, Python 3.10 +
`ferramentas/pylib`) e varredura estática do `.text`. **Nenhuma leitura ao vivo**: o processo não está elevado
(`OpenProcess` erro 5 em todos os `client.exe`). Nada foi escrito no jogo.
Rótulos: **OBSERVADO** = visto no decompilado/desmontagem/emulação; **INFERIDO** = dedução; **DESCONHECIDO** = não resolvido.
Scripts: `scripts/rede2_*.py` (rodar com `PYTHONPATH=ferramentas/pylib py -3.10 ...`). Dados: `dados/rede2_*`.

## 0. Correções ao `rede.md` (OBSERVADO)

| ponto | `rede.md` | agora |
|---|---|---|
| derivação da chave XOR (B0FD10) | `s = s / 26` | **`s = s / 13`** (o `0x4EC4EC4F` é a divisão por 13). `k[i] = (s % 255) + 1`, 32 bytes. Emulado: 210/210 seeds iguais à fórmula (inclui negativos e `0x80000000`), `dados/rede2_chave_prova.txt` |
| faixa cifrada (B0B500/B0B550) | "a partir de +9 do payload" | XOR **do byte 5 do pacote (o seq) até o último byte**; índice da chave volta a 0 em cada pacote. Emulado em `B0B500` |
| desafio 0x206D | "3 dwords em sequência 135A67AA, 91D45E79, F59E7300" | a ordem de chegada é **F59E7300, 91D45E79, 135A67AA** (contador `+0x214` começa em 3 e vai a 0; erro reinicia em 3). Quando zera, `[conn+0xE] = 1` |
| timeout 180 s | "B12120 não desmontado" | está em **B12120** (ver 1.1) |
| compressão | "algoritmo não identificado" | **LZO1X** (INFERIDO forte: ver 2.4) |
| motivo da queda no envio | só motivo 4 em recv | em **erro de `send`** o motivo (`+0x15C`) recebe o **errno WSA do socket** (`[+0x6C]`, ex. 10053/10054), não 4 |

## 1. Funções pendentes (documentadas)

### 1.1 `0xB12120` — tick de sessão, `EV_NetClientTcp` (OBSERVADO, `dados/c/00B12120.c`)
Chamada a cada quadro. Só age com `[+0xF4]` = 3 ou 2.
- Estado 3: `agora = timeGetTime()`.
  - `agora - [+0x100] > 30000` → `B11D80(agora)` (envia keepalive: id de controle `0x0C` + tick u32) e `[+0x100] = agora`.
  - `agora - [+0xFC] > 180000` (0x2BF20) → **`[+0x15C] = 3`, `[+0xF4] = 4`** e retorna. É o único lugar com motivo 3.
  - `[+0x220]` (callback "cmc") é chamado a cada quadro como `cb(2, conn, conn+0x224, 0)`.
  - Fila de envio atrasado `[+0x228]` (lista de pacotes com tick-alvo): se `tick_alvo < [0x117B2CC]` envia com `B11740(pkt,1,0)` e `B12010`.
  - `B10B70` (flush do anel de envio).
- Estados 3 e 2: `B0FC60` (recv).

### 1.2 `0xB107C0` — copia estatísticas (vtable F2361C idx 12; usada por `74D310`)
11 dwords em `out[0..10]`: `lat(+0x180)`, `pEnv(+0x168)`, `pRec(+0x16C)`, `bEnv(+0x178)`, `bRec(+0x17C)`,
`bEnv/seg` e `bRec/seg` (divisão por `(agora - [+0xF8])/1000`, mínimo 1), `+0x184`, `+0x188`, razão de compressão envio
`(+0x170 - +0x178)/+0x170` e recepção `(+0x174 - +0x17C)/+0x174` (float). **`[+0xF8]` = tick do início da sessão** (novo).

### 1.3 `0x74ECB0` — `OnDisconnect` do gerente (`this = mgr = [gc+4]`) (OBSERVADO)
Vtable `CNetNotify` = `0xEAEC00`: `[0]` dtor 74C820, `[1]` **OnConnect** 74F060→`74EBD0`, `[2]` **OnRecv** 74DB60,
`[3]` **OnDisconnect** 74F070→`74ECB0`, `[4]` 74C590 (vazio). OnDisconnect: posta o evento local **`DisconnectServer`**
(objeto `0x1143838`), zera `[mgr+0x20]`, `[mgr+0x30]`, `[mgr+0x24]` e loga `"OnDisconnect\n"`. OnConnect (`74EBD0(status)`):
status 0 → evento **`ConnectServer`** (`0x11437A8`), `[mgr+0x24]=1`, log `"OnConnect ok"`; status≠0 → evento
**`ConnectFailed(i)`** (`0x11437F0`, arg = status), zera os três campos, log `"OnConnect failed"`.

### 1.4 `0xB0FCDC` (dentro de `B0FC60`, recv)
Compacta o buffer (`memmove`), chama `B0AC90` (`recv`: retorna -1 se `recv==0` (FIN do servidor) ou erro ≠ WOULDBLOCK 0x2733,
0 se WOULDBLOCK/não pronto). `n>0`: soma em `+0x118`, `+0x17C`, `+0x190`, e **`[+0xFC] = timeGetTime()`**.
`n<0`: `[+0x15C]=4`, `[+0xF4]=4`. `n==0`: nada.

### 1.5 `0xB10BD0` (dentro de `B10B70`, flush do anel de envio)
Se `[+0x124]==0` nada. Envia por `B0AC40` (`send`) o trecho contíguo; ao completar atualiza `+0x18C`, `+0x178`,
`+0x124 -=`, `+0x128 = (+0x128 + n) % +0x120`. Em erro (-1): **`[+0x15C] = [+0x6C]` (errno WSA)**, `[+0xF4] = 4`.
Envio parcial vira log `"%s: flush data not complete,ret=%d,req=%d"`.

### 1.6 `0xB11BC9` (dentro de `B11AA0`, mensagens de controle)
Ver 2.5 (tabela de controle). O caminho `0x0B` com valor `0x6E` + seed gera a chave, põe estado 3 e chama `notify[+4](conn,0)`.

## 2. Camadas do protocolo

### 2.1 Cabeçalho do fio (7 bytes, LE) (OBSERVADO, B0B6E0 parse / B0B420 monta)
`+0 u8 flags` (bits 7..5 = `010`; bit0 XOR; bit1 LZO; bit2 controle), `+1 u16` nº de bits do 1º fluxo (≤ 0xFF0), `+3 u16` tamanho do
payload (1..0xFBFE; total = +7), `+5 u16 seq` (1..65000, volta a 1; B11740 escreve, receptor confere em B11910), `+7` payload
= fluxo de bits `(bits+7)/8` bytes + fluxo de bytes (par `EV_NetPacket`: +0x1C/+0x20/+0x24 e +0xC/+0x10/+0x14).
Envio (B11740, só em estado 3): monta → (se `[+0xD]`) LZO (`B0B5B0`, só liga bit1 se encolheu) → (se chave válida `[+0x158]`)
XOR (`B0B500`) → anel. Se for controle (`param_4`) liga o bit2 e **não** cifra/comprime. Seq envio `+0x160`, contador `+0x168`, bytes
lógicos `+0x170`.
Recepção (B11910): parse → XOR (`B0B550`, se flag) → confere seq (`+0x162`; erro = motivo 6) → se bit1 e `[+0xE]==0` o pacote é
**contado e descartado sem entregar** (ver 2.5); com `[+0xE]=1` descomprime (`B0B620`, saída 1..0xFC04) → confere `(bits+7)/8 <= size`
(senão motivo 7) → entrega. Falha de cabeçalho = motivo 8. Todos os erros põem `[+0x218]=1` e `[+0xF4]=4`.
`[+0xD]` e `[+0xE]` valem 1 no construtor (B115B0); B12776/B12A8A são setters (INFERIDO: "comprime envio" / "aceita recepção comprimida").

### 2.2 Chave XOR
`B0FD10(seed)`: `seed==0` → `[+0x158]=0` (sem cifra). Senão 32 bytes `k[i]=(s%255)+1`, `s=s/13` (C truncado). Chega no controle `0x0B` junto de `0x6E`.
A chave é **por sessão** e derivada de um único u32 que o servidor manda; ler `[conn+0x130..+0x14F]` dá a chave viva.

### 2.3 Camada de eventos `EvEvent` (OBSERVADO: A06E60 registra, A07C30 serializa, A074A0/A07A40 desserializam)
Struct do evento: `+0` nome, `+4` assinatura, `+8` flags (`0x100` cliente→servidor "cev/c2s", `0x200` servidor→cliente "sev/s2c"),
`+0xC` nº args (≤8), `+0x10` bytes de dados, `+0x14..` offsets, `+0x38` índice local, **`+0x3C` id remoto (u16)**, `+0x40` gerente
(singleton `0x10668D0`, "ServerClient"; ctor A06C80 põe o contador `[+0]=1`, papel `[+4]`=0).
**Serialização do argumento por letra**: `i d`=u32, `f`=float, `c b`=u8, `w`=u16, `I`=8 bytes, `s S`=string (`9FA130`: u32 comprimento + bytes),
`V`=2 floats, `v`=3 floats, `m o`=blob de pacote de memória (`9F9AC0/9FA070`), `P p` proibidos em remoto. Escrita: primeiro o **u16 id remoto**, depois os args.
**Atribuição do id remoto** (A06D30): cada evento NOVO (nome inédito) com `flags & 0x300` e gerente ≠ 0 recebe o contador (1, 2, 3…), na ordem
dos inicializadores CRT. Reprodução estática (`rede2_ids.py`): **708 ids (1..708) = 354 C2S + 354 S2C**, de 1.405 eventos totais
(697 locais, p.ex. `ConnectServer`). Tabela: `dados/rede2_ids_estatico.tsv`.
**ATENÇÃO — INFERIDO, não confirmado**: o servidor pode reatribuir os ids. `s2c_enter_game` (cmd 0x3EB, handler `76E320`) chama `A08790`:
lê o nome do conjunto + 1 byte; se o byte ≠ 0, `A084F0` **zera os ids locais e carrega os pares (nome, id) mandados pelo servidor**; se 0 só
confere a contagem (`"Remote event number (%d) is not match (server: %d)"`). Além disso os ids estáticos 20 e 41 colidem com os comandos
`s2c_data_change`/`s2c_creature_var_system_changed`. Logo, **os ids da tabela são os padrões do cliente, não a verdade do fio**. A prova é ler `+0x3C`
de cada evento em um cliente vivo: `scripts/rede2_ids_vivo.py <pid>` (só `ReadProcessMemory`, grava `dados/rede2_ids_remotos.tsv`); **pendente: exige processo elevado**.
Indício a favor do mapeamento padrão: `74D040` trata `id == 1` (que na tabela é `user_move_to`) de forma especial.
**Nível acima (DESCONHECIDO)**: não está provado se o pacote leva um id de comando externo antes do id do evento. Evidência: o objeto `CNetRemoteEvent_Clt`
(vtable EAEC18) tem `[+0x10]` u16 gravado por `5EBA30` no início de cada envio, e o comando `1 game_system` (`766760`) lê `u8 sistema` + `u16 msg` e
despacha por `4551D0`. O comando `0x3FF s2c_event` (`767B00`) lê um u16 interno e chama `A09F70`; `0x402 s2c_sys_event` lê `u8` antes disso.

### 2.4 Cifra e compressão do nível de aplicação (OBSERVADO)
- **TEA de aplicação** em `74DBA0` (vtable[2] de `CNetRemoteEvent_Clt`, "enviar evento") e em `74D040`: para cada bloco de 8 bytes do payload **a partir do byte 2** (depois do u16 do id),
  `(len-2)/8` blocos, 32 rodadas, delta `0x9E3779B9`. `v0 += ((v1<<4)+0xE2359984) ^ (v1+soma) ^ ((v1>>5)+0x2C49DDB6)`; `v1 += ((v0<<4)+0xF8285B1F) ^ (v0+soma) ^ ((v0>>5)+0x9E3A5D8D)`.
  Chave fixa no código. `74D040` repete a cifra **se o primeiro u16 do pacote for 1** e incrementa o contador global `[0x1144354]`.
  Em `74DBA0`, para os eventos `user_move_to` (obj `0x105D128`), `user_tt` (`0x105D3B0`) e o obj `0x10645E0`, antes disso registra a amostra com `8FA5D0(pkt, 0x410, ev, 1)` (rastro anti-cheat, INFERIDO) e dispara o evento nomeado em `0xEAEC88`.
- **Script de servidor no cliente**: o comando `0x3FC s2c_gamesys_data_script` (`766970`) recebe um blob (`9FA0E0`), cria um estado Lua (`BB7560`) guardado em **`[CNetNotify + 0x4AC]`** e, se o byte seguinte for 1, grava `misc\smpm.dat`. Responde com `0x40D`.
  `74D040` e `74DBA0` chamam esse Lua com os bytes enviados: função **`eg`** (formato `uuu:`, para o id 1) ou **`en`** (demais). INFERIDO: o servidor inspeciona/transforma o tráfego de saída por código que ele próprio entrega.
- **Compressão = LZO1X** (INFERIDO forte): `A844F0`→`A84150` (compressor: entrada ≤13 bytes não comprime, literal inicial `t+17` se `t<0xEF`) e `A84500`→`A84250` (descompressor: primeiro byte ≥0x12 → `n-17` literais; marcador de fim `0x11`). Falta confrontar com uma biblioteca minilzo; `VCLzoArithmetic*` (RTTI) reforça.

### 2.5 Mensagens de controle (flag bit2) — `B11AA0` (OBSERVADO)
| id | sentido | ação |
|---|---|---|
| `0x0B` | S→C | `u32 == 0x6E` seguido de `u32 seed` → chave XOR, estado 3, `OnConnect(0)`; outro valor → `notify[+4](2)` e fecha |
| `0x0C` | ambos | ping: `u32 tick`. Cliente envia a cada 30 s (`B11D80`); ao receber, responde `0x0D` com o mesmo tick (sem fila) |
| `0x0D` | ambos | eco; `RTT = timeGetTime() - tick` → `[+0x180]` (**só atualiza a cada ~30 s**) |
| `0x15EF` | S→C | entrega ao callback `[+0x220]` ("cmc") com `cb(1, conn, conn+0x224, stream)`; retorno 0 fecha |
| `0x206D` | S→C | desafio de 3 `u32` na ordem F59E7300, 91D45E79, 135A67AA; erro volta o contador a 3; sucesso põe `[+0xE]=1` (libera descompressão). INFERIDO: validação de cliente |

### 2.6 Despacho de recebimento (OBSERVADO)
`B12CE0` (`switch [+0xF4]-1`) → `B127A0/B12510` → `B128B0` (`while B11910`): pacote de controle vai a `B11AA0`; os demais, se não há fila `[+0x22C]`,
são entregues na hora, senão entram na lista com `tick = DAT_01042ee4 + agora` (atraso artificial configurável, INFERIDO) e saem em `B12A00`. Entrega =
`CNetNotify[+8]` = `74DB60`: lê **u16 id de comando** e chama `CCmdChannel` (`75CDF0` → `576740`): `5757C0` procura o id na tabela (entradas de 0x48 bytes, id em `+0xC`, função em `+0/+8`);
**se não achar usa o callback padrão `[chan+0x34]`**, e se este não existe loga `"CCmdChannel: channel '%s' UnknowCmd %d IP %08X [%s]"`. Cadastro: `RegisterCmd(id, handler, nome, extra)` = `75CDE0` (`rede2_cmds.py`).
Os cadastros ficam por estágio: login (`7710B0`), seleção de personagem (`779170`), jogo (`769770`), e três blocos de seleção/criação (`7629A0`, `7632C0`, `7635B0`).

## 3. Tabela de comandos (RegisterCmd, 41 cadastros, 31 ids) — OBSERVADO
Direção S2C (handlers). Campos = leituras diretas vistas no decompilado (`rede2_resumo.py`). Dados: `dados/rede2_cmds.tsv`.

| id | nome | handler | campos / efeito |
|---|---|---|---|
| 0x01 | game_system | 766760 | `u8 sistema`, `u16 msg` → `4551D0(msg, pkt)` (despacho por sistema de jogo) |
| 0x03 | sys_close_reason | 75D250 / 766C00 / 777DC0 / 76E380 | string (motivo) → evento local **`SystemCloseReason(s)`** (`0x1143AC0`); é o motivo mandado pelo servidor antes de derrubar |
| 0x14 | s2c_data_change | 767180 | `f32 x`, `f32 y` do servidor; se a distância² ao jogador > limiar `[0x103754C]` reposiciona (correção de posição) |
| 0x29 | s2c_creature_var_system_changed | 767270 | `u32` (variável de criatura) |
| 0x3E9 | s2c_login_ret | 76E240 / 7786B0 | `u8` resultado (estágio de login/seleção) |
| 0x3EA | s2c_list_char | 76E2B0 | lista de personagens (desserializada no estágio `gs_select_char`) |
| 0x3EB | s2c_enter_game | 76E320 | `A08790`: nome do conjunto, `u8` flag, tabela de eventos (ver 2.3); troca para `gs_game` |
| 0x3ED | s2c_create_char_ret | 75D1E0 / 76E000 | `u8` |
| 0x3F1 | s2c_select_char_rename_ret | 76E000 | `u8` + string |
| 0x3F4 | s2c_serialize_mode | 7668B0 | modo de serialização (sem leitura direta) |
| 0x3F5 | s2c_ghttp | 766940 | executa comando GHTTP (`5EA270`); resposta no cliente pelo evento `ghttp xml/data` |
| 0x3F6 | s2c_run_dll | 766960 | **retorna 0 (sem efeito)**; `OnReceivePluginData`/`dll_mem.cpp` existem mas o handler está vazio |
| 0x3F7 | s2c_shortcut | 766BF0 | atalhos (`996180`) |
| 0x3F8 | s2c_moveto | 7672F0 | `u32 x5` + `u8` |
| 0x3F9 | s2c_action_begin | 7676D0 | `u32 x3`; início de ação |
| 0x3FA | s2c_bulletin | 766C50 | `u16`, `u32`, string (aviso) |
| 0x3FB | s2c_waiting | 76E260 | `u32` (posição na fila) |
| 0x3FC | s2c_gamesys_data_script | 766970 | blob + `u8` (salvar) → Lua; responde `0x40D` |
| 0x3FD | s2c_update_team | 766CC0 | atualiza time |
| 0x3FE | cmd_s2c_update_server_time | 766CF0 | `u32` hora do servidor; cliente responde `0x3FE` (`76E870`: `u32,u32,u64`) |
| 0x3FF | s2c_event | 767B00 | `u16 id` interno → `A09F70` (entrega de EvEvent) |
| 0x401 | s2c_sys_event_change_id | 766B30 | `u16` → guarda em `[0x1037550]`, responde `0x413` |
| 0x402 | s2c_sys_event | 7667C0 | `u8 sistema` + `u16` interno → entrega ao sistema |
| 0x403 | s2c_bank | 767150 | sem leitura direta |
| 0x404 | s2c_moveto_block | 767460 | `u32 x5, u8, u8` (movimento bloqueado) |
| 0x1389 | a2c_login_ret | 76E0C0 / 7786B0 | resposta do login de conta |
| 0x138A | a2c_game_server_list | 76E150 | lista de servidores |
| 0x138B | a2c_select_world_ret | 7708A0 | `u8`; textos `server_maintenance`, `unallowed_login` |
| 0x138C | a2c_redir | 76E1B0 | redireciona o cliente a outro servidor |
| 0x138D | a2c_login_start | 779100 | início do login |
| 0x1392 | a2c_login_pin_ret | 770750 | retorno do PIN |

**Enviados pelo cliente com id fixo** (`rede2_ops_ids.txt`; nome INFERIDO pelo contexto, os de fio não têm string de nome):
`0x3EB` (6A8050: 3 strings; entrada no jogo), `0x3FE` (76E870/76E5F0: resposta de hora), `0x3FF` (771FE0: `u64`+string), `0x400` (760810/760920/760AE0: pedido de login com `msg_login7/12` de erro),
`0x401` (76E5F0), `0x403` (76F8E0: operações de personagem, `CMD_DELETE`), **`0x40A`** (`sendGhttp`, 74C170: string; **a cada 30º envio acrescenta um u32 extra (origem não resolvida)**),
`0x40D` (resposta ao script de sistema), `0x411` (995620: `UI_Shortcut_StaticScriptSave`, salvar atalhos), `0x413` (resposta de `0x401`),
`0x1389` (7789F0: login de conta, formato `:uuuuuuu`), `0x138A` (76E680: pede lista de servidores), `0x138C` (774390: redirecionamento/seleção de mundo; menciona `CP949`).

## 4. Tabela de eventos (708 ids padrão) — id → nome → assinatura → campos → funções
Arquivo completo e ordenado: **`dados/rede2_tabela_mensagens.tsv`** (748 linhas = 708 eventos + 40 cadastros únicos). `funcoes` = funções que citam o objeto do evento:
em C2S são os **enviadores**, em S2C são os **handlers/assinantes** (INFERIDO pela direção; cada ponteiro é OBSERVADO). Exemplos (id padrão **INFERIDO**):

| id | nome | sig | campos | funções |
|---|---|---|---|---|
| 1 | user_move_to | ffc | f32,f32,u8 | 74DBA0 758DF0 803650 |
| 2 | user_play_pose | wbc | u16,u8,u8 | 803775 |
| 3 | user_sit | c | u8 | 8037C6 |
| 4 | user_clear_action | c | u8 | 8037C6 |
| 5 | user_auto_walk | iff | u32,f32,f32 | 8532C0 |
| 6 | user_skill_to_cre | dd | u32,u32 (skill, alvo) | — |
| 7 | user_skill_to_pos | dff | u32,f32,f32 | — |
| 8 | user_accept_revive | — | — | 780730 98F9B0 |
| 10 | user_tt | dd | u32,u32 | 758DF0 802E30 |
| 17 / 19 | c2s_chat / s2c_chat | isS / ccdsS | — | — |
| 28 / 30 / 32 | cev_move_items / cev_use_a_item / cev_equip_a_item | cccccc / cccmd / ccccd | — | — |
| 174-182 | c2s_team_invite_by_id/_name, c2s_team_agree/refuse_invite, c2s_team_leave(180)/dismiss(179), s2c_team_by_invite(185) | I / s / I / I | convite de time | — |
| 259 / 260 | c2s_connection_add / c2s_connection_del | ws / wdd | conexão de cliente extra | — |
| 346 / 349 / 350 | cev_misc_answer / sev_misc_answer_ret / sev_misc_answer_end | i / ii / b | resposta de pergunta (quiz) | — |
| 480-486 | **anti-robô**, ver seção 5 | — | — | — |

Observação: `ping` de aplicação **não é evento** (é controle `0x0C/0x0D`, 2.5). Chat, convite de time, skill, item, movimento, ataque e pose são todos C2S com os ids/assinaturas acima. Login/saída do jogo e desconexão usam os comandos da seção 3.

## 5. Anti-robô e detecções do cliente
**Anti-robô (perguntas do servidor).** OBSERVADO: classes `CGSAntiRobot` (`6C4820`: `Init`, carrega `config/anti_robot.lua` comum e local), `CGSAntiRobotClt` (`8F03A0`),
`CGSAntiRobotCltUI` (`8F0AE0` registra os ouvintes). Eventos:
- **484 `sev_ar_ask(m)`** servidor → cliente: pergunta como **blob** `SAntiRobotQuestion` (`6C44E0`: cabeçalho de `u32` + **5 strings**: enunciado e 4 alternativas; 1 byte de tipo antes). O handler (INFERIDO: `8F0070`, fora da lista de ouvintes de `8F0AE0`) lê o `u8` de tipo, desserializa e posta o evento local `RefreshAntiRobotQuestion(ip)` → janela da UI (`anti_robot`, `show_immediate`).
- **480 `cev_ar_answer(di)`** cliente → servidor: `d` = id da pergunta (`[obj+0x158]`), `i` = **resposta 1..4** (`8F0210`, só aceita 1..4; envia por `A71BA0`, **a resposta é digitada pelo usuário, não gerada pelo cliente**).
- **482 `sev_ar_lock_user(i)` / 483 `sev_ar_unlock_user`**: servidor trava/libera o jogador enquanto a pergunta está aberta (ouvinte em `998C10`, API Lua `uiUser*`).
- **481 `cev_ard(i)`** cliente → servidor (`8F01D0`), **485 `sev_notify_ask_lock`**, **486 `sev_notify_helper`**: avisos; o texto `msg_anti_robot9` é mostrado por `8F0A30`.
- Evento local `CheckAutoAnswer(d)` (handler `8F0990`) — INFERIDO: detecta resposta automática (tempo curto); não decompilado.
- `cev_misc_answer(346)` é outro quiz (não anti-robô).

**Anti-debug** (OBSERVADO): `8F0020` roda a cada 5 s (timer `A80A60(5000)` criado em `8F03A0`); se `IsDebuggerPresent` (via `GetProcAddress`) ou `8F5430` for verdadeiro, agenda o evento local `CheckDebug` em 30 s, cujo ouvinte `8F0010` chama **`PostQuitMessage(0)`** (o cliente fecha sozinho).
**Rastro de movimento** (INFERIDO): `8FA5D0` registra `user_move_to`/`user_tt` em log (`"uuuu:"`).
**Servidor executa lógica no cliente** (OBSERVADO): `s2c_ghttp (0x3F5)`, `s2c_gamesys_data_script (0x3FC)` (Lua que vê o tráfego de saída) e `0x15EF`/`0x206D` (controle). `s2c_run_dll (0x3F6)` está **neutralizado** (handler retorna 0).
**DESCONHECIDO**: formato exato do conteúdo do script `0x3FC`; o que o `8F5430` consulta; a origem do u32 anexado ao `0x40A` a cada 30 envios.

## 6. Sinais de queda de conexão em memória (além de `[[[0x1144BE8]+4]+0x20]`)
Ordem sugerida de confiabilidade (todos exigem `[conn] == 0xF2361C` e checagem de nulo):
1. **`[mgr+0x24]` (byte) 1 → 0** e `[mgr+0x30]` → 0 (OnDisconnect zera os três). Persistem depois do objeto sumir, diferente de `conn`. (OBSERVADO no código; ao vivo só o estado "tudo 1" foi visto.)
2. **`[conn+0x15C]`**: 3 = 180 s sem dado; 4 = `recv` falhou/FIN; 6 = seq; 7 = tamanho; 8 = cabeçalho; **qualquer valor ≥ 10000 = errno WSA de `send`** (ex. 10053, 10054). Enquanto o objeto existir é o motivo.
3. **`[conn+0x218] == 1`**: "desconexão já notificada".
4. **Frescor**: `timeGetTime() - [conn+0xFC]` (último byte recebido). Servidor ocioso mantém < ~26 s medidos; **> 60 s** é pendurado; > 180 s o cliente derruba (motivo 3).
5. **Ping de aplicação**: `[conn+0x100]` (último keepalive) avança a cada 30 s e `[conn+0x180]` deveria mudar junto; `+0x100` avançando e `+0x180` parado por > 70 s = eco 0x0D não chega (INFERIDO).
6. **Envio travado**: `[conn+0x124]` (bytes no anel) crescendo ou `[conn+0x21C] == 1` (flag "Resize socket buf failed", o anel passou do teto `+0x154` = 0x17800). Contador `+0x168` parado com `+0x124 > 0`.
7. **Eventos locais** `DisconnectServer`, `ConnectFailed(i)`, `SystemCloseReason(s)` (comando 3) — úteis só se houver ouvinte; **não** deixam estado persistente conhecido (DESCONHECIDO se `0x1143838` guarda contagem).
8. **Estado `[conn+0xF4] == 4`** é transitório (um quadro, `B12CE0` caso 4 fecha e chama `notify[+0xC]` = OnDisconnect). Amostrar a 1 Hz quase nunca o vê.
9. **Início da sessão `[conn+0xF8]`** mudando = reconectou na mesma instância de objeto (INFERIDO).
Limite: nenhum desses detecta janela fechada, travamento da UI ou "kick" sem FIN. Manter `avaliar_saude`.

## 7. Pendências e como fechar
1. **Ids de fio dos 708 eventos** (e o nível "comando externo"): elevar uma sessão e rodar `rede2_ids_vivo.py <pid>`; comparar com `rede2_ids_estatico.tsv`. Se divergirem, o servidor manda o mapa (flag do `A08790`). Alternativa sem elevação: nenhuma conhecida.
2. Confirmar LZO1X comparando `A84150` com `lzo1x_1_compress` (emular com entradas fixas).
3. Conteúdo do Lua `0x3FC` e funções `eg`/`en`: só com o blob (captura do fio ou `misc\smpm.dat` gerado pelo cliente quando o byte de salvar é 1).
4. Decompilar `8F5430` e os ouvintes `8F0910/8F0930/8F0990`.
5. Nomes dos ids de envio `0x3EB..0x413`, `0x1389..0x138C`: não há string de nome; os de recebimento têm.
6. Handlers S2C de eventos via `[chan+0x34]` (callback padrão): achar quem o grava (não identificado).

## Arquivos
`scripts/`: `rede2_ids.py` (ids por emulação do registro), `rede2_refs.py` (enviadores/handlers por evento), `rede2_cmds.py` (RegisterCmd), `rede2_tabela.py`
(tabela final), `rede2_chave.py` (prova Unicorn de chave e XOR), `rede2_resumo.py`, `rede2_fn_de.py`, `rede2_str.py`, `rede2_mem.py`, `rede2_ids_vivo.py`, `rede2_acesso.py`.
`dados/`: `rede2_ids_estatico.tsv`, `rede2_event_refs.tsv`, `rede2_cmds.tsv`, `rede2_tabela_mensagens.tsv`, `rede2_ops_ids.txt`, `rede2_chave_prova.txt`; decompilados novos em `dados/c/`
(B12120, B107C0, 74ECB0, B0FC60 (=B0FCDC), B10B70 (=B10BD0), B11AA0 (=B11BC9), B0B6E0, B0B420, B0B500, B0B550, B0B620, B11740, B11D80, B11DF0, B10CD0, 74D040, 74DBA0, 74D310, 74EBD0, 576740, 5757C0, A06E60, A06D30, A07C30, A074A0, A07A40, A084F0, A08790, A08950, 767B00, 766970, 8F0020 vizinhos etc.).
