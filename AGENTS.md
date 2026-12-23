# BlazesBot — instruções de trabalho

Bot de **boss-rush da Bewitcher Cave** para o MMORPG **Talisman Online**
(servidor oficial). Python 3.15.2, Windows, roda como
administrador. Auto-login e relogin automáticos, várias contas em paralelo.

## Governança deste arquivo (regra permanente — 27/08/2026)

**O `AGENTS.md` é a fonte principal de instruções compartilhadas.** O
`CLAUDE.md` importa este arquivo para manter compatibilidade com Claude Code;
as regras de trabalho ficam aqui uma só vez. A documentação do projeto fica em
`docs/`, para não carregar detalhes de arquitetura e execução em toda sessão.

### O que PODE entrar

1. **Configuração de skill** — qual skill existe, quando é obrigatória, o que ela
   substitui.
2. **Diretriz arquitetural global** — o que vale para o sistema INTEIRO:
   fronteira entre ecossistemas, reuso e promoção, a interface.
3. **Regra técnica crítica que exige atenção CONSTANTE** — a que a IA tem de
   carregar em toda tarefa, não só quando toca uma área (padrões obrigatórios de
   Python, de HTML/CSS/JS, de estrutura, e as regras que atravessam tudo).

### O que é PROIBIDO entrar

**Documentação de projeto, guia de uso, roteiro de teste e ata de decisão.**
Também: regra de ÁREA (combate, navegação, venda, APP, interface…), número
medido, histórico e relato de defeito. Nada disso se perde — cada coisa tem
destino:

| conteúdo | destino |
|---|---|
| regra de área ("o que não pode ser violado") | `docs/INVARIANTES.md` |
| especificação técnica e medição | `docs/REGRAS.md` |
| **porquê medido**, log, alternativa reprovada | `docs/decisoes/<area>.md` |
| índice das decisões | `docs/decisoes/README.md` |
| contrato de skill (detalhado) | `docs/SKILLS.md` |
| toda espera do bot *(gerado)* | `docs/TEMPOS.md` |
| constantes e interruptores *(gerado)* | `docs/INTERRUPTORES.md` |
| testadores e as máquinas deles | `docs/TESTADORES.md` |
| como o JOGO funciona (fato do jogo, não do bot) | `docs/REGRAS-DO-JOGO.md` |
| ponteiros e offsets de memória: significado, uso e caminho | `docs/PONTEIROS.md` |
| manual do usuário | `COMECE-AQUI.md` (config, teclas, venda, login), `NAVEGACAO.md` (Navigator, montaria, minimapa) |
| restrições e decisões de projeto com o porquê | `CONTINUAR-NO-CLAUDE-CODE.md` |

### Como aplicar

- **Na dúvida, sai.** Se a regra só importa quando alguém toca uma área
  específica, ela não é deste arquivo — é do `docs/INVARIANTES.md`, com o link
  daqui.
- **Escreva SÓ o necessário** para o sistema continuar funcionando e melhorando.
  Há folga até o teto de 35k **de propósito** — ela existe para diretriz global
  nova (padrão de Python, de HTML/CSS/JS, de estrutura) caber sem disputar
  espaço, **não** para acomodar o que a tabela acima manda para `docs/`.
- **Estourou o teto? NÃO suba o teto.** Mova conteúdo para `docs/`; comprimir
  texto só deixa o arquivo pior do mesmo tamanho.
- **Regra sem destino é regra perdida.** Quem tira algo daqui move VERBATIM para
  o arquivo de destino no mesmo passo — nunca apaga.

### Antes de mexer em qualquer área

1. `graphify query "<pergunta>"` — o grafo orienta primeiro (ver abaixo).
2. `docs/INVARIANTES.md`, a seção da área — o que não pode ser violado.
3. `docs/decisoes/<area>.md` — o porquê medido. **Quase tudo ali já reprovou com
   medição**; número novo precisa de medição, nenhum é arredondamento.

## Ao começar uma sessão de trabalho: invoque o `task-observer` e o `metodo-de-trabalho`

**AUTO-INVOCADAS.** Antes de qualquer tarefa de múltiplos passos que use
ferramentas e produza entregável, invoque a skill `task-observer` (conversa
curta, pergunta avulsa e subagente não contam). Ela propõe skills novas em
`skill-observations/`, e não substitui os destinos já definidos: convenção e
decisão vão para aqui, arquitetura para o graphify.

No mesmo gatilho, invoque a `metodo-de-trabalho` (16/11/2026): o manual de
como planejar e executar, do pedido ao relato. Ela é a ordem de pensar; as
regras continuam neste arquivo e vencem em conflito. Ela se corrige no
fechamento de cada tarefa e é podada na revisão periódica.

## Skills se aprimoram com o uso (diretriz permanente — 15/11/2026)

