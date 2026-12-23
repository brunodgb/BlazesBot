# MEMÓRIA PRIMEIRO — o princípio, e como ele foi conquistado

> **A REGRA:** tudo que der para responder lendo a memória do jogo é lido da
> memória. Imagem, tecla-e-espera e template matching são **reserva**, para o
> que a memória não responde. Palavras do usuário em 25/08/2026:
>
> > *"eu tinha desistido de usar a memória, mas como agora conseguimos fazer
> > funcionar, ele vai ser muito importante... tudo que conseguirmos fazer
> > direto pela memória do jogo é melhor do que fazer por imagem ou de qualquer
> > outro jeito."*

Este arquivo existe porque a regra é **contra-intuitiva na história deste
projeto**: a memória já tinha sido tentada e abandonada. Quem chegar aqui daqui
a seis meses vai encontrar comentários antigos dizendo que leitura por ponteiro
não presta, e precisa saber por que a conclusão virou.

---

## Por que a memória tinha sido abandonada

Não foi preguiça nem preconceito. Foi medição, e a medição estava certa **para
o que se sabia na época**:

| tentativa | resultado medido | onde |
|---|---|---|
| `jogador+0x808` como alvo | acertava **1,0%** dos ciclos | item 37 |
| `jogador+0x80C` como reserva | é o **PET** | itens 26-28 |
| "slots estáticos de seleção" | eram o array de entidades, não seleção | itens 26-28 |
| cadeias de UI do GhostBot (`ADDR_UI_ROOT`, `CHAIN_TARGET_*`) | não chegam ao alvo | 21/08 |
| `0x0115CB80` | muda quando o alvo muda — *"não se sabe o que o valor É"* | itens 26-38 |

O veredito registrado era: **"o HP da memória está certo; falta a
IDENTIDADE"** — por entidade o alvo real acompanhava a barra em até 87,5% dos
ciclos, mas não havia como saber QUAL entidade era o alvo. Sem identidade, o
HP certo não serve para nada, e a tela virou a fonte por eliminação.

## O que mudou

Uma linha de código de 2019, num bot que ninguém tinha lido inteiro.

O `search_id()` do GhostBot (`lib/talisman_online_python/pointers.py`), escrito
para a versão **6139**:

```python
targetid = read_int(0x115CB20)            # o id do alvo
base     = 0x0107C6B0                     # o array de entidades
while base <= 0x0EFFFFFF:
    a = read_int(base)                    # ponteiro para a entidade
    if read_int(a + 0x8) == targetid:     # <<< A CHAVE
        pointer = a; break
    base += 0x4
x = read_float(pointer + 0x810) / 20
y = read_float(pointer + 0x814) / 20
```

**`0x0115CB80` guarda o ID da entidade selecionada, e a entidade carrega esse
mesmo id em `+0x8`.** O valor nunca foi um enigma: é uma **chave estrangeira**.
O projeto tinha as duas tabelas — o id e o array — e não tinha o `JOIN`.

Três coincidências que não são coincidência:

1. `self.base = 0x0107C6B0` é **idêntico** ao `ADDR_ENTITY_SCAN_BASE` daqui;
2. `+0x810`/`+0x814` divididos por **20** são os `OFF_X`/`OFF_Y` e a mesma
   escala do `Memory.position()`;
3. `0x115CB20 + 0x60 = 0x115CB80`, o rebase medido do banco de estáticos
   (o mesmo `+0x60` que a virada 6139 → 6400 exigiu dos outros).

## A confirmação, numa luta inteira

`18-CASAR-ALVO`, 25/08/2026, PID 3172. A cada 2 s, na MESMA captura: o id, a
entidade cujo `+0x8` bate, o HP dela, e o da barra da tela.

> **A ferramenta já não existe** — foi removida junto com o resto do aparato de
> descoberta (ver "O que foi removido", no fim). O log abaixo é o que ela
> produziu, e é a medição que autorizou a virada.

```
'Gun Witch'  nv50  hp=8/100   barra=6.7%    CASOU (1.3pp)
'Gun Witch'  nv50  hp=0/100   barra=0.0%    CASOU (0.0pp)
'Blaze Skull Marshal' nv50  hp=98/100  barra=99.3%  CASOU (1.3pp)
   ... 30 ciclos casando dentro de 5pp ...
'Blaze Skull Marshal' nv50  hp=1/100   barra=0.0%    <- a fase 1 PARA em 1
'Blaze Skull Marshal' nv51  hp=75/100  barra=50.0%   <- entidade NOVA, fase 2
```

**E nos ciclos em que as duas discordaram, a errada era a TELA:**

* `hp=6/100` contra `barra=23,1%` — a barra desenhada **atrasa**;
* `hp=75/100` contra `barra=50,0%` — a **amarela sobreposta à vermelha** da
  fase 2, que o `total_do_boss` tenta desentortar por conta.

## Por que a memória é melhor, item por item

Não é gosto. A tela tem uma lista de modos de falha que um inteiro lido da
struct simplesmente não tem — e **todos eles erram calados**, que é o pior tipo
de erro:

| defeito da tela | onde apareceu |
|---|---|
| piso de 0,7% com o mob MORTO (bordas diluindo a média por área) | item 36 |
| piso de 14,2% na conta APP (régua devolvendo float confiante medindo outra coisa) | item 36 |
| barra amarela sobreposta à vermelha na fase 2 | item 35, e o log acima |
| `EnemyDead.png` com falso positivo **medido** com o mob VIVO (0,955-0,971 contra limiar 0,85) | 20/08 |
| a busca proporcional quebrando fora de 1024×768 | 25/08 |
| atraso de um ciclo em relação ao estado real | o log acima |

Some-se: a memória **não paga captura de janela**. `alvo_atual()` no caminho
normal são ~5 leituras de 4 bytes contra um `PrintWindow` da janela inteira mais
um `matchTemplate`.

E ela responde com a janela **minimizada ou coberta**, que é o que permite rodar
várias contas em paralelo sem coreografia de foco.

---

## Como ficou, no código

`Memory.alvo_atual()` devolve `obj`, `id`, `nome`, `nivel`, `hp`, `max_hp`,
`pct` e `pos`. `TargetHybrid.ler()` chama ela PRIMEIRO e **não captura nada**
quando ela responde.

**O atalho do ponteiro.** O SLOT do array muda durante a luta (medido: 30 → 29
→ 28, conforme entidades em volta somem), mas o ENDEREÇO da entidade não. O
caminho normal é UMA leitura conferindo que o `obj` guardado ainda responde por
este id; a varredura dos `LIMITE_DE_ENTIDADES` slots só roda quando o alvo
troca.

**`hp == 0` é morte — menos na fase 1 do boss**, que para em `hp=1` e some,
nascendo a fase 2 como entidade nova (id novo, endereço novo, nível 50 → 51).
Não é caso a tratar: o boss nunca foi dado por morto por HP, e a regra
*"boss só morre ao SAIR DE BATALHA"* já cobria. Agora ela tem o porquê medido.

**A tela continua inteira como RESERVA.** Medido: no instante em que um alvo
novo é selecionado, a entidade pode demorar um ciclo a entrar no array (1
leitura em ~45 numa luta de boss). Cair para "não sei" ali gastaria uma volta do
laço à toa.

**O log da vida mudou junto**, e um defeito real quase passou: com a memória
respondendo, `info.barra` é `None` no caminho normal, e o `_valor_mostrado`
devolvia `0.0` nesse caso. O log mostraria **0% para todo alvo vivo**, e o
`registrar` acharia que a vida despencava a cada leitura. Hoje a linha sai
assim:

```
ALVO Gun Witch  100.0%  [##########]  (100/100, nv50)  alvo novo
ALVO Gun Witch   86.0%  [#########-]  (86/100, nv50)  -14%
ALVO Gun Witch   52.0%  [#####-----]  (52/100, nv50)  -34%
ALVO Blaze Skull Marshal   75.0%  [########--]  (75/100, nv51)  alvo novo
```

E `INVESTIGAR_O_TARGET_ID` foi **desligado**: `logs/target_id/` existia para
descobrir o que o valor significa, e a pergunta está respondida.

**Só a memória declara morte.** A tela ficou podendo dizer "ainda vivo" e "não
sei", nunca "morreu". A assimetria não é preciosismo: o `EnemyDead.png` tem
falso positivo **medido** com o mob VIVO (0,955-0,971 contra limiar 0,85), e o
que o segurava era só ser consultado abaixo de 10% de barra. Com a memória na
frente, esse resguardo saiu do caminho normal e sobrou uma reserva capaz de
declarar morte com um template que erra — o que explica o relato *"vi um TAB
aqui sem o mob ter morrido"*: basta a entidade faltar no array por um ciclo
(medido: 1 em ~45) com a barra num vão de redesenho.

Não se perde nada: a reserva cobre um vão de UM ciclo, e no seguinte a memória
responde — 0,15 s depois. E se a memória estivesse permanentemente muda, o bot
já não funcionaria de qualquer jeito: posição, HP e flag de combate saem todos
dela.

**O outro TAB, o que não é morte.** O bot tem exatamente dois lugares que
apertam a tecla de alvo, e é bom saber disso ao ler o log:

| onde | quando | é morte? |
|---|---|---|
| `atacar_ate_sair_de_combate` | `if morreu:` | **sim** |
| `_fase_boss` | o boss não engajou em `SEGUNDOS_ANTES_DO_TAB_NO_BOSS = 4.0` s | **não** — é ir buscar o boss que não veio |

O segundo sai com o mob vivo por desenho, e a linha de log dele diz
`TAB para ADQUIRIR o alvo (não é morte de ninguém)`. Um TAB novo em qualquer
outro lugar reprova em
`test_existem_exatamente_DOIS_lugares_que_apertam_a_tecla_de_alvo`.

