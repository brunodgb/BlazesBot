# DETECCAO: o que o client.exe 6403 detecta e reporta (21/12/2026)

Metodo: estatico. Imports (`dados/ghidra/imports.tsv`), sitios de chamada da IAT (`scripts/deteccao_iat.py` -> `dados/deteccao/iat_sitios.txt`),
decompilacao Ghidra de `dados/c/` (novos: 008F38D0..008F9C80, 00808170, 0080A170, 008FD630, 0084BE30/CDB0/CC40, 00B33940 e outros),
strings ofuscadas decodificadas (`scripts/deteccao_strings.py` -> `dados/deteccao/strings_decodificadas.txt`), script Lua local
`help_rd.xml` desmontado (`scripts/deteccao_lua50.py` -> `dados/deteccao/help_rd_dis.txt`). Nada ao vivo. Nenhuma leitura de credencial.
Rotulos: OBSERVADO (visto no codigo/dados), INFERIDO (dedutivo), DESCONHECIDO (o cliente nao diz; so o servidor sabe).
Base: `RODADA3.md`/`rede3.md` (anti-robo, 0x3FC, LZO/XOR) ja cobriam parte; aqui ha achados novos, marcados NOVO.

## 0. Resumo honesto

1. O cliente NAO tem anti-cheat residente forte: sem hooks (`SetWindowsHookEx` nao importado), sem `GetAsyncKeyState`, sem
   `GetMessageExtraInfo`/`SendInput`, sem varredura periodica de processos. OBSERVADO (imports) e confirmado nos sitios de chamada.
2. O que existe e perigoso e **dirigido pelo servidor**: (a) o comando `s2c_shell_command` (NOVO) manda o cliente listar
   processos/modulos (`ps`), janelas (`ws`), arquivos de uma pasta (`ls`), MAC/IP (`info`) e devolver o resultado cifrado (AES) ao servidor;
   (b) o Lua baixado pelo `0x3FC` recebe uma API de **57** funcoes (nao 32: NOVO, ver 3.3) com varredura de processos, janelas, modulos,
   IAT de outros processos via `ReadProcessMemory`, leitura/escrita de memoria propria e CRC. Nada disso roda sem o servidor pedir (INFERIDO: nao achei
   chamador local periodico, mas nao provei ausencia). O cliente e passivo; a decisao de olhar e do servidor.
3. Locais e automaticos (sem o servidor): anti-debug a cada 5 s (fecha o jogo em 30 s se houver depurador anexado) e um contador de movimento de mouse que
   emite `cev_ard(1)` ao servidor.
4. Nenhuma das quatro tecnicas do BlazesBot e detectavel **pelo cliente sozinho** em tempo de execucao. O risco real e (i) o servidor pedir `ps`/`ws`
   e ver `python.exe`/janela do bot (INFERIDO, alto impacto se pedido, probabilidade DESCONHECIDA) e (ii) padroes estatisticos de entrada (jump de `WM_MOUSEMOVE`)
   que o cliente ja reporta.
5. Incerteza grande: nao tenho o blob do `0x3FC`, nem sei o que o servidor oficial faz com `cev_ard`, `0x410` nem com o resultado do `s2c_shell_command`.

## 1. Tabela: tecnica do BlazesBot -> o que o cliente ve -> risco

