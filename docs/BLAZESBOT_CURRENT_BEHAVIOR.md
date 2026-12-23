# BlazesBot hoje: visão funcional para outro agente

Atualizado em 06/11/2026 a partir do código, do grafo Graphify e da documentação existente. Este guia explica o produto e seus limites; não substitui `AGENTS.md`, `docs/INVARIANTES.md` nem as decisões e medições específicas em `docs/decisoes/`.

## Em uma frase

BlazesBot é um aplicativo desktop Windows que configura, acompanha e automatiza sessões de Talisman Online em várias contas, por meio de uma interface Vue exibida em pywebview e de rotinas Python especializadas para login, monitoramento, navegação e diferentes modos de automação.

## O que o usuário opera

O programa é apresentado como um painel local, não como um site hospedado. A interface permite administrar contas, selecionar suas configurações e modos, acompanhar estado, estatísticas, quedas e logs, e comandar início/parada. A tela é Vue 3 em JavaScript (`web/src-v3/`); o app desktop abre o build em `dist/` com WebView2 através de `blazesbot/web_app.py`.

O frontend não contém a regra de negócio do bot. Ele chama métodos públicos da classe `Api` pelo objeto `window.pywebview.api`; essas chamadas são RPC local e retornam Promises, não requisições HTTP ou REST. O composable `usePywebview.js` centraliza chamadas e espera a ponte ficar pronta. Estado e logs são consultados pela interface usando os mecanismos de polling existentes.

## Como uma sessão percorre o sistema

1. O inicializador local pede privilégios de administrador e abre `blazesbot.web_app` no ambiente virtual selecionado. A janela usa o WebView2 instalado no Windows e carrega `dist/v3.html`.
2. A `Api` expõe à interface as operações administrativas e de leitura. O backend valida/atualiza a configuração, coordena contas e devolve dados serializáveis.
3. A configuração de contas e opções fica em `data/config.json`. O modelo `Account` guarda o modo e parâmetros de cada conta; a configuração é JSON, não um banco relacional.
4. O supervisor (`AccountSupervisor`) administra o ciclo de cada conta, inclusive início, parada, login e escolha da rotina. As contas podem operar simultaneamente; janelas, PIDs, threads e estado de cada conta precisam continuar isolados.
5. Para interagir com o cliente, os serviços compartilhados usam `BotContext` e capacidades de `core/` e `bot/`. Cada ecossistema fornece sua rotina própria; `bc/` não importa `app/`, e vice-versa.
6. Enquanto uma rotina roda, o watchdog monitora a saúde do processo/janela e sinais de desconexão. Quando detecta queda conforme o contrato compartilhado, o fluxo fecha somente o cliente pertencente à conta, faz login novamente e devolve a conta ao modo em que estava. A queda também é registrada no histórico.
7. Logs operacionais e estatísticas deixam observável o que aconteceu. Eles são evidência importante para investigar sessões reais, mas não substituem observação no jogo.

## Camadas do código

- `blazesbot/core/`: capacidades de baixo nível e conceitos independentes dos modos do bot, como leitura de memória, visão/templates, coordenadas, inputs, segredo local e utilitários. O core não depende de `bot/`.
- `blazesbot/bot/`: sistema compartilhado entre modos: supervisor, login/relogin, contexto, watchdog, combate/navegação, coordenação de time, inventário, venda e outros serviços comuns.
- `blazesbot/bot/bc/`: lógica da Bewitcher Cave (BC), o modo de boss-rush.
- `blazesbot/bot/hh/`: rotina e serviços próprios de HH.
- `blazesbot/bot/pcp/`: rotina PCP, entrada, sincronização de equipe, loot, fada e correio.
- `blazesbot/bot/app/`: automação APP orientada a macros de teclado e funções específicas desse ecossistema.
- `blazesbot/web_app.py`: janela desktop e API local apresentada ao frontend.
- `web/src-v3/`: páginas, componentes, composables e estilo da interface.

Os nomes BC, HH, PCP e APP representam fluxos distintos, não módulos que devem ser fundidos. Serviços compartilhados pertencem à camada comum apropriada; módulos de um ecossistema não devem importar o outro.

## Modos de automação

### Bewitcher Cave (BC)

É uma rotina de boss-rush da Bewitcher Cave. O código organiza a entrada e preparação, montagem/posicionamento da equipe, fases de limpeza e bosses, combate, loot e saída, repetindo ciclos conforme a configuração. A automação depende do estado real do jogo e de sinais observáveis; o conjunto de fases e coordenadas possui invariantes e medições próprias em `docs/INVARIANTES.md`, `docs/REGRAS.md` e `docs/decisoes/`.

### HH

O ecossistema HH tem sua própria rotina, mapa e serviços de suporte, mantendo os serviços comuns de conta e contexto. O código inclui fases de navegação/combate, venda e manutenção; os detalhes de rota, alvos, tempos e decisões experimentais estão nas regras e decisões de HH, não devem ser inferidos ou alterados a partir deste resumo.

### PCP

