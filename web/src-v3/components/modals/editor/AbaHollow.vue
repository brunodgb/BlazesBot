<template>
  <!-- OS CAMPOS DO `HollowPanel` DO FAUSTOBOT, mais os ataques próprios (usuário,
       09/11/2026). O time é o da aba Time e as outras teclas são da conta; os
       números de combate são os do BC (`cave("hollow")` devolve o bloco do BC). -->
  <!-- DUAS COLUNAS (30/11/2026): à esquerda o que a rotina FAZ (time, rotina,
       antes e depois); à direita com o que ela luta (ataques, poções, fada).
       Uma pilha só
       deixava cada caixa com a largura toda e o conteúdo em menos da metade. -->
  <div class="aba-conteudo-editor colunas-editor">
    <div class="coluna-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_hollow_time") }} <Ajuda :texto="t('ajuda_hollow_time')" /></h4>
      <div class="resumo-time">
      <p class="explica-editor">
        {{ form.hollow.eMembro ? t("dica_hollow_membro") : t("dica_hollow_lider", { n: form.app.time.length }) }}
      </p>
      <div class="botoes-time">
        <button type="button" class="botao botao-secundario" @click="navegar('time')">
          <PhUsersThree :size="15" />
          <span>{{ t("btn_hollow_editar_time") }}</span>
        </button>
        <button type="button" class="botao botao-secundario" :title="t('dica_hollow_reset')"
                :disabled="zerando" @click="zerarOEstado">
          <PhArrowCounterClockwise :size="15" />
          <span>{{ t("btn_hollow_reset") }}</span>
        </button>
      </div>
      </div>
    </section>

    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_hollow_config") }}</h4>
      <div class="pilha-opcoes">
        <div class="linha-hollow">
          <label class="opcao">
            <input v-model="form.hollow.rodar" type="checkbox" class="caixa" />
            <span>{{ t("ck_hollow_run") }}</span>
          </label>
          <label v-for="n in VEZES" :key="n" class="opcao">
            <input v-model="form.hollow.vezes" type="radio" name="vezes-hollow" class="caixa" :value="n" />
            <span class="numero">{{ n }}x</span>
          </label>
        </div>
        <label class="opcao opcao-filha">
          <input v-model="form.hollow.kite" type="checkbox" class="caixa"
                 :disabled="editandoFairy && form.hollow.fadaModo === 'hibrido'" />
          <span>{{ t("ck_hollow_kite") }}</span>
        </label>
        <label class="opcao opcao-filha">
          <input v-model="form.hollow.fraco" type="checkbox" class="caixa" />
          <span>{{ t("ck_hollow_weak") }}</span>
        </label>
        <label class="opcao opcao-filha">
          <input v-model="form.hollow.contaFraca" type="checkbox" class="caixa" />
          <span>{{ t("ck_hollow_conta_fraca") }}</span>
          <Ajuda :texto="t('ajuda_hollow_conta_fraca')" />
        </label>
        <label class="opcao">
          <input v-model="form.hollow.lw" type="checkbox" class="caixa" />
          <span>{{ t("ck_hollow_lw") }}</span>
        </label>
      </div>
    </section>

    <!-- O QUE ACONTECE EM VOLTA DAS RUNS (30/11/2026): separado da rotina para
         a pessoa achar de cara o que roda e o que vem antes/depois. -->
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_hollow_antes_depois") }}</h4>
      <div class="pilha-opcoes">
        <label class="opcao">
          <input v-model="form.hollow.trocaSb" type="checkbox" class="caixa" />
          <span>{{ t("ck_hollow_exchange") }}</span>
        </label>
        <label class="opcao">
          <input v-model="form.hollow.pegarQuests" type="checkbox" class="caixa" />
          <span>{{ t("ck_hollow_pegar_quests") }}</span>
          <Ajuda :texto="t('ajuda_hollow_pegar_quests')" />
        </label>
        <label class="opcao">
          <input v-model="form.hollow.superSkill" type="checkbox" class="caixa" />
          <span>{{ t("ck_hollow_super") }}</span>
        </label>
        <label class="opcao">
          <input v-model="form.hollow.startBc" type="checkbox" class="caixa" />
          <span>{{ t("ck_hollow_start_bc") }}</span>
        </label>
      </div>
    </section>
    </div>

    <div class="coluna-editor">
    <section class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_hollow_ataques") }} <Ajuda :texto="t('ajuda_hollow_ataques')" /></h4>
      <div class="grade-teclas-editor ataques-hollow">
        <label v-for="(_, i) in form.hollow.ataques" :key="i" class="campo-editor">
          <span class="rotulo-campo">{{ t(ROTULOS_DE_ATAQUE[i]) }}</span>
          <CampoTecla :valor="form.hollow.ataques[i]" :titulo="t('dica_sem_tecla')"
                      @tecla="(v) => (form.hollow.ataques[i] = v)" />
        </label>
      </div>
      <!-- Só faz sentido com a tecla de AoE cadastrada na aba Teclas. -->
      <div v-if="form.teclas.aoe" class="linha-aoe">
      <label class="opcao">
        <input v-model="form.hollow.usarAoe" type="checkbox" class="caixa" />
        <span>{{ t("ck_hollow_aoe") }}</span>
        <Ajuda :texto="t('ajuda_hollow_aoe')" />
      </label>
      <!-- AOE ATÉ A MANA (29/11/2026): o mesmo controle da aba BC, próprio da Hollow. -->
      <Deslizante v-if="form.hollow.usarAoe" v-model="form.hollow.aoeMana"
                  :rotulo="t('campo_aoe_mana')" :min="1" :max="100" tom="mana" />
      </div>
    </section>

    <!-- AS POÇÕES NUM CARD SÓ (30/11/2026): fora da luta, na luta e a vida
         mínima para enfrentar o chefe. Cada linha leva a SUA tecla de mana ao
         lado das barras, em vez de as duas teclas soltas no fim. -->
    <section class="grupo-editor">
      <h4 class="titulo-grupo tom-vida">{{ t("grupo_hollow_pocoes") }}</h4>
      <div class="linha-pocao">
        <h5 class="titulo-pocao">{{ t("sub_fora_da_luta") }}</h5>
        <Deslizante v-model="form.hollow.hp" rotulo="HP" :min="1" :max="99" tom="vida" />
        <Deslizante v-model="form.hollow.mp" rotulo="MP" :min="1" :max="99" tom="mana" />
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_hollow_tecla_mana") }}</span>
          <CampoTecla :valor="form.hollow.teclaMana" :titulo="t('dica_sem_tecla')"
                      @tecla="(v) => (form.hollow.teclaMana = v)" />
        </label>
      </div>
      <div class="linha-pocao">
        <h5 class="titulo-pocao">{{ t("sub_na_luta") }}</h5>
        <Deslizante v-model="form.hollow.hpBatalha" rotulo="HP" :min="1" :max="99" tom="vida" />
        <Deslizante v-model="form.hollow.mpBatalha" rotulo="MP" :min="1" :max="99" tom="mana" />
        <label class="campo-editor">
          <span class="rotulo-campo">{{ t("campo_hollow_tecla_mana_batalha") }}</span>
          <CampoTecla :valor="form.hollow.teclaManaBatalha" :titulo="t('dica_sem_tecla')"
                      @tecla="(v) => (form.hollow.teclaManaBatalha = v)" />
        </label>
      </div>
      <div class="linha-pocao">
        <h5 class="titulo-pocao">{{ t("grupo_hollow_hp_seguro") }}</h5>
        <Deslizante v-model="form.hollow.hpSeguro" rotulo="HP" :min="1" :max="100" tom="vida"
                    class="celula-dupla" />
      </div>
    </section>

    <section v-if="editandoFairy" class="grupo-editor">
      <h4 class="titulo-grupo">{{ t("grupo_hollow_fada") }} <Ajuda :texto="t('ajuda_hollow_fada')" /></h4>
      <div class="linha-opcoes">
        <label class="opcao">
          <input v-model="form.hollow.fadaModo" type="radio" name="fada-hollow" class="caixa" value="dano" />
          <span>{{ t("opt_hollow_fada_dano") }}</span>
        </label>
        <label class="opcao">
          <input v-model="form.hollow.fadaModo" type="radio" name="fada-hollow" class="caixa" value="cura" />
          <span>{{ t("opt_hollow_fada_cura") }}</span>
        </label>
        <label class="opcao">
          <input v-model="form.hollow.fadaModo" type="radio" name="fada-hollow" class="caixa" value="hibrido" />
          <span>{{ t("opt_hollow_fada_hibrido") }}</span>
          <Ajuda :texto="t('ajuda_hollow_fada_hibrido')" />
        </label>
        <!-- HÍBRIDO (12/12/2026): ataca o chefe e cura quem cair abaixo desta barra.
             Na mesma linha dos rádios: embaixo deles a aba passava a rolar. -->
        <Deslizante v-if="form.hollow.fadaModo === 'hibrido'" v-model="form.hollow.fadaCurarAbaixo"
                    :rotulo="t('campo_hollow_fada_curar_abaixo')" :min="1" :max="99" tom="vida"
                    class="flex-1 min-w-0" />
      </div>
    </section>
    </div>
  </div>
