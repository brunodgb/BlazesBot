# ClientGate e automação pelo jogo — continuar daqui (14/11/2026, noite)

Passagem de bastão da sessão de 13 e 14/11/2026. Lê-se sozinho: não depende da
conversa. O porquê medido de cada item está nos documentos citados.

## 1. O problema aberto mais importante: o jogo fecha sozinho

**Sintoma.** `client.exe` de contas de cave fecha sem aviso (Histórico de Quedas:
"janela do cliente desapareceu"). Em 14/11: conta02 02:58 e 09:39, conta01 12:46.

**Causa, medida.** O cliente vaza memória a cada pedido de entrada RECUSADO
(`RequestIntoEctype` com a instância cheia). É 32 bits e não é "large address
aware": acaba aos 2 GB de espaço virtual.

> **13/12/2026:** o cliente de hoje TEM a flag LAA (4 GB). E o que cresce por
> recusa, depois da reciclagem do chat, é a cópia órfã do texto: ver
> `docs/decisoes/hh.md`, seção de 13/12/2026 (causa achada e consertada).

Evidências, na ordem em que fecharam o diagnóstico:
- Registro do Windows (Application Error): só duas falhas do `client.exe` em 12
  dias, as duas em 14/11. Dumps em `%LOCALAPPDATA%\CrashDumps`
  (`client.exe.51536.dmp` = conta02 09:39, `client.exe.49116.dmp` = conta01 12:46).
- Contadores dos dumps: `PrivateUsage` 1.630 e 1.609 MB, `VirtualSize` 2.036 e
  2.022 MB. Falta de memória de verdade.
- Dump da conta02: falha de acesso em `client.exe+0x68A922`, rotina de
  alocação que recebeu nulo, chamada de dentro da máquina Lua do jogo. Dump da
  conta01: `bad_alloc` (exceção C++ 0xE06D7363) vindo do `operator new`.
- Teste controlado (sonda `vazamento`, conta02 na porta da HH, conta pausada):
  6.000 e depois 5.000 pedidos reais a 61/s. A memória privada sobe
  **0,6 a 1 KB por pedido** (+1,15, +1,21, +1,66, +2,68 MB por bloco de 2.000 a
  2.500). Pedido para cave inválida (`cave?id=999`) e comando qualquer
  (`Foo:bar`) NÃO vazam: o que vaza é o tratamento da RESPOSTA do servidor
  ("Scenario just reached maximum amount limit").
- A memória do Lua da interface NÃO cresce (`gcinfo()` 6.407 KB -> 6.396 KB
  depois de 2.500 pedidos e `collectgarbage()`). Os temporizadores também não
  (lista de `EvProcessTimer`: 4.370 antes e depois). O que guarda é código nativo.
- Conta: a 62 pedidos/s são ~130 MB por hora de disputa (os clientes foram de
  ~760 MB a 1,6 GB em 6 a 15 h); a 7,5/s são ~16 MB/h.

**O que está valendo (paliativo).** `bot/pedido_de_entrada.ENTRE_PEDIDOS = 0.12`
(~7,5 pedidos/s). A linha DEBUG `entrada/MEDIÇÃO` do log traz pedidos/s e a
memória do cliente em MB. Atenção: o comentário dessa constante ainda cita
"~1,5 KB por pedido / 325 MB por hora", da primeira estimativa; o número medido
com controle é 0,6 a 1 KB.

**A RÉGUA CERTA (15/11/2026).** A memória privada do processo NÃO volta mesmo
com o remédio certo: o heap do C guarda o bloco liberado para reusar, não o
devolve ao Windows (sonda `vazamento`: 2.000 pedidos, +4.272 cópias da
mensagem e 0,0 MB). Medir pela CONTAGEM de objetos: passo `["contar", TEXTO]`
da sonda `vazamento` (cópias da mensagem na memória privada) -- remédio certo
para de fazer a contagem crescer. A memória em MB só confirma numa rodada
longa: sob carga, tem de ficar parada.

**Onde mora (15/11/2026).** Cada pedido recusado deixa ~2 cópias novas da
mensagem "Scenario just reached maximum amount limit.  Please try later
again." (464.123 -> 466.339 -> 468.395 cópias a cada 1.000 pedidos; conta02
já tinha 464 mil). Cada cópia fica num bloco de alocador com cabeçalho de 8
bytes (`xx c4 xx 94 00 nn 00 88`) e é apontada por um objeto (ex.: em
0x377A3730) que parece uma linha de mensagem: um campo `0x00EB76B8`
(vtable?), um `std::string` com tamanho 0x44 (68 = o texto) e capacidade 0x4F,
e dois ponteiros iguais (lista?). Falta: o nome da classe (RTTI) e o dono.

**META (usuário, 15/11/2026): 20 pedidos/s sem o jogo fechar — prioridade
máxima.** A 20/s e 0,6-1 KB por pedido são 43-72 MB por hora de disputa; com
~850 MB de folga (760 MB -> 1,6 GB) o cliente cai em 12-20 h de disputa.
Ordem: (a) filtro nativo do canal 7 (`uiChatAddFilter(página, 7)`; as páginas
1-6 já filtram o 7, só a 7 "System" mostra); (b) o dono 0x0533FA50 pelo
comportamento (a lista que cresce ~2 nós por pedido); (c) reserva, se (a) e (b)
travarem: cadência pela memória do cliente (20/s abaixo de um limiar medido,
0,12 s acima) — mantém vivo, não corrige.

**O que falta: a correção definitiva.** Caminhos, do mais promissor ao menos:
1. Achar o componente nativo que guarda as linhas de mensagem do sistema e
   esvaziá-lo de tempos em tempos. Os scripts de chat do jogo usam
   `RemoveAllLines`, `RemoveLine`, `AppendHistory`, `LineFadeOutDelayTime` em
   componentes filhos de `layWorld.frmChatChannelMain` / `layWorld.frmChannel`
   (os quadros em si não têm o método: testado). Falta enumerar os filhos
   (`SAPI.GetChild(frame, nome)`, `GetSibling`) e testar com a sonda `vazamento`
   pela contagem (`contar`), não pelos MB.
