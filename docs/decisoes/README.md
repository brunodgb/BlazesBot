# Índice das decisões — onde mora o PORQUÊ

> **Saiu do `CLAUDE.md` em 27/08/2026** pela regra de governança. O conteúdo
> abaixo é verbatim.

Este arquivo guarda a **regra**; o **porquê medido** mora em `docs/decisoes/`.
Leia o arquivo da área ANTES de mexer nela — quase tudo ali já reprovou com
medição. Regra sem porquê apodrece; porquê aqui dentro faz o arquivo voltar a
117 KB.

| arquivo | assunto |
|---|---|
| `docs/decisoes/venda.md` | venda, vendedor, slot vazio, caixa "precious" |
| `docs/decisoes/combate.md` | alvo, TAB, guardas, boss, memória |
| `docs/decisoes/tab-unico-do-app.md` | a aquisição de alvo virou UMA função (`_adquirir_alvo`): fim do TAB duplo no time |
| `docs/decisoes/alvo-continuar-daqui.md` | HISTÓRICO (21/08, resolvido): tentativas reprovadas e armadilhas de método |
| `docs/decisoes/alvo-o-que-esta-medido.md` | MEDIDO / ABERTO / REFUTADO sobre o alvo |
| `docs/decisoes/navegacao.md` | rota, destravamento, altar, saída, tempos |
| **`docs/decisoes/janela-na-frente.md`** | **janela aberta engole o clique: guarda, painel, montaria** |
| `docs/decisoes/cliques-e-resolucao.md` | clique, entrada da cave, resolução |
| `docs/decisoes/interface.md` | a interface web, quedas, cronômetros, Tailwind, log, campos numéricos, ordem/uid/grupo das contas, ícone |
| `docs/decisoes/sistema.md` | pino de janela, log de dev, hotbar, testes, o laço comum das caves |
| `docs/decisoes/queda-ao-acordar-a-tela.md` | o jogo fechava quando o monitor acordava: um defeito da `d3d8.dll` e um do jogo, com os dois consertos e o teste real |
| `docs/decisoes/login-e-relogin.md` | queda, telas de login, matar janela, backoff, senha errada |
| **`docs/decisoes/reset-de-time.md`** | **conta de reset: lista fechada, batida, trava na porta** |
| **`docs/decisoes/comida-do-pet.md`** | **a grade da comida: por que o APP nunca alimentava e por que a bolsa do BC não baixava** |
| `docs/decisoes/deletador.md` | deletar itens no APP |
| **`docs/decisoes/bolsa-repetindo.md`** | **por que o inventário abre e fecha em rajada: a cadência presa no resto zero, e o log que a denuncia** |
| **`docs/decisoes/morte-no-app.md`** | **o ciclo da morte: reconhecer, esperar a Fada, reviver e voltar ao ponto** |
| **`docs/decisoes/coleira-do-ponto.md`** | **a coleira dos 12: mob longe do ponto não é alvo — e por que conferir no meio da macro travava o bot** |
| **`docs/decisoes/time-do-app.md`** | **time do APP: a mesma macro em ate 5 contas, largada junta, mesmo alvo** |
| **`docs/decisoes/fada.md`** | **a Fada: a conta que cura o time em vez de atacar** |
| **`docs/decisoes/fada-livre.md`** | **a Fada livre: a Fairy que cura e revive o painel do time inteiro, sem mural, sem ponto fixo; o que ainda não foi medido** |
| **`docs/decisoes/damage.md`** | **o Damage: quem bate no que está na mira, poção na luta, "reviver direto" e o Boss Aroma DR (a skill do chão medida como entidade)** |
| `docs/decisoes/ferramentas-temporarias.md` | Testar Venda, Amostrar Cliques, link |
| `docs/decisoes/fps-do-cliente.md` | 60 fps no cliente, vindo do RaaskiBot: o intervalo de quadro `+0x3C` de 30 para 16 ms, quando aplica, por que não tem botão nem volta a 30; o segundo plano (10 → ~50 fps) e o custo medido |
| `docs/decisoes/dados/fps-porta-conta01-20261216.csv` | leituras brutas da conta01 na porta, primeiro e segundo plano, 16/12/2026 |
| **`docs/decisoes/pet-bug-engenharia-reversa.md`** | **o que o `BlazesBot - PetBug.exe` faz por dentro: os dois `mov` NOPados no client.exe, o F12 sem KEYUP, e o patch nativo; os 3 fixes do RaaskiBot testados ao vivo (Fix 3 desligado por padrão); a COLETA, que desvia o Fix 1 para uma tabela e acaba com o vazamento de pets órfãos (4800 entidades em Stone)** |
| **`docs/decisoes/madrugada-07-09-2026.md`** | **auditoria de 13 h de log: o teto que só aprendia com sucesso, a cura que a batalha bloqueava e as teclas que pararam de chegar** |
| **`docs/decisoes/memoria-primeiro.md`** | **o princípio: memória > imagem; o que ainda decide por imagem e como migrar** |
| **`docs/decisoes/hh.md`** | **ecossistema HH (Black Wind Camp Dungeon): a engenharia reversa do bot Lua, o que foi reprovado, a rota de chegada, o reset com Fada** |
| **`docs/decisoes/pcp.md`** | **ecossistema PCP (Purple Cloud Palace): as decisões do usuário de 15/10/2026 (irmão de BC/HH, time de 5, Fada separada, coleira própria raio 4, tudo na 1ª entrega), os números iniciais do Raaski "a medir", o que não foi portado** |
| `docs/decisoes/pcp-raaskibot-reverso.md` | PCP: a engenharia reversa do `RaaskiBot.exe` de 07/10/2026 (coleira de raio 5 e fase 2 de 50 s estão superadas por `pcp.md`) |
| `docs/decisoes/hollow-raaskibot-reverso.md` | Hollow: mapa entre as funções do `RaaskiBot.exe`, as etapas e as chaves do script e a rotina do FaustoBot (fonte: `FaustoBot/docs/hollow-lw.md`) |
| `docs/decisoes/hollow.md` | Hollow, LW e Super Skill: porte do `HollowBot` do FaustoBot, código testado no jogo; a rotina etapa a etapa, as decisões do porte e o estado dele |
| `docs/decisoes/cwc.md` | CWC (Chill Wind Cave): desenho da função pedido pelo usuário (4 chefes, dano e cura, kite, os 5 NPCs do último chefe), o que foi implementado, ainda sem prova ao vivo, e o que medir |
| `docs/decisoes/transplante-ghostbot.md` | o que veio do GhostBot, rebase +0x60 |
| `docs/decisoes/visao-raaskibot.md` | casador por tolerância do RaaskiBot medido contra o `find_template`: separa pior em 20 de 22 modelos e é 2–2100× mais lento; fica só como instrumento |
| `docs/decisoes/stuttering-mouse.md` | corrida do mouse shield / stuttering |
| `docs/decisoes/auto-consciencia.md` | diagnóstico para IA (eventos classificados, anti-flood, laço improdutivo), relatório ranqueado e estratégias por conta: o desenho de ponta a ponta, o que entrou e o que não entrou |
| **`docs/TEMPOS.md`** *(gerado)* | **toda espera do bot: atual × original, natureza, arquivo, linha, função** |
| **`docs/PONTEIROS.md`** | **todo ponteiro e offset de memória: significado, uso e caminho (BlazesBot e FaustoBot)** |
| **`docs/decisoes/eslint-portado-para-python.md`** | **os três quality gates do toolkit ESLint, portados em Python: teto de 350 linhas, `print()` só em diagnóstico, fronteira de ecossistemas (esta última já em `test_ecossistemas.py`)** |
| `docs/decisoes/posicao-perfeita.md` | flag `app.posicao_perfeita` (líder): time na MESMA coordenada; clique do minimapa a 1 px/unidade, AutoWalk reprovado, medição ao vivo |
