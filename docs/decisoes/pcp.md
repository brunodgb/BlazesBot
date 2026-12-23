# PCP (Purple Cloud Palace) — decisões do ecossistema

> Criado em 15/10/2026. Reúne as DECISÕES DO USUÁRIO desta data e o porquê. A
> pesquisa que as sustenta (rotina do RaaskiBot, dados, domínio) está em
> `D:\Versoes do Bot\RaaskiBot\Descobertas\porte_blazesbot\pcp\` e, resumida, em
> `docs/decisoes/pcp-raaskibot-reverso.md` (a engenharia reversa de 07/10) e
> `docs/PCP.md` (o mapa de arquivos do esqueleto). **Onde divergirem, este
> arquivo vence** — em especial: o `pcp-raaskibot-reverso.md` diz coleira de
> raio 5 (errado: é 4) e fase 2 de 50 s (a decisão é 80).
>
> Nada do domínio foi medido ao vivo: todo número vem de engenharia reversa
> estática do `RaaskiBot.exe`. Ele entra como valor INICIAL, e a medição ao
> vivo o troca em `mapa_pcp.py`.

## As decisões (15/10/2026)

1. **PCP é ecossistema IRMÃO de `bc/` e `hh/`**, com a mesma forma
   (`RotinaDeCave`, supervisor, editor de conta). Do RaaskiBot vem só a LÓGICA
   (estágios, tetos, abortos, ordem), reescrita com as peças do BlazesBot — não
   é cópia do desenho dele. Usa o que já existe (teclas globais, atalhos,
   poções, Fada, time, mural, morte/reviver, venda/correio, configurações de
   conta): **nada de recadastrar**. Opção nova só quando não há equivalente, e o
   código/doc diz por quê.
   *Porquê:* a base é viva e a duplicação é inaceitável (CLAUDE.md, "Reuso e
   promoção"); o usuário já cadastrou tudo isso uma vez.
2. **Time de 5 contas, líder tanker.** A lista de membros reaproveita o time que
   já existe (`time_logins`), sem lista nova. *Porquê:* é o que os perfis reais
   do Raaski fazem (líder + 4 membros) e respeita "zero recadastro".
3. **A Fada é conta separada que segue o time e só cura**, reaproveitando a Fada
   do BlazesBot (equivalente ao "Fairy Heal Only" do Raaski). *Porquê:* já
   funciona na HH; evita reinventar cura.
4. **TUDO na primeira entrega:** ciclo básico + dado/abandono + Golden + correio
   + Teleport Stone + pacote de Courage. *Porquê:* decisão do usuário; vence a
   recomendação do plano de adiar os extras. Cada extra continua pedindo a
   própria medição ao vivo.
5. **Coleira PRÓPRIA do PCP** (`bot/pcp/`), raio **4** como no Raaski, podendo
   andar de volta em batalha DENTRO do PCP. **Não se altera**
   `core/coleira_do_ponto.py`, `ANDAR_SO_FORA_DE_BATALHA` nem o executor do
   APP. *Porquê (palavras do usuário):* "como PCP é uma cave bem forte e
   específica, melhor ter uma regra própria e seguir a do Raaski, que já está
   testada e funcionando, sem encostar na regra do APP".
6. **Números do RaaskiBot** (coordenadas, tetos, segundos de fase) entram como
   valores INICIAIS, documentados "do RaaskiBot, a medir no 6400", cada um num
   lugar só (`mapa_pcp.py`). **Fase 2 começa em 80 s**, configurável (o padrão
   da tela do Raaski é 50; 6 dos 7 perfis reais usam 80). **Coral Goblin é
   sub-boss** (alvo único com `MorteDoAlvo`; o TAB das fases o ignora no Raaski).
   **Poção de mana em batalha fica só no bloco do PCP** (o BlazesBot não tem
   tecla/limiar de MP e criar um global afetaria BC/HH).

## O que a pesquisa corrigiu nos documentos antigos

| afirmação antiga | fato (RE do Raaski, 15/10/2026) |
|---|---|
| coleira de raio 5 | raio **4**; a "5" é `maxMortes` do ClearSpecterServants (e `5 s` do WrapUpFight) |
| `cronometro` é o relógio | `core/cronometro` é TELEMETRIA e exige nome; o relógio é `time.time()` |
| "fase 2 do boss = transformação" | não há transformação do Ye Chun; "fase 1/2" são duas LIMPEZAS de mobs antes dos bosses |
| fase 2 = 50 s | 50 é o padrão da tela; os perfis reais usam 80 |
| stagger `(idx % 6) * 40 ms` | é `hash(nome) % 6 * 40 ms`; não portado (vale a ordem do time) |
| `roles.py`/`bosses.py`/`limpeza.py`/`waypoints.json`/`CAVE_PCP`/`pcp_farm` | não existem ainda; `docs/PCP.md` os marca |
| `docs/PCP.md` não é versionado | é versionado |

## Números iniciais (todos em `mapa_pcp.py`, "a medir no 6400")

- Fases: 1 = centro (325,-49), 90 s; 2 = centro (277,-28), 80 s; coleira raio 4.
- Arena dos bosses (259,-12); chegada ao entrar (351,-60); "dentro da cave" =
  x [123,372] e y [-96,78]; Cloud Island = x [-829,-29] e y [590,1220].
- Entrada (-715,691); intermediário (-225,1017); saída (-719,685).
- Tetos por estágio (s): travel 600, entrance 300, gathering 1800, team 600,
  entering 600, clearing 180, coral 600, yechun 1200, exit 300, mail 900,
  waiting-relog 900; fase = segundos + 120. Boss: 15 min, 3 tentativas.
- Morto: aborta a run com 90 s dentro / 20 s fora; parado 120 s; caixa de
  confirmação presa 58 s (a queda é do `watchdog.avaliar_saude`, não daqui).

**Teto é aviso/saída, nunca espera fixa** (regra do projeto): o teto de estágio
vira vigia do laço, e toda espera do Raaski (`Sleep 2000`, 300 ms, 5000 ms) vira
pergunta com teto.

## O que NÃO foi portado do Raaski, e por quê

Escrita de posição de monstro para loot (`write_position` é PROIBIDO); esperas
fixas; cursor físico/hide-show por PostMessage de janela; templates
`Dead Target.bmp`/`Target Full Hp.bmp` (usa `MorteDoAlvo`/`TargetHybrid`, memória
primeiro); época atômica e mapa nome→época (usa mural/`TeamService`); stagger
por hash; scripts de rota `scripts/*.json` (só coordenadas candidatas).

## O que medir ao vivo (nada disto está feito)

Posições dos spots e da arena; prova de "dentro do PCP" por memória; nomes
devolvidos pela memória (Coral Goblin, Ye Chun, Specter Servant); o NPC e seus
links; tempo real para zerar mobs na fase 2 (80 x 50); se a coleira de raio 4 em
batalha se sustenta no 6400; tempo típico de uma run; limite diário de entradas
("maximum amount limit"); tecla de mana/Return Charm; os 2 pontos de clique do
Golden. Roteiro estilo `live-login-test`, uma conta só.

## Registro e despacho (F2 e F3, 15/10/2026)

- **Quarta função, exclusiva.** `Account.pcp_farm`; `definir_funcao_da_conta`,
  `normalizar_funcoes_exclusivas`, `funcao_ativa_da_conta` e `cave_ligada` conhecem
  o PCP. Precedência única, app > hh > pcp > bc (despacho e normalização
  iguais). Nenhum config antigo traz `pcp_farm`, então nada mudou para BC/HH.
  A exclusividade PCP x BC/HH/APP segue sendo recomendação do plano, não decisão
  confirmada pelo usuário.
- **`PCPConfig` só tem o que não tem equivalente:** tetos das fases (90/80 s,
  dono do número; `mapa_pcp.TEMPO_LIMPEZA_*` lê dali), Courage, Teleport Stone,
  Golden, listas de dado/abandono (vazias: os padrões do Raaski são nomes de imagem
  DELE, o mapeamento para `data/templates/` é da etapa do dado), correio e a poção
  de mana em batalha (decisão 6: fica só aqui). `montar_ao_reviver` NÃO entrou: o
  reviver do BlazesBot já trata a montaria.
- **Combate usa os números do BC.** `AccountSettings.cave("pcp")` cai no BC (o
  comportamento de nome desconhecido, agora documentado): intervalo entre skills,
  mana do AoE, prazo da luta e skill de velocidade são do JOGO, e um segundo
  lugar para editá-los reabre o defeito de 03/09/2026 (tela grava um bloco, motor
  lê outro). Se o PCP precisar de número próprio, vira campo em `PCPConfig` e
  `cave()` passa a devolvê-lo.
- **Despacho** em `AccountSupervisor._operate`, depois da HH e antes da BC, com o
  portão de memória legível (`espera.ate`, pergunta em vez de `tick(2.5)` cego) e o
  PCP no veto da cave (`BotContext`). O resumo do gerente publica `funcao` por
  `cave_ligada`.
- **Ponte web magra.** `web_pcp.ler/gravar` (limites no servidor; chave ausente
  mantém o atual; item no dado vence o abandono). `web_app.py` ficou a 1 linha da
  catraca (1762 de 1763): a aba Vue (F4) NÃO pode somar linha ali sem extrair antes.
- **Não feito aqui (F4):** aba Vue, `locales/traducoes.json`, `npm run build`;
  o seletor de função da tela ainda não oferece "pcp".

## Entrada, saída e viagem (F6, 15/10/2026)

`bot/pcp/entrada.py` (`EntradaDoPCP`, herda de `UIDoJogo` como a `EntradaDaHH`).
Nada de máquina nova: painel de arredores, `falar_com_npc`, `clicar_link`,
`esperar_a_chegada`. A prova de "dentro" e de "fora" é a COORDENADA (caixas de
`mapa_pcp`, candidatas do Raaski); `Memory.location()` não tem catálogo do PCP
e o campo de nome tem falha medida de ficar preso, então fica como reserva para
quando o 6400 for medido.

- **Viagem**: 4 pernas (`PERNAS_DA_VIAGEM`: Panda MDV, depois três Flying
  Administrator), cada uma = achar o NPC no painel, o pathfinding do jogo
  caminha, falar, clicar o link, esperar a posição SALTAR (`SALTO_DE_TROCA_DE_MAPA`).
  Sempre recomeça da primeira perna (sem catálogo de lugares não se sabe em qual
  a conta está), como o `TravelRoute` do Raaski. Interruptor `VIAGEM_PELAS_PERNAS`.
- **Entrada**: anda ao ponto (-715, 691) (pelo ponto intermediário se perto dele),
  para NO ponto (`encostar_no_ponto`), clique direito + link, e quem confirma é a
  posição dentro da caixa. Teto: o do estágio `entering` (aviso, não gasto fixo).
- **Saída**: anda à chegada (351, -60), fala, link, e só conta como fora com
  LEITURA fora da caixa ("não sei" não é fora). Teto: o do estágio `exit`.
  `fechar_run(ok=True)` agora vem DEPOIS de sair.
- **Recusas**: sem o PNG do link o passo recusa e loga o nome uma vez; três
  falhas mecânicas seguidas falham o estado (RECUPERAR).

**Templates que o usuário recorta** (em `data/templates/entrada/`, fora do git;
só o texto do link, sem nada que mude, regra do `LEIA-ME.txt`): `link_enter_pcp.png`
("to enter the cave"), `link_leave_pcp.png` ("to leave PCP"),
`link_viagem_mdv.png` ("to go to MDV"), `link_viagem_peace_island.png`
("to swim to Peace Island"), `link_viagem_south_rock.png` ("to fly to South
Rock"), `link_viagem_cloud_island.png` ("to fly to Cloud Island"). Como capturar:
abrir o diálogo do NPC no jogo, print da janela, recortar só a linha do link.

**A medir ao vivo** (nada disto foi visto no 6400): os nomes dos NPCs no painel
de arredores; o ponto exato de conversa DENTRO (usei a chegada (351, -60)); se o
clique padrão de NPC (`_ponto_padrao_do_npc`) acerta o Soul of Flood Dragon ou
se precisa de `coords` próprio como a HH (`hh_exit_npc`); o salto de 50 como
prova de troca de mapa; as caixas "dentro" e "Cloud Island".

## Time de 5, Fada separada e prontidão (F7, 15/10/2026)

Código: `bot/pcp/equipe.py` (papéis e protocolo), `bot/pcp/fada.py`
(`FadaDoPCP`), `bot/fada_que_segue.py` (núcleo promovido da HH). Decisões 2 e 3
do usuário: 5 contas, líder tanker, Fada em conta separada, lista de membros
vinda do time que já existe.

- **Quem é quem (sem recadastrar):** líder = conta `pcp_farm` com
  `app.time_logins` que NÃO está na lista de outra; membro = listada com
  `pcp_farm`; Fada = listada, sem `pcp_farm`, com `app.fada`. Conta sem lista e
  fora de qualquer lista roda SOLO, como antes. A lista se edita na aba APP do
  líder, e `web_app._candidatas_do_time` passa a oferecer contas de PCP quando o
  líder é de PCP (para o líder do APP, conta de PCP segue "farmando a cave").
- **Por que o líder é o tanker:** o usuário disse que o líder é o tanker; o
  código não confere a classe. Quem lidera é quem tem a lista, e é ele quem o
  usuário escolhe como tanker ao montar o time.
- **Prontidão pelo mural, não por época atômica:** o líder abre uma ÉPOCA (inteiro
  novo) ao reunir; o membro adota (só se o time ainda não foi liberado: quem chega
  atrasado espera a próxima) e diz `pcp_pronto = <rótulo>`; o líder espera todos
  e libera o rótulo (`pcp_liberados`). Rótulos do Raaski: "At Cave Entrance",
  "Team Invite", "All in cave". Tetos: gathering 1800 s, team 600 s (`mapa_pcp`,
  "a medir"); "All in cave" usa `TIMEOUT_SINCRONIZACAO` (180 s) e SEGUE sem os
  ausentes (o "Gave up waiting ... moving on without them" do Raaski).
- **Abortos:** "team" = a época do líder mudou/zerou enquanto o membro (ou a
  Fada) corria; "leader gone" = o estado do líder sumiu do mural (30 s sem
  publicar). Valem de REUNIR até LOOT; em SAIR/MANUTENCAO o líder pode já ter
  seguido sem que seja aborto. Aborto do líder (RECUPERAR) zera a época, e isso
  derruba os membros com "team". O membro não readota a época que já correu.
- **Convite com a peça do APP:** `time_do_app.montar_o_time` (líder) e
  `aceitador_do_seguidor` (membro), por um adaptador que responde o que elas
  perguntam ao supervisor. `montar_o_time` ganhou `definir_pick_mode`; o PCP passa
  `False` (o saque é por dado/Golden e o "Free" do APP o desfaria). Cada run
  começa SEM time (`sair_do_time` no PREPARAR, como o Raaski), e o líder convida
  de novo na reunião.
- **A Fada:** viaja à entrada, entra na prontidão como convocada (o líder a
  espera em "At Cave Entrance" e a convida junto), espera o líder DENTRO (não
  entra antes: a instância é dele) e entra; depois segue (tecla `follow`) e cura
  (`FadaDoTime._uma_volta`, a mesma peça da HH). A fila de cura dela é filtrada
  pela equipe (`supervisor._membros_do_time`). `_voltar_ao_ponto` fica desligado
  para ela (segue o líder; voltar ao ponto brigaria com o follow). A Fada da HH
  não desliga isso -- não foi mexido ali, mas vale conferir ao vivo.
- **Promoção (regra de reuso):** `FadaQueSegue` e `selecionador_do_lider` saíram de
  `hh/fada.py`/`supervisor` para `bot/fada_que_segue.py` (destino pelos imports:
  só `bot/context`). Dependência cruzada documentada no módulo: mexer ali mexe na
  HH e no PCP. Os tempos movidos mantêm o valor original no ponto de restauração.
- **O que NÃO foi feito (e por quê):** o stagger de entrada do Raaski (hash do
  nome) não foi portado -- todos entram ao mesmo tempo depois do "Team Invite"
  (a Fada, depois do líder); se o servidor rejeitar entradas simultâneas, o
  remédio é o líder entrar primeiro. A distância membro-líder < 10 do
  "GetReady(PCP)" também não: a prontidão é "cheguei ao ponto do NPC"
  (`ir_ate_a_entrada` confirmou). O líder não espera os membros ficarem DENTRO
  além do "All in cave" (180 s e segue).

## Limpezas 1 e 2 e ClearSpecterServants (E6, 22/10/2026)

- **A ordem é a do Raaski, que o esqueleto tinha trocado:** fase 1, fase 2,
  servos no centro da fase 2, Coral Goblin, servos na arena, Ye Chun (RE
  `FUN_0041cea8`, 0x0041D297-0x0041D4BE). O esqueleto varria servos ENTRE as fases.
- **A fase sai SÓ por tempo** (`fase1/2_segundos` de `PCPConfig`, 90 e 80 s). Não
  usa `atacar_ate_sair_de_combate`: ele termina quando a flag desliga e não tem
  onde pendurar a coleira; com o bando em cima a flag nem desliga. O laço
  (`CombatePCP._lutar`) compõe as peças do motor: `_alvo_morreu` (HP da struct) ->
  `_trocar_de_alvo`; `AlvoParado` (5 s sem perder vida) -> F1+TAB, que é o
  "Target Full Hp.bmp por 3 s" do Raaski traduzido pela memória; sem alvo, um TAB
  a cada 3 s (o "re-TAB periódico"); golpe com AoE (o bando vem junto).
- **A coleira volta em batalha, esperando chegar sem atacar** (como o perímetro do
  APP, `esperar_chegar` pergunta a distância e repete o clique perdido, teto
  `volta_ao_ponto.SEGUNDOS_PARA_CHEGAR`). O Raaski clica e segue atacando; qual dos
  dois cabe ao 6400 é medição (pergunta ao usuário no TAREFAS).
- **Caminhada ao centro** com `Navigator.goto(usar_mapa=False)`, teto `FOLGA_DA_FASE`
  (120 s do Raaski), ANTES de desmontar; o relógio da fase só começa depois de
  chegar. Em batalha a coleira NÃO usa o `goto` (o portão da montaria insiste sem
  teto): só o clique no minimapa.
- **Fim de fase:** wrap-up de `WRAP_UP_FIGHT_S` (5 s) SEM parar de bater, e a
  barreira do rótulo da fase (`GetReady(rótulo, 180)`), só entre os membros.
- **ClearSpecterServants pela memória:** `entidades_vivas()` diz se há servo
  (`Specter Servant`, hp>0); nenhum -> acabou, e o log lista os nomes vistos (nome
  de entidade às vezes lê lixo; é o dado para medir). Há: F1+TAB e TAB por até 3 s
  até a mira ser um servo; luta até 60 s; a morte conta; no máximo 5 mortes e o
  teto 'clearing' (180 s). Sem alvo ou mira trocada -> reescaneia.
- **Poção de mana em batalha**, só no bloco do PCP (`tecla_pocao_de_mana`,
  `mana_em_batalha_pct`): aperta na manutenção de 1 s, como a poção de batalha de
  vida do motor. Classe sem MP não usa.
- **Morte na limpeza** vira `_falhar` -> RECUPERAR (como a HH). O `_do_recuperar` do
  PCP ainda é esqueleto: reviver na cave e voltar ao spot (o `ReviveInCave` do
  Raaski) fica para a etapa de bosses/morte.
- **Fora desta etapa:** loot depois de cada fase (dado), Coral Goblin e Ye Chun,
  manutenção. O `RollLootPcp` após as fases só vale com o líder SEM golden.

## Bosses, vigia e morte (E7, 22/10/2026)

- **Boss pelo laço das fases, não pelo `lutar_contra_um_boss`.** O laço do motor sai
  pela flag de combate e não tem ponto para pendurar o `_guard`; numa luta de 15 min o
  líder pararia de publicar no mural e o membro abortaria com "leader gone" (o mesmo
  defeito da E5). `CombatePCP.matar_o_boss` acha o boss (`_mirar_em(nome)`, F1+TAB e
  TAB por 3 s), luta com `_lutar(ao_morrer_o_alvo=True)` (coleira na arena, AoE, poção,
  pulso) e confere a morte pela memória. **KillCaveBoss do Raaski:** 3 buscas sem achar
  = "assuming it's already down" -- aqui só se a memória TAMBÉM não o lista vivo; passar
  do prazo de 15 min = "Gave up ... moving on" (segue, não aborta). Quem aborta um
  estágio parado é o teto de estágio, na vigia: `coral` 600 s (menor que os 15 min, como
  no Raaski) e `yechun` 1200 s.
- **Barreira antes de cada boss** (`Sincronia.barreira(nome, so_membros=True)`): chegar
  juntos à arena, o `sync` do estágio `coral`/`yechun` do Raaski. A Fada só segue.
- **Break Soul só no Ye Chun**, a cada 60 s (`SEGUNDOS_ENTRE_BREAK_SOUL`; no Raaski é o
  contador > 59 s), na tecla de cave que já existe (`keys.break_soul`). NÃO foi pela
  bandeira `_na_segunda_fase_do_boss` do motor: ela entra em `_alvo_morreu`
  (`segunda_fase=`) e mudaria o veredito de morte. A skill em recarga recusa o que sair
  antes da hora; `USAR_BREAK_SOUL_SO_NA_FASE_2` continua tirando a tecla da rotação.
- **A vigia é COOPERATIVA, não thread** (`bot/pcp/vigia.py`): uma thread não consegue
  interromper a da rotina sem mexer no `ctx.tick` de todo o bot. O `_guard` a pergunta
  a cada volta e as lutas o chamam a cada segundo; ela responde no máximo 1x por segundo.
  Teto: trecho que não chame `_guard` só é visto na volta seguinte. As três regras são as
  do Raaski: `stage [x] over Ns` (fase = segundos + 120 s de folga + 5 s de wrap-up que o
  Raaski não contava), `dead for Ns` (90 s dentro, 20 s fora; "fora" só quando a posição
  PROVA Cloud Island) e `stuck for 120s`. **"Parado" é a posição**: o BlazesBot não tem o
  `action != 1` do Raaski. O travado não vale em batalha, em barreira de equipe, na
  entrada/saída nem fora da cave. O que NÃO é dela: `disconnect` (watchdog/relogin),
  "team"/"leader gone" (`Sincronia.vigiar`).
- **Morte pelo `bot/morte.py`** (`bot/pcp/reviver.py` monta o `CicloDaMorte` com as peças
  da cave): avisa o mural, espera a Fada (a mesma `FadaQueSegue`/`FadaDoTime` da HH atende
  a fila, filtrada pela equipe; só vale com ela de pé E o morto dentro da cave, senão os
  60 s de espera passam dos 20 s de "morto fora"), aceita o convite, ou se revive (Jackstraw
  antes do Ok comum, a ordem do usuário), confirma pela vida. Sem sentar nem voltar ao ponto
  no ciclo: a cura é `curar_ao_entrar` e o Navigator monta e anda de volta quando a luta
  recomeça (o "montar ao reviver"; nenhum campo novo em `PCPConfig`). Buffs: `apply_buffs`
  ao entrar (`PREPARAR_DENTRO`, depois da barreira "All in cave") e depois de reviver. O
  relógio do estágio anda o tempo gasto revivendo; o mural segue batendo (`Sincronia
  ._batendo`) durante a espera.
- **Morrer no meio da luta revive e CONTINUA** (Raaski: `ReviveInCave` dentro de
  `KillPhaseAt`/`KillCaveBoss`/`ClearSpecterServants`) com o tempo que sobrou, no máximo
  3 vezes por etapa; interruptor `REVIVAR_E_CONTINUAR_NA_CAVE`. Confirmado pelo usuário em
  26/10/2026. Revive FORA da cave (caixa de `mapa_pcp`) = run perdida.
- **RECUPERAR = o `RecoverPcp`**: derruba a equipe já (aborto do líder zera a época),
  revive se morto, fecha a run com o motivo e ressitua; o SITUAR de quem está dentro manda
  SAIR (o `ExitCave`). Morto não fala com o NPC. Reviver que não pega em 3 tentativas
  DESLIGA a função (`_desligar_a_funcao`, promovida da largada fora da rota).
- **Estatísticas:** `fechar_run(ok, motivo)` grava `falhas_por_motivo` no dia
  (`estagio:coral`, `morto`, `parado`, `equipe`, `morte`). Só o PCP passa motivo. A aba
  não mostra ainda: `web_app.py` está no limite da catraca.
- **Sem freio por N mortes** (`MORTES_SEGUIDAS_PARA_PARAR = 99`): o APP para a conta com 3
  mortes em 2 h; o usuário confirmou em 26/10/2026 que o PCP NÃO tem esse freio.
- **Promoções (regra de reuso):** o convite da Fada saiu do supervisor para
  `core/caixas_do_reviver.ok_do_convite_da_fada` (imports só de `core/`); o desfecho
  "desligar a função" saiu da largada para `RotinaDeCave._desligar_a_funcao`.
  `bot/pcp` entrou nos NAMESPACES do `test_quality_gates_python` (passou de 7 módulos de
  assuntos diferentes, como `bc/` e `hh/`).
- **Fora desta etapa:** loot por dado/abandono (a janela de itens do Deletar, 3ª lista) e o
  pacote de Courage (`usar_pacote_de_coragem`, clique direito quando marcada), correio e
  manutenção.

## Manutenção de entrada e pacote de Courage (E8, 22/10/2026)

- **Onde:** `PCPRoutine._manutencao_de_entrada`, dentro de `_do_preparar_dentro`, DEPOIS da
  barreira "All in cave". A ordem é a da HH: curar (`curar_ao_entrar`), buffs, pet
  (`ensure_pet` só com `pet.summon_on_login`), comida (`feed_pet`: o `PetFeeder` decide pela
  grade, então chamar sem vencer não faz nada) e, por último, o pacote. Nada novo no
  `PCPConfig`: tecla e limiar são os que a conta já tem. O Raaski faz pet, pacote e comida
  no estágio `travel` (fora); aqui vão para dentro porque a entrada da cave é calma e o PCP
  luta a pé de qualquer forma, como a HH.
- **Tudo sob `_mural_batendo()`** (o `Sincronia._batendo` quando há equipe): a cura leva até
  120 s e a invocação do pet até 10 s sem passar pelo `_guard`, o defeito do "leader gone"
  que a E5 e a E7 já tinham corrigido. Ao acabar, `vigia.zerar()`: minutos parado na
  entrada não são "travado".
- **Pacote de Courage é OPCIONAL** (`PCPConfig.usar_pacote_de_coragem`, decisão do usuário):
  marcada, sempre que houver pacote na bolsa o bot o usa com clique DIREITO postado (o
  cursor físico não se mexe); desmarcada, ele só fica na bolsa. O PCP o usa na entrada e,
  desde 26/10/2026, TAMBÉM depois de cada dado que rolou item e no fim da run (ver
  "Respostas do usuário" abaixo).
  Pegar ou não o pacote no dado é OUTRA escolha (Dado/Abandonar do item na lista de loot, E9).
  Só abre com o personagem a pé (`_preparar_para_agir`); se não desmonta, não clica (montado
  o jogo ignora o item, e clique perdido na bolsa pode virar caminhada).
- **Promoção por reuso:** o gesto do BC (`_usar_package_courage`, 220 linhas) subiu para
  `bot/pacote_de_coragem.usar_os_pacotes_de_coragem`; o BC segue chamando sem condição (não
  há caixa no BC). Mesmos números medidos, mesmas três travas (bolsa por memória, posição a
  cada clique, progresso por rodada), mesmas mensagens de log. Destino `bot/` e não `core/`
  por causa do import: fala com o `BotContext`.
- **Contador COMUM** (`stats_diarias.registrar_pacotes`, cartão "Pacotes de Courage hoje" na
  aba Estatísticas): conta os pacotes que SUMIRAM da bolsa (contagem da 1ª rodada menos a
  última válida), não os cliques. É um piso: o que ainda estava lá quando uma trava parou o
  passo não entra. Vale para BC e PCP.
- **Poções (conferido contra o print `pcp_potions.png`):** o Raaski tem "HP 30% / MP 30%" de
  batalha. O HP já é coberto pelo motor (`maintain(em_luta=True)`, `potions.battle_hp_pct`,
  global, padrão 15 por decisão do usuário de 19/08/2026); o MP é o bloco do PCP
  (`mana_em_batalha_pct`, padrão 30). O campo de HP próprio do PCP NÃO existia aqui e entrou
  em 26/10/2026 (`hp_batalha_pct`, ver "Respostas do usuário").
- **Fora desta etapa:** loot por dado/abandono (E9), correio (última etapa) e a manutenção de
  venda/descarte, que o PCP ainda não tem: o que fazer com a bolsa cheia fica para a etapa do
  dado e do correio (confirmado pelo usuário em 26/10/2026: sem venda no PCP).

## Saque Golden: o líder põe o time em Golden (E9, 25/10/2026, PENDENTE DE MEDIÇÃO)

- **O que faz:** no estado `CONFIGURAR_SAQUE`, o LÍDER com `PCPConfig.distribuicao_dourada`
  marcada escolhe "Golden" no submenu "Pick Mode:" do menu do personagem
  (`loot.ligar_a_distribuicao_dourada`). Publica `Sincronia.golden`, e com ele verdadeiro os
  membros pulam as rodadas de dado das fases. Conta solo e membro não mexem no modo.
- **Reuso, não cópia:** a mecânica é a do "Free" do APP (`bot/pick_mode.pick_mode_free`, promovido de `time_do_app`:
  hover em "Pick Mode:", prova pela região do submenu, clique). Ela ganhou `deslocamento` e
  `modo` com os padrões do APP, que não mudou. Dependência cruzada documentada lá.
- **PENDENTE: o ponto do item Golden não foi medido.** `mapa_pcp.DESLOCAMENTO_DO_MODO_DOURADO
  = None` faz a função só avisar no log e devolver falso: o time fica no modo do jogo (Dice) e
  as fases rolam o dado, como antes. Para ligar, medir o deslocamento do item "Golden"
  relativo ao ponto do hover (o "Free", 1º item, fica em `(150, 0)`) com um print do submenu
  aberto.
- **Risco aceito para quando for medido:** `pick_mode_free` devolve verdadeiro logo depois do
  clique, sem conferir que o jogo ficou em Golden. Ponto medido errado = membros pulando o
  dado com o time em outro modo, e loot sem rolar. Conferir no jogo na primeira run.
- **Teste de contrato:** `test_golden_sem_ponto_medido_nao_clica_e_nao_pula_as_fases` (sem
  ponto medido, não clica e devolve falso). O PCP está parado desde então (decisão do
  usuário, 25/10/2026); o que existe foi commitado para não se perder.

## Respostas do usuário às perguntas das E6-E8 (26/10/2026)

FICAM COMO ESTÃO (não são mais perguntas em aberto):

- **Reviver e continuar na cave** (`mapa_pcp.REVIVAR_E_CONTINUAR_NA_CAVE` ligado), como o Raaski.
- **A coleira SÓ ANDA até chegar, sem atacar no caminho** (fase e arena); `COLEIRA_ANDA_EM_BATALHA`
  segue ligado atrás do interruptor, como decidido.
- **Jackstraw segue a ordem global** (Fada > Jackstraw > Ok); a posição de nascimento é conferida
  depois e, se nascer fora, a run se perde.
- **Teto do Coral Goblin: 600 s**, menor que os 15 min do boss, como no Raaski.
- **SEM freio por mortes seguidas no PCP** (`MORTES_SEGUIDAS_PARA_PARAR` continua só informando).
- **Desmontar antes de usar o pacote:** montado o jogo NÃO deixa usar item da bolsa; o PCP
  desmonta (`_preparar_para_agir`) e, se não consegue, não clica.
- **SEM venda no PCP:** o dado e o correio é que resolvem a bolsa.

MUDARAM:

- **HP de batalha PRÓPRIO do PCP:** `PCPConfig.hp_batalha_pct` (padrão 30, como o Raaski; campo
  na aba PCP, 3 idiomas). `Account.limiar_de_hp_em_batalha()` devolve o do PCP para a conta com
  `pcp_farm` e o global `potions.battle_hp_pct` para as demais; o motor (`combate.py`, as duas
  leituras de batalha) e a travessia (`navegacao.py`) perguntam a ele em vez de ler o campo. BC e
  HH não mudam. A Fada do PCP (sem `pcp_farm`) usa o do PCP desde 26/10/2026 (ver "Respostas do usuário, 2ª rodada").
- **Pacote de Courage SEMPRE que houver na bolsa** (com a caixa marcada): `_abrir_pacotes` roda
  na entrada, depois de cada dado que ROLOU item (fase, servos da arena, Ye Chun: sem rolado nada
  pode ter vindo para a bolsa, então nem olha) e no fim da run (`_do_loot`, que cobre a conta solo,
  sem dado). Sem espera cega: sem pacote a rodada custa só a olhada da bolsa (a espera de
  `pacote_de_coragem` é pergunta com teto de 1,5 s). Sob `_mural_batendo()` e `vigia.zerar()`.
  O que o dado der no Ye Chun é aberto no wrap-up, não na run seguinte.

## E11 — correio, a ÚLTIMA etapa (26/10/2026)

- **A lista do correio não se digita mais.** O item marcado Dado na janela de
  itens do PCP (3ª lista do Deletar) ganha um botão de envelope: marcado, vai por
  correio. É um 3º estado POR CONTA, subconjunto do Dado (`PCPConfig.correio_lista`
  guarda os nomes; `mapa_pcp.itens_do_correio` devolve só os que TAMBÉM estão em
  `lista_dado` -- a leitura filtra, então desmarcar o Dado tira o item do correio
  e a escolha antiga não ressuscita sozinha). Dono da gravação: `web_lixo.guardar`
  (4º argumento, `correio`); a aba PCP perdeu a caixa de texto e o formulário não
  carrega mais `correio_lista` (o `web_pcp.gravar` mantém a chave ausente).

- **O ciclo do correio** (`bot/pcp/correio.py`, estado `CORREIO` entre PREPARAR e
  VIAJAR, como o `MailPcp` do Raaski faz no estágio `travel`). Conferido contra a
  descompilação (`MailPcp` 0x004BC17C, `FUN_0045EC40`, no Ghidra do RaaskiBot):
  o mínimo é `itemLimit` ou 1 se o contador de minutos passou de `mailDelay`; vai com a
  Teleport Stone da bolsa (clique direito, a pé, confere se saiu do lugar) ou com o
  Return Charm (30 s de teto para sair do lugar no Raaski); acha o Post Officer mais
  perto, fala "to send some items", abre a janela, anexa pelos ícones da bolsa e volta
  ("Getting back to spot after sending mail"). Aqui: Teleport Stone ou o retorno a
  Stone City que o BC/HH já usam (`JanelaDeVenda.voltar_para_a_cidade`), o Post
  Officer pelo painel de arredores (`EntradaDoPCP.ir_ate_o_link`, extraído de
  `_uma_perna`, que as pernas da viagem também usam) e a volta SEMPRE a Stone City
  (a Teleport Stone cai na Peace Island, de onde a viagem de Cloud Island não parte).
- **O que o Ghidra NÃO deu:** os cliques da janela do correio (aba, campo do
  destinatário, botão que anexa, Enviar) são por imagem/coordenada de tela no
  Raaski e `FUN_0048E440` só acha ícones numa região relativa à janela. Por isso a
  primeira versão é por RECORTE (`data/templates/correio/`, nomes em `mapa_pcp`), com
  o botão de anexar atrás do interruptor `ANEXAR_COM_O_BOTAO_DIREITO` e o limite de
  anexos em `MAXIMO_DE_ANEXOS_POR_CARTA` (chute). O que o código confere sozinho:
  janela abriu, posição não mexeu entre cliques, os itens SAÍRAM da bolsa depois do
  Enviar. Sem confirmação a carta não conta e a visita conta como falha.
- **Cadastro dos recortes** (usuário): `correio/janela_do_correio.png` (título),
  `aba_enviar.png`, `campo_destinatario.png`, `botao_enviar.png`, opcional
  `botao_fechar.png`; `entrada/link_correio.png` ("to send some items") e
  `item/teleport_stone.png` (ícone em cor, só com a caixa da pedra).

## Respostas do usuário, 2ª rodada (26/10/2026)

- **Package of Courage NÃO empilha (fato do usuário):** um pacote por slot. Cada ícone achado
  na bolsa é UM pacote, então `pacote_de_coragem` conta e clica ícone a ícone sem ler
  quantidade, e o contador "Pacotes de Courage hoje" (pacote que SUMIU da bolsa) é exato. Não
  existia código de empilhamento a simplificar; o fato ficou escrito no topo do módulo.
- **Pacote de Courage ABERTO, não enviado:** com `usar_pacote_de_coragem` ligada, o pacote
  (`mapa_pcp.ITEM_PACOTE_DE_COURAGE`, "Package of Courage Badge 5x.png") sai da seleção do
  correio na LEITURA (`itens_do_correio` o descarta mesmo marcado) e a janela de itens mostra o
  envelope dele travado, com a explicação (`btn_lixo_correio_travado`, 3 idiomas; o `itens()` leva
  `correio_indisponivel`). Desligada a caixa, a escolha antiga volta sozinha. *Porquê:* decisão do
  usuário; mandar o pacote é perder o que a caixa promete abrir.
- **Anexar com o CLIQUE ESQUERDO** (`mapa_pcp.ANEXAR_COM_O_BOTAO_DIREITO = False`) até ser conferido no
  jogo. O direito é o "usar" do item e, com a janela do correio fora do foco, cairia como uso; o
  esquerdo é o gesto de arrastar/anexar comum. O interruptor continua: se o jogo só aceitar o direito, vira `True`.
- **A Fada do PCP usa o HP de batalha do PCP (30%), não o global.** Ela não tem `pcp_farm`,
  então `Account.limiar_de_hp_em_batalha()` também olha a marca de execução
  `fada_do_pcp_agora` (atributo posto em execução, NÃO campo: não vai ao JSON; `config.py` está no teto de linhas, por isso é `getattr`), que `pcp/fada.rodar`
  liga ao começar e desliga no `finally`. O valor lido é o `settings.pcp.hp_batalha_pct` da
  PRÓPRIA conta da Fada (a aba PCP dela). Fora do PCP (Fada da HH) nada muda.
- **Rota do correio e da viagem (pesquisa Ghidra do `MailPcp`/`TravelRoute`, 26/10/2026;
  `RaaskiBot/Descobertas/porte_blazesbot/pcp/pcp_correio_rota.md`).** Decisão do usuário: preferir a
  Teleport Stone gravada na cidade/ilha com correio mais PERTO do PCP, mandar, e voltar à entrada
  pelo caminho mais curto; sem pedra (ou pedra falhou), o que o Raaski faz (Return Charm a Stone
  City); Return Charm/Guild Token só como último recurso. O Raaski não grava a cidade da pedra:
  ela é a que o JOGADOR gravou, e a melhor é a Peace Island (Post Officer a ~80 do pouso,
  Flying Administrator a ~84 dele, 2 saltos até Cloud Island).
  1ª parte (viagem): `mapa_pcp.ZONAS_DA_VIAGEM` (Stone City, MDV, Peace Island, South Rock; uma por
  perna) e `perna_da_posicao`; `EntradaDoPCP.viajar_para_cloud_island` PARTE da perna da zona que
  contém a posição (como o `TravelRoute`), em vez de sempre da perna 1. Também recupera de queda
  ou morte no meio da viagem. Interruptor `RETOMAR_A_VIAGEM_PELA_POSICAO`. Coordenadas do Raaski
  (`POST_OFFICERS_INICIAIS`: Stone City (268,-537), MDV (1436,1341), Peace Island (593,1227);
  Flying Administrator da Peace Island (670,1261)) entram como INICIAIS, A MEDIR NO 6400 (cliente
  anterior ao 6400); o bot não anda por elas, usa o painel de arredores.
  2ª parte (correio): `CorreioDoPCP._voltar` NÃO gasta Return Charm/Guild Token se a posição
  pós-correio já é de uma zona da rota ou de Cloud Island (a viagem parte da perna dessa zona);
  só fora da rota volta a Stone City. Com a pedra gravada em Stone City o resultado é o de antes;
  gravada na Peace Island economiza o charm e 2 saltos por visita. A partida (`_partir`) segue:
  Teleport Stone se marcada e na bolsa, senão o retorno a Stone City. O texto do link do Post
  Officer e a janela do correio seguem a medir (ver a validação ao vivo da E11).
  **Não adotado:** o Citymap/Dijkstra do Raaski e o ANDAR de Cloud Island até a Peace Island
  (opção D da pesquisa, 2.524 de polilinha ida e volta, sem medida de velocidade): o painel de
  arredores + o pathfinding do jogo já resolvem a distância curta, e a caminhada só serviria sem
  pedra e sem charm. Perguntas em aberto abaixo, na resposta da sessão.
- **Teleport Stone: recarga de 1 h por conta, plano B Guild Token (26/10/2026, respostas do
  usuário).** (1) A pedra das contas de PCP fica GRAVADA NA PEACE ISLAND: é a configuração
  esperada, e o código não precisa saber a cidade (`_voltar` retoma a viagem pela posição).
  (2) A pedra tem RECARGA DE 1 HORA, individual por conta (`mapa_pcp.RECARGA_DA_TELEPORT_STONE`,
  3600 s, número dito pelo usuário, não medido). `CorreioDoPCP._partir` só usa a pedra se a última
  vez DAQUELA conta foi há 1 h ou mais. O horário vive em `PCPConfig.teleport_stone_usada_em`
  (epoch, `config.json`, gravado por `ctx.config.save()` como a grade da comida do pet), então
  sobrevive a reinício e a relogin; é gravado SÓ depois que a posição saltou
  (`_usar_a_teleport_stone` já confere). Pedra que não saltou não grava e cai no plano B.
  Relógio que voltou não prende a pedra: a falta é limitada à recarga inteira. (3) PLANO B, pedra
  em recarga ou falha: `JanelaDeVenda.voltar_para_a_cidade` (o da BC e da HH, sem recadastrar
  tecla nem item): Guild Token primeiro (de graça), Return Charm só sem o token, até Stone City;
  de lá o Post Officer atende e a viagem é refeita inteira (`_voltar` não gasta mais nada, a
  posição já é da rota). *Porquê:* o usuário quer a pedra de graça sempre que ela está pronta e
  o token antes do charm. *Custo:* a linha nova em `config.py` consumiu a última folga da catraca
  de tamanho (2381 de 2381); o próximo campo ali paga a quebra do arquivo.

## Etapas do plano (resumo)

F0 docs e F1 contrato do esqueleto (feitas em 15/10/2026) → F2 registro de
config (`CAVE_PCP`, `PCPConfig`, `Account.pcp_farm`, exclusividade) → F3
despacho no supervisor/gerente/web_app → F4 aba Vue + i18n + build → F5
medição ao vivo → F6 entrada/saída pelo NPC → F7 time de 5 + Fada → F8 fases +
ClearSpecterServants → F9 bosses + morte/reviver → F10 manutenção → F11 dado/
Golden → F12 correio/Teleport Stone/Courage. Acompanhamento: `TAREFAS.md`,
seção "PCP — ecossistema novo (15/10/2026)".

## Regras do PCP que moram em `docs/INVARIANTES.md` (movidas em 22/10/2026)

> A seção "PCP" de `docs/INVARIANTES.md` guarda as regras de área (fronteira,
> coleira própria, fase por tempo, time de PCP, dependência cruzada). Aqui ficam
> só os porquês medidos.

- **Revisão da E5 (22/10/2026), o que o mural 'esquece' e o que o laço não pega:**
  o mural descarta o estado de quem não publica há 30 s
  (`ESTADO_VALIDO_SEGUNDOS`), e `montar_o_time` BLOQUEIA por ~5 s por convite mais
  a resposta -- com 4 convocados o líder sumia e o membro abortava com 'leader
  gone'. Por isso `Sincronia._batendo` republica em thread só durante o convite.
  O `_guard` do topo da volta (por onde o membro vê o líder abortar) fica FORA do
  try do handler: `RotinaDeCave.run` agora o trata como os `ABORTOS_DE_ESTADO`.
  O PCP NUNCA liga o Pick Mode 'Free': o único caminho que o chamaria é
  `montar_o_time`, e o PCP o chama com `definir_pick_mode=False`. Conta que farma
  BC/HH não é Fada do PCP (o despacho da Fada vem antes do farm).
- **PCP, BC, HH e APP são mutuamente exclusivos por conta** (recomendação do plano, seguindo "mesma forma de BC e HH"; o usuário não disse o contrário, mas não foi confirmado).

## Fechamento do PCP (26/10/2026): o que ficou, o que foi adaptado e o que ficou de fora

**Revisão do ciclo de ponta a ponta.** Os 19 estados de `PCPState` têm `_do_<estado>`
(conferido por código), e o ciclo fecha: SITUAR, PREPARAR, CORREIO, VIAJAR,
REUNIR, CONFIGURAR_SAQUE, ENTRAR, PREPARAR_DENTRO, LIMPEZA_1, LIMPEZA_2,
LIMPAR_SERVOS_1, SUB_BOSS_CORAL_GOBLIN, LIMPAR_SERVOS_2, BOSS_YE_CHUN, WRAP_UP,
LOOT, SAIR, MANUTENCAO e de volta a SITUAR. Todo aborto (falha, equipe, vigia,
morte sem reviver) cai em RECUPERAR, que derruba a equipe, revive, fecha a run com
o motivo e volta a SITUAR; quem acorda dentro da cave sai por SAIR antes de
recomeçar. Os módulos importam, `ruff` limpo, `tests/test_ecossistemas.py` e os
testes do PCP verdes. Nenhum defeito alto novo na revisão.

**Adaptado (e como encaixou nas divisórias do BlazesBot).** O PCP é irmão do BC e da
HH: usa `RotinaDeCave` (laço, abortos, largada), `Navigator` com `mapa_pcp`,
teclas e poções globais, `TeamService`/mural para a equipe, `app.time_logins`
para o time, a Fada de `core` (promovida da HH), o ciclo da morte de `bot/morte.py`
com a Fada e as caixas de `core/caixas_do_reviver`, `MorteDoAlvo`/`TargetHybrid`
para a morte do alvo (memória primeiro), `PetFeeder`, o pacote de Courage
promovido para `bot/pacote_de_coragem.py` (BC e PCP), a janela de itens do
Deletar (3ª lista `pcp`, Dado/Abandonar/Correio por conta), `stats_diarias` e a
aba Estatísticas. Coisas próprias, só porque não havia equivalente: coleira de raio
4 (`pcp/coleira.py`, sem tocar o core nem o APP), vigia de 1 s (`pcp/vigia.py`),
dado por imagem (`pcp/loot.py`), correio (`pcp/correio.py`).

**Não trazido do Raaski, e por quê.** Escrita de posição (`write_position` é
PROIBIDO); esperas cegas (o tempo novo pergunta, com teto); cursor físico;
templates `Dead Target`/`Target Full Hp` (memória primeiro); época atômica e
mapa nome-época (mural); `scripts/*.json` de rota; Pick Mode Free (há item que não
pode vir ao inventário; a distribuição é por dado); venda e descarte próprios
(a bolsa cheia se resolve pelo dado e pelo correio); campo de freio por mortes
seguidas (hoje só o reviver que não pega em 3 tentativas desliga a conta);
leitura de dado pela memória (não há leitor; a imagem é a fonte). Todos os números
do Raaski entram como iniciais "a medir no 6400", cada um num lugar só
(`mapa_pcp.py` / `PCPConfig`).

**Viagem pela memória (27/11/2026).** As quatro pernas foram ao vivo pelo código do
bot (conta02, 22:45-22:51): Panda 56→57, Dolphin Administrator `busline 18`,
Flying Administrator (Peace Island) `busline 1`, (South Rock) `busline 8`, sem
painel nem template. Na perna 2 o comando sozinho não tirou do lugar e o interact
+ comando resolveu. A 1ª rodada dava a chegada em pleno voo (a caixa da zona é
atingida antes de pousar) e a perna seguinte tentava montar no ar (8-9 s por
perna); a chegada passou a ser o pouso medido (93c0c379), AINDA SEM rodada ao vivo
depois da troca. O NPC da perna 2 em MDV é o "Dolphin Administrator", não o
"Flying Administrator" do Raaski. Comandos e pousos: `docs/LUA-DO-CLIENTE.md`.

**Pendências conhecidas.** `docs/REGRAS.md` ainda sem a entrada do PCP; imagens do
correio e do título da janela de dado a recortar; Golden sem o deslocamento
medido (o time fica em Dice e as fases rolam o dado); o roteiro de validação em
ordem está no `TAREFAS.md` ("FECHAMENTO").

## Auditoria contra o FaustoBot v2 (30/11/2026)

**Largada fora da rota.** A viagem só parte de Stone City, MDV, Peace Island ou
South Rock (`ZONAS_DA_VIAGEM`). Fora delas ela recomeçava da perna 1 andando até o
Panda em Stone City, o que não chega de outro mapa: o FaustoBot volta pela pedra
antes (`StonePrep`). O PCP agora responde `_fora_da_rota`/`_janela_de_venda` e usa
o `RotinaDeCave._voltar_a_rota_na_largada` da BC e da HH (Guild Token, depois
Return Charm), só na largada, como elas.

**Conta solo com a conta de reset, SÓ PARA TESTE** (`routine.PCP_SOLO_COM_O_RESET`).
O PCP é impossível sozinho: exige o líder + 4 (usuário, 30/11/2026). Para testar
viagem, entrada e saída com uma conta, a conta sem time definido monta time com o
`reset_nick` antes de entrar (`bot/espera_do_reseter.montar_com_o_reset`,
promovido do Hollow) e o desfaz lá dentro, como a HH solo.

**Comparação com o FaustoBot v2 (`PcpBot.cs`, 30/11/2026).** O PCP já fazia pela
memória/comando tudo o que o FaustoBot faz por comando: viagem (`traffic`/`busline`),
entrada (`RequestIntoEctype:cave?id=45`), saída (`RequestLeaveEctype`), câmera,
morte do alvo pela memória, alvo parado. O que faltava e entrou:

- limpeza dos vizinhos da arena (`ClearNearbyMobs`, `ClearMobsNear`,
  `ClearAggroNearBoss`) em `CombatePCP.limpar_os_vizinhos`, interruptor
  `mapa_pcp.LIMPAR_OS_VIZINHOS_DA_ARENA`, números do FaustoBot, a medir;
- o portão da montaria luta em batalha no trajeto (`nav.destravar_o_combate`);
- a largada fora da rota (acima).

O que ficou diferente de propósito: fase 2 em 80 s (decisão do usuário; o FaustoBot
usa 50 s); `trackTeam` do Ye Chun coberto pela lista de vivos da memória
(`_vivos_de`), que não depende de alguém do time estar mirando; `FollowLeaderOut`
coberto pelo "leader gone" do mural.

**Não provado ao vivo:** `uiUserSetTarget(<id da entidade>)` (o `TargetById` do
FaustoBot). Na conta01, dentro do PCP, três chamadas com ids de Specter Servant e
Specter Shark lidos da lista de entidades devolveram `true` e o `TARGET_ID`
(`client.exe+0xD5CB80`) ficou no próprio personagem, mas ele já estava nisso ANTES
da 1ª chamada, com o bot lutando: o oráculo pode ser o errado. Medir de novo
conferindo pelo campo `alvo` da sonda `estado`. Até lá a mira segue pelo TAB por
nome (`MiraPorNome`). Não testado por falta de janela de dado nem de time: o dado e o
abandono pela Lua (`frmRollItem`/`bRoll`), o Golden pelo `teamAttrib` (sem a
chamada no nosso ClientGate) e o correio pela Lua (`uiMail*`).

**Teste ao vivo (conta01 + Igni002 de reset, 30/11/2026).** Provado no log:
largada dentro da BC -> "fora da rota" -> Guild Token na 1ª, Stone City em 2 s; as 4
pernas pela memória (perna 2 só na 2ª tentativa: o continente ainda não respondia
logo depois do pouso, corrigido em `caminho_do_jogo._continente`); atacada no trajeto
de Cloud Island, ficou 90 s sem lutar (corrigido: `destravar_o_combate`); time de
reset em 0,5 s; entrada por comando (64 s; depois 539 s e 386 s de disputa da porta,
"Scenario just reached maximum amount limit"); saída por comando em 0,5 s; fase 1
pelo tempo com coleira 4; morte, Ok comum, cura e volta à fase. Logs do PCP em
inglês e espanhol pelo `locales/logs.json` (97 templates).

**Teleport Stone em todo o PCP (usuário, 30/11/2026).** "Teleport Stone > Guild Token >
Return Charm em PCP é bem útil": o token e o charm sempre caem em Stone City, e o
caminho até Cloud Island é longo. Com a pedra marcada na aba PCP e fora da recarga
de 1 h: o correio (como antes), a largada fora da rota (`_janela_de_venda` ->
`correio.partir`) e a viagem que parte de Stone City ou MDV
(`mapa_pcp.PERNAS_QUE_A_PEDRA_PULA`) usam a pedra antes; caiu fora da rota, segue
pelo token/charm. A pedra é usada PELO JOGO (`uiItemReleaseItem`, medido numa poção),
sem o recorte da bolsa, que nunca existiu nesta máquina; o recorte fica de reserva.
A cidade gravada é do usuário (Peace Island); o FaustoBot também não grava.
