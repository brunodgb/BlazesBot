# 60 fps no cliente — decisões

Código: `blazesbot/core/fps_do_cliente.py`. Opção global `BotConfig.fps_60`, caixa
"Rodar o jogo a 60 fps" na aba **Cliente e diagnóstico**.

## De onde veio (14/10/2026)

Pedido do usuário: trazer do RaaskiBot o "Enable 60fps on Login" com o mesmo
funcionamento, adaptado ao sistema em Python (não é cópia do binário: é a mesma
receita, reescrita com `ctypes`, reaproveitando as peças Win32 do pet bug).
Engenharia reversa e revisão adversarial, fora do repositório:
`D:\Versoes do Bot\RaaskiBot\Descobertas\RaaskiBot_60fps.md` e
`...\porte_blazesbot\MAPA_DE_INTEGRACAO.md`.

## O mecanismo

Um objeto do laço de quadro guarda em `+0x3C` o intervalo entre quadros em ms.
O construtor grava 30 (33 fps). O patch grava `1000 // 60 = 16` (~62,5 fps,
igual ao Raaski) nos objetos VIVOS (achados no heap pelo ponteiro da vtable,
com `+0x3C` em 1..1000 e `+0x15C != 0`) e, por último, no imm32 do construtor.
Ordem e filtros do Raaski mantidos (MEM_COMMIT + MEM_PRIVATE, gravável, sem
PAGE_GUARD, blocos de 16 MB, passo de 4 bytes, bloco lido pela metade pulado).

Medido no `client.exe` desta máquina (ver.6402, só leitura): assinatura A em rva
`0x728160`, B em `0x71DE98` (imm32 = 30), slot da vtable em `0xB24990`, vtable
em `0xB24974`. Os RVAs são olhados primeiro; a busca na imagem (exigindo
ocorrência única) é a reserva, igual ao pet bug.

## Decisões

- **Quando:** ao SALVAR com a caixa ligada (todos os `client.exe` abertos, numa
  thread) e em cada sessão, junto do pet bug, com o personagem confirmado no
  mundo. O Raaski também aplica só depois do login concluído.
- **Sem botão "aplicar agora":** salvar ligado já aplica em todos, e reaplicar
  é inofensivo (imm32 já em 16 → "já estava", sem varrer).
- **Sem voltar a 30:** o Raaski também não volta. O patch vive no processo;
  desligar só impede os próximos. Para voltar, reabrir o cliente.
- **Nasce desligado:** todo `docs/TEMPOS.md` foi medido a ~33 fps.

## Falta medir ao vivo

- Se os quadros por segundo sobem de fato. O método do laço só lê `+0x3C`
  quando `+0x45 != 0`; senão usa 100 ms fixos (lido no assembly do cliente).
- Se os tempos do bot (cliques, telas, combate) continuam valendo a ~62 fps.
- O que conferir no log: `60 FPS: N objeto(s) de quadro vivo(s)...` ou o motivo
  da recusa (`padrão não encontrado`, `vtable não encontrada`,
  `nenhum objeto de quadro vivo encontrado`).

## Medido ao vivo e o segundo plano — 14/10/2026

Instrumento: o contador global de quadros do laço (`[0x12BFEA0]`, +1 por
quadro desenhado, lido no assembly de `0xB28160`), amostrado a cada segundo,
mais `GetProcessTimes` (CPU) e o contador `GPU Engine` do Windows. Cliente do
BlazesAPP1 farmando em modo APP, janela em segundo plano, 20 s por linha.

| ramo de segundo plano | FPS | CPU (1 núcleo) | GPU 3D da máquina | memória privada |
|---|---|---|---|---|
| `0x64` de fábrica | 10,0 (cravado) | 17 % | 16,9 % | 810 MB |
| `0x10` (`aplicar_fundo`) | ~50 (41-60) | 67 % | 19,8 % | 810 MB |
| os dois `je` anulados (fundo = frente) | ~52 | 69 % | 21,7 % | 810 MB |

- **Confirmado:** o 60 fps de `aplicar` só vale em primeiro plano; atrás, o
  jogo usa 100 ms gravados no código (`add edi, 0x64` em `0xB28226`), 10 fps.
