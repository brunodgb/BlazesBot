# Frente REDE — client.exe ver.6403

Método: desmontagem estática (capstone) + RTTI + xref. NENHUMA leitura ao vivo
foi feita nesta frente. Tudo abaixo é OBSERVADO (desmontagem vista) salvo onde
marcado INFERIDO. Scripts: `scripts/rede_*.py`. Dados: `dados/rede_*`.

## 1. Winsock: quem chama o quê

IAT ws2_32 (27 funções, 0xE874CC..0xE87534). O código não chama a IAT direto:
cada função tem um thunk `jmp [iat]` em 0xD5DC2C..0xD5DCC8 (OBSERVADO):

send D5DC86 · recv D5DC8C · connect D5DCAA · select D5DC56 · sendto D5DC62 ·
recvfrom D5DC68 · closesocket D5DC92 · bind D5DC98 · listen D5DCA4 ·
accept D5DCB6 · socket D5DCC2 · ioctlsocket D5DCBC · setsockopt D5DC6E ·
getsockopt D5DC74 · gethostbyname D5DCB0 · WSAGetLastError D5DC5C ·
htons D5DC9E · ntohs D5DC7A · htonl D5DC32 · ntohl D5DC38 · inet_addr D5DC3E ·
inet_ntoa D5DC2C.
Só TCP não bloqueante (`ioctlsocket` B0B1E0) + `select` de 0 s para "tem dado".

Chamadores (todos no módulo `ev_net_imp.cpp`, 0xB08D00..0xB13000):
- `EV_NetSocket` (vtable 0xF22CAC, ctor B0AC00, nome do canal "EvNet" em F22CB0):
  send B0AC62 (`+0xB0AC40` send(sock,buf,len)), recv B0ACB2 (`B0AC90`),
  closesocket B0ACF0. Socket em `[obj+4]` (-1 = fechado), último erro WSA em
  `[obj+8]`, nome "ip(porta)" em `[obj+0xC]` (fmt "%s(%s)" F22CA0).
  WSAEWOULDBLOCK (0x2733) é tratado como "0 bytes" (sbb/neg), não como erro.
- `connect` B0AFC8 (`B0AF9A`, log "%s: Socket connect error = %d").
- `EV_NetDeviceStd` (vtable F22C58): WSAStartup/init B09980 ("WSAStartup error",
  "net device startup ok").
- Segundo conjunto (send/recv/closesocket em B0C540/B0C580/B0C5D0/B0C9A0,
  B0DB3A/B0DBBE) pertence a `GOCNetSession` (vtable F23184, ctor B0E720):
  canal de gerência "GOC" (host `goc.ycgame.org`, Enable/Host/Port/Bind/Priv,
  "keepalive %d" B0E560, comando `GOCCMDOutput`). É o console remoto do
  servidor/ferramenta, NÃO o caminho do jogo (INFERIDO pela string de host e
  pelo atributo "Enable/False"). Ignorar para o bot.

## 2. O objeto de conexão

Cadeia (OBSERVADO em 0x7B0DC9..0x7B0DDD, `UiLayerWorld::OnHint_NetStatus`):

    gc   = [0x01144BE8]            ; game_client_global (já nos docs do bot)
    mgr  = [gc + 4]                ; gerente de rede (this do CNetNotify; 0x74D310)
    conn = [mgr + 0x20]            ; ponteiro do EV_NetClientTcp (0 = sem conexão)
    [mgr + 0x24] (byte) = 1 após "OnConnect ok" (74EC6A); zerado em OnDisconnect
    OnDisconnect (74ECB0) zera [mgr+0x20], [mgr+0x30], [mgr+0x24]

`74D310` copia a estatística chamando a virtual `[vtable+0x30]` de `conn` =
`EV_NetClientTcp` vtable F2361C entrada 12 = `0xB107C0` (OBSERVADO). A mesma tela
(tecla de status de rede) imprime os textos "sendPacketNum/recvPacketNum/
totalByteSend/Recv/secByteSend/Recv/lastSecByteSend/Recv" (B0CF0..B148B).

Que `[mgr]` seja exatamente `[gc+4]` na hora do OnConnect é INFERIDO (o
CNetNotify lê `[this+4]`); o caminho de `OnHint_NetStatus` em si é OBSERVADO.

### Layout de `EV_NetClientTcp` (offsets em `conn`) — OBSERVADO salvo nota

