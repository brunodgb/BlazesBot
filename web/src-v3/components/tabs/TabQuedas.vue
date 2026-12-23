<template>
  <section class="tela">
    <header class="cabecalho-tela">
      <div>
        <h2 class="titulo-tela">{{ cfg.titulo() }}</h2>
        <p class="subtitulo-tela">
          {{ cfg.aviso() }} <b class="numero">{{ dias }}</b> {{ t("aviso_quedas_p2") }}
        </p>
      </div>
      <div class="acoes-tela">
        <!-- "Todas as contas" é a primeira e o padrão: a pergunta real é "o que
             aconteceu essa noite", e ela atravessa contas. -->
        <label class="seletor-com-icone">
          <PhUser :size="14" class="seletor-com-icone-icone" aria-hidden="true" />
          <select v-model="conta" class="entrada" :aria-label="semDoisPontos(t('campo_conta'))">
            <option value="">{{ t("opt_todas_as_contas") }}</option>
            <option v-for="c in contasLista" :key="c" :value="c">{{ c }}</option>
          </select>
        </label>
        <button type="button" class="botao botao-secundario" :title="t('btn_copiar_quedas_title')"
                @click="copiarRelatorio">
          <PhCopy :size="15" />{{ t("btn_copiar_quedas") }}
        </button>
        <button type="button" class="botao botao-secundario" @click="cfg.pasta()">
          <PhFolderOpen :size="15" />{{ t("btn_abrir_pasta_quedas") }}
        </button>
      </div>
    </header>

    <div class="rolagem-tela scroll-thin">
      <div v-if="carregado && !quedas.length" class="vazio-tela">
        <span class="vazio-icone vazio-icone-ok"><PhShieldCheck :size="28" weight="duotone" /></span>
        <p>{{ cfg.vazio(dias) }}</p>
      </div>

      <!-- A LINHA DO TEMPO. A hierarquia é a do legado, e é deliberada: a frase
           do que aconteceu vem maior que o resto, porque é a única que o
           usuário leigo precisa ler. Coordenada, run e relogin ficam menores --
           estão lá para quem for mandar o relatório. -->
      <ol v-else class="linha-do-tempo">
        <li v-for="(q, i) in quedas" :key="(q.quando || i) + ':' + (q.conta || '')" class="queda">
          <span class="queda-marca" aria-hidden="true"><component :is="cfg.marca" :size="12" weight="fill" /></span>
          <div class="queda-cartao">
            <div class="queda-texto">
              <div class="queda-topo">
                <span class="queda-quando">{{ q.quando_texto || "" }}</span>
                <!-- Separador DE TEXTO, e não só o `gap` do CSS: sem ele a hora e a
                     conta saíam coladas no texto lido ("05:09:20conta") -- é o que
                     um leitor de tela e o copiar entregam. -->
                <span class="queda-separador">—</span>
                <span class="queda-conta">
                  {{ t("rotulo_conta_minusculo") }} <b>{{ q.conta || "?" }}</b><template v-if="q.personagem"> ({{ q.personagem }})</template>
                </span>
              </div>
              <p class="queda-motivo">{{ (q.motivo_texto || "") + "." }}</p>
              <p class="queda-fazendo">{{ (q.fazendo_texto || "") + (q.onde_texto ? `, em ${q.onde_texto}` : "") + "." }}</p>
              <p v-if="textoTecnico(q)" class="queda-tecnico">{{ textoTecnico(q) }}</p>
              <!-- A ÚLTIMA LINHA: quando voltou e para fazer o quê. Sem ela, a
                   conta não voltou (ou o bot foi fechado antes). -->
              <p v-if="q.voltou_texto" class="queda-voltou">
                <PhArrowCounterClockwise :size="13" weight="bold" />{{ q.voltou_texto + "." }}
              </p>
            </div>
            <!-- Sem print, sem imagem -- nada de explicação técnica no lugar.
                 Na queda, o print só existe quando o jogo perdeu a conexão (nos
                 outros casos a janela já tinha morrido); na morte, quase sempre. -->
            <button v-if="q.print_mini" type="button" class="queda-miniatura"
                    :aria-label="cfg.lupa()" @click="abrirPrint(q.print)">
              <img :src="q.print_mini" :alt="cfg.lupa()" />
              <span class="queda-lupa" aria-hidden="true"><PhMagnifyingGlassPlus :size="16" weight="bold" /></span>
            </button>
          </div>
        </li>
      </ol>
    </div>

    <!-- A LUPA: o print grande por cima de tudo. Clique em qualquer lugar (ou
         Esc) fecha -- é só leitura, não há nada a perder. -->
    <Transition name="veu">
      <div v-if="printGrande" class="lupa-vue" role="dialog" aria-modal="true"
           :aria-label="cfg.lupa()" @click="printGrande = ''">
        <Transition name="dialogo" appear>
          <img :src="printGrande" :alt="cfg.lupa()" />
        </Transition>
      </div>
    </Transition>
  </section>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import {
  PhArrowCounterClockwise,
  PhCopy,
  PhFolderOpen,
  PhLightning,
  PhMagnifyingGlassPlus,
  PhShieldCheck,
  PhSkull,
  PhUser,
} from "@phosphor-icons/vue";
import { usePywebview } from "../../composables/usePywebview";
import { useI18n } from "../../composables/useI18n";
import { useToast } from "../../composables/useToast";
import { copiarTexto } from "../../copiar";

