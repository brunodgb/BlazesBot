# CWC (Chill Wind Cave): primeira rodada ao vivo, ainda incompleta

Estado (19/12/2026): a função rodou na conta01, com duas contas do Bob, e foi
corrigida durante a rodada; o usuário terminou o último chefe pelo Damage. O que
está provado e o que falta: seção "Primeira rodada ao vivo". Fatos do jogo: `docs/REGRAS-DO-JOGO.md`, seção "Mapas, instância e
locais". Roteiro do primeiro teste: `docs/TESTING.md`, "CWC ao vivo".

## Como o usuário quer a função (14/12/2026)

- **Parecida com o Hollow** (`docs/decisoes/hollow.md`), mas com **4 chefes**
  em vez de 1.
- **Fada: só cura, dano ou híbrida**, como no Hollow (19/12/2026; antes o
  pedido era sem híbrida). Em "só cura" ela fica a uma distância segura.
- **Kite opcional**, valendo para todos os chefes. Quem faz kite volta para
  perto das fadas; quem bate de perto fica colado no chefe.
- **Em alguns lugares é preciso limpar os mobs** antes de matar o chefe.
- **Depois do 1º chefe**, um NPC de teleporte leva ao 2º.
- **Último chefe (Reviviscent Green Robe Master):** 5 NPCs ao redor do covil,
  cada um teleporta para uma sala com um mob. Mortos os 5, o chefe fica
  atacável. Enquanto isso as fadas esperam longe do chefe, para não puxar
  agro. Os damages se dividem e matam esses mobs um de cada vez. Depois
  voltam todos para o chefe.

## O que a gravação sugere e ainda falta confirmar

- Os 4 chefes, pela ordem: Taoist Xindzi (nível 67), Fallen Libardo (68),
  Angel Warrior Tang (69) e Reviviscent Green Robe Master (70).
- O NPC de teleporte depois do 1º chefe parece ser o **Floating Soul** em
  (93,158): a conta01 mirou nele e logo apareceu em Butcher Hell (140,291).
  [inferido]
- Os 5 NPCs do último chefe parecem ser os **Soul of <elemento> Guardian**
  (vistos: Earth, Fire, Metal e Water). Os mobs das salas seriam os
  **<elemento> Guardian** (mortos na gravação: Earth em (432,584) e Fire em
  (436,663)). O 5º elemento não apareceu no log. [inferido]
- **Freak Butcher** foi mirado 5 s com vida cheia antes de Dream Paradise:
  pode ser outro teleporte. [inferido]

## Mapa e viagem (15/12/2026)

`bot/cwc/mapa_cwc.py` (rotas, NPCs, pontos, chefes, guardiões, anel) e
`bot/cwc/viagem.py` (Stone City até dentro da cave). Nada testado no jogo.

Origem das coordenadas: `caves.json` do FaustoBot v2, passado por script e
conferido contra a gravação de 14/12. Onde divergem, vale o medido:

| ponto | FaustoBot | usado (gravação) |
|---|---|---|
| tank do Fallen Libardo | (128,425) | (138,438) |
| grupo do Fallen Libardo | (133,411) | (144,451) |
| Angel Warrior Tang | (423,410) | chefe (423,392), tank (419,404), grupo (423,416), seguro (423,425) [ao vivo, 19/12] |
| nome do NPC em Stone City | Panda MDV | Panda from Moon Dragon Village |

Mantidos do FaustoBot apesar do medido:

- tank (86,119) e grupo (83,103) do Xindzi: são o plano com puxada; na
  gravação ninguém puxou e as duas contas bateram de (80,84) e (82,86).
- ponto de luta dos guardiões: Earth e Fire apareceram a ~10 u dele
  ((432,584) e (436,663)).

Tank e grupo andam em par, a 13-16 u um do outro (a faixa do kite é 16-20):
trocar um sem o outro deixava as fadas a até 36 u do tank.