| tecnica do bot | o que o cliente ve (evidencia) | risco | rotulo |
|---|---|---|---|
| Leitura de memoria por `ReadProcessMemory` de fora | Nada em tempo de execucao: o cliente nao tem hooks nem callbacks de handle (user mode); nao importa `NtQuerySystemInformation`/`DuplicateHandle`; o unico `ReadProcessMemory` do exe esta no gerador de dump de falha (`0x75BDF0`, no proprio processo) e na varredura de IAT remota do Lua (`0x8F6990`, ver 3.3). O handle aberto por outro processo e invisivel ao cliente (so o servidor poderia pedir `ps`/A-API para ver o PROCESSO leitor, nao a leitura). | Baixo pela leitura em si; medio pelo processo `python.exe` visivel em `ps`. | OBSERVADO (ausencia de API) + INFERIDO |
| Admin/elevacao (bot e jogo elevados) | `ps` usa `CreateToolhelp32Snapshot(2)` + `Process32First/Next` (nome do exe) e depois `OpenProcess(0x1F0FFF)` + `Module32` (caminho de cada processo); nome do exe nao exige direito, caminho/modulos exigem acesso. | Nao muda o que o servidor ve do NOME; muda se o caminho/modulos sao listados. | OBSERVADO (8F38D0/00808170) |
| `PostMessage` de teclas | O cliente recebe `WM_KEYDOWN/CHAR` pelo wndproc, indistinguivel de teclado real: sem `GetMessageExtraInfo`, sem hook low-level, sem flag `LLKHF_INJECTED`. Ha tambem `CKeyboard` DirectInput8 (`B33940`: `GUID_SysKeyboard`, `SetCooperativeLevel(flags=6 = NONEXCLUSIVE|FOREGROUND)`, `Acquire`) - estado de hardware que `PostMessage` NAO altera. Nao achei comparacao entre o estado DI e as mensagens (nao tracei os consumidores: DESCONHECIDO). | Baixo localmente. A estatistica `cev_ard` (ver 2.3) conta eventos de tecla sem mouse entre eles e e enviada ao servidor. | OBSERVADO (imports/Init) + INFERIDO (consumo) |
| `PostMessage` de cliques | Cliques viram `WM_LBUTTONDOWN` com coordenada no lParam; o cliente nunca compara com `GetCursorPos` para validar (o unico `GetCursorPos` util, `0x753530`, so escolhe o cursor-icone dentro da janela). NOVO: o bot manda `WM_MOUSEMOVE` (`_prime_cursor`) para a coordenada antes do clique; cada move com salto > 10 px alimenta o contador do anti-robo (2.3) e, na 15a ocorrencia, o cliente envia `cev_ard(1)`. | Baixo-medio: o PADRAO (saltos de cursor sem trajetoria, ate o fim das 15 contagens) e exatamente o que o contador mede. Humano rapido tambem o dispara (DESCONHECIDO o limiar no servidor). | OBSERVADO (84CDB0/84BE30) + INFERIDO (significado) |
| Zelador: suspende threads (`Wow64SuspendThread`) e le contexto | Cliente nao detecta suspensao: so enumera as proprias threads (`8F0D30`: `Thread32` + `OpenThread` e fecha, sem `SuspendThread/GetThreadContext`); o unico `GetThreadContext` (`0x75C1A3`) esta no gerador de dump. Efeito indireto: a thread de rede suspensa nao le o socket. Se parar > 180 s o cliente derruba (motivo 3, timeout). O servidor ve lacuna de trafego/keepalive (ping 0x0D a cada ~30 s, `0x3FE`). | Baixo se a pausa for curta (< dezenas de s); medio-alto se longa (timeout 180 s e lacuna visivel ao servidor). | OBSERVADO (rede2 6.2/6.4) + INFERIDO |
| Captura de tela (de fora: BitBlt/PrintWindow/DXGI) | O cliente nao ve a captura de fora. Capturas proprias: `B3C700` (`GetDC`+`GetDIBits`) e a rotina de screenshot (`msg_snapshot_success`, pasta `screenshots/`), local; nao achei envio dela ao servidor. A API 3.3 (A-funcoes) tem enum de janelas mas nao captura. | Baixo. | OBSERVADO (sitios) + INFERIDO (nao ha envio) |
| Nome/titulo da janela e processo do bot | `ps`/`ws` do `s2c_shell_command` e as funcoes A1..A8 do Lua devolvem: nome do exe, PID, caminho, modulos, titulo e classe de TODAS as janelas top-level. | Alto SE o servidor pedir; probabilidade DESCONHECIDA. | OBSERVADO (capacidade) / DESCONHECIDO (uso) |

