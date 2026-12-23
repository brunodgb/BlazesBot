<template>
  <section class="tela guia-inicio">
    <header class="cabecalho-tela">
      <div>
        <h2 class="titulo-tela">{{ t("titulo_tutorial") }}</h2>
        <p class="subtitulo-tela">{{ t("subtitulo_tutorial") }}</p>
      </div>
    </header>

    <div class="guia-inicio-corpo">
      <section class="guia-hero painel">
        <div class="guia-hero-texto">
          <span class="guia-selo"><PhBookOpen :size="14" /> {{ t("tut_selo") }}</span>
          <h3 class="guia-hero-titulo">{{ t("tut_hero_titulo") }}<br /><em>{{ t("tut_hero_destaque") }}</em></h3>
          <p>{{ t("tut_hero_texto") }}</p>
          <button type="button" class="botao botao-primario guia-abrir" :disabled="abrindo" @click="abrirGuia">
            <PhArrowSquareOut :size="17" /> {{ abrindo ? t("tut_abrindo_guia") : t("tut_abrir_guia") }}
          </button>
          <span v-if="erro" class="guia-erro" role="alert">{{ erro }}</span>
          <small>{{ t("tut_nota_offline") }}</small>
        </div>

        <!-- A CAPA reproduz a janela real (01-contas) com o bot PARADO, que é o
             estado de quem segue os passos: sem bolinha de "no ar", coluna Run
             vazia e só o Iniciar no cartão. Os números âmbar são os passos da
             trilha; passar o mouse num passo acende o alvo dele. Dados fictícios. -->
        <div class="guia-capa" aria-hidden="true">
          <div class="capa-barra">
            <i class="capa-logo">B</i><b>BlazesBot</b>
            <span class="capa-barra-dir">
              <span class="capa-idioma">{{ IDIOMA_CAPA }}</span><span class="capa-traco"></span><span class="capa-traco"></span>
            </span>
          </div>
          <div class="capa-ui">
            <nav class="capa-nav">
              <template v-for="grupo in menuCapa" :key="grupo.rotulo">
                <small>{{ t(grupo.rotulo) }}</small>
                <span
                  v-for="item in grupo.itens"
                  :key="item.rotulo"
                  class="capa-nav-item"
                  :class="{ atual: item.atual, 'capa-alvo': item.alvo, 'capa-alvo-ativo': item.alvo && passoAtivo === item.alvo }"
                ><em v-if="item.alvo">{{ item.alvo }}</em>{{ t(item.rotulo) }}</span>
              </template>
              <div class="capa-controle">
                <div class="capa-controle-estado"><i></i>{{ semGlifo(t("estado_parado")) }}<span>0 {{ rotulos.contas }}</span></div>
                <dl><div v-for="m in METRICAS" :key="m"><dt>{{ rotulos[m] }}</dt><dd>0</dd></div></dl>
                <span class="capa-iniciar capa-alvo" :class="{ 'capa-alvo-ativo': passoAtivo === 5 }"><em>5</em><PhPlay :size="7" weight="fill" />{{ semGlifo(t("btn_iniciar")) }}</span>
              </div>
            </nav>
            <div class="capa-conteudo">
              <div class="capa-topo">
                <div>
                  <strong>{{ t("titulo_contas") }}</strong>
                  <small>{{ linhasCapa.length }} {{ t("rotulo_n_contas") }}</small>
                </div>
                <div class="capa-topo-acoes">
                  <span class="capa-cta capa-alvo" :class="{ 'capa-alvo-ativo': passoAtivo === 2 }"><em>2</em><PhPlus :size="8" weight="bold" />{{ semGlifo(t("btn_adicionar_conta")) }}</span>
                </div>
              </div>
              <div class="capa-tabela">
                <div class="capa-cab">
                  <span></span>
                  <span>{{ t("col_ativa") }}</span>
                  <span>{{ t("col_login") }}</span>
                  <span>{{ t("col_senha") }}</span>
                  <span>{{ t("col_run") }}</span>
                  <span>{{ t("col_servidor") }}</span>
                  <span>{{ t("col_posicao") }}</span>
                  <span>{{ t("col_funcao") }}</span>
                  <span>{{ t("col_editar") }}</span>
                </div>
                <div class="capa-grupo"><b>{{ t("tut_capa_grupo") }}</b><span>{{ linhasCapa.length }} {{ t("rotulo_n_contas") }}</span></div>
                <div v-for="(linha, i) in linhasCapa" :key="linha.login" class="capa-linha">
                  <span class="capa-alca">⠿</span>
                  <span><i class="capa-chave"></i></span>
                  <span class="capa-login">{{ linha.login }}</span>
                  <span class="capa-senha">••••</span>
                  <span class="capa-run"></span>
                  <span class="capa-lista"><span>Light in the Darkness</span><i>▾</i></span>
                  <span class="capa-lista"><span>Center</span><i>▾</i></span>
                  <span class="capa-selos" :class="{ 'capa-alvo': i === 0, 'capa-alvo-ativo': i === 0 && passoAtivo === 3, 'capa-so-login': !linha.funcao }">
                    <em v-if="i === 0">3</em>
                    <b v-for="eco in ECOS" :key="eco" :class="['capa-selo', 'capa-selo-' + eco, { aceso: linha.funcao === eco }]">{{ eco.toUpperCase() }}</b>
                    <small v-if="!linha.funcao">{{ t("tut_capa_so_login") }}</small>
                  </span>
                  <span class="capa-editar" :class="{ 'capa-alvo': i === 0, 'capa-alvo-ativo': i === 0 && passoAtivo === 4 }"><em v-if="i === 0">4</em><PhPencilSimple :size="8" />{{ t("btn_editar") }}</span>
                </div>
              </div>
            </div>
          </div>
          <div class="capa-legenda"><span>1–5</span> {{ t("tut_capa_legenda") }}</div>
        </div>
      </section>

      <div class="guia-trilha">
        <div class="trilha-cab"><span>{{ t("tut_trilha_titulo") }}</span><span>{{ t("tut_trilha_contagem") }}</span></div>
        <ol class="trilha-passos" @mouseleave="passoAtivo = 0">
          <li
            v-for="(passo, i) in passos"
            :key="passo.titulo"
            tabindex="0"
            @mouseenter="passoAtivo = i + 1"
            @focusin="passoAtivo = i + 1"
            @focusout="passoAtivo = 0"
          >
            <b>{{ i + 1 }}</b>
            <strong>{{ t(passo.titulo) }}</strong>
            <span>{{ t(passo.descricao) }}</span>
          </li>
        </ol>
      </div>

    </div>
  </section>
