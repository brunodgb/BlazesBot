<template>
  <!-- O DAMAGE (05/12/2026): quem bate no que está na mira, com poção na luta e o
       jeito de reviver. Vale para toda classe, a Fairy também. O botão de
       ligar vale na hora, como os selos da lista: função é uma por conta. -->
  <div class="aba-conteudo-editor colunas-editor">
    <div class="coluna-editor">
      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_damage_funcao") }}</h4>
        <p class="dica-damage">{{ t("dica_damage_funcao") }}</p>
        <button type="button" class="botao botao-bloco"
                :class="ligada ? 'botao-secundario' : 'botao-primario'" @click="alternar">
          <PhPower :size="15" />
          <span>{{ ligada ? t("btn_damage_desligar") : t("btn_damage_ligar") }}</span>
        </button>
        <label class="opcao">
          <input v-model="form.damage.reviverDireto" type="checkbox" class="caixa" />
          <span>{{ t("ck_damage_reviver_direto") }}</span>
          <Ajuda :texto="t('ajuda_damage_reviver_direto')" />
        </label>
      </section>

      <!-- Tudo do DR junto: o Boss Aroma e o DR Lure (06/12/2026: girar montado
           pela arena em vez de bater). -->
      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_damage_lure") }}</h4>
        <label class="opcao">
          <input v-model="form.damage.bossAromaDr" type="checkbox" class="caixa" />
          <span>{{ t("ck_damage_aroma") }}</span>
          <Ajuda :texto="t('ajuda_damage_aroma')" />
        </label>
        <label class="opcao">
          <input v-model="form.damage.lure" type="checkbox" class="caixa" />
          <span>{{ t("ck_damage_lure") }}</span>
          <Ajuda :texto="t('ajuda_damage_lure')" />
        </label>
        <template v-if="form.damage.lure">
          <Deslizante v-model="form.damage.lureDistancia" :rotulo="t('campo_damage_lure_distancia')"
                      :min="1" :max="50" sufixo=" u" />
          <p class="dica-damage">{{ t("dica_damage_lure") }}</p>
        </template>
      </section>
    </div>

    <div class="coluna-editor">
      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_damage_ataques") }} <Ajuda :texto="t('ajuda_damage_ataques')" /></h4>
        <div class="grade-teclas-editor ataques-damage">
          <label v-for="(_, i) in form.damage.ataques" :key="i" class="campo-editor">
            <span class="rotulo-campo">{{ t(ROTULOS_DE_ATAQUE[i]) }}</span>
            <CampoTecla :valor="form.damage.ataques[i]" :titulo="t('dica_sem_tecla')"
                        @tecla="(v) => (form.damage.ataques[i] = v)" />
          </label>
        </div>
        <!-- Só faz sentido com a tecla de AoE cadastrada na aba Teclas. -->
        <label v-if="form.teclas.aoe" class="opcao">
          <input v-model="form.damage.usarAoe" type="checkbox" class="caixa" />
          <span>{{ t("ck_damage_aoe") }}</span>
        </label>
        <Deslizante v-if="form.teclas.aoe && form.damage.usarAoe" v-model="form.damage.aoeMana"
                    :rotulo="t('campo_aoe_mana')" :min="1" :max="100" tom="mana" />
      </section>

      <section class="grupo-editor">
        <h4 class="titulo-grupo tom-vida">{{ t("grupo_damage_pocoes") }}</h4>
        <div class="grade-campos grade-3">
          <Deslizante v-model="form.damage.hp" rotulo="HP" :min="1" :max="99" tom="vida" />
          <Deslizante v-model="form.damage.mp" rotulo="MP" :min="1" :max="99" tom="mana" />
          <label class="campo-editor">
            <span class="rotulo-campo">{{ t("campo_damage_tecla_mana") }}</span>
            <CampoTecla :valor="form.damage.teclaMana" :titulo="t('dica_sem_tecla')"
                        @tecla="(v) => (form.damage.teclaMana = v)" />
          </label>
        </div>
        <p class="dica-damage">{{ t("dica_damage_pocoes") }}</p>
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
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DO_FORMULARIO } from "../../../editor/formulario";

const ROTULOS_DE_ATAQUE = ["tecla_atk_fraco", "tecla_atk_forte", "tecla_atk3", "tecla_atk4"];

const form = inject(CHAVE_DO_FORMULARIO);
const { contas, contaUidEditando, definirFuncao } = useBot();
const { t } = useI18n();

// Ligada = a função desta conta é o Damage (o `funcao` que a lista traz).
const ligada = computed(() =>
  ((contas.value.find((c) => c.uid === contaUidEditando.value) || {}).funcao || "") === "damage");

// Liga e desliga NA HORA (não passa pelo Salvar): é a mesma escrita dos selos.
function alternar() {
  definirFuncao(contaUidEditando.value, ligada.value ? "" : "damage");
}
</script>

<style scoped>
.dica-damage {
  margin: 0;
  color: var(--color-dim);
  font-size: 12px;
  line-height: 1.4;
}

.botao-bloco {
  margin: 8px 0;
}

/* Os quatro ataques numa linha só, como na aba Hollow. */
.ataques-damage {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}
</style>
