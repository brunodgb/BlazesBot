# PCP (Purple Cloud Palace) — Engenharia Reversa do RaaskiBot e Transplante

> Caderno de decisão e especificação técnica da rotina **PCP (Purple Cloud Palace)**,
> extraída diretamente do executável `RaaskiBot.exe` (SHA-256 `3355D4C3...98016D`) e
> mapeada para o ecossistema Python do BlazesBot (`blazesbot/bot/pcp/`).
>
> Data de extração: 07/10/2026.

---

## 1. Identidade do Alvo e Evidências Extraídas

No `RaaskiBot.exe`, a rotina de PCP é governada pela função central de 7.676 bytes:
* **Função principal do laço PCP**: `FUN_0047830c` (`0x0047830c`, 7.676 bytes)
* **Sub-rotina de Limpeza de Fase (KillPhaseAt)**: `FUN_004b9c70` (`0x004b9c70`, 3.393 bytes)
* **Sub-rotina de Boss (KillCaveBoss)**: `FUN_004b6e68` (`0x004b6e68`, 1.946 bytes)
* **Sub-rotina de Limpeza de Adds (ClearSpecterServants)**: `FUN_004b8160` (`0x004b8160`, 1.488 bytes)
* **Sub-rotina de Sincronização / Preparação (GetReady)**: `FUN_004b0274` (`0x004b0274`, 2.656 bytes) e `FUN_004a3f40`
* **Sub-rotina de Saída da Instância (ExitCave)**: `FUN_004bae7c` (`0x004bae7c`, 1.838 bytes)
* **Sub-rotina de Recuperação / Aborto (RecoverPcp)**: `FUN_004bd4c8` (`0x004bd4c8`, 1.628 bytes)
* **Configuração de Saque Dourado (SetDistributionMode)**: `FUN_004afe5c` (`0x004afe5c`, 982 bytes)
* **Perfil JSON real analisado**: `scripts/Tsuki65.json` (seção `"pcp"`).

---

## 2. A Máquina de Estados Reversa do RaaskiBot

A análise estática do fluxo revelou a sequência exata de estados e guardas executados:

```
[01. VERIFICAÇÃO INICIAL]
    Verifica se o personagem já está dentro da instância ("Started inside the cave").
    Se sim: executa ExitCave (FUN_004bae7c) imediatamente para resetar a posição fora da cave.
    Carrega as listas de dados: "Default dice and abandon list loaded" (FUN_004b87dc).
    Se correio/venda estiver pendente: usa Return Charm e despacha ("Mail: leaving to deliver the loot.").

[02. DESLOCAMENTO ATÉ CLOUD ISLAND]
    Monta na montaria (MountUpCave, FUN_00481b90) se a distância for >= 31 unidades.
    Executa TravelRoute (FUN_004b2714) para Cloud Island.
    Em Cloud Island, anda até o spot de entrada:
    Coordenada do Mundo: (-715, 691) | Clique minimapa: (919, 115).
    Se não conseguir chegar: loga "Couldn't reach the PCP entrance." e aborta.
    Ao alcançar a entrada: loga "At Cave Entrance" e entra em estado "gathering".

[03. FORMAÇÃO E SINCRONIZAÇÃO DA EQUIPE]
    Log: "Team Invite" -> FUN_004b0274 ("Checking team members...").
    Se algum membro estiver desconectado: aguarda até 40s ("Offline char: [X]. Waiting 40s to try again.").
    Quando todos os membros estiverem no raio de encontro: "Team synchronized at [...]".
    Configuração de Saque (se Líder):
    Se distGolden == true: abre o menu do próprio personagem ("myself") e clica
    em distributionMode -> "Golden" (FUN_004afe5c).

[04. ENTRADA NA INSTÂNCIA (PCP)]
    Log: "entering".
    Interage com o NPC "Soul of Flood Dragon" via teleToPCP ("to enter the cave").
    Aguarda a troca de mapa / tela de loading.
    Confirmação: Log "Inside PCP."
    Espera todos os membros da equipe entrarem: Log "All in cave" (timeout de espera: 180s = 0xb4).

[05. FASES DE LIMPEZA (CLEARING PHASES 1 & 2)]
    O bot executa duas fases iteradas (ppuStack_1a4 e ppuStack_1a0) via FUN_004b9c70 (KillPhaseAt):
    * FASE 1: Orçamento configurado de 90 segundos (phase1Seconds).
    * FASE 2: Orçamento configurado de 50 segundos (phase2Seconds).
    Mecânica da Limpeza:
    - O grupo se move para a coordenada central do spot da fase.
    - COLEIRA DE SPOT: A distância do char ao centro é medida continuamente (FUN_00557bb4).
      Se distancia > 5 unidades (DAT_00000005), o bot interrompe o ataque e anda
      de volta ao centro (FUN_0047b31c) com sleep de 300 ms!
    - DETECÇÃO DE MORTE: Usa template matching de Dead Target.bmp e Target Full Hp.bmp.
      Se o mob morrer ou ficar 3.000 ms sem tomar dano, força troca de alvo (TAB).
    - STAGGER: Membros aplicam atraso de (member_index % 6) * 40 ms para não colidir requisições.
    - Ao estourar o tempo ou zerar alvos: "Kill phase complete" e sincroniza no próximo ponto.

[06. LIMPEZA RESIDUAL DE ADDS (CLEAR SPECTER SERVANTS)]
    Antes de avançar para os bosses, chama FUN_004b8160 (ClearSpecterServants).
    Procura e elimina qualquer "Specter Servant" que tenha sobrado na rota.
    Log: "Checking for Specter Servants" -> "[N] killed" -> "No Specter Servant on screen".

[07. SUB-BOSS: CORAL GOBLIN]
    Deslocamento até a arena em (X: 259, Y: -12).
    Sincroniza equipe: Log "At Coral Goblin" (timeout 180s).
    Combate: KillCaveBoss(alvo="Coral Goblin", tries=3, timeout=15 min).
    Condições de término do combate:
    - Boss morre (ou sai da lista de alvos da equipe: "[boss] is gone from the team's targets").
    - Se não for achado em 3 tentativas: "assuming it's already down".
    - Timeout de segurança: 15 minutos (899.999 ms).
    Pós-luta: Nova chamada a ClearSpecterServants para limpar adds convocados.

[08. BOSS FINAL: YE CHUN]
    Permanece na arena (X: 259, Y: -12).
    Combate: KillCaveBoss(alvo="Ye Chun", tries=3, timeout=15 min).
    Pós-morte do Ye Chun:
    - SleepMs(2000): pausa obrigatória de 2.000 ms para os itens droparem e o jogo registrar.
    - Log: "Ye Chun Killed".

[09. FINALIZAÇÃO E SAÍDA DA INSTÂNCIA]
    Chama FUN_004b9870 (WrapUpFight, timeout 5s): espera o personagem sair do combate ("Out of battle").
    Sincronização final da equipe no NPC de saída (timeout 180s).
    ExitCave (FUN_004bae7c):
    - Interage com o NPC "Soul of Flood Dragon" dentro da dungeon.
    - Seleciona a opção "to leave PCP".
    - Líder e membros saem para Cloud Island.
    Métricas da run:
    - Log: "Completed [N] runs in [tempo] | Average run time: [tempo]".

[10. WATCHDOG E TRATAMENTO DE ERROS (ABORT & RECOVER)]
    Thread de vigia a cada 1.000 ms:
    - Preso sem andar/batalhar por >= 120s: AbortPcpRun("stuck for 120s").
    - Caixa de confirmação de DC por > 58s: pressiona ESC e AbortPcpRun("disconnect").
    - Membro sumiu do time: AbortPcpRun("team").
    - Char morto por tempo excessivo: AbortPcpRun("dead for Ns").
    - Em caso de falha: FUN_004bd4c8 (RecoverPcp) tenta ExitCave; se persistir,
      fecha o executável do jogo para o supervisor realizar relogin limpo.
```