Quando uma skill falhar, for corrigida pelo usuário ou o uso revelar um jeito
melhor, a lição entra na seção `## Lições aprendidas` do `SKILL.md` dela **no
fim da mesma tarefa**, com commit próprio. Só acrescenta ou ajusta o trecho
que falhou; nunca reescreve a skill. É autorização permanente do usuário: não
espera a revisão semanal do `task-observer`. Onde editar, formato e o que vai
para o log em vez da skill: `docs/SKILLS.md`, seção "Skills que se aprimoram".

## Regra de ouro: o graphify manda

O projeto tem um **grafo de conhecimento** em `graphify-out/`. Antes de responder
qualquer pergunta sobre o código ou fazer qualquer alteração, consulte o grafo
primeiro: `graphify query "<pergunta>"`, `graphify path "<A>" "<B>"`,
`graphify explain "<conceito>"`, `graphify-out/GRAPH_REPORT.md`. Só grep/leitura
bruta depois que o grafo orientou, ou para debugar linhas específicas.

## Documentação de biblioteca: Context7 (`/find-docs`)

Antes de responder sobre **biblioteca externa** (pywebview, Tailwind v4,
Vite, pymem, OpenCV, pytest, ruff), use a skill `find-docs` (Context7) em vez de
responder de memória — essas libs mudam. Não substitui o graphify.

## Segunda opinião (diretriz permanente — 06/09/2026, revista 24/11/2026)

Dois gatilhos que **não podem passar batido**: (1) uma investigação — sua ou de
um agente — terminou e virou decisão de arquitetura com 2+ caminhos
plausíveis; (2) debugging que já falhou 2+ vezes. Nos dois, **antes** de
escrever o código: liste os caminhos com a evidência de cada um, teste o
escolhido contra o cenário mais extremo e, se a dúvida continuar, pergunte ao
usuário.

## Skills do projeto: quando são obrigatórias

Lista completa, com origem e porquê: `docs/SKILLS.md`, seção "Texto movido do
AGENTS.md em 06/11/2026". Gatilhos:

- `systematic-debugging` antes de propor correção de defeito;
  `receiving-code-review` ao avaliar apontamento de revisor.
- `find-skills` sozinho ao notar lacuna real de capacidade.
- `humanizer` (ligada em 29/11/2026) em **todo texto que o usuário final lê**: tela,
  HTML, manual, log, aviso. Humano para humano, PT-BR claro, pouco técnico, sem os
  sinais de IA. Contrato: `docs/SKILLS.md`, seção "humanizer".
- Antes de todo commit de diff não trivial: **passada de simplificação** na
  própria sessão (critérios em `simplify-code`), e o relatório diz o que cortou.
- `vue-best-practices` em `.vue`/Pinia/Router — a web é **JS com
  `<script setup>`, não TS**; a recomendação de TypeScript não é motivo para
  migrar.
- **`blazesbot-ui-review` em TODA alteração da view do bot** (HTML/CSS/JS em
  `web/`), por menor que seja, **antes de editar** (usuário, 23/12/2026). Ela
  vence as outras skills de design; as regras da tela estão em
  `docs/INVARIANTES.md`.
- `design-taste-frontend`, `redesign-existing-projects`,
  `full-output-enforcement` e `design-motion-principles` em qualquer tarefa
  que melhore a view.
- `live-game-test` para todo teste em tempo real no jogo (a IA conduz sozinha).
- `live-login-test` para validar login/relogin ao vivo; `grilling-extras`
  sempre junto de sessão de grilling.
- `verify-feature` ao fechar mudança: verificar pelo roteiro da área em
  `docs/TESTING.md` ("Roteiro de verificação por área") e, se descobrir um
  jeito novo de verificar, registrá-lo lá no mesmo passo.

## Agentes do projeto: acionar por RISCO (diretriz permanente — 09/09/2026, revista 06/11/2026)

Os plugins `ecc@ecc` (02/11/2026) e `ruflo` inteiro (07/11/2026) ficam
desligados. Os quatro agentes de `.claude/agents/` são do BlazesBot, somente
leitura (sem Write/Edit) e trazem no próprio arquivo o contrato essencial
do projeto. **Acione pelo risco do diff, não
pela extensão do arquivo:**

- `python-reviewer` — mudança não trivial em `blazesbot/` (lógica,
  concorrência, janela/PID, login, memória do jogo).
- `vue-reviewer` — mudança não trivial em `.vue`/`.js` de `web/`.
- `security-reviewer` — diff que toca credencial/DPAPI, login, entrada
  externa, rede, processo ou janela Windows.
- `e2e-runner` — mudança de fluxo visível ou da ponte pywebview; roda
  `test-web.ps1`, não instala nada, não escreve teste.