## 2. Detecoes locais e automaticas do cliente

### 2.1 Anti-debug (OBSERVADO; ja em rede2/rede3, confirmado)
`8F0020` (timer de 5 s criado em `8F03A0`) chama `8F5480`: `IsDebuggerPresent` resolvida por `GetProcAddress(GetModuleHandle("Kernel32"))` OU `8F5430`
= `CheckRemoteDebuggerPresent(self)`. Verdadeiro -> agenda `CheckDebug` em 30 s -> `8F0010` = `PostQuitMessage(0)`. So essas duas checagens (sem `NtGlobalFlag`,
`ProcessDebugPort`, `rdtsc`, int3/trap flag: nao achei). Os outros `IsDebuggerPresent` do exe sao CRT (`__invoke_watson`).
- Implicacao: `ReadProcessMemory` e `Wow64SuspendThread` NAO anexam depurador; nao acionam. Anexar x64dbg/Cheat Engine em modo depurador aciona o fechamento em ~35 s.
- UTILIDADE PARA O BOT: nunca usar `DebugActiveProcess`/depurador anexado em conta real; testar RE so com leitura.

### 2.2 Temporizacao / speedhack (OBSERVADO imports; INFERIDO uso)
Relogio global do cliente: `timeGetTime` (stub `0x9F26F0`), `QueryPerformanceCounter`, `GetTickCount`. `s2c_update_server_time (0x3FE, handler 766CF0)` so grava
`server_time` em `[gc+8]` e o `timeGetTime` local em `[gc+0x10]` (pareamento); NAO achei verificacao de deriva local nem envio de relogio de volta nesse handler.
O servidor pode medir cadencia dos pacotes do cliente. Cliente nao se defende de speedhack por si.
- UTILIDADE PARA O BOT: nao alterar clock/velocidade; tempos do bot devem ser reais (ja e a regra do projeto).

### 2.3 Contador de entrada / `cev_ard` (OBSERVADO; NOVO detalhe)
`CGSAntiRobotClt` (`anti_robot_client.cpp`) + historico de operacoes do usuario (`84CC40`: lista de ate 31 eventos `{tipo, tempo, x, y, contagem}` e estatistica por tipo).
- Movimento: `74CA70` (OnMouseMove) -> `84CDB0`: se o ultimo evento registrado e de tipo 4..9 e o novo diferir > 10 px em x OU y, chama `84BE30`.
- Tecla: `84D020` (evento tipo 0xE) chama `84BE30` quando a busca no historico acha primeiro um evento 0xF (nao um 0..9, mouse).
- `84BE30`: incrementa `[obj+0x10]`; ao chegar a exatamente 15: se `[obj+0x14]==0` envia `cev_ard(1)` (`8F01D0` -> `A71B80(0,0x1079D30,0x69,1)`) e grava o instante; se ja enviou
  e passaram mais de 600 unidades do relogio `0x117B2C8`, zera. Contador so reinicia nesse caso (nao decai com o tempo). Unidade de 600 e janela exata: DESCONHECIDOS.
- Consumo no servidor: DESCONHECIDO. INFERIDO: sinal de "entrada nao-humana" (movimentos teleportados ou muitas teclas sem mouse).
- UTILIDADE PARA O BOT: o padrao do `_prime_cursor` (WM_MOUSEMOVE a cada clique para pontos distantes) e teclas sem mouse sao exatamente o que o contador mede. O sinal e
  fraco sozinho (humano tambem salta), mas e um dos poucos que o cliente envia por conta propria. Medir ao vivo (log de rede) se `cev_ard` sai com o bot; se sair, avaliar
  trajetoria curta ou eliminar o prime nao-necessario. NAO implementar sem medir.

