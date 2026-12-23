# Frente ENTIDADES: layout em memória de jogador, NPC, bolsa, equipamento, skills, time e pets (client.exe ver.6403)

Data: 21/12/2026. Trabalho 100% estático (desmontagem com capstone, RTTI, strings, funções Lua `ui*`). Nenhum processo foi lido.
Legenda: **OBSERVADO** = vi a instrução/string no exe. **INFERIDO** = deduzido de padrão. **DESCONHECIDO** = não resolvido.
Comparação com `docs/PONTEIROS.md`: **CONFIRMADO** (bate), **NOVO** (não consta), **CONFLITO** (discorda).

Arquivos: `dados/entidades/offsets.tsv` (515 linhas: classe, offset, tipo, nome, evidência, confiança, ponteiros),
`dados/entidades/acessos_<classe>.tsv` (acessos brutos `[this+off]`), `linha_<VA>.txt` (cronologia string/offset/call de cada getter Lua),
`virtuais_<classe>.txt` (vtables com o corpo dos virtuais), scripts `scripts/entidades_*.py`.

## 1. Como foi obtido (e o que isso limita)

1. `entidades_acessos.py`: desmonta cada virtual das vtables de `CGameCreature/CGameUser/CGameNpc/...` e seus construtores, segue `this` (ecx e cópias), e lista `[this+off]` com tamanho, leitura/escrita e uso como float. Heurística linear, sem fluxo de controle. Gera as linhas `campo_0xNNN` (confiança baixa).
2. `entidades_linha.py`: para um getter Lua, mostra a ordem "string empurrada -> `[reg+off]` lido -> call". Casa a chave Lua (`'Hp'`, `'Money'`...) com o offset. **Cuidado:** a ferramenta também mostra deslocamentos de vtable (`mov eax,[edx+0xF4]; call eax`) como se fossem campos; conferi os casos suspeitos (`+0xF0/+0xF4` de `uiUserGetCurrent*PetInfo` são slots virtuais, não campos).
3. Melhor fonte de nomes: **`UserAttrLoadFromDict` (0x472FE0) e `UserAttrSaveToDict` (0x476D60)**. O cliente carrega e grava o jogador a partir de um dicionário com chaves em texto (`'dbid'`, `'money'`, `'hp'`, `'dscore_pvp'`...); cada chave grava um offset de `CGameUser`. As mensagens de erro `user %s UserAttrLoadFromDict failed!` (0xE8C2CC) e `...SaveToDict failed!` (0xE8C754) ancoram as duas funções. Linhas `dict:<chave>` no TSV vêm daí; o bloco de uma chave pode agrupar campos vizinhos (confiança baixa/média).

## 2. Hierarquia RTTI e tamanhos [OBSERVADO]

    EvObject
     +- CGameObject      vt 0xE8BCB0 (12 virtuais)
         +- CGameCreature  vt 0xE8B2E4 (101 virtuais; classe quase abstrata: os virtuais 41..100 são `xor eax,eax; ret`)
              +- CGameUser   vt 0xE8C0D4 (103)   jogador local e remotos
              +- CGameNpc    vt 0xE9FE44 (110)   mob, NPC, pet, fada, chefe
    Apresentação (desenho): CPresent -> CPresentCreature (0xEBDD5C) -> CPresentUser (0xEBE794) / CPresentNpc (0xEBE3D4); BlsObjActor
    Partes do jogador: CItemBags (0xE9285C), CCreatureEquipments (0xE94BD8), CSkillContainer (0xE957DC), CObjectAction (0xE8A7D0) -> CAction (0xE8A180)

Tamanho da instância (push imediato antes do `call ctor` nos chamadores):
- `CGameUser`: **0x1888 (6280)** nos 4 chamadores de 0x4713C0. OBSERVADO.
- `CGameNpc`: **0x1090 (4240)** (ctor 0x655BC0). OBSERVADO (1 chamador).
- `CGameCreature` (parte comum): 0xF28 (3880) aparece 3x antes do ctor 0x44E9E0; é o tamanho que o construtor zera. INFERIDO.
- `CPresentUser` 980, `CPresentNpc` 996, `CPresentCreature` 980/996. OBSERVADO.
- `CGameSystemPetClt` 320. `CItemContainer` 360.

