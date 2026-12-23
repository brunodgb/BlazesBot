  # Skill: Desenvolvedor Desktop Web (pywebview + Web Frontend)

## Arquitetura Obrigatória
Este projeto usa o `pywebview` (WebView2) para criar uma aplicação desktop.
- Backend: Python puro.
- Frontend: Tecnologias Web (HTML, CSS, JS puro).
- NUNCA use bibliotecas como Tkinter, PyQt ou Streamlit.

## Regras de Integração Python-JS
1. Toda função Python que o frontend chama é método público da classe `Api`
   (o objeto `js_api` do pywebview) em `blazesbot/web_app.py` — métodos que
   começam com `_` NÃO são expostos.
2. Do lado JS, o backend é chamado via `window.pywebview.api.<nome>(...)`
   (cada chamada resolve uma Promise com o retorno). O helper `chamar()` do
   `web/src-v3/composables/usePywebview.js` faz isso com tolerância a falha
   (devolve `null`).
3. Mantenha a separação rígida:
   - Python NUNCA formata HTML. Ele retorna dicionários/JSON ou executa lógicas de sistema.
   - JavaScript NUNCA processa regras de negócio pesadas. Ele chama o Python via `window.pywebview.api.nome_funcao_python()`.

## Estrutura de Pastas Esperada
- `main.py` (CLI das ferramentas de diagnóstico; a web só importa
  `require_admin`/`setup_logging` dele. A PyQt6 saiu em 25/09/2026).
- `web/` (Pasta exclusiva do frontend, editada na mão).
  - `web/v3.html` — só o ponto de montagem da Vue (`<div id="app">`).
  - `web/src-v3/style.css` — Tailwind v4 (`@import "tailwindcss"` + `@theme`) e os
    tokens de cor e tema; é o PRIMEIRO import do `web/src-v3/main.js`.
  - `web/src-v3/` — a interface Vue 3 (a v1 e a v2 saíram em 13/10/2026): `App.vue`, `components/`, `composables/`
    (estado de módulo), `editor/formulario.js` (o pacote que o editor grava) e
    `estilo.css` (classe usada por dois ou mais componentes).
- `vite.config.js` (raiz) — plugin Tailwind, `root: 'web'`,
  `build.outDir: '../dist'`, `base: './'` (URLs relativas para o `file://`).
- `dist/` — saída de `npm run build`; é o que o pywebview abre.

## Regras de Design
- A interface deve parecer um software nativo: oculte barras de rolagem desnecessárias, evite a seleção acidental de texto (`user-select: none` no CSS) e use um esquema de cores Dark Mode moderno com bom contraste.

# Skill: GUI (Interface Gráfica) e Interatividade

## 1. Regras de Design e Experiência do Usuário (UX)

**Objetivo**: Criar interfaces bonitas, intuitivas e que pareçam profissionais (estilo "desktop nativo" ou "SaaS moderno").

- **Seleção de Itens (Grid View)**:
    - **Grid Flexível**: Use `display: grid` no CSS para criar layouts responsivos que se ajustam ao tamanho da janela.
    - **Interação de Clique**: O clique em um item deve:
        1. Marcar visualmente o item selecionado (ex: borda colorida, fundo "injetado").
        2. **Atualizar o estado do Python imediatamente** (evite buffers).
        3. O item selecionado deve ser "arrastável" ou transferível para slots de ação.
    - **Visualização de Dados**: Cada célula do grid deve mostrar claramente:
        - Ícone do item.
        - Nome do item.
        - Quantidade (se aplicável).
        - **Preço de venda** (valor em ouro/moeda). Opcional: preço de compra (custo) para referência.

- **Navegação e Controle**:
    - **Barra de Título/Controle**: Em vez da barra nativa do Windows/Linux, crie uma barra customizada no topo com:
        - Botão de Minimizar.
        - Botão de Fechar.
        - Botão de "Modo Escuro/Claro" (Toggle Theme).
        - Ícone do Aplicativo.
    - **Layout Limpo**: Evite scrollbars horizontais. Se o conteúdo exceder, use scroll vertical ou redimensione o grid.

## 2. Arquitetura Técnica (pywebview + Web)

- **Princípio RPC (Remote Procedure Call)**: A interface é apenas "visão". A lógica é "cérebro" (Python).
- **Atualização em Tempo Real**:
    - O `web_app.py` NÃO usa push do Python→JS: um handler
      enfileira o log numa `deque` e o JS PUXA por poll
      (`puxar_log` a cada ~300 ms; `estado` a cada 1,5 s). Isso evita chamar o
      bridge de outras threads.
    - Para eventos de UI (como arrastar e soltar), use eventos de mouse/toque padrão (`dragstart`, `dragover`, `drop`).

## 3. Limitações Técnicas (O que NÃO fazer)

- **NÃO** use `confirm()` ou `alert()` do navegador. Crie componentes de modal/popup customizados no HTML/CSS.
- **NÃO** faça consultas pesadas (ex: processar milhares de itens) diretamente no clique inicial. Use Web Workers no JS se necessário, ou delegue ao Python de forma assíncrona.

## Agent skills

### Issue tracker

