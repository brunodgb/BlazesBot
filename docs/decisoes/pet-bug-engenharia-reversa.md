# O `BlazesBot - PetBug.exe`, por dentro — 07/09/2026

Pedido do usuário: *"é possível ao executar o 'BlazesBot - PetBug.exe' entender
o que ele faz por trás? Eu queria entender a função dele, fazer leitura de
memória, fazer um trabalho reverso nesse cara para a gente entender e aplicar
dentro do nosso sistema."*

Resposta curta: **sim, e é pequeno.** O programa faz duas coisas, e as duas
cabem em meia página de código. Este documento é o registro de como se chegou
lá e o que exatamente ele escreve, para ninguém precisar refazer o caminho.

## O binário

| | |
|---|---|
| arquivo | `BlazesBot - PetBug.exe`, 3.081.728 bytes |
| compilador | Embarcadero RAD Studio 29.1 (C++Builder), VCL |
| arquitetura | 32 bits, `ImageBase` 0x400000 |
| APIs que importam | `OpenProcess`, `ReadProcessMemory`, `WriteProcessMemory`, `VirtualProtectEx`, `CreateToolhelp32Snapshot`, `Process32*W`, `Module32*W`, `EnumWindows`, `PostMessageA` |

Sem rede, sem driver, sem injeção de DLL: é um patcher externo de memória, do
mesmo tipo que o bot já é para LER.

## Como o código foi localizado

O caminho que funcionou, em três passos:

1. **As mensagens.** O pool de literais está em 0x282084–0x282153 do arquivo:

   ```
   [!] Error: Insufficient privileges for PID
   [-] Warning: Could not find game window for F12.
   === Starting Pet Bug Fix & F12 Hide ===
   [!] client.exe is not running.
   [OK] Patch applied to all running clients.
   === Completed ===
   ```

   O título já entrega o desenho: **Pet Bug Fix _&_ F12 Hide** — são dois
   mecanismos independentes num botão só.

2. **A tabela de métodos publicados do formulário.** Em C++Builder ela guarda
   `[endereço][tamanho do nome][nome]`. Os quatro bytes antes de
   `"btnPatchClick"` (offset 0x2821b5) dão **`0x00404100`** — o handler do
   botão, sem precisar adivinhar alinhamento de desmontagem.

3. **A desmontagem** a partir daí, seguindo as chamadas.

## O que o botão `Patch` faz

`TfrmMain::btnPatchClick` em `0x00404100`:

```
CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS)
Process32FirstW/NextW, comparando com "client.exe" (UTF-16, em 0x683268)
  -> para cada PID: chama 0x00403ca4
nenhum achado -> "[!] client.exe is not running."
fim                -> "[OK] Patch applied to all running clients."
```

A rotina por processo, `0x00403ca4`:

```
OpenProcess(0x1FFFFF)                     -- PROCESS_ALL_ACCESS
  falhou -> "[!] Error: Insufficient privileges for PID ..."
CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, pid)
Module32FirstW/NextW -> "client.exe": pega modBaseAddr e modBaseSize
0x00403afc(handle, base, tamanho, &padrão)   -- lê o módulo INTEIRO e procura
  achou -> VirtualProtectEx(PAGE_EXECUTE_READWRITE)
           WriteProcessMemory(seis bytes)
           VirtualProtectEx(proteção antiga)
  (duas vezes: um padrão por sítio)
EnumWindows -> a janela daquele PID
PostMessage(hwnd, WM_KEYDOWN=0x100, VK_F12=0x7B, 0)
  não achou -> "[-] Warning: Could not find game window for F12."
```

## Os bytes, e de onde eles saem

Não estão num arquivo de configuração: são montados na mão pelo inicializador
estático, a partir de `0x004037fa`. Três `std::vector<uint8_t>` de 6 bytes:

```asm
; padrão A -- global 0x68dca0
mov dword ptr [esp], 6 ; call operator new
mov word  ptr [eax+4], 0
mov dword ptr [eax],   0x10A88F89        ->  89 8F A8 10 00 00

; padrão B -- global 0x68dcb0
mov word  ptr [eax+4], 0
mov dword ptr [eax],   0x10A8BE89        ->  89 BE A8 10 00 00

; substituição -- global 0x68dcc0
mov word  ptr [eax+4], 0x9090
mov dword ptr [eax],   0x90909090        ->  90 90 90 90 90 90
```