0. (Antes de tudo, 15/11) Instrumentar os tratadores Lua de evento
   (`layWorld_*_OnEvent*`): se um deles recebe a mensagem 1-2x por pedido, um
   filtro em Lua que a descarta resolve sem tocar código nativo.
   FEITO em 15/11, madrugada, e o que se aprendeu:
   - 613 tratadores envolvidos; a mensagem chega a
     `TemplateChatChannelPage_OnEvent_ChatReceived` 6 vezes por pedido (uma por
     aba de chat), com argumentos `(aba, {7})` (7 = canal de sistema). O TEXTO
     NÃO PASSA PELO LUA: a linha é montada no código nativo.
   - Desligar os tratadores do chat NÃO para as cópias (+3 por pedido).
   - O objeto que segura a cópia antiga é `ui::EvUiRichText::SItem` (vtable
     `0x00EB76B8`): linha de um texto rico. Cada aba tem um `ebDisplay` (tipo
     7) com `getLineCount`, `RemoveLine`, `RemoveAllLines`; guarda no máximo
     ~500 linhas e corta sozinho.
   - REPROVADO com medição: limpar as abas (`RemoveAllLines`) a cada 250
     pedidos. Devolveu 14 MB uma vez e depois a memória subiu +14 MB em 14 mil
     pedidos (sem limpar: +9,9 MB em 20 mil). O vazamento não é a aba.
   - As cópias novas ficam em blocos de 0x50 bytes do alocador do jogo
     (cabeçalho de 8 bytes terminando em 0x88), apontadas de nós de uma lista
     (ex.: 0x3734BBA0, com dois ponteiros iguais para o texto e um dono comum
     0x0533FA50). Parte das cópias é memória LIBERADA não reaproveitada, então a
     contagem de texto superestima o vivo. Próximo passo: descobrir o dono
     0x0533FA50 (RTTI) e a lista.
   - (15/11, 02:00-02:30) O "dono" 0x0533FA50 é só a METATABLE comum de tabelas
     Lua 5.0 (`tt=5`) que reaproveitaram blocos onde o texto liberado ficou: a
     contagem de texto mede memória morta. **RÉGUA NOVA:** histograma de vtables
     vivas (`gate/vt_hist.py snap|diff`; bloco liberado perde o 1º dword). Em
     3.000 pedidos recusados: **+6.440 `ui::EvUiRichText::SItem` e +3.194
     `SLine` VIVOS** (~2,15 e ~1,06 por pedido); controle de 50 s sem pedido:
     SItem +0. Já eram 735 mil SItem e 381 mil SLine na conta02.
   - Só a aba 1 ("Normal", `layWorld.frmChatChannelPage1.ebDisplay`) recebe a
     linha (~1 por pedido, corta em 500); as abas 3-7 não.
   - REPROVADOS pela régua nova: `uiChatAddFilter(7,7)` (+2.156 x +2.133 cópias
     por 1.000) e `RemoveAllLines` em todas as abas (apagou 1.838 linhas e as
     `SLine` não caíram: +68). Apagar/cortar linha NÃO libera a `SLine`.
   - Uma `SLine` (0x208421F8 na conta02) guarda em +0x30 uma `std::list`
     (VC6: cabeça, `_Size`) com **363.577 itens**. Quem aponta para ela parece
     nó de tabela Lua. Ferramentas: `gate/refs_novos.py` (objetos novos de uma
     vtable entre duas varreduras e quem aponta), `gate/lista.py` (anda a lista
     até a cabeça), `gate/richtext.py` (falso positivo demais; não usar).
   - EM TESTE: `uiChatDelFilter(1,7)` (tirar o canal 7 da aba 1). A 1ª rodada
     deu 0 linha nova, mas a conta tinha entrado na cave no meio (pedido não
     recusado): repetir na porta com controle no mesmo minuto. O sentido de
     Add/Del ainda não está provado; `uiChatGetChannelPageInfo` não muda depois
     da chamada (devolve a configuração, não o estado).
   - **RE estática (workflow, 15/11 manhã; resultado bruto copiado em
     `D:\Versoes do Bot\RaaskiBot\re-vazamento-richtext-15-11.json`; os
     verificadores céticos NÃO rodaram, cota esgotada — tudo abaixo é a
     leitura de UM agente por frente):**
     - Recebimento: `s2c_system_chat` -> 0x7CA060 -> CChannel::vtbl[4]
       0x7C0E30 -> BeginMessage 0x7D7DB0 / AppendString 0x7D80F0 (cria SItem
       SEMPRE) / EndLine 0x7D8A20 (cria a SLine se a lista não descartou).
     - `filter_list` = canais ESCONDIDOS (BeginMessage grava em cada listbox
       `set_da_página.contains(canal)`; flag != 0 descarta no EndLine).
       `uiChatAddFilter(page, canal)` 0x93FA70 / `uiChatDelFilter` 0x93DCF0,
       cdecl; recusa se o canal está na ForbidChange da página (6º retorno de
       `uiChatGetChannelPageInfo`, que tem 6 retornos).
     - Retenção: um objeto por canal ("C", num vetor do gerenciador, passo
       0x28) guarda `list<SLine*>` L1 em C+0x38 (_Size C+0x3C), pool L2 em
       C+0x44/+0x48 e um byte "sujo" em C+0x4C. A SLine 0x208421F8 medida deve
       ser C+8 (C = 0x208421F0, _Size 363.577). Nada nativo esvazia L1 sozinho.
     - REMÉDIO 1 (agente "linhas"): chamar `uiChatGetLastChatMessage(id)`
       (id 1..18) de tempos em tempos liga C+0x4C, e o próximo EndLine recicla
       L1 e libera os SItem. CUIDADO: o getter monta uma tabela Lua com TODAS
       as SLine de L1 — numa conta com 363 mil, a 1ª chamada pode travar o
       cliente. Começar com cliente novo (ou L1 pequeno) e chamar sempre.
     - REMÉDIO 2 (agente "filtro"): gravar 1 no byte C+0x4C pela memória
       (caminho: clt = [0x01148294]; mgr = clt+0x144; listbox padrão =
       [mgr+0x20]). Escrita de 1 byte, roda no thread do jogo.
     - Teste: ler [C+0x3C] antes/depois de N pedidos recusados com o remédio;
       régua `vt_hist` (SItem/SLine por pedido -> ~0).
   - **REMÉDIO 2 CONFIRMADO E NO BOT (15/11, 12:13):** conta02, listbox padrão
     com L1 = 56.531 e sujo = 0; gravado 1 em C+0x4C; na linha seguinte L1 ->
     1 e L2 (pool) -> 56.530, o byte voltou a 0 sozinho e o cliente seguiu
     respondendo. As listboxes das PÁGINAS já ficam com o byte ligado (a
     interface consome); só a PADRÃO acumulava. No bot:
     `core/reciclagem_do_chat.py` (interruptor `RECICLAR_O_CHAT`), chamado pelo
     Zelador dos timers a cada 300 s por sessão (60 s desde 07/12/2026, usuário). Rodado à mão nos 10 clientes:
     8 com L1 de 14 a 10.077. Ponteiros em `docs/PONTEIROS.md`, seção 6.
     FALTA: rodada longa a 20 pedidos/s com `vt_hist` (SItem/SLine estáveis) e
     MB parados antes de subir `pedido_de_entrada.ENTRE_PEDIDOS`.
   - **CADÊNCIA SUBIU (15/11, tarde):** `ENTRE_PEDIDOS` 0,12 -> 0,04 (`9230a68`)
     -> 0,03 (`5b161b0`). A 0,04, com a reciclagem no bot: conta02 104
     amostras em 28 min de disputa, mediana 17,4 pedidos/s, cliente 824 -> 812
     MB; conta01 15,3/s, 842 -> 837 MB (antes: +16 MB/h a 7,5/s, +130 MB/h a
     62/s). O Zelador loga "CHAT DO CLIENTE: reciclagem pedida (N linhas)" a
     cada 300 s por conta. FALTA: conferir 0,03 (~20/s) numa rodada longa
     (`gate/medir_entrada.py`), e se pedir mais rápido faz entrar antes (nunca
     medido; régua: sonda `disputas`).
   - **Rodada longa a 0,03 s (15/11, 13:05-14:14):** a memória do cliente sobe
     ~25 MB DENTRO de cada disputa (a lista padrão chega a ~5 mil linhas entre
     as reciclagens de 300 s) e volta na cave: o começo de cada disputa ficou
     em 835-845 MB (conta01, 4 disputas) — limitado, não cresce de uma disputa
     para a outra. A TAXA é presa ao FPS do cliente (um pedido por quadro):
     20/s até 13:40; das 13:43 em diante 9-15/s, porque o usuário abriu um jogo
     da Steam (MoonSweepers, 46% da GPU 3D) e os clientes caíram para 7-14
     quadros/s (`gate/fps_todos.py`, elevado, lê o contador do gatilho). Não é
     defeito do bot. Timers estavam normais (3-9 mil, `gate/timers_todos.py`).
   - **CADÊNCIA POR ALVO (04/12/2026):** a pausa fixa de 30 ms vinha DEPOIS do
     pedido, que dura um quadro do cliente. Log de dev: conta02 (HH, 02-04/12)
     15,9 pedidos/s = pedido 22 ms + laço 11 + pausa 30; Bob/conta18 (BC,
     21/11) 11,2/s = pedido 54 + laço 5 + pausa 30. Agora
     `PASSO_DA_DISPUTA = 0,04` (25/s) é contado do começo de um pedido ao
     seguinte e a pausa só completa o que falta; `ENTRE_PEDIDOS` ficou só para a
     reserva por clique. Linha de base antes da troca (conta02, ~22 h de
     disputa em 3 dias): 0 "didn't run the call in 2 s" na fase `entrar`;
     cliente 885 -> 1.119 MB ao longo dos 3 dias. Teto que sobra no PC fraco: o
     FPS (um pedido por quadro); passar dele pede o stub rodar mais de um
     pedido por quadro — não feito. FALTA: medir ao vivo (MEDIÇÃO ≥ 20/s, MB
     parado) e, pela sonda `disputas`, se entra antes.