Não acione para documentação, comentário, renomeação mecânica ou diff de poucas
linhas já coberto pelo portão. **Um revisor por papel por diff:** nunca
`review-code` e `mattpocock-skills:code-review` juntos no mesmo diff. **Esta
lista VENCE `~/.claude/rules/common/code-review.md` neste projeto.**
Outros papéis: revisão geral → skill `review-code` na própria sessão (sem custo
de subagente); teste de CONTRATO, documentação (regra 2), erro de build e
limpeza → `ajudante-sonnet`; arquitetura e plano ficam na sessão principal.
`understand-anything` também fica desligado (07/11/2026: zero uso em 84 sessões
medidas; o graphify cobre o papel).

**Subagente tem custo fixo — delegue só quando compensa** (medido em 800
subagentes, 07/11/2026): o 1º turno custa ~40 mil tokens com ferramentas
restritas e 66–85 mil com todas as ferramentas, quase tudo gravação de cache, e
cada turno seguinte relê essa base. Ler na sessão principal custa o material
lido mais a releitura dele em todo turno restante. Na prática: **delegue quando
o material bruto passa de ~25 mil tokens (~100 KB)** ou só serve para tirar uma
síntese; abaixo de ~10 mil tokens, leia direto. Para leitura em lote, **poucos
blocos grandes** (~150 KB por leitor), não muitos pequenos — cada leitor paga a
base de novo. Prefira agente de ferramentas restritas (`ajudante-haiku`).

**Pedido a subagente em três partes:** a tarefa; o contexto (arquivos e seções
exatos, regras pertinentes); e os cenários de verificação que definem
"pronto". O subagente não relê o que a sessão principal já sabe e **não
invoca o `task-observer`** — ele relata, e a sessão principal registra.

## Revisores Codex do projeto

Os gatilhos proativos dos agentes Claude listados acima também obedecem à
checagem de cota abaixo.

O perfil Codex `.codex/agents/reviewer.toml` (nome `blazesbot-reviewer`) revisa bugs e regressões
contra contratos próprios do BlazesBot: fronteiras `core/`/`bot/`/`bc/`/`app/`,
execução de várias contas, segurança de janela/PID, regra de negócio fora da
web e build de `web/` para `dist/`. Use-o após mudanças de código. O perfil
`.codex/agents/security-reviewer.toml` se restringe a credenciais, autenticação,
entrada externa, rede, processos Windows e exposição de dados; use-o quando o
diff tocar esses limites.

`/status` só o usuário digita; a IA não consegue consultar. Se um aviso da sessão
ou um `/status` colado pelo usuário mostrar cota esgotada, não chame agentes
Codex nem Claude. Sem essa informação, faça no máximo uma tentativa por tarefa
para iniciar o agente pertinente. Se qualquer chamada
retornar limite, falhar ou não responder, considere os agentes indisponíveis
por falta de cota durante o restante da tarefa; não tente de novo outro agente,
modelo ou provedor. Registre que a causa provável foi falta de cota, sem afirmar
que isso foi confirmado quando o erro não disser isso. Faça revisão local com
`review-code`. Revisores são somente leitura por instrução; inicie a sessão com
permissão somente leitura. Verifique os achados com `review-code` antes de agir.

## Regras de manutenção (obrigatórias)

0. **Toda alteração ⇒ `git commit`, no mesmo passo — mesmo a menor delas**
   (diretiva permanente do usuário, 01/09/2026). O bot roda por horas em várias
   contas, e defeito aqui só aparece DEPOIS: a única forma barata de voltar ao
   que funcionava é ter um ponto por alteração. Um commit gordo com cinco
   assuntos não dá para desfazer pela metade — então **um assunto, um commit**,
   com a mensagem dizendo o que mudou de comportamento, não que arquivo mudou.
   Nunca junte "de passagem" o conserto de outra coisa.
0b. **A árvore é COMPARTILHADA com outras sessões** (25/09/2026: uma vizinha
   tinha 7 arquivos alterados enquanto outra trabalhava). Commite com pathspec
   (`git commit -- <seus arquivos>`), nunca `git add -A`/`commit -a`. Para
   desfazer o que é SEU: `git diff -- <arquivos> > x.patch` e `git apply -R
   x.patch` — nunca `git checkout --`/`stash` no arquivo inteiro, que apaga a
   edição da vizinha sem aviso. Índice GERADO (`TEMPOS`/`INTERRUPTORES`):
   `python -m blazesbot.tools.portao_de_commit --regenerar <seus arquivos>`,
   que regenera sobre HEAD + os seus, sem a edição da vizinha. Travado pelo
   hook `.claude/hooks/pre_bash_git_compartilhado.py` (07/12/2026).