Traduzindo:

| | bytes | instrução x86 |
|---|---|---|
| padrão A | `89 8F A8 10 00 00` | `mov dword ptr [edi+0x10A8], ecx` |
| padrão B | `89 BE A8 10 00 00` | `mov dword ptr [esi+0x10A8], edi` |
| escreve | `90 90 90 90 90 90` | seis `nop` |

## Onde eles caem no `client.exe`

Conferido byte a byte no arquivo em disco (13.127.680 bytes,
`C:\Program Files (x86)\TalismanOnline\client.exe`). **Cada padrão aparece
exatamente uma vez:**

| padrão | offset no arquivo | RVA | VA |
|---|---|---|---|
| A | 0x5CFA0B | 0x5CFA0B | **0x009CFA0B** |
| B | 0x057A02 | 0x057A02 | **0x00457A02** |

O `client.exe` **não tem ASLR** (`DllCharacteristics = 0x0000`), então esses VAs
valem em toda máquina e em todo cliente aberto.

### O que o jogo faz nesses dois pontos

**Sítio A** (0x009CFA0B) — no meio de uma rotina que copia campos de um objeto
para outro:

```asm
mov ecx, [edi+0x24C]
mov [esi+0x24C], ecx
mov edx, [edi+0x250]
mov ecx, [esi+8]
mov [esi+0x250], edx
mov eax, [edi+0x254]
mov [esi+0x254], eax
mov [edi+0x10A8], ecx      ; <<< grava no objeto de ORIGEM algo lido do destino
mov edx, [esi]
call [edx+0x11C]
```

**Sítio B** (0x00457A02) — no fim de um método (`ret 4`), e `edi` foi zerado
antes:

```asm
xor edi, edi               ; edi = 0
...
call 0xA00EB0
mov [esi+0x10A8], edi      ; <<< ZERA o campo
pop edi
pop esi
add esp, 0x10
ret 4
```

Ou seja: **`+0x10A8` é um vínculo que o cliente grava num lugar e limpa no
outro**, e o patch faz o cliente parar de mexer nele nos dois.

### O que `+0x10A8` É: o campo do SMALL PET no personagem

Três evidências, e as três apontam para o mesmo lugar.

**1. O nome, dado pelo próprio jogo.** No sítio B, logo antes de zerar o campo,
há um `push 0x105DC20`. Esse endereço é um global de runtime (BSS: não existe no
arquivo, só com o jogo aberto), e lido em memória viva ele aponta para a string
**`user_small_pet_changed`**. Está na tabela de eventos do cliente, ao lado de
`user_small_pet_read`, `s2c_small_pet_changed`, `msg_small_pet_attr` e
`small_pet.csv` — o vocabulário do jogo para o pet de companhia.

**2. O assembly.** O sítio B está dentro do handler que dispara esse evento e
termina com `mov [esi+0x10A8], edi` com `edi = 0`: **zera o small pet do
personagem**. O sítio A está numa rotina que copia campos de um objeto para
outro e faz `mov [edi+0x10A8], ecx` com `ecx = [esi+8]`: **grava o small pet**.
Um escreve, o outro limpa — e o patch NOPa os dois.

**3. O que se vê na tela**, descrito pelo usuário:

> *"O petbug faz os pets bugarem pelo mapa, eles travam em posições, pois o pet
> sempre segue o dono, mas depois de ativar o petbug todos os pets de outros
> personagens ficam em lugares aleatórios parados, inclusive muitos deles em
> Stone (...) vários pets parados sem seus donos."*

Com o campo nunca escrito, o cliente não associa o small pet ao personagem: o
pet fica sem dono a quem seguir e para onde estava. É literalmente o "pet bug"
do nome do programa.

**A PISTA DO TERCEIRO ENCAIXA.** O usuário ouviu de quem já resolveu isso que a
causa é *"erro de textura no pet"*. Bate: o estrago original acontece quando o
cliente carrega o asset de um small pet defeituoso. Não atribuindo o pet ao
personagem, o cliente **nunca carrega aquele asset** — e o erro não tem como
acontecer. O programa não conserta a textura; ele impede o cliente de chegar
nela. É um contorno, e é por isso que o efeito colateral visível são pets
parados pelo mapa.

