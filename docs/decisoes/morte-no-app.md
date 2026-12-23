# O ciclo da morte no APP — 04/09/2026

> *"Implemente então no APP também o reconhecimento de morte, é importante ter
> isso."* — usuário.

## O buraco que existia

`Personagem morto detectado` e `Revivendo` só existiam no **BC**
(`bot/bc/routine.py`). O APP não tinha nada: morrer significava a macro seguir
apertando tecla contra um cadáver até alguém olhar a tela.

A prova está no log de 03→04/09/2026 — 7 h de farm em duas contas de APP
(`conta08`, `conta09`), **zero eventos de morte**. Não porque não
morreram: porque ninguém perguntava. As mesmas 7 h têm 38 `Personagem morto
detectado` das contas de BC.

## A pergunta

`hp == 0`, lido da memória, **a cada linha da macro** — o mesmo lugar e o mesmo
naipe da conferência do alvo zerado, e pelo mesmo motivo: é leitura de quatro
bytes, não de tela.

**Sem leitura não há morte.** Cego não declara morte; declarar pararia a macro
de uma conta viva, que é o oposto do que este ciclo existe para consertar.

## A ordem, e o porquê de cada prazo

| passo | prazo | por quê |
|---|---|---|
| avisa o time (`mural.morri`) | — | é o que põe a conta na fila dos mortos da Fada |
| espera a Fada | **60 s** (`PRAZO_PARA_A_FADA`) | *"não dá para esperar (...) o ideal é esperar no máximo 1 minuto"*; o jogo revive sozinho em ~5 min, então 1 min deixa margem larga |
| feitiço em curso | **+15 s** (`EXTENSAO_PELO_FEITICO`) | a skill tem 5 s de preparo — sem esticar, dá para a Fada começar aos 58 s e a vítima se auto-reviver aos 60, **no meio do feitiço** |
| revive sozinho | na hora | o "Ok" do jogo levanta perto de onde caiu, custando mais Exp — e é essa Exp que compra o resto da noite farmando |
| senta e regenera | teto de 60 s | revivido pela Fada ele ganha vida junto; sozinho, não. Atravessar o spot fraco é o que a coleira dos 12 existe para evitar |
| volta ao ponto | `Navigator.goto` | mapa-múndi para longe, minimapa para perto, com destravamento — a única caminhada testada em horas de campo |

**Sem Fada no time — ou sendo eu a própria Fada — revive na hora.** *"Caso não
tenha fada, revive na hora, não faz sentido esperar."*

## Os dois "Ok", e por que este é o único ponto decidido por imagem

O print do usuário mostra a janela do convite **por cima** da janela de morte:

- **"Ok" do convite**, em `(440, 337)` cliente: aceita ser revivido **pela
  Fada**, e o personagem nasce na coordenada dela.
- **"Ok" da morte**, em `(515, 469)` cliente (`coords.revive_ok`, o mesmo que o
  BC usa desde sempre): revive no lugar, com mais perda de Exp.

**133 px separam os dois.** Clicar no errado tira o personagem do spot. É o
único lugar deste desenho em que a imagem ganha da memória, e ganha por muito:
`convite_reviver.png` (recorte da fileira dos dois botões), limiar **0,9** —
mais exigente que o 0,85 das telas de login, porque o custo do falso positivo
aqui é justamente o clique na outra janela.

E o clique sai **onde o template casou**, não numa coordenada fixa:
`find_template` devolve o centro do casamento e `DO_CENTRO_ATE_O_OK = (-70, -1)`
leva dali ao botão. Assim o clique acompanha a janela em vez de depender da
aritmética de quem recortou o print.

### Como o recorte foi medido

O print salvo (`reviveu.png`) é **796×1023** — inclui a moldura da janela. A
área de cliente começa **28 px abaixo**, e isso não foi chutado: o "Ok" da morte
aparece em `y=499` no print, e o bot já tinha `revive_ok` medido em `y=469`
cliente. Mesma coluna, 30 px de diferença — a moldura.

## O freio

