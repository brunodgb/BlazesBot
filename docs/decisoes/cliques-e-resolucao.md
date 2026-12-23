# Cliques, entrada da cave e resolução — decisões e medições

> Recortado do `CLAUDE.md` em 14/08/2026, **verbatim**. O
> `CLAUDE.md` guarda a REGRA em uma ou duas linhas e aponta para cá; aqui
> fica a MEDIÇÃO que sustenta cada uma. Leia antes de mexer nesta área —
> quase toda decisão aqui já foi tentada do outro jeito e reprovou.

- **EXPERIMENTO — o clique DIREITO sai em rajada de 4**
  (`inputs.CLIQUES_DIREITOS_POR_TENTATIVA = 4`, pedido do usuário). Vale para
  TODO clique direito do bot: NPC, Altar Stone, saída da cave e movimento pelo
  mapa. Voltar ao de sempre é pôr `1` — mesmo molde do `MODO_DE_CLIQUE`.
  - **A aposta:** medido, o MESMO clique na MESMA coordenada abre o diálogo
    **78% das vezes** fora do instante ruim. Um em cada cinco se perde sem nada
    estar errado com a coordenada; repetir rápido aposta que parte desses 22% é
    o cliente engolindo a mensagem.
  - **Custo medido: 27,8 ms → 156,4 ms por clique direito** (cada um é
    `SendMessageW` SÍNCRONO, então são quatro idas e voltas). Perto dos 368 ms
    de mediana da abertura do diálogo, cabe.
  - **NÃO se aplica ao clique ESQUERDO**, e a assimetria é deliberada: o
    esquerdo tem efeito POR CLIQUE. Quatro cliques num item da grade de venda
    gastariam quatro da contagem configurada pelo usuário; quatro no link de um
    NPC repetiriam o pedido. Travado por teste.
  - **NÃO se aplica ao MOVIMENTO PELO MINIMAPA** (`ctx.right_click(ponto,
    repetir=False)`, nos dois pontos do `navigation.py`). Ali cada clique é uma
    ORDEM DE ANDAR: o pixel foi calculado a partir da posição ATUAL, e entre um
    clique e o seguinte o personagem já saiu do lugar — o 2º, 3º e 4º apontam
    para um destino deslocado. O usuário sentiu isso como "perda de precisão de
    andar pelo mapa". A regra que separa os dois casos: **repetir vale para
    clique que ABRE alguma coisa (o efeito não se acumula), não para clique que
    MOVE.** Travado por teste, inclusive por leitura do fonte — um
    `ctx.right_click(ponto)` novo no laço de movimento reprova.
  - O clique do **mapa-múndi** (`_mover_pelo_mapa`) continua repetindo: ele é
    deliberado, espaçado por `tick(2.0)` e verificado por leitura de posição a
    cada desvio. Se aparecer imprecisão ali também, é a mesma correção.
  - **O RISCO A VIGIAR é clique que ALTERNA estado.** Um menu que abre no
    primeiro clique e fecha no segundo termina FECHADO com número par. O caso
    concreto é `team.py`, que clica no próprio retrato para abrir o menu de sair
    do time — e é esse menu que reseta o boss. Se o reset parar de funcionar, é
    o primeiro lugar a olhar.
- **MEDIDO — o clique direito NÃO era o gargalo da entrada; o teto fixo era.**
  Run de validação de 13/08/2026 (`logs/dev/blazes-dev.jsonl`, fase ENTRAR, 26
  min): **292 aberturas reais**, min 210 / mediana 368 / max 588 ms. **189 delas
  (65%) estavam acima do teto fixo antigo de 350 ms** e eram jogadas fora por
  impaciência — na tela isso parecia exatamente "ele tenta clicar e não abre".
  O teto adaptativo resolveu essa metade, e **nada em `inputs.py` precisou
  mudar** (`MODO_DE_CLIQUE` segue em `"sendmessage"`).
- **A falha ANDOU DE LUGAR: agora é o clique no LINK, e está medida.** Na mesma
  run, ZERO entradas em 26 minutos. O diálogo abre, o link é clicado, o
  personagem não entra. E a taxa de abertura do clique direito separa os dois
  momentos de forma que não é ruído:
  ```
  clique direito LOGO APÓS um clique no link :  41/291 = 14%
  clique direito em qualquer outro momento   : 251/320 = 78%
  ```
  Cinco vezes e meia. Não é recarga do NPC — fora daquele instante o MESMO
  clique, na MESMA coordenada, abre 78% das vezes. Algo fica na tela depois do
  clique no link e engole o clique seguinte por cerca de um segundo.
  - **O candidato concreto:** `coords.cave_enter_confirm` = **(258,364)**,
    medido em 1024x768 (a resolução do cliente da run, então vale literal) e
    **nunca lido por código nenhum** — grep completo acha só a definição. O link
    que a descoberta por imagem encontra fica em **(302,365)**: mesma linha, 44
    px ao lado. Ou existe um passo de confirmação que alguém mediu e nunca ligou
    no fluxo, ou aquilo é medição velha do próprio link. **As duas levam a
    lugares opostos e nenhuma está provada** — não amarrar o clique em (258,364)
    sem a foto (ver abaixo): se não houver caixa, esse clique cai na cena 3D e o
    personagem anda, que é justamente o que o bot evita hoje.
  - Outro suspeito a conferir na mesma foto: o personagem está **montado**
    durante toda a tentativa (`falar_com_npc` chama `garantir_montaria_para_andar`).
- **RESOLUÇÃO: existe UM modelo, e ele mora no `coords.py`** — âncora +
  deslocamento FIXO em pixels. A descoberta que abre aquele arquivo é que a UI
  do jogo **não escala**: mais resolução dá mais cenário, não elementos maiores.
  Todo ponto novo tem que entrar por `_from_base(x, y, âncora)`, nunca por conta
  feita à mão em quem usa. 1024x768 é a base MEDIDA, não a única suportada.
  - **`coords.npc_padrao` = `_from_base(482, 353, C)`** nasceu de uma violação
    dessa regra: `ui_service._ponto_padrao_do_npc` calculava
    `(largura//2 - 30, int(altura*0.46))` — **X ancorado (certo) e Y
    proporcional (errado), os dois modelos no mesmo cálculo**. A 1024x768 os
    dois dão o MESMO número (`int(768*0.46) = 353 = 384-31`), então a troca é
    não-regressão provada na resolução validada; fora dela a proporção erra, e o
    erro cresce com a tela: **13 px a 1920x1080**, 10 px a 1280x1024, 7 px para
    o outro lado a 800x600. Num NPC de algumas dezenas de pixels isso come a
    margem — e come na entrada da cave, que ainda aplica `alturaDif=-48` por
    cima. Travado por teste (`test_coords.py`), inclusive o número da divergência.
  - **O deslocamento vencedor da amostragem é PORTÁVEL entre resoluções** pelo
    mesmo motivo (elemento de tamanho fixo, deslocamento de tamanho fixo), e por
    isso o raio/passo do grid são em pixels. Mas a resolução da medição vai
    gravada no arquivo e no resumo: se um dia duas amostragens se contradisserem,
    é esse campo que denuncia a causa.
