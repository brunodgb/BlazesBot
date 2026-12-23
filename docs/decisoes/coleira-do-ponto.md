# A coleira dos 12: por que ela mora na AQUISIÇÃO

**04/09/2026.** Regra pedida pelo usuário e implementada duas vezes no mesmo dia
— a primeira versão matou personagens em campo. Este documento é o porquê
medido, para ninguém "melhorar" de volta.

## O pedido

> *"No APP, você deve impedir do personagem andar mais de 12 pixels do ponto
> inicial, pois tem vezes que o jogo dá bug e dá target em um mob bem longe, só
> que com isso acaba chamando outros mobs e provavelmente vai morrer no caminho
> (...) essa limitação é muito importante para não acabar puxando vários mobs ao
> mesmo tempo por andar para muito longe."*

## A primeira versão, e por que ela travava o bot

Conferia a distância do **personagem** até a base a cada linha da macro e
cortava a volta quando passava de 12, contando que o prelúdio da volta seguinte
(`_travar_posicao_se_preciso`) andasse de volta.

A trava **não anda em batalha** — e não é bug, é invariante medida
(`ANDAR_SO_FORA_DE_BATALHA`): atravessar o spot com um mob em cima faz ele
acompanhar e passar por outros. Pior: `_lutando()` responde `True` para
**qualquer alvo vivo selecionado**, não só para a flag de combate. Durante a
macro quase sempre há um alvo vivo selecionado.

O ciclo que sobrou:

```
linha 1 → distância > 12 → corta a volta
prelúdio → está "lutando" → NÃO anda
TAB? não: `_preciso_de_alvo(lutando=True)` devolve False, o alvo continua
linha 1 → distância > 12 → corta a volta
...
```

Nenhuma tecla sai, então o mob não pode morrer; a trava não anda, então o
personagem não pode voltar. **Travamento permanente, apanhando até morrer.**
Relato do usuário no mesmo dia: *"começou a morrer muito (...) o personagem tem
ficado parado sem atacar"*.

## A versão que ficou

A distância medida passa a ser a do **MOB até a base**, dentro de
`_alvo_aceitavel` — ou seja, **na aquisição**, antes de o personagem correr até
ele. É o único instante em que dá para evitar a caminhada, e recusar não trava
nada: se o alvo não serve, o TAB busca outro.

Depois de engajado vale a regra do usuário, que é mais forte: *"em batalha o
personagem precisa estar atacando e para isso a macro tem que rodar"*. Quem
devolve o personagem ao ponto depois da luta continua sendo a trava de posição,
como sempre foi.

## A válvula

`RECUSAS_POR_DISTANCIA = 3` por rodada de aquisição. Se todos os mobs em volta
estiverem fora do teto (personagem arrastado, base salva no lugar errado, spot
vazio), recusar sem limite deixaria a conta sem atacar nada — a mesma morte por
outro caminho. Passadas as três, o alvo longe é aceito e o comportamento degrada
para o de antes da coleira.

## Os 12 são medidos?

O número é do usuário; o que foi medido é que ele **não atrapalha a rotina**. No
log de 03→04/09/2026, 7 h de APP em duas contas (`conta08`, `conta09`):

| medida | valor |
|---|---|
| correções da trava de posição | 28 em 7 h |
| maior distância registrada da base | **10,0** |
| distâncias típicas | 1,4 / 2,0 / 4,5 |
| mobs mortos | ~2.500 por conta (um a cada 6–8 s) |

O teto de 12 fica **acima** do que o farm normal produz: ele recusa a anomalia,
não a rotina.

## O que o log NÃO explica, e continua aberto

No mesmo período cada conta do APP sofreu **2 quedas de conexão**, e cada uma
custou **11 a 16 minutos** presa no laço de relogin: login → servidor → "conexão
interrompida" → fecha → login, a cada ~8,5 s, sem backoff. Enquanto isso o
personagem fica no mundo como fantasma. É um segundo suspeito de morte,
independente da coleira — ver `docs/decisoes/login-e-relogin.md`.


## A terceira versão: a régua é a CORRIDA — 06/09/2026

A 2ª versão (mob contra a base) consertou o travamento e criou outro, mais
silencioso. Medido no log de 05/09, numa hora de farm:

| medida | valor |
|---|---|
| recusas da coleira | **3179** |
| distância mediana do mob recusado (até a BASE) | 113 |
| macros iniciadas no mesmo período | **52** |
| aceites pela válvula | **1** |

O bot passou a hora girando TAB. E como nenhuma volta completava, o contador de
voltas congelava — foi de lá que veio a rajada de limpeza de bolsa (401 dos 407
avisos `BOLSA/DIAGNÓSTICO` dizem `último corte: sem alvo`).

### Por que a base era a régua errada

