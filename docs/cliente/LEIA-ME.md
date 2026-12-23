# Engenharia reversa do cliente do jogo (client.exe 6403)

Esta pasta guarda o que a engenharia reversa do `client.exe` do Talisman Online
descobriu e o que isso pode melhorar no bot. Começou em 20/12/2026, com o lag da
conta01, e virou um levantamento do cliente inteiro em 21/12/2026.

**Alvo:** `client.exe` da versão 6403 (`game.ver`), 32 bits, carregado em
`0x00400000` sem ASLR. SHA-256
`91b90127cd5fb9daabc48476a1806e24598ac3586b66fa90e76ed3383d41bbd8`.

## O que vale para quem lê

- **Tudo aqui é leitura do executável e de memória.** Nada foi escrito no jogo
  além do que o Zelador já faz (ver abaixo).
- **Nenhum número daqui sustenta decisão do bot antes de medido ao vivo.** A regra
  do projeto vale: memória e comando primeiro, e só depois de provado no log ou
  no jogo. Cada item traz como provar.
- **Observado** quer dizer que a desmontagem ou a leitura foi conferida.
  **Inferido** quer dizer que veio de nome, de ordem ou de comparação.
- Os relatórios foram escritos por agentes e conferidos por um segundo agente que
  tentou derrubar cada achado. A síntese já vem com o veredito (confirmado,
  parcial, refutado).

## Onde está cada coisa

