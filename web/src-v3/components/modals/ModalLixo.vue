<template>
  <!-- NADA FECHA ESTA JANELA além de Salvar e Cancelar: sem Esc, sem X e sem
       clique no fundo. Pedido do usuário em 18/09/2026, e o motivo é concreto
       -- fechar sem querer depois de marcar trinta itens perde os trinta.
       Cancelar com alteração pendente pergunta antes. -->
  <Transition name="veu">
    <div v-if="visivel" class="veu-lixo">
      <Transition name="dialogo" appear>
        <div ref="janela" class="janela-lixo janela-lixo-vue" :class="{ 'janela-lixo-dado': dado }"
             role="dialog" aria-modal="true"
             aria-labelledby="titulo-lixo" @keydown="(e) => prenderFoco(e, janela)">
          <header class="lixo-cabecalho">
            <div>
              <div id="titulo-lixo" class="lixo-titulo">{{ dado ? t("lixo_titulo_pcp") : t("lixo_titulo") }}</div>
              <div class="lixo-sub">{{ subtitulo }}</div>
            </div>
            <!-- O VAZIO PRECISA DIZER O QUE SIGNIFICA: ele é o estado normal de
                 conta recém-configurada, e "0 selecionados" não conta que nada
                 será apagado. -->
            <div class="lixo-contador" :class="{ 'com-marcados': marcados }">
              {{ marcados
                ? `${itens.length} ${t("lixo_itens")} · ${marcados} ${dado ? t("lixo_para_dado") : t("lixo_para_apagar")}${marcadosCorreio ? ` · ${marcadosCorreio} ${t("lixo_para_correio")}` : ""}`
                : `${itens.length} ${t("lixo_itens")} · ${dado ? t("lixo_nenhum_dado") : t("lixo_nenhum_selecionado")}` }}
            </div>
          </header>

          <div class="lixo-barra">
            <label class="lixo-busca">
              <PhMagnifyingGlass :size="15" class="lixo-busca-icone" aria-hidden="true" />
              <input
                ref="campoBusca"
                v-model="busca"
                type="search"
                class="entrada"
                spellcheck="false"
                :placeholder="t('ph_lixo_busca')"
                :title="t('ph_lixo_busca_title')"
              />
            </label>
            <!-- Segmentado: três estados excludentes, um só visível como escolhido. -->
            <div class="lixo-filtros" role="group">
              <button
                v-for="f in FILTROS"
                :key="f.id"
                type="button"
                :class="{ ativo: filtro === f.id }"
                :aria-pressed="filtro === f.id"
                @click="filtro = f.id"
              >
                {{ t(dado ? f.rotuloDado : f.rotulo) }}
              </button>
            </div>
            <!-- O ESCOPO VAI ESCRITO NO BOTÃO: com 208 itens e um filtro ligado,
                 "todos" seria a armadilha -- o usuário vê catorze e o botão mexe
                 em duzentos. -->
            <button type="button" class="botao botao-sm botao-secundario" :disabled="!visiveis.length"
                    @click="marcarVisiveis(true)">
              {{ dado ? t("btn_lixo_dado") : t("btn_lixo_apagar") }} ({{ visiveis.length }})
            </button>
            <button type="button" class="botao botao-sm botao-secundario" :disabled="!visiveis.length"
                    @click="marcarVisiveis(false)">
              {{ dado ? t("btn_lixo_abandonar") : t("btn_lixo_manter") }} ({{ visiveis.length }})
            </button>
          </div>

          <!-- AS CORES QUE APAGAM (12/12/2026): a imagem escolhe o item, a cor só
               restringe. Só nas listas que apagam; no Dado do PCP não existe. -->
          <div v-if="!dado" class="lixo-cores" role="group" :aria-label="t('lixo_cores_rotulo')"
               :title="t('lixo_cores_title')">
            <span class="lixo-cores-rotulo">{{ t("lixo_cores_rotulo") }}</span>
            <button
              v-for="c in CORES"
              :key="c.id"
              type="button"
              class="lixo-cor"
              :class="[c.classe, { ligada: cores.has(c.id) }]"
              :aria-pressed="cores.has(c.id)"
              @click="alternarCor(c.id)"
            >
              <span class="lixo-cor-ponto" aria-hidden="true"></span>{{ t(c.rotulo) }}
            </button>
            <span class="lixo-nota">{{ t("lixo_cores_dourado") }}</span>
          </div>

          <div class="lixo-grade scroll-thin">
            <!-- SÓ O NOME DO ITEM no cartão (pedido do usuário, 18/09/2026): o
                 nome do arquivo fica no `title`, e a busca continua casando com
                 ele. SELO SÓ NO MARCADO: o normal são os duzentos que ficam, e
                 um selo em cada um viraria mural. -->
            <!-- CÉLULA: o botão do Correio é IRMÃO do cartão (botão dentro de botão
                 não é HTML válido) e só existe no item de Dado, na lista do PCP. -->
            <div v-for="item in visiveis" :key="item.arquivo" class="lixo-celula">
              <button
                type="button"
                class="lixo-card"
                :class="{ apaga: apagaveis.has(item.arquivo) }"
                :title="item.nome_jogo ? `${item.rotulo} (${item.arquivo})` : item.arquivo"
                :aria-pressed="apagaveis.has(item.arquivo)"
                @click="alternar(item)"
              >
                <span class="lixo-thumb-caixa">
                  <img class="lixo-thumb" :src="item.imagem" :alt="item.rotulo" />
                </span>
                <span class="lixo-nome">{{ item.nome_jogo || item.rotulo }}</span>
                <span v-if="apagaveis.has(item.arquivo)" class="lixo-selo">{{ dado ? t("selo_lixo_dado") : t("selo_lixo_apaga") }}</span>
              </button>
              <button
                v-if="dado && apagaveis.has(item.arquivo)"
                type="button"
                class="lixo-correio"
                :class="{ ligado: correio.has(item.arquivo), travado: correioIndisponivel.has(item.arquivo) }"
                :disabled="correioIndisponivel.has(item.arquivo)"
                :title="t(correioIndisponivel.has(item.arquivo) ? 'btn_lixo_correio_travado' : 'btn_lixo_correio_title')"
                :aria-label="t(correioIndisponivel.has(item.arquivo) ? 'btn_lixo_correio_travado' : 'btn_lixo_correio_title')"
                :aria-pressed="correio.has(item.arquivo)"
                @click="alternarCorreio(item)"
              >
                <PhEnvelopeSimple :size="13" weight="bold" />
              </button>
            </div>
            <div v-if="!visiveis.length" class="lixo-vazio">{{ t("lixo_nada_no_filtro") }}</div>
          </div>

          <footer class="lixo-rodape">
            <div class="flex items-center gap-2">
              <button type="button" class="botao botao-sm botao-fantasma" @click="exportar">
                <PhExport :size="14" />{{ t("btn_lixo_exportar") }}
              </button>
              <button type="button" class="botao botao-sm botao-fantasma" @click="importar">
                <PhDownloadSimple :size="14" />{{ t("btn_lixo_importar") }}
              </button>
              <span class="lixo-nota">{{ nota }}</span>
            </div>
            <div class="flex gap-2">
              <button type="button" class="botao botao-secundario" @click="cancelar">
                {{ t("btn_cancelar") }}
              </button>
              <button type="button" class="botao botao-primario" :class="{ 'botao-destaque': sujo }"
                      @click="salvar">
                {{ t("btn_salvar") }}
              </button>
            </div>
          </footer>
        </div>
      </Transition>
    </div>
  </Transition>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import { PhDownloadSimple, PhEnvelopeSimple, PhExport, PhMagnifyingGlass } from "@phosphor-icons/vue";
