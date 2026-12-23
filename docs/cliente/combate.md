# Combate: expressões CExpr, fórmulas, conjuração, recarga, buffs e gatilhos

Cliente `client.exe` ver. 6403 (PE32 x86, base 0x400000, sem ASLR). Trabalho 100% estático.

Legenda usada em todo o relatório:

- **OBS** (observado): lido no desmonte ou no descompilado; o endereço está citado.
- **INF** (inferido): conclusão a partir de código e nomes, sem prova direta.
- **DESC** (desconhecido): o cliente não mostra; em geral é decisão do servidor.

Ferramentas desta frente: `scripts/combate_dis.py VA...` (desmonta e anota constantes, `py -3.15`),
`scripts/combate_exemplos.py [ids]` (colunas e texto de skills), `scripts/combate_disp.py HEX...`
(quem usa um deslocamento), `scripts/combate_lib.py` (chamadores da biblioteca de nível),
`scripts/combate_tabela.py` (gera o catálogo da seção 9).

## 1. Como uma expressão CExpr roda (OBS)

- Cada `CExpr_*` avalia em `vtable[1]`. Contexto global por `0x61B060`.
- `ctx+0xD8` é o modo (1 e 3..12: há ator; 2: posição), `ctx+0xDC` o **ator** avaliado (numa condição
  de alvo, o próprio alvo; `0x5E2F60` só o devolve), `ctx+0xC0` o **próprio** (quem usa ou olha),
  `ctx+0xC4` o item, `ctx+0xC8` o objeto de liberação (`+0x130`: 1 skill, 2 efeito, 3 item;
  `+0x108` conjurador; `+0xE0/+0xE8` ids de origem do efeito).
- Argumentos: `0xA19BF0` (int) e `0xA19C90` (float). Saída: `0xA1D630` (int), `0xA1D590` (bool),
  `0xA1D6C0` (float), `0xA1D6F0` (texto). O byte `expr+4` marca negação (`-x`).
- `0xAD9B20` é `_ftol2`: **trunca** em direção a zero. Onde se lê "trunc", não é arredondamento.
- `0x443C30(p)` sorteia verdadeiro com probabilidade `p` (`(rand()<<16|rand()) % 1000000`).

## 2. Fórmulas por nível (OBS, desmonte de 0x480000..0x482100)

`n(L) = (L+5)^2 / 30 (divisão inteira) + L + 5`. `lerp` é interpolação linear (`0x480010`).

| Função | VA | Fórmula |
|---|---|---|
| Exp de monstro | 0x481E10 | `trunc((L/10+1)*50+5)` |
| Nimbus de monstro | 0x481E50 | `exp / 6` (inteiro) |
| HP de monstro | 0x481AF0 | `trunc(trunc(n*18*0,75) * a*b*c)` |
| DPS de monstro | 0x481C60 | `trunc(n*d/3)` |
| Armadura de monstro | 0x481D50 | `trunc((L+5)*65*e)` |
| Cura por segundo (HealPS) | 0x4819F0 | `trunc(n*1,5)` |
| DPS de chefe (BossDPS) | 0x481A30 | `trunc(n*1,5/(1-f))` |
| Armadura base | 0x480110 | `65*(L+5)` |
| Taxa de redução para armadura (DRRToArmor) | 0x4801C0 | `trunc(65*(L+5)*r/(1-r))` |
| DmgMin | 0x481EB0 | `max(1, trunc(0,95x))` |
| DmgMax | 0x481EE0 | `trunc(1,05x)` |
| Dano base por atributo | 0x481F80 | classes 0, 3, 4: `Wis*0,2`; 1: `Str*0,2`; 2: `Dex*0,2` |
| HP de grupo (PartyHP) | 0x480500 | `trunc(n*13,5)*k` |
| MP de grupo (PartyMP) | 0x4805B0 | mesma forma e mesmos `k` |
| DPS de grupo (PartyDPS) | 0x4804B0 | `n(L)*m` (L 0 vale 1) |
| Teto de Kungfu | 0x481E90 | campo `+0x28` da linha do nível (`0x4E7060`) |

Coeficientes:

- HP de monstro: `a` = `0,5+0,3*(L-1)/9` até L 10, depois 0,8. `b` = 1 até 10; `1+0,01*(L-10)` até 60;
  1,5 acima. `c` = 1 até 30; `1+0,25*(L-30)/30` até 60; linear 1,25 a 1,5 até 90; 1 acima de 90.
- DPS de monstro: `d` = `0,5+0,5*(L-1)/9` até 10; 1 até 30; `1+0,25*(L-30)/30` até 60; 1,25 a 1,5 até 90; 1,5 acima.
- Armadura de monstro: `e` = `0,25*(L-1)/9` até 10; 0,25 até 90; 1 acima.
- BossDPS: `f` = `0,1+0,2*(L-1)/29` até 30; `0,3+0,2*(L-30)/30` até 60; `0,5+0,2*(L-30)/60` até 90; 0,8 acima.

Classes (`userparty`, `0x483F80`): 0 Wizard, 1 Monk, 2 Assassin, 3 Fairy, 4 Tamer.

| Classe | PartyHP/MP `k` | PartyDPS `m` (`0x480420`) |
|---|---|---|
| 0 Wizard | 1,25 | 1,35 |
| 1 Monk | 1,5 | 1,0 |
| 2 Assassin | 1,4 | 1,25 |
| 3 Fairy | 1,3 | 1,1 |
| 4 Tamer | 1,28 | 0,95 |
| 5 (sem classe) | 1 | 0,75 |

`IsCamp` (`0x480000`) devolve sempre falso no cliente (OBS: é casca).

Conferência: a coluna de exp de monstro de `exp.csv` bate com a fórmula (nível 1 = 60, nível 40 = 255).

## 3. Dano, cura, acerto, esquiva, crítico, parry, absorção, armadura

### 3.1 O que `CExpr_AddHp` faz (0x62BA10; `AddHpByRate` 0x62BE30) (OBS)

1. Argumentos `valor[, fator]`. Não faz nada se o ator está morto (`ator+0xE30`).
2. A origem é o conjurador da liberação ou a origem do efeito.
3. Dano (`valor<0`): subtrai o `UltraDmg` da origem (`+0x2D0`, ofuscado), dividido pelo número
   de tiques quando é efeito.
4. Cura (`valor>0`): só Fairy (classe 3) com liberação de skill pode criticar.
   Chance `= 1,5*CritRate(+0x244) + 0,05 + CHitHeal(+0x418)/100`;
   valor crítico `= trunc((CHitHealValueRate(+0x424)+100)*valor/100)`. HP cheio ignora a cura.
5. DoT em jogador, vindo de quem não é o oponente de duelo, para em HP-1.
6. Aplica por `0x44E0B0` (dano) ou `0x447BD0` (cura) e grava o registro de resultado `0x62B410`
   `{alvo, flags (bit5 crítico), valor, % de HP}`.

**Não há armadura, esquiva, parry nem crítico de dano dentro de `AddHp`.**

### 3.2 Ordem do dano recebido, `CGameCreature` 0x44E0B0 (OBS)

1. Ignora valor negativo; NPC não atacável (`0x64E8F0`); contador "atacável" (`+0xE08`) menor que 1 dá 0.
2. Escudo `+0xE50` (`AddDmgPreReceive`) absorve primeiro.
3. Escudo de mana `Mp_2_Dmg_Rate` `r`: se `dano < trunc(mp*r)`, `mp -= trunc(dano/r)` e dano 0;
   senão `dano -= trunc(mp*r)` e `mp = 0`.
4. NPC com a marca de `0x660050` não morre (fica com 1).
5. Com chance `+0x448`, `dano = trunc(dano*(+0x44C))`.
6. `OnDamaged` (`vf+0x80`), ameaça (`0x44DD30`), morte (`vf+0x104`). Em duelo (`0x695CB0`) a luta
   termina abaixo de `trunc(HPmax*0,01)`.

### 3.3 Mitigação por armadura, 0x481F00 (OBS)

`r = A / (A + 65*(L+5) + 300)`; se `r > 0,85`, `r = 0,85`; se `r > 0,8`, `r = 0,8`
(o teto efetivo é 80%); resultado `trunc(dano*(1-r))`. `L` é o nível do atacante (`param_4` de
`0x445170`). Único chamador: `0x445170`, que aplica ainda um fator quando um jogador ataca um NPC de nível
maior que o dele e devolve no mínimo 1. **`0x445170` não tem nenhum chamador direto no cliente (OBS)**: é código
do servidor deixado no binário (INF). O cliente não calcula o dano final que aparece na tela (INF).

### 3.4 Acerto e esquiva

- Falha de skill, `0x5E3F90`: `0x5D5D80` ou a expressão `linha+0x3AC`, limitada a `[0,1]` (OBS).
  Sorteada no início da canalização (`0x5E5750`).
- Acerto, `0x480CE0`/`0x480B20` (OBS): `acerta = sorteio(f + arg + HitRate(+0x248) do atacante)`,
  com `f = max(0,25; 1-k*(Lalvo-Latk-tol))` (ou 1 se dentro da tolerância). `(tol,k)`: jogador ou pet
  contra NPC `(1; 0,05)`; entre jogadores ou pets `(5; 0,08)`; outros `(1000; 0,05)`.
  `0x480CE0` não tem chamador direto no cliente (INF: servidor).
- Resistência a efeito por nível, `0x480C20` (OBS, usado por `AddEffect`): `tol` = 1, 5 ou 1000;
  fator 1 se `Latk >= Lalvo - tol`, senão `max(0,25; 1-0,05*(Lalvo-Latk-tol))`.
