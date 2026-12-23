# Testes e validação

## Backend Python

Ambiente validado e recomendado: Windows e Python 3.15.2. O ambiente `.venv` preexistente pode continuar usando uma versão anterior; o ambiente `.venv-py315` isola o runtime atualizado sem apagá-lo. Dependências de execução ficam em `requirements.txt`; as de desenvolvimento (pytest, pytest-timeout e Ruff fixado) em `requirements-dev.txt`. O projeto já configura pytest e Ruff em `pyproject.toml`; não há ferramenta de tipagem configurada.

```powershell
.\.venv-py315\Scripts\python.exe -m pytest -q
.\.venv-py315\Scripts\python.exe -m ruff check .
```

Para validar no Python 3.15.2, use explicitamente:

```powershell
py -3.15 -m venv .venv-py315
.\.venv-py315\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv-py315\Scripts\python.exe -m pytest -q
.\.venv-py315\Scripts\python.exe -m ruff check .
```

`1-INSTALAR.bat` cria `.venv-py315`; `3-INICIAR-WEB.bat` prioriza esse ambiente
quando existe e mantém `.venv` como fallback. A cópia existente de `.venv` não é
apagada nem atualizada em massa.

Para uma alteração localizada, rode também os testes pertinentes ao contrato alterado. O hook `.githooks/pre-commit` executa o portão definido em `blazesbot/tools/portao_de_commit.py` sobre o índice exportado. O resultado dos testes não substitui validação ao vivo do jogo.

## Frontend

```powershell
npm run build
```

O repositório não declara Vitest, Vue Test Utils, ESLint ou Prettier como dependências do projeto. Não instale outra pilha de testes sem uma necessidade demonstrada. O controle estático Python também verifica aspectos da fonte Vue, mas não equivale a testes unitários Vue.

## Navegador / fluxo real da interface

O projeto inclui `test-web.ps1`, comandos npm `test:cdp*` e uso de `agent-browser` conectado a Chrome via CDP. O script abre o servidor Vite em `http://localhost:5173/v3.html` ou a página em `dist/v3.html`; `-Build` compila antes e `-Stop` encerra o Chrome gerenciado. Os caminhos de Chrome e workspace são locais a esta máquina, portanto o roteiro não é portátil sem adaptação.

Exemplos de comandos já definidos:

```powershell
npm run test:cdp
npm run test:cdp:build
npm run test:cdp:dist
npm run test:cdp:stop
```

Use o navegador para mudanças visuais e fluxos completos quando a instalação local estiver disponível. Não invente usuários, não use credenciais reais em testes automatizados e não instale dependências durante a validação sem autorização. Registre captura/log como evidência quando aplicável.

## Roteiro de verificação por área

Verificação é o que fecha a tarefa: quem muda uma área prova o efeito pelo
caminho abaixo e relata o que conferiu. Quem descobrir um jeito novo e
repetível de verificar uma área acrescenta a linha aqui **no mesmo passo**
(skill `verify-feature`) — assim a próxima sessão não redescobre. Texto de log
que prova ou derruba uma etapa vira linha em `MARCADORES`, no topo de
`blazesbot/tools/verificar_rodada.py` (o único lugar do critério).