### 2.4 Anti-robo por pergunta (OBSERVADO, ver rede3 secao 4)
Fluxo ja documentado: `sev_ar_ask(484)` -> `8F0070` -> janela `frmAntiRobotEx` -> resposta so por clique do usuario (`uiAntiRobotAnswer`, 1..4, `cev_ar_answer(480)`),
bloqueio `sev_ar_lock_user(482)`. Constantes inferidas: AskInterval 15/60..30/60, AnswerTimeLimit 180..300, MaxAskCount 3. Se o servidor oficial liga: DESCONHECIDO.
Gatilhos de desconexao/ban: o cliente nao decide; o servidor pode mandar `sys_close_reason (0x3)` (string, evento local `SystemCloseReason`) antes de derrubar.
- UTILIDADE PARA O BOT: pausar e avisar ao detectar `frmAntiRobotEx` visivel (item 5 da SINTESE); nunca responder sozinho (ja decidido).

## 3. Comandos do servidor para inspecionar o PC (NOVO)

### 3.1 `s2c_shell_command` (game_system, msg 0x2A) - handler `0x808170` (OBSERVADO)
Registrado em `0080A170` (`FUN_004551B0(0x2A, ..., FUN_00808170, "s2c_shell_command")`, mesma tabela de `s2c_stall_state_changed` etc.). Le do pacote
`[u16 n args][strings]`, o primeiro e o NOME do comando. Comandos presentes (strings `0xEBA5C0..`, `0xEA98A8`, `0xEA342C`):

| comando | faz (OBSERVADO) | resultado |
|---|---|---|
| `ps` | `CreateToolhelp32Snapshot(2)`/`Process32*` + `OpenProcess(0x10)`/`Module32*` por processo; filtra pelos argumentos (substring do nome via `8F49C0`); anexa PID, nome, caminho; termina com `#rTotal count is N` | texto |
| `ws` | `EnumWindows` (`8F3D70/8F3DA0`) + `GetWindowText`/`GetClassName`/`GetWindowThreadProcessId` (resolvida por nome ofuscado); lista janelas top-level (titulo, classe, PID) | texto |
| `ls` | lista arquivos do diretorio dado (`/*.*`) | texto |
| `info` | MAC (`Mac : ...`) e IP (` IP : ...`) do adaptador (`GetAdaptersAddresses`) | texto |
| `echo` | devolve o proprio texto | texto |

Saida: o texto e preparado e **enviado ao servidor**: `00455200` monta o cabecalho (`u16 1` = game_system, `u8 [sys+0xF0]`, `u16 0x67`), o corpo e cifrado com **AES-128**
(`5EBEE0`: Rijndael, chave estatica de 16 bytes no proprio exe `B2 E6 89 C6 1B A7 50 C7 2B D8 8B 77 4E AA 1E F5`, bloco 16) e compactado/preenchido por `5ED510`
(buffer `0x114CD68`, max 63.999 bytes), gravado por `9FA070` (u16 comprimento + bytes) e enviado (`74C160` -> `74D040`). Obs.: o resultado tambem aparece em texto no chat local
(linhas `#r...`), INFERIDO pelas chamadas de UI. Quem manda o comando e quando: DESCONHECIDO (GM ou regra automatica do servidor).
Os nomes das APIs usadas (`CreateToolhelp32Snapshot`, `Process32First/Next`, `Module32First/Next`, `Thread32First/Next`, `OpenProcess`, `OpenThread`,
`ReadProcessMemory`, `FindWindowA/ExA`, `GetWindowThreadProcessId`, `SendMessageA`, `VirtualAllocEx`, `VirtualFreeEx`, DLLs `kernel32`/`user32`)
estao cifrados no exe por uma substituicao de byte (tabela `0x103C768`, decodificada em `0x8F4370`; decodificacao em `scripts/deteccao_strings.py`).
Isso explica por que `strings` nao os mostra e que o import estatico (`imports.tsv`) NAO inclui Toolhelp/`OpenProcess`.
- UTILIDADE PARA O BOT: e o vetor de deteccao mais concreto. `ps` entrega o nome do processo do bot (`python.exe`/`pythonw.exe`) e o titulo/classe da janela do bot em `ws`.
  Mitigar sem tocar no jogo: nomes de processo e titulos de janela neutros (renomear o executavel do interpretador/launcher, titulo do app sem "Bot"). O servidor pode ver
  tambem as pastas (`ls`), entao evitar lixo do bot dentro da pasta do jogo (a pasta `Descobertas/` desta RE fica DENTRO de `TalismanOnline/`: ver 6, ponto 3).