Slots virtuais úteis (CGameCreature e derivados) [OBSERVADO em `virtuais_*.txt`]:

| slot | +off | função |
|---|---|---|
| 24 | +0x60 | "ao morrer" (0x44B3A0): `E30=1`, `E34=E38=relógio` (mundo.md) |
| 25 / 26 | +0x64 / +0x68 | reviver (0x4457E0) / "morto e cadáver vencido" (0x4457C0) |
| 42 / 43 / 44 | +0xA8 / +0xAC / +0xB0 | `IsUser` / `IsUserPet` / `IsNpc` (Lua `IsUser`,`IsUserPet`,`IsNpc` saltam para esses slots) |
| 45 / 46 | +0xB4 / +0xB8 | NPC: `[+107A]` / "tem linha de tabela" (`[+F2C]!=0`) |
| 58 / 59 | +0xE8 / +0xEC | jogador: resolve entidade do pet de combate (`[+10A4]`) / não-combatente (`[+10A8]`) |
| 60 / 61 | +0xF0 / +0xF4 | jogador: devolve `[+10A4]` / `[+10A8]` |
| 54 / 55 | +0xD8 / +0xDC | jogador: grava `[+10A4]` / `[+10A8]` |
| 80 / 82 | +0x140 / +0x148 | NPC: grava/lê `[+F58]` (id do alvo/dono secundário) |
| 68 / 73 | +0x110 / +0x124 | NPC: grava `[+F9C]` / lê `[+FAC]` (dono) |

UTILIDADE PARA O BOT: `IsUser/IsUserPet/IsNpc` por vtable (+0xA8/+0xAC/+0xB0) e `+0xF9C` = "pet de jogador" dão classificação de entidade sem comparar vtable por endereço; a lista do gerente (`[0x1144BEC]+0x160`) já entrega as entidades.

## 3. Jogador e criatura: campos com evidência

Tabela completa (inclui 300+ campos sem nome) em `offsets.tsv`. Aqui, só o que tem nome. "Pont." = comparação com PONTEIROS.

### 3.1 Identidade, nome, posição
| off | tipo | campo | evidência | pont. |
|---|---|---|---|---|
| +0x08 | u32 | id do objeto | Lua `GetObjectId` = `mov eax,[ecx+8]` (0x426230) | CONFIRMADO ent-01 |
| +0xB8..+0xD0 | std::string (pad4, buf16 em +0xBC, size +0xCC, cap +0xD0) | nome | `lea [esi+B8]` passado a funções de string; ctor grava size/cap | CONFIRMADO jog-02/03 |
| +0xD4 | u8 | `party` (seita; EV_PARTY_* FM1 QC2 BH3 XQ4 EM0) | dict `'party'`; Lua `Role` devolve +0xD4 e +0xD5 | NOVO |
| +0xD5..+0xD9 | u8[5] | `appearance` | dict `'appearance'` | NOVO |
| +0x7F8 | ptr | CGSScene (cena) | `uiGetMyInfo('Pos')`; Lua usa `[cena+0x154]` (altura) | CONFIRMADO map-02/03 |
| +0x810 / +0x814 | float | x / y | `fld [esi+810/814]`; dict `'map'` | CONFIRMADO jog-04/05 |
| +0x818 | float | z (altura) | `FloorHeight` lê 810/814/818 | **NOVO** |
| +0xF30/+0xF34 | u64 | `dbid` (guid) | dict `'dbid'`; Lua `DBId` | NOVO |
| +0xF44 | u32 | `pv` / Authority (privilégio) | dict `'pv'`; Lua `Authority` | NOVO |

