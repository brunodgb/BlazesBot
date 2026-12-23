<template>
  <!-- SÓ O QUE O PCP TEM DE PRÓPRIO (decisão do usuário, 15/10/2026: "como HH e
       BC", sem recadastrar). Teclas, poções, Fada, time, reviver e a venda são
       os da conta; o ataque e o AoE são os do BC (`cave("pcp")` devolve o bloco
       do BC, um lugar só para editar). Por isso esta aba é curta. -->
  <!-- DUAS COLUNAS (30/11/2026): esquerda a rotina (fases, extras, dado),
       direita o correio e os limites de HP e mana. -->
  <div class="aba-conteudo-editor colunas-editor">
    <div class="coluna-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_pcp_fases") }}</h4>
      <div class="grade-campos grade-2">
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_pcp_fase1") }} <Ajuda :texto="t('ajuda_pcp_fase')" /></span>
          <input v-model="form.pcp.fase1" type="number" min="10" max="600" step="5"
                 class="entrada numero" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_pcp_fase2") }} <Ajuda :texto="t('ajuda_pcp_fase')" /></span>
          <input v-model="form.pcp.fase2" type="number" min="10" max="600" step="5"
                 class="entrada numero" />
        </label>
        <p class="dica-pcp celula-dupla">{{ t("dica_pcp_combate_do_bc") }}</p>
      </div>
    </section>

    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_pcp_extras") }}</h4>
      <div class="pilha-opcoes">
        <label class="opcao">
          <input v-model="form.pcp.dourada" type="checkbox" class="caixa" />
          <span>{{ t("ck_pcp_golden") }}</span>
          <Ajuda :texto="t('ajuda_pcp_golden')" />
        </label>
        <label class="opcao">
          <input v-model="form.pcp.coragem" type="checkbox" class="caixa" />
          <span>{{ t("ck_pcp_coragem") }}</span>
          <Ajuda :texto="t('ajuda_pcp_coragem')" />
        </label>
        <label class="opcao">
          <input v-model="form.pcp.pedra" type="checkbox" class="caixa" />
          <span>{{ t("ck_pcp_pedra") }}</span>
          <Ajuda :texto="t('ajuda_pcp_pedra')" />
        </label>
      </div>
    </section>

    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_pcp_dado") }}</h4>
      <!-- A escolha mora na MESMA janela de itens do Deletar (3ª lista): marcado
           rola o dado, o resto é abandonado. Salva ao fechar a janela, como as
           outras duas, por isso o formulário não carrega a lista. -->
      <button type="button" class="botao botao-secundario botao-bloco"
              :title="t('btn_itens_do_dado_title')" @click="abrirItens('pcp')">
        <PhDiceFive :size="15" />
        <span>{{ t("btn_itens_do_dado") }}</span>
        <span v-if="form.lixoPcp" class="contagem-lixo">({{ form.lixoPcp }} {{ t("lixo_para_dado") }})</span>
      </button>
    </section>
    </div>

    <div class="coluna-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_pcp_correio") }}</h4>
      <div class="pilha-opcoes">
        <label class="opcao">
          <input v-model="form.pcp.correio" type="checkbox" class="caixa" />
          <span>{{ t("ck_pcp_correio") }}</span>
          <Ajuda :texto="t('ajuda_pcp_correio')" />
        </label>
      </div>
      <!-- O nome em linha própria; os dois números lado a lado embaixo. -->
      <div class="grade-campos grade-2">
        <label class="campo-editor celula-dupla">
          <span class="rotulo-campo">{{ t("campo_pcp_destinatario") }}</span>
          <input v-model="form.pcp.destinatario" type="text" maxlength="40" spellcheck="false"
                 class="entrada" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_pcp_correio_limite") }}</span>
          <input v-model="form.pcp.correioLimite" type="number" min="1" max="500" step="1"
                 class="entrada numero" />
        </label>
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_pcp_correio_cada") }}</span>
          <input v-model="form.pcp.correioCada" type="number" min="1" max="1440" step="5"
                 class="entrada numero" />
        </label>
      </div>
      <!-- Não se digita mais a lista: o item de Dado ganha o botão do Correio na
           janela de itens (sempre o último passo do ciclo). -->
      <p class="dica-pcp">{{ t("nota_pcp_correio_lista") }}</p>
    </section>

    <!-- VIDA E MANA NUM CARD SÓ (30/11/2026): as duas poções, uma linha cada. -->
    <section class="grupo-editor">
      <h4 class="titulo-grupo tom-vida">{{ t("grupo_hollow_pocoes") }}</h4>
      <h5 class="subtitulo-grupo">{{ t("grupo_pcp_hp") }}</h5>
      <div class="grade-campos grade-2">
        <Deslizante v-model="form.pcp.hpBatalhaPct" :rotulo="t('campo_pcp_hp_pct')" :min="1" :max="99" tom="vida" />
      </div>
      <h5 class="subtitulo-grupo">{{ t("grupo_pcp_mana") }}</h5>
      <div class="grade-campos grade-2">
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_pcp_tecla_mana") }} <Ajuda :texto="t('ajuda_pcp_mana')" /></span>
          <input v-model="form.pcp.teclaMana" type="text" maxlength="8" spellcheck="false"
                 class="entrada numero" />
        </label>
        <Deslizante v-model="form.pcp.manaPct" :rotulo="t('campo_pcp_mana_pct')" :min="1" :max="99" tom="mana" />
      </div>
    </section>
    </div>
  </div>
</template>

<script setup>
import { inject } from "vue";
import { PhDiceFive } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import Deslizante from "./Deslizante.vue";
import { useI18n } from "../../../composables/useI18n";
import { CHAVE_DO_FORMULARIO, CHAVE_DOS_ITENS } from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const abrirItens = inject(CHAVE_DOS_ITENS);
const { t } = useI18n();
</script>

<style scoped>
.dica-pcp {
  margin: 0;
  align-self: end;
  color: var(--color-dim);
  font-size: 12px;
  line-height: 1.4;
}

textarea.entrada {
  resize: vertical;
  min-height: 64px;
  font: inherit;
}
</style>
