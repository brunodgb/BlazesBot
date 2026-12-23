# TAREFAS — APP: o time sozinho (26/11/2026)

Implementado e com portão verde; NENHUM item marcado porque falta a conferência
no log/jogo (definição de pronto do `AGENTS.md`).

- [ ] Opções do líder "atacar só com N juntos" e "derrubar quem ficar sozinho" (config + tela) — conferir na tela: só o líder com time vê; salvar e reabrir mantém
- [x] Guarda `bot/sozinho.py` no APP, caminho dos 240 s — ao vivo 26/11 (conta15): log, só o PID dela encerrado, relogin, cartão no Histórico
- [ ] Guarda na FADA e caminho dos 20% — não houve dano nem Fada no teste
- [x] Só revidar com menos de N juntos, montando o time parado — ao vivo 26/11: `Time: 2 de 3 juntos -- fico parado e só revido.`, time formado pela conta15
- [x] Quem convida = quem lidera o time no jogo — ao vivo 26/11: `time_do_jogo()[0]` = coroa; liderança passa na hora
- [ ] AO VIVO: atacado, revida; companheiro em batalha, entra (teste foi na cidade, sem mob)
- [ ] AO VIVO: sozinha < 20% sai do jogo; o personagem some do mundo na hora (Q26)
- [x] AO VIVO: membro caído na memória do time (Q21) — continua na lista e com a vida lida; a memória atual NÃO diz quem está offline

# TAREFAS — login em tela 1366x768 e melhorias do login (06/10/2026)

## Conferir no PC do amigo (único jeito de ver a trava real: 1 monitor só)
- [ ] Log deve mostrar "Resolução do jogo: 1024x768; cliente da janela: 1024x749 (a tela encolheu a janela: a captura é ampliada)" e depois "No mundo como ..."
- [ ] Jogo no mundo a 749: clique de UI abaixo de y=749 (barra de atalhos, chat) vai num lParam além do cliente — só o Enter Game (y=731) foi medido. Desde 07/10 o Enter Game calibra o modo da janela (`clique_reduzido`) e `login._finish` -> `fixar_modo_que_entrou` faz ele valer para TODO clique depois; no modo reduzido y=760 vira 741. Modo CRU medido em 13/10/2026 (Igni003, cliente encolhido de 918 para 880 com o jogo no mundo): clique em (903, 890) -- 10 px ABAIXO do cliente -- abriu e fechou a janela Character duas vezes; o jogo aceita lParam além da altura do cliente. Falta só o PC do amigo (lá o jogo desenha esticado, aqui ele refez o layout): a linha "Modo de clique desta janela: ..." e um clique na barra de atalhos que funcione
- [ ] Barra de tarefas cobre o pé da janela (área útil 720): conferir se a captura dessa faixa vem do jogo ou da barra

## Melhorias achadas nos testes (implementar depois)
- [x] Cliente recém-aberto: o login tenta as credenciais com o jogo ainda carregando em 640x480 sem captura, falha com "captura indisponível" e só passa pelo backoff (2-3 tentativas, ~3-7 s perdidos em TODO login de cliente novo). Esperar a âncora da tela de login aparecer, em vez de errar — `b7cffd1` (8 s cegos saíram; `esperar_a_primeira_tela`). Ao vivo 13/10, conta15, 7 clientes novos: "Primeira tela do login: confirmado em 0,33-0,66 s", nenhuma tentativa perdida
- [x] Janela parcialmente fora da tela (807 px numa tela de 768, com vários monitores): a seleção de personagem virou "conectado (fila ou personagem)" e o Enter Game foi pela "coordenada padrão" (515, 735) em vez da imagem (512, 731) — o BitBlt não vê a parte fora da tela. Avaliar `PrintWindow` por ctypes (o pywin32 não o expõe: `TENTAR_PRINTWINDOW`) — AVALIADO E REPROVADO por medição (`1dc8d7e`): o BitBlt enxerga a parte fora (abaixo do monitor e no de 1280x720) em 6 ms; o PrintWindow custa 77-93 ms sem ganho. A hipótese estava errada; a causa daquela queda segue sem log
- [x] Coordenadas calculadas do login saem 3 px fora das achadas pela imagem em TODA rodada (conta (625,395) x (628,392); plaquinha/Enter Game (515,640/735) x (512,636/731)) — recalibrar `Coords` da tela de login — `4f2ee56`. Ao vivo: "desvio=0 px" nos três alvos, a 1024x768, 1280x720, 1366x768 e 1632x918
- [x] Esperas cegas no caminho do login, medidas: `sleep(1.25)` depois do OK (a lista de servidores aparece ~1,6-1,9 s depois); ~2 s entre servidor confirmado e "aguardando entrar"; trocar por pergunta à tela — `c3e6db4` (o 1,25 s virou "o formulário sumiu?", confirmado em 0,86-1,46 s; sem captura fica o cego). Os ~2 s já não existiam: Ok -> "aguardando entrar" em 0,15 s desde `4e60408`
- [x] Remover "Resolução do jogo" e "Delay de lançamento" da interface (pedido do usuário, 06/10/2026) — 3a92fb7
- [x] Os trechos do `LoginRenderStale` no `supervisor.py` (reabertura fria) e as linhas dele no `INVARIANTES.md` — commitados em a393ff7 (06/10/2026)
- [ ] MELHORIA FUTURA (usuário, 01/11/2026 — não fazer agora): encurtar a viagem de venda da BC. Medido (auditoria, 77 vendas da conta01): 75,6 s por venda — Guild Token 8,3 s, auto-path até o Rich 8,7 s, Fay + auto-path até o Skull Herald ~35 s (28 s só de auto-path, 1,54x a reta). Dois caminhos a medir: vendedor perto da porta da cave (Ghost Din Woods, 1 min de medição) ou Teleport Stone gravada na porta no lugar de Fay + caminhada (exige N de venda >= 10). Relatório: itens 11 e 12 da auditoria de 01/11/2026

# TAREFAS — pedidos de 06/10/2026 (tutorial, V3 padrão, BC/HH, trabalho pendente)

## Pedidos do usuário
- [x] Remover o seletor V1/V2/V3 e o selo "Versão 3" — 3c9f811
- [x] HH só sozinho: a opção "Com a Fada" sai (interruptor) — 199186b (+ d5f75fa dica de Seguir)
- [x] Aba Tutorial enxuta, sem rolagem, levando ao guia completo — d7d2ca3 (0 px de rolagem em 1186x760 e 1170x740)
- [x] BC: remover "Nome do boss" e "Curar antes da 2ª fase" — 41a2d07
- [x] HH: o combate usa o "AoE até mana" da aba HH — a3eb306
- [x] Venda: slot inicial aceita no máximo 24 (BC e HH) — 87c013e
- [x] Mensagem de conta nova diz o estado real (ativa/inativa) — 6bd9c66
- [x] Guia web e dicas atualizados com tudo acima — 56d9064 (guia) e d5f75fa (dica de Seguir)
- [ ] `RAIO_DO_PERIMETRO` vira configuração do usuário: FEITO em 25/11/2026 como
  "Lonjura" na aba **APP**, abaixo da coordenada fixa (pedido do usuário; no time vale a
  do líder). Falta: conferir na tela e no log ("PERÍMETRO ... (limite N)" com o N salvo).

# TAREFAS — BC: "Ir direto ao boss" (pular a parada dos Gun Witch) — FEITO em 24/10/2026, falta validar ao vivo

- [x] Decisões: campo = `matar_guardas` invertido; boss morto = mirado + fase 2, senão a lista de entidades só pode negar; sem top-up antes do boss
- [x] `bot/mira_por_nome.py` (promovido do PCP), `CombateBC.fase_do_boss_direto`, `routine._direto_ao_boss`, `CAMINHO_DIRETO_AO_BOSS`
- [x] Tela: checkbox na aba BC, ponte, formulário, traduções, guia, `npm run build`
- [ ] Ao vivo, conta AoE com a opção ligada: sem parada em 104, "Direto ao boss: boss na mira em N s", run fecha "com prova", nenhuma saída com boss vivo
- [ ] Ao vivo, opção desligada: igual a hoje

(plano original abaixo)

**Pedido:** checkbox por conta na aba BC. Marcado, o personagem NÃO para no
waypoint dos Gun Witch (104,-406): passa por ele montado e só desmonta no
waypoint do boss (80,-406), onde mata os Gun Witch e o boss juntos (perfil AoE).
**Cuidado obrigatório:** garantir que o BOSS morreu antes de dar a run por fechada.

**Como é hoje (mapeado em 07/10/2026):**
- Rota: `ATE_OS_GUARDAS` monta e `seguir_rota(CAMINHO_ATE_O_BOSS)` termina em
  (104,-406) → `GUARDAS` (`bc/routine._do_guardas`) desmonta, luta com TAB e
  `alvo_esperado="Gun Witch"`, fim = flag de combate baixa 2,5 s; cura se < 50%;
  `largar_a_mira` → `ATE_O_BOSS` remonta e `goto((80,-406))` → `BOSS`.
- JÁ EXISTE `BCConfig.matar_guardas` (`config.py`, padrão True, tirado da tela de
  propósito: "chegar no boss com quatro mobs somando dano"). Com ele False o bot
  já passa montado, mas em DOIS trajetos (para em 104 e sai para 80) e pula
  `largar_a_mira` e `curar_antes_do_boss`.
- O boss NÃO é identificado: `lutar_contra_um_boss` bate na mira automática,
  `tabs_ao_morrer=0`, sem nome/id/`MorteDoAlvo`; vitória = sair de combate.
  É o risco descrito em `combate.py` (`EXIGIR_SAIR_DE_COMBATE_NOS_GUARDAS`):
  chega em combate, mata os Gun Witch, a flag baixa, `_boss_derrotado=True`,
  sai da cave com o boss vivo.
- A troca de id Gun Witch → boss aciona `_registrar_troca_de_fase` e declara a
  2ª fase (Break Soul) cedo.

**Decisões antes de codar (grilling + council):**
- [ ] Reaproveitar `matar_guardas` (invertido, voltando à tela) ou campo novo
  (`ir_direto_ao_boss`)? Preferência: reaproveitar — uma pergunta, um campo.
- [ ] O que conta como "boss morto" quando há Gun Witch junto: (a) o id/nome do
  boss visto na mira e depois `MorteDoAlvo` dele; (b) sair de combate SÓ depois
  de ter visto o boss; (c) os dois. Medir primeiro no log quantas vezes o nome
  "Blaze Skull Marshal" é legível na mira (INVARIANTES: nome não pode ser juiz
  único — 50% ilegível).
- [ ] Cura antes do boss: sem a parada, onde fica o top-up (< 50%)? No próprio
  ponto do boss antes de engajar, ou dispensar?

**Implementação (depois das decisões):**
- [ ] Config: campo em `BCConfig` + `web_app.conta_editor`/`salvar_personagem`
  + `web/src/editor/formulario.js` + checkbox em `AbaBC.vue` (grupo da rota) +
  `traducoes.json` (pt-br/en/es) + `npm run build`.
- [ ] Rota: um trajeto só até (80,-406) com a opção ligada (`CAMINHO_ATE_O_BOSS`
  + o ponto do boss), sem parada em (104); conferir `_situar_dentro_da_cave`
  (queda perto de 104 cai em `GUARDAS`, que tem de respeitar a opção) e a
  divergência já existente (74,-406) × (80,-406) em `mapa_bc`.
- [ ] Montaria no trecho: dano dos Gun Witch derrubando a montaria entre 104 e
  80 → o portão chama `limpar_o_combate` (a pé, sem AoE, fora do ponto do boss).
  Decidir: deixar seguir montado até 80 ou tratar a chegada em combate.
- [ ] Combate no boss com a opção ligada: `usar_aoe=True` desde o início e a
  vitória presa ao boss (decisão acima); não registrar fase 2 pela troca de id
  Gun Witch → boss; manter `largar_a_mira` antes de engajar.
- [ ] Docs: `INVARIANTES.md` (BC: "não desmonta antes do waypoint dos Gun Witch"
  ganha a exceção), `docs/decisoes/combate.md` (porquê + medição),
  comentário de `matar_guardas` em `config.py`, guia `web/public/tutorial.html`.

**Validação (contrato, não espelho):**
- [ ] Portão verde + `test_sem_chamada_orfa` (campo `settings.bc.*`).
- [ ] Ao vivo, conta AoE com a opção ligada, várias runs: log mostra passagem
  montada por (104), desmonte só em (80), boss visto na mira e morto antes de
  `fechar_run`; nenhuma run com saída da cave e boss vivo.
- [ ] Ao vivo, opção desligada: comportamento idêntico ao de hoje.

# TAREFAS — seleção de servidor no login (11/10/2026)

## Problema
`_do_server` capturava quadro 3x por tentativa (detect → find_highlighted_row
→ _anchored/ok), e a segunda captura podia falhar silenciosamente — a conta
ficava parada na lista com o servidor na tela mas sem confirmação.

## Tamanhos de tela e coordenadas (grilling 07-13/10/2026)
- [x] Mínimo do jogo 1024x720, cada dimensão sobe sozinha (`51d53cd`)
- [x] Altar Stone e saída da BC: espiral + ponto aprendido + link pela janela (`ff43aa7`, `88c47b2`)
- [x] Mundo 3D: âncora WORLD (x altura/768) nos outros pontos de NPC/chão e no raio do halo
- [x] Interface presa a canto: auditar os pontos fixos contra os prints de `D:\Versoes do Bot\Dimensoes`
- [x] Janelas móveis: link "Sell Item" do Rich Man pela imagem (sem ponto fixo)
- [x] Janelas móveis: janela Buy (aba, slot, botão, fechar) relativa à janela achada por imagem
- [x] Janelas móveis: caixa do reviver e caixa de confirmação relativas à caixa achada por imagem
- [x] Janelas móveis: botão Sell e slot da venda sem plano B fixo
- [ ] Rodada ao vivo do usuário (1024x768, 1280x720, 1366x768, arrastado) e conferência do log
  - [x] Só o LOGIN, 13/10/2026 (conta15, config.ini trocado só durante o teste e devolvido): 1024x768, 1280x720, 1366x768 e 1024x768 arrastada a (200,80) no carregamento — os quatro no mundo de primeira em 15,7-16,8 s, desvio 0 px, plaquinha e Enter Game no 1º clique
  - [x] Conferência SÓ LEITURA nos 8 clientes abertos (13/10/2026, todos 1024x768): reset_view, Surroundings, hotbar e zoom do minimapa a 1 px do previsto -- sem regressão no tamanho de produção
  - [x] Clique direito em monstro/pet respondido (13/10/2026): monstro ataca só a pé -> a espiral monta antes e para se o personagem sair do ponto; raio de 100 px mantido
  - [ ] BLOQUEADO NO USUÁRIO: rodada com cliques em NPC nos outros tamanhos (exige contas reais) e os logs dela — a conta15 (Igni003) é nível 1 e não entra na cave, então não serve para isto

## Login leve e sem travar (13/10/2026)
- [x] Escolha do servidor: Ok direto se a linha já vem marcada; captura nova até o realce no lugar do `sleep(1.0)`; "ausente" só com quadros novos (`4e60408`)
- [x] Captura falha não vira Cancel nem Ok sem prova (`e3043f7`)
- [x] Aviso desconhecido fechado pela moldura (`state_aviso_generico`); toda caixa tratada zera o relógio da tela de login (`3e11e3c`)
- [x] Teto: 3 cliques sem a caixa sumir reabrem o cliente (`bdca298`)
- [x] Ao vivo, PC forte: linha `Escolha do servidor: lista na tela -> Ok em X s` abaixo de 3 s — 0,36-0,69 s em 8 logins (13/10/2026)
- [x] PC do amigo (log de 13/10 21h): 3,7-7,7 s, sempre "já vinha selecionado" — o custo era o `detect` (busca de template ~220-250 ms lá, `detect` 2,8 s de mediana)
- [x] `detect` barato antes do servidor + porteiro da moldura (`1fc51b3`), números da lista em `login_lista.py` (`3575e63`), âncora da lista reaproveitada (`96471b6`) — diferencial 0 divergências em 114, lista 15 -> 4 buscas
- [ ] Ao vivo, PC do amigo: a linha `Escolha do servidor: ... Ok em X s` abaixo de 3 s; nenhum `PORTEIRO DO LOGIN ERROU`; no `latencia.jsonl`, `LoginStateDetector.detect` perto de 1 s
- [ ] Medir por que uma busca custa ~20x mais lá (suspeita: threads do OpenCV disputando CPU com várias contas) — se for isso, é a alavanca maior
- [x] Package of Courage: 1ª olhada vazia não encerra a busca, quadro da bolsa salvo na falta (`a83d9c2`)
- [ ] Ao vivo, PC do amigo: "package_courage apareceu na bolsa depois de X s" nas runs; se aparecer "Nenhum package_courage ... quadro da bolsa em logs/package/", olhar o quadro (bolsa com mais itens que a tela mostra?) e conferir a config de bolsas dele (38-43 itens para 1 bolsa = 30)
- [ ] Ao vivo: `Aviso não reconhecido...` fecha a caixa, com recorte em `logs/avisos/`; nenhum `O aviso não fecha com o clique` — ESPERA o servidor mostrar uma caixa que o bot não conhece (não dá para provocar); nenhuma apareceu nos 8 logins de 13/10
- [ ] Ao vivo, numa queda do servidor: "campo usuário não foi confirmado visualmente" perto de zero e nenhum "Parado na tela de usuário e senha" no vaivém do Acquiring IP — ESPERA UMA QUEDA REAL (não dá para provocar). Linha de base: 14.902 em 13/10 entre 01h e 08h59, todas antes das correções (10h25-10h50); zero depois delas, mas também não houve queda depois