Ela não distingue **"o mob está longe de mim"** de **"eu estou longe da base"**.
Com o personagem deslocado — o que acontece: às 15:03 ele estava a 188,5 da
base — *todo* mob ao lado dele fica longe da base, e nada é aceitável.

A distância que o usuário sempre descreveu é a **corrida**: *"correr até lá
puxaria mob pelo caminho"*. Ela responde a mesma coisa esteja o personagem no
ponto ou deslocado, e é a única que corresponde ao dano que se quer evitar.

O *"não andar mais de N do ponto"* não sumiu: voltou para quem sempre foi dono
dele, a **trava de posição**, que devolve o personagem ao ponto quando a luta
acaba.

### A válvula era aritmeticamente inalcançável

`TENTATIVAS_DE_TAB = 1`, e o contador de recusas era zerado no começo de cada
rodada de aquisição. Somando de um em um e zerando toda vez, um limiar de 3
nunca chega — daí **1 aceite em 3179 recusas**.

Agora ele é de **recusas seguidas**, atravessa rodadas, e zera **só quando
aparece um mob de verdade ao alcance**. Zerar também no aceite da própria
válvula seria o mesmo defeito com outra roupa: recusa, recusa, recusa, aceita,
zera, recusa de novo — um mob longe aceito a cada quatro tentativas, com três
TABs girando à toa entre eles. É por isso que o veredito tem **três** valores,
e não dois.

### O 30 é PROVISÓRIO, e está declarado como tal

O 12 antigo media distância até a base; esta régua mede outra coisa, e o valor
certo depende do spot. Não há medição dele ainda — o log só passou a registrar
`corrida=` em 06/09/2026. O 30 foi escolhido para ficar claramente acima do
engajamento normal (12 a 26 no spot atual) e ainda recusar a anomalia (113 na
mediana, 174 no p90).

**E a válvula é o que torna esse chute seguro:** mesmo com o número errado, ela
abre em três TABs e a conta volta a atacar.


## HOTFIX: a régua saiu de cena — 06/09/2026, com conta morta

> *"O bot está dando 2 a 3 TABs consecutivos. O primeiro TAB já adquire um alvo
> válido e perfeitamente posicionado, mas o código ignora e continua dando TAB
> (...) a conta 'BlazesAPP1' acabou de morrer por causa disso."* — usuário

### O vazamento lógico, em dois parágrafos

A régua da 3ª versão media certo — a corrida do personagem até o mob — e mesmo
assim era fatal, porque ela **não tinha como recusar sem gastar um TAB**. O TAB
do jogo é um ciclo ordenado por proximidade: entrega o mob mais perto, depois o
seguinte, depois o seguinte. Cada recusa devolvia o controle ao laço, que na
volta seguinte apertava TAB de novo — e o TAB seguinte, por definição, trazia um
mob **mais longe** que o recusado. Três recusas empurravam a seleção três
posições para fora do spot. Quando a válvula finalmente aceitava, o personagem
corria até um mob distante, atravessando tudo o que havia no caminho.

O segundo vazamento estava no relógio de 4 s do time. Ele só PEDE TAB, e o
pedido é filtrado por `_mesmo_alvo_verificado` — que chama `_alvo_aceitavel`.
Com a régua dentro do `_alvo_aceitavel`, um alvo vivo porém "longe" fazia essa
verificação devolver `False`, o pedido do relógio passava, e saía um TAB **por
cima de um alvo perfeitamente bom**. Os dois vazamentos somados dão os 2 a 3
TABs consecutivos relatados.

### O conserto

1. **`_alvo_aceitavel` não recusa mais por distância.** Só cadáver é recusado —
   o motivo pelo qual a função existe.
2. **O relógio pergunta ao jogo antes de trocar**: `_tenho_alvo_vivo()` lê id e
   HP na hora. Com alvo vivo, o pedido é descartado.
3. **A coleira virou medição.** `medir()` continua anotando `corrida=` e
   `mob->base=` no log de diagnóstico. Os tetos foram **removidos**, não
   comentados: constante morta é convite para religar a régua sem ler a
   cicatriz.

### A lição, para a próxima vez que alguém quiser uma régua aqui

**Ela não pode ser feita de recusa.** Recusar custa um TAB, e cada TAB afasta a
seleção — a régua produz exatamente o dano que ela pretende evitar. Uma régua
viável teria de perguntar **antes** do TAB (varrer `entidades_vivas()` e só
apertar quando houver mob ao alcance), ou não existir.

E o *"não andar longe do ponto"* nunca precisou dela: quem faz isso é a **trava
de posição**, que devolve o personagem ao ponto quando a luta acaba, sem gastar
TAB nenhum.

## A medição também desligou — `MEDIR_A_CORRIDA = False` (27/09/2026)