0c. **O commit passa pelo PORTÃO** (`.githooks/pre-commit`, instalado com
   `git config core.hooksPath .githooks`): a suíte inteira roda sobre o
   ÍNDICE exportado — o que vai ser gravado — e o commit vermelho não entra.
   Motivo medido: 22 commits entraram por cima de uma suíte vermelha.
0d. **Só a `main`** (diretiva do usuário, 23/11/2026). Trabalhe e commite
   direto na `main`, sem criar branch nem PR. Caiu numa branch? Merge dela na
   `main` e volte para a `main`. Branch de worktree de outra sessão: quem a
   criou faz o merge ao terminar — nunca junte trabalho pela metade.
1. **Toda alteração no código ⇒ atualizar o graphify:** `graphify update .`
   (reextrai AST-only e regenera `graph.json` + `GRAPH_REPORT.md`).
1b. **Toda alteração em `web/` ⇒ `npm run build`, no mesmo passo.** O app abre
   `dist/`, e o `3-INICIAR-WEB.bat` **não** faz build; o backend, ao contrário, é
   lido do código-fonte em toda execução. Sem o build, o usuário roda Python de
   agora com tela de horas atrás — combinação que não existe no repositório, que
   ninguém testou e que aparece como "funcionalidade que funcionava parou".
   Aconteceu em 07/09/2026, com 40 minutos de atraso no pacote. Travado por
   `tests/test_dist_atualizado.py`.
1c. **Toda alteração de view (HTML/CSS/JS em `web/`) ⇒ testada e validada no
   PREVIEW do Vivaldi antes do commit** (regra do usuário, 30/11/2026).
   `.\preview-web.ps1 -Aba <aba> -Foto <png>` sobe Vite + janela 1200×800 com
   CDP; olhe a foto, confira rolagem e corte, e só então commite. Build verde
   não prova que a tela ficou boa. Roteiro: skill `blazesbot-ui-review` e
   `docs/TESTING.md`.
2. **Toda alteração que mude conhecimento/convenção ⇒ atualizar o documento do
   destino certo** (ver a tabela na Governança) **no mesmo passo**. Regra de área
   vai para `docs/INVARIANTES.md`, especificação para `docs/REGRAS.md`, porquê
   medido para `docs/decisoes/`. Nenhum deles pode descrever um comportamento
   que o código já não tem.
2b. **Temporário nasce e morre na mesma tarefa** (diretiva do usuário,
   28/11/2026). Script, dump, captura, `.patch`, pasta de diagnóstico ou qualquer
   arquivo de apoio que você criar: **apague no fechamento**, antes do relato.
   Use o scratchpad da sessão, nunca a raiz. O que valer guardar vai para o
   destino da tabela da Governança. Na raiz só entra o que tem dono e uso.
3. **Tamanho:** teto de **35k caracteres**, travado por
   `tests/test_claude_md_tamanho.py`. Mas **quem organiza este arquivo é a
   Governança, não o teto** — o teto é a rede de segurança para o caso de ela
   ser ignorada. O mesmo teste reprova **cabeçalho de ÁREA** aqui dentro, e é
   essa trava que dá a forma: 20k só de diretriz arquitetural é saudável, 15k
   com regra de combate é doente. Encostou no teto ⇒ **mova conteúdo, não
   comprima texto** — com a Governança valendo, ficar cheio quase sempre
   significa que entrou algo cujo destino é `docs/`.

## Ecossistemas: UM sistema, vários mundos (regra permanente)

O BlazesBot é **um sistema** com vários **ecossistemas**. Estrutura de pastas É a
regra:

```
blazesbot/core/      capacidades que NÃO sabem que ecossistema existe
blazesbot/bot/       o SISTEMA — serve todos os ecossistemas
blazesbot/bot/bc/    ecossistema Bewitcher Cave (farm de boss-rush)
blazesbot/bot/app/   ecossistema APP (macro de teclado) + deletador
```

- **UM ECOSSISTEMA NUNCA IMPORTA DO OUTRO** (`bc/` ↔ `app/`). O comum desce para
  `bot/` ou `core/`. Mexer num não pode quebrar o outro (garantido pelo grafo de
  dependências, não pela memória). Travado por `tests/test_ecossistemas.py`
  (lê o AST: reprova `bc/ → app/`, `app/ → bc/`, `core/ → bot/`).
- **`bot/` do meio existe porque o supervisor decide QUAL ecossistema roda.**
  Login, watchdog e `BotContext` valem para qualquer conta, então moram aqui.
- **Configuração global é compartilhada de propósito** — principalmente as
  TECLAS (descrevem o JOGO, não o ecossistema). A única coisa que os dois usam
  igual.
- **`core/` nunca importa de `bot/`.** Inverter cria ciclo e tira a reusabilidade
  do core. É por isso que `core/quedas.py` recebe o motivo da queda como string.
- **A aba APP NÃO tem filtro de tecla repetida** — lá a mesma tecla se repete por
  desenho.

