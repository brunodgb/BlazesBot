// O FOCO DOS DIÁLOGOS -- um lugar só para os três (editor, itens, confirmação).
//
// 1. PRESO DENTRO enquanto aberto: todos são modais (`aria-modal`), e o Tab
//    escapava para a tabela e a barra escondidas atrás do véu -- o leitor de
//    tela anunciava um controle que não se vê. Do último o Tab volta ao
//    primeiro, e o Shift+Tab faz o inverso.
// 2. DEVOLVIDO A QUEM ABRIU ao fechar: sem isso ele caía no <body>, e quem usa
//    o teclado perdia o lugar na tabela de onde partiu.

const FOCAVEIS = "button:not(:disabled), input:not(:disabled), select:not(:disabled), "
  + "textarea:not(:disabled), [tabindex='0']";

export function prenderFoco(e, raiz) {
  if (e.key !== "Tab" || !raiz) return;
  const focaveis = [...raiz.querySelectorAll(FOCAVEIS)]
    .filter((el) => el.getAttribute("tabindex") !== "-1" && el.offsetParent !== null);
  if (!focaveis.length) return;
  const primeiro = focaveis[0];
  const ultimo = focaveis[focaveis.length - 1];
  const ativo = document.activeElement;
  // O próprio diálogo com o foco (ele recebe o foco ao abrir) conta como
  // "antes do primeiro": o Shift+Tab dali também dá a volta.
  if (e.shiftKey && (ativo === primeiro || ativo === raiz)) {
    e.preventDefault();
    ultimo.focus();
  } else if (!e.shiftKey && ativo === ultimo) {
    e.preventDefault();
    primeiro.focus();
  }
}

// Guarda quem tinha o foco AGORA e devolve a função que o restaura. O elemento
// pode ter saído da tela enquanto o diálogo estava aberto (a lista recarregou):
// aí não há para onde voltar, e o foco fica onde o navegador decidir.
export function lembrarFoco() {
  const antes = document.activeElement;
  return () => {
    if (antes && antes !== document.body && antes.isConnected && typeof antes.focus === "function") {
      antes.focus();
    }
  };
}
