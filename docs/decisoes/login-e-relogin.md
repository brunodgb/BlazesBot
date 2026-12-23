# Login e relogin — o ecossistema BASE

> A REGRA está no `CLAUDE.md`. Aqui fica a MEDIÇÃO que a sustenta.
> Leia antes de mexer em `login.py`, `login_states.py` ou `watchdog.py`.

## 18/08/2026 - a conta de APP que caiu e nao relogou

Relato: cinco contas cairam ao mesmo tempo. As quatro de BC fecharam a janela e
relogaram; a do APP ficou na tela com a caixa "Connection interrupted, please
open client again.", apertando teclas contra ela.

### A causa NAO era o template

Medido contra a captura daquela janela (`data/templates/entrada/queda-app.png`):

    state_conn_prefix       0.973   CASA   (limiar 0.80)
    state_conn_interrupted  0.936   CASA

E contra os 19 prints de queda reais em `logs/quedas/`, o mesmo template casa a
**0.98** em 17 deles, sempre em (384,186). O reconhecimento e solido.

### A causa era ninguem olhar

O modo APP e despachado no TOPO do laco de `_operate` com `continue`, entao o
`watchdog.check()` daquele laco **nunca era alcancado** enquanto o APP rodava. A
unica conferencia era `if not win32gui.IsWindow(self.hwnd)` DEPOIS de
`executor.rodar()` retornar -- ou seja, so pegava janela que ja tinha morrido.

Corroboracao independente: dos **19** prints em `logs/quedas/`, **nenhum** e de
conta APP. Nao porque nao caissem -- porque ninguem percebia.

### Por que a correcao nao foi dar o `BotContext` ao APP

`_rodar_modo_app` nao recebe o `BotContext` DE PROPOSITO: ele carrega o estado do
FARM, e e isso que faz o modo APP funcionar justamente quando a leitura de
memoria nao responde. O `Watchdog` precisa de um ctx.

Duplicar a regra nos dois lugares seria pior que o defeito -- duas definicoes de
queda divergem na primeira manutencao. Entao a regra foi extraida para
`watchdog.avaliar_saude(pid, hwnd, janela_existe, templates)`, que recebe PECAS.
Quem tem contexto (`Watchdog`) e quem nao tem (o modo APP) chamam a MESMA funcao.

A conferencia chega ao executor como FUNCAO INJETADA, no mesmo molde do pet e da
barra de atalhos -- o executor continua importando so `core.inputs`.

**Cadencia:** o teto de `VISUAL_CHECK_SECONDS` (10 s) vive fora da funcao, em
quem chama. Volta curta nao fotografa; volta longa fotografa na primeira
oportunidade. Mesmo custo do BC.

---

## 18/08/2026 - "nao reconhece o erro" era reconhecer o erro ERRADO

Medido com as quatro capturas em `data/templates/entrada/`:

| captura | prefixo generico | template especifico |
|---|---|---|
| `login-conn-failed.png` | **0.835** (1o da lista) | `state_conn_failed` **0.994** (4o) |
| `login-connecting.png` | **0.787** | `state_connecting` **0.997** |
| `login-ip-address.png` | - | `state_acquiring_ip` **0.997** |
| `queda-app.png` | **0.973** | - |

`state_conn_prefix` casa com a palavra "Connection", comum a "Connection
interrupted" E a "Connection failed". Sendo o PRIMEIRO da `_SIGNATURES`, ele
classificava a tela de FALHA como CONEXAO INTERROMPIDA.

**O estrago nao e o rotulo.** `_handle_conn_interrupted` clica no deslocamento do
botao **Ok**; essa caixa tem **Cancel**, em outro lugar. O clique cai no vazio e
o login fica parado indefinidamente -- o sintoma relatado.

E `login-connecting` marcava **0.787**, a **0.013** do limiar: uma renderizacao
um pouco diferente e ela cairia na mesma armadilha.

### Os botoes sao DIFERENTES, e isso e o que torna a confusao cara

    Connection interrupted        -> Ok
    Connection failed            -> Cancel
    Connecting to the server     -> Cancel
    Acquiring server IP address  -> Ok

### Templates novos, medidos

`state_connecting.png` e `state_acquiring_ip.png` (209x23), recortados das
capturas reais. Ambos marcam **0.997** na propria tela e no maximo **0.675** em
qualquer outra, sem nenhum falso positivo nos 19 quadros de queda. Vao de ~0.32
contra o limiar de 0.80.

O `state_acquiring_ip.png` ja tinha detector e handler prontos no codigo
esperando o arquivo (`OPTIONAL_TEMPLATES`) -- ganho de graca.

### A tela "Connecting to the server" e espera legitima

Palavra do usuario: *"e uma espera legitima, mas caso leve mais de 6 segundos,
pode clicar em 'Cancel', pois deve ter travado por causa do servidor do jogo."*
`SEGUNDOS_CONECTANDO = 6.0` (hoje 10.0, ver a seção de 09/10/2026 no fim). O `CANCEL_OFFSET_CONNECTING = (16, 142)` e medido:
o template casa (centro) em (495,222) e o centro do Cancel esta em (511,364) na
captura de referencia. A subtracao cancela a barra de titulo da captura.

---

## O UNICO motivo para matar uma janela do jogo

Parado na tela de usuario e senha por mais de `LOGIN_SCREEN_MAX_SECONDS` (150 s)
sem avancar.

**Isto REVERTE a decisao anterior**, que estava escrita no codigo: *"NAO fecha o
jogo. Antes isso levava a reabrir o cliente, e perder a janela custa horas de
fila. Recomeca a sequencia na MESMA janela."*

O que mudou o veredito: recomecar na mesma janela **nao tirava o cliente do
estado travado**. Ele fica parado ali indefinidamente e a conta nao volta. Uma
conta parada a noite inteira custa mais que a fila -- e a fila e um custo
possivel, nao certo.

Custo aceito explicitamente pelo usuario.

**O cronometro conta SO na primeira tela.** Avancou para lista de servidores ou
selecao de personagem, zera (`login_screen_since = 0.0` no `else` do laco). Era
exigencia do usuario: *"tem que ser 2,5min na tela de colocar usuario e senha,
que e a primeira tela."*

---

## O BACKOFF QUE NUNCA ZERAVA (26/08/2026 -- defeito, nao ajuste)

O laco de sessao sempre foi infinito, e isso esta certo: conta ativa tem que
estar logada, custe o tempo que custar. O que estava errado era o **backoff**.

```python
# supervisor.py, AccountSupervisor.run(), ANTES
attempt = 0
while not self.stop_event.is_set():
    try:
        self._run_session()
        self._status("Rotina concluida")
        return                      # <- o corpo do try SEMPRE termina aqui
    except Disconnected:
        attempt += 1
        ...
    else:
        attempt = 0                 # <- INALCANCAVEL
```

O `else:` de um `try/except` so roda quando o corpo do `try` **nao levantou** --
e aqui, quando ele nao levanta, ele **retorna**. Aquele `attempt = 0` era o unico
zeramento depois da inicializacao, e nunca executou uma vez sequer.

### O que isso custava

`backoff_delay(attempt, cap)` e `min(2 ** (attempt - 1), cap)`, com
`relogin_backoff_cap = 300`. Como `attempt` so crescia pela vida inteira da
thread:

| quedas acumuladas | espera antes do relogin |
|---|---|
| 1 | 1 s |
| 4 | 8 s |
| 9 | 256 s |
| 10 ou mais | **300 s, para sempre** |

A partir da nona queda a conta esperava **cinco minutos cravados antes de cada
relogin** -- mesmo com horas de sessao saudavel entre uma queda e outra. Uma
conta que caiu de madrugada acordava o dia inteiro pagando o teto.

Nao e "trava no login", mas e o mais perto disso que existia, e foi o que o
usuario descreveu ao pedir que o bot *"nunca trave no login, sempre consiga
logar mesmo que demore"*.

### O conserto

O contador virou `self.tentativas_de_login` (estado do supervisor) e zera **no
login CONCLUIDO**, dentro de `_run_session`, nos dois caminhos -- janela adotada
ja logada e sequencia de login inteira.

E o unico sinal honesto: o backoff existe para espacar tentativas de login que
estao **falhando**, e um login que funcionou provou que ele cumpriu o papel.
Como local de `run()` ele nem alcancavel era de dentro do `_run_session`.

Depois disso: N falhas seguidas ainda escalam 1 -> 2 -> 4 -> 8 s normalmente,
mas uma sessao que viveu quatro horas e caiu recomeca em **1 s**.

Travado por `test_backoff_do_login` (removido em 06/10/2026), que reprova o **padrao** inteiro:
nenhum `try/except/else` cujo corpo termine em `return` pode voltar.

### O que JA existia e nao precisou de nada

- **Fechar a janela travada e reabrir**: `LOGIN_SCREEN_MAX_SECONDS = 150.0`, a
  secao acima.
- **Nunca desistir**: o `while not self.stop_event.is_set()` nunca teve teto de
  tentativas.

---

## SENHA ERRADA DESATIVA A CONTA (26/08/2026)

A unica excecao a "nunca desistir", e ela nao e sobre tempo.

Mais tentativas nao resolvem senha errada, e **cada recusa e uma tentativa
registrada no servidor** -- o caminho para a conta bloqueada. Aqui o custo de
insistir nao e tempo, e a conta.

### Cinco recusas, e sao cinco NO TOTAL

`MAX_CREDENTIAL_ERRORS` subiu de 3 para **5**, por escolha do usuario. E cinco no
total, nao cinco por ciclo de relogin: `credential_errors` nasce zerado a cada
`LoginSequence` e o `BadCredentials` encerra a conta na primeira vez que o limite
estoura. Contar por ciclo multiplicaria isso por cada tentativa e o servidor
veria dezenas de senhas erradas da mesma conta -- exatamente o dano que o limite
existe para evitar.

**So a TELA DE ERRO conta.** `credential_errors` sobe dentro de
`_handle_login_error`, que so roda quando o detector casa `state_login_error.png`
(a assinatura de `LoginScreen.LOGIN_ERROR`). Demora, fila e tela travada nao
somam ali -- cada uma tem seu proprio caminho. Foi exigencia do usuario:
*"lembrando que o BadCredentials tem um texto especifico em tela, entao so
quando aparecer que erro que contabiliza"*.

### O que mudou no desfecho

Antes: `_teardown()` + `return`. A thread morria, a conta sumia da execucao **sem
que nada na tela dissesse que ela tinha morrido**, e na execucao seguinte ela
voltava a queimar as mesmas recusas.

Agora: `self.account.enabled = False` **gravado no `config.json`**, e so entao o
encerramento. A conta **desmarcada na interface E o aviso**: ela nao tenta mais
sozinha, nao volta na proxima execucao, e reativar e o mesmo clique com que se
confere a senha. `BotManager.sync_accounts()` alinha os supervisores com
`enabled_accounts()`, entao isso significa "nao tenta mais" de verdade.

### O efeito colateral que precisa estar escrito

Uma conta aposentada por senha errada que era **reseter** de outra conta faz o BC
dependente cair no ramo *"nao existe mais"* do portao da cave: ele desliga o
`bc_farm` daquela conta e avisa, em vez de esperar para sempre por alguem que o
proprio bot acabou de aposentar. Ver `docs/decisoes/reset-de-time.md`.

## A conversa dos OUTROS derrubava a conta (01/09/2026)

### O que foi observado

O usuário notou contas reabertas e marcadas como queda que, **pela imagem**, não
tinham caído. O `logs/quedas/*.jpg` permite conferir isso sem hipótese: o print
não é uma captura nova, é **o quadro que disparou a queda** — quem reconheceu foi
ele mesmo (ver o docstring de `quadro_com_aviso_de_conexao`).

Em `20260901-022514-conta10.jpg` o personagem está em pé em Guild Demesne,
com "Janitor of Guild D..." selecionado, HP cheio. Não há caixa de diálogo
nenhuma. O que há é uma linha de chat:

    [world] [zmypx]: maintenance more connection interrupted?

### A medição