### 3.2 Vida, mana, nível, atributos
Os atributos derivados são triplas `SAttr` de 0xC bytes: `{int base, int bonus, short pct}`. A função 0x4263A0 calcula `trunc((base+bonus) * pct / 100.0)`; o double 100.0 está em 0xF84BD8. OBSERVADO.

| off | campo | evidência | pont. |
|---|---|---|---|
| +0xDC/+0xE0/+0xE4 | MaxHp (base, buff, pct) | `uiGetMyInfo`, `uiNpcGetDataByObjectId`: `[DC]+[E0]`, `[E4]` | CONFIRMADO jog-11/12/13 |
| +0xE8 | PhyDamage | `uiGetMyInfo('PhyDamage')` `lea [esi+E8]` | NOVO |
| +0xF4 / +0x100 / +0x10C / +0x118 | Str / Dex / Wit / Con (0xC cada) | `uiGetMyInfo('Str'...)` `lea [esi+F4]; call 4263A0`; 0x457A10 subtrai de F8/104/110/11C o bônus dado pelo pet | **CONFLITO** com jog-14 (classe) |
| +0x178 +0x184 +0x190 +0x19C +0x1A8 +0x1B4 | armaduras Phy, Fire, Water, Poison, Bolt, Buddhist | `uiGetMyInfo` | NOVO |
| +0x264 +0x270 +0x27C +0x430 +0x43C | Parry, Dodge, Chit, CStrike, DisCriDam | `uiGetMyInfo` | NOVO |
| +0x288/+0x28C/+0x290 | taxa de regeneração (pct em +0x290: 100 em pé, 200 sentado) | 0x4475D0 lê a tripla; doc mede o pct | CONFIRMADO jog-16 (+ tripla nova) |
| +0x34C/+0x350/+0x354 | MaxMp | `uiNpcGetDataByObjectId` | NOVO |
| +0x37C/+0x380/+0x384 | MaxSp (2ª barra), par com +0x3DC | pet de combate (0x997460) | NOVO, baixa |
| +0x358 +0x364 +0x370 | triplas não nomeadas | 0x4475D0 | NOVO, baixa |
| +0x3B8 / +0x3BC | hp / mp atuais | Lua `Hp`,`MpSp`; dict `'hp'`,`'mp'` | CONFIRMADO jog-06/07 |
| +0x3C4 | level (u16) | dict `'level'` | CONFIRMADO jog-08 |
| +0x3C8 / +0x3CC | exp / nimbus (`Np`) | dict | CONFIRMADO jog-25/26 (o rótulo "xp secundária" é o nimbus) |
| +0x3C0, +0x3D0, +0x3D8, +0x3DC | pk, talent, tired, sp | dict `'pk'`,`'talent'`,`'tired'`; `MpSp` | NOVO |
| +0x3E0 / +0x3E4 | `Battle` (BreakPoint / SinPassive) | Lua `Battle` devolve [3E4] e [3E0]; 0x4458D0 zera | CONFIRMADO jog-22/23 |
| +0x3E8 / +0x3EC / +0x3F0 | God (nível de ascensão), GodExp, GodPower | Lua `God*` | NOVO |
| +0x410 / +0x414 | dinheiro / `bindmoney` | getters 0x444D00 / 0x444D10 | CONFIRMADO jog-19 / **NOVO** +0x414 |

Mirror: o bot usa cópias em `+0x3A0` (HP em 0x758, gold em 0x7B0, MaxMp em 0x6EC/0x6F0). A aritmética bate (0x3B8+0x3A0=0x758; 0x34C+0x3A0=0x6EC; 0x410+0x3A0=0x7B0), mas **nenhum virtual nem ctor das três classes acessa 0x690..0x7F4**. Quem escreve o espelho é outro código. DESCONHECIDO. O ctor do jogador grava +0x3A0 e +0x3AC.

