# Nomes faltantes (item e NPC) — de onde vêm e o que o cliente mostra

Frente NOMES, 21/12/2026. Só leitura (estático): dados já extraídos + decompilação (`dados/c/`). Nada ao vivo.
Legenda: **OBSERVADO** = visto nos dados/código; **INFERIDO** = deduzido; **DESCONHECIDO** = não achei.

## 1. Resposta curta

- Itens: **4205** dos 10263 IDs do `item.dat` não têm nome. **4199** nem aparecem em `item_desc.csv`/`item_desc_76-80.csv`; **6** têm linha, mas a coluna `Name` está vazia. Não existe outra tabela de texto com esses nomes (ver seção 3). OBSERVADO.
- O nome do item NÃO está no `item.dat`: só a sobreposição `item_desc*.csv` grava `Name`/`Desc` no objeto do item. Sem linha lá, o campo fica como o construtor deixou: **string vazia**. OBSERVADO no código (seção 2).
- O cliente, no caminho que decompilei (`CExpr_ItemGetName`), devolve essa string vazia, **sem chave crua e sem texto de reserva**. Outros pontos de tela que leem o nome (dica, chat, loja) não foram decompilados: INFERIDO que também mostram vazio.
- NPCs: 838 têm `Name = table_npc_N` e 558 têm `Name` vazio, sem texto em `message_table`. O `N` da chave é, em quase todos, o próprio ID do NPC; a chave `npc_N` simplesmente não existe no `message_table.csv` inglês. Não achei no cliente nenhum código que troque `table_npc_N` por texto (seção 5).

## 2. Como o cliente monta o nome do item (OBSERVADO)

1. `0x569169`: depois de `exp.csv`/`god_exp.csv`, o carregador de recursos monta o caminho `item_desc.csv` (string `0xE909A8`) e chama `0x563270(path, ..., param_4 = 1)` com `this = [0x105EE00] + 8`. `[0x105EE00]` é a tabela de itens (`CGameResTableItem`, ctor `0x542A70`, criada em `0x564A80`; lê `item.dat`).
2. `0x563270` percorre o CSV pela coluna `ID` (string `0xE8D488`) e chama a virtual `+0xC` da tabela = **`0x556EC0`** (`vtable 0xE8DB2C`), com o 3º argumento = 1 (modo sobreposição). Com `param_4 = 1`, linha cujo ID **não existe** no `item.dat` é ignorada (`0x563270`, desvio em `LAB_0056389e`; por isso os 28 IDs que só existem no texto nunca viram item).
3. `0x556EC0`, ramo `param_3 != 0` (`0x559241`): lê a coluna `Name` (`0xE8DFD0`) para o `std::string` em `item+0x18` (buffer em `+0x1C`) e a coluna `Desc` (`0xE8DE2C`; vazia vira `""`, `0xF7ED9E`) para `item+0xD08`. É a **única** escrita de nome/descrição que achei (xref de `0xE8DFD0` e `+0xD08`).
4. O ramo normal de `0x556EC0` (carga do `item.dat`) lê `m_Type`, `m_SubType`, `m_Party`, … e **não lê `Name`**. O construtor `CItemClass` (`0x519C40`, objeto de `0xDC8` bytes) deixa a string vazia (tamanho 0, capacidade 0xF).
5. `CExpr_ItemGetName` (`0x605DC0`..`0x605E97`, string de erro `0xE9A12C`): acha o item por ID; se não acha, loga `item[%d] can't find`; se acha, empurra a string do item como está (`+0x1C`). Não há teste de vazio nem reserva por chave/ID.
6. `CGameResTableLanAgent` (`vtable 0xE8D880`, ctor `0x541180`, vive em `0x541180`/`0x54CAA0`) NÃO é o carregador de `item_desc`: é o agente das tabelas de mensagem por chave textual (`STRID`/`LAN`, log `Lan '%s' id %s dup.`; lookup `0x54CBE0(tabela, chave)`, exposto ao Lua pelo plugin `ILan`/`CLanPlugin`, slot `0x779910`). `0x5321D0` é um `ret` e `0x541280` só esvazia uma string. Correção da hipótese do `textos.md`.
7. `item_desc_table_split` (`0xE909B8`): string existe e tem uma referência, mas o uso exato não foi decompilado (DESCONHECIDO); os dados são coerentes com a partilha `item_desc.csv` + `item_desc_76-80.csv`.

