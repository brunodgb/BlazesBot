<template>
  <section class="tela">
    <header class="cabecalho-tela">
      <h2 class="titulo-tela">{{ t("nav_estatisticas_curto") }}</h2>
      <label v-if="personagens.length" class="seletor-com-icone">
        <PhUser :size="14" class="seletor-com-icone-icone" aria-hidden="true" />
        <select v-model="login" class="entrada" :aria-label="semDoisPontos(t('campo_personagem'))">
          <option v-for="p in personagens" :key="p.login" :value="p.login">
            {{ t("opt_personagem_runs", { nick: p.nick, n: p.total }) }}
          </option>
        </select>
      </label>
    </header>

    <div class="rolagem-tela scroll-thin">
      <!-- A TELA É SEMPRE A MESMA, mesmo sem run nenhuma (usuário, 21/10/2026):
           cronômetros, cartões e histórico aparecem zerados, em vez de um aviso
           no lugar de tudo. Sem personagem, os números vêm de `stats_conta("")`,
           que o backend responde com o dia vazio. -->
        <!-- O CRONÔMETRO DA RUN EM ANDAMENTO, da conta escolhida. O backend manda
             o tempo a cada 1,5 s e a tela EXTRAPOLA entre um e outro, então o
             relógio corre em vez de pular (porte de `sincronizarCronometro`). -->
        <div class="cronometros painel">
          <!-- O TEMPO RODANDO HOJE (usuário, 22/10/2026): cave ligada e o
               personagem no jogo, dentro e fora da cave; offline não conta. É o
               do DIA, não o da run -- não zera entre uma run e outra. -->
          <div class="cronometro">
            <span class="rotulo-campo"><PhClock :size="14" />{{ t("stat_tempo_rodando") }}</span>
            <span class="cronometro-valor numero" :class="{ correndo: rodandoAtivo }">
              {{ formatarDuracao(rodando) }}
            </span>
          </div>
          <!-- O PREPARO DE ENTRADA (entrou -> montou para andar): fica fora do
               tempo da run, então corre aqui e CONGELA quando a run começa. -->
          <div class="cronometro">
            <span class="rotulo-campo"><PhBackpack :size="14" />{{ semGlifo(t("stat_tempo_preparo")) }}</span>
            <span class="cronometro-valor numero" :class="{ correndo: preparo > 0 && !preparoFixo, alcancado: preparoFixo }">
              {{ preparo > 0 ? formatarDuracao(preparo) : "—" }}
              <PhCheckCircle v-if="preparoFixo" :size="20" weight="fill" class="cronometro-visto" />
            </span>
          </div>
          <div class="cronometro">
            <span class="rotulo-campo"><PhTimer :size="14" />{{ semGlifo(t("stat_tempo_total")) }}</span>
            <span class="cronometro-valor numero" :class="{ correndo: total > 0 }">
              {{ total > 0 ? formatarDuracao(total) : "—" }}
            </span>
          </div>
          <div class="cronometro">
            <span class="rotulo-campo"><PhMapTrifold :size="14" />{{ semGlifo(t("stat_tempo_boss")) }}</span>
            <!-- Boss alcançado: o tempo CONGELA no da chegada e fica verde, com
                 o visto -- o legado escrevia "✓ boss alcançado" só em PT-BR. -->
            <span class="cronometro-valor numero" :class="{ correndo: boss > 0 && !bossFixo, alcancado: bossFixo }">
              {{ boss > 0 ? formatarDuracao(boss) : "—" }}
              <PhCheckCircle v-if="bossFixo" :size="20" weight="fill" class="cronometro-visto" />
            </span>
          </div>
        </div>

        <div class="grade-cards">
          <div v-for="(c, chave) in cards" :key="chave" class="cartao-numero" :class="'cartao-' + chave">
            <span class="cartao-rotulo">{{ rotuloDoCartao(chave, c) }}</span>
            <!-- O PLACAR DA SESSÃO: cada lado na sua cor e a proporção como barra
                 (verde sobre vermelho) -- "4 / 0" sozinho fica pelado no cartão. -->
            <template v-if="chave === 'sessao_ok' && c.sucesso !== undefined">
              <span class="cartao-valor numero placar">
                <span class="texto-ok">{{ c.sucesso }}</span>
                <span class="placar-divisor">/</span>
                <span :class="c.falha ? 'texto-falha' : 'placar-zero'">{{ c.falha }}</span>
              </span>
              <span class="barra-taxa barra-placar" :class="{ 'com-runs': c.sucesso + c.falha > 0 }">
                <span :style="{ transform: `scaleX(${c.sucesso + c.falha ? c.sucesso / (c.sucesso + c.falha) : 0})` }"></span>
              </span>
            </template>
            <span v-else class="cartao-valor numero">{{ c.valor }}</span>
            <!-- A taxa como barra também: 93% e 61% são números parecidos no
                 texto e muito diferentes no desenho. -->
            <span v-if="chave === 'taxa_hoje' && porcentoDe(c.valor) !== null" class="barra-taxa">
              <span :style="{ transform: `scaleX(${porcentoDe(c.valor) / 100})` }"></span>
            </span>
          </div>
        </div>

        <h3 class="titulo-bloco titulo-secao">{{ t("titulo_historico_dias") }}</h3>
        <div class="painel painel-historico">
          <table class="tabela tabela-historico">
            <thead>
              <tr>
                <th>{{ t("col_dia") }}</th>
                <th class="ctr">{{ t("col_stat_runs") }}</th>
                <th class="ctr">{{ t("col_sucesso") }}</th>
                <th class="ctr">{{ t("col_falhas") }}</th>
                <th>{{ t("col_tempo_boss") }}</th>
                <th>{{ t("col_tempo_medio") }}</th>
                <th>{{ t("col_tempo_rodando") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="h in historico" :key="h.dia">
                <td class="numero">{{ h.dia }}</td>
                <td class="ctr numero forte">{{ h.runs }}</td>
                <td class="ctr numero texto-ok">{{ h.success }}</td>
                <td class="ctr numero" :class="{ 'texto-falha': h.fail !== '0' }">{{ h.fail }}</td>
                <td class="numero">{{ h.boss }}</td>
                <td class="numero">{{ h.media }}</td>
                <td class="numero forte">{{ h.rodando || "—" }}</td>
              </tr>
              <tr v-if="!historico.length">
                <td colspan="7" class="linha-sem-historico">{{ t("aviso_sem_historico") }}</td>
              </tr>
            </tbody>
          </table>
        </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { PhBackpack, PhCheckCircle, PhClock, PhMapTrifold, PhTimer, PhUser } from "@phosphor-icons/vue";
import { usePywebview } from "../../composables/usePywebview";
import { useI18n } from "../../composables/useI18n";
import { useBot } from "../../composables/useBot";
import { formatarDuracao } from "../../tempo";

const { chamar } = usePywebview();
const { t, semGlifo } = useI18n();
const { estado } = useBot();

// De quanto em quanto o relógio da run anda na tela (o do legado).
const PASSO_DO_RELOGIO_MS = 200;

const personagens = ref([]);
const login = ref("");
const cards = ref({});
const historico = ref([]);

// Cartão com chave `cartao_<chave>` no dicionário sai no idioma da tela; os
// antigos seguem com o rótulo que o backend manda.
function rotuloDoCartao(chave, c) {
  const k = `cartao_${chave}`;
  const x = t(k);
  return x === k ? c.rotulo : x;
}

const semDoisPontos = (texto) => String(texto).replace(/:\s*$/, "");

function porcentoDe(valor) {
  const casou = /^(\d+(?:[.,]\d+)?)%$/.exec(String(valor).trim());
  return casou ? Math.min(100, Number(casou[1].replace(",", "."))) : null;
}

// -- A lista de personagens e os números ---------------------------------------
//
// ASSINATURA DAS OPÇÕES (login|nick|total), como no legado: a lista é relida a
// cada poll de 1,5 s, e se nada mudou não há por que refazer o seletor nem
// recarregar os números -- que apareceriam idênticos.
// `null`, e não "": a lista VAZIA também assina "", e a primeira carga seria
// pulada -- a tela sem personagem ficaria sem números.
let assinatura = null;
let ultimosNumeros = "";

async function carregarPersonagens() {
  const lista = await chamar("personagens_com_runs");
  if (!Array.isArray(lista)) return;
  const sig = lista.map((p) => `${p.login}${p.nick}${p.total}`).join("");
  if (sig === assinatura) return;
  assinatura = sig;
  personagens.value = lista;
  if (!lista.length) {
    // Sem personagem, a tela continua inteira: os números do dia vazio.
    login.value = "";
    carregarNumeros();
    return;
  }
  // Mantém a escolha; senão, o primeiro (o de mais runs).
  if (!lista.some((p) => p.login === login.value)) login.value = lista[0].login;
  else carregarNumeros();
}

async function carregarNumeros() {
  const r = await chamar("stats_conta", login.value);
  if (!r) return;
  const chave = JSON.stringify(r);
  if (chave === ultimosNumeros) return;
  ultimosNumeros = chave;
  cards.value = r.cards || {};
  historico.value = r.historico || [];
  gravadoHoje.value = r.tempo_rodando_hoje || 0;
  sincronizarCronometro();
}

watch(login, () => {
  sincronizarCronometro();
  carregarNumeros();
});

// -- O cronômetro ----------------------------------------------------------------

const cronometroTotal = ref(null); // { base, marcadoEm }
const cronometroBoss = ref(null); // { base, marcadoEm, fixo }
const cronometroPreparo = ref(null); // { base, marcadoEm, fixo }
const cronometroRodando = ref({ base: 0, marcadoEm: 0, fixo: true });
// O tempo rodando GRAVADO de hoje (de `stats_conta`): vale quando a conta não
// está no resumo -- bot parado. Rodando, quem manda é o resumo (gravado + pendente).
const gravadoHoje = ref(0);
let contaNoResumo = false;
const agora = ref(performance.now());
let relogio = null;

// Cronômetro que CONGELA num marco (boss alcançado, preparo feito).
const comMarco = (base, fixo, marco) => (fixo || base > 0 ? { base, marcadoEm: marco, fixo } : null);

function sincronizarCronometro() {
  const conta = (estado.value.contas || []).find((c) => c.login === login.value);
  const runNow = conta ? conta.run_now || 0 : 0;
  const marco = performance.now();
  cronometroTotal.value = runNow > 0 ? { base: runNow, marcadoEm: marco } : null;
  cronometroBoss.value = comMarco(conta ? conta.boss_now || 0 : 0, !!conta?.boss_atingido, marco);
  cronometroPreparo.value = comMarco(conta ? conta.preparo_now || 0 : 0, !!conta?.preparo_feito, marco);
  cronometroRodando.value = conta
    ? { base: conta.rodando_hoje || 0, marcadoEm: marco, fixo: !conta.rodando_ativo }
    : { base: gravadoHoje.value, marcadoEm: marco, fixo: true };
  // A conta SAIU do resumo (bot parado): o gravado em mãos é o da última leitura
  // e pode estar velho -- relê, já com o resto que a parada gravou.
  if (contaNoResumo && !conta) carregarNumeros();
  contaNoResumo = !!conta;
  agora.value = marco;
  const precisa = !!(cronometroTotal.value || cronometroBoss.value || cronometroPreparo.value
                     || rodandoAtivo.value);
  if (precisa && !relogio) relogio = setInterval(() => { agora.value = performance.now(); }, PASSO_DO_RELOGIO_MS);
  if (!precisa && relogio) {
    clearInterval(relogio);
    relogio = null;
  }
}

const total = computed(() => {
  const c = cronometroTotal.value;
  return c ? c.base + (agora.value - c.marcadoEm) / 1000 : 0;
});
const lerMarco = (c) => (!c ? 0 : c.fixo ? c.base : c.base + (agora.value - c.marcadoEm) / 1000);
const bossFixo = computed(() => !!cronometroBoss.value?.fixo);
const boss = computed(() => lerMarco(cronometroBoss.value));
const preparoFixo = computed(() => !!cronometroPreparo.value?.fixo);
const preparo = computed(() => lerMarco(cronometroPreparo.value));
const rodandoAtivo = computed(() => !cronometroRodando.value.fixo);
const rodando = computed(() => lerMarco(cronometroRodando.value));

watch(estado, () => {
  sincronizarCronometro();
  carregarPersonagens();
});

onMounted(() => {
  carregarPersonagens();
  sincronizarCronometro();
});

onBeforeUnmount(() => {
  if (relogio) clearInterval(relogio);
});
</script>

<style>
@layer components {
  .cronometros {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    margin-bottom: 14px;
  }

  .cronometro {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 16px 18px;
  }

  .cronometro + .cronometro {
    border-left: 1px solid var(--fio);
  }

  .cronometro .rotulo-campo svg {
    color: var(--color-faint);
  }

  .cronometro-valor {
    /* Pela BASE: com quatro colunas um rótulo quebra em duas linhas, e o valor
       dele descia em relação aos vizinhos. */
    margin-top: auto;
    display: flex;
    align-items: center;
    gap: 8px;
    font-family: var(--font-titulo);
    font-size: 32px;
    font-weight: 650;
    letter-spacing: -0.02em;
    line-height: 1.1;
    color: var(--color-faint);
  }

  .cronometro-valor.correndo {
    color: var(--ambar-texto);
  }

  .cronometro-valor.alcancado {
    color: var(--color-ok);
  }

  .cronometro-visto {
    animation: selo-acender var(--dur-4) var(--curva-saida);
  }

  .grade-cards {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
    gap: 10px;
    margin-bottom: 20px;
  }

  .cartao-numero {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 12px 14px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-lg);
    background: var(--color-panel);
    box-shadow: var(--brilho-topo);
    transition: transform var(--dur-2) var(--curva-saida), border-color var(--dur-1);
  }

  .cartao-numero:hover {
    transform: translateY(-2px);
    border-color: var(--color-line);
  }

  .cartao-rotulo {
    color: var(--color-faint);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  .cartao-valor {
    font-family: var(--font-titulo);
    font-size: 21px;
    font-weight: 650;
    letter-spacing: -0.01em;
    color: var(--color-ink);
  }

  .cartao-success_hoje .cartao-valor,
  .texto-ok {
    color: var(--color-ok);
  }

  .cartao-fail_hoje .cartao-valor,
  .texto-falha {
    color: var(--color-err);
  }

  :root[data-tema="claro"] .cartao-success_hoje .cartao-valor,
  :root[data-tema="claro"] .texto-ok {
    color: var(--ok-fg);
  }

  :root[data-tema="claro"] .cartao-fail_hoje .cartao-valor,
  :root[data-tema="claro"] .texto-falha {
    color: #b91c1c;
  }

  /* A barra cresce da esquerda (`scaleX`, compositor) quando o valor muda. */
  .barra-taxa {
    height: 4px;
    margin-top: 4px;
    overflow: hidden;
    border-radius: var(--raio-pilula);
    background: var(--realce-forte);
  }

  .barra-taxa > span {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: var(--color-ok);
    transform-origin: 0 50%;
    transition: transform var(--dur-4) var(--curva-saida);
  }

  .placar {
    display: flex;
    align-items: baseline;
    gap: 6px;
  }

  .placar-divisor {
    color: var(--color-faint);
    font-weight: 400;
  }

  .placar-zero {
    color: var(--color-faint);
  }

  /* Com runs, o fundo vermelho é a fatia das falhas; sem runs, trilho neutro. */
  .barra-placar.com-runs {
    background: var(--color-err);
  }

  .titulo-secao {
    margin: 0 0 10px 2px;
  }

  .painel-historico {
    overflow: hidden;
  }

  .tabela-historico th {
    background: var(--color-panel2);
  }

  .tabela-historico td {
    padding-top: 9px;
    padding-bottom: 9px;
  }

  .tabela-historico tbody tr:last-child td {
    border-bottom: 0;
  }

  .tabela-historico .forte {
    font-weight: 700;
  }

  .linha-sem-historico {
    padding: 18px 12px !important;
    color: var(--color-faint);
    text-align: center;
  }
}
</style>