`state_conn_prefix.png` é **só a frase** "Connection interrup" (114×25), sem
moldura — recortada assim de propósito, para casar com as duas variantes do
aviso ("Connection interrupted." e "Connection interrupted, please open client
again."). O preço é que ela casa **onde quer que a frase apareça**.

Rodando o template contra os 22 prints de `logs/quedas/`, com a verdade de campo
conferida a olho:

| | nota | centro do casamento | onde |
|---|---|---|---|
| queda real (12 prints) | 0.980 – 0.983 | (441, 198) | a caixa modal |
| chat dos outros (10 prints) | 0.799 – 0.844 | (241, 570) | o rodapé esquerdo |

O limiar era **0.80** — *abaixo* do ruído do chat. Duas rajadas de relogin
saíram daí:

    29/08 03:04  5 contas   notas 0.799-0.844
    01/09 02:25  5 contas   notas 0.808-0.814

Nenhuma delas tinha caído.

### O conserto: duas defesas, cada uma suficiente sozinha

1. **REGIÃO** — a busca só olha em volta de `coords.aviso_de_conexao`
   (`_from_base(441, 198, CENTER)`), com `RAIO_DA_BUSCA_DO_AVISO = 120`. A caixa
   variou 4 px nos 12 prints reais (é opaca e centralizada); 120 px é folga de
   trinta vezes isso, e o chat fica 372 px abaixo — fora por larga margem.
   Com a região, a melhor nota dos falsos cai de **0.844 para 0.421**.
2. **LIMIAR** — de 0.80 para **0.92**, o meio entre 0.844 (pior falso) e 0.980
   (pior queda real).

Margem final medida: **+0.559** (0.421 → 0.980), contra as **−0.044** de antes
(o limiar ficava abaixo do pior falso).

**Por que as duas, se cada uma resolve.** A frase no chat é um evento que o bot
não controla e não pode prever: qualquer jogador a digita quando quiser, quantas
vezes quiser. Uma defesa só significa que a próxima build do jogo, ou um recorte
de template refeito, volta a custar cinco relogins simultâneos. É o mesmo
raciocínio do `state_team_invite_texto.png`.

### Alternativas consideradas e reprovadas

- **Recortar o template com a moldura da caixa.** Reprovado pela mesma razão
  medida no `package_courage` e citado no cabeçalho do `bc/hotbar.py`: moldura
  dourada domina a correlação e a margem despenca. Além disso o template
  precisa casar com as **duas** variantes do texto, que têm larguras diferentes.
- **Só subir o limiar.** Funciona nos dados de hoje (margem +0.137), mas depende
  de o chat nunca renderizar a frase com contraste melhor — e o chat muda de cor
  por canal.
- **Exigir duas leituras seguidas.** Custa 10 s a mais para reagir a uma queda
  real (`VISUAL_CHECK_SECONDS`), e nesse intervalo a conta aperta teclas contra
  um cliente morto. Não se paga: a região já resolve sem custo nenhum.

### O que mais saiu daqui

A busca estava **duplicada** — `avaliar_saude` (a definição de queda para todo
ecossistema) e `Watchdog._quadro_com_aviso_de_conexao` (a cadência do BC) faziam
a mesma coisa em cópias separadas. Só uma teria sido consertada. Agora as duas
chamam `watchdog.quadro_com_aviso_de_conexao(hwnd, templates)`.

Travado por `test_queda_por_aviso_de_conexao` (removido em 06/10/2026), que roda contra os prints
reais: os 10 falsos não podem passar, as 12 quedas reais não podem falhar, e a
margem entre as duas populações não pode cair abaixo de +0.30.

## O bug de conexão do jogo estava desativando conta com a senha CERTA (01/09/2026)

### O que aconteceu

Numa `LoginSequence` de **796 s** na conta `conta11`, com o jogo no bug de
"Conexão interrompida" que o usuário relatou durar **semanas**:

| evento | vezes |
|---|---|
| **lista de servidores alcançada** | **85** |
| conexão interrompida | 85 |
| tela de erro de usuário/senha | **5** |

E a ordem em que cada erro apareceu:

```
 5 lista de servidores  ->  1 erro de usuário ou senha
13 lista de servidores  ->  1 erro de usuário ou senha
17 lista de servidores  ->  1 erro de usuário ou senha
11 lista de servidores  ->  1 erro de usuário ou senha
39 lista de servidores  ->  1 erro de usuário ou senha
```

Desfecho:

```
BadCredentials: o servidor recusou a conta 'conta11' 5 vezes.
                Confira usuário e senha.
```

### A prova de que a senha estava certa

**O servidor só mostra a lista de servidores DEPOIS de aceitar usuário e senha.**
A conta alcançou essa tela **85 vezes**. Cada um dos 5 erros veio depois de 5,
13, 17, 11 e 39 autenticações consecutivas bem-sucedidas.

Não era recusa: era erro esporádico do servidor, quase certamente parte da mesma
instabilidade que produzia as 85 quedas de conexão.

### Por que o estrago era grande

`supervisor.py`, no `except BadCredentials`:

```python
self.account.enabled = False
self.config.save()
```

A conta é **desativada e isso é persistido**. Ela sai de rotação e só volta com
intervenção manual. Ou seja: um bug do JOGO desativava conta boa, em silêncio, e
o aviso na interface dizia "confira usuário e senha" — apontando para o lugar
errado.

### O defeito, exatamente

`credential_errors` zerava **só no `__init__`**. Isso estava correto e
documentado — *"o contador nasce zerado a cada `LoginSequence`"* —, mas **uma
sequência dura horas e dezenas de ciclos de login**. Dentro de uma única
sequência o contador nunca zerava, mesmo tendo autenticado 85 vezes. "Cinco
recusas" virava, na prática, "cinco erros somados ao longo de horas".

### A correção

Zerar `credential_errors` quando o detector **vê a lista de servidores**, porque
isso é prova de credencial aceita. O idioma já existia no arquivo: o ramo do
`CHAR_SELECT` logo abaixo já zera o contador de tentativas às cegas pelo mesmo
tipo de raciocínio, e o `else` já zera `login_screen_since`.

**O limite de cinco continua inteiro.** Senha realmente errada nunca alcança a
lista de servidores, então nada zera e a conta é desativada na quinta recusa —
que é o comportamento certo, porque cada recusa real é uma tentativa registrada
no servidor e o custo de insistir é a conta.

### O detalhe que quase passou

O reset tem de ficar **FORA** do `if self.phase is not Phase.SERVER`.
`_do_credentials` faz `_set_phase(Phase.SERVER)` logo depois de clicar em OK,
**sem prova nenhuma** de que o servidor aceitou. Com o reset aninhado nesse `if`,
ele seria pulado justamente nos ciclos em que o palpite otimista já acertou a
fase — ou seja, quase sempre, e o defeito voltaria calado.

Travado por `test_contador_de_credenciais` (removido em 06/10/2026),
que lê o AST do `run()` e exige o reset entre os comandos diretos do ramo.

### Como isto foi descoberto

Não foi procurando: caiu de um teste de relogin do resolvedor de alvo. Eu derrubei
o cliente com `taskkill /F` e o login não voltou. Minha primeira explicação foi
que o `taskkill` deixava a sessão presa no servidor — **e estava errada**. O
usuário informou que a "Conexão interrompida" é bug do jogo há semanas, e foi
essa informação que virou a leitura do log: 85 autenticações bem-sucedidas contra
5 erros esporádicos.

A lição: quando a explicação de uma falha é "artefato do meu método", vale
contar as evidências antes de fechar. O log já tinha o número que separava as
duas hipóteses.

Log completo e contagens: `Teste-Ponteiros/RESULTADOS.md` seção 16.

## 08/09/2026 — o vigia era COOPERATIVO, e por isso não podia funcionar

Relato do usuário: contas que caem ou **travam** ficam presas para sempre. O
requisito passou a ser explícito: **detectar em no máximo 20 s, em qualquer
ecossistema, mesmo com o bot ocioso, e matar o `client.exe` pela raiz.**

### A causa: vigia e vigiado eram a MESMA thread

`Watchdog.check()` só rodava quando alguém da thread do bot o chamava —
`ctx.tick()`, `_guard()`, o `conferir_saude` entre linhas da macro. Isso supõe
que a thread do bot continua andando, e a queda destrói justamente essa
premissa.

O bot fala com o jogo por **`SendMessageW` síncrono** (é a regra permanente: a
mensagem confere a janela e sai síncrona, com a coordenada no `lParam`).
`SendMessageW` contra uma janela **travada não tem timeout** — ele bloqueia a
thread que enviou, indefinidamente. A thread do bot parava dentro de uma tecla,
e a conferência que perceberia a queda estava na linha seguinte, que nunca era
alcançada. Não era o vigia que não via: era o vigia que estava parado no mesmo
buraco do vigiado.

### Três buracos, e o terceiro é o que prendia a conta

1. **Travamento não era sinal de queda.** `avaliar_saude` responde por processo
   morto, janela sumida e o aviso na tela. Um cliente **congelado** tem processo
   vivo, janela viva e nenhuma caixa para fotografar: os três sinais dizem
   "saudável". Este era o caso do "preso para sempre".
2. **Janelas cegas.** Ninguém chamava `check()` durante o backoff entre relogins
   (até 300 s), com a conta ONLINE e ociosa, nem durante o login.
3. **Politesse cara.** `kill_client` chamava `terminate()` e esperava **5 s**
   antes do `kill()` — cinco segundos pedindo educadamente a um processo que,
   por definição de quem chama essa função, já não está ouvindo. Um quarto do
   orçamento inteiro.

### A saída: uma thread só, fora do bot — `bot/sentinela.py`

Um `Vigia` para o processo inteiro, acordando a cada **6 s** com
`Event.wait` (bloqueio no núcleo: **0% de CPU em repouso**, e o `desligar()`
continua instantâneo — `time.sleep` daria uma das duas coisas, nunca as duas).

A escada de sinais, do mais barato ao mais caro, e **a ordem é a economia**:

| # | sinal | como | confirmações | pior caso |
|---|---|---|---|---|
| 1 | processo sumiu | `psutil.pid_exists` | 1 | 6 s |
| 2 | janela sumiu | `IsWindow` | 2 | 12 s |
| 3 | **janela travada** | `SendMessageTimeout(WM_NULL)` | 3 (10 com até três contas travadas, 22/12/2026) | **18 s** (60 s) |
| 4 | aviso na tela | captura + template 0.92 | 1 | 6 s |

**Por que a sonda vem ANTES da captura, e não é detalhe:** `PrintWindow` (o
primeiro caminho de `capture_window`) manda `WM_PRINT` **síncrono**. Fotografar
uma janela travada penduraria a thread do vigia exatamente como pendura a do bot
— o vigia morreria da doença que veio diagnosticar. Só se fotografa janela que
acabou de provar que responde.

### Os números, e por que não são arredondamento

* **6 s de cadência** sai da conta `confirmações × cadência ≤ 20 s`. Com 3
  confirmações no sinal mais ruidoso, o teto é 18 s, e sobram 2 s de folga.
* **3 confirmações para o travamento** = 18 s de laço de mensagens
  **completamente parado**, contra uma sonda que uma janela viva responde em
  microssegundos mesmo carregando cenário. `WM_NULL` não faz nada: o único custo
  é a viagem até a fila do cliente e a volta. **Lag de servidor não conta como
  falso positivo** — lag de rede não para o laço de mensagens do Windows; o
  cliente continua repintando e respondendo, só não recebe pacote.
* **1 confirmação para processo sumido e para o aviso na tela.** Processo não
  ressuscita, e o aviso já passa por região presa à caixa mais limiar 0.92, com
  margem medida de **+0.559** sobre o pior falso (ver `RECONNECT_THRESHOLD`).
  Confirmar seria só atrasar o relogin.
* **2 confirmações para janela sumida** fecham uma fresta de arquitetura, não do
  jogo: o `hwnd` que o vigia lê vem do supervisor em outra thread, e existe uma
  volta entre o supervisor trocar de janela e o vigia enxergar a nova.

### O isolamento — o que o vigia NÃO pode tocar

É a parte que erra calada, então virou regra e teste
(`test_vigia_global` (removido em 06/10/2026)):

* **Nada de `ctx.memory`.** O handle é aberto e **fechado** pela thread do bot.
  Todo sinal do vigia é sistema operacional, não jogo.
* **Nada de `capture_window`.** O pool de GDI (`vision._pools`) é um dicionário
  de módulo **sem cadeado**, com um DC e um bitmap por janela, e
  `AccountSupervisor._release` chama `release_pool`. Duas threads no mesmo
  bitmap dão quadro rasgado; destruir o DC durante o BitBlt da outra dá handle
  inválido **em silêncio**. Por isso nasceu `core.vision.capture_window_isolado`,
  que aloca o seu e devolve.
* **`TemplateLibrary` própria**, tocada só pela thread do vigia.
* O único estado que atravessa a fronteira é o **anúncio** (`Posto.queda`),
  escrito e lido com o cadeado segurado.

### O desfecho: matar é o que DEVOLVE a conta

Confirmada a queda, o vigia **anuncia e depois mata** — e a ordem não é trocável.

Matar o processo **desbloqueia a thread do bot na mesma hora**: um
`SendMessageW` contra uma janela que deixou de existir retorna imediatamente. Se
o anúncio saísse depois do kill, a thread acordaria, veria só "processo sumiu" e
o Histórico de Quedas registraria **o efeito no lugar da causa**.

O relogin **não mudou**: a thread do bot acorda, lê o anúncio em
`BotContext.check_watchdog`, levanta `Disconnected`, e o `run()` faz
`_encerrar_caido` → backoff → nova sessão → login. O vigia não sabe o que é
login e não precisa saber.

### O que mudou em volta

* `kill_client` virou **`TerminateProcess` direto** (`psutil.Process.kill()`),
  com `taskkill /F /T` de reserva e confirmação por `pid_exists`. Sem
  `terminate()`, sem espera de cortesia.
* `check_watchdog` consulta o vigia **antes** do watchdog inline — e antes do
  `return` das contas sem `Watchdog`. Era por ali que **tudo que não é BC**
  ficava cego neste caminho.
* O `conferir_saude` do APP consulta o mesmo anúncio.
* `_registrar_queda` passou a ler posição e local **defensivamente**: a queda
  agora pode ser decretada de outra thread, que matou o processo antes desta
  linha, e uma exceção ali perderia o cartão inteiro justamente na queda que
  mais importa.
* Novo motivo no Histórico de Quedas: **`travou`** — *"O jogo congelou e parou de
  responder"*.

### O interruptor

`sentinela.MATAR_JANELA_TRAVADA = True`. É o único critério de morte que mata uma
janela que o Windows ainda considera viva — se um dia derrubar conta boa, a volta
atrás é uma linha, e não uma edição no meio do laço. Travado por teste.

### O que NÃO subiu, e por quê

A **memória** ainda não é fonte de queda, apesar da regra MEMÓRIA PRIMEIRO. Um
ponteiro de conexão que zera seria o sinal mais rápido e mais barato de todos,
mas ele **não está medido** — e a regra do projeto é que número novo precisa de
medição, com ferramenta que só loga e sabe reprovar, comparando com a fonte
antiga no MESMO instante. Enquanto isso não existir, o vigia decide por sinais
do sistema operacional, que são fatos do Windows e não limiares chutados. É o
próximo passo natural deste módulo.

## 09/09/2026, 00:56 — o vigia matou o supervisor que ele deveria salvar

Primeira noite com o vigia global em campo. Traceback:

```
ClientClosed: o cliente foi encerrado pelo aviso de conexão interrompida
During handling of the above exception, another exception occurred:
  File "supervisor.py", line 2594, in run
    self._sleep_interruptible(delay)
  File "supervisor.py", line 340, in _sleep_interruptible
    raise Disconnected(anuncio[2])
Disconnected: aviso de conexão interrompida na tela
PARANDO por falha inesperada: aviso de conexão interrompida na tela
```

### A sequência

1. O aviso "Connection interrupted" apareceu **durante o login**. Quem tratou foi
   o próprio `login._handle_conn_interrupted`: encerrou o cliente e levantou
   `ClientClosed`. Comportamento correto e anterior ao vigia.
2. O vigia tinha visto **o mesmo aviso** e deixado o anúncio publicado.
3. O `except ClientClosed` do `run()` fez `_release()` e chamou o backoff.
4. `_sleep_interruptible` leu o anúncio e levantou `Disconnected` — **de dentro
   de um bloco `except`**.
5. Exceção levantada dentro de um `except` **não é pega pelos `except` do mesmo
   `try`**. Ela subiu direto para a rede de baixo (`except BaseException`), que
   registra "PARANDO por falha inesperada" e **encerra a thread da conta**.

Resultado: o mecanismo escrito para devolver a conta ao ar em 20 s tirou a conta
do ar até alguém olhar. Pior que o defeito original.

### As duas causas, e as duas correções

**(a) Consulta em lugar estruturalmente errado.** O `run()` já avisava disso no
próprio comentário da rede de baixo: *"há dois caminhos que passavam por fora
[do laço]: uma exceção levantada DENTRO de um `except`..."*. As quatro chamadas
de backoff estão todas em handlers.

A consulta **saiu** de `_sleep_interruptible`, e não havia o que perder: durante
o backoff a conta **não tem cliente** — `_release` já zerou `pid` e `hwnd`, e o
vigia pula postos sem janela. O único anúncio possível ali é o velho. E cortar o
backoff por causa dele é errado duas vezes: o backoff existe para não martelar o
servidor de login. A cobertura da conta ONLINE E OCIOSA nunca dependeu dessa
espera — ela é `ctx.tick()` no laço de `_operate`, que consulta o vigia por
`check_watchdog`.

**(b) Anúncio que sobrevivia à sessão.** A limpeza só existia no braço
`except Disconnected`. A queda tratada pelo **login** sai por `ClientClosed`, que
não passava por ali. A limpeza mudou para **`_release()`** — o ponto por onde os
cinco caminhos de morte de sessão passam. Um lugar, não cinco.

### A lição, e ela é geral

**Nada que rode dentro de um `except` do laço de vida pode levantar exceção
nova.** Não é regra do vigia: é regra do `run()`. A rede de baixo existe para
não perder o log, não para ser o caminho normal — quando ela dispara, a conta
morre.

Travado por `test_vigia_global` (removido em 06/10/2026), com o teste dirigindo o `run()` de
verdade: sessão que morre por `ClientClosed` com anúncio vivo, e o desfecho
exigido é chegar à sessão seguinte. Verificado que ele REPROVA sem a correção —
com o mesmo traceback do campo.

## 09/09/2026, 01:08 — o vigia derrubava a conta ENTRANDO NA FILA

Laço de relogin a cada 19 s, sempre igual, na conta `conta10`:

```
01:07:59  Servidor 'Light in the Darkness' confirmado como selecionado
01:08:01  VIGIA: aviso de conexão interrompida na tela — matando o cliente (PID 35908)
01:08:01  Fase do login: aguardando entrar (fila ou personagem)
01:08:01  a janela do cliente desapareceu durante o login. Relogin #2
01:08:01  Reabrindo em 2s
```

Dois segundos depois de confirmar o servidor, no instante em que o login entra
na fila, o vigia decretava queda e matava o cliente. O login, sem a janela,
reportava "a janela do cliente desapareceu" — **a causa verdadeira se perdia** —
e o ciclo recomeçava.

### O que foi descartado antes de achar a causa

**Região uniforme degenerando `TM_CCOEFF_NORMED`.** Hipótese plausível (divisão
pelo desvio-padrão zero numa tela de carregamento preta), e **refutada por
medição**:

| quadro | nota do `state_conn_prefix` |
|---|---|
| preto puro / cinza uniforme / branco puro | **0.000** |
| ruído aleatório | 0.071 |
| gradiente sutil | 0.060 |

Nenhum chega perto de 0.92. Não é isso.

### A causa, e ela já estava medida no próprio projeto

O template do vigia é **um só**: `state_conn_prefix.png`. Ele casa com a palavra
**"Connection"** — foi recortado assim de propósito, para pegar as duas variantes
de "Connection interrupted". Mas nas telas de login existe uma **família** de
caixas que começam com essa palavra, e todas são desenhadas no **mesmo centro**
onde o aviso de queda aparece. Medido em 18/08/2026 e registrado em
`login_states.py`:

```
"Connection failed"          state_conn_prefix = 0.835
"Connecting to the server"   state_conn_prefix = 0.787
```

O `LoginDetector` convive com isso porque tem **escada ordenada**: pergunta pelos
templates específicos primeiro (`state_conn_failed`, `state_connecting`) e só
deixa o genérico opinar **por último**. É comentário explícito lá:

> *"O GENÉRICO POR ÚLTIMO entre os modais. (…) por casar só no prefixo ele
> PRECISA ser o último a opinar."*

**O vigia não tem escada.** Ele usa o genérico sozinho, e ainda travado na região
onde essas caixas aparecem — a defesa por região, que funciona contra o chat (que
fica no rodapé), não protege contra caixa centralizada.

E o limiar de **0.92 não cobre isso**: ele foi medido contra população **em
jogo** — o aviso real (0.980-0.983) de um lado, linhas de chat (0.421 na região)
do outro. **As telas de login nunca estiveram em nenhuma das duas populações.**
O vigia foi a primeira coisa na história do projeto a rodar esse template contra
elas. Usar limiar fora da população onde foi medido é exatamente o que o
`CLAUDE.md` proíbe.

### A correção

Durante `login.run()`, o vigia **só reconhece fato do sistema operacional**:
processo sumido e janela sumida. Aviso na tela e travamento ficam suspensos.

* Fato não admite interpretação: processo que sumiu não voltou, e a conta presa
  num processo morto continua sendo resgatada em 6 s.
* Juízo sobre a tela de login é do `LoginDetector`, que já tem o tratamento certo
  para cada uma daquelas caixas. **Duas leituras da mesma tela divergem na
  primeira manutenção** — e esta divergiu antes da primeira.
* O **travamento** cai junto, com agravante próprio: a **fila de login passa de
  três horas** e não existe medição nenhuma de como o cliente bombeia mensagens
  enquanto espera nela. Matar cliente na fila é o dano mais caro que este bot
  sabe causar.

A trava é `AccountSupervisor._login_em_curso`, entregue ao vigia como
`em_sessao=lambda: not self._login_em_curso`. Ela vira `False` no **mesmo ponto**
em que `tentativas_de_login` zera — o único sinal honesto de que o login
concluiu, e ele serve aos dois caminhos (janela adotada já logada e sequência de
login inteira).

### O que isso NÃO resolve, e é do usuário saber

Se o servidor estiver recusando de verdade logo depois da escolha do servidor, o
laço continua — mas agora ele é o laço **projetado**: quem detecta é o login,
quem trata é `_handle_conn_interrupted`, e o backoff cresce 1, 2, 4, 8 … até 300
s. A diferença é que a causa aparece certa no log, o cliente na fila não é morto
por engano, e a caixa é clicada em vez de a janela ser arrancada.

### Dívida deixada aberta, de propósito

Não existe medição do `state_conn_prefix` contra as telas de login **com a
região travada no centro** — só contra a tela inteira (0.835 / 0.787). Sem essa
medição não dá para dizer qual limiar separaria as populações, e por isso a
saída foi **suspender**, não **subir o limiar**: número novo precisa de medição,
e arredondar para cima é como se erra calado.

## 09/09/2026 — o vigia deixou de ler a tela: 48 decretos, nenhuma queda

O usuário corrigiu o escopo, e a correção importa:

> *"antes da mudança o relogin estava funcionando bem (pelo menos parecia
> estar), só o ato de fechar uma conta que já caiu que não estava acontecendo em
> 100% das vezes — então tinha contas que caíam, mas elas não eram identificadas
> e ficavam em um 'limbo'."*

