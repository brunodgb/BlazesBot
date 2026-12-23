<template>
  <!-- O EDITOR É UMA CAIXA NO MEIO DA JANELA (centralizado em 29/09/2026, a
       pedido do usuário -- antes entrava pela direita, preso à borda). A barra
       de título continua de fora do véu (minimizar e fechar a janela seguem
       à mão).

       Fecha SÓ por Cancelar e pelo X, como no legado: nada de Esc (o Esc é a
       tecla que LIMPA um campo de tecla, e fecharia o painel no meio da
       captura) e nada de clique no fundo (perderia o que foi digitado). -->
  <Transition name="veu">
    <div v-if="modalEditorVisivel" class="veu-editor" aria-hidden="true"></div>
  </Transition>
  <Transition name="folha" @after-enter="medirIndicador">
    <aside
      v-if="modalEditorVisivel"
      ref="folha"
      class="folha-editor"
      role="dialog"
      aria-modal="true"
      aria-labelledby="titulo-editor"
      tabindex="-1"
      @keydown="(e) => prenderFoco(e, folha)"
    >
      <header class="folha-cabecalho">
        <!-- RETRATO, NICK E CLASSE (`core/identidade.py`), no lugar do antigo
             "EDITAR CONTA" (usuário, 24/11/2026). O login está no campo da aba. -->
        <div class="folha-identidade">
          <img v-if="contaEditada.retrato" class="folha-retrato" :src="contaEditada.retrato" alt="" />
          <div class="min-w-0">
            <h3 id="titulo-editor" class="folha-titulo truncate">{{ rotulo }}</h3>
            <p v-if="subtitulo" class="folha-sobre truncate">{{ subtitulo }}</p>
          </div>
        </div>
        <!-- O QUE ESTA ABA RESOLVE, numa frase, no espaço que o cabeçalho já
             tinha: numa linha própria ela empurraria a aba Teclas para fora da
             tela. -->
        <p :key="abaAtiva" class="folha-desc-aba">{{ t(abaAtual.desc) }}</p>
        <!-- Onde uma aba põe a sua ação (a Teclas, o "Copiar atalhos de..."). -->
        <div id="acoes-da-aba" class="folha-acoes-aba"></div>
        <button type="button" class="botao botao-icone botao-fantasma"
                :title="t('btn_fechar_title')" :aria-label="t('btn_fechar_title')"
                @click="fecharPerguntando">
          <PhX :size="17" />
        </button>
      </header>

      <!-- AS ABAS DA V1, por ecossistema. A da função LIGADA na conta leva a
           marca "em uso": é ela que vale. Setas, Home e End trocam de aba, como
           pede o padrão de tablist. -->
      <div class="abas-editor" role="tablist" @keydown="aoTeclarNasAbas">
        <button
          v-for="aba in abas"
          :key="aba.id"
          :ref="(el) => { if (el) botoesAba[aba.id] = el; }"
          type="button"
          role="tab"
          class="aba-editor"
          :class="{ ativa: abaAtiva === aba.id }"
          :aria-selected="abaAtiva === aba.id"
          :tabindex="abaAtiva === aba.id ? 0 : -1"
          @click="abaAtiva = aba.id"
        >
          <component :is="aba.icone" :size="15" :weight="abaAtiva === aba.id ? 'fill' : 'regular'" />
          {{ t(aba.i18n) }}
          <span v-if="aba.funcao && aba.funcao === funcaoDaConta" class="marca-em-uso"
                :title="t('dica_funcao_em_uso')">{{ t("rotulo_em_uso") }}</span>
        </button>
        <span class="indicador-aba" aria-hidden="true"
              :style="{ transform: `translateX(${indicador.x}px) scaleX(${indicador.w})` }"></span>
      </div>

      <div ref="corpo" class="folha-corpo scroll-thin" role="tabpanel">
        <template v-if="form">
          <AbaPersonagem v-if="abaAtiva === 'personagem'" />
          <AbaTeclas v-else-if="abaAtiva === 'atalhos'" />
          <AbaTime v-else-if="abaAtiva === 'time'" />
          <AbaApp v-else-if="abaAtiva === 'app'" />
          <AbaBC v-else-if="abaAtiva === 'bc'" />
          <AbaHH v-else-if="abaAtiva === 'hh'" />
          <AbaPCP v-else-if="abaAtiva === 'pcp'" />
          <AbaFada v-else-if="abaAtiva === 'fada'" />
          <AbaDamage v-else-if="abaAtiva === 'damage'" />
          <AbaHollow v-else-if="abaAtiva === 'hollow'" />
          <AbaCwc v-else />
        </template>
        <!-- Até a conta chegar, o desenho dos blocos -- o painel não abre vazio. -->
        <div v-else class="folha-carregando" aria-hidden="true">
          <span class="esqueleto" style="height: 132px"></span>
          <span class="esqueleto" style="height: 92px"></span>
          <span class="esqueleto" style="height: 108px"></span>
        </div>
      </div>

      <footer class="folha-rodape">
        <button type="button" class="botao botao-secundario" @click="fecharPerguntando">
          {{ t("btn_cancelar") }}
        </button>
        <!-- ALTERAÇÃO PENDENTE = o ponto dentro do Salvar e o brilho nele. Sem
             texto de propósito: nenhum idioma precisa de chave nova para dizer
             "tem coisa para salvar", e o ponto é o sinal que o olho já conhece. -->
        <button type="button" class="botao botao-primario botao-salvar"
                :class="{ 'botao-destaque': sujo }" :disabled="!form || salvando" @click="salvar">
          <Transition name="surgir"><span v-if="sujo" class="ponto-sujo" aria-hidden="true"></span></Transition>
          <PhFloppyDisk :size="15" weight="bold" />{{ t("btn_salvar_alteracoes") }}
        </button>
      </footer>
    </aside>
  </Transition>
