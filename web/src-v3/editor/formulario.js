/* ==========================================================================
   O FORMULÁRIO DO EDITOR DE CONTA -- preencher e gravar, sem tela nenhuma
   ==========================================================================

   Porte de `preencherEditor` e `salvarEditor` do legado (`web/main.js`), com
   um contrato só: O QUE VAI PARA `salvar_personagem` É O MESMO, campo a campo.
   A conferência é por diff contra o legado com o mesmo stub (ver
   docs/decisoes/interface.md, "Migração para Vue 3").

   POR QUE `lido()` EM TODA LEITURA. No legado todo valor sai de um campo do
   DOM, e campo do DOM é SEMPRE texto: o `|| 3` de `Number(campo.value || 3)`
   age sobre "0" (texto, verdadeiro) e deixa o zero passar. No formulário da
   Vue o mesmo campo guarda o NÚMERO 0 -- e `0 || 3` dá 3. Lendo tudo pelo
   texto que o DOM entregaria, as expressões do legado valem sem tradução e o
   zero continua zero. */

// A chave de `provide`/`inject`: o painel é dono do formulário e as abas o
// recebem por aqui, em vez de cada uma receber (e alterar) uma prop.
export const CHAVE_DO_FORMULARIO = Symbol("formulario-do-editor");
// Abrir a janela dos itens (APP e HH) e atualizar o contador do botão -- uma
// função só, dada pelo painel, em vez de uma cópia em cada aba.
export const CHAVE_DOS_ITENS = Symbol("itens-do-editor");
// V2: ir de uma seção para outra (o "trocar" da tecla leva aos Atalhos).
export const CHAVE_DE_NAVEGAR = Symbol("navegar-no-editor");

/* ---------- TEMPO: A TELA FALA EM MILISSEGUNDOS ----------
   Todo campo de delay ou espera aparece em ms, com mínimo de 100 -- pedido do
   usuário, para não haver três unidades diferentes na mesma interface. O
   ARMAZENAMENTO NÃO MUDOU: `attack_delay` continua `float` de segundos no
   `config.json`, porque é o que `combat.py` lê. A conversão é de apresentação
   e mora só nestas duas funções (espelho das do legado). */
export const MINIMO_DELAY_MS = 100;
// Teto e passo da espera de cada linha do APP, em ms.
export const MAXIMO_ESPERA_APP = 10000;
export const PASSO_ESPERA_APP = 100;
// Espelha `MAXIMO_DE_SEGUIDORES_DO_TIME` do config.py. O líder não conta.
export const MAXIMO_DO_TIME = 4;
// Espelham `MAXIMO_DE_MORTES_PARA_PARAR` e `MORTES_PARA_PARAR_PADRAO` do config.py.
export const MAXIMO_DE_MORTES = 5;
// A LONJURA: espelham `MINIMO/MAXIMO_DO_RAIO_DO_PERIMETRO` e `RAIO_DO_PERIMETRO` (padrão).
export const RAIO_MINIMO = 2;
export const RAIO_MAXIMO = 50;
const RAIO_PADRAO = 14;
export const MORTES_PADRAO = 3;
// Espelha o padrão do legado quando `constantes.passos_app` não veio.
const PASSOS_APP_PADRAO = 20;

export function segundosParaMs(segundos) {
  const ms = Math.round((Number(segundos) || 0) * 1000);
  return Math.max(MINIMO_DELAY_MS, ms);
}

export function msParaSegundos(ms) {
  const limpo = Math.max(MINIMO_DELAY_MS, Number(ms) || MINIMO_DELAY_MS);
  // 3 casas: 100 ms é 0,1 s exato, e 8500 ms é 8,5 s -- nada de dízima.
  return Number((limpo / 1000).toFixed(3));
}

// O CONTROLE DESLIZANTE GRAMPEIA na faixa -- o navegador faz isso sozinho com
// `input[type=range]`, e o legado gravava o valor grampeado. Sem repetir aqui,
// a tela mostraria 99 e o formulário guardaria o 100 que veio do disco. Valor
// que não é número vira o MEIO da faixa, que é o que o navegador escolhe.
export function faixa(v, min, max) {
  const n = typeof v === "number" && Number.isFinite(v) ? v : min + (max - min) / 2;
  return Math.min(max, Math.max(min, Math.round(n)));
}