---

## 3. O que o RaaskiBot faz BEM (Lições para absorver)

1. **A Coleira de Spot Estrita (Raio 5)**:
   Em vez de deixar o personagem perseguir mobs correndo e lurar a sala inteira (causando wipe), o RaaskiBot ancora rigidamente o personagem a um raio de 5 unidades do centro da fase. Se ultrapassar, interrompe o ataque e volta.
2. **Sub-boss Coral Goblin antes de Ye Chun**:
   Muitos bots ignoram o Coral Goblin ou assumem que só existe Ye Chun. O RaaskiBot trata explicitamente os dois bosses em sequência na mesma arena `(259, -12)`.
3. **Limpeza Intermediária de Specter Servants**:
   A rotina dedicada `ClearSpecterServants` entre as fases impede que adds fiquem batendo na curandeira/fada enquanto o grupo viaja para o boss.
4. **Stagger Anti-colisão de Membros (`(idx % 6) * 40 ms`)**:
   Distribui os pacotes de ação dos 5 clientes para não sobrecarregar o cliente ou gerar picos de concorrência simultânea.
5. **Critério Inteligente de Fim de Boss**:
   Não depende apenas de HP zero na tela: se o boss sumir da lista de alvos da equipe (`is gone from the team's targets`), encerra o combate com segurança.

---

## 4. Onde o BlazesBot é SUPERIOR ao RaaskiBot

| Aspecto | RaaskiBot | BlazesBot (Nossa Vantagem) |
|---|---|---|
| **Aquisição de Alvo** | Template matching em imagem (`Dead Target.bmp`, `Target Full Hp.bmp`) com delays de 100ms–1000ms. | **Memória Primeiro (`TargetHybrid`)**: lê ID, HP e nome do alvo em < 1ms diretamente do processo. |
| **Veredito de Morte** | Confere por imagem na tela se o alvo sumiu ou ficou cinza. | **`MorteDoAlvo` (Identity-Locked)**: trava no ponteiro/ID do alvo e confirma morte em 10ms sem ambiguidade. |
| **Envio de Teclas/Mouse** | Usa `WM_ACTIVATE`, mexe cursor ou posta cliques com delays altos. | **`Input` (PostMessage puro)**: nunca rouba cursor, roda 5 clientes minimizados ou em background simultaneamente. |
| **Arquitetura & Resiliência** | Monolito Delphi/C++Builder compilado com threads duras. | **Python desacoplado por ecossistemas**: `RotinaDeCave`, testes AST (`test_ecossistemas.py`), watchdog integrado com auto-relogin. |

---

## 5. Estrutura do Novo Ecossistema `blazesbot/bot/pcp/`

Seguindo as regras de isolamento do projeto (`CLAUDE.md`), o novo ecossistema mora em:

* `blazesbot/bot/pcp/__init__.py`: Exporta `PCPRoutine`, `PCPState`.
* `blazesbot/bot/pcp/mapa_pcp.py`: Waypoints, coordenadas dos spots, arena dos bosses `(259, -12)`, entrada em Cloud Island `(-715, 691)`, leash de raio 5 e constantes de tempo.
* `blazesbot/bot/pcp/bosses.py`: Mapeamento de nomes de alvos na memória (`"Coral Goblin"`, `"Ye Chun"`, `"Specter Servant"`).
* `blazesbot/bot/pcp/routine.py`: Classe `PCPRoutine(RotinaDeCave)` com a máquina de estados completa.
