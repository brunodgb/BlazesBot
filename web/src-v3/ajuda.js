/* ---------- O balão de ajuda (os "?" da tela) ----------

   Porte do legado (`web/main.js`, "balão de ajuda"), com o mesmo contrato: todo
   elemento `.ajuda` com `data-ajuda` mostra o texto num balão ÚNICO, criado uma
   vez e reaproveitado. Ouvinte DELEGADO no documento -- um para a tela inteira,
   em vez de um por "?" --, então o "?" que nasce depois (uma aba do painel que
   abre) funciona sem registro nenhum.

   O balão mora no <body> de propósito: os painéis rolam, e um balão dentro
   deles seria cortado na borda justamente nos campos de baixo. Com
   `position: fixed` ele escapa de qualquer recorte; a posição é calculada aqui.

   COORDENADAS DE VIEWPORT, E SÓ. O legado já perdeu o balão uma vez somando
   `window.screenX` a `getBoundingClientRect()` -- que já é relativo ao viewport:
   ele era criado e mostrado fora de qualquer área visível. */

const FOLGA = 8;
const DISTANCIA_DO_ICONE = 6;
// Atraso curto no fechar: sem ele, atravessar dois "?" vizinhos apagava e
// reacendia o balão a cada pixel -- uma piscada contínua.
const ATRASO_PARA_FECHAR_MS = 80;

let balao = null;
let fechando = null;

function criarBalao() {
  balao = document.createElement("div");
  balao.className = "balao-ajuda";
  balao.setAttribute("role", "tooltip");
  document.body.appendChild(balao);
}

function mostrar(icone) {
  const texto = icone.dataset.ajuda;
  if (!texto) return;
  clearTimeout(fechando);
  if (!balao) criarBalao();
  balao.textContent = texto;

  // Medir DEPOIS de preencher: o tamanho depende do texto.
  const r = icone.getBoundingClientRect();
  const b = balao.getBoundingClientRect();
  const grampo = (v, min, max) => Math.max(min, Math.min(v, max));
  const x = grampo(r.left + r.width / 2 - b.width / 2, FOLGA, window.innerWidth - b.width - FOLGA);
  let y = r.bottom + DISTANCIA_DO_ICONE;
  // Abre para CIMA quando não cabe embaixo -- a janela é travada em 1200x800,
  // e o campo da borda de baixo é caso real.
  const paraCima = y + b.height + FOLGA > window.innerHeight;
  if (paraCima) y = r.top - b.height - DISTANCIA_DO_ICONE;
  y = grampo(y, FOLGA, window.innerHeight - b.height - FOLGA);

  balao.style.left = `${x}px`;
  balao.style.top = `${y}px`;
  balao.classList.toggle("para-cima", paraCima);
  balao.classList.add("visivel");
}

function esconder() {
  clearTimeout(fechando);
  fechando = setTimeout(() => balao?.classList.remove("visivel"), ATRASO_PARA_FECHAR_MS);
}

// Qualquer elemento com `data-ajuda`, não só o "?" (`.ajuda`): o selo "segue"
// da tabela de contas também abre o balão, sem herdar o desenho do ícone.
const iconeDe = (alvo) => (alvo instanceof Element ? alvo.closest("[data-ajuda]") : null);

export function instalarAjuda() {
  document.addEventListener("pointerover", (e) => {
    const icone = iconeDe(e.target);
    if (icone) mostrar(icone);
  });
  document.addEventListener("pointerout", (e) => {
    const icone = iconeDe(e.target);
    // `relatedTarget` dentro do próprio ícone é movimento INTERNO: fechar ali
    // seria piscar sem motivo.
    if (icone && !icone.contains(e.relatedTarget)) esconder();
  });
  // O foco de teclado também mostra a ajuda: sem isto ela só existe para o mouse.
  document.addEventListener("focusin", (e) => {
    const icone = iconeDe(e.target);
    if (icone) mostrar(icone);
  });
  document.addEventListener("focusout", (e) => {
    if (iconeDe(e.target)) esconder();
  });
  // Rolar ou redimensionar move o ícone e deixaria o balão órfão no lugar antigo.
  window.addEventListener("scroll", esconder, true);
  window.addEventListener("resize", esconder);
}