2. Filtrar o canal de sistema antes de a linha ser guardada: `uiChatAddFilter`,
   `uiChatDelFilter`, constante `EV_CHANNEL_SYS` (assinaturas não levantadas).
3. Marcar o `client.exe` como "large address aware" (um bit no cabeçalho PE):
   dobra o espaço virtual para 4 GB. Não corrige, só adia; mexe no executável
   do jogo e é decisão do usuário.
   **FEITO em 15/11/2026 (autorizado pelo usuário)**: `Characteristics`
   0x0103 -> 0x0123 (`gate/laa.py`, elevado). O exe em uso não aceita gravação,
   então o original foi RENOMEADO para `client.exe.antes-do-laa` (backup) e o
   `client.exe` novo é a cópia com o bit; vale para cada cliente aberto depois
   disso (os já abertos seguem em 2 GB até relogar). Para desfazer: apagar o
   `client.exe` e renomear o backup de volta, com nenhum cliente aberto. Uma
   atualização do jogo pode sobrescrever o exe e desligar o bit: conferir o
   bit 0x20 depois de patch. Falta conferir num cliente relogado que o teto
   subiu (VirtualQuery acima de 0x80000000).
   **NÃO PEGA (medido 15/11/2026 07:22):** o `client.exe` confere o próprio
   arquivo com o servidor de atualização a cada abertura (`log/update.log`:
   "1 files changed" — a única vez no log inteiro) e baixou o oficial de volta
   20 s antes de a conta16 subir; ela abriu com LAA = False (`gate/laa_vivo.py`
   lê o bit no cabeçalho em memória). O exe baixado é o MESMO código: dos 13 MB,
   31 bytes diferem, todos data de compilação (25/08 contra 23/07) e GUID do
   PDB — endereços e ponteiros do bot não mudam. O `client.exe.antes-do-laa`
   ficou como cópia do instalado antigo. Único caminho que sobra: abrir uma
   CÓPIA com outro nome (o atualizador só confere `client.exe`), mas o bot
   reconhece o jogo pelo nome `client.exe` em todo lugar, inclusive na trava
   de envio (`CONFERIR_A_JANELA_ANTES_DE_ENVIAR`): mudança grande, só se o
   usuário pedir.
   **CORREÇÃO (usuário, 15/11/2026):** o atualizador só roda quando o jogo é
   aberto À MÃO; o bot abre o `client.exe` direto e não passa por ele. A
   restauração das 07:22 foi a conta16 aberta à mão. O LAA foi REAPLICADO
   (0x0123 sobre o exe oficial de 25/08); conferir com `gate/laa_vivo.py` no
   próximo cliente aberto pelo bot. Não abrir o jogo à mão.
   **CONFIRMADO 07:28:** conta16 aberta pelo bot (PID 51668) subiu com LAA =
   True e 0x80000000 livre (teto de 4 GB). Os clientes abertos antes ficam em
   2 GB até relogar. É PALIATIVO: a correção da causa segue valendo.
4. Descobrir se a vaga pode ser percebida sem pedir (para não mandar pedido com
   a instância cheia).

**Nunca foi medido** que pedir mais vezes faça entrar antes. Régua: sonda
`disputas`. A 62/s a conta01 e a conta02 não mostraram ganho claro.

**Como investigar um fechamento:** `Get-WinEvent` no log Application (provedor
"Application Error", mensagem com `client.exe`); os dumps; os scripts
`dump.py`, `dump_mem.py` e `vm.py` desta sessão (scratchpad `gate\\`, ver seção 6).

## 2. O que entrou no bot nesta sessão (tudo commitado na branch `refactor/vue`)

| commit | o que faz |
|---|---|
| `118fef7` | ClientGate refatorado em 5 módulos (`core/client_gate*.py`): um handle por gate, bloco conferido, Lua, mutex entre processos |
| `b52fb41` | Transport Fay abre pelo ClientGate; precisões de altar/saída/entrada afrouxadas |
| `20743fa` | Disputa da porta com um Interact; `bot/pedido_de_entrada.py` comum a BC, HH e PCP |
| `34615b4` | Diálogo do vendedor abre pelo ClientGate |
| `ac2c90e` | Saída das caves por `RequestLeaveEctype:cave?id=N` (BC 8, HH 3, PCP 45) |
| `a88fc84` | Altar da BC por interact + `traffic:Station?from=27&to=28`; BC sai antes de andar; Fay por comando |
| `2e928b2` | Disputa no teto do jogo (62/s) — REVERTIDA na cadência por `4bf55d6` |
| `4bf55d6` | Cadência de volta a ~7,5/s; memória do cliente na medição |
| `927427e` | Venda pela interface do jogo (`bot/venda_pela_memoria.py`) |
| `853642b` | HH: Purple morto, alvo a mais de 5 u encerra a luta; saída em batalha |
| sonda | `8f38829`, `7af8601`, `48914dc`: comandos `gate`, `comando`, `alcance` (+ `vazamento`, ver seção 5) |