### 3.2 `s2c_gamesys_data_script (0x3FC)` e `smpm.dat` (OBSERVADO; ver rede3 2)
Sem blob: nao existe `misc\smpm.dat` no disco. Cadeia: Lua `"buffer"` carregado por `luaL_loadbuffer`, `8FC880` registra a API, `BB7E30` executa, byte opcional grava o mesmo blob
em `misc\smpm.dat` e chama `8F9DE0` (`LoadLibraryA` + exports `S` e `C`). Responde `0x40D`. A contradicao Lua x DLL do `smpm.dat` segue DESCONHECIDA. `s2c_run_dll (0x3F6)` esta neutralizado
(handler `766960` retorna 0). Opcao local adicional: a chave `ClientInitDLL` em `config.ini` (secao `0xE90E2C`) faz o cliente chamar `LoadLibrary` e `tz_exec1` (`0x751FA0`);
no `config.ini` desta instalacao a chave nao esta presente (so verifiquei as chaves `ClientInitDLL`/`dll`, nao li credenciais).

### 3.3 API Lua do script do servidor: 57 funcoes, nao 32 (NOVO; corrige rede3 2.1)
`8FC880` registra 32 (X1,X2,D1..D12,C1..C4,P0..P9,Pa,Pb,F1,F2 etc., ja listadas) e, no fim, chama `8FD630` que registra **mais 25**: `A1..A20`, `S1`(8F5270), `R1..R4`.
Nomes e ponteiros extraidos de `008FD630.c` + strings em `0xEC9A54..0xEC99F8`. Funcao -> o que faz (por callees; INFERIDO onde marcado):

| nome | stub | efeito |
|---|---|---|
| A1, A2 | 8F8E30, 8F9070 | `CreateThread` (pilha 0x800) rodando 8F8C80/8F8ED0 -> varredura de **processos+modulos** (`8F7970`/`8F7BF0` -> `8F38D0`: Toolhelp + `OpenProcess(0x1F0FFF)` + Module32); parametro = string de filtro |
| A3, A4 | 8F8030, 8F8280 | thread -> `8F72F0`/`8F7490` -> `8F3D70` (`EnumWindows`: titulo, classe, PID) |
| A5, A6 | 8F84D0, 8F8720 | thread -> `8F7630`/`8F77D0` -> `8F3DA0` (`EnumWindows` com filtro por PID proprio) |
| A7, A8 | 8F92C0, 8F9500 | thread -> `8F87C0`/`8F89F0` -> `8F3F70` (`Module32First/Next` de um processo) |
| A9 | 8F5290 -> 8F0D30 | enumera threads do proprio processo (`Thread32` + `OpenThread(0x1F03FF)`) |
| A10 | 8F5480 | **anti-debug sob demanda**: `IsDebuggerPresent` OU `CheckRemoteDebuggerPresent` |
| A11 | 8F5F00 | MAC/IP (mesmos helpers do `info`) |
| A12 | 8F9C80 | thread 8F95A0 -> `8F6990`: para cada processo cujo nome casa, `OpenProcess`, le o cabecalho PE e a **tabela de importacao (IAT, descritores de 0x14 bytes) do processo REMOTO por `ReadProcessMemory`**, compara `__stricmp` do nome da DLL importada (e ordinal por bit `0x80000000`). INFERIDO: detecta quem importa/hookeia uma DLL/funcao (ex.: injetores, speedhack). Args "mod@dll@func" quebrados por `@` |
| A13 | 8F63A0 | `8F3680`/`8F61C0`/`8F6270` (estrutura de resultado, nao decodificada) |
| A14, A15 | 8F57E0, 8F5E70 | resultado/estado (nao decodificadas) |
| A16 | 8F5DF0 -> 8F5000 | varredura de processos (Toolhelp + `ReadProcessMemory`), parte do mesmo grupo de A12 |
| A17..A20 | 8F52A0, 8F52B0, 8F52C0, 8F5740 | A20 = coleta versao do Windows (`8F4AD0`: `GetVersionExA`, `GetNativeSystemInfo`, `GetProductInfo`, `GetSystemMetrics(0x59)`) e grava texto no buffer de resultado; A17..A19 getters |
| S1 | 8F5270 | stub |
| R1..R4 | 8F56F0, 8F5700, 8F5730, 8F5FF0 | leitura do buffer de resultado compartilhado `DAT_01173DE8` (tipo +0, texto +0x3FC, inteiro +0x5FC) |

