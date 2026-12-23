<template>
  <nav class="lateral">
    <!-- O INDICADOR É UM SÓ e desliza até o item ativo (`transform`, que o
         compositor anima sozinho). Um fundo por item piscaria no lugar: some de
         um, aparece no outro, e o olho não acompanha a troca.

         V2: os itens vêm AGRUPADOS pelo que respondem -- operar o bot, ver o
         resultado, cuidar do sistema. Com os títulos de grupo no meio, a
         posição do indicador é MEDIDA do item, não mais índice × altura. -->
    <div ref="lista" class="lista-nav">
      <span class="indicador-nav" aria-hidden="true"
            :style="{ transform: `translateY(${topoDoAtivo}px)` }"></span>
      <template v-for="grupo in gruposNav" :key="grupo.i18n">
        <p class="grupo-nav">{{ t(grupo.i18n) }}</p>
        <button
          v-for="item in grupo.itens"
          :key="item.id"
          :ref="(el) => { if (el) botoes[item.id] = el; }"
          type="button"
          class="item-nav"
          :class="{ ativo: secaoAtiva === item.id }"
          :aria-current="secaoAtiva === item.id ? 'page' : null"
          @click="irPara(item.id)"
        >
          <component :is="item.icone" :size="17" :weight="secaoAtiva === item.id ? 'fill' : 'regular'" />
          <span class="truncate">{{ t(item.i18n) }}</span>
        </button>
      </template>
    </div>

    <!-- O PAINEL DE CONTROLE. Os botões são CONTEXTUAIS: só aparece o que dá
         para fazer agora (parado → Iniciar; rodando → Pausar e Parar; pausado →
         Retomar e Parar). Eram quatro botões fixos, dois ou três sempre
         desabilitados -- metade do painel dizendo "isto não" o tempo todo. O
         BRILHO continua marcando a ação principal do estado, como no legado. -->
    <section class="controle">
      <div class="controle-estado">
        <span class="ponto-estado" :class="'ponto-' + estadoAtual" aria-hidden="true"></span>
        <span class="controle-rotulo">{{ semGlifo(t("estado_" + estadoAtual)) }}</span>
        <span class="controle-contas numero" :title="rotulos.contas || ''">
          {{ (estado.contas || []).length }} {{ rotulos.contas }}
        </span>
      </div>

      <!-- AS MÉTRICAS EM NÚMERO GRANDE. Numa frase corrida ("15 runs · 14 ok ·
           1 falhas") o olho tem de ler tudo para achar um valor; em grade, cada
           um tem lugar fixo e se compara de relance. -->
      <dl class="metricas">
        <div v-for="m in metricas" :key="m.chave" class="metrica" :class="m.classe">
          <dt>{{ rotulos[m.chave] || m.chave }}</dt>
          <dd class="numero">{{ m.valor }}</dd>
        </div>
      </dl>

      <div class="controle-acoes">
        <button
          v-if="!estado.rodando"
          type="button"
          class="botao botao-lg botao-sucesso botao-destaque controle-largo"
          :disabled="!!ocupado"
          :aria-busy="ocupado === iniciar"
          @click="executar(iniciar)"
        >
          <PhSpinnerGap v-if="ocupado === iniciar" :size="15" class="icone-girando" />
          <PhPlay v-else :size="15" weight="fill" />{{ semGlifo(t("btn_iniciar")) }}
        </button>
        <template v-else>
          <button
            v-if="estado.pausado"
            type="button"
            class="botao botao-primario botao-destaque"
            :disabled="!!ocupado"
            :aria-busy="ocupado === retomar"
            @click="executar(retomar)"
          >
            <PhSpinnerGap v-if="ocupado === retomar" :size="14" class="icone-girando" />
            <PhPlay v-else :size="14" weight="fill" />{{ semGlifo(t("btn_retomar")) }}
          </button>
          <button
            v-else
            type="button"
            class="botao botao-secundario"
            :disabled="!!ocupado"
            :aria-busy="ocupado === pausar"
            @click="executar(pausar)"
          >
            <PhSpinnerGap v-if="ocupado === pausar" :size="14" class="icone-girando" />
            <PhPause v-else :size="14" weight="fill" />{{ semGlifo(t("btn_pausar")) }}
          </button>
          <button
            type="button"
            class="botao botao-perigo"
            :class="{ 'botao-destaque': !estado.pausado }"
            :disabled="!!ocupado"
            :aria-busy="ocupado === parar"
            @click="executar(parar)"
          >
            <PhSpinnerGap v-if="ocupado === parar" :size="14" class="icone-girando" />
            <PhStop v-else :size="14" weight="fill" />{{ semGlifo(t("btn_parar")) }}
          </button>
        </template>
      </div>
    </section>
  </nav>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, shallowRef, watch } from "vue";
