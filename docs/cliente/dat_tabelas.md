# Catalogo das tabelas CGameResTable* (client.exe 6403) - verificado em 21/12/2026

Somente leitura de data.evp e client.exe. Verificador: `scripts/ver_csv.py`, `ver_semantica.py`, `ver_rebirth.py`, `ver_catalogo.py` (Python 3.10). Saida bruta: `ver_csv.tsv`, `ver_csv_amostras.txt`.

## Resumo

- **54 classes + CNpcRebirthTable.** OBSERVADO: so 6 tem formato `.dat` (Effect, Item, Model, Npc, Skill, Task): decodificadas, bytes lidos == tamanho do corpo.
- **As outras 48 nao tem formato binario a decifrar.** O Serialize delas e stub (`ret 4`); o jogo le **CSV puro** do data.evp. Portanto 'ler as 48 tabelas' = abrir os CSV (feito: `dados/tabelas/csv/`). Nao ha CSV novo em `dados/tabelas/dat/`.
- **Fecham:** 6 .dat + CNpcRebirthTable (agora COMPLETA: 5477 registros, cabecalho 5477, ids unicos, 146 IsBoss, 5450 ids em npc.csv; o 'parcial' do `dat_geral_status.tsv` esta desatualizado) + 41 CSV reabertos do pacote e conferidos.
- **Nao fecham (6): CSV ausente do pacote** (string existe no exe, arquivo nao esta no data.evp): Gift, GiftBag, Lineup, LineupPos, StoneExp, TrafficAutoWalk. Hipotese nao testada: o servidor entrega ou o recurso foi removido desta versao.
- **LanAgent (1):** nao e tabela; carrega os 10 CSV de `language\` (textos.md).
- **CORRECAO relevante:** o numero de `registros` do `dat_geral_status.tsv` era 'linhas - 1' e errava em 37 das 41 CSV, porque a maioria tem 2 ou 3 linhas de cabecalho (tipo, nome chines, nome ingles). Contagem real: coluna 'registros reais' abaixo. Quem le o CSV deve pular as linhas de cabecalho ate a linha de nomes em ingles (tem `ID`/`STRID` na 1a coluna).
- **Duvidosos (nada refutado, mas anote):** (a) quantidade de cabecalho por tabela e INFERIDA por heuristica (ultima linha so-ASCII sem numero nas 6 primeiras); o loader do exe nao foi lido para confirmar o salto de linhas; (b) mapeamento classe->arquivo e INFERIDO pelo nome; para Dungeon e RelationIntimate existe `local/common/table/` e `local/euramerican/table/` (Dungeon: 4 e 4 linhas, conteudo igual no ID/nome; Relation: 4 e 4, linhas Lev diferem), nao se sabe qual vence; (c) colunas totalmente vazias sao normais (comentario/reservado), nao truncamento: nenhuma linha tem menos celulas que o cabecalho; (d) Exp tem 99 niveis (1..99), GodExp 100.
- **Sentido do jogo (OBSERVADO nos dados):** Exp: niveis e exp estritamente crescentes (nivel 99 = 3.475.686.030 exp). Ectype: 27 instancias, ReqLev 1..86. Candidatas as caves do projeto, **INFERIDO por nivel e nome, nao provado**: ID 2 `ciyunsihuanxidian` ReqLev 25 (HH), ID 7 `yaorendongfufuben` ReqLev 45 (BC), ID 13 `yinfengdong` ReqLev 65 (CWC). Force: ids de faccao 1,2,3,11..; Dungeon: 4 entradas de evento, nenhuma e cave.
- **Falta:** nomes de coluna em ingles ja estao nas linhas de cabecalho dos CSV (nao faltam); falta ler os loaders dos exes para confirmar tipos/validacao, e provar ao vivo qualquer uso pelo bot. Ver RODADA3.md.

Legenda de estado: ok = decodificado e fechado; csv_ok = CSV reaberto do pacote, copia identica, linhas contadas; sem_arquivo = ausente; nao_e_tabela.

## Actor
- classe: `CGameResTableActor`; arquivo: `local/common/table/actor.csv` (gbk); estado: **csv_ok**; registros reais: **10** (status antigo: 11); linhas de cabecalho: 2; colunas: 18 (vazias em todas as linhas: 4)
- colunas: `ID`, `ModelID`, `CareerName`, `PartyID`, `BornScene`, `BornPosition`, `Dress`, `Glove`, `Shoes`, `Weapon`, `ItemBag`, `ItemEx`, `SubTrump1`, `Skill`, `AddShortcut`, `Readme`, `HomeStoneNpcId`, `Remark`
- significado: Classes jogaveis: modelo, cena e posicao de nascimento, equipamento e skills iniciais, atalhos. (INFERIDO por colunas e amostra)
- utilidade para o bot: Pouca: so personagem novo. BornScene/Position servem de referencia de spawn.
- CSV: `dados/tabelas/csv/common/table/actor.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## AiPriority
- classe: `CGameResTableAiPriority`; arquivo: `local/common/table/ai_cmd_info.csv` (utf-8); estado: **csv_ok**; registros reais: **7** (status antigo: 7); linhas de cabecalho: 1; colunas: 5 (vazias em todas as linhas: 0)
- colunas: `ID`, `Enum`, `ExePri`, `QuePri`, `OnlyExec`
- significado: Prioridade de execucao/fila dos comandos de IA do cliente (AI_Attack, AI_MoveTo, AI_Follow, AI_Bus...). (INFERIDO por colunas e amostra)
- utilidade para o bot: Entender o que o cliente faz ao clicar para andar/atacar: MoveTo (pri 1, exclusivo) vence Attack (4).
- CSV: `dados/tabelas/csv/common/table/ai_cmd_info.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## AttribAddtion
- classe: `CGameResTableAttribAddtion`; arquivo: `local/common/table/attrib.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **1900** (status antigo: 1901); linhas de cabecalho: 2; colunas: 55 (vazias em todas as linhas: 2)
- colunas: `ID`, `Desc`, `FactorParty`, `FactorType`, `FactorSubType`, `FactorColor`, `ValueRate`, `pPhyArmor`, `pMAttr`, `pCon`, `pStr`, `pDex`, `pWit`, `pItemLevel`, `pTrumpMaxUpdateLevel`, `pItemNeedLevel`, `pTrumpSuperLevel`, `pDodge`, `pCriticalHit`, `pParry`, `pHpRecover`, `pMpRecover`, `pDodgeRate`, `pCirticalHitRate`, `pParryRate`, `pMagicArmor1`, `pMagicArmor2`, `pMagicArmor3`, `pMagicArmor4`, `pMagicArmor5`, `pMaxHpRate`, `pMagicDam1`, `pMagicDam2`, `pMagicDam3`, `pMagicDam4`, `pMagicDam5`, `pDamAbsorb1`, `pDamAbsorb2`, `pDamAbsorb3`, `pDamAbsorb4`, `pDamAbsorb5`, `pCStrike`, `pDisCriDam`, `pMaxHp`
- significado: Afixos de atributo de equipamento (nivel de item x cor): formulas ItemGet* por atributo. (INFERIDO por colunas e amostra)
- utilidade para o bot: Avaliar bonus de drop. Nao muda decisao de venda hoje.
- CSV: `dados/tabelas/csv/common/table/attrib.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## BusDots
- classe: `CGameResTableBusDots`; arquivo: `local/common/table/bus_dots.csv` (gbk); estado: **csv_ok**; registros reais: **23** (status antigo: 24); linhas de cabecalho: 2; colunas: 3 (vazias em todas as linhas: 1)
- colunas: `ID`, `BusPath`
- significado: Pontos do trajeto de cada rota de transporte (carruagem/voo). (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta; ajuda a prever tempo de viagem.
- CSV: `dados/tabelas/csv/common/table/bus_dots.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## BusPath
- classe: `CGameResTableBusPath`; arquivo: `local/common/table/bus_path.csv` (gbk); estado: **csv_ok**; registros reais: **24** (status antigo: 26); linhas de cabecalho: 3; colunas: 17 (vazias em todas as linhas: 4)
- colunas: `ID`, `Name`, `BusDotsId`, `StrModel`, `RidePose`, `RideScale`, `MoveSpeed`, `MoveType`, `PoseSpeed`, `IsFly`, `NeedMoney`, `NeedMinLev`, `NeedMaxLev`, `NpcId`, `NeedParty`, `TakeCondition`, `TakeFailed`
- significado: Rotas de transporte: modelo da montaria de voo, velocidade, preco, nivel, NPC, condicao. (INFERIDO por colunas e amostra)
- utilidade para o bot: Travessia por transporte: NpcId do despachante, custo e faixa de nivel.
- CSV: `dados/tabelas/csv/common/table/bus_path.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## BusStation
- classe: `CGameResTableBusStation`; arquivo: `local/common/table/bus_station.csv` (gbk); estado: **csv_ok**; registros reais: **0** (status antigo: 1); linhas de cabecalho: 2; colunas: 6 (vazias em todas as linhas: 6)
- colunas: `ID`, `Name`, `BusBeginPoint`, `BusLines`, `BusEndPoints`
- significado: Estacao de transporte. Vazia no pacote (so cabecalho). (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/common/table/bus_station.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## CalendarEventType
- classe: `CGameResTableCalendarEventType`; arquivo: `local/common/table/calendar_event_type.csv` (gbk); estado: **csv_ok**; registros reais: **14** (status antigo: 15); linhas de cabecalho: 2; colunas: 3 (vazias em todas as linhas: 1)
- colunas: `ID`, `Texture`, `Desc`
- significado: Tipos de evento do calendario (so textura do icone). (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/common/table/calendar_event_type.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## DeadPunish
- classe: `CGameResTableDeadPunish`; arquivo: `local/euramerican/dead_punish.csv` (gbk); estado: **csv_ok**; registros reais: **3** (status antigo: 4); linhas de cabecalho: 2; colunas: 8 (vazias em todas as linhas: 0)
- colunas: `ID`, `Name`, `PkState`, `PkDeadPunish`, `SkillDeadPunish`, `AutoDeadPunish`, `MurderDeadPunish`, `MurderExDeadPunish`
- significado: Penalidade de morte por estado de PK/assassinato/skill/auto. (INFERIDO por colunas e amostra)
- utilidade para o bot: Saber quanto custa morrer em cada modo.
- CSV: `dados/tabelas/csv/euramerican/dead_punish.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## DropColorClass
- classe: `CGameResTableDropColorClass`; arquivo: `local/euramerican/item_drop_color.csv` (gbk); estado: **csv_ok**; registros reais: **21** (status antigo: 22); linhas de cabecalho: 2; colunas: 15 (vazias em todas as linhas: 4)
- colunas: `ID`, `Name`, `Type`, `White`, `Green`, `Blue`, `Golden`, `GoldenPlus`, `BluePlus`, `GreenPlus`, `WhitePlus`, `Levl`, `Levh`, `Attenuation_Normal`, `Attenuation_Good`
- significado: Chance de cor do drop (branco/verde/azul/dourado) por classe de mob e faixa de nivel; inclui 'world boss'. (INFERIDO por colunas e amostra)
- utilidade para o bot: Estimar qualidade do loot de boss (classe 8 = world boss).
- CSV: `dados/tabelas/csv/euramerican/item_drop_color.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Dungeon
- classe: `CGameResTableDungeon`; arquivo: `local/euramerican/table/dungeon.csv` (gbk); estado: **csv_ok**; registros reais: **4** (status antigo: 6); linhas de cabecalho: 3; colunas: 29 (vazias em todas as linhas: 8)
- colunas: `ID`, `Name`, `bOpen`, `bShow`, `Type`, `PvType`, `MaxCount`, `JoinLimit`, `ScriptFile`, `SceneId`, `EnablePlayingQuit`, `ActorEnterPos1`, `ActorEnterPos2`, `ActorReturnPos`, `ActorRevivePos1`, `ActorRevivePos2`, `CreatureCountLimit`, `CreatureEnterContidion`, `EnterError1`, `EnterError2`, `EnterError3`, `EnterError4`, `EnterError5`, `EnterError6`, `EnterError7`, `EnterError8`, `EnterError9`, `EnterError10`
- significado: Dungeons de evento/PvP com script Lua: proteger monge, escoltar, 3c, guerra de guilda. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma para boss-rush; confirma que HH/BC/CWC nao estao aqui.
- CSV: `dados/tabelas/csv/euramerican/table/dungeon.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Ectype
- classe: `CGameResTableEctype`; arquivo: `local/common/table/ectype.csv` (gbk); estado: **csv_ok**; registros reais: **27** (status antigo: 29); linhas de cabecalho: 3; colunas: 21 (vazias em todas as linhas: 7)
- colunas: `ID`, `Name`, `SceneResID`, `Faction`, `ReqLev`, `BornPos`, `ExitPos`, `ExitScene`, `ReqItem`, `Limit`, `MinChr`, `MaxChr`, `Desc`, `Event`, `EnterContidion`, `EnterError1`, `EnterError2`, `EnterError3`, `EnterError4`, `EnterError5`, `EnterError6`
- significado: Instancias (cavernas): nivel minimo, pontos de entrada e saida, tamanho do grupo, condicao. (INFERIDO por colunas e amostra)
- utilidade para o bot: Alta: ReqLev, BornPos/ExitPos e MaxChr de cada cave.
- CSV: `dados/tabelas/csv/common/table/ectype.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Effect
- classe: `CGameResTableEffect`; arquivo: `local/common/table/effect.dat`; estado: **ok**; registros: 1864; bytes 942679/942679
- significado: Buff/debuff/efeito periodico; formulas em arvore (CExpr).
- utilidade para o bot: Ligar buff lido da memoria a significado/duracao. (INFERIDO; nao provado ao vivo)
- CSV: `dados/tabelas/dat/effect.csv` (+ `_nomeado.csv`, `_colunas_effect.tsv`); relatorios: dat.md; dat_lote0.md; dat_colunas.md

## EventEffect
- classe: `CGameResTableEventEffect`; arquivo: `local/common/table/event_effect.csv` (gbk); estado: **csv_ok**; registros reais: **4** (status antigo: 5); linhas de cabecalho: 2; colunas: 8 (vazias em todas as linhas: 5)
- colunas: `STRID`, `EffectName`, `EffectLoop`, `EffectLink`, `PoseName`, `PoseLoop`, `SoundName`
- significado: Efeito/som tocado em eventos de tarefa (aceitar, abandonar). (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/common/table/event_effect.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Exp
- classe: `CGameResTableExp`; arquivo: `local/euramerican/exp.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **99** (status antigo: 100); linhas de cabecalho: 2; colunas: 13 (vazias em todas as linhas: 1)
- colunas: `ID`, `lev`, `exp`, `gold`, `next_nimbus`, `next_gold`, `max_nimbus`
- significado: Tabela de nivel: exp, ouro e 'nimbus' (lingli) por nivel 1..99, exp/mob e mobs para subir. (INFERIDO por colunas e amostra)
- utilidade para o bot: Estimar XP/hora e o proximo nivel; exp por mob referencia.
- CSV: `dados/tabelas/csv/euramerican/exp.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Force
- classe: `CGameResTableForce`; arquivo: `local/euramerican/force.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **60** (status antigo: 61); linhas de cabecalho: 2; colunas: 5 (vazias em todas as linhas: 1)
- colunas: `ID`, `name`, `credit`
- significado: Faccoes e reputacao (credit) por id; nomes via chave $L:. (INFERIDO por colunas e amostra)
- utilidade para o bot: Ids de faccao e teto de reputacao.
- CSV: `dados/tabelas/csv/euramerican/force.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Gift
- classe: `CGameResTableGift`; estado: **sem_arquivo** (CSV ausente do data.evp, conferido no indice de entradas)
- significado: Presentes. CSV ausente do pacote. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `-`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## GiftBag
- classe: `CGameResTableGiftBag`; estado: **sem_arquivo** (CSV ausente do data.evp, conferido no indice de entradas)
- significado: Pacotes de presente. CSV ausente do pacote. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `-`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## GodExp
- classe: `CGameResTableGodExp`; arquivo: `local/euramerican/god_exp.csv` (gbk); estado: **csv_ok**; registros reais: **100** (status antigo: 101); linhas de cabecalho: 2; colunas: 4 (vazias em todas as linhas: 0)
- colunas: `ID`, `lev`, `exp`, `day`
- significado: Exp do sistema 'deus' por nivel 1..100 e limite diario. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta.
- CSV: `dados/tabelas/csv/euramerican/god_exp.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## GoodItemDrop
- classe: `CGameResTableGoodItemDrop`; arquivo: `local/euramerican/good_item_drop.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **75** (status antigo: 76); linhas de cabecalho: 2; colunas: 15 (vazias em todas as linhas: 1)
- colunas: `ID`, `item_id`, `item_name`, `t1`, `t2`, `t3`, `t4`, `t5`, `t6`, `t7`, `t8`, `minlev`, `maxlev`
- significado: Itens valiosos (item_id) com faixa de nivel de mob e taxas por tipo (t1..t8). (INFERIDO por colunas e amostra)
- utilidade para o bot: Listar quais itens raros um nivel de mob pode soltar.
- CSV: `dados/tabelas/csv/euramerican/good_item_drop.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## HeadPic
- classe: `CGameResTableHeadPic`; arquivo: `local/common/table/head_pic.csv` (utf-8); estado: **csv_ok**; registros reais: **24** (status antigo: 24); linhas de cabecalho: 1; colunas: 5 (vazias em todas as linhas: 1)
- colunas: `ID`, `File`, `Desc`, `Title`, `EVA`
- significado: Retratos/titulos de avatar. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/common/table/head_pic.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## IpSpecial
- classe: `CGameResTableIpSpecial`; arquivo: `local/euramerican/ip_special.csv` (gbk); estado: **csv_ok**; registros reais: **0** (status antigo: 2); linhas de cabecalho: 3; colunas: 4 (vazias em todas as linhas: 4)
- colunas: `ID`, `IpStart`, `IpEnd`, `ExpRate`
- significado: Faixas de IP com taxa de exp. Vazia no pacote. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/euramerican/ip_special.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Item
- classe: `CGameResTableItem`; arquivo: `local/common/table/item.dat`; estado: **ok**; registros: 10263; bytes 7326509/7326509
- significado: Todos os itens (tipo, nivel, flags trade/shop/drop, pilha, expressoes).
- utilidade para o bot: Venda/guarda sem imagem (m_bCanTrade, m_Type). (INFERIDO; nao provado ao vivo)
- CSV: `dados/tabelas/dat/item.csv` (+ `_nomeado.csv`, `_colunas_item.tsv`); relatorios: dat.md; dat_lote0.md; dat_colunas.md