import { useI18n } from "../../composables/useI18n";
import { useLixo } from "../../composables/useLixo";
import { lembrarFoco, prenderFoco } from "../../foco";

const { t } = useI18n();
const {
  visivel, lista, itens, apagaveis, correio, correioIndisponivel, cores, marcadosCorreio, orfaos, filtro, busca,
  visiveis, marcados, sujo, alternar, alternarCorreio, alternarCor, marcarVisiveis, salvar, cancelar, exportar,
  importar,
} = useLixo();

// A 3ª lista é o DADO do PCP: a mesma janela, com outro sentido -- marcado ROLA o
// dado, o resto é abandonado (nada é apagado). Só os textos e as cores mudam.
const dado = computed(() => lista.value === "pcp");
const subtitulo = computed(() => {
  if (lista.value === "hh") return t("lixo_sub_hh");
  return dado.value ? t("lixo_sub_pcp") : t("lixo_sub_app");
});

// A janela abre COM O CURSOR NA BUSCA: com duzentos e tantos itens, a primeira
// coisa que se faz é procurar -- e o foco precisa sair do editor que ficou
// atrás. Ao fechar, ele volta ao "Escolher os itens" de onde veio.
const janela = ref(null);
const campoBusca = ref(null);
let devolverFoco = null;
watch(visivel, async (aberta) => {
  if (!aberta) {
    devolverFoco?.();
    devolverFoco = null;
    return;
  }
  devolverFoco = lembrarFoco();
  await nextTick();
  campoBusca.value?.focus();
});

