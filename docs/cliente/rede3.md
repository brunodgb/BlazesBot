# REDE estática, rodada 3 (tarefa D) — client.exe ver.6403 (21/12/2026)

Método: emulação Unicorn do código real (Py 3.10 + `ferramentas/pylib`), decompilados Ghidra em `dados/c/`, desmontagem capstone.
**Nenhuma leitura ao vivo**, nada escrito no jogo. Rótulos: **OBSERVADO** (visto no código/emulação), **INFERIDO** (dedução), **DESCONHECIDO**.
Scripts: `scripts/rede3_lzo.py`, `rede3_luastubs.py`, `rede3_opcodes.py`.
Dados: `dados/rede3_lzo_prova.txt`, `rede3_luastubs.txt`, `rede3_opcodes.tsv`, `rede3_eventos_resumo.tsv`.

## 1. Compressão LZO1X e cifra XOR — confirmadas

**LZO1X (OBSERVADO por emulação).** `A84150` (compressor, via `B0B5B0`) e `A84250` (descompressor, via `B0B620`) rodaram em Unicorn sobre 16 entradas
(repetitivas, aleatórias, 14 B a 40 KB, texto real). Referência: python-lzo 1.16 (`lzo1x_1`) e lzallright 0.2.6.
- Saída do compressor do cliente decodificada pelo `lzo.decompress` de referência: **16/16** idêntica ao original.
- Saída `lzo1x_1` de referência decodificada pelo `A84250` do cliente: **16/16**.
- Fim de fluxo: toda saída termina em `11 00 00` (marcador M4 de distância 0 do LZO1X).
- Entrada ≤ 13 bytes só vira literais (`A84150`: `0xd < n`), literal inicial `t+17` se `t < 0xEF`, como no LZO1X.
- Os bytes **não** são iguais ao `lzo1x_1` em 12/16 casos (iguais só nas entradas incompressíveis): a tabela de hash/dicionário é de outra variante
  (`A83DE0`), mas o formato do fluxo é LZO1X puro. INFERIDO: variante `lzo1x_1_1x` com dicionário próprio; irrelevante para decodificar.
- Consequência: qualquer cliente de rede alternativo decodifica o fluxo com um LZO1X padrão.

**XOR (OBSERVADO; prova da rodada 2 relida, `rede2_chave_prova.txt`).** `B0FD10(seed)`: 210/210 sementes iguais a `k[i]=(s%255)+1; s=s/13` (C truncado), 32 bytes, índice volta a 0 em cada pacote;
`B0B500` cifra do byte 5 do pacote (seq) ao último byte (delta XOR medido = `aa bb cc aa bb cc ...`). Não reemulei `B0B550` (recepção): é o mesmo laço (INFERIDO simétrico).
Ordem no envio: monta → LZO (só liga o bit1 se encolheu) → XOR (se há chave). Controle (bit2) não comprime nem cifra.

## 2. O "Lua do 0x3FC" (`s2c_gamesys_data_script`, handler `766970`)

**O blob não existe em disco**: não há `misc\smpm.dat` no cliente nem nada com esse nome na árvore (busca feita). Só vem do servidor. O que a análise estática dá:

Cadeia do handler (OBSERVADO, `dados/c/00766970.c`):
1. Se já existe estado Lua em `[CNetNotify+0x4AC]`, destrói (`456C70`) e zera.
2. `9FA0E0` lê **u16 comprimento + bytes** → blob.
3. `BB7560(blob, tam)` cria um estado Lua com nome de chunk **`"buffer"`** (usa `luaL_loadbuffer` padrão: `BBBC90` → `BBAC90`; aceita texto ou bytecode Lua 5.1 padrão). Erro: log `Script [buffer] loaded error: invalid script`.
4. `8FC880(L)` **registra a API nativa** (seção 2.1). `BB7E30` executa o chunk (`pcall`; erro: `Execute script error : %s`). Estado guardado em `[CNetNotify+0x4AC]`.
5. Lê 1 byte; se for `1`: grava o **mesmo blob** em `misc\smpm.dat` e chama `8F9DE0("misc\smpm.dat")`.
6. Responde com o comando `0x40D` (2 bytes de id, sem corpo adicional visto).
`74D040`/`74DBA0` chamam nesse Lua `eg` (formato `uuu:`) e `en` (formato `uuuu:`, strings em `0xEC98C4/0xEC98CC`) com os bytes de envio (rede2 §2.4).

