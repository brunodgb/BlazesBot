import { ref, computed } from "vue";
import { usePywebview } from "./usePywebview";

// "pt-br" MINÚSCULO: é a chave com que o backend indexa as tabelas
// (`blazesbot/locales/traducoes.json`, servido em `constantes.traducoes`).
// Com "pt-BR" nenhuma tabela casava e `t()` devolvia a própria chave -- a tela
// inteira sairia escrita `nav_contas`, `btn_iniciar`, e assim por diante.
const idiomaAtual = ref("pt-br");
const tabelas = ref({});

// O GLIFO QUE ABRE O TEXTO sai quando a tela já desenha um ícone ao lado.
// Algumas traduções trazem o próprio símbolo ("▶ Iniciar", "● Rodando",
// "⏱ Tempo total") -- e o legado ainda depende dele, então o dicionário não
// muda: quem tem ícone de verdade tira o símbolo aqui, na apresentação.
function semGlifo(texto) {
  return String(texto ?? "").replace(/^[^\p{L}\p{N}]+/u, "");
}

export function useI18n() {
  const { chamar } = usePywebview();

  function definirTabelas(novasTabelas) {
    if (novasTabelas && typeof novasTabelas === "object") {
      tabelas.value = novasTabelas;
    }
  }

  function definirIdiomaInicial(idioma) {
    if (idioma && typeof idioma === "string") {
      idiomaAtual.value = idioma;
    }
  }

  async function trocarIdioma(novo) {
    if (!novo || novo === idiomaAtual.value) return;
    idiomaAtual.value = novo;
    await chamar("definir_idioma", novo);
  }

  function t(chave, parametros = null) {
    if (!chave) return "";
    const mapaAtual = tabelas.value[idiomaAtual.value] || {};
    const mapaPt = tabelas.value["pt-br"] || {};
    let texto = mapaAtual[chave] ?? mapaPt[chave] ?? chave;

    if (parametros && typeof parametros === "object") {
      for (const [k, v] of Object.entries(parametros)) {
        texto = texto.replaceAll(`{${k}}`, String(v ?? ""));
      }
    }
    return texto;
  }

  return {
    idiomaAtual,
    tabelas,
    definirTabelas,
    definirIdiomaInicial,
    trocarIdioma,
    t,
    semGlifo,
  };
}
