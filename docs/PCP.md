# PCP — Plano ativo de desenvolvimento (mapeado no BlazesBot real)

> Este documento é o **ativo de desenvolvimento**. Ele pega o plano v2 de
> referência (`docs/PCP-Original.md`) e o **tradução** para os caminhos,
> contratos e convenções reais do BlazesBot. O v2 é *o que* construir; este
> arquivo é *onde* cada coisa mora hoje e *como* testar antes de tocar o jogo.
>
> Última atualização: 15/10/2026 (correções F0 do plano PCP).
>
> **LEIA PRIMEIRO -- o que mudou em 15/10/2026.** As decisões do usuário e o
> porquê estão em `docs/decisoes/pcp.md` e VENCEM este arquivo onde divergirem:
> PCP é ecossistema IRMÃO de `bc/` e `hh/` (mesma forma, só a LÓGICA vem do
> Raaski); time de 5 com líder tanker e Fada em conta separada; coleira PRÓPRIA
> do PCP, **raio 4**; fase 2 começa em **80 s**; Coral Goblin é **sub-boss**; tudo
> entra na primeira entrega. Correções de fato feitas neste arquivo: raio 4 (a
> "5" do Raaski é `maxMortes`), `cronometro` é telemetria (o relógio da rotina é
> `time.time()`), os arquivos que NÃO existem estão marcados, e não há
> "transformação" do Ye Chun.

---

## 0. Arquitetura real — do resumo v2 para os arquivos

O v2 propõe um `modules/pcp/`. **No BlazesBot já existente isso é `bot/pcp/`**
— a pasta é a declaração de escopo de ecossistema (veja `CLAUDE.md` §
"Ecossistemas: UM sistema, vários mundos"). O motivo: `bot/bc/` e `bot/app/`
já vivem assim, e `tests/test_ecossistemas.py` + `tests/test_ecossistema_isolado.py`
reprovam qualquer violação de fronteira. `modules/` não existe no repositório.

```
blazesbot/
  core/              ← NÃO importa de bot/. Onde moram os contratos compartilhados.
    memory.py        Memory (L765): alvo_atual(), read_int/uint/byte, probe(), .player_field()
    target_hybrid.py ← O CORAÇÃO compartilhado. TARGET_ID_ADDR=0x0115CB80
    inputs.py        Input (L367): teclas via PostMessage, client_size(), jamais move o cursor
    navegacao.py     Navigator (base)
    hotbar.py        hotbar_page_up, hotbar_page_1 (sobre a UI do JOGO, não do ecossistema)
    coords.py        coords_for_size(), _from_base() — 1024×768 é a base medida
    cronometro.py    cronometro = TELEMETRIA de latência (exige nome; NÃO é relógio)
    vision.py        capture_window / frame_is_blank — RESERVA (fallback de tela)
    zonas.py, pet, ...
  bot/
    supervisor.py    AccountSupervisor (L192): UM worker por conta, detecção de queda,
                     ultima_queda, relogin. É aqui que PCP será DESMEMBRADO.
    context.py       BotContext (L256): por-conta. FarmaDesligado / StopRequested / Disconnected.
    rotina_de_cave.py RotinaDeCave (L48): o LAÇO COMPARTILHADO de BC e HH — PCP HERDA DELE.
    combate.py       CombatEngine (L1012): F1 auto-seleção, regras de montaria no combate.
    team.py          TeamService (L859): montar_o_time(), convites, nick_do_reset.
    navegacao.py     Navigator(BC/HH/PCP) — herda da base de core.
    bc/  app/  hh/   ← ecossistemas ISOLADOS entre si. PCP entra como bc/.
```

### Como o supervisor despacha (extraído de `supervisor.py`)

A ordem no laço de uma conta (`_operar_conta`) é fixa e é **o contrato** que
PCP deve encaixar sem quebrar:

1. **APP** (`_rodar_modo_app`) — roda no topo, fora do `BotContext` de
   propósito (é o *modo macro*). Só lê PET da memória (`Memory(pid)`). Publica
   o próprio `target_id` se tiver time (para o fada confirmar cliques). Nunca
   faz portão de leitura de outros alvos — é cego por design.