- **Cliques de mouse são SÍNCRONOS via SendMessageW (nunca movem o cursor
  físico).** `_prime_cursor` manda `WM_SETCURSOR` + `WM_MOUSEMOVE`, ambos via
  `SendMessageW` com a coordenada no `lParam`; depois o `_click` manda
  `WM_LBUTTONDOWN/UP` (ou `WM_RBUTTONDOWN/UP`) também via `SendMessageW`, com um
  `sleep(jitter(...))` curto (0.03s) entre DOWN e UP. Coordenadas no espaço
  client. É o comportamento ORIGINAL do bot (BlazesBot18-22), que funcionava —
  voltamos a ele.

  **INTERRUPTOR `MODO_DE_CLIQUE`** (topo do `inputs.py`), pedido do usuário para
  experimentar sem arriscar o que funciona: `"sendmessage"` é o de sempre e o
  padrão; `"sendmessage_repetido"` reafirma o `WM_MOUSEMOVE` colado ao botão.
  A hipótese do experimento vem de uma observação medida pelo usuário: **com o
  cursor FÍSICO sobre a janela, o clique acontece ONDE O CURSOR ESTÁ**, não na
  coordenada enviada — ou seja, o cliente lê a posição de outro lugar que não o
  `lParam` do botão. Pesquisa de agosto/2026 confirma que jogos que leem
  `GetCursorPos` **exigem detour dessa função**, ou seja DLL — descartado pelo
  usuário. **Não existe biblioteca Python que resolva**: é arquitetura Win32.
  E todas as dependências já estão em versão atual (opencv 5.0.0.93, numpy
  2.5.1, pymem 1.14.0, PyQt6 6.11.0, pywebview 6.2.1, pywin32 312) — não há
  ganho em atualizar.

    **NOTA HISTÓRICA — o "segundo mouse virtual" (inline hook) e o PostMessage
  foram DESLIGADOS.**
  Depois do SendMessageW original, chegamos a implementar e testar duas
  alternativas que não funcionaram bem em produção:
  (1) **PostMessage puro com coordenada no `lParam`** — o jogo resolve PARTE
  dos cliques por `GetMessagePos` (que o PostMessage preenche), mas em outros
  (como o Altar Stone, `altar_npc`) o clique caía onde o cursor FÍSICO estava,
  não abrindo o diálogo;
  (2) um DLL de 32 bits (`blazesbot/native/cursor_hook.c` → `cursor_hook.dll`)
  que fazia **Inline Hook direto nas FUNÇÕES `user32!GetCursorPos` e
  `user32!SetCursorPos`** no processo do jogo (GetCursorPos devolve posição
  VIRTUAL enquanto o bot clica; SetCursorPos é engolido), injetado por um EXE
  de 32 bits (`injector.exe`, porque o bot é 64-bit e o `pymem.inject_dll`
  resolve LoadLibrary no host — endereço inválido no processo 32-bit via
  WOW64), comunicando via mapeamento compartilhado por PID
  (`Local\BlazesBotHook_<pid>`, struct `{active,x,y,status}`). Os prologues
  reais do user32 (dump `injector.exe --prologue`, Win11): `GetCursorPos` =
  `8B FF 55 8B EC` (5 B) e `SetCursorPos` = `FF 25 C4 BD 54 76` (6 B); o
  `install_inline` reconhecia os dois + a variante clássica `64 A1 2C 00 00 00`.
  **Mesmo com os hooks instalados (status SIM/SIM, injeção ok), o resultado em
  produção continuou problemático.** O usuário então confirmou que o ORIGINAL,
  `SendMessageW` síncrono, era o que funcionava — e é o caminho de clique atual
  em `inputs.py` (acima).
  **O código da DLL foi REMOVIDO do repositório** em 2026-08-16 após o
  abandono. A implementação (`cursor_hook.py`, `cursor_hook.c`, `injector.*`,
  `compilar.bat`, scripts de teste `.bat`) foi apagada — consulte
  `docs/decisoes/dll-cursor-hook.md` para o registro completo da decisão.

## A rajada de clique direito passou a PERGUNTAR — 11/09/2026

### O piso medido

Telemetria de 09 e 10/09/2026 (`logs/latencia/latencia.jsonl`, 81,6 milhões de
chamadas cronometradas):

| o que | n | média | mínimo |
|---|---|---|---|
| `Input._click_postmessage_puro` (o clique em si) | 957.315 | 2,68 ms | 2,04 ms |
| `Input.right_click` (a rajada inteira) | 116.666 | 295,93 ms | 2,08 ms |
| `UIDoJogo._abrir_dialogo_e_clicar` | 64.076 | 491,26 ms | **424,32 ms** |
| `UIDoJogo.dialogo_esta_aberto` (a pergunta) | 224.353 | 27,61 ms | 0,02 ms |

**O mínimo de 424 ms é a assinatura do desperdício:** nenhuma conversa com NPC
no bot inteiro custou menos que a rajada cega, porque a rajada cega ERA o piso.
Dez cliques a 44 ms de espaçamento são 396 ms pagos sempre, inclusive quando o
primeiro já abriu o diálogo.

### A conta que decidiu

Perguntar custa **27,61 ms** e responde. Esperar um espaçamento custa **44 ms** e
não responde. Então perguntar entre os cliques é mais barato que o silêncio
entre eles — e é a regra da casa (*"onde havia espera cega, agora se PERGUNTA"*)
aplicada ao maior custo fixo do caminho quente.

| cenário | antes | agora |
|---|---|---|
| abre no 1º clique (caso comum) | 424 ms | ~30 ms |
| abre no 3º clique | 424 ms | ~150 ms |
| nunca abre (3,9% das rajadas) | ~420 ms + teto | ~743 ms + teto |

O pior caso ficou mais caro, e é aceito: ele acontece em 2.473 de 64.076
rajadas, e o tempo a mais é gasto PERGUNTANDO — que é o que pega o diálogo
atrasado, em vez de dormir até o fim e perguntar uma vez só.

### `CLIQUES_DIREITOS_POR_TENTATIVA` virou TETO

Com a rajada cega, subir o número custava 44 ms por clique em TODA conversa do
bot. Com a pergunta no meio, quem abre no primeiro clique não paga os outros
nove. O 10 continua lá, e agora é de graça.

### O que NÃO mudou

* **Sem captura, a rajada sai inteira e cega.** Cliente minimizado é modo normal
  de operação deste bot: ali `capture_window` devolve quadro preto e nenhum
  template casa. Recusar a rajada nesse caso deixaria a entrada na cave
  impossível, então a aposta original continua valendo onde não há o que
  perguntar.
* **O clique continua sendo um só por vez** (`repetir=False`): a repetição
  passou a ser do laço, e quem a controla é a resposta, não o relógio.
* **`_esperar_o_dialogo` continua atrás**, com o teto adaptativo: o diálogo pode
  chegar depois do último clique, e é ele quem conta as falhas seguidas.

### Travado por

`test_rajada_de_npc` (removido em 06/10/2026) — para no clique que abriu, espaçamento só entre
cliques, teto de cliques respeitado, rajada inteira quando não há imagem, e a
integração em `_clicar_no_npc_e_no_link` (que não pode voltar a clicar cego).
O interruptor `PERGUNTAR_ENTRE_OS_CLIQUES = False` devolve o comportamento
antigo inteiro.


## O menu do convite muda de tamanho com a distância — 16/09/2026

### O sintoma

O APP não montava o time. O convite sai pelo menu de contexto da entrada na
Block list (`TeamService._enviar_convite`), e o clique em "Team up" é um
deslocamento medido a partir do clique direito: `(32, 75)`.

### A medição

O usuário mandou o print do menu aberto com o convidado PERTO. O cliente
acrescenta as opções que só existem com o personagem à vista, e o menu passa de
7 para 12 itens:

|        | LONGE, 7 itens | PERTO, 12 itens |
|--------|----------------|-----------------|
| +13    | [nick]         | [nick]          |
| +33    | Copy Name      | Follow          |
| +54    | ---------      | Copy Name       |
| **+75**| **Team up**    | View Equipment  |
| +96    | Whisper        | ---------       |
| +117   | Add Foe        | Trade           |
| **+138**| Recruit Apprentice | **Team up** |
| +159…  | —              | Duel, Whisper, Add Foe, Apply to Master, Recruit Apprentice |

O passo é de ~21 px nos dois. No menu longo, o deslocamento de `+75` cai em
**"View Equipment"**: abre a janela de equipamento e convite nenhum sai.

Isso não é caso de borda do APP — é o caso NORMAL dele: *"normalmente o APP é o
que vai estar perto"*. O BC nunca viu o problema porque lá o convidado é a conta
de reset, parada do outro lado do mapa.

### Por que medir a altura, e não escolher por ecossistema

"O APP usa o longo, o BC usa o curto" seria uma regra sobre o ecossistema,
quando o que manda é a DISTÂNCIA — o seguidor do APP pode estar longe (morto,
em outro mapa) e o convite sairia errado do mesmo jeito.

Não há recorte do menu em disco (`menu_team_up.png` é carregado e não existe),
mas uma caixa opaca sobre a cena 3D muda toda linha que cobre. `altura_da_mudanca`
conta as linhas SEGUIDAS que mudaram entre o quadro de antes do clique direito e
o de depois: ~150 px no menu curto, ~250 px no longo, limiar em 200.

Captura não é dependência nova aqui: `_enviar_convite` já **precisa** de captura
para achar a Block list por template (`_pontos("block_list")`). Se ela falhar, a
função já devolvia `False` antes de chegar no menu. O quadro de antes é o MESMO
que localiza a lista — nenhuma captura a mais.

### Errar para o curto é o lado barato

A assimetria decide os empates, e é por isso que todo "não sei" fica no curto:

* deslocamento curto no menu longo → **"View Equipment"**, uma janela que o
  `_fechar_janelas` seguinte fecha;
* deslocamento longo no menu curto → **"Recruit Apprentice"**, um pedido de
  aprendiz para a outra conta — que é justamente a conta com um aceitador de
  caixa rodando.

Daí as três recusas: sem quadro, recorte fora da tela, e régua que bateu no fim
sem nunca parar (a tela inteira mudando é a cena, não um menu).

### Travado por

`test_menu_do_convite` (removido em 06/10/2026) — os dois menus medidos caem de lados opostos do
limiar, a régua para na primeira linha igual (mob passando mais abaixo não
estica a caixa), e o quadro de ANTES é capturado antes do clique direito. Esse
último é auto-sabotagem: capturar depois compararia o menu com ele mesmo, a
régua daria zero e todo menu pareceria curto — sem nenhum sintoma novo.

## 06/10/2026 (noite) — o aumento da janela abaixo de 1024x768 volta

