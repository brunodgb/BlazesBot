---
name: implement-feature
description: Implemente uma funcionalidade planejada e autorizada no BlazesBot, seguindo o código existente, as regras da área e as validações do projeto.
---

# Skill interna do BlazesBot

1. Use as regras do `AGENTS.md` já carregado no contexto (não o releia). Leia o plano aceito, o resultado da auditoria/documentação pertinente e as invariantes da área. Consulte o graphify antes de explorar código.
2. Reconfirme o estado do Git e não descarte, sobrescreva ou inclua no commit mudanças locais de outra sessão.
3. Inspecione os imports e módulos relacionados; preserve a divisão entre ecossistemas e use os mecanismos existentes antes de criar novos.
4. Implemente apenas o escopo aprovado, no estilo do arquivo. Não instale dependências nem mude comportamento adicional sem necessidade e autorização.
5. Escreva verificações de contrato permitidas pela política do projeto; atualize documentos quando a alteração mudar conhecimento ou convenção.
6. Para alterações em `web/`, execute `npm run build`; para alterações de código, atualize o graphify. Rode o portão e os testes pertinentes, observando `docs/TESTING.md`.
7. **Passada de simplificação (obrigatória antes do commit de diff não trivial; na própria sessão, sem subagente):** releia o diff e, para cada trecho, pergunte: remonta ao pedido? já existe no projeto, na stdlib ou numa dependência instalada? é abstração, parâmetro ou configuração de uso único? trata cenário impossível? sobrou print, log de depuração, comentário óbvio ou import/função que a própria mudança deixou órfão? Corte o que falhar, rode de novo os testes pertinentes e diga no relatório o que foi cortado (ou "nada a cortar"). Critérios completos: `simplify-code`.
8. Revise o diff, a segurança, regressões e a rastreabilidade no `TAREFAS.md`. Cada alteração própria recebe um commit de um assunto com pathspec, conforme as regras do repositório; nunca use `git add -A` ou `commit -a`.
9. Solicite aprovação humana antes de migrações, mudanças de autenticação/autorização/segurança, exclusão de dados, produção, infraestrutura paga, push ou mudança arquitetural de alto impacto. Commit e merge são livres para a IA (decisão do usuário, 06/11/2026), depois da verificação e sob as regras de commit do repositório. A autorização para implementar uma tarefa não autoriza essas ações separadas.

No relatório final, informe comportamento implementado, arquivos, documentação, comandos executados e resultado observado. Separe pendências de validação real das verificações automatizadas e não declare sucesso com falhas ou bloqueios ocultos.

## Lições aprendidas

Falhou, foi corrigida pelo usuário ou o uso achou um jeito melhor? Acrescente
a lição aqui no fim da mesma tarefa e commite. Só acrescente ou ajuste o
trecho que falhou; nunca reescreva a skill. Regra completa: `docs/SKILLS.md`,
seção "Skills que se aprimoram".

_(nenhuma ainda)_