**É LOCAL.** A escrita é na memória do NOSSO cliente, então quem vê os pets
parados é só ele; para os donos, nada mudou.

**E É POR ISSO QUE IMPORTA PARA O BOT: para não cair.** A queda é o motivo
inteiro, e é o único.

### CORREÇÃO MEDIDA — o F12 esconde os pets também (10/09/2026)

Estava escrito aqui, e estava **errado**: *"o F12 esconde JOGADORES, não os pets
deles — e pet parado na frente do Skull Herald bloqueia o clique direito igual a
um jogador"*. Era inferência, não medição.

O usuário mediu no jogo: *"o F12 esconde tanto os personagens quanto os pets; eu
via os pets bugados depois que eu parava o bot e apertava manualmente o F12 para
aparecer novamente os players e seus pets"*.

Três coisas mudam com isso:

1. **A justificativa de "limpar o caminho" cai.** Com a tecla presa — o estado
   normal do farm — pet nenhum estorva clique de NPC, porque nenhum está na
   tela. O que sobra, e basta, é não cair.
2. **As duas metades não resolvem estorvos diferentes.** O F12 tira jogadores e
   pets da cena; o patch impede o cliente de alcançar o asset defeituoso. Uma é
   sobre o que atrapalha o clique, a outra é sobre a queda.
3. **Conferir o patch pelo VISUAL exige soltar o F12.** Com o bot rodando não se
   vê pet nenhum, patcheado ou não — e "não estou vendo pets bugados" não é
   sinal de patch ausente. Foi assim que o usuário o viu nas duas vezes: parando
   o bot e apertando a tecla à mão. Para a resposta objetiva, sem depender de
   olhar a tela, use `python -m blazesbot.tools.conferir_petbug`.

## A descoberta lateral que vale por si: o F12

O patcher manda **`PostMessage(hwnd, WM_KEYDOWN, VK_F12, 0)` sem o `WM_KEYUP`**.

Isso não é descuido — é o truque inteiro. A tecla de esconder jogadores esconde
**enquanto está apertada** (ver `core/esconder_jogadores.py`, que resolvia o
mesmo problema prendendo a tecla e abrindo o chat). Um KEYDOWN que nunca recebe
KEYUP deixa o cliente achando que ela continua pressionada: os jogadores somem e
ficam sumidos, sem o truque do chat e sem o risco de o chat ficar aberto.

E responde uma pergunta que o conserto de hoje de manhã deixou no ar:
**reaplicar o patch é seguro, não alterna.** Um segundo KEYDOWN com a tecla
logicamente presa é auto-repetição, não uma borda nova. Só um KEYUP desfaria.

## O que foi trazido para dentro do bot

`blazesbot/core/patch_do_cliente.py` — o patch de memória, nativo, com quatro
diferenças deliberadas em relação ao original:

1. **Exige ocorrência única.** O patcher pega a primeira e segue. Aqui, zero ou
   mais de uma RECUSA o sítio e grita. Seis bytes NOPados no lugar errado
   derrubam o cliente, e "o jogo atualizou" é exatamente quando o padrão deixa
   de ser único.
2. **Confere depois de escrever**, relendo os seis bytes.
3. **É idempotente e diz isso** — sítio já com NOPs responde "já estava".
4. **Olha o sítio CONHECIDO primeiro**, e usa a busca como reserva. O RVA é
   constante medida (sem ASLR ele não muda), e os bytes são conferidos antes de
   escrever -- é a conferência que torna o atalho seguro. Ver
   "a conferência derrubou uma suposição" mais abaixo: a ordem inversa fazia
   um cliente já patcheado parecer um cliente atualizado.

**O F12 continua sendo do programa.** Só o patch de memória subiu.

### Ele roda JUNTO com o `.exe`, não no lugar dele

Regra da casa para mecanismo novo: mede-se contra a fonte antiga no mesmo
instante, e a antiga vira reserva em vez de sair. Como o patch é idempotente,
quem chegar depois lê "já estava" — e é essa linha no log que vai dizer se o
nativo pode assumir sozinho:

```
PET BUG: padrão 'guardar' (mov dword ptr [edi+0x10A8], ecx) encontrado em rva 0x5CFA0B.
PET BUG: guardar NOPado em 0x9CFA0B (era `mov dword ptr [edi+0x10A8], ecx`).
PET BUG (nativo): 2 sítio(s) patcheado(s) agora
```

