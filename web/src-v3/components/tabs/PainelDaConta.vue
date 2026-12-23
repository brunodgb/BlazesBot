<template>
  <!-- O PAINEL DA CONTA SELECIONADA (a "Home" do Raaski, por conta). A tabela
       responde "o que cada conta é"; este painel, "como ESTA conta está agora"
       -- o que na v1 pedia cruzar a linha, a lateral (que só tem o TOTAL) e o
       log filtrado. Tudo vem do `estado()` que a tela já consulta a cada
       1,5 s e do log que ela já guarda: nenhuma chamada nova à ponte. -->
  <!-- SEM CONTA SELECIONADA O PAINEL NÃO APARECE (29/09/2026): a dica
       "selecione uma conta..." saiu a pedido do usuário. -->
  <section v-if="conta" class="painel-da-conta" aria-live="polite">
    <button type="button" class="pc-fechar" @click="contaUidSelecionado = null" :aria-label="t('btn_fechar_title')">
      <PhX :size="14" />
    </button>
    <div class="pc-identidade">
      <p class="pc-nick truncate" :title="conta.nick || conta.login">{{ conta.nick || conta.login || "—" }}</p>
      <p class="pc-login truncate">
        {{ conta.login }}<span v-if="conta.grupo" class="pc-grupo">{{ conta.grupo }}</span>
      </p>
      <p class="pc-estado" :class="'pc-' + situacao.tipo">
        <span class="ponto-mini" :class="situacao.ponto" aria-hidden="true"></span>{{ situacao.texto }}
      </p>
      <!-- Barra de vida:empilhada verticalmente (nome→barra) como pedido -->
      <p v-if="alvoVida" class="pc-alvo-vida">
        <span class="pc-alvo-rotulo">{{ t("painel_alvo") }}</span>
        <span class="pc-alvo-nome" :title="alvoVida.nome || '—'">{{ alvoVida.nome || "—" }}</span>
        <span class="pc-alvo-barra">
          <img class="pc-alvo-moldura" :src="molduraBarraVida" alt="" aria-hidden="true" />
          <span class="pc-alvo-faixa" aria-label="Vida do alvo">
            <span class="pc-alvo-fill" :style="{ width: alvoVida.pct + '%', background: alvoVida.cor }"></span>
            <span class="pc-alvo-nums">{{ alvoVida.hp }}/{{ alvoVida.max }}</span>
          </span>
        </span>
      </p>
      <p class="pc-funcao">
        <span class="pc-rotulo">{{ t("painel_funcao") }}</span>
        <span class="pc-funcao-valor">{{ funcaoTexto }}</span>
      </p>
      <!-- DEVOLVER (29/11/2026, `bot/emprestimo.py`): voltou da Hollow longe do
           spot; o motivo já aparece no estado acima. Fora do alcance, ele volta. -->
      <button v-if="noAr && noAr.devolver" type="button"
              class="botao botao-primario botao-sm botao-bloco"
              :title="t('btn_devolver_title')" @click="devolver(conta.uid)">
        <PhArrowUDownLeft :size="14" />{{ t("btn_devolver") }}
      </button>
      <!-- REMOVER MORA AQUI (22/12/2026): no topo da tela ele vivia apagado, sem
           dizer que faltava escolher a conta. Aqui o painel já diz qual é. -->
      <button type="button" class="botao botao-fantasma botao-sm pc-remover"
              @click="removerContaSelecionada">
        <PhTrash :size="14" />{{ t("btn_remover_conta") }}
      </button>
    </div>

    <div class="pc-numeros">
      <p class="pc-rotulo">{{ t("painel_numeros_da_sessao") }}</p>
      <dl class="pc-grade">
        <div v-for="m in numeros" :key="m.chave" class="pc-metrica" :class="m.classe">
          <dt>{{ t(m.chave) }}</dt>
          <dd class="numero">{{ m.valor }}</dd>
        </div>
      </dl>
      <button
        v-if="funcaoListaLixo"
        type="button"
        class="botao botao-sm botao-secundario botao-bloco pc-itens-deletar"
        :title="t('btn_itens_do_lixo_title')"
        @click="abrirListaDeItensParaDeletar"
      >
        <PhTrashSimple :size="15" />
        <span>{{ t("btn_itens_do_lixo") }}</span>
        <span>({{ quantidadeItensParaDeletar }} {{ t("lixo_itens_para_apagar") }})</span>
      </button>
    </div>

    <div class="pc-log">
      <p class="pc-rotulo">{{ t("painel_ultimas_linhas") }}</p>
      <ol v-if="ultimasLinhas.length" class="pc-linhas">
        <li v-for="l in ultimasLinhas" :key="l.id">
          <span class="pc-hora numero">{{ l.hora }}</span><span class="pc-msg">{{ l.msg }}</span>
        </li>
      </ol>
      <p v-else class="pc-sem-linhas">{{ t("painel_sem_linhas") }}</p>
      <div class="pc-acoes">
        <button type="button" class="botao botao-secundario botao-sm" @click="verNoLog">
          <PhTerminalWindow :size="14" />{{ t("btn_ver_log_da_conta") }}
        </button>
        <button type="button" class="botao botao-primario botao-sm" @click="abrirEditor(conta.uid)">
          <PhSlidersHorizontal :size="14" />{{ t("btn_editar_conta") }}
        </button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed } from "vue";
