import { computed, ref } from "vue";
import { usePywebview } from "./usePywebview";
import { useI18n } from "./useI18n";
import { useToast } from "./useToast";
import { useConfirmar } from "./useConfirmar";

/* ===========================================================================
   OS ITENS QUE ESTA CONTA APAGA — a janela de seleção (porte do legado)
   ===========================================================================

   A pasta `data/templates/deletar/` continua dizendo o que PODE ser apagado, e
   é uma só para o bot inteiro. Aqui o usuário marca, conta a conta, o que ela
   apaga de fato.

   O ESTADO EM EDIÇÃO VIVE AQUI, não no disco: `apagaveis` é o que está na
   tela, `guardados` é o que estava salvo quando a janela abriu. A diferença
   entre os dois é a resposta para "tem alteração pendente?" -- e é ela que faz
   o Cancelar perguntar antes de jogar fora meia hora de trabalho. */

const visivel = ref(false);
const uid = ref(null);
const lista = ref("app");
const itens = ref([]);
// O QUE SERÁ APAGADO. Vazio significa "não apaga nada", que é o padrão.
const apagaveis = ref(new Set());
const guardados = ref(new Set());
// O 3º ESTADO DO DADO (só lista "pcp"): dos itens de Dado, os que vão por correio.
// Sempre subconjunto de `apagaveis`: desmarcar o Dado tira o Correio junto.
const correio = ref(new Set());
const guardadosCorreio = ref(new Set());
// Itens de Dado cujo envelope fica travado (o pacote de Courage com "usar pacote" ligado).
const correioIndisponivel = ref(new Set());
// AS CORES QUE APAGAM (0 branco, 1 verde, 2 azul; só APP e HH): a imagem escolhe o
// item, a cor só restringe. Dourado não entra: o jogo não deixa apagar.
const cores = ref(new Set());
const guardadasCores = ref(new Set());
const orfaos = ref(0);
const filtro = ref("todos");
const busca = ref("");
// Quem abriu a janela espera a resposta: a lista salva, ou `null` se cancelou.
let responder = null;

/* `lvl60` PEDE A FAIXA 60–69, e não um item chamado "lvl60". A DEZENA do nível
   é o tier (`Sin63` é tier 6), então "todos os do 60" é busca natural -- e era
   impossível, porque nenhum item se chama lvl60. Só a forma `lvl<n>0` vira
   faixa; `lvl6` continua sendo busca de texto. `\d*` e não `\d+`: "lvl0" é a
   faixa 0–9. TODOS os níveis do rótulo contam ("Cuff lvl52/62" mora nas duas
   faixas: o jogo desenhou uma arte só para os dois tiers). */
function casaNaFaixa(rotulo, termo) {
  const faixa = termo.match(/^lvl(\d*)0$/);
  if (!faixa) return false;
  const niveis = [...rotulo.matchAll(/lvl(\d+(?:\/\d+)*)/g)]
    .flatMap((casa) => casa[1].split("/").map(Number));
  const base = Number(faixa[1] + "0");
  return niveis.some((nivel) => nivel >= base && nivel <= base + 9);
}

// CADA TERMO, EM QUALQUER ORDEM: "robe 68" tem de achar "Robe Wizz lvl68". O
// nome do arquivo entra junto -- saiu do cartão, mas é por onde o dicionário de
// rótulos é editado.
const visiveis = computed(() => {
  const termos = busca.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return itens.value.filter((item) => {
    const apaga = apagaveis.value.has(item.arquivo);
    if (filtro.value === "apaga" && !apaga) return false;
    if (filtro.value === "mantem" && apaga) return false;
    if (!termos.length) return true;
    const alvo = `${item.rotulo || ""} ${item.nome_jogo || ""} ${item.arquivo || ""}`.toLowerCase();
    return termos.every((termo) => alvo.includes(termo) || casaNaFaixa(alvo, termo));
  });
});

const marcados = computed(() => itens.value.filter((i) => apagaveis.value.has(i.arquivo)).length);

const marcadosCorreio = computed(() => correio.value.size);

const diferem = (a, b) => a.size !== b.size || [...a].some((nome) => !b.has(nome));

const sujo = computed(() => diferem(apagaveis.value, guardados.value)
  || diferem(correio.value, guardadosCorreio.value)
  || diferem(cores.value, guardadasCores.value));

