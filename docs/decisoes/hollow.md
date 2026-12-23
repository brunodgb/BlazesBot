# Hollow, LW e quest de Super Skill

> **Fonte:** `D:\Versoes do Bot\FaustoBot` (`src/MFXBot.Core/Caves/HollowBot.cs`,
> `src/MFXBot.App/data/caves.json` e `docs/hollow-lw.md`). É código testado no
> jogo: entra como comportamento já testado, sem marca "a medir", e tem
> preferência sobre a engenharia reversa direta do `RaaskiBot.exe`
> (`CONTINUAR-NO-CLAUDE-CODE.md`, seção 7.2).
>
> **Estado do porte:** dados (`blazesbot/bot/hollow/mapa_hollow.py`) e máquina de
> estados (`routine.py`) prontos, com as rotas e os NPCs (`andador.py`, `conversa.py`), o combate (`combate.py`), o time e os papéis (`time_hollow.py`; os papéis eram `papeis.py` até 21/11/2026), o fluxo (`fluxo.py`: estados, guarda e os blocos do LW e da Super Skill) e a rotina completa. Despachada pelo supervisor desde 09/11/2026; a tela é a aba Hollow (`docs/REGRAS.md`, seção "Hollow").
>
> **Morte** desliga a função da conta, com o motivo na tela. **`TeamAbort`** também, só quando a função já saiu da líder; se a líder apenas caiu (função ligada), o membro repete o bloco e espera ela voltar. **`startBc`** troca a função para `bc` e devolve o controle ao supervisor; sem ele, a função desliga ao fim. O `Delete` do Início é o `limpar_a_bolsa` comum, uma vez por largada e só na líder (membro nunca apaga, como o `ClaimMember(keepDelete: false)`): a lista escolhida na conta é o interruptor.

## O que a rotina faz

Cada conta roda a própria rotina. A líder sincroniza as etapas pelo coordenador
de grupo (`blazesbot/bot/coordenador_de_grupo.py`).

| Etapa | Rótulo no log | O que acontece |
|---|---|---|
| 0 | `HOLLOW START` | Stone City: preparo e Return Charm no Rich Man; a líder refaz o time; Courage Merchant (troca, se `exchangeSb` e não for a volta a mais); Panda MDV |
| 2 | `AT MDV` | Mystic Believer: entrega a quest anterior e pega a do Hollow Demon Ghost; Transport Fay para Clear Water Dam |
| 3 | `AT CLEAR` | rota `toSSC` até a porta (`sscDoor`, 5 tentativas); entra pelo Spider Catacomb Child, com fila sem limite |
| 4 | `AT SSC` | rota `toHollow` (membro mantém a líder à frente); limpa os mobs; líder confere o HP do time; 10 s; cada um no seu ponto; mata o Hollow Demon Ghost |
| — | `Hollow done` | a volta a mais (run = `hollowRunTimes`) só entrega a quest no Mystic Believer e termina ali |
| — | `LW AT MDV - GET` | pega a quest do LW no Mystic Believer (`mysticBelieverLW`) |
| 7 | `LW AT STONE` | Return Charm até Stone City (até 20 tentativas) |
| 8 | `LW_AT_STONE -> LAUREL` | preparo em Stone City |
| 9 | `LW_AT_LAUREL` | teleporte a Laurel; rota `toLw`; entra pelo Scrapped Machine Man |
| 10 | `LW_AT_LW` | rota `toIceMirror`; mata o Ice Mirror Faerie; limpa num raio de 5 m |
| 11 | `LW AT MDV - TURN IN` | Stone City, Panda MDV, Mystic Believer: entrega a quest do LW |
| 12 | `Starting Super Skill quest` | Energy Charm com o Immortal Lee; Arcane Warrior pega e entrega a quest |

Pontos na cave: `hollowFight` para quem luta, `hollowKite` para o kite,
`hollowWeakChar` para o personagem fraco (`I won't attack.`, sentado), `hollowSafe`
para a fada.

O LW é uma cave própria, com entrada em Laurel Mountain; Laurel é só o caminho.
O Ice Mirror Faerie é o chefe dessa cave, e não um NPC de conversa. A etapa
`LW AT STONE` é a chegada a Stone City, sem NPC.

## Decisões do porte

1. **Papéis.** `settings.app.time_logins`, como `pcp/equipe.py`. Líder é a conta
   `hollow_farm` com lista e fora da lista de outra; membros são os logins da
   lista. Sem lista e fora de lista: solo, sem esperas. Fada é a classe lida da
   memória (2), como `IsFairy`, e não a marca `settings.app.fada`.
2. **Coordenador.** `bot/coordenador_de_grupo.py`, porte fiel do `TeamCoordinator`.
   O PCP não migra agora: `pcp/equipe.Sincronia` tem protocolo por época, testado
   em jogo.
3. **`startBc`.** No fim, só a líder troca a função da conta para `bc`, grava e
   devolve o controle (`_h.StartBc && _h.Leader`). O Hollow nunca importa `bc/`.
4. **Morte.** O `CaveDeath` do FaustoBot para o bot; aqui, `_desligar_a_funcao`:
   conta online, parada, com o motivo na tela.
   **Quem espera o "ready":** só o membro, porque só ele o recebe (`ReleaseWaiting`).
   Na líder e na conta solo, fada e personagem fraco lutam em vez de esperar. É o único
   desvio do `Cave`: lá, a líder fada ficaria curando para sempre, e o plano manda o solo
   rodar sem esperas.
   **Zerar o progresso:** SEMPRE no Iniciar e ao religar a função; a opção "Recomeçar o
   Hollow do zero a cada início" saiu (usuário, 23/11/2026). Desmarcada, o `_do_fim` zerava
   a etapa mas não a contagem de runs, e o ciclo seguinte nascia com a contagem cheia e
   pulava o Hollow; e o lugar, a quest e as quests do dia já vêm da memória. Só a contagem
   de runs da sessão não está na memória, e ela só precisa sobreviver ao relogin.
   Não vale no relogin (o supervisor guarda
   as caves deixadas no meio). O membro só lê a etapa gravada depois que a líder entra no
   grupo, porque ela zera o progresso antes do `join`.
5. **Falha de rota.** `CaveException` / `System: Pathing exception!` volta à
   etapa 0 e continua, via `_falhar`.
6. **Câmera.** Os cliques de NPC só acertam com a pose do FaustoBot (giro 0,
   inclinação 40, distância 380): `Memory.set_camera` antes de cada conversa.
   **Desde 21/11/2026** (especificação: "a câmera tem que ser igual à BC e à
   HH"): a largada e cada chegada de etapa (`_chegou`) usam `ctx.apply_camera()`,
   a pose da BC/HH. A pose 380/0/40 ficou só na rajada de clique, que é a reserva
   do diálogo pela memória.
7. **Teclas.** As de `ctx.settings.keys`; tecla sem campo equivalente entra no
   `HollowConfig`. Os números de combate vêm do bloco do BC, como no PCP.
8. **Progresso.** `current_state`, `current_run` e `should_deliver_quest`
   persistidos a cada mudança de etapa.

A proveniência das etapas no `RaaskiBot.exe` está em
`docs/decisoes/hollow-raaskibot-reverso.md`.

## O time do Hollow monta pelo time do APP (15/11/2026)

Pedido do usuário: um time só para APP e Hollow, e "hoje a função de team de
APP funciona muito bem, então usar ela é o ideal". `TimeDoHollow` deixou de
reimplementar a Block List do FaustoBot (`RebuildBlockList`/`InviteMembers`,
convite por linha da lista) e chama `time_do_app.montar_o_time` por meio de
`time_do_app.ComoSup`, o adaptador que nasceu no PCP:

- **Líder:** só desfaz o time quando ele tem gente de fora da lista ou outra
  líder (o FaustoBot desfazia sempre; com o convite do APP, que só chama quem
  falta, isso só faz falta para os "só LW" e para um time antigo). **Revisto em 28/11/2026:** no começo de cada run, em Stone City, a líder desfaz SEMPRE (`montar(..., novo=True)`), como o FaustoBot: com o mesmo time a run seguinte entrou no SSC sem o Hollow (conta01 e conta12, 22:40, "Time completo." sem desfazer). Manda
  `acceptTeam` a todos e repete `montar_o_time` até `falta_alguem == []`, com o
  teto do seguidor do APP (`ESPERA_PELA_RESPOSTA × TENTATIVAS_POR_MEMBRO ×
  membros`).
- **Membro:** publica o sinal de vida enquanto espera o recado e enquanto
  aceita, porque o APP só convida quem tem sinal (`_esta_de_pe`), e aceita com o
  mesmo `InviteAcceptor` até estar no time da líder. Saiu a espera de até 30 s
  pela líder deixar o time antigo: a líder só desfaz quando precisa, e desfaz
  antes do recado.

Três esperas cegas da Block List saíram (catraca 315 → 312). Falta validar ao
vivo: Hollow com líder e dois membros, e a porta do LW com um "só LW".

Revisão (python-reviewer, 15/11/2026), o que entrou e o que ficou anotado:
- **Entrou:** o membro só sai do aceite com DUAS leituras seguidas no time da
  líder (`LEITURAS_NO_TIME_PARA_SAIR`), porque logo depois de a líder desfazer
  a memória dele ainda pode mostrar o time antigo. A líder passa a
  `montar_o_time` um `continuar` tirado do `raise_if_stopped` do Hollow: o
  `ctx` interno da montagem não via o Hollow ser desligado pela interface.
  O `_fechar_o_time` do PCP tem a mesma brecha e não foi mexido.
- **Dependência nova:** com `time_do_app.ATIVADO = False` a líder do Hollow não
  convida ninguém e só registra "Gave up making the team" no teto.
- **Sem teto, como no FaustoBot:** as esperas do membro (o recado e o aceite)
  só saem por parada. Se a líder cair, o membro espera a próxima montagem dela.
- **Ruído de log possível:** enquanto um membro não publica o sinal de vida, a
  líder registra "sem sinal de vida agora" a cada passo da espera (1 s).
- **Caso raro:** um membro que está no time do jogo mas cujo personagem o bot
  não conhece conta como "gente de fora" e faz a líder desfazer o time.

## Guild Token no atalho do Return Charm: laço sem fim em Stone City (Bob, 16/11/2026)

**Relato do Bob (conta18 líder, conta03 membro).** O Hollow usou o Guild Token
e foi parar em Stone City. Tentou de novo ("indisponível", em recarga), usou
quando carregou, e ficou nesse ciclo. Mandado a pé para Clear Water Dam, voltou
a Stone pelo token.

**O log enviado (`logBob\15-11-26 23-15`) NÃO tem o incidente.** No dia 16/11 o
Hollow só chegou ao `HOLLOW_START` duas vezes (12:00 e 12:00:45) e foi
desligado em menos de 40 s. Não há linha "Pathing exception" nem uso de token.
O único "Guild Token" do `console.txt` é da BC ("fora da rota na largada"), e
ele mostra onde o token deixa a conta: a **Guild Demesne**, em (245,-478) /
(226,-496), com o nome do lugar "Guild Demesne".

**Causa, pelo código** (é o `CaveKit.StonePrep` + `Guard` do FaustoBot, que
têm o mesmo defeito):
1. O `HOLLOW_START` começa SEMPRE pelo preparo em Stone City
   (`conversa.preparo_em_stone`), em qualquer lugar onde a conta esteja. Por
   isso, ir a pé até Clear Water Dam não muda nada.
2. O preparo aperta o atalho do Return Charm até `ajustar_ate(stoneCharm)` dar
   certo. O stoneCharm fica em (178,-515), a cerca de 76 u da Guild Demesne, e
   o ajuste só vale até 55: falha.
3. Na 2ª volta, `_conferir_o_atalho` vê que a conta saiu do lugar e não está
   em "stone city", e levanta `AtalhoDeCharmErrado`.
4. O `_falhar` tratava isso como qualquer `ErroDeCave`: voltava à etapa 0 e
   recomeçava. O preparo seguinte, já na Guild Demesne, aperta o token em
   recarga até 20 vezes, o token carrega e leva de volta ao mesmo lugar, e o
   ciclo se repete.

**Correção** (`hollow/routine._falhar`):
- **Atalho errado** (`AtalhoDeCharmErrado`) é erro de configuração, e repetir
  não conserta. O Hollow PARA com a mensagem "Hollow parado: … Confira o
  Return Charm no atalho de Cave Shortcuts."
- **Freio:** `FALHAS_SEGUIDAS_NO_INICIO` (3) falhas seguidas sem sair da etapa
  0 também param. Isso cobre começar já na Guild Demesne, onde o token em
  recarga não move a conta e a exceção do atalho não dispara. O contador zera
  quando a etapa avança. O número é freio, não medido, como o
  `MAXIMO_DE_TENTATIVAS_POR_VITIMA` da Fada.
  **Mudou em 21/11/2026:** `FALHAS_SEGUIDAS` (3) conta falhas em QUALQUER
  etapa e só zera quando uma run fecha. O contador antigo zerava em toda etapa
  acima de 0, e o laço do log de 18/11 (falhas nas etapas 2 a 4) nunca chegava
  ao freio. A mensagem diz "N falhas seguidas sem fechar uma run".
- **Desenho sem mudança:** o Hollow continua começando por Stone City, porque
  o preparo compra o Return Charm e passa pelo Courage Merchant e pelo Panda
  MDV. Começar em Clear Water Dam exigiria uma etapa gravada (`AT_CLEAR`), e
  isso já é o caminho de retomada.

**Para conferir no próximo log do Bob:** com o Guild Token no atalho, deve sair
UMA linha "Hollow parado: o atalho do Return Charm me levou para [Guild
Demesne]…" e a função desligada, sem o ciclo. Com o Return Charm no atalho, o
preparo chega ao stoneCharm e segue.

