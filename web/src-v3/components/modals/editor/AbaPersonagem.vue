<template>
  <div class="aba-conteudo-editor">
    <section class="grupo-editor">
      <div class="grade-campos grade-3">
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_login") }}</span>
          <input v-model="form.login" type="text" spellcheck="false" class="entrada"
                 :placeholder="t('ph_novo_login')" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_senha") }}</span>
          <!-- A senha real nunca chega aqui (DPAPI): o campo nasce VAZIO, e
               vazio mantém a gravada. O texto de dica diz qual é o caso. -->
          <input v-model="form.senha" type="password" spellcheck="false" class="entrada"
                 :placeholder="form.temSenha ? t('ph_senha_existe') : t('ph_digite_senha')" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_nick") }}</span>
          <input v-model="form.nick" type="text" spellcheck="false" class="entrada" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_montaria") }}</span>
          <select v-model="form.montaria" class="entrada">
            <option v-for="m in constantes.mounts || []" :key="m.pct" :value="m.pct">{{ m.texto }}</option>
          </select>
        </label>
        <!-- A CONTA DE RESET, UMA para todas as caves. Era um campo por cave e
             isso criava estados impossíveis: preencher um e esquecer o outro
             deixava a cave sem time. LISTA FECHADA (`opcoesDeReset`). -->
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_conta_reset") }} <Ajuda :texto="t('ajuda_conta_reset')" /></span>
          <select v-model="form.resetNick" class="entrada">
            <option v-for="(op, i) in opcoesReset" :key="i" :value="op.valor" :disabled="!op.ativa">
              {{ op.texto }}
            </option>
          </select>
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_grupo") }} <Ajuda :texto="t('ajuda_grupo')" /></span>
          <input v-model="form.grupo" type="text" spellcheck="false" maxlength="40" class="entrada"
                 :placeholder="t('ph_sem_grupo')" />
        </label>
      </div>

      <div class="linha-opcoes">
        <label class="opcao">
          <input v-model="form.catador" type="checkbox" class="caixa" />
          <span>{{ t("ck_catador") }}</span>
          <Ajuda :texto="t('ajuda_catador')" />
        </label>
        <!-- V3: a tecla da montaria ao lado dela (detalhe da v2). -->
        <TeclaUsada :ids="['mount', 'speed']" class="tecla-no-fim" />
      </div>
    </section>

    <!-- O PET NA LARGURA TODA, opções numa linha só (07/11/2026): em coluna
         estreita ele deixava 2/3 da linha vazios e empurrava as poções para
         fora da janela. A tecla segue no cabeçalho (29/09/2026). -->
    <section class="grupo-editor">
      <div class="cabecalho-grupo">
        <h4 class="titulo-grupo">{{ t("grupo_pet") }}</h4>
        <TeclaUsada :ids="['pet', 'petfood']" />
      </div>
      <div class="linha-opcoes linha-pet">
        <label class="opcao">
          <input v-model="form.pet.invocar" type="checkbox" class="caixa" />
          <span>{{ t("ck_pet_summon") }}</span>
        </label>
        <label class="opcao">
          <input v-model="form.pet.alimentarAoIniciar" type="checkbox" class="caixa" />
          <span>{{ t("ck_pet_feed_start") }}</span>
        </label>
        <label class="campo-em-linha tecla-no-fim">
          <span>{{ t("campo_pet_feed_min") }}</span>
          <input v-model="form.pet.alimentarACada" type="number" min="40" max="60" step="5"
                 class="entrada entrada-num entrada-curta" />
        </label>
      </div>
    </section>

    <section class="grupo-editor">
      <!-- V3: os nomes da v2, que dizem o que ACONTECE (os sentidos são os do
           `PotionConfig`), e a tecla que cada regra aperta, no cabeçalho. -->
      <div class="cabecalho-grupo">
        <h4 class="titulo-grupo tom-vida">{{ t("grupo_pocoes") }}</h4>
        <TeclaUsada :ids="['heal', 'hp', 'bhp']" />
      </div>
      <div class="grade-campos grade-3">
        <Deslizante v-model="form.pocoes.hp" :rotulo="t('campo_curar_antes_de_sair')" :min="1" :max="99" tom="vida" />
        <Deslizante v-model="form.pocoes.batalha" :rotulo="t('campo_pocao_de_luta_abaixo')" :min="1" :max="99" tom="vida" />
        <Deslizante v-model="form.pocoes.emergencia" :rotulo="t('campo_abortar_luta_abaixo')" :min="1" :max="99" tom="vida" />
      </div>
      <!-- CUIDAR DA MANA (16/11/2026): personagem fraco com pet ruim zera a mana
           na luta. Marcado, senta até 100% ao entrar na cave e, entre os bosses
           da HH, até o mínimo. Regra no backend: `bot/mana_da_cave.py`. -->
      <div class="grade-campos grade-3">
        <label class="opcao">
          <input v-model="form.pocoes.cuidarDaMana" type="checkbox" class="caixa" />
          <span>{{ t("ck_cuidar_da_mana") }}</span>
        </label>
        <Deslizante v-if="form.pocoes.cuidarDaMana" v-model="form.pocoes.manaEntreBosses"
                    :rotulo="t('campo_mana_entre_bosses')" :min="1" :max="99" tom="mana" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, inject } from "vue";
import Ajuda from "../../common/Ajuda.vue";
import Deslizante from "./Deslizante.vue";
import TeclaUsada from "./TeclaUsada.vue";
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DO_FORMULARIO, opcoesDeReset } from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const { constantes } = useBot();
const { t } = useI18n();

// Computado, e não montado uma vez: os textos das opções dependem do idioma.
const opcoesReset = computed(() =>
  opcoesDeReset(form.value.contasDeReset, form.value.resetGravado, t));
</script>
