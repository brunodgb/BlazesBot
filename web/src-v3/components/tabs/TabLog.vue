<template>
  <section class="tela">
    <header class="cabecalho-tela">
      <div>
        <h2 class="titulo-tela">{{ t("nav_log_ao_vivo") }}</h2>
        <p class="subtitulo-tela numero">{{ linhasVisiveis.length }} {{ t("log_linhas_exibidas") }}</p>
      </div>
      <div class="acoes-tela">
        <!-- Só no ambiente dev: em produção o backend força INFO e ignora. -->
        <label v-if="modoDev" class="opcao">
          <input type="checkbox" class="caixa" :checked="logDetall"
                 @change="definirNivelDoLog($event.target.checked)" />
          <span>{{ t("log_detalhado") }}</span>
        </label>
        <label class="filtro-log">
          <PhFunnelSimple :size="14" class="filtro-log-icone" aria-hidden="true" />
          <select v-model="filtroContaLog" class="entrada" :aria-label="t('opt_todas_as_contas')">
            <option value="">{{ t("opt_todas_as_contas") }}</option>
            <option v-for="c in contas" :key="c.uid" :value="c.login">{{ c.nick || c.login }}</option>
          </select>
        </label>
        <button type="button" class="botao botao-secundario" @click="copiarLog">
          <PhCopy :size="15" />{{ t("btn_copiar") }}
        </button>
        <button type="button" class="botao botao-secundario" :disabled="gerandoZipDosLogs"
                :aria-busy="gerandoZipDosLogs" :title="t('btn_zip_logs_title')" @click="gerarZipDosLogs">
          <PhSpinnerGap v-if="gerandoZipDosLogs" :size="15" class="icone-girando" />
          <PhFileZip v-else :size="15" />
          {{ t(gerandoZipDosLogs ? "btn_gerando_zip_logs" : "btn_abrir_pasta_log") }}
        </button>
        <button type="button" class="botao botao-fantasma" @click="limparLog">
          <PhBroom :size="15" />{{ t("btn_limpar") }}
        </button>
      </div>
    </header>

    <div class="painel-log">
      <!-- GESTO DO USUÁRIO MANDA: roda, clique, tecla e toque param a rolagem
           automática ANTES do `scroll` que eles causam -- senão ela brigaria
           com o arrasto, puxando a tela de volta enquanto ele tenta subir. -->
      <div
        ref="caixa"
        class="caixa-log scroll-thin"
        @scroll="aoRolar"
        @wheel.passive="pararRolagem"
        @pointerdown="pararRolagem"
        @keydown="pararRolagem"
        @touchstart.passive="pararRolagem"
      >
        <!-- A CHAVE É O `id` ABSOLUTO da linha (ver `pollLog`): a poda do teto
             tira linhas do começo sem mudar a chave das que ficam. Clique
             direito copia a linha INTEIRA, com a hora. -->
        <div
          v-for="l in linhasVisiveis"
          :key="l.id"
          class="linha-log"
          :class="{ 'log-chegando': animando.has(l.id) }"
          :title="t('dica_copiar_linha_log')"
          @contextmenu.prevent="copiarLinha(l)"
        >
          <span v-if="horaDe(l.linha)" class="log-hora">{{ horaDe(l.linha) }}</span>
          <!-- O nick só no filtro "Todas as contas": com uma conta filtrada, ele
               repetiria a mesma palavra em toda linha. -->
          <span v-if="l.conta && !filtroContaLog" class="log-conta-nick"
                :style="{ color: corDaConta(l.conta) }">{{ nickDe(l.conta) }}</span>
          <span class="log-msg">{{ mensagemDe(l.linha) }}</span>
        </div>
      </div>
      <div v-if="!linhasVisiveis.length" class="log-vazio" aria-hidden="true">
        <PhTerminalWindow :size="30" weight="duotone" />
      </div>

      <!-- CHEGOU LINHA COM VOCÊ LENDO LÁ EM CIMA: a contagem aparece, e um clique
           volta ao fim e religa o acompanhamento. Só a seta e o número -- não
           precisa de palavra em idioma nenhum. -->
      <Transition name="surgir">
        <button v-if="novasAbaixo" type="button" class="pilula-novas" @click="voltarAoFim">
          <PhArrowDown :size="14" weight="bold" /><span class="numero">{{ novasAbaixo }}</span>
        </button>
      </Transition>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import {
  PhArrowDown,
  PhBroom,
  PhCopy,
  PhFileZip,
  PhFunnelSimple,
  PhSpinnerGap,
  PhTerminalWindow,
} from "@phosphor-icons/vue";
import { useBot } from "../../composables/useBot";
import { useI18n } from "../../composables/useI18n";
import { useToast } from "../../composables/useToast";
import { podeAnimar } from "../../movimento";
import { copiarTexto } from "../../copiar";