Ainda do que ficou do 2e928b2 e continua valendo: espera fina de 1 ms na chamada
do gate, volta enxuta da BC, prova da porta por tempo (300 s), `pausar()` sem
dormir quando o pedido sai pela memória.

## 3. Pendências, por prioridade

1. **Correção definitiva do vazamento** (seção 1).
2. **Ataques do lado de fora da HH depois da saída por comando.** O usuário viu
   o bot matar mobs na porta. CAUSA ACHADA NO LOG (conta01, 14/11 19:52:26 a
   19:52:43): a saída aconteceu em batalha; do lado de fora a navegação da
   manutenção disse "Indo para (-343,-294), EM BATALHA e A PÉ: matando até sair
   antes de seguir andando" e chamou `HHRoutine._matar_ate_sair_de_batalha`,
   que deu F1+TAB e matou três `Axe Monk Soldier` (39 golpes). A primeira
   hipótese (mira presa; o F1 em `pedido_de_entrada.sair`) estava errada como
   causa: o F1 ficou, mas não resolvia.
   CORREÇÃO (14/11, 19:53, commitada):
   `CombateHH.nao_luto_fora_da_cave` + guarda no começo de
   `_matar_ate_sair_de_batalha`: do lado de fora o laço de luta devolve True
   sem mirar nem bater. Validar no log pela linha "HH: em batalha do lado de
   FORA da cave (...): não luto aqui" e pela ausência de "ALVO Axe Monk Soldier"
   em `manutencao`. Uma saída depois da correção (19:58:05) não teve luta fora,
   mas não passou pelo vendedor, então a linha ainda não apareceu. A BC e o PCP não foram conferidos para o mesmo defeito
   (procurar "EM BATALHA e A PÉ: matando" em `bot/navegacao.py` e quem ela chama).
3. **HH, loot do chão: FEITO (15/11).** `core/loot_pela_memoria.py` abre o
   corpo do BOSS pelo jogo (eventos do `LootEvent` do FaustoBot), pede cada
   item e fecha; só corpos de boss (o resto é lixo, usuário). A lista do corpo
   não se atualiza antes de fechar: a prova é a bolsa (20->22, 22->24, 27->29,
   25->26 nos quatro bosses da conta02). Commits `6852ced`, `1d39d7a`.
   Também feito: com o último boss morto não há mais luta na HH (`f112c83`); a
   ida ao corpo na reserva por clique é a pé. Purple validado: 7 s de luta,
   loot 1 s depois, fora da cave por comando em mais 1 s.
4. **Purple com catador ligado e na conta02:** a regra dos 5 u só foi vista
   funcionando na conta01 (luta de 7 s, saída 1 s depois).
   **FEITO (15/11):** conta02 16:59 (loot 1,5 s, saída 1 s) e, com a saída
   imediata (`31a3672`, 5 u -> 0), 18:27: 2,1 s da morte do Purple à porta.
5. **Venda da conta01:** lista "17 de 17" e a contagem da bolsa pela memória não
   muda; conferir pelo dinheiro (`uiGetMyInfo("Money")`) antes e depois.
   **FEITO (15/11):** venda em passadas (`a396e91`); conta01 14:21: 33
   vendáveis -> 24, 9, 0, CONFIRMADA, saldo +76.125. Os 30 que ficam não
   aparecem na grade (o NPC não compra).
6. **Por que a conta02 entra na HH muito pior que a conta01** (p50 305 s contra
   32 s, mesma cadência e horário). Trocar os reseters não mudou. Diferença
   vista: xAther nível 73, conta11 nível 89; o usuário diz que não há
   diferença no jogo. Em aberto.
   **Medido no log pela Sessão C (15/11), de 13/11 a 15/11, 139 entradas da
   conta02 e 155 da conta01** (sonda `disputas`):
   - **Cara a cara:** com as duas pedindo ao mesmo tempo, a conta01 ganhou 61
     vagas e a conta02 15. Em geral a conta01 começou a pedir 149 s DEPOIS
     e mesmo assim ganhou.
   - **Não é a cadência:** abaixo de 10/s, a mediana foi 280 s (conta02)
     contra 59 s (conta01), com 7,3/s nas duas.
   - **Não é o tempo do pedido:** cerca de 9 ms por pedido nas duas (p90 de
     18,6 contra 10,8 ms).
   - **Não são pausas na disputa:** as tentativas por segundo da disputa
     inteira são iguais.
   - **Não são as nossas saídas:** 132 das 139 entradas dela não vieram logo
     depois de uma saída nossa. As vagas são de outros jogadores, e a regra
     do limite global de instâncias está em `REGRAS-DO-JOGO`.
   - **O que sobra** precisa de medição ao vivo: o pedido dela pode estar
     sendo recusado por OUTRO motivo além de "maximum amount limit"
     (distância do NPC, time, nível). Próximo passo: ler a resposta do chat
     das duas durante uma disputa simultânea.
     **FEITO (sessão A, 15/11 18:53):** disputa simultânea, textos da lista
     padrão do chat lidos pela memória (`gate/textos_chat.py`, elevado):
     conta02 678 linhas, conta01 2.098; nas duas, todo texto reconhecível é
     "Scenario just reached maximum amount limit. Please try later again."
     (às vezes lido do meio da string). Nenhuma outra recusa na conta02: a
     hipótese "recusada por outro motivo" não se sustenta. A diferença entre as
     duas segue sem causa conhecida (vaga ganha no servidor).
   - **Achado de passagem (área da A):** 17.392 linhas "HH: em batalha do
     lado de FORA da cave … não luto aqui" só na conta01, em 14/11. O
     `nao_luto_fora_da_cave` loga a cada volta.
   **"Pedir mais rápido faz entrar antes?"** Ainda sem prova:
   - depois de 13:04 há só 2 entradas a ~21/s, ambas da conta02 (428 s);
   - no histórico de 14/11, a 30/s ou mais, a conta01 piorou de 59 s para
     141 s (25 entradas), e a conta02 de 280 s para 447 s;
   - a hora do dia pode confundir essa comparação. Medir de novo com mais
     entradas.