import {
  PhChartBar,
  PhDoorOpen,
  PhGameController,
  PhKey,
  PhLightning,
  PhMonitor,
  PhPause,
  PhPlay,
  PhQuestion,
  PhSkull,
  PhSpinnerGap,
  PhStop,
  PhTerminalWindow,
} from "@phosphor-icons/vue";
import { useBot } from "../../composables/useBot";
import { useI18n } from "../../composables/useI18n";

const { secaoAtiva, irPara, estado, iniciar, parar, pausar, retomar } = useBot();
const { t, semGlifo, idiomaAtual } = useI18n();

const gruposNav = [
  {
    i18n: "nav_grupo_operacao",
    itens: [
      { id: "contas", icone: PhGameController, i18n: "nav_contas" },
      { id: "caves", icone: PhDoorOpen, i18n: "nav_entrar_em_cave" },
      { id: "log", icone: PhTerminalWindow, i18n: "nav_log_ao_vivo" },
    ],
  },
  {
    i18n: "nav_grupo_resultados",
    itens: [
      { id: "estatisticas", icone: PhChartBar, i18n: "nav_estatisticas_curto" },
      { id: "quedas", icone: PhLightning, i18n: "nav_quedas_curto" },
      { id: "mortes", icone: PhSkull, i18n: "nav_mortes_curto" },
    ],
  },
  {
    i18n: "nav_grupo_sistema",
    itens: [
      // V3: o cliente do jogo e o diagnóstico numa tela só.
      { id: "cliente", icone: PhMonitor, i18n: "nav_cliente_e_diagnostico_curto" },
    ],
  },
  {
    i18n: "nav_grupo_ajuda",
    itens: [
      { id: "tutorial", icone: PhQuestion, i18n: "nav_tutorial" },
    ],
  },
];

const lista = ref(null);
const botoes = reactive({});
const topoDoAtivo = ref(0);

// O topo do item ativo DENTRO da lista (o indicador é absoluto nela).
function medirIndicador() {
  const el = botoes[secaoAtiva.value];
  if (el) topoDoAtivo.value = el.offsetTop;
}

onMounted(medirIndicador);
watch([secaoAtiva, idiomaAtual], () => nextTick(medirIndicador));

const estadoAtual = computed(() => {
  if (estado.value.rodando && estado.value.pausado) return "pausado";
  return estado.value.rodando ? "rodando" : "parado";
});