## 17/11/2026 — Guild Token, entrada pela memória e time com o reset

> **Desfeito em 21/11/2026** (seção seguinte). Os três itens abaixo saíram do
> código para o Hollow voltar ao fluxo do FaustoBot; ficam aqui como histórico
> e voltam, no padrão da BC e da HH, na fase da especificação.

Três pedidos do usuário no mesmo dia, depois de a conta01 parar com "sem tecla do
Return Charm" (ela só tinha o Guild Token configurado):

1. **Retorno** (`conversa.retornar_com_charm`, 5009fc2): "preferência pelo guild
   token e se não funcionar usa o return charm". O token é apertado e o bot espera
   Stone City até 8 s (o mesmo teto do retorno da BC); em recarga nada acontece e o
   charm assume. O token cai ~74 u do stoneCharm (além do ajuste de 55): o
   `preparo_em_stone` monta e anda pelo caminho do jogo (`bot/caminho_do_jogo`);
   não chegou ao alcance do ajuste, usa só o charm.
2. **Entrada pela memória** (`conversa._entrar_pela_memoria`, 6f202e4): "o hollow
   entre pela memória, como estamos fazendo BC/HH". `teleToSSC` (cave 15) e
   `teleToLw` (cave 10) usam o `PedidoDeEntrada` comum até a chegada. Os ids vêm do
   FaustoBot (`core/cave_ids`) e **ainda não foram medidos no Hollow**: a 1ª
   entrada deve logar "entrando pela memória (cave 15)" e depois "entrei pela
   memória". O pedido que não sai devolve ao diálogo por imagem. Interruptor
   `ENTRAR_PELA_MEMORIA`.
3. **Time com o reset** (`time_hollow._montar_com_o_reset`, 6f71a5c): "se tem team
   formado, usa eles, se é um personagem sozinho, usa o reset para fazer o team".
   Líder sem membros e com `reset_nick`: sai do time (a troca reseta a cave), espera
   o reseter e monta pelo `TeamService` da BC/HH. Com membros, nada mudou.

## 21/11/2026 — Ponto de partida: o fluxo do HollowBot.cs

Pedido do usuário, antes da refatoração para a "cara de BlazesBot": "começa
deixando tudo exatamente como está no FaustoBot\v2 e depois começamos as
alterações, pois assim temos um ponto de partida". Escopo escolhido por ele:
o fluxo do `HollowBot.cs` sobre a base do porte original.

**Causa do laço Rich Man → time → Panda MDV** (log de dev de 18/11, conta
conta02, 23:53–00:07). Ela veio do 85cf6f3:
1. `location()` devolve `stone_city`, e a tabela `LOCALIZACOES_HOLLOW` esperava
   `stone city`. A largada logava "Localização desconhecida (stone_city):
   retornando para Stone City via Return Charm" e apertava o charm já em
   Stone City.
2. O teleporte para MDV por comando do ClientGate quebrava com `'BotContext'
   object has no attribute 'hwnd_pid'`. O `_falhar` voltava à etapa 0, e o
   ciclo recomeçava pelo Rich Man.

**Desfeito no `hollow/`**, um commit por assunto. O `hollow/` ficou idêntico ao
de antes do 5009fc2 (`git diff 5009fc2^ HEAD -- blazesbot/bot/hollow` vazio):

| commit | o que saiu |
|---|---|
| 85cf6f3 | detecção de local na largada, teleporte por comando, `hollow/gate/` |
| 6f71a5c | líder sozinha chamando a conta de reset para o time |
| 6f202e4 | entrada no SSC e no LW pelo `PedidoDeEntrada` |
| 5009fc2 | Guild Token antes do Return Charm; caminho do jogo no preparo |

As chaves de i18n do 7a38ad4 (`blazesbot/locales/logs.json`) ficaram.

**Desvios do FaustoBot mantidos de propósito** (decisão do usuário):
- **Time pelo APP** (a7aebc7, seção de 15/11), no lugar da Block List.
- **Fada e fraco na líder ou na conta solo lutam** em vez de esperar o "ready"
  (dbe80a4). No FaustoBot, a líder fada cura para sempre.
- **Saída passageira da líder não desliga o membro** (58b637f). No FaustoBot,
  o `TeamAbort` encerra o bot.
- **Morte confirmada em duas leituras** no andador (47e3b31), contra o zero
  falso na troca de mapa.
- **Atalho errado e 3 falhas seguidas na etapa 0 param o Hollow** (9446229).
  O `Guard` do FaustoBot não tem limite.

**O ponto de partida ainda tem os defeitos de desenho do FaustoBot.** O
`StonePrep` aperta o Return Charm em Stone City quando a conta está a mais de
55 u do stoneCharm. O freio do 9446229 só conta falhas na etapa 0, porque
`_definir_etapa` zera o contador nas etapas 2 a 4. Os dois entram na fase da
especificação (`TAREFAS.md`, "Hollow: refatoração para a cara de BlazesBot").

**Sem o 6f71a5c, uma conta solo sem membros na lista roda o Hollow sem
time**, como no FaustoBot.

## 21/11/2026 — Especificação: a "cara de BlazesBot"