// O texto que o campo do DOM entregaria (ver o topo do arquivo).
export function lido(v) {
  return v === null || v === undefined ? "" : String(v);
}

/* ---------- As teclas ----------
   A tabela do legado (`CAMPO_TECLA`) com o que a tela precisa para desenhar a
   aba: o grupo, o rótulo, a cor e o "?" de cada uma. A ORDEM é a do legado, e
   é ela que decide a ordem das chaves novas no objeto gravado. */
export const GRUPOS_DE_TECLAS = [
  {
    titulo: "grupo_combate_base",
    teclas: [
      { id: "atk0", campo: "attack_skills", i: 0, rotulo: "tecla_atk1" },
      { id: "atk1", campo: "attack_skills", i: 1, rotulo: "tecla_atk2" },
      { id: "atk2", campo: "attack_skills", i: 2, rotulo: "tecla_atk3" },
      { id: "atk3", campo: "attack_skills", i: 3, rotulo: "tecla_atk4" },
      { id: "aoe", campo: "aoe_skill", texto: "AoE" },
      { id: "break", campo: "break_soul", rotulo: "tecla_break_soul" },
    ],
  },
  {
    titulo: "grupo_magias",
    tom: "mana",
    teclas: [
      { id: "super", campo: "super_skill", rotulo: "tecla_super_skill" },
      // A MINIATURA é o ícone da skill no jogo (recortado da aba Skill, 25/11/2026):
      // as duas curas da Fairy têm nomes parecidos, e o ícone é o que se reconhece.
      { id: "heal", campo: "heal_skill", rotulo: "tecla_cura", tom: "vida", icone: "skills/healing-spell.png" },
      { id: "cure", campo: "cure_spell", rotulo: "tecla_cure_spell", tom: "vida", icone: "skills/cure-spell.png" },
      { id: "revive", campo: "revive_skill", rotulo: "tecla_reviver" },
      { id: "buff1", campo: "buffs", i: 0, rotulo: "tecla_buff1" },
      { id: "buff2", campo: "buffs", i: 1, rotulo: "tecla_buff2" },
      { id: "buff3", campo: "buffs", i: 2, rotulo: "tecla_buff3" },
      { id: "buff4", campo: "buffs", i: 3, rotulo: "tecla_buff4" },
    ],
  },
  {
    titulo: "grupo_consumiveis",
    teclas: [
      { id: "hp", campo: "hp_potion", rotulo: "tecla_pocao_hp", tom: "vida" },
      { id: "bhp", campo: "battle_hp_potion", rotulo: "tecla_pocao_hp_luta", tom: "vida" },
      { id: "petfood", campo: "pet_food", rotulo: "tecla_comida_pet" },
      { id: "stone", campo: "stone_charm", rotulo: "tecla_retorno" },
      { id: "mount", campo: "mount", rotulo: "tecla_montaria" },
      { id: "speed", campo: "speed_skill", rotulo: "tecla_velocidade" },
    ],
  },
  {
    titulo: "grupo_interface_sistema",
    ajuda: "ajuda_teclas_do_jogo",
    teclas: [
      { id: "guild", campo: "guild_token", rotulo: "tecla_guild_token" },
      { id: "pet", campo: "pet_summon", rotulo: "tecla_pet_invoc" },
      // Sentar, seguir, próximo alvo, inventário, amigos, auto-alvo, página 1 e
      // esconder jogadores saíram em 14/12/2026: o bot lê do Keys Setting do jogo.
    ],
  },
];

export const TECLAS = GRUPOS_DE_TECLAS.flatMap((g) => g.teclas);

function preencherTeclas(k) {
  const saida = {};
  for (const { id, campo, i } of TECLAS) {
    const val = (k || {})[campo];
    saida[id] = Array.isArray(val) ? val[i] || "" : val || "";
  }
  return saida;
}

function lerTeclas(teclas) {
  // Os padrões do legado: o objeto nasce com estas chaves e a tabela preenche.
  const out = {
    attack_skills: [], aoe_skill: "", break_soul: "", super_skill: "",
    heal_skill: "", cure_spell: "", revive_skill: "", buffs: [], hp_potion: "",
    battle_hp_potion: "",
    pet_food: "", stone_charm: "", mount: "", speed_skill: "",
    guild_token: "", pet_summon: "",
  };
  for (const { id, campo, i } of TECLAS) {
    const v = lido(teclas[id]);
    if (Array.isArray(out[campo])) out[campo][i] = v;
    else out[campo] = v;
  }
  return out;
}

