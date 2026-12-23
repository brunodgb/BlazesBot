import { ref } from "vue";

const visivel = ref(false);
const mensagem = ref("");
const tipo = ref("info");
// Cada aviso novo ganha um número: é a `key` da transição, então um aviso que
// chega com outro ainda na tela troca por cima (cruzando) em vez de só mudar o
// texto parado -- que é o que fazia o segundo aviso passar despercebido.
const id = ref(0);
let timeoutId = null;

export function useToast() {
  function toast(msg, t = "info", ms = 2600) {
    mensagem.value = msg;
    tipo.value = t;
    id.value += 1;
    visivel.value = true;
    if (timeoutId) clearTimeout(timeoutId);
    timeoutId = setTimeout(() => {
      visivel.value = false;
    }, ms);
  }

  function toastCurto(msg, t = "info", ms = 1800) {
    toast(msg, t, ms);
  }

  function fecharToast() {
    if (timeoutId) clearTimeout(timeoutId);
    visivel.value = false;
  }

  return {
    visivel,
    mensagem,
    tipo,
    id,
    toast,
    toastCurto,
    fecharToast,
  };
}