### REUSO E PROMOÇÃO — diretiva permanente do usuário (26/08/2026)

**A base é VIVA: refatorar para manter a organização é parte do trabalho, não
uma tarefa à parte.**

1. **REUSO PRIMÁRIO. Duplicação é inaceitável.** Antes de escrever função
   nova, procure o que já resolve aquilo. Duas funções iguais em lugares
   diferentes são duas chances de só uma ser corrigida.
2. **PROMOÇÃO É OBRIGAÇÃO, NÃO OPÇÃO.** Lógica nasce específica e evolui: viu
   que uma função de um ecossistema tem utilidade geral, **abstraia as
   dependências locais e mova para o `core/`** — no mesmo passo, não "depois".
   **O DESTINO É DECIDIDO PELOS IMPORTS**, não pelo quão genérico o código
   parece: a camada mais rasa que já contém todas as dependências do módulo.
   Leia o bloco de imports ANTES de escrever o destino em qualquer documento —
   `tests/test_ecossistemas.py` é o contrato (plano escrito sem isso já apontou
   três módulos para o `core/` e custou quatro documentos corrigidos).
3. **RIGOR DE DIRETÓRIO.** Local fica na pasta do ecossistema; compartilhado
   fica em `core/`. A pasta É a declaração de escopo.
4. **DOCUMENTAÇÃO DE TRANSIÇÃO, no mesmo passo.** Quem promove escreve no
   código que aquilo é **dependência cruzada**: quem usa, de onde veio, o que
   NÃO subiu e por quê. Mexer ali mexe em todos — e isso tem que estar escrito.
5. **GATILHO DE SEGURANÇA.** Reuso não pode custar estabilidade: valide o
   efeito colateral rodando a **suíte inteira**, nunca só a área mexida.
6. **TARGET tem RIGOR MÁXIMO** — use o que já funciona no BC. Hoje o comum vive
   em `core/target_hybrid.py`: **`TargetHybrid`** (a leitura: id, nome, HP,
   nível, posição) e **`MorteDoAlvo`** (o veredito `hp <= 0` e a trava por
   identidade). NÃO subiu, e por quê: a reserva pela **TELA** fica no BC (o APP
   não captura) e a reserva pela **FLAG DE COMBATE** fica no APP.

**Candidatos de promoção já identificados** (ainda em duplicata): `pcp/equipe.Sincronia` × `bot/coordenador_de_grupo` (protocolos diferentes; PCP migra só com teste em jogo).
*Confirmar o TAB pela troca do id subiu em 06/09/2026 —
`core/target_hybrid.esperar_o_alvo_trocar`; o laço de estados das caves, em
26/09/2026 — `bot/rotina_de_cave.py`. A espera fatiada (`app/executor._dormir`
× `BotContext.tick`) foi REPROVADA como promoção no mesmo dia: são contratos
diferentes, não duplicata — ver `docs/decisoes/sistema.md`.*

- **COMPARTILHADO vs. ESPECÍFICO — o critério é UMA pergunta:** *isso é sobre o
  JOGO ou sobre o que este ecossistema faz?* Sobre o jogo desce para `core/`
  (`Memory.vida_pct()`, `in_battle()`, `alvo_atual()`, as teclas); o resto fica
  no ecossistema (*quando* curar, *até* quanto). Duas funções só quando a
  PERGUNTA é diferente. Exemplos em `docs/decisoes/memoria-primeiro.md`.

## LOGIN E RELOGIN: o ecossistema BASE (regra permanente)

Login e relogin **não são etapa do BC nem do APP** — são a fundação. Detalhe e
medição: `docs/REGRAS.md` (seção "Login e relogin") e
`docs/decisoes/login-e-relogin.md`.

**Todo ecossistema — presente e futuro — é obrigado a:**
1. **Perceber a queda ENQUANTO roda** (`executor.rodar()` leva horas).
2. **Usar a MESMA definição de queda**, `watchdog.avaliar_saude(pid, hwnd,
   janela_existe, templates)` — ela recebe PECAS, não `BotContext`, para o APP
   chamá-la sem depender do farm.
3. **Ter o mesmo desfecho:** fecha janela → relogin → a conta **volta sozinha**
   para o modo em que estava.
4. **Gravar no Histórico de Quedas** (`ctx.ultima_queda`).


O **detalhe de área** (telas modais, o encerramento restrito ao PID da conta
por queda confirmada ou renderização desatualizada antes das credenciais, o
backoff, a senha errada) está em `docs/INVARIANTES.md`, seção "Login e relogin".

## Uma interface: a web (regra permanente — 25/09/2026)

