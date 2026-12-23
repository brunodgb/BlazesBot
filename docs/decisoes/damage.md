# O Damage — a função de quem bate (05/12/2026)

Pedido do usuário: *"uma função só para damages, que não vai aparecer para a fada, pois
ela já tem a função dela; poções dentro de batalha, mana e vida; os ataques igual ao
Hollow (se não tem, usa o padrão; se tem, usa o que foi cadastrado); em caso de morte,
uma flag 'reviver direto' (...) ou por padrão vai ser Saddle e fada, não deve reviver de
outra forma, pois vai ser normalmente usado em cave"*. Código: `blazesbot/bot/damage/`
(`laco.py` decide e age, `montagem.py` liga ao jogo), `blazesbot/core/opcoes_do_damage.py`
(os números), `blazesbot/web_damage.py` e `AbaDamage.vue` (a tela).

## As decisões do usuário (perguntas de 05/12/2026)

- **Quem conduz.** "Só bate no que está na mira": o jogador (ou outra pessoa) anda e
  escolhe o alvo; o bot não anda atrás de ninguém, não usa TAB e não troca de alvo.
  Jogador na mira não é atacado.
- **Reviver direto DESLIGADO (o padrão).** Só a Fada (convite) e a Saddle revivem; a espera
  não tem prazo. Nunca Jackstraw nem "Ok": cada boss da cave tem a sua regra. Se ninguém
  reviver, o próprio jogo revive em ~5 min e o laço segue.
- **Reviver direto LIGADO.** Revive na hora pelo Jackstraw ou, sem ele, pelo "Ok" comum
  (`ok_da_caixa_de_reviver(aceitar_saddle=False)`); ignora Fada e Saddle.
- **Depois de reviver.** *"Quando usa essa opção é porque o boss é perto: revive e continua
  batendo, vai manter o alvo que estava antes."* Desmonta (a morte revive montada) e,
  se o alvo de antes saiu da mira, procura o MESMO id com até 6 TABs.
- **Boss Aroma DR** (usuário, 05/12/2026): o chefe solta no chão uma área que rouba mana,
  às vezes mais de uma; andar 6-7 u basta para sair.

## Escolhas de engenharia (anunciadas)

