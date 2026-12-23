# A Fada livre — o ecossistema novo da Fairy (01/12/2026)

Pedido do usuário: *"um ecossistema novo, uma função nova para a Fada, basicamente a
mesma coisa do APP: ela analisa todos do time, que podem não ser ninguém adicionado
no BlazesBot, cura e revive todos, de forma automática; configuração específica, só
aparece nas contas que forem Fada; depois teremos o mesmo para os damages"*.
Decidido num grilling de duas rodadas (Q1 a Q14). Código: `blazesbot/bot/fada_livre/`
(`laco.py` decide e age, `montagem.py` liga ao jogo), `blazesbot/core/time_pelo_jogo.py`
(a leitura do painel), `blazesbot/core/opcoes_da_fada_livre.py` (os números),
`blazesbot/web_fada_livre.py` e `AbaFada.vue` (a tela).

## O que a distingue da Fada do APP

| | Fada do APP (`bot/fada.py`) | Fada livre (`bot/fada_livre/`) |
|---|---|---|
| quem ela atende | quem PEDE no mural (contas do bot) | todo o painel do time do jogo, conta do bot ou não |
| fonte da vida | o que a vítima publica (+ o painel desde `ce13eb14`) | só o painel (`uiTeamGetMemberInfo`) |
| onde fica | ponto inicial; volta se arrastada | sem ponto: ANDA até o aliado e fica ali |
| reviver | só dentro de 26 u, pela morte que a vítima avisa | sem limite de distância; HP 0 por 2 s no painel |
| parar por mortes | sim (`mortes_para_parar`) | não |
| mana | senta quando a fila esvazia | só senta abaixo de 10% e fica até 30% |
| limpeza da bolsa | sim | não |
| convite de time | aceita | não aceita: o time já vem formado |
| função da conta | convocada pelo líder do APP | própria, exclusiva (`settings.fada_livre.enabled`) |

## As regras (do usuário)

- **Quem e quando.** Cura quem está abaixo de "curar abaixo de" (80%), o de MENOR vida
  primeiro, ela inclusive. O crítico (40%) só faz largar a cura em andamento, nunca um
  ferido comum. Cura até "curar até" (100%).