**O portão de nome religou** (`USAR_PORTAO_DE_NOME = True`). Ele tinha sido
aposentado com a previsão exata do que aconteceu: *"quem descobrir uma fonte de
nome muda só este método, e o portão volta a funcionar inteiro"*. Mudou-se só
`_nomes_do_alvo`.

---

## O método que funcionou, e que vale repetir

Foi assim que a charada caiu, e é receita para a próxima:

1. **Ler o bot de referência inteiro, não só o pedaço que interessa.** A chave
   estava numa função (`search_id`) que o próprio GhostBot quase não usa — ela
   serve só para `target_location`, e a chamada vive atrás de um
   `with_timeout(..., timeout=1)` porque a varredura dele é força bruta em 130 MB.
2. **Desconfiar de "não se sabe o que o valor é".** Um valor que muda junto com
   uma seleção quase sempre é chave de alguma coisa. Pergunte "chave de QUÊ",
   não "que número é este".
3. **Procurar o mesmo endereço nas duas versões.** `0x115CB20` → `0x115CB80` é
   o `+0x60` do banco inteiro. Se um endereço herdado "não responde", teste o
   rebase antes de descartá-lo — foi o mesmo erro que manteve a câmera escrevendo
   em lugar nenhum por anos.
4. **Instrumentar antes de decidir.** O `18-CASAR-ALVO` foi escrito para
   REPROVAR de três jeitos (nenhuma entidade / mais de uma / diferença grande),
   não para confirmar. Ferramenta que só sabe concordar não mede nada.
5. **Comparar contra a fonte antiga, no MESMO instante.** Foi comparar com a
   barra que mostrou que a memória estava certa **e** que a tela estava errada —
   as duas informações vieram do mesmo log.

---

## O que ainda decide por imagem — o mapa do que dá para migrar

Inventário de 25/08/2026, revisto em 12/12/2026 contra o código. Nada aqui é
dívida a pagar às pressas: cada migração precisa da mesma prova que o alvo teve.

| onde | o que decide por imagem | dá para memória? |
|---|---|---|
| `bot/login_states.py` | telas de login (usuário/senha, fila, erro) | **em parte** — `modal_open` e `queue_text` já decidem (`login.py`, `login_avisos.py`) e `core/login_pelo_lua` age no servidor, na seleção e na entrada; o reconhecimento da TELA continua por template |
| `bot/team.py` | painel de time | **sim, e já está** — `Memory.tamanho_do_time` decide (98,6% em 361 convites); a reserva é `uiTeamHaveTeam` pelo Lua (`_time_pelo_jogo`, 12/12/2026). O `state_team_member.png` nunca existiu e saiu |
| `bot/bc/vendor.py` | ícone do Rich, `return_charm.png` | **sim, e já está** — `venda_pela_memoria`, `compra_pela_memoria` e `bolsa_pela_memoria` decidem; a imagem só acha o Rich de reserva |
| `bot/bc/ui_service.py` | diálogo de NPC, painel Surroundings | `dialog_open` e `surroundings_first` **já existem** e estão EM VALIDAÇÃO. `dialog_open` é MEDIDO ao lado da imagem desde 24/10/2026 (`bot/medicao_do_dialogo.py`, linhas `MEDIÇÃO/DIÁLOGO` no log); o RaaskiBot decide a conversa com NPC só por esse valor (`dialogWindow == 0x4187` = 16775) e espera 200 ms depois dele antes de clicar o link. **Desde 31/10/2026 a memória VETA o clique no link** (`rajada_de_npc.MEMORIA_VETA_O_LINK`, na rajada e no portão antes do clique esquerdo): a imagem ainda decide "abriu", mas `dialog_open() is False` impede o clique esquerdo — medido na porta da BC, 82 de 434 cliques saíam com o quadro velho mostrando o diálogo e a memória dizendo fechado (o personagem andava); o clique que disparou cada entrada tinha a memória em True. **Desde 11/12/2026 a MEMÓRIA decide "abriu"** (`dialogo_pela_memoria.DIALOGO_PELA_MEMORIA`): nos logs, 1550 discordâncias imagem F / memória T contra 13 ao contrário, todas em transição; `None` da memória cai na imagem. Não confirmado ao vivo: o resumo com o contador de discordâncias estáveis nunca saiu no log |
| `bot/bc/routine.py` | entrada da cave, link | **sim, em boa parte** — `bot/entrar_na_cave` (Interact pelo id do NPC), `caminho_do_jogo` e `core/lugar_pelo_jogo` |
| `bot/app/deletador.py` | linha de abas, ícone de deletar | **bolsa aberta: sim, desde 30/11/2026** — `deletador.inventario_esta_aberto` pergunta ao Lua do jogo (`core/janelas_da_ui.visivel_pelo_jogo`, `frmItemEx:getVisible()`) e o ícone virou reserva; medido na conta16 abrindo e fechando pela tecla, 5 de 5 iguais ao ícone. As abas e o ícone para CLICAR continuam por imagem |
| `bot/watchdog.py` | "Connection interrupted" e afins | — |
| `bot/bc/combat.py` | `cemetery_guard.png` (único template que sobrou no combate) | **sim, mas a imagem ainda roda** — o nome da entidade (`NOME_DO_ALVO_PROIBIDO`) já trava, e o template continua capturando depois de cada TAB na fase dos guardas (`_verificar_cemetery_guard`). Não desligado em 12/12/2026: a fase com TAB não aparece no log de 10–12/12, então não há medição de que o nome cobre o mesmo instante |
| `bot/pacote_de_coragem.py` | ícone do pacote (reserva) | **sim, e já está** — o uso é pelo TableId (`USAR_PELO_JOGO`); a reserva pergunta a bolsa aberta ao jogo (`frmItemEx:getVisible()`, 12/12/2026), não ao `bag_open()`, que nunca respondeu True |
| `bot/hollow/conversa.py`, `bot/hollow/time_hollow.py` | janelas de quest, ícone do convite minimizado | **candidato** — `janelas_da_ui.janelas_visiveis` e `convite_pelo_jogo`; falta medir o nome de layout de cada janela |
| `bot/pcp/correio.py`, `bot/pcp/loot.py` | janela do correio, janela do dado | **candidato** — `janelas_da_ui`; falta o nome de layout |
| `core/mapa_grande.py` | mapa grande (M) aberto: rodapé `mapa_aberto.png` | **sim, e já está** (21/10/2026) — a janela "layWorld.frmWorldMapEx" (achada pelo nome) tem um relógio em +0x33C que só anda aberta; 32/32 contra a tela em 8 clientes; a tela virou reserva |

