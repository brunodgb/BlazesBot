<template>
  <section class="tela">
    <header class="cabecalho-tela">
      <div>
        <h2 class="titulo-tela">{{ t("titulo_contas") }}</h2>
        <!-- O RESUMO AO VIVO: quantas contas, quantas no ar, quantas caídas. Os
             pontos são os MESMOS das linhas (verde = no ar, vermelho = caiu e
             está voltando), então o número se lê sem legenda. -->
        <p class="subtitulo-tela resumo-contas">
          <span>{{ contas.length === 1 ? t("rotulo_1_conta") : `${contas.length} ${t("rotulo_n_contas")}` }}</span>
          <span v-if="noArContagem.conectadas" class="resumo-vivo" :title="t('dica_no_ar')">
            <span class="ponto-mini ponto-mini-ok" aria-hidden="true"></span>
            <span class="numero">{{ noArContagem.conectadas }}</span>
          </span>
          <span v-if="noArContagem.caidas" class="resumo-vivo" :title="t('dica_conectando')">
            <span class="ponto-mini ponto-mini-err" aria-hidden="true"></span>
            <span class="numero">{{ noArContagem.caidas }}</span>
          </span>
          <span v-if="noArContagem.problemas" class="resumo-vivo" :title="t('dica_contas_com_problema')">
            <span class="ponto-mini ponto-mini-aviso" aria-hidden="true"></span>
            <span class="numero">{{ noArContagem.problemas }}</span>
          </span>
        </p>
      </div>
      <div class="acoes-tela">
        <!-- GRAVA ONDE CADA JANELA DO JOGO ESTÁ (todas as abertas, de uma vez);
             cada abertura do cliente a devolve lá. `bot/posicao_da_janela.py`. -->
        <button
          type="button"
          class="botao botao-fantasma"
          :title="t('dica_salvar_posicoes')"
          @click="salvarPosicoes"
        >
          <PhFrameCorners :size="15" />{{ t("btn_salvar_posicoes") }}
        </button>
        <!-- O DESFAZER do de cima: só ícone, e só quando há posição salva. -->
        <button
          v-if="temPosicaoSalva"
          type="button"
          class="botao botao-fantasma"
          :title="t('dica_remover_posicoes')"
          :aria-label="t('dica_remover_posicoes')"
          @click="removerPosicoes"
        >
          <PhEraser :size="15" />
        </button>
        <button type="button" class="botao botao-primario" :disabled="adicionandoConta" @click="adicionarConta">
          <PhPlus :size="15" weight="bold" />{{ semGlifo(t("btn_adicionar_conta")) }}
        </button>
      </div>
    </header>

    <!-- QUEM PRECISA DE VOCÊ, com o motivo escrito. Na linha ele só cabe num
         balão, e a conta com senha errada ainda fica apagada (o bot a desativa).
         Fora da tabela, a linha segue com os canais dela. Sem aviso, some. -->
    <section v-if="avisos.length" class="faixa-avisos" role="status">
      <h3 class="faixa-avisos-titulo">
        {{ avisos[0].espera ? t("faixa_titulo_voce") : t("faixa_titulo_problema") }}
      </h3>
      <ul class="faixa-avisos-lista scroll-thin">
        <li v-for="a in avisos" :key="a.uid">
          <span class="ponto-mini ponto-mini-aviso" aria-hidden="true"></span>
          <b class="truncate">{{ a.nome }}</b>
          <span class="faixa-avisos-motivo">{{ a.texto }}</span>
          <button v-if="a.devolver" type="button" class="botao botao-sm botao-secundario"
                  :title="t('btn_devolver_title')" @click="devolver(a.uid)">{{ t("btn_devolver") }}</button>
          <button v-else-if="a.espera" type="button" class="botao botao-sm botao-secundario"
                  @click="abrirEditor(a.uid, 'personagem')"><PhPencilSimple :size="14" />{{ t("btn_editar") }}</button>
        </li>
      </ul>
    </section>

    <div class="painel painel-tabela">
      <!-- A tabela rola por dentro e o cabeçalho fica fixo (thead sticky). -->
      <div class="rolagem-tabela scroll-thin">
        <table class="tabela tabela-contas">
          <thead>
            <tr>
              <!-- Sem rótulo: "Ordem" só ocuparia largura para dizer o que a alça diz. -->
              <th class="col-alca" :aria-label="t('aria_ordem')"></th>
              <th class="col-ativa">{{ t("col_ativa") }}</th>
              <th>{{ t("col_login") }}</th>
              <th class="col-senha">{{ t("col_senha") }}</th>
              <!-- RUN só se preenche para quem roda CAVE: o APP é macro de
                   teclado, não tem "run", e um número ali seria mentira. -->
              <th class="col-run">{{ t("col_run") }}</th>
              <th class="col-servidor">{{ t("col_servidor") }}</th>
              <th class="col-posicao">{{ t("col_posicao") }}</th>
              <th class="col-funcao">{{ t("col_funcao") }}</th>
              <th class="col-editar">{{ t("col_editar") }}</th>
            </tr>
          </thead>

          <!-- O ESQUELETO até a ponte responder, com o desenho das colunas de
               verdade: a tabela nasce no lugar em vez de pular quando chega. -->
          <tbody v-if="!contasCarregadas" aria-hidden="true">
            <tr v-for="n in 7" :key="'esqueleto-' + n" class="linha-esqueleto">
              <td v-for="(largura, c) in LARGURAS_DO_ESQUELETO" :key="c">
                <span class="esqueleto" :style="{ width: largura + 'px' }"></span>
              </td>
            </tr>
          </tbody>

          <tbody v-else ref="corpo">
            <template v-for="item in linhas" :key="item.chave">
              <!-- CABEÇALHO DE GRUPO. O grupo é rótulo de organização do usuário
                   (`Account.grupo`) e NÃO é time nenhum. O "sem grupo" só ganha
                   cabeçalho depois de já ter havido um grupo: sem ele, as contas
                   sem grupo que vêm depois pareciam pertencer ao grupo de cima. -->
              <tr
                v-if="item.tipo === 'grupo'"
                :class="item.grupo ? 'linha-grupo' : 'linha-grupo linha-sem-grupo'"
                :data-grupo="item.grupo"
              >
                <td :colspan="COLUNAS">
                  <span class="grupo-rotulo">{{ item.grupo || t("rotulo_sem_grupo") }}</span>
                  <span class="grupo-contagem">{{
                    item.contagem === 1 ? t("rotulo_1_conta") : `${item.contagem} ${t("rotulo_n_contas")}`
                  }}</span>
                </td>
              </tr>

              <!-- QUATRO ESTADOS, QUATRO CANAIS -- eles coexistem, então nenhum
                   disputa o recurso visual de outro:
                     selecionada -> barra na borda esquerda (`linha-ativa`)
                     inativa     -> opacidade reduzida (`linha-inativa`)
                     rodando     -> ponto ao lado do login
                     parada      -> nenhum enfeite, que é o normal -->
              <tr
                v-else
                :data-uid="item.c.uid"
                :data-login="item.c.login || ''"
                :class="{
                  'linha-ativa': item.c.uid === contaUidSelecionado,
                  'linha-inativa': !item.c.enabled,
                  'linha-no-ar': !!noAr(item.c),
                }"
                @click="aoClicarLinha(item.c.uid, $event)"
              >
                <td class="ctr cel-alca">
                  <span
                    class="alca-arraste"
                    :title="t('dica_arraste_reordenar')"
                    @pointerdown="aoPegarAlca($event, item.c.uid)"
                  ><PhDotsSixVertical :size="16" weight="bold" /></span>
                </td>

                <td class="ctr">
                  <!-- INTERRUPTOR, e não caixa: ativar tem efeito NA HORA (com o
                       bot rodando, a conta sobe). O label é o alvo de 28x28 --
                       a WCAG 2.5.8 pede 24x24. -->
                  <label class="alvo-caixa" :title="t('dica_conta_ativa')">
                    <input
                      type="checkbox"
                      role="switch"
                      class="interruptor"
                      :checked="item.c.enabled"
                      :aria-label="t('dica_conta_ativa')"
                      @change="alternarAtiva(item.c, $event)"
                    />
                  </label>
                </td>

                <!-- O FLEX MORA NUM INVÓLUCRO, não no `<td>`: `display: flex` na
                     própria célula (como no legado) a tira do layout de tabela, e
                     o fio de baixo dela desalinhava do resto da linha. -->
                <td>
                  <div class="cel-login">
                  <!-- MINIATURA do retrato, com a classe no balão. O slot existe
                       mesmo sem retrato, para os logins não saltarem. -->
                  <img
                    v-if="item.c.retrato"
                    class="mini-retrato"
                    :src="item.c.retrato"
                    :title="item.c.classe || null"
                    alt=""
                  />
                  <span v-else class="mini-retrato" aria-hidden="true"></span>
                  <!-- SELO DO HOLLOW (usuário, 10/12/2026): quantos Hollow a conta fez
                       hoje; em vermelho quando nenhum. Entre a foto e o ponto (usuário, 10/12/2026); sem selo, a vaga fica, para os logins não saltarem. O backend decide quem tem
                       (nível lido acima de 75, fora do APP); o resto vai no balão. -->
                  <span
                    v-if="seloHollow(item.c)"
                    class="hollow-do-dia"
                    :class="{ 'hollow-do-dia-falta': !seloHollow(item.c).feitas }"
                    role="img"
                    :aria-label="dicaHollow(item.c)"
                    :data-ajuda="dicaHollow(item.c)"
                  >H{{ seloHollow(item.c).feitas }}</span>
                  <span v-else class="hollow-do-dia hollow-do-dia-vaga" aria-hidden="true"></span>
                  <!-- O PONTO diz o estado da CONTA (ver `luzDe`): verde = personagem
                       no mundo; vermelho = fora do mundo, abrindo ou reconectando;
                       amarelo piscando = parada por problema que o bot tenta
                       resolver; amarelo fixo = parada até você agir; oculto =
                       desativada, com o espaço reservado para os logins não saltarem. -->
                  <span
                    class="conta-ao-vivo"
                    :class="classeAoVivo(item.c)"
                    role="img"
                    :title="dicaAoVivo(item.c)"
                    :aria-label="dicaAoVivo(item.c) || null"
                    :aria-hidden="dicaAoVivo(item.c) ? 'false' : 'true'"
                  ></span>
                  <input
                    type="text"
                    class="cel-texto"
                    :value="valorDoCampo(item.c, 'login')"
                    placeholder="—"
                    :aria-label="nomeDoCampo('col_login', item.c)"
                    spellcheck="false"
                    @input="anotarRascunho(item.c, 'login', $event)"
                    @change="salvarLogin(item.c, $event)"
                    @keydown="teclaNoCampo($event, item.c, 'login')"
                  />
                  </div>
                </td>

                <td>
                  <!-- A senha real NUNCA sai do Python (DPAPI): só o indicador de
                       que existe uma gravada. Digitar aqui grava; vazio mantém. -->
                  <input
                    type="password"
                    class="cel-texto cel-senha"
                    :class="{ 'tem-senha': item.c.tem_senha }"
                    :value="valorDoCampo(item.c, 'senha')"
                    :aria-label="nomeDoCampo('col_senha', item.c)"
                    :placeholder="item.c.tem_senha ? '••••' : t('ph_nova')"
                    :title="item.c.tem_senha ? t('dica_senha_gravada') : t('dica_sem_senha_gravada')"
                    @input="anotarRascunho(item.c, 'senha', $event)"
                    @change="salvarSenha(item.c, $event)"
                    @keydown="teclaNoCampo($event, item.c, 'senha')"
                  />
                </td>

                <td class="ctr cel-run">
                  <!-- PARADA: online e SEM farmar (personagem errado, freio das
                       mortes) -- o selo toma o lugar do número, porque a conta não
                       está fazendo runs. Antes a linha ficava verde igual a uma
                       farmando. Ao lado do login ele espremia o nome até sumir. -->
                  <!-- ÍCONE, não a palavra (19/10/2026): "PARADA" tinha 54px e
                       segurava a coluna larga; a bolinha amarela já diz que
                       parou, e o motivo está no balão. -->
                  <span
                    v-if="motivoDaParada(item.c)"
                    class="selo-parada"
                    role="img"
                    :aria-label="t('selo_parada')"
                    :data-ajuda="t('dica_conta_parada', { motivo: motivoDaParada(item.c) })"
                  ><PhPauseCircle :size="15" weight="fill" /></span>
                  <!-- O NÚMERO ROLA como um contador quando uma run fecha: o olho
                       vê QUAL conta acabou de terminar, sem ler a coluna inteira. -->
                  <span v-else class="contador">
                    <Transition name="contador">
                      <span :key="textoRuns(item.c)" class="conta-runs" :title="dicaRuns(item.c)">{{
                        textoRuns(item.c)
                      }}</span>
                    </Transition>
                  </span>
                </td>

                <td>
                  <select
                    class="cel-opt cel-opt-largo"
                    :value="item.c.server || ''"
                    :aria-label="nomeDoCampo('col_servidor', item.c)"
                    @change="salvarServidor(item.c, $event)"
                  >
                    <option v-for="s in servidoresDa(item.c)" :key="s" :value="s">{{ s }}</option>
                  </select>
                </td>

                <td class="cel-posicao">
                  <select
                    class="cel-opt"
                    :value="item.c.position || 'Center'"
                    :aria-label="nomeDoCampo('col_posicao', item.c)"
                    @change="salvarPosicao(item.c, $event)"
                  >
                    <option v-for="p in POSICOES" :key="p" :value="p">{{ p }}</option>
                  </select>
                </td>

                <td class="cel-funcao">
                  <div class="selos-funcao" :class="{ 'selos-so-login': soLogin(item.c) }">
                    <!-- UM RÁDIO por função, com `name` por conta. O `@click.prevent`
                         no label é o conserto ESTRUTURAL da corrida que derrubou o
                         legado duas vezes: o navegador nunca marca o rádio sozinho,
                         quem decide é o estado. Clicar no ligado desliga ("nenhuma
                         função" é estado válido). `.stop`: escolher função não é
                         selecionar a linha. -->
                    <label
                      v-for="eco in ecossistemas"
                      :key="eco.acao"
                      class="selo"
                      :class="['selo-' + eco.acao, { acendeu: acendeu === item.c.uid + ':' + eco.acao }]"
                      :title="eco.titulo"
                      @click.prevent.stop="alternarFuncao(item.c, eco.acao)"
                    >
                      <input
                        type="radio"
                        class="selo-caixa"
                        :name="'funcao-' + item.c.uid"
                        :checked="funcaoVisivel(item.c) === eco.acao"
                      />
                      <span class="selo-sigla">{{ eco.sigla }}</span>
                    </label>
                    <!-- O SLOT DO ESTADO existe SEMPRE, mesmo vazio, com largura
                         fixa: é ele que impede o rótulo de reorganizar a tabela
                         inteira. SÓ "segue" (usuário,
                         19/10/2026): o nome do líder ia no selo e roubava a largura
                         do campo de login; agora ele mora no balão. -->
                    <span
                      class="selo-estado"
                      :class="{ 'selo-seguindo': seguindo(item.c) }"
                      :data-ajuda="seguindo(item.c) ? t('dica_seguindo', { lider: lider(item.c) }) : null"
                    >{{ seguindo(item.c) ? t("rotulo_segue") : soLogin(item.c) ? t("rotulo_so_login") : "" }}</span>
                  </div>
                </td>

                <td class="ctr cel-editar">
                  <button
                    type="button"
                    class="botao botao-sm botao-fantasma bt-editar"
                    @click.stop="abrirEditor(item.c.uid)"
                  >
                    <PhPencilSimple :size="14" />{{ t("btn_editar") }}
                  </button>
                </td>
              </tr>
            </template>
          </tbody>
        </table>

        <!-- NENHUMA CONTA AINDA: o convite no lugar da tabela vazia, com a ação
             que resolve -- e não uma tabela só de cabeçalho. -->
        <div v-if="contasCarregadas && !contas.length" class="vazio-contas">
          <span class="vazio-icone"><PhGameController :size="30" weight="duotone" /></span>
          <p class="vazio-contas-texto">{{ t("vazio_contas") }}</p>
          <button type="button" class="botao botao-primario" :disabled="adicionandoConta" @click="adicionarConta">
            <PhPlus :size="15" weight="bold" />{{ semGlifo(t("btn_adicionar_conta")) }}
          </button>
        </div>
      </div>
    </div>

    <!-- V2: o painel da conta selecionada, embaixo da tabela. -->
    <PainelDaConta v-if="contas.length" />
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref } from "vue";
import PainelDaConta from "./PainelDaConta.vue";
import {
  PhDotsSixVertical,
  PhEraser,
  PhFrameCorners,
  PhGameController,
  PhPauseCircle,
  PhPencilSimple,
  PhPlus,
} from "@phosphor-icons/vue";
import { useBot } from "../../composables/useBot";
import { useI18n } from "../../composables/useI18n";
import { usePywebview } from "../../composables/usePywebview";
import { useToast } from "../../composables/useToast";
import { useConfirmar } from "../../composables/useConfirmar";