2. **HH** — `HHRoutine`, antes da BC. Guarda apenas `bc_farm` como "não esta
   hora".
3. **BC** — `BossRushRoutine`. Antes de tudo, o **portão de memória**:
   `if quer_farmar and not memoria_ok: ... fica online e continua verificando`.
   Nada de cave sem memória viva.
4. Entre qualquer um desses, o **watchdog** (`bot/watchdog.py`,
   `avaliar_saude(pid, hwnd, janela_existe, templates)`) caça quedas. A queda
   é registrada em `ctx.ultima_queda`, janela fechada, relogin, e a conta
   **volta sozinha** para o modo em que estava (`CLAUDE.md` § "Login e relogin").

### A herança real: `RotinaDeCave`

`BossRushRoutine(RotinaDeCave)` não copia o laço — **herda** de
`bot/rotina_de_cave.py`. PCP faz o mesmo: `PCPRoutine(RotinaDeCave)`. O laço
(`run()`, `_guard()`, `_falhar()`, o `finally` de `ctx.farming = False`) é
idêntico para todas as caves. O que muda é **o que cada cave declara**:

| Campo de `RotinaDeCave` | quem diz | PCP faz |
|---|---|---|
| `NOME`, `CAVE`, `LARGADA` | a cave | `"PCP"`, `CAVE_PCP`, `"largada do PCP"` |
| `PASSO_DENTRO / PASSO_FORA` | a cave | números medidos (ver Passo 2) |
| `ESTADO_INICIAL`, `ESTADO_DE_RECUPERAR`, `ESTADOS_DENTRO_DA_CAVE` | a cave | |
| `State` (enum) | a cave | `PCPState` — SITUAR, PREPARAR, ... |
| `_guard()`, `_falhar()` | a cave | PCP implementa (conta falhas? sim, como BC) |
| ganchos (`_anunciar_a_largada`, `_antes_do_laco`, ...) | a cave | |
| **dispatch `_do_<estado>`** | o laço | o laço chama `_do_situar`, `_do_preparar`, etc. — conferido por `test_rotina_de_cave` (removido em 06/10/2026) e `tests/test_sem_chamada_orfa.py` |

**Regra ouro do laço:** *nunca agir sem saber onde se está* (`RastreadorDeLocal`,
importado do BC). PCP herda isso.

### Contratos compartilhados que PCP NÃO reimplementa

Estes já existem em `core/` e são usados por BC, HH e APP. PCP só chama:

| Contrato | Arquivo | método / constante | usado originalmente por |
|---|---|---|---|
| **Alvo via memória (MEMÓRIA PRIMEIRO)** | `core/target_hybrid.py:282` | `TargetHybrid.ler()` → `AlvoInfo` | BC, APP |
| **Veredito de morte** | `core/target_hybrid.py:119` | `MorteDoAlvo.veredito()` / `.caiu(id)` / `.ja_contei()` | APP (`executor.py`), BC (`combate.py`) |
| **Confirmação de troca de alvo (TAB→attack)** | `core/target_hybrid.py` | `esperar_o_alvo_trocar(...)` — 10 ms de passo, **TETO 0,35 s** (`TETO_PARA_O_ALVO_TROCAR`), `PASSO_DA_CONFIRMACAO_DO_TAB = 0.01` | APP, BC |
| **Leitura de alvo** | `core/memory.py:765` | `alvo_atual()`, `read_int/uint/byte`, `probe()`, `player_field()` | todos |
| **PostMessage (nunca move o cursor)** | `core/inputs.py:367` | `Input(hwnd).key(...)`, `.client_size()` | todos |
| **Hotbar da página 1** | `core/hotbar.py` | `hotbar_page_up` coordenada + `TECLA_AUTO_SELECAO` | APP, BC |
| **Relógio** | `time.time()` (como BC e HH) | `core/cronometro.py` é só telemetria (`with cronometro("nome")`), não devolve o instante | BC, HH |
| **Reserva de tela** | `core/vision.py` | `capture_window / frame_is_blank` | BC (fallback) |