**`8F9DE0` (OBSERVADO)**: `LoadLibraryA(path)`, `GetProcAddress("S")` e `("C")`; se faltar um, `FreeLibrary`; senão chama `S(ctx)` e `8F9D80(0,0)` (que chama o export `C(a,b,ctx)`; se retornar 0, `8F9D32`). Ou seja, `smpm.dat` é tratado como **DLL com exports `S` e `C`**.
**Contradição aberta (DESCONHECIDO):** o mesmo blob é carregado como chunk Lua (passo 3) e gravado como DLL (passo 5). Um PE e um chunk Lua não coincidem (`MZ` × `1B 4C 75 61`). Hipóteses: (a) o byte "salvar" só vem com blob de outro tipo e o `LoadLibraryA` falha em silêncio com Lua; (b) o blob é um contêiner que o servidor monta. Só se resolve com um blob real.
Segunda via de carga (OBSERVADO): `8FB05x` registra, numa tabela de callbacks, os nomes `arct`, `LP`, `S1..S6`: `LP` → `8FA700` (se `*arg==1` faz `8F9DE0(arg[2])`), `S4` → `8FA4B0` (recebe `[u32 tam][bytes]`, cria Lua `buffer`, `8FC880`, executa). Disfarce: o objeto é registrado sob o nome `local/common/help/help_rd.xml` (`0xEC9928`). Quem dispara esses nomes: DESCONHECIDO.
`s2c_run_dll (0x3F6)` segue sem efeito (`766960` retorna 0), mas o caminho acima carrega DLL sem passar por ele.

### 2.1 API Lua que o servidor recebe (`8FC880`, 32 funções, OBSERVADO; stubs em `rede3_luastubs.txt`)
| nome | stub | o que faz |
|---|---|---|
| `X1` | 8FB730 | `GetModuleHandleA(s)` |
| `X2` | 8FB740 | `GetProcAddress(h, s)` |
| `D1 D2 D3` | 8FB470/80/B0 | **ler** u8 / u16 / u32 em endereço arbitrário do processo |
| `D6 D7 D8` | 8FB4F0/500/510 | **escrever** u8 / u16 / u32 em endereço arbitrário |
| `D4` | 8FB4E0 | devolve o ponteiro recebido; `D5` ponteiro do buffer de `std::string` |
| `D9` | 8FBA50 | constrói `std::string` a partir de C-string (strlen + `40BB40`) |
| `D10 D12` | 8FB790/760 | `*(u32*)p ^ v` / `*(u32*)p` (ofuscadas por salto) |
| `D11` | 8FB560 | CRC32 bit a bit (polinômio montado dos bits em `0xEC99A4`) |
| `C1..C4` | 8FB6B0..710 | CRC32 padrão: init `0xFFFFFFFF` (`A50BD0`), byte (`A50BE0`, tabela `0x103F5F0`), buffer (`A50C00`), final `~crc` (`A50C40`) |
| `P1 P2 P3` | 8FB350/70/90 | ler 1/2/4 bytes do **fluxo do pacote recebido** (`9F9100`) |
| `P0 P6 Pa Pb` | 8FB2F0/3B0/430/460 | ler/escrever campo escalar, string (`9FA230` leitura, `9FA130` escrita) no pacote |
| `P7 P8 P9` | 8FB3D0/F0/410 | **escrever** 1/2/4 bytes no pacote de saída (`9F90C0`) |
| `P4 P5` | 8FB270/2B0 | posição/restante do fluxo (`+0x14` / `+0x24` menos cursor) |
| `F1 F2` | 8FBA80/880 | operação sobre lista global (`0x1173E80`), selecionada por um código 1..3 (não decodificada) |
INFERIDO: é um **módulo de varredura de integridade/anti-cheat** (ler/escrever memória, CRC de regiões, `GetProcAddress`, montar resposta no pacote). Pode ler e **escrever** qualquer endereço do cliente. Implicação para o bot: o servidor pode, em princípio, inspecionar o cliente; nada no cliente restringe isso. Não há como saber, sem o blob, o que o servidor realmente executa.

