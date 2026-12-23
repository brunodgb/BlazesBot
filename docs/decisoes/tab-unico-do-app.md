# TAB único do APP — porquê (29/08/2026)

A aquisição de alvo no laço simples do APP virou **UMA função só**,
`ExecutorDeMacro._adquirir_alvo`, chamada como a ÚLTIMA coisa fora de batalha,
logo antes da linha 1 da macro. Ela decide pela memória fresca (idempotente) e
concentra os DOIS pedidos de TAB que antes eram independentes.

## O defeito que motivou

Antes havia DOIS caminhos que davam TAB sem um saber do outro:

| # | Caminho | Local | Gatilho | Tipo de TAB |
|---|---------|-------|---------|-------------|
| A | Relógio do time | `rodar()` → `_garantir_alvo(forcar=True)` | `conferir_a_parada()` — 4 s sem mudar de batalha | com verificação de id+HP |
| B | Portão da volta | `_uma_volta_simples()` → `_tab_simples()` | `_preciso_de_alvo(lutando)` | cego |

`conferir_a_parada()` rearma ao disparar (sincronia.py), mas se o flag de
batalha ainda não tinha subido na mesma volta (latência da leitura), o caminho
B apertava o segundo TAB logo embaixo. **Resultado observado em campo no modo
"copiar" (2 contas): dois TABs em fila trocando o alvo duas vezes** — é exato o
que desfaz o alvo combinado do time.

## A correção

- `rodar()` NÃO TABa mais. O relógio dos 4 s só deixa uma flag
  (`_tab_solicitado = conferir_a_parada()`); quem consome e aperta é a volta.
- `_adquirir_alvo` é a ÚNICA função que aperta TAB no laço simples. Cascata:
  1. falta alvo (`_preciso_de_alvo`): saiu de batalha / sem id / alvo vivo
     travado há 3 voltas → `_conseguir_o_tab()`;
  2. já tenho alvo VIVO confirmado (`_mesmo_alvo_verificado()`) → 0 TAB;
  3. pedido do relógio (`_tab_solicitado`) → `_conseguir_o_tab()`.
- `_conseguir_o_tab` cai em `_tab_simples()` (modo cego) quando não há funções
  de alvo injetadas, senão `_garantir_alvo(forcar=True)` (conferência de id+HP).

## Duas fronteiras que a correção teve de respeitar

1. **`_garantir_alvo` devolve `False` com DOIS significados.** `_tab_simples()`
   → `False` é "é para PARAR"; `_garantir_alvo()` → `False` é "sem mob por
   perto". **MUDOU EM 30/08/2026 (o portão de aquisição):** para a macro de
   ATAQUE do laço simples, esse `False` agora PROPAGA fechado — `_conseguir_o_tab`
   devolve `self._garantir_alvo(forcar=True)`, `_adquirir_alvo` devolve `False`,
   e a volta volta ao Core Loop sem nenhuma skill sair no vazio. O defeito era
   o `target_id == 0` com a macro disparando contra o nada. O caso de buff/pesca
   sem leitura (modo cego, `_alvo_atual is None`) continua caindo no
   `_tab_simples` e não bloqueia por falta de alvo — o contrato de "macro de
   buff/pesca não para" foi preservado exatamente aí, na escolha do caminho.
2. **O alvo vivo-travado VENCE a idempotência.** `_garantir_alvo` tem o atalho
   "alvo vivo, não mexe"; se o caso fosse roteado para `forcar=False`, o
   contador `VOLTAS_SEM_BATALHA_PARA_TROCAR = 3` nunca trocaria o mob preso no
   penhasco. Por isso o TAB por contador (id existe) usa `forcar=True`.

## O guard de idempotência (em memória, nunca disco)

`_mesmo_alvo_verificado()` compara o id do alvo atual com `_alvo_verificado`,
gravado no SUCESSO da aquisição (`_garantir_alvo`, junto ao `_ultimo_alvo_dito`).
Expira sozinho: quando o alvo muda ou morre, a leitura fresca devolve `False`.
O mob marcado como INALCANÇÁVEL não é protegido (é o que se quer largar).

## O portão de aquisição (30/08/2026) no laço simples