| off | tipo | significado | evidência |
|---|---|---|---|
| +0x00 | ptr | vtable F2361C | ctor B11580 |
| +0x10 | ptr | dono (cliente); `[+0x10]+0xB8` = stream de saída, `+0xBC` = stream de pacote recebido, `+0xC0` = EV_NetPacket de envio, `+0xC4` = de recepção | B11740, B12D05 |
| +0x34 | std::string | host | B12050 |
| +0x50/+0x54 | int | porta / seed recebido | B12050/B120C0 |
| +0x60 | ptr | notify (callback): vtable+4 = evento de estado (0 conectou,1 falhou,2 erro,3 timeout), +8 = pacote recebido, +0xC = hora, +0x10 = erro de pacote | B11B89, B12D32 |
| +0x64 | EV_NetSocket embutido | socket `[+0x68]`, errno `[+0x6C]` | B0AC00 |
| +0xF4 | int | ESTADO: 1 conectando, 2 aguardando seed, 3 conectado e logado, 4 desconectado/erro, 5 fechando | escritas B0FA23(5) B0FC10(3) B10BE2(4) B11A82(4) B11BC9(3) B12102(1) B12177(4) |
| +0xFC | tick | último dado recebido (`GetTickCount`/timeGetTime via 9F26F0 → `jmp [E874C4]`) | B0FCD2 |
| +0x100 | tick | último keepalive enviado | B1215F |
| +0x104 | tick | início do connect (timeout 30 s: `0x7530`) | B12102/B12FC8 |
| +0x108 | tick | início da espera do seed (timeout 30 s) | B12EBF |
| +0x10C | ptr | buffer de recepção bruta | B11580/B0FC60 |
| +0x110/+0x114/+0x118 | int | cap / ofs de leitura / bytes pendentes de recepção | B0FC60 |
| +0x11C | ptr | anel de ENVIO | B10B70 |
| +0x120 | int | capacidade do anel de envio | B11060 |
| **+0x124** | int | **bytes ainda NÃO enviados no anel de envio** | B11060 (+=), B10BB9 (-=) |
| +0x128/+0x12C | int | cabeça/cauda do anel | B10BC8, B110C5 |
| +0x130..+0x14F | u8[32] | chave XOR; +0x150 = 0x20; +0x158 = chave válida | B0FD10 |
| +0x154 | int | teto do buffer de envio (0x17800 = 96 KB, ctor) | B1161B |
| **+0x15C** | int | **MOTIVO da queda** (ver §5) | escritas listadas |
| +0x160 (u16) | seq de envio (1..0xFDE8, volta a 1) | B117F0/B11812 |
| +0x162 (u16) | seq esperado de recepção | B119B3 |
| **+0x168** | int | **contador de pacotes ENVIADOS** | B11805 |
| **+0x16C** | int | **contador de pacotes RECEBIDOS** | B119A5 |
| +0x170 / +0x174 | int | bytes lógicos enviados / recebidos (antes de comprimir) | B117FF / B119DC |
| **+0x178 / +0x17C** | int | bytes brutos escritos / lidos no socket | B10BB3 / B0FCC1 |
| **+0x180** | int | **latência (RTT em ms) do último ping de aplicação** | B11C0C |
| +0x184 / +0x188 | int | taxa por segundo envio / recepção (recalculada a cada >1 s) | B12DCB/B12E20 |
| +0x18C / +0x190 | int | acumuladores do segundo corrente | B10BAD/B0FCC7 |
| +0x194 | char[0x80] | nome "ip(porta)" para log | B115ED |
| +0x214 | int | contador do desafio 0x206D (3 → 0) | B11C6A |
| +0x218 | byte/int | "desconexão já notificada" | B11A78 |

A cópia de estatística (B107C0) devolve 11 dwords na ordem: lat(+180), pEnv(+168),
pRec(+16C), bEnv(+178), bRec(+17C), taxa-env, taxa-rec, +184, +188, razão de
compressão (float) envio e recepção. O texto "sendPacketNum" mostra
`[buf+4]` etc.

## 3. Protocolo do fio (OBSERVADO)