Na viagem, o que muda em relação ao FaustoBot: ninguém sai nem é tirado do time
(pode haver gente de fora do bot), a etapa é decidida por onde o personagem
está, e sem resposta do jogo sobre o mapa a viagem para em vez de gastar item de
retorno.

Provados em 19/12/2026: Panda, Fay, a entrada, o Floating Soul até Butcher Hell e
o `NpcDialog:duel?npc=` dos guardiões.

## A rotina (19/12/2026)

`bot/cwc/routine.py` (estados sobre `bot/rotina_de_cave.py`), `luta.py` (papéis,
morte confirmada, luta do chefe) e `guardioes.py` (o anel e os 5). Config, interruptor e tela: seção
"A tela".

- Morte de chefe ou guardião: só vida zero da entidade, pelo id, em duas
  leituras (com o alvo na mira, o hp bruto; sem a mira, o %, que trunca abaixo
  de 1%). Chefe que some por 30 s vira "não vi" (teto, para não travar quem
  chegou depois). Sala de guardião vazia na chegada é "ausente".
- As esperas entre contas são só do bot; quem é de fora é visto pelo jogo, com teto.
  `get_ready(teto=...)` limita a espera de líder E membro; sem o argumento, o
  Hollow segue como antes. A líder publica até onde liberou (`PROP_PASSOU`) e
  quem chega atrasado, ela também, segue direto.
- Chefe à vista sem a vida cair: quem bate desiste em 90 s (60 s no último, que
  volta aos guardiões); fada e parado, em 600 s. Fora do último chefe, a
  função para em vez de andar para a sala seguinte.
- Quem cai do time dentro da cave é reconvidado na sala seguinte, pela líder do
  bot. Com líder de fora, o convite é dela e a conta só aceita.
- Sala 1: quem coordena e ataca de perto traz o chefe ao tank; com líder de
  fora, o bot espera no tank (ou no ponto seguro) até 120 s.

### Onde diverge do FaustoBot

- Sem o limite de 5 m do tank em volta do ponto dele (`Leash`).
- Sem os 7 s de espera depois que o chefe chega ao tank, nem o aviso "pulled".
- Sem a Super Skill antes da cura da fada no chefe, e sem os 5 s iniciais dela.
- Ninguém sai nem é tirado do time.
- Descanso com teto de 90 s também antes do último chefe; o HP do time só é
  conferido nessa última sala (lá é em toda sala).
- Não mexe no chat nem na câmera dos guardiões.

### Esperas que continuam sem teto

São peças comuns, com o mesmo comportamento nas outras caves: o teleporte pelo
Panda e o do Floating Soul do 1º chefe (`teleportar_para`), a entrada na cave
(sem time, repete para sempre), o descanso em Stone City (`descansar`),
desmontar e montar em combate, e a limpeza de Stone (`limpar`).

## Primeira rodada ao vivo (19/12/2026)

**Provado:** viagem e entrada; Floating Soul; morte do Libardo pela memória; Tang
já morto reconhecido do lugar dele em 6 s; entrar e sair das 5 salas por comando,
com o código do bot (0,6-0,8 s cada, parando no ponto esperado).

**Corrigido na rodada:**

- O Tang vivo, a 80%, foi dado como morto: a conta olhou de 39 u e a lista só
  alcança ~30 u (visto a 30, perdido a 39). Agora a ausência só conta a 26 u.
- A conta ficou andando dentro da sala do Metal: o clique no "Yes." acertou o
  chão. A reserva por clique saiu; o link é o mesmo na ida e na volta.
- Com nomes repetidos (um Floating Soul por sala) vale o NPC mais perto.
- O bot visitava as salas com o chefe já liberado (68%). Agora a vida do último
  chefe responde isso, e guardião visto vivo na lista vai na frente.

**Falta provar:** rolar um item de verdade e o time em Dice; a Fada nos três
modos; "encostado" acompanhando o chefe; matar um guardião com o bot; o último
chefe pela função e a parada no fim. A Fada do Bob (klmjm) ficou parada na
rodada e a causa não foi achada: falta o log ou a versão do bot dele.

