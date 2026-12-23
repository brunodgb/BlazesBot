# Pasta do jogo: arquivos, launcher, atualizador e configuração (21/12/2026)

Frente `arquivos`. Somente leitura e análise estática. Não li nem hasheei `accounts.json`
nem nada em `misc\account\` (só contagem). Marcação: OBSERVADO (visto no arquivo/código),
INFERIDO (conclusão sobre o que foi visto), DESCONHECIDO (não achado).
Ferramentas novas: `scripts/arquivos_*.py` (`_pe` cabeçalhos, `_dis` desmontagem de qualquer exe da pasta,
`_evp` abre o `ucfile.evp`, `_ini` extrai os .ini de dentro do `data.evp`, `_inv` inventário com hash).
Saídas em `dados/arquivos/` (`inventario.tsv`, `pe_dump.txt`, `ini/`, `ucfile/`).

## 1. Inventário da pasta `C:\Program Files (x86)\TalismanOnline`

OBSERVADO (`dados/arquivos/inventario.tsv`, com sha256 de todos exceto credenciais):

| arquivo | tamanho | data | o que é |
|---|---|---|---|
| `client.exe` | 13.127.680 | 30/07/2026 | cliente do jogo, ver.6403, sha256 `91b90127...bbd8` (patch LAA aplicado) |
| `client.exe.antes-do-laa` | 13.127.680 | 30/07/2026 | cópia pré-patch, sha256 `12b71f4a...2935`; difere só em flag LAA e carimbos (ver `inventario.md`) |
| `data.evp` | 1.611.066.876 (1536,4 MiB) | 30/07/2026 | pacote de dados (34.356 entradas), sha256 `15dc9786...c59a` |
| `game.exe` | 1.126.400 | 17/09/2019 | **launcher + atualizador** (seção 2) |
| `ucfile.evp` | 249.265 | 17/09/2019 | **ZIP comum** com a interface do launcher (seção 3) |
| `repairwin.exe` | 659.968 | 17/09/2019 | **reparador do `data.evp`** (seção 4) |
| `game.ver` | 9 B | 07/12/2026 | texto `ver.6403\n` |
| `dbghelp.dll` | 1.030.144 | 25/09/2007 | Microsoft DbgHelp 6.6.0007.5 (Debugging Tools 2005) |
| `libiconv2.dll` | 978.432 | 07/06/2008 | GNU libiconv 1.9.2.1747 (gnuwin32) |
| `unins000.exe` / `.dat` | 714.522 / 3.076 | 10/03/2026 | desinstalador Inno Setup |
| `config.ini` (+ `.bak`, `.bak-20261216`) | 675/680/680 | 16-21/12/2026 | opções gráficas/áudio/rede (seção 6) |
| `plano_energia_backup.pow` | 8.192 | 16/12/2026 | hive `regf` de `powercfg /export`: **não é do jogo** (backup de plano de energia do usuário) |
| `local\euramerican\game_special.ini` | 3.887 | 30/07/2026 | regras de servidor/cliente (seção 6.3) |
| `local\euramerican\config\client_user.ini` | 1.507 | 30/07/2026 | padrão de câmera e interface (modelo para os de `misc`) |
| `log\update.log` | 226 | 07/12/2026 | log do `game.exe` |
| `misc\account\...` | 60 arquivos, 63.885 B | até 21/12/2026 | por conta/servidor/personagem: `client_user.ini` e `account_key_setting.dat`. NÃO LIDO |
| `screenshots\` | vazia | - | - |
| `Descobertas\` | - | - | material desta RE |

Ausentes (nada a analisar): cache, patches, dumps (`ucdumpflags.txt`, `dumpflags.txt`, `memory_leak.txt`, `upc_dump.txt`,
`ucv2_log.txt`, `file_log_clt.txt`), shaders, `netmsg.dll`, `bls_engine.ini`, `local\data_setting.ini`. OBSERVADO que não existem em disco.
Dentro do `data.evp` há `client_engine.ini`, `client_game.ini`, `local\local_and_language.ini`, `misc\default_key_setting.dat`, `misc\virtual_key.dat`
(lista `dados/tabelas/textos/_evp_lista.tsv`); nenhum `.exe`/`.dll` dentro dele.

Correção ao `inventario.md`: o cabeçalho do `data.evp` é `525c17a6a7cfbcd75412ecd069d4b72c389` (35 caracteres hex), `0x00`, u32 `0x1000`,
`NORMAL_PACK_TYPE`. A grafia `5c3217a6...` ali estava trocada. A mesma constante está gravada no `game.exe` (`0x4FB474`) e no `repairwin.exe`:
é o identificador do formato "normal pack" (OBSERVADO).

## 2. `game.exe` (launcher e atualizador)

PE32 GUI, linker 8.0 (VS2005), carimbo 18/06/2014 (o arquivo é de 2019), sha256 `ec64d3a0...7325`, checksum PE válido, sem assinatura digital,
sem TLS, DllCharacteristics 0 (sem ASLR/DEP), seção extra `Shared` (0x20 B). PDB: `d:\project\ss\update_sys\bin\game.pdb`. Recursos só chineses
(ícone, menu, diálogo, manifest), sem RCDATA. Imports relevantes: WS2_32 (24), KERNEL32 (`CreateProcessA`, `WinExec`, `CreateMutexA`, `CopyFileA`, `MoveFileA`,
`DeleteFileA`, `VirtualProtect/Alloc`), ADVAPI32 (registro), SHELL32 (`ShellExecuteA`), OLE32/OLEAUT32 (navegador embutido para `ShowWeb`). OBSERVADO.
Usa o mesmo motor "Evolution" do client (`ev_*`, Lua 5.0, zlib 1.1.4, unzip 1.01, libjpeg, Visual Leak Detector, `dbghelp.dll`).

### 2.1 O que faz (OBSERVADO por strings e desmontagem)

1. Abre a janela 640x480 do launcher, scripteada em Lua pelo `ucfile.evp\render.lua` (seção 3).
2. Exclusão mútua: `CreateMutexA` em `0x415532`; se já existe (`GetLastError == 0xB7`), mostra `msg_exe_already_run`. Também testa a pasta
   (`testwrite.txt` para disco cheio/sem permissão) e o tipo de unidade (CD-ROM, rede, removível geram aviso).
3. Atualiza: conecta ao **servidor de lista** (`Connect to list server '%s'@%s:%d`), baixa a lista de servidores de atualização
   (`Got %d servers`, formato `%d: %s:%d#%d`), compara versão (`msg_compare_version`), conecta no servidor de atualização, baixa a lista de arquivos
   (`get file list`), compara e baixa (`file=%s, cf=%d, tf=%d, cb=%d, tb=%d`: arquivo atual, total de arquivos, bytes atual e total).
   Mensagens de retorno do servidor: versão errada, servidor em manutenção, cheio, IP não permitido, cliente sem permissão
   (`msg_client_permission_err`), idioma diferente (`msg_language_version_err`).