## 3. Tabela opcode → handler → campos (comandos de fio, 31 ids, 41 cadastros)
Fonte: `RegisterCmd (75CDE0)` (rede2) + leituras do fluxo no decompilado do handler (`rede3_opcodes.py`). "u8/u16/u32/blob/str" = leitura direta no handler; handlers sem leitura direta delegam (coluna `chama` no TSV).
Opcode é o **u16 de comando externo** lido em `74DB60`; id desconhecido cai em `[chan+0x34]` ou loga `UnknowCmd`.

| opcode | nome | handler(es) | campos lidos (OBSERVADO) | delega a |
|---|---|---|---|---|
| 0x1 | game_system | 766760 | u8 sistema, u16 msg | 4551D0(msg) |
| 0x3 | sys_close_reason | 75D250 766C00 76E380 777DC0 | string | evento local `SystemCloseReason` |
| 0x14 | s2c_data_change | 767180 | f32 x, f32 y (rede2) | correção de posição |
| 0x29 | s2c_creature_var_system_changed | 767270 | u32 | 47D460 |
| 0x3E9 | s2c_login_ret | 76E240 7786B0 | u8 | — |
| 0x3EA | s2c_list_char | 76E2B0 | lista (A006F0) | seleção de personagem |
| 0x3EB | s2c_enter_game | 76E320 | A08790: nome do conjunto + u8 | tabela de eventos remotos |
| 0x3ED | s2c_create_char_ret | 75D1E0 76E000 | u8 | — |
| 0x3F1 | s2c_select_char_rename_ret | 76E000 | u8, string | — |
| 0x3F4 | s2c_serialize_mode | 7668B0 | modo (sem leitura direta) | 9FA000 |
| 0x3F5 | s2c_ghttp | 766940 | string via helper | 5EA270 (GHTTP) |
| 0x3F6 | s2c_run_dll | 766960 | nenhum | retorna 0 |
| 0x3F7 | s2c_shortcut | 766BF0 | blob | 996180 |
| 0x3F8 | s2c_moveto | 7672F0 | u32 x5, u8 | 47D460, AD9580 |
| 0x3F9 | s2c_action_begin | 7676D0 | u32 x3, blob | 7675F0 |
| 0x3FA | s2c_bulletin | 766C50 | string, u16, u32 | 77D7B0 |
| 0x3FB | s2c_waiting | 76E260 | u32 (fila) | evento local |
| 0x3FC | s2c_gamesys_data_script | 766970 | blob(u16+bytes), u8 salvar | seção 2 |
| 0x3FD | s2c_update_team | 766CC0 | — | 87FDE0 |
| 0x3FE | cmd_s2c_update_server_time | 766CF0 | u32 | responde 0x3FE |
| 0x3FF | s2c_event | 767B00 | u16 id interno | A09F70 (entrega EvEvent) |
| 0x401 | s2c_sys_event_change_id | 766B30 | u16 | grava `[0x1037550]`, responde 0x413 |
| 0x402 | s2c_sys_event | 7667C0 | u8 sistema, u16 id | A09F70 |
| 0x403 | s2c_bank | 767150 | — | — |
| 0x404 | s2c_moveto_block | 767460 | u32 x5, u8, u8 | AD9580 |
| 0x1389 | a2c_login_ret | 76E0C0 7786B0 | u8 | — |
| 0x138A | a2c_game_server_list | 76E150 | lista | A006F0 |
| 0x138B | a2c_select_world_ret | 7708A0 | u8 | textos `server_maintenance`, `unallowed_login` |
| 0x138C | a2c_redir | 76E1B0 | endereço de servidor | A00E70 |
| 0x138D | a2c_login_start | 779100 | — | 778FB0 |
| 0x1392 | a2c_login_pin_ret | 770750 | resultado | texto |

