# Visão: a métrica do RaaskiBot contra o `find_template` (24/10/2026)

> Porquê medido de `blazesbot/core/vision/tolerancia.py` e
> `blazesbot/tools/comparar_tolerancia.py`. A engenharia reversa completa (casador, captura,
> os 44 usos, os assets) mora FORA do projeto, em
> `D:\Versoes do Bot\RaaskiBot\Descobertas\RaaskiBot_area_visao.md`.

## O que o RaaskiBot faz

- **Sem OpenCV.** Casador próprio (`FUN_0053cb2c`): RGB absoluto, `|dB|,|dG|,|dR| <= 32`,
  nota = fração dos pixels opacos dentro da tolerância, pixel-âncora + desistência cedo,
  máscara por alfa que nenhum dos 377 modelos dele usa. Devolve o 1º acerto em ordem
  raster, não o melhor. Sem Canny, sem binarização, sem cinza, sem escala.
- **Não procura nada no mundo 3D por imagem.** Os 24 modelos de `images\npc` são retratos
  do QUADRO DO ALVO, usados por dois caminhos:
  - **mob/boss** (Gun Witch, Blaze Skull Marshal, Coral Goblin, Specter*): TAB + retrato no
    quadro do alvo, zero clique (`004b4f88`, `0048bc74`, `0049275c`);
  - **NPC** (Altar, Skull Herald, Transport Fay…; NPC não vira alvo por TAB), só em
    `TeleportTo` (`0048613c`): escreve a câmera (0, 40, 380), anda até o tile exato, calcula
    o ponto a partir do CENTRO da tela escalado pela altura/768, e clica com o DIREITO em
    x−50, −30, −10, +10, +30 (mesmo y, 20 ms) até a MEMÓRIA dizer `dialogWindow == 0x4187`
    (16775); espera 200 ms; opcionalmente confere o retrato em (450,10,700,100) a 0,95
    (o clique seleciona o NPC) e, depois de 8 diálogos errados, ESC.
  O "3D" dele é geometria + varredura de cliques, não imagem. O BlazesBot já tem o
  equivalente (câmera fixa antes da conversa, `halo` de vizinhos, rajada que pergunta,
  escala pela altura). A única lacuna: ele decide "diálogo aberto" pela imagem; o
  `dialog_open` (16775) da memória passou a ser MEDIDO ao lado em 24/10/2026
  (`bot/medicao_do_dialogo.py`).

## A medição

`python -m blazesbot.tools.comparar_tolerancia` — 37 quadros reais de 1024×768
(`logs/avisos`, `logs/diagnostico-servidor`, `logs/afericao_aliado`, `logs/`) × 71 modelos
da `data/templates`, tela inteira, as duas métricas no MESMO quadro. Referência: o
`find_template` atual ("presente" = ccoeff >= 0,87); limiar da tolerância 0,9 (o do RaaskiBot).

22 modelos têm algum quadro presente; 49 não têm (SEM DADOS). Pelo veredito com o limiar
0,9 do RaaskiBot: 21 REPROVADA, 1 aprovada. Mas o limiar é dele, ajustado nos modelos dele;
o que não depende de corte é a **margem** (menor nota presente − maior nota ausente):

| margem da tolerância | modelos |
|---|---|
| negativa (não separa presente de ausente) | 14 — `state_in_world_bar`, `state_in_world_chat`, `dialogo_seta_baixo`, `janela_fechar`, `win.bmp`, `cancel.bmp`, `btn_delete_item`, `state_slot_vazio`, os 2 `state_convite_palavra_*`, 4 dos 5 `servidor_*` |
| positiva, mas menor que a do ccoeff | 6 — `state_server_list`, `state_dialogue`, `state_block_list`, `state_bag_tabs`, `state_bag_permanent`, `janela_moldura` |
| MAIOR que a do ccoeff | 2 — `janela_de_dado_titulo` (+0,717 × +0,223) e `servidor_tiger_fish_ww` (+0,721 × +0,536; "REPROVADA" só pelo corte 0,9) |

- **Onde perde:** `state_in_world_bar` (barra do jogo): ccoeff separa com margem **+0,789**, a
  tolerância fica em −0,048. `dialogo_seta_baixo`: presente em 36 quadros, a tolerância não
  passa de 0,84 em nenhum. É o brilho deslocado pela janela translúcida e pelo realce de
  seleção — o que a correlação normalizada absorve e a diferença absoluta de 32 não.
- **A âncora não explica a perda:** medida SEM âncora, direto no pico do ccoeff, a nota segue
  baixa (`state_in_world_bar` 0,52 em 17/17; `servidor_white_horse_new` 0,18 em 20/20).
- **O único acerto que o ccoeff não teve:** `return_charm` em `logs/afericao-do-deletador.png`
  — o ícone ESTÁ lá (conferido no PNG), com o badge "23" por cima; ccoeff em cinza deu 0,79
  (< 0,87), a tolerância 0,913. Ressalva: o deletador real usa `colorido=True` com limiar
  próprio, não o cinza a 0,87 desta referência.
- **Custo, em série (sem concorrência):** ccoeff ~11 ms por busca na tela inteira; tolerância
  27 ms a **23,5 s** (2,4× a ~2100×; modelo de fundo escuro faz a âncora casar em centenas de
  milhares de posições). Na rodada dos 71 modelos, com 24 processos concorrentes, os tempos
  absolutos saíram ~5× inflados; a proporção é a mesma.
- **Máscara por alfa:** nenhum dos 377 modelos do RaaskiBot (55 de `misc`/`npc`, 74 PNG e 248
  BMP de `items`) tem pixel com alfa < 51 — a máscara dele nunca atua.

## Decisão

- **Nada muda no bot.** `find_template` (ccoeff em cinza) segue sendo o casador. A
  tolerância fica como INSTRUMENTO: ninguém decide com ela.
- **Não adotados, e por quê:** retrato como identidade do alvo (regressão contra MEMÓRIA
  PRIMEIRO); captura só do ROI (contra "uma captura por decisão"); 1º acerto em ordem raster
  (pior que o pico). O cache de região ±80 px segue como P6 (MEDIR) no comparativo.
- **Os dois modelos em que a tolerância separa melhor** (`janela_de_dado_titulo`,
  `servidor_tiger_fish_ww`) já funcionam com o ccoeff (margem +0,22 e +0,54, sem erro nos
  quadros): trocar custaria 2–13× de tempo para ganhar folga que ninguém está usando.
- **Reabrir só se** surgir modelo LISO (pouca variância, ccoeff mal definido) que o
  `barra.py` não cubra: rodar `comparar_tolerancia --modelo <nome>` e exigir "aprovada".
