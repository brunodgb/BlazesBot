<template>
  <section class="tela">
    <header class="cabecalho-tela">
      <h2 class="titulo-tela">{{ t("nav_cliente_e_diagnostico") }}</h2>
      <div class="acoes-tela">
        <!-- O Salvar ACENDE quando há o que salvar: o mesmo sinal do editor de
             conta (o ponto dentro e o brilho), sem texto novo em idioma nenhum. -->
        <button type="button" class="botao botao-primario botao-salvar"
                :class="{ 'botao-destaque': sujo }" :disabled="salvando" @click="salvar">
          <Transition name="surgir"><span v-if="sujo" class="ponto-sujo" aria-hidden="true"></span></Transition>
          <PhFloppyDisk :size="15" weight="bold" />{{ t("btn_salvar") }}
        </button>
      </div>
    </header>

    <!-- SEM ROLAR (usuário, 22/12/2026): as opções e a situação lado a lado, as
         ferramentas embaixo na largura toda. -->
    <div class="rolagem-tela scroll-thin grade-cliente">
      <div class="painel painel-cliente">
        <label class="campo-editor campo-largo">
          <span class="rotulo-campo">{{ t("campo_pasta_do_jogo") }}</span>
          <!-- O campo e o Procurar são UMA peça: o botão encosta no campo em vez
               de flutuar ao lado. -->
          <span class="grupo-entrada">
            <input v-model="form.pastaDoJogo" type="text" spellcheck="false" class="entrada" />
            <button type="button" class="botao botao-secundario" @click="procurarPasta">
              <PhFolderOpen :size="15" />{{ t("btn_procurar") }}
            </button>
          </span>
        </label>

        <!-- Sem "Resolução do jogo" nem "Delay de lançamento" (06/10/2026,
             pedido do usuário): o bot lê a resolução do jogo a cada janela
             (`core/resolucao.py`) e, depois de abrir o cliente, ele pergunta
             ao título e à tela em vez de esperar um tempo fixo (13/10/2026). -->
        <!-- V3: "Minimizar clientes" e "Reaproveitar clientes parados" saíram
             da tela a pedido do usuário. O VALOR gravado continua indo e
             voltando no Salvar (`dados()`), então esconder não os desliga. -->
        <!-- 60 fps (14/10/2026): ao SALVAR ligado, aplica nos clientes abertos;
             depois, a cada login/relogin. Sem botão "aplicar agora": salvar já é
             isso, e o patch não se desfaz com o cliente aberto. -->
        <label class="opcao">
          <input v-model="form.fps60" type="checkbox" class="caixa" />
          <span>{{ t("ck_fps_60") }}</span>
          <Ajuda :texto="t('dica_fps_60')" />
        </label>
        <label class="opcao">
          <input v-model="form.fps60Fundo" type="checkbox" class="caixa" />
          <span>{{ t("ck_fps_60_fundo") }}</span>
          <Ajuda :texto="t('dica_fps_60_fundo')" />
        </label>
        <!-- O HORÁRIO DE 30 FPS (15/11/2026): na faixa, todas as janelas a 30 fps;
             fora, o de sempre. As horas são do usuário; o padrão é 22:00-08:00. -->
        <div class="linha-horario-fps">
          <label class="opcao">
            <input v-model="form.fps30" type="checkbox" class="caixa" />
            <span>{{ t("ck_fps_30_horario") }}</span>
            <Ajuda :texto="t('dica_fps_30_horario')" />
          </label>
          <label class="campo-em-linha">
            <span>{{ t("campo_fps_30_inicio") }}</span>
            <input v-model="form.fps30Inicio" type="time" step="60" required
                   class="entrada entrada-curta" :disabled="!form.fps30" />
          </label>
          <label class="campo-em-linha">
            <span>{{ t("campo_fps_30_fim") }}</span>
            <input v-model="form.fps30Fim" type="time" step="60" required
                   class="entrada entrada-curta" :disabled="!form.fps30" />
          </label>
        </div>
        <!-- Pet bug (14/10/2026): um fix por caixa, como no RaaskiBot. Salvar
             aplica os ligados nos clientes abertos; desligar não desfaz. -->
        <label v-for="n in [1, 2, 3]" :key="n" class="opcao">
          <input v-model="form[`petFix${n}`]" type="checkbox" class="caixa" />
          <span>{{ t(`ck_pet_fix_${n}`) }}</span>
          <Ajuda :texto="t(`dica_pet_fix_${n}`)" />
        </label>
      </div>

      <TabDiagnostico />
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";
import { PhFloppyDisk, PhFolderOpen } from "@phosphor-icons/vue";
import TabDiagnostico from "./TabDiagnostico.vue";
import Ajuda from "../common/Ajuda.vue";
import { useBot } from "../../composables/useBot";
import { useI18n } from "../../composables/useI18n";
import { usePywebview } from "../../composables/usePywebview";
import { useToast } from "../../composables/useToast";
import { useConfirmar } from "../../composables/useConfirmar";
import { lido } from "../../editor/formulario";

