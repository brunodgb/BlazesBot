# Constantes ajustáveis do BlazesBot

> **ARQUIVO GERADO.** Não edite à mão -- ele é reconstruído de
> `blazesbot/core/indice_de_constantes.py` e conferido por
> `tests/test_indice_de_constantes.py`. Editar aqui não muda o bot;
> muda o valor no arquivo indicado na coluna *onde*.

Para regenerar:

```
./.venv-py315/Scripts/python.exe -m blazesbot.core.indice_de_constantes
```

O *porquê* resumido vem do comentário logo acima da constante; o porquê
COMPLETO (a medição, a alternativa que reprovou, o log de produção) mora
no próprio arquivo e em `docs/decisoes/`. **Nenhum destes números é
arredondamento** -- mexer sem ler a medição é repetir um experimento que
já custou runs.

---

## Interruptores -- escolhem ENTRE CAMINHOS

São os que trocam comportamento inteiro com uma palavra. Todo caminho
desligado continua no código e testado, para que voltar atrás não seja
ligar código não testado.

| constante | valor | onde | quem lê | porquê (resumo) |
|---|---|---|---|---|
| `ACEITAR_PELA_MEMORIA` | `True` | [blazesbot/bot/aceitador_de_convite.py:108](blazesbot/bot/aceitador_de_convite.py#L108) | — | ACEITE PELA MEMÓRIA (26/11/2026): com convite anunciado por conta deste bot, |
| `BUSCAR_O_CONVITE_NA_REGIAO` | `True` | [blazesbot/bot/aceitador_de_convite.py:64](blazesbot/bot/aceitador_de_convite.py#L64) | — | A VIGIA SEM CONVITE ANUNCIADO OLHA SÓ A REGIÃO DA CAIXA (A17 passo 2 + E6, |
| `PROCURAR_O_CONVITE_LEGADO` | `False` | [blazesbot/bot/aceitador_de_convite.py:31](blazesbot/bot/aceitador_de_convite.py#L31) | team.py | — |
| `ACEITAR_ALVO_SEM_DADOS` | `True` | [blazesbot/bot/app/executor.py:364](blazesbot/bot/app/executor.py#L364) | — | TAB que TROCOU o id (≠ 0) para um alvo sem vida nem nome na memória é MOB |
| `ANDAR_SO_FORA_DE_BATALHA` | `True` | [blazesbot/bot/app/executor.py:640](blazesbot/bot/app/executor.py#L640) | coleira.py, coleira_do_ponto.py | A CAMINHADA DE VOLTA À BASE NÃO ACONTECE EM BATALHA |
| `EXIGIR_ALVO_INTEIRO` | `False` | [blazesbot/bot/app/executor.py:479](blazesbot/bot/app/executor.py#L479) | — | ALVO INTEIRO (100/100): EXIGÊNCIA REVOGADA PELO USUÁRIO -- 26/08/2026 |
| `INTERROMPER_A_MACRO_QUANDO_O_ALVO_MORRE` | `True` | [blazesbot/bot/app/executor.py:302](blazesbot/bot/app/executor.py#L302) | — | O MOB MORREU: A MACRO PARA NO MEIO E VAI PARA O PRÓXIMO |
| `LACO_SIMPLES` | `True` | [blazesbot/bot/app/executor.py:157](blazesbot/bot/app/executor.py#L157) | alvo_que_reseta.py | O QUE FICOU PARADO, E POR QUE NAO FOI APAGADO |
| `USAR_A_SAIDA_DE_BATALHA_PARA_CORTAR` | `True` | [blazesbot/bot/app/executor.py:689](blazesbot/bot/app/executor.py#L689) | — | SAIR DE BATALHA CORTA A MACRO NO MEIO |
| `USAR_A_TELA_COMO_SEGUNDA_PORTA` | `True` | [blazesbot/bot/app/executor.py:711](blazesbot/bot/app/executor.py#L711) | — | A SEGUNDA PORTA: A VIDA PELA TELA -- 26/08/2026 |
| `USAR_COMBATE_COMO_RESERVA_DE_MORTE` | `True` | [blazesbot/bot/app/executor.py:540](blazesbot/bot/app/executor.py#L540) | supervisor.py | A RESERVA: QUANDO O HP É ILEGÍVEL, QUEM RESPONDE É A FLAG DE COMBATE |
| `APRENDER_AS_BARRAS` | `True` | [blazesbot/bot/barras_do_time.py:31](blazesbot/bot/barras_do_time.py#L31) | — | INTERRUPTOR: False = sempre as barras cadastradas, como antes. |
| `CACAR_A_FASE_2` | `True` | [blazesbot/bot/bc/combat.py:106](blazesbot/bot/bc/combat.py#L106) | — | A VIRADA PARA A FASE 2 -- pedido do usuário, 24-25/10/2026 |
| `OLHAR_O_CEMETERY_GUARD_NA_TELA` | `False` | [blazesbot/bot/bc/combat.py:67](blazesbot/bot/bc/combat.py#L67) | — | A CONFERÊNCIA DO GUARDA PELA TELA (`cemetery_guard.png` depois de cada TAB). |
| `SAIR_SEM_ESPERAR_A_FLAG` | `True` | [blazesbot/bot/bc/combat.py:124](blazesbot/bot/bc/combat.py#L124) | — | BOSS MORTO, LOOT E PACOTE FEITOS: JÁ PODE SAIR, sem esperar a flag (usuário, |
| `BOSS_CEGO_MORTO_PELA_GUARDA` | `True` | [blazesbot/bot/bc/identidade_do_boss.py:59](blazesbot/bot/bc/identidade_do_boss.py#L59) | — | BOSS CEGO MORTO (Bob, 15/11/2026): com a memória sem struct do alvo, a fase 2 |
| `CONFERIR_O_BOSS_PELO_RETRATO` | `True` | [blazesbot/bot/bc/identidade_do_boss.py:44](blazesbot/bot/bc/identidade_do_boss.py#L44) | — | O RETRATO DO BOSS, A CADA TAB -- pedido do usuário, 27/10/2026 |
| `GRAVAR_TRILHA` | `True` | [blazesbot/bot/bc/mapa_bc.py:481](blazesbot/bot/bc/mapa_bc.py#L481) | mapa_hh.py, trilha.py | Grava cada coordenada dos trajetos de rota em `logs/trilha/` (`core/trilha.py`; |
| `ROTA_DA_FAY_PELO_MENOR_CAMINHO` | `True` | [blazesbot/bot/bc/rota_da_fay.py:15](blazesbot/bot/bc/rota_da_fay.py#L15) | — | False = de volta ao auto-path do jogo em todo o trecho. |
| `AJUSTE_FINO_RESPEITA_O_TETO` | `True` | [blazesbot/bot/bc/routine.py:230](blazesbot/bot/bc/routine.py#L230) | — | O 1,5 s acima NUNCA valeu: `Navigator.goto` faz `max(5.0, ...)` no teto, e o |
| `FREIO_DA_TRAVESSIA` | `True` | [blazesbot/bot/bc/routine.py:402](blazesbot/bot/bc/routine.py#L402) | — | FREIO DA TRAVESSIA (01/11/2026). `_falhar(SITUAR)` seguido de `_succeed(ATE_O_ALTAR)` |
| `REPREPARAR_A_ENTRADA_NO_DESVIO` | `False` | [blazesbot/bot/bc/routine.py:320](blazesbot/bot/bc/routine.py#L320) | — | DESVIO NA PORTA NÃO REFAZ O PREPARO (30/10/2026, padronizado com a HH). Ligado, |
| `SAIDA_A_PE` | `True` | [blazesbot/bot/bc/routine.py:341](blazesbot/bot/bc/routine.py#L341) | mapa_hh.py, routine.py | Os ~8 u do boss ao Skull Herald da saída vão A PÉ (31/10/2026, pedido do |
| `SONDAR_A_ENTRADA` | `True` | [blazesbot/bot/bc/sonda_da_entrada.py:21](blazesbot/bot/bc/sonda_da_entrada.py#L21) | — | Interruptor: desligar apaga a sonda inteira (nenhuma thread, nenhuma leitura). |
| `SONDAR_A_FLAG_DO_BOSS_MORTO` | `True` | [blazesbot/bot/bc/sonda_da_flag.py:17](blazesbot/bot/bc/sonda_da_flag.py#L17) | combat.py | Interruptor: desligar apaga a sonda inteira (nenhuma leitura extra). |
| `CAMINHO_DO_JOGO` | `True` | [blazesbot/bot/caminho_do_jogo.py:36](blazesbot/bot/caminho_do_jogo.py#L36) | — | Interruptor: False = quem chama vai direto pela reserva. |
| `GOTO_PELO_CAMINHO_DO_JOGO` | `True` | [blazesbot/bot/caminho_do_jogo.py:42](blazesbot/bot/caminho_do_jogo.py#L42) | — | TODA CAMINHADA FORA DA CAVE PELO CAMINHO DO JOGO (usuário, 21/11/2026): o |
| `PARAR_AO_CHEGAR` | `True` | [blazesbot/bot/caminho_do_jogo.py:84](blazesbot/bot/caminho_do_jogo.py#L84) | — | Chegou ao raio `perto`: um clique no próprio lugar (centro do minimapa) para o |
| `CIRCULO_POR_RAIO` | `True` | [blazesbot/bot/circulo_de_offsets.py:48](blazesbot/bot/circulo_de_offsets.py#L48) | — | True = raio por raio (1,2,3,5; em cada raio os 8 pontos); False = bússola por |
| `ATACAR_DURANTE_A_CONFIRMACAO_NO_BOSS` | `True` | [blazesbot/bot/combate.py:524](blazesbot/bot/combate.py#L524) | — | SÓ NO BOSS, e a razão é o motivo pelo qual o golpe parava |
| `DESMONTAR_FORA_DA_CAVE_SO_SEM_PET` | `True` | [blazesbot/bot/combate.py:1011](blazesbot/bot/combate.py#L1011) | rotina_de_cave.py | FORA DA CAVE, SÓ DESMONTA SE O PET NÃO ESTIVER ATIVO |
| `DESTRAVAMENTO_BATE_NO_ALVO_PROIBIDO` | `True` | [blazesbot/bot/combate.py:825](blazesbot/bot/combate.py#L825) | — | O DESTRAVAMENTO BATE NO CEMETERY GUARD? Decisao do usuario, 01/09/2026. |
| `EXIGIR_SAIR_DE_COMBATE_NOS_GUARDAS` | `True` | [blazesbot/bot/combate.py:583](blazesbot/bot/combate.py#L583) | combat.py | O CUSTO, DITO INTEIRO |
| `MODO_DE_CURA` | `'skill_em_laco'` | [blazesbot/bot/combate.py:260](blazesbot/bot/combate.py#L260) | — | O TETO É POR TENTATIVA SEM EFEITO, NÃO POR RELÓGIO |
| `SO_A_MEMORIA_DECLARA_MORTE` | `True` | [blazesbot/bot/combate.py:897](blazesbot/bot/combate.py#L897) | executor.py, zero_na_tela.py, target_hybrid.py | SÓ A MEMÓRIA DECLARA MORTE. A TELA SÓ SABE DIZER "AINDA VIVO". |
| `SO_O_ALVO_PROIBIDO_PARA_O_GOLPE` | `True` | [blazesbot/bot/combate.py:637](blazesbot/bot/combate.py#L637) | combat.py | O QUE MUDA |
| `TAB_ATE_SAIR_DE_COMBATE_NOS_GUARDAS` | `True` | [blazesbot/bot/combate.py:654](blazesbot/bot/combate.py#L654) | mapa_hh.py | O TETO DE TAB DEIXA DE BARRAR A TROCA ENQUANTO A FLAG ESTIVER ALTA. |
| `USAR_BREAK_SOUL_SO_NA_FASE_2` | `True` | [blazesbot/bot/combate.py:304](blazesbot/bot/combate.py#L304) | combat.py | BREAK SOUL -- SÓ NA SEGUNDA FASE DO BOSS |
| `USAR_IMAGEM_DA_FASE_2` | `True` | [blazesbot/bot/combate.py:919](blazesbot/bot/combate.py#L919) | combat.py | A SEGUNDA FASE DO BOSS TAMBÉM É VISTA NA TELA |
| `USAR_PORTAO_DE_NOME` | `True` | [blazesbot/bot/combate.py:865](blazesbot/bot/combate.py#L865) | target_hybrid.py | RELIGADO EM 25/08/2026 -- O NOME VOLTOU |
| `USAR_TAB_NOS_GUARDAS` | `True` | [blazesbot/bot/combate.py:686](blazesbot/bot/combate.py#L686) | combat.py, inputs.py | >>>  INTERRUPTOR DO EXPERIMENTO -- TROCA DE ALVO POR TAB NOS GUARDAS  <<< |
| `COMPRAR_PELA_MEMORIA` | `True` | [blazesbot/bot/compra_pela_memoria.py:33](blazesbot/bot/compra_pela_memoria.py#L33) | — | Caminho fora de uso vira interruptor, não comentário: False = só cliques. |
| `MEDIR_O_CONGELAMENTO` | `True` | [blazesbot/bot/congelamento.py:110](blazesbot/bot/congelamento.py#L110) | medir_o_congelamento.py | A MEDIÇÃO QUE DECIDE SE OS 15 S PODEM CAIR (26/09/2026). Nos 16 dias do |
| `CONVITE_PELO_JOGO` | `True` | [blazesbot/bot/convite_pelo_jogo.py:18](blazesbot/bot/convite_pelo_jogo.py#L18) | — | Interruptor: False volta ao convite só pelo clique na Block list. |
| `ATIVADO` | `True` | [blazesbot/bot/deletador.py:75](blazesbot/bot/deletador.py#L75) | supervisor.py, time_do_app.py, captura_pelo_jogo.py, patch_do_cliente.py, petbug.py, queda_ao_acordar_a_tela.py, captura.py | O caminho continua inteiro com ele em False -- desligado não é apagado. |
| `DIALOGO_PELA_MEMORIA` | `True` | [blazesbot/bot/dialogo_pela_memoria.py:39](blazesbot/bot/dialogo_pela_memoria.py#L39) | — | "O DIÁLOGO ABRIU?" PELA MEMÓRIA (pedido do usuário, 11/12/2026). Nos logs de |
| `CURAR_NA_ROTA` | `False` | [blazesbot/bot/fada_na_cave.py:38](blazesbot/bot/fada_na_cave.py#L38) | — | Interruptor (usuário, 10/12/2026): "nao deveria nunca curar no caminho". Ao vivo, |
| `CURA_PELO_PAINEL_DO_JOGO` | `True` | [blazesbot/bot/fada_pelo_jogo.py:38](blazesbot/bot/fada_pelo_jogo.py#L38) | — | — |
| `FAXINA_ATIVADA` | `True` | [blazesbot/bot/faxina_de_pets.py:30](blazesbot/bot/faxina_de_pets.py#L30) | — | — |
| `RESGATAR_A_FRACA` | `True` | [blazesbot/bot/fila_da_rota.py:142](blazesbot/bot/fila_da_rota.py#L142) | — | *"o ideal é apertar o jackstraw e a conta forte fazer o caminho inverso e ir lá |
| `POCAO_NA_PORTA` | `True` | [blazesbot/bot/hh/cura_entre_bosses.py:189](blazesbot/bot/hh/cura_entre_bosses.py#L189) | — | A POÇÃO NA PORTA (usuário, 22/12/2026, depois do teste de 18 runs na conta02): |
| `CATAR_EM_BATALHA_NA_DUPLA` | `True` | [blazesbot/bot/hh/dupla.py:73](blazesbot/bot/hh/dupla.py#L73) | — | LOOT EM BATALHA NA DUPLA (usuário, 25/11/2026: "como é o que mais demora para |
| `PARAR_SE_ANDAR_NA_DUPLA` | `True` | [blazesbot/bot/hh/dupla.py:56](blazesbot/bot/hh/dupla.py#L56) | — | Interruptor: False = ataca tudo que o TAB pegar na Dupla, como antes. |
| `IR_DIRETO_PARA_A_VENDA` | `True` | [blazesbot/bot/hh/entrada.py:98](blazesbot/bot/hh/entrada.py#L98) | — | IDA DIRETA PARA A VENDA (usuário, 30/11/2026): a largada SEMPRE vende primeiro e só |
| `GRAVAR_TRILHA` | `True` | [blazesbot/bot/hh/mapa_hh.py:179](blazesbot/bot/hh/mapa_hh.py#L179) | mapa_bc.py, trilha.py | Grava cada coordenada e a flag de combate dos trajetos em `logs/trilha/` |
| `SAIDA_A_PE` | `True` | [blazesbot/bot/hh/mapa_hh.py:475](blazesbot/bot/hh/mapa_hh.py#L475) | routine.py, routine.py | A SAÍDA É A PÉ (usuário, 03/11/2026), como na BC: o NPC atende com a flag alta, e |
| `ENCERRAR_COM_O_PURPLE_MORTO` | `True` | [blazesbot/bot/hh/mob_ocioso.py:63](blazesbot/bot/hh/mob_ocioso.py#L63) | — | ÚLTIMO BOSS MORTO: MOB LONGE ENCERRA A LUTA (usuário, 14/11/2026: "em HH mobs |
| `IGNORAR_OCIOSOS_NO_PURPLE` | `False` | [blazesbot/bot/hh/mob_ocioso.py:48](blazesbot/bot/hh/mob_ocioso.py#L48) | — | Interruptor: False = ataca tudo que o TAB pegar, como antes de 07/11/2026. |
| `NAO_ATACAR_LONGE` | `False` | [blazesbot/bot/hh/mob_ocioso.py:85](blazesbot/bot/hh/mob_ocioso.py#L85) | dupla.py | NO PONTO DE CADA BOSS, MOB LONGE NÃO SE ATACA (usuário, 15/11/2026: "em vez |
| `CONFIRMAR_A_COMPRA_PELO_DINHEIRO` | `False` | [blazesbot/bot/hh/vendedor.py:91](blazesbot/bot/hh/vendedor.py#L91) | — | CONFIRMAR A COMPRA PELO DINHEIRO: DESLIGADO (13/11/2026). Medido no log da |
| `ENTRAR_PELA_MEMORIA` | `True` | [blazesbot/bot/hollow/conversa.py:67](blazesbot/bot/hollow/conversa.py#L67) | — | ENTRADA DA CAVE PELA MEMÓRIA (usuário, 17/11/2026: "o hollow entre pela memória, |
| `MEDIR_A_ROLHA` | `True` | [blazesbot/bot/leitura_do_slot.py:112](blazesbot/bot/leitura_do_slot.py#L112) | vendedor.py, medir_a_rolha.py | INTERRUPTOR -- A MEDIÇÃO DA ROLHA (25/09/2026). SÓ REGISTRA, não decide nada. |
| `MONK_PELO_BREAK_POINT` | `False` | [blazesbot/bot/luta_de_cave.py:63](blazesbot/bot/luta_de_cave.py#L63) | — | 25/11/2026 (decisoes/hollow.md): desligados, o Hollow aperta a lista inteira, como a BC. |
| `ROTACAO_DO_ASSASSIN` | `True` | [blazesbot/bot/luta_de_cave.py:65](blazesbot/bot/luta_de_cave.py#L65) | — | — |
| `SOLTAR_A_TECLA_NA_HORA` | `False` | [blazesbot/bot/luta_de_cave.py:64](blazesbot/bot/luta_de_cave.py#L64) | — | — |
| `PORTAO_DE_MANA` | `True` | [blazesbot/bot/mana_da_cave.py:52](blazesbot/bot/mana_da_cave.py#L52) | — | Interruptor: False = nenhuma conta para por mana (o comportamento de antes). |
| `MEDIR_DIALOGO_PELA_MEMORIA` | `True` | [blazesbot/bot/medicao_do_dialogo.py:46](blazesbot/bot/medicao_do_dialogo.py#L46) | ui_do_jogo.py | INTERRUPTOR -- `False` desliga a medição inteira (nenhuma leitura a mais). |
| `RECLICAR_AO_PARAR` | `True` | [blazesbot/bot/navegacao.py:177](blazesbot/bot/navegacao.py#L177) | — | PAROU NA ROTA -> RE-CLICA JÁ, sem esperar o `INTERVALO_RECLIQUE` (31/10/2026). Montado, |
| `USAR_CIRCULO_DE_OFFSETS` | `False` | [blazesbot/bot/navegacao.py:275](blazesbot/bot/navegacao.py#L275) | circulo_de_offsets.py | O CÍRCULO EM SI (raios, ordem, teto) mora em `bot/circulo_de_offsets.py` |
| `USAR_PELO_JOGO` | `True` | [blazesbot/bot/pacote_de_coragem.py:83](blazesbot/bot/pacote_de_coragem.py#L83) | — | PELO JOGO (12/12/2026): os pacotes pelo TableId e `Local_Item_UseItemDispatcher:Use`, sem abrir a |
| `ABANDONA_O_ITEM_DESCONHECIDO` | `True` | [blazesbot/bot/pcp/mapa_pcp.py:404](blazesbot/bot/pcp/mapa_pcp.py#L404) | loot.py | Decisão do usuário (22/10/2026): item que NÃO está na pasta é ABANDONADO e o log |
| `ANEXAR_COM_O_BOTAO_DIREITO` | `False` | [blazesbot/bot/pcp/mapa_pcp.py:453](blazesbot/bot/pcp/mapa_pcp.py#L453) | correio.py | Anexar um item é CLICAR nele na bolsa com a janela do correio aberta. Qual |
| `CLICAR_NO_DADO` | `True` | [blazesbot/bot/pcp/mapa_pcp.py:413](blazesbot/bot/pcp/mapa_pcp.py#L413) | loot.py | Só loga o que FARIA, sem clicar. É o modo da primeira rodada ao vivo se o usuário |
| `CORREIO_ATIVADO` | `True` | [blazesbot/bot/pcp/mapa_pcp.py:432](blazesbot/bot/pcp/mapa_pcp.py#L432) | correio.py | Liga/desliga o correio INTEIRO sem apagar o caminho (interruptor, não comentário). |
| `LIMPAR_OS_VIZINHOS_DA_ARENA` | `True` | [blazesbot/bot/pcp/mapa_pcp.py:152](blazesbot/bot/pcp/mapa_pcp.py#L152) | routine.py | OS VIZINHOS DA ARENA, como o FaustoBot v2 (`PcpBot.cs`, provado lá, A MEDIR |
| `PCP_SOLO_COM_O_RESET` | `False` | [blazesbot/bot/pcp/routine.py:71](blazesbot/bot/pcp/routine.py#L71) | — | A CONTA SOLO ENTRA COM A CONTA DE RESET em time -- SÓ PARA TESTE (usuário, |
| `PEDIDOS_PELA_LUA` | `True` | [blazesbot/bot/pedido_de_entrada.py:114](blazesbot/bot/pedido_de_entrada.py#L114) | — | — |
| `PICK_MODE_PELO_JOGO` | `True` | [blazesbot/bot/pick_mode.py:75](blazesbot/bot/pick_mode.py#L75) | — | PELO JOGO PRIMEIRO (05/12/2026, do WBOT): `c2s_team_set_attrib(1, n)` pelo |
| `TIME_ANTES_DA_VIAGEM` | `True` | [blazesbot/bot/posicao_fixa.py:45](blazesbot/bot/posicao_fixa.py#L45) | supervisor.py | O TIME ANTES DA VIAGEM (usuário, 07/11/2026): *"ao começar, a primeira coisa |
| `HOLLOW_CONTA_COMO_RUN` | `False` | [blazesbot/bot/quests_do_dia.py:40](blazesbot/bot/quests_do_dia.py#L40) | routine.py | O Hollow (e o LW, que nunca contou) entra nas estatísticas como run? Usuário, |
| `REFAZER_SEM_O_CHEFE` | `True` | [blazesbot/bot/quests_do_dia.py:264](blazesbot/bot/quests_do_dia.py#L264) | — | A RUN SEM O CHEFE MORTO NÃO CONTA (usuário, 10/12/2026). Ao vivo a corrida travou |
| `MEMORIA_VETA_O_LINK` | `True` | [blazesbot/bot/rajada_de_npc.py:111](blazesbot/bot/rajada_de_npc.py#L111) | ui_do_jogo.py | A MEMÓRIA VETA O "ABRIU" (31/10/2026). Quem diz "abriu" continua sendo a |
| `PERGUNTAR_ENTRE_OS_CLIQUES` | `True` | [blazesbot/bot/rajada_de_npc.py:94](blazesbot/bot/rajada_de_npc.py#L94) | — | INTERRUPTOR -- desligar devolve a rajada cega de sempre. |
| `APRENDER_A_REGENERACAO` | `True` | [blazesbot/bot/regeneracao_aprendida.py:44](blazesbot/bot/regeneracao_aprendida.py#L44) | — | INTERRUPTOR: False = o alvo é sempre o "parar a cura" da líder, como antes. |
| `RECARGA_DO_TOKEN_PELA_MEMORIA` | `True` | [blazesbot/bot/retorno_a_cidade.py:42](blazesbot/bot/retorno_a_cidade.py#L42) | — | O GUILD TOKEN EM RECARGA, DITO PELO JOGO (30/11/2026). Com o token em recarga |
| `RETORNO_PELO_JOGO` | `True` | [blazesbot/bot/retorno_a_cidade.py:48](blazesbot/bot/retorno_a_cidade.py#L48) | — | SEM TECLA (pedido do usuário, 11/12/2026): o item sai pelo jogo |
| `CAMINHO_PROPRIO_PRIMEIRO` | `True` | [blazesbot/bot/retorno_ao_spot.py:67](blazesbot/bot/retorno_ao_spot.py#L67) | — | A rota própria (waypoints pelo minimapa) antes do caminho do jogo; False = a |
| `MAPA_GRANDE_NO_NAVIGATOR` | `False` | [blazesbot/bot/retorno_ao_spot.py:38](blazesbot/bot/retorno_ao_spot.py#L38) | navegacao.py | PASSO 4 (17/10/2026): o mapa grande com mira também no `Navigator.goto` (BC, |
| `TRECHO_PELA_MEMORIA` | `True` | [blazesbot/bot/retorno_ao_spot.py:64](blazesbot/bot/retorno_ao_spot.py#L64) | — | O trecho longo (o que abria o mapa grande) vai pela coordenada na memória; |
| `VOLTA_PELO_AUTOWALK` | `True` | [blazesbot/bot/retorno_ao_spot.py:61](blazesbot/bot/retorno_ao_spot.py#L61) | — | PELO CAMINHO DO JOGO (usuário, 15/11/2026, "AutoWalk, aprendendo"): a volta |
| `MATAR_JANELA_TRAVADA` | `True` | [blazesbot/bot/sentinela.py:178](blazesbot/bot/sentinela.py#L178) | — | INTERRUPTOR (a convenção do projeto: caminho fora de uso não vira comentário) |
| `OLHAR_A_TELA` | `True` | [blazesbot/bot/sentinela.py:240](blazesbot/bot/sentinela.py#L240) | — | O VIGIA LÊ A TELA -- religado em 11/09/2026, e o porquê do vaivém importa |
| `QUEDA_PELA_CONEXAO` | `True` | [blazesbot/bot/sentinela.py:196](blazesbot/bot/sentinela.py#L196) | — | A QUEDA PELA CONEXÃO -- o sinal sem imagem (13/12/2026) |
| `ENCERRAR_EM_100` | `True` | [blazesbot/bot/sonda_da_cura.py:33](blazesbot/bot/sonda_da_cura.py#L33) | — | Interruptor: False = cumpre os 12 s inteiros, so medindo. |
| `POCAO_PARA_NO_MINIMO` | `True` | [blazesbot/bot/sonda_da_cura.py:43](blazesbot/bot/sonda_da_cura.py#L43) | combate.py | Interruptor (07/11/2026): True = quem passa `parar_em` (a pocao da entrada, |
| `SONDAR_A_CURA` | `True` | [blazesbot/bot/sonda_da_cura.py:30](blazesbot/bot/sonda_da_cura.py#L30) | — | Interruptor (01/11/2026): False = ctx.tick(segundos), identico a antes. |
| `DERRUBAR_A_FADA_SOZINHA` | `True` | [blazesbot/bot/sozinho.py:50](blazesbot/bot/sozinho.py#L50) | — | A Fada sozinha é derrubada mesmo sem a opção do líder (pedido do usuário). |
| `LANCAR_PELO_CLIENT_BAT` | `False` | [blazesbot/bot/supervisor.py:146](blazesbot/bot/supervisor.py#L146) | config.py | O BOT ABRE O client.exe ELE MESMO (07/10/2026, pedido do usuário), fazendo o |
| `SAIR_DO_TIME_PELO_JOGO` | `True` | [blazesbot/bot/team.py:94](blazesbot/bot/team.py#L94) | — | Sair do time pelo jogo (`_sair_pelo_jogo`); o menu do retrato fica de reserva. |
| `ATIVADO` | `True` | [blazesbot/bot/time_do_app.py:104](blazesbot/bot/time_do_app.py#L104) | deletador.py, supervisor.py, captura_pelo_jogo.py, patch_do_cliente.py, petbug.py, queda_ao_acordar_a_tela.py, captura.py | INTERRUPTOR |
| `CONVIDA_QUEM_LIDERA_NO_JOGO` | `True` | [blazesbot/bot/time_do_app.py:112](blazesbot/bot/time_do_app.py#L112) | — | QUEM CONVIDA É QUEM LIDERA O TIME NO JOGO (usuário, 26/11/2026): só o criador |
| `ESPERAR_O_TIME_COMPLETO_NO_ARRANQUE` | `False` | [blazesbot/bot/time_do_app.py:127](blazesbot/bot/time_do_app.py#L127) | supervisor.py | Ligada: só convida com TODOS online, sem teto (~10 min parado em 16/10/2026, |
| `CONFIRMAR_CHEGADA_POR_COORDENADA` | `False` | [blazesbot/bot/ui_do_jogo.py:388](blazesbot/bot/ui_do_jogo.py#L388) | — | INTERRUPTOR: a coordenada do painel CONFIRMA a chegada? |
| `REGIAO_DO_DIALOGO_PRIMEIRO` | `True` | [blazesbot/bot/ui_do_jogo.py:520](blazesbot/bot/ui_do_jogo.py#L520) | — | "O DIÁLOGO ABRIU?" OLHA ONDE ELE ABRIU DA ÚLTIMA VEZ (13/10/2026). É a pergunta |
| `VENDER_PELA_MEMORIA` | `True` | [blazesbot/bot/venda_pela_memoria.py:43](blazesbot/bot/venda_pela_memoria.py#L43) | — | Caminho fora de uso vira interruptor, não comentário: False = só cliques. |
| `CONFERIR_A_JANELA_ANTES_DE_REABRIR` | `True` | [blazesbot/bot/vendedor.py:315](blazesbot/bot/vendedor.py#L315) | — | Confere janela aberta/caixa precisa ANTES de clicar no NPC: em 1280x720 o Rich |
| `CONFERIR_SLOT_VAZIO` | `False` | [blazesbot/bot/vendedor.py:248](blazesbot/bot/vendedor.py#L248) | leitura_do_slot.py | INTERRUPTOR -- A CONFERÊNCIA DE SLOT VAZIO ESTÁ DESLIGADA (decisão do usuário, |
| `PARAR_COM_O_SLOT_INICIAL_VAZIO` | `True` | [blazesbot/bot/vendedor.py:255](blazesbot/bot/vendedor.py#L255) | leitura_do_slot.py, config.py | PARADA PELO SLOT INICIAL (usuário, 01/11/2026): a cada passada, ANTES do 1º |
| `PARAR_NA_PASSADA_QUE_NAO_VENDEU` | `True` | [blazesbot/bot/vendedor.py:305](blazesbot/bot/vendedor.py#L305) | config.py | Passada com a janela ABERTA em que o Sell falhou 3/3 encerra a venda |
| `PARAR_SO_SE_A_IMAGEM_PAROU` | `True` | [blazesbot/bot/vendedor.py:311](blazesbot/bot/vendedor.py#L311) | — | ... mas só quando a IMAGEM do slot também ficou parada (01/11/2026). Medido no |
| `MORTE_PELA_TELA_COM_MEMORIA_MUDA` | `True` | [blazesbot/bot/zero_na_tela.py:23](blazesbot/bot/zero_na_tela.py#L23) | — | Interruptor: False = a tela nunca declara morte, como antes de 07/11/2026. |
| `ESCOLHER_A_SINCRONIA_DO_TIME` | `True` | [blazesbot/config.py:515](blazesbot/config.py#L515) | — | O padrão mantém o comportamento atual para times já configurados. |
| `HH_COM_A_FADA` | `False` | [blazesbot/config.py:964](blazesbot/config.py#L964) | — | A HH COM A FADA SAIU (06/10/2026). Pedido do usuário: *"Happiness Hall será |
| `MODO_FADA_DA_HH` | `'fada'` | [blazesbot/config.py:956](blazesbot/config.py#L956) | routine.py, supervisor.py | — |
| `MODO_PADRAO_DO_TIME` | `'copiar'` | [blazesbot/config.py:516](blazesbot/config.py#L516) | — | — |
| `MODO_SOLO_DA_HH` | `'solo'` | [blazesbot/config.py:955](blazesbot/config.py#L955) | — | Os dois modos de reset da HH. A cave não renasce sozinha -- regra do jogo. |
| `TROCAR_O_ALVO_QUE_NAO_PERDE_VIDA` | `True` | [blazesbot/core/alvo_que_reseta.py:54](blazesbot/core/alvo_que_reseta.py#L54) | — | — |
| `CONTAR_DESDE_A_ULTIMA_LIMPEZA` | `True` | [blazesbot/core/cadencia_da_bolsa.py:55](blazesbot/core/cadencia_da_bolsa.py#L55) | — | A RÉGUA "DESDE A ÚLTIMA" -- 30/09/2026 (S10-04 da auditoria, decisão do |
| `NAO_LIMPAR_DUAS_VEZES_NA_MESMA_VOLTA` | `True` | [blazesbot/core/cadencia_da_bolsa.py:43](blazesbot/core/cadencia_da_bolsa.py#L43) | — | Interruptor do piso do conserto -- 06/09/2026. |
| `ATIVADA` | `True` | [blazesbot/core/calibracao.py:82](blazesbot/core/calibracao.py#L82) | routine.py, vendedor.py | INTERRUPTOR |
| `ATIVADO` | `True` | [blazesbot/core/captura_pelo_jogo.py:28](blazesbot/core/captura_pelo_jogo.py#L28) | deletador.py, supervisor.py, time_do_app.py, patch_do_cliente.py, petbug.py, queda_ao_acordar_a_tela.py, captura.py | — |
| `CENSO_DE_MOBS` | `True` | [blazesbot/core/censo_de_mobs.py:42](blazesbot/core/censo_de_mobs.py#L42) | — | Interruptor: False = não lê nem grava nada. |
| `USE_FAUSTO_LOGIC` | `True` | [blazesbot/core/client_gate.py:77](blazesbot/core/client_gate.py#L77) | ui_service.py, compra_pela_memoria.py, dialogo_pela_memoria.py, entrada.py, entrada.py, pedido_de_entrada.py, retorno_a_cidade.py, team.py, time_do_app.py, venda_pela_memoria.py, bolsa_pela_memoria.py, hotbar.py, janelas_da_ui.py, raridade_do_item.py, teclas_do_jogo.py, time_pelo_jogo.py | Feature flag |
| `MEDIR_A_CORRIDA` | `False` | [blazesbot/core/coleira_do_ponto.py:88](blazesbot/core/coleira_do_ponto.py#L88) | — | A MEDIÇÃO DA CORRIDA, DESLIGADA (achado A8, 27/09/2026). Uma linha INFO por |
| `COLETA_ATIVADA` | `True` | [blazesbot/core/coleta_de_pets.py:78](blazesbot/core/coleta_de_pets.py#L78) | — | INTERRUPTOR: desligado, nenhum cliente novo recebe o desvio nem a limpeza. O |
| `LIMPEZA_DA_CORRENTE_ATIVADA` | `True` | [blazesbot/core/corrente_de_timers.py:57](blazesbot/core/corrente_de_timers.py#L57) | — | — |
| `TELEMETRIA_LIGADA` | `True` | [blazesbot/core/cronometro.py:86](blazesbot/core/cronometro.py#L86) | instrumentacao.py | O INTERRUPTOR |
| `MENOR_CAMINHO_PRIMEIRO` | `True` | [blazesbot/core/desvio_de_mobs.py:97](blazesbot/core/desvio_de_mobs.py#L97) | — | MENOR CAMINHO PRIMEIRO, DESVIO DEPOIS (usuário, 26/11/2026): "o caminho ideal |
| `PELA_BORDA` | `True` | [blazesbot/core/desvio_de_mobs.py:77](blazesbot/core/desvio_de_mobs.py#L77) | — | PELA BORDA DA ILHA (usuário, 08/11/2026): *"passar mais pela borda da ilha até |
| `PERIGO_PELO_MAIOR` | `True` | [blazesbot/core/desvio_de_mobs.py:87](blazesbot/core/desvio_de_mobs.py#L87) | — | PERIGO PELO MAIOR, NÃO PELA SOMA: o censo guardava mob por id e o id muda a cada |
| `ROTA_SEGURA` | `True` | [blazesbot/core/desvio_de_mobs.py:48](blazesbot/core/desvio_de_mobs.py#L48) | — | Interruptor: False = nunca planeja (a volta é só pelo auto-path do jogo). |
| `LIGADO` | `True` | [blazesbot/core/diagnostico_fino.py:30](blazesbot/core/diagnostico_fino.py#L30) | aceitador_de_convite.py, combat.py, laco.py, manutencao.py, instrumentar_clique.py, sentinela.py, supervisor.py, config.py, envio_de_conhecimento.py, log_limitado.py, login_pelo_lua.py, empacotar.py | — |
| `ENVIAR_CONHECIMENTO` | `True` | [blazesbot/core/envio_de_conhecimento.py:40](blazesbot/core/envio_de_conhecimento.py#L40) | — | Interruptor: False = não envia nada. |
| `PRENDER_A_TECLA` | `True` | [blazesbot/core/esconder_jogadores.py:68](blazesbot/core/esconder_jogadores.py#L68) | — | A TECLA PRESA PARA SEMPRE -- o caminho do patcher, trazido em 07/09/2026 |
| `SEGURAR_ATIVADO` | `False` | [blazesbot/core/esconder_jogadores.py:86](blazesbot/core/esconder_jogadores.py#L86) | petbug.py | INTERRUPTOR DO F12 PRESO -- DESLIGADO EM 19/08/2026 |
| `ESTRATEGIAS_ADAPTATIVAS` | `True` | [blazesbot/core/estrategias.py:50](blazesbot/core/estrategias.py#L50) | — | Interruptor: False = `vale` sempre diz sim (as médias seguem sendo anotadas). |
| `FPS_ATIVADO` | `True` | [blazesbot/core/fps_do_cliente.py:109](blazesbot/core/fps_do_cliente.py#L109) | — | INTERRUPTOR DE TOPO, no idioma do pet bug: isto ESCREVE NO CÓDIGO do jogo. |
| `PAGINA_PELO_JOGO` | `True` | [blazesbot/core/hotbar.py:102](blazesbot/core/hotbar.py#L102) | — | PERGUNTAR ANTES DE AGIR (14/12/2026): o jogo diz qual página está visível |
| `SKILL_PELO_JOGO` | `True` | [blazesbot/core/hotbar.py:190](blazesbot/core/hotbar.py#L190) | — | SKILL SEM TECLA (pedido do usuário, 11/12/2026) |
| `CONFERIR_A_JANELA_ANTES_DE_ENVIAR` | `True` | [blazesbot/core/inputs.py:326](blazesbot/core/inputs.py#L326) | — | INTERRUPTOR. Desligar volta ao comportamento anterior (mandar sem conferir), e |
| `HOVER_POSTADO` | `True` | [blazesbot/core/inputs.py:202](blazesbot/core/inputs.py#L202) | — | O HOVER (Pick Mode do APP) POSTADO -- 30/09/2026, S01-08 da auditoria; o |
| `MODO_DE_CLIQUE` | `'postmessage_puro'` | [blazesbot/core/inputs.py:149](blazesbot/core/inputs.py#L149) | ui_service.py, instrumentar_clique.py, teste_do_cursor.py | INTERRUPTOR DO MODO DE CLIQUE |
| `MODO_DE_TECLA` | `'postmessage'` | [blazesbot/core/inputs.py:193](blazesbot/core/inputs.py#L193) | injecao_de_texto.py, teclado_win32.py | INTERRUPTOR DO TECLADO -- "sendmessage" \| "postmessage" |
| `TIRAR_O_CURSOR_DO_MINIMAPA` | `True` | [blazesbot/core/inputs.py:241](blazesbot/core/inputs.py#L241) | tab_direto.py | Depois de um clique de ANDAR (`right_click(repetir=False)`), leva o cursor |
| `USAR_MOUSE_SHIELD` | `False` | [blazesbot/core/inputs.py:81](blazesbot/core/inputs.py#L81) | gerente.py, instrumentar_clique.py, teste_do_cursor.py | INTERRUPTOR DO MOUSE SHIELD |
| `INSTRUMENTAR_O_PACOTE_INTEIRO` | `True` | [blazesbot/core/instrumentacao.py:78](blazesbot/core/instrumentacao.py#L78) | — | O INTERRUPTOR |
| `SENTADO_PELA_ACAO` | `True` | [blazesbot/core/leituras_de_classe.py:36](blazesbot/core/leituras_de_classe.py#L36) | — | A ação atual do personagem, do jeito do tratador da tecla X (SitOrStand) no |
| `LIMPAR_AVISOS` | `True` | [blazesbot/core/limpeza_de_avisos.py:17](blazesbot/core/limpeza_de_avisos.py#L17) | — | INTERRUPTOR -- `False` não apaga nada. |
| `LIMPEZA_ATIVADA` | `True` | [blazesbot/core/limpeza_de_timers.py:58](blazesbot/core/limpeza_de_timers.py#L58) | — | — |
| `COMPRIMIR_ARQUIVO_MORTO` | `True` | [blazesbot/core/log_limitado.py:122](blazesbot/core/log_limitado.py#L122) | — | O arquivo morto de DIAS ANTERIORES é comprimido. Medido no arquivo da noite de |
| `ENTRAR_PELO_LUA` | `True` | [blazesbot/core/login_pelo_lua.py:32](blazesbot/core/login_pelo_lua.py#L32) | login.py | AGE: seleciona e entra pelo jogo; a imagem vira reserva. LIGADO em 07/12/2026 |
| `LER_A_SELECAO_PELO_LUA` | `True` | [blazesbot/core/login_pelo_lua.py:29](blazesbot/core/login_pelo_lua.py#L29) | login.py | Só LÊ e o login registra no log, ao lado do clique por imagem (medição). |
| `SERVIDOR_PELO_LUA` | `True` | [blazesbot/core/login_pelo_lua.py:109](blazesbot/core/login_pelo_lua.py#L109) | login.py | A LISTA DE SERVIDORES pelo texto da própria lista (07/12/2026, conta17): |
| `PEGAR_LOOT_PELA_MEMORIA` | `True` | [blazesbot/core/loot_pela_memoria.py:43](blazesbot/core/loot_pela_memoria.py#L43) | loot_do_boss.py | Interruptor: False = o catador segue só pelos cliques. |
| `LUGAR_PELO_JOGO` | `True` | [blazesbot/core/lugar_pelo_jogo.py:38](blazesbot/core/lugar_pelo_jogo.py#L38) | — | Interruptor: False = ninguém pergunta ao jogo; tudo volta a ser a memória. |
| `MAPA_PELA_MEMORIA` | `True` | [blazesbot/core/mapa_grande.py:84](blazesbot/core/mapa_grande.py#L84) | — | MAPA ABERTO PELA MEMÓRIA (21/10/2026, ao vivo em 8 clientes, M apertado ~40x): |
| `USAR_O_MAPA_GRANDE` | `True` | [blazesbot/core/mapa_grande.py:43](blazesbot/core/mapa_grande.py#L43) | retorno_ao_spot.py | Interruptor geral: desligado, quem usa volta ao caminho antigo. |
| `VARREDURA_POR_ASSINATURA` | `True` | [blazesbot/core/mapa_grande.py:46](blazesbot/core/mapa_grande.py#L46) | — | Candidatas do cursor pela assinatura da SSO no heap privado (~1,5 s); False |
| `EXIGIR_VIDA_MAXIMA_DE_MOB` | `True` | [blazesbot/core/memory.py:584](blazesbot/core/memory.py#L584) | diagnostico_do_alvo.py | INTERRUPTOR. Desligado, volta ao teste antigo (`hp <= max_hp`) e o fantasma |
| `USAR_BANDEIRA_DO_F12` | `True` | [blazesbot/core/memory.py:215](blazesbot/core/memory.py#L215) | — | O F12 PRESO -- a metade do patcher que era conferivel SO OLHANDO A TELA |
| `USAR_PAINEL_POR_MEMORIA` | `True` | [blazesbot/core/memory.py:673](blazesbot/core/memory.py#L673) | — | ESTADO DE PAINEL DE UI POR MEMÓRIA -- o que sobreviveu ao campo |
| `USAR_REGIOES_QUENTES` | `True` | [blazesbot/core/memory.py:486](blazesbot/core/memory.py#L486) | — | REGIÕES QUENTES -- a rota que fecha os 38% que o array de entidades perde |
| `MODO_DESCONHECIDO` | `'O personagem morreu'` | [blazesbot/core/mortes.py:44](blazesbot/core/mortes.py#L44) | — | — |
| `ATIVADO` | `True` | [blazesbot/core/patch_do_cliente.py:145](blazesbot/core/patch_do_cliente.py#L145) | deletador.py, supervisor.py, time_do_app.py, captura_pelo_jogo.py, petbug.py, queda_ao_acordar_a_tela.py, captura.py | INTERRUPTOR |
| `INVOCAR_O_PET_A_PE` | `True` | [blazesbot/core/pet.py:285](blazesbot/core/pet.py#L285) | — | Invoca o pet caído nos pontos em que o personagem já está a pé (03/11/2026). A |
| `MEDIR_A_VOLTA_DO_PET` | `True` | [blazesbot/core/pet.py:220](blazesbot/core/pet.py#L220) | medir_a_volta_do_pet.py | INTERRUPTOR -- A MEDIÇÃO DA VOLTA DO PET (25/09/2026). SÓ REGISTRA. |
| `ATIVADO` | `False` | [blazesbot/core/petbug.py:125](blazesbot/core/petbug.py#L125) | deletador.py, supervisor.py, time_do_app.py, captura_pelo_jogo.py, patch_do_cliente.py, queda_ao_acordar_a_tela.py, captura.py | DESLIGADO EM 07/09/2026 -- o bot passou a fazer isto sozinho |
| `NOVA_INSTANCIA_SEMPRE` | `True` | [blazesbot/core/petbug.py:218](blazesbot/core/petbug.py#L218) | — | INSTÂNCIA NOVA A CADA APLICAÇÃO -- 07/09/2026 |
| `FILTRAR_PICO_DE_POSICAO` | `True` | [blazesbot/core/posicao.py:25](blazesbot/core/posicao.py#L25) | — | INTERRUPTOR -- `False` devolve a leitura crua, como antes. |
| `ATIVADO` | `True` | [blazesbot/core/queda_ao_acordar_a_tela.py:22](blazesbot/core/queda_ao_acordar_a_tela.py#L22) | deletador.py, supervisor.py, time_do_app.py, captura_pelo_jogo.py, patch_do_cliente.py, petbug.py, captura.py | — |
| `ANOTAR_O_ITEM_DO_JOGO` | `True` | [blazesbot/core/raridade_do_item.py:37](blazesbot/core/raridade_do_item.py#L37) | — | W4, deletador por TableId (13/12/2026): anota no log o item do jogo sob cada |
| `APAGAR_PELO_JOGO` | `True` | [blazesbot/core/raridade_do_item.py:44](blazesbot/core/raridade_do_item.py#L44) | — | Passo 3: apaga pelo jogo (`uiItemDeleteItem(obj)`, o que o Ok da caixa chama) |
| `FILTRO_DE_COR_PELO_JOGO` | `True` | [blazesbot/core/raridade_do_item.py:33](blazesbot/core/raridade_do_item.py#L33) | — | — |
| `LISTAR_PELO_JOGO` | `True` | [blazesbot/core/raridade_do_item.py:40](blazesbot/core/raridade_do_item.py#L40) | — | Passo 2 do W4: com o mapa aprendido, lista pelo jogo o que apagaria na bolsa |
| `RECARGA_AO_VIVO` | `True` | [blazesbot/core/recarga_ao_vivo.py:50](blazesbot/core/recarga_ao_vivo.py#L50) | — | — |
| `RECICLAR_O_CHAT` | `True` | [blazesbot/core/reciclagem_do_chat.py:45](blazesbot/core/reciclagem_do_chat.py#L45) | — | Interruptor: False = o chat volta a acumular (o vazamento original). |
| `RELOGIO_FINO` | `True` | [blazesbot/core/relogio_fino.py:19](blazesbot/core/relogio_fino.py#L19) | — | INTERRUPTOR -- `False` deixa o período padrão do Windows. |
| `ANOTAR_O_REVIVER` | `True` | [blazesbot/core/reviver_pelo_jogo.py:29](blazesbot/core/reviver_pelo_jogo.py#L29) | — | — |
| `REVIVER_PELO_JOGO` | `True` | [blazesbot/core/reviver_pelo_jogo.py:30](blazesbot/core/reviver_pelo_jogo.py#L30) | — | — |
| `MIRAR_PELO_JOGO` | `True` | [blazesbot/core/tab_pelo_jogo.py:36](blazesbot/core/tab_pelo_jogo.py#L36) | — | Interruptor: False = o APP volta a alinhar no alvo do líder só por TAB. |
| `NOME_DO_ALVO_PELO_JOGO` | `True` | [blazesbot/core/tab_pelo_jogo.py:38](blazesbot/core/tab_pelo_jogo.py#L38) | — | Interruptor: False = o nome do alvo volta a vir só da memória. |
| `TAB_PELO_JOGO` | `True` | [blazesbot/core/tab_pelo_jogo.py:34](blazesbot/core/tab_pelo_jogo.py#L34) | — | Interruptor: False = todo TAB volta a ser tecla. |
| `AJUSTAR_O_JOGO` | `True` | [blazesbot/core/teclas_do_jogo.py:41](blazesbot/core/teclas_do_jogo.py#L41) | — | Interruptores (14/12/2026): False = o bot deixa o Keys Setting como está / |
| `CONFERIR_AS_TECLAS` | `True` | [blazesbot/core/teclas_do_jogo.py:38](blazesbot/core/teclas_do_jogo.py#L38) | — | — |
| `TECLAS_PELO_JOGO` | `True` | [blazesbot/core/teclas_do_jogo.py:42](blazesbot/core/teclas_do_jogo.py#L42) | — | — |
| `GRAVAR_TRILHA` | `True` | [blazesbot/core/trilha.py:47](blazesbot/core/trilha.py#L47) | mapa_bc.py, mapa_hh.py | INTERRUPTOR -- `False` desliga a gravação inteira (nenhuma thread, nenhum arquivo). |
| `ESTANCAR_O_VAZAMENTO` | `True` | [blazesbot/core/vazamento_do_chat.py:56](blazesbot/core/vazamento_do_chat.py#L56) | — | Interruptores: False = o cliente volta a vazar / as órfãs ficam onde estão. |
| `LIMPAR_AS_ORFAS` | `True` | [blazesbot/core/vazamento_do_chat.py:57](blazesbot/core/vazamento_do_chat.py#L57) | — | — |
| `CONFERIR_A_VERSAO` | `True` | [blazesbot/core/versao_do_cliente.py:23](blazesbot/core/versao_do_cliente.py#L23) | — | — |
| `USAR_OFFSET_FIXO_DA_BARRA` | `True` | [blazesbot/core/vision/barra.py:259](blazesbot/core/vision/barra.py#L259) | __init__.py | INTERRUPTOR: o offset fixo é a régua; a âncora azul é a reserva |
| `RECLICAR_A_CAMINHADA` | `True` | [blazesbot/core/volta_ao_ponto.py:138](blazesbot/core/volta_ao_ponto.py#L138) | executor.py | A CADA CLIQUE DE ANDAR, CONFERIR; SE NÃO ANDOU PARA LÁ, REPETIR -- 16/10/2026 |
| `CLIQUE_NA_ROTA` | `True` | [blazesbot/core/zones.py:290](blazesbot/core/zones.py#L290) | — | O clique de andar mira num ponto EM CIMA DA POLILINHA DA ROTA (pure pursuit), |
| `LINHA_EXATA` | `True` | [blazesbot/core/zones.py:307](blazesbot/core/zones.py#L307) | — | ROTA EM LINHA RETA É SEGUIDA À RISCA (usuário, 01/11/2026: "sempre rodou perfeitamente, |
| `PORTA_DO_CELULAR` | `True` | [blazesbot/web_celular.py:31](blazesbot/web_celular.py#L31) | — | — |

---

## Números medidos -- tolerância, limiar, teto, cadência

1719 constantes, agrupadas por arquivo.

| constante | valor | onde | quem lê | porquê (resumo) |
|---|---|---|---|---|
| `CADENCIA_DO_DESBLOQUEIO` | `10.0` | [blazesbot/bot/aceitador_de_convite.py:54](blazesbot/bot/aceitador_de_convite.py#L54) | — | Convite anunciado que não chega: confere a Block list nesta cadência, não a cada |
| `CAIXA_ABERTA_RVA` | `15524796` | [blazesbot/bot/aceitador_de_convite.py:111](blazesbot/bot/aceitador_de_convite.py#L111) | — | client.exe + RVA: 1 com caixa de confirmação na tela (FaustoBot v2, |
| `CONFERENCIAS_ANTES_DO_CANCEL` | `6` | [blazesbot/bot/aceitador_de_convite.py:115](blazesbot/bot/aceitador_de_convite.py#L115) | — | Conferências seguidas (uma por `cooldown`) com a caixa aberta e sem anúncio antes |
| `INVITE_TEMPLATE` | `'state_team_invite.png'` | [blazesbot/bot/aceitador_de_convite.py:29](blazesbot/bot/aceitador_de_convite.py#L29) | team.py | — |
| `INVITE_TEXT_TEMPLATE` | `'state_team_invite_texto.png'` | [blazesbot/bot/aceitador_de_convite.py:30](blazesbot/bot/aceitador_de_convite.py#L30) | team.py | — |
| `INVITE_THRESHOLD` | `0.8` | [blazesbot/bot/aceitador_de_convite.py:32](blazesbot/bot/aceitador_de_convite.py#L32) | team.py, janelas_abertas.py | — |
| `MAX_CLIQUES_DE_ACEITE` | `5` | [blazesbot/bot/aceitador_de_convite.py:50](blazesbot/bot/aceitador_de_convite.py#L50) | team.py | Quantas vezes clicar no Ok para o MESMO convite anunciado -- SÓ NO MODO APP. |
| `VOLTAS_ATE_A_TELA_INTEIRA` | `10` | [blazesbot/bot/aceitador_de_convite.py:66](blazesbot/bot/aceitador_de_convite.py#L66) | — | — |
| `PASSO_DO_ACEITE_CONTINUO` | `0.5` | [blazesbot/bot/aceite_continuo.py:28](blazesbot/bot/aceite_continuo.py#L28) | — | Ler o time pela memória a cada fatia de espera seria desperdício; meio segundo |
| `DISPAROS_ATE_O_AVISO` | `3` | [blazesbot/bot/alvo_parado.py:76](blazesbot/bot/alvo_parado.py#L76) | — | A partir de quantos disparos seguidos sem progresso o log avisa em WARNING. |
| `LIMITE_DO_MOB_NA_HH` | `5.0` | [blazesbot/bot/alvo_parado.py:73](blazesbot/bot/alvo_parado.py#L73) | mob_ocioso.py | A HH usa 3 s para o MOB sem perder vida (usuário, 07/11/2026): acima do p99 |
| `LIMITE_SEM_PERDER_VIDA` | `5.0` | [blazesbot/bot/alvo_parado.py:63](blazesbot/bot/alvo_parado.py#L63) | — | O número do USUÁRIO (30/09/2026): *"se em 5 segundos não perdeu vida"*. |
| `ALCANCE_DO_AJUSTE` | `55` | [blazesbot/bot/andador_de_cave.py:67](blazesbot/bot/andador_de_cave.py#L67) | conversa_com_npc.py, viagem.py, andador.py | `FUN_0047dd00`: só ajusta a até 55 m; parado por mais de 1 s, desiste. |
| `ALCANCE_DO_MINIMAPA` | `61` | [blazesbot/bot/andador_de_cave.py:78](blazesbot/bot/andador_de_cave.py#L78) | corrida_na_rota.py, fila_da_rota.py, mapa_hh.py, coords.py, zones.py | `FUN_0047b31c`: o minimapa só leva a menos de 61 m. |
| `CLIQUES_DE_ZOOM_OUT` | `3` | [blazesbot/bot/andador_de_cave.py:100](blazesbot/bot/andador_de_cave.py#L100) | — | `StartChecks`: os cliques das rotas valem 1 px por metro, só no zoom out máximo. |
| `DISTANCIA_PARA_RECUPERAR_PELO_MAPA` | `30` | [blazesbot/bot/andador_de_cave.py:93](blazesbot/bot/andador_de_cave.py#L93) | — | — |
| `ESPERA_DA_JANELA_RESTAURADA` | `1.0` | [blazesbot/bot/andador_de_cave.py:102](blazesbot/bot/andador_de_cave.py#L102) | — | — |
| `ESPERA_DA_SKILL_DE_VELOCIDADE` | `0.15` | [blazesbot/bot/andador_de_cave.py:72](blazesbot/bot/andador_de_cave.py#L72) | viagem.py, fluxo.py, routine.py | Depois de apertar a skill de velocidade, antes de sair correndo. |
| `ESPERA_DEPOIS_DO_CLIQUE_NO_MINIMAPA` | `0.5` | [blazesbot/bot/andador_de_cave.py:60](blazesbot/bot/andador_de_cave.py#L60) | — | — |
| `ESPERA_DO_DESCANSO_DO_CURSOR` | `0.05` | [blazesbot/bot/andador_de_cave.py:48](blazesbot/bot/andador_de_cave.py#L48) | — | — |
| `ESPERA_DO_MAPA_GRANDE` | `0.5` | [blazesbot/bot/andador_de_cave.py:51](blazesbot/bot/andador_de_cave.py#L51) | — | `UiTiming.Delay` do FaustoBot: do cursor no ponto até o clique no mapa grande. |
| `ESPERA_ENTRE_CLIQUES_DE_ZOOM_OUT` | `0.15` | [blazesbot/bot/andador_de_cave.py:101](blazesbot/bot/andador_de_cave.py#L101) | — | — |
| `ESPERA_ENTRE_OS_NOS` | `0.05` | [blazesbot/bot/andador_de_cave.py:85](blazesbot/bot/andador_de_cave.py#L85) | — | — |
| `ESPERA_ENTRE_PRIMEIROS_CLIQUES` | `0.3` | [blazesbot/bot/andador_de_cave.py:88](blazesbot/bot/andador_de_cave.py#L88) | — | — |
| `ESPERA_ENTRE_RECUPERACOES` | `0.3` | [blazesbot/bot/andador_de_cave.py:87](blazesbot/bot/andador_de_cave.py#L87) | — | — |
| `ESPERA_NO_FIM_DA_ROTA` | `0.15` | [blazesbot/bot/andador_de_cave.py:86](blazesbot/bot/andador_de_cave.py#L86) | — | — |
| `FALHAS_POR_NO` | `5` | [blazesbot/bot/andador_de_cave.py:89](blazesbot/bot/andador_de_cave.py#L89) | — | — |
| `FOLGA_DO_ULTIMO_NO` | `1` | [blazesbot/bot/andador_de_cave.py:97](blazesbot/bot/andador_de_cave.py#L97) | — | — |
| `LIMIAR_PARADO_NA_CHEGADA` | `0.25` | [blazesbot/bot/andador_de_cave.py:82](blazesbot/bot/andador_de_cave.py#L82) | — | — |
| `LIMIAR_PARADO_NO_AJUSTE` | `1` | [blazesbot/bot/andador_de_cave.py:73](blazesbot/bot/andador_de_cave.py#L73) | — | — |
| `METROS_POR_SEGUNDO` | `2.0` | [blazesbot/bot/andador_de_cave.py:64](blazesbot/bot/andador_de_cave.py#L64) | corrida_na_rota.py | — |
| `METROS_POR_SEGUNDO_NO_NO` | `3.0` | [blazesbot/bot/andador_de_cave.py:83](blazesbot/bot/andador_de_cave.py#L83) | — | — |
| `PASSO_ANDANDO_NO_AJUSTE` | `0.2` | [blazesbot/bot/andador_de_cave.py:75](blazesbot/bot/andador_de_cave.py#L75) | — | — |
| `PASSO_DE_ACOMPANHAR` | `0.02` | [blazesbot/bot/andador_de_cave.py:56](blazesbot/bot/andador_de_cave.py#L56) | — | — |
| `PASSO_DE_ESPERAR_O_NO` | `0.001` | [blazesbot/bot/andador_de_cave.py:61](blazesbot/bot/andador_de_cave.py#L61) | — | — |
| `PASSO_DE_ESPERAR_PARAR` | `0.02` | [blazesbot/bot/andador_de_cave.py:80](blazesbot/bot/andador_de_cave.py#L80) | — | — |
| `PASSO_PARA_COMECAR_A_ANDAR` | `0.15` | [blazesbot/bot/andador_de_cave.py:53](blazesbot/bot/andador_de_cave.py#L53) | — | — |
| `RAIO_DOS_CLIQUES_NO_MINIMAPA` | `75` | [blazesbot/bot/andador_de_cave.py:45](blazesbot/bot/andador_de_cave.py#L45) | — | — |
| `RAIO_DO_PARADO` | `2` | [blazesbot/bot/andador_de_cave.py:92](blazesbot/bot/andador_de_cave.py#L92) | — | — |
| `RECUO_DE_ROLLBACK` | `12` | [blazesbot/bot/andador_de_cave.py:58](blazesbot/bot/andador_de_cave.py#L58) | — | O personagem voltou para longe do nó já alcançado (lag): a corrida para ali. |
| `REPETICOES_DO_PRIMEIRO_CLIQUE` | `2` | [blazesbot/bot/andador_de_cave.py:90](blazesbot/bot/andador_de_cave.py#L90) | — | — |
| `TENTATIVAS_POR_NO_NA_RECUPERACAO` | `2` | [blazesbot/bot/andador_de_cave.py:91](blazesbot/bot/andador_de_cave.py#L91) | — | — |
| `TETO_BASE_DO_CLIQUE` | `8.0` | [blazesbot/bot/andador_de_cave.py:63](blazesbot/bot/andador_de_cave.py#L63) | — | Teto de cada clique: 8 s mais o tempo de andar a distância (2 m/s). |
| `TETO_PARADO_NO_MAPA_GRANDE` | `2.5` | [blazesbot/bot/andador_de_cave.py:55](blazesbot/bot/andador_de_cave.py#L55) | — | Parado por mais que isto, longe do destino: a caminhada acabou. |
| `TETO_PARA_CHEGAR_NO_NO` | `40.0` | [blazesbot/bot/andador_de_cave.py:79](blazesbot/bot/andador_de_cave.py#L79) | — | — |
| `TETO_PARA_COMECAR_A_ANDAR` | `2.5` | [blazesbot/bot/andador_de_cave.py:52](blazesbot/bot/andador_de_cave.py#L52) | — | — |
| `TETO_PARA_SAIR_DO_LUGAR` | `1.5` | [blazesbot/bot/andador_de_cave.py:81](blazesbot/bot/andador_de_cave.py#L81) | — | — |
| `TETO_PELO_CAMINHO_DO_JOGO` | `45.0` | [blazesbot/bot/andador_de_cave.py:70](blazesbot/bot/andador_de_cave.py#L70) | vendor.py, conversa_com_npc.py, viagem.py, andador.py, routine.py, preparo_em_stone.py | O caminho do jogo (`bot/caminho_do_jogo`): o mesmo teto medido da ida ao |
| `TOLERANCIA_DA_ROTA` | `5` | [blazesbot/bot/andador_de_cave.py:94](blazesbot/bot/andador_de_cave.py#L94) | mapa_bc.py, rota_da_fay.py, mapa_hh.py, navegacao.py, mapa_pcp.py, rota.py, trilha.py | — |
| `TOLERANCIA_DE_APROXIMACAO_FINAL` | `3` | [blazesbot/bot/andador_de_cave.py:95](blazesbot/bot/andador_de_cave.py#L95) | — | — |
| `TOLERANCIA_DO_MAPA_NO_ULTIMO_NO` | `4` | [blazesbot/bot/andador_de_cave.py:96](blazesbot/bot/andador_de_cave.py#L96) | — | — |
| `VEZES_ANDANDO_NO_AJUSTE` | `24` | [blazesbot/bot/andador_de_cave.py:74](blazesbot/bot/andador_de_cave.py#L74) | — | — |
| `PASSO_DA_MEDICAO` | `0.02` | [blazesbot/bot/app/afericao_do_aliado.py:85](blazesbot/bot/app/afericao_do_aliado.py#L85) | amostragem_de_cliques.py | De quanto em quanto tempo perguntar. 20 ms é fino o bastante para o número |
| `TETO_DA_ESPERA_DO_ALVO` | `2.0` | [blazesbot/bot/app/afericao_do_aliado.py:81](blazesbot/bot/app/afericao_do_aliado.py#L81) | — | Quanto esperar, no máximo, a memória refletir o alvo novo depois do clique. |
| `MAXIMO_DE_POCOES` | `5` | [blazesbot/bot/app/cura.py:153](blazesbot/bot/app/cura.py#L153) | — | Teto de poções por ciclo de cura. |
| `PASSO_DA_PERGUNTA` | `0.1` | [blazesbot/bot/app/cura.py:199](blazesbot/bot/app/cura.py#L199) | coleta_de_pets.py | Cadência de toda pergunta deste módulo. Leitura de memória é ~1 µs; o custo é |
| `SEGUNDOS_ENTRE_POCOES` | `15.0` | [blazesbot/bot/app/cura.py:143](blazesbot/bot/app/cura.py#L143) | — | Quanto esperar entre uma poção e a próxima. |
| `SEGUNDOS_ESPERANDO_SAIR_DE_BATALHA` | `2.0` | [blazesbot/bot/app/cura.py:183](blazesbot/bot/app/cura.py#L183) | — | Quanto esperar a flag de batalha baixar depois que a macro termina. |
| `SEGUNDOS_PARA_SENTAR_COM_A_POCAO` | `1.0` | [blazesbot/bot/app/cura.py:194](blazesbot/bot/app/cura.py#L194) | — | Quanto esperar o personagem SENTAR depois de apertar a tecla de poção. |
| `SEGUNDOS_SENTADO` | `30.0` | [blazesbot/bot/app/cura.py:175](blazesbot/bot/app/cura.py#L175) | — | Teto sentado, para quem não tem tecla de poção configurada. |
| `VIDA_ALVO_DA_CURA` | `90.0` | [blazesbot/bot/app/cura.py:136](blazesbot/bot/app/cura.py#L136) | — | Até onde curar. Acima disso não se bebe mais nada. |
| `VIDA_PARA_CURAR` | `30.0` | [blazesbot/bot/app/cura.py:133](blazesbot/bot/app/cura.py#L133) | — | Abaixo de quanta vida a proteção dispara. |
| `VOLTAS_PRESAS_PARA_AVISAR` | `5` | [blazesbot/bot/app/cura.py:235](blazesbot/bot/app/cura.py#L235) | — | Quantas voltas presas em batalha com vida baixa antes de gritar. |
| `CADENCIA_DO_AVISO_DE_COMIDA` | `300.0` | [blazesbot/bot/app/executor.py:165](blazesbot/bot/app/executor.py#L165) | — | Entre dois avisos de "a comida venceu e a batalha não deixa alimentar". |
| `ESPERA_ANTES_DO_TAB` | `0.4` | [blazesbot/bot/app/executor.py:585](blazesbot/bot/app/executor.py#L585) | — | PAGO UMA VEZ POR AQUISIÇÃO, NÃO UMA VEZ POR TECLA |
| `ESPERA_DEPOIS_DA_LIMPEZA` | `0.3` | [blazesbot/bot/app/executor.py:201](blazesbot/bot/app/executor.py#L201) | — | Quanto esperar o jogo processar o F1 antes de TABar. |
| `ESPERA_DEPOIS_DE_INVOCAR` | `1` | [blazesbot/bot/app/executor.py:179](blazesbot/bot/app/executor.py#L179) | — | Espera depois de apertar a tecla do pet, antes de seguir para as teclas da |
| `ESPERA_DEPOIS_DO_TAB` | `0.01` | [blazesbot/bot/app/executor.py:605](blazesbot/bot/app/executor.py#L605) | combate.py, config.py | Respiro entre o TAB e a PRIMEIRA linha da macro. |
| `ESPERA_ENTRE_TABS` | `0.6` | [blazesbot/bot/app/executor.py:780](blazesbot/bot/app/executor.py#L780) | — | Espaçamento entre um salto da roda do TAB e o seguinte. |
| `ESPERA_SEM_ALVO` | `0.4` | [blazesbot/bot/app/executor.py:558](blazesbot/bot/app/executor.py#L558) | — | Quanto esperar antes de tentar de novo quando NÃO HÁ alvo vivo. |
| `FATIA_DE_ESPERA` | `0.08` | [blazesbot/bot/app/executor.py:106](blazesbot/bot/app/executor.py#L106) | __init__.py | Fatia máxima de espera antes de conferir se é para continuar. 0,05 s dá parada |
| `INTERVALO_ENTRE_INVOCACOES` | `6.0` | [blazesbot/bot/app/executor.py:174](blazesbot/bot/app/executor.py#L174) | — | Intervalo mínimo entre dois toques na tecla do pet. |
| `INTERVALO_MINIMO_DA_TELA` | `0.5` | [blazesbot/bot/app/executor.py:741](blazesbot/bot/app/executor.py#L741) | supervisor.py, target_hybrid.py | Intervalo minimo entre duas capturas. |
| `LIMIAR_DE_MORTE_NA_TELA` | `0.02` | [blazesbot/bot/app/executor.py:768](blazesbot/bot/app/executor.py#L768) | — | Abaixo de quanto a barra desenhada conta como morte. |
| `LINHAS_ANTES_DE_OLHAR_A_TELA` | `3` | [blazesbot/bot/app/executor.py:727](blazesbot/bot/app/executor.py#L727) | supervisor.py | Quantas LINHAS da macro passam antes de a tela ser consultada pela primeira |
| `LINHAS_BATENDO_CEGO_DEPOIS_DA_TELA` | `3` | [blazesbot/bot/app/executor.py:760](blazesbot/bot/app/executor.py#L760) | — | Quantas linhas o bot continua batendo DEPOIS de a tela dizer que o mob morreu. |
| `LINHAS_SEM_DANO_PARA_TROCAR` | `4` | [blazesbot/bot/app/executor.py:491](blazesbot/bot/app/executor.py#L491) | — | Quantas LINHAS da macro sem ENTRAR EM BATALHA antes de trocar de alvo. |
| `MINIMO_DE_ESPERA_DO_APP_MS` | `100` | [blazesbot/bot/app/executor.py:616](blazesbot/bot/app/executor.py#L616) | sincronia.py, config.py, web_aba_app.py, web_macro.py | Piso de qualquer tempo do APP, em milissegundos. O MESMO número vive em |
| `PASSO_DA_CONFERENCIA_DO_ALVO` | `0.16` | [blazesbot/bot/app/executor.py:313](blazesbot/bot/app/executor.py#L313) | fada.py | De quanto em quanto tempo perguntar "o alvo morreu?" DENTRO da espera de uma |
| `PASSO_DA_ESPERA_DA_BASE` | `0.1` | [blazesbot/bot/app/executor.py:795](blazesbot/bot/app/executor.py#L795) | — | Cadência da pergunta "já cheguei?". Leitura de posição é de microssegundos; o |
| `PASSO_DA_SAIDA_DE_BATALHA` | `0.1` | [blazesbot/bot/app/executor.py:242](blazesbot/bot/app/executor.py#L242) | — | Passo da conferência ativa acima. É leitura de memória; 0,1 s dá 20 amostras |
| `RECOLHIMENTOS_SEGUIDOS_PARA_DESISTIR` | `3` | [blazesbot/bot/app/executor.py:209](blazesbot/bot/app/executor.py#L209) | coleira.py, mapa_pcp.py | Recolhimentos seguidos que FALHAM em chegar antes de o bot desistir. |
| `SEGUNDOS_DE_DESISTENCIA_DO_PERIMETRO` | `60.0` | [blazesbot/bot/app/executor.py:215](blazesbot/bot/app/executor.py#L215) | — | Quanto tempo o perímetro fica só MEDINDO depois de desistir. |
| `SEGUNDOS_DO_PASSO_DO_SHUFFLE` | `1.4` | [blazesbot/bot/app/executor.py:831](blazesbot/bot/app/executor.py#L831) | — | Cada perna do shuffle anti-AFK (ida e volta). Era `time.sleep(1.0)` cego duas |
| `SEGUNDOS_OBSERVANDO_DEPOIS_DA_MORTE` | `2.5` | [blazesbot/bot/app/executor.py:673](blazesbot/bot/app/executor.py#L673) | — | DEPOIS DE MATAR, O BOT OBSERVA -- E O QUE ELE OBSERVA É A BATALHA |
| `SEGUNDOS_PARA_A_RODA_REINICIAR` | `1.6` | [blazesbot/bot/app/executor.py:378](blazesbot/bot/app/executor.py#L378) | — | Quanto esperar depois de uma aquisição FRACASSADA, antes da volta seguinte. |
| `SEGUNDOS_PARA_CONFIRMAR_A_SAIDA` | `2.5` | [blazesbot/bot/app/executor.py:238](blazesbot/bot/app/executor.py#L238) | — | Quanto se espera a flag de combate BAIXAR depois de o alvo cair. |
| `SEGUNDOS_PARA_O_ALVO_APARECER` | `0.35` | [blazesbot/bot/app/executor.py:275](blazesbot/bot/app/executor.py#L275) | — | O TAB DEIXOU DE SER LINHA DA MACRO |
| `SHUFFLE_DEFAULT_PIXELS` | `4` | [blazesbot/bot/app/executor.py:826](blazesbot/bot/app/executor.py#L826) | — | — |
| `TABS_SEM_RESPOSTA_PARA_DESISTIR` | `1` | [blazesbot/bot/app/executor.py:414](blazesbot/bot/app/executor.py#L414) | — | Quantos TABs seguidos SEM O ID MUDAR antes de desistir. |
| `TECLA_DE_LIMPEZA_DO_PERIMETRO` | `'F1'` | [blazesbot/bot/app/executor.py:194](blazesbot/bot/app/executor.py#L194) | — | A tecla que o usuário definiu para limpar o estado ao chegar no ponto: |
| `TENTATIVAS_DE_TAB` | `1` | [blazesbot/bot/app/executor.py:358](blazesbot/bot/app/executor.py#L358) | — | A RODA É ORDENADA POR DISTÂNCIA, E ISSO MUDA TUDO -- 26/08/2026 |
| `VOLTAS_COM_ALVO_ILEGIVEL_PARA_TROCAR` | `2` | [blazesbot/bot/app/executor.py:552](blazesbot/bot/app/executor.py#L552) | — | Quantas VOLTAS inteiras com o alvo selecionado e o HP ilegível antes de |
| `VOLTAS_SEM_ALVO_ANTES_DE_DESCANSAR` | `3` | [blazesbot/bot/app/executor.py:389](blazesbot/bot/app/executor.py#L389) | — | Quantas voltas SEGUIDAS sem conseguir alvo antes de pagar a pausa acima. |
| `VOLTAS_SEM_BATALHA_PARA_TROCAR` | `3` | [blazesbot/bot/app/executor.py:791](blazesbot/bot/app/executor.py#L791) | — | Quantas voltas seguidas COM alvo e FORA de batalha antes de trocar de alvo. |
| `TENTATIVAS_DE_TAB_APOS_CURA` | `3` | [blazesbot/bot/app/fada_dano.py:33](blazesbot/bot/app/fada_dano.py#L33) | — | Toques de TAB para sair da própria mira depois de se curar em batalha. |
| `ESPERA_ENTRE_TABS_DO_ALINHAMENTO` | `0.5` | [blazesbot/bot/app/sincronia.py:97](blazesbot/bot/app/sincronia.py#L97) | — | Cadência do TAB durante o alinhamento. |
| `PASSO_DA_ESPERA_DA_LARGADA` | `0.04` | [blazesbot/bot/app/sincronia.py:100](blazesbot/bot/app/sincronia.py#L100) | — | De quanto em quanto tempo o seguidor confere se a largada saiu. |
| `PASSO_DA_ESPERA_DA_LINHA` | `0.05` | [blazesbot/bot/app/sincronia.py:121](blazesbot/bot/app/sincronia.py#L121) | — | De quanto em quanto tempo a espera da linha acorda para conferir o botão |
| `PASSO_DA_ESPERA_QUIETA` | `0.5` | [blazesbot/bot/app/sincronia.py:126](blazesbot/bot/app/sincronia.py#L126) | — | De quanto em quanto tempo a conta PARADA (`so_revidar`) olha de novo se foi |
| `SEGUNDOS_SEM_MUDANCA_PARA_TAB` | `3.0` | [blazesbot/bot/app/sincronia.py:108](blazesbot/bot/app/sincronia.py#L108) | — | Sem trocar de estado de batalha por este tempo, dá TAB. |
| `TETO_DA_LINHA_SEGUNDOS` | `2.0` | [blazesbot/bot/app/sincronia.py:116](blazesbot/bot/app/sincronia.py#L116) | — | Quanto o seguidor espera a marca de UMA linha antes de mandar assim mesmo. |
| `PASSO_DO_DESCONTO` | `10.0` | [blazesbot/bot/barras_do_time.py:36](blazesbot/bot/barras_do_time.py#L36) | — | — |
| `PISO_DO_PARAR` | `80.0` | [blazesbot/bot/barras_do_time.py:40](blazesbot/bot/barras_do_time.py#L40) | — | — |
| `PISO_DO_PEDIR` | `30.0` | [blazesbot/bot/barras_do_time.py:39](blazesbot/bot/barras_do_time.py#L39) | — | Os pisos são as barras que as outras contas do usuário usam (30/90 em 15/11), |
| `AMOSTRAS_POR_COORDENADA` | `3` | [blazesbot/bot/bc/amostragem_de_cliques.py:124](blazesbot/bot/bc/amostragem_de_cliques.py#L124) | — | Quantas vezes cada coordenada é testada. Três é o mínimo que separa "abriu |
| `ANCORA_PADRAO` | `1.9` | [blazesbot/bot/bc/amostragem_de_cliques.py:161](blazesbot/bot/bc/amostragem_de_cliques.py#L161) | — | Precisão aceita nos pontos que o próprio bot não exige exatos (Fay, entrada |
| `ASSENTAMENTO_APOS_O_CLIQUE` | `0.125` | [blazesbot/bot/bc/amostragem_de_cliques.py:148](blazesbot/bot/bc/amostragem_de_cliques.py#L148) | — | Assentamento depois da amostra, antes de reler a posição. É o tempo de o |
| `ESPERA_APOS_O_ESC` | `0.075` | [blazesbot/bot/bc/amostragem_de_cliques.py:151](blazesbot/bot/bc/amostragem_de_cliques.py#L151) | — | Espera depois de cada ESC, antes de reconferir se o diálogo fechou. |
| `FALHAS_SEGUIDAS_PARA_ABORTAR` | `20` | [blazesbot/bot/bc/amostragem_de_cliques.py:186](blazesbot/bot/bc/amostragem_de_cliques.py#L186) | — | Amostras seguidas SEM o diálogo abrir em NENHUMA coordenada. Numa varredura |
| `INVALIDAS_SEGUIDAS_PARA_ABORTAR` | `6` | [blazesbot/bot/bc/amostragem_de_cliques.py:191](blazesbot/bot/bc/amostragem_de_cliques.py#L191) | — | Amostras inválidas (captura preta / sem template) seguidas. A ferramenta |
| `PASSO_DA_MEDICAO` | `0.03` | [blazesbot/bot/bc/amostragem_de_cliques.py:143](blazesbot/bot/bc/amostragem_de_cliques.py#L143) | afericao_do_aliado.py | Passo do laço que pergunta se o diálogo abriu. Cada volta custa uma captura |
| `PASSO_DO_GRID` | `6` | [blazesbot/bot/bc/amostragem_de_cliques.py:119](blazesbot/bot/bc/amostragem_de_cliques.py#L119) | — | — |
| `RAIO_DO_GRID` | `12` | [blazesbot/bot/bc/amostragem_de_cliques.py:118](blazesbot/bot/bc/amostragem_de_cliques.py#L118) | — | Raio e passo, em PIXELS da janela do cliente. 12/6 dá 5 valores por eixo |
| `RAIO_PARA_RECONHECER` | `45.0` | [blazesbot/bot/bc/amostragem_de_cliques.py:171](blazesbot/bot/bc/amostragem_de_cliques.py#L171) | — | Quão perto o personagem precisa estar para a ferramenta RECONHECER o ponto. |
| `SEGUNDOS_POR_TENTATIVA_DE_ANCORAR` | `3.0` | [blazesbot/bot/bc/amostragem_de_cliques.py:166](blazesbot/bot/bc/amostragem_de_cliques.py#L166) | — | — |
| `SEMENTE_DA_ORDEM` | `20260812` | [blazesbot/bot/bc/amostragem_de_cliques.py:129](blazesbot/bot/bc/amostragem_de_cliques.py#L129) | — | Semente do embaralhamento das rodadas. Fixa DE PROPÓSITO: a ordem precisa |
| `TENTATIVAS_DE_ANCORAR` | `6` | [blazesbot/bot/bc/amostragem_de_cliques.py:165](blazesbot/bot/bc/amostragem_de_cliques.py#L165) | — | Tentativas de encostar na âncora, e o orçamento de cada uma. Mesmo desenho |
| `TENTATIVAS_DE_FECHAR` | `4` | [blazesbot/bot/bc/amostragem_de_cliques.py:179](blazesbot/bot/bc/amostragem_de_cliques.py#L179) | — | ESCs seguidos sem o diálogo fechar. Passado isto, algo está engolindo o |
| `TETO_DA_AMOSTRA` | `1.5` | [blazesbot/bot/bc/amostragem_de_cliques.py:138](blazesbot/bot/bc/amostragem_de_cliques.py#L138) | — | Teto da medição. Largo de propósito -- ver o cabeçalho. As aberturas reais |
| `HP_PARADO_DA_FASE_1` | `1.0` | [blazesbot/bot/bc/combat.py:109](blazesbot/bot/bc/combat.py#L109) | — | — |
| `LIMIAR_DA_FASE_1_PARA_VIGIAR` | `8` | [blazesbot/bot/bc/combat.py:107](blazesbot/bot/bc/combat.py#L107) | — | — |
| `LINHAS_DE_VIRADA_POR_LUTA` | `30` | [blazesbot/bot/bc/combat.py:111](blazesbot/bot/bc/combat.py#L111) | — | — |
| `NIVEL_DA_FASE_1` | `50` | [blazesbot/bot/bc/combat.py:108](blazesbot/bot/bc/combat.py#L108) | — | — |
| `NOME_DOS_GUARDAS` | `'Gun Witch'` | [blazesbot/bot/bc/combat.py:55](blazesbot/bot/bc/combat.py#L55) | routine.py, config.py | — |
| `NOME_DO_CEMETERY_GUARD` | `'Cemetery Guard'` | [blazesbot/bot/bc/combat.py:61](blazesbot/bot/bc/combat.py#L61) | — | O ÚNICO nome que faz o bot parar de bater no waypoint dos guardas. Ver |
| `TETO_DA_BOLSA_PARADA` | `1.0` | [blazesbot/bot/bc/combat.py:125](blazesbot/bot/bc/combat.py#L125) | — | — |
| `TETO_DA_CACA_DA_FASE_2` | `10.0` | [blazesbot/bot/bc/combat.py:110](blazesbot/bot/bc/combat.py#L110) | — | — |
| `TETO_PARA_MIRAR_NO_BOSS` | `5.0` | [blazesbot/bot/bc/combat.py:74](blazesbot/bot/bc/combat.py#L74) | identidade_do_boss.py, mira_por_nome.py | "IR DIRETO AO BOSS": TETO de tempo para dar TAB até a mira ser o boss (sai |
| `TETO_SEM_GOLPE_COM_O_BOSS_MORTO` | `5.0` | [blazesbot/bot/bc/combat.py:119](blazesbot/bot/bc/combat.py#L119) | — | O BOSS MORTO -- pedido do usuário, 27/10/2026: a fase 2 a HP 0 para o golpe |
| `ESPERA_ENTRE_LEITURAS_DO_RETRATO` | `0.1` | [blazesbot/bot/bc/identidade_do_boss.py:48](blazesbot/bot/bc/identidade_do_boss.py#L48) | — | TETO de "o id continua o mesmo?" entre as duas leituras: dois quadros a 60 fps, |
| `LINHAS_DE_RETRATO_POR_LUTA` | `20` | [blazesbot/bot/bc/identidade_do_boss.py:50](blazesbot/bot/bc/identidade_do_boss.py#L50) | — | — |
| `NOME_DO_BOSS` | `'Blaze Skull Marshal'` | [blazesbot/bot/bc/identidade_do_boss.py:25](blazesbot/bot/bc/identidade_do_boss.py#L25) | combat.py, routine.py | — |
| `PASSO_DA_ESPERA_DO_RETRATO` | `0.02` | [blazesbot/bot/bc/identidade_do_boss.py:49](blazesbot/bot/bc/identidade_do_boss.py#L49) | — | — |
| `RETRATO_DO_BOSS` | `'blaze_skull_marshal.png'` | [blazesbot/bot/bc/identidade_do_boss.py:45](blazesbot/bot/bc/identidade_do_boss.py#L45) | — | — |
| `TABS_DA_GUARDA_PARA_AVISAR` | `20` | [blazesbot/bot/bc/identidade_do_boss.py:53](blazesbot/bot/bc/identidade_do_boss.py#L53) | — | Aviso, não saída: TAB seguidos da guarda sem o boss por nenhuma das fontes. |
| `INTERVALO_DO_BATIMENTO` | `15.0` | [blazesbot/bot/bc/localizacao.py:67](blazesbot/bot/bc/localizacao.py#L67) | — | Cadência do batimento no diário. Uma linha a cada meio minuto dá uma trilha |
| `RAIO_DA_CHEGADA` | `40.0` | [blazesbot/bot/bc/localizacao.py:79](blazesbot/bot/bc/localizacao.py#L79) | — | Quão perto da coordenada de chegada da cave conta como "entrei". |
| `SALTO_DE_TELEPORTE` | `150.0` | [blazesbot/bot/bc/localizacao.py:76](blazesbot/bot/bc/localizacao.py#L76) | — | Salto de posição que caracteriza teleporte (entrada na cave, portal do altar, |
| `SEGUNDOS_PARA_DESCONFIAR` | `3.0` | [blazesbot/bot/bc/localizacao.py:72](blazesbot/bot/bc/localizacao.py#L72) | — | Tempo com o nome ilegível a partir do qual o bot passa a tratar a fonte de |
| `ALCANCE_DO_ROLLBACK_NO_ALTAR` | `100` | [blazesbot/bot/bc/mapa_bc.py:190](blazesbot/bot/bc/mapa_bc.py#L190) | — | Até onde o rollback joga o personagem para trás, ainda dentro da pirâmide. Os |
| `FOLGA_DA_CAIXA` | `25` | [blazesbot/bot/bc/mapa_bc.py:545](blazesbot/bot/bc/mapa_bc.py#L545) | mapa_hh.py | Caixa que contém TODO o interior da cave, com folga. |
| `JANELA_DO_RODIZIO` | `10` | [blazesbot/bot/bc/mapa_bc.py:477](blazesbot/bot/bc/mapa_bc.py#L477) | rota.py | — |
| `MARGEM_PARA_CONTRADIZER` | `40` | [blazesbot/bot/bc/mapa_bc.py:580](blazesbot/bot/bc/mapa_bc.py#L580) | — | Folga exigida para a coordenada CONTRADIZER o nome lido da memória. Estar um |
| `PASSO_DO_ROLLBACK_NO_ALTAR` | `0.05` | [blazesbot/bot/bc/mapa_bc.py:213](blazesbot/bot/bc/mapa_bc.py#L213) | — | — |
| `PERTO_DA_CHEGADA_DA_FAY` | `8` | [blazesbot/bot/bc/mapa_bc.py:118](blazesbot/bot/bc/mapa_bc.py#L118) | rota_da_fay.py | Até onde da chegada da Fay a rota vale. Os pousos do censo caíram a até 5 u |
| `PRECISAO_DA_RESERVA_NO_PATAMAR_DO_ALTAR` | `0.7` | [blazesbot/bot/bc/mapa_bc.py:184](blazesbot/bot/bc/mapa_bc.py#L184) | ui_service.py | A RESERVA POR CLIQUE CONTINUA EXATA (item 8, 15/11/2026). A folga acima vale |
| `PRECISAO_DA_RESERVA_NO_PONTO_DA_SAIDA` | `0.7` | [blazesbot/bot/bc/mapa_bc.py:295](blazesbot/bot/bc/mapa_bc.py#L295) | ui_service.py | A reserva por clique, exata: ver `PRECISAO_DA_RESERVA_NO_PATAMAR_DO_ALTAR`. |
| `PRECISAO_NO_PATAMAR_DO_ALTAR` | `2.0` | [blazesbot/bot/bc/mapa_bc.py:178](blazesbot/bot/bc/mapa_bc.py#L178) | routine.py, ui_service.py | Quão perto de (220,43) o clique no Altar Stone ainda acerta. |
| `PRECISAO_NO_PONTO_DA_SAIDA` | `2.0` | [blazesbot/bot/bc/mapa_bc.py:293](blazesbot/bot/bc/mapa_bc.py#L293) | routine.py, ui_service.py, entrada.py, mapa_hh.py | Precisão EXIGIDA no ponto da saída, e ela é UMA SÓ. |
| `PRECISAO_NO_PONTO_DO_VENDEDOR` | `0.7` | [blazesbot/bot/bc/mapa_bc.py:321](blazesbot/bot/bc/mapa_bc.py#L321) | amostragem_de_cliques.py, vendor.py, vendedor.py, coords.py | Precisão EXIGIDA no ponto do vendedor, e ela é UMA SÓ. |
| `SEGUNDOS_DESENCALHANDO_O_ALTAR` | `3` | [blazesbot/bot/bc/mapa_bc.py:253](blazesbot/bot/bc/mapa_bc.py#L253) | routine.py | Quanto esperar no ponto de vai-e-volta antes de retornar. |
| `SEGUNDOS_POR_TENTATIVA_NA_SAIDA` | `1.8` | [blazesbot/bot/bc/mapa_bc.py:301](blazesbot/bot/bc/mapa_bc.py#L301) | routine.py | — |
| `TENTATIVAS_DE_ENCOSTAR_NA_SAIDA` | `6` | [blazesbot/bot/bc/mapa_bc.py:300](blazesbot/bot/bc/mapa_bc.py#L300) | routine.py | Orçamento para encostar no ponto da saída. Mesmo desenho do patamar do Altar |
| `TETO_DO_ROLLBACK_NO_ALTAR` | `3.5` | [blazesbot/bot/bc/mapa_bc.py:212](blazesbot/bot/bc/mapa_bc.py#L212) | — | Quanto esperar a posição do rollback aparecer depois de o comando do altar |
| `TOLERANCIA_DA_ROTA` | `3` | [blazesbot/bot/bc/mapa_bc.py:462](blazesbot/bot/bc/mapa_bc.py#L462) | andador_de_cave.py, rota_da_fay.py, mapa_hh.py, navegacao.py, mapa_pcp.py, rota.py, trilha.py | A que distância de um waypoint da rota (`Navigator.seguir_rota`) ele conta |
| `TOLERANCIA_DOS_EXATOS` | `3` | [blazesbot/bot/bc/mapa_bc.py:510](blazesbot/bot/bc/mapa_bc.py#L510) | — | Fixa, independente da base da rota: A/B de 31/10/2026, com base 5 e 7 os |
| `PASSO_DA_VARREDURA` | `1.0` | [blazesbot/bot/bc/mob_encostado.py:22](blazesbot/bot/bc/mob_encostado.py#L22) | sonda_da_flag.py | Cadência da varredura no laço da luta: ela custa até ~140 ms. |
| `RAIO` | `6` | [blazesbot/bot/bc/mob_encostado.py:20](blazesbot/bot/bc/mob_encostado.py#L20) | routine.py, sonda_da_flag.py, vizinhanca.py | O Gun Witch com aggro fica a 0-2 u (SONDA dos logs do Bob, 12-13/11/2026); os |
| `FALHAS_DE_TRAVESSIA_ATE_SAIR` | `15` | [blazesbot/bot/bc/routine.py:403](blazesbot/bot/bc/routine.py#L403) | — | — |
| `JANELA_DE_RECONHECIMENTO` | `0.001` | [blazesbot/bot/bc/routine.py:139](blazesbot/bot/bc/routine.py#L139) | ui_service.py | para reconhecer e reagir ..........   0,607 s |
| `PASSO_DENTRO_DA_CAVE` | `0.06` | [blazesbot/bot/bc/routine.py:382](blazesbot/bot/bc/routine.py#L382) | routine.py, routine.py | A PAUSA ENTRE ESTADOS, dentro e fora da cave. Eram literais no laço; quem as |
| `PASSO_DO_RECONHECIMENTO` | `0.04` | [blazesbot/bot/bc/routine.py:155](blazesbot/bot/bc/routine.py#L155) | — | PASSO: de quanto em quanto tempo perguntar, dentro da janela. A pergunta é uma |
| `PASSO_FORA_DA_CAVE` | `0.15` | [blazesbot/bot/bc/routine.py:383](blazesbot/bot/bc/routine.py#L383) | routine.py, routine.py | — |
| `RODADAS_DE_VENDA_ANTES_DE_DESLIGAR` | `3` | [blazesbot/bot/bc/routine.py:392](blazesbot/bot/bc/routine.py#L392) | vendor.py | Quantas rodadas de "não vendeu ⇒ roda mais uma run de BC ⇒ tenta de novo" |
| `SEGUNDOS_POR_TENTATIVA_NO_ALTAR` | `2.5` | [blazesbot/bot/bc/routine.py:219](blazesbot/bot/bc/routine.py#L219) | — | 1,5 -> 2,5 em 01/11/2026: com o teto valendo de verdade, 9 de 41 ajustes |
| `TENTATIVAS_ANTES_DE_DESENCALHAR` | `6` | [blazesbot/bot/bc/routine.py:202](blazesbot/bot/bc/routine.py#L202) | — | Quantas tentativas de clique no Altar Stone por CICLO, antes do vai-e-volta. |
| `TENTATIVAS_DE_ENCOSTAR_NO_ALTAR` | `6` | [blazesbot/bot/bc/routine.py:216](blazesbot/bot/bc/routine.py#L216) | — | Orçamento do ajuste fino do patamar: quantos `goto` apertados tentamos e por |
| `TETO_DE_DISPUTA_SEM_PROVA` | `300.0` | [blazesbot/bot/bc/routine.py:191](blazesbot/bot/bc/routine.py#L191) | — | QUANDO TIRAR A PROVA DA PORTA (`prova_de_travamento.guardar`). Era na 15ª |
| `TETO_PARA_SAIR_DE_BATALHA_ANTES_DO_RETORNO` | `20.0` | [blazesbot/bot/bc/routine.py:254](blazesbot/bot/bc/routine.py#L254) | — | VENDA DE DENTRO: O RETORNO SÓ FUNCIONA FORA DE BATALHA |
| `TOLERANCIA_DA_ENTRADA` | `12` | [blazesbot/bot/bc/routine.py:302](blazesbot/bot/bc/routine.py#L302) | — | DUAS PERGUNTAS DIFERENTES sobre a mesma coordenada, e por isso dois números. |
| `TOLERANCIA_DO_PONTO_DO_BOSS` | `15` | [blazesbot/bot/bc/routine.py:239](blazesbot/bot/bc/routine.py#L239) | routine.py | Quão perto do ponto do boss conta como "estou no waypoint". |
| `ANDOU_A_PARTIR_DE` | `3.0` | [blazesbot/bot/bc/sonda_da_entrada.py:27](blazesbot/bot/bc/sonda_da_entrada.py#L27) | — | Mob parado não muda de coordenada; 3 u é a tolerância da rota, acima do ruído. |
| `JANELA_DA_SONDA` | `20.0` | [blazesbot/bot/bc/sonda_da_entrada.py:23](blazesbot/bot/bc/sonda_da_entrada.py#L23) | — | TETO da observação: ~10 s de linha + o começo da luta, quando os mobs chegariam. |
| `LONGE_DEMAIS` | `150.0` | [blazesbot/bot/bc/sonda_da_entrada.py:34](blazesbot/bot/bc/sonda_da_entrada.py#L34) | — | Longe assim do personagem é sobra do mapa anterior: o covil inteiro cabe em 110 u. |
| `PASSO_DA_SONDA` | `0.5` | [blazesbot/bot/bc/sonda_da_entrada.py:25](blazesbot/bot/bc/sonda_da_entrada.py#L25) | sonda_da_flag.py, instrumentar_clique.py, sonda_da_cura.py | PASSO entre varreduras: resolve "em que trecho da linha ele começou a andar". |
| `SALTO_QUE_E_OUTRO_MOB` | `10.0` | [blazesbot/bot/bc/sonda_da_entrada.py:32](blazesbot/bot/bc/sonda_da_entrada.py#L32) | — | A MESMA ENTRADA DA TABELA VIRA OUTRO MOB (medido, 03/11/2026): sobra do mapa anterior |
| `PASSO_DA_SONDA` | `0.25` | [blazesbot/bot/bc/sonda_da_flag.py:19](blazesbot/bot/bc/sonda_da_flag.py#L19) | sonda_da_entrada.py, instrumentar_clique.py, sonda_da_cura.py | PASSO: ~4 Hz para flag/alvo/HP/MP/pet (leituras baratas). |
| `PASSO_DA_VARREDURA` | `1.0` | [blazesbot/bot/bc/sonda_da_flag.py:22](blazesbot/bot/bc/sonda_da_flag.py#L22) | mob_encostado.py | PASSO: a varredura de entidades custa dezenas de leituras; 1 Hz basta para |
| `COMANDO_DO_ALTAR` | `'traffic:Station?from=27&to=28'` | [blazesbot/bot/bc/ui_service.py:41](blazesbot/bot/bc/ui_service.py#L41) | — | O que o link "Secret Cemetery" do Altar Stone manda ao servidor (catálogo do |
| `FALHAS_MECANICAS_PARA_REAPLICAR_O_PETBUG` | `20` | [blazesbot/bot/bc/ui_service.py:161](blazesbot/bot/bc/ui_service.py#L161) | — | REAPLICAR O PETBUG QUANDO A ENTRADA NÃO ABRE -- 07/09/2026 |
| `LINK_DA_SAIDA_BC` | `'link_leave_bc.png'` | [blazesbot/bot/bc/ui_service.py:52](blazesbot/bot/bc/ui_service.py#L52) | — | — |
| `LINK_DO_ALTAR` | `'link_secret_cemetery.png'` | [blazesbot/bot/bc/ui_service.py:51](blazesbot/bot/bc/ui_service.py#L51) | — | Recortados dos prints de 07/10/2026 (1024x768): casam 1,0 no próprio diálogo |
| `LINK_ENTRAR_BC` | `'link_enter_bc.png'` | [blazesbot/bot/bc/ui_service.py:48](blazesbot/bot/bc/ui_service.py#L48) | — | — |
| `LINK_GHOST_DIN_WOODS` | `'link_ghost_din_woods.png'` | [blazesbot/bot/bc/ui_service.py:47](blazesbot/bot/bc/ui_service.py#L47) | — | Links dentro dos diálogos, localizados por imagem. |
| `PASSO_DA_ESPERA_DO_TELEPORTE` | `0.08` | [blazesbot/bot/bc/ui_service.py:74](blazesbot/bot/bc/ui_service.py#L74) | entrada.py, vendedor.py | — |
| `SALTO_DO_ALTAR` | `100` | [blazesbot/bot/bc/ui_service.py:43](blazesbot/bot/bc/ui_service.py#L43) | mapa_bc.py | O altar fica em (218,45) e o covil em (187,-405): salto de ~450 unidades. |
| `SEGUNDOS_ENTRE_REAPLICACOES` | `120.0` | [blazesbot/bot/bc/ui_service.py:170](blazesbot/bot/bc/ui_service.py#L170) | — | Espaço mínimo entre duas reaplicações vindas DAQUI. |
| `TENTATIVAS_DE_ENCOSTAR_NA_ENTRADA` | `2` | [blazesbot/bot/bc/ui_service.py:126](blazesbot/bot/bc/ui_service.py#L126) | — | Quantas vezes andar os ÚLTIMOS PASSOS pelo minimapa até a coordenada exata. |
| `TENTATIVAS_DE_POSICIONAR_NA_ENTRADA` | `3` | [blazesbot/bot/bc/ui_service.py:138](blazesbot/bot/bc/ui_service.py#L138) | — | Quantas vezes refazer a caminhada pelo painel de arredores antes de desistir de |
| `TETO_DA_SAIDA_DA_CAVE` | `1.5` | [blazesbot/bot/bc/ui_service.py:78](blazesbot/bot/bc/ui_service.py#L78) | — | A saída da cave: o MESMO 1,5 s que era gasto cego depois do clique no link, |
| `TETO_DO_TELEPORTE_DA_FAY` | `2.0` | [blazesbot/bot/bc/ui_service.py:73](blazesbot/bot/bc/ui_service.py#L73) | — | TELEPORTE DA FAY (Stone City -> Ghost Din Woods) |
| `TETO_POR_TENTATIVA_NA_ENTRADA` | `2.5` | [blazesbot/bot/bc/ui_service.py:133](blazesbot/bot/bc/ui_service.py#L133) | — | TETO de cada tentativa -- não é o tempo gasto, é o limite. Quem encerra é a |
| `TOLERANCIA_DA_RESERVA_NA_ENTRADA` | `0` | [blazesbot/bot/bc/ui_service.py:118](blazesbot/bot/bc/ui_service.py#L118) | — | A reserva por clique, exata (o valor de antes de 12/11/2026): ver |
| `TOLERANCIA_DO_NPC_DA_ENTRADA` | `2.0` | [blazesbot/bot/bc/ui_service.py:115](blazesbot/bot/bc/ui_service.py#L115) | routine.py | O SKULL HERALD DA ENTRADA EXIGE A COORDENADA EXATA |
| `AFASTAMENTO_DO_VENDEDOR` | `5` | [blazesbot/bot/bc/vendor.py:70](blazesbot/bot/bc/vendor.py#L70) | — | A REDE DE TENTATIVAS (pedido do usuário, 17/10/2026): ciclo de venda que |
| `ICONE_DA_PEDRA_DE_RETORNO` | `'return_charm.png'` | [blazesbot/bot/bc/vendor.py:58](blazesbot/bot/bc/vendor.py#L58) | — | — |
| `LINK_DE_COMPRAR` | `'link_purchase_item.png'` | [blazesbot/bot/bc/vendor.py:57](blazesbot/bot/bc/vendor.py#L57) | vendedor.py | A COMPRA DA PEDRA DE RETORNO, pela tela (13/10/2026 -- o jogador move as |
| `NPC_DA_QUEST_DA_BC` | `'Courage Herald'` | [blazesbot/bot/bc/vendor.py:77](blazesbot/bot/bc/vendor.py#L77) | — | — |
| `PERTO_DO_COURAGE_HERALD` | `6.0` | [blazesbot/bot/bc/vendor.py:79](blazesbot/bot/bc/vendor.py#L79) | — | A conta01 pegou a quest de (229, -504), a 6,3 u do NPC (escuta, 12/12/2026). |
| `PERTO_O_BASTANTE` | `10.0` | [blazesbot/bot/bc/vendor.py:50](blazesbot/bot/bc/vendor.py#L50) | — | A ida ao Rich pelo caminho do jogo (`bot/caminho_do_jogo.py`). PERTO O |
| `QUEST_DA_BC` | `2601` | [blazesbot/bot/bc/vendor.py:76](blazesbot/bot/bc/vendor.py#L76) | — | A QUEST DIÁRIA DA BC (usuário, 12/12/2026; `docs/REGRAS-DO-JOGO.md`): a 2601, no |
| `TETO_PELO_CAMINHO_DO_JOGO` | `45.0` | [blazesbot/bot/bc/vendor.py:51](blazesbot/bot/bc/vendor.py#L51) | andador_de_cave.py, conversa_com_npc.py, viagem.py, andador.py, routine.py, preparo_em_stone.py | — |
| `PARTIDA` | `3.0` | [blazesbot/bot/caminho_do_jogo.py:114](blazesbot/bot/caminho_do_jogo.py#L114) | retorno_ao_spot.py, empacotar.py, iniciar_exe.py | Parado este tempo sem ter saído do lugar = o AutoWalk não pegou; depois de |
| `PASSO_DO_ACOMPANHAMENTO` | `0.15` | [blazesbot/bot/caminho_do_jogo.py:115](blazesbot/bot/caminho_do_jogo.py#L115) | fada_que_segue.py, retorno_ao_spot.py | — |
| `PASSO_DO_CONTINENTE` | `0.25` | [blazesbot/bot/caminho_do_jogo.py:161](blazesbot/bot/caminho_do_jogo.py#L161) | — | — |
| `TETO_DO_CONTINENTE` | `3.0` | [blazesbot/bot/caminho_do_jogo.py:160](blazesbot/bot/caminho_do_jogo.py#L160) | — | LOGO DEPOIS DE UM POUSO o jogo ainda não diz o continente (30/11/2026, conta01, |
| `CIRCULO_TETO_SEGUNDOS` | `6.5` | [blazesbot/bot/circulo_de_offsets.py:51](blazesbot/bot/circulo_de_offsets.py#L51) | — | Teto de tempo TOTAL do círculo antes de desistir e devolver o controle. É a |
| `ALVO_DO_TOPUP_ANTES_DO_BOSS` | `100.0` | [blazesbot/bot/combate.py:168](blazesbot/bot/combate.py#L168) | — | TOP-UP ANTES DO BOSS: ATÉ 100%, SENTADO, E OS 15 s INTEIROS |
| `AVISO_DA_ESPERA_SEM_PRAZO` | `10` | [blazesbot/bot/combate.py:463](blazesbot/bot/combate.py#L463) | — | Cadência do aviso enquanto espera sem prazo. Uma espera sem limite PRECISA |
| `CADENCIA_DA_LEITURA_DO_ALVO` | `0.15` | [blazesbot/bot/combate.py:931](blazesbot/bot/combate.py#L931) | combat.py, routine.py, combate.py | De quanto em quanto tempo olhar a barra do alvo durante a luta. |
| `CARENCIA_APOS_O_TAB` | `2.4` | [blazesbot/bot/combate.py:940](blazesbot/bot/combate.py#L940) | — | Depois de apertar TAB, quanto tempo ignorar a leitura. |
| `CARENCIA_SEM_LER_O_NOME` | `3.0` | [blazesbot/bot/combate.py:727](blazesbot/bot/combate.py#L727) | — | Quantos TAB gastar tentando SAIR de um alvo errado, por luta. |
| `CONFIRMACAO_DE_SAIDA_DE_COMBATE` | `2.5` | [blazesbot/bot/combate.py:471](blazesbot/bot/combate.py#L471) | — | Por quanto tempo CONTÍNUO a flag precisa ficar em falso para a saída valer. |
| `CONFIRMACOES_DE_MORTE` | `6` | [blazesbot/bot/combate.py:317](blazesbot/bot/combate.py#L317) | — | CONFIRMAÇÃO DA MORTE DO BOSS -- três exigências, e cada uma cobre uma falha |
| `ESPERA_APOS_A_MORTE_ANTES_DO_TAB` | `3.0` | [blazesbot/bot/combate.py:801](blazesbot/bot/combate.py#L801) | — | Quanto esperar PARADO, sem bater, depois de cada morte, antes de gastar o TAB |
| `ESPERA_DA_AUTO_SELECAO` | `0.125` | [blazesbot/bot/combate.py:79](blazesbot/bot/combate.py#L79) | — | Espera depois da auto-seleção, para a seleção chegar da rede. Era literal |
| `ESPERA_DEPOIS_DO_TAB` | `0.6` | [blazesbot/bot/combate.py:141](blazesbot/bot/combate.py#L141) | executor.py, config.py | Espera depois de UM TAB, para a seleção chegar da rede antes de conferir. |
| `ESPERA_ENTRAR_EM_COMBATE_GUARDAS` | `5.0` | [blazesbot/bot/combate.py:446](blazesbot/bot/combate.py#L446) | combat.py | Prazo curto para os GUARDAS (os 4 mobs no waypoint antes do boss). |
| `ESPERA_PARA_ENTRAR_EM_COMBATE` | `5.0` | [blazesbot/bot/combate.py:437](blazesbot/bot/combate.py#L437) | — | Quanto esperar a flag LIGAR depois de chegar no waypoint. |
| `FATIA_DA_ESPERA_DA_POCAO` | `0.5` | [blazesbot/bot/combate.py:173](blazesbot/bot/combate.py#L173) | cura_entre_bosses.py | Fatia da espera da poção. O TOTAL é medido por relógio (ver acima), então esta |
| `INTERVALO_DE_CONFERENCIA` | `0.1` | [blazesbot/bot/combate.py:269](blazesbot/bot/combate.py#L269) | — | De quanto em quanto tempo perguntar se a vida subiu. É leitura de memória -- |
| `LIMIAR_CEMETERY_GUARD` | `0.85` | [blazesbot/bot/combate.py:740](blazesbot/bot/combate.py#L740) | combat.py | Limiar para detecção do Cemetery Guard (guarda do cemitério) na tela. |
| `LIMINAR_TOPUP_ANTES_DO_BOSS` | `50.0` | [blazesbot/bot/combate.py:138](blazesbot/bot/combate.py#L138) | routine.py | TOP-UP PRÉ-BOSS ESTÁ FORA DE COMBATE, NÃO NA ESPERA DO BOSS |
| `LIMITE_DA_FASE_DOS_GUARDAS` | `40.0` | [blazesbot/bot/combate.py:661](blazesbot/bot/combate.py#L661) | combat.py | Prazo total de cada fase. Contrapeso da ressalva (c): flag presa em ligado. |
| `LIMITE_PARA_A_LUTA_COMECAR` | `10.0` | [blazesbot/bot/combate.py:950](blazesbot/bot/combate.py#L950) | routine.py | Depois de forçar o TAB no boss, quanto tempo a flag tem para subir. |
| `LIMITE_POR_MOB_NO_DESTRAVAMENTO` | `20.0` | [blazesbot/bot/combate.py:809](blazesbot/bot/combate.py#L809) | — | Teto para UM mob dentro do destravamento. |
| `LIMITE_SEM_LER_A_FLAG` | `5.0` | [blazesbot/bot/combate.py:669](blazesbot/bot/combate.py#L669) | — | A flag ILEGÍVEL (`None`) não conta como "fora de combate". |
| `MARGEM_DA_CONJURACAO` | `0.6` | [blazesbot/bot/combate.py:266](blazesbot/bot/combate.py#L266) | — | Folga sobre a conjuração: latência da mensagem mais o jogo processar e a |
| `PASSO_DA_VIGIA_DE_COMBATE` | `0.05` | [blazesbot/bot/combate.py:401](blazesbot/bot/combate.py#L401) | combate.py | Passo da vigia da flag. É o que "não bloqueante" significa na prática: o laço |
| `PREFIXO_DA_VARREDURA` | `'varredura:'` | [blazesbot/bot/combate.py:834](blazesbot/bot/combate.py#L834) | combat.py | A FAIXA cobre a struct do personagem. Os offsets conhecidos vão até |
| `SEGUNDOS_ANTES_DO_TAB_NO_BOSS` | `4.0` | [blazesbot/bot/combate.py:941](blazesbot/bot/combate.py#L941) | — | — |
| `SEGUNDOS_DA_POCAO_DE_VIDA` | `15.0` | [blazesbot/bot/combate.py:117](blazesbot/bot/combate.py#L117) | cura_entre_bosses.py | A POÇÃO DE VIDA LEVA 15 SEGUNDOS, E ANDAR CANCELA |
| `SEGUNDOS_DEPOIS_DA_SUPER_SKILL` | `12.0` | [blazesbot/bot/combate.py:121](blazesbot/bot/combate.py#L121) | cura_entre_bosses.py, sonda_da_cura.py | Respiro depois da Super Skill de cura. Ela é instantânea; isto é só o tempo de |
| `SEGUNDOS_DE_CONJURACAO_DA_CURA` | `1.6` | [blazesbot/bot/combate.py:263](blazesbot/bot/combate.py#L263) | — | Conjuração da skill de cura. Informado pelo usuário em 19/08/2026. |
| `SEGUNDOS_SEM_ALVO_PARA_MORTE` | `3.0` | [blazesbot/bot/combate.py:321](blazesbot/bot/combate.py#L321) | — | 2. TEMPO -- segundos contínuos sem nada vivo selecionado. Dá lastro à contagem: |
| `SEGUNDOS_SENTADO_APOS_GUARDAS` | `4.0` | [blazesbot/bot/combate.py:101](blazesbot/bot/combate.py#L101) | — | Quatro segundos sentado recuperam vida e mana de graça, e é o único momento da |
| `SUBIDA_MINIMA_PARA_CONTAR` | `1.0` | [blazesbot/bot/combate.py:275](blazesbot/bot/combate.py#L275) | — | Quanto a vida precisa subir para a conjuração contar como bem-sucedida. Um |
| `TABS_NOS_GUARDAS` | `3` | [blazesbot/bot/combate.py:734](blazesbot/bot/combate.py#L734) | combat.py, mapa_hh.py | Quantos TAB no máximo. São 4 mobs e o primeiro vira alvo sozinho quando ataca, |
| `TABS_PARA_REFUTAR_A_MORTE` | `4` | [blazesbot/bot/combate.py:330](blazesbot/bot/combate.py#L330) | — | 3. REFUTAÇÃO ATIVA -- antes de declarar vitória, o bot TENTA achar algo vivo. |
| `TECLA_AUTO_SELECAO` | `'F1'` | [blazesbot/bot/combate.py:74](blazesbot/bot/combate.py#L74) | pedido_de_entrada.py | Tecla que seleciona o PRÓPRIO personagem. É padrão do cliente e não é |
| `TEMPLATE_FASE_2_DO_BOSS` | `'boss_2_fase.png'` | [blazesbot/bot/combate.py:924](blazesbot/bot/combate.py#L924) | combat.py | O recorte é o PEDAÇO DO MEIO do par vida+mana do quadro do alvo, com a vida |
| `TEMPLATE_INIMIGO_MORTO` | `'EnemyDead.png'` | [blazesbot/bot/combate.py:899](blazesbot/bot/combate.py#L899) | — | Nome do template do marcador. Veio do usuário em 19/08/2026. |
| `TENTATIVAS_DE_AUTO_SELECAO` | `2` | [blazesbot/bot/combate.py:96](blazesbot/bot/combate.py#L96) | — | Quantas vezes apertar a auto-seleção antes de dar o TAB, quando a primeira |
| `TENTATIVAS_DE_LARGAR_A_MIRA` | `2` | [blazesbot/bot/combate.py:421](blazesbot/bot/combate.py#L421) | — | LARGAR A MIRA ANTES DE ANDAR -- e conferir na MEMORIA que ela caiu |
| `TENTATIVAS_SEM_EFEITO` | `3` | [blazesbot/bot/combate.py:271](blazesbot/bot/combate.py#L271) | — | Conjurações seguidas sem a vida subir antes de concluir que a cura não sai. |
| `TETO_DO_DESTRAVAMENTO` | `60.0` | [blazesbot/bot/combate.py:787](blazesbot/bot/combate.py#L787) | — | Teto de UMA rodada de destravamento. Palavra do usuario: *"no maximo atrasar 1 |
| `TETO_PARA_A_MIRA_CAIR` | `0.6` | [blazesbot/bot/combate.py:430](blazesbot/bot/combate.py#L430) | — | Quanto esperar o `target_id` zerar depois de cada ESC. |
| `PASSO_DA_COMPRA` | `0.05` | [blazesbot/bot/compra_pela_memoria.py:37](blazesbot/bot/compra_pela_memoria.py#L37) | — | — |
| `PASSO_DO_ITEM_NA_LOJA` | `0.25` | [blazesbot/bot/compra_pela_memoria.py:41](blazesbot/bot/compra_pela_memoria.py#L41) | — | — |
| `TETO_DA_LOJA` | `2.0` | [blazesbot/bot/compra_pela_memoria.py:35](blazesbot/bot/compra_pela_memoria.py#L35) | — | — |
| `TETO_DO_DINHEIRO` | `2.0` | [blazesbot/bot/compra_pela_memoria.py:36](blazesbot/bot/compra_pela_memoria.py#L36) | — | — |
| `TETO_DO_ITEM_NA_LOJA` | `1.5` | [blazesbot/bot/compra_pela_memoria.py:40](blazesbot/bot/compra_pela_memoria.py#L40) | — | Teto e passo da procura do item na lista da loja (sem medição: a 1ª tentativa |
| `CUTUCADAS` | `2` | [blazesbot/bot/congelamento.py:102](blazesbot/bot/congelamento.py#L102) | — | Quantas cutucadas por congelamento. |
| `LIMIAR_DA_PARADA_REGISTRADA` | `2.0` | [blazesbot/bot/congelamento.py:114](blazesbot/bot/congelamento.py#L114) | — | Parada mais curta que isto não entra: lendo a posição ~4 vezes por segundo, |
| `PASSO_DO_CLIENTE_TRAVADO` | `0.25` | [blazesbot/bot/congelamento.py:89](blazesbot/bot/congelamento.py#L89) | — | — |
| `SEGUNDOS_PARA_A_SEGUNDA` | `22.5` | [blazesbot/bot/congelamento.py:83](blazesbot/bot/congelamento.py#L83) | — | A segunda cutucada, no MEIO do que resta até aquele teto. |
| `SEGUNDOS_PARA_CUTUCAR` | `15.0` | [blazesbot/bot/congelamento.py:77](blazesbot/bot/congelamento.py#L77) | medir_o_congelamento.py | Quanto tempo na MESMA coordenada, tentando andar, antes de mexer na montaria. |
| `TETO_DO_CLIENTE_TRAVADO` | `70.0` | [blazesbot/bot/congelamento.py:88](blazesbot/bot/congelamento.py#L88) | — | O CLIENTE travado (janela sem responder) não é o PERSONAGEM travado. Medido em |
| `FATIA_DA_ESPERA` | `0.25` | [blazesbot/bot/context.py:256](blazesbot/bot/context.py#L256) | cura_entre_bosses.py, petbug.py | Fatia máxima de sono dentro de um `tick`. |
| `TEMPO_SEGURANDO_A_TECLA` | `0.1` | [blazesbot/bot/context.py:263](blazesbot/bot/context.py#L263) | — | Quanto o `press` segura a tecla por padrão. Era o default do parâmetro, |
| `TENTATIVAS_DE_AJUSTE_DA_CAMERA` | `3` | [blazesbot/bot/context.py:296](blazesbot/bot/context.py#L296) | — | Quantas vezes insistir para a câmera ficar no ângulo certo. |
| `BOTAO_OK_GENERICO` | `'btn_ok_generico.png'` | [blazesbot/bot/conversa_com_npc.py:126](blazesbot/bot/conversa_com_npc.py#L126) | — | O "Ok" genérico (`Team_InviteOk.bmp` do FaustoBot), recortado à parte; sem ele, |
| `CLIQUES_DO_ENERGY_CHARM` | `6` | [blazesbot/bot/conversa_com_npc.py:115](blazesbot/bot/conversa_com_npc.py#L115) | — | — |
| `CLIQUES_DO_RETURN_CHARM` | `1` | [blazesbot/bot/conversa_com_npc.py:112](blazesbot/bot/conversa_com_npc.py#L112) | — | — |
| `ESPERA_COM_DIALOGO_ABERTO` | `0.2` | [blazesbot/bot/conversa_com_npc.py:62](blazesbot/bot/conversa_com_npc.py#L62) | — | — |
| `ESPERA_COM_DIALOGO_ABERTO_RAPIDO` | `0.02` | [blazesbot/bot/conversa_com_npc.py:89](blazesbot/bot/conversa_com_npc.py#L89) | — | Entrada de cave que repete até liberar (`fast`): ~0,4 s por tentativa. |
| `ESPERA_DA_CAMERA` | `0.4` | [blazesbot/bot/conversa_com_npc.py:52](blazesbot/bot/conversa_com_npc.py#L52) | — | — |
| `ESPERA_DA_CHEGADA` | `0.4` | [blazesbot/bot/conversa_com_npc.py:94](blazesbot/bot/conversa_com_npc.py#L94) | — | Teleporte comum: 400 ms e depois espera a chegada até 3 s. |
| `ESPERA_DA_OPCAO` | `0.1` | [blazesbot/bot/conversa_com_npc.py:64](blazesbot/bot/conversa_com_npc.py#L64) | — | — |
| `ESPERA_DA_OPCAO_DE_COMPRA` | `1.0` | [blazesbot/bot/conversa_com_npc.py:109](blazesbot/bot/conversa_com_npc.py#L109) | — | — |
| `ESPERA_DA_OPCAO_RAPIDO` | `0.05` | [blazesbot/bot/conversa_com_npc.py:90](blazesbot/bot/conversa_com_npc.py#L90) | — | — |
| `ESPERA_DEPOIS_DE_CHEGAR` | `1.0` | [blazesbot/bot/conversa_com_npc.py:85](blazesbot/bot/conversa_com_npc.py#L85) | — | — |
| `ESPERA_DEPOIS_DE_NAO_ABRIR` | `0.8` | [blazesbot/bot/conversa_com_npc.py:63](blazesbot/bot/conversa_com_npc.py#L63) | — | — |
| `ESPERA_DEPOIS_DO_ESC` | `0.5` | [blazesbot/bot/conversa_com_npc.py:78](blazesbot/bot/conversa_com_npc.py#L78) | — | — |
| `ESPERA_DEPOIS_DO_OK` | `0.1` | [blazesbot/bot/conversa_com_npc.py:121](blazesbot/bot/conversa_com_npc.py#L121) | — | — |
| `ESPERA_DE_FECHAR_A_LOJA` | `0.2` | [blazesbot/bot/conversa_com_npc.py:123](blazesbot/bot/conversa_com_npc.py#L123) | — | — |
| `ESPERA_DO_BUY_ENERGY_CHARM` | `1.0` | [blazesbot/bot/conversa_com_npc.py:120](blazesbot/bot/conversa_com_npc.py#L120) | — | — |
| `ESPERA_DO_BUY_RETURN_CHARM` | `0.5` | [blazesbot/bot/conversa_com_npc.py:114](blazesbot/bot/conversa_com_npc.py#L114) | — | — |
| `ESPERA_DO_ENERGY_CHARM` | `0.5` | [blazesbot/bot/conversa_com_npc.py:119](blazesbot/bot/conversa_com_npc.py#L119) | — | — |
| `ESPERA_DO_RETURN_CHARM` | `1.0` | [blazesbot/bot/conversa_com_npc.py:113](blazesbot/bot/conversa_com_npc.py#L113) | — | — |
| `ESPERA_NA_RAJADA` | `0.02` | [blazesbot/bot/conversa_com_npc.py:58](blazesbot/bot/conversa_com_npc.py#L58) | — | — |
| `ESTACAO_DA_FAY_DE_STONE` | `'traffic:Station?from=32&'` | [blazesbot/bot/conversa_com_npc.py:107](blazesbot/bot/conversa_com_npc.py#L107) | — | A Fay de Stone City é a estação 32 (`core/stone_city.COMANDO_DA_FAY_PARA_*`). |
| `FALHAS_DA_RAJADA_RAPIDA` | `12` | [blazesbot/bot/conversa_com_npc.py:86](blazesbot/bot/conversa_com_npc.py#L86) | — | — |
| `JANELA_DE_DESTRUIR` | `'janela_destroy.png'` | [blazesbot/bot/conversa_com_npc.py:70](blazesbot/bot/conversa_com_npc.py#L70) | — | — |
| `JANELA_DE_QUEST` | `'state_quest_janela.png'` | [blazesbot/bot/conversa_com_npc.py:69](blazesbot/bot/conversa_com_npc.py#L69) | — | As janelas que atrapalham o clique no NPC, fechadas com Esc enquanto houver uma. |
| `LIMIAR_DOS_RECORTES_DO_FAUSTOBOT` | `0.9` | [blazesbot/bot/conversa_com_npc.py:129](blazesbot/bot/conversa_com_npc.py#L129) | conversa.py | Recortes copiados do FaustoBot (`Dialogue_Quest.bmp`, `Team_InviteOk.bmp`, `destroy.bmp`) valem com |
| `NOME_DO_ENERGY_CHARM` | `'Strong Energy Charm'` | [blazesbot/bot/conversa_com_npc.py:118](blazesbot/bot/conversa_com_npc.py#L118) | — | O item da quest é o "Strong Energy Charm" (ao vivo, 29/11/2026: a loja do Immortal |
| `PASSO_DA_CHEGADA` | `0.1` | [blazesbot/bot/conversa_com_npc.py:95](blazesbot/bot/conversa_com_npc.py#L95) | conversa.py, fluxo.py | — |
| `PASSO_DA_CHEGADA_RAPIDA` | `0.05` | [blazesbot/bot/conversa_com_npc.py:91](blazesbot/bot/conversa_com_npc.py#L91) | — | — |
| `PASSO_DE_PROCURAR_A_JANELA` | `0.25` | [blazesbot/bot/conversa_com_npc.py:111](blazesbot/bot/conversa_com_npc.py#L111) | — | — |
| `PASSO_DO_DIALOGO` | `0.3` | [blazesbot/bot/conversa_com_npc.py:61](blazesbot/bot/conversa_com_npc.py#L61) | — | — |
| `PASSO_FINAL_DA_CHEGADA` | `0.3` | [blazesbot/bot/conversa_com_npc.py:98](blazesbot/bot/conversa_com_npc.py#L98) | — | — |
| `PEDIDOS_POR_CONFERENCIA` | `15` | [blazesbot/bot/conversa_com_npc.py:84](blazesbot/bot/conversa_com_npc.py#L84) | — | — |
| `RAIO_DE_CHEGADA` | `20` | [blazesbot/bot/conversa_com_npc.py:82](blazesbot/bot/conversa_com_npc.py#L82) | — | O teleporte: chegou a menos de 20 m do ponto, ou mudou de mapa; sem ponto de |
| `SALTO_SEM_PONTO_DE_CHEGADA` | `40` | [blazesbot/bot/conversa_com_npc.py:83](blazesbot/bot/conversa_com_npc.py#L83) | — | — |
| `TENTATIVAS_DE_ABRIR` | `3` | [blazesbot/bot/conversa_com_npc.py:59](blazesbot/bot/conversa_com_npc.py#L59) | — | — |
| `TETO_DA_CHEGADA` | `3.0` | [blazesbot/bot/conversa_com_npc.py:96](blazesbot/bot/conversa_com_npc.py#L96) | — | — |
| `TETO_DO_DIALOGO` | `1.0` | [blazesbot/bot/conversa_com_npc.py:60](blazesbot/bot/conversa_com_npc.py#L60) | — | — |
| `TETO_DO_TELEPORTE` | `60.0` | [blazesbot/bot/conversa_com_npc.py:66](blazesbot/bot/conversa_com_npc.py#L66) | routine.py, viagem.py, entrada.py, fluxo.py, routine.py | Um teleporte de viagem (Panda, Fay): quem chama repete se vencer. |
| `TETO_FINAL_DA_CHEGADA` | `2.0` | [blazesbot/bot/conversa_com_npc.py:97](blazesbot/bot/conversa_com_npc.py#L97) | — | — |
| `VEZES_DE_FECHAR_A_LOJA` | `3` | [blazesbot/bot/conversa_com_npc.py:122](blazesbot/bot/conversa_com_npc.py#L122) | — | — |
| `VEZES_DE_LIMPAR_A_TELA` | `6` | [blazesbot/bot/conversa_com_npc.py:77](blazesbot/bot/conversa_com_npc.py#L77) | — | — |
| `VEZES_DE_PROCURAR_A_JANELA` | `12` | [blazesbot/bot/conversa_com_npc.py:110](blazesbot/bot/conversa_com_npc.py#L110) | — | — |
| `VOLTAS_DA_CHEGADA_RAPIDA` | `2` | [blazesbot/bot/conversa_com_npc.py:92](blazesbot/bot/conversa_com_npc.py#L92) | — | — |
| `VOLTAS_ENTRE_AVISOS` | `50` | [blazesbot/bot/conversa_com_npc.py:87](blazesbot/bot/conversa_com_npc.py#L87) | — | — |
| `CADENCIA_DO_AVISO_DE_ESPERA` | `5.0` | [blazesbot/bot/coordenador_de_grupo.py:45](blazesbot/bot/coordenador_de_grupo.py#L45) | — | "Waiting for: [X]" sai de tanto em tanto. |
| `CADENCIA_DO_AVISO_SEM_POSICAO` | `10.0` | [blazesbot/bot/coordenador_de_grupo.py:47](blazesbot/bot/coordenador_de_grupo.py#L47) | — | Sem a posição do membro por este tempo: "Couldn't find member." |
| `DISTANCIA_DA_SINCRONIA` | `60` | [blazesbot/bot/coordenador_de_grupo.py:49](blazesbot/bot/coordenador_de_grupo.py#L49) | — | Distância da conferência depois do "Sync'd team!" (FUN_004b0274 com 60). |
| `ESPERA_DA_ETAPA` | `2.0` | [blazesbot/bot/coordenador_de_grupo.py:39](blazesbot/bot/coordenador_de_grupo.py#L39) | — | WaitForTeamSync marca a etapa e espera isto antes de conferir. |
| `PASSO_DA_LIDER` | `0.2` | [blazesbot/bot/coordenador_de_grupo.py:34](blazesbot/bot/coordenador_de_grupo.py#L34) | — | Conferências da líder enquanto espera (a líder do RaaskiBot usa 200 ms). |
| `PASSO_DA_MARCA` | `0.5` | [blazesbot/bot/coordenador_de_grupo.py:53](blazesbot/bot/coordenador_de_grupo.py#L53) | — | — |
| `PASSO_DO_MEMBRO` | `1.0` | [blazesbot/bot/coordenador_de_grupo.py:37](blazesbot/bot/coordenador_de_grupo.py#L37) | — | Membro esperando a líder liberar: 1 s por volta, e ele percebe o "Ok, go!" até |
| `PASSO_DO_MEMBRO_OFFLINE` | `40.0` | [blazesbot/bot/coordenador_de_grupo.py:43](blazesbot/bot/coordenador_de_grupo.py#L43) | — | Membro offline: "Waiting 40s to try again." |
| `PASSO_SEM_LIDER` | `5.0` | [blazesbot/bot/coordenador_de_grupo.py:41](blazesbot/bot/coordenador_de_grupo.py#L41) | — | ReadyUp sem líder válida: aviso e nova tentativa (FUN_004a80ac). |
| `TETO_DA_MARCA` | `300.0` | [blazesbot/bot/coordenador_de_grupo.py:52](blazesbot/bot/coordenador_de_grupo.py#L52) | — | `esperar_a_marca`: teto e passo. Decisão de projeto, não medida: a limpeza do |
| `ALCANCE_DO_CLIQUE` | `61` | [blazesbot/bot/corrida_na_rota.py:61](blazesbot/bot/corrida_na_rota.py#L61) | — | O minimapa só leva a menos de 61 m (`andador_de_cave.ALCANCE_DO_MINIMAPA`). Nó mais |
| `ANTECIPACAO` | `3` | [blazesbot/bot/corrida_na_rota.py:53](blazesbot/bot/corrida_na_rota.py#L53) | — | A esta distância do nó, o seguinte já é clicado (o personagem não chega a parar). |
| `CLIQUE_NA_DIRECAO` | `56` | [blazesbot/bot/corrida_na_rota.py:62](blazesbot/bot/corrida_na_rota.py#L62) | — | — |
| `DISTANCIA_DA_ESCOLTA` | `4` | [blazesbot/bot/corrida_na_rota.py:43](blazesbot/bot/corrida_na_rota.py#L43) | — | Usuário, 10/12/2026: a forte 4 u à frente da fraca. |
| `FRACA_LONGE_NA_ESCOLTA` | `10` | [blazesbot/bot/corrida_na_rota.py:49](blazesbot/bot/corrida_na_rota.py#L49) | — | A forte para com a fraca além disto e volta a andar a esta distância. NÃO medidos: |
| `FRACA_PERTO_NA_ESCOLTA` | `8` | [blazesbot/bot/corrida_na_rota.py:50](blazesbot/bot/corrida_na_rota.py#L50) | — | — |
| `METROS_POR_SEGUNDO` | `2.0` | [blazesbot/bot/corrida_na_rota.py:68](blazesbot/bot/corrida_na_rota.py#L68) | andador_de_cave.py | — |
| `PASSO_DA_CORRIDA` | `0.02` | [blazesbot/bot/corrida_na_rota.py:63](blazesbot/bot/corrida_na_rota.py#L63) | — | — |
| `TETO_BASE_DO_NO` | `8.0` | [blazesbot/bot/corrida_na_rota.py:67](blazesbot/bot/corrida_na_rota.py#L67) | — | Teto de cada nó: 8 s mais o tempo de andar a distância (2 m/s), como o andador. |
| `TETO_SEM_ANDAR` | `0.6` | [blazesbot/bot/corrida_na_rota.py:65](blazesbot/bot/corrida_na_rota.py#L65) | — | Sem sair do lugar por isto depois do clique: clica de novo. NÃO medido. |
| `TOLERANCIA_DA_RESERVA` | `5` | [blazesbot/bot/corrida_na_rota.py:70](blazesbot/bot/corrida_na_rota.py#L70) | — | A reserva, quando a corrida não chega: o andar com parada do andador. |
| `TOLERANCIA_DO_ULTIMO` | `1` | [blazesbot/bot/corrida_na_rota.py:55](blazesbot/bot/corrida_na_rota.py#L55) | — | O último nó é exato (o ajuste fecha); até ele, a tolerância da rota. |
| `AUSENTE` | `'ausente'` | [blazesbot/bot/cwc/guardioes.py:52](blazesbot/bot/cwc/guardioes.py#L52) | — | — |
| `NA_SALA_DO_GUARDIAO` | `14` | [blazesbot/bot/cwc/guardioes.py:44](blazesbot/bot/cwc/guardioes.py#L44) | — | Perto disto do ponto de luta (ou da chegada) de um guardião = estou na sala dele. |
| `OCUPADA` | `'ocupada'` | [blazesbot/bot/cwc/guardioes.py:55](blazesbot/bot/cwc/guardioes.py#L55) | — | A sala não abriu: o jogo recusa o duelo com alguém lá dentro (conta01, 20/12/2026: |
| `PASSADAS` | `2` | [blazesbot/bot/cwc/guardioes.py:50](blazesbot/bot/cwc/guardioes.py#L50) | — | Passadas pelos guardiões ainda sem desfecho antes de seguir ao chefe. |
| `PASSO_DE_PROCURAR` | `0.3` | [blazesbot/bot/cwc/guardioes.py:47](blazesbot/bot/cwc/guardioes.py#L47) | — | — |
| `TENTATIVAS_DO_TELEPORTE` | `5` | [blazesbot/bot/cwc/guardioes.py:48](blazesbot/bot/cwc/guardioes.py#L48) | — | — |
| `TETO_DE_PROCURAR_O_GUARDIAO` | `8.0` | [blazesbot/bot/cwc/guardioes.py:46](blazesbot/bot/cwc/guardioes.py#L46) | — | Quanto esperar o guardião aparecer na lista, já dentro da sala. NÃO medido. |
| `ALCANCE_DO_MOB_EM_CIMA` | `15` | [blazesbot/bot/cwc/luta.py:93](blazesbot/bot/cwc/luta.py#L93) | — | Mob que está batendo: a até isto de mim. Mais longe não se persegue. NÃO medido. |
| `CADENCIA_DA_POCAO` | `10.0` | [blazesbot/bot/cwc/luta.py:109](blazesbot/bot/cwc/luta.py#L109) | — | — |
| `CADENCIA_DE_ENCOSTAR` | `2.0` | [blazesbot/bot/cwc/luta.py:82](blazesbot/bot/cwc/luta.py#L82) | — | Entre uma aproximação e outra, para dar tempo de bater. NÃO medidos. |
| `CADENCIA_DO_DADO` | `2.0` | [blazesbot/bot/cwc/luta.py:70](blazesbot/bot/cwc/luta.py#L70) | — | De quanto em quanto olhar se há janela de dado aberta. NÃO medido. |
| `CADENCIA_DO_VIGIA` | `0.3` | [blazesbot/bot/cwc/luta.py:68](blazesbot/bot/cwc/luta.py#L68) | sentinela.py, fps_do_cliente.py, queda_ao_acordar_a_tela.py | De quanto em quanto a morte do chefe é relida dentro dos laços. NÃO medido. |
| `COLADO_NO_CHEFE` | `6` | [blazesbot/bot/cwc/luta.py:75](blazesbot/bot/cwc/luta.py#L75) | — | Quem bate de perto fica a até isto do chefe, sem ir ao pé dele (usuário, |
| `ESPERA_DO_PASSO_AO_CHEFE` | `0.6` | [blazesbot/bot/cwc/luta.py:83](blazesbot/bot/cwc/luta.py#L83) | — | — |
| `LEITURAS_DE_MORTE` | `2` | [blazesbot/bot/cwc/luta.py:72](blazesbot/bot/cwc/luta.py#L72) | — | Leituras seguidas com vida zero antes de dizer "morreu" (a regra da morte do projeto). |
| `LONGE_DA_LIMPEZA` | `3` | [blazesbot/bot/cwc/luta.py:111](blazesbot/bot/cwc/luta.py#L111) | — | Saiu do ponto da limpeza mais que isto (a skill leva ao mob): volta. NÃO medido. |
| `MANA_PARA_SEGUIR` | `50` | [blazesbot/bot/cwc/luta.py:102](blazesbot/bot/cwc/luta.py#L102) | routine.py | Depois do chefe, quem ataca só parte com esta mana, em %, no mesmo teto (usuário, |
| `PARADA_ANTES_DO_CHEFE` | `5` | [blazesbot/bot/cwc/luta.py:76](blazesbot/bot/cwc/luta.py#L76) | — | — |
| `PASSO_AO_VOLTAR_PARA_AS_FADAS` | `0.2` | [blazesbot/bot/cwc/luta.py:88](blazesbot/bot/cwc/luta.py#L88) | — | — |
| `PASSO_DA_LUTA` | `0.05` | [blazesbot/bot/cwc/luta.py:87](blazesbot/bot/cwc/luta.py#L87) | — | — |
| `PASSO_DE_ESPERAR` | `0.5` | [blazesbot/bot/cwc/luta.py:85](blazesbot/bot/cwc/luta.py#L85) | — | — |
| `PASSO_DE_QUEM_NAO_ATACA` | `1.0` | [blazesbot/bot/cwc/luta.py:86](blazesbot/bot/cwc/luta.py#L86) | routine.py | — |
| `PASSO_DO_DESCANSO_NA_CWC` | `1.0` | [blazesbot/bot/cwc/luta.py:112](blazesbot/bot/cwc/luta.py#L112) | — | — |
| `PERTO_DAS_FADAS` | `8` | [blazesbot/bot/cwc/luta.py:50](blazesbot/bot/cwc/luta.py#L50) | — | Kite: mais longe que isto do ponto das fadas, volta para perto delas. NÃO medido. |
| `PERTO_DE_VER_SUMIR` | `20` | [blazesbot/bot/cwc/luta.py:79](blazesbot/bot/cwc/luta.py#L79) | — | Chefe que apanhava e sumiu da lista comigo a até isto dele, por este tempo: morreu. |
| `PROP_FADA` | `'healer'` | [blazesbot/bot/cwc/luta.py:43](blazesbot/bot/cwc/luta.py#L43) | guardioes.py, routine.py, fluxo.py, routine.py, time_hollow.py | As marcas que cada conta publica no grupo (`Formacao` lê as duas primeiras). |
| `PROP_GUARDIOES` | `'guardioes'` | [blazesbot/bot/cwc/luta.py:45](blazesbot/bot/cwc/luta.py#L45) | guardioes.py | — |
| `PROP_PARADO` | `'weak'` | [blazesbot/bot/cwc/luta.py:44](blazesbot/bot/cwc/luta.py#L44) | guardioes.py | — |
| `RAIO_DA_PUXADA` | `15` | [blazesbot/bot/cwc/luta.py:107](blazesbot/bot/cwc/luta.py#L107) | — | Os mobs buscados longe da limpeza: até onde se contam e quanto se espera que cheguem. |
| `RAIO_DO_KITE` | `16` | [blazesbot/bot/cwc/luta.py:48](blazesbot/bot/cwc/luta.py#L48) | — | A distância do kite ao chefe (a do Hollow e do LW). |
| `TETO_DA_MANA_CHEIA` | `50.0` | [blazesbot/bot/cwc/luta.py:99](blazesbot/bot/cwc/luta.py#L99) | — | Antes de cada chefe a mana enche sentado, no máximo isto (usuário, 22/12/2026). |
| `TETO_DE_CHAMAR` | `10.0` | [blazesbot/bot/cwc/luta.py:104](blazesbot/bot/cwc/luta.py#L104) | — | Chamando o chefe: quanto insistir no TAB e no golpe até ele revidar. NÃO medido. |
| `TETO_DOS_PUXADOS_CHEGAREM` | `8.0` | [blazesbot/bot/cwc/luta.py:108](blazesbot/bot/cwc/luta.py#L108) | — | — |
| `TETO_DO_CHEFE_JA_MORTO` | `6.0` | [blazesbot/bot/cwc/luta.py:55](blazesbot/bot/cwc/luta.py#L55) | — | Chegou ao lugar dele e ele NUNCA apareceu: o time já o matou (usuário, 19/12/2026: |
| `TETO_DO_CHEFE_SUMIDO` | `3.0` | [blazesbot/bot/cwc/luta.py:80](blazesbot/bot/cwc/luta.py#L80) | — | — |
| `TETO_DO_DESCANSO` | `90.0` | [blazesbot/bot/cwc/luta.py:97](blazesbot/bot/cwc/luta.py#L97) | — | Descanso dentro da cave (o limite do `RestFull` do C#), de quanto em quanto |
| `TETO_EM_COMBATE` | `60.0` | [blazesbot/bot/cwc/luta.py:91](blazesbot/bot/cwc/luta.py#L91) | — | Sobrou mob em cima depois do chefe: bate até sair de combate, com teto. NÃO medido. |
| `TETO_LONGE_DO_PONTO` | `90.0` | [blazesbot/bot/cwc/luta.py:57](blazesbot/bot/cwc/luta.py#L57) | — | Sem conseguir voltar ao ponto de luta: desiste mesmo de longe. NÃO medido. |
| `TETO_PARADO_DE_QUEM_ESPERA` | `600.0` | [blazesbot/bot/cwc/luta.py:66](blazesbot/bot/cwc/luta.py#L66) | — | — |
| `TETO_PELO_CAMINHO_ATE_O_PONTO` | `12.0` | [blazesbot/bot/cwc/luta.py:84](blazesbot/bot/cwc/luta.py#L84) | — | — |
| `TETO_SEM_DANO_DE_LONGE` | `8.0` | [blazesbot/bot/cwc/luta.py:62](blazesbot/bot/cwc/luta.py#L62) | — | Guardião atacado de longe sem perder vida por isto: chega perto, como nos chefes. Entre |
| `TETO_SEM_DANO_NO_CHEFE` | `60.0` | [blazesbot/bot/cwc/luta.py:59](blazesbot/bot/cwc/luta.py#L59) | — | Atacando o último chefe e a vida dele não sai de 100%: sobrou guardião vivo. NÃO medido. |
| `TETO_SEM_PROGRESSO` | `90.0` | [blazesbot/bot/cwc/luta.py:65](blazesbot/bot/cwc/luta.py#L65) | — | Chefe ou guardião à vista sem perder vida (TAB que não pega, golpe que não |
| `TETO_SEM_VER_O_CHEFE` | `30.0` | [blazesbot/bot/cwc/luta.py:52](blazesbot/bot/cwc/luta.py#L52) | — | Quanto sem ver o chefe (ou o guardião) antes de desistir de esperar. NÃO medido. |
| `ALCANCE_DO_CAMINHO_DO_PORTAL` | `80` | [blazesbot/bot/cwc/mapa_cwc.py:109](blazesbot/bot/cwc/mapa_cwc.py#L109) | viagem.py | Perto disto (da chegada da Fay ou de um nó do portal), não volta a Stone City. |
| `ALCANCE_DO_TIME_NA_PORTA` | `10` | [blazesbot/bot/cwc/mapa_cwc.py:111](blazesbot/bot/cwc/mapa_cwc.py#L111) | viagem.py | O time se junta a até esta distância no portal. |
| `COMANDO_DO_DUELO` | `'NpcDialog:duel?npc={npc}'` | [blazesbot/bot/cwc/mapa_cwc.py:223](blazesbot/bot/cwc/mapa_cwc.py#L223) | guardioes.py | O comando do NPC "Soul of ... Guardian"; `{npc}` é o id dele na lista de |
| `ALCANCE_DE_VER_O_CHEFE` | `30` | [blazesbot/bot/cwc/routine.py:74](blazesbot/bot/cwc/routine.py#L74) | — | A lista de entidades mostrou o Tang a 30 u e o perdeu a 39 (19/12/2026); o Xindzi, a |
| `CHEFE_NO_TANK` | `10` | [blazesbot/bot/cwc/routine.py:82](blazesbot/bot/cwc/routine.py#L82) | — | — |
| `ESPERA_DA_FADA_ATRAS` | `5.0` | [blazesbot/bot/cwc/routine.py:98](blazesbot/bot/cwc/routine.py#L98) | — | — |
| `FALHAS_PARA_PARAR` | `5` | [blazesbot/bot/cwc/routine.py:92](blazesbot/bot/cwc/routine.py#L92) | — | Freio: falhas sem avançar de sala. |
| `LONGE_DA_SALA` | `60` | [blazesbot/bot/cwc/routine.py:59](blazesbot/bot/cwc/routine.py#L59) | — | Mais longe que isto do tank de uma sala anterior, ela ainda não foi atravessada. |
| `PASSO_DO_DADO_NO_FIM` | `0.5` | [blazesbot/bot/cwc/routine.py:77](blazesbot/bot/cwc/routine.py#L77) | — | — |
| `PASSO_DO_REVIVER` | `0.5` | [blazesbot/bot/cwc/routine.py:90](blazesbot/bot/cwc/routine.py#L90) | fluxo.py | — |
| `PERTO_DA_LIMPEZA` | `60` | [blazesbot/bot/cwc/routine.py:57](blazesbot/bot/cwc/routine.py#L57) | — | Ligada já dentro da sala, a até isto da limpeza: vai direto a ela, sem a rota |
| `PRAZO_DA_FADA_PARA_REVIVER` | `60.0` | [blazesbot/bot/cwc/routine.py:88](blazesbot/bot/cwc/routine.py#L88) | fluxo.py | Morte: a Fada tem até 1 min (usuário, `docs/REGRAS-DO-JOGO.md`); o jogo revive |
| `PROP_DESCANSANDO` | `'descansando'` | [blazesbot/bot/cwc/routine.py:103](blazesbot/bot/cwc/routine.py#L103) | — | Recuperando a mana depois do chefe: a Fada continua esperando esta conta partir. |
| `TETO_DA_FADA_POR_ULTIMO` | `20.0` | [blazesbot/bot/cwc/routine.py:97](blazesbot/bot/cwc/routine.py#L97) | — | A Fada anda por último (usuário, 20/12/2026: na frente, ela morre): sai |
| `TETO_DA_PUXADA` | `120.0` | [blazesbot/bot/cwc/routine.py:81](blazesbot/bot/cwc/routine.py#L81) | — | Sala 1: quanto esperar quem puxa trazer o chefe até o tank. NÃO medido. |
| `TETO_DA_RONDA_DO_XINDZI` | `32.0` | [blazesbot/bot/cwc/routine.py:71](blazesbot/bot/cwc/routine.py#L71) | — | O Xindzi faz ronda de (79,80) a (86,127), fora de vista na ponta de lá, e volta a cada |
| `TETO_DA_SALA` | `240.0` | [blazesbot/bot/cwc/routine.py:61](blazesbot/bot/cwc/routine.py#L61) | — | Espera das outras contas do bot em cada sala. NÃO medido. |
| `TETO_DOS_GUARDIOES` | `600.0` | [blazesbot/bot/cwc/routine.py:85](blazesbot/bot/cwc/routine.py#L85) | — | — |
| `TETO_DO_CHEFE_CHEGAR` | `20.0` | [blazesbot/bot/cwc/routine.py:84](blazesbot/bot/cwc/routine.py#L84) | — | De volta ao tank, quanto quem puxou espera o chefe chegar. NÃO medido. |
| `TETO_DO_DADO_NO_FIM` | `20.0` | [blazesbot/bot/cwc/routine.py:76](blazesbot/bot/cwc/routine.py#L76) | — | Depois do último chefe: quanto esperar as janelas de dado antes de parar. NÃO medido. |
| `TETO_DO_HP_DO_TIME` | `90.0` | [blazesbot/bot/cwc/routine.py:79](blazesbot/bot/cwc/routine.py#L79) | — | Antes do último chefe, as contas do bot no HP seguro. NÃO medido. |
| `TETO_DO_TIME_ENTRAR` | `900.0` | [blazesbot/bot/cwc/routine.py:65](blazesbot/bot/cwc/routine.py#L65) | — | Líder de fora, 1º chefe vivo e ninguém do time à vista: espera o time entrar. NÃO medido. |
| `TETO_DO_TIME_PERTO` | `60.0` | [blazesbot/bot/cwc/routine.py:63](blazesbot/bot/cwc/routine.py#L63) | — | Espera de quem é de fora chegar perto antes do chefe: passado o teto, segue. NÃO medido. |
| `TETO_PARA_REVIVER` | `330.0` | [blazesbot/bot/cwc/routine.py:89](blazesbot/bot/cwc/routine.py#L89) | — | — |
| `TETO_PARA_VER_O_CHEFE` | `4.0` | [blazesbot/bot/cwc/routine.py:67](blazesbot/bot/cwc/routine.py#L67) | — | Líder de fora: quanto procurar o chefe na lista ao chegar à sala. NÃO medido. |
| `DENTRO` | `'dentro'` | [blazesbot/bot/cwc/viagem.py:76](blazesbot/bot/cwc/viagem.py#L76) | __init__.py, afericao_do_aliado.py, executor.py, sincronia.py, combat.py, localizacao.py, mapa_bc.py, routine.py, combate.py, context.py, routine.py, montagem.py, deletador.py, dialogo_pela_memoria.py, fada.py, montagem.py, entrada.py, fada.py, manutencao.py, mapa_hh.py, progresso.py, routine.py, fluxo.py, routine.py, time_hollow.py, instrumentar_clique.py, login_states.py, mural.py, navegacao.py, fada.py, mapa_pcp.py, reviver.py, routine.py, sentinela.py, supervisor.py, team.py, teste_do_cursor.py, time_do_app.py, ui_do_jogo.py, velocidade.py, venda_pela_memoria.py, vendedor.py, zoom_do_minimapa.py, config.py, atualizador.py, captura_pelo_jogo.py, client_gate.py, client_gate_patterns.py, coleta_de_pets.py, coords.py, dados_do_mundo.py, espera.py, indice_de_tempos.py, inputs.py, log_limitado.py, lugares.py, pet.py, achar_happy_do_pet.py, empacotar.py, find_base.py, importar_dados_wbot.py | Onde a viagem começa, conforme onde o personagem está. |
| `EM_MDV` | `'em MDV'` | [blazesbot/bot/cwc/viagem.py:78](blazesbot/bot/cwc/viagem.py#L78) | — | — |
| `LONGE` | `'longe'` | [blazesbot/bot/cwc/viagem.py:79](blazesbot/bot/cwc/viagem.py#L79) | mapa_bc.py, routine.py, fada_reviver.py, mob_ocioso.py, routine.py, mural.py, retorno_ao_spot.py, team.py, teste_do_cursor.py, desvio_de_mobs.py, halo.py, volta_ao_ponto.py | — |
| `NOME` | `'CWC'` | [blazesbot/bot/cwc/viagem.py:55](blazesbot/bot/cwc/viagem.py#L55) | aceitador_de_convite.py, alvo_parado.py, afericao_do_aliado.py, deletador.py, combat.py, localizacao.py, routine.py, combate.py, routine.py, deletador.py, dialogo_pela_memoria.py, ding_yin.py, bosses.py, mapa_hh.py, mob_ocioso.py, ponto_do_boss.py, routine.py, routine.py, login.py, login_lista.py, login_states.py, mira_por_nome.py, nomes_do_lixo.py, routine.py, retorno_a_cidade.py, rotina_de_cave.py, time_do_app.py, atualizador.py, calibracao.py, cronometro.py, entidades.py, historico.py, indice_de_tempos.py, injecao_de_texto.py, inputs.py, janelas_da_ui.py, log_limitado.py, lugares.py, memory.py, mortes.py, petbug.py, pocas_do_chao.py, recarga_ao_vivo.py, recarga_classificador.py, registro_de_mortes.py, stone_city.py, target_hybrid.py, templates.py, achar_happy_do_pet.py, empacotar.py, importar_dados_wbot.py, publicar.py, relatorio_da_rota.py, sincronizar_nomes_do_lixo.py, vigiar_combate.py, vigiar_local.py, web_lixo.py | — |
| `NO_PORTAL` | `'no portal'` | [blazesbot/bot/cwc/viagem.py:77](blazesbot/bot/cwc/viagem.py#L77) | — | — |
| `NPC_DA_QUEST` | `'Courage Herald'` | [blazesbot/bot/cwc/viagem.py:72](blazesbot/bot/cwc/viagem.py#L72) | — | — |
| `PERTO_DO_NPC_DA_QUEST` | `6.0` | [blazesbot/bot/cwc/viagem.py:73](blazesbot/bot/cwc/viagem.py#L73) | — | — |
| `PROP_PASSOU` | `'passou'` | [blazesbot/bot/cwc/viagem.py:60](blazesbot/bot/cwc/viagem.py#L60) | routine.py | Até que ponto da run a líder do bot já liberou as outras contas (quem volta |
| `QUEST_DA_CWC` | `2602` | [blazesbot/bot/cwc/viagem.py:71](blazesbot/bot/cwc/viagem.py#L71) | — | A quest diária da CWC, "In the Name of Courage (lvl 70)": matar o último chefe. É do |
| `ROTA_DO_PORTAL` | `'portalDaCwc'` | [blazesbot/bot/cwc/viagem.py:56](blazesbot/bot/cwc/viagem.py#L56) | — | — |
| `TENTATIVAS_NA_FAY` | `5` | [blazesbot/bot/cwc/viagem.py:66](blazesbot/bot/cwc/viagem.py#L66) | — | A Fay de MDV: tentativas (cada uma com o teto do teleporte) e a caminhada até |
| `TETO_ATE_A_FAY` | `120.0` | [blazesbot/bot/cwc/viagem.py:67](blazesbot/bot/cwc/viagem.py#L67) | — | — |
| `TETO_NA_PORTA` | `600.0` | [blazesbot/bot/cwc/viagem.py:63](blazesbot/bot/cwc/viagem.py#L63) | — | Cada espera das contas do bot na porta. NÃO medido. |
| `CHEGOU_NA_FUGA` | `1.5` | [blazesbot/bot/damage/laco.py:44](blazesbot/bot/damage/laco.py#L44) | — | A fuga da poça segue UM destino em linha reta até chegar (a esta distância, u) |
| `PASSO_SEM_ALVO` | `0.25` | [blazesbot/bot/damage/laco.py:41](blazesbot/bot/damage/laco.py#L41) | montagem.py | Sem alvo na mira: quanto dorme antes de olhar de novo. |
| `TETO_DA_FUGA` | `5.0` | [blazesbot/bot/damage/laco.py:45](blazesbot/bot/damage/laco.py#L45) | — | — |
| `CADENCIA_DE_MONTAR` | `5.0` | [blazesbot/bot/damage/lure.py:57](blazesbot/bot/damage/lure.py#L57) | — | Desmontado: entre duas tentativas de montar, anda a pé. O jogo não deixa montar |
| `CHEGOU_NO_PONTO` | `3.0` | [blazesbot/bot/damage/lure.py:49](blazesbot/bot/damage/lure.py#L49) | — | A quantos u do ponto do circuito o lure já mira o seguinte (caminho fluido). |
| `PASSO_DO_LURE` | `0.15` | [blazesbot/bot/damage/lure.py:51](blazesbot/bot/damage/lure.py#L51) | — | De quanto em quanto tempo o clique no minimapa é renovado rumo ao ponto. |
| `PASSO_SEM_CHEFE` | `0.5` | [blazesbot/bot/damage/lure.py:53](blazesbot/bot/damage/lure.py#L53) | — | Sem chefe à vista (ou sem a minha posição): quanto dorme antes de olhar de novo. |
| `CADENCIA_DO_REVIVER` | `0.5` | [blazesbot/bot/damage/montagem.py:40](blazesbot/bot/damage/montagem.py#L40) | — | Morto: de quanto em quanto tempo procura a caixa (Jackstraw/Ok, ou Fada/Saddle). |
| `NOME_DA_FUNCAO` | `'damage'` | [blazesbot/bot/damage/montagem.py:35](blazesbot/bot/damage/montagem.py#L35) | montagem.py | — |
| `PASSO_ENTRE_TENTATIVAS` | `2.5` | [blazesbot/bot/damage/montagem.py:37](blazesbot/bot/damage/montagem.py#L37) | montagem.py | Respiro quando a conta não consegue nem começar (sem memória legível). |
| `TENTATIVAS_DE_REMIRAR` | `6` | [blazesbot/bot/damage/montagem.py:49](blazesbot/bot/damage/montagem.py#L49) | — | Revivido, quantos TABs no máximo para achar o alvo de antes (o chefe está perto). |
| `TETO_DE_MONTAR` | `3.0` | [blazesbot/bot/damage/montagem.py:47](blazesbot/bot/damage/montagem.py#L47) | — | DR Lure: quanto a tentativa de montar segura a conta (o padrão do Navigator é 12 s). |
| `TETO_DO_ATRASO_DO_REVIVER` | `30.0` | [blazesbot/bot/damage/montagem.py:45](blazesbot/bot/damage/montagem.py#L45) | — | Morto com o chefe parado (soltando o AoE) na arena: quanto, no máximo, segura |
| `DEPOIS_DO_OK` | `0.18` | [blazesbot/bot/deletador.py:173](blazesbot/bot/deletador.py#L173) | — | Assentamento depois do Ok, para o item sumir antes do clique seguinte. |
| `DISTANCIA_QUE_E_O_MESMO_ITEM` | `12` | [blazesbot/bot/deletador.py:148](blazesbot/bot/deletador.py#L148) | — | Dois casamentos a menos de tanto um do outro são o MESMO item, contado duas |
| `ESPERA_DA_BOLSA_ABRIR` | `0.58` | [blazesbot/bot/deletador.py:180](blazesbot/bot/deletador.py#L180) | afericao.py | A janela do inventário terminar de pintar depois da tecla. |
| `LIMIAR_DA_CAIXA` | `0.8` | [blazesbot/bot/deletador.py:203](blazesbot/bot/deletador.py#L203) | — | — |
| `LIMIAR_DA_REGIAO` | `0.8` | [blazesbot/bot/deletador.py:276](blazesbot/bot/deletador.py#L276) | — | — |
| `LIMIAR_DO_ICONE` | `0.8` | [blazesbot/bot/deletador.py:202](blazesbot/bot/deletador.py#L202) | — | — |
| `LIMIAR_EM_COR` | `0.85` | [blazesbot/bot/deletador.py:140](blazesbot/bot/deletador.py#L140) | — | Limiar do casamento EM COR dos itens. |
| `MAXIMO_DE_EXCLUSOES` | `20` | [blazesbot/bot/deletador.py:143](blazesbot/bot/deletador.py#L143) | raridade_do_item.py | Teto de exclusões por chamada. Um template ruim não pode esvaziar a bolsa. |
| `PASSO_DA_BOLSA_ABRIR` | `0.15` | [blazesbot/bot/deletador.py:196](blazesbot/bot/deletador.py#L196) | — | Passo entre duas perguntas pelo ícone. Cada uma custa uma captura de janela, |
| `PASSO_DA_ESPERA` | `0.08` | [blazesbot/bot/deletador.py:170](blazesbot/bot/deletador.py#L170) | ding_yin.py, laco.py, fada_reviver.py, luta_de_cave.py, morte.py, caixas_do_reviver.py, reinicio_seguro.py | — |
| `TEMPLATE_DO_ICONE` | `'btn_delete_item.png'` | [blazesbot/bot/deletador.py:205](blazesbot/bot/deletador.py#L205) | — | — |
| `TENTATIVAS_DE_FECHAR_A_BOLSA` | `2` | [blazesbot/bot/deletador.py:200](blazesbot/bot/deletador.py#L200) | — | Quantas vezes insistir para FECHAR a bolsa. Duas, porque a tecla é síncrona: |
| `TETO_DA_BOLSA_ABRIR` | `2.0` | [blazesbot/bot/deletador.py:192](blazesbot/bot/deletador.py#L192) | — | Teto da espera pela bolsa APARECER depois da tecla -- 07/09/2026. |
| `TETO_DA_CAIXA` | `1.2` | [blazesbot/bot/deletador.py:169](blazesbot/bot/deletador.py#L169) | — | Espera pela caixa de confirmação aparecer, depois do clique no ícone. |
| `TETO_DE_SEGUNDOS` | `10.0` | [blazesbot/bot/deletador.py:166](blazesbot/bot/deletador.py#L166) | fada_ociosa.py | Teto do passo inteiro (verificar + apagar), pedido do usuário. |
| `BOTAO_DA_QUEST` | `'layWorld_frmTaskEx_btAction_OnLClick(uiGetglobal("layWorld.frmTaskEx.btAction"))'` | [blazesbot/bot/dialogo_pela_memoria.py:204](blazesbot/bot/dialogo_pela_memoria.py#L204) | — | — |
| `FECHAR_O_DIALOGO` | `'local f = uiGetglobal("layWorld.frmTaskEx") if f then f:Hide() end local d = uiGetglobal("layWorld.frmDialogerEx") if d then d:Hide() end'` | [blazesbot/bot/dialogo_pela_memoria.py:202](blazesbot/bot/dialogo_pela_memoria.py#L202) | — | QUEST E DIÁLOGO SEM CLIQUE (medido na conta01, 22/11/2026; `docs/LUA-DO-CLIENTE.md`, |
| `FEITAS_HOJE` | `"(function() for _, r in pairs(uiTaskGetTaskList() or {{}}) do for _, t in pairs(r) do if t.Id == {id} then local l = t.LimitPerDay return l and (l.Current .. '/' .. l.Max) or 'x' end end end return '-' end)()"` | [blazesbot/bot/dialogo_pela_memoria.py:221](blazesbot/bot/dialogo_pela_memoria.py#L221) | — | Contador do jogo (`LimitPerDay={Max,Current}`, medido "0/3" na conta01, 23/11/2026): |
| `FOLGA_DO_LUGAR_DO_NPC` | `2` | [blazesbot/bot/dialogo_pela_memoria.py:53](blazesbot/bot/dialogo_pela_memoria.py#L53) | — | — |
| `PASSO_DA_QUEST` | `0.1` | [blazesbot/bot/dialogo_pela_memoria.py:228](blazesbot/bot/dialogo_pela_memoria.py#L228) | — | — |
| `PASSO_DA_VIAGEM_POR_COMANDO` | `0.05` | [blazesbot/bot/dialogo_pela_memoria.py:128](blazesbot/bot/dialogo_pela_memoria.py#L128) | — | — |
| `PASSO_ENTRE_INTERACT_E_COMANDO` | `0.03` | [blazesbot/bot/dialogo_pela_memoria.py:135](blazesbot/bot/dialogo_pela_memoria.py#L135) | — | — |
| `PODE_ACEITAR` | `"(function() local s = uiTaskGetCanAcceptTaskInfo() or '' return string.find(s, '{nome}', 1, true) and 1 or 0 end)()"` | [blazesbot/bot/dialogo_pela_memoria.py:216](blazesbot/bot/dialogo_pela_memoria.py#L216) | — | Busca literal (4º argumento) do nome na lista do que se pode aceitar (texto rico). |
| `QUEST_NA_LISTA` | `'(function() for _, r in pairs(uiTaskGetTaskList() or {{}}) do for _, t in pairs(r) do if t.Id == {id} then return 1 end end end return 0 end)()'` | [blazesbot/bot/dialogo_pela_memoria.py:212](blazesbot/bot/dialogo_pela_memoria.py#L212) | — | — |
| `TASK_ID_DA_JANELA` | `'(function() local f = uiGetglobal("layWorld.frmTaskEx") return f:getVisible() and f:Get("TaskID") end)()'` | [blazesbot/bot/dialogo_pela_memoria.py:210](blazesbot/bot/dialogo_pela_memoria.py#L210) | — | Só VISÍVEL: o `Hide` do `fechar` deixa o `TaskID` antigo na janela, e o 2º aceite |
| `TETO_DA_JANELA_DE_QUEST` | `2.0` | [blazesbot/bot/dialogo_pela_memoria.py:226](blazesbot/bot/dialogo_pela_memoria.py#L226) | — | A janela da quest abriu 0,8 s depois do TryAccept, e a lista mudou antes de 1 s |
| `TETO_DA_LISTA_DE_QUESTS` | `2.0` | [blazesbot/bot/dialogo_pela_memoria.py:227](blazesbot/bot/dialogo_pela_memoria.py#L227) | — | — |
| `TETO_DA_VIAGEM_POR_COMANDO` | `2.0` | [blazesbot/bot/dialogo_pela_memoria.py:127](blazesbot/bot/dialogo_pela_memoria.py#L127) | — | Prazo para a POSIÇÃO confirmar uma viagem pedida por comando. O teleporte do |
| `TETO_ENTRE_INTERACT_E_COMANDO` | `0.3` | [blazesbot/bot/dialogo_pela_memoria.py:134](blazesbot/bot/dialogo_pela_memoria.py#L134) | — | Quanto esperar o diálogo abrir entre o interact e o comando. Não é condição |
| `VOLTAS_ENTRE_APERTOS` | `4` | [blazesbot/bot/dialogo_pela_memoria.py:232](blazesbot/bot/dialogo_pela_memoria.py#L232) | — | Voltas de `PASSO_DA_QUEST` entre um aperto e outro do botão da janela de quest |
| `MOTIVO_LONGE` | `'de onde o personagem está ele não consegue voltar ao spot. Leve-o para perto do spot e clique em Devolver.'` | [blazesbot/bot/emprestimo.py:62](blazesbot/bot/emprestimo.py#L62) | — | — |
| `PASSO_DA_ESPERA_PELO_DEVOLVER` | `1.0` | [blazesbot/bot/emprestimo.py:55](blazesbot/bot/emprestimo.py#L55) | — | Passo da espera pelo botão Devolver: só lê uma flag e aceita convite. |
| `PASSO_DO_RECONVITE` | `3.0` | [blazesbot/bot/emprestimo.py:53](blazesbot/bot/emprestimo.py#L53) | — | Cadência do reconvite enquanto alguém volta de empréstimo. Decisão de |
| `TETO_DA_VOLTA` | `300.0` | [blazesbot/bot/emprestimo.py:60](blazesbot/bot/emprestimo.py#L60) | — | Teto da volta: entrou no APP e, passado isto, não chegou nem espera o |
| `SALTO_DA_ENTRADA` | `50` | [blazesbot/bot/entrar_na_cave.py:59](blazesbot/bot/entrar_na_cave.py#L59) | — | — |
| `INTERVALO_DO_AVISO_DO_RESETER` | `300.0` | [blazesbot/bot/espera_do_reseter.py:88](blazesbot/bot/espera_do_reseter.py#L88) | — | De quanto em quanto tempo repetir o aviso enquanto a trava dura. |
| `PASSO_DA_ESPERA_DO_RESETER` | `1.0` | [blazesbot/bot/espera_do_reseter.py:81](blazesbot/bot/espera_do_reseter.py#L81) | — | Cadência da espera pela conta de reset. |
| `ESPERA_DEPOIS_DE_ERRAR` | `0.333` | [blazesbot/bot/fada.py:120](blazesbot/bot/fada.py#L120) | — | Depois de uma tentativa que não pegou, espera antes da seguinte. |
| `ESPERA_ENTRE_CURAS` | `0.34` | [blazesbot/bot/fada.py:102](blazesbot/bot/fada.py#L102) | fada_dano.py | Entre uma tecla de cura e a seguinte. |
| `MAXIMO_DE_TENTATIVAS_POR_VITIMA` | `3` | [blazesbot/bot/fada.py:112](blazesbot/bot/fada.py#L112) | — | Quantas vezes tentar selecionar a MESMA vítima antes de desistir dela. |
| `PASSO_DA_CONFERENCIA_DO_ALVO` | `0.02` | [blazesbot/bot/fada.py:88](blazesbot/bot/fada.py#L88) | executor.py | — |
| `PASSO_DA_FADA` | `0.1` | [blazesbot/bot/fada.py:80](blazesbot/bot/fada.py#L80) | laco.py, fada_montagem.py | Cadência do laço da Fada quando não há nada a fazer. |
| `PISO_DO_CRITICO` | `20.0` | [blazesbot/bot/fada.py:141](blazesbot/bot/fada.py#L141) | — | O LIMIAR CRÍTICO — quando a Fada vira ambulância (23/09/2026) |
| `TETO_DA_CURA_SEGUNDOS` | `20.0` | [blazesbot/bot/fada.py:95](blazesbot/bot/fada.py#L95) | fada_dano.py, laco.py | Quanto tempo insistir numa cura antes de desistir daquela vítima. |
| `TETO_PARA_O_ALVO_VIRAR` | `0.4` | [blazesbot/bot/fada.py:87](blazesbot/bot/fada.py#L87) | — | Depois do clique no retrato, quanto esperar a memória mostrar o alvo novo. |
| `ALCANCE_ESTIMADO_DO_REVIVER` | `28.0` | [blazesbot/bot/fada_livre/ding_yin.py:35](blazesbot/bot/fada_livre/ding_yin.py#L35) | — | A MEDIR (log `[DR] de pé`): onde o jogo para a Fada antes de lançar. Os 30 u do |
| `CHEGOU_NO_PONTO_DA_VOLTA` | `4.0` | [blazesbot/bot/fada_livre/ding_yin.py:55](blazesbot/bot/fada_livre/ding_yin.py#L55) | — | — |
| `DURACAO_DO_PREPARO` | `5.0` | [blazesbot/bot/fada_livre/ding_yin.py:37](blazesbot/bot/fada_livre/ding_yin.py#L37) | — | O reviver prepara por 5 s (tooltip); nos últimos 2 s ela não larga (usuário). |
| `ESPACO_DA_VOLTA` | `8.0` | [blazesbot/bot/fada_livre/ding_yin.py:54](blazesbot/bot/fada_livre/ding_yin.py#L54) | — | A VOLTA PELO CAMINHO do jogo (Fase 1, a medir): um ponto a cada isto (u), chegou a |
| `NOME` | `'Ding Yin'` | [blazesbot/bot/fada_livre/ding_yin.py:32](blazesbot/bot/fada_livre/ding_yin.py#L32) | aceitador_de_convite.py, alvo_parado.py, afericao_do_aliado.py, deletador.py, combat.py, localizacao.py, routine.py, combate.py, routine.py, viagem.py, deletador.py, dialogo_pela_memoria.py, bosses.py, mapa_hh.py, mob_ocioso.py, ponto_do_boss.py, routine.py, routine.py, login.py, login_lista.py, login_states.py, mira_por_nome.py, nomes_do_lixo.py, routine.py, retorno_a_cidade.py, rotina_de_cave.py, time_do_app.py, atualizador.py, calibracao.py, cronometro.py, entidades.py, historico.py, indice_de_tempos.py, injecao_de_texto.py, inputs.py, janelas_da_ui.py, log_limitado.py, lugares.py, memory.py, mortes.py, petbug.py, pocas_do_chao.py, recarga_ao_vivo.py, recarga_classificador.py, registro_de_mortes.py, stone_city.py, target_hybrid.py, templates.py, achar_happy_do_pet.py, empacotar.py, importar_dados_wbot.py, publicar.py, relatorio_da_rota.py, sincronizar_nomes_do_lixo.py, vigiar_combate.py, vigiar_local.py, web_lixo.py | — |
| `PARTIDA_DO_REVIVER_DR` | `1.5` | [blazesbot/bot/fada_livre/ding_yin.py:43](blazesbot/bot/fada_livre/ding_yin.py#L43) | — | Fase 1, tudo a medir pelo log `[DR]`. Sem sair do lugar por um preparo inteiro |
| `PASSO_DA_ESPERA_DR` | `0.15` | [blazesbot/bot/fada_livre/ding_yin.py:51](blazesbot/bot/fada_livre/ding_yin.py#L51) | — | — |
| `PASSO_DA_VOLTA_DR` | `0.5` | [blazesbot/bot/fada_livre/ding_yin.py:57](blazesbot/bot/fada_livre/ding_yin.py#L57) | — | — |
| `PASSO_DO_ACOMPANHAMENTO_DR` | `0.2` | [blazesbot/bot/fada_livre/ding_yin.py:50](blazesbot/bot/fada_livre/ding_yin.py#L50) | — | A releitura enquanto a ida e o preparo correm, e a próxima olhada num morto |
| `PEDACOS_DO_CAMINHO` | `8` | [blazesbot/bot/fada_livre/ding_yin.py:40](blazesbot/bot/fada_livre/ding_yin.py#L40) | — | Pedaços do caminho conferidos contra o chefe (reta dela até o ponto do reviver). |
| `PRAZO_ENTRE_LOGS_DR` | `3.0` | [blazesbot/bot/fada_livre/ding_yin.py:47](blazesbot/bot/fada_livre/ding_yin.py#L47) | — | Esperando o chefe se afastar: o log da espera repete no máximo a cada isto. |
| `PRAZO_FINAL_SEM_LARGAR` | `2.0` | [blazesbot/bot/fada_livre/ding_yin.py:38](blazesbot/bot/fada_livre/ding_yin.py#L38) | — | — |
| `TETO_DO_REVIVER_DR` | `20.0` | [blazesbot/bot/fada_livre/ding_yin.py:45](blazesbot/bot/fada_livre/ding_yin.py#L45) | — | O teto de um reviver do Ding Yin: a ida pelo jogo mais o preparo de 5 s. |
| `TETO_POR_PONTO_DA_VOLTA` | `5.0` | [blazesbot/bot/fada_livre/ding_yin.py:56](blazesbot/bot/fada_livre/ding_yin.py#L56) | — | — |
| `CHEGOU_AO_PONTO` | `3.0` | [blazesbot/bot/fada_livre/fuga.py:105](blazesbot/bot/fada_livre/fuga.py#L105) | laco.py | Chegou ao ponto do reviver (u). |
| `DIRECOES` | `16` | [blazesbot/bot/fada_livre/fuga.py:73](blazesbot/bot/fada_livre/fuga.py#L73) | — | — |
| `DISTANCIA_DE_FUGA` | `25.0` | [blazesbot/bot/fada_livre/fuga.py:86](blazesbot/bot/fada_livre/fuga.py#L86) | laco.py | A medir (ver acima). Abaixo disto ela larga tudo e anda. |
| `DISTANCIA_PARA_LANCAR` | `28.0` | [blazesbot/bot/fada_livre/fuga.py:88](blazesbot/bot/fada_livre/fuga.py#L88) | — | Preparo de cura ou de reviver só começa com o chefe a pelo menos isto. |
| `FOLGA_DA_PAREDE` | `2.0` | [blazesbot/bot/fada_livre/fuga.py:74](blazesbot/bot/fada_livre/fuga.py#L74) | desvio_de_mobs.py | — |
| `GANHO_MINIMO` | `2.0` | [blazesbot/bot/fada_livre/fuga.py:97](blazesbot/bot/fada_livre/fuga.py#L97) | — | Longe o bastante, só anda se o ponto novo for ao menos isto mais longe: a |
| `PASSO_DO_RAIO` | `4.0` | [blazesbot/bot/fada_livre/fuga.py:100](blazesbot/bot/fada_livre/fuga.py#L100) | — | — |
| `PEDACOS_DO_TRECHO` | `10` | [blazesbot/bot/fada_livre/fuga.py:103](blazesbot/bot/fada_livre/fuga.py#L103) | fada_perto_do_aliado.py | Pedaços do trecho até o ponto, para conferir que o caminho não chega perto. |
| `PISO_DA_ESCAPADA` | `8.0` | [blazesbot/bot/fada_livre/fuga.py:94](blazesbot/bot/fada_livre/fuga.py#L94) | — | Encurralada (perto e sem ponto melhor sem chegar mais perto), o caminho pode |
| `RAIO_MAXIMO` | `16.0` | [blazesbot/bot/fada_livre/fuga.py:91](blazesbot/bot/fada_livre/fuga.py#L91) | — | Teto do centro para fora (replay: 14 -> mín. 18,5 a 6,5 u/s e 17,6 a 4 u/s; |
| `ALCANCE_DA_CURA` | `45` | [blazesbot/bot/fada_livre/laco.py:132](blazesbot/bot/fada_livre/laco.py#L132) | fada_montagem.py, fada_na_cave.py, formacao_no_chefe.py, morte.py | ALCANCES, A MEDIR (docs/decisoes/fada-livre.md): os tooltips dizem Healing 250, |
| `ALCANCE_DO_REVIVER` | `30` | [blazesbot/bot/fada_livre/laco.py:133](blazesbot/bot/fada_livre/laco.py#L133) | — | — |
| `DURACAO_DO_PURPLE_CRYSTAL` | `1200.0` | [blazesbot/bot/fada_livre/laco.py:125](blazesbot/bot/fada_livre/laco.py#L125) | — | O PURPLE CRYSTAL (usuário, 06/12/2026, ditos e não medidos): o buff dura 20 min |
| `FRACAO_DO_ALCANCE_AO_CHEGAR` | `0.6` | [blazesbot/bot/fada_livre/laco.py:135](blazesbot/bot/fada_livre/laco.py#L135) | — | Chega perto do aliado até esta fração do alcance, para não ficar na borda. |
| `MAXIMO_DE_TENTATIVAS` | `3` | [blazesbot/bot/fada_livre/laco.py:56](blazesbot/bot/fada_livre/laco.py#L56) | — | Usuário (Q4, 01/12/2026): "pode tentar 3x, mas com pelo menos 20 segundos entre |
| `PASSO_DA_ESPERA` | `0.2` | [blazesbot/bot/fada_livre/laco.py:122](blazesbot/bot/fada_livre/laco.py#L122) | deletador.py, ding_yin.py, fada_reviver.py, luta_de_cave.py, morte.py, caixas_do_reviver.py, reinicio_seguro.py | — |
| `PASSO_DA_FUGA` | `0.15` | [blazesbot/bot/fada_livre/laco.py:141](blazesbot/bot/fada_livre/laco.py#L141) | — | FUGA DO CHEFE DE AOE (`fuga.py`). Um passo pelo minimapa a cada leitura. |
| `PASSO_DA_LEITURA_DO_TIME` | `0.15` | [blazesbot/bot/fada_livre/laco.py:128](blazesbot/bot/fada_livre/laco.py#L128) | ding_yin.py, fada_pelo_jogo.py | De quanto em quanto tempo se lê o painel do time (uma chamada do gate, ~11 ms). |
| `PASSO_DO_LACO` | `0.1` | [blazesbot/bot/fada_livre/laco.py:111](blazesbot/bot/fada_livre/laco.py#L111) | — | A espera entre dois giros do laço (a mesma da Fada do APP: `PASSO_DA_FADA`). |
| `PASSO_ENTRE_CURAS` | `0.34` | [blazesbot/bot/fada_livre/laco.py:113](blazesbot/bot/fada_livre/laco.py#L113) | — | Entre dois apertos da cura (o da Fada do APP, medido em campo). |
| `PRAZO_DA_DESISTENCIA` | `10.0` | [blazesbot/bot/fada_livre/laco.py:116](blazesbot/bot/fada_livre/laco.py#L116) | — | — |
| `PRAZO_ENTRE_TENTATIVAS` | `20.0` | [blazesbot/bot/fada_livre/laco.py:57](blazesbot/bot/fada_livre/laco.py#L57) | — | — |
| `PRAZO_PARA_CONFIRMAR_A_MORTE` | `2.0` | [blazesbot/bot/fada_livre/laco.py:53](blazesbot/bot/fada_livre/laco.py#L53) | — | Medido no jogo (docs/REGRAS-DO-JOGO.md, "Morte e reviver"): HP 0 aparece de |
| `PRAZO_PARA_RELANCAR_A_CURE_SPELL` | `7.8` | [blazesbot/bot/fada_livre/laco.py:119](blazesbot/bot/fada_livre/laco.py#L119) | — | A Cure Spell dura 10 s; relançar aos ~8 s renova antes de acabar (usuário: |
| `PRAZO_SEM_PONTO_SEGURO` | `2.0` | [blazesbot/bot/fada_livre/laco.py:145](blazesbot/bot/fada_livre/laco.py#L145) | — | Sem ponto seguro ao alcance do aliado agora: tenta de novo depois disto. |
| `PRAZO_SEM_TENTAR_QUEM_ESTA_LONGE` | `6.0` | [blazesbot/bot/fada_livre/laco.py:139](blazesbot/bot/fada_livre/laco.py#L139) | — | — |
| `RECARGA_DO_PURPLE_CRYSTAL` | `300.0` | [blazesbot/bot/fada_livre/laco.py:126](blazesbot/bot/fada_livre/laco.py#L126) | — | — |
| `SALTO_QUE_NAO_E_ANDAR` | `60` | [blazesbot/bot/fada_livre/laco.py:138](blazesbot/bot/fada_livre/laco.py#L138) | montagem.py | Mais que isto entre duas voltas não é andar: é o respawn (ver `guardar_lugar`). |
| `TETO_DA_CAMINHADA` | `25.0` | [blazesbot/bot/fada_livre/laco.py:136](blazesbot/bot/fada_livre/laco.py#L136) | montagem.py | — |
| `TETO_DA_CAMINHADA_NA_FUGA` | `6.0` | [blazesbot/bot/fada_livre/laco.py:143](blazesbot/bot/fada_livre/laco.py#L143) | — | A medir: até onde ela anda atrás do ponto seguro para reviver/curar alguém. |
| `TETO_DA_CURA_SEGUNDOS` | `20.0` | [blazesbot/bot/fada_livre/laco.py:115](blazesbot/bot/fada_livre/laco.py#L115) | fada_dano.py, fada.py | O teto de uma cura num alvo; estourou, ela desiste dele por um tempo. |
| `TETO_DO_FEITICO` | `8.0` | [blazesbot/bot/fada_livre/laco.py:121](blazesbot/bot/fada_livre/laco.py#L121) | fada_reviver.py, luta_de_cave.py | O feitiço de reviver prepara por 5 s (tooltip do jogo) mais folga. |
| `NOME_DA_FUNCAO` | `'fada_livre'` | [blazesbot/bot/fada_livre/montagem.py:28](blazesbot/bot/fada_livre/montagem.py#L28) | montagem.py | — |
| `PASSO_ENTRE_TENTATIVAS` | `2.5` | [blazesbot/bot/fada_livre/montagem.py:31](blazesbot/bot/fada_livre/montagem.py#L31) | montagem.py | Respiro quando ela não consegue nem começar: sem ele, uma falha de leitura vira |
| `ALCANCE_DA_CURA` | `26` | [blazesbot/bot/fada_montagem.py:54](blazesbot/bot/fada_montagem.py#L54) | laco.py, fada_na_cave.py, formacao_no_chefe.py, morte.py | "IS TOO FAR TO HEAL!" -- o alcance do RaaskiBot (FUN_00480bd0; FaustoBot |
| `SEGUNDOS_ENTRE_TENTATIVAS` | `1.0` | [blazesbot/bot/fada_montagem.py:39](blazesbot/bot/fada_montagem.py#L39) | — | Respiro quando a Fada não consegue nem começar (memória fechada, por exemplo). |
| `BARRA_DA_PROPRIA_VIDA` | `'fairy_self_heal_below_hp'` | [blazesbot/bot/fada_na_cave.py:55](blazesbot/bot/fada_na_cave.py#L55) | — | O campo da config da cave com a barra em que a Fada passa na frente (só a CWC tem). |
| `FRACAO_DO_CRITICO` | `0.5` | [blazesbot/bot/fada_na_cave.py:69](blazesbot/bot/fada_na_cave.py#L69) | — | Crítico = abaixo desta fração da barra "começar a curar" (usuário, 12/12/2026: com a |
| `PASSO_DA_CURA_EM_MIM` | `0.1` | [blazesbot/bot/fada_na_cave.py:49](blazesbot/bot/fada_na_cave.py#L49) | — | Passo entre dois toques da cura em si mesma (a `ESPERA_DA_TECLA` do combate). |
| `PASSO_DA_CURA_NA_ROTA` | `0.3` | [blazesbot/bot/fada_na_cave.py:47](blazesbot/bot/fada_na_cave.py#L47) | — | — |
| `PASSO_DA_MIRA_NO_RETRATO` | `0.05` | [blazesbot/bot/fada_na_cave.py:63](blazesbot/bot/fada_na_cave.py#L63) | — | — |
| `TETO_DA_CURA_EM_MIM` | `15.0` | [blazesbot/bot/fada_na_cave.py:51](blazesbot/bot/fada_na_cave.py#L51) | — | Teto da cura em si mesma até a vida cheia. NÃO medido. |
| `TETO_DA_CURA_NA_ROTA` | `45.0` | [blazesbot/bot/fada_na_cave.py:46](blazesbot/bot/fada_na_cave.py#L46) | — | Teto da cura de uma parada: Fada sem mana ou aliado fora de alcance não prende a |
| `TETO_DA_CURA_NO_CHEFE` | `15.0` | [blazesbot/bot/fada_na_cave.py:59](blazesbot/bot/fada_na_cave.py#L59) | — | Fada híbrida no chefe: teto da cura de UM personagem até a vida cheia. Aliado que |
| `TETO_DA_MIRA_NO_RETRATO` | `0.5` | [blazesbot/bot/fada_na_cave.py:62](blazesbot/bot/fada_na_cave.py#L62) | — | Do clique no retrato até a mira estar nele: pergunta a cada passo, até o teto (o |
| `TETO_DA_VEZ_DOS_ALIADOS` | `5.0` | [blazesbot/bot/fada_na_cave.py:53](blazesbot/bot/fada_na_cave.py#L53) | — | Passado esse teto sem encher, por quanto tempo os aliados vêm antes dela. NÃO medido. |
| `TETO_DO_ESQUECIMENTO_DO_ALIADO` | `5.0` | [blazesbot/bot/fada_na_cave.py:66](blazesbot/bot/fada_na_cave.py#L66) | — | Retrato que não pegou: a Fada esquece esse aliado por este tempo e segue atacando, |
| `VIDA_CHEIA` | `100` | [blazesbot/bot/fada_na_cave.py:43](blazesbot/bot/fada_na_cave.py#L43) | — | — |
| `VIDA_CURADA` | `98` | [blazesbot/bot/fada_na_cave.py:42](blazesbot/bot/fada_na_cave.py#L42) | luta.py | A Fada cura até a vida de todos passar disto (o `VIDA_ATE_CURAR` do combate). |
| `VIDA_PARA_DESCER_NA_ROTA` | `80` | [blazesbot/bot/fada_na_cave.py:40](blazesbot/bot/fada_na_cave.py#L40) | — | Andando pela rota, a Fada só desce com alguém abaixo disto. NÃO medido. |
| `SEGUNDOS_DE_CUIDADO_LONGO` | `12.0` | [blazesbot/bot/fada_ociosa.py:68](blazesbot/bot/fada_ociosa.py#L68) | — | Por quanto tempo vale a batida dada ANTES de uma tarefa longa da ociosa. |
| `SEGUNDOS_ENTRE_CONFERENCIAS_DO_PONTO` | `3.0` | [blazesbot/bot/fada_ociosa.py:61](blazesbot/bot/fada_ociosa.py#L61) | laco.py, fada_montagem.py | De quanto em quanto tempo a Fada confere se saiu do ponto inicial. |
| `SEGUNDOS_ENTRE_CUIDADOS` | `30.0` | [blazesbot/bot/fada_ociosa.py:47](blazesbot/bot/fada_ociosa.py#L47) | laco.py | De quanto em quanto tempo a Fada cuida do pet e da bolsa, ESTANDO OCIOSA. |
| `PASSO_DA_LEITURA_DO_TIME` | `0.3` | [blazesbot/bot/fada_pelo_jogo.py:42](blazesbot/bot/fada_pelo_jogo.py#L42) | ding_yin.py, laco.py | Uma leitura custa uma chamada do gate (~11 ms medidos em 13/11/2026); a Fada |
| `PASSO_DE_CHEGAR_PERTO` | `0.2` | [blazesbot/bot/fada_perto_do_aliado.py:38](blazesbot/bot/fada_perto_do_aliado.py#L38) | — | — |
| `PEDACOS_DO_TRECHO` | `20` | [blazesbot/bot/fada_perto_do_aliado.py:40](blazesbot/bot/fada_perto_do_aliado.py#L40) | fuga.py | O trecho até o companheiro, em pedaços, para achar até onde dá sem entrar no AoE. |
| `TETO_DA_CURA_SEM_EFEITO` | `2.0` | [blazesbot/bot/fada_perto_do_aliado.py:42](blazesbot/bot/fada_perto_do_aliado.py#L42) | — | A medir: cura sem a mana cair nem a vida subir por este tempo vira uma linha no log. |
| `TETO_DE_CHEGAR_PERTO` | `8.0` | [blazesbot/bot/fada_perto_do_aliado.py:37](blazesbot/bot/fada_perto_do_aliado.py#L37) | — | A medir na próxima run do Bob: quanto ela anda atrás de um companheiro sumido. |
| `INTERVALO_DE_REAFIRMAR_O_FOLLOW` | `4.0` | [blazesbot/bot/fada_que_segue.py:61](blazesbot/bot/fada_que_segue.py#L61) | — | De quanto em quanto tempo reafirmar a tecla de seguir. |
| `PASSO_DO_ACOMPANHAMENTO` | `0.3` | [blazesbot/bot/fada_que_segue.py:54](blazesbot/bot/fada_que_segue.py#L54) | caminho_do_jogo.py, retorno_ao_spot.py | Quanto esperar entre duas leituras enquanto acompanha o líder. |
| `PASSO_DO_PET_NA_LARGADA` | `0.5` | [blazesbot/bot/fada_que_segue.py:66](blazesbot/bot/fada_que_segue.py#L66) | — | — |
| `TETO_DO_PET_NA_LARGADA` | `10.0` | [blazesbot/bot/fada_que_segue.py:65](blazesbot/bot/fada_que_segue.py#L65) | — | Teto para o pet aparecer depois da tecla, na largada: o mesmo do `ensure_pet` |
| `JANELA_DE_TENTATIVAS` | `10.0` | [blazesbot/bot/fada_reviver.py:71](blazesbot/bot/fada_reviver.py#L71) | luta_de_cave.py | Por quanto tempo a Fada insiste num mesmo morto antes de passar adiante. |
| `MAXIMO_DE_TOQUES` | `3` | [blazesbot/bot/fada_reviver.py:89](blazesbot/bot/fada_reviver.py#L89) | luta_de_cave.py | Teto de TOQUES na janela, independente do relógio. |
| `PASSO_DA_ESPERA` | `0.2` | [blazesbot/bot/fada_reviver.py:80](blazesbot/bot/fada_reviver.py#L80) | deletador.py, ding_yin.py, laco.py, luta_de_cave.py, morte.py, caixas_do_reviver.py, reinicio_seguro.py | Passo entre duas perguntas enquanto o feitiço prepara. |
| `TETO_DO_FEITICO` | `8.0` | [blazesbot/bot/fada_reviver.py:77](blazesbot/bot/fada_reviver.py#L77) | laco.py, luta_de_cave.py | Quanto se espera o feitiço pegar depois de apertar a tecla. |
| `RECARGA_DA_CURE_SPELL` | `1.5` | [blazesbot/bot/fada_sem_parar.py:24](blazesbot/bot/fada_sem_parar.py#L24) | — | Fatos da skill no jogo (tooltip da Cure Spell, 25/11/2026), não medição do bot. |
| `SEGUNDOS_PARA_RELANCAR_A_CURE_SPELL` | `8.0` | [blazesbot/bot/fada_sem_parar.py:26](blazesbot/bot/fada_sem_parar.py#L26) | — | O efeito dura 10 s; relançar aos 8 s renova antes de acabar (usuário). |
| `CADENCIA_DA_FAXINA` | `300.0` | [blazesbot/bot/faxina_de_pets.py:34](blazesbot/bot/faxina_de_pets.py#L34) | — | Uma volta a cada 5 min. O vazamento medido sem a coleta foi de ~50 |
| `LIMITE_DE_ENTIDADES` | `1000` | [blazesbot/bot/faxina_de_pets.py:38](blazesbot/bot/faxina_de_pets.py#L38) | diagnostico_do_alvo.py, indice_de_tempos.py, memory.py, target_hybrid.py | Acima disto, limpeza radical. Medido 25/10/2026: depois de limpar, Stone |
| `FRACA_LONGE_DEMAIS` | `15` | [blazesbot/bot/fila_da_rota.py:37](blazesbot/bot/fila_da_rota.py#L37) | — | A forte do resgate para quando a fraca passa disto, e "perto" da fraca morta é |
| `JANELA_FECHADA` | `'-'` | [blazesbot/bot/fila_da_rota.py:144](blazesbot/bot/fila_da_rota.py#L144) | — | — |
| `JUNTAS` | `'juntas:'` | [blazesbot/bot/fila_da_rota.py:146](blazesbot/bot/fila_da_rota.py#L146) | executor.py, coords.py, cronometro.py | "juntas:<fraca>" = a líder chegou onde a fraca revivida espera: as duas saem. |
| `NOS_SEM_TENTAR_MONTAR` | `5` | [blazesbot/bot/fila_da_rota.py:155](blazesbot/bot/fila_da_rota.py#L155) | — | Cada nó da volta: a tolerância e o teto da ida (`hollow/andador`, 5 u e ~20 s). |
| `PASSO_ATE_O_PONTO` | `50` | [blazesbot/bot/fila_da_rota.py:160](blazesbot/bot/fila_da_rota.py#L160) | — | Cada perna do resgate em trechos abaixo do alcance do clique de minimapa (61 u, |
| `PASSO_DA_FILA` | `0.1` | [blazesbot/bot/fila_da_rota.py:40](blazesbot/bot/fila_da_rota.py#L40) | — | — |
| `PASSO_DO_RESGATE` | `0.5` | [blazesbot/bot/fila_da_rota.py:151](blazesbot/bot/fila_da_rota.py#L151) | — | — |
| `PERTO_DO_PONTO_SEGURO` | `7` | [blazesbot/bot/fila_da_rota.py:44](blazesbot/bot/fila_da_rota.py#L44) | — | — |
| `PROP_RESGATE` | `'resgate'` | [blazesbot/bot/fila_da_rota.py:143](blazesbot/bot/fila_da_rota.py#L143) | — | — |
| `REPUXADAS_POR_RUN` | `2` | [blazesbot/bot/fila_da_rota.py:164](blazesbot/bot/fila_da_rota.py#L164) | — | A líder morta na limpeza puxa os mobs de novo no máximo isto por run; depois, o |
| `TETO_ATE_O_PONTO` | `40.0` | [blazesbot/bot/fila_da_rota.py:161](blazesbot/bot/fila_da_rota.py#L161) | — | — |
| `TETO_DA_FILA` | `30.0` | [blazesbot/bot/fila_da_rota.py:39](blazesbot/bot/fila_da_rota.py#L39) | corrida_na_rota.py | Teto de cada espera, por nó: conta travada ou morta não prende a outra. NÃO medido. |
| `TETO_DA_PASSAGEM_DA_FRACA` | `45.0` | [blazesbot/bot/fila_da_rota.py:43](blazesbot/bot/fila_da_rota.py#L43) | — | A forte, no nó antes da limpeza, espera a fraca passar e chegar ao ponto seguro. |
| `TETO_DO_RESGATE` | `360.0` | [blazesbot/bot/fila_da_rota.py:150](blazesbot/bot/fila_da_rota.py#L150) | — | Teto da líder esperando a fraca reviver, e da fraca esperando a líder chamar. |
| `TETO_POR_NO_NA_VOLTA` | `20.0` | [blazesbot/bot/fila_da_rota.py:157](blazesbot/bot/fila_da_rota.py#L157) | — | — |
| `TOLERANCIA_NA_VOLTA` | `5` | [blazesbot/bot/fila_da_rota.py:156](blazesbot/bot/fila_da_rota.py#L156) | — | — |
| `ESPERA_DO_PASSO` | `0.2` | [blazesbot/bot/formacao_no_chefe.py:58](blazesbot/bot/formacao_no_chefe.py#L58) | — | — |
| `ESPERA_DO_PASSO_DE_KITE` | `0.2` | [blazesbot/bot/formacao_no_chefe.py:60](blazesbot/bot/formacao_no_chefe.py#L60) | routine.py | `Kite` do FaustoBot. |
| `FOLGA_DO_POSTO` | `2` | [blazesbot/bot/formacao_no_chefe.py:53](blazesbot/bot/formacao_no_chefe.py#L53) | — | A Fada volta ao posto quando está a mais que isto dele. NÃO medido. |
| `LADO_DA_FADA` | `10` | [blazesbot/bot/formacao_no_chefe.py:46](blazesbot/bot/formacao_no_chefe.py#L46) | — | O atacante para a isto da Fada, entre ela e o chefe. NÃO medido. |
| `MARGEM_DA_FORMACAO` | `1` | [blazesbot/bot/formacao_no_chefe.py:49](blazesbot/bot/formacao_no_chefe.py#L49) | — | "O chefe no meio": ele está mais perto da Fada que o atacante por mais que isto |
| `MENOR_TRECHO` | `2` | [blazesbot/bot/formacao_no_chefe.py:55](blazesbot/bot/formacao_no_chefe.py#L55) | — | O atacante não anda trechos menores que isto (`passo_ate`). |
| `OLHADA_DA_FORMACAO` | `0.8` | [blazesbot/bot/formacao_no_chefe.py:57](blazesbot/bot/formacao_no_chefe.py#L57) | — | Uma olhada na formação a cada isto; cada passo de minimapa espera isto. |
| `RECUO_DA_FADA` | `5` | [blazesbot/bot/formacao_no_chefe.py:51](blazesbot/bot/formacao_no_chefe.py#L51) | — | Cada recuo da Fada, para longe do chefe. NÃO medido. |
| `NIVEL_DO_SELO_DO_HOLLOW` | `75` | [blazesbot/bot/gerente.py:45](blazesbot/bot/gerente.py#L45) | — | O selo de Hollow só aparece acima deste nível (usuário, 10/12/2026: "só coloca |
| `TETO_DA_BUSCA` | `15.0` | [blazesbot/bot/hh/bosses.py:29](blazesbot/bot/hh/bosses.py#L29) | — | Teto da ida até o boss que ficou no lugar dele (24 a 27 u, 22/12/2026). |
| `FATIA_DA_ESPERA` | `0.5` | [blazesbot/bot/hh/cura_entre_bosses.py:52](blazesbot/bot/hh/cura_entre_bosses.py#L52) | context.py, petbug.py | Fatia da espera da Super Skill e da poção: relê a vida (sai cedo no alvo) e a |
| `MAXIMO_DE_POCOES_NA_PORTA` | `4` | [blazesbot/bot/hh/cura_entre_bosses.py:194](blazesbot/bot/hh/cura_entre_bosses.py#L194) | — | Duas a três enchem quem chega com 40 a 60%; mais que isso é apanhar sem parar. |
| `OLHADA_NA_PORTA` | `0.5` | [blazesbot/bot/hh/cura_entre_bosses.py:192](blazesbot/bot/hh/cura_entre_bosses.py#L192) | — | — |
| `VIDA_CRITICA_PCT` | `15.0` | [blazesbot/bot/hh/cura_entre_bosses.py:48](blazesbot/bot/hh/cura_entre_bosses.py#L48) | — | "Abaixo de 15% é vida crítica" -- o número do usuário (25/10/2026). Também vai |
| `VIDA_QUE_PROVA_O_EFEITO` | `2.0` | [blazesbot/bot/hh/cura_entre_bosses.py:195](blazesbot/bot/hh/cura_entre_bosses.py#L195) | — | — |
| `DESLOCAMENTO_MAXIMO` | `2.0` | [blazesbot/bot/hh/dupla.py:61](blazesbot/bot/hh/dupla.py#L61) | — | Em unidades da posição da memória. O usuário pediu ~4 e deixou calcular. |
| `DISTANCIA_DO_COLADO` | `12.0` | [blazesbot/bot/hh/dupla.py:76](blazesbot/bot/hh/dupla.py#L76) | — | Colado 0-9 u e parado 14-33 u (Purple, 07/11/2026); na Dupla os Lecher longe |
| `PASSO_DA_OLHADA` | `1.0` | [blazesbot/bot/hh/dupla.py:79](blazesbot/bot/hh/dupla.py#L79) | readicao.py | A tabela inteira (512 slots) a cada leitura do laço (~6/s) pesaria a luta toda; |
| `CORTE_DA_ULTIMA_ANDADA` | `0.5` | [blazesbot/bot/hh/entrada.py:101](blazesbot/bot/hh/entrada.py#L101) | — | Onde se corta a última andada do minimapa: fração da distância que ela tinha ao |
| `ENTRE_TENTATIVAS_DA_MUTUAL` | `1.0` | [blazesbot/bot/hh/entrada.py:105](blazesbot/bot/hh/entrada.py#L105) | — | Entre uma tentativa do painel e a seguinte. Curto: o custo da volta é o |
| `LINK_ENTRAR_HH` | `'link_enter_hh.png'` | [blazesbot/bot/hh/entrada.py:75](blazesbot/bot/hh/entrada.py#L75) | — | — |
| `LINK_SAIR_HH` | `'link_leave_hh.png'` | [blazesbot/bot/hh/entrada.py:77](blazesbot/bot/hh/entrada.py#L77) | — | O link do diálogo do `Servant Child`, DENTRO da cave. |
| `LINK_WEST_SUBURB` | `'link_west_suburb.png'` | [blazesbot/bot/hh/entrada.py:74](blazesbot/bot/hh/entrada.py#L74) | — | Links dentro dos diálogos, localizados por imagem. |
| `MIRA_NO_PONTO_DA_SAIDA` | `0.9` | [blazesbot/bot/hh/entrada.py:144](blazesbot/bot/hh/entrada.py#L144) | — | ONDE A CAMINHADA DA SAÍDA PARA -- e é um número DIFERENTE do de clicar |
| `PASSO_DA_ESPERA_DA_ENTRADA` | `0.02` | [blazesbot/bot/hh/entrada.py:186](blazesbot/bot/hh/entrada.py#L186) | — | — |
| `PASSO_DA_ESPERA_DO_TELEPORTE` | `0.08` | [blazesbot/bot/hh/entrada.py:206](blazesbot/bot/hh/entrada.py#L206) | ui_service.py, vendedor.py | — |
| `SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR` | `1.8` | [blazesbot/bot/hh/entrada.py:108](blazesbot/bot/hh/entrada.py#L108) | entrada.py, mapa_pcp.py | Quanto tempo dar a cada tentativa de encostar no ponto exato. |
| `TENTATIVAS_DE_CHEGAR_PELA_MUTUAL` | `3` | [blazesbot/bot/hh/entrada.py:93](blazesbot/bot/hh/entrada.py#L93) | — | Quantas vezes reabrir o painel de arredores e reclicar no NPC da porta. |
| `TENTATIVAS_DE_POSICIONAR` | `3` | [blazesbot/bot/hh/entrada.py:82](blazesbot/bot/hh/entrada.py#L82) | — | Quantas vezes refazer a caminhada pelo painel de arredores antes de desistir |
| `TETO_DA_ENTRADA` | `0.04` | [blazesbot/bot/hh/entrada.py:185](blazesbot/bot/hh/entrada.py#L185) | routine.py, routine.py | 0,25 -> 0,12 EM 11/09/2026, E O NÚMERO SAIU DO LOG |
| `TETO_DA_ENTRADA_NA_REDESCOBERTA` | `0.75` | [blazesbot/bot/hh/entrada.py:193](blazesbot/bot/hh/entrada.py#L193) | — | A REDESCOBERTA PERGUNTA EM VEZ DE DORMIR (30/09/2026, P1 da auditoria). O |
| `TETO_DA_SAIDA` | `3.0` | [blazesbot/bot/hh/entrada.py:202](blazesbot/bot/hh/entrada.py#L202) | relancar_o_bot.py | A CONFIRMAÇÃO DA SAÍDA é mais generosa que a da entrada, e de propósito. |
| `TETO_DO_TELEPORTE` | `2.0` | [blazesbot/bot/hh/entrada.py:205](blazesbot/bot/hh/entrada.py#L205) | conversa_com_npc.py, routine.py, viagem.py, fluxo.py, routine.py | Teto da espera pelo teleporte do Fay. |
| `PASSO_ESPERANDO_O_LIDER` | `0.5` | [blazesbot/bot/hh/fada.py:73](blazesbot/bot/hh/fada.py#L73) | fada.py | — |
| `PASSO_DO_ESC_ANTES_DA_BOLSA` | `0.25` | [blazesbot/bot/hh/manutencao.py:45](blazesbot/bot/hh/manutencao.py#L45) | — | — |
| `TETO_DE_ESC_ANTES_DA_BOLSA` | `3` | [blazesbot/bot/hh/manutencao.py:44](blazesbot/bot/hh/manutencao.py#L44) | — | Teto de ESC e espera entre eles: NÃO medidos (chute conservador); medir no jogo. |
| `AREA_INTERNA_NAO_MEDIDA` | `'HH (área não medida)'` | [blazesbot/bot/hh/mapa_hh.py:94](blazesbot/bot/hh/mapa_hh.py#L94) | — | Marcador de área NÃO medida. Nenhum waypoint o carrega desde 26/09/2026; fica |
| `BOSS_1` | `'Fa-Yuan'` | [blazesbot/bot/hh/mapa_hh.py:210](blazesbot/bot/hh/mapa_hh.py#L210) | bosses.py, cura_entre_bosses.py, mob_ocioso.py | Os quatro bosses |
| `BOSS_2` | `'Dupla'` | [blazesbot/bot/hh/mapa_hh.py:211](blazesbot/bot/hh/mapa_hh.py#L211) | bosses.py, cura_entre_bosses.py, dupla.py, mob_ocioso.py | — |
| `BOSS_3` | `'Green Robmaster'` | [blazesbot/bot/hh/mapa_hh.py:212](blazesbot/bot/hh/mapa_hh.py#L212) | bosses.py, cura_entre_bosses.py, mob_ocioso.py | — |
| `BOSS_4` | `'Purple'` | [blazesbot/bot/hh/mapa_hh.py:213](blazesbot/bot/hh/mapa_hh.py#L213) | bosses.py, mob_ocioso.py | — |
| `DESTINO_DO_TRANSPORTE` | `'West Suburb of Stone City'` | [blazesbot/bot/hh/mapa_hh.py:130](blazesbot/bot/hh/mapa_hh.py#L130) | — | O destino no diálogo do Fay. **SÓ APARECE ROLANDO A LISTA ATÉ O FIM.** |
| `ETAPA_DENTRO` | `'dentro da cave'` | [blazesbot/bot/hh/mapa_hh.py:679](blazesbot/bot/hh/mapa_hh.py#L679) | entrada.py, routine.py | EM QUE ETAPA DA VIAGEM O PERSONAGEM ESTÁ |
| `ETAPA_LONGE` | `'longe, viagem completa'` | [blazesbot/bot/hh/mapa_hh.py:683](blazesbot/bot/hh/mapa_hh.py#L683) | entrada.py, routine.py | — |
| `ETAPA_NA_PORTA` | `'na porta da cave'` | [blazesbot/bot/hh/mapa_hh.py:680](blazesbot/bot/hh/mapa_hh.py#L680) | routine.py | — |
| `ETAPA_NA_VIZINHANCA` | `'já passei do teleporte'` | [blazesbot/bot/hh/mapa_hh.py:681](blazesbot/bot/hh/mapa_hh.py#L681) | routine.py | — |
| `ETAPA_PERTO_DA_CAVE` | `'perto da cave'` | [blazesbot/bot/hh/mapa_hh.py:682](blazesbot/bot/hh/mapa_hh.py#L682) | routine.py | — |
| `FOLGA_DA_CAIXA` | `25` | [blazesbot/bot/hh/mapa_hh.py:580](blazesbot/bot/hh/mapa_hh.py#L580) | mapa_bc.py | A caixa que envolve o interior da cave |
| `GRUPO_DOS_ARREDORES` | `'Outside Black Wind Camp'` | [blazesbot/bot/hh/mapa_hh.py:79](blazesbot/bot/hh/mapa_hh.py#L79) | — | O grupo do painel de arredores naquele lugar. Serve para conferir que o painel |
| `NOME_DA_INSTANCIA` | `'Happiness Hall'` | [blazesbot/bot/hh/mapa_hh.py:90](blazesbot/bot/hh/mapa_hh.py#L90) | relatorio_da_rota.py | O QUE "HH" SIGNIFICA: **Happiness Hall**. |
| `NPC_DA_ENTRADA` | `'Elite Axe Monk Soldier'` | [blazesbot/bot/hh/mapa_hh.py:182](blazesbot/bot/hh/mapa_hh.py#L182) | entrada.py | O NPC com quem se fala para entrar na cave. |
| `NPC_DA_SAIDA` | `'Servant Child'` | [blazesbot/bot/hh/mapa_hh.py:451](blazesbot/bot/hh/mapa_hh.py#L451) | entrada.py, routine.py | Do boss 4 até o ponto de onde se sai da cave pelo NPC. |
| `PRECISAO_NO_PONTO_DA_ENTRADA` | `1.5` | [blazesbot/bot/hh/mapa_hh.py:169](blazesbot/bot/hh/mapa_hh.py#L169) | entrada.py, routine.py | Folga aceita para considerar que já se está no ponto de conversa. |
| `PRECISAO_NO_PONTO_DA_SAIDA` | `3.0` | [blazesbot/bot/hh/mapa_hh.py:463](blazesbot/bot/hh/mapa_hh.py#L463) | mapa_bc.py, routine.py, ui_service.py, entrada.py | COM QUE PRECISÃO É PRECISO ESTAR NELE ANTES DE CLICAR. |
| `PRECISAO_PARA_ABRIR_OS_ARREDORES` | `12` | [blazesbot/bot/hh/mapa_hh.py:651](blazesbot/bot/hh/mapa_hh.py#L651) | entrada.py | Com que precisão é preciso estar em cada um deles. |
| `RAIO_DA_PORTA` | `30` | [blazesbot/bot/hh/mapa_hh.py:714](blazesbot/bot/hh/mapa_hh.py#L714) | entrada.py | Quão perto da porta ainda conta como "estou nela". |
| `ROTULO_DE_TELA_DA_CHEGADA` | `'Happiness Hall Dungeon'` | [blazesbot/bot/hh/mapa_hh.py:102](blazesbot/bot/hh/mapa_hh.py#L102) | — | AS ÁREAS DE DENTRO (a medição está no cabeçalho). As quatro salas são o que |
| `TABS_ENTRE_OS_ALVOS_DO_PONTO` | `2` | [blazesbot/bot/hh/mapa_hh.py:297](blazesbot/bot/hh/mapa_hh.py#L297) | — | Quantos TABs dar depois de cada morte, num ponto com mais de um alvo. |
| `TOLERANCIA_DA_ROTA` | `3` | [blazesbot/bot/hh/mapa_hh.py:175](blazesbot/bot/hh/mapa_hh.py#L175) | andador_de_cave.py, mapa_bc.py, rota_da_fay.py, navegacao.py, mapa_pcp.py, rota.py, trilha.py | A que distância de um waypoint da rota (`Navigator.seguir_rota`) ele conta |
| `ALCANCE_DE_ATAQUE` | `2.0` | [blazesbot/bot/hh/mob_ocioso.py:86](blazesbot/bot/hh/mob_ocioso.py#L86) | — | — |
| `DISTANCIA_DO_OCIOSO` | `12.0` | [blazesbot/bot/hh/mob_ocioso.py:72](blazesbot/bot/hh/mob_ocioso.py#L72) | dupla.py | Corte medido: colado 0-9 u, parado 14-33 u (07/11/2026). |
| `DISTANCIA_PARA_ATACAR` | `0.0` | [blazesbot/bot/hh/mob_ocioso.py:64](blazesbot/bot/hh/mob_ocioso.py#L64) | — | — |
| `QUEDA_QUE_PROVA_DANO` | `1.0` | [blazesbot/bot/hh/mob_ocioso.py:94](blazesbot/bot/hh/mob_ocioso.py#L94) | — | Queda da vida do personagem (em %) que prova que alguém está batendo. |
| `SOLTAR_POR_LUTA` | `10` | [blazesbot/bot/hh/mob_ocioso.py:91](blazesbot/bot/hh/mob_ocioso.py#L91) | — | Quantos F1 de "ignorar" por luta, no máximo. |
| `VETOS_ANTES_DE_DESISTIR` | `3` | [blazesbot/bot/hh/ponto_do_boss.py:64](blazesbot/bot/hh/ponto_do_boss.py#L64) | routine.py | Quantos vetos SEGUIDOS de rollback um mesmo trecho aguenta antes de a rotina |
| `ENTRE_TENTATIVAS_DE_SAIR` | `1.0` | [blazesbot/bot/hh/routine.py:148](blazesbot/bot/hh/routine.py#L148) | — | Entre uma tentativa de sair e a seguinte. Maior que o da entrada porque cada |
| `PASSO_DENTRO_DA_CAVE` | `0.05` | [blazesbot/bot/hh/routine.py:118](blazesbot/bot/hh/routine.py#L118) | routine.py, routine.py | Quanto esperar entre estados DENTRO da cave. |
| `PASSO_FORA_DA_CAVE` | `0.15` | [blazesbot/bot/hh/routine.py:119](blazesbot/bot/hh/routine.py#L119) | routine.py, routine.py | — |
| `SEGUNDOS_PARA_ENGAJAR` | `5.0` | [blazesbot/bot/hh/routine.py:135](blazesbot/bot/hh/routine.py#L135) | ponto_do_boss.py | Quanto esperar, num ponto de batalha, para a flag de combate LIGAR. |
| `TOLERANCIA_DO_PONTO` | `15` | [blazesbot/bot/hh/routine.py:156](blazesbot/bot/hh/routine.py#L156) | — | Quanto o personagem pode estar longe do ponto do boss e ainda contar como |
| `CARRINHO_DY` | `270` | [blazesbot/bot/hh/vendedor.py:101](blazesbot/bot/hh/vendedor.py#L101) | — | A grade de baixo, o carrinho: cada lote clicado aparece no próximo slot. |
| `ICONE_DA_POCAO_NA_LOJA` | `'pocao_de_vida_loja.png'` | [blazesbot/bot/hh/vendedor.py:94](blazesbot/bot/hh/vendedor.py#L94) | — | Todos os níveis têm este ícone; o mais forte é o último da grade (usuário). |
| `LINK_DE_COMPRAR` | `'link_purchase_item.png'` | [blazesbot/bot/hh/vendedor.py:92](blazesbot/bot/hh/vendedor.py#L92) | vendor.py | — |
| `NOME_DA_POCAO_NA_LOJA` | `'Healing Potion'` | [blazesbot/bot/hh/vendedor.py:96](blazesbot/bot/hh/vendedor.py#L96) | — | O começo do nome na loja ("Healing Potion (lvl 8)"), para a compra por comando. |
| `POCOES_POR_LOTE` | `5` | [blazesbot/bot/hh/vendedor.py:82](blazesbot/bot/hh/vendedor.py#L82) | — | A REPOSIÇÃO DE POÇÃO DE HP (03/11/2026, só na HH; pedido do usuário): a cada 5 |
| `PRECISAO_NO_PONTO_DA_VENDA` | `1.5` | [blazesbot/bot/hh/vendedor.py:75](blazesbot/bot/hh/vendedor.py#L75) | — | Folga aceita para considerar que se está no ponto de clicar no vendedor. |
| `SEGUNDOS_POR_TENTATIVA` | `1.8` | [blazesbot/bot/hh/vendedor.py:105](blazesbot/bot/hh/vendedor.py#L105) | — | — |
| `TENTATIVAS_DE_ENCOSTAR` | `4` | [blazesbot/bot/hh/vendedor.py:104](blazesbot/bot/hh/vendedor.py#L104) | entrada.py, fada.py, mapa_pcp.py, routine.py | Quantas vezes tentar encostar no ponto antes de desistir da venda. |
| `PASSO_DA_OLHADA_EM_STONE` | `2.0` | [blazesbot/bot/hollow/andador.py:52](blazesbot/bot/hollow/andador.py#L52) | — | Mais longe do fim que o 1º nó, o caminho do jogo vai só a ele e o ajuste fecha o |
| `PROP_CONTA_FRACA` | `'contaFraca'` | [blazesbot/bot/hollow/andador.py:130](blazesbot/bot/hollow/andador.py#L130) | combate.py, time_hollow.py | -- a fila na rota toHollow: a conta FRACA nunca vai na frente (usuário, 28/11/2026). |
| `PROP_HOLLOW` | `'hollowRun'` | [blazesbot/bot/hollow/andador.py:131](blazesbot/bot/hollow/andador.py#L131) | routine.py, time_hollow.py | — |
| `PROP_LIMPEZA` | `'limpezaFeita'` | [blazesbot/bot/hollow/andador.py:133](blazesbot/bot/hollow/andador.py#L133) | combate.py | — |
| `PROP_SO_LW` | `'lwOnly'` | [blazesbot/bot/hollow/andador.py:132](blazesbot/bot/hollow/andador.py#L132) | fluxo.py, routine.py, time_hollow.py | — |
| `RAIO_DE_LAUREL` | `80` | [blazesbot/bot/hollow/andador.py:85](blazesbot/bot/hollow/andador.py#L85) | — | A largada do LW (Bob e conta02, 26/11/2026): a etapa gravada zera ao ligar a |
| `PASSO_DA_LIMPEZA` | `0.2` | [blazesbot/bot/hollow/combate.py:17](blazesbot/bot/hollow/combate.py#L17) | — | — |
| `RAIO_DA_LIMPEZA_DO_LW` | `5` | [blazesbot/bot/hollow/combate.py:16](blazesbot/bot/hollow/combate.py#L16) | — | — |
| `TETO_DA_ESPERA_DO_TIME_NO_SSC` | `360.0` | [blazesbot/bot/hollow/combate.py:103](blazesbot/bot/hollow/combate.py#L103) | — | A CURA NA ENTRADA DO SSC (usuário, 29/11/2026): cada um até o HP seguro da aba |
| `CLIQUES_EM_OUTRO_NPC` | `30` | [blazesbot/bot/hollow/conversa.py:58](blazesbot/bot/hollow/conversa.py#L58) | — | — |
| `ERROS_ATE_DESISTIR` | `5` | [blazesbot/bot/hollow/conversa.py:57](blazesbot/bot/hollow/conversa.py#L57) | — | — |
| `ERROS_ATE_ENTREGAR` | `2` | [blazesbot/bot/hollow/conversa.py:56](blazesbot/bot/hollow/conversa.py#L56) | — | — |
| `ESPERA_DA_JANELA_DE_QUEST` | `0.5` | [blazesbot/bot/hollow/conversa.py:59](blazesbot/bot/hollow/conversa.py#L59) | — | — |
| `ESPERA_DEPOIS_DA_QUEST_ERRADA` | `0.3` | [blazesbot/bot/hollow/conversa.py:62](blazesbot/bot/hollow/conversa.py#L62) | — | — |
| `ESPERA_DEPOIS_DE_ACEITAR` | `0.5` | [blazesbot/bot/hollow/conversa.py:60](blazesbot/bot/hollow/conversa.py#L60) | — | — |
| `ESPERA_DEPOIS_DE_FECHAR_O_NPC_ERRADO` | `0.5` | [blazesbot/bot/hollow/conversa.py:61](blazesbot/bot/hollow/conversa.py#L61) | — | — |
| `MINIMO_DE_VAGAS` | `5` | [blazesbot/bot/hollow/conversa.py:48](blazesbot/bot/hollow/conversa.py#L48) | preparo_em_stone.py | Casas livres que o Hollow exige antes de sair de Stone (usuário, 30/11/2026). |
| `TEXTO_DA_ENTREGA` | `'Quest Reward'` | [blazesbot/bot/hollow/conversa.py:53](blazesbot/bot/hollow/conversa.py#L53) | — | — |
| `PASSO_DO_MORTO` | `1.0` | [blazesbot/bot/hollow/fluxo.py:546](blazesbot/bot/hollow/fluxo.py#L546) | — | Cadência do morto que espera (leitura de memória e, no máximo, uma captura). |
| `PASSO_DO_REVIVER` | `0.5` | [blazesbot/bot/hollow/fluxo.py:547](blazesbot/bot/hollow/fluxo.py#L547) | routine.py | — |
| `PRAZO_DA_FADA_PARA_REVIVER` | `60.0` | [blazesbot/bot/hollow/fluxo.py:544](blazesbot/bot/hollow/fluxo.py#L544) | routine.py | Quanto o morto espera a Fada reviver antes de usar o Saddle/Jackstraw/Ok: "no |
| `PROP_HOLLOW_MORTO` | `'hollowDead'` | [blazesbot/bot/hollow/fluxo.py:539](blazesbot/bot/hollow/fluxo.py#L539) | — | As marcas que as contas publicam (`set_prop`), zeradas no começo de cada run. |
| `PROP_TODOS_MORTOS` | `'teamDead'` | [blazesbot/bot/hollow/fluxo.py:540](blazesbot/bot/hollow/fluxo.py#L540) | — | — |
| `TETO_DE_REVIVER_SOZINHO` | `330.0` | [blazesbot/bot/hollow/fluxo.py:552](blazesbot/bot/hollow/fluxo.py#L552) | fila_da_rota.py | Teto para reviver, contado desde a MORTE. A caixa só aceita o "Ok" depois da |
| `ALCANCE_DE_MDV` | `55` | [blazesbot/bot/hollow/mapa_hollow.py:257](blazesbot/bot/hollow/mapa_hollow.py#L257) | fluxo.py | Mais perto do Mystic Believer do que isto = ainda em MDV (`fluxo._do_super_skill`). |
| `BOSS_HOLLOW` | `'Hollow Demon Ghost'` | [blazesbot/bot/hollow/mapa_hollow.py:25](blazesbot/bot/hollow/mapa_hollow.py#L25) | combate.py, fluxo.py, routine.py | — |
| `BOSS_LW` | `'Ice Mirror Faerie'` | [blazesbot/bot/hollow/mapa_hollow.py:26](blazesbot/bot/hollow/mapa_hollow.py#L26) | fluxo.py | — |
| `DISTANCIA_DO_KITE` | `16` | [blazesbot/bot/hollow/mapa_hollow.py:30](blazesbot/bot/hollow/mapa_hollow.py#L30) | — | `Kite` (FaustoBot): o raio de perigo do Hollow. Lido pelo kite (`combate`) e pela |
| `ETAPA_AT_CLEAR` | `3` | [blazesbot/bot/hollow/mapa_hollow.py:36](blazesbot/bot/hollow/mapa_hollow.py#L36) | andador.py, fluxo.py, routine.py | — |
| `ETAPA_AT_MDV` | `2` | [blazesbot/bot/hollow/mapa_hollow.py:35](blazesbot/bot/hollow/mapa_hollow.py#L35) | fluxo.py, routine.py | — |
| `ETAPA_AT_SSC` | `4` | [blazesbot/bot/hollow/mapa_hollow.py:37](blazesbot/bot/hollow/mapa_hollow.py#L37) | andador.py, fluxo.py, routine.py | — |
| `ETAPA_INICIO` | `0` | [blazesbot/bot/hollow/mapa_hollow.py:34](blazesbot/bot/hollow/mapa_hollow.py#L34) | fluxo.py, routine.py | As etapas: o número "State: [N]" do RaaskiBot, gravado para retomar e |
| `ETAPA_LW_AT_LAUREL` | `9` | [blazesbot/bot/hollow/mapa_hollow.py:40](blazesbot/bot/hollow/mapa_hollow.py#L40) | andador.py, fluxo.py, routine.py | — |
| `ETAPA_LW_AT_LW` | `10` | [blazesbot/bot/hollow/mapa_hollow.py:41](blazesbot/bot/hollow/mapa_hollow.py#L41) | andador.py, fluxo.py, routine.py | — |
| `ETAPA_LW_AT_STONE` | `7` | [blazesbot/bot/hollow/mapa_hollow.py:38](blazesbot/bot/hollow/mapa_hollow.py#L38) | andador.py, fluxo.py, routine.py | — |
| `ETAPA_LW_STONE_LAUREL` | `8` | [blazesbot/bot/hollow/mapa_hollow.py:39](blazesbot/bot/hollow/mapa_hollow.py#L39) | andador.py, fluxo.py, routine.py | — |
| `ETAPA_LW_TURN_IN` | `11` | [blazesbot/bot/hollow/mapa_hollow.py:42](blazesbot/bot/hollow/mapa_hollow.py#L42) | andador.py, fluxo.py, routine.py | — |
| `ETAPA_SUPER_SKILL` | `12` | [blazesbot/bot/hollow/mapa_hollow.py:43](blazesbot/bot/hollow/mapa_hollow.py#L43) | fluxo.py, routine.py | — |
| `LINK_CLEAR_WATER_DAM` | `'link_clear_water_dam.png'` | [blazesbot/bot/hollow/mapa_hollow.py:280](blazesbot/bot/hollow/mapa_hollow.py#L280) | fluxo.py | O link do destino no diálogo da Transport Fay de Stone City (abaixo da dobra: |
| `LUGAR_DE_MDV` | `'Moon Dragon Village'` | [blazesbot/bot/hollow/mapa_hollow.py:255](blazesbot/bot/hollow/mapa_hollow.py#L255) | fluxo.py | OS LUGARES DA LARGADA (especificação do Hollow, usuário, 21/11/2026), lidos em |
| `LUGAR_ENTRADA_DO_SSC` | `'entrada do SSC'` | [blazesbot/bot/hollow/mapa_hollow.py:289](blazesbot/bot/hollow/mapa_hollow.py#L289) | fluxo.py | O lugar que a POSIÇÃO afirma quando se está no ponto de nascer dentro do SSC. |
| `RAIO_DENTRO_DO_SSC` | `80` | [blazesbot/bot/hollow/mapa_hollow.py:295](blazesbot/bot/hollow/mapa_hollow.py#L295) | — | Dentro do SSC o nome do lugar fica PRESO em "Jail of Screw Bay", que é a área da |
| `RAIO_DO_MDV` | `300` | [blazesbot/bot/hollow/mapa_hollow.py:286](blazesbot/bot/hollow/mapa_hollow.py#L286) | fluxo.py | Raio em volta do Mystic Believer que conta como MDV quando o nome do lugar está |
| `RAIO_DO_POUSO_EM_CWD` | `10.0` | [blazesbot/bot/hollow/mapa_hollow.py:269](blazesbot/bot/hollow/mapa_hollow.py#L269) | — | O nome da memória fica PRESO no mapa anterior (27/11/2026: 'Cloud Island' e |
| `DISTANCIA_DA_PORTA_DO_LW` | `10` | [blazesbot/bot/hollow/routine.py:126](blazesbot/bot/hollow/routine.py#L126) | — | — |
| `DISTANCIA_DO_PASSO_DE_KITE` | `2` | [blazesbot/bot/hollow/routine.py:122](blazesbot/bot/hollow/routine.py#L122) | — | — |
| `ESPERA_DA_FADA_ANTES_DE_CURAR` | `5.0` | [blazesbot/bot/hollow/routine.py:118](blazesbot/bot/hollow/routine.py#L118) | — | `Cave`. |
| `ESPERA_DA_PORTA_DO_SSC` | `1.0` | [blazesbot/bot/hollow/routine.py:114](blazesbot/bot/hollow/routine.py#L114) | — | — |
| `ESPERA_DOS_MOBS_RESETAREM` | `10.0` | [blazesbot/bot/hollow/routine.py:119](blazesbot/bot/hollow/routine.py#L119) | — | — |
| `ESPERA_DO_PASSO_DE_KITE` | `1.0` | [blazesbot/bot/hollow/routine.py:123](blazesbot/bot/hollow/routine.py#L123) | formacao_no_chefe.py | — |
| `ESPERA_NO_PONTO_DE_LARGADA` | `7.0` | [blazesbot/bot/hollow/routine.py:120](blazesbot/bot/hollow/routine.py#L120) | — | — |
| `PARADA_DEPOIS_DA_QUEST` | `0.2` | [blazesbot/bot/hollow/routine.py:113](blazesbot/bot/hollow/routine.py#L113) | — | O `interact` do ClientGate faz o JOGO andar até o NPC; a quest sai pela memória |
| `PASSO_DENTRO_DA_CAVE` | `0.05` | [blazesbot/bot/hollow/routine.py:102](blazesbot/bot/hollow/routine.py#L102) | routine.py, routine.py | A pausa entre estados, herdada do PCP. O `MainLoop` do HollowBot não tem pausa: |
| `PASSO_DE_QUEM_NAO_ATACA` | `1.0` | [blazesbot/bot/hollow/routine.py:121](blazesbot/bot/hollow/routine.py#L121) | luta.py | — |
| `PASSO_DO_HP_DO_TIME` | `0.1` | [blazesbot/bot/hollow/routine.py:124](blazesbot/bot/hollow/routine.py#L124) | — | — |
| `PASSO_FORA_DA_CAVE` | `0.3` | [blazesbot/bot/hollow/routine.py:103](blazesbot/bot/hollow/routine.py#L103) | routine.py, routine.py | — |
| `PERTO_DO_PONTO_DA_QUEST` | `2.0` | [blazesbot/bot/hollow/routine.py:109](blazesbot/bot/hollow/routine.py#L109) | — | O caminho do jogo para a esta distância do ponto da quest no Mystic Believer e a conversa |
| `TENTATIVAS_DA_PORTA_DO_SSC` | `5` | [blazesbot/bot/hollow/routine.py:105](blazesbot/bot/hollow/routine.py#L105) | — | — |
| `CADENCIA_DO_AVISO_DA_BARREIRA` | `30.0` | [blazesbot/bot/hollow/time_hollow.py:204](blazesbot/bot/hollow/time_hollow.py#L204) | — | O aviso de quem falta, a cada 30 s (o `Waiting for` da sincronia é de 5 s e |
| `CADENCIA_DO_RECONVITE` | `60.0` | [blazesbot/bot/hollow/time_hollow.py:208](blazesbot/bot/hollow/time_hollow.py#L208) | — | A líder reconvida quem ainda não está no time (o convite vale em qualquer mapa). |
| `DESTINO_DIRETO` | `'direto'` | [blazesbot/bot/hollow/time_hollow.py:63](blazesbot/bot/hollow/time_hollow.py#L63) | routine.py | — |
| `DESTINO_PENDENTE` | `'pendente'` | [blazesbot/bot/hollow/time_hollow.py:61](blazesbot/bot/hollow/time_hollow.py#L61) | routine.py | — |
| `DESTINO_STONE` | `'stone'` | [blazesbot/bot/hollow/time_hollow.py:62](blazesbot/bot/hollow/time_hollow.py#L62) | routine.py | — |
| `PASSO_DAS_PROPRIEDADES` | `0.2` | [blazesbot/bot/hollow/time_hollow.py:50](blazesbot/bot/hollow/time_hollow.py#L50) | — | — |
| `PASSO_DA_BARREIRA_DO_SSC` | `1.0` | [blazesbot/bot/hollow/time_hollow.py:201](blazesbot/bot/hollow/time_hollow.py#L201) | — | — |
| `PROP_CURANDEIRA` | `'healer'` | [blazesbot/bot/hollow/time_hollow.py:54](blazesbot/bot/hollow/time_hollow.py#L54) | formacao_no_chefe.py, fluxo.py, routine.py | — |
| `PROP_DESTINO` | `'destino'` | [blazesbot/bot/hollow/time_hollow.py:60](blazesbot/bot/hollow/time_hollow.py#L60) | routine.py | Por onde a conta vai neste começo de run: a líder só espera em Stone City quem passa |
| `PROP_FADA` | `'fairy'` | [blazesbot/bot/hollow/time_hollow.py:53](blazesbot/bot/hollow/time_hollow.py#L53) | guardioes.py, luta.py, routine.py, fluxo.py, routine.py | As propriedades que cada conta publica para as outras. |
| `PROP_FRACO` | `'weak'` | [blazesbot/bot/hollow/time_hollow.py:55](blazesbot/bot/hollow/time_hollow.py#L55) | formacao_no_chefe.py, fluxo.py, routine.py | — |
| `PROP_HP_SEGURO` | `'safeHp'` | [blazesbot/bot/hollow/time_hollow.py:56](blazesbot/bot/hollow/time_hollow.py#L56) | routine.py | — |
| `PROP_LW` | `'lwRun'` | [blazesbot/bot/hollow/time_hollow.py:57](blazesbot/bot/hollow/time_hollow.py#L57) | routine.py | — |
| `RAIO_DO_PONTO_DE_ENTRADA` | `40` | [blazesbot/bot/hollow/time_hollow.py:212](blazesbot/bot/hollow/time_hollow.py#L212) | — | Raio em volta do ponto de entrada da cave. NÃO medido: o nascimento é uma posição |
| `ROTULO_SSC_DENTRO` | `'ssc-dentro'` | [blazesbot/bot/hollow/time_hollow.py:196](blazesbot/bot/hollow/time_hollow.py#L196) | — | O rótulo da liberação. Não vazio de propósito: o `""` já é o do `get_ready` do |
| `TETO_DAS_PROPRIEDADES` | `10.0` | [blazesbot/bot/hollow/time_hollow.py:49](blazesbot/bot/hollow/time_hollow.py#L49) | — | As contas iniciam juntas: até isto esperando as outras publicarem. |
| `TETO_DO_DESTINO` | `60.0` | [blazesbot/bot/hollow/time_hollow.py:66](blazesbot/bot/hollow/time_hollow.py#L66) | — | Quanto a líder espera uma conta decidir o destino; depois trata como "passa por |
| `TETO_DO_TIME_DENTRO` | `1500.0` | [blazesbot/bot/hollow/time_hollow.py:200](blazesbot/bot/hollow/time_hollow.py#L200) | — | A fila do SSC chega a 12 min por conta (medido pelo usuário); com o time inteiro |
| `RECARGA` | `5.0` | [blazesbot/bot/hotbar.py:63](blazesbot/bot/hotbar.py#L63) | mapa_pcp.py, retorno_a_cidade.py, velocidade.py, hotbar.py, indice_de_tempos.py, recarga_ao_vivo.py, reinicio_seguro.py | Recarga do caminho com `ctx`. Os momentos-chave acontecem em rajada -- o portão |
| `CLIQUES_POR_MODO` | `40` | [blazesbot/bot/instrumentar_clique.py:105](blazesbot/bot/instrumentar_clique.py#L105) | — | Quantos cliques por modo. 40 e não 20: aqui não se está separando "funciona" de |
| `DIFERENCA_QUE_E_EFEITO` | `3.0` | [blazesbot/bot/instrumentar_clique.py:118](blazesbot/bot/instrumentar_clique.py#L118) | teste_do_cursor.py | — |
| `DISTANCIA_MINIMA_DO_ALVO` | `120` | [blazesbot/bot/instrumentar_clique.py:119](blazesbot/bot/instrumentar_clique.py#L119) | teste_do_cursor.py | — |
| `ENTRE_CLIQUES` | `0.25` | [blazesbot/bot/instrumentar_clique.py:116](blazesbot/bot/instrumentar_clique.py#L116) | hotbar.py, hotbar.py | Descanso entre cliques, para o jogo assentar e a próxima medida começar limpa. |
| `HC_ACTION` | `0` | [blazesbot/bot/instrumentar_clique.py:128](blazesbot/bot/instrumentar_clique.py#L128) | mouse_shield.py | — |
| `PASSO_DA_SONDA` | `0.012` | [blazesbot/bot/instrumentar_clique.py:110](blazesbot/bot/instrumentar_clique.py#L110) | sonda_da_entrada.py, sonda_da_flag.py, sonda_da_cura.py | De quanto em quanto tempo a sonda fotografa o minimapa esperando o efeito. |
| `TETO_DA_SONDA` | `1.2` | [blazesbot/bot/instrumentar_clique.py:113](blazesbot/bot/instrumentar_clique.py#L113) | — | Teto da espera pelo efeito. Passou disso, o clique é dado como PERDIDO. |
| `WH_MOUSE_LL` | `14` | [blazesbot/bot/instrumentar_clique.py:127](blazesbot/bot/instrumentar_clique.py#L127) | gerente.py, inputs.py, mouse_shield.py | O SENSOR — o mesmo WH_MOUSE_LL do shield, com o sinal trocado |
| `CLIQUES_PARADOS_PARA_PARAR` | `5` | [blazesbot/bot/leitura_do_slot.py:123](blazesbot/bot/leitura_do_slot.py#L123) | vendedor.py | A GRADE PAROU (07/11/2026): só onde a classe liga `PARAR_QUANDO_A_GRADE_PAROU` |
| `CONTRASTE_DO_SLOT_INICIAL_VAZIO` | `10.0` | [blazesbot/bot/leitura_do_slot.py:73](blazesbot/bot/leitura_do_slot.py#L73) | — | Corte PRÓPRIO do slot inicial (01/11/2026), mais conservador: errar para |
| `CONTRASTE_QUE_E_SLOT_VAZIO` | `25.0` | [blazesbot/bot/leitura_do_slot.py:66](blazesbot/bot/leitura_do_slot.py#L66) | vendedor.py | Abaixo disto o slot está vazio. Fica a 2,5x do pior vazio (9.76) e a menos da |
| `DIFERENCA_QUE_E_SLOT_MUDOU` | `5.0` | [blazesbot/bot/leitura_do_slot.py:78](blazesbot/bot/leitura_do_slot.py#L78) | — | A passada MUDOU o slot se algum clique (do 2º em diante: a 1ª diferença é o |
| `DIF_DA_GRADE_PARADA` | `0.5` | [blazesbot/bot/leitura_do_slot.py:124](blazesbot/bot/leitura_do_slot.py#L124) | — | — |
| `ESPERA_PARA_CONFIRMAR_VAZIO` | `0.5` | [blazesbot/bot/leitura_do_slot.py:91](blazesbot/bot/leitura_do_slot.py#L91) | vendedor.py | As leituras de confirmação são ESPAÇADAS, não coladas: veja |
| `LADO_DO_MIOLO_DA_CELULA` | `24` | [blazesbot/bot/leitura_do_slot.py:62](blazesbot/bot/leitura_do_slot.py#L62) | vendedor.py | COMO SE SABE QUE O SLOT ESTÁ VAZIO: pelo CONTRASTE DO MIOLO da célula. |
| `LEITURAS_VAZIAS_PARA_PARAR` | `6` | [blazesbot/bot/leitura_do_slot.py:87](blazesbot/bot/leitura_do_slot.py#L87) | vendedor.py | Quantas leituras VAZIAS SEGUIDAS encerram a venda. **SEMPRE NO MESMO SLOT** -- |
| `PERIODO_DA_POSICAO_NA_FILA` | `60.0` | [blazesbot/bot/login_avisos.py:56](blazesbot/bot/login_avisos.py#L56) | — | Fila: a posição vai ao log no máximo uma vez por este período (o Fausto |
| `DO_NOME_ATE_O_STATUS` | `147` | [blazesbot/bot/login_lista.py:31](blazesbot/bot/login_lista.py#L31) | login_states.py | Do NOME do servidor até a coluna de status, e a largura da busca: o nome |
| `ESPERA_PELO_SERVIDOR_FORA_DO_AR` | `1.0` | [blazesbot/bot/login_lista.py:67](blazesbot/bot/login_lista.py#L67) | login.py, config.py | Entre uma ida à lista e a seguinte com o servidor fora do ar. Era 30 s (854 |
| `FOLGA_DO_VENCEDOR` | `0.2` | [blazesbot/bot/login_lista.py:110](blazesbot/bot/login_lista.py#L110) | login_states.py | — |
| `FOLGA_EM_Y_DA_BUSCA` | `6` | [blazesbot/bot/login_lista.py:131](blazesbot/bot/login_lista.py#L131) | login_states.py | FOLGA EM Y DA BUSCA, e este número consertou o defeito de 23/09/2026. |
| `LARGURA_DA_BUSCA_DO_STATUS` | `120` | [blazesbot/bot/login_lista.py:32](blazesbot/bot/login_lista.py#L32) | login_states.py | — |
| `LIMIAR_DO_NOME_DO_SERVIDOR` | `0.8` | [blazesbot/bot/login_lista.py:97](blazesbot/bot/login_lista.py#L97) | login_states.py | O NOME DO SERVIDOR NA LINHA -- para NÃO depender de índice fixo |
| `LIMIAR_DO_OFFLINE` | `0.85` | [blazesbot/bot/login_lista.py:26](blazesbot/bot/login_lista.py#L26) | login_states.py | — |
| `LIMITE_DA_ESCOLHA_DO_SERVIDOR` | `3.0` | [blazesbot/bot/login_lista.py:51](blazesbot/bot/login_lista.py#L51) | login.py | ESCOLHA DO SERVIDOR: limite do usuário (13/10/2026) da lista na tela até o |
| `MEIA_LARGURA_DO_NOME` | `80` | [blazesbot/bot/login_lista.py:137](blazesbot/bot/login_lista.py#L137) | login_states.py | Meia-largura da busca em torno do CENTRO do nome, e não coluna absoluta: o |
| `NOTA_MINIMA_DO_VENCEDOR` | `0.6` | [blazesbot/bot/login_lista.py:109](blazesbot/bot/login_lista.py#L109) | login_states.py | 2ª LEITURA: o nome que VENCE a linha (19/10/2026). Num PC com a fonte do |
| `PASSO_DO_REALCE_DO_SERVIDOR` | `0.05` | [blazesbot/bot/login_lista.py:57](blazesbot/bot/login_lista.py#L57) | login.py | — |
| `TEMPLATE_SERVIDOR_OFFLINE` | `'server_offline.png'` | [blazesbot/bot/login_lista.py:25](blazesbot/bot/login_lista.py#L25) | login_states.py | O STATUS DO SERVIDOR NA LISTA -- "Online" x "Offline" |
| `TENTATIVAS_DE_SELECAO` | `3` | [blazesbot/bot/login_lista.py:42](blazesbot/bot/login_lista.py#L42) | login.py | Cliques na linha antes de desistir da seleção -- clique engolido é comum aqui. |
| `TETO_DO_NOME_NA_LISTA` | `0.6` | [blazesbot/bot/login_lista.py:61](blazesbot/bot/login_lista.py#L61) | login.py | Antes de concluir "o servidor NÃO está na lista", quadros novos por até este |
| `TETO_DO_REALCE_DO_SERVIDOR` | `0.8` | [blazesbot/bot/login_lista.py:56](blazesbot/bot/login_lista.py#L56) | login.py | Depois do clique na linha, a tela é PERGUNTADA (captura nova a cada passo) |
| `VOLTAS_NA_LISTA_DE_SERVIDORES` | `3` | [blazesbot/bot/login_lista.py:46](blazesbot/bot/login_lista.py#L46) | login.py | Voltas à mesma tela antes de sair pelo Cancel -- a REDE do reconhecimento do |
| `AUDITORIA_DO_PORTEIRO` | `10` | [blazesbot/bot/login_states.py:245](blazesbot/bot/login_states.py#L245) | — | — |
| `CLIQUES_NO_AVISO_SEM_EFEITO` | `3` | [blazesbot/bot/login_states.py:730](blazesbot/bot/login_states.py#L730) | login_avisos.py | Cliques no botão do aviso SEM a caixa sumir (nenhuma outra tela entre um e |
| `ENTER_RETRY_SECONDS` | `10.0` | [blazesbot/bot/login_states.py:638](blazesbot/bot/login_states.py#L638) | login.py, login_targeting.py | Cadência de tentativa de entrar enquanto conectado. |
| `ESPERA_CEGA_DEPOIS_DO_OK` | `1.25` | [blazesbot/bot/login_states.py:747](blazesbot/bot/login_states.py#L747) | login_avisos.py | — |
| `ESPERA_CEGA_SEGUNDOS` | `90.0` | [blazesbot/bot/login_states.py:651](blazesbot/bot/login_states.py#L651) | login.py | Depois de esgotar as tentativas às cegas, o bot NÃO desiste -- ele espaça. |
| `ESPERA_SERVIDOR_FORA` | `1.0` | [blazesbot/bot/login_states.py:667](blazesbot/bot/login_states.py#L667) | login_avisos.py | Espera depois de fechar "Acquiring server IP address." (servidores fora do ar). |
| `ESPERA_SERVIDOR_FORA_MAX` | `2.0` | [blazesbot/bot/login_states.py:668](blazesbot/bot/login_states.py#L668) | login_avisos.py | — |
| `FALHAS_DE_CAPTURA_NA_PRIMEIRA_TELA` | `3` | [blazesbot/bot/login_states.py:741](blazesbot/bot/login_states.py#L741) | login_avisos.py | Capturas falhas SEGUIDAS antes de concluir "sem captura" (~0,5 s a mais só no |
| `FATIA_DA_ESPERA_DO_LOGIN` | `0.05` | [blazesbot/bot/login_states.py:699](blazesbot/bot/login_states.py#L699) | login.py | Fatia da espera do login. A espera é cumprida em pedaços para que Parar e |
| `LOGIN_SCREEN_MAX_SECONDS` | `300.0` | [blazesbot/bot/login_states.py:676](blazesbot/bot/login_states.py#L676) | login.py | Tempo máximo parado na tela de usuário e senha antes de reabrir o cliente. |
| `MAX_ANCHOR_DEVIATION` | `60` | [blazesbot/bot/login_states.py:656](blazesbot/bot/login_states.py#L656) | login.py, login_targeting.py | Divergência a partir da qual a âncora é considerada suspeita. É folgada de |
| `MAX_BLIND_ENTER_ATTEMPTS` | `4` | [blazesbot/bot/login_states.py:644](blazesbot/bot/login_states.py#L644) | login.py | Quantas tentativas de "Enter Game" fazer sem conseguir confirmar a entrada. |
| `MAX_CREDENTIAL_ERRORS` | `5` | [blazesbot/bot/login_states.py:612](blazesbot/bot/login_states.py#L612) | login_avisos.py, config.py | Recusas de usuário/senha antes de desistir da conta. |
| `MODAL_CONFIRM_SECONDS` | `7.5` | [blazesbot/bot/login_states.py:658](blazesbot/bot/login_states.py#L658) | login.py | Persistência do flag de modal para concluir que há um aviso na tela. |
| `MODAL_PRE_SERVER_SECONDS` | `3.5` | [blazesbot/bot/login_states.py:662](blazesbot/bot/login_states.py#L662) | login_avisos.py | O mesmo, mas ANTES de conectar ao servidor. Bem menor: as telas de login e de |
| `PASSO_DA_PRIMEIRA_TELA` | `0.25` | [blazesbot/bot/login_states.py:738](blazesbot/bot/login_states.py#L738) | login_avisos.py | — |
| `PRE_SERVER_TIMEOUT` | `600.0` | [blazesbot/bot/login_states.py:635](blazesbot/bot/login_states.py#L635) | login.py | NÃO EXISTE LIMITE DE TEMPO NA FILA. |
| `SEGUNDOS_CONECTANDO` | `10.0` | [blazesbot/bot/login_states.py:694](blazesbot/bot/login_states.py#L694) | login_avisos.py | "Connecting to the server, please wait a moment." -- espera LEGÍTIMA, com |
| `SEGUNDOS_DO_AVISO_NA_TELA` | `1.0` | [blazesbot/bot/login_states.py:718](blazesbot/bot/login_states.py#L718) | login_avisos.py | O aviso não reconhecido precisa PERSISTIR antes do clique: caixa de passagem |
| `TEMPLATE_DA_CONEXAO_ACEITA` | `'state_connection_succeed.png'` | [blazesbot/bot/login_states.py:726](blazesbot/bot/login_states.py#L726) | — | "Connection succeed." (botão Cancel) é caixa de PASSAGEM do login: a conexão |
| `TEMPLATE_DA_MOLDURA` | `'state_aviso_generico.png'` | [blazesbot/bot/login_states.py:244](blazesbot/bot/login_states.py#L244) | janelas_abertas.py | — |
| `TETO_DA_PRIMEIRA_TELA` | `10.0` | [blazesbot/bot/login_states.py:737](blazesbot/bot/login_states.py#L737) | login_avisos.py, supervisor.py | PRIMEIRA TELA DO LOGIN: antes de digitar, captura nova até a imagem dizer |
| `TETO_DA_SAIDA_DO_FORMULARIO` | `3.0` | [blazesbot/bot/login_states.py:746](blazesbot/bot/login_states.py#L746) | login_avisos.py | Depois do OK das credenciais, até o formulário sumir. A lista de servidores |
| `THRESHOLD` | `0.8` | [blazesbot/bot/login_states.py:53](blazesbot/bot/login_states.py#L53) | — | — |
| `WAIT_HEARTBEAT_SECONDS` | `150.0` | [blazesbot/bot/login_states.py:670](blazesbot/bot/login_states.py#L670) | login.py | Cadência do aviso de "continuo esperando", só para o log não ficar mudo. |
| `ALTURA_MINIMA_DO_JOGO` | `720` | [blazesbot/bot/login_targeting.py:34](blazesbot/bot/login_targeting.py#L34) | vendedor.py | 720 e não 768 (decisão do usuário, 13/10/2026): é a menor altura em que a |
| `CADENCIA_DO_ENTER_GAME_ESPREMIDO` | `20.0` | [blazesbot/bot/login_targeting.py:45](blazesbot/bot/login_targeting.py#L45) | — | A espera entre degraus e o teto das mensagens do arrasto moram em |
| `DEGRAUS_MAXIMOS_DO_ARRASTO` | `32` | [blazesbot/bot/login_targeting.py:36](blazesbot/bot/login_targeting.py#L36) | — | — |
| `LARGURA_MINIMA_DO_JOGO` | `1024` | [blazesbot/bot/login_targeting.py:30](blazesbot/bot/login_targeting.py#L30) | — | A RESOLUÇÃO MÍNIMA DO JOGO NO LOGIN (reconstruído em 06/10/2026, pedido do |
| `PIXELS_POR_DEGRAU_DO_ARRASTO` | `16` | [blazesbot/bot/login_targeting.py:35](blazesbot/bot/login_targeting.py#L35) | — | — |
| `CHAVE_DA_ESTRATEGIA` | `'loot.app_pela_memoria'` | [blazesbot/bot/loot_do_chao.py:25](blazesbot/bot/loot_do_chao.py#L25) | venda_pela_memoria.py, loot_do_boss.py | — |
| `MAXIMO_DE_CORPOS_LEMBRADOS` | `500` | [blazesbot/bot/loot_do_chao.py:32](blazesbot/bot/loot_do_chao.py#L32) | — | Teto da memória de corpos já tentados (ids se reciclam). |
| `TETO_DA_LISTA_DO_APP` | `0.7` | [blazesbot/bot/loot_do_chao.py:30](blazesbot/bot/loot_do_chao.py#L30) | — | Espera da lista de itens do corpo. Corpo vazio (o pet já catou) gasta o teto |
| `BREAK_POINT_CHEIO` | `5` | [blazesbot/bot/luta_de_cave.py:60](blazesbot/bot/luta_de_cave.py#L60) | — | — |
| `CUSTO_DO_REVIVER` | `1168` | [blazesbot/bot/luta_de_cave.py:136](blazesbot/bot/luta_de_cave.py#L136) | — | Mana do reviver da Fada (medido, docs/REGRAS-DO-JOGO.md): abaixo disto nem toca. |
| `ESPERA_ANTES_DA_COMIDA` | `0.2` | [blazesbot/bot/luta_de_cave.py:142](blazesbot/bot/luta_de_cave.py#L142) | — | — |
| `ESPERA_ANTES_DA_SUPER_SKILL` | `1.0` | [blazesbot/bot/luta_de_cave.py:104](blazesbot/bot/luta_de_cave.py#L104) | — | — |
| `ESPERA_ANTES_DE_DESCANSAR` | `0.5` | [blazesbot/bot/luta_de_cave.py:102](blazesbot/bot/luta_de_cave.py#L102) | — | — |
| `ESPERA_DA_FADA_SEM_CURA` | `0.5` | [blazesbot/bot/luta_de_cave.py:133](blazesbot/bot/luta_de_cave.py#L133) | — | — |
| `ESPERA_DA_POCAO` | `0.5` | [blazesbot/bot/luta_de_cave.py:103](blazesbot/bot/luta_de_cave.py#L103) | — | — |
| `ESPERA_DA_PRIMEIRA_COMIDA` | `0.1` | [blazesbot/bot/luta_de_cave.py:143](blazesbot/bot/luta_de_cave.py#L143) | — | — |
| `ESPERA_DA_SEGUNDA_COMIDA` | `1.5` | [blazesbot/bot/luta_de_cave.py:144](blazesbot/bot/luta_de_cave.py#L144) | — | — |
| `ESPERA_DA_SUPER_SKILL` | `1.0` | [blazesbot/bot/luta_de_cave.py:105](blazesbot/bot/luta_de_cave.py#L105) | — | — |
| `ESPERA_DA_TECLA_DE_MONTAR` | `0.5` | [blazesbot/bot/luta_de_cave.py:116](blazesbot/bot/luta_de_cave.py#L116) | — | — |
| `ESPERA_DA_VOLTA_DE_ABERTURA` | `0.5` | [blazesbot/bot/luta_de_cave.py:78](blazesbot/bot/luta_de_cave.py#L78) | — | — |
| `ESPERA_DA_VOLTA_DE_LIMPEZA` | `1.0` | [blazesbot/bot/luta_de_cave.py:79](blazesbot/bot/luta_de_cave.py#L79) | — | — |
| `ESPERA_DEPOIS_DE_MONTAR` | `0.5` | [blazesbot/bot/luta_de_cave.py:121](blazesbot/bot/luta_de_cave.py#L121) | — | — |
| `ESPERA_DEPOIS_DE_PARAR_AO_MONTAR` | `0.5` | [blazesbot/bot/luta_de_cave.py:120](blazesbot/bot/luta_de_cave.py#L120) | — | — |
| `ESPERA_DE_INVOCAR` | `0.25` | [blazesbot/bot/luta_de_cave.py:139](blazesbot/bot/luta_de_cave.py#L139) | — | `SummonAndFeed`. |
| `ESPERA_DE_PARAR_AO_MONTAR` | `0.1` | [blazesbot/bot/luta_de_cave.py:119](blazesbot/bot/luta_de_cave.py#L119) | — | — |
| `ESPERA_DE_PARAR_DEPOIS_DE_CURAR` | `0.1` | [blazesbot/bot/luta_de_cave.py:132](blazesbot/bot/luta_de_cave.py#L132) | — | — |
| `ESPERA_DE_PARAR_DEPOIS_DE_DESCANSAR` | `0.5` | [blazesbot/bot/luta_de_cave.py:111](blazesbot/bot/luta_de_cave.py#L111) | — | — |
| `ESPERA_DE_PARAR_NO_FIM_DA_LIMPEZA` | `0.5` | [blazesbot/bot/luta_de_cave.py:83](blazesbot/bot/luta_de_cave.py#L83) | — | — |
| `ESPERA_DE_PARAR_PARA_DESCANSAR` | `0.1` | [blazesbot/bot/luta_de_cave.py:101](blazesbot/bot/luta_de_cave.py#L101) | — | `Rest`. |
| `ESPERA_DE_SENTAR` | `0.1` | [blazesbot/bot/luta_de_cave.py:98](blazesbot/bot/luta_de_cave.py#L98) | — | — |
| `ESPERA_DO_ESC` | `0.1` | [blazesbot/bot/luta_de_cave.py:67](blazesbot/bot/luta_de_cave.py#L67) | — | — |
| `ESPERA_DO_PRIMEIRO_TAB` | `0.1` | [blazesbot/bot/luta_de_cave.py:76](blazesbot/bot/luta_de_cave.py#L76) | — | `ClearMobs`: 9 voltas no primeiro alvo, depois uma volta por segundo, soltando o |
| `ESPERA_DO_RETRATO` | `0.1` | [blazesbot/bot/luta_de_cave.py:68](blazesbot/bot/luta_de_cave.py#L68) | — | — |
| `ESPERA_DO_RETRATO_DO_MEMBRO` | `0.3` | [blazesbot/bot/luta_de_cave.py:131](blazesbot/bot/luta_de_cave.py#L131) | fada_na_cave.py | `FairyHeal`. |
| `ESPERA_DO_TAB_NA_BUSCA` | `0.25` | [blazesbot/bot/luta_de_cave.py:71](blazesbot/bot/luta_de_cave.py#L71) | — | — |
| `ESPERA_DO_TAB_NA_LIMPEZA` | `0.25` | [blazesbot/bot/luta_de_cave.py:80](blazesbot/bot/luta_de_cave.py#L80) | — | — |
| `MAIS_VOLTAS_COM_VIDA_CHEIA` | `5` | [blazesbot/bot/luta_de_cave.py:109](blazesbot/bot/luta_de_cave.py#L109) | — | — |
| `MENOS_VOLTAS_COM_MANA_BAIXA` | `5` | [blazesbot/bot/luta_de_cave.py:108](blazesbot/bot/luta_de_cave.py#L108) | — | — |
| `MENOS_VOLTAS_DO_WIZARD` | `20` | [blazesbot/bot/luta_de_cave.py:110](blazesbot/bot/luta_de_cave.py#L110) | — | — |
| `PASSO_COM_O_RAIO_VAZIO` | `0.2` | [blazesbot/bot/luta_de_cave.py:92](blazesbot/bot/luta_de_cave.py#L92) | — | — |
| `PASSO_DE_ESPERAR_DESMONTAR` | `0.1` | [blazesbot/bot/luta_de_cave.py:123](blazesbot/bot/luta_de_cave.py#L123) | — | — |
| `PASSO_DE_ESPERAR_MONTAR` | `0.1` | [blazesbot/bot/luta_de_cave.py:118](blazesbot/bot/luta_de_cave.py#L118) | — | — |
| `PASSO_DE_ESPERAR_O_COMBATE` | `0.1` | [blazesbot/bot/luta_de_cave.py:114](blazesbot/bot/luta_de_cave.py#L114) | — | `Mount` e `Dismount`. |
| `PASSO_DE_ESPERAR_O_PET` | `0.1` | [blazesbot/bot/luta_de_cave.py:141](blazesbot/bot/luta_de_cave.py#L141) | — | — |
| `PASSO_DE_SAIR_DE_COMBATE` | `0.1` | [blazesbot/bot/luta_de_cave.py:72](blazesbot/bot/luta_de_cave.py#L72) | — | — |
| `PASSO_DO_DESCANSO` | `0.1` | [blazesbot/bot/luta_de_cave.py:106](blazesbot/bot/luta_de_cave.py#L106) | — | — |
| `PRONTO` | `'ready'` | [blazesbot/bot/luta_de_cave.py:58](blazesbot/bot/luta_de_cave.py#L58) | executor.py, luta.py, combate.py, fluxo.py, routine.py, mouse_shield.py, rebase.py, empacotar.py, web_app.py | O recado da líder que libera a fada e os personagens fracos. |
| `SEGUNDOS_DE_MOB_PRESO` | `10.0` | [blazesbot/bot/luta_de_cave.py:86](blazesbot/bot/luta_de_cave.py#L86) | — | Mob que não perde vida: 10 s de ataque e ainda com 80% ou mais. |
| `SEGUNDOS_DE_RAIO_VAZIO` | `3.0` | [blazesbot/bot/luta_de_cave.py:91](blazesbot/bot/luta_de_cave.py#L91) | — | — |
| `SEGUNDOS_ENTRE_SENTAR` | `2.0` | [blazesbot/bot/luta_de_cave.py:97](blazesbot/bot/luta_de_cave.py#L97) | — | O sentar é interruptor, e a poção senta sozinha 0,4 a 0,8 s depois de usada: um X |
| `TABS_SEM_ACHAR_NO_RAIO` | `15` | [blazesbot/bot/luta_de_cave.py:93](blazesbot/bot/luta_de_cave.py#L93) | — | — |
| `TENTATIVAS_DE_ACHAR_O_CHEFE` | `100` | [blazesbot/bot/luta_de_cave.py:125](blazesbot/bot/luta_de_cave.py#L125) | — | — |
| `TENTATIVAS_DE_MONTAR` | `10` | [blazesbot/bot/luta_de_cave.py:115](blazesbot/bot/luta_de_cave.py#L115) | — | — |
| `TETO_DA_LIMPEZA_COM_RAIO` | `90.0` | [blazesbot/bot/luta_de_cave.py:90](blazesbot/bot/luta_de_cave.py#L90) | — | `ClearRadius`. |
| `TETO_DE_ACHAR_O_CHEFE` | `10.0` | [blazesbot/bot/luta_de_cave.py:128](blazesbot/bot/luta_de_cave.py#L128) | — | Chegou e o chefe não aparece no TAB: desiste e segue (usuário, 10/12/2026: "se |
| `VEZES_DE_ESPERAR_DESMONTAR` | `20` | [blazesbot/bot/luta_de_cave.py:122](blazesbot/bot/luta_de_cave.py#L122) | — | — |
| `VEZES_DE_ESPERAR_MONTAR` | `60` | [blazesbot/bot/luta_de_cave.py:117](blazesbot/bot/luta_de_cave.py#L117) | — | — |
| `VEZES_DE_ESPERAR_O_PET` | `60` | [blazesbot/bot/luta_de_cave.py:140](blazesbot/bot/luta_de_cave.py#L140) | — | — |
| `VEZES_DE_SOLTAR_O_ALVO` | `20` | [blazesbot/bot/luta_de_cave.py:69](blazesbot/bot/luta_de_cave.py#L69) | — | — |
| `VEZES_SO_COM_MOB_PRESO` | `3` | [blazesbot/bot/luta_de_cave.py:82](blazesbot/bot/luta_de_cave.py#L82) | — | — |
| `VIDA_ATE_CURAR` | `98` | [blazesbot/bot/luta_de_cave.py:134](blazesbot/bot/luta_de_cave.py#L134) | fada_na_cave.py | — |
| `VIDA_DE_MOB_PRESO` | `80` | [blazesbot/bot/luta_de_cave.py:87](blazesbot/bot/luta_de_cave.py#L87) | — | — |
| `VOLTAS_ATE_SOLTAR_O_ALVO` | `4` | [blazesbot/bot/luta_de_cave.py:81](blazesbot/bot/luta_de_cave.py#L81) | — | — |
| `VOLTAS_DE_ABERTURA` | `9` | [blazesbot/bot/luta_de_cave.py:77](blazesbot/bot/luta_de_cave.py#L77) | — | — |
| `VOLTAS_DO_DESCANSO` | `145` | [blazesbot/bot/luta_de_cave.py:107](blazesbot/bot/luta_de_cave.py#L107) | — | — |
| `MANA_NA_LARGADA_PCT` | `100.0` | [blazesbot/bot/mana_da_cave.py:55](blazesbot/bot/mana_da_cave.py#L55) | — | — |
| `PASSO_SENTADO` | `0.5` | [blazesbot/bot/mana_da_cave.py:58](blazesbot/bot/mana_da_cave.py#L58) | — | — |
| `REAPERTAR_DEPOIS_DE` | `2.0` | [blazesbot/bot/mana_da_cave.py:61](blazesbot/bot/mana_da_cave.py#L61) | fada_ociosa.py | Sem a memória acusar "sentado" depois de apertar, só aperta de novo passado |
| `TETO_SENTADO` | `75.0` | [blazesbot/bot/mana_da_cave.py:57](blazesbot/bot/mana_da_cave.py#L57) | — | Teto da espera sentado: 0 -> 100% a ~1,9%/s medido leva ~52 s. |
| `ALVOS_DETALHADOS` | `20` | [blazesbot/bot/medicao_do_dialogo.py:52](blazesbot/bot/medicao_do_dialogo.py#L52) | — | — |
| `ALVO_A_CADA` | `100` | [blazesbot/bot/medicao_do_dialogo.py:53](blazesbot/bot/medicao_do_dialogo.py#L53) | — | — |
| `DISCORDANCIAS_DETALHADAS` | `10` | [blazesbot/bot/medicao_do_dialogo.py:50](blazesbot/bot/medicao_do_dialogo.py#L50) | — | — |
| `ESTAVEL_HA_S` | `1.0` | [blazesbot/bot/medicao_do_dialogo.py:51](blazesbot/bot/medicao_do_dialogo.py#L51) | — | — |
| `RESUMO_A_CADA` | `500` | [blazesbot/bot/medicao_do_dialogo.py:49](blazesbot/bot/medicao_do_dialogo.py#L49) | — | Parâmetros do INSTRUMENTO, não do bot: mudam só o que o log mostra. |
| `CADENCIA_DO_CONVITE` | `0.5` | [blazesbot/bot/morte.py:83](blazesbot/bot/morte.py#L83) | montagem.py | Cadência da conferência do convite da Fada na TELA. |
| `EXTENSAO_PELO_FEITICO` | `15.0` | [blazesbot/bot/morte.py:70](blazesbot/bot/morte.py#L70) | — | Quanto o prazo estica quando a Fada avisa que COMEÇOU a conjurar. |
| `PASSO_DA_ESPERA` | `0.3` | [blazesbot/bot/morte.py:75](blazesbot/bot/morte.py#L75) | deletador.py, ding_yin.py, laco.py, fada_reviver.py, luta_de_cave.py, caixas_do_reviver.py, reinicio_seguro.py | Passo entre duas perguntas durante a espera. Tudo o que ele pergunta é |
| `PRAZO_PARA_A_FADA` | `60.0` | [blazesbot/bot/morte.py:59](blazesbot/bot/morte.py#L59) | mural_da_morte.py | Quanto o morto espera pela Fada antes de se reviver sozinho (o PCP). |
| `PRAZO_PARA_A_FADA_NO_APP` | `150.0` | [blazesbot/bot/morte.py:65](blazesbot/bot/morte.py#L65) | — | O MESMO PRAZO NO APP: 150 s (usuário, 25/11/2026: *"é bem mais que hoje, mas |
| `TENTATIVAS_DE_REVIVER_POR_MORTE` | `3` | [blazesbot/bot/morte.py:118](blazesbot/bot/morte.py#L118) | — | O reviver que não pega não é morte nova -- mas sem teto um cadáver que nenhuma |
| `TENTATIVAS_DE_VOLTA` | `2` | [blazesbot/bot/morte.py:122](blazesbot/bot/morte.py#L122) | — | A volta que trava tenta mais uma vez antes de deixar o resto para a coleira |
| `TETO_DA_REGENERACAO` | `60.0` | [blazesbot/bot/morte.py:93](blazesbot/bot/morte.py#L93) | regeneracao_aprendida.py | Teto da regeneração sentada antes de andar de volta. |
| `TETO_DO_RETORNO` | `180.0` | [blazesbot/bot/morte.py:101](blazesbot/bot/morte.py#L101) | fada_montagem.py | Teto da caminhada de volta ao ponto inicial. |
| `TETO_PARA_O_REVIVE_PEGAR` | `10.0` | [blazesbot/bot/morte.py:86](blazesbot/bot/morte.py#L86) | fada_montagem.py | Quanto se espera o `hp` subir depois de um clique que deveria reviver. |
| `ACEITE_VALIDO_SEGUNDOS` | `15.0` | [blazesbot/bot/mural.py:212](blazesbot/bot/mural.py#L212) | — | Validade do aceite. Curta de propósito: ele confirma UM convite recém-enviado, |
| `CONVITE_VALIDO_SEGUNDOS` | `60.0` | [blazesbot/bot/mural.py:90](blazesbot/bot/mural.py#L90) | aceitador_de_convite.py | Validade do anúncio. Cobre a fila de resposta do outro cliente com folga; mais |
| `ESTADO_VALIDO_SEGUNDOS` | `30.0` | [blazesbot/bot/mural.py:304](blazesbot/bot/mural.py#L304) | sincronia.py, equipe.py, supervisor.py | Quanto tempo o estado publicado por uma conta continua valendo. |
| `LARGADA_VALIDA_SEGUNDOS` | `5.0` | [blazesbot/bot/mural.py:296](blazesbot/bot/mural.py#L296) | sincronia.py | Quanto tempo uma largada anunciada continua valendo. |
| `SILENCIO_DA_FADA` | `5.0` | [blazesbot/bot/mural.py:510](blazesbot/bot/mural.py#L510) | — | Quanto silêncio já é "a Fada não está lá". |
| `SILENCIO_MAXIMO` | `5.0` | [blazesbot/bot/mural.py:156](blazesbot/bot/mural.py#L156) | — | Quanto silêncio já é "caiu". |
| `TETO_DA_BATIDA_LONGA` | `15.0` | [blazesbot/bot/mural.py:524](blazesbot/bot/mural.py#L524) | fada_ociosa.py, presenca_do_time.py | Quanto uma batida pode valer, no MÁXIMO, quando a Fada avisa que vai sumir. |
| `VALIDADE_DA_DESISTENCIA` | `20.0` | [blazesbot/bot/mural.py:599](blazesbot/bot/mural.py#L599) | — | Por quanto tempo a desistência da Fada continua valendo. |
| `SEGUNDOS_DE_MORTO_PARA_FURAR_A_FILA` | `40.0` | [blazesbot/bot/mural_da_morte.py:43](blazesbot/bot/mural_da_morte.py#L43) | fada.py, fada_reviver.py, mural.py | A partir de quantos segundos de morto a vítima FURA a fila dos feridos. |
| `VALIDADE_DO_FEITICO` | `8.0` | [blazesbot/bot/mural_da_morte.py:134](blazesbot/bot/mural_da_morte.py#L134) | mural.py | Por quanto tempo o aviso "estou conjurando" continua de pé. |
| `ALCANCE_DA_EXPANSAO` | `4` | [blazesbot/bot/navegacao.py:234](blazesbot/bot/navegacao.py#L234) | — | ATÉ ONDE A MANOBRA SE AFASTA NA ROTA quando os vizinhos imediatos falham. |
| `AVISAR_A_PE_NO_TRAJETO` | `4.0` | [blazesbot/bot/navegacao.py:298](blazesbot/bot/navegacao.py#L298) | — | Depois de quanto tempo a pé, no meio de um trajeto, o log passa a dizer isso em |
| `CICLOS_ANTES_DE_DESTRAVAR` | `2` | [blazesbot/bot/navegacao.py:402](blazesbot/bot/navegacao.py#L402) | — | Depois de quantos ciclos sem montar o portao para de insistir MUDO e vai |
| `CICLOS_ANTES_DE_GRITAR` | `5` | [blazesbot/bot/navegacao.py:329](blazesbot/bot/navegacao.py#L329) | — | Quantos ciclos do portão sem montar antes de o log passar a GRITAR. |
| `CICLOS_ANTES_DE_IR_A_PE` | `20` | [blazesbot/bot/navegacao.py:344](blazesbot/bot/navegacao.py#L344) | — | Quantos ciclos o portão insiste antes de aceitar ir A PÉ. |
| `DEFAULT_TOLERANCE` | `3` | [blazesbot/bot/navegacao.py:70](blazesbot/bot/navegacao.py#L70) | — | — |
| `FOLGA_ROLLBACK` | `1` | [blazesbot/bot/navegacao.py:142](blazesbot/bot/navegacao.py#L142) | — | Folga do detector de rollback: voltar ATÉ 1 índice é ruído normal de leitura; |
| `INTERVALO_MANUTENCAO` | `0.6` | [blazesbot/bot/navegacao.py:279](blazesbot/bot/navegacao.py#L279) | — | Cadência da manutenção durante o deslocamento (poção). |
| `INTERVALO_PARADA_POCAO` | `10.0` | [blazesbot/bot/navegacao.py:447](blazesbot/bot/navegacao.py#L447) | — | Recarga da PARADA para tomar poção durante o trajeto. |
| `INTERVALO_RECLIQUE` | `1.1` | [blazesbot/bot/navegacao.py:102](blazesbot/bot/navegacao.py#L102) | — | Intervalo MÁXIMO entre cliques enquanto anda. Não é a cadência normal -- o |
| `INTERVALO_REMONTAR` | `3.0` | [blazesbot/bot/navegacao.py:290](blazesbot/bot/navegacao.py#L290) | — | A MONTARIA É PRÉ-REQUISITO DE ANDAR, NÃO UMA OTIMIZAÇÃO -- tudo que este bot |
| `JANELA_ADIANTE` | `2` | [blazesbot/bot/navegacao.py:424](blazesbot/bot/navegacao.py#L424) | analisar_trilha.py | Quantos waypoints à frente podem ser aproveitados de uma vez. |
| `MANOBRAS_DE_PARADO` | `2` | [blazesbot/bot/navegacao.py:256](blazesbot/bot/navegacao.py#L256) | — | Quantas vezes a manobra pode rodar no mesmo trajeto. |
| `MARGEM_RECLIQUE` | `2.0` | [blazesbot/bot/navegacao.py:107](blazesbot/bot/navegacao.py#L107) | — | Distância do fim do trecho já clicado em que o próximo clique é disparado. |
| `PARADO_PARA_RECLICAR` | `0.25` | [blazesbot/bot/navegacao.py:178](blazesbot/bot/navegacao.py#L178) | — | — |
| `PASSADAS_DO_DESTRAVAMENTO` | `2` | [blazesbot/bot/navegacao.py:214](blazesbot/bot/navegacao.py#L214) | — | Quantas voltas a manobra dá sobre os dois candidatos: frente, trás, frente, trás. |
| `PASSO_AO_ENTRAR_NA_CAVE` | `3` | [blazesbot/bot/navegacao.py:387](blazesbot/bot/navegacao.py#L387) | — | METADE dele ao ENTRAR na cave (16/09/2026, *"qualquer andada ja resolve"*). |
| `PASSO_DO_PAINEL_DE_ARREDORES` | `0.1` | [blazesbot/bot/navegacao.py:115](blazesbot/bot/navegacao.py#L115) | — | — |
| `PASSO_PARA_DESTRAVAR_A_MONTARIA` | `6` | [blazesbot/bot/navegacao.py:385](blazesbot/bot/navegacao.py#L385) | — | O tamanho do passo, em unidades de posicao. Numero do usuario ("6px"). |
| `PISO_DA_LEITURA` | `0.05` | [blazesbot/bot/navegacao.py:111](blazesbot/bot/navegacao.py#L111) | — | — |
| `POLL_MOVIMENTO` | `0.6` | [blazesbot/bot/navegacao.py:109](blazesbot/bot/navegacao.py#L109) | trilha.py | TETO da leitura; a espera vai até o próximo evento (docs/decisoes/navegacao.md, 30/10/2026) |
| `RUIDO_DA_POSICAO` | `1.0` | [blazesbot/bot/navegacao.py:173](blazesbot/bot/navegacao.py#L173) | destravar_pelo_chao.py | Quanto a posição pode variar e ainda contar como "não saiu do lugar". Uma |
| `SEGUNDOS_ANTES_DE_CUTUCAR` | `10.0` | [blazesbot/bot/navegacao.py:377](blazesbot/bot/navegacao.py#L377) | — | Quanto esperar, desde a PRIMEIRA tentativa, antes de andar um passo. Numero do |
| `SEGUNDOS_PARADO_DE_VERDADE` | `1.5` | [blazesbot/bot/navegacao.py:167](blazesbot/bot/navegacao.py#L167) | — | PERSONAGEM COMPLETAMENTE PARADO DENTRO DA CAVE |
| `SEGUNDOS_POR_CLIQUE_CIRCULO` | `1.0` | [blazesbot/bot/navegacao.py:277](blazesbot/bot/navegacao.py#L277) | destravar_pelo_chao.py | Janela por ponto do círculo para saber se o clique fez o personagem andar. |
| `SEGUNDOS_POR_TENTATIVA_DE_DESTRAVAR` | `4.0` | [blazesbot/bot/navegacao.py:201](blazesbot/bot/navegacao.py#L201) | circulo_de_offsets.py | Prazo para alcançar CADA candidato da manobra de destravamento. |
| `SEM_PROGRESSO_SEGUNDOS` | `1.2` | [blazesbot/bot/navegacao.py:121](blazesbot/bot/navegacao.py#L121) | — | Sem aproximar-se do alvo por este tempo, considera travado. |
| `TETO_DO_PAINEL_DE_ARREDORES` | `1.0` | [blazesbot/bot/navegacao.py:114](blazesbot/bot/navegacao.py#L114) | — | TETO da pergunta pelo painel Surroundings (era 0,5 s fixos; 13/10/2026). |
| `TETO_DO_PORTAO` | `6.0` | [blazesbot/bot/navegacao.py:317](blazesbot/bot/navegacao.py#L317) | — | A ORDEM DO PORTÃO: CONFERIR -> ATIVAR -> CONFIRMAR -> ANDAR |
| `TETO_PRESO_NO_MESMO_PONTO` | `30.0` | [blazesbot/bot/navegacao.py:137](blazesbot/bot/navegacao.py#L137) | congelamento.py | TETO PARA FICAR PRESO NO MESMO WAYPOINT, sem conseguir manobra nenhuma. |
| `TOLERANCIA_DE_VOLTA_AO_CAMINHO` | `2` | [blazesbot/bot/navegacao.py:247](blazesbot/bot/navegacao.py#L247) | — | Tolerância para VOLTAR ao caminho, no candidato mais próximo da manobra. |
| `TOLERANCIA_ROTA` | `7` | [blazesbot/bot/navegacao.py:119](blazesbot/bot/navegacao.py#L119) | mapa_bc.py, circulo_de_offsets.py, mapa_hh.py, mapa_pcp.py | Tolerância dos waypoints de rota. Waypoint de rota não é destino: é só uma |
| `TRICKY_TOLERANCE` | `8` | [blazesbot/bot/navegacao.py:71](blazesbot/bot/navegacao.py#L71) | mapa_bc.py, routine.py, circulo_de_offsets.py, mapa_hh.py | — |
| `VELOCIDADE_MAXIMA_MEDIDA` | `15.0` | [blazesbot/bot/navegacao.py:110](blazesbot/bot/navegacao.py#L110) | — | — |
| `ASSENTAMENTO_DA_BOLSA` | `0.14` | [blazesbot/bot/pacote_de_coragem.py:122](blazesbot/bot/pacote_de_coragem.py#L122) | — | Depois que a MEMÓRIA confirma a bolsa aberta, o quanto esperar o DESENHO dela: |
| `CAPTURAS_INVALIDAS_PACKAGE` | `3` | [blazesbot/bot/pacote_de_coragem.py:93](blazesbot/bot/pacote_de_coragem.py#L93) | — | Se a captura do inventário vier preta/None por estas vezes seguidas, NÃO é |
| `DEPOIS_DE_FECHAR_A_BOLSA` | `0.05` | [blazesbot/bot/pacote_de_coragem.py:137](blazesbot/bot/pacote_de_coragem.py#L137) | — | Depois de fechar o inventário. Nada depende deste tempo: é só o mínimo para a |
| `ENTRE_CLIQUES_NO_PACKAGE` | `0.05` | [blazesbot/bot/pacote_de_coragem.py:133](blazesbot/bot/pacote_de_coragem.py#L133) | — | Entre um clique direito e o seguinte. Curto porque os cliques vão POSTADOS na |
| `LIMIAR_DO_PACKAGE_EM_COR` | `0.92` | [blazesbot/bot/pacote_de_coragem.py:104](blazesbot/bot/pacote_de_coragem.py#L104) | — | Limiar do casamento EM COR do ícone do item. Remedido com o template atual |
| `PASSO_DA_ESPERA_DA_BOLSA` | `0.05` | [blazesbot/bot/pacote_de_coragem.py:116](blazesbot/bot/pacote_de_coragem.py#L116) | — | De quanto em quanto tempo perguntar se a bolsa já abriu. A leitura custa |
| `RODADAS_DE_USO_DO_PACKAGE` | `5` | [blazesbot/bot/pacote_de_coragem.py:88](blazesbot/bot/pacote_de_coragem.py#L88) | — | Rodadas de "procurar -> clicar em todos -> reconferir". Uma captura, todos os |
| `SEGUNDOS_ESPERANDO_A_BOLSA` | `0.2` | [blazesbot/bot/pacote_de_coragem.py:112](blazesbot/bot/pacote_de_coragem.py#L112) | — | Quanto esperar a bolsa CONFIRMAR que abriu, lendo a memória. `bag_open()` é uma |
| `TEMPLATE_PACKAGE_COURAGE` | `'package_courage.png'` | [blazesbot/bot/pacote_de_coragem.py:77](blazesbot/bot/pacote_de_coragem.py#L77) | — | O template (o arquivo em `data/templates/item/`). Foi renomeado de |
| `TETO_DA_PRIMEIRA_OLHADA_DO_PACKAGE` | `1.5` | [blazesbot/bot/pacote_de_coragem.py:128](blazesbot/bot/pacote_de_coragem.py#L128) | — | 1ª OLHADA VAZIA NÃO É "NÃO TEM" (13/10/2026): no PC fraco de um amigo, 3 runs |
| `PROGRESSO_MINIMO` | `1.0` | [blazesbot/bot/pcp/coleira.py:49](blazesbot/bot/pcp/coleira.py#L49) | retorno_ao_spot.py | O quanto a distância tem de cair para o recolhimento valer como progresso. |
| `CAIU` | `'caiu'` | [blazesbot/bot/pcp/combate.py:57](blazesbot/bot/pcp/combate.py#L57) | executor.py, routine.py, sonda_da_flag.py, combate.py, espera_do_reseter.py, combate.py, mob_ocioso.py, ponto_do_boss.py, navegacao.py, correio.py, routine.py, pedido_de_entrada.py, teste_do_cursor.py, registro_de_mortes.py, vigia_da_vida.py | — |
| `MORRI` | `'morri'` | [blazesbot/bot/pcp/combate.py:54](blazesbot/bot/pcp/combate.py#L54) | cura.py, executor.py, fada_reviver.py, morte.py, routine.py | Por que um laço de luta terminou. |
| `PERDI` | `'perdi'` | [blazesbot/bot/pcp/combate.py:58](blazesbot/bot/pcp/combate.py#L58) | — | — |
| `SAIU_DE_COMBATE` | `'saiu'` | [blazesbot/bot/pcp/combate.py:56](blazesbot/bot/pcp/combate.py#L56) | — | — |
| `TEMPO` | `'tempo'` | [blazesbot/bot/pcp/combate.py:55](blazesbot/bot/pcp/combate.py#L55) | executor.py, routine.py, combate.py, deletador.py, espera_do_reseter.py, fada.py, gerente.py, login.py, login_states.py, morte.py, pedido_de_entrada.py, rotina_de_cave.py, supervisor.py, watchdog.py, cronometro.py, espera.py, indice_de_tempos.py, pet.py, quedas.py, relatorio_de_latencia.py, relatorio_da_rota.py | — |
| `CADENCIA_DA_PUBLICACAO` | `1.0` | [blazesbot/bot/pcp/equipe.py:92](blazesbot/bot/pcp/equipe.py#L92) | — | De quanto em quanto tempo a conta republica o estado no mural. A volta da |
| `CADENCIA_DOS_AVISOS` | `5.0` | [blazesbot/bot/pcp/equipe.py:89](blazesbot/bot/pcp/equipe.py#L89) | — | Aviso "esperando fulano" a cada tanto -- o log diz QUEM falta, não só que falta. |
| `FADA` | `'fada'` | [blazesbot/bot/pcp/equipe.py:81](blazesbot/bot/pcp/equipe.py#L81) | afericao_do_aliado.py, cura.py, executor.py, fada_dano.py, luta.py, deletador.py, fada.py, ding_yin.py, fuga.py, laco.py, montagem.py, fada_montagem.py, fada_na_cave.py, fada_ociosa.py, fada_pelo_jogo.py, fada_pet.py, fada_reviver.py, fada_sem_parar.py, formacao_no_chefe.py, fada.py, routine.py, morte.py, mural.py, fada.py, sentinela.py, sozinho.py, supervisor.py, time_do_app.py, config.py, opcoes_da_fada_livre.py, sincronizar_nomes_do_lixo.py, web_posicao_fixa.py | — |
| `LIDER` | `'lider'` | [blazesbot/bot/pcp/equipe.py:79](blazesbot/bot/pcp/equipe.py#L79) | — | — |
| `MEMBRO` | `'membro'` | [blazesbot/bot/pcp/equipe.py:80](blazesbot/bot/pcp/equipe.py#L80) | aceite_continuo.py, time_de_cave.py | — |
| `PASSO_DA_PRONTIDAO` | `0.5` | [blazesbot/bot/pcp/equipe.py:94](blazesbot/bot/pcp/equipe.py#L94) | — | Passo entre perguntas das esperas de prontidão (leitura de mural, sem custo). |
| `PASSO_ENTRE_CONVITES` | `1.0` | [blazesbot/bot/pcp/equipe.py:96](blazesbot/bot/pcp/equipe.py#L96) | — | Passo entre uma rodada de convites e a pergunta "o time fechou?". |
| `ROTULO_NA_ENTRADA` | `'At Cave Entrance'` | [blazesbot/bot/pcp/equipe.py:84](blazesbot/bot/pcp/equipe.py#L84) | — | Os rótulos das barreiras (GetReady do Raaski). |
| `ROTULO_TIME_FECHADO` | `'Team Invite'` | [blazesbot/bot/pcp/equipe.py:85](blazesbot/bot/pcp/equipe.py#L85) | — | — |
| `ROTULO_TODOS_DENTRO` | `'All in cave'` | [blazesbot/bot/pcp/equipe.py:86](blazesbot/bot/pcp/equipe.py#L86) | fada.py | — |
| `ESPERA_ENTRE_PASSADAS` | `10.0` | [blazesbot/bot/pcp/fada.py:45](blazesbot/bot/pcp/fada.py#L45) | — | Depois de uma passada que não deu certo, espera isto antes de recomeçar (a |
| `PASSO_DE_ENTRAR` | `0.5` | [blazesbot/bot/pcp/fada.py:42](blazesbot/bot/pcp/fada.py#L42) | — | — |
| `PASSO_ESPERANDO_O_LIDER` | `0.5` | [blazesbot/bot/pcp/fada.py:41](blazesbot/bot/pcp/fada.py#L41) | fada.py | — |
| `CORAL_GOBLIN` | `'Coral Goblin'` | [blazesbot/bot/pcp/mapa_pcp.py:62](blazesbot/bot/pcp/mapa_pcp.py#L62) | routine.py | Monstros e Bosses da instância (lista de nomes de alvo do Raaski, 0xC13D50) |
| `GATILHO_ENTRADA` | `'to enter the cave'` | [blazesbot/bot/pcp/mapa_pcp.py:70](blazesbot/bot/pcp/mapa_pcp.py#L70) | — | — |
| `GATILHO_SAIDA` | `'to leave PCP'` | [blazesbot/bot/pcp/mapa_pcp.py:71](blazesbot/bot/pcp/mapa_pcp.py#L71) | — | — |
| `ITEM_PACOTE_DE_COURAGE` | `'Package of Courage Badge 5x.png'` | [blazesbot/bot/pcp/mapa_pcp.py:39](blazesbot/bot/pcp/mapa_pcp.py#L39) | — | O pacote de Courage do dado (arquivo de `loot_pcp/`). Com `usar_pacote_de_coragem` |
| `LINK_CORREIO` | `'link_correio.png'` | [blazesbot/bot/pcp/mapa_pcp.py:435](blazesbot/bot/pcp/mapa_pcp.py#L435) | correio.py | O link do diálogo ("to send some items" no Raaski): `data/templates/entrada/`. |
| `LINK_ENTRAR_PCP` | `'link_enter_pcp.png'` | [blazesbot/bot/pcp/mapa_pcp.py:299](blazesbot/bot/pcp/mapa_pcp.py#L299) | entrada.py | Links do Soul of Flood Dragon (PNG também a recortar) |
| `LINK_SAIR_PCP` | `'link_leave_pcp.png'` | [blazesbot/bot/pcp/mapa_pcp.py:300](blazesbot/bot/pcp/mapa_pcp.py#L300) | entrada.py | — |
| `MAXIMO_DE_DESCONHECIDOS_GUARDADOS` | `40` | [blazesbot/bot/pcp/mapa_pcp.py:475](blazesbot/bot/pcp/mapa_pcp.py#L475) | loot.py | — |
| `MAXIMO_DE_RODADAS_DO_DADO` | `16` | [blazesbot/bot/pcp/mapa_pcp.py:418](blazesbot/bot/pcp/mapa_pcp.py#L418) | loot.py | Tetos (nunca gasto): rodadas por passada (uma janela por rodada, foto nova a |
| `MINIMO_DE_DESCONHECIDOS_PARA_DESCONFIAR` | `3` | [blazesbot/bot/pcp/mapa_pcp.py:409](blazesbot/bot/pcp/mapa_pcp.py#L409) | loot.py | Quantas janelas, todas de item desconhecido, na MESMA foto, fazem desconfiar da |
| `NOME_DA_TELEPORT_STONE` | `'Teleport Stone'` | [blazesbot/bot/pcp/mapa_pcp.py:446](blazesbot/bot/pcp/mapa_pcp.py#L446) | correio.py | O nome do item no jogo, para usá-lo pela interface Lua (`bolsa_pela_memoria`). |
| `NPC_CORREIO` | `'Post Officer'` | [blazesbot/bot/pcp/mapa_pcp.py:433](blazesbot/bot/pcp/mapa_pcp.py#L433) | correio.py | — |
| `NPC_ENTRADA` | `'Soul of Flood Dragon'` | [blazesbot/bot/pcp/mapa_pcp.py:67](blazesbot/bot/pcp/mapa_pcp.py#L67) | entrada.py | NPCs de entrada e saída |
| `NPC_NOME` | `'Soul of Flood Dragon'` | [blazesbot/bot/pcp/mapa_pcp.py:69](blazesbot/bot/pcp/mapa_pcp.py#L69) | entrada.py | — |
| `NPC_SAIDA` | `'Soul of Flood Dragon'` | [blazesbot/bot/pcp/mapa_pcp.py:68](blazesbot/bot/pcp/mapa_pcp.py#L68) | — | — |
| `SPECTER_SERVANT` | `'Specter Servant'` | [blazesbot/bot/pcp/mapa_pcp.py:64](blazesbot/bot/pcp/mapa_pcp.py#L64) | combate.py | — |
| `SUBPASTA_DOS_DESCONHECIDOS` | `'desconhecidos'` | [blazesbot/bot/pcp/mapa_pcp.py:474](blazesbot/bot/pcp/mapa_pcp.py#L474) | loot.py | Recortes de ícone desconhecido guardados para o usuário cadastrar (renomear e |
| `TEMPLATE_DA_ABA_ENVIAR` | `'correio/aba_enviar.png'` | [blazesbot/bot/pcp/mapa_pcp.py:440](blazesbot/bot/pcp/mapa_pcp.py#L440) | correio.py | — |
| `TEMPLATE_DA_JANELA_DE_DADO` | `'janela_de_dado_titulo.png'` | [blazesbot/bot/pcp/mapa_pcp.py:381](blazesbot/bot/pcp/mapa_pcp.py#L381) | loot.py | O recorte do TÍTULO da janela ("Dice_Window.bmp" do Raaski, 27x11, convertido sem |
| `TEMPLATE_DA_JANELA_DO_CORREIO` | `'correio/janela_do_correio.png'` | [blazesbot/bot/pcp/mapa_pcp.py:439](blazesbot/bot/pcp/mapa_pcp.py#L439) | correio.py | Recortes da janela do correio, em `data/templates/correio/` (fora do git): o |
| `TEMPLATE_DA_TELEPORT_STONE` | `'item/teleport_stone.png'` | [blazesbot/bot/pcp/mapa_pcp.py:444](blazesbot/bot/pcp/mapa_pcp.py#L444) | correio.py | — |
| `TEMPLATE_DO_BOTAO_ENVIAR` | `'correio/botao_enviar.png'` | [blazesbot/bot/pcp/mapa_pcp.py:442](blazesbot/bot/pcp/mapa_pcp.py#L442) | correio.py | — |
| `TEMPLATE_DO_CAMPO_DESTINATARIO` | `'correio/campo_destinatario.png'` | [blazesbot/bot/pcp/mapa_pcp.py:441](blazesbot/bot/pcp/mapa_pcp.py#L441) | correio.py | — |
| `TEMPLATE_DO_FECHAR_O_CORREIO` | `'correio/botao_fechar.png'` | [blazesbot/bot/pcp/mapa_pcp.py:443](blazesbot/bot/pcp/mapa_pcp.py#L443) | correio.py | — |
| `TOLERANCIA_DA_ROTA` | `7` | [blazesbot/bot/pcp/mapa_pcp.py:164](blazesbot/bot/pcp/mapa_pcp.py#L164) | andador_de_cave.py, mapa_bc.py, rota_da_fay.py, mapa_hh.py, navegacao.py, rota.py, trilha.py | A que distância de um waypoint da rota (`Navigator.seguir_rota`) ele conta |
| `YE_CHUN` | `'Ye Chun'` | [blazesbot/bot/pcp/mapa_pcp.py:63](blazesbot/bot/pcp/mapa_pcp.py#L63) | routine.py | — |
| `ENTRE_PEDIDOS` | `0.03` | [blazesbot/bot/pedido_de_entrada.py:76](blazesbot/bot/pedido_de_entrada.py#L76) | routine.py, routine.py | Entre um pedido e o seguinte. Os 20 ms são a cadência do `CaveEnter` do |
| `FPS_DA_PORTA` | `60` | [blazesbot/bot/pedido_de_entrada.py:120](blazesbot/bot/pedido_de_entrada.py#L120) | — | Durante a tentativa, suspende o horário de 30 FPS nos dois planos somente se |
| `JANELA_SEM_PEDIDO_PARA_VOLTAR_S` | `1.0` | [blazesbot/bot/pedido_de_entrada.py:121](blazesbot/bot/pedido_de_entrada.py#L121) | — | — |
| `MB_DO_CLIENTE_QUE_FREIA` | `2500` | [blazesbot/bot/pedido_de_entrada.py:129](blazesbot/bot/pedido_de_entrada.py#L129) | — | FREIO DE MEMÓRIA (13/12/2026). Rede de segurança: o vazamento por recusa é |
| `N_PEDIDOS_POR_QUADRO` | `8` | [blazesbot/bot/pedido_de_entrada.py:113](blazesbot/bot/pedido_de_entrada.py#L113) | — | VÁRIOS PEDIDOS NO MESMO QUADRO (11/12/2026). O ClientGate roda uma chamada |
| `PASSO_DA_DISPUTA` | `0.001` | [blazesbot/bot/pedido_de_entrada.py:96](blazesbot/bot/pedido_de_entrada.py#L96) | entrar_na_cave.py | CADÊNCIA POR ALVO (04/12/2026, usuário: "chegar nas 20 tentativas por segundo |
| `PASSO_DA_SAIDA_PELA_MEMORIA` | `0.05` | [blazesbot/bot/pedido_de_entrada.py:148](blazesbot/bot/pedido_de_entrada.py#L148) | — | — |
| `PRAZO_SEM_LUA_DEPOIS_DE_FALHA` | `10.0` | [blazesbot/bot/pedido_de_entrada.py:115](blazesbot/bot/pedido_de_entrada.py#L115) | — | — |
| `SEGUNDOS_ENTRE_INTERACTS` | `10.0` | [blazesbot/bot/pedido_de_entrada.py:134](blazesbot/bot/pedido_de_entrada.py#L134) | entrar_na_cave.py | O Interact é refeito neste intervalo só por garantia (a fonte não refaz; não |
| `SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA` | `10.0` | [blazesbot/bot/pedido_de_entrada.py:140](blazesbot/bot/pedido_de_entrada.py#L140) | routine.py, entrar_na_cave.py, routine.py, indice_de_tempos.py | De quanto em quanto tempo a disputa escreve uma linha no log. Era a cada 15 |
| `TETO_DA_SAIDA_PELA_MEMORIA` | `2.0` | [blazesbot/bot/pedido_de_entrada.py:147](blazesbot/bot/pedido_de_entrada.py#L147) | — | SAÍDA PELA MEMÓRIA: `RequestLeaveEctype:cave?id=N` tira o personagem da cave |
| `PASSO_DO_MENU` | `0.06` | [blazesbot/bot/pick_mode.py:66](blazesbot/bot/pick_mode.py#L66) | — | — |
| `TENTATIVAS_DO_PICK_MODE` | `2` | [blazesbot/bot/pick_mode.py:69](blazesbot/bot/pick_mode.py#L69) | — | Tentativas de abrir o submenu antes de desistir nesta montagem. |
| `TETO_DO_MENU` | `0.8` | [blazesbot/bot/pick_mode.py:65](blazesbot/bot/pick_mode.py#L65) | — | TETO da espera pelo menu e pelo submenu aparecerem. TETO, não gasto: quem |
| `DISTANCIA_MAXIMA_PARA_IR` | `1000` | [blazesbot/bot/posicao_fixa.py:34](blazesbot/bot/posicao_fixa.py#L34) | fada_montagem.py | — |
| `LIMIAR_PARA_IR` | `35` | [blazesbot/bot/posicao_fixa.py:33](blazesbot/bot/posicao_fixa.py#L33) | laco.py | 35 é o limite do minimapa da volta (`retorno_ao_spot.LIMIAR_DO_MINIMAPA`); |
| `TETO_DA_IDA_NO_ARRANQUE` | `300.0` | [blazesbot/bot/posicao_fixa.py:36](blazesbot/bot/posicao_fixa.py#L36) | emprestimo.py | A volta mais longa medida: 532 u com travessia em 108,5 s (25,7 s de varredura). |
| `MINIMO_DE_VAGAS` | `5` | [blazesbot/bot/preparo_em_stone.py:32](blazesbot/bot/preparo_em_stone.py#L32) | conversa.py | Casas livres exigidas antes de sair de Stone (usuário, 30/11/2026). |
| `ID_DO_HOLLOW` | `2791` | [blazesbot/bot/quests_do_dia.py:265](blazesbot/bot/quests_do_dia.py#L265) | — | — |
| `LIMITE_DO_HOLLOW` | `3` | [blazesbot/bot/quests_do_dia.py:37](blazesbot/bot/quests_do_dia.py#L37) | gerente.py, fluxo.py | O Hollow só se pega 3x por dia (regra do jogo). |
| `PASSO_DAS_RUNS_DA_LIDER` | `0.5` | [blazesbot/bot/quests_do_dia.py:165](blazesbot/bot/quests_do_dia.py#L165) | — | — |
| `PASSO_DO_VEREDITO` | `0.5` | [blazesbot/bot/quests_do_dia.py:272](blazesbot/bot/quests_do_dia.py#L272) | — | — |
| `PROP_RUNS_DO_DIA` | `'runsDoDia'` | [blazesbot/bot/quests_do_dia.py:162](blazesbot/bot/quests_do_dia.py#L162) | — | As runs do dia (usuário, 10/12/2026: "tem que descontar sim as quests que ja foram |
| `PROP_VEREDITO_DO_SSC` | `'vereditoSsc'` | [blazesbot/bot/quests_do_dia.py:268](blazesbot/bot/quests_do_dia.py#L268) | — | — |
| `REFACOES_DO_SSC` | `2` | [blazesbot/bot/quests_do_dia.py:267](blazesbot/bot/quests_do_dia.py#L267) | — | Quantas vezes seguidas o time refaz o SSC antes de seguir como antes. NÃO medido. |
| `TETO_DAS_RUNS_DA_LIDER` | `30.0` | [blazesbot/bot/quests_do_dia.py:164](blazesbot/bot/quests_do_dia.py#L164) | — | Quanto o membro espera a líder publicar as runs na largada. NÃO medido. |
| `TETO_DO_VEREDITO` | `120.0` | [blazesbot/bot/quests_do_dia.py:271](blazesbot/bot/quests_do_dia.py#L271) | — | Quanto o membro espera o veredito da líder no fim da cave. NÃO medido: a líder |
| `OLHADAS_PARA_SAIR` | `5` | [blazesbot/bot/readicao.py:41](blazesbot/bot/readicao.py#L41) | — | Olhadas seguidas vendo o time partido antes de sair do meu. Decisão de projeto, |
| `PASSO_DA_OLHADA` | `1.0` | [blazesbot/bot/readicao.py:37](blazesbot/bot/readicao.py#L37) | dupla.py | Cadência da olhada no time pela memória. Decisão de projeto, não medida: é |
| `DESCONTO_DO_ALVO` | `10.0` | [blazesbot/bot/regeneracao_aprendida.py:58](blazesbot/bot/regeneracao_aprendida.py#L58) | — | Pontos de vida a menos por volta sobrevivida, e o piso. NÃO MEDIDOS: a morte |
| `PISO_DO_ALVO` | `20.0` | [blazesbot/bot/regeneracao_aprendida.py:59](blazesbot/bot/regeneracao_aprendida.py#L59) | — | — |
| `SOBREVIDA_QUE_PROVA` | `300.0` | [blazesbot/bot/regeneracao_aprendida.py:55](blazesbot/bot/regeneracao_aprendida.py#L55) | — | Sobrevida que prova que a vida da saída bastou. Do vão medido entre as mortes |
| `TETO_DA_REGENERACAO_DO_APP` | `30.0` | [blazesbot/bot/regeneracao_aprendida.py:50](blazesbot/bot/regeneracao_aprendida.py#L50) | fada_montagem.py | O TETO DA REGENERAÇÃO DO APP (usuário, 16/11/2026): "pelo menos deixa ele |
| `PASSO_DA_AMOSTRA` | `1.0` | [blazesbot/bot/registro_de_luta.py:32](blazesbot/bot/registro_de_luta.py#L32) | trilha.py | Cadência da amostra do time. Só de log: não muda nada no jogo. |
| `ESPERA_CEGA_DO_RETORNO` | `1.0` | [blazesbot/bot/retorno_a_cidade.py:31](blazesbot/bot/retorno_a_cidade.py#L31) | — | `ESPERA_ENTRE_TENTATIVAS_DE_RETORNO` virou TETO por tentativa: 1 s cego e |
| `MASCARA_INDISPONIVEL` | `0.99` | [blazesbot/bot/retorno_a_cidade.py:57](blazesbot/bot/retorno_a_cidade.py#L57) | — | Máscara em 1 pode ser "indisponível", não "acabou de usar": a skill 201 da |
| `NOME_DA_PEDRA_DE_RETORNO` | `'Stone City Return Charm'` | [blazesbot/bot/retorno_a_cidade.py:50](blazesbot/bot/retorno_a_cidade.py#L50) | vendor.py, conversa_com_npc.py | — |
| `NOME_DO_GUILD_TOKEN` | `'Guild Token'` | [blazesbot/bot/retorno_a_cidade.py:49](blazesbot/bot/retorno_a_cidade.py#L49) | — | — |
| `PASSO_DA_CHEGADA_DO_RETORNO` | `0.25` | [blazesbot/bot/retorno_a_cidade.py:32](blazesbot/bot/retorno_a_cidade.py#L32) | — | — |
| `PASSO_DA_RECARGA_GLOBAL` | `0.3` | [blazesbot/bot/retorno_a_cidade.py:54](blazesbot/bot/retorno_a_cidade.py#L54) | — | — |
| `TETO_DA_RECARGA_GLOBAL` | `1.5` | [blazesbot/bot/retorno_a_cidade.py:53](blazesbot/bot/retorno_a_cidade.py#L53) | — | A recarga GLOBAL (~1 s depois de qualquer skill ou item; série da conta09, |
| `ABERTURAS_SEM_PROGRESSO` | `3` | [blazesbot/bot/retorno_ao_spot.py:43](blazesbot/bot/retorno_ao_spot.py#L43) | — | — |
| `CHEGOU` | `2` | [blazesbot/bot/retorno_ao_spot.py:39](blazesbot/bot/retorno_ao_spot.py#L39) | caminho_do_jogo.py, emprestimo.py, montagem.py, fada_montagem.py, cura_entre_bosses.py, mana_da_cave.py, navegacao.py | — |
| `CHEGOU_NO_WAYPOINT` | `4` | [blazesbot/bot/retorno_ao_spot.py:51](blazesbot/bot/retorno_ao_spot.py#L51) | — | ROTA SEGURA (07/11/2026): waypoint alcançado a esta distância; sem chegar |
| `PARADO` | `0.8` | [blazesbot/bot/retorno_ao_spot.py:41](blazesbot/bot/retorno_ao_spot.py#L41) | alvo_parado.py, afericao_do_aliado.py, executor.py, sincronia.py, routine.py, combate.py, espiral_de_dialogo.py, fuga.py, mob_ocioso.py, routine.py, leitura_do_slot.py, navegacao.py, routine.py, teste_do_cursor.py, ui_do_jogo.py, calibracao.py, inputs.py, memory.py, mouse_shield.py | — |
| `PASSO_DA_MONTARIA` | `0.2` | [blazesbot/bot/retorno_ao_spot.py:47](blazesbot/bot/retorno_ao_spot.py#L47) | — | Passos de laço que PERGUNTAM (montou? andou?), não esperas cegas. |
| `PROGRESSO_MINIMO` | `5` | [blazesbot/bot/retorno_ao_spot.py:44](blazesbot/bot/retorno_ao_spot.py#L44) | coleira.py | — |
| `TETO_DE_UM_TRECHO_PELO_MAPA` | `120.0` | [blazesbot/bot/retorno_ao_spot.py:42](blazesbot/bot/retorno_ao_spot.py#L42) | — | — |
| `TETO_PARA_MONTAR` | `3.0` | [blazesbot/bot/retorno_ao_spot.py:45](blazesbot/bot/retorno_ao_spot.py#L45) | — | — |
| `TETO_POR_WAYPOINT` | `12.0` | [blazesbot/bot/retorno_ao_spot.py:52](blazesbot/bot/retorno_ao_spot.py#L52) | — | — |
| `PASSO_DA_PASSIVA` | `0.05` | [blazesbot/bot/rotacao_do_assassin.py:24](blazesbot/bot/rotacao_do_assassin.py#L24) | — | — |
| `TETO_DA_PASSIVA_ANDAR` | `0.4` | [blazesbot/bot/rotacao_do_assassin.py:23](blazesbot/bot/rotacao_do_assassin.py#L23) | — | TETO, NÃO MEDIDO: sai no instante em que a passiva muda. Medir pelo log do Bob/conta01. |
| `CADENCIA_DE_GRAVAR_O_TEMPO_RODANDO` | `60.0` | [blazesbot/bot/rotina_de_cave.py:60](blazesbot/bot/rotina_de_cave.py#L60) | — | De quanto em quanto (segundos) o TEMPO RODANDO vai para o disco |
| `DEGRAUS_DO_VAI_E_VOLTA` | `4` | [blazesbot/bot/rotina_de_cave.py:93](blazesbot/bot/rotina_de_cave.py#L93) | tamanho_da_janela.py | — |
| `ENCOLHER_NO_VAI_E_VOLTA` | `64` | [blazesbot/bot/rotina_de_cave.py:92](blazesbot/bot/rotina_de_cave.py#L92) | — | — |
| `FALHAS_EM_SEQUENCIA` | `4` | [blazesbot/bot/rotina_de_cave.py:54](blazesbot/bot/rotina_de_cave.py#L54) | routine.py | Falhas seguidas que fazem a conta contar como PARADA (bolinha amarela). É o |
| `LIMIAR_DO_ESTADO_LONGO` | `5.0` | [blazesbot/bot/rotina_de_cave.py:49](blazesbot/bot/rotina_de_cave.py#L49) | — | Um estado que segue no mesmo lugar por mais que isto (segundos) também vai |
| `PAUSA_DO_DEGRAU_LENTO` | `0.5` | [blazesbot/bot/rotina_de_cave.py:94](blazesbot/bot/rotina_de_cave.py#L94) | tamanho_da_janela.py | — |
| `CADENCIA_DA_CONEXAO` | `0.5` | [blazesbot/bot/sentinela.py:197](blazesbot/bot/sentinela.py#L197) | — | — |
| `CADENCIA_DO_VIGIA` | `6.0` | [blazesbot/bot/sentinela.py:134](blazesbot/bot/sentinela.py#L134) | luta.py, fps_do_cliente.py, queda_ao_acordar_a_tela.py | O ORÇAMENTO DE 20 SEGUNDOS, repartido |
| `MAXIMO_DE_POUCAS_TRAVADAS` | `3` | [blazesbot/bot/sentinela.py:167](blazesbot/bot/sentinela.py#L167) | — | — |
| `STRIKES_COM_POUCAS_TRAVADAS` | `10` | [blazesbot/bot/sentinela.py:166](blazesbot/bot/sentinela.py#L166) | — | ATÉ TRÊS CONTAS TRAVADAS ESPERAM 60 s (10 voltas de 6 s) -- decisão do usuário, |
| `STRIKES_PARA_CONEXAO_FECHADA` | `2` | [blazesbot/bot/sentinela.py:198](blazesbot/bot/sentinela.py#L198) | — | — |
| `STRIKES_PARA_JANELA_SUMIDA` | `2` | [blazesbot/bot/sentinela.py:151](blazesbot/bot/sentinela.py#L151) | — | AS CONFIRMAÇÕES -- a defesa contra derrubar conta boa por causa de lag |
| `STRIKES_PARA_JANELA_TRAVADA` | `3` | [blazesbot/bot/sentinela.py:160](blazesbot/bot/sentinela.py#L160) | — | JANELA TRAVADA é o sinal ruidoso, e é o único que precisa de defesa de |
| `CADENCIA_DOS_APERTOS_DA_SS` | `1.0` | [blazesbot/bot/sonda_da_cura.py:99](blazesbot/bot/sonda_da_cura.py#L99) | — | A SUPER SKILL DA ENTRADA INSISTE (usuario, 22/11/2026). Todo item ou skill |
| `PASSO_DA_SONDA` | `0.25` | [blazesbot/bot/sonda_da_cura.py:37](blazesbot/bot/sonda_da_cura.py#L37) | sonda_da_entrada.py, sonda_da_flag.py, instrumentar_clique.py | PASSO: cadencia da leitura. 0,25 s e o pedido da medicao; a leitura e de |
| `SUBIDAS_PARA_CONFIRMAR_A_SS` | `2` | [blazesbot/bot/sonda_da_cura.py:103](blazesbot/bot/sonda_da_cura.py#L103) | — | "Pegou" = DUAS subidas de 1% (usuario); uma so pode ser regeneracao. Confirmou, |
| `TETO_DA_SS` | `5.0` | [blazesbot/bot/sonda_da_cura.py:100](blazesbot/bot/sonda_da_cura.py#L100) | — | — |
| `TETO_PARA_VER_SE_AINDA_CURA` | `2.0` | [blazesbot/bot/sonda_da_cura.py:106](blazesbot/bot/sonda_da_cura.py#L106) | — | SS que so subiu uma vez na janela: espera ate isto pela 2a subida antes de |
| `CORAGEM_POR_SOUL_BELL` | `90` | [blazesbot/bot/soul_bell.py:25](blazesbot/bot/soul_bell.py#L25) | — | A troca do Courage Merchant (medido na conta01: 407 -> 317 numa troca, 28/11/2026). |
| `FATOR_DA_COMPANHIA` | `2` | [blazesbot/bot/sozinho.py:48](blazesbot/bot/sozinho.py#L48) | — | "Junto" é até o dobro da lonjura do líder (Q27): quem está longe não ajuda. |
| `PRAZO_PARA_AJUDAR` | `2.0` | [blazesbot/bot/sozinho.py:58](blazesbot/bot/sozinho.py#L58) | — | No reativo, quanto o companheiro fica em batalha antes de os outros ajudarem: |
| `TETO_SOZINHO_SEGUNDOS` | `240.0` | [blazesbot/bot/sozinho.py:45](blazesbot/bot/sozinho.py#L45) | — | Números DITADOS PELO USUÁRIO no grilling de 26/11/2026, não medidos. |
| `VIDA_PARA_DERRUBAR_PCT` | `20.0` | [blazesbot/bot/sozinho.py:46](blazesbot/bot/sozinho.py#L46) | — | — |
| `FATIA_DA_ESPERA_DO_CARREGAMENTO` | `0.5` | [blazesbot/bot/supervisor.py:160](blazesbot/bot/supervisor.py#L160) | — | — |
| `LINHA_DE_COMANDO_DO_CLIENTE` | `'client.exe ur;name=test;ip=54.84.182.198;port=8888'` | [blazesbot/bot/supervisor.py:147](blazesbot/bot/supervisor.py#L147) | — | — |
| `TETO_DA_ESPERA_PELA_FADA` | `60.0` | [blazesbot/bot/supervisor.py:175](blazesbot/bot/supervisor.py#L175) | — | Quanto uma vítima espera pela Fada antes de voltar para a poção. |
| `TETO_DA_FATIA_DE_ESPERA` | `0.25` | [blazesbot/bot/supervisor.py:166](blazesbot/bot/supervisor.py#L166) | — | Teto de uma fatia dentro de `_AnyEvent.wait`. É REDE, não o caminho normal -- |
| `TETO_DO_CARREGAMENTO_DO_JOGO` | `300.0` | [blazesbot/bot/supervisor.py:159](blazesbot/bot/supervisor.py#L159) | — | Quanto o cliente pode ficar em 'Game', contado do NASCIMENTO do processo, |
| `TITULO_DO_JOGO_CARREGANDO` | `'Game'` | [blazesbot/bot/supervisor.py:154](blazesbot/bot/supervisor.py#L154) | — | Título da janela enquanto o jogo carrega ("Loading..."). Medido em 06/10/2026 |
| `ALTURA_DA_LINHA_DO_MENU` | `21` | [blazesbot/bot/team.py:186](blazesbot/bot/team.py#L186) | — | — |
| `ALTURA_DO_MENU_LONGO` | `200` | [blazesbot/bot/team.py:190](blazesbot/bot/team.py#L190) | — | — |
| `ALTURA_MAXIMA_DO_MENU` | `300` | [blazesbot/bot/team.py:189](blazesbot/bot/team.py#L189) | — | — |
| `ESPERA_DO_MENU` | `0.35` | [blazesbot/bot/team.py:193](blazesbot/bot/team.py#L193) | — | Tempo para o menu de contexto aparecer depois do clique direito. |
| `ESPERA_PELA_RESPOSTA` | `4.0` | [blazesbot/bot/team.py:198](blazesbot/bot/team.py#L198) | posicao_fixa.py, time_de_cave.py, time_do_app.py | Quanto esperar a outra conta aceitar. Ela recebe o anúncio interno e clica no |
| `INICIO_DA_MEDIDA_DO_MENU` | `8` | [blazesbot/bot/team.py:187](blazesbot/bot/team.py#L187) | — | — |
| `LARGURA_DA_MEDIDA_DO_MENU` | `40` | [blazesbot/bot/team.py:188](blazesbot/bot/team.py#L188) | — | — |
| `LINHAS_A_MAIS_QUANDO_PERTO` | `3` | [blazesbot/bot/team.py:185](blazesbot/bot/team.py#L185) | — | QUAL DOS DOIS MENUS VEIO se mede na hora, pela ALTURA da caixa que apareceu |
| `MAX_ENTRADAS` | `12` | [blazesbot/bot/team.py:209](blazesbot/bot/team.py#L209) | — | Quantas linhas da lista limpar antes de desistir. |
| `MENU_LEAVE_TEMPLATE` | `'menu_leave_team.png'` | [blazesbot/bot/team.py:92](blazesbot/bot/team.py#L92) | — | — |
| `MENU_TEAM_UP_TEMPLATE` | `'menu_team_up.png'` | [blazesbot/bot/team.py:146](blazesbot/bot/team.py#L146) | — | Item "Team up" do menu de contexto da entrada na lista. |
| `PASSO_DA_CAIXA_DO_NICK` | `0.1` | [blazesbot/bot/team.py:124](blazesbot/bot/team.py#L124) | — | — |
| `PASSO_DA_ESPERA_DO_TIME` | `0.1` | [blazesbot/bot/team.py:206](blazesbot/bot/team.py#L206) | time_do_app.py | De quanto em quanto tempo conferir se o time já formou. |
| `PASSO_DA_LINHA_ASSENTAR` | `0.1` | [blazesbot/bot/team.py:143](blazesbot/bot/team.py#L143) | — | — |
| `PASSO_DA_LISTA_DE_AMIGOS` | `0.15` | [blazesbot/bot/team.py:132](blazesbot/bot/team.py#L132) | — | — |
| `PASSO_DA_LISTA_FECHAR` | `0.05` | [blazesbot/bot/team.py:134](blazesbot/bot/team.py#L134) | — | — |
| `SEMELHANCA_MINIMA` | `0.97` | [blazesbot/bot/team.py:108](blazesbot/bot/team.py#L108) | — | Semelhança a partir da qual um recorte aprendido é considerado o mesmo texto. |
| `TETO_DA_ABA_BLOCK` | `1.5` | [blazesbot/bot/team.py:131](blazesbot/bot/team.py#L131) | — | — |
| `TETO_DA_CAIXA_DO_NICK` | `1.5` | [blazesbot/bot/team.py:123](blazesbot/bot/team.py#L123) | — | A MESMA janela com a fonte SEM SUAVIZAÇÃO (PC do amigo, 1280x689, 18/10/2026): |
| `TETO_DA_LINHA_ASSENTAR` | `1.5` | [blazesbot/bot/team.py:142](blazesbot/bot/team.py#L142) | — | A LINHA DA BLOCK LIST SÓ VALE ASSENTADA (02/11/2026). Ao abrir, a linha vem destacada |
| `TETO_DA_LISTA_ABRIR` | `3.0` | [blazesbot/bot/team.py:130](blazesbot/bot/team.py#L130) | — | TETOS da lista de amigos: eram 0,6 s e 0,45 s cegos, e uma olhada só. Logo depois |
| `TETO_DA_LISTA_FECHAR` | `0.4` | [blazesbot/bot/team.py:133](blazesbot/bot/team.py#L133) | — | — |
| `CLIQUES_POR_FASE` | `20` | [blazesbot/bot/teste_do_cursor.py:91](blazesbot/bot/teste_do_cursor.py#L91) | — | Quantos cliques por fase. 20 dá resolução de 5 pontos percentuais -- suficiente |
| `DIFERENCA_QUE_E_EFEITO` | `3.0` | [blazesbot/bot/teste_do_cursor.py:95](blazesbot/bot/teste_do_cursor.py#L95) | instrumentar_clique.py | Quanto o minimapa precisa mudar para o clique contar como surtido efeito. O |
| `DISTANCIA_MINIMA_DO_ALVO` | `120` | [blazesbot/bot/teste_do_cursor.py:98](blazesbot/bot/teste_do_cursor.py#L98) | instrumentar_clique.py | Distância mínima entre o cursor físico e o alvo, em pixels do cliente. |
| `ESPERA_DEPOIS_DO_CLIQUE` | `0.35` | [blazesbot/bot/teste_do_cursor.py:100](blazesbot/bot/teste_do_cursor.py#L100) | — | — |
| `FALHAS_SEGUIDAS_ANTES_DE_AFROUXAR` | `5` | [blazesbot/bot/teto_do_dialogo.py:90](blazesbot/bot/teto_do_dialogo.py#L90) | ui_do_jogo.py | O TETO TAMBÉM APRENDE COM A FALHA -- 07/09/2026 |
| `FATOR_DE_AFROUXAMENTO` | `2.0` | [blazesbot/bot/teto_do_dialogo.py:93](blazesbot/bot/teto_do_dialogo.py#L93) | ui_do_jogo.py | Quanto o teto dobra a cada degrau de falhas. |
| `FOLGA_DA_REDESCOBERTA` | `1.5` | [blazesbot/bot/teto_do_dialogo.py:136](blazesbot/bot/teto_do_dialogo.py#L136) | — | Folga da REDESCOBERTA sobre o teto normal. Ali o clique pode ter errado o NPC |
| `FOLGA_SOBRE_O_PIOR_DIALOGO` | `2.0` | [blazesbot/bot/teto_do_dialogo.py:57](blazesbot/bot/teto_do_dialogo.py#L57) | — | Folga sobre a pior abertura observada. O dobro (2,0) dá espaço para uma variação sem |
| `LIMITE_DA_ESPERA_DO_DIALOGO_LENTA` | `0.65` | [blazesbot/bot/teto_do_dialogo.py:127](blazesbot/bot/teto_do_dialogo.py#L127) | — | Diálogo aparecer na REDESCOBERTA, depois de cada clique direito. Era `tick(1.3)` |
| `LIMITE_INICIAL_DA_ESPERA_DO_DIALOGO` | `0.6` | [blazesbot/bot/teto_do_dialogo.py:45](blazesbot/bot/teto_do_dialogo.py#L45) | — | TETO DA ESPERA DO DIÁLOGO -- ajustado pelo que foi MEDIDO, não chutado |
| `LIMITE_MAXIMO_DA_ESPERA_DO_DIALOGO` | `0.6` | [blazesbot/bot/teto_do_dialogo.py:53](blazesbot/bot/teto_do_dialogo.py#L53) | combate.py | Teto do teto. Passado disto, o diálogo não vai abrir mesmo, e insistir só |
| `LIMITE_MINIMO_DA_ESPERA_DO_DIALOGO` | `0.18` | [blazesbot/bot/teto_do_dialogo.py:49](blazesbot/bot/teto_do_dialogo.py#L49) | — | Piso: o valor que valia antes. Abaixo disto não se aperta nem com evidência -- |
| `MEMORIA_DE_ABERTURAS_DO_DIALOGO` | `12` | [blazesbot/bot/teto_do_dialogo.py:62](blazesbot/bot/teto_do_dialogo.py#L62) | — | Quantas aberturas guardar. Poucas de propósito: o que interessa é a condição |
| `TETO_DO_DESESPERO` | `1.2` | [blazesbot/bot/teto_do_dialogo.py:103](blazesbot/bot/teto_do_dialogo.py#L103) | ui_do_jogo.py | O teto do desespero. Passado daqui não é mais latência: é NPC errado, cliente |
| `CADENCIA_DO_AVISO_DO_TIME` | `30.0` | [blazesbot/bot/time_de_cave.py:75](blazesbot/bot/time_de_cave.py#L75) | — | — |
| `ESPERA_DEPOIS_DO_PICK_MODE` | `0.5` | [blazesbot/bot/time_de_cave.py:78](blazesbot/bot/time_de_cave.py#L78) | — | `TeamBuilder.SetPickModeFree`: os 500 ms depois do clique no "Free". |
| `ESPERA_DO_ITEM_DO_MENU` | `1.0` | [blazesbot/bot/time_de_cave.py:53](blazesbot/bot/time_de_cave.py#L53) | — | — |
| `ESPERA_DO_MENU_DO_RETRATO` | `1.0` | [blazesbot/bot/time_de_cave.py:52](blazesbot/bot/time_de_cave.py#L52) | — | — |
| `FOLGA_DO_ICONE_DO_CONVITE` | `40` | [blazesbot/bot/time_de_cave.py:70](blazesbot/bot/time_de_cave.py#L70) | — | — |
| `ICONE_DO_CONVITE` | `'btn_convite_minimizado.png'` | [blazesbot/bot/time_de_cave.py:65](blazesbot/bot/time_de_cave.py#L65) | — | O "!" do convite minimizado (`misc\Team_InviteIcon.bmp`), com a `Precision` 85 do |
| `LEITURAS_NO_TIME_PARA_SAIR` | `2` | [blazesbot/bot/time_de_cave.py:61](blazesbot/bot/time_de_cave.py#L61) | — | Leituras seguidas "estou no time da líder" antes de sair do aceite. Não medido: |
| `PASSO_DE_ESPERAR_O_SINAL` | `0.5` | [blazesbot/bot/time_de_cave.py:57](blazesbot/bot/time_de_cave.py#L57) | — | — |
| `PASSO_DE_ESPERAR_O_TIME` | `1.0` | [blazesbot/bot/time_de_cave.py:56](blazesbot/bot/time_de_cave.py#L56) | — | — |
| `PASSO_DO_ACEITE` | `0.5` | [blazesbot/bot/time_de_cave.py:58](blazesbot/bot/time_de_cave.py#L58) | — | — |
| `PRECISAO_DO_ICONE_DO_CONVITE` | `0.85` | [blazesbot/bot/time_de_cave.py:66](blazesbot/bot/time_de_cave.py#L66) | — | — |
| `SINAL_DE_ACEITAR` | `'acceptTeam'` | [blazesbot/bot/time_de_cave.py:48](blazesbot/bot/time_de_cave.py#L48) | time_hollow.py | O recado da líder ao membro: "vou te convidar, aceite". |
| `TENTATIVAS_DE_DESFAZER` | `3` | [blazesbot/bot/time_de_cave.py:54](blazesbot/bot/time_de_cave.py#L54) | — | — |
| `TETO_DO_TIME_NA_PORTA` | `900.0` | [blazesbot/bot/time_de_cave.py:74](blazesbot/bot/time_de_cave.py#L74) | — | Antes da porta da cave o membro espera o convite da líder, que pode vir de Stone |
| `CADENCIA_DAS_CONFERENCIAS` | `30.0` | [blazesbot/bot/time_do_app.py:123](blazesbot/bot/time_do_app.py#L123) | emprestimo.py, readicao.py | Conferência do time, FORA de batalha: por aqui entra quem loga atrasado. 30 s |
| `TENTATIVAS_POR_MEMBRO` | `4` | [blazesbot/bot/time_do_app.py:119](blazesbot/bot/time_do_app.py#L119) | time_de_cave.py | Passadas pela fila antes de desistir NESTA montagem. |
| `ABERTURAS_POR_TRAJETO` | `4` | [blazesbot/bot/ui_do_jogo.py:432](blazesbot/bot/ui_do_jogo.py#L432) | — | Teto de aberturas do painel por TRAJETO. |
| `BUSCAS_ANTES_DE_DESISTIR_DA_LEITURA` | `3` | [blazesbot/bot/ui_do_jogo.py:297](blazesbot/bot/ui_do_jogo.py#L297) | — | Quantas buscas seguidas sem a memória responder antes de desistir dela. Três, e |
| `DIGITACAO_POR_CARACTERE` | `0.01` | [blazesbot/bot/ui_do_jogo.py:261](blazesbot/bot/ui_do_jogo.py#L261) | — | Intervalo entre caracteres. 40 ms davam meio segundo só para digitar |
| `ERROS_NA_REGIAO_ANTES_DE_OLHAR_TUDO` | `3` | [blazesbot/bot/ui_do_jogo.py:522](blazesbot/bot/ui_do_jogo.py#L522) | — | — |
| `ESPERA_CEGA_DO_RESULTADO` | `0.3` | [blazesbot/bot/ui_do_jogo.py:292](blazesbot/bot/ui_do_jogo.py#L292) | — | Quando a leitura de arredores por memória não funciona neste cliente, a lista |
| `ESPERA_DA_ROLAGEM` | `0.08` | [blazesbot/bot/ui_do_jogo.py:490](blazesbot/bot/ui_do_jogo.py#L490) | — | A lista redesenhar depois do clique na seta. Uma volta de laço do cliente, não |
| `ESPERA_DA_TROCA_DE_ABA` | `0.05` | [blazesbot/bot/ui_do_jogo.py:247](blazesbot/bot/ui_do_jogo.py#L247) | — | Assentar depois de clicar na aba NPC. Não é "esperar a aba renderizar": é só dar |
| `ESPERA_DEPOIS_DE_CLICAR_NO_RESULTADO` | `0.15` | [blazesbot/bot/ui_do_jogo.py:337](blazesbot/bot/ui_do_jogo.py#L337) | — | — |
| `ESPERA_DEPOIS_DE_FECHAR` | `0.2` | [blazesbot/bot/ui_do_jogo.py:458](blazesbot/bot/ui_do_jogo.py#L458) | — | — |
| `ESPERA_DEPOIS_DO_LINK` | `0.2` | [blazesbot/bot/ui_do_jogo.py:164](blazesbot/bot/ui_do_jogo.py#L164) | — | Servidor processar o pedido de entrada. Zero na disputa: quem confirma a entrada |
| `FALHAS_ANTES_DE_REDESCOBRIR` | `5` | [blazesbot/bot/ui_do_jogo.py:119](blazesbot/bot/ui_do_jogo.py#L119) | routine.py, ui_service.py, entrada.py, teto_do_dialogo.py | Falhas seguidas na tentativa rápida antes de redescobrir tudo por imagem. |
| `INTERVALO_DO_GUARDA_DE_JANELA` | `3.0` | [blazesbot/bot/ui_do_jogo.py:200](blazesbot/bot/ui_do_jogo.py#L200) | — | CLIQUE ENGOLIDO = JANELA NA FRENTE. E O GUARDA VALE PARA A SAIDA TAMBEM |
| `INTERVALO_ENTRE_USOS_DO_PAINEL` | `2.0` | [blazesbot/bot/ui_do_jogo.py:414](blazesbot/bot/ui_do_jogo.py#L414) | — | CADÊNCIA MÍNIMA ENTRE UM USO DO PAINEL DE ARREDORES E O SEGUINTE |
| `LEITURAS_ANTES_DE_DESISTIR_DE_VER` | `3` | [blazesbot/bot/ui_do_jogo.py:454](blazesbot/bot/ui_do_jogo.py#L454) | — | Fechar o painel. Era 0,6 s. |
| `LEITURAS_PARA_CONSIDERAR_PARADO` | `3` | [blazesbot/bot/ui_do_jogo.py:368](blazesbot/bot/ui_do_jogo.py#L368) | — | Quantas leituras iguais seguidas contam como PARADO. |
| `LIMITE_DA_ESPERA_DO_ANDAR` | `0.4` | [blazesbot/bot/ui_do_jogo.py:336](blazesbot/bot/ui_do_jogo.py#L336) | — | — |
| `LIMITE_DA_ESPERA_DO_FECHAMENTO` | `0.4` | [blazesbot/bot/ui_do_jogo.py:457](blazesbot/bot/ui_do_jogo.py#L457) | — | — |
| `LIMITE_DA_ESPERA_DO_PAINEL` | `0.8` | [blazesbot/bot/ui_do_jogo.py:243](blazesbot/bot/ui_do_jogo.py#L243) | — | O teto nasceu igual à espera fixa que havia antes (1,2 s) -- a mudança trocou um |
| `LIMITE_DA_ESPERA_DO_RESULTADO` | `0.8` | [blazesbot/bot/ui_do_jogo.py:266](blazesbot/bot/ui_do_jogo.py#L266) | — | — |
| `LIMPEZA_DO_CAMPO` | `8` | [blazesbot/bot/ui_do_jogo.py:257](blazesbot/bot/ui_do_jogo.py#L257) | — | Quantos BACKSPACE para limpar o campo. O texto buscado é curto ("Fay", "Skull", |
| `MARGEM_DA_REGIAO_DO_DIALOGO` | `24` | [blazesbot/bot/ui_do_jogo.py:521](blazesbot/bot/ui_do_jogo.py#L521) | — | — |
| `PASSOS_DE_ROLAGEM` | `12` | [blazesbot/bot/ui_do_jogo.py:485](blazesbot/bot/ui_do_jogo.py#L485) | — | Quantas rolagens no máximo antes de aceitar que o link não está na lista. |
| `PASSO_DA_ESPERA_DA_CHEGADA` | `0.25` | [blazesbot/bot/ui_do_jogo.py:438](blazesbot/bot/ui_do_jogo.py#L438) | — | Passo da leitura de posição enquanto se espera a chegada. Ler memória custa |
| `PASSO_DA_ESPERA_DO_ANDAR` | `0.04` | [blazesbot/bot/ui_do_jogo.py:335](blazesbot/bot/ui_do_jogo.py#L335) | — | Depois de clicar no resultado o personagem já saiu andando -- o pathfinding do |
| `PASSO_DA_ESPERA_DO_DIALOGO` | `0.08` | [blazesbot/bot/ui_do_jogo.py:158](blazesbot/bot/ui_do_jogo.py#L158) | — | Diálogo do NPC aparecer. Era 0,30 s fixos, gastos inteiros mesmo quando o |
| `PASSO_DA_ESPERA_DO_FECHAMENTO` | `0.04` | [blazesbot/bot/ui_do_jogo.py:456](blazesbot/bot/ui_do_jogo.py#L456) | — | — |
| `PASSO_DA_ESPERA_DO_PAINEL` | `0.08` | [blazesbot/bot/ui_do_jogo.py:238](blazesbot/bot/ui_do_jogo.py#L238) | — | Passo e teto da espera pelo painel aparecer. Cada volta custa uma captura de |
| `PASSO_DA_ESPERA_DO_RESULTADO` | `0.08` | [blazesbot/bot/ui_do_jogo.py:265](blazesbot/bot/ui_do_jogo.py#L265) | — | De quanto em quanto tempo perguntar à memória se o resultado apareceu, e por |
| `PROXIMIDADE_DO_DESTINO` | `8` | [blazesbot/bot/ui_do_jogo.py:361](blazesbot/bot/ui_do_jogo.py#L361) | — | O AUTO-PATH DO SURROUNDINGS É CONFIRMADO POR COORDENADA |
| `TEMPLATE_DA_SETA_DE_ROLAGEM` | `'dialogo_seta_baixo.png'` | [blazesbot/bot/ui_do_jogo.py:477](blazesbot/bot/ui_do_jogo.py#L477) | — | A seta de rolagem PARA BAIXO do diálogo, achada por template como os links. |
| `TOLERANCIA_DA_POSICAO` | `4` | [blazesbot/bot/ui_do_jogo.py:513](blazesbot/bot/ui_do_jogo.py#L513) | — | NUNCA CLICAR NO LINK SEM O DIÁLOGO ABERTO |
| `SEGUNDOS_ANDANDO_ANTES` | `0.5` | [blazesbot/bot/velocidade.py:46](blazesbot/bot/velocidade.py#L46) | — | Quanto o personagem precisa ter andado antes de valer a pena acionar. |
| `CANCELS_DA_VENDA` | `5` | [blazesbot/bot/venda_pela_memoria.py:51](blazesbot/bot/venda_pela_memoria.py#L51) | — | — |
| `CHAVE_DA_ESTRATEGIA` | `'venda.pela_memoria'` | [blazesbot/bot/venda_pela_memoria.py:44](blazesbot/bot/venda_pela_memoria.py#L44) | loot_do_chao.py, loot_do_boss.py | — |
| `MAXIMO_DE_PASSADAS` | `8` | [blazesbot/bot/venda_pela_memoria.py:62](blazesbot/bot/venda_pela_memoria.py#L62) | — | VENDER ATÉ ESVAZIAR (usuário, 15/11/2026: "é importante que venda todos os |
| `PASSADAS_SEM_PROGRESSO` | `2` | [blazesbot/bot/venda_pela_memoria.py:65](blazesbot/bot/venda_pela_memoria.py#L65) | — | Passadas seguidas sem a grade diminuir antes de desistir (a 1ª pode ser a |
| `PASSO_DA_VENDA_PELA_MEMORIA` | `0.05` | [blazesbot/bot/venda_pela_memoria.py:53](blazesbot/bot/venda_pela_memoria.py#L53) | — | — |
| `TETO_DA_BOLSA_DEPOIS_DA_VENDA` | `2.0` | [blazesbot/bot/venda_pela_memoria.py:52](blazesbot/bot/venda_pela_memoria.py#L52) | — | — |
| `TETO_DA_JANELA_DE_VENDA` | `2.0` | [blazesbot/bot/venda_pela_memoria.py:47](blazesbot/bot/venda_pela_memoria.py#L47) | — | A janela de venda abrir depois do comando, e a bolsa refletir a venda. |
| `TETO_DE_CADA_CANCEL` | `0.4` | [blazesbot/bot/venda_pela_memoria.py:50](blazesbot/bot/venda_pela_memoria.py#L50) | — | Quando o Cancel pega, a janela some em 0,06 s (614 vendas, 19 a 22/12/2026: p99 |
| `CICLOS_DE_VENDA` | `10` | [blazesbot/bot/vendedor.py:169](blazesbot/bot/vendedor.py#L169) | routine.py, vendor.py | Quantos CICLOS COMPLETOS de venda (reposicionar -> abrir diálogo -> vender) |
| `ESPERA_ANTES_DO_SELL` | `0.4` | [blazesbot/bot/vendedor.py:291](blazesbot/bot/vendedor.py#L291) | halo.py | O RESPIRO EM VOLTA DO BOTÃO "SELL" |
| `ESPERA_DEPOIS_DO_SELL` | `0.6` | [blazesbot/bot/vendedor.py:292](blazesbot/bot/vendedor.py#L292) | — | — |
| `ESPERA_DO_TELEPORTE` | `5.0` | [blazesbot/bot/vendedor.py:111](blazesbot/bot/vendedor.py#L111) | indice_de_tempos.py | TETO da espera do teleporte -- não é mais o tempo gasto, é o limite. |
| `ESPERA_ENTRE_CLIQUES_DA_VENDA` | `0.065` | [blazesbot/bot/vendedor.py:225](blazesbot/bot/vendedor.py#L225) | leitura_do_slot.py | Espera entre um clique e o seguinte na grade. Era 200 ms. |
| `ESPERA_ENTRE_TENTATIVAS_DE_RETORNO` | `8.0` | [blazesbot/bot/vendedor.py:147](blazesbot/bot/vendedor.py#L147) | retorno_a_cidade.py | — |
| `LIMIAR_DA_CAIXA_PRECIOSA` | `0.8` | [blazesbot/bot/vendedor.py:179](blazesbot/bot/vendedor.py#L179) | — | Limiar do template do TEXTO da caixa "It's precious item, please confirm!". |
| `LIMIAR_DO_VENDEDOR` | `0.8` | [blazesbot/bot/vendedor.py:98](blazesbot/bot/vendedor.py#L98) | vendor.py, indice_de_tempos.py | Limiar do casamento. Sprite de NPC contra cenário 3D é mais difícil que ícone |
| `LINK_DE_VENDER` | `'link_sell_item.png'` | [blazesbot/bot/vendedor.py:83](blazesbot/bot/vendedor.py#L83) | vendedor.py | O texto "Sell Item" do diálogo de qualquer vendedor (Rich da BC, Apothecary da |
| `PASSO_DA_ABERTURA_DA_VENDA` | `0.1` | [blazesbot/bot/vendedor.py:318](blazesbot/bot/vendedor.py#L318) | vendedor.py | — |
| `PASSO_DA_CONFERENCIA_DA_VENDA` | `0.05` | [blazesbot/bot/vendedor.py:299](blazesbot/bot/vendedor.py#L299) | — | — |
| `PASSO_DA_ESPERA_DO_TELEPORTE` | `0.12` | [blazesbot/bot/vendedor.py:115](blazesbot/bot/vendedor.py#L115) | ui_service.py, entrada.py | Entre leituras. A posição vem da memória e custa microssegundos; o passo é |
| `RAIO_DA_BUSCA_DO_VENDEDOR` | `200` | [blazesbot/bot/vendedor.py:92](blazesbot/bot/vendedor.py#L92) | vendor.py | Onde procurar: um retângulo em volta de onde ele DEVERIA estar. Não é a posição |
| `SALTO_QUE_CONFIRMA` | `200.0` | [blazesbot/bot/vendedor.py:124](blazesbot/bot/vendedor.py#L124) | — | Salto de posição que confirma o teleporte para a cidade. |
| `SEGUNDOS_POR_TENTATIVA_NO_VENDEDOR` | `4` | [blazesbot/bot/vendedor.py:156](blazesbot/bot/vendedor.py#L156) | vendor.py | — |
| `TEMPLATE_VENDEDOR` | `'vendedor.png'` | [blazesbot/bot/vendedor.py:80](blazesbot/bot/vendedor.py#L80) | vendor.py | O RICH É PROCURADO NA TELA, NÃO DECORADO NUMA COORDENADA |
| `TENTATIVAS_DA_PEDRA` | `3` | [blazesbot/bot/vendedor.py:146](blazesbot/bot/vendedor.py#L146) | retorno_a_cidade.py | — |
| `TENTATIVAS_DE_ENCOSTAR_NO_VENDEDOR` | `6` | [blazesbot/bot/vendedor.py:155](blazesbot/bot/vendedor.py#L155) | vendor.py | Orçamento do ajuste fino no ponto do vendedor. Pequeno porque o passo real é |
| `TENTATIVAS_DO_TOKEN` | `4` | [blazesbot/bot/vendedor.py:145](blazesbot/bot/vendedor.py#L145) | retorno_a_cidade.py | CHEGAR A STONE CITY -- números do usuário (18/08/2026) |
| `TENTATIVAS_NO_OK` | `3` | [blazesbot/bot/vendedor.py:174](blazesbot/bot/vendedor.py#L174) | — | Quantas vezes reclicar o Ok da caixa "It's precious item" antes de desistir. |
| `TENTATIVAS_NO_SELL` | `3` | [blazesbot/bot/vendedor.py:298](blazesbot/bot/vendedor.py#L298) | — | O Sell é CONFERIDO pela bolsa e reclicado quando não vende: 7 das 129 vendas |
| `TETO_DA_ABERTURA_DA_VENDA` | `1.5` | [blazesbot/bot/vendedor.py:317](blazesbot/bot/vendedor.py#L317) | vendedor.py | Espera da âncora pós-link (TETO: cauda medida 0,95 s no Bob + folga; PASSO). |
| `TOLERANCIA_DA_CAMINHADA_ATE_O_VENDEDOR` | `2` | [blazesbot/bot/vendedor.py:151](blazesbot/bot/vendedor.py#L151) | vendor.py | Folga da CAMINHADA até o vendedor. O painel de arredores caminha até perto e |
| `CADENCIA_DO_VIGIA_DO_ESPREMIDO` | `60.0` | [blazesbot/bot/watchdog.py:91](blazesbot/bot/watchdog.py#L91) | — | — |
| `ESPERA_PELA_MORTE` | `2.0` | [blazesbot/bot/watchdog.py:352](blazesbot/bot/watchdog.py#L352) | — | Quanto tempo esperar o Windows realmente derrubar o processo depois do |
| `FAIXA_DE_BAIXO` | `90` | [blazesbot/bot/watchdog.py:95](blazesbot/bot/watchdog.py#L95) | — | — |
| `LINHAS_A_MAIS_OU_A_MENOS` | `3` | [blazesbot/bot/watchdog.py:94](blazesbot/bot/watchdog.py#L94) | — | — |
| `MARGEM_DO_ESPREMIDO` | `0.05` | [blazesbot/bot/watchdog.py:92](blazesbot/bot/watchdog.py#L92) | — | — |
| `MOLDE_DA_BARRA` | `'state_in_world_bar.png'` | [blazesbot/bot/watchdog.py:90](blazesbot/bot/watchdog.py#L90) | — | VIGIA DO ESPREMIDO (13/10/2026) -- SÓ LOGA, não decide nada. O jogo só |
| `PASSO_DA_CONFIRMACAO_DA_MORTE` | `0.05` | [blazesbot/bot/watchdog.py:356](blazesbot/bot/watchdog.py#L356) | — | Passo entre as conferências de "já morreu?". Fatia curta porque a resposta |
| `RAIO_DA_BUSCA_DO_AVISO` | `120` | [blazesbot/bot/watchdog.py:78](blazesbot/bot/watchdog.py#L78) | — | Meio-lado da janela de busca, em volta de `coords.aviso_de_conexao`. A caixa |
| `RECONNECT_TEMPLATE` | `'state_conn_prefix.png'` | [blazesbot/bot/watchdog.py:41](blazesbot/bot/watchdog.py#L41) | coords.py | Template do aviso "Connection interrupted[, please open client again]". |
| `RECONNECT_THRESHOLD` | `0.92` | [blazesbot/bot/watchdog.py:73](blazesbot/bot/watchdog.py#L73) | sentinela.py | POR QUE A BUSCA É PRESA À CAIXA, E NÃO NA TELA INTEIRA |
| `SCORE_MINIMO_DA_BARRA` | `0.8` | [blazesbot/bot/watchdog.py:93](blazesbot/bot/watchdog.py#L93) | — | — |
| `VISUAL_CHECK_SECONDS` | `10.0` | [blazesbot/bot/watchdog.py:81](blazesbot/bot/watchdog.py#L81) | executor.py, context.py, supervisor.py, target_hybrid.py | Este virou o sinal principal de queda, então roda numa cadência curta. |
| `SEGUNDOS_DE_ZERO` | `1.0` | [blazesbot/bot/zero_na_tela.py:27](blazesbot/bot/zero_na_tela.py#L27) | — | TETO: quanto tempo a barra fica em 0,0% com a memória muda antes de valer. |
| `VAO_MAXIMO_ENTRE_LEITURAS` | `0.5` | [blazesbot/bot/zero_na_tela.py:31](blazesbot/bot/zero_na_tela.py#L31) | — | Leituras mais espaçadas que isto (a cadência é 0,15 s) querem dizer que a |
| `CLIQUES_ATE_O_BATENTE` | `5` | [blazesbot/bot/zoom_do_minimapa.py:49](blazesbot/bot/zoom_do_minimapa.py#L49) | — | ZOOM DO MINIMAPA -- cinco níveis, o padrão no meio. |
| `CLIQUES_DO_BATENTE_ATE_O_PADRAO` | `2` | [blazesbot/bot/zoom_do_minimapa.py:50](blazesbot/bot/zoom_do_minimapa.py#L50) | — | — |
| `ENTRE_CLIQUES_DE_ZOOM` | `0.025` | [blazesbot/bot/zoom_do_minimapa.py:51](blazesbot/bot/zoom_do_minimapa.py#L51) | — | — |
| `VALIDADE_DO_RESET` | `600.0` | [blazesbot/bot/zoom_do_minimapa.py:55](blazesbot/bot/zoom_do_minimapa.py#L55) | — | VALIDADE do último reset, por janela (usuário, 02/11/2026: *"se mudou faz pouco |
| `CAVE_BC` | `'bc'` | [blazesbot/config.py:947](blazesbot/config.py#L947) | routine.py, ui_service.py, supervisor.py, cave_ids.py, importar_dados_wbot.py | COMO CADA CAVE SE CHAMA no código. Existe para "qual cave está rodando" ser |
| `CAVE_HH` | `'hh'` | [blazesbot/config.py:948](blazesbot/config.py#L948) | entrada.py, routine.py, supervisor.py, cave_ids.py, importar_dados_wbot.py | — |
| `CAVE_PCP` | `'pcp'` | [blazesbot/config.py:949](blazesbot/config.py#L949) | entrada.py, supervisor.py, cave_ids.py, importar_dados_wbot.py | — |
| `CLIQUES_DA_VENDA` | `90` | [blazesbot/config.py:829](blazesbot/config.py#L829) | vendedor.py | TOTAL DE CLIQUES DA VENDA, igual em todas as caves e sem configuração (usuário, |
| `CLIQUES_POR_PASSADA` | `24` | [blazesbot/config.py:822](blazesbot/config.py#L822) | vendedor.py | Limite do jogo: a janela mostra 24 itens e só dá para marcar 24 por venda. |
| `CONFIG_VERSION` | `4` | [blazesbot/config.py:42](blazesbot/config.py#L42) | — | Versão 4: o caminho da cave saiu do arquivo e passou a viver em |
| `CURA_PARAR_PCT_PADRAO` | `90` | [blazesbot/config.py:581](blazesbot/config.py#L581) | — | — |
| `CURA_PEDIR_PCT_PADRAO` | `30` | [blazesbot/config.py:580](blazesbot/config.py#L580) | — | Padrões das duas barras de cura do time. Pedido do usuário em 28/08/2026: |
| `DEFAULT_MOUNT_SPEED` | `90` | [blazesbot/config.py:57](blazesbot/config.py#L57) | — | — |
| `GUARDAS_DO_COVIL` | `4` | [blazesbot/config.py:885](blazesbot/config.py#L885) | — | Quantos mobs de guarda esperam na entrada do covil do boss. Contados no jogo. |
| `LIMITE_DO_NOME_DO_GRUPO` | `40` | [blazesbot/config.py:456](blazesbot/config.py#L456) | indice_de_tempos.py, web_app.py | Teto do nome de um grupo de contas (`Account.grupo`). |
| `MAXIMO_DE_MORTES_PARA_PARAR` | `5` | [blazesbot/config.py:587](blazesbot/config.py#L587) | — | — |
| `MAXIMO_DE_SEGUIDORES_DO_TIME` | `4` | [blazesbot/config.py:508](blazesbot/config.py#L508) | — | Quantas contas o líder arrasta junto. Pedido do usuário em 27/08/2026: |
| `MAXIMO_DO_RAIO_DO_PERIMETRO` | `50` | [blazesbot/config.py:616](blazesbot/config.py#L616) | — | — |
| `MAXIMO_DO_TIME` | `5` | [blazesbot/config.py:600](blazesbot/config.py#L600) | — | Teto do "atacar com N juntos" (26/11/2026): o time do jogo tem até 5 (tim-07). |
| `MINIMO_DELAY_MS` | `100` | [blazesbot/config.py:434](blazesbot/config.py#L434) | — | Espera mínima de QUALQUER campo de tempo do APP, em milissegundos. |
| `MINIMO_DO_RAIO_DO_PERIMETRO` | `2` | [blazesbot/config.py:615](blazesbot/config.py#L615) | — | A LONJURA do APP (25/11/2026, usuário): o raio do perímetro, que cada spot pede |
| `MORTES_PARA_PARAR_PADRAO` | `3` | [blazesbot/config.py:586](blazesbot/config.py#L586) | — | "Parar após N mortes" (16/10/2026, usuário): de 1 a 5, padrão 3. Quem lê |
| `NOME_DOS_GUARDAS` | `'Gun Witch'` | [blazesbot/config.py:905](blazesbot/config.py#L905) | combat.py, routine.py | Como os quatro guardas se chamam no jogo. Lido no quadro do alvo, no print do |
| `PASSOS_DO_APP` | `20` | [blazesbot/config.py:415](blazesbot/config.py#L415) | web_aba_app.py, web_app.py, web_macro.py | Linhas oferecidas na aba APP. Dezesseis cobre com folga a macro mais longa que |
| `PET_FEED_MINUTES` | `50` | [blazesbot/config.py:266](blazesbot/config.py#L266) | web_app.py | Cada comida de pet dá 5 de felicidade, o máximo é 100, e o pet perde 1 a cada |
| `PET_FEED_MINUTOS_MAX` | `60` | [blazesbot/config.py:276](blazesbot/config.py#L276) | — | — |
| `PET_FEED_MINUTOS_MIN` | `40` | [blazesbot/config.py:275](blazesbot/config.py#L275) | — | FAIXA FECHADA DO INTERVALO DE COMIDA (26/08/2026, decisão do usuário). |
| `SPEED_DURACAO_SEGUNDOS` | `30` | [blazesbot/config.py:881](blazesbot/config.py#L881) | velocidade.py | Skill de velocidade da montaria, valores do jogo. Ficam aqui e não na |
| `LINHAS_SEM_TIRAR_VIDA` | `6` | [blazesbot/core/alvo_que_reseta.py:56](blazesbot/core/alvo_que_reseta.py#L56) | — | Número do usuário (19/10/2026): *"no máximo 6 skills"*. |
| `TABS_DEPOIS_DO_F1` | `2` | [blazesbot/core/alvo_que_reseta.py:136](blazesbot/core/alvo_que_reseta.py#L136) | — | QUANTOS TABs DEPOIS DO F1 para sair do alvo travado. O gesto é do usuário |
| `DISTANCIA_MAXIMA_DO_CHUTE` | `400` | [blazesbot/core/aprendiz_de_rotas.py:54](blazesbot/core/aprendiz_de_rotas.py#L54) | — | Chute só de calibração PERTO do destino (o mesmo mapa, quase certamente) e com |
| `GRAVAR_LUGARES_A_CADA` | `60.0` | [blazesbot/core/aprendiz_de_rotas.py:62](blazesbot/core/aprendiz_de_rotas.py#L62) | — | — |
| `MAXIMO_DE_CALIBRACOES` | `50` | [blazesbot/core/aprendiz_de_rotas.py:50](blazesbot/core/aprendiz_de_rotas.py#L50) | — | — |
| `MESMA_COORDENADA` | `3` | [blazesbot/core/aprendiz_de_rotas.py:58](blazesbot/core/aprendiz_de_rotas.py#L58) | retorno_ao_spot.py | A MESMA placa (ou o mesmo spot) entre aberturas do mapa. Medido 21/10/2026: a |
| `PASSO_DO_OBSERVADOR` | `0.5` | [blazesbot/core/aprendiz_de_rotas.py:61](blazesbot/core/aprendiz_de_rotas.py#L61) | — | O observador: de quanto em quanto tempo lê (montado anda ~11 u/s: 0,5 s dá a |
| `SALTO_MAXIMO_ANDANDO` | `100` | [blazesbot/core/aprendiz_de_rotas.py:68](blazesbot/core/aprendiz_de_rotas.py#L68) | — | Ligação que o BOT pode usar: andando (até ~6 u por leitura) ou cruzando placa |
| `ARQUIVO_DA_VERSAO` | `'versao.txt'` | [blazesbot/core/atualizador.py:60](blazesbot/core/atualizador.py#L60) | empacotar.py, publicar.py | — |
| `NOME` | `'BlazesBot'` | [blazesbot/core/atualizador.py:59](blazesbot/core/atualizador.py#L59) | aceitador_de_convite.py, alvo_parado.py, afericao_do_aliado.py, deletador.py, combat.py, localizacao.py, routine.py, combate.py, routine.py, viagem.py, deletador.py, dialogo_pela_memoria.py, ding_yin.py, bosses.py, mapa_hh.py, mob_ocioso.py, ponto_do_boss.py, routine.py, routine.py, login.py, login_lista.py, login_states.py, mira_por_nome.py, nomes_do_lixo.py, routine.py, retorno_a_cidade.py, rotina_de_cave.py, time_do_app.py, calibracao.py, cronometro.py, entidades.py, historico.py, indice_de_tempos.py, injecao_de_texto.py, inputs.py, janelas_da_ui.py, log_limitado.py, lugares.py, memory.py, mortes.py, petbug.py, pocas_do_chao.py, recarga_ao_vivo.py, recarga_classificador.py, registro_de_mortes.py, stone_city.py, target_hybrid.py, templates.py, achar_happy_do_pet.py, empacotar.py, importar_dados_wbot.py, publicar.py, relatorio_da_rota.py, sincronizar_nomes_do_lixo.py, vigiar_combate.py, vigiar_local.py, web_lixo.py | — |
| `REPOSITORIO` | `'brunodgb/BlazesBot-releases'` | [blazesbot/core/atualizador.py:58](blazesbot/core/atualizador.py#L58) | publicar.py | — |
| `TETO_DA_API` | `10` | [blazesbot/core/atualizador.py:63](blazesbot/core/atualizador.py#L63) | — | TETO da conversa com a API e do download. A API responde em menos de 1 s; o |
| `TETO_DO_DOWNLOAD` | `300` | [blazesbot/core/atualizador.py:64](blazesbot/core/atualizador.py#L64) | — | — |
| `MAXIMO_DE_USOS` | `30` | [blazesbot/core/bolsa_pela_memoria.py:224](blazesbot/core/bolsa_pela_memoria.py#L224) | — | Freio do laço: mais que isto numa chamada é leitura errada, não bolsa cheia. |
| `PASSO_DO_ITEM_SUMIR` | `0.05` | [blazesbot/core/bolsa_pela_memoria.py:220](blazesbot/core/bolsa_pela_memoria.py#L220) | raridade_do_item.py | — |
| `REENVIO_DO_USO` | `0.5` | [blazesbot/core/bolsa_pela_memoria.py:219](blazesbot/core/bolsa_pela_memoria.py#L219) | — | De quanto em quanto o `Use` sai de novo enquanto o item continua na bolsa. |
| `TETO_DA_RECARGA_DO_ITEM` | `1.5` | [blazesbot/core/bolsa_pela_memoria.py:222](blazesbot/core/bolsa_pela_memoria.py#L222) | — | Quanto se espera a recarga do item zerar antes do uso (a global é ~1 s). |
| `TETO_DO_ITEM_SUMIR` | `3.0` | [blazesbot/core/bolsa_pela_memoria.py:217](blazesbot/core/bolsa_pela_memoria.py#L217) | raridade_do_item.py | Quanto se espera o item usado sumir da bolsa. Teto, não espera fixa: sai no |
| `VAGAS_PARA_VENDER` | `5` | [blazesbot/core/bolsa_pela_memoria.py:106](blazesbot/core/bolsa_pela_memoria.py#L106) | — | Casas livres com que a BC e a HH vão vender antes da meta de runs (usuário, |
| `ESPERA_PELO_JACKSTRAW` | `2.0` | [blazesbot/core/caixas_do_reviver.py:51](blazesbot/core/caixas_do_reviver.py#L51) | — | TETO da espera pelo Jackstraw DEPOIS DA CONTAGEM, quando o "Ok" comum já está |
| `FOLGA_DO_CANCEL` | `3` | [blazesbot/core/caixas_do_reviver.py:82](blazesbot/core/caixas_do_reviver.py#L82) | — | Folga na procura do "Cancel" em volta de onde ele tem de estar. |
| `LIMIAR_DO_CONVITE` | `0.9` | [blazesbot/core/caixas_do_reviver.py:69](blazesbot/core/caixas_do_reviver.py#L69) | — | Limiar do casamento do convite. Mais exigente que o limiar geral de telas |
| `PASSO_PELO_JACKSTRAW` | `0.3` | [blazesbot/core/caixas_do_reviver.py:56](blazesbot/core/caixas_do_reviver.py#L56) | — | Passo entre duas perguntas pela caixa do Jackstraw. O mesmo do ciclo da morte |
| `AMOSTRAS_ENTRE_GRAVACOES` | `40` | [blazesbot/core/calibracao.py:167](blazesbot/core/calibracao.py#L167) | combate.py | De quantas em quantas amostras o placar vai para o disco. |
| `AMOSTRAS_PARA_GABARITAR` | `50` | [blazesbot/core/calibracao.py:102](blazesbot/core/calibracao.py#L102) | — | Para um candidato ser declarado `gabaritou`. |
| `AMOSTRAS_PARA_REPROVAR` | `100` | [blazesbot/core/calibracao.py:109](blazesbot/core/calibracao.py#L109) | — | Para um candidato ser declarado `reprovado` e PARAR de ser amostrado. Não é |
| `DISCRIMINANTES_PARA_GABARITAR` | `20` | [blazesbot/core/calibracao.py:103](blazesbot/core/calibracao.py#L103) | — | — |
| `MUDANCA_MINIMA_PARA_FILTRAR` | `5.0` | [blazesbot/core/calibracao.py:754](blazesbot/core/calibracao.py#L754) | — | Quanto a vida da tela precisa ter mudado (em pontos percentuais) para a |
| `PASSADAS_PARA_PROMOVER` | `3` | [blazesbot/core/calibracao.py:750](blazesbot/core/calibracao.py#L750) | — | Quantas passadas com vida DIFERENTE antes de promover. Uma passada só elimina |
| `PISO_DE_PONTEIRO` | `65536` | [blazesbot/core/calibracao.py:1013](blazesbot/core/calibracao.py#L1013) | — | Piso para um valor parecer ponteiro de entidade. Abaixo disto é zero, flag ou |
| `RUNS_PARA_GABARITAR` | `10` | [blazesbot/core/calibracao.py:104](blazesbot/core/calibracao.py#L104) | — | — |
| `SOBREVIVENTES_PARA_PROMOVER` | `8` | [blazesbot/core/calibracao.py:745](blazesbot/core/calibracao.py#L745) | — | Quantos sobreviventes bastam para promover a candidatos de verdade. Acima |
| `TAXA_DE_ERRO_PARA_REPROVAR` | `0.2` | [blazesbot/core/calibracao.py:110](blazesbot/core/calibracao.py#L110) | — | — |
| `TENTATIVAS_SEM_LEITURA_PARA_DESISTIR` | `30` | [blazesbot/core/calibracao.py:159](blazesbot/core/calibracao.py#L159) | — | `sem_resposta`: QUEM NUNCA RESPONDE TAMBÉM TEM DE SAIR DE CENA |
| `TOLERANCIA_DO_HP` | `3.0` | [blazesbot/core/calibracao.py:95](blazesbot/core/calibracao.py#L95) | — | OS CRITÉRIOS |
| `APP_DISPOSITIVO` | `176240` | [blazesbot/core/captura_pelo_jogo.py:33](blazesbot/core/captura_pelo_jogo.py#L33) | — | — |
| `APP_RVA` | `15460976` | [blazesbot/core/captura_pelo_jogo.py:31](blazesbot/core/captura_pelo_jogo.py#L31) | — | client.exe + RVA: ponteiro do objeto do jogo. A vtable confere a versão do cliente. |
| `APP_VTABLE_RVA` | `11688188` | [blazesbot/core/captura_pelo_jogo.py:32](blazesbot/core/captura_pelo_jogo.py#L32) | — | — |
| `CADENCIA_DO_REGISTRO` | `60.0` | [blazesbot/core/captura_pelo_jogo.py:40](blazesbot/core/captura_pelo_jogo.py#L40) | — | — |
| `TETO_DA_FOTO_VELHA` | `6.0` | [blazesbot/core/captura_pelo_jogo.py:36](blazesbot/core/captura_pelo_jogo.py#L36) | — | Ao acender, a janela ainda mostra a foto velha por até ~4 s (medido, 11 janelas). |
| `TETO_DA_TRAVA_DA_FOTO` | `0.3` | [blazesbot/core/captura_pelo_jogo.py:39](blazesbot/core/captura_pelo_jogo.py#L39) | — | O vigia de queda fotografa DENTRO da espera do gate, na mesma thread: sem prazo |
| `ESPERA_APOS_PEGAR` | `4.0` | [blazesbot/core/catador.py:153](blazesbot/core/catador.py#L153) | — | Espera entre o clique no botão e a próxima conferência. NÚMERO DO USUÁRIO. |
| `ESPERA_ENTRE_CLIQUES` | `0.1` | [blazesbot/core/catador.py:137](blazesbot/core/catador.py#L137) | — | Espera entre dois cliques direitos. Também do T-R0XX. Não é tempo de abrir a |
| `LIMIAR_DO_PICK_UP_ALL` | `0.85` | [blazesbot/core/catador.py:111](blazesbot/core/catador.py#L111) | — | 0.85 e não 0.90: é um botão de UI com texto, e o fundo atrás dele muda com a |
| `MOTIVO_INTERROMPIDO` | `'interrompido antes de terminar os cliques'` | [blazesbot/core/catador.py:167](blazesbot/core/catador.py#L167) | loot_do_boss.py | — |
| `TEMPLATE_PICK_UP_ALL` | `'btn_pick_up_all.png'` | [blazesbot/core/catador.py:106](blazesbot/core/catador.py#L106) | routine.py | O BOTÃO "PICK UP ALL" -- DEPENDÊNCIA CRUZADA (promovido em 30/09/2026) |
| `TETO_DE_CLIQUES` | `10` | [blazesbot/core/catador.py:165](blazesbot/core/catador.py#L165) | — | Teto de cliques no botão. REDE DE SEGURANÇA, não estratégia -- mesmo papel do |
| `CAVE_BC` | `8` | [blazesbot/core/cave_ids.py:22](blazesbot/core/cave_ids.py#L22) | routine.py, ui_service.py, supervisor.py, config.py, importar_dados_wbot.py | — |
| `CAVE_CWC` | `18` | [blazesbot/core/cave_ids.py:26](blazesbot/core/cave_ids.py#L26) | routine.py, viagem.py, supervisor.py, config.py, importar_dados_wbot.py | Caves conhecidas do FaustoBot, ainda não implementadas aqui. |
| `CAVE_HH` | `3` | [blazesbot/core/cave_ids.py:21](blazesbot/core/cave_ids.py#L21) | entrada.py, routine.py, supervisor.py, config.py, importar_dados_wbot.py | Caves já implementadas no BlazesBot via ClientGate. |
| `CAVE_LW` | `10` | [blazesbot/core/cave_ids.py:28](blazesbot/core/cave_ids.py#L28) | conversa.py, importar_dados_wbot.py | — |
| `CAVE_PCP` | `45` | [blazesbot/core/cave_ids.py:23](blazesbot/core/cave_ids.py#L23) | entrada.py, supervisor.py, config.py, importar_dados_wbot.py | — |
| `CAVE_SSC` | `15` | [blazesbot/core/cave_ids.py:27](blazesbot/core/cave_ids.py#L27) | conversa.py, importar_dados_wbot.py | — |
| `MAPA_DA_HH_E_DO_LW` | `'Black Wind Camp Dungeon'` | [blazesbot/core/cave_ids.py:37](blazesbot/core/cave_ids.py#L37) | mapa_hh.py, andador.py | O LW e a HH usam o MESMO MAPA (medido 26/11/2026, `docs/REGRAS-DO-JOGO.md`): |
| `QUEST_DO_LW` | `2790` | [blazesbot/core/cave_ids.py:31](blazesbot/core/cave_ids.py#L31) | entrada.py, andador.py | A quest do LW (Mystic Believer). A HH a consulta para não se confundir com o LW. |
| `CELULA` | `2` | [blazesbot/core/censo_de_mobs.py:56](blazesbot/core/censo_de_mobs.py#L56) | desvio_de_mobs.py | O CHÃO ANDADO (07/11/2026): onde a conta pisou, em células de `CELULA` u, com |
| `GRAVAR_A_CADA` | `120.0` | [blazesbot/core/censo_de_mobs.py:45](blazesbot/core/censo_de_mobs.py#L45) | — | — |
| `LONGE_DE_MIM` | `8.0` | [blazesbot/core/censo_de_mobs.py:52](blazesbot/core/censo_de_mobs.py#L52) | — | Só a ANDANÇA LIVRE conta: mob ferido ou colado em mim está lutando/perseguindo |
| `MESMO_NASCIMENTO` | `2.0` | [blazesbot/core/censo_de_mobs.py:49](blazesbot/core/censo_de_mobs.py#L49) | — | Ids de mesmo nome com centros a até isto são O MESMO mob renascido. Medido em |
| `PASSO_DO_CENSO` | `5.0` | [blazesbot/core/censo_de_mobs.py:44](blazesbot/core/censo_de_mobs.py#L44) | — | — |
| `PASSO_DA_CHAMADA` | `0.01` | [blazesbot/core/client_gate.py:83](blazesbot/core/client_gate.py#L83) | — | — |
| `PASSO_FINO_DA_CHAMADA` | `0.001` | [blazesbot/core/client_gate.py:87](blazesbot/core/client_gate.py#L87) | — | — |
| `QUADROS_PARA_LIBERAR` | `2` | [blazesbot/core/client_gate.py:93](blazesbot/core/client_gate.py#L93) | — | remove(): quadros que o jogo tem de rodar, já sem o desvio, antes de o bloco |
| `TETO_DA_CHAMADA` | `2.0` | [blazesbot/core/client_gate.py:82](blazesbot/core/client_gate.py#L82) | — | — |
| `TETO_DA_ESPERA_FINA` | `0.05` | [blazesbot/core/client_gate.py:86](blazesbot/core/client_gate.py#L86) | — | A espera fina do começo da chamada: 3 quadros a 62 quadros/s cobrem o caso |
| `TETO_DO_SLOT` | `0.5` | [blazesbot/core/client_gate.py:81](blazesbot/core/client_gate.py#L81) | — | Tempos da chamada (os do ClientGate.cs: 50 x 10 ms e 200 x 10 ms). Lidos do |
| `TETO_PARA_LIBERAR` | `1.0` | [blazesbot/core/client_gate.py:94](blazesbot/core/client_gate.py#L94) | — | — |
| `VALIDADE_DA_FALHA_DE_INSTALACAO` | `10.0` | [blazesbot/core/client_gate.py:90](blazesbot/core/client_gate.py#L90) | — | Instalação que falhou não é repetida a cada pedido: custa uma leitura da |
| `ATRIBUTO_PICK_MODE` | `1` | [blazesbot/core/client_gate_commands.py:359](blazesbot/core/client_gate_commands.py#L359) | — | — |
| `EVPARAM_INT` | `105` | [blazesbot/core/client_gate_commands.py:360](blazesbot/core/client_gate_commands.py#L360) | — | — |
| `LUA_ERRSYNTAX` | `3` | [blazesbot/core/client_gate_commands.py:27](blazesbot/core/client_gate_commands.py#L27) | — | — |
| `LUA_FORA_DO_JOGO` | `4294967295` | [blazesbot/core/client_gate_commands.py:26](blazesbot/core/client_gate_commands.py#L26) | — | — |
| `STILL_ACTIVE` | `259` | [blazesbot/core/client_gate_memory.py:46](blazesbot/core/client_gate_memory.py#L46) | — | — |
| `TETO_DA_TRAVA` | `6.0` | [blazesbot/core/client_gate_memory.py:51](blazesbot/core/client_gate_memory.py#L51) | — | Teto da espera pela trava entre processos. Tem de cobrir o pior comando de |
| `ARGC_OFF` | `284` | [blazesbot/core/client_gate_patterns.py:32](blazesbot/core/client_gate_patterns.py#L32) | client_gate.py, client_gate_stub.py | — |
| `ARGS_OFF` | `352` | [blazesbot/core/client_gate_patterns.py:41](blazesbot/core/client_gate_patterns.py#L41) | client_gate.py, client_gate_stub.py | — |
| `BLOCK_SIZE` | `4096` | [blazesbot/core/client_gate_patterns.py:19](blazesbot/core/client_gate_patterns.py#L19) | captura_pelo_jogo.py, client_gate.py, client_gate_memory.py | — |
| `CHUNK_NAME_OFF` | `496` | [blazesbot/core/client_gate_patterns.py:43](blazesbot/core/client_gate_patterns.py#L43) | client_gate_commands.py | — |
| `FUNC_OFF` | `272` | [blazesbot/core/client_gate_patterns.py:29](blazesbot/core/client_gate_patterns.py#L29) | client_gate.py, client_gate_stub.py | — |
| `LOCAL_USER_OFF` | `336` | [blazesbot/core/client_gate_patterns.py:40](blazesbot/core/client_gate_patterns.py#L40) | client_gate_stub.py | — |
| `LUA_ERROR_OFF` | `3584` | [blazesbot/core/client_gate_patterns.py:46](blazesbot/core/client_gate_patterns.py#L46) | client_gate_commands.py, client_gate_stub.py | — |
| `LUA_LEN_OFF` | `328` | [blazesbot/core/client_gate_patterns.py:38](blazesbot/core/client_gate_patterns.py#L38) | client_gate.py, client_gate_stub.py | — |
| `LUA_NAME_OFF` | `332` | [blazesbot/core/client_gate_patterns.py:39](blazesbot/core/client_gate_patterns.py#L39) | client_gate_stub.py | — |
| `LUA_STATE_OFF` | `320` | [blazesbot/core/client_gate_patterns.py:36](blazesbot/core/client_gate_patterns.py#L36) | client_gate.py, client_gate_stub.py | — |
| `LUA_TEXT_OFF` | `324` | [blazesbot/core/client_gate_patterns.py:37](blazesbot/core/client_gate_patterns.py#L37) | client_gate_stub.py | — |
| `MARKER_OFF` | `256` | [blazesbot/core/client_gate_patterns.py:27](blazesbot/core/client_gate_patterns.py#L27) | client_gate.py, client_gate_memory.py, client_gate_stub.py | Layout do bloco alocado no processo do cliente (igual ao ClientGate.cs do |
| `MAX_ARGS` | `8` | [blazesbot/core/client_gate_patterns.py:23](blazesbot/core/client_gate_patterns.py#L23) | client_gate.py | — |
| `MODE_OFF` | `312` | [blazesbot/core/client_gate_patterns.py:35](blazesbot/core/client_gate_patterns.py#L35) | client_gate.py, client_gate_stub.py | — |
| `ORFAO_OFF` | `4080` | [blazesbot/core/client_gate_patterns.py:51](blazesbot/core/client_gate_patterns.py#L51) | client_gate.py | Só nosso (o C# não usa esta faixa): endereço do bloco ANTIGO que este bloco |
| `ORIGINAL_OFF` | `264` | [blazesbot/core/client_gate_patterns.py:28](blazesbot/core/client_gate_patterns.py#L28) | client_gate.py | — |
| `PCALL_OFF` | `308` | [blazesbot/core/client_gate_patterns.py:34](blazesbot/core/client_gate_patterns.py#L34) | client_gate.py, client_gate_stub.py | — |
| `RESULT_OFF` | `280` | [blazesbot/core/client_gate_patterns.py:31](blazesbot/core/client_gate_patterns.py#L31) | client_gate.py, client_gate_stub.py | — |
| `RTTI_TEAM_CLIENT` | `'.?AVCSsjxTeamClient@@'` | [blazesbot/core/client_gate_patterns.py:144](blazesbot/core/client_gate_patterns.py#L144) | — | — |
| `RTTI_TEAM_REMIND` | `'.?AV?$CStorageCallBack@VCGameSystemTeamClt@@$1?OnRemindTeamByInvite@1@QAEXAAV?$CValueList@VCValueStdErr@aide@@@aide@@@Z@aide@@'` | [blazesbot/core/client_gate_patterns.py:145](blazesbot/core/client_gate_patterns.py#L145) | — | — |
| `SCRATCH_OFF` | `384` | [blazesbot/core/client_gate_patterns.py:42](blazesbot/core/client_gate_patterns.py#L42) | client_gate_commands.py | — |
| `SEND0_ANTES_DO_SEND_EVENT` | `32` | [blazesbot/core/client_gate_patterns.py:143](blazesbot/core/client_gate_patterns.py#L143) | — | — |
| `STATUS_OFF` | `304` | [blazesbot/core/client_gate_patterns.py:33](blazesbot/core/client_gate_patterns.py#L33) | client_gate.py, client_gate_stub.py | — |
| `TEXT_OFF` | `512` | [blazesbot/core/client_gate_patterns.py:45](blazesbot/core/client_gate_patterns.py#L45) | client_gate_commands.py | — |
| `THIS_OFF` | `276` | [blazesbot/core/client_gate_patterns.py:30](blazesbot/core/client_gate_patterns.py#L30) | client_gate.py, client_gate_stub.py | — |
| `ERROR_NO_MORE_FILES` | `18` | [blazesbot/core/clientes_abertos.py:26](blazesbot/core/clientes_abertos.py#L26) | — | — |
| `NOME_DO_CLIENTE` | `'client.exe'` | [blazesbot/core/clientes_abertos.py:28](blazesbot/core/clientes_abertos.py#L28) | — | — |
| `RAIO_DO_PERIMETRO` | `14` | [blazesbot/core/coleira_do_ponto.py:82](blazesbot/core/coleira_do_ponto.py#L82) | executor.py, config.py | O PERÍMETRO -- a QUARTA versão da coleira, e a primeira que anda de volta |
| `CADENCIA_DOS_LOTES` | `1.0` | [blazesbot/core/coleta_de_pets.py:121](blazesbot/core/coleta_de_pets.py#L121) | — | CADÊNCIA, não espera: espalha as destruições (o jogo apaga 3-5 s depois do |
| `GANCHO_DO_QUADRO` | `11754944` | [blazesbot/core/coleta_de_pets.py:86](blazesbot/core/coleta_de_pets.py#L86) | — | — |
| `HP_DE_PET` | `243` | [blazesbot/core/coleta_de_pets.py:97](blazesbot/core/coleta_de_pets.py#L97) | — | — |
| `LOOKUP_ENTIDADE` | `4707424` | [blazesbot/core/coleta_de_pets.py:88](blazesbot/core/coleta_de_pets.py#L88) | — | — |
| `LOTE` | `150` | [blazesbot/core/coleta_de_pets.py:118](blazesbot/core/coleta_de_pets.py#L118) | — | --- a limpeza ---------------------------------------------------------------- |
| `PASSO_DA_PERGUNTA` | `0.05` | [blazesbot/core/coleta_de_pets.py:125](blazesbot/core/coleta_de_pets.py#L125) | cura.py | — |
| `P_CENA` | `18086932` | [blazesbot/core/coleta_de_pets.py:91](blazesbot/core/coleta_de_pets.py#L91) | — | — |
| `P_GERENTE` | `18107372` | [blazesbot/core/coleta_de_pets.py:90](blazesbot/core/coleta_de_pets.py#L90) | — | — |
| `REMOVE_ENTIDADE` | `10289200` | [blazesbot/core/coleta_de_pets.py:89](blazesbot/core/coleta_de_pets.py#L89) | — | — |
| `SITIO_DONO_SAI` | `10289375` | [blazesbot/core/coleta_de_pets.py:84](blazesbot/core/coleta_de_pets.py#L84) | — | — |
| `SITIO_DONO_SAI_ID` | `10289407` | [blazesbot/core/coleta_de_pets.py:85](blazesbot/core/coleta_de_pets.py#L85) | — | — |
| `SITIO_GUARDAR` | `10287627` | [blazesbot/core/coleta_de_pets.py:81](blazesbot/core/coleta_de_pets.py#L81) | — | --- endereços do client.exe (sem ASLR) --------------------------- |
| `SITIO_PET_SAI` | `10287857` | [blazesbot/core/coleta_de_pets.py:82](blazesbot/core/coleta_de_pets.py#L82) | — | — |
| `SITIO_PET_SAI_ID` | `10287882` | [blazesbot/core/coleta_de_pets.py:83](blazesbot/core/coleta_de_pets.py#L83) | — | — |
| `SLOTS_DO_ARRAY` | `16384` | [blazesbot/core/coleta_de_pets.py:126](blazesbot/core/coleta_de_pets.py#L126) | — | — |
| `TAM_CAVE` | `65536` | [blazesbot/core/coleta_de_pets.py:108](blazesbot/core/coleta_de_pets.py#L108) | — | --- o cave: um bloco por cliente, achado pela MARCA ------------------------- |
| `TETO_DO_LOTE` | `10.0` | [blazesbot/core/coleta_de_pets.py:123](blazesbot/core/coleta_de_pets.py#L123) | — | Em segundo plano o cliente desenha ~2 quadros/s (medido 25/10/2026). |
| `TETO_DO_PRIMEIRO_QUADRO` | `1.5` | [blazesbot/core/coleta_de_pets.py:124](blazesbot/core/coleta_de_pets.py#L124) | — | — |
| `VT_CENA` | `15568804` | [blazesbot/core/coleta_de_pets.py:92](blazesbot/core/coleta_de_pets.py#L92) | — | — |
| `VT_NPC` | `15334980` | [blazesbot/core/coleta_de_pets.py:93](blazesbot/core/coleta_de_pets.py#L93) | — | — |
| `ANCHOR_THRESHOLD` | `0.8` | [blazesbot/core/coords.py:562](blazesbot/core/coords.py#L562) | vendor.py, conversa_com_npc.py, espiral_de_dialogo.py, vendedor.py, navegacao.py, team.py, ui_do_jogo.py, caixas_do_reviver.py, janelas_abertas.py | Âncoras por template |
| `FRIEND_ROW_HEIGHT` | `15` | [blazesbot/core/coords.py:375](blazesbot/core/coords.py#L375) | — | Altura de linha nas listas da janela de amigos. |
| `MAXIMO_DE_RETRATOS_DO_TIME` | `4` | [blazesbot/core/coords.py:127](blazesbot/core/coords.py#L127) | afericao_do_aliado.py | — |
| `PASSO_ENTRE_RETRATOS_DO_TIME` | `80` | [blazesbot/core/coords.py:126](blazesbot/core/coords.py#L126) | afericao_do_aliado.py | — |
| `SELL_CELL_H` | `35` | [blazesbot/core/coords.py:371](blazesbot/core/coords.py#L371) | — | — |
| `SELL_CELL_W` | `34` | [blazesbot/core/coords.py:370](blazesbot/core/coords.py#L370) | — | — |
| `SELL_COLUMNS` | `6` | [blazesbot/core/coords.py:368](blazesbot/core/coords.py#L368) | — | Geometria da grade de venda, medida no print real. |
| `SELL_ROWS` | `4` | [blazesbot/core/coords.py:369](blazesbot/core/coords.py#L369) | — | — |
| `SERVER_ROW_HEIGHT` | `20` | [blazesbot/core/coords.py:364](blazesbot/core/coords.py#L364) | — | — |
| `VALIDATED_RESOLUTION` | `'1024x768'` | [blazesbot/core/coords.py:43](blazesbot/core/coords.py#L43) | web_app.py | — |
| `ESPERA_ENTRE_TENTATIVAS` | `0.05` | [blazesbot/core/corrente_de_timers.py:64](blazesbot/core/corrente_de_timers.py#L64) | routine.py | — |
| `QUANTAS_TENTATIVAS` | `5` | [blazesbot/core/corrente_de_timers.py:63](blazesbot/core/corrente_de_timers.py#L63) | — | Thread pega dentro da corrente: solta o jogo, espera e tenta de novo. |
| `RVA_BUSCA` | `6814896` | [blazesbot/core/corrente_de_timers.py:68](blazesbot/core/corrente_de_timers.py#L68) | — | — |
| `RVA_CABECA` | `14415340` | [blazesbot/core/corrente_de_timers.py:66](blazesbot/core/corrente_de_timers.py#L66) | — | — |
| `RVA_INSERCAO` | `6816952` | [blazesbot/core/corrente_de_timers.py:72](blazesbot/core/corrente_de_timers.py#L72) | — | — |
| `TAMANHO_DO_CONTEXTO` | `716` | [blazesbot/core/corrente_de_timers.py:82](blazesbot/core/corrente_de_timers.py#L82) | — | — |
| `THREAD_GET_CONTEXT` | `8` | [blazesbot/core/corrente_de_timers.py:80](blazesbot/core/corrente_de_timers.py#L80) | limpeza_de_timers.py | — |
| `WOW64_CONTEXT_CONTROL` | `65537` | [blazesbot/core/corrente_de_timers.py:81](blazesbot/core/corrente_de_timers.py#L81) | coleta_de_pets.py | — |
| `INTERVALO_DE_DESPEJO` | `30.0` | [blazesbot/core/cronometro.py:99](blazesbot/core/cronometro.py#L99) | — | De quanto em quanto tempo a thread despeja o que foi acumulado. |
| `LINHAS_NO_ARQUIVO_QUENTE` | `3000` | [blazesbot/core/cronometro.py:111](blazesbot/core/cronometro.py#L111) | — | Quantas linhas o arquivo quente guarda. O `ArquivoDeLogLimitado` cuida do |
| `PISO_PARA_CRONOMETRAR` | `1e-05` | [blazesbot/core/cronometro.py:90](blazesbot/core/cronometro.py#L90) | instrumentacao.py | Abaixo disto, NÃO se cronometra. Ver o bloco "O PISO DE 10 µs" acima: a 1 µs o |
| `AFASTA_ATE` | `4` | [blazesbot/core/desvio_de_mobs.py:60](blazesbot/core/desvio_de_mobs.py#L60) | — | — |
| `AGGRO` | `21.0` | [blazesbot/core/desvio_de_mobs.py:51](blazesbot/core/desvio_de_mobs.py#L51) | — | — |
| `ALCANCE_DO_CONHECIDO` | `3` | [blazesbot/core/desvio_de_mobs.py:68](blazesbot/core/desvio_de_mobs.py#L68) | — | CHÃO CONHECIDO (correção de 07/11/2026 23:46, 2 mortes em área nunca vista): |
| `CUSTO_DO_DESCONHECIDO` | `30.0` | [blazesbot/core/desvio_de_mobs.py:69](blazesbot/core/desvio_de_mobs.py#L69) | — | — |
| `FAIXA_DA_BORDA` | `56.0` | [blazesbot/core/desvio_de_mobs.py:78](blazesbot/core/desvio_de_mobs.py#L78) | — | — |
| `FOLGA_DA_PAREDE` | `2` | [blazesbot/core/desvio_de_mobs.py:53](blazesbot/core/desvio_de_mobs.py#L53) | fuga.py | — |
| `FOLGA_DO_WAYPOINT` | `3` | [blazesbot/core/desvio_de_mobs.py:59](blazesbot/core/desvio_de_mobs.py#L59) | — | O clique do minimapa erra 1 u (`docs/REGRAS-DO-JOGO.md`): waypoint na quina |
| `MARGEM` | `80` | [blazesbot/core/desvio_de_mobs.py:61](blazesbot/core/desvio_de_mobs.py#L61) | executor.py, medir_a_rolha.py, medir_o_congelamento.py | — |
| `MINIMO_CONHECIDO` | `0.95` | [blazesbot/core/desvio_de_mobs.py:70](blazesbot/core/desvio_de_mobs.py#L70) | — | — |
| `MINIMO_DE_LEITURAS` | `3` | [blazesbot/core/desvio_de_mobs.py:62](blazesbot/core/desvio_de_mobs.py#L62) | — | — |
| `PASSO_MAXIMO` | `25` | [blazesbot/core/desvio_de_mobs.py:55](blazesbot/core/desvio_de_mobs.py#L55) | — | — |
| `PESO_DA_PAREDE` | `3.0` | [blazesbot/core/desvio_de_mobs.py:54](blazesbot/core/desvio_de_mobs.py#L54) | — | — |
| `PESO_DO_COMBATE` | `15.0` | [blazesbot/core/desvio_de_mobs.py:71](blazesbot/core/desvio_de_mobs.py#L71) | — | — |
| `PESO_DO_INTERIOR` | `30.0` | [blazesbot/core/desvio_de_mobs.py:79](blazesbot/core/desvio_de_mobs.py#L79) | — | — |
| `PESO_DO_MOB` | `40.0` | [blazesbot/core/desvio_de_mobs.py:52](blazesbot/core/desvio_de_mobs.py#L52) | — | — |
| `TOLERANCIA_DO_DESVIO` | `0.05` | [blazesbot/core/desvio_de_mobs.py:98](blazesbot/core/desvio_de_mobs.py#L98) | — | — |
| `ZONA_DO_SPOT` | `35` | [blazesbot/core/desvio_de_mobs.py:82](blazesbot/core/desvio_de_mobs.py#L82) | retorno_ao_spot.py | Perto do spot vale o minimapa (`retorno_ao_spot` usa este número): ali não se |
| `LOGGER_DO_DIAGNOSTICO` | `'diag'` | [blazesbot/core/diagnostico_fino.py:37](blazesbot/core/diagnostico_fino.py#L37) | — | SÓ NO LOG DE DEV (30/09/2026, S14-05 da auditoria; o usuário delegou: "a mais |
| `AVISO` | `'AVISO'` | [blazesbot/core/diagnostico_ia.py:98](blazesbot/core/diagnostico_ia.py#L98) | afericao_do_aliado.py, executor.py, combate.py, context.py, entrada.py, login.py, login_avisos.py, login_states.py, mapa_pcp.py, sentinela.py, team.py, ui_do_jogo.py, watchdog.py, instancia_unica.py, teclado_mudo.py, volta_ao_ponto.py, relatorio_ia.py | — |
| `DESYNC_MEMORIA` | `'DESYNC_MEMORIA'` | [blazesbot/core/diagnostico_ia.py:95](blazesbot/core/diagnostico_ia.py#L95) | fada.py, teclado_mudo.py, relatorio_ia.py | — |
| `ERRO_LOGICA` | `'ERRO_LOGICA'` | [blazesbot/core/diagnostico_ia.py:93](blazesbot/core/diagnostico_ia.py#L93) | login.py, login_targeting.py, relatorio_ia.py | — |
| `GARGALO_TEMPO` | `'GARGALO_TEMPO'` | [blazesbot/core/diagnostico_ia.py:94](blazesbot/core/diagnostico_ia.py#L94) | relatorio_ia.py | — |
| `JANELA_DA_REPETICAO` | `300.0` | [blazesbot/core/diagnostico_ia.py:79](blazesbot/core/diagnostico_ia.py#L79) | — | Repetição da mesma chave dentro disto só soma (política de anti-flood: no |
| `LINHAS_NO_ARQUIVO` | `4000` | [blazesbot/core/diagnostico_ia.py:75](blazesbot/core/diagnostico_ia.py#L75) | — | Teto do arquivo quente (a poda manda o resto para `logs/ia/arquivo/`). |
| `LINHAS_POR_SEGUNDO_QUE_E_LACO` | `100` | [blazesbot/core/diagnostico_ia.py:84](blazesbot/core/diagnostico_ia.py#L84) | relatorio_ia.py | Corte medido (15/11/2026): pico legítimo 35 linhas/s, defeitos 952 a 1.275. |
| `LOOP_IMPRODUTIVO` | `'LOOP_IMPRODUTIVO'` | [blazesbot/core/diagnostico_ia.py:96](blazesbot/core/diagnostico_ia.py#L96) | relatorio_ia.py | — |
| `OPORTUNIDADE_MELHORIA` | `'OPORTUNIDADE_MELHORIA'` | [blazesbot/core/diagnostico_ia.py:97](blazesbot/core/diagnostico_ia.py#L97) | estrategias.py, relatorio_ia.py | — |
| `QUADROS_NA_CADEIA` | `6` | [blazesbot/core/diagnostico_ia.py:86](blazesbot/core/diagnostico_ia.py#L86) | — | — |
| `REGISTROS_ENTRE_FAXINAS` | `50000` | [blazesbot/core/diagnostico_ia.py:91](blazesbot/core/diagnostico_ia.py#L91) | — | Faxina do contador de rajada: a cada tantos registros, some o que parou. |
| `TAMANHO_DA_MENSAGEM` | `500` | [blazesbot/core/diagnostico_ia.py:88](blazesbot/core/diagnostico_ia.py#L88) | — | — |
| `TAMANHO_DO_MODELO` | `300` | [blazesbot/core/diagnostico_ia.py:89](blazesbot/core/diagnostico_ia.py#L89) | — | — |
| `ULTIMAS_LINHAS_NO_ESTADO` | `8` | [blazesbot/core/diagnostico_ia.py:87](blazesbot/core/diagnostico_ia.py#L87) | — | — |
| `VARREDURA_DAS_JANELAS` | `60.0` | [blazesbot/core/diagnostico_ia.py:82](blazesbot/core/diagnostico_ia.py#L82) | — | De quanto em quanto tempo as janelas vencidas são colhidas (preguiçoso: na |
| `VERSAO_DO_FORMATO` | `1` | [blazesbot/core/diagnostico_ia.py:71](blazesbot/core/diagnostico_ia.py#L71) | — | — |
| `LINHAS_MAXIMAS_DO_DIARIO` | `20000` | [blazesbot/core/diario.py:39](blazesbot/core/diario.py#L39) | — | Teto de linhas por diário. Generoso de propósito -- o diário existe para ser |
| `HP_MAXIMO_PLAUSIVEL` | `5000000` | [blazesbot/core/entidades.py:40](blazesbot/core/entidades.py#L40) | — | Teto de HP que ainda é HP. Cinco milhões é folgado de sobra para qualquer |
| `NIVEL_MAXIMO_PLAUSIVEL` | `200` | [blazesbot/core/entidades.py:43](blazesbot/core/entidades.py#L43) | — | Faixa de nível. 200 é folga: o jogo vai a 8x, e o boss da cave é nv51. |
| `PASSO_DA_CONFERENCIA` | `3600` | [blazesbot/core/envio_de_conhecimento.py:52](blazesbot/core/envio_de_conhecimento.py#L52) | — | De quanto em quanto tempo a thread confere se já é hora (não medido: só não |
| `TETO_DO_ENVIO` | `120` | [blazesbot/core/envio_de_conhecimento.py:54](blazesbot/core/envio_de_conhecimento.py#L54) | — | TETO da conversa com a caixa: o pacote tem 1-3 MB, numa conexão lenta. |
| `URL` | `'https://blazes-conhecimento.blazesbot.workers.dev'` | [blazesbot/core/envio_de_conhecimento.py:43](blazesbot/core/envio_de_conhecimento.py#L43) | juntar_conhecimento.py, web_app.py | A caixa (Cloudflare Worker, `cloudflare/conhecimento/`, no ar desde 28/11/2026). |
| `CONFIRMADO` | `'confirmado'` | [blazesbot/core/espera.py:72](blazesbot/core/espera.py#L72) | executor.py, combate.py, fluxo.py, time_do_app.py, ui_do_jogo.py, inputs.py, memory.py, petbug.py, barra.py, achar_happy_do_pet.py | Os motivos de uma espera terminar. São chave de contador -- curtos e fixos. |
| `NAO_SEI` | `'nao_sei'` | [blazesbot/core/espera.py:75](blazesbot/core/espera.py#L75) | login_avisos.py, mana_da_cave.py, rajada_de_npc.py | — |
| `TETO` | `'teto'` | [blazesbot/core/espera.py:73](blazesbot/core/espera.py#L73) | aceitador_de_convite.py, afericao_do_aliado.py, cura.py, executor.py, sincronia.py, amostragem_de_cliques.py, combat.py, identidade_do_boss.py, routine.py, sonda_da_entrada.py, ui_service.py, vendor.py, caminho_do_jogo.py, combate.py, deletador.py, fada.py, gerente.py, entrada.py, mapa_hh.py, progresso.py, routine.py, login_avisos.py, mana_da_cave.py, mural.py, navegacao.py, mapa_pcp.py, vigia.py, pick_mode.py, rajada_de_npc.py, regeneracao_aprendida.py, retorno_a_cidade.py, retorno_ao_spot.py, rotacao_do_assassin.py, sonda_da_cura.py, supervisor.py, team.py, teto_do_dialogo.py, time_do_app.py, ui_do_jogo.py, vendedor.py, zero_na_tela.py, config.py, atualizador.py, caixas_do_reviver.py, coleira_do_ponto.py, diario.py, envio_de_conhecimento.py, indice_de_tempos.py, inputs.py, mouse_shield.py, pet.py, reinicio_seguro.py, relatorio_de_latencia.py, volta_ao_ponto.py | — |
| `VOLTAS` | `'voltas'` | [blazesbot/core/espera.py:74](blazesbot/core/espera.py#L74) | executor.py, login.py, login_states.py, rajada_de_npc.py, config.py, alvo_que_reseta.py, aprendiz_de_rotas.py | — |
| `FALHAS_PARA_SUSPENDER` | `3` | [blazesbot/core/estrategias.py:53](blazesbot/core/estrategias.py#L53) | venda_pela_memoria.py | — |
| `GRAVAR_NO_MAXIMO_A_CADA` | `30.0` | [blazesbot/core/estrategias.py:59](blazesbot/core/estrategias.py#L59) | — | O arquivo é regravado quando a suspensão muda, ou no máximo a cada isto. |
| `PESO_DA_AMOSTRA_NOVA` | `0.2` | [blazesbot/core/estrategias.py:57](blazesbot/core/estrategias.py#L57) | — | Média móvel: quanto a amostra nova pesa (0,2 = as ~10 últimas mandam). |
| `SUSPENSAO_INICIAL` | `1800.0` | [blazesbot/core/estrategias.py:54](blazesbot/core/estrategias.py#L54) | — | — |
| `SUSPENSAO_MAXIMA` | `7200.0` | [blazesbot/core/estrategias.py:55](blazesbot/core/estrategias.py#L55) | — | — |
| `FE_FONTSMOOTHINGCLEARTYPE` | `2` | [blazesbot/core/fonte_do_windows.py:26](blazesbot/core/fonte_do_windows.py#L26) | — | — |
| `SPI_GETFONTSMOOTHING` | `74` | [blazesbot/core/fonte_do_windows.py:24](blazesbot/core/fonte_do_windows.py#L24) | — | — |
| `SPI_GETFONTSMOOTHINGTYPE` | `8202` | [blazesbot/core/fonte_do_windows.py:25](blazesbot/core/fonte_do_windows.py#L25) | — | — |
| `BLOCO_DE_LEITURA` | `16777216` | [blazesbot/core/fps_do_cliente.py:147](blazesbot/core/fps_do_cliente.py#L147) | — | — |
| `CADENCIA_DO_VIGIA` | `60.0` | [blazesbot/core/fps_do_cliente.py:119](blazesbot/core/fps_do_cliente.py#L119) | luta.py, sentinela.py, queda_ao_acordar_a_tela.py | A faixa é cadastrada em HH:MM: conferir de minuto em minuto é a resolução dela. |
| `DESLOCAMENTO_DO_IMM` | `3` | [blazesbot/core/fps_do_cliente.py:128](blazesbot/core/fps_do_cliente.py#L128) | — | — |
| `FIM_DA_VARREDURA` | `4294901760` | [blazesbot/core/fps_do_cliente.py:149](blazesbot/core/fps_do_cliente.py#L149) | janela_de_quest.py | — |
| `INICIO_DA_VARREDURA` | `65536` | [blazesbot/core/fps_do_cliente.py:148](blazesbot/core/fps_do_cliente.py#L148) | — | — |
| `MS_DE_FUNDO_DE_FABRICA` | `100` | [blazesbot/core/fps_do_cliente.py:139](blazesbot/core/fps_do_cliente.py#L139) | pedido_de_entrada.py | — |
| `MS_POR_QUADRO_DE_FABRICA` | `30` | [blazesbot/core/fps_do_cliente.py:113](blazesbot/core/fps_do_cliente.py#L113) | — | — |
| `QUADROS_DO_HORARIO` | `30` | [blazesbot/core/fps_do_cliente.py:116](blazesbot/core/fps_do_cliente.py#L116) | — | O HORÁRIO DE 30 FPS (usuário, 15/11/2026): dentro da faixa cadastrada, todas as |
| `QUADROS_POR_SEGUNDO` | `60` | [blazesbot/core/fps_do_cliente.py:111](blazesbot/core/fps_do_cliente.py#L111) | — | — |
| `TAMANHO_B` | `13` | [blazesbot/core/fps_do_cliente.py:127](blazesbot/core/fps_do_cliente.py#L127) | — | — |
| `MINIMO_VALIDO` | `0.9` | [blazesbot/core/grade_andavel.py:40](blazesbot/core/grade_andavel.py#L40) | — | Grade nova só vale se pelo menos isto dos pontos do censo cair em chão |
| `PASSO_DA_ESPIRAL` | `20` | [blazesbot/core/halo.py:96](blazesbot/core/halo.py#L96) | espiral_de_dialogo.py | — |
| `PASSO_DO_HALO` | `14` | [blazesbot/core/halo.py:72](blazesbot/core/halo.py#L72) | entrada.py, indice_de_tempos.py | Quanto anda o anel a cada volta, em pixels da tela. |
| `RAIO_DA_ESPIRAL` | `100` | [blazesbot/core/halo.py:97](blazesbot/core/halo.py#L97) | espiral_de_dialogo.py | — |
| `LARGURA_DA_MINIATURA` | `320` | [blazesbot/core/historico.py:45](blazesbot/core/historico.py#L45) | — | Largura da MINIATURA, gravada ao lado do print inteiro. |
| `QUALIDADE_DO_JPEG` | `85` | [blazesbot/core/historico.py:36](blazesbot/core/historico.py#L36) | — | Qualidade do JPEG. O print aqui é para OLHO HUMANO ler um aviso, não para |
| `ASSENTAR_A_PAGINA` | `0.08` | [blazesbot/core/hotbar.py:96](blazesbot/core/hotbar.py#L96) | combate.py, hotbar.py | DEPOIS DE CHEGAR NA PÁGINA 1, ANTES DE DEVOLVER |
| `CLIQUES_PARA_VOLTAR_A_PAGINA_1` | `2` | [blazesbot/core/hotbar.py:64](blazesbot/core/hotbar.py#L64) | hotbar.py | Três páginas: do pior caso (página 3) até a 1 são dois cliques para cima. |
| `ENTRE_CLIQUES` | `0.025` | [blazesbot/core/hotbar.py:68](blazesbot/core/hotbar.py#L68) | hotbar.py, instrumentar_clique.py | Entre um clique e o outro. Curto porque os cliques vão POSTADOS na mesma fila |
| `RELER_O_BOTAO_DEPOIS_DE` | `60.0` | [blazesbot/core/hotbar.py:194](blazesbot/core/hotbar.py#L194) | — | Tecla cujo botão NÃO é skill (poção, item, vazio) vai direto pela tecla por |
| `IDIOMA_PADRAO` | `'pt-br'` | [blazesbot/core/i18n.py:17](blazesbot/core/i18n.py#L17) | web_app.py, web_log.py | — |
| `BRILHO_MINIMO` | `30` | [blazesbot/core/identidade.py:51](blazesbot/core/identidade.py#L51) | — | Retrato mais escuro que isto (soma das médias B+G+R) é quadro sem jogo. Este, |
| `RAIO_DOS_SOBREPOSTOS` | `11` | [blazesbot/core/identidade.py:47](blazesbot/core/identidade.py#L47) | — | — |
| `RAIO_DO_INPAINT` | `4` | [blazesbot/core/identidade.py:52](blazesbot/core/identidade.py#L52) | — | — |
| `RAIO_DO_RETRATO` | `27` | [blazesbot/core/identidade.py:43](blazesbot/core/identidade.py#L43) | — | — |
| `CABECALHO` | `'# TEMPOS — tudo que o bot ESPERA\n\n> **GERADO. Não edite à mão.**\n> `./.venv-py315/Scripts/python.exe -m blazesbot.core.indice_de_tempos`\n> Travado por `tests/test_indice_de_tempos.py`: mexeu num tempo e não regerou,\n> a suíte reprova.\n\n## REGRA PERMANENTE\n\n**Todo tempo novo — constante OU literal no meio de uma função — entra aqui.**\nNão por disciplina: a extração acha sozinha, e o teste reprova se o arquivo\nestiver velho. Basta regerar.\n\nO que NÃO se faz sozinho é o **ponto de restauração**. Ver a seção\n"Se você mudou um tempo e deu errado", no fim.\n\n## Como ler a coluna NATUREZA\n\n| natureza | o que é | mexer nele significa |\n|---|---|---|\n| **TETO** | prazo máximo; quem responde antes não paga | encurtar arrisca **o caso lento**, não o comum |\n| **PASSO** | cadência de uma pergunta em laço | encurtar gasta **CPU**, não relógio |\n| **FIXO** | espera **CEGA**: paga sempre, inteira | é **aqui** que há tempo a ganhar |\n\nA regra do projeto é *"onde havia espera cega, agora se PERGUNTA"*. Cada **FIXO**\ndesta lista é ou uma exceção justificada, ou dívida que ninguém converteu ainda.\n\n## A coluna ORIGINAL\n\n`=` significa que o valor está como o de referência. **`⚠` significa que alguém\nmudou** — e a coluna mostra de quanto era. É o ponto de restauração.\n\n'` | [blazesbot/core/indice_de_tempos.py:322](blazesbot/core/indice_de_tempos.py#L322) | — | — |
| `RODAPE` | `'\n---\n\n## Se você mudou um tempo e deu errado\n\n1. Ache a linha aqui pelo nome (ou pelo arquivo).\n2. A coluna **ORIGINAL** com `⚠` traz o valor de referência.\n3. Volte para ele no arquivo apontado pela coluna ONDE.\n\nO ponto de restauração vive em `docs/tempos-originais.json`.\n\n**Ele NÃO é atualizado sozinho, e isso é de propósito**: se toda geração\nrefotografasse os valores, o "original" seria sempre o de agora e o arquivo não\nserviria para nada. Refotografar é ato deliberado:\n\n```python\nfrom blazesbot.core.indice_de_tempos import extrair, gravar_originais\ngravar_originais(extrair())\n```\n\nFaça isso **só** quando um valor novo já estiver provado em produção e você\nquiser que ele passe a ser a referência.\n\n## O que este catálogo NÃO cobre\n\n* **Tempo que vem da configuração** (`attack_delay`, `max_fight_seconds`,\n  `time_factor`, os `delay_ms` da macro do APP): muda por conta,\n  na interface, e não tem "valor original" único. Está em `blazesbot/config.py`.\n* **Tempo que o JOGO impõe** (animação de montar, teleporte, efeito de poção):\n  não é nosso, e o bot só pode medir.\n* **Esperas calculadas** (`tick(resto)`, `tick(segundos * fator)`): o valor não\n  é literal, então não há número para catalogar. Elas aparecem indiretamente,\n  pelas constantes que as alimentam.\n'` | [blazesbot/core/indice_de_tempos.py:356](blazesbot/core/indice_de_tempos.py#L356) | — | — |
| `LIMITE_DE_BACKSPACES` | `64` | [blazesbot/core/injecao_de_texto.py:67](blazesbot/core/injecao_de_texto.py#L67) | indice_de_tempos.py, inputs.py | O mesmo para o BACKSPACE. `login._do_credentials` pede 50 -- o maior pedido |
| `LIMITE_DE_CARACTERES` | `50` | [blazesbot/core/injecao_de_texto.py:62](blazesbot/core/injecao_de_texto.py#L62) | indice_de_tempos.py, inputs.py | OS TETOS -- trava de segurança, não configuração |
| `CLIQUES_DIREITOS_POR_TENTATIVA` | `10` | [blazesbot/core/inputs.py:236](blazesbot/core/inputs.py#L236) | rajada_de_npc.py | QUANTOS CLIQUES DIREITOS POR TENTATIVA |
| `INTERVALO_ENTRE_CLIQUES_DIREITOS` | `0.044` | [blazesbot/core/inputs.py:245](blazesbot/core/inputs.py#L245) | rajada_de_npc.py | Espaço entre um clique e o seguinte. Curto de propósito: a aposta é que a |
| `NOME_DO_PROCESSO_DO_JOGO` | `'client.exe'` | [blazesbot/core/inputs.py:315](blazesbot/core/inputs.py#L315) | watchdog.py | NENHUMA MENSAGEM SAI PARA UMA JANELA QUE NÃO É O JOGO |
| `SEGUNDOS_ENTRE_CONFERENCIAS_DO_PROCESSO` | `2.0` | [blazesbot/core/inputs.py:333](blazesbot/core/inputs.py#L333) | — | De quanto em quanto tempo o NOME do processo é reconferido. |
| `TETO_DO_BLOQUEIO_MS` | `80.0` | [blazesbot/core/inputs.py:92](blazesbot/core/inputs.py#L92) | — | TETO do bloqueio do mouse físico, em milissegundos -- e TETO, não gasto: o |
| `AMOSTRAS_PARA_DECIDIR` | `20` | [blazesbot/core/instrumentacao.py:85](blazesbot/core/instrumentacao.py#L85) | — | Quantas chamadas medir antes de decidir se o embrulho fica. |
| `CAMPO_DO_DOCUMENTO` | `676` | [blazesbot/core/janela_de_quest.py:22](blazesbot/core/janela_de_quest.py#L22) | — | — |
| `FIM_DA_VARREDURA` | `4294901760` | [blazesbot/core/janela_de_quest.py:27](blazesbot/core/janela_de_quest.py#L27) | fps_do_cliente.py | — |
| `MAX_NOMES` | `50` | [blazesbot/core/janela_de_quest.py:26](blazesbot/core/janela_de_quest.py#L26) | — | — |
| `MAX_STD_STRING` | `512` | [blazesbot/core/janela_de_quest.py:25](blazesbot/core/janela_de_quest.py#L25) | — | — |
| `MAX_TEXTO` | `50` | [blazesbot/core/janela_de_quest.py:24](blazesbot/core/janela_de_quest.py#L24) | — | — |
| `VTABLE_DO_DOCUMENTO` | `15562668` | [blazesbot/core/janela_de_quest.py:23](blazesbot/core/janela_de_quest.py#L23) | — | — |
| `ESPERA_ENTRE_DEGRAUS_DO_ARRASTO` | `0.04` | [blazesbot/core/janelas.py:181](blazesbot/core/janelas.py#L181) | — | O ARRASTO EM DEGRAUS (promovido de `bot/login_targeting.py`, 23/10/2026: a cave |
| `SEM_JANELA` | `'(sem janela)'` | [blazesbot/core/janelas.py:36](blazesbot/core/janelas.py#L36) | — | O TÍTULO DE QUEM NÃO TEM JANELA. Texto, e não `None`, porque todo chamador |
| `TETO_DA_MENSAGEM_DE_ARRASTO` | `1.0` | [blazesbot/core/janelas.py:182](blazesbot/core/janelas.py#L182) | — | — |
| `TIMEOUT_DA_SONDA_MS` | `1500` | [blazesbot/core/janelas.py:116](blazesbot/core/janelas.py#L116) | — | A SONDA DE TRAVAMENTO -- "Não Está Respondendo", medido em vez de suposto |
| `LIMIAR_DA_MOLDURA` | `0.65` | [blazesbot/core/janelas_abertas.py:113](blazesbot/core/janelas_abertas.py#L113) | — | Limiar da moldura, e ele NÃO é o 0.80 do projeto -- de propósito. |
| `LIMIAR_DO_X` | `0.8` | [blazesbot/core/janelas_abertas.py:101](blazesbot/core/janelas_abertas.py#L101) | — | Limiar do X. É o 0.80 que o projeto inteiro já usa (`INVITE_THRESHOLD`, |
| `MAXIMO_DE_JANELAS` | `4` | [blazesbot/core/janelas_abertas.py:121](blazesbot/core/janelas_abertas.py#L121) | — | Quantas janelas fechar numa chamada antes de desistir. |
| `TEMPLATE_DA_MOLDURA` | `'janela_moldura.png'` | [blazesbot/core/janelas_abertas.py:90](blazesbot/core/janelas_abertas.py#L90) | login_states.py | — |
| `TEMPLATE_DO_X` | `'janela_fechar.png'` | [blazesbot/core/janelas_abertas.py:89](blazesbot/core/janelas_abertas.py#L89) | — | Templates. Medidos e recortados em 26/08/2026 -- ver o cabeçalho. |
| `TEMPLATE_DO_X_APAGADO` | `'janela_fechar_apagado.png'` | [blazesbot/core/janelas_abertas.py:96](blazesbot/core/janelas_abertas.py#L96) | — | O mesmo X, APAGADO (acinzentado): recortado da Pet Attribute do Zé, 01/11/2026. |
| `ATRASO_DE_JANELA_VISIVEL_MS` | `300` | [blazesbot/core/janelas_da_ui.py:35](blazesbot/core/janelas_da_ui.py#L35) | — | — |
| `CAMPO_DO_NOME` | `524` | [blazesbot/core/janelas_da_ui.py:33](blazesbot/core/janelas_da_ui.py#L33) | — | — |
| `CAMPO_DO_RELOGIO` | `828` | [blazesbot/core/janelas_da_ui.py:34](blazesbot/core/janelas_da_ui.py#L34) | mapa_grande.py | — |
| `VTABLE_DA_JANELA` | `15940804` | [blazesbot/core/janelas_da_ui.py:32](blazesbot/core/janelas_da_ui.py#L32) | mapa_grande.py | — |
| `ACAO_SENTADO` | `2` | [blazesbot/core/leituras_de_classe.py:38](blazesbot/core/leituras_de_classe.py#L38) | — | — |
| `SOMA_DE_SENTAR` | `100` | [blazesbot/core/leituras_de_classe.py:44](blazesbot/core/leituras_de_classe.py#L44) | — | — |
| `AVISOS_POR_TIPO` | `5` | [blazesbot/core/limpeza_de_avisos.py:21](blazesbot/core/limpeza_de_avisos.py#L21) | — | Por conta e motivo. Um travamento novo é comparável com os últimos sem precisar da |
| `FALHA` | `4294967295` | [blazesbot/core/limpeza_de_timers.py:82](blazesbot/core/limpeza_de_timers.py#L82) | executor.py, localizacao.py, routine.py, ui_service.py, combate.py, dialogo_pela_memoria.py, entrada.py, ponto_do_boss.py, routine.py, login_states.py, navegacao.py, correio.py, supervisor.py, teto_do_dialogo.py, ui_do_jogo.py, atualizador.py, client_gate_memory.py, diario.py, historico.py, vazamento_do_chat.py | — |
| `FOLGA_DOS_NOVOS` | `500` | [blazesbot/core/limpeza_de_timers.py:65](blazesbot/core/limpeza_de_timers.py#L65) | corrente_de_timers.py | — |
| `INFINITO` | `4294967295` | [blazesbot/core/limpeza_de_timers.py:77](blazesbot/core/limpeza_de_timers.py#L77) | executor.py, mural.py, corrente_de_timers.py | — |
| `INTERVALO_DA_CONFERENCIA` | `300.0` | [blazesbot/core/limpeza_de_timers.py:64](blazesbot/core/limpeza_de_timers.py#L64) | — | De quanto em quanto tempo o supervisor pergunta o tamanho (só uma leitura). |
| `ITENS_PARA_LIMPAR` | `10000` | [blazesbot/core/limpeza_de_timers.py:62](blazesbot/core/limpeza_de_timers.py#L62) | corrente_de_timers.py | Limpa quando a lista passa disto. Medido 30/10/2026: ~62 ns por item por |
| `MAXIMO_DE_NOS` | `3000000` | [blazesbot/core/limpeza_de_timers.py:67](blazesbot/core/limpeza_de_timers.py#L67) | corrente_de_timers.py | Teto de nós lidos: acima disto a lista não é a que se conhece. |
| `RVA_CHAMADA` | `6237030` | [blazesbot/core/limpeza_de_timers.py:73](blazesbot/core/limpeza_de_timers.py#L73) | — | — |
| `RVA_METODO` | `6817760` | [blazesbot/core/limpeza_de_timers.py:71](blazesbot/core/limpeza_de_timers.py#L71) | — | — |
| `RVA_VT_REFCOUNTER` | `11629180` | [blazesbot/core/limpeza_de_timers.py:75](blazesbot/core/limpeza_de_timers.py#L75) | — | — |
| `RVA_VT_TIMER` | `11629268` | [blazesbot/core/limpeza_de_timers.py:76](blazesbot/core/limpeza_de_timers.py#L76) | corrente_de_timers.py | — |
| `THREAD_GET_CONTEXT` | `8` | [blazesbot/core/limpeza_de_timers.py:81](blazesbot/core/limpeza_de_timers.py#L81) | corrente_de_timers.py | — |
| `THREAD_SUSPEND_RESUME` | `2` | [blazesbot/core/limpeza_de_timers.py:80](blazesbot/core/limpeza_de_timers.py#L80) | — | — |
| `BYTES_DA_ENTIDADE` | `4016` | [blazesbot/core/lista_de_entidades.py:30](blazesbot/core/lista_de_entidades.py#L30) | — | — |
| `CABECA_DA_LISTA` | `352` | [blazesbot/core/lista_de_entidades.py:26](blazesbot/core/lista_de_entidades.py#L26) | — | — |
| `ESCALA_DA_POSICAO` | `20.0` | [blazesbot/core/lista_de_entidades.py:31](blazesbot/core/lista_de_entidades.py#L31) | — | — |
| `LIMITE_DE_NOS` | `4096` | [blazesbot/core/lista_de_entidades.py:29](blazesbot/core/lista_de_entidades.py#L29) | — | — |
| `VTABLE_JOGADOR` | `15253716` | [blazesbot/core/lista_de_entidades.py:27](blazesbot/core/lista_de_entidades.py#L27) | — | — |
| `VTABLE_NPC` | `15334980` | [blazesbot/core/lista_de_entidades.py:28](blazesbot/core/lista_de_entidades.py#L28) | — | — |
| `LOG_JSON_MAXIMO` | `4000` | [blazesbot/core/log_json.py:27](blazesbot/core/log_json.py#L27) | — | Quantos registros o JSON dev guarda (reusa a poda por linha do arquivo). |
| `DIAS_DE_ARQUIVO_MORTO` | `3` | [blazesbot/core/log_limitado.py:85](blazesbot/core/log_limitado.py#L85) | log_json.py | O ARQUIVO MORTO: o que a poda descarta deixou de ser PERDIDO |
| `FOLGA_ANTES_DE_PODAR` | `100` | [blazesbot/core/log_limitado.py:41](blazesbot/core/log_limitado.py#L41) | — | Quanto ele pode passar antes de a poda acontecer. Podar de cem em cem em vez de |
| `INTERVALO_ENTRE_LIMPEZAS` | `3600.0` | [blazesbot/core/log_limitado.py:97](blazesbot/core/log_limitado.py#L97) | — | De quanto em quanto tempo varrer a pasta do arquivo morto. |
| `LINHAS_MAXIMAS` | `500` | [blazesbot/core/log_limitado.py:35](blazesbot/core/log_limitado.py#L35) | — | Quantas linhas o arquivo guarda. As mais antigas são descartadas. |
| `SEGUNDOS_DE_SILENCIO_ANTES_DE_COMPRIMIR` | `60.0` | [blazesbot/core/log_limitado.py:105](blazesbot/core/log_limitado.py#L105) | — | Quanto tempo um arquivo precisa estar QUIETO para poder ser comprimido. |
| `CHAVE_DA_ESTRATEGIA` | `'loot.pela_memoria'` | [blazesbot/core/loot_do_boss.py:57](blazesbot/core/loot_do_boss.py#L57) | loot_do_chao.py, venda_pela_memoria.py | — |
| `DISTANCIA_PARA_ANDAR` | `1` | [blazesbot/core/loot_do_boss.py:65](blazesbot/core/loot_do_boss.py#L65) | — | A partir de quantas unidades do cadáver o personagem precisa andar. Uma unidade |
| `PASSADAS_POR_CADAVER` | `2` | [blazesbot/core/loot_do_boss.py:71](blazesbot/core/loot_do_boss.py#L71) | — | Passadas por cadáver: a segunda só existe se um mob vivo interrompeu a primeira. |
| `TETO_DA_IDA` | `10.0` | [blazesbot/core/loot_do_boss.py:68](blazesbot/core/loot_do_boss.py#L68) | — | Teto da ida até o cadáver. Só para a run não prender numa ida que não chega. |
| `MAXIMO_DE_ITENS` | `64` | [blazesbot/core/loot_pela_memoria.py:53](blazesbot/core/loot_pela_memoria.py#L53) | — | Limite de nós lidos na lista de um corpo (FaustoBot: 64). |
| `PASSO_DA_LISTA` | `0.05` | [blazesbot/core/loot_pela_memoria.py:48](blazesbot/core/loot_pela_memoria.py#L48) | — | — |
| `RAIO_DOS_CORPOS` | `30.0` | [blazesbot/core/loot_pela_memoria.py:56](blazesbot/core/loot_pela_memoria.py#L56) | loot_do_chao.py | Corpos mais longe que isto nem são tentados (unidades de mundo). O FaustoBot |
| `TETO_ANTES_DE_FECHAR` | `0.4` | [blazesbot/core/loot_pela_memoria.py:51](blazesbot/core/loot_pela_memoria.py#L51) | — | Entre os pedidos de item e o evento de fechar: o FaustoBot dá 400 ms fixos; |
| `TETO_DA_LISTA` | `1.5` | [blazesbot/core/loot_pela_memoria.py:47](blazesbot/core/loot_pela_memoria.py#L47) | — | A lista de itens aparecer depois do evento de abrir (FaustoBot: 1.500 ms, |
| `ALCANCE_DO_RICH_MAN` | `8.0` | [blazesbot/core/lugares.py:322](blazesbot/core/lugares.py#L322) | vendor.py, preparo_em_stone.py | — |
| `LUGAR_FORA_DA_CAVE` | `'Ghost Din Woods'` | [blazesbot/core/lugares.py:114](blazesbot/core/lugares.py#L114) | localizacao.py, routine.py | O lugar em que o personagem está quando NÃO está na cave e o X é grande. |
| `MINIMO_CAUDA` | `5` | [blazesbot/core/lugares.py:139](blazesbot/core/lugares.py#L139) | — | Menor cauda que ainda identifica um lugar com segurança. Abaixo disso, |
| `ERRO_ACEITO_NA_MIRA` | `1` | [blazesbot/core/mapa_grande.py:56](blazesbot/core/mapa_grande.py#L56) | — | — |
| `ESPERA_DA_LEITURA` | `0.15` | [blazesbot/core/mapa_grande.py:53](blazesbot/core/mapa_grande.py#L53) | — | Espera depois de postar o mouse antes de ler (medido: 0,12-0,15 s bastam). |
| `ESPERA_PELO_PRIMEIRO_PASSO` | `1.2` | [blazesbot/core/mapa_grande.py:63](blazesbot/core/mapa_grande.py#L63) | — | — |
| `LIMIAR_DA_PLACA` | `0.9` | [blazesbot/core/mapa_grande.py:89](blazesbot/core/mapa_grande.py#L89) | — | — |
| `LIMIAR_DO_MAPA_ABERTO` | `0.9` | [blazesbot/core/mapa_grande.py:72](blazesbot/core/mapa_grande.py#L72) | — | — |
| `MARGEM_DA_TELA` | `60` | [blazesbot/core/mapa_grande.py:58](blazesbot/core/mapa_grande.py#L58) | — | Margem da janela para o mouse postado (o mapa nunca encosta na borda). |
| `NOME_DA_JANELA` | `'layWorld.frmWorldMapEx'` | [blazesbot/core/mapa_grande.py:85](blazesbot/core/mapa_grande.py#L85) | — | — |
| `PASSOS_DA_MIRA` | `10` | [blazesbot/core/mapa_grande.py:55](blazesbot/core/mapa_grande.py#L55) | — | Mira: passos máximos e o que é "acertou" (unidades de mundo). |
| `PASSO_DO_PRIMEIRO_PASSO` | `0.12` | [blazesbot/core/mapa_grande.py:64](blazesbot/core/mapa_grande.py#L64) | — | — |
| `PASSO_PARA_ABRIR` | `0.3` | [blazesbot/core/mapa_grande.py:74](blazesbot/core/mapa_grande.py#L74) | — | — |
| `PE_DA_PLACA` | `25` | [blazesbot/core/mapa_grande.py:90](blazesbot/core/mapa_grande.py#L90) | — | — |
| `TETO_PARA_ABRIR` | `3.0` | [blazesbot/core/mapa_grande.py:73](blazesbot/core/mapa_grande.py#L73) | — | — |
| `ANGULO_DA_CAMERA` | `956.720459` | [blazesbot/core/memory.py:362](blazesbot/core/memory.py#L362) | ler_camera.py | O ângulo em que os cliques na cena 3D foram medidos. |
| `BAG_CLOSED_VALUE` | `902` | [blazesbot/core/memory.py:730](blazesbot/core/memory.py#L730) | — | Valor da bolsa FECHADA. Medido em 02/09/2026 alternando a tecla `I` e lido em |
| `BAG_OPEN_VALUE` | `903` | [blazesbot/core/memory.py:726](blazesbot/core/memory.py#L726) | — | — |
| `DIALOGO_ABERTO_VALOR` | `16775` | [blazesbot/core/memory.py:658](blazesbot/core/memory.py#L658) | — | — |
| `DIALOGO_FECHADO_VALOR` | `16774` | [blazesbot/core/memory.py:659](blazesbot/core/memory.py#L659) | — | — |
| `ESCALA_DE_INIMIGO` | `100` | [blazesbot/core/memory.py:735](blazesbot/core/memory.py#L735) | afericao_do_aliado.py, dupla.py, vizinhanca.py | HP máximo padrão de inimigos do covil (Gun Witch, Cemetery Guard, etc.) |
| `ESPELHO_DELTA` | `928` | [blazesbot/core/memory.py:112](blazesbot/core/memory.py#L112) | — | O BLOCO ATRASADO EM +0x3A0 -- o passado do estado, nao uma segunda fonte |
| `JANELA_DE_COMBATE` | `16` | [blazesbot/core/memory.py:73](blazesbot/core/memory.py#L73) | — | Quantos bytes ler de cada lado de `OFF_BATTLE` em `battle_window()`. Serve para |
| `LIMITE_DE_ENTIDADES` | `512` | [blazesbot/core/memory.py:473](blazesbot/core/memory.py#L473) | faxina_de_pets.py, diagnostico_do_alvo.py, indice_de_tempos.py, target_hybrid.py | Quantos slots do array de entidades varrer. 512 cobre com folga o que o |
| `MAXIMO_DE_MEMBROS_LIDOS` | `5` | [blazesbot/core/memory.py:426](blazesbot/core/memory.py#L426) | — | O time do Talisman vai a cinco (1 líder + 4 damages). `teamSize` CONTA O |
| `PASSO_DA_PROVA_DA_CAMERA` | `0.05` | [blazesbot/core/memory.py:387](blazesbot/core/memory.py#L387) | — | — |
| `PASSO_ENTRE_MEMBROS` | `136` | [blazesbot/core/memory.py:417](blazesbot/core/memory.py#L417) | — | — |
| `PROVA_DA_CAMERA` | `5.0` | [blazesbot/core/memory.py:374](blazesbot/core/memory.py#L374) | — | Quanto o diagnóstico soma ao ângulo para PROVAR que a escrita move a câmera. |
| `SIT_VALUE` | `200` | [blazesbot/core/memory.py:725](blazesbot/core/memory.py#L725) | — | Valores sentinela observados no cliente |
| `SYSTEM_MENU_VALUE` | `1610612736` | [blazesbot/core/memory.py:731](blazesbot/core/memory.py#L731) | — | — |
| `TETO_DA_PROVA_DA_CAMERA` | `1.0` | [blazesbot/core/memory.py:386](blazesbot/core/memory.py#L386) | — | Teto da espera pelo termômetro depois de uma escrita na câmera. |
| `TOLERANCIA_DA_POSE` | `0.001` | [blazesbot/core/memory.py:319](blazesbot/core/memory.py#L319) | — | Quanto cada campo da pose pode variar e ainda contar como certo. |
| `TOLERANCIA_DO_ANGULO` | `0.001` | [blazesbot/core/memory.py:368](blazesbot/core/memory.py#L368) | — | Quanto o ângulo pode variar e ainda contar como certo. |
| `VIDA_MAXIMA_DE_MOB` | `100` | [blazesbot/core/memory.py:579](blazesbot/core/memory.py#L579) | diagnostico_do_alvo.py | MOB VÁLIDO TEM VIDA MÁXIMA 100 -- e é assim que se sabe que é mob |
| `FAZENDO_NO_APP` | `'Estava farmando no ponto com a macro'` | [blazesbot/core/mortes.py:47](blazesbot/core/mortes.py#L47) | — | O APP não tem fases de cave: a macro roda num ponto só. |
| `FAZENDO_NO_APP_EM_COMBATE` | `'Estava em combate no ponto da macro'` | [blazesbot/core/mortes.py:48](blazesbot/core/mortes.py#L48) | — | — |
| `HC_ACTION` | `0` | [blazesbot/core/mouse_shield.py:126](blazesbot/core/mouse_shield.py#L126) | instrumentar_clique.py | — |
| `VALIDADE_DO_RETANGULO` | `2.0` | [blazesbot/core/mouse_shield.py:130](blazesbot/core/mouse_shield.py#L130) | — | Quanto tempo o retângulo da janela vale antes de ser relido. A janela do jogo |
| `WH_MOUSE_LL` | `14` | [blazesbot/core/mouse_shield.py:118](blazesbot/core/mouse_shield.py#L118) | gerente.py, instrumentar_clique.py, inputs.py | Constantes Win32 |
| `CRITICO_PADRAO` | `40` | [blazesbot/core/opcoes_da_fada_livre.py:21](blazesbot/core/opcoes_da_fada_livre.py#L21) | — | — |
| `CURAR_ABAIXO_PADRAO` | `80` | [blazesbot/core/opcoes_da_fada_livre.py:19](blazesbot/core/opcoes_da_fada_livre.py#L19) | — | Padrões do usuário (Q13, 01/12/2026). |
| `CURAR_ATE_PADRAO` | `100` | [blazesbot/core/opcoes_da_fada_livre.py:20](blazesbot/core/opcoes_da_fada_livre.py#L20) | — | — |
| `DISTANCIA_DING_YIN_PADRAO` | `26` | [blazesbot/core/opcoes_da_fada_livre.py:24](blazesbot/core/opcoes_da_fada_livre.py#L24) | — | — |
| `LEVANTAR_EM_PADRAO` | `30` | [blazesbot/core/opcoes_da_fada_livre.py:23](blazesbot/core/opcoes_da_fada_livre.py#L23) | — | — |
| `SENTAR_ABAIXO_PADRAO` | `10` | [blazesbot/core/opcoes_da_fada_livre.py:22](blazesbot/core/opcoes_da_fada_livre.py#L22) | — | — |
| `AOE_ATE_MANA_PADRAO` | `1` | [blazesbot/core/opcoes_do_damage.py:25](blazesbot/core/opcoes_do_damage.py#L25) | — | — |
| `ESPERA_DA_TECLA` | `0.1` | [blazesbot/core/opcoes_do_damage.py:31](blazesbot/core/opcoes_do_damage.py#L31) | luta.py, laco.py, fada_na_cave.py, luta_de_cave.py | Espera entre as teclas da volta de ataque. Subiu do `hollow/combate.py` em |
| `LURE_DISTANCIA_PADRAO` | `24` | [blazesbot/core/opcoes_do_damage.py:28](blazesbot/core/opcoes_do_damage.py#L28) | — | DR Lure: até quantos u o chefe pode ficar para o lure seguir o circuito. O 24 é |
| `POCAO_DE_MANA_PADRAO` | `20` | [blazesbot/core/opcoes_do_damage.py:24](blazesbot/core/opcoes_do_damage.py#L24) | — | — |
| `POCAO_DE_VIDA_PADRAO` | `30` | [blazesbot/core/opcoes_do_damage.py:23](blazesbot/core/opcoes_do_damage.py#L23) | — | Padrões anunciados ao usuário em 05/12/2026; a tela muda. O da vida fica acima |
| `NOME_DO_MODULO` | `'client.exe'` | [blazesbot/core/patch_do_cliente.py:147](blazesbot/core/patch_do_cliente.py#L147) | fps_do_cliente.py, queda_ao_acordar_a_tela.py, conferir_petbug.py | — |
| `PRAZO_MAXIMO` | `600.0` | [blazesbot/core/pausa_de_teste.py:35](blazesbot/core/pausa_de_teste.py#L35) | — | Teto do arrendamento, em segundos. Não é medição de jogo: é o limite de quanto |
| `CADENCIA_DAS_TENTATIVAS_DE_COMIDA` | `30.0` | [blazesbot/core/pet.py:394](blazesbot/core/pet.py#L394) | — | Entre duas TENTATIVAS de alimentar depois de o prazo estourar. |
| `LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS` | `15.0` | [blazesbot/core/pet.py:381](blazesbot/core/pet.py#L381) | combate.py | QUANTO ATRASO A REFEIÇÃO AGUENTA ANTES DE FURAR O VETO DA CAVE |
| `PASSO_DA_AMOSTRA_DA_VOLTA` | `0.25` | [blazesbot/core/pet.py:222](blazesbot/core/pet.py#L222) | — | — |
| `SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR` | `30.0` | [blazesbot/core/pet.py:202](blazesbot/core/pet.py#L202) | ui_do_jogo.py | QUANTO TEMPO NO MAPA ANTES DE ALIMENTAR -- o defeito de 15 e 16/09/2026 |
| `SEGUNDOS_PARA_A_COMIDA_SER_USADA` | `4.0` | [blazesbot/core/pet.py:161](blazesbot/core/pet.py#L161) | executor.py, fada_pet.py | 1,5 -> 4,0 EM 16/09/2026: O DEFEITO NUNCA FOI CONSERTADO, SÓ ENCURTADO |
| `BM_CLICK` | `245` | [blazesbot/core/petbug.py:184](blazesbot/core/petbug.py#L184) | — | — |
| `CLASSE_DO_BOTAO` | `'TButton'` | [blazesbot/core/petbug.py:170](blazesbot/core/petbug.py#L170) | — | Como o botão é reconhecido: classe e texto, medidos na janela real. |
| `CLASSE_DO_LOG` | `'TMemo'` | [blazesbot/core/petbug.py:173](blazesbot/core/petbug.py#L173) | — | O log do programa. |
| `FATIA_DA_ESPERA` | `0.25` | [blazesbot/core/petbug.py:236](blazesbot/core/petbug.py#L236) | context.py, cura_entre_bosses.py | — |
| `INTERVALO_MINIMO` | `30.0` | [blazesbot/core/petbug.py:227](blazesbot/core/petbug.py#L227) | ui_service.py, pet.py | Tempos |
| `PEDACO_DO_TITULO` | `'PetBug'` | [blazesbot/core/petbug.py:144](blazesbot/core/petbug.py#L144) | — | A JANELA É PROCURADA PELO PEDAÇO COMUM, e é isso que permite renomeá-la. |
| `SEGUNDOS_PARA_A_JANELA_ABRIR` | `10.0` | [blazesbot/core/petbug.py:230](blazesbot/core/petbug.py#L230) | — | Espera pela janela aparecer depois de lançar o programa. |
| `SEGUNDOS_PARA_O_LOG_CONFIRMAR` | `5.0` | [blazesbot/core/petbug.py:235](blazesbot/core/petbug.py#L235) | — | Espera pela confirmação no log depois do clique. |
| `SEGUNDOS_PARA_O_PROGRAMA_MORRER` | `3.0` | [blazesbot/core/petbug.py:233](blazesbot/core/petbug.py#L233) | — | Espera o processo antigo MORRER antes de abrir o novo. Curto: é um formulário |
| `TEXTO_DO_BOTAO` | `'Patch'` | [blazesbot/core/petbug.py:171](blazesbot/core/petbug.py#L171) | — | — |
| `DIRECOES_DA_FUGA` | `16` | [blazesbot/core/pocas_do_chao.py:52](blazesbot/core/pocas_do_chao.py#L52) | — | — |
| `DISTANCIA_DA_FUGA` | `10.0` | [blazesbot/core/pocas_do_chao.py:48](blazesbot/core/pocas_do_chao.py#L48) | — | Até onde a fuga anda, e quanto além do raio o ponto de chegada tem de ficar de |
| `FOLGA_DA_FUGA` | `2.0` | [blazesbot/core/pocas_do_chao.py:49](blazesbot/core/pocas_do_chao.py#L49) | — | — |
| `IDADE_MAXIMA_DA_POCA` | `15.0` | [blazesbot/core/pocas_do_chao.py:51](blazesbot/core/pocas_do_chao.py#L51) | — | As poças medidas viveram ~4 s e ~12 s; acima disto a entidade é fixa do mapa. |
| `JANELA_DA_VELOCIDADE` | `1.0` | [blazesbot/core/pocas_do_chao.py:62](blazesbot/core/pocas_do_chao.py#L62) | — | A velocidade do chefe sai do último segundo de leituras. |
| `PARADO_E_AOE` | `0.3` | [blazesbot/core/pocas_do_chao.py:60](blazesbot/core/pocas_do_chao.py#L60) | — | Parado por isto (s), o chefe pode estar soltando o AOE (golpe medido 1,2 s depois). |
| `RAIO_DA_ARENA` | `31.0` | [blazesbot/core/pocas_do_chao.py:55](blazesbot/core/pocas_do_chao.py#L55) | montagem.py | — |
| `RAIO_DA_POCA` | `6.0` | [blazesbot/core/pocas_do_chao.py:45](blazesbot/core/pocas_do_chao.py#L45) | laco.py, fuga.py | Usuário: "andando uns 6/7 u normalmente já sai". |
| `FOLGA_DO_SALTO` | `4.0` | [blazesbot/core/posicao.py:33](blazesbot/core/posicao.py#L33) | — | — |
| `RELEITURA_DO_PICO` | `0.03` | [blazesbot/core/posicao.py:28](blazesbot/core/posicao.py#L28) | — | Maior que o pico mais longo medido (14,4 ms) com folga de 2x. |
| `VELOCIDADE_MAXIMA` | `15.0` | [blazesbot/core/posicao.py:32](blazesbot/core/posicao.py#L32) | — | Montaria com a skill de velocidade: até 15 u/s (`core/trilha.py`). Mais 4 u de |
| `TETO_DA_BATIDA_SEGUNDOS` | `15.0` | [blazesbot/core/presenca_do_time.py:32](blazesbot/core/presenca_do_time.py#L32) | — | Quanto uma batida vale. A SAÍDA NORMAL NÃO ESPERA POR ELE: quem cai ou para |
| `CADENCIA_DO_VIGIA` | `10.0` | [blazesbot/core/queda_ao_acordar_a_tela.py:23](blazesbot/core/queda_ao_acordar_a_tela.py#L23) | luta.py, sentinela.py, fps_do_cliente.py | — |
| `DIAS_GUARDADOS` | `3` | [blazesbot/core/quedas.py:66](blazesbot/core/quedas.py#L66) | log_limitado.py, mortes.py, web_app.py | Por TEMPO, e não por contagem: a pergunta é "o que aconteceu essa noite", e |
| `FASE_DESCONHECIDA` | `'Estava começando a rodar'` | [blazesbot/core/quedas.py:135](blazesbot/core/quedas.py#L135) | — | — |
| `LINHAS_DE_LOG_GUARDADAS` | `20` | [blazesbot/core/quedas.py:77](blazesbot/core/quedas.py#L77) | — | Linhas de log guardadas por conta. NÃO aparecem na tela (ver `FASES`); vão |
| `MOTIVO_DESCONHECIDO` | `'O jogo parou de responder'` | [blazesbot/core/quedas.py:102](blazesbot/core/quedas.py#L102) | — | — |
| `MAXIMO_PELO_JOGO` | `20` | [blazesbot/core/raridade_do_item.py:46](blazesbot/core/raridade_do_item.py#L46) | — | Freio por limpeza, o mesmo número do caminho por imagem (`MAXIMO_DE_EXCLUSOES`). |
| `PASSO_DO_ITEM_SUMIR` | `0.05` | [blazesbot/core/raridade_do_item.py:49](blazesbot/core/raridade_do_item.py#L49) | bolsa_pela_memoria.py | — |
| `TETO_DO_ITEM_SUMIR` | `1.5` | [blazesbot/core/raridade_do_item.py:48](blazesbot/core/raridade_do_item.py#L48) | bolsa_pela_memoria.py | Teto para o item apagado sumir da bolsa; sai no instante em que some. |
| `DESLOCAMENTO_6139_PARA_6400` | `96` | [blazesbot/core/rebase.py:91](blazesbot/core/rebase.py#L91) | — | Deslocamento MEDIDO entre a versão antiga e a atual do cliente, em dois |
| `PACOTE` | `'blazesbot/'` | [blazesbot/core/recarga_ao_vivo.py:55](blazesbot/core/recarga_ao_vivo.py#L55) | combat.py, mapa_hh.py, pacote_de_coragem.py, supervisor.py, envio_de_conhecimento.py, __init__.py, empacotar.py, publicar.py | — |
| `PASSO_DA_FUNCAO_VIVA` | `0.5` | [blazesbot/core/recarga_ao_vivo.py:53](blazesbot/core/recarga_ao_vivo.py#L53) | — | — |
| `PASSO_DO_VIGIA` | `3.0` | [blazesbot/core/recarga_ao_vivo.py:51](blazesbot/core/recarga_ao_vivo.py#L51) | — | — |
| `TETO_DA_FUNCAO_VIVA` | `60.0` | [blazesbot/core/recarga_ao_vivo.py:52](blazesbot/core/recarga_ao_vivo.py#L52) | — | — |
| `DESLOCAMENTO_DA_LISTBOX_PADRAO` | `32` | [blazesbot/core/reciclagem_do_chat.py:52](blazesbot/core/reciclagem_do_chat.py#L52) | — | — |
| `DESLOCAMENTO_DO_GERENCIADOR` | `324` | [blazesbot/core/reciclagem_do_chat.py:51](blazesbot/core/reciclagem_do_chat.py#L51) | — | — |
| `RECICLAR_O_CHAT_A_CADA` | `60.0` | [blazesbot/core/reciclagem_do_chat.py:48](blazesbot/core/reciclagem_do_chat.py#L48) | entrar_na_cave.py, limpeza_de_timers.py | Cadência em todas as funções (Zelador e aba Entrar em cave). Usuário, |
| `VTABLE_DA_SLINE` | `15431424` | [blazesbot/core/reciclagem_do_chat.py:53](blazesbot/core/reciclagem_do_chat.py#L53) | — | — |
| `ARQUIVO_DO_PEDIDO` | `'data/dev/PEDIR_REINICIO'` | [blazesbot/core/reinicio_seguro.py:49](blazesbot/core/reinicio_seguro.py#L49) | — | O pedido de fora (o `reabrir` da `live-game-test`): cria este arquivo e espera |
| `ARQUIVO_PRONTO` | `'data/dev/PONTO_SEGURO_OK'` | [blazesbot/core/reinicio_seguro.py:50](blazesbot/core/reinicio_seguro.py#L50) | — | — |
| `PASSO_DA_ESPERA` | `1.0` | [blazesbot/core/reinicio_seguro.py:51](blazesbot/core/reinicio_seguro.py#L51) | deletador.py, ding_yin.py, laco.py, fada_reviver.py, luta_de_cave.py, morte.py, caixas_do_reviver.py | — |
| `TETO_DA_ESPERA` | `600.0` | [blazesbot/core/reinicio_seguro.py:45](blazesbot/core/reinicio_seguro.py#L45) | — | TETO (não medido, ajustável): de quanto em quanto a espera pelo ponto seguro |
| `EMPATE_ENTRE_VIZINHOS` | `8.0` | [blazesbot/core/rota.py:142](blazesbot/core/rota.py#L142) | — | Diferença de distância abaixo da qual dois waypoints VIZINHOS contam como |
| `NA_ROTA` | `12.0` | [blazesbot/core/rota.py:138](blazesbot/core/rota.py#L138) | mapa_bc.py, routine.py, mapa_hh.py, zones.py | Distância até o waypoint mais próximo abaixo da qual o personagem é considerado |
| `RAIO_DA_AREA` | `55.0` | [blazesbot/core/rota.py:132](blazesbot/core/rota.py#L132) | mapa_bc.py, routine.py | Distância máxima até um waypoint para aceitar a área dele como resposta. |
| `DIAS_RETIDOS` | `7` | [blazesbot/core/stats_diarias.py:61](blazesbot/core/stats_diarias.py#L61) | — | Quantos dias de histórico manter (hoje + os 6 anteriores = uma semana). |
| `ALCANCE_DA_FAY` | `7.0` | [blazesbot/core/stone_city.py:65](blazesbot/core/stone_city.py#L65) | ui_service.py, conversa_com_npc.py, entrada.py, fluxo.py | — |
| `COMANDO_DA_FAY_PARA_CLEAR_WATER_DAM` | `'traffic:Station?from=32&to=31'` | [blazesbot/core/stone_city.py:98](blazesbot/core/stone_city.py#L98) | fluxo.py, importar_dados_wbot.py | — |
| `COMANDO_DA_FAY_PARA_GHOST_DIN` | `'traffic:Station?from=32&to=29'` | [blazesbot/core/stone_city.py:97](blazesbot/core/stone_city.py#L97) | ui_service.py, importar_dados_wbot.py | O GHTTP de cada destino da Fay (o `hlink` do link do diálogo; o clique só faz |
| `COMANDO_DA_FAY_PARA_WEST_SUBURB` | `'traffic:Station?from=32&to=75'` | [blazesbot/core/stone_city.py:99](blazesbot/core/stone_city.py#L99) | entrada.py, importar_dados_wbot.py | — |
| `DISTANCIA_QUE_DESMENTE_O_NOME` | `600` | [blazesbot/core/stone_city.py:150](blazesbot/core/stone_city.py#L150) | — | O NOME PRESO EM "STONE CITY" (conta01, 23/11/2026 02:05): no MDV, em |
| `NOME_DE_STONE_CITY` | `'Stone City'` | [blazesbot/core/stone_city.py:124](blazesbot/core/stone_city.py#L124) | mapa_bc.py, caminho_do_jogo.py, mapa_hollow.py | — |
| `PRECISAO_NO_PONTO_DA_FAY` | `0` | [blazesbot/core/stone_city.py:111](blazesbot/core/stone_city.py#L111) | mapa_bc.py, ui_service.py, entrada.py, fluxo.py | Folga aceita para considerar que já se está no ponto de falar com ela: NENHUMA, |
| `SEGUNDOS_POR_TENTATIVA_NA_FAY` | `1.8` | [blazesbot/core/stone_city.py:115](blazesbot/core/stone_city.py#L115) | mapa_bc.py, ui_service.py, entrada.py, fluxo.py | — |
| `TENTATIVAS_DE_ENCOSTAR_NA_FAY` | `6` | [blazesbot/core/stone_city.py:114](blazesbot/core/stone_city.py#L114) | mapa_bc.py, ui_service.py, entrada.py, fluxo.py | Quantas vezes tentar encostar no ponto exato antes de desistir da viagem. |
| `X_DO_FIM_DO_MURO` | `173` | [blazesbot/core/stone_city.py:74](blazesbot/core/stone_city.py#L74) | — | O MURO ENTRE O RICH E A FAY (usuário, 28/11/2026: "vai e volta 3x"). A reta do |
| `X_MAXIMO_DENTRO_DA_CAVE` | `500` | [blazesbot/core/stone_city.py:132](blazesbot/core/stone_city.py#L132) | mapa_bc.py | O X MÁXIMO QUE PODE EXISTIR NUMA INSTÂNCIA. |
| `TENTATIVAS_DO_NOME` | `3` | [blazesbot/core/tab_pelo_jogo.py:43](blazesbot/core/tab_pelo_jogo.py#L43) | — | Perguntas sem resposta por alvo antes de ficar só com a memória. |
| `CASAS_DO_DESENHO` | `10` | [blazesbot/core/target_hybrid.py:116](blazesbot/core/target_hybrid.py#L116) | — | Casas do desenho da barra no log. |
| `FAIXA_PARA_OLHAR_O_MARCADOR` | `0.1` | [blazesbot/core/target_hybrid.py:105](blazesbot/core/target_hybrid.py#L105) | — | Abaixo desta fração de vida vale a pena procurar o `EnemyDead.png`. |
| `LIMIAR_VIDA_TELA` | `0.02` | [blazesbot/core/target_hybrid.py:94](blazesbot/core/target_hybrid.py#L94) | executor.py | Abaixo desta fração a barra conta como VAZIA. |
| `MAXIMO_DE_ACHADOS` | `12` | [blazesbot/core/target_hybrid.py:595](blazesbot/core/target_hybrid.py#L595) | — | Quantos endereços mostrar por id. Mais que isto vira parede de texto. |
| `PASSO_DA_CONFIRMACAO_DO_TAB` | `0.01` | [blazesbot/core/target_hybrid.py:708](blazesbot/core/target_hybrid.py#L708) | executor.py | De quanto em quanto tempo perguntar. A leitura do id e UM `read_int` (~1 us): |
| `TETO_PARA_O_ALVO_TROCAR` | `0.35` | [blazesbot/core/target_hybrid.py:703](blazesbot/core/target_hybrid.py#L703) | fada_dano.py, combate.py | Teto da espera. Passado isto, a tecla nao pegou -- insistir e trabalho do |
| `MAXIMO_DE_RELOGINS` | `2` | [blazesbot/core/teclado_mudo.py:125](blazesbot/core/teclado_mudo.py#L125) | — | Quantos relogins por teclado mudo antes de desistir e só gritar. |
| `SEGUNDOS_ATE_O_ESC` | `30.0` | [blazesbot/core/teclado_mudo.py:103](blazesbot/core/teclado_mudo.py#L103) | — | Quanto tempo as duas teclas precisam estar mudas antes de o ESC sair. |
| `SEGUNDOS_ATE_O_RELOGIN` | `300.0` | [blazesbot/core/teclado_mudo.py:114](blazesbot/core/teclado_mudo.py#L114) | — | Quanto tempo mudo até declarar queda e mandar relogar. |
| `SEGUNDOS_ENTRE_AVISOS` | `60.0` | [blazesbot/core/teclado_mudo.py:272](blazesbot/core/teclado_mudo.py#L272) | — | De quanto em quanto tempo o TAB MUDO volta a falar -- 06/09/2026. |
| `SEGUNDOS_ENTRE_RELOGINS` | `900.0` | [blazesbot/core/teclado_mudo.py:122](blazesbot/core/teclado_mudo.py#L122) | — | Espaço mínimo entre dois relogins automáticos por teclado mudo. |
| `TABS_SEM_RESPOSTA_PARA_AVISAR` | `2` | [blazesbot/core/teclado_mudo.py:280](blazesbot/core/teclado_mudo.py#L280) | — | O AVISO SÓ SAI A PARTIR DO 2º TAB SEGUIDO SEM RESPOSTA (16/11/2026). Medido em |
| `BIT_ESTADO_ANTERIOR` | `30` | [blazesbot/core/teclado_win32.py:61](blazesbot/core/teclado_win32.py#L61) | — | Bits do registro. Nomeados porque `1 << 30` solto no meio de uma expressão |
| `BIT_TRANSICAO` | `31` | [blazesbot/core/teclado_win32.py:62](blazesbot/core/teclado_win32.py#L62) | — | — |
| `MAPVK_VK_TO_VSC` | `0` | [blazesbot/core/teclado_win32.py:65](blazesbot/core/teclado_win32.py#L65) | — | `MAPVK_VK_TO_VSC`: traduz código virtual (lógico) para scan code (físico). |
| `QUALQUER` | `'*'` | [blazesbot/core/teclas_do_jogo.py:44](blazesbot/core/teclas_do_jogo.py#L44) | aceite_continuo.py, cura.py, executor.py, combate.py, congelamento.py, montagem.py, emprestimo.py, fada.py, laco.py, montagem.py, fada_montagem.py, mob_ocioso.py, login.py, login_states.py, rotina_de_cave.py, sozinho.py, supervisor.py, ui_do_jogo.py, config.py, resolucao.py, iniciar_exe.py | — |
| `BURACO_DO_AMOSTRADOR` | `0.2` | [blazesbot/core/trilha.py:58](blazesbot/core/trilha.py#L58) | — | Uma volta do amostrador mais longa que isto vira linha `buraco`: a thread |
| `PASSO_DA_AMOSTRA` | `0.05` | [blazesbot/core/trilha.py:52](blazesbot/core/trilha.py#L52) | registro_de_luta.py | 20 Hz. A leitura custa ~1 ms (`Navigator.position`, latência medida: mediana |
| `BASE_DA_IMAGEM` | `4194304` | [blazesbot/core/vazamento_do_chat.py:59](blazesbot/core/vazamento_do_chat.py#L59) | — | — |
| `BLOCOS_POR_LOTE` | `20000` | [blazesbot/core/vazamento_do_chat.py:77](blazesbot/core/vazamento_do_chat.py#L77) | — | — |
| `CAVE` | `15232980` | [blazesbot/core/vazamento_do_chat.py:61](blazesbot/core/vazamento_do_chat.py#L61) | combat.py, mapa_bc.py, routine.py, ui_service.py, vendor.py, caminho_do_jogo.py, combate.py, congelamento.py, context.py, corrida_na_rota.py, routine.py, entrar_na_cave.py, fada_na_cave.py, fila_da_rota.py, gerente.py, __init__.py, combate.py, mapa_hh.py, ponto_do_boss.py, routine.py, vendedor.py, conversa.py, fluxo.py, routine.py, mana_da_cave.py, navegacao.py, mapa_pcp.py, routine.py, rotina_de_cave.py, supervisor.py, team.py, ui_do_jogo.py, velocidade.py, vendedor.py, config.py, indice_de_tempos.py, inputs.py, pet.py, stone_city.py, gravar_cave.py, relatorio_da_rota.py, web_entrar_em_cave.py | — |
| `ENTRE_LOTES` | `0.05` | [blazesbot/core/vazamento_do_chat.py:79](blazesbot/core/vazamento_do_chat.py#L79) | — | — |
| `FREE` | `11377009` | [blazesbot/core/vazamento_do_chat.py:60](blazesbot/core/vazamento_do_chat.py#L60) | pick_mode.py | — |
| `MB_QUE_PEDE_LIMPEZA` | `1000` | [blazesbot/core/vazamento_do_chat.py:76](blazesbot/core/vazamento_do_chat.py#L76) | — | A limpeza roda uma vez por cliente, só no que vazou SEM o conserto (este bot o |
| `PEDACO` | `16777216` | [blazesbot/core/vazamento_do_chat.py:80](blazesbot/core/vazamento_do_chat.py#L80) | — | — |
| `TAMANHO_DO_BLOCO` | `88` | [blazesbot/core/vazamento_do_chat.py:67](blazesbot/core/vazamento_do_chat.py#L67) | — | — |
| `TENTATIVAS_DE_LIMPEZA` | `3` | [blazesbot/core/vazamento_do_chat.py:78](blazesbot/core/vazamento_do_chat.py#L78) | — | — |
| `TOPO_DA_MEMORIA` | `4294836224` | [blazesbot/core/vazamento_do_chat.py:81](blazesbot/core/vazamento_do_chat.py#L81) | — | — |
| `VTABLE_DO_VALOR` | `15417464` | [blazesbot/core/vazamento_do_chat.py:62](blazesbot/core/vazamento_do_chat.py#L62) | — | — |
| `CARIMBO_CONHECIDO` | `1787646638` | [blazesbot/core/versao_do_cliente.py:26](blazesbot/core/versao_do_cliente.py#L26) | — | Medidos no client.exe de 13.127.680 bytes (07/12/2026). |
| `TAMANHO_DA_IMAGEM` | `15835136` | [blazesbot/core/versao_do_cliente.py:27](blazesbot/core/versao_do_cliente.py#L27) | — | — |
| `BARRA_DO_ALVO_X0` | `466` | [blazesbot/core/vision/barra.py:52](blazesbot/core/vision/barra.py#L52) | __init__.py | A BARRA DO ALVO POR OFFSET FIXO -- medida pelo usuário em 25/08/2026 |
| `BARRA_DO_ALVO_X1` | `600` | [blazesbot/core/vision/barra.py:53](blazesbot/core/vision/barra.py#L53) | __init__.py | — |
| `BARRA_DO_ALVO_Y0` | `46` | [blazesbot/core/vision/barra.py:54](blazesbot/core/vision/barra.py#L54) | __init__.py | — |
| `BARRA_DO_ALVO_Y1` | `49` | [blazesbot/core/vision/barra.py:55](blazesbot/core/vision/barra.py#L55) | __init__.py | — |
| `MINIMO_RECONHECIDO_NA_FAIXA` | `0.7` | [blazesbot/core/vision/barra.py:65](blazesbot/core/vision/barra.py#L65) | __init__.py | A fração da faixa que precisa ser reconhecida (vida ou vazio) para a leitura |
| `PASSO_DA_AMOSTRAGEM_DO_QUADRO` | `8` | [blazesbot/core/vision/captura.py:38](blazesbot/core/vision/captura.py#L38) | __init__.py | De quantos em quantos pixels o `frame_is_blank` amostra o quadro. |
| `ALTURA_DA_BARRA` | `8` | [blazesbot/core/vision/marcadores.py:41](blazesbot/core/vision/marcadores.py#L41) | __init__.py, barra.py | — |
| `LARGURA_MINIMA_DA_BARRA` | `100` | [blazesbot/core/vision/marcadores.py:37](blazesbot/core/vision/marcadores.py#L37) | __init__.py, barra.py | Largura mínima da corrida azul para ela ser a barra de mana do alvo. Não é a |
| `LIMIAR_DA_FASE_2_DO_BOSS` | `0.92` | [blazesbot/core/vision/marcadores.py:234](blazesbot/core/vision/marcadores.py#L234) | combate.py, __init__.py | A SEGUNDA FASE DO BOSS, LIDA NA TELA. |
| `LIMIAR_DO_MARCADOR_DE_MORTE` | `0.85` | [blazesbot/core/vision/marcadores.py:78](blazesbot/core/vision/marcadores.py#L78) | __init__.py | Limiar do marcador de inimigo morto. Sprite pequeno (26x22) num quadro de UI, |
| `LIMIAR_DO_RETRATO_DO_ALVO` | `0.9` | [blazesbot/core/vision/marcadores.py:307](blazesbot/core/vision/marcadores.py#L307) | — | O RETRATO NO QUADRO DO ALVO. Medido em 27/10/2026 (conta01, covil da BC, 1024x768): |
| `LINHAS_ENTRE_HP_E_MP` | `7` | [blazesbot/core/vision/marcadores.py:40](blazesbot/core/vision/marcadores.py#L40) | __init__.py, barra.py | Distância da barra vermelha para a azul, em linhas, e altura da faixa. |
| `BRILHO_MINIMO_DO_TEXTO` | `200` | [blazesbot/core/vision/templates.py:312](blazesbot/core/vision/templates.py#L312) | — | TEXTO CLARO SOBRE JANELA TRANSLÚCIDA (13/10/2026). A lista de amigos e a |
| `DEFAULT_THRESHOLD` | `0.87` | [blazesbot/core/vision/templates.py:25](blazesbot/core/vision/templates.py#L25) | __init__.py, comparar_tolerancia.py | — |
| `PIXELS_MINIMOS_DE_TEXTO` | `5` | [blazesbot/core/vision/templates.py:313](blazesbot/core/vision/templates.py#L313) | — | — |
| `ALFA_MINIMO` | `50` | [blazesbot/core/vision/tolerancia.py:63](blazesbot/core/vision/tolerancia.py#L63) | — | Alfa abaixo disto é transparente. O binário usa 0x33 para escolher a âncora e |
| `BLOCO_DE_CANDIDATAS` | `512` | [blazesbot/core/vision/tolerancia.py:67](blazesbot/core/vision/tolerancia.py#L67) | — | Posições candidatas verificadas por vez: um bloco ocupa |
| `TOLERANCIA_POR_CANAL` | `32` | [blazesbot/core/vision/tolerancia.py:59](blazesbot/core/vision/tolerancia.py#L59) | — | \|dB\|, \|dG\|, \|dR\| <= 32 -- o `< 0x21` de `FUN_0053cb2c`. |
| `RAIO` | `40` | [blazesbot/core/vizinhanca.py:35](blazesbot/core/vizinhanca.py#L35) | mob_encostado.py, routine.py, sonda_da_flag.py | Raio, em unidades de jogo, do que conta como "em volta". |
| `ALCANCE_DO_AJUSTE_FINO` | `4.0` | [blazesbot/core/volta_ao_ponto.py:59](blazesbot/core/volta_ao_ponto.py#L59) | — | — |
| `MARGEM_DE_AFASTAMENTO` | `2.0` | [blazesbot/core/volta_ao_ponto.py:142](blazesbot/core/volta_ao_ponto.py#L142) | — | Quanto a distância pode SUBIR acima da melhor já vista antes de o clique ser |
| `PASSO_DA_CONFIRMACAO_DO_REPOUSO` | `0.2` | [blazesbot/core/volta_ao_ponto.py:152](blazesbot/core/volta_ao_ponto.py#L152) | — | Em posição perfeita, quanto o personagem tem de seguir no ponto para valer |
| `PIXELS_POR_UNIDADE_NO_AJUSTE_FINO` | `1.0` | [blazesbot/core/volta_ao_ponto.py:58](blazesbot/core/volta_ao_ponto.py#L58) | — | POSIÇÃO PERFEITA DO TIME -- 29/11/2026 (flag `app.posicao_perfeita`, do líder) |
| `RECLIQUES_POR_CAMINHADA` | `3` | [blazesbot/core/volta_ao_ponto.py:155](blazesbot/core/volta_ao_ponto.py#L155) | — | Teto de recliques por caminhada -- o reclique é repetição, não laço infinito. |
| `SEGUNDOS_PARA_CHEGAR` | `5.0` | [blazesbot/core/volta_ao_ponto.py:120](blazesbot/core/volta_ao_ponto.py#L120) | cura.py, executor.py, fada_montagem.py, coleira.py | Teto da caminhada de volta ao ponto. |
| `SEGUNDOS_SEM_PROGRESSO` | `0.6` | [blazesbot/core/volta_ao_ponto.py:148](blazesbot/core/volta_ao_ponto.py#L148) | — | Sem melhorar 1 unidade nesse tempo, o clique se perdeu (ou o trecho de um |
| `TOLERANCIA` | `1` | [blazesbot/core/volta_ao_ponto.py:37](blazesbot/core/volta_ao_ponto.py#L37) | executor.py | Quanto o personagem pode estar fora do ponto e ainda contar como "chegou". |
| `ALCANCE_DA_MIRA` | `16.0` | [blazesbot/core/zones.py:298](blazesbot/core/zones.py#L298) | — | Alcance útil da mira: ALCANCE_DO_MINIMAPA (17,6 u) menos 1,6 u de folga |
| `FOLGA_DA_LINHA` | `2.0` | [blazesbot/core/zones.py:308](blazesbot/core/zones.py#L308) | — | — |
| `MAP_DISTANCE_THRESHOLD` | `50` | [blazesbot/core/zones.py:224](blazesbot/core/zones.py#L224) | caminho_do_jogo.py, entrada.py, mapa_hh.py, navegacao.py, stone_city.py | Distância em unidades de coordenada a partir da qual vale usar o mapa-múndi |
| `MINIMAP_MAX_PIXELS` | `30` | [blazesbot/core/zones.py:220](blazesbot/core/zones.py#L220) | — | Deslocamento máximo, em pixels, a partir do centro do minimapa. Clique além |
| `MINIMAP_SCALE` | `1.7` | [blazesbot/core/zones.py:216](blazesbot/core/zones.py#L216) | zoom_do_minimapa.py, coords.py | Escala do minimapa: pixels por unidade de coordenada. |
| `MAXIMO_DE_CANDIDATOS` | `4000` | [blazesbot/tools/achar_happy_do_pet.py:85](blazesbot/tools/achar_happy_do_pet.py#L85) | — | Quantos candidatos levar adiante na varredura larga. Felicidade é 0..100: |
| `TAMANHO_DE_OBJETO` | `9216` | [blazesbot/tools/achar_happy_do_pet.py:77](blazesbot/tools/achar_happy_do_pet.py#L77) | — | Até onde procurar dentro de um objeto. Os objetos deste cliente que o projeto |
| `JANELA_DA_CAUSA` | `1.0` | [blazesbot/tools/analisar_trilha.py:45](blazesbot/tools/analisar_trilha.py#L45) | — | — |
| `LIMIAR_DA_PARADA` | `0.3` | [blazesbot/tools/analisar_trilha.py:42](blazesbot/tools/analisar_trilha.py#L42) | — | Parâmetros da ANÁLISE, não do bot (janela de leitura, não espera do jogo). |
| `LINHAS` | `15` | [blazesbot/tools/analisar_trilha.py:46](blazesbot/tools/analisar_trilha.py#L46) | cura.py, executor.py, fada_ociosa.py, config.py, alvo_que_reseta.py, estacoes_do_mundo.py, log_limitado.py, quedas.py, relatorio_de_latencia.py, viagem.py | — |
| `PASSO_DO_AO_VIVO` | `0.2` | [blazesbot/tools/analisar_trilha.py:48](blazesbot/tools/analisar_trilha.py#L48) | — | Entre perguntas ao arquivo no `--ao-vivo` ("tem linha nova?"); não é espera do jogo. |
| `VELOCIDADE_DE_PARADA` | `3.0` | [blazesbot/tools/analisar_trilha.py:44](blazesbot/tools/analisar_trilha.py#L44) | — | Menos da metade do trecho montado mais lento medido na BC (~8 u/s). |
| `LIMIAR_TOLERANCIA` | `0.9` | [blazesbot/tools/comparar_tolerancia.py:55](blazesbot/tools/comparar_tolerancia.py#L55) | — | O limiar mais usado no RaaskiBot (nome do alvo, Pickup All, Map). |
| `MAIOR_TEMPLATE_BYTES` | `60000` | [blazesbot/tools/empacotar.py:78](blazesbot/tools/empacotar.py#L78) | — | ponytail: corte por TAMANHO; um template legítimo acima disto sumiria do |
| `NOME` | `'BlazesBot'` | [blazesbot/tools/empacotar.py:53](blazesbot/tools/empacotar.py#L53) | aceitador_de_convite.py, alvo_parado.py, afericao_do_aliado.py, deletador.py, combat.py, localizacao.py, routine.py, combate.py, routine.py, viagem.py, deletador.py, dialogo_pela_memoria.py, ding_yin.py, bosses.py, mapa_hh.py, mob_ocioso.py, ponto_do_boss.py, routine.py, routine.py, login.py, login_lista.py, login_states.py, mira_por_nome.py, nomes_do_lixo.py, routine.py, retorno_a_cidade.py, rotina_de_cave.py, time_do_app.py, atualizador.py, calibracao.py, cronometro.py, entidades.py, historico.py, indice_de_tempos.py, injecao_de_texto.py, inputs.py, janelas_da_ui.py, log_limitado.py, lugares.py, memory.py, mortes.py, petbug.py, pocas_do_chao.py, recarga_ao_vivo.py, recarga_classificador.py, registro_de_mortes.py, stone_city.py, target_hybrid.py, templates.py, achar_happy_do_pet.py, importar_dados_wbot.py, publicar.py, relatorio_da_rota.py, sincronizar_nomes_do_lixo.py, vigiar_combate.py, vigiar_local.py, web_lixo.py | — |
| `CHUNK` | `1048576` | [blazesbot/tools/find_base.py:57](blazesbot/tools/find_base.py#L57) | — | — |
| `PASSO` | `0.5` | [blazesbot/tools/gravar_cave.py:34](blazesbot/tools/gravar_cave.py#L34) | routine.py, sonda_da_entrada.py, sonda_da_flag.py, entrada.py, mapa_hh.py, retorno_ao_spot.py, sonda_da_cura.py, supervisor.py, ui_do_jogo.py, vendedor.py, espera.py, indice_de_tempos.py, relatorio_de_latencia.py, ler_camera.py, vigiar_combate.py | — |
| `PASSO_LENTO` | `1.0` | [blazesbot/tools/gravar_cave.py:35](blazesbot/tools/gravar_cave.py#L35) | — | — |
| `LIMITE_DE_COORDENADA` | `1000000` | [blazesbot/tools/juntar_conhecimento.py:46](blazesbot/tools/juntar_conhecimento.py#L46) | — | Coordenada de mapa maior que isto é lixo (os mapas medidos vão a ~±3.000 u). |
| `MAXIMO_DE_GRADES` | `20` | [blazesbot/tools/juntar_conhecimento.py:51](blazesbot/tools/juntar_conhecimento.py#L51) | — | — |
| `MAXIMO_DE_LINHAS` | `200000` | [blazesbot/tools/juntar_conhecimento.py:52](blazesbot/tools/juntar_conhecimento.py#L52) | — | — |
| `TETO_DO_PEDIDO_A_CAIXA` | `120` | [blazesbot/tools/juntar_conhecimento.py:44](blazesbot/tools/juntar_conhecimento.py#L44) | — | — |
| `MUDOU` | `0.0005` | [blazesbot/tools/ler_camera.py:57](blazesbot/tools/ler_camera.py#L57) | afericao_do_aliado.py, executor.py, localizacao.py, routine.py, combate.py, context.py, lure.py, fada.py, leitura_do_slot.py, pick_mode.py, config.py, calibracao.py, memory.py, target_hybrid.py, trilha.py | O que conta como "mudou". Menor que isto é ruído de interpolação -- andando, o |
| `PASSO` | `0.25` | [blazesbot/tools/ler_camera.py:50](blazesbot/tools/ler_camera.py#L50) | routine.py, sonda_da_entrada.py, sonda_da_flag.py, entrada.py, mapa_hh.py, retorno_ao_spot.py, sonda_da_cura.py, supervisor.py, ui_do_jogo.py, vendedor.py, espera.py, indice_de_tempos.py, relatorio_de_latencia.py, gravar_cave.py, vigiar_combate.py | Cadência da leitura. Barata: são 8 leituras de 4 bytes por volta. |
| `SEGUNDOS_PADRAO` | `300.0` | [blazesbot/tools/ler_camera.py:53](blazesbot/tools/ler_camera.py#L53) | vigiar_combate.py | Teto padrão, para a ferramenta fechar sozinha se você esquecer dela aberta. |
| `EXATIDAO_MINIMA` | `0.95` | [blazesbot/tools/medir_a_rolha.py:34](blazesbot/tools/medir_a_rolha.py#L34) | — | — |
| `VENDAS_MINIMAS` | `30` | [blazesbot/tools/medir_a_rolha.py:33](blazesbot/tools/medir_a_rolha.py#L33) | — | — |
| `CONSISTENCIA_MINIMA` | `0.8` | [blazesbot/tools/medir_a_volta_do_pet.py:25](blazesbot/tools/medir_a_volta_do_pet.py#L25) | — | — |
| `TROCAS_MINIMAS` | `30` | [blazesbot/tools/medir_a_volta_do_pet.py:24](blazesbot/tools/medir_a_volta_do_pet.py#L24) | — | — |
| `CONGELAMENTOS_MINIMOS` | `30` | [blazesbot/tools/medir_o_congelamento.py:33](blazesbot/tools/medir_o_congelamento.py#L33) | — | — |
| `FALSAS_TOLERADAS` | `0.1` | [blazesbot/tools/medir_o_congelamento.py:34](blazesbot/tools/medir_o_congelamento.py#L34) | — | — |
| `PROCESSOS_DO_PORTAO` | `4` | [blazesbot/tools/portao_de_commit.py:55](blazesbot/tools/portao_de_commit.py#L55) | — | A suíte em N processos (73 s em série, 35 s em 4, com 8 contas), abaixo da prioridade |
| `TETO_DO_PORTAO_DE_COMMIT` | `300` | [blazesbot/tools/portao_de_commit.py:59](blazesbot/tools/portao_de_commit.py#L59) | — | O teto é a garantia de que um teste preso não segura o commit para sempre -- a |
| `TETO_DA_SAIDA` | `60.0` | [blazesbot/tools/relancar_o_bot.py:21](blazesbot/tools/relancar_o_bot.py#L21) | entrada.py | — |
| `DISTANCIA_PARA_CASAR` | `10` | [blazesbot/tools/relatorio_da_rota.py:50](blazesbot/tools/relatorio_da_rota.py#L50) | — | A tolerância da rota da cave é 7; a posição é lida depois do passo, com folga. |
| `LINHAS_DO_RELATORIO` | `12` | [blazesbot/tools/relatorio_da_rota.py:54](blazesbot/tools/relatorio_da_rota.py#L54) | — | — |
| `RAIO_DO_PONTO_QUENTE` | `25` | [blazesbot/tools/relatorio_da_rota.py:56](blazesbot/tools/relatorio_da_rota.py#L56) | — | Evento a mais que isto do waypoint mais próximo não é de rota nenhuma. |
| `VALIDADE_DO_PAR` | `300` | [blazesbot/tools/relatorio_da_rota.py:53](blazesbot/tools/relatorio_da_rota.py#L53) | — | Chegada mais velha que isto (segundos) já não diz em que par a conta está |
| `AMOSTRA_MINIMA` | `20` | [blazesbot/tools/relatorio_ia.py:47](blazesbot/tools/relatorio_ia.py#L47) | — | Filtros de LISTAGEM (não mudam o bot): amostra mínima e fração. |
| `FRACAO_DE_TETO_QUE_E_PROBLEMA` | `0.2` | [blazesbot/tools/relatorio_ia.py:48](blazesbot/tools/relatorio_ia.py#L48) | — | — |
| `FRACAO_DO_TETO_QUE_E_FOLGA` | `0.25` | [blazesbot/tools/relatorio_ia.py:49](blazesbot/tools/relatorio_ia.py#L49) | — | — |
| `LIMIAR_DO_VAI_E_VOLTA` | `20` | [blazesbot/tools/relatorio_ia.py:345](blazesbot/tools/relatorio_ia.py#L345) | — | VAI E VOLTA (P13 do plano do WBOT, 07/12/2026): dois pontos de log alternando |
| `LINHAS_POR_TABELA` | `15` | [blazesbot/tools/relatorio_ia.py:45](blazesbot/tools/relatorio_ia.py#L45) | — | — |
| `OFENSORES_NO_RELATORIO` | `30` | [blazesbot/tools/relatorio_ia.py:44](blazesbot/tools/relatorio_ia.py#L44) | — | — |
| `TETO_DE_OCORRENCIAS_NO_PESO` | `100` | [blazesbot/tools/relatorio_ia.py:43](blazesbot/tools/relatorio_ia.py#L43) | — | Teto das ocorrências de UM ponto na soma: um flood não esconde o resto. |
| `TOP_DE_ALERTAS` | `3` | [blazesbot/tools/verificar_rodada.py:46](blazesbot/tools/verificar_rodada.py#L46) | — | — |
| `PASSO` | `0.1` | [blazesbot/tools/vigiar_combate.py:48](blazesbot/tools/vigiar_combate.py#L48) | routine.py, sonda_da_entrada.py, sonda_da_flag.py, entrada.py, mapa_hh.py, retorno_ao_spot.py, sonda_da_cura.py, supervisor.py, ui_do_jogo.py, vendedor.py, espera.py, indice_de_tempos.py, relatorio_de_latencia.py, gravar_cave.py, ler_camera.py | Cadência da leitura. É memória pura -- algumas leituras de 4 bytes por volta, |
| `SEGUNDOS_ENTRE_ECOS` | `5.0` | [blazesbot/tools/vigiar_combate.py:58](blazesbot/tools/vigiar_combate.py#L58) | — | De quanto em quanto tempo repetir uma linha que NÃO mudou. |
| `SEGUNDOS_PADRAO` | `900.0` | [blazesbot/tools/vigiar_combate.py:51](blazesbot/tools/vigiar_combate.py#L51) | ler_camera.py | Teto padrão, para a ferramenta fechar sozinha se você esquecer dela aberta. |
| `PRAZO_DA_LEITURA` | `5.0` | [blazesbot/web_celular.py:33](blazesbot/web_celular.py#L33) | — | — |
| `TAMANHO_MAXIMO` | `2000` | [blazesbot/web_celular.py:32](blazesbot/web_celular.py#L32) | — | — |
| `CASAS_DE_ATAQUE` | `4` | [blazesbot/web_hollow.py:16](blazesbot/web_hollow.py#L16) | — | — |
| `MARCA_DO_ARQUIVO` | `'blazesbot-itens-do-deletador'` | [blazesbot/web_lixo.py:193](blazesbot/web_lixo.py#L193) | web_macro.py | LEVAR A SELEÇÃO PARA OUTRA CONTA — ou para outra máquina |
| `VERSAO_DO_ARQUIVO` | `1` | [blazesbot/web_lixo.py:194](blazesbot/web_lixo.py#L194) | web_macro.py | — |
| `MAX_LINHAS_GUARDADAS` | `12000` | [blazesbot/web_log.py:19](blazesbot/web_log.py#L19) | web_app.py | Linhas guardadas em memória para permitir refiltrar por conta. |
| `MARCA_DO_ARQUIVO` | `'blazesbot-macro-app'` | [blazesbot/web_macro.py:12](blazesbot/web_macro.py#L12) | web_lixo.py | — |
| `VERSAO_DO_ARQUIVO` | `1` | [blazesbot/web_macro.py:13](blazesbot/web_macro.py#L13) | web_lixo.py | — |