PCP tem uma rotina própria, com etapas de preparação, entrada, sincronização de equipe, fases/bosses, loot e saída. Há também serviços de fada, estatísticas e correio. A opção de PCP está atualmente sujeita a controle de visibilidade (`MOSTRAR_FUNCAO_PCP`); a presença da implementação não significa que esteja liberada na lista de contas ou pronta para validação ao vivo.

### APP

APP executa macros configuradas de teclado, com ações e temporizações por conta. A repetição de teclas pode fazer parte intencional da macro. Tem serviços específicos próprios e compartilha login, supervisão e capacidades de sistema com os demais modos.

## Contas, credenciais e isolamento

Cada conta tem configuração e estado próprios, embora use a mesma aplicação e componentes comuns. A ordem/grupo das contas e o modo selecionado pertencem ao modelo de configuração. A operação multi-conta torna PID, HWND, foco, threads e estado por conta aspectos críticos: um comando destinado a uma janela nunca deve ser enviado a outra.

Senhas são protegidas por DPAPI do Windows em `blazesbot/core/secrets.py`. A proteção é vinculada ao perfil/máquina Windows; mover `data/config.json` para outro perfil pode impedir a descriptografia. Ainda existe compatibilidade de leitura de configurações legadas em texto claro, portanto configurações antigas precisam ser tratadas como sensíveis. `data/` está fora do Git.

## Como o bot observa e controla o jogo

- O sistema usa integrações locais do Windows para encontrar e acompanhar processos e janelas do cliente; módulos de memória, visão e automação fornecem sinais para as rotinas.
- A diretriz arquitetural é preferir leituras confiáveis da memória quando já medidas; imagem/template é reserva nos casos em que a leitura visual ainda é necessária. Não se deve presumir que toda ação possa ser verificada apenas por memória.
- Coordenadas de interface do jogo usam a base medida e conversão centralizada; a UI do jogo não é tratada como escalável livremente.
- Antes de enviar input, a janela precisa continuar válida e associada ao mesmo PID do cliente `client.exe` que originou o input. O Windows pode reciclar handles; por isso HWND sozinho não identifica a janela com segurança.
- O bot não deve mover o cursor físico. Inputs são direcionados à janela conforme os mecanismos protegidos do projeto.
- O modo de recuperação monitora desconexão e falha da sessão e compartilha o contrato de login/relogin entre os ecossistemas.

Essas regras são contratos de segurança e estabilidade; consulte `docs/INVARIANTES.md` e as decisões relacionadas antes de alterar inputs, leitura de memória, janelas ou relogin.

## Persistência e observabilidade

Não foi identificado banco relacional nem ORM de produto. Configurações são JSON, com escrita sincronizada/atômica na implementação existente. Logs do bot ficam sob `logs/`; gráficos, caches, builds e dados locais de conta são artefatos e não fazem parte da fonte versionada. A base interna `ruvector.db`, quando presente, pertence às ferramentas de IA e não ao armazenamento do bot.

Para depurar comportamento real, consulte primeiro os logs de desenvolvimento (`logs/dev/blazes-dev.jsonl`) e correlacione-os com o estado da conta, processo e janela. Não conclua que uma ação aconteceu no jogo apenas porque a interface aceitou a configuração ou um método foi chamado.

## O que os testes podem e não podem provar

Os testes automatizados protegem contratos determinísticos: fronteiras entre ecossistemas, configurações, serialização, coordenadas, segurança de inputs, build e integração local que possa ser testada sem o cliente. Testes de interação simulada verificam somente a lógica coberta pelo cenário simulado.

Um pytest aprovado não demonstra que uma rota, clique, combate, convite, loot, venda ou relogin funcionou no Talisman Online. Para comprovar isso é necessária observação real, com logs e sessão controlada. Esta missão não iniciou o jogo nem contas reais.

## Limites operacionais

- Windows é requisito para as integrações com processos, janelas, DPAPI e WebView2.
- O app depende do runtime WebView2 e do cliente de jogo local; pytest em ambiente sem jogo não cobre o comportamento ao vivo.
- Alterações em `web/` precisam de `npm run build`, porque a aplicação abre `dist/` e o inicializador não compila a interface.
- `dist/` é gerado por Vite, ignorado pelo Git e não deve ser editado manualmente.
- Habilitar função, mexer em contas reais, mudar combate/rota, alterar credenciais ou modificar estados do jogo exige atenção às autorizações e invariantes específicas.

## Documentos para continuar o trabalho

- Instruções gerais: [`AGENTS.md`](../AGENTS.md) e [`CLAUDE.md`](../CLAUDE.md).
- Arquitetura e ponte da interface: [`ARCHITECTURE.md`](ARCHITECTURE.md) e [`API.md`](API.md).
- Persistência: [`DATABASE.md`](DATABASE.md).
- Testes e limites: [`TESTING.md`](TESTING.md).
- Regras que não podem ser violadas: [`INVARIANTES.md`](INVARIANTES.md), [`REGRAS.md`](REGRAS.md) e [`REGRAS-DO-JOGO.md`](REGRAS-DO-JOGO.md).
- Decisões medidas por área: [`decisoes/README.md`](decisoes/README.md).
- Auditoria e resultados desta missão: [`AI_STABILITY_AND_MODERNIZATION_REPORT.md`](AI_STABILITY_AND_MODERNIZATION_REPORT.md).
