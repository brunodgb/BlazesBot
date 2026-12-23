// A VERSÃO 3: cópia da v2 (29/09/2026) com o editor da v1 -- "o melhor da V1
// com o melhor da V2", pedido do usuário. É a ÚNICA tela desde 13/10/2026 (a v1
// e a v2 foram apagadas). O porquê: docs/decisoes/interface.md, "A versão 3".
//
// (Herdado da v2:) a v2 era uma cópia da 1, feita em 29/09/2026 a pedido do
// usuário: "a v1 é a base para a v2, apenas tentando melhorar" -- por isso
// o `style.css` é próprio desta pasta. As
// ideias que vieram do concorrente (Raaski) e o porquê de cada uma estão em
// docs/decisoes/interface.md, "A versão 2".
//
// A ORDEM DOS IMPORTS É A ORDEM DAS CAMADAS DE CSS. O `style.css` tem de vir
// PRIMEIRO: é ele que declara `@layer theme, base, components, utilities`, e a
// ordem das camadas é a do primeiro lugar em que cada nome aparece. Com o
// `App.vue` antes, o `@layer components` de um componente aparecia primeiro,
// `base` (o reset do Tailwind) ia parar DEPOIS dele e zerava o padding e o
// fundo de todo botão e campo da tela -- visto no preview.
import "./style.css";
import "./estilo.css";
import { createApp } from "vue";
import App from "./App.vue";
import { aplicarPreferenciaDeMovimento } from "./movimento";
import { instalarAjuda } from "./ajuda";
import { instalarRodaNumerica } from "./rodaNumerica";

aplicarPreferenciaDeMovimento();
// Comportamentos da tela INTEIRA, instalados uma vez: ouvinte delegado no
// documento vale também para o campo que nasce depois (a aba que abre).
instalarAjuda();
instalarRodaNumerica();
createApp(App).mount("#app");
