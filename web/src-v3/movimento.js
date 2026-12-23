// O INTERRUPTOR DOS EFEITOS DA INTERFACE -- um lugar só decide se a tela anima.
//
// A media query `prefers-reduced-motion` seria o portão natural, e ela foi TIRADA
// com medição atrás no legado (`EFEITOS_DO_LOG`, `web/main.js`): o Windows desta
// máquina está com a animação de janela desligada (`MinAnimate = 0`) e o
// Chromium traduz isso em `prefers-reduced-motion: reduce`. Com o portão, os
// efeitos que o usuário PEDIU não apareceriam nem uma vez no bot dele.
//
// Interruptor, não comentário: `false` devolve a decisão à preferência do
// sistema -- e então a classe `movimento-reduzido` (ver `estilo.css`) encurta
// toda transição e animação para 1 ms.
export const EFEITOS_DA_INTERFACE = true;

function sistemaPedeMenosMovimento() {
  return !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

export function podeAnimar() {
  return EFEITOS_DA_INTERFACE || !sistemaPedeMenosMovimento();
}

export function aplicarPreferenciaDeMovimento() {
  document.documentElement.classList.toggle("movimento-reduzido", !podeAnimar());
}