const { config, perguntarAntesDeSair } = useBot();
const { t } = useI18n();
const { chamar } = usePywebview();
const { toast } = useToast();
const { deuCerto, confirmarDescarte } = useConfirmar();

const form = reactive({ pastaDoJogo: "", minimizar: false, reaproveitar: false, fps60: false,
  fps60Fundo: false, fps30: false, fps30Inicio: "22:00", fps30Fim: "08:00",
  petFix1: true, petFix2: true, petFix3: false });
const salvando = ref(false);

// O QUE VAI PARA `salvar_config_geral`, com as leituras do legado
// (`#btn-salvar-config`).
function dados() {
  return {
    pasta_do_jogo: lido(form.pastaDoJogo).trim(),
    minimize_clients: !!form.minimizar,
    reuse_login_screen_clients: !!form.reaproveitar,
    fps_60: !!form.fps60,
    fps_60_fundo: !!form.fps60Fundo,
    fps_30_horario: !!form.fps30,
    fps_30_inicio: form.fps30Inicio,
    fps_30_fim: form.fps30Fim,
    pet_fix_1: !!form.petFix1,
    pet_fix_2: !!form.petFix2,
    pet_fix_3: !!form.petFix3,
  };
}

// O retrato do que está no disco, para o Salvar acender só quando salvar mudaria algo.
const fotografia = ref("");
const sujo = computed(() => JSON.stringify(dados()) !== fotografia.value);

// Trocar de aba desmonta esta tela: sem a pergunta, o que não foi salvo sumia calado.
perguntarAntesDeSair(() => !sujo.value || confirmarDescarte());
onBeforeUnmount(() => perguntarAntesDeSair(null));

watch(config, (cfg) => {
  if (!cfg) return;
  form.pastaDoJogo = cfg.pasta_do_jogo || "";
  form.minimizar = !!cfg.minimize_clients;
  form.reaproveitar = !!cfg.reuse_login_screen_clients;
  form.fps60 = !!cfg.fps_60;
  form.fps60Fundo = !!cfg.fps_60_fundo;
  form.fps30 = !!cfg.fps_30_horario;
  form.fps30Inicio = cfg.fps_30_inicio || "22:00";
  form.fps30Fim = cfg.fps_30_fim || "08:00";
  form.petFix1 = cfg.pet_fix_1 !== false;
  form.petFix2 = cfg.pet_fix_2 !== false;
  form.petFix3 = !!cfg.pet_fix_3;
  fotografia.value = JSON.stringify(dados());
}, { immediate: true });

async function procurarPasta() {
  const p = await chamar("procurar_pasta_do_jogo");
  if (p) form.pastaDoJogo = p;
}

async function salvar() {
  if (salvando.value) return;
  salvando.value = true;
  try {
    const d = dados();
    const r = await chamar("salvar_config_geral", d);
    if (!deuCerto(r, t("erro_salvar"))) return;
    // O CONFIG EM MEMÓRIA ACOMPANHA O DISCO. A aba é desmontada ao trocar de
    // aba e remontada do `config` -- sem isto, sair e voltar mostrava de novo o
    // que havia ANTES de salvar, como se o salvar não tivesse pegado.
    config.value = { ...config.value, ...d };
    toast(t("msg_config_cliente_salva"), "ok");
  } finally {
    salvando.value = false;
  }
}
</script>

<style>
@layer components {
  .grade-cliente {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    align-content: start;
    gap: 14px;
  }

  .painel-cliente {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 10px;
    padding: 16px 18px 14px;
  }

  .grupo-entrada {
    display: flex;
  }

  .linha-horario-fps {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 20px;
  }

  .grupo-entrada .entrada {
    border-top-right-radius: 0;
    border-bottom-right-radius: 0;
  }

  .grupo-entrada .botao {
    height: 30px;
    margin-left: -1px;
    border-top-left-radius: 0;
    border-bottom-left-radius: 0;
    border-top-right-radius: var(--raio-md);
    border-bottom-right-radius: var(--raio-md);
  }

}
</style>