Pedido do usuário: *"eu tinha gostado daquele sistema de, caso seja menor que
1024, fazer o jogo ficar 1024x768, estava funcionando bem"*. Ele tinha saído
no commit fa289a2 por causa do notebook do amigo (abaixo); o código nunca foi
commitado, então foi reconstruído a partir do relato da sessão que o fez.

**O que se sabia, medido pelo usuário em 05/10/2026 (mesma janela, PID 49044):**
`SetWindowPos` de uma vez aumentava a janela, mas o jogo seguia desenhando no
tamanho antigo. Com o ciclo do arrasto (WM_ENTERSIZEMOVE, degraus de 16 px,
WM_EXITSIZEMOVE) o jogo redesenha -- mas só no PRIMEIRO redimensionamento de
cada processo; fechar e reabrir o jogo restaura. Daí a reabertura fria única
(`LoginRenderStale`, a393ff7), que continua valendo — mas sem mais matar o
cliente: agora libera a janela e retrya no mesmo processo.

**O que mudou em relação àquela versão:**

- **Decide pela resolução do JOGO, não pelo cliente.** O defeito do notebook
  (cliente 1024x749 com o jogo em 1024x768) era o bot pedir 1024x768 e o
  Windows recusar. Agora esse caso nem entra: o jogo já está no mínimo e a
  captura compensa o esticado (`core/resolucao.py`).
- **Cabe na área útil do monitor.** O que não cabe fica no máximo possível, e
  a janela só é movida se for preciso para caber -- em vez de pedir um tamanho
  que o Windows corta.
- **Nenhuma dimensão desce:** 1280x720 vira 1280x768.
- **Sem a meia espera cega no fim:** quem confirma é a âncora do login, que
  `resolver_alvos` já espera por até 5 s quando a janela foi ajustada.
- As mensagens do ciclo vão por `SendMessageTimeout` (janela travada não
  prende o login) e só depois de o `Input` conferir que é o jogo.

**Conferido em simulação** (win32 falso): 800x600 numa tela 1920x1080 chega a
1024x768 em 14 degraus -- o mesmo número do log que funcionou às 22:16 de
05/10; 800x600 numa área útil 1366x728 vai a 1024x689 e sobe a janela para
caber; 1280x720 vai a 1280x768. **Falta conferir no jogo:** com o jogo em
800x600, o log deve mostrar "aumentando SÓ a janela do jogo", depois "Janela
do jogo ajustada" e a âncora do login achada.

## 06/10/2026 — tela 1366x768: o jogo estica o quadro, mas lê o mouse cru