UTILIDADE PARA O BOT: (1) `+0x414` (moeda atada) e `+0x1088` (dinheiro do banco), `+0x1110/+0x1114/+0x17C4` (pontos PvP/PvE) são leituras diretas hoje feitas por tela/Lua. (2) `+0xE30` morto (byte) e `+0xE34/+0xE38` (hora da morte / hora em que pode reviver) servem de gatilho de relogio de morte. (3) RISCO: o conflito do `+0xF4` precisa ser fechado ao vivo antes de qualquer decisão por classe; a classe da seita está em `+0xD4` (`party`).

### 3.3 Estado, ação, montaria, mundo
| off | campo | evidência | pont. |
|---|---|---|---|
| +0x838 | ptr CItemBags | `GodPractise`; 0x5822C0 | CONFIRMADO ven-05..07 |
| +0x83C | ptr CCreatureEquipments | Lua `uiItemGetEquipedItemInfoByObjectId` (0x968180) | **NOVO** |
| +0x840 | ptr CSkillContainer (vt 0xE957DC) | `uiSkill_GetMySkillMaskValueInfo` | NOVO (mundo.md) |
| +0x854 | u8 em batalha | vt[34]/[35] | CONFIRMADO jog-15 |
| +0x85C | relógio acumulado ms | vt[14] | CONFIRMADO jog-27 |
| +0x8B0 | id do **item** de montaria | 0x44A470 procura o id em `CItemBags` (0x583A60) e em `CCreatureEquipments` (0x5C6F80) | CONFIRMADO jog-17 (offset); sentido INFERIDO |
| +0x8B4 | "está montado" do cliente | Lua `IsRide` (0x426550) e `uiUserIsRide` (0x98C9B0): `cmp [obj+8B4],0; setne` | **NOVO / possível CONFLITO**: o bot usa +0x8B0 |
| +0x8C0 | ptr CObjectAction -> `[+8]` CAction -> `[+8]` tipo | Lua `IsSit` (0x445AF0): tipo == 2 | CONFIRMADO jog-16b |
| +0xE30 | u8 morto | Lua `IsDead` (0x426540) | NOVO (mundo.md) |
| +0xE34 / +0xE38 | `dietime` / `canrevivetime` (s Unix) | dict | NOVO |
| +0xE40/+0xE41/+0xE42 | `diepk`, `diemur`, `diedungeon` (como morreu) | dict | NOVO |
| +0xED0 | ação (1 = andando) | doc | CONFIRMADO jog-18 |
| +0xEF6 | tipo (NPC: 2 mob/NPC, 3 pet/fada) | switch em vt[44]/[51] | NOVO (mundo.md) |
| +0x864 / +0x86C | ponteiros para entidade (follow NPC / entidade ligada) | `uiUserGetFollowNpcInfo`; deref lê +0xBC/+0xD0 | NOVO, baixa |

Ações (`CAction+8`): 1 Practice, 2 Sit, 3 PlayPose, 4 PrePose, 6 Clear, 7 MoveTo, 8 SetPos, 9 Melee, 0xA Range, 0xB BeatenDown, 0xC Throw, 0xD Born, 0xE BusMoveTo, 0x10 Passive, 0x11 Fishing (mundo.md, conferido por mim com `CActionSit` etc. no RTTI).

UTILIDADE PARA O BOT: o cliente considera "montado" por `+0x8B4 != 0`, não pelo id do item em `+0x8B0`. Medir os dois ao vivo em montada, desmontada e logo após a morte (item de montaria continua no slot, mas o estado pode ter caído). Se divergirem, `+0x8B4` é a fonte que o próprio cliente usa para `uiUserIsRide`.

## 4. NPC / pet / fada (CGameNpc, 0x1090 bytes)