| área | como verificar | o que isso NÃO prova |
|---|---|---|
| qualquer commit | portão `.githooks/pre-commit` (ruff + a suíte inteira) | comportamento no jogo |
| `web/` | `npm run build` (o hook de pós-edição já roda) + `tests/test_dist_atualizado.py` | fluxo de tela |
| **toda alteração de view** (HTML/CSS/JS em `web/`) — OBRIGATÓRIO (usuário, 30/11/2026) | skill `blazesbot-ui-review` antes de editar (23/12/2026), com a rolagem medida em 1184×761; depois `.\preview-web.ps1` (idempotente): sobe o Vite 5173 com recarga ao vivo, troca o i18n do stub pelo atual (`web/preview/stub_i18n.py`) e abre janela Vivaldi `--app` com CDP 9222 em 1200×800 (o usuário vê ao vivo). `-Aba <nome> [-Conta <índice do botão Editar>] -Foto <png>` abre o editor na aba, devolve `rolagem` (px que passam da altura) e grava a foto; `-Recarregar` depois de mudar chave i18n. Mais comandos: `node web/preview/cdp.mjs eval "<js>"`. Validar: olhar a foto, rolagem 0 quando cabia, nada cortado/vazando, estados ligado/desligado. Só então commitar | dados atuais (stub de 17/10/2026) e o WebView2 real |
| auditoria de UI/UX, estados que o stub não mostra (conta parada, erro, lista vazia) | skill `blazesbot-ui-review`: Playwright em `http://localhost:5173/dev-local/v3.html`, 1184×761, trocando `window.pywebview.api.<método>` na página; tela com textos crus (`btn_iniciar`) e console limpo = falta a bridge | métodos que não existem no backend (o stub responde `ok` a tudo) e o WebView2 real |
| fluxo de tela / ponte pywebview | `test-web.ps1 -Dist -NoWait` + `agent-browser` (agente `e2e-runner`); stub em `web/dev-local/_stub.js`, gerado de dados reais — não colar em relatório | WebView2 real e o backend vivo |
| layout do editor / aba nova (sem `agent-browser`) | nesta máquina: `python -I web/dev-local/montar_dist_teste.py . <pasta>` monta uma cópia do `dist/` com o stub e o i18n atual (o stub tem dicionário velho; a tela quer `{idioma: {chave: texto}}`), `python -m http.server 5199 --directory <pasta>` e Chrome headless na CDP 9333; medir `scrollWidth` × `clientWidth` da barra de abas em 1200×800 (15/11/2026: 8 abas, 1018 de 1018 px) | dados atuais (o stub é de 17/10/2026) e o backend vivo |
| camadas `core/`/`bot/`/`bc/`/`app/` | `tests/test_ecossistemas.py` | — |
| coordenadas | `tests/test_coords.py` | resolução diferente no PC do testador |
| tempos | `python -m blazesbot.core.indice_de_tempos` + `tests/test_indice_de_tempos.py` | se o tempo é suficiente no jogo |
| login/relogin | skill `live-login-test` (uma conta, processo isolado) | as outras contas em paralelo por horas |
| comando/mecânica no jogo, ao vivo | skill `live-game-test`: `estado` antes e depois, `tecla` com pausa só da conta testada; veredito no `resultado.json` + PNG | efeito que nem a memória nem a tela mostram |
| FPS por local/fase (porta da BC) | `saude <conta>`: correlacionar os timestamps de saude.jsonl com logs/dev/blazes-dev.jsonl; excluir períodos fora do local/fase e segundos de transição do limite; comparar o foco nos períodos estáveis | causa exata da diferença ou efeito sobre o número de entradas |
| BC, HH, PCP, APP no jogo | `python -m blazesbot.tools.verificar_rodada --desde "AAAA-MM-DD HH:MM"` (ou `--horas N`, `--conta X`): por conta, fases, contagem dos marcadores, quedas e ERROR/WARNING mais repetidos — ler isso em vez do log inteiro; depois, rodada ao vivo feita pelo usuário | se a rodada foi boa: o resumo não julga |
| disputa de entrada da HH | calcular tentativas/s pelos marcadores `Ainda do lado de fora da HH depois de N tentativas (T s)`; `HH entrada: npc_id=...` só deve reaparecer quando NPC, modo ou posição mudarem | se uma vaga abriu durante a janela e o servidor aceitou a entrada |
| aceite da conta de reset | correlacionar no log do aceitador `Tentando aceitar convite` com `Ok medido` e no log de quem convidou `Time formado` | os logs não provam que nenhum clique manual ocorreu |
| navegação (HH e BC) | `python -m blazesbot.tools.relatorio_da_rota --desde AAAA-MM-DD` (tempo perdido por par de waypoints) e `analisar_trilha` (paradas por coordenada) | se a rota nova é melhor no PC de outro testador |
| diagnóstico para IA e estratégias | `python -m blazesbot.tools.relatorio_ia` (`--retroativo` para log antigo, `--pasta <logs de um amigo>`): conferir que o ponto mexido saiu do ranking ou caiu; `python -m blazesbot.core.diagnostico_ia` mede o custo por registro (meta: abaixo de 5 µs); `tests/test_diagnostico_ia.py`, `tests/test_estrategias.py`, `tests/test_relatorio_ia.py`; ao vivo, `logs/ia/diagnostico.jsonl` (1 linha + resumo por chave) e `data/estrategias/<login>.json` | que o defeito apontado foi consertado: o relatório ranqueia, não conserta |
| hooks de `.claude/hooks/` | rodar o comando exato do `settings.json` via bash, fora da raiz, com `CLAUDE_PROJECT_DIR` e um payload JSON no stdin; conferir código de saída e stdout/stderr | o hook disparando no Claude Code |

## CWC ao vivo

Rodar com o usuário, lendo o log com `rg "CWC" logs/dev/blazes-dev.jsonl`. Os
passos 1 a 3 passaram em 19/12/2026; as salas (3) se repetem sozinhas com a sonda
`salas_cwc`. Na ordem:

1. **Entrada:** Panda, Fay para Black Iron Mine Camp
   (`traffic:Station?from=57&to=71`), trilha do portal e "CWC: dentro da cave."
2. **Floating Soul** depois do 1º chefe: cair em Butcher Hell.
3. **Souls:** para cada guardião, ida ("Yes!") e volta ("Yes."), com o
   `NpcDialog:duel?npc=` confirmado pela posição. Conferir o Water.
4. **Rodada completa:** os 4 chefes, "morto" no log de cada um, e a conta parada
   dentro da cave no fim. Anotar o que está em `docs/decisoes/cwc.md`, "O que
   medir".
5. **Reconferir o Hollow** numa rodada inteira: o andador, a conversa, o time,
   a luta e o coordenador são compartilhados.
6. **Dice:** time em Dice na porta e "dado" no log quando cair item; conferir a
   mochila de quem ganhou.
7. **Fada** em só cura, dano e híbrido: cura gente de fora do bot e, no híbrido,
   volta a atacar depois.
8. **F12 no Hollow e na CWC:** "tecla 'F12' SOLTA" ao entrar na cave, com os aliados
   na tela, e "PRESA" ao sair.

## Leitura dos resultados

Relate cada comando como aprovado, reprovado, não executado ou bloqueado. Inclua o comando e a causa concreta. Se não houver WebView2/cliente do jogo, declare a validação ao vivo pendente em vez de inferir que o fluxo funciona a partir de pytest ou build.