Ou seja: **os leitores de tela já funcionavam**. O que faltava era a conta que
cai e ninguém fecha.

### O saldo da primeira noite, contado no log

`logs/dev/blazes-dev.jsonl`, 09/09/2026:

| | |
|---|---|
| decretos do vigia | **48** |
| por "aviso de conexão interrompida na tela" | **48 (100%)** |
| contas atingidas | **1** (`conta10`, sempre na tela de login) |
| decretos nas outras 4 contas, a noite inteira | **0** |
| decretos pela sonda de travamento | **0** |
| quedas que os leitores antigos não teriam pego | **0** |

Quarenta e oito mortes, nenhuma delas uma queda.

### A conclusão, e ela é sobre desenho, não sobre limiar

O aviso na tela já tinha **dois** leitores: o watchdog inline (na thread da
conta, a cada 10 s) e o `LoginDetector` (durante o login). O vigia virou o
**terceiro leitor da mesma tela** — e um terceiro leitor não soma cobertura:
soma uma chance de errar sozinho, ainda por cima num contexto onde o limiar dele
nunca foi medido.

E o caso que motivou tudo — a conta em **limbo** — não é falta de leitura de
tela. É a thread da conta parada dentro de um `SendMessageW` síncrono, sem poder
perguntar nada a ninguém. Quem responde isso são os três sinais que **sobram**:
processo sumido, janela sumida e a sonda de travamento. Nenhum deles vê a tela,
nenhum depende de limiar, e nenhum pode ser bloqueado pela janela que está
diagnosticando.

`sentinela.OLHAR_A_TELA = False`. Não foi apagado — é interruptor, com teste
forçando-o ligado para a lógica continuar exercitada.

### O que é preciso para religar

Medir `state_conn_prefix` contra as telas de login **com a região travada no
centro** — a medição que não existe. Só ela diria qual limiar separa a queda
real (0.980-0.983 em jogo) da família "Connection failed" / "Connecting to the
server". Subir o 0.92 no chute é como se erra calado.

## 11/09/2026 — três contas de APP/Fada travadas com a caixa na tela

Relato, com print: `Tsuki69` (Fada do APP) parada com
*"Connection interrupted, please open client again."* na tela, sem relogin. Nos
minutos seguintes, mais duas contas de APP no mesmo estado.

### Foi regressão do commit `49b668a`, e a justificativa dele estava errada

Ao desligar `sentinela.OLHAR_A_TELA` eu escrevi que o aviso na tela *"já tinha
DOIS leitores: o watchdog inline e o `LoginDetector`"*.

**O watchdog inline só existe no BC.** `ctx.watchdog` é injetado num lugar só —
`bc/routine.py`, no `__init__` da rotina. Verificado por AST em todo o pacote:
é a única atribuição. Conta de APP, de Fada e de HH sem BC tem
`ctx.watchdog = None`, e `BotContext.check_watchdog` sai por `return` na
primeira linha. **Elas nunca tiveram o segundo leitor que eu supus.**

Pior na Fada, e é por isso que ela travou primeiro:

* ela **não chama `ctx.tick()` em ponto nenhum** — nem a consulta ao vigia acontece;
* a única queda que ela percebe é `IsWindow`, **depois** que o laço retorna
  (`fada_montagem.py`, a correção de 04/09/2026);
* a caixa "Connection interrupted" deixa a janela **viva** → o laço nunca
  retorna → a conta fica presa para sempre.

Corroboração no log daquele dia: os três decretos do vigia foram **todos** por
"processo do cliente encerrado". Nenhum por tela, porque o interruptor estava
desligado.

### E os 48 falsos positivos que motivaram o desligamento?

Já estavam resolvidos quando desliguei. Os 48 aconteceram **todos nas telas de
login**, e a suspensão de juízo durante o login
(`SO_FATO_DO_SISTEMA_DURANTE_O_LOGIN`, commit `32bf95f`) é **anterior** ao
interruptor. Com ela valendo, o vigia só lê a tela com a sessão estabelecida —
exatamente a população onde o limiar 0.92 foi medido, com margem de +0.559.

Desligar depois disso foi zelo em cima de causa já consertada, e custou três
contas travadas. `OLHAR_A_TELA = True`.

### O invariante que o usuário formulou, e que isto passa a cumprir

> *"É importante que o login/relogin não dependa de forma alguma dos outros
> ecossistemas (…) se eu adicionar novos ecossistemas, ele continue verificando
> se caiu a conta para derrubar e logar ela novamente."*
>
> *"O login/relogin não deve precisar ser instanciado em outros ecossistemas,
> deve rodar em paralelo com eles, para que na hora que adicionar mais, não
> precise chamar o watchdog."*

O desenho que cumpre isso é o vigia global: **thread paralela**, registrada
**uma vez** no `run()` do supervisor, recebendo **peças** (o login e uma função
que devolve `(pid, hwnd)`) e nada de `BotContext`. Ele não importa nada de
`bc/`, `app/` nem `hh/` — travado por AST.

O que um ecossistema novo recebe **sem escrever uma linha**:

| etapa | quem faz | o ecossistema participa? |
|---|---|---|
| perceber a queda | vigia, thread própria | não |
| matar o cliente | vigia (`TerminateProcess`) | não |
| gravar no Histórico | `_registrar_queda`, lendo o anúncio | não |
| relogar | `AccountSupervisor.run` | não |

O `_registrar_queda` passou a consultar `sentinela.cobrar_a_queda` quando
`ctx.ultima_queda` está vazio — é o que faz o cartão do Histórico sair também
para quem não tem onde anotá-lo, que era o caso da Fada.

### O resíduo, declarado e não escondido

**A SAÍDA da thread do ecossistema ainda é cooperativa.** O vigia mata o
processo, e a partir daí toda mensagem é barrada pelo funil
(`Input._janela_confiavel`) — mas quem faz a thread do ecossistema *desistir* é
ainda o próprio ecossistema: o BC e a HH pelo `check_watchdog`, o APP pelo
`conferir_saude`, a Fada pelo `IsWindow` do fim do laço.

Na prática isso se resolve sozinho na volta ao `_operate`, que chama `ctx.tick()`.
O caso ruim é o ecossistema novo que rode um laço longo sem voltar — o mesmo
defeito que o APP teve em 18/08/2026.

O caminho natural é o funil do `Input` parar a thread quando houver anúncio para
aquela conta, já que ele é o ponto único por onde todo ecossistema fala com o
jogo. Não foi feito aqui: é decisão de arquitetura com mais de um caminho, e as
contas estavam travadas agora.

## 22/09/2026 — a lista de servidores prendia a conta