</template>

<script setup>
import { computed, nextTick, provide, reactive, ref, watch } from "vue";
import { PhCrosshair, PhFloppyDisk, PhFirstAid, PhGhost, PhKeyboard, PhRepeat, PhCloud, PhSnowflake, PhSword, PhTent, PhUser, PhUsersThree, PhX } from "@phosphor-icons/vue";
import AbaPersonagem from "./AbaPersonagem.vue";
import AbaTeclas from "./AbaTeclas.vue";
import AbaTime from "./AbaTime.vue";
import AbaApp from "./AbaApp.vue";
import AbaBC from "./AbaBC.vue";
import AbaHH from "./AbaHH.vue";
import AbaPCP from "./AbaPCP.vue";
import AbaHollow from "./AbaHollow.vue";
import AbaCwc from "./AbaCwc.vue";
import AbaDamage from "./AbaDamage.vue";
import AbaFada from "./AbaFada.vue";
import { useBot } from "../../../composables/useBot";
import { useI18n } from "../../../composables/useI18n";
import { usePywebview } from "../../../composables/usePywebview";
import { useToast } from "../../../composables/useToast";
import { useConfirmar } from "../../../composables/useConfirmar";
import { useLixo } from "../../../composables/useLixo";
import {
  CHAVE_DE_NAVEGAR,
  CHAVE_DO_FORMULARIO,
  CHAVE_DOS_ITENS,
  dadosDoFormulario,
  formularioDe,
} from "../../../editor/formulario";
import { lembrarFoco, prenderFoco } from "../../../foco";

const { modalEditorVisivel, abaDoEditor, contaUidEditando, editandoFairy, contas, constantes, fecharEditor } = useBot();
const { t, idiomaAtual } = useI18n();
const { chamar } = usePywebview();
const { toast } = useToast();
const { deuCerto, confirmarDescarte } = useConfirmar();
const { abrirLixo } = useLixo();

// V3: AS ABAS DA V1, separadas por ECOSSISTEMA (pedido do usuário: "HH só na
// aba de HH, BC na de BC e APP na de APP"), com as globais -- Personagem e
// Teclas -- à parte. Da v2 ficam a marca "em uso" na aba da função ligada e a
// frase do que cada aba resolve no cabeçalho.
const ABAS = [
  { id: "personagem", i18n: "aba_personagem", desc: "desc_aba_personagem_v3", icone: PhUser },
  { id: "atalhos", i18n: "aba_teclas", desc: "secao_atalhos_desc", icone: PhKeyboard },
  { id: "time", i18n: "aba_time", desc: "desc_aba_time", icone: PhUsersThree },
  { id: "app", i18n: "aba_app", desc: "secao_macro_desc", icone: PhRepeat, funcao: "app" },
  { id: "bc", i18n: "aba_bc", desc: "desc_aba_bc_v3", icone: PhSword, funcao: "bc" },
  { id: "hh", i18n: "aba_hh", desc: "desc_aba_hh_v3", icone: PhTent, funcao: "hh" },
  { id: "pcp", i18n: "aba_pcp", desc: "desc_aba_pcp", icone: PhCloud, funcao: "pcp" },
  { id: "hollow", i18n: "aba_hollow", desc: "desc_aba_hollow", icone: PhGhost, funcao: "hollow" },
  { id: "cwc", i18n: "aba_cwc", desc: "desc_aba_cwc", icone: PhSnowflake, funcao: "cwc" },
  // SÓ PARA A FAIRY lida da memória (`e_fairy`, `core/identidade.py`): a Fada livre.
  { id: "fada", i18n: "aba_fada", desc: "desc_aba_fada", icone: PhFirstAid, funcao: "fada_livre", soFairy: true },
  // PARA TODAS, a Fairy também: ela pode jogar como dano (usuário, 19/12/2026).
  { id: "damage", i18n: "aba_damage", desc: "desc_aba_damage", icone: PhCrosshair, funcao: "damage" },
];

