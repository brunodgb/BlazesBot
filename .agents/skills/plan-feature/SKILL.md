---
name: plan-feature
description: Planeje uma funcionalidade antes de implementá-la, identificando o fluxo real, arquivos envolvidos, dependências, riscos e validação proporcional ao escopo.
---

# Skill interna do BlazesBot

Use quando o pedido envolver uma funcionalidade ou mudança com mais de um passo. Para uma alteração pequena e inequívoca, faça um plano curto.

1. Use as regras do `AGENTS.md` já carregado no contexto (não o releia), consulte o graphify e abra só a seção da documentação da área antes de explorar o código relacionado.
2. Resuma o comportamento pedido e o comportamento existente com evidências do código e dos documentos.
3. Identifique os módulos envolvidos, dependências e fronteiras entre `core/`, `bot/`, `bot/bc/`, `bot/app/` e `web/`.
4. Liste os arquivos que provavelmente mudarão e explique o motivo de cada grupo de mudanças.
5. Aponte riscos de regressão, segurança, dados, build e compatibilidade com o fluxo atual.
6. Defina validações concretas usando apenas ferramentas e comandos já existentes no repositório. Separe validação automatizada de conferência ao vivo.
7. Divida mudanças grandes em etapas independentes e ordenadas. Use trabalho paralelo apenas quando os arquivos e efeitos colaterais estiverem isolados.
8. Classifique o risco: baixo pode seguir as regras do projeto; médio exige revisão humana; alto exige aprovação humana antes da ação de risco.

Entregue um plano curto com objetivo, arquivos, sequência, riscos, validação e decisões que realmente dependem do usuário. Não planeje detalhes que o código ainda não permite determinar; investigue-os primeiro. Antes de iniciar implementação, confirme que o plano respeita as instruções e invariantes da área.

## Lições aprendidas

Falhou, foi corrigida pelo usuário ou o uso achou um jeito melhor? Acrescente
a lição aqui no fim da mesma tarefa e commite. Só acrescente ou ajuste o
trecho que falhou; nunca reescreva a skill. Regra completa: `docs/SKILLS.md`,
seção "Skills que se aprimoram".

_(nenhuma ainda)_
