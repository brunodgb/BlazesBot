# O jogo fechava quando a tela acordava — decisões

Código: `blazesbot/core/queda_ao_acordar_a_tela.py`. Interruptor `ATIVADO`.

## O sintoma (19/12/2026)

O usuário, o Bob e outros jogadores: com "desligar vídeo" ligado no Windows, ao
mexer no PC a tela acorda e a maioria das janelas do Talisman fecha, às vezes
todas. Acontecia antes do bot existir, então a opção ficava desligada e os
monitores gastavam energia o dia inteiro.

São DOIS defeitos: um no Windows (o dos dumps) e um no jogo (fecha calado).

## Defeito 1, na `d3d8.dll`: medido nos dumps

Três `client.exe` morreram no mesmo segundo (12/12/2026, 03:17:44) com
`c000041d` e `eip = 0`. Os três dumps de `%LOCALAPPDATA%\CrashDumps` têm a mesma
pilha, numa thread do threadpool: `dxcore.dll` → `d3d8.dll+0x128B0` → endereço 0.

- `d3d8+0x13815` registra a rotina `0x128B0` com `D3DKMTRegisterTrimNotification`.
  O contexto nos dumps é `[dispositivo, 1, 0, 0]`: um aviso de trim periódico.
- A rotina faz `mov esi, [dispositivo+0x8BC]` e `call esi` sem testar. Nos três
  dumps `esi = 0`: o driver da NVIDIA não oferece essa função.
- `d3d8.dll` 10.0.26100.9278, a mesma do disco hoje. O jogo não participa.

As quedas de 15/12 (`client.exe+0x6D9D92`, `c000000d`) e 16/12 (heap) são OUTROS
defeitos, do próprio jogo. Este conserto não mexe neles.

## O conserto do defeito 1

Dez bytes no lugar de `mov ecx,esi / call [guarda CFG] / call esi`:

    85 F6  test esi,esi
    74 04  jz   +4
    FF D6  call esi
    EB 02  jmp  +2
    59 59  pop ecx / pop ecx

- **Os dois `pop` são obrigatórios.** Quem limpa os argumentos é a função chamada
  (stdcall). Pular a chamada sem tirá-los faria o `pop esi` do fim devolver lixo
  à thread do Windows.
- **A guarda do CFG sai** porque o `client.exe` não usa CFG.
- **A função que existir continua sendo chamada** (outro driver, outro PC).
- **Versão diferente da `d3d8.dll`: não escreve.** A assinatura deixa livres só os
  deslocamentos e tem de aparecer exatamente uma vez.
- **Um vigia, e não a chegada ao mundo:** a queda atinge toda janela aberta, com ou
  sem conta no bot, e o relogin abre processo sem conserto.

## Defeito 2, no próprio jogo: ele desiste no primeiro erro

Com o defeito 1 já corrigido, o primeiro teste real (19/12, 03:24) ainda fechou 4
de 11 janelas, 4 s depois de a tela acender e SEM erro nenhum no Windows. No código:

- `client.exe+0x735F2C` trata "placa perdida" (espera) e "precisa reiniciar", que
  chama o `Reset` em `+0x734530`. Se o `Reset` falha, a função de desenho devolve erro.
- `client.exe+0x72E31E` recebe esse erro, escreve `D3D8::RenderScene error.` e manda
  `WM_CLOSE` para a própria janela. O jogo se fecha como se o usuário tivesse pedido.

**Conserto: 1 byte.** Em `+0x72E320` o `jge` (desenhou) vira `jmp`: a falha é ignorada e
o quadro seguinte tenta outra vez. O mesmo teste existe em `+0x7367C7`, no laço do
exemplo da Microsoft que o jogo herdou; não foi tocado.

Limite: se a placa nunca voltar, a janela fica parada em vez de fechar.

## A prova

Processo de 32 bits que carrega a mesma `d3d8.dll` e chama a rotina como o Windows:

| `d3d8` | driver sem a função | driver com a função |
|---|---|---|
| original | morre no 1º aviso | chamada 2000 de 2000 |
| corrigida | 2000 avisos sem queda | chamada 2000 de 2000 |

No jogo, 19/12, apagando as telas pelo Windows com 11 janelas abertas:

| conserto | tela apagada | vivas ao acordar |
|---|---|---|
| só o 1 | 45 s | 7 de 11 |
| 1 e 2 | 8 s | 11 de 11 |
| 1 e 2 | 31 s | 11 de 11 |
| 1 e 2 | 120 s | 11 de 11 |

Nas três últimas todas voltaram a desenhar, conferido por duas capturas de cada janela.

## Com a tela apagada o bot ficava cego (19/12/2026)

As provas acima só mostram que o jogo não fecha. Com as telas apagadas das 04:12 às
12:28, `conta01` e `conta02` convidaram os reseters ~270 vezes a cada 10 min sem nenhum
aceite, e cinco contas não saíram do login. Quando a tela voltou, aceitaram na hora.

Medido com a tela apagada, 11 janelas, 20 s: o jogo segue a 30 quadros/s, e BitBlt e
PrintWindow devolvem a mesma imagem para sempre. No programa de teste com a mesma
`d3d8.dll`, `TestCooperativeLevel` e `Present` respondem OK e o backbuffer está certo: é o
Windows que não repassa o quadro à janela. Como a foto velha não é preta, ela passava por
imagem boa, e desde 13/10 o reseter com imagem boa e sem caixa espera.

**Conserto:** `core/captura_pelo_jogo.py`. Com a tela apagada (o Windows avisa,
`GUID_CONSOLE_DISPLAY_STATE`) a captura copia o backbuffer por dentro, pelo ClientGate.
Se não der, responde "sem imagem", nunca a foto velha.

| medida | resultado |
|---|---|
| tela acesa, contra o BitBlt | 11 de 11 iguais (diferença média até 0,02) |
| tela apagada 25 s | 11 de 11 com imagem nova a cada segundo, 30 a 66 ms por foto |
| custo da cópia no programa de teste | 0,4 ms |
| `Reset` com a cópia viva | 4 de 4 OK |
| ao acender | até ~5 s sem imagem em algumas janelas, depois normal; 11 de 11 vivas |

**Ao vivo, 19/12, telas apagadas das 13:00 às 13:31 e das 13:36 às 13:51:** convites aceitos,
runs de BC e HH concluídas, cinco contas passaram da fila ao mundo (13:49 a 13:50) e o time do
APP se formou. 13 de 13 clientes vivos depois de acordar.

- **A foto pode falhar por um instante** (a trava do gate tem teto de 0,3 s). Às 13:42 três
  contas na fila seguiram às cegas por um ciclo, sem perder o lugar, e voltaram a ler a fila.
- **Ao acordar, o jogo congela alguns segundos:** o conta01 travou na travessia por 30 s e
  retomou sozinho.
- **Login do zero (`conta17`, 14:09):** com a tela apagada o cliente abriu, a tela de login
  foi reconhecida e o usuário foi digitado e conferido pela imagem. Um toque no PC acendeu a tela
  às 14:09:55, na hora da senha; o resto, até a fila às 14:09:58, caiu nos 6 s em que a foto
  ainda vem do jogo.
- **Não medido:** o relogin depois de uma queda real com a tela apagada.

## Reprovado

- **Desligar o monitor pelo cabo (DDC, VCP `D6`):** no LG ultrawide (DisplayPort) o monitor
  some do Windows, as janelas mudam de lugar e só o botão dele o traz de volta.

- **Só deixar a tela ligada:** é o que se fazia; o custo são os monitores acesos.
- **Trocar a `d3d8.dll` por um conversor para d3d9** na pasta do jogo: muda todo o
  desenho do cliente, que o bot lê por captura, para consertar uma chamada.