export function useLixo() {
  const { chamar } = usePywebview();
  const { t } = useI18n();
  const { toast } = useToast();
  const { confirmar, avisar } = useConfirmar();

  // Abre a janela e devolve uma promessa: a lista SALVA (para o contador do
  // botão), ou `null` quando a janela fecha sem salvar.
  async function abrirLixo(uidConta, qualLista) {
    const d = await chamar("lixo_da_conta", uidConta, qualLista);
    if (!d || !d.ok) {
      avisar((d && d.erro) || t("lixo_indisponivel"));
      return null;
    }
    uid.value = uidConta;
    lista.value = qualLista;
    itens.value = d.itens || [];
    guardados.value = new Set(d.apagaveis || []);
    apagaveis.value = new Set(d.apagaveis || []);
    guardadosCorreio.value = new Set(d.correio || []);
    correio.value = new Set(d.correio || []);
    correioIndisponivel.value = new Set(d.correio_indisponivel || []);
    guardadasCores.value = new Set(d.cores || []);
    cores.value = new Set(d.cores || []);
    orfaos.value = d.orfaos || 0;
    filtro.value = "todos";
    busca.value = "";
    visivel.value = true;
    return new Promise((resolve) => { responder = resolve; });
  }

  function fecharCom(resultado) {
    visivel.value = false;
    if (responder) responder(resultado);
    responder = null;
  }

  // O CARTÃO INTEIRO é o alvo: caixinha de 12px em grade de 208 é erro de
  // pontaria garantido.
  function alternar(item) {
    const novo = new Set(apagaveis.value);
    if (novo.has(item.arquivo)) novo.delete(item.arquivo);
    else novo.add(item.arquivo);
    apagaveis.value = novo;
    soDoDadoVaiPorCorreio();
  }

  // Correio só para quem é Dado: o botão do cartão nem aparece nos outros.
  function alternarCorreio(item) {
    if (!apagaveis.value.has(item.arquivo) || correioIndisponivel.value.has(item.arquivo)) return;
    const novo = new Set(correio.value);
    if (novo.has(item.arquivo)) novo.delete(item.arquivo);
    else novo.add(item.arquivo);
    correio.value = novo;
  }

  function alternarCor(cor) {
    const novo = new Set(cores.value);
    if (novo.has(cor)) novo.delete(cor);
    else novo.add(cor);
    cores.value = novo;
  }

  function soDoDadoVaiPorCorreio() {
    correio.value = new Set([...correio.value].filter((n) => apagaveis.value.has(n)));
  }

  function marcarVisiveis(apagar) {
    const novo = new Set(apagaveis.value);
    for (const i of visiveis.value) {
      if (apagar) novo.add(i.arquivo);
      else novo.delete(i.arquivo);
    }
    apagaveis.value = novo;
    soDoDadoVaiPorCorreio();
  }

  async function salvar() {
    const r = await chamar("salvar_lixo_da_conta", uid.value, lista.value,
      [...apagaveis.value], [...correio.value],
      lista.value === "pcp" ? null : [...cores.value]);
    if (!r || !r.ok) {
      avisar((r && r.erro) || t("lixo_nao_salvou"));
      return;
    }
    guardados.value = new Set(r.apagaveis || []);
    guardadosCorreio.value = new Set(r.correio || []);
    guardadasCores.value = new Set(r.cores || []);
    toast(t("lixo_salvo"), "ok");
    fecharCom(r.apagaveis || []);
  }

  // PERGUNTA ANTES DE JOGAR FORA. Nada mais fecha esta janela -- sem Esc, sem X
  // e sem clique no fundo -- justamente para o descarte ser sempre uma
  // decisão, nunca um escorregão (pedido do usuário, 18/09/2026).
  async function cancelar() {
    if (sujo.value && !(await confirmar(t("lixo_descartar")))) return;
    fecharCom(null);
  }

  // LEVAR A SELEÇÃO PARA OUTRA CONTA OU OUTRA MÁQUINA. O arquivo diz de qual
  // lista ele é: importar um do APP na janela da HH passaria despercebido.
  async function exportar() {
    const r = await chamar("exportar_lixo_da_conta", uid.value, lista.value, [...apagaveis.value]);
    if (!r || r.cancelado) return;
    if (!r.ok) {
      avisar(r.erro || t("lixo_nao_exportou"));
      return;
    }
    toast(t("lixo_exportado", { quantos: r.quantos }), "ok");
  }

  async function importar() {
    const r = await chamar("importar_lixo_da_conta", uid.value, lista.value);
    if (!r || r.cancelado) return;
    if (!r.ok) {
      avisar(r.erro || t("lixo_nao_importou"));
      return;
    }
    // O QUE MUDA, ANTES DE MUDAR. Importar SUBSTITUI, e substituir sem dizer
    // com o que a conta fica é a forma de perder seleção sem perceber.
    const pergunta = t("lixo_confirmar_import", { arquivo: r.quantos, atual: apagaveis.value.size });
    if (!(await confirmar(pergunta))) return;
    apagaveis.value = new Set(r.apagaveis || []);
    soDoDadoVaiPorCorreio();
    const aviso = r.ausentes ? ` · ${r.ausentes} ${t("lixo_ausentes")}` : "";
    toast(t("lixo_importado", { quantos: r.quantos }) + aviso, "ok");
  }

  return {
    visivel,
    lista,
    itens,
    apagaveis,
    correio,
    correioIndisponivel,
    cores,
    marcadosCorreio,
    orfaos,
    filtro,
    busca,
    visiveis,
    marcados,
    sujo,
    abrirLixo,
    alternar,
    alternarCorreio,
    alternarCor,
    marcarVisiveis,
    salvar,
    cancelar,
    exportar,
    importar,
  };
}
