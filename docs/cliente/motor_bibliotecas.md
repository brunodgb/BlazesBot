# Motor e bibliotecas do client.exe (o que não é lógica de jogo)

Data: 22/12/2026. Estático. Tabela: `dados/funcoes/bibliotecas.tsv`. Atribuição por função:
`dados/funcoes/bibliotecas_atribuicao.tsv` (VA, subsistema antigo, biblioteca). Gerador:
`scripts/motor_bibliotecas.py`. `mapa.tsv` e `fichas.tsv` **não** foram alterados.

Marcas: OBS = observado (string, constante, RTTI, nome do FidDB, código lido), INF = inferido,
DESC = desconhecido. As bordas das faixas são INF: saem do primeiro e do último sinal de cada
biblioteca e podem errar por algumas funções.

## 1. Resultado

- 24.634 das 66.725 funções (37%) são bibliotecas de terceiros, CRT ou código gerado pelo compilador.
- **20.125 funções são funclets de exceção (`Unwind@`/`Catch`).** O bloco `0xDDB050..0xE5A480` só tem isso.
  A propagação do `mapa.tsv` os tinha espalhado por `social`, `comercio`, `lua_script` etc.: as
  contagens por subsistema daqueles relatórios estão infladas. (OBS)
- `0xE5A480..0xE87000`: 773 inicializadores/destrutores estáticos. (INF: só 12 das 773 chamam `_atexit` no C, e não achei a tabela do `_initterm` como
  sequência de ponteiros para essa faixa.)
- `desconhecido`: 5.780 para 4.495 (1.285 resolvidas). O resto fica no código do jogo e do motor,
  principalmente `0x481000..0x541000`, onde não há sinal de biblioteca. (DESC)
- Conferência automática: nenhuma faixa de terceiro contém função com vtable RTTI de confiança
  alta fora de `std::`. (OBS)

## 2. Bibliotecas e versões

| biblioteca | versão | onde | prova |
|---|---|---|---|
| MSVC CRT + STL | 8.0 (VS2005, build 50727) | ilhas `A9C317`, `AD94E9`, `D72A6C`, `DD71CE` | Rich header, linker 8.0, FidDB (OBS) |
| Lua | **5.0** | `BB9C60..BD0000` (borda superior INF) | `$Lua: Lua 5.0` F2B9F0; `index2adr` BB9C70 (OBS) |
| zlib | **1.1.4**, três vezes ao todo | motor `A96380`; FreeType `D457C0`; D3DX tem uma **1.1.3** | strings de versão (OBS) |
| LZO | LZO1X | `A83DE0..A844F0` | emulação em `rede3.md` §1 (OBS) |
| libmpg123 | **1.12.3** | `40D400..4258F0` | caminho do fonte em F81EA0 (OBS) |
| libvorbis + libogg | **libVorbis I 20030909** (1.0.1) | `DBF3F0..DD71CE` | F7E530 (OBS); libogg sem versão (DESC) |
| libjpeg IJG | **6b** (jogo) e **6a** (dentro da D3DX) | `D48CA0..D5DC2C`; D3DX | F4D870, F57C60 (OBS) |
| libpng | **1.0.5** (dentro da D3DX) | `D95C0F..D9E400` | D95D42 (OBS) |
| FreeType | 2.x, patch DESC | `D0BF20..D457C0` (com a `EvUiImageImpl` no meio) | parsers BDF/Type1/CFF/TrueType (OBS) |
| D3DX8 (estática) | SDK do DirectX 8 | `D784B9..DB4970` | `D3DX8 Shader Assembler Version 0.91` (OBS) |
| dxerr8 | SDK do DirectX 8 | `DB4970..DBF3F0` | tabela gigante de HRESULT (INF) |
| DEELX (regex) | DESC | instanciada em `B9xxxx` | RTTI `CAlternativeElxT`, `CBufferT` (OBS; o nome DEELX é INF) |
| AES | - | `5EBEC0..5ED4F0` (`CEncrypt01`, jogo) e `CFE5A0..CFFF00` (EvUi) | S-box/Te0 em E96708 e F347D0 (OBS) |
| MD5 | RFC 1321 | `A78BB0..A79780`; outra cópia em `8FDE10..8FE8E0` | IV e T[1] (OBS) |
| TEA | 32 voltas | `BAB840`, `BAB8D0` | delta 0x61C88647 (OBS) |
| CRC32 | - | tabela 103F5F0 usada por `A50BE0` | (OBS) |