## Histórico de Mortes (tela igual à de Quedas) — 13/10/2026
- [x] Refatoração: arquivo/print/poda das quedas sobe para `core/historico.py`
- [x] Núcleo `core/mortes.py` (registro, frases, relatório)
- [x] Registro no APP (`CicloDaMorte.resolver`) e no BC/HH (`RotinaDeCave._vigiar_a_morte`)
- [x] Vigia das caves usa a regra das duas leituras (`morte.morte_confirmada`)
- [x] Tela: `TabQuedas.vue` com `tipo="mortes"`, menu, tutorial, traduções + build
- [x] Portão de commit verde + preview conferido (Quedas igual, Mortes renderiza)
- [ ] Validar ao vivo: uma morte na BC, uma na HH e uma no APP geram UM cartão cada, com a fase certa e o print da caixa de reviver
- [ ] Validar ao vivo: entrar/sair da cave e trocar de mapa NÃO geram cartão

# TAREFAS — lote de 13/10/2026 (itens 1-9 liberados pelo usuário)

- [x] 1. Selo "Parada" na aba Contas (o `summary()` já publica `parada`) + build
- [x] 2. Queda durante o login (ClientClosed) vira cartão no Histórico de Quedas (S05-06) — fase "LOGIN", sem número de relogin (o contador segue a decisão de 30/09); 10 casos em 3 dias de log
- [x] 3. Aceitador de convite procura só numa região (A17 passo 2), medido antes e depois — 11 ms -> 0,25 ms; com convite anunciado segue a tela inteira
- [x] 4. Investigar a memória do lugar presa ('Secret Cemetery' na chegada da BC, "DIVERGEM") — atraso de ~2 s depois do teleporte, 36/78 entradas, 0 persistem; sem conserto (memoria-primeiro.md)
- [x] 8. Dividir o `login.py` (no teto de 1377 linhas) sem mudar comportamento — 1377 -> 1084 + `login_avisos.py` (347); suíte 1022 verde
- [x] 6. Esperas cegas que sobraram no login viram pergunta à tela — 5 (fechamento de 4 avisos); catraca 247 -> 242. Ficaram cegas, de propósito: 0,3 s antes do OK, plaquinha -> Enter Game e o 1,5 s depois dele (devolver cedo ali arrisca 2º clique no carregamento), Acquiring IP (backoff por desenho)
- [x] 9. "Erro de usuário/senha" ao reabrir rápido: INVESTIGAR primeiro, depois decidir a proteção — vem com a sessão anterior ainda no servidor (3 casos de 13/10); o contador já zera na lista; o bot passa a guardar o recorte da caixa para ler o código
- [x] 7. `clicar_link` sem os 0,75 s cegos depois do clique (P1, resto) — e sem os 0,15 s da redescoberta da BC; catraca 242 -> 240. Conferir no log da conta04: "Guardei as coordenadas da entrada" seguido da entrada/tentativas sem o 0,9 s
- [ ] 5. Hold da tecla 0,10 -> 0,05 s (A3): teste A/B numa conta real do APP — BLOQUEADO: a conta15 (a conta de teste) recebe "Connection interrupted" do servidor depois da lista desde 18:42 (o mesmo com o código antigo: é o servidor). As contas reais estão no bot principal. Script pronto: scratchpad `ab_hold.py` (tecla C, 20 apertos por hold, conferido por imagem)

## Jackstraw no reviver (Fada → Jackstraw → Ok comum) — 13/10/2026
- [x] Template `data/templates/estado/state_jackstraw_box.png` (fora do git, como todo `data/`) + âncora em `coords.py`
- [x] Reviver sozinho (APP e BC) escolhe o Jackstraw antes do Ok comum; HH clica só o Jackstraw
- [x] Convite da Fada não confunde a caixa do Jackstraw (mesma fileira de botões)
- [x] APP reclica durante a contagem "Revive will be permitted", sem clique às cegas
- [x] Simulação com os prints reais da conta01 + portão verde
- [ ] Validar ao vivo: morte com Jackstraw no APP, BC e HH — o log diz "Jackstraw na tela — aceito" e o personagem revive no ponto de nascimento
- [ ] Validar ao vivo: o APP volta ao ponto depois do Jackstraw (o ponto de nascimento pode ser em outro mapa; cada volta que falha conta para o freio das 3)
- [ ] Validar ao vivo: com Fada no time, a Fada continua revivendo primeiro
- [x] Espera de até 2 s pelo Jackstraw depois da contagem (pergunta, não cega) — `core/caixas_do_reviver.py`
- [ ] Validar ao vivo: o log mostra "Jackstraw na tela — aceito" (com o item) ou "Sem Jackstraw em 2s depois da contagem — Ok comum" (sem o item)

## 60 fps no cliente (vindo do RaaskiBot) — 14/10/2026
- [x] `core/fps_do_cliente.py`: a receita do Raaski em Python (ctypes), RVAs do client.exe ver.6402 + busca única de reserva; conferido contra o client.exe em disco com dublê
- [x] Caixa "Rodar o jogo a 60 fps" na aba Cliente e diagnóstico; todo Salvar ligado aplica nos clientes abertos, e o supervisor aplica a cada login/relogin
- [x] Portão verde, `npm run build`, `graphify update .`, `docs/decisoes/fps-do-cliente.md`
- [ ] Validar ao vivo: marcar e salvar; o log mostra `60 FPS (PID ...): 60 fps aplicado (N objeto(s)...)` em cada cliente, ou o motivo da recusa
- [ ] Validar ao vivo: o jogo fica visivelmente mais fluido (o método do laço só usa o +0x3C quando o +0x45 está ligado; senão o patch "pega" e nada muda)
- [ ] Validar ao vivo: farm de BC/HH/APP sem regressão a ~62 fps (os tempos de docs/TEMPOS.md foram medidos a ~33 fps)
- [ ] Entradas em `docs/INVARIANTES.md` e `docs/REGRAS.md`: adiadas, o INVARIANTES está truncado na árvore por outra sessão

## 60 fps em segundo plano + os 3 fixes do pet bug — 14-15/10/2026
- [x] Medir ao vivo (BlazesAPP1) o custo do 60 fps em segundo plano: 10 → ~50 fps, CPU 17 → 67 % de um núcleo, GPU +3 pontos, memória igual
- [x] `fps_do_cliente.aplicar_fundo` + caixa "60 fps também em segundo plano"; validado ao vivo (escreve, confere, "já estava")
- [x] Engenharia reversa do `RaaskiBot - PetBug.exe`: idêntico ao `BlazesBot - PetBug.exe` (Fix 1 + Fix 2 + F12)
- [x] Fix 3 analisado na memória viva: troca a cena (válida) por lixo no evento "cre leave scene"
- [x] Testes ao vivo de cada combinação (ver `docs/decisoes/pet-bug-engenharia-reversa.md`); uma queda não reproduzida
- [x] `patch_do_cliente` com o Fix 3 e uma caixa por fix (1 e 2 ligados, 3 desligado); validado ao vivo e no `conferir_petbug`
- [ ] Validar ao vivo depois de reiniciar o bot: o log mostra `PET BUG (nativo): N já estava(m)` com N = fixes ligados, e `60 FPS fundo: ...` com a caixa marcada
- [ ] Decidir com o usuário o Fix 2: ligado cega o `pet_active()` (o bot não rechama o pet sozinho)

## PCP — ecossistema novo (15/10/2026)

> Plano: `D:\Versoes do Bot\RaaskiBot\Descobertas\porte_blazesbot\pcp\PLANO_PCP.md`. Decisões e porquê: `docs/decisoes/pcp.md`.
### E1 — F0 docs + F1 contrato do esqueleto
- [x] `docs/PCP.md` corrigido: raio 4, `cronometro` é telemetria, arquivos inexistentes marcados, sem transformação do Ye Chun, fase 2 em 80 s, TAREFAS.md:84 — 1c3ca03
- [x] `docs/decisoes/pcp.md` criado com as decisões do usuário e o porquê, indexado no README das decisões — 1c3ca03
- [x] Rotina instanciável: `Navigator.goto` no lugar de `ir_para`, `time.time()` no lugar de `cronometro`, `self.combat` (`CombatePCP`), `_falhar` liga `_falhou` — b25af66
- [x] `mapa_pcp`: `tolerancia_do_waypoint`/`WAYPOINTS_PROBLEMATICOS`, fases, coleira raio 4, arena, entrada/saída, caixas, tetos por estágio (do RaaskiBot, a medir) — b25af66
- [x] `fechar_run` nas Estatísticas (`begin_run` ao entrar; `fechar_run` em SAIR/RECUPERAR) — b25af66
- [x] Fumaça: `RotinaDeCave.run` roda 8 voltas com ctx simulado sem exceção; ruff limpo; portão verde; catraca 240 -> 238
- [ ] Entradas em `docs/INVARIANTES.md` e `docs/REGRAS.md`: texto pronto em `docs/decisoes/pcp.md` (seção "A mover para INVARIANTES"); adiadas, o INVARIANTES está truncado na árvore por outra sessão
- [ ] Validar ao vivo: nada do mapa foi medido no 6400 (posições dos spots/arena, caixa "dentro", tetos, raio 4 em batalha, nomes da memória, NPC); roteiro de medição (F5) com uma conta só
### E2 — F2 registro + F3 despacho
- [x] `CAVE_PCP`, `PCPConfig` (só o específico), `Account.pcp_farm`; exclusividade nas quatro funções (`definir_funcao_da_conta`/`normalizar`/`funcao_ativa`/`cave_ligada`); ida e volta do `config.json` conferida por contrato (`tests/test_pcp_registro.py`) — 2a0f5e1
- [x] Segundos das fases vêm da conta (`PCPConfig.fase1/2_segundos`); `mapa_pcp.TEMPO_LIMPEZA_*` lê o padrão de lá — 2a0f5e1
- [x] Supervisor despacha `pcp_farm` para a `PCPRoutine` (depois da HH, antes da BC), portão de memória por pergunta; PCP no veto da cave; `funcao` do gerente por `cave_ligada` — a4989d1
- [x] Ponte web: `web_pcp.ler/gravar` com limites, "pcp" nos avisos de troca de função, conta de PCP fora das candidatas do time do APP — 6881fa4
- [x] Portão verde nos 3 commits; suíte inteira: 1040 verdes, 2 vermelhos que NÃO são desta etapa (`test_a_documentacao_nao_contradiz_o_codigo`, `test_todo_teste_citado_nos_documentos_existe`: pisos de citação que caem com o `docs/INVARIANTES.md` truncado por outra sessão)
- [x] F4 (feita na E3, 950b49a): aba Vue "PCP" (`AbaPCP`, `PainelEditarConta`, `formulario.js`, `TabContas`, seletor de função com "pcp"), `locales/traducoes.json`, `npm run build`; `web_app.py` está a 1 linha da catraca (1762/1763): extrair antes de somar
- [x] Validar ao vivo: conta com `pcp_farm` marcado no `config.json` sobe a `PCPRoutine` (log `fase=pcp`, status "PCP LIGADO"), `SITUAR` lê a posição, e trocar a função para BC/HH com o bot rodando devolve o controle no próximo ponto seguro — provado 30/11/2026 (conta01): "PCP LIGADO", SITUAR leu (241, -477), e a troca para BC devolveu o controle no ponto seguro ("PCP: farm desligado; devolvendo o controle")
- [ ] Decidir (usuário): trocar a função de PCP para BC com a conta DENTRO do PCP deixa a BC no mapa errado -- (352, -62) cai na "Skull Tomb" da BC e o nome da memória fica preso em 'Bewitcher Cave' (30/11/2026, conta01: precisou de `RequestLeaveEctype` à mão e morreu em Cloud Island). Caminhos: o PCP sai da cave ao ser desligado, ou o SITUAR da BC confere `caminho_do_jogo.zona_atual` antes de confiar na coordenada
- [ ] Validar ao vivo: a Teleport Stone pelo jogo FORA da cave salta para a cidade gravada (log "PCP: usando a Teleport Stone." e a viagem "retomada pela posição, na perna 3"); conta com a pedra em Peace Island e "Teleport Stone" marcada na aba PCP
- [ ] Decidir (usuário): conta solo com o selo PCP e `PCP_SOLO_COM_O_RESET = False` disputa a porta sozinha e morre em série; avisar/travar "PCP exige líder + 4"?
- [ ] Validar ao vivo: marcar `pcp_farm` junto com `bc_farm` à mão e reabrir o bot — fica uma só ligada (aviso "Config normalizada" no log)
### E3 — F4 interface
- [x] `AbaPCP.vue` (fases, Golden, Courage, Teleport Stone, dado/abandono, correio, poção de mana), aba "PCP" no `PainelEditarConta`, `formulario.js` (ida e volta conferida com node) — 950b49a
- [x] Selo "PCP" na lista de contas (`TabContas`), nome da função no `PainelDaConta` e no aviso de `useBot`, cores do selo nos dois temas — 950b49a
- [x] 30 chaves novas em `locales/traducoes.json` (pt-br, en, es), só adições; `npm run build`; testes de tradução, ponte, dist e ecossistemas verdes; portão verde
- [ ] Validar ao vivo: abrir o editor de uma conta, aba PCP, mudar um campo de cada bloco, salvar, reabrir e conferir que voltou igual no `config.json` (bloco `pcp`); a aba mostra "em uso" quando a função PCP está ligada
- [ ] Validar ao vivo: ligar o selo PCP na lista de contas desliga BC/HH/APP da conta e a coluna Função não desalinha com 4 selos nos dois temas e nos três idiomas
- [ ] Lembrete: `web_app.py` segue a 1 linha da catraca de tamanho; o resumo ao vivo (`farm_pcp`) e a aba no tutorial ficaram de fora por isso
### E4 — F6 viagem e entrada/saída
- [x] `bot/pcp/entrada.py` (`EntradaDoPCP`): 4 pernas de viagem até Cloud Island, ida ao NPC, entrada e saída pelo Soul of Flood Dragon, tudo provado pela coordenada; esperas perguntam com teto de aviso — 1e9e17a
- [x] `_do_viajar`/`_do_entrar`/`_do_sair` da `PCPRoutine` usam a entrada; `fechar_run` só depois de sair; interruptor `VIAGEM_PELAS_PERNAS`; sem o PNG do link o passo recusa e loga o nome — 1e9e17a
- [x] Fumaça com ctx simulado (viagem, entrada, falha mecânica, saída); ruff limpo; portão verde (514); ecossistemas, catraca e gates verdes
- [ ] Recortar os 6 templates em `data/templates/entrada/` (`link_enter_pcp`, `link_leave_pcp`, `link_viagem_mdv`, `link_viagem_peace_island`, `link_viagem_south_rock`, `link_viagem_cloud_island`); como capturar: `docs/decisoes/pcp.md`, seção "Entrada, saída e viagem"
- [x] Validar ao vivo: a partir de Cloud Island, a conta anda ao ponto (-715, 691), entra e sai 3 vezes seguidas; log "DENTRO do PCP em ..." e "Fora do PCP"; conferir que o clique direito acerta o Soul of Flood Dragon e o ponto de conversa de dentro — provado 30/11/2026 (conta01 + Igni002 de reset): 3 entradas por `RequestIntoEctype` (64 s, 539 s e 386 s de disputa da porta) e 2 saídas por `RequestLeaveEctype` em 0,5 s; o clique no NPC virou reserva
- [ ] Validar ao vivo: a viagem Stone City -> Cloud Island pelas 4 pernas (nomes dos NPCs no painel, salto de posição); se falhar, `VIAGEM_PELAS_PERNAS = False` e posicionar à mão
### E5 — F7 time de 5, Fada separada e prontidão
- [x] Papéis sem recadastrar (`bot/pcp/equipe.py`): líder = `pcp_farm` com `time_logins`, membro = listado com `pcp_farm`, Fada = listado com `app.fada` e sem `pcp_farm`; solo continua solo — e06e7e1
- [x] Prontidão pelo mural (época do líder, `pcp_pronto`, `pcp_liberados`): "At Cave Entrance", convite com a peça do APP (`definir_pick_mode=False`), "Team Invite", "All in cave" (segue sem os ausentes no teto) — e06e7e1, 7c93542
- [x] Abortos "team" e "leader gone" para membro e Fada (`RotinaDeCave.ABORTOS_DE_ESTADO`, RECUPERAR sem traceback); aborto do líder zera a época — e06e7e1, 7c93542
- [x] `FadaDoPCP` (`pcp/fada.py`): viaja, entra na prontidão, espera o líder dentro, entra, segue e cura; despacho no supervisor; `_membros_do_time` devolve a equipe para a fila de cura — e06e7e1
- [x] Promoção `FadaQueSegue`/`selecionador_do_lider` de `hh/fada.py`/supervisor para `bot/fada_que_segue.py` (HH herda; mesmo comportamento) — f764ec2
- [x] Tela: conta de PCP é candidata ao time de um líder de PCP (aba APP do líder) — e06e7e1
- [x] `tests/test_pcp_equipe.py` (papéis e protocolo de aborto sobre o mural); fumaça ad hoc com 3 threads (líder, membro, Fada) reuniu em 1 s; suíte inteira verde (1058; as 2 falhas são do `INVARIANTES.md` truncado pela outra sessão)
- [x] Revisão da E5 (22/10/2026): aborto da equipe visto no `_guard` do topo da volta não derruba mais o laço (0912088); o líder bate o estado no mural enquanto o convite bloqueia, sem 'leader gone' falso (23250a3); conta que farma BC/HH não é Fada do PCP (9727b4e); PCP não liga o Pick Mode Free (único caminho é `montar_o_time(definir_pick_mode=False)`); suíte inteira verde
- [ ] Validar ao vivo: convidar 4 contas (convites que passam de 30 s no total) sem nenhum membro logar 'aborto da equipe (leader gone)'; e conferir pelo painel que o 'Pick Mode' do time NÃO foi mudado para Free
- [x] Texto "Time de PCP" e "Dependência cruzada PCP <-> APP/HH" movidos de `docs/decisoes/pcp.md` para a seção "PCP" de `docs/INVARIANTES.md` (22/10/2026: o arquivo voltou inteiro, 2008 linhas = HEAD)
- [ ] Validar ao vivo: 5 contas (líder tanker + 3 membros `pcp_farm` + Fada com `app.fada`), time listado na aba APP do líder; log "[At Cave Entrance] esperando N da equipe", "equipe sincronizada em [Team Invite]", 5 contas no time pelo painel, "All in cave"
- [ ] Validar ao vivo: o convite do líder chega à Fada e aos membros durante a espera (aceitador do seguidor e do supervisor); `time_do_app` loga "Time do APP: ..." mesmo no PCP
- [ ] Validar ao vivo: derrubar o líder no meio da run (membros e Fada logam "aborto da equipe (leader gone)") e abortar o líder em RECUPERAR (membros logam "team")
- [ ] Validar ao vivo: a Fada espera o líder entrar, entra depois dele, segue (tecla `follow` configurada) e cura; ela NÃO volta ao ponto inicial dentro da cave
- [ ] Validar ao vivo: entradas simultâneas dos membros depois do "Team Invite" não são rejeitadas pelo servidor (se forem, o líder entra primeiro)
- [ ] Conferir a Fada da HH: `_voltar_ao_ponto` ativo dentro da cave pode brigar com o follow (no PCP foi desligado)