**O MÉTODO DO MAPA serve a QUALQUER JANELA da interface** (21/10/2026): as
janelas são objetos de vtable 0xF33CC4 com o NOME do layout em +0x20C
(`layWorld.frmWorldMapEx`, `layWorld.lbReleaseProgressEx`...), e o relógio de
desenho em +0x33C diz se ela está na tela. O bit 0 de +0x240 parece "visível",
mas PISCA com a janela aberta — reprovado. O endereço 0x12CE3D8 guarda a
janela do topo (0 sem nenhuma).

**Os candidatos de 25/08** eram os que o `2-DIAGNOSTICO` imprime sob o rótulo
*"UI por memória — EM VALIDAÇÃO"*. Em 12/12/2026: `dialog_open` (via
`dialogo_pela_memoria`), `surroundings_first` (`navegacao`, `ui_do_jogo`),
`modal_open` e `queue_text` (login) **já decidem**; `bag_open` nunca respondeu e
foi trocado pelo Lua (`janelas_da_ui.visivel_pelo_jogo`); `loot_window_open` e
`system_menu_open` não têm chamador que decida. O rótulo do `main.py` ficou para
trás.

**Leitores e comandos pelo jogo que nasceram depois do inventário** (procure
aqui antes de escrever um novo): `core/janelas_da_ui`, `core/lugar_pelo_jogo`,
`core/login_pelo_lua`, `core/reviver_pelo_jogo`, `core/time_pelo_jogo`,
`core/hotbar` (`usar_pelo_jogo`), `core/loot_do_boss`, `core/tab_pelo_jogo`,
`bot/convite_pelo_jogo`, `bot/compra_pela_memoria`, `bot/venda_pela_memoria`,
`bot/rajada_de_npc`, `bot/dialogo_pela_memoria`, `bot/entrar_na_cave`.

## Compartilhado e específico — a regra que atravessa os ecossistemas

Pedido explícito do usuário em 25/08/2026, para outras sessões respeitarem:

> *"Como os 2 ecossistemas vão usar os pontos de memória em geral, a ideia é que
> ela seja universal e o `Memory.py` possa ser usado pelos 2, e futuramente até
> por mais ecossistemas que já estou pensando em criar... tem coisas que são
> específicas do ecossistema e tem coisas que são compartilhadas, e é importante
> existir essa distinção; e no compartilhado tem que cuidar para um não quebrar
> o outro. Então caso necessário use funções diferentes para ecossistemas
> diferentes, mas tente evitar retrabalho, ter funções duplicadas que fazem a
> mesma coisa."*

**O critério, em uma pergunta:** *isso é sobre o JOGO ou sobre o que este
ecossistema faz?*

| pergunta | onde mora | exemplo |
|---|---|---|
| sobre o **jogo** | `core/` — universal | `Memory.vida_pct()`, `in_battle()`, `alvo_atual()`, as TECLAS |
| sobre o **que este ecossistema faz** | `bot/bc/` ou `bot/app/` | *quando* curar, *até* quanto, *onde* se esconder |

O `Memory` responde **"quanta vida eu tenho"**. Quem decide **"a partir de
quanto isso é perigoso"** é cada ecossistema, e os dois têm números diferentes
de propósito: o BC usa `PotionConfig` (`hp_pct = 85`, `battle_hp_pct = 15`), o
APP usa `bot/app/cura.py` (`VIDA_PARA_CURAR = 30`).

**O retrabalho que isso evitou, na prática.** O percentual de vida do jogador
estava calculado inline em `bc/navigation.py`, e o APP ia escrever um terceiro.
Virou `Memory.vida_pct()`, no `core`, usado pelos dois. Sem isso seriam três
implementações da mesma conta — e a terceira é sempre a que ninguém atualiza.

