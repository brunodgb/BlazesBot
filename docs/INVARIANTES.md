# INVARIANTES por área — o que não pode ser violado

> **Saiu do `CLAUDE.md` em 27/08/2026**, pela regra de governança do usuário: o
> `CLAUDE.md` guarda skills, arquitetura global e regras técnicas críticas; regra
> de ÁREA mora aqui. O conteúdo abaixo é **verbatim** — nada foi reescrito nem
> resumido na mudança.
>
> **LEIA A SEÇÃO DA ÁREA ANTES DE MEXER NELA.** Cada item é o que não pode ser
> violado. A especificação técnica está em `docs/REGRAS.md`; o **porquê medido**,
> em `docs/decisoes/<area>.md` — e é lá que mora a alternativa que já reprovou.

---
## Injeção de teclado — `docs/decisoes/sistema.md`

> A regra permanente ("nenhuma mensagem sai para uma janela que não é o jogo")
> está no `CLAUDE.md`. Aqui está o que ela exige na prática.

- **`WM_KEYUP` SE MANDA COM `lParam` MONTADO, NUNCA COM ZERO.** Os bits 30
  (estado anterior) e 31 (transição) têm de valer 1, e o scan code sai de
  `MapVirtualKey(vk, 0)` — nunca de literal, porque o scan é físico e muda com o
  layout. Com `lParam = 0` a mensagem se contradiz e o cliente descarta: era por
  isso que o SHIFT segurado no navegador contaminava o jogo em segundo plano
  (11/09/2026). A fórmula mora em `core/teclado_win32.lparam_de_keyup`.
- **MAS ISSO SÓ ALCANÇA `GetKeyState`.** Mensagem sintética não toca
  `GetAsyncKeyState` nem RawInput, que leem o hardware. Nenhuma toca. Quem
  prometer isolamento total por mensagem está errado.
- **`_enviar_tecla` ACEITA `lparam`, COM PADRÃO ZERO.** Zero está certo para
  `WM_KEYDOWN` e `WM_CHAR`; só o KEYUP precisa do registro montado, e quem
  precisa passa.
- **IDENTIDADE SE PROVA, NÃO SE SUPÕE.** O pino da janela só fecha com uma
  leitura POSITIVA de `client.exe`. "Não consegui ler o processo" **bloqueia** ao
  estabelecer o pino — nunca houve prova. Custou 918 caracteres digitados no
  Bloco de Notas do usuário em 09/09/2026.
- **MAS "NÃO SEI" NÃO REVOGA PINO JÁ CONFIRMADO.** Um `AccessDenied` passageiro
  não pode trocar um defeito raro (tecla na janela errada) por um permanente
  (bot mudo). As duas metades são travadas por teste.
- **TETO DE `LIMITE_DE_CARACTERES` (50) POR INJEÇÃO, e ele RECUSA por exceção.**
  Truncar mandaria 50 caracteres de lixo e esconderia o defeito. Nada que este
  bot digita passa de ~20 caracteres.
- **TETO DE `LIMITE_DE_BACKSPACES` (64) NA LIMPEZA DE CAMPO**, e o BACKSPACE sai
  pelo NOME resolvido em `VK_CODES` (0x08), nunca por literal.
- **CARACTERE DE CONTROLE É RECUSADO.** Não existe em login, senha nem nick — é
  a assinatura de bytes crus de memória chegando como se fossem texto.
- **A JANELA É RECONFERIDA A CADA CARACTERE**, e a digitação PARA quando ela
  deixa de ser confiável. É o caso normal do relogin: o cliente cai com a senha
  sendo digitada.
- **MODIFICADORES SÃO SOLTOS ANTES DE CADA INJEÇÃO** (uma vez por texto, não por
  caractere): SHIFT grudado transforma o login inteiro em maiúsculas.
- **DIGITAÇÃO PARCIAL ABORTA O LOGIN.** Login pela metade não é login: é
  tentativa queimada no servidor, e tentativa queimada é o caminho para a conta
  bloqueada.
- **O LOG NUNCA MOSTRA O TEXTO** — só o rótulo (`login`/`senha`) e o tamanho.
  Senha em arquivo de log é senha vazada.
- Travado por `tests/test_injecao_de_texto_blindada.py` (18) e
  `tests/test_trava_da_janela.py`.

### Teclas de função do jogo — `docs/decisoes/sistema.md`, entrada de 14/12/2026

- **AS 8 TECLAS DE FUNÇÃO DO JOGO VÊM DO KEYS SETTING, NÃO DA TELA.** Sentar
  (`sit`), Selecionar a si mesmo (`self_target`), Seguir (`follow`), Próximo alvo
  (`next_target`), Inventário (`inventory`), Lista de amigos (`friend_list`),
  Página 1 da barra (`hotbar_page_1`) e Esconder jogadores (`hide_players`) são
  lidas pelo Lua do jogo em `core/teclas_do_jogo.sincronizar`, a cada chegada ao
  mundo (login e relogin), e passam a valer em `KeyBinds`. A aba Teclas do editor
  não as mostra. **A tela e a ponte NÃO as gravam:** gravar `''` por cima apagaria
  a leitura. Travado por
  `tests/test_teclas_nas_interfaces.py::test_teclas_do_jogo_nao_vem_da_tela`.
- **Nenhuma delas é obrigatória no `KeyBinds.validate`** (Próximo alvo,
  Inventário e Lista de amigos são checadas só quanto a nome de tecla válido).
  Vazio = a função não tem tecla simples no jogo.
- **O BOT SÓ TIRA TECLA DE `ChangePkMode()` E DE `MainShortcutPage(2)`/`(3)`**
  (`SEM_TECLA`), nos dois espaços de tecla. **Nunca da página 1**, e só grava
  (`uiHotkeySave`) se mudou algo. Interruptor `AJUSTAR_O_JOGO`.
- **TECLA COM SHIFT, CTRL OU ALT NÃO SAI POR `PostMessage`.** O jogo lê o
  modificador do teclado real. Função que só tem combinação no jogo, ou tecla
  fora de `VK_CODES`, fica sem tecla no bot e o log avisa. A exceção é a página 1
  da barra: sem tecla simples, vai pelos dois cliques no botão de subir.
- **RELEITURA SEM RELOGIN, EM PONTO QUE O CICLO JÁ ATRAVESSA** (14/12/2026):
  na passagem de dentro para fora da cave (`bot/rotina_de_cave.py`: BC, HH,
  Hollow, PCP) e na limpeza da bolsa do APP
  (`chegada_ao_mundo.limpeza_que_rele_as_teclas`). **Sem botão na tela, sem
  relógio, nunca dentro do laço de combate.** Uma função só para os três
  chamadores: `core/teclas_do_jogo.atualizar` (não duplicar). APP sem limpeza
  e conta parada só releem no relogin.
- **NINGUÉM GUARDA ESSAS TECLAS NUMA VARIÁVEL OU CLOSURE:** lê `keys.<campo>` na
  hora do uso, senão a releitura não chega lá.
- **TECLA QUE MUDOU NO JOGO VAI PARA O CONFIG NA HORA** (`config.save()` em
  `teclas_do_jogo.atualizar`): é a reserva se a próxima leitura falhar.
  O esconder jogadores é preso no começo da sessão com a tecla do config; se a do
  jogo é outra, a nova é presa também e a antiga fica presa até o próximo relogin.
- **Próximo alvo vazio no jogo = o bot não tem TAB**: `press("")` não faz nada,
  e o TAB pelo Lua também fica desligado. O log avisa; o conserto é pôr a tecla
  no Keys Setting.
- **A PÁGINA DA BARRA É LIDA ANTES DE AGIR** (`core/hotbar.pagina_pelo_jogo`,
  interruptor `PAGINA_PELO_JOGO`): já na página 1, não clica nem aperta nada.
  Sem leitura, age como sempre. Medida nas três páginas (14/12/2026).

---
## Login e relogin — `docs/decisoes/login-e-relogin.md`

> É o ecossistema BASE: **todo** ecossistema, presente e futuro, obedece.

- **A QUEDA É PERCEBIDA POR UMA THREAD QUE NÃO É A DO BOT.** O vigia global
  (`bot/sentinela.py`) acorda a cada `CADENCIA_DO_VIGIA` (6 s) e pergunta pelas
  contas todas. Vigia dentro do laço do bot **não funciona**: `SendMessageW`
  síncrono contra janela travada bloqueia a thread que enviou, para sempre — e a
  conferência estava sempre na linha seguinte.
- **O TETO É 20 SEGUNDOS**, da queda até o `TerminateProcess`, em qualquer
  ecossistema (BC, HH, APP) e **também com a conta ociosa ou no backoff**.
  `confirmações × cadência ≤ 20 s` é conta, não estimativa: travamento 3×6 s =
  18 s; janela sumida 2×6 s; processo e aviso na tela matam na primeira volta.
  **Exceção (usuário, 22/12/2026): com 1 a 3 contas travadas juntas, a janela
  travada espera até 60 s** (10×6 s); com 4 ou mais valem os 18 s.
  Travado por `test_vigia_global` (removido em 06/10/2026).
- **CONEXÃO FECHADA É QUEDA, SEM IMAGEM** (13/12/2026). Cliente em sessão que
  já foi visto conectado e fica sem nenhuma conexão TCP estabelecida por duas
  leituras seguidas (`CADENCIA_DA_CONEXAO` 0,5 s) cai em até 1 s
  (`QUEDA_PELA_CONEXAO`, `core/conexao_do_cliente.py`). Cabo puxado não aparece
  assim (a linha fica ESTABLISHED), então o aviso na tela continua de reserva.
- **DURANTE O LOGIN O VIGIA SÓ RECONHECE FATO DO SISTEMA OPERACIONAL** —
  processo sumido e janela sumida. **Aviso na tela e travamento ficam
  suspensos** enquanto `login.run()` está no comando (`_login_em_curso`, virado
  no mesmo ponto em que o backoff zera). Motivo medido: o template do vigia é UM
  só, `state_conn_prefix.png`, que casa com a palavra "Connection" — e as telas
  de login têm uma FAMÍLIA de caixas que começam com ela, desenhadas no MESMO
  centro (`"Connection failed"` = 0.835, `"Connecting to the server"` = 0.787,
  medidos em `login_states.py`). O `LoginDetector` convive com isso porque tem
  **escada ordenada** e deixa o genérico opinar por último; o vigia usa o
  genérico sozinho. O limiar 0.92 foi medido contra população **em jogo** —
  usá-lo fora dela é o que o projeto proíbe. Custou um laço de relogin a cada
  19 s em 09/09/2026. Agravante do travamento: a **fila de login** passa de três
  horas e não há medição de como o cliente bombeia mensagens nela.
- **USE `Detection.passou_das_telas_iniciais`, NUNCA `connected` SOZINHO.**
  `connected` é só "o servidor está no título", e o cliente o põe lá quando a
  LINHA É ESCOLHIDA. Em 23/09/2026 isso prendeu duas contas oscilando entre
  `SERVER` e `ENTERING` 4× por segundo (2014 mudanças de fase numa conta), sem
  nunca chamar `_do_server` — logo sem nunca ver que o servidor estava Offline.
  A tela é a testemunha que falta.
- **`connected` NÃO QUER DIZER QUE PASSOU DA LISTA.** É só o servidor no
  título, e o cliente o põe lá quando a LINHA É ESCOLHIDA. Desligar o relógio
  das telas iniciais por causa dele tirava o último prazo de uma conta parada na
  lista — o "nem para frente nem para trás" de 22/09/2026. O relógio só desliga
  fora da `SERVER_LIST`.
- **O STATUS "Offline" É LIDO NA LINHA ESCOLHIDA, NUNCA NA TELA INTEIRA.** Quase
  sempre há algum servidor offline na lista; olhar a tela toda derrubaria a
  conta pelo status alheio. Limiar 0.85, medido no print 1:1 de 22/09/2026:
  Offline 1.000 × Online 0.713, margem +0.287. Mora em
  `LoginStateDetector.servidor_offline` — leitura de tela é do detector, não da
  sequência de login.
- **O TETO DO BACKOFF É 120 s** (`relogin_backoff_cap`), desde 22/09/2026: a
  escada 1,2,4…120 só cresce em falhas CONSECUTIVAS e zera quando um login
  conclui. Não foi removido porque cliente que abre quebrado faria o bot
  relançar em laço fechado, e cada tentativa recusada é registrada no servidor
  — o mesmo dano de `MAX_CREDENTIAL_ERRORS`. O valor é **persistido no
  `config.json`**: mudar só o default do código não muda instalação existente.
- **SERVIDOR FORA DO AR: TENTA PARA SEMPRE, A CADA 30 s.** Sem a espera o laço
  deu **854 idas à lista em 9 minutos** (uma volta completa de login a cada
  ~1,5 s, por conta) — inútil e caminho para a conta bloqueada. E a espera
  **renova o relógio das telas iniciais**: ela é progresso, não travamento, e
  sem isso o `PRE_SERVER_TIMEOUT` matava o ciclo que estava fazendo a coisa
  certa, jogando a conta num backoff de 300 s de silêncio — que foi lido como
  "o bot parou" em 22/09/2026.
- **UMA CAPTURA POR DECISÃO: use o `Detection.frame` do laço.** A segunda
  captura pode falhar sozinha — está escrito em `login_states.py` desde o
  travamento da seleção de personagem, e foi repetido em 23/09/2026 no
  `_do_server`: com o quadro nulo o bot cancelou 560 vezes com o servidor na
  tela. Capturar de novo só quando a tela MUDOU (depois de um clique).
- **"NÃO ACHEI" SÓ VALE SE DEU PARA OLHAR.** Sem quadro é "não sei", e não sei
  nunca cancela um login. Mesma regra do pino do `Input`.
- **RENDERIZAÇÃO NÃO ACOMPANHOU A JANELA: UMA REABERTURA FRIA, SÓ ANTES DAS
  CREDENCIAIS.** Em área cliente 1024x768, a âncora de login é aguardada por até
  5 s. Sem âncora ou confirmação visual do campo, o login não envia a senha nem
  confirma o formulário; o supervisor pode encerrar uma vez o PID daquela
  conta para recriar o estado gráfico. O limite é uma tentativa de recuperação
  por sequência de falha e zera quando o login conclui. Outras janelas e o modo
  de vídeo do monitor não são alterados.
- **O LOGIN SÓ COMEÇA DEPOIS DO "LOADING...", E CLIENTE CARREGANDO NÃO SE
  TROCA.** Quem diz é o TÍTULO: 'Game' carregando, 'Talisman Online | ver.XXXX'
  na tela de login (`_esperar_o_jogo_carregar`, para todo cliente não logado).
  Em 'Game' o pino ACEITA a janela e o bot espera; só passados 5 min do
  nascimento do processo (`TETO_DO_CARREGAMENTO_DO_JOGO`, valor do usuário —
  PC fraco demora) ele fecha o cliente e abre outro. Sem isso, em PC lento a
  âncora de 5 s acima confundia carregamento com renderização velha e matava
  o cliente em laço. Porquê: `docs/decisoes/login-e-relogin.md`, 06/10/2026.
- **SELEÇÃO DE PERSONAGEM: ENTRA NA CHEGADA, DEPOIS RESPEITA A CADÊNCIA.** Só a
  primeira vista da seleção dispensa `ENTER_RETRY_SECONDS`; zerar a cada volta
  clicava na plaquinha por cima da entrada em PC lento (07/10/2026).
- **CLIQUE DENTRO DE JANELA DO JOGO É RELATIVO À JANELA ACHADA NA TELA.**
  Toda janela se arrasta e guarda a posição (usuário, 13/10/2026): link de
  diálogo pelo texto ou pela moldura, janela Buy/caixa do reviver/painel
  Surroundings pela âncora. Ponto fixo só sem captura.
- **IR AO RICH (BC) PRIMEIRO PELO CAMINHO DO JOGO** (`uiWorldMap_AutoWalk`,
  `bot/caminho_do_jogo.py`, 16/11/2026): montado antes; chegou a até
  `PERTO_O_BASTANTE` (10 u, o que o Surroundings já entrega) segue para o ajuste
  fino; não saiu, não andou ou parou longe, o painel Surroundings de sempre é a
  reserva. Interruptor `caminho_do_jogo.CAMINHO_DO_JOGO`.
- **PONTO DO MUNDO 3D É `Anchor.WORLD`; DISTÂNCIA NA CENA x `escala_do_mundo`.**
  A cena escala pela ALTURA da tela, a partir do centro; a interface não.
  Clique em NPC/chão, raio de anel e recorte de sprite da cena escalam com
  altura/768 (13/10/2026, medido de 0,55x a 1,21x).
- **ALTAR STONE, SAÍDA DA BC E RICH MAN: ESPIRAL E LINK PELA JANELA** (13/10/2026;
  o Rich desde 17/10/2026, interruptor `VARRER_O_VENDEDOR` — a HH fica fora).
  O clique direito varre em espiral (`halo.espiral`, x altura/768) e para no
  primeiro diálogo; o ponto que abriu vale para a janela. Ponto que fez o
  personagem SAIR do lugar é pulado na tentativa seguinte, até o diálogo abrir
  ou a espiral se esgotar (17/10/2026). O link (clique
  ESQUERDO, que anda) só sai achado pelo texto ou pela moldura do diálogo --
  nunca ponto fixo, porque o jogador move a janela.
- **UMA CONTA, UM CLIENTE: O DESCARTADO É FECHADO** (pedido do usuário,
  06/10/2026). Pino recusado com a identidade confirmada (hwnd existe, é do PID
  do pino, client.exe, de nenhuma outra conta) e sem personagem na memória ⇒
  o bot fecha esse PID antes de abrir outro (`_fechar_o_cliente_descartado`).
  Janela LOGADA nunca é fechada por aqui.
- **A CONTA SOZINHA NO SPOT É FECHADA DE PROPÓSITO** (pedido do usuário,
  26/11/2026 — a única exceção à "janela logada nunca é fechada"). Só no APP,
  só a conta do time que ficou sem companhia: sozinha com vida < 20%, ou
  sozinha há 240 s depois de ter estado acompanhada. Vale sempre para a Fada; para
  as outras, só com a opção do líder "derrubar quem ficar sozinho". Vira queda
  confirmada (`ctx.ultima_queda = ("sozinho", ...)`) e sai pelo `_encerrar_caido`,
  pelo PID dela — fechar "normal" o jogo não deixa. Reloga na hora como toda
  queda; quem cai sozinha de novo e de novo espera a escada
  (`sozinho.ESCADA_DO_RELOGIN`), que zera ao ficar acompanhada. **Nada espera
  por outra conta.** "Não sei" (posição ou vida ilegível) não derruba.
- **A JANELA DO JOGO NÃO É TOCADA; O BOT PENSA NA RESOLUÇÃO DO JOGO.** Numa
  tela que encolhe o cliente (1366x768 com um monitor só: 1024x749), o jogo
  ESTICA o quadro. A captura é ampliada para `[Graph] W x H` do `config.ini`
  dele (`core/resolucao.py`); o CLIQUE começa cru, em pixels do jogo, mas o
  jogo NEM SEMPRE lê o mouse assim: o Enter Game alterna cru/reduzido e o modo
  que ENTROU vale para todo clique daquela janela (`inputs._CLIQUE_REDUZIDO`,
  07/10/2026). Mínimo: 1024 de LARGURA. Porquê:
  `docs/decisoes/cliques-e-resolucao.md`, 06/10 e 07/10/2026.
- **JOGO ABAIXO DE 1024x720: O BOT AUMENTA SÓ A JANELA DELE, NA TELA DE LOGIN.**
  Cada dimensão sobe até o mínimo e nenhuma desce; acima de 1024x720 nada muda
  (720: menor altura com Sell/Cancel visíveis na janela Sell original, 13/10/2026).
  Nunca o monitor, nunca o `config.ini`, nunca antes de o jogo terminar de
  carregar (ele desfazia). O tamanho vai em degraus entre WM_ENTERSIZEMOVE e
  WM_EXITSIZEMOVE, sem ativar a janela nem mexer no cursor, e só se o `Input`
  conferir que é o jogo. O que não cabe na área útil do monitor fica no máximo
  possível. A decisão olha a RESOLUÇÃO DO JOGO, não o cliente: o notebook com
  o jogo em 1024x768 e cliente 1024x749 não é redimensionado. Se o jogo não
  redesenhar, vale a reabertura fria abaixo.
- **A LINHA DO SERVIDOR VEM DA TELA, NUNCA DO ÍNDICE NA LISTA ESTÁTICA.**
  `Coords.server_rows` tem cinco nomes e ordem fixa; três prints da mesma tela
  mostraram 4, 3 e 2 linhas, nenhum batendo com ela. `linha_do_servidor` acha o
  nome por template (limiar 0.80; medido: pior acerto 0.971 × melhor falso
  0.436, margem +0.534) e devolve a linha real. **Não achou o nome e sabe
  reconhecê-lo → o servidor não está listado → Cancel.** Sem recorte daquele
  nome, cai no índice estático — "não sei" não bloqueia.
- **UM RECORTE POR SERVIDOR, NÃO DOIS.** A linha tem dois estados (selecionada,
  fundo azul; e não), mas o estado de onde o recorte saiu não muda o resultado:
  margem +0.586 do selecionado contra +0.581 do não selecionado. Medido em cinco
  prints 1:1, com cada servidor nos dois estados.
- **REGIÃO DE BUSCA SE DIMENSIONA PELO QUE SE PROCURA, NÃO PELO ESPAÇO ONDE SE
  PROCURA.** A altura sai do RECORTE mais `FOLGA_EM_Y_DA_BUSCA`, nunca da altura
  da linha: 20 px de região para 17 de recorte deixam 4 posições, e 2 px de
  desvio da âncora consomem isso inteiro — em 23/09/2026 foi exatamente 1 pixel
  que fez o bot cancelar com o servidor na tela. Medido: folga 0 dá 5 erros de
  5; de 2 em diante, zero.
- **PARA EXTRAIR UM RECORTE, NÃO SE USA COORDENADA — acha-se o TEXTO.** A
  âncora (`título + deslocamento`) só vale quando a origem é a área de cliente;
  num print recortado ela aponta para o lugar errado. Em 23/09/2026 isso deu 18
  erros de 20 antes de eu trocar para projeção horizontal. Coordenada é para o
  bot CLICAR, não para a ferramenta recortar.
- **RECORTE DE NOME TEM LARGURA FIXA** (140 px, o centro ± 70), não ajustada ao
  texto: ajustado dava pior acerto 0.971, fixo dá 0.999. A busca é mais larga
  (± 80) para absorver o deslize da janela, medido em 3 px entre prints.
- **TEMPLATE NÃO SE TIRA DE IMAGEM REESCALADA OU JPEG.** Medido em 22/09/2026
  com um print do WhatsApp (0,735 da original): margem **−0.136** — o recorte
  reconhece a linha errada melhor que a certa.
- **TEXTO DO JOGO: UM MODELO POR APARÊNCIA DE FONTE, NUNCA BINARIZAR A TELA**
  (19/10/2026). Com a suavização de fonte do Windows desligada as letras têm
  OUTRA FORMA; binarizar (Otsu), desfocar ou endurecer encolhe a margem entre
  "está" e "não está" (Otsu: caixa do nick 0,197 → 0,055). Texto que decide
  algo ganha variante recortada de quadro REAL em `vision.VARIANTES_DE_FONTE`
  e é procurado por `TemplateLibrary.variantes(nome)`. Sem captura da outra
  aparência, grava o quadro da falha. Porquê: `docs/decisoes/sistema.md`.
- **NÃO BINARIZE PARA VENCER O REALCE AZUL.** `TM_CCOEFF_NORMED` normaliza o
  contraste: o mesmo template casa 1.000 no fundo preto e 0.971 no azul. Medido
  antes de escrever o código.
- **SEM PROVA DA LINHA, NÃO SE APERTA O Ok DA LISTA DE SERVIDORES.**
  `Coords.server_rows` é ESTÁTICA: some um servidor da tela e os índices
  deslocam, o clique cai em linha vazia e o Ok confirma o que já estava
  selecionado — em 22/09/2026 isso fez a conta ENTRAR EM OUTRO SERVIDOR.
  `find_highlighted_row` já avisava; o defeito era seguir com o Ok. Agora:
  realce certo → Ok; **olhei e está errado → Cancel**; sem captura → Ok (a
  reserva de sempre, porque "não sei" não bloqueia).
- **AVISO DESCONHECIDO NO LOGIN SE FECHA PELA MOLDURA, NÃO PELO TEXTO**
  (13/10/2026). `state_aviso_generico` é a faixa preta do título da caixa de
  mensagem, igual em todo aviso; `OFFSET_DO_BOTAO_DO_AVISO` (0, 173) cai no
  botão de baixo (Ok ou Cancel), medido em três avisos. Ordem em
  `_SIGNATURES`: **depois** de todo aviso conhecido e da FILA (o Cancel da
  fila joga fora horas), **antes** da lista e da tela de login (o aviso fica
  por cima delas). Template OPCIONAL: sem ele, só a rede some. O recorte de
  cada aviso fechado assim vai para `logs/avisos/`, para ganhar template
  próprio.
- **CAIXA TRATADA NÃO É LOGIN PARADO.** Toda tela de `TELAS_DE_AVISO` zera o
  relógio da tela de login (`LOGIN_SCREEN_MAX_SECONDS`) e renova o
  `PRE_SERVER_TIMEOUT`: é o servidor respondendo. Sem isso o vaivém login ↔
  caixa fechava a janela (Acquiring IP, 10 vezes em 12/10/2026).
- **O REALCE SE CONFERE EM CAPTURA NOVA, NUNCA NO QUADRO DE ANTES DO CLIQUE**
  (13/10/2026). Reaproveitar o quadro da chegada só enxergava a linha que a
  lista já trazia marcada: com outro servidor marcado, 3 "falhas" e Cancel em
  laço. Depois do clique a tela é PERGUNTADA (`TETO_DO_REALCE_DO_SERVIDOR` por
  clique, sem espera cega); se a linha certa já vem marcada na chegada, vai
  direto ao Ok, sem clique. Limite do usuário: **3 s da lista na tela até o
  Ok, mesmo em PC fraco** — medido pela linha "Escolha do servidor: ..." do log.
- **A LISTA DE SERVIDORES TEM SAÍDA, E É O CANCEL.** É o único ponto do login
  em que insistir não adianta e sair não acontece sozinho: servidor fora da
  lista, Offline ou reiniciando deixava a conta presa ali para sempre — o
  `LoginError` seco devolvia o supervisor à MESMA janela, e o Ok sem efeito
  fazia `_do_server` clicar em laço. Duas saídas, as duas pelo Cancel: servidor
  ausente da lista sai depois de quadros NOVOS por `TETO_DO_NOME_NA_LISTA`
  (um quadro só, na chegada, deu 60 Cancels em 13/10/2026); Ok que não tira da lista em
  `VOLTAS_NA_LISTA_DE_SERVIDORES` (3) voltas sai depois. O Cancel volta para a
  tela de login e o ciclo recomeça com a lista RELIDA. Medido em 22/09/2026: Ok
  em x=557, Cancel em x=669 (delta 112, mesmo y), botão de 57 px de largura.
  Travado por `test_saida_da_lista_de_servidores` (removido em 06/10/2026).
- **O LOGIN/RELOGIN NÃO SE INSTANCIA EM ECOSSISTEMA NENHUM — ELE RODA EM
  PARALELO** (diretriz do usuário, 11/09/2026). O vigia é uma **thread própria**,
  registrada UMA vez no `run()` do supervisor, que recebe PEÇAS (o login e uma
  função que devolve `(pid, hwnd)`) e nunca um `BotContext`. Ecossistema novo
  recebe detecção, kill, Histórico e relogin **sem escrever uma linha** e sem
  chamar nada. O vigia não importa nada de `bc/`, `app/` nem `hh/` — travado por
  AST em `test_vigia_global` (removido em 06/10/2026).
- **O VIGIA LÊ A TELA** (`sentinela.OLHAR_A_TELA = True`). Desligá-lo travou três
  contas de APP/Fada em 11/09/2026, porque **o watchdog inline só existe no BC**
  — `ctx.watchdog` é injetado num lugar só (`bc/routine.py`), e quem não é BC sai
  por `return` na primeira linha de `check_watchdog`. A Fada é o caso extremo:
  não chama `ctx.tick()` e só percebe queda por `IsWindow` DEPOIS do laço, que a
  caixa na tela nunca deixa terminar. Os 48 falsos positivos que motivaram o
  desligamento aconteceram todos nas telas de login, e a suspensão de juízo
  durante o login já os cobre — é anterior ao interruptor.
- **O HISTÓRICO DE QUEDAS NÃO DEPENDE DE O ECOSSISTEMA TER ANOTADO.**
  `_registrar_queda` consulta o anúncio do vigia quando `ctx.ultima_queda` está
  vazio. É o funil do Histórico para todo ecossistema, presente e futuro.
- **RESÍDUO CONHECIDO:** a *saída* da thread do ecossistema ainda é cooperativa
  (o vigia mata, mas quem desiste do laço é o próprio ecossistema). Ver
  `docs/decisoes/login-e-relogin.md`.
- **QUATRO SINAIS, E O QUARTO É NOVO.** Processo sumido, janela sumida e aviso na
  tela continuam em `watchdog.avaliar_saude` — a UMA definição de queda, sem
  estado, que todo mundo chama. O **travamento** mora no vigia porque exige
  memória entre ciclos (`STRIKES_PARA_JANELA_TRAVADA`), e `avaliar_saude` não tem
  nem pode ter estado. Não são duas definições concorrentes: é um sinal a mais.
- **A SONDA DE TRAVAMENTO VEM ANTES DA CAPTURA.** `PrintWindow` manda `WM_PRINT`
  síncrono: fotografar janela travada penduraria a thread do vigia como pendura
  a do bot. Só se fotografa janela que acabou de responder a `WM_NULL`.
- **O VIGIA NÃO ENCOSTA NO QUE É DA THREAD DO BOT.** Nada de `ctx.memory` (o
  handle é fechado pelo dono), nada de `capture_window` (o pool de GDI é
  dicionário sem cadeado e `_release` o destrói) — use
  `core.vision.capture_window_isolado`. `TemplateLibrary` própria. O único estado
  que cruza a fronteira é o anúncio, sob cadeado.
- **ANUNCIAR ANTES DE MATAR, e a ordem não é trocável.** O kill desbloqueia a
  thread do bot na mesma hora; sem o anúncio já publicado, ela veria só "processo
  sumiu" e o Histórico de Quedas registraria o efeito no lugar da causa.
- **MATAR É PELA RAIZ.** `kill_client` é `TerminateProcess` direto, com
  `taskkill /F /T` de reserva. **Nada de `terminate()`, `ALT+F4` ou clique no X**:
  quem chega nessa função já não está ouvindo, e a cortesia custava 5 s de um
  orçamento de 20.
- **QUEM RELIGA CONTINUA SENDO O SUPERVISOR.** O vigia não sabe o que é login. A
  thread do bot lê o anúncio (`BotContext.check_watchdog`), levanta
  `Disconnected`, e o `run()` faz `_encerrar_caido` → backoff → nova sessão.
- **`Disconnected` DE LEITURA RUIM NÃO FECHA O JOGO** (27/09/2026,
  `_a_queda_esta_confirmada`). Seis pontos levantam `Disconnected` numa única
  leitura `None` da posição; antes os dois significados matavam o cliente. Agora
  o `run()` só chama `_encerrar_caido` com a queda **confirmada** — anotada pelo
  watchdog/vigia (`_registrar_queda` devolve se houve), ou processo/janela
  sumidos ou a caixa de conexão na avaliação de saúde daquele instante
  (`avaliar_saude`). Cliente vivo e sem aviso: `_teardown` (solta sem fechar) e
  a sessão seguinte readota a janela. "Não sei" não mata.
- **O ANÚNCIO MORRE JUNTO COM O CONTROLE DA JANELA**, em `_release()` — o ponto
  por onde os CINCO caminhos de morte de sessão passam, e não em cada um deles.
  Apaga-se também sozinho quando a conta volta noutro PID. Anúncio esquecido de
  pé derruba a sessão NOVA no primeiro `tick` — relogin em laço, o defeito com o
  sinal invertido. **Foi por faltar isso que a queda tratada pelo LOGIN
  (`ClientClosed`) deixava o anúncio vivo.**
- **NENHUMA CONFERÊNCIA DE QUEDA DENTRO DE `_sleep_interruptible`.** As quatro
  chamadas de backoff do `run()` estão dentro de blocos `except`, e exceção
  levantada ali não é pega pelos `except` do mesmo `try`: sobe para o
  `except BaseException` de baixo e **ENCERRA a thread da conta**. Aconteceu em
  09/09/2026, 00:56. E não há o que ganhar ali: durante o backoff a conta não
  tem cliente (`_release` zerou pid e hwnd), então o único anúncio possível é o
  velho — e cortar o backoff é errado, ele existe para não martelar o servidor
  de login. A espera da conta ociosa é `ctx.tick()`, que consulta.
- **SAIR DA VIGILÂNCIA AO ENCERRAR** (`sentinela.esquecer`, no `finally` do
  `run`). Sem isso o vigia mata o cliente que o usuário acabou de assumir na mão.
- **A CONTA ENTRA NO VIGIA UMA VEZ POR EXECUÇÃO, não por sessão.** O tempo ruim é
  passado FORA de uma sessão: backoff, espera de login, conta ociosa.
