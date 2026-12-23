<template>
  <!-- V3: O DIAGNÓSTICO É UM BLOCO da tela "Cliente e diagnóstico" (pedido do
       usuário: "junta cliente do jogo e diagnóstico"), e não uma tela própria.
       Saiu o painel do "ponteiro de localização" (o do 8-...bat). -->
  <!-- `display: contents`: a situação fica ao lado das opções do cliente, e o
       resto desce para a largura toda (a grade é da `TabCliente`). -->
  <section class="bloco-diagnostico">
    <div class="situacao-diag">
      <div class="grade-status">
        <div class="status-diag painel">
          <span class="status-icone" :class="constantes.dpapi === false ? 'status-ruim' : 'status-bom'">
            <PhLockKey :size="18" weight="duotone" />
          </span>
          <div class="min-w-0">
            <span class="status-rotulo">{{ t("diag_dpapi_label") }}</span>
            <span class="status-valor" :class="{ 'status-valor-ruim': constantes.dpapi === false }" :title="textoDpapi">{{ textoDpapi }}</span>
          </div>
        </div>
        <div class="status-diag painel">
          <span class="status-icone status-bom"><PhMonitor :size="18" weight="duotone" /></span>
          <div class="min-w-0">
            <span class="status-rotulo">{{ t("diag_resolucao_label") }}</span>
            <span class="status-valor">{{ constantes.resolucao_validada || "—" }}</span>
          </div>
        </div>
        <div class="status-diag painel">
          <span class="status-icone" :class="'status-' + estadoAtual">
            <span class="ponto-estado" :class="'ponto-' + estadoAtual" aria-hidden="true"></span>
          </span>
          <div class="min-w-0">
            <span class="status-rotulo">{{ t("diag_status_label") }}</span>
            <span class="status-valor">{{ textoStatus }}</span>
          </div>
        </div>
      </div>
      <!-- O `v-html` é deliberado e seguro: o conteúdo vem do DICIONÁRIO DE
           TRADUÇÃO do projeto (`diag_*`), que precisa de `<code>` e `<b>`
           embutidos. Nada ali vem do usuário nem do jogo. -->
      <div class="painel info-diag">
        <div class="info-topo">
          <h3 class="info-titulo"><PhFiles :size="16" weight="duotone" />{{ semGlifo(t("diag_arquivos_titulo")) }}</h3>
          <button type="button" class="botao botao-secundario" :disabled="gerandoZipDosLogs"
                  :aria-busy="gerandoZipDosLogs" :title="t('btn_zip_logs_title')" @click="gerarZipDosLogs">
            <PhSpinnerGap v-if="gerandoZipDosLogs" :size="15" class="icone-girando" />
            <PhFileZip v-else :size="15" />
            {{ t(gerandoZipDosLogs ? "btn_gerando_zip_logs" : "btn_abrir_pasta_diag") }}
          </button>
        </div>
        <!-- eslint-disable-next-line vue/no-v-html -->
        <p v-html="t('diag_arquivos_p1')" />
        <!-- eslint-disable-next-line vue/no-v-html -->
        <p v-html="t('diag_arquivos_p2')" />
        <!-- eslint-disable-next-line vue/no-v-html -->
        <p v-html="t('diag_arquivos_p3')" />
      </div>
    </div>

    <header class="cabecalho-bloco">
      <div>
        <h3 class="titulo-diagnostico">{{ t("nav_diagnostico") }}</h3>
        <!-- AS FERRAMENTAS AGEM NA CONTA SELECIONADA na aba Contas -- então a tela
             diz qual é, ou o que falta para haver uma, com o caminho até lá. -->
        <p class="subtitulo-tela contexto-diag">
          <template v-if="contaSelecionada">
            <PhUser :size="13" weight="bold" aria-hidden="true" />
            <span>{{ semDoisPontos(t("campo_conta")) }}:</span> <b>{{ contaSelecionada }}</b>
          </template>
          <template v-else>
            <PhInfo :size="13" weight="bold" aria-hidden="true" />
            <span>{{ t("dica_selecione_conta") }}</span>
            <button type="button" class="botao-link" :aria-label="t('nav_contas')" @click="irPara('contas')">
              {{ t("nav_contas") }} <PhArrowRight :size="12" weight="bold" />
            </button>
          </template>
        </p>
      </div>
    </header>

    <!-- AS TRÊS FERRAMENTAS, com a descrição À VISTA (ela só existia no
         `title` do botão). Exigem conta selecionada e bot PARADO; enquanto
         rodam, o próprio cartão é o cancelar (com o bot parado, o Parar da
         lateral nem aparece). Três estados: pronto, rodando (clique para) e
         cancelando (desabilitado -- o segundo clique não pode parecer que o
         primeiro se perdeu). -->
    <div class="grade-ferramentas">
      <button
        v-for="f in ferramentas"
        :key="f.id"
        type="button"
        class="ferramenta"
        :class="{ rodando: f.rodando, cancelando: f.cancelando }"
        :disabled="f.desabilitada"
        @click="f.acao"
      >
        <span class="ferramenta-topo">
          <span class="ferramenta-icone"><component :is="f.icone" :size="18" weight="duotone" /></span>
          <span class="ferramenta-titulo">{{ f.rotulo }}</span>
        </span>
        <span class="ferramenta-descricao">{{ t(f.descricao) }}</span>
        <span v-if="f.estado" class="ferramenta-estado">{{ f.estado }}</span>
      </button>
    </div>
  </section>