### E6 — F8 limpezas 1 e 2 e ClearSpecterServants
- [x] Coleira PRÓPRIA do PCP (`bot/pcp/coleira.py`, raio 4): anda de volta em batalha só pelo clique no minimapa, posição ilegível não anda, três recolhimentos sem chegar a calam por 60 s, interruptor `mapa_pcp.COLEIRA_ANDA_EM_BATALHA`; nada em `core/coleira_do_ponto.py`, `ANDAR_SO_FORA_DE_BATALHA` ou no APP — ae4d605
- [x] `CombatePCP` vira `bot/pcp/combate.py`; `limpar_o_spot` luta `fase1/2_segundos` (PCPConfig) nos spots de `mapa_pcp`, SÓ sai por tempo, alvo/morte/alvo parado pela memória (`MorteDoAlvo`, `AlvoParado`), AoE, poção de mana do bloco do PCP, wrap-up de 5 s sem parar de bater — c931b33
- [x] `limpar_servos` (ClearSpecterServants): memória lista os Specter Servants, F1+TAB acha em 3 s, 60 s por servo, máx. 5 mortes, teto 'clearing' 180 s; log lista os nomes vistos quando não acha — c931b33
- [x] Ordem do Raaski restaurada: fase 1, fase 2, servos (centro da fase 2), Coral Goblin, servos (arena), Ye Chun — c931b33
- [x] Fim de fase com a barreira do rótulo (`Sincronia.barreira`, só membros; a Fada só segue) e `_guard` a cada segundo da luta para o mural não envelhecer — 20ec7bc, c931b33
- [x] `tests/test_pcp_fases.py` (coleira e laço por tempo, 8 testes de contrato); suíte inteira verde; portão verde nos 3 commits; ruff limpo
- [ ] Fora desta etapa: loot depois de cada fase (RollLootPcp só com o líder sem golden). Coral Goblin, Ye Chun e o reviver na cave entraram na E7
- [ ] Validar ao vivo: a conta anda ao centro (325, -49), desmonta, e o log mostra "Limpeza 1 -- 90s", TABs, mortes ("ALVO MORREU"), e sai em 90 s com o bando ainda de pé; o mesmo na fase 2 (277, -28) por 80 s
- [ ] Validar ao vivo: a coleira — "coleira -- a N do centro" com a luta no ar, o personagem volta a menos de 4 do centro; se o 4 for apertado demais (andar sem parar) medir 5/6 em `mapa_pcp.RAIO_COLEIRA_SPOT`; se arrastar o bando, `COLEIRA_ANDA_EM_BATALHA = False`
- [x] Validar ao vivo: a memória nomeia "Specter Servant"? Se o log disser "nenhum Specter Servant vivo na memória; vi: [...]" com servos na tela, o nome lê diferente — ajustar `mapa_pcp.SPECTER_SERVANT` — provado 30/11/2026: a lista de entidades e o DIAG da morte nomeiam "Specter Servant", "Specter Shark" e "Specter Fish"
- [ ] Validar ao vivo: o membro NÃO loga "leader gone" durante os 90 s de fase (o `_guard` bate o mural) e a barreira "First step"/"Second step" libera sem esperar a Fada
- [ ] Validar ao vivo: a poção de mana (tecla e % da aba PCP) sai em batalha quando a mana cai, e não sai com a tecla vazia

### E7 — F9 bosses, vigia e morte/reviver
- [x] Coral Goblin (sub-boss) e Ye Chun agem no jogo (`CombatePCP.matar_o_boss`): acha pelo TAB, luta pelo laço das fases (coleira na arena, AoE, poção, pulso do mural), morte pela memória; 3 buscas sem achar E memória sem listá-lo vivo = presumido derrotado; 15 min = segue adiante; barreira de chegada à arena (só membros) — 24aae9e
- [x] Break Soul só no Ye Chun, 1x por minuto, pela tecla de cave que já existe, sem a bandeira de fase 2 do motor — 24aae9e
- [x] Vigia de 1 s cooperativa (`bot/pcp/vigia.py`): `stage [x] over Ns` (fase, coral 600, yechun 1200), `dead for Ns` (90 dentro / 20 fora), `stuck for 120s` (posição parada, fora de batalha, dentro, fora de entrada/saída e de barreira); leitura ausente nunca conta; disconnect segue com o watchdog — 6d47a74
- [x] Morte/reviver pelo `CicloDaMorte` do APP montado para a cave (`bot/pcp/reviver.py`): Fada da equipe, convite, Jackstraw, Ok; a luta continua com o tempo que sobrou (máx. 3 por etapa, interruptor `REVIVAR_E_CONTINUAR_NA_CAVE`); reviver fora da cave perde a run; reviver que não pega desliga a função — 5eca287, 1806fef
- [x] Buffs ao entrar (`PREPARAR_DENTRO`) e após reviver; montar ao reviver pelo Navigator na volta ao spot (sem campo novo em `PCPConfig`) — 5eca287
- [x] RECUPERAR no estilo `RecoverPcp`: derruba a equipe, revive o morto, fecha a run com o motivo e ressitua (SITUAR dentro da cave manda SAIR) — 5eca287
- [x] Estatísticas: `fechar_run(ok, motivo)` grava `falhas_por_motivo` no dia (categoria estável); BC e HH gravam o mesmo de antes — 25731f6
- [x] Morto na busca do boss/servo devolve a morte, nunca "boss derrotado" — 16f31bc
- [x] Promoções: convite da Fada para `core/caixas_do_reviver` (e75f533); `_desligar_a_funcao` para a base da cave (1806fef); `bot/pcp` nos namespaces dos gates (5dac043)
- [x] Testes de contrato: `test_pcp_fases` (13), `test_pcp_vigia` (10), `test_pcp_morte` (5), `test_stats_diarias_motivo` (2); portão verde em todos os commits; ruff limpo
- [x] Mostrar `falhas_por_motivo` na aba Estatísticas: cartão "Falhas por motivo hoje" (E10)
- [ ] Fora desta etapa: loot por dado/abandono (3ª lista na janela de itens do Deletar, por conta) e correio como última etapa (o pacote de Courage e a manutenção de entrada entraram na E8)
- [ ] Validar ao vivo: o Coral Goblin e o Ye Chun são achados pelo TAB (log "buscar Coral Goblin"); se o nome não casar, o log lista "nenhum Coral Goblin vivo na memória; vi: [...]" — ajustar `mapa_pcp.CORAL_GOBLIN`/`YE_CHUN`
- [ ] Validar ao vivo: a coleira de raio 4 na arena não oscila com o boss se mexendo; se oscilar, medir o raio da arena à parte
- [ ] Validar ao vivo: a Break Soul sai no Ye Chun ("PCP: Break Soul no Ye Chun") e só nele, a cada 60 s
- [ ] Validar ao vivo: morrer numa fase com a Fada online — o morto espera, a Fada revive, o personagem cura, aplica os buffs, volta ao spot e luta o tempo que sobrou; o membro NÃO loga "leader gone" durante a espera do líder morto
- [x] Validar ao vivo: morrer SEM Fada — o Jackstraw/Ok revive; conferir em QUE LUGAR o personagem nasce (dentro da cave ou fora?); o log diz qual caixa foi aceita. Se o Jackstraw tirar da cave, `dentro_do_pcp` falha e a run se perde — provado 30/11/2026 (conta01): Ok comum, de pé em 3,6 s DENTRO da cave (352, -61), cura e volta à fase
- [ ] Validar ao vivo: derrubar uma run por teto (esperar `stage [coral] over 600s`) e por travamento (parar o personagem fora de batalha por 120 s): a conta loga o aborto, a equipe cai com "team", RECUPERAR fecha a run e o `data/stats_diarias.json` ganha `falhas_por_motivo`
- [ ] Validar ao vivo: o membro parado na barreira de 180 s NÃO é abortado por "stuck for 120s"

### E8b — respostas do usuário (26/10/2026)
- [x] Respostas registradas em `docs/decisoes/pcp.md` ("Respostas do usuário"): ficam reviver na cave, coleira só anda, Jackstraw na ordem global, Coral 600 s, sem freio por mortes, desmontar antes do pacote, sem venda
- [x] HP de batalha PRÓPRIO do PCP: `PCPConfig.hp_batalha_pct` (30), campo na aba PCP com i18n nos 3 idiomas, `Account.limiar_de_hp_em_batalha` lido pelo motor e pela travessia; build feito; contrato em `tests/test_limiar_de_hp_pcp.py` — 4a540f8
- [x] Pacote de Courage SEMPRE que houver na bolsa (caixa marcada): entrada, depois de cada dado que rolou item e no fim da run (`PCPRoutine._abrir_pacotes`); contrato em `tests/test_pcp_manutencao.py`
- [ ] Validar ao vivo: a conta de PCP bebe a poção de batalha a 30% (log "Vida N% em batalha -- poção de batalha") e uma conta de BC/HH continua em 15
- [ ] Validar ao vivo: depois de ganhar um pacote no dado (Coral, servos, Ye Chun) o log mostra "Abrindo o inventário para usar o(s) package_courage" logo após "PCP: dado (...)", e o cartão "Pacotes de Courage hoje" sobe; dado sem item rolado NÃO abre a bolsa
- [ ] Validar ao vivo: abrir a bolsa dentro da cave (depois do dado, a pé) não derruba o mural nem dispara "stuck for 120s"

### E8 — F10 manutenção de entrada e pacote de Courage
- [x] Manutenção de entrada do PCP (`_manutencao_de_entrada`): cura, buffs, pet (`summon_on_login`), comida (`PetFeeder`) e pacote, sob o mural que bate e com a vigia zerada depois; sem tecla nem campo novo — d34ab74
- [x] Pacote de Courage OPCIONAL: caixa `usar_pacote_de_coragem` marcada usa o pacote da bolsa com clique direito, a pé; desmarcada não toca na bolsa (contrato em `tests/test_pcp_manutencao.py`) — d34ab74
- [x] Promoção do gesto do BC para `bot/pacote_de_coragem.py` (BC segue sem condição; mesmas travas, números e logs; catraca da espera cega BC 7 -> 5 + 2) — 3e51b45
- [x] Contador COMUM de pacotes abertos (`stats_diarias.registrar_pacotes`, só os que sumiram da bolsa) e cartão "Pacotes de Courage hoje" na aba Estatísticas — 9ec575b, 3e51b45
- [x] Poções de batalha conferidas contra o print do Raaski: HP é a global `battle_hp_pct` (sem campo novo), MP é o bloco do PCP (30 por padrão); suíte do portão verde nos 3 commits, ruff limpo
- [x] "Itens ganhos no dado" por tipo nas Estatísticas (E9): ver a seção E9 abaixo
- [x] Resposta do usuário (26/10/2026): SEM venda no PCP, o dado e o correio resolvem a bolsa
- [ ] Validar ao vivo: com a caixa MARCADA e pacotes na bolsa, o log mostra "Abrindo o inventário para usar o(s) package_courage", "Usando N package_courage" e "package_courage: N clique(s) ... M aberto(s)"; o cartão "Pacotes de Courage hoje" sobe M
- [ ] Validar ao vivo: com a caixa DESMARCADA e pacote na bolsa, o log do PCP NÃO tem "package_courage" e o pacote continua lá
- [ ] Validar ao vivo: o item de bolsa é usado com o personagem a pé na entrada (o jogo ignora com montaria?); o clique direito não move o personagem (a trava de posição para o passo se mover)
- [ ] Validar ao vivo: na entrada o PCP cura até `potions.hp_pct`, aplica os buffs, invoca o pet se sumiu e dá a comida quando venceu, e o membro NÃO loga "leader gone" durante a cura longa; a vigia não loga "stuck" logo depois
- [ ] Validar ao vivo: a poção de MP do bloco do PCP sai em luta (o HP agora é o `hp_batalha_pct` do PCP, ver E8b)
- [ ] Validar ao vivo: o BC continua abrindo os pacotes pós-boss como antes (agora pelo módulo novo) e o cartão conta os dois ecossistemas