Relato: *"caso identifique que está 'Offline' ou que o servidor não está
listado, tem que clicar no botão Cancel para poder retornar, pois já aconteceu
do servidor reiniciar e, como não entra, fica travado nessa tela específica de
escolha de servidor"*.

### Os dois becos, e os dois eram sem saída

| situação | o que acontecia |
|---|---|
| servidor **fora da lista** | `_do_server` levantava `LoginError` direto. O supervisor faz backoff e volta **para a mesma janela**, que continua na lista. Mesmo erro, para sempre. |
| servidor **Offline** / reiniciando | o Ok não faz nada. A tela continua `SERVER_LIST`, o laço devolve a fase para `SERVER`, `_do_server` clica de novo. Para sempre. |

O `PRE_SERVER_TIMEOUT` de 10 min existe, mas só troca o laço rápido por um
lento: ele levanta `LoginError`, e o supervisor volta para a mesma tela.

### A saída

O **Cancel** volta para a tela de login, e daí o ciclo inteiro recomeça
sozinho: credenciais, lista **relida**, servidor de novo. É o que dá ao
servidor a chance de voltar sem ninguém olhar.

* **fora da lista** -> Cancel na hora (não há o que esperar).
* **Ok sem efeito** -> Cancel depois de `VOLTAS_NA_LISTA_DE_SERVIDORES = 3`.
  Três, e não uma: clique engolido é comum nesta UI — a própria seleção da
  linha já tenta três vezes pelo mesmo motivo. E o contador conta **voltas à
  mesma tela**, não cliques: o laço só devolve a fase para `SERVER` quando a
  IMAGEM mostra a lista.

O contador zera em `_do_credentials`, que é o ponto honesto de "o ciclo
recomeçou" — e não ao clicar no Cancel, senão uma tela que não muda voltaria a
gastar três tentativas antes de sair.

Sem espera depois do clique: o laço principal reavalia a tela na volta seguinte
e tem o ritmo dele. Dormir ali seria espera cega, e o projeto conta essas
(`tests/test_catraca_da_espera_cega.py`).

### A coordenada, medida

Print 1:1 de 22/09/2026 (`Server List`, 1024×768):

| botão | x | y |
|---|---|---|
| Ok | 557 | 531 |
| Cancel | **669** | 531 |

Delta de **112 px em x**, mesmo y. A folga é o próprio botão, que tem 57 px de
largura (`data/templates/cancel.bmp`), então erro de leitura de uma dezena de
pixels ainda acerta. Entra também como deslocamento do título `Server List`
(`+180, +334`), para o `_anchored` funcionar fora de 1024×768 — o mesmo arranjo
que o Ok já tinha.

### O que NÃO foi feito, e por quê

**Ler literalmente a palavra "Offline"** na linha do servidor. Não há template
dela, e os dois recortes enviados estão **redimensionados** (~1,35× e ~1,44×
sobre a tela real) — template fora de escala não casa, e limiar chutado o
projeto não aceita. O print 1:1 que existe mostra os quatro servidores
**Online**.

O sintoma implementado — *o Ok não tira a conta da lista* — cobre o Offline na
prática, e cobre junto o servidor reiniciando e o Ok engolido, que a leitura do
texto não cobriria. Para a leitura literal falta **um print 1:1 da tela com o
servidor Offline**; com ele, são cinco linhas.

## 22/09/2026, parte 2 — o Offline lido, e a causa raiz do estado sem saída

O Cancel da parte 1 não bastou: o usuário mandou o print da conta **parada na
lista com o servidor Offline**, *"sem voltar apertando Cancel (…) não vai nem
para frente nem para trás, e isso deixa o jogo em um estado infinito"*.

### A causa raiz: `connected` mente sobre onde a conta está

Olhe o título da janela no print:

```
Talisman Online | Light in the Darkness | ver.6401
```

…**com a lista de servidores aberta na tela**. E `Detection.connected` é
exatamente `server_in_title is not None`.

O cliente põe o nome do servidor no título **quando a linha é escolhida**, não
quando se entra. Então, parado na lista, o bot se considerava *conectado* — e o
laço fazia:

```python
if det.connected:
    pre_server_deadline = float("inf")   # relógio DESLIGADO
```

Sem relógio e sem entrar, **nada mais tinha prazo**. É literalmente o "nem para
frente nem para trás". O `PRE_SERVER_TIMEOUT` de 10 min, que era a última rede,
nunca chegava a correr.

Correção: o relógio só desliga quando a conta passou da lista de verdade.

```python
na_lista_de_servidores = det.screen is LoginScreen.SERVER_LIST
if det.connected and not na_lista_de_servidores:
    pre_server_deadline = float("inf")
```

> O `if` **não** menciona `det.screen` diretamente de propósito:
> `test_contador_de_credenciais` (removido em 06/10/2026) procura o primeiro `if` com
> `det.screen` e `SERVER_LIST` para achar o ramo do reset do contador de
> credenciais, e um segundo `if` com os dois roubava o dele.

### O "Offline", agora lido de verdade

O print 1:1 com o servidor Offline chegou, e com ele a medição que faltava. O
mesmo recorte da coluna "Server Status", nas quatro linhas da lista:

| linha | status | nota |
|---|---|---|
| White Horse [NEW] | Online | 0.713 |
| Sky Ice (GSM&BI) | Online | 0.713 |
| All Stars | Online | 0.713 |
| **Light in the Darkness** | **Offline** | **1.000** |

Margem de **+0.287**, e o limiar fica no meio: **0.85**. O template
(`data/templates/estado/server_offline.png`, 38×12) foi recortado da linha
**selecionada** — fundo azul do realce —, que é o único estado em que o bot faz
esta pergunta: ele seleciona a linha antes de olhar.

A leitura é **da linha escolhida**, nunca da tela inteira: quase sempre há algum
servidor offline na lista, e olhar a tela toda derrubaria a conta pelo status
alheio. Região derivada do próprio ponto da linha (+147 em x sobre o nome,
janela de 120 px, altura de uma linha).

Mora em `LoginStateDetector.servidor_offline`, e não no `LoginSequence`: é
leitura de tela de login, o mesmo papel do `find_button` e das assinaturas
daquele módulo. O `LoginSequence` decide o que fazer com a resposta; ele não lê
pixel.

### As três saídas, em ordem de certeza

| quando | como se sabe | custo |
|---|---|---|
| servidor **fora da lista** | `server_point` não acha o nome | imediato |
| servidor **Offline** | template na linha escolhida, 0.85 | imediato, antes de gastar o Ok |
| **o resto** (reiniciando, Ok engolido, captura cega) | 3 voltas à mesma tela | alguns segundos |

A terceira é a REDE das duas primeiras: sem quadro, `servidor_offline` devolve
`False` — não saber não é motivo para cancelar um login — e a contagem cobre.

A leitura do status acontece **fora do laço de seleção** e **antes do Ok**:
dentro do laço ela só valeria com o realce confirmado, e a linha pode estar
Offline mesmo sem ele (captura intermitente, clique engolido).

## 22/09/2026, parte 3 — o bot entrava em OUTRO servidor

Print: a lista mostrava **três** servidores e "Light in the Darkness" não estava
entre eles. O bot apertou **Ok assim mesmo** e entrou no que estava selecionado.

### A causa: a lista de servidores é ESTÁTICA no código

`Coords.server_rows` é uma lista fixa, com **cinco** nomes:

```
0 White Horse [NEW]
1 Tiger Fish (WW)          <- não aparecia na tela
2 Sky Ice (GSM&BI)
3 All Stars
4 Light in the Darkness
```

O bot **nunca leu quais servidores a tela mostra**. Ele pega o índice nessa
lista e conta linhas a partir da primeira. Some um servidor da tela e todos os
índices abaixo deslocam: o clique cai numa linha vazia (ou na errada), o realce
não muda, e o Ok confirma **o que já estava selecionado**.

Com três servidores na tela e o índice 4, o clique caiu no vazio.

### O defeito não era a detecção — era o desfecho

`find_highlighted_row` **já sabia**. O log dizia, palavra por palavra:

> `Está selecionado 'White Horse [NEW]' em vez de 'Light in the Darkness'`

E três linhas abaixo:

```python
else:
    self.log.warning("Não confirmei a seleção de '%s'; seguindo com Ok", wanted)
```

Avisar e apertar o Ok mesmo assim. O aviso estava certo; a ação, não.

### A regra

**Sem prova da linha, não se aperta o Ok.** O estado passou a ter três valores,
e a diferença entre dois deles é o que decide:

| `confirmou_a_linha` | o que significa | desfecho |
|---|---|---|
| `True` | a linha certa está realçada | Ok |
| `False` | **olhei** e ela não está | **Cancel** |
| `None` | sem captura, não sei | Ok (a reserva de sempre) |

`None` seguir com o Ok não é descuido: numa máquina onde a captura não funciona,
cancelar por não enxergar deixaria a conta sem conseguir logar **nunca** —
trocaria um erro raro por um permanente. É a mesma regra de `_janela_confiavel`
e do pino do `Input`: *"não sei" não bloqueia*.

### A fragilidade que fica

`server_rows` continua estática, e é ela que decide em qual linha clicar. Com a
lista da tela mudando (servidor novo, servidor removido, manutenção), o índice
volta a errar — só que agora o erro vira **Cancel e relogin**, não entrar no
servidor errado.

Acertar a linha de verdade exigiria ler os NOMES da tela, e isso é OCR: a lista
não tem template por servidor, e o título da janela não acompanha a seleção
(medido no print — "Talisman Online | ver.6402", sem servidor, com White Horse
realçado). Enquanto isso não existir, manter `server_rows` igual à lista do jogo
é manutenção manual.

## 22/09/2026, parte 4 — a linha passa a vir da TELA

O usuário fechou a questão: *"não é para remover nenhum servidor, eles apenas
estão fora temporariamente (…) pode acontecer de cair qualquer servidor. O ideal
é conseguir identificar quais estão online, onde clicar e se dá pra clicar."*

Três prints da mesma tela, em dias diferentes, mostram o tamanho do problema:

| print | linhas na tela |
|---|---|
| A | White Horse, Sky Ice, All Stars, **Light in the Darkness** (4) |
| B | White Horse, Sky Ice, All Stars (3) |
| C | **Tiger Fish (WW)**, Sky Ice (2) |

`Coords.server_rows` tem **cinco** nomes e uma ordem fixa. Nenhum dos três
prints bate com ela. Contar linhas a partir dessa lista é errar por construção.

### O nome, lido por template

Um recorte do NOME de cada servidor, e a linha sai de onde ele casa. Medido nos
prints A e B, **cada template contra cada linha dos dois**:

| | |
|---|---|
| pior ACERTO | **0.971** (linha selecionada, fundo azul do realce) |
| melhor FALSO | **0.436** |
| margem | **+0.534** |

Limiar **0.80**, no meio, com 0.17 de folga para cada lado.

**Não é preciso binarizar** para vencer o fundo azul: `TM_CCOEFF_NORMED`
normaliza o contraste, e o mesmo template casa **1.000** no fundo preto e
**0.971** no azul. Medido antes de escrever o código — a binarização que eu ia
escrever era complexidade que os números dispensaram.

A busca é por linha, e a região deriva do **centro do nome** (`primeira[0] ±
80`), nunca de coluna absoluta: o ponto da linha já vem resolvido por âncora e
resolução, então derivar dele faz a busca acompanhar.

### A escada, agora completa

| pergunta | resposta | desfecho |
|---|---|---|
| o nome está na tela? | `linha_do_servidor` | achou → é a linha; **não achou → Cancel** |
| não sei reconhecer? | `sabe_reconhecer` | índice estático (a reserva) |
| a linha está Offline? | template do status, 0.85 | **Cancel** |
| o realce confirmou? | `find_highlighted_row` | não → **Cancel**; sem captura → segue |
| o Ok tirou da lista? | 3 voltas | não → **Cancel** |

Cada degrau é mais certo que o seguinte, e o seguinte é a rede do anterior.

### O que falta, e é do usuário

**"Tiger Fish (WW)" não tem recorte.** O print que o mostra está
redimensionado (a caixa aparece ~1,37× maior que na tela), e template fora de
escala não casa — a mesma lição de 09/09/2026.

Enquanto não houver um print **1:1** com ele na lista, esse servidor cai no
índice estático, protegido pelas redes de baixo. Os outros quatro já estão
recortados em `data/templates/estado/servidor_*.png`.

> **Como tirar um print 1:1:** com a janela do jogo em 1024×768, capturar a
> janela sem redimensionar (Alt+PrintScreen, ou a captura de janela do Windows).
> Se a imagem for colada e reescalada em algum lugar antes de chegar aqui, o
> recorte não serve.

### As fixtures

`tests/dados/lista_com_4_servidores.png` e `lista_com_3_servidores.png` são
recortes reais dos prints A e B, com nomes e status. É contra eles que os testes
cobram a medição — ela vira teste, não fica só no comentário.

## 22/09/2026, parte 5 — os dois estados da linha, e o que a medição respondeu

O usuário apontou uma inconsistência real nos recortes:

> *"o `servidor_light_in_the_darkness.png` está com o servidor selecionado,
> então está tudo azul no fundo (…) cada servidor tem 2 estados, selecionado e
> não selecionado (…) acho que vai ser melhor para identificar quando está
> selecionado."*

Ele estava certo sobre o fato (os recortes tinham saído de estados diferentes) e
mandou três prints 1:1 da MESMA lista, cada um com uma seleção diferente — que é
exatamente o material para medir.

### O estado NÃO importa

Cada servidor recortado nos dois estados, medido contra todas as linhas de todos
os prints:

| recorte tirado do estado | pior acerto | melhor falso | margem |
|---|---|---|---|
| **SELECIONADO** | 0.999 | 0.413 | **+0.586** |
| não selecionado | 0.999 | 0.418 | **+0.581** |

**0.005 de diferença.** `TM_CCOEFF_NORMED` normaliza o contraste, então o mesmo
template serve para os dois fundos — não é preciso binarizar nem guardar duas
versões por servidor. A hipótese não se confirmou, e é bom que tenha sido
medida em vez de adotada.

### Mas os prints revelaram outra coisa, essa sim

Com cinco telas para medir, apareceu que o **recorte de largura fixa** é melhor
que o recorte ajustado ao texto de cada nome:

| recorte | pior acerto |
|---|---|
| ajustado a cada nome (larguras 57–129 px) | 0.971 |
| **largura fixa (140 px, o centro ± 70)** | **0.999** |

O recorte largo carrega um pedaço do fundo em volta do texto, e é isso que dá à
correlação um contexto estável. A busca usa ± 80 (160 px): os 20 px de folga
absorvem o deslize da janela, que variou 3 px entre os prints.

### A medição final

Cinco prints 1:1, cada template contra cada linha de cada um:

| | |
|---|---|
| pior ACERTO | **0.999** |
| melhor FALSO | **0.442** |
| margem | **+0.557** |
| limiar 0.80 | +0.358 do falso, +0.199 do acerto |

### Tiger Fish: o JPEG não serve, e isso foi medido

O print com "Tiger Fish (WW)" veio pelo WhatsApp — reescalado (0,735 da
original) e em JPEG. Testei se dava para recuperar, usando como prova o **Sky
Ice**, que aparece nessa imagem E nos prints 1:1: recortei o Sky Ice da jpeg
reescalada de volta e medi contra as telas reais.

| | |
|---|---|
| pior acerto | **0.080** |
| melhor falso | **0.216** |
| margem | **−0.136** |

Margem **negativa**: o recorte da jpeg reconhece a linha errada melhor que a
certa. Reescala + JPEG destroem o template — a mesma lição de 09/09/2026, agora
com número.

"Tiger Fish (WW)" segue sem recorte, caindo no índice estático com as redes de
baixo, até existir um print **1:1 em PNG** com ele na lista.

## 22/09/2026, parte 6 — "parece que em algum momento ele parou"

Percepção do usuário, e ela estava **certa**. O log de 9 minutos (19:00–19:09)
conta a história inteira.

### O que estava funcionando

**854** idas à lista, todas com o desfecho certo:

```
19:03:20.184 conta12  o servidor 'Light in the Darkness' NÃO está na
                            lista (fora do ar?) — saindo da lista pelo Cancel.
19:03:20.222 conta12  Fase do login: credenciais
```

O Cancel faz o que tem de fazer.

### O que estava errado: o ritmo

Olhe os carimbos da mesma conta:

```
19:03:20.184   Cancel
19:03:20.790   Cancel      (+0,6 s)
19:03:26.074   Cancel
19:03:26.689   Cancel      (+0,6 s)
```

**Uma volta completa — login, credenciais, Ok, lista, Cancel — a cada ~1,5 s**,
sete contas em paralelo, por dez minutos. Isso é reautenticar contra o servidor
duas vezes por segundo por conta. É inútil (servidor fora do ar não volta em um
segundo) e é o caminho conhecido para a conta bloqueada — o próprio
`MAX_CREDENTIAL_ERRORS` existe porque recusa registrada no servidor tem custo.

### E foi isso que produziu o "parou"

O `PRE_SERVER_TIMEOUT` de 10 minutos não sabe distinguir "cliente travado" de
"servidor fora do ar, e o bot está lidando com isso". As sete contas bateram
nele em sequência:

```
19:03:05 conta01         Falha de login: as telas não avançaram em 10 minutos
19:03:05 conta01         Nova tentativa em 300s
19:03:11 conta09    Nova tentativa em 300s
19:03:13 conta10    Nova tentativa em 300s
19:03:30 conta08     Nova tentativa em 300s
19:03:31 conta12  Nova tentativa em 300s
19:03:32 conta11  Nova tentativa em 300s
19:03:34 conta13      Nova tentativa em 300s
```