Issues e specs vivem como arquivos markdown em `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Domain docs

Layout single-context: um `CONTEXT.md` + `docs/adr/` na raiz. See `docs/agents/domain.md`.

# Skill: plugins e agentes do projeto (auditoria de 09/09/2026)

Auditoria pedida pelo usuário: todo plugin habilitado neste projeto tinha que
provar utilidade real, não só estar ligado. Quatro investigações paralelas
(uma por grupo de plugin) confirmaram uso ou justificaram desligar. Estado
final, com o porquê — para não repetir a investigação a cada sessão nova.

## Desligados neste projeto (`.claude/settings.json`, escopo project — não afeta outros projetos do usuário)

- **`superpowers@claude-plugins-official`** — framework genérico de
  desenvolvimento (brainstorming → plano → TDD → subagentes) que nunca foi
  documentado nem usado aqui, e duplica o que o `ecc@ecc` já cobre com
  agentes próprios e mais específicos ao stack (Python).
- **`codex@openai-codex`** — canal PARALELO de acesso ao Codex (sessão
  persistente, `/codex:rescue`, hook de `Stop` que pode interceptar o fim da
  sessão silenciosamente), redundante e não documentado. O projeto já usa o
  Codex de propósito, mas por outra via: o `claude-council` chama o binário
  `codex` diretamente (seção abaixo) — desligar este plugin **não afeta** o
  council nem a autenticação do Codex CLI no sistema, que são independentes
  deste plugin do Claude Code.
- ~~`humanizer@humanizer`~~ — **religado em 29/11/2026** (decisão do usuário; seção
  "humanizer" abaixo). O motivo original do desligamento, abaixo, era: reescreve
  texto em INGLÊS pra soar menos "IA"
  (calibrado no guia "Signs of AI writing" da Wikipédia, todo o dicionário de
  "palavras a vigiar" é vocabulário inglês). Não é redundante com a exigência
  de "Idioma da resposta" do `CLAUDE.md` — é **incompatível**: essa exigência
  já é cumprida escrevendo em PT-BR direto, e o humanizer não tem base
  nenhuma calibrada pra esse idioma.
- ~~`ruflo-swarm` e `ruflo-rag-memory`~~ — desligados em 09/09/2026,
  **religados em 13/10/2026** junto com o ruflo inteiro (seção abaixo).

## `humanizer` — obrigatório em texto para o usuário final (29/11/2026)

Plugin `humanizer@humanizer` (`github.com/blader/humanizer`, v2.11.2), ligado em
`.claude/settings.json`. **Regra permanente do usuário:** todo texto que o usuário
final lê passa por ele ANTES de ser escrito: telas e HTML (`traducoes.json`,
`web/public/tutorial.html`, `.vue`), manuais (`COMECE-AQUI.md`, `NAVEGACAO.md`) e
mensagens de log, aviso e erro. Meta: parecer escrito de gente para gente, que o
leitor entenda sem ser técnico.

O dicionário dele é inglês; o que vale em PT-BR são os PADRÕES (guia "Signs of AI
writing" da Wikipédia): travessão (use ponto, vírgula ou dois-pontos), caixa alta
de grito, título em Title Case, emoji de enfeite, "não é X, é Y", trio forçado,
frase de efeito, verbo pomposo no lugar de "é"/"tem", fonte vaga, aviso
genérico, jargão do desenvolvedor. Mantenha todo fato; não invente nada. Nome de
função/tecla do jogo (Break Soul, Super Skill) fica como está. Falso positivo:
gramática correta e frase curta de ênfase não são defeito.

## `ruflo` inteiro — ligado em 13/10/2026 (decisão do usuário)

O usuário pediu o `ruvnet/ruflo` "100% funcionando", com UMA exclusão: nada
que rivalize com o graphify. Estado:

- **45 de 46 plugins do marketplace `ruflo` ligados**, escopo project
  (`ruflo-core` subiu de 0.2.6 → 0.2.8). `ruflo-chatgpt-federation` existe na
  pasta do repositório mas não está no `marketplace.json` — não é instalável.
- **Fora, por rivalizar com o graphify:** `ruflo-knowledge-graph` (extrai
  entidades/relações do código-fonte para um grafo — rival direto). O usuário
  decidiu MANTER `ruflo-ruvector` (code-graph clustering), `ruflo-graph-intelligence`
  e as tools de grafo do `agentdb` (grafo de memória de agente, não de código),
  e também o `understand-anything` global. **O graphify continua mandando**
  para qualquer pergunta sobre o código.
- **Function hooks ligados** (`CLAUDE_CODE_ENABLE_FUNCTION_HOOKS=1` no `env`
  do projeto): sem ela os "mods" de quase todo plugin do ruflo (painel do
  swarm, guardas, `ruflo-console`, `ruflo-mods`) ficam inertes. **Efeito
  colateral aceito pelo usuário:** a flag também acorda o
  `fast-jev-compaction` (global), que manda a conversa inteira à TypeSafe
  (serviço pago) e não tem `TYPESAFE_API_KEY` configurada.
- **MCPs remotos bloqueados** (`deniedMcpServers` por URL: `team.ruv.io`,
  `x.ruv.io`): `ruflo-ai-team` e `ruflo-x-gateway` ficam instalados mas sem
  conexão até o usuário liberar. Plugins de nuvem/conta/hardware (federation,
  bbs-federation, agntcy, ruos, iot-cognitum, music, metaharness,
  deepseek-harness, business-pods) estão instalados **sem credencial** —
  esperam a chave do usuário. Nenhuma conta foi criada.
- **`userConfig` pendente** em ~35 plugins (`/plugin configure <nome>@ruflo`):
  rodam com os defaults; só configurar quando um default atrapalhar.
- **Doctor (`claude-flow doctor`) 19/28 ok.** Corrigido: `better-sqlite3`
  nativo (rebuild no `@claude-flow/cli` global), `@claude-flow/aidefence` e
  `typescript` instalados global, banco de memória recriado (estava vazio).
  **Memória do ruflo NÃO persiste (medido 13/10/2026):** `memory store` →
  `retrieve` em processos separados devolve "Key not found". A ponte nativa
  vem desligada no Windows (issue #3024 do ruflo); com
  `CLAUDE_FLOW_ENABLE_NATIVE_BRIDGE_ON_WINDOWS=1` ela cai no `sql.js` (não
  durável), porque o `better-sqlite3` aninhado (`agentic-flow`) não compila:
  Node 26 sem binário pronto e sem Visual Studio Build Tools. Destrava com VS
  Build Tools (C++) ou com um Node LTS que tenha binário pronto — decisão do
  usuário (instalação de sistema). Restam ainda: MCP "ruflo not found" (falso: o MCP é o
  do plugin, `plugin:ruflo-core:ruflo`), criptografia em repouso desligada
  (exige chave), MetaHarness com erro de import de URL no Windows (defeito do
  próprio ruflo), Meta LLM Proxy e Cognitum login (nuvem). O `npm update -g
  @claude-flow/cli` falha: `hnswlib-node` precisa compilar e não há Visual
  Studio Build Tools com Node 26.

### Estado atual (02/11/2026, decisão do usuário): 6 plugins do ruflo, com MCP

**07/11/2026, 2ª rodada (decisão do usuário):** o `ruflo` saiu INTEIRO, inclusive o
`ruflo-core` e o MCP (~9,5 mil tokens por sessão, medido em 02/11). Motivo: o hive-mind,
único uso que justificava o MCP, foi chamado uma vez em 84 sessões (17/10) e o "consenso"
foi 1 nó, o próprio Claude, votando na própria proposta (`totalNodes: 1`). Não havia
segunda opinião. A segunda opinião passa a ser só o `claude-council` (modelos externos).
A revisão geral que era do `ruflo-core:reviewer` passa à skill `review-code`.

**07/11/2026 (decisão do usuário):** só `ruflo-core` (com o MCP) e `claude-council` seguem
ligados no projeto. `ruflo-swarm`, `ruflo-testgen`, `ruflo-docs`, `ruflo-goals`,
`ruflo-security-audit` e `understand-anything` foram desligados: zero invocação em 84
sessões medidas (contagem de `Skill`/`Agent`/MCP nos transcritos). Os papéis deles
passaram para `ajudante-sonnet` e para a sessão principal (`AGENTS.md`).

Ligados: `ruflo-core`, `ruflo-testgen`, `ruflo-docs`, `ruflo-swarm`, `ruflo-goals`,
`ruflo-security-audit`. Os outros 39 ficam `false` no `.claude/settings.json`. Na
tabela abaixo, papel cujo plugin está desligado cai para a coluna "sob pedido", e o
que ela cita do ECC vale só para os 4 agentes copiados. O hive-mind continua.

Overhead antes da 1ª resposta, medido com `claude -p "responda ok" --model haiku
--output-format json --settings <override>`, somando `input_tokens` e os dois campos
de cache de `usage` (02/11/2026):

| cenário | tokens |
|---|---|
| ruflo inteiro (45 plugins) | 103.719 |
| 6 plugins, com MCP **(adotado)** | 96.389 |
| 6 plugins, sem o MCP do ruflo | 86.870 |
| ruflo fora | 85.612 |
| todos os plugins fora | 79.544 |
| todos fora, sem MCP nem skills | 76.828 |
| pasta vazia, com config global | 60.458 |
| pasta vazia, sem config de usuário (piso do harness) | 50.115 |

Uso real em 928 transcritos: 3 chamadas de MCP do ruflo, 6 do `ruflo-core:reviewer`,
nenhuma skill do ruflo. O lembrete do graphify repetia em mediana 144 vezes por sessão
(máx. 1087); agora sai uma vez por sessão e por agente (`pre_lembrete_graphify.py`).
Reinstalar o graphify no Claude Code pode trazer o guard antigo de volta: confira o
`matcher` em `.claude/settings.json`.

### Papel por papel: o ruflo é o PADRÃO, ECC/nativo só quando pedido

Decisão do usuário (13/10/2026): os dois ficam ligados; o ruflo vence por
padrão, o rival entra quando o usuário pedir pelo nome. Nunca os dois no
mesmo diff/decisão.

| papel | padrão (ruflo) | sob pedido |
|---|---|---|
| multiagente / paralelismo | `ruflo-swarm` | `Agent`/`Workflow` nativo |
| memória entre sessões | `ruflo-rag-memory`/`ruflo-agentdb` (\*) | memória nativa (`MEMORY.md`) |
| segurança | `ruflo-security-audit` | ECC `security-reviewer` |
| testes | `ruflo-testgen` (\*\*) | ECC `tdd-guide` |
| documentação | `ruflo-docs` | ECC `doc-updater` |
| decisão de arquitetura (ADR) | `ruflo-adr` | `docs/decisoes/` + ECC ADR |
| custo de tokens | `ruflo-cost-tracker` | ECC `cost-report` |
| laço / tarefa autônoma | `ruflo-loop-workers`/`ruflo-autopilot` | `/loop` |
| planejamento | `ruflo-goals`/`ruflo-sparc` | ECC `planner` |
| navegador / E2E | `ruflo-browser` | ECC `e2e-runner` |
| modelagem de domínio | `ruflo-ddd` | mattpocock `domain-modeling` |
| criar plugin/skill | `ruflo-plugin-creator` | `skill-creator` |
| consenso multimodelo | hive-mind (`ruflo-core`) | `claude-council` |

(\*) O `MEMORY.md` é carregado sozinho em TODA sessão e a memória do ruflo
não — fato que precisa estar presente no início da sessão continua indo para
a memória nativa. E enquanto a persistência do ruflo estiver quebrada (acima),
a memória nativa é a única durável.

(\*\*) O `ruflo-testgen` roda SOB a regra "Testes: contrato, não espelho" do
`CLAUDE.md`: nada de meta de cobertura nem teste-espelho.

O `claude-council` (seção própria abaixo) deixa de ser o padrão de segunda
opinião: o hive-mind do ruflo vem primeiro, o council quando o usuário pedir
(decisão de 13/10/2026; os gatilhos de "dúvida real" continuam valendo).

**Regra para a próxima instalação de plugin (observação 3, 13/10/2026):**
(1) antes de ligar uma flag/env compartilhada, liste os plugins de TODOS os
escopos que dependem dela e diga o que cada um passa a fazer — foi assim que
apareceu que a flag de function hooks acorda o `fast-jev-compaction`;
(2) depois de instalar algo com estado, prove a ida-e-volta (grava num
processo, lê noutro) — o doctor verde não provou a memória do ruflo.

**O que NÃO muda:** o graphify continua mandando no código, e o
`docs/decisoes/` continua sendo o destino do porquê medido (o `ruflo-adr`
registra, não substitui).

## `ecc@ecc` — os agentes existem, a documentação global tinha 2 bugs (corrigidos, fora deste repo)

### Estado atual (02/11/2026, decisão do usuário): plugin desligado, 4 agentes copiados

`"ecc@ecc": false` no `.claude/settings.json`. Do ECC ficaram só `python-reviewer`,
`security-reviewer`, `vue-reviewer` e `e2e-runner`, copiados sem alteração em
`.claude/agents/` (commit `b38be6a`, v2.2.3; licença MIT em
`.claude/agents/ECC-LICENSE.txt`). Nome sem prefixo `ecc:`. **Onde este documento
citar outro agente ou skill do ECC (`tdd-guide`, `doc-updater`, `planner`,
`cost-report`, `ecc:*`…), é histórico: não existe aqui.** O substituto de cada papel
está no `CLAUDE.md`. Atualizar = copiar o `.md` de novo do repositório; as referências
internas deles a `python-patterns`, `e2e-testing` e `typescript-reviewer` não resolvem,
e o `e2e-runner` sugere `npm install -g agent-browser`: não instalar, o projeto usa
`test-web.ps1`.

**Por que não o plugin inteiro (medido na v2.2.3):**

- 314 skills + 71 agentes = cerca de 118 mil caracteres de descrição em toda sessão.
  Uso real em 929 transcritos: 4 agentes, nenhuma skill `ecc:`.
- O perfil padrão `standard` nega a 1ª edição de cada arquivo (`gateguard`) e grava
  entrada e saída de toda ferramenta em `~/.local/share/ecc-homunculus` por 30 dias,
  com redação fraca: leria credenciais de `data/config.json`. Custa 6 a 7 `node` por
  Edit. A auditoria das hooks não achou exfiltração nem telemetria de terceiros.
- Religar exige `ECC_HOOKS_ENABLED=false` no `env` **antes** e `claude plugin install
  ecc@ecc --scope project` (o registro existente aponta para `...\Temp\claude`, e o
  plugin deixou de carregar aqui entre 16/10 e 24/10/2026). "Enabled" em `claude plugin
  list` não prova que carregou: confira a lista de agentes da sessão.

O plugin (v2.2.0, `github.com/affaan-m/ECC`) traz 67 agentes + 284 skills,
descobertos automaticamente pelo Claude Code a partir de
`~/.claude/plugins/cache/ecc/ecc/<versão>/agents/*.md` (frontmatter `name:`)
— **não** de `~/.claude/agents/`, como as regras globais do usuário
(`~/.claude/rules/ecc/agents.md`) afirmavam. Essa linha estava errada e foi
corrigida (09/09/2026, fora deste repositório — é config global do usuário,
não do BlazesBot). Confirmados existindo de verdade, com frontmatter
completo: `planner`, `architect`, `tdd-guide`, `code-reviewer`,
`security-reviewer`, `build-error-resolver`, `e2e-runner`,
`refactor-cleaner`, `doc-updater`, `rust-reviewer`, `python-reviewer`,
`typescript-reviewer`, `go-reviewer`, `harmonyos-app-resolver`.

**Segundo bug, também corrigido fora deste repo:** os 5 arquivos de regra
Python do usuário (`~/.claude/rules/ecc/coding-style.md`, `hooks.md`,
`patterns.md`, `security.md`, `testing.md`) dizem "extends
`common/X.md`", mas `~/.claude/rules/common/` nunca existia — uma instalação
manual anterior copiou os arquivos soltos de `rules/common/` e `rules/python/`
pro mesmo diretório achatado, e como têm nomes iguais, `python/` sobrescreveu
`common/` em silêncio. Restaurado copiando `rules/common/*.md` do próprio
cache do plugin para `~/.claude/rules/common/`.

### Uso proativo dos agentes ECC (diretriz permanente — 09/09/2026, ampliada 14/09/2026)

Ver `CLAUDE.md`, seção "Agentes especializados do ECC" — o compromisso de
invocar sem esperar pedido está lá porque é regra de atenção constante, não
detalhe de área. O detalhe de QUANDO cada agente serve está na tabela do
próprio `~/.claude/rules/ecc/agents.md`. Ampliado 14/09/2026 (auditoria via
`claude-automation-recommender`, ver seção "plugins e agentes do projeto"
abaixo): `doc-updater` e `e2e-runner` existiam sem uso proativo comprometido
— agora entram na lista.

**Se o `e2e-runner` cair (limite de sessão etc.), a verificação não é
dispensada** — falha do verificador delegado não é dispensa, é troca de
método: rode à mão, e gere o stub da ponte pywebview a partir do próprio
`web_app.py` (respostas REAIS sobre uma config de mentira), nunca escrito de
memória — os campos batem com os de verdade e acham chamador que um stub
manual não acharia.

## `mattpocock-skills@claude-plugins-official` — habilitado GLOBAL (todos os projetos do usuário, não só aqui)

Por estar em escopo global, **não desliguei o plugin** — poderia quebrar
outro projeto do usuário que dependa dele. O que fiz foi registrar o
conflito, pra este projeto priorizar certo quando as duas fontes oferecem o
mesmo papel:

| skill do mattpocock | conflita com (ECC) | neste projeto |
|---|---|---|
| `tdd` | `tdd-guide` (agente) + `development-workflow.md` passo 2 + `ecc:python-testing` | **ECC vence** — mais específico ao stack |
| `code-review` | `code-reviewer`/`security-reviewer` (agentes) + `code-review.md` + `ecc:code-review`/`orch-review` | **ECC vence** — checklist de severidade formalizado (também existe um TERCEIRO concorrente, `code-review@claude-code-plugins`, global — mesmo problema, não investigado a fundo) |
| `research` | `development-workflow.md` passo 0, mandatório ("Research & Reuse") | **ECC vence** — já é passo obrigatório do pipeline |
| `domain-modeling`, `codebase-design` | agente `architect` + `ecc:architecture-decision-records`/`hexagonal-architecture` | sobreposição parcial — usar mattpocock só se o formato ADR/Context específico dele for desejado de propósito; senão, `architect` |
| `diagnosing-bugs`, `prototype`, `resolving-merge-conflicts`, `wizard`, `grilling`, `writing-for-agents` | nenhum equivalente real no ECC | **sem conflito, usar livremente** |

Regra prática: **nunca invocar as duas fontes pro mesmo diff/decisão** — pra
`tdd`/`code-review`/`research` neste projeto, ECC é a única fonte.

## `find-skills` (vercel-labs/skills) — instalado 09/09/2026, global

Skill de descoberta: ajuda a achar e instalar skills novas quando surge uma
necessidade sem cobertura ainda (ex.: "queria algo que fizesse X"). Instalado
em `~/.agents/skills/find-skills` (symlink pro Claude Code). **Uso
esperado:** quando notar uma lacuna de capacidade real neste projeto (não
coberta por ECC nem pelas skills já instaladas), invocar esta skill antes de
tentar resolver tudo à mão ou de propor instalar algo escolhido às cegas —
ela cruza o pedido contra o [skills.sh](https://skills.sh) e prioriza fontes
com reputação (`vercel-labs`, `anthropics`) e contagem real de instalação.

## `ponytail@ponytail` e `claude-code-setup@claude-plugins-official` — instalados 14/09/2026, global

- **`ponytail`** (`github.com/DietrichGebert/ponytail`, marketplace própria) —
  disciplina anti-overengineering ativa (hooks + skill, não só texto): antes
  de escrever código, checa existe/já tem no repo/stdlib/nativo/dependência
  já instalada/cabe numa linha, só então o mínimo que funciona. É a versão
  ATIVA do que o `CLAUDE.md` global do usuário já citava como paráfrase
  estática ("Ponytail Directives") — não contradiz a seção "Simplicidade
  primeiro" deste projeto, reforça.
- **`claude-code-setup`** (marketplace `claude-plugins-official`, já
  registrada) — uma skill só, `claude-automation-recommender`, LEITURA:
  analisa o repo e recomenda até 2 automações por categoria (hook, skill,
  subagente, MCP, plugin). Foi ela quem gerou a auditoria de 14/09/2026
  abaixo.

## Auditoria `claude-automation-recommender` de 14/09/2026 — 3 hooks novos + 2 agentes promovidos

Aplicado manualmente (a skill ainda não tinha registrado nesta sessão — mesmo
efeito já visto com as tools MCP do ruflo, plugin novo só aparece em sessão
nova). Achados usados, com o que NÃO foi usado e por quê:

- **Usado — 2 agentes ECC promovidos a proativo:** `doc-updater` e
  `e2e-runner` existiam desde a auditoria de 09/09 mas não estavam na lista
  de invocação sem pedir do `CLAUDE.md`. Ver "Uso proativo dos agentes ECC"
  acima.
- **Usado — 3 hooks novos em `.claude/settings.json`**, arquivo em
  `.claude/hooks/` (mesmo motivo do `task_observer_hook.py`: cmd.exe do
  Windows engole aspas aninhadas em comando inline):
  - `post_edit_web_build.py` (`PostToolUse`, `Edit|Write|MultiEdit`) — edição
    dentro de `web/` roda `npm run build` sozinha. Fecha a regra 1b na marra
    em vez de só na disciplina (o incidente de 07/09/2026, `dist/` 40 min
    atrasado, foi exatamente essa lacuna).
  - `post_edit_graphify_update.py` (mesmo matcher) — edição em
    `blazesbot/*.py` roda `graphify update .` sozinha. Fecha a regra 1 do
    mesmo jeito; ao contrário da 1b, esta não tinha nenhuma rede de
    segurança (nenhum teste cobre grafo desatualizado).
  - `pre_edit_bloquear_docs_gerados.py` (`PreToolUse`, mesmo matcher) —
    bloqueia (exit 2) edição direta em `docs/TEMPOS.md` e
    `docs/INTERRUPTORES.md`: são GERADOS por
    `python -m blazesbot.core.indice_de_tempos`, editar o `.md` à mão diverge
    do código sem nenhum teste pegando.
  - `pre_edit_folga_de_linhas.py` (`PreToolUse`, mesmo matcher, 13/10/2026) —
    só AVISA (contexto, não bloqueia) quando um `.py` de `blazesbot/` tem
    menos de 40 linhas de folga contra o teto do
    `test_quality_gates_python` (lido do próprio teste). Motivo: o teto só
    reprovava no commit, depois da lógica escrita no arquivo errado.
  - Os três rodam com `.venv-py315\Scripts\python.exe`, testados manualmente
    (stdin JSON simulado) antes de entrar no `settings.json` — inclusive o
    caminho positivo real (rodou `graphify update .` e `npm run build` de
    verdade uma vez cada, sem erro).
- **NÃO usado — remover o MCP `shadcn`:** a recomendação original considerou
  o MCP `shadcn` (conectado, `claude mcp list`) lixo pra este projeto
  (BlazesBot é vanilla JS, sem React). Verificação corrigiu isso: o servidor
  está em **escopo `user`** (`claude mcp get shadcn`), não `project` — é a
  mesma infraestrutura que o `CLAUDE.md` global do usuário já reserva pros
  projetos React/shadcn dele. Removê-lo quebraria os outros projetos; não
  mexido.

## `superpowers@obra` revisitado (16/09/2026) — plugin continua desligado, 2 skills portadas

O usuário perguntou por que `superpowers` (`github.com/obra/superpowers`)
saiu na auditoria de 09/09. Resposta anterior ("duplica o ECC") era
verdadeira na maioria mas imprecisa — reavaliado skill por skill das 14 que
o plugin traz:

| skill | veredito |
|---|---|
| `test-driven-development`, `writing-plans`, `executing-plans`, `requesting-code-review`, `subagent-driven-development`, `dispatching-parallel-agents`, `verification-before-completion`, `brainstorming` | duplicata real — ECC (`tdd-guide`/`planner`/`code-reviewer`/etc.) ou regra global (`~/.claude/rules/common/agents.md`) já cobrem, e são mais específicos |
| `using-git-worktrees`, `finishing-a-development-branch` | baixa relevância — o fluxo deste projeto é commit direto em `master` (regra 0), sem branch/PR |
| `using-superpowers` | **risco, não duplicata** — exige invocar uma skill antes de QUALQUER resposta, inclusive pergunta trivial. É o mesmo tipo de ritual forçado que o usuário rejeitou nesta sessão quando pediu pra não tornar o `claude-council` 100% obrigatório |
| `systematic-debugging`, `receiving-code-review` | **sem equivalente real** — portadas para `.claude/skills/` (ver abaixo) |

Como não dá pra ligar só parte de um plugin (mesmo problema do
`mattpocock-skills`), a escolha foi: plugin inteiro continua desligado, e as
2 skills sem equivalente foram copiadas e adaptadas como skills próprias do
projeto — mesmo padrão já usado pro `task-observer`.

### `.claude/skills/systematic-debugging/`

4 fases (causa raiz → padrão → hipótese → implementação), lei de ferro "sem
causa raiz investigada, sem fix proposto", gatilho explícito pra parar e
questionar arquitetura depois de 3 tentativas falhas. Adaptado: aponta pro
`graphify query` (Fase 2), pro `tdd-guide` do ECC (Fase 4, em vez de
`superpowers:test-driven-development`), pra suíte inteira + evidência real
em vez de `superpowers:verification-before-completion`, e liga o gatilho de
3+ falhas ao `claude-council` (mesmo critério de "debugging que já falhou
2+ vezes" do `CLAUDE.md`). A técnica "condition-based waiting" do original
NÃO foi trazida — já é regra permanente deste projeto ("onde havia espera
cega, agora se pergunta"). Ficam como referência de apoio (exemplos em
TypeScript, técnica agnóstica de linguagem): `root-cause-tracing.md`,
`defense-in-depth.md`.

### `.claude/skills/receiving-code-review/`

Como avaliar com rigor técnico o que `code-reviewer`/`security-reviewer`
(ECC) ou o `claude-council` apontam — não gera revisão, avalia a recebida.
Padrão: ler sem reagir → reformular o requisito → verificar contra o código
real → avaliar se faz sentido NESTE codebase → responder tecnicamente (nunca
"você tem toda razão!" performático) → implementar um item por vez, testando
cada um. Reforça a regra já existente do projeto: feedback externo (o
council em especial, que não tem graphify/memória/logs) é insumo pra
análise, nunca veredito. Cortada a seção original sobre reply em thread de
PR do GitHub — este projeto não usa GitHub Actions nem fluxo de PR.

# Skill: claude-council (consulta multi-agente)

> **REMOVIDO em 24/11/2026 (decisão do usuário: "ele está bem limitado no geral").**
> Plugin desligado em `.claude/settings.json` (`claude-council@hex-claude-marketplace: false`) e
> `COUNCIL_PROVIDERS`/`OPENROUTER_MODELS`/`OPENROUTER_MODEL` tirados do `env`. Medido no mesmo dia:
> dois dos três assentos grátis (`cohere/north-mini-code`, `poolside/laguna-s-2.1`) já não eram
> `:free` no OpenRouter. A segunda opinião continua como regra no `AGENTS.md`, sem provedor externo:
> listar caminhos com evidência, testar contra o cenário extremo, perguntar ao usuário. Modelos grátis
> do OpenRouter continuam em uso como **executores** (`~/.claude/agentes-free/`), não como conselheiros.
> O resto desta seção é histórico.
>
> Texto que saiu do `AGENTS.md` nesta data (verbatim):
>
> ## Segunda opinião: `claude-council` (diretriz permanente — 06/09/2026)
>
> Dois gatilhos que **não podem passar batido**: (1) uma investigação — sua ou de
> um agente — terminou e virou decisão de arquitetura com 2+ caminhos
> plausíveis: peça a segunda opinião **antes** de escrever o código; (2)
> debugging que já falhou 2+ vezes. Provedor: `claude-council` (modelos externos
> de roster zero-custo). O hive-mind do ruflo saiu em 07/11/2026: o "consenso"
> dele era 1 nó (o próprio Claude) votando na própria proposta, sem outro
> modelo opinando. A resposta é **insumo,
> nunca veredito**: avalie, compare alternativas e teste a escolhida contra o
> cenário mais extremo. O provedor externo não vê a memória do bot, o graphify
> nem os logs. Texto integral, assentos e quando NÃO invocar: `docs/SKILLS.md`,
> seções "claude-council" e "Texto movido do AGENTS.md em 06/11/2026".
>
> E, na lista de gatilhos de skill: "`receiving-code-review` ao avaliar apontamento de revisor ou do council."

Plugin de Claude Code que consulta vários modelos em paralelo e mostra as
respostas lado a lado, com síntese honesta de onde concordam e onde divergem.

- **Fonte:** `https://github.com/hex/claude-council` (MIT, autor `hex`).
- **Instalado pelo CLI oficial** (`claude plugin install
  claude-council@hex-claude-marketplace --scope project`), versão **2026.9.9**,
  commit `14653c8`, em
  `~/.claude/plugins/cache/hex-claude-marketplace/claude-council/2026.9.9`.
  **Não clonar à mão** em `~/.claude/plugins/` — o CLI reescreve
  `installed_plugins.json` e o clone manual some sem aviso.
- **Ativação:** `.claude/settings.local.json` (escopo de projeto).

## Assentos configurados (trocados em 2026-09-26, decisão Q19 do grilling)

`COUNCIL_PROVIDERS="openrouter-1,openrouter-2,openrouter-3,codex"` — 4 assentos,
todos de **custo zero**:

| assento | modelo | medido (respostas úteis / chamadas) |
|---|---|---|
| `openrouter-1` | `cohere/north-mini-code:free` | 3/3 — o mais confiável do andar gratuito |
| `openrouter-2` | `poolside/laguna-s-2.1:free` | 2/3 — e errou a semântica de `break`/`finally` em 26/09 |
| `openrouter-3` | `nvidia/nemotron-3.5-lightning:free` | 2/3 — responde em inglês mesmo com pergunta em PT-BR |
| `codex` | Codex CLI | 3/3 — reusa a subscription OpenAI já autenticada |

**Por que trocou:** `z-ai/glm-5.2` e `minimax/minimax-m3` deixaram de ter
versão `:free` (25/09/2026). Reprovados na mesma medição, 0/2 cada:
`qwen3.8`, `nemotron-ultra` e `gemma-4`.

O roster **degrada sozinho**: assento que falha reporta o erro na própria coluna
e os outros respondem. Isso importa porque o andar gratuito é instável por
natureza — e modelo gratuito também SOME: foi o que tirou os dois antigos.
Resposta de assento é insumo, nunca veredito: a do `poolside` acima estava
errada e soava segura.

**Metodologia de medição, pra próxima revalidação:** "respondeu" não é
"acertou" — o `poolside` respondeu às 3 chamadas e ainda assim errou a
semântica de `break`/`finally`. Meça com pergunta de GABARITO conhecido, na
área do projeto, e registre três colunas: respondeu, acertou, respeitou
formato/idioma pedido.

**Modelo local foi descartado** (decisão do usuário, 06/09/2026): a RTX 3060
não sustenta modelo útil. Medido antes de descartar: `qwen2.5-coder:14b` derruba
o runner (`llama runner process has terminated`, falha também fora do plugin);
`qwen3:14b` responde em 42 s; `qwen2.5-coder:32b` paga 19 GB de carga — contra
~8 s do OmniRoute. O `ollama` não entra mais no roster local: o assento que
usava esse nome foi substituído pelo provedor próprio `omniroute` (abaixo).

**`thinkingmachines/inkling-small:free` NÃO entra:** a própria OpenRouter recusa
chamada de API para ele ("only available on agentic harnesses"). Não é
configuração — não há assento possível.

## OmniRoute: o 5º assento (opcional, provedor próprio)

O **OmniRoute** (`http://localhost:20128`) é o gateway local do usuário, e
`BlazesBot-IA` é o combo de IAs dele. Ele fala OpenAI
(`/v1/chat/completions`), e **responde em ~8 s**.

**É um provedor de verdade, não emprestado do `ollama`.** A primeira versão
desta configuração colocava a chave do OmniRoute dentro de `OLLAMA_HOST` — um
atalho que funcionava, mas o `ollama` e o OmniRoute não têm relação nenhuma
entre si, e o script do `ollama` não manda header de autenticação, então a
chave precisava viajar escondida no userinfo da URL. Substituído por
**`scripts/providers/omniroute.sh`**, um provedor próprio no mesmo molde do
`openai.sh`/`grok.sh`: `Authorization: Bearer` normal, endpoint e modelo
configuráveis por variável de ambiente própria. Rótulo da coluna: `omniroute`.

Três arquivos do plugin foram tocados para isso (fora do repositório do
BlazesBot — ver "Atenção: sobrevive a update?" abaixo):

- `scripts/providers/omniroute.sh` — o provedor (novo arquivo).
- `scripts/lib/providers.sh` — uma linha em `get_model()`:
  `omniroute) echo "${OMNIROUTE_MODEL:-BlazesBot-IA}" ;;`. A descoberta
  (`discover_providers`) não precisou de nada: um nome que não é nenhuma CLI
  conhecida cai no caso genérico, gated em `OMNIROUTE_API_KEY`.
- `scripts/check-status.sh` — uma sonda em `check_provider()` (`GET /v1/models`
  com Bearer) e uma linha `format_status "OmniRoute" "omniroute" ...`. Antes
  disso o `/claude-council:status` **reprovava o assento que funcionava**,
  porque sondava com `ollama list` — protocolo que o OmniRoute nunca falou.
  Medido depois do conserto: `✓ Connected (1769ms)`.

**Env vars:** `OMNIROUTE_API_KEY` (obrigatória), `OMNIROUTE_MODEL` (obrigatória
— sem default de vendor que faça sentido numa máquina que não configurou
nada), `OMNIROUTE_HOST` (opcional, default `http://localhost:20128`).

**Por que ele NÃO está no `COUNCIL_PROVIDERS` default.** A chave é
infraestrutura local do usuário — decisão deliberada de não colocar no
`settings.json` global, diferente da `OPENROUTER_API_KEY`. Fica em
`.claude/council.env` (ignorado pelo git), opt-in:

```bash
set -a; source .claude/council.env; set +a
/claude-council:ask --providers=omniroute,codex,openrouter-1 "..."
```

**Custo:** quem decide o que o `BlazesBot-IA` consome é a configuração do
OmniRoute, não o council — a regra de "só grátis" abaixo não alcança esse
assento.

**Atenção: sobrevive a `claude plugin update`? NÃO.** As três edições acima
vivem dentro do cache do plugin
(`~/.claude/plugins/cache/hex-claude-marketplace/claude-council/2026.9.9/`),
que o CLI **reconstrói do zero** a partir do marketplace a cada update —
exatamente o motivo pelo qual clonar o plugin à mão não sobrevive (ver nota no
topo deste documento). Um `claude plugin update claude-council` apaga
`omniroute.sh` e as duas edições em `providers.sh`/`check-status.sh` sem
avisar. Se isso acontecer, refazer é reaplicar este mesmo bloco — o conteúdo
dos três trechos está descrito acima.

## Custo: ZERO, por desenho (diretiva permanente do usuário — 06/09/2026)

**Nada pago. Nunca.** Acabou a cota de um modelo, aquele assento simplesmente
para de responder — não existe troca por alternativa paga. O que sustenta isso:

- **Todo id do roster termina em `:free`.** É o sufixo que prende a chamada ao
  andar gratuito da OpenRouter; medido: a resposta volta com `"cost": 0`.
- **A OpenRouter não tem degrade automático neste plugin.** O mapa
  `MODEL_FALLBACKS` (`scripts/lib/model_fallback.sh`) cobre openai, grok,
  perplexity, gemini e kimi — **nenhum assento `openrouter`**. Sem entrada no
  mapa, o código segue por "no configured fallback: one plain attempt": o
  assento falha e pronto, não reenvia para outro modelo.
- **`OPENROUTER_MODEL="cohere/north-mini-code:free"` está fixado como trava.** Não é
  redundância com `OPENROUTER_MODELS`: um `--providers=openrouter` (sem número)
  não casa com o roster e cai no default do plugin, que é
  **`anthropic/claude-sonnet-5` — PAGO**. A trava neutraliza esse caminho.
- **`codex` não é metered:** `codex login status` responde *"Logged in using
  ChatGPT"* — assinatura de valor fixo, não chave de API por token.
- **Se um dia entrar chave de Gemini/OpenAI/Grok/Perplexity/Kimi, o combinado
  quebra:** esses cinco TÊM degrade automático para modelo pago no mapa acima.
  Não adicione chave desses provedores sem antes tratar isso.

## Quando usar (e quando NÃO) — diretiva permanente do usuário (06/09/2026, gatilho reforçado 07/09/2026)

**Sem limite de uso.** O roster default é zero-custo (seção acima), então não
há cota a poupar — peça uma segunda opinião sempre que a dúvida for real, sem
se policiar por frequência. O que resta é critério de **sinal**, não de custo.

**"Dúvida real" não é para sentir, é para reconhecer no momento certo.**
Confiar em "vou perceber quando for o caso" já falhou pelo menos uma vez
medido: uma investigação (catálogo de ~775 chamadas de log, 07/09/2026)
terminou com um fork de arquitetura genuíno — registro pequeno de chaves vs.
retrofit total vs. catálogo por hash — e a implementação foi decidida sem
pedir a segunda leitura, porque nenhuma "dúvida" foi sentida no momento; era
só a hora de decidir. Por isso o gatilho agora é por MOMENTO, não por
sensação: **toda vez que uma investigação (sua ou de um agente) termina e o
próximo passo é decidir arquitetura entre 2+ caminhos, pare ali — antes de
implementar — e pergunte ao council.** Não espere a dúvida aparecer sozinha.

**Usar:**
- **Investigação que acabou de terminar e virou decisão de arquitetura**
  (o gatilho mais perdido até agora — ver acima).
- Decisões de arquitetura com tradeoffs reais (qual lib, qual design pattern).
- Debugging dead-end (já tentou 2+ vezes, nada bateu).
- Cross-check de segurança/performance/maintainability em mudança grande.
- "Estou em dúvida entre A e B, o que o council acha?"
- Qualquer dúvida real, mesmo pequena — o custo zero já resolveu a hesitação.

**NÃO usar:**
- Implementação mecânica (uma linha, um fix óbvio) — não é limite de cota,
  é que não há pergunta real ali para perguntar a ninguém.
- Perguntas com resposta única e clara.
- Decisões de código deste projeto que dependem do **estado do jogo** —
  council é externo, **não tem acesso à memória do bot, ao graphify nem
  aos logs JSONL**. Para debugging real do BlazesBot: graphify + logs.

**A resposta é insumo, nunca veredito.** Trate todo retorno do council como
material de análise, não como verdade absoluta:
- Avalie criticamente os pontos levantados — um assento pode estar certo,
  errado, ou certo pela razão errada.
- Compare as respostas dos assentos entre si e contra a alternativa que você
  já tinha em mente antes de perguntar.
- Teste a solução escolhida contra o cenário mais extremo que ela precisa
  aguentar antes de aplicar — o council opina sobre o caso geral; quem conhece
  o caso extremo deste projeto (memória, offsets, o que já reprovou em
  `docs/decisoes/`) é você.
- A decisão final é sempre sua. Concordância entre assentos não é prova —
  é só mais um dado. Os 3 assentos da OpenRouter hoje são 3 modelos distintos
  (tabela acima), então concordância entre eles não é o mesmo modelo
  respondendo duas vezes — mas isso muda se `OPENROUTER_MODELS` for editado
  para repetir um id.

## Como invocar

```
# Padrão: usa o roster de COUNCIL_PROVIDERS
/claude-council:ask "Should I use UUID or BIGINT primary keys here?"

# Forçando assentos específicos
/claude-council:ask --providers=openrouter-1,codex "Review this design"

# Com lentes (roles)
/claude-council:ask --roles=balanced "Compare these two strategies"

# Debate em duas rodadas (cada assento vê os outros e rebate)
/claude-council:ask --debate --providers=openrouter-1,codex "..."

# Verificar o que está de pé
/claude-council:status
```

Direto pela shell (sem slash command):
```bash
set -a; source .claude/council.env; set +a
cd ~/.claude/plugins/cache/hex-claude-marketplace/claude-council/2026.9.9
bash scripts/query-council.sh --providers=openrouter-1,codex -- "Your question"
```

## Onde mora cada peça da configuração

- **`.claude/settings.json`, bloco `env`** — `COUNCIL_PROVIDERS` e
  `OPENROUTER_MODELS`. O Claude Code exporta esse bloco para todo Bash e todo
  hook, então o council já nasce com o roster certo. **Nada de segredo aqui:
  este arquivo é versionado.**
- **`~/.claude/settings.json` (settings GLOBAL do usuário), bloco `env`** — a
  `OPENROUTER_API_KEY`. Fica fora de qualquer repositório, então não há risco de
  commit, e vale para toda sessão de Claude Code sem cerimônia nenhuma. Medido:
  os 3 assentos gratuitos passaram a responder **sem** sourcear nada. Antes disso
  a chave só vivia no `council.env` e um turno normal tinha **só o codex** de pé
  (`Error: OPENROUTER_API_KEY not set` nos outros três).
- **`.claude/council.env`** — `OMNIROUTE_API_KEY` e `OMNIROUTE_MODEL`. Decisão
  deliberada de não subir para o global: é infraestrutura local do usuário, não
  algo que toda sessão de Claude Code devia herdar sem pensar. **Ignorado pelo
  git**; carregar com `set -a; source .claude/council.env; set +a` só quando
  quiser o OmniRoute.
- **`.claude/council.env.example`** — o mesmo template, sem chave, versionado.
- **`.claude/council-stop-gate.json`** — o Stop hook (abaixo).

## Stop-gate (revisão automática do diff) — DESLIGADO

O que é: um hook de `Stop` que, no fim de cada turno, pega o `git diff HEAD` e
manda para um provedor revisar. Se o revisor responder BLOCK, o turno não fecha
— a IA é obrigada a continuar trabalhando no que ele apontou.

**Está `"enabled": false`** em `.claude/council-stop-gate.json`. O arquivo fica
no lugar, com `provider` e `max_iterations` já ajustados, para ligar trocando uma
palavra.

**Por que desligado, medido em 06/09/2026:** ele só se cala em árvore limpa
(`[[ -z "$DIFF" ]] && exit 0`), e **esta árvore nunca está limpa**. Há alteração
não commitada em `web/main.js`, `web/style.css`, `web/index.html` e
`.claude-flow/` desde 05/09 — **8.595 linhas em 5 arquivos**. O gate mandaria
esse diff velho inteiro para revisão no fim de **todo** turno, sem relação
nenhuma com a tarefa em curso: latência de até 120 s e risco de bloqueio por
ruído, para revisar o que ninguém pediu.

Some o motivo se essa sujeira for commitada ou descartada. Mesmo aí o ganho é
pequeno: pela regra 0 do `CLAUDE.md` (**toda alteração ⇒ commit no mesmo passo**)
a árvore deveria estar limpa ao fim do turno, então o gate ficaria mudo — e
quando falasse, seria justamente porque a regra 0 já tinha sido violada.

**Se um dia ligar:** `provider` fica em `codex`. Com codex o diff não sai da
assinatura já autenticada da máquina. **Nunca aponte para `openrouter`** — lá o
diff é revelado duas vezes, à OpenRouter e ao upstream que serve o modelo. O
assento do OmniRoute também não serve aqui: `OMNIROUTE_API_KEY` mora no
`council.env`, que o hook não carrega.

Salvaguardas do gate, quando ligado: não roda em árvore limpa, não se re-dispara
numa continuação que ele mesmo provocou, bloqueia no máximo `max_iterations`
vezes por sessão, e **qualquer falha do revisor libera o Stop** (falha aberta,
`jq` ausente incluído).

## Princípio de uso neste projeto

- Council **complementa** graphify, INVARIANTES e REGRAS — **não substitui**.
- Para qualquer decisão sobre o jogo: graphify + memória primeiro; council
  só se a dúvida for metodológica/arquitetural.
- `task-observer` continua sendo a meta-skill auto-invocada para observar
  padrões. Não acionar o council a partir de observação do task-observer.

## Limitações conhecidas

- Sem `tmux` no host Windows → streaming side pane indisponível; o council
  cai no renderer perl/Rich (output bufferizado no terminal).
- `jq` é obrigatório (scripts falham sem ele). Já resolvido: jq 1.8.2 em
  `~/.local/bin/jq.exe`, que está no PATH do usuário.
- O README do plugin cita flags `--list-default`, `--list-default-models` e
  `--list-available` no `check-status.sh` que NÃO existem na 2026.9.9.

# Skill: i18n (interface em PT-BR / EN / ES)

Mecanismo central de tradução da interface — texto deixa de ser fixo no
HTML/JS e passa a vir de um dicionário único por chave.

- **Fonte:** `blazesbot/locales/traducoes.json` — `{"chave": {"pt-br": "...",
  "en": "...", "es": "..."}}`. PT-BR é obrigatório em toda chave; EN/ES podem
  faltar sem quebrar nada.
- **Resolução:** `blazesbot/core/i18n.py` (`core/` porque não sabe que
  ecossistema existe — a web e o log usam o mesmo módulo). `traduzir(chave,
  idioma)` cai para PT-BR se o idioma não existe ou a chave não tem entrada
  nele; se a própria chave não existe, devolve `[chave]` em vez de lançar —
  testado em `tests/test_i18n.py`, inclusive o caso real de fallback
  (`diag_dpapi_indisponivel` não tem `"es"` de propósito).
- **Config:** `BotConfig.idioma` (`data/config.json`), default `"pt-br"`.

## Onde cada interface está (estado em 29/09/2026)

- **Web (`web/src-v3/`, Vue 3) — todo texto PRÓPRIO da interface passa por
  `t()`** do `web/src-v3/composables/useI18n.js`: as 6 seções (Contas, Cliente,
  Estatísticas, Quedas, Log, Diagnóstico), o painel de edição com as 5 abas,
  a confirmação, todo aviso, `title`, placeholder, `alt` e `aria-label`. O
  seletor de idioma fica na barra de título (`TitleBar.vue`) e chama
  `Api.definir_idioma` (aplica na hora, grava no `config.json`);
  `constantes.traducoes` manda os 3 idiomas já resolvidos de uma vez (sem
  round-trip ao trocar).
- **A troca de idioma não precisa re-renderizar nada à mão.** O idioma é
  estado REATIVO do `useI18n`: todo `t()` em template ou `computed` se
  recalcula sozinho — inclusive o editor aberto no meio da troca, que no
  legado exigia rebuscar e repreencher o formulário. Chave usada tem de
  existir no dicionário: travado por `tests/test_vue_chaves_de_traducao.py`.
- **A PyQt6 saiu em 25/09/2026**, e com ela a pendência que morava aqui (o
  idioma nunca foi plugado nela). A web é a única interface.

## O que continua em PT-BR fixo, e por quê (pendência real, não esquecimento)

Tudo abaixo é texto **composto no Python**, não na interface — traduzi-lo
exigiria mudar a fonte, não a tela, e a decisão de arquitetura é maior que
"adicionar mais uma chave". Cada item foi deixado de propósito, com o texto
em PT-BR passando direto (`r.erro`, `r.resumo` etc., sem tradução):

- **Conteúdo do Log — mecanismo IMPLEMENTADO, catálogo PARCIAL** (diretiva do
  usuário, 07/09/2026: "só o que é visto pelo usuário, e só a partir da
  troca — log já gravado fica como está"). Ver "Log: só o que é gerado a
  partir da troca" logo abaixo para como funciona e como estender.
- **Histórico de Quedas**: `q.rodando_texto`, `q.motivo_texto`,
  `q.fazendo_texto`, `q.onde_texto`, `q.quando_texto` vêm PRONTOS de
  `core/quedas.py::amigavel()`. Mesma pendência do Log, em miniatura.
- **Cards de Estatísticas**: `c.rotulo` de cada card vem de `stats_diarias.py`
  via `_App.constantes()`/`stats_conta`.
- **Opções de resolução/montaria/bolsas/cliques de venda**: os RÓTULOS
  completos (`"90%   (1.0x)"`, `"1 bolsa   (10 espaços)"`) são montados em
  `_App.constantes()`, não na Web.
- **Resumo dos testes de Diagnóstico**: `r.resumo_curto` (amostragem de
  cliques) e `r.resumo` (conferência de exclusão) vêm prontos de
  `amostragem_de_cliques.py`/`afericao.py`. Só o texto ao REDOR (toasts de
  início/erro) foi convertido.

## Log: só o que é gerado a partir da troca (implementado em 07/09/2026)

Diretiva do usuário, mais estreita do que "traduzir todo o log": **linha já
escrita fica exatamente como foi gravada; só o log GERADO depois da troca de
idioma sai no idioma novo.** Não existe (e não faz sentido existir)
retradução do que já está na tela ou no arquivo — histórico é histórico.

- **Sem tocar nenhuma das ~775 chamadas** `log.info/warning/error(...)`
  espalhadas por `bot/`, `bot/bc/`, `bot/app/`, `bot/hh/`, `core/`. O
  TEXTO-FONTE de cada chamada (ex.: `"Revivendo"`, `"Não consegui salvar a
  configuração: %s"`) já É a chave — não existe um nome de chave separado
  para inventar por call site.
- **Fonte:** `blazesbot/locales/logs.json` — `{"template pt-br exato":
  {"en": "...", "es": "..."}}`. Diferente de `traducoes.json`, aqui **não há
  PT-BR dentro do valor**: a própria chave já é o PT-BR.
- **Resolução:** `blazesbot/core/i18n.py` —
  `definir_idioma_do_log(idioma)` / `idioma_atual_do_log()` guardam o idioma
  do log como **estado do processo** (não da UI — os call sites de log rodam
  nas threads dos supervisores, sem acesso a `BotConfig`).
  `traduzir_mensagem_de_log(template)` faz o lookup pelo texto-fonte; sem
  entrada no catálogo, ou catálogo sem aquele idioma, devolve o `template`
  **inalterado** — é assim que as chamadas ainda não catalogadas continuam
  saindo em PT-BR sem quebrar nada.
- **Ligação:** `blazesbot/web_app.py::_LogHandler._formatar()`. Troca o
  TEMPLATE da mensagem pela tradução e refaz o `%`-substituição com os
  MESMOS args — nunca muta `record.msg`/`record.args`, porque outro handler
  no mesmo logger (o log de dev, se algum dia existir um) recebe o MESMO
  objeto `record` e tem que continuar vendo o PT-BR original. Testado em
  `test_log_traduzido` (removido em 06/10/2026), inclusive a garantia de não-mutação.
  `_App.__init__` acerta o idioma do log a partir do `config.json` salvo
  (log já sai certo desde a primeira linha, sem esperar o usuário reabrir o
  seletor); `_App.definir_idioma()` atualiza a cada troca.
- **Cobertura (05/12/2026): todo log de tela catalogado, 1571 modelos** em
  `en`/`es`. Mensagem nova de tela entra no catálogo no mesmo passo.
- **Mensagem com valor é modelo fixo + argumentos**
  (`log.info("Time: esperando [%s].", nomes)`), nunca f-string nem `+`: senão o
  texto não bate com a chave e sai em português. Os ajudantes que repassam ao
  log (`_status`, `_ir_para`, `_falhar`, `_info`, `_warn`, `_log_once`) aceitam
  `*args`; ajudante novo faz o mesmo. Prefixo/sufixo que o ajudante cola
  (`"HH: "`, `"PCP: "`, `" (falha %s)"`) faz parte da chave.
- **Limite:** o VALOR que entra no `%s` (motivo de exceção, nome de função,
  rótulo de etapa) sai como veio, em português. Paridade de marcadores travada
  por `tests/test_i18n.py`.
- **Para catalogar uma mensagem nova:** copie o texto-fonte EXATO (grep no
  `.py`, nunca de memória — um espaço ou acento diferente não bate a chave e
  a mensagem some do catálogo em silêncio, sem erro), adicione a entrada em
  `logs.json` com `en`/`es`, e pronto — nenhum código muda. Mensagens com
  `%s`/`%.0f%%` no meio da frase: mantenha os placeholders na MESMA posição
  em toda tradução (reordenar argumento por idioma não é suportado; é
  `%`-formatting posicional, não nomeado).
- **NÃO cataloga:** `log.debug(...)` (em produção o logger fica travado em
  `INFO+` — `web_app.definir_nivel_log` —, então debug já não chega à tela
  do usuário final) nem mensagens que carregam payload estruturado em vez de
  prosa (ex.: `core/cronometro.py` loga um `json.dumps(...)` inteiro).

## Armadilhas reais encontradas (guarde antes de estender)

- **Texto que muda com o estado do bot sai de um `computed` com `t()`**, nunca
  de texto montado uma vez e guardado: o `computed` recalcula quando o estado
  (poll de 1,5 s) OU o idioma mudam. No legado, `#estado-roda` era reescrito à
  mão a cada poll, e um `data-i18n` ali era sobrescrito meio segundo depois.
- **Variável local chamada `t` derruba a tradução em silêncio.** Um `const t`
  (ou parâmetro `t`) no mesmo escopo SOMBREIA o `t()` do `useI18n`, e toda
  chamada `t("chave")` ali vira `TypeError`, não erro visível na tela — no
  legado foi `const t = est.total || {}` dentro de `atualizarEstado`, achado
  testando de verdade. Ao escrever `t(...)` novo, confira que não há `const
  t`/`let t`/parâmetro `t` no escopo.
- **Trecho com HTML embutido (`<code>`, `<b>`) usa `v-html="t(...)"`** — os
  parágrafos do Diagnóstico e os 3 avisos da aba HH são os únicos casos,
  cada um com o `eslint-disable` e o comentário do porquê; o HTML vem
  inteiro do dicionário, nunca de entrada do usuário, então não há risco de
  injeção.
- **Mensagem com valor embutido no meio da frase usa `t(chave, {parametros})`**
  — `t()` substitui `{nome}` no texto traduzido pelo valor correspondente.
  Nunca concatene o valor por fora (`t("x") + valor`): a posição do valor na
  frase muda de idioma para idioma (`{n} contas` vs `{n} accounts`).

# Skills de UI/UX (29/09/2026) — obrigatórias em qualquer melhoria de view

A web é **Vue 3 + Tailwind v4** desde 29/09/2026 (decisão do usuário; a
troca está em `docs/decisoes/interface.md`, "A troca"): `web/src-v3/` com os
componentes `.vue` é a ÚNICA tela. As cópias de referência do legado
(`web/index.legacy.html`, `web/main.legacy.js`), a v1 e a v2 foram apagadas
em 13/10/2026.

Instaladas via `npx skills add` (vercel-labs/agent-skills, mesma ferramenta
do `find-skills`) em **`.agents/skills/`** — local diferente de
`.claude/skills/` porque é onde a própria CLI instala; symlink automático
pro Claude Code. **Gitignored** (`.agents/skills/` no `.gitignore`): o que
fica versionado é `skills-lock.json` (fonte + hash de cada skill), e
reinstala com `npx skills experimental_install`.

- **`design-taste-frontend`** (`Leonxlnx/taste-skill`, variante padrão v2
  entre 13 disponíveis no repo) — julgamento de design geral: lê o brief,
  infere a linguagem visual, evita cara de IA genérica. Sem preset estético
  fixo (soft/minimalist/brutalist) — decisão explícita do usuário de não
  travar uma direção agora.
- **`redesign-existing-projects`** (mesmo repo) — a variante certa aqui
  porque o BlazesBot **já existe**: audita o que já tem antes de propor,
  não greenfield.
- **`full-output-enforcement`** (mesmo repo) — contra saída truncada/com
  placeholder em geração de componente grande.
- **`design-motion-principles`** (`kylezantos/design-motion-principles`) —
  motion/interação, 2 modos (criar / auditar animação existente), 3 lentes
  ponderadas por contexto (Emil Kowalski = contenção, Jakub Krehel = polimento
  de produção, Jhey Tompkins = experimentação). **Framework-agnóstica** — os
  `ecc:motion-foundations/ui/patterns/advanced` que o ECC já traz são presos a
  React/Next.js (`motion/react`, hooks tipo `useAnimate`), não servem pro Vue.
  Verificado antes de instalar (mesmo cuidado do `superpowers`): `ecc:taste`
  também existe, mas é sobre vídeo musical/edição, sem relação com UI.

**Diretriz permanente:** toda tarefa que mexe em `web/` pra melhorar a
experiência visual (não só corrigir bug) invoca `design-taste-frontend`
(ou `redesign-existing-projects` se o alvo já existir) e, se envolver
transição/interação, `design-motion-principles` junto.

## `VoltAgent/awesome-claude-design` — não é skill do Claude Code

É uma coleção de 68 arquivos `DESIGN.md` para o **Claude Design**
(`claude.ai/design`), produto diferente da Anthropic (workspace de design
na web, não o Claude Code) — não tem instalação aqui. O único
aproveitamento possível é copiar um `DESIGN.md` específico pro repo como
referência de linguagem visual pra eu ler ao mexer na UI; nenhum foi
escolhido ainda.

## Skills que se aprimoram (diretriz permanente do usuário — 15/11/2026)

Objetivo: cada skill se ajusta, uso após uso, ao jeito como este projeto
trabalha. A regra curta está no `AGENTS.md`; o detalhe é este.

**Gatilho.** No fim de uma tarefa que usou uma skill, houve: (a) a skill
mandou fazer algo errado ou incompleto; (b) o usuário corrigiu o resultado;
(c) apareceu um jeito melhor que o descrito; (d) uma regra da skill foi
violada sem que nada a impedisse. Correção avulsa, que não se repete, não
conta.

**Onde editar.**
- As seis skills de engenharia (`fix-bug`, `implement-feature`,
  `plan-feature`, `review-code`, `simplify-code`, `verify-feature`): o
  arquivo canônico em `.agents/skills/<nome>/SKILL.md`. O de
  `.claude/skills/` é só ponteiro e não recebe lição.
- As skills próprias (`live-game-test`, `live-login-test`, `grilling-extras`,
  `analise-periodica-automacao`, `coordenar-sessoes`, `metodo-de-trabalho`,
  `blazesbot-ui-review`): o próprio `.claude/skills/<nome>/SKILL.md`.
  Na `live-game-test` (modular desde 07/12/2026), a lição de UM comando vai
  para o módulo dele em `references/`, junto do comando; o `SKILL.md` só
  recebe a que vale para todo comando.
- Skill de terceiros **versionada no git** (`systematic-debugging`,
  `receiving-code-review`, `find-docs`, `task-observer`): seção
  `## Lições aprendidas (BlazesBot)` no fim do arquivo. Quem atualizar a skill
  pela origem leva essa seção junto, verbatim.
- Skill **fora do git** (`vue-*`, `rea-*`, `design-*` etc.): não editar, porque
  sem commit não há como desfazer. A lição vira observação no log do
  `task-observer`.

**Formato** de cada item, no fim da seção:
`- **DD/MM/AAAA — título curto.** O que aconteceu → o que fazer agora.`
Ao entrar o primeiro item, apague a linha `_(nenhuma ainda)_`.
Lição que contradiz um passo do corpo corrige o passo no mesmo commit; o item
só registra o que mudou.

**Regras.**
- **Só acrescenta ou ajusta o trecho que falhou.** Se a lição contradiz uma
  regra do corpo da skill, corrija aquela regra no lugar (cirúrgico) e deixe
  o item dizendo o que mudou. Duas regras conflitantes no mesmo arquivo são
  pior que nenhuma.
- **Um assunto, um commit:** `docs(skill-<nome>): <lição>`. O git é o
  histórico de versões; não há campo de versão no arquivo.
- **Sem duplicar destino.** Fato do jogo vai para `docs/REGRAS-DO-JOGO.md`,
  porquê medido para `docs/decisoes/`. A skill guarda uma linha e o link.
- **Vai para o log do `task-observer`, não para a skill:** reestruturação,
  skill nova, mudança de método, ou lição que precisa da decisão do usuário.
- **Enxuta.** Passou de ~15 itens, a revisão semanal do `task-observer`
  incorpora os itens ao corpo da skill e esvazia a seção.

**Por que direto na skill, e não só no log.** O `task-observer` por padrão
só registra e espera a revisão. Aqui as skills do projeto estão no git, e o
commit por alteração é a rede de segurança: lição ruim se desfaz com
`git revert`. Esperar a revisão deixava a mesma falha se repetir nas sessões
do meio.

## `/goal` — loop até a condição de pronto (avaliado em 15/11/2026)

Comando nativo do Claude Code. Depois de cada turno, um avaliador confere a
condição escrita. **O avaliador só lê a conversa:** não roda comando nem abre
arquivo. Por isso a condição pede a saída do comando na conversa.
- **Serve para** tarefa mecânica e verificável: refatoração, lint, build.
  Exemplo: `/goal o portão de commit passa e o npm run build sai sem erro;
  mostre as duas saídas na conversa; pare depois de 20 turnos`.
- **Não serve para** comportamento no jogo. Pytest verde não prova nada lá
  (regra "contrato, não espelho"); a prova é o log e a rodada ao vivo.
- `/goal` sozinho mostra o status; `/goal clear` remove. Vale só para a sessão.

**Reprovado no mesmo dia** (pacote "orquestrador + executor"): a sessão
principal como agente com ferramentas restritas (perde `Skill` e MCP);
executor Haiku com Edit (o `ajudante-haiku` é só leitura de propósito);
`effortLevel` fixo em xhigh; `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=40` (compacta
cedo demais com o AGENTS.md de ~32k); `memoria/plano.md` (duplica o
`TAREFAS.md`). A premissa de economia também não se sustenta: o próprio
artigo da Anthropic mede ~15× mais tokens no multiagente, e a medição local
(800 subagentes) já define quando delegar.

## Texto movido do AGENTS.md em 06/11/2026 (verbatim)

Saiu do `AGENTS.md` para não pesar em toda sessão (e em todo subagente).
O `AGENTS.md` guarda o resumo com os gatilhos; aqui fica o texto integral.

**Estado em 06/11/2026:** os gatilhos dos agentes abaixo são o texto ANTIGO
(por extensão de arquivo). Valem os do `AGENTS.md`, por RISCO. Os quatro agentes de
`.claude/agents/` foram reescritos para o BlazesBot: PT-BR, somente leitura (sem
Write/Edit), contrato essencial embutido, `maxTurns`, e
`e2e-runner` em `haiku`. Medição e rollback: `docs/CLAUDE_TOKEN_EFFICIENCY_AUDIT.md`.

### Segunda opinião: `claude-council` (diretriz permanente — 06/09/2026, gatilho reforçado 07/09/2026)

**13/10/2026 (decisão do usuário): os gatilhos abaixo continuam, mas o
provedor padrão passou a ser o hive-mind do `ruflo`; o council entra quando o
usuário pedir** — tabela em `docs/SKILLS.md`, seção "`ruflo` inteiro".

Peça uma segunda opinião ao council **sempre que a dúvida for real, sem se
policiar por custo** — o roster default é zero-custo (ver `docs/SKILLS.md`).
**"Dúvida real" não é para sentir, é para reconhecer em DOIS momentos
concretos, que não podem passar batido:** (1) o instante em que uma
investigação — sua ou de um agente — termina e vira decisão de arquitetura
com 2+ caminhos plausíveis, **antes** de escrever o código, não depois; (2)
debugging que já falhou 2+ vezes sem bater. Terminou de investigar e o
próximo passo é decidir "como implementar" — isso já é o gatilho, mesmo que
nenhuma dúvida explícita tenha sido sentida. A resposta é **insumo para
análise, nunca veredito**: avalie criticamente os pontos levantados, compare
com abordagens alternativas e teste a solução escolhida contra o cenário
mais extremo antes de aplicar — a decisão final é sempre sua, não do
council. Ele é externo: **não tem acesso à memória do bot, ao graphify nem
aos logs** — não substitui essas fontes para decisão sobre o estado do jogo.
Contrato completo, assentos ativos e quando NÃO vale a pena invocar:
`docs/SKILLS.md`, seção "claude-council".

### Skills instaladas no projeto (`.claude/skills/`)

- **`find-docs`** (Context7) — documentação atual de biblioteca externa.
- **`task-observer`** — meta-skill auto-invocada: observa a sessão e propõe
  skills/melhorias. Custo aceito: 24 KB de SKILL.md por sessão de trabalho.
- **`find-skills`** (vercel-labs) — acha e instala skill nova quando falta
  capacidade real. Invocar sozinho ao notar a lacuna, não só se pedirem.
- **`systematic-debugging`** e **`receiving-code-review`** (portadas de
  `obra/superpowers` 14/09/2026, plugin inteiro fica desligado — as outras
  12 skills dele duplicam ECC/regras já ativas) — a primeira antes de propor
  qualquer correção de defeito (causa raiz antes de remendo, 4 fases), a
  segunda ao avaliar o que `code-reviewer`/`security-reviewer`/`claude-council`
  apontam (verificar antes de implementar, nunca concordância performática).
- **`vuejs-ai/skills`** (13/10/2026, 8 skills `vue-*` + `create-adaptable-composable`,
  `.agents/skills/`, fonte em `skills-lock.json`) — `vue-best-practices` em
  qualquer `.vue`/Pinia/Router. **A web é JS com `<script setup>`, não TS:** a
  recomendação de TypeScript da skill NÃO vale como motivo para migrar.
- **`metodo-de-trabalho`** (16/11/2026, interna) — auto-invocada junto do
  `task-observer` (mesmo lembrete de SessionStart, `.claude/hooks/task-observer.txt`):
  manual de como planejar e executar uma tarefa em seis fases (entender,
  levantar o terreno, planejar, executar, verificar, fechar). Guarda só a
  ordem de pensar; regra do projeto fica no `AGENTS.md`. Lição entra no
  fechamento de cada tarefa; a poda é o passo 5 da
  `analise-periodica-automacao`. Teto de 9 KB, por ser lida em toda sessão.
- **`coordenar-sessoes`** (15/11/2026, interna) — protocolo para 2+ sessões
  do Claude Code no mesmo repositório: divisão de arquivos no documento de
  passagem, mensagem curta e rara (economia de token), reabrir exclusivo.
- **`live-login-test`** (13/10/2026, interna) — roteiro obrigatório para
  validar login/relogin AO VIVO numa conta com o bot rodando as outras:
  processo elevado, log próprio, e conferência do estado compartilhado depois.
- **`live-game-test`** (07/11/2026, interna) — teste EM TEMPO REAL no jogo
  conduzido pela IA sem o desenvolvedor: `scripts/rodar.ps1` sobe
  `scripts/sonda.py` elevada; `estado` lê todas as contas pela memória,
  `tecla` pausa SÓ a conta testada (`core/pausa_de_teste`), envia por `Input`,
  confere o efeito na memória e grava PNG. Nasceu de uma regra genérica de
  "teste em tempo real" da qual foram REPROVADOS: foco de janela/`pygetwindow`,
  `pydirectinput`/SendInput (cursor e foco físicos, sem conferência de PID),
  screenshot como leitura principal e "o terminal já é admin". Teste novo
  estende a sonda, não vira script avulso.
- **`grilling-extras`** (25/09/2026) — complemento **obrigatório** das sessões
  de grilling (`mattpocock-skills:grilling`/`grill-me`), que é plugin e não
  aceita edição durável: pergunta o que é DOMÍNIO, anuncia para veto o que é
  ENGENHARIA, e só leva ao council as de engenharia. Carregar junto, sempre.
- **`design-taste-frontend`, `redesign-existing-projects`,
  `full-output-enforcement`, `design-motion-principles`** (29/09/2026,
  `.agents/skills/` — reinstala com `npx skills experimental_install`,
  fonte em `skills-lock.json`) — **obrigatórias em qualquer tarefa que
  melhore a view do sistema** (a web é Vue 3 + Tailwind desde 29/09/2026,
  decisão do usuário): a 1ª e a 2ª cobrem julgamento visual (a 2ª quando o
  alvo já existe, como aqui), a 3ª evita saída truncada, a 4ª cobre
  interação/animação (framework-agnóstica — os `ecc:motion-*` são presos a
  React/Next.js, não servem pro Vue). Contrato completo: `docs/SKILLS.md`.
- **`blazesbot-ui-review`** (22/12/2026, interna) — **obrigatória em toda
  alteração da view, por menor que seja** (usuário, 23/12/2026). Playwright na
  página do preview com o stub, fotos antes e depois. Em auditoria, lista por
  severidade em `arquivo:linha` e só edita depois de aprovada; em mudança que o
  usuário já pediu, o pedido é a aprovação. Vence as demais skills de design. O
  Playwright foi escolhido para auditar porque dá console e clique sem mexer na
  janela do usuário; o `preview-web.ps1` continua sendo a validação do commit.
- **`ui-ux-pro-max`** (`nextlevelbuilder/ui-ux-pro-max-skill`) e
  **`web-design-guidelines`** (`vercel-labs/agent-skills`), 22/12/2026 —
  consulta da `blazesbot-ui-review`; o `docs/INVARIANTES.md` vence as duas. A
  segunda traz as regras do `vercel-labs/web-interface-guidelines`, que não tem
  `SKILL.md` e por isso não instala sozinho. Ficam fora do git, em
  `.claude/skills/`; fonte em `skills-lock.json`.

### Agentes especializados do ECC: proativo, não sob pedido (diretriz permanente — 09/09/2026)

**Atualização 13/10/2026 (decisão do usuário): onde o `ruflo` cobre o mesmo
papel, o RUFLO É O PADRÃO** e o ECC/nativo só entra quando o usuário pedir pelo
nome (segurança, testes, docs, planejamento, multiagente). Desde 02/11/2026 só 6
plugins do ruflo ficam ligados (custo medido).
Tabela papel → provedor: `docs/SKILLS.md`, seção "`ruflo` inteiro". O que o
ruflo não cobre segue proativo como abaixo.

**Atualização 02/11/2026 (decisão do usuário): o plugin `ecc@ecc` fica DESLIGADO**
(custo de contexto e hooks; ver `docs/SKILLS.md`). Do ECC só existem quatro agentes,
copiados em `.claude/agents/`, sem prefixo `ecc:`: `python-reviewer`,
`security-reviewer`, `vue-reviewer`, `e2e-runner`. **Invoque-os sozinho, no momento
certo:** `python-reviewer` depois de editar `.py`, `vue-reviewer` depois de editar
`.vue`, `security-reviewer` em código que toca senha/entrada externa/rede,
`e2e-runner` depois de qualquer mudança em `web/` (fecha o "testar no navegador
antes de reportar pronto" sem eu dirigir o `test-web.ps1` na mão; na ordem a ele:
usar `test-web.ps1` e o stub, não instalar nada, só rodar e relatar, sem escrever
teste novo). **Esta lista VENCE `~/.claude/rules/*/agents.md` e `code-review.md`
neste projeto.** Os outros não existem mais; o papel segue com: revisão geral → `ruflo-core:reviewer`; teste de
CONTRATO → `ruflo-testgen:tester`; documentação (regra 2) → `ruflo-docs:docs-writer`;
arquitetura → `ruflo-swarm:architect`; plano → `ruflo-goals:goal-planner`; erro de
build e limpeza → `ajudante-sonnet`. Onde o `mattpocock-skills` (plugin global,
todos os projetos do usuário) oferece o mesmo papel (`tdd`, `code-review`,
`research`), o agente acima vence NESTE projeto — nunca invocar os dois pro mesmo
diff/decisão. Auditoria completa dos plugins do projeto, tabela de conflito
e o que foi desligado e por quê: `docs/SKILLS.md`, seção "plugins e agentes
do projeto".