const folha = ref(null);
const corpo = ref(null);
const form = ref(null);
const abaAtiva = ref("personagem");
// A aba da Fada só aparece na conta cuja classe lida da memória é Fairy.
const abas = computed(() => ABAS.filter((a) => !a.soFairy || editandoFairy.value));
// O EDITOR ABRE NA FUNÇÃO EM USO (usuário, 22/12/2026): é o que mais se ajusta.
// Conta sem função, ou ainda sem login e senha, abre em Personagem -- é lá que falta
// preencher. O aviso da tela de Contas pede Personagem de propósito (senha errada).
function abaInicial() {
  if (abaDoEditor.value) return abaDoEditor.value;
  const c = contaEditada.value;
  if (!c.login || !c.tem_senha) return "personagem";
  return abas.value.find((a) => a.funcao && a.funcao === funcaoDaConta.value)?.id || "personagem";
}
const abaAtual = computed(() => abas.value.find((a) => a.id === abaAtiva.value) || abas.value[0]);

// A FUNÇÃO LIGADA NESTA CONTA, a que a lista de contas mostra. É ela que decide
// qual das três últimas abas vale de verdade -- as outras ficam guardadas.
const funcaoDaConta = computed(() =>
  (contas.value.find((c) => c.uid === contaUidEditando.value) || {}).funcao || "");
const salvando = ref(false);
// O RETRATO do que chegou do disco. "Tem alteração?" é a diferença entre ele e
// o que vai ser gravado AGORA -- a mesma função que monta o `salvar_personagem`,
// então o ponto do Salvar acende exatamente quando salvar mudaria alguma coisa.
const fotografia = ref("");
const retrato = (f) => `${JSON.stringify(dadosDoFormulario(f))}|${f.senha}`;
const sujo = computed(() => !!form.value && retrato(form.value) !== fotografia.value);

provide(CHAVE_DO_FORMULARIO, form);
provide(CHAVE_DOS_ITENS, abrirItens);
// Uma seção pode mandar para outra: o "trocar" da tecla ao lado de uma regra
// leva aos Atalhos, onde a tecla é escolhida (e onde mora o filtro de repetida).
provide(CHAVE_DE_NAVEGAR, (id) => { abaAtiva.value = id; });

const contaEditada = computed(() => contas.value.find((c) => c.uid === contaUidEditando.value) || {});
// O NICK ao lado do retrato e a classe embaixo (usuário, 24/11/2026).
const rotulo = computed(() => contaEditada.value.nick || contaEditada.value.login || t("rotulo_conta_nova"));
const subtitulo = computed(() => contaEditada.value.classe || "");

// O foco entra no painel ao abrir e VOLTA ao Editar da linha ao fechar (ver
// `web/src-v3/foco.js`). O campo de tecla nem chega à trava do Tab -- ele captura
// o Tab como tecla e corta a propagação.
let devolverFoco = null;

watch(modalEditorVisivel, async (aberto) => {
  if (!aberto) {
    devolverFoco?.();
    devolverFoco = null;
    return;
  }
  const uid = contaUidEditando.value;
  devolverFoco = lembrarFoco();
  form.value = null;
  abaAtiva.value = abaInicial();
  nextTick(() => folha.value?.focus());
  const d = await chamar("obter_conta", uid);
  // A resposta que chega DEPOIS de fechar (ou de abrir outra conta) não vale.
  if (!d || !modalEditorVisivel.value || contaUidEditando.value !== uid) return;
  form.value = formularioDe(d, constantes.value);
  fotografia.value = retrato(form.value);
});

// O X e o Cancelar perdiam o digitado sem perguntar. Sem alteração, fecham direto.
async function fecharPerguntando() {
  if (salvando.value) return;
  if (sujo.value && !(await confirmarDescarte())) return;
  fecharEditor();
}