Se aparecer `2 já estava(m)`, o `.exe` chegou primeiro — e os dois concordam.
Se aparecer `RECUSADO`, o nativo achou algo diferente do esperado e **não
escreveu**; nesse caso o `.exe` é quem está patchando, e há o que investigar.

### Só BC e HH — nunca APP (REVOGADO em 13/10/2026)

**13/10/2026:** o usuário reviu: *"eu tinha tomado a decisão só para cave, mas o
petbug em si vai ser para todos, só cuida para não confundir com o F12 que é
para esconder os outros personagens"*. Motivo: o patch ajuda a conta a ficar
online, e isso vale para qualquer conta. O patch nativo saiu de
`_aplicar_petbug` (que ficou só com o F12, de cave) para
`supervisor._aplicar_o_pet_bug`, chamado em toda conta **depois** de a memória
confirmar o personagem no mundo (`critical_ok`) — *"se ativar antes não vai
funcionar"*. O texto abaixo é o histórico.

Decisão do usuário no mesmo dia: *"vamos executar apenas nos que tiverem
executando cave, HH e BC. Os APP não precisa aplicar."*

Já era o portão que existia: a chamada mora atrás de `if self.account.farms:`, e
`farms` é exatamente `bc_farm or hh_farm`. Conta de APP puro responde `False` e
fica de fora sozinha. Travado por `test_patch_do_cliente` (removido em 06/10/2026), porque
mover a chamada para fora daquele `if` passaria despercebido.

## CONFERIDO EM MEMÓRIA VIVA — 07/09/2026, seis clientes

O usuário rodou o patcher como administrador e pediu a conferência. Com o shell
elevado (o `OpenProcess` de antes falhava por causa do MEU processo, não do
patcher), a leitura dos seis `client.exe` abertos deu isto, **igual em todos**:

```
6 cliente(s): 75820, 65504, 8512, 26996, 37572, 34072
base 0x00400000        -> o ASLR não moveu nada, em nenhum
imagem 15.835.136 bytes, lida em ~7 ms
guardar  rva 0x5CFA0B  PATCHEADO (6 NOPs)
limpar   rva 0x057A02  PATCHEADO (6 NOPs)
padrão original ainda na imagem: 0x
sequências de 6 NOPs na imagem inteira: 2x
```

**As duas últimas linhas são o fecho da conta.** O padrão sumiu (era único e foi
patcheado) e existem **exatamente duas** sequências de seis NOPs em 15,8 MB de
imagem: os nossos dois sítios, e mais nada. Os endereços deduzidos do arquivo em
disco batem com a memória, byte a byte, nos seis processos.

*(15.835.136 é o tamanho VIRTUAL do módulo; o arquivo em disco tem 13.127.680.
A diferença é alinhamento de seção, e o `.text` mapeia RVA = offset, que é por
isso que os dois endereços coincidem nas duas medições.)*

### E a conferência derrubou uma suposição do nosso código

A primeira versão do patch nativo **procurava o padrão primeiro**. Só que em
produção o `.exe` roda no login, então quando o nativo chega **o padrão original
já não está lá** — a busca achava ZERO e o código concluía *"o cliente pode ter
sido atualizado"*. Alarme falso a cada sessão, e no melhor caso ruído no log.

A ordem foi invertida: **olha-se o sítio conhecido primeiro** (o RVA agora é uma
constante medida, não uma suposição), e a busca ficou como reserva para quando
o que está lá não é nem o padrão nem os NOPs. Três desfechos, todos travados por
teste:

| o que está no sítio | o que acontece |
|---|---|
| os seis NOPs | "já estava" — não escreve, não varre |
| o padrão original | patcheia e confere a releitura |
| outra coisa | varre a imagem; único candidato → patcheia e AVISA que o sítio mudou de lugar; zero ou dois → RECUSA |

## AUDITORIA DO NATIVO EM EXECUÇÃO — 10/09/2026

O documento acima foi feito por engenharia reversa **estática**. Isto é a
medição do efeito **vivo**, na condição ideal que apareceu depois de o PC
reiniciar: **cinco clientes limpos e um já patcheado** (o que roda HH).