**Enviados (C2S) com id fixo, 13 ids, sem nome no fio**: `0x3EB` (6A8050, 3 strings), `0x3FE`, `0x3FF` (771FE0: u64+string), `0x400` (pedido de login, 760810/920/AE0), `0x401`, `0x403` (76F8E0), `0x40A` (`sendGhttp`, 74C170: string; a cada 30º envio leva u32 extra), `0x40D` (resposta ao script 0x3FC), `0x411` (995620, salvar atalhos), `0x413`, `0x1389` (7789F0, login de conta), `0x138A`, `0x138C` (774390). Sítios em `rede3_opcodes.tsv`. Nomes: INFERIDO pelo contexto.

**Camada de eventos** (708 ids padrão = 354 C2S + 354 S2C, `rede2_tabela_mensagens.tsv`): por prefixo (`rede3_eventos_resumo.tsv`): C2S `cev` 256, `c2s` 39, `user_*` 9, outros 50; S2C `sev` 259, `s2c` 46, `user_*` 3, outros 46. Cada evento tem assinatura de letras (`i d f c b w I s S V v m o`) e vai dentro de `0x3FF`/`0x402` como `u16 id remoto + args`. Os ids da tabela são a ordem de registro **padrão**; `s2c_enter_game` (A08790/A084F0) pode substituí-los por um mapa mandado pelo servidor — **o id de fio real exige prova ao vivo** (`rede2_ids_vivo.py`, processo elevado).
Para cada evento S2C, o "handler" são as funções que citam o objeto do evento (coluna `funcoes` do TSV da rede2); ids exatos e dispatch por `A09F70` → lista de ouvintes do evento.