> **`TARGET_ID_ADDR = 0x0115CB80`** (em `target_hybrid.py`) é o rebase 6139→6400.
> A regra "testar o `+0x60`" (`0x0115CB80` vs `0x0115CB20`) já está em prática
> no `investigar_alvo_perdido` — PCP não inventa offset novo; usa `esperar_o_alvo_trocar`
> e `investigar_alvo_perdido` como está.

### Como PCP é DISPARADO (o gap que o Passo 0 preenche)

Hoje a única forma de um ecossistema "pegar a conta" é o supervisor checar
`self.account.bc_farm` / `self.account.hh_farm` / `self.account.settings.app`.
PCP entra como **quarto ecossistema** — não há um "quarto slot" no supervisor
hoje. O Passo 0 deste plano mapeia **onde** o gancho de despacho será
inserido (`_operar_conta`, em torno de L1377–L1528 de `supervisor.py`) e **como
o portão de memória** (`memoria_ok`) é compartilhado, para PCP não pular a
regra "cave sem memória não viaja".

### Regra de fronteira que PCP DEVE respeitar (não violável)

- `bot/pcp/` NÃO importa de `bot/bc/`, `bot/app/`, `bot/hh/`.
- `bot/pcp/` NÃO importa do `web/`.
- `core/` NÃO importa de `bot/` (nunca). Todo contrato compartilhado sobe para
  `core/` — é por isso que `MorteDoAlvo` e `esperar_o_alvo_trocar` já estão
  lá em vez de em `bot/app/executor.py`.
- Teste de fronteira: `tests/test_ecossistemas.py`,
  `tests/test_ecossistema_isolado.py`, `tests/test_as_interfaces_importam.py`.

---

## 1. Mapeamento das 6 interfaces v2 → código real

| Interface v2 | Onde mora no BlazesBot | método / classe real | notas de uso |
|---|---|---|---|
| **`MobReader`** | `core/target_hybrid.py` + `core/memory.py` | `TargetHybrid.ler()` → `AlvoInfo(tem_alvo, pela_memoria, fonte, nome, hp_pct, vivo_na_tela, vale_olhar_o_marcador)`; `MorteDoAlvo.veredito()` / `.caiu(id)`; `esperar_o_alvo_trocar(ler_id, id_antes, …)` | **MEMÓRIA PRIMEIRO.** `AlvoInfo.fonte` diz se veio da memória ou da tela (reserva). `pela_memoria: bool` é o portão. "Morreu" = `MorteDoAlvo`, não HP==0 isolado — é identity-locked (ver `docs/decisoes/alvo-continuar-daqui.md`). |
| **`SkillRotation`** | `bot/combate.py` (`CombatEngine`, L1012) | `CombatEngine` já orquestra auto-seleção (`TECLA_AUTO_SELECAO = "F1"`), ataque, cura. | PCP não desenha rotação nova — **encaixa a rotação já existente por papel/fase**. O `tick(role, phase)` do v2 vira um método na routine que delega a `self.combat` com a prioridade certa. |
| **`Navigator`** | `bot/navegacao.py` + `core/coords.py` | `Navigator(ctx, mapa_bc)` → PCP usa `Navigator(ctx, mapa_pcp)`. `coords_for_size(w,h)` com base 1024×768, `_from_base(x,y,ancora)`. | O mesmo `Navigator` do BC. `waypoints.json` entra como **dados**, não como módulo — carregado pelo loader de `coords`/`lugares`. |
| **`TeamManager`** | `bot/team.py` (`TeamService`, L859) | `TeamService(montar_o_time, …)`, `nick_do_reset=lambda: ctx.settings.reset_nick`. | Já existe e é usado pelo BC. PCP **reusa**, não reimplementa. Convite = clique direito → "Team up", retry com timeout — é o fluxo observado no V1. |
| **`ClientPool`** | `bot/supervisor.py` (`AccountSupervisor`, L192) | 1 thread/conta, `_run_session`, `montar_o_time` do líder. | **Já é o pool.** O "líder orquestra" hoje é: o worker da conta líder abre o NPC e entra; os outros seguem. PCP não cria threads. |
| **`Clock`** | `time.time()` | O relógio da rotina é `time.time()`, igual à `HHRoutine`. | `core/cronometro` NÃO é relógio: é telemetria que exige nome (o `RotinaDeCave.run` já a usa por estado). O teto de fase é `time.time() - inicio`. |