A interface é **uma só**: frontend `web/` (Vue 3 + Vite + Tailwind v4) compilado para
`dist/`; ponte `blazesbot/web_app.py`, lançada por `3-INICIAR-WEB.bat`. Abre
`dist/v3.html` via WebView2 (Windows 11, sem navegador instalado). Janela
frameless, `resizable=False`, 1200×800; arrasto 100% JS via
`DRAG_REGION_SELECTOR = ".titlebar"`. Lê/grava `data/config.json` e usa o mesmo
core; regra de negócio nunca mora no frontend. `pywebview` é dependência.

**A PyQt6 saiu em definitivo** (decisão do usuário, 25/09/2026): `gui/`, o
`3-INICIAR.bat` e a dependência foram removidos, e a regra "mexer nas duas"
acabou com ela. `main.py` continua como CLI das ferramentas de diagnóstico.
**Nenhum módulo importa PyQt6** — travado por `tests/test_as_interfaces_importam.py`.
Porquê: `docs/decisoes/interface.md`.

## Regras que atravessam tudo (atenção CONSTANTE)

Estas NÃO são regra de área: valem em toda tarefa, em qualquer arquivo.
É por isso que elas ficam aqui e o resto foi para `docs/INVARIANTES.md`.

- **DÚVIDA SOBRE O JOGO: `docs/REGRAS-DO-JOGO.md` PRIMEIRO (regra permanente, usuário, 02/11/2026).** Antes de presumir qualquer coisa sobre o jogo, consulte esse arquivo; regra do jogo não muda. Não achou? Pergunte ao usuário, que é o desenvolvedor, e nunca chute. Toda regra do jogo descoberta ou dita pelo usuário entra lá NO MESMO PASSO, para ele não ter de repetir em outra sessão.
- **MEMÓRIA E COMANDO PRIMEIRO, SEMPRE PROVADOS NO JOGO (regra permanente do
  usuário, 23/11/2026).** Em todo desenvolvimento, o que der para LER pela
  memória (ou por getter Lua) e o que der para FAZER por comando de dentro do
  jogo (GHTTP, função da própria tela pelo ClientGate) vai por aí, não por
  clique nem imagem: é o caminho mais rápido e mais preciso. Nada disso vale
  antes de **testado ao vivo**, com prova no log ou na leitura de que o efeito
  aconteceu (o dinheiro caiu, a quest entrou, a posição saltou). Código pronto e
  não medido é hipótese; o clique antigo fica como reserva até a medição.
- **MEMÓRIA PRIMEIRO (regra permanente).** Tudo que der para responder lendo a
  memória é lido da memória; imagem, template e tecla-e-espera são **reserva**.
  Não é gosto: a tela tem uma coleção de modos de falha que um inteiro da struct
  não tem, e **todos erram calados**. Memória não paga captura e responde com a
  janela minimizada. O porquê, o inventário do que ainda decide por imagem e a
  receita para migrar: **`docs/decisoes/memoria-primeiro.md`**.
- **MAS SÓ DEPOIS DE MEDIDO**, com ferramenta que só loga e sabe REPROVAR, e
  comparando com a fonte antiga no MESMO instante. A fonte antiga vira reserva —
  **não se apaga**.
- **ENDEREÇO HERDADO QUE "NÃO RESPONDE": TESTE O `+0x60` ANTES DE DESCARTAR.**
  É o rebase medido do banco de estáticos na atualização do cliente (`TARGET_ID`
  `0x0115CB20` → `0x0115CB80`). Ignorar isso manteve a câmera escrevendo em
  lugar nenhum por anos.
- **NENHUMA MENSAGEM SAI PARA UMA JANELA QUE NÃO É O JOGO** (regra permanente,
  `CONFERIR_A_JANELA_ANTES_DE_ENVIAR = True`). Toda tecla e todo clique conferem
  ANTES de sair: `hwnd` não-zero e não-`HWND_BROADCAST`, janela viva, **mesmo
  PID** de quando o `Input` nasceu, e esse PID é um `client.exe`. Motivo medido:
  o Windows **RECICLA HWND**, o handle vira o Bloco de Notas e a senha era
  digitada lá. **"Não sei" NÃO bloqueia** — bot mudo é pior que o defeito.
  Detalhe em `docs/decisoes/sistema.md`.
- **Nunca mover o cursor FÍSICO.** Cliques vão POSTADOS (`PostMessage`) com
  coordenada no `lParam`. Interruptor `MODO_DE_CLIQUE` em `inputs.py`. **Sem DLL,
  sem hook de `GetCursorPos`.**
- **`write_position` é PROIBIDO** — o bot anda de verdade.
- **Onde havia espera cega, agora se PERGUNTA** (confira o efeito, saia no
  instante). Teto vira aviso, não gasto fixo.
- **A cada clique, conferir o esperado; se não, repetir** — quem decide é a
  IMAGEM (leituras de UI desta build não respondem).