</template>

<script setup>
import { computed } from "vue";
import {
  PhArrowRight,
  PhCursorClick,
  PhFileZip,
  PhFiles,
  PhInfo,
  PhLockKey,
  PhMonitor,
  PhScan,
  PhSpinnerGap,
  PhStorefront,
  PhUser,
} from "@phosphor-icons/vue";
import { useBot } from "../../composables/useBot";
import { useI18n } from "../../composables/useI18n";

const {
  constantes,
  contas,
  estado,
  irPara,
  contaUidSelecionado,
  testeDeVendaRodando,
  amostragemRodando,
  conferindoModelos,
  cancelandoVenda,
  cancelandoAmostragem,
  testarVenda,
  amostrarCliques,
  conferirModelosDeExclusao,
  gerarZipDosLogs,
  gerandoZipDosLogs,
} = useBot();
const { t, semGlifo } = useI18n();

const semDoisPontos = (texto) => String(texto).replace(/:\s*$/, "");

const contaSelecionada = computed(() => {
  const c = contas.value.find((x) => x.uid === contaUidSelecionado.value);
  return c ? c.login || c.nick || "" : "";
});

const liberado = computed(() => !!contaUidSelecionado.value && !estado.value.rodando);

// O cartão desabilitado DIZ POR QUÊ: sem isso o usuário clica, nada acontece e
// ele não sabe se o clique falhou ou se a regra existe.
const motivoDoBloqueio = computed(() => {
  if (!contaUidSelecionado.value) return t("dica_selecione_conta");
  if (estado.value.rodando) return t("dica_pare_o_bot");
  return "";
});

const ferramentas = computed(() => [
  {
    id: "venda",
    icone: PhStorefront,
    rotulo: t("btn_testar_venda"),
    descricao: "btn_testar_venda_title",
    rodando: testeDeVendaRodando.value,
    cancelando: cancelandoVenda.value,
    desabilitada: cancelandoVenda.value || (!liberado.value && !testeDeVendaRodando.value),
    estado: cancelandoVenda.value ? t("rotulo_cancelando")
      : testeDeVendaRodando.value ? t("rotulo_vendendo") : motivoDoBloqueio.value,
    acao: testarVenda,
  },
  {
    id: "amostragem",
    icone: PhCursorClick,
    rotulo: t("btn_amostrar_cliques"),
    descricao: "btn_amostrar_cliques_title",
    rodando: amostragemRodando.value,
    cancelando: cancelandoAmostragem.value,
    desabilitada: cancelandoAmostragem.value || (!liberado.value && !amostragemRodando.value),
    estado: cancelandoAmostragem.value ? t("rotulo_cancelando")
      : amostragemRodando.value ? t("rotulo_amostrando") : motivoDoBloqueio.value,
    acao: amostrarCliques,
  },
  {
    id: "exclusao",
    icone: PhScan,
    rotulo: t("btn_conferir_exclusao"),
    descricao: "btn_conferir_exclusao_title",
    rodando: conferindoModelos.value,
    cancelando: false,
    desabilitada: !liberado.value || conferindoModelos.value,
    estado: conferindoModelos.value ? "" : motivoDoBloqueio.value,
    acao: conferirModelosDeExclusao,
  },
]);

const estadoAtual = computed(() => {
  if (!estado.value.rodando) return "parado";
  return estado.value.pausado ? "pausado" : "rodando";
});

const textoDpapi = computed(() => {
  if (constantes.value.dpapi === undefined) return "—";
  return constantes.value.dpapi ? t("diag_dpapi_disponivel") : t("diag_dpapi_indisponivel");
});

const textoStatus = computed(() => t("diag_" + estadoAtual.value));
</script>