### E9 — loot por imagem, dado e abandono (22-26/10/2026)
- [x] Pasta própria `data/templates/loot_pcp/` (25 PNG do Raaski, sem perda) e 3ª lista "pcp" na janela de itens do Deletar, escolha POR CONTA (marcado = Dado, o resto = Abandonar); `lista_dado` antiga migrada sem perder dado; botão "Escolher os itens do dado" na `AbaPCP` — 9d9a9d6 (contrato em `tests/test_loot_pcp_lista.py`)
- [x] Dado age pela IMAGEM (`bot/pcp/loot.py`): rola o marcado, abandona o não marcado e o desconhecido (recorte guardado em `loot_pcp/desconhecidos/` + nome no log); conta sem item marcado (Fada, conta nova), foto sem janela e janelas todas desconhecidas NÃO clicam — c22ce7e (contrato em `tests/test_pcp_loot.py`)
- [x] Líder liga Golden (inerte até medir o ponto) — 4001cf2
- [x] Contador "Itens ganhos no dado hoje" por tipo (só o que ROLOU e a janela fechou), cartão na aba Estatísticas, `stats_diarias.registrar_dado`/`cartoes_do_dia` (contrato em `tests/test_stats_diarias_motivo.py`)
- [ ] Validar ao vivo: recortar `data/templates/janela/` do título da janela de dado (27x11) e medir `mapa_pcp.REGIAO_DO_ICONE`, `BOTAO_ROLAR`, `BOTAO_ABANDONAR`, `LIMIAR_DO_ICONE_NO_DADO`; sem o título o bot não clica (log avisa)
- [ ] Validar ao vivo: item marcado rola, não marcado abandona, item fora da pasta abandona e o log traz o caminho do recorte; a Fada (nada marcado) NÃO abandona nada
- [ ] Validar ao vivo: o cartão "Itens ganhos no dado hoje" sobe depois de rolar
- [ ] Validar ao vivo: medir `DESLOCAMENTO_DO_MODO_DOURADO` (Pick Mode Golden); enquanto `None` o líder não clica e as fases rolam o dado
- [ ] Pendente: correio como última etapa

# TAREFAS — investigar o `docs/INVARIANTES.md` truncado (achado em 16/10/2026) — DEPOIS do ajuste do time do APP

**O que se achou:** a cópia de trabalho do `docs/INVARIANTES.md` tinha **41
linhas** contra **1904** no HEAD (1863 apagadas, NÃO commitadas). Restaurado do
HEAD em 16/10/2026 a pedido do usuário; nada foi commitado com o arquivo cortado.

**Referências para o estudo:**
- **Nenhum commit apagou:** o corte nunca entrou no git. Último commit que tocou
  o arquivo: `5486146` (14/10/2026 00:00:20, "feat(sessao): pet bug em toda
  conta…"); antes dele `0e5fa8a` e `c0bd085` (13/10, morte/Jackstraw).
- **Quando:** mtime do arquivo cortado = **14/10/2026 10:57:03** (−03:00); a
  pasta `docs/` mudou no mesmo instante (o arquivo foi REGRAVADO, não editado
  por trecho). Nenhum outro arquivo de `docs/` tem esse horário.
- **O que sobrou:** exatamente as linhas **400–440 do HEAD**, sem uma letra
  diferente — o miolo da seção "O laço do APP" (cabeçalho na 337), subseção
  "O LAÇO QUE RODA é o SIMPLES" (386), do "comida, trava de posição e limpeza
  da bolsa vêm PRIMEIRO…" até "### O que ficou PARADO (interruptor, não
  apagado)". Cara de ferramenta que gravou só um trecho lido (Write com o
  conteúdo de um Read com offset/limit) por cima do arquivo inteiro.
- **Prova guardada:** `logs/investigacao/INVARIANTES-truncado-2026-10-14_10-57.md`
  (cópia exata do arquivo cortado; `logs/` não é versionado).

**Passos:**
- [x] (17/10/2026) Transcrições varridas: NENHUMA chamada Write/Edit/Bash das sessões gravou o INVARIANTES. Ele estava inteiro às 13:57:00 UTC (leitura viu a linha 1884) e foi cortado <1 s depois, por fora das ferramentas — provável buffer parcial salvo pelo editor (sessão 9e3a1303, extensão VS Code). Passou porque às 14:28 o teste falhou (`assert 1 >= 2`) e o `git diff --stat` mostrou 1863 deletions, e a sessão seguiu. Procurar nas transcrições de sessão de 14/10/2026 por volta das 10:57
  (`~/.claude/projects/*BlazesBot22*/*.jsonl`) a escrita em `docs/INVARIANTES.md`
  e o comando/ferramenta que a fez.
- [x] (17/10/2026) Nenhum outro arquivo do repo cortado nem com mtime na janela. Conferir se o mesmo padrão (Write de trecho por cima do arquivo inteiro)
  cortou outro arquivo grande não commitado: comparar `wc -l` da árvore × HEAD
  dos `.md` e `.py` com mais de 500 linhas.
- [x] (17/10/2026) Trava: `tests/test_documentos_de_governanca_inteiros.py` no portão (piso de linhas + seções-âncora do INVARIANTES e do REGRAS). Decidir a trava: ex. teste do portão que reprova `docs/INVARIANTES.md`
  encolhendo mais de N% contra o HEAD, ou regra de sessão "Write em arquivo
  > X linhas só depois de Read inteiro".
- [ ] Registrar o achado e a trava em `docs/decisoes/sistema.md`.

# TAREFAS — morte no APP: o que ficou para medir ao vivo (16/10/2026)

**Feito nesta rodada** (commits `7cbcec4`, `f4548fe` e o do desmonte): a morte
conta ao reviver e o limite é "Parar após N mortes" (1–5, padrão 3, zera após
2 h sem morrer); a caixa da Saddle skill entra entre o Jackstraw e o Ok comum no
APP; a volta depois da morte desmonta no fim.

**Conferir no log da conta01 na próxima morte:**
- [ ] "Morte 1 de 3 seguidas" sai UMA vez por morte, depois do "De pé."
- [ ] Com a caixa da Saddle na tela: "Sem Jackstraw em 2s — Saddle skill…" e o
  personagem de pé no lugar (o modelo saiu de um print só — é a validação).