4. Transporte de atualização: o mesmo `EV_NetDeviceStd` do client (`waiting seed timeout`, `seq error packet`, `net packet bit size error`),
   ou seja, TCP com semente e sequência. Também há `GET %s HTTP/1.1` simples (`HttpGet`, `HttpGetRT`) para a página e rotinas Lua.
5. Verifica o `data.evp` (`Check 'data.evp'` / `Finished` no `log\update.log`). Se o pacote estiver corrompido: `msg_res_wrong_wait_please`
   ("pode demorar alguns minutos para recuperar") ou `msg_res_wrong_download_please`.
   O pack carrega versões `mMainContentVersion`/`mSubContentVersion` e tempos de início/fim (`CNormalPack::_ReadPackUserInfo`, mensagens
   `main version info not match` e `time version info not match`).
6. Auto-atualização: copia `game.exe` para `game_new.tmp`/`game_new.exe`, relança com `-copynew` e `-nochecknew`
   (`Copy new Update exe fail!`), troca o arquivo. Há `--dumpinfo`.
7. **Inicia o client.** Dois caminhos, `StartGame_old` (`WinExec` em `0x40C2B2`) e `StartGame` (`CreateProcessA` em `0x40C6A9`):
   monta `client.exe` + linha `;name=<seção>;ip=<ip>;port=<porta>;ra=<endereço de relatório>` mais dois textos de globais (`0x569EC8`, 128 B,
   e `0x569F48`, 512 B; conteúdo DESCONHECIDO, preenchidos por rotinas em `0x40BC90` e `0x40BCB0`).
   O servidor de lista do script do launcher é `loginto.miragame.com:8888` (seção "Genesis", relatório `192.168.1.202`).
   A tela web de login embutida é `http://www.talismanonline.com/client_login.aspx` (`ShowWeb`). Existe linha comentada com outro servidor.
