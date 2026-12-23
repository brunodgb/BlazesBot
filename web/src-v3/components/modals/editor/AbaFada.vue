<template>
  <!-- A FADA LIVRE (01/12/2026): a Fairy que cura e revive todo o time pelo painel
       do jogo, sem depender de o aliado ser conta do BlazesBot. Só os números
       moram aqui; as teclas são as da aba Teclas (o link leva até lá). O botão de
       ligar vale na hora, como os selos da lista: função é uma por conta. -->
  <div class="aba-conteudo-editor colunas-editor">
    <div class="coluna-editor">
      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_fada_funcao") }}</h4>
        <p class="dica-fada">{{ t("dica_fada_funcao") }}</p>
        <button type="button" class="botao botao-bloco"
                :class="ligada ? 'botao-secundario' : 'botao-primario'" @click="alternar">
          <PhPower :size="15" />
          <span>{{ ligada ? t("btn_fada_desligar") : t("btn_fada_ligar") }}</span>
        </button>
        <p class="dica-fada">
          {{ t("dica_fada_teclas") }}
          <button type="button" class="link-fada" @click="navegar('atalhos')">{{ t("btn_fada_ir_teclas") }}</button>
        </p>
      </section>

      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_fada_extras") }}</h4>
        <div class="opcoes-2">
          <label class="opcao">
            <input v-model="form.fadaLivre.somenteReviver" type="checkbox" class="caixa" />
            <span>{{ t("ck_fada_somente_reviver") }}</span>
            <Ajuda :texto="t('ajuda_fada_somente_reviver')" />
          </label>
          <label class="opcao">
            <input v-model="form.fadaLivre.focoEmReviver" type="checkbox" class="caixa" />
            <span>{{ t("ck_fada_foco_reviver") }}</span>
            <Ajuda :texto="t('ajuda_fada_foco_reviver')" />
          </label>
          <label class="opcao">
            <input v-model="form.fadaLivre.cureSpell" type="checkbox" class="caixa" />
            <span>{{ t("ck_fada_cure_spell") }}</span>
            <Ajuda :texto="t('ajuda_fada_cure_spell')" />
          </label>
          <label class="opcao">
            <input v-model="form.fadaLivre.usarCrystal" type="checkbox" class="caixa" />
            <span>{{ t("ck_fada_purple_crystal") }}</span>
            <Ajuda :texto="t('ajuda_fada_purple_crystal')" />
          </label>
          <label v-if="form.fadaLivre.usarCrystal" class="campo-editor linha-inteira">
            <span class="rotulo-campo">{{ t("campo_fada_tecla_crystal") }}</span>
            <CampoTecla :valor="form.fadaLivre.teclaCrystal" :titulo="t('dica_sem_tecla')"
                        @tecla="(v) => (form.fadaLivre.teclaCrystal = v)" />
          </label>
        </div>
      </section>

      <!-- DR (usuário, 06/12/2026): os chefes de lure. Cada flag só age com o
           chefe dela à vista. A barra é PROVISÓRIA: sai quando o AOE do Ding Yin
           for medido. -->
      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_fada_dr") }}</h4>
        <div class="opcoes-2">
          <label class="opcao">
            <input v-model="form.fadaLivre.fugirDoAroma" type="checkbox" class="caixa" />
            <span>{{ t("ck_fada_fugir_aroma") }}</span>
            <Ajuda :texto="t('ajuda_fada_fugir_aroma')" />
          </label>
          <label class="opcao">
            <input v-model="form.fadaLivre.dingYin" type="checkbox" class="caixa" />
            <span>{{ t("ck_fada_ding_yin") }}</span>
            <Ajuda :texto="t('ajuda_fada_ding_yin')" />
          </label>
        </div>
        <Deslizante v-if="form.fadaLivre.dingYin" v-model="form.fadaLivre.distanciaDingYin"
                    :rotulo="t('campo_fada_distancia_ding_yin')" :min="10" :max="40" sufixo=" u" tom="alerta" />
      </section>
    </div>

    <div class="coluna-editor">
      <section class="grupo-editor">
        <h4 class="titulo-grupo tom-vida">{{ t("grupo_fada_cura") }}</h4>
        <div class="grade-campos grade-2">
          <Deslizante v-model="form.fadaLivre.curarAbaixo" :rotulo="t('campo_fada_abaixo')" :min="2" :max="99" tom="vida" />
          <Deslizante v-model="form.fadaLivre.curarAte" :rotulo="t('campo_fada_ate')" :min="2" :max="100" tom="vida" />
          <Deslizante v-model="form.fadaLivre.critico" :rotulo="t('campo_fada_critico')" :min="1" :max="98" tom="vida" />
        </div>
        <p class="dica-fada">{{ t("dica_fada_cura") }}</p>
      </section>

      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_fada_mana") }}</h4>
        <div class="grade-campos grade-2">
          <Deslizante v-model="form.fadaLivre.sentarAbaixo" :rotulo="t('campo_fada_sentar')" :min="1" :max="98" tom="mana" />
          <Deslizante v-model="form.fadaLivre.levantarEm" :rotulo="t('campo_fada_levantar')" :min="2" :max="99" tom="mana" />
        </div>
        <p class="dica-fada">{{ t("dica_fada_mana") }}</p>
      </section>

      <!-- Grava NA HORA (fora do "Salvar alterações"), como a do APP. -->
      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_fada_posicao") }}</h4>
        <PosicaoFixa :uid="contaUidEditando || ''" funcao="fada_livre" dica="dica_posicao_fixa_fada" />
        <p class="dica-fada">{{ t("dica_posicao_fixa_fada") }}</p>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, inject } from "vue";
import { PhPower } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import CampoTecla from "./CampoTecla.vue";
import Deslizante from "./Deslizante.vue";
import PosicaoFixa from "./PosicaoFixa.vue";
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DE_NAVEGAR, CHAVE_DO_FORMULARIO } from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const navegar = inject(CHAVE_DE_NAVEGAR);
const { contas, contaUidEditando, definirFuncao } = useBot();
const { t } = useI18n();

// Ligada = a função desta conta é a Fada livre (o `funcao` que a lista traz).
const ligada = computed(() =>
  ((contas.value.find((c) => c.uid === contaUidEditando.value) || {}).funcao || "") === "fada_livre");

// Liga e desliga NA HORA (não passa pelo Salvar): é a mesma escrita dos selos.
function alternar() {
  definirFuncao(contaUidEditando.value, ligada.value ? "" : "fada_livre");
}
</script>

<style scoped>
.dica-fada {
  margin: 0;
  color: var(--color-dim);
  font-size: 12px;
  line-height: 1.4;
}

.opcoes-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px 14px;
}

.opcoes-2 > .opcao {
  margin-left: -6px;
}

.opcoes-2 > .linha-inteira {
  grid-column: 1 / -1;
}

.botao-bloco {
  margin: 8px 0;
}

.link-fada {
  padding: 0;
  border: 0;
  background: none;
  color: var(--color-accent, inherit);
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}
</style>