| off | campo | evidência | pont. |
|---|---|---|---|
| +0xEF6 | u8 tipo | vt[44]/[51] | NOVO |
| +0xF28 | u32 (get/set vt[83]/[84]) | 0x6556E0/0x6556F0 | NOVO, baixa |
| +0xF2C | ptr linha de `CGameResTableNpc` (dword[1] = TableId) | vt[46]/[85]; mundo.md ao vivo | NOVO |
| +0xF58 | id do alvo/dono secundário | vt[80]/[82] | NOVO |
| +0xF9C | u8 "é pet de jogador" | vt[43] (`IsUserPet`) | NOVO |
| +0xFAC | id do dono (jogador) | vt[73] | CONFIRMADO pet-01 |
| +0xFB0 | std::string (buf +0xFB4, size +0xFC4, cap +0xFC8) | vt[76] | NOVO, baixa |
| +0xFF8..+0x1004 | 4x s32: bônus de Str/Dex/Wit/Con que o pet dá ao dono | 0x457A10 subtrai do dono (+0xF8/+0x104/+0x110/+0x11C) | NOVO |
| +0x104D / +0x107A | u8 flags | vt[93] / vt[45] | NOVO, baixa |

Jogador, pets: `+0x10A4` = **id do pet de combate ativo**; `+0x10A8` = **id do pet não-combatente** (fada/pet pequeno). Slots 60/61 e 54/55 de `CGameUser`; Lua `uiUserGetCurrentCombatPetInfo` e `uiUserGetCurrentNonCombatPetInfo`. O PONTEIROS (pet-02) cita só `+0x10A8` como "pet ativo": offset CONFIRMADO, sentido refinado, e `+0x10A4` é NOVO.

Dados do pet pequeno (registro devolvido por `uiPet_GetMyPetDataInfo` 0x9B2BB0, não é entidade): level `+0x308` (u16), hp `+0x2FC`, mp `+0x320`, MaxHp tripla em `+0x20`, MaxMp tripla em `+0x2C0`. NOVO, confiança média.
Alvo/NPC via `uiNpcGetDataByObjectId` (0x947F00): nome `+0xB8`, nível `+0x3C4`, hp `+0x3B8`, MaxHp `+0xDC/E0/E4`, mp `+0x3BC`, MaxMp `+0x34C/350/354`; confere com o que o bot lê.

## 5. Bolsa, banco, equipamento [OBSERVADO]

- `CItemBags` (em `jogador+0x838`): `+0xC4` ponteiro da sentinela de uma `std::list` de bolsas (nó: `+0` next, `+4` prev, `+8` `CItemBag*`), `+0xC8` quantidade. `0x5822C0(i)` anda `i` nós a partir de `[[+C4]]`. CONFIRMADO em parte com `CHAIN_BAG_1` (`+0xC4,+0x0,+0x8`). Observação: `CHAIN_BAG_2/3` do bot usam `[head+4]`/`[head+8]`, que numa lista MSVC são `prev` e o valor da sentinela, não o 2º e o 3º nó. Funciona ao vivo segundo o doc, mas não é o caminho que o cliente usa (`0x5822C0`). DESCONHECIDO o motivo; vale reconferir com 3 bolsas.
- `CItemBag`: `+8` colunas, `+0xC` linhas, `+0x18` início de um vetor de entradas de 16 bytes (uma por coluna; fim em `+0x1C`); em cada entrada `+4` = início de `vector<CItem*>` indexado pela linha. Slot (col,lin) = `[[bag+0x18]+col*16+4][lin*4]`. Função `0x57FAE0`. OBSERVADO. `+0x10` (usado em `CHAIN_BAG_*`) não apareceu; DESCONHECIDO.
- Item (`CItem`, instância): `+0x58` ObjectId, `+0x5C` TableId (u16), `+0x5E` travado, `+0x60` tempo limite, `+0x64` bind, `+0x68` cor, `+0x6C` RandomLevel, `+0x6D` UpdateLevel (reforço), `+0x6E` SmithingLevel, `+0x74/+0x76/+0x78` encantamento/cor, `+0x7A/+0x7C` gemas, `+0x80/+0x84` validade das gemas, `+0x88` quantidade (u16), `+0x8C` NextUseTick (recarga do item), `+0x90` WeaponNimbus, `+0x94` falhas de forja. Fonte: `0x966B90` (`uiItemGetBagItemInfo*`), cujos nomes de chave ficam ao lado de cada leitura. Linha da tabela de classe do item: função `0x58E740(item)`; dela saem campos como nível máx. de update (`+0x40`) e nível de equipar (`+0x43`); `0x44A470` lê um bloco em `+0x88` da linha para montaria. INFERIDO, não decodificado.
- `CCreatureEquipments` (em `jogador+0x83C`): 19 slots de `CItem*` a partir de `+0x18` (índice 0..0x12); `0x5C6F60(i)` devolve o slot, `0x5C6F80(id)` procura por ObjectId. OBSERVADO. Parte 0 = arma (doc LUA-DO-CLIENTE).
- Banco: `CItemBank` (vt 0xEA431C, mesma base de `CItemContainer`, 360 bytes). Dinheiro do banco: `jogador+0x1088` (dict `bankmoney`). `uiBank_GetBankMoney` = 0x9186C0. Layout interno do banco não decodificado. DESCONHECIDO.

