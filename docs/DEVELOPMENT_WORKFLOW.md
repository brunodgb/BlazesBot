# Fluxo de desenvolvimento

## Ciclo

1. Entenda o pedido, consulte `AGENTS.md`, o graphify e os documentos da área.
2. Planeje proporcionalmente ao risco, listando módulos, arquivos, dependências, efeitos colaterais e validação.
3. Implemente apenas o escopo decidido, preservando as fronteiras atuais e o estado local compartilhado.
4. Rode testes de contrato e ferramentas pertinentes; alterações em `web/` exigem `npm run build`.
5. Verifique no navegador quando houver interface ou fluxo ponta a ponta; validação ao vivo do jogo é uma etapa distinta.
6. Revise o diff por regressões, segurança e complexidade desnecessária.
7. Atualize a documentação de destino e o grafo quando as regras do repositório exigirem.
8. Registre o trabalho em `TAREFAS.md` e crie um commit por assunto, usando pathspec explícito. Não inclua arquivos de outras sessões.
9. Commite direto na `main` (sem branch nem PR — diretiva do usuário, 23/11/2026). Commit e merge são livres para a IA depois da verificação (decisão do usuário, 06/11/2026); push e deploy só com autorização.

Nem toda tarefa precisa das nove etapas com a mesma profundidade; documentação curta não precisa de navegador. Alterações em login, senha, entrada externa, rede, dados ou infraestrutura precisam de verificação mais rigorosa.

## Branches e worktrees

Trabalhe só na `main` (diretiva do usuário, 23/11/2026): sem branch de tarefa e sem PR. Se a sessão começar numa branch, faça o merge dela na `main` e volte para a `main`. A exceção é a worktree que uma sessão abriu para rodar em paralelo: a branch dela existe só enquanto a tarefa dura, e a própria sessão faz o merge na `main` ao terminar e apaga a branch e a worktree. Nunca junte a branch de uma sessão ativa, porque isso integra trabalho pela metade.

Worktrees isolam checkout e índice Git, mas não isolam `data/`, logs, processos, bancos locais de ferramentas, portas CDP, perfis de navegador ou cliente do jogo. Não execute duas instâncias que compartilhem esses recursos sem separá-los. Não use dados/credenciais de produção.

## Classificação de risco e aprovação

- **Baixo:** texto, ajuste visual localizado ou correção simples de validação; pode seguir as verificações normais.
- **Médio:** alterações coordenadas de frontend/backend, endpoints da ponte ou serviços compartilhados; exige revisão humana antes da integração.
- **Alto:** autenticação/autorização, segurança, migração ou exclusão de dados, mudança arquitetural, infraestrutura, custos externos ou produção; exige aprovação humana antes da ação de risco.

Commit e merge pela IA são permitidos depois da verificação (decisão do usuário, 06/11/2026). Push e deploy permanecem desativados: uma autorização de implementação não autoriza automaticamente ações de produção.

## Delegação

Claude Code já tem agentes de projeto em `.claude/agents/` para revisão Python, revisão Vue, segurança e execução E2E; veja `AGENTS.md` e `docs/SKILLS.md` para os gatilhos. Há configuração local de Claude Flow/RUFLO, mas seus serviços, plugins e permissões são específicos da instalação.

O Codex tem perfis de projeto em `.codex/agents/`: `blazesbot-reviewer` (`reviewer.toml`) verifica contratos próprios do bot; `security-reviewer` verifica credenciais, login, processos e janelas Windows. O `.codex/config.toml` habilita agentes e limita a duas threads paralelas. Use `blazesbot-reviewer` depois de alterações de código e acrescente `security-reviewer` quando o diff tocar segurança; não duplique os dois para uma revisão equivalente.

Antes de usar agentes Claude ou Codex, consulte `/status` na sessão correspondente. Se confirmar cota esgotada, não chame agentes. Se `/status` não estiver disponível ou não mostrar cota, tente iniciar cada agente pertinente no máximo uma vez naquela tarefa. Se uma chamada retornar limite, falhar ou não responder, pare as chamadas de agentes restantes e considere-os indisponíveis por falta de cota até o fim da tarefa; registre a causa como provável quando não estiver explícita. Autenticação, por si só, não confirma saldo. A revisão deve ocorrer em modo somente leitura herdado da sessão; os perfis não substituem o controle de permissões. Nunca contorne limites com API paga, troca de modelo ou provedor. Faça a revisão local com `review-code` e registre a limitação.

**Exceção autorizada pelo usuário (24/11/2026): executores grátis do OpenRouter** (`~/.claude/agentes-free/free.py`, modelos `:free`). Não são revisores nem contorno de cota de revisão: são executores de ordem fechada, escolhidos pela regra da seção "Executores GRÁTIS" do `~/.claude/CLAUDE.md`. A sessão principal decide e escreve a ordem completa (o executor não lê `AGENTS.md`); o `free.py` prova o resultado com `--espera`/`--verificar`; a sessão revisa o diff e roda o portão antes do commit. Nunca para credencial/DPAPI, login, `data/`, teste ao vivo no jogo ou decisão de arquitetura: o provedor grátis pode reter o prompt. Cota grátis esgotada (429 diário) ⇒ a sessão faz o trabalho; não troque para modelo pago. Placar e método: `~/.claude/agentes-free/README.md`.

Referências oficiais: [subagentes e perfis Codex](https://developers.openai.com/codex/multi-agent), [uso e limites Codex](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) e [uso/limites Claude Code](https://support.anthropic.com/en/articles/11145838-using-claude-code-with-your-pro-or-max-plan).

Para qualquer delegação de implementação, use apenas tarefas independentes, atribua propriedade exclusiva de arquivos e peça integração/revisão ao agente principal.