- **Custo por cliente atrás:** ~4x CPU (+50 pontos de um núcleo, ~+1,8 % de
  um i7-14700KF de 28 lógicos) e ~+3 pontos de GPU (RTX 3060). Memória igual.
  Oito clientes atrás: ~+14 % de CPU da máquina e ~+20-25 pontos de GPU. A
  estimativa de "6x" feita antes da medição estava errada.
- **Não chega a 60 cravado atrás:** o quadro custa ~13 ms de CPU nessa janela.
  Anular os dois `je` (a variante "fundo igual à frente") deu os mesmos ~52 fps
  e mexe em dois bytes do código que a thread de quadro roda sem parar:
  reprovada. Ficou a troca de UM byte (o imm8).
- **Decisão do usuário:** caixa SEPARADA (`fps_60_fundo`), desligada por
  padrão. Mesmo ciclo do 60 fps: Salvar aplica nos abertos, o supervisor a
  cada login; não volta a 10 fps sem reabrir o cliente.

## O FPS que cai com o tempo de cliente aberto — vazamento de timers (30/10/2026)

**Sintoma (usuário):** a conta01 a 20-30 FPS, o resto a 50-60. Medido pelo
contador de quadros `[0x12BFEA0]` em todos os clientes: NÃO era só a conta01 —
todo cliente degrada com o tempo aberto (HH com 3 h: 62,6; Igni com 2 dias:
34-47; APP com 3,5 dias: 29-31; conta01 com 2 dias: 22-28).

**Causa, medida no processo (só leitura):** a thread principal da conta01
passava ~68% do tempo em `client.exe+0x6807E0` (rva), um método que a cada
quadro percorre uma `std::list<SmartPtr<ev_base::EvProcess>>` (`this+4` =
sentinela, `this+8` = tamanho; nó: `+0` próximo, `+4` anterior, `+0xC` o
`__RefCounter`, cujo `+4` é a contagem e `+8` o processo). A lista tinha
**471 mil `EvProcessTimer`**, e 99,99% deles PARADOS:

| campo do `EvProcessTimer` (vtable rva `0xB172D4`) | valor nos parados |
|---|---|
| `+0x20` terminou / `+0x21` ativo / `+0x22` pausado | 0 / 1 / 0 |
| `+0x3C` duração | `0xFFFFFFFF` (infinito) |
| `+0x44` callback (zerado pelo "stop", `vfunc[2]` = `0x67F310`) | 0 |
| `+0x28` sucessor | 0 |
| contagem do `__RefCounter` | 1 (só a lista o segura) |

O jogo "para" o timer zerando o callback, mas não o termina: ele fica na lista
para sempre e paga `update` em todo quadro. Crescimento medido: ~1,1/s nas
contas APP (a cadência do macro), 0,3/s nas paradas, 1,85/s na conta01 (BC),
2,4/s na HH.

**Por que não marcar `+0x20 = 1`:** o jogo removeria sozinho, mas a remoção
(`0x67FFB0`) é `std::list::remove` — varre a lista INTEIRA por remoção; 471 mil
de uma vez são ~10¹¹ operações (cliente congelado, queda). Reprovado.

**O que funcionou (30/10/2026 23:45, conta01, sem fechar o cliente):** religar
só os vivos. Com TODAS as threads do processo suspensas (68 ms), a corrente
vira `sentinela -> vivos (+ os 500 mais novos, por folga) -> sentinela`
(`next`/`prev` reescritos só nesses ~500 nós) e `this+8` recebe o novo
tamanho. Os mortos NÃO são liberados: ficam órfãos e válidos (~50 MB), para um
iterador em andamento continuar andando em memória boa. Revalidação com o jogo
pausado antes de gravar (layout do nó, vivos ainda ligados, amostra de mortos
ainda mortos, nós novos no fim); qualquer divergência aborta sem gravar.
Resultado: **22,4 -> 61,0 FPS**, lista 471.505 -> 508, cliente respondendo, o
bot seguiu a rota da cave normalmente.

**Para a implementação no BlazesBot (a decidir com o usuário):** o `this` da
lista foi achado amostrando a pilha (`[esp+0x14]`) com a thread no laço
`0x680830-0x680A30`; uma implementação de produção precisa de um caminho
estável até ele (ponteiro estático), e da mesma revalidação.