/* ---------- A conta de reset ----------
   Lista FECHADA; quem decide as opções é o backend (`BotConfig.reset_accounts`).
   Três casos, e o terceiro é o que não pode sumir:
     1. conta marcada e já logada        -> opção normal;
     2. conta marcada que nunca logou    -> DESABILITADA (sem nick, selecionar
        gravaria "", que é "não usar reset" -- desligar achando que ligou);
     3. o que está gravado e não é nenhuma das duas -> entra no fim, marcado
        como problema, e continua SELECIONADO. Sumir com ele seria apagar a
        configuração de alguém sem avisar. */
export function opcoesDeReset(candidatas, gravado, t) {
  const opcoes = [{ texto: t("opt_reset_nenhuma"), valor: "", ativa: true }];
  const conhecidos = new Set();
  for (const c of candidatas) {
    if (c.disponivel && c.nick) {
      opcoes.push({ texto: `${c.nick} (${c.login})`, valor: c.nick, ativa: true });
      conhecidos.add(c.nick.toLowerCase());
    } else {
      opcoes.push({ texto: t("opt_reset_sem_nick", { login: c.login }), valor: "", ativa: false });
    }
  }
  if (gravado && !conhecidos.has(gravado.toLowerCase())) {
    opcoes.push({ texto: t("opt_reset_nao_e_deste_bot", { gravado }), valor: gravado, ativa: true });
  }
  return opcoes;
}

// O gravado que casa com uma opção SÓ na caixa das letras vira a opção. No
// legado ele não casava com nenhuma (o <select> compara exato), o campo ficava
// vazio e salvar gravava "" -- desligava o reset da conta sem ninguém pedir.
function resetInicial(candidatas, gravado) {
  const igual = candidatas.find((c) => c.disponivel && c.nick
    && c.nick.toLowerCase() === gravado.toLowerCase());
  return igual ? igual.nick : gravado;
}

/* ---------- Preencher ---------- */