</template>

<script setup>
import { computed, ref } from "vue";
import { PhArrowSquareOut, PhBookOpen, PhPencilSimple, PhPlay, PhPlus } from "@phosphor-icons/vue";
import { useI18n } from "../../composables/useI18n";
import { usePywebview } from "../../composables/usePywebview";

const { t, semGlifo } = useI18n();
const { chamar } = usePywebview();
const abrindo = ref(false);
const erro = ref("");
// Passo da trilha sob o mouse/foco (0 = nenhum): acende o alvo dele na capa.
const passoAtivo = ref(0);

// Rótulo que a barra de título real mostra sem tradução.
const IDIOMA_CAPA = "PT-BR";
const ECOS = ["bc", "hh", "app"];
const METRICAS = ["runs", "ok", "falhas", "relogins"];

// Mesmos rótulos da lateral real: saem da frase `resumo_estado`, como em
// SidebarNav.vue ("{runs} runs · {ok} sucessos…").
const rotulos = computed(() => {
  const mapa = {};
  for (const [, chave, palavra] of t("resumo_estado").matchAll(/\{(\w+)\}\s*([^·\n{]+)/g)) mapa[chave] = palavra.trim();
  return mapa;
});

// Menu lateral real (SidebarNav.vue): 7 itens em 4 grupos. `alvo` = passo.
const menuCapa = [
  { rotulo: "nav_grupo_operacao", itens: [{ rotulo: "nav_contas", atual: true }, { rotulo: "nav_log_ao_vivo" }] },
  { rotulo: "nav_grupo_resultados", itens: [{ rotulo: "nav_estatisticas_curto" }, { rotulo: "nav_quedas_curto" }, { rotulo: "nav_mortes_curto" }] },
  { rotulo: "nav_grupo_sistema", itens: [{ rotulo: "nav_cliente_e_diagnostico_curto", alvo: 1 }] },
  { rotulo: "nav_grupo_ajuda", itens: [{ rotulo: "nav_tutorial" }] },
];
// Dados fictícios da capa (nunca logins reais). Todas Ativas: a conta de apoio
// do reset TEM de estar Ativa e sem função ("só login").
const linhasCapa = [
  { login: "conta01", funcao: "bc" },
  { login: "conta02", funcao: "hh" },
  { login: "conta03", funcao: "app" },
  { login: "apoio01", funcao: "" },
];
// Chaves em propriedades `titulo`/`descricao`/`dica`/`rotulo`: é o formato que
// tests/test_vue_chaves_de_traducao.py lê -- chave montada por concatenação
// escaparia da trava.
const passos = [
  { titulo: "tut_passo1_titulo", descricao: "tut_passo1_desc" },
  { titulo: "tut_passo2_titulo", descricao: "tut_passo2_desc" },
  { titulo: "tut_passo3_titulo", descricao: "tut_passo3_desc" },
  { titulo: "tut_passo4_titulo", descricao: "tut_passo4_desc" },
  { titulo: "tut_passo5_titulo", descricao: "tut_passo5_desc" },
];
async function abrirGuia() {
  abrindo.value = true;
  erro.value = "";
  try {
    // A mensagem do programa vem fixa em português e sem acento: mostra sempre
    // a chave traduzida.
    const resultado = await chamar("abrir_tutorial");
    if (!resultado?.ok) erro.value = t("tut_erro_abrir");
  } catch {
    erro.value = t("tut_erro_abrir");
  } finally {
    abrindo.value = false;
  }
}
</script>

<style>
@layer components {
  .guia-inicio-corpo { display:flex; flex:1; min-height:0; flex-direction:column; gap:14px; overflow:auto; padding:4px 2px 8px; }
  .guia-inicio-corpo>* { flex-shrink:0; }

  /* HERO */
  .guia-hero { display:grid; grid-template-columns:minmax(0,.7fr) minmax(0,1.4fr); overflow:hidden; border:1px solid var(--color-line); background:radial-gradient(ellipse at 78% 15%,color-mix(in srgb,var(--color-accent) 12%,transparent),transparent 47%),var(--color-surface); }
  .guia-hero-texto { display:flex; flex-direction:column; align-items:flex-start; justify-content:center; padding:clamp(20px,2.6vw,32px); }
  .guia-selo { display:inline-flex; align-items:center; gap:7px; color:var(--color-accent); font-size:10px; font-weight:750; letter-spacing:.12em; text-transform:uppercase; }
  .guia-hero-titulo { margin:14px 0 10px; font-family:var(--font-titulo); font-size:clamp(24px,2.6vw,32px); font-weight:700; line-height:1.1; letter-spacing:-.03em; color:var(--color-ink); text-wrap:balance; }
  .guia-hero-titulo em { color:var(--color-accent); font-style:normal; }
  .guia-hero-texto>p { max-width:400px; margin:0 0 18px; color:var(--color-dim); font-size:13px; line-height:1.6; }
  .guia-abrir { min-height:40px; padding:0 18px; }
  .guia-hero-texto>small { margin-top:9px; color:var(--color-faint); font-size:11px; }
  .guia-erro { margin-top:8px; color:var(--color-err); font-size:12px; }

  /* CAPA: miniatura fiel da janela real, com os mesmos tokens do tema.
     Texto sobre âmbar usa #1c0e0b, o mesmo do .botao-primario (estilo.css). */
  .guia-capa { display:flex; flex-direction:column; justify-content:center; min-width:0; padding:20px clamp(14px,2vw,24px) 16px 6px; }
  .capa-barra { display:flex; align-items:center; gap:5px; height:24px; padding:0 9px; border:1px solid var(--color-line); border-bottom:0; border-radius:var(--raio-md) var(--raio-md) 0 0; background:var(--color-deep); white-space:nowrap; }
  .capa-logo { display:grid; width:12px; height:12px; place-items:center; border-radius:3px; background:var(--color-accent); color:#1c0e0b; font-size:8px; font-style:normal; font-weight:800; }
  .capa-barra b { color:var(--color-ink); font-size:10px; font-weight:700; }
  .capa-barra-dir { display:flex; align-items:center; gap:6px; margin-left:auto; color:var(--color-faint); font-size:7px; font-weight:700; }
  .capa-idioma { padding:1px 5px; border:1px solid var(--color-line); border-radius:var(--raio-pilula); }
  .capa-traco { width:7px; height:1.5px; background:var(--color-faint); }
  .capa-ui { display:grid; grid-template-columns:100px minmax(0,1fr); overflow:visible; border:1px solid var(--color-line); border-radius:0 0 var(--raio-md) var(--raio-md); background:var(--color-surface); box-shadow:0 12px 28px rgb(0 0 0 / .22); }

  .capa-nav { display:flex; flex-direction:column; gap:2px; padding:8px 7px 7px; border-right:1px solid var(--color-line); border-radius:0 0 0 var(--raio-md); background:var(--color-deep); }
  .capa-nav>small { margin:5px 0 1px 3px; color:var(--color-faint); font-size:7px; font-weight:750; letter-spacing:.08em; text-transform:uppercase; } .capa-nav>small:first-child { margin-top:0; }
  .capa-nav-item { padding:3px 5px; border:1px solid transparent; border-radius:4px; color:var(--color-dim); font-size:8px; line-height:1.2; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .capa-nav-item.atual { border-color:color-mix(in srgb,var(--color-accent) 45%,transparent); background:var(--color-accentsoft); color:var(--color-ink); }
  .capa-controle { display:flex; flex-direction:column; gap:4px; margin-top:auto; padding:5px; border:1px solid var(--color-line); border-radius:5px; background:var(--color-panel2); }
  .capa-controle-estado { display:flex; align-items:center; gap:3px; color:var(--color-ink); font-size:7.5px; font-weight:700; } .capa-controle-estado i { width:4px; height:4px; border-radius:50%; background:var(--color-faint); } .capa-controle-estado span { margin-left:auto; color:var(--color-faint); font-size:7px; font-weight:500; }
  .capa-controle dl { display:grid; grid-template-columns:1fr 1fr; gap:2px; margin:0; } .capa-controle dl div { padding:2px 3px; border-radius:3px; background:var(--color-surface); } .capa-controle dt { overflow:hidden; color:var(--color-faint); font-size:7px; font-weight:750; text-overflow:ellipsis; text-transform:uppercase; white-space:nowrap; } .capa-controle dd { margin:0; color:var(--color-ink); font-size:8px; font-weight:800; line-height:1.1; }
  /* Mesmas cores do .botao-sucesso real (estilo.css). */
  .capa-iniciar { display:flex; align-items:center; justify-content:center; gap:3px; padding:3px 0; border:1px solid rgb(143 196 106 / .32); border-radius:4px; background:rgb(143 196 106 / .14); color:var(--ok-fg); font-size:8px; font-weight:750; }

  .capa-conteudo { min-width:0; padding:9px 9px 11px; }
  .capa-topo { display:flex; align-items:flex-start; justify-content:space-between; gap:6px; margin-bottom:9px; }
  .capa-topo strong { display:block; color:var(--color-ink); font-size:12px; line-height:1.1; } .capa-topo small { color:var(--color-faint); font-size:8px; }
  .capa-topo-acoes { display:flex; gap:5px; }
  .capa-cta { display:inline-flex; align-items:center; gap:3px; padding:3px 7px; border-radius:var(--raio-pilula); background:var(--color-accent); color:#1c0e0b; font-size:8px; font-weight:750; white-space:nowrap; }
  .capa-tabela { border:1px solid var(--color-line); border-radius:var(--raio-sm); background:var(--color-panel); }
  .capa-cab,.capa-linha { display:grid; grid-template-columns:6px 22px minmax(0,1fr) 26px 16px minmax(0,1.1fr) minmax(0,.65fr) 92px 32px; align-items:center; column-gap:4px; padding:0 6px; }
  .capa-cab { height:18px; color:var(--color-faint); font-size:7px; font-weight:750; letter-spacing:.04em; text-transform:uppercase; white-space:nowrap; }
  .capa-cab>span { min-width:0; overflow:hidden; text-overflow:ellipsis; }
  .capa-grupo { display:flex; align-items:center; gap:5px; height:17px; padding:0 6px; border-top:1px solid var(--color-line); } .capa-grupo b { color:var(--color-accent); font-size:7.5px; letter-spacing:.06em; text-transform:uppercase; } .capa-grupo span { padding:0 4px; border-radius:var(--raio-pilula); background:var(--color-panel2); color:var(--color-faint); font-size:7px; }
  .capa-linha { height:23px; border-top:1px solid var(--color-line); color:var(--color-ink); font-size:8px; }
  .capa-linha>span { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .capa-linha>.capa-alvo { overflow:visible; }
  .capa-alca { color:var(--color-faint); font-size:7px; }
  /* Interruptor ligado, como o .interruptor:checked real (estilo.css). */
  .capa-chave { position:relative; display:block; width:15px; height:8px; border-radius:var(--raio-pilula); background:var(--color-accent); } .capa-chave::after { content:""; position:absolute; top:1.5px; right:1.5px; width:5px; height:5px; border-radius:50%; background:#fff; }
  .capa-senha { color:var(--color-ok); letter-spacing:.05em; }
  .capa-lista { display:flex; align-items:center; gap:2px; color:var(--color-dim); } .capa-lista>span { min-width:0; overflow:hidden; text-overflow:ellipsis; } .capa-lista>i { flex-shrink:0; color:var(--color-faint); font-size:7px; font-style:normal; }
  .capa-selos { display:flex; align-items:center; gap:2px; }
  .capa-selo { padding:1px 3px; border:1px solid var(--color-line); border-radius:3px; color:var(--color-faint); font-size:7px; font-weight:700; }
  .capa-so-login>b { opacity:.45; } .capa-so-login>small { margin-left:2px; color:var(--color-faint); font-size:7px; font-style:italic; }
  .capa-selo-bc.aceso { border-color:var(--selo-bc-borda); background:var(--selo-bc-fundo); color:var(--selo-bc-texto); }
  .capa-selo-hh.aceso { border-color:var(--selo-hh-borda); background:var(--selo-hh-fundo); color:var(--selo-hh-texto); }
  .capa-selo-app.aceso { border-color:var(--color-accent); background:var(--color-accentsoft); color:var(--color-accent); }
  .capa-editar { display:flex; align-items:center; gap:2px; color:var(--color-dim); }

  /* Destaque do passo: contorno âmbar + número, igual nas 5 marcas */
  .capa-alvo { position:relative; outline:1.5px solid var(--color-accent); outline-offset:2px; border-radius:4px; overflow:visible !important; transition:outline-width .15s ease, box-shadow .15s ease; }
  .capa-alvo>em { position:absolute; z-index:1; top:-10px; left:-10px; display:grid; width:14px; height:14px; place-items:center; border-radius:50%; background:var(--color-accent); color:#1c0e0b; font-family:var(--font-mono); font-size:8px; font-style:normal; font-weight:800; line-height:1; }
  .capa-editar.capa-alvo>em { left:auto; right:-10px; }
  .capa-alvo-ativo { outline-width:2.5px; box-shadow:0 0 0 4px var(--color-accentsoft); }
  .capa-legenda { margin-top:10px; color:var(--color-faint); font-size:10px; } .capa-legenda span { margin-right:6px; color:var(--color-accent); font-family:var(--font-mono); font-weight:750; }

  /* TRILHA */
  .guia-trilha { padding:16px 20px 18px; border:1px solid var(--color-line); border-radius:var(--raio-xl); background:var(--color-surface); }
  .trilha-cab { display:flex; justify-content:space-between; margin-bottom:14px; color:var(--color-faint); font-size:10px; font-weight:750; letter-spacing:.1em; text-transform:uppercase; } .trilha-cab span:last-child { font-weight:550; letter-spacing:0; text-transform:none; }
  .trilha-passos { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; margin:0; padding:0; list-style:none; }
  .trilha-passos>li { display:grid; grid-template-columns:30px 1fr; align-content:start; align-items:start; column-gap:9px; row-gap:2px; min-width:0; margin:-4px; padding:4px; border-radius:var(--raio-md); outline:none; transition:background-color .15s ease; }
  .trilha-passos>li:hover,.trilha-passos>li:focus-visible { background:var(--color-panel2); }
  .trilha-passos>li:focus-visible { outline:2px solid var(--color-accent); outline-offset:2px; }
  .trilha-passos b { grid-row:span 2; display:grid; width:30px; height:30px; place-items:center; border:1px solid color-mix(in srgb,var(--color-accent) 38%,transparent); border-radius:50%; background:var(--color-accentsoft); color:var(--color-accent); font-family:var(--font-mono); font-size:12px; }
  .trilha-passos strong { padding-top:2px; color:var(--color-ink); font-size:12.5px; }
  .trilha-passos span { color:var(--color-faint); font-size:11px; line-height:1.45; }

  /* A janela do app é fixa (1200×800, sem redimensionar): sem media query de largura. */
  @media(prefers-reduced-motion:reduce) { .capa-alvo,.trilha-passos>li { transition:none; } }
}
</style>
