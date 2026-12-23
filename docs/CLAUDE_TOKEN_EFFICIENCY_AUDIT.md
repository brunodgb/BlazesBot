# Auditoria e execução — eficiência de contexto do Claude Code no BlazesBot

Data: 06/11/2026. Branch `refactor/vue`. Primeira etapa (diagnóstico) feita mais
cedo no mesmo dia; esta versão registra a **execução**. Nada foi commitado.
Backup de tudo que foi tocado: `D:\Versoes do Bot\_backup_opus\20261106-223511\`
(mesma estrutura de pastas do projeto).

## 1. Como o Claude Code carrega contexto aqui (verificado, não presumido)

| fonte | quando entra | tamanho medido |
|---|---|---|
| `CLAUDE.md` + `@AGENTS.md` | toda sessão e **todo subagente** (`omitClaudeMd` não evitou no 2.1.319) | 340 + 31.437 → 29.198 |
| `~/.claude/CLAUDE.md`, `RTK.md`, `~/.claude/rules/common/*`, `rules/ecc/*` | toda sessão (globais, fora do projeto) | 32.148 |
| `.claude/rules/context7.md` | toda sessão | 357 |
| `MEMORY.md` da memória automática | toda sessão | 5.039 |
| descrição de cada skill de projeto (lista de skills) | toda sessão | 8.044 → 6.966 |
| stdout dos hooks `SessionStart` | toda sessão (e após compactação) | task-observer 511 → 161; análise periódica 25 → 0 |
| hooks `SessionStart` de plugins (ponytail, caveman) | toda sessão | ~5 KB cada (não são do projeto) |
| corpo de uma skill | só quando invocada | task-observer 24.340 → 19.222 |
| prompt de agente | só quando o agente é chamado | 4 agentes: 30.079 → 9.613 |
| `CLAUDE.md` + `AGENTS.md` + `~/.claude/CLAUDE.md` + `rules/common/*` dentro de **cada subagente** | toda chamada (medido no transcrito do `python-reviewer`) | mesmo conteúdo da sessão principal |
| stdout de **PostToolUse** com sucesso | **nunca** entra no contexto (doc oficial) | — |

Fontes: doc oficial de hooks e de subagentes (code.claude.com, lida em
06/11/2026) e os transcritos da sessão.

## 2. Problemas encontrados

1. **Hooks com caminho relativo.** `.venv/Scripts/python.exe .claude/hooks/x.py`
   falha quando o diretório atual do shell não é a raiz: reproduzido, `rc=127`.
   **Aconteceu ao vivo nesta sessão:** 6 `hook_non_blocking_error`
   (`.venv/S…: No such file`) às 01:33 UTC, com o diretório em `.claude\hooks`.
   Sua troca `\\`→`/` funcionava (os dois textos de SessionStart e o lembrete do
   graphify apareceram), mas só com o diretório na raiz.
2. **Falha de build/graphify invisível ao Claude.** Os dois hooks de pós-edição
   saíam com código 1, que é não bloqueante e só aparece para o usuário. Um
   `npm run build` quebrado passava sem o modelo saber. O dump do log do Vite em
   caso de sucesso ia para o log de debug, não para o contexto: **cortá-lo não
   economiza token** (a proposta P6 da etapa anterior estava errada nesse ponto).
3. **Saída no SessionStart sem ação.** "Próximo aviso em N dias" e o lembrete de
   9 linhas do task-observer, que repete o `AGENTS.md`.
4. **Agentes genéricos e caros.** Templates ECC em inglês, para web/TypeScript,
   com `npm audit`, Nuxt, Playwright, `npm install -g`, `typescript-reviewer`
   inexistente. Cada chamada herdava o `AGENTS.md` inteiro e as regras globais
   genéricas (black, mypy, bandit, cobertura de 80%), que conflitam com a regra
   "contrato, não espelho" do projeto. `e2e-runner` tinha Write/Edit.
5. **O teto de 35k não travava nada.** `tests/test_claude_md_tamanho.py` media só
   o `CLAUDE.md` (332 caracteres) desde a migração para `AGENTS.md`; a trava de
   cabeçalho de ÁREA também. O mesmo ponto cego existe em
   `tests/test_indice_de_constantes.py` (não alterado; ver riscos).
6. **Regra de ativação do task-observer chegava aos subagentes** (está no
   `AGENTS.md`, que todo subagente recebe).
7. **Gatilhos de agente por extensão de arquivo** (`.py` editado ⇒ revisor),
   inclusive em diff trivial.
8. **Erro do Codex** `helper_unknown_error: setup refresh had errors` — seção 6.
9. **Permissões:** `bypassPermissions` sem nenhuma regra `deny`; uma regra
   `allow` morta apontando para scratchpad de sessão antiga.

## 3. O que foi alterado, arquivo por arquivo

| arquivo | mudança |
|---|---|
| `.claude/settings.json` | 7 comandos de hook passam a `"$CLAUDE_PROJECT_DIR/.venv-py315/Scripts/python.exe" "$CLAUDE_PROJECT_DIR/.claude/hooks/<x>.py"`; nova lista `deny` (`git reset --hard`, `git clean`, `git checkout --`, `git push --force`/`-f`, `git stash drop`/`clear`); removida a regra `allow` do scratchpad antigo. `bypassPermissions` mantido. Suas trocas `\\`→`/` e o hook de análise periódica foram preservados. Patch só das minhas mudanças: `_backup_opus\…\settings-mudancas-opus.patch`. |
| `.claude/hooks/post_edit_web_build.py`, `post_edit_graphify_update.py` | sucesso mudo; falha sai com **código 2** e só as últimas 40 linhas; decodificação `utf-8`/`errors="replace"` (achado do `python-reviewer`: cp1252 podia quebrar justamente o caminho de erro). Gatilho continua por edição — não coalescido (seção 8). |
| `.claude/hooks/task-observer.txt` | 9 linhas → 1, excluindo subagente e pergunta avulsa. |
| `.claude/hooks/verificar_analise_periodica.py` (seu, não rastreado) | mudo fora do vencimento; removida a variável `hoje` sem uso (Ruff F841, preexistente). O aviso de vencimento não mudou. |
| `.claude/agents/*.md` (4) | reescritos para o BlazesBot, em PT-BR: contrato essencial embutido (camadas, contas, PID/HWND, cursor, DPAPI, memória primeiro, medição), `maxTurns`, somente leitura (`Read, Grep, Glob, Bash`, sem Write/Edit), aviso explícito de que as regras globais genéricas não valem aqui. `e2e-runner` passa a `haiku` e não instala nada. `omitClaudeMd: true` foi testado e **removido**: no CLI 2.1.319 não teve efeito (seção 4). |
| `docs/DEVELOPMENT_WORKFLOW.md` | as duas frases que proibiam merge pela IA passam a permitir commit e merge depois da verificação; push e deploy seguem com autorização. |
| `AGENTS.md` | seções "Segunda opinião", "Skills instaladas" e "Agentes do ECC" substituídas por resumos com os gatilhos; texto original movido **verbatim** (78 linhas, conferidas por script) para `docs/SKILLS.md`. Agentes agora por **risco**; um revisor por papel por diff; pedido a subagente em três partes (tarefa, contexto, cenários de verificação); subagente não invoca o task-observer. Política de cota e seção do Codex intactas. |
| `docs/SKILLS.md` | nova seção "Texto movido do AGENTS.md em 06/11/2026 (verbatim)" e nota sobre os agentes reescritos. |
| `docs/TESTING.md` | nova seção "Roteiro de verificação por área" (ideia dos vídeos 1–2: catálogo de verificação mantido a cada tarefa). |
| `.agents/skills/{fix-bug,plan-feature,implement-feature,simplify-code,verify-feature}` | usar o `AGENTS.md` já carregado em vez de relê-lo e ler só a seção da área; `verify-feature` ganha o passo 9 (registrar jeito novo de verificar); `implement-feature`: **commit e merge livres para a IA** (sua decisão de hoje), push e mudança de alto impacto seguem pedindo aprovação. Os encaminhadores de `.claude/skills/` não mudaram. |
| `.claude/skills/find-docs/SKILL.md` | descrição 903 → 365 caracteres, com a stack real. |
| `.claude/skills/task-observer/` | ver seção 5. |
| `tests/test_claude_md_tamanho.py` | `_claude()` mede `CLAUDE.md` + `AGENTS.md`, que é o que de fato carrega. |
| `.codex/` | recriada com dono `bruno`, conteúdo idêntico por hash (seção 6). |

## 4. Antes × depois

### Medido (caracteres, `medir.py`; tokens dos transcritos)

| item | antes | depois | Δ |
|---|---:|---:|---:|
| `AGENTS.md` (toda sessão e todo subagente) | 31.437 | 29.198 | −2.239 |
| lembrete SessionStart do task-observer | 511 | 161 | −350 |
| aviso SessionStart da análise periódica (não vencida) | 25 | 0 | −25 |
| descrições das skills de projeto (toda sessão) | 8.044 | 6.966 | −1.078 |
| **fixo por sessão (soma)** | | | **−3.692** |
| `task-observer/SKILL.md` (por ativação) | 24.340 | 19.222 | −5.118 |
| 4 agentes (prompt próprio) | 30.079 | 9.613 | −20.466 |
| `docs/SKILLS.md` (sob demanda, por seção) | 51.958 | 58.399 | +6.441 |
| 1º turno desta sessão (linha de base) | 106.533 tokens | — | — |
| 1º turno de uma chamada ao `python-reviewer` | 39.563–41.057 tokens (4 chamadas antigas) | 42.238 tokens (a nova) | sem queda |

`docs/SKILLS.md` cresceu porque recebeu o texto movido; ele não é importado.

**O que o transcrito do `python-reviewer` novo mostrou** (só contagens, sem
abrir o conteúdo): modelo `claude-sonnet-5-5` (o `model:` vale); o anexo de
instruções trouxe `~/.claude/CLAUDE.md`, `RTK.md`, `rules/common/*` e o
`AGENTS.md`, ou seja, **`omitClaudeMd: true` não teve efeito no CLI 2.1.319** e
foi removido dos 4 agentes. O custo fixo de uma chamada é dominado por esse
anexo e pelo prompt de sistema do harness, não pelo prompt do agente: por isso o
1º turno não caiu (o pedido desta chamada também era maior que os antigos). O
hook `PreToolUse` novo disparou dentro do subagente (4 ocorrências do lembrete
do graphify), o que prova o comando com `$CLAUDE_PROJECT_DIR` ao vivo.

### Estimado (premissa: ~3,5 caracteres por token em PT-BR misturado com código)

- Custo fixo por sessão: −3.692 caracteres ≈ **−1.050 tokens**. Isso fica
  **abaixo do ruído** do 1º turno (sessões Opus com cache frio variaram ~16k
  entre si), então essa métrica não detecta a economia; a prova é a contagem de
  caracteres das fontes injetadas acima.
- Por subagente (todos herdam o `AGENTS.md`): ≈ −640 tokens.
- Por chamada a um dos 4 agentes: só o prompt próprio menor, ~−300 a −3.800
  tokens conforme o agente (o `vue-reviewer` é o maior ganho).
- Por ativação do task-observer: ≈ −1.460 tokens.

### Qualitativo

- Falha de build/graphify agora chega ao modelo (antes era invisível).
- Hooks não dependem mais do diretório atual (erro reproduzido e sumido).
- Revisores sem Write/Edit; sem instruções de outra stack; gatilho por risco
  (menos chamadas é onde está o ganho grande: cada chamada custa ~40k tokens de
  entrada só no 1º turno).

## 5. task-observer

- Instalação local: núcleo de 446 linhas/24,3 KB + 3 referências, versão não
  identificada (sem campo `version`; o hash do arquivo não bate com nenhum dos
  60 últimos commits do `SKILL.md` oficial). A v3.9.0 que você citou confere:
  749 linhas, 50.107 bytes (48,9 KiB). Oficial (consultada via `gh`, só leitura): **v3.10.0, lançada hoje**;
  núcleo de 50,7 KB (`core_max_lines: 756`), 9 referências (~500 KB), scripts
  bash (`session-start-scan.sh`, `migrate-log.py`, `new-observation.sh`…) e
  estrutura `observation-log/`.
- **Decisão: não adotar a versão oficial.** Ela dobraria o custo por ativação
  (+26 KB), traria scripts bash com `grep -P` frágeis no Windows e exigiria
  migrar o log. Adotado só o que tem ganho real: subagente não roda a skill
  (a 3.10.0 diz o mesmo) e referências sob demanda.
- Mudança local: as regras de **mutação** do log (segurança de escrita,
  arquivamento, citação de número) saíram verbatim (88 linhas, conferidas por
  script) para `references/log-mutation.md`; o núcleo guarda gatilhos que
  obrigam a carregá-la. Numeração por append e checkpoints ficaram no núcleo.
  Manifesto atualizado para 4 referências; nota de "modificado localmente"
  (CC BY 4.0). Descrição 1.002 → 462 caracteres.
- **Log preservado:** hash SHA-256 do conteúdo original
  (`2E1B1E1F…F9B247`, 4.092 bytes, 4 observações) igual no backup; o arquivo
  atual começa exatamente por esse conteúdo (hash do prefixo conferido) e ganhou
  as observações #5 e #6 desta sessão (append com pré e pós-checagem).
  `last-review-date.txt` não foi tocado.

## 6. Erro do Codex: causa e correção

- **Causa** (`~\.codex\.sandbox\sandbox.2026-11-06.log`): `deny ACE failed on
  …\BlazesBot22 - Copia\.codex: open deny ACL target for update (READ_CONTROL |
  WRITE_DAC): Acesso negado`. A pasta `.codex` do projeto foi criada por um
  processo do próprio sandbox em 05/11 18:16, então o **dono** era
  `CodexSandboxOffline`. O helper de setup roda como `bruno`, que ali só tinha
  Modify herdado (sem WRITE_DAC), e não conseguia gravar a proteção. `.git` e
  `.agents` têm dono `bruno` e passavam.
- **Correção** (sem admin): cópia de `.codex` criada como `bruno`, original
  movida para `_backup_opus\20261106-223511\.codex-original-dono-sandbox`, cópia
  posta no lugar; hashes dos 3 arquivos iguais; Git sem diferença.
- **Verificado:** `codex sandbox` com `windows.sandbox="elevated"` registrou
  `applied deny ACE to protect …\.codex` e `errors=[]`; `setup_error.json`
  sumiu. **Não verificado:** a sessão TUI do Codex — tente de novo por lá.
- Rollback: apagar `.codex` e mover a original de volta (volta o erro).
- Outros arquivos com dono do sandbox: `CLAUDE.md` e 8 arquivos de `docs/`
  (gravados pelo Codex). Não afetam o setup (só `.git`, `.codex` e `.agents`
  recebem a proteção).

## 7. Validações executadas (resultados reais)

| verificação | resultado |
|---|---|
| JSON `settings.json`, `settings.local.json`, estado da análise | aprovado |
| TOML `.codex/config.toml` e 2 agentes | aprovado |
| 7 hooks em 13 casos pelo comando exato do settings, via bash, fora da raiz, com payload | 13/13 aprovados (inclui falha simulada → código 2 e 41 linhas) |
| `deny` ao vivo: comando com `git clean -n` pelo Bash | recusado (regra pegou) |
| o mesmo pelo PowerShell | **não verificado**: bloqueado pelo classificador do modo auto antes da regra |
| hooks ao vivo na sessão: erros antes × depois da troca (transcrito) | 6 erros às 01:33 UTC (diretório `.claude\hooks`); 0 depois das 01:44 UTC; PreToolUse com sucesso até 02:00 |
| `settings.local.json` tem hooks ou `defaultMode` próprios? | não (o bug das barras não sobrevive lá) |
| `omitClaudeMd` no CLI 2.1.319 | **reprovado**: o subagente recebeu as instruções mesmo assim; campo removido |
| frontmatter dos 4 agentes (campos obrigatórios, sem `: ` na descrição) | aprovado |
| skills recarregadas pelo harness com a descrição nova (find-docs, task-observer) | aprovado |
| portão + `test_dist_atualizado` + `test_as_interfaces_importam` | 639 aprovados |
| Ruff em `.claude/hooks` e no teste alterado | aprovado |
| `python-reviewer` reescrito, 1 chamada (cota) | carregou; 0 crítico/alto; 1 médio corrigido |
| `graphify update .` | rodou |
| `npm run build` | não executado (`web/` não mudou) |

Nada disso prova comportamento no jogo.

## 8. Riscos remanescentes e recomendações (decisão sua)

0. **Ambientes pesados:** `.venv`, `.venv-py315` e `node_modules` já estavam no
   projeto no início; `_quarentena\pesadas` estava vazia. Nada foi movido.

1. **Regras globais — feito em 06/11/2026 (segunda rodada):** `rules/common/agents.md`
   era subconjunto de `rules/ecc/agents.md` (e ainda com o caminho errado
   `~/.claude/agents/`); foi removido e o link de `common/code-review.md` aponta
   para o `ecc`. **−2.602 caracteres em toda sessão de todo projeto e em todo
   subagente (medido).** Backup: `D:\Versoes do Bot\_backup_opus\20261106-223511\global-rules\`.
2. **Plugins** ponytail e caveman injetam ~5 KB cada no SessionStart, e o
   caveman repete texto a cada prompt. O ruflo traz centenas de nomes de
   ferramentas adiadas. São escolhas suas; não alterei.
3. **Modo `auto` como padrão — feito em 06/11/2026 (decisão do usuário).** A doc
   oficial diz que `auto` e `bypassPermissions` **não têm efeito em settings de
   projeto**: o `bypassPermissions` daqui nunca valeu, e as sessões já rodavam em
   `auto` (padrão embutido desde a v2.1.283). Saiu do `.claude/settings.json` do
   projeto; `"defaultMode": "auto"` foi para `~/.claude/settings.json` (todos os
   projetos). As regras `deny` continuam valendo. Rollback: apagar a linha do
   settings de usuário (backup `user-settings.json.antes-modo-auto` na pasta do
   backup). Considerar também `deny` de leitura em `data/config.json`
   (deixei de fora: atrapalha depuração e a senha já está em DPAPI).
4. `tests/test_indice_de_constantes.py` ainda confere só o `CLAUDE.md`.
5. Coalescer `npm run build` num hook `Stop` economiza tempo, não token, e
   deixaria `dist/` velho no meio do turno. Não feito.
6. Hooks agora exigem `.venv-py315`; se ela sair do projeto, os hooks falham
   (de forma visível). Voltar para `.venv`: trocar `.venv-py315` por `.venv` nos
   7 comandos.
7. **Conflitos de regra para você decidir:** a regra 0 do `AGENTS.md` (commit a
   cada alteração) contra o "não commitar" desta missão — segui a missão; e a
   §7 (manter `TAREFAS.md`) com o arquivo apagado — não recriei.
8. Dos vídeos, ficou de fora de propósito: merge automático em nuvem e
   engenheiro de plantão a partir de erro de produção — o bot depende do jogo
   no Windows do usuário e não se reproduz numa VM.

## 9. Como reverter

- Tudo: copiar de volta de `D:\Versoes do Bot\_backup_opus\20261106-223511\`
  (`AGENTS.md`, `CLAUDE.md`, `docs\SKILLS.md`, `.claude\settings*.json`,
  `.claude\hooks`, `.claude\agents`, `.claude\skills\…`, `.agents\skills`).
- Só o `settings.json`: aplicar ao contrário `settings-mudancas-opus.patch`.
- Arquivos rastreados também saem de `git diff -- <arquivo> > x.patch` +
  `git apply -R x.patch` (nunca `checkout --`, que agora está em `deny`).
- task-observer: apagar `references/log-mutation.md` e restaurar `SKILL.md` do
  backup; **não** restaure `log.md` do backup, ou perde as observações #5 e #6.

## 10. Como medir as próximas sessões

`_backup_opus\20261106-223511\ferramentas\`:

- `tokens_sessao.py [N]` — tokens de entrada do 1º turno das N sessões mais
  recentes, só pelo campo `usage` dos transcritos (sem chamar modelo). Comparar
  sessões com o mesmo modelo, prompt curto parecido e cache frio
  (`cache_r=0`). Linha de base: 106.533 nesta sessão; sessões Opus de
  24/10–03/11 entre 95.444 e 111.674.
- `medir.py <raiz> <saida.json>` — caracteres/linhas de cada arquivo de infra;
  `antes.json`/`depois.json` desta rodada estão ao lado.
- `testar_hooks.py <raiz>` — repete os 13 casos de hook.
- `agente_uso.py <tipo> [N]` — 1º turno das N últimas chamadas de um agente
  e quantas vezes marcadores do `AGENTS.md`/`CLAUDE.md` global aparecem no
  transcrito (0 = a instrução não entrou), sem imprimir conteúdo.
- O 1º turno tem ruído de ~16k entre sessões: compare médias de várias
  sessões, não uma contra outra.

## 11. Estado do Git ao final

**Segunda rodada (06/11/2026):** a pedido do usuário, tudo foi commitado, um
assunto por commit (16 commits, de `0717710` a `e550754`, portão verde em todos),
e o `TAREFAS.md` foi restaurado do HEAD. Inclui `blazesbot/tools/verificar_rodada.py`
(resumo do log por conta, referenciado no roteiro de `docs/TESTING.md`).

Texto original da primeira rodada, abaixo: nada commitado. Modificados: `.agents/skills/{fix-bug,implement-feature,plan-feature,simplify-code,verify-feature}/SKILL.md`,
`.claude/agents/*.md` (4), `.claude/hooks/{post_edit_graphify_update.py,post_edit_web_build.py,task-observer.txt}`,
`.claude/settings.json`, `.claude/skills/{find-docs,task-observer}/SKILL.md`,
`AGENTS.md`, `docs/DEVELOPMENT_WORKFLOW.md`, `docs/SKILLS.md`, `docs/TESTING.md`,
`tests/test_claude_md_tamanho.py`.
Novo: `.claude/skills/task-observer/references/log-mutation.md`. Não rastreados
seus, preservados: `.claude/hooks/verificar_analise_periodica.py` (editado),
`skill-observations/log.md` (com append), este arquivo, as skills `rea-*`/`vue-*`
e o arquivo solto `50` na raiz (não apagado).
`TAREFAS.md` continua apagado: existia no HEAD `9322196` (06/11 02:04, 735
linhas, 187 itens abertos); nenhum comando de remoção aparece nos transcritos;
restaura com `git restore TAREFAS.md` se quiser.

## 12. Terceira rodada (07/11/2026) — base de transcrições e custo de subagente

Fonte: 430 transcrições de 3 perfis em `D:\transcricoes` (lucasaicreator,
youraveragetechbro, matheusgomes), extraídas por 9 leitores `haiku`; o
matheusgomes é a origem de quase todo o setup atual (Ponytail, Caveman, RTK,
Graphify, Context7, Superpowers, find-skills, agent-browser).

**Medido:**

| o quê | valor | como |
|---|---|---|
| custo do 1º turno de subagente, ferramentas restritas | ~40 mil tokens (39,5–41 mil) | 800 transcritos de subagente, campo `usage` |
| idem, todas as ferramentas (`ajudante-sonnet`, `general-purpose`, agentes de fluxo) | 66–85 mil | idem |
| parte do 1º turno vinda de cache lido | 0–36% (o resto é gravação) | idem |
| uso em 84 sessões: `understand-anything`, `tavily-*`, `ruflo-swarm/testgen/docs/goals/security-audit` | 0 invocações | contagem de `Skill`/`Agent`/MCP nos transcritos |
| uso do MCP do ruflo | 7 chamadas em 84 sessões | idem |
| descrições `tavily-*` listadas em toda sessão | 4.179 caracteres | soma das descrições |
| economia do RTK | 47,7 M tokens (90,8%) em 13.120 comandos | `rtk gain` |

**Feito:** plugins sem uso desligados no projeto; atalhos `tavily-*` de
`~/.claude/skills` movidos para `D:\Versoes do Bot\_backup_opus\20261107-tavily\`
(as skills seguem em `~/.agents/skills`); `ajudante-sonnet` (global) com
`tools: Read, Grep, Glob, Bash, Edit, Write` (backup ao lado), para cair da faixa
de ~83 mil para a de ~40 mil no 1º turno — **estimado**, a confirmar com
`custo_subagente.py`; regra de delegação no `AGENTS.md` (delegar acima de ~25 mil
tokens de material bruto, derivada da medição: base de ~40 mil × 1,25 de gravação
+ releitura a 0,1× por turno, contra o mesmo material na sessão principal relido
em todo turno restante); `TAREFAS.md` lido por seção, concluídos em
`TAREFAS-concluidas.md` (só −4,5 KB: os concluídos estão misturados aos abertos).

**Não feito, decisão do usuário:** desligar o MCP do ruflo (~9,5 mil tokens por
sessão, medido em 02/11). Ele é o provedor padrão da segunda opinião (hive-mind).
