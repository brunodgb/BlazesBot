import { ref } from "vue";

const isReady = ref(false);

export function usePywebview() {
  function chamar(nome, ...args) {
    const api = (window.pywebview && window.pywebview.api) || null;
    const fn = api ? api[nome] : null;
    if (typeof fn !== "function") return Promise.resolve(null);
    return Promise.resolve(fn(...args)).catch((err) => {
      console.error(`[pywebview] Falha em ${nome}:`, err);
      return null;
    });
  }

  function aguardarPronto() {
    return new Promise((resolve) => {
      if (
        window.pywebview &&
        window.pywebview.api &&
        typeof window.pywebview.api.obter_constantes === "function"
      ) {
        isReady.value = true;
        resolve();
        return;
      }

      const onReady = () => {
        isReady.value = true;
        window.removeEventListener("pywebviewready", onReady);
        resolve();
      };
      window.addEventListener("pywebviewready", onReady);

      // Fallback para polling rápido se o evento já disparou
      const interval = setInterval(() => {
        if (
          window.pywebview &&
          window.pywebview.api &&
          typeof window.pywebview.api.obter_constantes === "function"
        ) {
          clearInterval(interval);
          isReady.value = true;
          resolve();
        }
      }, 100);
    });
  }

  return {
    isReady,
    chamar,
    aguardarPronto,
  };
}
