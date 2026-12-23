# Módulo PCP (Purple Cloud Palace) — 1º boss "Ye Chun" — dentro do BlazesBot

**Versão 2.** Revisa o guia anterior com as informações do Bruno: o BlazesBot já existe (Python), o PCP entra como um **ecossistema/módulo novo**, o concorrente de referência é o **RaaskiBot**, a rotação de skills já está desenhada, as coordenadas ainda serão coletadas, e a leitura de vida/nome dos mobs usa **Cheat Engine integrado**.

Legenda: **[observado]** = visto nos vídeos · **[informado]** = dito pelo Bruno · **[a confirmar]** = hipótese ou lacuna.

---

## 1. O que mudou em relação à v1

| Antes (v1) | Agora (v2) |
|---|---|
| Achei que "Specter Shark" era o 1º boss | O boss é **Ye Chun** [informado]. Specter Shark e Coral Goblin são **mobs das fases de limpeza** [observado + informado] |
| Phase 1 = 90 s e Phase 2 = 80 s eram "fases do boss" | São **duas fases de limpeza de mobs ANTES do boss** [informado] |
| Construir bot do zero, com visão por imagem/OCR | **Módulo dentro do BlazesBot**, reaproveitando o que já existe. Leitura de mobs via **Cheat Engine**, não OCR [informado] |
| Rotação de skills a desenhar | **Já desenhada** [informado]: só encaixar por papel/fase |
| Rota/coordenadas | **Ainda serão coletadas** [informado]: definir formato e ferramenta de captura |
| Líder qualquer | **Líder = sempre o tanker**, é quem **começa a atacar o boss** [informado] |

---

## 2. Fluxo completo do run (revisado)

```
IDLE_HUB
  → FORMAR_TIME (líder convida 4 membros)
  → ABRIR_NPC ("Soul of Flood Dragon")
  → ENTRAR_DUNGEON ("Enter Purple Cloud Palace")
  → LIMPEZA_1  (mobs da área 1 — orçamento de ~90 s)      ← Specter Shark etc.
  → LIMPEZA_2  (mobs da área 2 — orçamento de ~80 s)      ← Coral Goblin etc.
  → BOSS "Ye Chun" (tanker/líder inicia; demais entram)
  → LOOT / DISTRIBUIÇÃO
  → SAIR ("Leave Battle" / saída da instância)
Transversais: MORTO→REVIVER · TIMEOUT · ERRO · POP-UP INESPERADO
```

**Mapeamento com o que aparece nos vídeos [observado]:**
- V1 ~1:42 até V2 ~1:00: limpeza da área 1 (cenário subaquático "Shark Sea", alvo "Specter Shark", textos "Dodge/Block", curas verdes, "Leave Battle" ao fim da luta).
- V2 ~1:18 em diante: área 2 (pilar de cristal, alvo "Coral Goblin", quest "Kill Hollow Demon Ghost 1/1").
- **Hipótese [a confirmar]:** a figura dentro do pilar de cristal em V2 ~1:24 pode ser o **Ye Chun** selado, liberado quando a limpeza 2 termina. **Os vídeos terminam antes do boss**, então o combate com Ye Chun não foi filmado.

---

## 3. Arquitetura dentro do BlazesBot

Princípio: **o PCP não reimplementa nada que o BlazesBot já faz.** Ele é um módulo que orquestra capacidades existentes através de interfaces pequenas.

```
blazesbot/
  modules/
    pcp/
      pcp_module.py      # entrada do módulo (Start/Stop, config)
      state_machine.py   # estados da seção 2
      roles.py           # TANKER(líder) / DPS / HEALER
      phases.py          # LIMPEZA_1, LIMPEZA_2, BOSS (dados + lógica)
      waypoints.json     # coordenadas (a coletar)
      config.json
```

### 3.1 Interfaces (contratos) que o módulo consome

Em vez de acoplar o PCP ao Cheat Engine ou à rotação, defina contratos. Assim dá para testar sem o jogo aberto e trocar a fonte depois.

| Interface | Responsabilidade | Fonte real |
|---|---|---|
| `MobReader` | `target_name()`, `target_hp()`, `target_is_dead()`, `mobs_alive_nearby()` | **Cheat Engine integrado** [informado] |
| `SkillRotation` | `tick(role, phase)` executa a próxima skill conforme a rotação | **rotação já desenhada** [informado] |
| `Navigator` | `go_to(waypoint)`, `at(waypoint)` | navegação do BlazesBot + `waypoints.json` |
| `TeamManager` | `form_team(members)`, `team_ok()` | cliques de convite (fluxo do V1) |
| `ClientPool` | um worker por conta, líder orquestra | BlazesBot (multi-cliente) |
| `Clock` | timeouts por fase | stdlib |

Regra: **o módulo PCP só fala com essas interfaces.** Se hoje o CE devolve o HP, amanhã outra fonte pode devolver sem mexer na máquina de estados.

