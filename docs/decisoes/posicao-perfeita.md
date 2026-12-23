# Posição perfeita do time — o porquê medido (29/11/2026)

Pedido do usuário: uma flag que, ligada, deixa **todo o time na mesma
coordenada X e Y, sem uma unidade para o lado**; saiu do ponto, volta pelas
regras de hoje, só que terminando exato. A flag é **só do líder** (`app.posicao_perfeita`,
`AbaApp.vue` dentro do bloco `v-if="!form.app.lider"`); seguidores e Fada leem a
do líder por `AccountSupervisor._posicao_perfeita()` (`_dono_da_macro`). Sem time
vale a da própria conta (`_dono_da_macro` devolve ela mesma; 29/11/2026, usuário).

## O que muda no código

`core/volta_ao_ponto.py`, e só ali:

- `perfeicao(ligada)` (context manager, por thread) liga o modo; o supervisor
  envolve `executor.rodar()` e a Fada envolve o `voltar_ao_ponto` dela.
- `tolerancia()` vira 0 (era `TOLERANCIA = 1`): trava de posição, perímetro, cura
  e Fada passam a querer a MESMA coordenada inteira.
- `pixel_do_clique()`: perto (`ALCANCE_DO_AJUSTE_FINO` = 4 u) e em modo perfeito,
  o clique do minimapa sai a **1 px por unidade** (o `AdjustExact` do
  FaustoBot); longe, a escala 1,7 de sempre.
- `esperar_chegar` só dá "cheguei" depois de ficar no ponto
  `PASSO_DA_CONFIRMACAO_DO_REPOUSO` (passar pelo ponto andando não conta).

O QUANDO andar continua de cada chamador (fora de batalha, fila da Fada vazia,
perímetro). O líder também confere o ponto dele com tolerância 0.

## A medição (conta11, time do APP em Holy Spirit Temple, ponto (346,1999))

Sonda `ajustar` (`live-game-test`): a conta é afastada por clique de minimapa e
um método a leva de volta; vale a posição inteira da memória.

| método | resultado |
|---|---|
| minimapa 1 px/u (`m1`) | 7/7 exatos (1 a 11 u), sempre em x.5/y.5 (centro da célula): **a mesma coordenada bruta para todos** |
| minimapa 1,7 px/u (`m17`) | 1 a 5 cliques; 1 de 8 passou do alvo e parou 1 u além (2,2 u de desvio) |
| `uiWorldMap_AutoWalk` | chega à célula em ~1 s, mas para num ponto qualquer dela (bruto 346.779/1999.686 e 346.806/1999.256) e o jogo termina o trajeto: reprovado para o ajuste fino |
| código final (`perfeita`: `mandar_andar` + `esperar_chegar`, tolerância 0) | 6/6 exatos, de 1 a 13 u, mantidos 3 s depois, bruto idêntico |

Em repouso as 5 contas do time (45 s, 225 leituras cada) **não oscilaram**: a
tolerância 1 do `volta_ao_ponto` não era necessária em repouso, e zero não vira
clique a cada leitura.

Duas rodadas ficaram paradas (342,2003) sem andar: a conta estava no meio de 16
mobs, e ali morreu (ver a lição na skill `live-game-test`). Não são falha do
método; o caminho do jogo não anda enquanto o personagem apanha/canaliza, e a
regra "não andar em batalha" continua valendo para o ajuste.

## Rodada com a flag LIGADA no time (29/11/2026, 03:07-03:10)

Líder `conta08` com `posicao_perfeita` ligada; o usuário arrastou a mão a
Fada, o líder e a `conta11` (3 a 9 u); amostras da memória a cada 0,5 s
cruzadas com o log. As três voltaram sozinhas e **exatas** ao (346,1996) e ficaram
paradas, sem passar do ponto nem andar a esmo (líder: PERÍMETRO + clique + chegada
em ~1 s; `conta11`: ~3 s, em batalha; Fada: ~9 s para 7 u).

Achado: a Fada ficou **13 s a 1 u** (346,1995) com 4 "fui arrastada… voltando"
(um clique a cada 3 s, sem reclique) e nenhum a moveu; sem batalha, sentada ou
montada. Teste do clique de 1 u (`ajustar --metodo perfeita`, 4 sentidos x 5
contas do time = 20 rodadas): **20/20** exatos em 0,25-0,36 s, 1 clique, mesmo
bruto (346.5, 1996.5) 3 s depois. Ou seja, o clique e o sentido não são o
defeito; a causa do engasgo da Fada **não está provada** (a conferência dela é
a cada 3 s sem reclique, e o jogo às vezes ignora um clique de andar).


- Teste ao vivo da flag LIGADA no bot inteiro (o teste acima exercitou as
  funções do código final na conta real, não o supervisor com a flag).
- O líder ancora no ponto inicial dele; se ele nunca andou, o bruto dele pode
  não ser x.5/y.5 (a coordenada inteira é a mesma).
