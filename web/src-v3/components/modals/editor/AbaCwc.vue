<template>
  <!-- CWC (Chill Wind Cave). Mesmo desenho da aba Hollow: o time é o da aba
       Time, as outras teclas são da conta. -->
  <div class="aba-conteudo-editor colunas-editor">
    <div class="coluna-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_hollow_time") }} <Ajuda :texto="t('ajuda_cwc_time')" /></h4>
      <div class="resumo-time">
      <p class="explica-editor">
        {{ form.cwc.eMembro ? t("dica_cwc_membro") : t("dica_hollow_lider", { n: form.app.time.length }) }}
      </p>
        <button type="button" class="botao botao-secundario" @click="navegar('time')">
          <PhUsersThree :size="15" />
          <span>{{ t("btn_hollow_editar_time") }}</span>
        </button>
      </div>
      <!-- Vale o da conta líder, para o time todo. -->
      <label v-if="!form.cwc.eMembro" class="opcao">
        <input v-model="form.cwc.liderDeFora" type="checkbox" class="caixa" />
        <span>{{ t("ck_cwc_lider_de_fora") }}</span>
        <Ajuda :texto="t('ajuda_cwc_lider_de_fora')" />
      </label>
    </section>

    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_cwc_papel") }} <Ajuda :texto="t('ajuda_cwc_papel')" /></h4>
      <div class="pilha-opcoes">
        <label v-for="p in PAPEIS" :key="p" class="opcao">
          <input v-model="form.cwc.papel" type="radio" name="papel-cwc" class="caixa" :value="p"
                 :disabled="editandoFairy && form.cwc.fadaModo === 'hibrido'" />
          <span>{{ t(`opt_cwc_${p}`) }}</span>
        </label>
      </div>
    </section>

    <!-- As mesmas três escolhas da Fada do Hollow (usuário, 19/12/2026). -->
    <section v-if="editandoFairy" class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_hollow_fada") }} <Ajuda :texto="t('ajuda_cwc_fada')" /></h4>
      <div class="linha-opcoes">
        <label v-for="m in MODOS_DA_FADA" :key="m" class="opcao">
          <input v-model="form.cwc.fadaModo" type="radio" name="fada-cwc" class="caixa" :value="m" />
          <span>{{ t(`opt_hollow_fada_${m}`) }}</span>
        </label>
      </div>
      <div v-if="form.cwc.fadaModo !== 'dano'" class="grade-campos">
        <Deslizante v-if="form.cwc.fadaModo === 'hibrido'" v-model="form.cwc.fadaCurarAbaixo"
                    :rotulo="t('campo_hollow_fada_curar_abaixo')" :min="1" :max="99" tom="vida" />
        <Deslizante v-model="form.cwc.fadaCurarASi"
                    :rotulo="t('campo_cwc_fada_curar_a_si')" :min="1" :max="99" tom="vida" />
      </div>
    </section>

    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_cwc_guardioes") }} <Ajuda :texto="t('ajuda_cwc_guardioes')" /></h4>
      <div class="linha-opcoes">
        <label v-for="g in GUARDIOES" :key="g" class="opcao">
          <input v-model="form.cwc.guardioes" type="checkbox" class="caixa" :value="g" />
          <span>{{ g }}</span>
        </label>
      </div>
    </section>
    </div>

    <div class="coluna-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_cwc_ataques") }} <Ajuda :texto="t('ajuda_cwc_ataques')" /></h4>
      <div class="grade-teclas-editor ataques-cwc">
        <label v-for="(_, i) in form.cwc.ataques" :key="i" class="campo-editor">
          <span class="rotulo-campo">{{ t(ROTULOS_DE_ATAQUE[i]) }}</span>
          <CampoTecla :valor="form.cwc.ataques[i]" :titulo="t('dica_sem_tecla')"
                      @tecla="(v) => (form.cwc.ataques[i] = v)" />
        </label>
      </div>
      <!-- Só faz sentido com a tecla de AoE cadastrada na aba Teclas. -->
      <div v-if="form.teclas.aoe" class="linha-aoe">
      <label class="opcao">
        <input v-model="form.cwc.usarAoe" type="checkbox" class="caixa" />
        <span>{{ t("ck_hollow_aoe") }}</span>
        <Ajuda :texto="t('ajuda_hollow_aoe')" />
      </label>
      <Deslizante v-if="form.cwc.usarAoe" v-model="form.cwc.aoeMana"
                  :rotulo="t('campo_aoe_mana')" :min="1" :max="100" tom="mana" />
      </div>
    </section>

    <section class="grupo-editor">
      <h4 class="titulo-grupo tom-vida">{{ t("grupo_hollow_pocoes") }}</h4>
      <div class="linha-pocao">
        <h5 class="titulo-pocao">{{ t("sub_fora_da_luta") }}</h5>
        <Deslizante v-model="form.cwc.hp" rotulo="HP" :min="1" :max="99" tom="vida" />
        <Deslizante v-model="form.cwc.mp" rotulo="MP" :min="1" :max="99" tom="mana" />
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_hollow_tecla_mana") }}</span>
          <CampoTecla :valor="form.cwc.teclaMana" :titulo="t('dica_sem_tecla')"
                      @tecla="(v) => (form.cwc.teclaMana = v)" />
        </label>
      </div>
      <div class="linha-pocao">
        <h5 class="titulo-pocao">{{ t("sub_na_luta") }}</h5>
        <Deslizante v-model="form.cwc.hpBatalha" rotulo="HP" :min="1" :max="99" tom="vida" />
        <Deslizante v-model="form.cwc.mpBatalha" rotulo="MP" :min="1" :max="99" tom="mana" />
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_hollow_tecla_mana_batalha") }}</span>
          <CampoTecla :valor="form.cwc.teclaManaBatalha" :titulo="t('dica_sem_tecla')"
                      @tecla="(v) => (form.cwc.teclaManaBatalha = v)" />
        </label>
      </div>
      <div class="linha-pocao">
        <h5 class="titulo-pocao">{{ t("grupo_cwc_hp_seguro") }}</h5>
        <Deslizante v-model="form.cwc.hpSeguro" rotulo="HP" :min="1" :max="100" tom="vida"
                    class="celula-dupla" />
      </div>
    </section>
    </div>
  </div>
</template>

<script setup>
import { inject, watch } from "vue";
import { PhUsersThree } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import CampoTecla from "./CampoTecla.vue";
import Deslizante from "./Deslizante.vue";
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DE_NAVEGAR, CHAVE_DO_FORMULARIO } from "../../../editor/formulario";

const PAPEIS = ["normal", "kite", "parado"];
const MODOS_DA_FADA = ["cura", "dano", "hibrido"];
// Nomes dos mobs no jogo (`bot/cwc/mapa_cwc.GUARDIOES`): não se traduzem.
const GUARDIOES = ["Earth", "Fire", "Water", "Wood", "Metal"];
const ROTULOS_DE_ATAQUE = ["tecla_atk_fraco", "tecla_atk_forte", "tecla_atk3", "tecla_atk4"];

const form = inject(CHAVE_DO_FORMULARIO);
const navegar = inject(CHAVE_DE_NAVEGAR);
const { t } = useI18n();
const { editandoFairy } = useBot();

// A Fada híbrida ataca de longe, como no Hollow: escolher a híbrida liga o kite.
watch(() => form.value?.cwc.fadaModo, (modo) => {
  if (modo === "hibrido") form.value.cwc.papel = "kite";
});
</script>

<style scoped>
/* Os quatro ataques numa linha só. */
.ataques-cwc {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

input[type="radio"].caixa {
  border-radius: 50%;
}
</style>