**Não confundir com `EstadoDoJogo.hp_pct`:** aquela formata valores que o
`snapshot()` **já leu** e não toca na memória; esta **lê**. As duas devolvem o
mesmo número quando o snapshot é do mesmo instante, e a diferença importa em
laço apertado, onde reler é justamente o que se quer evitar.

**Quando é legítimo ter duas funções.** Quando a PERGUNTA é diferente, não
quando só o chamador é. `Memory.vida_pct()` (personagem) e
`AlvoInfo.hp_pct` (alvo) são duas perguntas; duas cópias de `hp/max_hp*100` para
o mesmo personagem são uma só.

**O que continua proibido:** `bc/` importar de `app/` e vice-versa; `core/`
importar de `bot/`. Travado por `tests/test_ecossistemas.py`, que lê o AST.

## Como adicionar uma leitura nova por memória

1. Endereço e offsets vão para `core/memory.py`, **com o comentário da
   medição** — `ADDR_*`/`OFF_*`/`CHAIN_*` são medição do binário, não ajuste.
2. Se o endereço vier do GhostBot/T-R0XX, teste **o valor e o `+0x60`**
   (`core/rebase.py` já faz isso para vários).
3. Ferramenta temporária em `blazesbot/tools/`, que **só lê e só loga**, e que
   sabe REPROVAR.
4. Rode contra a fonte antiga no MESMO instante, e guarde o log.
5. Só então a decisão migra — e a fonte antiga fica como **reserva**, não
   apagada.

---

## O que foi removido, e por quê

Descoberto o mecanismo, o aparato de DESCOBERTA vira peso morto. Removido em
25/08/2026, a pedido do usuário: *"tudo que era para teste referente à memória,
que agora já está 100%, pode remover em definitivo"*.

| removido | o que era | o que respondeu |
|---|---|---|
| `blazesbot/tools/find_target.py` (71 KB) | os 3 modos do `10-DESCOBRIR-ALVO`: busca por nome, pointer scan e teste de estáticos | qual é o alvo — **e já estava quebrado**: importava `ADDR_TARGET_SELECT_BASE` e `CHAIN_TARGET_*`, que não existem mais |
| `blazesbot/tools/casar_alvo.py` + `18-CASAR-ALVO.bat` | o casamento id ↔ entidade contra a barra | se `+0x8` vale na 6400 — **vale** |
| `TargetHybrid.investigar()` + `INVESTIGAR_O_TARGET_ID` | gravava cada troca de id em `logs/target_id/` | o que o valor significa — **o ID da entidade** |
| `--find-target`, `--pointer-scan`, `--test-static-target`, `--target-addr`, `--target` | as flags dos três modos | — |
| `logs/descobrir_alvo/`, `logs/pointer_scan/`, `logs/target_id/`, `logs/correlacao/`, `logs/casar_alvo/` | os dados brutos daquelas medições | — |

**A conferência permanente ficou no `2-DIAGNOSTICO`**, que agora imprime o alvo
inteiro pela memória. É a diferença entre DESCOBRIR (uma vez, com ferramenta
dedicada) e CONFERIR (sempre, com o diagnóstico que já existe):

```
[alvo] 'Gun Witch' nv50 hp=8/100 (8.0%) pos=(103, -404)
    id=0x01832bd5 -> entidade 0x2e9a99b0  (o id é chave: a entidade guarda ele em +0x8)
```

**Se o jogo atualizar**, é lá que o problema aparece, e o bloco diz qual dos dois
endereços andou:

* id respondendo e **nenhuma** entidade com ele ⇒ `ADDR_ENTITY_SCAN_BASE` mudou;
* id **sem responder** ⇒ `ADDR_TARGET_ID` mudou.

E a receita para reconstruir a ferramenta, se um dia for preciso, está em "O
método que funcionou" acima — junto com o algoritmo do `search_id()` inteiro,
que é o que a ferramenta fazia.

---

## O bloco de `+0x3A0`: como uma hipótese boa ficou de pé por três medições erradas (02/09/2026)

Este caso entra aqui, e não no índice de ponteiros, porque o defeito não foi de
endereço — foi de **método**. O endereço estava certo desde o começo.

### O que foi achado

A varredura diferencial mostrou que o objeto do personagem guarda uma **segunda
cópia** do bloco de estado, deslocada `0x3A0`:

| grandeza | original | cópia |
|---|---|---|
| hp | `0x3B8` | `0x758` |
| mp | `0x3BC` | `0x75C` |
| xp | `0x3C8` | `0x768` |
| ouro | `0x410` | `0x7B0` |

### A hipótese, que era boa

Na primeira leitura as quatro grandezas batiam em **6 de 6 clientes**. Daí a
conclusão: é uma **segunda fonte independente do mesmo instante**. Isso fecharia
de graça a exigência que este projeto cobra de toda leitura nova — "duas fontes
no mesmo instante" — e dentro de **uma leitura só**. Divergir significaria "a
leitura está errada AGORA", e o modo de falha que mais dói (errar calado)
deixaria de existir para as quatro grandezas.