- Fator de diferença de nível, `0x480320(a,b)` (OBS): `d=|a-b|`; até 3 vale 1, depois `max(0; 1-0,1*(d-3))`.
  Chamado em `0x84658A` e `0x91C280` (INF: exp ou exibição).
- Escala por tipo, `0x480D30(x,t)`: t=1 dá 0, t=2 dá `0,5x`, t=3 dá `0,25x`. Sem chamador direto.
- Crítico de dano, parry, esquiva e absorção finais: **DESC** (os campos existem no ator, o sorteio
  não aparece no cliente fora dos casos acima).

### 3.5 Campos do ator usados em combate (OBS, `CGameCreature`)

| Deslocamento | Campo |
|---|---|
| +0x3B8 / +0x3BC | HP / MP |
| +0x3C0, +0x3C4 (short), +0x3C8, +0x3CC | PK, nível, exp, Kungfu |
| +0xD4, +0xD5 | classe, sexo |
| +0x3D8, +0x3DC, +0x3E0, +0x3E8, +0x3F0, +0x3F8 | cansaço, energia, pontos (máx. 5), nível divino, GodPower, máx. |
| +0xF8, +0x104, +0x110, +0x11C | Str, Dex, Wis, Con (ofuscados, blocos de 12 bytes) |
| +0x128+i*0xC / +0x17C+i*0xC | dano e armadura por escola (i 0..6) |
| +0x1CC, +0x1E8, +0x204, +0x220 (+i*4) | delta de taxa crítica, dano crítico, taxa de dano, dano |
| +0x23C, +0x240, +0x244, +0x248 | ParryRate, DodgeRate, CritRate, HitRate (float) |
| +0x250, +0x254 | velocidade, taxa |
| +0x258, +0x25C, +0x260 | intervalo de ataque e % de velocidade de ataque |
| +0x268, +0x274, +0x280 | Parry, Dodge, CHit |
| +0x2BC, +0x398 | AbsorbHp, AbsorbMp |
| +0x2D0, +0x330+i*4 | UltraDmg, DmgRebound |
| +0x350 | MaxMp |
| +0x418, +0x424, +0x434, +0x438, +0x440 | CHitHeal, taxa de cura crítica, CStrike, taxa, DisCriDam |
| +0x448, +0x44C | chance e multiplicador de dano |
| +0x840 | contêiner de skills e efeitos |
| +0x854 | estado de ataque (em combate) |
| +0xE30 | morto |
| +0xE50 | escudo `AddDmgPreReceive` |
| +0x1862 | imunidade BKB |

## 4. Regeneração, 0x4475D0 (OBS, evento 0x66 de `CGameUser::vf4` e `CGameNpc::vf4`)

Não roda se o ator está morto (`+0xE30`). Com HP e MP cheios pula só a parte de HP/MP
(salta para `0x44780C`) e ainda trata a energia. As somas `base + bônus` são pares de inteiros do
ator e a taxa é um `short` em porcentagem.

- **Em combate** (`+0x854 != 0`), só MP:
  `ganho = (trunc(taxa(+0x36C)/100*(+0x368 + +0x364)) + trunc(taxa(+0x360)/100*(+0x35C + +0x358))) / 5 * 2`,
  com a fração acumulada em `+0xE48`.
- **Fora de combate**:
  `HP += 2*trunc(taxa(+0x290)/100*(+0x28C + +0x288))`;
  `MP += 2*(trunc(taxa(+0x378)/100*(+0x374 + +0x370)) + trunc(taxa(+0x360)/100*(+0x35C + +0x358)))`.
- **Energia** (classes 1 e 2): sobe 20 por tique enquanto diferente de
  `trunc(taxa(+0x384)/100*(+0x380 + +0x37C))`.

A cadência do evento `0x66` é DESC nesta análise. O servidor continua sendo a fonte do valor (INF).

## 5. Morte, penalidade e experiência

### 5.1 Penalidade de morte (`dead_punish`)

- Tabela: `CGameResTableDeadPunish` (leitor `0x54A3C0`);
  `dados/evp/local/euramerican/dead_punish.csv`, valores `exp;nimbus;dinheiro` em porcentagem:

| Estado PK | Morte PK | Skill | Automática | Procurado | Procurado extra |
|---|---|---|---|---|---|
| 0 | 0;0;0 | 1;1;0 | 2;2;0 | 0,5;0,5;0 | 1;1;0 |
| 1 | 4;4;10 | 1;1;0 | 2;2;0 | 0,5;0,5;5 | 1;1;0 |
| 2 | 10;10;20 | 1;1;0 | 2;2;0 | 0,5;0,5;5 | 1;1;0 |

- O cliente calcula a prévia em `0x45EF90` (OBS; chamado por `uiUserGetDeadPunish` e pelo item de
  proteção `0x7803A0`): só acima do nível `DAT_0105D088` (preenchido em execução).
  `exp perdida = expDoNível(L)[+8] * pct / 100`, limitada por `DAT_0105D078` e pela exp atual (`+0x3C8`);
  `nimbus = Kungfu(+0x3CC) * pct / 100`; `dinheiro = (+0x410) * pct / 100`.
  `pct` é o da linha do estado PK menos as reduções do ator (`+0x3A0..+0x3A8` para exp,
  `+0x3AC..+0x3B4` para nimbus), limitado a `[0,100]`. Os bytes `+0xE40..+0xE42` escolhem o tipo de morte.
- A perda de verdade é aplicada pelo servidor (INF).
- `dados/evp/local/common/config/dead_punish.ini` traz `Exp/Nimbus` por tipo de morte:
  Skill 1, Auto 2, PK 5, Murder 1 (significado exato: INF, pesos).

### 5.2 Experiência

- Tabela por nível: `dados/evp/local/euramerican/exp.csv` (`lev, exp, gold, next_nimbus, next_gold, ..., max_nimbus`).
- `CExpr_AddExp` chama `ator.vf+0x180`; `AddNimbus`/`AddKungfu` chamam `0x444D30`
  (`+0x3CC` limitado por `0x481E90(L)`). `AddPk` prende em `0..10000`; `AddPetClose` em 10000.
- Experiência ganha por abate, divisão de grupo e penalidade por diferença de nível: decididas no
  servidor (DESC).

## 6. Conjuração, recarga, recarga pública, canalização e interrupção

### 6.1 Colunas da tabela de skill (`CGameResTableSkill`, OBS pelas funções que leem)

| Deslocamento | Campo |
|---|---|
| +0x0C, +0x84 | SkillParty, SkillCareer |
| +0x148 | UseMp (expressão) |
| +0x14C | AddCondition |
| +0x161, +0x162, +0x163 | IsRide, IsStopAttack, IsLineupSkill |
| +0x16C, +0x16D, +0x16E | tem PreTime, tem canalização, tem lançamento |
| +0x1A4..+0x1D0 | 12 expressões de ação de liberação (tipos 0..11) |
| +0x1A8, +0x1AC | expressões lidas como PreTime (`0x5D8170`) e LoadingTime (`0x5D8590`) |
| +0x2C8, +0x3AC | tipo de resistência do efeito, expressão de falha |
| +0x33C, +0x33E, +0x340 | LoadingTime, IsPcSpeed, PublicCDTime |
| +0x360, +0x364 | CDTime (expressão), TypeCDId |
| +0x370, +0x374, +0x3C8 | PushDelayTime, TargetType, RealDmgTime |

Os nomes de coluna `LoadingCount`/`LoadingPeriod` em 0x1B0/0x1B4 da extração caem dentro do vetor de
12 expressões e estão mal rotulados (INF).

### 6.2 Durações (OBS)

| O quê | Função | Como |
|---|---|---|
| Recarga | 0x5D89B0 | avalia CDTime (`+0x360`, pela skill ligada se houver); com `IsPcSpeed`, `ator(+0x25C)+(+0x258)` + delta `SkillAddCdTime`; piso 0 |
| PreTime | 0x5D8170 | `+0x1A8` + linhas ligadas + delta `SkillAddPreTime` |
| Canalização | 0x5D8590 | `+0x1AC` + modificadores + delta |

Modificadores de `SkillAdd*`: objeto por skill com CdTime `+0`, PreTime `+4`, LoadingTime `+8`,
UseMp `+0xC` (short), MaxTargetCount `+0xE`, MaxTargetRange `+0x10`, TargetRadius `+0x12`,
Damage `+0x14`, CriticalRate `+0x18` (float), CriticalDamage `+0x1C`.

### 6.3 Quem grava os vencimentos (OBS)

- **Recarga própria**, `0x5E5130` (só no jogador local, `+0xE54`):
  item: `item+0x8C = eval(linha+0x534) + agora` (`DAT_0117B2CC`), propagado a itens de mesma TableId
  ou mesmo grupo (`linha+0x538`). Skill: `skill+0x18 = 0x5D89B0 + agora`; se `TypeCDId != 0`, todas as
  skills do mesmo grupo recebem o mesmo vencimento. NPC/pet com `+0x134==1` usa a velocidade de ataque.
  Chamadores: `0x5E54B0` (via `0x5E5750`), `0x5E5560` (via `0x5E81E0`), `0x7F8430`.
- **Recarga pública (GCD)**, `0x5D74D0` (chamado por `CSkillOperator_Clt::vf1` `0x7FA210`):
  `contêiner+0x240 = PublicCDTime` (ou intervalo de ataque com `IsPcSpeed`), `+0x23C = agora + duração`;
  dispara o evento `DAT_01065390`. Item: `0x5CBEF0` (chamado por `0x584530`).
- `CItemInstance::Serialize` (`0x5B3F40`) grava `item+0x8C`.

