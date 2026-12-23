# HH — Black Wind Camp Dungeon: o terceiro ecossistema

> **Aberto em 01/09/2026.** Registro da engenharia reversa do bot de terceiros
> em Lua/UoPilot (`D:\Versoes do Bot\OutrosBots\HH - cave full - ARVV3N`) e das
> decisões de integração ao BlazesBot. A **regra** de área mora em
> `docs/INVARIANTES.md` (seção "HH"); a **especificação** em `docs/REGRAS.md`.
> Aqui fica o **porquê**, incluindo o que foi REPROVADO e não deve voltar.

---

## 1. O QUE É A HH

Cave de boss-rush com **4 bosses**, em Talisman Online, cliente v6400. A zona
externa se chama **`Black Wind Camp Dungeon`** e o grupo do painel de arredores
diz **`Outside Black Wind Camp`** — ambos lidos da tela em 01/09/2026, não
inferidos. O apelido "HH" é do usuário e do bot original; o jogo não usa essa
sigla em nenhum lugar, e por isso ela **não entra em `core/lugares.py`**: lá vale
o nome que a memória devolve.

Os 4 bosses, com os rótulos que o bot Lua usa nos comentários:

| # | rótulo do Lua | ponto medido | trecho |
|---|---|---|---|
| 1 | **Fa-Yuan** | (273, 138) | 22 waypoints desde (80, 42) |
| 2 | **Dupla** (dois bosses juntos) | (410, 135) | 16 waypoints |
| 3 | **Green Robmaster** | (551, 192) | 12 waypoints |
| 4 | **Purple** (last) | (527, 108) | 15 waypoints |