## ItemCompose
- classe: `CGameResTableItemCompose`; arquivo: `local/common/table/compose.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **165** (status antigo: 166); linhas de cabecalho: 2; colunas: 11 (vazias em todas as linhas: 3)
- colunas: `ID`, `Name`, `NeedSkill`, `NeedSkillLev`, `Product`, `Materials`, `MaterialNums`, `ColorRate`, `Desc`, `NeedActive`
- significado: Receitas de criacao: skill necessaria, produto, materiais e quantidades. (INFERIDO por colunas e amostra)
- utilidade para o bot: Craft: saber o que um material vira.
- CSV: `dados/tabelas/csv/common/table/compose.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemDecompose
- classe: `CGameResTableItemDecompose`; arquivo: `local/common/table/decompose.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **30** (status antigo: 31); linhas de cabecalho: 2; colunas: 7 (vazias em todas as linhas: 1)
- colunas: `ID`, `Color`, `MinLevel`, `MaxLevel`, `Items`, `Rates`
- significado: Desmanche por cor e faixa de nivel: itens obtidos e chances. (INFERIDO por colunas e amostra)
- utilidade para o bot: Decidir vender x desmanchar.
- CSV: `dados/tabelas/csv/common/table/decompose.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemDropClass
- classe: `CGameResTableItemDropClass`; arquivo: `local/euramerican/item_drop_class.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **526** (status antigo: 527); linhas de cabecalho: 2; colunas: 5 (vazias em todas as linhas: 1)
- colunas: `ID`, `DropItems`, `DropRate`
- significado: Classe de drop: lista de itens e taxas (527 classes), ligada ao DropType do npc.dat. (INFERIDO por colunas e amostra)
- utilidade para o bot: Alta: dado o DropType do mob, quais itens e taxas.
- CSV: `dados/tabelas/csv/euramerican/item_drop_class.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemEgg
- classe: `CGameResTableItemEgg`; arquivo: `local/common/table/itemegg.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **845** (status antigo: 846); linhas de cabecalho: 2; colunas: 15 (vazias em todas as linhas: 3)
- colunas: `ID`, `Desc`, `GroupId`, `RewardType`, `Items`, `Rates`, `Binded`, `GreenRate`, `BlueRate`, `GoldenRate`, `GoldenPlusRate`, `BluePlusRate`, `GreenPlusRate`, `WhitePlusRate`
- significado: Baus/ovos de recompensa (grupo, itens, taxas por cor, atrelado). (INFERIDO por colunas e amostra)
- utilidade para o bot: Prever conteudo de bau aberto.
- CSV: `dados/tabelas/csv/common/table/itemegg.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemHoleInfo
- classe: `CGameResTableItemHoleInfo`; arquivo: `local/euramerican/table/item_hole_info.csv` (gbk); estado: **csv_ok**; registros reais: **93** (status antigo: 94); linhas de cabecalho: 2; colunas: 4 (vazias em todas as linhas: 0)
- colunas: `ID`, `color_lev`, `smith_lev`, `num_hole`
- significado: Numero de encaixes (furos) por cor e nivel de forja. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta.
- CSV: `dados/tabelas/csv/euramerican/table/item_hole_info.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemModelPreViewInfo
- classe: `CGameResTableItemModelPreViewInfo`; arquivo: `local/euramerican/table/model_info.csv` (gbk); estado: **csv_ok**; registros reais: **208** (status antigo: 209); linhas de cabecalho: 2; colunas: 8 (vazias em todas as linhas: 0)
- colunas: `ID`, `ItemID`, `ViewDistance`, `ViewAngle`, `ModelRotate`, `ModelOffset`, `ModelScale`
- significado: Camera de previa de modelo de item (distancia, angulo, escala). (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/euramerican/table/model_info.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemSmith
- classe: `CGameResTableItemSmith`; arquivo: `local/euramerican/table/data_itemsmith.csv` (gbk); estado: **csv_ok**; registros reais: **12** (status antigo: 13); linhas de cabecalho: 2; colunas: 5 (vazias em todas as linhas: 0)
- colunas: `ID`, `DmgRate`, `DmgAbs`, `ArmorRate`, `ArmorAbs`
- significado: Bonus de forja (taxa/absoluto de dano e armadura) por nivel. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta.
- CSV: `dados/tabelas/csv/euramerican/table/data_itemsmith.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemSmithing
- classe: `CGameResTableItemSmithing`; arquivo: `local/euramerican/table/item_smithing.csv` (gbk); estado: **csv_ok**; registros reais: **12** (status antigo: 14); linhas de cabecalho: 3; colunas: 9 (vazias em todas as linhas: 0)
- colunas: `ID`, `Rate`, `Gem_Trump`, `Gem_Armor`, `Fare_Trump`, `Fare_Armor`, `Falling_Min`, `Falling_Max`, `MatRate`
- significado: Forja: taxa de sucesso, gema por tipo, custo e perda ao falhar. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta.
- CSV: `dados/tabelas/csv/euramerican/table/item_smithing.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemSuit
- classe: `CGameResTableItemSuit`; arquivo: `local/common/table/itemsuit.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **265** (status antigo: 266); linhas de cabecalho: 2; colunas: 30 (vazias em todas as linhas: 16)
- colunas: `ID`, `Name`, `Items`, `Items2`, `Action_1`, `Action_2`, `Action_3`, `Action_4`, `Action_5`, `Action_6`, `Action_7`, `Action_8`, `Action_9`, `Action_10`, `Skill_1`, `Skill_2`, `Skill_3`, `Skill_4`, `Skill_5`, `Skill_6`, `Skill_7`, `Skill_8`, `Skill_9`, `Skill_10`, `Icon`, `AppearenceEffect`, `EffectLink`, `AppearenceEffect_Women`, `EffectLink_Women`
- significado: Conjuntos de equipamento: pecas, acoes (bonus) e skills por quantidade de pecas. (INFERIDO por colunas e amostra)
- utilidade para o bot: Valor de conjunto no loot.
- CSV: `dados/tabelas/csv/common/table/itemsuit.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## ItemSuitPart
- classe: `CGameResTableItemSuitPart`; arquivo: `local/common/table/itemsuitpart.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **30** (status antigo: 30); linhas de cabecalho: 1; colunas: 4 (vazias em todas as linhas: 1)
- colunas: `ID`, `Name`
- significado: Nomes de pecas de conjunto. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/common/table/itemsuitpart.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## LanAgent
- classe: `CGameResTableLanAgent`; estado: **nao_e_tabela** (Serialize copia caminho); carrega 10 CSV de `language\` (item_desc, skill_desc, effect_desc, task_desc, itemsuit_desc, message*, replace_text); ~23.972 linhas (somatorio do status; nao reconferido)
- significado: Agente de textos: carrega os CSV de language\ (nao tem formato proprio). (INFERIDO por colunas e amostra)
- utilidade para o bot: Alta: nomes de item/skill/NPC (ver textos.md).
- CSV: `dados/tabelas/textos/`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Lineup
- classe: `CGameResTableLineup`; estado: **sem_arquivo** (CSV ausente do data.evp, conferido no indice de entradas)
- significado: Formacoes. CSV ausente do pacote. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `-`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## LineupPos
- classe: `CGameResTableLineupPos`; estado: **sem_arquivo** (CSV ausente do data.evp, conferido no indice de entradas)
- significado: Posicoes de formacao. CSV ausente do pacote. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `-`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Model
- classe: `CGameResTableModel`; arquivo: `local/common/table/model.dat`; estado: **ok**; registros: 2527; bytes 582711/582711
- significado: Modelos: raio, velocidade, armas, animacoes.
- utilidade para o bot: Raio de colisao e velocidade. (INFERIDO; nao provado ao vivo)
- CSV: `dados/tabelas/dat/model.csv` (+ `_nomeado.csv`, `_colunas_model.tsv`); relatorios: dat.md; dat_lote0.md

## Npc
- classe: `CGameResTableNpc`; arquivo: `local/common/table/npc.dat`; estado: **ok**; registros: 5871; bytes 2875571/2875571
- significado: NPC/mob/boss: nivel, HP, defesas, modelo, skills, resistencias.
- utilidade para o bot: HP/nivel do boss antes de entrar. (INFERIDO; nao provado ao vivo)
- CSV: `dados/tabelas/dat/npc.csv` (+ `_nomeado.csv`, `_colunas_npc.tsv`); relatorios: dat.md; dat_lote0.md; dat_colunas.md

## Pet
- classe: `CGameResTablePet`; arquivo: `local/common/table/pet.csv` (gbk); estado: **csv_ok**; registros reais: **4** (status antigo: 5); linhas de cabecalho: 2; colunas: 8 (vazias em todas as linhas: 0)
- colunas: `ID`, `Type`, `Hp`, `Mp`, `Att`, `Dam`, `Arm`, `Dodge`
- significado: Atributos base de 4 pets (Hp, Mp, Att, Dam, Arm, Dodge). (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta.
- CSV: `dados/tabelas/csv/common/table/pet.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Pose
- classe: `CGameResTablePose`; arquivo: `local/common/table/pose_info.csv` (gbk); estado: **csv_ok**; registros reais: **62** (status antigo: 63); linhas de cabecalho: 2; colunas: 4 (vazias em todas as linhas: 0)
- colunas: `ID`, `Enum`, `Name`, `Time`
- significado: Poses/animacoes por enum, nome e duracao. (INFERIDO por colunas e amostra)
- utilidade para o bot: Duracao de pose pode explicar tempos de conjuracao.
- CSV: `dados/tabelas/csv/common/table/pose_info.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## PrivCfg
- classe: `CGameResTablePrivCfg`; arquivo: `local/euramerican/priv_cfg.csv` (gbk); estado: **csv_ok**; registros reais: **9** (status antigo: 10); linhas de cabecalho: 2; colunas: 5 (vazias em todas as linhas: 0)
- colunas: `ID`, `NamePrefix`, `WorldChatLimit`, `ShowInClient`, `IsGM`
- significado: Privilegios por prefixo de nome (GM, chat de mundo). (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/euramerican/priv_cfg.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## RefineConsume
- classe: `CGameResTableRefineConsume`; arquivo: `local/euramerican/table/item_refine.csv` (gbk); estado: **csv_ok**; registros reais: **45** (status antigo: 46); linhas de cabecalho: 2; colunas: 6 (vazias em todas as linhas: 0)
- colunas: `ID`, `quality`, `level`, `money`, `nimbus`, `isrefine`
- significado: Custo de refino (ouro e nimbus) por qualidade e nivel. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta.
- CSV: `dados/tabelas/csv/euramerican/table/item_refine.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## RelationIntimate
- classe: `CGameResTableRelationIntimate`; arquivo: `local/euramerican/table/relation.csv` (utf-8); estado: **csv_ok**; registros reais: **4** (status antigo: 4); linhas de cabecalho: 1; colunas: 12 (vazias em todas as linhas: 1)
- colunas: `ID`, `Name`, `Max`, `Lev1`, `Lev2`, `Lev3`, `Lev4`, `Lev5`, `Lev6`, `Lev7`, `Lev8`, `Lev9`
- significado: Niveis de intimidade (amigo, casal...) com limites de pontos. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/euramerican/table/relation.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Skill
- classe: `CGameResTableSkill`; arquivo: `local/common/table/skill.dat`; estado: **ok**; registros: 1503; bytes 825003/825003
- significado: Skills: recarga, alcance, custo, alvo, conjuracao, efeitos.
- utilidade para o bot: CDTime/alcance/custo: skill pronta por memoria. (INFERIDO; nao provado ao vivo)
- CSV: `dados/tabelas/dat/skill.csv` (+ `_nomeado.csv`, `_colunas_skill.tsv`); relatorios: dat.md; dat_lote0.md; dat_colunas.md