### 6.4 Quem lê

`0x9BA190` (`uiSkill_GetMyTrumpSkillMaskValue`) e `0x9B9FA0`. Na skill: `+0x10` marca de recarga
própria, `+0x12` id, `+0x18` vencimento; no contêiner: `+0x23C` fim, `+0x240` duração.
Leitura de memória provada em `prova_skill_buff.md`.

### 6.5 Fluxo no cliente (OBS)

1. `0x7FA210`: antirrepetição de 500 ms; montado bloqueia salvo `IsRide`; despacho por `TargetType`;
   cria `CReleaseCtrl_Clt`; `0x5E5A40` (`CReleaseAction::Init`) define PreTime (`+0xF0`), LoadingTime
   (`+0xF4`) e o passo do tique (`+0xF8`); grava o GCD; avança por `0x5E82D0`.
2. Estado em `liberação+0x138`: 0 início; 1 PreTime (`0x5E4AB0`); 2 canalização (`0x5E5750`: roda as
   ações 2, 3, 0 e 1 e sorteia a falha); 3 lançamento (`0x5E81E0`: confere alcance por `0x5E7990`,
   folga `0x78`, e grava a recarga); 4 encerrado (`0x5E4680`, motivo em `+0x144`).

### 6.6 Interrupção, 0x5E4EF0(motivo) (OBS)

No estado 2, desfaz as ações 2 e 3 (bandeira 1) e encerra. Chamadores: liberação de item (`0x444A60`)
e de skill (`0x444B00`); adição e remoção de efeito (`0x5D2CE0`, `0x5D3DB0`, `0x5D3E10`, `0x5DD890`,
`0x5DE000` motivo 1, `0x5DE3C0`, `0x5DE540`); `0x5E81E0` (motivo 2, fora de alcance);
`CExpr_AddAtt` com valor negativo (motivo 2: silêncio ou desarme); `0x7DB480`; `0x7F7DB0` (alvo
sumiu); `0x7F8640` (motivo vindo do pacote).

## 7. Empilhamento e remoção de efeitos (OBS)

### 7.1 Entrada: `CExpr_AddEffect` 0x6201E0

`id[,a,b,prob]`. Com negação, remove. Sorteia `prob`. Se conjurador diferente do alvo e a linha tem
tipo de resistência (`+0x2C8`), a resistência é `alvo.contêiner[+0x58+tipo*4]` (escrita por
`AddEffectResist`, tipos 1..0x11) mais `1 - fator de nível`. Passando, `0x5E1240` → `0x5E04A0` monta a
instância (`+0` id, `+0x2C` linha, `+0x38` Trigger_Total, `+0x3C` origem, `+0x40` nível da origem,
`+0x44` dono) → `0x5DE000` adiciona.

### 7.2 Condições e empilhamento (0x5DE000)

1. `0x5D4DD0`: imunidade BKB (`ator+0x1862`) barra efeito com `linha+0x284==0`; restrições de cena;
   `AddCondition` (`+0x48`).
2. `0x5D1F00`: `m_DeBuffWeakType` (`+0x28`): origem hostil e alvo com essa fraqueza acumulada acima de
   1 dentro de `DAT_01022300` ms rejeita.
3. Se `m_Type` (`+0x24`) é 0 ou não há `bOverlayOnSameLevel` (`+0x4C`): rejeita se o mesmo id já está.
4. Senão agrupa por `m_Type`: rejeita se o novo `m_Level` (`+0x26`) é menor que o existente; caso
   contrário remove o existente (interrompendo a liberação dele com motivo 1).

É o código presente no cliente; o servidor tem a palavra final (INF).

### 7.3 Remoção e consulta

`0x5D3DB0` (por id; interrompe a liberação do efeito, `0x5D2CE0`); `CExpr_RemoveEffect`,
`ToggleEffect`, `RemoveMasterEffects`, `RemoveSpecialEffects` (`0x5DE3C0`). `HaveEffect` `0x5D1D10`,
`HaveTypeEffect` `0x5D1D70`. `bDisableSelfRemove` em `+0x4D`, `EndAction` em `+0x6C`.

### 7.4 Gatilhos `m_pTrigger_*` (linha de efeito, leitor 0x5561D0)

| Desloc. | Gatilho | Desloc. | Gatilho |
|---|---|---|---|
| +0x930 | SelfMiss | +0x950 | TargetMiss |
| +0x934 | SelfAttack | +0x954 | TargetAttack |
| +0x938 | SelfCritical | +0x958 | TargetCritical |
| +0x93C | SelfParry | +0x95C | TargetParry |
| +0x940 | SelfBeMeleeAttack | +0x960 | TargetBeMeleeAttack |
| +0x944 | SelfDie | +0x964 | TargetDie |
| +0x948 | SelfDodge | +0x968 | TargetDodge |

Mais `+0x764 m_Trigger_Total`, `+0x768 m_bTrigger_CountMiss`, `+0x9A5 m_bHide`.
Nenhum leitor desses ponteiros foi achado no cliente (busca textual e varredura linear de
deslocamentos): os gatilhos são disparados pelo servidor (INF forte, não prova de ausência).

## 8. Cliente contra servidor

| Assunto | No cliente | Só o servidor |
|---|---|---|
| Recarga, GCD, PreTime, canalização | calcula e grava (OBS) | valida e pode recusar (INF) |
| Alcance e interrupção | confere (OBS) | decide o resultado (INF) |
| Falha (miss) de skill | sorteia no código local (OBS) | resultado oficial vem por pacote (INF) |
| Dano de skill | aplica `AddHp` sem defesa (OBS) | armadura, esquiva, parry, crítico, absorção (INF/DESC) |
| Funções de acerto e armadura | presentes, sem chamador (OBS) | usadas lá (INF) |
| Empilhamento de efeito | código presente (OBS) | decisão final (INF) |
| Gatilhos `m_pTrigger_*` | só carrega a tabela (OBS) | dispara (INF) |
| Penalidade de morte | prévia (OBS) | aplica (INF) |
| Exp, drop, divisão de grupo | exibe | calcula (DESC) |

## 8b. Exemplos numéricos com skills reais

Fonte: `dados/tabelas/dat/skill_nomeado.csv` e textos (`scripts/combate_exemplos.py <ids>`). Nas árvores de
expressão, `8` é multiplicação, `9` divisão e `B` soma (INF, bate com os textos das skills).
Exemplo com nível da skill da arma `MWLev = 40` e `ActorDPS = 1000` (valor escolhido; `ActorDPS` é
`trunc(ator+0xE8 + ator+0xEC)`). `n(40) = 45*45/30 + 45 = 112`; `PartyDPS` Wizard = 112*1,35 = 151,2;
Tamer = 112*0,95 = 106,4. A conversão final do MP para inteiro é trunc (INF).

| Skill | Classe | Recarga / GCD (ms) | MP (`UseMp`) | Efeito com os valores acima |
|---|---|---|---|---|
| 201 Fire Strike | Wizard | sem CDTime / 1000 | 151,2*1,5/3 = 75 | dano 1425 a 1575 (`ActorDPS*1.5`; o texto diz só ActorDPS) |
| 203 Fire Spiral | Wizard | 20000 / 1000 | 151,2*1,2/3 = 60 | dano 1140 a 1260 |
| 204 Fire Dragon | Wizard | 15000 / 1000 | 151,2*3/3 = 151 | dano 950 a 1050, mais queimadura `PartyDPS*3` = 453 em 15 s |
| 212 Ice Fling | Wizard | 30000 / 1000 | 151,2*1,1/3*0,85 = 47 | dano 1045 a 1155, congela 5 s |
| 221 Ice Shield | Wizard | 1500 / 1000 | 151,2/3 = 50 | armadura `DRRToArmor(0.1,40)` = 325 |
| 223 Inspiring Art | Wizard | 5000 / 1000 | 151,2/2/3 = 25 | inteligência `MWLev+5` = 45 por 30 min |
| 601 Heavy Crack | Tamer | 5000 / 1000 | 106,4*3/3 = 106 | dano 2850 a 3150, armadura do alvo -325 por 10 s |
| 602 Rapid Crack | Tamer | 2500 / 1000 | 106,4*1,5/3 = 53 | dano 1425 a 1575 |
| 611 Rapid Shoot | Tamer | 2500 / 1000 | 106,4*1,5/3*0,85 = 45 | dano 1425 a 1575 |
| 612 Snake Poison | Tamer | 6000 / 1000 | 106,4*2/3*0,85 = 60 | `ActorDPS*2+1` = 2001 em 6 s |
| 614 Power Shoot | Tamer | 5000 / 1000 | 106,4*3/3*0,85 = 90 | dano 2850 a 3150 |
| 615 Eagle Swoop | Tamer | 60000 / 1000 | 106,4*3/3*0,85 = 90 | dano 2850 a 3150 |
| 621 Heal Pet | Tamer | 5000 / 1000 | 524/4 = 131 | cura `HealPS(40)*1.5*2+20` = 168*3+20 = 524 |

Monstro de nível 40: exp 255, nimbus 42, HP 1703, DPS 40, armadura 731, DPS de chefe 265. Um golpe de 1000
contra armadura 731, com nível 40: `r = 731/(731+2925+300) = 0,185`, sobra 815 (fórmula 3.3, que o
cliente não executa).

## 9. Catálogo das expressões CExpr

Gerado por `scripts/combate_tabela.py` a partir de `dados/regras_expr.tsv` e
`dados/combate/descricoes.tsv`.

<!-- CATALOGO -->