export function formularioDe(d, constantes) {
  const app = d.app || {};
  const hh = d.hh || {};
  const bc = d.bc || {};
  const pcp = d.pcp || {};
  const hollow = d.hollow || {};
  const cwc = d.cwc || {};
  const fadaLivre = d.fada_livre || {};
  const damage = d.damage || {};
  const vendorBc = bc.vendor || {};
  const vendorHh = hh.vendor || {};
  const candidatasReset = d.contas_de_reset || [];
  const resetGravado = (d.reset_nick || "").trim();
  const candidatasTime = d.contas_do_time || [];
  // PEGAR EMPRESTADO (29/11/2026): seguidoras de times do APP, seção própria
  // da aba Time; marcadas, entram no MESMO `time_logins` (`bot/emprestimo.py`).
  const emprestaveis = d.emprestaveis || [];
  const escolhidos = new Set((app.time_logins || []).map((x) => String(x)));
  const n = constantes && constantes.passos_app ? constantes.passos_app : PASSOS_APP_PADRAO;

  return {
    login: d.login || "",
    senha: "",
    temSenha: !!d.tem_senha,
    nick: d.nick || "",
    grupo: d.grupo || "",
    catador: !!d.usar_catador,
    montaria: d.mount_speed_pct,
    pet: {
      invocar: !!(d.pet || {}).summon_on_login,
      alimentarAoIniciar: !!(d.pet || {}).feed_on_start,
      alimentarACada: (d.pet || {}).feed_every_minutes,
    },
    pocoes: {
      hp: faixa((d.potions || {}).hp_pct, 1, 99),
      batalha: faixa((d.potions || {}).battle_hp_pct, 1, 99),
      emergencia: faixa((d.potions || {}).emergency_pct, 1, 99),
      cuidarDaMana: !!(d.potions || {}).cuidar_da_mana,
      manaEntreBosses: faixa((d.potions || {}).mana_entre_bosses_pct ?? 40, 1, 99),
    },
    // A CONTA DE RESET é do PERSONAGEM: uma por conta logada, para todas as caves.
    contasDeReset: candidatasReset,
    resetGravado,
    resetNick: resetInicial(candidatasReset, resetGravado),
    // As candidatas do time vêm do EDITOR, e não do bloco `app`: elas são as
    // OUTRAS contas, e `app` só sabe de si mesmo.
    contasDoTime: candidatasTime,
    emprestaveis,
    ocultasDoTime: d.contas_do_time_ocultas || 0,
    // O contador no botão dos itens: quantos esta conta apaga em cada lista.
    lixoApp: (app.apagaveis || []).length,
    lixoHh: (hh.apagaveis || []).length,
    // O dado do PCP é a 3ª lista da janela de itens: o formulário só mostra a
    // contagem, a escolha em si é salva pela janela (nunca vai no payload do
    // editor, senão o texto velho sobrescreveria o que ela gravou).
    lixoPcp: (pcp.lista_dado || []).length,
    app: {
      ligado: !!app.enabled,
      limpar: app.apagar_lixo_a_cada ?? 10,
      travar: !!app.travar_posicao,
      shuffle: app.shuffle_apos_n_voltas ?? 30,
      timeModo: app.time_modo || "copiar",
      fada: !!app.fada,
      curaPedir: app.cura_pedir_pct ?? 30,
      curaParar: app.cura_parar_pct ?? 90,
      pocaoBatalha: app.pocao_batalha_pct ?? 0,
      curaSemParar: !!app.cura_sem_parar,
      posicaoPerfeita: !!app.posicao_perfeita,
      // Só LEITURA: quem puxa esta conta para o time. Com ele, as opções do líder somem.
      lider: app.lider_do_time || "",
      mortes: app.mortes_para_parar ?? MORTES_PADRAO,
      raio: app.raio_do_perimetro ?? RAIO_PADRAO,
      minimoParaAtacar: app.minimo_para_atacar ?? 1,
      derrubarSozinho: !!app.derrubar_sozinho,
      soRevidarSemFada: !!app.so_revidar_sem_fada,
      esperaTab: app.espera_depois_do_tab_ms || 1000,
      // O TIME é o que está marcado ENTRE AS CANDIDATAS, na ordem delas -- a
      // mesma leitura do legado (as caixas marcadas, de cima para baixo). Um
      // login gravado que não é mais candidata (conta apagada) sai ao salvar.
      time: candidatasTime.concat(emprestaveis)
        .filter((c) => escolhidos.has(c.login)).map((c) => c.login),
      passos: Array.from({ length: n }, (_, i) => {
        const s = (app.steps && app.steps[i]) || { key: "", delay_ms: 800 };
        return { tecla: s.key || "", espera: s.delay_ms || 800 };
      }),
    },
    teclas: preencherTeclas(d.keys),
    tabDoJogo: (d.keys || {}).next_target ?? "TAB",
    bc: {
      ataqueMs: segundosParaMs(bc.attack_delay),
      aoeMana: faixa(bc.aoe_until_mana_pct, 1, 100),
      // INVERTIDO: a tela pergunta "ir direto?", o campo é "matar os guardas?".
      // Ausente = o padrão do campo (True) = NÃO ir direto.
      irDireto: bc.matar_guardas === false,
      runsVenda: vendorBc.runs_before_selling,
      slotVenda: vendorBc.sell_start_slot,
      recomprarCharm: !!vendorBc.buy_return_charm,
      // OS CLIQUES DA VENDA SÃO DE CADA CAVE desde 29/09/2026 (eram um
      // número só do personagem, e o usuário se arrependeu no uso).
    },
    // A HH é um ecossistema próprio: bloco próprio, e não campos dentro do `bc`.
    hh: {
      modo: hh.modo_do_reset || "solo",
      ataqueMs: Math.round((hh.attack_delay || 0.5) * 1000),
      aoe: faixa(hh.aoe_until_mana_pct ?? 30, 1, 100),
      curaAbaixo: faixa(hh.cura_abaixo_pct ?? 30, 0, 99),
      curaAte: faixa(hh.cura_ate_pct ?? 80, 1, 100),
      slot: vendorHh.sell_start_slot ?? 3,
      runs: vendorHh.runs_before_selling ?? 5,
      reporPocoes: !!hh.repor_pocoes,
      pocoesManter: hh.pocoes_manter ?? 0,
      limparEntreBosses: !!hh.limpar_entre_bosses,
    },
    // O PCP: só o que não tem equivalente na conta. As listas de itens viram
    // um item por linha na tela e voltam a lista ao gravar.
    pcp: {
      fase1: pcp.fase1_segundos ?? 90,
      fase2: pcp.fase2_segundos ?? 80,
      dourada: !!pcp.distribuicao_dourada,
      coragem: !!pcp.usar_pacote_de_coragem,
      pedra: !!pcp.usar_pedra_de_teleporte,
      correio: !!pcp.correio_ligado,
      destinatario: pcp.correio_destinatario || "",
      correioLimite: pcp.correio_limite ?? 4,
      correioCada: pcp.correio_a_cada_min ?? 180,
      teclaMana: pcp.tecla_pocao_de_mana || "",
      manaPct: faixa(pcp.mana_em_batalha_pct ?? 30, 1, 99),
      hpBatalhaPct: faixa(pcp.hp_batalha_pct ?? 30, 1, 99),
    },
    // A Fada livre (01/12/2026): só os números; o ligar é `definir_funcao`.
    fadaLivre: {
      curarAbaixo: faixa(fadaLivre.curar_abaixo_pct ?? 80, 2, 99),
      curarAte: faixa(fadaLivre.curar_ate_pct ?? 100, 2, 100),
      critico: faixa(fadaLivre.critico_pct ?? 40, 1, 98),
      sentarAbaixo: faixa(fadaLivre.sentar_abaixo_pct ?? 10, 1, 98),
      levantarEm: faixa(fadaLivre.levantar_em_pct ?? 30, 2, 99),
      focoEmReviver: !!fadaLivre.foco_em_reviver,
      somenteReviver: !!fadaLivre.somente_reviver,
      cureSpell: fadaLivre.cure_spell_intercalada !== false,
      fugirDoAroma: !!fadaLivre.fugir_do_aroma,
      dingYin: !!fadaLivre.ding_yin,
      distanciaDingYin: faixa(fadaLivre.distancia_ding_yin ?? 26, 10, 40),
      usarCrystal: !!fadaLivre.usar_purple_crystal,
      teclaCrystal: fadaLivre.tecla_purple_crystal || "",
    },
    // O Damage (05/12/2026): os números e teclas; o ligar é `definir_funcao`.
    damage: {
      ataques: [0, 1, 2, 3].map((i) => (damage.ataques || [])[i] || ""),
      usarAoe: !!damage.usar_aoe,
      aoeMana: faixa(damage.aoe_ate_mana ?? 1, 1, 100),
      hp: faixa(damage.pocao_de_vida_pct ?? 30, 1, 99),
      mp: faixa(damage.pocao_de_mana_pct ?? 20, 1, 99),
      teclaMana: damage.tecla_mana_em_batalha || "",
      reviverDireto: !!damage.reviver_direto,
      bossAromaDr: !!damage.boss_aroma_dr,
      lure: !!damage.lure,
      lureDistancia: faixa(damage.lure_distancia ?? 24, 1, 50),
    },
    // O Hollow: as opções do painel. O progresso nunca passa pelo formulário.
    hollow: {
      eMembro: !!hollow.e_membro,
      rodar: !!hollow.hollow_run,
      vezes: hollow.hollow_run_times ?? 1,
      lw: !!hollow.lw_run,
      superSkill: !!hollow.super_skill_quest,
      trocaSb: !!hollow.exchange_sb,
      // "Só cura" vence o híbrido se os dois vierem ligados, como no bot (12/12/2026).
      fadaModo: hollow.fairy_heal_only ? "cura" : hollow.fairy_hybrid ? "hibrido" : "dano",
      fadaCurarAbaixo: faixa(hollow.fairy_hybrid_heal_below_hp ?? 70, 1, 99),
      fraco: !!hollow.weak_char,
      contaFraca: !!hollow.conta_fraca,
      // A Fada híbrida ataca de longe: kite sempre junto (usuário, 13/12/2026).
      kite: !!hollow.kite_mode || (!!hollow.fairy_hybrid && !hollow.fairy_heal_only),
      startBc: !!hollow.start_bc,
      pegarQuests: hollow.pegar_quests !== false,
      hp: faixa(hollow.use_hp_potion ?? 1, 1, 99),
      mp: faixa(hollow.use_mana_potion ?? 1, 1, 99),
      hpBatalha: faixa(hollow.use_bp_hp ?? 1, 1, 99),
      mpBatalha: faixa(hollow.use_bp_mana ?? 1, 1, 99),
      hpSeguro: faixa(hollow.hollow_safe_hp ?? 100, 1, 100),
      teclaMana: hollow.tecla_mana || "",
      teclaManaBatalha: hollow.tecla_mana_em_batalha || "",
      ataques: [0, 1, 2, 3].map((i) => (hollow.ataques || [])[i] || ""),
      usarAoe: hollow.usar_aoe !== false,
      aoeMana: faixa(hollow.aoe_ate_mana ?? 1, 1, 100),
    },
    cwc: {
      eMembro: !!cwc.e_membro,
      liderDeFora: !!cwc.lider_de_fora,
      // Um papel só na tela; no disco são duas chaves.
      papel: cwc.ficar_sem_atacar ? "parado" : cwc.kite_mode ? "kite" : "normal",
      fadaModo: cwc.fairy_heal_only !== false ? "cura" : cwc.fairy_hybrid ? "hibrido" : "dano",
      fadaCurarAbaixo: faixa(cwc.fairy_hybrid_heal_below_hp ?? 70, 1, 99),
      fadaCurarASi: faixa(cwc.fairy_self_heal_below_hp ?? 50, 1, 99),
      guardioes: [...(cwc.guardioes || [])],
      hp: faixa(cwc.use_hp_potion ?? 60, 1, 99),
      mp: faixa(cwc.use_mana_potion ?? 40, 1, 99),
      hpBatalha: faixa(cwc.use_bp_hp ?? 40, 1, 99),
      mpBatalha: faixa(cwc.use_bp_mana ?? 30, 1, 99),
      hpSeguro: faixa(cwc.safe_hp ?? 90, 1, 100),
      teclaMana: cwc.tecla_mana || "",
      teclaManaBatalha: cwc.tecla_mana_em_batalha || "",
      ataques: [0, 1, 2, 3].map((i) => (cwc.ataques || [])[i] || ""),
      usarAoe: !!cwc.usar_aoe,
      aoeMana: faixa(cwc.aoe_ate_mana ?? 30, 1, 100),
    },
  };
}

