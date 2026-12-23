# Reset de time: a lista fechada e a trava na porta da cave (26/08/2026)

> O **porquê** desta área. A regra resumida está no `CLAUDE.md`; a
> especificação, em `docs/REGRAS.md` (seção "Reset de time"). Leia este arquivo
> **antes** de mexer em qualquer coisa aqui.

---

## O problema que já existia, e ninguém via

Fazendo a Bewitcher Cave duas vezes seguidas sem mudar de time, o boss **não
renasce**: a instância continua com ele morto e a run é perdida. Entrar num time
novo reseta a cave. Isso o `bot/team.py` já resolvia.

O que **não** estava resolvido é o que acontece quando a conta de reset cai.

```python
# routine.py, antes de 26/08/2026
self.team.montar_time()      # <- o retorno era DESCARTADO
```

`montar_time()` devolve `False` quando o time não formou, e ninguém lia. Com o
reseter caído às 03h, o bot seguia entrando na cave a noite inteira: cada
entrada gastava teleporte, travessia e disputa da porta para chegar num boss que
já estava morto. **Run perdida atrás de run perdida, em silêncio.**

O usuário resumiu assim, em 26/08/2026:

> *"quero que se o bot perceber que a conta que seria a reset cair, em vez de
> continuar tentando entrar, fazer a conta de BC parar temporariamente até a
> conta reset voltar, então vai ser uma trava temporaria e não volta até a conta
> reset estar online, então o bot tem que ter essa inteligencia"*

---

## Decisão 1 — o campo de texto livre virou LISTA FECHADA

`BCConfig.reset_nick` continua sendo um **nick**, gravado igual. O que mudou é
como ele é escolhido: um `<select>` na web, montado a
partir de `BotConfig.reset_accounts()` — as contas **ativas** marcadas com
`accept_team_invites`.

### Por que continua sendo o nick, e não um índice ou o login

Porque o nick **não é rótulo, é o valor operacional**. Ele é digitado na Block
list para o convite existir (`garantir_reseter_registrado`) e é ele que casa com
`ctx.char_name` do outro lado (`InviteAcceptor._modo_estrito`). Guardar
login/índice obrigaria a resolver nick a cada uso, e quebraria enquanto a conta
ainda não logou. Zero campo novo, zero migração de schema, zero mexida em
`_settings_from_dict`.

### Por que fechar a lista — o arranjo de duas máquinas MORREU de propósito

O `_modo_estrito` foi escrito assumindo que o reseter podia estar em **outro
PC**, e o campo de texto livre existia para isso. Isso acabou, e por ordem
explícita do usuário:

> *"a ideia é o reseter sempre estar cadastrado dentro do bot, e nao em outro
> computador (…) tem que ser obrigatoriamente dentro do sistema, pois assim
> garantimos que tudo vai funcionar perfeitamente"*

E é operacionalmente necessário: **um reseter fora deste processo é invisível
daqui.** Sem observá-lo não há batida, sem batida não há trava, e sem trava o bot
volta a entrar sem reset sem ter como saber. A trava inteira depende da lista
fechada.

### A conta marcada que nunca logou aparece DESABILITADA

O nick é lido da memória no primeiro login, então uma conta recém-cadastrada não
tem nick. Deixar selecioná-la gravaria `reset_nick = ""` — que no código
significa exatamente **"não usar reset de time"**. Seria um jeito silencioso de
*desligar* a função achando que ligou. Ela aparece na lista, cinza, dizendo
"ainda não logou, sem nick".

### O que está gravado e não é candidato continua VISÍVEL

Terceira opção da lista, no fim, com "⚠ não é conta de reset deste bot", e
continua **selecionada**. Sumir com ela seria o bot apagando a configuração de
alguém sem avisar; mostrando, o usuário vê o que está errado e troca num clique.

---

## Decisão 2 — a migração LIGA a flag sozinha (e sabe quando não deve)

O campo era texto livre, então existe `config.json` em disco com o nick digitado
à mão e a flag `accept_team_invites` **desmarcada**. Sem migração, todos eles
viravam reset órfão na primeira abertura.

`BotConfig._migrar_reset_de_time` roda no fim do `from_dict`, com todas as contas
já construídas — é a **única** migração que olha uma conta a partir de outra.

**Liga a flag não inventa intenção.** Quem escreveu aquele nick já declarou que
aquela conta é o reseter; a flag é a mesma declaração dita de outro jeito.

**Mexer numa conta que farma inventaria.** Se o nick aponta para uma conta com
`bc_farm` ou modo APP ligado, ligar a flag seria o bot decidindo que ela deve
parar de farmar — e essa decisão não é dele. Nesse caso a migração não toca em
nada, e o caso cai no veto por conta, com a mensagem exata.

Princípio que ficou: **migração automática só onde ela reafirma o que o usuário
já disse.** No instante em que precisaria escolher por ele, ela para e avisa.

---

## Decisão 3 — a BATIDA prova a capacidade, não a descreve

A pergunta parece ser *"a conta de reset está logada e saudável?"*. Responder
isso com uma checagem — processo vivo, hwnd válido, memória legível — tem **falso
positivo por construção**:

```python
# supervisor.py, _operate
if self.account.settings.app.enabled:
    self._rodar_modo_app()
    continue                      # <- nunca chega no aceitador
if ctx.settings.accept_team_invites:
    aceitador.check_and_accept()
```

Uma conta em **modo APP** passa em todas aquelas provas e **nunca aceita convite
nenhum**. Login, relogin e farm da cave têm o mesmo problema, por caminhos
diferentes: são quatro regras a escrever, e cada uma é uma chance de esquecer a
quinta.

Então a batida não descreve a capacidade — ela **é consequência de exercê-la**:

```python
def check_and_accept(self) -> bool:
    bater(self._meu_nick)          # PRIMEIRA linha, antes até do cooldown
```

Se a linha não executou, a conta não tem como clicar no Ok, e a batida não sai.
Modo APP, login, relogin, farm e conta parada caem fora **sozinhos, sem uma regra
escrita para cada um**.

**Antes do cooldown**, e isso importa: o cooldown é sobre *clicar* (não vale
capturar a tela cinco vezes por segundo), não sobre *estar disponível*. Batendo
depois dele, a disponibilidade herdaria a cadência do clique sem motivo.

Isto só funciona porque todas as contas rodam **no mesmo processo** — a mesma
base do registro de convites (`_CONVITES`) que já estava ali.

### `SILENCIO_MAXIMO = 5.0` — número DERIVADO, não medido

O laço da conta de reset gira a `tick(0.5)`, então ela bate ~2×/s e 5 s são
**dez voltas dela**. Folga suficiente para uma volta lenta não virar queda falsa,
e ainda assim a queda aparece para quem farma em ~5 s. Se este número mudar,
mude junto com o `tick(0.5)` do `_operate` — eles são o mesmo número visto de
dois lados.

### Nunca ter batido conta como OFFLINE

Ela bate duas vezes por segundo desde que sobe, então "nenhuma batida" não é
dúvida: é que ela ainda não chegou lá. Tratar isso como "provavelmente está ok"
devolveria exatamente a run perdida que a trava existe para evitar.

---

## Decisão 4 — o portão fica num lugar só POR CAVE: antes do `montar_time()`

`BossRushRoutine._do_entrar`, imediatamente antes do convite. A HH ganhou o
portão dela em 08/09/2026, no `_garantir_o_time` — mesmo princípio, outro
ponto; ver a **Decisão 10**.

### Por que não travar no meio da run

O reseter só importa **no instante da entrada** — é a única coisa que ele faz.
Travar no meio do covil perderia a run atual por causa de um problema que só
afeta a **próxima**. A run em curso termina inteira — boss, venda, viagem de
volta — e o personagem estaciona no ponto de entrada que ele já conquistou, então
voltar a tentar custa zero.

Foi decisão explícita do usuário (Q5, 26/08/2026): *"só trava imediatamente antes
de montar_time()"*.

### Por que `ctx.tick` e nunca `time.sleep`

Duas razões, e a primeira é a que morde:

1. **É o `tick` que roda o watchdog desta conta** (`context.py`, seção "PORQUE O
   WATCHDOG ESTÁ AQUI"). Uma conta de BC também cai. Parada por horas num
   `time.sleep`, ela ficaria **cega para a própria queda** — que é literalmente o
   defeito que o `test_saude_em_todo_ecossistema.py` existe para impedir.
2. As três saídas vêm de graça, já implementadas: Parar (`stop_event`),
   desmarcar o BC farm (`raise_if_stopped` levanta `FarmDesligado`) e ligar o
   modo APP (`should_continue`).

### Sem interruptor novo

`reset_nick` preenchido já é a declaração de que sem reset a run não presta. É a
mesma regra que o próprio campo já documentava: *"Vazio = não usa reset de time.
Não há liga/desliga separado: o campo em branco já diz tudo, e um interruptor a
mais seria só uma forma de errar."*

---

## Decisão 5 — "caiu" e "não existe mais" são estados DIFERENTES

Esta é a parte que impede a trava de virar uma conta parada a noite inteira.

| estado | como se reconhece | desfecho |
|---|---|---|
| **caiu** | a batida envelheceu, mas `problema_do_reset` diz `None` | espera; o relogin é o comportamento padrão, ela volta sozinha |
| **não existe mais** | `problema_do_reset` responde algo | **desliga o `bc_farm` desta conta, salva e avisa** |

"Não existe mais" cobre: reseter removido, desativado, desmarcado, posto para
farmar, posto em modo APP — **ou aposentado por senha errada** (ver
`login-e-relogin.md`).

A condição é reavaliada **a cada volta do laço**, não só na entrada: a
configuração muda com o bot rodando. Sem reavaliar, o bot esperaria para sempre
por alguém que ele mesmo aposentou.

O desfecho não é padrão novo: é exatamente o que a venda sem tecla de retorno já
faz (`vendor.py`) — desliga o `bc_farm` daquela conta, salva, e o checkbox
desmarcando nas duas interfaces **é** o aviso.

---

## Decisão 6 — o veto é POR CONTA, não tudo-ou-nada

`BotConfig.validate()` é tudo-ou-nada: devolve a lista de problemas e o
`BotManager.start()` **não sobe supervisor nenhum**. Para o reset de time isso é
desproporcional — uma conta apontando para um reseter que não existe não é motivo
para as outras quatro ficarem fora do ar.

Por isso `problema_do_reset` **não** está no `validate()`. O desfecho é: a conta
loga, fica **online**, com relogin ativo, e só o **BC dela** não roda.

**A tecla da lista de amigos veio junto.** Ela reprovava a execução inteira
(`AccountSettings.validate()`); agora veta só o BC daquela conta. Mudança de
**alcance**, não de rigor — continua obrigatória.

---

## Decisão 7 — tirar um reseter do ar é IMPEDIDO, não avisado

Deletar, desativar, ou **desmarcar "aceitar convites de time"** — as três portas
levam ao mesmo estrago, e as três são bloqueadas com aviso grande, nas duas
interfaces.

> *"se aquela conta for reseter de outra, se o usuario tentar deletar ou
> desativar, voce vai dar um aviso bem grande para ele e vai impedir, pois assim
> ele troca primeiro o reset e depois deleta a conta ou desativa"*

**Por que impedir e não só avisar:** o sintoma ("o boss parou de nascer") aparece
horas depois e não aponta para cá em nada. E **por que aqui e não na validação:**
neste instante o usuário está com a tela na mão e o contexto na cabeça — desfazer
é um clique. Descoberto três horas depois, no meio de uma run, o mesmo problema
custa reabrir tudo e reconstruir o raciocínio.

Na web o bloqueio é **no backend** (`web_app.bloqueio_de_reseter`), não só na
tela: é por onde toda remoção passa, e um erro no frontend não pode furá-lo. O
aviso é modal, nunca toast — o toast some em 2,6 s.

**Só contas ATIVAS contam como dependentes** (`accounts_reset_by`). Uma conta
desativada não roda, então ela não fica órfã de nada hoje; barrar a exclusão por
causa dela criaria trabalho por um problema que não existe. Se for reativada
depois, `problema_do_reset` a pega com a mensagem certa.

---

## Decisão 8 — o campo POR CAVE virou UM, no escopo do personagem

### O pedido

> *"Hoje a configuração da 'Conta Reset' está sendo definida separadamente em
> cada aba de Cave (BC, HH). Isso é um erro de design. A conta reset é 1 única
> por conta logada."*

### O histórico dá razão a ele

Enquanto existiram `bc.reset_nick` e `hh.reset_nick`, havia **três estados
impossíveis** — e o bot pagou por dois deles:

| estado | o que aconteceu |
|---|---|
| preencher um e esquecer o outro | **Medido em 03/09/2026.** O usuário configurou o campo da HH; o do BC ficou vazio. `TeamService.montar_time` lia o do BC, devolvia `False` na primeira linha, a HH rodava sem time, os bosses não renasciam e a rotina caía em `RECUPERAR` — em laço, para sempre. |
| preencher os dois com nicks diferentes | Não existe resposta certa. Duas caves, dois reseters, e o aceitador de convites reconhecendo só um. |
| código compartilhado sem saber qual ler | `problema_do_reset`, `accounts_reset_by` e o modo estrito do aceitador liam o do BC. O aceitador teve que passar a olhar **os dois** para não perder o reseter da HH — remendo que só existia por causa do desenho. |

Um campo só não tem nenhuma dessas perguntas. E o remendo do aceitador saiu.

### A hierarquia nova

```
account.settings.reset_nick          ← ENTRA (escopo do personagem)
account.settings.bc.reset_nick       ← SAI
account.settings.hh.reset_nick       ← SAI
account.settings.hh.modo_do_reset    ← FICA na HH
```

**O modo continua na HH** porque "solo ou fada" é decisão *daquela cave* — a BC
não tem modo nenhum. Já **quem** reseta é a mesma conta para as duas, e no modo
fada é ela que entra junto e cura.

### A migração — o ponto de maior risco

Quem já tinha o reseter configurado não pode abrir o bot e encontrar o campo em
branco. A regra:

1. `reset_nick` no nível da conta, se existir;
2. senão `bc.reset_nick`;
3. senão `hh.reset_nick`;
4. senão `team_reset.reset_nick` (v1/v2), e só se nada mais recente preencheu.

**O BC ganha quando as duas estão preenchidas** com nicks diferentes: era dele
que o bot de fato lia para vetar o farm e travar a entrada, então é o valor que
já estava em uso.

**E a migração LÊ DO BRUTO, antes do `_filtra`.** Isso não é detalhe: os blocos
`bc` e `hh` passam por `_filtra`, que descarta toda chave que não é campo da
dataclass. Com `reset_nick` fora de `BCConfig`/`HHConfig`, ler pelo objeto
jogaria o valor antigo fora **em silêncio** — nenhum erro, nenhum aviso, e o
usuário veria a conta de reset vazia. Travado por
`test_conta_de_reset_unica` (removido em 06/10/2026).

---

## Decisão 9 — o seletor mora na aba PERSONAGEM

* **Na web** — sexta célula da grade da aba Personagem, ao lado de "Grupo". Duas
  linhas cheias de três campos, sem crescer a altura da aba e sem scroll novo.
  A aba BC perdeu o grupo "Reset do Time" e a "Rota na Cave" passou a ocupar a
  linha inteira.

**Continua LISTA FECHADA**. O reseter precisa ser uma conta cadastrada
neste bot — é isso que permite ao bot perceber que ela caiu e segurar a entrada.
Nick de outra máquina é invisível daqui.

**A ponte também mudou:** `web_app.py` expõe e grava `reset_nick` no nível da
conta, ao lado de `accept_team_invites`. Removê-lo dos blocos de cave sem
adicionar aqui foi um erro que os testes pegaram — o editor mostraria a lista
sempre em "Nenhuma".

---

## Decisão 10 — o portão SUBIU para `bot/` e serve as duas caves

### O pedido

> *"O ecossistema HH precisa da mesma trava já existente no BC. Antes de rodar
> a cave, o HH deve checar se a Conta Reset global configurada está
> online/conectada. Se estiver offline, o bot HH DEVE pausar a rota, entrar em
> modo de espera e aguardar a reconexão."*

O pedido dizia *"clonando a lógica validada do BC"*. Ela foi **promovida** para
`bot/espera_do_reseter.py`, que é mais forte e é o que o `CLAUDE.md` exige
("REUSO PRIMÁRIO. Duplicação é inaceitável").

**E aqui não é preciosismo.** A parte difícil da trava não é esperar — é
distinguir:

| estado | desfecho | por quê |
|---|---|---|
| **o reseter caiu** | espera, ele volta | relogin é o comportamento padrão de toda conta, então a espera tem fim |
| **o reseter não existe mais** | desliga o farm da cave, salva, avisa | removido, desativado, desmarcado, posto para farmar ou aposentado por senha errada NÃO volta — esperar seria uma conta parada a noite inteira |

Uma cópia que errasse essa distinção perderia runs ou travaria para sempre, e o
sintoma apareceria horas depois sem apontar para a causa. É por isso que a
condição é reavaliada **a cada volta**, e não só na entrada: `problema_do_reset`
lê a configuração VIVA.

### O que NÃO subiu, e por quê

**Onde cada cave trava.** Cada uma tem um ponto de não-retorno diferente:

* **BC** — no `_do_entrar`, depois de conquistar a coordenada de entrada e antes
  do convite. A run em curso termina inteira e o personagem estaciona no ponto
  que já conquistou.
* **HH** — no `_garantir_o_time`, depois do `estado_do_time` e antes do convite.
  Quem já está em time não precisa de convite, então não faz sentido esperar por
  quem convidar. E travar mais cedo (no `SITUAR`, no `ATE_A_PORTA`) pararia a
  conta por um problema que só afeta a entrada, jogando fora a travessia já
  feita.

Ver `docs/INVARIANTES.md`, "Decisão de cave NÃO mora em código compartilhado".

### O interruptor certo é desligado

O BC fazia `ctx.account.bc_farm = False` direto. Compartilhado, isso viraria
"desliga o BC mesmo quando é a HH que está travada". Entrou
`BotContext.desligar_o_farm_desta_cave()`, **espelho de
`_a_cave_continua_ligada`** e ao lado dela de propósito: são a mesma tabela
de-cave-para-interruptor lida nos dois sentidos, e duas cópias divergiriam em
silêncio.

Sem saber qual cave é, desliga **as duas** — direção segura: quem chega ali já
concluiu que o farm não pode continuar.

### A espera não congela nada

* cada conta roda **na thread dela** (`AccountSupervisor`), então nenhuma espera
  aqui toca a thread da interface — nem a webview;
* é `ctx.tick`, **nunca** `time.sleep`: é o `tick` que mantém o watchdog desta
  conta vivo enquanto ela está parada (uma conta de cave também cai, e parada
  por horas num `sleep` ela ficaria cega para a própria queda);
* é ele que dá as três saídas de graça — Parar, desmarcar o farm da cave
  (`FarmDesligado`) e ligar o modo APP.

### Os números da espera

| constante | valor | natureza |
|---|---|---|
| `PASSO_DA_ESPERA_DO_RESETER` | 1,0 s | **derivado**: quem responde é uma leitura de dicionário em memória, e a trava dura minutos (um relogin inteiro), não milissegundos |
| `INTERVALO_DO_AVISO_DO_RESETER` | 300 s | **cosmético**: uma linha escrita quarenta minutos atrás não avisa ninguém |

A prova de que o reseter está no ar é o **batimento** (`mural.reseter_online`,
`SILENCIO_MAXIMO = 5 s`), e não uma checagem de processo/janela/memória — uma
conta em modo APP passa em todas essas provas e nunca aceita convite nenhum. Ver
o cabeçalho de `bot/mural.py`.

---

## O que NÃO foi feito, e por quê

- **Badge/estado visual próprio para "travado" nas interfaces.** A mensagem de
  status já diz tudo, e um estado visual novo é trabalho em *duas* interfaces por
  informação que a mensagem já dá. Se a trava se mostrar frequente, aí sim vale —
  com o dado de frequência na mão.
- **Contador de tempo travado nas estatísticas.** O cronômetro da run só começa
  **depois** do portão (no fim do preparo de entrada), então o tempo parado já
  fica fora das médias de graça. O que existe é uma linha de log ao liberar
  (*"Parado 14 min esperando 'X'"*) — sem ela, a queda de produtividade
  apareceria no fim do dia sem explicação.
- **Encurtar o backoff de relogin para quem é reseter.** Ver
  `login-e-relogin.md`: o defeito real do backoff era outro, e foi consertado.
  Mexer no valor exigiria medição que ninguém tem.


## O convite que ficava aberto sem ninguém aceitar (25/09/2026)

> *"o aceitar do personagem reset nem sempre funciona, principalmente depois que
> as contas caem, na primeira vez que envia o team para ele, fica aberto o
> convite na janela do personagem reset, mas fica sem aceitar... sempre que o
> personagem que estiver fazendo cave, seja BC ou HH, tem que aceitar 100% das
> vezes, não ter uma única falha."*

### O caso, medido

Em 361 convites (23–25/09), **2** terminaram sem prova de time na memória. Um
deles, por inteiro:

```
23:51:07.204 [conta01]    Convidando 'Igni001' (tentativa 1)
23:51:07.745 [conta13] Tentando aceitar -- clique 1
23:51:08.323 [conta01]    Block list: 'Igni001' difere do registrado '(nenhum)';
                         forçando re-registro
23:51:08.323 [conta01]    Limpando a Block list
23:51:09.223 [conta01]    Registrando 'Igni001' na Block list
23:51:11.937 [conta13] Tentando aceitar -- clique 5, o ÚLTIMO
23:51:11.423 [conta01]    Abrindo o menu de contexto de 'Igni001'
```

O anúncio interno sai **antes** do clique em "Team up", de propósito: sem ele a
conta de reset trataria a caixa como convite de estranho. Mas o aceitador usava
o anúncio como "a caixa está na tela agora" e começava a gastar o orçamento de
`MAX_CLIQUES_DE_ACEITE = 5`.

**Depois de uma queda a Block list está vazia.** Reconstruí-la leva ~4 s, e a
caixa só aparece depois disso — com os cinco cliques já gastos no vazio e o
anúncio consumido. A caixa fica aberta e ninguém mais clica nela. É por isso que
o defeito aparecia *"principalmente depois que as contas caem"*.

### Por que ninguém percebia

O aceitador anunciava o aceite logo após clicar, sem prova. Quem convidou lia
esse aviso e seguia para a cave: **255 dos 361 convites** foram aceitos por
essa via, e o log dizia *"aceitou o convite em 0.0s"* — zero segundo, antes de a
caixa poder existir. Nenhum `'X' não entrou no time` foi registrado em todo o
período: o bot nunca soube que tinha falhado.

### As três correções

**1. O teto de cliques deixou de encerrar o convite da conta de reset.** Ele
existia porque a parada dependia de `memory.team_size()`, que nunca respondeu
neste cliente. Hoje quem encerra é `tamanho_do_time()` — o ponteiro rebaseado
(`ADDR_TEAM`, o +0x60) —, que respondeu em **356 dos 361** convites. Quem limita
agora é a validade do anúncio (`CONVITE_VALIDO_SEGUNDOS`, 60 s): enquanto ele
valer, a conta de reset continua tentando, e para no instante em que o time
forma. Clique perdido numa conta parada num canto não custa nada.

O teto **fica** onde ainda é a única regra: memória muda, e o modo APP (lá o Ok
é clique esquerdo, o mesmo que faz o personagem andar).

**2. Quem convida confirma pela memória.** `TeamService.team_size()` passou a
ler `tamanho_do_time()` primeiro, com a antiga como reserva. Medido lado a lado:

| lado | leitura | confirmações |
|---|---|---|
| quem aceita | `tamanho_do_time()` | 356 / 361 — **98,6%** |
| quem convida | `team_size()` | 106 / 361 — **29%** |

O aviso interno virou **reserva**: `montar_time` só olha para ele quando a
própria memória não responde. Ele continua saindo sempre do lado de quem aceita,
e isso é deliberado — a memória que decide é a de quem convidou, e o aceitador
não tem como saber se ela responde na outra máquina.

**3. O BC passou a honrar a resposta.** A HH já falhava para `RECUPERAR` quando
`montar_time` devolvia `False`; o BC **descartava o retorno** e entrava na cave
de qualquer jeito. Sem time novo a instância não é nova e o boss não renasce: a
run inteira acontece num covil já limpo. Agora ele não entra e refaz o convite
na volta seguinte, com o personagem parado na porta — onde ele já está.

Travado por `test_reset_de_time` (removido em 06/10/2026).

**27/09/2026 — a decisão só passou a valer agora.** Honrar a resposta não
adiantava enquanto a resposta mentia: depois das duas tentativas de convite,
`montar_time` registrava "Sigo para a entrada da cave" e devolvia **`True`** —
um resto de `fb776800` (03/09), anterior a esta decisão. O único `False` era o
do nick vazio. Custo medido em 25/09: a conta01 seguiu para a porta da HH sem
time e ficou **60 min** lá (9.935 tentativas), até o teto de 1 h. O teste que
travava a decisão conferia pela AST que as rotinas **perguntam**, não o que a
função **responde** — por isso passou verde. Agora a saída sem time devolve
`False` e fecha as janelas do convite antes (a Block list aberta engole o
clique no NPC seguinte); o teste novo é de comportamento: convite enviado,
ninguém aceita, a resposta é `False`.

## A recusa do time no BC conta como falha (29/09/2026, MÉDIO 3 da revisão)

Quando `montar_time` responde `False`, o BC não entra (a decisão de 25/09
continua valendo). Mas ele fazia um `return` que nem andava
`consecutive_failures`. Uma causa persistente, como o reseter com "aceitar
convites" desmarcado ou parado no personagem errado, fazia a conta girar na
porta para sempre, só com WARNING, e a conta continuava verde na tela. Agora a
recusa passa pelo `_falhar`: entra em RECUPERAR e na escalada que o BC já tem,
com um evento `falhas-em-sequencia` no diário a cada 4 seguidas. É o mesmo teto,
sem número novo.

**O que NÃO mudou:** a conta continua tentando. Desligar o BC ou pintar ERRO na
tela depois de N recusas seria número novo (precisa medir) e depende da tela
mostrar a conta parada (MÉDIO 5, pendente com o redesenho da web).

## 13/10/2026 — a vigia de convite olha só a região da caixa (A17 passo 2, E6)

A conta de reset procurava a caixa de convite na tela inteira a cada 0,5 s,
mesmo sem convite nenhum — só para reconhecer convite de estranho (11 ms e
~14 MB por passada). A linha `CASOU ... desvio` (E6, 30/09) juntou 87
casamentos em 12-13/10, todos a 1024x768: desvio de −21 a −6 em x (o texto
anda com o tamanho do nick) e −4 em y.

`aceitador_de_convite.BUSCAR_O_CONVITE_NA_REGIAO`: sem convite anunciado, a
busca é numa região em volta do esperado (margem 60 × 20): 0,25 ms. Teste
sintético (texto colado no quadro): acha até −55 em x; −80 só na volta pela
tela inteira, que acontece a cada `VOLTAS_ATE_A_TELA_INTEIRA` (10, ~5 s). COM
convite anunciado a busca segue na tela inteira — ali a imagem que não acha
a caixa faz o aceitador esperar sem clicar, e errar a região travaria o reset.

## 18/10/2026 — a caixa do nick em fonte sem suavização (PC do amigo)

No PC do amigo (janela 1280x689, Block list vazia) o registro do reseter
**nunca** deu certo: a caixa "Please input the name you want to block" abria,
o `find_texto` não a via, o bot não digitava, e a tentativa seguinte apertava
a tecla de amigos — uma letra, que caía no campo da caixa ("f", "ff", "fff"
no vídeo) e travava a conta.

**Medido no quadro dele** (`_guardar_a_caixa_nao_vista`, que grava os quadros
de antes/depois do Block em `logs/avisos`): o vídeo de celular sugeria fundo
claro vazando pela translucidez, e estava errado. O texto dele vem **branco e
de traço grosso** (fonte sem suavização: 454 px de texto na máscara contra 275
do modelo de fábrica, que é texto suavizado e cinza). Modelo de fábrica: 0,667
com a caixa, limiar 0,80.

| conserto | com caixa | sem caixa |
|---|---|---|
| modelo de fábrica | 0,667 | 0,236 |
| máscara dilatada 3 px | 0,803 | 0,501 — **reprovado** |
| 2º modelo recortado do quadro dele | **1,000** | 0,348 |

Ficou o 2º modelo (`team.MODELOS_A_MAIS`,
`state_block_input_sem_suavizar.png`), recortado no mesmo ponto do de fábrica
— os deslocamentos de campo/Ok/Cancel conferem no quadro dele. E o
`_abrir_lista`, sem lista e com a caixa na tela, clica em Cancel e pergunta
até a lista voltar, em vez de apertar a tecla.

## 18/10/2026 — o convite com nick comprido quebra a linha (ao vivo)

O conta01 (personagem conta11) convidava em laço e a Igni001 não
aceitava, sem uma linha no log dela. Captura da janela dela: a caixa ESTAVA
na tela (com loja e bolsa abertas atrás). Com "[conta11]" o "team,"
quebra para a 2ª linha, e o modelo `state_team_invite_texto.png` ("invite you
to join the team,", recortado de convite com nick curto) dava **0,780** contra
0,80. Com quadro de verdade e sem caixa, o aceitador espera calado (o portão de
13/10 contra os 249 cliques no chão).

Não é o fundo: o Ok caiu em `confirm_ok` (437,335) com as janelas abertas, e a
caixa tem y constante nos 110 casamentos do histórico — só o TEXTO anda, com o
tamanho do nick.

| modelo | nick comprido | nick curto | sem convite (22 quadros) |
|---|---|---|---|
| texto inteiro (fábrica) | 0,780 | 1,000 | — |
| "invite you to join" (96 px) | 0,999 | 1,000 | 0,52 — quebra com nick ainda maior |
| **"invite" + "team", na área do texto** | **0,999 / 0,999** | **1,000 / 1,000** | **0,616 / 0,696** |

A quebra de linha é entre palavras, nunca no meio: as duas palavras aparecem
inteiras com qualquer nick. Achadas as duas na área fixa do texto, o clique vai
para o Ok da CAIXA, não para um deslocamento do texto. O modelo
de texto inteiro continua primeiro — o caso que já funcionava não muda.

## 19/10/2026 — o Ok da caixa de convite NÃO é o `confirm_ok`

No PC do amigo a captura da conta de reset veio vazia em duas sessões, e ela
clicou às cegas no `confirm_ok` (437, 335): 48 cliques, nenhum time. O
`confirm_ok` é o Ok das caixas de UM botão; a de convite tem Ok e Cancel, e o
Ok fica à esquerda. Nos logs daqui e de lá, os 122 aceites pela imagem
clicaram em `confirm_ok` + (−32 a −6, −4 a −9) e todos formaram time —
(−21, −4) em 100 deles. Esse é o `OK_DO_CONVITE_A_PARTIR_DO_CONFIRM_OK`, usado
no clique sem imagem, no reconhecimento pelas palavras (que caía exatamente no
`confirm_ok`) e no centro da região de busca.

Medido no mesmo log: com imagem, a conta de reset aceitou em 1024x768,
1280x600 e 1280x720 (7 de 7); a fonte não teve papel no team de 19/10.

## 01/11/2026: a lista de amigos pergunta, em vez de dormir 0,6 s (PC do Bob)

"Não localizei a aba Block" falhou 344 vezes para 290 times no PC do Bob (conta01: 1
para 211), sempre no primeiro convite logo depois de sair da cave, e a volta seguinte
dava certo. O print `lista-de-amigos-nao-vista` mostra a tela ainda no mapa antigo com
a memória já no novo: o PC lento não terminou de desenhar. O bot dormia 0,6 s fixos e
olhava uma vez; a retentativa com a mesma tecla podia fechar a lista que chegava
atrasada. Custo baixo (~5 s por falha, 458 s em 72 h) e nenhuma run perdida, mas ~137
idas a RECUPERAR à toa. Agora `_abrir_lista` pergunta até `TETO_DA_LISTA_ABRIR` (3 s) e
`TETO_DA_ABA_BLOCK` (1,5 s). A barraca do reseter (`klmjm` com My Stall aberta) NÃO é
causa: 290 times formados, e "não entrou no time" só 1 vez. Conferir no próximo log do
Bob: "Não localizei a aba Block" perto de zero.

Os prints em `logs/avisos/` passam a ter teto: `core/limpeza_de_avisos.py` guarda os 5
mais novos por conta e motivo ao abrir o bot (600 arquivos e 363 MB no PC do usuário).

## 01/11/2026: sem a marca "aceitar convites"; reseter é quem foi escolhido

Usuário: "a conta conta01 selecionou a conta conta13 para ser a conta reset; quando
startar o bot, ele vai ser a conta reset e vai aceitar os convites como é hoje... posso
trocar à vontade a conta reset sem precisar ficar ativando nas contas uma flag." Saiu
`accept_team_invites` da tela, da ponte, do `config.py` e do `data/config.json`. A
conta aceita convites se alguma conta ATIVA a escolheu em `reset_nick`
(`BotConfig.e_conta_de_reset`, sobre `accounts_reset_by`), conferido a cada volta do
supervisor. O seletor oferece as contas ativas sem cave ligada e sem modo APP. Saem
também `_migrar_reset_de_time` e o bloqueio de desmarcar a flag. Efeito colateral
aceito: conta marcada que ninguém ativo aponta deixa de aceitar convites (reseter que
atende um bot de OUTRA máquina não existe mais; `problema_do_reset` já exigia o reseter
neste bot). As seções antigas acima descrevem a marca como era.

## 02/11/2026: regressão do `cc9eb6b`, 3 s a mais em toda run com a conta já na lista

Usuário: "o problema realmente está sendo quando já tem adicionado na lista." Medido ao
vivo: do convite à leitura da primeira linha, 0,63 s com a lista vazia e 3,22 s com a conta
já nela (3,21-3,24 s em 3 runs). A lista reabre na última aba usada; da 2ª vez vem em "Block
List" (quadro `183132_521`), e `_abrir_lista` esperava só o título "Friend List" até o teto
de 3 s. Antes do `cc9eb6b` eram 0,6 s cegos. Agora aceita as duas janelas.

Correção do usuário, no mesmo dia: "o jogo salva o último estado; se eu trocar manualmente,
ele pode abrir em outra aba da janela de amizade." As abas são três. Em Foe nada era
reconhecido (defeito anterior ao `cc9eb6b`), e o bot falhava sem clicar em aba nenhuma. Novo
modelo `state_foe_list.png`, recortado ao vivo na conta01 (1024x768): 1,00 no quadro da aba Foe,
0,58 no da Block, limiar 0,80. Modelo sem variante "sem suavizar": em PC com outra fonte, como
o do Bob, pode não casar; aí fica como antes (falha e tenta de novo). A conferir ao vivo.

## 02/11/2026: a conta certa era apagada e adicionada de novo a cada run

Usuário: "ao tentar mandar team para a conta reset, ele está deletando primeiro e depois
mandando, sendo que a conta está certa." Reproduzido ao vivo nas duas contas, com filmagem:
`conta01` "NÃO é 'Igni001'" (0,65) e `conta06` "Ainda não conheço o recorte de 'Igni002'",
ambas a 0,2 s do convite. Duas causas, que se somam: (1) ao abrir, a linha vem destacada em azul
por um instante e a comparação usava UMA leitura; a espera de 3 s da regressão do `cc9eb6b`
escondia isso, e o `0e77116`, que a tirou, expôs; (2) o recorte era gravado logo depois de
digitar, sem conferir a linha: `block_igni002.png` saiu com "...attacked or move." e 0 pixels do
nick, e `block_igni001.png` com o nick pela metade. **Correção:** a primeira versão desta nota
culpava a caixa do nick sumindo; a filmagem das 23:51 mostrou que aquele texto é o tooltip da
Healing Potion. A janela de venda da HH tinha ficado aberta (`86095aa`, slot inicial vazio não clica
em Sell), o Ok da caixa cai sobre o slot da poção, e o tooltip cobre a linha por 2,0 s (46,56 a
48,56). Com o teto de 1,5 s o recorte não era gravado e a conta apagaria a cada run. O conserto é
fechar a janela: `Vendedor._fechar_a_venda`; ver `venda.md`. Recorte ruim força novo registro,
que grava outro recorte ruim: o círculo se mantém sozinho. Agora `_primeira_entrada_e` pergunta
até `TETO_DA_LINHA_ASSENTAR` (1,5 s) e sai ao conferir, e o recorte só é gravado com a caixa
fechada e a linha igual em 2 leituras seguidas. Medido nos quadros, limiar 0,97 mantido: linha
sem destaque 0,98-1,00; contra a outra conta no máximo 0,79. O `BRILHO_MINIMO_DO_TEXTO` não mudou.
O recorte ruim que já existe se corrige sozinho no primeiro registro novo. A conferir: "já está na
Block list; nada a remover" a partir da 2ª run.

**Segunda correção (03/11/2026):** com a janela de venda fechada, o aviso "não assentou" continuou. A
filmagem das 00:09 mostrou a linha estável por 1,4 s com 62 px, então a condição batia e a espera não
confirmava: `(anterior == mascara).all()` devolve `numpy.bool_`, e `espera.ate` testa `is True`. Desde
o `1ca710b` nenhum recorte tinha sido gravado. É o único chamador de `espera.ate` com esse retorno.

## 12/11/2026 — o texto do convite não posiciona o botão Ok

No teste da HH, `conta02` (personagem `xAther`, PID 37884) convidou `Igni001`.
O aceitador encontrou `state_team_invite_texto` em `(510, 199)`, 19 px à esquerda
do centro esperado `(529, 199)`, e somou ao texto o deslocamento `(-113, 132)`,
clicando em `(397, 331)`. O Ok medido fica em `confirm_ok + (-21, -4)`, isto é,
`(416, 331)` nesta resolução. O tamanho do nick move o texto, mas não o botão;
por isso a âncora de texto deslocava o clique para fora do Ok. O log registrou
42 tentativas sem formar o time, e o usuário precisou aceitar manualmente.

Correção: no caminho de convite anunciado, a conta de reset usa
`_ok_esperado()`. Se há captura útil, o texto confirma a caixa, mas não desloca
o clique; sem captura disponível, o anúncio ainda permite usar o ponto medido.
Nos caminhos sem remetente anunciado, o template continua calculando os pontos
de Ok e Cancel; no modo estrito, o convite é recusado pelo Cancel. Após reabrir
o BlazesBot, o log registrou `Ok medido (416, 331)` e o time formado sem
intervenção manual.

## 26/11/2026 — aceite pela memória (`c2s_team_agree_invite`), só sem caixa na tela

**Problema.** Conta com o convite configurado para chegar MINIMIZADO no "!"
(conta15): a caixa nunca abria sozinha, e o aceitador do APP (que só clica
com prova de caixa) esperou de 15:36 a 15:44 dizendo "sem prova de caixa".

**Caminhos tentados.**
1. Lua da tela: o "!" ABRE por `frmHelpPromptEx_TemplateBtnMinRemind_OnLClick`
   (medido), mas o Ok da caixa não aceita por Lua: o handler só chama callback
   Lua, que a caixa da engine não tem; o frame tem nome numérico dinâmico e o
   filho Ok não se acha. Uma sonda com `uiGetChild(string, ...)` derrubou o
   cliente da conta15. Reprovado.
2. Porte do `TeamAccept` do FaustoBot v2 (engine): lê o lembrete (nome de quem
   convidou + chave), confere no mapa de pendentes e chama a função de
   concordar; depois apaga o lembrete para o "!" sumir. Medido: 3 aceites na
   conta16, sem caixa e sem clique. **Escolhido.**

**Regra que saiu da medição ao vivo (conta13, 17:43).** Com a caixa JÁ aberta
(convite direto em caixa), o aceite pela memória formou o time em 1,2 s mas a
caixa ficou; com o anúncio consumido, a imagem a tomou por estranho e clicou
Cancel 33+ vezes sem fechá-la. Por isso a memória só aceita com a flag de caixa
(RVA 0xECE3BC) em 0 -- o caso do "!" --, e com caixa vale o Ok pela imagem de
sempre. A caixa velha foi fechada à mão (Ok), o que criou um time novo
xAther + Igni001; o `montar_time` seguiu com ele ("Já estou em time").

**Não feito.** Aceitar a caixa aberta pela memória E fechá-la (faltaria achar
como fechar a caixa da engine sem clique).