> O v2 diz "offsets isolados num `offsets.json`". No BlazesBot real, offsets vivem
> como constantes em `core/target_hybrid.py` (`TARGET_ID_ADDR = 0x0115CB80`,
> `LIMIAR_VIDA_TELA = 0.02`, `FAIXA_PARA_OLHAR_O_MARCADOR = 0.10`, …). A regra
> é a mesma (um só lugar), mas onde: `target_hybrid.py`, não `offsets.json`.
> O Passo 1 valida isso.

---

## 2. Onde entra PCP no supervisor (Passo 0 — pré-código)

`docs/PCP-Original.md` Passo 0 pede: "como múltiplos clientes são gerenciados"
e "onde o PCP se encaixa". Resposta mapeada:

- **1 thread/conta** → `AccountSupervisor._run_session` (L192, via graphify).
  Cada conta tem seu próprio `BotContext`, `Memory`, `TargetHybrid`.
- **Despacho hoje:** APP (topo) → HH → BC, tudo dentro de `_operar_conta`
  (L1377). O gancho de PCP entra **ao lado do BC**, com a mesma forma:
  `elif self.account.pcp_farm:` → `PCPRoutine(ctx).run()`.
- **Portão de memória:** `if quer_farmar and not memoria_ok:` segura qualquer
  cave (L1525–1528). PCP herda — **cave sem memória não viaja.**
- **Queda:** `watchdog.avaliar_saude` cai no mesmo `_guard` do `RotinaDeCave`;
  o supervisor registra `ctx.ultima_queda` e relogin (L1171). PCP não
  reimplementa detecção.

**Teste (Passo 0):** módulo `bot/pcp/` carrega sem quebrar `test_ecossistemas.py`
(`Account.pcp_farm` e `CAVE_PCP` ainda não existem).
Import é o suficiente: `from bot.pcp import PCPRoutine` não cria ciclo.

---

## 3. Os 9 passos — reescritos com caminhos reais e âncoras de teste

### Passo 0 — Mapear pontos de extensão
- **Ler:** `bot/rotina_de_cave.py` (o laço herdado), `bot/bc/routine.py`
  (`BossRushRoutine` — template de state machine), `bot/supervisor.py` L1377–
  L1528 (despacho + portão de memória), `bot/context.py` (`BotContext`).
- **Entregar:** 1 página (`docs/decisoes/pcp.md`) com os pontos de extensão.
- **Teste (planejado, NÃO existe):** tests/test_pcp_carrega_sem_quebrar.py — importa `PCPRoutine`,
  verifica que `RotinaDeCave` e `TeamService`/`CombatEngine`/`Navigator` são
  injetáveis por herança/construtor (não precisa do jogo). Conferido por
  `tests/test_sem_chamada_orfa.py` e `test_rotina_de_cave` (removido em 06/10/2026).

### Passo 1 — Configuração e papéis
> **NÃO EXISTEM ainda:** `bot/pcp/roles.py`, `CAVE_PCP`, `Account.pcp_farm`, `PCPConfig`
> (etapa F2 do plano). O que existe em `bot/pcp/`: `__init__`, `mapa_pcp`, `routine`.
- **Arquivo de dados:** `docs/decisoes/pcp.md` (regra nova: **líder = tanker**).
  Offsets/PCP vão para `core/target_hybrid.py` (não `offsets.json`).
- **Config:** `blazesbot/config.py` → novo `CAVE_PCP` + `Account.pcp_farm: bool`.
  Papel `TANKER`/`DPS`/`HEALER` mora em `bot/pcp/roles.py` como enum
  `str`-herdado (mesmo padrão de `bot/bc/roles.py` se existir, senão
  `enum.Enum`).
- **Validação:** `__init__` da routine recusa se o líder não tem perfil de
  tank (confere o `reset_nick` ou campo de perfil no `Account`).
