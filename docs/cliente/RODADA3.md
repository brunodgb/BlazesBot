# Rodada 3 - consolidacao (21/12/2026)

Fontes: `textos.md`, `dat_colunas.md`, `rede2.md`, mais a verificacao das tabelas (`dat_tabelas.md`). Somente leitura. OBSERVADO = visto em dado/codigo; INFERIDO = deduzido; DESCONHECIDO = nao achado.

## Achados

1. **As 48 tabelas "sem leitor" sao CSV, nao .dat** (OBSERVADO: Serialize stub `ret 4`). Ja estao em `dados/tabelas/csv/`, reabertas do pacote e identicas. 6 CSV nao existem no pacote (Gift, GiftBag, Lineup, LineupPos, StoneExp, TrafficAutoWalk). Contagem antiga de registros estava errada em 37 de 41 (cabecalhos de 2-3 linhas): usar `dat_tabelas.md`.
2. **Textos** (`textos.md`): nomes/descricoes de skill, item, effect, task e NPC ficam em `local\euramerican\language\*.csv`, chave = ID do .dat; NPC por `message_table["npc_<ID>"]`. Cobertura: task 97%, npc 76%, item 59%, effect 57%, skill 44%. **4.205 itens sem nome** em qualquer CSV (DESCONHECIDO a origem; hipotese: o servidor manda). 838 NPCs so com a chave `table_npc_N` (o jogo mostra a chave crua).
3. **Colunas** (`dat_colunas.md`): `ViewRange/MoveRange/ControlRange/Courage/IsBoss/Circle/PatrolPath/Underling` NAO estao em npc.dat; estao em `npc_rebirth` (5477 registros, 146 IsBoss, reverificado: contagem == cabecalho, ids unicos). Tempo de recarga do skill = `CDTime` (ms); `LoadingTime` NAO e tempo (e flag 0/1); duracao do effect = coluna `f_0044` (ms). Falta nomear ~200 colunas `f_XXXX` (INFERIDO/DESCONHECIDO por coluna, ver `confianca`).
4. **Rede** (`rede2.md`): timeout de 180 s sem dado derruba o cliente (motivo 3, `0xB12120`); keepalive a cada 30 s; compressao LZO1X (INFERIDO forte); chave XOR `s/13` provada em 210/210 seeds; erro de `send` grava errno WSA (>= 10000) em `[conn+0x15C]`. 708 eventos catalogados com assinatura (`rede2_tabela_mensagens.tsv`); ids de fio dependem de prova ao vivo elevada. Anti-robo: pergunta com 4 alternativas, resposta digitada pelo usuario; anti-debug fecha o cliente (`PostQuitMessage`) se detectar depurador.
5. **Sentido do jogo**: Exp crescente (niveis 1..99); Ectype lista 27 instancias; ReqLev 25/45/65 casam com HH/BC/CWC (INFERIDO por nivel e nome de pasta, nao provado).

## Decisoes que mudam o bot (todas dependem de prova ao vivo antes de ligar)

- **Distancia de agro/leash por mob**: ler `npc_rebirth` (ViewRange, ControlRange) em vez de constante; unidade nao medida.
- **Boss por npcId** (IsBoss + SpecialEvent OnDead) em vez de nome (nome muda por idioma/texto).
- **Skill pronta por memoria**: `CDTime`/`PublicCDTime` do skill.csv; nao usar `LoadingTime` como tempo.
- **Nome de item/NPC**: usar `textos/` com a chave certa; nao confiar em `Name` do .dat (vazio ou mojibake GBK).
- **Sinais de queda adicionais** (`rede2.md` secao 6): `[mgr+0x24]` 1->0, `[conn+0x15C]` (motivo), frescor de `[conn+0xFC]` > 60 s. Complementam, nao substituem, `avaliar_saude`.

## Pendencias (prioridade)

1. ALTA: provar ao vivo ViewRange/ControlRange vs comportamento real do mob; e `CDTime` vs recarga medida.
2. ALTA: confirmar no loader de cada CSV quantas linhas de cabecalho o exe pula e qual arquivo vence em Dungeon/Relation (common x euramerican).
3. MEDIA: origem dos 4.205 nomes de item (ler um id sem texto ao vivo); ligar `table_interview_N`/`useitem_N` das quests.
4. MEDIA: nomear as colunas `f_XXXX` restantes (item 78, effect 81, npc 26, skill 14).
5. MEDIA (rede): ids de fio dos 708 eventos (sessao elevada), conteudo do Lua `0x3FC`, LZO1X por emulacao.
6. BAIXA: `dat_nomear.py` original (gerador dos `_nomes_*.tsv`) foi sobrescrito e nao recuperado; os `_nomes_*` gerados continuam validos.