## Segunda rodada ao vivo (20/12/2026)

conta01 (Wizard, encostado) com as duas contas do Bob (`v2026.12.20-2319`).

**Corrigido na rodada:**

- A Transport Fay de MDV só entra na lista de entidades de perto: de ~55 u o id
  não saiu, a conta caiu no clique e perdeu 1 min tentando parar no ponto exato.
  `ConversaComNpc._viajar_por_comando` vai ao ponto e tenta o comando de novo
  antes do clique (vale para todo NPC de teleporte).
- O Xindzi andou até 9 u do ponto de limpeza (89,57) e a limpeza o contava como
  mob: a conta01 lutou com o chefe sozinha, antes do time. Os TABs esquisitos eram
  o TAB pegando os mobs do corredor da entrada (x 140-180), fora do raio 15.
- As contas do Bob ficaram presas no Xindzi já morto: o "já morto, sigo" só
  rodava com líder de fora. Agora roda com qualquer líder; na sala 1 olha do
  seguro (78,78) e do tank (86,119), que juntos cobrem o vaivém dele.
- A conta01 soltava a skill de longe com "encostado": a skill cortava a
  caminhada. Só Monk e Assassin atacam antes de colar (o jogo os leva).

**Em aberto:** o bot "abrindo o chat" (relato do usuário; nenhuma tecla Enter sai
do código da CWC, falta o vídeo do momento); os mobs do corredor da entrada
ficam vivos (não se sabe se precisam ser limpos).

## Terceira rodada (21/12/2026) e o que mudou (22/12/2026)

Log da conta01, 20:56 a 21:38, com gente de fora:

- O Tang a matou duas vezes, 21:16:58 em (419,404) e 21:18:46 em (420,408): a
  conferência "o chefe já morreu?" vinha antes da limpeza e levava a conta montada
  até o chefe, com os mobs atrás; e a limpeza terminava onde o último mob caiu, então
  ela descansava no pé dele. Agora a ordem é limpar, recuperar, olhar, lutar.
- O Tang morreu e o cadáver saiu da lista antes da leitura de vida zero: 1 min
  dando TAB até o "não apareceu em 30 s". Agora sumir ferido e de perto é morte, nos
  três primeiros chefes.
- Ligada em (85,115), travou 5 vezes no nó (90,65) da rota e desligou. A grade do
  jogo mostra por quê: a sala é um corredor estreito e curvo, e o clique em linha reta
  bate na parede. Perto da limpeza, ela agora vai direto, com o caminho do jogo de reserva.
- A Fada curava montada nas esperas, e o jogo ignora a skill.

**A grade andável da CWC é a cena `sfb010` do `data.evp`:** os 26 pontos de rota e de
chefe conferidos caem em célula livre. `core/grade_andavel.montar(evp, "sfb010")` serve
para validar ponto novo antes de ir ao jogo.

Os pontos (84,67) e (80,84), a barra de 50% da Fada, os 50 s de mana e a distância do
chefe são do usuário.

**A ida aos golens saiu no mesmo dia** (ao vivo, conta01 e conta03). Paradas em (84,67),
as duas já receberam os 3 golens que o usuário queria, mortos em 25 s, sem o Xindzi vir.
Depois o bot foi até (89,43) e trouxe outros 3, que não precisavam morrer: 40 s perdidos,
e mais uma ida por causa de um quarto golem.

**O Xindzi vivo foi dado por morto** (mesma run). Ele faz ronda de (79,80) a (86,127) e
volta a cada 27 a 29 s. A conta01 olhou de (78,78) e de (80,86), 4 s em cada, com ele na
ponta de lá, e foi para o teleporte. Agora ela vai da limpeza direto ao ponto da luta
e só conclui "morto" depois de 32 s sem o ver. A espera antes de ir chamá-lo passou de
10 s para a mesma volta de 32 s.