### O instrumento, e por que ele tem um piso de ruído

Impressão digital completa de cada cliente, antes e depois: **toda página de
4 KB** da imagem (sha256 + proteção), o mapa de regiões do espaço inteiro, a
lista de módulos e a contagem de threads.

O jogo escreve em memória sem parar, então **duas fotos sem patcher nenhum**
mediram o ruído natural primeiro:

| indicador | ruído natural |
|---|---|
| bytes em página **de código / só-leitura** | **0** nos seis |
| mudança de **proteção** | **0** nos seis |
| **módulos** | 7 → 7 |
| **threads** | estável |
| bytes em página escrivível | 29–44 páginas (é o jogo rodando) |

Com zero de ruído nos quatro primeiros, o que aparecer ali é do patcher.

### O veredito: ele faz exatamente o que o desmonte dizia, e nada mais

| indicador | depois de clicar em `Patch` |
|---|---|
| páginas de **código** alteradas | **exatamente 2** por cliente limpo: `0x00457000` e `0x009CF000` |
| no cliente já patcheado | **0** — a idempotência é medida, não suposta |
| **proteção** deixada para trás | **0** — ele restaura `RX` corretamente |
| **módulos** | 7 → 7: nenhuma DLL injetada |
| **threads** | inalteradas: nenhuma thread remota |
| região nova **executável** | nenhuma |

O log dele: `=== Starting Pet Bug Fix & F12 Hide ===` / `[OK] Patch applied to
all running clients.` / `=== Completed ===`, sem nenhum erro de privilégio.

**Isso fecha o item "ver o nativo patchar um cliente LIMPO"** da lista abaixo:
os cinco limpos passaram a ler `909090909090` nos dois sítios.

## A METADE DO F12, AGORA MEDIDA EM MEMÓRIA — 10/09/2026

Esta era a metade sem conferência objetiva. O conferidor mandava **parar o bot
e apertar a tecla à mão**, porque com o F12 preso não há pet na tela —
patcheado ou não.

### Como foi achada

Alternância. Com a tecla presa pelo patcher, `WM_KEYUP` solta e `WM_KEYDOWN`
prende de novo; cinco fotos do banco de dados da imagem, exigindo
`f1 == f3 == f5` e `f2 == f4` e `f1 != f2`, deixaram **32 DWORDs**. Destes,
**dois são booleanos limpos**, e os dois discriminaram em **3 de 3** rodadas:

| endereço | preso | solto |
|---|---|---|
| **`0x0115CB88`** | 1 | 0 |
| **`0x011636BC`** | 1 | 0 |

E os seis clientes leram `1` nos dois logo depois do patcher rodar.

### São DOIS de propósito

Não se sabe qual dos dois é *"a"* bandeira — podem ser jogadores e pets, ou o
estado da tecla e o efeito dele. Como este projeto cobra **duas fontes no mesmo
instante**, a redundância vira o próprio controle: **discordância devolve
`None`**, não um booleano com cara de certeza. Valor fora de `{0, 1}` também.

### O que o F12 *NÃO* faz, e isso importa

**O array de entidades não muda:** 37 entradas com a tecla presa e 37 solta.
Ele tira da **cena**, não do jogo — e é por isso que a leitura de alvo funciona
normalmente com a tecla presa. Quem escrever que o F12 esvazia o array está
contrariando medição.

Um terceiro candidato, `0x0116334C`, também discriminou (6 preso / 14 solto) e
**varia por cliente** (3, 3, 3, 6, 6, 4). Tem cara de contagem do que está
sendo desenhado, mas **não bate** com o número de entidades do array
(10→3, 15→3, 12→6, 37→6, 11→4), então o que ele conta fica **em aberto** e
nenhum leitor depende dele.

### O que entrou no bot

`Memory.esconder_jogadores_ativo()` e a linha nova do
`tools/conferir_petbug`, que passou a responder **as duas metades** sem parar o
bot e sem olhar a tela. Nada decide por isto ainda.

### A auditoria ficou REPETIVEL, e isso vale mais que o resultado

O clique no botao `Patch` foi dado **por mensagem**, não à mão:

```
EnumWindows -> a janela 'RaaskiBot - PetBug' (classe TfrmMain)
EnumChildWindows -> TButton 'Patch'  +  TMemo (o log)
SendMessage(botao, BM_CLICK)
WM_GETTEXT no TMemo -> le o que ele escreveu
```