**ATENÇÃO — os nomes acima NÃO estão medidos.** O bot Lua nunca compara nome de
alvo: os nomes existem só em comentários de `hh.lua`. O usuário confirmou que
são os certos ("pode usar os mesmos nomes que vai estar certo, só precisa fazer a
leitura correta disso"), então eles entram como **rótulo esperado**, e a leitura
de `TargetHybrid` confirma no primeiro contato. Divergência é **log**, nunca
bloqueio — bot mudo é pior que rótulo errado.

---

## 2. A ROTA DE CHEGADA — MEDIDA NA TELA, NÃO HERDADA DO LUA

O bot Lua **não faz esta rota**: ele clica o traço de missão (743, 251) e assume
que o personagem já está por perto. Isso só funciona porque o usuário posiciona
o personagem à mão antes de ligar o script. A rota real, ditada pelo usuário e
confirmada nas capturas de 01/09/2026:

```
Stone City
  └─ NPC "Transport Fay"                      (o MESMO da BC)
       └─ a lista de destinos precisa ser ROLADA ATÉ O FIM
            └─ link "West Suburb of Stone City"   (Need 5, Level 20)
                 └─ TP
                      └─ painel de Arredores, aba NPC, busca "Mutual"
                           └─ "Mutual Quest Woman [-358, -288]"
                                └─ andar até (-342, -288)
                                     └─ NPC "Elite Axe Monk Soldier"
                                          └─ entra na cave
```

### 2.1 Por que a rolagem da lista é um passo de primeira classe

`West Suburb of Stone City` **não aparece na primeira tela do diálogo**. A BC
nunca precisou rolar: `Ghost Din Woods` (Need 7, Level 48) está na parte visível
da lista. Confirmado nas duas primeiras capturas: sem rolar, a lista mostra de
`Sky Village` a `Star Town`; rolando até o fim aparecem
`West Suburb of Stone City`, `Beauty Village` e `Arm Broken Bluff`.

Consequência de projeto: `clicar_link()` sozinho **não serve** para a HH. Ele
procura o template e desiste em 3 tentativas — e o template nunca vai estar na
tela. Precisa de um passo de rolagem ANTES, e a rolagem tem de ser **verificada
pelo aparecimento do link**, não por número fixo de cliques na seta. Espera cega
na seta é exatamente o vício condenado do Lua (`miniMapMinimize`: 5 cliques ×
500 ms, incondicional).

### 2.2 Por que a busca por "Mutual" e não um waypoint

O painel de Arredores com busca por texto é a máquina que a BC já usa três
vezes (Fay, Skull Herald, Rich Man) — `UIService.buscar_npc()` +
`ir_para_resultado()`. Ela usa o *pathfinding do próprio jogo*, que atravessa a
geometria que um clique de minimapa não atravessa. Medir 30 waypoints novos do
TP até a entrada seria refazer à mão o que o jogo já faz de graça.

`Mutual Quest Woman` está em `(-358, -288)`; a coordenada de conversa é
`(-342, -288)`. **A distância entre as duas é o ponto todo:** o painel caminha
até PERTO (aceita folga por construção), e clicar de onde ele largar é o defeito
já medido na BC em 25/08/2026 — a 2 passos o clique caiu no White Eagle que
estava no caminho. Por isso `(-342, -288)` é encostado com o mesmo mecanismo do
`_encostar_na_fay` / `_no_ponto_do_vendedor`, e **não se clica de fora do ponto**.

### 2.3 A âncora do Lua confirma a coordenada

`hh.lua` usa `entrance = {-342, -286}` como o ponto de onde tenta entrar, e
`farmer.lua` usa `sellPos = {-344, -297}` para o vendedor. As duas ficam a menos
de 4 unidades de `(-342, -288)`. Ou seja: **a coordenada do usuário e a do bot
que roda hoje concordam**, o que é a confirmação mais forte disponível sem
medir de novo. O valor que entra no código é o do usuário, `(-342, -288)`, porque
é o que põe o personagem *de frente* para o Elite Axe Monk Soldier.

---

## 3. O VENDEDOR — `Roaming Apothecary`, FORA DA CAVE

Nível 30, do lado de fora, perto da entrada. Fluxo, ditado pelo usuário e
confirmado nas capturas:

```
clique DIREITO no Roaming Apothecary
  └─ link "Sell Item"
       └─ janela de venda (3 páginas, grade de slots, Total / Bind, Sell / Cancel)
            └─ vende a partir do slot X configurado
```

**É o fluxo da venda da BC com outro NPC.** A janela é a mesma (mesma moldura,
mesma grade, mesmo par Sell/Cancel, mesma paginação 1/3), então
`VendorService.sell_from_slot()` e toda a máquina de "confirmar slot vazio"
valem sem alteração. O que muda: o texto de busca do NPC (`Roaming` em vez de
`Rich`), o link (`Sell Item` em vez do link do Rich) e a coordenada.

Isso é **configuração de rota**, não código novo. Por isso `HHRoute` nasce com
`vendor_search_text` em vez de um `vendor_hh.py`.

Diferença relevante contra o Lua: `farmer.sellItems()` dá **30 cliques fixos**
num slot literal `(448, 327)` com 100 ms entre eles, sem saber se vendeu
alguma coisa — e antes disso navega por 5 cliques cegos de diálogo. A
`VendorService` confere slot vazio antes de clicar. Não há motivo para reproduzir
o comportamento cego.

---

## 4. O RESET — A CAVE NÃO RENASCE SOZINHA

**Regra do jogo, não do bot:** sem desfazer e refazer o time, os bosses não
renascem e a run seguinte não tem o que matar. É a mesma mecânica da BC.

A HH tem **dois modos**, e a diferença entre eles é o que a segunda conta faz
depois de entrar:

### 4.1 HH SOLO — idêntico à BC

```
conta de farm manda convite para a conta de reset
  └─ reset aceita
       └─ farm entra na cave
            └─ o time é DESFEITO
                 └─ começa a cave sozinho
```

A conta de reset nunca entra. Isto é exatamente `TeamService.montar_time()` +
`sair_do_time()` + `InviteAcceptor`, que já existem e já rodam em produção.

### 4.2 HH + FADA — o modo novo

```
conta de farm manda convite para a Fada
  └─ Fada aceita
       └─ AS DUAS entram na cave
            └─ a Fada ACOMPANHA o personagem e CURA quando precisa
                 └─ ao SAIR da cave: desfaz o time, refaz o time
                      └─ e só então pode entrar de novo
```

Três consequências de projeto, todas diferentes do que existe hoje:

1. **A Fada entra na instância.** Hoje a `FadaDoTime` roda parada, curando por
   fila do `mural`. Na HH ela precisa de deslocamento — seguir o líder. O bot
   Lua resolvia isso com a tecla de follow (`keys.follow = "p"`) e o clique no
   slot 1 do time (`cords.team.m1 = {31, 202}`); a `FadaDoTime` já sabe clicar
   no slot do time (`_slot_do_nick`), e o follow é uma tecla que ainda não existe
   em `KeyBinds`.
2. **O ciclo de time fica no fim da run, não no começo.** Na BC o time é montado
   ao chegar na porta e desfeito ao entrar. Na HH+Fada ele sobrevive à cave
   inteira e o desfaz-refaz acontece FORA, depois de sair. Isso muda quem é o
   dono do ciclo: sai do `ENTRAR` e vai para o `MANUTENCAO`.
3. **A Fada é uma conta do ecossistema APP hoje.** Ela é alcançada pela mesma
   porta do APP (`_sou_a_fada()` no supervisor). Convocá-la para a HH significa
   um terceiro caminho no `_operate`, e ela **não pode passar a importar de
   `hh/`** — a coordenação continua pelo `mural`, que é onde ela já lê.

### 4.3 Por que NÃO reaproveitar o `team.txt` do Lua

O bot Lua coordena Farmer e Reseter por **um arquivo de uma palavra**:
`Modules/team.txt`, valores `nil` | `team` | `cure` | `ready` | `solo`. Sem
lock, sem escrita atômica, sem dono, com os dois lados em polling de 0,5–2 s.
**REPROVADO** — o `mural` já resolve isso com época, líder e chave por conta.

Detalhe que fecha o assunto: a `reseter.lua` **nunca cura ninguém**.
`reseter.start()` senta, espera o token `"solo"`, levanta e sai;
`cureTarget`, `cureToStart`, `killBoss` e `revive` existem e **não são chamadas
por nenhum caminho**. A curandeira do bot original é código morto. A `FadaDoTime`
do BlazesBot já faz mais do que aquele arquivo inteiro se propunha a fazer.

---

## 5. OS 65 WAYPOINTS — O ÚNICO ATIVO QUE SOBREVIVE VERBATIM

Cada waypoint do Lua traz DOIS dados: a coordenada de destino (`xY`) e um
**clique de minimapa calibrado à mão** (`via`).

```lua
{xY = {80, 42}, via = {943, 104}},
```

O `via` existe porque o cálculo dinâmico de `travel.miniMap` trava em curva: ele
computa o clique a partir do centro fixo (919, 115), corta o passo pela metade
quando o ponto sai dos limites úteis (895–965 × 75–158) e, quando nada disso
funciona, usa o `via`. Ver `travel.lua:96-103`.

**Decisão:** o `via` entra no `mapa_hh.py` como **camada de RESERVA**, não como
via principal. O `Navigator` do BlazesBot tem detecção de travamento medida
(`SEM_PROGRESSO_SEGUNDOS`, `RUIDO_DA_POSICAO`), destravamento pelos vizinhos,
varredura em círculo e retomada de rota — tudo isso é melhor que um clique fixo.
O `via` é o que se tenta quando o motor medido desiste, e é gratuito guardá-lo.

**O nome de ÁREA de cada waypoint foi medido em 26/09/2026** (seção 9, item 1).
Até lá os waypoints da HH nasceram com `AREA_INTERNA_NAO_MEDIDA` — um marcador
explícito, e não uma adivinhação disfarçada de dado —, e o marcador continua
existindo para o waypoint novo que nascer sem medição.

### 5.1 O ponto (232, 188)

`hh.lua` trata essa coordenada como caso especial em DOIS lugares
(`travelPath:280` e `travel.lua:91`): é um ponto onde os mobs bloqueiam a
passagem e o char fica parado. Entra no `mapa_hh` como waypoint problemático,
pela mesma mecânica de `mapa_bc.WAYPOINTS_PROBLEMATICOS`.

---

## 6. LÓGICAS CONDENADAS — NÃO PASSAM PARA O PYTHON

Levantadas na dissecação de 01/09/2026. Cada uma tem um substituto que já existe.

| # | vício no Lua | por que é condenado | substituto |
|---|---|---|---|
| A | **ponteiros resolvidos UMA vez, no `require`** — todo `local X_POINTER = readmem(...)` roda no load do módulo | a cadeia congela ali; troca de personagem, relog ou troca de zona ⇒ ponteiro velho lendo lixo, **em silêncio**. O próprio autor remendou `getTeam1Name()` (linha 313) para re-resolver a cada leitura, único no arquivo — prova de que bateu nisso | `Memory.resolve()` re-resolve a cada leitura; `read_*` devolve `None` em falha |
| B | `readmem` sem PID e sem validação | retorno `-1`/`0` entra como base aritmética do offset seguinte | `Memory` é por PID, com `critical_ok()` como portão |
| C | **`utility.getTargetHpPct` — régua de TELA disfarçada de memória**: `hpMin=460`, `hpMax=137`, e `isTargetHpFull()` compara com o literal `597` | o HP absoluto do alvo não está disponível: o bot não sabe o HP real de boss nenhum | `TargetHybrid.ler()` → `AlvoInfo`; `MorteDoAlvo` com trava por identidade |
| D | `utility.battleCheck()` — "estou em batalha?" = lê HP, espera 100 ms, lê de novo, caiu? | detecta batalha só enquanto se toma dano | `Memory.in_battle()` |
| E | **158 chamadas `wait()`** (`hh` 62, `farmer` 44, `reseter` 29, `items` 8, `travel` 8, `findimage` 3, `utility` 4) | espera cega paga sempre, mesmo quando o efeito já aconteceu. Pior caso medido no código: `findimage.findImage` dá `wait(1s)` **depois de toda busca, inclusive quando acha** — e `toggleFriendsList` chama isso até 4 vezes ⇒ ≥ 4 s para saber se uma janela está aberta | `BotContext.tick()`, fatiado em `FATIA_DA_ESPERA = 0.25` |
| F | **13 pontos de decisão por imagem**: `friendlist.bmp`, `inside.bmp`, `team_notification_{1,2,3}.bmp`, `destroy-item.bmp` + 54 bitmaps de item a 90 % | a memória responde todos. `inside.bmp` é o caso mais claro: a POSIÇÃO está disponível e é uma leitura de struct | `Memory.position()`, `location()`, `bag_open()`, `modal_open()`; `deletador.deletar_lixo()` |
| G | `findimage.lua` com `0,0,1024,768` hardcoded e `pixel.lua` com `X,Y = 8,31` hardcoded | **travado em resolução** | `coords._from_base(x, y, âncora)` |
| H | **14 labels de `goto`** (`RESTART`, `RUN`, `M1`, `ENTRANCE`, `ENTER`, `TEAM`, `CURE`, `AA`, `CLICK`, `WAIT`, `OUT`, `CUREBOSS`, `TEAMLEAVE`) | não-reentrante, não-testável e **não-parável**: não existe "Parar" no bot Lua — a única forma de interromper é matar o UoPilot | máquina de estados com `run(max_runs, should_continue)`, igual à BC |
| I | **37 laços sem teto** — `agreeTeam`, `closeConfirmOkUp` (zera o próprio contador em 10 e nunca desiste), `leaveTeam`, `reborn`, `checkHpPotion` | cada um é travamento permanente se o ponteiro por trás estiver velho. `checkHpPotion` é o pior: `while getHp() < getMaxHp(): send(potion)` **sem teto e sem verificar se a poção existe** ⇒ acabou a poção, laço infinito | teto + verificação de efeito, como `_esperar_o_efeito_da_pocao` |
| J | **`hh.exit()` está QUEBRADA**: `while X ~= outside[1] and Y ~= insidexY[2]` — `insidexY` é global vazada de `goToCave`, e o `and` (em vez de `or`) faz sair quando qualquer eixo casar | defeito real, não estilo | — |
| K | **`hh.hide()` é `while true do send_down(F12) return end`** — segura F12 e só solta em `unHide()`; script morre no meio ⇒ tecla presa | — | `esconder_jogadores.segurado()`, que solta em qualquer saída, inclusive exceção |
| L | **NENHUMA checagem de cap.** `getBagItems`, `getLastBagItems` e `getVenderBagItems` estão implementados em `pointers.lua:417-429` e **nunca são chamados** | vende toda run, cego, e transborda sem avisar | `Memory.bag_count()` + `BagConfig` + `VendorService.precisa_ir_vender()` |
| M | `autoPick` — **grade 5×5 de força bruta**: `x=370..750/90 × y=150..550/90`, 25 duplo-cliques-direito sempre | — | `catador.catar()`: anel de cliques, e o esquerdo só sai com o botão localizado |
| N | câmera escrita por `writemem` sobre ponteiro de *load-time*, precedida de um `double_left(869,59)` na tela | duas fontes de verdade para a mesma coisa. E `pointers_backup.lua` mostra a base da câmera já rebaseada uma vez (`0x01170054` → `0x0116FFF4`) — a mesma classe do `+0x60` de `docs/decisoes/transplante-ghostbot.md` | `Memory.set_camera` + `camera_na_pose_certa` |
| O | configuração É código-fonte: `TANK_NAME`, `MOUNT`, `POTION_PCT`, `DELETER_BOT`, `AUTOPICK` são globais nos `.txt`; `RESETER = 1` está hardcoded dentro de `hh.lua` | um personagem por cópia de pasta | `AccountSettings`, por conta, nas duas interfaces |
| P | `hh.print()` salva `getimage(0,0,1920,1080)` de um cliente 1024×768 | — | — |
| Q | `killBoss` e `killAtPosition` são a **mesma lógica em 3 cópias** (`farmer.lua:102`, `hh.lua:166`, e uma terceira embutida no laço de cura de `killAtPosition:220`) | três chances de só uma ser corrigida | uma função só |

---

## 7. O QUE O BOT LUA FAZ DE BOM (e é preservado)

Não é uma lista de cortesia — cada item aqui é uma decisão que o bot Lua tomou
certo e que custaria medição para redescobrir:

1. **Os 65 waypoints com clique calibrado.** O ativo.
2. **A sequência dos 4 bosses e as âncoras de posição.** Ordem 1→2→3→4 com
   trechos separados, e o retorno a (274, 139) depois do Fa-Yuan porque
   *"a cave é sinuosa, o atalho direto caía na parede e travava o char"*
   (`hh.lua:283`).
3. **`via` como reserva quando o cálculo dinâmico trava.** A ideia é boa; o que
   muda é a ordem (motor medido primeiro, `via` depois).
4. **Desmontar antes de lutar e remontar para andar.** `farmer.start` faz isso em
   todos os 4 bosses.
5. **Reiniciar de DENTRO quando revive lá.** `if ptr.getX() > 0 and ptr.getY() > 0
   then goto RUN` — reconhece que o respawn é dentro da cave (55, 33) e não
   tenta entrar de novo. É o mesmo papel do estado `SITUAR` da BC.
6. **Limpar mobs a cada 3 passos quando está a pé** (`travelPath:273`), e não
   limpar quando está montado. Decisão correta: montado o char não para.

---

## 8. DECISÕES DE ARQUITETURA (01/09/2026, aprovadas pelo usuário)

1. **HH é um ecossistema próprio**, `blazesbot/bot/hh/`. Não é um modo da BC:
   outra cave, outra rota, outro vendedor, outro ciclo de time.
2. **`bc/combat.py` e `bc/navigation.py` são promovidos** e usados
   pelos dois. Decisão explícita do usuário: *"se o bc/combat.py for útil para
   esse novo, transforme ele em global e use nos 2, mas tomando cuidado para um
   não interferir no outro"*. Copiar está proibido pela Diretiva de Reuso;
   importar `bc/` de dentro de `hh/` está bloqueado por
   `tests/test_ecossistemas.py`. Promover é o único caminho que sobra — e é o
   certo.
3. **`bc/ui_service.py` também sobe**, e este não estava no plano inicial. A
   descoberta que forçou: a rota da HH é `Fay → TP → Arredores → ponto → NPC`,
   ou seja, exatamente `viajar_para_...` + `buscar_npc` + `ir_para_resultado` +
   `garantir_coordenada_da_entrada` + `falar_com_npc`. Painel de arredores e
   diálogo de NPC são do JOGO, não da Bewitcher Cave.

   **CORREÇÃO DO PLANO (mesmo dia): o destino é `bot/`, não `core/`.** O
   relatório inicial disse `core/` para os três módulos grandes, e está errado —
   erro de arquitetura, não de escrita. `Navigator`, `CombatEngine` e `UIService`
   recebem `BotContext`, que mora em `bot/context.py`; levá-los para o `core/`
   faria o `core/` importar de `bot/`: dependência invertida, ciclo, e o `core/`
   deixa de ser reusável fora do bot. É exatamente o que
   `test_o_core_nao_conhece_ecossistema_nenhum` existe para reprovar, e a regra
   está certa.

   O destino é **`blazesbot/bot/`**, e não como consolo: o `CLAUDE.md` já define
   essa camada como *o SISTEMA — serve todos os ecossistemas*, e é onde o
   supervisor, o contexto, o login, o watchdog e o `TeamService` já moram, pelo
   mesmo motivo. O único que **fica no `core/` é o `core/rota.py`**, porque é
   função pura sobre coordenadas: não conhece `BotContext` e não precisa.

   A lição, para a próxima promoção: *o destino de um módulo é decidido pelo que
   ele IMPORTA, não pelo quanto ele parece genérico.*
4. **Nada é recriado.** Diretiva do usuário: *"tudo que já existir no nosso
   BlazesBot você não precisa recriar, apenas utilizar onde necessário."*
5. **O que fica em cada lado da promoção** está em `docs/INVARIANTES.md`,
   seção "HH".

### 8.1 O critério da promoção, aplicado

A pergunta é a de sempre: *isso é sobre o JOGO ou sobre o que este ecossistema
faz?*

| sobe para `core/` | fica no ecossistema |
|---|---|
| rotação de ataque, troca de alvo por TAB confirmada por id, esperar a flag de combate baixar, `heal_to_full`, `sentar_para_recuperar`, `ensure_pet`, `apply_buffs` | as FASES (guardas × boss da BC; os 4 bosses da HH), a trava do Cemetery Guard, o Package Courage |
| cálculo do clique de minimapa, detecção de travamento, destravamento pelos vizinhos, varredura em círculo, manutenção de montaria e pet em movimento | as ROTAS (`mapa_bc` × `mapa_hh`), as áreas apertadas, os textos de busca |
| painel de arredores, busca por NPC, ir ao resultado, par de cliques NPC+link com diálogo conferido, encostar no ponto exato | quais NPCs, quais links, quais coordenadas |

---

## 8.1 O QUE FOI MEDIDO NA TELA EM 03/09/2026

Prints guardados em `data/templates/entrada/` como evidência de onde cada número
saiu — sem eles, refazer um template daqui a seis meses é procurar a tela de
novo no jogo.

| o que | valor | de onde |
|---|---|---|
| **HH = `Happiness Hall`** | — | o link do diálogo diz *"Enter Happiness Hall"* |
| waypoint da porta | **(-342, -288)** | rótulo de `completa2.png`: `Black Wind Camp Dungeon [-342,-288]` |
| posição do Transport Fay | (178, -515) | rótulo de `completa1.png` — confirma `stone_city.POSICAO_DA_FAY` |
| primeiro link do diálogo | cliente (302, 361) | derivado do recorte de `completa2.png` |
| ponto do `Roaming Apothecary` | (475, 450) | medido pelo usuário, com o personagem no waypoint |
| ponto de venda | **o MESMO da porta** | o print mostra o vendedor abaixo do personagem e o NPC da cave acima, na escada |

### `Happiness Hall` NÃO é o nome do lugar

A **zona** se chama `Black Wind Camp Dungeon` — é o que a memória devolve, e o
que entra em `core/lugares.py`. `Happiness Hall` é o nome da **instância**, e ele
aparece em um lugar só: o link de entrar. Confundir os dois faria a validação de
lugar rejeitar a leitura da memória.

### Os três templates, e o que o primeiro ensinou

| arquivo | tamanho | de onde |
|---|---|---|
| `link_west_suburb.png` | 151×18 | `completa1.png` |
| `link_enter_hh.png` | 126×20 | `completa2.png` |
| `dialogo_seta_baixo.png` | 15×19 | a seta ▼ do diálogo do Fay |

Duas correções foram necessárias, e as duas viraram teste:

1. **O primeiro `link_enter_hh.png` era a TELA INTEIRA** (1029×804). Um template
   do tamanho da tela casa com escore alto em qualquer lugar e não localiza
   nada — `find_template` devolveria sempre o mesmo ponto. `test_o_template_e_um_RECORTE_e_nao_uma_tela`
   não sabe se um recorte está certo, mas sabe que uma tela está errada.
2. **O `link_west_suburb.png` veio com 5 linhas da linha DE CIMA.** O que está
   acima do link na lista do Fay MUDA conforme a rolagem, e conteúdo variável
   dentro do template baixa o escore justamente na hora de casar. Cortadas.

E os três ficam em **`data/templates/`**, não em `entrada/` — o `TemplateLibrary`
aponta para a raiz, e `entrada/` é a pasta de evidência. Template deixado só lá é
template que o bot não encontra, e a falha aparece como "a HH não entra".

### A CÂMERA vai para a pose padrão antes de todo clique posicional

Mesma exigência da BC, e o bot em Lua também sabia: ele chamava
`setCamera(380, 0, 40)` no começo de cada run. Todo clique de NPC e de minimapa
deste ecossistema é posicional na cena 3D — com a câmera fora do padrão, a
coordenada certa aponta para o lugar errado.

**A diferença contra o Lua é COMO.** Aqui a pose é lida da memória e conferida
(`Memory.camera_na_pose_certa`), em vez de escrita às cegas sobre um ponteiro
resolvido no início do script — que é o vício condenado no item N da seção 6.

Quatro lugares, travados por teste: o preparo da run, **cada trecho de
waypoints** (o `via` calibrado de cada waypoint foi medido nessa pose, e é
justamente nas curvas onde o cálculo falha que ele entra), a ida da Fada até a
porta, e a ida ao vendedor.

### A VENDA: o clique da BC não transfere, e isso foi medido

    primeiro link do diálogo, no NPC da HH ....... cliente (302, 361)
    `vendor_purchase_tab` da BC .................. cliente (282, 395)
    `vendor_sell_tab` da BC ..................... cliente (266, 430)

Os links do diálogo ficam a ~34 px um do outro, e a posição do **primeiro**
depende de quantas linhas de texto o NPC escreve antes deles. O
`Roaming Apothecary` escreve duas linhas e tem dois links, então o "Sell Item"
dele cai por volta de (302, 395) — 35 px acima e 36 px à esquerda de onde a BC
clica.

É exatamente o que `clicar_link` já documentava: *"os links do diálogo mudam de
posição conforme o texto do NPC, por isso são localizados por imagem e não por
deslocamento fixo"*. **Este caso é a prova.**

Então `_onde_clicar_no_link_de_vender` virou GANCHO: a BC devolve a coordenada
dela (comportamento intacto), a HH acha o link por imagem. Falta recortar
`link_sell_item.png`; sem ele a venda RECUSA e diz no log o que fazer. Um erro
aqui não faz o personagem andar — o ponto errado cai dentro da janela do
diálogo, não na cena —, mas a venda não abre e a bolsa continua cheia.

E a venda da HH **não gasta item de retorno e não abre o painel de arredores**:
o vendedor está no waypoint da porta. Os dois estão travados por teste.

---

## 9. O QUE AINDA NÃO ESTÁ MEDIDO

Registrado aqui para não virar palpite depois:

1. ~~Nomes de área DENTRO da cave~~ **FEITO em 26/09/2026, pelo log.** 22.701
   leituras de `Memory.location()` com a posição dentro da caixa da cave, e
   cada waypoint levou o nome mais lido a até 6 unidades dele:

   | área | waypoints |
   |---|---|
   | `Happiness Hall Dungeon` (rótulo da TELA) | Fa-Yuan 1–9 |
   | `Happiness Hall Visitor Room` | Fa-Yuan 10–20, Dupla 1–4 |
   | `Happiness Hall Cella` | Dupla 5–14, Green Robmaster 1–3 |
   | `Happiness Hall Main Hall` | Green Robmaster 4–6, Purple 4–11, a saída |
   | `Happiness Hall Subway` | Green Robmaster 7–11, Purple 1–3 |

   **O que 03/09 concluiu errado:** que o ponteiro nunca devolve nome de sala.
   Só a entrada tinha sido vista — e ali ele devolve mesmo o nome de fora,
   `Black Wind Camp Dungeon`; a sala aparece depois de pisar nela. As quatro
   salas entraram no catálogo (`lugares.AREAS_HH`), e a da entrada fica com o
   rótulo da tela. **O nome continua sem decidir dentro/fora:** na porta, do lado
   de fora, a memória segura `Happiness Hall Main Hall` em 2.299 de 2.358
   eventos. Travado por `test_mapa_hh` (removido em 06/10/2026).
2. **Os nomes exatos dos 4 bosses**, para a trava por identidade. Continuam sem
   medição — e é por isso que `lutar_contra_um_boss` **não tem** portão de
   nome (ver seção 11).
3. ~~A coordenada do `Roaming Apothecary`~~ **FEITO** — (475,450), seção 8.1.
4. ~~O template do link `West Suburb of Stone City` e a seta de rolagem.~~
   **FEITO** em 03/09/2026 — ver seção 8.1. Falta só `link_sell_item.png`.
5. ~~O ponto de spawn interno.~~ **CONFIRMADO NA TELA** em 03/09/2026: o print
   mostra `Happiness Hall Dungeon [55, 33]`, exatamente o `insidexY` do Lua. E
   o usuário confirmou que é sempre esse par — *"o X e Y é igual e sempre vai
   entrar nesse X e Y pois é o padrão do jogo"*.

---

## 10. O QUE FOI CONSTRUÍDO (01–02/09/2026)

### 10.1 As cinco promoções, e o que cada uma custou

A HH não escreveu uma linha de motor. O que ela fez foi FORÇAR a separação
entre "o que é do jogo" e "o que é da Bewitcher Cave" — separação que sempre
devia existir e que só ficou visível quando apareceu um segundo leitor.

| # | promoção | linhas movidas | atrito real |
|---|---|---|---|
| 1 | `core/rota.py` | ~250 | nenhum: função pura sobre coordenadas |
| 2 | `bot/navegacao.py` | 1964 | UM ponto — `tolerancia_do_waypoint`, que virou `Navigator(ctx, mapa)` |
| 3 | `bot/ui_do_jogo.py` | 2103 | nenhum: 29 métodos genéricos contra 13 da BC |
| 4 | `bot/combate.py` | 3970 | CINCO métodos tocavam a cave, quatro deles só em constantes |
| 5 | `bot/vendedor.py` | ~1200 | três ganchos: quem é o vendedor, de onde se clica, qual UI |

**O acoplamento era muito menor do que parecia.** A estimativa inicial falava de
"rachar dois arquivos de 4000 e 2000 linhas"; na prática, dos 50 métodos
genéricos do combate, só um precisou de trabalho de verdade.

### 10.2 Os defeitos que a promoção revelou — e um que ela criou

Estes não são incidentes do processo: são o preço de mexer em código que roda
por horas, e cada um deles ficou travado por teste.

1. **`_ultimo_alvo_morto_id` desapareceu.** O primeiro fatiamento do combate
   indexou os métodos por NOME num dicionário — e aquele nome existe duas vezes
   (property e setter). O getter foi sobrescrito pelo setter, em silêncio.
   *Trava:* um teste compara o conjunto de métodos antes e depois do split.

2. **A BC importou os interruptores POR VALOR.** Ver a seção da armadilha da
   reexportação em `docs/INVARIANTES.md`.

3. **`_open_npc` ficou no motor chamando métodos que foram para a BC.**
   `test_sem_chamada_orfa` pegou — ele varre `self.<nome>` sem `<nome>` na
   classe, e existe exatamente para o defeito que só aparece com o jogo aberto.

4. **`account_dialog.py` importava uma constante que mudou de módulo, e a suíte
   inteira passou.** 1598 testes verdes, e a janela de editar conta não abriria.
   Nenhum teste importava a GUI nem a ponte web. *Trava:*
   `tests/test_as_interfaces_importam.py`, que também confere a PARIDADE entre
   as duas interfaces — "fiz só num lado" agora reprova.

### 10.3 O que a HH faz de diferente da BC, por desenho

| | Bewitcher Cave | HH |
|---|---|---|
| bosses | 1, com duas fases | 4, em sequência |
| forma na rotina | par de estados por fase | **LAÇO** sobre `TRECHOS_DOS_BOSSES` |
| chegada | Fay → Ghost Din Woods → Skull Herald | Fay → **West Suburb** (rolando a lista) → Mutual Quest Woman → Elite Axe Monk Soldier |
| vendedor | Rich Man, em Stone City (gasta pedra/token) | Roaming Apothecary, ao lado da porta |
| ciclo de time | reset entra e sai antes da cave | **solo:** igual à BC · **fada:** as duas entram, o ciclo fecha ao sair |
| alvo proibido | Cemetery Guard | nenhum conhecido |

Os quatro bosses como LAÇO é a decisão de forma mais importante: acrescentar um
quinto é **uma linha em `mapa_hh`**, e não dois estados novos mais um `if`.
Travado por teste — nenhum nome de estado termina em dígito.

### 10.4 O que AINDA FALTA para a HH rodar de ponta a ponta

Em ordem de bloqueio:

1. ~~Os três templates da entrada.~~ **FEITO** em 03/09/2026 (seção 8.1).
   Falta **um**: `link_sell_item.png`, o texto "Sell Item" do diálogo do
   `Roaming Apothecary`. Sem ele a entrada e o farm funcionam; só a venda
   recusa, e o log diz o que falta.
2. **A TECLA DE SEGUIR**, para o modo HH+Fada. `KeyBinds.follow` nasce VAZIA
   porque o cliente não tem atalho padrão para o follow: configure no jogo e
   repita em *Editar conta > Teclas > Seguir*. Sem ela a Fada avisa uma vez e
   acompanha sem seguir — ela continua curando de onde estiver.
3. ~~A área interna~~ (medida em 26/09/2026, seção 9, item 1) e **os nomes dos
   quatro bosses** (item 2), que não bloqueiam e melhorariam o log.

### 10.5 O modo HH+Fada, e a lacuna que ele quase teve

**Está completo.** A Fada viaja pela MESMA rota do líder, espera o aviso dele no
mural, entra atrás, e acompanha pela tecla de seguir do jogo — que é o que o bot
em Lua faz, e é a parte dele que estava certa.

A sexta promoção saiu daqui: `app/fada.py` → **`bot/fada.py`**. Foi a mais
barata das seis, porque a `FadaDoTime` **já era completamente injetada** — não
recebe `BotContext`, não abre memória, não conhece supervisor. Mover foi trocar
`...core` por `..core`.

**A LACUNA, e ela é instrutiva.** A primeira versão do portão chamava só o
acompanhamento e dava `continue`. A Fada seguiria o líder pela cave inteira e
**nunca curaria** — e a docstring dizia que compunha com a `FadaDoTime`, o que
tornava a leitura do código *mais* enganosa, não menos.

Nenhum teste de comportamento pegaria isso: não havia comportamento errado,
havia uma peça que simplesmente não era chamada. O que fechou foi
`FadaDoTime._uma_volta` — um giro do laço de cura, chamado de dentro do laço de
seguir. **As duas na mesma volta**, porque dois laços concorrentes na mesma conta
seriam duas mãos no mesmo teclado. E a cura vem ANTES do follow na volta: quem
espera cura está tomando dano agora.

O ciclo de time continua sendo do LÍDER, e não dela. Duas contas decidindo
desfazer o mesmo time é uma corrida cujo resultado é um time desfeito no meio da
cave — testes proíbem a Fada de chamar `sair_do_time`, de percorrer waypoints e
de lutar.

---

## 11. A REVISÃO DE 03/09/2026 — três defeitos de transição

Auditoria pedida pelo usuário depois de rodar a HH. Os três sintomas tinham
causas independentes, e cada um virou trava.

### 11.1 Vazamento de estado: ligar a HH marcava a caixa do BC

`Account.farms` significava "o BC está ligado" quando existia uma cave só; virou
`bc_farm or hh_farm` **sem revisar quem lê**. Quatro leitores ficaram com o
significado antigo:

| leitor | efeito |
|---|---|
| `supervisor` (resumo) | publicava `farms` no campo `farm` → o espelho ao vivo **marcava a caixa do BC** |
| `context.raise_if_stopped` | desmarcar o BC com a HH ligada **não cortava a fase no meio** |
| dois status + o rótulo do editor | diziam "BC farm" para conta só de HH |

O primeiro é o sintoma visível; **o segundo é o que ninguém teria visto.**

`farms` fica com o significado honesto — ELEGIBILIDADE, "esta conta está ocupada
farmando?" — e `Account.cave_ligada` responde QUAL, na ordem do despacho.
`ctx.cave_em_farm` diz quem está no ar, e a parada confere o interruptor dela.

### 11.2 Configuração gravada e ignorada

As duas interfaces gravavam `settings.hh.*`; o bot lia `settings.bc.*`. O usuário
pôs `attack_delay = 0,1 s` na HH e o bot atacava com os 0,5 s do BC.

E o pior não era número: **`TeamService` lia `settings.bc.reset_nick`**. Com o
`bc.reset_nick` vazio, `montar_time()` devolvia `False` na primeira linha → a
rotina caía em RECUPERAR → laço, para sempre. **A HH nunca montava time, e sem
time os bosses não renascem.**

`AccountSettings.cave(nome)` + `ctx.cave` resolvem pela cave em execução. Os dois
`Config` têm os MESMOS nomes para os quatro campos do motor, travado por teste —
nome diferente obrigaria um `if` por cave dentro do motor.

### 11.3 Combate empobrecido, e uma luta que se zerava

A HH passava `alvo_esperado` com os rótulos de **comentário** do bot em Lua. O
portão de nome devolve `acabaram` para nome diferente do esperado — certo numa
fase multi-mob, errado num boss único. **A luta terminava na primeira leitura de
nome, sem um golpe, reportando vitória.**

O ritual do BC subiu para `CombatEngine.lutar_contra_um_boss` e serve as duas.
`curar_antes_do_boss` também — e ela **não existia** no `self.combat` da HH:
`AttributeError` no primeiro boss, com a suíte inteira verde.

### 11.4 O padrão que apareceu quatro vezes

`Api.alternar_hh` inexistente · a Fada montada e não ligada · `_open_npc`
chamando método que ficou na BC · `curar_antes_do_boss` fora do motor.

**Suíte verde não prova que as peças estão LIGADAS.** As quatro travas são
estruturais, porque não há comportamento errado para observar — há uma ligação
que não existe:

| trava | o que cruza |
|---|---|
| `test_a_ponte_web_expoe_tudo.py` | todo `chamar("x")` do JS × os métodos da `Api` |
| `test_as_interfaces_importam.py` | os módulos de interface importam, e há paridade entre as duas |
| `test_config_da_cave_e_lida.py` | todo campo do `HHConfig` × um leitor no bot |
| `test_hh_combate_nivelado.py` | todo `self.<colaborador>.<nome>` × a classe real |
| `test_hh_nao_vaza_para_o_bc.py` | todo uso de `.farms`, pelo AST, com o motivo declarado |
| `test_ecossistema_isolado.py` | estragar uma cave não muda a outra (runtime) |

### 11.5 E uma lição sobre os próprios testes

Comparar posição de TEXTO para verificar ordem de execução falhou **sete vezes**
nesta revisão: a docstring do método cita os nomes justamente para explicar a
ordem, e `str.index` encontra a explicação antes do código. Toda verificação de
ordem passou a ser por AST (`_em_ordem`), e `ast.walk` **não** preserva ordem de
código — precisa de `lineno`.

---

## 12. A SESSÃO DE 03/09/2026 — DOIS LOOPS INFINITOS, UM CRASH, E O DESENHO
##     DA PREPARAÇÃO

Esta seção é o resultado de uma sessão de `/grilling` com o usuário (cinco
rodadas) mais a leitura do log de produção de 03/09. Tudo aqui foi **medido** —
no log, no print do jogo, ou no código do bot em Lua.

### 12.1 O crash que reiniciava o bot na porta a cada 5 s

`hh/routine._garantir_o_time` fazia `self.team.in_team()`. **`in_team` é
`@property`**, e com o jogo aberto isso é
`TypeError: 'bool' object is not callable`. A exceção subia até o supervisor,
que soltava o controle e recomeçava a sessão.

O log de 19:02 mostra o ciclo inteiro seis vezes em 21 segundos: *"Logado
como..."* → *"Iniciando HH"* → `situar` → `preparar` → *"já estou na porta"* →
`entrar` → crash → *"Soltando o controle"*.

**A suíte inteira passava.** O teste irmão
(`test_toda_chamada_em_colaborador_da_HH_existe`) só conferia se o NOME existe
na classe — e existe. O que não existe é o direito de chamá-lo. O teste novo
(`test_a_HH_nao_CHAMA_propriedade_de_colaborador`) lê o AST, junta só os
`self.<colaborador>.<nome>(...)` **com parênteses**, e reprova os que são
`@property` na classe real.

Passou a usar `estado_do_time`, que devolve `None` quando a leitura falha em vez
de achatar "não estou" e "não consegui ler" no mesmo `False` — o próprio
`bot/team.py` documenta que esse achatamento já custou caro uma vez.

### 12.2 Os dois loops infinitos — o mesmo defeito, duas geometrias

O usuário relatou o bot "indo e voltando várias vezes" em (227,186) e depois em
(507,107). São o **mesmo defeito**: `core/rota.houve_rollback` perguntava *"qual
waypoint está mais perto do personagem"* quando a pergunta é *"ele foi jogado
para trás"*. Numa rota que só avança as duas coisas coincidem; numa rota que
volta pelo mesmo corredor, não.

| trecho | geometria | por que o mais próximo mentia |
|---|---|---|
| 1 | wp10 (209,182) e wp11 (207,186) a **4,5** unidades — menos que a tolerância de chegada (7) | o bot cruza os dois de uma vez, o índice vai para 12, e o mais próximo continua sendo o 10 |
| 4 | wp13 (510,126) é uma **espora**: desce 19 para depois subir 33 até o wp14 (509,93) | andando de 13 para 14 o personagem passa de novo pela altura do wp12 (507,107) |

Em ambos: "voltei" → relança a navegação → o destravamento escolhe o vizinho de
trás → recruza → "voltei". Para sempre. O log de 19:39 tem 40 voltas em 15 s.

**Os dois pontos são legítimos** — o bot em Lua usa os mesmos, e o `via` de cada
um é diferente (o ponto existe para virar a direção do clique no minimapa, não
para andar 4 unidades). O errado era a régua.

**A correção:** quem decide é o **trecho atual**. Estar em cima da reta que liga
o waypoint anterior ao alvo é a definição de "estou indo para onde mandaram".
Distância ao trecho nos dois casos medidos: **2,3** e **0,7** unidades, contra
as 12 de `NA_ROTA` — a mesma régua que o resto do módulo já usa. Número novo,
nenhum.

O rollback de verdade continua sendo pego: teleporte para trás fica **longe do
trecho atual E perto de um índice bem anterior**. Precisa das duas coisas.

**Uma recomendação minha foi reprovada no caminho.** Na rodada 3 eu propus
"olhar o waypoint mais avançado dentro da tolerância". Ela conserta o trecho 1 e
**não conserta o trecho 4**: em (509,115) nenhum waypoint está dentro da
tolerância 7 (wp12 a 8,2; wp13 a 11,0; wp14 a 22). Só o segundo log mostrou
isso.

### 12.3 A preparação sai de fora e vai para dentro

Regra do usuário: *"o uso de SS, o uso de buff, o uso de poção de cura,
qualquer coisa que precisar é só depois que entrar na cave e não fora, como é
feito no bot BC"*. É a **mesma regra** que a Bewitcher Cave segue desde
25/08/2026, e os dois motivos valem igual:

- **tudo isso exige estar a pé**, e montado o jogo IGNORA a tecla sem devolver
  erro — o bot "aperta e nada acontece";
- **entrar é disputado** e pode levar uma hora; nesse intervalo o personagem
  regenera de graça, então curar antes é gastar poção que a espera ia devolver.

| onde | o que acontece |
|---|---|
| `PREPARAR` (fora) | câmera, decisão de venda, montaria para viajar |
| fim de `ATE_A_PORTA` | **o PET** — a única verificação de fora, e só ao CHEGAR |
| `PREPARAR_DENTRO` | curar → buffs → pet → comida → montar (a ordem do BC) |

O pet é conferido **nos dois lugares de propósito**: a tela de carregamento da
instância fica entre eles, e é justamente onde ele some. E a checagem da porta
fica **fora** do laço de tentativas — a rajada pode durar uma hora com uma
tentativa a cada 25 ms.

A contagem da run passa a começar no preparo de dentro: a disputa da porta pode
ter levado uma hora, e contar dali torna o tempo por run comparável.

### 12.4 A rajada de entrada é a do BC

Regra do usuário: *"tem que ficar fazendo as tentativas para entrar, como é
feito em BC, pois são várias e várias tentativas até conseguir entrar, pois pode
estar cheio a cave"*. Quatro coisas vieram de lá:

| antes (HH) | agora (= BC) | o que resolve |
|---|---|---|
| teto de 5 min | **1 hora** | desistir devolve o personagem ao começo do ciclo sem ter feito nada |
| confirmação de 2,0 s | **0,25 s**, passo 0,04 s | enquanto o bot esperava, ninguém estava tentando |
| — | **voltar à coordenada** ao derivar | fora do ponto todo clique erra o NPC, e cada erro empurra mais |
| redescobria sempre | **só na falha mecânica** | instância cheia é a razão NORMAL de não entrar |

Mais duas: percebe que já entrou numa tentativa anterior (o servidor pode
demorar mais que a janela), e escreve uma linha de log a cada 15 tentativas em
vez de uma por tentativa — são milhares por hora.

Estourar o teto volta para `ATE_A_PORTA`, e não para `RECUPERAR`: uma hora sem
entrar não é queda nem morte.

### 12.5 Cada ponto luta do jeito que a natureza dele pede

Medido pelo usuário no jogo: *"no primeiro boss e no 3 (Green Robmaster) tem
mobs ranged, então o AOE não irá funcionar, de resto pode usar o AOE sem
problemas"*.

| ponto | natureza | ritual | AoE | TAB |
|---|---|---|---|---|
| 1 Fa-Yuan | pacote ranged | `limpar_o_combate` | não | do próprio ritual |
| 2 Dupla | dois bosses | `lutar_contra_um_boss` | sim | 2 por morte |
| 3 Green Robmaster | pacote ranged | `limpar_o_combate` | não | do próprio ritual |
| 4 Purple | boss único | `lutar_contra_um_boss` | sim | 0 |

**Por que a AoE não serve:** a skill de área é de curta distância; o mob ranged
fica parado longe atirando e a área passa embaixo dele. Girar AoE ali é gastar o
tempo da rotação sem dano, e a luta se arrasta até o teto.

**Por que o pacote usa outro ritual:** o que encerra a luta é a lista acabar, e
cada morte pode ou não ser a última. `limpar_o_combate` mata UM, **para e olha a
flag por três segundos**, e só então TAB para o próximo — que é exatamente a
coreografia do `hh.killAtPosition` do Lua, com as três skills normais
(probe/burning/bash) e nenhuma de área. A pausa é como se descobre o fim sem
puxar mob novo.

O TAB do mapa é **0** nos pacotes por motivo OPOSTO ao do boss único: lá quem dá
o TAB é o próprio `limpar_o_combate`. Dois donos do mesmo TAB gastariam dois por
morte, e o segundo miraria quem está FORA do combate.

### 12.6 Cinco segundos para engajar — e o que isso custa

Regra do usuário: *"sempre que tiver em um waypoint de ataque deve esperar no
máximo 5 segundos para entrar em batalha, caso não entre em batalha pode
continuar para os próximos waypoints"*, e ele confirmou que **vale no ponto do
boss também**.

É o que torna barato refazer um trecho depois de uma morte: ponto vazio não
engaja, e o bot passa reto em 5 s.

**O custo está registrado porque eu levantei e o usuário reafirmou:** um boss
VIVO que demore mais de 5 s para agredir é pulado, e a run perde esse boss. Eu
tinha recomendado apertar TAB depois dos 5 s (o que o BC faz) para distinguir
"ponto limpo" de "boss lento"; o usuário escolheu seguir direto. O log diz em
voz alta quando acontece, para dar para conferir no jogo se acontece de verdade.

### 12.7 Voltar ao ponto, e o que já foi feito

**Voltar ao ponto depois de matar** (o Lua faz o mesmo em `hh.killAtPosition`):
mob ranged não vem até o personagem — é o personagem que anda até ele. Sair do
ponto desalinha o trecho seguinte, e foi assim que o rollback falso apareceu no
trecho 1.

**O progresso dos bosses** é lembrado em memória, volátil (regra do usuário:
*"não precisa ser persistente, só verificar enquanto está com o bot aberto"*), e
**zerado ao sair da cave** — o desfaz-refaz do time ressuscita os quatro.

E a retomada respeita o **trecho em andamento** em vez de escolher pelo waypoint
mais próximo: os quatro trechos se cruzam no mapa, e quem morre no trecho 3
revive perto do trecho 1. Escolher pela distância refaria bosses já mortos e
encontraria as salas vazias.

Junto veio o conserto de `RECUPERAR`, que fazia `self._trecho = 0` — jogando
fora o progresso da run em toda queda.

### 12.8 Curar exige estar fora de batalha, e a saída é matando

Regra do usuário: *"para se curar tem que estar fora de batalha"*. Perguntado o
que fazer estando em batalha com a vida baixa, ele escolheu **matar**: *"você
deve matar os mobs até sair de batalha"*.

O trajeto já abortava sozinho abaixo de `emergency_pct` — é
`Navigator._manutencao_em_movimento`, código compartilhado que a HH já herdava.
O que faltava era o **depois**: `RECUPERAR` agora mata até sair de combate e só
então bebe. Não saiu no teto? A cura fica para a volta seguinte — "não consegui"
devolve o controle em vez de travar a conta.

**Usa o limiar de EMERGÊNCIA, não o normal.** Os mobs da HH são fracos (é a
razão que o usuário deu para curar menos) e com o limiar normal a run passaria o
tempo bebendo.

**A cura entre os bosses saiu.** Era o terceiro momento de cura no mesmo ponto —
`curar_antes_do_boss` já faz o top-up no começo do trecho seguinte, e entre os
dois só há o tempo de andar — e sentar já tinha sido medido e reprovado na BC.
Sobraram três momentos: a entrada, o top-up antes de cada boss, e a emergência.

### 12.9 A saída — o estado que não saía

`_do_sair` andava até (529,119) e declarava a run concluída, **sem falar com NPC
nenhum**. O personagem ficava dentro, e a "run seguinte" começava a tentar
entrar numa cave em que já estava.

Medido no print: o diálogo se chama **`Servant Child`**, o texto é *"Don't beat
me. I'm just a servant of here, if you want to leave here, I can help you..."* e
o link verde é **"Leave Happiness Hall"** (`link_leave_hh.png`). O clique
direito é (708,300) na base 1024×768.

**O padrão é o da entrada, e não o do Lua.** Ele dá TRÊS cliques direitos às
cegas em alturas diferentes (526,298 / 524,325 / 529,361) e depois clica num
ponto fixo do diálogo, porque não sabe ler a tela. Um clique que erra o NPC cai
no chão — e clique no chão faz o personagem ANDAR, saindo do ponto de onde o NPC
é alcançável.

Insiste até a POSIÇÃO confirmar (-342,-288), como o Lua também faz. Teto de 5
minutos e não de uma hora: entrar disputa vaga com outros jogadores e depende de
eles saírem; sair não depende de ninguém.

A confirmação da saída espera **3 s**, contra 0,25 s da entrada, e a diferença é
de propósito: a entrada é disputada e esperar ali é tempo em que ninguém está
tentando; a saída paga a troca de mapa inteira uma vez por run.

### 12.10 O ponto onde os mobs bloqueiam

O (232,188) aparece em dois arquivos do Lua com a mesma instrução —
`travel.lua` (*"em 232,188 matando os mobs que bloqueiam"*) e `hh.lua` (*"ataca
mobs em 232,188 até não ter alvo"*). É uma passagem estreita, e um mob parado
nela faz a navegação bater na geometria.

**A diferença contra o Lua é medida:** ele mata ali sempre que está a pé, porque
não lê a flag de combate. Nós lemos — então só paramos se o combate JÁ começou.
Numa volta em que o ponto está limpo isso não custa clique nem captura de tela.

Para isso o navegador ganhou um gancho opcional `ao_chegar`. **Sem gancho o
comportamento é exatamente o de antes**, e é assim que o BC não muda. O gancho
vale para os waypoints ATRAVESSADOS também: a montaria cruza dois ou três numa
leitura só.

`WAYPOINTS_QUE_BLOQUEIAM` é um conceito **diferente** de
`WAYPOINTS_PROBLEMATICOS`: aquele alarga a tolerância de chegada onde a
geometria não deixa encostar, este é sobre MOBS. Os dois calham de valer para o
mesmo ponto hoje, e é por isso que misturá-los seria fácil e errado.

---

## 13. A SESSÃO DE 04/09/2026 — QUATRO DEFEITOS NO LOG, E A VERIFICAÇÃO DUPLA

Tudo aqui saiu do log de produção de 03/09 (23:22 → 00:06) ou de medição do
usuário no jogo.

### 13.1 A correção que abre a seção: o nome do lugar é o mesmo dentro e fora

**`Memory.location()` devolve `Black Wind Camp Dungeon` DENTRO e FORA da cave.**
A linha que confirma a entrada diz, literalmente:

    Entrada na HH confirmado em 0 ms: (55, 33) | local Black Wind Camp Dungeon

Em 673 menções do log é a **única** string de lugar. Os nomes
`Happiness Hall Dungeon` e `Happiness Hall Main Hall` da seção 12 são o rótulo
do canto da **TELA**, e foram registrados ali como se fossem leitura de
ponteiro. Não são.

A consequência é a regra: **quem responde "dentro ou fora" é a COORDENADA**, e o
símbolo passou a se chamar `ROTULO_DE_TELA_DA_CHEGADA` para não sugerir o
contrário.

### 13.2 Os quatro defeitos

| # | o que era | evidência |
|---|---|---|
| 1 | **`FarmDesligado` escapava.** A HH não capturava em lugar nenhum; a exceção subia ao supervisor como "Erro inesperado na sessão" e derrubava tudo | **15 vezes em 33 min**, cada uma refazendo login, janela e contexto |
| 2 | **`NOME_DO_ALVO_PROIBIDO` é `None` no motor** e três pontos chamavam `.lower()` nele | 3 sessões derrubadas, todas em `limpar_o_combate` — **regressão da véspera**, quando a HH passou a usá-lo |
| 3 | **`nav.destravar_o_combate` nunca foi ligado na HH** (só `bc/routine.py:424` liga) | 23:44: *"estou EM BATALHA… não tenho destravamento ligado; sigo insistindo"* — **41 s** parado |
| 4 | **O reinício perdia o trecho em andamento** | 23:40:14 pulou do Fa-Yuan direto para o Dupla |

O #4 é consequência dos #1 e #2: sem os crashes, a sessão não se reconstrói. O
usuário já tinha decidido (03/09) que o progresso **não** é persistente, e os
5 s de espera em cada ponto de batalha cobrem o resto.

O #3 é o **quarto** caso desta integração de peça construída e nunca ligada. Os
outros três: a Fada que não curava, o `Api.alternar_hh` ausente, e o
`curar_antes_do_boss` que não existia no motor.

**O teste que guardava o #1 pedia a coisa errada.** Ele exigia que
`Disconnected` **não aparecesse** em nenhum `except` da HH. Quando o laço ganhou
um `except Exception` (para não morrer por defeito de um estado), esse
`except Exception` passou a engolir `Disconnected` — e a forma de impedir isso é
justamente capturá-lo antes e relançar, que era o que o teste proibia. Agora ele
trava o comportamento (**capturar pode; engolir, não**) e tem um irmão que
confere a ORDEM dos handlers.

### 13.3 O bot entrava na cave e saía na mesma volta

Regra do usuário: *"se for Black Wind Camp Dungeon e X acima de 0 entrou na cave
e precisa parar as tentativas na hora, pois no mesmo ângulo que entra, ele sai"*.

**Não era lentidão de detecção** — o log mostra a entrada aparecendo na memória
em **0 ms**, com as duas tentativas anteriores dizendo "ainda em (-343,-288)".

Era o **par de cliques não ser atômico**: entre o clique direito e o clique no
link há a espera do diálogo, que o log mede em 180–420 ms. Quando uma tentativa
acertava, o personagem entrava — e a tentativa seguinte clicava com direito no
mesmo ângulo, que **dentro** da cave é o NPC de saída. O diálogo abria (então a
conferência dizia "pode clicar") e o clique caía em "Leave Happiness Hall".

`_abrir_dialogo_e_clicar` ganhou `ainda_vale`, chamado depois de o diálogo abrir
e antes do clique no link. A HH passa `_ainda_estou_fora`, que lê a POSIÇÃO —
microssegundos, que é o que torna barato perguntar entre dois cliques. Sem
leitura, **segue**: bot mudo na porta é pior que o defeito.

### 13.4 A verificação dupla — nome E coordenada

Regra do usuário: *"é importante verificar a localização por ponteiro e a
coordenada por ponteiro, fazer a verificação dupla"*. Nenhum dos dois basta:

- **o nome não separa dentro de fora** (§13.1);
- **a coordenada não separa as etapas de fora**, porque o teleporte da Fay
  espalha o ponto de chegada — e o usuário foi explícito: estando em
  `West Suburb of Stone City` deve-se seguir dali *"mesmo que o X e Y não esteja
  certo"*.

A divisão de trabalho em `mapa_hh.etapa_pelo_lugar`: a **coordenada** responde
"dentro ou fora" (é a leitura que nunca falhou em nenhum log, inclusive nos
episódios de nome preso); o **nome** responde "quão longe da cave estou, do lado
de fora".

| etapa | como se chega nela |
|---|---|
| `ETAPA_DENTRO` | posição na caixa `((55,17),(585,246))` |
| `ETAPA_NA_PORTA` | a até 30 unidades de (-342,-288) |
| `ETAPA_NA_VIZINHANCA` | nome em `West Suburb of Stone City` ou `Outside Black Wind Camp` |
| `ETAPA_LONGE` | o padrão — qualquer outra coisa |

O ganho: estando depois do teleporte, o bot **pula a Fay** e vai direto pelos
arredores. Não é só economia de dois painéis — refazer o teleporte estando do
outro lado dele levaria o personagem de volta para Stone City, **andando para
longe da cave**.

`ETAPA_LONGE` como padrão é o desfecho seguro: nome desconhecido (`Wei's
Village`, `Bothy`, um mapa novo) manda fazer a viagem inteira, que funciona de
qualquer lugar. **"Não sei" custa uma viagem, nunca um clique no lugar errado.**

### 13.5 O beco sem saída do ponto do boss

Medido pelo usuário: chegou no X/Y do boss, o bot desmontou para lutar, o
servidor lagou e devolveu o personagem para outro X/Y. A rotina concluía "não
estou no ponto" e voltava para `ATE_O_BOSS` — que começa exigindo montaria. E
**em batalha o jogo recusa montar**. O bot apertava a tecla contra uma recusa,
sem saída.

Resposta do usuário: *"é importante identificar se está em batalha e sair
matando os mobs até sair de batalha, então vai matando 1 por 1, até a flag de
batalha ficar false"*. É `limpar_o_combate`.

E **não muda de estado**: a volta seguinte relê a posição e decide de novo —
matar pode ter bastado sozinho, porque o personagem persegue o mob e às vezes
volta para dentro da tolerância.

### 13.6 No meio da cave não se verifica nada

Regra do usuário: *"as verificações são somente na entrada da cave… só naquele
waypoint inicial você faz as verificações e usa os buffs"*.

É o mesmo motivo que tirou o preparo de FORA da cave, um degrau adiante: tudo
isso exige estar **a pé**, e a pé no meio da cave é o trem de mobs encostando.
Quem chega ao preparo sem ser pela porta morreu e reviveu dentro, ou abriu o bot
com a run em andamento — e nos dois casos o que urge é voltar a andar.

**A montaria não é "verificação"** e continua nos dois ramos: é a condição para
andar, e a pé o personagem não chega no boss.

O portão é `acabei_de_entrar`, e a régua não é número novo: a entrada sempre
deposita em (55,33), o log leu (55,34) um segundo depois, e o primeiro waypoint
fica a 26 unidades. `rota.NA_ROTA` (12) é a régua que o core já usa para a mesma
pergunta.

### 13.7 A saída remedida

    ponto  (529, 119) -> (527, 124)
    clique (708, 300) -> (626, 526)

Do ângulo antigo a **montaria** do personagem ficava na frente do NPC e comia o
clique. Os dois números andam juntos porque o clique é posicional na cena 3D.

E veio a regra que faltava: a navegação declarava o trecho concluído dentro da
tolerância de **rota** (7 unidades), e o bot clicava dali. Sete unidades bastam
para o clique pegar **outro NPC** que fica por perto — e aí o personagem caminha
até ele, saindo do único ponto de onde o `Servant Child` é alcançável.

Agora vale a mesma régua da porta da cave: chega no ponto primeiro, e
`tentar_sair_da_hh` recusa clicar de fora dele.


## 14. A MIRA DA HH — F1 + TAB (08/09/2026)

### O sintoma, relatado pelo usuário

> *"dentro de HH tem vezes que o personagem acaba se auto selecionando ou
> seleciona o pet e quando isso acontece, ele nao seleciona automaticamente
> outro mob automaticamente, entao e importante identificar isso e dar um TAB
> nesses casos, ou faz o seguinte, pressionar F1 que é a tecla de auto seleçao
> e depois dar TAB, assim garante que vai selecionar o mob mais perto"*

E o bot ficava batendo em nada: a rotação girava, a flag de combate continuava
alta porque os mobs seguiam atacando, e o alvo na mira não perdia HP nunca. A
luta só terminava pelo teto.

### Por que DOIS toques, e não só o TAB

O TAB é **cíclico**: ele avança a partir de onde a mira está. Presa no próprio
personagem ou no pet, um TAB sozinho avança para "o seguinte naquele ciclo",
que pode ser o pet de novo.

`keys.self_target` (F1) mira o PRÓPRIO personagem — um estado conhecido e
sempre o mesmo. O TAB dali avança de um ponto fixo, e é isso que torna a
aquisição repetível em vez de depender de onde a mira estava.

**Sem a tecla, só o TAB.** Conta sem `self_target` configurada continua
funcionando — pior, mas funcionando.

### Duas perguntas diferentes, duas respostas

| momento | quem resolve | por quê |
|---|---|---|
| **abertura** de toda luta | `HHRoutine._mirar_o_primeiro_mob` — F1+TAB **sem condição** | o gesto custa duas teclas e acerta sempre; conferir cada caso possível custa leitura e acerta menos |
| **meio** da luta | a MORTE do alvo, e mais nada — TAB imediato e de volta a bater | *"as batalhas devem ser fluidas como exemplifiquei no Boss 2"* |

O usuário fechou a primeira linha no mesmo dia: *"sobre começar a atacar eu
realmente acho que apertar F1 e depois dar o primeiro TAB vai ser o mais
eficiente para atacar os mobs corretos"*.

### O detector de meio de luta foi construído e SAIU

Primeira versão tinha uma segunda régua: contar leituras com o HP do alvo
parado e reancorar depois de 20 delas (3 s). Ela nunca chegou a rodar em
produção porque o usuário cortou o desenho no mesmo dia:

> *"o F1 + TAB e apenas para evitar problemas no incio da batalha, mas as
> batalhas devem ser fluidas como exemplifiquei no Boss 2"*

E o argumento é o certo: a régua lia o HP a cada volta do laço para decidir se
trocava de alvo, e isso é **uma pergunta no meio do caminho** — exatamente o que
a regra global de combate da HH tirou de lá quando substituiu
`limpar_o_combate`. Um caso raro (pet de nível baixo na mira) não paga uma
condição dentro do laço mais quente do bot.

### A exceção à regra "F1 NUNCA SAI EM BATALHA"

`combate.py` tem essa regra no alto do arquivo, e o motivo é medido: **F1 larga
o alvo**, e quem larga o alvo no meio da luta bate no vazio. Foi por ela que a
cura por skill saiu de dentro da batalha.

A abertura da luta na HH **viola a regra de propósito** — ali largar o alvo é o
objetivo, e o TAB da linha seguinte é o que fecha o gesto. A diferença entre as
duas situações é uma linha de código: "F1 e pronto" (a bomba que a regra
desarmou) contra "F1 e TAB" (o que o usuário pediu).

Se o TAB falhar, o pior caso era a mira ficar no próprio personagem até a
próxima abertura de luta. **Desde 30/09/2026 a exceção cobre três pontos:** a
abertura, o TAB que não saiu do cadáver (`ao_falhar_o_tab`) e o alvo parado
(5 s sem perder vida ou a mira em mim, só em mob comum). Ver "O alvo parado",
no fim deste arquivo. Em todos é o mesmo gesto, F1 e TAB, nunca F1 sozinho.

### O portão por NÍVEL foi construído e REPROVADO

Primeira tentativa: reconhecer o alvo errado pela faixa de nível. Está medido —
**391 leituras de alvo dentro da HH, todas entre nv26 e nv30**: `Elite Mace
Fatso` nv26, `Elite Play Boy` nv26, `Elite Blackshirt Bandit` nv27, `Elite
Lecher` nv27, `Fa-Yuan` nv27, `Callet Head Young` nv27, `Elite Callet` nv28,
`Elite Black Leopard` nv28, `Zaton` nv28, `Elite Fatal Centipede` nv29, `Green
Robe Master` nv29, `Elite Monk Ranger` nv29, `Elite Axe Monk Soldier` nv30.

**O que reprovou o portão foram duas coisas.** A primeira: o usuário informou
que *"o pet pode ser level 35 ou menos, vai depender do pet do usuario, mas
atualmente o level maximo de um pet é 35"* — a faixa do pet (≤35) **sobrepõe**
a dos mobs (26–30), então o portão pegaria o personagem (nv88, sempre) e só o
pet de nv31 a 35. A segunda, decisiva: com a abertura incondicional o portão
fica **sem pergunta para responder** — não há o que conferir antes de um gesto
que acontece sempre.

O dado dos nv26–30 fica registrado aqui porque é medição, e medição não se
joga fora; o código dele saiu por não ter chamador.

## 15. LUTAR MONTADO NOS PONTOS DE PACOTE (07/09/2026)

Texto movido do comentário de `HHRoutine._matar_ate_sair_de_batalha`, verbatim:

> DESMONTAR AQUI EXIGE `permitir_em_batalha` -- E ERA O DEFEITO
>
> `ensure_dismounted()` RECUSA descer enquanto a flag de combate estiver alta
> ("Em combate: ignorando o pedido para desmontar"), e a recusa é certa em
> quase todo lugar: desmontar sob ataque é ficar lento no meio do trem de
> mobs. A exceção são os PONTOS DE LUTA, onde descer é o objetivo -- montado o
> jogo IGNORA a tecla de skill e não devolve erro.
>
> Este laço chamava a versão sem exceção, e chegar no ponto já em combate é o
> NORMAL na HH (os mobs ranged atiram durante o trajeto). Resultado medido pelo
> usuário em 07/09/2026: nos pontos de pacote -- os bosses 1 e 3 -- o
> personagem lutava MONTADO, com dano zero. Os bosses 2 e 4 passavam porque
> `lutar_contra_um_boss` usa `_descer_para_lutar`, que já passa a exceção.
>
> A CORREÇÃO É USAR O MESMO GESTO, e não repetir a chamada com a flag:
> `_descer_para_lutar` também força a barra de atalhos na página 1, que num
> ponto de luta é a diferença entre bater e apertar tecla vazia. Duas cópias do
> gesto divergiriam, e a que ficasse para trás lutaria com a página errada.

## 16. O TRECHO RECOMEÇAVA PELO WAYPOINT 1 (08/09/2026)

### O log

08:13:57. A luta do Fa-Yuan terminou em **(325,152)**, longe do ponto do boss
(272,136). `PontoDoBoss` mandou a run de volta para `ATE_O_BOSS`, e a rotina
reentrou no trecho 1/4 clicando o waypoint **1/22 — (80,42), a 214 unidades**:

```
08:13:57.192 boss        HH: não estou no ponto do Fa-Yuan (estou em (325, 152), o ponto é (272, 136))
08:13:57.254 ate_o_boss  HH: indo para o Fa-Yuan (trecho 1/4, 22 waypoints)
08:14:45.776 ate_o_boss  sem progresso indo para (80, 42) (waypoint 1/22, distância 214) — relançando (1)
08:14:45.778 ate_o_boss  Navegação travada em (278, 124). Vizinhos: 22 em (272,136) a 13 -> 21 em (282,139) a 16
08:14:47.192 ate_o_boss  sem progresso indo para (272, 136) (waypoint 1/1, distância 13) — relançando (1)
```

### Por que a parede

O clique de minimapa vai em **linha reta** e alcança ~17,6 unidades por vez
(`zones.ALCANCE_DO_MINIMAPA`), então um destino a 214 unidades é percorrido por
uma sequência de pontos intermediários **sobre a reta**. A reta de (325,152) até
(80,42) atravessa a divisa das salas da mansão: o personagem andou até bater na
parede e parou em **(278,124)**, a 13 unidades do waypoint 22 e **sem caminho
até ele**. Daí em diante o jogo respondeu `Failed to auto-path` a cada
tentativa, até o destravamento recuar pelos vizinhos.

Relato do usuário: *"o personagem esta indo para uma direção errada... tem uma
parede que divide em salas diferentes... na verdade eu estou quase ao lado
dele, só tem essa parede dividindo"* e *"depois de um tempo ele ate percebe
isso e volta para a rota correta, porem nao deveria ir ali"*.

### A correção

`mapa_hh.onde_retomar` **já existia e nunca tinha sido ligada** — mais um caso
de "suíte verde não prova que a peça está LIGADA". `_do_ate_o_boss` passou a
calcular o waypoint de entrada e a passá-lo em `comecar_em`.

**`comecar_em`, e não fatia da rota.** A fatia leva embora o waypoint ANTERIOR,
que é candidato do destravamento — foi o que apagou o candidato a 10 unidades
no log de (205,31) no BC. Ver `Navigator.seguir_rota`.

**O trecho é refeito com frequência**, e quase nunca do começo: boss longe do
ponto, rollback, personagem arrastado na luta. Recomeçar pelo waypoint 1 era o
caso comum, não o excepcional.

## 17. O TELEPORTE DA FAY, E QUANDO SE PULA ELE

Texto movido do comentário de `HHRoutine._do_ate_a_porta`, verbatim:

> O TELEPORTE DA FAY SÓ SE EU AINDA NÃO PASSEI POR ELE.
>
> Regra do usuário, 04/09/2026: estando em `West Suburb of Stone City` (onde a
> Fay deposita) ou em `Outside Black Wind Camp` (mais perto ainda), *"você vai
> usar o surroundings"* e seguir dali -- **mesmo que o X e Y não estejam
> certos**, porque o teleporte espalha o ponto de chegada e quem responde ali é
> o NOME do lugar.
>
> Pular a Fay economiza dois painéis e um teleporte. E, mais que o tempo:
> refazer o teleporte estando do outro lado dele levaria o personagem de volta
> para Stone City, andando para longe da cave.

## 18. A CADÊNCIA DO DESCARTE DE LIXO (08/09/2026)

### O pedido

> *"sobre jogar o lixo fora de HH, deve ser feito toda vez que termina a run de
> HH, pois pode ocupar muito espaço, entao assim que sai de HH voce ja faz o
> ato de deletar, e quando começa o bot, ao chegar na posição de entrar em HH
> voce faz a primeira limpa, para caso o usuario ja esteja com o inventario
> cheio"*

### Dois momentos, duas naturezas

| momento | quantas vezes | quem faz | por quê |
|---|---|---|---|
| **na porta**, antes de entrar | uma vez por LARGADA da HH | `ManutencaoDaHH.descartar_o_lixo_ao_comecar` | bolsa cheia ali não é lixo desta run -- é o que estava lá antes de o bot abrir, e sem espaço a run inteira não guarda drop |
| **ao sair**, no `MANUTENCAO` | TODA run | `ManutencaoDaHH.descartar_o_lixo` | o drop de uma run já ocupa muito espaço |

**Na porta e não dentro:** limpar já dentro da cave seria descobrir o problema
depois de ele custar — o drop dos primeiros mobs cai no chão por falta de slot.

**Uma vez por largada e não por run:** o descarte de cada run já acontece na
`MANUTENCAO`, logo depois de sair. Repetir na porta abriria a bolsa a cada
volta para nada.

**E "largada" foi corrigido no mesmo dia.** A primeira versão dizia "uma vez
por sessão do bot", e isso deu defeito na hora do teste:

> *"eu estou testando desativar HH e ativar de volta para ver se esta limpando
> corretamente o inventario com o delete, mas nao esta executando sempre"*

O motivo: a rotina da HH é criada uma vez e **guardada** pelo supervisor
(`_rotina_da_hh`), porque o estado dela diz em que trecho a run está — ela
sobrevive a desligar e ligar o farm, e com ela sobrevivia a memória de que a
limpa já tinha acontecido. Agora a largada chama
`ManutencaoDaHH.a_hh_comecou()` (o gancho `HHRoutine._antes_do_laco`, que o
`run` comum das caves chama na entrada), e cada largada tem direito à sua
limpa. O reset é no `run` e não num estado porque desligar/ligar o farm não
passa pela máquina de estados.

**A memória é do objeto**, que vive enquanto o bot está aberto — mesma escolha
do Histórico de Quedas, e é o que o usuário pediu em 04/09/2026: *"não precisa
ser persistente, só verificar enquanto esta com o bot aberto"*.

### O que NÃO mudou

As duas travas do descarte continuam de pé, e a primeira limpa passa pelas
mesmas: a flag da conta (`hh.deletar_lixo`, que nasce **desligada** porque
apagar é irreversível) e a pasta só da HH (`deletador.PASTA_DO_LIXO_DA_HH`) --
a lista global serve o APP e a BC, e o que é lixo numa cave é mercadoria na
outra.

## 19. A TRAVA DO RESETER NA HH (08/09/2026)

Ver `docs/decisoes/reset-de-time.md`, Decisão 10 — a trava é a mesma do BC,
promovida para `bot/espera_do_reseter.py`. O que é da HH é **onde** ela fica:
`_garantir_o_time`, depois do `estado_do_time` e antes do convite.

Também mora ali o porquê de `estado_do_time` e não `in_team`: a diferença é o
`None`, e "não sei" tem o mesmo desfecho de "não estou" — tentar montar. Montar
estando em time é barato; entrar sem reset é achar a cave vazia da segunda run
em diante. E essa linha já derrubou o bot uma vez, com `in_team()` chamado numa
`@property` (`TypeError: 'bool' object is not callable`, log de 03/09/2026,
19:02 — a sessão estourava e o bot reiniciava na porta a cada 5 s).

## 20. TODO COMBATE DA HH ABRE COM F1 + TAB (08/09/2026)

### O relato

> *"todo e qualquer combate dentro de HH precisa clicar o F1 e depois o TAB, vi
> aqui que alguns casos esta ocorrendo de não fazer isso, se precisar para
> garantir aperta 2x o F1, mas garanta que vai se auto selecionar antes de dar
> o primeiro TAB"*

### Eram TRÊS entradas de combate, e só UMA tinha a mira

| entrada | quem ataca | tinha mira? |
|---|---|---|
| pontos de pacote (bosses 1 e 3) | `_matar_ate_sair_de_batalha` | sim |
| bosses 2 e 4 | `combate.lutar_contra_um_boss` | **não** |
| portão da montaria travado | `combate.limpar_o_combate` | **não** |

As duas que faltavam são exatamente os "alguns casos" do relato. A luta de boss
tem aquisição própria (espera e dá TAB), mas ela **parte de onde a mira está** —
chegar no ponto do boss com o próprio personagem selecionado é o caso relatado.

O portão da montaria ganhou um gancho próprio da HH
(`HHRoutine._destravar_o_combate`), que põe a mira na frente e então chama a
MESMA coreografia do motor. **Compor em vez de alterar** é o que mantém
`limpar_o_combate` compartilhada com o BC — regra de cave não entra em código
compartilhado.

Travado por `test_mira_do_primeiro_mob` (removido em 06/10/2026), que varre o AST de `HHRoutine`
e reprova qualquer método que chame o motor de combate sem passar pela mira.

### O F1 é CONFIRMADO, não apertado às cegas

`TENTATIVAS_DE_AUTO_SELECAO = 2`, e o número é do usuário. A confirmação é
**memória-primeiro e por NOME**: `alvo_atual()` traz o nome do alvo,
`char_name()` traz o meu, as duas leituras já existiam e nenhuma captura de tela
é paga.

**Por que o nome e não o id:** não há leitura do id do próprio personagem neste
cliente. Comparar "o id mudou" seria pior justamente no caso que importa — a
mira já presa em mim NÃO muda o id, e o gesto pareceria ter falhado quando já
estava certo.

**Apertar de novo é seguro porque o gesto é IDEMPOTENTE:** selecionar a si mesmo
duas vezes dá o mesmo que uma. É o oposto do TAB, que é cíclico. E mais que dois
não paga: se duas não pegaram, o problema não é a tecla.

**"Não sei" não bloqueia:** nome ilegível de qualquer lado devolve `None`, e o
TAB sai de qualquer forma — bot mudo é pior que o defeito.

### E o TAB que não sai do cadáver

**MEDIDO nos logs da HH: 23 de 517 TABs de morte (4,4%) não trocaram o alvo** —
o id continuava o do mob morto. O bot seguia lendo o cadáver a 0% e a luta só
terminava quando a flag de combate baixava sozinha. No episódio de 11:58:20:

```
+0.00s  ALVO MORREU: Elite Lecher hp=0/100 (0.0%)
+0.53s  Alvo caiu em Dupla: TAB 5 de 2 (34s de luta, 198 golpes)
+0.53s  O TAB nao trocou o alvo em 350 ms (id continua 71584727)
+2.48s  ALVO Elite Lecher 0.0%  +0%
+4.54s  ALVO Elite Lecher 0.0%  +0%
+9.83s  A flag de combate baixou em Dupla (44s de luta, 255 golpes)
```

Nove segundos batendo em cadáver. O pior caso medido foi **41,8 s** entre a
morte e o alvo seguinte. Havia também um padrão de ~5,7 s em que o "alvo novo"
era o MESMO corpo a 0% — o TAB ciclando de volta nele.

**A correção é o F1, e o motivo é a mecânica:** o TAB é cíclico e parte de onde
a mira está; preso no cadáver, ele pode voltar ao cadáver. O F1 mira o próprio
personagem — um ponto conhecido — e o TAB dali não tem como cair no mesmo lugar.

**E isto NÃO é uma pergunta no meio da luta**, que é a regra que a §14 protege.
O laço **já sabia** que o TAB falhou: `trocou` vem da confirmação por id, que
existia antes. Zero leituras a mais, zero condições novas no caminho normal — é
reação a uma falha medida, não uma régua nova girando a cada volta. O gancho
(`ao_falhar_o_tab`) é opt-in, e a BC não passa nenhum.

## 21. A VENDA DA HH — O QUE ESTAVA QUEBRADO (08/09/2026)

### O relato

> *"a venda de item de HH nao esta sendo feita, eu fiz um teste aqui, colocando
> pra vender apos 1 run e não fez e era algo que ja tinha notado que parecia nao
> estar fazendo"*

### O log responde, e a DECISÃO estava certa

Depois de o usuário pôr `1 run`, a venda disparou nas três runs seguintes:

```
11:51:51.577 manutencao  HH: indo vender no Roaming Apothecary
11:51:51.745 manutencao  HH: não tenho o template do link de vender (link_sell_item.png).
11:51:51.746 manutencao  HH: não abri a janela de venda do Roaming Apothecary
11:51:51.746 manutencao  HH: 0 slot(s) vendido(s)
11:51:51.747 manutencao  HH: manutenção feita; próxima run
```

E o mesmo em 12:05:45 e 12:34:28. Antes disso (11:18, 11:25 e as runs da
madrugada) não havia tentativa nenhuma — porque `runs_before_selling` ainda era
**5**, e a conta é `stats.runs - runs_na_ultima_venda >= 5`.

**Conferido também o que NÃO era o problema**, para não mexer no lugar errado:

| suspeita | medição |
|---|---|
| `runs_before_selling` não salvou | `data/config.json`: `conta01` tem `runs_before_selling: 1` |
| `precisa_vender()` errado | rodado com a config real: `runs=1` → `True` |
| `stats.runs` não incrementa na HH | `_saiu()` chama `end_run(ok=True)` antes do `MANUTENCAO` |
| a rede da bolsa cheia está morta | `bolsas=3` → capacidade 90, dispara a partir de 85 itens |
| `MANUTENCAO` não é alcançada | "manutenção feita; próxima run" em toda run |

**A causa é uma só: `data/templates/link_sell_item.png` não existe.** Sem ele, o
bot não localiza o link "Sell Item" no diálogo do `Roaming Apothecary` e a
janela de venda nunca abre.

### Por que o bot RECUSA em vez de clicar num palpite

A posição do link depende de **quantas linhas de texto o NPC escreve antes
dele**, e a coordenada da Bewitcher Cave cai ~35 px abaixo deste. Clicar ali
fecharia o diálogo e a venda "não funcionaria" sem motivo aparente — pior que
recusar, porque esconde a causa.

### Os dois defeitos que ISTO expôs, e que foram consertados

**1. Venda que não pôde acontecer contava como venda feita.**
`_do_manutencao` chamava `anotar_a_venda()` sempre, então a run passava a contar
como "vendeu". Com o padrão de 5 runs, a tentativa seguinte só voltaria 5 runs
depois — e o log daria a impressão de que a venda estava em dia.

A distinção que entrou é entre **"vendeu zero"** e **"não pude vender"**:

| desfecho | conta como feita? | por quê |
|---|---|---|
| vendeu N slots | sim | óbvio |
| vendeu zero, janela abriu | sim | não havia nada vendável; o papel foi cumprido |
| **não abriu a janela** | **não** | nada foi tentado; tenta de novo na próxima run |

`ManutencaoDaHH.a_venda_esta_impedida` responde isso, e `VendedorDaHH` marca
`faltou_o_template` no ramo em que recusa.

**2. O aviso era `warning` e saía UMA vez por sessão.** O usuário farmou horas
sem ver nada. Virou `error` — a venda impedida para a economia da run inteira, a
bolsa enche e nada mais é vendido — e o `MANUTENCAO` agora escreve, a cada
tentativa frustrada, que **não vai contar como feita**.

**A marca cai sozinha quando o template aparecer:** o PNG pode ser recortado com
o bot rodando, e a venda volta a funcionar sem reiniciar nada.

### O que ainda falta, e é do usuário

Recortar o texto **"Sell Item"** do diálogo do `Roaming Apothecary` e salvar em
`data/templates/link_sell_item.png`. É o único item pendente.

## 22. O LAÇO ENTRE `PREPARAR` E `MANUTENCAO` (08/09/2026)

### O relato, e ele está exato

> *"esta tentando varias vezes deletar os itens, mas o deletar não deve ficar
> tentando varias vezes, apenas 1 vez, e caso precise vender é pelo 'Roaming
> Apothecary' são coisas diferentes deletar e vender, da para ver que apareceu
> a mensagem 'HH: a bolsa pede venda antes de entrar' mas ele nao foi vender,
> apenas ficou tentando deletar item em loop"*

### O log, às 13:36 — um giro a cada ~2 s até a HH ser desligada

```
manutencao  Limpeza da bolsa: 0 item(ns) deletado(s) | 13 de 13 modelos em 0.2 s
manutencao  HH: não abri a janela de venda do Roaming Apothecary
manutencao  HH: a venda NÃO aconteceu; não conto como feita
manutencao  HH: manutenção feita; próxima run
preparar    HH: a bolsa pede venda antes de entrar
manutencao  Limpeza da bolsa: 0 item(ns) deletado(s) | 13 de 13 modelos em 0.1 s
...                                            (repetiu por ~10 s, 5 voltas)
```

### A mecânica, e de quem é a culpa

`_do_preparar` manda ir vender quando a bolsa pede. A `MANUTENCAO` apaga o lixo,
tenta vender, não consegue — e volta para `PREPARAR`, que faz a mesma pergunta e
recebe a mesma resposta. **A bolsa continua cheia, então a condição nunca muda.**

O laço foi **introduzido no mesmo dia**, pela §21: antes, `anotar_a_venda()` era
chamada mesmo quando a venda falhava, e era ela que fazia a condição virar falsa
na volta seguinte. Corrigir aquele defeito — certo em si — descobriu este, que
já estava armado.

### As duas travas, e a mesma disciplina

| gesto | quantas vezes | chave |
|---|---|---|
| apagar o lixo | uma por run | `precisa_descartar` / `anotar_o_descarte` |
| ir ao vendedor antes de entrar | uma por run | `consumir_a_ida_ao_vendedor` |

**A chave é `stats.runs`**, que sobe uma vez por run (`_saiu` chama `end_run`).
Não é contador novo — é o mesmo que a venda por contagem de runs já usava.

**`consumir_` no nome é deliberado:** a função muda estado ao responder. Um
predicado puro devolveria `True` para sempre enquanto a bolsa estivesse cheia, e
é exatamente aí que o laço nasce.

### Por que girar é pior que entrar com a bolsa cheia

Girando, a conta não farma **nada** — e o sintoma é silencioso, porque cada
linha do log parece razoável isolada. Entrando com a bolsa cheia, a run rende os
bosses e o excedente do loot cai no chão. O prejuízo é limitado e visível.

E isto **não afrouxa** a conferência que o bot em Lua não tinha: a bolsa continua
sendo consultada antes de entrar, e a ida ao vendedor continua acontecendo. O que
mudou é que ela acontece **uma vez**, e não em laço.

### Deletar e vender são coisas diferentes

Dito pelo usuário e agora escrito no código (`precisa_descartar`): o descarte
apaga o que o NPC **não compra**; a venda troca por ouro o que ele compra. Um não
substitui o outro, **e um não deve ser repetido porque o outro falhou** — que era
literalmente o que acontecia.

### E o link de vender chegou

`data/templates/link_sell_item.png`, 08/09/2026. Medido contra os recortes de
link que já funcionam: **67×28, desvio 41,7, bordas 21,9%** — dentro da faixa
deles (desvio 37–43, bordas 24–31%), e o carregador do bot o devolve em cinza,
que é como `find_template` o usa.

A única ressalva é a **altura**: 28 px contra 17–22 dos outros, com o conteúdo
nas linhas 7..23 — ou seja, 11 das 28 linhas são margem de fundo. Não impede o
casamento (o fundo do diálogo é constante), mas é folga em troca de nada; um
recorte mais justo teria mais tinta por pixel.

## 23. O PERSONAGEM CONGELADO, E A MONTARIA COMO REMÉDIO (08/09/2026)

### O relato

> *"dentro de HH tem lag e rollback muito forte, mas no caso de HH eu percebi
> algumas vezes que o lag é tanto que chega a travar o personagem, e só destrava
> se ele faz alguma ação e como está na montaria, a única ação possível é sair da
> montaria... caso perceba que está mais de 20 segundos parado, sem mudar as
> coordenadas e sem estar fazendo nada, o ideal é sair da montaria, caso esteja
> em batalha, mate os mobs ative a montaria e siga em frente"*

E o mecanismo, na resposta dele à Q12: *"o ideal é sempre mexer na montaria,
seja desmontando ou montando nela de volta, nessas tentativas obriga o servidor
a pensar e com isso na maioria das vezes faz desbugar e destravar"*.

### A assinatura, medida no log

Seis cliques de minimapa seguidos com a **mesma distância**, montado, sem mover
um pixel:

```
-1.3s  Montaria ativa (120% de velocidade)
-1.3s  HH: andei atrás dos mobs (estou em (315,156), o ponto é (272,136))
+0.0s  sem progresso indo para (272, 136) (distância 47) — relançando (1)
+2.7s  sem progresso indo para (272, 136) (distância 47) — relançando (3)
+7.8s  sem progresso indo para (272, 136) (distância 47) — relançando (3)
+8.9s  Não consegui parar em (272, 136) (estou em (315, 156))
```

Outros, na fase `ate_o_boss`: **347 s** em (80,42), 66 s em (80,42), 60 s em
(507,107), 49 s em (408,131).

### Congelamento NÃO é rollback, e a diferença decide o remédio

| fenômeno | assinatura | remédio |
|---|---|---|
| **congelamento** | coordenada **idêntica**, cliques sem efeito | mexer na montaria |
| **rollback** | coordenada **muda** (medido 2 → 2 → **7**) | reancorar a rota |

Por isso **qualquer** mudança de coordenada zera o relógio. E há um detalhe que o
usuário observou e que fecha o desenho: *"quando está travado ele fica em uma
posição só, mas na hora que destrava, por exemplo quando sai da montaria, vai ter
um rollback"* — ou seja, o destravamento se **anuncia** por um rollback. Que já
é tratado dentro de `follow_path`, que espera 0,25 s o servidor assentar e
reancora pelo waypoint por onde o personagem *acabou de passar*. Nenhuma
reancoragem nova foi escrita.

### A escada, com os dois números do usuário e nada inventado no meio

| momento | ação |
|---|---|
| **15 s** na mesma coordenada, tentando andar | desmonta (`permitir_em_batalha=True`) |
| **~0,22 s depois** | `_manter_montaria` remonta sozinho — o segundo toque vem de graça |
| **22,5 s** ainda congelado | desmonta de novo (terceiro e quarto toques) |
| **30 s** (`TETO_PRESO_NO_MESMO_PONTO`, dele, de 04/09) | aborta o trajeto; a rotina decide |

Os 22,5 s são **derivados** — o meio entre 15 e 30 — e a expressão no código usa
as duas constantes, então mudar um dos números do usuário reposiciona a segunda
cutucada sozinha.

**Em batalha nada novo foi escrito.** Desmontou ⇒ está a pé e em batalha ⇒ o
gancho `matar_quando_o_trajeto_trava`, que já existia e já era da HH, mata; e a
rotina remonta ao sair do combate. Exatamente a sequência do relato, por
composição.

### Por que virou módulo próprio (`bot/congelamento.py`)

`navegacao.py` estava com **2375 linhas** e teto de 2380 — cinco de folga. A
catraca de qualidade disse o que fazer: *"divida-o em pacote de contexto antes de
continuar crescendo"*. O vigia é uma unidade coesa (relógio + limiares + decisão
+ registro) com uma dependência injetada (quem desmonta), então virou módulo — e
`navegacao.py` ficou com **quatro linhas**: o campo e a chamada.

De passagem, a prosa da montaria (34 linhas de narrativa medida) foi movida
verbatim para `docs/decisoes/navegacao.md`, que é o destino dela.

### O relógio é do vigia, não do trajeto

**Obrigatório assim.** O congelamento medido acontece nos trajetos **curtos de
5 s** ("voltar ao ponto do boss"), e um relógio que nascesse zerado em cada
chamada de `follow_path` nunca chegaria aos 15: seriam três relógios de 5. O
`Navigator` guarda uma instância pela run inteira.

### Só a HH liga

`ligado` nasce desligado — a mesma disciplina dos dois ganchos de destravamento,
e pela mesma razão: em 04/09/2026 o BC herdou um desmonte que era da HH e passou
a lutar antes do Altar Stone. Decisão do usuário: *"BC pode manter como está,
pois já rodamos runs o suficiente para verificar que não aconteceu esse
travamento indefinido, mas em HH já aconteceu mais de 2 vezes"*.

### Evento próprio no diário

`"congelado"`, e **não** o `"travado"` que já existe (aquele é do teto de
insistência). Grava quanto tempo ficou parado, se estava montado e qual cutucada
foi — é o que, em alguns dias, responde se 15 s é o número certo e se a montaria
é de fato o remédio. Confundir os dois eventos apagaria essa medida.

### A resposta, 18 dias depois (26/09/2026) — e o que ainda falta

**A montaria é o remédio:** desde 19/09, dentro da cave, a PRIMEIRA cutucada
destravou 191 de 219 congelamentos (87%), e destrava em ~2 s. **O custo é a
espera:** ~27 congelamentos por dia, cada um parado 15 s antes do remédio — no
log de dev de 25–26/09, o congelamento é a maior causa de tempo perdido na
cave (21 min, à frente do rollback com 19 e da travada com 9).

**O que ainda não se sabe** é quantas paradas se resolvem SOZINHAS antes dos
15 s — com o limiar mais baixo, elas levariam cutucada à toa, e o vigia não
registrava parada nenhuma que não chegasse a cutucar. Agora registra
(`MEDIR_O_CONGELAMENTO`, só log): toda parada de 2 s ou mais, com a duração e as
cutucadas. O juiz é `python -m blazesbot.tools.medir_o_congelamento`; ele só
aprova um limiar com 30 congelamentos medidos e no máximo 10% de cutucadas à
toa (critério proposto, para o usuário confirmar). Travado por
`test_medicao_do_congelamento` (removido em 06/10/2026).

## 24. POR QUE A VENDA DA HH NUNCA ABRIU A JANELA (09/09/2026)

### O sintoma

O usuário configurou vender a cada 1 run e a venda não acontecia. O log mostra
que a **decisão estava certa** -- ela dispara em toda run:

```
01:50:05.482 sair        HH: run concluída
01:50:08.388 manutencao  HH: 3 item(ns) de lixo apagado(s) da pasta deletar_hh
01:50:08.389 manutencao  HH: indo vender no Roaming Apothecary
01:50:08.592 manutencao  HH: não abri a janela de venda do Roaming Apothecary
01:50:08.593 manutencao  HH: 0 slot(s) vendido(s)
```

**203 milissegundos** entre "indo vender" e "não abri". Não dá tempo de andar
até o NPC, clicar com o direito, esperar o diálogo e clicar no link — ou seja,
a venda morria antes de qualquer clique.

### A causa: o link era procurado ANTES de o diálogo existir

`JanelaDeVenda._tentar_abrir_a_venda` fazia, nesta ordem:

1. `_onde_clicar_no_link_de_vender()` — descobre onde clicar;
2. `_abrir_dialogo_e_clicar(ponto_do_npc, ponto_do_link, ...)` — clica com o
   direito no NPC, confere o diálogo, clica no link.

Para a **BC** isso funciona: o passo 1 devolve `coords.vendor_sell_tab`, uma
coordenada fixa que não depende de nada estar na tela.

Para a **HH** não pode funcionar: o passo 1 procura o texto **"Sell Item" por
imagem**, e esse texto só é desenhado **depois** do clique direito do passo 2.
Procurar antes é procurar o que ainda não existe. `find_template` devolvia
`None`, a função devolvia `None`, e `_tentar_abrir_a_venda` abortava **em
silêncio** — o `return False` daquele ramo não tinha log, e o aviso do template
faltante já havia saído uma vez por sessão.

Ou seja: a busca por imagem, que existia justamente porque *"a posição do link
depende de quantas linhas o NPC escreve"*, estava sendo feita no único instante
em que era impossível.

### A correção: `ponto_link` pode ser uma FUNÇÃO

`_abrir_dialogo_e_clicar` passou a aceitar coordenada **ou** função. A função é
chamada **depois** de o diálogo abrir e depois do `ainda_vale` — com a tela já
mostrando o link. Devolvendo `None`, o diálogo é **fechado** e nada é clicado,
que é o mesmo desfecho do `ainda_vale` recusando e pelo mesmo motivo: clique de
link sem link cai na cena 3D e o personagem sai andando da coordenada onde a
venda funciona.

**A BC não muda:** coordenada fixa continua passando direto, e há teste para
isso.

## 25. VENDER ANTES DE DELETAR (09/09/2026) — e o risco que isso carrega

### A decisão

> *"ele deveria vender logo antes de deletar os itens, pois assim já limpa um
> pouco do inventario e facilita na hora de deletar os itens"*

A ordem foi invertida. Era deletar → vender.

### O motivo da ordem ANTIGA continua verdadeiro

O lixo da HH **não é comprado** pelo NPC. E a venda é a da BC: clica **sempre na
mesma posição** da grade, a partir do slot configurado (4, na conta `conta01`),
contando que os itens **subam** para preencher o buraco de quem saiu.

Um item que o NPC recusa **não sobe**. Ele fica no slot, e os cliques seguintes
da passada batem nele — até 24 por passada, até 4 passadas. A venda inteira
morre num item que não sai, e o que vinha atrás dele nunca é vendido.

### O risco foi comunicado, a decisão é do usuário

Registrado aqui para o dia em que o sintoma aparecer, porque ele é silencioso:
o log vai dizer `0 slot(s) vendido(s)` sem explicar que um item travou a fila.

**O que observar no log:** `Slot 4 com item (contraste ...)` repetido durante a
passada inteira, com `0 slot(s) vendido(s)` no fim. Isso é lixo entalado, não
bolsa vazia.

**Se acontecer, há duas saídas** — e nenhuma delas é voltar a ordem sem falar:
mover o `slot inicial` para depois do lixo, ou fazer a venda detectar "o mesmo
item continua aqui depois de N cliques" e desistir da passada. A segunda é a
correção de verdade, e ela precisa de medição em venda real.

## 26. A LARGADA TAMBÉM VENDE (09/09/2026)

> *"você também colocou para vender antes da primeira run?? o inventário do
> personagem pode estar cheio, então é bom fazer isso"*

Não, não estava — só o descarte tinha ida garantida na largada. E o portão
normal **não cobre** esse caso. Medido com a configuração da conta `conta01`
(3 bolsas = 90 slots, folga mínima 6):

| itens na bolsa | livre | vende na 1ª run? |
|---|---|---|
| 0 | 90 | não |
| 40 | 50 | não |
| 70 | 20 | **não** |
| 84 | 6 | não |
| 85 | 5 | sim |

A conta por runs dá `stats.runs − runs_na_ultima_venda = 0 − 0 = 0`, que não
alcança nem `1`; e a conta pela bolsa só dispara com **85 itens**. Com 70 na
bolsa o bot entrava sem vender — e é justamente o inventário que já estava cheio
antes de o bot abrir.

Agora a largada tem **uma** ida garantida ao vendedor, exatamente como tem uma
limpa de bolsa garantida (§18). Ela estampa o contador da run, então é uma ida e
não duas — a mesma disciplina que matou o laço de §22.

**E a ordem sai certa de graça:** a pergunta é feita no `PREPARAR`, que vem
ANTES do `ATE_A_PORTA` onde mora a primeira limpa. Vender e depois deletar, que
é a ordem de §25.

## 27. A VENDA TEM DOIS GATILHOS, E A BOLSA NÃO É UM DELES (09/09/2026)

### A regra

> *"Ignore a leitura de quantidade de itens no inventário, pois esse valor é
> instável e gera falhas. A rotina de venda em NPC deve ser disparada
> exclusivamente por dois eventos: por cota de runs — forçar a venda sempre que
> o bot completar a quantidade de runs predefinida nas configurações; por início
> de rotina HH — ao iniciar a rotina de HH, o bot deve se deslocar até a
> coordenada próxima estipulada e executar a venda. Isso deve ocorrer
> obrigatoriamente antes de iniciar o loop de tentativas de entrada."*

### O BC já havia chegado nessa conclusão

`BCVendor` diz, desde antes de a HH existir:

> *"O antigo gatilho por espaço livre da bolsa (folga) foi REMOVIDO: a leitura
> de itens da bolsa mostrou ser imprecisa e o bot nunca acionava a venda por
> esse caminho."*

A HH **reintroduziu** esse gatilho, e com ele o problema. Agora as duas caves
voltam a concordar.

E os números confirmam: com a configuração da conta `conta01` (3 bolsas = 90
slots, folga 6), o gatilho da bolsa só dispara com **85 itens** — na prática,
quase nunca, e imprevisivelmente.

### Medir e decidir são coisas diferentes

A contagem de itens **continua sendo lida**: `vendedor.py` mostra a bolsa antes
e depois da venda, e o painel de diagnóstico a exibe. O que ela deixou de fazer
é **decidir**. Uma leitura instável pode informar; não pode comandar.

`BagConfig.capacidade` também continua em uso, nos logs das duas caves.

### Os dois gatilhos, e onde cada um mora

| gatilho | onde | quando |
|---|---|---|
| **cota de runs** | `MANUTENCAO`, depois de sair da cave | `stats.runs − runs_na_ultima_venda >= runs_before_selling` |
| **largada da HH** | `ATE_A_PORTA`, na porta, antes da rajada de entrada | uma vez por largada, **incondicional** |

### Por que a largada é na PORTA, e não no `PREPARAR`

**`PONTO_DA_VENDA` é o `PONTO_DA_ENTRADA`** — a mesma coordenada (−342,−288),
com o vendedor logo abaixo do personagem e o NPC da cave acima, na escada.

A venda exige que o personagem esteja **ali**, e quem o leva até lá é o
`ATE_A_PORTA`. A colocação de 08/09/2026, no `PREPARAR`, estava errada: naquele
instante o personagem pode estar em Stone City, e `encostar_no_ponto` (4
tentativas de 1,8 s de clique local) jamais alcançaria um ponto a centenas de
unidades.

E ela é **direta**, não pelo estado `MANUTENCAO`: mandar o estado para lá e
voltar recriaria o vai-e-volta que custou o laço de §22.

### O `PREPARAR` deixou de decidir sobre venda

Ele perguntava pela bolsa, e a bolsa saiu de cena. Manter a pergunta ali
reabriria o vai-e-volta `PREPARAR` ↔ `MANUTENCAO` toda vez que uma venda
falhasse — que é exatamente §22. A garantia que ele dava ("não entrar com a
bolsa cheia") ficou **mais forte**: era condicional a uma leitura instável, e
agora a venda da largada é incondicional.

### A ordem na porta

Vender e **depois** apagar o lixo (§25), no mesmo gesto
(`_vender_e_limpar_na_largada`).

## 28. A VENDA DA HH OBEDECIA À CONFIGURAÇÃO DA BC (09/09/2026)

### O defeito

`AccountSettings.vendor` é uma **propriedade de compatibilidade**: devolve
`self.bc.vendor`, sempre. `JanelaDeVenda` — a máquina que opera a janela de
venda do jogo inteiro — lia dali o `sell_start_slot` e o `max_sell_passes`.

Enquanto só a Bewitcher Cave vendia, isso era invisível. Com a HH, a venda dela
passou a ser feita **com o slot da BC** — enquanto as duas interfaces gravavam,
e mostravam ao usuário, o `hh.vendor.sell_start_slot`. O campo existia, a tela
existia, o JSON guardava o número: só a venda não o lia.

### Medido, não suposto

`data/config.json`, 09/09/2026, 7 contas:

| conta | BC | HH | efeito |
|---|---|---|---|
| `conta09` | 1 | 3 | venderia a partir do slot **1** |
| `conta01` | 4 | 4 | coincidência escondia o defeito |
| as outras 5 | 3 | 3 | idem |

**Slot errado não vende de menos: vende o equipamento.** A proteção dos itens
bons é GEOMÉTRICA (`sell_from_slot`) — clicar sempre na mesma posição N esvazia
de N para frente, e 1..N−1 nunca se movem. Começar em 1 é começar no que o
personagem está usando.

### A correção

Um gancho, `JanelaDeVenda._config_da_venda`, com o padrão de sempre
(`ctx.settings.vendor`) e um override de uma linha em `VendedorDaHH`
(`ctx.settings.hh.vendor`). Nenhum chamador da BC muda de comportamento.

Para o gancho poder devolver as duas, os três números viraram uma base comum,
`config.ConfiguracaoDeVenda` (slot, cota de runs, teto de passadas, e o
`passadas_para`) — `BCVendor` e `HHVendor` herdam. Antes disso `HHVendor` nem
tinha o `passadas_para`, e trocar a fonte quebraria a venda no primeiro cálculo.

`validate()` passou a reprovar o slot fora de 1..24 **nas duas caves**; ele
conferia só a BC.

### A trava do slot: sem janela na tela, não se clica na grade

`_ponto_do_slot` caía para as "coordenadas calculadas" sempre que não achava a
âncora da janela. Isso é certo em cliente **sem captura** — não há o que
perguntar — e errado quando o template existe e a janela simplesmente não está
aberta: o clique cai na **cena 3D**, e no Talisman isso faz o personagem ANDAR,
para longe do único ponto de onde o clique no vendedor funciona (o mesmo defeito
que `_open_npc` já conserta um passo antes, no clique do link).

Agora `_ponto_do_slot` devolve `None` nesse caso e `sell_from_slot` encerra a
venda com aviso, em vez de clicar. Sem o template, o caminho antigo continua
valendo — a mesma escolha de `_tentar_abrir_a_venda`.

### Travado por

`test_venda_usa_a_config_da_cave` (removido em 06/10/2026): o slot de cada cave, o ponto clicado
mudando junto, a reprovação do slot fora da grade, e a prova de ponta a ponta de
que nenhum clique sai com a janela fechada.

## 29. A VENDA E A ENTRADA SÃO DOIS PONTOS (09/09/2026)

### A medição

> *"o personagem precisa andar até a coordenada X e Y -343, -294 para poder
> vender os itens e depois ir para o -342,-288 para entrar"* — usuário,
> 09/09/2026.

E, no mesmo dia, o ponto de tela do clique direito, com o personagem parado no
ponto NOVO: **(490,519) da área de cliente**, numa janela de 1029 de largura —
**(488,519)** na base 1024×768.

### O que estava errado

`PONTO_DA_VENDA = PONTO_DA_ENTRADA` desde 03/09/2026, lido do print da porta: o
vendedor aparecia logo abaixo do personagem e o NPC da cave logo acima, na
escada. O print mostrava os dois na TELA; o que ele não mostrava é que só o da
CAVE é alcançável dali. O clique no Roaming Apothecary caía no chão — e clique
no chão faz o personagem ANDAR, tirando-o do lugar de onde os cliques funcionam.

O número estava separado num nome próprio exatamente para este dia (`mapa_hh`:
*"se o clique no vendedor começar a cair no chão, é ESTE número que se remede"*),
e mexer nele não mexeu na entrada, que continua confirmada pelo print e pelo bot
em Lua.

### O deslocamento na tela confirma a medição

| | ponto de parada | clique direito (base) |
|---|---|---|
| 03/09/2026 | porta (−342,−288) | (475,450) |
| 09/09/2026 | venda (−343,−294) | (488,519) |

Seis unidades de mundo moveram o NPC **69 px** na tela. É a mesma ordem de
grandeza já medida na BC, onde cinco unidades moveram o Rich Man quase 300 px —
a prova de que os dois números ANDAM JUNTOS e nenhum se ajusta sozinho.

### A volta para a entrada é obrigatória

`tentar_entrar_na_hh` recusa o clique de fora do `PONTO_DA_ENTRADA` (folga de
1,5), e a distância entre os dois pontos é ~6. Sem voltar, a rajada de entrada
inteira passaria sem um clique sair.

Quem volta é `HHRoutine._vender_e_limpar_na_largada`, depois do descarte:

    vender_ao_comecar() -> descartar_o_lixo_ao_comecar() -> garantir_coordenada_da_entrada()

Entre runs não precisa de gesto novo: a venda da cota acontece na `MANUTENCAO`,
e o `ATE_A_PORTA` seguinte reconhece a etapa (`RAIO_DA_PORTA` = 30 cobre os 6) e
chama `garantir_coordenada_da_entrada` antes de qualquer clique.

### Travado por

`test_hh_medido_no_jogo.py`: o ponto novo, a distância MAIOR que a folga da
entrada (é essa desigualdade que obriga a volta), a volta depois da venda, e a
conversão do clique para a janela de 1029 que o usuário mediu.

## 30. O CLIQUE DA SAÍDA GANHOU UM ANEL DE TENTATIVA (09/09/2026)

### O relato

> *"na saída de HH está acontecendo às vezes do botão direito falhar, acredito
> por uma pequena diferença de posicionamento, então seria interessante pegar
> como base onde está o clique direito atualmente e criar uma pequena área em
> volta de tentativa, pois se clicar em volta não vai atrapalhar e vai acertar
> logo"* — usuário, 09/09/2026.

### Por que a mira erra "às vezes"

Não é a mira que está errada — é a PARADA que tem folga. `encostar_no_ponto`
aceita `PRECISAO_NO_PONTO_DA_SAIDA` (1,5 unidades de mundo), e tem de aceitar:
exigir a casa decimal travaria a rotina num laço sem saída.

E a folga tem preço na tela. Medido na BC em 25/08/2026, cinco unidades de mundo
moveram o Rich Man **quase 300 px**; na HH, seis unidades moveram o vendedor
69 px (§29). Dentro de 1,5 unidades o `Servant Child` ainda passeia dezenas de
pixels — e um ponto só de mira cai ao lado dele de vez em quando.

### O anel

`core/halo.pontos_em_volta` devolve a mira medida e depois os oito vizinhos, do
mais perto para o mais longe: os quatro lados a 14 px, e só então as quatro
quinas (que estão √2 vezes mais longe). `UIDoJogo.falar_com_npc` recebe
`halo_px` e percorre essa lista até o diálogo abrir.

**14 px é número de OBSERVAÇÃO DE CAMPO**, não de medição instrumentada — a
mesma natureza de `ESPERA_ANTES_DO_SELL`. O que se sabe é a ordem de grandeza:
erro de alguns pixels, não de centenas (erro grande não seria "às vezes", seria
sempre). Foi escolhido menor que meio sprite de NPC deste cliente, para o
vizinho ainda cair sobre o NPC quando a mira erra por pouco.

### As duas travas que impedem o anel de virar clique às cegas

1. **Acertou, para.** Continuar clicando com o diálogo aberto seria clicar
   DENTRO dele, onde cada ponto é um botão.
2. **Andou, para.** Clique que erra o NPC cai no chão e FAZ O PERSONAGEM ANDAR.
   `falar_com_npc` guarda a posição de partida e abandona o anel assim que ela
   muda — daí em diante todo vizinho valeria para um enquadramento que não
   existe mais. Quem chama reposiciona e tenta de novo, que é o que
   `_falar_com_o_npc_da_saida` já fazia por conta.

Sem essas duas, isto seria o clique cego do bot em Lua (`farmer.exitCave` dá
três cliques direitos em alturas fixas), que este projeto recusou desde o
começo.

### Ligado na SAÍDA, desligado na ENTRADA

A saída acontece **uma vez por run**, com a cave vazia: um punhado de cliques a
mais não custa nada. A rajada de entrada é o oposto — centenas de tentativas por
minuto disputando vaga —, e ligá-lo lá multiplicaria o trabalho de um caminho
que já funciona.

### Travado por

`test_halo_do_clique_no_npc` (removido em 06/10/2026): a mira primeiro, lados antes das quinas,
a volta cabendo na janela do passo, o anel parando no diálogo, o anel parando
quando a posição muda, a saída pedindo o anel e a entrada NÃO pedindo.

## 31. O ESCONDER JOGADORES: F12 PRESO NA LARGADA (10/09/2026)

### A regra, e ela é curta

> *"a regra é apenas dar um key_down no F12 apenas, sem o key_up... ao ativar,
> no momento que eu clicar em BC ou HH, antes de começar a andar já faz isso"*

E a mesma coisa já havia sido dita em 07/09/2026: *"realmente é sobre deixar a
tecla F12 down sempre clicado, nunca soltar"*.

### O que estava errado

O supervisor **já prendia** a tecla ao preparar o cliente, no login — e isso
está certo. Mas a cave é ligada depois, às vezes muito depois, e nenhuma das
duas rotinas reafirmava o F12 ao começar.

E o que cada cave chamava era o **truque do chat**, que estava desligado por
interruptor desde 19/08/2026. Ou seja: as chamadas que eu havia acabado de ligar
nas duas caves **não faziam nada em produção**.

### O truque do chat foi REMOVIDO

> *"o truque do F12 (segurar a tecla, abrir o chat com Enter, soltar, fechar o
> chat) só funciona para o usuário, não precisa ser feito pelo bot, então pode
> remover esse truque que ensinei, ele não faz sentido para o bot"*

Saíram com ele: a sequência, a conferência do chat aberto, o template
`state_chat_aberto.png`, o `Resultado`, o interruptor `ATIVADO` e treze testes.

**E o risco saiu junto.** O truque abria o chat de propósito; se o segundo Enter
não pegasse, o chat ficava aberto e **toda tecla do bot ia para o campo de
texto** — com um Enter posterior publicando aquilo no chat. Era o único motivo
de o esconder poder ABORTAR a entrada na cave, e essa condição também saiu:
prender a tecla não abre chat nenhum.

### Por que a tecla presa não é solta por acidente

`Input.segurar_para_sempre` põe a tecla numa lista de **intocáveis**, e a partir
daí `key_up` a recusa. É o que faz "nunca soltar" ser verdade mesmo quando um
`segurado(...)` termina depois — e é por isso que o gesto usa
`segurar_para_sempre` e não `key_down`, que conta aninhamento e é solto pelo
`key_up` do par.

### Quem prende, e quando

| momento | quem |
|---|---|
| preparar o cliente (login, com o patch e o pet bug) | `supervisor` |
| largada do BC e da HH, antes de andar | `RotinaDeCave.run` (`bot/rotina_de_cave.py`), o laço comum das duas |
| antes de cada entrada, nas duas | `_do_entrar` |

**Reafirmar não é redundância:** uma tecla fisicamente presa repete sozinha, e
reenviar imita isso — é o que recupera o estado quando o cliente o perde, num
relogin em que a janela é outra.

### `segurado(...)` continua desligado, e agora sem função

Ele segurava a tecla durante o par de cliques de NPC. Com a tecla presa para
sempre não há o que segurar, e o interruptor (`SEGURAR_ATIVADO = False`) já o
mantinha inerte desde 19/08/2026. Ficou no código, testado — é candidato a
remoção, não parte desta mudança.

## 32. A JANELA DE CONFIRMAÇÃO DA ENTRADA: 0,25 → 0,12 (11/09/2026)

### O que o log disse

Dos logs de dev de 09 e 10/09/2026, **221 entradas confirmadas** por
`esperar_entrar`:

| p50 | p90 | p99 | máximo | acima de 100 ms | acima de 250 ms |
|---|---|---|---|---|---|
| 0 ms | 0 ms | 288 ms | 294 ms | 16 (7,2%) | 12 (5,4%) |

**Nove em dez confirmam em ZERO ms.** Quando a entrada pega, o personagem já
está dentro na primeira leitura de posição — a troca de mapa aconteceu durante
os cliques, antes de a janela começar a contar.

E o contrapeso: **61.928 tentativas não entraram** e pagaram a janela inteira.
A 0,25 s cada, são **4,3 horas de espera** na amostra, num ponto em que a vaga
está sendo disputada com outros jogadores.

### Por que nada se perde

As entradas que levam mais de 0,12 s caem no ramo *"Já estou dentro da HH"* no
topo da volta seguinte de `_do_entrar`, que lê a posição ANTES de clicar. Não é
caminho teórico: ele disparou **12 vezes** na mesma amostra, com log próprio
dizendo em que tentativa e depois de quantos segundos de disputa.

O preço do corte é descobrir ~7% das entradas uma volta depois (~0,6 s); o ganho
é ~20% mais tentativas por minuto enquanto a vaga está em disputa.

### O BC ficou em 0,25, e isso é deliberado

`bc/routine.JANELA_DE_RECONHECIMENTO` não é medição, é **orçamento**: seis
tentativas em dez segundos, 1,06 s de ação mecânica medida, sobram 0,60 s para
reconhecer e reagir. Não há amostra do BC nestes logs (ele quase não rodou), e
encurtar por simetria seria arredondamento. Quem medir lá pode encurtar lá.

`tests/test_rotina_da_hh.test_a_confirmacao_de_uma_tentativa_e_CURTA` deixou de
exigir igualdade e passou a exigir a **desigualdade**: a janela da HH nunca pode
ficar maior que a do BC.


## §32 — A saída da HH mira o ponto EXATO (11/09/2026)

> *"No waypoint de saída da HH está falhando às vezes, no caso nem sempre está
> abrindo o diálogo com o NPC, pois está variando a posição, é importante
> aumentar a precisão do X e Y do último waypoint pois assim ajuda a garantir
> que vai sair da cave, isso é um ponto crucial não ficar travado."*

O usuário estava certo, e a medição dá o tamanho do efeito. Cruzando a posição
em que a perna fina da caminhada parou com o desfecho da tentativa, em 122
saídas do log de produção:

| posição fina | saiu | falhou | % de falha | distância do alvo |
|---|---|---|---|---|
| **(527, 124)** | 50 | 0 | **0%** | 0 |
| (527, 125) | 8 | 1 | 11% | 1,0 |
| (526, 123) | 1 | 4 | 80% | 1,4 |
| **(527, 123)** | 8 | 48 | **86%** | 1,0 |

**Uma unidade de folga em Y multiplica a falha por oitenta.** E (527,123) está a
distância 1,0 do alvo, ou seja DENTRO de `PRECISAO_NO_PONTO_DA_SAIDA` (1,5) --
a navegação parava ali e declarava chegada.

### O custo, no log

Entre 01h e 04h do dia 11/09 foram **29 runs seguidas sem sair da cave**. Cada
uma gastou os 5 minutos de `MAX_SEGUNDOS_PARA_SAIR` em 17 ou 18 tentativas de
~18 s: dez cliques do anel do halo, cada um esperando o teto do desespero
(1200 ms), todos a partir de (527,123).

Nas horas saudáveis (23h, 00h, 05h-16h) a saída sai na tentativa 1 ou 2 e nunca
passa da 2 — o que também mostra que **insistir não conserta**: das 116 saídas,
62 foram na tentativa 1, 52 na 2, e só 2 depois disso (nas tentativas 16 e 17).
O desfecho é decidido pela posição, não pelo número de tentativas.

### Por que DUAS réguas, e não apertar a que existia

`PRECISAO_NO_PONTO_DA_SAIDA` (1,5) e `MIRA_NO_PONTO_DA_SAIDA` (0,9) respondem
perguntas diferentes:

  * **"posso clicar daqui?"** — protege do outro NPC que mora por perto (medido
    em 04/09/2026). Apertar esta régua faria a tentativa ser **pulada** em vez
    de acontecer de um ponto pior — e de (527,123) e (527,125) ainda saíram 16
    vezes, contra 0 de não clicar. Fica em 1,5;
  * **"onde eu quero parar?"** — decide de onde o clique sai, e ali só o ponto
    medido funciona. Vira 0,9.

`Memory.position()` devolve inteiros, então qualquer valor abaixo de 1,0
significa a mesma coisa — *o ponto, e nenhum vizinho*. 0,9 deixa um fio de folga
caso a leitura um dia passe a ter casa decimal.

### Por que isto não é o laço sem saída que a folga evitava

Quem exige o ponto exato é só a CAMINHADA. `encostar_no_ponto` tenta três vezes
e, se não conseguir, devolve `False` sem derrubar nada: o clique continua
acontecendo sob a régua de 1,5, como antes. **O pior caso novo é o
comportamento antigo**; o caso comum é parar no ponto que nunca falhou.

Travado por `test_mira_da_saida_da_hh` (removido em 06/10/2026).


## §33 — O teto do diálogo estourava o float e matava o estado SAIR (11/09/2026)

Enquanto media a saída da HH para o §32, o log mostrou outra coisa na mesma
fase, e pior:

    04:25:30  HH: erro no estado SAIR: (34, 'Result too large')
    04:25:31  HH: erro no estado SAIR: (34, 'Result too large')
    ...                                              962 vezes em uma hora

`(34, 'Result too large')` é `OverflowError`. Ele vem de `_afrouxar_o_teto`:

```python
degraus = self._dialogos_seguidos_sem_abrir // FALHAS_SEGUIDAS_ANTES_DE_AFROUXAR
return min(TETO_DO_DESESPERO, limite * FATOR_DE_AFROUXAMENTO ** degraus)
```

`_dialogos_seguidos_sem_abrir` **só zera quando um diálogo ABRE**, então
enquanto o defeito do §32 durava ele crescia sem limite. Chegou a **5.120**,
`degraus` virou 1.024, e `2.0 ** 1024` passa do maior float.

O maior contador que o log chegou a registrar é **5.119** — em 5.120 a função
estoura antes da linha que o imprimiria. Foi essa borda que confirmou o
diagnóstico: o valor teórico e o último valor observado batem exatamente.

### Por que era ABSORVENTE

Quem estoura **não chega a clicar**. Sem clique nenhum diálogo abre; sem diálogo
o contador não zera; com o contador parado acima de 5.120, a tentativa seguinte
estoura igual. O estado morria e renascia para morrer de novo — literalmente o
*"isso é um ponto crucial não ficar travado"* do relato.

É o mesmo formato de defeito que a madrugada de 07/09 já tinha mostrado
(`docs/decisoes/madrugada-07-09-2026.md`): **uma realimentação cuja única fonte
de recuperação depende do sucesso que ela mesma impede.** Lá era o teto que só
aprendia com abertura; aqui é o contador que só zera com abertura. A correção de
07/09 — fazer a falha também informar — criou este segundo laço sem querer.

### O conserto não muda comportamento nenhum

O resultado já passava por `min(TETO_DO_DESESPERO, ...)`. Passado o degrau em
que `limite * FATOR ** degraus` alcança o teto do desespero, contar mais alto
não altera **uma única espera** — só dá ao `**` a chance de estourar.

`DEGRAUS_ATE_O_DESESPERO` é DERIVADO desse ponto, a partir do pior caso real (o
teto partindo de `LIMITE_MINIMO_DA_ESPERA_DO_DIALOGO`), então mexer em qualquer
um dos três números o reajusta sozinho. Com os valores de hoje dá **3**.

### Vale para todos os ecossistemas

`_afrouxar_o_teto` mora em `bot/ui_do_jogo.py`, por onde passam os seis pares de
clique de NPC do bot. O estouro foi observado na HH porque foi lá que o contador
subiu, mas a BC corria o mesmo risco em qualquer poço longo o bastante.

Travado por `test_teto_do_dialogo_nao_estoura` (removido em 06/10/2026).


## §34 — Fora da cave não se desmonta, e a HH não sabia disso (13/09/2026)

> *"ao lado de fora da cave HH tem vezes que está saindo da montaria, mas no
> geral não deve sair, eu tenho notado principalmente depois de vender os itens
> acaba sendo pressionado o botão da montaria e ele desce... ainda mais que logo
> em seguida, nem 3/4 segundos depois é ativo a montaria novamente."*

Eram **dois** defeitos somados, e o segundo escondia o primeiro.

### 1. O veto de 25/08 nunca valeu na HH

`CombatEngine._preparar_para_agir` recusa desmontar fora da cave desde
25/08/2026 — regra do usuário: *"fora da cave BC ele só vai sair da mount caso o
pet não esteja ativo; de resto... vai ser feito naquele momento que entra na
cave"*.

O veto pergunta `self._esta_fora_da_cave()`, e o motor responde `False` ("não
sei") **de propósito**: cada cave responde com a caixa dela. A BC respondia
(`bc/combat.CombateBC`). **A HH usava o motor cru** — então lá o veto perguntava,
ouvia "não sei", e deixava passar todo desmonte de fora da cave.

Não era uma regra errada: era uma regra que nunca chegou a rodar. Agora existe
`hh/combate.CombateHH`, espelho exato do arquivo da BC, com a prova de estar
fora vinda do SINAL DA COORDENADA — a mesma que o `farmer.lua` usa em três
lugares: dentro da HH X e Y são positivos; fora (porta em (-342,-288), vendedor
em (-343,-294)) os dois são negativos.

`posicao_esta_fora_da_hh` **não é** a negação de `esta_dentro_da_hh`: com
`pos is None` as duas respondem `False`, porque "não sei" não é "não está".
Negar a de dentro transformaria uma leitura que falhou em prova de estar fora, e
aí o veto bloquearia um buff DENTRO da cave.

### 2. A porta invocava o pet, e invocar é desmontar

Mesmo com o veto valendo, o caso que o usuário viu continuaria: o veto só
protege quando o pet está ATIVO, e `_conferir_o_pet_na_porta` só agia quando ele
estava caído.

Medido no log de 11/09: **17 desmontes na porta**, todos logo depois da venda. E
o relógio bate com o relato:

    08:47:35,1  HH: manutenção feita; próxima run
    08:47:36,2  Desmontando para invocar o pet
    08:47:37,1  Invocando pet
    08:47:38,6  Invocando pet
    08:47:40,4  Pet ativo                        <- 4,2 s depois do desmonte

Agora a porta **só olha e anota**. Quem invoca é `_do_preparar_dentro`, assim que
a instância abre — num desmonte que ele já paga pelos buffs. Adiar alguns
segundos troca um desmonte por zero, e é o mesmo padrão que
`Navigator._vigiar_o_pet` já usa no meio do trajeto: avisa aqui, conserta no
próximo ponto seguro.

### O que a medição também mostrou, e ainda não foi mexido

Dois números do mesmo log que não fecham, e que valem uma investigação própria:

  * **93% dos "O PET CAIU no meio do trajeto" terminaram em "o pet voltou
    sozinho"** (14 de 15), depois de uma mediana de 588 s e até 916 s — sem
    nenhuma tecla apertada. Ou o pet volta por conta, ou a leitura fica presa em
    falso por minutos;
  * **as 17 invocações da porta precisaram de exatamente 2 toques, 17 de 17.**
    Nunca 1. Isso não é ruído, e a docstring de `Memory.pet_active` já avisa que
    *"em várias classes a tecla é INTERRUPTOR, então o toque a mais desinvoca o
    pet que acabou de vir"*.

Nada disso foi alterado aqui — a correção acima não depende de resolver nenhum
dos dois, e mexer na cadência de `ensure_pet` sem medir seria trocar um palpite
por outro.

Travado por `test_montaria_e_preparo` (removido em 06/10/2026) (seção 2b) e
`test_rotina_da_hh` (removido em 06/10/2026).


## §35 — Sair de batalha longe do boss é rollback, não vitória (13/09/2026)

> *"ao se aproximar do último boss em HH, se o servidor der um rollback, o bot
> sai do estado de batalha por não estar mais perto de mobs. A máquina de estado
> conclui tragicamente que 'saiu de batalha = boss morreu' e encerra a cave
> prematuramente."*

### O exploit lógico

`in_battle == False` responde *"não há mais ninguém batendo em mim"*, e isso tem
DUAS causas que a flag não distingue: **o alvo morreu**, ou **o personagem
deixou de estar perto dele**. Um rollback de servidor produz a segunda sem a
primeira.

A trava espacial anula isso porque o rollback é, por definição, um evento de
POSIÇÃO: ele não consegue fabricar os dois fatos ao mesmo tempo. Morte
verdadeira acontece ao alcance do boss; rollback acontece longe dele. Exigir os
dois juntos — flag baixa **e** dentro do raio, no mesmo instante — deixa o
rollback sem nenhuma das duas assinaturas que ele sabe imitar.

### Por que "voltei para o ponto" não servia como prova

O código anterior já tinha o cheiro certo (§ da auditoria de 05/09) mas
validava na ordem errada:

```python
if self._vi_o_boss_cair(rotulo):          # prova forte: OK
    credita
if not alvo.voltar_para_ele(...):         # <- e AQUI estava o furo
    refaz o trecho
credita                                    # a CAMINHADA creditou o boss
```

Caminhar de volta para uma coordenada é trivial — prova apenas que o pathfinding
funciona. Medido no log de produção, 9 ocorrências:

| boss | onde a batalha acabou | distância | desfecho |
|---|---|---|---|
| Purple | (470,108) | 56 | CREDITOU e **saiu da cave** |
| Purple | (469,109) | 57 | CREDITOU e **saiu da cave** |
| Purple | (471,107) | 55 | CREDITOU e **saiu da cave** |
| Purple | (471,108) | 55 | CREDITOU e **saiu da cave** |
| Purple | (471,108) | 55 | CREDITOU e **saiu da cave** |
| Fa-Yuan | 4 episódios | 27–57 | CREDITOU |

Nenhuma tem `ALVO MORREU` nem confirmação de morte pela memória. O trecho real:

```
01:57:46  Saí de combate no Purple depois de 17s e 109 golpes -- considerando derrotado
01:57:52  HH: andei atrás dos mobs do Purple (estou em (470,108), o ponto é (526,108))
01:57:56  waypoint 1/1 alcançado em 3.7s | posição (511, 108)   <- parou a 15 do ponto
01:57:56  HH: Purple foi o último; os quatro feitos, saindo     <- cave abandonada
```

A caminhada de volta usa `tolerância 15`, então ela para **dentro** da folga e
devolve sucesso. O `Purple` é o último boss: creditá-lo é sair da cave.

Outras 12 ocorrências do mesmo padrão no `Fa-Yuan` **não** creditaram, e só por
sorte — ali a caminhada de volta falhava (`sem progresso indo para (272,136)`).
A correção não pode depender de o pathfinding falhar.

### A regra nova

`ponto_do_boss.verificar_morte_do_boss(ponto, onde_acabou, memoria_confirmou)`,
com `onde_acabou` lido **no instante em que a batalha termina**:

1. **A memória viu o nome cair** → credita, de qualquer lugar. É a pergunta de
   verdade (*"o boss morreu?"*) e é o caminho normal: 309 confirmações no mesmo
   log;
2. **Senão, a posição no instante da saída** dentro de `TOLERANCIA_DO_PONTO`
   (15) → credita. Reserva para quando a identidade não foi legível — pacote de
   mobs sem nome, alvo por id;
3. **Senão** → ROLLBACK. Não credita, não avança o trecho, e vai para
   `ATE_O_BOSS`.

`onde_acabou is None` **não** credita — o único lugar do ecossistema onde "não
sei" veta em vez de liberar, pela mesma razão já documentada em
`PontoDoBoss.estou_nele`: esta resposta autoriza creditar um boss, e errar para
o lado seguro custa refazer um trecho, contra perder a cave inteira.

### A recuperação já existia: é o `ATE_O_BOSS`

Não foi preciso escrever protocolo de retomada. O estado `ATE_O_BOSS` já
garante a montaria, retoma a rota pelo waypoint mais perto (`onde_retomar`, que
existe justamente por causa de rollback — §16) e termina na coordenada exata do
boss **andando pelo mapa**, sem o clique em linha reta que atravessa parede. A
vigilância de combate durante a volta é o ramo do topo de `_do_boss`, que já
trata "fora do ponto, EM BATALHA e A PÉ" matando até sair.

Por isso `PontoDoBoss.voltar_para_ele` **foi removido**: a caminhada deixou de
ser prova de qualquer coisa, e quem anda é a máquina de estados.

### O teto, e por que estourar não credita

`VETOS_ANTES_DE_DESISTIR = 3`. Cada veto custa refazer o trecho inteiro, então
insistir sem limite prenderia a run num ponto. Três cobre a dessincronia
passageira — nas 9 ocorrências medidas nenhuma se repetiu no mesmo trecho — e
devolve o controle em tempo de a rotina tentar outra coisa. O desfecho de
estourar é `RECUPERAR`, **nunca creditar**: creditar sem prova é o defeito que a
trava fecha. O contador zera ao fechar qualquer trecho, para que três rollbacks
espalhados pelos quatro bosses não derrubem uma run que está indo bem.

### A perseguição legítima de mob ranged não perde o boss

Mob ranged não vem até o personagem, então limpar o pacote às vezes termina a
dezenas de unidades do ponto — era o caso que o `voltar_para_ele` protegia.
Sob a regra nova esse caso perde o crédito IMEDIATO e **não perde o boss**: a
rotina refaz o trecho, chega ao ponto, e `esperar_entrar_em_combate` não engaja
porque está limpo. O crédito sai então pelo caminho de `SEGUNDOS_PARA_ENGAJAR`,
com o personagem COMPROVADAMENTE no ponto. Troca-se um palpite por uma volta a
mais e uma prova melhor.

### Vale para os quatro bosses, e não só para o último

A validação recebe um `PontoDoBoss` — o mesmo objeto que `do_trecho` devolve
para qualquer índice —, e `_do_boss` é caminho de código único para os quatro
trechos. Não há rótulo de boss dentro da função, e o teste
`test_a_validacao_NAO_DEPENDE_de_qual_boss_e` reprova se algum aparecer.

Travado por `test_ponto_do_boss` (removido em 06/10/2026) e `test_rotina_da_hh` (removido em 06/10/2026).


## §36 — Parado de propósito não é congelado (18/09/2026)

> *"fora de HH ainda tem acontecido de sair da montaria... as coisas que
> precisam desmontar são feitos dentro da cave e não fora, então não faz sentido
> acontecer casos do personagem desmontar estando fora da cave"*

**Todos os desmontes fora da cave eram falso positivo do vigia de
congelamento** — nenhum vinha do veto de `_preparar_para_agir`, que em 17-18/09
não precisou disparar uma única vez.

### O caso, medido

As **51** cutucadas fora da cave são a MESMA cena, repetida:

| de | para | "congelado há" | vezes |
|---|---|---|---|
| (-343,-294) | (-342,-288) | 15–23 s | 50 |
| (-342,-288) | (-343,-294) | **2034 s** | 1 |

(-343,-294) é o `PONTO_DA_VENDA`; (-342,-288) é a porta da cave. O trajeto entre
os dois tem **6 unidades**. E o "congelado há 19 s" é cravado no tempo da venda
mais a limpeza da bolsa:

```
00:01:16  Janela de venda aberta        ← o personagem para aqui, de propósito
00:01:28  HH: 19 slot(s) vendido(s)
00:01:31  HH: 4 item(ns) de lixo apagado(s)
00:01:32.338  Percorrendo 1 waypoints (tolerância 1.5, teto 5s)
00:01:32.339  CONGELADO em (-343,-294) há 19s ... (cutucada 1 de 2)
```

**Um milissegundo** depois de o trajeto começar. O personagem não estava
congelado: estava vendendo, que é o que se pediu a ele.

### A causa

`VigiaDoCongelamento.olhar` é chamado a cada volta do laço de deslocamento,
~4×/s, e mede `agora - self._desde`. O relógio vive no objeto e **atravessa as
chamadas de `follow_path`** — decisão deliberada de §23, porque o congelamento
medido acontece em trajetos curtos de 5 s e um relógio por chamada nunca
chegaria aos 15 s.

O que não estava previsto é que o relógio atravessa também os **intervalos em
que não há trajeto nenhum**. Parado no vendedor por 19 s, a primeira leitura do
trajeto seguinte via um relógio de 19 s e cutucava na hora. A de 2034 s é o
ciclo inteiro de uma run.

### O conserto, e por que NÃO é o alvo

O relógio agora só corre **enquanto o bot tenta andar**: se a leitura anterior
foi há mais que `maximo_sem_leitura`, o bot estava fora do laço de deslocamento
e o relógio recomeça.

**O destino NÃO serve como discriminador**, e isso foi verificado antes de
escrever o conserto: a manobra de destravamento chama `follow_path` de novo com
OUTRO waypoint enquanto o personagem segue congelado no mesmo lugar —

```
00:57:45  Destravando pelo waypoint 9/11 em (516, 212)
00:57:47  sem progresso indo para (516, 212) (distância 67) — relançando (2)
00:57:49  Destravando pelo waypoint 5/11 em (462, 170)
00:57:50  CONGELADO em (449, 206) há 15s tentando andar até (462, 170)
```

— então zerar por troca de alvo apagaria justamente os congelamentos
verdadeiros de dentro da cave. O que separa os dois casos é o **intervalo entre
leituras**: no congelamento real elas chegam sem parar; na venda somem por 19 s.

### O número é DERIVADO, e vem de quem anda

`maximo_sem_leitura` é injetado pelo `Navigator` com `TETO_DO_PORTAO` (6 s) — o
maior intervalo legítimo entre duas leituras dentro de um trajeto é o portão da
montaria, que pode segurar até esse teto antes de liberar o movimento. Injetado,
e não importado, porque `navegacao.py` é que importa `congelamento.py`; mexer no
teto do portão reajusta este sozinho.

### O que NÃO foi mexido

O veto de desmontar fora da cave (`_preparar_para_agir`) continua como está, com
a exceção do pet que o usuário definiu em 25/08. Ele não era o problema: em dois
dias de log não houve uma única ação de buff, poção ou comida tentando desmontar
fora da cave.

Travado por `test_congelamento_do_personagem` (removido em 06/10/2026).


## §37 — A confirmação do F1 era impossível por construção (25/09/2026)

### O que o log mostrou

Na abertura de cada luta da HH o bot aperta F1 (mira em si mesmo), confere, e só
então dá o TAB (§14). Nos logs de 23 a 25/09, "Não confirmei a auto-seleção
depois de 2 toque(s) em F1" saiu em **2.067 de 2.067** reancoragens nas fases de
luta: 100%. Cada uma custava ~0,49 s (dois F1, duas esperas) e um WARN.

### A causa: dois módulos se contradizendo

- `CombatEngine._estou_na_minha_propria_mira` perguntava a `alvo_atual()` e
  comparava NOMES; `None` virava "o F1 não pegou".
- Desde 11/09/2026, `Memory.alvo_atual()` devolve `None` **de propósito** quando
  a mira é o próprio personagem ("F1 MIRA EM MIM, E ISSO É DE PROPÓSITO" — medido:
  a conta de HH lê o próprio id no `TARGET_ID` em 29,9% das leituras).

Quando o F1 funcionava, a resposta era `None`; a confirmação nunca podia dar
certo. E o teste não pegou porque o dublê devolvia o próprio NOME em
`alvo_atual()` — combinação que o código real não produz. O comentário do
combate ainda dizia "não há leitura do id do próprio personagem neste cliente",
escrito antes de ela existir.

### Como ficou

A confirmação pergunta pelo ID: `Memory.estou_mirando_em_mim(id_do_alvo())`. E o
próprio id fica **guardado** (`Memory.meu_id`), pedido do usuário: *"salvar de
alguma forma qual o ID ao apertar F1, que sempre será o próprio"*. A leitura
fresca manda; o guardado só responde quando ela falha. O dublê do teste passou a
seguir o contrato real (id, e `None` para a própria mira), e o defeito de
produção virou teste de regressão.

Travado por `test_mira_do_primeiro_mob` (removido em 06/10/2026).

## §38 — Onde a rota trava, par a par de waypoints (26/09/2026)

Decisão Q11 do grilling: um relatório que SÓ APONTA, e quem valida é o usuário,
no jogo. Nada muda rota, tolerância ou tempo antes disso.

    ./.venv/Scripts/python.exe -m blazesbot.tools.relatorio_da_rota [--desde AAAA-MM-DD]

Ele lê o log de dev inteiro (inclusive `arquivo/` e `.gz`) e conta, por par de
waypoints, as passagens, o tempo do par e os problemas (travada, rollback, "sem
progresso", tempo esgotado, congelado). O waypoint é identificado pelo índice E
pela coordenada, porque o BC tem pontos a menos de 12 unidades de pontos da HH.
Desde 26/09 cobre as DUAS caves, mede o TEMPO PERDIDO de cada par (o que as
passagens gastaram acima da mediana dele) com a causa, e lista os pontos quentes
do `logs/eventos.log` (semanas de histórico). O `--desde` compara antes e depois
de qualquer mudança de rota — é o laço de aprender.

**A primeira leitura** (log de 25 e 26/09, 20.194 passagens em 56 pares) — os
quatro candidatos do topo, para conferir no jogo:

| trecho | par | passagens | travadas | rollbacks | sem progresso |
|---|---|---|---|---|---|
| Purple | 6 (450,136) → 7 (460,108) | 390 | 135 | 103 | 26 |
| Green Robmaster | 5 (462,170) → 6 (448,184) | 383 | 112 | 109 | 0 |
| Purple | 3 (454,220) → 4 (448,184) | 390 | 92 | 0 | 96 |
| Fa-Yuan | 18 (300,140) → 19 (282,138) | 461 | 83 | 88 | 0 |

### A análise completa (26/09/2026): o gargalo não é a geometria

Pedido do usuário: *"tente alguma forma de aprender se existem melhores [waypoints],
analise todos os waypoints, veja novos"*. O que os dados mostram:

1. **Contar travada engana; o que importa é tempo.** São ~16 s perdidos por run
   (335 runs). Pela causa: congelado 30 min, rollback 19, travada 10, e 31 min
   sem problema registrado (luta no caminho, reclique). Os pares que mais
   custam — Green Robmaster 3→4 (2,9 s/run) e Purple 5→6 (2,5 s/run) — têm
   POUCA travada: é o congelamento.
2. **Onde trava, o próprio alvo é alcançável.** Em todo ponto quente o
   destravamento escapa na PRIMEIRA tentativa em 94–100% das vezes, e quase
   sempre indo ao MESMO alvo (no (454,220), direto ao (448,184): 89 de 91) ou
   ao ponto onde já está (no (450,136): 54 de 56). Um waypoint novo ou mudado
   não resolveria: o caminho existe, a travada é momentânea.
3. **O rollback é do servidor.** 53% deles vêm logo depois de uma travada
   (10% antes de chegada normal); skill de velocidade e montaria aparecem
   MENOS antes de rollback que o normal. E ele puxa o personagem para pontos
   fixos: a porta Main Hall/Subway (448,184) é o ponto mais quente da cave (773
   rollbacks e 501 travadas em 16 dias).
4. **A alavanca que sobra é o congelamento** — ver §23: a primeira cutucada
   resolve 87% e a espera de 15 s é quase todo o custo. A medição que decide o
   novo limiar começou em 26/09.

**No BC** os pontos quentes são a pirâmide do Secret Altar (87% dos 644 eventos
de 5 dias), área já tratada como apertada. Sem run de BC no log de dev recente,
não há tempo por par para julgar; o relatório passa a medi-lo quando o BC rodar.
**Cuidado com o histórico:** até 26/09 a suíte de testes gravava no diário real
— 1.564 das 1.612 "travadas" do ponto (204,22) eram de teste. O relatório
ignora essas contas.

Travado por `test_relatorio_da_rota` (removido em 06/10/2026).

## A HH passa a contar nas Estatisticas (29/09/2026)

Pedido do usuario: as Estatisticas passam a ser gerais, "para qualquer cave".
So a BC gravava as runs no historico diario (`stats_diarias.registrar_run`); a
HH fechava a run da sessao (`stats.end_run`) e parava ali -- por isso a tela
nunca mostrou run nenhuma dela.

O par virou um metodo so, `BotContext.fechar_run(ok)`, e as duas caves fecham
por ele: a BC nos dois pontos de sempre (boss derrotado, morte na luta), a HH em
`_saiu` (so depois de a saida confirmar) e uma vez por morte em
`_do_recuperar`. Travado por `test_stats_diarias` (removido em 06/10/2026),
`test_rotina_da_hh` (removido em 06/10/2026) e `test_hh_combate_nivelado` (removido em 06/10/2026).

Limite aceito: a HH nao marca `marcar_chegada_ao_boss` -- sao quatro bosses, e
"ate o boss" nao tem um sentido so. As runs dela entram com esse tempo em zero;
runs, sucesso, falhas e duracao sao os mesmos da BC.

## A saída da HH sem o sono cego do link (29/09/2026, achado P1)

`clicar_link` dormia 0,75 s cegos depois de todo clique em link. Na saída, o
efeito é confirmado logo em seguida pelo `esperar_sair`, que PERGUNTA pela
posição com teto de `TETO_DA_SAIDA` (3,0 s). Nos logs de 28-29/09 foram 325 de
325 saídas "confirmado em 0-1 ms" DEPOIS dos 0,75 s: a troca de mapa sempre
coube no sono, e cabe com folga de 4× no teto. A saída passa
`esperar_depois=False` e deixa de pagar os 0,75 s.

**A redescoberta da porta NÃO mudou.** Ali a confirmação é o `esperar_entrar`,
com teto de 0,12 s em disputa. Tirar o sono encolheria a janela de 0,87 s para
0,12 s, e nenhum log mede quanto a entrada leva sem ele. É preciso medir antes.

## O alvo parado: 5 s sem perder vida, ou a mira em mim (30/09/2026)

**Substitui a decisão de 08/09 ("O detector de meio de luta foi construído e
SAIU"), por pedido do próprio usuário:** *"se identificar que não está baixando
a vida é importante trocar de alvo para não ficar travado (...) se em 5 segundos
não perdeu vida é pq o mob resetou, ou ele é inválido, ou está muito longe"*. E
sobre o risco: *"o F1 + TAB não tem risco na prática, ele só serve para resetar
o target"*.

**Medido antes (28-30/09, ~34 h, conta01):** em 6.412 mortes de mob comum, o maior
intervalo sem a vida cair desde a aquisição foi p50 1,5 s e p99 2,8 s. Só 15
(0,23%) passaram de 5 s, e esse é o custo: 15 F1+TAB inofensivos. Houve 177
travamentos reais, todos a 100%, o pior de 297 s. Das 5 lutas que bateram o teto
de 300 s, 4 são resolvidas: 1 mob parado e 3 com a mira em mim com mobs batendo.
A 5ª foi na Dupla, lida pela tela, e fica fora.

**A regra** (`bot/alvo_parado.py`, opt-in só em `_matar_ate_sair_de_batalha`):

- Com a flag de combate alta, o mesmo alvo passa 5 s sem ficar abaixo da menor
  vida já vista (só a vida pela MEMÓRIA conta), ou a mira passa 5 s em mim.
  Nesse caso sai F1+TAB (`reancorar_o_alvo`) e o relógio recomeça.
- Mob que resetou e cadáver preso também disparam.
- A mira em mim usa os mesmos 5 s porque é NORMAL por ~3 s no fim de quase todo
  pacote (238 de 324 episódios abaixo de 5 s). Um TAB na hora dispararia à toa.
- Não há freio numérico: o espaçamento de 5 s é o freio. A partir da 3ª falha
  seguida sai WARNING.
- Fica fora da fase de boss (Dupla e Purple): o Callet ficou 10,3 s sem perder
  vida antes do primeiro dano. Fa-Yuan e Green Robmaster são lutados como
  pacote e ficam dentro, com aceite do usuário: 1 pausa de 6,3 s em 301 lutas.
- O BC fica de fora até voltar a rodar e poder ser medido (decisão do usuário).
- Com a mira em mim, a leitura deixou de capturar a tela
  (`TargetHybrid.ler`, `AlvoInfo.sou_eu`). Antes ela lia a MINHA barra a cada
  0,15 s e via "vivo".

Travado por `test_alvo_parado` (removido em 06/10/2026).

## O "AoE até mana" da aba HH passa a valer na HH (06/10/2026)

O motor de luta compartilhado (`bot/combate.py`, `_rotacao_de_ataque`) lia o
limite de mana do AoE de `settings.bc` também na HH: o ajuste da aba HH era
gravado e nunca lido. É o mesmo defeito que já tinha sido consertado no
`attack_delay` (ver `AccountSettings.cave`). Agora a leitura passa por
`ctx.cave`, que devolve a configuração da cave que está rodando. Pedido do
usuário: *"se cada aba tem sua configuração, deve usar a respectiva"*.

Conferir no log de uma run de HH com mana baixa: o AoE deve sair da rotação
quando a mana fica abaixo do valor da aba HH, não do da aba BC.

## A HH roda só sozinha — o modo "Com a Fada" sai (06/10/2026)

Pedido do usuário: *"Happiness Hall será apenas sozinho, a opção com a Fada será
removida, então não precisa ser ensinado, só ensina como faz sozinho"*.

`HH_COM_A_FADA = False` em `config.py` faz `normalizar_modo_do_reset` devolver
sempre "solo". Como a normalização roda na LEITURA do `config.json` e no Salvar
da ponte, a conta que tinha "fada" gravado sobe em "solo" sem ninguém abrir o
editor. O campo "Modo" saiu da aba HH das três versões, e o guia e as dicas
deixaram de ensinar a Fada na HH.

O que NÃO mudou, de propósito: o código da HH + Fada (`bot/hh/fada.py` e os
ramos `MODO_FADA_DA_HH`) continua. Religar é o interruptor mais o campo de
volta na tela.

## LIMPAR MOBS A PÉ E A CAIXA DO LIXO SAÍRAM (25/10/2026)

Decisão do usuário: *"nos configuramos para sempre andar de montaria ate o
boss, entao nao tem o porque limpar os mobs a cada X pontos"* e *"o bot sempre
vai jogar o lixo fora e sempre vai vender a cada X runs [...] caso o usuario
nao queira jogar item fora, é só ele nao escolher nenhum item para deletar"*.

- **`hh.limpar_mobs_a_cada` saiu** com `_limpar_os_mobs_do_caminho`. A limpeza
  a pé herdada do Lua (item 6 lá em cima) não existe mais; a passagem bloqueada
  (`_ao_chegar_no_waypoint`, só em combate) continua.
- **`hh.deletar_lixo` saiu.** O interruptor do descarte é a seleção
  (`hh.apagaveis`): vazia, a bolsa nem abre. A trava da pasta só da HH (§ "O que
  NÃO mudou" acima) continua. O portão do Iniciar (`web_lixo.lista_ociosa`)
  passa a tratar a HH como sempre ligada, então conta de HH sem item marcado
  recebe a pergunta no Iniciar, como o APP com a limpeza ligada.
- Chave velha no `config.json` é descartada por `Settings._filtra`.

## Reviver na entrada no meio da run: a rota passa pelos trechos já feitos (25/10/2026)

**Medido no log do Zé (conta conta06, 25/10/2026 19:08–19:30):** morreu no
Purple (trecho 4), reviveu na entrada em (55, 31). `_retomar_dentro_da_cave`
manteve o trecho 4 — certo, os três primeiros estão mortos —, mas o
`onde_retomar` só procurava nos waypoints do trecho 4: o mais perto era o 8/12,
a 412 unidades, do outro lado das paredes. O minimapa foi em linha reta, travou
em (148, 58) e o ciclo ATE_O_BOSS → "não cheguei" → RECUPERAR → SITUAR girou
mais de 17 minutos sem sair dali.

**Decisão:** longe do trecho atual (acima de `rota.RAIO_DA_AREA`, a régua de
"fora da rota"), `HHRoutine._rota_ate_o_trecho` encadeia os trechos 1..atual
(o fim de um é o começo do seguinte) e retoma pelo waypoint mais perto da cave
inteira: da entrada, o 1/57 a 27 unidades. Os bosses no caminho já caíram; o
reset só vem na saída. Abaixo da régua (o normal: do boss 3 ao 1º waypoint do
Purple são 35) nada muda.

**Alternativa não escolhida:** sair da cave e recomeçar a run — joga fora três
bosses feitos e contraria a regra já escrita de "o trecho em andamento ganha".

**É geometria a cada volta, não bandeira:** se travar no caminho, a volta
seguinte acha de novo o trecho anterior mais perto.

## Os quatro pontos lutam pelo laço de mobs (25/10/2026)

**Fato do jogo (usuário, 25/10/2026):** todo boss da HH vem com mobs comuns em
volta -- mesmo o Purple, que é um boss só. Além do boss, todos precisam morrer.

**Medido no log do Zé (conta06, 25/10/2026 19:04–19:08):** o Purple usava
`lutar_contra_um_boss` com `tabs_ao_morrer = 0`. Chegando já em combate, o
F1+TAB de abertura mira o mob MAIS PERTO, que pode ser um comum; ele morre e
ninguém troca de alvo. A rotação seguiu 239 s e 454 golpes, com "Invalid
target." na tela, até a personagem morrer apanhando do boss e dos mobs. As runs
1 e 2 fecharam o mesmo ponto em 71 s e 77 s.

**Decisão:** os quatro pontos usam `_matar_ate_sair_de_batalha` -- TAB a cada
morte até a flag de combate cair, F1+TAB quando o TAB não sai do cadáver. Do
alvo parado (`bot/alvo_parado.py`), no ponto de BOSS só vale a metade "mira em
mim": os 5 s sem perder vida largariam um boss vivo (a regra de 30/09/2026
continua). `mapa_hh.tabs_ao_morrer` saiu, sem chamador.

**O que se perdeu de `lutar_contra_um_boss`, e por que não faz falta:** a espera
de 4 s com TAB de aquisição (a rotina já espera `SEGUNDOS_PARA_ENGAJAR` antes
de lutar, e só luta com a flag alta) e o `calibracao.salvar()` no fim da luta
(placar da BC). A BC continua com `lutar_contra_um_boss`, intacta.

**Ganho de brinde:** o laço lê o alvo, então a morte do boss pelo NOME
(`_vi_o_boss_cair`) passa a ser vista também no Purple.

## A cura entre os bosses: depois da luta, antes de montar (25/10/2026)

**Decisão do usuário (grilling de 25/10/2026):** a HH não cura em batalha. A
cura passa a ser depois de cada ponto -- menos o Purple, que sai da cave --,
assim que a luta acaba e ANTES da montaria: *"ao matar tudo e sair de batalha o
personagem criou um lugar seguro para se curar e logo depois pode ativar a
montaria e continuar"*.

- **Dois números na aba HH:** `hh.cura_abaixo_pct` (padrão 30, 0 desliga) e
  `hh.cura_ate_pct` (padrão 80). Gatilho sempre menor que o alvo
  (`config.normalizar_cura_entre_bosses`, e a tela empurra um ao mover o outro).
  A cura da entrada continua com `potions.hp_pct`.
- **Ordem:** Super Skill (uma vez por episódio), skill de cura (a Fada), poção
  parado 15 s. Teto: `potions.max_heal_seconds`.
- **Combate no meio:** interrompe, mata pelo laço de mobs, retoma UMA vez.
  Voltou de novo: mata e segue -- a cura fica para o próximo boss. Exceção:
  abaixo de `VIDA_CRITICA_PCT` (15%, número do usuário) insiste curar-e-matar até
  passar do `cura_abaixo_pct` (sair da zona de perigo, não chegar ao alvo).
- **Vida crítica vai para o log** (WARNING) sempre que aparece depois de um
  boss -- pedido do usuário, como parâmetro a mais para ler as mortes.
- **Saiu da HH o top-up de 50% ao chegar** (`curar_antes_do_boss`): curava onde
  os mobs puxam para o combate, e seriam duas curas no mesmo intervalo. A BC
  continua com ele.

Mora em `bot/hh/cura_entre_bosses.py` porque é regra desta cave e porque
`combate.py` está no teto da catraca de tamanho.

## O alvo parado vale inteiro nos pontos de boss (25/10/2026, 21:28)

**Medido ao vivo (conta conta06, local):** na Dupla, o F1+TAB de abertura
pegou o **Elite Callet**, que ficou **55 s a 100%** na mira (21:28:34 → 21:29:26)
sem tomar dano. Com só a metade "mira em mim" ligada no ponto de boss, nada
reagiu; o usuário deu um TAB manual e a luta seguiu (Lechers caindo, TAB a cada
morte). É o mesmo defeito que o APP já resolve.

**Decisão (usuário):** os quatro pontos usam o alvo parado inteiro -- 5 s sem
perder vida, ou a mira em mim, → F1+TAB. Substitui a exclusão de 30/09/2026
(o Callet parou 10,3 s antes do primeiro dano): largar o boss custa um F1+TAB,
ele segue vivo com a flag alta e o TAB da morte seguinte o traz de volta;
ficar preso nele custou quase um minuto.

## Alvo sem nome: F1+TAB sem esperar a janela (25/10/2026)

> Revisto em 13/12/2026 (fim do arquivo): alvo sem nome PODE tomar dano.

**Ao vivo (Purple, 21:32):** depois da morte do boss o TAB pegou `#311447067`,
`#19152463` e `#283259845` -- a memória acha o id, mas não o nome -- e cada um
ficou 7–10 s a 100% na mira.

**Medido nos logs de dev (23–25/10/2026):** 28 de 28 alvos sem nome NUNCA
perderam vida. Alvo com nome: 1.965 de 2.184 perderam, p50 1,4 s / p99 3,6 s
até o primeiro dano.

**Decisão:** `AlvoParado` dispara F1+TAB na 2ª leitura de um alvo sem nome,
sem a janela de 5 s. Vale perto de boss também (boss sempre tem nome) e, por
ser a mesma peça, no PCP.

## No trajeto, em batalha e a pé: mata na hora (25/10/2026)

**Regra do usuário:** *"só para de matar e dar TAB quando sair de batalha, que
daí nesse momento pode subir na montaria, e caso volte a entrar em batalha e
não está montado, volta a atacar, o importante é não deixar o personagem
morrer"*.

O laço de luta já só termina com a flag de combate baixa (TAB sem teto enquanto
ela está alta). O que faltava era o trajeto: o gancho
`Navigator.matar_quando_o_trajeto_trava` (só a HH liga) disparava apenas depois
de `SEM_PROGRESSO_SEGUNDOS` sem avançar -- andando a pé em batalha o personagem
seguia apanhando. Agora a conferência é a cada volta do laço de rota: em batalha
E a pé, mata até sair antes de clicar o minimapa de novo. Montado não muda nada
(montado corre). O BC não liga o gancho e não é afetado.

## A flag baixou, o golpe para (25/10/2026)

**Queixa do usuário:** a saída de batalha demorava a ser reconhecida, e nesse
meio-tempo o bot matava mobs que não precisava.

**Medido nos logs de dev (23–25/10/2026):** em 50 de 492 lutas da HH a flag de
combate baixou e VOLTOU antes de a saída confirmar; a luta se estendeu, da 1ª
baixada ao fim, mediana 24,8 s, p90 77 s, máximo 119 s -- 35 min em três dias.

**Causa:** `_matar_ate_sair_de_batalha` passava `atacar_na_confirmacao=True`:
o golpe seguia nos 2,5 s de `CONFIRMACAO_DE_SAIDA_DE_COMBATE` e puxava o mob
seguinte (o TAB da última morte já tinha mirado um mob novo, ainda fora de
combate). A insistência nasceu da virada de fase do boss da BC
(`ATACAR_DURANTE_A_CONFIRMACAO_NO_BOSS`), e o próprio comentário dela diz que
fora da sala do boss bater depois da luta "é como se convida o mob seguinte".

**Decisão:** na HH, `atacar_na_confirmacao=False` em toda luta. Mob que ainda
está batendo religa a flag sozinho e a luta continua. Os 2,5 s da confirmação
não mudaram (são a maior piscada medida entre mobs, 2,1 s, com folga) -- mexer
neles exige medir a piscada na HH. A BC não muda.

## Em batalha e a pé, mata antes de montar; o destravamento é o laço da HH (25/10/2026)

**Ao vivo (conta06, reaberto às 21:57:25 no meio da luta do Purple):**
`PREPARAR_DENTRO` gastou 13 s em dois tetos de 6 s do `ensure_mounted`
apertando a montaria contra a recusa do jogo (em batalha), e só então o portão
chamou o destravamento. O destravamento era `limpar_o_combate` (o do BC: um
por vez, pausa depois de cada morte): 7 mortes em 46 s, ~5,6 s entre uma
e outra -- a leitura dele só chegava com o mob já morto (`0.0% alvo novo`;
não é TAB caindo em cadáver: TAB nunca cai em cadáver, só fica nele quando
NÃO funcionou). 63 s até montar.

**Decisão:**
- `HHRoutine._montar_para_andar`: em batalha (`is True`) e a pé, mata pelo
  laço da HH ANTES de pedir a montaria. Vale nos pontos de dentro da cave
  (preparo, trechos, saída). O portão do navegador continua sem checagem de
  batalha (decisão firme dele; serve o BC).
- `_destravar_o_combate` (o gancho do portão) passa a ser
  `_matar_ate_sair_de_batalha`: TAB na hora a cada morte, F1+TAB quando o TAB
  não sai do cadáver, alvo parado. `limpar_o_combate` segue só no BC.

## O nome do Purple entra em `bosses.py` (25/10/2026)

**Queixa do usuário:** depois de limpar o last, o personagem anda um pouco e o
bot volta ao waypoint do boss, que está limpo, antes de sair.

**Causa:** `NOMES_DOS_BOSSES` não tinha o Purple ("o trecho 4 não foi alcançado
no log" de 05/09). Sem nome, `_vi_o_boss_cair` nunca confirma, e o veredito de
`verificar_morte_do_boss` cai na prova de POSIÇÃO: fim de luta a mais de 15
unidades do ponto = "ROLLBACK", volta e espera 5 s. 22 vezes nos logs de dev.

**Medido:** `ALVO MORREU: Buddhist Monk Purple Moon` 20 vezes, sempre o mesmo
texto. Entra como `BOSS_4`.

**A regra do lag NÃO muda:** a memória vendo o nome cair é a prova 1 de §35
(vale de qualquer lugar -- rollback não mata boss na memória). A posição segue
como reserva quando a morte não foi vista (pet ou área matou fora da mira).

## A escada do trecho 3: trecho que falhou recomeça do boss anterior (25/10/2026)

**Ao vivo (conta01, 23:08:59 → 23:51):** a caminho do Green Robmaster um lag
puxou o personagem de volta para perto do waypoint 1 (412,136). Refazendo, ele
"alcançou" o waypoint 2 (426,136) parado em (422,132) -- 5 unidades, dentro da
tolerância 7 -- só que no CANTO ao lado da escada. Dali nenhum clique o move
("Failed to auto-path"), o destravamento não oferece voltar (está "na rota"),
e o ciclo ATE_O_BOSS → RECUPERAR de 34 s girou 42 min.

**Fato do jogo (usuário):** o waypoint 1 do trecho 3 fica no PÉ da escada; do
canto ao lado dela não dá para voltar e acessar a escada. A escada é um dos
únicos pontos de perigo de travamento da HH. O usuário destravou voltando ao
último waypoint do boss anterior e indo daí ao waypoint 1.

**Decisão:** `HHRoutine._rota_pelo_boss_anterior` -- o trecho que falhou
(`seguir_rota` False) começa a volta seguinte pelo último waypoint do trecho
anterior (o ponto do boss que acabou de cair) e refaz o trecho desde o
waypoint 1. Vale para todo trecho com boss antes; o trecho 1 segue igual.
Um trecho que dá certo desliga o recuo.

## Fora da cave não se cura (31/10/2026)

**Medido no log da conta06, 31/10/2026:** saiu da cave às 08:06:58 com 9%
de vida. Com a run fechada, o RECUPERAR voltou a "curar em emergência" FORA
da cave, e todo trajeto até a porta abortou em 3 ms por "HP crítico". O
ajuste fino da porta falhou, a rotina caiu no caminho dos arredores (que anda
para LONGE da porta), o personagem derivou até (-344,-328) -- 40 unidades da
porta, além do `RAIO_DA_PORTA` -- e o SITUAR passou a mandar procurar a
Transport Fay, que só existe em Stone City. 1041 buscas pegaram 'Firewood' até
o corte de 120 min às 10:07.

**Regra do usuário:** *"do lado de fora da cave não precisa se curar de forma
alguma, apenas dentro da cave; caso apanhe fora não tem problema, são mobs
muito fracos"*.

**Decisão:** `HHRoutine._a_cada_volta` liga `nav.cuidar_da_vida_no_trajeto`
só com a coordenada dentro da caixa da cave; o `_do_recuperar` só chama
`_curar_em_emergencia` dentro dela. O `_do_sair` agora cobre também o
diálogo do Servant Child com o aborto desligado (às 08:06:57 o encostar nele
abortou a 9%).

**Fora do escopo, mas medido no mesmo log:** 8 poções subiram 1% cada
("Provável falta de poção na bolsa"). Sem poção de verdade, dentro da cave
o aborto por HP continua acontecendo -- é estoque, não código.

## Perto da cave volta-se à porta; a Fay só em Stone City (31/10/2026)

**Mesmo episódio da seção anterior.** Duas falhas da rotina, além do HP:

1. Em `ETAPA_NA_PORTA`, o ajuste fino que falhava CAÍA no caminho dos
   arredores do teleporte -- (-268,-488), ~200 unidades da porta. Era isso
   que afastava o personagem.
2. A 40 unidades da porta, com o nome preso em `Happiness Hall Main Hall`, a
   etapa virava `ETAPA_LONGE` e a rotina procurava a Transport Fay fora de
   Stone City, onde ela não existe.

**Medido em `data/mundo.jsonl`** (ligações de área, conta01, 4 viagens): Stone
City -> West Suburb of Stone City -> Outside Black Wind Camp -> Black Wind
Camp -> Black Wind Camp Dungeon (a porta). Distância à porta: Black Wind Camp
53-206, Outside Black Wind Camp 207-245, West Suburb 213+. A única chegada da
Fay no log de dev ficou em (-255,-484), 214 unidades.

**Regra do usuário:** *"a partir do momento que está na frente de HH, o
máximo que ele vai andar é para vender e voltar para tentar entrar na cave"*;
e voltar *"pelo minimapa ou pelo surroundings, dependendo da distância"*.

**Decisão:** `ETAPA_PERTO_DA_CAVE` (nome em `LUGARES_PERTO_DA_CAVE` ou
coordenada a até `MAP_DISTANCE_THRESHOLD`, fora de Stone City pela
coordenada). Na porta ou perto dela, `EntradaDaHH.voltar_para_a_porta`:
minimapa até 50 unidades, painel de arredores acima; a falha tenta de novo
dali. `ETAPA_LONGE` fora de Stone City passa por
`_voltar_a_rota_na_largada` (Guild Token/Return Charm, ou desliga) antes da
Fay. `RAIO_DA_PORTA` (30) não mudou: ele segue respondendo "posso clicar?".

## O loot do boss: o catador clicava longe do cadáver (02/11/2026)

**Relato:** o Zé disse que o personagem não pegava os itens do chão. O usuário
nunca usou o catador na HH.

**Evidência, e o limite dela:** nenhuma linha do catador nos logs do usuário, do Zé
(25/10 a 01/11) e do Bob, em 2.900 mortes de boss. O catador estava desligado em
todas essas runs, então **a falha não foi observada**: o diagnóstico abaixo vem do
código, do log da luta e do RaaskiBot. Nenhum log comprova o catador nem na BC.

**O defeito no código:** anel de 40 px em volta do personagem, com ~60 px por
unidade de mundo (`bc/vendor.py`). Na HH o boss morre no meio do pacote.

**O que o usuário disse do jogo:** o loot do boss fica mais de 30 s, dá para pegar
montado, e o clique direito em mob vivo dá um ataque básico nele. O "Pick up all" é
o mesmo da BC.

**Hipóteses que essas respostas derrubaram:** catar depois de montar não impedia o
loot, e chegar ~18 s depois da morte (Fa-Yuan do Zé: morre às 22:07:07, montaria
confirmada às 22:07:25) ainda cabe nos 30 s. O loot continua antes da cura porque
ela pode levar até `max_heal_seconds` (120 s), e aí o prazo estoura.

**RaaskiBot** (`AutoPick`, `RaaskiBot_area_logica_bot.md` §5a): após CADA morte,
escreve a posição do cadáver igual à do personagem e clica com o direito numa grade
em volta do centro; depois `Pickup All.bmp` com o esquerdo. Isso confirma que o loot
sai pelo cadáver. A escrita fere a regra de `write_position`; aqui o personagem anda.

**Não medido, a primeira rodada é a medição** (o log traz cadáver, distância,
clique e tempo):

- Se o cadáver do boss continua na tabela de entidades quando a luta acaba. O loot
  dura mais de 30 s, mas a tabela pode soltar a entidade antes (os 7 a 13 s medidos
  são de seleção de mob comum). Nesse caso o log diz "não está na tabela", e a saída
  é guardar a posição na hora da morte.
- O tamanho da grade (40 pontos, alargada da do Raaski para a câmera daqui).
- Se a mira num mob vivo aparece a tempo de parar o clique seguinte.

**Reprovado:** escrever a posição do cadáver, e projetar mundo em tela: a escala
não está medida, enquanto andar até ele dispensa a conta.

## 03/11/2026: a largada não repete a venda e a limpa que a manutenção acabou de fazer

Usuário, vendo a `conta06`: *"ele vendeu, deletou os itens, ai quando foi pra porta para tentar
entrar, ele voltou vendeu dnv e deletou dnv, isso nao e para acontecer, so vende e deleta um vez"*.
Medido às 00:44: `MANUTENCAO` vendeu 10 itens e apagou 2; 3 s depois a `venda da largada` abriu a
janela de novo (0 vendidos) e apagou 1. Acontece quando a largada ainda está pendente ao fim de uma
run: a conta caiu dentro da cave e voltou (00:39-00:40), ou o farm foi religado lá dentro, porque
`a_hh_comecou` zera as duas travas. Agora `anotar_a_venda` e `anotar_o_descarte` também marcam a
largada como feita. Venda impedida não anota, e a largada continua tentando. A conferir: depois de
uma queda dentro da cave, sem `HH: venda da largada` na primeira passada pela porta.

## 03/11/2026: o pet caído é invocado nos pontos em que o personagem já está a pé

Usuário: *"depois da queda a conta conta06 nao ativou novamente o pet [...] e muito importante que
o pet esteja ativo, principalmente dentro da cave"* e *"eu ativei manualmente [...] pois ele estava
batendo no last boss e nos mobs ja sem mana pq nao tinha o pet"*. Log: a queda das 00:39 voltou em
(461, 152), o ramo `retomando no meio da cave` só garantia a montaria (regra de 04/09: verificação só
na entrada), e `_manter_pet` só avisa. Foram 199 s sem pet, até o toque manual das 00:43:59, em plena
luta. Esse toque prova que invocar em combate funciona. A BC já cobria a volta dentro da cave em
`_antes_do_laco`; a HH não, de propósito (§34), para não desmontar fora dela.

`core/pet.invocar_se_caiu` (`INVOCAR_O_PET_A_PE`) chama `ensure_pet` em três pontos: antes de montar,
ao sair do combate e no começo de cada luta (este pode desmontar, porque a luta desce de qualquer
jeito). **Montado no corredor continua sem invocar**: a regra de 04/09 segue valendo ali. Nos primeiros
30 s depois de trocar de mapa não chama: na entrada o preparo acabou de tentar, e a luta seguinte
tenta de novo. O caso das 23:32 de 02/11 (7 toques sem efeito) não conta: o pet não estava na tecla 7. A conferir: depois de
uma queda dentro da cave, `Invocando pet` e `Pet ativo` antes da luta ou da montaria.

## 03/11/2026: o mapa de colisão real da cave sai de `data.evp`

Pedido do usuário: limpar a run, evitar mobs desnecessários e parede, com ideias fora da caixa. Achado
por engenharia reversa do `client.exe`, só leitura. **Vale para qualquer mapa do jogo, não só a HH.**

**Como ler.** `data.evp`: 36 bytes ASCII, `NORMAL_PACK_TYPE`, versão `0x66`. Tabela de arquivos no
deslocamento gravado no cabeçalho (`0x5bbc2186` nesta versão), 34356 entradas com nome, deslocamento,
tamanho gravado e tamanho final. Bloco: 8 bytes de tamanhos, primeiros 64 bytes cifrados em TEA, resto
zlib. TEA: chave `98dff541 2b4805c2 01af979b d8144ba5` (`client.exe`, `bac280`), 32 rodadas, soma
inicial `0xC6EF3720`. A HH é a cena `fb002` (`scenes.csv`, cena 3, `maps/fb002/fb002.xml`), com 3 blocos
lado a lado: `fb002_000000`, `fb002_001000`, `fb002_002000`. A colisão é o `.blb`: magic `0x0adfc3`,
versão `0x507`, tag `0x211` com tamanho, tag `0x212`, u32 (tamanho do zlib + `0x81`), zlib, e por dentro
PackBits (bit 7 ligado repete o próximo byte `(c&0x7f)+1` vezes; senão copia `c+1` literais). Dá uma
grade 256x256 de 1 byte: 0 andável, 1 parede. `G[y, x]`, 1 célula = 1 unidade do jogo, sem inverter y.

**Validação.** 2552 pontos únicos da trilha de 03/11: 4 em célula de parede (0,16%, borda de 1 célula).
Do censo, 1260 de 1261 andáveis; com y invertido, só 20%. Isso reprovaria um parse errado. A escada do
trecho 3 não foi localizada na grade.

**O que os números dizem da rota (13 runs, conta06).**
- Comprimento atual x mais curto com folga 2: Fa-Yuan 490 x 461, Dupla 242 x 221, Green 244 x 230, Purple
  274 x 245. Sobra ~93 u por run, ~9 s a 10 u/s. Com folga 3 não há caminho em nenhum trecho: as portas
  são estreitas, então a folga tem de ser custo, não corte.
- Segmentos que cruzam célula de parede: Fa-Yuan (162,82)->(188,104) e (322,140)->(300,140); Purple
  (470,108)->(478,108).
- Aggro medido, montado: início da perseguição p10 9,1, p50 13,9, p90 21,1, sem corte nítido; a 26 u ou
  mais quase nada vem. 31 de 36 grupos que puxam em quase toda run estão a 5 u ou menos da linha, então
  deslocar waypoint pouco não os tira do caminho.

**Reprovado com medição.** (112,65) no Fa-Yuan é parede. x=401-402 no corredor do boss 2 passa em cima de
pilares. "Passar a x=397 evita 0,8 a 1,2 mob" não se sustenta: com a curva global, o esperado sobe. Poção de
batalha na luta: a poção normal só funciona fora de batalha. O custo de cada mob em tempo de luta não é
estimável: rho 0,15, IC95 da inclinação de -1,6 a +2,1 s por mob, n=40.

**Em aberto, a medir antes de mexer.** No Purple, a luta segue em média ~17 s depois da 1ª queda da flag,
com os mobs vivos a 100% e parados em 7 de 12 visitas. Não está provado o que religa a flag.

## 03/11/2026: o salão do boss 2 pela esquerda (a medir)

Usuário: passar à esquerda (oeste, x baixo) evita os mobs do outro lado; a linha que ele desenhou era só
exemplo. Rota: (379,190), (383,190), (383,158), (398,150), (410,150), (408,128): 87 u contra 95 antes.
x=383 dá 2 de folga dos pilares em x=385-386; x=384 daria 1. O caminho mais curto de todos,
(383,190)->(409,158)->(409,128), tem 76 u, mas cruza o lado que o usuário manda evitar.

**O modelo não decide isto, e está registrado de propósito.** O salão tem ~40 u de largura, então quase
todo mob fica a menos de 26 u de qualquer linha, e a curva global dá ~6 mobs por run em todas as opções.
O que apoia a esquerda é a experiência do usuário e os mobs do leste a 7-12 u, que vieram em só 4 de 18.
Quem decide é a medição: mobs puxados no salão e tempo do trecho, 4,4 a 4,9 mobs por run antes.

## 03/11/2026: a HH repõe a poção de HP, de 5 em 5

Pedido do usuário: *"a cada 5 potes usados, voce compra de volta, para sempre ter a quantidade inicial"*.
Fluxo da demonstração filmada: NPC, `Purchase Item`, um clique por lote na última poção da grade, `Buy`.
`VendedorDaHH.repor_pocoes` roda logo depois da venda.

**Contar por tecla, e não pelo número da barra.** O número dá para ler nos quadros, mas o usuário
reprovou como base: tecla e slot são do jogador, e cada nível tem a sua pilha. `Input.ao_apertar` soma
cada envio da tecla `hp_potion`; `hh.pocoes_usadas` guarda a conta no `config.json`. **Limites aceitos:**
poção usada à mão não entra, e tecla que o jogo ignorou entra. **Cada lote é conferido no carrinho (grade de baixo), e a compra
é confirmada pela janela Buy fechar, sem o dinheiro desmentir;** sem isso, a conta não muda e a próxima
venda tenta de novo. A BC fica de fora por decisão do
usuário. Ícone: `data/templates/estado/pocao_de_vida_loja.png`, testado em 299 quadros com a janela Buy,
semelhança 0,97 ou mais nas 3 poções. **Sem ele a compra não acontece**: vai junto no pacote dos testadores.

## 03/11/2026: os três segmentos que cruzavam parede

Pela grade de colisão, com o menor deslocamento: (162,82) virou (165,82), folga 0 para 2; (322,140) e
(300,140) viraram (322,142) e (300,141), desviando os pilares em x=309 e x=319; (470,108) virou (473,103),
contornando o pilar em x=474. Validado só na grade. Não houve medição de rollback nestes pontos antes da
mudança: a comparar no log.

## 03/11/2026: a saída da HH é a pé

Usuário: sair a pé se ainda estiver em batalha, e a montaria só fora de batalha, mesmo já fora da cave.
A rotina montava (matando antes, se em batalha) para andar 16 u até o Servant Child e descer para falar.
Agora `mapa_hh.SAIDA_A_PE` desliga `_exigir_montaria` no trecho. `_manter_montaria` passou a respeitar o
mesmo interruptor, senão repunha a montaria no meio do trajeto; quem usa `_exigir_montaria=False` já aceita
ir a pé. **A BC não saía assim:** `bc/routine.SAIDA_A_PE` foi reprovada em 31/10 (a espiral do Skull Herald
monta antes de clicar: 6,8 s a pé contra 5,3 s montado) e segue desligada; lá só o caso EM BATALHA vai a pé,
porque o jogo recusa a montaria. O commit `2e387b6` diz "como na BC": está errado. **O que isto não muda:** a luta do último boss ainda vai até a flag cair, e é
essa espera que custa mais (~17 s no Purple, ~10 s no boss da BC). Sair na morte do boss depende de resposta
do usuário sobre o loot.

## 07/11/2026: perfil das runs (conta01 × conta06) e a pausa fora da cave

Perfil dos logs de 05-07/11 (conta06 ~190 runs, conta01 ~13), mediana por run: BOSS ~48 s por boss na
Zezo (tamer, mais fraca) e ~40 s no conta01 (wizard); ATE_O_BOSS ~33/29 s por trecho, deslocamento real
(a diferença é a montaria, 90% × 120%); PREPARAR_DENTRO 41,6 s na Zezo (entra com HP p50 44% e cura com
2-3 poções) × 5,6 s no conta01; ENTRAR p50 28 s, p90 113 s na Zezo, quase tudo disputa de vaga (jogo).
O que saiu dele: a última poção sai no mínimo (`combate.md`, 07/11) e o "já montou?" a cada 0,25 s
(`navegacao.md`, 07/11).

**A pausa entre estados fora da cave caiu de 0,4 s para 0,15 s**, o valor da BC em produção. O 0,4 não
tinha medição ("fora da cave não há pressa") e saía ~4 vezes por run. A pausa é escolhida pelo estado
NOVO (`rotina_de_cave`): vale nas transições PARA MANUTENCAO, PREPARAR, ATE_A_PORTA e ENTRAR; a de
ENTRAR->PREPARAR_DENTRO já era `PASSO_DENTRO` (0,05 s). A disputa da porta é laço interno do
`_do_entrar` e não passa pela pausa. A linha "preparo feito (HP N%)" passou a trazer a vida na largada. A conferir: nenhuma falha nova logo no começo da MANUTENCAO (diálogo
ou clique no vendedor saindo antes de o mapa carregar).

**`sair_do_time` pergunta em vez de dormir (07/11/2026).** Depois do clique em "Leave the team" o bot
dormia `tick(0.5)` e só então lia o time. Roda DENTRO da cave, logo ao entrar (`_entrou`), uma vez por
run. Agora lê `team_size` a cada 0,1 s e sai no primeiro "sozinho" (<= 1); memória muda (`None`) cumpre
os 0,5 s como antes. O 0,4 s antes do clique fica: nesta máquina o template do menu não casa (o log diz
"coordenada"), então não há o que perguntar ali, e clicar antes de o menu pintar acerta "PK Mode".

**A skill de velocidade não é gasta no SAIR (07/11/2026).** Log de 05-07/11: a `conta06` acionou a
skill 164 vezes no trecho 1, 14/18/9 nos trechos 2-4 e **20 no SAIR**. O SAIR são ~25 u (a pé desde a
decisão de 03/11), onde +30% rende ~0,3 s e a própria tecla corta o movimento (~1 s, 31/10/2026). Pior: a
recarga é de 6 min e a próxima run começa o trecho 1, o mais longo (471 u), uns 100 s depois -- com a skill
em recarga. `Navigator.usar_velocidade` desliga no `_do_sair`, junto com `cuidar_da_vida_no_trajeto`. A
conferir: zero "Skill de velocidade acionada" na fase `sair` e mais usos no trecho 1.

**Reabrir o bot no meio da cave continua do boss em que estava (07/11/2026, usuário).** Revoga a regra
de 03/09/2026 (*"não precisa ser persistente"*). Medido no mesmo dia, 09:47:57: o `conta01` foi fechado
no trecho 3 (indo para o Green Robmaster, waypoint 7/11, no Subway) e reaberto em (465, 219); sem
progresso na memória do processo, o SITUAR escolheu o trecho pelo waypoint mais perto -- 11 u do trecho
do Purple, porque o 3 e o 4 cruzam o Subway -- e pulou o Green Robmaster. A "espera curta em cada ponto"
não salva esse caso: ela só pula sala LIMPA, nunca volta para uma pulada. O FaustoBot (`HhBot.NearestLeg`)
faz igual e tem o mesmo defeito. Agora `ProgressoDaCave` grava `data/hh_progresso/<login>.json` a cada
mudança e o construtor relê; vale só com `em_andamento` e menos de `IDADE_MAXIMA_DO_DISCO` (15 min, TETO
não medido: protege o caso de sair e entrar à mão com o bot fechado, que é instância nova). Sair grava
"sem run"; entrar zera. Arquivo ilegível = começa do zero, como antes. A conferir: reabrir dentro da cave
loga "de volta DENTRO da cave ...; a run continua no trecho do <boss> (N de 4 já feitos)".

**Não monta depois do último boss (07/11/2026).** Observador ao vivo (memória a cada 0,2 s + log): depois
de "Fora de combate confirmado em Purple" o bot montava ("montando antes de sair do Purple", 4 s no conta01
às 10:31:00-04) e o SAIR anda A PÉ (`mapa_hh.SAIDA_A_PE`), e `falar_com_npc` desmonta para falar com o
NPC da saída. Do "fora de combate" do Purple ao "BOSS levou -> SAIR": p50 3,3 s na `conta06` (228 runs),
2,4 s no `conta01` (100). `_montar_ao_sair_do_combate` agora fica dentro do mesmo `if` da cura entre os
bosses (não é o último trecho). Se um dia `SAIDA_A_PE` virar False, o próprio `seguir_rota` monta
(`_exigir_montaria`). A conferir: depois do Purple, "BOSS levou ... -> SAIR" sem "montando antes de sair
do Purple" antes, e nenhum "Saída da HH" falhando.

**(544, 196) entra em `WAYPOINTS_PROBLEMATICOS` (07/11/2026).** Trecho 3 (Green Robmaster), waypoint 10/11.
Log 05-07/11, `conta01`: n=100, p50 3,5 s, p90 4,6 s; em 36 passagens o personagem para em (540, 198), a
4-5 u do ponto com tolerância 3, até "sem progresso indo para (544, 196) ... relançando" (36 vezes) e
"Navegação travada" -- média 4,45 s contra 3,19 s nas normais. Tolerância 8 (`TRICKY_TOLERANCE`) só neste
ponto; o seguinte, (552, 188), fica a 11 u em linha livre. Ganho ~0,4 s/run no conta01. A conferir: sumir
"sem progresso indo para (544, 196)" e a mediana do par 10/11 do trecho 3 ficar ~3,2 s.

**No Purple, depois do boss morto, o mob PARADO de longe é ignorado (07/11/2026, pedido do usuário).**
*"no purple tem alguns mobs que ficam parados e acabam sendo atacados pelo tab rápido (...) apenas ignorar
eles após matar todos os mobs que estão colados no personagem"*. Observador ao vivo (memória a cada 0,2 s,
10:26-10:51, as duas contas): no TAB o mob COLADO estava a 0-9 u (n=55, p50 4,1 u); o PARADO (Elite Axe
Monk Soldier, Elite Monk Ranger, 100%) a 14-33 u, e o bot andava até ele: 11 s num só no `conta01`
(10:30:55, 10:50:13), ~25 s numa fila na `conta06` (10:33:45-10:34:09). `hh/mob_ocioso.py`: com o
Purple MORTO PELO NOME nesta luta, alvo novo a 100% e a mais de 12 u -> F1+TAB (o TAB da morte é cíclico);
se o mais perto também é parado -> só F1, sem bater, e a flag baixa sozinha. Travas: nome de boss nunca;
vida do personagem caiu desde o F1 -> volta a atacar; no máximo 3 F1 por luta. O gancho é genérico no
`bot/alvo_parado.py` (`ocioso`/`soltar`), a regra é só da HH. Interruptor `IGNORAR_OCIOSOS_NO_PURPLE`. A
conferir: "ignoro (F1, n de 3)" no log do Purple, BOSS do Purple mais curto, nenhum "a vida caiu desde o
F1" seguido de luta longa, e o Purple com "a memória confirmou a morte pelo nome" em toda run.

**SAIR segue a pé; fora da cave, na porta, não monta (07/11/2026).** O usuário propôs um IF ("em batalha a
pé, fora de batalha montado") e pediu decisão por dado real. O SAIR são ~25 u, ~3,0 s a pé (2,4 + 0,6 s);
montar custa p50 3,3 s (conta06) / 2,3 s (conta01) e o NPC da saída exige desmontar (0,75 s): montado
seria ~2-3 s MAIS LENTO mesmo fora de batalha. O desperdício estava DEPOIS: saindo na porta, o bot montava
para 1 waypoint de 0,5 s até o vendedor ("montando antes de percorrer 1 waypoint(s)") ou até a porta ("ir
até a porta da HH"), e logo depois de entrar desmontava para curar/buffar. Agora `_saiu` desliga
`nav._exigir_montaria` (a pé na porta) e `_entrou` religa; o SITUAR (relogin, RECUPERAR) também religa,
para a viagem longa pela Fay continuar montada. A regra do usuário (*"a montaria você irá sempre que
precisar"*) segue: na porta ela não é precisa. A conferir: entre "SAIR levou" e "PREPARAR_DENTRO levou",
nenhum "montando antes de percorrer"/"ir até a porta"; "Vou a pé" uma vez; trecho 1 ainda "Montaria
confirmada".

**Ociosos do Purple: limite 3 -> 10 e o dano não desliga mais a regra (07/11/2026, ao vivo).** Sonda
`observar` (memória a cada 0,2 s) na `conta06`, 15:30:50-15:31:28: ignorou 3 vezes, mas a "mira em
mim" (5 s) gasta um F1 por volta; esgotado, às 15:31:15 o TAB pegou o Elite Axe Monk Soldier em
(500, 92) a 30 u, ela andou até ele (516,118 -> 508,106) e matou, e depois o Elite Monk Ranger em
(477, 112) a 31 u: ~13 s, luta de 69 s. A vida ficou 48-49% o tempo todo. Agora `SOLTAR_POR_LUTA = 10`, e a
vida caindo só faz atacar ESTE alvo quando o mais perto (já depois do F1+TAB) ainda é parado longe -- o
ranged que bate de longe --, sem travar a regra pelo resto da luta. Os parados ficam sempre nos mesmos
cantos: Soldier em ~(516,128), (504,128), (496,128), (500,92), (516,96); Ranger em ~(476,112).

**REPROVADOS no mesmo dia: alvo parado em 3 s e os ociosos do Purple (07/11/2026, log 15:45-19:58).**
Usuário: *"usando muito o F1 (...) a ideia do F1 é apenas resetar o target"*. Medido (n≈27 lutas por boss
depois x ~80-150 antes): F1 por luta no Purple 2,3 -> 5,5 (conta06) e 2,5 -> 3,4 (conta01); na Dupla do
conta01 2,6 -> 4,8, com "alvo parado sem perder vida" 0,91 -> 1,79 por luta e a luta 28,3 -> 31,0 s (boss
que demora a engajar era largado). Purple da Zezo 67,5 -> 66,5 s (nada); do conta01 31,6 -> 27,4 s, mas às
17:05:27 a regra ignorou o Soldier do canto com um Monk Ranger VIVO batendo de longe (~11 s parado): "mais
perto" não separa quem luta de quem está parado. `LIMITE_DO_MOB_NA_HH` voltou a 5 s e
`IGNORAR_OCIOSOS_NO_PURPLE = False`. O caminho certo é saber QUEM ESTÁ ATACANDO o personagem pela lista de
entidades (FaustoBot `EntityListReader`), a medir com as contas no ar. A confirmação de 2,5 s da saída de
batalha fica: a flag religou até 2,55 s depois de baixar (p99 2,49 s, 614 casos na Zezo).

**"O mob me ataca" pela memória: `+0x80C` é prova de engajado, mas só pega metade (07/11/2026, sonda
`entidades`).** Lista de entidades do gerenciador (leitor do FaustoBot: `[client+0xD44BEC]+0x160`, nó
+0/+8/+0xC; conferida no nosso cliente: 17 entidades contra 12 do `entidades_vivas`, vtable jogador
0xE8C0D4 / NPC 0xE9FE44, bit0 de +0xC = eu, +0xFAC = dono do pet). Nenhum mob guarda o MEU ID; vários guardam
PONTEIRO para o meu objeto. conta06, 2 runs (22:17-22:32, 2925 leituras): mobs PARADOS (100%, sempre a
mais de 12 u) com `+0x80C` = eu ou pet: **0 de 27**; mobs que LUTARAM: 40 de 80 (`+0x808` 35/80 mas 1 parado;
`+0x1914` 19/80 e 7 parados -- descartados). Leitura: `+0x80C` apontando para mim/pet = engajado, sem falso
positivo; ausente NÃO prova parado (metade dos que lutam não mostra). Por isso a regra dos ociosos do Purple
segue desligada: falta achar onde a outra metade guarda o alvo (outro campo, ou o alvo é o pet por outra
referência). Ferramenta: `live-game-test` `entidades <conta>` (grava `v808`/`v80c`/`v1914`).

## 12/11/2026 — mais tentativas na disputa da porta e diagnóstico sem repetição

No teste de `conta02`, o log registrou 1.170 tentativas em 260 s (~4,5 por
segundo; cálculo do usuário: ~4,52/s). Em cada uma, o mesmo diagnóstico repetia
`npc_id=1053724`, `use_fausto=True` e `pos=(-342, -288)`. O código fazia
`Interact` e enviava `RequestIntoEctype:cave?id=3`; o `result=1` confirma o envio
local ao ClientGate, não a entrada no servidor. O usuário viu no chat do jogo
"Scenario just reached maximum amount limit. Please try later again", mensagem
de que a instância estava no limite. A posição permaneceu no ponto de entrada,
sem registro de falha mecânica. Isso é consistente com a disputa por vaga; mais
tentativas aumentam as oportunidades, mas não liberam uma vaga ocupada.

Reduzimos `TETO_DA_ENTRADA` de 0,12 s para 0,06 s, mantendo o passo de leitura
em 0,04 s e a releitura da posição no começo de cada volta. Com a média medida,
retirar 0,06 s do ciclo projeta aproximadamente 6,2 tentativas/s; o valor real
precisa ser conferido no próximo log. O diagnóstico passa a registrar apenas a
primeira tentativa e as mudanças em NPC, modo ou posição; o marcador de progresso
a cada 15 tentativas continua mostrando o andamento da espera. Esta janela é
específica da HH; a BC mantém 0,25 s, conforme a medição de orçamento da seção
32.

No log de `conta02` em 12/11, a entrada foi confirmada na tentativa 9.143,
após 1.347 s de disputa (22min27s), uma média de ~6,79 tentativas/s. O usuário
confirmou que essa foi a segunda entrada. A conta já enfrentava o Green Robe
Master às 15:40:53, cerca de 4min24s após entrar. A cadência ajustada está
funcionando; o tempo esperando vaga continua sendo o limitador observado. Este
trecho não basta para medir runs concluídas por hora nem confirmar a meta de
8–10/h, que permanece pendente de uma hora completa de observação.

## 12/11/2026 — cadência da disputa: 20 ms entre tentativas, teto de 0,04 s

Valores postos pelo usuário em 12/11/2026, à noite, com a entrada já por
ClientGate: `ENTRE_TENTATIVAS_DE_ENTRAR` 0,025 → 0,02 s, `TETO_DA_ENTRADA`
0,06 → 0,04 s e `PASSO_DA_ESPERA_DA_ENTRADA` 0,04 → 0,02 s.

O que está medido e o que não está:

- **Os 20 ms são a cadência do `CaveEnter` do FaustoBot/Raaski**, não um
  intervalo exigido pelo servidor. Não existe "cooldown silencioso" medido: no
  log do dia, os 66.993 `send_command` de entrada voltaram `result=1`, e o
  servidor responde "Scenario just reached maximum amount limit" a cada pedido.
- **Com 0,06 s de teto**, 5 das 9 entradas por memória do dia foram percebidas
  só no ramo "Já estou dentro da HH" da volta seguinte. Sem prejuízo: a posição
  é relida antes de qualquer envio.
- **O 0,04 s e o passo de 0,02 s ainda não rodaram** (o arquivo foi alterado
  depois do último reinício do bot). O ganho esperado é pequeno, porque a volta
  é dominada pelo `Interact` + `RequestIntoEctype` (~6,3 a 6,9 tentativas/s com
  0,025/0,06). Conferir tentativas/s pelo marcador `Ainda do lado de fora`.
- **O teto físico é outro.** Laço enxuto da sonda (`entrar --intervalo 0`, só
  `RequestIntoEctype` depois de um `Interact`): 10.885 envios em 180 s, 60,5/s,
  0 erro, p50 11,6 ms. É um pedido por quadro do cliente (~62 quadros/s);
  encurtar o intervalo de quadro para 4 ms (`--fps-ms 4`) não mudou nada
  (60,5/s, 62,4 quadros/s). Nenhuma das duas rodadas entrou em 180 s com a
  instância cheia: mais pedidos aumentam a chance de pegar a vaga que abre, não
  abrem vaga.

## 13/11/2026 — o experimento A/B da entrada saiu; só memória

Em 12/11/2026 o usuário rodou um experimento que alternava a entrada por
memória (ClientGate) com o clique legado no NPC, em blocos de tempo de
**tentativa ativa na porta** (`INTERVALO_DO_EXPERIMENTO_DE_ENTRADA`; o relógio
parava dentro da cave), sem fallback entre os métodos dentro do bloco. O que o
log da `conta02` registrou, com blocos de 600 s, das 16:05 às 16:37:

| bloco | método | tentativas em 600 s | por segundo |
|---|---|---|---|
| 1 | memória | 4.154 | 6,9 |
| 2 | clique no NPC | 2.263 | 3,8 |
| 3 | memória | 3.764 | 6,3 |
| 4 | clique no NPC | entrou às 16:37:24 | — |

A memória tenta quase o dobro de vezes por segundo. A única entrada do período
caiu num bloco de clique, e isso não decide nada: a vaga depende de outro
jogador sair, e um bloco sem vaga não mede método nenhum.

Depois das 16:49 o intervalo foi posto num número gigante só para o bloco
nunca virar, e a conta ficou sempre em memória. Em 13/11/2026 o usuário pediu
a remoção: *"quero só as tentativas pelo novo modo, sem ficar alternando a
cada X tempo"*. Saíram a constante, o relógio de tempo ativo, a seleção por
bloco e os parâmetros `metodo`/`permitir_legado_apos_falha` de
`tentar_entrar_na_hh`. O clique legado continua existindo só como **reserva**
de quando a memória não consegue enviar (NPC fora da lista de entidades,
ClientGate indisponível, `Interact` ou envio falhando), com um aviso por
motivo em vez de um por tentativa.

## 13/11/2026 - reposição de poção: a conta nunca zerava (o dinheiro da memória não baixa)

Medido no log de dev da conta02 (12-13/11): ~30 compras seguidas com "não
confirmou (janela fechou=True, dinheiro 434109 -> 434109)" e NENHUMA "comprei".
A compra acontecia no jogo (relato do usuário: comprava vários de uma vez), mas o
dinheiro lido da memória não baixava depois do Buy. Causa (usuário, 13/11): em
NPC o jogo gasta o dinheiro Bound primeiro, e `OFF_GOLD` lê o unbound. A conta nunca era descontada
e crescia a cada venda: 1 -> 2 -> ... -> 9 lotes; `data/config.json` guardava 49.

Decisão do usuário: a cada 5 usadas compra 1 lote; comprou o que precisava,
ZERA, para reabrir o bot sem recomprar a mais. Agora quem confirma é a janela
Buy fechar; a conferência pelo dinheiro virou interruptor desligado
(`hh/vendedor.CONFIRMAR_A_COMPRA_PELO_DINHEIRO = False`). Carrinho parcial (nem
todos os lotes entraram) desconta só o que entrou.

**15/11/2026: o resto fica.** Zerar a conta ao comprar "tudo" perdia o resto
abaixo de 5: a conta02 usa ~6 por run (dentro e fora da cave) e comprava 5,
então perdia ~1 por run e caiu de ~90 para 35 poções (usuário). "Comprou o que
precisava" só é verdade com a conta em múltiplo de 5. Agora desconta-se o que
a janela Buy confirmou e o resto passa para a próxima; o "não recomprar a
mais" segue garantido pela confirmação da compra.

## 13/11/2026 — disputa da porta: um Interact, cadência única das caves, e a diferença entre contas

**O que mudou.** A disputa da porta passou a falar com o NPC UMA vez e depois
mandar só o `RequestIntoEctype` (antes refazia o `Interact` e relia a lista de
entidades a cada tentativa). O gesto e os números saíram das três rotinas e
moram em `bot/pedido_de_entrada.py`: BC, HH e PCP leem de lá (pedido do usuário:
"se aumentar em 1, aumenta em todas"). A linha de progresso da disputa passou a
ser por tempo também na BC (10 s, valor do usuário).

**Medido (HH, instância cheia):**

| laço | pedidos/s |
|---|---|
| Interact + pedido a cada tentativa (até 13/11 17:15) | 7,7 |
| um Interact, depois só o pedido | 20,7 a 25 |
| teto físico (sonda `entrar`, sem intervalo entre pedidos) | 60,5 |

O teto é um pedido por quadro do cliente (~62 quadros/s). Baixar o passo da
espera da chamada do ClientGate de 10 para 2 ou 1 ms não muda nada: 16 ms por
chamada nos três (sonda `gate --passo`), porque o stub roda uma vez por quadro.

**Triplicar a cadência não encurtou a disputa da conta02.** Antes (7,7/s, 20
entradas no dia): p50 414 s. Depois (21 a 25/s, 12 entradas): p50 305 s, máximo
1.393 s. Coerente com a regra do jogo já registrada (não é sorteio por pedido).

**ACHADO SEM CAUSA: a conta decide mais que a cadência.** Mesma cave, mesmo
código, mesma cadência, mesma porta, mesmo horário (13/11, 18:52 a 21:29, logs
desta pasta e da `BlazesBot-VersaoTesteOnline`):

| conta | entradas | p50 da disputa | máximo |
|---|---|---|---|
| conta01 | 21 | 32 s | 173 s |
| conta02 | 12 | 305 s | 1.393 s |

Entre 20:40 e 21:03 a conta01 entrou 5 vezes (33, 15, 30, 13 e 9 s) enquanto a
conta02 pedia sem parar, a 21 pedidos/s, e só entrou depois de 1.393 s.

O que foi conferido e NÃO explica: o fluxo no log é idêntico (time formado com
o reseter, mesmo comando, mesmo `npc_id`, mesma coordenada); as duas fazem os
quatro bosses; uma cota fixa por hora não fecha (a conta01 fez 11 entradas em
60 min). O que difere e ainda não foi testado: o reseter (conta01 usa Igni001,
conta02 usa Igni002 ou Igni003), o personagem (nível, classe) e a duração da
run (conta01 ~4,5 min, conta02 ~7 min).

**Próxima medição que separa as hipóteses:** trocar os reseters entre as duas
contas por algumas horas e repetir a tabela com a sonda `disputas`. Se a demora
acompanhar o reseter, a causa está no time; se ficar com a conta02, está no
personagem ou na conta.

## 14/11/2026 — disputa da porta no teto do jogo: onde estava o tempo da volta

Vale para as três caves (`bot/pedido_de_entrada.py`). Cada passo foi medido pela
linha `entrada/MEDIÇÃO` que o próprio pedido escreve a cada 10 s (pedidos/s, e
a volta dividida em "pedido" e "resto do laço").

| passo | BC (conta01) | HH (conta02) |
|---|---|---|
| até 13/11: Interact + pedido a cada tentativa | ~7/s | 7,7/s |
| um Interact, depois só o pedido (13/11) | ~18/s | 20,7 a 25/s |
| pausa entre pedidos 0,02 -> 0 | 22/s (volta 45 ms = pedido 22 + resto 23) | — |
| volta enxuta na BC (só o pedido enquanto a posição não muda) | 32,5/s (pedido 19,5 + resto 11) | — |
| sem o `ctx.tick(0)` do fim da volta | 34/s (pedido 29 + resto 0,1) | — |
| espera fina de 1 ms dentro da chamada ao jogo | 35/s (pedido 28) | 62/s (pedido 15,2 + resto 0,9) |

O que cada linha ensinou:

- **`ctx.tick(0)` dorme 10 ms.** O `jitter` tem piso de 0,01 s. Qualquer laço
  que chama `tick(0)` "só para conferir a parada" paga 10 ms por volta. Na
  disputa, com o pedido pela memória, `PedidoDeEntrada.pausar` confere pausa e
  watchdog sem dormir.
- **`espera.ate` não pergunta mais rápido que 10 ms** (mesmo piso). Para o que
  responde em um quadro (16 ms), a chamada ao jogo ganhou uma espera fina de
  1 ms no começo (`client_gate.TETO_DA_ESPERA_FINA`).
- **A "prova da porta" parava o laço ~10 s aos 41 s de toda disputa.** Era na
  900ª tentativa, calibrada para "~5 min" quando a tentativa levava 0,33 s. Com
  22 tentativas/s chegava aos 41 s. Agora é por tempo (300 s). Medido: uma
  janela de 10 s a 3,1 pedidos/s no meio de janelas a 22/s.
- **A volta completa da BC custa 23 ms além do pedido** (situação, tecla presa,
  coordenada, janela de reconhecimento). Enquanto a posição é a mesma da última
  volta completa, nada disso muda: a volta enxuta manda só o pedido.

**O teto é um pedido por quadro do cliente (62 quadros/s).** A HH chegou nele.

**EM ABERTO: a BC leva 2 quadros por pedido (28 ms), a HH leva 1 (15 ms)**, com
o mesmo código e os dois clientes a 61-63 quadros/s (sonda `gate`, 09:24). Não
é disputa entre threads: a conta01 mediu 28 ms sozinha na porta. Ainda não sei
se é do jogo (o pedido da BC em Ghost Din Woods) ou do nosso lado.

**O que ainda NÃO está medido: se pedir mais vezes faz entrar antes.** A régua é
a sonda `disputas`. Antes (13/11 à noite, ~18-25/s): BC p50 143 s (12
entradas); HH conta01 p50 32 s (21); HH conta02 p50 305 s (12). Conferir
depois de alguns dias a 35/s e 62/s, junto com o Histórico de Quedas (pedido
demais pode derrubar a conexão; em 180 s a 60,5/s a sonda não viu erro).

**A diferença entre contas na HH continua sem causa.** Trocar os reseters não
mudou nada (conta01 com Igni002: 37, 108, 50 e 2 s; conta02 com Igni001: 376 s
e mais de 731 s). A mensagem do servidor é a mesma nas duas. A única diferença
vista: xAther é nível 73 e conta11 é nível 89; o usuário diz que não há
diferença no jogo entre as contas.

## 14/11/2026 (tarde) — o cliente fechava sozinho: vazamento de memória por pedido de entrada

**Sintoma (usuário):** os personagens de cave caindo com frequência, "o jogo
tem fechado sozinho", sem print de queda. Aconteceu com a conta02 e a conta01.

**O que os registros dizem.**
- Histórico de Quedas, 14/11: três "janela do cliente desapareceu" (conta02
  02:58 e 09:39, conta01 12:46), só em contas de cave. Em duas o cliente travou
  uns 3 s antes ("Navegação travada", sem progresso) e sumiu.
- Registro de eventos do Windows (Application Error), 12 dias: só DUAS falhas
  do `client.exe`, as duas em 14/11:
  - 09:39:47, `client.exe+0x68A922`, 0xC0000005. Desmontado: é uma rotina de
    alocação; o `malloc` devolveu nulo, o código registrou o erro e escreveu no
    ponteiro nulo. Falta de memória.
  - 12:46:47, exceção C++ não tratada (0xE06D7363) pela KERNELBASE: o
    `bad_alloc` de sempre. Falta de memória.

**A causa, medida.** Na disputa da porta a 62 pedidos/s, a memória privada do
cliente da conta01 subiu 0,89 e 0,92 MB em duas janelas de 10 s; no mesmo
intervalo um cliente de APP parado variou +0,48 e -0,19 MB. São ~1,5 KB por
pedido, ~325 MB por hora de disputa. O cliente é de 32 bits e parte de ~760 MB:
algumas horas de disputa acumulada bastam. A conta02, que disputa muito mais,
estava em 892 MB com 2,5 h de vida, contra ~760 MB dos clientes com 13 h.

**Não é o ClientGate em si:** 2.000 chamadas seguidas pelo gate (um getter) não
mudam a memória do cliente (sonda `gate`, 13/11). O que vaza é o PEDIDO DE
ENTRADA recusado (`RequestIntoEctype` com a instância cheia): o servidor
responde "Scenario just reached maximum amount limit" a cada um.

**O que foi feito.** `ENTRE_PEDIDOS` voltou a 0,12 s (~7 pedidos/s, a cadência
de até 13/11, com a qual não há falha de memória registrada). A linha
`entrada/MEDIÇÃO` passou a trazer a memória do cliente em MB.

**Em aberto.** Onde o cliente guarda o que vaza (a suspeita é a lista de
mensagens do sistema na tela; a API Lua não mostrou uma função de limpar chat).
Enquanto isso não for resolvido, cadência alta não pode voltar. Também em
aberto: se mais pedidos encurtam a disputa -- nunca foi medido.

**Para conferir a qualquer momento:** `Get-WinEvent` no log Application
(provedor "Application Error", mensagem com `client.exe`) dá módulo, código e
endereço de cada fechamento; a memória de cada cliente sai do `psutil`.

## 14/11/2026 (tarde) — Purple morto: mob a mais de 5 u encerra a luta, e a saída é em batalha

Pedido do usuário: "em HH mobs acima de 5u não ataque (...) no last de HH tem 6
ou 8 mobs que ficam parados sempre no mesmo lugar, e o bot acaba sempre
atacando eles, sendo que já poderia ter saído antes da cave".

**O fato novo que resolve.** `RequestLeaveEctype:cave?id=3` funciona EM BATALHA
(sonda `comando`, conta02, 14/11 14:31: de (385,175), em combate, vida 82%,
para a porta (-342,-288) em menos de 0,4 s). Então não é preciso sair de batalha
para ir embora, e o problema de 07/11 ("a distância não separa quem ataca de
quem está parado", que fez `IGNORAR_OCIOSOS_NO_PURPLE` ser desligado) deixa de
importar: quem ficar batendo fica para trás.

**A regra** (`hh/mob_ocioso.ENCERRAR_COM_O_PURPLE_MORTO`): com o Purple morto
pelo nome nesta luta, o primeiro alvo novo a mais de `DISTANCIA_PARA_ATACAR`
(5 u, número do usuário) encerra a luta como vencida (`UltimoBossFeito`,
tratado em `CombateHH.atacar_ate_sair_de_combate`). A rotina segue como sempre:
confirma a morte pelo nome, cata o loot do boss e sai por comando. Mob colado
(até 5 u) ainda é morto antes. Só vale no Purple: nos outros três pontos a run
continua a pé e precisa sair de batalha para montar.

**Medido (conta01, 14:34:51 a 14:35:00):** Purple, um Soldier e um Ranger
colados mortos em 7 s; o alvo seguinte era um Elite Monk Ranger a 8 u e a luta
encerrou; "fora da cave por RequestLeaveEctype" 1 s depois. Antes, a luta do
Purple só terminava com a flag de combate baixa (68 s e 391 golpes na
conta02 às 18:57 de 13/11).

**15/11/2026: 5 u -> 0, sai na hora.** Às 16:59 a conta02 viu o Purple cair
(16:59:02) e ainda matou 6 colados (Elite Monk Ranger e Elite Axe Monk Soldier)
por 15 s antes de a regra encerrar (16:59:18). Perguntado, o usuário escolheu
"Sair na hora": com o Purple morto pelo nome, QUALQUER alvo novo que não é boss
encerra a luta (`DISTANCIA_PARA_ATACAR = 0`, comparação `>=`); a rotina cata o
loot pela memória (~1,5 s) e sai por comando, em batalha mesmo.
**Medido (conta02, 15/11 18:27):** Purple caiu às 18:27:03.46; 0,14 s depois
"Elite Axe Monk Soldier a 1 u: não ataco, cato o loot e saio"; loot pela
memória 1,4 s (2 itens); fora da cave às 18:27:05.59 — 2,1 s da morte à porta.
A fase BOSS do Purple levou 15 s (eram 30,8 s às 16:59). Fora da cave, uma
linha só de "não luto aqui" e a conta seguiu andando (`60acfd5`).

## 15/11/2026 — alcance de ataque nos pontos de boss: 2 u (6 u no Green Robmaster)

Pedido do usuário: "em vez de 5u para distância de não atacar, pode baixar
para 2u, com exceção do 3º boss que pode ser 6u"; e "testa certinho se 2u vai
ser bom, se ver que não for bom, pode ser 3u". `hh/mob_ocioso.NAO_ATACAR_LONGE`:
nas lutas dos 4 pontos (o motivo é o rótulo, ou "o pacote do <rótulo>"), mob
comum mais longe que `ALCANCE_DE_ATAQUE` (2 u; `ALCANCE_NO_BOSS` 6 u no
Green Robmaster) leva só F1 e não apanha golpe. Boss nunca é ignorado. A trava
de 07/11 continua: se a vida caiu desde o último F1, quem está longe é ranged
batendo e é atacado; no máximo `SOLTAR_POR_LUTA` F1 por luta.
Régua para decidir 2 u x 3 u: duração da luta por ponto, F1 de "não ataco" por
luta, "ranged batendo" e vida mínima, antes e depois, no log.

**REPROVADO e desligado (`NAO_ATACAR_LONGE = False`), 15/11 22:03-23:03,
conta02** (`gate/lutas_hh.py`), mediana da luta antes -> com 2 u: Fa-Yuan
32 -> 73 s, Dupla 33 -> 52 s, Green Robmaster 39 -> 89,5 s (6 u). 159 F1 de
"não ataco" e 29 "ranged batendo" em 1 h. Distância dos ignorados: 3-20 u (com
2 u: 6 a 3 u, 41 de 4 a 20 u; com 6 u: 7 a 15 u). 3 u não muda o quadro: o
custo é o F1 seguido de espera, e mob que bate de longe segura a flag. A mesma
conclusão de 07/11: a distância não separa quem ataca de quem está parado;
falta ler QUEM ESTÁ ATACANDO o personagem.

**Não conferido ainda:** a mesma sequência numa conta com o catador ligado (o
loot do boss sendo pego com mob batendo) e na conta02, que é a conta fraca.

## 16/11/2026 — mana: a conta marcada senta até encher na entrada e até o mínimo entre bosses

Pedido do usuário: personagem fraco com pet ruim (a xAther) fica sem mana; "só
começa a cave com 100% de mana (...) para ir para outro boss tem que ter pelo
menos 40%", e depois "pode ser uma flag do usuário". Vira `potions.cuidar_da_mana`
(caixa na aba Personagem) e `potions.mana_entre_bosses_pct` (padrão 40).

**Medido antes** (amostra de 15 min, memória a cada 1 s, `gate/amostrar_mana.py`):
conta02 (8.359 de mana, 9.403 de vida) chegou a 2%, com lutas de 54% -> 3% e
47% -> 2%; gasto por luta de 18 a 51 pontos (mediana ~36). conta01 (37.570 de
mana) chegou a 15% (100% -> 23% no boss da BC). Regeneração fora de batalha
~1,9%/s nas duas: 0 -> 100% em ~52 s (daí o teto de 75 s sentado).

**Recomendação medida**: com 40% entre bosses, a luta pesada da conta02 (51
pontos) ainda zera; 60% deixaria ~9% no pior caso visto, ao custo de ~16 s de
sentar a cada boss em que a mana cai de 30% para 60%.

**Onde**: largada na transição ENTRAR -> PREPARAR_DENTRO do laço comum
(`bot/rotina_de_cave.py`), só BC e HH; entre bosses no `CuraEntreBosses.curar`
(depois da vida). PCP e Hollow ficam de fora: em grupo, sentar atrasa o time.

**Medido ao vivo (16/11/2026 18:26-18:57, conta02, `cuidar_da_mana` ligado, 40%)**:
30 min de memória a cada 1 s (1.799 amostras). Mana mínima **11%** (antes: 2%),
média 70%. A largada sentou 85% -> 100% em 15,1 s e 99% -> 100% em 1,7 s; entre
bosses sentou 34% -> 40% em 5,6 s e 24% -> 42% em 17,3 s. Regeneração sentado
1,94 %/s, em pé 1,87 %/s (a diferença é pequena). Maior gasto por luta: 51
pontos (91% -> 40%), e o 55% -> 11% começou ACIMA de 40%: uma luta pesada
começando em 40% ainda pode zerar. Ficou em 40% (o usuário escolhe; 60% custa
~10 s a mais de sentar por boss quando a mana cai).

## A montaria depois do Fa-Yuan era engolida pelo loot (21/11/2026)

**Medido no log (19-21/11, conta02):** montar depois do boss leva 1,4 s
(mediana) no Dupla e no Green Robmaster, e **4,7 s no Fa-Yuan**, onde 249 de
349 montarias passaram de 3 s. O vídeo da sonda `observar` (14:25:37) mostra a
janela "Searching" do corpo ainda na tela no instante do toque: o toque não
pega e o segundo só sai `INTERVALO_REMONTAR` (3 s) depois. A posição não muda
(não é o loot andando). Pelo intervalo loot -> toque: abaixo de 0,6 s, 268 de
543 engolidos; de 0,8 s em diante, 0 de 36. O Fa-Yuan é o único que monta logo
depois do loot (no Dupla o loot de dois corpos dá o intervalo; no Green a cura
e a mana vêm no meio). `loot_window_open` NÃO acusa a janela (False em 14 min a
0,25 s).

**REPROVADO ao vivo no mesmo dia.** O respiro de 0,8 s depois do loot
(`MONTARIA_DEPOIS_DO_LOOT`, commit c712e99) foi para o ar às 15:07: com o toque
1,0 s depois do loot, 2 de 3 montarias do Fa-Yuan ainda levaram 4,7-4,8 s. O
vídeo mostra "Skills are not ready" logo depois do toque: o jogo RECUSA a
montaria como skill em recarga, a janela do loot era coincidência. Também NÃO é
recarga contada da desmontagem (35,3 s depois falhou, 33,5 s depois montou) nem
da montaria anterior (82-89 s, as duas coisas). Causa em aberto. Revertido.

O que se sabe para a próxima tentativa: toque aceito monta em 1,2-1,8 s (1.191
de ~1.210 no log 19-21/11); o engolido só remonta em 4,4-5,0 s porque o segundo
toque espera `INTERVALO_REMONTAR` (3 s). Repetir o toque aos ~2,0 s sem montaria
cortaria ~1 s de cada engolido (~0,7 s por run), com o risco de cancelar os ~1%
de toques aceitos que montam entre 2 e 3 s. `INTERVALO_REMONTAR` é global: não
mexer sem medir.

**Mana: sentar não acelera (21/11/2026, sonda `observar` a 0,5 s, 4 runs).**
Fora de batalha: sentado 0,98 %/s, montado 0,98 %/s, de pé 0,89 %/s; a vida
sentada 0,59 %/s contra 0,07 %/s (a regra do jogo vale para a VIDA). Combina com
16/11 (1,94 sentado x 1,87 de pé). No trecho Green -> Purple a mana sobe +9 a +17
montada antes de o combate engatar (9-17 s), e a luta do Purple gasta 15-20
pontos (54 -> 35 no pior). Sentar até 40% depois do Green custa a mediana de
33 s por run.

**Decisão do usuário (21/11/2026): o mínimo vale na CHEGADA.** Depois de cada
boss a conta senta até `mana_entre_bosses_pct` menos o ganho MÍNIMO medido no
trajeto seguinte até o combate (`cura_entre_bosses.MANA_GANHA_NO_TRAJETO`:
Fa-Yuan +6, Dupla +6, Green Robmaster +9; 3 amostras, n=9-10 por trecho). Com
40%: senta até 31% depois do Green e chega ao Purple com 40% ou mais; o Purple
gasta 15-23 pontos (pior visto: 56 -> 33). Ganho esperado ~9 s por run.
Ressalva: o ganho é em % e foi medido na conta02 (~0,95 %/s). Conta marcada
com regeneração mais lenta chegaria abaixo do mínimo; hoje só ela está marcada.

## A flag "último boss feito" vazava para a run seguinte (21/11/2026)

**Log (conta01, 15:55:42):** na 2ª run depois de reabrir, no Fa-Yuan, o 1º boss:
"HH: em batalha com o último boss já morto (o pacote do Fa-Yuan): não luto; a
saída é por comando", seguido de "Não conseguiu montar em 6s" no meio do pacote.
`CombateHH.ultimo_boss_feito` liga ao vencer o Purple e só voltava a False em
batalha do LADO DE FORA (`nao_luto_fora_da_cave`). A conta02 apanha dos mobs da
porta e zerava sem querer; a conta01 saiu, vendeu e voltou à porta sem combate, e
a flag atravessou para a run seguinte.

**Correção:** `CombateHH.comecar_luta_de_ponto()` zera a flag (e esquece as
mortes, o que a rotina já fazia) no começo de cada luta de ponto. Depois do
último boss não há luta de ponto, então a proteção do loot do Purple continua.

## Caminhada dentro da cave: medida lisa (21/11/2026)

**Pergunta do usuário:** algum waypoint trava, ou a caminhada não está lisa?
**Medido** no log de dev de 16:00 a 18:22, com tempo e velocidade por waypoint
(conta, trecho, índice). Foram ~21 runs da conta02 e ~26 da conta01, 63
waypoints por run.

- Velocidade constante em todos os waypoints: conta02 ~10 u/s, conta01
  ~11 u/s. Trecho curto (0,5 s) e longo (3 s) têm a mesma velocidade, então
  não há parada a cada waypoint.
- Variação baixa: a maior diferença entre mediana e máximo fica abaixo de
  1 s, fora os casos abaixo.
- Nenhum waypoint lento repetido. Houve 8 paradas de 2 a 4 s com
  `cutucadas=0` (`CONGELAMENTO/MEDIÇÃO`), cada uma num lugar diferente. Às
  18:19:13 e 18:19:15 as DUAS contas pararam juntas, em pontos diferentes: é
  lag do servidor, não geometria.
- Purple wp 14 (508,108) apareceu duas vezes, uma delas nesse mesmo lag; é 2
  em 46 passagens, então não é obstáculo.
- Rollback (conta01, 18:09:57): a posição voltou do wp 15 para o wp 10 e o
  personagem ficou congelado 9,5 s. O destravamento tentou o wp 12 e o wp 8,
  "sem progresso" porque o personagem estava preso no lag. Retomou pelo wp 13
  assim que o lag passou. Custou ~13 s, uma vez em ~47 runs.

**Decisão:** não mexer em waypoint nem em tolerância. Para remedir, rode
`nav_wp.py`, o script de tempo e velocidade por waypoint (observação 58 do
task-observer, promoção pendente).

## Dupla: parada antes e "andou para atacar, solta" (24/11/2026)

Usuário: *"vi acontecer de ir atrás de mobs que já não precisavam mais, era só
esperar que logo ia sair de batalha"* e *"uma parada de 1 segundo 2 waypoints
antes do último, para deixar os mobs chegarem no personagem"*.

MEDIDO (sonda `observar`, memória a cada 0,2 s, conta02, 4 Duplas, 16:56-17:17):
os 22 mobs mortos colados tiveram deslocamento do personagem 0,0 u desde que
entraram na mira; os Elite Lecher longe (17-23 u, 100% de vida, nunca apanharam)
fizeram andar 3,2-4,1 u. Jitter da posição inteira: 1,0 u. Limite: 2,0 u (o
usuário pediu ~4 e deixou calcular). A cauda gasta atrás deles: 4-17 s em 3 das
4 lutas. Linha de base da luta (logs, conta02, n=585): p50 32 s, p90 40 s.

Por que DESLOCAMENTO e não distância do alvo: a régua por distância
(`mob_ocioso.NAO_ATACAR_LONGE`) foi reprovada em 15/11/2026 (largava quem batia
de longe e a luta dobrou). Na Dupla todos são melee: quem precisa vem até nós.

1ª medição com as duas (17:20-18:14, conta02, 9 Duplas): luta p50 30 s, p90 38 s,
média 31,7 s (antes 32/40/32,7). A parada saiu em todas as chegadas pelo
caminho; o 1º alvo já vinha a 6-10 u e os outros colados (1-4 u). A cauda atrás
de Lecher longe sumiu (1 de 9, 2 s, contra 3 de 4 antes) e a regra dos 2 u não
precisou disparar. Ganho ~1 s na luta, que paga o 1 s parado: pouca amostra;
ficam as duas, e a próxima medição (mais horas de log) decide se a parada sai.

24/11/2026, depois da 1ª medição: o usuário trocou o waypoint (410,150) por (408,148) e pediu a parada nele (era em (398,150)). Medição nova a fazer.

24/11/2026: parada desligada (0 s) a pedido do usuário, para comparar a luta da Dupla sem ela.

## Dupla: loot em batalha sem mob colado (25/11/2026)

Pedido do usuário: na Dupla, o que mais demora para sair de batalha (mobs
bugados), catar o loot ainda em batalha quando não houver mob colado.

Medido no log de dev (554 Duplas, 23-25/11/2026): depois de os dois bosses
caírem a luta segue p50 8,1 s, p90 21,5 s, máx 40 s, quase sempre um Elite
Lecher longe segurando a flag. A flag em si não encurta: em batalha o jogo
recusa montar e ignora poção. O ganho é o loot (~1,8 s) sair durante a espera.

Regra (`hh/dupla.py`, `CATAR_EM_BATALHA_NA_DUPLA`): os dois corpos (hp 0) na
tabela de entidades e nenhum inimigo vivo a 12 u -> loot PELA MEMÓRIA dentro
da luta, uma vez; a luta segue até a flag e `routine._catar_o_loot` pula. Só
pela memória: o clique anda até o corpo e chamaria o laço de luta de dentro
dele. Falhou: cata depois, como antes.

Reprovado: decidir pela morte PELO NOME (`MorteDoAlvo`). Ao vivo 02:35:59 o
Callet Head Young morreu fora da mira e a morte nunca chegou.

Provado ao vivo (conta02, 02:57:44-02:57:58): Callet caiu, Zaton caiu, um
Elite Lecher a 1% a 2 u barrou ("vivos colados"), dois segundos depois
"cato o loot em batalha", bolsa 23 -> 27 às 02:57:55,8 e a flag baixou às
02:57:55,9 -- o loot já estava feito quando a luta acabou.

## 28/11/2026 - No ponto de chegada da HH não é o LW

Ao vivo (conta02, 09:30:17): entrou na HH em (55,33); o reinício automático do bot (commit novo)
caiu no ponto seguro logo depois, entre `progresso.entrei_na_cave` (em_andamento=False) e
`a_run_comecou`. Na volta, `entrada.etapa_conferida` viu "dentro, sem run, quest do LW na lista" e
concluiu LW: a "viagem completa" tentou andar até a Fay de dentro da instância, em laço
(ATE_A_PORTA -> RECUPERAR -> SITUAR, "Nenhum clique no mapa produziu movimento"). Agora, a até
`mapa_hh.TOLERANCIA_DA_CHEGADA` de `CHEGADA_NA_HH` é a HH: 397 de 397 entradas chegaram em (55,33)
(log de 26-28/11); o LW nasce perto de (92,46), a 39 u. Fora desse ponto, a regra de 26/11 segue.

30/11/2026, a ida à HH vai direto para a venda (usuário: "em vez de ir para a coordenada da Mutual Quest Woman vai direto para a venda, pois sempre começa pela venda e depois vai para a frente de HH [...] após o TP tem 2 andadas pelo mini mapa, no meio da segunda andada já faz ele começar a ir"). Antes: duas andadas de minimapa (-268,-488) e (-292,-496), depois o caminho do jogo até a Mutual (-358,-288), depois o ajuste exato em (-342,-288), e a venda da largada andava de novo até (-343,-294) para depois voltar à entrada: três viagens no mesmo trecho de ~6 u. Agora (`entrada.IR_DIRETO_PARA_A_VENDA`): a 2ª andada é cortada quando falta `CORTE_DA_ULTIMA_ANDADA` (0,5, NÃO medido) da distância que ela tinha, a 1ª tentativa do caminho do jogo vai ao `PONTO_DA_VENDA` e a ida termina ali; a entrada exata (-342,-288) continua sendo posta por `_vender_e_limpar_na_largada`, depois da venda e do descarte, que a chama sempre. Ficou como estava: o painel de arredores (2ª e 3ª tentativas) ainda busca a Mutual, e a volta para a porta depois de sair da cave. Risco: se a 1ª tentativa falha, o painel abre de onde a andada cortada largou, e não do ponto fixo. A prova é o log da próxima largada da HH: "Na porta da HH, posição" perto de (-343,-294), a venda da largada sem a linha "Procurando a Mutual" e o tempo do ATE_A_PORTA menor.

## O Purple veio sem nome e foi largado no TAB (13/12/2026)

conta02, 17:50: o primeiro alvo no Purple saiu sem nome pela memória
(#307444380, 89%) e levou F1+TAB 0,2 s depois. Três alvos sem nome perderam
vida na luta (89->41, 100->63, 100->48), o que derruba o "nunca toma dano" de
25/10 (28 de 28). Ela matou 11 mobs em 96 s, ficou sem mana e morreu. Nos logs
do dia, 105 de 108 lutas começaram com o Purple pelo nome.

- **Nos quatro pontos de boss**, alvo sem nome segue a janela de 5 s sem perder
  vida e não é solto por distância. Nos outros pontos a regra de 25/10 vale,
  agora só quando nem o jogo nem a memória dão o nome.
- **O nome do alvo vem primeiro do jogo** (`uiUserGetTargetInfo`,
  `core/tab_pelo_jogo.nome_do_alvo`, memória de reserva), em
  `Memory.alvo_atual`: vale para todos os ecossistemas. Comparado ao vivo: 257
  leituras em 11 clientes, iguais. **Medido em produção (13/12,
  18:53, cliente da conta02 com 1,7 GB):** a memória deu `None` três vezes e
  lixo (`L8xxA`) uma, e o jogo deu o nome certo nas quatro. Às 18:18 ele já
  tinha nomeado o próprio Purple.
- HP, nível e posição seguem da memória (não se mediu fonte melhor).
- O WBOT usa a mesma função (`03_alvo.lua`).
- Causa medida (13/12, 19:01): o nome estava acima de 2 GB e o leitor o
  recusava. Ver `combate.md`, "O nome da entidade se lê pela capacidade".

## 13/12/2026 -- o que de fato cresce no cliente: a cópia do texto da recusa

Censo do heap ao vivo (`objetos`, só leitura), conta02 (1.821 MB, HH) e
conta01 (1.530 MB, BC) contra uma conta do APP (773 MB):

- O excedente está em blocos LFH de **88 bytes**: 8,78 milhões na conta02
  (734 MB) e 5,89 milhões na conta01 (492 MB), contra 26 mil no APP.
- Amostra de 1 em cada 8 subsegmentos: 1.400.494 de 1.402.657 blocos
  (conta02) e 788.797 de 790.442 (conta01) são o texto `Scenario just reached
  maximum amount limit. Please try later again.` (67 letras; é o buffer de um
  `std::string`, pedido de 80 bytes).
- **Quase ninguém aponta para eles**: de 4.000 amostrados, 120 aparecem em
  algum dword; nos 8 inspecionados era coincidência (floats, dados soltos),
  nenhum formando um `std::string`. São órfãos: o cliente perdeu o ponteiro.
- **Um por recusa, medido**: conta01, janela de 247 s de disputa contínua, 60.675
  blocos novos para ~57.500 recusas (233/s). O APP de controle variou ±7 mil no
  mesmo intervalo. A 240/s são ~74 MB por hora de disputa; a 30/s, ~9 MB.
- **Teto**: o `client.exe` tem a flag LAA (4.096 MB) e há ponteiros de heap
  acima de 2 GB. As quedas de 14/11 aconteceram perto de 2 GB; essa diferença
  não está explicada.

A reciclagem do chat funciona e não alcança isto: os `SItem` ficaram em
87.050 → 87.028 durante 40 mil recusas. Ela resolveu o maior pedaço do
vazamento de 15/11 (os itens da lista); esta cópia é outro, que sobrou.

Descartado na mesma medição: os objetos com vtable (timers do `ev_base`,
linhas do chat, modelos 3D) somam poucas dezenas de MB.

### A causa e o conserto (mesmo dia)

Desmontagem da imagem do cliente (duas frentes independentes, cada uma com um
revisor tentando derrubar): `s2c_system_chat` (0x7CA060) guarda o texto num
`aide::CValueImp<std::string>` (vtable 0xEB4078, 3 métodos, **sem
destrutor**). A lista de valores o solta com `free` direto (0x77B55A no apagar
um nó, 0x77B5CE no limpar), e o buffer do string fica. Vale para toda mensagem
de sistema com 16 letras ou mais; a recusa só domina a contagem.

Conserto (`core/vazamento_do_chat.py`): os dois `call` passam por 36 bytes na
folga do `.text` (0xE86FD4) que soltam o buffer antes. Medido na conta01 em
disputa (~228/s, 4 min, ~55 mil recusas): **zero cópia nova**.

Limpeza das que já existiam: `free` do jogo (0xAD9971) numa thread criada no
cliente. Medido na conta01: **6.120.342 soltas em 16 s**, cliente de pé, 76 mil
em uso (linhas do chat). A memória privada não cai (1.608 → 1.612 MB): o heap
guarda o espaço e o reaproveita.

A versão final (cópia congelada, abaixo), medida na conta02: lote de 1.000
primeiro, depois **8.862.126 soltas em 74 s**, cliente de pé, privada parada em
1.867 MB. Uma terceira passada achou só 2.270 (provável ponteiro velho em
memória já solta, que depois foi sobrescrito).

Reprovado com medição, para não voltar:

- **Varrer com o jogo rodando.** A varredura leva 35 s; o chat solta linhas
  nesse meio e elas parecem sem dono (a contagem oscilava 7 mil). Soltá-las é
  `free` duplo.
- **Suspender o cliente para copiar a memória** (funcionou, 1,3-2 s, e a revisão
  reprovou): o bot reinicia com `os._exit`; morrendo no meio, o `client.exe`
  ficava congelado e a sentinela o fecharia.
- O que ficou: `PssCaptureSnapshot` (cópia congelada, 0,1 s, o jogo não para),
  duas vezes, e só se solta o que está sem dono nas duas. Enquanto existe, a
  cópia aparece como um `client.exe` de zero threads (`watchdog.client_pids` a
  ignora).
- **Dono = ponteiro para qualquer ponto de dentro.** Número coincidente
  prendia 1,58 milhão de 6,2; pelo início exato são 81 mil.

Freio de segurança: `MB_DO_CLIENTE_QUE_FREIA` = 2.500 MB (virtual passa a
privada em ~450 MB; sobra mais de 1 GB). Só importa se o conserto não entrar
(cliente atualizado) ou aparecer outro vazamento.

### 14/12/2026 — a limpeza parou de rodar a cada abertura do bot

Depois do `ef293f2d`, cada abertura do bot varria de novo os dois clientes
grandes (28912 e 37548): 34 a 49 s cada, com a cópia inteira da memória, para
soltar 2,5 a 4 mil blocos (uns 220 a 350 KB). O conserto já estava neles desde
a primeira abertura, então não havia vazamento novo que valesse a varredura, e
o usuário sentiu o bot lento logo depois de abrir. Agora `cuidar` confere uma
vez se o conserto já estava no cliente (`consertado`) e só varre quem estava
sem ele: o cliente que vazou antes do conserto existir. Um cliente aberto pelo
bot recebe o conserto logo ao nascer e nunca é varrido.

Em aberto: as varreduras de 23:42 acharam 2,5 mil "órfãos" num cliente já
consertado às 21:55. Ou sobra um caminho de vazamento que o conserto não pega,
ou o critério das duas cópias conta como órfão bloco em trânsito. Não medido.

## Limpeza entre bosses: o deletador dentro da cave (14/12/2026)

Pedido do usuário: *"antes de partir para o proximo boss vai deletar os itens,
isso vai servir para quem tem pouco espaço na bag, vai ajudar a nao perder
itens no caminho [...] só o deletador de itens, nao a venda [...] tem que ser
uma flag para quem quiser ativar"*, e *"ele só vai servir para HH pois é o
unico lugar atualmente onde tem varios bosses antes de acabar a cave"*.

O que ficou:

- `hh.limpar_entre_bosses` (padrão `False`) e a caixa "Limpar a bolsa entre os
  bosses" na aba HH, ao lado de "Escolher os itens…".
- `ManutencaoDaHH.limpar_entre_bosses(rotulo)` só repassa para o
  `descartar_o_lixo` que já existia: mesma pasta `deletar_hh/`, mesma lista,
  mesmas travas (seleção vazia não abre a bolsa, sem tecla de inventário avisa,
  ESC nas janelas da frente, nunca derruba a run).
- Chamada em `HHRoutine._lutar_no_ponto`, no ramo que já existia "entre os
  bosses": depois do loot (é o loot que enche a bolsa) e da cura (que só termina
  fora de batalha), antes de montar. Depois do último boss não roda: a
  `MANUTENCAO` apaga ao sair, e a cota `precisa_descartar` não foi tocada.

Medido ao vivo na conta02 (14/12/2026, 00:41–00:51, duas runs): cinco
limpezas, depois de Fa-Yuan, Dupla e Green Robmaster, nenhuma depois do
Purple. Apagou 0 a 2 itens por vez em 0,2 a 0,9 s de verificação, ~1–2 s da
linha `HH: limpeza da bolsa entre bosses, depois do <ponto>` até a de
`HH: N item(ns) de lixo apagado(s)`. Nenhum combate entrou nessa janela, e a
montaria subiu logo depois em todas.

## 14/12/2026 -- por que 240 pedidos/s não viram mais runs

Pergunta do usuário: a porta dispara 230-240 pedidos/s e a conta fez só 150
runs em 23h47m (13/12), quando a run sem fila caberia em 10/h. Pelo
`uid` do `config.json`, os 151 runs em 23,8 h de 13/12 são da conta02
(`557420`); a conta01 (`223366`) fez 133 em 23,2 h. Investigado no
log de dev (12-14/12), em `data/stats_diarias.json` e ao vivo (conta01 na BC e
conta02 na HH disputando ao mesmo tempo). Nenhum código mudou: não apareceu
mudança na entrada com medição que a sustente.

**Onde vai o tempo (conta01, 372 runs, linhas `<ESTADO> levou X s`):** a porta
(`ENTRAR`) é 49,7% do tempo, 237 s por entrada em média; o resto da run soma
~240 s. Sem fila daria ~15 runs/h. Na conta02 (HH) a porta é 35,6%.

**O pedido chega e é respondido, todo ele:**
- 9.232 janelas de 10 s da conta01 e 6.524 da conta02: mediana 229 e 226
  pedidos/s, menos de 0,1% das janelas abaixo de 100/s, 2 congelamentos de 2 s
  fora da carga da entrada. A cadência não cai no caminho.
- Ao vivo, 14:15-14:17, conta01: 26.974 -> 58.647 tentativas em 140 s (226/s),
  e o Zelador reciclou ~13.500 linhas de chat por minuto (~225 recusas/s). 1:1,
  como em 11/12. Sem perda, sem castigo por excesso, sem outro texto (o
  catálogo de textos de 15/11 continua valendo: só "Scenario just reached
  maximum amount limit").

**Pedir mais não rendeu mais runs.** Runs por dia (`stats_diarias.json`,
conta pelo `uid` do `config.json`; de 08/12 10:52 a 11/12 23:38 a porta
pedia ~24/s, com passo de 0,04 s; antes disso alternava 24/s e 15,5/s por hora):

| dia | cadência | conta01 (BC) | conta02 (HH) |
|---|---|---|---|
| 08/12 ter | ~24/s | 176 | 196 |
| 09/12 qua | ~24/s | 190 | 239 |
| 10/12 qui | ~24/s | 144 | 169 |
| 12/12 sáb | 240/s | 220 | 207 |
| 13/12 dom | 240/s | 133 | 151 |

Dez vezes mais pedidos e a média ficou no mesmo lugar (conta01 170 -> 177,
conta02 201 -> 179). O dia de 10 runs/h (conta02, 09/12) foi com a
cadência antiga. É comparação entre dias,
com a lotação mudando junto: não prova que 240/s é inútil, só que não é o que
decide.

**O que decide é a lotação do servidor.** Disputa da conta02 por hora:
mediana 16-36 s entre 13h e 20h, 100-470 s entre 21h e 12h. A configuração de
servidor que vem no cliente (`local/server/euramerican/game_config.lua`) traz
`MaxEctypeNum = 200`, o limite global de instâncias (`docs/REGRAS-DO-JOGO.md`).

**Hipóteses testadas e reprovadas (log, 12-14/12):**
- *Limite de 10 instâncias por conta por hora* (`UserCreateEctypeNum = 10`):
  a conta01 entrou 15 vezes numa janela de 60 min; nada se acumula perto dos
  3.600 s.
- *A instância vive 720 s desde a criação* (`MaxEctypeExistTime = 720`) e a
  vaga da própria conta volta nesse instante: nenhum pico de entrada aos 720 s
  da entrada anterior (risco 715-730 s igual ou menor que o vizinho).
- *O pedido só vale logo depois do `Interact`* (refeito a cada 10 s): a
  entrada cai plana nos 10 s do ciclo.
- *A vaga que a própria conta solta ao sair*: no horário cheio o risco de
  entrar nos primeiros 4 s da disputa é ~1,8%/s contra ~0,4%/s depois (4x), mas
  isso vale ~5% das entradas. O ganho não cresce com a saída mais cedo: na
  conta02, 1º pedido 6-9 s depois da saída deu 11% de entradas rápidas; 9-12 s
  deu 10%. Encurtar a saída (venda, convite) não tem ganho medido.

**Custo da cadência, ao vivo (14/12, conta01 na porta da BC, sonda `entrar
--lua`, 30 s cada):** N=1, 29,5 pedidos/s, 29,0 recusas/s, CPU do cliente p50
53%; N=8, 214 pedidos/s, 209,8 recusas/s, CPU p50 62%. FPS 30 e memória parada
nos dois; latência p50 11 contra 12,7 ms. Os 240/s custam ~9 pontos de CPU e
nada de quadro: não há motivo de custo para baixar.

**O que falta medir:** se 240/s ganha de 30/s na MESMA hora. Só um A/B sorteado
por disputa (não por dia nem por hora) separa a cadência da lotação; com a
cauda longa da disputa são ~250 entradas por braço (~1,5 dia com as duas
contas). O teste por hora de 07/12 (`TESTE_DE_CADENCIA`) saiu sem resultado
escrito.

**O que pode subir as runs/h, por ordem de evidência:** (1) o horário: a mesma
conta rende de 6 a 10 runs/h conforme a lotação; (2) as nossas contas ocupam no máximo
~4 das 200 vagas, e a disputa entre elas não se distingue do acaso (13 das
394 entradas da conta02 caíram até 15 s depois de uma saída da conta01; o
acaso daria ~11); (3) farmar em time na mesma instância
gasta uma vaga para duas runs, se a regra "time entra na instância já aberta"
valer (WBOT, não medido aqui) -- muda o desenho do farm e é decisão do usuário.

## 14/12/2026 (tarde) -- a instância é do time: o que a Bamboo Valley mostrou

Pergunta do usuário: há brecha no limite de instâncias, algo que ajude a entrar
mesmo com centenas de contas disputando? Medido com duas contas sem farm,
Igni003 e Igni004 (nível 10, sem bot), na porta da Bamboo Valley (cave 19,
nível 10, pouco procurada), enquanto a conta01 (BC) e a conta02 (HH)
disputavam as portas delas. Sonda `dupla`, `repasse` e `comando` da
`live-game-test` (commit `1cbfbb64`); as recusas foram contadas pelas linhas
da lista do chat. Nenhum código do bot mudou. As regras saíram para
`docs/REGRAS-DO-JOGO.md` (`d5af35cb`, `a846bc04`, `35e88bcb`, `1760272b`).

| teste | hora | o que se fez | resultado |
|---|---|---|---|
| longe | 14:32-14:36 | Igni004 pede HH e BC de Stone City, a ~700 u da porta | nenhuma resposta: o chat não muda |
| E5 | 14:52 | Igni004 sozinha na porta da cave 19 | 2 recusas "maximum amount limit"; a conta02 era recusada na HH no mesmo minuto |
| d1 | 14:54 | Igni003 e Igni004 em time, as duas pedindo | 5.265 recusas cada; entram aos 31,53 s e 31,58 s e uma vê a outra lá dentro; saem |
| d2a | 14:57 | Igni003 sozinha, ~2,4 min depois de as duas saírem | entra em 0,4 s, sem recusa; a conta01 era recusada sem parar de 14:53 a 14:59 |
| d2c | 14:58 | Igni004 pede com a Igni003 lá dentro | entra em 0,37 s, sem recusa, e vê a Igni003; depois as duas saem |
| d3 | 15:04 | Igni003, ~5,8 min depois de as duas saírem | 36.030 recusas em 150 s, não entra |
| d4a | 15:09 | as duas, mesmo time | entram aos 93,8 s (~14.280 recusas cada); Floating Ghost da chegada com id 580995502 |
| controle | 15:11 | Igni004 sai; a Igni003, lá dentro, sai do time e convida a Igni004 de novo; a Igni004, de fora, pede | entra na hora, sem recusa, na instância da Igni003 |
| repasse | 15:12 | Igni004 sai; a Igni003 manda sair e pedir no mesmo trecho Lua e segue pedindo por 150 s | não sai de (672,29); 3 recusas em 4.543 pedidos; mesmo Floating Ghost 580995502 antes e depois |
| d5 | 15:16 | Igni003 sai (as duas fora, time de pé) e pede ~84 s depois | entra em 0,36 s, sem recusa, mesmo Floating Ghost 580995502; a conta01 e a conta02 seguiam na fila |
| E6 | 15:22 | Igni004 (nível 10) na porta da Snake Cave (nível 15) | o diálogo mostra "Enter Snake Cave" em verde; pedidos às caves 2 e 26 sem resposta nenhuma |
| morte | 15:46 | as duas entram de novo, em time, para matar um mob e medir a volta | entram aos 146 s (26.538 recusas cada); perto da chegada não há inimigo: o TargetNearestEnemy não pega nada e a lista só tem o Floating Ghost (id 442639226). Teste parado: achar mob pede levar Wizard nível 10 cave adentro, sem mapa |

**O que isso diz sobre o limite:**
- O limite (`MaxEctypeNum = 200`) vale para o servidor inteiro. A cave 19, de
  nível 10 e quase vazia, recusa no mesmo minuto que a HH e a BC; trocar de
  cave não foge da fila.
- Uma vaga põe o time inteiro dentro, e quem é do time volta à instância do
  time sem vaga e na hora, enquanto ela existir: com alguém lá dentro, ou vazia
  por pelo menos 2,4 min (fechou antes de 5,8 min, sem nenhum mob morto). O
  usuário diz 1 min com todos fora; a medição deu mais.
- Refazer o time lá dentro não troca a instância: o time novo herda a
  instância de quem está dentro. Sair e pedir no mesmo trecho também não troca.
  A conta não consegue soltar a vaga e pegá-la de volta num passo só.
- Pedido de longe ou abaixo do nível da cave não recebe resposta nenhuma, nem a
  recusa, mesmo com o diálogo aberto e o link verde.
- O bot já usa a regra do time: na BC e na HH a conta fica em time com o
  reseter durante a disputa e sai do time logo depois de entrar
  (`bc/routine.py`, `_do_entrar`; `bot/espera_do_reseter.py`), porque sem
  trocar de time o chefe não renasce. Do item (3) da seção anterior, a
  metade da entrada está medida: o membro entra na instância do colega sem
  vaga. "Uma vaga para duas runs" não: as duas contas dividem os mesmos
  chefes.

**Ideias que saem daqui (nenhuma implementada; todas mudam o desenho do farm e
são decisão do usuário):**
1. *Porteiro.* Uma conta auxiliar disputa a porta enquanto a conta de farm está
   na run e, quando ganha, segura a instância nova (dentro, ou fora por menos de
   2,4 min). A conta de farm termina, entra no time da auxiliar e pede: entra
   sem vaga, como a Igni004 no d2c. A disputa (49,7% do tempo da conta01) passa
   a correr junto da run. Medido: a entrada sem vaga pelo time e a instância
   vazia de pé por 2,4 min. Falta medir quanto uma auxiliar ganha por hora no
   horário cheio. Pede auxiliar com o nível da cave (HH 25, BC 45, tabela do
   WBOT). O candidato natural é o próprio reseter, que já entra no time da
   conta de farm; mas os de hoje (Igni001 da conta02, Igni002 da conta01) são
   Wizard nível 10 e ficam em Stone City.
2. *Mais membros pedindo.* Se o reseter também pedir na porta, qualquer vitória
   dele põe a conta de farm dentro (d1, d2c). Falta medir se a chance cresce
   com o número de membros pedindo. O reseter também precisaria do nível da
   cave.
3. *Voltar à mesma instância depois de 1 min.* Só rende se o "reset" do usuário
   fizer o chefe renascer na instância que continua do time. Aposta fraca: com
   o reseter caído (`reset-de-time.md`, 26/08/2026), a conta solo voltava
   depois de vender e viajar, bem mais de 1 min fora, e achava o chefe morto;
   e aos 84 s o Floating Ghost da chegada era o mesmo objeto. Falta só o caso
   do time de pé com mob morto: matar um mob, sair com o time de pé, esperar
   70-90 s, voltar e comparar os ids (tentado às 15:46, sem mob perto da
   chegada: linha "morte"). Numa conta de farm, o teste pede o reseter no
   time a run inteira: hoje a conta sai do time logo depois de entrar e fica
   solo, que é o caso de 26/08.

**O que falta medir:**
- Se a instância vazia, com mob morto, reseta (chefe vivo de novo, sem vaga) ou
  fecha.
- Por que a conta02 entra mais que a conta01 nas mesmas horas. Com a disputa
  medida do primeiro pedido à entrada, em 11,64 h de disputa simultânea foram
  199 entradas contra 139 (17,1 contra 11,9 por hora, ~3,3 desvios). Sorteio
  igual entre as contas não explica; a causa não foi achada. No log de
  12-14/12 só elas duas pediram entrada na BC e na HH: a diferença não vem
  de colega de time pedindo junto.

## 14/12/2026 (noite) -- teste B: a porteira põe a conta01 dentro, mas sem chefe

Teste autorizado pelo usuário (TAREFAS.md, "Porta da cave: testes A, B e C").
A conta02 (xAther, nível 74, função desligada durante o teste) foi à BC pelo
Guild Token e pela Fay, disputou a porta pela sonda `dupla` e ficou parada na
chegada (423,53). A conta01, na porta em time com a Igni002, saiu do time,
aceitou o convite da conta02 e entrou. A conta02 saiu do time antes da
primeira luta da conta01 (regra dos 60 s), saiu da cave e refez o time com a
Igni004.

**O que deu certo.** A entrada pelo time foi imediata nos dois ciclos: ~1 s
depois do aceite, com o limite cheio recusando todo mundo (log da conta01,
19:20:54: "DENTRO da cave na tentativa 13483"; quase todos os 62 s eram de
antes da troca).

**O que derrubou.** Nos dois ciclos o Blaze Skull Marshal não estava no covil.
Ciclo 1 (19:23:11-33): "NÃO achei o boss pelo TAB", 20 TAB só em Powerful
Cemetery Guard, "Nenhum Blaze Skull Marshal vivo na memória", "Covil sem
boss". Ciclo 2 (19:26:34-56): o mesmo. Controle: a run normal seguinte da
conta01, com a instância aberta por ela mesma, achou o boss (19:33:24, nv50, e a
fase 2 nv51 morta às 19:34:20). A variável que muda é quem abriu a instância.
O ciclo 2 é menos limpo: a conta02 entrou em 7,85 s, 27 s depois de a conta01
sair da instância do ciclo 1, e pode ter voltado a ela.

**Não medido, e por quê.** Se o boss existe para quem abriu a instância: mandar
a conta02 (nível 74) ao covil põe a conta em risco de morte, e o pedido proíbe
isso. Fica a pergunta para o usuário: o chefe da BC pertence a quem abre a
instância?

**Conta sozinha não pega vaga.** Sem time, a conta02 disputou 602 s e 902 s
(137.189 e 212.686 recusas) sem entrar; no mesmo período a conta01, em time,
entrou 6 vezes. Em time com a Igni004 (parada em Stone City, sem pedir), a
conta02 entrou em 72 s. Qualquer porteiro precisa estar em time enquanto
disputa.

**Defeito achado de passagem.** Depois do aceite a leitura de time do bot fica
velha: a conta01 registrou "Leitura de time confirma que não estou em time; não
preciso sair" e ficou no time da conta02. Qualquer porteiro automático tem
de reler o time antes do `sair_do_time` de `bc/routine._do_entrar`. Não
corrigido: o porteiro não foi adotado.

**Teste A fica parado.** Depende da mesma resposta (o chefe renasce numa
instância que continua do time?), e a ideia 3 da seção anterior já tinha a
evidência contra (reseter caído, chefe morto na volta).

**Teste C (A/B de 1 × 8 pedidos por chamada, `1ad0cb82`).** Na análise, cada
entrada vale para o braço do trecho que ACABOU antes dela (linha "entrada/AB:
fim do braço"), não para o sorteio novo: a carga da cave trava o cliente, o
intervalo passa de 1 s e o código sorteia de novo ~1 s antes da linha
"DENTRO". E o braço do log pode dizer 8 quando saiu 1 (Rajada freada, falha
da Lua): filtre pelos pedidos/s das linhas MEDIÇÃO. As janelas do teste B
(14/12 18:47-19:35) ficam de fora.

**As vagas não abrem em hora marcada.** Se o servidor fechasse instâncias numa varredura de
período fixo, as entradas se juntariam numa fase do relógio. Nas 985 entradas
com disputa (conta01 488, conta02 497; linhas "ENTRAR levou" acima de 3 s,
log de dev de 12-14/12), o teste de Rayleigh por período (0,5, 1, 2, 3, 5,
10, 15, 20, 30, 60, 120 e 300 s) não passou de Z=4,6 em 36 testes, o que o
acaso explica. As vagas abrem quando alguém sai, em momento qualquer: não há
instante melhor para concentrar os pedidos.

**Teste manual do usuário (14/12, 21:17-21:31).** A conta02 abriu a instância em time com a
Igni001 e a conta01 entrou pelo time dela. Duas runs: na primeira a conta01 fez a
run em time com a conta02 (que saiu da cave) e o Blaze Skull Marshal estava lá
(morto às 21:23:39, `d110f729`); na segunda, ela saiu da run normal às 21:30:08
e entrou na da conta02 às 21:30:28, com 6 s de disputa. Desfazer o time com a
conta01 dentro, sendo a conta02 a dona do cenário, abre a contagem de 60 s
para fechar (21:19:26 e 21:30:30), mesmo sem mob morto, e o usuário teve de
refazer o time nas duas vezes.

**Conclusão (usuário e medição): a porteira não rende.** Com o time desfeito
cedo, ou vem a contagem de 60 s (dona dentro) ou o boss some (teste B, dona fora
da cave). Com o time de pé a run inteira, a porteira fica presa no time da
conta01 e não pode disputar uma instância nova para a run seguinte: pedir em
time leva à instância que já existe. O que sobra é ter dois times pedindo ao
mesmo tempo só enquanto a conta de farm está FORA (conta01+Igni002 e
conta02+Igni001); se a chance for por time, a espera cairia pela metade, mas
custa uma conta de nível 45+ parada e não foi medido.

**Decisão do usuário (14/12/2026, 21:35): a porteira está descartada.** Para a conta01
entrar run atrás de run, uma porteira presa no time dela até o fim da run pede
uma segunda porteira revezando, cada uma com o seu reset: quatro contas a mais
para ajudar uma conta só. Não se implementa.

## 14/12/2026 (noite) -- teste de FPS na porta (60 x 30 fps, disputas alternadas)

Pedido do usuário: ver se mais FPS na hora de entrar muda as entradas. Desde
22:13 (`dd5ad05c`, `e7a4fa68`), só na disputa da BC e da HH, uma disputa sim e
outra não, o cliente vai a 60 fps (`pedido_de_entrada.FpsDaPorta`,
`ALTERNAR_FPS_NA_PORTA`); parou de pedir por 1 s, volta ao FPS da config (30).

**Conferido ao vivo (conta02, HH):** 22:19:14 braço 60; 22:19:17 "subi
16/16 ms em 3.1 s"; a 60 fps com N=1 saíram 62 pedidos/s (30 a 30 fps);
entrou 22:19:44; 22:19:48 "voltei 33/33 ms". Cliente em 1.972 MB, parado.

**FPS é também cadência:** o ClientGate faz uma chamada por quadro, então 60
fps dobra os pedidos/s (N=8 chega a ~480/s na HH; na BC o quadro da porta
segura ~34 fps). O teste cruza com o A/B de N: análise em quatro células
(fps x N), entrada atribuída ao braço de FPS da disputa (linha
`entrada/FPS: braço`) e ao braço de N como no teste C.

**Defeito na volta, corrigido em 15/12 00:10 (`a160f04a`).** Uma trava de 2 s na
porta disparava a volta; os pedidos recomeçavam durante ela e o cliente ficava
a 60 fps a run inteira. Só a conta01 foi afetada, de 23:27:50 de 14/12 a
00:11:12 de 15/12: **tirar esse intervalo da conta01 da análise do FPS** (o
rótulo "braço 30" ali rodou a 60).

**Segundo intervalo a tirar (15/12):** conta01 de 01:14:15 a 01:16:15, nas
análises de FPS e de N. Testes meus na porta mexeram na disputa: a janela foi
minimizada (o bot passou mais de 30 s sem pedir, o que trocou o braço; a causa
não foi confirmada) e a conta foi pausada por ~20 s.

**Terceiro intervalo (15/12):** conta01 de 02:18:00 a 02:35:00. Experimentos no
quadro do cliente (teto forçado, `Sleep`, lista de entidades) e uma queda do
cliente às 02:25:00 e às 02:30:26.

**Leitura parcial até 02:35 de 15/12** (antes do reinício do servidor):

- FPS 60 x 30: 16,9 contra 19,0 entradas/h de disputa (22 e 20 entradas), razão
  0,89, IC95% 0,49-1,63. Sem efeito visível, mesmo na HH, onde o pedido sobe de
  30 para 62/s (N=1).
- N=8 x N=1: 21,7 contra 15,8 entradas/h (47 e 44), razão 1,37, IC95% 0,91-2,07.
  Ainda não conclui (HH 1,77; BC 0,95).

O servidor voltou às 03:06 quase vazio (entrada em 2 s). Disputa desse período
não entra nas análises.

## 15/12/2026 -- encerramento do teste de FPS na porta

Análise final das disputas válidas até 21:53: a 60 fps foram 96 entradas em
5,52 h de disputa (17,4 por hora); a 30 fps, 101 entradas em 5,09 h (19,8 por
hora). A razão 60/30 foi 0,88 (IC95% 0,66-1,16): os dados não mostram que 60
fps aumente as entradas. Excluindo também os dados da conta01 após ela voltar a
testar às 15:46, a razão foi 0,95 (IC95% 0,70-1,30), com a mesma conclusão.

**Decisão do usuário:** desligar `ALTERNAR_FPS_NA_PORTA` e manter o FPS normal
da configuração. O plano de cruzar FPS e N em quatro células foi encerrado sem
ser executado; a conclusão acima compara apenas os braços de FPS. O experimento
de N é independente e não foi alterado.

## 15/12/2026 -- N=8 fixo na entrada

Na prática, N=1 envia um pedido por quadro (~30 pedidos/s a 30 FPS); N=8 envia
oito pedidos no mesmo quadro (~240/s a 30 FPS, ou ~272-280/s a 34-35 FPS).
O A/B registrou 120 entradas com N=8 e 104 com N=1. Por hora pedindo: 27,7
contra 17,2, razão 1,61 (IC95% 1,24-2,09). O N=8 ficou acima nas duas contas:
conta02, 25,2 contra 17,4; conta01, 31,0 contra 16,9. Antes do reset do
servidor o intervalo ainda incluía 1; depois do reset, a razão foi 1,85
(IC95% 1,30-2,62). As duas fases apontaram para o mesmo lado.

A meta era ~250 entradas por braço, mas o teste foi encerrado antes dessa meta
por decisão do usuário, diante do resultado consistente. A medição é de entradas
por hora de disputa, não de runs por hora. Decisão: remover o sorteio N=1/N=8 e
usar N=8 nas chamadas normais da rajada. As reservas existentes ainda usam N=1:
Lua desligada, cliente freado ou período de 10 s após falha Lua; a chamada que
falha não envia pedido.

## 15/12/2026 -- 60 FPS temporário durante as tentativas

Depois da análise 30/60 sem benefício medido, o usuário decidiu subir
temporariamente o quadro durante tentativas repetidas se `fps_60` estiver ligado
e o horário de 30 FPS estiver ativo. Ao parar de pedir por 1 s, restaura o alvo
da configuração. A regra também vale para a aba “Entrar em cave”; os detalhes da
interação com o horário estão em `docs/decisoes/fps-do-cliente.md`. A decisão não
é uma conclusão de que 60 FPS aumente as entradas.

## 16/12/2026 -- FPS temporário também em segundo plano

Extensão pedida pelo usuário: durante as tentativas de entrada, com `fps_60`
ligado e horário de 30 FPS ativo, elevar para 60 FPS tanto em primeiro como em
segundo plano. Após 1 s sem pedidos, restaurar os alvos da configuração; se ela
não especifica alvo de segundo plano, restaurar o padrão de fábrica. A medição
anterior continua sem demonstrar ganho de entradas por hora.

## 22/12/2026 -- compra "não confirmada" que deu certo, e o Cancel da venda ignorado

**A compra.** Logo depois de vender, o crédito da venda chega no meio da conferência da
compra e o dinheiro sobe em vez de cair: 7 de 38 compras da conta02 em 22/12 saíram
como "NÃO confirmado", e nas 7 a poção estava na bolsa na run seguinte. Com o contador
antigo (`pocoes_manter` 0) isso compra a mais; no Hollow a compra repetia pelos cliques
(pagava duas vezes); na BC a pedra de retorno voltava à lista. Agora vale também a
contagem do item na bolsa: subiu, comprou (`compra_pela_memoria.comprar`).

**O Cancel.** Em 236 de 614 vendas (19 a 22/12, todas as contas) o 1º Cancel foi
ignorado, e a rotina esperava 2 s para repetir. Quando ele pega, a janela some em
0,06 s (p99 0,14 s). Agora repete a cada 0,4 s, até 5 vezes, e só avisa se não fechar.

## 22/12/2026 -- cliente travado não é personagem preso (caos na xAther)

Com a janela do jogo sem responder (Windows, `janelas.janela_responde`), a posição lida
fica velha e a rota concluía "personagem preso". Medido no trecho do Green Robmaster:
12 s de cliente parado viraram 20 s de manobra por waypoints já feitos; 30 s fizeram a
rota desmontar o personagem, estourar o teto de 30 s e refazer o trecho pelo RECUPERAR.
Agora `follow_path` para e espera o jogo voltar (`VigiaDoCongelamento.esperar_o_cliente`),
sem clique nem tecla em fila, e desconta a espera dos prazos. Quem decide que travou de
vez continua sendo a sentinela.

Quedas provocadas no mesmo dia, todas retomadas sem intervenção: no meio da rota ao
Purple (seguiu do trecho certo), no primeiro segundo dentro da cave, e com a janela de
venda aberta (refez a venda e a compra, na porta com o time formado 32 s depois).

## 22/12/2026 -- "não engajou" não é "limpo": a tabela do jogo decide

Queda (ou reinício do bot) no meio da luta: o boss vivo volta para o lugar dele e não
ataca mais. A rotina esperava 5 s, lia o silêncio como "limpo" e seguia. Medido na Dupla
com a sonda `entidades`, logo após religar: Zaton morto a 3 u (com o loot) e Callet Head
Young vivo, 100%, em (397,149), a 24 u do ponto. De 19 a 22/12 foram 6 pulos por silêncio,
3 deles na Dupla e logo depois de queda ou reinício.
Agora `bosses.resolver_o_silencio` lê a tabela antes: boss vivo, volta pela rota até o
waypoint mais perto dele e retorna ao ponto para lutar (uma busca por trecho; em reta há
parede no meio, 10 s sem sair do lugar); só cadáver, cata o loot antes de seguir. Nome
ilegível continua valendo como antes: limpo.
Provado ao vivo às 20:32: queda com um boss morto, busca do Callet Head Young em 3,8 s,
os dois mortos e 4 itens catados.

### As outras falhas provocadas na conta02 (22/12/2026)

| falha | resultado |
|---|---|
| cliente parado 12 s e 30 s andando, já com a espera | nenhuma manobra; seguiu do mesmo waypoint |
| cliente parado 40 s na luta do Fa-Yuan | vida mínima 61%; voltou a bater em 3 s |
| cliente parado 27 s indo para a porta | esperou e entrou |
| queda da conta de reset logo depois de aceitar o convite | a xAther entrou; a Igni001 voltou em 17 s |
| queda das duas contas na disputa da porta | esperou a Igni001 (52 s) e refez o time na hora |

**Curar enquanto espera na porta:** testado e ligado no mesmo dia; ver a seção seguinte.

## 22/12/2026 -- poção na porta, em paralelo com a disputa

Decisão do usuário, que abre exceção à regra de 31/10/2026 ("fora da cave não se cura").
Condição dele: só compensa se o bot continuar tentando entrar enquanto a poção cura.

Teste na conta02, 21:29 a 23:12, 9 idas à porta com poção e 9 sem, em pares sorteados:

| | com | sem |
|---|---|---|
| pedidos de entrada por segundo | 377 | 375 |
| porta, mediana / média | 32 / 47 s | 43 / 60 s |
| preparo dentro, média | 35 s | 36 s |
| total, mediana / média | 69 / 82 s | 74 / 96 s |

**Provado:** beber não reduz os pedidos, e sentado também se entra (8 de 9 entradas com
poção; 1,23 entrada por minuto sentado contra 1,17 em pé).
**Não provado:** o ganho no total. O intervalo de 95% da média foi de -43 a +21 s, e a porta
mais curta do lado com poção é sorte da fila. Em filas de duração parecida o preparo caiu
7 s (20 a 33 s de fila), 9 s (43 a 49 s) e 19 s (mais de 100 s), com 1 a 4 runs por casa.
O que sobra no preparo é a MANA: sem a cura para esconder, ela segura a saída.

**Como conferir depois:** uma linha por run, `HH porta/POÇÃO: total ...`. A comparação é o
total (porta + preparo). Antes da mudança, em 569 runs da conta02 (20 a 22/12): porta com
mediana de 53 s e média de 121 s, preparo com média de 40 s. A porta varia muito (desvio de
179 s): compare o preparo por faixa de duração da porta, e o total só com centenas de runs.
Interruptor: `cura_entre_bosses.POCAO_NA_PORTA`.