Depois do ponto de partida, a especificação do usuário (TAREFAS.md, "Hollow:
refatoração para a cara de BlazesBot"). Council (1 de 4 assentos respondeu):
painel de arredores nas pernas de cidade, modal no front, contador na config.

- **Modal da líder** (c7, `2ca801d`): em todo início, só a líder responde "Todos
  os personagens do time já estão com a quest?"; grava `todos_com_a_quest`. O
  membro lê o da líder (`LargadaDoHollow._quest_do_time`). Iniciar recusa sem
  `keys.stone_charm` na líder ou num membro.
- **Largada** (`fluxo.rota_da_largada`), a matriz da especificação. Com a quest:
  Stone City → `FAY_DE_STONE` (Transport Fay pelo painel, diálogo pela memória,
  rola com `dialogo_seta_baixo.png`, `link_clear_water_dam.png`); MDV → `AT_MDV`
  sem pegar a quest; Clear Water Dam → `AT_CLEAR`. Sem a quest: MDV → `AT_MDV`;
  o resto → `HOLLOW_START`. Fora das 6 localizações, o bloco volta a Stone City.
  Etapa `AT_SSC` gravada fora das 6 = retomada de dentro do SSC. Falha volta a
  rotear pela `location()`. A resposta "Sim" vale até a 1ª run fechar.
- **Retorno** (`conversa.voltar_a_stone`): o `bot/retorno_a_cidade.voltar` da BC e
  da HH, Guild Token primeiro. Pedra gasta sem chegar é `AtalhoDeCharmErrado` (o
  Hollow para). **Preparo em Stone City** sem item de retorno: painel até o Rich
  Man; compra só se o Return Charm foi gasto.
- **Contador de 2 h**: `ultima_entrega_em` marca a run fechada e a entrega; a
  largada zera `current_run` passadas 7200 s.
- **Limite conhecido (resolvido em 23/11/2026):** time espalhado travava nas esperas
  de sincronia do FaustoBot; a largada pela `location()` da líder escondia isso.
  Hoje cada conta larga pela própria e o time se junta dentro do SSC (seção
  "O time se junta dentro do SSC", abaixo).

**A medir ao vivo:** nome dos NPCs na lista de entidades (sem casar, o diálogo
cai na rajada: linha "não está na lista de entidades"), a Fay de Stone com o
link de Clear Water Dam, a cave 15 do SSC pela memória e o Guild Token, que na
rodada de 21/11 (conta02, saguão da HH) levou a "Black Wind Camp Dungeon".

**Rodada ao vivo de 21/11/2026, 01:21–01:37 (conta02, sozinha, com o
reset Igni002).** Visto no log de dev:
- Largada em "Happiness Hall Cella", sem a quest → `HOLLOW_START`. Guild Token
  até Stone City em 10 s; painel até o Rich Man; sem compra (nenhum charm
  gasto); Courage Merchant e Panda MDV pelas rotas. O diálogo do Panda caiu na
  rajada: "Panda MDV" não é o nome dele na lista de entidades.
- Mystic Believer e Transport Fay de MDV abertos pela memória; quest pega
  ("Quest certa"); Clear Water Dam; rota `toSSC` até a porta.
- Sem time, a entrada ficou em laço (`8b509d6` restaurou o time com o reset).
  Depois do reabrir: largada em "Jail of Screw Bay" com etapa 4 → `AT_CLEAR`
  (`173c34f`); time com Igni002 em 0,9 s; o `RequestIntoEctype:cave?id=15` não
  rodou em 2 s e a entrada foi pelo diálogo, com 162 s de fila.
- No SSC: "Travei no caminho" na `toHollow` e morte 36 s depois. A conta estava
  sozinha; a morte desligou a função, como a regra manda.

**Falta ver ao vivo:** o modal e o aviso do Return Charm na tela; o caminho com
"Sim" (`FAY_DE_STONE`, link de Clear Water Dam); a compra do Rich Man depois de
um Return Charm gasto; a entrada pela memória com o gate respondendo; o
contador de 2 h; a luta com o time completo.

**Teste do Bob, 21/11/2026 16:38 (conta18 líder, conta03 membro).** Largada em
MDV sem a quest → `AT_MDV`, certa. As duas contas estavam paradas em cima do
nó 1 da `mysticBeliever` (1411, 1380). O clique gravado desse nó só vale
saindo da chegada da Fay, (1449, 1339): de onde elas estavam, levou 59 m para
longe ("não chegou no nó 1/3 ... parou em (1368, 1423)"). Antes da largada pela
`location()` a rota sempre começava na chegada da Fay; agora começa de qualquer
ponto de MDV. Correção: `Andador._inicio_da_rota` calcula a origem do clique
gravado do 1º nó (`origem_do_clique`, 1 px por metro) e, fora dela por mais de
`TOLERANCIA_DA_ROTA`, ajusta até o nó pelo minimapa relativo, como já fazia no
meio da rota. Na origem, nada muda.
Depois do erro, as duas threads ficaram 36 s sem nenhuma chamada medida (nem
`tick`: o desligar não pegou, e o Bob fechou o app). Hipótese, não medida: o
`mapa_grande.fechar` antes da recuperação faz a 1ª busca da janela do mapa no
heap (`janelas_da_ui.achar`, 1,5–3 s aqui), lenta no PC do Bob com os dois
clientes ao mesmo tempo.

## Rich Man pelo caminho do jogo, sem a rota `richMan` (21/11/2026)

Ordem do usuário, a mesma da venda da BC: o jogo só exige distância do Rich
(venda medida na conta01: sim a 5,0–8,5 u, não a 10,0 e 12,5 u). Em Stone City o
Hollow vai ao Rich por `caminho_do_jogo.andar` até `core/lugares.POSICAO_DO_RICH_MAN`
com `perto=ALCANCE_DO_RICH_MAN`; Surroundings e o `stoneCharm` ficam de reserva.
Parou ao alcance: compra o Return Charm dali, com o diálogo pela memória, sem a
rota `richMan`. A compra que falha a essa distância anda a rota e tenta uma vez
mais, porque a reserva por clique 3D precisa do ponto exato. Não medido ainda:
se o `interact` abre o diálogo do Rich a 8 u (a medida de 8 u é da VENDA).

## A etapa gravada só vale como "quest pega" na retomada (22/11/2026)

Teste ao vivo na conta01: modal "Não", largada em Stone City, e o Hollow foi pela
Fay de Stone ao SSC sem a quest. A etapa AT_SSC (4) gravada era de um teste de
dias antes, e `rota_da_largada` a lia como "a quest foi pega neste ciclo". Agora
essa leitura só vale com o Hollow em `ctx.caves_em_andamento` (relogin com a
função ligada, mesmo processo). Numa largada nova quem decide é o modal, e a
etapa AT_SSC fora das 6 localizações só retoma o SSC com a quest.

## Stone City sem passar pelo Rich Man (22/11/2026)

O usuário viu a conta01 ir ao Rich Man sem precisar. A `StonePrep` do FaustoBot
ia sempre até ele porque as rotas gravadas de Stone saem de perto do Rich (a
origem do 1º clique da `courageMerchant` é (160,-494), o Rich está em
(153,-493)). Agora o preparo só vai ao Rich quando há Return Charm a repor, e a
`courageMerchant` vai direto ao fim pelo caminho do jogo, com o ajuste no ponto
exato (`Andador.ir_direto_ao_fim`). Sem caminho do jogo ou sem ajuste, a rota
gravada é a reserva.

## NPC pela memória, sem clique (22/11/2026)

Ordem do usuário: toda interação com NPC pela memória, com o mínimo de cliques.
Medido na conta01 (`docs/LUA-DO-CLIENTE.md`, seção "NPC sem clique"): o link de
cada opção do diálogo é o próprio comando GHTTP. Panda: interact +
`traffic:Station?from=56&to=57` levou a MDV em menos de 2 s. Quest: interact +
`task:TryAccept?id=2791` abre a janela, e o botão dela pela função da tela
(`layWorld_frmTaskEx_btAction_OnLClick`) aceitou; a lista de quests confirma.
Agora `AcaoDeNpc` leva `comando` (transporte) e `quest` (id), e a conversa tenta
isso primeiro (`dialogo_pela_memoria.viajar` e `quest`), com o clique de
reserva. Não medidos ainda: estações 57->31, 57->56, 32->15 e as quests 2809,
2790 e 2542 (ids do FaustoBot), e a entrega (`TryFinish`).
Erro cometido: `uiTaskAcceptTask(2791)` direto derrubou a conexão da conta01
(vigia relogou). Função `ui*` que age só pela função da tela ou GHTTP medido.

## Teste ao vivo na conta01, 22/11/2026 18:12 (solo, morte proposital no boss)

Conferido no log de dev: largada no MDV pela `location()`; "quest 2791 já na
lista; nada a fazer" (quest pela memória, sem clique); Transport Fay de MDV por
`traffic:Station?from=57&to=31` ("viagem confirmada", Clear Water Dam em menos
de 1 s); entrada no SSC pela memória; "HP em 49%, abaixo do seguro (100%):
descansando" e o HP cheio 40 s depois (eram ~5 min em pé). Na largada em cima
do fim da `mysticBeliever` o clique gravado do último nó andou 14 m (corrigido
em 82ae6e1, ainda não visto ao vivo). Não visto ao vivo: compra pela memória
no Rich, `TryFinish` (entrega), estações 57->56 e 32->15, quests 2809/2790/2542,
a ida direta ao Courage Merchant e o desvio de Laurel.

## 23/11/2026 — Rodadas do usuário na conta01: compra, Soul Bell, Guild Token

Visto no log de dev (00:19–00:34, o usuário ligando e desligando o Hollow):
- **Compra pela memória no Rich Man falhou calada** ("índice sem"); a reserva
  por clique também ("a janela Buy não abriu"), e a conta01 ficou sem Return
  Charm. Causa medida pela sonda: `NNpcShopExInfo` é uma tabela de PÁGINAS e o
  item se chama "Stone City Return Charm" (4d1fef8). O preparo em Stone agora
  lê a bolsa (`core/bolsa_pela_memoria`): pedra gasta pela BC também repõe.
  **Revogado em 28/11/2026** (usuário: "o return charm só deve ser comprado se
  for usado um Return Charm"): a conta02 voltou pelo Guild Token, tinha a
  bolsa vazia e comprou. Agora só repõe o que `voltar_a_stone` gastou; a bolsa
  só vai para o log.
  O "Energy Charm" do Immortal Lee ainda é nome presumido; se falhar, o log da
  compra traz os nomes da loja.
- **Soul Bell:** com pelo menos 1 na bolsa, a troca de coragem não roda, mesmo
  com `exchange_sb` (usuário; e2caff0). Lido pela memória (`Count` da pilha).
- **Guild Token:** 10 tentativas na recarga custaram 82 s; agora 4 (400d929).
- **Medido OK pela memória:** quest 2809 pega (confirmada), quest 2791 pega,
  Panda 56→57, Fay MDV 57→31, Fay de Stone com o link (por clique até
  27/11/2026; desde então `traffic:Station?from=32&to=31`, medido na sonda, com o
  link de reserva -- `docs/LUA-DO-CLIENTE.md`). A chegada vale pelo nome OU pelo
  pouso (2730,-373) (`mapa_hollow.em_clear_water_dam`): o nome da memória ficou
  preso no mapa anterior três vezes no log de 27-28/11/2026. Ainda não rodou no
  código do bot.
- **Defeitos abertos:** largada com a quest na lista saiu "time com a quest:
  não" (vai pela memória por conta); largada de "Bewitcher Cave" com etapa 4
  foi a AT_SSC (a retomada aceita qualquer lugar).
- `LimitPerDay` da 2791 leu 0/3 com a quest aceita (22/11 e 23/11): não sobe
  no aceite. Sobe na entrega? A medir numa entrega real.

## 23/11/2026 — Quest por conta, ajudante e contagem pelo jogo

Pedido do usuário: o modal da líder ("todos têm a quest?") e o contador de 2 h
saíram. Motivo: o modal era uma resposta humana sobre algo que o jogo diz (a
lista de quests), valia para o time inteiro e o membro lia a da líder; o contador
de 2 h era um número do usuário para o reset diário do jogo, nunca medido.

- **Por conta e pela memória.** `tem_a_quest` (getter da lista) a cada início de
  sessão; sem leitura = "sem quest" com log (o `quest()` é idempotente). Quest
  cumprida e por entregar continua na lista: não conta como a próxima.
- **Ajudante (`pegar_quests` desligado).** Larga como quem tem a quest, nunca vai
  ao MDV, pula pegar e entregar (a do LW entra na cave do LW), não faz Super Skill.
  O aviso de ajudante no Iniciar substitui o modal; `--iniciar` não pergunta.
- **Contagem.** `hollow_run_times` = total; `LimitPerDay` só aparece na lista com
  a quest (leu 0/3 aceita; subir na entrega NÃO medido). Por isso a RESERVA
  (`quests_feitas_hoje` + data local) soma a cada entrega e o `Current` do jogo
  a sobrescreve quando visível. Quest que não entra depois de entregar = limite:
  o resto vai de ajudante. Reserva cheia no dia: nem tenta (o aceite por clique
  repete até desistir). Zerar em ~24h do jogo não foi medido: a virada é pelo dia
  LOCAL, aproximação que pode errar por horas.
- **Risco aberto:** a sincronia do time ainda espera o ajudante nas etapas do MDV
  (tarefa seguinte).

## 23/11/2026 — O time se junta dentro do SSC (barreira em `time_hollow.py`)

Decisão do usuário: só vai a Stone City quem precisa pegar a quest; quem já tem
(ou é ajudante) e está em Clear Water Dam vai direto à porta do SSC; cada conta
entra na cave assim que chega e ESPERA DENTRO; com todos dentro, fazem o caminho
até o Hollow. Rotas diferentes não cabem na sincronia de etapa do FaustoBot
(`wait_for_team_sync`: a líder espera cada membro na MESMA etapa).

- **Barreira nova** no começo de `_do_at_ssc`. A líder lê o `BotContext` de cada
  membro ativo (`ctx_of`): `location()` fora dos lugares conhecidos de fora e a
  posição a menos de `RAIO_DO_PONTO_DE_ENTRADA` (40, NÃO medido) do 0 da
  `toHollow`. O nome interno do SSC não está registrado: o log
  `location() lida` ensina. Teto 1500 s (NÃO medido; a fila chega a 12 min por
  conta); aviso de quem falta a cada 30 s com a leitura de cada um; reconvite ao
  time a cada 60 s (NÃO medido) se alguém saiu do time. Conta caída (`ctx_of`
  None) conta como ausente até o teto; depois, segue com quem está dentro.
- **Liberação por `CoordenadorDeGrupo.liberar`**, não pelo `get_ready` da líder:
  a conferência é externa. O membro usa `get_ready("ssc-dentro")`. O rótulo vazio
  não serve: a líder libera `""` em vários pontos e o do ponto anterior valeria.
- **Etapa 4 só depois de entrar.** Antes era gravada antes do teleporte: uma
  queda na fila retomava "dentro" estando fora. `teleportar_para` só devolve com a
  chegada confirmada (mapa/posição mudaram), então `_do_at_ssc` é "dentro".
- **O rótulo liberado é esquecido no fim da run** (`finally` da líder). Sem isso,
  uma run que falha entre a liberação e o `get_ready("")` da cave deixaria o
  rótulo vencido, e na run seguinte o membro seguiria sem esperar.
- **A sincronia por etapa em `AT_SSC` saiu** (`_chegou(..., sincronizar=False)`);
  `AT_MDV` e `AT_CLEAR` saem no commit seguinte (esta barreira já os dispensa).

### Mapa das barreiras antes da cave (grep `wait_for_team_sync`, `get_ready`, `Waiting for`)

| barreira | onde | decisão |
|---|---|---|
| `wait_for_team_sync(etapa)` | `_chegou` em `AT_MDV` (Hollow) | **sai**: o ajudante nunca vai ao MDV e a líder esperaria a etapa 2 para sempre |
| idem | `AT_CLEAR` | **sai**: quem veio direto já passou da etapa; quem veio por Stone chega em outro momento |
| idem | `AT_SSC` | **saiu** no commit anterior; entra a barreira de dentro |
| idem | `AT_MDV` do `_do_lw_start`, `LW_*` | **fica**: rota igual para todos |
| `get_ready("")` x2 | `_stone_e_time` | **fica só para quem passa por Stone** (`set_away` nos diretos); líder direta: o membro não sincroniza |
| `get_ready_near`/`get_ready` | porta do LW | fica (time junto, só LW) |
| `get_ready("")` | `_cave`, `_do_lw_at_lw` | fica: dentro da cave, depois da barreira |
| `_chegou` -> `montar` com time vazio | `_chegou` | só no ramo sincronizado; no Hollow o time vem de `_garantir_o_time` |
| `Waiting for N team members` | `_wait_for_all_members_ready` | é o log do `get_ready`, não barreira própria |

Por que o `get_ready("")` de Stone não pode sobrar sem o `set_away`: o "ready" de
um membro que espera em Stone fica na líder, e o `get_ready("")` da `_cave` o
tomaria por válido (o rótulo vazio não distingue o ponto).

**Time antes da porta.** Sem time o pedido de entrada no SSC não passa. Quem passou
por Stone já está no time; o ajudante direto é convidado pela líder na porta (o
convite vale em qualquer mapa) e aceita por `TimeDoHollow.garantir_como_membro`:
teto 900 s (NÃO medido), aviso a cada 30 s, e `ErroDeCave` se estourar (conta para o
freio de falhas). O Pick Mode em Free vai junto quando o time nasce na porta.
`TimeDoHollow.montar` ganhou `esperados` para o `desfazer` não tomar o ajudante,
ainda fora do time, por gente de fora.

**Riscos desta etapa.** (1) Um membro `direto` que cai em `_falhar` e volta passando
por Stone com a líder já dentro do `set_away` fica sem a sincronia dela: faz o
`get_ready("")` e o aceite do time sozinho (o aceite espera o recado sem teto). (2)
O `destino` "pendente" cobre a corrida entre a decisão do membro e a leitura da
líder; passados 60 s (NÃO medido) trata como "passa por Stone", o de antes.
## 23/11/2026 — Morte dentro do SSC: o morto espera, a Fada revive

Decisão do usuário. Antes, `MorteNaCave` em qualquer bloco ia a `_parar_de_vez` e
um morto no SSC derrubava a função da conta (e o time esperava por ela). Agora, em
AT_SSC, o `_do_at_ssc` captura a exceção e chama `MorteNoSsc._morreu_no_ssc`
(`hollow/fluxo.py`, `MorteNoSsc`); fora do SSC e no LW tudo continua como estava.

- **Onde o morto dorme:** na captura DENTRO de `_do_at_ssc`, e não no
  `_guard_da_cave` nem no `conferir()`. O bloco de luta (`_cave`) abandonado não
  deixa estado: o que vem depois dele em `_do_at_ssc` (fechar a run, contar, DECIDIR)
  é o que o morto precisa fazer quando o Hollow cai, e a captura devolve o controle
  exatamente ali. Esperar dentro do `conferir()` travaria quem o chama (fada em
  `curar_como_fada`, `matar_chefe`) sem poder abandonar o bloco.
- **Hollow vivo, morto no chão, sem clique** (regra do jogo: o "Ok" comum e o
  Jackstraw revivem no INÍCIO da cave; só a Fada põe no pé dela, perto, e o morto
  conta para a quest se estiver perto quando o chefe morre). Só o convite da Fada é
  aceito. De pé de novo (Fada ou os ~5 min do jogo) ele continua calado: lutar de
  volta não foi pedido e não foi medido.
- **O sinal "o Hollow morreu":** `PROP_HOLLOW_MORTO`, publicada por quem sai do
  `matar_chefe(BOSS_HOLLOW)` (as duas ramas que lutam, kite ou não); o morto lê a
  prop de qualquer membro. Zerada, junto com `PROP_TODOS_MORTOS`, no começo de cada
  AT_SSC. Não publica quem não lutou (Fada que só cura, personagem fraco).
- **Hollow morto:** o morto revive por `ok_da_caixa_de_reviver(aceitar_saddle=True)`
  (Saddle > Jackstraw > "Ok" comum), depois do convite da Fada. Com Fada viva no
  time (não a líder) espera o convite até 60 s (regra do usuário). A reserva às cegas
  (`coords.revive_ok`) só vale depois do chefe morto.
- **Todos mortos:** eu + cada outro na cave (`ctx_of(...).memory.hp()` em duas
  leituras, `morte_confirmada`; conta caída não conta como morta; "só LW" fica de
  fora). Com o chefe vivo, revive sem reserva e para a função na cave
  (`_parar_de_vez`). A decisão vai para `PROP_TODOS_MORTOS` ANTES de reviver: quem
  revive e para primeiro sai do grupo e os outros não veriam mais o morto.
- **A líder morta antes do "go"** cumpre o papel dela dentro da espera do morto
  (libera a Fada, espera os vivos, dá o "go"), e ao fim libera a curandeira e o
  fraco que ela perdeu. A líder também deixa de esperar o HP e o "ready" de quem
  está morto (`set_away` enquanto dura a cave, devolvido no `finally`). Sem isso o
  time vivo esperava o morto para sempre.
- **A Fada revive** (`CombateHollow.reviver_aliado`): retrato do morto, tecla
  `revive_skill`, espera o `hp` DA CONTA dele subir (memória, não a lista de
  entidades, onde o morto não foi medido). Contrato de `bot/fada_reviver`: 3 toques
  em 10 s, 8 s de feitiço. Mana mínima 1168 (medida, REGRAS-DO-JOGO).
- **Reprovado:** reusar `CicloDaMorte`/`FadaDoTime` (acoplados ao mural e ao APP).
- **Não medido** (precisa de teste ao vivo): que o jogo mostre o convite da Fada ao
  morto dentro do SSC; o teto de 120 s do reviver sozinho (`TETO_DE_REVIVER_SOZINHO`);
  se a quest do morto revivido pelo "Ok" é entregue ou o `quest()` do MDV falha;
  a Fada vendo o slot do morto no painel.

## 23/11/2026 02:05 — Nome do lugar preso em "Stone City" no MDV

A conta01, no MDV em (1447, 1345), leu `location()` = "Stone City"; a largada foi
pelo bloco de Stone e o Hollow tentou andar 2.200 u até o Panda (3 falhas e
parou). `core/stone_city.nome_desmentido_pela_posicao`: o nome "Stone City" a
mais de 600 u da Fay de Stone é descartado (vale para BC, HH e o retorno à
cidade). Na largada do Hollow (`fluxo.lugar_conferido`), o nome desmentido vira
MDV a até 300 u do Mystic Believer, ou "lugar desconhecido", que volta a Stone
pelo token ou pela pedra. Os dois raios não são bordas medidas.

**Revisão de 23/11/2026, quest por conta e time no SSC (corrigido no mesmo dia):**
- A líder SOLO que larga de Clear Water Dam monta o time com a conta de reset
  antes da porta do SSC (sem time o pedido de entrada não passa).
- A conta só vai como ajudante com o limite do dia CONFIRMADO (jogo ou reserva),
  e `_ajudante` relê o limite a cada consulta: o dia novo o desfaz sozinho. Quest
  que não entrou por outra falha tenta de novo na próxima run.
- O teto do convite na porta (900 s, não medido) não derruba mais a run: loga e
  segue; o reconvite de dentro do SSC resolve.
- Na barreira do SSC, quem foi visto dentro fica dentro até o fim dela (um mob
  pode empurrar o membro para fora do raio do ponto de entrada).
- O destino (`stone`/`direto`) volta a "pendente" no fim de cada run.
- O aviso de ajudante não tem fechamento por Esc nem clique fora
  (`ModalConfirmar`): só os dois botões respondem.
pelo token ou pela pedra. Os dois raios não são bordas medidas.

**Revisão de 23/11/2026 (corrigido no mesmo dia):**
- O aviso "o Hollow morreu" só sai quando o `matar_chefe` confirma a morte (alvo
  do Hollow com HP 0, ou ele fora da lista de entidades). Mira perdida com o chefe
  vivo não avisa: o morto clicaria o "Ok" e perderia a quest.
- As marcas `hollowDead`/`teamDead` são instantes (`time.time()`); vale só a
  publicada depois de a conta entrar no SSC nesta run. Marca velha de outra conta
  não dispara o reviver.
- `_ponto_da_cave` e os mortos dispensados zeram no começo de cada run no SSC: a
  líder morta no `toHollow` dá o "go" de novo.
- O teto para reviver conta desde a morte e cobre a contagem do jogo (~5 min):
  330 s, não medido. Era 120 s e desligaria a conta por uma espera normal.
- A líder morta, ao ver o Hollow morto, libera a Fada antes de esperar o convite
  (a Fada só sai do laço de cura pelo PRONTO dela).
- Revivido com o Hollow vivo volta a lutar (`matar_chefe`), em vez de esperar
  parado.
- "Morto" na dispensa da líder e na espera do HP do membro: duas leituras
  (`morte_confirmada`), não uma.
- A Fada avisa "sem mana" e "nick não casa" uma vez por morto.

## 23/11/2026 19:00–19:18 — Teste solo na conta01 (código do main 2b93f1c + 848a690)

Visto no log de dev:
- Secret Cemetery -> MDV em 23,6 s (Guild Token, Panda e teleporte por comando).
- Quest 2791 pega pela memória a 14,2 u do Mystic Believer, confirmada em 1 s,
  sem a rota nem o ajuste; contagem do dia lida do jogo: 0/3. Etapa do MDV:
  26,6 s (antes 31–42 s).
- 19:05: com a quest recém-sumida da lista, a janela abriu e o botão Aceitar
  foi apertado duas vezes sem a quest entrar; o clique de reserva também não
  pegou. A conta NÃO virou ajudante (limite não confirmado): a run seguiu sem a
  quest. Descartado pelo usuário: o jogo não bloqueia o re-aceite. Causa no bot:
  o `Hide` deixa o `TaskID` 2791 na `frmTaskEx` escondida; no 2º aceite do mesmo
  cliente a espera "viu" a janela em 0,5 s (a real abre em 0,8 s) e o botão saiu
  antes dela. Igual às 02:17 (2º aceite no cliente). Correção: a janela só conta
  com `getVisible()`. A reserva por clique lê a `edtTest`, que também fica velha.
  Provado às 21:56 no mesmo cliente (PID 29332, 2791 já aceita e abandonada
  nele): janela visível 0,83 s depois de chegar, quest confirmada em 1,2 s.
- Entrada no SSC pela memória (fila de ~8 min). Ponto de entrada medido
  (1507, -1479); `location()` lá dentro leu "Bewitcher Cave" (nome preso). A
  barreira passou a usar o ponto medido (02724b3).
- Morte solo: "o time todo morreu", reviveu em 4 s pela ordem, sem clique às
  cegas, e parou dentro da cave com o aviso na tela.
- Ajudante (`pegar_quests` desligado): de dentro do SSC a Clear Water Dam em
  18,5 s pela Fay de Stone, sem MDV.

Sem teste (precisa de time ou de matar o Hollow): a entrega e a contagem
subindo, a Fada revivendo, a barreira com membros, a líder morta, o revivido
voltando a lutar.

24/11/2026, depois do log do Bob (Assassin só com ataque básico, fada sem curar no chefe): toda luta do Hollow (limpeza, chefe, cura da fada) agora força a barra na página 1, como o BC antes de toda luta, e loga uma linha no começo (classe, ataques, AoE, cura, passiva do Assassin) e outra no fim (teclas que o jogo recebeu, minha vida mínima, e de cada companheiro a vida mínima, a distância e quantas amostras ele ficou fora da lista de entidades). `bot/registro_de_luta.py` + `hollow/fluxo.CombateHollowRegistrado`. Hipótese aberta, não medida: o Hollow aperta as teclas com hold=0 (porte do FaustoBot), e o resto do bot segura 50–100 ms; num PC a 30 ms por quadro a skill pode não sair.

25/11/2026, log do Bob (00:07:54): as duas contas entraram no SSC e pararam no mesmo ponto (1507, -1479), mas location() leu [Jail of Screw Bay] nas duas, o nome preso da área da porta. A barreira vetava pelo nome (Jail of Screw Bay é de Clear Water Dam) e a líder esperou a fada que já estava dentro. Depois, religado ali dentro (00:10:04), a largada leu o mesmo nome, foi AT_CLEAR, a rota da porta saiu de dentro da cave e a fada morreu. Agora a barreira (`time_hollow.leitura_de_dentro`) decide só pela posição, e a largada (`fluxo.lugar_conferido`) troca o nome pela entrada do SSC quando a posição está no ponto de nascer; com a quest, vai a AT_SSC.

25/11/2026, log do Bob (15:30, Assassin conta18, ataques ['3', 'Z']): o personagem seguia só no ataque básico. A volta de ataque do Hollow (porte do `AttackRound` do FaustoBot) aperta UMA tecla por volta no Monk e no Assassin, escolhida pelo Break Point / pela passiva: casa 1 acumula, casa 2 gasta. A passiva ficou presa em "gastar" e saiu Z 242x contra 3 51x na luta do chefe (Z 61x, 3 6x na limpeza). A regra presume que a casa 2 é a skill que consome a passiva; com outra tecla ali, a passiva nunca sai do lugar. Além disso a tecla saía com hold=0, e a BC, que funciona no PC do Bob, segura `TEMPO_SEGURANDO_A_TECLA`. Os dois viraram interruptor desligado em `hollow/combate.py` (`ESCOLHER_A_TECLA_PELA_CLASSE`, `SOLTAR_A_TECLA_NA_HORA`): o Hollow aperta a lista inteira por volta, segurando como a BC. A rotação por classe continua desejada pelo usuário, mas só volta depois de provada no jogo (a skill tem de sair; conferir pela linha "LUTA ... acabou" com as teclas por skill).

25/11/2026, regra do jogo dita pelo usuário (docs/REGRAS-DO-JOGO.md): a passiva do Assassin conta as skills; a 3ª, a 6ª e a 9ª saem com +50%, +75% e +100% de dano, e a conta volta a zero. Isso confirma a ideia do FaustoBot (passiva em 2, 5 ou 8 = a próxima skill é a com buff, então vai a mais forte, a casa 2). O defeito do log do Bob é outro: a casa 2 apertada não FEZ a passiva andar (Z em recarga, ou Z não é skill), e o bot repetiu Z para sempre com a passiva parada em "gastar". `ESCOLHER_A_TECLA_PELA_CLASSE` fica desligado até a rotação do Sin ter saída para esse caso, provada no jogo.

25/11/2026, a saída (usuário): o Z do Bob é a Break Soul, que não conta para a passiva, e ele só cadastrou uma skill de verdade (3). Cada um cadastra de um jeito, então a regra não pode confiar na casa 2. `bot/rotacao_do_assassin.py` (`ROTACAO_DO_ASSASSIN = True`): na tela, casa 1 = "Ataque fraco" e casa 2 = "Ataque forte" (só na aba Hollow; a aba Teclas da BC não muda). Passiva em 2/5/8 tenta forte, fraco, 3, 4; fora disso fraco, 3, 4 e o forte por último. A PROVA de que a skill saiu é a passiva mudar (teto `TETO_DA_PASSIVA_ANDAR` 0,4 s, não medido, sai no instante da mudança); não mudou, a vez passa para a próxima tecla e o log avisa uma vez por tecla ("Assassin: a tecla 'Z' não fez a passiva andar"). Sem alvo vivo, só a primeira tecla, sem esperar. O Monk continua na lista inteira (`MONK_PELO_BREAK_POINT = False`): o usuário não sabe como o Break Point funciona. A tecla segura como a BC (`SOLTAR_A_TECLA_NA_HORA = False`). Conferir no log do Bob: o aviso do Z uma vez, e na linha "LUTA ... acabou" o 3 bem acima do Z.

26/11/2026, LW que refazia Stone -> MDV com a quest na mão (Bob; reproduzido na conta02 às 18:05): o LW retomava só pela etapa gravada, e ligar a função zera a etapa. Na porta do LW, ou dentro da cave com a quest 2790, ele voltava a Stone pelo Guild Token e ia ao MDV buscar a quest de novo. `hollow/andador.etapa_do_lw`, chamada no `_do_lw_start` e no `_entrar_no_lw`: com a etapa abaixo de 7 E a quest na lista, vale o lugar. Dentro da cave do LW (nome `core/cave_ids.MAPA_DA_HH_E_DO_LW` com X e Y positivos; o mapa é o mesmo da HH) vai a LW_AT_LW. Perto da chegada de Laurel ou da rota toLw (`RAIO_DE_LAUREL` 80, NÃO medido) vai a LW_AT_LAUREL. Em Stone City (nome conferido pela posição) vai a LW_STONE_LAUREL. Em qualquer outro lugar volta a Stone (LW_AT_STONE). Etapa 7 ou mais é do próprio LW e não muda: com o chefe morto e a entrega pendente, a quest continua na lista. A primeira rodada da conta02 (17:55) provou o caminho inteiro do zero até o chefe; o `traffic:Station?from=32&to=15` falhou porque o interact saiu a 20 u da Fay (diálogo não abriu), e o clique de reserva levou a Laurel. O to=15 continua sem medição.

28/11/2026, rotas toSSC e toHollow travadas em todos os nós (usuário vendo conta01 e conta12): cada clique gravado no minimapa andava só 62% do previsto (58 m previstos, 36 m andados, a mesma razão em todos os nós das duas rotas e nas duas contas). Os cliques foram gravados com o minimapa em zoom out máximo, mas o `zoom_do_minimapa.padronizar` do Navigator (fase `fay_de_stone`, 22:20:28) voltava o zoom ao nível do meio depois do zoom out do Hollow. Todo nó falhava a 6-26 m e o ajuste parava o personagem. Correção: `Andador._andar_a_rota` refaz o zoom out quando `zoom_do_minimapa.no_padrao` diz que o padronizador foi o último a mexer. Medido na run seguinte (22:33, toHollow): sobrou só o nó 1 a 1 m, com 3-4 s de ajuste; nó intermediário a até `TOLERANCIA_DA_ROTA` passou a contar como alcançado. A porta do SSC tenta antes o caminho do jogo (`Andador.chegar_ao_fim`, AutoWalk direto ao fim da toSSC) e a rota gravada é a reserva; ainda sem medição.

28/11/2026, conta fraca na rota toHollow (usuário: "as contas fracas nunca podem ser a que vão na frente, sempre as fortes, e caso comece a ficar para trás ela espera a conta fraca"). A fada conta12 (montaria lenta) travou no nó 10/12 e morreu às 22:43 enquanto a conta01 já limpava. Antes, só o membro esperava a líder abrir 12 m (`FollowLeader`, lendo a líder na lista de entidades, que o F12 esvazia), e a líder nunca esperava ninguém. Agora `hollow/andador.na_fila`: a fraca segue a forte mais perto a 12 m, a forte espera a fraca além de 25 m, posição pela memória de cada conta. 25 m e o teto de 30 s NÃO medidos. Opções descartadas: líder andar sem montaria (perde a run toda, causa não provada); sincronia na porta do SSC (o usuário confirmou que a entrada é segura).

28/11/2026 23:11, fada presa dentro do SSC depois do bot reabrir (recarga ao vivo no ponto seguro, logo depois do Hollow morrer): a conta01, sem a quest, voltou a Stone pelo Guild Token; a conta12, com a quest, leu "Jail of Screw Bay" (nome preso dentro do SSC, que é a área da porta, de fora) e a largada a mandou para AT_CLEAR: rota toSSC a 1355 m, 5 tentativas, ~50 s parada até desistir. `lugar_conferido` agora trata como desmentido o nome lido em posição de dentro do SSC (`mapa_hollow.dentro_do_ssc`: a até 80 m da rota toHollow, NÃO medido); lugar desconhecido volta a Stone (FAY_DE_STONE com a quest, HOLLOW_START sem). O ponto de nascer continua sendo a "entrada do SSC".

28/11/2026, conta fraca na limpeza (usuário: "ela não vai fazer nada no waypoint de limpar os mobs, logo antes do Hollow, e caso for fada ela só vai curar quando as contas fracas saírem de batalha [...] logo antes da equipe começar a atacar ela pode curar para que os aliados fiquem full life"). Medido antes: a fada só-cura curava durante a limpeza e morreu às 23:16:41, 11 s depois do "espero 5 s antes de curar". Agora a líder publica `limpezaFeita` ("0" ao chegar no SSC, antes da rota; "1" ao fim da limpeza, num `finally`: líder morta na limpeza também solta a fraca) e a fraca espera esse "1" com nenhuma fraca em batalha (o "ready" da líder também solta); a fada fraca cura só a partir daí. A líder vai sempre na frente na rota, então o "0" dela sai antes de a fraca chegar.

29/11/2026, fada longe do tanque no chefe (log do Bob, conta03 curando BoBbYzI/conta18): o `_curar_os_membros` pulava o companheiro fora da lista de entidades da Fada (`if not perto: continue`) e ela ficava parada no `hollowSafe`. A conta da luta mostra isso: nas lutas boas, "não visto 0" e a vida mínima do tanque em 90%; nas ruins, "não visto" 34/240, 175/396, 105/234 e 61/204, com o tanque caindo a 61%, 49% (morreu às 28/11 15:08:25), 26% e 50%. Visto, ele estava a 13-22 u. O Bob andou com a Fada na mão e ela voltou a curar: com o aliado à vista, a própria cura do jogo leva a Fada até o alcance máximo. Agora (`bot/fada_perto_do_aliado.chegar_perto`) ela anda pelo minimapa na direção da posição do companheiro, lida da memória da conta dele, até ele entrar na lista. Para no ponto do trecho que não chega mais perto do Hollow do que min(16 u, a distância em que ela já estava). O 16 é o `DISTANCIA_DO_KITE` do FaustoBot, não o raio medido do AoE, e o min existe porque o `hollowSafe` já fica a ~14 u do `hollowFight`. O Hollow vem da lista da Fada, depois da do companheiro, e na falta das duas do `hollowFight`. Ela desiste pelo "ready", pela vida abaixo do `hollow_safe_hp` ou pelo `TETO_DE_CHEGAR_PERTO` (8 s, a medir). Conta de outro PC não tem posição: segue pulada, como antes. O outro caso que o Bob descreveu (cura apertada sem efeito com o aliado à vista) não aparece no log, então `VigiaDaCura` só registra "cura em [X] sem efeito há N s" e não anda, porque um falso positivo puxaria a Fada para dentro do AoE. A prova é a próxima run do Bob: "não visto" perto de 0 e a vida mínima do tanque de volta aos 90%, e as linhas "Fada: [X] fora de vista; indo de ...".

30/11/2026, casas livres antes de sair de Stone (usuário: "ao startar a função Hollow veja se tem pelo menos 5 slots vazios, caso não tiver tem que fazer a venda no Rich como em BC [...] com mesmo slot inicial"). `preparo_em_stone` lê `core/bolsa_pela_memoria.vagas_na_bolsa` (soma `linhas*colunas - ocupadas` das bolsas que não são a aba Quest nem Expand Bag Expired/não ativada; medida em 11 contas, `docs/LUA-DO-CLIENTE.md`) e, com menos de `MINIMO_DE_VAGAS` (5), vai ao Rich Man e vende pela memória com o `bc.vendor.sell_start_slot` da conta, o mesmo `bot/venda_pela_memoria.vender` da BC. Roda a cada passagem pelo preparo em Stone (largada e voltas), antes da compra do Return Charm. "Não sei" não vende. Sem reserva por clique: venda pela memória falhou ou não liberou as 5 casas = WARNING "casas livres X -> Y" e o Hollow segue. Ainda NÃO provado ao vivo com conta abaixo de 5 casas.

30/11/2026, a forte mais perto da fraca na toHollow (usuário: "a conta forte tem que ficar mais perto da conta fraca em Hollow [...] a ideia da conta fraca é ela não tomar dano em momento nenhum"). Medido no log: a forte só conferia a fraca no começo de cada nó e esperava acima de 25 m; a fraca chegou a 34 m e caiu a 31% e 34% de vida em duas de três runs. Agora `FRACA_LONGE_DEMAIS` = 15 (acima dos 12 da `DISTANCIA_DA_FRENTE`, senão as duas se esperam) e a forte confere também no meio do trecho (`Andador.fraca_longe`, posto pelo `na_fila`): passou, para onde está, espera até `TETO_DA_FILA` e termina o nó por clique relativo. O 15 NÃO foi medido: a prova é a vida mínima da fraca na próxima run e as linhas "paro e espero no meio do trecho".

30/11/2026, a volta extra da líder (só entregar a quest) vai sem o time. Medido no log: a Fada (conta12, `hollow_run_times` 3, sem quest para entregar) terminou depois da 3ª run, e a conta01, com a quest, começou a 4ª volta e ficou em Stone City em "Waiting for: [conta12]". Decisão do usuário: a Fada é dispensada. Na volta extra (`_run >= hollow_run_times`), `_do_hollow_start` faz só o `_preparar_em_stone`, sem o GetReady nem o time, e a líder vai sozinha ao MDV entregar.

04/12/2026, nome do lugar preso em "Moon Dragon Village" em Stone City. Ao vivo: o Guild Token pousou a conta01 em (241, -477) com `location()` = 'Moon Dragon Village'; a largada foi `AT_MDV`, a rota `mysticBeliever` não saiu do lugar (nó a 2.262 u) e o Hollow parou em 3 falhas. É o inverso de 23/11 (nome "Stone City" fora da cidade). `mapa_hollow.lugar_lido` (chamado pela `LargadaDoHollow._lugar_de_largada`) pergunta a zona ao JOGO (`caminho_do_jogo.zona_atual`, a mesma da HH e do retorno à cidade) e, quando ela diz Stone City, vale ela; nas outras zonas segue o nome da memória com o `lugar_conferido` de sempre (nomes de zona do jogo e da memória não foram comparados fora de Stone City). Ainda NÃO provado ao vivo.

04/12/2026, membro que larga DENTRO do SSC aceita o convite enquanto espera. Ao vivo: a conta12 reabriu no ponto de nascer do SSC, largou direto em `AT_SSC` e ficou no `get_ready` de "dentro do SSC" só conferindo o combate; a conta01 convidou 4 vezes de Clear Water Dam ("'Tsuki69' não aceitou em 4s") e desistiu. O `_garantir_o_time` (que aceita) só roda em quem passa pela porta. Agora o `on_wait` do membro nessa barreira também chama `aceitar_um_passo` (no time da líder ele volta na hora), a cada `PASSO_DO_MEMBRO` (1 s). Ainda NÃO provado ao vivo.

04/12/2026, nome do lugar preso em "Ancient Catacomb" na rota da porta do SSC. Ao vivo (22:42:46): a conta12 em (2401, -412), a 10 u da porta do SSC (2397, -403), lia `location()` = 'Ancient Catacomb'; a largada foi `FAY_DE_STONE` e gastou o Guild Token. `mapa_hollow.lugar_lido` agora, fora de Stone City, confere a posição: a até `RAIO_DENTRO_DO_SSC` (80 u, NÃO medido) de um nó da rota `toSSC` e com nome que não é de Clear Water Dam, vale "Jail of Screw Bay" (Clear Water Dam): com a quest, `AT_CLEAR`, sem Guild Token. O log da correção traz a zona do jogo (`zona_atual`), para medir se ela sozinha já resolveria. Ainda NÃO provado ao vivo.


04/12/2026, Soul Bell pelo Hero Badge e busca em Stone City. Ao vivo: a conta01 chegou a Stone com 0 Soul Bell e 37 Courage Badge; o antigo `_tem_soul_bell` lia "pouca coragem" como "já tenho", pulou a troca, e a entrega da quest em MDV falhou ("NÃO confirmada") por falta da Soul Bell. Agora `bot/soul_bell.py` (fora do `hollow/`, no teto de linhas e de módulos): sem Soul Bell e com menos de 90 Courage Badge, troca 1 Hero Badge (um por vez, usuário: 200 dão para 2) no Courage Herald, quest 2612 só pela memória, e depois a coragem no Courage Merchant. Em MDV, com a quest para entregar, `exchange_sb` ligado e 0 Soul Bell LIDA (`None` não conta), a conta vai a Stone pela Transport Fay (57->56) e volta pelo Panda, sem Guild Token, e entrega. Sem Soul Bell, sem Hero Badge e com menos de 90 de coragem, o Hollow para com o motivo na tela. PROVADO ao vivo em Stone (conta01, 23:16:49-23:17:17): bolsa 0 Soul Bell / 37 Courage / 4 Hero; quest 2612 pega e entregue (confirmadas), Courage 37 -> 237; quest 2809 pega e entregue, Soul Bell 1; HOLLOW_START em 15,3 s; em MDV a 2791 entregue (confirmada) e a próxima pega. O interact no Herald foi feito de (233, -511). A ida a Stone a partir de MDV (`buscar_em_stone`) e a parada sem saída ainda NÃO provadas ao vivo.

05/12/2026, resgate da fraca: parada na entrada até a líder pisar nela. Ao vivo (04/12/2026, 23:21-23:22): a conta12 morreu perto da limpeza, reviveu na entrada do SSC (1502, -1479) e refez a rota SOZINHA enquanto a conta01 voltava; morreu de novo no nó 3 e de novo ao chegar. Regra do usuário: a fraca revivida fica parada onde reviveu; a líder volta a rota inteira e, sem achá-la no caminho, vai à coordenada EXATA da entrada (1507, -1479, tolerância de 5 u); aí marca `juntas:<fraca>` na `PROP_RESGATE`, e as duas, montadas, refazem a rota na fila de sempre. A marca, e não a posição, solta a fraca: a revisão mostrou que a líder pisa na entrada e já sai, e a leitura a cada 0,5 s podia perder a passagem. Também da revisão: da entrada ao 1º nó da `toHollow` são 63 u, acima do alcance do clique de minimapa (61 u), e o avanço pulava o nó 0; cada perna do resgate agora anda em trechos de 50 u (`fila_da_rota._ir_ate`). Revivida no meio da rota (Fada, Saddle), a líder para perto dela, como antes. NÃO provado ao vivo.

06/12/2026, líder morta na limpeza com um damage só (conta01 + Fada conta12, 21:58). A conta01 morreu no fim da limpeza; a líder morta liberava a Fada (`_papel_da_lider`), que saiu do laço de cura sem reviver ninguém; o usuário reviveu à mão, a conta01 foi direto ao chefe com os mobs resetados, apertou TAB 100 vezes sem achar o Hollow e fechou a run como feita (22:00:09). Regra do jogo dita pelo usuário: todos os damages mortos resetam os mobs, e "a fada revive, a conta forte vai até o waypoint anterior e volta para o waypoint de limpeza, aí continua normalmente". `fila_da_rota.repuxar_a_limpeza`, chamada pelo `rota_e_cave` quando a morte sai de DENTRO do `_cave` da líder com `_ponto_da_cave == 0` (a Fada ainda não foi solta) e Fada viva: não passa pelo `_morto_ate_o_fim` (a Fada fica no laço de cura, que revive), espera o reviver (`_reviver_na_cave`, convite da Fada; passados 60 s, Saddle/Jackstraw/"Ok"), anda montada ao nó anterior da `toHollow` e volta ao último, e roda o `_cave` de novo do começo (limpeza, descanso, HP do time, "go", chefe). Revivida longe (o "Ok" leva ao começo da cave), refaz a rota inteira. Mora em `bot/` porque o pacote `hollow/` está no teto de linhas. Mesma tarefa, regra do aggro dita pelo usuário: a Fada fraca não pode curar quem está puxando ou limpando, senão os mobs viram nela. A líder grava `limpezaFeita` = "0" depois de revivida, e o laço de cura da Fada fraca (`curar_como_fada`, fora do chefe) só revive enquanto a marca está em "0"; o `_cave` refeito grava o "1". Teto de `REPUXADAS_POR_RUN` = 2 (não medido); passado ele, ou com a morte no caminho da repuxada, vale o morto de sempre, e a marca volta a "1". Sem teste ao vivo ainda. Fica de fora: a morte na luta do chefe (ponto 2) e o damage que não é líder, que seguem o morto de sempre. Com dois damages, a morte só da líder também repuxa, mesmo sem reset (inofensivo: a limpeza acha o que houver).

10/12/2026, escolta forte/fraca a 4 u e a toHollow refeita (usuário: a fraca continuava morrendo no caminho, a distância não era justa e os poucos nós davam pausas). Causa no código: o andador clicava o nó gravado e esperava o personagem PARAR nele (tolerância 0) antes do seguinte, e a fila segurava a fraca parada no começo de cada nó até a forte abrir 12 m. Mudou: `bot/corrida_na_rota` anda os nós com clique relativo à posição atual e clica o seguinte a 3 u do atual, sem parar; a escolta (fraca segura a menos de 4 u da forte; forte segura com a fraca a mais de 7 u e solta a 5 u) é lida a cada passo. A rota nova saiu da grade de colisão do SSC (cena 15, `maps/sfb08` do data.evp; o bloco `sfb08_002000.blb` não abre e fica de fora, longe da rota; o y dos blocos tem sinal, como o x): A* com custo crescente a menos de 10 u da parede (usuário: parede dá lag e rollback), cantos cortados só com visada a 6 u da parede, um nó a cada <= 7 u: 58 nós, 381 u (a antiga: 12 nós, 390 u), folga mínima de 5 u nos nós novos (a antiga tinha nós a 4 u). Os 12 nós antigos caíram todos em célula andável da grade, o que confere a orientação. NÃO medidos: os 3 u de antecipação, os 7/5 u da forte e o 0,6 s sem andar antes de clicar de novo. A medir ao vivo: a distância forte-fraca na linha `Rota toHollow: corrida feita` e nas leituras de posição.

10/12/2026, a Fada morta no Hollow Demon Ghost com o chefe no meio (usuário). Log de 09/12/2026: a conta01 começou a luta às 20:10:22, a conta12 entrou em `cura no chefe` às 20:10:25 e morreu às 20:10:36 (11 s, 49 curas, vida mínima 1,5%, a 14 u da conta01). O log não tinha a posição do chefe; o "chefe no meio" é o que o usuário viu na tela. Antes, cada um ia ao ponto fixo (`hollowFight` 1458,-1361; a Fada no `hollowSafe` 1447,-1370) e só o kite olhava o chefe. Agora `bot/formacao_no_chefe` olha a cada 0,8 s: o atacante com o chefe mais perto da Fada do que ele (por mais de 1 u; colado no atacante não conta) vai para o lado dela, a até 10 u dela; a Fada com o chefe mais perto dela que o centro do time recua 5 u na linha do chefe, sem passar de 22 u do centro (26 u é o alcance medido da cura). Reprovado na simulação antes do commit: a Fada ir direto ao ponto do outro lado do time a fazia cruzar pelo chefe; e a margem de +2 u fazia o atacante e a Fada andarem sem parar com o chefe colado no atacante. NÃO medidos: 10 u, 5 u, 1 u e os 0,8 s. A medir ao vivo: a linha `Formação no chefe: ... o chefe chegou a N u da Fada`. O `_kite` saiu do `combate.py` para o mesmo módulo (falta de linhas), sem mudar o que faz.

10/12/2026, a Fada passiva na entrada do SSC (usuário). Antes, na entrada cada conta só descansava a própria vida (`curar_e_esperar_o_time`), montava e andava a rota; a Fada não olhava o time até o fim da limpeza. Agora, antes de cada nó da toHollow, `bot/fada_na_cave` olha a vida de todos pela memória de cada conta: no nó 0 com o HP seguro como limite, depois com 80%. Abaixo, ela desce, cura com a cura de sempre do Hollow e monta de novo. NÃO medidos: os 80% e o teto de 45 s. Só a toHollow (a rota do LW não passa pelo `na_rota`).

10/12/2026, a conta01 parada na entrada do LW (usuário). Log de 09/12/2026: a conta12 (Fada, só Hollow) acabou às 20:35:27 ("Hollow concluído") e às 20:39:57 voltou ao APP; a conta01 entrou no LW às 20:38:34 e às 20:38:37 ficou em "Time: esperando todo mundo chegar na etapa 10." até o usuário desligar e religar o Hollow (20:41:19). Causa: a rotina já tirava do convite a emprestada que saiu (`_ativos`), mas a barreira do coordenador (`_active`) só conhecia o `set_away` e seguia esperando por ela; e o time continuava com a Fada, porque o solo só remontava com o time vazio. Correção: `_ativos()` tira, nos estados `LW_*`, quem tem `lwRun` = "0", e entrega a lista ao coordenador (`so_esperar` recebe o próprio `_ativos` e o pergunta a cada conferência, sem tocar no `set_away` do Stone e do só-LW; a 1ª versão guardava a lista da última chamada e deixava o só-LW fora da porta do LW); a líder sozinha remonta com a conta de reset sempre que o time tem alguém além dela e do reset (time existente com os nomes sem leitura: "não sei", o time fica) (pedido do usuário no mesmo dia: "manda team para a conta reset e não para a fada, pois ela não vai fazer LW").

10/12/2026, Hollow e LW na mesma ida na última run (usuário: "Pegar a Quest do Hollow e a Quest do LW juntas na mesma interação com o NPC no MDV. Após matar o Boss do Hollow, usar o Return Charm e ir direto para a LW. Ao terminar a LW, retornar uma única vez ao MDV e entregar ambas as quests"; confirmou que o jogo deixa segurar as duas). Antes: depois do último chefe, uma volta a mais só para entregar o Hollow no MDV (`HOLLOW_START` "extra"), depois a quest do LW no mesmo MDV, Return Charm, Laurel, LW e outra volta ao MDV para entregar o LW. Agora (`bot/quests_do_dia`): `pegar_o_lw_junto` no `_pegar_a_proxima_quest` da última run; `direto_ao_lw` no fim do `_do_at_ssc` marca o Hollow como feito quando a quest do LW está na lista, e o `_do_decidir` cai no `_entrar_no_lw`, cuja `etapa_do_lw` já punha a etapa pelo lugar (do SSC: `LW_AT_STONE`, retorno pelo item); `entregar_o_hollow_junto` no `LW_TURN_IN`. A entrega do Hollow virou uma função só (`entregar_o_hollow`), usada também no MDV normal; o `fluxo._contar_a_entrega` saiu. Reabrir o bot no meio volta ao caminho de antes (o `_hollow_feito` não é gravado): o Hollow entregue no MDV e o LW em seguida, as duas quests entregues do mesmo jeito.

10/12/2026, Hollow fora das estatísticas e o selo na lista de contas (usuário: "Remove Hollow e LW da contagem nas estatisticas entao elas nao vão contar como uma RUN, e coloca um selo bem pequeno na lista de contas dizendo quantos Hollows foram feitos nessa conta, e caso nao tenha feito um selo negativo (...) só coloca esse selo para contas com personagens acima do lvl75 e que nao esteja rodando APP"). O Hollow abria e fechava run como a BC (`stats.begin_run`, `fechar_run`, `runs_completed`); agora fica atrás do interruptor `quests_do_dia.HOLLOW_CONTA_COMO_RUN`. O Hollow não tem vigia de "tempo sem fechar run" (`TETO_SEM_FECHAR_RUN` é só da BC e da HH), então nada depende do contador. O selo vem do resumo do gerente: a contagem do dia é a do `HollowConfig` (reserva gravada e sincronizada com o jogo), o nível é lido da memória da conta no ar; por isso só a conta no ar tem selo. A classe CSS é `hollow-do-dia`: `selo-hollow` já é o rádio da função HOLLOW.

10/12/2026, teste ao vivo: a corrida do toHollow travou no nó 1 e a limpeza começou na porta. A porta do SSC fica em (1507,-1479) e o nó 1 em (1444,-1480), 63 u, além dos 61 u que o clique no minimapa alcança; a corrida desistia na hora ("travei tentando chegar no nó 1/58"), o bot achava que já estava no ponto e começava a limpeza ali, com 100 TABs procurando um chefe que estava longe. A run fechava do mesmo jeito, e a conta01 voltou ao MDV para entregar uma quest que não estava completa. Corrigido em `corrida_na_rota.py`: nó além do alcance recebe um clique de 56 u na direção dele (`CLIQUE_NA_DIRECAO`), e o passo seguinte reavalia. Ainda aberto: a run conta e o `turn_in` vai a sim mesmo quando o chefe não morreu.

10/12/2026, cadência da entrada do SSC e do LW (usuário: "as tentativas de SSC e LW estao baixas, deve ser no padrao do resto do sistema, que esta batendo 30 tentativas por segundo"). Medido no log: 15 pedidos/s, volta de 66 ms, metade dela no `nome_do_lugar` pelo Lua (um quadro do cliente) depois de cada pedido. Agora a coordenada (memória, sem custo) é conferida a cada pedido, e o nome do lugar e o `ao_tentar` só a cada `PEDIDOS_POR_CONFERENCIA` = 15 pedidos.

10/12/2026, a run sem o chefe morto não conta (usuário: "precisa sempre garantir que esteja com Soul Bell pois alem de matar o boss Hollow, tem que estar com a Soul Bell no inventario para completar a quest, ai só nesse momento da para fazer a conferencia se a quest esta completa"). Medido na conta01 com 1 Soul Bell: `uiTaskCanFinishTask(2791)` deu `false` com o chefe vivo e `true` logo depois dele morrer. A ordem de antes deixava a líder sem Soul Bell no SSC (o `garantir` parava em 1, e a entrega do MDV a gastava), e aí o jogo diria "não" mesmo com o chefe morto: por isso o `garantir` ganhou `minimo` (2 com entrega pendente). O total do dia não muda, só a troca vem antes. O veredito é da líder e vai por prop com a run e a tentativa na chave, porque o membro (a Fada) não tem a quest e não consegue ler; o rótulo `curado no SSC` ganhou a tentativa, para a marca da tentativa anterior não liberar a líder na hora. Caminho reprovado: sincronizar o `_run` do membro no DECIDIR, que corre contra a líder e diverge na última run.

10/12/2026, bot reaberto no ponto de limpeza voltava a Stone. Ao vivo (15:42): as duas contas em (1424, -1395), com a quest, o nome preso em "Ancient Catacomb"; a largada leu "lugar desconhecido" e mandou as duas a Stone pela pedra de retorno. Desde 28/11/2026 dentro do SSC era "desconhecido" porque a Fada tinha reaberto ali depois do chefe morto. O usuário decidiu o contrário: com a quest, vai ao chefe; não achou o chefe em 10 s, segue (e a conferência da quest decide o resto). A barreira de dentro também passou a aceitar qualquer ponto da `toHollow`, senão a líder esperaria o time "entrar" estando todos na limpeza. Risco aberto: a Fada (ajudante, sempre "com a quest") reaberta dentro com a líder já fora fica na barreira de dentro até a líder voltar.

12/12/2026, um só ponto no Mystic Believer (usuário, print do minimapa "Moon Dragon Village [1363,1431]": "qualquer outra aproximação e waypoint alem desse tem que ser removido, pois tem vezes que ele fica andando e se aproximando do NPC sem necessidade"). Pegar e entregar quest (Hollow e LW) sai SÓ de `PONTOS["questMysticBeliever"]` = (1363, 1431), antes (1364, 1431). A rota `mysticBeliever`, que acabava em (1356, 1437), a 1 u do NPC, saiu: era a reserva de `_quest_no_mystic` quando a quest pela memória falhava, e agora a reserva é `ajustar_ate` no mesmo ponto. `PERTO_DO_PONTO_DA_QUEST` caiu de 5 para 2 u (não medido). Fica de fora: o `interact` do ClientGate ainda manda o JOGO andar até o NPC enquanto a quest sai pela memória; o `PARADA_DEPOIS_DA_QUEST` para o personagem depois. Tirar isso mexe em `bot/dialogo_pela_memoria` (BC, HH, PCP) e precisa de teste ao vivo. Ainda NÃO provado ao vivo.

## 12/12/2026 — Ida ao Panda de MDV pelo 1º nó da rota (`andador.PELO_PRIMEIRO_NO`)

Usuário: *"tem hora que ele faz um caminho bem curto e hora um caminho longo, faça
sempre o menor caminho para chegar no panda"*. Log de 3 dias, 11 idas: saindo do
Courage Merchant (233,-516) o caminho do jogo direto ao fim (286,-501) levava 5 s;
de qualquer outro lugar (Rich Man, chegada do Guild Token (241,-477), do Return
Charm) levava 15-21 s, passando a leste do panda até (301,-514), subindo a
(304,-492) e voltando a oeste (~195 u do Rich Man). A distância não separa os dois
casos: o Guild Token chega a 51 u, o Courage a 54 u.

Medido na Igni001 (a pé, ~5 u/s), 12/12/2026:
- direto do Rich Man (157,-499) ao fim: travou em (304,-495), a 19 u, após 40 s;
- do Rich Man ao 1º nó (286,-517): parou em (286,-516), uma ida só;
- do Courage (233,-512) ao 1º nó: reto pela rua de baixo, 10 s, parou em (286,-516);
- do nó ao fim, ajuste pelo minimapa: 3,3 s (5 e 4 cliques). Uma vez, 97 cliques
  sem andar; repetido em seguida, 3,3 s. No bot, o ajuste falho cai na rota
  gravada, que começa no nó em que a conta já está.

Regra: mais longe do fim que o 1º nó, o caminho do jogo vai só ao 1º nó e o
ajuste fecha o resto. Não usei a grade de colisão (`core/grade_andavel`): ela lê
errado o sinal do y no nome do bloco (`int(s[3:6])` em vez de `s[3]` sinal +
`s[4:6]`), e sem conserto e conferência a grade alimentaria o `retorno_ao_spot`
de todos.

## 12/12/2026 — Fada híbrida no chefe Hollow (`fairy_hybrid`)

Pedido do usuário: a Fada começa atacando e, quando um aliado fica abaixo da barra
"começar a curar", cura esse personagem até 100% e volta a atacar. Desenho:

- Luta como a Fada de dano: sem a marca `healer` (a líder não a espera com o
  "ready" e a formação não a trata como curandeira), ponto de luta, sai do chefe
  pela morte dele. A cura entra por uma linha em `combate.matar_chefe`; a lógica
  mora em `bot/fada_na_cave.curar_no_chefe`, porque os arquivos da `hollow/` estão
  no teto de 800 linhas e o pacote já tem 7 módulos.
- `fairy_heal_only` continua como estava, e a tela troca os dois rádios por três
  (`fadaModo`). Assim o config.json já gravado carrega igual, e "Só cura" vence se
  os dois vierem ligados.
- Só no Hollow: o LW chama `matar_chefe(BOSS_LW)` sem o time, e a híbrida só ataca.

Riscos levantados na revisão adversarial e tratados antes do commit:
- `lista_de_entidades.ler` devolve `[]` quando a leitura falha. Tratar a lista vazia
  como "chefe morto" logo depois da cura daria o aviso falso de "o Hollow morreu", e
  o morto perderia a quest. Por isso a lista vazia vale como vivo.
- Aliado fora do alcance da cura (26 u, medido): a cura do jogo anda até ele e
  levaria a Fada para dentro do AoE. Por isso ela só cura quem está ao alcance.
- Retrato que não pega: a cura sairia no chefe, e a Fada soltaria e remiraria a
  cada volta. Agora ela só cura com a mira conferida, esquece esse aliado por
  `TETO_DO_ESQUECIMENTO_DO_ALIADO` e só remira o chefe se a mira saiu dele.

Valores NÃO medidos: a barra padrão 70%, o teto de 15 s por personagem (10 s no 1º commit; 15 s a pedido do usuário), os 5 s sem
tentar de novo depois do retrato falho e o teto de 0,5 s da mira no retrato. Falta a rodada ao vivo com a conta03 híbrida.

## 13/12/2026 — A Fada híbrida morreu sem vez para se curar

Primeira rodada da híbrida (conta03, personagem `klmjm`, barra 50%; a conta01 de
líder). Pelo log: 18 s depois de começar o chefe ela já estava a 28% no ponto de
luta. Usou as duas vezes que tinha (`VEZES_DA_FADA_NA_PARADA = 2`) para se curar,
28% -> 43% -> 53%, 15 s cada, no teto. Depois curou a líder, 49% -> 56%, também no
teto. Nesses 15 s caiu a 3,29%, mas a regra "ela abaixo da barra larga a cura"
pedia vez e ela não tinha mais nenhuma. Voltou a atacar e morreu em 0,4 s. Sem a
Fada, a conta01 apertou a poção 51 vezes e morreu 53 s depois.

Contramedida: ela não tem mais limite de vezes. Abaixo da barra, larga a cura do
aliado e se cura de novo, e só volta ao chefe acima da barra. O que segue em
aberto, a confirmar ao vivo: no ponto de luta (`hollowFight`) ela toma dano de
corpo a corpo, e a cura dela rendeu pouco, +10 a +15% em 15 s. Se a cura não
vencer o dano, ela vai ficar presa se curando, e a resposta passa a ser a posição
(o `hollowSafe` da "só cura"). Isso não foi mexido sem medição. A conta03 também
está sem tecla de poção de batalha (`battle_hp_potion` vazio, `use_bp_hp` 1).

### 13/12/2026, 23:46 — a híbrida passa a lutar com o kite

Segunda rodada, já sem o limite de vezes: o chefe morreu e as duas viveram, a
Fada com 12% no mínimo e a conta01 com 36%. Mas 20 s depois do começo ela já
estava a 25%, e uma cura dela em si mesma rendeu 25% -> 24% em 15 s. Leitura do
usuário: ela andou até o chefe, e deveria estar com o kite, porque ataca de
longe. A híbrida agora liga o kite sozinha (`fada_na_cave.com_kite`), e a tela
marca e trava a caixa do kite quando a híbrida é escolhida. Durante a cura
(`_encher`, até 15 s) o kite não roda; falta conferir ao vivo se isso basta.
