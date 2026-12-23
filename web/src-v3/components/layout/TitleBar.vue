<template>
  <!-- `.titlebar` é a REGIÃO DE ARRASTE da janela frameless: o pywebview
       (`DRAG_REGION_SELECTOR = ".titlebar"`) sobe do alvo do `mousedown` até
       achar a barra e começa a mover a janela -- inclusive a partir de um botão
       ou do seletor dentro dela. Por isso os controles cortam o `mousedown`
       (`@mousedown.stop`): arrastar é gesto da área livre, não de um controle. -->
  <header class="titlebar barra-titulo">
    <div class="marca">
      <!-- ÍCONE DO BLAZESBOT — chama com o "B" no miolo. Silhueta escura com
           ombros RECORTADOS (é o recorte que faz ler "fogo" e não "gota
           d'água"), contorno luminoso e o B grande em ouro: comparadas três
           leituras nos tamanhos reais, é a que sobrevive a 16px. Inline porque
           zero requisição é imune ao CSP e ao `file://` do pywebview; o MESMO
           desenho gera `web/public/favicon.ico` (`ICONE_DO_APP`). -->
      <svg class="app-icon" viewBox="0 0 32 32" role="img" aria-label="BlazesBot"
           width="20" height="20">
        <defs>
          <linearGradient id="bb-ouro" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#FFE9A8" />
            <stop offset=".5" stop-color="#FFC24D" />
            <stop offset="1" stop-color="#F08A2C" />
          </linearGradient>
          <linearGradient id="bb-escuro" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#2B0F0A" />
            <stop offset="1" stop-color="#120605" />
          </linearGradient>
        </defs>
        <path d="M16 1.1c1.3 3.3 2.5 5.3 4.3 7.6 1.1-1.2 1.7-2.6 1.9-4.3
                 1.7 3.2 3.6 5.5 5 7.9 1.6 2.8 2.4 5.4 2.4 8 0 6.1-5.8 10.5-13.6 10.5
                 S2.4 26.4 2.4 20.3c0-2.8 1-5.6 3.1-8.5 1 .9 2.1 1.3 3.4 1.3
                 -.9-2.7.5-6.2 3.6-9.1.2 1.9.8 3.3 1.9 4.4C17.9 5.8 16 1.1 16 1.1Z"
              fill="url(#bb-escuro)" stroke="url(#bb-ouro)" stroke-width="1.6"
              stroke-linejoin="round" />
        <path d="M10.6 13.6c-1.6 2.2-2.4 4.1-2.4 5.9 0 1.5.5 2.8 1.4 3.9
                 -2-1.4-3.1-3.4-3.1-5.7 0-1.8.6-3.4 1.9-5 .6.5 1.3.8 2.2.9Z"
              fill="url(#bb-ouro)" opacity=".5" />
        <path d="M21.4 13.6c1.6 2.2 2.4 4.1 2.4 5.9 0 1.5-.5 2.8-1.4 3.9
                 2-1.4 3.1-3.4 3.1-5.7 0-1.8-.6-3.4-1.9-5-.6.5-1.3.8-2.2.9Z"
              fill="url(#bb-ouro)" opacity=".5" />
        <g transform="translate(16 17.7) scale(1.04) translate(-16 -16)">
          <path d="M11.9 11.4h5.2c2.4 0 4 1.3 4 3.3 0 1.3-.7 2.3-1.9 2.8
                   1.6.5 2.6 1.7 2.6 3.3 0 2.2-1.8 3.6-4.5 3.6h-5.4V11.4Z
                   m3.1 2.6v2.6h1.8c.9 0 1.5-.5 1.5-1.3 0-.8-.6-1.3-1.5-1.3H15Z
                   m0 5.1v2.9h2c1 0 1.7-.6 1.7-1.5 0-.9-.7-1.4-1.7-1.4H15Z"
                fill="url(#bb-ouro)" fill-rule="evenodd" />
        </g>
      </svg>
      <!-- `text-ink`, NUNCA `text-white`: branco fixo sumia no tema claro. -->
      <!-- Nome e versão na mesma LINHA DE BASE: a versão senta no pé das
           letras do nome, não no meio da barra. -->
      <span class="marca-texto">
        <span class="marca-nome">BlazesBot</span>
        <!-- A VERSÃO, legível mas sem chamar atenção. Pelo fonte não há
             `versao.txt` (`core/atualizador`), e aparece "dev". -->
        <span v-if="versaoLocal === 'dev'" class="marca-versao marca-dev">{{ t("versao_dev") }}</span>
        <span v-else-if="versaoLocal" class="marca-versao">{{ versaoLocal }}</span>
      </span>
    </div>

    <div class="controles-janela" @mousedown.stop>
      <!-- Valores = as chaves do dicionário (`pt-br`/`en`/`es`). O título é
           TRILÍNGUE e fixo de propósito: quem precisa trocar de idioma não
           necessariamente lê o atual. Sem bandeira: o Windows não desenha
           emoji de bandeira, e "🇧🇷" saía como as letras "BR" soltas. -->
      <label class="seletor-idioma" title="Idioma / Language / Idioma">
        <PhTranslate :size="14" class="seletor-idioma-icone" aria-hidden="true" />
        <select :value="idiomaAtual" aria-label="Idioma / Language / Idioma"
                @change="trocarIdioma($event.target.value)">
          <option value="pt-br">PT-BR</option>
          <option value="en">EN</option>
          <option value="es">ES</option>
        </select>
      </label>

      <!-- ATUALIZAR: só aparece quando o GitHub tem versão mais nova que a
           `versao.txt` deste pacote (`core/atualizador`). Rodando do código-fonte
           não há `versao.txt`, e o botão nunca aparece. -->
      <button v-if="atualizacao" type="button" id="btn-atualizar"
              class="botao-janela" :disabled="atualizando"
              :title="t('btn_atualizar_title', { versao: atualizacao })"
              :aria-label="t('btn_atualizar_title', { versao: atualizacao })"
              @click="atualizar">
        <PhArrowCircleDown :size="17" weight="fill" />
      </button>
      <button type="button" id="btn-tema" class="botao-janela"
              :title="t('btn_tema_title')" :aria-label="t('btn_tema_title')"
              @click="alternarTema">
        <Transition name="cruzar">
          <PhSun v-if="temaClaro" key="sol" :size="16" />
          <PhMoon v-else key="lua" :size="16" />
        </Transition>
      </button>
      <button type="button" id="btn-minimizar" class="botao-janela"
              :title="t('btn_minimizar_title')" :aria-label="t('btn_minimizar_title')"
              @click="chamar('minimizar_janela')">
        <PhMinus :size="16" />
      </button>
      <button type="button" id="btn-fechar" class="botao-janela"
              :title="t('btn_fechar_titlebar_title')" :aria-label="t('btn_fechar_titlebar_title')"
              @click="chamar('fechar_janela')">
        <PhX :size="16" />
      </button>
    </div>
  </header>

  <!-- A FAIXA DA VERSÃO NOVA. Fica até "Atualizar agora" ou "Atualizar depois"
       (*"nem sempre o usuário vai estar vendo"*, 27/10/2026): um toast de 5 s
       sumia antes de alguém olhar. NÃO é modal -- o bot segue rodando por
       baixo. "Depois" cala ESTA versão para sempre; o botão verde da barra
       continua lá para quando ele quiser. -->
  <Transition name="faixa">
    <div v-if="mostrarFaixa" class="faixa-atualizacao" role="status">
      <PhArrowCircleDown :size="16" weight="fill" class="faixa-icone" aria-hidden="true" />
      <span class="faixa-texto">{{ t("msg_atualizacao_disponivel", { versao: atualizacao }) }}</span>
      <button type="button" class="botao botao-sm botao-sucesso" :disabled="atualizando"
              @click="atualizar">{{ t("btn_atualizar_agora") }}</button>
      <button type="button" class="botao botao-sm botao-fantasma" :disabled="atualizando"
              @click="adiar">{{ t("btn_atualizar_depois") }}</button>
    </div>
  </Transition>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { PhArrowCircleDown, PhMinus, PhMoon, PhSun, PhTranslate, PhX } from "@phosphor-icons/vue";
import { useConfirmar } from "../../composables/useConfirmar";
import { useI18n } from "../../composables/useI18n";
import { usePywebview } from "../../composables/usePywebview";
import { useToast } from "../../composables/useToast";

const { idiomaAtual, trocarIdioma, t } = useI18n();
const { chamar, aguardarPronto } = usePywebview();
const { confirmar } = useConfirmar();
const { toast } = useToast();

// A versão nova (tag da release), ou "" quando não há.
const atualizacao = ref("");
const atualizando = ref(false);

// Ao abrir E a cada 5 min (usuário, 27/10/2026: "por agora, depois
// aumentamos"): o bot fica aberto por horas, e a versão publicada tem que
// aparecer sem o amigo reabrir. 12 consultas/h de poucos KB, numa thread do
// pywebview -- o limite da API sem token é 60/h por IP.
const INTERVALO_DA_CONFERENCIA_MS = 5 * 60 * 1000;

// UM AVISO SÓ, e ele PERSISTE (usuário, 27/10/2026: *"não ser chato"* e *"se
// já tem um aviso aberto, não abrir novos"*). A faixa é uma só e a conferência
// periódica nunca reabre nem duplica a mesma versão. "Depois" cala até FECHAR
// o app: ao reabrir, avisa de novo (*"ao reabrir... é bom avisar"*). O botão
// verde da barra fica o tempo todo. Versão mais nova na mesma sessão reabre.
const mostrarFaixa = ref(false);

function adiar() {
  mostrarFaixa.value = false;
}

const versaoLocal = ref("");

async function conferirAtualizacao() {
  const r = await chamar("verificar_atualizacao");
  if (r) versaoLocal.value = r.local || "dev";
  if (!r || !r.disponivel || r.remota === atualizacao.value) return;
  atualizacao.value = r.remota;
  mostrarFaixa.value = true;
}

onMounted(async () => {
  await aguardarPronto();
  conferirAtualizacao();
  setInterval(conferirAtualizacao, INTERVALO_DA_CONFERENCIA_MS);
});

async function atualizar() {
  if (!(await confirmar(t("confirmar_atualizar", { versao: atualizacao.value })))) return;
  atualizando.value = true;
  toast(t("msg_atualizando"), "info", 60000);
  const r = await chamar("atualizar_agora");
  if (!r || !r.ok) {
    atualizando.value = false;
    toast(t("msg_atualizacao_falhou", { erro: (r && r.erro) || "?" }), "erro", 6000);
  }
}

// O tema mora no `<html data-tema>`, que é onde o CSS olha, e persiste por
// máquina no `localStorage`. O acesso vai em `try`: storage bloqueado não pode
// derrubar a barra de título.
const temaClaro = ref(false);
try {
  if (localStorage.getItem("tema") === "claro") {
    document.documentElement.dataset.tema = "claro";
    temaClaro.value = true;
  }
} catch (_) {
  // sem storage: fica o escuro
}

function alternarTema() {
  const raiz = document.documentElement;
  temaClaro.value = !temaClaro.value;
  // AS TRANSIÇÕES SAEM POR UM QUADRO (`.trocando-tema` no CSS). Sem isto, toda
  // cor que vem de custom property e está numa lista de transições fica PRESA
  // no valor do tema anterior -- o botão de fechar sumia na barra clara. Dois
  // `requestAnimationFrame` porque o primeiro ainda é o quadro da troca.
  raiz.classList.add("trocando-tema");
  raiz.dataset.tema = temaClaro.value ? "claro" : "escuro";
  requestAnimationFrame(() => requestAnimationFrame(
    () => raiz.classList.remove("trocando-tema")));
  try {
    localStorage.setItem("tema", raiz.dataset.tema);
  } catch (_) {
    // sem storage: vale só para esta sessão
  }
}
</script>

<style>
@layer components {
  .barra-titulo {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    justify-content: space-between;
    height: 40px;
    border-bottom: 1px solid var(--fio);
    background: var(--color-cab);
  }

  .marca {
    display: flex;
    align-items: center;
    gap: 9px;
    padding-left: 14px;
  }

  .marca-nome {
    font-family: var(--font-titulo);
    font-size: 13.5px;
    font-weight: 650;
    letter-spacing: 0.01em;
    color: var(--color-ink);
  }

  .faixa-atualizacao {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    gap: 10px;
    padding: 6px 14px;
    border-bottom: 1px solid rgb(143 196 106 / 0.32);
    background: rgb(143 196 106 / 0.1);
    color: var(--color-ink);
    font-size: 12.5px;
  }

  .faixa-icone {
    flex-shrink: 0;
    color: var(--color-ok);
  }

  .faixa-texto {
    flex: 1;
    min-width: 0;
  }

  .faixa-enter-active,
  .faixa-leave-active {
    transition: opacity var(--dur-2) var(--curva-padrao),
      transform var(--dur-2) var(--curva-padrao);
  }

  .faixa-enter-from,
  .faixa-leave-to {
    opacity: 0;
    transform: translateY(-4px);
  }

  .marca-texto {
    display: flex;
    align-items: baseline;
    gap: 6px;
  }

  .marca-versao {
    font-size: 10px;
    font-variant-numeric: tabular-nums;
    letter-spacing: 0.02em;
    color: var(--color-dim);
    opacity: 0.75;
  }

  /* Pelo código-fonte (3-INICIAR-WEB.bat): selo âmbar discreto, para quem
     desenvolve saber de relance que não está no .exe. */
  .marca-dev {
    margin-left: 0;
    padding: 1px 7px;
    border: 1px solid color-mix(in srgb, var(--color-accent) 45%, transparent);
    border-radius: var(--raio-pilula);
    color: color-mix(in srgb, var(--ambar-texto) 85%, var(--color-ink));   /* AA nos dois temas */
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    opacity: 1;
  }

  .controles-janela {
    display: flex;
    align-items: center;
    height: 100%;
  }

  .seletor-idioma {
    position: relative;
    display: flex;
    align-items: center;
    margin-right: 6px;
  }

  /* O ícone fica POR CIMA do seletor e deixa o clique passar: a área inteira
     abre a lista, e nada ali vira alça de arrastar. */
  .seletor-idioma-icone {
    position: absolute;
    left: 8px;
    color: var(--color-dim);
    pointer-events: none;
  }

  .seletor-idioma select {
    appearance: none;
    height: 24px;
    padding: 0 10px 0 26px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-pilula);
    background: var(--color-deep);
    color: var(--color-ink);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    cursor: pointer;
    outline: none;
    transition: border-color var(--dur-1), background-color var(--dur-1);
  }

  .seletor-idioma select:hover {
    border-color: var(--color-line);
    background: var(--color-panel);
  }

  .seletor-idioma select:focus-visible {
    box-shadow: var(--anel-foco);
  }

  /* A cor, a opacidade e o fundo do hover vêm das regras da barra no
     `style.css` (fora de camada, e certas): aqui só a forma. */
  .botao-janela {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 100%;
  }
}
</style>
