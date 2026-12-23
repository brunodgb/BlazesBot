---
name: simplify-code
description: Simplifique código existente no BlazesBot preservando seu comportamento, seus limites arquiteturais e os contratos reais do projeto.
---

# Skill interna do BlazesBot

Use quando a tarefa pedir simplificação/refatoração ou quando uma mudança autorizada deixar complexidade diretamente relacionada.

1. Use as regras do `AGENTS.md` já carregado no contexto (não o releia); consulte o graphify e só a seção pertinente dos documentos da área; identifique o comportamento e os limites que devem permanecer.
2. Inspecione apenas os arquivos necessários. Procure duplicação real, responsabilidades misturadas, fluxo difícil de seguir e abstrações que não resolvem uma necessidade presente.
3. Não altere código morto preexistente, formato vizinho ou arquitetura sem relação com o escopo. Promoções para `core/` devem seguir os critérios e a validação definidos em `AGENTS.md`.
4. Prefira a menor transformação que reduza complexidade sem criar uma camada de uso único.
5. Execute as verificações de contrato pertinentes antes e depois, conforme a política de testes do projeto. Se não houver linha de base executável, registre a limitação em vez de inferir equivalência.
6. Examine o diff para efeitos colaterais, imports órfãos introduzidos pela mudança e impacto no build/graphify quando aplicável.

Relate o problema de legibilidade/duplicação que motivou a mudança, o que ficou mais simples e as evidências de preservação de comportamento. Não use redução de linhas como medida de qualidade.

## Lições aprendidas

Falhou, foi corrigida pelo usuário ou o uso achou um jeito melhor? Acrescente
a lição aqui no fim da mesma tarefa e commite. Só acrescente ou ajuste o
trecho que falhou; nunca reescreva a skill. Regra completa: `docs/SKILLS.md`,
seção "Skills que se aprimoram".

_(nenhuma ainda)_