- **Healing Spell é o foco.** A Cure Spell entra no MESMO alvo, a cada ~7,8 s, e nunca
  faz a Fada trocar de alvo ("a vida do aliado pode descer rápido demais para trocar
  de alvo só para a Cure Spell").
- **Em batalha** ela se cura até 100%; com a vida cheia, cura os outros.
- **Morto = HP 0 por 2 s.** O jogo mostra zero de passagem em troca de mapa e respawn.
  Com o "foco em reviver" ligado o morto passa na frente de qualquer ferido; desligado,
  só quando ninguém está abaixo de "curar abaixo de". Até 3 tentativas por morto, 20 s no
  mínimo entre elas.
- **Só reviver** (`somente_reviver`, usuário, 05/12/2026): ligado, ela não cura os outros,
  só revive. Ela se cura sim (usuário, no mesmo dia: a FausTOP "só revive e se cura").
  Mana, pet e a própria morte seguem iguais.
- **Fuga do chefe de AOE** (usuário, 05/12/2026: "a fada NUNCA morrer, sempre estar no
  seguro"; "para reviver tem que estar a uma distância segura"). Copiada da FausTOP no
  Flower Aroma e medida pela sonda `entidades` na conta01 (586 leituras, 3 min). O porquê
  de cada número está no cabeçalho de `fada_livre/fuga.py`. Resumo:
  - Ela fica a ~14 u do centro da arena, no lado oposto ao chefe; a borda é o trilho do lure
    e o chefe passa por ali. Teto `RAIO_MAXIMO` de 16 u: sem ele, no replay, o chefe vinha por
    cima dela na parede (mínimo 9,1 u a 5 u/s).
  - Prevê o chefe por 3 s (velocidade do último segundo). No replay (6,5 / 5 / 4 u/s) o mínimo
    ficou em 20,2 / 18,5 / 18,5 u; a FausTOP ficou a 13,3. Nos dois golpes que tiraram 1/3 da
    FausTOP (16,6 e 23,4 u), a simulada estaria a 30,7 e 27,1 u.
  - Chefe parado = AOE possível (usuário). Parado, a fuga é urgente, mas não proíbe o preparo
    de quem já está longe: ele fica parado 46% do tempo, e proibindo ela só lançaria em 15%
    das leituras (com a regra atual, 56%).
  - Reprovado: a rota do DR Lure como borda (a FausTOP andou fora dela em 140 de 586
    leituras); a arena inteira sem teto; o kite reto do Hollow/CWC (empurra para a parede);
    o caminho preso à área andada sem previsão (mínimo 15 u).
  - Poças do chão (usuário: "dão slow e fica exposta a morte"): ponto em poça não vale, ela
    numa poça = fuga urgente, e o caminho não atravessa outra. Detecção: `core/pocas_do_chao`
    (da sessão Damage). No replay com as poças reais, as leituras dela dentro de poça caíram
    de 15 para 6; o mínimo até o chefe caiu de 19,9 para 15,9 u (a FausTOP: 13,3).
  - Andar: um clique no minimapa por leitura (`zones.coord_para_pixel_do_minimapa`, zoom
    padrão), não `caminho_do_jogo.andar`, que larga a caminhada em batalha.
  - NÃO MEDIDO: o raio do AOE; o alcance do reviver em u; a grade do data.evp da cena
    `sfb056`, que não abre com `core/grade_andavel` (zlib recusa). Pista não usada (2 casos):
    nos dois golpes o campo `v808`/`v80c` do chefe apontou para um endereço fora da lista de
    entidades, que só apareceu ali.
  - LIGA E DESLIGA (usuário, 06/12/2026): caixa "Fugir do Flower Aroma", desligada por padrão.
    Quem já tinha a Fada livre passa a ter a fuga DESLIGADA até marcar. Lida a cada volta.
  - O DR LURE DO RAASKIBOT (FaustoBot `DrLureBot.cs`, `caves.json`; no BlazesBot,
    `core/rotas_do_lure.py`) não traz nada novo para a arena: o circuito do Aroma são os
    mesmos 25 pontos do rastro do DodgeMachine de onde a arena saiu. É o trilho do CHEFE
    (o lure o arrasta por ali), não lugar seguro: do lado +y ele passa a 9-12 u do centro,
    dentro do `RAIO_MAXIMO` de 16. A previsão de 3 s e a fuga urgente cobrem isso.
  - CICLO DO AOE (12 min, 15 ciclos; `docs/REGRAS-DO-JOGO.md`): parada longa a cada 47,9 s e
    golpes de grupo a 0, ~24 e ~37 s dela. Ainda NÃO usado na Fada (a fuga reage à parada,
    ~0,9 s antes do golpe); candidato a aviso antecipado se a reação não bastar ao vivo.
- **Coordenada fixa** (usuário, 06/12/2026: "quando não tem nada para fazer ela volta para a
  coordenada cadastrada"). A mesma tela e ponte da do APP (`PosicaoFixa.vue`,
  `web_posicao_fixa`, `funcao="fada_livre"`), sem a trava de função rodando: o laço relê a
  cada conferência. A volta é a da Fada do APP (3 s, `volta_ao_ponto.cheguei`, um clique sem
  esperar chegar), mas também em batalha (usuário: sim), porque na luta contra chefe ela
  quase sempre está em batalha. Acima de 35 u (`posicao_fixa.LIMIAR_PARA_IR`) não volta.
- **Mana.** Não senta, a menos que fique abaixo de 10%; aí senta até 30%. O bot só
  senta: nunca levanta o personagem pela tecla. Em batalha não senta.
- **A própria morte.** Jackstraw na hora e volta ao LUGAR DA MORTE (caminho do jogo,
  depois o minimapa), não a um ponto: é `CicloDaMorte` com `livre=True`.
- **Pet** sim (`bot/fada_pet.py`, o mesmo do APP); **bolsa** não.

## Escolhas de engenharia (anunciadas, sem veto)

- A leitura é UMA chamada Lua do gate (`core/time_pelo_jogo.membros_do_time`): nick, HP,
  HP máximo, MP, MP máximo e líder dos 4 outros membros, ~190 caracteres. A ordem é a dos
  retratos, então `Membro.slot` é o `coords.team_member_{slot+1}` e a mira é o clique no
  retrato. Medido em 01/12/2026 na Tsuki69: 80 de 80 leituras dentro da faixa que a
  memória da própria vítima mostrou no mesmo segundo. Cadência ~4 leituras/s.
- O mural NÃO é usado (`mural.publicar_estado` substitui o estado inteiro da conta, e
  aliado de fora não publica nada).
- A mira não confere id: aliado de fora não publica o dele, e o slot já identifica.
- O despacho vem ANTES do modo APP no `_operate` (`fada_livre/montagem.operar`): a
  convocação de um líder do APP não vale para quem tem função própria.
- Queda é queda: `ctx.tick` levanta `Disconnected` pelo watchdog, sobe ao laço de sessão e
  a conta volta sozinha para esta função.

## DR e o Ding Yin, Fase 1 (06/12/2026, grilling)

O Ding Yin é um chefe de lure como o Aroma, mais simples: a Fada fica numa área segura
(nos cantos do corredor acima da arena, desenho do usuário), o lure gira num oval na arena
e o Damage fica na escada curta que liga os dois. Decisões do usuário:

- Caixa "DR" na aba Fada com as duas flags (o Aroma saiu de "Como ela age"); opções duas por
  linha.
- Distância mínima chefe x Fada: 26 u, numa barra PROVISÓRIA (10 a 40) "para testar"; sai
  quando houver o número concreto. Vale para o lugar de onde ela vai lançar e para o caminho
  até lá (a reta, por ora), com a previsão de 3 s do `Rastro` (a mesma do Aroma).
- Nesses chefes não há cura dos outros (o dano mata na hora; o usuário marca "Só reviver"); com
  flag DR ela só sai para reviver de vida cheia.
- Larga o reviver se o chefe chegar, nunca nos últimos 2 s do preparo; a tentativa não conta.
- O reviver é do JOGO: selecionar o morto e apertar a tecla faz a Fada andar até o alcance
  máximo. O clique no minimapa não contorna parede, e o caminho automático não existe dentro
  de cave.
- A volta à coordenada fixa passa a valer de qualquer distância, para toda Fada livre, no mesmo
  mapa e só pelo minimapa.

Escolhas de engenharia (anunciadas, sem veto): flags independentes; o "não andou" pela
posição da memória (não há leitor de chat); o fluxo novo só no Ding Yin (o Aroma muda depois
de testado); "mesmo mapa" = a zona do jogo aprendida quando ela está na fixa, porque o nome
do lugar da memória oscila (`posicao_fixa`, 17/10/2026).

Revisão do mesmo dia (agentes + segunda opinião): (1) a volta reta depois de reviver na arena
bateria na parede do corredor: ela refaz ao contrário o caminho que o jogo andou
(`_voltar_pelo_caminho`); (2) parada sem andar pode ser o preparo com o corpo já no alcance:
"sem caminho" só longe do corpo e depois de um preparo inteiro parada; (3) com a flag e o chefe
fora de vista, o reviver antigo (andar até o morto) a levaria para dentro da arena: segue o
fluxo do jogo sem a trava; (4) a reserva do `Navigator` quando o caminho do jogo não anda foi
desfeita: não está provado que ele não usa o mapa-múndi dentro de cave. O nome "Ding Yin" bate
com a base de mobs (`conhecimento/mobs`, gravado sob "Bewitcher Cave": o nome do lugar preso da
memória), centro (649, 2436), raio de andança ~45 u.

FASE 2, depois da próxima ida (o usuário mede): o ponto da escada (no código, por chefe), o
lado da parede de cada um (para decidir pela conta se dá direto ou se passa pela escada), o
alcance real do reviver (o log `[DR] ... de pé ... a X u do corpo`), o nome do mapa e o do
chefe na lista de entidades. A trilha de cada reviver vai no mesmo log.

## Purple Crystal (06/12/2026)

Pedido do usuário: a Fada lança o Purple Crystal nela mesma, para se proteger e, viva,
proteger o time. Números do jogo ditos pelo usuário (20 min de efeito, 5 min de recarga,
o efeito some ao reviver por ele), não medidos. Escolhas:

- **Tecla na aba Fada**, não na aba Teclas (escolha do usuário).
- **Prazo pelo relógio** (`laco._purple_crystal`): sem leitura do buff. O efeito colateral
  aceito: reaberta com a skill em recarga e o efeito já gasto, ela se acha protegida por até
  20 min. Caminho para corrigir: os `{efeitos}` do `uiTeamGetMemberInfo(0)` com o nome via
  `uiSkill_GetEffectClassInfo`, quando o nome do efeito for medido ao vivo.
- **Qualquer morte zera o efeito** (o ciclo da morte terminou = ela reviveu por algum meio).
- **Só com o chefe longe** (`fuga.pode_lancar`), como a Healing Spell, e desmonta antes.
- **A caixa de reviver do Crystal é outra** (usuário) e falta o print: até ele chegar, a
  morte segue Saddle > Jackstraw > Ok comum, e o Crystal pode ser perdido pelo Jackstraw.

## O que NÃO foi medido (sem Fairy liberada em 01/12/2026) — conferir na 1ª rodada

- **Alcances.** `laco.ALCANCE_DA_CURA = 45` e `ALCANCE_DO_REVIVER = 30` são chutes com
  margem (os tooltips dizem Healing 250, Cure 300, Reviver 150; o RaaskiBot cura até ~59 u;
  a Fada do APP só reviveu a até 1,4 u). Medir onde o "is too far to heal" aparece.
- **Andar até o aliado.** `caminho_do_jogo.andar` e a reserva `retorno_ao_spot.depois_de_reviver`
  nunca rodaram com a Fada em movimento; conferir a chegada e que ela não sai andando sem
  parar atrás de um aliado que corre.
- **O reviver de quem não é do bot.** O aliado de fora precisa aceitar o convite na tela
  dele; o laço só vê o HP voltar. Conferir o `TETO_DO_FEITICO` (8 s) com o convite real.
- **A volta ao lugar da morte** (`livre=True`) e o Jackstraw sem regenerar antes.
- **A leitura do painel com 5 membros e membro em outro mapa.** Um membro com HP máximo 0 é
  ignorado (não vira "crítico" por engano); membro fora de vista fica 6 s sem ser tentado.
- A numeração da classe Fairy (`CLASSE_FAIRY = 2`, `core/identidade.py`) é a que a aba usa
  para aparecer.
