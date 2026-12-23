# TEMPOS — tudo que o bot ESPERA

> **GERADO. Não edite à mão.**
> `./.venv-py315/Scripts/python.exe -m blazesbot.core.indice_de_tempos`
> Travado por `tests/test_indice_de_tempos.py`: mexeu num tempo e não regerou,
> a suíte reprova.

## REGRA PERMANENTE

**Todo tempo novo — constante OU literal no meio de uma função — entra aqui.**
Não por disciplina: a extração acha sozinha, e o teste reprova se o arquivo
estiver velho. Basta regerar.

O que NÃO se faz sozinho é o **ponto de restauração**. Ver a seção
"Se você mudou um tempo e deu errado", no fim.

## Como ler a coluna NATUREZA

| natureza | o que é | mexer nele significa |
|---|---|---|
| **TETO** | prazo máximo; quem responde antes não paga | encurtar arrisca **o caso lento**, não o comum |
| **PASSO** | cadência de uma pergunta em laço | encurtar gasta **CPU**, não relógio |
| **FIXO** | espera **CEGA**: paga sempre, inteira | é **aqui** que há tempo a ganhar |

A regra do projeto é *"onde havia espera cega, agora se PERGUNTA"*. Cada **FIXO**
desta lista é ou uma exceção justificada, ou dívida que ninguém converteu ainda.

## A coluna ORIGINAL

`=` significa que o valor está como o de referência. **`⚠` significa que alguém
mudou** — e a coluna mostra de quanto era. É o ponto de restauração.


**784 tempos catalogados** — 314 FIXOS (espera cega), 470 entre TETO e PASSO.


**18 estão diferentes do original:** `PASSO_DE_ESPERAR_O_NO`, `FATIA_DE_ESPERA`, `INTERVALO_ENTRE_INVOCACOES`, `SEGUNDOS_DO_PASSO_DO_SHUFFLE`, `SEGUNDOS_POR_TENTATIVA_NO_ALTAR`, `TETO_DA_FADA_POR_ULTIMO`, `TETO_DA_CURA_NO_CHEFE`, `TETO_DA_ENTRADA`, `PASSO_DA_ESPERA_DA_ENTRADA`, `PASSO_FORA_DA_CAVE`, `TETO_DE_REVIVER_SOZINHO`, `ESPERA_PELO_SERVIDOR_FORA_DO_AR`, `ESPERA_SERVIDOR_FORA`, `ESPERA_SERVIDOR_FORA_MAX`, `SEGUNDOS_CONECTANDO`, `LIMITE_INICIAL_DA_ESPERA_DO_DIALOGO`, `CADENCIA_DAS_CONFERENCIAS`, `PASSOS_DO_APP`


