# Rodada 4 - verificacao independente (21/12/2026)

Fontes verificadas: `csv_loaders.md`, `nomes_faltantes.md`, `dat_colunas2.md`, `rede3.md`. Somente leitura, estatico. OBSERVADO / INFERIDO / DESCONHECIDO como antes.

## Amostra conferida (17 afirmacoes; 13 confirmadas, 4 corrigidas)

Confirmadas: (1) 41 CSV: recalculei cabecalho e registros com a regra do exe (1a linha com celula == chave; ID=0 ignorado): 41/41 batem com `csv_loaders.tsv`, incl. AiPriority 6 e Pose 61. (2) Chave `"ID"` em `0xE8D488`; ID=0 pulado em `0x535930`. (3) Dungeon/Relation: chamadas `4DF330` em 0x6DD7D2/0x73E028 e fallback `4DF360` em 0x6DD854/0x73E0B2. (4) Itens: 10.263 no `item.dat`, 4.205 sem nome = 4.199 sem linha + 6 linha vazia; `Name` vazio em 10.263/10.263; contagem por milhar bate. (5) `table_npc_N`: 838 sem texto, nenhum tem `npc_N` em `message_table`; 3.615 chaves `npc_<num>`, 283 sem NPC. (6) `npc_rebirth`: 5.477 registros, 146 IsBoss, colunas ViewRange/ControlRange existem. (7) Effect: `f_0079`=1 em 1864/1864. (8) skill 311/2/11 `f_0040` = 5000/3000/3000. (9) `_nomes_extra2_*`: 66/33/34/73/68 linhas, so CONFIRMADO ou INFERIDO (0 DESCONHECIDO). (10) `PreTime` lido nos 3 loaders (0x54D823, 0x54FC50, 0x5525A3). (11) `8F0210`: aceita 1..4, envia sig `di` com `[0x1173A24+0x158]`. (12) XOR `B0FD10`: 32 bytes, `s/13`, `s==0` = sem chave. (13) LZO: 16/16 nos dois sentidos, 12/16 com bytes diferentes do `lzo1x_1`; handler `766970`: nome de chunk "buffer" e gravacao em `misc\smpm.dat`. Tabela de opcodes: 31 S2C + 13 C2S = 44 linhas.

Corrigidas nos relatorios (marcadas CORRIGIDO):
- **BOM**: `csv/` nao tem BOM em nenhum dos 368 arquivos; `local/` tem em 8 dos 12 citados; 4 (exp, force, good_item_drop, item_drop_class) nao verificaveis em disco.
- **NPC "vazio" 558** = 446 sem chave + 112 com chave `npc_<ID>` de texto vazio (antes: "sem chave").
- **Anti-robo, contador de 15** (`84BE30`): teste de 600 ms so roda em contador==15 com instante ja gravado; o resto do zeramento esta fora dessa funcao.
- **`f_0438` do skill = FanShapedDegree (radianos), nao `PreTime`**; no `skill.csv` a coluna rotulada `PreTime` vale 0. Confirma, e estende, a correcao da rodada 3: tempo de preparo = `f_0040`.

## O que mudou em relacao a RODADA3.md

- Pendencia 2 (cabecalho, common x euramerican) **fechada**: sem contagem fixa de cabecalho; euramerican vence em Dungeon/Relation.
- Pendencia 4: colunas `f_XXXX` com dado nomeadas (nenhuma sobra); mas ha nomes antigos deslocados (f_0438 e provavelmente f_033C) em `_nomes_skill.tsv`.
- Achado 3 da RODADA3 corrigido: `LoadingTime` flag 0/1 (f_033C) e outra coisa; duracao do effect = `f_0044` (expr, ms; 141/146 com texto). Tempo de preparo = `f_0040` (`PreTime`).
- Pendencia 3: nao ha outra fonte de nome de item (4.205 sem nome em qualquer CSV); a tela em branco e INFERIDA da decompilacao (`CExpr_ItemGetName` devolve a string vazia).
- Pendencia 5 parcial: LZO1X confirmado por emulacao; API Lua do `0x3FC` (32 funcoes) decodificada; blob nao existe em disco.

## Decisoes para o bot (todas dependem de prova ao vivo antes de ligar)

- Tempo de preparo/recarga de skill: `f_0040` (preparo), `CDTime` `f_01F8`, `PublicCDTime`; nunca as colunas rotuladas `PreTime`/`LoadingTime` do `skill.csv`.
- Nome de item: nao existe fonte para 4.205 ids; bot nao pode depender do nome (usar ID).
- Nome de NPC: 838 chaves cruas + 558 vazios; identificar por ID/ModelID.
- Duracao de buff: `effect.f_0044`.
- Anti-robo: resposta so por clique do usuario; pergunta chega em `sev_ar_ask` (484); nao automatizar sem prova.
- Cliente carrega codigo do servidor (Lua `0x3FC` com leitura/escrita de memoria e `smpm.dat` como DLL): risco de deteccao; tratar como INFERIDO.

## Pendencias (prioridade)

1. ALTA: ao vivo, ViewRange/ControlRange x mob e `f_0040`/`CDTime` x recarga medida.
2. ALTA: auditar o deslocamento de nomes na faixa de colunas do loader (`0x54F710`, `0x54D2F0`, `0x552070`), alem de f_0438/f_033C.
3. MEDIA: ler ao vivo um item sem nome (ex. 10183) e ver a tela; BOM de exp/force/good_item_drop/item_drop_class.
4. MEDIA: ids de fio reais dos 708 eventos; blob do `0x3FC`; contradicao Lua x DLL; quem zera o contador de `84BE30`.
5. BAIXA: ligar `DropType` do NPC as tabelas de drop; `B0B550` (XOR de recepcao) por emulacao.