Cabeçalho de pacote, 7 bytes, little-endian (B0B6E0 parse, B0B420 monta):

    +0  u8   flags : bits 7..5 = 010 (0x40) magic ("net packet flag error" se não)
                     bit0 = payload XOR-cifrado, bit1 = payload comprimido,
                     bit2 = pacote de controle/marcado (B0B6A0)
    +1  u16  nº de bits do 1º fluxo (bit-stream; teto 0xFF0, senão
             "net packet bit size error")
    +3  u16  tamanho do payload (1..0xFBFE, senão "net packet size error"); len total = size+7
    +5  u16  seq (1..0xFDE8). Receptor compara com +0x162; divergiu =>
             log "seq error packet seq=%d, expect seq=%d, close session" e
             motivo 6
    +7  ...  payload
O receptor também valida `bytes lidos >= bits/8` senão "datasize error" (motivo 7).

Cifra (B0B500 / B0B550): XOR byte a byte do payload a partir de +9 (isto é, o
payload útil depois dos 2 bytes de bit-count do 2º segmento) com chave de 32 bytes
ciclando (`+0x130`, tamanho `+0x150`=32). Liga o bit0 ao cifrar, apaga ao
decifrar. É a classe `VCArithmeticEncryptType*`/XOR leve; NÃO é AES.
Chave (B0FD10): gerada de um seed de 32 bits `s` recebido do servidor:
`k[i] = (s % 255) + 1; s = s / 26` repetido 32 vezes (as constantes 0x80808081 =
/255 e 0x4EC4EC4F = /26). OBSERVADO a aritmética; o ponto exato de `%255` (resto
via `s + s/255*255`...) é INFERIDO como `byte = s%255+1`.

Compressão: A844F0 (comprime, devolve tamanho; só liga bit1 se encolheu, B0B5B0)
e A84500 (descomprime, aceita 1..0xFC03). Algoritmo (zlib/LZO aritmético) não
identificado nesta frente (candidatas `CZlibArithmetic*` vtable F2B234 e
`CLzoArithmetic*` F2B214; INFERIDO).

Handshake e controle (B11AA0, mensagem = u16 lido do fluxo):
- 0x0B: lê u32; se == 0x6E ('n') lê seed (u32) -> B0FD10 gera chave -> estado 3,
  `notify[+4](0)` = conectou. Outro valor => `notify[+4](2)` e fecha.
- 0x0C (12): ping do servidor (u32 t). Cliente responde 0x0D com o mesmo t
  (B11B1B..B11B55, enviado já pelo caminho sem fila).
- 0x0D (13): eco do nosso ping. `latência = tick_agora - t` => `[+0x180]`.
- Cliente envia seu 0x0C com o tick a cada 30 s (B12120 -> B11D80): portanto
  **`+0x180` só atualiza a cada ~30 s**.
- 0x15EF: entrega ao callback `[+0x220]` (canal "cmc"). 0x206D: desafio de 3
  dwords (0x135A67AA, 0x91D45E79, 0xF59E7300) conferidos em sequência; quando os
  3 batem seta `[+0xE]=1`. Função não identificada (INFERIDO: validação de
  cliente/anti-bot do servidor).
- "ssp"/"cmc" (B11DF0): registra callbacks por nome (`cmc`->+0x220, `ssp`->envia).

Camada de aplicação sobre o pacote (`EvEvent`, `ev_event.cpp`):
- Cada evento tem nome, assinatura ("ffc","dd","iff"... = tipos de argumento
  como em printf: i/d int32, f float, c char, w/b etc.), flags e um **id remoto**
  atribuído por contagem em `A06D30` (`[mgr]++`, máx 0x800) apenas para eventos com
  `flags & 0x300` (0x100 = cliente→servidor "cev_", 0x200 = servidor→cliente
  "sev_"). Mgr global em `0x10668D0` ("ServerClient", ctor 5EB9D0).
- Catálogo extraído: `dados/rede_eventos_catalogo.tsv` (708 eventos:
  id, nome, assinatura, flags, objeto, VA do inicializador, VA do nome).
  Por tabela CRT E87538..E8A144 (710 inicializadores, 2.078 ponteiros restantes
  são outros construtores). Ex.: id1 user_move_to(ffc), 2 user_play_pose(wbc),
  3 user_sit(c), 4 user_clear_action, 5 user_auto_walk(iff), 6 user_skill_to_cre(dd),
  7 user_skill_to_pos(dff), 8 user_accept_revive, 9 smallpet_autoloot(i).
  ATENÇÃO: o número de id é INFERIDO (ordem da tabela CRT; o valor que vai ao
  fio não foi confirmado; pode haver eventos registrados fora da tabela
  e a ordem de execução do CRT já é a da tabela, mas dois conjuntos (cev/sev)
  podem usar contadores distintos). Os NOMES e assinaturas são OBSERVADOS.
