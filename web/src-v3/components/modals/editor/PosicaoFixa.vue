<template>
  <div class="posicao-fixa" :title="travado ? t('dica_posicao_fixa_travada') : t(dica)">
    <div class="cabecalho-posicao">
      <span class="rotulo-campo">{{ t("campo_posicao_fixa") }}
        <Ajuda v-if="travado" :texto="t('dica_posicao_fixa_travada')" /></span>
      <span class="valor-posicao numero" :class="{ vazio: !temFixa }">{{ texto }}</span>
    </div>
    <div class="linha-posicao">
      <input v-model="x" type="number" step="1" placeholder="X" aria-label="X"
             class="entrada entrada-num" :disabled="bloqueado" />
      <input v-model="y" type="number" step="1" placeholder="Y" aria-label="Y"
             class="entrada entrada-num" :disabled="bloqueado" />
      <button type="button" class="botao botao-sm botao-secundario" :disabled="bloqueado"
              @click="salvar">
        <PhFloppyDisk :size="14" />{{ t("btn_salvar") }}
      </button>
      <!-- Só o ícone: a coluna é estreita e o X/Y precisa caber "1161". -->
      <button v-if="temFixa" type="button" class="botao botao-sm botao-fantasma botao-icone-posicao"
              :disabled="bloqueado" :title="t('btn_apagar')" :aria-label="t('btn_apagar')"
              @click="apagar">
        <PhTrash :size="14" />
      </button>
    </div>
  </div>
</template>

<script setup>
// A COORDENADA FIXA DA TRAVA DE POSIÇÃO (16/10/2026). Os campos mostram o que
// está SALVO; o Salvar com eles intocados lê a posição do jogo, e com X/Y
// digitados grava o digitado. Grava NA HORA, fora do "Salvar alterações" do
// editor -- a regra inteira é do backend (`web_posicao_fixa.py`).
import { computed, ref, watch } from "vue";
import { PhFloppyDisk, PhTrash } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import { useI18n } from "../../../composables/useI18n";
import { usePywebview } from "../../../composables/usePywebview";
import { useToast } from "../../../composables/useToast";
import { useConfirmar } from "../../../composables/useConfirmar";

// `funcao` = o bloco que guarda a coordenada: "app" ou "fada_livre" (06/12/2026).
const props = defineProps({
  uid: { type: String, default: "" },
  funcao: { type: String, default: "app" },
  dica: { type: String, default: "dica_posicao_fixa" },
});

const { t } = useI18n();
const { chamar } = usePywebview();
const { toast } = useToast();
const { avisar } = useConfirmar();

const salvo = ref({ x: null, y: null, lugar: "" });
const travado = ref(false);
const ocupado = ref(false);
const x = ref("");
const y = ref("");

const temFixa = computed(() => salvo.value.x !== null && salvo.value.y !== null);
// Só o nome do lugar: X e Y já aparecem nos campos logo abaixo. Sem nome, as coordenadas.
const texto = computed(() => (temFixa.value
  ? (salvo.value.lugar || `[${salvo.value.x}, ${salvo.value.y}]`)
  : t("rotulo_sem_posicao_fixa")));
const digitado = computed(() => String(x.value ?? "") !== String(salvo.value.x ?? "")
  || String(y.value ?? "") !== String(salvo.value.y ?? ""));
const bloqueado = computed(() => travado.value || ocupado.value || !props.uid);

function aplicar(r) {
  if (!r || !r.ok) {
    if (r && r.erro) avisar(r.erro);
    return false;
  }
  salvo.value = { x: r.x ?? null, y: r.y ?? null, lugar: r.lugar || "" };
  travado.value = !!r.travado;
  x.value = r.x ?? "";
  y.value = r.y ?? "";
  return true;
}

async function acao(nome, nx = null, ny = null) {
  ocupado.value = true;
  try {
    return aplicar(await chamar("posicao_fixa", props.uid, nome, nx, ny, props.funcao));
  } finally {
    ocupado.value = false;
  }
}

async function salvar() {
  const args = digitado.value ? [x.value, y.value] : [null, null];
  if (await acao("salvar", ...args)) toast(t("msg_posicao_fixa_salva"), "ok");
}

async function apagar() {
  if (await acao("apagar")) toast(t("msg_posicao_fixa_apagada"), "ok");
}

watch(() => props.uid, (uid) => { if (uid) acao("ler"); }, { immediate: true });
</script>

<style scoped>
.posicao-fixa { display: flex; flex-direction: column; gap: 6px; }
.cabecalho-posicao { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
.valor-posicao { font-variant-numeric: tabular-nums; }
.valor-posicao.vazio { opacity: 0.6; font-style: italic; }
.linha-posicao { display: grid; grid-template-columns: 1fr 1fr auto auto; gap: 6px; align-items: center; }
.linha-posicao .entrada { min-width: 0; padding-inline: 8px; }
.botao-icone-posicao { padding-inline: 8px; }
</style>