7. **BC leva 2 quadros por pedido e a HH 1** (medido a 62/s). Em aberto; perdeu
   importância com a cadência baixa.
   **Log (C, 15/11):** na cadência máxima, o pedido levou 25,6 ms na BC
   (38,5/s) e 14,8 ms na HH (62/s); a 7/s, 17,7 contra 7,3 ms (conta01). A
   chamada espera o PRÓXIMO quadro do cliente (`_call_locked`, a espera
   fina). Então "um quadro mais lento na porta da BC (~40 fps)" e "dois
   quadros por pedido" dão o mesmo número no log, que não traz o FPS. Para
   separar: a sonda `gate` na porta da BC, contando `_contador_de_quadros`
   por segundo.
8. **Separar a precisão da reserva por clique** das precisões afrouxadas
   (`mapa_bc.PRECISAO_NO_PATAMAR_DO_ALTAR`, `PRECISAO_NO_PONTO_DA_SAIDA`,
   `mapa_hh.PRECISAO_NO_PONTO_DA_SAIDA`, `TOLERANCIA_DO_NPC_DA_ENTRADA`).
9. **Expansão pela API Lua** (pedido do usuário: "tudo que der pelo ClientGate"):
   navegação (`uiWorldMap_AutoWalk`, `uiAreaGetNearNpcList`), time
   (`uiTeamInviteByName`, `uiTeamHaveTeam`), morte (`uiUserIsDead`,
   `uiUserRevive`), mira (`uiUserSetTarget`), pet, uso de item. Inventário e
   retornos medidos: `docs/LUA-DO-CLIENTE.md`.
   **Sessão B (15/11):** convite de time já sai pelo ClientGate
   (`gate.team_invite`), morte já é lida da memória; `uiWorldMap_AutoWalk`
   medido (104 u em ~26 s contra 41-44 s da rota segura) e em uso na volta ao
   spot do APP, aprendendo (`c0c98b8`). `uiUserRevive` não testado.
10. `TAREFAS.md`: a seção "ClientGate: auditoria..." não recebeu os itens de 14/11.
10b. **Stub do Lua: dois consertos sugeridos pela RE do RaaskiBot 4.14**
    (sessão C, 15/11; `D:\Versoes do Bot\RaaskiBot\4.14\RaaskiGate-4.14-vs-BlazesBot.md`;
    "nada do 4.14 quebra o nosso gate"): (1) ler o `lua_State` dentro do
    quadro (hoje `_lua_state` lê no Python e o stub usa o valor gravado,
    `client_gate_stub.py:111`); (2) guardar o topo da pilha como `topo - base`
    (hoje ponteiro absoluto, `:112` e `:148`). **NÃO FEITOS, de propósito
    (sessão A):** os dois são proteção contra caso INFERIDO, nenhum defeito
    visto; mexem no código injetado e no marcador (reinstala o bloco nos
    clientes ao vivo) e o stub tem ~0xF0 de 0x100 bytes. Entram se um
    fechamento do cliente apontar para o gate, ou junto da próxima mudança
    necessária no stub.
