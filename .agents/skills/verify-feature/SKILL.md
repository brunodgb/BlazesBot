---
name: verify-feature
description: Verifique uma alteração com os testes, build e fluxos reais já disponíveis no projeto e reporte evidências sem afirmar resultados não observados.
---

# Skill interna do BlazesBot

1. Consulte o "Roteiro de verificação por área" de `docs/TESTING.md` e o escopo da alteração (as regras do `AGENTS.md` já estão no contexto). Inspecione os testes e scripts existentes antes de escolher comandos.
2. Execute primeiro a validação mais diretamente relacionada; amplie conforme o risco e as regras do projeto.
3. Para Python, use pytest/Ruff e o portão de commit já configurados. Não crie testes-espelho de constantes, ordem de chamadas ou implementação; preserve os testes de contrato definidos em `AGENTS.md`.
4. Para mudanças em `web/`, gere o build com `npm run build`. Quando interface ou fluxo completo mudar, use o roteiro CDP existente em `test-web.ps1` e `agent-browser`, sem instalar ferramentas.
5. Verifique o fluxo completo pertinente, incluindo carregamento, erro, resposta da ponte e casos extremos. Use somente fixtures/dados isolados existentes; nunca credenciais ou dados de produção.
6. Registre cada verificação como **aprovada**, **reprovada**, **não executada** ou **bloqueada**, com comando, resultado observado e motivo. Inclua caminho de evidência/captura quando houver.
7. Diferencie o que um teste automatizado provou do que ainda depende de execução no Windows, WebView2 ou jogo real. Pytest verde sozinho não comprova comportamento ao vivo.
8. Faça uma conferência final de regressões e dos arquivos alterados antes de relatar.
9. Descobriu um jeito novo e repetível de verificar a área (comando, campo de log, tela)? Acrescente a linha no roteiro de `docs/TESTING.md` no mesmo passo.

Não esconda falhas nem converta bloqueio em aprovação. Se um comando não estiver configurado ou depender de serviço/ambiente ausente, não invente substituto: informe a limitação exata.

## Lições aprendidas

Falhou, foi corrigida pelo usuário ou o uso achou um jeito melhor? Acrescente
a lição aqui no fim da mesma tarefa e commite. Só acrescente ou ajuste o
trecho que falhou; nunca reescreva a skill. Regra completa: `docs/SKILLS.md`,
seção "Skills que se aprimoram".

_(nenhuma ainda)_