8. Relatório de queda (`report_sender.cpp`): imprime `IP / Port / File / Version / Account / MacAddr / Cmd`, abre o arquivo pedido (`file '%s' cannot found`,
   `size too big`), conecta ao endereço `ra`, envia (`Send file, size=%d`). Usa MD5 (inicialização em `0x46F9A0`, chamado de `0x414C67`, `0x41D573` e `0x45FB86`;
   só o primeiro está ligado ao relatório; o uso dos outros dois é DESCONHECIDO). `GetMAC` usa `iphlpapi!GetAdaptersAddresses`.
9. Registro: lê e grava `SOFTWARE\IFSoft\Ssjx\Settings\` (`InstallPath`, `language`, `local`); o desinstalador remove a mesma chave.
10. Executa `repairwin.exe` pelo Lua (`ExecEx("repairwin.exe", " 1 1800", "")`), toda vez que o launcher abre e o arquivo existe (seção 4).
11. Mecanismo de plugin: APIs Lua `LoadDll`, `LoadPlugin`, `CallAPI1/2`, e um carregador de PE em memória (`LoadPbDllFromMemory`, em `0x4139xx`,
    chama `OnStartGame`/`Shutdown` do módulo). Fonte do blob: `res:` lê recurso tipo `USER`; o `game.exe` não tem esse recurso
    -> INFERIDO inativo nesta build. É o mesmo desenho do `netmsg.dll` carregado em memória pelo client.

### 2.2 Como valida versão e integridade
- Versão: `game.ver` (`ver.6403`) é lido só pelo `client.exe` (`0x752076`, via `fopen`) e usado como string de versão (`version: %s @ %s`, relatório). O
  `game.exe` não referencia `game.ver` por nome: INFERIDO que ele chega como um arquivo comum da lista de atualização. O servidor responde `msg_version_err`,
  `msg_client_version_too_old` etc., então a decisão é do servidor.
- Integridade: constantes de MD5 e CRC32 existem (CRC32 é do zlib/unzip); a comparação arquivo a arquivo contra o servidor NÃO foi traçada: DESCONHECIDO
  se usa MD5, tamanho ou carimbo de tempo. O `data.evp` é checado pelo cabeçalho do pack (versões principal e secundária) e, se falhar, reparado.

UTILIDADE PARA O BOT: o bot já inicia `client.exe ur;name=...;ip=...;port=8888` direto (`supervisor.py:147`), sem passar pelo `game.exe`. Isso funciona porque o
client só exige a chave `ur` (seção 5). Duas consequências: (a) nenhuma checagem de atualização roda; se o jogo for atualizado no servidor, a
falha aparece só como `msg_client_version_err` na conexão, então vale ler `game.ver` + hash do `client.exe` ao iniciar e avisar; (b) o endereço fixo `54.84.182.198`
do bot pode ficar velho: o launcher usa o nome `loginto.miragame.com` para pegar a lista. Se esse nome resolve hoje para esse IP é DESCONHECIDO
(não consultei rede). Proposta para discutir: resolver o nome no início e cair no IP fixo se falhar.

## 3. `ucfile.evp` (interface do launcher)

OBSERVADO: ZIP comum (assinatura `PK`), 38 entradas sob `ucfile/`: `bg1.jpg`, botões e barra em `.tga`, `message.csv` (3,4 KB), `render.lua` (30 KB, GBK).
Extraí `render.lua` e `message.csv` em `dados/arquivos/ucfile/ucfile/`. Conteúdo útil:
- `render.lua`: máquina de estados do launcher (lista de servidores, progresso `GetUpdateStatus` 0..9, botão Entrar -> `StartGame(nome, ip, porta)`),
  `runrepairwin()` (executa `repairwin.exe " 1 1800"` se existir) e `ShowWeb(... client_login.aspx)`. A lista de seções tem uma entrada ativa
  ("Genesis") e uma linha comentada com outra.
- `message.csv`: textos em inglês do launcher e as chaves `local = euramerican`, `language = english`, fonte `Arial`. Mensagens de erro relevantes:
  `msg_client_permission_err` ("Not authorized client"), `msg_not_allow_ip` ("Illegal IP address"), `msg_update_server_is_full`, `msg_server_maintenance`.
  Estas são as respostas que o servidor de atualização/login pode dar a um client que ele não aceita.

UTILIDADE PARA O BOT: os textos são o catálogo de motivos de recusa na fase de atualização; se uma conta cair com "IP não permitido" ou
"client sem permissão", o rótulo vem desta tabela (o relatório de queda do bot pode usá-la).

## 4. `repairwin.exe` (reparo do `data.evp`)

PE32 GUI, VS2010 (MSVCR100/MSVCP100), carimbo 24/07/2019, sha256 `63e48137...d851`, **com ASLR e DEP** (DllCharacteristics 0x8140), sem assinatura.
Lê `data.evp`, reconstrói a tabela de arquivos e grava `redata.evp`, depois `rename` por cima do original; janela "Repairing data.evp (%d/%d)", fim com
caixa "Repair Success". Usa `CNormalPack::_Repair_101` da mesma biblioteca de pack do launcher. OBSERVADO (`0x401040..0x401670`).

Argumentos (OBSERVADO em `0x401044..0x4010BB`): `argv[1]` (inteiro; se diferente de 0 suprime a caixa final), `argv[2]` (limite), `argv[3]` (prefixo de pasta do `data.evp`).
O limite: o programa lê o tamanho do `data.evp` (`_fseeki64` + `_ftelli64`), multiplica duas vezes por `0.0009765625` (1/1024) e compara com `argv[2]`.
INFERIDO: o tamanho em MiB; só repara se for **maior que 1800 MiB**. Hoje o arquivo tem 1536,4 MiB, então o `repairwin` sai na hora com sucesso (`mov eax,1`).
Tem rede (classes `EV_Net*`, `connect`) e `GetComputerNameA`/`GetUserNameA`, mas isso vem da biblioteca linkada; não achei chamada de rede
no fluxo de reparo (INFERIDO morto). `_popen` idem (biblioteca).

UTILIDADE PARA O BOT: se uma atualização futura levar o `data.evp` acima de 1800 MiB, o launcher o reescreve. O bot lê o pacote por deslocamentos
(`blazesbot/core/grade_andavel.py`): reescrita muda os deslocamentos e o tamanho. Sugestão: chave de cache baseada em tamanho + mtime + hash do cabeçalho, e
nunca executar `game.exe` na máquina do bot sem saber disso. Risco registrado, sem efeito hoje.

## 5. Como o `client.exe` é iniciado (OBSERVADO)

- `client.exe` consulta a linha de comando por pares separados por `;` (`ev_text_util.cpp`, busca em `0xA2FE60`). Em `0x758818` pede a chave **`ur`**:
  se ela não existe, chama `0x758730`, que faz `CreateProcessA("game.exe")` (`0x758792`) e, se falhar, mostra "Please run [game.exe]". Ou seja, `ur` é o
  atestado de que o launcher o chamou. Significado do nome: DESCONHECIDO.
- Em seguida lê `ra` (`0xEB0254`, padrão `127.0.0.1`, é o endereço de relatório), usa `client_engine.ini` e `data.evp`, `EvScriptMgr`, `-showversion`
  (imprime `version: %s @ %s`) e `console` (abre console, `AllocConsole`). `name=`, `ip=`, `port=` são consumidas depois (rotina não localizada: INFERIDO pela
  gramática do launcher e porque o bot as usa com sucesso).
- `config.ini` `[network] ServerIp/ServerPort` ("localhost", 8888) são lidas (`0xEAEE20/04`), mas a linha de comando do bot informa o IP: qual vence
  é DESCONHECIDO. `Skiplogin` não existe em nenhum dos três executáveis.

UTILIDADE PARA O BOT: o endereço de relatório `ra` padrão é `127.0.0.1` e o launcher manda `192.168.1.202` (rede privada): os relatórios de queda do client
não chegam a servidor externo nos dois casos. O bot pode passar `;ra=127.0.0.1` explicitamente (já é o padrão) e não depende disso. A flag `console` poderia dar uma
saída de depuração do client por conta; não foi testada (ao vivo).

## 6. Configuração que influencia desempenho e comportamento

### 6.1 `config.ini` (cliente grava na saída; um único para a instalação)
`[network]` `ServerIp`, `ServerPort`, `Skiplogin`; `[Graph]` `FullScreen`, `W`/`H` (1024x768), `ColorBits` 32, `Refresh` 300, `TextureLevel`,
`EffectLevel`, `ShadowLevel` (0/0/0 hoje; 2/1/2 em 16/12), `PostEffect`, `ScreenUserCount`=50 / `ScreenUserCount1`=60 (jogadores desenhados),
`CameraLock`, `UiScaleActive`/`UiScaleRate`, `CameraDistance`=450; `[Audio]` `Sound`=1, `Music`=0, `3DSound`; `[User]` `ChatImageTime`, `EscapeCache`, e
três campos de último login (servidor, personagem, conta: o cliente os grava a cada entrada, **por isso `config.ini` é por instalação, não por conta**).
O bot guarda cópias `.bak`; a diferença entre elas é só Texture/Effect/Shadow e esses campos de login. Efeito real de cada chave no FPS: ver
`inventario.md` seção 6 (desmontadas leitura/gravação, A/B ao vivo pendente).

### 6.2 `client_engine.ini` e `client_game.ini` (dentro do `data.evp`, extraídos em `dados/arquivos/ini/`)
- `[base.log] Console=false, File=false, MultiFile=true`; `[script] log=true`: o log do script Lua do client está ligado por padrão (custo de CPU/E-S
  pequeno, mas existe).
- `[graph.device] Framework=CGameClientFrame`, `DynamicLib="device_dx8.dll"`, `IsDynamic=false`: o desenho é D3D8 embutido, não há DLL de vídeo a trocar.
  `[window.main]` é só o padrão 640x480 (substituído pelo `config.ini`).
- `[game system]` lista 41 sistemas do cliente (`CGsSkillClt`, `CGsBattleClt`, `CGSAntiRobotClt`, `CGSRunClt`...). É o mapa nome -> classe usado na RTTI.
- `local\common\config\dead_punish.ini`: multiplicadores de perda ao morrer (`Skill 1/1`, `Auto 2/2`, `PK 5/5`, `Murder 1/1` para Exp/Nimbus).
  `rank.ini`: tetos de ranking (3000 níveis, 100 outros). `local_and_language.ini`: `language=utf8`, `local=euramerican`, `path=euramerican`.

### 6.3 `local\euramerican\game_special.ini` (resumo; ver `inventario.md`)
`LimitLevel=88`, `LimitGodLevel=100`, `PkEnable=true`, `TradeTimeLimit=180` (minutos de vínculo), `ItemCanNotDeleteOrSaleSmithLevel=7`, `ItemCanNotDeleteOrSaleColor=3`,
`ExeSemaphoreName="Weapons of War"`, `MaxExeCount=99999`, perdas por morte (`DeadMax*` 500.000 e 1.000.000), leilão (`ItemMaxPrice=4.000.000.000`, `PointMaxPrice=400.000.000`),
URLs da conta (`registerfirst.aspx`, `purchase.aspx`, `shop.html`, `charm_bonus.html`) e as listas de tabelas divididas por faixa de nível
(`npc_76-80.csv`, `item_30-40.csv`, `item_76-80.csv`, `task_70-75.csv`, `task_desc_76-80.csv`, `model_76-80.csv`, `npc_rebirth_76-80.csv`).

UTILIDADE PARA O BOT: o limite `MaxExeCount=99999` confirma que não há teto de clientes simultâneos no cliente (já usado). A divisão das tabelas por faixa
de nível diz onde procurar quando um ID não aparece em `item.csv` (o resto fica nos `*_76-80.csv`); isso já ajuda os 4.205 itens sem nome do `nomes_faltantes.md`
(vale cruzar, não testei).

### 6.4 `misc\account\<conta>\<servidor>\<personagem>\client_user.ini` (NÃO LIDO)
Estrutura e tamanho (≈1,35 a 1,59 KB) iguais ao modelo `local\euramerican\config\client_user.ini`, que traz câmera (`FOV 45`, `Far 5000`, `RotateX 40`, `MinDistance 80`,
`MaxDistance 450`), `[interface.basic.display]` e `[interface.advanced.floatinfo]` (texto flutuante de combate). `account_key_setting.dat` guarda teclas por conta.
Efeito em FPS/CPU: INFERIDO que `OpenUserFloatFightInfo` e `Use3DHud` mexem no custo de UI; sem medição.

UTILIDADE PARA O BOT: `Use3DHud=false` e floatinfo reduzido são candidatos para PCs fracos (caso do Bob), sem medição. Como esses arquivos são por personagem, uma rotina que
normaliza os `client_user.ini` de todos os personagens (com o jogo fechado) poderia padronizar câmera/HUD. Não implementado; atenção: são arquivos do usuário.

## 7. Bibliotecas soltas

| arquivo | achado | observação |
|---|---|---|
| `dbghelp.dll` 6.6.0007.5 | 204 exports, importa só msvcrt/KERNEL32/ADVAPI32/RPCRT4, sem ASLR | o client importa `dbghelp.dll` estaticamente (10 `Sym*`/`StackWalk`); o Windows resolve primeiro a pasta do exe, então a versão de 2005 daqui vale. Usada pelo coletor de queda (`mdump.cpp`) e pelo Visual Leak Detector. |
| `libiconv2.dll` 1.9.2.1747 | exporta `libiconv`, `libiconv_open`, `locale_charset`... | **nenhum dos três exes (client, game, repairwin) cita `libiconv`**: INFERIDO órfã (instalada pelo Inno junto com os arquivos de sistema). Outros módulos carregados em memória (`netmsg.dll`) não foram achados para confirmar. |
| `unins000.exe` / `.dat` | Inno Setup (`Inno Setup Uninstall Log (b)`), desinstalador de "Talisman Online" | `.dat` lista os arquivos instalados (game.exe, ucfile.evp, client.exe, data.evp, dbghelp.dll, libiconv2.dll, repairwin.exe, game.ver), atalhos de menu e área de trabalho, chaves `Software\IFSoft\Ssjx\Settings` e a de desinstalação `Talisman Online_is1`. `unins000.dat` cita a máquina e o usuário Windows de quem instalou (não reproduzo aqui). |
| `plano_energia_backup.pow` | hive de registro (`regf`) | backup de plano de energia, feito em 16/12; fora do escopo do jogo. |

PE: `game.exe` e `dbghelp.dll` não têm ASLR/DEP; `repairwin.exe` tem. Nenhum dos binários tem assinatura Authenticode (diretório de certificado vazio).

## 8. Pendências (todas precisam de prova ao vivo ou captura)
1. Significado de `ur`, e se `ra` realmente é usado só para relatório (precisa captura de rede ou execução).
2. Gramática exata de `name=`/`ip=`/`port=` no client (rotina que as consome não localizada).
3. Algoritmo de comparação de arquivos do atualizador (MD5, tamanho ou data) e formato do pacote de lista de arquivos.
4. Conteúdo dos dois buffers do `game.exe` anexados à linha de comando do client (`0x569EC8`, `0x569F48`).
5. Se `loginto.miragame.com` resolve para o IP fixo do bot hoje (consulta de DNS; não feita).
6. Efeito em FPS de `EffectLevel`, `PostEffect`, `DynamicModelDistance`/`ScreenModelDistance` e dos campos de `client_user.ini` (A/B ao vivo).
7. Quem consome `0x41D573` e `0x45FB86` (MD5) no `game.exe`.