- Outros ids de mensagem do canal sistema (u16 escrito por `9F90C0(stream,&id,2)`):
  0x40A (1034) = `sendGhttp` (74C170; seguido da string do GHTTP e, a cada 18º
  envio, um u32 [0x1144354]); 0x40D 0x411 0x413 0x3EB 0x3FE 0x3FF 0x400 0x401 0x403
  0x1389 0x138A 0x138C (sítios em `scripts/rede_ops.py`: 76E628, 76F916,
  778A97, 76085F, 995811...) — nomes NÃO inferidos nesta frente.
- `CCmdChannel` (vtable E9168C, RTTI): tabela de comandos de chat por canal
  (`CChannel/CNormalChannel/CPrivateChannel/CFriendChannel/CSysChannel`),
  "UnknowCmd %d IP %08X [%s]" (576740). Comandos "/xxx" textuais, não opcode.

## 4. Despacho

- Recepção: `EV_NetClientTcp::Update` (vtable idx0 B127A0 -> B12510 / loop B12CE0
  `switch([+0xF4]-1)` tabela B13050) -> B128B0 (loop `while B11910`) -> B11910
  (parse cabeçalho B0B6E0, XOR B0B550, descomprime B0B620, confere seq) -> B11AA0
  (mensagens de controle 0xB/0xC/0xD/0x15EF/0x206D) -> `notify[+8]` (callback
  de pacote) -> CNetNotify (74DB60, EvEvent -> `75CDF0` ->
  CCmdChannel/`576740`) -> handler do evento por id.
- Há também uma FILA de pacotes de tempo (`[+0x22C]`, lista std::list de
  (tick-alvo, EV_NetPacket)): pacote cujo tick `[0x117B2CC]` ainda não chegou
  fica retido; B12A00..B12A2B. Serve para **atraso artificial/ordenação** (INFERIDO).
- Envio: B11740 (monta 0xB0B420 + B0B500 XOR + fila B11060 -> anel +0x11C) e
  flush no tick (B10B70 -> send). Se anel cheio pede resize (B10CD0, teto
  `[+0x154]`, loga "Resize socket buf failed max/request" + "net stat send/recv" e
  seta `[+0x21C]=1` uma vez).
- Teclas/UI acionam eventos `cev_*` (`SendMsg` do EvEvent). Sem tabela de opcode
  fixa por switch: o dispatch é por NOME/ID de EvEvent (ver catálogo).

## 5. Detecção de queda por memória (o ganho principal)

`[+0xF4]` e `[+0x15C]` são escritos PELO PRÓPRIO CÓDIGO que decide a queda
(OBSERVADO). Motivos de `+0x15C` (valor -> origem):

| valor | causa |
|---|---|
| 1 | inicial (ctor) / OnConnect |
| 3 | sem dado do servidor por > 180 000 ms (`0x2BF20`, B12165) ou timeout de seed/connect (B1216D, B11BC9 seta estado 3 de conectado) |
| 4 | erro de `recv`/`send` fatal (B0FCDC/B10BD0: retorno -1 que não é WOULDBLOCK) |
| 6 | número de sequência errado |
| 7 | "datasize error" (bits > bytes) |
| 8 | falha de leitura de cabeçalho ("begin read failed") |
| 5 | (+0xF4 só) fechando |
Estado `[+0xF4] == 4` + `[mgr+0x20] == 0` após ter estado 3 = queda de rede
consumada. A tela "Connection interrupted/Server disconnected" (strings
`DisconnectServer` EAE8B8, `server_disconnect` EB4BA4, `List server disconnected`
EB28DC) é desenhada DEPOIS dessas escritas (callback notify+0x10/+4).

## 6. Em aberto
- Confirmar AO VIVO (só leitura): `[[[0x1144BE8]+4]+0x20]` não nulo na cave; `+0xF4==3`;
  `+0x168/+0x16C` crescendo; `+0x180` 20-300 ms; `+0x124` ~0.
- Id de fio de cada `cev_/sev_` (catálogo é por ordem de CRT).
- Algoritmo de compressão (A844F0/A84500) e para que serve 0x206D.
- Nome dos ids de canal-sistema 0x3EB..0x413 e 0x1389..0x138C.
- Patch/hook: nenhum proposto.