### Implementado: `core/limpeza_de_timers.py` (31/10/2026)

- **Ponteiro fixo:** `[0x117B2D8]` = dono da lista em TODOS os 10 clientes
  abertos (e `[0x117B2DC]` repete o valor — usado como coerência); a lista fica
  em `dono + 0xC8` (confirmado no código: `lea ecx, [esi+0xC8]; call 0xA807E0`
  em rva `0x5F2B66`). Antes de qualquer coisa, os bytes do método e da chamada
  são conferidos: versão diferente do cliente = recusa, nada gravado.
- **Gatilho por TAMANHO, não por horas:** a taxa varia 8x entre contas (0,3/s
  parada a 2,4/s em combate), então horas fixas limpariam cedo numa e tarde
  noutra. `ITENS_PARA_LIMPAR = 10 000` (~0,6 ms por quadro pelo custo medido de
  ~62 ns/item; a HH com ~11 mil rodava a 62 fps), conferido a cada
  `INTERVALO_DA_CONFERENCIA = 300 s` (uma leitura). Interruptor
  `LIMPEZA_ATIVADA`.
- **Quem chama:** um `Zelador` (thread daemon) por sessão, criado no
  `AccountSupervisor._run_session` dentro do `try` que roda `_operate` e parado
  no `finally` — vale para todo ecossistema (BC, HH, PCP, APP). Nasce mesmo se a
  leitura da memória demorar mais de 30 s no login.
- **Proteções:** foto com o jogo rodando; pausa de todas as threads; com o jogo
  pausado, confere a cabeça da lista, que cada vivo tem OS MESMOS vizinhos da
  foto (pega inserção no meio), que 2000 parados continuam parados e os nós
  novos no fim; qualquer divergência aborta sem gravar e tenta 5 min depois.
  Exceção ao suspender retoma as threads já suspensas. Escrita do tamanho
  conferida.
- **Aborto falso achado no teste (e corrigido):** o laço do jogo faz AddRef no
  item que processa; a pausa pegava um timer morto com contagem 2. Com o jogo
  pausado, contagem 2 é aceita (na foto continua exigindo 1 — ninguém de fora
  segura esses timers, então 2 só pode ser o iterador).
- **Validação ao vivo (31/10/2026):** 4 rodadas de simulação nos 10 clientes —
  40/40 sem aborto depois da correção acima, pausas de 7 a 88 ms; 6 gravações
  reais na conta01 (a primeira 471 505 -> 508, 22,4 -> 61,0 fps); o `Zelador`
  testado com intervalo de 5 s limpou, conferiu e parou limpo. O bot da conta01
  seguiu a cave normalmente em todas.

## Horário de 30 FPS (15/11/2026)

Pedido do usuário: cadastrar hora de início e de fim na aba "Cliente e
diagnóstico" (padrão 22:00 às 08:00, editável); dentro da faixa todas as
janelas a 30 FPS, fora dela o de sempre.

- **O patch virou reversível.** `aplicar`/`aplicar_fundo` recebem `ms`; o "já
  estava" (o imm32 do construtor, o imm8 do segundo plano) e a varredura dos
  objetos vivos comparam com o alvo da vez. `ms=None` é `MS_POR_QUADRO` lido
  na chamada, porque a sonda `entrar --fps-ms` troca o do módulo.
- **O alvo é uma função pura**, `alvos(...)`: na faixa, 33 ms em primeiro
  plano e, só com o "60 FPS em segundo plano" ligado, 33 ms atrás (de fábrica o
  segundo plano já é 10 fps). Fora: 16 ms com o "60 FPS", senão o de fábrica
  (30 ms), o que desfaz a noite mesmo com o horário desligado dentro da faixa
  (revisão). Cliente já no de fábrica sai em "já estava", sem escrever.
  `aplicar_fundo` passou a usar a mesma trava de `aplicar` (revisão: vigia,
  Salvar e supervisor trocavam a proteção da mesma página ao mesmo tempo).
