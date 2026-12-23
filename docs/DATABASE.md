# Persistência e dados

## Banco de dados da aplicação

Não foi encontrado banco de dados relacional ou camada ORM da aplicação. A configuração é persistida em JSON por `blazesbot/config.py`, no caminho padrão `data/config.json`; o módulo faz gravação atômica e sincroniza escritas concorrentes. Logs de operação são arquivos em `logs/`.

O arquivo local `ruvector.db` pertence ao conjunto de ferramentas de IA/RUFLO e é estado de desenvolvimento ignorado pelo Git; não é o armazenamento de dados do bot. Não há configuração de migrações de banco para o produto.

## Credenciais

Senhas de contas do jogo são cifradas por DPAPI em `blazesbot/core/secrets.py`. A proteção está vinculada ao usuário/máquina Windows; copiar o arquivo de configuração para outro perfil pode impedir a descriptografia. Há compatibilidade de leitura para valores legados em texto claro, portanto uma auditoria de dados deve considerar que configurações antigas podem conter esse formato.

`data/` está excluído do Git. Não versionar configurações de conta, credenciais, logs pessoais ou cópias de produção. Não executar migração manual de formato sem backup local e autorização do responsável.

## Testes e paralelismo

Os testes devem usar fixtures/arquivos temporários e nunca apontar para `data/config.json` real. Worktrees isolam arquivos e índices Git, mas não isolam automaticamente diretórios compartilhados, processos de jogo, portas CDP, perfis de navegador ou serviços; configure recursos distintos antes de executar tarefas paralelas com efeitos colaterais.