- **Interruptor, não comentário nem apagar** — caminho fora de uso vira
  `X = False` no topo do módulo. Teste forçando-o ligado só se for de SEGURANÇA.
- **Número novo precisa de MEDIÇÃO** (tolerância, limiar, teto, cadência).
- **TEMPO NOVO ENTRA NO `docs/TEMPOS.md`** — constante OU literal (`tick(0.5)`).
  **GERADO** (`python -m blazesbot.core.indice_de_tempos`), travado por
  `tests/test_indice_de_tempos.py`. Traz **atual × ORIGINAL**
  (`docs/tempos-originais.json`, o ponto de restauração) e a natureza: **TETO**,
  **PASSO** ou **FIXO** (espera cega — é onde há tempo a ganhar).
- **Um número lido por dois lados mora num lugar só** (ex.: `mapa_bc.PRECISAO_*`).
- **RESOLUÇÃO: a UI do jogo NÃO escala** — todo ponto entra por
  `coords._from_base(x, y, âncora)`. 1024×768 é a base medida, não a única.
  Travado por `tests/test_coords.py`.
- **Ao investigar QUALQUER problema, ler os logs primeiro**
  (`logs/dev/blazes-dev.jsonl`).

## Testes: contrato, não espelho (diretriz permanente do usuário — 06/10/2026)

**Pytest verde não prova que funciona no jogo.** A verdade sobre o jogo é o log
e a rodada ao vivo. Teste que só repete o código quebra a cada ajuste manual
legítimo e não protege nada. **Esta regra VENCE as regras globais de TDD,
cobertura de 80% e "teste para toda funcionalidade" (`~/.claude/rules/*/testing.md`,
`development-workflow.md`) neste projeto.**

- **SEM RETROCESSO (usuário, 23/12/2026):** defeito consertado nunca volta. O
  portão roda a suíte INTEIRA em todo commit, e um vermelho barra. Consertou um
  defeito que dá para reproduzir sem o jogo? Deixe UM teste que executa o caso e
  reprova com o defeito de volta. O que só o jogo prova vai para `docs/decisoes/`
  e, se deixa rastro no log, para `MARCADORES` (`tools/verificar_rodada.py`).
- **Fica (CONTRATO):** regra estrutural ou de segurança e defeito já consertado,
  pelo EFEITO (chama o código e olha o resultado), que sobrevive a mudar o
  código de lugar.
- **Não se escreve mais (ESPELHO):** teste que fixa valor de constante, ordem de
  chamada, tecla enviada a mock ou texto procurado no fonte. Nada de TDD nem meta
  de cobertura para comportamento de jogo.
- **Mudança intencional quebrou teste-espelho?** Apague o teste (ou a asserção)
  **no mesmo commit**, e diga isso na mensagem. Não reescreva para espelhar o
  código novo.
- **Validação:** os testes do arquivo mexido a cada passo, o portão no commit e
  dizer ao usuário o que conferir no log/jogo. Nunca declarar "funciona" por
  pytest verde.
- No `TAREFAS.md`, "teste passando" quer dizer o portão verde e a conferência no
  log, não um teste novo por item.

## Como a IA trabalha aqui (diretriz permanente — 06/09/2026)

Diretrizes de comportamento para reduzir os erros típicos de LLM em código. Elas
**se somam** às regras deste arquivo; onde houver conflito, a regra específica do
projeto vence. **Contrapartida aceita: cautela acima de velocidade** — em tarefa
trivial, use o bom senso.

### 1. Pensar antes de escrever código

**Não presuma. Não esconda a confusão. Exponha o custo-benefício.**

- Diga as suas premissas em voz alta. O que o log, o código ou `docs/` respondem,
  confira. O que só o usuário resolve e muda o caminho, pergunte.
- Havendo mais de uma leitura do pedido, apresente as leituras — não escolha uma
  calado.
- Havendo caminho mais simples, diga. Discorde quando for o caso.
- Pedido que segue confuso depois dessa conferência: pare, nomeie o que confunde
  e pergunte.

### 2. Simplicidade primeiro

**O mínimo de código que resolve o problema. Nada especulativo.**

- Nenhuma funcionalidade além da pedida.
- Nenhuma abstração para código de uso único.
- Nenhuma "flexibilidade" ou "configurabilidade" que não foi pedida.
- Nenhum tratamento de erro para cenário impossível.
- Escreveu 200 linhas e dava em 50? Reescreva.

Pergunte a si mesmo: *"um engenheiro sênior diria que isto está
complicado demais?"* Se sim, simplifique.

### 3. Alterações cirúrgicas

**Toque só no que precisa. Limpe só a sua própria sujeira.**

- Não "melhore" código, comentário ou formatação vizinhos.
- Não refatore o que não está quebrado. Exceção: duplicata que a tarefa toca
  ("REUSO E PROMOÇÃO", acima).