const {
  logs,
  logDesde,
  contas,
  filtroContaLog,
  logDetall,
  modoDev,
  limparLog,
  copiarLog,
  gerarZipDosLogs,
  gerandoZipDosLogs,
  definirNivelDoLog,
} = useBot();
const { t } = useI18n();
const { toastCurto } = useToast();

// A hora é o começo da linha que o backend já formata. Separá-la deixa as três
// colunas (hora, conta, mensagem) alinhadas entre linhas irmãs pelo `subgrid`.
const RE_HORA = /^(\d{2}:\d{2}:\d{2})\s+/;

// Os números do legado (`web/main.js`, "SEGUIR O FIM DO LOG"), todos medidos:
// Uma linha de log arredondada para cima -- quem parou a menos de UMA linha do
// fim quis dizer "fim". Os 8px de antes desligavam o acompanhamento calados.
const MARGEM_DO_FIM = 26;
// Salto acima disto vai INSTANTÂNEO: em rajada (250 linhas por poll no teste de
// volume) uma tela deslizando nunca alcançaria o fim.
const SALTO_SUAVE_MAXIMO = 340;
// Fração do que falta vencida por quadro: ~170 ms para duas linhas a 60 fps.
const APROXIMACAO_POR_QUADRO = 0.28;
// Lote acima disto não anima a chegada: aí o que importa é alcançar o fim.
const LOTE_MAXIMO_ANIMADO = 12;
// A duração da animação `log-chegando` (style.css), com folga para terminar.
const DURACAO_DA_CHEGADA_MS = 800;

const caixa = ref(null);
// Segue o fim ATÉ o usuário rolar para cima -- e volta a seguir quando ele
// desce de novo. Sem isso, ler uma linha antiga é impossível com o bot rodando.
const seguirOFim = ref(true);
const novasAbaixo = ref(0);
const animando = ref(new Set());
const temporizadores = new Set();

const linhasVisiveis = computed(() =>
  filtroContaLog.value
    ? logs.value.filter((l) => l.conta === filtroContaLog.value)
    : logs.value
);

function horaDe(linha) {
  const casou = RE_HORA.exec(linha || "");
  return casou ? casou[1] : "";
}

function mensagemDe(linha) {
  return (linha || "").replace(RE_HORA, "");
}

// Uma cor por conta sem tabela para manter: o hash do login vira matiz.
function corDaConta(login) {
  let h = 0;
  for (const ch of login) h = (h * 31 + ch.charCodeAt(0)) % 360;
  return `hsl(${h} 45% 55%)`;
}

// O `conta` da linha é o LOGIN (nome do logger `blazes.<login>`); quem o
// usuário reconhece é o nick do personagem.
function nickDe(login) {
  const c = contas.value.find((x) => x.login === login);
  return (c && (c.nick || c.login)) || login;
}

async function copiarLinha(l) {
  const ok = await copiarTexto(l.linha);
  toastCurto(ok ? t("msg_linha_copiada") : t("erro_copiar"), ok ? "ok" : "err");
}

// -- Seguir o fim ---------------------------------------------------------------
//
// PERSEGUIÇÃO, e não `scrollTo({behavior: "smooth"})`: aquele mira um alvo
// FIXO, e aqui o fim se move -- chegam mais linhas enquanto a tela desliza. Este
// laço recalcula o alvo a cada quadro e vence uma fração do que falta.
//
// A TRAVA `rolagemDaTela`: rolagem suave dispara `scroll` em cada quadro, em
// posições intermediárias. Lido cru, a própria animação desligaria o seguir-fim
// no meio do movimento que ela pediu.

let rolagemDaTela = false;
let quadro = null;

function pararRolagem() {
  if (quadro !== null) cancelAnimationFrame(quadro);
  quadro = null;
  rolagemDaTela = false;
}

function seguirOFimDoLog() {
  const el = caixa.value;
  // Sem layout não há o que rolar.
  if (!el || !el.clientHeight) return;
  const salto = el.scrollHeight - el.clientHeight - el.scrollTop;
  if (salto <= 0) return;
  if (salto > SALTO_SUAVE_MAXIMO || !podeAnimar()) {
    pararRolagem();
    el.scrollTop = el.scrollHeight - el.clientHeight;
    return;
  }
  if (quadro !== null) return; // já perseguindo
  rolagemDaTela = true;
  const passo = () => {
    const alvo = el.scrollHeight - el.clientHeight;
    const resta = alvo - el.scrollTop;
    // Chegou, ou virou rajada no meio da perseguição: cola no fim e encerra.
    if (resta <= 1 || resta > SALTO_SUAVE_MAXIMO) {
      el.scrollTop = alvo;
      pararRolagem();
      return;
    }
    el.scrollTop += Math.max(1, resta * APROXIMACAO_POR_QUADRO);
    quadro = requestAnimationFrame(passo);
  };
  quadro = requestAnimationFrame(passo);
}