const {
  contas,
  contasCarregadas,
  constantes,
  estado,
  contaUidSelecionado,
  adicionarConta,
  adicionandoConta,
  ativarConta,
  definirFuncao,
  reordenarContas,
  carregarContas,
  abrirEditor,
  devolver,
} = useBot();
const { t, semGlifo } = useI18n();
const { chamar } = usePywebview();
const { toast } = useToast();

async function salvarPosicoes() {
  const r = await chamar("salvar_posicoes_das_janelas");
  if (r && r.ok) toast(t("msg_posicoes_salvas", { n: r.salvas.length }), "ok");
  else if (r) toast(t("msg_posicoes_nenhuma"), "erro");
  else deuCerto(r, t("erro_salvar"));
  await carregarContas();
}

const temPosicaoSalva = computed(() => contas.value.some((c) => c.janela_x != null));

async function removerPosicoes() {
  const ok = await confirmar(t("confirmar_remover_posicoes"),
    { ok: t("btn_remover_posicoes"), nao: t("btn_cancelar") });
  if (!ok) return;
  const r = await chamar("remover_posicoes_das_janelas");
  if (deuCerto(r, t("erro_remover"))) toast(t("msg_posicoes_removidas"), "ok");
  await carregarContas();
}
const { confirmar, deuCerto } = useConfirmar();