- Promovidos para o `core/`, com o Hollow passando a usá-los: `identidade.CLASSES_SEM_MANA`
  e `opcoes_do_damage.ataques_da_funcao` (a regra "lista própria com alguma tecla vence a
  global inteira", do Hollow, 09/11/2026).
- Poção de vida pela tecla global `keys.battle_hp_potion`; a de mana tem tecla própria (não
  existe tecla global de mana). Padrões 30% de vida e 20% de mana, só em batalha. Classes
  sem mana não tomam poção de mana.
- A morte é montada com as primitivas (`morte_confirmada`, `ok_da_caixa_de_reviver`,
  `ok_do_convite_da_fada`, `ok_da_saddle`), sem o `CicloDaMorte`: nada do APP serve aqui
  (mural, regeneração, volta ao ponto, contagem de mortes).
- O despacho vem logo depois da Fada livre e ANTES do modo APP no `_operate`; a conta com
  Damage não é convocada por líder de APP nem pode ser conta de reset.
- A aba aparece para toda conta (usuário, 19/12/2026: *"uma fada também pode ser uma
  damage"*); até então sumia na Fairy. Em troca, o que é de cura (grupo Fada do Hollow e
  da CWC, "Esta conta é a Fada do time") só aparece para a Fairy, a única classe de cura.

## Boss Aroma DR: o que foi medido (05/12/2026, conta11 no Flower Aroma)

Sondas `entidades` e `observar` da `live-game-test`, 150 s, só leitura:
- Cada área é uma entidade da lista do jogo **sem nome e sem dono**, que nasce em grupo
  (2 a 6) no instante do golpe, uma na posição de cada jogador (0 a 16 u de mim), e some
  depois de ~4 s ou ~12 s.
- 23:40:17 uma nasceu a 1 u: a mana foi de 21,7% a 0 em ~4 s. Andando ~7 u o personagem
  saiu de todas.
- Uma entidade sem nome e sem dono ficou os 150 s a 35 u: objeto do mapa, não poça. Por isso
  conta só quem nasceu depois da 1ª leitura e tem até 15 s. A vigia lê em TODA volta (também
  fora da luta, para o objeto do mapa que entra na vista virar "fixo" antes); fugir, só em
  batalha (revisão de 05/12/2026). Código: `core/pocas_do_chao.py`, para a Fada livre usar
  a mesma detecção.
- A fuga anda EM LINHA RETA para UM destino escolhido uma vez (usuário, 06/12/2026: "andar
  reto, para o lado que não tem a skill no chão e que fique mais perto do boss"; "sair de
  todas, não sair de uma e entrar em outra"). Entre 16 pontos a 10 u, os que ficam a 8 u
  (raio 6 + folga 2) de TODAS as poças e cuja reta não atravessa outra; deles, o mais perto do
  alvo. Segue até chegar (1,5 u), até 5 s, ou até nascer poça no destino; aí recalcula. Anda por
  clique no minimapa (`retorno_ao_spot.passo_pelo_minimapa`). A 1ª versão recalculava o destino
  a cada volta e andava em zigue-zague; a preferência pelo centro da arena saiu (afastava do
  boss). O raio da área segue sem medida: a mana ficou em ~7% a luta toda e o dreno não deu régua.

## 1ª rodada ao vivo (06/12/2026, conta11 no Flower Aroma)

- **A fuga pelo caminho do jogo não andava.** Dentro da cave o jogo não diz o continente, e
  `caminho_do_jogo.andar` desistia em 3 s a cada volta ("o jogo não disse o continente").
  A detecção e o destino estavam certos: o log mostrou a poça e o ponto de fuga a cada ~3 s,
  com a mana caindo até a morte. Passou para o clique no minimapa, como na Fada livre.
- **O convite da Fada não era aceito.** O template do convite tinha, entre os botões, o texto
  da caixa de morte de trás. Com o convite em outra altura, casou 0,80 (limiar 0,90), e o
  convite ficou 25 s na tela sem clique. Agora casam só os botões, 0,95/0,97 (commit
  `00431009`, `core/caixas_do_reviver.py`).
- **Reviver ao lado do chefe parado é morrer de novo** (usuário, 06/12/2026: "atrasar o rev
  para quando ele começar a se mexer"). Com o "Boss Aroma DR", morto, o bot não aceita o
  reviver (convite, Saddle, Jackstraw ou Ok) enquanto o alvo de antes está na arena e parado
  (`core/pocas_do_chao.Rastro`, parado >= 0,3 s, o mesmo da Fada livre); revive quando ele
  anda, com teto de 30 s por morte (a parada longa dura 11,3 a 13,4 s; o teto só cobre o chefe
  parado de vez). O rastro vê o último alvo atacável em toda volta do laço, e ele não zera com a
  mira vazia: sem histórico, a 1ª leitura do morto diria "andando" e o clique saía na hora (pego
  na autoverificação com peças falsas); zerando, morrer sem mira desligava o atraso (revisão).
  Só vigia os chefes do AoE parado (`core/rotas_do_lure.CHEFES_DO_LURE`: Flower Aroma, Ding Yin,
  Cinnabar Asura); a 1ª versão vigiava qualquer alvo, e um mob parado ou um cadáver na lista
  segurava o reviver 30 s (revisão de 06/12/2026). Não medido: quanto o convite da Fada
  fica aberto; se vencer antes de o chefe andar, a Fada manda de novo.
- Pista da sessão da Fada livre, ainda sem uso no código: o `+0x808` do boss é quem ele
  persegue. Nos 2 golpes fortes medidos, apareceu ali um endereço que não está na lista de
  entidades. São 2 casos só, então é pista e não regra.

## O que NÃO foi medido — conferir na 1ª rodada

- **O raio da área.** Só se viu o dreno a 1 u e o alívio a 7-8 u; `RAIO_DA_POCA = 6` vem da
  frase do usuário. Conferir no log a linha "skill do chão a menos de 6 u" contra a mana.
- **A fuga andando.** Pelo minimapa, ainda não medida: conferir que o personagem sai e volta a bater, e que um
  objeto do mapa que entra na vista no meio da luta não o faz fugir à toa.
- **O remirar depois do Jackstraw.** O TAB pega o mais perto; se o chefe não estiver no
  alcance, o log diz "não achei o alvo de antes em 6 TABs" e o bot bate no que ficou na mira.
  Alternativa por comando, ainda não provada: `uiUserSetTarget(<id>)` (`docs/LUA-DO-CLIENTE.md`).
- **Reviver por comando.** `uiUserRevive`, `uiUserReviveWithItem` e `uiUserReviveWithMaAn`
  existem no Lua do cliente; o caminho hoje é o clique na caixa. Medir antes de trocar.
- **A poção em cada volta.** Como no Hollow, a tecla sai a cada volta enquanto o número
  está abaixo da barra; a recarga do jogo é que segura o gasto.

## DR Lure (06/12/2026)

Pedido do usuário: *"o raaski tem uma função 'DR lure' que faz justamente o que o DodgeMachine
estava fazendo, andando em círculos para ficar lurando o Aroma (...) também funciona no boss Ding
Yin e no Cinnabar Asura (...) podemos colocar esse DR Lure na aba de damage (...) o próprio bot
analisa qual é o boss que está de forma automática"*.

- **Fonte.** `FaustoBot/v2/src/MFXBot.Core/Caves/DrLureBot.cs` (reimplementação do RaaskiBot) e
  as rotas de `MFXBot.App/data/caves.json`, linhas 14 a 18, copiadas para `core/rotas_do_lure.py`
  e conferidas número a número por script.
- **Igual ao RaaskiBot.** Começa no ponto mais perto, anda ponto a ponto e só passa ao seguinte
  com o chefe a até N u (padrão 24, faixa 1-50); toma poção de batalha.
- **Diferente, e por quê.** (1) O chefe vem pelo nome da lista de entidades, e o circuito, quando
  o chefe tem dois (Ding Yin, Cinnabar Asura), é o que passa mais perto de mim; no RaaskiBot o
  jogador escolhe no rádio. (2) O caminho é fluido: mira o ponto seguinte a 3 u do atual. O
  `AdjustExact` do FaustoBot para em cada ponto, e a regra do projeto é nunca parar em waypoint.
  (3) Clique no minimapa, montado. (4) A morte usa o reviver do Damage, sem o atraso do chefe
  parado (o lure não tem mira).
- **Escolha de engenharia.** O lure é um modo da função Damage (`bot/damage/lure.py`, herda só a
  poção do `laco.Damage`). A montagem alterna os dois laços quando a opção muda, sem reabrir.
- **Não medido.** Nada rodou no jogo. Conferir na 1ª luta: o log "DR Lure — <chefe>, circuito",
  se o chefe segue a 24 u, se o clique a cada 0,15 s mantém a montaria andando reto e se o
  circuito do Ding Yin escolhido é o certo. Simulado com peças falsas: dá a volta nos 25 pontos
  do Flower Aroma, segura com o chefe parado longe e retoma quando ele chega.
- **Pendente.** Ding Yin: o atraso do reviver vale (mesmo AoE parado), mas a fuga da skill do chão
  não (ele não tem). A arena do Ding Yin e do Cinnabar Asura não foi medida.
- **Revisão de 06/12/2026.** Desmontado, o lure anda a pé e tenta montar só fora de batalha, a
  cada 5 s, com teto de 3 s (o jogo não deixa montar em batalha; o `ensure_mounted` padrão segurava
  12 s parado perto do chefe, e sem tecla de montaria o laço girava sem dormir). A fuga da poça
  zera ao morrer e fora de batalha.
