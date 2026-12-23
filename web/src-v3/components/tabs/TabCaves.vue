<template>
  <section class="tela">
    <header class="cabecalho-tela">
      <div>
        <h2 class="titulo-tela">{{ t("entrar_titulo") }}</h2>
        <p class="subtitulo-tela numero">
          {{ t("entrar_resumo", { abertos, total: personagens.length, marcados: marcados.length }) }}
        </p>
      </div>
      <div class="acoes-tela">
        <!-- O QUE FALTA para o Entrar acender: botão apagado sozinho não diz. -->
        <span v-if="oQueFalta" class="falta-entrar">{{ oQueFalta }}</span>
        <button v-if="rodando" type="button" class="botao botao-perigo botao-destaque" @click="parar">
          <PhStop :size="15" weight="fill" />{{ t("btn_parar_entrada") }}
        </button>
        <button v-else type="button" class="botao botao-primario botao-destaque"
                :disabled="!podeEntrar" @click="entrar">
          <PhDoorOpen :size="15" weight="bold" />{{ t("btn_entrar_na_cave") }}
        </button>
      </div>
    </header>

    <div class="rolagem-tela scroll-thin">
      <p class="dica-entrar">{{ t("entrar_dica") }}</p>

      <!-- ESQUERDA: os personagens, TODOS, nos grupos e na ordem da aba Contas, em
           linhas baixas e duas colunas (a ALTURA é o que falta: 20 contas sem rolar).
           DIREITA: as caves, também sem rolar. -->
      <div class="colunas-entrar">
        <div class="painel coluna-entrar">
          <p v-if="!personagens.length" class="dica-entrar">{{ t("entrar_sem_personagens") }}</p>
          <div class="fluxo-grupos">
            <section v-for="g in grupos" :key="g.chave" class="grupo-entrar">
              <button v-if="g.titulo" type="button" class="cabeca-grupo-entrar"
                      :disabled="rodando" @click="alternarGrupo(g)">
                <span>{{ g.titulo }}</span>
                <span class="numero">{{ g.itens.length }}</span>
              </button>
              <label v-for="p in g.itens" :key="p.uid" class="linha-personagem"
                     :class="{ 'personagem-fechado': !p.aberto }">
                <input v-model="marcados" type="checkbox" class="caixa" :value="p.uid"
                       :disabled="rodando || !p.aberto" />
                <span class="ponto-personagem" :class="'ponto-' + situacao(p)" aria-hidden="true"></span>
                <img v-if="p.retrato" :src="p.retrato" alt="" class="retrato-personagem" />
                <span v-else class="retrato-personagem retrato-vazio" aria-hidden="true"></span>
                <span class="nick-personagem">{{ p.nick || "—" }}</span>
                <span class="sub-personagem">{{ p.classe }}</span>
                <span class="funcao-personagem">{{ (p.funcao || "").toUpperCase() }}</span>
                <!-- Quem não entrou mostra o MOTIVO no lugar do mapa: ele só aparecia no balão. -->
                <span class="onde-personagem" :class="{ 'motivo-da-falha': motivoDaFalha(p) }"
                      :title="motivoDaFalha(p) || locais[p.uid]">{{ motivoDaFalha(p) || (p.aberto ? locais[p.uid] : "") }}</span>
                <span v-if="!motivoDaFalha(p)" class="status-personagem" :class="statusDe(p).classe" :title="statusDe(p).dica">
                  {{ statusDe(p).texto }}
                </span>
              </label>
            </section>
          </div>
        </div>

        <div class="painel coluna-entrar">
          <span class="rotulo-campo">{{ t("entrar_campo_cave") }}</span>
          <div class="lista-caves scroll-thin" role="radiogroup">
            <button v-for="c in caves" :key="c.id" type="button" role="radio"
                    class="item-cave" :class="{ ativo: caveId === c.id }"
                    :aria-checked="caveId === c.id" :disabled="rodando"
                    :title="c.npc" @click="caveId = c.id">
              <span class="nome-cave">{{ c.nome }}</span>
              <span class="npc-cave">{{ c.npc }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script>
import { ref } from "vue";

// O ESTADO MORA NO MÓDULO, não no componente: a aba é desmontada ao trocar de
// seção (`v-if` no App), e a seleção e a entrada em andamento não podem se perder
// por sair da tela e voltar. Só se perdem ao fechar o bot (e a entrada, no backend).
const caves = ref([]);
const personagens = ref([]);
const caveId = ref(null);
const marcados = ref([]);
const rodando = ref(false);
const estados = ref({});
const locais = ref({});
</script>

<script setup>
import { computed, onBeforeUnmount, onMounted } from "vue";
import { PhDoorOpen, PhStop } from "@phosphor-icons/vue";
import { useBot } from "../../composables/useBot";
import { useI18n } from "../../composables/useI18n";
import { usePywebview } from "../../composables/usePywebview";
import { useConfirmar } from "../../composables/useConfirmar";

const { estado } = useBot();
const { t } = useI18n();
const { chamar } = usePywebview();
const { deuCerto } = useConfirmar();

const POLL_MS = 700;
const POLL_LOCAL_MS = 4000;

let timer = null;
let timerLocal = null;
let lendoLocais = false;

const abertos = computed(() => personagens.value.filter((p) => p.aberto).length);
const podeEntrar = computed(() => caveId.value !== null && marcados.value.length > 0);
const oQueFalta = computed(() => {
  if (rodando.value || podeEntrar.value || !personagens.value.length) return "";
  if (!abertos.value) return t("entrar_falta_jogo");
  return marcados.value.length ? t("entrar_falta_cave") : t("entrar_falta_personagem");
});

// Os GRUPOS saem como na aba Contas: a ordem da lista, um cabeçalho a cada troca
// de grupo, e o "sem grupo" só ganha cabeçalho depois de já ter havido um grupo.
const grupos = computed(() => {
  const saida = [];
  let atual = null;
  let jaTeveGrupo = false;
  for (const p of personagens.value) {
    const nome = p.grupo || "";
    if (!atual || atual.nome !== nome) {
      atual = {
        chave: `${saida.length}:${nome}`,
        nome,
        titulo: nome || (jaTeveGrupo ? t("rotulo_sem_grupo") : ""),
        itens: [],
      };
      saida.push(atual);
      if (nome) jaTeveGrupo = true;
    }
    atual.itens.push(p);
  }
  return saida;
});

const noBot = computed(() => new Map((estado.value.contas || []).map((c) => [c.uid, c])));

// A bolinha: verde = o bot a tem no ar; âmbar = parada/problema/relogando; apagada = sem bot.
function situacao(p) {
  const c = noBot.value.get(p.uid);
  if (!c) return "fora";
  return c.parada || c.problema || c.relogando || !c.conectada ? "atencao" : "ok";
}

// A última coluna: o andamento da entrada, ou "jogo fechado" para quem não dá para mandar.
function statusDe(p) {
  if (!p.aberto) return { texto: t("entrar_jogo_fechado"), classe: "", dica: "" };
  const e = estados.value[p.uid];
  if (!e) return { texto: "", classe: "", dica: "" };
  return { texto: rotuloDoEstado(e.estado), classe: "estado-" + e.estado, dica: e.msg };
}

function motivoDaFalha(p) {
  const e = p.aberto ? estados.value[p.uid] : null;
  return e && e.estado === "falhou" ? e.msg : "";
}

function rotuloDoEstado(est) {
  if (est === "dentro") return t("entrar_estado_dentro");
  if (est === "parado") return t("entrar_estado_parado");
  if (est === "falhou") return t("entrar_estado_falhou");
  return t("entrar_estado_entrando");
}

// Clicar no cabeçalho marca (ou desmarca) o grupo todo: só os com o jogo aberto.
function alternarGrupo(g) {
  const uids = g.itens.filter((p) => p.aberto).map((p) => p.uid);
  const todos = uids.every((u) => marcados.value.includes(u));
  marcados.value = todos
    ? marcados.value.filter((u) => !uids.includes(u))
    : [...new Set([...marcados.value, ...uids])];
}

async function carregar() {
  const dados = await chamar("opcoes_de_entrada");
  if (!dados) return;
  caves.value = dados.caves;
  personagens.value = dados.personagens;
  if (caveId.value === null && dados.caves.length) caveId.value = dados.caves[0].id;
  // Só os com o jogo aberto podem ficar marcados.
  const abertosAgora = new Set(dados.personagens.filter((p) => p.aberto).map((p) => p.uid));
  marcados.value = marcados.value.filter((uid) => abertosAgora.has(uid));
}

async function atualizar() {
  const a = await chamar("andamento_da_entrada");
  if (!a) return;
  // Entrada em andamento (ou a última): a tela mostra a MESMA seleção e cave dela.
  if (a.rodando && a.cave_id !== null) {
    caveId.value = a.cave_id;
    marcados.value = a.uids;
  }
  rodando.value = a.rodando;
  estados.value = a.estados;
}

// Onde cada um está, pelo jogo. Uma leitura por vez: se o cliente demora, não empilha.
async function atualizarLocais() {
  if (lendoLocais) return;
  lendoLocais = true;
  try {
    const l = await chamar("locais_dos_personagens");
    if (l) locais.value = l;
  } finally {
    lendoLocais = false;
  }
}

async function entrar() {
  const r = await chamar("entrar_em_cave", caveId.value, marcados.value);
  if (!deuCerto(r, t("erro_entrar_na_cave"))) return;
  await atualizar();
}

async function parar() {
  deuCerto(await chamar("parar_entrada"), t("erro_parar_entrada"));
  await atualizar();
}

onMounted(async () => {
  await carregar();
  await atualizar();
  atualizarLocais();
  timer = setInterval(atualizar, POLL_MS);
  timerLocal = setInterval(atualizarLocais, POLL_LOCAL_MS);
});
onBeforeUnmount(() => {
  clearInterval(timer);
  clearInterval(timerLocal);
});
</script>

<style>
@layer components {
  .dica-entrar {
    margin: 0 0 10px;
    font-size: 12px;
    line-height: 1.5;
    color: var(--color-dim);
  }

  /* Ocupa também a coluna do estado: sozinha, a do lugar cortava a frase. */
  .onde-personagem.motivo-da-falha {
    grid-column: span 2;
    color: var(--color-err);
  }

  :root[data-tema="claro"] .onde-personagem.motivo-da-falha {
    color: #b91c1c;
  }

  .falta-entrar {
    align-self: center;
    font-size: 12px;
    color: var(--color-dim);
  }

  .colunas-entrar {
    display: grid;
    grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
    gap: 12px;
    align-items: start;
  }

  .coluna-entrar {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 10px 12px;
  }

  /* UMA COLUNA, a linha inteira para cada personagem; linhas baixas (24 px) para
     20 contas caberem sem rolar. As colunas da linha são fixas: tudo alinha. */
  .grupo-entrar {
    margin-bottom: 6px;
  }

  .cabeca-grupo-entrar {
    display: flex;
    width: 100%;
    align-items: center;
    justify-content: space-between;
    padding: 2px 6px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--color-faint);
    cursor: pointer;
  }

  .cabeca-grupo-entrar:hover:not(:disabled) {
    color: var(--color-ink);
  }

  .linha-personagem {
    display: grid;
    grid-template-columns: 16px 6px 20px minmax(110px, 1.2fr) 86px 56px minmax(0, 2fr) minmax(90px, auto);
    align-items: center;
    gap: 10px;
    height: 24px;
    padding: 0 6px;
    border-radius: var(--raio-md);
    font-size: 12px;
    cursor: pointer;
  }

  .linha-personagem:hover {
    background: var(--realce);
  }

  .ponto-personagem {
    width: 6px;
    height: 6px;
    flex-shrink: 0;
    border-radius: 50%;
    background: var(--color-faint);
    opacity: 0.4;
  }

  .ponto-ok {
    background: var(--color-ok);
    opacity: 1;
  }

  .ponto-atencao {
    background: #e0a84c;
    opacity: 1;
  }

  /* A fotinho em miniatura: cabe na linha de 24 px sem aumentá-la. */
  .retrato-personagem {
    width: 20px;
    height: 20px;
    flex-shrink: 0;
    border-radius: 4px;
    object-fit: cover;
  }

  .retrato-vazio {
    background: var(--realce);
  }

  .personagem-fechado .retrato-personagem {
    opacity: 0.45;
  }

  .nick-personagem {
    overflow: hidden;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .personagem-fechado .nick-personagem {
    color: var(--color-faint);
  }

  .sub-personagem,
  .funcao-personagem {
    flex-shrink: 0;
    font-size: 10.5px;
    color: var(--color-faint);
  }

  .funcao-personagem {
    font-weight: 700;
    letter-spacing: 0.04em;
  }

  .onde-personagem {
    min-width: 0;
    overflow: hidden;
    font-size: 11px;
    text-align: left;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: var(--color-faint);
  }

  .status-personagem {
    min-width: 90px;
    font-size: 11px;
    text-align: right;
    color: var(--color-faint);
  }

  .estado-dentro {
    color: var(--color-ok);
  }

  .estado-falhou {
    color: var(--color-err);
  }

  /* As caves numa coluna só, como a lista do Raaski; rolar aqui não atrapalha. */
  .lista-caves {
    display: flex;
    flex-direction: column;
    gap: 2px;
    max-height: calc(100vh - 230px);
    overflow-y: auto;
  }

  .item-cave {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-shrink: 0;
    height: 26px;
    padding: 0 8px;
    overflow: hidden;
    border-radius: var(--raio-md);
    color: var(--color-dim);
    font-size: 11.5px;
    font-weight: 600;
    text-align: left;
    text-overflow: ellipsis;
    white-space: nowrap;
    cursor: pointer;
    transition: color var(--dur-1), background-color var(--dur-1);
  }

  .npc-cave {
    overflow: hidden;
    font-size: 10.5px;
    font-weight: 500;
    text-overflow: ellipsis;
    color: var(--color-faint);
  }

  .item-cave:hover:not(.ativo):not(:disabled) {
    background: var(--realce);
    color: var(--color-ink);
  }

  .item-cave.ativo {
    background: var(--color-accentsoft);
    color: var(--accent2-fg);
  }

  .item-cave:disabled:not(.ativo) {
    opacity: 0.5;
    cursor: default;
  }
}
</style>
