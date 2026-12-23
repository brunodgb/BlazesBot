# Interface entre Vue e Python

## Transporte

O aplicativo não publica uma API HTTP/REST. O frontend é executado na janela pywebview e acessa um objeto Python local publicado como `window.pywebview.api`. A janela recebe uma instância de `Api` de `blazesbot/web_app.py` por meio do parâmetro `js_api` de `webview.create_window`.

No frontend, `web/src-v3/composables/usePywebview.js` fornece `chamar(nome, ...args)` e `aguardarPronto()`. Chamadas do bridge retornam Promises; ausência da ponte ou falha é convertida em `null` e registrada no console. Os métodos acessíveis estão definidos na classe `Api`; métodos privados (prefixo `_`) não fazem parte do contrato de interface.

## Como alterar o contrato

1. Localize o método existente em `Api` e seus chamadores Vue antes de adicionar uma chamada.
2. Mantenha a regra de negócio no Python e retorne valores serializáveis, normalmente dicionários/listas/valores JSON.
3. Trate no frontend ausência de bridge, resultado nulo, estado de carregamento e erro conforme o padrão do componente/composable existente.
4. Não invoque o bridge de threads arbitrárias do backend para enviar eventos à UI; siga o padrão de fila e polling existente.
5. Valide a integração com `tests/test_a_ponte_web_expoe_tudo.py`, testes pertinentes, `npm run build` e navegador quando o fluxo visual mudar.

Este documento descreve o limite observado no código. A lista completa e atualizada de métodos é a própria classe `Api`; não mantenha uma segunda lista manual que possa divergir.