## 4. Anti-robô — fluxo completo (OBSERVADO salvo marca)
Ids de evento = padrão (INFERIDO). Classes: `CGSAntiRobot` (`6C4820`, carrega `config/anti_robot.lua`), `CGSAntiRobotClt` (`8F03A0`), UI `CGSAntiRobotCltUI` (`8F0AE0`).
1. **Dispara**: servidor manda **`sev_ar_ask` (484, sig `m`)**. Handler **`8F0070`** (ponteiro em `0x103C5BC`): lê `u8 tipo`; `6C44E0` (`SAntiRobotQuestion::Serialize`) desserializa **u32 de cabeçalho + 5 strings** (enunciado e 4 alternativas); se `tipo == 2` lê ainda um blob `u16+bytes` (INFERIDO: imagem/captcha). Posta o evento local **`RefreshAntiRobotQuestion(i,p)`** (`0x1173A30`, args tipo e ponteiro do blob).
2. **Janela**: ouvintes registrados em `8F0AE0`: `8F08F0` (prazo: `[ui+8] = [estado+0x12C] + relógio(0x117B2C8)`; `[estado+0x12C]` = tempo concedido, enviado ao Lua como 7º valor), `8F0910` (`[+0xC] = relógio + n`), `8F0930` (zera), `8F0A30` (exibe o texto `msg_anti_robot9` na janela de aviso, só se `767120` ≠ 0), `8F0990` (**`CheckAutoAnswer(d)`**: chama `8F0150(0, d)`, que grava `[obj+0x1E8]`=id da pergunta atual (`[+0x158]`) e `[obj+0x1EC]`=resposta). Janela UI `anti_robot` com `show_immediate`; script de UI do jogo: `frmAntiRobotEx_*` (`OnLoad`, `OnEvent_RefreshQuestion`, `OnUpdate`, `btOk_OnLClick`, `TemplateAnswerSelect_OnLClick`) e `frmAntiRobotAlertEx_*` (nomes em `dados/_ar.lua`, de outra tarefa).
3. **Lua → C++**: `uiAntiRobotGetData` (`992F90`) devolve **7 valores**: 5 strings (`8F0300/320/340/360/380` = campos a `+0x160/+0x17C/+0x198/…` do estado `DAT_01173A24`), 1 int global (`0x1175A9C`) e o tempo (`8F0200`). `uiAntiRobotAnswer(int)` (`993110` → `8F0210`).
4. **Resposta**: `8F0210` só aceita **1..4** e envia **`cev_ar_answer` (480, sig `di`)**: `u32 id da pergunta` (`[DAT_01173A24+0x158]`) + `i resposta`, via `A71BA0` → `A717A0`. **A resposta vem do clique do usuário** (o cliente não gera). Depois `8F0150` registra a resposta local.
5. **Travas**: `sev_ar_lock_user` (482, `i`) / `sev_ar_unlock_user` (483) — ouvinte em `998C10`; o servidor bloqueia o jogador enquanto a pergunta está aberta. `485 sev_notify_ask_lock`, `486 sev_notify_helper`: avisos.
6. **Detecção de entrada → servidor**: `cev_ard` (481, `i`) é enviado por `8F01D0(1)` quando `84BE30` conta **15 chamadas** (`[obj+0x10]==0xF`). **CORRIGIDO (rodada 4, disasm 0x84BE30):** o teste de 600 ms (`0x258`) só roda quando o contador vale exatamente 15 E `[obj+0x14]` (instante do último envio) já é ≠ 0: aí, se `relógio > t+600`, zera contador e instante. Contador ≠ 15 retorna sem testar nada; com `[obj+0x14]==0` envia e grava o instante. Quem zera o contador nos demais casos fica fora de `84BE30` (DESCONHECIDO; não lido). `84BE30` é chamada por `84CDB0` (evento de mouse de tipo 4..9 cujo x **ou** y difere >10 px do registro anterior) e por `84D020` (via `84C8B0`). INFERIDO: estatística de movimento de mouse/entrada para o servidor julgar automação; nome e limiares são do cliente.
7. **Consequência**: no cliente, só a janela, o bloqueio (482) e o prazo. Que o servidor desconecte/puna a conta se a resposta faltar ou vier cedo: **DESCONHECIDO** (lógica no servidor; `CheckAutoAnswer` sugere análise de tempo de resposta, não decompilada a origem do evento).
Anti-debug (OBSERVADO): `8F0020` (timer de 5 s, `8F03A0`) → `8F5480` = `IsDebuggerPresent` **ou** `8F5430` = `CheckRemoteDebuggerPresent(self)` (por `GetProcAddress`); se verdadeiro agenda `CheckDebug` em 30 s → `8F0010` = `PostQuitMessage(0)`.

## 5. O que ainda exige prova ao vivo (ou blob/captura)
1. Ids de fio reais dos 708 eventos e o nível "id de comando externo" × "id de evento" (ler `+0x3C` de cada evento em cliente elevado).
2. O blob do `0x3FC` (captura do fio ou o arquivo gravado quando o byte = 1) e a contradição Lua × DLL (seção 2).
3. Quem dispara os callbacks `arct/LP/S1..S6`, e o corpo de `F1/F2`.
4. Origem do evento local `CheckAutoAnswer`, tempo concedido real (`[estado+0x12C]`) e o que o servidor faz sem resposta.
5. Origem do u32 extra do `0x40A` a cada 30 envios; `0x3F4 serialize_mode` e `0x3F7 shortcut` (formato).
6. Confirmar `B0B550` (XOR de recepção) com emulação própria (hoje só `B0B500`).