async function salvar() {
  if (!form.value || salvando.value) return;
  salvando.value = true;
  try {
    const uid = contaUidEditando.value;
    const dados = dadosDoFormulario(form.value);
    const senhaNova = form.value.senha;
    // A SENHA RECUSADA PARA AQUI (a cifra recusa sem DPAPI): seguir salvaria o
    // resto e diria "conta salva" com a senha antiga valendo.
    const rs = senhaNova ? await chamar("definir_senha", uid, senhaNova) : { ok: true };
    if (!deuCerto(rs, t("erro_salvar"))) return;
    const r = await chamar("salvar_personagem", uid, dados);
    // RECUSADO: desmarcar "aceitar convites de time" numa conta que é o reset de
    // outra é o mesmo estrago que deletar, por outra porta. O painel fica
    // ABERTO, com o que o usuário digitou, para ele desfazer sem perder nada.
    if (!deuCerto(r, t("erro_salvar"))) return;
    toast(t("msg_conta_salva"));
    // NAS ABAS DAMAGE E FADA O PAINEL FICA ABERTO (usuário, 06/12/2026): ajusta-se
    // no meio da luta e salva de novo; fechar é no X. O retrato novo apaga o ponto do Salvar.
    if (abaAtiva.value === "damage" || abaAtiva.value === "fada") {
      form.value.senha = "";   // gravada: não fica em claro nem é regravada no próximo Salvar
      fotografia.value = retrato(form.value);
      return;
    }
    fecharEditor();
  } finally {
    salvando.value = false;
  }
}

async function abrirItens(lista) {
  if (!contaUidEditando.value) return;
  const salvos = await abrirLixo(contaUidEditando.value, lista);
  if (salvos && form.value) {
    const chave = { hh: "lixoHh", pcp: "lixoPcp" }[lista] || "lixoApp";
    form.value[chave] = salvos.length;
  }
}

// -- O indicador das abas -----------------------------------------------------
//
// Medido do botão de verdade (as abas têm larguras diferentes, e mudam com o
// idioma). Barra de 1px ESCALADA, e não `width` animada: `scaleX` o compositor
// anima sozinho; `width` refaria o layout a cada quadro. A troca de aba volta
// o corpo ao topo -- abrir uma aba rolada até o meio desorienta.

const botoesAba = reactive({});
const indicador = ref({ x: 0, w: 0 });

function medirIndicador() {
  const el = botoesAba[abaAtiva.value];
  if (el) indicador.value = { x: el.offsetLeft, w: el.offsetWidth };
}

watch([abaAtiva, idiomaAtual], () => nextTick(() => {
  medirIndicador();
  if (corpo.value) corpo.value.scrollTop = 0;
}));

function aoTeclarNasAbas(e) {
  const lista = abas.value;
  const i = lista.findIndex((a) => a.id === abaAtiva.value);
  const destino = { ArrowRight: (i + 1) % lista.length, ArrowLeft: (i - 1 + lista.length) % lista.length,
    Home: 0, End: lista.length - 1 }[e.key];
  if (destino === undefined) return;
  e.preventDefault();
  abaAtiva.value = lista[destino].id;
  nextTick(() => botoesAba[lista[destino].id]?.focus());
}
</script>