// O `colspan` do cabeçalho de grupo tem de cobrir TODAS as colunas. Num lugar
// só -- e mesmo assim já saiu de sincronia uma vez: a coluna da HH entrou e
// ninguém somou aqui, e o erro é silencioso.
const COLUNAS = 9;
const POSICOES = ["Left", "Center", "Right"];
// Uma barra por coluna, na largura aproximada do conteúdo real dela.
const LARGURAS_DO_ESQUELETO = [12, 30, 120, 34, 16, 130, 58, 104, 58];
// Quanto dura o "acendeu" do selo recém-clicado -- a duração da animação dele.
const DURACAO_DO_ACENDER_MS = 260;

// -- Linhas: cabeçalhos de grupo intercalados com as contas ------------------

const linhas = computed(() => {
  const saida = [];
  let grupoDesenhado = null;
  let jaTeveGrupo = false;
  for (const c of contas.value) {
    const grupo = (c.grupo || "").trim();
    if (grupo !== grupoDesenhado) {
      grupoDesenhado = grupo;
      if (grupo || jaTeveGrupo) {
        // Conta as do MESMO rótulo na lista inteira, não só neste bloco: o
        // mesmo grupo pode aparecer em dois pedaços depois de um arraste.
        const contagem = contas.value.filter((x) => (x.grupo || "").trim() === grupo).length;
        saida.push({ tipo: "grupo", chave: `g:${saida.length}:${grupo}`, grupo, contagem });
      }
      if (grupo) jaTeveGrupo = true;
    }
    saida.push({ tipo: "conta", chave: c.uid, c });
  }
  return saida;
});

