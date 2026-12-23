<template>
  <!-- O CAMPO DE TECLA não decide nada: ele CAPTURA e avisa quem o usa
       (`@tecla`). Quem recusa tecla repetida é a aba Teclas; a aba APP aceita
       qualquer uma -- por isso a regra não pode morar aqui. -->
  <input
    ref="campo"
    type="text"
    readonly
    class="captura campo-tecla"
    :class="{ capturando, 'tem-tecla': !!valor, 'conflito-tecla': conflito }"
    :value="valor"
    :placeholder="capturando ? '…' : '—'"
    :title="titulo"
    :disabled="disabled"
    @focus="aoFocar"
    @blur="capturando = false"
    @keydown="aoTeclar"
  />
</template>

<script setup>
import { ref, watch } from "vue";
import { useI18n } from "../../../composables/useI18n";
import { useToast } from "../../../composables/useToast";
import { podeAnimar } from "../../../movimento";
import { teclaDoEvento } from "../../../editor/formulario";

const props = defineProps({
  valor: { type: String, default: "" },
  titulo: { type: String, default: "" },
  disabled: { type: Boolean, default: false },
  // Liga o destaque de "esta é a tecla que já está em uso" -- e traz o campo
  // para a vista, que é onde o usuário vai procurar.
  conflito: { type: Boolean, default: false },
});
const emit = defineEmits(["tecla"]);

const { t } = useI18n();
const { toastCurto } = useToast();
const campo = ref(null);
const capturando = ref(false);
// Quanto dura o aviso "pressione uma tecla" (o do legado).
const AVISO_DE_CAPTURA_MS = 1500;

function aoFocar() {
  capturando.value = true;
  toastCurto(t("msg_pressione_tecla"), "info", AVISO_DE_CAPTURA_MS);
}

// A tecla apertada É o valor: nada de digitar. `preventDefault` segura o Tab
// (que sairia do campo) e o Alt (que abriria o menu da janela).
function aoTeclar(e) {
  e.preventDefault();
  e.stopPropagation();
  // Esc LIMPA: é o jeito de dizer "o bot não usa esta ação".
  emit("tecla", e.key === "Escape" ? "" : teclaDoEvento(e));
  campo.value?.blur();
}

watch(() => props.conflito, (em) => {
  if (!em) return;
  campo.value?.scrollIntoView({ behavior: podeAnimar() ? "smooth" : "auto", block: "center" });
});
</script>