## 3. Outras fontes testadas para o nome do item (todas negativas)

- `item.dat`: coluna `Name` vazia em 10.263 de 10.263 linhas (OBSERVADO).
- `message*.csv` (13.291 chaves): sem chave `item_<ID>`, `table_item_<ID>`, `itemname_<ID>` para esses IDs. As chaves `item<N>` (30) são falas de NPC; `name_<N>` são títulos de NPC; chaves numéricas de `message_ui` são telas. Coincidência de número, não de significado.
- `itemsuit_desc.csv`, `skill_desc.csv`, `effect_desc.csv`, `replace_text.csv`, `task_desc*.csv`: não trazem nome de item por ID.
- `ucfile.evp` (249 KB) é um zip de tela do launcher (`ucfile/message.csv`, `render.lua`, TGAs): nada de item.
- Pasta `local/euramerican/` fora do pacote: só `config/client_user.ini` e `game_special.ini` (sem texto de item).
- Nome mandado pelo servidor: DESCONHECIDO (não decompilei os pacotes de item; um item gerado poderia carregar nome próprio).

## 4. Classificação dos itens sem nome

**Motivo:** {'linha_com_nome_vazio': 6, 'sem_linha_no_item_desc': 4199}.

**Blocos:** os 4205 IDs se juntam em 85 faixas consecutivas; 51 faixas com 10 ou mais IDs cobrem 4096 itens (97%). Ou seja, faltam **blocos inteiros** de IDs, não itens soltos: a cara de um lote de itens novos cujo texto não entrou na tradução `euramerican`. INFERIDO (o maior ID com nome é 16301; o `item.dat` vai a 16301).

| faixa de milhar | itens no `.dat` | sem nome |
|---|---|---|
| 0000-0999 | 798 | 98 |
| 1000-1999 | 361 | 191 |
| 2000-2999 | 392 | 0 |
| 3000-3999 | 587 | 1 |
| 4000-4999 | 975 | 0 |
| 5000-5999 | 566 | 2 |
| 6000-6999 | 761 | 13 |
| 7000-7999 | 540 | 0 |
| 8000-8999 | 427 | 7 |
| 9000-9999 | 670 | 481 |
| 10000-10999 | 748 | 657 |
| 11000-11999 | 267 | 259 |
| 12000-12999 | 976 | 831 |
| 13000-13999 | 900 | 849 |
| 14000-14999 | 207 | 145 |
| 15000-15999 | 788 | 626 |
| 16000-16999 | 300 | 45 |

Faixas grandes (início-fim): 904-1000, 1090-1133, 1136-1149, 1173-1199, 1204-1249, 1257-1288, 9511-9532, 9537-9652, 9654-9773, 9775-9788, 9790-9921, 9923-9999, 10039-10297, 10500-10896, 11000-11077, 11079-11108, 11200-11347, 12025-12118, 12149-12248, 12280-12304, 12335-12364, 12367-12399, 12411-12469, 12473-12488, 12490-12523, 12565-12736, 12739-12770, 12772-12841, 12845-12905, 12908-12984, 12986-13027, 13032-13101, 13104-13174, 13192-13220, 13237-13747, 13759-13779, 13880-13894, 13896-14000, 14042-14138, 14147-14184, 15000-15100, 15152-15202, 15206-15250, 15275-15334, 15353-15407, 15423-15505, 15517-15543, 15575-15668, 15671-15738, 15777-15789, 16255-16298.

**Por tipo de ícone** (primeiro critério que casa; o `m_SubType` quase não distingue: [('0', 4197), ('3', 4), ('1', 2), ('2', 2)] nos sem nome):