- **Teste (planejado, NÃO existe):** tests/test_pcp_config_e_papel.py — carrega/salva; erro claro se
  líder não é tanker. (80%+ de cobertura sobre `roles.py`.)

### Passo 2 — Máquina de estados (esqueleto, sem jogo)
- **Arquivo:** `bot/pcp/routine.py` — `PCPState(Enum)`, `PCPRoutine(RotinaDeCave)`.
- **Herda** `RotinaDeCave` → usa `run()`, `_guard()`, `_falhar()`. Só declara:
  `NOME="PCP"`, `CAVE=CAVE_PCP`, `ESTADO_INICIAL=PCPState.SITUAR`,
  `ESTADOS_DENTRO_DA_CAVE=frozenset({...limpeza, boss})`, `PASSO_DENTRO/FORA`.
- **State machine real (comprovada no RaaskiBot.exe):**
  `SITUAR → PREPARAR → VIAJAR (Cloud Island (-715, 691)) → REUNIR (gathering) → CONFIGURAR_SAQUE (Golden) → ENTRAR (Soul of Flood Dragon) → PREPARAR_DENTRO → LIMPEZA_1 (90 s, coleira raio 4) → LIMPAR_SERVOS → LIMPEZA_2 (80 s, coleira raio 4) → SUB_BOSS_CORAL_GOBLIN ((259, -12)) → LIMPAR_SERVOS → BOSS_YE_CHUN ((259, -12)) → WRAP_UP (5 s) → SAIR (Soul of Flood Dragon) → RECUPERAR / MANUTENCAO`,
  com `MORTO → REVIVER`, watchdog de desconexão (58s) e watchdog de travamento (120s) transversais.
- **Mocks:** `MobReader`/`SkillRotation`/`Navigator` são Protocolos (ver
  `docs/decisoes/pcp-raaskibot-reverso.md`). Teste injecta subclasses falsas.
- **Teste (planejado, NÃO existe):** tests/test_pcp_state_machine.py — simula run completo com
  mocks, verifica sequência de logs + caminho de timeout + caminho de morte.

### Passo 3 — Formar o time e entrar
- **TeamManager real:** `bot/team.py` `TeamService` — já existe, PCP injeta via
  `self.team = TeamService(ctx, ...)`.
- **Reunião e sincronização:** Ponto de encontro na entrada em Cloud Island:
  `(-715, 691)` (clique minimapa base `(919, 115)`).
- **Configuração de Saque Dourado:** Se líder e `dist_golden == True`, clica no
  menu do avatar (`myself`) -> modo de distribuição `"Golden"` antes de entrar.
- **NPC + entrada:** `CombatEngine`/`Input` postam clique no "Soul of Flood
  Dragon" e depois "to enter the cave" (gatilho `teleToPCP`).
- **Retry:** "Scenario just reached maximum amount limit" → loop de espera
  (`time.time()`) com teto, igual padrão do BC.
- **Confirmação:** Confirma entrada lendo memória/troca de mapa ("Inside PCP.") e
  aguarda todos os membros entrarem ("All in cave", teto 180 s).
- **Teste (planejado, NÃO existe):** tests/test_pcp_formar_time_e_entrar.py — convite, modo golden, retry e entrada.

### Passo 4 — Coleta de coordenadas e waypoints
> **NÃO EXISTE:** `waypoints.json` nem o gravador "training". As coordenadas iniciais
> estão em `mapa_pcp.py`, marcadas "do RaaskiBot, a medir no 6400".
- **Waypoints comprovados no RaaskiBot:**
  * Entrada (Cloud Island): `(-715, 691)`
  * Arena do Coral Goblin e Ye Chun: `(259, -12)`
  * Coleira de Spot das fases: raio **4** ao redor do centro de cada fase (centros (325,-49) e (277,-28); arena (259,-12)). A "5" do Raaski é `maxMortes` do ClearSpecterServants, não raio.