Cifra: o AES achado não é a da rede; `rede.md` mostra XOR leve no fluxo. O TEA aparece nos
compressores do pacote (`CArithmetic*EncryptType*`) **e também na rede**: `74D040`, chamada por
`CNetRemoteEvent_Clt::vf2` (74DBA0), cifra com TEA, chave constante no código, os blocos de 8 bytes
do pacote cujo primeiro `u16` é 1; há o delta também em `74DBA0` e `CNetSysEventClient::vf2` 758DF0.
(OBS o código; qual mensagem é o tipo 1 é DESC.)

**Sem evidência** de: MFC/ATL, Boost, STLport, OpenSSL, Havok/PhysX, biblioteca de navmesh,
TinyXML (o XML é do motor, `evui_xml.cpp`), FMOD/BASS/Miles. Os nomes `_AfxAygshellState`,
`RFX_Text_Bulk` e `Concurrency::SubAllocator` (VS2010) que o Ghidra deu são falsos positivos do
FidDB em funções minúsculas. Não há física nem navmesh de terceiro: o andar usa a grade de
blocos do jogo (ver `mundo.md` e `pacote.md`).

Importações (OBS, `ghidra/imports.tsv`): KERNEL32, USER32, GDI32, ADVAPI32, SHELL32, IMM32,
WINMM, WS2_32, DBGHELP, D3D8, DDRAW, DINPUT8, DSOUND.

## 3. Arquitetura do motor

