import { ref } from "vue";
import { useI18n } from "./useI18n";

const visivel = ref(false);
const mensagem = ref("");
const rotuloOk = ref("Confirmar");
const rotuloNao = ref("Cancelar");
const mostrarNao = ref(true);

let resolverAtual = null;

export function useConfirmar() {
  const { t } = useI18n();

  function confirmar(msg, rotulos = null) {
    return new Promise((resolve) => {
      resolverAtual = resolve;
      mensagem.value = msg;
      rotuloOk.value = (rotulos && rotulos.ok) || t("btn_confirmar") || "Confirmar";
      rotuloNao.value = (rotulos && rotulos.nao) || t("btn_cancelar") || "Cancelar";
      mostrarNao.value = true;
      visivel.value = true;
    });
  }

  function avisar(msg) {
    return new Promise((resolve) => {
      resolverAtual = resolve;
      mensagem.value = msg;
      rotuloOk.value = t("btn_entendi") || "Entendi";
      rotuloNao.value = "";
      mostrarNao.value = false;
      visivel.value = true;
    });
  }

  // A pergunta de quem fecha com alteração por salvar (editor e Cliente).
  function confirmarDescarte() {
    return confirmar(t("confirmar_descartar"), {
      ok: t("btn_descartar"),
      nao: t("btn_continuar_editando"),
    });
  }

  // DEU CERTO? Só com a resposta do backend. `chamar()` devolve `null` quando o
  // Python falhou, e tratar isso como sucesso fazia a tela dizer "Bot parado" sem
  // ter parado. Falha vira aviso que espera a leitura, não toast de 2,6 s.
  function deuCerto(r, mensagemDeErro) {
    if (r && r.ok !== false) return true;
    avisar(r ? r.erro || mensagemDeErro : `${mensagemDeErro}\n${t("erro_comunicacao")}`);
    return false;
  }

  function responder(resultado) {
    visivel.value = false;
    if (resolverAtual) {
      resolverAtual(resultado);
      resolverAtual = null;
    }
  }

  return {
    visivel,
    mensagem,
    rotuloOk,
    rotuloNao,
    mostrarNao,
    confirmar,
    avisar,
    deuCerto,
    confirmarDescarte,
    responder,
  };
}
