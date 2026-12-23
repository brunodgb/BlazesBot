<template>
  <!-- O controle deslizante com o VALOR no rótulo e a trilha PREENCHIDA até ele:
       o nativo só mostrava a bolinha, e "onde está" pedia conta de cabeça. A
       roda do mouse anda de 5 em 5 (`data-passo-roda`), o arraste de 1 em 1. -->
  <label class="campo-editor">
    <span class="rotulo-campo rotulo-com-valor">
      <span>{{ rotulo }}</span>
      <span class="valor-deslizante numero" :class="'tom-' + tom">{{ modelValue }}{{ sufixo }}</span>
    </span>
    <input
      type="range"
      class="deslizante"
      :class="'tom-' + tom"
      :min="min"
      :max="max"
      step="1"
      data-passo-roda="5"
      :value="modelValue"
      :style="{ '--pct': porcento + '%' }"
      @input="emit('update:modelValue', Number($event.target.value))"
    />
  </label>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  modelValue: { type: Number, required: true },
  rotulo: { type: String, required: true },
  min: { type: Number, required: true },
  max: { type: Number, required: true },
  // "vida" (vermelho) ou "mana" (azul): a mesma cor dos grupos do legado.
  tom: { type: String, default: "mana" },
  // O que vai depois do número: "%" nas barras de vida/mana, " u" numa distância.
  sufixo: { type: String, default: "%" },
});
const emit = defineEmits(["update:modelValue"]);

const porcento = computed(() =>
  ((props.modelValue - props.min) / (props.max - props.min || 1)) * 100);
</script>