- **O REPOUSO CUSTA 0% DE CPU** — `Event.wait`, nunca `time.sleep`. É a única
  thread que roda o tempo todo, com o bot ocioso ou não.
- Interruptor: `sentinela.MATAR_JANELA_TRAVADA` (critério do vigia para matar
  uma janela que o Windows ainda considera viva por travamento). A recuperação
  pré-credenciais de renderização é separada e restrita ao PID da conta.
- **LOGIN NO PERSONAGEM ERRADO NÃO GRAVA NADA E A CONTA FICA PARADA** (27/09/2026,
  `AccountSupervisor._aceitar_o_personagem_lido`). O login escolhe a plaquinha
  pela posição e não confere o realce; em 24/09 um relogin entrou em outro
  personagem da mesma conta, o nick errado foi gravado como o da conta e o APP
  gravou a base no lugar errado. Nick lido da memória diferente do salvo — no
  login completo E na janela adotada (pino ou título) —: não grava nick nem
  base, a janela fica com o nick DA CONTA (é por ele que a próxima execução a
  reconhece; com o outro no título o bot abriria um segundo cliente para uma
  conta já online), avisa com ERRO e o `_operate`
  mantém a conta online e parada (o watchdog segue valendo; a próxima sessão
  confere de novo). **Não mata o cliente** — só desconexão confirmada fecha o
  jogo. Conta sem nick salvo grava o que leu (é o primeiro login).
  Com o Lua lendo a tela de personagens, a troca de posição feita pelo usuário
  não cai aqui: o login atualiza o nick antes de entrar (item seguinte). A
  guarda continua valendo para a reserva por imagem e para a janela adotada.
- **O RELOGIN NÃO FOTOGRAFA A BASE DO APP** (27/09/2026,
  `_capturar_a_base_do_app`): só o arranque pedido pelo usuário (Iniciar, ou
  religar o APP). Ver `docs/decisoes/time-do-app.md`.
- **A TELA DE PERSONAGENS E A LISTA DE SERVIDORES VÃO PELO LUA, A IMAGEM É RESERVA** (07/12/2026,
  `core/login_pelo_lua.py`). `LER_A_SELECAO_PELO_LUA` anota no log (linha
  "Seleção pelo jogo: ...") os personagens, o selecionado, fila e PIN, ao lado
  do clique por imagem. `ENTRAR_PELO_LUA` (ligado, medido) seleciona o
  personagem da POSIÇÃO da conta (Left/Center/Right, `INDICE_DA_POSICAO`
  medido: Center 0, Right 1, Left 2), só com resposta inteira, relê logo antes
  do `uiCharEnterGame` e não entra com fila ou PIN. **A posição manda** (usuário,
  07/12/2026): se o personagem dela tem outro nome, o nick guardado passa a ser
  o dele ANTES de entrar (aviso no log; personagem bloqueado não troca). Falha
  de leitura ou plaquinha vazia cai na imagem; falha depois de tentar entrar não
  clica nesta volta (seria entrar duas vezes).
  Servidor (`SERVIDOR_PELO_LUA`): linha pelo nome EXATO e único no texto da
  lista, status "Online", `SetSelect` e RELEITURA do `getSelectLine` antes do
  Ok (por clique). Se o Lua mexeu na marcação e não confirmou, a imagem não
  pode usar o quadro de chegada: ele é de antes da troca.

---

- **O NOME DO ALVO VEM PRIMEIRO DO JOGO, EM TODOS OS ECOSSISTEMAS** (usuário,
  13/12/2026): `Memory.alvo_atual` pergunta por `uiUserGetTargetInfo` uma vez
  por alvo (`core/tab_pelo_jogo.nome_do_alvo`, interruptor
  `NOME_DO_ALVO_PELO_JOGO`), com a memória de reserva. E nos pontos de boss
  (HH, BC, PCP) alvo sem nome não é largado na hora (`sem_nome_na_hora=False`).

## O laço do APP — `docs/decisoes/cura-no-app.md`

- **LOOT DO BOSS NA BC = O DA HH** (usuário, 07/12/2026): as duas caves usam
  `core/loot_do_boss.catar_os_cadaveres` (corpo aberto pelo jogo; sem isso, ida
  ao cadáver e grade de cliques). Na BC a grade não para pela flag de combate.
  Nunca medido ao vivo na BC: a medição é o log `BC loot pela memória`.
- **A FADA DANO SE CURA COM A SKILL** (usuário, 21/12/2026): no APP, classe
  Fairy com "Cura"/"Cure Spell" e "Selecionar a si mesmo" nas teclas se cura
  até o "parar a cura": fora de batalha abaixo do "pedir cura", em batalha SÓ
  no crítico (metade dele, piso 20), antes de Fada do time, poção e sentar; com
  "travar posição" ligada, sempre volta ao spot antes de lançar (`bot/app/fada_dano.py`). Quem decide é a
  classe, não a opção "fada". No fim solta o alvo (ESC só com alvo). Falhou a
  skill, vale o caminho de sempre. Provado ao vivo fora de batalha (22/12); o
  crítico em batalha ainda não.
- **LOOT DO CHÃO NO APP** (usuário, 01/12/2026): com a flag da conta
  `usar_catador` ligada, `bot/loot_do_chao.py` abre pelo jogo todo corpo de
  mob perto (1 vez por corpo, 1 varredura por volta), depois da cura e da fada. Reusa
  `core/loot_pela_memoria`. Alcance e vida do corpo em mob comum NÃO medidos:
  a medição é o log `APP loot`.
- **AS BARRAS DE CURA APRENDEM SÓ COM A FADA OFFLINE** (usuário,
  15/11/2026): com a Fada do time online valem as cadastradas, à risca. Sem
  ela, `bot/barras_do_time.py` desconta 10 pontos das duas barras da
  `CuraDoApp` a cada 30 min sem morte no time (pisos 30/80) e zera na primeira
  morte. As barras da Fada (pedido e aviso) não passam por lá.
- **POÇÃO QUE ACABOU É LEMBRADA POR 30 MIN** (usuário, 15/11/2026): apertou
  e não sentou ⇒ `CuraDoApp` cura sentada direto por `MEMORIA_DA_POCAO_VAZIA`
  e só então tenta a poção de novo (antes: ~1 s perdido em cada cura).
- **SEM TECLA DE MONTARIA, O PERSONAGEM NÃO TEM MONTARIA** (usuário,
  15/11/2026): nenhuma conta APP dele tem, mas isso varia por conta e por
  usuário. Tecla vazia = não tentar montar nem esperar montaria (a volta ao
  spot já sai a pé, `retorno_ao_spot._montar_no_comeco`).
- **A REGENERAÇÃO DEPOIS DE REVIVER APRENDE POR CONTA** (usuário, 15/11/2026):
  o alvo de vida para sair (`bot/regeneracao_aprendida.py`) nunca passa do
  "parar a cura" da líder, o teto é de 30 s SENTADO O TEMPO TODO (usuário,
  16/11/2026; `TETO_DA_REGENERACAO_DO_APP`; o PCP segue com 60 s; o bot senta
  de novo se levantar e nunca levanta no fim), e morrer até
  `SOBREVIDA_QUE_PROVA` depois de voltar devolve o comportamento de antes.
  Porquê medido: `docs/decisoes/morte-no-app.md`, fim.
- **FUNÇÃO DESLIGADA PARA NA HORA** (usuário, 08/11/2026): desligar o APP (ou
  o líder, que derruba o time) para TODA ação da conta — macro, cura, Fada,
  morte, volta ao spot, montagem do time, bolsa. O sinal é UM só,
  `posicao_fixa.app_continua`; todo `BotContext` do APP o recebe em
  `parada_extra` (vira `FarmDesligado` em `raise_if_stopped`). Limpeza de
  `finally` (fechar mapa/bolsa) sai por `ctx.input.key` + `time.sleep`.
  Medido antes: 82 s no laço da poção, 54 s na volta pós-morte.
- **PERÍMETRO DE 12: PASSOU, RECOLHE** (09/09/2026). Personagem a mais de
  `app.raio_do_perimetro` do ponto (a LONJURA da aba APP, padrão `coleira_do_ponto.RAIO_DO_PERIMETRO` = 14; no time vale a do líder) ⇒ aborta ataque, macro e
  espera, ANDA de volta, aperta a tecla de limpeza e TABa. É a QUARTA versão da
  coleira; leia o topo de `core/coleira_do_ponto.py` antes de mexer.
- **QUEM CORTA, ANDA.** A 1ª versão media a mesma coisa e DELEGAVA a caminhada
  à trava de posição, que se recusa a andar em batalha — personagem parado
  apanhando, para sempre. O recolhimento anda EM BATALHA: é a exceção
  deliberada a `ANDAR_SO_FORA_DE_BATALHA`.
- **E SABE DESISTIR.** Três recolhimentos seguidos SEM PROGRESSO (parede no
  caminho) e o perímetro só MEDE por um minuto, deixando o bot lutar onde está.
  Sem isso, o corte a cada volta é o travamento permanente com outro nome.
  **Falha é não encurtar o caminho, não "não chegar a 1 unidade"** (16/10/2026):
  um clique limitado anda ~17,6 de um raio de 20, e a régua antiga deu 17
  desistências falsas em 77 recolhimentos.
- **TODO CLIQUE DE ANDAR É CONFERIDO E REPETIDO** (16/10/2026,
  `RECLICAR_A_CAMINHADA`). O jogo às vezes não obedece o clique no minimapa;
  distância subindo acima da melhor vista, ou sem melhorar por
  `SEGUNDOS_SEM_PROGRESSO`, ⇒ reclique da posição atual, até
  `RECLIQUES_POR_CAMINHADA`. Vale para a trava, o perímetro e a ida ao ponto da
  CURA (18/10). A trava para de reclicar se a batalha começar. O
  teto da trava passou de 2 s para `SEGUNDOS_PARA_CHEGAR` (teto, não gasto).
  Porquê medido em `docs/decisoes/coleira-do-ponto.md`.
- **O PERÍMETRO NÃO RECUSA ALVO.** Foi a recusa que matou a 2ª e a 3ª versões:
  cada recusa custa um TAB, e cada TAB afasta a seleção.
- **TRÊS PONTOS DETECTAM, UM AGE:** topo da volta, meio da macro e dentro da
  espera fatiada cortam; só o topo da volta caminha. Dois lugares andando
  seriam duas caminhadas concorrentes para o mesmo ponto.
- **EM BATALHA SEM ALVO E LEVANDO DANO, O BOT TABA NA HORA** (07/09/2026). O
  TAB só existia no ramo FORA de batalha: morto o mob, com outro batendo, a
  volta abortava na primeira linha e o personagem ficava apanhando parado. O
  reflexo pula pet, comida, caminhada e bolsa — com dano entrando, cada um
  desses é tempo apanhando.
- **QUEM ACUSA A AGRESSÃO É A VIDA CAINDO**, não a flag de combate
  (`core/vigia_da_vida.py`). A flag é um ESTADO e fica alta por motivos que não
  são dano; a vida caindo é um EVENTO. Só QUEDA conta (regeneração e cura
  sobem), a régua anda para os dois lados, e "não sei" não acusa nada.
- **TRÊS TRAVAS CONTRA O TAB INFINITO:** só se entra no reflexo SEM alvo vivo;
  o alvo adquirido CONSOME a marca; e há cadência (`ESPERA_SEM_ALVO`) entre
  dois TABs do reflexo — sem ela, um golpe por segundo viraria um TAB por
  segundo.
- **VIDA BAIXA EM BATALHA BEBE ONDE ESTÁ** (07/09/2026). Toda a cura ficava
  atrás de "saiu de batalha", e com quatro a oito mobs batendo essa flag não
  baixa: três personagens morreram vendo a vida cair de 35% a zero sem uma
  poção. O socorro NÃO anda e NÃO senta — andar arrasta mob, e quem mata quem
  está batendo é a macro. Uma poção por vez, na cadência.
- **A VIDA SE CONFERE DENTRO DA ESPERA DA LINHA**, não só entre as linhas. Uma
  rotação de macro chega a 21 s, e foi nesse buraco que um personagem foi de
  100% a zero.
- **TECLA SEM EFEITO TEM DESFECHO, NÃO SÓ AVISO** (`core/teclado_mudo.py`). Duas
  teclas independentes mudas com mob vivo por perto ⇒ ESC uma vez ⇒ relogin.
  É o SEGUNDO motivo para o bot derrubar a própria sessão, e a justificativa é a
  da primeira: conta que não recebe tecla produz o mesmo que conta deslogada, e
  a deslogada tem conserto automático. Uma tecla só NÃO acusa, e spot vazio
  nunca acusa. Porquê medido em `docs/decisoes/madrugada-07-09-2026.md`.
  **SÓ TECLA QUE SAIU DEPÕE** (08/11/2026): limpeza com a bolsa já aberta, nada
  escolhido ou tela cega devolve `teclado_mudo.SemTestemunho` e NÃO zera a
  segunda testemunha nem o ESC enviado.
  **CURSOR LÓGICO PARADO NO MINIMAPA CALA O TAB** (08/11/2026, causa medida dos
  TABs mudos): todo clique de andar (`right_click(..., andar=True)`) devolve o
  cursor a `coords.cursor_livre` (`inputs.TIRAR_O_CURSOR_DO_MINIMAPA`), fora das
  bolsas: no meio da tela o tooltip do slot escondia os package_courage. **SÓ o de andar**:
  a rajada de NPC também usa `repetir=False`, e o hover logo após o clique
  direito no NPC fez o diálogo parar de abrir (entrar/sair/venda/compra, 08/11/2026).

`bot/app/executor.py` + `cura.py`. **Todos os números moram lá**; a
especificação em `docs/REGRAS.md`.

### O LAÇO QUE RODA é o SIMPLES (`LACO_SIMPLES = True`, 26/08/2026)

Decisão do usuário depois de refinamentos que foram ficando piores:
*"vamos voltar ao simples — dá TAB, deixa rodar a macro até o final, só para no
meio se SAIR DE BATALHA; não verifica mais vida, não verifica mais nada"*.

```
FORA de batalha → pet → comida → voltar ao ponto → limpar bolsa → TAB único → linha 0 → macro
EM batalha       → roda a macro de novo, SEM TAB e SEM conferência
saiu de batalha  → corta a macro no meio, volta ao topo
vida < 30%       → a cura, entre voltas (inalterada)
```

- **ORDEM ESTRITA: TODO "fora de batalha" ANTES do TAB, o TAB por ÚLTIMO.** Pet,
  comida, trava de posição e limpeza da bolsa vêm PRIMEIRO; a aquisição de alvo
  é a ÚLTIMA coisa antes da linha 1 (a regra absoluta do Core Loop). A limpeza
  da bolsa passou do fim da volta para cá em 29/08/2026.
- **UM SÓ CAMINHO DÁ TAB, `_adquirir_alvo`** (29/08/2026). O relógio dos 4 s
  do time NÃO TABa mais em `rodar()` — só PEDE via `_tab_solicitado`, consumido
  pela volta. É IDEMPOTENTE (`_mesmo_alvo_verificado`): se já tenho o alvo VIVO
  confirmado, o TAB não sai de novo mesmo que o relógio e o portão peçam na mesma
  volta. Foi o fim do TAB duplo no modo "copiar".
- **O GUARD SE COMPÕE COM AS TRÊS TROCAS QUE VALEM:** alvo morto/sumiu libera o
  TAB; o mob do PENHASCO (`_inalcancavel_id`) não é protegido; e o contador
  `VOLTAS_SEM_BATALHA_PARA_TROCAR = 3` (alvo vivo travado) VENCE a idempotência.
- **O MOB QUE RESETA É TROCADO** (18/10/2026, usuário, visto ao vivo depois da
  volta ao spot; `core/alvo_que_reseta.py`): NO MÁXIMO 6 LINHAS (ou a macro
  inteira, se ela tiver menos) contra o mesmo alvo (mesmo `id`), com o hp da
  MEMÓRIA lido e sem baixar um ponto em relação à ÚLTIMA leitura (vida que sobe,
  regeneração, não zera) ⇒ troca de alvo (marcado para o TAB seguinte não o
  pegar). A régua roda no laço de PRODUÇÃO (`_uma_volta_simples`, depois de cada
  linha) e, EM BATALHA, o TAB do alvo largado sai no topo da volta seguinte —
  até 19/10 ela só existia no laço complexo, desligado por `LACO_SIMPLES`, e
  nunca disparou. A contagem ATRAVESSA AS VOLTAS (cura e aborto cortavam
  a volta antes do fim, 19/10) e só recomeça quando o alvo perde vida ou troca;
  batalha não é exigida (pega também o "Target is out of attack range"). Puxado longe da
  origem, o mob para de atacar e de tomar dano; o personagem segue em batalha
  por causa dos outros, então "4 linhas sem batalha" não o pegava. Sem leitura
  da vida ou com o id trocado, NÃO decide (a decisão de 01/09 continua valendo
  onde a vida não se lê). Interruptor `TROCAR_O_ALVO_QUE_NAO_PERDE_VIDA`.
- **SEM ALVO REAL A MACRO NÃO RODA — o veredito da aquisição é PROPAGADO**
  (30/08/2026). O vazamento fechado: `_conseguir_o_tab` engolia o `False` de
  `_garantir_alvo` e a macro disparava com `target_id == 0` (ou travado no
  cadáver). Agora ele PROPAGA: id não mudou nem está vivo ⇒ `_garantir_alvo`
  volta `False` ⇒ `_adquirir_alvo` volta `False` ⇒ a volta retorna ao Core Loop
  **antes da linha 1** — nenhuma skill sai no vazio. No caminho cego (sem
  leitura de memória) o contrato histórico permanece: TAB cego, macro roda.

- **NÃO LÊ O ALVO EM LUGAR NENHUM** — nem HP, nem id, nem nome, nem a barra. A
  única pergunta é *"estou em batalha?"*, da struct do PERSONAGEM, que nunca
  falhou em nenhuma medição.
- **EM BATALHA NÃO SE DÁ TAB** — é isso que impede o defeito que matou o
  personagem: não existe caminho onde ele larga um mob de pé.
- **O MOB DO PENHASCO SE RESOLVE SOZINHO:** TABa nele, roda a macro, nunca entra
  em batalha, termina fora de batalha e TABa de novo. A régua virou
  consequência de não existir.
- **A LINHA 0 DA MACRO É O TAB** (`espera_depois_do_tab_ms`, padrão 1000): tecla
  **espelho** de `keys.next_target`, só-leitura, posição fixa, tempo editável.
  **NÃO é `AppStep`.** Piso de **100 ms** em todo tempo do APP; **20 linhas**.
- **QUEM JÁ ESTÁ NO PONTO NÃO RECEBE ORDEM DE ANDAR** — clique no minimapa é
  ordem de andar, e ordem pendente **cancela a poção**.
- **CURA:** vida < 30% ⇒ espera SAIR DE BATALHA, volta ao ponto, bebe até 90%
  (até 5 poções, 15 s). **Só se anda ANTES de beber.** **Beber PÕE SENTADO** —
  não sentar prova que a poção acabou; aí ele SENTA (até 30 s). Devolve **DE
  PÉ** e não conta volta.
- **`is_sitting()` e `pet_active()` SÃO TRI-ESTADO** (consertadas na FONTE): da
  **2ª poção em diante** ele já está sentado, então "sentou" não prova nada.

### O que ficou PARADO (interruptor, não apagado)

Morte pelo HP, a segunda porta pela TELA, o pedágio das 3 linhas cegas, a régua
do penhasco, a urgência. **Cada uma tem medição atrás**, e
`test_tab_no_app` (removido em 06/10/2026) desliga o interruptor e exercita todas — religar é
trocar um `True` por `False` e 134 testes voltam a valer.

A conferência de id no TAB RELIGOU como parte do TAB único (`_adquirir_alvo` +
`_mesmo_alvo_verificado`): o TAB de abertura agora confere id/hp em memória e é
idempotente, não cego por timer. O porquê está em
`docs/decisoes/tab-unico-do-app.md`.

- **O ALVO VEM PELO MESMO CAMINHO DO BC** (`TargetHybrid`) quando for religado.
  O portão `critical_ok()` vale **só para as leituras do personagem**.
- **MEDIÇÃO EM ABERTO:** mobs vivos e inteiros existem FORA da janela que
  `_procurar_entidade` varre (`docs/decisoes/alvo-o-que-esta-medido.md`, itens
  39–41). Achar o array de verdade é o que devolve a leitura do alvo.

## Esconder jogadores e pet bug — feito PELO BOT, por conta

- **O PROGRAMA DE TERCEIRO ESTÁ DESLIGADO** (`petbug.ATIVADO = False`,
  07/09/2026). Decisão do usuário: *"ou usar o PetBug.exe ou fazer por dentro do
  bot; os 2 ao mesmo tempo não faz sentido (...) ele executa isso em TODOS os
  client.exe SEM DISTINÇÃO"*. Um clique no programa patchava até as contas de
  APP. Interruptor e não remoção — religar é uma linha.
- **A TECLA DE ESCONDER FICA PRESA, e nunca é solta** (`WM_KEYDOWN` sem
  `WM_KEYUP`, `esconder_jogadores.prender_a_tecla`). A tecla esconde ENQUANTO
  está apertada; nunca soltar é esconder para sempre — sem abrir o chat, que é
  o defeito mais caro do truque antigo. `Input.key_up` RECUSA soltá-la.
  **Exceção: dentro do Hollow, do LW e da CWC ela fica SOLTA** (usuário,
  19/12/2026, para ver os aliados). Quem decide é `ESTADOS_SEM_F12` de cada cave,
  no laço comum (`RotinaDeCave._f12_do_estado`): solta ao entrar, prende ao sair;
  lá dentro a conversa com NPC também não prende. Medido na Igni003: soltar
  zerou a bandeira do jogo em 3 de 3. BC, HH e PCP seguem com ela presa.
- **REAFIRMA-SE A TECLA**, no login e antes de cada tentativa de entrada (BC e
  HH). Tecla fisicamente presa repete sozinha; reafirmar é imitar isso, e é o
  que devolve o esconder depois de um relogin.
- **O PATCH DE MEMÓRIA É NOSSO** (`core/patch_do_cliente.py`): dois
  `mov [reg+0x10A8]` NOPados no `client.exe`, com os mesmos bytes do programa.
  RECUSA quando o padrão não aparece exatamente uma vez, confere a releitura, e
  é idempotente. Engenharia reversa completa em
  `docs/decisoes/pet-bug-engenharia-reversa.md`.
- **O F12 É SÓ DE CAVE (BC e HH); O PET BUG É DE TODA CONTA** (13/10/2026). O
  F12 continua atrás de `if self.account.farms:` (= `bc_farm or hh_farm`). O
  patch nativo (`supervisor._aplicar_o_pet_bug`) roda em toda conta, com ou sem
  função ativa — *"o petbug em si vai ser para todos, só cuida para não
  confundir com o F12"* — e revoga o "os APP não precisa aplicar" de 07/09.
- **O PET BUG SÓ COM O PERSONAGEM NO MUNDO**, confirmado pela memória
  (`critical_ok`: HP e posição legíveis), não pelo fim do login — que aceita o
  HUD por imagem antes de o jogador existir. *"Se ativar antes não vai
  funcionar."* Sem confirmação em 30 s, não aplica.
- **A TECLA ESCONDE OS PETS TAMBÉM** — medido pelo usuário em 10/09/2026, contra
  o que estava escrito. Duas consequências: o patch do pet **não** existe para
  desobstruir clique (com a tecla presa não há pet na tela), e sim para **não
  cair**; e conferir o patch pelo VISUAL exige soltar o F12 — com o bot rodando
  não se vê pet nenhum, patcheado ou não. A resposta objetiva é
  `python -m blazesbot.tools.conferir_petbug` (`19-CONFERIR-PETBUG.bat`).

## PetBug (o programa de terceiro, hoje desligado)

- **O PATCH DE MEMÓRIA É NOSSO AGORA** (`core/patch_do_cliente.py`, 07/09/2026):
  dois `mov [reg+0x10A8]` NOPados no `client.exe`, com os mesmos bytes do
  programa de terceiro. Ele RECUSA quando o padrão não aparece exatamente uma
  vez, confere a releitura depois de escrever, e é idempotente. Roda JUNTO com o
  `.exe` — o `.exe` ainda é quem manda o F12. Engenharia reversa completa em
  `docs/decisoes/pet-bug-engenharia-reversa.md`.
- **TODA CONTA RECEBE O PATCH, SÓ CAVE RECEBE O F12** (13/10/2026, revogando o
  "só BC e HH" de 07/09). Ver a seção acima.
- **REAPLICAR NÃO ALTERNA O F12.** O programa manda `WM_KEYDOWN` de VK_F12 SEM
  `WM_KEYUP`, então a tecla fica logicamente presa e os jogadores ficam
  escondidos; um segundo KEYDOWN é auto-repetição, não uma borda nova. É o que
  torna a reaplicação segura.
- **INSTÂNCIA NOVA A CADA APLICAÇÃO** (07/09/2026). Mata o que estiver aberto e
  abre outro antes de clicar em `Patch`. Não é higiene: a confirmação lê o log
  do programa e aceita o texto que já estava lá, então **janela reusada
  confirma clique que não fez nada**. Log limpo é a prova. Interruptor:
  `petbug.NOVA_INSTANCIA_SEMPRE`.
- **A JANELA MINIMIZADA É RESTAURADA SEM SER ATIVADA** (`SW_SHOWNOACTIVATE`) —
  ativar roubaria o foco do cliente do jogo.
- **A ENTRADA DA CAVE REAPLICA O PATCH** depois de N falhas MECÂNICAS seguidas:
  jogador na frente do NPC é a causa medida de o diálogo não abrir. Instância
  cheia NÃO conta (ali os cliques saíram). Porquê em
  `docs/decisoes/madrugada-07-09-2026.md`.
- **O FIX 1 É DESVIADO, NÃO NOPADO — A COLETA** (`core/coleta_de_pets.py`,
  25/10/2026). Os NOPs do Fix 1 tiravam o único caminho que apaga o pet que
  sai da visão (`0x9CFAF1`/`0x9D00DF` leem `+0x10A8`), e os órfãos chegaram a
  4800 entidades num cliente. O id do pet vai para uma TABELA NOSSA; `+0x10A8`
  continua ZERO para o resto. **O religar do pet (`0x9D096E`) NÃO é
  redirecionado** — religaria o pet ao dono, que é o que o Fix 1 impede. O Fix
  1 desviado conta como "já estava" no `patch_do_cliente`.
- **A LIMPEZA NUNCA REMOVE O PET ATUAL DO PRÓPRIO PERSONAGEM** (`eu+0x10A8`);
  sem saber qual é, nenhum pet próprio sai. Remove pelo caminho vanilla
  (`RemoveEntity(id, 1)`) na thread do jogo, revalidando id, classe e dono
  dentro do jogo. `flag=0` é proibido: usa o ponteiro depois de destruir.
- **A FAXINA** (`bot/faxina_de_pets.py`), 5 min por conta: instala a coleta onde
  faltar e, acima de `LIMITE_DE_ENTIDADES` (1000), limpa todo pet de terceiro.
  Fora do sentinela de propósito: ele não lê memória e volta em segundos.

## Deletar itens: LIGADO, e só no ecossistema APP

`blazesbot/bot/app/deletador.py`. O BC resolve bolsa cheia vendendo; o APP roda
longe de vendedor. Detalhe e medição: `docs/REGRAS.md` (seção "Deletar itens")
e `docs/decisoes/deletador.md`.

- Fluxo **NÃO usa tecla**: item → ícone de deletar → caixa → **Ok** (derivado do
  título por `(-76,+172)`).
- **SÓ ABAIXO DA LINHA DE ABAS** "Item | Quest | Arrange | Ext." — acima é
  equipamento em uso; sem achar a linha, **não apaga nada**.
- **O RETÂNGULO TEM DE PASSAR DO FIM DA GRADE**, nunca fechar nela: a bolsa
  principal tem **5 linhas** entre dy +13 e +190 (35 px cada, ancoradas nas
  abas), e o retângulo vai até +195. Fechar em +186 custou a 5ª linha inteira —
  `matchTemplate` quer o modelo INTEIRO dentro do recorte, e não há casamento
  parcial (`deletador.md`, 10/09/2026).
- `data/templates/deletar/` é a **LISTA BRANCA única** (PNG autoriza, tirar
  revoga), relida a cada chamada. A tecla do inventário é interruptor ⇒ o estado
  é **LIDO antes**; `None` não é "aberto".
- **CEGO NÃO ENCOSTA NA TECLA** (17/09/2026). `inventario_esta_aberto` devolvendo
  `None` — sem quadro **ou sem o modelo do ícone** — encerra a limpeza sem
  apertar nada. Apertar sem saber FECHA a bolsa que o usuário deixou aberta, e o
  fim não devolve (ele também fecha olhando); e apagar depende da tela do mesmo
  jeito, então não se perde limpeza nenhuma.
- **SEM O MODELO, A RESPOSTA É "NÃO SEI".** O ícone de deletar é a evidência de
  que a bolsa está aberta: sem o PNG carregado, "não achei o ícone" NÃO é "a
  bolsa está fechada". Foi essa mentira que fechou o inventário do usuário
  durante sete horas quando os templates mudaram de pasta.
- Gatilho `AppConfig.apagar_lixo_a_cada` (padrão 10, `0` = nunca). **CAMPO NOVO
  EM `AppConfig`/`AccountSettings` PRECISA ENTRAR NO `_app_from_dict` /
  `_settings_from_dict`** (travado por `tests/test_config_ida_e_volta.py`).
- **AFERIÇÃO ANTES DE CONFIAR** (`bot/app/afericao.py`, desenho em
  `bot/afericao_do_lixo.py`): fotografa o que seria apagado sem clicar. Deletar
  não tem desfazer.
- **CADA CONTA ESCOLHE O QUE APAGA, E VAZIO NÃO APAGA NADA** (`apagaveis`, em
  `AppConfig` e `HHConfig`). A pasta diz o que PODE ser apagado; a conta diz o
  que apaga de fato. Invertido em 19/09/2026 por MEDIÇÃO: comparar os 213
  modelos custa 1,68 s por limpeza, contra 147 ms com vinte — e cada rota dropa
  coisas diferentes, então varrer a lista inteira é pagar por 190 comparações
  que nunca vão casar.
- **O INICIAR PERGUNTA ANTES, QUANDO ALGUÉM VAI ABRIR A BOLSA À TOA.** Entra na
  lista a conta ATIVA com função APP ou HH, limpeza LIGADA, seleção VAZIA e
  tecla de pet configurada (sem auto-pick não cata item, logo a bolsa não
  enche). Limpeza desligada NÃO entra: é decisão do usuário, e cobrá-la em todo
  Iniciar transforma o aviso em OK automático.
- **DESLIGAR A FUNÇÃO É ATÔMICO NO TIME DO APP.** Desligar um membro desliga o
  time inteiro, líder e seguidores — o seguidor só roda enquanto o líder está
  com o APP ligado, e meio time desligado é estado indefinido. As contas
  continuam ATIVAS: logam e relogam, só não farmam.
- **SEM ESCOLHA, A LIMPEZA NEM COMEÇA.** `limpar_a_bolsa` devolve na primeira
  linha — sem apertar a tecla do inventário e sem captura. Abrir a bolsa para
  não apagar nada custa o personagem parado, e a tecla é interruptor: numa
  bolsa que o usuário deixou aberta, ela FECHA. Seleção vazia é o estado NORMAL
  de conta recém-configurada.
- **A LISTA É LIDA NO MOMENTO DA LIMPEZA** (`deletador.modelos_ativos`), nunca
  capturada na montagem do executor: a interface e a thread da conta
  compartilham o mesmo objeto de configuração, então salvar vale na limpeza
  seguinte, sem religar o bot.
- **A IMAGEM ESCOLHE, A COR SÓ RESTRINGE** (12/12/2026, usuário). Casou a
  imagem, o bot lê pelo jogo a cor do item NAQUELE quadrado
  (`core/raridade_do_item.py`) e só apaga se a cor estiver marcada nas caixas
  da janela (branco, verde, azul; as três por padrão, `cores_apagaveis` em
  `AppConfig` e `HHConfig`). Dourado ou `CanDelete` falso: nunca. Cor não lida:
  apaga só com as três marcadas (o comportamento de antes); com alguma
  desmarcada, não apaga. A imagem nunca sai do papel de escolher: é por ela
  que o usuário reconhece o item.
- **ITEM EVOLUÍDO NUNCA É APAGADO, QUALQUER QUE SEJA A COR** (13/12/2026, usuário). Nível acima
  de 1 (`UpdateLevel`), reforço (`SmithingLevel` > 0), encanto ou gema: preserva, na imagem e no
  caminho pelo jogo (`core/raridade_do_item._PRECIOSO`). Item travado (`IsLocked`) também. Motivo:
  o Ice Shield azul lvl 36 esquecido na bolsa iria embora na HH, e o Tao Symbol e o Jade Vessel
  reforçados têm o mesmo desenho dos que caem do chão.
- **QUEM APAGA E QUEM CONFERE CARREGAM PELA MESMA PORTA** (`_carregar`). Uma
  aferição que enxergasse mais que a exclusão desenharia retângulo em item que
  aquela conta não apaga.

## Time do APP

### O time sozinho — 26/11/2026 (`bot/sozinho.py`)

- **JUNTO = de pé, vivo e a até 2× a lonjura do líder**, pela batida de presença
  (`core/presenca_do_time.py`, vale 15 s para a conta travada; quem sai do modo sai na hora). Quem
  está morto ou longe (na cidade, voltando) não conta. Companheiro de posição
  ilegível CONTA: "não sei onde ele está" nunca vira "estou sozinho".
