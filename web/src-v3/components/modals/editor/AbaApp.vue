<template>
  <Teleport defer to="#acoes-da-aba">
    <div class="macro-arquivo-acoes">
      <button type="button" class="botao botao-sm botao-fantasma" @click="exportarMacro">
        <PhExport :size="14" />{{ t("btn_macro_exportar") }}
      </button>
      <button type="button" class="botao botao-sm botao-fantasma" @click="importarMacro">
        <PhDownloadSimple :size="14" />{{ t("btn_macro_importar") }}
      </button>
    </div>
  </Teleport>
  <!-- ESQUERDA a macro numa coluna estreita, a única parte que rola (em duas
       colunas, sem rolar, o usuário não gostou, 22/12/2026); DIREITA o resto. -->
  <div class="aba-conteudo-editor aba-app-editor">
    <div class="macro-painel">
      <div class="macro-cabecalho" aria-hidden="true">
        <span>#</span><span>{{ t("col_tecla") }}</span><span>{{ t("col_delay_ms") }}</span>
      </div>
      <div class="macro-lista scroll-thin">
        <!-- A LINHA 0: o TAB, e o tempo depois dele. "Como a macro 0, mas sem
             poder editar o botão e não pode colocar em outro lugar, sempre será
             a primeira, e o tempo sim será editável." A tecla é a do próximo
             alvo no Keys Setting do JOGO (lida na chegada ao mundo). -->
        <div class="macro-linha linha-do-tab">
          <span class="macro-n">0</span>
          <input class="captura campo-tecla tem-tecla" type="text" readonly disabled
                 :value="form.tabDoJogo || '—'" :title="t('dica_tab_prox_alvo')" />
          <input v-model="form.app.esperaTab" type="number" class="entrada entrada-num"
                 :min="MINIMO_DELAY_MS" :max="MAXIMO_ESPERA_APP" :step="PASSO_ESPERA_APP"
                 :title="t('dica_espera_tab')" />
        </div>
        <!-- A MESMA TECLA PODE REPETIR AQUI -- regra de ecossistema: na macro a
             repetição é o uso normal. Por isso o campo não passa pelo filtro da
             aba Teclas. Linha SEM tecla é ignorada pelo bot, e aparece apagada. -->
        <div v-for="(p, i) in form.app.passos" :key="i" class="macro-linha app-linha"
             :class="{ vazia: !p.tecla }">
          <span class="macro-n">{{ i + 1 }}</span>
          <CampoTecla :valor="p.tecla" @tecla="(v) => (p.tecla = v)" />
          <input v-model="p.espera" type="number" class="entrada entrada-num"
                 :min="MINIMO_DELAY_MS" :max="MAXIMO_ESPERA_APP" :step="PASSO_ESPERA_APP" />
        </div>
      </div>
    </div>

    <!-- A LATERAL POR ASSUNTO (30/11/2026): no topo a chave do modo e o limite
         de mortes (o que liga e o que desliga o APP); embaixo, duas colunas de
         altura parecida, para caber SEM ROLAGEM em 1200x800 (usuário, 22/12/2026):
         Posição e Cura de um lado, Time, Ataque e Bolsa do outro. -->
    <aside class="app-lateral-editor scroll-thin">
      <section class="grupo-editor faixa-app" :class="{ ligado: form.app.ligado }"
               :aria-label="t('grupo_modo_app')">
        <label class="opcao">
          <input v-model="form.app.ligado" type="checkbox" class="caixa" />
          <span class="faixa-app-rotulo">{{ t("ck_app_ligado") }}</span>
        </label>
        <!-- O LIMITE DE MORTES SEGUIDAS (16/10/2026): conta ao reviver; a do
             revive pela Fada não conta. Ver `bot/morte.py`. -->
        <label class="campo-em-linha">
          <span>{{ t("campo_mortes_para_parar") }} <Ajuda :texto="t('campo_mortes_para_parar_title')" /></span>
          <select v-model.number="form.app.mortes" class="entrada entrada-curta">
            <option v-for="n in MAXIMO_DE_MORTES" :key="n" :value="n">{{ n }}</option>
          </select>
        </label>
      </section>

      <div class="coluna-editor">

      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_posicao") }}</h4>
        <div class="pilha-opcoes">
          <label class="opcao">
            <input v-model="form.app.travar" type="checkbox" class="caixa" />
            <span>{{ t("ck_travar_posicao") }} <Ajuda :texto="t('ck_travar_posicao_title')" /></span>
          </label>
          <!-- A COORDENADA FIXA só existe com a trava ligada (16/10/2026). -->
          <PosicaoFixa v-if="form.app.travar" :uid="contaUidEditando || ''" />
          <!-- A LONJURA (25/11/2026): o raio do perímetro. No time vale a do líder,
               então a seguidora não vê o campo. Ver `config.normalizar_raio`. -->
          <label v-if="form.app.travar && !form.app.lider" class="campo-em-linha">
            <span>{{ t("campo_lonjura") }} <Ajuda :texto="t('campo_lonjura_title')" /></span>
            <input v-model.number="form.app.raio" type="number" :min="RAIO_MINIMO"
                   :max="RAIO_MAXIMO" step="1" class="entrada entrada-num entrada-curta" />
          </label>
          <label class="campo-em-linha">
            <span>{{ t("campo_shuffle") }} <Ajuda :texto="t('campo_shuffle_title')" /></span>
            <input v-model="form.app.shuffle" type="number" min="0" max="999" step="5"
                   class="entrada entrada-num entrada-curta" />
          </label>
          <label v-if="!form.app.lider" class="opcao">
            <input v-model="form.app.posicaoPerfeita" type="checkbox" class="caixa" />
            <span>{{ t("ck_posicao_perfeita") }} <Ajuda :texto="t('ck_posicao_perfeita_title')" /></span>
          </label>
        </div>
      </section>

      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_cura_app") }}</h4>
        <div class="pilha-opcoes">
          <!-- DESTA conta, líder ou não: a poção sai da bolsa dela. 0 = nunca. -->
          <label class="campo-em-linha" for="pocao-em-luta">
            <span>{{ t("campo_pocao_batalha") }} <Ajuda :texto="t('campo_pocao_batalha_title')" /></span>
            <TeclaUsada v-if="Number(form.app.pocaoBatalha) > 0" compacta :ids="['bhp']" />
            <input id="pocao-em-luta" v-model="form.app.pocaoBatalha" type="number" min="0" max="99" step="5"
                   class="entrada entrada-num entrada-curta" />
          </label>
          <template v-if="!form.app.lider">
          <label class="campo-em-linha">
            <span>{{ t("campo_cura_pedir") }} <Ajuda :texto="t('campo_cura_pedir_title')" /></span>
            <input v-model="form.app.curaPedir" type="number" min="1" max="100" step="5"
                   class="entrada entrada-num entrada-curta" />
          </label>
          <label class="campo-em-linha">
            <span>{{ t("campo_cura_parar") }} <Ajuda :texto="t('campo_cura_parar_title')" /></span>
            <input v-model="form.app.curaParar" type="number" min="1" max="100" step="5"
                   class="entrada entrada-num entrada-curta" />
          </label>
          <label class="opcao">
            <input v-model="form.app.curaSemParar" type="checkbox" class="caixa" />
            <span>{{ t("ck_cura_sem_parar") }} <Ajuda :texto="t('ck_cura_sem_parar_title')" /></span>
            <TeclaUsada v-if="form.app.curaSemParar" compacta :ids="['cure']" />
          </label>
          </template>
        </div>
      </section>
      </div>

      <div class="coluna-editor">
      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_time") }} <Ajuda :texto="t('ajuda_time_unico')" /></h4>
        <div class="pilha-opcoes">
          <!-- SEGUIDORA DE TIME (25/11/2026): o que só o líder decide some daqui,
               para a tela não mostrar opção que não manda em nada. A Fada fica:
               é escolha DESTA conta. -->
          <p v-if="form.app.lider" class="explica-editor">
            {{ t("dica_config_do_lider", { lider: form.app.lider }) }}
          </p>
          <template v-else>
          <!-- O modo pertence ao líder; seguidores consultam esta escolha. -->
          <label class="campo-editor">
            <span class="rotulo-campo">{{ t("campo_modo_macro_time") }} <Ajuda :texto="t('dica_time_macro_individual')" /></span>
            <select v-model="form.app.timeModo" class="entrada">
              <option value="copiar">{{ t("opt_time_copiar_macro") }}</option>
              <option value="individual">{{ t("opt_time_macro_individual") }}</option>
            </select>
          </label>
          <!-- A LISTA MORA NA ABA TIME (15/11/2026): é a mesma do Hollow e do PCP. -->
          <div class="resumo-time">
            <p class="explica-editor">{{ t("dica_time_na_aba", { n: form.app.time.length }) }}</p>
            <button type="button" class="botao botao-sm botao-secundario" @click="navegar('time')">
              <PhUsersThree :size="14" />
              <span>{{ t("btn_editar_time") }}</span>
            </button>
          </div>
          </template>

          <!-- Só a Fairy cura. Já marcada em outra classe, aparece para poder desmarcar. -->
          <label v-if="editandoFairy || form.app.fada" class="opcao">
            <input v-model="form.app.fada" type="checkbox" class="caixa" />
            <span>{{ t("ck_fada") }} <Ajuda :texto="t('ck_fada_title')" /></span>
          </label>
        </div>
      </section>

      <!-- O ATAQUE DO TIME: só o LÍDER vê, e só com alguém no time além dele;
           vale para o time inteiro. Juntar (26/11/2026, `bot/sozinho.py`) e
           sem a Fada no spot só revida (29/11/2026, `bot/emprestimo.py`). -->
      <section v-if="!form.app.lider && form.app.time.length >= 1" class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_ataque_do_time") }}</h4>
        <div class="pilha-opcoes">
          <label class="campo-em-linha">
            <span>{{ t("campo_minimo_para_atacar") }} <Ajuda :texto="t('campo_minimo_para_atacar_title')" /></span>
            <select v-model.number="form.app.minimoParaAtacar" class="entrada entrada-curta">
              <option v-for="n in form.app.time.length + 1" :key="n" :value="n">{{ n }}</option>
            </select>
          </label>
          <label class="opcao">
            <input v-model="form.app.derrubarSozinho" type="checkbox" class="caixa" />
            <span>{{ t("ck_derrubar_sozinho") }} <Ajuda :texto="t('ck_derrubar_sozinho_title')" /></span>
          </label>
          <label class="opcao">
            <input v-model="form.app.soRevidarSemFada" type="checkbox" class="caixa" />
            <span class="texto-numa-linha">{{ t("ck_so_revidar_sem_fada") }} <Ajuda :texto="t('ck_so_revidar_sem_fada_title')" /></span>
          </label>
        </div>
      </section>

      <section class="grupo-editor">
        <h4 class="titulo-grupo">{{ t("grupo_bolsa") }}</h4>
        <div class="pilha-opcoes">
          <!-- ÚNICO campo numérico que aceita 0, e o 0 é um MODO: "nunca apagar".
               Apagar item não tem desfazer, então tirar essa saída seria pior
               que a inconsistência (docs/decisoes/interface.md). -->
          <label class="campo-em-linha">
            <span>{{ t("campo_limpar_bolsa") }} <Ajuda :texto="t('campo_limpar_bolsa_title')" /></span>
            <input v-model="form.app.limpar" type="number" min="0" max="999" step="1"
                   class="entrada entrada-num entrada-curta" />
          </label>
          <!-- A JANELA DOS ITENS, colada no "limpar a cada": é a outra metade da
               mesma decisão -- com que frequência apagar, e O QUE apagar. O
               contador (selo) evita abrir a janela só para conferir. -->
          <button type="button" class="botao botao-secundario botao-bloco"
                  :title="t('btn_itens_do_lixo_title')" @click="abrirItens('app')">
            <PhTrashSimple :size="15" />
            <span>{{ t("btn_itens_do_lixo") }}</span>
            <span v-if="form.lixoApp" class="selo-contagem"
                  :title="`${form.lixoApp} ${t('lixo_para_apagar')}`">{{ form.lixoApp }}</span>
          </button>
        </div>
      </section>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { inject } from "vue";
