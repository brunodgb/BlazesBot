---
name: fix-bug
description: Investigue e corrija um defeito no BlazesBot pela reprodução e causa raiz, com a menor mudança que respeite contratos e invariantes existentes.
---

# Skill interna do BlazesBot

1. Use as regras do `AGENTS.md` já carregado no contexto (não o releia); leia só a seção da área em `docs/INVARIANTES.md` e `docs/decisoes/`. Para qualquer problema, examine primeiro `logs/dev/blazes-dev.jsonl` e os logs específicos disponíveis.
2. Registre o comportamento esperado e o observado, com passos, entrada e evidência. Não presuma que uma mensagem de erro revele a causa.
3. Tente reproduzir em ambiente isolado e seguro. Nunca use produção nem credenciais reais para criar uma reprodução.
4. Siga `.claude/skills/systematic-debugging/SKILL.md` quando estiver disponível: rastreie a causa antes de propor a correção. Se não reproduzir, diga isso e apresente o que a evidência permite concluir.
5. Implemente a menor correção que elimina a causa. Não mascare exceções, não acrescente condição especulativa e preserve comportamentos vizinhos.
6. Crie ou atualize uma verificação de regressão apenas se proteger um contrato estável permitido por `AGENTS.md`; não transforme comportamento específico do jogo em teste-espelho.
7. Rode os testes pertinentes e as validações adicionais exigidas pela área (por exemplo, build para `web/`). Informe resultados reais e qualquer validação ao vivo pendente.
8. Releia a diferença final e confirme que cada linha alterada se relaciona ao defeito.
9. **Passada de simplificação (obrigatória antes do commit de diff não trivial; na própria sessão, sem subagente):** releia o diff e, para cada trecho, pergunte: remonta ao pedido? já existe no projeto, na stdlib ou numa dependência instalada? é abstração, parâmetro ou configuração de uso único? trata cenário impossível? sobrou print, log de depuração, comentário óbvio ou import/função que a própria mudança deixou órfão? Corte o que falhar, rode de novo os testes pertinentes e diga no relatório o que foi cortado (ou "nada a cortar"). Critérios completos: `simplify-code`.

Relate reprodução, causa raiz com evidência, arquivos afetados, correção e validações com os estados aprovado/reprovado/não executado/bloqueado. Não declare resolvido sem demonstrar o comportamento corrigido.

## Lições aprendidas

Falhou, foi corrigida pelo usuário ou o uso achou um jeito melhor? Acrescente
a lição aqui no fim da mesma tarefa e commite. Só acrescente ou ajuste o
trecho que falhou; nunca reescreva a skill. Regra completa: `docs/SKILLS.md`,
seção "Skills que se aprimoram".

_(nenhuma ainda)_