const FILTROS = [
  { id: "todos", rotulo: "filtro_lixo_todos", rotuloDado: "filtro_lixo_todos" },
  { id: "apaga", rotulo: "filtro_lixo_apaga", rotuloDado: "filtro_lixo_dado" },
  { id: "mantem", rotulo: "filtro_lixo_mantem", rotuloDado: "filtro_lixo_abandona" },
];

// O número é o `Color` do jogo (`core/raridade_do_item.py`).
const CORES = [
  { id: 0, rotulo: "lixo_cor_branco", classe: "cor-branco" },
  { id: 1, rotulo: "lixo_cor_verde", classe: "cor-verde" },
  { id: 2, rotulo: "lixo_cor_azul", classe: "cor-azul" },
];

const nota = computed(() => {
  const partes = [dado.value ? t("lixo_nota_pcp") : t("lixo_nota_sem_religar")];
  if (orfaos.value) partes.push(`${orfaos.value} ${t("lixo_nota_orfaos")}`);
  return partes.join(" · ");
});
</script>

<style>
/* A janela reusa as classes do legado (`.janela-lixo`, `.lixo-*`, no
   `style.css`), com as decisões medidas dela -- 13 cartões por linha, ícone de
   37px, lupa de 1,5x. Aqui só o que a Vue muda; o legado está FORA de camada,
   então estas regras também ficam fora, e ganham pela especificidade. */
.veu-lixo {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--veu);
  backdrop-filter: blur(2px);
}

.janela-lixo.janela-lixo-vue {
  box-shadow: var(--brilho-topo), var(--sombra-4);
}

.janela-lixo-vue .lixo-titulo {
  font-family: var(--font-titulo);
  font-size: 16px;
  font-weight: 650;
  color: var(--color-ink);
}

.janela-lixo-vue .lixo-sub {
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--color-faint);
}

.janela-lixo-vue .lixo-contador {
  padding: 4px 10px;
  border-radius: var(--raio-pilula);
  background: var(--realce-forte);
  font-size: 11.5px;
}

/* Com algo marcado o contador acende: é a informação que manda na decisão. */
.janela-lixo-vue .lixo-contador.com-marcados {
  background: rgb(239 68 68 / 0.12);
  color: #ff9a90;
}

.janela-lixo-vue .lixo-busca {
  position: relative;
  display: flex;
  flex: 1;
  align-items: center;
  min-width: 220px;
}

.janela-lixo-vue .lixo-busca-icone {
  position: absolute;
  left: 10px;
  color: var(--color-faint);
  pointer-events: none;
}

.janela-lixo-vue .lixo-busca .entrada {
  padding-left: 32px;
}

.janela-lixo-vue .lixo-filtros button {
  transition: background-color var(--dur-1), color var(--dur-1);
}

.janela-lixo-vue .lixo-filtros button.ativo {
  color: #1c0e0b;
  font-weight: 700;
}

/* O cartão é BOTÃO (Tab + espaço marcam), e ergue 2px no hover. */
.janela-lixo-vue .lixo-card {
  position: relative;
  font: inherit;
  color: inherit;
  transition: border-color var(--dur-1), background-color var(--dur-1),
    transform var(--dur-2) var(--curva-saida);
}

.janela-lixo-vue .lixo-card:hover {
  transform: translateY(-2px);
}

.janela-lixo-vue .lixo-card:active {
  transform: translateY(0) scale(0.97);
}

.janela-lixo-vue .lixo-card:focus-visible {
  outline: none;
  box-shadow: var(--anel-foco);
}