## SmallPet
- classe: `CGameResTableSmallPet`; arquivo: `local/euramerican/small_pet.csv` (gbk); estado: **csv_ok**; registros reais: **35** (status antigo: 36); linhas de cabecalho: 2; colunas: 4 (vazias em todas as linhas: 0)
- colunas: `ID`, `LEV`, `NEXT_LEV_EXP`, `NEXT_LEV_TIME`
- significado: Pet pequeno: exp e tempo por nivel. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta (comida do pet usa outra fonte).
- CSV: `dados/tabelas/csv/euramerican/small_pet.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## StoneExp
- classe: `CGameResTableStoneExp`; estado: **sem_arquivo** (CSV ausente do data.evp, conferido no indice de entradas)
- significado: Exp de pedra. CSV ausente do pacote. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `-`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## Task
- classe: `CGameResTableTask`; arquivo: `local/common/table/task.dat`; estado: **ok**; registros: 2219; bytes 798040/798040
- significado: Quests: nivel, repeticao, requisitos, recompensas.
- utilidade para o bot: Filtrar quests diarias por nivel. (INFERIDO; nao provado ao vivo)
- CSV: `dados/tabelas/dat/task.csv` (+ `_nomeado.csv`, `_colunas_task.tsv`); relatorios: dat.md; dat_lote0.md; dat_colunas.md

## TrafficAutoWalk
- classe: `CGameResTableTrafficAutoWalk`; estado: **sem_arquivo** (CSV ausente do data.evp, conferido no indice de entradas)
- significado: Auto-caminhada de trafego. CSV ausente do pacote. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `-`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## TrafficLine
- classe: `CGameResTableTrafficLine`; arquivo: `local/common/table/traffic_line.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **270** (status antigo: 272); linhas de cabecalho: 3; colunas: 12 (vazias em todas as linhas: 3)
- colunas: `ID`, `from`, `to`, `fromStr`, `toStr`, `need_party`, `min_lev`, `max_lev`, `fare`, `need_exp`, `exec_exp`
- significado: Linhas de teleporte entre estacoes: origem, destino, nivel e tarifa. (INFERIDO por colunas e amostra)
- utilidade para o bot: Alta: grafo de viagem rapida com preco e nivel.
- CSV: `dados/tabelas/csv/common/table/traffic_line.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## TrafficStation
- classe: `CGameResTableTrafficStation`; arquivo: `local/common/table/traffic_station.csv` (utf-8-bom); estado: **csv_ok**; registros reais: **230** (status antigo: 232); linhas de cabecalho: 3; colunas: 7 (vazias em todas as linhas: 1)
- colunas: `ID`, `Name`, `Scene`, `PosX`, `PosY`
- significado: Estacoes de teleporte: nome, cena e posicao. (INFERIDO por colunas e amostra)
- utilidade para o bot: Alta: onde ficam os teleportadores.
- CSV: `dados/tabelas/csv/common/table/traffic_station.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## UIItemSlot
- classe: `CGameResTableUIItemSlot`; arquivo: `local/common/table/ui_itemslot.csv` (gbk); estado: **csv_ok**; registros reais: **13** (status antigo: 14); linhas de cabecalho: 2; colunas: 9 (vazias em todas as linhas: 0)
- colunas: `STRID`, `Rect`, `Offset`, `WidthHeight`, `Mem`, `father ui`, `line`, `col`, `page`
- significado: Layout de slots de item da UI (retangulo, pai, linha, coluna, pagina). (INFERIDO por colunas e amostra)
- utilidade para o bot: Util para clique calibrado do inventario.
- CSV: `dados/tabelas/csv/common/table/ui_itemslot.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## UILocate
- classe: `CGameResTableUILocate`; arquivo: `local/common/table/ui.csv` (gbk); estado: **csv_ok**; registros reais: **47** (status antigo: 48); linhas de cabecalho: 2; colunas: 6 (vazias em todas as linhas: 0)
- colunas: `STRID`, `Texture`, `Rect`, `Visible`, `Offset`, `Mem`
- significado: Posicao e textura de elementos de UI por id de string. (INFERIDO por colunas e amostra)
- utilidade para o bot: Referencia de coordenadas de UI.
- CSV: `dados/tabelas/csv/common/table/ui.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## WeaponMirage
- classe: `CGameResTableWeaponMirage`; arquivo: `local/common/table/weaponmirage.csv` (gbk); estado: **csv_ok**; registros reais: **30** (status antigo: 31); linhas de cabecalho: 2; colunas: 27 (vazias em todas as linhas: 4)
- colunas: `ID`, `Name`, `Icon`, `Party`, `WeaponType`, `Material`, `MatCount`, `Model`, `Model2`, `Model3`, `Model_Blue`, `Model2_Blue`, `Model3_Blue`, `Model_Golden`, `Model2_Golden`, `Model3_Golden`, `Model_10`, `Model2_10`, `Model3_10`, `Money`, `Concertrate`, `ViewDistance`, `ViewAngle`, `ModelRotate`, `ModelOffset`, `SkyCity`, `Attrib`
- significado: Visual de arma (mirage): material, modelos por cor, custo. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/common/table/weaponmirage.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## _GuildBuilding
- classe: `CGameResTable_GuildBuilding`; arquivo: `local/euramerican/guild_building.csv` (gbk); estado: **csv_ok**; registros reais: **5** (status antigo: 7); linhas de cabecalho: 3; colunas: 20 (vazias em todas as linhas: 0)
- colunas: `ID`, `Name`, `NpcId`, `NpcPos`, `NpcDir`, `FriendNpc`, `FriendNpcPos`, `FriendNpcDir`, `Condition_Need`, `Condition_NeedLevel`, `Condition_Official`, `MaxLevel`, `LevelUpNeed_Time`, `LevelUpNeed_Money`, `LevelUpNeed_Score`, `LevelUpNeed_MemberLev`, `LevelUpNeed_Exp`, `LevelUpNeed_Lumber`, `Desc`
- significado: Construcoes da guilda: NPC, posicao, niveis, custo e tempo de upgrade. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma direta.
- CSV: `dados/tabelas/csv/euramerican/guild_building.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## _GuildReputeSet
- classe: `CGameResTable_GuildReputeSet`; arquivo: `local/euramerican/guild_repute_set.csv` (gbk); estado: **csv_ok**; registros reais: **18** (status antigo: 20); linhas de cabecalho: 3; colunas: 3 (vazias em todas as linhas: 0)
- colunas: `ID`, `UserLev`, `Repute`
- significado: Reputacao de guilda ganha por nivel de jogador. (INFERIDO por colunas e amostra)
- utilidade para o bot: Nenhuma.
- CSV: `dados/tabelas/csv/euramerican/guild_repute_set.csv`; relatorios: dat_geral.md, dat_tabelas.md (ver_csv.tsv)

## CNpcRebirthTable (fora das 54)
- arquivo `local/common/table/npc_rebirth.dat` (674.943 bytes abertos; cabecalho: versao 1, contagem 5477); estado: **ok** (reverificado por `ver_rebirth.py`: 5477 linhas no CSV, 5477 ids unicos, 146 IsBoss, 5450 ids existem em npc.csv).
- significado: comportamento do mob no mapa (ViewRange, ControlRange, MoveRange, Courage, IsBoss, Circle=respawn, PatrolPath, Underling, SpecialEvent). Os campos que o npc.dat nao tem.
- utilidade: distancia de agro/leash por mob, boss por npcId, respawn teorico. Unidades e comportamento real: nao medidos ao vivo.
- CSV: `dados/tabelas/dat/npc_rebirth.csv`; relatorios: dat_grupo0.md, dat_colunas.md