## FORA DA CAVE — venda em Stone City

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `TETO_PELO_CAMINHO_DO_JOGO` | 45 s | *novo* | TETO | [vendor.py:51](blazesbot/bot/bc/vendor.py#L51) | `travel_to_vendor, quest_do_dia` |  |
| *literal em* `buy_supplies` | 0.4 s | = | FIXO | [vendor.py:349](blazesbot/bot/bc/vendor.py#L349) | `buy_supplies` | Compra a Pedra de Retorno gasta, no mesmo NPC da venda. |
| *literal em* `buy_supplies` | 0.25 s | = | FIXO | [vendor.py:358](blazesbot/bot/bc/vendor.py#L358) | `buy_supplies` | Compra a Pedra de Retorno gasta, no mesmo NPC da venda. |
| *literal em* `buy_supplies` | 0.3 s | = | FIXO | [vendor.py:362](blazesbot/bot/bc/vendor.py#L362) | `buy_supplies` | Compra a Pedra de Retorno gasta, no mesmo NPC da venda. |
| *literal em* `buy_supplies` | 0.35 s | = | FIXO | [vendor.py:367](blazesbot/bot/bc/vendor.py#L367) | `buy_supplies` | Compra a Pedra de Retorno gasta, no mesmo NPC da venda. |
| *literal em* `vender_em_ciclos` | 0.2 s | *novo* | FIXO | [vendor.py:553](blazesbot/bot/bc/vendor.py#L553) | `vender_em_ciclos` | Já em Stone City: caminhar até o Rich e vender, insistindo em ciclos. |
| *literal em* `vender_em_ciclos` | 0.5 s | *novo* | FIXO | [vendor.py:592](blazesbot/bot/bc/vendor.py#L592) | `vender_em_ciclos` | Já em Stone City: caminhar até o Rich e vender, insistindo em ciclos. |


## FORA DA CAVE — painel, diálogos, Fay

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `TETO_DO_TELEPORTE_DA_FAY` | 2 s | = | TETO | [ui_service.py:73](blazesbot/bot/bc/ui_service.py#L73) | `viajar_para_ghost_din_woods, _esperar_o_teleporte` | TELEPORTE DA FAY (Stone City -> Ghost Din Woods) |
| `PASSO_DA_ESPERA_DO_TELEPORTE` | 0.08 s | = | PASSO | [ui_service.py:74](blazesbot/bot/bc/ui_service.py#L74) | `viajar_para_ghost_din_woods, _esperar_o_teleporte (+1)` |  |
| `TETO_DA_SAIDA_DA_CAVE` | 1.5 s | = | TETO | [ui_service.py:78](blazesbot/bot/bc/ui_service.py#L78) | `sair_da_cave` | A saída da cave: o MESMO 1,5 s que era gasto cego depois do clique no link, |
| `TETO_POR_TENTATIVA_NA_ENTRADA` | 2.5 s | = | TETO | [ui_service.py:133](blazesbot/bot/bc/ui_service.py#L133) | `_encostar_para_a_reserva, garantir_coordenada_da_entrada` | TETO de cada tentativa -- não é o tempo gasto, é o limite. Quem encerra é a |
| `SEGUNDOS_ENTRE_REAPLICACOES` | 120 s (2 min) | = | FIXO | [ui_service.py:170](blazesbot/bot/bc/ui_service.py#L170) | `_reaplicar_o_petbug_se_preciso` | Espaço mínimo entre duas reaplicações vindas DAQUI. |
| *literal em* `_dar_tempo_ao_portal` | 1.5 s | *novo* | FIXO | [ui_service.py:724](blazesbot/bot/bc/ui_service.py#L724) | `_dar_tempo_ao_portal` | A espera depois do link do altar, uma só para o caminho pela memória |


## FORA DA CAVE — montaria e trajeto

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `INTERVALO_RECLIQUE` | 1.1 s | = | FIXO | [navegacao.py:102](blazesbot/bot/navegacao.py#L102) | `follow_path` | Intervalo MÁXIMO entre cliques enquanto anda. Não é a cadência normal -- o |
| `TETO_DO_PAINEL_DE_ARREDORES` | 1 s | *novo* | TETO | [navegacao.py:114](blazesbot/bot/navegacao.py#L114) | `travel_via_surroundings` | TETO da pergunta pelo painel Surroundings (era 0,5 s fixos; 13/10/2026). |
| `PASSO_DO_PAINEL_DE_ARREDORES` | 0.1 s | *novo* | PASSO | [navegacao.py:115](blazesbot/bot/navegacao.py#L115) | `travel_via_surroundings` |  |
| `SEM_PROGRESSO_SEGUNDOS` | 1.2 s | = | FIXO | [navegacao.py:121](blazesbot/bot/navegacao.py#L121) | `follow_path` | Sem aproximar-se do alvo por este tempo, considera travado. |
| `TETO_PRESO_NO_MESMO_PONTO` | 30 s | = | TETO | [navegacao.py:137](blazesbot/bot/navegacao.py#L137) | `destravar_pelos_vizinhos, follow_path` | TETO PARA FICAR PRESO NO MESMO WAYPOINT, sem conseguir manobra nenhuma. |
| `SEGUNDOS_PARADO_DE_VERDADE` | 1.5 s | = | FIXO | [navegacao.py:167](blazesbot/bot/navegacao.py#L167) | `follow_path` | PERSONAGEM COMPLETAMENTE PARADO DENTRO DA CAVE |
| `SEGUNDOS_POR_TENTATIVA_DE_DESTRAVAR` | 4 s | = | FIXO | [navegacao.py:201](blazesbot/bot/navegacao.py#L201) | `destravar_pelos_vizinhos` | Prazo para alcançar CADA candidato da manobra de destravamento. |
| `SEGUNDOS_POR_CLIQUE_CIRCULO` | 1 s | = | FIXO | [navegacao.py:277](blazesbot/bot/navegacao.py#L277) | `_clicar_offset_e_verificar` | Janela por ponto do círculo para saber se o clique fez o personagem andar. |
| `INTERVALO_MANUTENCAO` | 0.6 s | = | FIXO | [navegacao.py:279](blazesbot/bot/navegacao.py#L279) | `follow_path` | Cadência da manutenção durante o deslocamento (poção). |
| `INTERVALO_REMONTAR` | 3 s | = | FIXO | [navegacao.py:290](blazesbot/bot/navegacao.py#L290) | `_pode_tocar_na_montaria, _manter_montaria` | A MONTARIA É PRÉ-REQUISITO DE ANDAR, NÃO UMA OTIMIZAÇÃO -- tudo que este bot |
| `TETO_DO_PORTAO` | 6 s | = | TETO | [navegacao.py:317](blazesbot/bot/navegacao.py#L317) | `__init__, garantir_montaria_para_andar` | A ORDEM DO PORTÃO: CONFERIR -> ATIVAR -> CONFIRMAR -> ANDAR |
| `SEGUNDOS_ANTES_DE_CUTUCAR` | 10 s | = | FIXO | [navegacao.py:377](blazesbot/bot/navegacao.py#L377) | `destravar_ao_entrar, _passo_para_destravar_a_montaria` | Quanto esperar, desde a PRIMEIRA tentativa, antes de andar um passo. Numero do |
| `PASSO_PARA_DESTRAVAR_A_MONTARIA` | 6 s | = | PASSO | [navegacao.py:385](blazesbot/bot/navegacao.py#L385) | `_passo_para_destravar_a_montaria` | O tamanho do passo, em unidades de posicao. Numero do usuario ("6px"). |
| `PASSO_AO_ENTRAR_NA_CAVE` | 3 s | = | PASSO | [navegacao.py:387](blazesbot/bot/navegacao.py#L387) | `destravar_ao_entrar` | METADE dele ao ENTRAR na cave (16/09/2026, *"qualquer andada ja resolve"*). |
| `INTERVALO_PARADA_POCAO` | 10 s | = | FIXO | [navegacao.py:447](blazesbot/bot/navegacao.py#L447) | `_manutencao_em_movimento` | Recarga da PARADA para tomar poção durante o trajeto. |
| *literal em* `wait_until_still` | 0.25 s | = | FIXO | [navegacao.py:653](blazesbot/bot/navegacao.py#L653) | `wait_until_still` | Espera o personagem parar de andar. |
| *literal em* `_abrir_mapa` | 0.5 s | = | FIXO | [navegacao.py:677](blazesbot/bot/navegacao.py#L677) | `_abrir_mapa` |  |
| *literal em* `_fechar_mapa` | 0.3 s | = | FIXO | [navegacao.py:683](blazesbot/bot/navegacao.py#L683) | `_fechar_mapa` |  |
| *literal em* `_mover_pelo_mapa` | 0.2 s | = | FIXO | [navegacao.py:723](blazesbot/bot/navegacao.py#L723) | `_mover_pelo_mapa` | Anda até `alvo` usando o mapa-múndi. |
| *literal em* `_mover_pelo_mapa` | 1 s | = | FIXO | [navegacao.py:729](blazesbot/bot/navegacao.py#L729) | `_mover_pelo_mapa` | Anda até `alvo` usando o mapa-múndi. |
| *literal em* `_clicar_offset_e_verificar` | 0.1 s | = | FIXO | [navegacao.py:1055](blazesbot/bot/navegacao.py#L1055) | `_clicar_offset_e_verificar` | Clique curto num offset e medição: o personagem andou? |
| *literal em* `_parada_para_pocao` | 0.25 s | = | FIXO | [navegacao.py:1133](blazesbot/bot/navegacao.py#L1133) | `_parada_para_pocao` | Desmonta, toma poção e remonta. É a ÚNICA forma que funciona. |
| *literal em* `_parada_para_pocao` | 0.2 s | = | FIXO | [navegacao.py:1144](blazesbot/bot/navegacao.py#L1144) | `_parada_para_pocao` | Desmonta, toma poção e remonta. É a ÚNICA forma que funciona. |
| *literal em* `follow_path` | 0.25 s | = | FIXO | [navegacao.py:1432](blazesbot/bot/navegacao.py#L1432) | `follow_path` | Percorre waypoints em ordem, SEM parar entre eles. |
| *literal em* `travel_via_surroundings` | 0.2 s | = | FIXO | [navegacao.py:1818](blazesbot/bot/navegacao.py#L1818) | `travel_via_surroundings` | Usa o painel Surroundings como teleporte por nome. |
| *literal em* `travel_via_surroundings` | 0.15 s | = | FIXO | [navegacao.py:1820](blazesbot/bot/navegacao.py#L1820) | `travel_via_surroundings` | Usa o painel Surroundings como teleporte por nome. |
| *literal em* `travel_via_surroundings` | 0.4 s | = | FIXO | [navegacao.py:1822](blazesbot/bot/navegacao.py#L1822) | `travel_via_surroundings` | Usa o painel Surroundings como teleporte por nome. |
| *literal em* `travel_via_surroundings` | 0.25 s | = | FIXO | [navegacao.py:1835](blazesbot/bot/navegacao.py#L1835) | `travel_via_surroundings` | Usa o painel Surroundings como teleporte por nome. |
| *literal em* `travel_via_surroundings` | 0.5 s | = | FIXO | [navegacao.py:1841](blazesbot/bot/navegacao.py#L1841) | `travel_via_surroundings` | Usa o painel Surroundings como teleporte por nome. |
| *literal em* `travel_via_surroundings` | 0.25 s | = | FIXO | [navegacao.py:1843](blazesbot/bot/navegacao.py#L1843) | `travel_via_surroundings` | Usa o painel Surroundings como teleporte por nome. |
| *literal em* `ensure_mounted` | 1 s | = | FIXO | [navegacao.py:2317](blazesbot/bot/navegacao.py#L2317) | `ensure_mounted` |  |
| *literal em* `ensure_mounted` | 0.25 s | *novo* | FIXO | [navegacao.py:2329](blazesbot/bot/navegacao.py#L2329) | `ensure_mounted` |  |
| *literal em* `ensure_dismounted` | 0.75 s | = | FIXO | [navegacao.py:2376](blazesbot/bot/navegacao.py#L2376) | `ensure_dismounted` |  |


## FORA DA CAVE — pontos exatos

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `TETO_DO_ROLLBACK_NO_ALTAR` | 3.5 s | *novo* | TETO | [mapa_bc.py:212](blazesbot/bot/bc/mapa_bc.py#L212) | `esperar_rollback_no_altar` | Quanto esperar a posição do rollback aparecer depois de o comando do altar |
| `PASSO_DO_ROLLBACK_NO_ALTAR` | 0.05 s | *novo* | PASSO | [mapa_bc.py:213](blazesbot/bot/bc/mapa_bc.py#L213) | `esperar_rollback_no_altar` |  |
| `SEGUNDOS_DESENCALHANDO_O_ALTAR` | 3 s | = | FIXO | [mapa_bc.py:253](blazesbot/bot/bc/mapa_bc.py#L253) |  | Quanto esperar no ponto de vai-e-volta antes de retornar. |
| `SEGUNDOS_POR_TENTATIVA_NA_SAIDA` | 1.8 s | = | FIXO | [mapa_bc.py:301](blazesbot/bot/bc/mapa_bc.py#L301) |  |  |


## A RUN — passos da rotina

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `PASSO_DO_RECONHECIMENTO` | 0.04 s | = | PASSO | [routine.py:155](blazesbot/bot/bc/routine.py#L155) | `_reconhecer_entrada` | PASSO: de quanto em quanto tempo perguntar, dentro da janela. A pergunta é uma |
| `TETO_DE_DISPUTA_SEM_PROVA` | 300 s (5 min) | *novo* | TETO | [routine.py:191](blazesbot/bot/bc/routine.py#L191) | `_do_entrar` | QUANDO TIRAR A PROVA DA PORTA (`prova_de_travamento.guardar`). Era na 15ª |
| `SEGUNDOS_POR_TENTATIVA_NO_ALTAR` | 2.5 s | **1.5 s** ⚠ | TETO | [routine.py:219](blazesbot/bot/bc/routine.py#L219) | `_encostar_exato_no_patamar` | 1,5 -> 2,5 em 01/11/2026: com o teto valendo de verdade, 9 de 41 ajustes |
| `TETO_PARA_SAIR_DE_BATALHA_ANTES_DO_RETORNO` | 20 s | *novo* | TETO | [routine.py:254](blazesbot/bot/bc/routine.py#L254) | `_fora_de_batalha_para_o_retorno` | VENDA DE DENTRO: O RETORNO SÓ FUNCIONA FORA DE BATALHA |
| `PASSO_DENTRO_DA_CAVE` | 0.06 s | = | PASSO | [routine.py:382](blazesbot/bot/bc/routine.py#L382) |  | A PAUSA ENTRE ESTADOS, dentro e fora da cave. Eram literais no laço; quem as |
| `PASSO_FORA_DA_CAVE` | 0.15 s | = | PASSO | [routine.py:383](blazesbot/bot/bc/routine.py#L383) |  |  |
| *literal em* `_do_situar` | 1 s | = | FIXO | [routine.py:564](blazesbot/bot/bc/routine.py#L564) | `_do_situar` | Olha onde o personagem está e entra no estado que faz sentido. |
| *literal em* `_do_preparar` | 0.2 s | = | FIXO | [routine.py:669](blazesbot/bot/bc/routine.py#L669) | `_do_preparar` |  |
| *literal em* `_do_recuperar` | 3 s | = | FIXO | [routine.py:2289](blazesbot/bot/bc/routine.py#L2289) | `_do_recuperar` | Recuperação após morte ou falhas em sequência. |


## DENTRO DA CAVE — combate

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `TETO_PARA_MIRAR_NO_BOSS` | 5 s | *novo* | TETO | [combat.py:74](blazesbot/bot/bc/combat.py#L74) | `fase_do_boss_direto` | "IR DIRETO AO BOSS": TETO de tempo para dar TAB até a mira ser o boss (sai |
| `TETO_DA_CACA_DA_FASE_2` | 10 s | *novo* | TETO | [combat.py:110](blazesbot/bot/bc/combat.py#L110) | `_vigiar_a_virada` |  |
| `TETO_SEM_GOLPE_COM_O_BOSS_MORTO` | 5 s | *novo* | TETO | [combat.py:119](blazesbot/bot/bc/combat.py#L119) | `_depois_do_boss_morto` | O BOSS MORTO -- pedido do usuário, 27/10/2026: a fase 2 a HP 0 para o golpe |
| `TETO_DA_BOLSA_PARADA` | 1 s | *novo* | TETO | [combat.py:125](blazesbot/bot/bc/combat.py#L125) | `_sair_se_o_loot_acabou` |  |
| *literal em* `_curar_antes_da_segunda_fase` | 0.3 s | = | FIXO | [combat.py:763](blazesbot/bot/bc/combat.py#L763) | `_curar_antes_da_segunda_fase` | Cura antes de encostar na fase seguinte, se a conta pedir. |


## DENTRO DA CAVE — outros

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `PASSO_DO_GRID` | 6 s | = | PASSO | [amostragem_de_cliques.py:119](blazesbot/bot/bc/amostragem_de_cliques.py#L119) | `gerar_grid` |  |
| `TETO_DA_AMOSTRA` | 1.5 s | = | TETO | [amostragem_de_cliques.py:138](blazesbot/bot/bc/amostragem_de_cliques.py#L138) | `rodar, amostrar` | Teto da medição. Largo de propósito -- ver o cabeçalho. As aberturas reais |
| `PASSO_DA_MEDICAO` | 0.03 s | = | PASSO | [amostragem_de_cliques.py:143](blazesbot/bot/bc/amostragem_de_cliques.py#L143) | `amostrar` | Passo do laço que pergunta se o diálogo abriu. Cada volta custa uma captura |
| `ASSENTAMENTO_APOS_O_CLIQUE` | 0.125 s | = | FIXO | [amostragem_de_cliques.py:148](blazesbot/bot/bc/amostragem_de_cliques.py#L148) | `amostrar` | Assentamento depois da amostra, antes de reler a posição. É o tempo de o |
| `ESPERA_APOS_O_ESC` | 0.075 s | = | FIXO | [amostragem_de_cliques.py:151](blazesbot/bot/bc/amostragem_de_cliques.py#L151) | `fechar_dialogo` | Espera depois de cada ESC, antes de reconferir se o diálogo fechou. |
| `SEGUNDOS_POR_TENTATIVA_DE_ANCORAR` | 3 s | = | FIXO | [amostragem_de_cliques.py:166](blazesbot/bot/bc/amostragem_de_cliques.py#L166) | `ancorar` |  |
| `ESPERA_ENTRE_LEITURAS_DO_RETRATO` | 0.1 s | *novo* | TETO | [identidade_do_boss.py:48](blazesbot/bot/bc/identidade_do_boss.py#L48) | `_boss_no_retrato` | TETO de "o id continua o mesmo?" entre as duas leituras: dois quadros a 60 fps, |
| `PASSO_DA_ESPERA_DO_RETRATO` | 0.02 s | *novo* | PASSO | [identidade_do_boss.py:49](blazesbot/bot/bc/identidade_do_boss.py#L49) | `_boss_no_retrato` |  |
| `INTERVALO_DO_BATIMENTO` | 15 s | = | FIXO | [localizacao.py:67](blazesbot/bot/bc/localizacao.py#L67) | `_registrar` | Cadência do batimento no diário. Uma linha a cada meio minuto dá uma trilha |
| `SEGUNDOS_PARA_DESCONFIAR` | 3 s | = | FIXO | [localizacao.py:72](blazesbot/bot/bc/localizacao.py#L72) | `_registrar_falha` | Tempo com o nome ilegível a partir do qual o bot passa a tratar a fonte de |
| `PASSO_DA_VARREDURA` | 1 s | *novo* | PASSO | [mob_encostado.py:22](blazesbot/bot/bc/mob_encostado.py#L22) | `ha` | Cadência da varredura no laço da luta: ela custa até ~140 ms. |
| `PASSO_DA_SONDA` | 0.5 s | *novo* | PASSO | [sonda_da_entrada.py:25](blazesbot/bot/bc/sonda_da_entrada.py#L25) | `_observar` | PASSO entre varreduras: resolve "em que trecho da linha ele começou a andar". |
| `PASSO_DA_SONDA` | 0.25 s | *novo* | PASSO | [sonda_da_flag.py:19](blazesbot/bot/bc/sonda_da_flag.py#L19) | `amostrar` | PASSO: ~4 Hz para flag/alvo/HP/MP/pet (leituras baratas). |
| `PASSO_DA_VARREDURA` | 1 s | *novo* | PASSO | [sonda_da_flag.py:22](blazesbot/bot/bc/sonda_da_flag.py#L22) | `_ler_tudo` | PASSO: a varredura de entidades custa dezenas de leituras; 1 Hz basta para |
| *literal em* `rodar` | 0.2 s | = | FIXO | [teste_venda.py:122](blazesbot/bot/bc/teste_venda.py#L122) | `rodar` | Executa a venda na janela JÁ ABERTA desta conta. Bloqueia até terminar. |


## ECOSSISTEMA APP

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `TETO_DA_ESPERA_DO_ALVO` | 2 s | = | TETO | [afericao_do_aliado.py:81](blazesbot/bot/app/afericao_do_aliado.py#L81) | `_medir_a_troca` | Quanto esperar, no máximo, a memória refletir o alvo novo depois do clique. |
| `PASSO_DA_MEDICAO` | 0.02 s | = | PASSO | [afericao_do_aliado.py:85](blazesbot/bot/app/afericao_do_aliado.py#L85) | `_medir_a_troca` | De quanto em quanto tempo perguntar. 20 ms é fino o bastante para o número |
| `SEGUNDOS_ENTRE_POCOES` | 15 s | = | FIXO | [cura.py:143](blazesbot/bot/app/cura.py#L143) | `_curar_com_pocao` | Quanto esperar entre uma poção e a próxima. |
| `SEGUNDOS_SENTADO` | 30 s | = | TETO | [cura.py:175](blazesbot/bot/app/cura.py#L175) | `_curar_sentado` | Teto sentado, para quem não tem tecla de poção configurada. |
| `SEGUNDOS_ESPERANDO_SAIR_DE_BATALHA` | 2 s | = | FIXO | [cura.py:183](blazesbot/bot/app/cura.py#L183) | `_esperar_sair_de_batalha` | Quanto esperar a flag de batalha baixar depois que a macro termina. |
| `SEGUNDOS_PARA_SENTAR_COM_A_POCAO` | 1 s | = | FIXO | [cura.py:194](blazesbot/bot/app/cura.py#L194) | `_a_pocao_saiu` | Quanto esperar o personagem SENTAR depois de apertar a tecla de poção. |
| `PASSO_DA_PERGUNTA` | 0.1 s | = | PASSO | [cura.py:199](blazesbot/bot/app/cura.py#L199) | `_voltar_ao_ponto, _passo` | Cadência de toda pergunta deste módulo. Leitura de memória é ~1 µs; o custo é |
| `FATIA_DE_ESPERA` | 0.08 s | **0.05 s** ⚠ | PASSO | [executor.py:106](blazesbot/bot/app/executor.py#L106) | `_esperar, _dormir (+1)` | Fatia máxima de espera antes de conferir se é para continuar. 0,05 s dá parada |
| `CADENCIA_DO_AVISO_DE_COMIDA` | 300 s (5 min) | = | PASSO | [executor.py:165](blazesbot/bot/app/executor.py#L165) | `_avisar_se_a_comida_esta_presa` | Entre dois avisos de "a comida venceu e a batalha não deixa alimentar". |
| `INTERVALO_ENTRE_INVOCACOES` | 6 s | **10 s** ⚠ | FIXO | [executor.py:174](blazesbot/bot/app/executor.py#L174) | `garantir_pet` | Intervalo mínimo entre dois toques na tecla do pet. |
| `ESPERA_DEPOIS_DE_INVOCAR` | 1 s | = | FIXO | [executor.py:179](blazesbot/bot/app/executor.py#L179) | `garantir_pet` | Espera depois de apertar a tecla do pet, antes de seguir para as teclas da |
| `ESPERA_DEPOIS_DA_LIMPEZA` | 0.3 s | = | FIXO | [executor.py:201](blazesbot/bot/app/executor.py#L201) | `_uma_volta_simples, _recolher_ao_ponto` | Quanto esperar o jogo processar o F1 antes de TABar. |
| `SEGUNDOS_DE_DESISTENCIA_DO_PERIMETRO` | 60 s (1 min) | = | FIXO | [executor.py:215](blazesbot/bot/app/executor.py#L215) | `_recolher_ao_ponto` | Quanto tempo o perímetro fica só MEDINDO depois de desistir. |
| `SEGUNDOS_PARA_CONFIRMAR_A_SAIDA` | 2.5 s | = | FIXO | [executor.py:238](blazesbot/bot/app/executor.py#L238) | `_confirmar_a_saida_de_batalha` | Quanto se espera a flag de combate BAIXAR depois de o alvo cair. |
| `PASSO_DA_SAIDA_DE_BATALHA` | 0.1 s | = | PASSO | [executor.py:242](blazesbot/bot/app/executor.py#L242) | `_confirmar_a_saida_de_batalha` | Passo da conferência ativa acima. É leitura de memória; 0,1 s dá 20 amostras |
| `SEGUNDOS_PARA_O_ALVO_APARECER` | 0.35 s | = | FIXO | [executor.py:275](blazesbot/bot/app/executor.py#L275) | `_esperar_o_alvo_trocar` | O TAB DEIXOU DE SER LINHA DA MACRO |
| `PASSO_DA_CONFERENCIA_DO_ALVO` | 0.16 s | = | PASSO | [executor.py:313](blazesbot/bot/app/executor.py#L313) | `_esperar, _dormir (+1)` | De quanto em quanto tempo perguntar "o alvo morreu?" DENTRO da espera de uma |
| `SEGUNDOS_PARA_A_RODA_REINICIAR` | 1.6 s | = | FIXO | [executor.py:378](blazesbot/bot/app/executor.py#L378) | `_garantir_alvo` | Quanto esperar depois de uma aquisição FRACASSADA, antes da volta seguinte. |
| `ESPERA_SEM_ALVO` | 0.4 s | = | FIXO | [executor.py:558](blazesbot/bot/app/executor.py#L558) | `uma_volta, _uma_volta_simples (+1)` | Quanto esperar antes de tentar de novo quando NÃO HÁ alvo vivo. |
| `ESPERA_ANTES_DO_TAB` | 0.4 s | = | FIXO | [executor.py:585](blazesbot/bot/app/executor.py#L585) | `_tab_simples, _garantir_alvo` | PAGO UMA VEZ POR AQUISIÇÃO, NÃO UMA VEZ POR TECLA |
| `ESPERA_DEPOIS_DO_TAB` | 0.01 s | = | FIXO | [executor.py:605](blazesbot/bot/app/executor.py#L605) | `_respiro_depois_do_tab` | Respiro entre o TAB e a PRIMEIRA linha da macro. |
| `MINIMO_DE_ESPERA_DO_APP_MS` | 100 s (2 min) | = | FIXO | [executor.py:616](blazesbot/bot/app/executor.py#L616) | `_respiro_depois_do_tab` | Piso de qualquer tempo do APP, em milissegundos. O MESMO número vive em |
| `SEGUNDOS_OBSERVANDO_DEPOIS_DA_MORTE` | 2.5 s | = | FIXO | [executor.py:673](blazesbot/bot/app/executor.py#L673) | `_observar_depois_da_morte` | DEPOIS DE MATAR, O BOT OBSERVA -- E O QUE ELE OBSERVA É A BATALHA |
| `INTERVALO_MINIMO_DA_TELA` | 0.5 s | = | FIXO | [executor.py:741](blazesbot/bot/app/executor.py#L741) | `_olhar_a_tela` | Intervalo minimo entre duas capturas. |
| `ESPERA_ENTRE_TABS` | 0.6 s | = | FIXO | [executor.py:780](blazesbot/bot/app/executor.py#L780) | `_garantir_alvo` | Espaçamento entre um salto da roda do TAB e o seguinte. |
| `PASSO_DA_ESPERA_DA_BASE` | 0.1 s | = | PASSO | [executor.py:795](blazesbot/bot/app/executor.py#L795) | `_esperar_chegar_na_base` | Cadência da pergunta "já cheguei?". Leitura de posição é de microssegundos; o |
| `SEGUNDOS_DO_PASSO_DO_SHUFFLE` | 1.4 s | **3 s** ⚠ | PASSO | [executor.py:831](blazesbot/bot/app/executor.py#L831) | `_fazer_shuffle_anti_afk` | Cada perna do shuffle anti-AFK (ida e volta). Era `time.sleep(1.0)` cego duas |
| *literal em* `rodar` | 0.25 s | = | FIXO | [executor.py:3586](blazesbot/bot/app/executor.py#L3586) | `rodar` | Laço contínuo: volta após volta, até `continuar()` devolver False. |
| `ESPERA_ENTRE_TABS_DO_ALINHAMENTO` | 0.5 s | = | FIXO | [sincronia.py:97](blazesbot/bot/app/sincronia.py#L97) |  | Cadência do TAB durante o alinhamento. |
| `PASSO_DA_ESPERA_DA_LARGADA` | 0.04 s | = | PASSO | [sincronia.py:100](blazesbot/bot/app/sincronia.py#L100) | `_esperar_os_seguidores, _entrar_na_largada` | De quanto em quanto tempo o seguidor confere se a largada saiu. |
| `SEGUNDOS_SEM_MUDANCA_PARA_TAB` | 3 s | = | FIXO | [sincronia.py:108](blazesbot/bot/app/sincronia.py#L108) | `conferir_a_parada` | Sem trocar de estado de batalha por este tempo, dá TAB. |
| `TETO_DA_LINHA_SEGUNDOS` | 2 s | = | TETO | [sincronia.py:116](blazesbot/bot/app/sincronia.py#L116) | `linha_a_enviar` | Quanto o seguidor espera a marca de UMA linha antes de mandar assim mesmo. |
| `PASSO_DA_ESPERA_DA_LINHA` | 0.05 s | = | PASSO | [sincronia.py:121](blazesbot/bot/app/sincronia.py#L121) | `linha_a_enviar` | De quanto em quanto tempo a espera da linha acorda para conferir o botão |
| `PASSO_DA_ESPERA_QUIETA` | 0.5 s | *novo* | PASSO | [sincronia.py:126](blazesbot/bot/app/sincronia.py#L126) | `_esperar_quieto` | De quanto em quanto tempo a conta PARADA (`so_revidar`) olha de novo se foi |


## LOGIN E RELOGIN

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| *literal em* `_abort_if_stopped` | 0.075 s | = | FIXO | [login.py:225](blazesbot/bot/login.py#L225) | `_abort_if_stopped` | Verifica parada E pausa. |
| *literal em* `_do_credentials` | 0.3 s | = | FIXO | [login.py:413](blazesbot/bot/login.py#L413) | `_do_credentials` |  |
| *literal em* `_try_enter_world` | 0.6 s | = | FIXO | [login.py:692](blazesbot/bot/login.py#L692) | `_try_enter_world` | Seleciona o personagem e entra. Chamado a cada `ENTER_RETRY_SECONDS`. |
| *literal em* `_try_enter_world` | 1.5 s | = | FIXO | [login.py:697](blazesbot/bot/login.py#L697) | `_try_enter_world` | Seleciona o personagem e entra. Chamado a cada `ENTER_RETRY_SECONDS`. |
| *literal em* `_finish` | 0.25 s | = | FIXO | [login.py:815](blazesbot/bot/login.py#L815) | `_finish` | Confirma a entrada no mundo e batiza a janela. |
| *literal em* `_advance_phase` | 2.5 s | = | FIXO | [login.py:924](blazesbot/bot/login.py#L924) | `_advance_phase` | Executa a fase atual quando nada excepcional foi detectado. |
| *literal em* `_advance_phase` | 1 s | = | FIXO | [login.py:935](blazesbot/bot/login.py#L935) | `_advance_phase` | Executa a fase atual quando nada excepcional foi detectado. |


## O SISTEMA — supervisor e watchdog

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `CADENCIA_DO_DESBLOQUEIO` | 10 s | *novo* | PASSO | [aceitador_de_convite.py:54](blazesbot/bot/aceitador_de_convite.py#L54) | `check_and_accept` | Convite anunciado que não chega: confere a Block list nesta cadência, não a cada |
| *literal em* `_clicar_no_ok` | 0.5 s | *novo* | FIXO | [aceitador_de_convite.py:582](blazesbot/bot/aceitador_de_convite.py#L582) | `_clicar_no_ok` |  |
| *literal em* `_recusar` | 0.5 s | *novo* | FIXO | [aceitador_de_convite.py:596](blazesbot/bot/aceitador_de_convite.py#L596) | `_recusar` |  |
| `PASSO_DO_ACEITE_CONTINUO` | 0.5 s | *novo* | PASSO | [aceite_continuo.py:28](blazesbot/bot/aceite_continuo.py#L28) | `ligar, gancho` | Ler o time pela memória a cada fatia de espera seria desperdício; meio segundo |
| `LIMITE_SEM_PERDER_VIDA` | 5 s | *novo* | TETO | [alvo_parado.py:63](blazesbot/bot/alvo_parado.py#L63) | `__init__` | O número do USUÁRIO (30/09/2026): *"se em 5 segundos não perdeu vida"*. |
| `LIMITE_DO_MOB_NA_HH` | 5 s | *novo* | TETO | [alvo_parado.py:73](blazesbot/bot/alvo_parado.py#L73) |  | A HH usa 3 s para o MOB sem perder vida (usuário, 07/11/2026): acima do p99 |
| `ESPERA_DO_DESCANSO_DO_CURSOR` | 0.05 s | = | FIXO | [andador_de_cave.py:48](blazesbot/bot/andador_de_cave.py#L48) | `resetar_o_cursor` |  |
| `ESPERA_DO_MAPA_GRANDE` | 0.5 s | = | FIXO | [andador_de_cave.py:51](blazesbot/bot/andador_de_cave.py#L51) | `_clicar_no_mapa_aberto` | `UiTiming.Delay` do FaustoBot: do cursor no ponto até o clique no mapa grande. |
| `TETO_PARA_COMECAR_A_ANDAR` | 2.5 s | = | TETO | [andador_de_cave.py:52](blazesbot/bot/andador_de_cave.py#L52) | `_comecou_a_andar` |  |
| `PASSO_PARA_COMECAR_A_ANDAR` | 0.15 s | = | PASSO | [andador_de_cave.py:53](blazesbot/bot/andador_de_cave.py#L53) | `_comecou_a_andar` |  |
| `TETO_PARADO_NO_MAPA_GRANDE` | 2.5 s | = | TETO | [andador_de_cave.py:55](blazesbot/bot/andador_de_cave.py#L55) | `_acompanhar` | Parado por mais que isto, longe do destino: a caminhada acabou. |
| `PASSO_DE_ACOMPANHAR` | 0.02 s | = | PASSO | [andador_de_cave.py:56](blazesbot/bot/andador_de_cave.py#L56) | `_acompanhar` |  |
| `ESPERA_DEPOIS_DO_CLIQUE_NO_MINIMAPA` | 0.5 s | = | FIXO | [andador_de_cave.py:60](blazesbot/bot/andador_de_cave.py#L60) | `clique_no_minimapa` |  |
| `PASSO_DE_ESPERAR_O_NO` | 0.001 s | **0.1 s** ⚠ | PASSO | [andador_de_cave.py:61](blazesbot/bot/andador_de_cave.py#L61) | `clique_no_minimapa` |  |
| `TETO_BASE_DO_CLIQUE` | 8 s | = | TETO | [andador_de_cave.py:63](blazesbot/bot/andador_de_cave.py#L63) | `_teto_do_clique, _esperar_parar` | Teto de cada clique: 8 s mais o tempo de andar a distância (2 m/s). |
| `TETO_PELO_CAMINHO_DO_JOGO` | 45 s | = | TETO | [andador_de_cave.py:70](blazesbot/bot/andador_de_cave.py#L70) | `ir_direto_ao_fim` | O caminho do jogo (`bot/caminho_do_jogo`): o mesmo teto medido da ida ao |
| `ESPERA_DA_SKILL_DE_VELOCIDADE` | 0.15 s | = | FIXO | [andador_de_cave.py:72](blazesbot/bot/andador_de_cave.py#L72) |  | Depois de apertar a skill de velocidade, antes de sair correndo. |
| `PASSO_ANDANDO_NO_AJUSTE` | 0.2 s | = | PASSO | [andador_de_cave.py:75](blazesbot/bot/andador_de_cave.py#L75) | `ajustar_ate` |  |
| `TETO_PARA_CHEGAR_NO_NO` | 40 s | = | TETO | [andador_de_cave.py:79](blazesbot/bot/andador_de_cave.py#L79) | `_no_do_mapa_grande` |  |
| `PASSO_DE_ESPERAR_PARAR` | 0.02 s | = | PASSO | [andador_de_cave.py:80](blazesbot/bot/andador_de_cave.py#L80) | `_esperar_parar` |  |
| `TETO_PARA_SAIR_DO_LUGAR` | 1.5 s | = | TETO | [andador_de_cave.py:81](blazesbot/bot/andador_de_cave.py#L81) | `_esperar_parar` |  |
| `ESPERA_ENTRE_OS_NOS` | 0.05 s | = | FIXO | [andador_de_cave.py:85](blazesbot/bot/andador_de_cave.py#L85) | `_andar_a_rota` |  |
| `ESPERA_NO_FIM_DA_ROTA` | 0.15 s | = | FIXO | [andador_de_cave.py:86](blazesbot/bot/andador_de_cave.py#L86) | `_andar_a_rota` |  |
| `ESPERA_ENTRE_RECUPERACOES` | 0.3 s | = | FIXO | [andador_de_cave.py:87](blazesbot/bot/andador_de_cave.py#L87) | `_recuperar` |  |
| `ESPERA_ENTRE_PRIMEIROS_CLIQUES` | 0.3 s | = | FIXO | [andador_de_cave.py:88](blazesbot/bot/andador_de_cave.py#L88) | `_no_do_minimapa` |  |
| `ESPERA_ENTRE_CLIQUES_DE_ZOOM_OUT` | 0.15 s | = | FIXO | [andador_de_cave.py:101](blazesbot/bot/andador_de_cave.py#L101) | `preparar_o_minimapa` |  |
| `ESPERA_DA_JANELA_RESTAURADA` | 1 s | = | FIXO | [andador_de_cave.py:102](blazesbot/bot/andador_de_cave.py#L102) | `preparar_o_minimapa` |  |
| `PASSO_DO_DESCONTO` | 10 s | *novo* | PASSO | [barras_do_time.py:36](blazesbot/bot/barras_do_time.py#L36) | `_desconto` |  |
| `PASSO_DO_ACOMPANHAMENTO` | 0.15 s | *novo* | PASSO | [caminho_do_jogo.py:115](blazesbot/bot/caminho_do_jogo.py#L115) | `_acompanhar` |  |
| `TETO_DO_CONTINENTE` | 3 s | *novo* | TETO | [caminho_do_jogo.py:160](blazesbot/bot/caminho_do_jogo.py#L160) | `andar, _continente` | LOGO DEPOIS DE UM POUSO o jogo ainda não diz o continente (30/11/2026, conta01, |
| `PASSO_DO_CONTINENTE` | 0.25 s | *novo* | PASSO | [caminho_do_jogo.py:161](blazesbot/bot/caminho_do_jogo.py#L161) | `_continente` |  |
| `CIRCULO_TETO_SEGUNDOS` | 6.5 s | *novo* | TETO | [circulo_de_offsets.py:51](blazesbot/bot/circulo_de_offsets.py#L51) | `tentar` | Teto de tempo TOTAL do círculo antes de desistir e devolver o controle. É a |
| `ESPERA_DA_AUTO_SELECAO` | 0.125 s | = | FIXO | [combate.py:79](blazesbot/bot/combate.py#L79) | `auto_selecionar, reancorar_o_alvo` | Espera depois da auto-seleção, para a seleção chegar da rede. Era literal |
| `SEGUNDOS_SENTADO_APOS_GUARDAS` | 4 s | = | FIXO | [combate.py:101](blazesbot/bot/combate.py#L101) | `sentar_para_recuperar` | Quatro segundos sentado recuperam vida e mana de graça, e é o único momento da |
| `SEGUNDOS_DA_POCAO_DE_VIDA` | 15 s | = | FIXO | [combate.py:117](blazesbot/bot/combate.py#L117) | `curar_ao_entrar, _beber_ate_encher (+1)` | A POÇÃO DE VIDA LEVA 15 SEGUNDOS, E ANDAR CANCELA |
| `SEGUNDOS_DEPOIS_DA_SUPER_SKILL` | 12 s | = | FIXO | [combate.py:121](blazesbot/bot/combate.py#L121) | `curar_ao_entrar, curar_antes_do_boss` | Respiro depois da Super Skill de cura. Ela é instantânea; isto é só o tempo de |
| `ESPERA_DEPOIS_DO_TAB` | 0.6 s | = | FIXO | [combate.py:141](blazesbot/bot/combate.py#L141) | `lutar_contra_um_boss` | Espera depois de UM TAB, para a seleção chegar da rede antes de conferir. |
| `FATIA_DA_ESPERA_DA_POCAO` | 0.5 s | = | PASSO | [combate.py:173](blazesbot/bot/combate.py#L173) | `_esperar_o_efeito_da_pocao` | Fatia da espera da poção. O TOTAL é medido por relógio (ver acima), então esta |
| `SEGUNDOS_DE_CONJURACAO_DA_CURA` | 1.6 s | = | FIXO | [combate.py:263](blazesbot/bot/combate.py#L263) | `_a_cura_subiu` | Conjuração da skill de cura. Informado pelo usuário em 19/08/2026. |
| `INTERVALO_DE_CONFERENCIA` | 0.1 s | = | FIXO | [combate.py:269](blazesbot/bot/combate.py#L269) | `_a_cura_subiu` | De quanto em quanto tempo perguntar se a vida subiu. É leitura de memória -- |
| `SEGUNDOS_SEM_ALVO_PARA_MORTE` | 3 s | = | FIXO | [combate.py:321](blazesbot/bot/combate.py#L321) |  | 2. TEMPO -- segundos contínuos sem nada vivo selecionado. Dá lastro à contagem: |
| `PASSO_DA_VIGIA_DE_COMBATE` | 0.05 s | = | PASSO | [combate.py:401](blazesbot/bot/combate.py#L401) | `esperar_entrar_em_combate, _esperar_a_mira_cair (+3)` | Passo da vigia da flag. É o que "não bloqueante" significa na prática: o laço |
| `TETO_PARA_A_MIRA_CAIR` | 0.6 s | = | TETO | [combate.py:430](blazesbot/bot/combate.py#L430) | `_esperar_a_mira_cair` | Quanto esperar o `target_id` zerar depois de cada ESC. |
| `ESPERA_PARA_ENTRAR_EM_COMBATE` | 5 s | = | FIXO | [combate.py:437](blazesbot/bot/combate.py#L437) | `esperar_entrar_em_combate` | Quanto esperar a flag LIGAR depois de chegar no waypoint. |
| `ESPERA_ENTRAR_EM_COMBATE_GUARDAS` | 5 s | = | FIXO | [combate.py:446](blazesbot/bot/combate.py#L446) |  | Prazo curto para os GUARDAS (os 4 mobs no waypoint antes do boss). |
| `AVISO_DA_ESPERA_SEM_PRAZO` | 10 s | = | TETO | [combate.py:463](blazesbot/bot/combate.py#L463) | `esperar_entrar_em_combate` | Cadência do aviso enquanto espera sem prazo. Uma espera sem limite PRECISA |
| `CONFIRMACAO_DE_SAIDA_DE_COMBATE` | 2.5 s | *novo* | FIXO | [combate.py:471](blazesbot/bot/combate.py#L471) | `atacar_ate_sair_de_combate, _esperar_a_flag_baixar` | Por quanto tempo CONTÍNUO a flag precisa ficar em falso para a saída valer. |
| `LIMITE_DA_FASE_DOS_GUARDAS` | 40 s | *novo* | TETO | [combate.py:661](blazesbot/bot/combate.py#L661) |  | Prazo total de cada fase. Contrapeso da ressalva (c): flag presa em ligado. |
| `LIMITE_SEM_LER_A_FLAG` | 5 s | *novo* | TETO | [combate.py:669](blazesbot/bot/combate.py#L669) | `atacar_ate_sair_de_combate` | A flag ILEGÍVEL (`None`) não conta como "fora de combate". |
| `CARENCIA_SEM_LER_O_NOME` | 3 s | = | FIXO | [combate.py:727](blazesbot/bot/combate.py#L727) | `atacar_ate_sair_de_combate` | Quantos TAB gastar tentando SAIR de um alvo errado, por luta. |
| `TETO_DO_DESTRAVAMENTO` | 60 s (1 min) | = | TETO | [combate.py:787](blazesbot/bot/combate.py#L787) | `limpar_o_combate` | Teto de UMA rodada de destravamento. Palavra do usuario: *"no maximo atrasar 1 |
| `ESPERA_APOS_A_MORTE_ANTES_DO_TAB` | 3 s | = | FIXO | [combate.py:801](blazesbot/bot/combate.py#L801) | `limpar_o_combate` | Quanto esperar PARADO, sem bater, depois de cada morte, antes de gastar o TAB |
| `LIMITE_POR_MOB_NO_DESTRAVAMENTO` | 20 s | *novo* | TETO | [combate.py:809](blazesbot/bot/combate.py#L809) | `limpar_o_combate` | Teto para UM mob dentro do destravamento. |
| `CADENCIA_DA_LEITURA_DO_ALVO` | 0.15 s | = | PASSO | [combate.py:931](blazesbot/bot/combate.py#L931) | `atacar_ate_sair_de_combate, _bater_ate_o_alvo_cair` | De quanto em quanto tempo olhar a barra do alvo durante a luta. |
| `CARENCIA_APOS_O_TAB` | 2.4 s | = | FIXO | [combate.py:940](blazesbot/bot/combate.py#L940) | `atacar_ate_sair_de_combate, _bater_ate_o_alvo_cair` | Depois de apertar TAB, quanto tempo ignorar a leitura. |
| `SEGUNDOS_ANTES_DO_TAB_NO_BOSS` | 4 s | = | FIXO | [combate.py:941](blazesbot/bot/combate.py#L941) | `lutar_contra_um_boss` |  |
| `LIMITE_PARA_A_LUTA_COMECAR` | 10 s | *novo* | TETO | [combate.py:950](blazesbot/bot/combate.py#L950) | `atacar_ate_sair_de_combate` | Depois de forçar o TAB no boss, quanto tempo a flag tem para subir. |
| *literal em* `maintain` | 0.15 s | = | FIXO | [combate.py:1328](blazesbot/bot/combate.py#L1328) | `maintain` | Poções e cura, escolhendo o item certo para a situação. |
| *literal em* `maintain` | 0.2 s | = | FIXO | [combate.py:1350](blazesbot/bot/combate.py#L1350) | `maintain` | Poções e cura, escolhendo o item certo para a situação. |
| *literal em* `maintain` | 0.15 s | = | FIXO | [combate.py:1355](blazesbot/bot/combate.py#L1355) | `maintain` | Poções e cura, escolhendo o item certo para a situação. |
| *literal em* `_manter_vida_caminho_antigo` | 0.2 s | = | FIXO | [combate.py:1385](blazesbot/bot/combate.py#L1385) | `_manter_vida_caminho_antigo` | O comportamento anterior a 19/08/2026, inteiro. |
| *literal em* `_manter_vida_caminho_antigo` | 0.15 s | = | FIXO | [combate.py:1392](blazesbot/bot/combate.py#L1392) | `_manter_vida_caminho_antigo` | O comportamento anterior a 19/08/2026, inteiro. |
| *literal em* `_manter_vida_caminho_antigo` | 0.15 s | = | FIXO | [combate.py:1397](blazesbot/bot/combate.py#L1397) | `_manter_vida_caminho_antigo` | O comportamento anterior a 19/08/2026, inteiro. |
| *literal em* `esperar_entrar_em_combate` | 0.2 s | = | FIXO | [combate.py:1780](blazesbot/bot/combate.py#L1780) | `esperar_entrar_em_combate` | Espera a flag de combate LIGAR. NÃO aperta TAB, não mira nada. |
| *literal em* `_travar_no_alvo_proibido` | 0.28 s | = | FIXO | [combate.py:1979](blazesbot/bot/combate.py#L1979) | `_travar_no_alvo_proibido` | A ÚNICA trava do waypoint dos guardas -- UMA porta, duas fontes. |
| *literal em* `sentar_para_recuperar` | 0.25 s | = | FIXO | [combate.py:3339](blazesbot/bot/combate.py#L3339) | `sentar_para_recuperar` | Senta alguns segundos para recuperar vida e mana, e levanta. |
| *literal em* `heal_to_full` | 0.125 s | = | FIXO | [combate.py:3691](blazesbot/bot/combate.py#L3691) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.125 s | = | FIXO | [combate.py:3694](blazesbot/bot/combate.py#L3694) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.125 s | = | FIXO | [combate.py:3697](blazesbot/bot/combate.py#L3697) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.3 s | = | FIXO | [combate.py:3700](blazesbot/bot/combate.py#L3700) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.25 s | = | FIXO | [combate.py:3729](blazesbot/bot/combate.py#L3729) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.6 s | = | FIXO | [combate.py:3742](blazesbot/bot/combate.py#L3742) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.15 s | = | FIXO | [combate.py:3751](blazesbot/bot/combate.py#L3751) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.15 s | = | FIXO | [combate.py:3755](blazesbot/bot/combate.py#L3755) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.4 s | = | FIXO | [combate.py:3759](blazesbot/bot/combate.py#L3759) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `heal_to_full` | 0.5 s | = | FIXO | [combate.py:3761](blazesbot/bot/combate.py#L3761) | `heal_to_full` | Recuperação longa, com poção, Super Skill e sentar. |
| *literal em* `ensure_pet` | 1.5 s | = | FIXO | [combate.py:3789](blazesbot/bot/combate.py#L3789) | `ensure_pet` | Garante que o pet está invocado. |
| *literal em* `ensure_pet` | 1.5 s | = | FIXO | [combate.py:3802](blazesbot/bot/combate.py#L3802) | `ensure_pet` | Garante que o pet está invocado. |
| *literal em* `apply_buffs` | 0.6 s | = | FIXO | [combate.py:3829](blazesbot/bot/combate.py#L3829) | `apply_buffs` | Aplica os buffs configurados, em si mesmo. |
| `TETO_DA_LOJA` | 2 s | *novo* | TETO | [compra_pela_memoria.py:35](blazesbot/bot/compra_pela_memoria.py#L35) | `comprar` |  |
| `TETO_DO_DINHEIRO` | 2 s | *novo* | TETO | [compra_pela_memoria.py:36](blazesbot/bot/compra_pela_memoria.py#L36) | `comprar` |  |
| `PASSO_DA_COMPRA` | 0.05 s | *novo* | PASSO | [compra_pela_memoria.py:37](blazesbot/bot/compra_pela_memoria.py#L37) | `comprar` |  |
| `TETO_DO_ITEM_NA_LOJA` | 1.5 s | *novo* | TETO | [compra_pela_memoria.py:40](blazesbot/bot/compra_pela_memoria.py#L40) | `comprar` | Teto e passo da procura do item na lista da loja (sem medição: a 1ª tentativa |
| `PASSO_DO_ITEM_NA_LOJA` | 0.25 s | *novo* | PASSO | [compra_pela_memoria.py:41](blazesbot/bot/compra_pela_memoria.py#L41) | `comprar` |  |
| `SEGUNDOS_PARA_CUTUCAR` | 15 s | = | FIXO | [congelamento.py:77](blazesbot/bot/congelamento.py#L77) | `olhar` | Quanto tempo na MESMA coordenada, tentando andar, antes de mexer na montaria. |
| `SEGUNDOS_PARA_A_SEGUNDA` | 22.5 s | = | TETO | [congelamento.py:83](blazesbot/bot/congelamento.py#L83) | `olhar` | A segunda cutucada, no MEIO do que resta até aquele teto. |
| `TETO_DO_CLIENTE_TRAVADO` | 70 s (1 min) | *novo* | TETO | [congelamento.py:88](blazesbot/bot/congelamento.py#L88) | `esperar_o_cliente` | O CLIENTE travado (janela sem responder) não é o PERSONAGEM travado. Medido em |
| `PASSO_DO_CLIENTE_TRAVADO` | 0.25 s | *novo* | PASSO | [congelamento.py:89](blazesbot/bot/congelamento.py#L89) | `esperar_o_cliente` |  |
| `FATIA_DA_ESPERA` | 0.25 s | = | PASSO | [context.py:256](blazesbot/bot/context.py#L256) | `tick` | Fatia máxima de sono dentro de um `tick`. |
| `TEMPO_SEGURANDO_A_TECLA` | 0.1 s | = | FIXO | [context.py:263](blazesbot/bot/context.py#L263) | `press` | Quanto o `press` segura a tecla por padrão. Era o default do parâmetro, |
| *literal em* `wait_if_paused` | 0.075 s | = | FIXO | [context.py:643](blazesbot/bot/context.py#L643) | `wait_if_paused` | Bloqueia enquanto a pausa estiver ativa. |
| `ESPERA_DA_CAMERA` | 0.4 s | = | FIXO | [conversa_com_npc.py:52](blazesbot/bot/conversa_com_npc.py#L52) | `_pose_da_camera` |  |
| `ESPERA_NA_RAJADA` | 0.02 s | = | FIXO | [conversa_com_npc.py:58](blazesbot/bot/conversa_com_npc.py#L58) | `_rajada` |  |
| `TETO_DO_DIALOGO` | 1 s | = | TETO | [conversa_com_npc.py:60](blazesbot/bot/conversa_com_npc.py#L60) | `abrir` |  |
| `PASSO_DO_DIALOGO` | 0.3 s | = | PASSO | [conversa_com_npc.py:61](blazesbot/bot/conversa_com_npc.py#L61) | `_esperar_o_dialogo` |  |
| `ESPERA_COM_DIALOGO_ABERTO` | 0.2 s | = | FIXO | [conversa_com_npc.py:62](blazesbot/bot/conversa_com_npc.py#L62) | `abrir, _opcao_pelo_acerto` |  |
| `ESPERA_DEPOIS_DE_NAO_ABRIR` | 0.8 s | = | FIXO | [conversa_com_npc.py:63](blazesbot/bot/conversa_com_npc.py#L63) | `abrir` |  |
| `ESPERA_DA_OPCAO` | 0.1 s | = | FIXO | [conversa_com_npc.py:64](blazesbot/bot/conversa_com_npc.py#L64) | `falar, _opcao_pelo_acerto` |  |
| `TETO_DO_TELEPORTE` | 60 s (1 min) | = | TETO | [conversa_com_npc.py:66](blazesbot/bot/conversa_com_npc.py#L66) |  | Um teleporte de viagem (Panda, Fay): quem chama repete se vencer. |
| `ESPERA_DEPOIS_DO_ESC` | 0.5 s | = | FIXO | [conversa_com_npc.py:78](blazesbot/bot/conversa_com_npc.py#L78) | `limpar_a_tela` |  |
| `ESPERA_DEPOIS_DE_CHEGAR` | 1 s | = | FIXO | [conversa_com_npc.py:85](blazesbot/bot/conversa_com_npc.py#L85) | `_assentar` |  |
| `ESPERA_COM_DIALOGO_ABERTO_RAPIDO` | 0.02 s | = | FIXO | [conversa_com_npc.py:89](blazesbot/bot/conversa_com_npc.py#L89) | `_opcao_pelo_acerto` | Entrada de cave que repete até liberar (`fast`): ~0,4 s por tentativa. |
| `ESPERA_DA_OPCAO_RAPIDO` | 0.05 s | = | FIXO | [conversa_com_npc.py:90](blazesbot/bot/conversa_com_npc.py#L90) | `_opcao_pelo_acerto` |  |
| `PASSO_DA_CHEGADA_RAPIDA` | 0.05 s | = | PASSO | [conversa_com_npc.py:91](blazesbot/bot/conversa_com_npc.py#L91) | `_esperar_depois_da_opcao` |  |
| `ESPERA_DA_CHEGADA` | 0.4 s | = | FIXO | [conversa_com_npc.py:94](blazesbot/bot/conversa_com_npc.py#L94) | `_esperar_depois_da_opcao` | Teleporte comum: 400 ms e depois espera a chegada até 3 s. |
| `PASSO_DA_CHEGADA` | 0.1 s | = | PASSO | [conversa_com_npc.py:95](blazesbot/bot/conversa_com_npc.py#L95) | `_esperar_depois_da_opcao` |  |
| `TETO_DA_CHEGADA` | 3 s | = | TETO | [conversa_com_npc.py:96](blazesbot/bot/conversa_com_npc.py#L96) | `_esperar_depois_da_opcao` |  |
| `TETO_FINAL_DA_CHEGADA` | 2 s | = | TETO | [conversa_com_npc.py:97](blazesbot/bot/conversa_com_npc.py#L97) | `teleportar` |  |
| `PASSO_FINAL_DA_CHEGADA` | 0.3 s | = | PASSO | [conversa_com_npc.py:98](blazesbot/bot/conversa_com_npc.py#L98) | `_esperar_a_chegada` |  |
| `ESPERA_DA_OPCAO_DE_COMPRA` | 1 s | = | FIXO | [conversa_com_npc.py:109](blazesbot/bot/conversa_com_npc.py#L109) | `_comprar` |  |
| `PASSO_DE_PROCURAR_A_JANELA` | 0.25 s | = | PASSO | [conversa_com_npc.py:111](blazesbot/bot/conversa_com_npc.py#L111) | `_esperar_o_botao_buy` |  |
| `ESPERA_DO_RETURN_CHARM` | 1 s | = | FIXO | [conversa_com_npc.py:113](blazesbot/bot/conversa_com_npc.py#L113) | `comprar_return_charm` |  |
| `ESPERA_DO_BUY_RETURN_CHARM` | 0.5 s | = | FIXO | [conversa_com_npc.py:114](blazesbot/bot/conversa_com_npc.py#L114) | `comprar_return_charm` |  |
| `ESPERA_DO_ENERGY_CHARM` | 0.5 s | = | FIXO | [conversa_com_npc.py:119](blazesbot/bot/conversa_com_npc.py#L119) | `comprar_energy_charm` |  |
| `ESPERA_DO_BUY_ENERGY_CHARM` | 1 s | = | FIXO | [conversa_com_npc.py:120](blazesbot/bot/conversa_com_npc.py#L120) | `comprar_energy_charm` |  |
| `ESPERA_DEPOIS_DO_OK` | 0.1 s | = | FIXO | [conversa_com_npc.py:121](blazesbot/bot/conversa_com_npc.py#L121) | `_confirmar_se_pedir` |  |
| `ESPERA_DE_FECHAR_A_LOJA` | 0.2 s | = | FIXO | [conversa_com_npc.py:123](blazesbot/bot/conversa_com_npc.py#L123) | `_fechar_as_janelas` |  |
| `PASSO_DA_LIDER` | 0.2 s | *novo* | PASSO | [coordenador_de_grupo.py:34](blazesbot/bot/coordenador_de_grupo.py#L34) | `wait_for_team_sync, get_ready_near (+2)` | Conferências da líder enquanto espera (a líder do RaaskiBot usa 200 ms). |
| `PASSO_DO_MEMBRO` | 1 s | *novo* | PASSO | [coordenador_de_grupo.py:37](blazesbot/bot/coordenador_de_grupo.py#L37) | `_wait_leader` | Membro esperando a líder liberar: 1 s por volta, e ele percebe o "Ok, go!" até |
| `ESPERA_DA_ETAPA` | 2 s | *novo* | FIXO | [coordenador_de_grupo.py:39](blazesbot/bot/coordenador_de_grupo.py#L39) | `wait_for_team_sync` | WaitForTeamSync marca a etapa e espera isto antes de conferir. |
| `PASSO_SEM_LIDER` | 5 s | *novo* | PASSO | [coordenador_de_grupo.py:41](blazesbot/bot/coordenador_de_grupo.py#L41) | `_ready_up, esperar_a_lider` | ReadyUp sem líder válida: aviso e nova tentativa (FUN_004a80ac). |
| `PASSO_DO_MEMBRO_OFFLINE` | 40 s | *novo* | PASSO | [coordenador_de_grupo.py:43](blazesbot/bot/coordenador_de_grupo.py#L43) | `_esperar_membro_perto` | Membro offline: "Waiting 40s to try again." |
| `CADENCIA_DO_AVISO_DE_ESPERA` | 5 s | *novo* | PASSO | [coordenador_de_grupo.py:45](blazesbot/bot/coordenador_de_grupo.py#L45) | `_wait_for_all_members_ready` | "Waiting for: [X]" sai de tanto em tanto. |
| `CADENCIA_DO_AVISO_SEM_POSICAO` | 10 s | *novo* | PASSO | [coordenador_de_grupo.py:47](blazesbot/bot/coordenador_de_grupo.py#L47) | `_esperar_membro_perto` | Sem a posição do membro por este tempo: "Couldn't find member." |
| `TETO_DA_MARCA` | 300 s (5 min) | *novo* | TETO | [coordenador_de_grupo.py:52](blazesbot/bot/coordenador_de_grupo.py#L52) | `esperar_a_marca` | `esperar_a_marca`: teto e passo. Decisão de projeto, não medida: a limpeza do |
| `PASSO_DA_MARCA` | 0.5 s | *novo* | PASSO | [coordenador_de_grupo.py:53](blazesbot/bot/coordenador_de_grupo.py#L53) | `esperar_a_marca` |  |
| `PASSO_DA_CORRIDA` | 0.02 s | = | PASSO | [corrida_na_rota.py:63](blazesbot/bot/corrida_na_rota.py#L63) | `_ate_o_no` |  |
| `TETO_SEM_ANDAR` | 0.6 s | = | TETO | [corrida_na_rota.py:65](blazesbot/bot/corrida_na_rota.py#L65) | `_ate_o_no` | Sem sair do lugar por isto depois do clique: clica de novo. NÃO medido. |
| `TETO_BASE_DO_NO` | 8 s | = | TETO | [corrida_na_rota.py:67](blazesbot/bot/corrida_na_rota.py#L67) | `correr, _ate_o_no (+1)` | Teto de cada nó: 8 s mais o tempo de andar a distância (2 m/s), como o andador. |
| `TETO_DE_PROCURAR_O_GUARDIAO` | 8 s | = | TETO | [guardioes.py:46](blazesbot/bot/cwc/guardioes.py#L46) | `_matar` | Quanto esperar o guardião aparecer na lista, já dentro da sala. NÃO medido. |
| `PASSO_DE_PROCURAR` | 0.3 s | = | PASSO | [guardioes.py:47](blazesbot/bot/cwc/guardioes.py#L47) | `_matar` |  |
| `TETO_SEM_VER_O_CHEFE` | 30 s | = | TETO | [luta.py:52](blazesbot/bot/cwc/luta.py#L52) | `teto_sem_ver` | Quanto sem ver o chefe (ou o guardião) antes de desistir de esperar. NÃO medido. |
| `TETO_DO_CHEFE_JA_MORTO` | 6 s | = | TETO | [luta.py:55](blazesbot/bot/cwc/luta.py#L55) | `teto_sem_ver` | Chegou ao lugar dele e ele NUNCA apareceu: o time já o matou (usuário, 19/12/2026: |
| `TETO_LONGE_DO_PONTO` | 90 s (2 min) | = | TETO | [luta.py:57](blazesbot/bot/cwc/luta.py#L57) | `lutar` | Sem conseguir voltar ao ponto de luta: desiste mesmo de longe. NÃO medido. |
| `TETO_SEM_DANO_NO_CHEFE` | 60 s (1 min) | = | TETO | [luta.py:59](blazesbot/bot/cwc/luta.py#L59) | `lutar` | Atacando o último chefe e a vida dele não sai de 100%: sobrou guardião vivo. NÃO medido. |
| `TETO_SEM_DANO_DE_LONGE` | 8 s | *novo* | TETO | [luta.py:62](blazesbot/bot/cwc/luta.py#L62) | `lutar` | Guardião atacado de longe sem perder vida por isto: chega perto, como nos chefes. Entre |
| `TETO_SEM_PROGRESSO` | 90 s (2 min) | = | TETO | [luta.py:65](blazesbot/bot/cwc/luta.py#L65) | `lutar` | Chefe ou guardião à vista sem perder vida (TAB que não pega, golpe que não |
| `TETO_PARADO_DE_QUEM_ESPERA` | 600 s (10 min) | = | TETO | [luta.py:66](blazesbot/bot/cwc/luta.py#L66) | `no_chefe, acabou` |  |
| `CADENCIA_DO_VIGIA` | 0.3 s | = | PASSO | [luta.py:68](blazesbot/bot/cwc/luta.py#L68) | `conferir` | De quanto em quanto a morte do chefe é relida dentro dos laços. NÃO medido. |
| `CADENCIA_DO_DADO` | 2 s | = | PASSO | [luta.py:70](blazesbot/bot/cwc/luta.py#L70) | `rolar_os_dados` | De quanto em quanto olhar se há janela de dado aberta. NÃO medido. |
| `TETO_DO_CHEFE_SUMIDO` | 3 s | *novo* | TETO | [luta.py:80](blazesbot/bot/cwc/luta.py#L80) | `_sumiu_apanhando` |  |
| `CADENCIA_DE_ENCOSTAR` | 2 s | = | PASSO | [luta.py:82](blazesbot/bot/cwc/luta.py#L82) | `_encostar` | Entre uma aproximação e outra, para dar tempo de bater. NÃO medidos. |
| `ESPERA_DO_PASSO_AO_CHEFE` | 0.6 s | = | PASSO | [luta.py:83](blazesbot/bot/cwc/luta.py#L83) | `_encostar` |  |
| `TETO_PELO_CAMINHO_ATE_O_PONTO` | 12 s | = | TETO | [luta.py:84](blazesbot/bot/cwc/luta.py#L84) | `ir_ao_ponto` |  |
| `PASSO_DE_ESPERAR` | 0.5 s | = | PASSO | [luta.py:85](blazesbot/bot/cwc/luta.py#L85) | `esperar, bater_ate_sair_de_combate` |  |
| `PASSO_DE_QUEM_NAO_ATACA` | 1 s | = | PASSO | [luta.py:86](blazesbot/bot/cwc/luta.py#L86) | `_sentado_ate` |  |
| `PASSO_DA_LUTA` | 0.05 s | = | PASSO | [luta.py:87](blazesbot/bot/cwc/luta.py#L87) | `bater_ate_sair_de_combate, chamar (+1)` |  |
| `PASSO_AO_VOLTAR_PARA_AS_FADAS` | 0.2 s | = | PASSO | [luta.py:88](blazesbot/bot/cwc/luta.py#L88) | `_kite` |  |
| `TETO_EM_COMBATE` | 60 s (1 min) | = | TETO | [luta.py:91](blazesbot/bot/cwc/luta.py#L91) | `bater_ate_sair_de_combate` | Sobrou mob em cima depois do chefe: bate até sair de combate, com teto. NÃO medido. |
| `TETO_DO_DESCANSO` | 90 s (2 min) | = | TETO | [luta.py:97](blazesbot/bot/cwc/luta.py#L97) | `descansar_com_teto` | Descanso dentro da cave (o limite do `RestFull` do C#), de quanto em quanto |
| `TETO_DA_MANA_CHEIA` | 50 s | *novo* | TETO | [luta.py:99](blazesbot/bot/cwc/luta.py#L99) | `descansar_com_teto` | Antes de cada chefe a mana enche sentado, no máximo isto (usuário, 22/12/2026). |
| `TETO_DE_CHAMAR` | 10 s | *novo* | TETO | [luta.py:104](blazesbot/bot/cwc/luta.py#L104) | `chamar` | Chamando o chefe: quanto insistir no TAB e no golpe até ele revidar. NÃO medido. |
| `TETO_DOS_PUXADOS_CHEGAREM` | 8 s | *novo* | TETO | [luta.py:108](blazesbot/bot/cwc/luta.py#L108) | `puxar_para_a_limpeza` |  |
| `CADENCIA_DA_POCAO` | 10 s | = | PASSO | [luta.py:109](blazesbot/bot/cwc/luta.py#L109) | `descansar_com_teto` |  |
| `PASSO_DO_DESCANSO_NA_CWC` | 1 s | = | PASSO | [luta.py:112](blazesbot/bot/cwc/luta.py#L112) | `descansar_com_teto` |  |
| `TETO_DA_SALA` | 240 s (4 min) | = | TETO | [routine.py:61](blazesbot/bot/cwc/routine.py#L61) | `_do_guardioes, _do_chefe` | Espera das outras contas do bot em cada sala. NÃO medido. |
| `TETO_DO_TIME_PERTO` | 60 s (1 min) | = | TETO | [routine.py:63](blazesbot/bot/cwc/routine.py#L63) | `_esperar_o_time_perto` | Espera de quem é de fora chegar perto antes do chefe: passado o teto, segue. NÃO medido. |
| `TETO_DO_TIME_ENTRAR` | 900 s (15 min) | = | TETO | [routine.py:65](blazesbot/bot/cwc/routine.py#L65) | `_alcancar_o_time` | Líder de fora, 1º chefe vivo e ninguém do time à vista: espera o time entrar. NÃO medido. |
| `TETO_PARA_VER_O_CHEFE` | 4 s | = | TETO | [routine.py:67](blazesbot/bot/cwc/routine.py#L67) | `_o_time_ja_matou` | Líder de fora: quanto procurar o chefe na lista ao chegar à sala. NÃO medido. |
| `TETO_DA_RONDA_DO_XINDZI` | 32 s | *novo* | TETO | [routine.py:71](blazesbot/bot/cwc/routine.py#L71) | `_o_time_ja_matou, _trazer_o_primeiro` | O Xindzi faz ronda de (79,80) a (86,127), fora de vista na ponta de lá, e volta a cada |
| `TETO_DO_DADO_NO_FIM` | 20 s | = | TETO | [routine.py:76](blazesbot/bot/cwc/routine.py#L76) | `_do_fim` | Depois do último chefe: quanto esperar as janelas de dado antes de parar. NÃO medido. |
| `PASSO_DO_DADO_NO_FIM` | 0.5 s | = | PASSO | [routine.py:77](blazesbot/bot/cwc/routine.py#L77) | `_do_fim` |  |
| `TETO_DO_HP_DO_TIME` | 90 s (2 min) | = | TETO | [routine.py:79](blazesbot/bot/cwc/routine.py#L79) | `_esperar_o_hp_do_time` | Antes do último chefe, as contas do bot no HP seguro. NÃO medido. |
| `TETO_DA_PUXADA` | 120 s (2 min) | = | TETO | [routine.py:81](blazesbot/bot/cwc/routine.py#L81) | `_trazer_o_primeiro` | Sala 1: quanto esperar quem puxa trazer o chefe até o tank. NÃO medido. |
| `TETO_DO_CHEFE_CHEGAR` | 20 s | = | TETO | [routine.py:84](blazesbot/bot/cwc/routine.py#L84) | `_trazer_o_primeiro` | De volta ao tank, quanto quem puxou espera o chefe chegar. NÃO medido. |
| `TETO_DOS_GUARDIOES` | 600 s (10 min) | = | TETO | [routine.py:85](blazesbot/bot/cwc/routine.py#L85) | `_do_guardioes` |  |
| `PRAZO_DA_FADA_PARA_REVIVER` | 60 s (1 min) | = | TETO | [routine.py:88](blazesbot/bot/cwc/routine.py#L88) | `_do_reviver` | Morte: a Fada tem até 1 min (usuário, `docs/REGRAS-DO-JOGO.md`); o jogo revive |
| `TETO_PARA_REVIVER` | 330 s (6 min) | = | TETO | [routine.py:89](blazesbot/bot/cwc/routine.py#L89) | `_do_reviver` |  |
| `PASSO_DO_REVIVER` | 0.5 s | = | PASSO | [routine.py:90](blazesbot/bot/cwc/routine.py#L90) | `_do_reviver` |  |
| `TETO_DA_FADA_POR_ULTIMO` | 20 s | **120 s (2 min)** ⚠ | TETO | [routine.py:97](blazesbot/bot/cwc/routine.py#L97) | `_ir_por_ultimo, partiu_ou_venceu` | A Fada anda por último (usuário, 20/12/2026: na frente, ela morre): sai |
| `ESPERA_DA_FADA_ATRAS` | 5 s | = | FIXO | [routine.py:98](blazesbot/bot/cwc/routine.py#L98) | `_ir_por_ultimo` |  |
| `TETO_NA_PORTA` | 600 s (10 min) | = | TETO | [viagem.py:63](blazesbot/bot/cwc/viagem.py#L63) | `juntar_o_time` | Cada espera das contas do bot na porta. NÃO medido. |
| `TETO_ATE_A_FAY` | 120 s (2 min) | = | TETO | [viagem.py:67](blazesbot/bot/cwc/viagem.py#L67) | `_fay_para_black_iron` |  |
| `PASSO_SEM_ALVO` | 0.25 s | *novo* | PASSO | [laco.py:41](blazesbot/bot/damage/laco.py#L41) | `rodar, _volta_de_ataque` | Sem alvo na mira: quanto dorme antes de olhar de novo. |
| `TETO_DA_FUGA` | 5 s | *novo* | TETO | [laco.py:45](blazesbot/bot/damage/laco.py#L45) | `_fugindo` |  |
| `PASSO_DO_LURE` | 0.15 s | *novo* | PASSO | [lure.py:51](blazesbot/bot/damage/lure.py#L51) | `rodar` | De quanto em quanto tempo o clique no minimapa é renovado rumo ao ponto. |
| `PASSO_SEM_CHEFE` | 0.5 s | *novo* | PASSO | [lure.py:53](blazesbot/bot/damage/lure.py#L53) | `rodar` | Sem chefe à vista (ou sem a minha posição): quanto dorme antes de olhar de novo. |
| `CADENCIA_DE_MONTAR` | 5 s | *novo* | PASSO | [lure.py:57](blazesbot/bot/damage/lure.py#L57) | `rodar` | Desmontado: entre duas tentativas de montar, anda a pé. O jogo não deixa montar |
| `PASSO_ENTRE_TENTATIVAS` | 2.5 s | *novo* | PASSO | [montagem.py:37](blazesbot/bot/damage/montagem.py#L37) | `operar` | Respiro quando a conta não consegue nem começar (sem memória legível). |
| `CADENCIA_DO_REVIVER` | 0.5 s | *novo* | PASSO | [montagem.py:40](blazesbot/bot/damage/montagem.py#L40) | `_reviver` | Morto: de quanto em quanto tempo procura a caixa (Jackstraw/Ok, ou Fada/Saddle). |
| `TETO_DO_ATRASO_DO_REVIVER` | 30 s | *novo* | TETO | [montagem.py:45](blazesbot/bot/damage/montagem.py#L45) | `_reviver` | Morto com o chefe parado (soltando o AoE) na arena: quanto, no máximo, segura |
| `TETO_DE_MONTAR` | 3 s | *novo* | TETO | [montagem.py:47](blazesbot/bot/damage/montagem.py#L47) | `_montar` | DR Lure: quanto a tentativa de montar segura a conta (o padrão do Navigator é 12 s). |
| `TETO_DE_SEGUNDOS` | 10 s | = | TETO | [deletador.py:166](blazesbot/bot/deletador.py#L166) | `deletar_lixo, limpar_a_bolsa` | Teto do passo inteiro (verificar + apagar), pedido do usuário. |
| `TETO_DA_CAIXA` | 1.2 s | = | TETO | [deletador.py:169](blazesbot/bot/deletador.py#L169) | `_esperar_a_caixa` | Espera pela caixa de confirmação aparecer, depois do clique no ícone. |
| `PASSO_DA_ESPERA` | 0.08 s | = | PASSO | [deletador.py:170](blazesbot/bot/deletador.py#L170) | `_esperar_a_caixa` |  |
| `ESPERA_DA_BOLSA_ABRIR` | 0.58 s | = | FIXO | [deletador.py:180](blazesbot/bot/deletador.py#L180) | `_fechar_a_bolsa` | A janela do inventário terminar de pintar depois da tecla. |
| `TETO_DA_BOLSA_ABRIR` | 2 s | = | TETO | [deletador.py:192](blazesbot/bot/deletador.py#L192) | `_esperar_a_bolsa_abrir, limpar_a_bolsa` | Teto da espera pela bolsa APARECER depois da tecla -- 07/09/2026. |
| `PASSO_DA_BOLSA_ABRIR` | 0.15 s | = | PASSO | [deletador.py:196](blazesbot/bot/deletador.py#L196) | `_esperar_a_bolsa_abrir` | Passo entre duas perguntas pelo ícone. Cada uma custa uma captura de janela, |
| *literal em* `_apagar_um` | 0.05 s | = | FIXO | [deletador.py:486](blazesbot/bot/deletador.py#L486) | `_apagar_um` | Uma exclusão completa: item -> ícone -> Ok. |
| `TETO_DA_VIAGEM_POR_COMANDO` | 2 s | *novo* | TETO | [dialogo_pela_memoria.py:127](blazesbot/bot/dialogo_pela_memoria.py#L127) | `viajar_direto` | Prazo para a POSIÇÃO confirmar uma viagem pedida por comando. O teleporte do |
| `PASSO_DA_VIAGEM_POR_COMANDO` | 0.05 s | *novo* | PASSO | [dialogo_pela_memoria.py:128](blazesbot/bot/dialogo_pela_memoria.py#L128) | `viajar_direto` |  |
| `TETO_ENTRE_INTERACT_E_COMANDO` | 0.3 s | *novo* | TETO | [dialogo_pela_memoria.py:134](blazesbot/bot/dialogo_pela_memoria.py#L134) | `viajar, quest` | Quanto esperar o diálogo abrir entre o interact e o comando. Não é condição |
| `PASSO_ENTRE_INTERACT_E_COMANDO` | 0.03 s | *novo* | PASSO | [dialogo_pela_memoria.py:135](blazesbot/bot/dialogo_pela_memoria.py#L135) | `viajar, quest` |  |
| `TETO_DA_JANELA_DE_QUEST` | 2 s | = | TETO | [dialogo_pela_memoria.py:226](blazesbot/bot/dialogo_pela_memoria.py#L226) | `quest` | A janela da quest abriu 0,8 s depois do TryAccept, e a lista mudou antes de 1 s |
| `TETO_DA_LISTA_DE_QUESTS` | 2 s | = | TETO | [dialogo_pela_memoria.py:227](blazesbot/bot/dialogo_pela_memoria.py#L227) | `quest` |  |
| `PASSO_DA_QUEST` | 0.1 s | = | PASSO | [dialogo_pela_memoria.py:228](blazesbot/bot/dialogo_pela_memoria.py#L228) | `quest` |  |
| `PASSO_DO_RECONVITE` | 3 s | *novo* | PASSO | [emprestimo.py:53](blazesbot/bot/emprestimo.py#L53) | `hora_de_reconvidar` | Cadência do reconvite enquanto alguém volta de empréstimo. Decisão de |
| `PASSO_DA_ESPERA_PELO_DEVOLVER` | 1 s | *novo* | PASSO | [emprestimo.py:55](blazesbot/bot/emprestimo.py#L55) | `esperar_o_devolver` | Passo da espera pelo botão Devolver: só lê uma flag e aceita convite. |
| `TETO_DA_VOLTA` | 300 s (5 min) | *novo* | TETO | [emprestimo.py:60](blazesbot/bot/emprestimo.py#L60) | `voltando` | Teto da volta: entrou no APP e, passado isto, não chegou nem espera o |
| `PASSO_DA_ESPERA_DO_RESETER` | 1 s | = | PASSO | [espera_do_reseter.py:81](blazesbot/bot/espera_do_reseter.py#L81) | `esperar_o_reseter` | Cadência da espera pela conta de reset. |
| `INTERVALO_DO_AVISO_DO_RESETER` | 300 s (5 min) | = | FIXO | [espera_do_reseter.py:88](blazesbot/bot/espera_do_reseter.py#L88) | `esperar_o_reseter` | De quanto em quanto tempo repetir o aviso enquanto a trava dura. |
| `PASSO_DA_FADA` | 0.1 s | = | PASSO | [fada.py:80](blazesbot/bot/fada.py#L80) | `rodar` | Cadência do laço da Fada quando não há nada a fazer. |
| `TETO_PARA_O_ALVO_VIRAR` | 0.4 s | = | TETO | [fada.py:87](blazesbot/bot/fada.py#L87) | `_clique_saiu_errado` | Depois do clique no retrato, quanto esperar a memória mostrar o alvo novo. |
| `PASSO_DA_CONFERENCIA_DO_ALVO` | 0.02 s | = | PASSO | [fada.py:88](blazesbot/bot/fada.py#L88) | `_clique_saiu_errado` |  |
| `TETO_DA_CURA_SEGUNDOS` | 20 s | = | TETO | [fada.py:95](blazesbot/bot/fada.py#L95) | `_me_defender, _curar (+1)` | Quanto tempo insistir numa cura antes de desistir daquela vítima. |
| `ESPERA_ENTRE_CURAS` | 0.34 s | = | FIXO | [fada.py:102](blazesbot/bot/fada.py#L102) | `_me_defender, _curar (+1)` | Entre uma tecla de cura e a seguinte. |
| `ESPERA_DEPOIS_DE_ERRAR` | 0.333 s | = | FIXO | [fada.py:120](blazesbot/bot/fada.py#L120) | `_uma_volta, _atender` | Depois de uma tentativa que não pegou, espera antes da seguinte. |
| `PRAZO_FINAL_SEM_LARGAR` | 2 s | *novo* | TETO | [ding_yin.py:38](blazesbot/bot/fada_livre/ding_yin.py#L38) | `deve_largar` |  |
| `TETO_DO_REVIVER_DR` | 20 s | *novo* | TETO | [ding_yin.py:45](blazesbot/bot/fada_livre/ding_yin.py#L45) | `_acompanhar_dr` | O teto de um reviver do Ding Yin: a ida pelo jogo mais o preparo de 5 s. |
| `PRAZO_ENTRE_LOGS_DR` | 3 s | *novo* | TETO | [ding_yin.py:47](blazesbot/bot/fada_livre/ding_yin.py#L47) | `_log_dr` | Esperando o chefe se afastar: o log da espera repete no máximo a cada isto. |
| `PASSO_DO_ACOMPANHAMENTO_DR` | 0.2 s | *novo* | PASSO | [ding_yin.py:50](blazesbot/bot/fada_livre/ding_yin.py#L50) | `_acompanhar_dr` | A releitura enquanto a ida e o preparo correm, e a próxima olhada num morto |
| `PASSO_DA_ESPERA_DR` | 0.15 s | *novo* | PASSO | [ding_yin.py:51](blazesbot/bot/fada_livre/ding_yin.py#L51) | `_esperar_dr` |  |
| `TETO_POR_PONTO_DA_VOLTA` | 5 s | *novo* | TETO | [ding_yin.py:56](blazesbot/bot/fada_livre/ding_yin.py#L56) | `_voltar_pelo_caminho` |  |
| `PASSO_DA_VOLTA_DR` | 0.5 s | *novo* | PASSO | [ding_yin.py:57](blazesbot/bot/fada_livre/ding_yin.py#L57) | `_voltar_pelo_caminho` |  |
| `PASSO_DO_RAIO` | 4 s | *novo* | PASSO | [fuga.py:100](blazesbot/bot/fada_livre/fuga.py#L100) | `_pontos_da_arena` |  |
| `PRAZO_PARA_CONFIRMAR_A_MORTE` | 2 s | *novo* | TETO | [laco.py:53](blazesbot/bot/fada_livre/laco.py#L53) | `_ler_alvos` | Medido no jogo (docs/REGRAS-DO-JOGO.md, "Morte e reviver"): HP 0 aparece de |
| `PRAZO_ENTRE_TENTATIVAS` | 20 s | *novo* | TETO | [laco.py:57](blazesbot/bot/fada_livre/laco.py#L57) | `_pode_reviver` |  |
| `PASSO_DO_LACO` | 0.1 s | *novo* | PASSO | [laco.py:111](blazesbot/bot/fada_livre/laco.py#L111) | `rodar` | A espera entre dois giros do laço (a mesma da Fada do APP: `PASSO_DA_FADA`). |
| `PASSO_ENTRE_CURAS` | 0.34 s | *novo* | PASSO | [laco.py:113](blazesbot/bot/fada_livre/laco.py#L113) | `_me_curar, _curar` | Entre dois apertos da cura (o da Fada do APP, medido em campo). |
| `TETO_DA_CURA_SEGUNDOS` | 20 s | *novo* | TETO | [laco.py:115](blazesbot/bot/fada_livre/laco.py#L115) | `_curar` | O teto de uma cura num alvo; estourou, ela desiste dele por um tempo. |
| `PRAZO_DA_DESISTENCIA` | 10 s | *novo* | TETO | [laco.py:116](blazesbot/bot/fada_livre/laco.py#L116) | `_desistir` |  |
| `PRAZO_PARA_RELANCAR_A_CURE_SPELL` | 7.8 s | *novo* | TETO | [laco.py:119](blazesbot/bot/fada_livre/laco.py#L119) | `_cure_spell_em_mim, _curar` | A Cure Spell dura 10 s; relançar aos ~8 s renova antes de acabar (usuário: |
| `TETO_DO_FEITICO` | 8 s | *novo* | TETO | [laco.py:121](blazesbot/bot/fada_livre/laco.py#L121) | `_reviver` | O feitiço de reviver prepara por 5 s (tooltip do jogo) mais folga. |
| `PASSO_DA_ESPERA` | 0.2 s | *novo* | PASSO | [laco.py:122](blazesbot/bot/fada_livre/laco.py#L122) | `_reviver` |  |
| `RECARGA_DO_PURPLE_CRYSTAL` | 300 s (5 min) | *novo* | FIXO | [laco.py:126](blazesbot/bot/fada_livre/laco.py#L126) | `_purple_crystal` |  |
| `PASSO_DA_LEITURA_DO_TIME` | 0.15 s | *novo* | PASSO | [laco.py:128](blazesbot/bot/fada_livre/laco.py#L128) | `_ociosa` | De quanto em quanto tempo se lê o painel do time (uma chamada do gate, ~11 ms). |
| `TETO_DA_CAMINHADA` | 25 s | *novo* | TETO | [laco.py:136](blazesbot/bot/fada_livre/laco.py#L136) |  |  |
| `PRAZO_SEM_TENTAR_QUEM_ESTA_LONGE` | 6 s | *novo* | TETO | [laco.py:139](blazesbot/bot/fada_livre/laco.py#L139) | `_chegar_perto` |  |
| `PASSO_DA_FUGA` | 0.15 s | *novo* | PASSO | [laco.py:141](blazesbot/bot/fada_livre/laco.py#L141) | `_uma_volta, _chegar_seguro` | FUGA DO CHEFE DE AOE (`fuga.py`). Um passo pelo minimapa a cada leitura. |
| `TETO_DA_CAMINHADA_NA_FUGA` | 6 s | *novo* | TETO | [laco.py:143](blazesbot/bot/fada_livre/laco.py#L143) | `_chegar_seguro` | A medir: até onde ela anda atrás do ponto seguro para reviver/curar alguém. |
| `PRAZO_SEM_PONTO_SEGURO` | 2 s | *novo* | TETO | [laco.py:145](blazesbot/bot/fada_livre/laco.py#L145) | `_chegar_seguro` | Sem ponto seguro ao alcance do aliado agora: tenta de novo depois disto. |
| `PASSO_ENTRE_TENTATIVAS` | 2.5 s | *novo* | PASSO | [montagem.py:31](blazesbot/bot/fada_livre/montagem.py#L31) | `operar, rodar` | Respiro quando ela não consegue nem começar: sem ele, uma falha de leitura vira |
| `SEGUNDOS_ENTRE_TENTATIVAS` | 1 s | = | FIXO | [fada_montagem.py:39](blazesbot/bot/fada_montagem.py#L39) | `rodar_a_fada` | Respiro quando a Fada não consegue nem começar (memória fechada, por exemplo). |
| `TETO_DA_CURA_NA_ROTA` | 45 s | = | TETO | [fada_na_cave.py:46](blazesbot/bot/fada_na_cave.py#L46) | `curar_quem_precisa, curar_no_seguro` | Teto da cura de uma parada: Fada sem mana ou aliado fora de alcance não prende a |
| `PASSO_DA_CURA_NA_ROTA` | 0.3 s | = | PASSO | [fada_na_cave.py:47](blazesbot/bot/fada_na_cave.py#L47) | `curar_quem_precisa` |  |
| `PASSO_DA_CURA_EM_MIM` | 0.1 s | = | PASSO | [fada_na_cave.py:49](blazesbot/bot/fada_na_cave.py#L49) | `curar_a_mim, curar_no_seguro (+1)` | Passo entre dois toques da cura em si mesma (a `ESPERA_DA_TECLA` do combate). |
| `TETO_DA_CURA_EM_MIM` | 15 s | = | TETO | [fada_na_cave.py:51](blazesbot/bot/fada_na_cave.py#L51) | `curar_a_mim` | Teto da cura em si mesma até a vida cheia. NÃO medido. |
| `TETO_DA_VEZ_DOS_ALIADOS` | 5 s | *novo* | TETO | [fada_na_cave.py:53](blazesbot/bot/fada_na_cave.py#L53) | `_dar_a_vez_aos_aliados` | Passado esse teto sem encher, por quanto tempo os aliados vêm antes dela. NÃO medido. |
| `TETO_DA_CURA_NO_CHEFE` | 15 s | **10 s** ⚠ | TETO | [fada_na_cave.py:59](blazesbot/bot/fada_na_cave.py#L59) | `_encher` | Fada híbrida no chefe: teto da cura de UM personagem até a vida cheia. Aliado que |
| `TETO_DA_MIRA_NO_RETRATO` | 0.5 s | = | TETO | [fada_na_cave.py:62](blazesbot/bot/fada_na_cave.py#L62) | `_mirar` | Do clique no retrato até a mira estar nele: pergunta a cada passo, até o teto (o |
| `PASSO_DA_MIRA_NO_RETRATO` | 0.05 s | = | PASSO | [fada_na_cave.py:63](blazesbot/bot/fada_na_cave.py#L63) | `_mirar` |  |
| `TETO_DO_ESQUECIMENTO_DO_ALIADO` | 5 s | = | TETO | [fada_na_cave.py:66](blazesbot/bot/fada_na_cave.py#L66) | `_encher` | Retrato que não pegou: a Fada esquece esse aliado por este tempo e segue atacando, |
| `SEGUNDOS_ENTRE_CUIDADOS` | 30 s | = | FIXO | [fada_ociosa.py:47](blazesbot/bot/fada_ociosa.py#L47) | `cuidados` | De quanto em quanto tempo a Fada cuida do pet e da bolsa, ESTANDO OCIOSA. |
| `SEGUNDOS_ENTRE_CONFERENCIAS_DO_PONTO` | 3 s | = | FIXO | [fada_ociosa.py:61](blazesbot/bot/fada_ociosa.py#L61) | `voltar_ao_ponto_se_preciso` | De quanto em quanto tempo a Fada confere se saiu do ponto inicial. |
| `SEGUNDOS_DE_CUIDADO_LONGO` | 12 s | = | FIXO | [fada_ociosa.py:68](blazesbot/bot/fada_ociosa.py#L68) | `cuidados` | Por quanto tempo vale a batida dada ANTES de uma tarefa longa da ociosa. |
| `PASSO_DA_LEITURA_DO_TIME` | 0.3 s | *novo* | PASSO | [fada_pelo_jogo.py:42](blazesbot/bot/fada_pelo_jogo.py#L42) | `atualizar` | Uma leitura custa uma chamada do gate (~11 ms medidos em 13/11/2026); a Fada |
| `TETO_DE_CHEGAR_PERTO` | 8 s | *novo* | TETO | [fada_perto_do_aliado.py:37](blazesbot/bot/fada_perto_do_aliado.py#L37) | `chegar_perto` | A medir na próxima run do Bob: quanto ela anda atrás de um companheiro sumido. |
| `PASSO_DE_CHEGAR_PERTO` | 0.2 s | *novo* | PASSO | [fada_perto_do_aliado.py:38](blazesbot/bot/fada_perto_do_aliado.py#L38) | `chegar_perto` |  |
| `TETO_DA_CURA_SEM_EFEITO` | 2 s | *novo* | TETO | [fada_perto_do_aliado.py:42](blazesbot/bot/fada_perto_do_aliado.py#L42) | `conferir` | A medir: cura sem a mana cair nem a vida subir por este tempo vira uma linha no log. |
| `PASSO_DO_ACOMPANHAMENTO` | 0.3 s | = | PASSO | [fada_que_segue.py:54](blazesbot/bot/fada_que_segue.py#L54) | `acompanhar_enquanto` | Quanto esperar entre duas leituras enquanto acompanha o líder. |
| `INTERVALO_DE_REAFIRMAR_O_FOLLOW` | 4 s | = | FIXO | [fada_que_segue.py:61](blazesbot/bot/fada_que_segue.py#L61) | `acompanhar_enquanto` | De quanto em quanto tempo reafirmar a tecla de seguir. |
| `TETO_DO_PET_NA_LARGADA` | 10 s | *novo* | TETO | [fada_que_segue.py:65](blazesbot/bot/fada_que_segue.py#L65) | `pet_na_largada` | Teto para o pet aparecer depois da tecla, na largada: o mesmo do `ensure_pet` |
| `PASSO_DO_PET_NA_LARGADA` | 0.5 s | *novo* | PASSO | [fada_que_segue.py:66](blazesbot/bot/fada_que_segue.py#L66) | `pet_na_largada` |  |
| *literal em* `seguir_o_lider` | 0.15 s | = | FIXO | [fada_que_segue.py:161](blazesbot/bot/fada_que_segue.py#L161) | `seguir_o_lider` | Clica no retrato do líder e aperta a tecla de seguir. |
| `TETO_DO_FEITICO` | 8 s | = | TETO | [fada_reviver.py:77](blazesbot/bot/fada_reviver.py#L77) | `_esperar_levantar` | Quanto se espera o feitiço pegar depois de apertar a tecla. |
| `PASSO_DA_ESPERA` | 0.2 s | = | PASSO | [fada_reviver.py:80](blazesbot/bot/fada_reviver.py#L80) | `reviver, _esperar_levantar` | Passo entre duas perguntas enquanto o feitiço prepara. |
| `RECARGA_DA_CURE_SPELL` | 1.5 s | *novo* | FIXO | [fada_sem_parar.py:24](blazesbot/bot/fada_sem_parar.py#L24) | `curar` | Fatos da skill no jogo (tooltip da Cure Spell, 25/11/2026), não medição do bot. |
| `SEGUNDOS_PARA_RELANCAR_A_CURE_SPELL` | 8 s | *novo* | FIXO | [fada_sem_parar.py:26](blazesbot/bot/fada_sem_parar.py#L26) | `_com_efeito` | O efeito dura 10 s; relançar aos 8 s renova antes de acabar (usuário). |
| `CADENCIA_DA_FAXINA` | 300 s (5 min) | *novo* | PASSO | [faxina_de_pets.py:34](blazesbot/bot/faxina_de_pets.py#L34) | `_rodar` | Uma volta a cada 5 min. O vazamento medido sem a coleta foi de ~50 |
| `TETO_DA_FILA` | 30 s | *novo* | TETO | [fila_da_rota.py:39](blazesbot/bot/fila_da_rota.py#L39) | `esperar_as_fracas` | Teto de cada espera, por nó: conta travada ou morta não prende a outra. NÃO medido. |
| `PASSO_DA_FILA` | 0.1 s | *novo* | PASSO | [fila_da_rota.py:40](blazesbot/bot/fila_da_rota.py#L40) | `deixar_as_fracas_passarem, esperar_as_fracas` |  |
| `TETO_DA_PASSAGEM_DA_FRACA` | 45 s | *novo* | TETO | [fila_da_rota.py:43](blazesbot/bot/fila_da_rota.py#L43) | `deixar_as_fracas_passarem` | A forte, no nó antes da limpeza, espera a fraca passar e chegar ao ponto seguro. |
| `TETO_DO_RESGATE` | 360 s (6 min) | *novo* | TETO | [fila_da_rota.py:150](blazesbot/bot/fila_da_rota.py#L150) | `_esperar_a_lider_chegar, buscar_a_fraca (+1)` | Teto da líder esperando a fraca reviver, e da fraca esperando a líder chamar. |
| `PASSO_DO_RESGATE` | 0.5 s | *novo* | PASSO | [fila_da_rota.py:151](blazesbot/bot/fila_da_rota.py#L151) | `_ir_ate, _esperar_a_lider_chegar (+2)` |  |
| `TETO_POR_NO_NA_VOLTA` | 20 s | *novo* | TETO | [fila_da_rota.py:157](blazesbot/bot/fila_da_rota.py#L157) | `_ir_ate, repuxar_a_limpeza (+1)` |  |
| `PASSO_ATE_O_PONTO` | 50 s | *novo* | PASSO | [fila_da_rota.py:160](blazesbot/bot/fila_da_rota.py#L160) | `_ir_ate` | Cada perna do resgate em trechos abaixo do alcance do clique de minimapa (61 u, |
| `TETO_ATE_O_PONTO` | 40 s | *novo* | TETO | [fila_da_rota.py:161](blazesbot/bot/fila_da_rota.py#L161) | `_ir_ate` |  |
| `ESPERA_DO_PASSO` | 0.2 s | = | PASSO | [formacao_no_chefe.py:58](blazesbot/bot/formacao_no_chefe.py#L58) | `_como_atacante, _como_fada (+1)` |  |
| `ESPERA_DO_PASSO_DE_KITE` | 0.2 s | = | PASSO | [formacao_no_chefe.py:60](blazesbot/bot/formacao_no_chefe.py#L60) | `kite` | `Kite` do FaustoBot. |
| `TETO_DA_BUSCA` | 15 s | *novo* | TETO | [bosses.py:29](blazesbot/bot/hh/bosses.py#L29) | `resolver_o_silencio` | Teto da ida até o boss que ficou no lugar dele (24 a 27 u, 22/12/2026). |
| `FATIA_DA_ESPERA` | 0.5 s | *novo* | PASSO | [cura_entre_bosses.py:52](blazesbot/bot/hh/cura_entre_bosses.py#L52) | `_esperar` | Fatia da espera da Super Skill e da poção: relê a vida (sai cedo no alvo) e a |
| `PASSO_DA_OLHADA` | 1 s | *novo* | PASSO | [dupla.py:79](blazesbot/bot/hh/dupla.py#L79) | `_catar_se_ninguem_colado` | A tabela inteira (512 slots) a cada leitura do laço (~6/s) pesaria a luta toda; |
| `SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR` | 1.8 s | = | FIXO | [entrada.py:108](blazesbot/bot/hh/entrada.py#L108) | `_ir_ao_ponto_de_abrir_os_arredores, garantir_coordenada_da_entrada (+1)` | Quanto tempo dar a cada tentativa de encostar no ponto exato. |
| `TETO_DA_ENTRADA` | 0.04 s | **0.12 s** ⚠ | TETO | [entrada.py:185](blazesbot/bot/hh/entrada.py#L185) | `esperar_entrar` | 0,25 -> 0,12 EM 11/09/2026, E O NÚMERO SAIU DO LOG |
| `PASSO_DA_ESPERA_DA_ENTRADA` | 0.02 s | **0.04 s** ⚠ | PASSO | [entrada.py:186](blazesbot/bot/hh/entrada.py#L186) | `_entrar_descobrindo, esperar_sair (+1)` |  |
| `TETO_DA_ENTRADA_NA_REDESCOBERTA` | 0.75 s | = | TETO | [entrada.py:193](blazesbot/bot/hh/entrada.py#L193) | `_entrar_descobrindo` | A REDESCOBERTA PERGUNTA EM VEZ DE DORMIR (30/09/2026, P1 da auditoria). O |
| `TETO_DA_SAIDA` | 3 s | = | TETO | [entrada.py:202](blazesbot/bot/hh/entrada.py#L202) | `esperar_sair` | A CONFIRMAÇÃO DA SAÍDA é mais generosa que a da entrada, e de propósito. |
| `TETO_DO_TELEPORTE` | 2 s | = | TETO | [entrada.py:205](blazesbot/bot/hh/entrada.py#L205) | `viajar_para_a_hh, _ir_ao_ponto_de_abrir_os_arredores` | Teto da espera pelo teleporte do Fay. |
| `PASSO_DA_ESPERA_DO_TELEPORTE` | 0.08 s | = | PASSO | [entrada.py:206](blazesbot/bot/hh/entrada.py#L206) | `viajar_para_a_hh, _ir_ao_ponto_de_abrir_os_arredores` |  |
| `PASSO_ESPERANDO_O_LIDER` | 0.5 s | = | PASSO | [fada.py:73](blazesbot/bot/hh/fada.py#L73) | `esperar_o_lider_entrar` |  |
| *literal em* `entrar` | 0.25 s | = | FIXO | [fada.py:158](blazesbot/bot/hh/fada.py#L158) | `entrar` | Entra na cave. Mesma porta, mesma máquina, mesmo NPC do líder. |
| `TETO_DE_ESC_ANTES_DA_BOLSA` | 3 s | *novo* | TETO | [manutencao.py:44](blazesbot/bot/hh/manutencao.py#L44) | `_fechar_janelas_da_frente` | Teto de ESC e espera entre eles: NÃO medidos (chute conservador); medir no jogo. |
| `PASSO_DO_ESC_ANTES_DA_BOLSA` | 0.25 s | *novo* | PASSO | [manutencao.py:45](blazesbot/bot/hh/manutencao.py#L45) | `_fechar_janelas_da_frente` |  |
| `PASSO_DENTRO_DA_CAVE` | 0.05 s | = | PASSO | [routine.py:118](blazesbot/bot/hh/routine.py#L118) |  | Quanto esperar entre estados DENTRO da cave. |
| `PASSO_FORA_DA_CAVE` | 0.15 s | **0.4 s** ⚠ | PASSO | [routine.py:119](blazesbot/bot/hh/routine.py#L119) |  |  |
| `SEGUNDOS_PARA_ENGAJAR` | 5 s | = | FIXO | [routine.py:135](blazesbot/bot/hh/routine.py#L135) | `_do_boss` | Quanto esperar, num ponto de batalha, para a flag de combate LIGAR. |
| *literal em* `_do_situar` | 1 s | = | FIXO | [routine.py:368](blazesbot/bot/hh/routine.py#L368) | `_do_situar` | Descobre em que ponto do ciclo a conta está, e entra por ali. |
| *literal em* `_do_recuperar` | 2 s | = | FIXO | [routine.py:1608](blazesbot/bot/hh/routine.py#L1608) | `_do_recuperar` | Algo saiu do roteiro. Volta a se situar, sem inventar. |
| `SEGUNDOS_POR_TENTATIVA` | 1.8 s | = | FIXO | [vendedor.py:105](blazesbot/bot/hh/vendedor.py#L105) | `encostar_no_ponto_da_venda` |  |
| `PASSO_DA_OLHADA_EM_STONE` | 2 s | *novo* | PASSO | [andador.py:52](blazesbot/bot/hollow/andador.py#L52) | `conferir_a_espera_em_stone` | Mais longe do fim que o 1º nó, o caminho do jogo vai só a ele e o ajuste fecha o |
| `PASSO_DA_LIMPEZA` | 0.2 s | *novo* | PASSO | [combate.py:17](blazesbot/bot/hollow/combate.py#L17) | `_esperar_a_limpeza` |  |
| `TETO_DA_ESPERA_DO_TIME_NO_SSC` | 360 s (6 min) | *novo* | TETO | [combate.py:103](blazesbot/bot/hollow/combate.py#L103) | `curar_e_esperar_o_time` | A CURA NA ENTRADA DO SSC (usuário, 29/11/2026): cada um até o HP seguro da aba |
| `ESPERA_DA_JANELA_DE_QUEST` | 0.5 s | = | FIXO | [conversa.py:59](blazesbot/bot/hollow/conversa.py#L59) | `quest` |  |
| `ESPERA_DEPOIS_DE_ACEITAR` | 0.5 s | = | FIXO | [conversa.py:60](blazesbot/bot/hollow/conversa.py#L60) | `quest` |  |
| `ESPERA_DEPOIS_DE_FECHAR_O_NPC_ERRADO` | 0.5 s | = | FIXO | [conversa.py:61](blazesbot/bot/hollow/conversa.py#L61) | `quest` |  |
| `ESPERA_DEPOIS_DA_QUEST_ERRADA` | 0.3 s | = | FIXO | [conversa.py:62](blazesbot/bot/hollow/conversa.py#L62) | `quest` |  |
| `PRAZO_DA_FADA_PARA_REVIVER` | 60 s (1 min) | = | TETO | [fluxo.py:544](blazesbot/bot/hollow/fluxo.py#L544) | `_reviver_na_cave` | Quanto o morto espera a Fada reviver antes de usar o Saddle/Jackstraw/Ok: "no |
| `PASSO_DO_MORTO` | 1 s | = | PASSO | [fluxo.py:546](blazesbot/bot/hollow/fluxo.py#L546) | `_morreu_no_ssc` | Cadência do morto que espera (leitura de memória e, no máximo, uma captura). |
| `PASSO_DO_REVIVER` | 0.5 s | = | PASSO | [fluxo.py:547](blazesbot/bot/hollow/fluxo.py#L547) | `_reviver_na_cave` |  |
| `TETO_DE_REVIVER_SOZINHO` | 330 s (6 min) | **120 s (2 min)** ⚠ | TETO | [fluxo.py:552](blazesbot/bot/hollow/fluxo.py#L552) | `_reviver_na_cave` | Teto para reviver, contado desde a MORTE. A caixa só aceita o "Ok" depois da |
| `PASSO_DENTRO_DA_CAVE` | 0.05 s | = | PASSO | [routine.py:102](blazesbot/bot/hollow/routine.py#L102) |  | A pausa entre estados, herdada do PCP. O `MainLoop` do HollowBot não tem pausa: |
| `PASSO_FORA_DA_CAVE` | 0.3 s | = | PASSO | [routine.py:103](blazesbot/bot/hollow/routine.py#L103) |  |  |
| `ESPERA_DA_PORTA_DO_SSC` | 1 s | = | FIXO | [routine.py:114](blazesbot/bot/hollow/routine.py#L114) | `_porta_do_ssc` |  |
| `ESPERA_DA_FADA_ANTES_DE_CURAR` | 5 s | = | FIXO | [routine.py:118](blazesbot/bot/hollow/routine.py#L118) | `_cave` | `Cave`. |
| `ESPERA_DOS_MOBS_RESETAREM` | 10 s | = | FIXO | [routine.py:119](blazesbot/bot/hollow/routine.py#L119) | `_cave` |  |
| `ESPERA_NO_PONTO_DE_LARGADA` | 7 s | = | FIXO | [routine.py:120](blazesbot/bot/hollow/routine.py#L120) | `_cave` |  |
| `PASSO_DE_QUEM_NAO_ATACA` | 1 s | = | PASSO | [routine.py:121](blazesbot/bot/hollow/routine.py#L121) | `_ficar_sem_atacar` |  |
| `DISTANCIA_DO_PASSO_DE_KITE` | 2 s | = | PASSO | [routine.py:122](blazesbot/bot/hollow/routine.py#L122) | `_cave` |  |
| `ESPERA_DO_PASSO_DE_KITE` | 1 s | = | PASSO | [routine.py:123](blazesbot/bot/hollow/routine.py#L123) | `_cave` |  |
| `PASSO_DO_HP_DO_TIME` | 0.1 s | = | PASSO | [routine.py:124](blazesbot/bot/hollow/routine.py#L124) | `_conferir_o_hp_do_time, _esperar_o_hp_do_membro` |  |
| `TETO_DAS_PROPRIEDADES` | 10 s | = | TETO | [time_hollow.py:49](blazesbot/bot/hollow/time_hollow.py#L49) | `_esperar_props` | As contas iniciam juntas: até isto esperando as outras publicarem. |
| `PASSO_DAS_PROPRIEDADES` | 0.2 s | = | PASSO | [time_hollow.py:50](blazesbot/bot/hollow/time_hollow.py#L50) | `_esperar_props, _passa_por_stone` |  |
| `TETO_DO_DESTINO` | 60 s (1 min) | = | TETO | [time_hollow.py:66](blazesbot/bot/hollow/time_hollow.py#L66) | `_passa_por_stone` | Quanto a líder espera uma conta decidir o destino; depois trata como "passa por |
| `TETO_DO_TIME_DENTRO` | 1500 s (25 min) | = | TETO | [time_hollow.py:200](blazesbot/bot/hollow/time_hollow.py#L200) | `_reunir_o_time` | A fila do SSC chega a 12 min por conta (medido pelo usuário); com o time inteiro |
| `PASSO_DA_BARREIRA_DO_SSC` | 1 s | = | PASSO | [time_hollow.py:201](blazesbot/bot/hollow/time_hollow.py#L201) | `_reunir_o_time` |  |
| `CADENCIA_DO_AVISO_DA_BARREIRA` | 30 s | = | PASSO | [time_hollow.py:204](blazesbot/bot/hollow/time_hollow.py#L204) | `_reunir_o_time` | O aviso de quem falta, a cada 30 s (o `Waiting for` da sincronia é de 5 s e |
| `CADENCIA_DO_RECONVITE` | 60 s (1 min) | = | PASSO | [time_hollow.py:208](blazesbot/bot/hollow/time_hollow.py#L208) | `_reunir_o_time` | A líder reconvida quem ainda não está no time (o convite vale em qualquer mapa). |
| `RECARGA` | 5 s | = | FIXO | [hotbar.py:63](blazesbot/bot/hotbar.py#L63) | `garantir_pagina_1` | Recarga do caminho com `ctx`. Os momentos-chave acontecem em rajada -- o portão |
| `PASSO_DA_SONDA` | 0.012 s | = | PASSO | [instrumentar_clique.py:110](blazesbot/bot/instrumentar_clique.py#L110) | `_sondar_ate_mudar` | De quanto em quanto tempo a sonda fotografa o minimapa esperando o efeito. |
| `TETO_DA_SONDA` | 1.2 s | = | TETO | [instrumentar_clique.py:113](blazesbot/bot/instrumentar_clique.py#L113) | `_sondar_ate_mudar, _um_modo` | Teto da espera pelo efeito. Passou disso, o clique é dado como PERDIDO. |
| *literal em* `rodar` | 0.05 s | = | FIXO | [instrumentar_clique.py:390](blazesbot/bot/instrumentar_clique.py#L390) | `rodar` |  |
| *literal em* `main` | 8 s | = | FIXO | [instrumentar_clique.py:488](blazesbot/bot/instrumentar_clique.py#L488) | `main` |  |
| `ESPERA_PARA_CONFIRMAR_VAZIO` | 0.5 s | = | FIXO | [leitura_do_slot.py:91](blazesbot/bot/leitura_do_slot.py#L91) | `_slot_inicial_vazio, _confirmar_slot_vazio` | As leituras de confirmação são ESPAÇADAS, não coladas: veja |
| *literal em* `_handle_connecting` | 0.5 s | *novo* | FIXO | [login_avisos.py:294](blazesbot/bot/login_avisos.py#L294) | `_handle_connecting` | "Connecting to the server, please wait a moment." — espera COM PRAZO. |
| *literal em* `_handle_connecting` | 0.5 s | *novo* | FIXO | [login_avisos.py:297](blazesbot/bot/login_avisos.py#L297) | `_handle_connecting` | "Connecting to the server, please wait a moment." — espera COM PRAZO. |
| *literal em* `_handle_acquiring_ip` | 0.6 s | *novo* | FIXO | [login_avisos.py:389](blazesbot/bot/login_avisos.py#L389) | `_handle_acquiring_ip` | Fecha o aviso "Acquiring server IP address." e volta a tentar. |
| *literal em* `_modal_travando_antes_do_servidor` | 0.3 s | *novo* | FIXO | [login_avisos.py:446](blazesbot/bot/login_avisos.py#L446) | `_modal_travando_antes_do_servidor` | Aviso na tela ANTES de conectar, reconhecido só pela memória. |
| *literal em* `_modal_travando_antes_do_servidor` | 0.5 s | *novo* | FIXO | [login_avisos.py:448](blazesbot/bot/login_avisos.py#L448) | `_modal_travando_antes_do_servidor` | Aviso na tela ANTES de conectar, reconhecido só pela memória. |
| `LIMITE_DA_ESCOLHA_DO_SERVIDOR` | 3 s | *novo* | TETO | [login_lista.py:51](blazesbot/bot/login_lista.py#L51) |  | ESCOLHA DO SERVIDOR: limite do usuário (13/10/2026) da lista na tela até o |
| `TETO_DO_REALCE_DO_SERVIDOR` | 0.8 s | *novo* | TETO | [login_lista.py:56](blazesbot/bot/login_lista.py#L56) |  | Depois do clique na linha, a tela é PERGUNTADA (captura nova a cada passo) |
| `PASSO_DO_REALCE_DO_SERVIDOR` | 0.05 s | *novo* | PASSO | [login_lista.py:57](blazesbot/bot/login_lista.py#L57) |  |  |
| `TETO_DO_NOME_NA_LISTA` | 0.6 s | *novo* | TETO | [login_lista.py:61](blazesbot/bot/login_lista.py#L61) |  | Antes de concluir "o servidor NÃO está na lista", quadros novos por até este |
| `ESPERA_PELO_SERVIDOR_FORA_DO_AR` | 1 s | **30 s** ⚠ | FIXO | [login_lista.py:67](blazesbot/bot/login_lista.py#L67) |  | Entre uma ida à lista e a seguinte com o servidor fora do ar. Era 30 s (854 |
| `PRE_SERVER_TIMEOUT` | 600 s (10 min) | = | TETO | [login_states.py:635](blazesbot/bot/login_states.py#L635) |  | NÃO EXISTE LIMITE DE TEMPO NA FILA. |
| `ESPERA_CEGA_SEGUNDOS` | 90 s (2 min) | = | FIXO | [login_states.py:651](blazesbot/bot/login_states.py#L651) |  | Depois de esgotar as tentativas às cegas, o bot NÃO desiste -- ele espaça. |
| `ESPERA_SERVIDOR_FORA` | 1 s | **10 s** ⚠ | FIXO | [login_states.py:667](blazesbot/bot/login_states.py#L667) |  | Espera depois de fechar "Acquiring server IP address." (servidores fora do ar). |
| `ESPERA_SERVIDOR_FORA_MAX` | 2 s | **60 s (1 min)** ⚠ | TETO | [login_states.py:668](blazesbot/bot/login_states.py#L668) |  |  |
| `SEGUNDOS_CONECTANDO` | 10 s | **6 s** ⚠ | FIXO | [login_states.py:694](blazesbot/bot/login_states.py#L694) |  | "Connecting to the server, please wait a moment." -- espera LEGÍTIMA, com |
| `FATIA_DA_ESPERA_DO_LOGIN` | 0.05 s | = | PASSO | [login_states.py:699](blazesbot/bot/login_states.py#L699) |  | Fatia da espera do login. A espera é cumprida em pedaços para que Parar e |
| `SEGUNDOS_DO_AVISO_NA_TELA` | 1 s | *novo* | FIXO | [login_states.py:718](blazesbot/bot/login_states.py#L718) |  | O aviso não reconhecido precisa PERSISTIR antes do clique: caixa de passagem |
| `TETO_DA_PRIMEIRA_TELA` | 10 s | *novo* | TETO | [login_states.py:737](blazesbot/bot/login_states.py#L737) |  | PRIMEIRA TELA DO LOGIN: antes de digitar, captura nova até a imagem dizer |
| `PASSO_DA_PRIMEIRA_TELA` | 0.25 s | *novo* | PASSO | [login_states.py:738](blazesbot/bot/login_states.py#L738) |  |  |
| `TETO_DA_SAIDA_DO_FORMULARIO` | 3 s | *novo* | TETO | [login_states.py:746](blazesbot/bot/login_states.py#L746) |  | Depois do OK das credenciais, até o formulário sumir. A lista de servidores |
| `ESPERA_CEGA_DEPOIS_DO_OK` | 1.25 s | *novo* | FIXO | [login_states.py:747](blazesbot/bot/login_states.py#L747) |  |  |
| `CADENCIA_DO_ENTER_GAME_ESPREMIDO` | 20 s | *novo* | PASSO | [login_targeting.py:45](blazesbot/bot/login_targeting.py#L45) | `espera_do_enter_game, fixar_modo_que_entrou` | A espera entre degraus e o teto das mensagens do arrasto moram em |
| `TETO_DA_LISTA_DO_APP` | 0.7 s | *novo* | TETO | [loot_do_chao.py:30](blazesbot/bot/loot_do_chao.py#L30) | `cuidar` | Espera da lista de itens do corpo. Corpo vazio (o pet já catou) gasta o teto |
| `ESPERA_DO_ESC` | 0.1 s | = | FIXO | [luta_de_cave.py:67](blazesbot/bot/luta_de_cave.py#L67) | `esc` |  |
| `ESPERA_DO_RETRATO` | 0.1 s | = | FIXO | [luta_de_cave.py:68](blazesbot/bot/luta_de_cave.py#L68) | `clicar_em_mim` |  |
| `ESPERA_DO_TAB_NA_BUSCA` | 0.25 s | = | FIXO | [luta_de_cave.py:71](blazesbot/bot/luta_de_cave.py#L71) | `procurar_alvo, limpar_raio` |  |
| `PASSO_DE_SAIR_DE_COMBATE` | 0.1 s | = | PASSO | [luta_de_cave.py:72](blazesbot/bot/luta_de_cave.py#L72) | `limpar, esperar_sair_de_combate` |  |
| `ESPERA_DO_PRIMEIRO_TAB` | 0.1 s | = | FIXO | [luta_de_cave.py:76](blazesbot/bot/luta_de_cave.py#L76) | `limpar_mobs` | `ClearMobs`: 9 voltas no primeiro alvo, depois uma volta por segundo, soltando o |
| `ESPERA_DA_VOLTA_DE_ABERTURA` | 0.5 s | = | FIXO | [luta_de_cave.py:78](blazesbot/bot/luta_de_cave.py#L78) | `limpar_mobs` |  |
| `ESPERA_DA_VOLTA_DE_LIMPEZA` | 1 s | = | FIXO | [luta_de_cave.py:79](blazesbot/bot/luta_de_cave.py#L79) | `_limpar_ate_o_time_sair, limpar_raio` |  |
| `ESPERA_DO_TAB_NA_LIMPEZA` | 0.25 s | = | FIXO | [luta_de_cave.py:80](blazesbot/bot/luta_de_cave.py#L80) | `_limpar_ate_o_time_sair` |  |
| `ESPERA_DE_PARAR_NO_FIM_DA_LIMPEZA` | 0.5 s | = | FIXO | [luta_de_cave.py:83](blazesbot/bot/luta_de_cave.py#L83) | `limpar_mobs, limpar_raio` |  |
| `SEGUNDOS_DE_MOB_PRESO` | 10 s | = | FIXO | [luta_de_cave.py:86](blazesbot/bot/luta_de_cave.py#L86) | `preso, _deixar_de_lado` | Mob que não perde vida: 10 s de ataque e ainda com 80% ou mais. |
| `TETO_DA_LIMPEZA_COM_RAIO` | 90 s (2 min) | = | TETO | [luta_de_cave.py:90](blazesbot/bot/luta_de_cave.py#L90) | `limpar_raio` | `ClearRadius`. |
| `SEGUNDOS_DE_RAIO_VAZIO` | 3 s | = | FIXO | [luta_de_cave.py:91](blazesbot/bot/luta_de_cave.py#L91) | `limpar_raio` |  |
| `PASSO_COM_O_RAIO_VAZIO` | 0.2 s | = | PASSO | [luta_de_cave.py:92](blazesbot/bot/luta_de_cave.py#L92) | `limpar_raio` |  |
| `SEGUNDOS_ENTRE_SENTAR` | 2 s | = | FIXO | [luta_de_cave.py:97](blazesbot/bot/luta_de_cave.py#L97) | `__init__, sentar` | O sentar é interruptor, e a poção senta sozinha 0,4 a 0,8 s depois de usada: um X |
| `ESPERA_DE_SENTAR` | 0.1 s | = | FIXO | [luta_de_cave.py:98](blazesbot/bot/luta_de_cave.py#L98) | `sentar` |  |
| `ESPERA_DE_PARAR_PARA_DESCANSAR` | 0.1 s | = | FIXO | [luta_de_cave.py:101](blazesbot/bot/luta_de_cave.py#L101) | `descansar` | `Rest`. |
| `ESPERA_ANTES_DE_DESCANSAR` | 0.5 s | = | FIXO | [luta_de_cave.py:102](blazesbot/bot/luta_de_cave.py#L102) | `descansar` |  |
| `ESPERA_DA_POCAO` | 0.5 s | = | FIXO | [luta_de_cave.py:103](blazesbot/bot/luta_de_cave.py#L103) | `_beber` |  |
| `ESPERA_ANTES_DA_SUPER_SKILL` | 1 s | = | FIXO | [luta_de_cave.py:104](blazesbot/bot/luta_de_cave.py#L104) | `descansar` |  |
| `ESPERA_DA_SUPER_SKILL` | 1 s | = | FIXO | [luta_de_cave.py:105](blazesbot/bot/luta_de_cave.py#L105) | `descansar, curar_como_fada` |  |
| `PASSO_DO_DESCANSO` | 0.1 s | = | PASSO | [luta_de_cave.py:106](blazesbot/bot/luta_de_cave.py#L106) | `_esperar_encher` |  |
| `ESPERA_DE_PARAR_DEPOIS_DE_DESCANSAR` | 0.5 s | = | FIXO | [luta_de_cave.py:111](blazesbot/bot/luta_de_cave.py#L111) | `descansar` |  |
| `PASSO_DE_ESPERAR_O_COMBATE` | 0.1 s | = | PASSO | [luta_de_cave.py:114](blazesbot/bot/luta_de_cave.py#L114) | `montar` | `Mount` e `Dismount`. |
| `ESPERA_DA_TECLA_DE_MONTAR` | 0.5 s | = | FIXO | [luta_de_cave.py:116](blazesbot/bot/luta_de_cave.py#L116) | `montar` |  |
| `VEZES_DE_ESPERAR_MONTAR` | 60 s (1 min) | = | FIXO | [luta_de_cave.py:117](blazesbot/bot/luta_de_cave.py#L117) | `montar` |  |
| `PASSO_DE_ESPERAR_MONTAR` | 0.1 s | = | PASSO | [luta_de_cave.py:118](blazesbot/bot/luta_de_cave.py#L118) | `montar` |  |
| `ESPERA_DE_PARAR_AO_MONTAR` | 0.1 s | = | FIXO | [luta_de_cave.py:119](blazesbot/bot/luta_de_cave.py#L119) | `montar` |  |
| `ESPERA_DEPOIS_DE_PARAR_AO_MONTAR` | 0.5 s | = | FIXO | [luta_de_cave.py:120](blazesbot/bot/luta_de_cave.py#L120) | `montar` |  |
| `ESPERA_DEPOIS_DE_MONTAR` | 0.5 s | = | FIXO | [luta_de_cave.py:121](blazesbot/bot/luta_de_cave.py#L121) | `montar` |  |
| `VEZES_DE_ESPERAR_DESMONTAR` | 20 s | = | FIXO | [luta_de_cave.py:122](blazesbot/bot/luta_de_cave.py#L122) | `desmontar` |  |
| `PASSO_DE_ESPERAR_DESMONTAR` | 0.1 s | = | PASSO | [luta_de_cave.py:123](blazesbot/bot/luta_de_cave.py#L123) | `desmontar` |  |
| `TETO_DE_ACHAR_O_CHEFE` | 10 s | *novo* | TETO | [luta_de_cave.py:128](blazesbot/bot/luta_de_cave.py#L128) | `matar_chefe` | Chegou e o chefe não aparece no TAB: desiste e segue (usuário, 10/12/2026: "se |
| `ESPERA_DO_RETRATO_DO_MEMBRO` | 0.3 s | = | FIXO | [luta_de_cave.py:131](blazesbot/bot/luta_de_cave.py#L131) | `_curar_os_membros, reviver_aliado` | `FairyHeal`. |
| `ESPERA_DE_PARAR_DEPOIS_DE_CURAR` | 0.1 s | = | FIXO | [luta_de_cave.py:132](blazesbot/bot/luta_de_cave.py#L132) | `_curar_os_membros` |  |
| `ESPERA_DA_FADA_SEM_CURA` | 0.5 s | = | FIXO | [luta_de_cave.py:133](blazesbot/bot/luta_de_cave.py#L133) | `curar_como_fada` |  |
| `ESPERA_DE_INVOCAR` | 0.25 s | = | FIXO | [luta_de_cave.py:139](blazesbot/bot/luta_de_cave.py#L139) | `invocar_e_alimentar` | `SummonAndFeed`. |
| `VEZES_DE_ESPERAR_O_PET` | 60 s (1 min) | = | FIXO | [luta_de_cave.py:140](blazesbot/bot/luta_de_cave.py#L140) | `invocar_e_alimentar` |  |
| `PASSO_DE_ESPERAR_O_PET` | 0.1 s | = | PASSO | [luta_de_cave.py:141](blazesbot/bot/luta_de_cave.py#L141) | `invocar_e_alimentar` |  |
| `ESPERA_ANTES_DA_COMIDA` | 0.2 s | = | FIXO | [luta_de_cave.py:142](blazesbot/bot/luta_de_cave.py#L142) | `invocar_e_alimentar` |  |
| `ESPERA_DA_PRIMEIRA_COMIDA` | 0.1 s | = | FIXO | [luta_de_cave.py:143](blazesbot/bot/luta_de_cave.py#L143) | `invocar_e_alimentar` |  |
| `ESPERA_DA_SEGUNDA_COMIDA` | 1.5 s | = | FIXO | [luta_de_cave.py:144](blazesbot/bot/luta_de_cave.py#L144) | `invocar_e_alimentar` |  |
| `TETO_SENTADO` | 75 s (1 min) | = | TETO | [mana_da_cave.py:57](blazesbot/bot/mana_da_cave.py#L57) | `sentar_ate` | Teto da espera sentado: 0 -> 100% a ~1,9%/s medido leva ~52 s. |
| `PASSO_SENTADO` | 0.5 s | = | PASSO | [mana_da_cave.py:58](blazesbot/bot/mana_da_cave.py#L58) | `sentar_ate` |  |
| `PRAZO_PARA_A_FADA` | 60 s (1 min) | = | TETO | [morte.py:59](blazesbot/bot/morte.py#L59) | `__init__` | Quanto o morto espera pela Fada antes de se reviver sozinho (o PCP). |
| `PRAZO_PARA_A_FADA_NO_APP` | 150 s (2 min) | *novo* | TETO | [morte.py:65](blazesbot/bot/morte.py#L65) | `montar_para_o_app` | O MESMO PRAZO NO APP: 150 s (usuário, 25/11/2026: *"é bem mais que hoje, mas |
| `PASSO_DA_ESPERA` | 0.3 s | = | PASSO | [morte.py:75](blazesbot/bot/morte.py#L75) | `_esperar_a_fada, _esperar_ficar_de_pe (+1)` | Passo entre duas perguntas durante a espera. Tudo o que ele pergunta é |
| `CADENCIA_DO_CONVITE` | 0.5 s | = | PASSO | [morte.py:83](blazesbot/bot/morte.py#L83) | `_esperar_a_fada, _esperar_ficar_de_pe` | Cadência da conferência do convite da Fada na TELA. |
| `TETO_PARA_O_REVIVE_PEGAR` | 10 s | = | TETO | [morte.py:86](blazesbot/bot/morte.py#L86) | `montar_para_o_app, _esperar_ficar_de_pe (+1)` | Quanto se espera o `hp` subir depois de um clique que deveria reviver. |
| `TETO_DA_REGENERACAO` | 60 s (1 min) | = | TETO | [morte.py:93](blazesbot/bot/morte.py#L93) | `__init__` | Teto da regeneração sentada antes de andar de volta. |
| `TETO_DO_RETORNO` | 180 s (3 min) | = | TETO | [morte.py:101](blazesbot/bot/morte.py#L101) | `montar_para_o_app, voltar_ao_ponto` | Teto da caminhada de volta ao ponto inicial. |
| `CONVITE_VALIDO_SEGUNDOS` | 60 s (1 min) | = | FIXO | [mural.py:90](blazesbot/bot/mural.py#L90) | `convite_pendente` | Validade do anúncio. Cobre a fila de resposta do outro cliente com folga; mais |
| `ACEITE_VALIDO_SEGUNDOS` | 15 s | = | FIXO | [mural.py:212](blazesbot/bot/mural.py#L212) | `aceite_pendente` | Validade do aceite. Curta de propósito: ele confirma UM convite recém-enviado, |
| `LARGADA_VALIDA_SEGUNDOS` | 5 s | = | FIXO | [mural.py:296](blazesbot/bot/mural.py#L296) | `largada_pendente` | Quanto tempo uma largada anunciada continua valendo. |
| `ESTADO_VALIDO_SEGUNDOS` | 30 s | = | FIXO | [mural.py:304](blazesbot/bot/mural.py#L304) | `estado_da_conta` | Quanto tempo o estado publicado por uma conta continua valendo. |
| `TETO_DA_BATIDA_LONGA` | 15 s | = | TETO | [mural.py:524](blazesbot/bot/mural.py#L524) | `bater_fada` | Quanto uma batida pode valer, no MÁXIMO, quando a Fada avisa que vai sumir. |
| `SEGUNDOS_DE_MORTO_PARA_FURAR_A_FILA` | 40 s | = | FIXO | [mural_da_morte.py:43](blazesbot/bot/mural_da_morte.py#L43) | `morto_ha_muito_tempo` | A partir de quantos segundos de morto a vítima FURA a fila dos feridos. |
| `SEGUNDOS_ESPERANDO_A_BOLSA` | 0.2 s | = | FIXO | [pacote_de_coragem.py:112](blazesbot/bot/pacote_de_coragem.py#L112) | `_abrir_a_bolsa` | Quanto esperar a bolsa CONFIRMAR que abriu, lendo a memória. `bag_open()` é uma |
| `PASSO_DA_ESPERA_DA_BOLSA` | 0.05 s | = | PASSO | [pacote_de_coragem.py:116](blazesbot/bot/pacote_de_coragem.py#L116) | `_esperar_o_package, _abrir_a_bolsa (+1)` | De quanto em quanto tempo perguntar se a bolsa já abriu. A leitura custa |
| `ASSENTAMENTO_DA_BOLSA` | 0.14 s | = | FIXO | [pacote_de_coragem.py:122](blazesbot/bot/pacote_de_coragem.py#L122) | `_usar_pela_imagem` | Depois que a MEMÓRIA confirma a bolsa aberta, o quanto esperar o DESENHO dela: |
| `TETO_DA_PRIMEIRA_OLHADA_DO_PACKAGE` | 1.5 s | *novo* | TETO | [pacote_de_coragem.py:128](blazesbot/bot/pacote_de_coragem.py#L128) | `_esperar_o_package, _usar_pelo_jogo` | 1ª OLHADA VAZIA NÃO É "NÃO TEM" (13/10/2026): no PC fraco de um amigo, 3 runs |
| `CADENCIA_DOS_AVISOS` | 5 s | *novo* | PASSO | [equipe.py:89](blazesbot/bot/pcp/equipe.py#L89) | `esperar_membros, pergunta` | Aviso "esperando fulano" a cada tanto -- o log diz QUEM falta, não só que falta. |
| `CADENCIA_DA_PUBLICACAO` | 1 s | *novo* | PASSO | [equipe.py:92](blazesbot/bot/pcp/equipe.py#L92) | `publicar, _batendo (+1)` | De quanto em quanto tempo a conta republica o estado no mural. A volta da |
| `PASSO_DA_PRONTIDAO` | 0.5 s | *novo* | PASSO | [equipe.py:94](blazesbot/bot/pcp/equipe.py#L94) | `adotar_epoca, esperar_membros (+1)` | Passo entre perguntas das esperas de prontidão (leitura de mural, sem custo). |
| `PASSO_ENTRE_CONVITES` | 1 s | *novo* | PASSO | [equipe.py:96](blazesbot/bot/pcp/equipe.py#L96) | `_fechar_o_time` | Passo entre uma rodada de convites e a pergunta "o time fechou?". |
| `PASSO_ESPERANDO_O_LIDER` | 0.5 s | *novo* | PASSO | [fada.py:41](blazesbot/bot/pcp/fada.py#L41) | `esperar_o_lider_entrar` |  |
| `PASSO_DE_ENTRAR` | 0.5 s | *novo* | PASSO | [fada.py:42](blazesbot/bot/pcp/fada.py#L42) | `entrar` |  |
| `ESPERA_ENTRE_PASSADAS` | 10 s | *novo* | FIXO | [fada.py:45](blazesbot/bot/pcp/fada.py#L45) | `_esperar_para_recomecar` | Depois de uma passada que não deu certo, espera isto antes de recomeçar (a |
| `PASSO_DA_DISPUTA` | 0.001 s | *novo* | PASSO | [pedido_de_entrada.py:96](blazesbot/bot/pedido_de_entrada.py#L96) | `pausar` | CADÊNCIA POR ALVO (04/12/2026, usuário: "chegar nas 20 tentativas por segundo |
| `PRAZO_SEM_LUA_DEPOIS_DE_FALHA` | 10 s | *novo* | TETO | [pedido_de_entrada.py:115](blazesbot/bot/pedido_de_entrada.py#L115) | `enviar` |  |
| `SEGUNDOS_ENTRE_INTERACTS` | 10 s | *novo* | FIXO | [pedido_de_entrada.py:134](blazesbot/bot/pedido_de_entrada.py#L134) | `_pedir` | O Interact é refeito neste intervalo só por garantia (a fonte não refaz; não |
| `TETO_DA_SAIDA_PELA_MEMORIA` | 2 s | *novo* | TETO | [pedido_de_entrada.py:147](blazesbot/bot/pedido_de_entrada.py#L147) | `sair` | SAÍDA PELA MEMÓRIA: `RequestLeaveEctype:cave?id=N` tira o personagem da cave |
| `PASSO_DA_SAIDA_PELA_MEMORIA` | 0.05 s | *novo* | PASSO | [pedido_de_entrada.py:148](blazesbot/bot/pedido_de_entrada.py#L148) | `sair` |  |
| `TETO_DO_MENU` | 0.8 s | *novo* | TETO | [pick_mode.py:65](blazesbot/bot/pick_mode.py#L65) | `pick_mode_free` | TETO da espera pelo menu e pelo submenu aparecerem. TETO, não gasto: quem |
| `PASSO_DO_MENU` | 0.06 s | *novo* | PASSO | [pick_mode.py:66](blazesbot/bot/pick_mode.py#L66) | `pick_mode_free` |  |
| `TETO_DA_IDA_NO_ARRANQUE` | 300 s (5 min) | *novo* | TETO | [posicao_fixa.py:36](blazesbot/bot/posicao_fixa.py#L36) | `_ir` | A volta mais longa medida: 532 u com travessia em 108,5 s (25,7 s de varredura). |
| `LIMITE_DO_HOLLOW` | 3 s | *novo* | TETO | [quests_do_dia.py:37](blazesbot/bot/quests_do_dia.py#L37) | `limite_do_hollow, soul_bells_que_faltam` | O Hollow só se pega 3x por dia (regra do jogo). |
| `TETO_DAS_RUNS_DA_LIDER` | 30 s | *novo* | TETO | [quests_do_dia.py:164](blazesbot/bot/quests_do_dia.py#L164) | `_alinhar_as_runs` | Quanto o membro espera a líder publicar as runs na largada. NÃO medido. |
| `PASSO_DAS_RUNS_DA_LIDER` | 0.5 s | *novo* | PASSO | [quests_do_dia.py:165](blazesbot/bot/quests_do_dia.py#L165) | `_alinhar_as_runs` |  |
| `TETO_DO_VEREDITO` | 120 s (2 min) | *novo* | TETO | [quests_do_dia.py:271](blazesbot/bot/quests_do_dia.py#L271) | `_esperar_o_veredito` | Quanto o membro espera o veredito da líder no fim da cave. NÃO medido: a líder |
| `PASSO_DO_VEREDITO` | 0.5 s | *novo* | PASSO | [quests_do_dia.py:272](blazesbot/bot/quests_do_dia.py#L272) | `_esperar_o_veredito` |  |
| `PASSO_DA_OLHADA` | 1 s | *novo* | PASSO | [readicao.py:37](blazesbot/bot/readicao.py#L37) | `hora_de_conferir` | Cadência da olhada no time pela memória. Decisão de projeto, não medida: é |
| `TETO_DA_REGENERACAO_DO_APP` | 30 s | *novo* | TETO | [regeneracao_aprendida.py:50](blazesbot/bot/regeneracao_aprendida.py#L50) | `ligar_ao_ciclo` | O TETO DA REGENERAÇÃO DO APP (usuário, 16/11/2026): "pelo menos deixa ele |
| `PASSO_DA_AMOSTRA` | 1 s | *novo* | PASSO | [registro_de_luta.py:32](blazesbot/bot/registro_de_luta.py#L32) | `luta_registrada, amostrar` | Cadência da amostra do time. Só de log: não muda nada no jogo. |
| `ESPERA_CEGA_DO_RETORNO` | 1 s | *novo* | TETO | [retorno_a_cidade.py:31](blazesbot/bot/retorno_a_cidade.py#L31) | `voltar` | `ESPERA_ENTRE_TENTATIVAS_DE_RETORNO` virou TETO por tentativa: 1 s cego e |
| `PASSO_DA_CHEGADA_DO_RETORNO` | 0.25 s | *novo* | PASSO | [retorno_a_cidade.py:32](blazesbot/bot/retorno_a_cidade.py#L32) | `voltar` |  |
| `TETO_DA_RECARGA_GLOBAL` | 1.5 s | *novo* | TETO | [retorno_a_cidade.py:53](blazesbot/bot/retorno_a_cidade.py#L53) | `_token_em_recarga` | A recarga GLOBAL (~1 s depois de qualquer skill ou item; série da conta09, |
| `PASSO_DA_RECARGA_GLOBAL` | 0.3 s | *novo* | PASSO | [retorno_a_cidade.py:54](blazesbot/bot/retorno_a_cidade.py#L54) | `_token_em_recarga` |  |
| `TETO_DE_UM_TRECHO_PELO_MAPA` | 120 s (2 min) | *novo* | TETO | [retorno_ao_spot.py:42](blazesbot/bot/retorno_ao_spot.py#L42) | `_um_trecho_pela_memoria, _um_trecho_pelo_mapa (+1)` |  |
| `TETO_PARA_MONTAR` | 3 s | *novo* | TETO | [retorno_ao_spot.py:45](blazesbot/bot/retorno_ao_spot.py#L45) | `_montar_no_comeco` |  |
| `PASSO_DA_MONTARIA` | 0.2 s | *novo* | PASSO | [retorno_ao_spot.py:47](blazesbot/bot/retorno_ao_spot.py#L47) | `_montar_no_comeco` | Passos de laço que PERGUNTAM (montou? andou?), não esperas cegas. |
| `TETO_POR_WAYPOINT` | 12 s | *novo* | TETO | [retorno_ao_spot.py:52](blazesbot/bot/retorno_ao_spot.py#L52) | `_pela_rota_segura` |  |
| `TETO_DA_PASSIVA_ANDAR` | 0.4 s | *novo* | TETO | [rotacao_do_assassin.py:23](blazesbot/bot/rotacao_do_assassin.py#L23) | `_passiva_andou` | TETO, NÃO MEDIDO: sai no instante em que a passiva muda. Medir pelo log do Bob/conta01. |
| `PASSO_DA_PASSIVA` | 0.05 s | *novo* | PASSO | [rotacao_do_assassin.py:24](blazesbot/bot/rotacao_do_assassin.py#L24) | `volta, _passiva_andou` |  |
| `CADENCIA_DE_GRAVAR_O_TEMPO_RODANDO` | 60 s (1 min) | *novo* | PASSO | [rotina_de_cave.py:60](blazesbot/bot/rotina_de_cave.py#L60) | `_contar_o_tempo_rodando` | De quanto em quanto (segundos) o TEMPO RODANDO vai para o disco |
| `PAUSA_DO_DEGRAU_LENTO` | 0.5 s | *novo* | FIXO | [rotina_de_cave.py:94](blazesbot/bot/rotina_de_cave.py#L94) | `_mexer_na_resolucao, devagar` |  |
| `CADENCIA_DO_VIGIA` | 6 s | = | PASSO | [sentinela.py:134](blazesbot/bot/sentinela.py#L134) | `__init__` | O ORÇAMENTO DE 20 SEGUNDOS, repartido |
| `CADENCIA_DA_CONEXAO` | 0.5 s | *novo* | PASSO | [sentinela.py:197](blazesbot/bot/sentinela.py#L197) | `_rodar` |  |
| `PASSO_DA_SONDA` | 0.25 s | *novo* | PASSO | [sonda_da_cura.py:37](blazesbot/bot/sonda_da_cura.py#L37) | `esperar_sondando, insistir_na_super_skill` | PASSO: cadencia da leitura. 0,25 s e o pedido da medicao; a leitura e de |
| `CADENCIA_DOS_APERTOS_DA_SS` | 1 s | *novo* | PASSO | [sonda_da_cura.py:99](blazesbot/bot/sonda_da_cura.py#L99) | `insistir_na_super_skill` | A SUPER SKILL DA ENTRADA INSISTE (usuario, 22/11/2026). Todo item ou skill |
| `TETO_DA_SS` | 5 s | *novo* | TETO | [sonda_da_cura.py:100](blazesbot/bot/sonda_da_cura.py#L100) | `insistir_na_super_skill` |  |
| `TETO_PARA_VER_SE_AINDA_CURA` | 2 s | *novo* | TETO | [sonda_da_cura.py:106](blazesbot/bot/sonda_da_cura.py#L106) | `insistir_na_super_skill` | SS que so subiu uma vez na janela: espera ate isto pela 2a subida antes de |
| `TETO_SOZINHO_SEGUNDOS` | 240 s (4 min) | *novo* | TETO | [sozinho.py:45](blazesbot/bot/sozinho.py#L45) | `_avaliar` | Números DITADOS PELO USUÁRIO no grilling de 26/11/2026, não medidos. |
| `PRAZO_PARA_AJUDAR` | 2 s | *novo* | TETO | [sozinho.py:58](blazesbot/bot/sozinho.py#L58) | `so_revidar` | No reativo, quanto o companheiro fica em batalha antes de os outros ajudarem: |
| `TETO_DO_CARREGAMENTO_DO_JOGO` | 300 s (5 min) | *novo* | TETO | [supervisor.py:159](blazesbot/bot/supervisor.py#L159) | `_esperar_o_jogo_carregar` | Quanto o cliente pode ficar em 'Game', contado do NASCIMENTO do processo, |
| `FATIA_DA_ESPERA_DO_CARREGAMENTO` | 0.5 s | *novo* | PASSO | [supervisor.py:160](blazesbot/bot/supervisor.py#L160) | `_esperar_o_jogo_carregar` |  |
| `TETO_DA_FATIA_DE_ESPERA` | 0.25 s | = | TETO | [supervisor.py:166](blazesbot/bot/supervisor.py#L166) | `wait` | Teto de uma fatia dentro de `_AnyEvent.wait`. É REDE, não o caminho normal -- |
| `TETO_DA_ESPERA_PELA_FADA` | 60 s (1 min) | = | TETO | [supervisor.py:175](blazesbot/bot/supervisor.py#L175) | `_rodar_modo_app, chamar_a_fada` | Quanto uma vítima espera pela Fada antes de voltar para a poção. |
| *literal em* `_sleep_interruptible` | 0.125 s | = | FIXO | [supervisor.py:473](blazesbot/bot/supervisor.py#L473) | `_sleep_interruptible` | Espera até `seconds`, acordando se o usuário mandar parar. |
| *literal em* `_launch_client` | 1 s | = | FIXO | [supervisor.py:576](blazesbot/bot/supervisor.py#L576) | `_launch_client` | Abre o client.exe e devolve o PID da nova instância. |
| *literal em* `_find_window` | 1 s | = | FIXO | [supervisor.py:608](blazesbot/bot/supervisor.py#L608) | `_find_window` | Localiza a janela de nível superior pertencente ao PID. |
| *literal em* `_run_session` | 1.5 s | = | FIXO | [supervisor.py:1368](blazesbot/bot/supervisor.py#L1368) | `_run_session` | Uma sessão: obter uma janela, logar se preciso, e operar. |
| *literal em* `_operate` | 2.5 s | = | FIXO | [supervisor.py:1666](blazesbot/bot/supervisor.py#L1666) | `_operate` | Opera a conta logada, respeitando o farm ligado/desligado ao vivo. |
| *literal em* `_operate` | 2.5 s | = | FIXO | [supervisor.py:1726](blazesbot/bot/supervisor.py#L1726) | `_operate` | Opera a conta logada, respeitando o farm ligado/desligado ao vivo. |
| *literal em* `_operate` | 2.5 s | = | FIXO | [supervisor.py:1747](blazesbot/bot/supervisor.py#L1747) | `_operate` | Opera a conta logada, respeitando o farm ligado/desligado ao vivo. |
| *literal em* `_operate` | 0.5 s | = | FIXO | [supervisor.py:1876](blazesbot/bot/supervisor.py#L1876) | `_operate` | Opera a conta logada, respeitando o farm ligado/desligado ao vivo. |
| *literal em* `_publicar_o_proprio_id` | 0.3 s | = | FIXO | [supervisor.py:2118](blazesbot/bot/supervisor.py#L2118) | `_publicar_o_proprio_id` | o alvo leva ~0,1 s para virar |
| *literal em* `chamar_a_fada` | 0.2 s | = | FIXO | [supervisor.py:2627](blazesbot/bot/supervisor.py#L2627) | `chamar_a_fada` | Pede cura à Fada do time e espera. `False` = não há Fada, beba poção. |
| `TETO_DA_CAIXA_DO_NICK` | 1.5 s | *novo* | TETO | [team.py:123](blazesbot/bot/team.py#L123) | `_abrir_lista, _adicionar_nick` | A MESMA janela com a fonte SEM SUAVIZAÇÃO (PC do amigo, 1280x689, 18/10/2026): |
| `PASSO_DA_CAIXA_DO_NICK` | 0.1 s | *novo* | PASSO | [team.py:124](blazesbot/bot/team.py#L124) | `_abrir_lista, _adicionar_nick` |  |
| `TETO_DA_LISTA_ABRIR` | 3 s | *novo* | TETO | [team.py:130](blazesbot/bot/team.py#L130) | `_abrir_lista` | TETOS da lista de amigos: eram 0,6 s e 0,45 s cegos, e uma olhada só. Logo depois |
| `TETO_DA_ABA_BLOCK` | 1.5 s | *novo* | TETO | [team.py:131](blazesbot/bot/team.py#L131) | `_abrir_lista` |  |
| `PASSO_DA_LISTA_DE_AMIGOS` | 0.15 s | *novo* | PASSO | [team.py:132](blazesbot/bot/team.py#L132) | `_abrir_lista, _esperar_os_pontos` |  |
| `TETO_DA_LISTA_FECHAR` | 0.4 s | *novo* | TETO | [team.py:133](blazesbot/bot/team.py#L133) | `_fechar_janelas` |  |
| `PASSO_DA_LISTA_FECHAR` | 0.05 s | *novo* | PASSO | [team.py:134](blazesbot/bot/team.py#L134) | `_fechar_janelas` |  |
| `TETO_DA_LINHA_ASSENTAR` | 1.5 s | *novo* | TETO | [team.py:142](blazesbot/bot/team.py#L142) | `_primeira_entrada_e, garantir_reseter_registrado` | A LINHA DA BLOCK LIST SÓ VALE ASSENTADA (02/11/2026). Ao abrir, a linha vem destacada |
| `PASSO_DA_LINHA_ASSENTAR` | 0.1 s | *novo* | PASSO | [team.py:143](blazesbot/bot/team.py#L143) | `_primeira_entrada_e, garantir_reseter_registrado` |  |
| `ESPERA_DO_MENU` | 0.35 s | = | FIXO | [team.py:193](blazesbot/bot/team.py#L193) | `_enviar_convite` | Tempo para o menu de contexto aparecer depois do clique direito. |
| `ESPERA_PELA_RESPOSTA` | 4 s | = | FIXO | [team.py:198](blazesbot/bot/team.py#L198) | `montar_time` | Quanto esperar a outra conta aceitar. Ela recebe o anúncio interno e clica no |
| `PASSO_DA_ESPERA_DO_TIME` | 0.1 s | = | PASSO | [team.py:206](blazesbot/bot/team.py#L206) | `montar_time` | De quanto em quanto tempo conferir se o time já formou. |
| *literal em* `_fechar_janelas` | 0.35 s | = | FIXO | [team.py:487](blazesbot/bot/team.py#L487) | `_fechar_janelas` | Fecha a caixa de nick e a lista de amigos, CONFIRMANDO que fecharam. |
| *literal em* `_fechar_janelas` | 0.3 s | = | FIXO | [team.py:507](blazesbot/bot/team.py#L507) | `_fechar_janelas` | Fecha a caixa de nick e a lista de amigos, CONFIRMANDO que fecharam. |
| *literal em* `_limpar_lista` | 0.15 s | = | FIXO | [team.py:537](blazesbot/bot/team.py#L537) | `_limpar_lista` | Remove todas as entradas da Block list. |
| *literal em* `_limpar_lista` | 0.25 s | = | FIXO | [team.py:539](blazesbot/bot/team.py#L539) | `_limpar_lista` | Remove todas as entradas da Block list. |
| *literal em* `_limpar_lista` | 0.2 s | = | FIXO | [team.py:543](blazesbot/bot/team.py#L543) | `_limpar_lista` | Remove todas as entradas da Block list. |
| *literal em* `_adicionar_nick` | 0.2 s | = | FIXO | [team.py:574](blazesbot/bot/team.py#L574) | `_adicionar_nick` | Adiciona um nick à Block list pelo botão Block. |
| *literal em* `_adicionar_nick` | 0.1 s | = | FIXO | [team.py:576](blazesbot/bot/team.py#L576) | `_adicionar_nick` | Adiciona um nick à Block list pelo botão Block. |
| *literal em* `_adicionar_nick` | 0.2 s | = | FIXO | [team.py:578](blazesbot/bot/team.py#L578) | `_adicionar_nick` | Adiciona um nick à Block list pelo botão Block. |
| *literal em* `_adicionar_nick` | 0.6 s | = | FIXO | [team.py:580](blazesbot/bot/team.py#L580) | `_adicionar_nick` | Adiciona um nick à Block list pelo botão Block. |
| *literal em* `_enviar_convite` | 0.5 s | = | FIXO | [team.py:820](blazesbot/bot/team.py#L820) | `_enviar_convite` | Envia o convite pelo MENU DE CONTEXTO da entrada na Block list. |
| *literal em* `sair_do_time` | 0.4 s | = | FIXO | [team.py:1039](blazesbot/bot/team.py#L1039) | `sair_do_time` | Sai do time por DOIS CLIQUES medidos no cliente. |
| *literal em* `sair_do_time` | 0.1 s | *novo* | FIXO | [team.py:1057](blazesbot/bot/team.py#L1057) | `sair_do_time` | Sai do time por DOIS CLIQUES medidos no cliente. |
| `ESPERA_DEPOIS_DO_CLIQUE` | 0.35 s | = | FIXO | [teste_do_cursor.py:100](blazesbot/bot/teste_do_cursor.py#L100) | `_uma_fase` |  |
| *literal em* `main` | 8 s | = | FIXO | [teste_do_cursor.py:476](blazesbot/bot/teste_do_cursor.py#L476) | `main` |  |
| `LIMITE_INICIAL_DA_ESPERA_DO_DIALOGO` | 0.6 s | **0.65 s** ⚠ | TETO | [teto_do_dialogo.py:45](blazesbot/bot/teto_do_dialogo.py#L45) | `limite_da_espera_do_dialogo` | TETO DA ESPERA DO DIÁLOGO -- ajustado pelo que foi MEDIDO, não chutado |
| `LIMITE_MINIMO_DA_ESPERA_DO_DIALOGO` | 0.18 s | = | TETO | [teto_do_dialogo.py:49](blazesbot/bot/teto_do_dialogo.py#L49) | `limite_da_espera_do_dialogo` | Piso: o valor que valia antes. Abaixo disto não se aperta nem com evidência -- |
| `LIMITE_MAXIMO_DA_ESPERA_DO_DIALOGO` | 0.6 s | = | TETO | [teto_do_dialogo.py:53](blazesbot/bot/teto_do_dialogo.py#L53) | `limite_da_espera_do_dialogo` | Teto do teto. Passado disto, o diálogo não vai abrir mesmo, e insistir só |
| `TETO_DO_DESESPERO` | 1.2 s | = | TETO | [teto_do_dialogo.py:103](blazesbot/bot/teto_do_dialogo.py#L103) |  | O teto do desespero. Passado daqui não é mais latência: é NPC errado, cliente |
| `LIMITE_DA_ESPERA_DO_DIALOGO_LENTA` | 0.65 s | = | TETO | [teto_do_dialogo.py:127](blazesbot/bot/teto_do_dialogo.py#L127) | `limite_da_espera_do_dialogo_lenta` | Diálogo aparecer na REDESCOBERTA, depois de cada clique direito. Era `tick(1.3)` |
| `ESPERA_DO_MENU_DO_RETRATO` | 1 s | = | FIXO | [time_de_cave.py:52](blazesbot/bot/time_de_cave.py#L52) | `_clicar_no_menu_do_retrato` |  |
| `ESPERA_DO_ITEM_DO_MENU` | 1 s | = | FIXO | [time_de_cave.py:53](blazesbot/bot/time_de_cave.py#L53) | `_clicar_no_menu_do_retrato` |  |
| `PASSO_DE_ESPERAR_O_TIME` | 1 s | = | PASSO | [time_de_cave.py:56](blazesbot/bot/time_de_cave.py#L56) | `_montar_como_lider` |  |
| `PASSO_DE_ESPERAR_O_SINAL` | 0.5 s | = | PASSO | [time_de_cave.py:57](blazesbot/bot/time_de_cave.py#L57) | `_aceitar_como_membro` |  |
| `PASSO_DO_ACEITE` | 0.5 s | = | PASSO | [time_de_cave.py:58](blazesbot/bot/time_de_cave.py#L58) | `garantir_como_membro, _aceitar_ate_entrar` |  |
| `TETO_DO_TIME_NA_PORTA` | 900 s (15 min) | = | TETO | [time_de_cave.py:74](blazesbot/bot/time_de_cave.py#L74) | `garantir_como_membro` | Antes da porta da cave o membro espera o convite da líder, que pode vir de Stone |
| `CADENCIA_DO_AVISO_DO_TIME` | 30 s | = | PASSO | [time_de_cave.py:75](blazesbot/bot/time_de_cave.py#L75) | `garantir_como_membro, aceitar` |  |
| `ESPERA_DEPOIS_DO_PICK_MODE` | 0.5 s | = | FIXO | [time_de_cave.py:78](blazesbot/bot/time_de_cave.py#L78) | `pick_mode_free` | `TeamBuilder.SetPickModeFree`: os 500 ms depois do clique no "Free". |
| `CADENCIA_DAS_CONFERENCIAS` | 30 s | **60 s (1 min)** ⚠ | PASSO | [time_do_app.py:123](blazesbot/bot/time_do_app.py#L123) | `montar_antes_da_macro, montar_se_for_a_hora` | Conferência do time, FORA de batalha: por aqui entra quem loga atrasado. 30 s |
| `PASSO_DA_ESPERA_DO_DIALOGO` | 0.08 s | = | PASSO | [ui_do_jogo.py:158](blazesbot/bot/ui_do_jogo.py#L158) | `_esperar_o_dialogo` | Diálogo do NPC aparecer. Era 0,30 s fixos, gastos inteiros mesmo quando o |
| `ESPERA_DEPOIS_DO_LINK` | 0.2 s | = | FIXO | [ui_do_jogo.py:164](blazesbot/bot/ui_do_jogo.py#L164) | `_abrir_dialogo_e_clicar` | Servidor processar o pedido de entrada. Zero na disputa: quem confirma a entrada |
| `INTERVALO_DO_GUARDA_DE_JANELA` | 3 s | = | FIXO | [ui_do_jogo.py:200](blazesbot/bot/ui_do_jogo.py#L200) | `_desobstruir_se_faz_tempo` | CLIQUE ENGOLIDO = JANELA NA FRENTE. E O GUARDA VALE PARA A SAIDA TAMBEM |
| `PASSO_DA_ESPERA_DO_PAINEL` | 0.08 s | = | PASSO | [ui_do_jogo.py:238](blazesbot/bot/ui_do_jogo.py#L238) | `_esperar_o_painel` | Passo e teto da espera pelo painel aparecer. Cada volta custa uma captura de |
| `LIMITE_DA_ESPERA_DO_PAINEL` | 0.8 s | = | TETO | [ui_do_jogo.py:243](blazesbot/bot/ui_do_jogo.py#L243) | `abrir_surroundings, _esperar_o_painel` | O teto nasceu igual à espera fixa que havia antes (1,2 s) -- a mudança trocou um |
| `ESPERA_DA_TROCA_DE_ABA` | 0.05 s | = | FIXO | [ui_do_jogo.py:247](blazesbot/bot/ui_do_jogo.py#L247) | `abrir_surroundings` | Assentar depois de clicar na aba NPC. Não é "esperar a aba renderizar": é só dar |
| `PASSO_DA_ESPERA_DO_RESULTADO` | 0.08 s | = | PASSO | [ui_do_jogo.py:265](blazesbot/bot/ui_do_jogo.py#L265) | `_esperar_resultado_da_busca` | De quanto em quanto tempo perguntar à memória se o resultado apareceu, e por |
| `LIMITE_DA_ESPERA_DO_RESULTADO` | 0.8 s | = | TETO | [ui_do_jogo.py:266](blazesbot/bot/ui_do_jogo.py#L266) | `_esperar_resultado_da_busca` |  |
| `ESPERA_CEGA_DO_RESULTADO` | 0.3 s | = | FIXO | [ui_do_jogo.py:292](blazesbot/bot/ui_do_jogo.py#L292) | `_esperar_resultado_da_busca` | Quando a leitura de arredores por memória não funciona neste cliente, a lista |
| `PASSO_DA_ESPERA_DO_ANDAR` | 0.04 s | = | PASSO | [ui_do_jogo.py:335](blazesbot/bot/ui_do_jogo.py#L335) | `_saiu_do_lugar` | Depois de clicar no resultado o personagem já saiu andando -- o pathfinding do |
| `LIMITE_DA_ESPERA_DO_ANDAR` | 0.4 s | = | TETO | [ui_do_jogo.py:336](blazesbot/bot/ui_do_jogo.py#L336) | `ir_para_resultado, _saiu_do_lugar` |  |
| `ESPERA_DEPOIS_DE_CLICAR_NO_RESULTADO` | 0.15 s | = | FIXO | [ui_do_jogo.py:337](blazesbot/bot/ui_do_jogo.py#L337) | `_saiu_do_lugar` |  |
| `INTERVALO_ENTRE_USOS_DO_PAINEL` | 2 s | = | FIXO | [ui_do_jogo.py:414](blazesbot/bot/ui_do_jogo.py#L414) | `_respeitar_a_cadencia_do_painel` | CADÊNCIA MÍNIMA ENTRE UM USO DO PAINEL DE ARREDORES E O SEGUINTE |
| `PASSO_DA_ESPERA_DA_CHEGADA` | 0.25 s | = | PASSO | [ui_do_jogo.py:438](blazesbot/bot/ui_do_jogo.py#L438) | `_esperar_chegar` | Passo da leitura de posição enquanto se espera a chegada. Ler memória custa |
| `PASSO_DA_ESPERA_DO_FECHAMENTO` | 0.04 s | = | PASSO | [ui_do_jogo.py:456](blazesbot/bot/ui_do_jogo.py#L456) | `fechar_surroundings` |  |
| `LIMITE_DA_ESPERA_DO_FECHAMENTO` | 0.4 s | = | TETO | [ui_do_jogo.py:457](blazesbot/bot/ui_do_jogo.py#L457) | `fechar_surroundings` |  |
| `ESPERA_DEPOIS_DE_FECHAR` | 0.2 s | = | FIXO | [ui_do_jogo.py:458](blazesbot/bot/ui_do_jogo.py#L458) |  |  |
| `PASSOS_DE_ROLAGEM` | 12 s | = | PASSO | [ui_do_jogo.py:485](blazesbot/bot/ui_do_jogo.py#L485) | `rolar_o_dialogo` | Quantas rolagens no máximo antes de aceitar que o link não está na lista. |
| `ESPERA_DA_ROLAGEM` | 0.08 s | = | FIXO | [ui_do_jogo.py:490](blazesbot/bot/ui_do_jogo.py#L490) | `rolar_o_dialogo` | A lista redesenhar depois do clique na seta. Uma volta de laço do cliente, não |
| *literal em* `resetar_visao` | 0.175 s | = | FIXO | [ui_do_jogo.py:598](blazesbot/bot/ui_do_jogo.py#L598) | `resetar_visao` | Aperta o View Reset para recentrar a câmera. |
| *literal em* `buscar_npc` | 0.5 s | = | FIXO | [ui_do_jogo.py:1063](blazesbot/bot/ui_do_jogo.py#L1063) | `buscar_npc` | Busca um NPC e devolve o primeiro resultado, conferido. |
| *literal em* `fechar_dialogo` | 0.3 s | = | FIXO | [ui_do_jogo.py:1712](blazesbot/bot/ui_do_jogo.py#L1712) | `fechar_dialogo` |  |
| *literal em* `clicar_link` | 0.4 s | = | FIXO | [ui_do_jogo.py:1735](blazesbot/bot/ui_do_jogo.py#L1735) | `clicar_link` | Clica num link do diálogo, localizado pelo texto. Devolve o ponto. |
| `SEGUNDOS_ANDANDO_ANTES` | 0.5 s | = | FIXO | [velocidade.py:46](blazesbot/bot/velocidade.py#L46) | `usar_se_puder` | Quanto o personagem precisa ter andado antes de valer a pena acionar. |
| `TETO_DA_JANELA_DE_VENDA` | 2 s | *novo* | TETO | [venda_pela_memoria.py:47](blazesbot/bot/venda_pela_memoria.py#L47) | `_abrir_a_janela` | A janela de venda abrir depois do comando, e a bolsa refletir a venda. |
| `TETO_DE_CADA_CANCEL` | 0.4 s | *novo* | TETO | [venda_pela_memoria.py:50](blazesbot/bot/venda_pela_memoria.py#L50) | `_garantir_a_janela_fechada` | Quando o Cancel pega, a janela some em 0,06 s (614 vendas, 19 a 22/12/2026: p99 |
| `TETO_DA_BOLSA_DEPOIS_DA_VENDA` | 2 s | *novo* | TETO | [venda_pela_memoria.py:52](blazesbot/bot/venda_pela_memoria.py#L52) | `_passada` |  |
| `PASSO_DA_VENDA_PELA_MEMORIA` | 0.05 s | *novo* | PASSO | [venda_pela_memoria.py:53](blazesbot/bot/venda_pela_memoria.py#L53) | `_abrir_a_janela, _garantir_a_janela_fechada (+1)` |  |
| `ESPERA_DO_TELEPORTE` | 5 s | = | TETO | [vendedor.py:111](blazesbot/bot/vendedor.py#L111) |  | TETO da espera do teleporte -- não é mais o tempo gasto, é o limite. |
| `PASSO_DA_ESPERA_DO_TELEPORTE` | 0.12 s | = | PASSO | [vendedor.py:115](blazesbot/bot/vendedor.py#L115) |  | Entre leituras. A posição vem da memória e custa microssegundos; o passo é |
| `ESPERA_ENTRE_TENTATIVAS_DE_RETORNO` | 8 s | = | FIXO | [vendedor.py:147](blazesbot/bot/vendedor.py#L147) |  |  |
| `SEGUNDOS_POR_TENTATIVA_NO_VENDEDOR` | 4 s | = | FIXO | [vendedor.py:156](blazesbot/bot/vendedor.py#L156) |  |  |
| `ESPERA_ENTRE_CLIQUES_DA_VENDA` | 0.065 s | = | FIXO | [vendedor.py:225](blazesbot/bot/vendedor.py#L225) | `_clicar_no_slot` | Espera entre um clique e o seguinte na grade. Era 200 ms. |
| `ESPERA_ANTES_DO_SELL` | 0.4 s | = | FIXO | [vendedor.py:291](blazesbot/bot/vendedor.py#L291) | `sell_from_slot` | O RESPIRO EM VOLTA DO BOTÃO "SELL" |
| `ESPERA_DEPOIS_DO_SELL` | 0.6 s | = | FIXO | [vendedor.py:292](blazesbot/bot/vendedor.py#L292) | `_vender_a_lista, _bolsa_depois_do_sell` |  |
| `PASSO_DA_CONFERENCIA_DA_VENDA` | 0.05 s | = | PASSO | [vendedor.py:299](blazesbot/bot/vendedor.py#L299) | `_bolsa_depois_do_sell` |  |
| `TETO_DA_ABERTURA_DA_VENDA` | 1.5 s | *novo* | TETO | [vendedor.py:317](blazesbot/bot/vendedor.py#L317) | `_tentar_abrir_a_venda, sell_from_slot` | Espera da âncora pós-link (TETO: cauda medida 0,95 s no Bob + folga; PASSO). |
| `PASSO_DA_ABERTURA_DA_VENDA` | 0.1 s | *novo* | PASSO | [vendedor.py:318](blazesbot/bot/vendedor.py#L318) | `_tentar_abrir_a_venda, sell_from_slot` |  |
| *literal em* `_dismiss_confirm` | 0.125 s | = | FIXO | [vendedor.py:615](blazesbot/bot/vendedor.py#L615) | `_dismiss_confirm` | Fecha a caixa "It's precious item, please confirm!", se aberta. |
| `CADENCIA_DO_VIGIA_DO_ESPREMIDO` | 60 s (1 min) | *novo* | PASSO | [watchdog.py:91](blazesbot/bot/watchdog.py#L91) | `check` |  |
| `ESPERA_PELA_MORTE` | 2 s | = | FIXO | [watchdog.py:352](blazesbot/bot/watchdog.py#L352) | `kill_client` | Quanto tempo esperar o Windows realmente derrubar o processo depois do |
| `PASSO_DA_CONFIRMACAO_DA_MORTE` | 0.05 s | = | PASSO | [watchdog.py:356](blazesbot/bot/watchdog.py#L356) | `_morreu` | Passo entre as conferências de "já morreu?". Fatia curta porque a resposta |
| `SEGUNDOS_DE_ZERO` | 1 s | *novo* | TETO | [zero_na_tela.py:27](blazesbot/bot/zero_na_tela.py#L27) | `confirmou` | TETO: quanto tempo a barra fica em 0,0% com a memória muda antes de valer. |


## CORE — capacidades compartilhadas

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `PASSO_DO_OBSERVADOR` | 0.5 s | *novo* | PASSO | [aprendiz_de_rotas.py:61](blazesbot/core/aprendiz_de_rotas.py#L61) | `observar` | O observador: de quanto em quanto tempo lê (montado anda ~11 u/s: 0,5 s dá a |
| `TETO_DA_API` | 10 s | *novo* | TETO | [atualizador.py:63](blazesbot/core/atualizador.py#L63) | `_ultima_release` | TETO da conversa com a API e do download. A API responde em menos de 1 s; o |
| `TETO_DO_DOWNLOAD` | 300 s (5 min) | *novo* | TETO | [atualizador.py:64](blazesbot/core/atualizador.py#L64) | `_baixar_e_conferir` |  |
| `TETO_DO_ITEM_SUMIR` | 3 s | *novo* | TETO | [bolsa_pela_memoria.py:217](blazesbot/core/bolsa_pela_memoria.py#L217) | `_sumiu` | Quanto se espera o item usado sumir da bolsa. Teto, não espera fixa: sai no |
| `PASSO_DO_ITEM_SUMIR` | 0.05 s | *novo* | PASSO | [bolsa_pela_memoria.py:220](blazesbot/core/bolsa_pela_memoria.py#L220) | `_esperar_a_recarga, _sumiu` |  |
| `TETO_DA_RECARGA_DO_ITEM` | 1.5 s | *novo* | TETO | [bolsa_pela_memoria.py:222](blazesbot/core/bolsa_pela_memoria.py#L222) | `_esperar_a_recarga` | Quanto se espera a recarga do item zerar antes do uso (a global é ~1 s). |
| `ESPERA_PELO_JACKSTRAW` | 2 s | *novo* | TETO | [caixas_do_reviver.py:51](blazesbot/core/caixas_do_reviver.py#L51) | `ok_da_caixa_de_reviver, _esperar_a_melhor_caixa` | TETO da espera pelo Jackstraw DEPOIS DA CONTAGEM, quando o "Ok" comum já está |
| `PASSO_PELO_JACKSTRAW` | 0.3 s | *novo* | PASSO | [caixas_do_reviver.py:56](blazesbot/core/caixas_do_reviver.py#L56) | `_esperar_a_melhor_caixa` | Passo entre duas perguntas pela caixa do Jackstraw. O mesmo do ciclo da morte |
| `TETO_DA_FOTO_VELHA` | 6 s | = | TETO | [captura_pelo_jogo.py:36](blazesbot/core/captura_pelo_jogo.py#L36) | `tela_apagada` | Ao acender, a janela ainda mostra a foto velha por até ~4 s (medido, 11 janelas). |
| `TETO_DA_TRAVA_DA_FOTO` | 0.3 s | = | TETO | [captura_pelo_jogo.py:39](blazesbot/core/captura_pelo_jogo.py#L39) | `_foto` | O vigia de queda fotografa DENTRO da espera do gate, na mesma thread: sem prazo |
| `CADENCIA_DO_REGISTRO` | 60 s (1 min) | = | PASSO | [captura_pelo_jogo.py:40](blazesbot/core/captura_pelo_jogo.py#L40) | `_pedir_o_aviso` |  |
| `ESPERA_ENTRE_CLIQUES` | 0.1 s | = | FIXO | [catador.py:137](blazesbot/core/catador.py#L137) | `catar` | Espera entre dois cliques direitos. Também do T-R0XX. Não é tempo de abrir a |
| `ESPERA_APOS_PEGAR` | 4 s | = | FIXO | [catador.py:153](blazesbot/core/catador.py#L153) | `_pegar` | Espera entre o clique no botão e a próxima conferência. NÚMERO DO USUÁRIO. |
| `TETO_DE_CLIQUES` | 10 s | = | TETO | [catador.py:165](blazesbot/core/catador.py#L165) | `_pegar` | Teto de cliques no botão. REDE DE SEGURANÇA, não estratégia -- mesmo papel do |
| `PASSO_DO_CENSO` | 5 s | *novo* | PASSO | [censo_de_mobs.py:44](blazesbot/core/censo_de_mobs.py#L44) | `observar` |  |
| `TETO_DO_SLOT` | 0.5 s | *novo* | TETO | [client_gate.py:81](blazesbot/core/client_gate.py#L81) | `_call_locked` | Tempos da chamada (os do ClientGate.cs: 50 x 10 ms e 200 x 10 ms). Lidos do |
| `TETO_DA_CHAMADA` | 2 s | *novo* | TETO | [client_gate.py:82](blazesbot/core/client_gate.py#L82) | `_call_locked` |  |
| `PASSO_DA_CHAMADA` | 0.01 s | *novo* | PASSO | [client_gate.py:83](blazesbot/core/client_gate.py#L83) | `_esperar_quadros, _call_locked` |  |
| `TETO_DA_ESPERA_FINA` | 0.05 s | *novo* | TETO | [client_gate.py:86](blazesbot/core/client_gate.py#L86) | `_call_locked` | A espera fina do começo da chamada: 3 quadros a 62 quadros/s cobrem o caso |
| `PASSO_FINO_DA_CHAMADA` | 0.001 s | *novo* | PASSO | [client_gate.py:87](blazesbot/core/client_gate.py#L87) | `_call_locked` |  |
| `TETO_PARA_LIBERAR` | 1 s | *novo* | TETO | [client_gate.py:94](blazesbot/core/client_gate.py#L94) | `_esperar_quadros` |  |
| `TETO_DA_TRAVA` | 6 s | *novo* | TETO | [client_gate_memory.py:51](blazesbot/core/client_gate_memory.py#L51) | `__enter__` | Teto da espera pela trava entre processos. Tem de cobrir o pior comando de |
| `CADENCIA_DOS_LOTES` | 1 s | *novo* | PASSO | [coleta_de_pets.py:121](blazesbot/core/coleta_de_pets.py#L121) | `_pedir` | CADÊNCIA, não espera: espalha as destruições (o jogo apaga 3-5 s depois do |
| `TETO_DO_LOTE` | 10 s | *novo* | TETO | [coleta_de_pets.py:123](blazesbot/core/coleta_de_pets.py#L123) | `_pedir` | Em segundo plano o cliente desenha ~2 quadros/s (medido 25/10/2026). |
| `TETO_DO_PRIMEIRO_QUADRO` | 1.5 s | *novo* | TETO | [coleta_de_pets.py:124](blazesbot/core/coleta_de_pets.py#L124) | `_pedir` |  |
| `PASSO_DA_PERGUNTA` | 0.05 s | *novo* | PASSO | [coleta_de_pets.py:125](blazesbot/core/coleta_de_pets.py#L125) | `_com_insistencia, _esperar_mudar` |  |
| `PASSO_ENTRE_RETRATOS_DO_TIME` | 80 s (1 min) | = | PASSO | [coords.py:126](blazesbot/core/coords.py#L126) |  |  |
| `ESPERA_ENTRE_TENTATIVAS` | 0.05 s | *novo* | FIXO | [corrente_de_timers.py:64](blazesbot/core/corrente_de_timers.py#L64) | `_limpar` |  |
| `INTERVALO_DE_DESPEJO` | 30 s | = | FIXO | [cronometro.py:99](blazesbot/core/cronometro.py#L99) | `_laco_do_despejo` | De quanto em quanto tempo a thread despeja o que foi acumulado. |
| `PASSO_MAXIMO` | 25 s | *novo* | TETO | [desvio_de_mobs.py:55](blazesbot/core/desvio_de_mobs.py#L55) | `_esticar, _simplificar` |  |
| `PASSO_DA_CONFERENCIA` | 3600 s (60 min) | *novo* | PASSO | [envio_de_conhecimento.py:52](blazesbot/core/envio_de_conhecimento.py#L52) | `garantir, trabalho` | De quanto em quanto tempo a thread confere se já é hora (não medido: só não |
| `TETO_DO_ENVIO` | 120 s (2 min) | *novo* | TETO | [envio_de_conhecimento.py:54](blazesbot/core/envio_de_conhecimento.py#L54) | `enviar_agora` | TETO da conversa com a caixa: o pacote tem 1-3 MB, numa conexão lenta. |
| `CADENCIA_DO_VIGIA` | 60 s (1 min) | *novo* | PASSO | [fps_do_cliente.py:119](blazesbot/core/fps_do_cliente.py#L119) | `_vigiar` | A faixa é cadastrada em HH:MM: conferir de minuto em minuto é a resolução dela. |
| `PASSO_DA_ESPIRAL` | 20 s | *novo* | PASSO | [halo.py:96](blazesbot/core/halo.py#L96) | `espiral` |  |
| `TETO_DO_BLOQUEIO_MS` | 80 s (1 min) | = | TETO | [inputs.py:92](blazesbot/core/inputs.py#L92) | `passar_o_mouse, _click_sendmessage_rapido (+1)` | TETO do bloqueio do mouse físico, em milissegundos -- e TETO, não gasto: o |
| `INTERVALO_ENTRE_CLIQUES_DIREITOS` | 0.044 s | = | FIXO | [inputs.py:245](blazesbot/core/inputs.py#L245) | `right_click` | Espaço entre um clique e o seguinte. Curto de propósito: a aposta é que a |
| `SEGUNDOS_ENTRE_CONFERENCIAS_DO_PROCESSO` | 2 s | = | FIXO | [inputs.py:333](blazesbot/core/inputs.py#L333) | `_motivo_para_nao_enviar` | De quanto em quanto tempo o NOME do processo é reconferido. |
| *literal em* `_click_postmessage_com_delay` | 0.015 s | = | FIXO | [inputs.py:928](blazesbot/core/inputs.py#L928) | `_click_postmessage_com_delay` | 5ms (insuficiente) |
| *literal em* `_click_sendmessage_rapido` | 0.002 s | = | FIXO | [inputs.py:1014](blazesbot/core/inputs.py#L1014) | `_click_sendmessage_rapido` | TESTE 2 (2026-08-14): SendMessage com sleep reduzido de 15ms → 1ms. |
| *literal em* `_click_sendmessage_rapido` | 0.002 s | = | FIXO | [inputs.py:1024](blazesbot/core/inputs.py#L1024) | `_click_sendmessage_rapido` | TESTE 2 (2026-08-14): SendMessage com sleep reduzido de 15ms → 1ms. |
| *literal em* `_click_rapido_reafirmado` | 0.002 s | = | FIXO | [inputs.py:1080](blazesbot/core/inputs.py#L1080) | `_click_rapido_reafirmado` | O rápido, mais a coordenada REAFIRMADA entre o down e o up. |
| *literal em* `_click_postmessage_puro` | 0.002 s | = | FIXO | [inputs.py:1189](blazesbot/core/inputs.py#L1189) | `_click_postmessage_puro` | AS QUATRO mensagens por `PostMessageW`. Nenhuma síncrona. |
| `TIMEOUT_DA_SONDA_MS` | 1500 s (25 min) | = | TETO | [janelas.py:116](blazesbot/core/janelas.py#L116) | `janela_responde` | A SONDA DE TRAVAMENTO -- "Não Está Respondendo", medido em vez de suposto |
| `ESPERA_ENTRE_DEGRAUS_DO_ARRASTO` | 0.04 s | *novo* | FIXO | [janelas.py:181](blazesbot/core/janelas.py#L181) | `arrastar_o_cliente` | O ARRASTO EM DEGRAUS (promovido de `bot/login_targeting.py`, 23/10/2026: a cave |
| `TETO_DA_MENSAGEM_DE_ARRASTO` | 1 s | *novo* | TETO | [janelas.py:182](blazesbot/core/janelas.py#L182) | `arrastar_o_cliente` |  |
| `INTERVALO_DA_CONFERENCIA` | 300 s (5 min) | *novo* | FIXO | [limpeza_de_timers.py:64](blazesbot/core/limpeza_de_timers.py#L64) | `_laco` | De quanto em quanto tempo o supervisor pergunta o tamanho (só uma leitura). |
| `LIMITE_DE_NOS` | 4096 s (68 min) | *novo* | TETO | [lista_de_entidades.py:29](blazesbot/core/lista_de_entidades.py#L29) | `ler` |  |
| `INTERVALO_ENTRE_LIMPEZAS` | 3600 s (60 min) | = | FIXO | [log_limitado.py:97](blazesbot/core/log_limitado.py#L97) | `_limpar_de_tempos_em_tempos` | De quanto em quanto tempo varrer a pasta do arquivo morto. |
| `SEGUNDOS_DE_SILENCIO_ANTES_DE_COMPRIMIR` | 60 s (1 min) | = | FIXO | [log_limitado.py:105](blazesbot/core/log_limitado.py#L105) | `_esta_quieto` | Quanto tempo um arquivo precisa estar QUIETO para poder ser comprimido. |
| `TETO_DA_IDA` | 10 s | *novo* | TETO | [loot_do_boss.py:68](blazesbot/core/loot_do_boss.py#L68) | `_ir_ate_o_cadaver` | Teto da ida até o cadáver. Só para a run não prender numa ida que não chega. |
| `TETO_DA_LISTA` | 1.5 s | *novo* | TETO | [loot_pela_memoria.py:47](blazesbot/core/loot_pela_memoria.py#L47) | `catar_corpo, catar` | A lista de itens aparecer depois do evento de abrir (FaustoBot: 1.500 ms, |
| `PASSO_DA_LISTA` | 0.05 s | *novo* | PASSO | [loot_pela_memoria.py:48](blazesbot/core/loot_pela_memoria.py#L48) | `catar_corpo` |  |
| `TETO_ANTES_DE_FECHAR` | 0.4 s | *novo* | TETO | [loot_pela_memoria.py:51](blazesbot/core/loot_pela_memoria.py#L51) | `catar_corpo` | Entre os pedidos de item e o evento de fechar: o FaustoBot dá 400 ms fixos; |
| `ESPERA_DA_LEITURA` | 0.15 s | *novo* | FIXO | [mapa_grande.py:53](blazesbot/core/mapa_grande.py#L53) | `_ler_em, achar_o_cursor` | Espera depois de postar o mouse antes de ler (medido: 0,12-0,15 s bastam). |
| `PASSOS_DA_MIRA` | 10 s | *novo* | PASSO | [mapa_grande.py:55](blazesbot/core/mapa_grande.py#L55) | `mirar` | Mira: passos máximos e o que é "acertou" (unidades de mundo). |
| `ESPERA_PELO_PRIMEIRO_PASSO` | 1.2 s | *novo* | PASSO | [mapa_grande.py:63](blazesbot/core/mapa_grande.py#L63) | `clicar_ate_andar` |  |
| `PASSO_DO_PRIMEIRO_PASSO` | 0.12 s | *novo* | PASSO | [mapa_grande.py:64](blazesbot/core/mapa_grande.py#L64) | `clicar_ate_andar` |  |
| `TETO_PARA_ABRIR` | 3 s | *novo* | TETO | [mapa_grande.py:73](blazesbot/core/mapa_grande.py#L73) | `_apertar_ate` |  |
| `PASSO_PARA_ABRIR` | 0.3 s | *novo* | PASSO | [mapa_grande.py:74](blazesbot/core/mapa_grande.py#L74) | `_apertar_ate` |  |
| `TETO_DA_PROVA_DA_CAMERA` | 1 s | = | TETO | [memory.py:386](blazesbot/core/memory.py#L386) | `_esperar_o_termometro` | Teto da espera pelo termômetro depois de uma escrita na câmera. |
| `PASSO_DA_PROVA_DA_CAMERA` | 0.05 s | = | PASSO | [memory.py:387](blazesbot/core/memory.py#L387) | `_esperar_o_termometro` |  |
| `PASSO_ENTRE_MEMBROS` | 136 s (2 min) | = | PASSO | [memory.py:417](blazesbot/core/memory.py#L417) | `time_do_jogo, vida_do_time` |  |
| *literal em* `_ensure_hook_installed` | 0.05 s | = | FIXO | [mouse_shield.py:223](blazesbot/core/mouse_shield.py#L223) | `_ensure_hook_installed` | Sobe o hook uma vez. NADA aqui bloqueia o callback. |
| `ESPERA_DA_TECLA` | 0.1 s | *novo* | FIXO | [opcoes_do_damage.py:31](blazesbot/core/opcoes_do_damage.py#L31) |  | Espera entre as teclas da volta de ataque. Subiu do `hollow/combate.py` em |
| `PRAZO_MAXIMO` | 600 s (10 min) | *novo* | TETO | [pausa_de_teste.py:35](blazesbot/core/pausa_de_teste.py#L35) | `pausada, pausar` | Teto do arrendamento, em segundos. Não é medição de jogo: é o limite de quanto |
| `SEGUNDOS_PARA_A_COMIDA_SER_USADA` | 4 s | = | FIXO | [pet.py:161](blazesbot/core/pet.py#L161) | `falta_da_comida` | 1,5 -> 4,0 EM 16/09/2026: O DEFEITO NUNCA FOI CONSERTADO, SÓ ENCURTADO |
| `SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR` | 30 s | = | FIXO | [pet.py:202](blazesbot/core/pet.py#L202) | `invocar_se_caiu, deve_alimentar` | QUANTO TEMPO NO MAPA ANTES DE ALIMENTAR -- o defeito de 15 e 16/09/2026 |
| `PASSO_DA_AMOSTRA_DA_VOLTA` | 0.25 s | = | PASSO | [pet.py:222](blazesbot/core/pet.py#L222) | `_amostrar_a_volta_do_pet` |  |
| `LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS` | 15 s | = | TETO | [pet.py:381](blazesbot/core/pet.py#L381) | `a_fome_e_urgente` | QUANTO ATRASO A REFEIÇÃO AGUENTA ANTES DE FURAR O VETO DA CAVE |
| `CADENCIA_DAS_TENTATIVAS_DE_COMIDA` | 30 s | = | PASSO | [pet.py:394](blazesbot/core/pet.py#L394) | `tentativa_liberada` | Entre duas TENTATIVAS de alimentar depois de o prazo estourar. |
| `INTERVALO_MINIMO` | 30 s | = | FIXO | [petbug.py:227](blazesbot/core/petbug.py#L227) | `aplicar_patch` | Tempos |
| `SEGUNDOS_PARA_A_JANELA_ABRIR` | 10 s | = | FIXO | [petbug.py:230](blazesbot/core/petbug.py#L230) | `_abrir_o_programa` | Espera pela janela aparecer depois de lançar o programa. |
| `SEGUNDOS_PARA_O_PROGRAMA_MORRER` | 3 s | = | FIXO | [petbug.py:233](blazesbot/core/petbug.py#L233) | `aplicar_patch` | Espera o processo antigo MORRER antes de abrir o novo. Curto: é um formulário |
| `SEGUNDOS_PARA_O_LOG_CONFIRMAR` | 5 s | = | FIXO | [petbug.py:235](blazesbot/core/petbug.py#L235) | `aplicar_patch, _esperar_a_confirmacao` | Espera pela confirmação no log depois do clique. |
| `FATIA_DA_ESPERA` | 0.25 s | = | PASSO | [petbug.py:236](blazesbot/core/petbug.py#L236) | `aplicar_patch, _abrir_o_programa (+1)` |  |
| `TETO_DA_BATIDA_SEGUNDOS` | 15 s | *novo* | TETO | [presenca_do_time.py:32](blazesbot/core/presenca_do_time.py#L32) | `ler` | Quanto uma batida vale. A SAÍDA NORMAL NÃO ESPERA POR ELE: quem cai ou para |
| `CADENCIA_DO_VIGIA` | 10 s | = | PASSO | [queda_ao_acordar_a_tela.py:23](blazesbot/core/queda_ao_acordar_a_tela.py#L23) | `_vigiar` |  |
| `TETO_DO_ITEM_SUMIR` | 1.5 s | *novo* | TETO | [raridade_do_item.py:48](blazesbot/core/raridade_do_item.py#L48) | `_apagar_o_tipo, _sumiu` | Teto para o item apagado sumir da bolsa; sai no instante em que some. |
| `PASSO_DO_ITEM_SUMIR` | 0.05 s | *novo* | PASSO | [raridade_do_item.py:49](blazesbot/core/raridade_do_item.py#L49) | `_sumiu` |  |
| `PASSO_DO_VIGIA` | 3 s | *novo* | PASSO | [recarga_ao_vivo.py:51](blazesbot/core/recarga_ao_vivo.py#L51) | `rodar` |  |
| `TETO_DA_FUNCAO_VIVA` | 60 s (1 min) | *novo* | TETO | [recarga_ao_vivo.py:52](blazesbot/core/recarga_ao_vivo.py#L52) | `_esperar_funcoes_paradas` |  |
| `PASSO_DA_FUNCAO_VIVA` | 0.5 s | *novo* | PASSO | [recarga_ao_vivo.py:53](blazesbot/core/recarga_ao_vivo.py#L53) | `_esperar_funcoes_paradas` |  |
| `TETO_DA_ESPERA` | 600 s (10 min) | *novo* | TETO | [reinicio_seguro.py:45](blazesbot/core/reinicio_seguro.py#L45) | `_esperar_o_ponto_seguro` | TETO (não medido, ajustável): de quanto em quanto a espera pelo ponto seguro |
| `PASSO_DA_ESPERA` | 1 s | *novo* | PASSO | [reinicio_seguro.py:51](blazesbot/core/reinicio_seguro.py#L51) | `esperar_na_largada, _esperar_o_ponto_seguro (+1)` |  |
| `SEGUNDOS_POR_TENTATIVA_NA_FAY` | 1.8 s | = | FIXO | [stone_city.py:115](blazesbot/core/stone_city.py#L115) |  |  |
| `TETO_PARA_O_ALVO_TROCAR` | 0.35 s | = | TETO | [target_hybrid.py:703](blazesbot/core/target_hybrid.py#L703) | `esperar_o_alvo_trocar` | Teto da espera. Passado isto, a tecla nao pegou -- insistir e trabalho do |
| `PASSO_DA_CONFIRMACAO_DO_TAB` | 0.01 s | = | PASSO | [target_hybrid.py:708](blazesbot/core/target_hybrid.py#L708) | `esperar_o_alvo_trocar` | De quanto em quanto tempo perguntar. A leitura do id e UM `read_int` (~1 us): |
| `SEGUNDOS_ATE_O_ESC` | 30 s | = | FIXO | [teclado_mudo.py:103](blazesbot/core/teclado_mudo.py#L103) | `o_que_fazer` | Quanto tempo as duas teclas precisam estar mudas antes de o ESC sair. |
| `SEGUNDOS_ATE_O_RELOGIN` | 300 s (5 min) | = | FIXO | [teclado_mudo.py:114](blazesbot/core/teclado_mudo.py#L114) | `o_que_fazer` | Quanto tempo mudo até declarar queda e mandar relogar. |
| `SEGUNDOS_ENTRE_RELOGINS` | 900 s (15 min) | = | FIXO | [teclado_mudo.py:122](blazesbot/core/teclado_mudo.py#L122) | `o_que_fazer` | Espaço mínimo entre dois relogins automáticos por teclado mudo. |
| `SEGUNDOS_ENTRE_AVISOS` | 60 s (1 min) | = | FIXO | [teclado_mudo.py:272](blazesbot/core/teclado_mudo.py#L272) | `avisar` | De quanto em quanto tempo o TAB MUDO volta a falar -- 06/09/2026. |
| `PASSO_DA_AMOSTRA` | 0.05 s | *novo* | PASSO | [trilha.py:52](blazesbot/core/trilha.py#L52) | `amostrar` | 20 Hz. A leitura custa ~1 ms (`Navigator.position`, latência medida: mediana |
| `PASSO_DA_AMOSTRAGEM_DO_QUADRO` | 8 s | = | PASSO | [captura.py:38](blazesbot/core/vision/captura.py#L38) | `frame_is_blank` | De quantos em quantos pixels o `frame_is_blank` amostra o quadro. |
| `SEGUNDOS_PARA_CHEGAR` | 5 s | = | TETO | [volta_ao_ponto.py:120](blazesbot/core/volta_ao_ponto.py#L120) |  | Teto da caminhada de volta ao ponto. |
| `SEGUNDOS_SEM_PROGRESSO` | 0.6 s | *novo* | FIXO | [volta_ao_ponto.py:148](blazesbot/core/volta_ao_ponto.py#L148) | `esperar_chegar` | Sem melhorar 1 unidade nesse tempo, o clique se perdeu (ou o trecho de um |
| `PASSO_DA_CONFIRMACAO_DO_REPOUSO` | 0.2 s | *novo* | PASSO | [volta_ao_ponto.py:152](blazesbot/core/volta_ao_ponto.py#L152) | `_parado_no_ponto` | Em posição perfeita, quanto o personagem tem de seguir no ponto para valer |


## OUTROS

| tempo | atual | original | natureza | onde | função | para que serve |
|---|---|---|---|---|---|---|
| `PET_FEED_MINUTOS_MIN` | 40 s | = | FIXO | [config.py:275](blazesbot/config.py#L275) | `pet_feed_na_faixa, validate` | FAIXA FECHADA DO INTERVALO DE COMIDA (26/08/2026, decisão do usuário). |
| `PET_FEED_MINUTOS_MAX` | 60 s (1 min) | = | TETO | [config.py:276](blazesbot/config.py#L276) | `pet_feed_na_faixa, validate` |  |
| `PASSOS_DO_APP` | 20 s | **16 s** ⚠ | PASSO | [config.py:415](blazesbot/config.py#L415) | `_app_from_dict` | Linhas oferecidas na aba APP. Dezesseis cobre com folga a macro mais longa que |
| `MINIMO_DELAY_MS` | 100 s (2 min) | = | FIXO | [config.py:434](blazesbot/config.py#L434) | `segundos_para_ms, ms_para_segundos` | Espera mínima de QUALQUER campo de tempo do APP, em milissegundos. |
| `SPEED_DURACAO_SEGUNDOS` | 30 s | = | FIXO | [config.py:881](blazesbot/config.py#L881) |  | Skill de velocidade da montaria, valores do jogo. Ficam aqui e não na |
| `PASSO_DO_AO_VIVO` | 0.2 s | *novo* | PASSO | [analisar_trilha.py:48](blazesbot/tools/analisar_trilha.py#L48) | `ao_vivo` | Entre perguntas ao arquivo no `--ao-vivo` ("tem linha nova?"); não é espera do jogo. |
| *literal em* `_limpar_a_saida_anterior` | 3 s | = | FIXO | [empacotar.py:151](blazesbot/tools/empacotar.py#L151) | `_limpar_a_saida_anterior` | A pasta da entrega anterior sai ANTES de o PyInstaller começar. |
| `PASSO` | 0.5 s | = | PASSO | [gravar_cave.py:34](blazesbot/tools/gravar_cave.py#L34) | `main` |  |
| `PASSO_LENTO` | 1 s | = | PASSO | [gravar_cave.py:35](blazesbot/tools/gravar_cave.py#L35) | `passo` |  |
| `TETO_DO_PEDIDO_A_CAIXA` | 120 s (2 min) | *novo* | TETO | [juntar_conhecimento.py:44](blazesbot/tools/juntar_conhecimento.py#L44) | `_pedir` |  |
| `LIMITE_DE_COORDENADA` | 1e+06 s (16667 min) | *novo* | TETO | [juntar_conhecimento.py:46](blazesbot/tools/juntar_conhecimento.py#L46) | `_numero` | Coordenada de mapa maior que isto é lixo (os mapas medidos vão a ~±3.000 u). |
| `PASSO` | 0.25 s | = | PASSO | [ler_camera.py:50](blazesbot/tools/ler_camera.py#L50) | `run_ler_camera` | Cadência da leitura. Barata: são 8 leituras de 4 bytes por volta. |
| `SEGUNDOS_PADRAO` | 300 s (5 min) | = | TETO | [ler_camera.py:53](blazesbot/tools/ler_camera.py#L53) | `run_ler_camera` | Teto padrão, para a ferramenta fechar sozinha se você esquecer dela aberta. |
| `TETO_DO_PORTAO_DE_COMMIT` | 300 s (5 min) | = | TETO | [portao_de_commit.py:59](blazesbot/tools/portao_de_commit.py#L59) | `_rodar_a_suite` | O teto é a garantia de que um teste preso não segura o commit para sempre -- a |
| `TETO_DA_SAIDA` | 60 s (1 min) | *novo* | TETO | [relancar_o_bot.py:21](blazesbot/tools/relancar_o_bot.py#L21) | `main` |  |
| `TETO_DE_OCORRENCIAS_NO_PESO` | 100 s (2 min) | *novo* | TETO | [relatorio_ia.py:43](blazesbot/tools/relatorio_ia.py#L43) | `peso` | Teto das ocorrências de UM ponto na soma: um flood não esconde o resto. |
| `FRACAO_DE_TETO_QUE_E_PROBLEMA` | 0.2 s | *novo* | TETO | [relatorio_ia.py:48](blazesbot/tools/relatorio_ia.py#L48) | `_secao_gargalos` |  |
| `FRACAO_DO_TETO_QUE_E_FOLGA` | 0.25 s | *novo* | TETO | [relatorio_ia.py:49](blazesbot/tools/relatorio_ia.py#L49) | `_secao_gargalos` |  |
| `PASSO` | 0.1 s | = | PASSO | [vigiar_combate.py:48](blazesbot/tools/vigiar_combate.py#L48) | `run_vigiar_combate` | Cadência da leitura. É memória pura -- algumas leituras de 4 bytes por volta, |
| `SEGUNDOS_PADRAO` | 900 s (15 min) | = | TETO | [vigiar_combate.py:51](blazesbot/tools/vigiar_combate.py#L51) | `run_vigiar_combate` | Teto padrão, para a ferramenta fechar sozinha se você esquecer dela aberta. |
| `SEGUNDOS_ENTRE_ECOS` | 5 s | = | FIXO | [vigiar_combate.py:58](blazesbot/tools/vigiar_combate.py#L58) | `run_vigiar_combate` | De quanto em quanto tempo repetir uma linha que NÃO mudou. |
| `PRAZO_DA_LEITURA` | 5 s | *novo* | TETO | [web_celular.py:33](blazesbot/web_celular.py#L33) | `criar_servidor` |  |


---

## Se você mudou um tempo e deu errado

1. Ache a linha aqui pelo nome (ou pelo arquivo).
2. A coluna **ORIGINAL** com `⚠` traz o valor de referência.
3. Volte para ele no arquivo apontado pela coluna ONDE.

O ponto de restauração vive em `docs/tempos-originais.json`.

**Ele NÃO é atualizado sozinho, e isso é de propósito**: se toda geração
refotografasse os valores, o "original" seria sempre o de agora e o arquivo não
serviria para nada. Refotografar é ato deliberado:

```python
from blazesbot.core.indice_de_tempos import extrair, gravar_originais
gravar_originais(extrair())
```

Faça isso **só** quando um valor novo já estiver provado em produção e você
quiser que ele passe a ser a referência.

## O que este catálogo NÃO cobre

* **Tempo que vem da configuração** (`attack_delay`, `max_fight_seconds`,
  `time_factor`, os `delay_ms` da macro do APP): muda por conta,
  na interface, e não tem "valor original" único. Está em `blazesbot/config.py`.
* **Tempo que o JOGO impõe** (animação de montar, teleporte, efeito de poção):
  não é nosso, e o bot só pode medir.
* **Esperas calculadas** (`tick(resto)`, `tick(segundos * fator)`): o valor não
  é literal, então não há número para catalogar. Elas aparecem indiretamente,
  pelas constantes que as alimentam.

