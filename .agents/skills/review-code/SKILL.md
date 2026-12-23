---
name: review-code
description: Faça revisão técnica independente de um diff do BlazesBot e reporte somente defeitos, riscos ou regressões concretos com evidência.
---

# Skill interna do BlazesBot

1. Leia as instruções da raiz e os invariantes/decisões pertinentes. Delimite a revisão ao diff solicitado e às dependências necessárias para compreender seus efeitos.
2. Revise primeiro bugs e regressões; depois segurança, autorização, exposição de dados, tratamento de erro, concorrência, desempenho e consistência entre Python e Vue.
3. Confira fronteiras arquiteturais: `core/` não depende de `bot/`; `bot/bc/` e `bot/app/` não se importam; regras de negócio permanecem no Python.
4. Para login/senhas, entrada externa, rede ou processos Windows, examine os limites de confiança, a validação e possíveis efeitos fora do processo/janela esperados.
5. Use testes, logs e fluxo de dados como evidência. Não suponha vulnerabilidades nem trate ausência de teste como defeito sem demonstrar o risco.
6. Não faça alterações durante uma revisão. Ordene achados por severidade e informe arquivo/linha, cenário, impacto e evidência. Se não houver achado, diga o escopo efetivamente revisado e as limitações.

Não reporte preferências cosméticas, problemas hipotéticos sem caminho de exploração ou itens fora do diff. Quando for avaliar apontamentos de outro revisor, verifique-os no código antes de recomendar mudança.

## Lições aprendidas

Falhou, foi corrigida pelo usuário ou o uso achou um jeito melhor? Acrescente
a lição aqui no fim da mesma tarefa e commite. Só acrescente ou ajuste o
trecho que falhou; nunca reescreva a skill. Regra completa: `docs/SKILLS.md`,
seção "Skills que se aprimoram".

_(nenhuma ainda)_