- **Formato:** `blazesbot/bot/pcp/mapa_pcp.py` encapsula constantes e rotas.
- **Gravador:** modo "training" no `BotContext` salva `Memory.position()`.
- **Loader:** injetado no `Navigator(PCP)`.
- **Teste (planejado, NÃO existe):** tests/test_pcp_waypoints_reproduziveis.py.

### Passo 5 — Fases de limpeza (núcleo)
> **NÃO EXISTEM ainda:** `fases.py` (era `limpeza.py`), `bosses.py`, `loot.py`, `entrada.py`.
- **Loop por onda e Coleira de Spot (`mapa_pcp.py`):**
  * Tempo: **90 s** para Limpeza 1; Limpeza 2 começa em **80 s** (configurável; o padrão da tela do Raaski é 50, os perfis reais usam 80).
  * **Coleira PRÓPRIA do PCP:** se a distância ao centro da fase for `> 4`, o char anda de volta ao centro, podendo andar em batalha DENTRO do PCP (decisão do usuário); `core/coleira_do_ponto`, `ANDAR_SO_FORA_DE_BATALHA` e o executor do APP não são tocados.
  * **Stagger:** o do Raaski é `hash(nome) % 6 * 40 ms`, não índice de conta, e NÃO é portado: vale a ordem do time do BlazesBot.
  * **Limpeza Residual de Adds:** Ao fim de cada fase de limpeza, a sub-rotina
    `ClearSpecterServants` elimina qualquer Specter Servant residual antes de seguir.
- **Transição pro boss:** pelo tempo da fase, depois ClearSpecterServants (até 5 mortes).
- **Teste (planejado, NÃO existe):** tests/test_pcp_limpeza_1_isolada.py.

### Passo 6 — Bosses: Coral Goblin e Ye Chun
- **Sub-boss 1: Coral Goblin:**
  * Local: Arena `(259, -12)`.
  * Teto máximo: 15 minutos (900 s).
  * Tentativas de localização: 3 tentativas antes de presumir derrotado.
  * Término do combate: Quando o alvo sair da lista de alvos da equipe.
  * Pós-luta: Nova limpeza de segurança via `ClearSpecterServants`.
- **Boss Final: Ye Chun:**
  * Local: Arena `(259, -12)`.
  * Líder tanker engaja primeiro; membros entram após o líder ou com `boss_hp < 95%`.
  * Veredito de morte por `MorteDoAlvo` (identity-locked).
  * Pós-morte: Pausa de 2.000 ms (`SleepMs(2000)`) para registro de drops.
  * `WrapUpFight` (5 s) para assegurar saída de combate antes de dirigir-se ao NPC de saída.
- **Teste (planejado, NÃO existe):** tests/test_pcp_boss_ye_chun.py.

### Passo 7 — Sobrevivência e revive
- **Poção:** `core/vigia_da_vida` já existe (`bot/core/vigia_da_vida.py` via
  graphify) — PCP injeta o mesmo limiar. Não inventa cura.
- **Revive:** `Memory.position()` salva o ponto da fase; após reviver,
  `Navigator` retoma de onde parou (estado guardado em `self.state`).
- **`use_mount_on_revive` / `use_package_of_courage_badge`:** flags no
  `Account.settings` (config do Passo 1).
- **Teste (planejado, NÃO existe):** tests/test_pcp_revive_e_retoma.py — mata membro e tanker;
  verifica revive + retorno ao waypoint correto da fase.

### Passo 8 — Loot e saída
- **Loot:** confere pelo **chat** (`You got …`) — lido via `core/diario`
  (log do jogo parseado), não por imagem. Distribuição (`Set Distribution to
  Golden`) posta tecla.
- **Saída:** "Leave Battle" + sair da instância → volta ao `IDLE_HUB`, cycle
  reinicia se `loop=True`.
- **Mail/Teleport/Courage/dado/Golden:** ENTRAM na primeira entrega (decisão do usuário, 15/10/2026; a recomendação de adiar foi vencida) -- ver `docs/decisoes/pcp.md`.
- **Teste (planejado, NÃO existe):** tests/test_pcp_loot_e_saida.py — confirma loot via
  `diario`; saída volta ao hub; cycle em loop.