`_uma_volta_simples` fecha com o `if not self._adquirir_alvo(lutando)`:
o veredito propago é o portão inteiro — se a aquisição falhou (id continua 0,
ou o TAB caiu num cadáver), `False` volta e a macro nem começa. Paga
`time.sleep(ESPERA_SEM_ALVO)` antes de voltar ao Core Loop para o bloqueio não
girar CPU. Decisão tomada sem gate extra de id_antes/id_depois: `_garantir_alvo`
já relê o alvo fresco e valida vivo-e-diferente; um segundo portão por cima
reimplementaria a mesma conferência pior, e os testes mostram por quê — ele
quebraria o modo cego e o alvo vivo repetido (que por desenho não TABa).

## Não é regressão

`_tab_simples`, o guard do inalcançável, `VOLTAS_SEM_BATALHA_PARA_TROCAR = 3` e
o modo cego (sem leitura de alvo) continuam intactos. A mudança está SÓ no
caminho com alvo injetado: o `False` de `_garantir_alvo` deixou de ser engolido
quando a macro é de ataque. A cura continua entre voltas (`rodar()`), não entrou
no bloco pré-TAB.


## O TAB MUDO: 96 e 212 minutos de silêncio — 06/09/2026

Medido no log do dia, em duas contas:

```
20:25:18  APP: o TAB não trouxe mob vivo (1 salto) — só cadáver por aqui.
20:25:20  APP: 1 TAB(s) seguidos e o alvo não mudou — a tecla 'TAB' não pega.
   ...    96 minutos. Uma linha de pet feed, 16 shuffles anti-AFK, e nada mais.
```

`conta09`: 17:00:29 → 20:32:12, **3 h 32 min**. `conta08`: 20:25:20 até o
fim do log, **1 h 36 min**. Nos dois casos o bot continuou apertando TAB a cada
~2 s, sem atacar nada e **sem escrever uma linha**.

### Por que ficou mudo

Duas supressões que se somaram:

1. `_avisou_tecla_morta` fazia o aviso sair **uma vez por sessão**;
2. a linha `"o TAB não trouxe mob vivo"` é guardada por
   `if not self._tabs_sem_resposta:` — ou seja, ela cala exatamente quando o TAB
   para de responder.

Da segunda tentativa em diante, silêncio total. O log ficou cego no estado em
que ele era mais necessário.

### E o aviso acusava a coisa errada

*"A tecla 'TAB' não está pegando"* é só uma das duas causas possíveis, e a menos
provável: a outra é **não haver mob vivo ao alcance**. As duas produzem
exatamente o mesmo silêncio no `TARGET_ID` e pedem consertos opostos — trocar a
tecla não resolve spot vazio, e esperar não resolve tecla morta.

**Só a tabela de entidades separa as duas**, e é ela que entra no aviso agora
(`core/vizinhanca.py`):

- **há mob vivo por perto** ⇒ `ERROR`, dizendo quantos e a que distância está o
  mais próximo. Ou a tecla não chega ao jogo, ou eles estão fora do alcance do
  TAB — nos dois casos é defeito, e nos dois casos nada está sendo atacado.
- **nenhum mob por perto** ⇒ `WARNING` dizendo que o spot está vazio. O bot está
  certo em esperar; o que faltava era dizer isso.

O aviso passou a **rearmar a cada minuto** (`SEGUNDOS_ENTRE_AVISOS_DO_TAB_MUDO`):
um por volta afogaria o log, um por sessão esconde o defeito. Um por minuto são
~30 tentativas de TAB entre duas linhas.


## 19/10/2026 — o alvo travado em batalha sai por F1 + TAB (conta01)

Das 10:57:04 às 10:58:18 a conta01 ficou 20 voltas (~75 s) num Asura 100/100
COLADO nela, com outro mob batendo (vida 66 -> 52%). A régua de
`core/alvo_que_reseta.py` marcava o mob, a volta seguinte dava UM TAB
(`TENTATIVAS_DE_TAB = 1`), o id não mudava, o `_garantir_alvo` apagava a marca e
a régua gastava mais 6 linhas no mesmo mob.

Correção (`alvo_que_reseta.sair_do_alvo_travado`): em batalha, com o alvo
marcado, F1 e até 2 TABs — gesto do usuário; o ESC fecha janelas antes de
largar a mira. A marca só cai quando o id muda.