Total: 390 expressões. Aridade tirada dos testes da contagem de argumentos no código: `n` = exatamente n; `n+` = no mínimo n; `a..b` = faixa revisada à mão; `?` = inferida (o código não confere a contagem). `±` = o `-` na frente da expressão inverte o sinal. O **ator** é `ctx+0xDC`; o **próprio** é `ctx+0xC0`.

| Nome | Aridade | O que calcula ou faz | De onde lê ou onde grava | VA do eval |
|---|---|---|---|---|
| AbsorbMp | 1+? | Drena MP durante liberação de skill | liberação+0x10C/+0x110 | 0x624480 |
| AcceptTask | 1+ | Aceita tarefa | gestor vf+0x60 | 0x626300 |
| AcceptTaskEx | 1+ | Aceita tarefa com parâmetros | gestor de tarefas | 0x6263C0 |
| ActorDPS | 0? | DPS do ator (soma das partes) | ator+0xE8+0xEC | 0x61D870 |
| AddAbsorbHp | 1 | Soma absorção de HP (±) | ator+0x2BC | 0x6243E0 |
| AddAbsorbMp | 1 | Soma absorção de MP (±) | ator+0x398 | 0x624340 |
| AddArmor | 2 | Soma armadura por escola | ator+0x17C+i*0xC | 0x620E90 |
| AddArmorRate | 2 | Soma taxa de armadura por escola | ator+(i+0x20)*0xC | 0x621040 |
| AddAtt | 1 | Contador de ataque; negativo interrompe skill (silêncio/desarme) | 0x44A080, 0x5E4EF0(2) | 0x622B50 |
| AddBeAtt | 1 | Contador "pode ser atacado" (±) | 0x44A320 | 0x622DC0 |
| AddBindDiamond | 1 | Soma diamante vinculado | 0x4588F0 | 0x621FF0 |
| AddBreakRate_Loading | 1 | Soma chance de quebra na canalização | contêiner +0x50 | 0x624290 |
| AddBreakRate_Pre | 1 | Soma chance de quebra no PreTime | contêiner +0x44 | 0x6241E0 |
| AddCanReviveTime | 1 | Soma contador de reviver | ator+0xE38 | 0x623200 |
| AddCHit | 1+ | Soma CHit (±) | ator+0x280 | 0x620B10 |
| AddCHitHeal | 1 | Soma CHitHeal (±) | ator+0x418 | 0x627F30 |
| AddCHitHealValueRate | 1 | Soma taxa de valor de cura crítica (±) | ator+0x424 | 0x627FD0 |
| AddCon | 1+ | Soma Con (±) | ator+0x11C | 0x620930 |
| AddConcentrateExpRate | 1 | Soma taxa de exp de concentração | ator+0x17F4 | 0x628160 |
| AddConcentrateNimbusRate | 1 | Soma taxa de nimbus de concentração | ator+0x17F8 | 0x628240 |
| AddCredit | 2+ | Soma crédito de um tipo | 0x472C00 | 0x61FC50 |
| AddCStrike | 1 | Soma CStrike (±) | ator+0x434 | 0x61F800 |
| AddCStrikeRate | 1 | Soma taxa de CStrike (±) | ator+0x438 | 0x61F8B0 |
| AddDeltaCriticalDmg | 2+ | Soma delta de dano crítico por escola | ator+0x1E8+i*4 | 0x6212C0 |
| AddDeltaCriticalRate | 2+ | Soma delta de taxa de crítico por escola | ator+0x1CC+i*4 | 0x621380 |
| AddDeltaDmg | 2+ | Soma delta de dano por escola (float) | ator+0x220+i*4 | 0x621140 |
| AddDeltaDmgRate | 2+ | Soma delta de taxa de dano por escola | ator+0x204+i*4 | 0x621200 |
| AddDex | 1+ | Soma Dex (±) | ator+0x104 | 0x6209D0 |
| AddDisCriDam | 1 | Soma DisCriDam (±) | ator+0x440 | 0x61F960 |
| AddDisCriDamRate | 1 | Soma taxa de DisCriDam (±) | ator+0x444 | 0x61FA10 |
| AddDmg | 2+ | Soma dano por escola (escola 0..6; valor) | ator+0x128+i*0xC | 0x620C50 |
| AddDmgPreReceive | 1+ | Soma ou tira escudo pré-dano | 0x445130 (ator+0xE50) | 0x6245B0 |
| AddDmgRate | 2+ | Soma taxa de dano por escola | ator+(i+0x19)*0xC | 0x620D10 |
| AddDmgRebound | 2+ | Soma dano devolvido por escola | ator+0x330+i*4 | 0x620DD0 |
| AddDodge | 1+ | Soma esquiva (±) | ator+0x274 | 0x621440 |
| AddDodgeRate | 1+ | Soma taxa de esquiva (±) | ator+0x240 | 0x6214E0 |
| AddDps | 1+ | Soma DPS (±) | ator+0xEC | 0x6218B0 |
| AddDungeonTeamScore | 2+ | Soma pontuação de equipe na masmorra | 0x673480 | 0x627350 |
| AddEffect | 1..4? | Aplica efeito (id; a; b; prob.); ver 7.1 | 0x6201E0 | 0x620480 |
| AddEffectEx | 2+ | Aplica efeito se a condição (1º argumento) for verdadeira | 0xA19B30, 0x6201E0 | 0x620500 |
| AddEffectResist | 2+ | Soma resistência a tipo de efeito (tipo 1..0x11) | contêiner +0x58+t*4 | 0x624650 |
| AddEnergy | 1+ | Soma energia (±); ignora morto | ator+0x3DC | 0x61FDE0 |
| AddEnjoy | 1+ | Soma "prazer" do pet (±) | 0x64FC20 | 0x624710 |
| AddExp | 1.. | Soma exp (com condições de estado de combate) | vf+0x180 | 0x621950 |
| AddExpRate | 1+ | Soma multiplicador de exp (double) | ator+0xE78 | 0x624AB0 |
| AddExternHp | 0? | Sem efeito no cliente (stub) | nada | 0x604B30 |
| AddFunk | 1 | Soma "funk" (ânimo) ao pet | 0x64.. vf+0x134 | 0x628490 |
| AddGodExp | 1 | Soma exp divina (±) (classe CExpr_AddGodExp) | vf+0x188 | 0x621A80 |
| AddGodPower | 1 | Soma GodPower (±) e avisa | ator+0x3F0 | 0x631ED0 |
| AddGodPowerRate | 1 | Soma taxa de GodPower (float) | ator+0x1850 | 0x628070 |
| AddGuildContribute | 1 | Soma contribuição de guilda | 0x69CB50 | 0x6269B0 |
| AddGuildPoint | 1+ | Soma ou tira pontos da guilda | 0x69CB50 / 0x69CAA0 | 0x626D80 |
| AddHate | 2 | Soma ameaça (ódio) ao NPC | lista de ódio, liberação | 0x623280 |
| AddHateRate | 5 | Soma taxa de ameaça (float) e propaga | ator+0xF08, +0x84C | 0x627DF0 |
| AddHitRate | 1+ | Soma HitRate (±, float) | ator+0x248 | 0x620BB0 |
| AddHp | 1..2 | Soma HP (dano se negativo); ver 3.1 | ator+0x3B8, origem +0x2D0/+0x244 | 0x62BA10 |
| AddHpByRate | 1+ | Soma HP por fração do máximo; mesmas regras de AddHp | ator+0x3B8 | 0x62BE30 |
| AddHpReg | 1 | Soma regeneração de HP (±) | ator+0x28C | 0x623990 |
| AddHpRegEx | 1..2 | Soma regeneração de HP por tipo | ator+0x28C e afins | 0x623A30 |
| AddHpRegRate | 1 | Soma taxa de regeneração de HP (trunc) | ator+0x290 | 0x623D10 |
| AddItem | 1+ | Dá item (id; quantidade até 100) | criação de item | 0x6223E0 |
| AddItemEx | 1..4? | Dá item com parâmetros (id; dois shorts; extra) | 0x57AB10 | 0x6224E0 |
| AddItemFromCode | 1 | Dá item a partir de um código serializado | 0x5C51F0, 0x582320 | 0x622660 |
| AddKungfu | 1 | Soma Kungfu (respeita o teto) | 0x444D30 | 0x61DEE0 |
| AddLineupSkill | 1+ | Adiciona skill de formação | tipo int, lista de skills | 0x628320 |
| AddMasterEffect | 1+ | Aplica efeito no dono do ator | 0x445A30, 0x6201E0 | 0x620760 |
| AddMaxEnergy | 1+ | Soma energia máxima (±) | ator+0x380 | 0x620000 |
| AddMaxGodPower | 1 | Soma GodPower máximo (±) | ator+0x3F8 | 0x621BB0 |
| AddMaxHp | 1+ | Soma HP máximo (±) | ator+0xE0 | 0x61FF60 |
| AddMaxHpRate | 1? | Soma HP máximo por taxa (com log) | ator, texto | 0x630E40 |
| AddMaxMp | 1+ | Soma MP máximo (±) | ator+0x350 | 0x6200A0 |
| AddMaxMpRate | 1+ | Soma taxa de MP máximo (±, trunc) | ator+0x354 | 0x620140 |
| AddModelScale | 1+ | Soma escala do modelo (±) | ator+0x834 | 0x623630 |
| AddMoney | 1 | Soma ou tira dinheiro | 0x444810 / 0x4448C0 | 0x6220A0 |
| AddMoneyRate | 1+ | Soma multiplicador de dinheiro | ator+0xE88 | 0x624C10 |
| AddMove | 1 | Permite ou trava movimento (contador ±) | 0x449F00 | 0x622A00 |
| AddMp | 1+ | Soma MP (±); ignora morto | ator+0x3BC | 0x61FBA0 |
| AddMp2Dmg | 1? | Define o escudo de mana (atributo Mp_2_Dmg_Rate) | vf+0x0C | 0x6294F0 |
| AddMpByRate | 1+ | Soma MP por fração do máximo | 0x443CF0, ator+0x3BC | 0x61FE90 |
| AddMpEnergyReg | 3 | Soma regeneração de MP ou energia conforme a classe | ator+0xD4, +0x374/+0x37C | 0x623BC0 |
| AddMpReg | 1..2 | Soma regeneração de MP (conjunto 0/1) | ator+0x35C | 0x623AF0 |
| AddMpRegRate | 1 | Soma taxa de regeneração de MP | ator+0x360 | 0x623DC0 |
| AddNimbus | 1.. | Soma nimbus (com condições) | 0x444D30 | 0x6222C0 |
| AddNimbusRate | 1+ | Soma multiplicador de nimbus | ator+0xE80 | 0x624B60 |
| AddOperateItem | 1 | Contador "pode usar item" (±) | ator+0xE0C | 0x622F10 |
| AddParry | 1+ | Soma parry (±) | ator+0x268 | 0x621580 |
| AddParryRate | 1+ | Soma taxa de parry (±) | ator+0x23C | 0x621620 |
| AddPetClose | 1+ | Soma intimidade do pet | 0x64FD60 | 0x624870 |
| AddPk | 1+ | Soma PK (0..10000) | ator+0x3C0 | 0x624920 |
| AddPoints | 1+ | Soma 1 ponto de combo (máx. 5) | ator+0x3E0 | 0x621810 |
| AddPVEPoint | 1 | Soma pontos PVE (±, piso 0) | ator+0x17C4 | 0x622200 |
| AddRangeAtt | 1 | Contador de ataque à distância (±) | 0x44A1D0 | 0x622D10 |
| AddRidable | 1 | Contador "pode montar" (±) | ator+0xE14 | 0x622E70 |
| AddSkillDodgeRate | 1 | Soma taxa de esquiva contra skill | ator+0x1868, 0x5C7530 | 0x62AB20 |
| AddSkillExp | 2+ | Soma experiência de skill (±) | 0x5D71D0 | 0x623420 |
| AddSkillLevel | 2+ | Soma níveis à skill; cria se não houver | 0x5D48C0, 0x5E1200 | 0x61E010 |
| AddSmallPetEffect | 1 | Aplica efeito de pet pequeno ao conjurador | vf+0xC4 | 0x61FB00 |
| AddSmallPetExp | 1 | Dá exp ao pet pequeno do conjurador | 0x6500F0 | 0x626140 |
| AddSmallPetExpRandom | 0..? | Dá exp ao pet pequeno conforme a tabela do nível | 0x4E7260 | 0x626250 |
| AddSmallPetExpRate | 1 | Soma taxa de exp do pet pequeno | ator+0xE90 | 0x6261A0 |
| AddSpeed | 1+ | Soma velocidade (±); recalcula | ator+0x250 | 0x621770 |
| AddSpeedRate | 1+ | Soma taxa de velocidade (±); recalcula | ator+0x254, 0x4456D0(4) | 0x6216C0 |
| AddStr | 1+ | Soma Str (±) | ator+0xF8 | 0x620890 |
| AddTiredValue | 1+ | Soma cansaço (piso 0) | ator+0x3D8 | 0x624A10 |
| AddUltraDmg | 2+ | Soma UltraDmg por escola | ator+0x2D4+i*0xC | 0x623FC0 |
| AddUltraHate | 1 | Soma UltraHate (±) | ator+0x328 | 0x624090 |
| AddUltraHateRate | 1 | Soma taxa de UltraHate | ator+0x32C | 0x624130 |
| AddUltraHeal | 1 | Soma UltraHeal (±) | ator+0x2C8 | 0x623E70 |
| AddUltraHealRate | 1 | Soma taxa de UltraHeal | ator+0x2CC | 0x623F10 |
| AddUserDungeonScore | 2+ | Soma pontuação do usuário na masmorra | 0x66E100 | 0x627420 |
| AddVisible | 1 | Contador de visibilidade (±) | ator+0xE00 | 0x622AB0 |
| AddWis | 1+ | Soma Wis (±) | ator+0x110 | 0x620A70 |
| area | 0? | Nome da área atual | +0x1330 | 0x754300 |
| areapos | 3+ | Nome do lugar pela cena e coordenadas | 0x70E4C0, 0x709BB0 | 0x754350 |
| AttackFlag | 0? | Bandeira de ataque do NPC | ator+0xF5C | 0x61E880 |
| BankMoney | 0? | Dinheiro no banco (jogador) | ator+0x1088 -> +0xDC | 0x61D980 |
| BaseArmor | 1 | Armadura base 65(L+5) | 0x480110 | 0x604A70 |
| BaseDmg | 0? | Dano base por atributo da classe | 0x481F80 | 0x61DA10 |
| BeMurderedEx | 0? | Sem efeito no cliente (stub) | nada | 0x604EB0 |
| BKB | 0? | Liga/desliga imunidade BKB (negação desliga) | ator+0x1862 | 0x62C720 |
| BlindNpc | 1+ | Cega ou descega o NPC (limpa o alvo) | vf+0x140, estado +0x208 | 0x627970 |
| BossDPS | 1 | DPS de chefe por nível | 0x481A30 | 0x604AE0 |
| CanAcceptTask | 1+ | Se pode aceitar a tarefa | gestor vf+0x44 | 0x625950 |
| CanAddClose | 1+ | Se ainda cabe intimidade no pet avaliado (menor que 10000; classe CExpr_CanAddClose) | ator+0xFCE | 0x625090 |
| CanAddSmallEffect | 1 | Se pode receber efeito de pet pequeno | vf+0xC0 | 0x625810 |
| CanBeMurderedEx | 0? | Se pode ser assassinado (ex) | 0x4666A0 | 0x629CB0 |
| CanCapture | 0..1 | Se o próprio (jogador) pode capturar o ator (NPC) | ctx+0xC0, vf+0xB0/+0xA8 | 0x61F620 |
| CanClearSmallPetRenameTimes | 0? | Se o próprio (ctx+0xC0) pode zerar renomeações do pet pequeno | vf+0xAC | 0x6257C0 |
| CanDelReleaseConsign | 0? | Se há consignação liberável | ator+0x17E0 | 0x6270A0 |
| CanFeed | 1+ | Se o próprio (jogador) pode alimentar o ator (pet) com o item | 0x65F2E0 | 0x624FB0 |
| CanForgetSkill | 0? | Se pode esquecer skill do pet | vf+0xB4 | 0x6258C0 |
| CanMove | 0? | Se o ponto é andável | 0xAAB250, ctx+0xEC/+0xF0 | 0x628B10 |
| CanPetLevelUp | 0? | Se o pet pode subir de nível | vf+0xA8 | 0x625730 |
| CanPickHerb | 0? | Se o próprio pode colher o ator como erva (skill 11, nível suficiente) | alvo vf+0x154 tipo 1 | 0x61EA70 |
| CanPickRareItem | 0? | Se o próprio pode coletar o ator como item raro (skill 13) | alvo tipo 3 | 0x61EC10 |
| CanPickStone | 0? | Se o próprio pode minerar o ator (skill 12) | alvo tipo 2 | 0x61EB40 |
| CanRecallPet | 0? | Se pode chamar o pet de volta (classe CExpr_CanRecallPet) | vf+0x80 | 0x625CF0 |
| CanReleasePet | 0? | Se pode soltar o pet | 0x65F2E0 vf+0x7C | 0x6256A0 |
| CanSetCanBeSeen | 0? | Se pode mudar visibilidade | 0x4582F0 | 0x61EEB0 |
| CanTame | 0? | Se o próprio (ctx+0xC0) pode domar o ator | 0x65F2E0, 0x65F960 | 0x61E9E0 |
| CareerCheck | 1 | Se a classe/carreira do jogador confere (-1: variável Current_Career) | ator+0xD4 | 0x625370 |
| CheckEffect | 1 | Se tem o efeito (resultado no retorno) | 0x5D1D10 | 0x6236D0 |
| CheckEnoughGodPower | 1 | Se há GodPower suficiente; avisa se não | ator+0x3F0 | 0x632110 |
| CheckItem | 1? | Se possui o item (id 0 dá verdadeiro) | 0x583CA0 | 0x624E60 |
| CheckTaskCanFinish | 1 | Se a tarefa pode ser entregue | vf+0x4C | 0x6238D0 |
| CheckTaskDoing | 1 | Se a tarefa está em andamento | vf+0x50 | 0x623810 |
| CheckTaskFinished | 1 | Se a tarefa foi concluída | gestor de tarefas vf+0x54 | 0x623750 |
| ClearEffectNotInEctype | 0? | Sem efeito no cliente (stub: verdadeiro) | nada | 0x604D90 |
| ClientMsg | 1 | Mostra mensagem no cliente | 0x458520 | 0x755340 |
| CreateItem | 1..4? | Cria item (retorna referência) | 0x57AB10 | 0x622720 |
| CreateItemFromCode | 1+ | Cria item a partir de código; devolve id | 0x5C51F0 | 0x622830 |
| CreateItemFromHex | 1+ | Cria item a partir de hexadecimal | 0x5C51F0 | 0x6228C0 |
| Day | 0? | Dia do mês do relógio do servidor | DAT_0117B2C8 | 0x604960 |
| DayOfWeek | 0? | Dia da semana | DAT_0117B2C8 | 0x6049B0 |
| DelReleaseConsign | 1+ | Remove consignação | 0x4586A0 | 0x627120 |
| DisableAtt | 0? | Desabilita ataque | 0x44A080 | 0x622CA0 |
| Disappear | 0? | Faz o NPC sumir | evento DAT_0105C440 | 0x61F570 |
| Distance | 2+ | Distância entre pontos (argumentos ou posição) | raiz; ctx+0xE8 | 0x61E710 |
| DmgMax | 1 | trunc(1,05x) | 0x481EE0 | 0x604A10 |
| DmgMin | 1 | trunc(0,95x), mínimo 1 | 0x481EB0 | 0x6049E0 |
| DRRToArmor | 2 | Armadura equivalente a uma taxa de redução | 0x4801C0 | 0x604AA0 |
| DungeonTeamLevel | 1+ | Nível da equipe de masmorra (índice) | 0x6E1F90 | 0x6274C0 |
| DungeonTeamRank | 1+ | Posição da equipe no ranking (10000 se não houver) | 0x6E1F90 +0x48/+0x4C | 0x627580 |
| EffParam1 | 0? | Parâmetro 1 do efeito em liberação | liberação+0xD8 | 0x61E820 |
| EffParam2 | 0? | Parâmetro 2 do efeito em liberação | liberação+0xDC | 0x61E850 |
| EnableAtt | 0? | Habilita ataque | 0x44A080 | 0x622C30 |
| ExchangeBindMoney | 2+ | Troca por dinheiro vinculado | 0x444990 | 0x6271B0 |
| ExpendKungfu | 1+ | Gasta Kungfu | 0x444E40 | 0x61DE30 |
| ExtraMaanLocked | 0? | Se a maan extra está travada | ator+0x186C | 0x62AC50 |
| FindObject | 1 | Se o objeto existe na interface | 0x9E33F0 | 0x753910 |
| FishingGetCurDayCnt | 0? | Pescarias do dia | ator+0x182E (short) | 0x629AB0 |
| ForceMurderDead | 0? | Marca morte forçada como assassinato | ator+0x1828 | 0x629630 |
| ForgetSkill | 0? | Conjurador esquece skill do pet | 0x65F2E0 vf+0xB8 | 0x61FB60 |
| Format | 1+ | Formata texto com argumentos | expressão texto; log se menos de 1 | 0x62FF50 |
| GetArmor | 1 | Lê armadura da escola pedida (classe CExpr_GetArmor) | 0x4263A0 | 0x620F90 |
| GetAttrib | 1 | Lê atributo pelo nome | vf+0x0C, 0x43AC30 | 0x628D10 |
| GetCredit | 1+ | Lê crédito de um tipo | 0x45C500 | 0x61FCE0 |
| GetEffectCount | 1+ | Quantidade de efeitos no ator | contêiner ator+0x840 +0x1D0 | 0x61F080 |
| GetEffectParam1 | 1+ | Parâmetro 1 de um efeito presente | 0x5D1D10, 0x5E26B0(0) | 0x627640 |
| GetEffectParam2 | 1+ | Parâmetro 2 de um efeito presente | 0x5E26B0(1) | 0x6276E0 |
| GetEnergy | 0? | Energia atual | ator+0x3DC | 0x61FD70 |
| GetFriendsNum | 0? | Número de amigos | 0x682DF0, 0x606250 | 0x627780 |
| GetGuildUserDataInt | 1+ | Lê inteiro de dado de usuário da guilda (chave texto) | 0x458240, 0x443BA0 | 0x626ED0 |
| GetItemCount | 1+ | Quantos itens com o id | 0x583CA0 | 0x624DC0 |
| GetItemSpace | 0? | Espaços livres na bolsa | 0x583400(1,0) | 0x624CC0 |
| GetKungfu | 0? | Kungfu atual | ator+0x3CC | 0x61DFA0 |
| GetMasterNum | 0? | Se tem mestre (0/1) | 0x6C2450 vf+0x40 | 0x627810 |
| GetModel | 0? | Id do modelo atual | ator+0x7FC +4 | 0x623540 |
| GetMurderedCountEx | 0? | Contagem de procurado, por peça 0xD equipada | ator+0x838/+0x83C | 0x629E90 |
| GetMurderedState | 0? | Estado de procurado do próprio em relação ao ator, com mensagens | 0x47A690 | 0x629D30 |
| GetNextLevExp | 1+ | Exp necessária para o nível | tabela de nível 0x4E7060 +8 | 0x604DF0 |
| GetNonStoneEquipNum | 1+ | Quantos equipamentos sem pedra do id | bolsa +0x838, 0x583D20 | 0x629B30 |
| GetPetClose | 0? | Intimidade do pet (0..10000) | ator+0xFCE | 0x6247C0 |
| GetPk | 0? | PK do próprio (ctx+0xC0) | próprio+0x3C0 | 0x6249E0 |
| GetPrenticeNum | 0? | Número de discípulos | vf+0x48 +8 | 0x6278C0 |
| GetRandomBenefitEffect | 1+ | Sorteia um efeito benéfico presente no ator | lista de efeitos +0x840 | 0x62C320 |
| GetServerHour | 0? | Hora do dia do servidor | 0x74C260, 0xA35520 | 0x604DC0 |
| GetTaskItemSpace | 0? | Espaços livres na bolsa de tarefa | 0x583400(0,1) | 0x624D40 |
| GetTeamMemberCnt | 0? | Membros do time | 0x643480, 0x643350 | 0x629740 |
| GetUserDataInt | 1.. | Lê dado de usuário inteiro | chave, índice | 0x62ADB0 |
| GuildBuildingLevel | 1+ | Nível de um edifício da guilda | 0x6A5BF0 +0x1C | 0x6268F0 |
| GuildCallBoss | 2+? | Invoca chefe de guilda | guilda ator+0x10CC | 0x632EE0 |
| GuildChangeRepute | 1 | Soma reputação da guilda; avisa msg_addrepute_already_max (só com DAT_01076320==1) | guilda 0x458240, 0x6ABD80 | 0x758350 |
| GuildContribute | 0? | Contribuição de guilda | membro+0x6C | 0x626AF0 |
| GuildGetPerdayAddRepute | 0? | Reputação diária da guilda | guilda+0xF0 | 0x626730 |
| GuildGetRepute | 0? | Reputação da guilda | guilda+0xEC | 0x626690 |
| GuildLevel | 0? | Nível da guilda (0 sem) | 0x458240 +0x30 | 0x6265F0 |
| GuildOfficial | 0? | Cargo na guilda | 0x458270 +0x68 | 0x626850 |
| GuildPoint | 0? | Pontos da guilda | guilda+0x2C | 0x626E30 |
| HasGuild | 0? | Se tem guilda (classe CExpr_HasGuild) | ator+0x10CC | 0x6267D0 |
| HasMoney | 2+ | Se tem dinheiro do tipo | 0x444960 | 0x627010 |
| HasSkill | 1+ | Se o jogador tem a skill | ator+0x840, 0x5D48C0 | 0x61E310 |
| HaveEffect | 1+ | Se tem todos os efeitos listados | 0x5D1D10 | 0x61EFC0 |
| HaveTypeEffect | 1+ | Se tem efeitos de todos os tipos listados | 0x5D1D70 | 0x61F1B0 |
| HealPS | 1 | Cura por segundo por nível | 0x4819F0 | 0x604A40 |
| HelpCaptureClose | 0..1 | Fecha captura de ajuda | 0x733780 | 0x7539C0 |
| HelpEntryFinished | 1 | Entrada de ajuda terminada (devolve falso) | 0x733780 | 0x753A40 |
| HelpEntrySuccessed | 0..1 | Entrada de ajuda concluída com sucesso (devolve falso) | 0x733780 | 0x753A00 |
| HelpEntryWait | 1..2 | Entrada de ajuda em espera (devolve falso) | 0x733780 | 0x753970 |
| HelpGetValue | 1+ | Lê valor guardado pela ajuda (chave texto) | 0x733780 | 0x755A70 |
| HelpUnAcive | 0..1 | Desativa ajuda (classe CExpr_HelpUnAcive; devolve verdadeiro) | 0x733780 | 0x753A70 |
| HideObjectHelpHint | 1 | Esconde a dica do objeto | 0x733780 | 0x7557C0 |
| HidePreCreClt | 0? | Esconde pré-criação do personagem | 0x811A70 +0x10C | 0x753BB0 |
| Hp | 0? | HP atual | ator+0x3B8 | 0x61D450 |
| If | 3 | Condicional: se(c; a; b) | 0xA19B30 | 0x605EA0 |
| InsertTitle | 1 | Dá um título | 0x46ACB0 | 0x621ED0 |
| IsAttackState | 0? | Se está em estado de combate | ator+0x854 | 0x61E900 |
| IsBack | 0? | Se o próprio está atrás do ator, ou o inverso (compara os ângulos dos dois; sentido INF) | atan, direção dos dois | 0x61F400 |
| IsCamp | 2 | Se é acampamento (stub: sempre falso) | 0x480000 | 0x61D730 |
| IsCityMaster | 1+ | Se é senhor da cidade | 0x70E4C0, ator+0x10F0 | 0x6297F0 |
| IsGodPowerFull | 0? | Se o GodPower está cheio | ator+0x3F0 contra o máximo | 0x621CA0 |
| IsInArena | 1+ | Se está na arena (e facção opcional) | 0x6D2BD0 | 0x62A820 |
| IsInDungeon | 0? | Se está em masmorra | ator+0x890 | 0x625C70 |
| IsInEctype | 0? | Se está em ectype (instância) | ator+0x1158 | 0x625BE0 |
| IsInScene | 1+ | Se está na cena pedida; avisa msg_not_in_rightscene | cena+0x150 | 0x625A90 |
| IsInWarTimeArea | 0? | Se está em área em horário de guerra | 0x457AF0 | 0x625A10 |
| IsInWater | 0? | Se está na água | ator+0xF0C | 0x61ED50 |
| IsLine | 0? | Se há linha livre entre o ator e o próprio (ctx+0xC0) | 0xAAAF70, posições | 0x628A00 |
| IsMyMaster | 0? | Se o ator (jogador) é o dono do conjurador (pet) | liberação+0x108, vf+0xAC | 0x61F270 |
| IsMyPet | 0? | Se o ator é o pet do próprio (ctx+0xC0, jogador; compara vf+0xF0 com o id do ator) | ctx+0xC0, ator+0x08 | 0x61F340 |
| IsNpc | 0? | Se o ator é NPC | vf+0xB0 | 0x61E970 |
| IsPet | 0? | Se o ator é um pet com dono (vf+0x124 devolve o dono) | vf+0x124 | 0x61EDC0 |
| IsRide | 1 | Se está montado (arg 1: avisa se não) | ator+0x8B4 | 0x625E90 |
| IsRideHost | 1 | Se é quem conduz a montaria; avisa msg_maan_needride | ator+0x8B4 | 0x626010 |
| IsSameFactionInDungeon | 1+ | Se é da facção pedida na masmorra | 0x6C9C40, 0x6D2BD0 | 0x628B90 |
| IsSelf | 0? | Se o conjurador é o próprio ator avaliado | 0x5E2F60 (devolve ctx+0xDC) | 0x627A60 |
| IsSmallPet | 0? | Se é pet pequeno | vf+0xB4 | 0x61EE40 |
| IsUser | 0? | Se é jogador | vf+0xA8 | 0x61ECE0 |
| IsUserSelf | 0? | Se o ator é o jogador local | 0x767120 +8 | 0x753DF0 |
| ItemGetArmor | 0? | Gerador de armadura do item, por tipo de peça (tooltip) | item ctx+0xC4, nível efetivo 0x443E60, 0x481290 | 0x61B100 |
| ItemGetCHit | 0? | Gerador de crítico (CHit) do item | item ctx+0xC4, 0x481660 | 0x61B990 |
| ItemGetCHitRate | 0? | Gerador de taxa de crítico | item ctx+0xC4, 0x4818C0 | 0x61BE40 |
| ItemGetCon | 0? | Gerador de Con do item | item ctx+0xC4, 0x481100 | 0x61B4C0 |
| ItemGetDamageAbsorb | 0? | Gerador de absorção de dano (tabela de qualidade + max(2; L/10)*q) | item ctx+0xC4, 0x481350 | 0x61C5B0 |
| ItemGetDodge | 0? | Gerador de esquiva do item | item ctx+0xC4, 0x481520 | 0x61B800 |
| ItemGetDodgeRate | 0? | Gerador de taxa de esquiva | item ctx+0xC4, 0x481860 | 0x61BCB0 |
| ItemGetEnchantNeedLevel | 0? | Nível exigido do encantamento | item ctx+0xC4 | 0x61C7F0 |
| ItemGetEnchantValue | 2 | Valor do encantamento do item | item ctx+0xC4 | 0x61C760 |
| ItemGetEquipLev | 0? | Nível de equipar do item | item +0x44 | 0x61B650 |
| ItemGetHpRecover | 0? | Gerador de recuperação de HP | item ctx+0xC4, 0x481980 | 0x61C160 |
| ItemGetMagicArmor | 1+ | Gerador de armadura mágica (tipo especial: DRRToArmor(L; 0,1)) | item ctx+0xC4, 0x481440 | 0x61C420 |
| ItemGetMAttr | 0? | Gerador de armadura mágica/atributo mágico do item | item ctx+0xC4, 0x484640, nível 0x443E60 | 0x61B2C0 |
| ItemGetMpRecover | 0? | Gerador de recuperação de MP | item ctx+0xC4, 0x4819B0 | 0x61C2C0 |
| ItemGetName | 1 | Nome do item pelo id (arg 0 dá texto padrão) | tabela de itens +0x1C | 0x605D90 |
| ItemGetParry | 0? | Gerador de parry do item | item ctx+0xC4, 0x4817A0 | 0x61BB20 |
| ItemGetParryRate | 0? | Gerador de taxa de parry | item ctx+0xC4, 0x481920 | 0x61BFD0 |
| ItemGetWeaponDPS | 0? | Gerador de DPS de arma | item ctx+0xC4, 0x4811E0 | 0x61B690 |
| ItemLevel | 1 | Nível de uma peça equipada (índice 1..) | ator+0x83C +5, +8, +9 ... | 0x621D60 |
| itemname | 1+ | Nome do item pelo id | 0x58E5F0 +0x1C | 0x754420 |
| ItemSmithingLevel | 1 | Nível de forja do item (do slot pedido ou da liberação) | item+0x6E | 0x61E3C0 |
| KnockdownMessage | 0? | Liga aviso de nocaute (negação desliga) | ator+0x11C4 | 0x627D70 |
| LaunchSelfScript | 1+? | Dispara script local com argumentos | evento DAT_01068B18 | 0x604BD0 |
| LeaveBattleAndClearEnemy | 0? | Sai de combate e limpa inimigos (classe CExpr_LeaveBattleAndClearEnemy) | 0x44B330, 0x449CE0 | 0x6295C0 |
| Level | 0? | Nível do ator | ator+0x3C4 | 0x61D290 |
| LineupTeamHurt | 0..? | Reparte dano na formação do time (conjurador e ator) | ator (0x5E2F60), evento | 0x628C60 |
| MaAnCanRide | 1 | Se a maan pode ser montada | condições do jogador | 0x633500 |
| MaAnEquip | 0..? | Se há maan equipada | slot 0xD tipo 0x115 | 0x62A380 |
| MaAnPreTime | 1 | PreTime da montaria (maan), pelo item no slot 0xD | 0x5C6F60(0xD) | 0x62C590 |
| MaAnRide | 1+ | Monta a maan equipada (tipo 0x115) | slot 0xD, 0x450000 | 0x629BF0 |
| MaAnSkillLevel | 2+ | Nível de skill da maan | slot 0xD | 0x62A090 |
| MasterLevel | 0? | Nível do dono do conjurador | liberação+0x108, vf+0x120, +0x3C4 | 0x61D400 |
| Max | 1+ | Maior dos argumentos | argumentos float | 0x6048E0 |
| MaxHp | 0? | HP máximo | vf+0xF8 | 0x61D4C0 |
| Min | 1+ | Menor dos argumentos | argumentos float | 0x604860 |
| Money | 0? | Dinheiro do ator | 0x444D00 | 0x61D910 |
| MonsterGetArmor | 1 | Armadura de monstro por nível | 0x481D50 | 0x625660 |
| MonsterGetDPS | 1 | DPS de monstro por nível | 0x481C60 | 0x625620 |
| MonsterGetExp | 1 | Exp de monstro por nível | 0x481E10 | 0x604D00 |
| MonsterGetHp | 1 | HP de monstro por nível | 0x481AF0 | 0x6255E0 |
| MonsterGetNimbus | 1 | Nimbus de monstro por nível | 0x481E50 | 0x604D30 |
| MonthTask | 1+ | Estado de tarefa mensal | datas, dados de usuário | 0x62B000 |
| MoveBack | 1+ | Desloca o ator para trás | ator+0x810..0x818 | 0x6287E0 |
| MoveForward | 1+ | Desloca o ator para a frente | ator+0x810..0x818 | 0x628640 |
| Mp | 0? | MP atual | ator+0x3BC | 0x61D530 |
| MWLev | 1 | Nível da skill da arma, limitado pelo item | ator+0x83C, 0x443E60 | 0x61E5D0 |
| NoPKValue | 0? | Liga/desliga imunidade a valor PK | 0x458370 | 0x6296B0 |
| Now | 0? | Hora do servidor (epoch) | DAT_0117B2C8 | 0x604990 |
| NpcId | 0? | Id de modelo do NPC | vf+0x150 | 0x61F720 |
| npcname | 1+ | Nome do NPC pelo id | 0x4DF860 +0x48 | 0x7542A0 |
| ObjectDistance | 1 | Distância até o objeto (30000 se não houver) | 0x733780 | 0x755900 |
| OffHandType | 0? | Tipo do item de mão secundária | ator+0x83C, 0x5C73D0 | 0x61D630 |
| OffHandTypeCheck | 1+ | Se a mão secundária é de um dos tipos | 0x5C73D0 | 0x625480 |
| OpenBook | 2+ | Abre um livro/janela com dois ids | ator (0x5E2F60), liberação | 0x627AC0 |
| Party | 0? | Classe do ator (0..4) | ator+0xD4 | 0x61D6C0 |
| PartyDPS | 2 | DPS de grupo (nível, classe); exige equipamento | 0x4804B0 | 0x61DA90 |
| PartyHP | 2 | HP de grupo (nível, classe) | 0x480500 | 0x61DBD0 |
| PartyMP | 2 | MP de grupo (nível, classe) | 0x4805B0 | 0x61DB30 |
| PetLevel | 0? | Nível do pet do ator | vf+0xEC, pet+0x3C4 | 0x61D380 |
| PetLevelUp | 0? | Sobe o nível do pet do conjurador | 0x65F2E0 vf+0xB0 | 0x61FAC0 |
| PlaySound | 1+ | Toca som | 0x4014E0 vf+0x24 | 0x753D30 |
| Points | 0? | Pontos de combo (máx. 5) | ator+0x3E0 | 0x61DD10 |
| PosCheck | 3+ | Se a posição está dentro do raio (x; y; cena; raio) | ator+0x7F8, +0x810 | 0x625150 |
| PosCheckClt | 3+ | Versão local de PosCheck | 0xAAAFF0 | 0x753AB0 |
| PresentAddEffect | 1+ | Adiciona efeito visual no ator | 0x811A70 | 0x755D00 |
| PresentPlayPose | 1+ | Toca animação/pose no ator | 0x811A70 | 0x753C70 |
| PVEPoint | 0? | Pontos PVE do jogador | ator+0x17C4 | 0x61D7F0 |
| Random | 1..2 | Inteiro aleatório em [0;a] ou [a;b] | 0xA0B700 | 0x604E50 |
| ReceiveMsg | 1..3 | Exibe mensagem no canal indicado | 0x40BB40, ui | 0x61D010 |
| RelationMaxIntimateByType | 1 | Intimidade máxima por tipo de relação | vf+0x48 | 0x629A10 |
| RelationMemberCnt | 1 | Membros de uma relação | 0x736B80 vf+0x40 | 0x6298D0 |
| RelationMinIntimateByType | 1 | Intimidade mínima por tipo de relação | vf+0x44 | 0x629970 |
| RemoveEffect | 1+ | Remove efeito por id | 0x5D3DB0 | 0x6205A0 |
| RemoveFromHateList | 0..1? | Remove o conjurador/ator da lista de ódio | vf do NPC | 0x623360 |
| RemoveItem | 2+ | Remove item (id; quantidade) | bolsa ator+0x838, 0x582730 | 0x622950 |
| RemoveLineupSkill | 1+ | Remove skill de formação | 0x5CB450 | 0x6283E0 |
| RemoveMasterEffects | 1+ | Remove efeito do dono | 0x445A30, 0x5D3DB0 | 0x6207F0 |
| RemoveMoney | 1..2 | Tira dinheiro (tipo opcional) | 0x4448C0 / 0x444BB0 | 0x622150 |
| RemoveSpecialEffects | 1+ | Remove efeitos especiais do tipo | 0x5DE3C0 | 0x6206E0 |
| RemoveTitle | 1 | Remove um título | 0x46BCA0 | 0x621F60 |
| ResetModel | 0? | Restaura o modelo | vf+0xB8 | 0x6235C0 |
| Ride | 0? | Monta usando o item em liberação | 0x450000(item+0x58) | 0x625E00 |
| RideSpeedRate | 2+ | Taxa de velocidade da montaria (dividida por 100) | 0x44E5C0 | 0x61E520 |
| SafeNpcId | 0? | Id do NPC, 0 se não houver | vf+0x150 | 0x61F790 |
| SceneType | 0? | Tipo da cena do ator (0 sem cena) | ator+0x7F8, 0x706100 | 0x61D300 |
| SeeSkillHide | 1+ | Liga ver skill escondida | ator+0xF15 | 0x629420 |
| SelfAttLevMinusTargetLev | 0? | Nível do próprio (ctx+0xC0) menos nível do ator | 0x447A80, +0x3C4 | 0x625550 |
| SelfGodLevel | 0? | Nível divino do ator | ator+0x3E8 | 0x624F40 |
| SelfLevel | 0? | Nível do conjurador | liberação+0x108 +0x3C4 | 0x624F00 |
| SelfPoints | 0? | Pontos de combo do jogador local | 0x767120 +0x3E0 | 0x7537E0 |
| SelfWeaponLevel | 0? | Nível da arma do jogador local | +0x83C | 0x7541D0 |
| SetAntiInsultType | 1 | Tipo anti-insulto (stub no cliente) | nada | 0x623190 |
| SetAttrib | 2 | Grava atributo pelo nome | 0x5F9760 | 0x628DC0 |
| SetCanBeSeen | 0? | Define visibilidade (negação desliga) | 0x458310 | 0x61EF30 |
| SetForbidReviveTime | 1 | Define tempo de reviver proibido | ator+0xEB4 | 0x622FB0 |
| SetGodState | 1 | Define estado divino | 0x4585C0 | 0x621B20 |
| SetGuildUserDataInt | 2+ | Grava inteiro de dado de usuário da guilda | 0x456620 | 0x627240 |
| SetKillBind | 1 | Liga/desliga ligação ao matar | ator+0xEBC | 0x6230F0 |
| SetKillReplaceModel | 1 | Define modelo de substituição ao morrer | ator+0xEB8 | 0x623050 |
| SetModel | 1+ | Troca o modelo | 0x448970 | 0x6234C0 |
| SetUiText | 2+? | Define texto de um controle | 0xBDDC90 | 0x755BC0 |
| SetUserDataInt | 1.. | Grava dado de usuário inteiro | chave, índice | 0x62ACE0 |
| Sex | 0? | Sexo do ator | ator+0xD5 | 0x61D220 |
| ShenLongFlag | 0? | Bandeira ShenLong (stub: falso) | nada | 0x62A980 |
| ShowObjectHelpHint | 2 | Mostra dica presa a um objeto | 0x733780 | 0x755650 |
| ShowUiHelpHint | 3+ | Mostra dica de ajuda na interface | textos e números | 0x753850 |
| SkillAddCdTime | 2+ | Soma ao modificador CdTime da skill | objeto 0x5D6660/0x5E1490 +0x00 | 0x61C880 |
| SkillAddCriticalDamage | 2+ | Soma ao dano crítico da skill | modificador +0x1C | 0x61CF50 |
| SkillAddCriticalRate | 2+ | Soma à taxa de crítico da skill | modificador +0x18 | 0x61CE80 |
| SkillAddDamage | 2+ | Soma ao dano da skill | modificador +0x14 | 0x61CDC0 |
| SkillAddLoadingTime | 2+ | Soma ao modificador LoadingTime da skill | modificador +0x08 | 0x61CA00 |
| SkillAddMaxTargetCount | 2+ | Soma ao máximo de alvos | modificador +0x0E | 0x61CB80 |
| SkillAddMaxTargetRange | 2+ | Soma ao alcance máximo | modificador +0x10 | 0x61CC40 |
| SkillAddPreTime | 2+ | Soma ao modificador PreTime da skill | modificador +0x04 | 0x61C940 |
| SkillAddSpecialCriticalRate | 2+ | Soma à taxa de crítico só em caso especial (conjurador com efeito exigido, liberação de item) | 0x5D1D10, modificador +0x18 | 0x629090 |
| SkillAddTargetRadius | 2+ | Soma ao raio de alvo | modificador +0x12 | 0x61CD00 |
| SkillAddUseMp | 2+ | Soma ao custo de MP da skill | modificador +0x0C | 0x61CAC0 |
| SkillHide | 1+ | Liga esconder skill (ou valor dado); negação desliga | ator+0xF14, evento | 0x629350 |
| SkillLevel | 1+ | Nível da skill (nível do registro + DAT_01068A20) | 0x5D48C0, +0x14 | 0x61E100 |
| SkillMax | 1+ | Texto "máximo" da skill | skill +0x45C | 0x61E260 |
| SkillMin | 1+ | Texto "mínimo" da skill | skill +0x440 (0x5CB450) | 0x61E1B0 |
| SkillSaveTargetObjId | 0? | Grava o alvo da skill no ator | liberação+0x11C, +0x130==1 | 0x629250 |
| StoneBaoji1Dam | 1+ | Bônus de dano crítico de pedra nas 7 escolas | jogador+0x1E8+i*4 | 0x62AA00 |
| StudyNeedItem | 2+ | Item exigido para estudar skill/receita | cache 0x6061E0 | 0x635110 |
| TakeBus | 1+ | Embarca em transporte (rota id) | 0x44E6B0 | 0x628980 |
| TodayGuildContribute | 0? | Contribuição de hoje (zera na virada do dia) | membro+0x70/+0x74 | 0x626B90 |
| TodayGuildContributeLeft | 0? | Quanto ainda pode contribuir hoje | membro+0x74 | 0x626C80 |
| ToggleEffect | 1+ | Liga ou desliga o efeito | 0x5D1D10, 0x5D3DB0 ou 0x6201E0 | 0x620620 |
| UiHide | 1? | Esconde a janela | vf+0x64 | 0x755590 |
| UiShow | 1+ | Mostra a janela | 0xBE1080 | 0x7554D0 |
| UiVisible | 1+ | Se a janela está visível | 0xBDDC90 | 0x7553F0 |
| UltraHeal | 0? | UltraHeal total | ator+0x2C4+0x2C8 | 0x61DC70 |
| UnRide | 0? | Desmonta | 0x44A470 | 0x62ABE0 |
| username | 0? | Nome do jogador local | +0xBC | 0x754250 |
| userparty | 0? | Nome da classe do jogador local | 0x483F80(+0xD4) | 0x754B60 |
| userpartyindex | 0? | Índice da classe do jogador local | +0xD4 | 0x753820 |
| UserPkState | 0? | Estado PK do jogador (0..2) | 0x695C70 | 0x61E490 |
| WeaponLevel | 0? | Nível da arma equipada, limitado pelo nível efetivo do item | ator+0x83C+5, 0x443E60 | 0x61DD80 |
| WeaponType | 0? | Tipo da arma equipada (0 sem) | ator+0x83C, 0x5C73B0 | 0x61D5A0 |
| WeaponTypeCheck | 1+ | Se a arma é de um dos tipos | 0x5C73B0 | 0x6252A0 |
| WeekTask | 1+ | Estado de tarefa semanal | datas, dados de usuário | 0x62AEA0 |

<!-- FIM-CATALOGO -->