Duas consequências práticas:

1. **o instante é exato**, então o antes-e-depois não tem janela de dúvida;
2. **a auditoria roda de novo sozinha** — na próxima versão do patcher, ou
   depois de uma atualização do jogo, é um comando, não uma sessão inteira.

As ferramentas ficaram em `Teste-Ponteiros/`: `_impressao_digital.py`
(`snap`/`diff`), `_rodar_patcher.py`, `_cacar_f12.py`, `_confirmar_f12.py`.

### O piso de ruído é a parte que não se pode pular

O jogo escreve em memória sem parar: **29 a 44 páginas de 4 KB** mudam entre
duas fotos com patcher nenhum. Sem medir isso primeiro, "o patcher mexeu em 50
páginas" não quer dizer nada.

O que dá a resposta é que o ruído nas quatro dimensões que importam é **zero**:
página de código, proteção, módulo e thread. Aí duas páginas de código a mais
são inequívocas.

## O que falta, se um dia interessar

- **Descobrir o que é `+0x10A8`.** Precisa do jogo rodando: achar o objeto que
  chega em `esi`/`edi` nesses dois sítios e acompanhar o campo. Daria o nome
  certo para o mecanismo, hoje herdado do autor do programa.
- **Trazer o F12.** É uma linha (`PostMessage(hwnd, 0x100, 0x7B, 0)`), e aí o
  `.exe` sai de cena. Não foi feito hoje porque o KEYDOWN sem KEYUP mexe com o
  estado de tecla do cliente, e isso merece ser ligado com o usuário olhando.
- ~~**Ver o nativo patchar um cliente LIMPO.**~~ **FEITO em 10/09/2026** — ver
  a auditoria acima: cinco clientes limpos, duas páginas de código alteradas
  cada, e nada além disso.
- **O que `0x0116334C` conta.** Discrimina com o F12 (6 preso / 14 solto) e
  varia por cliente, mas não bate com o número de entidades do array.
- **Qual das duas bandeiras do F12 é qual.** Hoje a redundância é usada como
  controle; separá-las exigiria uma tecla que esconda só uma das categorias.

## OS TRÊS FIXES DO RAASKIBOT, TESTADOS AO VIVO — 14-15/10/2026

O `RaaskiBot - PetBug.exe` que o usuário mais usa é **byte a byte idêntico** ao
`BlazesBot - PetBug.exe` desmontado acima (3.081.728 bytes, `cmp` sem
diferença): Fix 1 + Fix 2 + F12, sem Fix 3. O "Pet Fix" do RaaskiBot.exe tem
três caixas; a pesquisa completa está em
`D:\Versoes do Bot\RaaskiBot\Descobertas\porte_blazesbot\PETBUG_raaski_vs_blazesbot.md`.

| Fix | sítio | o que o NOP anula |
|---|---|---|
| 1 (`guardar`) | `0x9CFA0B` | `mov [edi+0x10A8], ecx`: o dono registra o pet de OUTRO jogador que entra na visão |
| 2 (`limpar`) | `0x457A02` | `mov [esi+0x10A8], edi` (edi = 0): o dono apaga o registro quando o pet some |
| 3 (`sair_do_mundo`) | `0x44B897` | `mov ecx, [esi+0x7F8]` no "sair do mundo"; 17 bytes de assinatura porque os 16 primeiros têm um gêmeo em `0x444355` |

### Fix 3: o que ele faz de verdade (memória viva, só leitura)

- `+0x7F8` é o OBJETO DE CENA: 13 de 15 entidades vivas (monstros, jogadores,
  o próprio personagem) apontavam para o mesmo, vtable `0xEAB1E4`.
- O `vf40` dele (`0x713960`) termina chamando o despachante de eventos
  (`0xA00F00`), então o ECX no retorno é lixo do despachante. O `vf40` não
  toca `+0x7F8` (nem o `0x70CB00` que ele chama).
- O `vf54` repassa o ECX como 2º argumento, tipo ponteiro, do evento global
  `0x105BE10` = **`"cre leave scene"`**.
- Sem o NOP o evento recebe a cena, ainda válida: ela já foi usada
  (`call [[ecx]+0x40]`) ANTES do sítio, e só é zerada depois. Se estivesse
  inválida, o cliente cairia antes, com ou sem o fix.