import { PhArrowUDownLeft, PhSlidersHorizontal, PhTerminalWindow, PhTrash, PhTrashSimple, PhX } from "@phosphor-icons/vue";
import molduraBarraVida from "../../assets/barra-vida.png";
import { useBot } from "../../composables/useBot";
import { useI18n } from "../../composables/useI18n";
import { useLixo } from "../../composables/useLixo";
import { formatarDuracao } from "../../tempo";

const { contas, estado, logs, contaUidSelecionado, filtroContaLog, irPara, abrirEditor, devolver, removerContaSelecionada } = useBot();
const { t } = useI18n();
const { abrirLixo } = useLixo();

// Limite das linhas recentes da conta mostradas no painel.
const LINHAS_DO_PAINEL = 8;
const RE_HORA = /^(\d{2}:\d{2}:\d{2})\s+/;

const conta = computed(() => contas.value.find((c) => c.uid === contaUidSelecionado.value) || null);
// `estado().contas` só traz conta EM EXECUÇÃO, e casa por uid (login é livre).
const noAr = computed(() =>
  (conta.value && (estado.value.contas || []).find((n) => n.uid === conta.value.uid)) || null);

const situacao = computed(() => {
  const n = noAr.value;
  if (!n) return { tipo: "parada", ponto: "", texto: t("painel_fora_do_ar") };
  // A mesma ordem da `luzDe` da tabela (TabContas.vue).
  if (n.parada) {
    return { tipo: "travada", ponto: "ponto-mini-aviso",
             texto: t("dica_conta_parada", { motivo: n.parada }) };
  }
  if (n.problema) {
    return { tipo: "travada", ponto: "ponto-mini-aviso",
             texto: t("dica_conta_com_problema", { motivo: n.problema }) };
  }
  if (n.conectada) return { tipo: "no-ar", ponto: "ponto-mini-ok", texto: t("dica_no_ar") };
  return {
    tipo: "caida",
    ponto: "ponto-mini-err",
    texto: n.relogando ? t("dica_reconectando", { n: n.relogins || 1 }) : t("dica_conectando"),
  };
});

// A função segue o RESUMO quando a conta roda (o backend pode desligá-la
// sozinho), e o disco quando não -- a mesma regra do selo da tabela.
const funcaoAtiva = computed(() => {
  const n = noAr.value;
  const c = conta.value;
  return n && typeof n.funcao === "string" ? n.funcao : c && typeof c.funcao === "string" ? c.funcao : "";
});

const funcaoListaLixo = computed(() => {
  if (funcaoAtiva.value === "hh") return "hh";
  // O APP fica desligado na configuração do seguidor: quem liga o modo é o
  // líder. `lider_do_time` só vem preenchido enquanto ele está com APP ativo.
  if (funcaoAtiva.value === "app" || (conta.value?.lider_do_time || "").trim()) return "app";
  return null;
});

const quantidadeItensParaDeletar = computed(() => {
  if (funcaoListaLixo.value === "hh") return conta.value?.itens_deletar_hh || 0;
  if (funcaoListaLixo.value === "app") return conta.value?.itens_deletar_app || 0;
  return 0;
});

const funcaoTexto = computed(() => {
  const c = conta.value;
  const funcao = funcaoAtiva.value;
  const nomes = { bc: t("aba_bc"), hh: t("secao_hh"), pcp: t("aba_pcp"), hollow: t("aba_hollow"), cwc: t("aba_cwc"), app: t("secao_macro"), fada_livre: t("aba_fada"), damage: t("aba_damage") };
  const doHollow = (c.lider_do_hollow || "").trim();   // membro do Hollow: só "segue"
  if (doHollow) return `${t("rotulo_segue")} ${doHollow}`;
  if (nomes[funcao]) return nomes[funcao];
  const lider = (c.lider_do_time || "").trim();
  return lider ? `${t("rotulo_segue")} ${lider}` : t("painel_so_login");
});

