# Tabelas `.dat` do `data.evp` — formato e CSVs decodificados (21/12/2026)

Cliente `client.exe` ver. 6403. Tudo abaixo foi **observado** no binário e nos arquivos; o que é
inferência está marcado. Só leitura: nada foi escrito no jogo.

## Onde estão

Pacote `data.evp`, pasta `local\common\table\` (`item.dat`, `skill.dat`, `effect.dat`, `task.dat`,
`npc.dat`, `model.dat`, `npc_rebirth.dat` e outras; 54 classes `CGameResTable*` no total).
Entradas de tipo 1 do pacote vêm **cruas** (sem TEA nem zlib); as de tipo 5 vêm TEA + zlib
(leitor: `blazesbot/core/grade_andavel.py`, `_abrir`).

## Formato do arquivo

1. Cabeçalho: `00 00 <len> <nome da classe>` (ex.: `CGameResTableNpc`).
2. `u32` versão (= 1) e `u32` quantidade de registros.
3. Por registro, o `Serialize` real da classe do registro, no modo leitura: `u8/u16/u32` crus,
   textos como `u32 tamanho + bytes` (função 0xA43A20), listas como `u32 n + n × valor`,
   expressões `CExpr` (árvore de fórmula) com tag.
4. O arquivo é consumido **exatamente**: item 7.326.509 de 7.326.509 bytes, skill 825.003,
   effect 942.679, task 798.040, npc 2.875.571, model 582.711 (sem sobra).

Serializadores decompilados (em `dados/c/`): Npc `0x565170`, Skill `0x555190`, Item `0x51AB00`,
Effect `0x4A2300`, Task `0x55F620`.

## Como foi decodificado (duas vias que concordam)

- **Emulação do código real do exe** (Unicorn, `scripts/dat_emu.py` + `dat_extrair.py`): roda a
  `Serialize` verdadeira e registra cada leitura do fluxo. Gera os 6 CSVs.
- **Leitura manual do `npc.dat`** (`scripts/dat_npc.py`, seguindo o decompilado de `0x565170`).
  Conferência cruzada contra o emulador: `ID`, `ModelID`, `Lev`, `HP`, `Name` batem em
  **5871 de 5871** registros (`scripts/dat_conferir.py`).

Nomes de coluna vêm dos leitores de CSV do próprio exe (cada coluna do CSV de origem tem nome e
deslocamento no registro). Coluna sem nome fica `f_<deslocamento>` (ex.: `f_0220`); o deslocamento
é o do campo no objeto em memória.

## O que saiu (`dados/tabelas/dat/`)

| tabela | registros | colunas | com nome | com dado |
|---|---|---|---|---|
| item | 10.263 | 211 | 68 | 124 |
| skill | 1.503 | 139 | 83 | 96 |
| effect | 1.864 | 148 | 34 | 56 |
| task | 2.219 | 103 | 19 | 83 |
| npc | 5.871 | 154 | 50 | 119 |
| model | 2.527 | 41 | 33 | 37 |

Mais `_colunas_<t>.tsv` (coluna, id interno, tipo, deslocamento, endereço do código que lê) e
`_nomes_<t>.tsv`. `npc_rebirth` foi lido pelo emulador (pkl), sem CSV nomeado.

## Achados que importam

- **Fórmulas são texto de árvore.** Skill e effect trazem `CExpr`; no CSV aparecem como
  `(18:AddEffect - (1A 17:424 ...))`. Ex.: a skill 455 soma `PartyHP × 0.25` a um efeito e escala
  `SelfSkillLevel × 0.1`. Dá para ler o dano e a cura de cada skill sem rodar o jogo.
- **Nomes de skill e item não estão no `.dat`.** A coluna `Name` vem vazia; o texto fica numa
  tabela de strings, ligada por chave (inferência: NPC mostra `table_npc_NNNNN` quando a chave
  não resolve).
- **NPC:** `ID`(+4), `Lev`, `HP`, `MP`, `Dam`, `Dodge`, `Arm`, `AttRange`, `AttSpeed`, `MovSpeed`,
  `Exp`, `Home`, `DropType`, `EffectResist`, `ShowBoss`, `NotShowInMiniMap`. **`MoveRange`, `ViewRange`,
  `ControlRange`, `Courage`, `IsBoss`, `Circle` (respawn), `PatrolPath`, `Underling` NÃO estão no `npc.dat`:**
  estão em `npc_rebirth.dat` (5.477 registros, 146 `IsBoss`, chave `npcId`). Ver [`dat_colunas.md`](dat_colunas.md).
- **Skill:** recarga = `CDTime` (ms) e `PublicCDTime`; **`LoadingTime` não é tempo (é flag 0/1)**
  (correção da rodada 3). Também `SkillCareer`, `SkillMaxLevel`, `UseMp`, `TargetCount`, `TargetRange`,
  `DamageMin/Max`, `IsPassive`, `IsRide`, `bDungeonOnly`. Insumo para "skill pronta" por memória.
- **Effect:** `m_Type`, `m_Level`, `m_pTrigger_*` (gatilhos por acerto, crítico, parry, esquiva,
  morte), `m_bHide`, `m_bNotShowInfo`. Inferência, não provada: o `m_bHide`
  seria a origem do filtro de efeito escondido que a memória viva mostra em `[classe+0x9A5]`.
- **Task:** `accept_min_lev`/`accept_max_lev`, `time_limit`, `day_num`, `related_npcid`,
  `related_npcnum`, `once`: quem dá a quest, para qual nível, quantas vezes por dia.
- **Model:** `modelRadius`, `moveSpeed`, `moveType` (raio do corpo, usado em alcance).

## O que falta

- As outras 48 tabelas **não são `.dat`**: o cliente as lê de CSV puro do pacote; ver [`dat_geral.md`](dat_geral.md) e [`dat_tabelas.md`](dat_tabelas.md). `npc_rebirth` está feito.
- Colunas `f_xxxx` sem nome em cada tabela (a maioria zerada; as com dado estão em `_colunas_*.tsv`).
- Textos: ficam em `local\euramerican\language\*.csv` ([`textos.md`](textos.md)); 4.205 itens sem nome em qualquer CSV.
- Nada disto foi ligado ao bot; qualquer uso exige prova ao vivo (regra do projeto).

## Scripts

`dat_extrair.py` (tudo), `dat_emu.py` (emulador), `dat_loaders.py`/`dat_nomes.py`/`dat_sites.py`
(nomes e sítios de leitura), `dat_cru.py` (tira o `.dat` do pacote), `dat_npc.py` + `dat_conferir.py`
(leitura manual e conferência), `dat_resumo.py` (estatística). O passo antigo `dat_nomear.py` foi
sobrescrito por engano em 21/12/2026; seus `_nomes_*.tsv` seguem válidos.
