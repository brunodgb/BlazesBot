# TAREFAS concluídas (arquivo)

Seções do `TAREFAS.md` com todos os itens `[x]`, movidas VERBATIM para cá em
07/11/2026 para o arquivo vivo ficar só com o que está aberto (cada leitura do
`TAREFAS.md` inteiro custava ~20 mil tokens). Ordem original preservada.

# TAREFAS — itens decididos no grilling de 30/09/2026 (auditoria, Fase 4)

## D1 — alvo parado / mira em mim (HH, mob comum)
- [x] Código: `bot/alvo_parado.py` + gancho no laço + `AlvoInfo.sou_eu` + `so_a_mira_em_mim` perto de boss
- [x] Correções da revisão adversarial (régua reinicia no disparo, troca de id antes do filtro da tela, log "a mira sou eu")
- [x] Teste unitário da peça (`tests/test_alvo_parado.py`)
- [x] Teste de integração no laço (`tests/test_alvo_parado_no_laco.py`)
- [x] Docs: `hh.md` (decisão nova + exceção do F1) e docstring de `reancorar_o_alvo`
- [x] Commit

## Código sem uso (decisão do usuário: pode apagar)
- [x] `config.py`: 4 propriedades sem chamador; as 2 em uso leem o mapa da BC direto
- [x] `mural.py`: `anunciar_limpeza` / `limpeza_pendente` / `_LIMPEZAS`
- [x] `hh/routine.py`: `MAX_SEGUNDOS_ATE_A_PORTA` e `VOLTAS_ANTES_DE_RECUPERAR`

## Engenharia anunciada sem veto
- [x] E3: limpeza da bolsa "a cada N voltas desde a última"
- [x] E4: teto do diálogo, LIMITE_INICIAL 0,65 → 0,60
- [x] E5: linhas DIAG só no log de dev
- [x] MÉDIO 5 (backend): `summary()` publica `parada` com o motivo
- [x] MÉDIO 5 (tela): selo "Parada" na aba Contas + build (13/10/2026: ponto âmbar parado + selo na coluna Run + estado no painel da conta) — estava BLOQUEADO: a web v3 tinha
  edição não commitada de outra sessão; o build empacotaria o trabalho dela

## Com teste / validação ao vivo
- [x] E6 (medição): a linha CASOU registra o desvio contra a posição esperada
- [x] E6 (troca para região): depende de casamentos no log — 0 em 26-27/09; 87 em 12-13/10, feito junto com o A17 (13/10/2026)
- [x] E7: porta da HH pergunta pela entrada em vez do sono cego de 0,75 s
- [x] E8: hover do Pick Mode por PostMessage (interruptor)
- [x] E9: extrair o aceitador de convite do `team.py`; depois S11-04 e S12-04

## Fechamento
- [x] Portão verde em todo commit + testes dos arquivos tocados (diretriz de 06/10)
- [x] `graphify update .`

# TAREFAS — login em tela 1366x768 e melhorias do login (06/10/2026)

## Feito
- [x] Captura na resolução do jogo quando a tela encolhe o cliente (`core/resolucao.py`) — 4c2b473
- [x] Login não redimensiona mais a janela; mínimo = 1024 de largura — fa289a2
- [x] Invariante + porquê medido (`INVARIANTES.md`, `decisoes/cliques-e-resolucao.md`) — b520d2b
- [x] Validação ao vivo: cliente novo, conta14 até o mundo — 749 simulado 16,2 s; 768 em 14,3 s; tela real 1366x768 (4 monitores, sem trava) 14,9 s e 14,6 s

# TAREFAS — pedidos de 06/10/2026 (tutorial, V3 padrão, BC/HH, trabalho pendente)

## Trabalho pendente de outra sessão, assumido e commitado por assunto
- [x] `supervisor.py` e `web_app.py` voltam para dentro do teto de linhas — 7ce3865 (gerente.py), a45d31d (web_log.py)
- [x] CLAUDE.md: protocolo TAREFAS.md e isolamento de escopo — 231470c
- [x] Login: reabertura fria da renderização desatualizada (`LoginRenderStale`) + INVARIANTES — a393ff7
- [x] Coleira do ponto: raio 12 → 20 — 06c5d2f
- [x] Cura do APP: não bebe a poção de fora de batalha em luta — 44a7f03 (+ afb777c docstring)
- [x] Time do APP: macro individual por conta + o líder espera o time completo antes da macro — 53dc744
- [x] Pick Mode: sem o ESC depois do clique — 2e1fa50
- [x] Exportar/importar a macro do APP — fc651e7
- [x] Painel da conta: vida do alvo e botão dos itens a apagar — 22f437b
- [x] O app abre a V3 — 7788e02 + 09d07cc (a troca do web_app.py tinha ficado fora)
- [x] Botão "Abrir guia completo" (`abrir_tutorial`) — 7f29b9a
- [x] WebView2 com menos processos + coleta ao soltar o cliente — ad12d63
- [x] Pacote: mensagem de entrega e sem os auxiliares antigos — 277aa8c

## Fechamento
- [x] Portão verde em todo commit + testes dos arquivos tocados (suíte inteira: 986 passam; as 2 falhas locais vêm de um arquivo não versionado — `blazesbot/.ua/`; o `docs/PCP.md` É versionado, corrigido em 15/10/2026)
- [x] `npm run build` e `graphify update .`
- [x] Conferir as telas no preview (aba Tutorial: 0 px de rolagem; guia: HH sem Modo, sem erro de JS)

# TAREFAS — seleção de servidor no login (11/10/2026)

## Soluções (4) aplicadas
- [x] S1: `sleep(1.0)` após o clique (de 0,4s) — o jogo precisa render o realce
- [x] S2: `detect(frame=ultimo_quadro)` — reaproveita a captura, evita recaptura
- [x] S3: `_anchored(..., frame=ultimo_quadro)` — idem para o botão Ok
- [x] S4: memória-primeiro (`det.state != SERVER_LIST`) antes de `find_highlighted_row`

## Validação
- [x] Portão de commit verde + testes dos arquivos tocados (331 passam)
- [x] `graphify update .`
- [x] Ao vivo: apertar Ok sem precisar recapturar, sem travar na lista — 13/10/2026, conta15, 8 logins seguidos: "Servidor já vinha selecionado" e Ok em 0,36-0,69 s, nenhum travado