// -- O resumo do supervisor, por uid ----------------------------------------
//
// `estado().contas` só traz conta EM EXECUÇÃO. É por uid, nunca por login: o
// login é campo livre, e dois iguais faziam a busca acertar a primeira linha.
const noArPorUid = computed(() => {
  const mapa = new Map();
  for (const c of estado.value.contas || []) if (c.uid) mapa.set(c.uid, c);
  return mapa;
});
const noAr = (c) => noArPorUid.value.get(c.uid) || null;
const seloHollow = (c) => noAr(c)?.hollow || null;
function dicaHollow(c) {
  const s = seloHollow(c);
  if (!s) return null;
  const situacao = (feita) => t(feita ? "hollow_feita" : "hollow_falta");
  return t(s.feitas ? "dica_selo_hollow" : "dica_selo_hollow_falta", {
    feitas: s.feitas, limite: s.limite, lw: situacao(s.lw), ss: situacao(s.ss),
  });
}

// A LUZ DA CONTA, numa função só -- a ordem É a regra (usuário, 13/10/2026):
// parada que só você resolve (amarelo fixo) > problema que o bot tenta
// resolver (amarelo piscando) > fora do mundo (vermelho) > no ar (verde). Quem
// decide cada sinal é o backend; aqui só se escolhe qual aparece.
const luzDe = (n) => (n.parada ? "travada" : n.problema ? "problema" : n.conectada ? "no-ar" : "caida");

const noArContagem = computed(() => {
  const contagem = { conectadas: 0, caidas: 0, problemas: 0 };
  for (const n of noArPorUid.value.values()) {
    const luz = luzDe(n);
    if (luz === "no-ar") contagem.conectadas++;
    else if (luz === "caida") contagem.caidas++;
    else contagem.problemas++;
  }
  return contagem;
});

// OS AVISOS DA FAIXA: primeiro quem espera você, depois quem o bot tenta resolver.
const avisos = computed(() => {
  const nomeDe = (uid) => {
    const c = contas.value.find((x) => x.uid === uid);
    return (c && (c.nick || c.login)) || "—";
  };
  const bloqueadas = estado.value.bloqueadas || [];
  const jaListada = new Set(bloqueadas.map((b) => b.uid));
  const outras = (estado.value.contas || []).filter(
    (n) => !jaListada.has(n.uid) && (n.parada || n.problema));
  return [
    ...bloqueadas.map((b) => ({
      uid: b.uid, nome: nomeDe(b.uid), espera: true,
      texto: t("faixa_conta_desligada", { motivo: b.motivo }),
    })),
    ...outras.map((n) => ({
      uid: n.uid, nome: nomeDe(n.uid), espera: !!n.parada, devolver: !!n.devolver,
      texto: n.parada || t("dica_conta_com_problema", { motivo: n.problema }),
    })),
  ].sort((a, b) => b.espera - a.espera);
});

function motivoDaParada(c) {
  const n = noAr(c);
  return n && n.parada ? n.parada : "";
}

function classeAoVivo(c) {
  const n = noAr(c);
  return n ? luzDe(n) : "parada";
}

function dicaAoVivo(c) {
  const n = noAr(c);
  if (!n) return "";
  const luz = luzDe(n);
  if (luz === "travada") return t("dica_conta_parada", { motivo: n.parada });
  if (luz === "problema") return t("dica_conta_com_problema", { motivo: n.problema });
  if (luz === "no-ar") return t("dica_no_ar");
  return n.relogando ? t("dica_reconectando", { n: n.relogins || 1 }) : t("dica_conectando");
}

// A CONTAGEM é só de cave, e vem do RESUMO (o que a conta faz AGORA). Conta
// parada ou fora da cave mostra VAZIO: zero diria "rodou e não fechou nenhuma".
function textoRuns(c) {
  const n = noAr(c);
  return n && (n.farm || n.farm_hh) ? String(n.runs || 0) : "";
}