### 3.2 Leitura via Cheat Engine — pontos de desenho
- Fornecer ao PCP apenas **fatos já interpretados** (nome do alvo, HP atual/máx, vivo/morto), nunca endereços de memória espalhados pelo módulo. Endereços/offsets ficam **isolados num único arquivo** (`offsets.json`), para atualizar quando o jogo mudar de versão.
- **Um leitor por cliente** (cada conta é um processo). O líder/tanker lê o alvo dele; os membros podem consumir o alvo do líder (assist) em vez de cada um ler tudo — menos carga e menos divergência.
- **"Morreu" deve ser robusto:** HP == 0 por N leituras consecutivas ou nome do alvo mudou/zerou, para evitar falso positivo de uma leitura ruim.
- **Fallback opcional:** manter a leitura por tela (barra de HP no topo) como plano B se o CE falhar. Não é prioridade.

---

## 4. Passo a passo de desenvolvimento (ordem recomendada)

Cada passo termina com um **teste que roda sozinho**.

### Passo 0 — Mapear o que o BlazesBot já oferece (antes de escrever código)
A outra sessão deve **ler o código existente** e responder: como o BlazesBot representa um módulo? Como é a rotação de skills hoje? Como o CE é consumido? Como os clientes são gerenciados? Só então decidir onde o PCP se encaixa.
- **Entregável:** 1 página com "pontos de extensão" encontrados. **Teste:** módulo vazio `pcp` carrega e aparece no menu/lista do BlazesBot sem quebrar nada.

### Passo 1 — Configuração e papéis
- Config espelhando o RaaskiBot [observado na tela do concorrente]: papel **Leader/Member**, lista de membros, opções (`use_mount_on_revive`, `use_package_of_courage_badge`, `use_teleport_stone_on_mail`, `set_distribution_golden`), tempos das fases.
- Regra nova [informado]: **o líder é sempre o tanker.** Validar na inicialização (o líder tem perfil de tank), recusar iniciar se não.
- **Teste:** carregar/salvar `config.json`; erro claro se não houver líder-tanker.

### Passo 2 — Máquina de estados (esqueleto, sem jogo)
- Implementar os estados da seção 2 com transições, timeouts e logs. Cada estado tem **entrada, ação, saída, timeout**.
- Usar **mocks** de `MobReader`, `Navigator`, `SkillRotation`.
- **Teste:** simular um run completo com mocks e ver a sequência de logs correta, incluindo um caminho de timeout e um de morte.

### Passo 3 — Formar o time e entrar
Fluxo observado [V1 0:06–1:18]:
1. (Se necessário) desfazer time antigo ("Team Dismissed").
2. Abrir janela social → **clique direito no nome → "Team up"** para cada membro; esperar `accepted your invitation` no chat; retry com timeout.
3. Líder fala com **"Soul of Flood Dragon"** → link **"Enter Purple Cloud Palace"**.
4. Se aparecer `Scenario just reached maximum amount limit`, **esperar e tentar de novo** (no vídeo ficou ~45 s tentando) [observado].
5. Confirmar entrada pela troca de mapa ("Shark Sea").
- **Atenção:** apareceu um pop-up "Please input the name you want to block" no V1 ~0:16 — tratar pop-ups inesperados (detectar e cancelar).
- **Teste:** formar o time e entrar 10 vezes seguidas.

### Passo 4 — Coleta de coordenadas (ferramenta, não só dados)
Como você ainda vai coletar, vale criar um **modo gravador**: uma tecla de atalho que salva a posição atual do personagem com um rótulo. Assim você anda pela dungeon uma vez e o arquivo se monta sozinho.

Formato sugerido (`waypoints.json`):
```json
{
  "limpeza_1": {
    "budget_s": 90,
    "waves": [
      { "name": "onda_1", "points": [[x, y]], "expect_mobs": ["Specter Shark"] }
    ]
  },
  "limpeza_2": {
    "budget_s": 80,
    "waves": [
      { "name": "onda_1", "points": [[x, y]], "expect_mobs": ["Coral Goblin"] }
    ]
  },
  "boss": { "arena": [x, y], "name": "Ye Chun" }
}
```
- **Teste:** gravar um percurso curto, reproduzi-lo e verificar que o personagem chega aos mesmos pontos.

### Passo 5 — Fases de limpeza (núcleo do módulo)
Para cada fase (`LIMPEZA_1`, depois `LIMPEZA_2`):
1. Ir ao primeiro ponto da onda (`Navigator`).
2. **Loop de alvo:** selecionar o próximo mob → atacar com `SkillRotation.tick(role, phase)` → perguntar ao `MobReader` se `target_is_dead()` → **quando morrer, partir para o próximo mob** [informado].
3. Passar para a próxima onda quando `mobs_alive_nearby() == 0` (ou quando a lista esperada acabar).
4. **Orçamento de tempo:** 90 s (fase 1) e 80 s (fase 2) [informado]. Interpretação a confirmar: é um **tempo máximo** da fase (se estourar, aplica a política de falha) ou um **tempo-alvo**? Implementar como máximo configurável.
5. Fim da fase: sem mobs vivos → próxima fase.
- **Por que limpar antes:** mobs vivos atrapalham o boss [informado]; portanto a transição para o boss deve exigir **"zero mobs relevantes vivos"**, não só "acabou o tempo".
- **Teste:** rodar a limpeza 1 isolada e medir tempo e número de mobs mortos; repetir 10 vezes.