- **A FADA SÓ SAI DO JOGO SE NINGUÉM DO TIME ESTÁ ONLINE** (usuário, 06/12/2026,
  `presenca_do_time.online`): companheiro com o bot rodando e vivo conta a
  qualquer distância e com batida atrasada. Com um do time online, morrer é
  aceito. A regra de distância acima vale para o "só revida" e para os damage.
- **COM MENOS DE N JUNTOS (opção do líder, a Fada conta), NINGUÉM PROCURA MOB**:
  a `SincroniaDoTime` segura a volta antes da largada até a conta ser atacada,
  um companheiro entrar em batalha (aí todos entram) ou chegar gente. N = 1 é o
  comportamento de sempre. Sem memória a regra não existe.
- **NO "SÓ REVIDA", QUEM AJUDA NÃO PUXA MOB NOVO** (usuário, 29/11/2026: o TAB
  pega o mais perto e, com o spot cheio, cada ajuda chamava outro mob até o
  time morrer sem a Fada). A ajuda só sai `PRAZO_PARA_AJUDAR` depois de o
  companheiro entrar em batalha, e o alvo do TAB só serve se for o mob que um
  companheiro publicou na batida (`alvo_id`) ou mob que já perdeu vida; mob de
  vida cheia é solto com ESC (`sincronia.alvo_serve_no_reativo`). Quem está
  LEVANDO DANO (`VigiaDaVida.sob_ataque`) revida no que vier -- a flag de
  batalha, que demora ~2 s a baixar depois da morte, não decide isso.
- **NO APP, CONVIDA QUEM LIDERA O TIME NO JOGO** (`time_do_app.sou_quem_convida`,
  interruptor `CONVIDA_QUEM_LIDERA_NO_JOGO`): em time, só o 1º retrato; sem
  time, cria o primeiro de pé na ordem do `time_logins` (o líder declarado
  primeiro), e ninguém cria se um companheiro de pé já está em time. Sem leitura
  do time, a regra antiga (só o líder declarado). PCP e Hollow não mudam. A
  largada da macro continua do líder declarado quando ele está online.
- **QUEM LOGOU SOZINHO não é derrubado pelo relógio** — os 240 s só armam depois
  de a conta ter estado acompanhada nesta sessão. A vida < 20% vale sempre.

### O empréstimo para a Hollow — 29/11/2026 (`bot/emprestimo.py`)

- **EMPRESTADA = seguidora de um líder do APP que também está na lista de time
  de uma conta sem APP (a líder da Hollow).** Estado DERIVADO das duas listas,
  nada novo no `config.json`. Só seguidora: o líder do APP e a conta de APP sem
  time não são emprestáveis (a volta é a convocação do líder).
- **A CAIXA "EMPRESTADAS PARA A HOLLOW" APARECE COM QUALQUER FUNÇÃO** na conta
  que pega (só não em quem roda APP), separada da caixa do time, para editar
  antes. O empréstimo só VALE na Hollow: o PCP não toma a Fada de um time do
  APP como Fada dele (`pcp/equipe._equipe_do`); BC e HH não usam a lista.
- **EM DUAS LISTAS, O LÍDER QUE RODA APP VENCE** (`config.lider_do_time_do_app`):
  a emprestada fica na lista do líder do APP e na da líder da Hollow, e a
  resposta "primeiro dono de lista na ordem do config" apontava a convocação
  da volta para a líder da Hollow, que não roda APP -- a conta nunca voltaria.
- **A IDA É A DA HOLLOW**: a líder liga `hollow_farm` na emprestada ao largar
  (`reclamar_o_time`), e `Account.farms` já a tira da convocação e dos membros
  do APP. A marca "fora" (`emprestimo._FORA`, na memória do processo) nasce ali.