Era bom demais, e era falso.

### Como caiu — e as três medições que a sustentaram por engano

1. **Campo, primeira rodada:** 2 divergências em 480 comparações, as duas no
   `hp`, as duas em contas **farmando**. Eu li isso como defeito da minha
   ferramenta: as duas leituras eram chamadas separadas, então o HP podia ter
   mudado no meio. Explicação plausível — e errada.
2. **Leitura atômica:** passei a ler o par num bloco único, o que de fato elimina
   a janela entre as leituras. As divergências **aumentaram** para 19 em 720. Se
   a causa fosse a minha janela, tinham de ir a zero. Foi aqui que a hipótese
   deveria ter caído, e o sinal estava explícito: em **19 de 19** a cópia era
   MAIOR, nunca menor. Uma discordância de leitura não tem direção preferida.
3. **Amostragem de 20 ms:** 2945 amostras em três contas, 10 divergentes — e as
   10 eram **um evento só**, que se resolveu em **204 ms**.

### O que ele é

Uma **cópia atrasada ~200 ms**. Divergir quer dizer "este valor MUDOU nos
últimos 200 ms", não "a leitura errou. Como validador ele acusaria justamente
durante o combate — que é quando o bot mais precisa confiar no que lê.

### A lição de método, que é o motivo deste texto existir

**Concordância em massa não prova fonte independente; prova apenas que as duas
estavam paradas.** As 6 de 6 contas concordando eram 6 contas com o estado
assentado. O teste que faltou não é mais amostra: é **provocar a mudança** e
olhar o que a segunda cópia faz. Vale para qualquer par de endereços que
"sempre bate".

E o corolário desagradável: **eu culpei minha ferramenta com uma explicação
plausível, e a explicação plausível protegeu a hipótese errada por uma rodada
inteira.** O critério que deveria ter valido: quando o conserto da ferramenta
piora o resultado, o errado é a hipótese, não a ferramenta.

### O atraso virou capacidade

Comparar as duas cópias diz **"o HP caiu"** sem guardar estado entre ticks, sem
depender de quando foi o tick anterior, e medindo a janela do **jogo** (sempre os
mesmos ~200 ms) e não a do bot — numa leitura só, com a janela em segundo plano.
É o `Memory.hp_caiu_agora()`.

**O que falta medir antes de alguém decidir por ele:**

- **a direção de subida** — não foi observada, e não por falta de tentativa: nas
  contas livres o HP e o MP estavam cheios (regeneração não mexe em nada) e
  nenhuma das nove teclas da barra gastou mana fora de batalha. O `max(0, ...)`
  do leitor é a única coisa honesta a fazer com um caso que ninguém viu;
- **dois golpes dentro dos mesmos 200 ms** contam como um.

Travado por `test_mapa_medido` (removido em 06/10/2026), que reprova o retorno de
`espelho_confere` — o nome do leitor que tratava o atraso como erro de leitura.

---

## Painel aberto por memória, e o `dialog_open` que nunca estava morto (02/09/2026)

Pedido do usuário: *"é bom identificar se tem alguma aba aberta principalmente se
for por memória, para poder fechar, no bot BC é importante que nenhuma janela
esteja aberta dentro do jogo, para não atrapalhar os cliques, pois pode acabar
impedindo de abrir os diálogos."*

### O problema não era hipotético

Varredura das seis contas: **cinco estavam farmando com painel aberto** — bolsa
no `BlazesAPP1` e no `WizzOfBlazes5`, quest log no `WizzOfBlazes`. A única limpa
foi a que foi limpa na mão. O bot não olhava.

Vale registrar a coincidência: no mesmo dia o usuário consertou *"o diálogo do
Altar Stone não abria"* (`ef16a46`, import quebrado no refactor). O sintoma tem
**duas causas independentes**, e esta é a segunda.

### `dialog_open()` — a lição do `+0x60`, outra vez

Ele devolvia `None` em **600 de 600** leituras, e a leitura natural era que a
cadeia herdada de **sete níveis** tinha morrido na virada 6139 → 6400. Estava
tudo certo **menos o primeiro DWORD**: raiz herdada `0x0117B27C` lê **zero** nos
seis clientes; **`0x0117B2DC`** resolve a **cadeia inteira** nos seis.

Depois: 360 leituras, **zero "não sei"**, 3 aberturas reais concordando com a
bandeira independente no mesmo instante, e **especificidade confirmada** — diz
`False` com menu do ESC, bolsa e quest log abertos.

**A regra do `+0x60` não é sobre um endereço; é sobre o banco inteiro.** Uma
cadeia de sete níveis parecia morta por causa do primeiro deles. Antes de
declarar cadeia herdada morta, teste a raiz `+0x60`.

### Por que a resposta é uma UNIÃO, e não um leitor

`Memory.algum_painel_aberto()` junta quatro sinais **positivos**, cada um
validado à parte, porque **cada um já perdeu um caso**:

| sinal | cobre | perde |
|---|---|---|
| bandeira `0x012CE3D8` ≠ 0 | 8 teclas de painel + menu do ESC | **zero com a bolsa aberta — 7 vezes** |
| discriminador do quest log | quest log | o resto |
| cadeia da bolsa (902/903) | **o caso que a bandeira perde** | o resto |
| cadeia do diálogo (16774/16775) | diálogo de NPC | painel comum (de propósito) |

Validado contra verdade construída: três painéis abertos por tecla, acusados
**3 de 3**; quatro estados limpos, `False` **4 de 4**.

### A armadilha do ESC — o motivo do invariante

O ESC **alterna**: `0` → `0x15142AB0` → `0` → `0x15142AB0`, seis vezes, sempre o
mesmo nó. Com a tela limpa ele **abre** o menu do sistema. E o
`system_menu_open()` **não vê** esse menu.

Então "aperta ESC 3× para garantir" **abre** painel em vez de fechar. É o caso
mais limpo da regra *"onde havia espera cega, agora se PERGUNTA"*: a única forma
correta é perguntar depois de cada tecla e parar quando a união disser `False`.

O menu do ESC **não tem estático próprio** entre os 36 DWORDs que alternam com
ele — o único sinal é a bandeira genérica.

### Nota de método: quase acusei a ferramenta de ponto cego

O achador de estático devolveu *"0 candidatos"* para o ESC, e eu estava a um
passo de registrar que a ferramenta tinha ponto cego — o que invalidaria todos
os "não achei" que ela já produziu. O endereço estava **dentro** da foto
(conferido), e o erro era meu: eu lia a chave errada do dicionário de retorno.
Com a chave certa, **36 candidatos**, e a bandeira conhecida entre eles.

**Antes de acusar a ferramenta, confira o que você fez com a resposta dela.** É o
mesmo erro do bloco de `+0x3A0`, onde eu culpei minha janela de leitura para
salvar uma hipótese errada.

---

## Virada 6400 → 6401: número de versão novo, binário IGUAL (10/09/2026)

O jogo passou a se anunciar como `ver.6401` e a pergunta natural foi *"os
ponteiros mudaram?"*. **Não mudou nada** — e o valor deste registro é o método,
porque a resposta saiu em minutos em vez de uma varredura inteira.

### O que a virada mudou de fato

Na pasta de instalação, **dois arquivos**:

| arquivo | mudou? |
|---|---|
| `game.ver` | **sim** — 9 bytes, contendo o texto `ver.6401` |
| `config.ini` | sim (última conta/servidor) |
| `client.exe` | **NÃO** — 13.127.680 bytes, mtime de 30/07 |
| `data.evp` | **NÃO** — mtime de 30/07 |

O título da janela (`Talisman Online | ver.6401`) é montado a partir do
`game.ver`. **O número de versão é um selo de texto, não o binário.**

### A prova que decide, e que não depende de mtime

Comparar a **imagem em memória** do processo novo com a de um processo antigo,
em fatias, é prova direta — mtime de arquivo é prova fraca (pode ter sido
tocado, pode ter sido substituído por igual):

| faixa | fatias de 256 KB | resultado |
|---|---|---|
| `0x00400000`–`0x01000000` (código + só-leitura) | 48 | **48 idênticas** |
| `0x01000000`–`0x0131A000` (banco de estáticos) | 13 | 9 diferem — **e devem**: é dado de execução, difere entre quaisquer dois processos |

**Se o código é byte-idêntico, nenhum endereço estático pode ter se movido.** Não
há rebase para procurar, e a regra do `+0x60` não se aplica.

Confirmação empírica: 25 leitores da produção rodados no cliente 6401 —
responderam **25, com 0 erros e 1 `None`**, e o `None` era honesto (`alvo_atual`
sem alvo selecionado). O banco de estáticos bate base por base.

### A REGRA, para a próxima virada

**Versão nova não é rebase até que se prove que o binário mudou.** A ordem certa,
da prova mais barata para a mais cara:

1. o `client.exe` mudou no disco? (tamanho e mtime)
2. a **imagem em memória** do processo novo é igual à de um antigo, em fatias?
3. só se o código diferir, procurar rebase — aí sim a matriz `±0x60`.

Inverter essa ordem custa uma varredura inteira para descobrir que nada mudou.

### Dois achados de passagem

- **A comparação de bytes detecta o patch do PetBug de fora**, sem ler o
  `petbug.py`: os dois sítios (`0x009CFA0B` "guardar" e `0x00457A02` "limpar")
  aparecem com **seis NOPs** no cliente patcheado e originais nos demais. Isso dá
  um conferidor independente da própria ferramenta que aplica o patch.
- **Um `TARGET_ID = 0` não é ponteiro quebrado.** Oito TABs seguidos deram zero
  na conta recém-logada, e a leitura errada seria "a cadeia do alvo morreu na
  6401". O array de entidades mostrou o porquê: 15 slots com `Senior PK Arena`,
  `Villager of White Bear Village`, `Auctioneer` e outros jogadores — a conta
  estava numa **cidade**, e TAB não seleciona NPC. **Antes de declarar ponteiro
  morto, confira se o ESTÍMULO existia.**


