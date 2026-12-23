<template>
  <!-- A TECLA AO LADO DA REGRA QUE A USA (ideia do Raaski: a poção mostra o
       botão junto do limite de HP). Só LEITURA: quem escolhe tecla são os
       Atalhos, que é onde mora o filtro de tecla repetida -- duas portas para
       a mesma tecla seriam duas chances de só uma conferir. -->
  <!-- COMPACTA: só a tecla, na linha da opção que a usa; clicar leva a trocá-la. -->
  <span v-if="compacta" class="tecla-usada-compacta">
    <button v-for="k in teclas" :key="k.id" type="button" class="chip-tecla"
            :class="{ vazia: !form.teclas[k.id] }"
            :title="`${k.texto || t(k.rotulo)}: ${t('dica_trocar_em_atalhos')}`" @click="navegar('atalhos')">
      <span class="chip-tecla-valor">{{ form.teclas[k.id] || t("chip_sem_tecla") }}</span>
    </button>
  </span>
  <p v-else class="tecla-usada">
    <span class="tecla-usada-rotulo">{{ t("rotulo_usa_as_teclas") }}</span>
    <span v-for="k in teclas" :key="k.id" class="chip-tecla" :class="{ vazia: !form.teclas[k.id] }">
      <span class="chip-tecla-nome">{{ k.texto || t(k.rotulo) }}</span>
      <span class="chip-tecla-valor">{{ form.teclas[k.id] || t("chip_sem_tecla") }}</span>
    </span>
    <button type="button" class="link-trocar" :title="t('dica_trocar_em_atalhos')" @click="navegar('atalhos')">
      {{ t("btn_trocar_tecla") }}
    </button>
  </p>
</template>

<script setup>
import { computed, inject } from "vue";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DE_NAVEGAR, CHAVE_DO_FORMULARIO, TECLAS } from "../../../editor/formulario";

const props = defineProps({ ids: { type: Array, required: true }, compacta: Boolean });

const form = inject(CHAVE_DO_FORMULARIO);
const navegar = inject(CHAVE_DE_NAVEGAR);
const { t } = useI18n();

const teclas = computed(() => props.ids.map((id) => TECLAS.find((k) => k.id === id)).filter(Boolean));
</script>