Achado A8 da auditoria. Depois do HOTFIX, o `medir` ficou sendo o único
trabalho do módulo: uma linha `ALVO ACEITO ... corrida=... mob->base=...` por
alvo aceito, em toda conta de APP. No log de dev de 26/09 foram 40.604 linhas e
16,1 MB, ou 10,8% dos bytes. Cada uma passava por 6 handlers síncronos e
entrava na conta das podas. A justificativa era alimentar "o número certo, se
um dia houver régua de novo", mas nenhuma decisão pendente consome esse dado.

O código fica, atrás do interruptor: se a régua voltar (e ela só pode voltar
como pergunta ANTES do TAB, ver acima), religue `MEDIR_A_CORRIDA` e colete.
Travado por `test_coleira_do_ponto_no_app` (removido em 06/10/2026), que força o interruptor
ligado e confere que, desligado, nada é gravado.

## 16/10/2026 — o "andar a esmo" era clique de andar NÃO OBEDECIDO

Medido com o `DIAG: CAMINHADA` (14 a 16/10): posição antes do clique, pixel,
posição no fim da espera, batalha e alvo — cerca de 1.500 cliques de trava.

| conta | chegou | aproximou | ignorado (parado) | afastou |
|---|---|---|---|---|
| conta01 | 243 | 45 | 38 | **106** |
| conta09 | 216 | 7 | 6 | 0 |
| conta08 | 195 | 13 | 6 | 0 |
| conta11 | 205 | 6 | 12 | 0 |
| conta10 | 210 | 7 | 1 | 0 |

- **A conta do minimapa está certa.** Centenas de cliques a 0°; o mesmo pixel
  (911/912, 108), na mesma posição, ora obedece, ora não. Não é escala, não é
  direção, não é câmera (o APP não grava câmera), não é loot (1 em 92), não é o
  pet bug (já estava aplicado na conta01 antes de 14/10).
- **O clique se perde em TODA conta.** Nas outras o personagem fica parado; na
  conta01, que já vem andando atrás do bando, ele SEGUE andando para fora em
  linha reta — a distância andada não depende do clique (1,4 pedidos, 8
  andados). O bot não conferia, dava TAB e lutava mais longe. O clique seguinte
  é obedecido: 69/69 recolhimentos do perímetro andaram na direção certa.
- **O motivo dentro do jogo NÃO está provado.** Não se chuta.
- **O perímetro falhava por construção.** Com raio 20 (o valor da época), um
  clique limitado anda ~17,6 (`ALCANCE_DO_MINIMAPA`) e a chegada exigia 1
  unidade: 77 recolhimentos, 1 "de volta ao ponto", 17 desistências de "parede"
  que não existia.

**Correção:** `_esperar_chegar_na_base` confere e repete
(`volta_ao_ponto.RECLICAR_A_CAMINHADA`). Distância acima da melhor vista +
`MARGEM_DE_AFASTAMENTO` (2, dobro do ruído de ±1), ou sem melhorar 1 unidade em
`SEGUNDOS_SEM_PROGRESSO` (0,6 s = pior latência medida de clique postado ~0,3 s
+ 1 unidade a 4,8 u/s, p10 de 1.069 chegadas; mediana 5,5 u/s) ⇒ reclique da
posição atual, até `RECLIQUES_POR_CAMINHADA` (3). A trava para de reclicar se a
batalha começar. O teto da trava foi de 2 s para `SEGUNDOS_PARA_CHEGAR`. A
desistência do perímetro só conta o recolhimento que NÃO encurtou o caminho.

No mesmo dia o usuário baixou `RAIO_DO_PERIMETRO` de 20 para 14 (vai virar
configuração da aba Personagem — ver `TAREFAS.md`).

**O que conferir no log:** linhas `CAMINHADA reclique`, "de volta ao ponto"
subindo, "3 recolhimentos seguidos" sumindo, e nenhum "trava: fim da espera"
mais longe que o clique.

### 18/10/2026 — a ida ao ponto da CURA também confere

O reclique de 16/10 cobriu a trava e o perímetro, mas a cura tinha espera
própria. Em 18/10 14:57:05 o clique da cura saiu a 7,1 da base, não foi
obedecido, e em 5 s a conta01 estava a **28** — a espera viu a distância subir e
não agiu. Logo depois o perímetro, já com o reclique, recolheu: 28 → 10
(trecho limitado), reclique "parado" → 5. A cura passou a usar
`volta_ao_ponto.esperar_chegar`, com o pulso do time em cada passo
(`a_cada_passo`).

25/11/2026, pedido do usuário: o raio virou configuração, o campo "Lonjura" da aba APP, logo abaixo da coordenada fixa (`app.raio_do_perimetro`, de 2 a 50, padrão 14 = o `RAIO_DO_PERIMETRO` de sempre). Porquê: cada spot pede um raio, uns mais, outros menos. No time manda o líder: o executor lê a lonjura do dono da macro (`supervisor._dono_da_macro`) a cada conferência, então mudar na tela vale sem religar, e a seguidora não vê o campo. O log do perímetro ("limite N") mostra o valor em uso.