function dicaRuns(c) {
  const n = noAr(c);
  return n && (n.farm || n.farm_hh) ? t("dica_runs_fechadas", { n: n.runs || 0 }) : null;
}

// -- Função ------------------------------------------------------------------

function trocaFuncao() {
  return "\n\n" + t("dica_troca_funcao_1") + "\n" + t("dica_troca_funcao_2");
}

// O SELO DO PCP: escondido de 21/10/2026 a 30/11/2026, enquanto a função não
// estava completa; o usuário pediu de volta para ativar o PCP pela tela.
// Desligar = esconder de todas, e baixar `--funcoes-na-coluna` em style.css.
const MOSTRAR_FUNCAO_PCP = true;

// Computado, não constante: os títulos dependem do idioma e têm de ser
// refeitos quando ele troca.
const ecossistemas = computed(() => [
  { acao: "hh", sigla: "HH", titulo: t("dica_eco_hh_1") + "\n" + t("dica_eco_hh_2") + trocaFuncao() },
  { acao: "bc", sigla: "BC", titulo: t("dica_eco_bc") + trocaFuncao() },
  { acao: "hollow", sigla: "HOLLOW", titulo: t("dica_eco_hollow") + trocaFuncao() },
  { acao: "cwc", sigla: "CWC", titulo: t("dica_eco_cwc") + trocaFuncao() },
  { acao: "pcp", sigla: "PCP", titulo: t("dica_eco_pcp") + trocaFuncao() },
  { acao: "app", sigla: "APP", titulo: t("dica_eco_app") + trocaFuncao() },
].filter((eco) => eco.acao !== "pcp" || MOSTRAR_FUNCAO_PCP));

// O SELO SEGUE O RESUMO quando a conta roda, e não o disco: o backend pode
// desligar a função sozinho (a conta tentou vender sem tecla de retorno).
function funcaoDe(c) {
  const n = noAr(c);
  return n && typeof n.funcao === "string" ? n.funcao : c.funcao || "";
}

// O SELO QUE ACABOU DE ACENDER dá um pulinho -- só ele, e só no clique. Um
// seletor CSS de "está ligado" animaria TODOS os selos ligados cada vez que a
// aba abre, e a tela nasceria piscando.
const acendeu = ref("");
let apagarAcendeu = null;

// TROCAR DE FUNÇÃO COM A CONTA RODANDO PERGUNTA ANTES (usuário, 21/10/2026:
// "para não ocorrer miss click"): a volta em andamento é perdida. Só a TROCA de
// uma função para outra, com o bot iniciado — ligar numa conta sem função e
// desligar seguem direto. Cancelar = não chamar o backend; nada a desfazer.
async function confirmarATroca(c, acao) {
  const atual = funcaoDe(c);
  if (!estado.value.rodando || !atual || atual === acao) return true;
  const nome = (f) => ({ pcp: "PCP" })[f] || ecossistemas.value.find((e) => e.acao === f)?.sigla || f;
  return confirmar(
    t("confirmar_trocar_funcao", { conta: c.login || c.nick || "", de: nome(atual), para: nome(acao) }),
    { ok: t("btn_trocar_funcao", { para: nome(acao) }), nao: t("btn_manter_funcao", { de: nome(atual) }) },
  );
}

async function alternarFuncao(c, acao) {
  const ligando = funcaoVisivel(c) !== acao;
  if (ligando && !(await confirmarATroca(c, acao))) return;
  if (ligando) {
    acendeu.value = `${c.uid}:${acao}`;
    clearTimeout(apagarAcendeu);
    apagarAcendeu = setTimeout(() => { acendeu.value = ""; }, DURACAO_DO_ACENDER_MS);
  }
  definirFuncao(c.uid, ligando ? acao : "");
}

const lider = (c) => (c.lider_do_hollow || c.lider_do_time || "").trim();
// "segue X" só vem preenchido quando o líder está com o APP LIGADO -- o
// backend já filtra (`BotConfig.lideres_do_time_do_app`). O membro do Hollow
// (e LW) também só "segue" (usuário, 28/11/2026), mesmo com a função Hollow
// que a líder liga nele: o selo HOL fica para a líder.
const seguindo = (c) => !!(c.lider_do_hollow || "").trim() || (!funcaoDe(c) && !!lider(c));
const soLogin = (c) => !funcaoDe(c) && !lider(c);
const funcaoVisivel = (c) => (seguindo(c) ? "" : funcaoDe(c));

// -- Campos inline -----------------------------------------------------------

// O nome do campo para o leitor de tela: a coluna e de quem é a linha.
const nomeDoCampo = (coluna, c) => `${t(coluna)}: ${c.nick || c.login || t("rotulo_conta_nova")}`;

const servidores = computed(() => constantes.value.servidores || []);

// A conta com servidor fora da lista canônica entra no topo da lista dela --
// sem isso o select mostraria o primeiro servidor da lista, que não é o dela.
function servidoresDa(c) {
  const lista = servidores.value.slice();
  if (c.server && !lista.includes(c.server)) lista.unshift(c.server);
  return lista;
}

async function alternarAtiva(c, ev) {
  const caixa = ev.target;
  await ativarConta(c.uid, caixa.checked);
  // RECUSADO: o valor lido de novo é igual ao de antes, e o Vue não reescreve o
  // que não mudou -- a caixa ficaria no lado errado.
  caixa.checked = !!contas.value.find((x) => x.uid === c.uid)?.enabled;
}

// RASCUNHO DO QUE ESTÁ SENDO DIGITADO (usuário, 24/11/2026). A linha se redesenha
// a cada poll de 1,5 s e o Vue reaplica o `value` do input nesse redesenho: sem
// isto, o que a pessoa digitava voltava ao salvo enquanto ela pensava. O
// rascunho vale até o `change` (clicar fora ou Enter grava) ou o Esc (desfaz).
const rascunhos = reactive({});
const chaveDoRascunho = (c, campo) => `${c.uid}:${campo}`;
function valorDoCampo(c, campo) {
  const r = rascunhos[chaveDoRascunho(c, campo)];
  return r !== undefined ? r : campo === "senha" ? "" : c.login || "";
}
function anotarRascunho(c, campo, ev) {
  rascunhos[chaveDoRascunho(c, campo)] = ev.target.value;
}

