import { computed, ref } from "vue";
import { usePywebview } from "./usePywebview";
import { useI18n } from "./useI18n";
import { useToast } from "./useToast";
import { useConfirmar } from "./useConfirmar";
import { copiarTexto } from "../copiar";

const constantes = ref({});
const config = ref({});
const contas = ref([]);
// "Ainda não chegou" e "chegou vazio" são estados DIFERENTES: o primeiro mostra
// o esqueleto da tabela, o segundo o convite para adicionar a primeira conta.
// Com uma lista só, a tela nova piscava "nenhuma conta" antes de a ponte responder.
const contasCarregadas = ref(false);
const estado = ref({
  rodando: false,
  pausado: false,
  contas: [],
  total: { runs: 0, success: 0, fail: 0, relogins: 0 },
});
const secaoAtiva = ref("contas");
// Quem tem alteração por salvar põe aqui a pergunta que decide se dá para sair.
let antesDeSair = null;
const contaUidSelecionado = ref(null);
const contaUidEditando = ref(null);
const modalEditorVisivel = ref(false);
// A aba em que o editor abre; vazio = a da função em uso (`PainelEditarConta`).
const abaDoEditor = ref("");
// A conta aberta no editor é da classe Fairy (lida da memória do jogo)? O que é de cura
// só aparece para ela: é a única classe de cura do jogo (usuário, 19/12/2026).
const editandoFairy = computed(() =>
  !!contas.value.find((c) => c.uid === contaUidEditando.value)?.e_fairy);

// Ferramentas do Diagnóstico em curso. Estado de MÓDULO, não do componente:
// a venda leva minutos e o usuário troca de aba enquanto ela roda -- estado no
// componente morreria no `v-if` e o botão voltaria a dizer "Testar Venda" com
// a venda ainda acontecendo.
const testeDeVendaRodando = ref(false);
const amostragemRodando = ref(false);
const conferindoModelos = ref(false);
// O clique de cancelar precisa DE RESPOSTA: sem ela o usuário clica de novo,
// achando que não registrou. O legado desabilitava e trocava o rótulo.
const cancelandoVenda = ref(false);
const cancelandoAmostragem = ref(false);
// O zip dos logs leva de segundos a minutos: sem o botão travado e girando, o
// usuário clicou várias vezes e os zips juntos encheram o disco (24/11/2026).
const gerandoZipDosLogs = ref(false);
// Um pedido por vez: o clique duplo em "Adicionar conta" criava duas contas vazias.
const adicionandoConta = ref(false);

const logs = ref([]);
const logDesde = ref(0);
const filtroContaLog = ref("");
const logDetall = ref(false);
const modoDev = ref(false);

let estadoInterval = null;
let recarregandoRetratos = false;
let logTimeout = null;
let logPollInterval = 300;
// Quantas linhas de log a tela guarda -- o mesmo teto do legado.
const MAXIMO_DE_LINHAS_DO_LOG = 4000;