UTILIDADE PARA O BOT: `CItem+0x58` e `+0x5C` dão id e tabela do item sem Lua; `+0x88` é a quantidade; `+0x8C` é a recarga de item (poções) como tick. Venda por memória dependeria de ler a grade `CItemBag` (col, lin) e de `0x57FAE0`; hoje a venda usa imagem + cadeias `CHAIN_BAG_*`. RISCO: slot vazio é `nullptr` no vetor; ler o conteúdo exige filtrar (a heurística 0..200 do bot já faz isso).

## 6. Skills, efeitos, time

- `CSkillContainer` (em `jogador+0x840`): `+0x154` hash_map de skills (chave `id ^ 0xDEADBEEF` embaralhada com Lehmer 0x41A7/0xB14; `0x5D48C0(id)` busca; cabeça `+0x15C`, qtd `+0x160`; skill: `+0x10` flag recarga própria, `+0x12` id, `+0x18` tick final); `+0x1CC` hash_map de efeitos (cabeça `+0x1D0`, qtd `+0x1D4`; efeito: `+0` id, `+0x2C` linha da classe do efeito, `[linha+0x9A5]` oculto); `+0x23C/+0x240` recarga global (fim, duração 1000 ms). Tudo de mundo.md, e conferi o hash em 0x5D3480/0x5D48C0 e o uso em `uiSkill_GetMySkillMaskValueInfo` (0x9B4DE0) e `uiSkill_GetMyEffectInfo` (0x9B79C0). NOVO em relação a PONTEIROS.
- `jogador+0x1350`: estrutura `shortcut` (barra de atalhos salva), dict `'shortcut'`. Layout interno DESCONHECIDO. Os atalhos de skill por slot podem estar aqui; a Lua tem `uiSkill_UseTheSkillByIndex` (0x9B55E0).
- `CTeamData` = registro de membro do time, 0x88 bytes, vtable 0xE9EB5C em +0; cópia em 0x87B1E0: guid `+0x08/+0x0C`, nome std::string em `+0x10` (buf `+0x14`, size `+0x24`, cap `+0x28`), bytes/dwords em `+0x2C..+0x81`. No getter Lua `uiTeamGetMemberInfo` (0x98A730): id `+0x38`, vida = byte `+0x4C` x dword `+0x48`, mana = byte `+0x54` x dword `+0x50`, nível `+0x56`, efeitos ligados a `+0x5C`. **CONFLITO** com tim-05/06/08/09/10/14 do PONTEIROS (nome +0x08, max HP +0x34, max MP +0x3C, x +0x5C, y +0x60, nível +0x42): os offsets do PONTEIROS parecem relativos a outra base (o nome e o par x/y diferem exatamente por 0xC; max HP/MP e nível não seguem essa diferença). DESCONHECIDO qual base os dois lados usam; precisa de leitura ao vivo comparando as duas hipóteses. O objeto de time global (`0x0106D388`, +0x144 primeiro membro, +0x3D8 tamanho) não foi decodificado aqui.

## 7. Tudo o mais no `CGameUser` (nomes por dicionário)

