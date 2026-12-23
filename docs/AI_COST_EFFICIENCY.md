# Eficiência de contexto e ferramentas de IA

## Práticas

- Leia primeiro `AGENTS.md`, a seção relevante de `docs/` e a resposta do graphify; abra somente os arquivos necessários à tarefa.
- Use o plano mais curto que cubra o escopo e o risco. Não reexplore a arquitetura já documentada sem sinal de mudança.
- Prefira as ferramentas locais já disponíveis: pytest, Ruff, Vite, portão de commit, Graphify e `agent-browser` já instalado no ambiente.
- Rode primeiro o teste pertinente; rode validações mais amplas quando o contrato, risco ou regra do repositório justificar.
- Reaproveite Skills e agentes existentes. Não delegue tarefas dependentes, não paralelize alterações nos mesmos arquivos e não chame múltiplos agentes para uma revisão equivalente.
- Antes de chamar agentes Claude ou Codex, consulte `/status`. Se confirmar cota esgotada, não chame. Se o status não estiver disponível ou não mostrar cota, faça no máximo uma tentativa por agente pertinente; se falhar, não responder ou retornar limite, pare todas as chamadas de agentes nessa tarefa e siga com revisão local. Registre falta de cota como provável quando não confirmada. Não contorne cotas com API paga, troca de modelo ou provedor.
- Use o perfil Codex `blazesbot-reviewer` em mudanças de código e acrescente `security-reviewer` somente nos diffs com impacto de segurança. A configuração limita a duas threads simultâneas.
- Use modelo econômico para tarefas delimitadas e reserve modelos mais capazes para arquitetura, depuração difícil e segurança, conforme disponibilidade do runtime.
- Não instale plugins, MCPs ou serviços externos apenas por conveniência. Não habilite APIs pagas nem automações de merge nesta configuração.
- Atualize documentos e Skills quando o conhecimento mudar para que tarefas futuras não precisem repetir a investigação.

## Medição

Não há medição de tokens, custo por tarefa ou economia de tempo registrada nesta auditoria. As orientações acima são práticas qualitativas; não representam estimativas de economia.