**Conclusão:** nenhum mecanismo de proteção encontrado; o Fix 3 troca um
ponteiro válido por lixo.

### Os testes no BlazesAPP1 (conta conta08, modo APP, Night Ghost)

| estado (Fix 1/2/3) | o que foi feito | resultado |
|---|---|---|
| 1+2+3 | 3 min de farm, 31 monstros mortos (todos acoplados à cena, então o caminho rodou) | vivo |
| 1 + 3, sem 2 | 2 ciclos desinvocar/invocar o pet (tecla `9`) | **o cliente FECHOU** ~3 s depois de reinvocar (14/10 17:47:48). Sem evento no Log de Aplicativo, sem dump; o bot relogou sozinho |
| 1 só | 3 ciclos, cliente novo | vivo |
| 1+2+3 | 3 ciclos | vivo |
| 1 + 3, sem 2 (a da queda) | 4 ciclos | vivo |

A queda não se repetiu em 10 ciclos nas três combinações, então a causa ficou
sem prova. O cliente que caiu rodava havia horas (810 MB privados) e estava com
o fundo a 60 fps.

### Fix 2 e o `pet_active()` — medido

Com o Fix 2 DESLIGADO, `player+0x10A8` vai a 0 ao desinvocar e volta (com id
novo) ao reinvocar, e `Memory.pet_active()` acompanha (True, False, True), em
todos os ciclos. Com o Fix 2 LIGADO o campo ficou parado em dois de três
ciclos. Isso confirma a hipótese dos 224/225 "pet ativo" do log: o Fix 2 cega o
"pet sumiu, chamar de volta". O Fix 1 NÃO impede o próprio pet de ser gravado
(o campo voltou a cada reinvocação com só o Fix 1).

### O que entrou no bot

Uma caixa por fix na aba Cliente (`pet_fix_1/2/3`). Padrão: 1 e 2 LIGADOS (o
que o PetBug.exe sempre fez), 3 DESLIGADO pelo exposto acima. Salvar aplica os
ligados nos clientes abertos e o supervisor a cada sessão; desligar não desfaz
(vale para o próximo cliente). Nenhum dos três toca o crash real desta máquina
(`0xA8A922`, `malloc` do motor devolvendo NULL num processo de 32 bits).

## A COLETA — o Fix 1 sem o vazamento de pets (24-25/10/2026)

### O defeito, medido

Pedido do usuário: as contas paradas no mesmo spot (APP) e em Stone (Igni,
loja) ficavam cada vez mais lentas, com *"N versões dos mesmos pets"* na tela.
A árvore de entidades do cliente (`[0x1144BEC]+0x164`, o `std::map` de
`gerente+0x158`) mediu, nos 9 clientes abertos:

| conta | tempo aberta | entidades | o que se repetia |
|---|---|---|---|
| Igni001 / Igni002 (Stone) | ~41 h | 4847 / 4883 | ~4600 pets, 3140 num ponto só (286,-512) |
| Igni003 (Stone) | ~1 h | 3816 | 3140 num ponto |
| BlazesAPP1 / WizzOfBlazes (APP, mesmo spot) | ~30 h | 952 / 963 | AMOGUS 262x, outro pet 640x |
| WizzOfBlazes5 (aberta 12h) | ~12 h | 136 | 79 cópias |
| conta11 (BC, troca de mapa) | ~26 h | 59 | — |

Toda cópia tinha **id próprio**, vtable `0xE9FE44` (`CGameNpc`), HP máx 243 e
o MESMO dono em `+0xFAC`. A memória do processo acompanhava (Igni001 859 MB,
contra ~300 MB das limpas) e os clientes cheios ficavam num núcleo inteiro.

### A causa: o Fix 1 tira o único caminho que apaga o pet

`0x9D0030` é `CGSSceneMgrClt::RemoveEntity(id, flag)`. O pet só é apagado por
dois caminhos, e os dois leem o campo que o Fix 1 nunca deixa gravar:

    0x9CFAF1  OnSmallPet, "pet sai da visão":  if (dono+0x10A8) RemoveEntity(dono+0x10A8, 1)
    0x9D00DF  RemoveEntity(dono), ramo usuário: if (dono+0x10A8) RemoveEntity(dono+0x10A8, 1)