function aoRolar() {
  const el = caixa.value;
  if (!el || !el.clientHeight) return;
  // Rolagem nossa: nenhum quadro intermediário dela decide nada.
  if (rolagemDaTela) return;
  seguirOFim.value = el.scrollTop + el.clientHeight >= el.scrollHeight - MARGEM_DO_FIM;
  if (seguirOFim.value) novasAbaixo.value = 0;
}

function voltarAoFim() {
  seguirOFim.value = true;
  novasAbaixo.value = 0;
  seguirOFimDoLog();
}

// A CHEGADA ANIMA SÓ O LOTE PEQUENO, e nunca a reconstrução (troca de filtro,
// abrir a aba): animar o histórico inteiro seria a tela toda piscando. Cada
// lote sai da lista por conta própria, para o seguinte não cortar a animação
// do anterior no meio.
function marcarChegada(ids) {
  const conjunto = new Set(animando.value);
  ids.forEach((id) => conjunto.add(id));
  animando.value = conjunto;
  const temporizador = setTimeout(() => {
    const resto = new Set(animando.value);
    ids.forEach((id) => resto.delete(id));
    animando.value = resto;
    temporizadores.delete(temporizador);
  }, DURACAO_DA_CHEGADA_MS);
  temporizadores.add(temporizador);
}

// O GATILHO É O CURSOR ABSOLUTO (`logDesde`), não o tamanho do array: no teto
// de linhas o tamanho não muda mais, e o `watch` nele deixaria de seguir o fim
// justamente com o bot rodando há mais tempo.
watch(logDesde, (novo, antigo) => {
  if (novo > antigo) {
    const novas = linhasVisiveis.value.filter((l) => l.id >= antigo);
    if (novas.length && novas.length <= LOTE_MAXIMO_ANIMADO && podeAnimar()) {
      marcarChegada(novas.map((l) => l.id));
    }
    if (!seguirOFim.value) novasAbaixo.value += novas.length;
  } else {
    novasAbaixo.value = 0;
  }
  if (seguirOFim.value) nextTick(seguirOFimDoLog);
});

// Trocar o filtro reconstrói a lista: quem seguia o fim continua no fim.
watch(filtroContaLog, () => {
  novasAbaixo.value = 0;
  if (seguirOFim.value) nextTick(() => {
    const el = caixa.value;
    if (el) el.scrollTop = el.scrollHeight;
  });
});

// ENTRAR NA ABA É PEDIR PARA VER O QUE ESTÁ ACONTECENDO AGORA: cola no fim.
// `requestAnimationFrame` porque a caixa acabou de nascer e ainda não tem altura.
onMounted(() => requestAnimationFrame(() => {
  const el = caixa.value;
  if (el) el.scrollTop = el.scrollHeight;
}));

onBeforeUnmount(() => {
  pararRolagem();
  temporizadores.forEach(clearTimeout);
});
</script>

<style>
@layer components {
  .filtro-log {
    position: relative;
    display: flex;
    align-items: center;
  }

  .filtro-log-icone {
    position: absolute;
    left: 10px;
    color: var(--color-faint);
    pointer-events: none;
  }

  .filtro-log select.entrada {
    width: auto;
    min-width: 170px;
    padding-left: 30px;
  }

  .painel-log {
    position: relative;
    display: flex;
    flex: 1;
    min-height: 0;
  }

  .painel-log .caixa-log {
    flex: 1;
    min-height: 0;
    border-color: var(--fio);
    border-radius: var(--raio-lg);
    box-shadow: var(--brilho-topo);
  }

  .painel-log .linha-log {
    cursor: copy;
  }

  .log-vazio {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--color-faint);
    opacity: 0.45;
    pointer-events: none;
  }

  /* Centrada por margem, e não por `translateX(-50%)`: a transição de entrada
     usa o `transform`, e os dois brigariam -- a pílula pularia para o lado. */
  .pilula-novas {
    position: absolute;
    right: 0;
    bottom: 14px;
    left: 0;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    width: max-content;
    height: 28px;
    margin: 0 auto;
    padding: 0 12px;
    border-radius: var(--raio-pilula);
    background: var(--color-accent);
    box-shadow: var(--sombra-3);
    color: #1c0e0b;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    transition: background-color var(--dur-1), transform var(--dur-1);
  }

  .pilula-novas:hover {
    background: var(--color-accent2);
  }

  .pilula-novas:active {
    transform: scale(0.96);
  }
}
</style>
