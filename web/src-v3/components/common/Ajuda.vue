<template>
  <!-- O "?" ao lado de um campo. O texto mora no balão ÚNICO da tela
       (`web/src-v3/ajuda.js`, ouvinte delegado) -- este elemento só o carrega.
       Focável: o balão também abre pelo teclado, e o leitor de tela lê o
       texto inteiro pelo `aria-label`. -->
  <span class="ajuda" tabindex="0" :data-ajuda="texto" :aria-label="texto">?</span>
</template>

<script setup>
defineProps({ texto: { type: String, required: true } });
</script>