**16/10/2026 — revisto (pedido do usuário; o texto abaixo deste parágrafo é o
desenho anterior).** O limite virou "Parar após N mortes" na aba APP (1 a 5,
padrão 3), e **a morte conta quando o personagem revive**. Medido na conta01
(conta11), log de 16/10/2026: às 08:39:54 três "MORRI" com 10 s de
intervalo, nenhum clique, freio às 08:40:25 — a caixa na tela era a "Saddle
skill (Born of Fire)", que o bot não conhecia, e cada reviver que falhava
contava como morte nova. Em 13/10 21:38, o mesmo com a caixa do Jackstraw. Às
00:30 a conta morreu montada (a volta montou e ninguém desmontou: *"You are in
riding status, you can't operate"*) e o freio veio em 20 s. Agora: o reviver
que não pega não conta (teto de 3 no mesmo cadáver, motivo próprio no log);
voltar ao ponto não zera — só **2 h sem morrer** (*"o problema são mortes
seguidas"*); revive pela Fada online não conta; a volta que falha tenta de novo
e deixa o resto para a coleira, que fechou 251 → 8 unidades em campo.

**Três mortes seguidas sem conseguir voltar ao ponto param a conta**
(`MORTES_SEGUIDAS_PARA_PARAR`). É "seguidas", não "no total": voltar ao ponto
zera o contador, porque um farm de horas morre várias vezes e isso é normal.
Sem o contador, um spot que virou armadilha vira um moedor de tentativas a noite
toda.

**27/09/2026 — o freio só passou a frear agora.** O ciclo devolvia `False` e
logava "PARO esta conta", mas quem recebia o `False` (`_uma_volta_simples`)
devolvia para `rodar()`, que descarta o retorno da volta: a macro seguia.
Medido em 26/09 22:31 (conta11): "PARO esta conta", e a 4ª morte 24 min
depois. Os dois testes do freio conferiam só o `False` interno, nunca a conta.
Agora o ciclo recebe `puxar_o_freio` e chama
`AccountSupervisor.puxar_o_freio_da_morte`: o executor para na volta corrente,
e o `_operate` mantém a conta **online e parada** (o mesmo ramo do personagem
errado, com o watchdog valendo). **Vence a convocação do líder** — decisão
conferida com o claude-council: um seguidor que o freio parou não pode seguir
rodando porque o líder o chama. Sai com um novo **Iniciar** (o supervisor
nasce de novo); um relogin não desarma o freio.

## Onde mora, e por quê

`blazesbot/bot/morte.py` — no `bot/`, **não** no `bot/app/`. Os dois lados
precisam dele: a conta que roda macro e a própria Fada, que também morre e
também é do `bot/`. Nada ali sabe que ecossistema existe; tudo chega injetado,
como na `FadaDoTime`.

A montagem das peças (`montar_para_o_app`) ficou no mesmo arquivo, e não no
supervisor, pela catraca de tamanho — e ficou bem: o ciclo e as peças dele são
o mesmo assunto.

## O que este documento NÃO cobre

O lado da **Fada** — clicar no retrato do morto, conferir a mana, apertar a
tecla e furar a fila dos feridos depois de 40 s — está em
`docs/decisoes/fada.md`.


## A volta ao ponto vai A PÉ — medido em campo, 06/09/2026

**16/10/2026 — o desmonte no fim.** O `exigir_montaria=False` abaixo segue
valendo (o portão não insiste), mas `_manter_montaria` monta sempre que existe
tecla — e ninguém descia ao chegar. Medido na conta01: montou às 00:23 ("De volta
à montaria depois de 20.9s a pé"), a coleira a trouxe a 8 unidades às 00:26, a
macro rodou montada até 00:30 (alvo em 100/100, print com "You are in riding
status, you can't operate") e ela morreu. Pedido do usuário: tecla cadastrada ⇒
volta montado, e *"tem que desmontar antes de voltar a macro"*. O fim de
`voltar_ao_ponto` agora sempre chama `ensure_dismounted` (em batalha também: no
spot, descer é para lutar). Pendente, em `TAREFAS.md`: a volta de ~250 unidades
travou no `goto` de um destino só; cadastrar a região no mapa-múndi
(`core/zones.ZONAS`) pede medição ao vivo.

A primeira versão chamou `Navigator.goto` como a BC chama. Resultado na conta
líder (`conta08`), depois de reviver às 00:10:43:

```
00:11:44  Não estou montado; montando antes de atravessar o mapa até (1771, 1668)
00:11:51  Não conseguiu montar em 6s
...       (mais 314 vezes)
00:45:18  NÃO CONSIGO MONTAR ... há 2015s (315 tentativas). Continuo insistindo.
```

**33 minutos parada, sem andar um passo** — e o usuário só percebeu porque o
líder do time não fazia nada.

O portão da montaria insiste **de propósito**: é regra da BC, *"nunca deve
seguir a pé dentro da cave"*. Ele só desiste quando **não há tecla**
configurada — e aqui a tecla existe (é o padrão da conta); o que não existe é a
montaria no personagem. Então ele nunca confirma e nunca desiste.

`Navigator(ctx, exigir_montaria=False)` resolve na origem, e é a decisão que o
usuário já tinha dado: *"só volta montado se tiver a tecla configurada, pois
normalmente os personagens que rodam APP não vão ter montaria"*. O padrão
continua `True` — a cave não mudou.

Junto veio o teto (`TETO_DO_RETORNO`, 180 s): sem ele, a volta tentaria a noite
inteira em vez de contar a falha e deixar a volta seguinte tentar de novo.


## A pergunta estava no lugar errado — 07/09/2026, com 96 minutos de prova

`hp == 0` era conferido **só dentro do laço das linhas**. E morto não consegue
adquirir alvo: a volta aborta na aquisição e **nunca chega às linhas**.

O que isso produziu em campo, na conta `conta08`:

```
20:25:20  APP: 1 TAB(s) seguidos e o alvo não mudou.
   ...    96 minutos: TAB a cada 2 s, pedido de cura à Fada, poção,
          "APP: terminei de regenerar sentado com a vida em 0%",
          268 tentativas de abrir a bolsa. E nenhum "MORRI".
```

O ciclo da morte existia, funcionava (na mesma noite ele foi revivido pela Fada
às 20:23) — e não era chamado, porque a única porta de entrada dele ficava atrás
de uma etapa que um morto não consegue passar.

**Agora a pergunta é a PRIMEIRA coisa da volta**, antes de pet, comida, trava de
posição, bolsa e aquisição. A conferência por linha continua, para a morte que
acontece no meio da macro.

### E uma leitura não basta

Apontado pelo council: `hp == 0` aparece transitoriamente em **troca de mapa,
tela de carregamento, respawn e leitura de ponteiro inconsistente**. Declarar
morte na primeira amostra pararia a macro de uma conta viva — o oposto do que
este ciclo existe para consertar.

`estou_morto()` passou a exigir **duas leituras seguidas de zero**. A segunda
custa microssegundos, e duas falhas no mesmo instante num personagem vivo já
seriam um problema de outra natureza. `None` (ilegível) continua valendo NÃO,
em qualquer das duas.

### O que isso implica, e o council foi direto

*"96 minutos enviando input para um personagem morto é assinatura fortíssima
para anti-cheat."* Não é só produtividade perdida: um bot que aperta TAB 2 880
vezes contra um cadáver é um padrão que nenhum jogador humano produz. Detectar
rápido é proteção de conta, não só de farm.

## Volta ao spot pela borda da ilha — 08/11/2026

Das 22 voltas de 07/11 21:50-00:06, as que falharam partiram do ponto de
nascimento (-145,1014; reviver sozinho, Fada fora do time) e em ~10 de 15 a
conta MORREU NO CAMINHO, a 20-65 u do spot — o auto-path do jogo atravessa o
aglomerado. Revivendo pela Fada (nasce no pé dela) a volta deu certo em 2-4 s.

Regra do usuário: ir pela borda da ilha e só perto do spot pelo minimapa. O
usuário andou a trilha da praia uma vez (16:12, 81 s, 0 batalha), gravada como
chão andado no censo. `core/desvio_de_mobs`: faixa de 56 u do mar (p90 da
trilha) conta como conhecida, interior mais caro, perigo de mob pelo MAIOR (o
censo repete o mob renascido), chão andado sem batalha zera o perigo histórico,
últimos 35 u livres (minimapa). Teste ao vivo (sonda `voltar`, 16:40): chegou
em 60 s com 50% de vida (11 s de batalha na costa leste, 60 -> 50%).
`ROTA_SEGURA = True`. Reprovar: mortes no caminho de volta no log ("RETORNO
FALHOU" com último trecho "morreu").

## A regeneração depois de reviver aprende por conta (15/11/2026)

Pedido do usuário: o APP não pode ficar 30-40 s parado e deve aprender com as
próprias escolhas. Medido nos logs de 13 a 15/11 (13 mortes, 11 voltas):

- depois de reviver, a conta ficava SEMPRE 60 s sentada (`TETO_DA_REGENERACAO`):
  a vida nunca chegava aos 90% do "parar a cura" da líder;
- a volta em si leva ~43 s a pé para 104 unidades (era 81-91 s antes de o
  planejador da rota segura cair para 1 s, `819a538`); nenhuma conta APP do
  usuário tem montaria (montado seriam ~10 s);
- chegando com ~43%, 5 de 11 contas morreram até 145 s depois (8, 12, 40, 70,
  80, 145 s); as outras viveram de 517 s a 48 min.

Escolha do usuário entre as oferecidas: "aprender por conta"
(`bot/regeneracao_aprendida.py`). Desenho "nunca pior que hoje" (advisor):
a 1ª morte roda como antes e anota a vida na saída; sobreviver 300 s depois de
voltar baixa o alvo para a vida da última saída menos 10 (piso 20); morrer
antes disso devolve os 90%. O aprendido vai para `data/regeneracao_aprendida.json`.
A ligação é pelos callbacks que o `CicloDaMorte` já tinha (`parar_pct`,
`voltar_ao_ponto`, `anotar_no_historico`); a classe não mudou.

Limite: 5 das 11 mortes precoces aconteceram com os 60 s inteiros, então a
vida pode não ser a causa. Por isso cada morte deixa no log a vida na saída
("Regeneração: saio com"), na chegada ("cheguei ao spot com", e se em
batalha), a sobrevida e o alvo antes e depois ("Regeneração aprendida: vivi").
Números não medidos: o passo (10) e o piso (20); a janela de 300 s vem do vão
entre as mortes precoces e as sobrevidas (n=11).

## Regeneração do APP: no máximo 30 s, sentado o tempo todo (16/11/2026)

O usuário matou a WizzOfBlazes5 para testar: 60 s sentada esperando 100% (o
"parar a cura" da líder) e saiu com 57%. Decisão dele: "pelo menos deixa ele
sentado para ser mais rápido, não vejo problema em se curar, mas deixa no
máximo 30 segundos e 100% do tempo sentado". `TETO_DA_REGENERACAO_DO_APP` = 30
s (o `CicloDaMorte` recebe o teto; o PCP segue com 60). Dentro da espera, leitura
"não está sentado" aperta sentar de novo; "não sei" não aperta. E o aperto de
sentar no FIM, que levantava o personagem antes de andar, saiu: andar tira do
sentado sozinho (regra do jogo, "sentar não é trava").


## A Fada do APP não tinha ciclo da morte (25/11/2026)

Relato do usuário: a Fada (conta12) morreu várias vezes, tinha 12
Jackstraw e não usou nenhum, não gravou morte no Histórico e não parou na 2ª
morte (o limite da conta dela). A Exp foi de ~90% a 0%; os outros, revividos
pelo Jackstraw, quase não perderam.

Causa, vista no log de 25/11 03:29–03:34: `CicloDaMorte` só era montado para a
conta de macro (`montar_para_o_app`); o laço da `FadaDoTime` não perguntava
"morri?". Morta, ela seguia em "minha vida em 0% — curando a mim mesma" e
batendo no mural, até o jogo revivê-la sozinho (03:34:27 ela aparece a ~280 u
do ponto, voltando pela coleira). Como ela batia, o time via `fada_de_pe` e
esperava os 60 s inteiros por uma Fada morta (conta09: MORRI 03:29:39,
"não me reviveu no prazo" 03:30:39).

Correção: `fada_montagem._ciclo_da_morte_da_fada` monta o MESMO `CicloDaMorte`
(sem esperar Fada, `dormir` sem batida, volta por
`retorno_ao_spot.depois_de_reviver`, extraído de `montar_para_o_app` para os
dois usarem); `fada_reviver.minha_morte` pergunta no `rodar()` antes de cada
giro e tira a Fada do mural. Revive na hora é seguro: no log arquivado de
25/11 00:57:14 o conta09 ("Sem Fada no time") viu o Jackstraw e ficou de pé
no mesmo segundo da morte — a contagem do "Ok" comum não atrasa o Jackstraw.
Fica de fora a Fada da HH e a do PCP: elas chamam `_uma_volta` direto e a morte
é da rotina delas.

## O time espera mais pela Fada viva, e nada pela morta (25/11/2026)

Pedido do usuário no mesmo relato: *"a fada estando viva e no lugar, os
personagens devem esperar mais para ser revivido por ela, só usam o jackstraw
caso ela esteja morta, esteja longe do spot ou demore demais"*. Número dele:
150 s (*"é bem mais que hoje, mas fica ainda mais longe do tempo máximo de
reviver"*; a caixa do jogo diz que ele revive sozinho em 4 min).

- `PRAZO_PARA_A_FADA_NO_APP` = 150 s, passado pelo `montar_para_o_app`
  (parâmetro `prazo_para_a_fada`); o PCP segue com 60 s, que não foi pedido.
- `_esperar_a_fada` pergunta `fada_do_time()` a CADA passo, e não só na
  entrada: no APP ela responde `mural.fada_pode_reviver` = batida em dia, fora
  da fila dos mortos e não marcada longe. Erro de leitura ("?") continua
  esperando. No log de 03:29 o morto ficou 60 s esperando uma Fada morta porque
  a pergunta só era feita uma vez.
- "Longe do spot" = a Fada a mais de `ALCANCE_DA_CURA` (59 u, o alcance MEDIDO
  da cura) do ponto dela; publicado a cada giro do laço próprio
  (`fada_reviver.minha_morte` → `mural.marcar_fada_longe`). Não é o alcance do
  reviver (tooltip "Distance 150", escala não medida): é a pergunta "ela está
  onde deveria?", e dali ela também não cura o spot.
- A repergunta a cada passo é SÓ do APP (`reconferir_a_fada=True`): o PCP
  segue perguntando só na entrada, porque a Fada do PCP pode passar mais de
  5 s sem bater numa fase da cave e isso não foi medido.
- `SEGUNDOS_DE_MORTO_PARA_FURAR_A_FILA` (40 s) não mudou: com 150 s a Fada só
  ganha folga.