O QUE ISSO NÃO RESOLVE: o usuário viu que a conta só voltou a atacar depois de
clicar na janela e usar uma skill na mão — as teclas saíam (nenhum
`MENSAGEM BLOQUEADA`) e o jogo não reagia. Nos logs desde 13/10, o clique da
Trava de posição no minimapa vem antes dos episódios longos de "TAB sem
resposta, HÁ mob" (38-443 s). Seguido de teclado mudo em 20 s: 1% quando o
personagem andou (5071 cliques), 7% quando não andou (591) e 14% quando
precisou de reclique (125). Correlação, não prova: o código de clique não foi
mexido.


## 19/10/2026 — o teclado mudo em batalha tinha só uma prova

O detector (`core/teclado_mudo.py`) só age com DUAS teclas independentes sem
efeito: o TAB não troca o alvo E a bolsa não abre. A bolsa só é testada na
limpeza, que não roda em batalha — com um mob batendo, o detector ficava cego.
Foi a conta01 em 19/10 10:57 (94 s, só voltou com o usuário clicando na janela)
e em 18/10 02:59 (7 min, até morrer). Quando a prova chegava, ele resolvia: em
16/10 00:01 e 00:06 o ESC devolveu o controle em 1 s.

Segunda prova em batalha (`TecladoMudo.macro_sem_efeito`): a régua de
`core/alvo_que_reseta.py` disparar — 6 linhas da macro sem a vida do alvo
baixar. O ESC sai com os mesmos 30 s; `tab_respondeu` zera a prova, então o mob
que reseta com as teclas vivas (o TAB troca) não dispara nada. Clique na barra
de skills foi descartado pelo usuário: cada um configura a barra diferente.

## 23/10/2026 — alvo sem dados não é cadáver

Em 23/10, das 18:38:53 às 18:44:22, a conta01 pulou ~15 vezes um mob que o TAB
selecionava (o id trocava) mas que a memória não achava (`alvo_atual()` = `None`:
sem vida nem nome). `_alvo_aceitavel(None)` recusava, o log dizia "o TAB não
trouxe mob vivo — só cadáver por aqui", o TAB seguinte pegava outro Asura
100/100 e o mob sem dados continuava batendo: vida de 72% a 8%, salva só porque
o bando acabou às 18:44:40.

Decisão do usuário: id novo ≠ 0 sem dados é mob válido; roda a macro até o fim
e só então troca (ou se o id virar 0). Interruptor
`executor.ACEITAR_ALVO_SEM_DADOS`. Cadáver que pisca `None` volta a ler `hp == 0`
e a conferência por linha corta a volta — custo máximo de uma volta.

## "TAB sem resposta com mob por perto": falha isolada, não teclado mudo (16/11/2026)

O diagnóstico novo apontou `core/teclado_mudo.py:334` como o defeito mais
repetido do APP (261 em 15/11). Medido nos logs de 15-16/11 (4 contas, ~63 mil
aquisições de alvo depois de uma morte):
- os 301 avisos foram TODOS de "1 TAB sem resposta" -- nenhum chegou a 2;
- 0,4% das aquisições depois de matar um alvo (igual nas 4 contas); 0% de 01h a
  12h de 16/11 e 1-1,8% das 13h às 21h de 15/11, quando outro programa (o
  MoonSweepers) ocupava 60% da GPU e os clientes caíam a 7-22 quadros/s;
- o mob mais perto estava a 0-24 u (dentro do alcance do TAB): não é alcance;
- em 135 casos o id trocou DEPOIS do teto de 0,35 s
  (`SEGUNDOS_PARA_O_ALVO_APARECER`): a macro bateu sem novo TAB, então o TAB
  chegou atrasado; nos 166 restantes o TAB seguinte pegou ~1 s depois.

Custo real: ~1 s a cada ~250 alvos. O problema era o ALARME: cada falha
isolada saía como ERRO "NADA está sendo atacado". Agora o aviso só sai do 2º
TAB seguido sem resposta (`teclado_mudo.TABS_SEM_RESPOSTA_PARA_AVISAR`), que é
o padrão do teclado mudo de verdade (06/09: 96 min parado). O teto de 0,35 s
não mudou: os atrasos vêm do cliente lento pela GPU de outro programa; medir em
QUADROS (o contador do gate) em vez de segundos é o próximo passo, se voltar.