| categoria pelo ícone | sem nome | com nome |
|---|---|---|
| outro | 1329 | 1973 |
| ic_it_generico | 1269 | 3253 |
| ic_itpy | 511 | 14 |
| visual_coreano | 330 | 180 |
| montaria | 164 | 179 |
| pet | 145 | 86 |
| evento_festival_primavera | 127 | 2 |
| shuilingdi | 95 | 1 |
| pesca | 66 | 172 |
| estrela | 60 | 30 |
| bolsa | 55 | 1 |
| anel | 52 | 93 |
| colar | 2 | 74 |

- Grupos quase inteiros sem nome: ícone `ic_itpy*` (511 sem × 14 com), `ic_chunjie*` (127 × 2), `shuilingdi` (95 × 1), bolsas coreanas `itembagkor` (55 × 1). Pelo prefixo do ícone, parecem lotes de eventos/promoções (INFERIDO).
- `m_Party` dos sem nome: [('5', 3469), ('1', 153), ('0', 149), ('2', 147), ('3', 146), ('4', 141)] (5 = mais de 82%; o mesmo vale entre os nomeados, não discrimina).
- Itens com `TimeLimit` > 0: 578 sem nome (13%) contra 98 nomeados (1%). Itens temporários ficam bem mais sem nome, mas são minoria.
- 434 têm `Model` (equipamento visível); 2316 compartilham o ícone com algum item nomeado (variante/cópia: o campo `nome_mesmo_icone` do CSV dá uma pista, mas **não** é o nome do item).
- Têm ícone, preço, flags e atributos normais no `.dat` (ex. 10183 `ic_it637`, 15289 `ic_korean03_3`): são itens reais, não lixo.

Exemplos (id, ícone, valor, tempo-limite, item nomeado com o mesmo ícone):

- `948` (ic_it_generico, bloco 904-1000): ícone `ic_it12380`, valor 777, tempo 0s, mesmo ícone: - 
- `949` (ic_it_generico, bloco 904-1000): ícone `ic_it949`, valor 777, tempo 0s, mesmo ícone: - 
- `12946` (evento_festival_primavera, bloco 12908-12984): ícone `ic_chunjie09`, valor 30, tempo 0s, mesmo ícone: 8907 Present in Return
- `12977` (evento_festival_primavera, bloco 12908-12984): ícone `ic_chunjie09`, valor 3000, tempo 0s, mesmo ícone: 8907 Present in Return
- `9558` (visual_coreano, bloco 9537-9652): ícone `ic_korean06_1`, valor 6000, tempo 0s, mesmo ícone: 2126 Ultimate Rover Frock
- `9559` (visual_coreano, bloco 9537-9652): ícone `ic_korean06_2`, valor 2400, tempo 0s, mesmo ícone: 2147 Moon Chaser Armguard
- `904` (montaria, bloco 904-1000): ícone `ic_ride6035`, valor 100, tempo 0s, mesmo ícone: - 
- `905` (montaria, bloco 904-1000): ícone `ic_ride6005`, valor 100, tempo 0s, mesmo ícone: - 
- `1283` (pet, bloco 1257-1288): ícone `ic_pet062`, valor 1000, tempo 0s, mesmo ícone: - 
- `1284` (pet, bloco 1257-1288): ícone `ic_pet011`, valor 1000, tempo 0s, mesmo ícone: 9789 Fat Face Cat (Pet)
- `10174` (pesca, bloco 10039-10297): ícone `ic_fish_026`, valor 0, tempo 0s, mesmo ícone: 8434 Birthday Present
- `10176` (pesca, bloco 10039-10297): ícone `ic_fish_026`, valor 0, tempo 0s, mesmo ícone: 8434 Birthday Present
- `1197` (bolsa, bloco 1173-1199): ícone `ic_itembagkor_7`, valor 700, tempo 0s, mesmo ícone: - 
- `9547` (bolsa, bloco 9537-9652): ícone `ic_itembagkor_14`, valor 30000, tempo 0s, mesmo ícone: - 

