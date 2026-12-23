<template>
  <!-- V3: A HH SEM ROLAGEM (pedido do usuário: "remover os rolamentos... tem
       textos desnecessários, coisas que o jogador já sabe"). Saíram os três
       parágrafos de aviso da v1 (reset, combate, vendedor); o que cada campo faz
       continua no "?" dele. O reset e o combate viram um bloco só. -->
  <div class="aba-conteudo-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_combate") }}</h4>
      <div class="grade-campos grade-3">
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_intervalo_ataque") }} <Ajuda :texto="t('ajuda_hh_delay')" /></span>
          <input v-model="form.hh.ataqueMs" type="number" min="100" max="5000" step="100"
                 class="entrada numero" />
        </label>
        <Deslizante v-model="form.hh.aoe" :rotulo="t('campo_aoe_mana')" :min="1" :max="100" tom="mana" />
        <!-- O LIXO DA HH É SEMPRE JOGADO FORA (25/10/2026, decisão do usuário):
             saiu a caixa "Jogar o lixo da HH fora"; não querer apagar é não
             marcar item nenhum. Saiu também "Limpar mobs a cada (a pé)": a HH
             anda sempre montada até o boss. -->
        <div class="pilha-opcoes">
          <button type="button" class="botao botao-secundario botao-bloco"
                  :title="t('btn_itens_do_lixo_title')" @click="abrirItens('hh')">
            <PhTrashSimple :size="15" />
            <span>{{ t("btn_itens_do_lixo") }}</span>
            <span v-if="form.lixoHh" class="contagem-lixo">({{ form.lixoHh }} {{ t("lixo_para_apagar") }})</span>
          </button>
          <!-- LIMPEZA ENTRE BOSSES (14/12/2026): a mesma lista, apagada dentro
               da cave depois de cada boss menos o último. Só a HH tem vários. -->
          <label class="opcao">
            <input v-model="form.hh.limparEntreBosses" type="checkbox" class="caixa" />
            <span>{{ t("ck_limpar_entre_bosses_hh") }} <Ajuda :texto="t('ajuda_limpar_entre_bosses_hh')" /></span>
          </label>
        </div>
      </div>
    </section>

    <!-- A CURA ENTRE OS BOSSES (25/10/2026): depois de cada ponto, antes de
         montar. O "até" nunca fica abaixo do "abaixo de" + 1; 0 desliga. -->
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_cura_entre_bosses") }} <Ajuda :texto="t('ajuda_cura_entre_bosses')" /></h4>
      <div class="grade-campos grade-2">
        <Deslizante v-model="form.hh.curaAbaixo" :rotulo="t('campo_hh_curar_abaixo')" :min="0" :max="99" tom="vida" />
        <Deslizante v-model="form.hh.curaAte" :rotulo="t('campo_hh_curar_ate')" :min="1" :max="100" tom="vida" />
      </div>
    </section>

    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_venda") }}</h4>
      <div class="grade-campos grade-4">
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_vender_slot") }} <Ajuda :texto="t('ajuda_hh_vender_slot')" /></span>
          <input v-model="form.hh.slot" type="number" min="1" max="24" step="1"
                 class="entrada numero" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_vender_max_runs") }}</span>
          <input v-model="form.hh.runs" type="number" min="1" max="50" step="1"
                 class="entrada numero" />
        </label>
        <label class="opcao opcao-ao-pe">
          <input v-model="form.hh.reporPocoes" type="checkbox" class="caixa" />
          <span>{{ t("ck_repor_pocoes_hh") }} <Ajuda :texto="t('ajuda_repor_pocoes_hh')" /></span>
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_pocoes_manter_hh") }} <Ajuda :texto="t('ajuda_pocoes_manter_hh')" /></span>
          <input v-model="form.hh.pocoesManter" type="number" min="0" max="999" step="5"
                 class="entrada numero" :disabled="!form.hh.reporPocoes" />
        </label>
      </div>
    </section>
  </div>
</template>

<script setup>
import { inject, watch } from "vue";
import { PhTrashSimple } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import Deslizante from "./Deslizante.vue";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DO_FORMULARIO, CHAVE_DOS_ITENS } from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const abrirItens = inject(CHAVE_DOS_ITENS);
const { t } = useI18n();

// "Abaixo de" sempre menor que "até": quem se move empurra o outro.
// `form` é um Ref (o template desembrulha, o script não) e nasce null.
watch(() => form.value?.hh.curaAbaixo, (v) => {
  const hh = form.value?.hh;
  if (hh && v >= hh.curaAte) hh.curaAte = Math.min(100, v + 1);
});
watch(() => form.value?.hh.curaAte, (v) => {
  const hh = form.value?.hh;
  if (hh && v <= hh.curaAbaixo) hh.curaAbaixo = Math.max(0, v - 1);
});
</script>