import { PhDownloadSimple, PhExport, PhTrashSimple, PhUsersThree } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import CampoTecla from "./CampoTecla.vue";
import PosicaoFixa from "./PosicaoFixa.vue";
import TeclaUsada from "./TeclaUsada.vue";
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { usePywebview } from "../../../composables/usePywebview";
import { useToast } from "../../../composables/useToast";
import { useConfirmar } from "../../../composables/useConfirmar";
import {
  CHAVE_DE_NAVEGAR,
  CHAVE_DO_FORMULARIO,
  CHAVE_DOS_ITENS,
  MAXIMO_DE_MORTES,
  MAXIMO_ESPERA_APP,
  MINIMO_DELAY_MS,
  PASSO_ESPERA_APP,
  RAIO_MAXIMO,
  RAIO_MINIMO,
} from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const abrirItens = inject(CHAVE_DOS_ITENS);
const navegar = inject(CHAVE_DE_NAVEGAR);
const { t } = useI18n();
const { contaUidEditando, editandoFairy } = useBot();
const { chamar } = usePywebview();
const { toast } = useToast();
const { confirmar, avisar } = useConfirmar();

async function exportarMacro() {
  const macro = {
    steps: form.value.app.passos.map((p) => ({
      key: p.tecla || "",
      delay_ms: Number(p.espera) || 800,
    })),
    espera_depois_do_tab_ms: Number(form.value.app.esperaTab) || 1000,
  };
  const r = await chamar("exportar_macro_da_conta", contaUidEditando.value, macro);
  if (!r || r.cancelado) return;
  if (!r.ok) {
    if (r.erro) avisar(r.erro);
    return;
  }
  toast(t("msg_macro_exportada"), "ok");
}

async function importarMacro() {
  const r = await chamar("importar_macro_da_conta", contaUidEditando.value);
  if (!r || r.cancelado) return;
  if (!r.ok) {
    if (r.erro) avisar(r.erro);
    return;
  }
  if (!(await confirmar(t("confirmar_importar_macro", { conta: r.conta || t("rotulo_esta_conta") })))) return;
  form.value.app.passos = r.steps.map((p) => ({ tecla: p.key || "", espera: p.delay_ms }));
  form.value.app.esperaTab = r.espera_depois_do_tab_ms;
  toast(t("msg_macro_importada"), "ok");
}
</script>