</template>

<script setup>
import { inject, ref, watch } from "vue";
import { PhArrowCounterClockwise, PhUsersThree } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import CampoTecla from "./CampoTecla.vue";
import Deslizante from "./Deslizante.vue";
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { usePywebview } from "../../../composables/usePywebview";
import { useToast } from "../../../composables/useToast";
import { CHAVE_DE_NAVEGAR, CHAVE_DO_FORMULARIO } from "../../../editor/formulario";

const VEZES = [1, 2, 3];
// Casa 1 e 2: o Assassin usa a forte no buff da passiva (bot/rotacao_do_assassin.py).
const ROTULOS_DE_ATAQUE = ["tecla_atk_fraco", "tecla_atk_forte", "tecla_atk3", "tecla_atk4"];

const form = inject(CHAVE_DO_FORMULARIO);
const navegar = inject(CHAVE_DE_NAVEGAR);
const { contaUidEditando, editandoFairy } = useBot();
const { chamar } = usePywebview();
const { t } = useI18n();
const { toast } = useToast();

const zerando = ref(false);

// A Fada híbrida ataca de longe: escolher a híbrida liga o kite junto (13/12/2026).
watch(() => form.value?.hollow.fadaModo, (modo) => {
  if (modo === "hibrido") form.value.hollow.kite = true;
});

// Vale na hora, sem o Salvar, como o botão do FaustoBot: o progresso não é do
// formulário, e a rotina pode estar rodando.
async function zerarOEstado() {
  zerando.value = true;
  try {
    const r = await chamar("resetar_estado_do_hollow", contaUidEditando.value);
    if (r && r.ok) toast(t("msg_hollow_resetado"), "ok");
    else toast((r && r.erro) || t("erro_hollow_reset"), "err");
  } finally {
    zerando.value = false;
  }
}
</script>

<style scoped>
/* Os quatro ataques numa linha só. */
.ataques-hollow {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.linha-hollow {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px 10px;
  margin-left: -6px;
}

.opcao-filha {
  margin-left: 14px;
}

input[type="radio"].caixa {
  border-radius: 50%;
}
</style>
