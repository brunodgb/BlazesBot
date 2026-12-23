# Arquitetura atual

## Visão geral

O BlazesBot é um aplicativo desktop Windows para automação de sessões do Talisman Online. O backend tem como versão recomendada Python 3.15.2 e coordena processos/janelas do cliente, memória do jogo, configuração e rotinas. A interface única é Vue 3 em JavaScript, empacotada pelo Vite e exibida no WebView2 por meio de pywebview. Não há servidor HTTP nem API REST entre as duas partes: a comunicação local usa a ponte RPC `js_api` do pywebview.

## Backend

- `main.py`: CLI de diagnóstico e funções compartilhadas usadas pela inicialização.
- `blazesbot/core/`: capacidades e mecanismos comuns, independentes dos ecossistemas do bot.
- `blazesbot/bot/`: supervisor, login/relogin, contexto e serviços comuns às atividades.
- `blazesbot/bot/bc/`: rotinas do ecossistema Bewitcher Cave.
- `blazesbot/bot/app/`: automação de teclado e funções próprias do ecossistema APP.
- `blazesbot/web_app.py`: inicialização da janela e métodos Python publicados pela classe `Api`.
- `blazesbot/locales/`: traduções utilizadas pela interface.

`bot/bc/` e `bot/app/` são ecossistemas isolados; dependências compartilhadas descem para `bot/` ou `core/`, conforme os imports. `tests/test_ecossistemas.py` protege essa fronteira.

## Frontend e build

- `web/v3.html`: documento de entrada.
- `web/src-v3/`: aplicação Vue 3, componentes, composables e estilos; código JavaScript com Composition API e `<script setup>`.
- `vite.config.js`: Vite com plugins Vue e Tailwind CSS; usa `web/` como raiz e grava o build em `dist/` com caminhos relativos para o WebView2.
- `dist/`: saída gerada e aberta pelo aplicativo; não editar manualmente.

O backend mantém as regras de negócio. O frontend chama métodos de `window.pywebview.api`; a ponte fica em `blazesbot/web_app.py`. Para estado atualizado, a interface consulta a ponte, inclusive por polling dos dados de estado/log.

## Persistência e integrações

A configuração do bot é salva em `data/config.json`. Senhas de jogo usam DPAPI do Windows por `blazesbot/core/secrets.py`; não existe banco de dados relacional identificado para a aplicação. Logs operacionais ficam sob `logs/`. O aplicativo interage com processos e janelas locais do cliente do jogo, Windows, pywin32, pymem, OpenCV/NumPy, psutil e WebView2.

## Ferramentas de engenharia

O grafo de dependências/conhecimento é produzido por Graphify em `graphify-out/` (gerado). As validações Python passam por pytest, Ruff e pelo portão `.githooks/pre-commit`. A interface tem build Vite e roteiro de navegador via `test-web.ps1`/`agent-browser`; consulte `docs/TESTING.md` para limites e comandos.

## Riscos arquiteturais conhecidos

- A execução depende do Windows, de privilégios elevados, do cliente do jogo e do runtime WebView2; testes locais sem esses recursos não cobrem a operação ao vivo.
- O script de navegação CDP contém caminhos locais absolutos e pressupõe Chrome/agent-browser previamente instalados; não é uma configuração CI portátil.
- `dist/`, `data/`, logs e bancos de ferramentas não devem ser tratados como fonte versionada do código.