**Sintoma (log do amigo, notebook 14"):** 36 de 36 logins falharam com
"Área cliente abaixo de 1024x768 (1024x749)"; antes disso, numa versão sem a
trava, as credenciais iam para o lugar errado ("âncora 195 px longe da
calculada") e a conta voltava para a tela de login 11 vezes seguidas.

**Causa medida, em duas partes:**

1. **O Windows não deixa a janela com moldura passar da altura da tela.** O
   jogo pede cliente 1024x768 (`[Graph] W/H` do `config.ini` dele) e recebe
   1024x749. Redimensionar não resolve: o próprio jogo desfaz o tamanho ao
   terminar de carregar (relato do amigo: "pareceu que ia abrir com uma
   resolução diferente, mas quando o jogo carregou voltou").
2. **O jogo NÃO refaz o layout: ESTICA o quadro de 1024x768 para dentro do
   cliente.** Medido no PID 60752 forçado a 749: a âncora do login sai em
   y=453 (= 464·749/768), erro de pixel 8,1 contra "esticado" e 16,2 contra
   "centrado", e o score do template cai de 0,995 para 0,856 (limiar 0,80).
   Toda coordenada fixa erra até ~19 px no pé da tela.

E ainda: o cliente nasce 640x480 enquanto carrega, e o login media a geometria
nesse instante (coordenadas de 640x480 numa tela que viraria 1024x749).

**A correção (`core/resolucao.py`):** o bot pensa em pixels do JOGO.
`tamanhos(hwnd)` devolve (cliente real, resolução do jogo), a segunda lida do
`config.ini` ao lado do exe do processo. `Input.client_size()` e
`coords_for_window` respondem na resolução do jogo — inclusive durante os
640x480 do carregamento —, e a captura amplia o quadro para ela
(`cv2.INTER_LINEAR`: âncora de volta em (538, 464), score 0,917 a 749 e 0,941
a 700; `INTER_NEAREST` deixava a posição 1 px fora). Nada muda onde cliente e
resolução coincidem. A janela do jogo não é mais tocada.

**O clique NÃO converte — medido, não esquecido.** A primeira versão reduzia o
lParam junto (y·749/768) e o login falhou: o clique na senha caiu fora do campo
e o HOME+DELETE apagou o usuário. Teste que discrimina (PID 58776 a 749, letra
digitada depois de cada clique): clique CRU em (616, 422) caiu no campo de
senha 2 vezes em 2; o REDUZIDO para (616, 412) caiu fora dele. O jogo desenha
esticado mas lê o mouse em pixels dele.

**Validado de ponta a ponta** (cliente NOVO, conta14, até "No mundo como
Igni002"): tela do amigo simulada (nasce 640x480, encolhida para 1024x749 assim
que o jogo cresce) em 16,2 s; normal 1024x768 em 14,3 s.

**Teto conhecido:** janela MAIOR que o `config.ini` (maximizada) não foi
medida e fica como era (pixels do cliente). Ponto da UI do jogo abaixo de
y=749 vai num lParam além da altura do cliente — o "Enter Game" (y=731) passou;
nada mais baixo foi medido.

## 07/10/2026 — o jogo NEM SEMPRE lê o mouse cru: o Enter Game calibra

**Sintoma (notebook do amigo, 1366x768, log `D:\Versoes do Bot\logBob\07-10-26
13-54`):** com o jogo em 1024x768 (cliente 1024x749) login, OK e lista de
servidores passam, mas o Enter Game nunca entra — dezenas de cliques em
(512, 730) cru, já na cadência de 10 s. Com o jogo em 1280x600 (cliente sem
espremer) entrou na primeira, em 1 s. Barra de tarefas e lentidão descartadas
por teste (o usuário pôs o botão atrás da barra e entrou; a cadência nova não
mudou nada). O usuário reproduz "nem sempre" na máquina dele em 1366x768.

**Leitura:** se o jogo converte o mouse do cliente para os pixels dele (como
precisa, para o mouse FÍSICO bater com o quadro espremido), o cru em y=730 vira
730·768/749 ≈ 748,5 — abaixo do botão (template de 22 px, ~719..741). No login o
mesmo erro é ~10 px e cabe na tolerância dos campos; por isso só o Enter Game
falhava. A medição de 06/10 (cru certo) foi com a janela encolhida PELO BOT
depois de aberta — o jogo, ali, não convertia. Os dois comportamentos existem.

**Correção — calibrar, não escolher:** `Input` tem um modo por janela
(`_CLIQUE_REDUZIDO`, chave hwnd + dono atual), aplicado nos dois funis do mouse
(`_click`, `passar_o_mouse`): reduzido = ponto·cliente/jogo. Padrão cru (o que o
login provou). Numa tela espremida, o Enter Game
(`LoginTargeting.clicar_enter_game`) alterna cru/reduzido **só naquele clique**
— login, plaquinha e o resto seguem no modo da janela —, e só TROCA com a
seleção CONFIRMADA na imagem (o clique anterior não entrou; carregando ou
sem imagem, repete o modo), com
`CADENCIA_DO_ENTER_GAME_ESPREMIDO` = 20 s entre tentativas, acima dos 14 s
medidos de clique a "no mundo" no notebook (a seleção ainda aparecia 6 s depois
do clique que entrou). Ao entrar (`fixar_modo_que_entrou`), o modo do último
clique passa a valer para TODO clique daquela janela (BC, APP, deletador) —
só se a entrada veio dentro desses 20 s; depois disso não dá para saber qual
clique entrou, e a janela fica como estava, com aviso. Fora de tela espremida
nada muda.

**Reprovado na revisão, antes do commit:** a primeira versão trocava o modo da
JANELA a cada tentativa e guardava o último tentado — num PC lento, uma
tentativa disparada durante o carregamento gravava o modo errado para horas de
cliques, e um relogin na mesma janela clicava as credenciais no modo trocado.
A segunda trocava o modo mesmo com o mundo carregando (tela que não é a
seleção): carregamento acima de 20 s gravava o clique errado.
**Teto conhecido:** se a seleção continuar VISÍVEL por mais de 20 s depois
do clique que entrou, a troca ainda acontece e o modo pode sair errado --
medido: 6 s visível, 14 s até o mundo.

**De quebra:** o template do Enter Game casou noutro botão, em x=835, e o bot
clicava nele. Agora passa pelo `_anchored` (mesma rede da plaquinha:
`MAX_ANCHOR_DEVIATION`, senão a coordenada calculada).

**Falta conferir no jogo:** no log do notebook, "Clicando em Enter Game ...
(clique reduzido: False)" e depois "(clique reduzido: True)" seguido de "No
mundo como ...". E depois disso, os cliques de NPC/cave daquela janela — eles
passam a sair reduzidos.

## 13/10/2026 — Altar Stone e saída da BC: espiral, ponto aprendido e link pela janela

**Relato:** no PC de um amigo do usuário o bot não abre o diálogo do Altar
Stone nem o do Skull Herald da saída, mesmo em 1024x768. Sem log da falha. O
amigo apontou o mouse no meio dos NPCs: Altar ~(430,380) contra a mira
(429,437); Skull Herald ~(549,305) contra (616,326) -- leitura visual,
aproximada, e a mira de hoje também não é o meio do NPC.

**O que se descartou, e por quê:** spam de clique direito aleatório num
círculo, sem conferir o diálogo (proposto pelo usuário como ideia): não sabe
quando parar, varre ao acaso em vez do mais provável primeiro, e o script
sugerido movia o cursor físico. Projeção pela posição (jacobiano): exigiria
calibrar cada PC. NPC por imagem: os prints que existem mostram os dois NPCs
cobertos pelo diálogo -- fica para quando houver recorte limpo.

**O que entrou:**

- `coords.Anchor.WORLD`: ponto do mundo 3D = centro + deslocamento x altura/768
  (medido nos prints de `D:\Versoes do Bot\Dimensoes`, 0,55x a 1,21x, erro
  < 1%). Altar e saída já usam; em 1024x768 nada muda.
- `halo.espiral`: a mira e voltas densas até 100 px (passo 20, os dois x
  altura/768). Nenhum ponto do disco fica a mais de 13,6 px de uma mira; 97
  pontos. `UIDoJogo._abrir_varrendo`: um clique por ponto e a pergunta "abriu?"
  logo depois; para no primeiro. O ponto que abriu fica guardado por janela e a
  próxima conversa começa nele -- só a primeira paga a varredura.
- Links "Secret Cemetery" e "Leave Bewitcher Cave" pelo TEXTO
  (`link_secret_cemetery.png`, `link_leave_bc.png`: 1,0 no próprio print, no
  máximo 0,53 nos outros) e, de reserva, pela MOLDURA do diálogo
  (`TEMPLATE_ANCHORS["dialogue"]`: -61,+134 e -58,+190). O ponto fixo antigo da
  saída (250,364) estava 31 px acima do link do print (y~395).

**Corrigido no texto:** clique DIREITO no chão não faz andar (dono do jogo);
quem anda é o ESQUERDO.

**Conferir no log:** "Diálogo do Altar Stone abriu em ... no Nº clique da
espiral" na primeira vez; nas seguintes, abre no 1º.

**Revisão antes de fechar (13/10/2026):** sem captura (cliente minimizado) o
link volta ao ponto fixo antigo -- "não sei" não cancela; com quadro e sem
achar, não clica. E o ponto da espiral só é guardado depois que o link é achado
pelo TEXTO (prova de que o diálogo é do NPC certo, e não de outro dentro do
raio); o guardado que não abre é esquecido. Simulado com o Altar em ~(430,380):
abre no 23º clique da espiral, e depois no 1º.

## 13/10/2026 — todo ponto do mundo 3D escala pela altura

`Anchor.WORLD` passou a valer para todos os pontos da cena: `loot`,
`vendor_npc`, `hh_vendor_npc`, `hh_exit_npc`, `npc_padrao` e `cave_enter_npc`
(além de Altar e saída da BC). E as DISTÂNCIAS em pixels da cena escalam junto
(`Coords.escala_do_mundo` = altura/768): o anel do loot
(`catador.RAIOS_DO_ANEL`), o halo da saída da HH, o deslocamento -48 da entrada
da BC (`_ponto_padrao_do_npc`), o raio de busca do Rich e o próprio recorte do
Rich (sprite da cena). Em 1024x768 tudo fica idêntico.

**Conferido nos prints de `D:\Versoes do Bot\Dimensoes`:** com o recorte
escalado, o Rich é achado nos seis tamanhos medidos (0,73x a 1,22x); sem a
escala ele se perde no 1026x558. A mira WORLD fica a ~16-20 px do Rich achado
nos quatro prints da mesma posição -- a distância cresce com a escala, como a
lei prevê.

## 13/10/2026 — auditoria dos cantos da interface

Recorte em volta de cada ponto de HUD no print 1024x768, buscado em sete prints
de outros tamanhos (1022x558 a 1766x933, opção e arrasto), contra o ponto que a
âncora prevê:

- canto superior direito (`minimap_*`, `reset_view`, `surroundings_button`,
  `mouse_park`): em cada print TODOS desviam o mesmo valor (2-7 px) -- o erro
  da estimativa da largura do cliente no print, não da âncora;
- meio de baixo (`hotbar_page_up`): metade desse valor, coerente;
- canto superior esquerdo (`own_portrait`): 0 px.

Nenhuma âncora mudou. `world_map` é ponto dentro do mapa-múndi aberto, que os
prints não mostram -- fica sem auditoria. A âncora de `_from_base` passou a ser
OBRIGATÓRIA: o padrão CENTER deixava ponto novo nascer preso ao centro sem
decisão; nenhum ponto existente dependia dele.

## 13/10/2026 — clique dentro de janela do jogo: relativo à janela achada

O usuário confirmou que TODA janela do jogo se arrasta e a maioria guarda a
última posição. Clique dentro de janela deixou de ser ponto fixo de tela:

- **"Sell Item" do Rich** (`JanelaDeVenda._onde_clicar_no_link_de_vender`): pelo
  texto (`link_sell_item.png`, o da HH, que desceu para `bot/vendedor.py`:
  0,98 no Rich) ou pela moldura do diálogo (-89,+229).
- **Compra da Pedra de Retorno** (`VendorBC.buy_supplies`): "Purchase Item" pelo
  texto (`link_purchase_item.png`) ou pela moldura (-69,+195); a pedra pelo
  ÍCONE (`return_charm.png`), só dentro da grade da janela Buy (uma pedra na
  bolsa aberta também casaria); Buy e Cancel a partir do título da janela
  (`state_buy_window.png`: -69/+64, +493). No print de 07/10/2026 dá pedra em
  (198,358) = 2ª linha/2ª coluna, igual ao ponto fixo antigo.
- **Ok do reviver** (`morte.ok_da_caixa_de_reviver`, BC e ciclo da morte): pela
  caixa (texto "4 minutes later, you will revive...", 1,0 nela e ~0,51 no
  resto; Ok a +63,+135).
- **Painel Surroundings** na navegação (`Navigator._pontos_do_painel`): campo de
  busca e 1º resultado pela âncora do painel, a mesma do `UIDoJogo`.

Sem captura (cliente minimizado), cada um volta ao ponto fixo de antes -- "não
sei" não cancela. Com captura e sem achar a janela, não clica (exceto o Ok do
reviver: personagem morto não anda, e recusar deixaria a conta morta).

O botão Sell e a grade de venda já eram relativos à janela; o plano B fixo deles
só vale quando o PRÓPRIO recorte falta da instalação. Os avisos do login nascem
novos no centro a cada vez e ficam fixos. `confirm_ok` é reserva só com a
memória dizendo que há caixa aberta e sem imagem.

**Revisão adversarial dos commits de 13/10/2026 (corrigido no mesmo dia):**
diálogo aberto pela ESPIRAL só clica o link achado pelo TEXTO -- a moldura casa
em qualquer diálogo, e a espiral pode abrir o de outro NPC dentro do raio (a
moldura fica para quem abriu no ponto conhecido: venda e compra); o ponto em
teste morre ao fim de cada conversa; o Ok do reviver não clica com captura e
sem a caixa (personagem vivo anda); a compra fecha a janela Buy pelo Cancel
quando acha a janela e não acha a pedra; o Surroundings só aperta o botão (que
é liga/desliga) se o painel não estiver visto aberto, e procura duas vezes.

**`BotContext.coords` acompanha o tamanho ao vivo (13/10/2026).** Era calculado
uma vez, na criação: quem arrastasse a janela no meio da sessão (o usuário
confirmou que pode acontecer a qualquer hora) ficava com a cena, os cantos e
os raios no tamanho velho até o relogin. Virou propriedade refeita quando
`input.client_size()` muda. O mapa-múndi já lia o tamanho ao vivo.

**A espiral pula o diálogo de outro NPC na mesma tentativa (13/10/2026).** Com
o link exigido pelo texto, um NPC mais perto da mira que o certo bloquearia a
espiral para sempre (cada tentativa recomeça na mesma ordem e abre o mesmo
diálogo). Agora o diálogo sem o link esperado é fechado e a varredura segue do
ponto seguinte. Simulado: errado no 2º clique, certo no 23º -- um diálogo
fechado, link clicado.

**Clique direito em quem está no raio (dono do jogo, 13/10/2026):** em MONSTRO
tenta atacar, mas em cima da montaria é ignorado; em PET nada acontece; NPC
sempre abre diálogo, e não há outro NPC perto do Altar Stone nem do Skull
Herald da saída. Então o raio de 100 px fica, a espiral garante a MONTARIA
antes de varrer (`garantir_montaria_para_andar`, o portão de sempre) e para se
a posição do personagem mudar -- quem chama volta ao ponto exato e tenta de novo,
e desde 17/10/2026 a tentativa seguinte PULA o ponto que fez o personagem andar
(ver "17/10/2026 — a espiral recomeçava do 1º ponto", abaixo).

## 13/10/2026 (madrugada) — o recorte do "Leave Bewitcher Cave" era fundo vazio

**Sintoma (primeira rodada do usuário em 1024x768):** a run foi até o fim, mas
na saída o bot abria o diálogo do Skull Herald e fechava, abria e fechava.

**Causa:** o `link_leave_bc.png` de ff43aa7 não era o link -- era uma faixa
vazia do fundo do diálogo, 30 px abaixo dele. Casava 1,0 no print de 07/10 só
porque casava consigo mesmo; no diálogo de verdade dava 0,26. Sem o texto, a
espiral concluía "diálogo de outro NPC" e fechava. O mesmo erro gerou o
deslocamento da moldura (-58,190, certo é -60,163) e a afirmação de que o ponto
fixo antigo da saída (250,364) estava 31 px acima do link -- FALSA: ele estava
certo.

**Correção:** recorte refeito do print de 13/10 (`Captura de tela 2026-10-13
031146.png`): 1,0 nele, 0,998 no de 07/10 (mesmo deslocamento -60,+163), 0,59 no
diálogo de ENTRADA da BC e ~0,51 no resto. Os outros cinco recortes do dia
(Secret Cemetery, Purchase Item, título Buy, ícone da pedra, caixa do reviver)
foram conferidos a olho, ampliados: são o que dizem ser.

**A lição:** recorte novo se confere VENDO o recorte e casando em DOIS prints
diferentes do mesmo elemento -- casar 1,0 no próprio print de onde saiu não
prova nada.

## 13/10/2026 — Block list e convite em janela translúcida: comparar só o texto

**Sintoma (usuário em 1280x720, BC; amigo em BC e HH):** a lista de amigos ia
para a aba Block certinha, mas o bot apagava o nick do reseter que JÁ estava lá
e adicionava de novo, abria a caixa de digitar o nick duas vezes (cada clique em
Block abre uma) e a conta de reset ficava clicando no centro da tela.

**Log (conta01/conta13, 03:22-03:23):** "Primeira linha da Block list NÃO é
'Igni001' (semelhança 0.29 / 0.55 / 0.69 / 0.79, limiar 0.97)" com o Igni001 na
lista; "A caixa de digitar o nick não apareceu" com ela aberta; e a conta de
reset clicando o `confirm_ok` às cegas 249 vezes ("tentativa 249/5").

**Causa:** a janela de amigos e a caixa do nick são TRANSLÚCIDAS -- a cena
aparece por trás, e o recorte comparado em cinza muda com o fundo. A caixa
aberta casava 0,774 (limiar 0,80).

**Correção:**
- `vision.mascara_de_texto` / `find_texto` / `regiao_sem_texto`: só os pixels
  claros (texto branco do jogo, >= 200). Medido nos prints de 13/10: caixa
  0,94 contra no máximo 0,30 sem ela; o mesmo nick 1,0; Igni002 contra Igni001
  0,80 (a Block list mantém 0,97). 190 caía na borda suavizada das letras (o
  mesmo nick dava 0,845); de 200 a 220 é estável.
- `LearnedCrops.score` compara a máscara; a linha vazia é "sem pixel de texto".
- A caixa do nick é achada pelo texto, e o bot só aperta Block se não houver
  caixa aberta -- depois pergunta até ela aparecer (teto 1,5 s), no lugar de
  0,5 s fixos e uma olhada só.
- Conta de reset: com imagem de verdade e sem a caixa do convite na tela, NÃO
  clica (espera); só sem imagem (quadro preto) segue o clique pelo anúncio. O
  texto do convite é achado a 0,94 nos prints.

**Do relato do amigo, "clica com o botão direito no lugar errado":** sem log
dele não deu para confirmar; com a linha reconhecida, o clique direito vai na
`primeira_entrada` da lista achada por imagem -- conferir no próximo log.

**Rodada do usuário (conta04, BC, 13/10/2026 08:21-08:39):** 1ª run limpou e
registrou (havia outra conta na lista -- certo); a 2ª removeu e re-adicionou o
Igni002 que JÁ estava lá -- "nick solicitado difere do registrado '(nenhum)';
forçando re-registro SEM comparação visual": o serviço do time foi recriado
entre runs e a guarda de 21/09 (feita para a comparação antiga em cinza, em que
WizzOfBlazes casava com WizzOfBlazes5) nem deixava olhar a lista. 3ª e 4ª:
"semelhança 1.00, nada a remover". Agora a guarda só força o re-registro com um
nick REGISTRADO e diferente; sem registro, a imagem decide (nicks diferentes
mais parecidos medidos: 0,933, limiar 0,97).

## 13/10/2026 — janela arrastada virava "espremida": o config.ini é de todos

**Sintoma (usuário, conta01, janela arrastada, 03:39):** a travessia da cave
ficou indo e voltando entre os waypoints 10 e 11 ("sem progresso indo para
(296, 164)", 9 vezes) -- único registro desse travamento nos logs guardados.

**Rastro:** na saída da run anterior (03:38), a mira da espiral foi (787, 326),
que pela conta do mundo 3D só sai com a tela em 1366x768 -- o tamanho do teste
anterior, gravado no `config.ini`. A janela estava arrastada para outro tamanho.

**Causa:** `tamanhos` chamava de "espremido" todo cliente menor que o
`[Graph] W x H` do `config.ini`. Mas o arquivo é UM para todos os clientes da
instalação (ao vivo: as 9 janelas abertas leem o mesmo, 1280x720) e guarda o
último tamanho escolhido em qualquer um; e janela ARRASTADA cabe na tela e o
jogo a redesenha no tamanho real (prints de Dimensoes). Com a conta errada, o
minimapa era clicado fora do lugar.

**Correção:** espremido só quando a janela NÃO CABE no monitor -- que é o caso
medido em 06/10 (1040x788 num monitor de 768). Conferido ao vivo, só lendo: as
9 janelas cabem e continuam no tamanho real. Teto conhecido: com várias contas
em resoluções diferentes NUM notebook pequeno, o config ainda pode ser o de
outra conta; não visto até hoje.

## 13/10/2026 — a resolução da janela espremida fica presa à JANELA

**Pedido do usuário:** cada janela vista sozinha; o `config.ini` mente quando
outra janela troca de tamanho.

**Reprovado, com medição:** medir o espremido pela imagem da própria janela
(barra do jogo, `state_in_world_bar.png`, casada em escalas 0,80-1,00). Cliente
sintético 1024x768 -> "render 778"; 1024x749 -> 782 (esperado 768). O molde
tem 35 px de altura e o redimensionamento arredonda para pixel inteiro: cada
degrau é 2,9% de escala, maior que o espremido a medir (2,5%). Elemento preso
a canto dá ainda menos sinal (~1 px de diferença). Só voltaria com um elemento
de centenas de px (moldura do login) e passando ANTES no teste offline
1024x749 -> 768 ± 2.

**Correção:** `tamanhos` guarda a resolução por (pid, tamanho do cliente),
lida na PRIMEIRA vez que a janela tem aquele tamanho. Outro cliente que regrava
o `config.ini` não muda mais a janela daqui; trocar a resolução NESTA janela
muda o tamanho do cliente e relê. Teto: janela espremida que o bot vê pela
primeira vez depois de outro cliente ter regravado o arquivo.

## 13/10/2026 — vigia do espremido pela imagem (só loga)

**Teste ao vivo (FausTOP, autorizado pelo usuário):** arrastada em passos
(ENTERSIZEMOVE, SetWindowPos, EXITSIZEMOVE) para 1100x720 -- volta inteira sem
falha (travessia 87 s, altar no 12º clique, saída no 10º). O estado do amigo
(arrastada para 1024x768 e encolhida para 1024x749 SEM o fim de arraste) deixa
o jogo desenhando 1024x768 esticado: barra 0,851 em 35 linhas x 0,973 em 34. O
bot leu 1024x749 real, porque a janela CABE neste monitor -- no notebook do
amigo não cabe, e lá o critério do monitor acerta.

**Usuário:** arraste humano refaz a tela (clicar e soltar já desespreme); o
espremido por arraste é possível mas muito mais raro -- "não é bom descartar".

**Reprovado:** achar o tamanho de desenho na MEMÓRIA. Nenhum par int32 trocou de
1024x768 para 1024x749 depois do arraste que desespremeu (heap realocado);
os pares (1024,749) em 0xade90/0x1aebb8 são o tamanho do CLIENTE, não o de
desenho.

**Feito:** `watchdog.barra_fora_de_escala`, uma vez por minuto por conta, testa
a barra de atalhos do quadro que o bot VÊ em 32..38 linhas. Casar melhor fora
das 35 nativas (margem 0,05) = o jogo desenha num tamanho e o bot lê noutro ->
aviso "ESPREMIDO?" no log. Não decide nada (regra: fonte nova primeiro só
loga). Offline: espremido -> 34 linhas; nativo -> nada; espremido ampliado
certo -> nada; nativo ampliado por engano -> 36 linhas.


## 13/10/2026 — janela fora da tela: o BitBlt ENXERGA; `PrintWindow` reprovado

Hipótese de 06/10 (TAREFAS, PC com vários monitores): "o BitBlt não vê a parte
da janela fora da tela", e por isso o Enter Game caiu na coordenada padrão.
Medido no PC do usuário, cliente no mundo a 1632x918 (janela 1648x957), 10
capturas por caso, BitBlt de hoje (`_raw_capture`) contra `PrintWindow`
(`PW_RENDERFULLCONTENT`) chamado por ctypes:

    caso                                         BitBlt        PrintWindow
    janela dentro do monitor                     6,0 ms  ok    92,8 ms ok
    150 px abaixo do monitor (sem monitor ali)   6,5 ms  ok    92,8 ms ok
    no monitor de 1280x720, quase toda fora      5,8 ms  ok    76,5 ms ok

"ok" = a faixa de 120 px de baixo sai com o mesmo conteúdo de quando a janela
está dentro (média 69,9-70,3, desvio 37-41), conferido no print. Com o DWM, o
BitBlt lê a superfície da janela, não a tela. **A hipótese está refutada**, e o
`PrintWindow` custa de 12 a 15 vezes mais por captura sem ganho nenhum: fica
fora (`TENTAR_PRINTWINDOW` continua valendo só se o pywin32 expuser a função).
A causa daquela queda na coordenada padrão continua sem medida (os logs de
06/10 já não estão no arquivo). Se voltar, a tela que o detector leu na
seleção ("conectado (fila ou personagem)" no lugar de "seleção de personagem")
é a pista: é o template que não casou, não a captura que faltou.

## 13/10/2026 — clique CRU abaixo da altura do cliente: o jogo aceita

O teto de 06/10 ("ponto da UI abaixo de y=749 vai num lParam além da altura do
cliente; nada mais baixo foi medido"), medido: Igni003 no mundo a 1632x918,
cliente encolhido pelo bot para 1632x880, clique cru (`reduzido=False`) no botão
Character da barra de baixo em (903, 890) — 10 px ABAIXO do cliente. Abriu e
fechou a janela Character nas duas vezes (média da região 68,6 → 47,8 → 67,9).
O jogo lê o mouse nos pixels dele, e lParam além do cliente é aceito.

Ressalva: aqui o jogo REFEZ o layout para 880 (barra em y≈855), e no notebook
do amigo ele desenha ESTICADO. O modo reduzido (o que o Enter Game calibra
nesse caso) leva o ponto para dentro do cliente, então os dois ramos estão
cobertos; o que falta é a linha "Modo de clique desta janela" num clique de
barra de atalhos no PC do amigo.

## 13/10/2026 — porta da cave: BC tentava ~1,9 vez por segundo; o que custava

Pedido do usuário: *"na HH as tentativas são muito mais rápidas; queria que a BC
também tivesse essa rapidez... tomando cuidado com os cliques para não andar"*.

A mecânica das duas portas é a MESMA (`_abrir_dialogo_e_clicar`: rajada de
clique direito que pergunta entre os cliques, diálogo conferido, clique no
link). A diferença estava no que cada volta paga. Medido na telemetria de
13/10 (conta04, ~17.600 tentativas na BC):

    tentar_entrar_na_cave ........ 224 ms  (rajada 166 ms = 2,65 perguntas de 39 ms + espaçamento)
    _reconhecer_entrada .......... 263 ms  (a JANELA inteira de 0,25 s, paga em toda tentativa que não entra)
    volta ........................ ~512 ms -> 1,87 tentativas/s (mediana de 54 disputas)

A HH já tinha cortado a janela para 0,12 s em 09/2026 (`TETO_DA_ENTRADA`).

Dois cortes:

1. **BC: janela de reconhecimento 0,25 → 0,12 s.** Das 67 entradas confirmadas
   nos logs de 11-13/10, 17 (25%) levaram mais de 120 ms (máximo 264). Elas não
   se perdem: o topo da volta seguinte lê "Já estou dentro da cave". MAS, ao
   contrário da HH antes da trava, a entrada lenta pode chegar no MEIO da
   tentativa seguinte, e o clique esquerdo no link cairia no chão da cave — o
   personagem andaria. Por isso a BC ganhou a mesma trava da HH entre os dois
   cliques (`ui_service._ainda_estou_fora`: posição na caixa da cave = não
   clica o link; memória, microssegundos; sem posição, segue).
2. **As duas: "o diálogo abriu?" olha primeiro onde ele abriu da última vez**
   (`ui_do_jogo.REGIAO_DO_DIALOGO_PRIMEIRO`). A moldura era procurada na tela
   inteira a cada pergunta. Medido ao vivo na Igni003 (1632x918): tela inteira
   23-36 ms, região 4,7-6,7 ms (o resto é a captura). Errar a região só pode dar
   "não abriu" — o link não é clicado, o lado seguro —, e a cada 3 erros
   seguidos a tela inteira é lida de novo (conferido ao vivo: diálogo fechado →
   região "não" em 5 ms, terceira volta pela tela inteira em 26 ms).

Estimativa (não medida em disputa ainda): BC ~512 → ~300 ms por volta
(~3 tentativas/s); HH ganha só o item 2. A conferência é a linha "DENTRO da
cave na tentativa N (T s de disputa)" — N/T era 1,87 de mediana.

## 17/10/2026 — log de um amigo: diagnóstico do clique no mundo 3D

Noite inteira de um amigo (monitor 1366x768) sem vender, com a entrada da BC
6 h sem abrir o diálogo e a saída travada ~10 min duas vezes. Os pontos de
clique do log batem ao pixel com `Coords(1280,600)` e depois `Coords(1280,689)`
— **não** com 1024x749, como se supôs no início. O cliente trocou de tamanho
no meio da sessão sem nenhuma linha de log, e 689 fica abaixo dos 720 que a
janela Sell precisa (o botão Sell da HH foi calculado em y=710).

Hipóteses que o log NÃO separa: (1) mira do ponto único; (2) com
`postmessage_puro`, o clique direito em NPC 3D caindo onde o cursor físico está
— a janela 1296x728 cobria a tela quase toda, e o amigo relatou que "mouse em
cima do NPC" e "clicar fora da tela" destravavam; (3) jogador na frente.

Por isso entraram três registros, todos só leitura e sem número novo:

- `BotContext.coords`: "Cliente do jogo mudou de AxB para CxD";
- `login_targeting.garantir_area_cliente_minima`: aviso quando a altura fica
  abaixo de `ALTURA_MINIMA_DO_JOGO` (antes só havia erro para a largura);
- `ui_do_jogo._registrar_cursor_e_alvo`: na 1ª falha seguida de diálogo e a
  cada 25, "Diálogo sem abrir: cursor físico em (x,y), DENTRO/fora da janela |
  alvo selecionado ...". Ler o cursor não fere a regra de nunca MOVÊ-lo.

A conferência é a próxima rodada: se as falhas vierem com o cursor DENTRO e
pararem com ele fora, a hipótese (2) está medida.

## 17/10/2026 — a espiral recomeçava do 1º ponto

No mesmo log do amigo (1280x689), a saída da BC travou ~10 min duas vezes:
de 198 tentativas, 196 logaram "o personagem saiu de (81,-398)" logo no 2º
ponto. Cada tentativa voltava ao ponto exato e recomeçava a espiral do 1º — o
clique que andava —, e a 1ª volta nunca era varrida. Os acertos medidos em 689
ficam todos na 1ª volta (pontos 3 a 9, r≈18 px), nunca no centro. As duas
travadas foram as duas runs com a bolsa cheia ("Your item box is full", sem
package_courage): a hipótese é o loot no chão perto do NPC pegando o clique.

Correção em `espiral_de_dialogo.py`: o ponto que fez o personagem sair do lugar
(o ANTERIOR à leitura, porque a posição só é lida antes do clique) entra numa
lista por janela e NPC, em pixels de 1024x768, e as espirais seguintes o pulam;
a lista zera quando o diálogo abre ou a espiral se esgota. O ponto guardado só
é esquecido quando erra com o personagem PARADO. A comparação de posição segue
exata: 1 unidade vale ~25-60 px, mais que o passo da espiral.

## Janela fora do Screen Size volta ao tamanho do jogo (26/10/2026)

**O caso (conta01, 25/10/2026):** às 19:58 o cliente passou de 1024x768 para
1016x768 (causa desconhecida; o usuário pode ter arrastado sem querer). O
"Screen Size" do jogo seguiu 1024*768. Até as 23:41 o bot "se perdia todo",
dentro e fora da cave. O usuário abriu Graphics → Default → Cancel (o jogo
reaplicou 1024x768 na janela; o log registra `1016x768 → 1024x768` às 23:41:06)
e o bot voltou a rodar perfeito na hora.

**A regra de 13/10 continua de pé** (janela que cabe no monitor: o jogo
redesenha no tamanho do cliente) -- o usuário confirma que arrastar faz a
interface acompanhar. Mesmo assim o 1016 quebrou a navegação, e não há medição
de qual parte do jogo não acompanhou.

**Decisão do usuário:** em vez de adivinhar, o bot faz o que resolveu.
`bot/tamanho_da_janela.conferir`, chamado por `BotContext.coords` sempre que o
tamanho muda (e na primeira leitura): se o tamanho do jogo
(`core/resolucao.resolucao_do_jogo`, o `[Graph] W x H` do `config.ini`) difere
do cliente, devolve a janela a ele com os degraus lentos do vai-e-volta
(`arrastar_o_cliente`), com WARNING no log. Uma tentativa por (janela, tamanho
errado); só na janela conferida como o jogo. Janela que não cabe no monitor
(notebook de 768) não é tocada: lá `client_size` já devolve o tamanho do jogo.

## Ajuste fino do patamar do altar: o teto de 1,5 s era 5 s, e a falha é rollback -- 01/11/2026

Medido em 31/10-01/11 (conta01, ~120 ajustes em `entrar_no_covil`): o ajuste que
dá certo leva 0,5 a 2,0 s (mediana 1,2 s) a partir de (224..225,44). Os ~14% que
falham saem das MESMAS posições de partida e do mesmo clique, e o personagem
aparece em (193..204, 33..43) e fica PARADO (o log repete "sem progresso ...
distância 18" 3x com o mesmo número). Conclusão: é rollback do servidor na
chegada, não o clique (a reta de `goto` até 7 u não pode levar a 20 u para o lado
oposto). O que o bot controlava: `SEGUNDOS_POR_TENTATIVA_NO_ALTAR = 1.5` nunca
valeu, porque `Navigator.goto` faz `max(5.0, ...)` no teto; cada rollback gastava
5 s + 1 s antes do `Rollback no ajuste fino` agir, e só então a volta pela rota
(~8 s, inevitável: a pirâmide não tem atalho). Agora `routine.AJUSTE_FINO_RESPEITA_O_TETO`
chama `follow_path` direto. NÃO medido: por que o servidor faz o rollback.
Conferir no log: "teto 1s/2s" em vez de "teto 5s" no ajuste, e o tempo entre
"Ajuste fino do patamar" e "Rollback no ajuste fino" caindo de ~6 s para ~3 s.

**A/B da janela de reconhecimento na porta da BC (01/11/2026).** Auditoria de
50 h da conta01: a disputa da porta é a maior perda do ciclo (média 109 s, p90
233 s); em 155 mil tentativas 99,7% dormem os 0,12 s inteiros de
`JANELA_DE_RECONHECIMENTO` sem entrar. O usuário: entrar "é pura sorte -- quando
alguém sai libera espaço e quem tentar na hora certa entra antes". Então mais
tentativas por segundo deveriam ajudar. `bc/routine.JANELAS_EM_TESTE = (0.12, 0.0)`
troca a janela a cada 10 min do relógio (`core.rota.em_rodizio`, a mesma peça do
A/B de tolerância); com 0, `espera.ate` ainda pergunta UMA vez e a próxima
tentativa sai na hora. A linha "DENTRO da cave na tentativa N (Xs de disputa,
janela J)" diz qual valeu. Critério: segundos de disputa por entrada; reprovar se
aparecer clique no chão da cave ou "VETO: memória diz o diálogo fechado" a mais.
Terminado, a vencedora vira a constante e a tupla fica vazia.

**Resultado do A/B da porta (01/11/2026, 17:45-21:07, conta01): fica o 0,12.** Janela
0,12: n=16, disputa média 67 s (mediana 68), 218 tentativas, 3,24 tentativas/s.
Janela 0: n=15, média 79 s (mediana 93), 345 tentativas, 4,38 tentativas/s. Com 35%
mais tentativas por segundo a disputa não encurtou, e as tentativas por entrada
subiram 58%: entrar não é sorteio por clique. Bate com o que o usuário descreveu: a
vaga aparece quando alguém sai, e a 3 tentativas/s o bot já está lá nessa hora.
Amostra pequena, mas a diferença é na direção contrária à da hipótese. VETO 21 (0,12)
x 29 (0). `JANELAS_EM_TESTE` voltou a vazio; `core.rota.em_rodizio` fica para o
próximo A/B. Reabrir só com hipótese nova.

**Janela da porta da BC: 0,12 -> 0,001 s (12/11/2026, decisão do usuário).** Reaberto
com a entrada por ClientGate: o pedido deixou de ser dois cliques e virou chamada na
memória, então a janela passou a ser o maior gasto fixo da volta. Com 0,001 a
pergunta "entrei?" vai uma vez e a próxima tentativa sai na hora: ~4,3 -> ~8,3
tentativas por segundo no log de 12/11. **Ganho NÃO medido**: o tempo de disputa
ficou igual (n=6 x 7), o mesmo desfecho do A/B acima. A entrada lenta não se perde,
pelo mesmo motivo de antes: o topo da volta seguinte lê "Já estou dentro da cave".
Critério para voltar ao 0,12: aparecer clique no chão da cave, ou a disputa por
entrada piorar em amostra maior.

**Teto do ajuste fino do altar: 1,5 -> 2,5 s (01/11/2026).** Com `AJUSTE_FINO_RESPEITA_O_TETO`
o teto passou a valer, e 9 de 41 ajustes estouraram em 3,3 h; só 3 eram rollback. O
ajuste bom leva até 2,0 s, então 1,5 s cortava ajuste saudável. Na mesma janela a
etapa ficou igual à de antes do teto (`ENTRAR_NO_COVIL` média 4,9 x 4,4 s), ou seja,
o teto curto não rendeu. O ganho grande veio antes, da mira sobre a rota e do filtro
de pico: média 10,3 s e 45% acima de 8 s em 31/10; 4,4 s e 12% depois (n=160).
Atenção: em 31/10 a rota ainda mudava, então nem todo o ganho é só dessas duas.

---

## Precisão dos NPCs depois do diálogo pela memória (13/11/2026)

**O que mudou e por quê (usuário, 12 e 13/11/2026).** Com o ClientGate abrindo o
diálogo do NPC de dentro do jogo (`interact` pelo id lido da lista de entidades),
a entrada da cave, o Altar Stone, a saída da cave, a saída da HH e o Transport
Fay deixaram de depender de clique na cena 3D. O clique era posicional: só
acertava o NPC com o personagem num ponto exato e a câmera no lugar, e em
resolução diferente o ponto mudava. O comando de dentro do jogo não tem
enquadramento: basta estar perto o bastante para o NPC estar carregado. Por isso
as precisões abaixo afrouxaram. Os vendedores continuam no ponto exato (decisão
do usuário: tarefa para depois). Porquê completo e medições do gate:
`docs/decisoes/client-gate-analisar.md`.

| constante | antes | agora |
|---|---|---|
| `mapa_bc.PRECISAO_NO_PATAMAR_DO_ALTAR` | 0,7 | 2,0 |
| `mapa_bc.PRECISAO_NO_PONTO_DA_SAIDA` | 0,7 | 2,0 |
| `mapa_hh.PRECISAO_NO_PONTO_DA_SAIDA` | 1,5 (a da entrada) | 3,0 |
| `bc/ui_service.TOLERANCIA_DO_NPC_DA_ENTRADA` | 0 | 2,0 |
| Transport Fay (`stone_city.PRECISAO_NO_PONTO_DA_FAY` = 0) | sempre | só na reserva por clique |

**Fay, medido em 13/11/2026 16:51 (conta01):** o auto-path do painel parou em
(179,-511), a 7 unidades da Fay; o `interact` abriu o diálogo dali, o link foi
clicado e o teleporte confirmou em 468 ms. Do "Procurando o NPC de transporte"
ao teleporte: 7 s, sem encostar no ponto e sem clique 3D.

**Limite conhecido.** As quatro constantes da tabela também valem para a reserva
por clique (quando o gate não está disponível). Nessa reserva, a 2 ou 3 unidades
do ponto o clique 3D volta a ter o defeito medido que o texto abaixo descreve. A
Fay não tem esse limite: a precisão 0 dela ficou só para a reserva.

**Texto que saiu do código nesta mudança, movido VERBATIM** (as linhas removidas
de cada arquivo, na ordem do diff):

`blazesbot/bot/bc/ui_service.py`:

```python
# 1 -> 0 em 24/10/2026, o passo combinado. Log de 20:23 (conta01): o personagem
# parou em (1394,-635), "a 1 unidade", e 50+ cliques seguidos não abriram o
# diálogo -- o clique caía fora do Skull Herald e SELECIONAVA a Voodoo Spider
# parada em (1394,-630) (linha "alvo selecionado" do diagnóstico). A memória do
# diálogo concordou com a imagem nas 1000 comparações: não abriu de verdade.
TOLERANCIA_DO_NPC_DA_ENTRADA = 0
        Esta é a pré-condição do Skull Herald da entrada, e ela é conferida SEMPRE
        -- não só quando algo deu errado. Sair da cave devolve o personagem perto
        da porta, mas não na coordenada exata, então "quase lá" é o estado normal
        no começo de toda run a partir da segunda.

        A CORREÇÃO É PELO MINIMAPA PRIMEIRO, e o painel de arredores é a
        reserva. Era o contrário até 14/09/2026, e a medição virou a ordem:

          * *"o painel comprovadamente pousa no ponto certo"* NÃO se sustentou.
            No log ele pousou FORA 34 vezes -- de 4 a 12 unidades, mediana 6 --,
            e em 2 delas as três tentativas se esgotaram sem corrigir. Repetir o
            painel é repetir a ferramenta que acabou de errar;
          * *"caminhar por coordenada usa clique no chão"* continua VERDADE, e é
            por isso que a correção NÃO é clique no chão: `encostar_no_ponto`
            anda pelo MINIMAPA (`nav.goto(usar_mapa=False)`), que é ordem de
            andar e não clique na cena 3D. É a mesma peça que o altar, a saída,
            a Fay e o vendedor já usam para os últimos passos -- e a Fay tem o
            defeito IDÊNTICO documentado ("o painel caminha até PERTO, ele
            aceita folga por construção").

        O painel fica como reserva porque ele ainda é a ferramenta certa quando
        o personagem está longe de verdade -- ali o minimapa levaria clique por
        clique.

        Devolve se a coordenada foi alcançada. FALSE IMPEDE O CLIQUE, e esta é uma
        decisão revista: antes o bot clicava assim mesmo, com o argumento de que
        uma tentativa que talvez funcione vale mais que nenhuma.

        O argumento estava incompleto porque só olhava o lado bom. Clicar no NPC de
        longe não é uma tentativa que falha em silêncio: o clique cai no CHÃO, e
        clicar no chão faz o personagem ANDAR -- para longe do ponto, tornando a
        próxima tentativa pior que esta. É o mecanismo que transforma "estou um
        pouco fora do lugar" em "o bot se perdeu andando", relatado três vezes
        depois de runs completas.
```

`blazesbot/bot/hh/mapa_hh.py`:

```python
# A MESMA da porta da cave, e pelo mesmo motivo medido: clique posicional só
# vale a partir da coordenada. Aqui a consequência é pior que errar o clique --
# o usuário mediu em 04/09/2026 que **existe OUTRO NPC por perto**, e clicar de
# longe abre o diálogo dele; o personagem então caminha até esse outro NPC,
# saindo do ponto de onde o `Servant Child` é alcançável.
PRECISAO_NO_PONTO_DA_SAIDA = PRECISAO_NO_PONTO_DA_ENTRADA
```

`blazesbot/bot/bc/mapa_bc.py`:

```python
PRECISAO_NO_PATAMAR_DO_ALTAR = 0.7
PRECISAO_NO_PONTO_DA_SAIDA = 0.7
```

## Vendedores: o diálogo abre pela memória (13/11/2026, noite)

Autorizado pelo usuário no mesmo dia ("pode começar a expansão"). O par de
cliques de NPC (`UIDoJogo._abrir_dialogo_e_clicar`) ganhou o parâmetro `npc`:
com o nome do NPC, o diálogo é aberto primeiro por `dialogo_pela_memoria.abrir`
(ClientGate) e o clique direito na cena 3D vira reserva. A venda (BC e HH) e a
compra de poção da HH passam o nome do vendedor.

Medido ao vivo (HH, 21:53 e 21:54): conta02 e conta01 abriram o diálogo do
`Roaming Apothecary` pela memória e a janela de venda na 1ª tentativa. No mesmo
dia, às 17:04, o clique direito em (488, 519) tinha falhado duas vezes seguidas
na mesma conta antes de abrir.

O que NÃO mudou: o ponto do vendedor e a precisão dele continuam exigidos antes
da tentativa (`_no_ponto_do_vendedor`), e o link e os slots continuam por
clique 2D. O Rich Man da BC ainda não rodou por este caminho (nenhuma conta em
BC na hora): conferir no log a linha "diálogo de Rich Man aberto pela memória".

## Altar da BC por comando e o alcance medido (14/11/2026)

**O que mudou.** No altar a rotina faz interact no Altar Stone e manda em
seguida `traffic:Station?from=27&to=28` (o que o link "Secret Cemetery"
dispara), na ordem do `NpcTalker` do FaustoBot. O clique no link por imagem
ficou de reserva. A reserva antiga daqui mandava `RequestIntoEctype`, que é o
comando da porta da cave e não faz nada no altar: saiu. Na saída, a rotina da
BC manda `RequestLeaveEctype` antes de andar até o Skull Herald.

**Medido na rotina (conta01):** entrada no covil em 1,5 s (eram 2,4 a 2,7 s com
interact + clique no link, três runs de 13/11); saída logo depois do boss, sem
o "ajuste fino da saída".

**De onde o altar aceita o comando** (sonda `alcance`, três rodadas, o bot
andando a rota e a sonda tentando a cada volta):

| de onde | distância até a pedra (217,45) | interact + comando |
|---|---|---|
| começo da cave (282,164) | longe | não |
| atrás da pedra, depois da primeira escada: (203–204, 35–40) | 14,8 a 17 | NÃO, em ~50 tentativas seguidas (35 s) |
| (237,37), descendo para o patamar | 21,5 | não |
| (233,42) e (233,44), na frente | 16 a 16,3 | SIM (nas três rodadas) |
| ponto final da rota (225,44) | 8 | sim (é o que a rotina usa) |

Não é só distância: de trás, a 15 unidades, não funciona; da frente, a 16,
funciona. A parede entre o personagem e a pedra conta. O ponto de trás (por
volta de (204,40)) foi sugerido pelo usuário e está medido como não.

**O comando SOZINHO não é confiável.** Sem interact ele teleportou uma vez de
(233,44) e falhou uma vez de (224,44), a 8 unidades. Nessa falha o interact
seguinte levou o personagem para (199,42): o servidor tinha o personagem atrás
da pedra (rollback), e a entrada no covil custou 9 s. Por isso a ordem é
interact + comando, sem esperar o diálogo conferido.

**Efeito colateral a conhecer:** o interact de longe faz o jogo ANDAR até o NPC.
Repetido, ele segura o personagem no lugar (a sonda prendeu a conta01 ~30 s atrás
da pedra). Interact só se manda uma vez, de onde ele funciona.

**Não aplicado:** encurtar a rota do altar para parar em (233,44). Economiza
~0,8 s por run e fica na borda do alcance; fica como está até haver motivo.

**Fay.** A viagem da BC tenta o comando `traffic:Station?from=32&to=29` direto,
perto da Fay, antes de abrir o diálogo. Ainda não rodou (a conta01 só passa pela
Fay quando vende): conferir no log "transporte (perto do NPC, de ...): viagem
confirmada". De 88 unidades, com um personagem de nível 10, não funcionou.

## A reserva por clique volta a ser exata (item 8, 15/11/2026)

O `b52fb41` afrouxou a precisão da entrada da BC (0 -> 2,0), do patamar do
altar e da saída da BC (0,7 -> 2,0) e da saída da HH (1,5 -> 3,0), porque o
ClientGate abre o diálogo de dentro do jogo e dispensa o enquadramento. Mas as
mesmas constantes protegiam também o clique na cena 3D, que continua sendo a
reserva quando o gate falha, e esse clique foi medido com o personagem NO
ponto (de 1 unidade fora, 50+ cliques sem abrir; 48 de 56 falhas na saída da
HH a uma unidade).

Agora a folga vale só até o gate. Antes do clique de reserva o bot encosta na
precisão de antes: `TOLERANCIA_DA_RESERVA_NA_ENTRADA` (0) e
`mapa_bc.PRECISAO_DA_RESERVA_NO_*` (0,7), pelo `_encostar_para_a_reserva` (as
tentativas e o teto da entrada); na HH, `garantir_coordenada_da_saida` (mira
0,9). Sem número novo: são os valores medidos antes do afrouxamento. Validar
no log quando o gate falhar: "(reserva por clique)".