<style>
@layer components {
  .veu-editor {
    position: fixed;
    inset: 40px 0 0;
    z-index: 90;
    background: var(--veu);
    backdrop-filter: blur(1.5px);
  }

  .folha-editor {
    position: fixed;
    top: 48px;
    right: 0;
    bottom: 8px;
    left: 0;
    z-index: 100;
    /* CENTRALIZADO (29/09/2026, pedido do usuário): left/right 0 com a
       largura fixa e margem automática põem a caixa no meio da janela. */
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    /* Quase a janela toda (22/12/2026, era 1020): só a macro do APP rola. */
    width: min(1160px, calc(100vw - 16px));
    overflow: hidden;
    border: 1px solid var(--color-line);
    border-radius: var(--raio-xl);
    background: var(--color-surface);
    box-shadow: var(--brilho-topo), var(--sombra-4);
    outline: none;
  }

  /* Cabeçalho, abas e rodapé FIXOS (`flex-shrink: 0`): Salvar e Cancelar têm
     de estar à mão em qualquer aba, e quem rola é só o corpo. */
  .folha-cabecalho {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 9px 14px 5px 22px;
  }

  .folha-identidade {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }

  .folha-retrato {
    flex: 0 0 56px;
    width: 56px;
    height: 56px;
    border: 1px solid var(--fio);
    border-radius: 50%;
    background: var(--realce);
  }

  .folha-sobre {
    margin-top: 1px;
    font-size: 11.5px;
    font-weight: 600;
    color: var(--color-dim);
  }

  .folha-titulo {
    font-family: var(--font-titulo);
    font-size: 19px;
    font-weight: 650;
    letter-spacing: -0.01em;
    color: var(--color-ink);
  }

  /* A frase do que a aba resolve: no meio do cabeçalho, apagada, e no máximo
     duas linhas -- é orientação, não conteúdo. */
  .folha-desc-aba {
    flex: 1;
    max-width: 460px;
    margin: 0 8px 0 auto;
    font-size: 12px;
    line-height: 1.45;
    color: var(--color-dim);
    text-align: right;
    animation: tela-entrar var(--dur-2) var(--curva-saida);
  }

  .abas-editor {
    position: relative;
    display: flex;
    flex-shrink: 0;
    gap: 2px;
    padding: 0 12px;
    border-bottom: 1px solid var(--fio);
  }

  .aba-editor {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    height: 38px;
    padding: 0 11px;
    border-radius: var(--raio-md) var(--raio-md) 0 0;
    color: var(--color-dim);
    font-size: 12.5px;
    font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
    transition: color var(--dur-1), background-color var(--dur-1);
  }

  .aba-editor:hover {
    background: var(--realce);
    color: var(--color-ink);
  }

  .aba-editor.ativa {
    color: var(--color-ink);
  }

  .aba-editor.ativa > svg {
    color: var(--color-accent);
  }

  /* "EM USO": a aba da função ligada nesta conta. As outras duas guardam
     configuração que só vale se a função for trocada -- sem a marca, dá para
     passar meia hora ajustando a HH de uma conta que roda a Bewitcher Cave. */
  .marca-em-uso {
    padding: 1px 6px;
    border-radius: var(--raio-pilula);
    background: color-mix(in srgb, var(--color-ok) 18%, transparent);
    color: var(--color-ok);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }

  :root[data-tema="claro"] .marca-em-uso {
    color: var(--ok-fg);
  }

  .indicador-aba {
    position: absolute;
    bottom: -1px;
    left: 0;
    width: 1px;
    height: 2px;
    background: var(--color-accent);
    transform-origin: 0 0;
    transition: transform var(--dur-4) var(--curva-saida);
  }

  /* COLUNA FLEXÍVEL: o cabeçalho da seção fica em cima e cada seção flui
     embaixo dele (rolando o corpo se passar da altura) -- menos a Macro, que
     ocupa EXATAMENTE o que sobra, sem cálculo à mão, porque ela rola por
     dentro (a lista de passos). */
  .folha-corpo {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
    padding: 16px 22px 20px;
  }

  .folha-corpo > * {
    flex-shrink: 0;
  }

  .folha-corpo > .aba-app-editor {
    flex: 1 1 0;
    height: auto;
  }


  .folha-carregando {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .folha-carregando .esqueleto {
    display: block;
    border-radius: var(--raio-lg);
  }

  .folha-rodape {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    padding: 12px 16px;
    border-top: 1px solid var(--fio);
    background: var(--color-panel);
  }

  /* ---------- O conteúdo das abas ---------- */

  .aba-conteudo-editor {
    display: flex;
    flex-direction: column;
    gap: 12px;
    animation: tela-entrar var(--dur-2) var(--curva-saida);
  }

  .grupo-editor {
    padding: 12px 14px 14px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-lg);
    background: color-mix(in srgb, var(--color-panel) 55%, transparent);
  }

  .titulo-grupo {
    display: flex;
    align-items: center;
    gap: 6px;
    margin: 0 0 10px;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--ambar-texto);
  }

  .titulo-grupo.tom-vida,
  .campo-editor.tom-vida .rotulo-campo,
  .texto-vida,
  .valor-deslizante.tom-vida {
    color: #f87171;
  }

  .titulo-grupo.tom-mana,
  .valor-deslizante.tom-mana {
    color: #60a5fa;
  }

  :root[data-tema="claro"] .titulo-grupo.tom-vida,
  :root[data-tema="claro"] .campo-editor.tom-vida .rotulo-campo,
  :root[data-tema="claro"] .texto-vida,
  :root[data-tema="claro"] .valor-deslizante.tom-vida {
    color: #c62828;
  }

  :root[data-tema="claro"] .titulo-grupo.tom-mana,
  :root[data-tema="claro"] .valor-deslizante.tom-mana {
    color: #1d5fd1;
  }

  .rotulo-com-valor {
    justify-content: space-between;
  }

  .valor-deslizante {
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0;
    text-transform: none;
  }

  .opcao-ao-pe {
    align-self: end;
    margin-left: -6px;
  }

  .botao-bloco {
    justify-content: flex-start;
    width: 100%;
  }

  .contagem-lixo {
    margin-left: auto;
    font-size: 11px;
    font-weight: 500;
    opacity: 0.7;
  }

  .explica-editor {
    font-size: 11px;
    line-height: 1.5;
    color: var(--color-dim);
  }

  /* ---------- O controle deslizante ---------- */

  .deslizante {
    --cor: #60a5fa;
    appearance: none;
    width: 100%;
    height: 18px;
    margin: 0;
    background: transparent;
    cursor: pointer;
  }

  .deslizante.tom-vida {
    --cor: #f87171;
  }

  /* Amarelo: barra de teste/aviso (a distância provisória do Ding Yin, aba Fada). */
  .deslizante.tom-alerta {
    --cor: var(--color-warn);
  }

  .valor-deslizante.tom-alerta {
    color: var(--color-warn);
  }

  :root[data-tema="claro"] .valor-deslizante.tom-alerta {
    color: #8a6400;   /* o amarelo puro some no fundo claro */
  }

  .deslizante::-webkit-slider-runnable-track {
    height: 4px;
    border-radius: var(--raio-pilula);
    background: linear-gradient(to right, var(--cor) var(--pct), var(--realce-forte) var(--pct));
  }

  .deslizante::-webkit-slider-thumb {
    appearance: none;
    width: 14px;
    height: 14px;
    margin-top: -5px;
    border: 2px solid var(--cor);
    border-radius: 50%;
    background: #fff;
    box-shadow: var(--sombra-1);
    transition: transform var(--dur-1) var(--curva-saida);
  }

  .deslizante:hover::-webkit-slider-thumb,
  .deslizante:active::-webkit-slider-thumb {
    transform: scale(1.18);
  }

  .deslizante:focus-visible {
    outline: none;
  }

  .deslizante:focus-visible::-webkit-slider-thumb {
    box-shadow: var(--anel-foco);
  }

  /* ---------- As teclas ---------- */

  /* A ABA TECLAS TEM DE CABER SEM ROLAR, e com o respiro das outras abas ela
     passava 21px (medido no preview: 600 de conteúdo em 579 de painel). O
     aperto é SÓ dela -- vão, preenchimento e título -- e devolve 32px.
     29/09/2026: a janela REAL deixa ~760px de altura, não 800 (medido pelo
     print do usuário), e a aba voltava a rolar -- apertou mais 22px e o
     aviso do ESC saiu da aba. */
  .aba-teclas-editor {
    gap: 8px;
  }

  .aba-teclas-editor .grupo-editor {
    padding: 8px 12px 10px;
  }

  .aba-teclas-editor .titulo-grupo {
    margin-bottom: 8px;
  }

  /* 112px, e não os 118 do legado: é o que faz caber SETE colunas no painel
     (944 menos os respiros) -- e com sete a aba inteira cabe sem rolar. */
  .grade-teclas-editor {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(112px, 1fr));
    gap: 10px 12px;
  }

  /* A TECLA COMO TECLA: vazia é tracejada ("aqui não tem nada"), preenchida
     vira capinha com peso embaixo. Capturando, respira em âmbar. */
  .campo-tecla {
    width: 100%;
    height: 30px;
    padding: 0 8px;
    border: 1px dashed color-mix(in srgb, var(--color-faint) 55%, transparent);
    border-radius: var(--raio-md);
    background: transparent;
    color: var(--color-ink);
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 700;
    text-align: center;
    text-transform: uppercase;
    cursor: pointer;
    outline: none;
    transition: border-color var(--dur-1), background-color var(--dur-1), box-shadow var(--dur-2);
  }

  .campo-tecla.tem-tecla {
    border: 1px solid var(--color-line);
    border-bottom-width: 2px;
    background: var(--color-panel2);
  }

  .campo-tecla:hover:not(:disabled) {
    border-color: var(--color-accent);
  }

  .campo-tecla.capturando {
    border-style: solid;
    border-color: var(--color-accent);
    outline: none;
    background: color-mix(in srgb, var(--color-accent) 14%, var(--color-deep));
    box-shadow: 0 0 0 3px var(--color-accentsoft);
    animation: capturando 1.2s ease-in-out infinite;
  }

  .campo-tecla.capturando::placeholder {
    color: var(--ambar-texto);
  }

  @keyframes capturando {
    50% {
      box-shadow: 0 0 0 5px rgb(224 138 76 / 0.1);
    }
  }

  .campo-tecla:disabled {
    cursor: default;
    opacity: 0.8;
  }

  .campo-editor.tom-vida .campo-tecla.tem-tecla {
    border-color: rgb(239 68 68 / 0.4);
  }

  /* ---------- A macro do APP ---------- */

  .aba-app-editor {
    flex-direction: row;
    gap: 12px;
    height: 100%;
    min-height: 0;
  }

  /* A macro ocupa só o que as colunas pedem; a sobra vai para a lateral. */
  .macro-painel {
    display: flex;
    flex: 0 0 293px;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    overflow: hidden;
    border: 1px solid var(--fio);
    border-radius: var(--raio-lg);
    background: var(--color-panel);
  }

  .macro-cabecalho,
  .macro-linha {
    display: grid;
    /* Delay: cabe "10000" (o teto) e a setinha. */
    grid-template-columns: 22px minmax(0, 1fr) 76px;
    align-items: center;
    gap: 10px;
    padding: 0 10px;
  }

  .macro-cabecalho {
    flex-shrink: 0;
    height: 32px;
    border-bottom: 1px solid var(--fio);
    background: var(--color-panel2);
    color: var(--color-faint);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }

  .macro-arquivo-acoes {
    display: flex;
    align-items: center;
    flex-shrink: 0;
    gap: 6px;
  }

  /* O rótulo acima do que ele nomeia: a tecla e o tempo são centrados. */
  .macro-cabecalho > span {
    text-align: center;
  }

  .macro-lista {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
  }

  .macro-linha {
    height: 40px;
    border-bottom: 1px solid var(--fio);
    transition: background-color var(--dur-1);
  }

  .macro-linha:hover {
    background: var(--realce);
  }

  .macro-n {
    color: var(--color-faint);
    font-size: 11px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    text-align: center;
  }

  /* A linha 0 é do BOT (o TAB), não da macro: fundo âmbar leve e número âmbar. */
  .linha-do-tab {
    background: color-mix(in srgb, var(--color-accent) 7%, transparent);
  }

  .linha-do-tab .macro-n {
    color: var(--ambar-texto);
  }

  /* Linha SEM tecla é ignorada pelo bot -- o tempo dela aparece apagado. */
  .macro-linha.vazia .entrada-num {
    opacity: 0.45;
  }

  /* Lateral: a faixa do modo na largura toda, e embaixo duas colunas por
     assunto (Bolsa + Posição | Time + Ataque do time). */
  .app-lateral-editor {
    display: grid;
    flex: 1;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
    align-content: start;
    gap: 12px;
    min-width: 0;
    min-height: 0;
    overflow-y: auto;
    padding-right: 2px;
  }

  /* A CHAVE DO MODO: ligada, a faixa ganha o âmbar -- dá para ver de longe se
     esta conta roda o APP, sem ler o texto. */
  .faixa-app {
    display: flex;
    grid-column: 1 / -1;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding-block: 8px;
    transition:
      border-color var(--dur-2) var(--curva-padrao),
      background-color var(--dur-2) var(--curva-padrao);
  }

  .faixa-app .opcao {
    margin-left: -6px;
  }

  .faixa-app.ligado {
    border-color: color-mix(in srgb, var(--color-accent) 45%, transparent);
    background: color-mix(in srgb, var(--color-accent) 8%, transparent);
  }

  .faixa-app-rotulo {
    font-weight: 600;
  }

  .faixa-app .campo-em-linha {
    flex-shrink: 0;
  }

  /* "N contas no time" e o botão de editar na mesma linha. */
  .resumo-time {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }

  .resumo-time .botao {
    flex-shrink: 0;
  }

  .botoes-time {
    display: flex;
    flex-shrink: 0;
    gap: 8px;
  }

  /* Quantos itens estão marcados, num selo no fim do botão. */
  .selo-contagem {
    min-width: 20px;
    margin-left: auto;
    padding: 1px 6px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--color-accent) 18%, transparent);
    color: var(--ambar-texto);
    font-size: 11px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    text-align: center;
  }

  .cabecalho-time {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 2px;
  }

  .contagem-time {
    color: var(--ambar-texto);
    font-size: 11px;
    font-weight: 700;
  }

  .lista-time {
    display: flex;
    flex-direction: column;
    gap: 1px;
    margin: 0 -6px;
  }

  .lista-time .opcao {
    width: 100%;
    font-size: 12px;
  }

  .opcao-bloqueada {
    opacity: 0.4;
  }

  .tecla-usada {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin: 6px 0 0;
    font-size: 11.5px;
  }

  .tecla-usada-compacta {
    display: inline-flex;
    flex-shrink: 0;
    margin-left: auto;
  }

  .tecla-usada-compacta .chip-tecla {
    padding: 0 3px;
    cursor: pointer;
  }

  .tecla-usada-compacta .chip-tecla:hover {
    border-color: var(--color-accent);
  }

  .tecla-usada-rotulo {
    color: var(--color-faint);
    font-weight: 600;
  }

  .chip-tecla {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    height: 24px;
    padding: 0 4px 0 9px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-pilula);
    background: var(--color-panel2);
    color: var(--color-dim);
  }

  .chip-tecla-valor {
    min-width: 22px;
    padding: 1px 7px;
    border: 1px solid var(--color-line);
    border-bottom-width: 2px;
    border-radius: var(--raio-sm);
    background: var(--color-deep);
    color: var(--color-ink);
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 700;
    text-align: center;
    text-transform: uppercase;
  }

  /* SEM TECLA a regra não tem como agir -- o chip diz isso em âmbar. */
  .chip-tecla.vazia .chip-tecla-valor {
    border-style: dashed;
    background: transparent;
    color: var(--ambar-texto);
    font-family: inherit;
    text-transform: none;
  }

  .link-trocar {
    padding: 2px 4px;
    border-radius: var(--raio-sm);
    color: var(--ambar-texto);
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    text-decoration: underline;
    text-decoration-color: color-mix(in srgb, currentColor 40%, transparent);
    text-underline-offset: 3px;
  }

  .link-trocar:hover {
    text-decoration-color: currentColor;
  }

  .link-trocar:focus-visible {
    outline: none;
    box-shadow: var(--anel-foco);
  }

  /* V3: título do grupo e a tecla que ele usa na MESMA linha -- a tecla numa
     linha própria fazia a aba Personagem rolar. */
  .cabecalho-grupo {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px 12px;
    margin-bottom: 10px;
  }

  .cabecalho-grupo > .titulo-grupo,
  .cabecalho-grupo > .tecla-usada {
    margin: 0;
  }

  /* V3: a tecla da montaria no fim da linha de opções. */
  .tecla-no-fim {
    margin: 0 0 0 auto;
  }

  /* O pet em uma linha: o cabeçalho já dá o respiro de cima. */
  .linha-pet {
    align-items: center;
    margin-top: 0;
  }

  .linha-pet > .campo-em-linha {
    padding-right: 6px;
  }

  /* V3: o lixo da HH ocupa as duas colunas que sobram da linha. */
  .celula-dupla {
    grid-column: span 2;
  }

  /* Aba em DUAS COLUNAS de seções (Hollow, PCP): uma pilha só deixava cada
     caixa com a largura toda e o conteúdo em menos da metade. */
  .colunas-editor {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
  }

  /* Mais junto que nas outras abas: a do APP cabe sem rolagem até com todas as
     opções marcadas (usuário, 22/12/2026). */
  .app-lateral-editor .coluna-editor .grupo-editor {
    padding-block: 9px;
  }

  .app-lateral-editor,
  .app-lateral-editor .coluna-editor {
    gap: 9px;
  }

  .app-lateral-editor .pilha-opcoes,
  .colunas-editor .pilha-opcoes {
    gap: 4px;
  }

  /* Cabe "20000" (há conta com esse shuffle); a sobra evita o rótulo em duas linhas. */
  .app-lateral-editor .campo-em-linha .entrada-num {
    width: 70px;
    padding-inline: 6px;
  }

  .coluna-editor {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
  }

  /* Subdivisão dentro de um card (ex.: poções fora da luta / na luta): um fio
     fino separa do bloco anterior, sem abrir outro card. */
  .subtitulo-grupo {
    margin: 0 0 8px;
    color: var(--color-dim);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  .subtitulo-grupo:not(.titulo-grupo + .subtitulo-grupo) {
    margin-top: 12px;
    padding-top: 10px;
    border-top: 1px solid var(--fio);
  }

  /* As poções de Hollow e CWC: a situação à esquerda e os controles dela na mesma
     linha. Um título empilhado por situação fazia as duas abas rolarem. */
  .linha-pocao {
    display: grid;
    grid-template-columns: 96px repeat(2, minmax(0, 1fr)) 108px;
    align-items: center;
    gap: 14px;
  }

  .linha-pocao + .linha-pocao {
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px solid var(--fio);
  }

  .titulo-pocao {
    margin: 0;
    color: var(--color-dim);
    font-size: 10px;
    font-weight: 600;
    line-height: 1.4;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  /* A caixa do AoE e a barra dela na mesma linha. */
  .linha-aoe {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    align-items: center;
    gap: 18px;
    min-height: 40px;
    margin: 8px 0 -4px -6px;
  }

  .folha-acoes-aba:empty {
    display: none;
  }

  .copiar-atalhos {
    position: relative;
    display: flex;
    align-items: center;
    flex-shrink: 0;
  }

  .copiar-atalhos > svg {
    position: absolute;
    left: 10px;
    color: var(--color-dim);
    pointer-events: none;
  }

  .copiar-atalhos .entrada {
    width: 210px;
    padding-left: 30px;
  }
}
</style>