Padrao: o Lua lanca A* (assincrono, em thread), faz poll com R*, escreve o resultado no pacote com P* e envia (resposta `0x40D`). INFERIDO. Todos os caminhos exigem o servidor ter mandado o script.
Com D1..D3/D6..D8 o script tambem le/escreve memoria PROPRIA do cliente (OBSERVADO; rede3) e com X2/`GetProcAddress` resolve qualquer API (OBSERVADO), logo qualquer verificacao nova
cabe no script sem mudar o exe.
- UTILIDADE PARA O BOT: o servidor pode, por script, (a) listar processos/janelas, (b) saber se ha DLL/hook importado em processos, (c) ler a memoria e CRC do proprio cliente
  (integridade) e (d) conferir se o debug esta ligado. O bot NAO escreve na memoria do jogo (regra do projeto), entao a checagem de integridade deve passar; uma DLL injetada seria visivel por (b).
  O projeto (sem DLL, sem hook de `GetCursorPos`) esta no cenario de menor visibilidade. Manter assim.

### 3.4 `help_rd.xml` (script Lua LOCAL do exe) (NOVO)
Entrada do `data.evp` `local\common\help\help_rd.xml` (9.798 bytes, extraida em `dados/pacote/arquivos/local/common/help/`), na verdade bytecode Lua 5.0 customizado
(assinatura `1B 77 70 73`, nome do chunk `@purism.inc`, `SIZE_OP=6 A=8 B=9 C=9`). Carregado em `8FB020` (disfarcado de `.xml`), ligado a um objeto com os callbacks C++
`S1..S6`, `P0..P10`, `Z1..Z3`, `OnS`, `arct`, `LP` (nomes em `0xEC98D8..0xEC9948`). Conteudo (desmontagem `help_rd_dis.txt`): 294 instrucoes no principal, tabela de 256 constantes numericas, globais
`rd, c0, c1, c2, T2, I, W, R, T, S` e 10 funcoes (`ext`, `ls`, `rs`, `a`, `x` = aritmetica de bits; chamadas a `P0..P10`, `S1..S6`, `Z1..Z3`). INFERIDO: biblioteca de
codificacao/assinatura de pacote (o Lua 5.0 nao tem operadores de bit). Os eventos `0x410` (`user_move_to`, `user_tt`) passam por `8FA5D0` (`"uuuu:"`) para esse Lua antes de sair: o servidor
recebe uma amostra assinada do movimento/mira. O corpo exato nao foi decodificado (formato de opcodes custom).
- UTILIDADE PARA O BOT: o bot nao injeta pacotes, so aciona o cliente; a assinatura/ofuscacao e feita pelo proprio cliente, logo e genuina. Qualquer plano de cliente de rede alternativo
  (nao proposto) teria de replicar isso.

## 4. Integridade de arquivos e memoria
- OBSERVADO: nenhuma rotina propria do cliente faz checksum de arquivo/memoria por conta propria (nao achei `CryptHash`/`WinVerifyTrust`; `CRC32` existe so como API do Lua: C1..C4 e D11).
  O `ls` do shell permite o servidor conferir pastas e nomes; leitura/CRC de regioes de memoria so via Lua do servidor (D1..D3, C*).