/* ---------- Gravar ---------- */

export function dadosDoFormulario(f) {
  const num = (v) => Number(lido(v));
  return {
    login: lido(f.login).trim(),
    nick: lido(f.nick).trim(),
    grupo: lido(f.grupo).trim(),
    usar_catador: !!f.catador,
    reset_nick: lido(f.resetNick).trim(),
    mount_speed_pct: num(f.montaria),
    pet: {
      summon_on_login: !!f.pet.invocar,
      feed_on_start: !!f.pet.alimentarAoIniciar,
      feed_every_minutes: num(f.pet.alimentarACada),
    },
    potions: {
      hp_pct: num(f.pocoes.hp),
      battle_hp_pct: num(f.pocoes.batalha),
      emergency_pct: num(f.pocoes.emergencia),
      cuidar_da_mana: !!f.pocoes.cuidarDaMana,
      mana_entre_bosses_pct: num(f.pocoes.manaEntreBosses),
    },
    app: {
      enabled: !!f.app.ligado,
      apagar_lixo_a_cada: Math.max(0, num(f.app.limpar) || 0),
      travar_posicao: !!f.app.travar,
      // 0 = nunca dá o shuffle; vazio = 30.
      shuffle_apos_n_voltas: lido(f.app.shuffle) === "" ? 30 : Math.max(0, num(f.app.shuffle) || 0),
      espera_depois_do_tab_ms: Math.max(MINIMO_DELAY_MS, num(f.app.esperaTab) || 1000),
      time_modo: lido(f.app.timeModo),
      fada: !!f.app.fada,
      cura_pedir_pct: Math.max(1, Math.min(100, num(f.app.curaPedir) || 30)),
      cura_parar_pct: Math.max(1, Math.min(100, num(f.app.curaParar) || 90)),
      // 0 = nunca bebe em batalha.
      pocao_batalha_pct: Math.max(0, Math.min(99, num(f.app.pocaoBatalha) || 0)),
      cura_sem_parar: !!f.app.curaSemParar,
      posicao_perfeita: !!f.app.posicaoPerfeita,
      mortes_para_parar: Math.max(1, Math.min(MAXIMO_DE_MORTES,
        num(f.app.mortes) || MORTES_PADRAO)),
      raio_do_perimetro: Math.max(RAIO_MINIMO, Math.min(RAIO_MAXIMO,
        num(f.app.raio) || RAIO_PADRAO)),
      minimo_para_atacar: Math.max(1, Math.min(MAXIMO_DO_TIME + 1,
        num(f.app.minimoParaAtacar) || 1)),
      derrubar_sozinho: !!f.app.derrubarSozinho,
      so_revidar_sem_fada: !!f.app.soRevidarSemFada,
      time_logins: f.contasDoTime.concat(f.emprestaveis || [])
        .filter((c) => f.app.time.includes(c.login))
        .map((c) => c.login)
        .slice(0, MAXIMO_DO_TIME),
      steps: f.app.passos.map((p) => ({
        key: lido(p.tecla) || "",
        delay_ms: Math.max(MINIMO_DELAY_MS, num(p.espera) || 0),
      })),
    },
    keys: lerTeclas(f.teclas),
    bc: {
      attack_delay: msParaSegundos(lido(f.bc.ataqueMs)),
      aoe_until_mana_pct: num(f.bc.aoeMana),
      matar_guardas: !f.bc.irDireto,
      vendor: {
        runs_before_selling: num(f.bc.runsVenda),
        sell_start_slot: num(f.bc.slotVenda),
        buy_return_charm: !!f.bc.recomprarCharm,
      },
    },
    hh: {
      modo_do_reset: lido(f.hh.modo),
      attack_delay: Number(lido(f.hh.ataqueMs) || 500) / 1000,
      aoe_until_mana_pct: Number(lido(f.hh.aoe) || 30),
      cura_abaixo_pct: Number(lido(f.hh.curaAbaixo) || 0),
      cura_ate_pct: Number(lido(f.hh.curaAte) || 80),
      vendor: {
        sell_start_slot: Number(lido(f.hh.slot) || 3),
        runs_before_selling: Number(lido(f.hh.runs) || 5),
      },
      repor_pocoes: !!f.hh.reporPocoes,
      pocoes_manter: Number(lido(f.hh.pocoesManter) || 0),
      limpar_entre_bosses: !!f.hh.limparEntreBosses,
    },
    pcp: {
      fase1_segundos: num(f.pcp.fase1),
      fase2_segundos: num(f.pcp.fase2),
      distribuicao_dourada: !!f.pcp.dourada,
      usar_pacote_de_coragem: !!f.pcp.coragem,
      usar_pedra_de_teleporte: !!f.pcp.pedra,
      correio_ligado: !!f.pcp.correio,
      correio_destinatario: lido(f.pcp.destinatario).trim(),
      correio_limite: num(f.pcp.correioLimite),
      correio_a_cada_min: num(f.pcp.correioCada),
      tecla_pocao_de_mana: lido(f.pcp.teclaMana).trim(),
      mana_em_batalha_pct: num(f.pcp.manaPct),
      hp_batalha_pct: num(f.pcp.hpBatalhaPct),
    },
    hollow: {
      hollow_run: !!f.hollow.rodar,
      hollow_run_times: num(f.hollow.vezes),
      lw_run: !!f.hollow.lw,
      super_skill_quest: !!f.hollow.superSkill,
      exchange_sb: !!f.hollow.trocaSb,
      fairy_heal_only: f.hollow.fadaModo === "cura",
      fairy_hybrid: f.hollow.fadaModo === "hibrido",
      fairy_hybrid_heal_below_hp: num(f.hollow.fadaCurarAbaixo),
      weak_char: !!f.hollow.fraco,
      conta_fraca: !!f.hollow.contaFraca,
      kite_mode: !!f.hollow.kite || f.hollow.fadaModo === "hibrido",
      start_bc: !!f.hollow.startBc,
      pegar_quests: f.hollow.pegarQuests !== false,
      use_hp_potion: num(f.hollow.hp),
      use_mana_potion: num(f.hollow.mp),
      use_bp_hp: num(f.hollow.hpBatalha),
      use_bp_mana: num(f.hollow.mpBatalha),
      hollow_safe_hp: num(f.hollow.hpSeguro),
      tecla_mana: lido(f.hollow.teclaMana),
      tecla_mana_em_batalha: lido(f.hollow.teclaManaBatalha),
      ataques: f.hollow.ataques.map(lido),
      usar_aoe: !!f.hollow.usarAoe,
      aoe_ate_mana: num(f.hollow.aoeMana) || 1,
    },
    cwc: {
      lider_de_fora: !!f.cwc.liderDeFora,
      ficar_sem_atacar: f.cwc.papel === "parado",
      kite_mode: f.cwc.papel === "kite",
      fairy_heal_only: f.cwc.fadaModo === "cura",
      fairy_hybrid: f.cwc.fadaModo === "hibrido",
      fairy_hybrid_heal_below_hp: num(f.cwc.fadaCurarAbaixo) || 1,
      fairy_self_heal_below_hp: num(f.cwc.fadaCurarASi) || 1,
      guardioes: [...f.cwc.guardioes],
      use_hp_potion: num(f.cwc.hp),
      use_mana_potion: num(f.cwc.mp),
      use_bp_hp: num(f.cwc.hpBatalha),
      use_bp_mana: num(f.cwc.mpBatalha),
      safe_hp: num(f.cwc.hpSeguro),
      tecla_mana: lido(f.cwc.teclaMana),
      tecla_mana_em_batalha: lido(f.cwc.teclaManaBatalha),
      ataques: f.cwc.ataques.map(lido),
      usar_aoe: !!f.cwc.usarAoe,
      aoe_ate_mana: num(f.cwc.aoeMana) || 1,
    },
    fada_livre: {
      curar_abaixo_pct: num(f.fadaLivre.curarAbaixo),
      curar_ate_pct: num(f.fadaLivre.curarAte),
      critico_pct: num(f.fadaLivre.critico),
      sentar_abaixo_pct: num(f.fadaLivre.sentarAbaixo),
      levantar_em_pct: num(f.fadaLivre.levantarEm),
      foco_em_reviver: !!f.fadaLivre.focoEmReviver,
      somente_reviver: !!f.fadaLivre.somenteReviver,
      cure_spell_intercalada: !!f.fadaLivre.cureSpell,
      fugir_do_aroma: !!f.fadaLivre.fugirDoAroma,
      ding_yin: !!f.fadaLivre.dingYin,
      distancia_ding_yin: num(f.fadaLivre.distanciaDingYin),
      usar_purple_crystal: !!f.fadaLivre.usarCrystal,
      tecla_purple_crystal: lido(f.fadaLivre.teclaCrystal).trim(),
    },
    damage: {
      ataques: f.damage.ataques.map(lido),
      usar_aoe: !!f.damage.usarAoe,
      aoe_ate_mana: num(f.damage.aoeMana) || 1,
      pocao_de_vida_pct: num(f.damage.hp),
      pocao_de_mana_pct: num(f.damage.mp),
      tecla_mana_em_batalha: lido(f.damage.teclaMana),
      reviver_direto: !!f.damage.reviverDireto,
      boss_aroma_dr: !!f.damage.bossAromaDr,
      lure: !!f.damage.lure,
      lure_distancia: num(f.damage.lureDistancia) || 24,
    },
  };
}

/* ---------- A captura de tecla ----------
   Legado: `document.addEventListener("keydown", ...)` do "captura de tecla". */
export function teclaDoEvento(e) {
  if (e.key === " ") return "SPACE";
  if (e.key === "Tab") return "TAB";
  return String(e.key).toUpperCase();
}

// TECLA REPETIDA NÃO PASSA NA ABA TECLAS: o jogo não permite a mesma tecla em
// duas funções (cada uma tem um destino só no Keys Setting). A ABA APP NÃO TEM
// FILTRO, e isso é regra de ecossistema -- lá a mesma tecla se repete na
// sequência por desenho. Por isso esta busca só existe para as teclas da aba
// Teclas, e o campo do APP nem a chama.
export function teclaEmUso(teclas, idDoCampo, valor) {
  return TECLAS.find((k) => k.id !== idDoCampo && teclas[k.id]
    && String(teclas[k.id]).toUpperCase() === valor) || null;
}