.janela-lixo-vue .lixo-card.apaga .lixo-selo {
  border-color: rgb(239 68 68 / 0.6);
  color: var(--color-err);
}

/* No DADO, marcado é o estado BOM (rola): verde e cheio, não o tracejado
   esmaecido de "vai ser apagado". Sem o selo a cor sozinha não informa. */
.janela-lixo-dado .lixo-card.apaga {
  border-style: solid;
  border-color: var(--color-ok);
  background: rgb(34 197 94 / 0.09);
}

.janela-lixo-dado .lixo-card.apaga .lixo-thumb {
  filter: none;
  opacity: 1;
}

.janela-lixo-dado .lixo-card.apaga .lixo-nome {
  color: var(--color-ink);
}

.janela-lixo-vue.janela-lixo-dado .lixo-card.apaga .lixo-selo {
  border-color: rgb(34 197 94 / 0.6);
  color: var(--color-ok);
}

.janela-lixo-dado .lixo-contador.com-marcados {
  background: rgb(34 197 94 / 0.12);
  color: var(--color-ok);
}

/* O botão do Correio mora no canto do cartão de Dado: apagado = fica na bolsa
   do dado; aceso (azul) = vai por correio. O ícone sozinho não informa, por isso
   o aria-pressed e o título. */
.janela-lixo-vue .lixo-celula {
  position: relative;
  display: flex;
  min-width: 0;
}

.janela-lixo-vue .lixo-celula > .lixo-card {
  flex: 1;
}

.janela-lixo-vue .lixo-correio {
  position: absolute;
  top: 3px;
  right: 3px;
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  padding: 0;
  border: 1px solid var(--color-line);
  border-radius: 6px;
  background: var(--color-panel, #1b1b1f);
  color: var(--color-faint);
  cursor: pointer;
  transition: color var(--dur-1), border-color var(--dur-1), background-color var(--dur-1);
}

.janela-lixo-vue .lixo-correio:hover {
  color: var(--color-ink);
  border-color: var(--color-accent);
}

.janela-lixo-vue .lixo-correio.ligado {
  color: #fff;
  border-color: #3b82f6;
  background: #2563eb;
}

.janela-lixo-vue .lixo-correio.travado {
  opacity: 0.4;
  cursor: not-allowed;
  border-style: dashed;
}

.janela-lixo-vue .lixo-correio:focus-visible {
  outline: none;
  box-shadow: var(--anel-foco);
}

/* As cores que apagam: pílulas de liga/desliga. Desligada fica apagada e
   riscada, porque a cor sozinha não diz o estado. */
.janela-lixo-vue .lixo-cores {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 18px;
  border-bottom: 1px solid var(--color-line);
}

.janela-lixo-vue .lixo-cores-rotulo {
  margin-right: 2px;
  font-size: 11.5px;
  color: var(--color-faint);
}

.janela-lixo-vue .lixo-cor {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border: 1px solid var(--color-line);
  border-radius: var(--raio-pilula);
  background: transparent;
  font: inherit;
  font-size: 11.5px;
  color: var(--color-faint);
  text-decoration: line-through;
  cursor: pointer;
  transition: color var(--dur-1), border-color var(--dur-1), background-color var(--dur-1);
}

.janela-lixo-vue .lixo-cor.ligada {
  border-color: var(--cor-da-raridade);
  background: var(--realce-forte);
  color: var(--color-ink);
  text-decoration: none;
}

.janela-lixo-vue .lixo-cor:focus-visible {
  outline: none;
  box-shadow: var(--anel-foco);
}

.janela-lixo-vue .lixo-cor-ponto {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--cor-da-raridade);
  opacity: 0.35;
}

.janela-lixo-vue .lixo-cor.ligada .lixo-cor-ponto {
  opacity: 1;
}

/* As cores dos nomes de item no jogo. */
.janela-lixo-vue .cor-branco { --cor-da-raridade: #e6e6e6; }
.janela-lixo-vue .cor-verde { --cor-da-raridade: #4ade80; }
.janela-lixo-vue .cor-azul { --cor-da-raridade: #60a5fa; }

.janela-lixo-vue .lixo-nota {
  margin-left: 4px;
  font-size: 11px;
  color: var(--color-faint);
}
</style>