// UMA TELA, DOIS HISTÓRICOS: quedas e mortes têm o mesmo cartão, e o Python
// (`core/quedas.py`, `core/mortes.py`) entrega os mesmos campos. Só muda de onde
// os dados vêm, os textos do cabeçalho e o ícone da marca.
const props = defineProps({ tipo: { type: String, default: "quedas" } });
const { chamar } = usePywebview();
const { t } = useI18n();
const CONFIGS = {
  quedas: {
    // `chamar("...")` LITERAL: é o que `tests/test_a_ponte_web_expoe_tudo.py` lê.
    listar: (c) => chamar("historico_de_quedas", c),
    copiar: (c) => chamar("copiar_relatorio_de_quedas", c),
    print: (n) => chamar("print_da_queda", n),
    pasta: () => chamar("abrir_pasta_de_quedas"),
    // `t("...")` LITERAL pelo mesmo motivo: `tests/test_vue_chaves_de_traducao.py`.
    titulo: () => t("nav_quedas"),
    aviso: () => t("aviso_quedas_p1"),
    vazio: (dias) => t("aviso_sem_quedas", { dias }),
    lupa: () => t("lupa_print_alt"),
    marca: PhLightning,
  },
  mortes: {
    listar: (c) => chamar("historico_de_mortes", c),
    copiar: (c) => chamar("copiar_relatorio_de_mortes", c),
    print: (n) => chamar("print_da_morte", n),
    pasta: () => chamar("abrir_pasta_de_mortes"),
    titulo: () => t("nav_mortes"),
    aviso: () => t("aviso_mortes_p1"),
    vazio: (dias) => t("aviso_sem_mortes", { dias }),
    lupa: () => t("lupa_print_morte_alt"),
    marca: PhSkull,
  },
};
const cfg = CONFIGS[props.tipo] || CONFIGS.quedas;
const { toast } = useToast();

const conta = ref("");
const contasLista = ref([]);
const quedas = ref([]);
const dias = ref(3);
const carregado = ref(false);
const printGrande = ref("");

const semDoisPontos = (texto) => String(texto).replace(/:\s*$/, "");

// NÃO entra no poll de 1,5 s, e isso é decisão do legado: cada carregamento
// traz as miniaturas embutidas (o WebView2 recusa <img> de arquivo local em
// file://), e queda é evento raro -- recarregar isso a cada poll seria
// megabytes por minuto para mostrar a mesma lista. Carrega ao ABRIR a aba e ao
// trocar a conta.
async function carregarQuedas() {
  const dados = await cfg.listar(conta.value || "");
  if (!dados) return;
  const lista = dados.contas || [];
  contasLista.value = lista;
  // A conta escolhida que sumiu da lista volta para "todas".
  if (conta.value && !lista.includes(conta.value)) conta.value = "";
  quedas.value = dados.quedas || [];
  dias.value = dados.dias || 3;
  carregado.value = true;
}

// `rodando_texto` já vem pronto do Python (`core/quedas.py`), em PT-BR --
// mesma pendência do catálogo de log (ver docs/SKILLS.md).
function textoTecnico(q) {
  const partes = [];
  if (q.run) partes.push(`run ${q.run}`);
  if (q.rodando_texto) partes.push(t("queda_rodando_ha", { tempo: q.rodando_texto }));
  if (q.relogin) partes.push(t("queda_religou", { n: q.relogin }));
  return partes.join(" · ");
}

async function abrirPrint(nome) {
  const r = await cfg.print(nome);
  if (!r || !r.imagem) {
    toast(t("erro_abrir_print"), "erro");
    return;
  }
  printGrande.value = r.imagem;
}

async function copiarRelatorio() {
  const r = await cfg.copiar(conta.value || "");
  if (!r || !r.texto) {
    toast(t("erro_nada_para_copiar"), "erro");
    return;
  }
  const ok = await copiarTexto(r.texto);
  toast(ok ? t("msg_relatorio_copiado") : t("erro_copiar"), ok ? "ok" : "erro");
}