// OS NÚMEROS DE CAVE SÓ VALEM PARA QUEM ESTÁ NUMA CAVE -- a mesma regra da
// coluna RUN da tabela: o APP é macro de teclado, não tem "run", e zero ali
// diria "rodou e não fechou nenhuma".
const alvoVida = computed(() => {
  const n = noAr.value;
  if (!n || n.alvo_hp == null) return null;
  const hp = n.alvo_hp;
  const max = n.alvo_hp_max;
  const pct = max > 0 ? Math.round((hp / max) * 100) : 0;
  return { nome: n.alvo_nome, hp, max, pct, cor: "#d54267" };
});

const numeros = computed(() => {
  const n = noAr.value || {};
  const cave = !!(n.farm || n.farm_hh);
  const tempo = (s) => (s > 0 ? formatarDuracao(s) : "—");
  const deCave = (v) => (cave ? v : "—");
  return [
    { chave: "painel_runs", valor: deCave(n.runs || 0), classe: "" },
    { chave: "painel_sucesso", valor: deCave(n.success || 0), classe: cave ? "pc-ok" : "" },
    { chave: "painel_falhas", valor: deCave(n.fail || 0), classe: cave && n.fail ? "pc-falha" : "" },
    { chave: "painel_relogins", valor: n.relogins || 0, classe: "" },
    { chave: "painel_bolsa_livre", valor: n.bolsa_livre ?? "—", classe: "" },
    { chave: "painel_no_ar_ha", valor: tempo(n.uptime), classe: "" },
    { chave: "painel_ultima_run", valor: deCave(tempo(n.last_run)), classe: "" },
    { chave: "painel_tempo_em_runs", valor: deCave(tempo(n.total_run)), classe: "" },
    { chave: "painel_run_atual", valor: deCave(tempo(n.run_now)), classe: cave && n.run_now > 0 ? "pc-correndo" : "" },
    { chave: "painel_ate_o_boss", valor: deCave(tempo(n.boss_now)), classe: cave && n.boss_atingido ? "pc-ok" : "" },
  ];
});

const ultimasLinhas = computed(() => {
  if (!conta.value) return [];
  const login = conta.value.login;
  const saida = [];
  for (let i = logs.value.length - 1; i >= 0 && saida.length < LINHAS_DO_PAINEL; i--) {
    const l = logs.value[i];
    if (l.conta !== login) continue;
    const casou = RE_HORA.exec(l.linha || "");
    saida.unshift({ id: l.id, hora: casou ? casou[1] : "", msg: (l.linha || "").replace(RE_HORA, "") });
  }
  return saida;
});

function verNoLog() {
  filtroContaLog.value = conta.value.login;
  irPara("log");
}

async function abrirListaDeItensParaDeletar() {
  const tipo = funcaoListaLixo.value;
  const contaAtual = conta.value;
  if (!tipo || !contaAtual) return;
  const selecionados = await abrirLixo(contaAtual.uid, tipo);
  if (Array.isArray(selecionados)) {
    const chave = tipo === "hh" ? "itens_deletar_hh" : "itens_deletar_app";
    contaAtual[chave] = selecionados.length;
  }
}
</script>