- [ ] Depois da volta montada: o personagem desce antes da macro (sem "riding
  status" no print da morte seguinte).
- [ ] Às 00:30 de 16/10 o "Ok" comum não casou em 20 s com a conta montada: ver se
  repete desmontado.

**A volta longa (~250 unidades) ainda trava:**
- [x] ~~Medir e cadastrar as regiões do spot da conta01 no mapa-múndi~~ SUPERADO em 17/10/2026 pelo mapa grande com mira pela memória (sem tabela) —
  (`core/zones.ZONAS` / `LOCAL_PARA_ZONA`): "Forgotten Land", "Man-eater Tribe",
  "Asura Palace Periphery". Hoje o `Navigator.goto` cai no minimapa com um
  destino só e trava a ~250 (parede/relevo, 16/10 00:23:56: antes=279
  depois=251); quem fecha é a coleira (251 → 8 em ~2,5 min). Precisa de sessão
  ao vivo para medir as coordenadas do mapa-múndi dessas regiões.

# TAREFAS — volta ao spot pelo mapa grande (16-17/10/2026)

**Feito (passo 1):** `core/mapa_grande.py` + `bot/retorno_ao_spot.py`, ligados em
`morte.voltar_ao_ponto`. Validado ao vivo pelo código de produção na conta01:
532 u com travessia de mapa em 108,5 s; morte + Jackstraw + volta em 19 s.

**Próximos passos (decididos com o usuário, um commit por passo):**
- [x] Passo 2 (c8a0dc8, validado no bot em 17/10 20:24: 366 u em 81 s): APP iniciado LONGE do spot com coordenada fixa -> volta antes da
  macro (varredura já no início); acima de 1000 u (número de TESTE, decidir pelo
  uso) a conta não inicia e diz o motivo ("apague a coordenada fixa ou
  aproxime-se").
- [x] Passo 3 (código; falta ver o arquivo encher na rodada real): telemetria `data/map_telemetry.json` (calibração para a mira
  começar perto, passagens entre mapas aprendidas, trilhas, códigos de falha).
- [ ] Passo 4 — CÓDIGO PRONTO e DESLIGADO (`retorno_ao_spot.MAPA_GRANDE_NO_NAVIGATOR = False`); falta ligar e validar ao vivo numa travessia de BC/HH: `Navigator.goto` usa a mira genérica no lugar de `ZONAS` (BC/HH/PCP),
  `ZONAS` como reserva — só depois de rodar no APP.
- [x] DIMINUIR a varredura de 25 s: busca pela assinatura da SSO no heap
  privado, ~1 s, mesmas candidatas em 8/8 clientes (só leitura, 21/10/2026);
  regex de reserva em `mapa_grande.VARREDURA_POR_ASSINATURA = False`.
- [x] Conferir ao vivo a 1ª volta com a varredura nova: 1,1-1,2 s na conta01
  (21/10/2026), 147 u em 26,7 s e 419 u com travessia em 64,4 s.
- [ ] Conferir ao vivo o desempate do "2 mudaram" (personagem andando ao ligar
  o APP longe do spot): o log tem que mostrar "1 mudaram" e a volta seguir.
- [ ] Conferir ao vivo: desligar o APP no meio da ida ao spot -> "ida cancelada"
  no log em menos de 1 s, mapa fechado.
- [ ] Conferir ao vivo a leitura dupla da placa (Forgotten Land -> Wuhua): sem
  mexer o mouse, as placas saem (1137, 503) e (763, 739) com o pixel no log;
  mexendo o mouse físico sobre o mapa, a placa divergente é pulada. Medir se o
  mouse físico PARADO sobre o mapa também engana as duas leituras.
- [x] Escolha da placa pelo CUSTO (eu -> placa -> spot) em vez da distância ao
  spot (Torn Land empatava 618 x 619 e ia para Violent Wind Valley) — c321934.
- [ ] Conferir ao vivo em Torn Land: a volta escolhe "To Forgotten Land" (782,
  716), cruza, vai pela (1137, 503) a Wuhua e chega; depois, `passagens` do
  `data/map_telemetry.json` tem as DUAS para (1161, 226), e a 2ª volta loga
  "placa ... já levou a este spot".
- [ ] Aprender com a volta que FALHA (placa que não levou ao spot) e explorar
  mapa sem placa aprendida quando o custo errar.
- [ ] Conferir o observador ao vivo: bot ligado, conta online SEM APP, andar
  entre cidades; `lugares` (`data/map_telemetry.json`) e as linhas "ligacao"
  de `data/mundo.jsonl` crescem
  (a ligação aparece no instante da troca; a caixa, a cada 60 s).
- [ ] Usar `lugares`/`ligacoes` para planejar a volta entre mapas (grafo de
  lugares; mirar a saída aprendida em vez de depender só da placa na tela).
- [ ] ABOLIR de vez: nenhuma cadeia estática comum a 8 clientes (21/10/2026);
  só reabrir se aparecer outro atalho (cadeia de nível 3+, ou a string achada a
  partir de um objeto da UI do mapa).
- [ ] Testar ao vivo o TIME no arranque (169cd1a): líder e membros longe — todos chegam? a âncora chega antes dos 4 s? várias varreduras de 25 s ao mesmo tempo atrapalham?
- [ ] Testar ao vivo: relogin no mesmo cliente (o endereço vale?), lag, mapa que
  não abre, morte NO caminho, dois mapas de distância.

## Reset de time no PC do amigo — caixa do nick (18/10/2026)

- [x] Diagnóstico: caixa não vista grava score e quadros antes/depois do Block (4a7f47b, 2384319)
- [x] 2º modelo da caixa, fonte sem suavização: 1,000 com caixa / 0,348 sem, no quadro dele (2e88045)
- [x] Caixa aberta: lista reaberta pelo Cancel, nunca pela tecla F (9835236)
- [ ] Gerar o pacote (`21-GERAR-EXE.bat`, leva `data/templates`) e mandar ao amigo
- [ ] Conferido ao vivo no PC dele: no log "Guardei como 'klmjm'", "Clicando em 'Team up'", "Time formado"
- [x] Conta de reset aceita convite de nick comprido (palavras invite+team, Ok da caixa) (3a11952)
- [ ] Conferido ao vivo no seu PC: Igni001 loga "Convite reconhecido pelas palavras" e o conta01 "Time formado"

## APP — mob que não perde vida (fantasma/resetado/fora de alcance) — 19/10/2026

- [x] A régua de 6 linhas roda no laço de produção `_uma_volta_simples` (antes só no laço complexo, desligado por `LACO_SIMPLES`) e dá TAB em batalha (3ac83b7)
- [x] Vida comparada com a última leitura, não com a menor: regeneração não gera falso "parado" (2952858)
- [x] Conferido offline com o `_uma_volta_simples` real: fantasma em batalha, macro de 3 linhas, mob apanhando, regenerou e apanhou, TAB sem outro mob, interruptor desligado
- [ ] Conferido ao vivo no log: "linhas contra '...' e a vida não baixou" e logo depois o alvo novo; no "Modo APP encerrado", `alvo(s) inalcançável(is)` acima de 0 (deu 0 em todas as sessões até agora); não aparecem mais 5+ "VOLTA completa" seguidas contra o mesmo 100/100
- [ ] Eixo 3 ("fora de alcance + em batalha ⇒ TAB na hora"): sem número medido, não implementado. O bot não lê a mensagem "Target is out of attack range" e o alcance de ataque nunca foi medido. Hoje a régua de 6 linhas cobre o caso, porque fora de alcance o hp não baixa. Se quiser mais rápido: logar a distância jogador↔alvo no 1º dano de cada alvo e em cada disparo da régua, e tirar o alcance do p99. Bloqueio: a posição só chega ao executor com `travar_posicao` ligado (`supervisor.py:2960`)
- [ ] Alvo ilegível (o `alvo_atual` devolve `None`: longe, fora do array): a régua não decide. Só o reflexo cobre, e só quando o personagem está perdendo vida
- [ ] Log enganoso: "VOLTA cortada: pausa/parada" quando quem cortou foi a flag de combate piscando (`_uma_volta_simples`, `voltas += 1` junto)
- [ ] Código morto preexistente: `_recusas_por_distancia` (executor.py ~L1069) nunca é lido; o comentário cita `_alvo_longe_demais`, que não existe mais

## Outros ecossistemas — anotado, fora do foco atual (19/10/2026)

- [ ] BC: guardas e boss não têm régua de alvo parado, só o teto (40 s nos guardas, `max_fight_seconds` no boss). Decisão registrada: "o BC fica de fora até voltar a rodar e ser medido" (`docs/decisoes/hh.md:2614`). No log atual, 101 fases de guardas e 102 bosses sem travar por mob resetado
- [ ] HH: o `AlvoParado` (5 s, F1+TAB) já cobre o mob comum. Os bosses da HH ficam de fora de propósito (o Callet passa 10,3 s sem perder vida)
- [ ] Duplicata: a pergunta "a vida do mesmo alvo baixou?" existe em `core/alvo_que_reseta.py` e em `bot/alvo_parado.py` (que ainda usa a menor vida vista). Candidata a promoção para o `core/`

## Login do PC do amigo em loop de Cancel (19/10/2026)
- [x] Causa: fonte do Windows sem suavização desde 17/10 ~19h; nome do servidor 0,777 < 0,80 → "NÃO está na lista" → Cancel + 30 s (`abb5c9e`, vencedor da linha)
- [x] Causa: rede de aviso genérico clicava Cancel no "Connection succeed." (`122085c`, espera o prazo do Connecting)
- [x] "Servidor ausente" guarda o recorte da lista em `logs/avisos/` (`f7e2ce2`)
- [ ] Ao vivo, PC do amigo: copiar `data/templates/estado/state_connection_succeed*.png` (o `data/` não vai no git); no log, "reconhecido na linha 4 por vencer os outros nomes" e "Escolha do servidor", nenhum "NÃO está na lista" e nenhum aviso fechado com recorte de "Connection succeed"
- [ ] Amigo: conferir/reativar "Suavizar bordas das fontes de tela" no Windows (Opções de desempenho) — outros recortes de texto também sofrem

## Independente da fonte do Windows (19/10/2026, versão do amigo das 14:24)
- [x] Log de 19/10 18:31-20:42: venda falhou por RESOLUÇÃO (1280x689, Sell em y=710) e o BC se desligou de propósito; time montado à mão, nenhum convite tentado — nada disso foi fonte
- [x] Medido: Otsu/desfoque/endurecer encolhem a margem nos pares reais — reprovado; entrou um modelo por aparência (`vision.VARIANTES_DE_FONTE`, `52bc3e4`)
- [x] Log de início grava a suavização de fonte do Windows (`aabef36`)
- [x] Título Block List sem suavização: 1,000, máx 0,464 em 248 telas; caixa do nick procurada antes da lista (`21a5ea1`)
- [x] Lista de amigos/aba Block e convite não reconhecidos gravam o quadro (`e5f96b0`, `2dc2f02`)
- [ ] Amigo: jogo em **1024x768** (Sell precisa de 720 de altura; o cliente dele fica 1024x749) e copiar `data/templates/estado/state_block_list_sem_suavizar.png`
- [ ] Ao vivo, PC do amigo com a suavização DESLIGADA: rodar o BC até a troca de time; mandar a pasta `logs/avisos/` — os quadros `*-lista-de-amigos-nao-vista`, `*-aba-block-nao-vista` e `*-convite-nao-visto` viram as variantes do "Friend List" e da caixa de convite
- [ ] Recortar e registrar as variantes do "Friend List" e da caixa de convite a partir desses quadros (medir negativos antes)

## Resoluções no PC do amigo (log 19/10 21:36-22:20)
- [x] 1024x768, reset não aceitava: captura vazia → clique às cegas no Ok genérico (437,335); a caixa de convite tem o Ok à esquerda. Agora confirm_ok + (-21,-4), medido em 122 aceites (`0136589`)
- [x] 1280x600, não saiu do time: entrou em (423,53) com o nome preso em 'Ghost Din Woods'; o laço achou que tinha saído da porta. Agora reconhece a chegada pela coordenada (`7914c73`)
- [x] Aumento da janela parava na área útil (689 no 1366x768); agora vai até o monitor (`0819baa`)
- [ ] Ao vivo: 1024x768 — conta de reset aceita mesmo com captura vazia ("Ok da caixa de convite medido (416, 331)")
- [ ] Ao vivo: jogo configurado em 1280x600, aberto PELO BOT — log "Janela do jogo ajustada: cliente 1280x720" e a venda funcionando
- [ ] Ao vivo: entrada na cave registra "Já estou dentro da cave" ou "DENTRO da cave" e logo em seguida "Saí do time"

## Abertura lenta da interface (20/10/2026)
- [x] Diagnóstico medido (cache quente): import do web_app ~330 ms antes da janela e antes do "log iniciado"; config, log, mutex, HWND e templates refutados (`docs/decisoes/interface.md`)
- [x] Flags do WebView2 para o `web_janela` (`b84d9bd`)
- [x] Automação sob demanda com trava + aquecimento no `loaded`: janela ~950 -> ~610 ms (`6a9358f`)
- [x] Contrato `tests/test_abertura_leve.py` no portão (`22a5dcc`)
- [x] `3-INICIAR-WEB.bat` sem o `python -c "import webview"` (~210 ms) -- LOCAL: `*.bat` é ignorado pelo git
- [ ] Ao vivo, depois de reiniciar o PC (disco frio): o "log iniciado" sai logo; a espera que sobrar é com a janela já na tela; Iniciar nos primeiros segundos pode esperar o aquecimento
- [x] Mapa aberto pela MEMÓRIA (janela "layWorld.frmWorldMapEx", relógio em
  +0x33C): 32/32 contra a tela ao vivo nas 8 contas (21/10/2026); a tela é reserva.
- [ ] Conferir numa volta real: o log não deve mais ter "o mapa grande não abriu
  (tela)" com o mapa visível; se a reserva pela tela for usada, ver o quadro em
  `logs/avisos/*-mapa-nao-visto.png`.

## Log do amigo (23/10/2026): BC travado na venda e na porta da cave

- [x] Prova nos travamentos (janela na frente, venda que não abriu, porta da BC):
  quadro em `logs/avisos` + nomes das janelas visíveis pela memória — 4b8dfad.
- [ ] Na 1ª caixa do item precioso que aparecer (em qualquer PC): ler no log o
  nome dela e os botões; clicar o botão afirmativo pelo retângulo da memória
  (+0x27C, ainda não provado ao vivo) — sem modelo de texto por PC.
- [x] Freio da cave presa (porta da BC 6h46; Fay/painel 401x depois da venda):
  1 h sem fechar run -> vai-e-volta lento da janela; de novo -> prova + para e
  avisa, função desligada (decisão do usuário: nunca fechar o jogo) — e3470bb.
- [ ] Conferir no log, na próxima trava real: o vai-e-volta destravou algo? Se
  nunca destravar, tirar o vai-e-volta e parar direto.
- [ ] Vigia: o cliente recém-logado foi dado como "travado" 20 s depois de
  começar a BC (custou 1h39 de fila). Medir uma carência antes de mudar.
- [ ] O remédio "jogador na frente do NPC" diz que reaplica o PetBug com ele
  DESLIGADO na conta (188x): logar a verdade ou trocar o remédio.

## Visão: casador do RaaskiBot (engenharia reversa, 24/10/2026)
- [x] RE do casador, da captura e dos 44 usos (sem busca no mundo 3D) — Descobertas/RaaskiBot_area_visao.md
- [x] Porte como instrumento: core/vision/tolerancia.py (autoconferência ok) — 328580c
- [x] Ferramenta que julga e reprova: tools/comparar_tolerancia.py — 328580c
- [x] Medição em 37 quadros x 71 modelos: separa pior em 20 de 22, 2,4-2100x mais lento -> nada muda no bot
- [x] Veredito VER À MÃO (tolerância vê, ccoeff não) e números corrigidos nos docs
- [x] RaaskiBot: NPC no 3D = TeleportTo (câmera fixa + 5 cliques direitos + memória 0x4187); mob = TAB
- [x] Medição imagem x memória do diálogo (bot/medicao_do_dialogo.py) — 0678847
- [ ] Ler no log as linhas MEDIÇÃO/DIÁLOGO depois de horas de BC/HH: discordâncias ESTÁVEIS = 0? vantagem da memória? alvo ao abrir = o NPC?

## BC: entrada constante e caça da fase 2 (24/10/2026)
- [x] Prova da porta só na tentativa 900 (era a 15ª: 10-17 s parado) — 6e91b2e
- [x] Já dentro da cave: não volta a pé para a porta (era 37,7 s)
- [x] Vigia da virada: fase 1 < 10% -> mira pela memória; TAB/F1+TAB só com a mira perdida
- [ ] Ao vivo: "Ainda do lado de fora" a cada ~5 s sem buracos de 10+ s
- [ ] Ao vivo: linhas "VIRADA" — gestos e tempo até a fase 2; calibrar carência/teto
- [ ] Medir antes de mexer: a espera de 0,18-1,2 s sem clicar depois de rajada que falha

## HH: morte do Purple e laço depois de reviver (log do Zé, 25/10/2026)
- [x] Reviver na entrada no meio da run: rota pelos trechos já feitos — 4de9835
- [x] Os quatro pontos lutam pelo laço de mobs (TAB a cada morte) — 0ee2b4d
- [x] Cura entre os bosses (aba HH, 30/80, antes de montar; sai o top-up de 50%) — 7dfd26d
- [x] Vida crítica (<15%) no log nos quatro pontos; insistência até o gatilho
- [ ] Ao vivo: depois de uma morte, "refaço a rota da cave desde os trechos já feitos" e o bot chega ao Purple
- [ ] Ao vivo: no Purple, linhas "Alvo caiu em Purple: TAB ..." e a luta volta à faixa de 70-80 s
- [ ] Ao vivo: "HH: vida X% depois do ... curando até" nos bosses 1-3, e a montaria só depois
- [x] Aba HH no navegador: os dois deslizantes aparecem, um empurra o outro, 0 alcançável, valor sobrevive a salvar e reabrir


### E10 — Estatísticas do PCP

- [x] PCP já entra na aba Estatísticas pela mesma estrutura (runs, sucesso, falha, tempos: `fechar_run` do PCP grava em `stats_diarias`; a tela lista qualquer conta com runs)
- [x] Cartão "Falhas por motivo hoje" (`stats_diarias.cartoes_do_dia`, sem tocar `web_app.py`); contrato em `tests/test_stats_diarias_motivo.py`
- [x] Rótulos dos cartões de contador (pacotes, dado, falhas por motivo) em pt-br/en/es: chaves `cartao_<cartão>` em `traducoes.json`, lidas por `TabEstatisticas.vue`; `npm run build` feito
- [ ] Validar ao vivo: rodar uma run de PCP e conferir na aba Estatísticas os contadores do dia e o motivo da falha


### E11 — correio, a última etapa (26/10/2026)

- [x] Item de Dado ganha o estado Correio na janela de itens (botão de envelope só nos itens de Dado; subconjunto do Dado; `web_lixo.guardar` com o 4º argumento; contrato em `tests/test_lixo_correio.py`) — aa4d50d
- [x] A lista digitada do correio saiu da aba PCP e do formulário (a chave ausente mantém o valor); `npm run build` feito
- [x] Regra de quando manda (limite ou intervalo com 1 item), condições para nem sair de casa, desligamento por 2 visitas sem enviar e retorno da rotina (`tests/test_pcp_correio.py`)
- [x] Estado `CORREIO` na rotina (entre PREPARAR e VIAJAR), com teto de estágio "mail" na vigia e o mural batendo
- [x] Post Officer pelo painel de arredores reaproveitando o gesto das pernas da viagem (`EntradaDoPCP.ir_ate_o_link`)
- [x] Conferido no Ghidra (MailPcp 0x004BC17C) a sequência e as condições; ver `docs/decisoes/pcp.md` (E11)
- [ ] Recortar as imagens: `data/templates/correio/{janela_do_correio,aba_enviar,campo_destinatario,botao_enviar,botao_fechar}.png`, `entrada/link_correio.png`, `item/teleport_stone.png`
- [ ] Validar ao vivo: marcar um item de Dado como Correio, ligar o correio com destinatário, e ver "PCP correio: ..." no log: sair, achar o Post Officer, abrir a janela
- [ ] Validar ao vivo: qual botão anexa (`ANEXAR_COM_O_BOTAO_DIREITO`), quantos anexos por carta (`MAXIMO_DE_ANEXOS_POR_CARTA`) e se o Enviar fecha a janela
- [ ] Validar ao vivo: a Teleport Stone leva ao Post Officer e a volta por Return Charm/Guild Token cai em Stone City
- [ ] Validar ao vivo: o intervalo ("a cada N min") manda mesmo com 1 item, e a bolsa cheia continua sendo resolvida pelo dado

### E12 — respostas do usuário, 2ª rodada (26/10/2026)

- [x] Package of Courage não empilha (um por slot): fato registrado em `docs/decisoes/pcp.md` e no topo de `bot/pacote_de_coragem.py`; nada de empilhamento existia para simplificar
- [x] Pacote de Courage fora da seleção do correio com "usar pacote" ligado (rotina + envelope travado e explicado na janela de itens, 3 idiomas); contrato em `tests/test_lixo_correio.py`; `npm run build` feito
- [ ] Validar ao vivo: com "usar pacote de Courage" marcado, o envelope do "Package of Courage Badge 5x" aparece apagado e não liga; a carta nunca leva o pacote
- [x] Anexar item no correio com clique ESQUERDO (`ANEXAR_COM_O_BOTAO_DIREITO=False`) até conferir no jogo
- [ ] Validar ao vivo: o clique esquerdo no ícone da bolsa anexa o item na carta (se não, virar `ANEXAR_COM_O_BOTAO_DIREITO` para `True`)
- [x] Fada do PCP usa o HP de batalha do PCP (`Account.fada_do_pcp_agora`, ligada por `pcp/fada.rodar`); contrato em `tests/test_limiar_de_hp_pcp.py`
- [ ] Validar ao vivo: a conta Fada do PCP bebe a poção de vida em luta em 30% (campo "HP de batalha" da aba PCP DELA), não em 15%
- [x] Rota: viagem parte da perna da zona da posição (`mapa_pcp.ZONAS_DA_VIAGEM`, `perna_da_posicao`, interruptor `RETOMAR_A_VIAGEM_PELA_POSICAO`); coordenadas do Raaski como iniciais a medir; contrato em `tests/test_pcp_correio.py`
- [ ] Validar ao vivo: medir as 4 caixas (`ZONAS_DA_VIAGEM`) com a posição logada em cada NPC de transporte; conta largada na Peace Island deve logar "viagem retomada pela posição, na perna 3"
- [x] Correio volta pelo caminho mais curto: sem Return Charm se a posição pós-correio já é de uma zona da rota ou de Cloud Island (`CorreioDoPCP._voltar`); contrato em `tests/test_pcp_correio.py`
- [ ] Validar ao vivo: gravar a Teleport Stone na Peace Island; o log mostra "PCP correio: Using Teleport Stone", a posição logo após o salto (medir), "já estou na rota da viagem" e "viagem retomada pela posição, na perna 3", sem "Return Charm" no ciclo
- [ ] Validar ao vivo: sem pedra (ou pedra falha), o Return Charm leva a Stone City e o Post Officer de lá atende; e o texto do link ("to send some items" x "to send mails") bate com o recorte `entrada/link_correio.png`
- [x] Teleport Stone com recarga de 1 h POR CONTA (`mapa_pcp.RECARGA_DA_TELEPORT_STONE`, `PCPConfig.teleport_stone_usada_em` no `config.json`, gravado só se a posição saltou); plano B = Guild Token e depois Return Charm (`voltar_para_a_cidade`); contrato em `tests/test_pcp_correio.py`
- [ ] Validar ao vivo: pedra gravada na Peace Island; 1º correio loga "Using Teleport Stone" e `teleport_stone_usada_em` aparece no `config.json` da conta; 2º correio em menos de 1 h loga "Teleport Stone em recarga (faltam N min)" e sai pelo Guild Token (sem gastar Return Charm); reiniciar o bot/relogar dentro da hora mantém a recarga
- [ ] Validar ao vivo: conta sem Guild Token e com pedra em recarga cai no Return Charm a Stone City, manda o correio de lá e refaz a viagem inteira; pedra que não salta não grava horário

### FECHAMENTO — roteiro de validação ao vivo do PCP (26/10/2026)

> A função PCP segue ESCONDIDA na lista de contas (`MOSTRAR_FUNCAO_PCP=False`) até o usuário liberar. Uma conta só, depois um time de 5. Os itens `[ ]` das etapas E4-E11 acima são o detalhe; esta é a ORDEM. Log: `logs/dev/blazes-dev.jsonl`, filtre por `PCP`.
- [x] 1. Viagem e entrada (conta solo): `PCP: Situado em ...; iniciando preparação`, `Correio resolvido; iniciando viagem`, `Na entrada em Cloud Island`, `DENTRO do PCP em (...)`. Procure: posição do NPC (`PONTO_ENTRADA_CLOUD_ISLAND`), link do diálogo, `a mecânica de entrada falhou`. — provado 30/11/2026 (conta01), com as correções c41a1f6c (continente) e 4ba19b7e (luta no trajeto)
- [ ] 2. Manutenção de entrada: cura até `potions.hp_pct`, buffs, pet, comida e, com a caixa marcada, `Usando N package_courage`. Procure: nenhum `stuck for 120s` logo depois; caixa desmarcada não cita `package_courage`.
- [ ] 3. Time de 5 (líder tanker + 3 membros + Fada): convites, `Equipe sincronizada no ponto de encontro`, Pick Mode NÃO vira Free. Procure: nenhum `leader gone` em convite longo; conta com bc_farm/hh_farm não vira Fada.
- [ ] 4. Fases: `Iniciando Limpeza 1 (teto 90s, coleira 4)`, `ALVO MORREU`, `coleira -- a N do centro`, barreiras `First step`/`Second step` só entre membros. Procure: coleira de raio 4 não oscila; se arrastar o bando, `COLEIRA_ANDA_EM_BATALHA=False`; poção de MP a 30%.
- [ ] 5. Servos: `Servos varridos (N servo(s) mortos)`. Procure: `nenhum Specter Servant vivo na memória; vi: [...]` indica nome diferente a ajustar em `mapa_pcp.SPECTER_SERVANT`.
- [ ] 6. Bosses: `buscar Coral Goblin`, `Coral Goblin derrotado`, `Break Soul no Ye Chun` (só nele, a cada 60 s), `Ye Chun derrotado`. Procure: boss não presumido derrotado por engano; `stage [coral] over 600s` se a luta passar de 10 min.
- [ ] 7. Morte e abortos: morrer numa fase com Fada (`ciclo da morte`, volta ao spot, luta o tempo restante) e sem Fada (Jackstraw/Ok; onde nasce). Provocar `stage [...] over`, `stuck for 120s` e `dead for Ns`: a equipe cai com `team`, RECUPERAR fecha a run, sem traceback.
- [ ] 8. Loot: item marcado Dado rola, Abandonar abandona, fora da pasta abandona e o log traz o caminho de `loot_pcp/desconhecidos/`; a Fada não abandona nada. Procure: titulo da janela de dado recortado em `data/templates/janela/`; sem ele o log avisa e o bot não clica. Golden: `DESLOCAMENTO_DO_MODO_DOURADO` medido.
- [ ] 9. Saída: `Saque coletado; saindo da instância`, `Fora do PCP`, `Manutenção concluída; reiniciando ciclo`, e a 2ª run começa sozinha.
- [ ] 10. Estatísticas: runs, sucesso/falha, tempos, `Itens ganhos no dado hoje`, `Pacotes de Courage hoje` e `Falhas por motivo hoje` (ex.: `estagio:coral x1`) nos 3 idiomas.
- [ ] 11. Correio (por último): recortes em `data/templates/correio/`, item de Dado marcado com o envelope, `PCP correio: ...` no log (sai de casa, acha o Post Officer, anexa, envia, volta a Stone City). Procure: botão que anexa, anexos por carta, Teleport Stone, Return Charm/Guild Token.

## Saída de batalha mais rápida (27/10/2026)
- [x] Medir a duração de cada piscada da flag (linhas "PISCA:") — 41947ec
- [ ] Depois de algumas horas de BC/HH/PCP: distribuição das piscadas por fase (máx, p99)
- [ ] Encurtar CONFIRMACAO_DE_SAIDA_DE_COMBATE POR FASE onde a maior piscada deixar folga

## Trilha da rota: cada coordenada da cave (31/10/2026)
- [x] BC: gravar a trilha (20 Hz, `logs/trilha/`) + `tools/analisar_trilha` (relatório e `--ao-vivo`)
- [ ] BC: rodar algumas horas e ler o relatório (paradas por waypoint e causa) antes de mexer na rota
- [ ] HH (fase 2): `GRAVAR_TRILHA = True` no `mapa_hh` e conferir a trilha da HH (inclusive as paradas de propósito do `ao_chegar`)

## HH do Zé parada na porta: janela com X apagado (01/11/2026)
- [x] Guarda de janela reconhece o X apagado (`janela_fechar_apagado.png`), conferido no `ler` de produção em 201 quadros
- [ ] Conferir no jogo: abrir a Pet Attribute, tirar o foco dela e dar Start na porta; o log deve dizer "fechando em" e a janela sumir
- [x] Janela sem X à vista leva ESC, reconferindo imagem e memória; `falar_com_npc` refaz o guarda quando falha
- [ ] Conferir no jogo: janela sem X e alvo selecionado (o ESC fecha ou só larga a mira?); ver no log "apertando ESC"
- [ ] Entregar a versão nova ao Zé (publicar é decisão do usuário)
- [ ] Decidir: guarda antes da venda da largada; o texto "instância deve estar cheia" com 100% dos diálogos falhando
- [ ] Decidir: o que o Iniciar faz com a função que `_desligar_a_funcao` limpou (hoje fica `Online, sem farmar`, sem motivo depois do Parar)

## HH: catar o loot do boss (02/11/2026)
- [x] Catador da HH vai ao cadáver pelo nome e roda antes da cura e da montaria (conferido só com dublês)
- [ ] Conferir no jogo: conta com "catar loot" ligado; no log, `HH loot:` e `HH catador:` em cada boss, e os itens na bolsa
- [ ] Ler no log se o cadáver do boss ainda está na tabela quando a luta acaba; se não, guardar a posição na hora da morte
- [x] A grade para ao pegar mob vivo, mata e tenta de novo uma vez; sem desmontar para clicar (conferido só com dublês)
- [ ] Melhorar o "catar loot do chão" na HH (pedido do usuário em 12/11/2026, para depois; escopo a definir com o usuário antes de mexer)

## Aba "Caves": entrar numa cave escolhida, por conta (pedido do usuário, 12/11/2026; fazer depois)

Inspiração: aba "Caves" do RaaskiBot v4.13 ("Enter Cave: Talk to the cave's NPC,
pick the cave and click Enter. It stops once the char is inside."), já portada no
FaustoBot em `D:\Versoes do Bot\FaustoBot\v2\src\MFXBot.Core\Caves\CaveEnter.cs`
(lista de 23 caves com o id do `RequestIntoEctype`, mesma ordem do Raaski). A
diferença pedida: no Raaski é um combo para todos; aqui cada conta escolhe a sua
cave, e só as contas marcadas tentam.

- [ ] Nova seção na barra lateral da web, no grupo "Operação", ENTRE "Contas" e "Log ao vivo" (`web/src-v3/components/layout/SidebarNav.vue`, `gruposNav`; componente novo `TabCaves.vue` em `components/tabs/`, roteado em `App.vue`; chaves i18n novas)
- [ ] Na aba: uma linha por conta logada (nick, login, estado), com seletor da cave (a lista das 23 do `CaveEnter.Caves`: LC 6, BV 19, SC 2, RC 5, TC 7, HH 3, ECC 20, MW 22, LW 10, DS 23, FP 4, BC 8, SSS 13, SSC 15, SFC 16, CWC 18, PRS 34, PL 30, WP 44, MMC 73, SP 74, PCP 45, DR 33), caixa para marcar quem participa e botões "Entrar" (marcadas) e "Parar"
- [ ] Regra de negócio no backend, não na web: ids num lugar só (`core/cave_ids.py` ganha a tabela completa) e o laço de entrada em `core/` (sobre o JOGO, serve qualquer ecossistema), chamado pela ponte `web_app.py`
- [ ] O laço, como o `CaveEnter.cs`: o jogador já falou com o NPC (ou um `Interact` uma vez), depois só `RequestIntoEctype:cave?id=N` pelo ClientGate até a posição saltar ≥ 101 m; para com o personagem morto, cliente fechado, teto de 5 min ou "Parar"; "not ready" (carregando) não para. Usar a cadência que a medição de 12/11/2026 da entrada enxuta (sonda `entrar`) mostrar ser a melhor
- [ ] Não mexer em conta que o bot está dirigindo: a aba só age em conta parada ou sem ecossistema ligado; se a conta estiver rodando BC/HH/APP, a linha mostra o motivo e não deixa marcar
- [ ] Estado por linha ao vivo: tentando (envios, segundos), "entrou" (com o tempo de disputa), "parou" (com o motivo); e no log de dev a mesma linha, para o `disputas` da sonda contar
- [ ] Conferir ao vivo com a `live-game-test`: duas contas em caves diferentes ao mesmo tempo, e uma conta rodando BC recusada na aba
- [ ] `npm run build` no mesmo passo de qualquer mudança em `web/`

## ECC: só os 4 agentes, sem o plugin (02/11/2026)
- [x] Hooks, MCP e agentes da v2.2.3 auditados só por leitura, nada executado do clone
- [x] `python-reviewer`, `security-reviewer`, `vue-reviewer`, `e2e-runner` em `.claude/agents/`, plugin desligado
- [ ] Conferir em sessão nova: os 4 aparecem sem prefixo e nenhum `ecc:*` aparece

## Workflow mais barato: ruflo enxuto e revisão do observer (02/11/2026)
- [x] 39 plugins do ruflo desligados; 4 cópias de regra apagadas; lembrete do graphify uma vez por sessão
- [x] Observações 4 a 7 fechadas; #5 e #6 preparadas em `skill-updates/2026-11-02`
- [ ] Instalar `systematic-debugging.skill` e `live-memory-patch-test.skill` (decisão do usuário)
- [ ] Conferir em sessão nova: o lembrete do graphify aparece uma vez e nenhuma ferramenta usada faltou

## HH: run mais limpa (03/11/2026; retomar quando o limite semanal resetar)

Contexto e números: `docs/decisoes/hh.md`, seções de 03/11/2026. Scripts: `D:\Versoes do Bot\BlazesBot-analise-hh\`
(`censo_mobs.py` precisa rodar elevado). A trilha da HH já grava sozinha em `logs/trilha/`.

- [ ] Conferir ao vivo: `HH: comprei 5 poção(ões)` no log e a barra subindo (`ed2424b`)
- [ ] Conferir ao vivo: depois de queda na cave, `Invocando pet` antes da luta ou da montaria (`f2ea7bb`)
- [ ] Conferir ao vivo: sem `HH: venda da largada` logo depois da manutenção, após queda na cave (`934b4af`)
- [ ] Conferir ao vivo: `Sonda da cura (15s)` saindo antes de 15 s na última poção (`155e5fb`)
- [ ] Salão do boss 2: comparar mobs puxados e tempo do trecho com a rota nova (`500d973`); antes, 4,4 a 4,9 mobs por run e trecho em mediana 25,9 s
- [ ] Paredes: os 3 segmentos já foram movidos na rota; falta comparar rollbacks e travadas no log
- [ ] Rota inteira calculada na grade, pesando parede, comprimento e mobs; a folga tem de ser custo, porque as portas são estreitas
- [ ] Regra "só matar quem ataca": medir o que o TAB pega (censo com alvo), depois não atacar mob parado a 100%
- [ ] BC: conferir ao vivo a saída sem esperar a flag: `Boss morto há`, drop perdido e tempo até fora da cave. HH não entra: o usuário manda matar os mobs de lá
- [ ] Green Robmaster: deixar mais rápido; não pode ser pulado
- [ ] Contador da bolsa parado (`conta01`, 00:40 de 03/11): falso `O Sell falhou 3 vezes` e 2 cliques de Sell com a janela fechada
- [ ] Ferramenta do mapa de colisão em `blazesbot/tools/` (formato em `docs/decisoes/hh.md`); usar também na BC
- [ ] Ícone `data/templates/estado/pocao_de_vida_loja.png` no pacote dos testadores
- [ ] Salão do boss 2, 1ª medição (`censo3`, 5 runs x 14 antes): mobs do leste 3,1 -> 2,0 por run, mas oeste/meio 4,1 -> 6,0; total 7,2 -> 8,0; trecho 26,3 -> 25,3 s. Evita a direita como o usuário disse, mas o saldo não melhorou. Medir mais runs e comparar a duração da luta da Dupla antes de decidir
- [ ] Bolsa 3: `BOLSAS/CADEIAS 3=692413228` na conta06 (lixo, descartado pelo teto do `bag_count`)

# TAREFAS — ambiente de engenharia assistida por IA (05/11/2026)
- [x] Auditar arquitetura, ferramentas existentes e estado inicial do Git
- [x] Documentar arquitetura, API local, persistência, testes, workflow e custo
- [x] Alinhar Claude Code a AGENTS.md e criar Skills compartilhadas sem duplicar conteúdo
- [x] Executar validações disponíveis e registrar resultados observados
- [x] Atualizar o graphify após a alteração do contrato de governança
- [x] Produzir relatório final e registrar a entrega
- [x] Validar os perfis Codex e limitar revisão à cota disponível
- [x] Documentar pré-checagem `/status` antes de despachar qualquer agente Claude
- [x] Executar revisão Codex somente leitura e registrar o resultado

# Auditoria de estabilidade e modernização (06/11/2026)
- [x] Confirmar arquitetura, regras de preservação e situação inicial do Git
- [x] Investigar as cinco falhas antigas; corrigir apenas os contratos PCP, HH e APP comprovados
- [x] Validar Python 3.15.2 em ambiente isolado e preservar `.venv` existente
- [x] Instalar Python 3.15.2 por usuário e preparar `.venv-py315` como runtime recomendado
- [x] Executar suíte completa nos ambientes Python 3.14.6 e 3.15.2 com pytest-timeout
- [x] Auditar e atualizar dependências frontend sem correção forçada; validar build e política de `dist/`
- [x] Atualizar documentação e registrar limites entre teste automatizado, smoke pywebview e jogo real
- [x] Produzir `docs/AI_STABILITY_AND_MODERNIZATION_REPORT.md`
- [x] Produzir explicativo aprofundado do comportamento atual para transferência a outra IA
- [ ] Decidir sobre alertas de desenvolvimento da cadeia `@claude-flow/cli`
- [ ] Validar funcionalidades no jogo real em sessão controlada

## HH-PERF — otimização da run HH (conta01 × conta06, 07/11/2026)
- [x] Perfil por fase das duas contas (logs 05-07/11) e linha de base no comparador (scratchpad `comparar_hh.py`)
- [x] Última poção da entrada sai no mínimo (`eb01039`, interruptor `sonda_da_cura.POCAO_PARA_NO_MINIMO`)
- [ ] Conferir ao vivo: `Sonda da cura (15s)` sai logo após `92% em`; "preparo feito (HP N%)" perto de 100%; PREPARAR_DENTRO da Zezo ~4 s menor
- [x] Perguntar ao usuário: buff/montaria cortam o efeito da poção? Não (só andar corta; correção do usuário) — registrado no REGRAS-DO-JOGO
- [x] Reabrir o bot no meio da cave continua do boss em que estava (`6d8baa9`, `data/hh_progresso/<login>.json`)
- [ ] Conferir ao vivo: reabrir dentro da cave loga "a run continua no trecho do <boss> (N de 4 já feitos)"
- [x] "Já montou?" a cada 0,25 s (`856343b`)
- [ ] Conferir ao vivo: montar p50 abaixo de 3,31 s (Zezo) / 2,35 s (conta01), sem "Não conseguiu montar" a mais nem "s a pé"
- [x] Pausa entre estados fora da cave 0,4 -> 0,15 s (`eed0ae5`, texto corrigido em `4010f25`)
- [x] `sair_do_time` confirma pela memória a cada 0,1 s (`3b395d5`)
- [ ] Conferir ao vivo: "Saí do time (tentativa 1)" sem "Não saí do time"
- [x] Skill de velocidade não é gasta no SAIR (`bca0fdf`)
- [ ] Conferir ao vivo: zero skill na fase `sair`; mais usos no trecho 1
- [x] HP da largada no log ("HH: preparo feito (HP N%)", `4010f25`)
- [x] Portão + suíte completa verdes (1270 passed)
- [ ] Reiniciar o BlazesBot (usuário: UAC) e rodar >= 5 runs por conta; comparador antes × depois

## Contas logadas: importar sozinho (pedido do usuário, 09/11/2026; fazer quando houver cota)

O FaustoBot, ao abrir com várias contas já logadas, identifica todas e as adiciona à lista, sem usuário nem senha; o usuário só completa o resto.

- [ ] Analisar como o FaustoBot faz (`GameClient.InGame()`, `BotManager.cs`, `UiBridge.cs`)
- [ ] Ao abrir o BlazesBot: listar os `client.exe` logados e criar a conta sem credencial, com o nick lido da memória
- [ ] Conferir ao vivo: conta já cadastrada não duplica; conta sem senha não dispara login

## Hollow: porte do FaustoBot (09/11/2026)

Código portado de `HollowBot.cs`, ligado ao supervisor e à aba Hollow. Portão e suíte verdes (1337 passed); nada rodou no jogo.

- [x] Núcleo, coordenador de grupo, andador, conversa, combate, time, rotina e integração commitados
- [x] Até 4 ataques próprios e caixa de AoE, visível só com a tecla cadastrada
- [ ] Reabrir o BlazesBot para carregar o código e conferir no log que BC e PCP seguem iguais (o despacho deles mudou)
- [ ] Ao vivo, uma run de Hollow em grupo: rotas, NPCs (Panda MDV, Mystic Believer, Transport Fay), fila do SSC, chefe
- [ ] Ao vivo: time pela Block List, convite minimizado "!", item Dismiss (77,163), cura da fada pelos retratos
- [ ] Ao vivo: LW, Super Skill, retomada após relogin, Reset State, `startBc` caindo na BC

## Ponteiros do FaustoBot e inteligência por classe (09/11/2026)

- [x] Sonda só de leitura nos 10 clientes (`docs/PONTEIROS.md`, seção 3.9)
- [ ] Peça comum em `bot/` com a lógica por classe (hoje em `bot/hollow/combate.py`); aplicar em BC, HH e PCP
- [ ] Super Skill e comportamento de cada classe: confirmar com o usuário e registrar em `docs/REGRAS-DO-JOGO.md`
- [x] Medir `[0x012DB924]+0x100` com caixa aberta: vivo, e `modal_open` já responde; sem troca
- [ ] Medir Break Point e passiva em Monk e Assassin reais

## ClientGate: um log de sucesso por run nas caves (12/11/2026)

- [x] Compartilhar o controle do log de sucesso entre BC, HH e PCP, sem pular novas tentativas do ClientGate
- [x] Reiniciar o controle no começo da sequência de entrada de cada run
- [x] Validar a repetição do log e a fronteira entre ecossistemas

## Saída do ClientGate nas caves (12/11/2026)

- [x] Remover o atalho ClientGate de saída em BC, HH e PCP; manter o diálogo medido de cada cave
- [x] Confirmar que BC, HH e PCP exigem posição válida fora da cave antes de fechar a run
- [x] Registrar a causa nos documentos e passar pelo portão do commit

## Aceitação automática do convite da conta de reset (12/11/2026)

- [x] Identificar no log que o clique derivado do texto ficou 19 px à esquerda do Ok medido
- [x] Registrar a causa, a regra do clique medido e o roteiro de conferência nos documentos de destino
- [x] Usar o ponto medido do Ok no convite anunciado, com ou sem captura disponível
- [x] Confirmar após reabrir o BlazesBot o clique medido e o aceite sem intervenção manual
- [x] Passar pelo portão e commitar este ajuste

## HH: cadência da tentativa e legibilidade dos logs (12/11/2026)

- [x] Confirmar nos logs cerca de 4,5 tentativas/s, com NPC e posição estáveis
- [x] Registrar o relato do jogo sobre limite de capacidade e distinguir envio local de entrada confirmada
- [x] Emitir o diagnóstico da entrada HH apenas no primeiro estado e quando NPC, modo ou posição mudarem
- [x] Reduzir a janela de confirmação de 0,12 s para 0,06 s para mirar ~6 tentativas/s
- [x] Atualizar invariantes, decisão HH, roteiro de verificação, índices gerados e graphify
- [x] Passar pelo portão e commitar
- [x] Medir no log 9.143 tentativas em 1.347 s (~6,79/s); entrada confirmada após a vaga liberar
- [ ] Acompanhar uma hora completa e contar runs concluídas para comparar com a meta de 8–10/h; o log atual registra 22min27s de disputa antes da entrada

## ClientGate: auditoria, refatoração e Fay pela memória (13/11/2026)

- [x] Engenharia reversa do ClientGate.cs do FaustoBot v2 (mecanismo, layout do bloco, Lua)
- [x] Sonda `gate` no live-game-test e medição do gate antigo (linha de base)
- [x] Refatorar em cinco módulos (padrões, stub, memória, núcleo, comandos), API dos chamadores inalterada
- [x] Revisão por dois revisores (correção e segurança); 10 achados corrigidos, 1 recusado com motivo
- [x] Medir o gate novo ao vivo: instalação 0,17 s, handles 299 -> 303, 0 divergentes, 62,5 fps, Lua ok, `remove` libera o bloco
- [x] Conferir no log a troca dos 3 blocos antigos e a liberação dos órfãos; entrada/saída BC, entrada HH e convites saindo depois da troca
- [x] Transport Fay abre pelo ClientGate (BC e HH); conferido no log da conta01: a 7 unidades, teleporte em 468 ms
- [x] Passar pelo portão e commitar (118fef7, 8f38829, b52fb41)
- [ ] Conferir no log a Fay pela memória na HH (conta02): linha "transporte: diálogo de Transport Fay aberto pela memória"
- [ ] Separar a precisão da reserva por clique (altar, saída BC, saída HH, entrada BC) da precisão do caminho pelo ClientGate — código em `cd1592e`; falta conferir no log
- [ ] Decisão do usuário: chamar `remove()` no encerramento do bot (hoje o bloco de 4 KB fica para o bot seguinte reusar)
- [ ] Vendedores pelo ClientGate (`npc_shop:sale/buy` + interact): tarefa para depois, por decisão do usuário
- [ ] Altar por `traffic:Station?from=27&to=28` e saída da BC por `RequestLeaveEctype:cave?id=8` (comandos do FaustoBot; medir antes de trocar)

## ClientGate, caves, APP e interface (14-15/11/2026)

Fonte: `docs/decisoes/clientgate-continuar-daqui.md` (seções 2 e 3). `[x]` só o que
foi conferido no log ou ao vivo; o resto tem o commit anotado e espera a conferência.

- [x] Saída das caves por `RequestLeaveEctype:cave?id=N` (BC 8, HH 3, PCP 45) (`ac2c90e`)
- [x] Altar da BC por interact + `traffic:Station?from=27&to=28`; BC sai antes de andar (`a88fc84`)
- [x] Venda pela interface do jogo (`927427e`)
- [x] HH: loot do boss pela memória; a prova é a bolsa (`6852ced`, `1d39d7a`)
- [x] HH: com o último boss morto não há mais luta (`f112c83`)
- [ ] HH: nenhuma luta do lado de fora depois da saída por comando (`a8a1b18`) — conferir "não luto aqui" no log; conferir BC e PCP
- [ ] Vazamento de memória do cliente: correção definitiva (seção 1 do documento)
- [ ] Purple com catador ligado e na conta02 (regra dos 5 u)
- [ ] Venda da conta01: conferir pelo dinheiro antes e depois
- [ ] Por que a conta02 entra na HH pior que a conta01 (p50 305 s × 32 s)
- [x] Memória do próprio bot: OpenBLAS do numpy com uma thread (`4123986`); 92 MB / 14 threads no arranque de 15/11
- [ ] Memória do próprio bot: medir de novo depois de horas no ar
- [ ] Pet na largada de toda cave, fora dela ou em Stone City (`a39b71d`, `2041e78`) — conferir "pet inativo na largada" no log
- [ ] Pet na largada das Fadas do PCP e da HH (combinar com a sessão da fada)
- [x] Aba Time no editor da conta, um time por líder (`e47e336`, `1fa2c66`); layout conferido no navegador de testes
- [ ] Hollow monta e aceita o time pelas peças do APP (`a7aebc7`) — ao vivo: líder + 2 membros, porta do LW com um "só LW", desligar no meio do convite
- [x] Horário de 30 FPS (`9fb5dc9`): saída da faixa conferida no log às 12:00 de 15/11, 10 clientes
- [x] Horário de 30 FPS: entrada da faixa conferida no log às 22:00:09 de 15/11 (10 clientes a 33 ms); os quadros/s de fato estavam presos pela GPU de outro programa
- [ ] APP: regeneração depois de reviver aprendida por conta (`e47de80`) — conferir "Regeneração aprendida" no log
- [ ] APP: poção vazia lembrada por 30 min (`4361af7`) — conferir "tento a poção de novo em 30 min"
- [ ] APP: barras de cura aprendidas só com a Fada offline (`d9928d5`) — conferir "Barras do time"
- [ ] APP: página 1 da barra e comida do pet na volta ao spot (saber se a macro depende da página)
- [ ] Reserva por clique de volta à precisão exata (item 8, `cd1592e`) — conferir "(reserva por clique)" quando o gate falhar
- [ ] Expansão pela API Lua no APP/navegação/time/morte (item 9), medindo antes de trocar
- [ ] BC leva 2 quadros por pedido e a HH 1 (em aberto, perdeu importância)

## Auto-consciência operacional (16/11/2026)

Desenho, decisões e critério de pronto: `docs/decisoes/auto-consciencia.md`.

- [x] F0. Levantamento, linha de base medida e documento de ponta a ponta
- [x] F1. `core/diagnostico_ia.py`: captura, anti-flood, laço improdutivo, estado e cadeia
- [x] F1. Contrato do F1: flood limitado, handler não levanta, contas isoladas, custo medido
- [x] F2. `tools/relatorio_ia.py`: relatório ranqueado e modo retroativo
- [x] F2. Relatório conferido no log de 15/11 e no `logBob`
- [x] F3. `core/estrategias.py`: disjuntor e médias por conta
- [x] F3. Contrato do F3 e os três pontos de uso (venda, loot, diálogo)
- [x] F4. Segunda opinião (council) e revisão adversarial
- [x] F5. Ordens às sessões B e C, INVARIANTES, TESTING, índices gerados
- [x] F6. Validação ao vivo do código atual (14:04 de 16/11; números no documento)

## Hollow: refatoração para a "cara de BlazesBot" (21/11/2026)

Especificação: pedido do usuário de 21/11/2026 (modal da líder, Return Charm
obrigatório, roteamento por `location()`, Surroundings, diálogo e cave pela
memória, i18n PT/EN/ES, contador com TTL 2 h). Ponto de partida pedido: "tudo
exatamente como está no FaustoBot\v2". Escopo do ponto de partida decidido pelo
usuário: fluxo do `HollowBot.cs` sobre a base do porte original; o time do APP
(a7aebc7) e as correções de campo (dbe80a4, 58b637f, 47e3b31, 9446229) ficam.
Causa do laço Rich Man/Fay/Panda (log de 18/11, conta02): 85cf6f3 compara
`location()` = `stone_city` com "stone city", usa o Return Charm em Stone City, e
o teleporte por ClientGate quebra com `'BotContext' object has no attribute
'hwnd_pid'`, voltando à etapa 0.

### Fase 0 — ponto de partida = HollowBot.cs
- [x] Desfazer 85cf6f3 no `hollow/` (detecção de local, teleporte GHTTP, `hollow/gate/`)
- [x] Desfazer 6f71a5c (time com o personagem de reset)
- [x] Desfazer 6f202e4 (entrada no SSC/LW pela memória)
- [x] Desfazer 5009fc2 (Guild Token antes do Charm, `caminho_do_jogo` no preparo)
- [x] Portão verde, `test_ecossistemas`, ruff, `graphify update .`
- [x] `docs/decisoes/hollow.md`: seção do ponto de partida com os desvios mantidos
- [ ] Rodada curta ao vivo do ponto de partida (HOLLOW START → AT MDV) — pedir ao usuário

### Fase 1 — especificação (depois da Fase 0 conferida)
- [x] Perguntas abertas ao usuário respondidas (21/11): Stone→MDV pelo Panda MDV; `Jail of Screw Bay` é a área de fora da porta do SSC; LW, Super Skill e Soul Bell ficam como estão; a IA conduz a rodada ao vivo da Fase 0
- [ ] Council: onde moram Surroundings, reset de câmera e rolagem de diálogo (`bot/` × `hollow/`)
- [x] Council (21/11, 1 de 4 assentos respondeu): (A) Navigator/Surroundings nas pernas de cidade, andador do Hollow só nas rotas sem NPC; (a) modal no front grava `HollowConfig.todos_com_a_quest` da líder; (x) contador TTL 2 h em campos da `config.json`

#### Divisão entre sessões (só a dona edita os arquivos da linha)
- **c7** — modal da líder + validação do Return Charm: `web/src-v3/**`, `blazesbot/web_app.py`, `blazesbot/web_hollow.py`, `HollowConfig` em `blazesbot/config.py` (campo `todos_com_a_quest`), `npm run build`. Contrato: o campo é bool, padrão False, gravado na conta LÍDER antes de o Hollow começar; a rotina só lê.
- **esta sessão (dd)** — `blazesbot/bot/hollow/**`, `core/lugares.py`, campos do contador TTL (`HollowConfig.ultima_entrega_em`), `docs/decisoes/hollow.md`.
- **ac** — i18n PT/EN/ES dos logs do Hollow em `blazesbot/locales/logs.json`, depois que a rotina estabilizar (ordem virá por mensagem).

#### Itens
- [ ] c7: modal "Todos os personagens do time já estão com a quest?" (Sim/Não) só na líder, em todo início do Hollow (Iniciar e ligar a função) — código em 2ca801d (portão verde, lógica conferida por script); falta ver o modal no app real
- [ ] c7: Iniciar bloqueado, com aviso traduzido, se a líder ou algum membro estiver sem a tecla do Return Charm (`keys.stone_charm`) — código em 2ca801d (portão verde, bloqueio conferido por script); falta ver o aviso no app real
- [ ] dd: roteamento pela `location()` na largada (matriz da especificação), sem Guild Token/Return Charm nas 6 localizações — código b8f9b2e, 173c34f; AO VIVO 21/11 (conta02): fora das 6 → HOLLOW_START e Jail of Screw Bay + etapa 4 → AT_CLEAR certos; falta o caminho com "Sim" (FAY_DE_STONE)
- [ ] dd: retorno Guild Token → Return Charm; Rich Man só repõe depois de usar o Return Charm — código b8f9b2e; AO VIVO 21/11: Guild Token de Happiness Hall Cella a Stone City em 10 s e Rich Man sem compra; falta ver a compra depois de um Return Charm gasto
- [ ] dd: Surroundings + diálogo pela memória (Rich Man, Panda, Mystic Believer, Transport Fay MDV), câmera `apply_camera` da BC/HH — código dbb2b07, f587039, b8f9b2e; AO VIVO 21/11: painel até o Rich Man, Mystic Believer, Transport Fay MDV e Spider Catacomb Child abertos pela memória; "Panda MDV" não é o nome dele na lista de entidades (caiu na rajada)
- [ ] dd: entrada no SSC pela memória (`PedidoDeEntrada`, cave 15, a medir ao vivo) — código ebda6b2; AO VIVO 21/11: o 1º RequestIntoEctype não rodou em 2 s ("frozen or loading?") e a entrada foi pelo diálogo, 162 s de fila
- [ ] dd: contador de entregas com TTL de 2 h e o laço de runs sem voltar a Stone City — código b8f9b2e; falta ao vivo
- [ ] dd: freio de falhas seguidas em QUALQUER etapa (fim do laço sem limite) — código 7f42717; falta ao vivo (o que parou a conta02 às 00:40:42 de 21/11 foi o freio antigo, só da etapa 0)
- [ ] ac: logs do Hollow em PT/EN/ES no padrão BC/HH
- [ ] Rodada ao vivo da especificação

## Censo de mobs: consertar o crescimento e religar (21/11/2026)

Desligado em 21/11 (`CENSO_DE_MOBS = False`): a gravação de ~85 MB de JSON a cada
2 min congelava todas as contas 1-1,7 s. Porquê: `docs/decisoes/time-do-app.md`,
"Censo de mobs desligado". A rota segura (`core/desvio_de_mobs`) segue com os dados
já gravados.

- [x] Guardar por PONTO DE NASCIMENTO (nome + centro), não por id renascido
- [ ] Deduplicar o que já existe em `data/mobs/` (migração idempotente, com backup)
- [ ] Religar e conferir na trilha que o `buraco` de ~1 s a cada 2 min sumiu
- [x] Conferir que a rota segura (`ROTA_SEGURA`) planeja igual com o dado deduplicado (3 trajetos idênticos, plano de 2 s para 0,2 s)

## Teleporte e viagem pela memória em todos os ecossistemas (27-28/11/2026)

- [x] Ler os destinos da Fay de Stone sem clique (hlink do texto rico) — conta16, 27/11 22:12
- [x] HH: Fay 32->75 por GHTTP — provado no bot, conta02 27/11 22:44:32 e 28/11 01:44:10
- [ ] Hollow: Fay 32->31 por GHTTP — comando provado só na sonda (27/11 22:24); falta rodar no bot
- [x] Hollow: chegada em Clear Water Dam por nome OU pouso (b88e7937)
- [ ] Hollow: largada (`rota_da_largada`) também pelo pouso, não só pelo nome — fluxo.py no teto de linhas
- [x] PCP: 4 pernas pela memória — provado no bot, conta02 27/11 22:45-22:51
- [ ] PCP: chegada pelo pouso (93c0c379) e partida relativa (e253033d) — falta rodada ao vivo
- [x] Largada não gasta item de retorno quando o jogo diz Stone City — provado 28/11 01:44:01
- [ ] Pausa/parada no meio da viagem pela memória — conferido só no código (espera.ate), não ao vivo
- [ ] Pendências da auditoria ainda por clique/imagem primeiro: compra (bc/vendor.buy_supplies, hh/vendedor.repor_pocoes), hh/vendedor.vender abre o NPC antes da venda pela memória, resetar_visao clica antes do apply_camera, encostar_no_ponto com usar_mapa=False, correio/Teleport Stone/reviver do PCP
- [ ] Compra da BC e da HH por comando (07/12/2026): código pronto, clique de reserva; falta ver no log "Compra pela memória: ... -> comprado" nas duas


## Lua/ClientGate: caçada de funções e migração (30/11/2026)

Sondas só nas ignition (ociosas em Stone City), `--sem-pausa` para leitura; nada de chamada `ui*` com argumento adivinhado. `data/dev/SEGURAR_RECARGA` antes de commitar `.py`.

- [x] Índice estático das `ui*` por tela (bytecode do data.evp)
- [x] Espião Lua (envoltório que guarda argumentos reais) provado numa getter, com FPS antes/depois (sonda `escuta`)
- [x] Caçada: assinaturas reais de time, efeitos (buffs), pet, skill pelo espião
- [x] Catálogo novo em docs/LUA-DO-CLIENTE.md
- [x] Mapa de oportunidades (código do bot x funções)
- [x] Bolsa aberta pelo jogo (`deletador.inventario_esta_aberto`): Lua x ícone 5 de 5 na conta16
- [ ] Guild Token em recarga pelo jogo (`retorno_a_cidade._token_em_recarga`): leitura provada em 5 contas; falta ver no log um retorno real com o token em recarga (linha "O Guild Token ainda está recarregando")
- [x] Contas íntegras no fim (estado: PIDs iguais, vivas): 11/11 em 30/11 23:55

### Próximas migrações para o Lua (roadmap da caçada de 30/11/2026)

Assinatura a escutar com `sonda escuta` antes de usar; função que AGE só pela função da tela ou com argumento escutado.

- [ ] Tecla -> skill: escutar `uiShortcutGetData` (barra de atalhos) para saber o índice da skill de cada tecla; com ele, `uiSkill_GetMySkillMaskValue` substitui o relógio local da skill de velocidade (`bot/velocidade.py`, 6 min) e a "cura que não subiu a vida" (`bot/combate.py`, ~3500)
- [ ] Reviver pela tela da morte: escutar `frm_dead_ex` (`uiUserCanRevive`, `uiGetCanReviveTimeLeft`, `uiUserReviveWithItem`) numa morte real; hoje é imagem+clique (`core/caixas_do_reviver.py`, `bot/morte.py`)
- [ ] Diálogo de NPC aberto por `frmDialogerEx:getVisible()` (`core/janelas_da_ui.visivel_pelo_jogo`) no lugar da imagem (`bot/ui_do_jogo.dialogo_esta_aberto`); medir ao lado antes, como a `medicao_do_dialogo`
- [ ] Janelas na frente do clique por `getVisible` de uma lista de `frm*` (`core/janelas_abertas.py`), em vez do X por template
- [ ] Usar o Guild Token/Return Charm por `uiItemReleaseItem` (sem tecla: some o "tecla errada"); medir o salto FORA de cave antes
- [ ] Pet: `uiUserGetCurrentCombatPetInfo`/`uiPet_GetMyCurrentCombatPetPetDataInfo` para vida/felicidade do pet (APP `feed_pet`, `garantir_pet`)
- [ ] Companheiros: `uiTeamGetMemberInfo(i)` (vida/mana/nível/buffs) e `uiWorldMap_GetSelfTeamOtherPlayerInfo` (posição) para contas de fora do bot no time


## A Fada livre — ecossistema novo da Fairy (01/12/2026)

Grilling de duas rodadas (Q1-Q14), decisões em `docs/decisoes/fada-livre.md`. Sem Fairy liberada: o teste ao vivo fica para depois.

- [x] Configuração `settings.fada_livre` (`core/opcoes_da_fada_livre.py`), função exclusiva em `BotConfig`
- [x] Leitura completa do painel do time (`core/time_pelo_jogo.membros_do_time`), medida ao vivo (80 de 80)
- [x] Laço `bot/fada_livre/` (cura, Cure Spell no mesmo alvo, reviver 3x/20 s, mana, batalha, andar até o aliado) e despacho no supervisor
- [x] A própria morte: `CicloDaMorte(livre=True)`, volta ao lugar da morte, sem parar por mortes
- [x] Aba "Fada" na tela (só `e_fairy`), pt/en/es, validada no preview do Vivaldi
- [ ] Teste ao vivo com uma Fairy: alcances (`ALCANCE_DA_CURA`, `ALCANCE_DO_REVIVER`), andar até o aliado, reviver de quem não é do bot, volta ao lugar da morte (lista em `docs/decisoes/fada-livre.md`)
- [ ] O mesmo ecossistema para os damages (pedido do usuário, depois da Fada)

## Lua/ClientGate no lugar de imagem, clique e espera (07/12/2026)

Um item por vez, um commit por item. Ordem do usuário.

- [x] Loot do boss na BC igual ao da HH (`core/loot_do_boss`).
- [ ] Loot na BC conferido ao vivo (log `BC loot pela memória`).
- [ ] 1. Diálogo de NPC aberto: a memória decide (`dialogo_pela_memoria.aberto`), imagem de reserva. Falta conferir ao vivo.
- [ ] 2. Reviver pela tela da morte (antes: escutar uma morte real).
- [ ] 3. Guild Token e Return Charm sem tecla: pelo jogo, tecla de reserva (`retorno_a_cidade`). O comando do token foi provado ao vivo (11/12, conta02); falta ver o fluxo do bot no log e o Return Charm.
- [ ] 4. Skill por tecla; vida e felicidade do pet; vida e posição de companheiro de fora do bot.
  Vida do companheiro já sai pelo jogo (`core/time_pelo_jogo`); posição fora de cave por
  `uiWorldMap_GetSelfTeamOtherPlayerInfo`. Pet: a escuta de 11/12/2026 não achou getter que
  responda (`docs/LUA-DO-CLIENTE.md`). Skill sem tecla: ligada (`core/hotbar.usar_pelo_jogo`, BC/HH/PCP/Hollow/Livre; a macro do APP segue na tecla); falta ver no jogo a rotação inteira.
- [ ] Depois: leituras (personagem, alvo, entidades, mapa grande), compra de poção, janelas na frente do clique, deletador do APP (raridade), PCP, painel do time e "Connection interrupted", telas de login, esperas fixas.

## Áreas defasadas e WBOT (12/12/2026)

Levantamento aprovado pelo usuário; seguir em ordem, um commit por item, sem parar.
T7 (`teste_venda`, `amostragem_de_cliques`, `teste_do_cursor`) ficam: o usuário não decidiu.

- [ ] D1. `pacote_de_coragem`: bolsa aberta pelo Lua, não `bag_open` (commit `9dfc113e`). Falta ver no log a linha "já está aberto"/sem o aviso às cegas.
- [x] D2. NÃO APLICADO: a fase dos guardas não rodou nenhuma vez em 702 MB de log (`matar_guardas` desligado); sem medição do portão de nome, o `cemetery_guard.png` fica.
- [x] D2b. Guardas reabertos (usuário desligou a ida direta ao boss, 13/12). A mira ficava na própria conta e nenhum TAB saía; F1+TAB na abertura + `AlvoParado(so_a_mira_em_mim)` (`98340303`). Log conta01 01:25:28: reancorou, Gun Witch morreu, TAB, Cemetery Guard pela memória, ESC, fase em 14 s (antes 41 s).
- [x] D2c. Medição `MEDIÇÃO/GUARDA` (`0daeb03a`): 3 runs, a tela nunca viu o guarda antes da memória; `OLHAR_O_CEMETERY_GUARD_NA_TELA = False` (pedido do usuário, 13/12).
- [ ] D3. `team.py`: a segunda via é `uiTeamHaveTeam` (commit `644d7755`). Falta ver no log "Sem leitura de time na memória; o jogo diz".
- [x] T1. `diagnostico_do_link` saiu (`30b706a1`); T3 `recorte_do_time` saiu (`5af6b169`).
- [x] T4. `TESTE_DE_CADENCIA` saiu, desligado e sem resultado (`a14f11b4`).
- [x] Inventário de `memoria-primeiro.md` revisto (`79122823`).
- [x] D4. Hollow `conversa.dialogo_aberto` reusa `dialogo_pela_memoria.aberto` (`7047f4ab`; mesmo resultado, respeita o interruptor).
- [ ] D5. `ui_do_jogo.dialogo_esta_aberto` sem captura quando a memória responde (`49f1cb1e`). Só vale com `MEDIR_DIALOGO_PELA_MEMORIA = False`.
- [x] N2. Teclas do jogo × `config.json` pelo Lua, só aviso (`ab7ce1e9`, medido na conta13).
- [x] N3. `uiAreaGetNearNpcInfo` medido em Stone City, registrado (`LUA-DO-CLIENTE.md`); sem uso no bot.
- [x] N1. `uiInterfaceGetUserConfig("interface.<grupo>.<nome>")`, vários retornos (escuta com o usuário abrindo Sistema -> Interface, 13/12). Em docs/LUA-DO-CLIENTE.md.
- [x] W1. Skill pela barra já ligada (`core/hotbar.usar_pelo_jogo`); A2 registrada em `REGRAS-DO-JOGO.md` como [WBOT, não medido].
- [x] W2/W3. NÃO APLICADOS: a barreira já lê a memória de cada membro (mesmo processo) e a distância ao alvo sai das duas posições da memória.
- [x] W4a. Deletador aprende modelo -> TableId (+ nome do jogo) de cada casamento da imagem (`data/lixo_por_tabela.json`) e lista pelo jogo (`LIXO/JOGO`). Bateu com a imagem na conta02 02:26:04 (Tao Symbol 66).
- [x] W4b. Item evoluído (nível > 1, +N, encanto, gema) ou travado nunca é apagado, imagem e jogo (`0d4c91f8`); conferido pela leitura na WizzOfBlazes e na conta02.
- [x] W4c. Janela de itens mostra o nome do jogo (`2cdaa8f6`), validada no preview.
- [x] W4d. `APAGAR_PELO_JOGO` ligado (`1a943db4`). conta02 02:51:11: 2 Purple Cowry (TableId 75) apagados pelo jogo, cada um sumiu da bolsa em ~0,3 s. Defeito do acento no Lua (02:26-02:42) corrigido em `36c78917`.
- [ ] W4e. Ícone do `data.evp` (`.dds`) na janela: não feito (sem leitor DDS; a miniatura segue a imagem recortada).
- [x] W5. Vigia de queda sem foto: conexão TCP fechada (`64440960`). Corte na conta15 03:15:02.784, decreto 03:15:03.671 (0,89 s; pela tela era 1,8 s, pior caso 6 s).
  13/12 01:20:39: conexão da conta15 cortada pelo PID (`SetTcpEntry` DELETE_TCB, 1 conexão para :9099). A vigia viu a caixa pela imagem em 0,3 s, fechou só o PID 3840 e relogou (fila 201). A caixa sumiu com o cliente antes de dar para ler pelo Lua; ideia a amadurecer: queda = o `client.exe` sem conexão ESTABLISHED para a porta do jogo.

## Porta da cave: testes A, B e C (14/12/2026)

Autorizados pelo usuário em 14/12/2026. Fatos e medições: `docs/REGRAS-DO-JOGO.md` (instância e time) e `docs/decisoes/hh.md` (14/12 tarde).

- [x] B. Porteiro: conta02 (xAther) como reset da conta01 na BC. Ganha a vaga sozinha e espera dentro; a conta01 entra pelo time sem disputa. Medido 14/12 19:20-19:27: a conta01 entra ~1 s depois do aceite, mas o chefe não estava no covil nos 2 ciclos ("Covil sem boss"); a run normal seguinte o achou. Não rende run. Teste manual do usuário (21:17-21:31): com o time de pé o chefe está lá, mas a porteira fica presa no time; descartada pelo usuário (exigiria 4 contas para uma). `docs/decisoes/hh.md` (14/12 noite).
- [ ] A. Volta no mesmo time: time de pé a run inteira, saída, 70-90 s fora sem refazer o time, novo pedido. Entra sem disputa? Chefe vivo? PARADO: depende da resposta do usuário sobre o chefe na instância (resultado do B).
- [x] C1. Código do A/B por disputa (N=1 x N=8), interruptor no topo do módulo, braço no log. `1ad0cb82`; ao vivo 14/12 18:47: "BC entrada/AB: braço N=1" no log de dev.
- [x] C2. Encerrado antes da meta de ~250 entradas por braço por decisão do usuário: 120 entradas no N=8 e 104 no N=1. `docs/decisoes/hh.md` (15/12/2026).
- [x] C3. Análise do A/B: N=8 deu mais entradas por hora pedindo; decisão do usuário: fixar N=8. `docs/decisoes/hh.md` (15/12/2026).
- [x] F1. Teste de FPS na porta: 60 fps em disputas alternadas, só BC/HH, volta a 30 ao entrar. `dd5ad05c`/`e7a4fa68`; ao vivo 14/12 22:19 (subi 16 ms, 62 pedidos/s, voltei 33 ms).
- [x] F2. Encerrado por decisão do usuário: a análise marginal 30/60 não mostrou benefício; a análise planejada em quatro células (fps x N) não foi executada. `docs/decisoes/hh.md` (15/12/2026).
- [x] F3. Validar no jogo que o horário de 30 FPS sobe temporariamente para 60 nos dois planos durante as tentativas, só com `fps_60` ligado, e ambos voltam aos alvos configurados após 1 s sem pedidos. Validado na porta da BC em 16/12/2026: quadro e fundo foram a 16 ms nas tentativas e voltaram a 33 ms; resultados e limites em docs/decisoes/fps-do-cliente.md.
- [x] R. Restauração: conta02 de volta à HH e reset da conta01 = Igni002, conferidos no `config.json` e no log. 19:34: `reabrir --funcao conta02=hh`, clientes intactos, `hh_farm` True, conta02 disputando a HH em time; conta01 em time com a Igni002; `SEGURAR_RECARGA` apagado.

## CWC: função nova (14-15/12/2026)

Decisões do usuário: depois do último chefe **para dentro**; faz a viagem desde
Stone City; papéis: fada (cura, distância segura) e dano, com kite opcional ou
"ficar longe sentado sem atacar" (melee fraco); escrever tudo e testar na
próxima CWC; o selo na lista de contas só aparece com a função completa. Marca
BlazesBot: nossas peças, nossos logs (PT + en/es), sem duplicar código.

Fonte das rotas e NPCs: FaustoBot v2 (`CwcBot.cs`, `caves.json`), cruzada com a
gravação em `logs/gravacao_cave/cwc/`. Plano:

- [ ] Promover andar, conversa com NPC, time, combate de cave e progresso de
  `bot/hollow` e `bot/hh` para `bot/` (um commit por peça, Hollow igual)
- [ ] Testes do portão e suíte verdes depois das promoções
- [x] `bot/cwc/`: mapa, rotina, viagem, salas, guardiões, papéis
- [x] Fiação: config, contexto, supervisor, gerente, ponte web
- [x] Tela: aba de configuração, i18n, tutorial, build e preview
- [x] Selo "CWC" na lista de contas (por último)
- [x] Revisão do diff inteiro contra a especificação
- [x] Documentos: decisão, invariantes, regras do jogo, roteiro de teste
- [x] Ao vivo: comandos de entrada, Floating Soul e as 5 salas (ida e volta)
- [ ] Ao vivo: rodada completa pela função, com parada no fim
- [ ] Ao vivo: reconferir o Hollow
- [x] Time em Dice e toda conta rola o dado (código)
- [ ] Ao vivo: rolar um item de verdade
- [x] Fada só cura / dano / híbrido (código, tela e preview)
- [ ] Ao vivo: a Fada nos três modos; achar por que a klmjm (Bob) ficou parada
- [ ] Time com pessoas fora do bot: não travar esperando por elas; a fada cura todo o time
- [ ] Último chefe: guardião já morto por outro → voltar e ir para o próximo

### Onde parou (19/12/2026)

Primeira rodada ao vivo feita e corrigida; o que falta provar está em
`docs/decisoes/cwc.md`, "Primeira rodada ao vivo". Roteiro: `docs/TESTING.md`,
"CWC ao vivo".

### Ajustes de 22/12/2026 (código pronto, falta a rodada ao vivo)

- [x] "segue" nas contas do time; cura e ataque só a pé; barra própria da Fada (50%)
- [x] Ordem limpar, recuperar, chefe; sala 1 em (84,67)/(78,74); golens; mana 40 s
- [x] Distância de 6 do chefe; chefe ferido que some = morto; "ficar longe" por último
- [x] Quest 2602 pega em Stone City (sem entregar)
- [ ] Provar tudo no log de uma CWC inteira, com a Fada no time
- [x] Caminho até o 3º chefe desenhado ao vivo pelo usuário; rota `salaTres` trocada
- [ ] Provar ao vivo: rota nova, limpeza em (423,417) e a puxada dos 3 Pupa de (393,449)
- [ ] Provar ao vivo: mana a 50% depois do chefe, postos da Fada, guardião de longe

## Fada dano se cura no APP (21/12/2026)

- [x] Fairy rodando a macro se cura com a skill (`bot/app/fada_dano.py`, portão verde)
- [x] Provar ao vivo na conta03 (22/12): volta ao spot, "curada em 91%/92%", macro segue
- [ ] Provar ao vivo a cura no crítico em batalha (40%): não aconteceu na janela observada
