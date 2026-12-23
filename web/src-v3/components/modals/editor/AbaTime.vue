<template>
  <!-- O TIME TEM ABA PRÓPRIA (usuário, 15/11/2026): a lista é UMA por líder e
       serve a qualquer função (APP, Hollow, PCP), então não mora na aba de uma
       delas. O que é só do APP (o modo da macro e a Fada) continua na aba APP. -->
  <div class="aba-conteudo-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_time") }} <Ajuda :texto="t('ajuda_time_unico')" /></h4>
      <div class="pilha-opcoes">
        <div class="cabecalho-time">
          <span class="rotulo-campo">{{ t("campo_contas_time") }}</span>
          <span class="contagem-time numero">{{ form.app.time.length }}/{{ MAXIMO_DO_TIME }}</span>
        </div>
        <!-- A LISTA VEM FILTRADA DO BACKEND (`_candidatas_do_time`): conta
             inativa, farmando a cave ou já no time de outro líder não aparece,
             e `ocultas` diz quantas ficaram de fora. Conta com MOTIVO só chega
             aqui se já estiver no time -- e fica HABILITADA e MARCADA, com o
             motivo à vista: tirar continua sendo decisão do líder. -->
        <div class="lista-time">
          <p v-if="!form.contasDoTime.length" class="explica-editor">
            {{ form.ocultasDoTime
              ? `${t("rotulo_nenhuma_conta_disp")} — ${notaOcultas}.`
              : t("rotulo_nenhuma_outra_conta") }}
          </p>
          <!-- TETO SEM MENSAGEM DE ERRO: ao chegar em 4, o que sobra fica
               desabilitado. Deixar clicar e recusar depois é pior. -->
          <label v-for="c in form.contasDoTime" :key="c.login" class="opcao"
                 :class="{ 'conflito-do-time': !!c.motivo, 'opcao-bloqueada': bloqueada(c) }">
            <input type="checkbox" class="caixa" :value="c.login" :checked="marcada(c)"
                   :disabled="bloqueada(c)" @change="alternarTime(c, $event.target.checked)" />
            <span>{{ c.nick ? `${c.nick} (${c.login})` : `(${c.login})` }}{{
              c.motivo ? ` — ${c.motivo}` : "" }}</span>
          </label>
          <p v-if="form.contasDoTime.length && form.ocultasDoTime" class="explica-editor">
            {{ notaOcultas }}
          </p>
        </div>
      </div>
    </section>
    <!-- EMPRESTADAS PARA A HOLLOW -- CAIXA PRÓPRIA (usuário, 29/11/2026: *"os
         emprestados aparecem em uma segunda caixa, deixando claro que são para
         a função hollow e que são emprestados"*). Aparece com QUALQUER função
         ligada, para editar antes; só vale quando a Hollow larga
         (`bot/emprestimo.py`). Seguidoras de um time do APP, Fadas primeiro. O
         teto de vagas é o mesmo do time: as emprestadas contam nele. -->
    <section v-if="form.emprestaveis && form.emprestaveis.length" class="grupo-editor">
      <h4 class="titulo-grupo">
        {{ t("grupo_emprestadas_hollow") }} <Ajuda :texto="t('ajuda_pegar_emprestado')" />
      </h4>
      <div class="pilha-opcoes">
        <div class="cabecalho-time">
          <span class="rotulo-campo">{{ t("campo_pegar_emprestado") }}</span>
          <span class="contagem-time numero">{{ emprestadasMarcadas }}</span>
        </div>
        <div class="lista-time">
          <label v-for="c in form.emprestaveis" :key="c.login" class="opcao"
                 :class="{ 'opcao-bloqueada': bloqueada(c) }">
            <input type="checkbox" class="caixa" :value="c.login" :checked="marcada(c)"
                   :disabled="bloqueada(c)" @change="alternarTime(c, $event.target.checked)" />
            <span>{{ c.nick ? `${c.nick} (${c.login})` : `(${c.login})` }}{{
              c.fada ? ` — ${t("rotulo_fada")}` : "" }} — {{ t("rotulo_do_time_de", { lider: c.lider }) }}</span>
          </label>
        </div>
        <p class="explica-editor">{{ t("nota_emprestadas_so_hollow") }}</p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, inject } from "vue";
import Ajuda from "../../common/Ajuda.vue";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DO_FORMULARIO, MAXIMO_DO_TIME } from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const { t } = useI18n();

const notaOcultas = computed(() => (form.value.ocultasDoTime === 1
  ? t("nota_1_conta_oculta")
  : t("nota_n_contas_ocultas", { n: form.value.ocultasDoTime })));

const emprestadasMarcadas = computed(() =>
  (form.value.emprestaveis || []).filter((c) => form.value.app.time.includes(c.login)).length);

const marcada = (c) => form.value.app.time.includes(c.login);
const bloqueada = (c) => !marcada(c) && form.value.app.time.length >= MAXIMO_DO_TIME;

function alternarTime(c, marcar) {
  const time = form.value.app.time.filter((l) => l !== c.login);
  if (marcar) time.push(c.login);
  form.value.app.time = time;
}
</script>