Dos 204 campos exclusivos de `CGameUser` no TSV, ~70 têm nome por chave do dicionário. Exemplos úteis: `+0x890 dungeonid`, `+0x8BC busid` (ônibus), `+0x1088 bankmoney`, `+0x108C/+0x1090 ultraBag0/1`, `+0x10B0.. guild`, `+0x10F4 gcontrib`, `+0x1108/+0x110C dungeonteam`, `+0x1110 dscore_pvp`, `+0x1114 dscore_pve`, `+0x1118 pvpscore`, `+0x111C pvescore`, `+0x11B4 reputation`, `+0x130C lastlevuptime`, `+0x1314 onlinetime`, `+0x132C area`, `+0x1758 teacherpoint`, `+0x1764 healthy`, `+0x177C.. oneday*cnt`, `+0x17C4 pvepoint`, `+0x182A headpic`, `+0x182C fishexp`, `+0x182E fishingcnt`, `+0x1830 binddiamond`, `+0x1854..+0x1863 murder*`, `+0x186C extraMaan`, `+0x1870 userdataint`, `+0x1874..+0x1880 weaponmirage*`. As chaves `'password'` (bloco `+0x12DC..+0x1308`) e `'ip'/'ipsafe'/'ipptime'` (`+0xF4C..+0xF54`) são campos de salvar o personagem; **não** li valores (só o layout) e **não** documentei nada que sirva para credencial.

## 8. Comparação com `docs/PONTEIROS.md`

CONFIRMADO por código: jog-02/03/04/05/06/07/08/11/12/13/15/16(+0x290 é o pct)/16b/17(offset)/18/19/22/23/25/26/27, ent-01..04/09, map-02/03, ven-05..07 (em parte), pet-01, pet-02 (offset).
NOVO relevante: +0x818 z; +0x414 moeda atada; +0x83C equipamento; +0x840 skills (mundo.md); +0xE30..E42 morte; +0x8B4 "montado" do cliente; +0x10A4 pet de combate; `CItem` inteiro; `CItemBag`/`CItemBags` layout; `SAttr` (fórmula); dicionário do jogador.
CONFLITO (resolver ao vivo): (a) `+0xF4` = classe (PONTEIROS, FaustoBot, 11 contas) × Str base (código); (b) membro do time (tim-05/06/08/09/10/14); (c) possivelmente `+0x8B0` × `+0x8B4` para "montado".
Não explicados pelo estático: `+0x254` (velocidade, FaustoBot), `+0x494`, `+0x808/+0x80C/+0x868/+0x86C/+0x9A4` (ponteiros legados de seleção), espelho `0x690..0x7F4`, e o global `0x115CB80` (TARGET_ID): quem o escreve não foi localizado (o setter `uiUserSetTarget` 0x98F400 passa por camadas virtuais da UI). DESCONHECIDO.

## 9. Pendências (todas ao vivo)

1. Ler `+0xF4`, `+0xD4` e `+0x494` em contas de classes conhecidas; ler `+0xF4..+0xFC` como tripla Str; conferir a fórmula `(base+bonus)*pct/100` contra o painel.
2. Ler `+0x8B0` e `+0x8B4` montado/desmontado/morto.
3. Ler um membro do time pelos dois modelos de base e comparar com `uiTeamGetMemberInfo`.
4. Ler a grade `CItemBag` (col,lin) e conferir id/tabela/quantidade de itens conhecidos; testar `CHAIN_BAG_2/3` contra `0x5822C0`.
5. Identificar quem escreve o espelho `+0x3A0` e o global do alvo.
6. Estrutura `shortcut` (`+0x1350`) e `CItemBank` por decompilação (Ghidra) ou leitura.

## 10. Limitações

Heurística de aliases lineares e sem fluxo; `campo_0xNNN` pode incluir leituras de outro objeto passadas por ponteiro. Offsets > 0xF28 em `CGameCreature` são ruído (a classe não passa disso). Nada foi lido de processo; confiança "alta" só onde há instrução ou chave de texto explícita.