async function salvarLogin(c, ev) {
  const chave = chaveDoRascunho(c, "login");
  const novo = ev.target.value.trim();
  if (!novo || novo === (c.login || "")) {
    delete rascunhos[chave];
    ev.target.value = c.login || "";
    return;
  }
  try {
    const r = await chamar("definir_login", c.uid, novo);
    if (deuCerto(r, t("erro_salvar"))) toast(t("msg_login_atualizado"));
    await carregarContas();
  } finally {
    delete rascunhos[chave];   // só agora: antes, o login velho piscaria no campo
  }
}

async function salvarSenha(c, ev) {
  delete rascunhos[chaveDoRascunho(c, "senha")];
  // Sem `trim`: a senha pode ter espaço no começo ou no fim.
  const senha = ev.target.value;
  ev.target.value = "";
  if (!senha) return; // vazio = mantém a atual
  const r = await chamar("definir_senha", c.uid, senha);
  if (!deuCerto(r, t("erro_salvar"))) return;
  toast(t("msg_senha_gravada"));
  await carregarContas();
}

// Enter grava na hora (o blur dispara o `change`); Esc desfaz e sai.
function teclaNoCampo(ev, c, campo) {
  if (ev.key === "Enter") {
    ev.preventDefault();
    ev.target.blur();
  } else if (ev.key === "Escape") {
    ev.preventDefault();
    delete rascunhos[chaveDoRascunho(c, campo)];
    ev.target.value = valorDoCampo(c, campo);
    ev.target.blur();
  }
}

async function salvarServidor(c, ev) {
  const valor = ev.target.value;
  const r = await chamar("definir_servidor", c.uid, valor);
  if (!deuCerto(r, t("erro_salvar"))) {
    ev.target.value = c.server || "";   // a lista volta ao que está gravado
    return;
  }
  c.server = valor;
  toast(`${t("rotulo_servidor")}: ${valor}`);
}

async function salvarPosicao(c, ev) {
  const valor = ev.target.value;
  const r = await chamar("definir_posicao", c.uid, valor);
  if (!deuCerto(r, t("erro_salvar"))) {
    ev.target.value = c.position || "Center";   // a lista volta ao que está gravado
    return;
  }
  c.position = valor;
  toast(`${t("rotulo_posicao")}: ${valor}`);
}

// Clique na linha seleciona para remover -- mas não em controle nenhum. O label
// conta como controle: o clique nele chega à linha ANTES do clique sintético
// no input, e sem isso marcar "Ativa" também selecionava a linha.
function aoClicarLinha(uid, ev) {
  if (ev.target.closest("input,button,select,label")) return;
  contaUidSelecionado.value = contaUidSelecionado.value === uid ? null : uid;
}

// -- Arraste para reordenar ---------------------------------------------------
//
// Pointer Events, não HTML5 DnD: a alça dispara o arraste (DnD nativo em `<tr>`
// sai deformado e não aceita placeholder entre linhas), e zero dependência --
// o WebView2 abre por `file://`, onde CDN não carrega.
//
// O DOM só muda no SOLTAR: durante o arraste o feedback é `transform`, que não
// custa reflow. E grava na hora, sem debounce -- debounce é o que perde a
// última alteração quando a janela fecha.

// Abaixo disto é clique: sem a folga, clicar na alça reordenava por tremor.
const FOLGA_PARA_ARRASTAR = 4;
const corpo = ref(null);
let arraste = null;

function aoPegarAlca(ev, uid) {
  if (ev.button !== 0 || arraste) return; // UM arraste por vez
  const tbody = corpo.value;
  if (!tbody) return;
  ev.preventDefault();

  const linhasConta = [...tbody.querySelectorAll("tr[data-uid]")];
  const linha = linhasConta.find((l) => l.dataset.uid === uid);
  if (!linha) return;

  // RÉGUA DO TBODY INTEIRO, cabeçalhos incluídos, medida UMA vez: durante o
  // arraste as linhas estão deslocadas e medir de novo leria a posição fingida.
  // É a posição real do ponteiro contra estas faixas que diz que a conta caiu
  // ABAIXO de um cabeçalho -- o gesto de soltar como PRIMEIRA de outro grupo.
  const faixas = [...tbody.querySelectorAll("tr")].map((tr) => {
    const r = tr.getBoundingClientRect();
    return {
      topo: r.top,
      base: r.bottom,
      conta: tr.hasAttribute("data-uid"),
      grupo: tr.classList.contains("linha-grupo") ? tr.dataset.grupo || "" : null,
    };
  });

  const alca = ev.currentTarget;
  arraste = {
    pointerId: ev.pointerId,
    alca,
    linha,
    y0: ev.clientY,
    movendo: false,
    faixas,
    alturas: linhasConta.map((l) => l.getBoundingClientRect().height),
    linhas: linhasConta,
    de: linhasConta.indexOf(linha),
    para: linhasConta.indexOf(linha),
    grupoDestino: (contas.value.find((c) => c.uid === uid) || {}).grupo || "",
  };
  // OUVINTES ANTES DA CAPTURA. `setPointerCapture` LANÇA quando o navegador não
  // reconhece o ponteiro (caneta/toque em caso raro, ou evento sintético); com
  // a captura primeiro, a exceção deixava a alça sem ouvinte E o `arraste`
  // preenchido -- e a guarda "um arraste por vez" bloqueava todos os próximos.
  // Sem a captura o arraste ainda funciona enquanto o ponteiro estiver na alça.
  alca.addEventListener("pointermove", aoMoverArraste);
  alca.addEventListener("pointerup", aoSoltarLinha);
  alca.addEventListener("pointercancel", limparArraste);
  try {
    alca.setPointerCapture(ev.pointerId);
  } catch (_) {
    // segue sem captura
  }
}