<style>
@layer components {
  .painel-da-conta {
    position: relative;
    display: grid;
    flex-shrink: 0;
    grid-template-columns: minmax(180px, 1fr) minmax(0, 2.1fr) minmax(0, 1.9fr);
    gap: 18px;
    margin-top: 12px;
    padding: 14px 16px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-lg);
    background: var(--color-panel);
    box-shadow: var(--brilho-topo), var(--sombra-1);
    animation: tela-entrar var(--dur-3) var(--curva-saida);
  }

  .pc-fechar {
    position: absolute;
    top: 8px;
    right: 8px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border: 1px solid var(--fio);
    border-radius: var(--raio-md);
    background: var(--color-panel);
    color: var(--color-dim);
    cursor: pointer;
    transition: background 0.15s, color 0.15s, border-color 0.15s;
    &:hover {
      background: var(--realce);
      color: var(--color-ink);
      border-color: var(--color-faint);
    }
  }

  .pc-identidade {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }

  .pc-nick {
    font-family: var(--font-titulo);
    font-size: 17px;
    font-weight: 650;
    color: var(--color-ink);
  }

  .pc-login {
    font-size: 11.5px;
    color: var(--color-dim);
  }

  .pc-grupo {
    margin-left: 8px;
    padding: 1px 7px;
    border-radius: var(--raio-pilula);
    background: var(--realce);
    font-size: 10.5px;
    font-weight: 600;
  }

  .pc-estado {
    display: flex;
    align-items: center;
    gap: 7px;
    margin-top: 6px;
    font-size: 12px;
    font-weight: 600;
    color: var(--color-dim);
  }

  .pc-no-ar {
    color: var(--color-ink);
  }

  .pc-caida,
  .pc-travada {
    color: var(--ambar-texto);
  }

  .pc-alvo-vida {
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 6px;
    padding: 0;
    font-size: 11.5px;
  }

  .pc-alvo-rotulo {
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    font-size: 9px;
    color: var(--color-faint);
  }

  .pc-alvo-nome {
    font-weight: 650;
    font-size: 13px;
    color: var(--color-ink);
    line-height: 1.2;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .pc-alvo-barra {
    position: relative;
    display: block;
    width: 100%;
    aspect-ratio: 862 / 289;
    image-rendering: pixelated;
  }

  .pc-alvo-moldura {
    position: absolute;
    inset: 0;
    display: block;
    width: 100%;
    height: 100%;
    object-fit: fill;
    pointer-events: none;
  }

  .pc-alvo-faixa {
    position: absolute;
    left: 30.74%;
    top: 38.06%;
    width: 63.46%;
    height: 23.88%;
    overflow: hidden;
    background: #341126;
  }

  .pc-alvo-fill {
    position: absolute;
    inset: 0 auto 0 0;
    max-width: 100%;
    transition: width 0.3s ease;
  }

  .pc-alvo-nums {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: "Courier New", monospace;
    font-size: 10px;
    font-weight: 700;
    color: #fff;
    text-shadow: 0 0 2px rgba(0, 0, 0, 0.9);
    pointer-events: none;
    z-index: 1;
    white-space: nowrap;
  }

  .pc-funcao {
    display: flex;
    align-items: baseline;
    gap: 7px;
    margin-top: auto;
  }

  .pc-funcao-valor {
    font-size: 12.5px;
    font-weight: 700;
    color: var(--ambar-texto);
  }

  .pc-remover {
    align-self: flex-start;
    margin-left: -8px;
    color: var(--color-err);
  }

  :root[data-tema="claro"] .pc-remover {
    color: #b91c1c;
  }

  .pc-rotulo {
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--color-faint);
  }

  .pc-numeros {
    display: flex;
    flex-direction: column;
    gap: 7px;
    min-width: 0;
  }

  .pc-itens-deletar {
    margin-top: auto;
  }

  .pc-grade {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 5px;
    margin: 0;
  }

  .pc-metrica {
    padding: 5px 9px 4px;
    border-radius: var(--raio-md);
    background: var(--realce);
  }

  .pc-metrica dt {
    font-size: 9.5px;
    font-weight: 600;
    color: var(--color-faint);
  }

  .pc-metrica dd {
    margin: 0;
    font-family: var(--font-titulo);
    font-size: 14px;
    font-weight: 650;
    line-height: 1.25;
    color: var(--color-ink);
  }

  .pc-ok dd {
    color: var(--color-ok);
  }

  .pc-falha dd {
    color: var(--color-err);
  }

  .pc-correndo dd {
    color: var(--ambar-texto);
  }

  :root[data-tema="claro"] .pc-ok dd {
    color: var(--ok-fg);
  }

  :root[data-tema="claro"] .pc-falha dd {
    color: #b91c1c;
  }

  .pc-log {
    display: flex;
    flex-direction: column;
    gap: 7px;
    min-width: 0;
  }

  .pc-linhas {
    display: flex;
    flex-direction: column;
    gap: 3px;
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: 11px;
  }

  .pc-linhas li {
    display: flex;
    gap: 8px;
    min-width: 0;
  }

  .pc-hora {
    flex-shrink: 0;
    color: var(--color-faint);
  }

  .pc-msg {
    overflow: hidden;
    color: var(--color-dim);
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .pc-sem-linhas {
    font-size: 11.5px;
    color: var(--color-faint);
  }

  .pc-acoes {
    display: flex;
    gap: 8px;
    margin-top: auto;
  }
}
</style>
