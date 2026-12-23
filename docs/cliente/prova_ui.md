# prova_ui — gerenciador de UI 0x12CE2E0 ao vivo (só leitura)

Scripts: `scripts/ui_arvore.py` (anda a árvore inteira: nome, endereço, visível efetivo; limite de nós 200k e 20 s)
e `scripts/ui_alvo.py` (resolve uma janela por nome sem andar tudo). Rodados elevados, só ReadProcessMemory.
Os 11 clientes com threads (2424, 61184, 6744, 40636, 13788, 57436, 38048, 60968, 53688, 43716, 26240); 4 com 0 threads ignorados.

## OBSERVADO
- Mesmo endereço em todos: `0x12CE2E0` serve em 11/11 clientes. `[mgr+0x7C]` = sentinela da lista de camadas (heap, valor difere por cliente, ok).
- Camadas idênticas em todos: `$laySystem, layLogin, laySelectChar, layCreateChar, layCreateChar1, layCreateChar2, layWorld, layTop`.
- Widgets por cliente: 11.076 a 11.118. Pai (`+0x1F8`) coerente com o nó de origem em 100% (0 incoerências, 0 truncados). ~66.500 leituras por varredura completa.
- Tempo da varredura COMPLETA em Python puro com 11 threads concorrentes: 6,5 a 7,9 s (GIL + 66 mil RPM). Não serve para laço quente; serve para diagnóstico.
- Tempo da resolução DIRIGIDA por nome (camada por nome + filhos diretos da camada, 1 janela): 0,1 a 0,7 ms; frmItemEx 1,4 a 1,9 ms (fica no fim da lista). Máximo visto 3,6 ms. Sequencial, 5 repetições por janela.
- Contra o scan do heap (`janelas_da_ui.achar`): `frmDialogerEx`, `frmTaskEx`, `frmItemEx` em 2 clientes (61184, 2424) deram o MESMO endereço (6/6), scan 2,3 a 3,3 s. Árvore tinha 1 só objeto por nome (sem cópias). Na comparação dirigida, os 66 endereços (11 clientes x 6 janelas) bateram com os da varredura completa.
- Camadas visíveis em TODOS os 11 clientes: `$laySystem`, `layWorld`, `layTop` = 1; `layLogin`, `laySelectChar`, `layCreateChar*` = 0. Todos estavam no mundo.
- Flags: frmDialogerEx/Task/WorldMap/SaleShop fechados = `0x4186`, aberto = `0x4187` (61184 e 60968 abertos); frmMapEx `0x4187`, frmSelfEx `0x4187`, frmMiniMapEx `0x87`; frmItemEx `0x386`/`0x387`.
- "Pisca" (5 janelas x 20 amostras em 10 s, por cliente): frmDialogerEx, frmTaskEx, frmWorldMapEx estáveis em 10 de 11 clientes; frmMapEx sempre 1. Exceção: em 61184 frmDialogerEx deu `bit0=1110111...` (a 1ª amostra 1, a 4ª... lido como 1,1,1,0,1,1...), com efetiva `0110111...`, ou seja um 0 isolado com o diálogo aberto. **frmItemEx (bolsa) pisca de verdade** em 4 clientes (13788 `1011111111111111011`, 40636 `0101111111101111011`, 6744, 43716, 53688): zeros isolados com a janela "aberta". Efetiva = bit0 próprio (pais sempre 1). Isso confirma o "bit0 pisca" do int-26, ao menos para a bolsa.
- frmItemEx +0x33C (relógio) lido em 13788 durante 40 amostras: valor 0 / atraso = GetTickCount inteiro (~407 milhões ms), o relógio NÃO anda nessa janela (clientes provavelmente não desenhando/minimizados).
- `mgr+0x60` (= `0x12CE340`) é ponteiro de heap que muda por cliente (ex.: 0x4c15488, 0x4c59478), `mgr+0x78` idem. Não é rebase de endereço.

## Reconciliação de rótulo PONTEIROS int-16 / int-26
- INFERIDO (forte, bate com os dados): `0x12CE2E0` NÃO está morto. É o PRÓPRIO objeto do gerenciador (inline), não um ponteiro. O comentário antigo (`[0x12ce2e0]+0x18` desalinhado) lia o objeto como se fosse ponteiro.
- `0x12CE340` = `mgr+0x60`, campo-ponteiro (contêiner) dentro do gerenciador. As cadeias `CHAIN_BAG_OPEN [0x12CE340]+0x18,...` funcionam porque partem desse campo; o "+0x60 rebase" é coincidência de offset, rótulo errado. Correção sugerida: int-16 = "campo mgr+0x60 do gerenciador de UI (0x12CE2E0)"; raiz da árvore é `0x12CE2E0` sem desreferência.
- int-26 "bit0 pisca reprovado": vale para frmItemEx (observado, zeros isolados com janela aberta), mas getVisible do jogo lê exatamente esse bit; para diálogo/venda/mapa não piscou (1 zero isolado em 1/11 no diálogo). Não é universalmente reprovado; é janela-específico.

## Decisão
Dá para substituir o scan do heap por resolução dirigida pela árvore: mesmo endereço (66/66 e 6/6 vs scan), 0,1 a 3,6 ms contra 2,3 a 3,3 s, sem cópias duplicadas, e acha janela que nasce só quando aparece.
Ressalvas:
1. Só provado com todos os clientes no mundo. NÃO medido em login/seleção (nenhum cliente estava lá): a hipótese "camada visível = tela ativa" fica só plausível (layLogin etc. = 0 no mundo); falta amostra em tela de login.
2. Visibilidade: usar bit0 + pais, mas com debounce/votação (ex.: 2 de 3 leituras), pois frmItemEx pisca. Não confiar em amostra única.
3. Endereços de widgets não são fixos entre clientes; guardar o endereço por pid, reresolver se a leitura de vtable/nome falhar (janela pode ser recriada).
4. Não comparado com o relógio `+0x33C` (ele não andava); a prova "bit0 vs desenhado" fica em aberto.
5. Ler tudo sem suspender threads pode pegar lista no meio de mutação; houve 0 incoerências em 11 varreduras, mas manter limite de nós e tratar OSError.
6. Para `visivel_pelo_jogo` (Lua getVisible) a leitura direta também serve com cliente minimizado; vantagem: não precisa do ClientGate.

## EM ABERTO
- Tela de login/seleção/criação (layLogin etc.).
- Janelas de venda realmente abertas e o comportamento do bit0 na transição abrir/fechar.
- Causa do pisca da bolsa (jogo ou bot/ação externa).

## Verificação adversarial (relido ao vivo, só leitura, 21/12/2026)
- CONFIRMADO: 0x12CE2E0 igual nos clientes; dword0 = 0xf2d778 (vtable na imagem) => objeto inline, não ponteiro; 8 camadas e visibilidade iguais em 15/15; mgr+0x60 heap distinto por cliente.
- REFUTADO em parte: mgr+0x78 = 0x0 em 15/15 agora (relatório dizia ponteiro de heap).
- CONFIRMADO: pisca da bolsa reproduzido em 5 clientes (6744, 40636, 13788, 53688, 43716); fechados ficam 0 estável (flags 0x386); +0x33C = 0 em 11/11.
- CONFIRMADO: walk de 1 cliente isolado = 11090 widgets, 66527 leituras, 0 incoerências, 0,3 s; dirigida = walk em 6/6 janelas (cliente 13788).
- Dialoger: 1 zero em 1 amostra, "provável abertura" é especulação; não reproduzido (dialoger fechado agora).
- Scripts: scripts/vfy_ui.py.