- Acompanhe o estilo existente, mesmo que você fizesse diferente.
- Viu código morto sem relação com a tarefa? **Avise — não apague.**
- Quando a SUA alteração deixa órfãos: remova os imports, variáveis e funções que
  ela mesma deixou sem uso. Código morto **preexistente** só sai se pedirem.

O teste: **toda linha alterada tem de remontar diretamente ao pedido do
usuário.**

### 4. Execução guiada por objetivo

**Defina o critério de sucesso. Repita até verificar.**

Transforme a tarefa em objetivo verificável:

- "adicionar validação" → "a entrada inválida é recusada, com aviso no log"
- "consertar o defeito" → "a linha do defeito some do log na mesma situação"
- "refatorar X" → "o portão e os testes do arquivo passam antes e depois"

Em tarefa de vários passos, declare um plano curto:

```
1. [passo] → verificação: [conferência]
2. [passo] → verificação: [conferência]
3. [passo] → verificação: [conferência]
```

Critério forte deixa você fechar o laço sozinho; critério fraco ("fazer
funcionar") obriga a esclarecer a cada passo.

### 5. Idioma da resposta (diretriz permanente — 07/09/2026)

**Documentação, comentário de código gerado, mensagem de commit e a resposta
narrativa são sempre em Português do Brasil — independentemente do idioma do
prompt.** Prompt em inglês, fragmento de código em inglês, nome de variável em
inglês: nada disso muda o idioma da resposta. Não vale para **identificador de
código** (nome de função/variável segue o idioma já usado no arquivo) nem para
**string traduzível de interface** (`docs/SKILLS.md`, seção "i18n" — ali PT-BR
é só a chave-fonte, não o único idioma válido).

### 6. Código por script: NUNCA por heredoc (medido em 5 sessões)

Código com barra invertida, crase, aspas aninhadas ou prosa acentuada **não
passa por heredoc de shell**: o `\n` vira quebra de linha real, o `\\` vira `\`,
e o script imprime "ok" do mesmo jeito. Grave o script com a ferramenta de
escrita e rode-o pelo caminho. Depois de TODO patch por script, rode o
parser/linter do alvo — o "ok" prova que a âncora casou, não que o resultado é
válido. E script de patch é migração: passos idempotentes, âncora que só casa
num lugar, contagem de itens antes e depois. Travado pelo hook
`.claude/hooks/pre_bash_codigo_por_heredoc.py`.

### 7. Protocolo de Execução e Estado (TAREFAS.md)

O progresso de tarefa com vários passos fica no `TAREFAS.md`. **Leia-o pela
seção** (`rg -n "^#" TAREFAS.md` e depois Read com offset), nunca inteiro: é
grande demais para o contexto. Seção 100% concluída vai VERBATIM para
`TAREFAS-concluidas.md`, na raiz.

1. **Granularidade e Estrutura:** Mantenha o arquivo no formato de checkboxes
   Markdown (`- [ ]`). Quebre o escopo na menor unidade lógica possível (ex: uma
   linha para a implementação da regra de negócio/funcionalidade, e uma linha
   separada para a sua verificação: portão, log ou jogo).
2. **Definição de Pronto (DoD):** Código escrito não basta para marcar `- [x]`.
   Marque só com a verificação do item feita: portão verde e, se muda
   comportamento do bot, conferência no log ou no jogo.
3. **Ciclo de Entrega:** Não encerre a rodada de interação dando o trabalho como
   finalizado até que todos os itens do escopo atual estejam marcados com `[x]`.
4. **Protocolo de Bloqueio:** Obstáculo comum (erro, timeout, arquivo travado):
   diagnostique e contorne. Se ele persistir, ou se faltar algo que impeça o item,
   **PARE**: não pule a etapa nem invente solução. Reporte (a) o que estava
   tentando fazer, (b) o que travou, e (c) o log ou motivo exato do bloqueio.

### 8. Isolamento de Escopo e Foco no Presente

1. **Momento para Frente:** Cada nova solicitação minha redefine o escopo.
   Trabalhe só no problema da vez.
2. **Desapego do Passado:** Não resuma o que já fizemos, não peça desculpas por
   erro já superado e não proponha revisão não solicitada em código já validado.
3. **Exceção de Reabertura:** Só reabra assunto ou código anterior se eu apontar
   um defeito nele ou pedir refatoração. Descobriu um erro real numa entrega
   anterior? Avise em uma linha, sem consertar de passagem.

## Skills e Agent skills

As definições completas de skill (pywebview + Web Frontend, GUI e Interatividade,
Issue tracker, Domain docs) moram em **`docs/SKILLS.md`** — mantidas lá para não
inchar este arquivo. Leia `docs/SKILLS.md` quando for mexer em interface ou
precisar do contrato de skill.
