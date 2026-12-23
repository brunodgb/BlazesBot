# Inventário estático do client.exe (ver.6403) — 21/12/2026

Alvo: `bin/client.exe` (cópia idêntica de `..\client.exe`, `cmp` = 0 diferenças).
Ferramentas novas em `scripts/`: `inventario_pe.py` (saída em `dados/inventario_pe.txt`),
`inventario_strings.py` (`dados/strings_todas.tsv`, 44.171 strings ASCII/UTF-16 com VA e seção),
`inventario_iat.py` (VA da IAT por import em `dados/iat.tsv`; com nomes, lista os usuários de `FF 15/FF 25`),
`inventario_evp_probe.py`. Listas derivadas: `dados/fontes_cpp.txt` (139 .cpp/.h do build),
`dados/nomes_de_pacotes_e_eventos.tsv` (243), `dados/nomes_de_eventos_sev_cev.tsv` (602).
REA 4.0.1: só tem `inspect-signature`/managed para PE; nada além do pefile para PE32 nativo
(o provider Ghidra recusa PE 32 bits no Windows, como já anotado). Tudo abaixo é pefile + capstone.

## 1. Cabeçalho e seções (OBSERVADO)

- PE32, machine 0x14C, subsystem GUI (2), linker 8.0 (VS2005, build 50727 no Rich header; alguns objetos de CRT/libs de toolchains mais velhas: prod 9178/9210/8444/4035).
- Characteristics 0x123 = EXE + 32 bits + **LARGE_ADDRESS_AWARE** (0x20). `client.exe.antes-do-laa` difere só em: flag LAA (offset 0x136), timestamp do PE (0x128), timestamp do diretório de debug (0xA8A144) e a string de data de build em `0xEB02B2` (`2026/07/23 16:00:05` no original, `2026/08/25 16:29:52` no atual). Conclusão INFERIDA: o patcher de LAA recarimba as datas; o carimbo do PE (25/08/2026) não é a data real de build.
- DllCharacteristics = 0: **sem ASLR, sem DEP/NX opt-in, sem SafeSEH**; sem load config, sem TLS, sem exports. (Por isso os VAs são estáveis.)
- Stack reserve 1 MiB / commit 4 KiB. Entry point `0xADEFA4` (CRT).
- Seções (VA, tamanho virtual): `.text` 0x401000 (0xA85FD4, entropia 6,49), `.rdata` 0xE87000 (0x1986A4), `.data` 0x1020000 (0x2D0685), `.data1` 0x12F1000 (0x8E0), `.rsrc` 0x12F2000 (0x27DF8). Sem packer (entropias normais, imports presentes).
- PDB: `D:\autobuild\clt275\versions\2.75\data\bin\client.pdb` — build "clt275" (cliente 2.75). Há 139 caminhos de fonte (`dados/fontes_cpp.txt`): módulos `game_ss\game_client\{anti,present,gs_ui,ui,gs_*}`, `game_ss\shared\{gs_item,gs_skill,gs_battle,object,res,event,...}` e `engine\{evolution,ui}`.

## 2. Imports (OBSERVADO; 335 funções em 14 DLLs)

