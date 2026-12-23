# Porquê medido — CLI-Anything em testes

Contexto: o bot roda por horas em várias contas e defeito só aparece depois.
Testar chamando `python -m` ou `python script.py` valida um caminho que o
usuário nunca usa: o usuário inicia o bot pelo `3-INICIAR-WEB.bat` / WebView2 e
pela ponte `blazesbot/web_app.py`. Um teste que não passa pelo CLI gerado testa
código que não é o que executa.

Por que CLI-Anything é obrigatório em todo teste:

1. Mesma porta de entrada do usuário: o teste opera o jogo exatamente como o
   usuário opera — comando de terminal, saída JSON, REPL. Não há diferença entre
   "ambiente de teste" e "ambiente de produção".
2. Saída estruturada: `--json` dá dado para máquina; o relato do teste é o JSON,
   não impressão de tela interpretada à mão.
3. Agent-native: qualquer agente (live-game-test, e2e-runner, live-login-test)
   chama o mesmo CLI, sem adaptação por ambiente.
4. Não há atalho: "só um teste rápido direto no Python" é proibido porque esconde
   falhas que só aparecem na camada do CLI (argumentos, env, PATH, REPL).

Como aplicar:
- Instale o hub: `pip install cli-anything-hub`.
- Gere o CLI do bot: `cli-hub install blazesbot` (ou o nome do harness do
  projeto), que instala `cli-anything-blazesbot` no PATH.
- Todo ponto de teste chama `cli-hub launch blazesbot` ou
  `cli-anything-blazesbot ... --json`.
- O teste falha se invocar `python` diretamente no código do bot.

O teste que guarda a porta: `tests/test_cli_anything_em_teste.py` confere que
cada ponto de entrada de teste chama o CLI gerado e não o interpretador direto.