- **A EMPRESTADA SÓ É SOLTA EM STONE CITY** (usuário, 30/11/2026: *"enquanto não
  estiver em Stone City ela ainda está rodando a função Hollow"*). Depois da
  morte do Hollow ela NÃO ANDA: só sai da cave, pelo item (Guild Token, depois
  Return Charm), pelo `conversa.preparo_em_stone` chamado no `_do_fim` da rotina.
  **E SÓ É SOLTA COM O RETURN CHARM GASTO REPOSTO** (usuário, 12/12/2026: *"precisa
  recomprar para poder parar, para nunca ficar com menos do que tinha"*): o mesmo
  preparo compra 1 no Rich Man se a volta gastou uma. Até 12/12 o fim descartava o
  "gastei" e a conta03 parou com 5 de 6. Falhou: o erro de cave sobe e a função
  segue Hollow. Medido no mesmo dia: solta
  dentro do SSC, a Fada do APP andou 3544 u até 10% de vida e fechou o cliente.
- **O FREIO VENCE A FADA DO APP** (`fada_montagem.fada_continua`), como vence a
  macro (`posicao_fixa.app_continua`): longe do spot além de
  `DISTANCIA_MAXIMA_PARA_IR`, a Fada fica online e PARADA, sem "voltar ao ponto".
- **SEM FADA CURANDO NO SPOT, OS DAMAGE SÓ REVIDAM** — com a opção do líder do
  APP (`so_revidar_sem_fada`), por QUALQUER motivo: emprestada, caída, fora do
  time, voltando (`emprestimo.sem_fada_no_spot`). Presente = conta Fada da
  lista, fora da Hollow, com o laço de cura batendo no mural (`fada_de_pe`); o
  laço só começa depois da ida ao spot. Time sem conta Fada, com a opção
  ligada, também só revida. Emprestar um damage não muda nada nos outros.
- **A VOLTA É A CONVOCAÇÃO DO LÍDER DO APP**: sem `hollow_farm` ela volta ao APP
  sozinha. Antes do 1º convite ela SAI do time da Hollow no jogo
  (`emprestimo.ao_voltar`, no `aceitador_do_seguidor`), e o líder reconfere o
  time a cada `PASSO_DO_RECONVITE` enquanto alguém volta, em vez dos 30 s; quem
  volta conta como "de pé" para o convite. Em batalha o líder continua sem montar.
- **LONGE DEMAIS DO SPOT, ESPERA O DEVOLVER** (`posicao_fixa.ir_ao_spot`): o
  mesmo limite `DISTANCIA_MAXIMA_PARA_IR` e o mesmo freio, com o aviso do
  usuário; parada, aceita o convite do time. O botão só solta o freio e a ida
  tenta de novo. "Chegou" = a ida terminou com a posição lida no spot (ou a ida
  completou); posição ilegível não conta. Quem não passa pela ida (sem âncora,
  sem `travar_posicao`) sai do "voltando" por `TETO_DA_VOLTA` depois de entrar
  no APP -- a espera do Devolver não vence. O Iniciar zera o estado.
- **READIÇÃO NA HORA, PARA QUALQUER MEMBRO** (`bot/readicao.py`, 29/11/2026):
  o pulso do time de quem convida olha a cada `PASSO_DA_OLHADA` (memória, sem
  clique) se um membro de pé passou a faltar no time do jogo; mudou, confere
  na hora, UMA vez. Não aceitou: volta à cadência de 30 s (insistir travaria a
  macro em convites de 4 s). Em batalha continua sem montar.
- **A LÍDER DA HOLLOW NÃO RECONVIDA QUEM JÁ VOLTOU** (`emprestimo.saiu_da_hollow`
  no `_ativos` da rotina): sem isso as duas líderes disputavam a conta.
- **QUEDA EM TIME DA HOLLOW COM EMPRESTADA DESLIGA A HOLLOW DO TIME TODO**
  (`emprestimo.na_queda`, no funil `_registrar_queda`): a líder e os membros
  ficam online e parados, a emprestada volta ao APP. Religar exige todas as
  contas do time no ar (`web_app._fora_do_ar_no_emprestimo`). Time da Hollow
  SEM emprestada segue como sempre: relogin e continua.
- **A FADA ACEITA O TIME ONDE ESTIVER** (usuário, 05/12/2026). Membro do Hollow
  aceita o convite da líder em qualquer espera (`bot/aceite_continuo`, chamado
  pelo `BotContext.tick`), não só em Stone City e na porta do SSC: em 05/12 a
  conta01 convidou de Clear Water Dam com a fada travada em Stone, e o convite
  expirou. Hollow parado por falha NÃO deixa a emprestada "Parada"
  (`guardas_da_sessao.motivo_da_parada`): ela volta ao líder do APP e aceita o
  convite dele; antes ficou 1,5 min recusando até o bot reabrir.
- **AO ENTRAR NO SSC E NO LW, O PASSO CURTO DA BC E DA HH** (usuário, 05/12/2026):
  `HollowRoutine._chegou` chama `Navigator.destravar_ao_entrar` antes de montar.
- **NA toHollow, A FORTE DEIXA A FRACA PASSAR ANTES DA LIMPEZA** (usuário, 05/12/2026):
  só com conta fraca viva no time. A forte para no nó anterior ao da limpeza até a
  fraca chegar ao ponto seguro (1413,-1388), e só então vai matar os mobs
  (`fila_da_rota.deixar_as_fracas_passarem`, teto de 45 s não medido).
- **A ESPERA EM STONE CITY NÃO PRENDE QUEM JÁ SAIU DE LÁ** (usuário, 05/12/2026):
  a largada em Stone não espera o membro cuja etapa publicada já é Clear Water Dam
  ou SSC; e, durante a espera, a conta que saiu de Stone (levada à mão, pausada e
  movida) ou que vê a esperada já adiante recomeça a largada pela própria
  `location()` (`Andador.conferir_a_espera_em_stone`). Antes a conta01, devolvida a Stone pela
  rota teleFayMdv, esperou sem prazo a fada que já estava no SSC.
- **O LW DEPOIS DO HOLLOW SÓ PULA A VIAGEM SE O HOLLOW ACABOU NO MDV**
  (usuário, 05/12/2026): sem `_hollow_feito` (ajudante sem quest a entregar, que
  termina dentro do SSC) o LW vai pelo `LW_START`, que leva a conta ao MDV. Antes a
  conta01 tentou a rota do Mystic Believer de dentro do SSC (2698 m) e perdeu o LW.
  O pedido de entrada do LW se identifica no log como `LW entrada/...`.
- **NO LW, QUEM ESTÁ COM O LW DESLIGADO NÃO ENTRA NO TIME NEM NAS ESPERAS** (usuário,
  10/12/2026): nos estados `LW_*` o `_ativos()` da líder só conta quem publicou `lwRun` =
  "1". Quem saiu do grupo também fica fora: a Fada só do Hollow faz `dispose` no FIM, e
  o "sem resposta conta" fez a conta01 esperar por ela 22 min na etapa 10
  (11/12/2026). A barreira do
  coordenador espera essa MESMA lista (`CoordenadorDeGrupo.so_esperar`). Sem ninguém
  no LW, a líder segue sozinha e o time é refeito com a conta de reset
  (`espera_do_reseter.so_com_o_reset`): ex.: a conta01 com a Fada que só faz o Hollow.
  Antes a líder esperou a Fada na etapa 10 até alguém desligar o Hollow (09/12/2026).
- **BOT REABERTO DENTRO DO SSC SEGUE PARA O CHEFE** (usuário, 10/12/2026: "ao estar perto do waypoint de matar o boss, eles tem que ir tentar matar o boss, se chegar la e nao encontrar o hollow em 10 segundos, dai sim pode voltar para Stone"; "caso esteja no waypoint de limpeza e esteja com mobs batendo em alguem, tem que terminar a limpeza, mesmo que reabra o bot"): posição a até 80 u da `toHollow` (`mapa_hollow.dentro_do_ssc`) conta como dentro do SSC na largada (`lugar_conferido`) e na barreira de dentro (`leitura_de_dentro`); com a quest, a largada vai a `AT_SSC` e a corrida sai do nó mais perto. Time em combate pula a cura de antes da run (a luta vem antes) e monta sem esperar o combate acabar. O chefe que não aparece no TAB em `TETO_DE_ACHAR_O_CHEFE` (10 s) encerra a busca. Sem a quest, volta a Stone como antes.
- **SEM TIME FORMADO NÃO SE PEDE A ENTRADA DO SSC** (usuário, 10/12/2026: "para entrar em caves em geral sempre tem que estar em Team, entao sempre antes de tentar entrar pelas funções, sempre tem que estar em team formado"): o `_garantir_o_time` da líder repete a montagem até todos os ativos estarem no time; antes desistia em 16 s e pedia a entrada sozinha com a Fada ainda chegando de Stone. Durante os pedidos, o `ao_tentar` ainda convida quem falta.
- **AS RUNS MARCADAS SÃO DO DIA** (usuário, 10/12/2026: "tem que descontar sim as quests que ja foram feitas"): na primeira decisão da sessão a líder que pega quests começa o `_run` pelas entregues hoje mais a pendente (`quests_do_dia.hollow_acabou` → `_alinhar_as_runs`) e publica na prop `runsDoDia`; o membro espera essa prop (até `TETO_DAS_RUNS_DA_LIDER`) e copia. Bot reaberto com a quest já completa (com Soul Bell, `uiTaskCanFinishTask` = `true`) vai entregar em vez de refazer. O alinhamento vale por sessão (a equipe do `join`), não por objeto: a rotina é reaproveitada ao religar a função (11/12/2026: run 0 e uma run a mais). Religada com a última quest pronta e a do LW na lista, a líder vai direto ao LW (`direto_ao_lw`) e entrega as duas juntas no MDV. Com o `_run` sendo do dia, a volta só de entrega, a última run com o LW e as Soul Bells seguem o mesmo número.
- **RUN DO HOLLOW SEM O CHEFE MORTO NÃO CONTA** (usuário, 10/12/2026; `quests_do_dia.refazer_o_ssc`, interruptor `REFAZER_SEM_O_CHEFE`): no fim da cave, a líder com a quest e com Soul Bell lê `uiTaskCanFinishTask(2791)`; `false` = o chefe não morreu: o time inteiro refaz o SSC dali (a run não sobe, nada de MDV), até `REFACOES_DO_SSC` vezes seguidas. Sem Soul Bell ou sem leitura é "não sei" e segue como antes. O veredito vai na prop `vereditoSsc` com run e tentativa na chave (`run:tentativa:refazer|ok`); o membro espera a chave dele até `TETO_DO_VEREDITO` e, sem ela, segue como antes. Para a conferência valer, Stone City (`HOLLOW_START` e o `FAY_DE_STONE` de quem tem a quest) troca Soul Bells até ter uma por entrega que ainda falta hoje, a pendente inclusa e as já entregues descontadas (`quests_do_dia.soul_bells_que_faltam`; usuário, 10/12/2026: 3 marcadas, 1 entregue e a 2ª pronta: 2 Soul Bells).
- **ÚLTIMA RUN DO HOLLOW COM O LW: AS DUAS QUESTS NA MESMA IDA** (usuário, 10/12/2026;
  `bot/quests_do_dia`): só com o Hollow e o LW ligados, numa conta que pega quests, e
  só na última run configurada. No MDV antes dela a conta pega a quest do LW junto
  com a do Hollow; morto o chefe, com a quest do LW na lista, o Hollow acaba ali
  (`_hollow_feito`) e o LW vem direto do SSC (Return Charm, `etapa_do_lw` pelo
  lugar); no `LW_TURN_IN` garante a Soul Bell na passagem por Stone, entrega o LW e
  depois o Hollow (sem Soul Bell no MDV, ainda busca em Stone; sem ela, a do Hollow
  fica para a próxima ida ao MDV). Sem a quest do LW na
  lista, ou sem leitura, vale o caminho de antes. As runs anteriores não mudam.
- **HOLLOW E LW NÃO CONTAM COMO RUN NAS ESTATÍSTICAS** (usuário, 10/12/2026;
  `quests_do_dia.HOLLOW_CONTA_COMO_RUN = False`): a run do Hollow não abre nem fecha
  run (`stats`, histórico diário, `runs_completed`); o LW nunca contou. Quanto Hollow
  a conta fez aparece no selo da lista de contas (`gerente._selo_do_hollow`): "H" e
  o número do dia, vermelho com contorno quando é 0, o LW e a Super Skill no balão.
  Só com o nível LIDO acima de 75 e fora do APP (líder ou seguidora): sem leitura do
  nível, sem selo.
- **LW COM O CHEFE JÁ MORTO VAI DIRETO À ENTREGA** (usuário, 05/12/2026): a
  etapa do LW é refeita pelo jogo (`uiTaskCanFinishTask(2790)`,
  `dialogo_pela_memoria.pode_entregar`) antes do lugar. Quest pronta = `LW_TURN_IN`
  (Stone, MDV, Mystic Believer). Antes, o bot reaberto dentro do LW logo depois do
  chefe leu o lugar preso ('Bewitcher Cave'), zerou para a etapa 7 e foi refazer o
  LW. Sem leitura ou `false`: o caminho pelo lugar, como antes.
- **LW E SUPER SKILL: SÓ RODA O QUE FALTA, E QUEM DIZ É O JOGO** (usuário, 05/12/2026):
  com Hollow, LW e SS sempre ligados, `quests_do_dia.ja_feita` pergunta ao jogo
  (`feita_pelo_jogo`: fora do que se pode aceitar e fora das quests em andamento =
  entregue hoje), o que conta até a entrega feita na mão. A leitura do jogo vence a
  marca local (`lw_feito_data`/`ss_feito_data`); a marca só decide sem leitura. A conta
  que não pega quests nunca pula.

### A montagem do time — 16/09/2026

- **SÓ O LÍDER MONTA.** Seguidor que volta sem time não faz nada, só roda a
  macro: quando ele volta e o resto do time ficou online, **o jogo o recoloca no
  time sozinho** (mecânica medida pelo usuário). O líder é quem pergunta, e
  quando ele não tem time, convida todos.
- **NÃO SE CONVIDA ÀS CEGAS.** Só entra na fila quem publicou sinal de vida nos
  últimos `mural.ESTADO_VALIDO_SEGUNDOS` — conta deslogada não recebe convite e
  não gasta ciclo.
- **O PULSO DO TIME BATE EM TODA ESPERA FATIADA** (19/09/2026) — `_esperar`,
  `_dormir` e as quatro esperas da cura (`cura._passo`). Ele publica o sinal de
  vida E atende convite, porque as duas coisas falhavam pela mesma razão: o que
  roda uma vez por volta não serve para nenhuma. Medido: 75 s presos no laço da
  poção, com a conta dada por offline (o sinal vale 30 s) e quatro convites sem
  resposta, a caixa na tela engolindo as teclas dela.
- **SINAL DE VIDA TEM DOIS CANAIS, e quem pergunta olha os DOIS** (19/09/2026).
  A macro do APP publica em `publicar_estado` a cada volta; a FADA nunca passa
  por lá — ela bate em `bater_fada`, de dentro do laço de cura. Olhar só o
  primeiro fazia a Fada ser pulada para sempre.
- **UM CONVITE POR VEZ.** A Block list é LIMPA antes de cada registro, então o
  alvo do clique direito é sempre a primeira linha. Não existe código que
  distinga linhas, e reconhecer qual é de quem convidaria a pessoa errada
  quando o recorte não batesse.
- **ACEITE DA CONTA DE RESET:** o anúncio interno identifica convite de uma conta
  deste bot; o clique usa o ponto medido do botão Ok. Quando há captura útil, o
  texto confirma a caixa, mas sua posição varia com o nick e não ancora o botão.
  Sem captura disponível, o anúncio permite seguir pelo ponto medido. Quem
  confirma o time é a memória de quem convidou. Ver
  `docs/decisoes/reset-de-time.md`.
- **ROTAÇÃO COM TETO:** quem não aceita volta para o fim da fila; ao fim de
  `time_do_app.TENTATIVAS_POR_MEMBRO` passadas a montagem encerra e o resto fica
  para o ciclo seguinte. O líder não fica parado por causa de uma conta fora.
- **A FILA É REFEITA A CADA PASSADA** (19/09/2026), sem quem já aceitou. Ela era
  calculada uma vez, e quem publicou o sinal de vida 150 ms depois ficava fora
  da montagem inteira — o time começava a macro incompleto e o que faltava só
  seria convidado 60 s adiante.
- **O ANÚNCIO SAI DEPOIS DO CLIQUE EM "Team up"** (19/09/2026). Enviar o convite
  leva de 4 a 5 s (Block list, nick, menu de contexto), e anunciar antes fazia o
  convidado procurar uma caixa que ainda não existia — recusa correta, tentativa
  queimada.
- **EM BATALHA NÃO SE MONTA TIME** — abrir a Block list com mob batendo é o
  personagem parado apanhando. Mesma regra do pet, da comida e da bolsa.
- **O ARRANQUE DO APP CONFERE O TIME**, antes da primeira volta: o usuário abre
  o BlazesBot com as contas já logadas, e sem essa conferência o bot ia direto
  para a macro com o time desfeito. **A CADÊNCIA NÃO VALE NO ARRANQUE**
  (`no_arranque=True`, 19/09/2026): o relógio dela é do supervisor, que
  sobrevive ao ligar/desligar do modo APP — e religar é justamente quando o
  usuário acabou de mexer no time.
- **O LÍDER COMEÇA COM O TIME QUE HÁ — NUNCA ESPERA TODOS** (16/10/2026,
  pedido do usuário). No arranque ele convida quem está de pé (**a Fada
  primeiro**) e larga a macro; sozinho, ataca direto (só a janela de 4 s da
  corrida do arranque, que sai antes se todos aparecem). Quem loga depois entra
  pela conferência a cada `CADENCIA_DAS_CONFERENCIAS` = **30 s**, fora de
  batalha. A barreira que só convidava com TODOS online
  (`ESPERAR_O_TIME_COMPLETO_NO_ARRANQUE = False`) deixou o líder ~10 min parado
  com a Fada no mundo e sem convite — ver `docs/decisoes/time-do-app.md`.
- **EM TIME, O PONTO INICIAL É O DO LÍDER** (22/09/2026). Ele publica a âncora
  UMA VEZ, no arranque do modo APP (`mural.publicar_ancora`); seguidores e Fada
  esperam por ela (teto de `ESPERA_PELA_RESPOSTA`) e usam no lugar do ponto
  deles — **e a âncora também vai para o `config.json` do seguidor**, para o que
  está gravado e o que o bot usa dizerem a mesma coisa (não apaga nada: todo
  arranque do APP já reescreve essa base com a posição atual do personagem).
  **SOLO NÃO MUDA NADA.** Publicar
  de novo durante o farm é proibido — o líder anda, e a âncora do time andaria
  junto. `(0,0)` é recusado: é o que a leitura devolve antes de o personagem
  entrar no mundo.
- **A COORDENADA FIXA VENCE A FOTO DO ARRANQUE — NO LÍDER OU SOLO** (16/10/2026,
  pedido do usuário; `bot/posicao_fixa.py`). Só com "Travar posição". Com fixa,
  ela é a base e nada é fotografado; sem, a foto de sempre. **O MEMBRO DO TIME
  NUNCA USA A DELE** — recebe a âncora do líder (que sai da base do líder, fixa
  ou não); a dele fica guardada e só vale sozinho. **Pela DISTÂNCIA, não pelo
  lugar** (17/10/2026 — o nome oscila e região vizinha se alcança): até 35
  começa direto; até 1000 (número de teste) vai ao spot pelo mapa grande ANTES
  da macro; acima, o APP desta conta não começa e diz por quê. **TODOS VÃO AO
  SPOT** (18/10/2026, usuário: *"é muito importante que todos voltem"*): o líder
  publica a âncora ANTES de viajar (os membros só esperam 4 s por ela), e cada
  membro de dano e a Fada, ao recebê-la, passam pela mesma porta
  (`posicao_fixa.ir_ao_spot`), com o mesmo limite e a mesma recusa. **DESLIGAR O
  APP CORTA A IDA** (21/10/2026): a ida pergunta a cada passo a MESMA coisa que
  a macro (`posicao_fixa.app_continua`); sem isso o mapa seguia clicando por 20
  s depois do desligar. A fixa mora em `_posicao_fixa_*`, separada de
  `_base_pos_*` (a âncora continua indo para a base do seguidor, não para a fixa
  dele). Com o APP rodando na conta, a tela não muda a fixa.
- **NINGUÉM SE MEXE ANTES DO TIME** (19/09/2026). O seguidor espera entrar no
  time antes de começar a macro (`time_do_app.esperar_o_lider_montar`), e
  enquanto espera ele **publica sinal de vida** (senão o líder não o convida) e
  **aceita convite** (o gancho de dentro da macro ainda não existe). O teto é
  DERIVADO do pior caso da montagem; estourado, farma sozinho. Não espera por
  líder desligado, líder fora do APP, nem com mob batendo.

- **O SEGUIDOR ACEITA DENTRO DA MACRO**, na espera fatiada da linha — não entre
  as voltas. O líder espera poucos segundos por cada convite, e uma volta de
  macro passa disso sozinha. O `InviteAcceptor` vive num ramo do laço do
  supervisor que o modo APP nunca alcança. **NAS DUAS ESPERAS, inclusive na
  CEGA** (19/09/2026): no modo `copiar` toda volta é cega, e com o gancho só no
  `_esperar` o seguidor passava a macro inteira surdo. Para caber ali, o aceite
  só CAPTURA A TELA quando há convite anunciado — a captura entraria numa conta
  só e desalinharia o time.
- **A FADA TAMBÉM ACEITA, de dentro do laço dela** (19/09/2026), pelo mesmo
  motivo: `fada.rodar()` fica horas ali e o aceitador do supervisor só volta a
  rodar quando ele termina. Reusa a peça do APP, `aceitador_do_seguidor`.
- **NENHUM CLIQUE ESQUERDO SAI SEM PROVA DE QUE A CAIXA EXISTE**
  (`InviteAcceptor(exigir_caixa=True)`). O Ok é clique esquerdo, o mesmo que faz
  o personagem andar. Imagem primeiro; `memory.modal_open()` é a via que
  responde com o cliente fora de primeiro plano. A conta de RESET mantém o
  clique cego de hoje — lá ela fica parada num canto, e apertar a regra mudaria
  um farm que roda.

- **PICK MODE: FREE, ao formar o time.** Sem ele o loot dos mobs não é
  recolhido. O submenu **não abre com clique** — clicar em "Pick Mode:" FECHA o
  menu (medido à mão pelo usuário); abre com o mouse POR CIMA
  (`Input.passar_o_mouse`, `WM_MOUSEMOVE` sintético, sem cursor físico).
- **SEM PROVA, NENHUM CLIQUE NO SUBMENU.** Não existe template de menu de
  contexto em disco — `menu_leave_team.png` e `menu_team_up.png` são carregados
  e não existem, e as coordenadas medidas é que são o mecanismo. Aqui a prova é
  a REGIÃO MUDAR (`vision.regiao_mudou`). Errar a linha do submenu selecionaria
  "Dice" ou "Teamlead", que é pior que não fazer nada.
- **O "Free" fica na MESMA ALTURA do hover** — ele é o primeiro item e o submenu
  abre alinhado com a linha. Deduzir a altura seria um segundo palpite.

- **O MENU DE CONTEXTO DO CONVITE MUDA DE TAMANHO COM A DISTÂNCIA.** Perto do
  convidado o cliente acrescenta Follow, View Equipment, Trade e Duel, e
  "Team up" desce três linhas (7 → 12 itens). O BC convida a conta de reset, do
  outro lado do mapa; o APP convida quem está ao lado. Qual dos dois veio se
  mede pela ALTURA da caixa que apareceu (`vision.altura_da_mudanca`), e a
  medida erra SEMPRE para o menu CURTO: ali o erro é "View Equipment", que o
  `_fechar_janelas` seguinte fecha — errar para o longo no menu curto clicaria
  em "Recruit Apprentice", um pedido de aprendiz para a outra conta.

- **O CONTEXTO DO ACEITADOR TEM DE SABER QUEM ELE É.** O seguidor monta um
  `BotContext` próprio para aceitar dentro da macro, e ele nasce com
  `char_name = None` — quem preenche é a sessão do supervisor, em OUTRO
  contexto. O `InviteAcceptor` reconhece o convite pelo anúncio interno
  (`convite_pendente(meu_nick)`): com o nick vazio, o caminho do anúncio — o
  único que funciona sem imagem — nem começa, e o seguidor recusa tudo calado.
  Medido em 16/09/2026: quatro convites, zero cliques, caixa na tela por seis
  horas.
- **RECUSA SEM PROVA DEIXA RASTRO.** Havendo convite anunciado e nem imagem nem
  `modal_open()` para confirmar a caixa, o aceitador registra UMA linha dizendo
  qual via faltou. Sem ela, "não aceitou em 4s" do lado do líder é tudo o que
  existe — e não diz nada sobre o lado que não clicou.

Porquê de cada decisão: cabeçalho de `bot/time_do_app.py`.
 — `docs/decisoes/time-do-app.md`

A mesma macro rodando em até cinco contas (um líder + `MAXIMO_DE_SEGUIDORES_DO_TIME`
seguidores). Pedido do usuário em 27/08/2026.

- **QUEM MONTA O TIME É O LÍDER.** `AppConfig.time_logins` só tem efeito na
  conta que o preencheu. Conta que aparece na lista de outra é SEGUIDORA, e o
  time dela própria é ignorado enquanto isso — é essa regra única que impede o
  nó de A liderar B enquanto B lidera A.
- **O SEGUIDOR É DO LÍDER, EM QUALQUER FUNÇÃO** (usuário, 05/12/2026). Tirado da
  lista do líder, ou com a função do líder desligada, quem fazia a mesma função
  que ele tem a função desligada (`web_aba_app.gravar_com_o_time` e
  `seguidores_na_funcao`); a Fada emprestada volta ao APP pela convocação do
  líder de lá. Motivo: tirada do time da conta01, a Fada ligou a Hollow sozinha,
  como líder de si mesma, e seguiu a run.
- **SÓ A MACRO É EMPRESTADA**: as 20 linhas, os delays e
  `espera_depois_do_tab_ms`. **NUNCA** `_base_pos_x`/`_base_pos_y` (é a
  coordenada DAQUELE personagem — copiar manda o seguidor andar para o mapa
  errado) nem `KeyBinds.next_target` (descreve o teclado daquele cliente).
- **O EMPRÉSTIMO É EM TEMPO DE EXECUÇÃO.** O `config.json` do seguidor não é
  reescrito. Nenhum caminho do time pode gravar a macro do líder em outra conta.
- **NINGUÉM FICA PARADO ESPERANDO.** A largada tem TETO: quem não chega a tempo
  segue batendo sozinho e entra na próxima largada que alcançar. Barreira sem
  teto é proibida — um seguidor curando deixaria os outros parados.
- **`bc_farm` E APP NUNCA JUNTOS.** Conta farmando a cave não aparece na escolha
  do time e não é convocada. Convocar arrancaria a conta do meio de uma run
  (teleporte gasto, boss vivo) — run perdida em silêncio.
- **A ESCOLHA DO TIME MOSTRA SÓ QUEM DÁ PARA CONVOCAR** (07/09/2026). Fica de
  fora quem está **inativa**, com **outra função** (BC, HH ou o **APP próprio**)
  ou **já no time de outro líder**. Esconder quem tem o APP marcado NÃO impede
  montar time: o seguidor roda com a caixa "Ativar Modo APP" **dele** desmarcada
  — é a convocação que o faz rodar (`_SupervisorDaConta._lider_do_time`), e
  candidata com a caixa marcada é conta que já trabalha por si. A regra mora num lugar só, `_App._candidatas_do_time`: a tela
  recebe o motivo pronto, não três campos para remontar. A **contagem** do que
  ficou de fora vai junto — conta que some sem explicação é o usuário procurando
  uma conta que ele sabe que cadastrou.
- **QUEM JÁ ESTÁ NO TIME APARECE SEMPRE, e HABILITADO** — inelegível ou não. A
  tela grava o que está marcado: esconder o que está gravado apagaria o login de
  `time_logins`, e travar marcado tiraria do líder a única forma de removê-lo. O
  motivo fica à vista, em âmbar.
- **SAIR DO TIME POR `bc_farm` NÃO APAGA O LOGIN** de `time_logins`. O clique é
  reversível; apagar configuração por causa dele, não.
- **CAMPO NOVO DO `AppConfig` PRECISA ENTRAR NO `_app_from_dict`** — vale para
  `time_logins`/`time_modo` como para qualquer outro (travado por
  `tests/test_config_ida_e_volta.py`).
- **`time_modo` fora de `MODOS_DO_TIME` nunca entra**: a normalização é feita
  nos DOIS lados (leitura do config e ponte web), como o piso de 100 ms.
- **O MODO DO TIME É SEMPRE `copiar`** enquanto `ESCOLHER_A_SINCRONIA_DO_TIME`
  estiver desligado (29/09/2026): a normalização devolve o padrão para qualquer
  entrada, então o modo gravado antes também cai nele. Não há escolha na tela
  das três versões. Religar é o interruptor MAIS o select de volta — um sem o
  outro deixa a tela mentindo. Porquê: `docs/decisoes/time-do-app.md`.
- **O TAB NÃO EXISTE PARA TROCAR DE ALVO, e sim para conseguir um.** Ele sai
  quando FALTA alvo: o mob caiu (saiu de batalha), não há id, ou a memória não
  responde. Ter alvo e não estar em batalha **não** é motivo — a luta pode
  ainda não ter começado. Rede de segurança contra o mob inalcançável:
  `VOLTAS_SEM_BATALHA_PARA_TROCAR`. Vale COM e SEM time.
- **Nos modos `copiar` e `largada` a volta do time é CEGA**: TAB → macro e nada
  mais. Sem conferir alvo no meio, sem cortar a volta na saída de batalha. Não
  é só simplicidade: a sincronia só se sustenta se a volta de todas as contas
  durar o MESMO tanto, e cada conferência acrescenta tempo a uma e não às
  outras. No `mesmo_alvo` as conferências ficam — é a morte do alvo que faz o
  líder virar a volta e o time pegar o mob seguinte junto.
- **Cada comparação de `TARGET_ID` no alinhamento vai para o log.** É a única
  via de descobrir por que o alinhamento falha; o valor comparado é o de
  `TARGET_ID_ADDR` (`core/target_hybrid`), lido da memória de cada cliente.
- **O SEGUIDOR NÃO DORME O DELAY DELE** — só o piso. Quem dá o ritmo é a marca
  da linha do líder. Dormir o próprio delay ALÉM de esperar a marca é o que
  fazia a defasagem ser preservada volta após volta (medido: 13 s estáveis).
- **A marca é comparada com `>=` sobre `(época, volta, linha)`** — marca já dada
  não faz esperar. É isso que faz o atrasado alcançar em vez de travar.
- **O teto do alinhamento tem de caber DENTRO do teto da largada.** Ele é
  derivado, não escrito à mão: com o alinhamento maior, o líder desiste antes
  de o seguidor alinhar e o modo `mesmo_alvo` nunca cumpre o que promete.
- **No `mesmo_alvo` o TAB de abertura da volta é VETADO** — ele trocaria o alvo
  que a largada acabou de alinhar.
- **`esperar_a_largada` devolve `False` SÓ para parar de verdade.** "Não
  consegui sincronizar" é sempre "vai assim mesmo" -- sincronia nunca derruba
  a macro nem cancela uma volta.
- **TODA espera da sincronia tem TETO**, e estourar o teto não cancela nada:
  quem não chegou segue batendo sozinho e entra na próxima largada.
- **A eleição do líder temporário é DETERMINÍSTICA** (maior `max_hp`; empate
  ou memória muda, ordem do login). Cada conta decide na própria thread: um
  sorteio daria respostas diferentes e o time teria DOIS líderes anunciando.
- **O número de volta comparado é o DO LÍDER** (`volta_do_time`), nunca o
  contador local de cada conta — eles divergem assim que alguém perde uma
  largada.
- **Os tempos da sincronia são PROVISÓRIOS** (`bot/app/sincronia.py`), por
  decisão do usuário: rodar primeiro, medir pelos logs depois. Todo número lá
  é declarado como provisório e a classe registra o que a medição precisa.
- **O MURAL MORA EM UM LUGAR SÓ** (`bot/mural.py`). Ele é o quadro de avisos
  entre as contas do MESMO processo, e é usado pelo time do jogo (BC) e pelo
  time do APP. Duplicá-lo cria dois dicionários de batidas: o reseter bate num
  e o farm consulta o outro, e a conta espera para sempre na porta da cave sem
  erro nenhum. Travado por `tests/test_ecossistemas.py`.
- **Os três quadros do mural compartilham um lock de propósito** — convite e
  aceite são as duas pontas da MESMA conversa. Separar os mutexes muda a
  exclusão mútua entre elas sem alterar função nenhuma.

- **`TARGET_ID` EM ZERO NO MEIO DA MACRO CORTA A VOLTA.** Zero é o jogo dizendo
  "não há nada selecionado" — o mob morreu e o cliente limpou o alvo, ele sumiu
  de vista, ou uma janela roubou a seleção. As linhas que sobram sairiam para o
  vazio. Conferido a CADA linha, porque é a leitura mais barata do bot (~1 µs).
  `None` não corta: sem leitura o modo cego roda a macro inteira, como sempre.

## A Fada — `docs/decisoes/fada.md`

- **ENTROU EM BATALHA, LARGA TUDO E SE CURA** — regra suprema, 25/09/2026.
  *"A Fada tem que se manter viva acima de tudo."* Vale em TODA ação longa dela:
  a cura de aliado (`_curar`), a limpeza da bolsa (o `continuar` do deletador) e
  o reviver (`fada_reviver`) largam o que estão fazendo. Ela é a única do time
  que não tem quem a cure. **"Não sei" não interrompe nada** — sem leitura de
  combate, tudo segue como sempre seguiu.
- **A FADA DO APP ESCOLHE QUEM CURAR PELO PAINEL DO TIME** (usuário, 01/12/2026).
  Ela mesma põe na fila do mural quem o painel do jogo mostra abaixo do "pedir
  cura" do líder, e atualiza por ele a vida de quem já está na fila
  (`bot/fada_pelo_jogo.py`, interruptor `CURA_PELO_PAINEL_DO_JOGO`). Não muda a
  ordem (chegada, crítico na frente), nem o clique conferido, nem a desistência.
  HP 0 é morto (fica no painel) e NÃO entra na fila de cura: o reviver segue pelo
  aviso da própria vítima. Só no laço próprio do APP, não na HH/PCP.
- **FORA DE BATALHA, O CRÍTICO VEM ANTES DA AUTO-CURA** (usuário, 15/11/2026).
  Mesmo com a própria vida abaixo do "pedir cura", ela atende primeiro quem
  está no limiar crítico (`hp_critico`), e larga a auto-cura se um crítico
  chegar no meio dela. Em batalha não muda nada: a regra acima vence.
- **POSIÇÃO PERFEITA (`app.posicao_perfeita`, no time só o LÍDER tem a caixa e
  vale para todos; sem time, vale a da conta) = MESMA coordenada inteira, tolerância 0** (usuário,
  29/11/2026). Só `core/volta_ao_ponto` muda: `tolerancia()` 0, clique fino a 1
  px/unidade até 4 u e "cheguei" confirmado parado. O QUANDO andar não muda
  (fora de batalha, fila da Fada vazia, perímetro). Sem time, vale a da própria conta. NÃO use
  `uiWorldMap_AutoWalk` para o ajuste fino. Medição: `docs/decisoes/posicao-perfeita.md`.
- **CURA CONTÍNUA (`app.cura_sem_parar`, vale a do LÍDER) MUDA SÓ A CURA DE
  QUEM PEDE** (usuário, 25/11/2026). A vítima abaixo do "pedir cura" publica o
  pedido e NÃO para a macro; sai da fila no "parar a cura". A Fada lança a Cure
  Spell, passa à próxima e só volta à mesma aos 8 s (o efeito dura 10; o recast
  renova)
  (`bot/fada_sem_parar.py`). **Crítico e a Fada em batalha continuam na Healing
  Spell**, e todo o resto da Fada é o de sempre. Sem Fada de pé, ou sem a tecla
  `cure_spell`, vale o fluxo antigo.

A conta marcada como `Fada` que, **em time**, cura em vez de atacar. Fora de um
time a flag não faz nada.

- **A VÍTIMA AVISA, a Fada não adivinha.** Quem lê a vida é o próprio
  personagem, pela memória. A Fada nunca decide quem curar olhando barra de
  tela.
- **ALVO ALIADO NÃO É ALVO.** A tecla de auto-seleção deixa a conta com ELA
  PRÓPRIA selecionada, e a regra "TAB só quando falta alvo" via um alvo
  válido: a conta nunca mais TABava e rodava a macro contra nada (medido em
  campo, 01/09/2026). Toda conta EM TIME pergunta ao mural se o alvo atual é
  de alguém do time — e, se for, TABa. Fora de time a pergunta não existe.
- **DEPOIS DA AUTO-SELEÇÃO, TAB.** O id é publicado e o alvo é largado no
  mesmo passo. Publicar sem largar é deixar a conta presa em si mesma.
- **"MIREI EM MIM?" SE PERGUNTA PELO ID** (`Memory.estou_mirando_em_mim`, com
  o próprio id guardado em `Memory.meu_id`), nunca pelo `alvo_atual()`: ele
  devolve `None` para a própria mira DE PROPÓSITO. A confirmação do F1 que
  perguntava a ele falhou em 100% das reancoragens (2.067 de 2.067) até
  25/09/2026. Travado por `test_mira_do_primeiro_mob` (removido em 06/10/2026).
- **QUEM IDENTIFICA A VÍTIMA É O SLOT**, lido da memória — o `TARGET_ID`
  publicado é REDE, não portão. Ele só recusa a cura quando existe E não
  bate (aí há prova de que o clique pegou outra pessoa). Exigi-lo para curar
  fez a Fada clicar 357 vezes sem curar ninguém: portão que falha fechado é
  pior que portão nenhum.
- **ELA VOLTA AO PONTO ONDE COMEÇOU** (07/09/2026). A Fada não anda sozinha,
  mas é ARRASTADA: a cura em grupo tem alcance e seguir o time que avança a
  tira do lugar seguro. O ponto é a **primeira posição lida** quando ela
  começa — não há waypoint fora da cave. A conferência tem cadência
  (`fada_ociosa.SEGUNDOS_ENTRE_CONFERENCIAS_DO_PONTO`) e a mecânica é a MESMA
  do APP (`core/volta_ao_ponto.py`).
- **ANDAR EXCLUI SENTAR, e sentar exclui andar.** A tecla de sentar
  interrompe a ordem de andar do minimapa, e a Fada senta a cada giro por
  desenho — então, enquanto ela está voltando ao ponto, o descanso e os
  cuidados de ociosa NÃO acontecem. A marca de "estou indo" dura a cadência
  inteira; sem isso ela mandaria andar e se sentaria 0,1 s depois.
- **ANDAR SÓ COM A FILA VAZIA E FORA DE BATALHA** — o mesmo lugar do laço em
  que ela cuida do pet e da bolsa, e pelo mesmo motivo.
- **FILA COM PEDIDO MAS NINGUÉM ATENDÍVEL AGORA ⇒ ELA SENTA** (27/11/2026,
  `fada_ociosa.sentar_e_esperar`). Na cura contínua quem tem a Cure Spell sai
  da fila filtrada por 8 s e a fila nunca esvazia: sem isso ela passava o
  intervalo de pé. **A histerese da mana (`mana_para_voltar`) vale só para o
  descanso POR FALTA DE MANA** (`_sem_mana`); sentada por ociosidade, ela cura
  no primeiro pedido.
- **EM BATALHA, VIDA CHEIA NÃO APERTA CURA** (usuário, 27/11/2026): segue
  auto-selecionada e volta a curar quando a vida cai; leitura `None` cura.
- **NENHUMA VÍTIMA LEVA MAIS QUE `MAXIMO_DE_TENTATIVAS_POR_VITIMA` CLIQUES.**
  A contagem é POR VÍTIMA, e quem estoura sai da fila e se vira com poção.
  Sem esse freio, qualquer defeito de seleção vira centenas de cliques — e
  o personagem sai andando.
- **A LEITURA DO ALVO SÓ VALE ~150 ms DEPOIS DA AÇÃO.** Medido: 36 a 123 ms
  entre o clique e a memória virar. Perguntar antes disso lê o alvo ANTERIOR.
- **A FADA FICA FORA DA LARGADA**, da macro e da sincronia. Contá-la como
  membro trava o time esperando uma confirmação que nunca vem.
- **AS DUAS BARRAS SÃO A RÉGUA ÚNICA, seja qual for o método.** A primeira diz
  QUANDO precisa de cura (Fada ou poção, tanto faz); a segunda, QUANTO precisa
  atingir para voltar a rodar a macro. Em time valem as do LÍDER; fora de time,
  as da própria conta. A constante fixa de 30% deixou de mandar.
- **A VÍTIMA SENTA NO PONTO INICIAL para esperar a Fada, e NÃO LEVANTA.** Antes
  ela esperava de pé, puxando mob.
- **SENTAR NÃO É UMA TRAVA — o bot SÓ SENTA, nunca aperta a tecla para
  levantar.** Sentado o personagem ataca e age livremente; o estado sai sozinho
  na primeira ação, e o que ele faz é AUMENTAR a regeneração base de vida e de
  mana (regra do jogo, usuário, 01/09/2026). Levantar é pior que inútil: perde a
  regeneração, e como a tecla é interruptor pode SENTAR o personagem na hora de
  reagir. A única leitura de `is_sitting` que sobrou serve para não apertar a
  tecla com ele já sentado. O porquê, e o erro que se repetiu duas vezes, em
  `docs/decisoes/cura-no-app.md` (seção "O bot SÓ SENTA").
- **TENDO FADA DE PÉ, ELA É A ÚNICA FONTE DE CURA DO TIME.** A poção só volta
  quando ela para de bater no mural.
- **A BATIDA SAI DE TODA ESPERA**, não só do topo do laço. Ela ficava só lá, e
  a Fada não volta ao topo enquanto cura: a vítima via 5 s de silêncio e bebia
  poção **enquanto estava sendo curada** (medido em campo, 6 s entre as duas
  linhas do log). Se ela está esperando, está viva — e é a espera que prova.
- **BOLSA E PET SÓ COM A FILA VAZIA E FORA DE BATALHA**, e com CADÊNCIA — não
  a cada giro do laço. A condição é conferida antes de CADA um dos dois, e não
  só na entrada: abrir o inventário com alguém esperando cura mata o alguém.
- **SEM TECLA DE PET, NEM PET NEM BOLSA.** Fada sem pet não cata item, então
  não tem lixo para apagar. Uma condição só porque é a mesma causa.
- **ANTES DE SENTAR, PERGUNTA À MEMÓRIA — e vale para todo lugar que senta.**
  A tecla é INTERRUPTOR: apertá-la com o personagem já sentado o faz LEVANTAR.
  Controle interno não basta, porque ele descreve o que o BOT fez e não o que
  aconteceu: um golpe levanta o personagem sem passar pelo bot, e um relogin
  devolve o estado sem avisar. Já sentado ⇒ não faz nada. Sem leitura, o
  controle interno é tudo o que há.
- **A FADA NÃO FAZ SHUFFLE ANTI-AFK.** Ele mora no executor de macro, e ela
  não roda o executor. A ausência é deliberada: ela passa a sessão parada.
- **EM BATALHA ELA CUIDA DE SI**, não da fila: seleciona-se e cura até sair.
  O time só protege quem está atacando, e quem espera cura não está — a
  proteção com que ela contava não existia na hora em que ela precisava. Quem
  avisa o time é a BATIDA, que carrega o estado de batalha junto.
- **PARA SE CURAR, ELA VOLTA AO SPOT ANTES** (usuário, 22/12/2026), em batalha ou
  fora: longe dos damages a batalha não acaba e ela morre. **SEM TETO de tempo**: só
  se cura no spot (até 2 u). Param a ida a morte, o Parar, a queda, a posição ilegível,
  o spot a mais de 1000 u e, fora de batalha, um aliado crítico. Só no laço próprio
  do APP: a Fada da HH e a do PCP seguem o líder.
- **QUEM ESPERA CURA VOLTA À MACRO enquanto a Fada estiver em batalha.**
  Atacando, o time mata o que está batendo nela — é a forma mais rápida de ela
  voltar a curar.
- **MORTO NÃO É CURADO** e para de rodar o APP (só em time). A Fada ignora e
  segue para o próximo.
- **O PONTO INICIAL DO TIME É O DO LÍDER** — isto INVERTE a regra anterior, e a
  inversão tem trava: só adota se estiver no MESMO MAPA. `_voltar_para_base`
  anda pelo minimapa, e destino fora do raio útil vira clique na borda: no mapa
  errado o personagem anda contra a parede indefinidamente.
- **A GEOMETRIA DO PAINEL É DERIVADA**: primeiro retrato em (28,204) e um passo
  fixo. Nunca cinco literais soltos. O painel encolhe por baixo, e quantos
  slots varrer é "membros − ela" — mas quem confirma é a memória, não a conta.

## HH (Black Wind Camp Dungeon) — `docs/decisoes/hh.md`

- **POÇÃO: NUNCA COMPRA ACIMA DO QUE O USUÁRIO MANDOU MANTER** (13/12/2026, usuário).
  Com `hh.pocoes_manter` > 0, a recompra lê quantas "Healing Potion…" há na bolsa
  (pelo começo do nome: no jogo ela é "Healing Potion (lvl 8)") e compra só os lotes
  de 5 que cabem: manter 20 com 16 na bolsa não compra; com 15 compra 1. Ter a mais
  não importa. Sem leitura, não compra. `0` = o contador de usadas de antes
  (`hh/vendedor._lotes_a_comprar`).
- **LIMPEZA ENTRE BOSSES: SÓ APAGA, NUNCA VENDE, E SÓ QUANDO LIGADA** (14/12/2026,
  usuário). `hh.limpar_entre_bosses` (padrão desligada, caixa na aba HH) roda o
  mesmo `descartar_o_lixo` (pasta `deletar_hh/`, lista `hh.apagaveis`) dentro da
  cave, depois do loot e da cura de cada ponto e ANTES de montar; nunca depois do
  último (a `MANUTENCAO` já apaga ao sair) e sem mexer na cota de
  `precisa_descartar`. Só a HH: é a única cave com vários bosses por run
  (`hh/manutencao.limpar_entre_bosses`).
- **Mana (conta marcada, `potions.cuidar_da_mana`)**: ao entrar na BC/HH,
  no PREPARAR_DENTRO, senta até 100% de mana como a ÚLTIMA coisa a pé: na ordem
  pet -> comida -> vida -> buffs -> mana -> montar (o preparo gasta mana); entre os bosses da HH,
  na ordem pet (se caiu) -> comida (se vencida) -> vida -> mana -> montar
  (montar é sempre o último; comida já montado só se urgente), abaixo de
  `potions.mana_entre_bosses_pct` senta até ele MENOS o que o trajeto seguinte
  garante antes do combate (`cura_entre_bosses.MANA_GANHA_NO_TRAJETO`): o mínimo
  vale na CHEGADA ao próximo boss (usuário, 21/11/2026). Só senta, nunca levanta, nunca
  aperta a tecla já sentado; em batalha ou montado não senta. PCP e Hollow
  ficam de fora (grupo). Desmarcado = como antes. `bot/mana_da_cave.py`.

> **Terceiro ecossistema, aberto em 01/09/2026.** Integração do bot de terceiros
> em Lua/UoPilot (`OutrosBots/HH - cave full - ARVV3N`). O **porquê** de cada
> item, incluindo o que daquele bot foi REPROVADO, está em
> `docs/decisoes/hh.md`.

### O que NÃO pode ser violado

- **Toda conta que o bot roda conserta o vazamento do texto das mensagens de
  sistema** (`core/vazamento_do_chat.cuidar`, junto da reciclagem do chat:
  `Zelador` e aba Entrar em cave). Função nova que peça entrada sem `Zelador`
  tem de chamar os dois.
- **Soltar memória do cliente só com o critério da cópia congelada** (duas
  cópias; bloco em uso, texto exato, nenhum ponteiro para o início). Varrer o
  cliente vivo dá `free` duplo; suspendê-lo arrisca deixá-lo congelado.
- **A varredura só roda em cliente que o bot achou SEM o conserto**
  (`vazamento_do_chat.consertado`, conferido uma vez antes de `aplicar`).
  Cliente já consertado não vazou de novo: refazer a varredura a cada abertura
  do bot custava 34 a 49 s por cliente grande e soltava ~220 KB (13/12/2026).
- **`client.exe` sem thread não é cliente** (é a cópia da limpeza): toda lista
  de clientes filtra.

- **DUPLA (boss 2): parada de 1 s e "andou para atacar, solta"** (usuário,
  24/11/2026, `bot/hh/dupla.py`). Montado no waypoint (408,148), o último antes do
  ponto, fica 1 s parado sem tecla nenhuma (os mobs melee chegam junto). Na luta
  da Dupla, alvo que não é boss e com o qual o personagem andou mais de
  `DESLOCAMENTO_MAXIMO` (2 u, medido) desde que entrou na mira leva só F1, uma
  vez por alvo. Boss pelo nome nunca é solto. Interruptores no topo do módulo.

- **FORA DA CAVE NÃO SE CURA** (usuário, 31/10/2026), **com UMA exceção: a poção
  enquanto disputa a porta** (usuário, 22/12/2026, `cura_entre_bosses.PocaoNaPorta`),
  que nunca espera nem atrasa um pedido de entrada. Fora disso, nem poção, nem luta de emergência, nem aborto de trajeto por HP crítico: os mobs
  da porta são fracos demais para matar. Quem diz dentro/fora é a caixa da
  cave (`mapa_hh.posicao_esta_na_caixa_da_hh`), e o interruptor do
  `Navigator` (`cuidar_da_vida_no_trajeto`) é ajustado a cada volta do laço.
  Ver `docs/decisoes/hh.md`, "Fora da cave não se cura".
- **NA FRENTE DA HH, O MÁXIMO QUE SE ANDA É VENDER E VOLTAR À PORTA** (usuário,
  31/10/2026). Perto da cave (`mapa_hh.ETAPA_PERTO_DA_CAVE`: nome em
  `LUGARES_PERTO_DA_CAVE`, medidos no `data/mundo.jsonl`, ou ao alcance do
  minimapa) VOLTA-SE à porta -- minimapa até `MAP_DISTANCE_THRESHOLD`,
  arredores acima --, nunca pelo caminho do teleporte nem pela Fay. A Fay só
  é procurada em Stone City; fora dela, pedra de volta ou a função desliga.
- **`hh/` NUNCA importa de `bc/` nem de `app/`**, e o contrário também não.
  Travado por `tests/test_ecossistemas.py`, que agora cruza TODOS os pares de
  ecossistema — pasta nova ganha as verificações de graça.
- **TODO IMPORT RELATIVO TEM QUE APONTAR PARA ALGO QUE EXISTE** (02/09/2026,
  `test_todo_import_relativo_aponta_para_algo_que_existe`). É a trava que faltava
  para o refactor de pastas: o teste acima só pergunta *"importa de outro
  ecossistema?"*, e um import que aponta para o VAZIO não cita ecossistema
  nenhum. **Medido:** o `cd2ef2b` subiu `bc/ui_service.py` para
  `bot/ui_do_jogo.py` levando junto um `from . import mapa_bc` escrito dentro de
  uma função — na casa nova o `.` virou `bot/`, onde `mapa_bc` não existe. Como
  o import era LOCAL, o módulo carregava, o bot arrancava e a suíte passava; o
  erro só nascia quando o personagem chegava no ponto e ia clicar num NPC.
  Resultado no log de 02/09: **42 `cannot import name 'mapa_bc'` seguidos** em
  `ENTRAR_NO_COVIL` — o bot dizia "Usando o Altar Stone para entrar no covil" e
  estourava 1 ms depois, sem soltar o clique direito. `sair_da_cave` e a entrada
  da HH usam a mesma função e estavam quebradas do mesmo jeito, ainda sem
  ninguém ter visto. O mesmo teste achou um segundo caso na mesma hora:
  `vendedor.py` com `from ...core.vision` (um nível a mais, sobra da subida de
  `bc/vendor.py`).
- **QUEM SOBE PARA `bot/` PERDE O DIREITO A `mapa_bc`.** `bot/` serve todos os
  ecossistemas: reapontar aquele import para `bc/mapa_bc` teria consertado o
  sintoma e criado a dependência que a pasta existe para proibir. O certo era o
  `core` — `mapa_bc.distancia` já era só um reexport de `core.rota.distancia`.
- **NADA é recriado.** Diretiva do usuário (01/09/2026): *"tudo que já existir no
  nosso BlazesBot você não precisa recriar, apenas utilizar onde necessário."*
  Combate, navegação, painel de arredores, venda, catador, deletador, pet,
  esconder jogadores, time e mural JÁ EXISTEM — a HH usa, não reescreve.
- **Os 66 waypoints são o único ativo insubstituível.** Vieram do bot Lua que
  roda esta cave hoje, em produção. Travados por `test_mapa_hh` (removido em 06/10/2026):
  contagem por trecho, continuidade, clique calibrado em todos, e o ponto de luta
  igual ao último waypoint do trecho.
- **A caminhada até o boss é FLUIDA: não para em nenhum waypoint** (usuário,
  21/11/2026). O próximo waypoint é pedido ANTES de o personagem chegar ao atual
  (tolerância 3 a ~10 u/s = ~0,3 s de folga). Mudança na navegação, na tolerância
  ou na cadência da HH tem de manter isso. A régua: velocidade no intervalo de
  amostra que contém a chegada ao waypoint igual à dos outros intervalos. Medido
  em 21/11/2026: 10,18 u/s nos dois, n=200 e n=833, sonda `observar` a 0,5 s.
  Parada com `cutucadas=0` em lugar variável é lag do servidor (`docs/decisoes/hh.md`,
  "Caminhada dentro da cave: medida lisa").
- **O `via` (clique calibrado) é RESERVA, nunca via principal.** Quem anda é o
  motor de navegação, que calcula a partir da posição ATUAL e sabe destravar. Um
  clique fixo foi calibrado numa posição e, usado de outra, aponta para o lugar
  errado. Ver `core/rota.py`.
- **A área de todo waypoint da HH está MEDIDA** (log de 26/09/2026, 22.701
  leituras): entrada `Happiness Hall Dungeon` (rótulo da tela), depois as salas
  `Visitor Room`, `Cella`, `Main Hall` e `Subway`, que são o que
  `Memory.location()` devolve e moram em `lugares.AREAS_HH`. Waypoint novo nasce
  com `AREA_INTERNA_NAO_MEDIDA` até ser medido; a sequência por trecho é travada
  por `test_as_areas_internas_estao_MEDIDAS_e_travadas`. A retomada da HH
  continua voltando ao waypoint mais próximo: nenhuma sala é apertada, e o
  recuo "volte ao início da área" é da pirâmide do Secret Altar.
- **`Memory.location()` NÃO distingue dentro de fora da HH**, nos dois
  sentidos: na entrada ele devolve o nome de fora (`Black Wind Camp Dungeon`),
  e ao sair segura o da sala — na porta, do lado de fora, `Happiness Hall Main
  Hall` em 2.299 de 2.358 eventos. Quem decide é a coordenada. Travado por
  `test_os_nomes_de_Happiness_Hall_sao_da_TELA_e_nao_do_PONTEIRO`.
- **A ETAPA DA VIAGEM SAI DE NOME + COORDENADA** (`mapa_hh.etapa_pelo_lugar`),
  e a divisão é fixa: a **coordenada** responde "dentro ou fora", o **nome**
  responde "quão longe da cave, do lado de fora". Nenhum dos dois sozinho — o
  nome não separa dentro de fora, e a coordenada não separa as etapas de fora
  porque o teleporte da Fay espalha o ponto de chegada. Lugar desconhecido cai
  em `ETAPA_LONGE` (viagem completa): "não sei" custa uma viagem, nunca um
  clique no lugar errado.
- **"Estou dentro" é respondido pela COORDENADA, não pelo nome do lugar**
  (`mapa_hh.esta_dentro_da_hh`: X e Y positivos). É o que o bot em Lua já fazia
  e o que o usuário confirmou em 03/09/2026 — e é obrigatório, porque o interior
  tem mais de um nome de área. O par de chegada é sempre **(55,33)**, padrão do
  jogo.
- **OS TEMPLATES DA ENTRADA ESTÃO PRONTOS** (03/09/2026) e moram em
  `data/templates/` — não em `entrada/`, que é a pasta de EVIDÊNCIA. Falta um
  só: `link_sell_item.png`, e sem ele apenas a VENDA recusa.
- **Template tem que ser RECORTE, não tela.** O primeiro `link_enter_hh.png`
  entregue tinha 1029×804: um template do tamanho da tela casa em qualquer lugar
  e não localiza nada. Travado por
  `test_o_template_e_um_RECORTE_e_nao_uma_tela`.
- **A CÂMERA vai para a pose padrão antes de todo clique posicional** — preparo
  da run, cada trecho de waypoints, a ida da Fada à porta e a ida ao vendedor.
  Os `via` calibrados de cada waypoint foram medidos nessa pose, e é nas curvas
  onde o cálculo falha que eles entram.
- **A coordenada de link de diálogo NÃO transfere entre NPCs.** Medido:
  o `vendor_sell_tab` da BC cai 35 px abaixo do "Sell Item" do vendedor da HH,
  porque a posição dos links depende de quantas linhas o NPC escreve antes deles.
  Link de diálogo se acha por IMAGEM — `_onde_clicar_no_link_de_vender` é gancho.
- **`Happiness Hall` é o nome da INSTÂNCIA, não do lugar.** A zona é
  `Black Wind Camp Dungeon`, que é o que a memória devolve. Confundir os dois
  faria a validação de lugar rejeitar a leitura.
- **A HH e a BC nunca rodam juntas.** O despacho é `APP → HH → BC`, com ordem
  fixa: marcar as duas roda a HH, e o log diz isso. Ligar a HH com o BC rodando
  devolve o controle no próximo ponto seguro.
- **O destino do Fay é `West Suburb of Stone City`, e ele SÓ APARECE ROLANDO a
  lista.** A rolagem é um PASSO conferido pelo aparecimento do link — nunca um
  número fixo de cliques na seta. Clique cego na seta é o vício do bot Lua.
- **Não se clica de fora do ponto de conversa.** O painel de arredores caminha
  até PERTO da `Mutual Quest Woman` (-358,-289); a conversa é em (-342,-288). É o
  mesmo defeito já medido na BC em 25/08/2026, quando o clique a 2 passos pegou o
  White Eagle.
- **O ÚLTIMO PASSO ATÉ UM PONTO DE CONVERSA É PELO MINIMAPA, NÃO PELO PAINEL**
  (14/09/2026, `UIService.garantir_coordenada_da_entrada`). A entrada da BC era
  a única que corrigia o desvio **repetindo o painel de arredores**, com a
  justificativa de que ele *"comprovadamente pousa no ponto certo"*. **A medição
  derrubou isso:** no log ele pousou FORA **34 vezes** — de 4 a 12 unidades,
  mediana **6**, contra `TOLERANCIA_DO_NPC_DA_ENTRADA = 2` —, e em 2 delas as
  três tentativas se esgotaram sem corrigir; o usuário achou o bot parado sem
  conseguir entrar. Repetir o painel é repetir a ferramenta que acabou de errar.
  - **A outra razão daquela decisão CONTINUA válida** e é o que define o
    remédio: *"caminhar por coordenada usa clique no chão, que é o que desloca o
    personagem"*. Por isso a correção **não** é clique no chão —
    `encostar_no_ponto` anda pelo **minimapa** (`nav.goto(usar_mapa=False)`),
    que é ordem de andar, não clique na cena 3D.
  - **É a peça que o altar, a saída, a Fay e o vendedor já usam.** A Fay tem o
    defeito IDÊNTICO documentado desde 25/08: *"o painel caminha até PERTO, ele
    aceita folga por construção"*. A entrada era a que faltava.
  - **O painel fica como RESERVA**, para quando o personagem está longe de
    verdade — ali o minimapa iria clique por clique.
  - `TENTATIVAS_DE_ENCOSTAR_NA_ENTRADA = 2` (um clique de minimapa alcança ~17,6
    unidades e o pior caso medido foi 12) e `TETO_POR_TENTATIVA_NA_ENTRADA = 2.5`
    — TETO, não gasto: quem encerra é a chegada. Travado por
    `test_coordenada_exata_da_entrada` (removido em 06/10/2026).
- **A cave PRECISA de reset** (regra do jogo): sem desfazer e refazer o time os
  bosses não renascem. Dois modos: **HH solo** (igual à BC — reset aceita, o farm
  entra, o time é desfeito) e **HH + Fada** (as duas entram, a Fada acompanha e
  cura, e o desfaz-refaz acontece FORA, depois de sair).
- **A HH RODA SÓ SOZINHA desde 06/10/2026** (`HH_COM_A_FADA = False`): a
  normalização do modo devolve "solo" na leitura do config e no Salvar, e o
  campo "Modo" saiu da aba HH. O código da HH + Fada continua; religar é o
  interruptor MAIS o campo de volta na tela. Porquê: `docs/decisoes/hh.md`.
- **A CONTA de reset é UMA por conta logada, e não uma por cave**
  (`AccountSettings.reset_nick`, 08/09/2026). O que é da HH é o MODO (solo ou
  fada). Dois campos criavam três estados impossíveis, e um deles custou uma HH
  rodando sem time em laço — ver `docs/decisoes/reset-de-time.md`, Decisão 8.
- **A HH NÃO ENTRA com o reseter offline**: trava no `_garantir_o_time`, depois
  de conferir o time e antes do convite. É a MESMA trava do BC
  (`bot/espera_do_reseter.py`) — o que é de cada cave é ONDE ela fica. Entrar
  sem reset joga fora o teleporte, a travessia e a run inteira.
- **A Fada é uma peça só, em `bot/fada.py`.** Ela cura de onde está e não sabe
  andar. Quem viaja, entra na cave e segue o líder é `bot/hh/fada.py`, que a
  COMPÕE: um giro do laço de cura (`_uma_volta`) é chamado de dentro do laço de
  seguir. **As duas na MESMA volta** — dois laços concorrentes na mesma conta
  seriam duas mãos no mesmo teclado.
- **No modo HH+Fada, o ciclo de time é do LÍDER.** A Fada só acompanha. Duas
  contas decidindo desfazer o mesmo time é uma corrida cujo resultado é um time
  desfeito no meio da cave.
- **A tecla de SEGUIR nasce vazia**, porque o cliente não tem atalho padrão para
  o follow. Vazia = não configurada: a Fada avisa uma vez e continua curando de
  onde está. Chutar um padrão faria ela apertar algo que faz outra coisa.
- **O vendedor é o `Roaming Apothecary`, fora da cave** — a venda da BC com outro
  NPC. Isso é dado de rota, não módulo de venda novo.
- **O CLIQUE DIREITO DA SAÍDA TEM ANEL DE TENTATIVA** (`hh.md` §30,
  `core/halo.py`): a mira medida primeiro e, só se ela falhar, os oito vizinhos
  a 14 px. **Duas travas obrigatórias:** para no diálogo aberto (senão clica
  dentro dele) e para assim que a POSIÇÃO muda (clique no chão faz o personagem
  andar, e o vizinho seguinte já vale para outra cena). Ligado só na SAÍDA —
  uma vez por run; na rajada de entrada seria multiplicar o que já funciona.
- **VENDER E ENTRAR SÃO DOIS PONTOS** (`hh.md` §29): vende-se parado em
  `PONTO_DA_VENDA` (−343,−294) e entra-se de `PONTO_DA_ENTRADA` (−342,−288), a
  ~6 unidades. **Depois de vender, VOLTA para a entrada** — `tentar_entrar_na_hh`
  recusa o clique de fora dela, e sem a volta a rajada inteira passa sem um
  clique sair. O clique direito no vendedor (`coords.hh_vendor_npc`) foi medido
  DO PONTO DA VENDA: os dois números andam juntos e nenhum se ajusta sozinho.
- **A VENDA TEM DOIS GATILHOS, E A BOLSA NÃO É UM DELES** (`hh.md` §27): a
  **largada** (na porta, uma vez por vez que o farm é ligado, incondicional) e a
  **cota de runs** (`hh.vendor.runs_before_selling`, na `MANUTENCAO`). Leitura de
  quantidade de item na bolsa INFORMA (log e diagnóstico); não DECIDE.
  **Exceção (30/11/2026, BC e HH):** com `VAGAS_PARA_VENDER` (5) casas livres ou menos, lidas PELA LUA (`core/bolsa_pela_memoria.poucas_vagas`, medida em 11 contas), a venda sai antes da cota. A cota segue o principal.
- **A ordem é VENDER e depois DELETAR**, nos dois momentos (`hh.md` §25 e §27):
  a venda tira o volume maior de uma vez, e a deleção — que é item a item por
  template — varre uma bolsa curta.
- **A HH vende pelo SLOT DA HH** (`hh.vendor.sell_start_slot`), entregue por
  `VendedorDaHH._config_da_venda`. `ctx.settings.vendor` devolve o da BC, e ler
  dali fazia a HH vender pelo número da outra cave (`hh.md` §28). A proteção dos
  itens bons é GEOMÉTRICA: slot errado vende o EQUIPAMENTO.
- **O SLOT INICIAL DA VENDA VAI DE 1 A 24, nas duas caves** (`ULTIMO_SLOT_DE_VENDA`,
  o fim da janela de venda). A ponte web grava já limitado
  (`normalizar_slot_de_venda`) e a tela não aceita mais que 24; o
  `validate()` continua recusando iniciar com um valor fora disso.
- **Sem a janela de venda LOCALIZADA na tela, não se clica na grade.** Tendo o
  template da âncora e não a achando, `_ponto_do_slot` devolve `None` e a venda
  encerra: o clique cairia na cena 3D e faria o personagem ANDAR para longe do
  ponto de onde os cliques no vendedor funcionam. Sem o template, segue pelas
  coordenadas calculadas — aí não há o que perguntar.

#### Decisão de cave NÃO mora em código compartilhado (06/09/2026)

> **Regra do usuário:** *"tem decisões que só servem para um, mas para o outro
> não, então vão ter funções que até podem ser compartilhadas, mas tem funções
> que não devem ser compartilhadas"*.

- **NO BC NÃO SE DESMONTA ANTES DO WAYPOINT DOS GUN WITCH.** No caminho do
  covil os mobs são para **ignorar**. Travado por
  `test_montaria_do_bc_no_caminho` (removido em 06/10/2026).
- **FORA DE COMBATE E SEM MONTAR HÁ 10 s: O BOT ANDA 6 UNIDADES** (06/09/2026,
  `_passo_para_destravar_a_montaria`). Relato do usuário: *"às vezes ao tentar
  ativar a montaria o jogo fica cancelando sozinho... o fato de andar desbuga
  esse problema"*. **Medido:** dos 26 episódios de "Montaria confirmada depois
  de Ns insistindo" (mediana 40 s), **23 tinham combate** — já cobertos por
  `limpar_o_combate` — e **3 não tinham**: 9 s, 13 s e 35 s. O de 35 s é o
  retrato: parado em (423, 53), dentro da cave, fora de combate, 35 s de tecla
  sem efeito, e então a montaria sobe sozinha. Insistir mais não resolve — a
  tecla já saía a cada `INTERVALO_REMONTAR`; faltava mudar o ESTADO.
  - `SEGUNDOS_ANTES_DE_CUTUCAR = 10.0` e `PASSO_PARA_DESTRAVAR_A_MONTARIA = 6`,
    os dois números do usuário. O passo é minúsculo de propósito: ~17,6 unidades
    é um clique de minimapa e 7 é a tolerância do waypoint — **6 cabe DENTRO da
    tolerância** e não tira o personagem do ponto.
  - **UM passo por intervalo, não um por ciclo** — passo demais tira do ponto e
    o remédio vira o problema. **A direção GIRA** (`BUSSOLA`): sempre para o
    mesmo lado, uma parede faria todo passo falhar calado.
  - **EXIGE `in_battle() is False`**, confirmação POSITIVA e não `is not True`:
    andar puxa mob, e em combate quem resolve é o golpe. "Não sei" mantém o
    comportamento antigo (insistir na tecla).
  - **O passo é CONFERIDO** (`_clicar_offset_e_verificar` mede a posição antes e
    depois), não é clique no escuro. Travado por
    `test_passo_para_destravar_a_montaria` (removido em 06/10/2026).
- **ATRIBUTO COM NOME DE MÉTODO APAGA O MÉTODO** (06/09/2026). `Navigator.
  __init__` guardava `self._dentro_da_cave = False` e depois nasceu um método
  homônimo: `self._dentro_da_cave()` virava `False()` — **55 `TypeError` no
  log**, derrubando `CURAR` e `ATE_O_ALTAR` para `RECUPERAR` sempre que o portão
  chegava no ciclo de `CICLOS_ANTES_DE_IR_A_PE`. O atributo era escrito e nunca
  lido. Travado genericamente por `tests/test_init_nao_sombreia_metodo.py`, que
  cruza por AST os `self.X = ...` do `__init__` com os métodos da classe.
- **UM GANCHO POR PERGUNTA, NÃO POR FUNÇÃO.** `destravar_o_combate` e
  `matar_quando_o_trajeto_trava` chamam a MESMA função (`limpar_o_combate`) e
  mesmo assim são dois, porque respondem a perguntas diferentes:

  | gancho | pergunta | quem liga |
  |---|---|---|
  | `destravar_o_combate` | *"não consigo MONTAR porque estou em batalha"* — matar é a única saída, o jogo recusa a montaria em combate | **as duas** caves |
  | `matar_quando_o_trajeto_trava` | *"estou montado, andando, e sem progresso"* — matar é **escolha** | **só a HH** |

- **GANCHO DE POLÍTICA NASCE DESLIGADO.** Foi por não ser assim que o BC
  regrediu: em 04/09 a matança da HH entrou direto no laço de deslocamento
  compartilhado, e em 06/09 o log da fase `ENTRAR_NO_COVIL` mostrou
  *"Desmontando antes da luta de destravar (andar até (242,22))"* seguido de
  *"NÃO DESTRAVEI em 60s: 9 morte(s), 8 TAB, 176 golpes"* — sessenta segundos
  e nove mobs, a pé, num corredor que era para atravessar.

#### Navegação presa — vale para as DUAS caves (`navegacao.md`, 04/09/2026)

- **MANOBRA QUE ANDA ZERO UNIDADE NÃO É MANOBRA.** O destravamento descarta o
  candidato que já está dentro da tolerância de chegada, e devolve `None`
  quando não sobra nenhum. Fingir sucesso ali zerava o contador de travas do
  chamador e produziu **4 min 10 s** num ponto só. A régua do filtro é a mesma
  da tentativa (`_tolerancia_do_candidato`) — nunca duas cópias.
- **SEM PROGRESSO E EM BATALHA: MATA.** O jogo prende o personagem em combate e
  nenhum clique de minimapa resolve. `destravar_o_combate` deixou de ser só do
  portão da montaria. Matar vem **antes** do teto e da manobra: matar é
  continuar, e a HH tem mobs a matar junto com os bosses.
- **FICAR PRESO TEM PRAZO: 30 s** (`TETO_PRESO_NO_MESMO_PONTO`). Conta só tempo
  inútil — matar e avançar zeram o relógio. Estourado, o controle volta para a
  rotina: enquanto a navegação insiste, o `_guard()` não roda, e Parar e
  watchdog ficam sem resposta.
- **O PONTO DO BOSS É O FIM DO CAMINHO DE CADA TRECHO.** Os dois são declarados
  separados e já divergiram (04/09: um waypoint comentado, o ponto apontando
  para ele). A diferença coube na tolerância e o defeito não apareceu como
  erro — apareceu como o bot insistindo num waypoint que não existia mais.
  Travado por `test_o_ponto_do_boss_e_o_FIM_do_caminho_de_cada_trecho`.

#### O que a sessão de 04/09/2026 fixou — o porquê medido em `hh.md` §13

- **`FarmDesligado`, `StopRequested` e `Disconnected` são tratados ANTES do
  `except Exception`** no laço da HH. Ordem de `except` aqui é semântica: o
  geral na frente engoliria os três sinais que não são defeito. `Disconnected`
  pode ser capturado, mas só para `raise` seco.
- **Nenhum clique de entrada sai depois de o personagem já ter entrado.** O par
  de cliques não é atômico (180–420 ms de espera do diálogo no meio), e dentro
  da cave o mesmo ângulo é o NPC de SAÍDA — o bot entrava e saía na mesma volta.
  A conferência é ENTRE os dois cliques (`ainda_vale`), não só antes do par.
- **TODO ESC DO BOT PASSA POR `largar_a_mira`** (07/09/2026). ESC sem mira abre
  o **MENU DO SISTEMA**, e ele atravessa a run: **os 3 episódios de "saída da
  cave travada" que o log mostra por inteiro foram TODOS precedidos, ~2,5 min
  antes, por `_travar_no_alvo_proibido` apertando ESC às cegas** no waypoint dos
  guardas. A janela sobreviveu à luta do boss e engoliu o clique direito no
  Skull Herald — **305 cliques que não abriram o diálogo** contra 267 saídas
  concluídas. A trava existia desde 06/09 e este chamador tinha ficado de fora,
  e era justamente o que aperta no instante em que o alvo pode ter acabado de
  sair. Travado por `test_janela_na_saida` (removido em 06/10/2026).
- **CLIQUE ENGOLIDO É EVENTO DE JANELA, E O GUARDA VALE PARA OS SEIS PARES**
  (`INTERVALO_DO_GUARDA_DE_JANELA = 3.0`). `desobstruir_a_cena` existia e era
  chamada em UM lugar só — a entrada. Agora o funil
  (`_clicar_no_npc_e_no_link`) limpa a cena **quando o diálogo não abre**, então
  a tentativa seguinte encontra a tela limpa: cobre link da cave, Altar Stone,
  saída, Rich e a entrada da HH de uma vez.
  - **NA FALHA, e não antes do clique**: `desobstruir_a_cena` documenta que o
    guarda é POR EVENTO e não por clique, porque a disputa da entrada dispara
    dois cliques por segundo. No caminho feliz não custa nada.
  - **ESTRANGULADO a 3 s**, porque janela não aparece sozinha: entre duas
    tentativas separadas por segundos nada mudou. Uma captura (~10 ms) a cada
    3 s é 0,3% do trecho, contra uma por tentativa.
  - **O guarda da entrada continua onde estava** — antes da rajada. O novo é a
    segunda linha de defesa.
- **NÃO SE CHEGA NO WAYPOINT DO BOSS COM A MIRA PRESA** (02/09/2026,
  `combate.largar_a_mira`, chamado no fim de `_do_guardas`). O cadáver do último
  Gun Witch fica selecionável por 7 a 13 s (medido), então `target_id != 0` na
  saída da fase é o caso NORMAL, não a exceção. **O ESC SÓ SAI COM ALVO
  CONFIRMADO NA MEMÓRIA** — sem mira o ESC abre o MENU do jogo, e menu aberto
  engole o clique na cena 3D (`docs/decisoes/janela-na-frente.md`).
  `id_do_alvo() is None` ("não sei") **não aperta nada**. Teto de
  `TENTATIVAS_DE_LARGAR_A_MIRA = 2`, porque o ESC também fecha janela aberta;
  `TETO_PARA_A_MIRA_CAIR = 0.60` é o mesmo teto medido das ações de UI do
  cliente. Falhar **não trava a run**: registra e segue. Roda DEPOIS de
  `curar_antes_do_boss` (que pode sentar) e FORA do `if/else`, para cobrir também
  o desfecho que não fechou pela flag. Travado por `test_largar_a_mira` (removido em 06/10/2026).
- **O NOME DO ALVO NÃO É CONFIÁVEL O BASTANTE PARA SER JUIZ ÚNICO** (auditado em
  02/09/2026 sobre 1.160.883 linhas de log). Das 1.390 leituras do portão de
  nome: **701 `ilegivel` / `lido=nada` (50,4%)**, 619 `'Gun Witch'`, 62
  `'Cemetery Guard'`, 7 `'Blaze Skull Marshal'` — e **uma leitura corrompida,
  `'PDtery Guard'`**, que é `'Cemetery Guard'` com os dois primeiros bytes
  trocados. Três consequências:
  - **Filtro estrito de nome ("só ataca se ler o nome certo") está PROIBIDO.**
    Com metade das leituras ilegíveis ele para o golpe em metade dos ciclos —
    exatamente o defeito medido em 26/08 ("sobrou 1 Gun Witch de pé e o bot
    parado") que `SO_O_ALVO_PROIBIDO_PARA_O_GOLPE` corrigiu.
  - **A TELA continua como reserva do alvo proibido** (`cemetery_guard.png`).
    Tirá-la deixaria a trava cega em metade das leituras. Duas fontes que falham
    por motivos diferentes é a única redundância que vale algo.
  - **A leitura corrompida é o achado mais grave**: não é uma falha, é uma
    string plausível e ERRADA. Ela desqualifica igualdade de nome como veredito
    único, e é por isso que o portão compara por `in` e trata `[]` como
    `ilegivel` em vez de "alvo errado".
- **O TAB É CONFIRMADO PELA TROCA DO ID, NÃO POR SLEEP** (06/09/2026,
  `core/target_hybrid.esperar_o_alvo_trocar`). Era `press(0,15) + tick(0,6)` =
  **750 ms fixos por morte, com o laço inteiro parado** — nenhuma skill sai ali.
  Medido em 274 mortes do log: mediana de 760 ms da detecção até o TAB, **204
  delas (74%) entre 0,70 e 0,85 s**, ou seja exatamente `press + tick`. Agora
  pergunta de 10 em 10 ms e devolve no instante em que o jogo troca o id.
- **A CARÊNCIA DE 2,4 s SÓ VALE QUANDO A TROCA NÃO SE CONFIRMA.** Ela nasceu de
  um problema de TELA ("o quadro do alvo novo leva um instante para desenhar");
  a leitura vem da MEMÓRIA desde 25/08 e o id já é conferido. Confirmada a
  troca, vale a **cadência normal (0,15 s)** — e **não zero**: zerar fazia a
  leitura seguinte sair no passo do laço (50 ms), e com uma leitura de morte
  presa em `True` isso queima TAB na velocidade do laço (medido no dublê: 12 TAB
  em 3 s). A trava por identidade de `MorteDoAlvo` barra o MESMO id, não uma
  pilha de cadáveres com ids diferentes.
- **A CARÊNCIA NUNCA PROTEGEU DE BATER NO CADÁVER** — não olhar não é proteger.
  Quem protege é a trava por IDENTIDADE. Confundir as duas foi o que manteve
  2,4 s de cadáver na mira, que é o "stuck on corpse" relatado.
- **AS DUAS HIPÓTESES SOBRE O PONTEIRO ESTÃO REPROVADAS** (bancada de ponteiros,
  01/09/2026, `Teste-Ponteiros/RESULTADOS.md`): o HP **não** congela no último
  valor (nome e vida vêm 321/321 e 361/361 quando o alvo é reconhecido) e a
  morte **não** desaloca a instância — o oráculo varreu 912 MB de heap nos 6
  casos de falha e achou o objeto **em 6 de 6**, com `hp=0/100` legível no
  cadáver. Frase do relatório: *"a detecção de MORTE sempre funcionou. O erro
  vive só no meio da luta."*
- **Cave sem alvo proibido é caso legítimo.** `NOME_DO_ALVO_PROIBIDO` nasce
  `None` e só a BC o preenche; sem nome, o veredito é `bate` e **não**
  `acabaram` — `acabaram` encerraria a luta na primeira leitura, sem um golpe.
- **Toda rotina com `Navigator` + `CombatEngine` LIGA `destravar_o_combate`.**
  Sem isso o portão da montaria detecta a batalha e só sabe insistir na tecla
  contra uma recusa do jogo. Custou 41 s à HH e 24 min à BC, em datas
  diferentes, pelo mesmo motivo.
- **Fora do ponto do boss e EM BATALHA: mata, não anda.** Voltar para
  `ATE_O_BOSS` exige montaria, e em batalha o jogo recusa montar — é beco sem
  saída. `in_battle() is True`: ilegível não autoriza sair batendo.
- **No meio da cave só a MONTARIA é garantida.** Buff, poção e comida exigem
  estar a pé, e a pé no meio da cave é o trem de mobs encostando. O portão é
  `acabei_de_entrar` (55,33 ± `rota.NA_ROTA`).
- **A saída não clica de fora do ponto.** (527,124) e clique (626,526),
  remedidos em 04/09 porque a montaria entrava na frente do NPC. Sete unidades
  de folga bastam para o clique pegar OUTRO NPC que fica por perto.

#### O que a sessão de 03/09/2026 fixou — o porquê medido em `hh.md` §12

- **FORA DA CAVE NÃO SE PREPARA NADA QUE EXIJA ESTAR A PÉ.** Buff, poção e
  comida de pet moram em `PREPARAR_DENTRO`. Regra do usuário, e é a mesma que a
  BC segue desde 25/08/2026: montado o jogo IGNORA a tecla sem devolver erro, e
  entrar é disputado — durante a espera o personagem regenera de graça. **A
  única exceção é o PET**, conferido uma vez ao CHEGAR na porta, e **fora** do
  laço de tentativas (a rajada pode dar centenas de leituras por minuto).
- **A COMIDA DO PET É A SEGUNDA EXCEÇÃO, E TEM PRAZO** (13/09/2026). Ela espera
  o `PREPARAR_DENTRO` como todo o resto — mas só até 15 min de atraso
  (`LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS`). Passado isso é dada ONDE O BOT
  ESTIVER, pagando o desmonte. Medido: 46 min presos em `ATE_A_PORTA` deixaram o
  pet da `conta01` 77 min sem comer num intervalo de 50, e ele quase sumiu. Ver a
  seção "Pet (obrigatório)" e `docs/decisoes/comida-do-pet.md` §II.
- **O PET é conferido nos DOIS lados da tela de carregamento** — na porta e no
  preparo de dentro. A repetição é de propósito: é ali que ele some.
- **A CURA TEM TRÊS MOMENTOS, e só três:** a entrada (`curar_ao_entrar`,
  `potions.hp_pct`), a cura ENTRE OS BOSSES — depois de cada ponto menos o
  último, fora de batalha e ANTES de montar, de `hh.cura_abaixo_pct` até
  `hh.cura_ate_pct` (`hh/cura_entre_bosses.py`, 25/10/2026; substituiu o top-up
  de 50% ao chegar, `curar_antes_do_boss`, que segue só na BC) —, e a
  emergência. Em batalha a HH não cura. Sentar entre os bosses foi REMOVIDO —
  sentar já tinha sido medido e reprovado na BC.
- **DEPOIS DO ÚLTIMO BOSS NÃO SE CURA, nem em emergência** (usuário,
  30/10/2026): a cave acabou e a cura vem na entrada seguinte. A SAÍDA desliga
  `Navigator.cuidar_da_vida_no_trajeto` (sem poção nem aborto por HP) e o
  RECUPERAR pula `_curar_em_emergencia` quando `progresso.acabou()`.
- **PARA CURAR TEM QUE ESTAR FORA DE BATALHA, e a saída é MATANDO**
  (`limpar_o_combate`). Escolha do usuário entre pular, esperar e matar. A
  emergência usa `potions.emergency_pct`, **não** o limiar normal: os mobs da HH
  são fracos e o normal faria a run passar o tempo bebendo. Não sair de batalha
  no teto **não trava** — a cura fica para a volta seguinte.
- **A NATUREZA DE CADA PONTO MORA NO MAPA, e a rotina obedece.** Não pode haver
  `if rotulo == "..."` na rotina. Pontos 1 e 3 são pacotes de mobs **ranged**:
  sem AoE (a skill de área é de curta distância e passa embaixo deles) e com o
  ritual `limpar_o_combate`. Pontos 2 e 4 são boss, com AoE e
  `lutar_contra_um_boss`.
- **O TAB de um ponto tem UM dono.** Zero no pacote porque quem o dá é o próprio
  `limpar_o_combate`; zero no boss único porque trocar de alvo perde dano; dois
  na Dupla porque sem ele o segundo boss nunca é adquirido.
- **CINCO SEGUNDOS PARA ENGAJAR, em qualquer ponto de batalha — inclusive o do
  boss.** Não engajou, o bot segue. É o que torna barato refazer um trecho
  depois de uma morte. **Custo aceito pelo usuário e registrado:** um boss vivo
  que demore mais de 5 s é pulado, e o log diz isso em voz alta.
- **VOLTA-SE AO PONTO depois de matar.** Mob ranged não vem até o personagem, e
  começar o trecho seguinte fora do waypoint faz a retomada escolher índice
  errado.
- **O PROGRESSO DOS BOSSES É VOLÁTIL E ZERADO AO SAIR DA CAVE.** O desfaz-refaz
  do time ressuscita os quatro; lembrar entre entradas faria o bot pular sala
  cheia. Dentro da mesma ida, a retomada respeita o **trecho em andamento** — os
  quatro trechos se cruzam no mapa, e escolher pela distância refaria bosses já
  mortos.
- **CAIR NÃO PODE JOGAR FORA O PROGRESSO DA RUN.** `RECUPERAR` não zera o
  trecho; quem decide por onde continuar é `_retomar_dentro_da_cave`.
- **A HH SEGUE A ESTRATÉGIA DE DISPUTA DO BC**: uma hora de teto, 25 ms entre
  tentativas e confirmação própria de 0,06 s (a BC mantém 0,25 s); volta à
  coordenada ao derivar e redescobre o NPC **só** na falha mecânica; instância
  cheia é a razão normal de não entrar.
  Estourar o teto volta para `ATE_A_PORTA`, não para `RECUPERAR`.
- **SAIR DA CAVE É FALAR COM O `Servant Child`**, achando "Leave Happiness Hall"
  por template e confirmando pela POSIÇÃO (-342,-288). Andar até (529,119) e
  declarar a run concluída deixava o personagem dentro. Os três cliques cegos do
  Lua estão REPROVADOS: clique que erra o NPC cai no chão, e clique no chão faz
  o personagem andar para fora do ponto de onde o NPC é alcançável.
- **`WAYPOINTS_QUE_BLOQUEIAM` ≠ `WAYPOINTS_PROBLEMATICOS`.** O primeiro é sobre
  MOBS que barram a passagem (só (232,188) hoje, e só se limpa **se o combate já
  começou**); o segundo alarga a tolerância onde a geometria não deixa encostar.
  Valem para o mesmo ponto hoje, e é por isso que misturá-los seria fácil e
  errado.

### Promoções que a HH forçou — dependência cruzada

Mexer nestes mexe nos DOIS ecossistemas:

**A LARGADA FORA DA ROTA** (21/10/2026, pedido do usuário). Ao ligar o BC ou a
HH, `RotinaDeCave._voltar_a_rota_na_largada` pergunta à cave se está fora de
qualquer rota (BC: lugar fora de `LUGARES_DA_ROTA`/`AREAS_BC` e fora de Stone
City; HH: etapa "longe" e fora de Stone City). Fora: `voltar_para_a_cidade`
(`bot/retorno_a_cidade.py`, que subiu da BC — Guild Token primeiro, que sempre
leva a Stone City e só falha em recarga; depois o Return Charm). Desde
11/12/2026 os dois saem PELO JOGO (`uiItemReleaseItem`, `RETORNO_PELO_JOGO`) e
a tecla é reserva; item que o jogo não mostra na bolsa não é tentado.
Nada funcionou: AVISA (a conta fica PARADA na aba Contas, com o motivo) e
DESATIVA a função da conta. SÓ NA LARGADA (o SITUAR volta a cada falha e
gastaria pedra em laço); nome ilegível ou personagem morto não decidem.

**MEXER EM QUALQUER UM DESTES MEXE NAS DUAS CAVES.** Todas feitas em
01–02/09/2026.

| módulo | veio de | o que NÃO subiu, e por quê |
|---|---|---|
| `core/rota.py` | `bc/mapa_bc.py` | as rotas em si (dados de duas caves diferentes) e o reconhecimento de lugar da BC (caixa da cave) |
| `core/stone_city.py` | `bc/mapa_bc.py` | o **Rich Man** — vendedor é escolha do ecossistema, não da cidade |
| `bot/navegacao.py` | `bc/navigation.py` | as rotas, as áreas apertadas, os textos de busca |
| `bot/ui_do_jogo.py` | `bc/ui_service.py` | quais NPCs, quais links, quais coordenadas |
| `bot/combate.py` | `bc/combat.py` | as FASES, a trava do Cemetery Guard, o Package Courage |
| `bot/vendedor.py` | `bc/vendor.py` | o Rich Man, a volta para a cidade (pedra/token), a compra de suprimentos |
| `bot/hotbar.py`, `bot/velocidade.py` | `bc/` | nada — subiram inteiros, sem alteração |
| `bot/fada.py` | `bc/`→ não: de `app/fada.py` | o DESLOCAMENTO — esta Fada cura de onde está; quem viaja e segue é `bot/hh/fada.py` |

### O CRITÉRIO, e ele é uma pergunta só

*O que este módulo IMPORTA?*

- não importa nada de `bot/` ⇒ cabe no **`core/`** (`rota`, `stone_city`);
- recebe `BotContext` ⇒ vai para **`bot/`**, porque `core/` importar de `bot/`
  inverteria a dependência e tiraria a reusabilidade do core.

**"Parece genérico" NÃO é o critério.** O relatório inicial da HH mandou
navegação, combate e UI para o `core/` exatamente por esse raciocínio, e estava
errado — os três recebem `BotContext`. Ver `docs/decisoes/hh.md`, seção 8.0.

### Como um ecossistema pede um dado da cave a um motor compartilhado

**INJETA, nunca importa.** Travado por
`test_o_sistema_nao_depende_de_ecossistema_nenhum`, que reprova qualquer arquivo
de `bot/` que importe de `bc/`, `app/` ou `hh/`. O supervisor é a única exceção,
porque ESCOLHER qual ecossistema roda é a função dele — e um segundo teste trava
essa lista em um nome só.

Três formas, todas em uso:

| forma | exemplo | quando |
|---|---|---|
| o mapa no construtor | `Navigator(ctx, mapa_hh)` | o motor pergunta uma coisa ao mapa (`tolerancia_do_waypoint`) |
| atributo de classe | `NOME_DO_ALVO_PROIBIDO` | a resposta é um dado, e `None` é resposta válida |
| gancho com padrão neutro | `_esta_fora_da_cave()`, `_no_ponto_do_vendedor()` | a resposta exige lógica; o padrão nunca bloqueia |

E o padrão neutro é regra: **"não sei" não bloqueia.** Não curar dentro da cave
mata o personagem; um desmonte a mais fora dela custa alguns segundos.

### A armadilha da reexportação — medida, não teórica

`from ..combate import USAR_IMAGEM_DA_FASE_2` **copia o valor no import.** Trocar
o interruptor no motor não chega ao ecossistema, e ele segue com a cópia, em
silêncio. Foi o que `test_desligado_nao_le_a_tela` pegou: a leitura de tela
desligada no motor continuou acontecendo.

**Interruptor entra QUALIFICADO POR MÓDULO** (`combate.USAR_IMAGEM_DA_FASE_2`),
para existir um valor só. A forma `X as X` só vale para nome que não muda em
tempo de execução — classe, função, constante de dado.

**`core/` vs `bot/` não é escolha de gosto.** `core/rota.py` é função pura sobre
coordenadas e cabe no `core/`. Navegação, combate e UI recebem `BotContext`, que
mora em `bot/` — pôr no `core/` inverteria a dependência e tiraria a
reusabilidade do core, e `tests/test_ecossistemas.py` reprova. `bot/` é a camada
que o `CLAUDE.md` já define como *o SISTEMA — serve todos os ecossistemas*.

**Cada mapa injeta seus dados, a regra é uma só.** `mapa_bc.onde_retomar` e
`mapa_hh.onde_retomar` são invólucros de uma linha sobre `core.rota.onde_retomar`.
A BC passa `AREAS_APERTADAS`; a HH **não passa**, porque a área dela é marcador —
e mandar o bot voltar ao início da área sobre um marcador o devolveria ao
waypoint 1 da cave a cada escorregão.

## PCP (Purple Cloud Palace) — `docs/decisoes/pcp.md`

> **Quarto ecossistema, aberto em 15/10/2026.** Irmão do BC e da HH: reaproveita
> teclas, poções, Fada, time, mural, morte/reviver e Estatísticas; só o que não
> tem equivalente mora em `PCPConfig`. O **porquê** de cada item e os números a
> medir no 6400 estão em `docs/decisoes/pcp.md`.

### O que NÃO pode ser violado

- **PCP nunca importa de `bc/`, `hh/` ou `app/`**, e o comum desce para `bot/`
  ou `core/` pelos imports (`tests/test_ecossistemas.py`).
- **A coleira do PCP é do PCP** (`bot/pcp/coleira.py`, raio 4, ANDA EM BATALHA);
  o APP continua com `core/coleira_do_ponto` e `ANDAR_SO_FORA_DE_BATALHA`. Mexer
  numa não mexe na outra. Ela só LÊ o `core/` (`volta_ao_ponto`,
  `estourou_o_perimetro`). Posição ilegível NÃO anda; três recolhimentos seguidos
  sem chegar a calam por um tempo (a 1ª coleira do APP matou personagem sem essa
  saída). Interruptor: `mapa_pcp.COLEIRA_ANDA_EM_BATALHA`.
- **A fase de limpeza sai POR TEMPO**, não por "zerou" (`CombatePCP.limpar_o_spot`):
  os mobs vêm em onda e a flag de combate baixa entre elas. O teto de estágio é
  aviso/saída e nunca espera cega. O laço bate o `_guard` a cada segundo, senão o
  mural envelhece (30 s) e o membro aborta com "leader gone".
- **Alvo e morte pela MEMÓRIA** (`TargetHybrid`/`MorteDoAlvo`/`AlvoParado`);
  nenhum `Dead Target.bmp` do Raaski. `write_position` é proibido.
- **Morte de boss é `MorteDoAlvo`** (hp<=0 + identidade).
- **O boss é achado pelo TAB e lutado pelo MESMO laço das fases**
  (`CombatePCP.matar_o_boss` + `_lutar`), nunca por `lutar_contra_um_boss` do
  motor: aquele laço não bate o `_guard`, e 15 min de luta deixariam o mural
  envelhecer ("leader gone"). Sem achar em 3 tentativas E com a memória sem listá-lo
  vivo, é presumido derrotado; boss que a memória vê vivo é buscado até o prazo
  (15 min, que SEGUE adiante, não aborta). Morto na busca devolve a morte, nunca
  "boss derrotado". **A Break Soul é só do Ye Chun** (60 s, `keys.break_soul`) e
  NUNCA pela bandeira `_na_segunda_fase_do_boss` do motor: ela muda o veredito de
  morte do alvo.
- **A vigia do PCP é cooperativa** (`bot/pcp/vigia.py`, perguntada pelo `_guard`,
  no máximo 1x por segundo): teto de estágio (fase = segundos + folga + wrap-up;
  coral e yechun pela tabela), morto há N s (90 dentro da cave, 20 fora) e travado
  120 s (posição parada, fora de batalha, dentro da cave, fora de entrada/saída e
  FORA de barreira de equipe). Leitura ausente NUNCA conta. Disconnect é do
  watchdog/relogin. O aborto vira RECUPERAR sem traceback e o motivo vai para as
  Estatísticas como categoria (`falhas_por_motivo`).
- **Morrer na cave revive pelo ciclo da morte do APP** (`bot/pcp/reviver.py` monta
  o `CicloDaMorte`; a Fada atende a fila do mural): cura, buffs, volta ao spot pelo
  `Navigator` e a luta CONTINUA com o tempo que sobrou, no máximo
  `MAX_REVIVERES_POR_ESTAGIO` por etapa (interruptor `REVIVAR_E_CONTINUAR_NA_CAVE`).
  Reviver FORA da cave perde a run; reviver que não pega DESLIGA a função da conta
  (`RotinaDeCave._desligar_a_funcao`). O mural segue batendo durante a espera, ou o
  líder morto derruba os membros. RECUPERAR derruba a equipe, revive e só então
  fecha a run.
- **Loot é por IMAGEM e o desconhecido é ABANDONADO** (decisão do usuário,
  22/10/2026): pasta própria de imagens do PCP, escolha na janela de itens do
  Deletar (3ª lista), por conta "Dado" ou "Abandonar". Na janela de dado, item
  FORA da pasta é abandonado e o log registra o nome para cadastro. Sem Pick Mode
  Free. O correio é a ÚLTIMA etapa da run. O pacote de Courage só é usado com
  `usar_pacote_de_coragem` marcada (clique direito); desmarcada, fica no
  inventário.
- **Manutenção de entrada do PCP** (22/10/2026): ao entrar na cave cura, aplica os
  buffs, invoca o pet (`summon_on_login`), dá a comida (o `PetFeeder` decide) e, só com a
  caixa marcada, usa o pacote de Courage a pé -- tudo com o mural batendo e a vigia
  zerada depois. Sem tecla nem campo novo: a poção de batalha de HP é a GLOBAL
  (`potions.battle_hp_pct`), a de MP é a do bloco do PCP. O uso do pacote mora em
  `bot/pacote_de_coragem.py` (dependência cruzada BC <-> PCP: mexer lá mexe nos dois) e o
  contador comum de pacotes abertos é `stats_diarias.registrar_pacotes`.
- **Correio do PCP** (26/10/2026): é a ÚLTIMA etapa do ciclo, no estado `CORREIO`
  (depois de sair do time, antes de viajar). A lista é a marcação "Correio" do item
  de Dado na janela de itens (só vale o que também é Dado: `mapa_pcp.itens_do_correio`).
  Manda quando há `correio_limite` itens da lista na bolsa, ou 1 após
  `correio_a_cada_min` min. Sai de casa só com Return Charm/Guild Token configurado
  (a volta a Stone City é obrigatória: a viagem parte de lá) e com TODOS os recortes
  em `data/templates/`; sem eles nem parte. Falha de correio não derruba a run; duas
  visitas sem enviar o desligam até a rotina recomeçar; só ficar fora de Stone City
  derruba. Mora em `bot/pcp/correio.py`; usa a leitura de bolsa do deletador e o
  retorno de `bot/retorno_a_cidade` (dependência: mexer lá mexe aqui).
- **A run do PCP só conta nas Estatísticas por `ctx.fechar_run`** (aberta em
  `begin_run` ao entrar, fechada em SAIR com `ok=True` ou RECUPERAR com
  `ok=False, motivo=<categoria>`).
- **Time de PCP:** o líder é a conta `pcp_farm` com `app.time_logins`; membros
  são os listados com `pcp_farm`; a Fada é a listada com `app.fada` e sem
  `pcp_farm`. A prontidão é pelo mural (época do líder, `pcp_pronto`,
  `pcp_liberados`); aborto "team"/"leader gone" derruba membro e Fada. Só o líder
  convida (`time_do_app.montar_o_time(definir_pick_mode=False)`; o PCP NUNCA liga
  o Pick Mode Free). As barreiras de fim de fase não esperam a Fada
  (`Sincronia.barreira(so_membros=True)`): ela segue o líder.
- **Dependência cruzada PCP <-> APP/HH:** o PCP usa `time_do_app`
  (`montar_o_time`, `falta_alguem`, `aceitador_do_seguidor`),
  `bot/fada_que_segue.py` (compartilhado com a `FadaDaHH`) e métodos privados do
  `CombatEngine` (`_trocar_de_alvo`, `_alvo_morreu`, `_tem_alvo`, `_proxima_skill`,
  `_descer_para_lutar`). Mexer nessas peças mexe no PCP; rode a suíte inteira.
- **PCP, BC, HH e APP são mutuamente exclusivos por conta.**
  `tests/test_pcp_registro.py` trava a ida e volta do `config.json`.

## A Fada livre — `docs/decisoes/fada-livre.md`

- **FUNÇÃO PRÓPRIA E EXCLUSIVA DA FAIRY** (usuário, 01/12/2026). `settings.fada_livre.enabled`
  é uma das funções exclusivas (`definir_funcao_da_conta`); a aba e o botão só existem para a
  classe Fairy lida da memória. Despachada ANTES do modo APP: a convocação de um líder do APP
  não vale para ela.
- **O PAINEL DO TIME DO JOGO É A ÚNICA FONTE.** Cura e revive todo membro, conta do bot ou
  não; nada passa pelo mural. Membro com HP máximo 0 é ignorado (não vira crítico).
- **SEM LIMITE DE 26 u; PONTO FIXO SÓ SE CADASTRADO** (usuário, 06/12/2026). Sem coordenada
  fixa, ela anda até o aliado ou o morto e FICA onde parou. Com ela (`fada_livre._posicao_fixa_*`,
  gravada na hora pela aba Fada), sem nada a fazer volta para lá, um clique no minimapa a cada
  3 s, MESMO EM BATALHA; com o chefe de AOE à vista não volta (a fuga manda), e é para lá que
  volta depois de morrer. Mudar com ela ligada vale na hora. VOLTA DE QUALQUER DISTÂNCIA, MAS SÓ
  NO MESMO MAPA (usuário, 06/12/2026): até 35 u sempre; mais longe, só com o mapa da fixa já
  aprendido (ela esteve nela) e o jogo dizendo o mesmo mapa (`zona_atual`). Só pelo minimapa:
  dentro de cave não há caminho automático.
- **MORTO = HP 0 POR 2 s; ATÉ 3 TENTATIVAS, 20 s NO MÍNIMO ENTRE ELAS.** "Foco em reviver"
  decide se o morto passa na frente dos feridos. "Só reviver" (`somente_reviver`, usuário,
  05/12/2026) desliga a cura dos outros; ela continua se curando (usuário, 05/12/2026).
- **CHEFE DE AOE: A FADA NUNCA MORRE** (usuário, 05/12/2026; `fada_livre/fuga.py`, só os
  chefes de `fuga.ARENAS`, hoje o Flower Aroma). SÓ COM "Fugir do Flower Aroma" LIGADO
  (`fugir_do_aroma`, desligado por padrão; usuário, 06/12/2026: "nem sempre vou usar"). Fica longe dele pelo minimapa, por onde
  alguém já andou e sem passar mais perto dele no caminho; chefe parado (o AOE forte) deixa a
  fuga urgente. Preparo (cura 1,5 s, reviver 5 s) só com ele previsto a `DISTANCIA_PARA_LANCAR`;
  larga se ele vier a `DISTANCIA_DE_FUGA`. Sem ponto seguro ao alcance do morto, espera. O
  reviver vale em batalha: contra esse chefe ela não larga a espera por entrar em batalha.
- **HEALING SPELL É O FOCO; A CURE SPELL SÓ NO MESMO ALVO.** Nunca troca de alvo por ela.
- **SÓ SENTA ABAIXO DE 10% DE MANA, ATÉ 30%; NUNCA LEVANTA.** Em batalha se cura até 100% e,
  com a vida cheia, cura os outros.
- **NÃO PARA POR MORTES** (`CicloDaMorte(mortes_para_parar=None)`) e volta ao LUGAR DA MORTE
  (ou à coordenada fixa, se houver).
- **DR: SÓ SAI PARA REVIVER DE VIDA CHEIA** com "Fugir do Flower Aroma" ou "Ding Yin" ligado
  (usuário, 06/12/2026). Sem flag DR, a cura dela segue os números da aba.
- **DING YIN: ELA NÃO PODE MORRER** (`ding_yin`, `bot/fada_livre/ding_yin.py`; usuário,
  06/12/2026). Fica na coordenada fixa (área segura), sem fuga e sem andar atrás de ferido. Só
  revive com o chefe (agora e previsto em 1,5 e 3 s) a `distancia_ding_yin` ou mais do caminho
  até o ponto de onde vai lançar (o alcance estimado, do lado dela). Revive selecionando o morto e
  apertando a tecla: o JOGO a leva até o alcance. Larga se o chefe chegar, menos nos últimos 2 s
  do preparo; a tentativa largada não conta. De pé, largado ou no teto, VOLTA PELO MESMO CAMINHO
  que o jogo andou, ao contrário, pelo minimapa (em linha reta bateria na parede). O jogo não a
  levou (longe do corpo e parada um preparo inteiro): não insiste (Fase 1, sem a escada). Com a
  flag ligada e o chefe fora de vista, segue o mesmo fluxo sem a trava (avisa no log): nunca
  entra na arena a pé. A barra da distância é PROVISÓRIA (usuário): sai quando o AOE for medido.
- **PURPLE CRYSTAL SÓ NELA MESMA** (`usar_purple_crystal` + `tecla_purple_crystal`, na aba Fada;
  usuário, 06/12/2026). Lança quando o buff acabou (20 min, ou a morte) E a recarga de 5 min
  passou. O prazo é do relógio, não da leitura do buff. A caixa de reviver dele ainda NÃO é
  reconhecida: morta, ela segue Saddle > Jackstraw > Ok comum.

## O Damage — `docs/decisoes/damage.md`

- **FUNÇÃO PRÓPRIA E EXCLUSIVA DE QUEM BATE** (usuário, 05/12/2026). `settings.damage.enabled`
  é uma das funções exclusivas; a aba aparece para toda classe, a Fairy também (usuário,
  19/12/2026). O que é de CURA só aparece para a Fairy (`useBot.editandoFairy`). Despachada depois da Fada
  livre e ANTES do modo APP.
- **SÓ BATE NO QUE ESTÁ NA MIRA.** Não anda, não usa TAB, não troca de alvo; jogador na mira
  não é atacado. O único TAB é o de achar de novo o alvo de antes, depois de reviver. Anda só
  para sair da skill do chão ("Boss Aroma DR") e no DR Lure.
- **DR LURE NÃO BATE** (usuário, 06/12/2026). Ligado, a conta gira montada pelo circuito do chefe
  (`core/rotas_do_lure.py`, as rotas do RaaskiBot) e só passa ao ponto seguinte com o chefe a
  até `lure_distancia` u; nunca para em waypoint fora disso. O chefe é achado pelo nome, e o
  circuito é o mais perto de mim. Desligar volta ao Damage na hora, sem reabrir.
- **REVIVER SÓ DE DOIS JEITOS.** "Reviver direto" desligado: só o convite da Fada ou a Saddle,
  sem prazo. Ligado: só Jackstraw, ou o "Ok" comum sem ele. Nunca outro caminho: a cave tem
  as suas regras.
- **"BOSS AROMA DR" SÓ EM BATALHA.** Poça = entidade sem nome e sem dono nascida depois da 1ª
  leitura, com até 15 s. A fuga vai em linha reta para fora de TODAS, nunca de uma para outra.
  Morto, não revive enquanto o último alvo está parado na arena (o AoE).

## Hollow (Hollow Demon Ghost, LW e Super Skill) — `docs/decisoes/hollow.md`

- **CONTA FRACA NUNCA VAI NA FRENTE** (usuário, 28/11/2026; aba Hollow, `HollowConfig.conta_fraca`, publicada como `contaFraca`): na rota toHollow (desde 10/12/2026, `bot/corrida_na_rota`) ninguém para nos nós: a fraca corre e só segura o passo a menos de **4 u** de uma forte (nunca ultrapassa); a forte que não segue ninguém (a da frente) segura com a fraca a mais de 10 u e solta a 8 u (eram 7/5 até 10/12/2026: paradas demais seguravam a fraca atrás). A escolta é lida a cada passo, larga a outra conta depois de 30 s segurando, e para a fraca some no penúltimo nó (a forte espera ali a fraca passar ao ponto seguro). O trajeto é o mesmo com ou sem fraca no time. Só-LW e quem não faz o Hollow ficam fora (`hollow/andador.na_fila`). **A toHollow tem 58 nós calculados na grade de colisão do SSC; o 1º nó e os dois últimos (o trajeto da limpeza) e o `hollowFracaNaLimpeza` não mudam.** Posição lida da memória de cada conta (`ctx_of`), não da lista de entidades (o F12 esconde os jogadores). Sem fraca no time vale o `FollowLeader`. Não é a "Ficar seguro" (`weak_char`). Entrar no SSC antes das fortes é permitido: não há mob na entrada. **Na limpeza a fraca não faz nada** (`_esperar_a_limpeza`): espera a líder publicar `limpezaFeita` e nenhuma fraca estar em batalha; se for fada, só então cura o time até o "ready" (todos cheios antes do chefe). **Líder morta na limpeza, antes de soltar a Fada** (usuário, 06/12/2026; `fila_da_rota.repuxar_a_limpeza`): espera a Fada reviver (passados 60 s, Saddle > Jackstraw > "Ok" comum, o que antes do "go" não custa a quest), grava `limpezaFeita` = "0", vai ao nó anterior da toHollow, volta ao da limpeza e refaz o `_cave`. Com a marca em "0", a Fada fraca só revive e cura a si mesma: curar quem tem o aggro vira os mobs para ela. No máximo `REPUXADAS_POR_RUN` vezes por run.

> **Quinto ecossistema, ligado em 09/11/2026.** Porte fiel de
> `FaustoBot/.../HollowBot.cs`, código testado no jogo. O comportamento é o
> dele; a estrutura, a do BlazesBot.

### O que NÃO pode ser violado

- **NINGUÉM ANDA A PÉ ATÉ O WAYPOINT DE LIMPEZA** (usuário, 10/12/2026: "nenhum personagem pode andar sem montaria ate chegar no waypoint de limpeza"): antes de cada nó da toHollow (`fila_da_rota.na_rota`), quem está a pé monta (`combate.montar(desistir_em_combate=True)`: em combate o jogo não deixa, e a corrida não espera).
- **A FADA SE CURA NO PONTO SEGURO DA LIMPEZA** (usuário, 10/12/2026: "quando a fada nao estiver com a vida cheia e chegar no waypoint dela, ela pode descer da montaria e começar a se curar"): chegando ao `hollowFracaNaLimpeza` abaixo de 100%, a Fada desce e se cura (`fada_na_cave.curar_no_seguro`, chamado por `andador.na_fila` pelo gancho `andador.no_seguro`) até encher, até a líder marcar o fim da limpeza ou até 45 s. Não monta de novo: do ponto seguro ao chefe se vai a pé.
- **A FADA NÃO CURA NO CAMINHO** (usuário, 10/12/2026: "nao deveria nunca curar no caminho"): `fada_na_cave.CURAR_NA_ROTA = False`. Ao vivo ela desceu da montaria no nó 46 com 48% e morreu em 4 s; revivida, curou na entrada, foi a pé atrás da líder e morreu de novo. A entrada fica com a cura de antes da run (`combate.curar_e_esperar_o_time`). O que segue é o caminho desligado. **A FADA DESCE E CURA NA ENTRADA E NA ROTA DA CAVE** (usuário, 10/12/2026; `bot/fada_na_cave`, chamado antes de cada nó da toHollow por `fila_da_rota.na_rota`): no nó 0 (a entrada), alguém do time (ela inclusive) abaixo do HP seguro da conta; andando, abaixo de 80%. Ela desmonta, cura (retrato + tecla de cura, até 98%; a si mesma também), volta a montar e segue. Teto de 45 s por parada. Vida de outra conta pela memória dela; sem leitura, não conta.
- **FADA HÍBRIDA NO CHEFE HOLLOW** (usuário, 12/12/2026; `fairy_hybrid`, `bot/fada_na_cave.curar_no_chefe`, chamada a cada volta de `luta_de_cave.matar_chefe`): a Fada luta como a de dano (sem a marca `healer`, sai do chefe pela morte dele), mas sempre com o kite (`fada_na_cave.com_kite`, que `hollow/routine._cave` e `luta_de_cave.matar_chefe` leem no lugar de `kite_mode`; na tela, escolher a híbrida marca e trava a caixa do kite): ela ataca de longe, e sem o kite andou até o chefe e apanhou de perto (usuário, 13/12/2026). A cada volta, quem está vivo abaixo de `fairy_hybrid_heal_below_hp` e ao alcance da cura (`fada_montagem.ALCANCE_DA_CURA`, 26 u: mais longe a cura do jogo a puxaria para o AoE) é curado, um por vez, ela primeiro e depois o mais ferido, com a fila relida a cada cura. CRÍTICO (abaixo de metade da barra, `FRACAO_DO_CRITICO`) passa na frente de quem está sendo curado, e ela abaixo da barra também (usuário, 12/12/2026: a Fada viva é primordial); o largado no meio volta à fila e é curado até encher, mesmo já acima da barra. Cada aliado tem uma vez por parada; ela se cura quantas vezes precisar enquanto estiver abaixo da barra, e nunca volta a atacar abaixo dela (13/12/2026: com duas vezes, morreu a 3% curando a líder e derrubou o time). Cada cura vai até a vida cheia ou `TETO_DA_CURA_NO_CHEFE`; a cura só sai com a mira conferida nele (senão iria no chefe), e o aliado cujo retrato não pegou fica de fora por `TETO_DO_ESQUECIMENTO_DO_ALIADO`; a cura de um aliado para se a mira sair dele ou a vida dela cair abaixo da barra. Se a mira mudou, solta o alvo e, com o chefe vivo na lista (lista vazia = leitura falha = vivo, para nunca dar um "o Hollow morreu" falso), mira ele de novo (`procurar_alvo`); morto, o laço do chefe dá o veredito. Só no Hollow: o LW chama `matar_chefe` sem o time e ela só ataca. `fairy_heal_only` vence a híbrida.
- **NO CHEFE, O HOLLOW NUNCA FICA ENTRE A FADA E QUEM ATACA** (usuário, 10/12/2026; `bot/formacao_no_chefe`, de `luta_de_cave.matar_chefe` e `curar_como_fada` com `no_chefe`): o atacante que vê o chefe mais perto da Fada curandeira (`healer`) do que ele próprio anda para o lado dela, a até 10 u dela, entre os dois; a Fada, com o chefe mais perto dela que o centro do time, recua 5 u na linha do chefe (nunca na direção dele) sem passar de 22 u do centro do time (alcance medido da cura 26 u). Posições pela memória de cada conta; sem leitura, ninguém se mexe. Uma linha no log por correção e o resumo no fim da luta.
- **Hollow nunca importa `bc/`, `hh/`, `pcp/` ou `app/`**
  (`tests/test_ecossistemas.py`). O `startBc` troca a função da conta para `bc` e
  devolve o controle; quem despacha a BC é o supervisor.
- **A função é exclusiva**, despachada depois do PCP e antes da BC
  (`Account.cave_ligada`). Quem desliga é `BotContext.desligar_o_farm_desta_cave`:
  morte FORA do SSC e `TeamAbort` com a função desligada na líder param a conta
  online, com o motivo na tela. Queda da líder não desliga o membro: ele espera e
  retoma o bloco.
- **Morte DENTRO do SSC (AT_SSC) não desliga a função** (usuário, 23/11/2026;
  `hollow/fluxo.py`, `MorteNoSsc`). Com o Hollow VIVO o morto fica no chão e NÃO clica
  nada: o "Ok" comum e o Jackstraw revivem no início da cave e ele perderia a quest;
  só o convite da Fada ele aceita. Com o Hollow morto (`PROP_HOLLOW_MORTO`,
  publicada por quem sai do `matar_chefe`, zerada a cada run) revive por
  Fada > Saddle > Jackstraw > "Ok" comum (`aceitar_saddle=True`) e o fluxo segue.
  Time todo morto (ou conta solo) com o chefe vivo: revive pela mesma ordem, SEM o
  ponto fixo de reserva, e a função PARA dentro da cave com o motivo na tela. A
  Fada (`revive_skill`) revive o aliado morto: com o Hollow vivo só se o HP dela
  está acima do seguro, e logo depois da morte dele, sempre; sem tecla, avisa uma
  vez. Morte no LW continua desligando.
- **O time é `settings.app.time_logins`**, a lista da aba APP. Líder é quem tem a
  lista e não está na de outra conta com a função Hollow (`BotConfig.lider_do_hollow`);
  membros são os logins da lista. Sem lista e fora de lista, solo. No início, a líder
  põe a função Hollow em cada membro; login que não existe só gera aviso.
- **A tela nunca grava o progresso.** `current_state`, `current_run` e
  `should_deliver_quest` são da rotina (`web_hollow.PROGRESSO`): um editor aberto
  sobrescreveria a etapa em que a conta está. O Reset State vale na hora, na conta
  e no grupo dela, e não mexe em `should_deliver_quest`, como o `ResetHollowFile`.
- **Ataques próprios:** `HollowConfig.ataques` com alguma tecla substitui
  `keys.attack_skills` inteira; toda vazia, vale a global. `usar_aoe` marcado põe o
  AoE em toda volta, chefe inclusive; o AoE vem da tecla global.
- **Câmera da BC e da HH** (`ctx.apply_camera()`) na largada e a cada etapa. A pose
  380/0/40 do FaustoBot vale só na rajada de clique, reserva do diálogo pela memória.
- **Diálogo de NPC e porta da cave pela memória primeiro** (`dialogo_pela_memoria`,
  `PedidoDeEntrada`); o clique na cena 3D é só reserva.
- **Largada pela `location()`** (`fluxo.rota_da_largada`): em Stone City, Moon
  Dragon Village e nos 4 lugares de Clear Water Dam, nenhum Guild Token nem Return
  Charm. Fora deles, Guild Token e depois Return Charm (`bot/retorno_a_cidade`).
  O Rich Man só compra Return Charm depois de um ser gasto, OU com a bolsa lida
  pela memória com ZERO "Stone City Return Charm" (29/11/2026: a conta tem de
  ter ao menos 1; a Fada emprestada do APP não tinha). Sem leitura, não compra.
- **Na ENTRADA do SSC, cada conta se cura até o HP seguro e o time espera junto**
  (usuário, 29/11/2026; `hollow/combate.curar_e_esperar_o_time`): depois de todos dentro e antes
  da rota `toHollow`. Barreira `get_ready` com rótulo POR RUN (um rótulo fixo
  deixaria a liberação da run anterior valer); a líder desiste em
  `TETO_DA_ESPERA_DO_TIME_NO_SSC` e segue com quem chegou.
- **LIMITE DO DIA: 3 HOLLOW, 1 LW, 1 SUPER SKILL** (usuário, 05/12/2026: reaberta várias
  vezes, a conta01 fez as 3 e seguia para a quarta). Quem pega quests
  (`pegar_quests`) não repete o Hollow como ajudante depois das 3 entregas do dia, nem
  o LW e a Super Skill depois da entrega do dia: `bot/quests_do_dia`, chamado no
  `_do_decidir`. A contagem é a reserva gravada no `HollowConfig` (dia do JOGO, UTC-8: vira às 5h de Brasília; `quests_do_dia.hoje`) e
  sobrevive a reabrir o bot; só o ajudante da config repete.
- **A CONTA FRACA NÃO ESPERA NO PONTO DA LIMPEZA** (29/11/2026: a Fada emprestada,
  fraca, chegou ao fim da rota com a limpeza começando, ficou parada e morreu em
  3 s). Ela passa pelo último nó da `toHollow` (1424, -1395) e vai ao ponto seguro
  `hollowFracaNaLimpeza` (1413, -1388; usuário, 05/12/2026: no "Ficar seguro",
  `hollowWeakChar` (1435, -1357), ela morreu na limpeza de 04/12/2026) e espera lá até a líder marcar
  `PROP_LIMPEZA` ("1", também se morrer) -- `andador.na_fila` com
  `CoordenadorDeGrupo.esperar_a_marca`, teto `TETO_DA_MARCA`.
- **NA CAVE ANDA-SE SEMPRE MONTADO** (usuário, 29/11/2026, repetido: *"para andar
  dentro de cave sempre é com montaria, nunca sem"*). A pé só da limpeza ao
  chefe (limpou, curou, vai a pé). Quem desmonta para descansar monta de novo
  antes de andar: depois da cura na entrada do SSC, a líder antes de buscar a
  fraca, e a fraca revivida antes de refazer a rota.
- **A CONTA FRACA MORTA É RESGATADA PELA LÍDER** (usuário, 29/11/2026;
  `bot/fila_da_rota`, interruptor `RESGATAR_A_FRACA`). Só a fraca (a forte faz o
  caminho sozinha -- a forte morta segue a regra de esperar o Hollow morrer). A
  líder, andando a `toHollow`, resgata na hora; parada na área de luta, depois
  da limpeza e antes do chefe -- e aí a janela fecha (`PROP_RESGATE` = "-"). A
  líder marca o login da fraca, a fraca revive pela ordem de sempre (Fada,
  Saddle, Jackstraw, "Ok") e a líder volta pelos nós da rota AO CONTRÁRIO
  sem parar em cada nó (`corrida_na_rota.voltar`, escolta desligada na volta;
  usuário, 10/12/2026), espera a fraca e anda de novo até onde
  estava. Fraca sem chamado até `TETO_DO_RESGATE`, ou com a janela fechada,
  segue como morta. NÃO medido ao vivo: se os mobs da limpeza voltam na busca.
- **AoE até a mana** (29/11/2026): o AoE da Hollow só sai com a mana em ou acima
  de `HollowConfig.aoe_ate_mana` (aba Hollow; padrão 1%).
- **Quest por CONTA, lida da memória; sem modal da líder** (23/11/2026): a conta
  está com a 2791 se `dialogo_pela_memoria.tem_a_quest` diz (lido a cada início de
  sessão e depois da tentativa de pegar no MDV). `pegar_quests` desligado = AJUDANTE:
  nunca pega nem entrega quest (Hollow, LW, Super Skill), larga como quem já tem a
  quest (Fay de Stone/Clear Water Dam, nunca MDV) e entra na cave do LW; depois
  do LW volta a Stone e acaba ali (28/11/2026). A entrega do LW não espera o time
  (`sincronizar=False`): cada conta com a quest vai sozinha ao MDV. O
  `hollow_run_times` é o TOTAL de runs; a run é COM quest só se a conta a tinha na
  entrada, e a volta a mais no MDV só existe se a última run foi com quest. O
  limite do jogo (3x/dia) vira ajudante sozinho: quest que não entrou, ou reserva
  `quests_feitas_hoje` cheia no mesmo dia do jogo, e a rotina nem tenta o aceite.
- **O time se junta DENTRO do SSC; sem sincronia de etapa antes da cave**
  (`time_hollow.py`, 23/11/2026): cada conta entra assim que chega e espera
  dentro. Em `_do_at_ssc` a líder lê, conta a conta, a POSIÇÃO no ponto de nascer
  dentro do SSC (`leitura_de_dentro`; o nome do lugar fica preso na área de antes
  e não veta, 25/11/2026) e só então libera o rótulo `ssc-dentro` (NÃO vazio: o `""`
  é o do `get_ready` do resto). O membro espera esse rótulo. Teto longo, aviso de
  quem falta a cada 30 s e reconvite ao time; passado o teto, segue com quem está
  dentro. Solo não espera. A etapa 4 (`AT_SSC`) só se grava DEPOIS de entrar: "etapa 4"
  quer dizer "na cave". O rótulo liberado é esquecido no fim da run
  (`esquecer_a_liberacao`), senão o membro da run seguinte pularia a espera.
- **Rotas diferentes até o SSC: sem sincronia de etapa antes da cave** (23/11/2026).
  Só vai a Stone City quem precisa pegar a quest; quem já tem (ou é ajudante) e
  está em Clear Water Dam vai direto à porta. `_chegou(..., sincronizar=False)` em
  `AT_MDV`/`AT_CLEAR`. O LW também (usuário, 28/11/2026: "entrou, espera ao
  entrar"): nenhuma sincronia antes da cave (Stone, MDV e Laurel com
  `sincronizar=False`, sem o `_stone_e_time`); cada conta vai à porta e pede a
  entrada pela memória, e o time se faz A CADA PEDIDO (`_time_na_porta_do_lw`: a
  líder convida quem deu sinal de vida e falta; o membro publica o sinal e
  aceita). Membro num time sem a líder sai dele em Laurel. Quem entra espera
  DENTRO, na sincronia `"LW: no LW."`, onde o mesmo convite continua. Motivo: a
  conta01 sem a quest e a conta02 com ela tomaram rotas diferentes, e as duas
  esperas `""` do `_stone_e_time` travaram a líder. A porta do só-LW continua. A conta publica
  o `destino` (`pendente`/`stone`/`direto`) em `_entrar_no_hollow`; em
  `_stone_e_time` a líder tira das esperas (`set_away`, só durante elas) quem vai
  `direto` e convida só quem passa por Stone (`montar(..., esperados=todos)`: o
  ajudante não é "gente de fora" para o `desfazer`). **A cada run a líder DESFAZ o time em
  Stone City antes de convidar** (`montar(..., novo=True)`, 28/11/2026): time igual
  entre runs = SSC sem o Hollow. Na porta do SSC (`_garantir_o_time`) NÃO desfaz:
  quem já entrou cairia do time. Líder `direto`: o membro que
  passa por Stone não sincroniza com ninguém e segue. **Toda conta está em time
  antes da porta do SSC** (`_garantir_o_time` em `_do_at_clear`): a líder convida de
  onde estiver, o membro aceita com teto e log. `get_ready("")` da `_cave` e o da
  porta do LW ficam: rodam com o time já junto.
- **A largada é POR CONTA** (23/11/2026): cada conta roteia pela própria `location()`
  e pela quest dela (`rota_da_largada`); o membro não lê mais a da líder. A etapa
  `AT_SSC` só vale na retomada (relogin com o Hollow ligado) e, com a etapa 4
  gravada só depois de entrar, quer dizer "estava dentro da cave".
- **Falhas seguidas param o Hollow** (`FALHAS_SEGUIDAS`, 3), em qualquer etapa,
  até uma run fechar.
- **Zoom out do minimapa a cada largada** (`Andador.preparar_o_minimapa`, o
  `StartChecks` do FaustoBot): o login volta ao zoom padrão, e as rotas só acertam no
  zoom out máximo (1 px por metro). `zoom_do_minimapa.padronizar` vai ao MEIO e não
  serve aqui; o zoom out invalida a validade dele, para a BC padronizar no `startBc`.
- **Todo início novo (Iniciar ou ligar a função) zera a etapa e a contagem de
  runs**; não há mais opção. O `run()` que volta na mesma sessão com a função
  ligada (relogin, memória ilegível) não é início: retoma o progresso gravado.

## CWC (Chill Wind Cave) — `docs/decisoes/cwc.md`

- **Morto só com vida zero pela identidade.** Perder o alvo nunca é morte; sem
  confirmar o último chefe, a função para e não conta a run. Exceção (usuário,
  22/12/2026): os 3 primeiros chefes, já feridos e fora da lista por 3 s com a conta a
  até 20 u do último lugar deles, contam como mortos.
- **Ordem de toda sala: limpar, recuperar, e só então chegar perto do chefe** (usuário,
  22/12/2026), inclusive para olhar se ele já morreu. Só a primeira conta do bot que
  ataca vai olhar (`Chefe.mirantes`); as outras sabem pela `PROP_SALA` dela.
- **Curar e atacar só a pé** (regra do jogo): montada, a conta desce antes da skill.
- **Mana cheia antes de cada chefe**, sentado, no máximo 50 s; a poção de mana fora da
  luta só abaixo da barra dela. **Morto o chefe, quem ataca recupera a mana até 50%
  antes de ir à sala seguinte** (usuário, 22/12/2026), no mesmo teto; a Fada, que anda
  por último, espera quem descansa partir.
- **Morto o chefe, monta e segue, sem TAB.** TAB só com mob vivo em cima, em combate.
- **A quest diária (2602) só é pega, nunca entregue**, em Stone City, uma tentativa por
  dia do jogo; falha não impede a run.
- **Acabou o último chefe, a conta fica dentro da cave.** Não sai nem repete.
- **Ninguém é tirado do time** (pode haver gente de fora), e a lista vazia nunca
  chega ao `TimeDeCave.montar` dentro da cave: com reset configurado ele sairia
  do time.
- **Espera entre contas sempre com `teto`.** Quem entra por `get_ready` na CWC
  passa `teto=`; a líder publica `PROP_PASSOU` e quem chega depois segue.
- **No anel nunca se corta pelo meio** (é onde está o chefe).
- **Fala com NPC do anel só do nó exato:** a chegada das salas fica a ~20 u, o
  mesmo que `RAIO_DE_CHEGADA`.
- **Fada em "só cura" não ataca; "ficar sem atacar" fica sentado.** Dano luta
  como os outros; híbrida ataca em kite e para para curar.
- **Entrar e sair das salas dos guardiões é só por comando** (usuário,
  19/12/2026), sem clique de reserva: o "Yes." errado cai no chão e a conta anda
  dentro da sala.
- **Chefe liberado, nenhuma sala é visitada:** último chefe com vida abaixo de
  100% prova que os 5 morreram.
- **Chefe que não aparece na lista só é "morto pelo time" a até 26 u do lugar
  dele.** A lista alcança ~30 u; de longe, ausência não diz nada.
- **O time fica em Dice e toda conta do bot rola o dado** (usuário, 19/12/2026).
- **A limpeza da sala nunca ataca o chefe** (`limpar_raio(..., exceto=)`): o
  Xindzi anda até o ponto de limpeza. Mob longe não é perseguido.
- **Sala 1** (usuário, 22/12/2026): limpeza e seguro em (84,67); luta em (80,84).
  Os 3 Lava Giant de perto vêm sozinhos até a limpeza, e o Xindzi não. Ninguém sai
  dali para buscar os outros golens. Limpou e recuperou, vai direto a (80,84). O Xindzi
  faz ronda e some por ~20 s: só está morto depois de uma volta inteira sem ser visto,
  e só se vai chamá-lo depois de esperar essa volta no ponto da luta.
- **Sala do Tang** (usuário, 22/12/2026): limpeza e seguro em (423,417). Limpou, o líder
  monta, vai a (393,449) e volta: os 3 Butterfly Pupa de lá vêm atrás e morrem na limpeza.
  Só então recupera a mana e vai ao Tang.
- **Nos 4 chefes a Fada fica atrás do tank, do lado oposto ao chefe** (usuário,
  22/12/2026): posto (`apoio`) a 16 u do tank (no Libardo, a limpeza); entra para curar (12,5 u) e volta. Com o
  chefe no meio, quem ataca se corrige a 4 u dele, do lado da Fada, sem ir até ela.
- **"Encostado no chefe": só Monk e Assassin atacam antes de chegar** (usuário,
  20/12/2026). Wizard, Tamer e Fada de dano chegam antes e só então batem; vale
  para os 4 chefes. Nos 5 guardiões elas atacam de onde estão, sem chegar perto
  (usuário, 22/12/2026), salvo 8 s sem tirar vida. "Encostado" é a até 6 u, parando a ~5 u, nunca no
  pé do chefe (usuário, 22/12/2026).
- **Chefe já morto é pulado com qualquer líder**, no bot ou de fora. Na sala 1 a
  ausência só conta sem ver o Xindzi dos dois mirantes.
- **A Fada e quem "fica longe sem atacar" andam por último** (usuário, 20 e 22/12/2026): sai para a sala 5 s depois
  que a primeira outra conta do bot (que vai na frente) publicou que partiu (`PROP_SALA`,
  só depois do pet e da montaria, já saindo),
  que já puxou os mobs do caminho; ninguém partiu, vale o teto. Não espera a
  chegada. Duas que vão por último não se esperam; quem é de fora não conta.
- **Guardião só é "morto" com vida zero vista, ou com a sala dele vazia por dentro.** Do
  nó do anel ele fica a 32-37 u e a lista alcança ~30 u: "não vejo dali" não diz nada, e
  em 22/12/2026 pulou os 5 vivos. Entra em toda sala; o chefe já perdendo vida dispensa
  todas. Sala que recusa o duelo (alguém dentro) fica para a passada seguinte.
- **A Fada garante a própria vida primeiro** (usuário, 20/12/2026): abaixo de 98%
  ela se cura até 100% (`fada_na_cave.curar_a_mim`) antes de cada membro e no meio
  da cura de um membro; depois volta ao time. Isso é o Hollow. Na CWC (usuário,
  22/12/2026) ela só passa na frente abaixo de `fairy_self_heal_below_hp` (padrão 50%),
  até encher ou por 15 s; acima da barra, cura-se quando ninguém à vista precisa. Com
  morto do bot para reviver, ela vem primeiro até o HP seguro, sem o qual não revive.

## Fechar painel dentro do jogo — `docs/decisoes/memoria-primeiro.md`

Vale para qualquer ecossistema que decida limpar a tela do jogo.

1. **NUNCA aperte ESC uma quantidade fixa de vezes.** O ESC **alterna**: com
   painel aberto ele fecha, com a tela **limpa** ele **ABRE o menu do sistema**
   — medido seis vezes seguidas, sempre o mesmo nó (`0` ↔ `0x15142AB0`). Um
   "aperta 3× para garantir" deixa o jogo pior do que achou.
2. **PERGUNTE depois de cada tecla** — `Memory.algum_painel_aberto()` — e pare
   no instante em que ela devolver `False`.
3. **`False` NÃO prova tela limpa.** É sinal de **uma via**: `True` é certeza,
   `False` é "nenhum dos quatro sinais acusou". Quem tratar esse `False` como
   prova volta a errar calado, que é o defeito que a memória vem eliminar.
4. **`system_menu_open()` NÃO vê o menu do ESC** — diz `False` com ele aberto.
   Não use esse leitor para concluir nada sobre o menu do sistema.

## Estado atual relevante — as REGRAS

Cada item é o que **não pode ser violado**. O detalhe de cada área mora em
`docs/REGRAS.md`; o porquê medido, em `docs/decisoes/`.

### Censo de mobs — um registro por PONTO DE NASCIMENTO (usuário, 21/11/2026)

- **O censo (`core/censo_de_mobs.py`) nunca guarda por id de mob.** O id muda a
  cada respawn; guardado por id, o arquivo chegou a ~85 MB e a gravação
  congelava TODAS as contas 1–1,7 s a cada 2 min. `_agrupar` funde ids de mesmo
  nome a até `MESMO_NASCIMENTO` (2 u, medido). Qualquer gravação em disco no
  laço das contas tem de caber em milissegundos: o json prende o GIL. Porquê:
  `docs/decisoes/time-do-app.md`, "Censo de mobs".

### BC — covil sem boss sai da cave (usuário, 21/11/2026)

- **Sem a sequência do boss a BC não sai da cave, EXCETO no covil sem boss:**
  a luta forçada não começou (TAB + 10 s sem combate) E a memória não lista o
  `Blaze Skull Marshal` vivo ⇒ sai (`bc/routine._covil_sem_boss`). A lista de
  entidades só VETA (boss listado vivo mantém a repetição); nunca decide sozinha.
  Porquê: `docs/decisoes/combate.md`, "Covil sem boss".

### TAB — regra do JOGO (usuário, 25/10/2026; vale para TODO ecossistema)

- **O TAB SEMPRE PEGA MOB VIVO. NUNCA PEGA CADÁVER.** Se depois de um TAB a
  mira continua num cadáver, é porque **o TAB NÃO FUNCIONOU** (a mira não
  mudou) — não porque ele "caiu" no cadáver. São coisas diferentes, e o
  remédio é o mesmo: apertar de novo (F1+TAB, `reancorar_o_alvo`).
- **Não escreva** em código, log ou documento que o TAB "pegou", "voltou" ou
  "caiu" em cadáver, e não desenhe defesa contra isso. O sinal certo de falha é
  o id da mira NÃO mudar (`_trocar_de_alvo` devolve `False`).
- **Alvo a 0% na primeira leitura depois de um TAB** não contradiz a regra: o
  TAB pegou o mob vivo e ele morreu antes de a leitura chegar (pet, golpe em
  área, leitura espaçada como a do `limpar_o_combate`).

### Montaria — regra do usuário (08/11/2026; vale para TODO ecossistema)

*"Em qualquer outro momento eu preciso da montaria ativa; único momento que não é sair da cave e entrar
novamente. Montaria é a regra para andar longos percursos."* A exigência (`Navigator._exigir_montaria`)
só desliga do SAIR até entrar de novo (BC `SAIDA_A_PE`, HH `_saiu`/`_entrou`) e é RELIGADA em todo
arranque (`_anunciar_a_largada` na BC, SITUAR nas duas), em toda manutenção/cidade e ao entrar na cave.
Na BC, o SITUAR que já se acha na porta da entrada devolve a exigência como estava (falha de time ->
RECUPERAR -> SITUAR depois do SAIR segue a pé; 28/11/2026: montava 1,6 s para andar 0,7 s).
Medido em 08/11/2026: desligar o BC logo depois do SAIR deixou a exigência desligada, e o arranque seguinte
andou a pé em Stone City -- corrigido em `b1fc7f4`. A pé para andar trecho longo é defeito.

### Reabrir o bot — nunca com conta no boss (usuário, 29/11/2026; vale para TODA cave)

*"No last de HH nunca pode reabrir, só depois que o personagem sair da cave; não estando em boss
no geral pode reabrir sem problema, mas se está no boss é melhor esperar terminar o boss ou terminar
a run."* O reinício (o automático do commit, `core/reinicio_seguro`, e o `reabrir` da
`live-game-test`) só para uma cave onde `RotinaDeCave._pode_reiniciar_agora` deixa: fora de
`ESTADOS_DE_BOSS` (BC `GUARDAS`/`BOSS`, HH `BOSS`, PCP os dois bosses; cave que não declara, como o
Hollow, conta a instância inteira) e, na HH, fora de qualquer estado de dentro da cave no último trecho.
**Não há teto que force:** a espera só avisa no log a cada 10 min. A APP não tem problema e segue rodando.
Medido: a xAther morreu duas vezes (28/11 09:13 e 29/11 01:07) largada no ponto do Purple, porque o
ponto seguro antigo era "entre estados" e parou a HH na passagem ATE_O_BOSS -> BOSS; o processo novo
voltou com HP 1900 e 681 de 9489, e a retomada (sem poção) morreu em 1 s.

**A fila da porta é ponto seguro** (usuário, 05/12/2026: *"a fila para entrar na cave não tem problema
em reabrir"*). Com o reinício armado, `PedidoDeEntrada.pausar` (BC, HH, PCP, Hollow/LW) larga a fila com
`FarmDesligado` e devolve o controle. Antes, a conta02 na fila da HH cheia (6000+ pedidos) segurou o
reinício de 18:44 e a conta01 ficou parada dentro da BC esperando.

### Pet (obrigatório)

- Verificado e invocado **NO INÍCIO** de cada execução de farm BC (após venda
  inicial, antes do loop). `ensure_pet()` também roda no PREPARAR e após reviver.
  Respeita `settings.pet.summon_on_login` (padrão True).
- **A PRIMEIRA COISA DE TODA CAVE É O PET, FORA DELA** (usuário, 15/11/2026,
  "tem que ser padrão"): `RotinaDeCave._pet_na_largada`, antes de
  `_antes_do_laco`, vale para BC, HH, PCP e Hollow. Só age com "fora" provado
  e `pet_active() is False`; "não sei" não age. "Fora" é o
  `_esta_fora_da_cave()` do motor da cave OU Stone City
  (`core/stone_city.esta_em_stone_city`): a prova da HH é só a porta (x e y
  negativos; a cidade tem x positivo), a do PCP só Cloud Island, e o Hollow
  não tem prova própria. As Fadas do PCP e da HH fazem o mesmo antes de ir à
  porta (`FadaQueSegue.pet_na_largada`); o APP confere o pet na 1ª volta da
  macro (`garantir_pet`).
- Alimentação respeita `feed_on_start`: False (padrão) ⇒ cronômetro inicia sem
  alimentar. O estado é UM número, `PetFeeder.vence_em`, que começa em `None`
  (grade não iniciada) e **não** em `0.0` (que seria "venceu em 1970"). Ele
  sobrevive a reinício em `PetConfig.proxima_comida_em`, gravado pelo próprio
  `PetFeeder` a cada mudança — inclusive quando a grade apenas NASCE.
- **A FOME É DERIVADA DA GRADE, NUNCA UM SEGUNDO ESTADO.** Não existe
  `pet_needs_food` guardado e não deve existir: `com fome == agora >= vence_em`,
  e isso já fica *latched* sozinho até alguém alimentar. As leituras do laço
  (`esta_com_fome`, `atraso_minutos`, `a_fome_e_urgente`) são **PURAS** — não
  mutam a grade e não gravam em disco, porque rodam num laço de até 20 voltas por
  segundo. Quem MUTA é só `deve_alimentar` (faz a grade nascer) e
  `registrar_alimentacao`.
- **A COMIDA É CONFERIDA A CADA VOLTA DO LAÇO, NOS TRÊS ECOSSISTEMAS**
  (13/09/2026). HH e BC por `CombatEngine.cuidar_da_comida_no_laco`, que só age
  depois do prazo e **fica em silêncio quando não vai agir** — falar a cada volta
  inunda o log, e foi por isso que a versão antiga da linha da BC ficou
  comentada. O APP alimenta na primeira volta calma e, no ramo de batalha,
  **acusa** em vez de forçar (`_avisar_se_a_comida_esta_presa`).
- **A ESPERA PELO LUGAR CERTO TEM PRAZO** (`LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS`
  = 15 min). Até lá a comida espera o preparo de entrada; passado o prazo ela é
  dada ONDE O BOT ESTIVER, furando o veto de desmonte fora da cave
  (`_preparar_para_agir(..., mesmo_fora_da_cave=True)`). Buff e poção **não**
  ganharam essa saída — adiar os dois não custa o pet.
- **A COMIDA NÃO SAI NOS 30 s DEPOIS DE UMA TROCA DE MAPA**
  (`SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR`), e a grade não avança na recusa: o
  servidor recria o pet no mapa novo e a comida dada ali é perdida. Nem a
  urgência fura isso. **Toda troca de mapa — entrada, saída e teleporte, na HH e
  no BC — é confirmada por `UIDoJogo.esperar_a_chegada`, que é quem marca**; um
  laço próprio que não passe por ele desliga a guarda em silêncio (foi o caso do
  BC até 25/09/2026). A 2ª chance é no ponto do boss, por último e antes de
  montar. Travado por `test_comida_depois_da_troca_de_mapa` (removido em 06/10/2026).
- **A BATALHA NUNCA CEDE, nem com a comida atrasada.** Em combate o jogo ignora a
  tecla, e apertá-la faria o `PetFeeder` registrar uma refeição que não houve.
  `in_battle()` é tri-estado: só `True` barra.
- **A COTA DIÁRIA É GARANTIDA PELO PRAZO, não pela sorte.** 28,8 refeições/dia
  com intervalo de 50 min só fecham porque o atraso nunca alcança um intervalo
  inteiro — é aí que `registrar_alimentacao` re-ancora a grade e a refeição do dia
  some. Daí os dois lados do número: **abaixo** de `PET_FEED_MINUTOS_MIN` (40) e
  **acima** da cauda normal das janelas (p90 = 10,8 min em 128 janelas medidas).
  Ver `docs/decisoes/comida-do-pet.md`.
- **Trava de posição no APP** (`AppConfig.travar_posicao`, padrão True): salva a
  posição como base; andou > `TOLERANCIA_POSICAO` (1) ⇒ devolvido andando pelo
  minimapa. Só com memória respondendo.
- **O ID PUBLICADO MORRE COM A SESSÃO** (04/09/2026, `mural.esquecer_id` em
  `_release`). `mural._IDS` é dicionário de módulo e sobrevive ao relogin; a
  entidade, não. **Id velho é pior que id nenhum**: a Fada compara o id novo do
  jogo com o velho do mural, conclui que clicou na pessoa errada e descarta a
  vítima certa. Sem id ela confia no slot do painel, que é a regra do usuário.
- **A ESPERA PELA FADA TEM TRÊS SAÍDAS, E NENHUMA É ETERNA** (04/09/2026):
  a Fada AVISA que desistiu (`fada_desistiu_de` ⇒ poção), o teto de 60 s
  (`TETO_DA_ESPERA_PELA_FADA` ⇒ poção) e **entrar em batalha sentada ⇒ voltar à
  macro** (não é poção: é parar de apanhar de graça). A marca da desistência
  **não pode ser apagada no `pedir_cura`** — a desistência já removeu o pedido,
  então a republicação da vítima chega lá igual a um pedido novo, e limpar ali
  reabre o laço desistir/re-pedir.
- **A BATIDA DA FADA TEM VALIDADE, E TAREFA LONGA AVISA ANTES** (04/09/2026).
  `bater_fada(..., vale_por=)`; nunca encurta os 5 s padrão, nunca passa de
  `TETO_DA_BATIDA_LONGA` (15 s), e ao terminar a tarefa ela bate de novo com a
  validade normal para o aviso não sobrar. Sem isso, a limpeza de bolsa (teto de
  10 s) fazia o time inteiro dar a Fada por morta e beber poção com ela viva ao
  lado. **A batida sai também do topo de `_uma_volta`** — é o único ponto por
  onde passam os dois chamadores (o `rodar()` do APP e o laço da HH).
- **A FADA PERCEBE A PRÓPRIA QUEDA COMO QUALQUER OUTRO MODO** (04/09/2026).
  Janela morta no fim de `rodar_a_fada` ⇒ `Disconnected` ⇒ relogin e Histórico
  de Quedas, igual ao `_rodar_modo_app`. E `_montar_a_fada` **captura
  `Disconnected` e relança ANTES** do `except Exception` — engolir a queda ali
  deixava a Fada da HH acompanhando o líder com a janela fechada.
- **MEXEU NO `web/`, RODE `npm run build`** (04/09/2026). A janela do bot abre
  **`dist/v3.html`**, que é o Vite compilado — editar `web/src-v3/` sem
  compilar não muda nada do que o usuário vê, e **nenhum teste reclamava**.
  Medido no campo `revive_skill`: campo no HTML, mapeado no `main.js`,
  transportado pela ponte nos dois sentidos, suíte inteira verde — e a aba
  Teclas na tela continuava sem ele. Travado por
  `test_o_dist_COMPILADO_tem_o_campo` (pula quando não há `dist/`, porque ele é
  gerado e ignorado pelo git).
- **TIME DESFEITO NO JOGO ⇒ A CONTA VOLTA À POÇÃO** (07/09/2026). O jogo desfaz
  a party sozinho quando todos morrem, e nada no bot era avisado: a vítima
  esperava o teto inteiro por uma cura que sem painel não tinha como sair. A
  prova é `Memory.tamanho_do_time()` (conta o próprio personagem: **≤ 1 é sem
  party**), conferida **antes de publicar o pedido** no mural. `None` **não**
  desliga a Fada — só o ponteiro CONFIRMANDO derruba a dependência. Isto é
  contingência, não conserto: **recriar a party continua pendente**.
- **NO REVIVER, QUEM MANDA É O SLOT — NÃO O ID** (06/09/2026). O retrato do
  morto continua clicável, mas o clique **não põe o id dele no `TARGET_ID`**;
  exigir que batesse reprovava a única coisa que ia funcionar (medido: a Fada
  desistiu em 2 s e a vítima queimou 58 s de prazo). O id continua sendo lido e
  vai para o log como diagnóstico. **Na CURA o id continua vetando** — lá o alvo
  está vivo, o clique seleciona, e é ele que impede curar o aliado errado.
- **A JANELA DO REVIVER É DE 10 s, COM NO MÁXIMO 3 TOQUES**, e o morto que não
  levanta **continua na fila** — o prazo dele é de 60 s, e largar no primeiro
  ciclo desperdiça 50. O teto de toques é cinto de segurança contra o laço de
  357 cliques de 01/09/2026, não sobre tempo.
- **A FADA REVIVE, E A CURA VEM PRIMEIRO** (04/09/2026, `bot/fada_reviver.py`).
  O morto só fura a fila dos feridos depois de `SEGUNDOS_DE_MORTO_PARA_FURAR_A_FILA`
  (40 s) — antes disso a cura tem prioridade, porque morto não apanha e tem
  prazo próprio. **Ela avisa no mural que começou a conjurar ANTES de apertar**,
  e **a vítima sai da fila dos mortos no instante em que fica de pé** — os dois
  lados desse contrato existem para o feitiço de 5 s não ser desperdiçado.
  Valem as mesmas regras da cura: id que não bate não revive, freio de 3
  tentativas, mana conferida antes do toque, sem tecla avisa uma vez e segue.
- **A BOLSA: PERGUNTA-SE SE ABRIU, E SÓ SE FECHA O QUE A TELA DIZ ESTAR ABERTO**
  (07/09/2026). A espera cega de 0,58 s custou **268 limpezas seguidas perdidas**
  em duas contas, com zero itens apagados; e o `finally` apertava a tecla
  incondicionalmente — sendo ela um interruptor, os toques se anulavam em pares.
  Ícone ausente no teto ⇒ **não se aperta de novo**: o que não está aberto não
  precisa ser fechado.
- **A MORTE É A PRIMEIRA PERGUNTA DA VOLTA** (07/09/2026), antes de pet, comida,
  trava de posição, bolsa e aquisição — e continua sendo conferida por linha.
  Só dentro das linhas ela era inalcançável: morto não adquire alvo, a volta
  abortava na aquisição, e uma conta ficou **96 minutos morta** apertando TAB
  sem o ciclo disparar.
- **MORTE EXIGE DUAS LEITURAS SEGUIDAS DE `hp == 0`.** Uma amostra não basta:
  zero aparece transitoriamente em troca de mapa, carregamento, respawn e
  leitura de ponteiro inconsistente. `None` continua valendo NÃO nas duas.
- **O APP RECONHECE A PRÓPRIA MORTE** (04/09/2026, `bot/morte.py`). `hp == 0`
  lido da memória, conferido **a cada linha** junto do alvo zerado — antes disso
  a macro seguia apertando tecla contra um cadáver, e no log de 7 h de duas
  contas de APP não havia UM evento de morte. Sem leitura, **não há morte**:
  cego não declara morte, senão pararia a macro de uma conta viva.
- **O CICLO DA MORTE TEM ORDEM FIXA:** avisa o time → espera a Fada no máximo
  `PRAZO_PARA_A_FADA_NO_APP` (150 s; o PCP segue com `PRAZO_PARA_A_FADA`, 60 s)
  → clica o "Ok" do jogo → senta e regenera → volta ao ponto pelo `Navigator`.
  **Sem Fada no time (ou sendo eu a Fada), revive na hora** — não há por que
  esperar. **A Fada que morre, sai do spot (além de `ALCANCE_DA_CURA`) ou some
  NO MEIO da espera encerra a espera na hora** (`mural.fada_pode_reviver`,
  perguntado a cada passo; 25/11/2026). **Feitiço em curso ESTICA o prazo** (a skill
  tem 5 s de preparo; sem esticar, a vítima se auto-revive no meio dele e a
  mana da Fada vai fora).
- **OS DOIS "Ok" FICAM A 133 px UM DO OUTRO, E O ERRADO CUSTA O SPOT.** O do
  convite da Fada teleporta para ela; o do jogo revive no lugar cobrando mais
  Exp. Por isso o convite é o **único** ponto do ciclo decidido por IMAGEM
  (`convite_reviver.png`, limiar 0.9) e o clique sai **onde o template casou**,
  nunca numa coordenada fixa.
- **A ORDEM DO REVIVER É DO USUÁRIO (13/10/2026): Fada → Jackstraw → "Ok"
  comum.** Com Fada no time, o convite dela vem primeiro (a espera de sempre);
  sem Fada, ou vencido o prazo, o **Jackstraw** (revive no ponto de nascimento
  sem perder Exp) vem antes do "Ok" comum. A caixa do Jackstraw abre POR CIMA da
  do reviver e tem a MESMA fileira Ok/Cancel do convite da Fada (o template do
  convite casa 0,976 nela): ela é achada pelo TEXTO
  (`TEMPLATE_ANCHORS["jackstraw"]`), e com esse texto na tela o convite da Fada
  responde "não há convite". Na HH (usuário, 13/12/2026): Saddle >
  Jackstraw > "Ok" comum, sem clique às cegas. A HH nunca tem Fada.
- **NO APP, A SADDLE SKILL VEM ANTES DO JACKSTRAW** (16/10/2026, usuário,
  corrigindo a ordem do mesmo dia: *"é algo de graça, enquanto o jackstraw é um
  item que gasta 1x"*): Fada → **Saddle (Born of Fire)** → Jackstraw → "Ok"
  comum; a espera de 2 s depois da contagem pergunta pelas duas. A caixa
  dela revive NO LUGAR sem perder Exp, abre por cima da comum, e é achada pelo
  TEXTO (`TEMPLATE_ANCHORS["saddle"]`, recorte do print de 16/10). Também tem a
  fileira Ok/Cancel do convite da Fada (0,976), e o convite a recusa
  (`outra_caixa_de_reviver`). **A HH também a aceita** (usuário, 13/12/2026);
  a BC não (`aceitar_saddle=False`): a ordem dela não foi pedida e não mudou.
- **ACABADA A CONTAGEM, O "Ok" COMUM ESPERA O JACKSTRAW ATÉ 2 s**
  (`core/caixas_do_reviver.ESPERA_PELO_JACKSTRAW`, número do usuário).
  Perguntando a cada `PASSO_PELO_JACKSTRAW` e saindo no instante em que a caixa do item abre: clicar o
  comum antes dela custa a Exp que o item existe para poupar. Quem não tem o
  item paga os 2 s por morte. Vale para o APP e a BC.
- **O REVIVER SOZINHO REPETE ATÉ PEGAR, E A REPETIÇÃO NUNCA CLICA ÀS CEGAS.**
  Logo depois da morte a caixa diz "Revive will be permitted in N seconds" e não
  há "Ok" que funcione. O APP reclica na `CADENCIA_DO_CONVITE` até `hp > 0` ou o
  teto; a reserva de ponto fixo (sem captura) só vale no primeiro clique.
- **N MORTES SEGUIDAS PARAM O APP DA CONTA** (16/10/2026, usuário: "Parar após
  N mortes", 1 a 5, padrão 3, `AppConfig.mortes_para_parar`). **A MORTE CONTA
  AO REVIVER** — nunca a tentativa: três "Ok" sem efeito no mesmo cadáver
  paravam a conta na 1ª morte. Revive pela **Fada online** não conta (Fada
  configurada mas deslogada = sem Fada). "Seguidas" = zera depois de **2 h sem
  morrer**; voltar ao ponto NÃO zera. O reviver que não pega tem teto próprio
  (`TENTATIVAS_DE_REVIVER_POR_MORTE` = 3 no mesmo cadáver ⇒ para). A volta que
  falha não conta: tenta de novo e a coleira termina o caminho.
- **A FADA DO APP TEM O MESMO CICLO DA MORTE** (25/11/2026,
  `fada_montagem._ciclo_da_morte_da_fada`, perguntado no `FadaDoTime.rodar()`
  antes de cada giro): morta, sai do mural na hora, revive na hora (Saddle →
  Jackstraw → Ok), vai para o Histórico, conta para o "Parar após N mortes" da
  conta DELA e volta pelo mesmo caminho da macro
  (`retorno_ao_spot.depois_de_reviver`). Só no laço próprio: a Fada da HH e a do
  PCP chamam `_uma_volta` direto e têm a morte da rotina delas.
- **A VOLTA DEPOIS DA MORTE TERMINA A PÉ** (16/10/2026): o `Navigator` monta se
  há tecla de montaria, e o fim de `voltar_ao_ponto` sempre desce
  (`ensure_dismounted(permitir_em_batalha=True)`), chegando ou não. Montado o
  jogo recusa toda skill — a conta01 chegou montada e morreu sem atacar.
- **A VOLTA DEPOIS DA MORTE VAI PELO MAPA GRANDE** (17/10/2026,
  `bot/retorno_ao_spot.py`): longe (> 35) mira pela coordenada do cursor na
  memória e clica direito — o JOGO contorna parede; spot em outro mapa, pela
  placa mais perto dele; perto, minimapa encadeado. Monta só no começo, fora de
  combate, e não troca no caminho; parado reemite (0,8 s, 3 s até o 1º passo).
  **UM dono do mapa por janela** (`mapa_grande.trava_da_janela`). O M é
  interruptor: só se aperta depois de CONFERIR o estado pela TELA (o rodapé
  "Right-click on map to walk to destination."), nunca pelo cursor — com o
  endereço velho ou ainda não achado o M alternava. O mapa fecha num `finally`.
  Porquê e números: `docs/decisoes/navegacao.md`, "Mapa grande com mira".
- **TODA MORTE VAI PARA O HISTÓRICO DE MORTES UMA VEZ, ANTES DE REVIVER**
  (`core/mortes.py`, 13/10/2026). Antes, porque o print mostra a caixa do jogo e
  a posição ainda é a da queda. Dois funis, e só dois: no APP, o topo de
  `CicloDaMorte.resolver` (com os MESMOS valores lidos para o diagnóstico); no BC
  e na HH, `RotinaDeCave._vigiar_a_morte`, no laço comum. Morte é a MESMA
  regra nos dois (`morte.morte_confirmada`: zero em duas leituras seguidas —
  as caves trocam de mapa a cada run). A trava só cai com `hp > 0` lido
  (`None` não decide) — o reviver que falha não é morte nova, nas caves e no
  APP (lá o `resolver` é chamado de novo a cada "Ok" que não pega). A
  FASE do cartão é a do último estado VIVO, nunca o RECUPERAR. Gravar nunca
  levanta. Nome do alvo e vizinhança **nunca no cartão**, só no relatório.
- **O ALVO CAÍDO CORTA A VOLTA, E A ORDEM É: SAÍDA DE BATALHA, DEPOIS HP**
  (06/09/2026). *"Se ainda diz 'mob vivo' mas saiu de batalha, é porque a
  leitura está errada e o sair de batalha manda mais, pois garante que não tem
  ninguém batendo no personagem"* — por isso `_a_batalha_acabou` é conferida
  ANTES de `_o_alvo_caiu_pelo_hp`. Inverter a ordem põe uma leitura ruim de HP
  na frente da prova forte.
- **DENTRO DA VOLTA, A PERGUNTA SOBRE O ALVO É SÓ DE MEMÓRIA.**
  `_o_alvo_caiu_pelo_hp` lê `hp <= 0` e nada mais; **HP ilegível NÃO VOTA**.
  `_alvo_morreu` (o veredito completo, da aquisição) continua PROIBIDO no laço:
  ele cai na cascata da TELA quando o HP falta, e a tela custa uma captura por
  consulta — travado por `test_laco_simples_do_app` (removido em 06/10/2026).
- **CAIU O ALVO, A SAÍDA DE BATALHA É CONFIRMADA ATIVAMENTE POR ATÉ 2 s**
  (`SEGUNDOS_PARA_CONFIRMAR_A_SAIDA`). Sai no instante em que a flag baixa;
  estourar o teto **não é fracasso**, é o outro desfecho útil: quer dizer que há
  outro mob batendo, e aí o bot volta a atacar em vez de sentar, andar ou abrir
  a bolsa.
- **O TAB QUE NÃO RESPONDE TEM DE FALAR, E DIZER QUAL DAS DUAS CAUSAS É**
  (06/09/2026). "A tecla não pega" e "não há mob ao alcance" produzem o MESMO
  silêncio no `TARGET_ID` e pedem consertos opostos; só `core/vizinhanca.py`
  separa as duas. Há mob por perto ⇒ **ERROR** (a tecla não chega, ou eles estão
  fora do alcance do TAB); nenhum mob ⇒ **WARNING** de spot vazio. O aviso
  **rearma a cada minuto** — medido: duas contas ficaram 96 e 212 minutos
  apertando TAB sem uma linha no log, porque o aviso saía uma vez por sessão e a
  linha "não trouxe mob vivo" era suprimida justamente quando o TAB emudecia.
  **"Mob" é mob vivo inimigo** (vida máxima na escala 100, vida > 0 — a régua de
  `inimigos_proximos`): até 27/09/2026 `vizinhanca.contar` contava também o pet,
  os jogadores do time e os cadáveres, e com 4 contas no mesmo ponto 221 de 246
  ERRORs acusavam o companheiro a 1 unidade. `vizinhanca.resumo` (o log da
  morte) continua listando toda entidade.
- **NADA RECUSA UM ALVO VIVO POR DISTÂNCIA** (HOTFIX de 06/09/2026, com conta
  morta). O TAB do jogo entrega o mob **mais próximo primeiro** e vai afastando
  a cada toque: recusar o primeiro empurra a seleção para fora, e o bot acaba
  correndo até um mob distante com meia dúzia de outros atrás. **O primeiro
  alvo vivo que o TAB traz é, por construção, o melhor que existe** — procurar
  outro é o próprio dano. `core/coleira_do_ponto.py` virou MEDIÇÃO; se um dia
  houver régua de novo, ela não pode ser feita de recusa (recusa custa TAB, e
  TAB custa distância) — teria de perguntar ANTES do TAB, varrendo
  `entidades_vivas()`.
- **O RELÓGIO DO TIME NÃO TROCA ALVO BOM.** O pedido de TAB dos 4 s
  (`conferir_a_parada`) passa por `_tenho_alvo_vivo()` antes de virar tecla: com
  alvo vivo selecionado, ele é descartado. `_mesmo_alvo_verificado` já deveria
  barrar, mas depende do registro da aquisição — alvo herdado de outra volta
  escapava.


## Espera ativa — `docs/decisoes/espera-ativa.md`

- **TODA espera COM observável passa por `core/espera.ate`**: a pergunta é de
  quem chama, o laço/teto/passo/Parar/telemetria são do orquestrador. Quem não
  tem o que perguntar usa `ctx.tick` e assume por escrito que espera cego.
- **`None` NÃO é "não aconteceu"** — é "não dá para saber" (cliente minimizado,
  sem template, memória ilegível). Tratar os dois igual faz toda volta ir até o
  teto.
- **Espera sem teto nenhum levanta `ValueError`.** Um dos dois — tempo ou
  voltas — é obrigatório.
- **O número de esperas CEGAS pode cair, nunca subir**
  (`tests/test_catraca_da_espera_cega.py`, linha de base de 11/09/2026: 250).
  A catraca também APERTA: converteu uma, baixa o número no mesmo commit.

## Telemetria de latência — `core/cronometro.py`

- **NÃO SE CRONOMETRA NADA ABAIXO DE `PISO_PARA_CRONOMETRAR = 10 µs`.** Medir
  custa **+298 ns** por chamada (medido em 07/09/2026, 200.000 repetições, esta
  implementação): 30% num alvo de 1 µs, 3,0% em 10 µs, 1,2% em 25 µs. Daí
  `Memory.read_int` (~1 µs documentado) **não** ser instrumentado — custaria 30%
  da operação mais repetida do bot para medir o que já se sabe. Quem quer o
  custo da leitura mede a leitura COMPOSTA (`alvo_atual`, `snapshot`).
- **NÃO EXISTE ESCRITA POR CHAMADA.** Cada medição soma num acumulador em
  memória e uma thread solta despeja UMA linha por nome a cada
  `INTERVALO_DE_DESPEJO = 30 s`. Cem mil medições viram **uma** linha — e a
  linha diz mais que as cem mil (n, mínimo, média, máximo). O motivo é medido:
  em 06/09 uma única mensagem gerou 531.411 linhas e 290 MB em 48 minutos.
- **DESLIGADO CUSTA ZERO, não "quase zero"**: baixado o interruptor
  `TELEMETRIA_LIGADA`, `@cronometrar` devolve a **função original**, sem
  embrulho. Um `if` dentro do wrapper custaria a chamada extra que a medição
  acima cobra.
- **O ACUMULADOR É POR THREAD.** `ac.n += 1` não é atômico entre threads e um
  `Lock` no caminho quente pagaria mais que a medição. Por thread resolve os
  dois — e o despejo já sai separado por conta.
- **O LOG É SEPARADO E NÃO PROPAGA** (`logs/latencia/`, `propagate = False`).
  Misturar com o log de dev empurraria a evidência de defeito para fora da
  janela curta dele (4.000 linhas). A retenção, a compressão e o arquivo morto
  são REUSADOS de `core/log_limitado.py`, não reescritos.
- **TELEMETRIA QUE DERRUBA O BOT É PIOR QUE TELEMETRIA NENHUMA**: o laço do
  despejo engole exceção, e exceção no bloco medido é **medida e sobe**.
- **O PACOTE INTEIRO É MEDIDO, mas o embrulho SE APOSENTA**
  (`core/instrumentacao.py`, 07/09/2026). Pedido do usuário: *"em todos os
  módulos, funções e laços, para que mesmo o que já esteja testado e
  documentado seja retestado"*. São **1.631 funções**; embrulhar todas de forma
  permanente deixaria o bot mais lento para descobrir que ele está lento. Então
  cada embrulho mede `AMOSTRAS_PARA_DECIDIR = 20` chamadas e, se a média ficou
  abaixo do piso, **devolve a função original no lugar dela**. O CENSO FICA: a
  aposentada continua no relatório com o seu n, mínimo, média e máximo. Medido:
  **1.292 funções instrumentadas em 0,3 s**.
- **A INSTRUMENTAÇÃO TOTAL NUNCA ACONTECE NO IMPORT.** **56 arquivos de teste**
  leem `inspect.getsource` de métodos reais; um wrapper no lugar do método
  quebraria os 56 de uma vez. Quem chama é o supervisor, com o bot subindo —
  único ponto por onde todo ecossistema passa. Ficam de fora: o próprio
  cronômetro (recursão), geradores (mediria a criação, não a execução), dunder,
  e `tools/`.
- **O RELATÓRIO ORDENA POR TOTAL, NÃO POR MÉDIA**
  (`python -m blazesbot.core.relatorio_de_latencia`). Uma função de 400 ms
  chamada 3× custa 1,2 s; uma de 0,4 ms chamada 20.000× custa 8 s — a média
  premia a primeira e é a segunda que decide a duração da run.
- Travado por `test_cronometro` (removido em 06/10/2026) e
  `test_instrumentacao_total` (removido em 06/10/2026).

## O log de dev — `docs/decisoes/sistema.md`

- **RETENÇÃO DE 3 DIAS** (`DIAS_DE_ARQUIVO_MORTO = 3`; era 2 de 06/09 a
  30/09/2026, quando o usuário padronizou com o Histórico de Quedas). Era 7, e o
  motivo da mudança **não é disco, é a qualidade da resposta**: o log de dev é a
  fotografia do bot DE AGORA, e sete dias pressupõem código estável por sete
  dias. **Já custou um veredito errado** — uma auditoria do ponteiro de nome
  varreu os 7 dias (1.160.883 linhas) e deu "50,4% ilegível", mas os consertos
  `d9bc023` e `1a5b19c` entraram em 01/09 às 15:20 e 15:34: metade da amostra
  descrevia um bot que não existe mais. Refeita em 2 dias, a mesma medição deu
  **46,8%** (231 leituras). Diretiva do usuário: *"ter lixo ou informação que se
  tornou irrelevante atrapalha em vez de ajuda."*
- **A VARREDURA É PERIÓDICA, NÃO SÓ NO ARRANQUE**
  (`INTERVALO_ENTRE_LIMPEZAS = 3600`). Ela rodava uma vez por processo, no
  `__init__`, e o bot fica ligado por dias — a retenção existia no papel e não
  acontecia. Medido em 06/09: **324 MB** na pasta, 298 MB no arquivo do dia sem
  comprimir, o de ontem nunca comprimido e **cinco dias velhos** que já deveriam
  ter sido apagados.
- **A VARREDURA RODA NUMA THREAD DAEMON, FORA DO CAMINHO QUENTE.** `emit` roda
  com o lock do handler segurado: comprimir centenas de MB ali dentro pararia o
  log de TODAS as contas pelo tempo do gzip.
- **NUNCA SE COMPRIME O QUE AINDA RECEBE LINHA.** O arquivo de HOJE está fora por
  construção, e o de ontem só entra depois de
  `SEGUNDOS_DE_SILENCIO_ANTES_DE_COMPRIMIR = 60` — na virada da meia-noite ele
  pode receber a última anexação de uma poda começada antes das 00:00, e
  `_comprimir` copia e apaga o original.
- **QUEM DIZ DE QUE DIA É O CONTEÚDO É O NOME, NÃO O MTIME.** O mtime muda a cada
  anexação; um arquivo velho que recebeu linha hoje sobreviveria à retenção para
  sempre.
- Travado por `test_retencao_dos_logs` (removido em 06/10/2026).


## Atualização pelo GitHub — `docs/decisoes/sistema.md`, seção "ATUALIZAÇÃO PELO GITHUB"

- **A atualização NUNCA toca o que é do usuário:** `data/config.json`,
  `calibracao.json`, `stats_diarias.json`, `logs/` e PNG acrescentado em
  `data/templates`. O ZIP não traz nenhum deles e a cópia é `/E` sem expurgo;
  `/MIR` só em `_internal/` e `dist/`. Nunca ponha `config.json` no pacote.
- **O pacote é PÚBLICO: nada pessoal entra** (`empacotar.FORA_DOS_TEMPLATES`):
  nem `aprendidos/` (recorte do nick), nem print de tela cheia de `entrada/`
  (nick, guild, chat) -- corte por tamanho, acima de 60 KB não é template.
- **Nada baixado fica na máquina:** a pasta temporária sai no fim, com
  sucesso ou falha (e já na falha do download, do lado do Python).
- **Só oferece versão MAIS NOVA, nunca só "diferente"** (`mais_nova`): um
  `.exe` do `21` mandado na mão é mais novo que a release e não pode ser
  rebaixado. Versão = `vAAAA.MM.DD-HHMM`; mudar o formato quebra a ordem.
- **Tudo que pode falhar falha com o app ABERTO** (`preparar`); só então as
  contas param e o `.bat` é solto.
- **O aviso não incomoda:** uma faixa só, que fica até "Atualizar agora" ou
  "Atualizar depois", sem bloquear o bot; "depois" cala até reabrir o app.
- **A conferência é assíncrona:** thread própria do pywebview, teto de 10 s,
  a cada 5 min (provisório, 27/10/2026) -- nunca no laço das contas.


## A janela do app — `docs/decisoes/interface.md`, seção "A janela branca"

- **UM BLAZESBOT POR PASTA.** Abrir o bot com ele já aberto não abre outro: o
  segundo avisa no console, faz o aberto piscar na barra de tarefas e sai
  ANTES de ligar o log e sem gravar a `config.json` (`core/instancia_unica.py`,
  travado por `tests/test_instancia_unica.py`). Dois abertos davam janela
  branca (o WebView2 do segundo se liga ao do primeiro e cai) e gravavam a
  mesma config.
- **O AVISO NÃO ROUBA FOCO:** pisca na barra de tarefas; nada de
  `SetForegroundWindow` (`tests/test_bot_fantasma.py`).
- **A ABERTURA NÃO IMPORTA A AUTOMAÇÃO.** O `web_app` não importa no topo
  nada que puxe cv2, numpy, win32ui, pymem, psutil ou o supervisor. O
  acesso é pela `web_automacao.automacao()`, sob demanda e com trava, e a
  thread de aquecimento a carrega quando a tela termina de carregar
  (seção "A abertura lenta"; travado por `tests/test_abertura_leve.py`).

## A tela de contas — `docs/decisoes/interface.md`

Reordenação por arraste, grupos do usuário, coluna Função e estados da linha.
Pedidos entre 28/08 e 06/09/2026.

- **A ORDEM DAS CONTAS É A ORDEM DO ARRAY `accounts`.** Não existe campo de ordem
  e **não pode existir**: seriam duas fontes de verdade, com a pergunta sem
  resposta "se discordarem, quem manda?". Reordenar é
  `BotConfig.reordenar_contas(uids)`, e `save()` grava.
- **A IDENTIDADE DA CONTA NA INTERFACE É `Account.uid`, NUNCA O ÍNDICE.** Com a
  tabela reordenável, escrita por índice grava **a senha na conta errada** —
  login quebrado e senha certa perdida, sem desfazer. A tela nunca recebe uid
  repetido (`garantir_uids_unicos`, na leitura do arquivo E antes de responder a
  lista): duas contas com o mesmo uid são indistinguíveis para ela.
- **REORDENAR NÃO PODE PERDER CONTA.** Desduplica por identidade de OBJETO, põe
  no fim quem a tela não citou, e **aborta** em vez de gravar lista menor.
- **`Account.grupo` É RÓTULO VISUAL.** **Nenhum caminho do bot pode ler dele** —
  travado por AST. Ordem, **time do APP** (`time_logins`, por login, no líder) e
  **grupo** são ORTOGONAIS; nenhuma deriva da outra.
- **O ARRASTE NÃO TEM DEBOUNCE.** Grava no soltar; se falhar, a tabela recarrega
  do backend — a tela nunca mostra ordem que o disco não tem. Debounce é o que
  perde a última alteração quando a janela fecha.
- **UMA coluna "Função"**, não três de caixa: o rótulo tem de ficar DENTRO do
  controle. Selo é **só a sigla** (virão mais funções, e quem separava BC de HH
  sempre foi a sigla — dois pictogramas de caverna não se distinguem a 16px).
- **O `<input type="checkbox">` NATIVO fica**, escondido sob o `<label>` e nunca
  com `display: none` (tiraria do Tab). **Alvo de clique ≥ 24×24** — eram 14×14,
  quatro por linha.
- **QUATRO ESTADOS, QUATRO CANAIS**, porque coexistem: selecionada → BORDA;
  inativa → OPACIDADE; no ar → PONTO; ativa e parada → nada. `.linha-ativa`
  significa **selecionada**, não "conta ativa". **ZEBRA E CARDS SÃO PROIBIDOS**:
  zebra consome o fundo (canal de "selecionada") e card quebra o alinhamento
  entre contas, o arraste e o cabeçalho de grupo (`colspan`).
- **A COLUNA RUN SÓ SE PREENCHE PARA CAVE.** O APP é macro de teclado: não existe
  "run" ali. Conta parada mostra **vazio, não zero**.
- **O PONTO DE CONEXÃO É CONFERIDO, não deduzido.** "Estar na lista do resumo"
  não é "estar no ar": `conectada` passa por `IsWindow` (o handle fica em cache
  depois da janela morrer) e `relogando` exige `not stop_event.is_set()` —
  **encerrar de propósito não é queda**. Vermelho tem pulso mais rápido além da
  cor.
- **AS CORES DO PONTO, E A ORDEM É A REGRA** (usuário, 13/10/2026): amarelo
  FIXO = parada até você agir (`parada`: freio das mortes, personagem errado,
  senha errada) > amarelo PISCANDO = parada por problema que o bot tenta
  resolver (`problema`: erro na sessão, erro de estado ou
  `FALHAS_EM_SEQUENCIA` falhas seguidas na cave) > vermelho = **personagem
  fora do mundo** (abrindo, no login ou reconectando — `conectada` exige login
  concluído, não só janela viva) > verde = no mundo, com ou sem função.
  **Morrer e voltar ao ponto NÃO é amarelo**: a função continua. Quem decide
  cada sinal é o BACKEND (`gerente.summary`); a tela só escolhe qual aparece
  (`luzDe`). Cada cor tem ritmo próprio (2,4 s / 1,6 s / 1 s / fixo).
- **POSIÇÃO DAS JANELAS DO JOGO** (usuário, 23/10/2026): o botão "Salvar
  posições" grava TODAS as janelas abertas de uma vez (`Account.janela_x/y`,
  posição "normal" do `GetWindowPlacement`, que vale minimizada); a borracha
  esquece todas. A restauração roda a cada abertura do cliente, DEPOIS do
  carregamento, e **só move — nunca redimensiona** (o jogo para de desenhar
  depois do primeiro redimensionamento). Monitor que não existe mais: a janela
  fica onde o Windows abriu. Código: `bot/posicao_da_janela.py`.
- **CONTA DESMARCADA SAI DO RESUMO NA HORA** (`own_stop` ou thread morta). O
  supervisor parado só deixa a lista na sincronia seguinte, e até lá a tela o
  pintava "caiu, reconectando". Exceção: o bloqueado por senha errada fica,
  para o amarelo fixo dizer por quê, até a conta ser marcada de novo.
- **QUEM PRECISA DE VOCÊ APARECE NA FAIXA ACIMA DA TABELA, com o motivo escrito**
  (22/12/2026). O balão da linha não basta: a conta com senha errada é desativada
  pelo bot e fica apagada. O motivo dela vem de `BotManager.bloqueadas()`, que
  responde também com o bot parado. A linha não muda de canal por causa disso.
- **A SEGUIDORA DE TIME NÃO É "SÓ LOGIN"** — ela roda a macro do líder com
  `AppConfig.enabled` desligado. **Um líder que é ele próprio seguidor não lidera
  ninguém**: a cadeia tem de ser resolvida.
- **O ÍCONE DA BARRA DE TAREFAS EXIGE AppUserModelID**, não só `icon=`. O
  `webview.start(icon=)` aplica na JANELA (medido com `WM_GETICON`), mas sem
  `SetCurrentProcessExplicitAppUserModelID` o Windows agrupa sob o `python.exe` e
  usa o ícone DELE. Vai no **começo** do `run()`. O `.ico` é gerado em **DIB
  clássico** (o `System.Drawing.Icon` do WinForms é o consumidor mais restrito) e
  **sem 256** — nada na barra passa de 48.
- **O TOPO MOSTRA SÓ "BlazesBot".** O bot roda BC, HH e APP.
- **O APP ABRE `dist/`, NÃO `web/`** — e o `3-INICIAR-WEB.bat` não faz build,
  enquanto o backend é lido do código-fonte em toda execução. Alteração em
  `web/` sem `npm run build` põe o usuário rodando Python de agora com tela de
  horas atrás, e o defeito aparece como "funcionalidade que funcionava parou",
  sem nada errado no código. Travado por `tests/test_dist_atualizado.py`, que
  compara CONTEÚDO (as chaves de i18n do HTML), nunca data de arquivo.
- **TODO TOKEN DE FUNDO TEM VERSÃO CLARA.** Fundo sem versão clara é área da tela
  no tema errado, e o defeito é silencioso. Faltava `--color-cab`: a barra de
  título ficava escura no tema claro e os botões dela, que usam `--color-ink`,
  desapareciam. O **nome** usa `text-ink`, nunca `text-white`; o **ícone** não
  muda — ele é a identidade e tem contraste próprio nos dois temas.
- **A TROCA DE TEMA DESLIGA AS TRANSIÇÕES POR UM QUADRO** (`.trocando-tema`, e o
  handler a tira depois de DOIS `requestAnimationFrame`). Cor que vem de custom
  property e está numa lista de transições **fica presa no valor do tema
  anterior** — o Blink não reavalia. Medido: 200+ elementos. Nunca consertar isso
  tirando `color` de cada regra: a próxima regra nova nasceria com o defeito.
- Travado por `tests/test_ordem_e_grupo_das_contas.py` (30) e
  `test_tabela_de_contas_visual` (removido em 06/10/2026) (25).

## A janela Editar — `docs/decisoes/interface.md`

Refatoração de 06/09/2026: exclusividade das funções, tooltip e altura das abas.

- **UMA CONTA TEM UMA FUNÇÃO SÓ.** BC, HH e APP são MUTUAMENTE EXCLUSIVAS:
  marcar uma **troca**, nunca soma. Não é regra de tela — quem impõe é
  `BotConfig.definir_funcao_da_conta`, o **único** ponto de escrita das três
  flags. `alternar_farm`/`alternar_hh`/`alternar_app` **não podem voltar**: em
  duas chamadas ("desliga BC", "liga HH") existe um instante com as duas ligadas,
  e o supervisor lê os campos a cada volta.
- **CONFIGURAÇÃO COM DUAS MARCADAS É INVÁLIDA, e sobe CORRIGIDA.** O critério é a
  precedência LEGADA (app > hh > bc) — a que o laço do supervisor já praticava —
  para o bot continuar fazendo exatamente o que fazia. Não é o laço que resolve
  em silêncio a cada ciclo: `from_dict` normaliza uma vez.
- **O CONTROLE DA TELA É RÁDIO, com `name` por conta.** Caixa comunica semântica
  falsa. Sem `name` único os grupos se misturam entre linhas.
- **"NENHUMA FUNÇÃO" É ESTADO VÁLIDO, e tem de ser ALCANÇÁVEL pela tabela.** A
  conta sobe, loga, reloga e não faz mais nada. Clicar no que já está ligado
  desliga — e esse clique se resolve **a partir do selo**: o rádio é escondido
  (`position: absolute; opacity: 0`) e quem o recebe é o `<span>` IRMÃO dele
  dentro do mesmo `<label>`. Rádio nativo não desmarca sozinho, e no rádio já
  marcado o `change` também não dispara: sem tratamento próprio, ligar o BC era
  uma porta sem volta.
- **O ESPELHO AO VIVO TAMBÉM É EXCLUSIVO.** Ele corrigia BC e HH de forma
  independente, e com rádio isso **reintroduzia a função antiga a cada poll de
  1,5 s** — medido na tela.
- **TROCAR COM O BOT RODANDO É PERMITIDO, e AVISA o custo.** Trocar no meio de
  uma run da cave perde aquela run (teleporte gasto, boss vivo). Bloquear seria
  tirar uma função que o usuário usa; avisar deixa a decisão com ele.
- **O BALÃO DE AJUDA VIVE NO `<body>` E É POSICIONADO EM COORDENADA DE
  VIEWPORT.** `getBoundingClientRect()` já é relativa ao viewport e o balão é
  `position: fixed` — **somar `window.screenX`/`screenY` o joga para fora da área
  visível**. Ele grampeia nas quatro bordas (a janela é travada em 1200×800).
- **ALTURA DE PAINEL NÃO SE CALCULA À MÃO.** Nada de `calc(90vh - 160px)`: o
  corpo do painel (`.folha-corpo`) é `flex: 1; min-height: 0` dentro de um flex
  de altura fixa. Cabeçalho, abas e rodapé são `flex-shrink: 0` — Salvar e
  Cancelar ficam acessíveis em qualquer aba.
- **O "?" MORA DENTRO DO `.rotulo-campo`**, não como filho próprio do campo: o
  `.campo-editor` é `flex-direction: column`, e ali o "?" cairia numa linha só
  dele, gastando uma linha por campo.
- **A TELA NÃO ROLA; SÓ A LISTAGEM GRANDE ROLA** (usuário, 22 e 23/12/2026).
  Vale para a view inteira. Há dois tipos de rolagem:
  - **Por opção: proibida.** O conteúdo caberia e só rola pelo jeito que a tela foi
    montada: campos de configuração, botões, opções, o corpo de uma aba ou modal.
    Cabe inteiro, com todas as opções ligadas e a conta rodando, sem perder beleza
    nem facilidade. Não coube? Reorganize o espaço.
  - **Necessária: permitida.** Listagem grande, de muitos itens iguais: contas,
    caves, passos da macro, itens, log, quedas, avisos. Rola SÓ a lista, por dentro;
    cabeçalho, filtros e botões ficam parados. Não esprema a lista nem a divida em
    colunas só para não rolar (a macro em duas colunas foi reprovada pelo usuário).

  Na dúvida, é por opção: reorganize ou pergunte antes de deixar rolar. Meça em 1184×761, a área útil da janela real, com o retrato no cabeçalho (ele tira 9 px).
- **O EDITOR ABRE NA ABA DA FUNÇÃO EM USO** (usuário, 22/12/2026). Sem função, ou
  sem login ou senha, abre em Personagem; o Editar do aviso de Contas também, porque
  a senha está lá.
- **O RÓTULO FICA EM CIMA DO CAMPO, NAS CINCO ABAS.** Em caixa alta pequena, e
  sem exceção — a grade de teclas já teve o rótulo ao lado, cortava 59px de
  altura e foi **reprovada pelo usuário** por ser a única aba com outro formato.
  Altura se ganha pela largura da coluna, que é invisível, não pelo formato, que
  é o que a pessoa vê.
- **RÓTULO É ELEMENTO, NUNCA NÓ DE TEXTO SOLTO.** Texto solto dentro de `.campo`
  não é selecionável em CSS: não recebe estilo, não trunca e não alinha.
- Travado por `test_janela_editar` (removido em 06/10/2026) (16).

## A migração para Vue — `docs/decisoes/interface.md`, seção "Migração para Vue 3"

- **A TELA É A VUE DESDE 29/09/2026** (troca autorizada pelo usuário). O
  `web/v3.html` é só o ponto de montagem; `web/app.html` e o legado
  `web/main.js` saíram, e o `vite.config.js` tem uma entrada só.
- **PARIDADE ANTES DE MELHORIA.** Tela migrada que perde comportamento não é
  migração. A lista do que a aba Contas perdeu está na decisão, item por item.
- **OS TESTES DE GUARDA LEEM `web/src-v3/`**, por um módulo só
  (`tests/fonte_da_vue.py`). Foram reapontados na troca, **nunca apagados**:
  garantia que reprova se conserta na TELA, não tirando a asserção.
- **LITERAL QUE VIRA DADO SAI DO TESTE EM SILÊNCIO.** Teste que extrai `chamar("x")`
  ou `t("chave")` do fonte continua verde quando a string passa para uma tabela, mas
  deixa de conferi-la. Ao parametrizar componente, compare o que o teste extrai antes
  e depois, e mantenha o literal visível para ele (ex.: getter).
- **SUCESSO SÓ COM A RESPOSTA DO BACKEND** (22/12/2026). `chamar()` devolve `null`
  quando o Python falha. Toda ação que grava ou manda no bot passa a resposta por
  `deuCerto()` (`useConfirmar.js`) antes do toast de sucesso; a falha vira aviso
  que não some sozinho. Erro com texto para ler nunca sai em toast.
- **`t("x") || "fallback"` NÃO É REDE.** `t()` devolve a própria chave quando ela
  falta, e a chave é texto verdadeiro — o fallback nunca entra. Chave usada tem
  de existir em `blazesbot/locales/traducoes.json` — travado por
  `tests/test_vue_chaves_de_traducao.py`.
- **A CAMADA VISUAL DA VUE É SÓ DELA.** `web/src-v3/estilo.css` e os `<style>` dos
  componentes, sempre em `@layer components`. O `style.css` fica com o Tailwind,
  o `@theme`, os tokens e a declaração das camadas — regra de componente nova não
  vai para lá.
- **O `style.css` É O PRIMEIRO IMPORT do `web/src-v3/main.js`.** A ordem dos imports
  é a ordem das camadas: com um componente antes, o reset do Tailwind zera a
  tela inteira. Travado por `tests/test_vue_ordem_dos_estilos.py`.
- **CLASSE USADA POR DOIS COMPONENTES MORA NO `estilo.css`**, nunca no `<style>`
  de um deles — lá ela é dependência escondida.
- **O EDITOR GRAVA O MESMO PACOTE DO LEGADO**, campo a campo
  (`web/src-v3/editor/formulario.js`, lendo pelo TEXTO que o DOM entregaria —
  `lido()`). Mudar a forma do pacote é mudar o backend.
- **DIÁLOGO MODAL PRENDE O FOCO E O DEVOLVE** a quem abriu (`web/src-v3/foco.js`).
  Editor, janela dos itens e confirmação **não fecham por Esc nem por clique no
  fundo**: o Esc limpa campo de tecla, o fundo perderia o digitado, e o "não" do
  portão do Iniciar é uma AÇÃO.
- **SAIR COM ALTERAÇÃO POR SALVAR PERGUNTA** (22/12/2026): X e Cancelar do editor, e
  a troca de aba em Cliente. Navegar é por `irPara()` (`useBot.js`), que consulta a
  tela aberta; escrever em `secaoAtiva` direto pula a pergunta.
- **TECLA REPETIDA: a aba Teclas recusa, a aba APP aceita** — regra de
  ecossistema. A verificação (`teclaEmUso`) só é chamada pela aba Teclas.
- **ÂMBAR COMO TEXTO USA `--ambar-texto`**, nunca `--color-accent`: no tema claro
  o âmbar da marca dá 2,6:1.

## As versões 2 e 3 da tela — `docs/decisoes/interface.md`, seções "A versão 2" e "A versão 3"

- **A TELA É A V3, E SÓ ELA** (`web/src-v3/`, página `web/v3.html`, que o
  `web_app.run` abre; o build tem uma entrada só). A barra de título não tem
  seletor de versão desde 06/10/2026, e a V1 (`web/src/`, `index.html`) e a V2
  (`web/src-v2/`, `v2.html`) foram APAGADAS em 13/10/2026, a pedido do usuário.
- **O EDITOR GRAVA O PACOTE DE SEMPRE** — reorganizar abas é só tela: campo
  novo ou forma nova do pacote é backend.
- **OS TESTES DE GUARDA LEEM A V3** (a que roda), pelo `tests/fonte_da_vue.py`.
  Até 13/10/2026 eles ainda liam a v1, que o app já não abria desde 06/10.
- **A TECLA MOSTRADA AO LADO DE UMA REGRA É SÓ LEITURA.** Quem escolhe tecla é a
  aba Atalhos, onde mora o filtro de tecla repetida.

## Pausa de teste por conta — `core/pausa_de_teste.py`, `docs/decisoes/sistema.md`

- **Arquivo `data/pausa_de_teste/<login>` = pausa SÓ daquela conta**, até o
  instante (epoch) escrito nele. É o canal da IA no teste ao vivo (skill
  `live-game-test`); a interface não usa.
- **Arrendamento, nunca interruptor:** vence sozinho, teto `PRAZO_MAXIMO`
  (600 s). Teste que morre no meio não deixa conta parada.
- **Combina por OU com o botão Pausar** (`PausaDaConta`): apagar o arquivo nunca
  solta a pausa que o usuário pôs.
- **Pausa não cala o vigia de queda** (`sentinela`): durante a pausa, ação de
  teste que pareça queda (fechar janela, desconectar) ainda dispara o relogin.
- **Pausa segura também o ClientGate** (15/11/2026, `b170ff7`): a pausa (a de
  teste e o botão Pausar) é conferida no `ClientGate._sessao(ctx)`, ANTES da
  trava entre processos. Antes só segurava tecla e clique, e uma conta pausada
  vendeu e teleportou pelo gate. `ctx` sem `wait_if_paused` (o da sonda) não pausa.

## A porta do celular — `web_celular.py`, `docs/decisoes/interface.md`

O painel do celular (`I:\Celular`, fora deste repositório) manda ordens ao bot por uma porta HTTP local deste processo.

- **Lista fixa** (`_ORDENS`): iniciar, parar, pausar, retomar. Nunca entra ordem que
  rode programa, leia arquivo ou toque em senha: o processo é administrador.
- **Sempre pela `Api`**, nunca pelo `_App`: as recusas moram lá.
- **O celular não responde pergunta.** Se a tela do PC perguntaria algo, a ordem é recusada com "pelo computador".
- **Só `127.0.0.1`**, chave nova por abertura em `data/celular.json`, `Host` exato e sem `Origin`. Travado por
  `tests/test_porta_do_celular.py`. No `.exe` nunca abre.
- `_App.iniciar` leva `@um_por_vez`: PC e celular ao mesmo tempo criariam dois `BotManager`.

## O jogo e a tela que desliga — `core/queda_ao_acordar_a_tela.py`, `docs/decisoes/queda-ao-acordar-a-tela.md`

- **Todo `client.exe` aberto recebe os DOIS consertos** (`d3d8.dll` e o próprio jogo), com ou sem conta no bot (`iniciar_vigia`, ligado em
  `web_app.run`). Sem ele, a tela que acorda fecha o jogo.
- **Só escreve com a assinatura inteira e única.** Versão diferente fica como está, com aviso no log.
- **Os dois `pop ecx` não saem:** sem eles a pilha da thread do Windows volta errada.
- **Com a tela apagada, foto da janela é foto VELHA** (19/12/2026). Toda captura passa por `core/vision/captura.py`,
  que nessa hora usa `core/captura_pelo_jogo.py` ou responde `None`. Captura nova fora dali fica cega sem avisar.
- **A rotina da foto sempre solta o backbuffer**, e a trava dela tem prazo curto: o vigia de queda fotografa dentro da
  espera do ClientGate, na mesma thread.

## Auto-consciência: diagnóstico para IA e estratégias — `docs/decisoes/auto-consciencia.md`

- **O bot NUNCA reescreve os próprios `.py`.** Adaptação em execução é dado
  (`data/estrategias/<login>.json`); mudança de código é da IA, guiada pelo
  relatório (`python -m blazesbot.tools.relatorio_ia`).
- **No `.exe` o diagnóstico para IA fica SEMPRE desligado** (regra do usuário,
  23/11/2026: ligado, ele fazia o BlazesBot fechar no PC do Bob). Liga só no
  código-fonte (`DIAGNOSTICO_PARA_IA = not sys.frozen`). O `21-GERAR-EXE` e o
  `22-PUBLICAR-ATUALIZACAO` recusam empacotar com ele ligado
  (`empacotar.diagnostico_ia_desligado_no_exe`), e o portão trava o commit
  (`tests/test_diagnostico_ia_no_exe.py`).
- **`core/diagnostico_ia.py` e `core/estrategias.py` não importam `bot/`.** Os
  ecossistemas só emitem (logando) e consultam (`vale`).
- **O handler de diagnóstico nunca levanta, nunca lê tela, nunca chama o
  ClientGate e nunca pega trava do bot**: quem loga pode estar segurando uma. O
  estado da conta é memória, lida só quando um evento é gravado.
- **Evento repetido não vira linha repetida**: 1 linha na primeira ocorrência
  da chave (conta, arquivo, linha, categoria) + 1 resumo por
  `JANELA_DA_REPETICAO`.
- **Laço improdutivo = mais de `LINHAS_POR_SEGUNDO_QUE_E_LACO` (100) linhas por
  segundo da mesma thread no mesmo ponto.** Corte medido (legítimo 35/s,
  defeitos 952/s); ponto legítimo que passar disso se conserta NELE (logar uma
  vez), não no corte.
- **Estratégia suspensa não é estratégia apagada**: o primário volta a ser
  tentado sozinho, e a reserva TEM de rodar sempre que o primário é pulado.
  `MEMÓRIA PRIMEIRO` continua valendo.
- **Teto, cadência e ordem de métodos não mudam sozinhos**: o relatório mostra
  o teto que estoura e o que sobra; quem muda é a IA, com medição.
- **Chave de estratégia só em decisão rara** (segundos a minutos entre uma e
  outra); nunca em laço de combate ou de navegação.
- **Classificar no ponto de origem**: `log.x("...", extra={"ia": "<CATEGORIA>",
  "dica": "esperado X, veio Y"})`. Sem marca, WARNING nasce `AVISO` e
  ERROR nasce `ERRO_LOGICA`.

---
## CLI-Anything em testes — `docs/decisoes/testes.md`

- **TODO TESTE DO BOT RODA PELO CLI-Anything.** Nenhum teste de `tests/`, de
  `blazesbot/` nem de qualquer script de validação do bot executa o código direto
  via `python -m` ou `python script.py`. Pelo `cli-hub launch <cli-do-bot>` ou
  pelo comando gerado em PATH (`cli-anything-blazesbot`). Sem exceção por ser
  "só um teste rápido".
- **TODO TESTE DE JOGO EM TEMPO REAL RODA PELO CLI-Anything.** Teste ao vivo
  (skill `live-game-test`, `live-login-test`, `e2e-runner`, rodada na cave/HH)
  aciona o bot pelo CLI gerado, não pelo interpretador local. O agente opera o
  jogo como faria em produção: comando, saída JSON, REPL.
- **O CLI É A ÚNICA PORTA DE ENTRADA.** Se o teste não passa pelo CLI-Anything, não
  é teste do que roda no usuário. Não existe atalho "direto no Python" para
  validar comportamento.
- **Saída JSON é a prova.** Todo comando de teste usa `--json` (ou o equivalente
  do REPL) e o resultado é conferido como dado estruturado, não como texto na
  tela.
- **O comando é registrado como evidência.** No relato do teste fica o comando
  exato (`cli-hub launch ...` / `cli-anything-blazesbot ...`) e a causa concreta
  (aprovado / reprovado / não executado / bloqueado).
- Travado por `tests/test_cli_anything_em_teste.py` (um teste que confere que
  cada ponto de entrada de teste chama o CLI gerado e não o Python direto).