## 13/10/2026 — "DIVERGEM" na chegada da BC é atraso de ~2 s, não nome preso

Na linha `DENTRO da cave ... (423, 53) | memória=... | DIVERGEM`, o nome lido
ainda é o do mapa de ANTES do teleporte. Medido nos logs de 13/10: 36 de 78
entradas divergiam no instante da entrada (29 `'Secret Cemetery'`, da
instância anterior; 7 `'Ghost Din Woods'`, de fora) e **nenhuma** continuava
divergindo no `[preparo de entrada]`, 1-2 s depois (17:48:56,6 → 17:48:58,4
num caso olhado inteiro). É o cliente reescrevendo o campo com atraso depois
da carga do mapa — diferente da "forma 2" de `bc/localizacao.py`, em que o nome
fica preso até a próxima troca de mapa.

NÃO precisa de conserto: a entrada é confirmada pela coordenada de chegada
(`chegou_na_cave`, sinal 2), e a trava entre os dois cliques da porta
(`ui_service._ainda_estou_fora`) lê só a posição. O único ponto que lê o nome
nessa janela é `_decidir_se_esta_na_cave` (com `'Ghost Din Woods'` responde
"fora" por ~2 s); o pior caso é uma tentativa de porta a mais, cujo clique
direito cai no chão da cave e cujo link a trava não deixa sair.

**19/10/2026 — no PC lento o pior caso foi maior.** O teleporte terminou depois
da janela do `_reconhecer_entrada`; na volta seguinte o laço perguntava só
`dentro_da_cave` ('Ghost Din Woods' em (423, 53) → "fora"), concluiu que tinha
saído da porta e voltou para ela 3 vezes — nunca chegou ao `sair_do_time`, e
a run correu em time. O laço do `_do_entrar` agora também pergunta
`chegou_na_cave(antes)`, que reconhece a chegada pela coordenada.

## Histórico dos endereços por versão do cliente (movido do código em 02/11/2026)

A versão atual do cliente mora só em `docs/REGRAS-DO-JOGO.md` (usuário, 02/11/2026). Os
comentários do código dizem "versão antiga" e "cliente atual"; o que os números significavam:

- `PLAYER_BASE_RVA`: ver.5135 `0x00D1EB80`; ver.6139 `0x00D450EC`; ver.6400 `0x00D4514C`.
- "Versão antiga" nos comentários é a 6139, dos bots T-R0XX e GhostBot.
- O `+0x60` é o rebase medido entre a 6139 e a 6400: `TARGET_ID` `0x0115CB20` -> `0x0115CB80`.
- Nos comentários, "cliente atual" é a 6400 em diante: da 6400 à 6402 os ponteiros não mudaram (usuário, 02/11/2026).
- Os offsets dentro da struct do personagem são os mesmos desde a ver.5135.

## 07/12/2026 — O nome do lugar: aqui o JOGO vence a memória

`Memory.location()` (cadeia `[PLAYER_BASE]+0x7F8+0xF4+0x44C`) fica preso a cada
troca de cena e só se corrige ao cruzar a próxima sub-área. Medido com a sonda
`comando --sem-foto` (900 s por conta, memória e Lua no mesmo segundo, contas no
ciclo delas, sem pausar): a memória errou 449 s na conta01 (BC; 320 s seguidos na
porta lendo "Secret Cemetery") e 476 s na conta02 (HH; 74 s na porta lendo
"Happiness Hall Main Hall", e dentro "Black Wind Camp Dungeon", que é o nome da
porta). O jogo (`uiAreaGetCurrentAreaInfo`, `uiWorldMap_GetSelfCurSceneInfo`)
acertou as 1.800 leituras, sem falha do gate, e chega 1 s antes nas bordas.

Daí `core/lugar_pelo_jogo` (técnica do WBOT) e `caminho_do_jogo.nome_do_lugar`,
que trocaram a fonte onde o nome DECIDE: etapa da HH, Stone City e fora da rota
da BC, região do mapa do Navigator, grade da rota segura, pet da largada, e a
chegada, a largada e o Clear Water Dam do Hollow. A memória segue de reserva
("não sei" do gate) e nos logs.

FICARAM na memória, de propósito:
- `aprendiz_de_rotas`/`censo_de_mobs` (gravam com o nome preso): rodam a cada
  0,5 s no `tick` de toda conta; pelo gate seriam 2 pedidos/s por conta, carga
  constante no cliente que ninguém mediu.
- O LW (`hollow/andador.etapa_do_lw`): o nome e a cena do jogo DENTRO do LW
  ainda não foram medidos, e o LW divide o mapa com a HH.
- Os remendos antigos (`stone_city.nome_desmentido_pela_posicao`,
  `mapa_hollow.lugar_lido` pela rota da porta, a coordenada da HH) continuam: são
  reserva para quando o gate não responde.