<style>
@layer components {
  .bloco-diagnostico {
    display: contents;
  }

  .situacao-diag {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }

  .cabecalho-bloco,
  .grade-ferramentas {
    grid-column: 1 / -1;
  }

  .cabecalho-bloco {
    margin-bottom: -4px;
  }

  .cabecalho-bloco > div {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 2px 14px;
  }

  .titulo-diagnostico {
    margin: 0 0 2px;
    font-family: var(--font-titulo);
    font-size: 15px;
    font-weight: 650;
    color: var(--color-ink);
  }

  .contexto-diag {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .contexto-diag b {
    color: var(--color-ink);
  }

  .botao-link {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    margin-left: 2px;
    padding: 1px 6px;
    border-radius: var(--raio-sm);
    color: var(--ambar-texto);
    font-weight: 700;
    cursor: pointer;
    transition: background-color var(--dur-1);
  }

  .botao-link:hover {
    background: var(--color-accentsoft);
  }

  /* A proteção das senhas tem o texto mais longo: ocupa a linha de cima. */
  .grade-status {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .status-diag:first-child {
    grid-column: 1 / -1;
  }

  .status-diag {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 14px;
  }

  .status-rotulo {
    display: block;
    color: var(--color-faint);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  .status-icone {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: var(--realce-forte);
    color: var(--color-dim);
  }

  .status-bom {
    background: var(--color-accentsoft);
    color: var(--color-accent);
  }

  .status-ruim {
    background: rgb(239 68 68 / 0.12);
    color: var(--color-err);
  }

  .status-rodando {
    background: rgb(143 196 106 / 0.14);
  }

  .status-pausado {
    background: rgb(240 194 74 / 0.14);
  }

  .status-valor {
    display: block;
    margin-top: 2px;
    overflow: hidden;
    color: var(--color-ink);
    font-size: 13.5px;
    font-weight: 650;
    line-height: 1.3;   /* quebra em duas linhas: cortado, o aviso das senhas perdia o fim */
  }

  .status-valor-ruim {
    color: var(--color-err);
  }

  .grade-ferramentas {
    display: grid;
    /* A do meio tem o texto mais longo nos três idiomas. */
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr) minmax(0, 1fr);
    gap: 10px;
  }

  .ferramenta {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 14px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-lg);
    background: var(--color-panel);
    box-shadow: var(--brilho-topo);
    color: inherit;
    font: inherit;
    text-align: left;
    cursor: pointer;
    transition: transform var(--dur-2) var(--curva-saida), border-color var(--dur-1),
      background-color var(--dur-1), opacity var(--dur-1);
  }

  .ferramenta:hover:not(:disabled) {
    transform: translateY(-2px);
    border-color: var(--color-accent);
  }

  .ferramenta:active:not(:disabled) {
    transform: scale(0.98);
  }

  .ferramenta:disabled {
    cursor: not-allowed;
  }

  /* Desabilitada, só o CORPO recua: o motivo continua legível, porque é ele
     que diz o que fazer para liberar. */
  .ferramenta:disabled .ferramenta-topo,
  .ferramenta:disabled .ferramenta-descricao {
    opacity: 0.5;
  }

  .ferramenta-topo {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .ferramenta-icone {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: var(--color-accentsoft);
    color: var(--color-accent);
  }

  .ferramenta-titulo {
    color: var(--color-ink);
    font-size: 13px;
    font-weight: 650;
    line-height: 1.3;
  }

  .ferramenta-descricao {
    color: var(--color-dim);
    font-size: 11.5px;
    line-height: 1.5;
  }

  .ferramenta-estado {
    margin-top: auto;
    padding: 4px 8px;
    border-radius: var(--raio-sm);
    background: var(--realce);
    color: var(--color-faint);
    font-size: 11px;
    font-weight: 600;
  }

  /* RODANDO: o cartão respira em âmbar e o estado vira o convite a parar. */
  .ferramenta.rodando {
    border-color: var(--color-accent);
    animation: ferramenta-rodando 1.4s ease-in-out infinite;
  }

  @keyframes ferramenta-rodando {
    50% {
      box-shadow: 0 0 0 4px rgb(224 138 76 / 0.12);
    }
  }

  .ferramenta.rodando .ferramenta-estado {
    background: var(--color-accentsoft);
    color: var(--accent-fg);
  }

  .info-diag {
    flex: 1;
    padding: 12px 16px;
  }

  .info-topo {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 8px;
  }

  .info-topo .botao {
    flex-shrink: 0;
  }

  .info-titulo {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 0;
    color: var(--color-ink);
    font-size: 13px;
    font-weight: 650;
  }

  .info-titulo svg {
    color: var(--color-accent);
  }

  .info-diag p {
    margin: 0 0 6px;
    color: var(--color-dim);
    font-size: 12px;
    line-height: 1.5;
  }

  .info-diag p:last-child {
    margin-bottom: 0;
  }

  .info-diag code {
    padding: 1px 5px;
    border-radius: 4px;
    background: var(--realce-forte);
    color: var(--color-ink);
    font-family: var(--font-mono);
    font-size: 11px;
  }

  .info-diag b {
    color: var(--color-ink);
  }
}
</style>