// Onde a conta cai e em que grupo entra: `grupo` é o do ÚLTIMO CABEÇALHO acima
// do ponteiro, não o da vizinha -- a vizinha de cima de quem é solto como
// primeira de outro grupo é a última do grupo ANTERIOR.
function destinoDoArraste(clientY) {
  const { faixas, de, linhas: ls } = arraste;
  let contasAntes = 0;
  let grupo = "";
  let passou = 0;
  for (const f of faixas) {
    if (clientY < (f.topo + f.base) / 2) break;
    passou++;
    if (f.grupo !== null) grupo = f.grupo;
    else if (f.conta) contasAntes++;
  }
  if (!passou) {
    const primeira = faixas[0];
    grupo = primeira && primeira.grupo !== null ? primeira.grupo : "";
  }
  let posicao = contasAntes > de ? contasAntes - 1 : contasAntes;
  posicao = Math.max(0, Math.min(ls.length - 1, posicao));
  return { posicao, grupo };
}

function aoMoverArraste(ev) {
  if (!arraste || ev.pointerId !== arraste.pointerId) return;
  const dy = ev.clientY - arraste.y0;
  if (!arraste.movendo) {
    if (Math.abs(dy) < FOLGA_PARA_ARRASTAR) return;
    arraste.movendo = true;
    document.body.classList.add("arrastando-conta");
    arraste.linha.classList.add("linha-arrastada");
  }
  const { posicao, grupo } = destinoDoArraste(ev.clientY);
  arraste.para = posicao;
  arraste.grupoDestino = grupo;
  const altura = arraste.alturas[arraste.de] || 1;
  arraste.linha.style.transform = `translateY(${dy}px)`;
  // As vizinhas abrem espaço; ninguém muda de lugar no DOM ainda.
  arraste.linhas.forEach((l, i) => {
    if (l === arraste.linha) return;
    let desloca = 0;
    if (arraste.de < posicao && i > arraste.de && i <= posicao) desloca = -altura;
    if (arraste.de > posicao && i >= posicao && i < arraste.de) desloca = altura;
    l.style.transform = desloca ? `translateY(${desloca}px)` : "";
  });
}

function limparArraste() {
  if (!arraste) return;
  const { alca, pointerId, linha, linhas: ls } = arraste;
  // SOLTAR A CAPTURA explicitamente: cancelando por Esc, o ponteiro seguia
  // capturado pela alça e a tabela não recebia mais evento nenhum.
  try {
    if (alca.hasPointerCapture(pointerId)) alca.releasePointerCapture(pointerId);
  } catch (_) {
    // o navegador já soltou
  }
  alca.removeEventListener("pointermove", aoMoverArraste);
  alca.removeEventListener("pointerup", aoSoltarLinha);
  alca.removeEventListener("pointercancel", limparArraste);
  document.body.classList.remove("arrastando-conta");
  linha.classList.remove("linha-arrastada");
  ls.forEach((l) => { l.style.transform = ""; });
  arraste = null;
}

async function aoSoltarLinha(ev) {
  if (!arraste || (ev && ev.pointerId !== arraste.pointerId)) return;
  const { movendo, de, para, linhas: ls, grupoDestino } = arraste;
  limparArraste();
  if (!movendo) return;

  // A ordem nova sobre os UIDS -- nunca sobre posições de tela.
  const uids = ls.map((l) => l.dataset.uid);
  const [movido] = uids.splice(de, 1);
  uids.splice(para, 0, movido);

  // A CONTA HERDA O GRUPO DO DESTINO. Seguro porque o grupo é RÓTULO: não é o
  // time do APP nem a party do BC, e nada do bot muda por causa dele.
  const grupoPorUid = new Map(contas.value.map((c) => [c.uid, (c.grupo || "").trim()]));
  const grupoNovo = (grupoDestino || "").trim();
  const grupoAntigo = grupoPorUid.get(movido) || "";
  grupoPorUid.set(movido, grupoNovo);
  if (de === para && grupoNovo === grupoAntigo) return; // nada mudou

  // UMA chamada leva ordem e rótulos juntos; se fossem duas, uma podia gravar e
  // a outra falhar. Se falhar, `reordenarContas` recarrega DO DISCO -- nunca de
  // uma cópia local, que poderia ser justamente a ordem que o disco não tem.
  await reordenarContas(uids.map((u) => ({ uid: u, grupo: grupoPorUid.get(u) || "" })));
}

function aoTeclar(ev) {
  if (ev.key === "Escape" && arraste) limparArraste();
}
document.addEventListener("keydown", aoTeclar);
onBeforeUnmount(() => {
  document.removeEventListener("keydown", aoTeclar);
  clearTimeout(apagarAcendeu);
  limparArraste();
});
</script>