E o log confirma o silêncio: **lacuna de 137 s** entre 19:03:34 e 19:05:51 — que
é exatamente quando o usuário reiniciou o bot. Ele não parou; entrou em **cinco
minutos de silêncio absoluto**, e do lado de fora isso é indistinguível de
travado. (Os 14 "Encerrado" do log são do reinício dele, com "Parada
solicitada", não de morte espontânea.)

### As duas correções

**1. O ciclo passa a esperar.** `ESPERA_PELO_SERVIDOR_FORA_DO_AR = 30 s` entre
uma ida à lista e a seguinte, quando o servidor não está lá ou está Offline.
Usa o `_esperar` que já existia — fatiado, com o Parar respondendo na hora.

**2. A espera renova o relógio das telas iniciais.** Ela é progresso, não
travamento: o bot sabe onde está, sabe o que está esperando e está agindo. Sem
isso o `PRE_SERVER_TIMEOUT` mata justamente o ciclo que está fazendo a coisa
certa, e o supervisor entra no backoff de 300 s.

Com as duas, o bot **tenta para sempre**, a cada 30 s, sem martelar o servidor e
sem silêncio que pareça travamento — que é o requisito: *"tem que tentar até
conseguir, mesmo que isso leve dias"*.

### A espera é CEGA, e isso está registrado

`tests/test_catraca_da_espera_cega.py` subiu de 251 para 252 com o porquê: não
há observável. Durante os 30 s a tela é a de **login**, e a única forma de saber
se o servidor voltou é autenticar de novo e abrir a lista — exatamente o custo
que a espera existe para não pagar.

### De quebra: `primeira` era calculado três vezes

Achado ao enxugar: `_do_server` calculava o ponto da primeira linha três vezes, e
a segunda atribuição **descartava** a primeira — a que vinha do quadro inicial,
com âncora por template. Agora é uma só.

## 22/09/2026 — o teto do backoff cai de 300 s para 120 s

Decisão do usuário, depois de entender o mecanismo:

> *"Quanto mais tentativas melhor, e ficar parado pode perder uma janela
> importante de entrar no servidor."*

### O que o backoff é, e o que ele não é

`backoff_delay(tentativa, cap) = min(2 ** (tentativa - 1), cap)` — a escada é
**1, 2, 4, 8, 16, 32, 64, 120, 120…** e ela **zera quando um login conclui**.
Só cresce em falhas **consecutivas**: oito delas para chegar ao teto.

Quem passa por ela: `ClientClosed`, `Disconnected`, `LoginError` e `Exception`.
`BadCredentials` **não** — senha errada desativa a conta, porque mais tentativas
não resolvem e cada recusa é registrada no servidor. `StopRequested` também não.

### Por que não foi removido

O caso que ele protege é real: um cliente que abre quebrado (resolução errada,
`Client.bat` falhando, patch do jogo) faria o bot relançar em **laço fechado** —
sete contas, uma tentativa por segundo, contra o servidor de login, por horas. É
o mesmo dano que `MAX_CREDENTIAL_ERRORS = 5` existe para evitar, e o projeto já
pagou para aprender isso.

O que mudou não é a existência: é o **preço do pior caso**. A janela perdida cai
de 5 min para 2.

### E o caso que motivou a conversa já não passa por aqui

O "servidor fora do ar" **deixou de virar `LoginError`**: a
`ESPERA_PELO_SERVIDOR_FORA_DO_AR` renova o relógio das telas iniciais, e o ciclo
tenta a cada 30 s indefinidamente, sem acionar backoff nenhum. Foi esse caminho,
e não o backoff, que produziu os 5 minutos de silêncio de 22/09/2026.

### Onde o número mora

`BotConfig.relogin_backoff_cap`, e ele é **persistido no `data/config.json`** —
mudar só o default do código não teria efeito nenhum numa instalação existente.
Os dois foram alterados. Travado por `test_backoff_do_login` (removido em 06/10/2026).

## 23/09/2026 — os servidores voltaram e o bot não reconhecia

560 Cancel seguidos, com o servidor **na tela**. O log não deixava dúvida:

```
09:51:06.857 conta08  Tela: lista de servidores
09:51:07.139 conta08  o servidor 'Light in the Darkness' NÃO está na lista
                         (fora do ar?) — saindo da lista pelo Cancel.
```

E **zero** "Selecionando servidor": nunca chegou a clicar.

### O reconhecimento estava certo — medido na tela real

Capturei as janelas do jogo em execução e medi cada template contra cada linha:

| linha | nota |
|---|---|
| L0 White Horse [NEW] | **0.999** |
| L1 (Tiger Fish, sem recorte) | — |
| L2 Sky Ice (GSM&BI) | **0.999** |
| L3 All Stars | **0.999** |
| L4 **Light in the Darkness** | **1.000** |

O servidor estava lá, na linha 4, e o template o reconhecia perfeitamente.

### O erro era de ONDE o quadro vinha

`_do_server` chamava `self.detector.detect()` por conta própria — uma **segunda
captura**. E `Detection.frame` existe exatamente para isso não acontecer. O
comentário está em `login_states.py` desde antes:

> *"Quadro usado nesta detecção. Guardado de propósito: capturar duas vezes para
> a mesma decisão é caro e, pior, **a segunda captura pode falhar sozinha** —
> foi exatamente isso que travou o bot na seleção de personagem."*

Eu repeti um defeito que o projeto já tinha documentado.

Com o quadro nulo, `linha_do_servidor` devolvia `None` e o bot lia isso como *"o
servidor não está lá"*. **Confundir "não sei olhar" com "não está"** é o mesmo
erro do pino do `Input` de 09/09/2026 — e a mesma regra o corrige.

### As duas correções

1. **`_do_server(det)` recebe o `Detection` do laço** e usa `det.frame`. Uma
   captura por decisão. A captura de DENTRO do laço de seleção continua e é
   legítima: ela confere o realce **depois** do clique, então precisa de quadro
   novo.
2. **Sem quadro não cancela.** "Não achei" só vale como "não está na lista" se
   deu para olhar:

```python
if (lida is None and quadro is not None
        and self.detector.sabe_reconhecer(wanted)):
```

### De quebra

As três constantes da lista de servidores (`TENTATIVAS_DE_SELECAO`,
`VOLTAS_NA_LISTA_DE_SERVIDORES`, `ESPERA_PELO_SERVIDOR_FORA_DO_AR`) mudaram para
`login_states.py`, junto das outras medições da mesma tela. `login.py` estava
raspando a catraca de tamanho a cada alteração — agora tem folga, e as políticas
da tela ficam onde já moram os limiares dela.

## 23/09/2026 — o quinto recorte: "Tiger Fish (WW)"

O usuário mandou duas referências novas com a lista **completa**, uma delas com
o Tiger Fish selecionado. Com elas os cinco servidores passam a ser
reconhecidos.

### Medição, nos dois prints que mostram os cinco

| | |
|---|---|
| pior ACERTO | **0.966** |
| melhor FALSO | **0.413** |
| margem | **+0.554** |
| erros | **0** de 10 |

E na **tela real do jogo**, com o bot rodando:

```
L0 White Horse [NEW]      0.999
L1 Tiger Fish (WW)        1.000
L2 Sky Ice (GSM&BI)       0.999
L3 All Stars              0.999
L4 Light in the Darkness  0.966
```

Cada um na sua linha, e o melhor falso em qualquer linha fica em 0.41.

### O que custou caro, e fica registrado

Tentei extrair o recorte derivando a posição da linha da **âncora do título**
(`título + (-148, +51)`, que é o que o bot usa). Deu **18 erros de 20**.

O motivo: as duas referências novas são **recortes da caixa**, não a janela
inteira. Nelas o delta título→primeira linha mede 64 px; na área de cliente
completa, 51. O offset da âncora só vale quando a origem é a área de cliente —
num recorte arbitrário ele aponta para o lugar errado, e à esquerda chega a
sair da imagem.

**Para EXTRAIR um recorte, não se usa sistema de coordenadas.** O template é o
texto: acha-se o texto por projeção horizontal dentro da caixa e recorta-se
centrado nele. Coordenada é para o bot CLICAR, não para a ferramenta recortar.

Duas armadilhas menores no caminho, ambas medidas:

* a **moldura dourada** da caixa é clara e entra na projeção — a janela de
  varredura precisa começar dentro da tabela (x ≥ 40 nos recortes), senão o
  centro do texto é puxado para a borda;
* os dois primeiros grupos de texto são o **título** e o **cabeçalho**
  ("Server Name"), não servidores.

### Os cinco recortes

`data/templates/estado/servidor_*.png`, todos 140×17, todos com o mesmo método
(largura fixa em torno do centro do texto). `server_rows` está completa e o
índice estático deixou de ser usado em qualquer servidor conhecido.

## 23/09/2026 — o defeito era de UM PIXEL

O bot continuava cancelando com o servidor na tela. O diagnóstico feito **de
fora** (capturando a janela por conta própria) via os cinco nomes a 0.999 —
então o template e o limiar estavam certos, e o problema estava no que o **bot**
enxergava no momento da decisão.

### A instrumentação que respondeu

Gravar, no ponto exato da decisão: o quadro usado, a posição da primeira linha e
a nota **bruta** (sem limiar) de cada linha. Saída:

```
LISTA: nao achei | alvo='Light in the Darkness' | primeira=(342, 246)
     | quadro=(768, 1024, 3) | notas=[0.324, 0.253, 0.296, 0.177, 0.506]
```

`primeira` e `quadro` **idênticos** aos do diagnóstico externo. Só as notas
diferiam: 0.506 onde eu media 0.966.

### A causa: a região era três pixels mais curta que o necessário

Rodando no quadro que o próprio bot salvou, com busca **livre** na coluna:

> o texto casa a **1.000** com o topo do recorte em **y = 320**

E a região do código ia de 316 a 336 — altura 20, a **altura da linha**. Um
recorte de 17 px dentro de uma janela de 20 só pode ter o topo entre 316 e
**319**. O texto estava em 320. **Um pixel fora.**

A minha medição externa usava altura 21 (até 337), e por isso casava.

O que empurrou o texto para fora: o centro real da primeira linha ficou **2 px**
abaixo do que a âncora calcula. Dois pixels de desvio numa janela de quatro
posições.

### A correção: a altura da busca sai do RECORTE, não da linha

```python
alto = modelo.shape[0] + 2 * FOLGA_EM_Y_DA_BUSCA
```

Medido no quadro real do bot:

| folga | pior acerto | erros |
|---|---|---|
| **0** (o que estava no código) | 0.386 | **5** de 5 |
| 2 | 0.999 | 0 |
| **6** (escolhida) | 0.999 | 0 |
| 14 | 0.999 | 0 |

6 fica no meio do platô: três vezes o desvio observado, e muito longe dos 20 px
que seriam necessários para a busca alcançar o texto da **linha vizinha** — que
é o limite real desta folga.

A mesma correção foi aplicada ao status ("Offline"): o recorte dele é mais baixo
(12 px) e por acaso já tinha folga, mas depender de acaso é depender de sorte.

### A lição

**Região de busca se dimensiona pelo que se procura, não pelo espaço onde se
procura.** Derivar da altura da linha parecia natural e escondeu uma margem de
4 posições — que 2 px de desvio de âncora consumiram inteira. E o defeito não
aparecia em nenhum print preparado: só no quadro que o bot capturou sozinho.

`tests/dados/lista_como_o_bot_ve.png` é esse quadro, recortado na caixa. A
instrumentação foi removida no mesmo passo.

## 23/09/2026 — "servidor no título" não é "já entrou"

Com o servidor **Offline**, duas contas ficaram presas oscilando entre duas
fases, quatro vezes por segundo:

```
11:55:55.243 conta01  Fase do login: servidor
11:55:55.244 conta01  Fase do login: aguardando entrar (fila ou personagem)
11:55:55.506 conta01  Fase do login: servidor
11:55:55.506 conta01  Fase do login: aguardando entrar (fila ou personagem)
```

**2014 mudanças de fase** numa conta, **899** noutra — e só 41 "Selecionando
servidor" no log inteiro. O `_do_server` quase nunca rodava.

### A causa

```python
elif self.phase is Phase.SERVER:
    if det.connected:
        self._set_phase(Phase.ENTERING)
        return
    self._do_server(det)
```

`det.connected` é só **"o servidor está no título"**. E o título era
`Talisman Online | Light in the Darkness | ver.6402` — **com a lista de
servidores aberta na tela**. O cliente põe o nome no título quando a linha é
escolhida, e ele fica lá.

Então: a fase pulava para `ENTERING` sem selecionar nada, o laço via a lista e
devolvia para `SERVER`, e a fase pulava de novo. Para sempre — sem nunca
perceber que o servidor estava Offline, sem nunca cancelar.

O ramo `CREDENTIALS` tinha o mesmo defeito: com o título preenchido, ele pularia
o preenchimento das credenciais.

### A correção: dar nome ao conceito certo

```python
@property
def passou_das_telas_iniciais(self) -> bool:
    return self.connected and self.screen not in (
        LoginScreen.LOGIN_SCREEN, LoginScreen.SERVER_LIST,
        LoginScreen.PRE_SERVER)
```

**A tela é a testemunha que faltava.** Título com servidor + lista na frente
significa que a conta escolheu um servidor um dia, não que entrou.

Os três usos passaram para a propriedade nova: os dois ramos de `_advance_phase`
e o relógio das telas iniciais — que eu já tinha corrigido em 22/09 com uma
variável local, e agora usa o mesmo conceito, num lugar só.

### A terceira vez que este erro aparece

É o mesmo padrão de 09/09 (o pino do `Input`) e de 23/09 (o quadro nulo virando
"não está lá"): **um sinal parcial tratado como conclusão**. "Tem servidor no
título" não é "entrou", assim como "não consegui ler o processo" não é "não é o
jogo" e "não achei o nome" não é "não está na lista".

## 06/10/2026 — o bot matava o cliente que só estava CARREGANDO

Relato: notebook de um amigo do usuário, monitor 1366x768, jogo em 1024x768. O
bot abria o jogo e, antes da tela de login aparecer, fechava e abria de novo.
Log e vídeo em `D:\Versoes do Bot\logBob\06-10-26 20-31`.

### Medição (vídeo quadro a quadro + log)

    processo nasce .......................... 20:32:44   (PID 6688)
    janela achada (8 s cegos + _find_window)  20:32:53
    login começa, âncora some por 5 s ....... 20:32:55 -> 20:33:00
    título ainda 'Game', tela "Loading..." .. 20:33:02
    título 'Talisman Online | ver.6402' ..... 20:33:30   (tela de login=True)

Do processo ao título da tela de login: **de 18 a 46 s**. No vídeo o cliente
aparece preto, cresce, fica no "Loading..." e é morto no meio dele (t=24 s =
20:34:43 no log, "Cliente PID 5340 encerrado para reinicializar a
renderização").

### A causa

Duas peças certas sozinhas, erradas juntas: a espera depois de lançar é CEGA
(`ESPERA_DEPOIS_DE_LANCAR` = 8 s), e `_advance_phase` chama `_do_credentials`
sem olhar a tela. Em 1024x768 a âncora ausente por 5 s vira `LoginRenderStale`
— que foi feita para a renderização que não acompanhou o ajuste da janela, não
para jogo carregando. Resultado: mata, reabre, e no segundo fracasso solta o
cliente (o pino recusa o título 'Game') e abre um TERCEIRO.

### A correção: perguntar ao título

`AccountSupervisor._esperar_o_jogo_carregar`: só no cliente recém-lançado,
depois do pino gravado e antes do `LoginSequence`, espera o título da tela de
login (`_na_tela_de_login`: 'Talisman Online | ver.XXXX'). Teto `TETO_DO_CARREGAMENTO_DO_JOGO` (hoje 5 min, ver a
subseção "Cliente em 'Game' não se troca" abaixo). De quebra, o
`garantir_area_cliente_minima` do `LoginSequence.__init__` passa a rodar depois
do carregamento, como o docstring dele já exigia.

Não se mexeu na âncora de 5 s. O `LoginRenderStale` foi ajustado para não
matar o cliente: o supervisor libera a janela (sem PIN) e tenta novamente
no mesmo processo com espera crescente. O redimensionamento
(`garantir_area_cliente_minima`) só roda no primeiro cliente da sequência
(via flag `redimensionar` em `LoginSequence`), pois o jogo só redesenha no
primeiro `SetWindowPos` de cada processo. Ponto ainda sem medida: o título
na fase 640x480 de antes do "Loading..." (o log mostra só 'Game' e o título
final). O log novo "Jogo carregado em N s" é a medição — conferir na
próxima rodada lenta.

### Uma conta, um cliente: o descartado é fechado (pedido do usuário)

No mesmo log, o segundo `LoginRenderStale` "preservava o cliente", a volta
seguinte recusava o pino (título 'Game', ainda no "Loading...") e abria outro:
dois clientes para uma conta, o primeiro esquecido. O usuário: *"não é
interessante deixar a janela do jogo aberta; se for para usar outra, fecha a
que vai ser descartada"*.

`_fechar_o_cliente_descartado` roda onde o pino é recusado, antes de abrir o
cliente novo. Fecha só com a identidade confirmada (hwnd existe, é do PID do
pino, client.exe, de nenhuma outra conta) e sem personagem na memória — janela
logada (à mão, por exemplo) não é tocada; hwnd reciclado não passa. E a espera
do carregamento fecha o PID recém-lançado se a janela some com o processo vivo.

Sobre o título: segundo o usuário, na tela de login ele é sempre
'Talisman Online | ver.####' (só a versão muda) — é o que `_na_tela_de_login`
confere. Durante o "Loading..." o log mediu 'Game'.

### Cliente em 'Game' não se troca: espera até 5 min (pedido do usuário)

*"Enquanto está 'Game' não deve ser trocado, pois ainda está abrindo e,
dependendo do computador, se for mais fraco vai demorar mais tempo; só vai
fechar se ficar mais de 5 minutos e não mudar."*

- O pino aceita a janela com título 'Game' (`TITULO_DO_JOGO_CARREGANDO`): a
  identidade já vem do hwnd do PID do pino ser um client.exe. Readotada, ela
  segue para a espera do carregamento em vez de ser trocada.
- A espera vale para TODO cliente não logado (recém-aberto, reusado, readotado);
  quem já saiu de 'Game' passa direto.
- O teto (`TETO_DO_CARREGAMENTO_DO_JOGO` = 300 s) conta do NASCIMENTO do
  processo (`create_time`), para a readoção não zerar o relógio. Estourou: o
  bot fecha aquele PID e a volta seguinte abre outro. O teto de 120 s com
  "segue para o login assim mesmo", da primeira versão, saiu.
- O vigia global não interfere: durante o login ele só julga fato do sistema
  (processo morto, janela sumida), não janela que não responde.
- Título vazio ou ilegível conta como "ainda abrindo" ("não sei" não troca
  cliente). E o pino do cliente recém-lançado é gravado assim que a janela
  aparece, ANTES dos 8 s de `ESPERA_DEPOIS_DE_LANCAR` -- Parar nesse meio não
  deixa cliente sem dono. Janela que nunca aparece: o bot fecha o PID que ele
  mesmo abriu.

## 07/10/2026 — na seleção, o bot clicava na plaquinha por cima da entrada

Relato (mesmo notebook lento, log `D:\Versoes do Bot\logBob\06-10-26 23-16`):
login e servidor passaram; na seleção de personagem o bot "fica clicando só no
personagem" e nunca entra. O log: plaquinha (512, 635) + Enter Game (512, 730,
achado na imagem) a cada ~4 s, cinco vezes.

**Descartado, medido:** coordenada (na máquina do usuário os mesmos pontos,
(512, 636) e (512, 731), entram na primeira; login, OK e lista de servidores
funcionaram no notebook com a mesma conversão) e barra de tarefas cobrindo o
botão (o usuário pôs o Enter Game atrás da barra e o bot entrou).

**O que sobra, e é defeito do código:** a chegada na seleção zerava
`last_enter_attempt` em TODA volta do laço, contra o próprio docstring
("chamado a cada N s"). Plaquinha, 0,6 s, Enter Game, 1,5 s, leitura de tela —
e de novo a plaquinha. Na máquina do usuário o personagem entra em ~2 s e isso
nunca aparece; no notebook, onde uma leitura de tela leva de 1,4 a 3,2 s
(`latencia.jsonl`) e o jogo levou 72 s para abrir, o clique na plaquinha caía
por cima da entrada que ainda processava.

**Correção:** só a CHEGADA na seleção dispensa a espera (`selecao_vista`); depois
vale `ENTER_RETRY_SECONDS`, com a tela consultada a cada volta (saiu da seleção,
para de clicar). Volta à tela de login ou à lista de servidores reabre a
chegada. **Ainda não confirmado no notebook** — se seguir sem entrar, o próximo
passo é um vídeo da seleção com o bot rodando.

## 07/10/2026 — Lançar o client.exe sem o Client.bat

Pedido do usuário: ele escolhe só a **pasta do Talisman Online** (config
`pasta_do_jogo`; a antiga `client_bat` migra sozinha para a pasta do `.bat`). O
bot faz o que o `.bat` fazia, em 3 passos: (1) subir para administrador, (2)
`cd` para a pasta do jogo (chamado de outro diretório, o cliente quebra — era o
motivo do `.bat`), (3) `start client.exe ur;name=test;ip=54.84.182.198;port=8888`.
Agora o `client.exe` é criado direto, com a pasta do jogo como diretório de
trabalho e a mesma linha de comando, herdando o admin do bot.

**Ganho:** o PID vem da criação do processo, exato — sem a diferença de
`client_pids` antes/depois, que corria com outra conta lançando ao mesmo tempo
ou com um cliente aberto à mão. Sem janela de cmd/PowerShell piscando e sem
depender de arquivo nenhum na pasta além do `client.exe`. Pasta sem ele:
"client.exe não encontrado na pasta: …".

**Reserva:** `supervisor.LANCAR_PELO_CLIENT_BAT = False`; `True` volta a abrir
o `Client.bat` da pasta, como antes.

**Falta MEDIR ao vivo:** que o PID criado é o mesmo que fica com a janela do
jogo — isto é, que o `client.exe` não se relança num processo filho. Se
relançar, o pino aponta para um PID morto: ligue a reserva até corrigir.

---

### 09/10/2026 — "Connecting" e "Connection interrupted" no login: insistir rápido, nunca fechar

Palavra do usuário: *"Connection interrupted [...] é um bug ou algo que o ADM fez
para evitar fila [...] o servidor está online, e quanto mais tentativas e mais
rápido tentar melhor [...] nunca deve fechar a janela do jogo"*. E sobre o
"Connecting to the server, please wait a moment.(3)": *"mesmo que chegue nessa
mensagem [...] (3) pode ainda entrar"*. Prazo final escolhido por ele: 10 s.

Medido nos logs de 07–09/10/2026:

* **O Cancel saía em 0 s em 136 de 213 vezes.** `connecting_since` só era zerado
  depois do Cancel; quando a caixa sumia sozinha (entrou, ou virou outra tela), o
  relógio ficava velho e a PRÓXIMA aparição já nascia "estourada". Agora o laço
  `run` zera o relógio sempre que a tela não é `CONNECTING`.
* **A janela era morta no vaivém login ↔ Connecting** (07/10, 02:50 e 03:03):
  o `LOGIN_SCREEN_MAX_SECONDS` (2,5 min) só zerava em tela que chegava ao `else`
  do laço, e `CONNECTING`/`CONN_INTERRUPTED` davam `continue` antes. Agora essas
  duas telas zeram o cronômetro da tela de login e renovam o
  `PRE_SERVER_TIMEOUT` — são o servidor respondendo, não login parado.
* **`SEGUNDOS_CONECTANDO` 6.0 → 10.0** (número do usuário).
* **REVERTIDO o achado A12** (27/09/2026: 30 s de espera da 2ª "Connection
  interrupted" seguida em diante, por 786 autenticações em 1h52). Escolha do
  usuário, com o custo aceito: o servidor está online e barrando de propósito,
  e a tentativa rápida é o que faz entrar.

Não mudou: a variante *"please open client again"* fecha o cliente pelo PRÓPRIO
jogo (`ClientClosed`), e a queda com sessão ATIVA continua em `_encerrar_caido`.

---

### 13/10/2026 — Escolha do servidor: no máximo 3 s da lista até o Ok

Pedido do usuário: da janela "Server List" na tela até o clique no Ok, **no
máximo 3 s mesmo em PC fraco** (no PC de um amigo a etapa estava lenta), e mais
rápido em PC forte, sem perder confiabilidade.

O defeito achado no caminho (mudança S2 de 11/10, `8a5139a`): a conferência do
realce depois do clique usava `detect(frame=ultimo_quadro)` — o quadro de ANTES
do clique. O "confirmado" só aparecia porque a lista abre com a linha certa já
marcada; com outro servidor marcado, as 3 tentativas liam a mesma imagem velha,
davam "falha" e o Cancel entrava em laço.

O que ficou:

* **Linha já marcada na chegada → Ok direto**, sem clique e sem espera: o
  realce no quadro que reconheceu a lista é a prova.
* **Depois do clique, a tela é perguntada**: captura nova a cada
  `PASSO_DO_REALCE_DO_SERVIDOR` (50 ms) até o realce cair na linha certa, com
  `TETO_DO_REALCE_DO_SERVIDOR` (0,8 s) por clique. Substitui o `sleep(1.0)`
  cego. 3 cliques × 0,8 s cabem nos 3 s.
* **"Servidor ausente" só depois de quadros novos** por `TETO_DO_NOME_NA_LISTA`
  (0,6 s). Em 13/10 houve 60 Cancels + 30 s cada decididos ~25 ms depois do
  primeiro quadro da lista.
* **Depois do Ok, a saída da lista é perguntada com UM template**
  (`lista_na_tela`), não com o `detect` completo: medido 188 ms por `detect`
  neste PC (forte), contra ~30 ms de todas as leituras da escolha juntas.
* **Medição no log:** `Escolha do servidor: lista na tela -> Ok em X s (N
  clique(s) na linha)`, contada do início da captura que viu a lista; acima de
  `LIMITE_DA_ESCOLHA_DO_SERVIDOR` vira aviso. Os tetos são PROVISÓRIOS até essa
  linha ser lida no PC fraco.

Fumaça nos prints reais (`serverlist.png`): nome achado na linha 4, realce na
linha 4, `lista_na_tela` verdadeiro na lista e falso na caixa de aviso.

---

### 13/10/2026 — Aviso que o bot não conhece: fechado pela moldura da caixa

Palavra do usuário: *"cada vez está aparecendo novas coisas que travam o login
pois o bot não reconhece, então é melhor fazer algo genérico que a mensagem
seja fechada"*.

O caso que disparou: **"Login server is disconnected, please try later."** O
detector lia o print como **tela de login (0,992)** — o formulário aparece por
baixo da caixa. O bot digitava por trás dela, a conferência visual do campo
falhava e o supervisor tratava como "renderização desatualizada": 14.465 vezes
em 3 dias ("campo usuário não foi confirmado visualmente"), 5.725 só entre 07h e
08h de 13/10. A rede genérica que já existia (`_modal_travando_antes_do_servidor`)
depende da flag de modal na memória e disparou **zero** vezes em 5 dias com
caixas na tela — por isso a rede nova é pela IMAGEM.

Medido nos prints reais (template = faixa preta do título + ornamentos, 102×30,
recortado de `connection.png`):

    Connection interrupted 1,000 | Login server is disconnected 0,978
    Connecting... 0,999 | Server List 0,639 | formulário de login 0,624

Botão de baixo a (−0,5, 173,5) do centro da faixa nos três avisos → (0, 173).

Travas: vem depois de todo aviso conhecido e da fila; a memória dizendo fila
bloqueia o clique só em `Phase.ENTERING` (antes disso não existe fila, e um
texto velho no endereço travaria a rede); persistência de
`SEGUNDOS_DO_AVISO_NA_TELA` (1 s, provisório) antes do clique; e um TETO —
`CLIQUES_NO_AVISO_SEM_EFEITO` (3) cliques seguidos sem a caixa sumir reabrem o
cliente. Sem o teto, uma caixa cujo botão não fica a (0, 173) ficaria em laço
para sempre, com os relógios zerados escondendo o laço (achado da revisão; antes
da rede, a mesma caixa lida como tela de login acabava reaberta pelo
`LOGIN_SCREEN_MAX_SECONDS`). O vaivém aviso → login → aviso zera a conta: o
servidor recusando nunca fecha a janela.

No mesmo passo: toda caixa tratada (`TELAS_DE_AVISO`) zera o relógio da tela de
login. Em 12/10 a conta15 teve a janela fechada 10 vezes, uma a cada ~7 min,
no vaivém login ↔ Acquiring IP — o mesmo defeito já corrigido para o Connecting.

## 13/10/2026 — cliente novo: sem os 8 s cegos, e o login espera a primeira tela

Medido no PC do usuário (cliente novo, 1632x918, só observando — nenhum clique),
duas vezes:

    janela ................................ 0,3 s   (título 'Game', 640x480, sem captura)
    janela no tamanho final ............... 5,2-6,5 s (ainda 'Game', captura "desconhecida")
    título 'Talisman Online | ver.6402' ... 9,5-10,6 s
    tela de login na imagem ............... 9,5-11,7 s  (até 1,1 s DEPOIS do título)

Duas conclusões. (1) `ESPERA_DEPOIS_DE_LANCAR` (8 s cegos) não protegia nada que
o `_esperar_o_jogo_carregar` não proteja: o título já é 'Game' desde 0,3 s, e a
espera pelo título sai no instante certo. Os 8 s saíram. (2) O buraco era entre
o título e a tela desenhada: o `_advance_phase` digitava sobre uma captura
"desconhecida", a conferência do campo falhava e o supervisor pagava o backoff
(3-7 s, 2-3 tentativas por cliente novo).

`LoginStateDetector.esperar_a_primeira_tela`, chamado pelo `LoginSequence.run` antes da primeira volta, `espera.ate`
até a captura dizer uma tela conhecida (`TETO_DA_PRIMEIRA_TELA` = 10 s, passo
0,25 s). Sem captura é "não sei" e segue na hora, pelo roteiro — PC sem captura
não paga o teto. A linha `Primeira tela do login: <motivo> em X s` é a medição.

Ao vivo (conta15, cliente novo): `Jogo carregado 7 s depois de abrir`,
`Primeira tela do login: confirmado em 0.62 s`, login inteiro em 17,5 s
(18,9 s na rodada de antes, com os 8 s cegos), nenhuma tentativa perdida.

### Depois do OK: o `sleep(1.25)` virou pergunta

O `sleep(1.25)` cego depois do OK das credenciais existia para o laço não ver o
formulário ainda na tela e refazer as credenciais. Virou
`LoginStateDetector.esperar_sair_do_formulario`: captura nova até a tela deixar
de ser o formulário (teto `TETO_DA_SAIDA_DO_FORMULARIO` = 3 s). Sem captura, a
espera cega de antes (`ESPERA_CEGA_DEPOIS_DO_OK`). Ao vivo: `confirmado em
1.43 s`. Ganho de tempo ~0 neste PC (a lista leva 1,6-1,9 s de qualquer jeito);
o ganho é não depender da sorte do relógio no PC lento. A outra espera do item
("~2 s entre servidor confirmado e aguardando entrar") já não existe: Ok →
`aguardando entrar` em 0,15 s desde o commit 4e60408.

## 13/10/2026 — "Erro de usuário/senha" esporádico: vem logo depois da conta cair

Investigação (item 9 do lote de 13/10). Linha do tempo de `Erro de usuário/senha`
nos logs de 11-13/10 contra os lançamentos e as entradas no mundo:

    11:17:17 conta15 no mundo -> 11:17:38 cliente NOVO -> 11:17:52 erro (1 de 5)
    12:39:01 conta15 no mundo, cliente derrubado -> 12:39:21 novo -> 12:39:34 erro
    17:09 conta15 no mundo (teste) + 17:37 OUTRO processo loga a MESMA conta
      -> 18:42 cliente derrubado e relançado -> erro + "Conexão interrompida"
         depois da lista em TODA tentativa, por mais de 15 min; o mesmo com o
         código de antes da divisão do login.py (worktree), então é o servidor
    01:31 conta01 / 11/10 06:59 conta14: relogins de madrugada

Leitura: o servidor ainda segura a sessão anterior da conta (cliente derrubado,
ou dois clientes na mesma conta) e responde com a caixa de erro de senha ou com
"Connection interrupted". Cada episódio teve UMA recusa, e o contador de 5 zera
quando a lista de servidores aparece (`login.py`, o reset medido em 01/09) —
então hoje isso não desativa conta. O risco que sobra é teórico: 5 recusas
seguidas SEM chegar à lista.

O template é `"User name or password error. (12)"` a 0,80, e casaria a mesma
frase com outro código. Para saber se a caixa desses casos é senha errada de
verdade ou "conta em uso", o bot passa a guardar o recorte dela em
`logs/avisos/<hora>-<conta>-erro-de-senha.png` toda vez. Proteção extra (não
contar a recusa logo depois de a sessão cair) fica para quando o recorte
mostrar o código.

---

### 13/10/2026 — PC fraco: a escolha do servidor media 4-8 s; o custo era o `detect`

Log do PC de um amigo (`logBob/13-10-26 23-06`): `Escolha do servidor: lista na
tela -> Ok em 7.70 / 5.21 / 3.68 / 4.92 / 3.83 / 3.80 s`, sempre "já vinha
selecionado" (0 clique). Do "Tela: lista de servidores" ao Ok passava só ~1,4 s;
o resto era RECONHECER a lista. O `latencia.jsonl` dele mostra por quê:

    LoginStateDetector.detect   n=25  mediana 2.837 ms  máx 5.474 ms
    lista_na_tela (1 template)  n=8   mediana   221 ms
    find_button   (1 template)  n=13  mediana   256 ms
    image_says_in_world (2)     n=25  mediana   498 ms

Cada busca de template ~220-250 ms lá, contra ~13 ms aqui (15-20x; a captura é
só ~4x mais lenta, então a suspeita é concorrência de CPU/threads do OpenCV com
várias contas -- NÃO medido, não mexido). A lista era a 13ª das ~15 buscas.

Podas, todas sem mudar o resultado do `detect` (ver "DETECÇÃO BARATA" em
`login_states.py`):

* **Antes do servidor** (título lido, sem servidor): HUD, seleção de personagem
  e fila não são procurados. Base: ~21 mil "Tela:" do log, essas três SEMPRE com
  servidor no título; login e lista, nunca.
* **Porteiro:** a moldura da caixa (1 busca) decide se as 5 caixas medidas com
  ela são procuradas. Erro de senha e servidor ocupado ficam fora até a moldura
  deles ser medida (o recorte salvo agora começa 70 px acima do texto para
  pegá-la). Auditoria a cada 10 respostas "sem caixa": se uma caixa medida
  aparecer, o porteiro é desligado no cliente com ERRO no log.
* **Âncora da lista reaproveitada** em `_do_server`: o `detect` já achou
  `state_server_list` -- rebuscar para a 1ª linha e para o Ok eram 2 x ~250 ms.

Diferencial em 114 detecções sobre todos os quadros em disco (prints, `entrada/`,
20 quadros da lista, recortes): **0 divergências** (fora 9 combinações
impossíveis: mundo/seleção/fila com título sem servidor). Lista de servidores:
**15 -> 4 buscas**. Estimado no PC fraco: ~3,3 s -> ~0,9 s por `detect`.

---

### 19/10/2026 — Fonte sem suavização: o nome do servidor pelo VENCEDOR da linha

Log do PC do amigo (`logBob/19-10-26 12-18`): 12 vezes seguidas, em 1024x749,
1280x600 e 1280x689, *"o servidor 'Light in the Darkness' NÃO está na lista"*
→ Cancel + 30 s. O login não passava. Em 18/10 o mesmo código escolheu o
servidor 91 vezes no PC dele.

Os prints da lista (o dele em JPEG, o daqui em PNG) mostram a MESMA lista, 5
servidores, "Light in the Darkness" na 5ª linha. A diferença é o texto: no PC
dele a fonte do Windows é desenhada **sem suavização** (branca, "pixelada").
Os recortes dos avisos dele mostram a virada em **17/10 por volta das 19h**:
antes casam 1,000 com o texto suavizado, depois só com o sem suavização. Em
18/10 o nome ainda passava (a linha certa vinha MARCADA, fundo azul); em 19/10
a lista abriu marcando White Horse e o "Light in the Darkness" em fundo preto
caiu para **0,777** (JPEG), abaixo do limiar de 0,80.

Medido por linha, cada uma contra os 5 recortes (`login_lista.py`, ao lado do
`NOTA_MINIMA_DO_VENCEDOR`): o nome certo vence em TODAS as linhas, com folga
mínima de 0,393 lá e 0,586 aqui; nome errado nunca passa de 0,413. Daí a 2ª
leitura de `linha_do_servidor`: sem ninguém acima do limiar, a linha vale se o
nome pedido passa de 0,60 E vence os outros nomes conhecidos por 0,20. O
limiar estrito continua sendo a 1ª leitura; sem outro recorte para comparar,
não aceita. Validado em 9 quadros (3 prints + 5 da lista daqui + o
`serverlist.png`): os 5 nomes nas 5 linhas certas; linha apagada → "não está".

Alternativa reprovada: recortar modelos do texto sem suavização a partir dos
prints dele — são JPEG, e template não se tira de JPEG (`INVARIANTES`).

Também a conferir com o amigo: reativar no Windows "Suavizar bordas das fontes
de tela" (Opções de desempenho) devolve o texto que os outros recortes de texto
esperam (a caixa do nick já precisou de modelo próprio por isso em 18/10).

---

### 19/10/2026 — "Connection succeed." não é aviso para fechar

A rede genérica (moldura da caixa → clique no botão de baixo em 1 s) clicava o
**Cancel** da caixa *"Connection succeed."*, que é de PASSAGEM: a conexão deu
certo e a lista vem a seguir. O clique cancelava o login. Todos os recortes
"não reconhecidos" guardados foram dessa caixa — os 3 daqui em 17/10 e os do
PC do amigo de 16 a 19/10 (47 no total); em 18/10 os 3 de lá devolveram o
login às credenciais.

Reconhecida pela palavra **"succeed."** (55x15), recortada dos avisos que o
próprio bot guardou em PNG, um modelo por fonte (suavizada daqui, sem
suavização de lá): 0,833-1,000 nas 47 caixas, máx 0,686 em 351 outras telas e
caixas (erro de senha, Connecting, Connection interrupted, falha de conexão,
listas). Com ela, o aviso ganha o prazo do Connecting (`SEGUNDOS_CONECTANDO`)
em vez de 1 s; se a caixa travar mesmo, o Cancel continua sendo a saída.

## 01/12/2026 — espera do servidor fora do ar: 30 s → 1 s

Decisão do usuário: tentativas de login uma atrás da outra, sem espera longa.
`ESPERA_PELO_SERVIDOR_FORA_DO_AR = 1.0` em `login_lista.py`; a lógica da espera
(renova o relógio das telas, `_esperar`) continua. Para voltar a espaçar, suba
o número. O risco antigo (854 idas em 9 min no servidor de autenticação,
22/09/2026) volta junto com o servidor realmente offline.

Causa do dia: a lista do jogo ganhou "Ruby Lotus (NEW)" (6 linhas); o bot
varria 5 e tratava "Light in the Darkness" como ausente. Corrigido em
`Coords.server_rows`.

## 07/12/2026 — a tela de personagens pelo Lua do jogo (WBOT P11)

O usuário liberou o ClientGate sem personagem no mundo (`out_of_game=True`)
para melhorar o login. `core/login_pelo_lua.py` traz o jeito em produção no
WBOT (`frm_wbot_fila.lua`) e no FaustoBot: `uiCharGetRoleCount(true)`,
`uiCharGetRoleInfo(i, true)` (índice a partir de 0; nome, ?, ?, preso,
renomear, congelado), `uiCharGetCurrentRoleIndex()`, a fila por
`laySelectChar.frmGameWatting` visível e o PIN por
`laySelectChar.<lbLayerSelectChar|1|2>.frmPin`; para agir,
`uiCharSelectRole(i)`, 1 s, conferir o índice, `uiCharEnterGame()`.

- Por que pelo NOME: a ordem dos índices (no WBOT centro 0, direita 1,
  esquerda 2) não foi medida aqui; o nome guardado não depende dela.
- Por que só lê: não há jeito seguro de pôr uma conta na tela de personagens
  sem fechar o cliente (regra absoluta), e relogins naturais são raros (13 em
  05/12, 1 em 06/12, 0 em 07/12). Ligar `ENTRAR_PELO_LUA` depois que um relogin
  real mostrar no log a lista certa, o selecionado certo e o nome no índice.
- **Medido e LIGADO no mesmo dia.** O usuário cedeu a conta17 (offline,
  sem cliente: nada a fechar). `login_isolado.py` elevado, com
  `ENTRAR_PELO_LUA` ligado só no processo do teste, 10:49 de 07/12/2026:
  gate instalado na tela de personagens em ~0,27 s; "Seleção pelo jogo:
  [('IgniFay001', False)]; selecionado 0; fila False; PIN False;
  'IgniFay001' no índice 0"; `uiCharEnterGame` às 10:49:46.140; no mundo às
  47.713 (1,9 s da tela ao mundo, sem clique). Os 11 clientes das outras
  contas ficaram com o mesmo PID. NÃO medido: o ramo `uiCharSelectRole`
  (conta com mais de um personagem e outro selecionado); ele confere o nome
  no índice antes de entrar e, se não bater, cai na imagem.
- Revisão de segurança (07/12/2026) aplicada: o ctx do gate é a própria
  `LoginSequence` (parada e pausa valem na espera), resposta parcial (corte de
  254 caracteres, nome com `|`/`^`) é descartada inteira, nome repetido na
  lista não escolhe, e a releitura antes do `EnterGame` repete fila e PIN.
- Risco aceito: com a leitura ligada, o gate se instala no cliente já na tela
  de personagens (só depois de a imagem reconhecê-la).
- Lacuna anotada, não resolvida: conta parada na tela de personagens com o
  cliente vivo não é queda para o watchdog e não reloga sozinha.

### 07/12/2026 — ciclos de fecha-e-reloga na conta17 (autorizados pelo usuário)

O usuário liberou fechar e reabrir SÓ a conta17 quantas vezes fosse
preciso. Script elevado no scratchpad: confere o título da janela (IgniFay001)
e o processo `client.exe` antes de fechar, reloga pelo `AccountSupervisor` e
compara os PIDs das outras contas antes e depois. 12 ciclos, 12 no mundo,
outras contas intactas em todos.

| modo | ciclos | tela de personagens → mundo |
|---|---|---|
| Lua (`ENTRAR_PELO_LUA`) | 7 | 1,8 a 2,3 s (média ~2,05) |
| só imagem (Lua desligado) | 2 | 2,1 s |
| lê pelo Lua e clica pela imagem | 2 | 2,4 s |

- **Tempo:** quase igual; o servidor domina o trecho. O ganho do Lua é a
  precisão (nome, fila, PIN, sem imagem), não a velocidade.
- **O ramo por imagem continua funcionando** depois da reorganização do
  `_try_enter_world` (2 de 2 com o Lua desligado).
- **Login inteiro, ~14,5 s:** abrir o jogo 5,5; credenciais 2,5 (as duas
  limpezas de campo, HOME + 50 DELETE, custam 1,2); OK até a lista 1,2; lista
  até os personagens 1,4 a 1,9; gate + leitura + entrar 0,5; até o mundo 1,3 a
  1,7. A limpeza dos campos NÃO foi mexida: 1,2 s num login raro (até 13 por
  dia), em código de credencial com histórico de vazamento.
- **Erro de senha "(12)":** apareceu 1 vez, na 1ª tentativa do 1º login do
  dia (conta offline há tempo), e a 2ª passou. Nos 12 ciclos seguintes, 6 com
  relogin IMEDIATO depois de derrubar o cliente e 6 com 70 s de espera:
  nenhum erro. A hipótese de 13/10 ("o servidor ainda segura a sessão")
  não se confirmou com o relogin imediato; a causa segue aberta e o contador
  de 5 continua cobrindo.
- **Não medido:** `uiCharSelectRole` (a conta tem um personagem só).

### 07/12/2026 — a lista de servidores pelo Lua (precisão; pedido do usuário)

"Qualquer ganho é válido, principalmente se for de precisão." A escolha do
servidor era a parte do login mais exposta à imagem: o nome da linha por
template de fonte e a ordem fixa de `Coords.server_rows` (a linha nova "Ruby
Lotus (NEW)" deslocou tudo em 01/12). Agora `login_pelo_lua.escolher_servidor`
lê a lista do jogo, acha a linha pelo nome EXATO e único, exige "Online",
marca com `SetSelect` se preciso e RELÊ `getSelectLine` antes do Ok (que segue
por clique). O FaustoBot faz o mesmo (aceita "contém"; aqui não). O handler do
Ok da tela existe como global, mas não foi usado: depende do `this` do evento.

Medido na conta17, ciclos de fecha-e-reloga:
- lista: 6 linhas, nome e status ("Online") por linha, `getSelectLine` certo;
  `SetSelect(0)` realça a linha 0 também na imagem (o índice é o da tela);
- 2 ciclos com a linha certa já marcada ("já marcado na linha 5") e 2 com a
  Ruby Lotus forçada antes ("marcado na linha 5"): os 4 conectaram na Light in
  the Darkness;
- reserva por imagem com o Lua de servidor desligado: igual a antes;
- reserva com o Lua mexendo e falhando (forçado): a imagem recebeu quadro
  NOVO, viu outra linha e clicou a certa.

O caso que motivou a regra do quadro novo: numa sonda, a linha foi trocada
pelo Lua e o fluxo antigo conferiu o realce no quadro de CHEGADA ("já vinha
selecionado"); o Ok mandou a conta para a fila da Ruby Lotus (nº 76).
A trava pela lista fixa (`server_point`) só vale quando o Lua não achou o nome:
servidor novo na lista real deixa de exigir mudança de código.

### 07/12/2026 — a posição na fila vai ao log

Na fila do servidor o log dizia só "Na fila de login". Agora o `_handle_queue`
lê `laySelectChar.frmGameWatting.lbWaitNumber` pelo Lua
(`login_pelo_lua.posicao_na_fila`) e anota a posição quando ela muda, no
máximo uma vez por `PERIODO_DA_POSICAO_NA_FILA` (60 s, como o FaustoBot). O
laço da fila não muda: continua sem clicar em nada, e leitura que falha só
tira o número da linha. A leitura foi medida na fila da Ruby Lotus (posição
76); o caminho novo no `_handle_queue` ainda não passou por uma fila de
verdade.

### 07/12/2026 — o ramo `uiCharSelectRole` medido (3 personagens)

O usuário criou mais dois personagens na conta17 (Light in the Darkness):
a lista pelo Lua veio `[IgniFay001, SinBlazes, MonkBlazes]`, nenhum bloqueado.
Três logins isolados, cada um num cliente novo:
- natural: selecionado 0, `IgniFay001` no índice 0, entrou sem trocar;
- uma sonda trocou a seleção para o índice 2 antes do bot ler; o bot leu
  "selecionado 2", fez `uiCharSelectRole(0)`, esperou 1 s, releu e entrou no
  IgniFay001 (a janela foi batizada IgniFay001);
- o mesmo com o índice 1: voltou ao 0 e entrou no IgniFay001.
Do OK do servidor ao mundo: 4–6 s, com o 1 s da troca. As outras 11 contas
ficaram com o mesmo PID.

### 07/12/2026 — o personagem sai da POSIÇÃO, não do nome (regra do usuário)

O usuário pôs a conta17 em `Right`, que é o SinBlazes, e o bot entrou no
IgniFay001: a entrada pelo Lua escolhia pelo nick guardado. Na tela por imagem a
posição escolhia a plaquinha. Regra dele: "se coloco a posição é para entrar no
char com aquela posição, independente de como funciona por trás".

Mapa medido (sonda que clica cada plaquinha com as coordenadas do login e lê
`uiCharGetCurrentRoleIndex()`, partindo da seleção 0, 1 e 2): Left 2, Center 0,
Right 1, sempre igual. É o comentário do WBOT. Ficou em
`login_pelo_lua.INDICE_DA_POSICAO`.

A guarda do personagem errado (`aceitar_o_personagem_lido`) estacionaria a conta
na troca, porque o nick salvo era outro. Por isso o login lê o nome do personagem
da posição ANTES de entrar e, se for outro, troca o nick guardado (aviso no log).
É a escolha do usuário lida do jogo, não um clique que caiu no personagem
errado, que era o caso da guarda. A guarda segue para a reserva por imagem e
para a janela adotada. Personagem bloqueado não troca o nick. Plaquinha vazia
cai na imagem, como antes: um erro de login ali poderia disparar com a lista
ainda parcial na tela carregando (revisão de 07/12/2026).

Ao vivo, logins isolados com a posição trocada só no processo do teste:
Left -> MonkBlazes (Monk), Center -> IgniFay001 (Fairy), Right -> SinBlazes
(Assassin), cada um com o aviso da troca do nick e "No mundo como" certo. O
`config.json` terminou com Right e SinBlazes; nas outras contas nada mudou, e os
11 clientes delas ficaram com o mesmo PID.

**O erro "(12)" tem gatilho.** Saiu de novo às 12:54:54 e às 13:11:35, cada
vez no login logo depois de fechar à força um cliente que estava no mundo (o
servidor ainda tem a sessão), e a tentativa seguinte entrou. Às 13:01-13:02
saíram três seguidos, mas ali foram dois logins na mesma conta ao mesmo tempo:
o bot ao vivo (a conta tinha sido ligada) e o teste isolado. Antes de um teste
isolado, confira `enabled=False` e o log da conta parado.

## 13/12/2026 — a queda pela conexão fechada, sem imagem

**Medido.** Com 11 clientes em jogo, `GetExtendedTcpTable` mostrou uma única
conexão ESTABLISHED por `client.exe`, para a porta 9099 do servidor. No login
o cliente passa por 8888 e depois 8885 antes da 9099. Por 13 minutos de
gravação a cada 0,25 s (entrada em cave da BC às 03:04:10 e na HH às 03:13:26)
nenhuma conexão em sessão trocou ou sumiu.

**O corte.** `SetTcpEntry` DELETE_TCB na conexão da conta15, conta parada:

| | cortada | decreto | sinal |
|---|---|---|---|
| antes (03:02) | 03:02:42.127 | 03:02:43.954 (1,8 s) | aviso na tela, cadência de 6 s |
| depois (03:15) | 03:15:02.784 | 03:15:03.671 (0,89 s) | conexão fechada |

**A regra** (`bot/sentinela.py`, `QUEDA_PELA_CONEXAO`): em sessão, o PID que
já foi visto conectado e passa 2 leituras seguidas (a cada 0,5 s, ~1,6 ms
para todas as contas) sem nenhuma linha ESTABLISHED cai. O critério não usa a
porta, e o login fica de fora (`em_sessao`), porque nele a 9099 ainda não
existe. A tabela que não responde (`None`) não derruba ninguém.

**O que ela não vê.** Cabo puxado ou Wi-Fi caído: o Windows deixa a linha
ESTABLISHED até a retransmissão desistir. O aviso na tela continua como
reserva para isso.

**O que ela tirou sem querer, e voltou em 19/12/2026: o print.** Só o aviso na
tela entregava a imagem ao Histórico; a conexão decretava com `None` e chegava
antes dele. De 17 a 19/12, 33 quedas por conexão e só 2 com print. Agora
`foto_para_o_historico` fotografa antes do kill, e a saída por "sozinho" usa a
mesma função. Continuam sem print, por não haver o que fotografar: processo
encerrado, janela sumida e jogo travado.

## 22/12/2026 — janela travada: até 60 s com 1 a 3 contas, 18 s com 4 ou mais

No teste de caos, clientes suspensos por 15 s foram encerrados e relogados na 3ª
sonda, embora fossem voltar sozinhos. Decisão do usuário: *"pode esperar até 60s
quando travam de 1 a 3 contas juntas, se forem mais contas aí pode manter os 20
segundos"*.

- `STRIKES_COM_POUCAS_TRAVADAS` = 10 voltas de 6 s; `STRIKES_PARA_JANELA_TRAVADA`
  = 3 continua valendo a partir da 4ª conta travada.
- "Muitas" fica ligado até nenhuma conta estar travada. Sem isso, encerrar a
  primeira de quatro devolveria os 60 s às outras três.
- Queda de conexão, processo sumido, janela sumida e aviso na tela não mudaram.
