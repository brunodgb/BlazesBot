<template>
  <!-- A ABA TECLAS CABE INTEIRA, sem rolagem: procurar uma tecla rolando a
       lista é pior que ler campos próximos. Rótulo EM CIMA, como em todas as
       outras abas -- o olho aprende UM formato de campo (pedido do usuário). -->
  <div class="aba-conteudo-editor aba-teclas-editor">
    <!-- NO CABEÇALHO DO EDITOR (29/09/2026): numa linha própria, o "Copiar
         atalhos" e o aviso do ESC faziam a aba rolar na janela real. O alvo
         #acoes-da-aba mora no PainelEditarConta; `defer` porque ele monta no
         mesmo passo que esta aba. -->
    <Teleport defer to="#acoes-da-aba">
      <!-- V2: COPIAR OS ATALHOS DE OUTRA CONTA (o "Copy Shortcuts" do Raaski).
           Quem tem várias contas da mesma classe configura a mesma barra várias
           vezes. Lê pelo MESMO `obter_conta` do editor e só preenche o
           formulário: nada é gravado até o Salvar. -->
      <label v-if="outrasContas.length" class="copiar-atalhos" :title="t('dica_copiar_atalhos')">
        <PhCopy :size="14" aria-hidden="true" />
        <select class="entrada" :value="''" :disabled="copiando"
                @change="copiarDe($event.target.value); $event.target.value = ''">
          <option value="" disabled>{{ t("btn_copiar_atalhos_de") }}</option>
          <option v-for="c in outrasContas" :key="c.uid" :value="c.uid">{{ c.nick || c.login }}</option>
        </select>
      </label>
    </Teleport>

    <section v-for="grupo in GRUPOS_DE_TECLAS" :key="grupo.titulo" class="grupo-editor">
      <h4 class="titulo-grupo" :class="grupo.tom ? 'tom-' + grupo.tom : ''">
        {{ t(grupo.titulo) }}<Ajuda v-if="grupo.ajuda" :texto="t(grupo.ajuda)" />
      </h4>
      <div class="grade-teclas-editor">
        <label v-for="k in grupo.teclas" :key="k.id" class="campo-editor"
               :class="k.tom ? 'tom-' + k.tom : ''">
          <!-- O rótulo trunca em UMA linha ("Poção HP (luta)" quebrava em duas e
               desalinhava a grade); o nome inteiro fica no `title`. -->
          <span class="rotulo-campo" :title="nomeDe(k)">
            <img v-if="k.icone" :src="k.icone" alt="" class="icone-skill" />
            <span class="truncate">{{ nomeDe(k) }}</span>
            <Ajuda v-if="k.ajuda" :texto="t(k.ajuda)" />
          </span>
          <CampoTecla
            :valor="form.teclas[k.id]"
            :titulo="t(k.dica || 'dica_sem_tecla')"
            :conflito="conflito === k.id"
            @tecla="(v) => aoCapturar(k, v)"
          />
        </label>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, inject, onBeforeUnmount, ref } from "vue";
import { PhCopy } from "@phosphor-icons/vue";
import Ajuda from "../../common/Ajuda.vue";
import CampoTecla from "./CampoTecla.vue";
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { usePywebview } from "../../../composables/usePywebview";
import { useToast } from "../../../composables/useToast";
import { CHAVE_DO_FORMULARIO, GRUPOS_DE_TECLAS, formularioDe, teclaEmUso } from "../../../editor/formulario";

const form = inject(CHAVE_DO_FORMULARIO);
const { contas, contaUidEditando, constantes } = useBot();
const { chamar } = usePywebview();
const { t } = useI18n();
const { toast } = useToast();

// -- Copiar de outra conta -------------------------------------------------------

const outrasContas = computed(() => contas.value.filter((c) => c.uid !== contaUidEditando.value));
const copiando = ref(false);

async function copiarDe(uid) {
  const origem = contas.value.find((c) => c.uid === uid);
  if (!origem || copiando.value) return;
  copiando.value = true;
  try {
    const d = await chamar("obter_conta", uid);
    if (!d) {
      toast(t("erro_copiar_atalhos"), "err");
      return;
    }
    // A MESMA leitura que o editor faz ao abrir, e a barra inteira de uma vez:
    // copiar tecla a tecla por cima das atuais criaria repetidas no meio.
    form.value.teclas = { ...formularioDe(d, constantes.value).teclas };
    toast(t("msg_atalhos_copiados", { conta: origem.nick || origem.login }), "ok");
  } finally {
    copiando.value = false;
  }
}

// Quanto tempo o campo em conflito fica piscando (o do legado).
const DESTAQUE_DO_CONFLITO_MS = 3000;
const conflito = ref(null);
let apagarConflito = null;

const nomeDe = (k) => k.texto || t(k.rotulo);

// TECLA REPETIDA NÃO PASSA: o jogo não permite a mesma tecla em duas funções,
// então aceitar aqui descreveria algo que não existe -- o bot acha que trocou
// de barra e na verdade disparou uma skill, sem nunca perceber. O campo em uso
// pisca, vem para a vista, e o aviso diz onde a tecla já está.
function aoCapturar(k, valor) {
  const emUso = valor ? teclaEmUso(form.value.teclas, k.id, valor) : null;
  if (emUso) {
    conflito.value = emUso.id;
    clearTimeout(apagarConflito);
    apagarConflito = setTimeout(() => { conflito.value = null; }, DESTAQUE_DO_CONFLITO_MS);
    toast(t("msg_tecla_conflito", { tecla: valor, nome: nomeDe(emUso) }), "err");
    return;
  }
  form.value.teclas[k.id] = valor;
}

onBeforeUnmount(() => clearTimeout(apagarConflito));
</script>