// OS RÓTULOS DAS MÉTRICAS saem da própria frase traduzida `resumo_estado`
// ("{runs} runs · {ok} ok · {falhas} falhas…"), e não de chaves novas: nos três
// idiomas o número vem ANTES da palavra, então cada "{x} palavra" é um par.
const rotulos = computed(() => {
  const mapa = {};
  for (const [, chave, palavra] of t("resumo_estado").matchAll(/\{(\w+)\}\s*([^·\n{]+)/g)) {
    mapa[chave] = palavra.trim();
  }
  return mapa;
});

const metricas = computed(() => {
  const tot = estado.value.total || {};
  return [
    { chave: "runs", valor: tot.runs || 0, classe: "" },
    { chave: "ok", valor: tot.success || 0, classe: "metrica-ok" },
    { chave: "falhas", valor: tot.fail || 0, classe: (tot.fail || 0) > 0 ? "metrica-falha" : "" },
    { chave: "relogins", valor: tot.relogins || 0, classe: "" },
  ];
});

// UM CLIQUE POR VEZ. Iniciar pode abrir o portão dos itens e esperar a resposta
// do usuário; sem a trava, um segundo clique pedia um segundo início por cima.
// Guarda QUAL ação corre, para girar só o botão clicado.
const ocupado = shallowRef(null);
async function executar(acao) {
  if (ocupado.value) return;
  ocupado.value = acao;
  try {
    await acao();
  } finally {
    ocupado.value = null;
  }
}
</script>

<style>
@layer components {
  .lateral {
    display: flex;
    flex-direction: column;
    flex-shrink: 0;
    width: 150px;
    border-right: 1px solid var(--fio);
    background: var(--color-deep);
  }

  .lista-nav {
    --altura-item: 34px;
    --vao-item: 2px;
    position: relative;
    display: flex;
    flex: 1;
    flex-direction: column;
    gap: var(--vao-item);
    padding: 10px 8px;
  }

  /* A posição vem MEDIDA (`offsetTop` do item ativo, que já conta o respiro
     da lista), por isso `top: 0`. */
  .indicador-nav {
    position: absolute;
    top: 0;
    left: 8px;
    right: 8px;
    height: var(--altura-item);
    border-radius: var(--raio-md);
    background: var(--color-accentsoft);
    box-shadow: inset 0 0 0 1px rgb(224 138 76 / 0.35);
    transition: transform var(--dur-4) var(--curva-saida);
  }

  /* O título do grupo: pequeno e apagado, só para o olho achar a região. O
     primeiro não precisa do respiro de cima. */
  .grupo-nav {
    margin: 10px 10px 2px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--color-faint);
  }

  .grupo-nav:first-of-type {
    margin-top: 2px;
  }

  /* A barra de luz na borda esquerda do item ativo. */
  .indicador-nav::before {
    content: "";
    position: absolute;
    top: 8px;
    bottom: 8px;
    left: -1px;
    width: 3px;
    border-radius: var(--raio-pilula);
    background: var(--color-accent);
  }

  .item-nav {
    position: relative;
    display: flex;
    align-items: center;
    gap: 9px;
    height: var(--altura-item);
    padding: 0 10px;
    border-radius: var(--raio-md);
    color: var(--color-dim);
    font-size: 12px;
    font-weight: 600;
    text-align: left;
    cursor: pointer;
    transition: color var(--dur-1), background-color var(--dur-1);
  }

  .item-nav:hover:not(.ativo) {
    background: var(--realce);
    color: var(--color-ink);
  }

  .item-nav.ativo {
    color: var(--accent2-fg);
  }

  .item-nav > svg {
    flex-shrink: 0;
    transition: transform var(--dur-2) var(--curva-saida);
  }

  .item-nav:active > svg {
    transform: scale(0.9);
  }

  /* ---------- Controle ---------- */

  .controle {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin: 0 8px 8px;
    padding: 10px 8px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-lg);
    background: var(--color-panel);
    box-shadow: var(--brilho-topo), var(--sombra-2);
  }

  .controle-estado {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px 8px;
  }

  .controle-rotulo {
    font-size: 12.5px;
    font-weight: 700;
    color: var(--color-ink);
  }

  .controle-contas {
    margin-left: auto;
    font-size: 11px;
    color: var(--color-faint);
  }

  .metricas {
    display: grid;
    gap: 3px;
    margin: 0;
  }

  .metrica {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 6px;
    padding: 4px 8px;
    border-radius: var(--raio-md);
    background: var(--realce);
  }

  .metrica dt {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: var(--color-faint);
  }

  .metrica dd {
    margin: 0;
    font-family: var(--font-titulo);
    font-size: 17px;
    font-weight: 650;
    line-height: 1.1;
    color: var(--color-ink);
  }

  .metrica-ok dd {
    color: var(--color-ok);
  }

  .metrica-falha dd {
    color: var(--color-err);
  }

  /* No fundo claro o verde e o vermelho da marca caem para ~2:1 -- os tons
     escuros de texto do tema claro (`--ok-fg`) passam de 5:1. */
  :root[data-tema="claro"] .metrica-ok dd {
    color: var(--ok-fg);
  }

  :root[data-tema="claro"] .metrica-falha dd {
    color: #b91c1c;
  }

  .controle-acoes {
    display: grid;
    gap: 6px;
  }

  .controle-acoes > .botao {
    width: 100%;
  }
}
</style>