| o quê | onde |
|---|---|
| Este índice e os relatórios | `docs/cliente/` |
| Ranking do que agregar ao bot, listas prontas para os outros docs | [`SINTESE.md`](SINTESE.md) |
| Ferramentas, dumps e diário da RE | `C:\Program Files (x86)\TalismanOnline\Descobertas\` (`ESTADO.md` primeiro) |
| Ponteiros novos, ainda sem medição ao vivo | `docs/PONTEIROS.md`, seção 3.10 |
| Regras do jogo vistas nos dados do cliente | `docs/REGRAS-DO-JOGO.md`, seção "Vistas na engenharia reversa" |
| Corrente de timers por id (já em uso) | `docs/PONTEIROS.md` tmr-22; `docs/decisoes/fps-do-cliente.md` |

## Relatórios por frente

| frente | assunto | relatório |
|---|---|---|
| inventário | seções, imports, bibliotecas, `config.ini`, strings, linha de comando | [`inventario.md`](inventario.md) |
| rede | conexão, estado de queda, estatísticas, pacotes, compressão | [`rede.md`](rede.md) |
| Lua | registro das funções, versão do Lua, fichas que faltam | [`lua.md`](lua.md) |
| tabelas | pacote `data.evp`, tabelas CSV e `.dat`, o que já foi extraído | [`tabelas.md`](tabelas.md) |
| dat | formato dos `.dat` e as 6 tabelas decodificadas | [`dat.md`](dat.md) |
| dat_geral | as 54 tabelas: só 6 são `.dat`, as outras 48 vêm de CSV puro (368 exportados) | [`dat_geral.md`](dat_geral.md) |
| textos | nomes e descrições de skill, item, NPC, quest e efeito (CSVs de idioma) | [`textos.md`](textos.md) |
| dat_colunas | nomes das colunas `f_xxxx` das 6 tabelas `.dat` | [`dat_colunas.md`](dat_colunas.md) |
| rede2 | protocolo: funções pendentes, ids de mensagem, anti-robô, sinais de queda | [`rede2.md`](rede2.md) |
| dat_grupo0 | `npc_rebirth` (renascimento de NPC) nomeado | [`dat_grupo0.md`](dat_grupo0.md) |
| dat_tabelas | catálogo das 54 tabelas | [`dat_tabelas.md`](dat_tabelas.md) |
| RODADA3 | resumo da rodada 3: achados, decisões, pendências | [`RODADA3.md`](RODADA3.md) |
| csv_loaders | como o exe lê os 41 CSV: cabeçalho, codificação, qual arquivo vence | [`csv_loaders.md`](csv_loaders.md) |
| nomes_faltantes | 4.205 itens e 838 NPCs sem nome: origem e o que o cliente mostra | [`nomes_faltantes.md`](nomes_faltantes.md) |
| dat_colunas2 | colunas `f_xxxx` restantes nomeadas (item, effect, NPC, skill, task) | [`dat_colunas2.md`](dat_colunas2.md) |
| rede3 | protocolo estático: LZO1X, XOR, opcodes, Lua `0x3FC`, anti-robô | [`rede3.md`](rede3.md) |
| RODADA4 | rodada 4: verificação independente, correções e pendências | [`RODADA4.md`](RODADA4.md) |
| pacote | inventário do `data.evp`, formatos e extração (rodada 5, **ainda sem verificação independente**) | [`pacote.md`](pacote.md) |
| cenas | mapas, portais, spawns, bosses e IA por cena (rodada 5, **ainda sem verificação independente**) | [`cenas.md`](cenas.md) |
| quests | quests, diálogos, drops, preços e lojas (rodada 5, **ainda sem verificação independente**) | [`quests.md`](quests.md) |
| entidades | layout em memória de jogador, NPC, item, bolsa, skills (rodada 5, **ainda sem verificação independente**) | [`entidades.md`](entidades.md) |
| sistemas | time, loja, bolsa, montaria, pet, teleporte, chat (rodada 5, **ainda sem verificação independente**) | [`sistemas.md`](sistemas.md) |
| arquivos | pasta do jogo: launcher, updater, DLLs, configs (rodada 5, **ainda sem verificação independente**) | [`arquivos.md`](arquivos.md) |
| deteccao | o que o cliente vê e reporta; risco das técnicas do bot (rodada 5, **ainda sem verificação independente**) | [`deteccao.md`](deteccao.md) |
| funcoes | mapa das funções do exe por subsistema (rodada 5, **ainda sem verificação independente**) | [`funcoes.md`](funcoes.md) |
| COBERTURA | Cobertura da engenharia reversa (gerado por scripts/cobertura.py) | [`COBERTURA.md`](COBERTURA.md) |
| combate | Combate: expressões CExpr, fórmulas, conjuração, recarga, buffs e gatilhos | [`combate.md`](combate.md) |
| formatos | Formatos de arquivo do data.evp | [`formatos.md`](formatos.md) |
| lua_scripts | Frente LUA (scripts): todo o Lua do cliente, extraído, descompilado e catalogado (21/12/2026) | [`lua_scripts.md`](lua_scripts.md) |
| motor_bibliotecas | Motor e bibliotecas do client.exe (o que não é lógica de jogo) | [`motor_bibliotecas.md`](motor_bibliotecas.md) |
| dat_lote0 | significado das 6 tabelas `.dat` | [`dat_lote0.md`](dat_lote0.md) |
| mundo | jogador, entidades, skills, buffs, morte, ação | [`mundo.md`](mundo.md) |
| telas | árvore de janelas, visibilidade, texto de diálogo | [`ui.md`](ui.md) |
| regras | linguagem de fórmulas `CExpr_*`, ódio, perdas, instâncias | [`regras.md`](regras.md) |
| motor | laço de quadro, FPS, vazamentos | [`motor.md`](motor.md) |

## Rodada 2: provas ao vivo (21/12/2026, só leitura)

| prova | relatório | resultado |
|---|---|---|
| árvore de UI | [`prova_ui.md`](prova_ui.md) | gerenciador `0x12CE2E0` igual em 15 clientes; resolver janela por nome leva 0,1 a 3,6 ms e dá o mesmo endereço do scan do heap (2,3 a 3,3 s). Ressalvas: nenhum cliente estava no login; o bit de visível da bolsa pisca de verdade |
| conexão | [`prova_net.md`](prova_net.md) | cadeia confirmada em 11 de 11; estado 3 em todos. O sinal útil de queda é a cadeia ir a 0, não o estado 4. Queda real nunca observada |
| skill e buff | [`prova_skill_buff.md`](prova_skill_buff.md) | regra de "pronta" fechada (`fim - agora <= 0` e global livre; a flag mente em 10 a 20% das leituras); buffs lidos com o nó `+8` como ponteiro do objeto. Corrige a `SINTESE.md` |

Onde `SINTESE.md` e as provas divergem, valem as provas e a seção 3.10 do `PONTEIROS.md`.

**Feito (21/12/2026):** formato dos `.dat` decodificado e 6 tabelas em CSV (item, skill,
efeito, quest, NPC, modelo): [`dat.md`](dat.md). As outras 48 tabelas não têm `.dat`: vêm de
CSV puro do pacote, já exportado ([`dat_geral.md`](dat_geral.md)); textos em [`textos.md`](textos.md).
**Falta:** ~200 colunas `f_xxxx`, a origem de 4.205 nomes de item, ids de fio da rede e prova ao vivo de tudo que for usado no bot (ver [`RODADA3.md`](RODADA3.md)).

## O que já virou código

- **Corrente de timers por id** (`blazesbot/core/corrente_de_timers.py`, commit
  `b100b325`). Era a causa do lag da conta01 fora da cave. O Zelador agora tira
  daí os timers parados.

## O que a síntese recomenda (resumo; ordem e detalhes em `SINTESE.md`)

1. Achar janela pela árvore de UI do próprio jogo, sem varrer o heap.
2. Queda de conexão lida da memória, como sinal extra do watchdog.
3. Skill pronta lida da memória (recarga própria e global).
4. Buffs do jogador e do alvo lidos da memória.
5. Detectar a pergunta anti-robô e a trava de conta, só para pausar e avisar.
6. Visibilidade exata das janelas (bit 0 do campo de flags, subindo os pais).
7. Tabela das caves a partir de `ectype.csv`.

Todos pedem prova ao vivo antes de entrar no bot. Nenhum foi implementado ainda.

## O que ainda não se sabe

Está na seção 3 de [`SINTESE.md`](SINTESE.md). Os principais buracos: as 48 tabelas `.dat`
sem leitor ([`dat.md`](dat.md)), os ids de pacote de cada
mensagem, e se o servidor oficial usa o anti-robô.

## Como refazer a análise

No diretório `Descobertas\`: `scripts\ghidra.bat importar <va>...` (uma vez, leva
~11 min), `scripts\ghidra.bat ler <va>...` (descompila para `dados\c\`),
`scripts\ghidra.bat exportar` (funções, strings, símbolos e imports em
`dados\ghidra\`). Os scripts Python (`ler_exe.py`, `vtable.py`, `escritas.py`,
`rtti.py`) usam `pefile` e `capstone` do venv do projeto. Só um Ghidra por vez
abre o projeto.

**Nunca abrir nem copiar** `accounts.json` e `misc\account` da pasta do jogo.
