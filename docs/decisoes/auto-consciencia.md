# Auto-consciência operacional: diagnóstico para IA e decisão adaptativa

Documento de ponta a ponta, escrito ANTES do código (pedido do usuário,
16/11/2026: "documente tudo primeiro, toda a ideia de execução, de ponta a
ponta"). Quem continuar esta frente começa pela seção 0.

## 0. Estado e como continuar

Marque aqui ao terminar cada fase (o detalhe de cada uma está na seção 10).

- [x] F0. Levantamento do que já existe, linha de base medida e este documento
- [x] F1. `core/diagnostico_ia.py` (captura, anti-flood, laço improdutivo, estado, cadeia) ligado no `setup_logging` (`a1d477b`; custo medido: ~500 ns por registro sem evento)
- [x] F2. `tools/relatorio_ia.py` (relatório ranqueado; modo retroativo para logs antigos e de amigos) (`cd8490d`; conferido no log de 15/11 e no `logBob`, seção 15)
- [x] F3. `core/estrategias.py` (disjuntor + médias por conta) e os três primeiros pontos de uso (`846eb36`; suíte inteira verde, 1.403 testes)
- [x] F4. Council sobre o desenho (seção 14). Revisão adversarial do código (seção 16): duas lentes e um cético; 7 + 5 achados confirmados e corrigidos (`0b5403b`, `28eea52`, `69e6cb8`); 9 derrubados (já corrigidos ou decisão registrada)
- [x] F5. Regras em `docs/INVARIANTES.md` e roteiro em `docs/TESTING.md` (`5a4b72c`); memória da IA; os três pontos de erro mais repetidos sem dono classificados na origem (`e5bca18`); `bot/fada.py` mandado à sessão C. A migração do `data/autowalk_suspenso.json` fica para quando a sessão B mexer na volta
- [x] F6. Validação ao vivo (seção 16). CÓDIGO ATUAL (reaberto às 14:04:26 de 16/11, com `69e6cb8`, `e5bca18`, `afd781d` e a marca da fada `de4e772`), 11 min: 10 eventos completos, todos com estado e cadeia; 2 resumos saídos SEM chave nova; `DESYNC_MEMORIA` vindo da marca na origem (`core/teclado_mudo.py:334`, 4 contas do APP); estratégias: conta01 venda 1/1, conta02 loot 37/37 e diálogo 15/15; log de dev 273 linhas/min; entrada 18,6 pedidos/s. Antes, VALIDADO NO `28eea52` (reaberto às 13:13:40 de 16/11); em 13 min, 7 eventos completos (todos com estado e cadeia) e 2 resumos; `data/estrategias/conta02.json` com loot 7/7 e diálogo 2/2; log de dev 265 -> 261 linhas/min (sem regressão); entrada 19,1 pedidos/s (antes 16,6-17,2). FALTA validar ao vivo o código atual: `69e6cb8` (o `_evento` em duas travas), `e5bca18` (categorias na origem), a venda incompleta com progresso não suspender e a marca da fada (sessão C), numa reabertura só, com `conferir_f6.py`: resumos em ~6 min sem chave nova, linhas/min do log de dev e pedidos/s da entrada iguais, e as categorias novas aparecendo

Arquivos desta frente (sessão A): `blazesbot/core/diagnostico_ia.py`,
`blazesbot/core/estrategias.py`, `blazesbot/tools/relatorio_ia.py`, os dois
arquivos de teste de contrato (a escrever na F1 e na F3; ainda não existem),
este documento.
Toca também, de leve: `main.py` (`setup_logging`), `bot/context.py` (fonte de
estado), `bot/venda_pela_memoria.py`, `core/loot_do_boss.py`,
`bot/dialogo_pela_memoria.py`.

## 1. O pedido

O usuário colou um roteiro de engenharia ("Auto-Consciência Operacional,
Decisão Adaptativa e Telemetria Orientada a IA") e ordenou: "veja tudo o que
faz sentido para nosso bot e execute, é importante que isso seja friamente
analisado e executado com muito cuidado". O roteiro pede três coisas:

1. **Inteligência adaptativa em tempo de execução**: o bot mede sucesso e
   tempo das próprias ações, ajusta prioridades e abandona estratégia que
   falha repetidamente. Só por dados; o bot nunca reescreve os próprios `.py`.
2. **Log semântico para IA**: toda falha, laço improdutivo e gargalo gravado
   com a localização exata no código (`arquivo:linha:função`), o estado da
   conta no instante e a classificação do problema, sem inundar o disco.
3. **Consolidador**: um relatório ranqueado dos maiores ofensores, dizendo
   quais arquivos a IA deve abrir na próxima sessão.

## 2. O que já existe (não se duplica: REUSO PRIMÁRIO)

Levantado no código em 16/11/2026. Boa parte do roteiro já está de pé; o que
falta é a camada que JUNTA e CLASSIFICA.

| peça existente | o que já entrega | o que falta para o pedido |
|---|---|---|
| `core/log_json.py` + `core/logmodo.py` | `logs/dev/blazes-dev.jsonl`: todo registro com `ts`, `nivel`, `conta`, `id_run`, `fase`, `msg`, `arquivo`, `linha`, `funcao`, `thread`, exceção | é o log BRUTO: 390 mil linhas por dia; a IA garimpa à mão. Sem estado da conta, sem classificação, sem agrupamento |
| `core/cronometro.py` + `core/espera.py` | toda `espera.ate(o_que=...)` e todo `@cronometrar` somam em memória e despejam a cada 30 s em `logs/latencia/latencia.jsonl` (n, mín, média, máx, total) e os desfechos (confirmado, teto, voltas, não sei) | o gargalo de tempo JÁ é medido; falta ranquear, achar o ponto do código de cada nome e apontar teto que estoura ou que sobra |
| `core/relatorio_de_latencia.py` | relatório texto das latências | não cruza com falhas nem aponta arquivo |
| `core/quedas.CapturaDeLog` | as últimas 20 linhas de log de cada conta, em memória | serve de "últimas ações" do estado; só reusar |
| `core/log_limitado.ArquivoDeLogLimitado` | arquivo com teto de linhas, poda e arquivo morto por dia (3 dias) | é o gravador do arquivo novo; só reusar |
| `core/aprendiz_de_rotas.py`, `bot/barras_do_time.py`, `bot/retorno_ao_spot.py` (`data/autowalk_suspenso.json`), poção vazia lembrada 30 min, `bot/teto_do_dialogo.py` | decisões adaptativas JÁ feitas, cada uma à mão: rota aprendida, barras por time, AutoWalk suspenso por 2 h depois de falhar, teto de diálogo adaptativo | cada uma tem o seu arquivo e a sua regra; falta a peça comum "esta estratégia está falhando nesta conta: pule-a por um tempo e avise" |
| `tools/verificar_rodada.py` | conferência de uma rodada no log | não ranqueia ofensores |

Conclusão fria: **não se constrói um sistema de telemetria novo**. Constrói-se
(a) um filtro que transforma o log bruto em poucos EVENTOS classificados e
agrupados, (b) um relatório que cruza esses eventos com a latência que já
existe, e (c) uma peça pequena de estratégia por conta.

## 3. Linha de base medida (log de 15/11/2026, 10 contas, 24 h)

Script: `scratchpad/gate/base_de_avisos.py` (sessão A).

- 389.909 registros: 350.154 INFO, 36.980 DEBUG, 2.330 WARNING, 445 ERROR.
- Os 2.775 WARNING/ERROR saem de apenas **74 pontos de código**. Os 15 maiores
  respondem pela maioria (ex.: `bot/login_avisos.py:297` 711 vezes,
  `core/teclado_mudo.py:334` 261, `bot/bc/localizacao.py:380` 165).
- **Laço improdutivo é visível no próprio log**: linhas por segundo da mesma
  conta no mesmo ponto de código. Pico legítimo do dia: 35/s
  (`core/inputs.py:444`) e 20/s (`core/fps_do_cliente.py:311/315`, dez
  clientes na reabertura). Os dois defeitos do dia: **1.274/s**
  (`bot/navegacao.py:1589`, laço sem espera, corrigido em `60acfd5`) e
  **952 a 1.275/s** (`bot/hh/combate.py:97/105`, corrigido em `9dc2771`).
  Entre 35 e 952 não há nada: o corte em 100 linhas/s separa os dois mundos.
- Medir custa pouco e já foi medido: `cronometro.anotar` soma +298 ns por
  chamada (`core/cronometro.py`, 07/09/2026).

## 4. O que entra, o que NÃO entra, e por quê

| item do roteiro | decisão | porquê |
|---|---|---|
| Log para IA com `arquivo:linha:função` | ENTRA, capturando o que o `logging` já traz | o `LogRecord` já carrega arquivo, linha e função sem custo novo; nenhum dos 74 pontos precisa ser reescrito |
| `inspect` para a pilha | ENTRA só no instante de GRAVAR um evento (raro), por `sys._getframe`, nunca por registro | `inspect.stack()` custa centenas de microssegundos; por registro seria o defeito que o `cronometro` documenta |
| Anti-flood | ENTRA: 1 linha na primeira ocorrência + 1 linha de resumo por janela | regra que já custou caro: 531 mil linhas em 48 min (06/09/2026) |
| Detector de laço improdutivo | ENTRA, automático, pela taxa de linhas por ponto de código | teria apontado os dois defeitos de 15/11 no segundo em que nasceram |
| Gargalo de tempo | ENTRA no RELATÓRIO, lendo `logs/latencia/` | o dado já existe; instrumentar de novo seria duplicar o `cronometro` |
| Estado da conta no evento | ENTRA, lido só quando um evento é gravado | leitura de memória por registro seria custo no caminho quente |
| Relatório ranqueado | ENTRA, sob demanda (`python -m blazesbot.tools.relatorio_ia`), com modo retroativo | a IA roda quando abre a sessão; e os logs antigos e os de amigos (`logBob`, `logZe`, `logFausto`) passam a ser lidos do mesmo jeito |
| Abandonar estratégia que falha | ENTRA como DISJUNTOR por conta, com nova tentativa sozinha | é o que `autowalk_suspenso.json` já faz à mão para um caso |
| Reordenar métodos pelo mais rápido | **NÃO ENTRA agora** | onde há dois métodos a ordem é REGRA (`MEMÓRIA PRIMEIRO`); não há hoje nenhum ponto com ordem livre. Entra quando existir um consumidor |
| Auto-ajuste de teto/timeouts | **NÃO ENTRA**; vira recomendação no relatório | "Número novo precisa de MEDIÇÃO" e o `docs/TEMPOS.md` é contrato gerado do código: teto que muda sozinho faria o índice mentir. O relatório aponta o teto que estoura e o que sobra; quem muda é a IA, com a medição na mão |
| Bot reescrever os próprios `.py` | **PROIBIDO** (lei do roteiro, mantida) | corrupção de sintaxe em produção |
| Nomes em inglês (`adaptive_memory.json`, `ai_diagnostics.jsonl`, chaves `timestamp`, `account`) | TROCADOS por PT-BR, iguais aos do log de dev | um leitor só para os dois arquivos; convenção do projeto. Tabela de equivalência na seção 6 |
| Arquivo único de memória adaptativa | TROCADO por um arquivo por conta | isolamento entre contas sem trava compartilhada |

## 5. Arquitetura

```
                       (já existe)                         (novo)
 conta (thread) ──log──▶ logger "blazes" ──▶ LogJsonHandler ─▶ logs/dev/blazes-dev.jsonl
        │                     │
        │                     └──▶ core/diagnostico_ia.Captura ──▶ logs/ia/diagnostico.jsonl
        │                              ▲   (filtra, classifica,        (poucas linhas,
        │                              │    agrupa, anexa estado)       com teto e arquivo morto)
        │        fonte de estado ──────┘
        │        (BotContext registra: vida, posição, lugar, alvo...)
        │
        ├─espera.ate / @cronometrar ─▶ core/cronometro ─▶ logs/latencia/latencia.jsonl  (já existe)
        │
        └─ponto com método primário e reserva ─▶ core/estrategias (por conta)
                 vale(chave)? / resultado(chave, ok, s)      └▶ data/estrategias/<login>.json
                                                              └▶ evento no diagnostico_ia ao suspender

 IA ou usuário ─▶ python -m blazesbot.tools.relatorio_ia ─▶ logs/ia/RELATORIO.md
                    lê: logs/ia/, logs/latencia/, data/estrategias/, e o fonte (AST)
```

Camadas (lei 3 do roteiro, e `tests/test_ecossistemas.py`):
`core/diagnostico_ia.py` e `core/estrategias.py` não importam `bot/`. Os
ecossistemas só emitem (logando, como já fazem) e consultam (`vale`). O
relatório mora em `tools/` porque lê tudo e não roda dentro do bot.

## 6. Pilar A: o diagnóstico para IA (`core/diagnostico_ia.py`)

Interruptor: `DIAGNOSTICO_PARA_IA = not sys.frozen` (False = o handler nem é
anexado). Desde 23/11/2026 liga só no código-fonte (ambiente de teste); no
`.exe` dos amigos fica desligado, a pedido do usuário. Antes disso ligava nos
dois: a pasta `logBob\21-11-26 18-25\ia` tem só as linhas de sessão.

### 6.1 De onde vem um evento

1. **Captura automática**: um `logging.Handler` no logger `blazes` (anexado no
   `main.setup_logging`, em dev E em prod). Todo registro WARNING ou acima
   vira candidato a evento, com o que o `LogRecord` já traz.
2. **Marca no ponto de origem**: qualquer chamada de log pode classificar a
   si mesma, em qualquer nível, sem importar nada:
   `log.info("...", extra={"ia": "DESYNC_MEMORIA", "dica": "esperado X, veio Y"})`.
   `extra={"discriminador": "<id>"}` separa fatos diferentes do MESMO ponto
   (ex.: um NPC por janela) que o anti-flood juntaria (21/11/2026).
3. **Rajada**: todo registro (qualquer nível) conta por (conta, arquivo,
   linha) no segundo corrente. Passou de `LINHAS_POR_SEGUNDO_QUE_E_LACO`
   (100, corte medido na seção 3): evento `LOOP_IMPRODUTIVO` apontando o ponto.
4. **Chamada direta**, para quem não está logando:
   `diagnostico_ia.anotar(categoria, dica, conta=..., dados=...)`; a
   localização é a de quem chamou (`sys._getframe`).

### 6.2 Categorias e severidade

Categorias do roteiro, mantidas: `ERRO_LOGICA`, `GARGALO_TEMPO`,
`DESYNC_MEMORIA`, `LOOP_IMPRODUTIVO`, `OPORTUNIDADE_MELHORIA`. Mais uma, para
não mentir: `AVISO` = WARNING ainda sem classificação no ponto de origem.
Padrão sem marca: ERROR/CRITICAL/exceção = `ERRO_LOGICA`; WARNING = `AVISO`.
Severidade: `erro`, `aviso`, `info`.

### 6.3 Formato da linha (JSONL, uma por evento)

```json
{"v": 1, "ts": "2026-11-16 00:23:56.473", "conta": "conta09", "ecossistema": "app", "ponto": "9f3a1c20be",
 "severidade": "erro", "categoria": "LOOP_IMPRODUTIVO", "origem": "log",
 "codigo": {"arquivo": "blazesbot/bot/app/executor.py", "linha": 1234,
            "funcao": "ExecutorDeMacro._recolher",
            "cadeia": ["bot/app/executor.py:2725:ExecutorDeMacro.uma_volta"]},
 "msg": "APP: PERÍMETRO — 3 recolhimentos seguidos sem chegar ao ponto...",
 "modelo": "APP: PERÍMETRO — %s recolhimentos seguidos sem chegar ao ponto...",
 "dica": "esperado: chegar ao ponto em até 3 recolhimentos; observado: não chegou",
 "estado": {"fase": "...", "id_run": "...", "viva": true, "vida_pct": 43,
            "posicao": [-123, 1109], "em_batalha": true, "bolsa": 31,
            "montado": false, "alvo": {"id": 290664378, "nome": "Yellow Robe Monster", "hp_pct": 100},
            "ultimas": ["00:23:53 [INFO] DIAG: CAMINHADA reclique 3 ...", "..."]},
 "repeticoes": 1}
```

Linha de resumo (fecha uma janela): mesma chave, `"origem": "repeticao"`,
`repeticoes` = quantas ocorreram na janela DEPOIS da 1ª (total = 1 + isto),
`desde`/`ate`, sem `estado`.

`estado.alvo` sai completo só se o ponteiro do alvo já guardado ainda vale;
alvo trocado vira só `{"id": ...}`, porque varrer as entidades de dentro do
handler de log custa a varredura e mexe no cache da thread do bot (21/11/2026).

Falha do próprio diagnóstico: a 1ª do processo vira uma linha
`"origem": "falha_interna"` (categoria `ERRO_LOGICA`, ponto `diagnostico-ia`,
com o traceback); as seguintes só contam (21/11/2026).

Equivalência com o roteiro: `timestamp`=`ts`, `account`=`conta`,
`ecosystem`=`ecossistema`, `severity`=`severidade`, `category`=`categoria`,
`code_location`=`codigo` (`file`=`arquivo`, `line`=`linha`,
`function`=`funcao`, `call_chain`=`cadeia`), `state_snapshot`=`estado`,
`ai_hint`=`dica`.

- `v`: versão do formato (1). `ponto`: identidade ESTÁVEL do ponto de código
  (resumo de arquivo + função + modelo), para o relatório agrupar o mesmo
  ponto entre versões do bot em que a LINHA mudou (amigos rodam versões
  diferentes). Entraram pela segunda opinião (seção 14).
- Ao ser ligado, o handler grava uma linha `"origem": "sessao"` com a versão
  do bot (`atualizador.versao_local()`, ou "fonte") e a hora: é contra ela que
  `arquivo:linha` faz sentido.
- `ecossistema` sai do CAMINHO do arquivo (`bot/bc/`, `bot/hh/`, `bot/app/`,
  `bot/pcp/`, `bot/hollow/`, `core/`, senão `bot`): onde o código mora. O que
  a conta rodava está em `estado.fase` (do `logmodo`).
- `modelo` é o texto do log ANTES de trocar os `%s`: é o que agrupa
  ocorrências com números diferentes.
- `funcao` usa o nome qualificado (`Classe.metodo`) quando o quadro está à mão.
- `cadeia`: até 6 quadros do projeto acima do ponto, só ao gravar.

### 6.4 Anti-flood

Chave: (conta, arquivo, linha, categoria). Primeira ocorrência: grava a linha
completa. Dentro de `JANELA_DA_REPETICAO` (300 s): só soma. Ao fechar a
janela com soma maior que zero: UMA linha de resumo. Pior caso de um ponto em
laço por 24 h: 1 + 288 linhas, em vez de centenas de milhares.

A janela fecha de forma preguiçosa (na ocorrência seguinte de qualquer evento,
no máximo a cada 60 s, e no encerramento do processo): sem thread nova.

### 6.5 Estado da conta

`diagnostico_ia.fonte_de_estado(conta, memoria)` registra o `Memory` da conta
(uma linha no `BotContext`, ao nascer; referência fraca, some sozinha com a
sessão). O estado é lido pelo próprio `core` (vida, posição, em batalha,
montado, alvo, bolsa), só quando um evento é GRAVADO (primeira ocorrência da
janela): memória, nunca tela, **nunca o ClientGate nem trava do bot** (quem
loga pode estar segurando uma), e qualquer exceção vira
`"estado": {"erro": "..."}`. `fase` e `id_run` vêm do `logmodo`. "Últimas
ações" = as últimas 8 linhas que `quedas.CapturaDeLog` já guarda.

### 6.6 Disco e custo

- Arquivo: `logs/ia/diagnostico.jsonl`, por `ArquivoDeLogLimitado` (teto de
  linhas, folga igual ao teto, arquivo morto por dia em `logs/ia/arquivo/`,
  apagado depois de `DIAS_DE_ARQUIVO_MORTO`). Com o anti-flood, 74 pontos e 10
  contas dão no pior dia algumas milhares de linhas.
- Escrita síncrona, de propósito: a linha tem de existir se o processo cair
  logo depois (fila em memória perderia justamente o evento do travamento). O
  volume é limitado pelo anti-flood, não pela boa vontade de quem loga.
- Custo por registro que NÃO vira evento (99,3% deles): uma busca em
  dicionário e uma soma. Meta: menos de 5 µs (a medir na F1; o orçamento do
  roteiro é 1 ms). Custo por evento gravado: leitura do estado + `json.dumps`
  + escrita, limitado a 1 por chave por janela.
- Handler nunca derruba quem loga (`try/except` total, como `CapturaDeLog`), e
  não reentra (registro emitido de dentro da fonte de estado é ignorado).
- **Disciplina de trava** (segunda opinião, seção 14): a trava larga do
  `logging.Handler` fica desligada; a contagem e a decisão "é a primeira da
  janela?" correm sob uma trava própria e curta; a leitura do estado e a
  escrita em disco acontecem FORA dela. Dez contas logando ao mesmo tempo não
  esperam a leitura de memória nem o disco umas das outras.
- Um processo só grava (`core/instancia_unica`); as contas são threads e o
  handler serializa pela trava dele. A sonda da `live-game-test` não chama o
  `setup_logging`, então não escreve neste arquivo.

## 7. Pilar B: o relatório (`tools/relatorio_ia.py`)

`python -m blazesbot.tools.relatorio_ia [--desde "AAAA-MM-DD HH:MM"] [--pasta <pasta de logs>] [--retroativo]`
Grava `logs/ia/RELATORIO.md` (ou na pasta dada) e imprime o resumo.

Seções, nesta ordem:
1. **Arquivos a abrir primeiro**: por arquivo, a soma ponderada dos eventos
   (erro 10, laço 10, dessincronia 5, aviso 1, vezes as ocorrências, com teto
   por ponto para um flood não esconder o resto).
2. **Ofensores por ponto de código**: categoria, `arquivo:linha função`,
   ocorrências, contas afetadas, primeira e última vez, exemplo de mensagem,
   dica, e o estado do primeiro evento.
3. **Laços improdutivos**: ponto, pico de linhas por segundo, duração.
4. **Gargalos de tempo**, de `logs/latencia/`: esperas por tempo total; esperas
   que estouram o teto (fração de desfecho "teto"); esperas com teto folgado
   (máximo muito abaixo do teto: candidata a `OPORTUNIDADE_MELHORIA`). O
   ponto de código de cada nome sai de uma varredura do fonte (AST: literal de
   `o_que=`, `@cronometrar("...")`, `cronometro("...")`), sem custo em execução.
5. **Estratégias por conta**, de `data/estrategias/`: taxa de sucesso, tempo
   médio, suspensas agora.

`--retroativo`: sem `logs/ia/` (logs de antes desta frente, ou de um amigo),
monta os eventos a partir de `dev/blazes-dev.jsonl` e do arquivo morto com as
mesmas regras (WARNING/ERROR por ponto, rajada por segundo). Sem estado nem
cadeia, mas com o ranking e os arquivos.

## 8. Pilar C: estratégias por conta (`core/estrategias.py`)

Interruptor: `ESTRATEGIAS_ADAPTATIVAS = True` (False = `vale` sempre diz sim;
as médias seguem sendo anotadas).

Para pontos que têm **método primário e reserva** e uma decisão rara (segundos
a minutos entre uma e outra; nunca dentro de laço quente).

```python
est = estrategias.da_conta(login)
if est.vale("venda.pela_memoria"):          # disjuntor fechado, ou hora de re-tentar
    vendidos = vender_pela_memoria(...)
    est.resultado("venda.pela_memoria", ok=vendidos is not None, segundos=gasto)
if vendidos is None:
    vendidos = vender_pelos_cliques(...)    # a reserva de sempre
```

Por chave, por conta: tentativas, falhas seguidas, média móvel do sucesso e do
tempo (`PESO_DA_AMOSTRA_NOVA = 0,2`), suspensa até quando.

- `FALHAS_PARA_SUSPENDER = 3` falhas seguidas: a chave fica suspensa por
  `SUSPENSAO_INICIAL` (30 min). Vencido o prazo, `vale` devolve sim UMA vez
  (tentativa de prova): deu certo, zera; falhou, suspende de novo pelo dobro,
  até `SUSPENSAO_MAXIMA` (2 h).
- Ao suspender, grava um evento no `diagnostico_ia` (categoria dada por quem
  usa; padrão `OPORTUNIDADE_MELHORIA`) com o ponto de código que chamou.
- Os números são POLÍTICA de operação, não medição do jogo, e seguem os que o
  código já usa à mão: "3 vezes seguidas" (venda, perímetro), 30 min (poção
  vazia), 2 h (AutoWalk). Vão para o `docs/TEMPOS.md` como todo tempo.
- Persistência: `data/estrategias/<login>.json`, escrita atômica
  (`.tmp` + `os.replace`), só quando o estado muda de suspensão ou no máximo a
  cada 30 s, e no encerramento. Um arquivo por conta: nenhuma conta espera a
  outra. Arquivo ilegível = começa vazio; nunca levanta.

Primeiros pontos de uso (área da sessão A):
| chave | onde | primário | reserva |
|---|---|---|---|
| `venda.pela_memoria` | `bot/venda_pela_memoria.py` | venda pelo ClientGate | cliques |
| `loot.pela_memoria` | `core/loot_do_boss.py` | loot pelo ClientGate | cliques no cadáver |
| `dialogo.pelo_interact` | `bot/dialogo_pela_memoria.py` | interact pelo ClientGate | clique no NPC |

Depois (ordens às sessões B e C na F5): `app.volta.autowalk` no lugar do
`data/autowalk_suspenso.json` (duplicata a promover), o revive pela Fada, a
leitura do boss pela memória na BC (o caso do Bob: teria aparecido como
"0% de sucesso nesta conta" em vez de sete runs presas).

O que a peça NÃO faz: não muda teto, não muda tecla, não reordena métodos,
não escolhe waypoint. Só responde "vale tentar o primário agora?".

## 9. Regras que esta frente cria (vão para `docs/INVARIANTES.md` na F5)

1. O bot nunca reescreve os próprios `.py`. Adaptação é dado em
   `data/estrategias/`; mudança de código é da IA, guiada pelo relatório.
2. `core/diagnostico_ia.py` e `core/estrategias.py` não importam `bot/`.
3. Handler de diagnóstico nunca levanta e nunca lê tela.
4. Evento repetido não vira linha repetida: 1 + resumo por janela.
5. Estratégia suspensa não é estratégia apagada: a primária volta a ser
   tentada sozinha. `MEMÓRIA PRIMEIRO` continua valendo.
6. Teto e cadência não mudam sozinhos: o relatório recomenda, a IA mede e muda.
7. Chave de estratégia só em decisão rara; nunca em laço de combate ou de
   navegação.

## 10. Plano de execução (cada passo com a sua conferência)

| fase | o que | conferência (critério de pronto) |
|---|---|---|
| F1 | `core/diagnostico_ia.py`; anexar no `setup_logging`; `BotContext` registra e remove a fonte de estado | testes de contrato: 10.000 registros iguais dão no máximo 2 linhas; handler não levanta com fonte de estado que explode; contas não se misturam. `python -m blazesbot.core.diagnostico_ia` mede o custo por registro (meta menor que 5 µs). `tests/test_ecossistemas.py` verde |
| F2 | `tools/relatorio_ia.py` com `--retroativo` | rodado no log de 15/11: `bot/navegacao.py:1589` e `bot/hh/combate.py:97/105` aparecem como `LOOP_IMPRODUTIVO` no topo. Rodado em `D:\Versoes do Bot\logBob\15-11-26 18-30`: aponta a guarda do boss cega da BC |
| F3 | `core/estrategias.py` + os três pontos de uso | testes de contrato: suspende na 3ª falha seguida, re-tenta depois do prazo, dobra até o teto, arquivos por conta separados, arquivo corrompido não levanta. Ao vivo: a venda e o loot seguem iguais (log "CONFIRMADA", bolsa) e o arquivo da conta ganha as chaves |
| F4 | council sobre este desenho; revisão adversarial do diff (concorrência, regras do projeto, custo) | achados CRÍTICOS e ALTOS corrigidos; o que for recusado fica anotado aqui com o motivo |
| F5 | ordens às sessões B e C para marcar os pontos quentes delas (`extra={"ia": ...}`) e migrar o AutoWalk; `docs/INVARIANTES.md`, `docs/TESTING.md`, índices gerados, memória da IA | portão verde; `docs/TEMPOS.md` e `docs/INTERRUPTORES.md` regenerados |
| F6 | reabrir o bot (com o "pode" de B e C) e medir | seção 11 |

Cada fase é um commit (ou mais, um assunto por commit), com pathspec.

## 11. Validação (QA)

- **Caminho feliz, diagnóstico**: depois de reabrir, `logs/ia/diagnostico.jsonl`
  existe; um WARNING conhecido (ex.: `Não conseguiu montar em 6s`) aparece uma
  vez com `codigo.arquivo`/`linha`/`funcao`/`cadeia` e `estado` preenchido, e
  as repetições viram linha de resumo.
- **Caminho feliz, adaptação**: teste que força três falhas seguidas da chave:
  a quarta consulta devolve "não vale", o evento sai no diagnóstico com o
  ponto de código, e depois do prazo a tentativa de prova acontece.
- **Extremo, várias contas**: 10 contas (threads) gravando: nenhuma linha
  truncada ou intercalada (cada linha é JSON válido); contagem de eventos por
  conta bate com os WARNING/ERROR do log de dev no mesmo período, descontado
  o agrupamento.
- **Extremo, flood**: o defeito de 15/11 reproduzido em teste (1.200 linhas em
  1 s do mesmo ponto) gera um evento `LOOP_IMPRODUTIVO` e nenhum arquivo cresce
  além de 2 linhas por janela.
- **Regressão**: `logs/dev/blazes-dev.jsonl` continua sendo escrito igual
  (mesmo número de linhas por minuto antes e depois); custo por registro
  medido; `entrada/MEDIÇÃO` da HH com os mesmos pedidos por segundo de antes
  (é o laço mais sensível a custo por volta).

## 12. Riscos e limites conhecidos

- **Classificação inicial é grossa**: quase tudo nasce `AVISO`. O valor cresce
  conforme os pontos quentes ganham `extra={"ia": ...}` e `dica` (F5 e depois).
- **WARNING operacional não é defeito** (ex.: "SOCORRO, bebi poção"): aparece
  no ranking por volume. O peso baixo de `AVISO` e o teto por ponto evitam que
  esconda erro; pontos que só fazem ruído podem ser rebaixados para INFO.
- **Rajada legítima**: 10 clientes logando a mesma linha no mesmo segundo com
  conta vazia (20/s medido). O corte em 100/s tem folga de 2,8 vezes sobre o
  maior pico legítimo (35/s); se um ponto legítimo passar disso, o remédio é
  nele (logar uma vez), não no corte.
- **Estado lido fora da thread da conta**: vigias (zelador, sentinela) logam
  com o logger da conta; a leitura de memória é a mesma que eles já fazem.
- **Resumo pendente**: se nenhum evento novo chegar, a janela aberta só fecha
  no encerramento; queda brusca do processo perde a CONTAGEM da última janela
  (não o evento, que já foi gravado na primeira ocorrência).
- **Disco**: `logs/ia/` com teto de linhas e 3 dias de arquivo morto;
  `data/estrategias/` é um arquivo pequeno por conta, sem histórico.
- **Estratégia suspensa por causa passageira** (servidor instável): fica até 30
  min na reserva. A reserva é o caminho que valia antes do primário existir.
- **O relatório ranqueia, não conserta**: a correção continua sendo de uma
  sessão de IA com o código aberto, pelas regras de sempre (medir, commit por
  assunto, validar ao vivo).

## 14. Segunda opinião (council, 16/11/2026, antes do código)

Pergunta e respostas inteiras: `.claude/council-cache/council-1794800959.md`.
Responderam dois provedores (cohere/north-mini-code e nvidia/nemotron); o
codex e um terceiro falharam. Resposta é insumo, não veredito.

**Aceito e incorporado:**
- Tabela de repetição e contadores protegidos por trava explícita; duas
  threads não podem ver "primeira ocorrência" ao mesmo tempo (seção 6.6).
- Ler estado e gravar em disco fora da trava do handler (seção 6.6); a fonte
  de estado não toca em trava do bot nem no ClientGate (seção 6.5).
- Versão do formato (`v`) e a versão do bot numa linha de sessão (seção 6.3).
- Identidade estável do ponto (`ponto`), que não depende do número da linha.
- O evento de laço leva a taxa medida (`linhas_no_segundo`).
- `os.replace` pode falhar no Windows com o arquivo aberto por outro leitor
  (antivírus): a gravação da estratégia tolera e tenta de novo depois.

**Recusado, com o motivo:**
- *Fila + thread de escrita (`QueueHandler`)*: o evento mais valioso é o que
  antecede um travamento ou fechamento do processo, e a fila em memória o
  perderia. O volume já é limitado pelo anti-flood, e as contas já escrevem
  três logs de forma síncrona a cada registro; este grava poucas linhas por dia.
- *Limiar adaptativo (média móvel) para o laço*: um laço que persiste vira a
  própria média e deixa de ser visto, que é a pior falha de um detector de
  laço. O corte absoluto tem folga medida (35/s legítimo contra 952/s).
- *Exigir duas janelas seguidas acima do corte*: o episódio medido de 15/11
  durou 0,25 s (202 linhas); a exigência o perderia.
- *Sorteio (jitter) no prazo do disjuntor e N provas para religar*: são dez
  contas num jogo local, sem serviço compartilhado a proteger de avalanche; a
  reserva é o caminho que valia antes. A taxa de sucesso no relatório mostra a
  oscilação, se houver.
- *Redis/Kafka, API REST, Elasticsearch*: uma máquina, um leitor (a IA lendo
  arquivo). Infraestrutura sem consumidor.
- *Campo de "resolvido"*: o bot não sabe quando um defeito foi corrigido; o
  relatório por período já mostra o que parou de acontecer.

## 15. Primeiros resultados (16/11/2026)

**Custo medido** (`python -m blazesbot.core.diagnostico_ia`): 501 a 528 ns por
registro que não vira evento. A meta era 5 µs; o orçamento do roteiro, 1 ms.

**Relatório retroativo sobre o log de 15/11** (77 pontos, 2.913 ocorrências):
os dois laços corrigidos naquele dia saem sozinhos no topo --
`bot/navegacao.py:1589` (pico 1.274 linhas/s) e `bot/hh/combate.py:97/105`
(952 e 1.275) --, atrás só de três erros de verdade: `core/teclado_mudo.py:334`
(TAB sem resposta com mob por perto, 261 vezes em 4 contas do APP) e dois do
login (`bot/login_targeting.py:475` e `bot/login.py:384`, 90 vezes cada, 9
contas, nas reaberturas dos clientes).

**Relatório sobre a pasta do Bob** (`logBob\15-11-26 18-30`, 85 pontos): a
guarda do boss cega aparece como `bot/bc/combat.py:385` `_tab_da_vigia`, 44
vezes, só na conta dele -- o defeito que custou uma investigação inteira em
15/11 sai numa linha. O caminho relativo do pacote (`blazesbot\bot\...`)
perdia a pasta; corrigido no núcleo.

**Achados novos, ainda sem dono** (o relatório aponta; mudar exige medição):
- `espera.venda_pela_memoria.bolsa` estoura o teto de 2 s em 30% das vezes
  (106 de 342): a espera pede a bolsa cair EXATAMENTE o número de listados, e
  na conta01 24 listados baixam a contagem em 10. São ~2 s perdidos por passada
  cheia. Candidato: esperar a bolsa CAIR, não cair N (medir se a baixa é de uma vez).
- `espera.loot_pela_memoria.fechar` estoura o teto de 0,4 s em 41% (340 de
  811): item que empilha não aumenta a contagem da bolsa.
- `espera.dialogo_antes_do_comando` estoura em 54% (178 de 324).
- `espera.retrato_do_boss` estoura em 100% (212 de 212): a conferência do boss
  pelo retrato nunca confirma (área da BC).
- `espera.saida_da_lista` (login): teto de 2 s, máximo visto 0,40 s em 656.

**Medido e NÃO mexido (16/11/2026, 3 dias de `logs/latencia/`):** a espera da
bolsa na venda somou 366 s (412 vezes, média 0,9 s, conta01 e conta02) e a de
fechar o loot 414 s (1.074 vezes, média 0,39 s, só a conta02). Mesmo as
confirmadas do loot levam ~0,35 s (é o servidor entregando o item), e os 400 ms
vêm do RaaskiBot/FaustoBot: fechar antes arrisca perder item. São ~2 a 3 min por
dia somando as contas; não compensam o risco de loot perdido ou de vendável
deixado para trás. Reabrir se o relatório mostrar que passaram a pesar.

## 16. Revisão adversarial e primeira validação ao vivo (16/11/2026)

Achados da lente "regras e regressão", cada um conferido no código e corrigido:
1. Venda, diálogo e loot contavam como FALHA o que nem foi tentado (NPC fora
   da lista, gate ausente, loot não resolvido no cliente): suspenderiam o
   primário à toa. Agora só conta o que o método tentou.
2. Venda INCOMPLETA contava como SUCESSO: o disjuntor nunca enxergaria a bolsa
   que não esvazia. Agora conta falha (o valor devolvido a quem chama não muda).
3. Arquivo de estratégia parcial ou de outra versão levantava: agora chave
   ruim some e campo que falta volta ao inicial.
4. Relatório: `.gz` truncado abortava; `.jsonl` e `.jsonl.gz` da compressão
   contavam em dobro.
5. Teste congelava o `time.time` do processo inteiro.
6. (Segunda opinião interna, antes de reabrir.) Contexto CURTO da mesma conta
   (limpeza da bolsa, morte, time) sobrescrevia o `Memory` registrado; ao
   fechar, o evento saía sem vida nem posição. Agora a lista é guardada e se
   lê o mais novo vivo e aberto (`28eea52`), com teste de contrato.
7. A cadeia de chamadas trazia o embrulho da instrumentação entre cada quadro;
   filtrado.

Conferido à mão (a lente de concorrência caiu por cota na 1ª rodada): as sete
leituras do estado (`alive`, `vida_pct`, `position`, `in_battle`, `is_mounted`,
`bag_count`, `alvo_atual`) são memória pura; nenhuma passa pelo ClientGate nem
por trava do bot; o único log de dentro delas ("ALVO RECUSADO") cai na guarda de
reentrância. O handler não segura trava nenhuma durante a leitura nem durante a
escrita.

**Limite conhecido do relatório:** com `--desde`, a linha de resumo conta a
janela INTEIRA (até 300 s) mesmo que ela comece antes do corte.

**Primeiro evento real** (13:13:41, conta01): `bot/bc/localizacao.py:380`
`RastreadorDeLocal._registrar_nome_preso`, cadeia até `BossRushRoutine._do_situar`,
estado com fase, vida 87,6%, posição, bolsa 30 e as 8 últimas linhas.

## 13. Fora do escopo (registrado para não se perder)

- Reordenação por velocidade entre métodos de ordem livre (seção 4).
- Recomendação automática de valor de teto (hoje o relatório mostra o dado).
- Painel na interface web com o relatório.
- "Quem está atacando o personagem" (pendência da HH, `docs/decisoes/hh.md`):
  dado de jogo, não desta frente.