Projeto de build: `D:\autobuild\clt275\versions\2.75\` com `engine\evolution` (base, gráfico,
rede, pacote, script), `engine\ui` (EvUi), `sdk\scene` (BlsEngine) e `game_ss\` (jogo).

### 3.1 Partida
`entry` ADEFA4 -> `___tmainCRTStartup` ADEDC4 -> `WinMain` 758CD0 -> `main.cpp` **7587C0** (OBS).

Ordem vista em 7587C0: instala o dump de falha (`75BC90`, `mdump`), monta os arquivos
(`A4B640` `EvFileAnsi`, `BA0220` `CEvPackManager`, `BA0C40` abre `data.evp`, `B8EA10`
`CEvPackAndAnsiManager`), lê `client_engine.ini` (`9F70B0`), cria objetos por nome na fábrica do
motor (`A50120("EvScriptMgr")`), cria rede (`9F9DA0` `EvMemPacket`, `9F9030(64000, 0xFF0)`) e
pega gráfico/framework (`B1E020`, `B1CBA0`, `B1CBB0`, com `assert(pFramework!=NULL)`). Aceita
`-showversion` e `console`. (OBS)

Configuração e partida do motor base: `9F8680` (`base.memory`, `base.log`, `base.localization`;
o nome `EvCsv::ctor` no mapa está errado) e `A50290` `EvEngine` ("engine begin startup"). (OBS)

### 3.2 Laço principal e janela
`EvWin32Window::vf7` = **B28160** (`.\window.cpp`): `PeekMessageW`/`Translate`/`Dispatch`; quando
o prazo em `timeGetTime` vence, chama `A00E90(&0x12BFA68, 0x50, janela)` e soma `[this+0x3C]` ms
(primeiro plano) ou 100 ms (segundo plano); contador em `0x12BFEA0`, `Sleep(1)` em 7 de cada 8
quadros. (OBS; detalhe e medição em `motor.md` §5)

Ou seja: **o quadro é o evento 0x50** publicado no difusor `0x12BFA68`. (OBS o código; INF que
`12BFA68` seja um `EvEventBroadcastImp`.) Quem assina o 0x50: DESC.

### 3.3 Eventos `ev::`
`ev_base::EvEventBroadcastImp`: vtable vf1 `A03550` (aloca os baldes), vf9 `A01E20`, vf10
`A01CE0`, vf11 `A01D70` (INF: é o publicar, slot +0x2C). Atalhos: `A00E90` (chama o slot +0x2C com
modo 1) e `A00EB0` (modo 2), usados por `CGameCreature` para os próprios eventos. (OBS) Ponte para o
Lua: `aide::EvLuaEventFMgr`/`EvLuaEventFReceiver`, `OnScriptEvent` 5EE440,
`RegisterScriptEventNotify` 5EFCD0. (OBS)

### 3.4 Agendador e timers
- **Passo do motor:** `ev_base::EvBaseImp::vf1` = **9F2AC0**: atualiza os relógios (`117B2C8` =
  `time64`, `117B2CC` = `timeGetTime`, `117B2D0`), chama `[this+0xC4]->vf+0x28`, `A08950`, o
  percurso dos processos `A807E0(dt em ms)` e `A50000`. (OBS) INF: é quem responde ao evento 0x50;
  o registro não foi achado (`12BFA68` só aparece em B28160 no C).
- **Percurso:** **A807E0** anda pela lista do gerente (`[this+4]`); para cada processo consulta vf+4
  (terminado: tira), vf+0x14 (ativo), vf+0x24 (pausado) e chama **vf+0x30** (o tique). (OBS; os
  nomes dos três testes são INF.)
- **Timer:** `EvProcessTimer::vf12` = **A80540**: se `+0x21`, soma `dt` em `+0x30`; ao passar
  `+0x38`, incrementa `+0x40`, avança `+0x38` em `+0x34` e chama vf+0x38(contagem); ao passar `+0x3C`, chama
  vf+0x40 e vf+8 (encerra: `vf2` A7F2B0 marca `+0x20`). Com `+0x44` preenchido, chama em vez disso
  `A72300`/`A722E0` com as filas `11BF560`/`11BF5A8` (INF: retorno para script).
- **Lista por id:** construtor `A80450` numera (`11BF510` -> `+0x48`) e encadeia na sentinela
  **11BF5EC** (`A7FC60`); **A7FCB0(id)** procura na corrente e chama vf+8 (matar timer). (OBS) É a
  "corrente por id" que o `Zelador` do bot não limpa (`core/limpeza_de_timers.py`).
- `EvCommandMgrInst` (`A8B9F0..A8E790`) são comandos de console; `EvCalendar` (`A79FA0..A7BC90`),
  calendário. (RTTI OBS; papel INF.)

### 3.5 Render e cena
`ev_graph::EvFramework` (`B18400..`) e `EvWin32Window`; dispositivo `ev_graph_dx8::EvgDeviceD3D8`
(`B1xxxx-B2xxxx`, `.\evg_geometry.cpp`), texturas `EvgTextureImp` com thread própria
("The texture exit thread"), `CD3DApplication` `B34010`. Cena: `BlsScene*`, `BlsSceneMgr`
(`AAC630..`), blocos `BlsBlock` (`AC0000`), lê `bls_engine.ini` e `weather.xml`. Atores e efeitos:
`B40000..B80000` (`EvEngineActor`, `EV_SkelSkin`, `EV_Effect`). (OBS)

### 3.6 Recursos e pacote evp
`CEvPackManager` (`B8E890..`, `BA0220`) -> `CNormalPack` (`BAC9F0..BAFEC0`; `Create` BAE980,
`_ReadFileBlock` e `_WriteFileBlock` BAF570) -> compressor `CDeriveCompress<Algoritmo>`
(`BA1D10..BA5590`), com algoritmo trocável: nulo, zlib, LZO, e `CArithmetic*EncryptType1/2`. `CArithmetic` é a base
abstrata (não é codificação aritmética): `EncryptType1` copia e aplica TEA nos primeiros 128 bytes
(`BABDE0`), `EncryptType2` faz XOR encadeado e TEA (`BABF30`); as variantes Lzo/Zlib comprimem e
depois cifram o começo (`BAC1C0`: 64 bytes).
Tabelas CSV: `ev_base::EvCsv` (ver `csv_loaders.md`). Formato do `data.evp`: `pacote.md`. (OBS)

### 3.7 Som
`ev_audio2::EV_AudioImp` (`4018B0..405510`): DirectSound com thread própria (`402970`);
`LoadSound` 402D50, `LoadOgg` 4037B0 (vorbis), `LoadMp3` 403E60 (mpg123), fila em `Play` 404E80.
(OBS)

### 3.8 Script
`EvScriptMgr`/`EvLuaScript` (`BB6C60..BB9C60`; carregar script em `BB7150`, `BB7340`, buffer em
`BB7560`) sobre o Lua 5.0. A API `ui*` exposta ao Lua está em `lua.md`. (OBS)

### 3.9 Widgets (EvUi)
`ui::EvUi` (`CBE4A0..`), `EvUiDesktop` (`BD70A0` processa XML/script, `BDA6D0` construtor),
`EvUiXmlLoader` (`LoadFromFileByEvent` C907B0, `_ProcessAttrib_Widget` C81820), widgets em
`BE0000..CF0000`, desenho em `EvUiRenderDeviceImpl_Ev` (`D07B20..D0A3F0`) e fontes FreeType
(`D015C0 FillTexture`). Árvore de telas: `ui.md`. (OBS)

### 3.10 Rede
`EV_NetDeviceStd`, `EV_NetClientTcp` (`B0FA20..`), `GOCImpl`. Protocolo: `rede.md`, `rede2.md`,
`rede3.md`. (OBS)

## 4. Os 11 subsistemas pedidos

"Fora" = passou para biblioteca ou código do compilador; "resta" = motor ou jogo sob o rótulo antigo.

| subsistema | total | fora | resta | o que é o que resta / funções-chave |
|---|---|---|---|---|
| crt_stl | 11345 | 9197 | 2148 | instanciações COMDAT de STL espalhadas no jogo |
| ui_widgets | 5914 | 1051 | 4863 | EvUi (§3.9) |
| desconhecido | 5780 | 1285 | 4495 | código do jogo e do motor sem sinal (DESC) |
| motor_base | 4685 | 1586 | 3099 | `ev_base` (§3.1-3.4) |
| render_gfx | 4294 | 1233 | 3061 | §3.5 |
| arquivo_pacote | 4276 | 774 | 3502 | §3.6; `EvFileAnsi` A4B640; parte é código do jogo mal rotulado (INF) |
| cripto_compressao | 690 | 495 | 195 | compressores BA1D10..BAC500, AES, MD5, TEA |
| audio | 533 | 285 | 248 | §3.7 |
| memoria | 100 | 33 | 67 | `EvNanoMemAllocator` A4F110, pool A4F2B0 (`ev_memory.cpp`), relatório de vazamento A4F820, dump em `ev_memory_2.cpp` |
| matematica_containers | 589 | 216 | 373 | `evm_*`: frustum D5E680, `evm_vertex_x` D6EF70, `evm_quaternion` D71C90 |
| utilitario_comum | 123 | 18 | 105 | `EvStr` A858D0..A85DC0; asserção A006F0 (INF pelo nome) |
| depuracao | 29 | 8 | 21 | `mdump` 75BC90 (instalado pelo main); `EvBaseImp::vf13` 9F4AA0 cita `malloc.c` |

## 5. O que falta
- Quem assina o evento 0x50 (procurei `12bfa68` no C: só B28160) e a ordem das atualizações do quadro.
- Patch da FreeType (o único padrão `2, x, y`, em D10120, é variável de laço, não versão); versão
  do libogg e da DEELX.
- `BCF520..BD0000` entrou na Lua pelos chamadores (21 de 25 vêm da própria Lua). (INF)
- Levar `bibliotecas_atribuicao.tsv` para o `mapa.tsv`/`fichas.tsv` e regerar os índices (não fiz:
  são arquivos de outra frente).
- Funções de CRT/STL soltas no meio do código do jogo continuam `crt_stl`; não são faixa.