function aoTeclar(e) {
  if (e.key === "Escape" && printGrande.value) printGrande.value = "";
}

watch(conta, carregarQuedas);
onMounted(() => {
  carregarQuedas();
  document.addEventListener("keydown", aoTeclar);
});
onBeforeUnmount(() => document.removeEventListener("keydown", aoTeclar));
</script>

<style>
@layer components {
  .vazio-icone-ok {
    background: rgb(143 196 106 / 0.14);
    color: var(--color-ok);
  }

  .linha-do-tempo {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin: 0;
    padding: 0 0 8px 26px;
    list-style: none;
  }

  /* O trilho da linha do tempo: um fio que liga as quedas de cima a baixo. */
  .linha-do-tempo::before {
    content: "";
    position: absolute;
    top: 14px;
    bottom: 14px;
    left: 9px;
    width: 2px;
    border-radius: 2px;
    background: linear-gradient(to bottom, rgb(239 68 68 / 0.45), var(--fio));
  }

  .queda {
    position: relative;
  }

  .queda-marca {
    position: absolute;
    top: 14px;
    left: -26px;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border: 2px solid var(--color-surface);
    border-radius: 50%;
    background: var(--color-err);
    color: #fff;
  }

  .queda-cartao {
    display: flex;
    gap: 14px;
    padding: 12px 14px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-lg);
    background: var(--color-panel);
    box-shadow: var(--brilho-topo);
    transition: border-color var(--dur-1);
  }

  .queda-cartao:hover {
    border-color: var(--color-line);
  }

  .queda-texto {
    flex: 1;
    min-width: 0;
    user-select: text;
  }

  .queda-topo {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 4px 10px;
  }

  .queda-quando {
    color: var(--ambar-texto);
    font-size: 12px;
    font-weight: 700;
  }

  .queda-conta {
    color: var(--color-dim);
    font-size: 12px;
  }

  .queda-separador {
    color: var(--color-faint);
    font-size: 12px;
  }

  .queda-conta b {
    color: var(--color-ink);
  }

  .queda-motivo {
    margin: 4px 0 0;
    color: var(--color-ink);
    font-size: 14px;
    font-weight: 650;
  }

  .queda-fazendo {
    margin: 2px 0 0;
    color: var(--color-dim);
    font-size: 12.5px;
  }

  .queda-tecnico {
    display: inline-block;
    margin: 8px 0 0;
    padding: 3px 8px;
    border-radius: var(--raio-sm);
    background: var(--realce);
    color: var(--color-faint);
    font-family: var(--font-mono);
    font-size: 11px;
  }

  /* O RETORNO, verde: é a boa notícia do cartão, e fecha a história dele. */
  .queda-voltou {
    display: flex;
    align-items: center;
    gap: 6px;
    margin: 8px 0 0;
    color: var(--color-ok);
    font-size: 12px;
    font-weight: 600;
  }

  /* A miniatura: `zoom-in` é a única dica de que dá para ampliar -- e a lupa
     aparece por cima no hover, junto com uma erguida leve. */
  .queda-miniatura {
    position: relative;
    flex-shrink: 0;
    width: 168px;
    align-self: flex-start;
    overflow: hidden;
    border: 1px solid var(--color-line);
    border-radius: var(--raio-md);
    cursor: zoom-in;
    transition: transform var(--dur-2) var(--curva-saida), border-color var(--dur-1);
  }

  .queda-miniatura img {
    display: block;
    width: 100%;
  }

  .queda-miniatura:hover {
    transform: translateY(-2px);
    border-color: var(--color-accent);
  }

  .queda-lupa {
    position: absolute;
    right: 6px;
    bottom: 6px;
    display: flex;
    padding: 5px;
    border-radius: var(--raio-pilula);
    background: rgb(12 4 3 / 0.7);
    color: #fff;
    opacity: 0;
    transform: scale(0.85);
    transition: opacity var(--dur-1), transform var(--dur-2) var(--curva-saida);
  }

  .queda-miniatura:hover .queda-lupa {
    opacity: 1;
    transform: none;
  }

  .lupa-vue {
    position: fixed;
    inset: 0;
    z-index: 250;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 28px;
    background: rgb(8 3 2 / 0.86);
    cursor: zoom-out;
  }

  .lupa-vue img {
    max-width: 100%;
    max-height: 100%;
    border: 1px solid var(--color-line);
    border-radius: var(--raio-lg);
    box-shadow: var(--sombra-4);
  }
}
</style>