### Passo 6 — Boss "Ye Chun"
1. Condição de início: limpeza 2 concluída e **alvo identificado como "Ye Chun"** pelo `MobReader` (conferir o nome antes de atacar).
2. **O líder/tanker ataca primeiro** [informado]. Os demais entram depois do tanker ter o aggro.
3. Regra de entrada dos membros: [a confirmar] — por tempo (ex.: N segundos após o tanker), por HP do boss, ou por evento. Implementar como parâmetro.
4. Rotação por papel (TANKER/DPS/HEALER) com a rotação já desenhada.
5. Fim: `target_is_dead()` para Ye Chun → loot.
- **Teste:** como os vídeos não mostram o boss, usar um **mock do Ye Chun** (HP descendo) para validar a lógica antes do teste real.

### Passo 7 — Sobrevivência e revive
- Poção por limiar de HP (aba Potions do concorrente), revive de personagem morto, `use_mount_on_revive`.
- Voltar ao ponto certo da fase depois de reviver (a máquina de estados guarda "estado anterior").
- **Teste:** forçar morte de um membro e do tanker; ver se revivem e retomam.

### Passo 8 — Loot e saída
- Confirmar loot pelo chat (`You got …`) e distribuição (`Set Distribution to Golden`).
- Saída da instância; reiniciar o ciclo se estiver em modo loop.
- Mail/Teleport Stone: **extensão posterior**.

### Passo 9 — Observabilidade
- Log por transição de estado: hora, estado, motivo, conta. Com 5 clientes isto é o que permite depurar.
- Métricas por run: tempo por fase, mobs mortos, mortes, falhas. Ajudam a calibrar os 90/80 s.

---

## 5. Política de falha (a definir)

| Situação | Proposta inicial |
|---|---|
| Fase estoura o orçamento com mobs vivos | Tentar mais N segundos; depois sair e reiniciar |
| Tanker morre | Reviver; membros pausam o ataque até o tanker voltar [a confirmar] |
| Membro morre | Reviver sem interromper o resto |
| Boss não morre no tempo limite | Sair e reiniciar |
| CE perde leitura | Pausar o ataque e logar; não "chutar" estado |
| Pop-up inesperado | Cancelar e retomar o estado |

---

## 6. Lacunas restantes

1. **Círculos verdes no chão** durante a luta da fase 1 [observado]: perigo, zona segura ou cura? Se for mecânica a evitar, afeta `Navigator` e `SkillRotation`. Pode ser dos mobs das fases de limpeza e não do boss.
2. **Mecânica do Ye Chun:** não aparece nos vídeos. Há fases, invocações ou áreas de perigo?
3. **Quando os membros entram** depois do tanker (tempo, HP do boss, evento).
4. **Orçamento 90/80 s:** é máximo ou duração fixa?
5. **Há mais de uma onda por fase?** Quantas posições de mob?
6. **Pop-up "block":** erro do bot de referência ou etapa intencional?

---

## 7. Prompt pronto para colar na outra sessão

> Estou desenvolvendo, dentro do **BlazesBot** (Python, já existente), um módulo novo chamado **PCP** que automatiza o 1º boss ("Ye Chun") da cave Purple Cloud Palace com 5 contas (líder = tanker, 4 membros). Como referência, existe um concorrente (RaaskiBot) cuja interface já analisei.
>
> Fluxo: formar time → NPC "Soul of Flood Dragon" → entrar → **duas fases de limpeza de mobs (orçamentos ~90 s e ~80 s)** → boss Ye Chun (o tanker/líder ataca primeiro) → loot → sair.
>
> Já tenho: a **rotação de skills desenhada** e a **leitura de vida/nome do alvo via Cheat Engine integrado**. Ainda **não** tenho as coordenadas.
>
> Anexo o documento "PCP_boss1_passo_a_passo.md" (v2). Comece pelo **Passo 0**: leia o código do BlazesBot e me diga quais são os pontos de extensão para um módulo novo, como a rotação e o CE são expostos hoje e como os múltiplos clientes são gerenciados. Só depois proponha o esqueleto (Passos 1–2). Use interfaces (`MobReader`, `SkillRotation`, `Navigator`, `TeamManager`) para o módulo não depender diretamente do CE. Em cada passo, dê um teste simples antes de avançar e **pergunte-me** quando faltar informação em vez de inventar.