Com `+0x10A8` sempre 0, todo pet que sai da visão fica na cena para sempre.
Ligar e desligar o petbug NÃO limparia nada: restaurar os bytes só vale para os
pets que entrarem depois; os órfãos não têm mais quem aponte para eles.

### A correção: o id vai para uma tabela nossa (`core/coleta_de_pets.py`)

| sítio | era | vira |
|---|---|---|
| `0x9CFA0B` (Fix 1) | 6 NOPs | `call guardar` — `tabela[dono.id] = pet.id` |
| `0x9CFAF1` | `cmp [edi+0x10A8], 0` | `call buscar_edi` — `ULTIMO = tabela.tirar(dono.id)`, ZF igual |
| `0x9CFB0A` | `mov ecx, [edi+0x10A8]` | `mov ecx, [ULTIMO]` |
| `0x9D00DF` | `cmp [esi+0x10A8], ebx` | `call buscar_esi` |
| `0x9D00FF` | `mov ecx, [esi+0x10A8]` | `mov ecx, [ULTIMO]` |

`+0x10A8` continua ZERO para todo o resto — `GetPet` (`0x4578F0`) e o
**religar** do pet quando o dono entra na visão (`0x9D096E`, `SetMaster`) — e
é isso que o Fix 1 protege. O `0x9D096E` foi deixado de fora DE PROPÓSITO:
redirecioná-lo religaria o pet ao dono.

Os sítios trocam com as threads do cliente SUSPENSAS e nenhuma com EIP dentro
deles; cada byte é conferido antes. O `patch_do_cliente` reconhece o Fix 1
desviado como "já estava" (sem isso, todo reaplicar dizia RECUSADO).

### A limpeza: o que já vazou, e a rede de segurança

Gancho na entrada de `0x00B35DC0` (`Render3DEnvironment`, 1x por quadro, na
thread do jogo; bytes roubados `6A FF 68 B0 B7 E3 00`, sem salto para dentro
deles). O Python escreve (id, dono) e o cave chama `RemoveEntity(id, 1)` — o
caminho vanilla, que NÃO envia pacote — depois de revalidar no jogo: `0x47D460`
acha o id, a vtable é `CGameNpc` e `+0xFAC` é o dono esperado. `flag=1` só põe
o id na lista "wait for delete" (`cena+0x1B8`); o tique da cena destrói 3-5 s
depois. `flag=0` foi descartado: destrói e depois usa o ponteiro liberado.

Sai todo pet de terceiro (cópias e o atual — só visual, local; volta ao
reentrar na visão) e as cópias do próprio, NUNCA o atual (`eu+0x10A8`, que o
SetPet grava e o patch não toca). Sem saber qual é o atual, nenhum pet próprio
sai.

**AO VIVO:** 16.640 pets removidos em 9 clientes, zero pulados, zero quedas.
Igni003 3816 -> 165, Igni001 4847 -> 255, Igni002 4883 -> 264, BlazesAPP1 952
-> 16; pet próprio preservado nas 4 contas que têm. O usuário sentiu a
diferença no Igni003; os 9-12 fps que sobraram em Stone são a multidão REAL
(o remédio para isso é o F12, hoje só na cave por decisão dele).

**A COLETA AO VIVO (Igni003, 25/10/2026 00:11):** em 4 min, 18 pets guardados
e 18 coletados pelo próprio cliente; a árvore caiu de 223 para 212 enquanto os
dois Igni de controle, sem a coleta, subiam ~50 entidades/h.

**A FAXINA (`bot/faxina_de_pets.py`)**, uma thread a cada 5 min por conta:
instala a coleta onde faltar (cliente aberto antes desta versão) e, acima de
**1000 entidades**, faz a limpeza radical — pedido do usuário: *"para casos
extremos como os de mais de 2000/3000 entidades eu preciso que seja mais
radical"*. Não mora no sentinela porque ele é proibido de ler memória e tem de
voltar em segundos.

**Hipótese não medida:** o crash `0xA8A922` acima é `malloc` devolvendo NULL
num processo de 32 bits, e milhares de entidades vazadas são exatamente o que
enche esse espaço. Se as quedas de cliente de longa duração caírem depois da
coleta, é por isso.