Lista completa: `dados/tabelas/textos/sem_nome_item.csv` (uma linha por item, com motivo, bloco, categoria, ícone, valor etc.).

## 5. NPCs sem nome

- `chave_sem_texto` (`Name = table_npc_N`): **838** NPCs. `N` = o ID do próprio NPC em **579**; = ID de outro NPC em 217 (só 1 desses tem nome); não é ID de nenhum NPC em 42. Chave `npc_N` em `message_table.csv`: **0** de 838.
- `vazio` (`Name` vazio e sem texto): **558** NPCs. **CORRIGIDO (rodada 4):** destes, 446 nao tem a chave `npc_<ID>` e 112 TEM a chave mas com texto vazio (a frase antiga "sem `npc_<ID>`" so valia para os 446). Por outro lado, dos 611 NPCs com `Name` vazio no `npc.dat`, 156 resolvem por `npc_<ID>` e nao estao entre os 558. Os 838 `chave_sem_texto` conferem; no `npc.dat` bruto sao 843 `table_npc_*`, e 5 deles tem `npc_<ID>` proprio (entram em `message_table`).
- Faixas de ID (milhar: quantidade) em `table_npc_N`: [(0, 215), (1, 1), (2, 34), (3, 1), (5, 1), (7, 26), (8, 157), (9, 113), (11, 1), (16, 248), (30, 1), (31, 40)]; em `vazio`: [(0, 7), (1, 87), (2, 38), (3, 95), (4, 1), (5, 11), (6, 58), (7, 18), (8, 70), (9, 83), (11, 27), (16, 48), (31, 15)].
- HP zero: 3 (cru) e 14 (vazio); com título: 76 e 4; têm o mesmo `ModelID` de algum NPC que tem nome: 411 e 203. São NPCs de combate/cena normais (nível, HP, modelo), não entradas de teste.
- `message_table.csv` tem 3.615 chaves `npc_N`; 283 delas não casam com nenhum ID de NPC do `npc.dat` (restos de NPCs removidos ou de outra versão; nenhuma é o `N` de um `table_npc_N`: casadas = 0).
- **Mecanismo:** não achei no `client.exe` a string `table_`, o literal `npc_` nem imediato `tabl`/`ble_`; a leitura de célula (`0xA37A00`) é um `strcmp` de coluna simples, sem tradução de prefixo. Como `npc_<ID>` do `message_table` (3.220 nomes) chega ao NPC então, não está provado por mim (por script Lua via `ILan`, ou o `message_table` ser a fonte e o `npc.dat` só trazer o marcador). INFERIDO: sem `npc_<ID>`, o NPC mostra a chave crua, como o usuário viu na memória (`table_npc_NNNNN`).
- O pacote só tem scripts de configuração extraídos (336 `.lua`); os scripts de UI que chamam `GetLan` não estão extraídos aqui: seria o próximo passo.

## 6. DESCONHECIDO / próximos passos

- O que cada tela mostra com nome de item vazio (dica, loja, bolsa, chat): não decompilado; confirmar ao vivo lendo `item+0x1C` de um item da faixa (ex. 10183) e vendo a tela, com a memória do jogo só lida.
- Se o servidor sobrescreve o nome de itens dessas faixas.
- Onde `item_desc_table_split` entra (um uso em `0x56xxxx`).
- Quem monta `npc_<ID>` a partir de `table_npc_N` (provável script Lua + `ILan`).

## 7. Reproduzir

`py310 -I scripts/nom_gerar.py` (lê `dados/tabelas/dat/item.csv` e `dados/tabelas/textos/{item,npc,mensagens}.csv`; gera `dados/tabelas/textos/sem_nome_item.csv` e este arquivo). Código: `dados/c/00556EC0.c`, `00563270.c`, `00564A80.c`, `00541180.c`, `0054CAA0.c`, `0054CBE0.c`, `00A37A00.c`.