- OBSERVADO: `game.exe` obrigatorio (`CreateProcessA` em `0x758792`, mensagem `Please run [game.exe]`); `game.ver` (versao 6403) lido na inicializacao.
- DESCONHECIDO: o que o `game.exe`/`repairwin.exe` verificam (nao analisados aqui).
- `netmsg.dll`: carregada da memoria (`LoadPbDllFromMemory`, `0x77A4A0`: manual map de PE, mensagem `Can't find required Dll`); nao existe em disco; origem do blob DESCONHECIDA. Nome sugere biblioteca de mensagens/protocolo, nao anti-cheat (INFERIDO).
- UTILIDADE PARA O BOT: pasta do jogo e conferivel por `ls`; arquivos do bot/RE nunca devem ficar dentro de `TalismanOnline/`.

## 5. O que o cliente envia ao servidor sobre o PC (estrutura e frequencia)
| item | quando | conteudo | rotulo |
|---|---|---|---|
| `cev_ard(1)` | evento (contador chega a 15), no max. 1 por janela de ~600 unidades | inteiro 1 | OBSERVADO |
| resultado do `s2c_shell_command` | so quando o servidor pede | texto de `ps`/`ws`/`ls`/`info`, AES-128 com chave fixa | OBSERVADO |
| respostas do Lua do `0x3FC` | quando o script manda (`0x40D` e outros) | definido pelo script, DESCONHECIDO | OBSERVADO (canal) |
| `sendGhttp (0x40A)` | a cada envio, +u32 extra a cada 30 | texto do GHTTP (ja usado pelo bot) | OBSERVADO |
| amostras de movimento/mira (`0x410`) | por `user_move_to`/`user_tt` | `uuuu:` pelo Lua local `help_rd.xml` | INFERIDO |
| keepalive (0x0D eco, update_server_time) | ~30 s | contadores de rede | OBSERVADO (rede2) |
Nao ha evidencia de envio automatico de lista de processos, hardware ou hash de arquivo no login. O cabecalho de log local (`9F7100`: GetComputerName, memoria, registro) vai para arquivo local (INFERIDO).

## 6. Pendencias e como fechar (somente estatico ou a pedido do usuario)
1. Decodificar os opcodes custom de `help_rd.xml` (formato `wps` diferente do Lua 5.0 padrao: constantes marcadas por tipo). Util para saber exatamente o que se assina.
2. Rastrear consumidores de `CKeyboard/CMouse` (DirectInput) e confirmar se algum estado DI e comparado com `WM_KEYDOWN`/`WM_MOUSEMOVE` (hoje DESCONHECIDO).
3. Ao vivo (nao fazer sem ordem): capturar o trafego com `0x3FC`, `0x410`, `cev_ard` e `s2c_shell_command` para ver se o servidor oficial usa essas vias. Sem isso, o risco do servidor chamar `ps` e HIPOTESE.
4. Confirmar a unidade do relogio `0x117B2C8/0x117B2CC` (600 do contador).
5. Achado lateral: esta pasta de RE (`TalismanOnline\Descobertas\`, com `bin/client.exe` e dumps) esta DENTRO da pasta do jogo. O `ls` do `s2c_shell_command`
   e os `FindFirstFile` do cliente a veem. Recomendacao ao usuario: mover `Descobertas/` para fora de `TalismanOnline/` antes de qualquer sessao com contas reais (nao movi: fora do meu escopo).

## 7. Artefatos desta frente
`scripts/deteccao_iat.py`, `scripts/deteccao_strings.py`, `scripts/deteccao_lua50.py`; `dados/deteccao/iat_sitios.txt`, `strings_decodificadas.txt`, `help_rd_dis.txt`;
decompilados novos em `dados/c/` (008F38D0, 008F3BD0, 008F3D70, 008F3DA0, 008F3F70, 008F4AD0, 008F5000, 008F5650, 008F6990, 008F95A0, 00808170, 0080A170, 008FD630, 0084CC40, 00B33940, entre outros).