| DLL | uso |
|---|---|
| WS2_32 (27) | sockets BSD: socket/connect/send/recv/select/sendto/recvfrom/ioctlsocket/gethostbyname/bind/listen/accept (cliente TCP+UDP, sem WSA async) |
| d3d8.dll (`Direct3DCreate8`, só 1 uso em `0xB283C4`) | Direct3D 8 — o desenho é D3D8, não D3D9 |
| DDRAW (`DirectDrawCreateEx` em `0xD48C94`), DSOUND (#11 = DirectSoundCreate), DINPUT8 (`DirectInput8Create` em `0xDB4970`), WINMM (mmio*, `timeGetTime`) | vídeo auxiliar, áudio, entrada, relógio |
| dbghelp.dll (10 Sym*/StackWalk) | caixa preta de queda (módulo `mdump.cpp`) |
| IMM32 (6) | IME |
| USER32 (77) | `GetCursorPos/SetCursorPos/ClipCursor`, clipboard, `ChangeDisplaySettingsA`, `EnumWindows`/`EnumChildWindows`/`GetWindowTextA`/`GetClassNameA`/`FindWindowA` |
| KERNEL32 (168) | ver abaixo |
| ADVAPI32 (6) | `RegOpenKeyExA/RegQueryValueExA/RegSetValueExA`, `GetUserNameA` |
| SHELL32 | `ShellExecuteA` (abre URL), `ExtractIconA` |
| GDI32 (27) | fontes (`AddFontMemResourceEx`), DIB |

Não importa `timeBeginPeriod` (já sabido no bot), nem `CreateMutex` (a trava de instância é por **semáforo**: `CreateSemaphoreA`/`ReleaseSemaphore`; nome em `game_special.ini`: `ExeSemaphoreName = "Weapons of War"`, `MaxExeCount = 99999` — sem limite prático de clientes).

APIs de "sistema/segurança" e seus usuários reais (VA da instrução `call [IAT]`; os `jmp` em `0xA9C090..0xA9C300` são só os thunks de import do compilador, não lógica):

| API | usuários |
|---|---|
| `ReadProcessMemory` | `0x75BE0B` |
| `SuspendThread`/`GetThreadContext`/`ResumeThread` | `0x75C181`/`0x75C1A3`/`0x75C1D1` (+ `0xA91352`/`0xA913A2` suspend/resume em outra rotina) |
| `TerminateThread` | `0x75CD42`, `0xA9144C` |
| `CreateProcessA` | `0x758792` (confere `game.exe`), `0x75B91B`, `0xD77B36` |
| `IsDebuggerPresent` | `0xAD9CD8`, `0xAE8245`, `0xD72A66` (tratadores de exceção/CRT) |
| `SetUnhandledExceptionFilter` | `0x75B86B`, `0x75BD54`, `0xAD9CE2`, `0xAE04AB`, `0xAE825A`, `0xAF291B` |
| `EnumWindows`/`EnumChildWindows`/`GetWindowTextA`/`GetClassNameA` | `0x8F3C51..0x8F5D53`, `0x8F5302` (região `0x8F3Cxx`-`0x8F5Dxx`, mesma onde há muitos `GetProcAddress` e `CreateThread` seguidos: parece módulo de plugin/segurança; INFERIDO, não desmontado) |
| `GetComputerNameA`/`GetUserNameA`/`GetSystemDirectoryA`/`GetLogicalDriveStringsA`/`GetDriveTypeA` | `0x9F57D6`, `0x9F581E`, `0xA32DF9`/`0xA32584`, `0x9F2FCB`, `0xA32B53`, `0xAE0B85..0xAF47F7` (impressão digital da máquina / log; INFERIDO) |
| `SetCursorPos` | `0x80F6AD`, `0x81AE68` (o PRÓPRIO cliente move o cursor) |
| `ClipCursor` | `0xB34608`, `0xB35B1C`, `0xD72CFA` |
| `Sleep` | `0x9F2875` (invólucro usado pelo laço de quadro, já no bot), `0xAE362F..0xAE375A` (5 usos), `0xB36771`, `0xA9DA79` |
| `GetKeyState` | 13 usos (`0x74CA31`, `0x7A3C25`, `0x88DFB7`, `0xB1849D`, `0xB184B8`, `0xBD553C`, ...) |

Rotina de fim/queda no cliente em `0xD72A5A..0xD72E08` (INFERIDO pelo conjunto: `TerminateProcess`, `IsDebuggerPresent`, `ChangeDisplaySettingsA`, `SetWindowPos`, `ClipCursor`, `FindWindowA`, `RegSetValueExA`, `CreateProcessA`, `mmioOpenA`): tratador de erro fatal que restaura tela/cursor, grava no registro e sobe processo (provável reporte de queda).

## 3. Recursos (OBSERVADO)

Só chineses (lang 2052) e uma manifest: 28 cursores/ícones (tipo 1, 98 KB), 20 tipo 3 (ícones), 1 tipo 4/5/6/9, 28 grupos tipo 12, 5 tipo 14, manifest (tipo 24, 146 B, lang 1033). **Nenhum RCDATA / DLL embutida / dado de jogo** nos recursos. Sem VERSIONINFO.

## 4. Bibliotecas e toolchain (OBSERVADO por string; versão "provável" se marcada)

| item | prova |
|---|---|
| **Lua 5.0** | `$Lua: Lua 5.0 Copyright (C) 1994-2003 Tecgraf, PUC-Rio $` (`0xF2B9F0`) — Lua 5.0, NÃO 5.1 (sem `...`/`select`/`#`, com `table.getn`, `string.gfind`, `arg` implícito). Isto limita o código das receitas Lua do bot |
| zlib **1.1.4** | `deflate 1.1.4 ... 1995-2002` (`0xF184F0`), `inflate 1.1.4` (`0xF191B8`) |
| **mpg123 1.12.3** (MP3) | caminhos `\mpg123\mpg123-1.12.3\src\libmpg123\...` |
| libjpeg IJG (Thomas Lane 1998) | mensagens `Corrupt JPEG data` |
| FreeType | string `Freetype` (`0xF37E5C`) |
| Visual Leak Detector | `ERROR: Visual Leak Detector: Unable to load dbghelp.dll.` (`0xEDAB88`) — o build é de debug-assist; `memory_leak.txt`, `memorydump.txt` |
| LZO / Ogg | símbolos RTTI `VCLzoArithmetic*`/`VCZlibArithmetic*` (ESTADO.md); assinatura `OggS` em `0xDBF681` |
| STL | MSVC 2005 (RTTI `std::`), não STLport |

O motor chama-se "Evolution" (`engine\evolution\sdk`, prefixos `ev_`, `Ev*`), UI própria (`EvUi*`, XML), scripts Lua.

## 5. Arquivos que o cliente procura (strings; OBSERVADO)

Na pasta do jogo (fora do .evp): `game.exe` (o cliente SE RECUSA a iniciar sem ele: em `0x758780` faz `CreateProcessA("game.exe")` e, se falhar, mostra `Please run [game.exe]`; ver `-showversion`/`console` na linha de comando em `0x758AF9`/`0x758B12`: `console` chama `AllocConsole` em `0x9F7752`/`0x9F8AA6`), `game.ver`, `data.evp`, `config.ini`, `client_engine.ini`, `client_game.ini`, `bls_engine.ini`, `game_special.ini`, `config\client_user.ini`, `config\client_user_common.ini`, `local\data_setting.ini`, `local\local_and_language.ini`, `misc\virtual_key.dat`, `misc\default_key_setting.dat`, `account_key_setting.dat`, `role_key_setting.dat`, `ucdumpflags.txt`, `dumpflags.txt`, `log/%s%s_%02d%02d%02d_%02d%02d%02d.log`, `file_log_clt.txt`, `netmsg.dll` (carregada da memória: `LoadPbDllFromMemory`, `Startup/Shutdown/SetUserID`, `dll_mem.cpp`; INFERIDO: módulo anti-trapaça "Pb"; de onde vem o blob não foi achado nos recursos), `psapi.dll`, `iphlpapi.dll`.

**Tabelas no `data.evp`** (caminhos relativos, ~120): `table/*.csv` (dungeon, ectype, scenes, map_zone, map_continent, npc_shop, pet, ride, title, lineup, itemsuit, item_refine, gift_bag, traffic_autowalk, traffic_line, traffic_station, weaponmirage, ui, ...), `bus_dots.csv`, `bus_path.csv`, `bus_station.csv`, `exp.csv`, `god_exp.csv`, `dead_punish.csv`, `good_item_drop.csv`, `item_drop_class.csv`, `item_drop_color.csv`, `banned_chat_and_name.csv`, `IpSpecial.csv`, `message*.csv`, mais binárias `item.dat`, `skill.dat`, `npc.dat`, `npc_rebirth.dat`, `task.dat`, `effect.dat`, `model.dat`, `path.dat`, `no_path.txt`, `path_node.txt`; e `config/*.lua` (battle, guild, school, anti_robot, stall, murder, insult, dungeon, god, title, concentrate, run, guildwar, pve, consign, fishing, relation, citywar, peach, floorectype, skill, camera, misc, chat, item, global) e `script/stage/*.lua`, `ai/*.lua`, `table/npc.lua`.

Cabeçalho do `data.evp` (OBSERVADO, 1.611.066.876 bytes): começa com 32 caracteres hex ASCII (`5c3217a6a7cfbcd75412ecd069d4b72c389`...), `0x00`, `0x1000` (u32), `NORMAL_PACK_TYPE`, ... — formato é da frente do .evp. `anti_robot.lua`/`traffic_autowalk.csv` NÃO aparecem em texto puro no arquivo: diretório cifrado/comprimido.

## 6. config.ini e opções gráficas (OBSERVADO leitura+escrita desmontadas)

Rotina de gravação em `0x7BDE40..0x7BDFA0` e de leitura em `0x7BE4E0..0x7BE8A0`; chaves (seção `[Graph]`, tipos pela função de leitura): `FullScreen`(bool), `W`/`H`, `ColorBits`, `Refresh` (taxa de atualização, só tem efeito real em tela cheia; INFERIDO), `TextureLevel`, `EffectLevel`, `ShadowLevel`, `PostEffect`(bool), `ScreenUserCount`/`ScreenUserCount1` (limite de jogadores desenhados; min 50/máx 60 em `0x103D274/78`; no bot já mapeado e descartado porque o F12 preso pula o laço), `CameraLock`, `CameraDistance`, `UiScaleActive`, `UiScaleRate`. Chaves LIDAS SÓ SE PRESENTES (não aparecem no `config.ini` atual): `DynamicModelDistance` (lida de outro objeto de config, `0xE90E2C`, `0x7BE5B0`/`0x7BE829`) e `ScreenModelDistance` (`0x7BE5D6`, só lida quando a anterior existe) — distâncias de desenho de modelos; **não testadas**. `Alpha` também é string de chave (sem xref).

Valores do `config.ini` atual: Texture/Effect/Shadow = 0, PostEffect=false, Sound=1, Music=0, 3DSound=true. O `.bak-20261216` tinha 2/1/2. O `config.ini` é UM para a instalação (já registrado em `core/resolucao.py`); o cliente o regrava. Sem setter Lua para `EffectLevel`/`PostEffect` (só `uiVideoSetTextureLevel`, `uiVideoSetShadowLevel`, `...ScreenUserCount`, `...CameraDistance/Lock`, `...Resolution/FullScreen/RefreshRate/ColorDepth`, `...UiScale*`): essas duas só mudam por arquivo, na próxima abertura. `Skiplogin`, `ChatImageTime`, `ServerIp/ServerPort`: `ServerIp/ServerPort` são lidas (`0xEAEE20/04`); `Skiplogin` e `ChatImageTime` NÃO existem como string no exe (vestigiais ou montadas; INFERIDO inertes).

`local/euramerican/game_special.ini` (texto): `LimitLevel=88`, `LimitGodLevel=100`, `PkEnable`, `PkAddPerPerson=150`, `PkRed=151`, `TradeTimeLimit=180`, `ItemCanNotDeleteOrSaleSmithLevel=7`, `ItemCanNotDeleteOrSaleColor=3`, `MaxExeCount=99999`, `ExeSemaphoreName="Weapons of War"`, limites de perda por morte (`DeadMaxExpLose=500000`, ...). `local/.../config/client_user.ini`: câmera (`RotateX`, `Min/MaxDistance`), `[interface.basic.display]` (`ShowName/Level/Blood/Faction/NpcName/NpcBlood/Talk`, `Use3DHud`), `[interface.advanced.floatinfo]` (texto flutuante de combate: `OpenUserFloatFightInfo`, `Combat`, `Effect`, `HitPoint`, `TargetDamage`, ...).

## 7. Nomes de comando e evento (OBSERVADO como string; semântica INFERIDA)

- `ui*` (Lua): 1.043 nomes únicos; o bot já documenta 1.045 (`docs/LUA-DO-CLIENTE.md`), conferido.
- `c2s_*` (39), `s2c_*` (134), `EV_C2S_*` (38), `EV_S2C_*` (32): nomes de comandos cliente->servidor e servidor->cliente do canal "ghttp" (`CGhttpClient::Go`, `ghttp xml`, `ghttp data`, `s2c_ghttp`). `sev_*` (267) = eventos do servidor, `cev_*` (263)/`CEV_*` (72) = eventos do cliente (nomes de comandos que as telas disparam). Lista em `dados/nomes_de_*.tsv`. O bot conhece 4 deles (`c2s_team_*`).
- Mensagens: `msg_*` 710 chaves, `MSG_*` 377 (texto fica nos `message*.csv` do .evp).
- Profilador embutido: `client tick time = %d Timer[%d] World[%d] Present[%d] UI[%d]` (`0xEAED24`, rotina `0x74E9E0..0x74EBC0`): se um tick passa de 100 ms, loga SEMPRE em `log/`; abaixo disso loga só quando bate o recorde guardado em `[0x11444E8]`. Contadores no mesmo trecho: `[0x11444EC]` (índice 0..0x707, volta a 0 e incrementa `[0x114434C]`), `[0x11444F0]`/`[0x1144348]` (idem para ticks lentos), `[0x11444F4]` (ms acumulados mod 1000). INFERIDO: janela de 1.800 ticks. Sem desmontagem completa; semântica de cada contador em aberto.

## 8. Em aberto / para outras frentes

- Formato do `data.evp` e das CSV/`.dat` (frente própria). Ler `config/anti_robot.lua` e `table/traffic_autowalk.csv`, `bus_*.csv`, `ride.csv`, `dungeon.csv` do próprio .evp quando o leitor existir.
- `netmsg.dll`: de onde vem o blob que `LoadPbDllFromMemory` carrega (`0x77A170..0x77A2C2`).
- Efeito real de `EffectLevel`, `PostEffect`, `DynamicModelDistance`, `ScreenModelDistance` no FPS e na CPU: precisa desmontagem do consumidor e A/B ao vivo.
- Rotina de fim/queda em `0xD72A5A..0xD72E08` e módulo `0x8F3Cxx..0x8F5Dxx` (enumeração de janelas + muitos `GetProcAddress`).