<style>
@layer components {
  .resumo-contas {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .resumo-vivo {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-weight: 600;
    color: var(--color-ink);
  }

  .ponto-mini {
    width: 7px;
    height: 7px;
    border-radius: 50%;
  }

  .ponto-mini-ok {
    background: var(--color-ok);
  }

  .ponto-mini-err {
    background: var(--color-err);
  }

  .ponto-mini-aviso {
    background: var(--color-warn);
  }

  /* O SELO "PARADA": um ícone de pausa no amarelo da bolinha -- é estado de
     atenção, não de erro. Cabe nos 32px úteis da coluna Run. */
  .selo-parada {
    display: inline-flex;
    vertical-align: middle;
    color: var(--color-warn);
    cursor: help;
  }

  /* A FAIXA DOS AVISOS: âmbar como a bolinha. Até três linhas à vista; o resto
     rola aqui dentro, para a tabela não sumir quando muitas contas param. */
  .faixa-avisos {
    display: flex;
    flex-shrink: 0;
    gap: 14px;
    margin-bottom: 10px;
    padding: 8px 12px;
    border: 1px solid color-mix(in srgb, var(--color-warn) 45%, transparent);
    border-radius: var(--raio-lg);
    background: color-mix(in srgb, var(--color-warn) 8%, var(--color-panel));
  }

  .faixa-avisos-titulo {
    flex-shrink: 0;
    margin: 0;
    font-size: 12px;
    font-weight: 700;
    line-height: 28px;
    color: var(--ambar-texto);
  }

  .faixa-avisos-lista {
    flex: 1;
    min-width: 0;
    max-height: 102px;
    margin: 0;
    padding: 0;
    overflow-y: auto;
    list-style: none;
  }

  .faixa-avisos-lista li {
    display: grid;
    grid-template-columns: 7px minmax(60px, 130px) minmax(0, 1fr) auto;
    align-items: center;
    gap: 9px;
    min-height: 30px;
    font-size: 12px;
    color: var(--color-ink);
  }

  .faixa-avisos-motivo {
    line-height: 1.35;
    color: var(--color-dim);
  }

  .painel-tabela {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-height: 0;
    overflow: hidden;
  }

  .rolagem-tabela {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
  }

  /* ---------- A tabela ----------
     As LARGURAS de coluna continuam as do `style.css` (`.col-*`, medidas uma a
     uma quando a coluna Função entrou): aqui muda a forma, não a grade. */
  .tabela-contas {
    /* O mesmo número no `<th>` e no `top` do cabeçalho de grupo grudado. */
    --altura-cabecalho-tabela: 32px;
  }

  .tabela-contas th {
    border-bottom: 1px solid var(--fio);
    background: color-mix(in srgb, var(--color-panel2) 86%, transparent);
    backdrop-filter: blur(8px);
    color: var(--color-faint);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
  }

  .tabela-contas td {
    padding-top: 8px;
    padding-bottom: 8px;
    border-bottom-color: var(--fio);
  }

  .tabela-contas tbody tr:not(.linha-grupo) {
    transition: background-color var(--dur-1);
  }

  .tabela-contas tbody tr:not(.linha-grupo):hover {
    background: var(--realce);
  }

  /* SELECIONADA: a barra é SOMBRA INTERNA na primeira célula, e não borda. A
     borda de 3px do legado empurrava a alça 3px para o lado ao selecionar --
     a linha inteira tremia no clique. */
  .tabela-contas tbody tr.linha-ativa {
    background: color-mix(in srgb, var(--color-accent) 9%, transparent);
    box-shadow: none;
  }

  .tabela-contas tbody tr.linha-ativa:hover {
    background: color-mix(in srgb, var(--color-accent) 12%, transparent);
  }

  .tabela-contas tbody tr.linha-ativa td:first-child {
    border-left: 0;
    box-shadow: inset 3px 0 0 var(--color-accent);
  }

  /* ---------- Cabeçalho de grupo ---------- */

  .tabela-contas tbody tr.linha-grupo td {
    padding: 18px 12px 7px;
    border-bottom: 1px solid var(--fio);
    background: var(--color-panel);
  }

  .tabela-contas tbody tr.linha-grupo:first-child td {
    padding-top: 9px;
  }

  .tabela-contas .grupo-rotulo {
    font-size: 10.5px;
    letter-spacing: 0.08em;
    color: var(--ambar-texto);
  }

  .tabela-contas .grupo-contagem {
    display: inline-flex;
    align-items: center;
    height: 17px;
    margin-left: 8px;
    padding: 0 7px;
    border-radius: var(--raio-pilula);
    background: var(--realce-forte);
    color: var(--color-faint);
    font-size: 10px;
    font-weight: 600;
    vertical-align: 1px;
  }

  /* ---------- Controles da linha ---------- */

  .tabela-contas .alca-arraste {
    display: inline-flex;
    padding: 2px;
    border-radius: var(--raio-sm);
    color: var(--color-faint);
    opacity: 0.55;
    transition: opacity var(--dur-1), color var(--dur-1), background-color var(--dur-1);
  }

  .tabela-contas tbody tr:hover .alca-arraste {
    opacity: 1;
    color: var(--color-dim);
  }

  .tabela-contas .alca-arraste:hover {
    background: var(--realce-forte);
  }

  .tabela-contas .alca-arraste:active {
    color: var(--color-accent);
  }

  /* A linha levada pelo arraste sai do plano: sombra funda e fio âmbar. */
  .tabela-contas tbody tr.linha-arrastada {
    background: var(--color-panel2);
    box-shadow: var(--sombra-3), inset 0 0 0 1px rgb(224 138 76 / 0.4);
  }

  /* No claro o verde do ponto não serve de letra: 2,04:1. */
  :root[data-tema="claro"] .conta-runs,
  :root[data-tema="claro"] .cel-senha.tem-senha:not(:focus) {
    color: var(--ok-fg);
  }

  .contador {
    position: relative;
    display: inline-flex;
    justify-content: center;
    min-width: 3ch;
  }

  .tabela-contas .bt-editar {
    color: var(--color-dim);
  }

  .tabela-contas tbody tr:hover .bt-editar {
    background: var(--realce-forte);
    color: var(--color-ink);
  }

  /* O selo que acabou de ligar: volta de 88% ao tamanho, em 260 ms. */
  .selo.acendeu {
    animation: selo-acender var(--dur-4) var(--curva-saida);
  }

  @keyframes selo-acender {
    from {
      transform: scale(0.88);
    }
  }

  /* ---------- Carregando e vazio ---------- */

  .linha-esqueleto td {
    height: 45px;
    border-bottom: 1px solid var(--fio);
  }

  .linha-esqueleto .esqueleto {
    display: block;
    height: 10px;
    max-width: 100%;
  }

  .vazio-contas {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 14px;
    padding: 56px 16px;
  }

  .vazio-contas-texto {
    max-width: 380px;
    margin: 0;
    font-size: 13px;
    line-height: 1.5;
    text-align: center;
    color: var(--color-dim);
  }
}

/* O contador: o número novo sobe de baixo e o velho sai por cima. Fora de
   camada, como as outras transições (estados de entrada/saída). */
.contador-enter-active {
  transition: transform var(--dur-3) var(--curva-saida), opacity var(--dur-2) var(--curva-saida);
}

.contador-leave-active {
  position: absolute;
  transition: transform var(--dur-2) var(--curva-sumir), opacity var(--dur-1) var(--curva-sumir);
}

.contador-enter-from {
  opacity: 0;
  transform: translateY(70%);
}

.contador-leave-to {
  opacity: 0;
  transform: translateY(-70%);
}
</style>