**A Fada no alcance máximo, nos 4 chefes** (mesma run). O Xindzi acertou a Fada 8 vezes
a 10, 12 e 14 u, 20% por golpe mais veneno. O raio do AOE dele no `skill.dat` é 300, 15 u,
e a cura alcança 250, 12,5 u. Posto a 22 u foi descartado: para curar ela teria de andar
10 u toda vez. Ficou a 16 u do tank, na linha oposta ao chefe; curando, ela fica a ~15,5 u
dele, por pouco fora. No Tang, com a luta em (423,395), ela curou de (424,412), a 17 u
dele, e em 3 min não levou dano nenhum: o raio de 15 u confere. Falta ver o Xindzi e o
Master. O Libardo tem AOE de 25 u: ali ela é atingida
sempre que cura. O posto antigo dele, (144,451), deixava o chefe entre ela e o tank; ao vivo o jogo nem
andou até lá, ela curou de (135,410) e a luta foi bem. O posto é a limpeza, (137,407).
Na sala 1 o corredor é curvo, e a correção em linha reta até perto da Fada caía na
parede ("Failed to auto-path"): quem ataca agora se corrige a 4 u do chefe.

**Rota até a porta encurtada:** os 12 pontos antigos somavam 486 u e levaram 34,5 s nas
duas contas. O caminho mais curto na grade `world2`, a 1 u das paredes, soma ~420 u.
Falta medir andando.

**Mana depois do chefe** (mesma run). A conta01 saiu do Libardo com 2% de mana, chegou ao
Tang com 23% e zerou em 1 min de limpeza; a conta03 morreu ali. Sentada fora de combate
ela recupera ~2% por segundo (3% a 81% em 42 s): os 50% custam uns 25 s.

**Guardiões pulados** (mesma run). A conta01 passou pelos 5 nós do anel e deu os 5 como
mortos em 22 s, sem entrar em sala nenhuma: nas entidades gravadas do anel aparecem os
"Soul of ..." e nenhum guardião. Era o pulo pedido em 20/12, que supunha vê-los dali.
Saiu; quem poupa as salas agora é só o chefe já perdendo vida.

**Caminho até o Tang** (mesma noite). O usuário o andou na conta01, gravado a 5 Hz: de
(236,395) a (423,417) reto, sem subir até (391,443) como a rota antiga, sem combate e com a
sala já limpa. A limpeza e o seguro passaram de (423,425) para (423,417), a 22 u de onde o
Tang luta. Conferido na grade (`sfb010`): nenhum trecho cruza parede.

## O que medir na próxima CWC

- A puxada de (393,449): se os 3 Pupa seguem até (423,417) e em quanto tempo.
- Alcance da lista de entidades com a fada longe: ela precisa ver o chefe (e o
  membro a curar) do ponto de apoio. Se o chefe não aparece, ela desiste em
  30 s ("não vi") e anda sozinha para a sala seguinte.
- `hp_pct` do chefe: se cai pelo menos 1% a cada 60-90 s de luta. Se não cair,
  o teto de progresso para a função no meio de uma luta boa.
- Ponto de parada no anel, sobretudo no Water (a chegada fica a 20,1 u da
  saída): se o bot não para no nó exato, o log diz "não parei no ponto de".
- Tempo da porta (teto de 600 s), das salas (240 s) e dos guardiões (600 s).
- Convite dentro da cave para quem caiu do time.

## A tela (19/12/2026)

O time é o da aba Time da conta líder (`settings.app.time_logins`), como no
Hollow; a lista por conta (`settings.cwc.contas`) saiu, porque membro sem ela
rodava sozinho. Entra no grupo (`bot/cwc/routine.contas_da_cwc`) quem está na
lista, existe e está com o selo CWC aceso. Como no Hollow, a líder do bot (sem
"líder de fora") acende o selo em quem está na aba Time dela ao largar
(`CwcRoutine._chamar_o_time`, usuário, 20/12/2026): só ela dá a largada. "Líder
de fora" vale o da conta líder.
