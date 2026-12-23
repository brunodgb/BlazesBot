<template>
  <!-- A ABA QUE QUEBRA AO DESENHAR não leva a janela junto: a lateral (com o
       Parar) continua viva, e aqui aparece o que fazer em vez de tela em branco. -->
  <slot v-if="!quebrou" />
  <section v-else class="tela">
    <div class="vazio-tela" role="alert">
      <span class="vazio-icone"><PhWarningCircle :size="28" weight="duotone" /></span>
      <p>{{ t("erro_aba_quebrou") }}</p>
      <button type="button" class="botao botao-secundario" @click="quebrou = false">
        {{ t("btn_tentar_de_novo") }}
      </button>
    </div>
  </section>
</template>

<script setup>
import { onErrorCaptured, ref } from "vue";
import { PhWarningCircle } from "@phosphor-icons/vue";
import { useI18n } from "../../composables/useI18n";

const { t } = useI18n();
const quebrou = ref(false);

// SÓ O ERRO DE MONTAR OU DESENHAR troca a tela. O de um clique segue para o
// console: a aba continua inteira, e escondê-la seria pior que o erro. O Vue dá
// o nome da fase em desenvolvimento e só o código dela no pacote (0, 1 e 15).
const AO_DESENHAR = /^(setup function|render function|component update)$|#runtime-(0|1|15)$/;

onErrorCaptured((erro, _componente, fase) => {
  if (!AO_DESENHAR.test(fase)) return undefined;
  console.error("[aba]", erro);
  quebrou.value = true;
  return false;
});
</script>