### Passo 9 — Observabilidade
- **Log de transição:** `logging.getLogger(f"blazes.{login}")` (mesmo do
  supervisor, L1888). Cada transição: hora, estado, motivo, conta.
- **Métricas por run:** tempo por fase, mobs mortos, mortes, falhas →
  telemetria `core/cronometro` + contadores no `BotContext`. Viram coluna em
  `logs/eventos.log` (arquivo de decisão/evento) e `logs/dev/blazes-dev.jsonl`
  (debug JSONL, com `id_run`/`conta`/`fase` — usar antes de qualquer mudança,
  por `CLAUDE.md` §Regras que atravessam tudo).
- **Teste (planejado, NÃO existe):** tests/test_pcp_observabilidade.py — verifica que uma
  transição SITUAR→PREPARAR emite linha em `eventos.log` com os 4 campos.

---

## 4. Política de falha (real, com arquivo de onde cada uma vive)

| Situação | Onde a política mora | como PCP aplica |
|---|---|---|
| Fase estoura orçamento com mobs vivos | `RotinaDeCave._falhar` (bc conta falhas seguidas) | PCP herda `_falhar`; reinicia após N tentativas. |
| Tanker morre | `watchdog.py` + `MorteDoAlvo` + `docs/INVARIANTES.md` (reviver) | PCP pausa ataque (members frozen) até `investigar_alvo_perdido` → tanker de volta. |
| Membro morre | `team.py` (TeamService) + revive individual | Reviver sem interromper — o jogador morto não tira o líder do loop. |
| Boss não morre no tempo limite | `time.time()` > teto (Passo 6) | `_falhar` → sair e reiniciar run. |
| CE perde leitura | `AlvoInfo.fonte` != `pela_memoria` + `investigar_alvo_perdido` | Pausar ataque, logar (`blazes.<login>`), não chutar estado. Nunca `fonte=tela` sem `pela_memoria=True` explícito. |
| Pop-up inesperado | `bot/bc/ui_service.py` (ou `core/vision` fallback) | Detectar e cancelar → retomar `self.state`. |
| Queda (qualquer fase) | `watchdog.avaliar_saude` → `ctx.ultima_queda` → supervisor relogin | PCP NÃO trata — deixa subir para `RotinaDeCave._guard` → supervisor. (Regra de ouro: login é a BASE.) |

> Todas as políticas de reviver/saída/timeout transversais **já existem** para
> BC/HH. PCP aponta para elas (herança), não as copia. O que é **novo** de PCP
> (teto do boss, "zero mobs vivos antes de iniciar", "tanker ataca primeiro")
> vira entrada em `docs/decisoes/pcp.md` — o porquê medido.

---

## 5. Decisões abertas resolvidas pelo RaaskiBot

As 6 lacunas do v2 foram respondidas com precisão pela engenharia reversa do `RaaskiBot.exe`:

| Lacuna v2 | Resposta Comprovada no RaaskiBot (`RaaskiBot.exe`) | Destino no BlazesBot (`bot/pcp/`) |
|---|---|---|
| **1. Círculos verdes / Evadir zona?** | Não é evasão: é uma **coleira de spot de raio 4** (struct da fase, `+0x10`). Se `dist > 4`, o char volta ao centro. | `mapa_pcp.RAIO_COLEIRA_SPOT = 4.0` |
| **2. Mecânica de Ye Chun** | O boss não está sozinho: há o **Coral Goblin** em `(259, -12)` antes de **Ye Chun** (mesmo local). Ambos com teto de 15 min e limpeza de `Specter Servant` intermediária. | `mapa_pcp.CORAL_GOBLIN` e `mapa_pcp.YE_CHUN` (`bosses.py` ainda não existe) |
| **3. Quando membros entram depois do tanker** | O tanker/líder ataca primeiro; os membros acompanham a posição do líder. | ordem do time (stagger do Raaski não portado) |
| **4. 90/80 s é máximo ou fixo?** | Padrão da tela: **90 s / 50 s**; os perfis reais usam **90 / 80**. A luta sai POR TEMPO (não há saída por "zerou"); o teto do estágio é segundos + 120. Fase 2 começa em 80 (decisão do usuário). | `mapa_pcp.TEMPO_LIMPEZA_1 = 90.0`, `mapa_pcp.TEMPO_LIMPEZA_2 = 80.0` |
| **5. Mais de uma onda por fase?** | A limpeza ocorre no spot até acabar o TEMPO da fase (o Raaski não sai antes por "zero mobs"), seguida da eliminação dos Specter Servants residuais. | `fases.py` (a criar) / `routine._do_limpeza_*` |
| **6. Pop-up "block" / DC** | Pop-up preso por mais de 58s aciona cancelamento com `ESC` e abort de run com relogin. | Watchdog integrado do supervisor |

