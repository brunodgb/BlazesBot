<template>
  <div class="aba-conteudo-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_config_chefe") }}</h4>
      <div class="grade-campos grade-2">
        <!-- TELA EM MS, ARMAZENAMENTO EM SEGUNDOS: a conversão mora em
             `formulario.js` (`segundosParaMs` / `msParaSegundos`). -->
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_intervalo_ataque") }}</span>
          <input v-model="form.bc.ataqueMs" type="number" min="100" max="5000" step="100"
                 class="entrada numero" />
        </label>
        <Deslizante v-model="form.bc.aoeMana" :rotulo="t('campo_aoe_mana')" :min="1" :max="100" tom="mana" />
      </div>
    </section>

    <!-- A CONTA DE RESET saiu daqui em 08/09/2026: é uma por conta logada, não
         uma por cave, e mora na aba Personagem. -->
    <section class="grupo-editor">
      <h4 class="titulo-grupo tom-mana">{{ t("grupo_rota_cave") }}</h4>
      <TeclaUsada :ids="['speed']" />
      <!-- INVERTIDO: o campo é `bc.matar_guardas`; marcado aqui = False lá.
           A conversão mora em `formulario.js`. -->
      <label class="opcao">
        <input v-model="form.bc.irDireto" type="checkbox" class="caixa" />
        <span>{{ t("ck_ir_direto_ao_boss") }} <Ajuda :texto="t('ajuda_ir_direto_ao_boss')" /></span>
      </label>
    </section>

    <!-- A QUANTIDADE DE CLIQUES É DESTA CAVE (voltou para cá em 29/09/2026;
         de 09/09 a 29/09 foi um número só do personagem). -->
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_venda_npc") }}</h4>
      <div class="grade-campos grade-3">
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_runs_antes_ir") }}</span>
          <input v-model="form.bc.runsVenda" type="number" min="1" max="999" step="1"
                 class="entrada numero" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_slot_inicial") }}</span>
          <input v-model="form.bc.slotVenda" type="number" min="1" max="24" step="1"
                 class="entrada numero" />
        </label>
        <label class="opcao opcao-ao-pe">
          <input v-model="form.bc.recomprarCharm" type="checkbox" class="caixa" />
          <span>{{ t("ck_recomprar_charm") }}</span>
        </label>
      </div>
      <TeclaUsada :ids="['stone']" />
    </section>
  </div>
</template>

<script setup>
import { inject } from "vue";
import Ajuda from "../../common/Ajuda.vue";
import Deslizante from "./Deslizante.vue";
import TeclaUsada from "./TeclaUsada.vue";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DO_FORMULARIO } from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const { t } = useI18n();
</script>