12. **Pet ao ativar QUALQUER função** (usuário, 15/11/2026, "tem que ser
    padrão"): a primeira coisa de toda função é ver se está fora da cave e se o
    pet está ativo; não estando, invoca na hora e segue. **CÓDIGO FEITO (15/11,
    sessão B, `a39b71d`)**: `RotinaDeCave._pet_na_largada` nas 4 caves (prova
    de fora da cave + `pet_active() is False`). Falta validar ao vivo: ligar HH
    numa conta fora da cave com o pet guardado e ver no log "pet inativo na
    largada, fora da cave: invocando". O APP já confere o pet na 1ª volta
    (`bot/app/executor.garantir_pet`). As Fadas do PCP e da HH também, desde
    `09e9477` (`FadaQueSegue.pet_na_largada`).
    Teste ao vivo na conta01 (15/11, 22:00-23:42, três tentativas): INCONCLUSIVO.
    A conta01 chega a Stone City e MONTA no mesmo instante para ir ao vendedor;
    montado o "9" é recusado pelo jogo, e o pet nunca ficou guardado. Na
    reabertura das 23:40:48 a BC recomeçou em Stone City sem a linha (pet de pé:
    correto). A lógica passou fora do jogo em 6 casos (Stone City, prova da
    cave, pet de pé, "não sei", dentro, invocação desligada). Falta o usuário
    ligar uma cave numa conta parada em Stone City, a pé e com o pet guardado.
13. **APP: volta ao spot lenta e o APP em geral mais inteligente e seguro**
    (usuário, 15/11/2026: WizzOfBlazes ficou ~2 min parada antes de ir ao
    spot). Log da `conta11` (15/11, 01:40-01:45), o que custou tempo:
    - morreu ~01:40:46; revive pelo Jackstraw às 01:41:46 (60 s depois, a
      morte só foi vista na reabertura do bot às 01:41:44);
    - 01:41:46 -> 01:42:46: 60 s parada ("Spot anotado: viajo depois de o time
      estar montado");
    - "Volta ao spot: não montou em 3 s — sigo a pé", e só 33 a 54 s depois
      "rota segura com N waypoints": esse intervalo ainda não foi explicado;
    - ATENÇÃO: as reaberturas do bot feitas pela IA para testar o loot
      (01:41:44 e 01:44:06) reiniciaram o supervisor da conta no meio disso e
      são parte do atraso visto pelo usuário.
    Começar por `bot/app/` (retorno ao spot, trava de posição, espera do time)
    e pelo `retorno_ao_spot.voltar`.
    FEITO (15/11, `819a538`): o intervalo de 33 a 54 s era o PLANEJAMENTO da
    rota segura (`core/desvio_de_mobs.planejar`): 34-48 s em Cloud Island
    porque o perigo de ~86 mil leituras do censo era calculado na janela
    inteira. Agora 1 s, rotas idênticas. Nas 11 voltas ao spot do APP de
    13-15/11 TODAS esperaram 36-57 s por isso; a volta típica era 85 s para
    104 unidades.
    AINDA ABERTO:
    - conta11: `memory.is_mounted()` devolve None (antes e depois da
      tecla) e o atalho SPACE da barra parece vazio no print (sonda `tecla`,
      15/11 01:5x): a volta perde 3 s esperando uma montaria que não se
      confirma. Conferir com o usuário se a conta tem montaria nesse atalho;
      no código, com a leitura None, não vale esperar os 3 s;
    - a volta aperta a tecla de montaria sem `hotbar.garantir_pagina_1` nem
      `pet.esperar_a_comida` (a navegação faz os dois); o APP nunca mexe na
      página da barra, então mudar isso precisa saber se a macro depende da
      página;
    - os 60 s parada depois de reviver ("Spot anotado: viajo depois de o time
      estar montado") coincidiram com a reabertura do bot: medir de novo sem
      reabertura;
    - "APP mais inteligente e seguro" em geral: nada mais feito ainda.
    **SESSÃO B (15/11, tarde), medido nos logs de 13-15/11 e feito:**
    - os 60 s depois de reviver são a regeneração sentada batendo no teto em
      13 de 13 mortes (sem reabertura no meio). `e47de80`: o alvo de vida para
      sair aprende por conta (`bot/regeneracao_aprendida.py`); log
      "Regeneração: saio com" / "cheguei ao spot com" / "Regeneração aprendida";
    - montaria: nenhuma conta APP do usuário tem; sem tecla = sem montaria
      (regra em INVARIANTES; o código já não tentava). A volta é ~43 s a pé;
    - o MAIOR parado era a cura, não a volta: barras da líder em 80/100. Sem
      poção a conta11 sentou 30 s ~140 vezes na noite (~70 min).
      `4361af7`: poção vazia lembrada 30 min. `d9928d5`: barras aprendidas por
      time, só com a Fada offline (`bot/barras_do_time.py`, log "Barras do time");
    - falta validar ao vivo (log das próximas mortes e curas) e ver a página 1
      da barra e a comida do pet na volta (não mexido).
    - 16/11: teste do usuário (WizzOfBlazes5, 00:24): AutoWalk rodou, volta de
      104 u em 36 s; a luta chegando ao spot suspendia o AutoWalk (corrigido,
      `3105fb0`); regeneração agora de no máximo 30 s, sentado o tempo todo
      (`52267e5`, decisão do usuário). Desde a reabertura das 00:32:20 até
      13:05: ZERO mortes de conta APP (as 4 rodaram ~6 mil alvos cada), então
      nenhuma volta e nenhuma regeneração para medir; vigia armado.
    - "TAB sem resposta com mob por perto" (301 avisos em 15-16/11): todos de
      1 TAB só, 0,4% das aquisições, concentrados com a GPU ocupada por outro
      programa; 45% eram o TAB chegando depois do teto de 0,35 s. Não é tecla
      nem alcance. O aviso agora só sai no 2º TAB seguido sem resposta
      (`docs/decisoes/tab-unico-do-app.md`, fim).
      Conferido: reaberto às 14:26:25 de 16/11; na 1ª hora, ZERO avisos de
      `teclado_mudo.py:334` (diagnóstico e log) em 741 aquisições de alvo.
14. **Time unificado para APP e Hollow** (usuário, 15/11/2026): os dois usam o
    sistema de time, e hoje só dá para montar o time pela aba APP ("confuso e
    pouco funcional"). Pedido: um acesso à criação de time pelo BlazesBot que
    não esteja ligado a uma função, o mesmo para os dois. **CÓDIGO FEITO (15/11,
    sessão B):** aba "Time" no editor da conta (`e47e336`, `1fa2c66`; escolha do
    usuário), um time por líder em `app.time_logins`; o Hollow monta e aceita
    pelo `time_do_app` (`a7aebc7`, porquê em `docs/decisoes/hollow.md`). Falta
    validar ao vivo: Hollow com líder e 2 membros (montagem em Stone), a porta
    do LW com um "só LW" (o caminho de desfazer) e desligar o Hollow no meio do
    convite. Abrir a tela no app de verdade e conferir os textos (no navegador
    de testes só o layout foi visto). AGUARDANDO o usuário pôr 3 contas no
    Hollow (ele escolheu deixar para depois, 15/11).
15. **Horário de 30 FPS** (usuário, 15/11/2026, POR ÚLTIMO): cadastrar hora de
    início e de fim (ex.: 22:00 às 08:00, atravessando a meia-noite); nesse
    intervalo o limite de TODAS as janelas é 30 FPS, fora dele volta ao de
    sempre. **CÓDIGO FEITO (15/11, sessão B, `9fb5dc9`):** caixa e horas na aba
    Cliente e diagnóstico, vigia por processo, supervisor no login; porquê em
    `docs/decisoes/fps-do-cliente.md`. **Saída da faixa VISTA NO LOG** (faixa
    do usuário 22:00-12:00): "Horário de 30 FPS: saiu" às 12:00:24 e os 10
    clientes de 33 para 16 ms (quadro e fundo) entre 12:00:26 e 12:00:44, sem
    nenhum aviso. Falta conferir os quadros por segundo de fato
    (`quadros_por_s` da sonda `gate`) e a entrada às 22:00. Item 11: o bot
    reaberto ficou com 92 MB de privada e 14 threads (12:12).
    **Quadros/s de fato (15/11, 18:41, fora da faixa, `fps_todos.py`):** os 10
    clientes a 18-22 quadros/s (um a 11,5), com construtor, segundo plano e
    `+0x3C` dos objetos vivos TODOS em 16 ms (lidos da memória). O patch está
    aplicado; o gargalo é outro: ~28% de um núcleo por cliente, máquina a 43%.
    A marca `PROCESS_POWER_THROTTLING_IGNORE_TIMER_RESOLUTION` (testada num
    cliente e revertida) ficou no ruído (19,7 -> 22,5 -> 13,5): não é o relógio.
    Hoje 30 ou 60 fps dá quase no mesmo; investigar a vídeo/o cliente (sessão A).
    Causa achada pela sessão A: o MoonSweepers (Steam) com 60% da GPU 3D.
    **Entrada da faixa VISTA NO LOG:** "Horário de 30 FPS: entrou (22:00-10:00)"
    às 22:00:09 e os 10 clientes a 33 ms (quadro e fundo) em seguida; na
    reabertura das 22:03 todos "já estava em 33 ms". Item 15 validado no log. O "AnimationPatch" do FaustoBot
    abaixo NÃO foi portado. Pontos já levantados:
    - `core/fps_do_cliente.py` tem `MS_POR_QUADRO = 16` fixo; parametrizar o
      alvo (30 FPS = 33 ms). As conferências de "já estava" (objetos,
      construtor e o ramo de segundo plano) comparam com 16 e têm de comparar
      com o alvo;
    - o supervisor aplica o FPS a cada sessão (`supervisor.py`, perto da linha
      461): tem de usar o alvo do horário, senão um relogin às 23:00 volta a 60;
    - um vigia que só reaplica quando o alvo MUDA, com uma linha de log por
      troca e por cliente; campos na config (dataclass, senão `_filtra` os
      descarta), na web com i18n, e `npm run build`;
    - teste ao vivo: janela começando em 2 min, `quadros_por_s` da sonda `gate`
      (~30 dentro, ~62 fora).
    Melhorias do RaaskiBot já portadas no FaustoBot v2 (`src/MFXBot.Core`):
    - "Apply 60fps to clients" melhorado = `Memory/AnimationPatch.cs`: 10
      desvios no client.exe para um bloco de 0x491 bytes que interpola as
      animações (sem ele, a 60 FPS as animações aceleram). É injeção de código:
      portar só atrás de interruptor desligado, conferir conflito com o gatilho
      do gate (0xB2822F) e o gancho do pet (0xB35DC0), e desfazer a 30 FPS
      (`FrameLimit.RestoreLogged`);
    - "Hide Chat on Bot Start" = `Bot/StartChecks.cs` (HideChatOnStart, perto
      da linha 45) e `LoginManager.cs` (linha ~218): leva o chat para o alto da
      tela ao logar. Avaliar também como teste do vazamento (seção 1);
    - "Fairy: melhoria no padrão de Heal" e "PCP/BC/Hollow: melhorias no geral"
      não foram lidos.

## 3b. Divisão entre sessões (15/11/2026, madrugada)

Duas sessões trabalham ao mesmo tempo nesta árvore.
- **Sessão A (a que escreveu este documento):** retorno ao spot e planejador
  da rota segura do APP (`bot/retorno_ao_spot.py`, `core/desvio_de_mobs.py`,
  `bot/app/`), vazamento de memória do jogo (`core/client_gate*`,
  `bot/pedido_de_entrada.py`), loot e HH (`bot/hh/*`, `core/loot_pela_memoria.py`).
- **Sessão B:** itens 11 (memória do bot), 12 (pet ao ativar função), 14 (time
  unificado na web) e, por último, 15 (horário de 30 FPS).
- **Mudança (15/11, 12:25, pedido do usuário):** o APP (item 13: volta ao
  spot sem 30-40 s parado, APP que aprende com as próprias escolhas) e a CURA
  DA FADA (todos os pontos a melhorar; referência: o "Fairy heal" do RaaskiBot
  4.14 portado no FaustoBot v2) passam à **Sessão B**, com `bot/app/*`,
  `bot/retorno_ao_spot.py` e `core/desvio_de_mobs.py`. A Sessão A fica com o
  vazamento, a entrada das caves, HH/loot e a VENDA (`bot/venda_pela_memoria.py`:
  passadas até a grade esvaziar, `a396e91`; validada na HH 12:19 "CONFIRMADA";
  VALIDADA na BC em 15/11 14:21: conta01, 33 vendáveis -> passadas de 24, 9
  e 0, "CONFIRMADA", bolsa 49 -> 30, saldo +76.125, em 2 s).
- **Sessão C (blazesbot22-copia-ee, aberta 15/11 ~12:35):** cura da fada
  (item 16). **Distribuição de 15/11, 13:25 (usuário: "manda as outras 2
  sessões fazerem em paralelo"):**
  - C, depois da fada: item 6 (conta02 x conta01 na entrada), "pedir mais
    rápido faz entrar antes?" (a ~20/s desde 13:04), item 7 (BC 2 quadros por
    pedido) e a RE do RaaskiBot 4.14 (só estática, saída em
    `D:\Versoes do Bot\RaaskiBot\4.14`). Não edita `bot/pedido_de_entrada.py`
    nem `core/client_gate*` (da A).
  - B, depois do APP: itens 8, 9 (só APP/navegação/time/morte), 12 (pet nas
    fadas do PCP/HH, combinando com a C) e 10.
  - A: vazamento (rodada longa a 20/s), venda na BC, item 4, lições da skill
    `live-game-test`.
- Regras: commit só com pathspec; não editar os arquivos da outra; só UMA
  sessão reabre o bot por vez (avisar o usuário antes: a reabertura derruba o
  teste ao vivo da outra); este documento é atualizado por quem terminar um
  item, só na linha do item.

11. **Memória do PRÓPRIO BOT alta** (usuário, 15/11/2026: "antes o BlazesBot
    usava em torno de 100 MB e agora está em quase 300 MB"). Medido às 00:5x de
    15/11, processo `blazesbot.web_app` com 5,1 h de vida: conjunto de trabalho
    337 MB, memória privada 1.103 MB, 83 threads, 988 handles. Suspeitos a
    medir, na ordem: a leitura da imagem do client.exe pelo ClientGate (15 MB
    por instalação, uma por cliente e por reinstalação; o gate guarda só os
    endereços, mas o `bytes` pode ficar vivo), o `Processo` e o mutex por gate
    que não são fechados quando o cliente morre e o gate é trocado, os
    `_Win32Coleta` criados a cada chamada da sonda/rotina, e a contagem de
    linhas da sonda. Régua: `psutil` no processo ao longo de horas e
    `tracemalloc` num processo de teste.
    **FEITO (15/11, sessão B, `4123986`):** não era vazamento nem o ClientGate.
    Era o OpenBLAS do numpy: uma thread e 32 MB por núcleo (28) no `import
    numpy` (23 alocações de 32 MB no mapa de regiões do processo). Com
    `OPENBLAS_NUM_THREADS=1` no `blazesbot/__init__.py`: 30 MB de privada e 4
    threads no arranque, contra 758 MB e 27. Vale na próxima reabertura do
    bot; conferir com `Get-Process` (privada esperada < 200 MB). Porquê em
    `docs/decisoes/sistema.md`.

16. **Cura da Fada: tudo que dá para melhorar** (Sessão C, 15/11/2026, por
    ordem da A). Arquivos da C: `bot/fada*.py`, `bot/mural.py` e o método
    `supervisor._publicar_o_proprio_id`. A referência é o `Fairy.cs` do
    FaustoBot v2. O heal novo dele (`TeamHealByClient`, FUN_004784e8) aparece
    marcado como v4.13. A pasta `RaaskiBot\4.14` não tem a decompilação do
    heal.
    Medição no log (13 a 15/11, Fada conta12): 673 curas, com duração
    mediana de 6 s (p90 de 8 s) de ~78% até 100%. Entre o pedido e o início
    da cura passam 75 ms na mediana; a fila em si é rápida.
    - [x] **Id publicado errado** (`c2f5fe9`). O F1 lia o mob que estava na
      mira, e a Fada recusou duas contas por 6 min (17 desistências). Agora
      vem de `Memory.meu_id()`, medido certo nas 4 contas. **Validado ao vivo** na reabertura de 12:59
      (15/11, com o "pode" de A e B): as 5 contas publicaram pela memória,
      com os ids certos, inclusive as 2 assumidas no meio do farm. Em 3 min:
      2 pedidos, 2 curas, 0 "caí em OUTRO alvo". As outras 4 correções
      entraram na mesma reabertura, mas ainda sem um caso real no log.
    - [x] (`f4c8b54`) A bolsa da Fada só para com batalha, não com fila
      (`fada_montagem.py:196`). O comentário de `fada_ociosa.py:129` promete
      o contrário.
    - [x] (`66faf3e`) Um morto "urgente" que não dá para reviver (sem tecla, sem nick,
      fora do painel ou sem mana) bloqueia a fila de cura
      (`fada.py:388`, `fada_reviver.py:98-130`).
    - [x] (`28c5ca7`) Um retrato sem ponto de clique devolve `seguir=False` e encerra a
      Fada (`fada.py:561`).
    - [x] (`c0d69a8`) Uma vítima fora do painel gasta 0,33 s por volta antes da
      seguinte (`fada.py:557`).
    - [x] (`3a37efe`, decisão do usuário: fora de batalha, o crítico primeiro) A auto-cura fura a fila com `vida <= pedir` e fica até 20 s sem
      olhar se apareceu um crítico (`fada.py:377`, `:731`).
    - [ ] `_curar` fica até 20 s numa vítima sem reler a fila
      (`fada.py:674`).
    - [ ] Pedido de cura sem validade: uma vítima morta ou desconectada
      prende a Fada fora do descanso (`mural.py`).
    - [ ] A histerese de mana segura a cura mesmo com um crítico na fila
      (`fada.py:511`).
    - [ ] Reviver: a 2ª tentativa nasce com cerca de 2 s de janela, e não
      há checagem de alcance (`fada_reviver.py:195`).
    - [ ] **Padrão do Raaski, precisa de medição ao vivo antes:**
      - ler a vida e o id dos colegas pela lista de entidades (a sonda de
        15/11 mostrou nome, id e `hp_pct` de cada jogador perto) em vez do
        mural;
      - escolher o mais ferido e só trocar de alvo se o outro estiver 20
        pontos pior;
      - Skill 1 a cada 200 ms, contra 0,34 s hoje;
      - parar em 97%;
      - teto de 8 s por membro;
      - alcance de 59 m;
      - selecionar por id pelo ClientGate em vez de clicar no retrato.
    - [x] Membro longe demais não é clicado (16/11; o log da B mostrou 6 laços
      de 3 cliques em 22 s na WizzOfBlazes5 a mais de 47 u). Validar pela
      linha "longe demais para curar" e pelo sumiço do "caí em OUTRO alvo"
      com o id lido de outro membro. Porquê em `docs/decisoes/fada.md`.
      **Validação 1 (16/11, 13:13:40 a 13:59:26, depois da reabertura com o
      cdb5d83):** na conta12, 0 membros pulados por estarem longe e 0
      "caí em OUTRO alvo" (eram 36 em 15/11), com 3 curas iniciadas. Período
      calmo, sem nenhum membro longe: prova só que nada regrediu. Medir de
      novo num período com APP se afastando.
    - Lado da vítima (`bot/app/cura.py` é da B, só registro): o pedido só
      sai depois da macro e da caminhada, e quem foi de poção não volta à
      Fada nos 15 s de espera.

17. **BC do Bob (conta18, "Ir direto ao boss") presa em F1+TAB depois do
    boss** (Sessão C, 15/11/2026, por ordem da A; `bot/bc/*` com a C nesta
    tarefa).
    - [x] **Causa** (log de 12 a 15/11): 7 runs presas de 30 a 33 min. Em 5
      delas o boss estava cego (sem struct do alvo), e a morte da fase 2 não
      era lida. As outras 2 entradas já tinham sido corrigidas em 13/11.
      Detalhe em `docs/decisoes/combate.md`, "Boss cego morto".
    - [x] **Correção:** fase 2 confirmada mais 20 TAB sem o boss = boss morto,
      com pacote e saída, ignorando os Gun Witch (regra do usuário).
    - [ ] **Validar no PC do Bob** depois da atualização: a linha "BOSS MORTO
      (cego)" seguida de "vitória com prova" e da saída da cave, e nenhuma
      "luta do boss não fechou" com "GUARDA DO BOSS CEGA". Reabrir o bot
      AQUI não valida nada: o defeito só aparece na máquina dele.

## 4. Estado da máquina ao fim da sessão

- Bot rodando desta pasta (`blazesbot.web_app --iniciar`), reaberto várias vezes
  pela sonda `reabrir`. O usuário também roda um `.exe` de teste em
  `D:\\Versoes do Bot\\BlazesBot-VersaoTesteOnline` (código mais antigo, logs
  próprios): conferir qual está no ar antes de reabrir.
- `data/config.json`: conta01 com `reset_nick` Igni002 e conta02 com Igni001
  (TROCADOS de propósito; os originais eram Igni001 e Igni002). Cópia de antes
  em `data/config.json.antes-da-troca-de-reseter`. O usuário alterna a conta01
  entre BC e HH pela interface.
- Há outra sessão commitando no mesmo repositório: usar sempre pathspec.
- `skill-observations/log.md` tem as observações 9 e 10 desta sessão, não commitadas.

## 5. Ferramentas criadas (live-game-test)

`rodar.ps1 <saida> <teto> <comando...>`:
- `gate --blocos` | `gate <conta> [--remover]`: mede o ClientGate.
- `comando <conta> <passos.json> [--sem-pausa]`: passos `npc`, `ghttp`, `lua`,
  `valor`, `despejo` (retorno inteiro de expressão Lua, por arquivo), `espera`.
- `alcance <conta> <NPC> <ghttp|-> [--interact nunca|uma|sempre]`: de que
  distância o comando de um NPC funciona. Interact repetido SEGURA o personagem.
- `vazamento <conta> <passos.json>`: memória privada e nº de temporizadores do
  cliente depois de cada passo (`["ghttp", TEXTO, N]` manda N pedidos).
- `reabrir`, `estado`, `disputas` (já existiam).

## 6. Onde está o resto

- `docs/LUA-DO-CLIENTE.md`: as 1.045 funções `ui*`, retornos medidos, receitas
  de venda/compra/loja, o erro das poções.
- `docs/decisoes/hh.md` (fim do arquivo): cadência passo a passo, vazamento,
  Purple, diferença entre contas.
- `docs/decisoes/cliques-e-resolucao.md` (fim): precisões, vendedores, alcance
  do altar.
- `docs/decisoes/client-gate-analisar.md`: auditoria do gate e saída por comando.
- `docs/PONTEIROS.md` seção 5: assinaturas e layout do bloco do gate.
- `docs/REGRAS-DO-JOGO.md`: saída por comando, loja pela interface.
- Scripts da interface do jogo (bytecode Lua 5.0) e `evp_tool.py`:
  `D:\\Versoes do Bot\\TalismanOnline-scripts`.
- Scratchpad da sessão (scripts de análise de dump, patches aplicados, json de
  teste): `C:\\Users\\bruno\\AppData\\Local\\Temp\\claude\\50b593d25c599d98\\a31d7dfd-f9ef-4e50-96df-29278eb5baa0\\scratchpad\\gate`
  e `...\\scratchpad\\teste_gate`. É temporário: o que importa já está nos docs.

## 7. Fatos medidos que não podem ser esquecidos

- `RequestLeaveEctype:cave?id=N` tira da cave de qualquer ponto, inclusive em batalha.
- O comando do altar da BC só funciona da frente (até ~16 u); de trás, a 15 u,
  não; sozinho, sem interact, não é confiável.
- `ctx.tick(0)` dorme 10 ms (piso do `jitter`); `espera.ate` não pergunta mais
  rápido que 10 ms.
- O Lua do jogo é 5.0, tem `io.open` e `gcinfo()`.
- `uiBusinessGetCanSaleItems` lista tudo que o NPC aceita, inclusive poção: a
  venda tem de seguir `sell_start_slot` (uma pilha de poções da conta02 foi
  vendida num teste e recomprada).
- Código por heredoc de shell e `sed -i` quebram arquivos deste repositório
  (aspas, CRLF): script gravado em arquivo, lendo e gravando em bytes.