export function useBot() {
  const { chamar, aguardarPronto } = usePywebview();
  const { t, definirTabelas, definirIdiomaInicial } = useI18n();
  const { toast } = useToast();
  const { confirmar, avisar, deuCerto } = useConfirmar();

  async function inicializar() {
    await aguardarPronto();
    const c = await chamar("obter_constantes");
    if (c) {
      constantes.value = c;
      if (c.traducoes) definirTabelas(c.traducoes);
    }

    const cfg = await chamar("obter_config");
    if (cfg) {
      config.value = cfg;
      if (cfg.idioma) definirIdiomaInicial(cfg.idioma);
    }

    await carregarContas();
    await pollEstado();
    await pollLog();

    if (!estadoInterval) {
      estadoInterval = setInterval(pollEstado, 1500);
    }
  }

  async function carregarContas() {
    const lista = await chamar("obter_contas");
    // Falha na leitura NÃO é lista vazia: a tela mostraria "nenhuma conta".
    if (!Array.isArray(lista)) return;
    contas.value = lista;
    contasCarregadas.value = true;
  }

  async function pollEstado() {
    if (!contasCarregadas.value) await carregarContas();
    const est = await chamar("estado");
    if (est) {
      estado.value = est;
      // RETRATO NOVO (gravado na chegada ao mundo, `core/identidade.py`): a lista
      // de contas é que traz a imagem, então ela é relida só quando a versão muda.
      const retratoNovo = (est.contas || []).some((n) => {
        const c = contas.value.find((x) => x.uid === n.uid);
        return c && (n.retrato_v || 0) !== (c.retrato_v || 0);
      });
      // SENHA ERRADA: o backend desmarcou a conta, e a lista daqui ainda a mostra ativa.
      const desligadaPeloBot = (est.bloqueadas || []).some((b) =>
        contas.value.find((c) => c.uid === b.uid)?.enabled);
      // Uma recarga por vez: a lista embute os PNGs e pode passar de um tick.
      if ((retratoNovo || desligadaPeloBot) && !recarregandoRetratos) {
        recarregandoRetratos = true;
        carregarContas().finally(() => { recarregandoRetratos = false; });
      }
      if (typeof est.modo_dev === "boolean") {
        modoDev.value = est.modo_dev;
      }
    }
  }

  async function pollLog() {
    if (logTimeout) clearTimeout(logTimeout);
    const r = await chamar("puxar_log", logDesde.value);
    // O CURSOR É `total`, o contador ABSOLUTO do backend (`web_app.puxar_log`).
    // Era `r.desde`, chave que o backend não manda: o cursor ficava em 0 e cada
    // poll de 300 ms pedia -- e reempilhava -- o histórico INTEIRO, até 12 000
    // linhas. É o congelamento progressivo que o backend documenta ter
    // consertado, reintroduzido pelo lado de cá.
    // A posição ABSOLUTA da primeira linha que chegou: `puxar_log(desde)` devolve
    // as linhas a partir de `desde`. É ela que vira o `id` de cada linha.
    let inicio = logDesde.value;
    if (r && typeof r.total === "number") {
      // O backend RETROCEDEU (`limpar_log`, ou foi recriado): o que está aqui é
      // fantasma e o cursor antigo pediria linhas que não existem mais.
      if (r.total < logDesde.value) {
        logs.value = [];
        inicio = r.total - (Array.isArray(r.linhas) ? r.linhas.length : 0);
      }
      logDesde.value = r.total;
    }
    if (r && Array.isArray(r.linhas) && r.linhas.length > 0) {
      // O `id` É A CHAVE da linha na tela. Era a posição na lista -- e com a
      // lista no teto cada linha nova empurrava todas uma casa para cima: a
      // chave 0 passava a ser outra linha, e a Vue reescrevia o texto de TODAS
      // a cada poll de 300 ms. Com a posição absoluta, só a linha nova nasce.
      logs.value.push(...r.linhas.map((l, j) => ({ ...l, id: inicio + j })));
      // O TETO É O DO LEGADO (`LOG_CACHE_MAX`), e a poda é UM corte só.
      if (logs.value.length > MAXIMO_DE_LINHAS_DO_LOG) {
        logs.value = logs.value.slice(-MAXIMO_DE_LINHAS_DO_LOG);
      }
      logPollInterval = 300;
    } else {
      // Backoff progressivo até 5000ms
      logPollInterval = Math.min(5000, logPollInterval * 2);
    }
    logTimeout = setTimeout(pollLog, logPollInterval);
  }

  async function adicionarConta() {
    if (adicionandoConta.value) return;
    adicionandoConta.value = true;
    try {
      const r = await chamar("nova_conta");
      if (!deuCerto(r, t("erro_adicionar_conta"))) return;
      // O backend diz se ela nasceu ativa (bot parado) ou desligada (rodando).
      toast(t(r.ativa === false ? "msg_conta_adicionada_inativa" : "msg_conta_adicionada"));
      await carregarContas();
    } finally {
      adicionandoConta.value = false;
    }
  }

  async function removerContaSelecionada() {
    if (!contaUidSelecionado.value) return;
    const sel = contas.value.find((c) => c.uid === contaUidSelecionado.value);
    const rotulo = (sel && (sel.login || sel.nick)) || t("rotulo_esta_conta") || "esta conta";

    const ok = await confirmar(t("confirmar_remover_conta", { rotulo }));
    if (!ok) return;

    const r = await chamar("remover_conta", contaUidSelecionado.value);
    if (!deuCerto(r, t("erro_remover"))) return;
    toast(t("msg_conta_removida") || "Conta removida!");
    contaUidSelecionado.value = null;
    await carregarContas();
  }

  async function ativarConta(uid, ativa) {
    const r = await chamar("ativar_conta", uid, ativa);
    // DESATIVAR um reseter deixa outra conta órfã, e o backend recusa. A caixa
    // volta ao estado real porque a lista é relida do disco, que não mudou.
    if (!deuCerto(r, ativa ? t("erro_ativar") : t("erro_desativar"))) {
      await carregarContas();
      return;
    }
    // Com o bot rodando, ativar uma conta a sobe na hora -- e isso tem de ser
    // dito, senão parece que a caixa só mudou de desenho.
    if (Array.isArray(r.iniciadas) && r.iniciadas.length) {
      toast(t("msg_bot_em_execucao", { contas: r.iniciadas.join(", ") }), "ok");
    }
    await carregarContas();
  }

  async function definirFuncao(uid, qual) {
    const r = await comAvisoDeAjudante("definir_funcao", uid, qual);
    if (!deuCerto(r, t("erro_trocar_funcao"))) {
      // o aviso já saiu; o selo volta ao real na releitura abaixo
    } else if (qual) {
      const rotulo = { bc: "BC", hh: "HH", pcp: "PCP", hollow: "Hollow", cwc: "CWC", app: t("rotulo_modo_app") || "APP", fada_livre: t("aba_fada"), damage: t("aba_damage") }[qual] || qual;
      toast(t("msg_funcao_ligada", { funcao: rotulo }));
    } else {
      toast(t("msg_funcao_desligada"));
    }
    // O ESTADO TAMBÉM, e não só a lista: com a conta rodando, o selo segue o
    // resumo do supervisor, e um resumo que ainda estava a caminho mostraria a
    // função ANTIGA por até 1,5 s -- o clique pareceria não ter pegado.
    await Promise.all([carregarContas(), pollEstado()]);
  }

  // DEVOLVER (29/11/2026): a conta emprestada à Hollow tenta voltar ao spot.
  async function devolver(uid) {
    const r = await chamar("devolver", uid);
    if (r && r.ok) toast(t("msg_devolver_pedido"));
    else avisar((r && r.erro) || t("msg_devolver_nada"));
    await pollEstado();
  }

  async function reordenarContas(novaOrdem) {
    const r = await chamar("reordenar_contas", novaOrdem);
    if (r && r.ok && Array.isArray(r.contas)) {
      contas.value = r.contas;
    } else {
      avisar((r && r.erro) || t("erro_salvar_ordem") || "Erro ao reordenar");
      await carregarContas();
    }
  }

  async function portaoDosItens() {
    const pendentes = await chamar("contas_sem_itens_para_apagar");
    if (!pendentes || !pendentes.length) return [];

    const linhas = pendentes.map((c) => {
      const quem = c.nick || c.login;
      const time = (c.time || []).length
        ? ` — ${t("portao_lixo_time")}: ${c.time.join(", ")}`
        : "";
      return `• ${quem} (${c.lista.toUpperCase()})${time}`;
    });
    const texto = [
      t("portao_lixo_titulo"),
      "",
      ...linhas,
      "",
      t("portao_lixo_como_resolver"),
    ].join("\n");

    if (
      await confirmar(texto, {
        ok: t("btn_iniciar_assim") || "Iniciar assim",
        nao: t("btn_desligar_e_iniciar") || "Desligar e Iniciar",
      })
    ) {
      return [];
    }

    const r = await chamar("desligar_funcao_sem_itens", pendentes.map((c) => c.uid));
    const desligadas = (r && r.desligadas) || [];
    if (desligadas.length) await carregarContas();
    return desligadas;
  }

  // O backend devolve `ajudantes` (contas do Hollow com "pegar as quests"
  // desligado) em vez de começar. Um aviso por conta; a resposta volta na MESMA
  // chamada: "confirmar" segue como ajudante, "ativar" liga as quests da conta.
  async function comAvisoDeAjudante(metodo, ...args) {
    const r = await chamar(metodo, ...args);
    if (!r || !Array.isArray(r.ajudantes)) return r;
    const respostas = {};
    for (const conta of r.ajudantes) {
      const segue = await confirmar(t("hollow_so_ajudante", { conta: conta.login }), {
        ok: t("btn_confirmar"),
        nao: t("btn_ativar_quests"),
      });
      respostas[conta.uid] = segue ? "confirmar" : "ativar";
    }
    const depois = await chamar(metodo, ...args, respostas);
    if (Object.values(respostas).includes("ativar")) await carregarContas();
    return depois;
  }

  async function iniciar() {
    try {
      const desligadas = await portaoDosItens();
      const r = await comAvisoDeAjudante("iniciar");
      if (r && r.ok) {
        const aviso = desligadas.length
          ? " " + t("msg_funcoes_desligadas", { contas: desligadas.join(", ") })
          : "";
        toast(t("msg_bot_iniciado") + aviso, "ok");
      } else if (r && Array.isArray(r.erros) && r.erros.length) {
        // Uma linha por conta com problema: em toast (2,6 s) não dava para ler.
        avisar(`${t("erro_iniciar_detalhe")}:\n\n${r.erros.map((e) => `• ${e}`).join("\n")}`);
      } else {
        deuCerto(r, t("erro_iniciar"));
      }
    } finally {
      await pollEstado();
    }
  }

  async function parar() {
    const r = await chamar("parar");
    if (deuCerto(r, t("erro_parar"))) toast(t("msg_bot_parado"));
    await pollEstado();
  }

  async function pausar() {
    const r = await chamar("pausar");
    if (deuCerto(r, t("erro_pausar"))) toast(t("msg_pausado"));
    await pollEstado();
  }

  async function retomar() {
    const r = await chamar("retomar");
    if (deuCerto(r, t("erro_retomar"))) toast(t("msg_retomado"));
    await pollEstado();
  }

  // -- Log ------------------------------------------------------------------

  async function limparLog() {
    if (!deuCerto(await chamar("limpar_log"), t("erro_generico"))) return;
    logs.value = [];
    logDesde.value = 0;
    toast(t("msg_log_limpo"));
  }

  async function copiarLog() {
    const linhas = filtroContaLog.value
      ? logs.value.filter((l) => l.conta === filtroContaLog.value)
      : logs.value;
    const texto = linhas
      .map((l) => (l.conta ? `[${l.conta}] ${l.linha}` : l.linha))
      .join("\n");
    if (!texto) {
      toast(t("msg_nada_para_copiar"));
      return;
    }
    const ok = await copiarTexto(texto);
    toast(ok ? t("msg_log_copiado") : t("erro_copiar_log"), ok ? "ok" : "erro");
  }

  async function gerarZipDosLogs() {
    if (gerandoZipDosLogs.value) return;
    gerandoZipDosLogs.value = true;
    try {
      const r = await chamar("abrir_pasta_logs");
      if (r && r.ok) toast(t("msg_zip_logs_pronto", { mb: r.mb }), "ok");
      else if (r && r.erro === "sem_espaco") avisar(t("erro_zip_logs_espaco", r));
      else if (!r || r.erro !== "ocupado") toast(t("erro_zip_logs"), "erro");
    } finally {
      gerandoZipDosLogs.value = false;
    }
  }

  async function definirNivelDoLog(detalhado) {
    logDetall.value = !!detalhado;
    await chamar("definir_nivel_log", detalhado ? "DEBUG" : "INFO");
  }

  // -- Diagnóstico ----------------------------------------------------------
  //
  // As três ferramentas EXIGEM conta selecionada e bot PARADO, e por isso o
  // próprio botão vira o cancelar enquanto roda: com o bot parado o "Parar" da
  // barra está desabilitado, e sem isso não haveria como interromper.

  async function testarVenda() {
    if (!contaUidSelecionado.value) {
      toast(t("erro_selecione_conta"), "erro");
      return;
    }
    if (testeDeVendaRodando.value) {
      cancelandoVenda.value = true;
      await chamar("cancelar_teste_venda");
      return;
    }
    testeDeVendaRodando.value = true;
    toast(t("msg_teste_venda_iniciado"));
    // Só resolve quando a venda termina (pode levar minutos). O log continua
    // chegando: o pywebview atende cada chamada numa thread própria.
    const r = await chamar("testar_venda", contaUidSelecionado.value);
    testeDeVendaRodando.value = false;
    cancelandoVenda.value = false;
    if (!r) toast(t("erro_comunicacao"), "erro");
    else if (r.ok) toast(t("msg_teste_concluido", { n: r.vendidos ?? 0 }));
    else toast(`${t("erro_teste")}: ${r.erro || ""}`, "erro");
  }

  async function amostrarCliques() {
    if (!contaUidSelecionado.value) {
      toast(t("erro_selecione_conta"), "erro");
      return;
    }
    if (amostragemRodando.value) {
      cancelandoAmostragem.value = true;
      await chamar("cancelar_amostragem");
      return;
    }
    amostragemRodando.value = true;
    toast(t("msg_amostragem_iniciada"));
    const r = await chamar("amostrar_cliques", contaUidSelecionado.value);
    amostragemRodando.value = false;
    cancelandoAmostragem.value = false;
    if (!r) toast(t("erro_comunicacao"), "erro");
    else if (!r.ok) toast(`${t("erro_amostragem")}: ${r.erro || ""}`, "erro");
    // O veredito vem PRONTO do Python (`amostragem_de_cliques.resumir_curto`),
    // em PT-BR -- mesma pendência do catálogo de log (ver docs/SKILLS.md).
    else toast(r.resumo_curto || t("msg_amostragem_concluida"));
  }

  async function conferirModelosDeExclusao() {
    if (!contaUidSelecionado.value) {
      toast(t("erro_selecione_conta"), "erro");
      return;
    }
    conferindoModelos.value = true;
    toast(t("msg_conferindo_modelos"));
    const r = await chamar("conferir_modelos_de_exclusao", contaUidSelecionado.value);
    conferindoModelos.value = false;
    if (!r) {
      toast(t("erro_comunicacao"), "erro");
      return;
    }
    if (!r.ok) {
      toast(`${t("erro_generico")}: ${r.erro || ""}`, "erro");
      return;
    }
    // Veredito pronto do Python (`afericao.resumir`), em PT-BR.
    toast(r.resumo || t("msg_conferencia_concluida"));
    if (r.arquivo) await chamar("abrir_imagem_da_afericao", r.arquivo);
  }

  async function irPara(secao) {
    if (secao === secaoAtiva.value) return;
    if (antesDeSair && !(await antesDeSair())) return;
    secaoAtiva.value = secao;
  }

  function perguntarAntesDeSair(fn) {
    antesDeSair = fn;
  }

  function abrirEditor(uid, aba = "") {
    abaDoEditor.value = aba;
    contaUidEditando.value = uid;
    modalEditorVisivel.value = true;
  }

  function fecharEditor() {
    modalEditorVisivel.value = false;
    contaUidEditando.value = null;
    carregarContas();
  }

  return {
    constantes,
    config,
    contas,
    contasCarregadas,
    estado,
    secaoAtiva,
    irPara,
    perguntarAntesDeSair,
    contaUidSelecionado,
    contaUidEditando,
    editandoFairy,
    modalEditorVisivel,
    abaDoEditor,
    logs,
    filtroContaLog,
    logDetall,
    modoDev,
    testeDeVendaRodando,
    amostragemRodando,
    conferindoModelos,
    cancelandoVenda,
    cancelandoAmostragem,
    // O cursor ABSOLUTO do log: só cresce enquanto chega linha (volta só se o
    // backend retroceder). É o gatilho certo para "chegou linha nova" -- o
    // tamanho do array para no teto de 1500 e deixaria de avisar.
    logDesde,
    limparLog,
    copiarLog,
    gerarZipDosLogs,
    gerandoZipDosLogs,
    definirNivelDoLog,
    testarVenda,
    amostrarCliques,
    conferirModelosDeExclusao,
    inicializar,
    carregarContas,
    pollEstado,
    adicionarConta,
    adicionandoConta,
    removerContaSelecionada,
    ativarConta,
    definirFuncao,
    devolver,
    reordenarContas,
    iniciar,
    parar,
    pausar,
    retomar,
    abrirEditor,
    fecharEditor,
  };
}