- **Quem aplica:** o supervisor a cada login (um relogin às 23:00 nasce a 30) e
  o vigia (`iniciar_vigia`, ligado no `BotManager.start`, um por processo),
  que confere de minuto em minuto e reaplica só nos clientes cujo alvo mudou.
  Uma tentativa por cliente e por alvo: o que ainda está no login recebe o
  alvo do supervisor ao entrar. Uma linha de log por troca de faixa ("Horário
  de 30 FPS: entrou/saiu") e uma por cliente.
- **Limite conhecido:** PID reciclado entre duas voltas do vigia, com o mesmo
  alvo, não recebe o alvo pelo vigia (as contas do bot recebem no login).
- **Falta medir ao vivo:** faixa começando em 2 min, `quadros_por_s` da sonda
  `gate` (~30 dentro, ~62 fora), e a volta na saída da faixa.

## 60 FPS na fila da porta: reprovado na BC (11/12/2026, conta01)

Pedido do usuário: 50-60 tentativas de entrada por segundo. A disputa faz um
pedido por quadro do cliente (`pedido_de_entrada`, passo 0,001 s), então a
cadência é o FPS do cliente na porta. Medido com a sonda `fps` + `saude`, a
conta01 disputando a BC (Ghost Din Woods), log `entrada/MEDIÇÃO`:

    33 ms (horário de 30 FPS) ........ 30,5 FPS | 30,0 pedidos/s, pedido 32,5 ms
    fundo 16 ms ...................... 34,5 FPS | 31,6 pedidos/s
    fundo 16 + quadro 16 ms .......... 34,5 FPS | 34,4 pedidos/s, pedido 28,4 ms

Sem o limite, o quadro em si custa ~29 ms na porta da BC (a porta é cheia de
personagens); a varredura de `aplicar` levou 1,16 s. Subir o FPS só na fila
daria +15% na BC, longe de 50-60. Não foi implementado. Na HH, em 13/11/2026,
o mesmo laço sem intervalo deu 60,5/s a ~62 FPS (`pedido_de_entrada`), então
lá o FPS ainda pode ser a alavanca; falta medir a porta da HH hoje.

## Porta da BC: o que limita o quadro (15/12/2026, conta01, 12 clientes)

Teto em 16 ms durante a disputa. FPS pelo contador de quadros, CPU em % de um
núcleo.

    pedindo, janela normal ........... 33-35 FPS | CPU ~71%
    janela minimizada ................ 32 FPS    | CPU 78%
    pausada, nenhum pedido ........... 35 FPS    | CPU 61%

Mais de 30 s sem pedidos coincidiram com o teste da janela minimizada (causa
não confirmada): não serve de alavanca. Quadros/s no log, teto em 16 ms:
N=1 33,6 (97 janelas), N=8 31,4 (43 janelas). O pedido custa pouco; o que
segura o quadro é o trabalho do próprio cliente na cena da porta (a varredura
acha 52 entidades, com o F12 já preso) mais um `Sleep` (abaixo).
A placa (RTX 3060) estava em 42% no total e cada cliente em 2-4%.

### O `Sleep(1)` depois de cada quadro, e o teste das entidades

Perfil da thread principal (amostra do EIP): 26-34% do tempo na porta em
`ZwDelayExecution`. O laço de quadro, depois de desenhar, chama `Sleep(1)` em 7
de cada 8 voltas (`0xB2822F`-`0xB2825D`), mesmo com o quadro atrasado. O
`client.exe` não importa `timeBeginPeriod`; a explicação provável (deduzida, não
medida) é o relógio grosso do Windows fazer esse 1 ms durar vários.

Teto 16 ms, um fator por vez, cada fase de 8 s:

    como está ......................... 32,6 / 33,7 / 34,9 FPS (sono ~26%)
    Sleep(0) (byte 0xB2824B = 0) ...... 40,6 / 38,1 / 40,1 FPS (sono 0, CPU ~98%)
    sem desenhar entidade ............. 35,1 FPS
    Sleep(0) sem desenhar ............. 42,8 FPS
    Sleep(0) sem as 97 outras na lista  48,2 FPS (uma amostra só)

`ScreenUserCount` não serve: em memória o limite é 60 (o máximo) e, com o F12
preso, o laço pula os outros jogadores antes de olhar o limite.

**Tirar as entidades da lista derruba o cliente.** A lista do gerenciador
(`[0x400000+0xD44BEC]+0x160`) ficou só com o próprio nó; numa rodada as 98
voltaram sem problema. Na segunda, a entrada na cave aconteceu com a lista
cortada, a devolução foi pulada e o cliente caiu (`0xc000000d` em
`client.exe+0x6D9D92`, 02:25:00). O bot relogou sozinho. Não usar no bot: a hora
da entrada quem decide é o servidor.

**Tirar só os outros jogadores e os pets deles também derruba** (02:30:26, mesmo
endereço), com a conta pausada e sem troca de cenário: o cliente guarda
referência para os nós, e um jogador que sai do alcance basta. O caminho seria
a rotina de remoção do próprio cliente, ou barrar o surgimento de jogador;
nenhuma das duas foi localizada. O ganho de FPS só de tirar jogadores não foi
medido. Na mesma rodada o cliente recém-aberto (821 MB) marcou 59 FPS na porta
contra ~34 do cliente velho (1,7 GB): uma amostra, não comparável.

Nada disso está ligado no bot. O `Sleep(0)` é candidato, com o preço de um
núcleo cheio enquanto vale.

Consequência para o teste 30 x 60 FPS: na BC ele compara ~30 com ~35 FPS reais.
A comparação de verdade está na HH.

## 15/12/2026 -- 60 FPS temporário durante as tentativas de entrada

Depois do A/B sem ganho medido de entradas por hora, o usuário escolheu manter
um ajuste temporário: durante tentativas repetidas de entrada, o quadro em
primeiro plano vai a 16 ms (alvo de 60 FPS) somente quando `fps_60` está ligado
e `alvos_da_config` indica que o horário atual está limitando o quadro a
`MS_DO_HORARIO` (30 FPS). Após 1 s sem pedidos, volta ao alvo calculado pela
configuração. Fora dessas condições, não altera o FPS.

O ajuste roda em segundo plano para não segurar os pedidos. Vale para as
tentativas do bot e para a ferramenta “Entrar em cave”, usando a mesma `Rajada`;
a configuração separada de FPS em segundo plano permanece sob controle próprio.
Esta escolha operacional não altera o resultado do A/B: não há prova de que
60 FPS aumente entradas. A validação ao vivo deste caminho continua pendente.

## 16/12/2026 -- ajuste temporário também no segundo plano

A pedido do usuário, durante a mesma janela de tentativas o alvo de 60 FPS
(16 ms) passa a ser aplicado tanto em primeiro plano quanto em segundo plano,
mantendo as condições `fps_60` ligado e horário de 30 FPS ativo. Depois de 1 s
sem pedidos, primeiro plano e segundo plano voltam aos alvos atuais da
configuração; se a configuração não definir um alvo de segundo plano, volta ao
padrão de fábrica (100 ms). Isso suspende temporariamente a opção separada de
segundo plano, apenas enquanto as tentativas estão ocorrendo. O ajuste foi confirmado ao vivo nos dois planos em 16/12/2026.

## Porta da BC: primeiro plano x segundo plano (16/12/2026, conta01)

O objetivo foi conferir, na porta da Bewitcher Cave e com a cena carregada de
entidades, se a diferença percebida entre o jogo em primeiro e segundo plano
aparecia também quando o limite temporário de 60 FPS estava ativo. A conta
conta01 seguiu a rotina normal do bot. Não houve alteração de código ou de
configuração.

### Processo executado

1. **Conferência da conta e do local.** Usei a leitura de estado para confirmar
   a conta01 na porta, fora da cave, na posição (1395, -635), em Ghost Din Woods.
   O bot continuou rodando e a conta não foi pausada para a coleta.
2. **Medição.** Rodei a sonda de leitura saude para conta01 em blocos. Ela
   registrou uma amostra por segundo; o FPS foi calculado pela diferença do
   contador de quadros do cliente. Cada linha também guardou timers, memória,
   CPU, handles e combate. A sonda não enviou teclas nem cliques.
3. **Troca de foco.** Primeiro medi com o jogo em primeiro plano. Depois passei
   o foco para o IDE para medir em segundo plano, usando chamadas Win32 após
   conferir o PID dono da janela. O foco do jogo foi confirmado no PID 32124 às
   00:54:23 e 00:55:36; o IDE, PID 29960, às 01:09:33. O foco não foi
   registrado a cada amostra, então ele foi atribuído ao bloco de coleta.
4. **Limite de FPS.** O fps_60 estava habilitado e o horário normal era de
   30 FPS. Não apliquei manualmente um patch de FPS durante a comparação: o
   próprio comportamento existente do bot mudou quadro e segundo plano para
   16 ms durante as tentativas e restaurou 33 ms quando elas pararam. O log
   confirma, por exemplo, aplicação às 00:51:27 e restauração às 00:55:35,
   aplicação às 01:08:03 e restauração às 01:09:47, e nova aplicação às
   01:13:33 com restauração às 01:19:03.
5. **Recorte da porta.** Depois da coleta, cruzei os segundos da sonda com
   logs/dev/blazes-dev.jsonl e mantive só os intervalos em que a conta estava
   do lado de fora, na porta. As janelas mantidas foram:
   - Primeiro plano: 00:50:53–00:55:41 (289 amostras).
   - Segundo plano: 01:09:19–01:09:57 (39), 01:15:01–01:16:18 (78),
     01:17:27–01:19:00 (94) e 01:32:07–01:33:36 (90).

   A rotina do bot às vezes entra na cave durante a coleta. Por isso, descartei
   as leituras internas e os segundos de troca de limite. A checagem detalhada
   encontrou uma correção importante: o log diz “Já estou dentro da cave” às
   01:19:01.918. Assim, as 23 leituras de 01:19:01 a 01:19:23, antes incluídas
   por engano como porta, foram retiradas do CSV e das estatísticas. O trecho
   termina em 01:19:00.
6. **Tentativas descartadas.** A coleta chamada porta-fundo-7min só pegou a
   conta já dentro da cave, entre 01:05:26 e 01:05:53. Outra, porta-fundo-60s,
   começou quando ela já estava no boss, por volta de 01:41, e foi interrompida.
   Nenhuma dessas amostras entrou na comparação.
7. **Encerramento.** Depois da última janela válida, a leitura de estado às
   01:33:59 mostrou a conta01 fora da cave; o bot estava rodando (status
   pausa-ok) e a pausa de teste estava desativada. Os arquivos temporários
   das sondas foram apagados depois de preservar o CSV das amostras válidas.

Todos os horários são locais (America/Sao_Paulo). Depois da correção do trecho
interno, a duração válida na porta é **9 min 50 s**, não 10 min 13 s como
constava na primeira versão deste registro: 4 min 49 s em primeiro plano e
5 min 01 s em segundo. Portanto, a coleta final ficou 10 segundos abaixo da
meta de 10 minutos no total.

Para comparar o mesmo limite, usei os 549 segundos estáveis a 16 ms (261 em
primeiro plano e 288 em segundo), 32 segundos estáveis a 33 ms e 9 segundos
de transição. As transições continuam no CSV, mas ficam fora das médias.

### Resultado

| Medida, alvo estável de 16 ms | Primeiro plano | Segundo plano |
|---|---:|---:|
| Leituras | 261 | 288 |
| FPS mediano | 38,9 | 32,9 |
| FPS médio | 39,78 | 33,4 |
| Faixa entre p10 e p90 | 35,9–43,9 | 30,9–35,9 |
| Menor–maior leitura | 21,0–50,9 | 28,9–39,9 |

A diferença mediana foi de 6 FPS a favor do primeiro plano. O jogo chegou a
50,9 em primeiro plano, mas sua mediana ficou em 38,9; portanto, 44–50 FPS
apareceram como leituras altas, não como o ritmo constante. Em segundo plano,
nenhuma leitura estável a 16 ms chegou a 40 FPS. No primeiro plano houve uma
leitura abaixo de 25 FPS; no segundo não houve nenhuma. Nos breves períodos
estáveis a 33 ms, a mediana foi 29,9 FPS nos dois planos (21 leituras em
primeiro plano e 11 em segundo), coerente com o limite de 30 FPS.

### O que os dados permitem concluir

A diferença entre primeiro e segundo plano se repetiu na porta mesmo com o
alvo de 16 ms aplicado aos dois. Isso indica que aumentar o teto configurado
para 60 FPS não basta para igualar o segundo plano ao primeiro. A medição não
separa o efeito do foco do Windows do trabalho variável de renderizar a cena,
da carga do cliente ou do servidor: os períodos não foram simultâneos nem
alternados em pares, e o foco foi conferido só em alguns instantes.

Não foi testada mudança de prioridade do processo, do driver ou de opção do
Windows; não há base nesta coleta para recomendar uma delas. Uma próxima
investigação teria de variar uma configuração por vez e repetir a comparação na
mesma porta. Esta medição também não conta runs nem mede entradas por hora.

A coleta bruta selecionada para reprodução está em
[dados/fps-porta-conta01-20261216.csv](dados/fps-porta-conta01-20261216.csv).

## Lag fora da cave na conta01: a corrente de timers por id (20/12/2026)

**Sintoma (usuário, 22:30-23:00):** a conta01 "hora roda bem, hora dá rollback,
trava, teleporta", visível no vídeo, desde que passou da BC para o Hollow
(BC desligada 22:30:47, Hollow ligado 22:36:36).

**O que foi descartado, com medição:**

- Rede: cabo, RTT TCP 138 ms nos dois servidores (54.81.39.110 e
  54.236.28.31, porta 9099), desvio 6-7 ms, 0 falha em 60 conexões.
- Rajada da porta: durante ela o FPS fica em 50 (patch de 16 ms); o zero que
  vem depois é a carga do mapa.
- Plano de energia ("Eco 3.2GHz", P até 4,0 GHz e E até 3,6 GHz): é o mesmo de
  sempre e a conta02, no mesmo minuto, ficou em 30 FPS com zero amostra
  abaixo de 20.
- Ação dupla do bot: os "não moveu o personagem" do Hollow são a janela de
  2,0 s do comando vencendo durante a carga do mapa; o comando chegou depois e
  nenhuma segunda viagem saiu.
- Captura pelo jogo: só roda com a tela apagada, e a tela acendeu às ~22:29.
- WmiPrvSE.exe a ~90% de um núcleo: é crônico (média de 74% em 4 dias), não
  começou agora. Fica como pendência à parte.
- Timers da lista do quadro: 566 -> 6.881 no período, ~0,4 ms por quadro.

**O que é:** FPS por fase (`saude`, 1 s, 13 min): dentro do SSC 30 (3 de 238
amostras abaixo de 20); fora (Stone City, MDV, Clear Water Dam, Laurel) p10 de
0-14 e CPU de 45-98% de um núcleo, ~100 ms de CPU por quadro. Amostra do EIP da
thread principal (50/s, 6 min): nos segundos lentos, **66,5% no laço
`0x00A7FCD0-0x00A7FCE6`** (2,9% nos normais; a placa de vídeo, 1,8%). Esse laço
é `0x00A7FCB0`, "parar timer por id": percorre, do primeiro timer criado ao
último, a corrente global `0x011BF5EC` até achar o id. A corrente guarda todo
timer que o cliente já criou e não encolhe; o Zelador limpa outra lista (a do
quadro) e deixa os mortos aqui. Tamanho medido: conta01 (cliente aberto há 67 h)
**681.667**; conta02 (25 h) 98.449; APP (25 h) 25.534; conta parada (44 h)
8.407. Os quatro chamadores amostrados seguem o padrão "o objeto guarda o id de
um timer, para o timer e zera o campo". **Hipótese, não medida:** são objetos
sendo desfeitos em mapa cheio, com gente entrando e saindo da vista, o que
quase não acontece na cave; e a mesma busca alonga o congelamento da troca de
mapa (4-5 s), que em 29/11 foi tratado como carga normal. Cada chamada custa
~700 mil saltos de ponteiro na conta01. Ponteiros: `docs/PONTEIROS.md`, tmr-22.

**O que o vídeo mostrou (`observar`, 10 Hz, 7 min, 22:54-23:01):** nenhum
recuo de posição (2 inversões de 3 u, com FPS normal, ajustando perto de NPC).
O "teleporte" visto foi o cliente parado e a posição saltando de uma vez para
onde já estava, logo depois de FPS 0-1.

**Teste que decide, pendente:** reabrir o cliente da conta01 (só o usuário pode)
e repetir `saude` + a contagem da corrente num ciclo inteiro do Hollow. A
previsão é corrente pequena e p10 fora da cave em 25 ou mais; se o lag ficar,
esta não é a causa (ou não é a única).

**Por que a conta01 e por que agora:** é o cliente mais velho (aberto desde
18/12 03:19) e o que mais cria timers (~2,8/s em média; a conta parada,
~0,05/s). A BC passa quase todo o tempo dentro da cave e na porta da Ghost Din
Woods; o Hollow cruza Stone City, MDV e Clear Water Dam a cada ~6 min.

**Correção (decisão do usuário, opção b, 20/12/2026):** o Zelador passou a
limpar também esta corrente, em `core/corrente_de_timers.py`, chamado a cada
conferência (5 min) logo depois da limpeza da lista do quadro.

**A engenharia reversa que sustenta (21/12/2026, capstone sobre o
`client.exe` ver.6403):**
- O nó fica embutido no timer, em `+0x50`: `{dono, próximo, anterior, timer}`.
  A cabeça é `0x011BF5EC` (`[cabeça] == cabeça`). O construtor `0x00A80450`
  dá o id (`++[0x011BF510]`) e engata o nó no fim.
- O destrutor do timer (`0x00A80690`) chama `0x00A7F7B0`, que desliga o nó
  com os vizinhos que ele tem. Num nó com `[n] == n` (cabeça), ele solta todos
  os filhos, deixando cada um apontando para si.
- Só quatro lugares tocam a cabeça: o construtor, a busca `0x00A7FCB0`, o
  destrutor e o `atexit` (`0x00E83F80`).
- Só o construtor (`0x00A804B2`) e o stop (`0x00A7F310`) gravam o callback
  `+0x44`. O `0x00A7F2F0` também grava, mas nada no executável o referencia.
  Timer parado nunca volta a valer.
- Todo timer nasce pela fábrica `0x00A80A60`, que já o põe na lista do quadro.
  Então timer parado e fora dessa lista é órfão do Zelador, e órfão nunca é
  destruído: é por isso que os 681 mil ficavam aqui.

**Como limpa:** tira o timer parado que não está na lista do quadro. Os 500
mais novos da corrente ficam sempre. Com todas as threads suspensas, ele
religa só os que ficam. Dos que saem, só os de borda (vizinhos de um que fica)
recebem o estado "solto" do próprio jogo (`dono = próximo = anterior = o nó`).
Assim um destrutor futuro não escreve em ninguém vivo. Não grava se alguma
thread estiver parada dentro de código que anda na corrente
(`0x67FC60-0x67FCF0`, `0x67F7B0-0x67F800`, `0x680450-0x680506`). Nesse caso
solta o jogo e tenta de novo, até 5 vezes. Revalida os vizinhos de cada um que
fica e de cada borda. Limiar: mais de 10 mil para tirar (o mesmo do Zelador).

**Medido ao vivo (21/12/2026, Igni004, PID 2424, cliente de 45 h parado):**
- O Zelador levou a lista do quadro de 8.760 para 516.
- A corrente tirou os 8.244 órfãos, com o jogo pausado 13 ms (0,15 s no total).
- Nos 60 s seguintes, seis caminhadas completas acharam a corrente íntegra
  (dono, anterior e ponteiro de volta conferidos nó a nó), com 516 nós.
- O cliente seguiu respondendo.
- Falta medir o FPS fora da cave num cliente com corrente grande antes e
  depois. Os clientes da conta01 e da conta02 foram reabertos em 20/12 por
  volta das 23:20 e começaram do zero.

**Achado lateral (21/12/2026):** quatro `client.exe` antigos (PIDs 4520 e
49768, de 58 h; 33484 e 41128, de 2 h) não têm nenhuma thread. São processos
zumbis segurando ~1,1 GB cada. Alguém ainda mantém um handle aberto para eles.