**Fluxo obrigatório para cada número novo:** tudo que entra no `PCProutine`
mede → `docs/TEMPOS.md` (gerado por `python -m blazesbot.core.indice_de_tempos`)
e `docs/INTERRUPTORES.md` (gerado). NUNCA constante solta.

---

## 6. Ordem de execução (pipeline por fase)

```
graphify query "como o AccountSupervisor despacha BC e onde PCP entra"
  → confirma _operar_conta (L1377) + portão memoria_ok (L1525)

Passo 0  → tests/test_pcp_carrega_sem_quebrar.py       (import, herança)
  ↓
Passo 1  → config.py (CAVE_PCP, PCPConfig, Account.pcp_farm)   [roles.py não existe]
  ↓
Passo 2  → bot/pcp/routine.py (State + _do_*)          → tests/test_pcp_state_machine.py
  ↓
Passo 3  → TeamService + NPC/entrada                   → tests/test_pcp_formar_time_e_entrar.py
  ↓
Passo 4  → waypoints.json + gravador                   → tests/test_pcp_waypoints_reproduziveis.py
  ↓
Passo 5  → limapeza 1/2 (loop onda→mob)                → tests/test_pcp_limpeza_1_isolada.py
  ↓
Passo 6  → Boss Ye Chun                                → tests/test_pcp_boss_ye_chun.py
  ↓
Passo 7  → revive + retoma                             → tests/test_pcp_revive_e_retoma.py
  ↓
Passo 8  → loot (diario) + saída                       → tests/test_pcp_loot_e_saida.py
  ↓
Passo 9  → logs/transições + métricas                  → tests/test_pcp_observabilidade.py
```

**Cada passo termina com um teste que roda sem o jogo.** O scaffold do Passo 0
já deve carregar (`graphify update .` atualiza o grafo; `rtk ruff check .`
pelo hook pós-edit; cobertura `pytest --cov`).

---

## 7. Resumo de decisão (para `docs/decisoes/pcp.md`)

- **Líder = tanker** (v2 não negociável). Validado em `__init__`.
- **`modules/pcp/` rejeitado** — não existe no repo; PCP é `bot/pcp/`, herda de
  `RotinaDeCave`, isolado de `bc/`/`app/`/`hh/` por `tests/test_ecossistemas.py`.
- **MEMÓRIA PRIMEIRO** — `AlvoInfo.fonte`/`pela_memoria`; tela só como fallback
  (`core/vision`), nunca como fonte primária.
- **Morte ≠ HP==0** — `MorteDoAlvo` é identity-locked (`docs/decisoes/alvo-continuar-daqui.md`); PCP usa `.caiu(id)` + N leituras.
- **Não existe "fase 2" do boss.** No Raaski as "fases" 1 e 2 são as duas LIMPEZAS de
  mobs que vêm ANTES dos bosses; não há transformação do Ye Chun em código nenhum.
  O veredito de morte é `MorteDoAlvo` (hp<=0 + identidade), não "sair de combate".
- **Orçamento 90/80 s** — a luta de fase sai POR TEMPO (o Raaski não sai antes por "zerou"); implementado com `time.time()`.
- **Nenhuma coordenada nova sem gravador** — `waypoints.json` preenchido pelo
  modo training, escalado por `_from_base`.
- **Login é a base** — PCP não reimplementa watchdog/relvin; herda de
  `RotinaDeCave._guard` → supervisor.
