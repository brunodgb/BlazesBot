# Ponteiros e offsets de memória do cliente

## 1. O que é e como manter

Catálogo de todo ponteiro, offset e endereço fixo do `client.exe` que o BlazesBot
usa ou que o FaustoBot conhece: o que significa, de onde vem e por onde passa até
virar decisão do bot.

**Regra de manutenção:** todo ponteiro descoberto ou posto em uso entra aqui no
mesmo passo, com o caminho (definição, leitor, consumidor) e as decisões que
dependem dele. Número novo continua precisando de medição: ver
`docs/decisoes/memoria-primeiro.md`.

**Como este arquivo nasceu:** gerado em 09/11/2026 a partir de um inventário
item a item dos dois códigos. As linhas citadas valem para aquela data; confira
a linha atual no código antes de confiar nela.

### Convenções

- **Base:** o `client.exe` é carregado sem ASLR em `0x00400000`. Um RVA `R` fica
  em `0x00400000 + R` (exemplo: `0x00D4514C` vira `0x0114514C`).
- **Absoluto:** endereço já somado à base, sempre escrito com oito dígitos.
- **Cadeia:** `[A] +X,+Y` lê o ponteiro em `A`, soma `X`, lê o ponteiro ali e soma
  `Y`. `[A]` significa "o valor lido em A"; o último elo é o campo, não é
  desreferenciado.
- **Rebase `+0x60`:** os estáticos andaram `+0x60` na atualização do cliente (de
  `0x0115CB20` para `0x0115CB80`, por exemplo). Endereço herdado que não responde
  se testa com `+0x60` antes de ser descartado; `core/rebase.py` escolhe entre o
  atual e o candidato.
- **Estado:** cada entrada traz uma etiqueta seguida do texto integral do
  inventário.
  - `vivo`: lido no cliente atual, com uso ou medição.
  - `morto`: não responde mais, foi substituído ou ficou como histórico.
  - `não medido`: documentado, hipótese ou sem consumidor; não sustenta decisão.
  - `ver texto`: o inventário traz uma ressalva; leia o texto da entrada.
- **Escrita:** `sim` quando o bot grava nesse endereço.

### Procedência

- **BlazesBot:** caminhos relativos à raiz deste repositório.
- **FaustoBot:** caminhos relativos a `D:\Versoes do Bot\FaustoBot`. É código
  testado no jogo, conforme `CONTINUAR-NO-CLAUDE-CODE.md`, seção 7.2. Onde os dois
  bots têm número diferente para a mesma coisa, confira o valor vivo no cliente
  antes de escolher: a diferença pode ser medição própria do BlazesBot.
- Entradas unidas têm o mesmo conceito nos dois bots, mesmo quando o offset escrito
  difere; a tabela da entrada mostra o de cada lado.

## 2. Índice por objeto

### Jogador

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [jog-01](#jog-01) | PLAYER_BASE (PLAYER_BASE_RVA 0x00D4514C) = PlayerPointer | 0x0114514C | BlazesBot + FaustoBot | vivo |
| [jog-02](#jog-02) | OFF_NAME = PlayerName (EntityName) | [0x0114514C]+0xBC (jogador); entidade+0xBC | BlazesBot + FaustoBot | vivo |
| [jog-03](#jog-03) | Entidade+0xCC/+0xD0 (tamanho/capacidade do nome) = EntityNameLength = EntityNameCapacity | +0xCC,+0xD0 | BlazesBot + FaustoBot | vivo |
| [jog-04](#jog-04) | OFF_X = PlayerX | [0x0114514C]++0x810 (jogador); entidade++0x810 | BlazesBot + FaustoBot | vivo |
| [jog-05](#jog-05) | OFF_Y = PlayerY | [0x0114514C]++0x814 (jogador); entidade++0x814 | BlazesBot + FaustoBot | vivo |
| [jog-06](#jog-06) | OFF_HP = PlayerHp | [0x0114514C]+0x3B8 (jogador); entidade+0x3B8 | BlazesBot + FaustoBot | vivo |
| [jog-07](#jog-07) | OFF_MP = PlayerMp | [0x0114514C]+0x3BC | BlazesBot + FaustoBot | vivo |
| [jog-08](#jog-08) | OFF_LEVEL = PlayerLevel (EntityLevel) | [0x0114514C]+0x3C4 (jogador); entidade+0x3C4 | BlazesBot + FaustoBot | vivo |
| [jog-09](#jog-09) | OFF_MAX_MP = PlayerBaseMp | [0x0114514C]+0x6EC | BlazesBot + FaustoBot | vivo |
| [jog-10](#jog-10) | OFF_MP_BUFF = PlayerBuffMp | [0x0114514C]+0x6F0 | BlazesBot + FaustoBot | vivo |
| [jog-11](#jog-11) | OFF_MAX_HP = PlayerBaseHp | [0x0114514C]+0xDC (jogador); entidade+0xDC | BlazesBot + FaustoBot | vivo |
| [jog-12](#jog-12) | OFF_HP_BUFF = PlayerBuffHp | [0x0114514C]+0xE0 | BlazesBot + FaustoBot | vivo |
| [jog-13](#jog-13) | OFF_HP_PLUS = PlayerPercentHp | [0x0114514C]+0xE4 | BlazesBot + FaustoBot | vivo |
| [jog-14](#jog-14) | OFF_CLASSE = PlayerClass | [0x0114514C]+0xF4 (jogador); entidade+0xF4 | BlazesBot + FaustoBot | ver texto/vivo |
| [jog-15](#jog-15) | OFF_BATTLE = PlayerBattleStatus | [0x0114514C]+0x854 | BlazesBot + FaustoBot | vivo |
| [jog-16](#jog-16) | OFF_SIT (SIT_VALUE=200) = PlayerRegenPercent | [0x0114514C]+0x290 | BlazesBot + FaustoBot | vivo |
| [jog-16b](#acao-atual-sentado-pela-tecla-x) | OFF_ACAO_ATUAL = ação atual (sentado) | [[[0x0114514C]+0x8C0]+8]+8 (byte; 2 = sentado) | BlazesBot (do WBOT) | vivo, decide o `is_sitting` |
| [jog-17](#jog-17) | OFF_MOUNT = PlayerMountId | [0x0114514C]+0x8B0 | BlazesBot + FaustoBot | vivo |
| [jog-18](#jog-18) | OFF_ACAO = PlayerAction | [0x0114514C]+0xED0 | BlazesBot + FaustoBot | ver texto/vivo |
| [jog-19](#jog-19) | OFF_GOLD = PlayerMoney | [0x0114514C]+0x410 | BlazesBot + FaustoBot | vivo |
| [jog-20](#jog-20) | PositionScale | n/a (constante de compilacao: 20f) | FaustoBot | vivo |
| [jog-21](#jog-21) | PlayerMoveSpeed | 0x0114514C -> [ptr]+0x254 (objeto do personagem = *(uint*)0x0114514C) | FaustoBot | não medido |
| [jog-22](#jog-22) | PlayerBreakPoint | 0x0114514C -> [ptr]+0x3E0 (objeto do personagem = *(uint*)0x0114514C) | FaustoBot | vivo |
| [jog-23](#jog-23) | PlayerSinPassive | 0x0114514C -> [ptr]+0x3E4 (objeto do personagem = *(uint*)0x0114514C) | FaustoBot | vivo |
| [jog-24](#jog-24) | JANELA_DE_COMBATE (battle_window) | [0x0114514C]+0x844..+0x864 | BlazesBot | não medido |
| [jog-25](#jog-25) | OFF_XP | [0x0114514C]+0x3C8 | BlazesBot | não medido |
| [jog-26](#jog-26) | OFF_XP_SECUNDARIA | [0x0114514C]+0x3CC | BlazesBot | não medido |
| [jog-27](#jog-27) | OFF_RELOGIO_MS | [0x0114514C]+0x85C | BlazesBot | não medido |
| [jog-28](#jog-28) | ESPELHO_DELTA | n/a (deslocamento +0x3A0) | BlazesBot | ver texto |
| [jog-29](#jog-29) | OFF_HP_ESPELHO | [0x0114514C]+0x758 | BlazesBot | vivo |
| [jog-30](#jog-30) | OFF_MP_ESPELHO | [0x0114514C]+0x75C | BlazesBot | não medido |
| [jog-31](#jog-31) | OFF_XP_ESPELHO | [0x0114514C]+0x768 | BlazesBot | não medido |
| [jog-32](#jog-32) | OFF_GOLD_ESPELHO | [0x0114514C]+0x7B0 | BlazesBot | não medido |
| [jog-33](#jog-33) | ADDR_BUFF_COUNT_RVA | 0x01020980 | BlazesBot | ver texto |
| [jog-34](#jog-34) | OFF_BUFF_COUNT | [0x01020980] +0xCBC | BlazesBot | ver texto |

### Alvo

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [alv-01](#alv-01) | ADDR_TARGET_ID = TargetId | 0x0115CB80 | BlazesBot + FaustoBot | vivo |
| [alv-02](#alv-02) | ADDR_TARGET_ID legado (GhostBot) | 0x0115CB20 | BlazesBot | morto |
| [alv-03](#alv-03) | Slot de seleção visual 0x0107C714 | 0x0107C714 | BlazesBot | morto |
| [alv-04](#alv-04) | Slot de seleção visual 0x0107C79C | 0x0107C79C | BlazesBot | morto |
| [alv-05](#alv-05) | Slot de seleção visual 0x0107C8FC | 0x0107C8FC | BlazesBot | morto |
| [alv-06](#alv-06) | Slot de seleção visual 0x0107C71C | 0x0107C71C | BlazesBot | morto |
| [alv-07](#alv-07) | Slot de seleção visual 0x0107C948 | 0x0107C948 | BlazesBot | morto |
| [alv-08](#alv-08) | Slot de seleção visual 0x0107C758 | 0x0107C758 | BlazesBot | morto |
| [alv-09](#alv-09) | Slot de seleção visual 0x0107C998 | 0x0107C998 | BlazesBot | morto |
| [alv-10](#alv-10) | jogador+0x808 (ponteiro de seleção legado) | +0x808 | BlazesBot | ver texto |
| [alv-11](#alv-11) | jogador+0x80C (ponteiro legado = pet) | +0x80C | BlazesBot | morto |
| [alv-12](#alv-12) | jogador+0x868 (candidato +0x60 de 0x808) | +0x868 | BlazesBot | ver texto |
| [alv-13](#alv-13) | jogador+0x86C (candidato +0x60 de 0x80C) | +0x86C | BlazesBot | ver texto |
| [alv-14](#alv-14) | jogador+0x9A4 ('varredura:0x9a4') | +0x9A4 | BlazesBot | ver texto |

### Entidades

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [ent-01](#ent-01) | OFF_ENTITY_ID = EntityId | entidade+0x8 (jogador: [0x0114514C]+0x8) | BlazesBot + FaustoBot | vivo |
| [ent-02](#ent-02) | Entidade+0xC bit0 (sou eu) = EntityFlags | +0xC bit0 | BlazesBot + FaustoBot | vivo |
| [ent-03](#ent-03) | VTABLE_JOGADOR = VTableGameUser | 0x00E8C0D4 | BlazesBot + FaustoBot | vivo |
| [ent-04](#ent-04) | VTABLE_NPC = VTableGameNpc | 0x00E9FE44 | BlazesBot + FaustoBot | vivo |
| [ent-05](#ent-05) | GERENCIADOR (lista de entidades) = P_GERENTE = EntityManagerPointer | 0x01144BEC | BlazesBot + FaustoBot | vivo |
| [ent-06](#ent-06) | CABECA_DA_LISTA = EntityListHead | gerente+0x160 | BlazesBot + FaustoBot | vivo |
| [ent-07](#ent-07) | OFF_TAMANHO_DA_ARVORE = EntityListCount | gerente+0x164 | BlazesBot + FaustoBot | vivo |
| [ent-08](#ent-08) | Nó da lista (+0 próximo, +8 id, +0xC entidade) = EntityNodeNext = EntityNodeId = EntityNodeValue | +0x0,+0x8,+0xC | BlazesBot + FaustoBot | vivo |
| [ent-09](#ent-09) | EntityVTable | +0x00 | FaustoBot | vivo |
| [ent-10](#ent-10) | EntityListReset Address (area 0x48 bytes) | 0x0107C710 | FaustoBot | vivo |
| [ent-11](#ent-11) | ADDR_ENTITY_SCAN_BASE | 0x0107C6B0 | BlazesBot | vivo |
| [ent-12](#ent-12) | LIMITE_DE_ENTIDADES | — | BlazesBot | vivo |

### Time

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [tim-01](#tim-01) | ADDR_TEAM = TeamPointer | 0x0106D388 | BlazesBot + FaustoBot | vivo |
| [tim-02](#tim-02) | OFF_TAMANHO_DO_TIME / OFF_TEAM_SIZE = TeamSize | [ADDR_TEAM] +0x3D8 | BlazesBot + FaustoBot | vivo |
| [tim-03](#tim-03) | OFF_PRIMEIRO_MEMBRO = TeamFirstMember | [ADDR_TEAM] +0x144 | BlazesBot + FaustoBot | vivo |
| [tim-04](#tim-04) | PASSO_ENTRE_MEMBROS = TeamMemberSize | passo 0x88 (constante PASSO_ENTRE_MEMBROS) | BlazesBot + FaustoBot | vivo |
| [tim-05](#tim-05) | OFF_MEMBRO_HP = MemberMaxHp | membro +0x34 | BlazesBot + FaustoBot | ver texto/vivo |
| [tim-06](#tim-06) | OFF_MEMBRO_MANA_MAXIMA = MemberMaxMp | membro +0x3C | BlazesBot + FaustoBot | ver texto/vivo |
| [tim-07](#tim-07) | TeamMaxMembers | 5 | FaustoBot | vivo |
| [tim-08](#tim-08) | MemberName | membro+0x08 | FaustoBot | vivo |
| [tim-09](#tim-09) | MemberX | membro+0x5C | FaustoBot | vivo |
| [tim-10](#tim-10) | MemberY | membro+0x60 | FaustoBot | vivo |
| [tim-11](#tim-11) | MemberMarker | membro+0x7C | FaustoBot | vivo |
| [tim-12](#tim-12) | MemberMarkerValue | 0x00E9EB5C | FaustoBot | vivo |
| [tim-13](#tim-13) | ADDR_TEAM_SIZE (seletor) | 0x0106D328 | BlazesBot | ver texto |
| [tim-14](#tim-14) | OFF_MEMBRO_NIVEL | membro +0x42 | BlazesBot | ver texto |

### Câmera

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [cam-01](#cam-01) | ADDR_CAMERA_VIVA = CameraPointer | 0x01170054 | BlazesBot + FaustoBot | vivo |
| [cam-02](#cam-02) | CAM+0x5C rotação = CameraYaw | [0x01170054]+0x5C | BlazesBot + FaustoBot | ver texto/vivo |
| [cam-03](#cam-03) | CAM+0x60 ângulo = CameraPitch | [0x01170054]+0x60 | BlazesBot + FaustoBot | vivo |
| [cam-04](#cam-04) | CAM+0x64 zoom = CameraDistanceCurrent | [0x01170054]+0x64 | BlazesBot + FaustoBot | vivo |
| [cam-05](#cam-05) | CAM+0x68 zoom desejado = CameraDistance | [0x01170054]+0x68 | BlazesBot + FaustoBot | ver texto/vivo |
| [cam-06](#cam-06) | ADDR_CAMERA | 0x0116FFF4 | BlazesBot | morto |
| [cam-07](#cam-07) | ADDR_ANGULO_DA_CAMERA (termômetro) | 0x0116339C | BlazesBot | ver texto |

### Interface e janelas

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [int-01](#int-01) | ADDR_MODAL = LoginErrorUnverified | 0x012CE35C | BlazesBot + FaustoBot | morto/ver texto |
| [int-02](#int-02) | ADDR_QUEUE = LoginQueueUnverified | 0x011BDF1C | BlazesBot + FaustoBot | morto/vivo |
| [int-03](#int-03) | janela_de_quest: controle layWorld.frmTaskEx.edtTest = CAMPO_DO_DOCUMENTO = QuestWindow ControlName + DocField | — | BlazesBot + FaustoBot | não medido/vivo |
| [int-04](#int-04) | VTABLE_DO_DOCUMENTO = DocVtable | 0x00ED77AC | BlazesBot + FaustoBot | não medido/vivo |
| [int-05](#int-05) | Documento/linha/item de quest = Quest doc: lista de linhas/itens | +0xC; +0,+0x10,+0x14; +0,+0x18 | BlazesBot + FaustoBot | não medido/vivo |
| [int-06](#int-06) | UiPointer | 0x012DB924 | FaustoBot | vivo |
| [int-07](#int-07) | ConfirmBoxField | [client+0xEDB924]+0x100 | FaustoBot | vivo |
| [int-08](#int-08) | InviteIconName + FlagsField | holder(std::string do nome)+0x34 | FaustoBot | vivo |
| [int-09](#int-09) | Candidato +0x60 do modal | 0x012CE3BC | BlazesBot | não medido |
| [int-10](#int-10) | ADDR_LOOT_WINDOW | 0x0105B958 | BlazesBot | ver texto |
| [int-11](#int-11) | Candidato +0x60 da janela de loot | 0x0105B9B8 | BlazesBot | não medido |
| [int-12](#int-12) | ADDR_NOTIFICATION | 0x0117097C | BlazesBot | morto |
| [int-13](#int-13) | ADDR_F12_PRESO | 0x0115CB88 | BlazesBot | vivo |
| [int-14](#int-14) | ADDR_F12_PRESO_SEGUNDA | 0x011636BC | BlazesBot | vivo |
| [int-15](#int-15) | ADDR_SYSTEM_MENU (SYSTEM_MENU_VALUE) | 0x012DC1F5 | BlazesBot | ver texto |
| [int-16](#int-16) | ADDR_UI_ROOT | 0x012CE340 | BlazesBot | vivo |
| [int-17](#int-17) | ADDR_DIALOG_ROOT | 0x0117B2DC | BlazesBot | vivo |
| [int-18](#int-18) | CHAIN_DIALOG | +0x70,+0x56C,+0xC,+0x4,+0x42C,+0x1F8,+0x240 | BlazesBot | vivo |
| [int-19](#int-19) | ADDR_QUEST_ABERTO | 0x012D0C78 | BlazesBot | vivo |
| [int-20](#int-20) | ADDR_PAINEL_ABERTO | 0x012CE3D8 | BlazesBot | vivo |
| [int-21](#int-21) | ADDR_PAINEL_SEGUNDA_FENDA | 0x012CE3E0 | BlazesBot | ver texto |
| [int-22](#int-22) | VTABLE_DA_JANELA | 0x00F33CC4 | BlazesBot | vivo |
| [int-23](#int-23) | CAMPO_DO_NOME | +0x20C | BlazesBot | vivo |
| [int-24](#int-24) | CAMPO_DO_RELOGIO | +0x33C | BlazesBot | vivo |
| [int-25](#int-25) | Janela+0x27C (retângulo) | +0x27C | BlazesBot | ver texto |
| [int-26](#int-26) | Janela+0x240 bit0 / +0x8 / 0x12CE3D8 | +0x240 bit0; +0x8; estático 0x012CE3D8 | BlazesBot | morto |
| [int-27](#int-27) | medicao_do_dialogo 0x4187 | 0x00004187 | BlazesBot | não medido |
| [int-28](#int-28) | ADDR_SURROUNDINGS (seletor) | 0x012CE2DC | BlazesBot | ver texto |
| [int-29](#int-29) | CHAIN_SURROUNDINGS | +0x18,+0x8C,+0x3C | BlazesBot | não medido |
| [int-30](#int-30) | OFF_SURROUNDINGS_TEXT | +0x64 | BlazesBot | ver texto |
| [int-31](#int-31) | ADDR_SUR_ROOT / CHAIN_SUR_FIRST / OFF_SUR_TEXT | 0x012CE2DC | BlazesBot | morto |

### Mapa

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [map-01](#map-01) | Cursor do mapa grande (string 'x,y') = MapCursorTextPointer = MapCursorTextChain | — | BlazesBot + FaustoBot | vivo |
| [map-02](#map-02) | PlayerSceneHolder | [[[[jogador+0x7F8]+0x14C]+0x10C]+0xEC]+0x14 (primeiro elo le jogador+… | FaustoBot | vivo |
| [map-03](#map-03) | SceneClass | [jogador+0x7F8]+0x14C | FaustoBot | vivo |
| [map-04](#map-04) | SceneAreaUser | SSceneClass+0x10C | FaustoBot | vivo |
| [map-05](#map-05) | AreaUserCurrent | AreaUser+0xEC | FaustoBot | vivo |
| [map-06](#map-06) | AreaName (+tamanho +0x24, capacidade +0x28) | area+0x14 / +0x24 / +0x28 | FaustoBot | vivo |
| [map-07](#map-07) | Docs: BlsScene (grade andavel) | 0x01020008 (mascara de parede, dado estatico) | FaustoBot | não medido |
| [map-08](#map-08) | CHAIN_LOCATION | 0x0114514C (PLAYER_BASE_RVA 0x00D4514C + IMAGE_BASE; o comentario em … | BlazesBot | vivo |
| [map-09](#map-09) | OFF_LOCATION_TEXT | +0x44C | BlazesBot | vivo |
| [map-10](#map-10) | NOME_DA_JANELA 'layWorld.frmWorldMapEx' | — | BlazesBot | vivo |

### Venda e bolsa

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [ven-01](#ven-01) | PlayerBagItems | 0 (sem campo) | FaustoBot | morto |
| [ven-02](#ven-02) | SellListPointer | 0x010738F8 | FaustoBot | vivo |
| [ven-03](#ven-03) | SellListCount | [client+0xC738F8]+0x7EC | FaustoBot | vivo |
| [ven-04](#ven-04) | CHAIN_BAG_OPEN | [0x012CE340] +0x18,+0x5C4,+0x0,+0xC,+0x1F8,+0x42C,+0xBA0 | BlazesBot | vivo |
| [ven-05](#ven-05) | CHAIN_BAG_1 | [0x0114514C] +0x838,+0xC4,+0x0,+0x8,+0x10 | BlazesBot | vivo |
| [ven-06](#ven-06) | CHAIN_BAG_2 | [0x0114514C] +0x838,+0xC4,+0x4,+0x8,+0x10 | BlazesBot | vivo |
| [ven-07](#ven-07) | CHAIN_BAG_3 | [0x0114514C] +0x838,+0xC4,+0x8,+0x8,+0x10 | BlazesBot | vivo |

### Pet

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [pet-01](#pet-01) | OFF_DONO_DO_PET = NpcOwnerId | +0xFAC | BlazesBot + FaustoBot | vivo |
| [pet-02](#pet-02) | OFF_PET_ACTIVE = OFF_PET_DO_DONO (+0x10A8) = PlayerPetId | [0x0114514C]+0x10A8 | BlazesBot + FaustoBot | morto/vivo |
| [pet-03](#pet-03) | SITIO_GUARDAR (Fix 1) = Assinatura Fix 1 = PetFix Fix 1 | 0x009CFA0B | BlazesBot + FaustoBot | vivo |
| [pet-04](#pet-04) | FIX 2 (limpar) RVA 0x057A02 = PetFix Fix 2 | 0x00457A02 | BlazesBot + FaustoBot | vivo |
| [pet-05](#pet-05) | FIX 3 (sair_do_mundo) RVA 0x04B897 = PetFix Fix 3 | 0x0044B897 | BlazesBot + FaustoBot | ver texto/vivo |
| [pet-06](#pet-06) | ANCORA_CONHECIDA (felicidade do pet) | 0x2DC83FDC | BlazesBot | morto |
| [pet-07](#pet-07) | OFF_DA_FELICIDADE | +0x17 | BlazesBot | ver texto |
| [pet-08](#pet-08) | P_CENA | 0x0113FC14 | BlazesBot | vivo |
| [pet-09](#pet-09) | VT_CENA | 0x00ED8FA4 | BlazesBot | vivo |
| [pet-10](#pet-10) | SITIO_PET_SAI | 0x009CFAF1 | BlazesBot | vivo |
| [pet-11](#pet-11) | SITIO_PET_SAI_ID | 0x009CFB0A | BlazesBot | vivo |
| [pet-12](#pet-12) | SITIO_DONO_SAI | 0x009D00DF | BlazesBot | vivo |
| [pet-13](#pet-13) | SITIO_DONO_SAI_ID | 0x009D00FF | BlazesBot | vivo |
| [pet-14](#pet-14) | GANCHO_DO_QUADRO | 0x00B35DC0 | BlazesBot | vivo |
| [pet-15](#pet-15) | LOOKUP_ENTIDADE | 0x0047D460 | BlazesBot | vivo |
| [pet-16](#pet-16) | REMOVE_ENTIDADE | 0x009D0030 | BlazesBot | vivo |
| [pet-17](#pet-17) | HP_DE_PET | — | BlazesBot | vivo |
| [pet-18](#pet-18) | Cave PETCLEAN (MARCA) | C_LIMPEZA 0, C_GUARDAR 0x400, C_BUSCAR_EDI 0x500, C_BUSCAR_ESI 0x600;… | BlazesBot | ver texto |
| [pet-19](#pet-19) | core/petbug.py (sem ponteiro de memória) | — | BlazesBot | ver texto |

### Timers e patches

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [tmr-01](#tmr-01) | ADDR_FPS_METODO_DE_QUADRO = FrameLimit.MethodSignature | 0x00B28160 | BlazesBot + FaustoBot | vivo |
| [tmr-02](#tmr-02) | ADDR_FPS_VTABLE = FrameLimit vtable da classe | 0x00F24974 | BlazesBot + FaustoBot | vivo |
| [tmr-03](#tmr-03) | OFF_MS_DO_QUADRO = FrameLimit IntervalOffset | +0x3C | BlazesBot + FaustoBot | vivo |
| [tmr-04](#tmr-04) | OFF_VIVO = FrameLimit CheckOffset | +0x15C | BlazesBot + FaustoBot | vivo |
| [tmr-05](#tmr-05) | ADDR_FPS_CONSTRUTOR = FrameLimit construtor (CtorHead/CtorTail) | 0x00B1DE98 (inicio do mov, 13 bytes); o imm32 gravado fica em 0x00B1D… | BlazesBot + FaustoBot | vivo |
| [tmr-06](#tmr-06) | ADDR_DONO (limpeza de timers) = TimerListCleanup OwnerPointer | 0x0117B2D8 | BlazesBot + FaustoBot | vivo |
| [tmr-07](#tmr-07) | OFF_LISTA_NO_DONO = TimerListCleanup ListInOwner | dono+0xC8 | BlazesBot + FaustoBot | vivo |
| [tmr-08](#tmr-08) | RVA_METODO + ASSINATURA_METODO = TimerListCleanup ListMethod (assinatura) | 0x00A807E0 | BlazesBot + FaustoBot | vivo |
| [tmr-09](#tmr-09) | RVA_CHAMADA + ASSINATURA_CHAMADA = TimerListCleanup ListCall (assinatura) | 0x009F2B66 | BlazesBot + FaustoBot | vivo |
| [tmr-10](#tmr-10) | RVA_VT_REFCOUNTER = VtRefCounter | 0x00F1727C | BlazesBot + FaustoBot | vivo |
| [tmr-11](#tmr-11) | RVA_VT_TIMER = VtTimer (EvProcessTimer) | 0x00F172D4 | BlazesBot + FaustoBot | vivo |
| [tmr-12](#tmr-12) | Timer parado (+0x20,+0x28,+0x3C,+0x44) = EvProcessTimer campos de decisao | +0x20,+0x28,+0x3C,+0x44 | BlazesBot + FaustoBot | vivo |
| [tmr-13](#tmr-13) | Nó da lista de timers = TimerListCleanup no da lista (religacao) | +0,+4,+0xC | BlazesBot + FaustoBot | vivo |
| [tmr-14](#tmr-14) | Referências RVA da lista de timers (comentários) = TimerCleanup metodos EvProcess (legado) | 0x00A7F310 / 0x00A7FFB0 / 0x00A80856 | BlazesBot + FaustoBot | morto/não medido |
| [tmr-15](#tmr-15) | FrameLimit Instances (varredura de heap) | faixa 0x00010000-0x7FFF0000 | FaustoBot | vivo |
| [tmr-16](#tmr-16) | PE header: CodeSection | 0x0040003C (e_lfanew em ImageBase+0x3C) | FaustoBot | vivo |
| [tmr-17](#tmr-17) | TimerCleanup RTTI scan EvProcessTimer | 0x00F172D4 (resultado) | FaustoBot | morto |
| [tmr-18](#tmr-18) | ADDR_FPS_SLOT_DO_METODO | 0x00F24990 | BlazesBot | vivo |
| [tmr-19](#tmr-19) | ADDR_FPS_FUNDO | 0x00B2821B (inicio da ASSINATURA_FUNDO, 13 bytes); o imm8 gravado fic… | BlazesBot | vivo |
| [tmr-20](#tmr-20) | Contador global de quadros | 0x012BFEA0 | BlazesBot | não medido |
| [tmr-21](#tmr-21) | Janela ativa (ebp+0x45) | +0x45 | BlazesBot | não medido |
| [tmr-22](#tmr-22) | Corrente de todos os timers por id + busca linear "parar timer por id" | 0x011BF5EC / 0x00A7FCB0 | BlazesBot | vivo (limpa) |

### Outros

| entrada | conceito | endereço/offset | bots | estado |
|---|---|---|---|---|
| [out-01](#out-01) | IMAGE_BASE = ImageBase | 0x00400000 | BlazesBot + FaustoBot | vivo |
| [out-02](#out-02) | Win32.SRCCOPY | 0x00CC0020 | FaustoBot | não medido |
| [out-03](#out-03) | Enderecos 0x4xxxxx-0x5xxxxx em Bot/ e Caves/ (comentarios) | varios | FaustoBot | não medido |
| [out-04](#out-04) | Docs: outros globais e campos citados sem uso | 0x01145150, 0x01145254, 0x0105CC68, 0x0106F8A8 | FaustoBot | não medido |
| [out-05](#out-05) | client_symbols.tsv (mapa de simbolos) | 0x0085d870, 0x00814490, 0x008196b0, 0x00709bb0, 0x008532c0, 0x00877f0… | FaustoBot | não medido |
| [out-06](#out-06) | STATIC_SCAN_END (tools/find_base.py) | 0x01800000 | BlazesBot | vivo |
| [out-07](#out-07) | core/lugares.py (sem ponteiro de memória) | — | BlazesBot | vivo |
| [out-08](#out-08) | SeletorDeEndereco (+0x60) | +0x60 | BlazesBot | vivo |

## 3. O que o FaustoBot conhece e nós não temos

Cada item foi procurado no BlazesBot (fora de `hollow/`); os refutados estão em 3.1.

Atualização depois da geração do catálogo (09/11/2026): o porte do Hollow trouxe para o BlazesBot o Break Point do Monk (`OFF_BREAK_POINT`, `jog+0x3E0`) e a passiva do Assassin (`OFF_PASSIVA_DO_ASSASSIN`, `jog+0x3E4`), em `blazesbot/core/leituras_de_classe.py`, com a leitura de sentado no mesmo módulo. Hoje quem usa é `bot/luta_de_cave.py` (`AttackRound`). As seções "### Passiva do Assassin" e "### Break Point do Monk" abaixo descrevem o estado anterior, em que o BlazesBot não os lia. O `em_movimento` (`jog+0xED0`) está em `Memory.em_movimento`.

### Passiva do Assassin (SinPassive)

- **Endereço:** jogador+0x3E4 (copia +0x784)
- **Objeto:** jogador
- **Significado:** int 0..9, sobe 1 por golpe, zera apos 9 e ao morrer
- **Uso no FaustoBot:** PlayerReader.SinPassive; gasta em 2,5,8 (CombatBot, BcBot, PcpBot)
- **Utilidade para o BlazesBot:** Necessario so se o bot rodar Assassin com logica de passiva. Blazes ja le +0xF4 (classe). Medir antes.
- **Confiança:** alta
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot/ (exceto hollow): 0x3E4, 0x3e4, 0x784, 996, 1924, 0x3E*, 0x78*, passiva, SinPassive, sin_passive, golpe, combo nao acham leitura equivalente. Unico "assassin" e CLASSE_ASSASSIN em core/memory.py:65 (classe, +0xF4), nao o contador de passiva. Ponteiro ausente no BlazesBot.

**Caminho no FaustoBot**

`PlayerSinPassive` (ver [jog-23](#jog-23))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:73` `GameOffsets.PlayerSinPassive` (definicao): const int PlayerSinPassive = 0x3E4 (int; 0..9; +0x784 repete; achado 26/10/2026 no brutsky).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:167` `PlayerReader.SinPassive` (leitor): SinPassive => ReadInt(PlayerSinPassive). Sem consumidor direto: todo uso externo passa por SinPassiveSpend.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:173` `PlayerReader.SinPassiveSpend` (intermediario): SinPassive is {} sp ? sp is 2 or 5 or 8 : null (mascara 0x124 do RaaskiBot).
7. `src/MFXBot.Core/Bot/CombatBot.cs:353` `CombatBot.SkipForPassive` (consumidor): Assassin: 'Skill 1' => spend, 'Skill 2' => !spend (355-360); sem leitura nao pula.
8. `src/MFXBot.Core/Caves/BcBot.cs:686` `BcBot.AttackRound` (consumidor): p.Class == 3 && SinMonk && SinPassiveSpend is {} spend => Key(spend ? 'attack2' : 'attack1').
9. `src/MFXBot.Core/Caves/CaveKit.cs:212` `CaveKit.AttackRound` (consumidor): Assassin com SinPassiveSpend is {} spend (inventario nao listava).
10. `src/MFXBot.Core/Caves/HhBot.cs:476` `HhBot.AttackRound` (consumidor): Assassin com PassiveOpt e SinPassiveSpend is {} spend (inventario nao listava).
11. `src/MFXBot.Core/Caves/PcpBot.cs:482` `PcpBot.PcpAttack` (consumidor): `? client.Player.SinPassiveSpend == true` decide 'spend' do Assassin.

### Break Point do Monk

- **Endereço:** jogador+0x3E0 (copia +0x780)
- **Objeto:** jogador
- **Significado:** int 0..5; BP=5 libera attack2
- **Uso no FaustoBot:** CombatBot.cs:362, BcBot.cs:683
- **Utilidade para o BlazesBot:** Mesma ressalva: so para Monk. Troca decisao por tecla-e-espera por leitura de memoria (regra memoria primeiro).
- **Confiança:** alta
- **Verificação:** confirmado (não existe no BlazesBot). Grep case-insensitive em blazesbot/ (*.py, sem bot/hollow) por break.?point, \bBP\b, 0x3E0, 0x780, attack2, monk e ponto de quebra: zero ocorrências do conceito. As únicas ocorrências de "break" são o comando Python `break` e a tecla "Break Soul" (config.py:80, combate.py:278-304, 1549), que é uma skill configurável, não leitura de memória do contador BP do Monk. Nenhuma leitura de jogador+0x3E0 ou +0x780 existe. Não busquei por cadeia equivalente com rebase +/-0x60 nem por nomes em português além de "ponto de quebra".

**Caminho no FaustoBot**

`PlayerBreakPoint` (ver [jog-22](#jog-22))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:67` `GameOffsets.PlayerBreakPoint` (definicao): const int PlayerBreakPoint = 0x3E0 (int; 0..5; +0x780 repete; achado 24/10/2026 na FausTANK).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:164` `PlayerReader.BreakPoint` (leitor): BreakPoint => ReadInt(PlayerBreakPoint).
6. `src/MFXBot.Core/Bot/CombatBot.cs:362` `CombatBot.SkipForPassive` (consumidor): Monk: 'Skill 1' se bp >= cfg.PassiveAmount, 'Skill 2' se bp < PassiveAmount (364-369); sem leitura devolve false (nao pula nenhuma skill).
7. `src/MFXBot.Core/Caves/BcBot.cs:683` `BcBot.AttackRound` (consumidor): p.Class == 7 && SinMonk && BreakPoint is {} bp => Key(bp == 5 ? 'attack2' : 'attack1').
8. `src/MFXBot.Core/Caves/CaveKit.cs:207` `CaveKit.AttackRound` (consumidor): Monk com BreakPoint is {} bp: usa a passiva do Monk (inventario nao listava).
9. `src/MFXBot.Core/Caves/HhBot.cs:474` `HhBot.AttackRound` (consumidor): Monk com PassiveOpt e BreakPoint is {} bp (inventario nao listava).
10. `src/MFXBot.Core/Caves/PcpBot.cs:483` `PcpBot.PcpAttack` (consumidor): `: client.Player.BreakPoint == 5;` decide 'spend' do Monk (linha real 483, nao ~469 como no inventario).

### Velocidade de movimento %

- **Endereço:** jogador+0x254 (copia +0x5F4)
- **Objeto:** jogador
- **Significado:** ushort: 100 normal, 180 montado, 105 Tsuki65
- **Uso no FaustoBot:** PlayerReader.MoveSpeedPercent; sem consumidor
- **Utilidade para o BlazesBot:** Segunda via para confirmar montaria (>100) e detectar slow/buff. Baixa prioridade; Blazes ja tem +0x8B0.
- **Confiança:** media
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot (sem hollow/) por 0x5F4, 0x254, MoveSpeed, move_speed e velocidade: nenhuma leitura de velocidade de movimento %. 0x254 só aparece em core/memory.py:413, num comentário sobre a tabela de nomes do time (passo 0x88), que não tem relação. O único ponteiro de montaria é OFF_MOUNT = 0x8B0 (core/memory.py:75). Os trechos de velocidade em bot/velocidade.py e bot/navegacao.py usam mount_multiplier da config ou velocidade medida em u/s pela posição, não lêem a memória. Não busquei por valores absolutos nem por rebase de +/-0x60, e não verifiquei a existência de uma leitura equivalente por cadeia fora desses padrões.

**Caminho no FaustoBot**

`PlayerMoveSpeed` (ver [jog-21](#jog-21))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:57` `GameOffsets.PlayerMoveSpeed` (definicao): const int PlayerMoveSpeed = 0x254 (ushort; 100 normal, 180 montado; +0x5F4 repete).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:188` `PlayerReader.MoveSpeedPercent` (leitor): ReadBytes(obj + PlayerMoveSpeed, 2) -> ushort (189); null se falhar.

### Cadeia do nome da area (minimapa)

- **Endereço:** [[[[jogador+0x7F8]+0x14C]+0x10C]+0xEC]+0x14 (tam +0x24, cap +0x28)
- **Objeto:** jogador
- **Significado:** holder -> SSceneClass -> AreaUser -> area atual -> std::string ASCII
- **Uso no FaustoBot:** PlayerReader.Location (CaveKit.InStone, NpcTalker, CwcBot, HhBot)
- **Utilidade para o BlazesBot:** Blazes tem CHAIN_LOCATION [+0x7F8,+0xF4]+0x44C descrita como fragil (2 falhas). A cadeia do Fausto foi conferida em 12 contas.
- **Confiança:** alta
- **Verificação:** confirmado (não existe no BlazesBot). Refutacao falhou. Em blazesbot/ (sem hollow/) nao ha leitura da cadeia 0x7F8 -> 0x14C -> 0x10C -> 0xEC -> 0x14 (std::string). Grep por 0x14C, 0x10C, AreaUser e SSceneClass nao achou nada. O Blazes le o nome da area por outra cadeia, CHAIN_LOCATION=[0x7F8,0xF4] + texto em +0x44C (core/memory.py:614 e 618; core/lugares.py:25-26). Ela compartilha so o primeiro elo, +0x7F8, e diverge no seguinte (+0xF4 contra +0x14C). Outros usos de 0x7F8 (core/patch_do_cliente.py:195-211) sao um patch de codigo sobre o objeto acoplado, nao leitura de nome de area.

**Caminho no FaustoBot**

`PlayerSceneHolder` (ver [map-02](#map-02))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:103` `GameOffsets.PlayerSceneHolder` (definicao): const int 0x7F8, primeiro elo.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:29` `PlayerReader.Location` (leitor): p = PlayerObject + 0x7F8; o laço 30-35 desreferencia off 0, SceneClass, SceneAreaUser, AreaUserCurrent (cada elo >=0x10000 senão null).
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Endereço do objeto do personagem (PlayerPointer); null fora do jogo.
4. `src/MFXBot.Core/Caves/CaveKit.cs:625` `CaveKit.InStone / WrongCharmException` (consumidor): Location == 'Stone City' (625); nome da área na exceção do charm errado (649).
5. `src/MFXBot.Core/Caves/NpcTalker.cs:205` `NpcTalker` (consumidor): Guarda mapa inicial e detecta mudança de mapa (314).
6. `src/MFXBot.Core/Caves/CwcBot.cs:189` `CwcBot` (consumidor): Log de revive fora da cave (189); 'Área desconhecida' (1139); InMdv ('Moon Dragon Village') em 1191.
7. `src/MFXBot.Core/Caves/HhBot.cs:515` `HhBot` (consumidor): Location em 'West Suburb of Stone City'/'Outside Black Wind Camp'/'Black Wind Camp Dungeon'.
8. `src/MFXBot.App/UiBridge.cs:629` `UiBridge.SendStatus / HomeView` (consumidor): Exibe a área na interface (HomeView 195,197).

`SceneClass` (ver [map-03](#map-03))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:104` `GameOffsets.SceneClass` (definicao): const int 0x14C.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:30` `PlayerReader.Location` (leitor): 2º elemento do array de offsets {0, SceneClass, SceneAreaUser, AreaUserCurrent}; lido na 2ª volta (linhas 30-35).
3. `src/MFXBot.Core/Memory/PlayerReader.cs:34` `PlayerReader.Location` (consumidor): p = next vira base do próximo elo; resultado final entra nos consumidores de Location (CaveKit 625, NpcTalker 205/314, CwcBot 1191, HhBot 515, UiBridge 629).

`SceneAreaUser` (ver [map-04](#map-04))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:105` `GameOffsets.SceneAreaUser` (definicao): const int 0x10C.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:30` `PlayerReader.Location` (leitor): 3º elo do laço.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:34` `PlayerReader.Location` (consumidor): p = next, segue para AreaUserCurrent.

`AreaUserCurrent` (ver [map-05](#map-05))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:106` `GameOffsets.AreaUserCurrent` (definicao): const int 0xEC.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:30` `PlayerReader.Location` (leitor): 4º elo do laço.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:36` `PlayerReader.Location` (consumidor): p vira o objeto da área; AreaName é somado a ele em 36.

`AreaName (+tamanho +0x24, capacidade +0x28)` (ver [map-06](#map-06))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:108` `GameOffsets.AreaName` (definicao): const int 0x14; tamanho e capacidade são literais no leitor (at+0x10, at+0x14).
2. `src/MFXBot.Core/Memory/PlayerReader.cs:36` `PlayerReader.Location` (leitor): at = p+0x14; length=ReadInt32(at+0x10) (+0x24), capacity=ReadInt32(at+0x14) (+0x28); rejeita length<=0, >64 ou cap<length (37-39).
3. `src/MFXBot.Core/Memory/PlayerReader.cs:40` `PlayerReader.Location (ponteiro)` (leitor): Com cap>=16 segue o ponteiro em at (>=0x10000).
4. `src/MFXBot.Core/Memory/PlayerReader.cs:46` `PlayerReader.Location` (intermediario): ReadString; aceita só ASCII 32..126, senão null (47).
5. `src/MFXBot.Core/Caves/CaveKit.cs:625` `CaveKit / NpcTalker / CwcBot / HhBot / UiBridge` (consumidor): String comparada por igualdade com nomes de área (CK 625; NT 205,314; CW 189,1139,1191; HH 515; UI 629).

### UiPointer / ConfirmBoxField (EvUi)

- **Endereço:** [0x012DB924] +0x100
- **Objeto:** interface raiz
- **Significado:** 1 enquanto ha EvUiMessageBox na tela, 0 sem caixa. Vtable EvUi 0x00F33078, MessageBox 0x00F30394
- **Uso no FaustoBot:** UiStateReader.ConfirmBoxOpen: vigia clica Ok, convite de time, revive, correio
- **Utilidade para o BlazesBot:** Pode substituir ADDR_MODAL (0x012CE35C), dado como quebrado/guarda ponteiro. Verificado em 12 clientes em 25/10/2026.
- **Confiança:** alta
- **Verificação:** confirmado (não existe no BlazesBot). Refutacao falhou: o BlazesBot nao le o ponteiro [0x012DB924]+0x100. Grep em blazesbot/ (sem hollow/) por 12DB924, DB924, 12DB984, DB984, DB8C4, 1DB924, F33078, F30394, EvUiMessageBox, ConfirmBox, ui_root e ui_ptr nao achou nada disso. ADDR_UI_ROOT = 0x012CE340 (memory.py:240) e outra raiz, usada so para a bolsa (CHAIN_BAG_OPEN, memory.py:2049 e 2729). O modal e lido so por ADDR_MODAL = 0x012CE35C (memory.py:166), via modal_open em memory.py:2326-2329, com _modal_plausivel exigindo 0..1. Esse campo e marcado como quebrado ("guarda ponteiro") em memory.py:2336, rebase.py:26 e vendedor.py:185. Nao existe leitura equivalente por outra cadeia. A alegacao vale: o endereco e novo para o BlazesBot.

**Caminho no FaustoBot**

`UiPointer` (ver [int-06](#int-06))

1. `src/MFXBot.Core/Memory/UiStateReader.cs:21` `UiStateReader.UiPointer` (definicao): const long ImageBase+0xEDB924 = 0x012DB924 (privada, nao esta em GameOffsets).
2. `src/MFXBot.Core/Memory/UiStateReader.cs:22` `UiStateReader.ConfirmBoxField` (definicao): const int 0x100.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:29` `UiStateReader.ConfirmBoxOpen` (leitor): ReadUInt32(UiPointer) != 0 e ReadUInt32(ui+0x100) -> open != 0; null se qualquer leitura falha.
4. `src/MFXBot.Core/Bot/BotManager.cs:66` `BotManager.Watch` (consumidor): Vigia por conta: conta 60 s seguidos com caixa aberta e entao clica Ok (se != true zera contador, :68).
5. `src/MFXBot.Core/Bot/Reviver.cs:132` `Reviver.ConfirmOk` (consumidor): null -> FindConfirm (imagem); false -> sem Ok; true -> ponto Ok centralizado; usado no laco de revive (:58).
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): Com ConfirmBoxOpen null cai em AcceptOnceByImage; com caixa aberta e sem '!' chama AcceptInviteBox (:194); apos clicar no '!' confere (:197).
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:435` `TeamBuilder.ConfirmBoxOpen` (consumidor): Usa memoria; sem leitura, procura InviteOkTemplate na tela. Chamado em :410 (InviteMembers).
8. `src/MFXBot.Core/Caves/MailSender.cs:338` `MailSender.ConfirmOpen` (consumidor): Memoria primeiro; sem leitura, template na tela.

`ConfirmBoxField` (ver [int-07](#int-07))

1. `src/MFXBot.Core/Memory/UiStateReader.cs:21` `UiStateReader.UiPointer` (definicao): const long ImageBase+0xEDB924 = 0x012DB924 (privada, nao esta em GameOffsets).
2. `src/MFXBot.Core/Memory/UiStateReader.cs:22` `UiStateReader.ConfirmBoxField` (definicao): const int 0x100.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:29` `UiStateReader.ConfirmBoxOpen` (leitor): ReadUInt32(UiPointer) != 0 e ReadUInt32(ui+0x100) -> open != 0; null se qualquer leitura falha.
4. `src/MFXBot.Core/Bot/BotManager.cs:66` `BotManager.Watch` (consumidor): Vigia por conta: conta 60 s seguidos com caixa aberta e entao clica Ok (se != true zera contador, :68).
5. `src/MFXBot.Core/Bot/Reviver.cs:132` `Reviver.ConfirmOk` (consumidor): null -> FindConfirm (imagem); false -> sem Ok; true -> ponto Ok centralizado; usado no laco de revive (:58).
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): Com ConfirmBoxOpen null cai em AcceptOnceByImage; com caixa aberta e sem '!' chama AcceptInviteBox (:194); apos clicar no '!' confere (:197).
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:435` `TeamBuilder.ConfirmBoxOpen` (consumidor): Usa memoria; sem leitura, procura InviteOkTemplate na tela. Chamado em :410 (InviteMembers).
8. `src/MFXBot.Core/Caves/MailSender.cs:338` `MailSender.ConfirmOpen` (consumidor): Memoria primeiro; sem leitura, template na tela.

### Icone de convite minimizado (!)

- **Endereço:** dinamico: holder(std::string 'layWorld.lbMinRemindGroup.btMinRemind1')+0x34, bit0 = visivel
- **Objeto:** controle de UI
- **Significado:** flags 0x4187 com '!' / 0x4186 sem; achado por varredura de nome, guardado por PID
- **Uso no FaustoBot:** UiStateReader.InviteIconVisible -> TeamBuilder (aceitar convite)
- **Utilidade para o BlazesBot:** Deteccao de convite por memoria no aceitador_de_convite, hoje apoiado em modal/imagem. Mesma tecnica de varredura de nome ja usada em janelas_da_ui.
- **Confiança:** media
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot/ (case-insensitive) por MinRemind|lbMin|RemindGroup|layWorld|0x4187|0x4186|4187|4186 não achou o controle 'layWorld.lbMinRemindGroup.btMinRemind1' nem o holder+0x34. layWorld só aparece para outros controles: janelas_da_ui.py:5 (frmWorldMapEx, frmSaleShopEx), mapa_grande.py:85, janela_de_quest.py:21 (frmTaskEx.edtTest). 0x4187 só aparece em medicao_do_dialogo.py:14, como dialogWindow == 0x4187, que é outra coisa (16775). aceitador_de_convite.py detecta convite por templates (state_team_invite*.png, PALAVRAS_DO_CONVITE) e pelo anúncio interno (mural.convite_pendente); não lê o ícone '!' minimizado por memória. A técnica de varredura de nome existe em janelas_da_ui, mas este controle não é lido. Aliás: 0x4187 = 16775 e 0x4186 = 16774 como flags de visibilidade não aparecem em lugar nenhum.

**Caminho no FaustoBot**

`InviteIconName + FlagsField` (ver [int-08](#int-08))

1. `src/MFXBot.Core/Memory/UiStateReader.cs:23` `UiStateReader.InviteIconName` (definicao): const string 'layWorld.lbMinRemindGroup.btMinRemind1'.
2. `src/MFXBot.Core/Memory/UiStateReader.cs:24` `UiStateReader.FlagsField` (definicao): const int 0x34.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:57` `UiStateReader.Locate` (leitor): Scan pelo nome ASCII (max 50), depois scan de ponteiros para ele (max 50); filtra holder%4==0, +0x10==tamanho e flags com (v&0xFF00)==0x4100; devolve holder+0x34.
4. `src/MFXBot.Core/Memory/UiStateReader.cs:26` `UiStateReader.InviteFlags` (intermediario): ConcurrentDictionary<pid,long[]> estatico: cache por PID (preenchido em :41).
5. `src/MFXBot.Core/Memory/UiStateReader.cs:35` `UiStateReader.InviteIconVisible` (leitor): Le flags de cada endereco; bit 0 => true; read sem bit => false; nada lido => null.
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:179` `TeamBuilder.PrepareAccept` (consumidor): Chama InviteIconVisible so para forcar o scan e cachear o endereco.
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): null (ou ConfirmBox null) -> AcceptOnceByImage; true -> clica no '!' (MinimizedInvite) e depois no Ok; false -> so aceita se caixa aberta.

### Cursor do mapa grande, cadeia estatica

- **Endereço:** [[[0x01178090]+0x0]+0x14]+0x24
- **Objeto:** mapa grande
- **Significado:** texto 'x,y' sob o cursor; atualiza so com mapa aberto e WM_MOUSEMOVE
- **Uso no FaustoBot:** MapReader.CursorCoord -> Navigator (andador, clique no minimapa)
- **Utilidade para o BlazesBot:** Blazes acha o string por diferenca entre duas varreduras de heap (mapa_grande.achar_o_cursor). A cadeia estatica evita a varredura.
- **Confiança:** media
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot (sem hollow) por 0x01178090, 178090, 1178090, 0x14/0x24 em mapa_grande.py: nenhum acerto. core/mapa_grande.py:10-12 diz que o endereço do cursor não é fixo e que nenhuma cadeia estática foi achada (comum a 8 amostras); achar_o_cursor (mapa_grande.py:157) usa varredura de heap, e memory.py:768 só referencia essa função. O BlazesBot não lê essa cadeia estática, então a alegação se mantém.

**Caminho no FaustoBot**

`MapCursorTextPointer` (ver [map-01](#map-01))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:193` `GameOffsets.MapCursorTextPointer` (definicao): const long ImageBase+0xD78090 = 0x01178090.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:194` `GameOffsets.MapCursorTextChain` (definicao): static readonly long[] {0x0, 0x14, 0x24}.
3. `src/MFXBot.Core/Memory/GameProcess.cs:53` `GameProcess.ResolvePointer` (leitor): Para cada offset le uint32 no endereco atual (null ou <0x1000 aborta, :59) e soma o offset; o ultimo valor e o endereco do texto, sem desreferenciar.
4. `src/MFXBot.Core/Memory/MapReader.cs:8` `MapReader.CursorCoord` (leitor): Chama ResolvePointer, le ReadString(address,24), divide por ',' e faz int.TryParse; null se algo falha.
5. `src/MFXBot.Core/Bot/Navigator.cs:911` `Navigator.Hover` (intermediario): Move o mouse ao ponto (duas vezes, com esperas) e devolve _map.CursorCoord() (:917); _map criado em :45.
6. `src/MFXBot.Core/Bot/Navigator.cs:819` `Navigator.BigMapStep` (consumidor): Mede escala do mapa com 3 Hovers (:830-833), re-centraliza (:879) e ajusta cursor (:864); chamado por MoveTo em :69.

`MapCursorTextChain` (ver [map-01](#map-01))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:193` `GameOffsets.MapCursorTextPointer` (definicao): const long ImageBase+0xD78090 = 0x01178090.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:194` `GameOffsets.MapCursorTextChain` (definicao): static readonly long[] {0x0, 0x14, 0x24}.
3. `src/MFXBot.Core/Memory/GameProcess.cs:53` `GameProcess.ResolvePointer` (leitor): Para cada offset le uint32 no endereco atual (null ou <0x1000 aborta, :59) e soma o offset; o ultimo valor e o endereco do texto, sem desreferenciar.
4. `src/MFXBot.Core/Memory/MapReader.cs:8` `MapReader.CursorCoord` (leitor): Chama ResolvePointer, le ReadString(address,24), divide por ',' e faz int.TryParse; null se algo falha.
5. `src/MFXBot.Core/Bot/Navigator.cs:911` `Navigator.Hover` (intermediario): Move o mouse ao ponto (duas vezes, com esperas) e devolve _map.CursorCoord() (:917); _map criado em :45.
6. `src/MFXBot.Core/Bot/Navigator.cs:819` `Navigator.BigMapStep` (consumidor): Mede escala do mapa com 3 Hovers (:830-833), re-centraliza (:879) e ajusta cursor (:864); chamado por MoveTo em :69.

### Lista de venda Rich Man

- **Endereço:** [0x010738F8] +0x7EC
- **Objeto:** janela de venda
- **Significado:** quantidade de itens na lista de venda (vendorBag do Raaski); guarda ultimo valor ate reabrir
- **Uso no FaustoBot:** RichMan.SelectByCount: vende por contagem ate 24 ou estabilizar
- **Utilidade para o BlazesBot:** Confirmacao por memoria da lista no vendedor, hoje por imagem/template. Medido em 5 contas.
- **Confiança:** media
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot/ (sem hollow/): 0x010738F8, 0xC738F8, rebase 0x01073898/0x01073958 e 0xC73898/0xC73958, 0x7EC, vendorBag e nomes PT (lista_de_venda, itens_venda) = zero ocorrencias. Grep em blazesbot/core por venda/vendor combinado com leitura de memoria = zero. O BlazesBot nao le a contagem da lista de venda por memoria.

**Caminho no FaustoBot**

`SellListPointer` (ver [ven-02](#ven-02))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:158` `GameOffsets.SellListPointer` (definicao): const long ImageBase+0xC738F8 = 0x010738F8 (ImageBase em :9).
2. `src/MFXBot.Core/Memory/GameOffsets.cs:159` `GameOffsets.SellListCount` (definicao): const int 0x7EC.
3. `src/MFXBot.Core/Caves/RichMan.cs:139` `RichMan.ListCount` (leitor): ReadUInt32(SellListPointer) >= 0x10000 e ReadInt32(p+0x7EC) em 0..24 (SellListSize :32); fora disso devolve null.
4. `src/MFXBot.Core/Caves/RichMan.cs:73` `RichMan.Sell` (consumidor): Se ListCount() tem valor, usa a venda por contagem (SelectByCount); senao cai no caminho por comparacao de imagem (:87 em diante).
5. `src/MFXBot.Core/Caves/RichMan.cs:159` `RichMan.SelectByCount` (consumidor): Apos cada rodada de 9 cliques le ListCount() ?? last; para se now>=24 ou now==last (:160); fim :168.
6. `src/MFXBot.Core/Bot/FarmErrands.cs:84` `FarmErrands/BcBot/HhBot` (consumidor): Chamadores de RichMan.Sell (tambem BcBot.cs:245 e HhBot.cs:614).

`SellListCount` (ver [ven-03](#ven-03))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:158` `GameOffsets.SellListPointer` (definicao): const long ImageBase+0xC738F8 = 0x010738F8 (ImageBase em :9).
2. `src/MFXBot.Core/Memory/GameOffsets.cs:159` `GameOffsets.SellListCount` (definicao): const int 0x7EC.
3. `src/MFXBot.Core/Caves/RichMan.cs:139` `RichMan.ListCount` (leitor): ReadUInt32(SellListPointer) >= 0x10000 e ReadInt32(p+0x7EC) em 0..24 (SellListSize :32); fora disso devolve null.
4. `src/MFXBot.Core/Caves/RichMan.cs:73` `RichMan.Sell` (consumidor): Se ListCount() tem valor, usa a venda por contagem (SelectByCount); senao cai no caminho por comparacao de imagem (:87 em diante).
5. `src/MFXBot.Core/Caves/RichMan.cs:159` `RichMan.SelectByCount` (consumidor): Apos cada rodada de 9 cliques le ListCount() ?? last; para se now>=24 ou now==last (:160); fim :168.
6. `src/MFXBot.Core/Bot/FarmErrands.cs:84` `FarmErrands/BcBot/HhBot` (consumidor): Chamadores de RichMan.Sell (tambem BcBot.cs:245 e HhBot.cs:614).

### Marcador de membro do time

- **Endereço:** time+0x13C+i*0x88+0x7C (absoluto na struct 0x1B8) = 0x00E9EB5C
- **Objeto:** membro do time
- **Significado:** vale 0x00E9EB5C em entrada valida; entrada velha (quem saiu) tem outro valor; no 5o slot coincide com TeamSize
- **Uso no FaustoBot:** TeamReader.Members filtra entradas validas
- **Utilidade para o BlazesBot:** Blazes le membros por passo uniforme e confia so em TEAM_SIZE; o marcador evita nome de quem ja saiu.
- **Confiança:** alta
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot (sem hollow/) por 1B8, E9EB5C, 0xE9E, 0x74 e 0x7C: nenhum marcador de validade de membro. memory.py:410-426 e 2138/2172 leem membros por OFF_PRIMEIRO_MEMBRO=0x144 + i*PASSO_ENTRE_MEMBROS=0x88 e se guiam só por OFF_TEAM_SIZE=0x3D8 (team_size). Os únicos campos por membro lidos são OFF_MEMBRO_HP=0x34 e OFF_MEMBRO_NIVEL=0x42, ambos relativos ao nome. Nada lê time+0x1B8+i*0x88.

**Caminho no FaustoBot**

`MemberMarker` (ver [tim-11](#tim-11))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:183` `GameOffsets.MemberMarker` (definicao): const int 0x7C.
6. `src/MFXBot.Core/Memory/TeamReader.cs:27` `TeamReader.Members` (leitor): ReadUInt32(entry+0x7C) != MemberMarkerValue => pula o slot; no 5o slot (lastSlot, :25) a conferencia e dispensada porque +0x35C+0x7C = TeamSize (:23).
7. `src/MFXBot.Core/Memory/TeamReader.cs:37` `TeamReader.Members (consumidores de Members)` (consumidor): Quem sobra no filtro e devolvido a CombatBot:452, Fairy:57, TeamBuilder:442, BcBot, CaveKit, PcpBot, HhBot.

`MemberMarkerValue` (ver [tim-12](#tim-12))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:184` `GameOffsets.MemberMarkerValue` (definicao): const uint 0x00E9EB5C (endereco absoluto, nao soma ImageBase).
2. `src/MFXBot.Core/Memory/TeamReader.cs:27` `TeamReader.Members` (consumidor): Comparado com o uint lido em entry+0x7C para validar o slot.

### Posicao do membro do time

- **Endereço:** membro+0x5C (X) e +0x60 (Y), a partir de time+0x13C (= time+0x198/+0x19C)
- **Objeto:** membro do time
- **Significado:** int bruto X e Y
- **Uso no FaustoBot:** TeamMember.X/Y, sem consumidor externo
- **Utilidade para o BlazesBot:** Distancia ao lider/aliado para Fada e companheiros, sem usar lista de entidades.
- **Confiança:** media
- **Verificação:** confirmado (não existe no BlazesBot). BlazesBot não lê X/Y do membro do time. Em blazesbot/core/memory.py:416-459 o bloco do membro começa em time+0x144 (nome), passo 0x88. Só lê OFF_MEMBRO_HP=0x34, OFF_MEMBRO_MANA_MAXIMA=0x3C e OFF_MEMBRO_NIVEL=0x42. Pelo desenho do Fausto, time+0x198 equivale a +0x54 no nosso bloco, e +0x19C a +0x58, e nenhum dos dois é lido (a base do Fausto é 0x13C, a nossa 0x144, 8 bytes de diferença, então a equivalência assume o mesmo layout). Grep por 0x198|0x19C|OFF_MEMBRO_ em blazesbot/ (excluindo bot/hollow/) só achou HP, mana e nível. Outros usos de 0x5C/0x60 em memory.py:2409-2429 são da câmera (rotação/ângulo), não do membro. Grep por "membro|member" não achou posição de membro; as ocorrências são de nome, HP ou fila da Fada.

**Caminho no FaustoBot**

`MemberX` (ver [tim-09](#tim-09))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:180` `GameOffsets.MemberX` (definicao): const int 0x5C.
6. `src/MFXBot.Core/Memory/TeamReader.cs:34` `TeamReader.Members` (leitor): ReadInt32(entry+offset) ?? 0 vai para TeamMember.X.
7. `src/MFXBot.Core/Memory/TeamReader.cs:3` `TeamMember (record)` (intermediario): Propriedade X do record, preenchida e nunca lida.

`MemberY` (ver [tim-10](#tim-10))

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:181` `GameOffsets.MemberY` (definicao): const int 0x60.
6. `src/MFXBot.Core/Memory/TeamReader.cs:35` `TeamReader.Members` (leitor): ReadInt32(entry+offset) ?? 0 vai para TeamMember.Y.
7. `src/MFXBot.Core/Memory/TeamReader.cs:3` `TeamMember (record)` (intermediario): Propriedade Y do record, preenchida e nunca lida.

### BlsScene (grade andavel ao vivo)

- **Endereço:** [jogador+0x7F8]+0x154; +0x94 vetor de blocos (0x44 cada, ptr +4), +0x98/+0x9C larg/alt, +0xA4/+0xA8 origem; parede = byte & [0x01020008] (0x81)
- **Objeto:** jogador -> cena
- **Significado:** mapa de colisao em memoria, bloco 256x256; casa = (pos+origem*5120)/20 - origem*256
- **Uso no FaustoBot:** Somente docs/engenharia-reversa.md (sonda gridmap, nao integrada)
- **Utilidade para o BlazesBot:** Alternativa viva ao data.evp para escolher waypoint/validar caminho. Hipotese de doc, nao medida no codigo.
- **Confiança:** baixa
- **Verificação:** confirmado (não existe no BlazesBot). Não refutado: o BlazesBot não lê a grade ao vivo [jogador+0x7F8]+0x154. Grep em blazesbot/ (sem hollow) por 0x154, 0x98, 0x9C, 0x01020008, BlsScene e grade andável não achou leitura de cena em memória. O +0x7F8 aparece, mas só em outros usos: core/memory.py:614 (CHAIN_LOCATION=[0x7F8,0xF4]), core/lugares.py:25 e core/patch_do_cliente.py:195-211 (objeto acoplado à criatura, +0x7F8). A grade andável do bot vem do data.evp, em arquivos data/grades/<cena>.npy (core/desvio_de_mobs.py:8-10), não da memória viva.

**Caminho no FaustoBot**

`Docs: BlsScene (grade andavel)` (ver [map-07](#map-07))

1. `docs/engenharia-reversa.md:71` `docs/engenharia-reversa.md (BlsScene)` (definicao): cadeia personagem+0x7F8 -> +0x154 (campos 72-76, bloco 77-78, casa 79-82, parede 81, auto-path 83-87; a ferramenta gridmap vive na pasta de rascunho da sessao, linha 68)
2. `src/MFXBot.Core/Memory/GameOffsets.cs:103` `GameOffsets.PlayerSceneHolder` (intermediario): 0x7F8, mas usado so para +0x14C (SSceneClass) em PlayerReader.cs:29, nao para +0x154

### Descobertas de docs: globais citados

- **Endereço:** 0x01145150 (zerado no logout com PlayerPointer), 0x01145254 (arg de FUN_007675f0 ao andar/teleportar), 0x0105CC68 e 0x0106F8A8 (descritores IsKindOf), entidade+0x808 (proxima entidade na mesma celula), EvCameraGame+0xC8 (matriz de visao)
- **Objeto:** client.exe e entidades
- **Significado:** Itens nao estudados. [0x01145150] sinaliza logout; +0xC8 da camera da matriz mundo->tela
- **Uso no FaustoBot:** Nenhum e lido pelo bot
- **Utilidade para o BlazesBot:** 0x01145150 para detectar logout junto de PLAYER_BASE; +0x808 explica a falha do ponteiro de selecao legado; matriz de visao daria mundo->tela.
- **Confiança:** baixa
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot (sem hollow/) por 1145150, 1145254, 105CC68, 106F8A8 e pelos relativos: 0 acertos. Buscas por IsKindOf, 7675f0, matriz de visao, view_matrix e mundo->tela: 0 acertos. O 0xC8 achado é o dono da lista de timers (core/limpeza_de_timers.py:69), não a câmera. O 0x808 existe como candidato a ponteiro de seleção do alvo, provado como seleção (core/calibracao.py:831-833, bot/bc/combat.py:443). Não é o "próxima entidade na mesma célula" da alegação, então não refuta. Alegação sustentada: nenhum dos 5 itens é lido.

**Caminho no FaustoBot**

`Docs: outros globais e campos citados sem uso` (ver [out-04](#out-04))

1. `docs/engenharia-reversa.md:47` `docs: globais` (definicao): [0x01145150] zerado no logout (47); [0x01145254] arg de FUN_007675f0 (48); descritores 0x0105CC68/0x0106F8A8 (36); ent+0x808 (32); EvCameraGame+0xC8 (632); CPresent map (43)
2. `src/MFXBot.Core/Memory/GameOffsets.cs:42` `comentarios de GameOffsets` (definicao): +0x494 repete PlayerClass (42), +0x630 repete PlayerRegenPercent (51), +0x5F4 repete PlayerMoveSpeed (56); sao as unicas citacoes em codigo

### client_symbols.tsv (509 funcoes)

- **Endereço:** docs/client_symbols.tsv do FaustoBot; ex.: CCamera::Tick 0x0085C980, Event_TargetCreature 0x00814490, GetAreaUser 0x00709BB0, _WalkToThePosInSelfScene 0x008532C0, UserMoveTo 0x00877F00, Ride 0x00840310/UnRide 0x0083FA40, Event_LoginFail 0x007A2590, RC_UserEnterScene 0x009D0660
- **Objeto:** client.exe (codigo)
- **Significado:** nomes de funcao a partir de strings de log do cliente
- **Uso no FaustoBot:** Apoio de RE (Ghidra); nada e chamado pelo bot
- **Utilidade para o BlazesBot:** Mapa para achar enderecos novos (andar, montar, login, hotkey, stall) e nomear os que o Blazes ja usa (0x0047D460 Find, 0x009D0030 RemoveEntity).
- **Confiança:** alta
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot/ e docs/ (sem hollow) nao acha nenhum dos enderecos citados (0x85C980, 0x814490, 0x709BB0, 0x8532C0, 0x877F00, 0x840310, 0x83FA40, 0x7A2590, 0x9D0660), nem client_symbols/tsv. Unicos dois ja conhecidos: blazesbot/core/coleta_de_pets.py:88 LOOKUP_ENTIDADE=0x0047D460 e :89 REMOVE_ENTIDADE=0x009D0030 (docs/decisoes/pet-bug-engenharia-reversa.md:551,585 nomeia RemoveEntity). Tabela de 509 simbolos nao existe no Blazes. Alegacao confirmada, com ressalva: o Blazes ja usa e nomeia esses 2 enderecos. Obs.: e tabela de apoio a RE, nada chamado pelo Fausto.

**Caminho no FaustoBot**

`client_symbols.tsv (mapa de simbolos)` (ver [out-05](#out-05))

1. `docs/client_symbols.tsv:376` `docs/client_symbols.tsv` (definicao): ex.: 376 CCamera::Init 0x0085d870; 201 Event_TargetCreature; 205 Event_CreatureLeaveScene; 74 GetAreaUser; 362 _WalkToThePosInSelfScene; 402 UserMoveTo; 327 Ride; 325 UnRide; 177 Event_LoginFail (arquivo com 510 linhas)
2. `docs/engenharia-reversa.md:92` `docs/engenharia-reversa.md` (intermediario): diz que o tsv fica na pasta de rascunho; o arquivo hoje esta em docs/ (texto desatualizado)

### Scan de vtable por RTTI

- **Endereço:** nome '.?AVEvProcessTimer@ev_base@@' no type descriptor (+8), locator (+12), vtable-4
- **Objeto:** client.exe (RTTI MSVC)
- **Significado:** acha vtable sem RVA fixo; resultado 0x00F172D4 no client 2.75
- **Uso no FaustoBot:** TimerCleanup.VTable (codigo morto, metodo reutilizavel)
- **Utilidade para o BlazesBot:** Torna VTABLE_*/RVA_VT_* resistentes a atualizacao do cliente, no lugar de RVA fixo.
- **Confiança:** media
- **Verificação:** confirmado (não existe no BlazesBot). A técnica de scan por RTTI não existe no BlazesBot. Um grep sem distinção de maiúsculas por "RTTI|\.?AV|type descriptor|locator|ev_base@@" em blazesbot (fora de hollow/) não achou nenhum scan de type descriptor nem de locator. O valor em si já existe, fixo: blazesbot\core\limpeza_de_timers.py:75 tem `RVA_VT_TIMER = 0xB172D4`, que é 0x00F172D4 absoluto, e a linha 31 exige a vtable do EvProcessTimer. Outras vtables também são RVA fixo: janelas_da_ui.py:31 (0xF33CC4), janela_de_quest.py:23 (0xED77AC), lista_de_entidades.py:27-28 (0xE8C0D4, 0xE9FE44). fps_do_cliente.py:123 e 356-360 usa RVA medido primeiro e, se falhar, uma busca por assinatura de código (a busca do Raaski), não por RTTI. A alegação "o Blazes não tem" vale para o método de achar a vtable sem RVA fixo. Para o valor 0x00F172D4 ela seria refutada.

**Caminho no FaustoBot**

`TimerCleanup RTTI scan EvProcessTimer` (ver [tmr-17](#tmr-17))

1. `src/MFXBot.Core/Memory/TimerCleanup.cs:148` `TimerCleanup.VTable` (definicao): Scan do nome (151), td=name-8 (154), loop locator field-12 (157) com 2 dwords zero (158), ref ao locator (160), retorna refs[0]+4 (162); TimerClass const na linha 22
2. `src/MFXBot.Core/Memory/TimerCleanup.cs:103` `TimerCleanup.Timers` (intermediario): vtable = VTable(reader) ?? throw (105), varre heap MEM_PRIVATE (111-135)
3. `src/MFXBot.Core/Memory/TimerCleanup.cs:33` `TimerCleanup.Count / DeadNow` (consumidor): Count (33) e DeadNow (53) chamam Timers; MarkGradually (69) NAO usa VTable/Timers (diverge do inventario, que citava MarkGradually)

### Vtables de EvUi e janela de confirmacao (valores)

- **Endereço:** 0x00F33078 (EvUi), 0x00F30394 (EvUiMessageBox), 0x00F172D4/0x00F1727C ja em comum
- **Objeto:** UI
- **Significado:** discriminadores de tipo de objeto de UI
- **Uso no FaustoBot:** Validar ponteiro UiPointer e achar controles
- **Utilidade para o BlazesBot:** Validar o ponteiro de UI antes de ler ConfirmBoxField.
- **Confiança:** media
- **Verificação:** confirmado (não existe no BlazesBot). Grep em blazesbot/ (sem hollow): 0xF33078, 0xF30394, 0xB33078, 0xB30394, variantes ±0x60 (F33018, F330D8, F30334, F303F4), EvUiMessageBox e ConfirmBox/confirm_box não aparecem. O mais próximo é a vtable 0xF33CC4 de janela de 1º nível (core/janelas_da_ui.py:31 VTABLE_DA_JANELA), que é outro valor.

**Caminho no FaustoBot**

`UiPointer` (ver [int-06](#int-06))

1. `src/MFXBot.Core/Memory/UiStateReader.cs:21` `UiStateReader.UiPointer` (definicao): const long ImageBase+0xEDB924 = 0x012DB924 (privada, nao esta em GameOffsets).
2. `src/MFXBot.Core/Memory/UiStateReader.cs:22` `UiStateReader.ConfirmBoxField` (definicao): const int 0x100.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:29` `UiStateReader.ConfirmBoxOpen` (leitor): ReadUInt32(UiPointer) != 0 e ReadUInt32(ui+0x100) -> open != 0; null se qualquer leitura falha.
4. `src/MFXBot.Core/Bot/BotManager.cs:66` `BotManager.Watch` (consumidor): Vigia por conta: conta 60 s seguidos com caixa aberta e entao clica Ok (se != true zera contador, :68).
5. `src/MFXBot.Core/Bot/Reviver.cs:132` `Reviver.ConfirmOk` (consumidor): null -> FindConfirm (imagem); false -> sem Ok; true -> ponto Ok centralizado; usado no laco de revive (:58).
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): Com ConfirmBoxOpen null cai em AcceptOnceByImage; com caixa aberta e sem '!' chama AcceptInviteBox (:194); apos clicar no '!' confere (:197).
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:435` `TeamBuilder.ConfirmBoxOpen` (consumidor): Usa memoria; sem leitura, procura InviteOkTemplate na tela. Chamado em :410 (InviteMembers).
8. `src/MFXBot.Core/Caves/MailSender.cs:338` `MailSender.ConfirmOpen` (consumidor): Memoria primeiro; sem leitura, template na tela.

`ConfirmBoxField` (ver [int-07](#int-07))

1. `src/MFXBot.Core/Memory/UiStateReader.cs:21` `UiStateReader.UiPointer` (definicao): const long ImageBase+0xEDB924 = 0x012DB924 (privada, nao esta em GameOffsets).
2. `src/MFXBot.Core/Memory/UiStateReader.cs:22` `UiStateReader.ConfirmBoxField` (definicao): const int 0x100.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:29` `UiStateReader.ConfirmBoxOpen` (leitor): ReadUInt32(UiPointer) != 0 e ReadUInt32(ui+0x100) -> open != 0; null se qualquer leitura falha.
4. `src/MFXBot.Core/Bot/BotManager.cs:66` `BotManager.Watch` (consumidor): Vigia por conta: conta 60 s seguidos com caixa aberta e entao clica Ok (se != true zera contador, :68).
5. `src/MFXBot.Core/Bot/Reviver.cs:132` `Reviver.ConfirmOk` (consumidor): null -> FindConfirm (imagem); false -> sem Ok; true -> ponto Ok centralizado; usado no laco de revive (:58).
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): Com ConfirmBoxOpen null cai em AcceptOnceByImage; com caixa aberta e sem '!' chama AcceptInviteBox (:194); apos clicar no '!' confere (:197).
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:435` `TeamBuilder.ConfirmBoxOpen` (consumidor): Usa memoria; sem leitura, procura InviteOkTemplate na tela. Chamado em :410 (InviteMembers).
8. `src/MFXBot.Core/Caves/MailSender.cs:338` `MailSender.ConfirmOpen` (consumidor): Memoria primeiro; sem leitura, template na tela.

### 3.1 Parecia faltar, mas já temos por outro nome

#### MP base e buff (maximo)

- **Endereço:** jogador+0x34C e +0x350
- **Objeto:** jogador
- **Significado:** MP maximo = base + buff, no bloco primario (o do Blazes em +0x6EC/+0x6F0 cai na copia atrasada)
- **Uso no FaustoBot:** PlayerReader.MaxMp -> MpPercent para pocao e skills (11 clientes)
- **Utilidade para o BlazesBot:** Candidato a substituir OFF_MAX_MP/OFF_MP_BUFF. 0x34C+0x3A0 = 0x6EC, bate com ESPELHO_DELTA. Medir 0x34C x 0x6EC.
- **Confiança:** media
- **Verificação:** refutado (já existe no BlazesBot). O BlazesBot já lê o MP máximo como base + buff: blazesbot/core/memory.py:60-61 (OFF_MAX_MP=0x6EC, OFF_MP_BUFF=0x6F0) e max_mp() em memory.py:1077-1086, usado em bot/context.py:396 e bot/pcp/combate.py:347. Os offsets 0x34C/0x350 em si não aparecem no código (grep em 0x34C|0x350 sem resultado). Mas 0x34C+0x3A0 = 0x6EC (ESPELHO_DELTA=0x3A0, memory.py:112), então 0x6EC é a cópia atrasada (~204 ms) do mesmo campo. A alegação "não tem o campo" cai: o campo é lido, só pela cópia. Resta o ganho de trocar para o bloco primário, que depende de medir 0x34C x 0x6EC. Não li a regra do ESPELHO_DELTA nem a medição que justifica o atraso.

#### Regen % (deteccao relativa de sentado)

- **Endereço:** jogador+0x290 como int16 com sinal
- **Objeto:** jogador
- **Significado:** Sentar soma +100 ao regen; base varia por personagem (-100, 0, 100)
- **Uso no FaustoBot:** IsSitting: sentado = regen >= menor valor visto + 100 (base por objeto, zera por login)
- **Utilidade para o BlazesBot:** Corrige SIT_VALUE=200 fixo do Blazes, que erra em contas com base 0 ou -100. Mesmo campo, leitura diferente.
- **Confiança:** alta
- **Verificação:** refutado (já existe no BlazesBot). O BlazesBot já lê jogador+0x290. blazesbot\core\memory.py:74 define OFF_SIT = 0x290. A linha 725 define SIT_VALUE = 200. Em memory.py:1221-1225, is_sitting faz read_byte(player_field(OFF_SIT)) e compara com SIT_VALUE. Em memory.py:2682 vem ler_bool(OFF_SIT, SIT_VALUE). Consumidores: fada_montagem.py:260, supervisor.py:2437, pcp\reviver.py:84. Faltam duas coisas, que não afetam o veredito. (1) O Blazes lê 1 byte, não int16 com sinal. (2) Compara com o valor fixo 200, não com a base mais um incremento de 100 como o Fausto faz. Isso é só diferença de leitura sobre o mesmo campo. Busquei por 0x290, SIT_, sentad, regen e esta_sentad em blazesbot, sem bot/hollow.

#### Ação atual (sentado pela tecla X)

- **Endereço:** `[[[0x0114514C]+0x8C0]+8]`, byte +8 (`leituras_de_classe.OFF_ACAO_ATUAL`)
- **Objeto:** jogador -> gerente de ação (+0x8C0) -> ação atual (+8); ponteiro 0 = sem ação = parado
- **Significado:** o tipo da ação em curso; 2 = Sit. É o teste que o próprio cliente faz no tratador do evento `SitOrStand` (tecla X), em 0x877500 (`cmp eax,2; sete cl`).
- **Origem:** WBOT v2.96 (`wbot_client.py`, `sit_de`/`sit_ler`), achado pela assinatura `SIT_TRATADOR`. No nosso client.exe a assinatura casou uma vez, em 0x877500, com G = 0x0114514C (o `PLAYER_BASE`) e deslocamento 0x8C0.
- **Uso no BlazesBot:** `leituras_de_classe.sentado_pela_acao`; decide o `Memory.is_sitting` desde 07/12/2026 (interruptor `SENTADO_PELA_ACAO`); a regeneração (jog-16) ficou de reserva para quando a cadeia não lê.
- **Medição (07/12/2026, sonda `observar`, campo `sentado_acao`):** 7 contas, 6 min, ~5.000 amostras. 1.083/1.083 amostras "sentado" iguais às da regeneração, a Fairy Tsuki69 inclusive; ação nula só com a regeneração dizendo "de pé" (1.858/1.858); 1 divergência, num instante de troca.
- **Confiança:** alta

#### NpcOwnerId como detector de pet

- **Endereço:** entidade(CGameNpc)+0xFAC
- **Objeto:** entidade
- **Significado:** id do dono; 0 em mob/NPC. Confiavel com ou sem Pet Fix
- **Uso no FaustoBot:** EntityListReader.PetOf -> GameClient.Pet; separa mob real de pet
- **Utilidade para o BlazesBot:** O Blazes tem o campo (OFF_DONO_DO_PET, lista_de_entidades) mas pet_active le +0x10A8, que o Fix 1 zera. Usar dono==meu id.
- **Confiança:** alta
- **Verificação:** refutado (já existe no BlazesBot). O BlazesBot já lê entidade+0xFAC (dono do pet). `core/coleta_de_pets.py:94` define `OFF_DONO_DO_PET = 0xFAC`, gravado por SetMaster (0x6552D0). `core/coleta_de_pets.py:526` faz `dono = memoria.read_uint(obj + OFF_DONO_DO_PET)`. `core/lista_de_entidades.py:15` documenta "+0xFAC dono do pet", `:30` define `BYTES_DA_ENTIDADE = 0xFB0` e `:87` faz `unpack_from("<I", e, 0xFAC)`. Confirmado: `pet_active()` em `core/memory.py:76` e `:1260` usa `OFF_PET_ACTIVE = 0x10A8`, que o Fix 1 zera (`core/patch_do_cliente.py:38`, `core/coleta_de_pets.py:7`). Não encontrei no BlazesBot um uso de "dono == meu id" para detectar o pet em `pet_active()`. Esse uso é só uma melhoria possível. O campo e a leitura em si já existem.

#### Contador de entidades da lista

- **Endereço:** [gerenciador]+0x164
- **Objeto:** gerenciador
- **Significado:** quantidade de entidades
- **Uso no FaustoBot:** EntityListReader.Count
- **Utilidade para o BlazesBot:** Nenhuma nova: o Blazes ja le o mesmo campo como OFF_TAMANHO_DA_ARVORE.
- **Confiança:** alta
- **Verificação:** refutado (já existe no BlazesBot). blazesbot\core\coleta_de_pets.py:96 `OFF_TAMANHO_DA_ARVORE = 0x164` (std::map de entidades em gerente+0x158); linha 503 `memoria.read_uint(gerente + OFF_TAMANHO_DA_ARVORE)`. Mesmo campo [gerenciador]+0x164, lido como contagem de entidades.

#### Zeragem do array de criaturas visiveis (DR Lure reset)

- **Endereço:** 0x0107C710, 0x48 bytes zerados, 4 bytes por escrita
- **Objeto:** array estatico de criaturas
- **Significado:** array de ate 255 ponteiros refeito por quadro; Raaski zera 0x48 bytes no Force Reset
- **Uso no FaustoBot:** EntityListReset.Clear, so no clique do usuario
- **Utilidade para o BlazesBot:** Uso de escrita; Blazes proibe write_position mas nao esta claro sobre isto. So se aparecer necessidade de Lure. Confirma que o array comeca em 0x0107C710.
- **Confiança:** baixa
- **Verificação:** refutado (já existe no BlazesBot). blazesbot/core/memory.py:474 define ADDR_ENTITY_SCAN_BASE = 0x0107C6B0, que é 0x0107C710 menos o rebase de 0x60. Esse é o mesmo array de ponteiros de criaturas, de 4 bytes por slot. Memory.entidades_vivas (memory.py:1816-1817) lê esse array com read_uint(ADDR_ENTITY_SCAN_BASE + i*4) para i até 512 (LIMITE_DE_ENTIDADES, memory.py:473). O valor literal 0x107C710 não aparece no blazesbot, nem fora de hollow/ (grep sem resultado). O que o BlazesBot não tem é a ESCRITA que zera 0x48 bytes (Clear/Force Reset), e write_position continua proibido. A leitura do array já existe. O BlazesBot também tem a leitura alternativa da lista circular do gerenciador, [client+0xD44BEC]+0x160, em core/lista_de_entidades.py.

#### Parsing do PE (secao de codigo)

- **Endereço:** base+0x3C (e_lfanew); pe+6, pe+20; sec+8/+12/+36 (0x20 = CNT_CODE)
- **Objeto:** cabecalho PE
- **Significado:** localiza a faixa de .text
- **Uso no FaustoBot:** PetFix.CodeSection e FrameLimit.Locate limitam varreduras ao codigo
- **Utilidade para o BlazesBot:** Limitar scan de assinatura a .text (ja usam RVAs fixos; so util se for migrar para assinatura).
- **Confiança:** baixa
- **Verificação:** refutado (já existe no BlazesBot). blazesbot/core/fps_do_cliente.py:379-389, função _secao_de: lê e_lfanew em 0x3C, NumberOfSections em pe+6, SizeOfOptionalHeader em pe+20 e a tabela de seções em sec+8/+12 (tamanho virtual e RVA). Ela devolve (início, fim) da seção que contém um RVA. O uso está em fps_do_cliente.py:373, onde `codigo` limita a varredura de vtables. O BlazesBot já faz a leitura equivalente de PE. Só não lê o flag 0x20 (CNT_CODE) em sec+36: a seção é escolhida por RVA, não pelo flag. Grep por e_lfanew, CNT_CODE, 0x20000000, SizeOfCode e NumberOfSections em blazesbot/ (sem bot/hollow) não achou outro parser.

## 3.5 O que o WBOT usa e o ClientGate ainda não (05/12/2026)

Origem: `D:\Versoes do Bot\WBOT\v2.100\wbot_client.py`, perfil `OFICIAL_2026`
(cliente de 13.127.680 bytes, o que roda hoje). O WBOT usa endereços fixos por
perfil; os valores abaixo foram **resolvidos por assinatura no cliente vivo**
(sonda só de leitura, 2 clientes, 05/12/2026), pelo mesmo método do
`client_gate_patterns` (`_string_ref_object`: `push "texto"; mov ecx, objeto`).
Todos bateram com o perfil do WBOT. Desde 05/12/2026 o `resolver` do
ClientGate acha todos sozinho (conferido nos 11 clientes abertos) e os três
comandos estão **vivos**, medidos com a sonda `comando` da `live-game-test`:

- **Sair do time** (`team_leave`, `bot/team.SAIR_DO_TIME_PELO_JOGO`): na
  conta16, `uiTeamHaveTeam()` foi de `true` a `false`, e o líder ficou sem time.
- **Pick Mode** (`team_pick_mode`, `bot/pick_mode.PICK_MODE_PELO_JOGO`): o chat
  do líder mostrou "Pick mode has been set to Dice." e depois "...to Free.".
  O campo não está nos primeiros 0x800 bytes do sistema de time. O "Golden" do
  PCP segue pelo menu: o chat mostra um "Distribute mode" à parte (cores), que
  deve ser outro atributo do `set_attrib`, ainda não medido.
- **TAB** (`target_nearest`, `core/tab_pelo_jogo.TAB_PELO_JOGO`): na conta09,
  15 chamadas seguidas trocaram o alvo todas as vezes, em ciclo por 6 mobs vivos.
  800 chamadas não mexeram na memória do cliente além do ruído de um controle
  parado (+0,19 MB contra -1,1 e +0,76 MB) e os handles ficaram iguais. No APP
  o TAB vai pelo jogo só enquanto a bolsa e a macro estão quietas: o detector
  de teclado mudo usa "o TAB trocou o alvo" como prova de que a entrada vive,
  e com uma das outras duas acusando o TAB volta à tecla para depor.

| conceito | absoluto | como achar sem endereço fixo | uso no WBOT |
|---|---|---|---|
| evento `c2s_team_leave` | 0x0106D638 | `_string_ref_object("c2s_team_leave")` | `WBOTL`: sair do time; envio sem argumento |
| evento `c2s_team_set_attrib` | 0x0106D710 | `_string_ref_object("c2s_team_set_attrib")` | `WBOTF<n>`: Pick Mode = `set_attrib(1, n)`, n 1 Free, 2 Dice, 3 Teamlead |
| evento `c2s_team_agree_invite` | 0x0106D680 | já resolvido pelo ClientGate | aceite de convite |
| evento `c2s_team_invite_by_name` | 0x0106D4D0 | já resolvido pelo ClientGate | convite |
| envio sem argumento (`send0`, `ret 8`) | 0x00A71B60 | `send_event - 0x20`; bytes `8B 44 24 08 8B 54 24 04 6A 00 50 52 51 E8` | leave |
| envio de 1 EvParam (`send_event`, `ret 0x10`) | 0x00A71B80 | já resolvido pelo ClientGate | interagir, abrir corpo |
| envio de 2 EvParam (`send_event2`, `ret 0x18`) | 0x00A71BA0 | já resolvido pelo ClientGate | Pick Mode: `[0, evento, 'i', 1, 'i', n]` |
| objeto do TAB (`TargetNearestEnemy`) | 0x01145EF0 | `_string_ref_object("TargetNearestEnemy")` | TAB sem tecla |
| gestor de eventos de ação | 0x009F6AA0 | o `call` antes do `uiSkill_NormalAttack` (`8B 42 5C FF D0 68`) | `gestor()` → `[vt+0x5C]` → `dispara(evento, {'i', 1})` |
| disparo do evento de ação (`ret 0xC`) | 0x00A00E90 | alvo do `call` no fim do mesmo padrão | idem |
| câmera (`CCamera`) | [0x01170054] +0x48 | não procurado | `FreeXXX`: câmera livre, 0/1 |

Ressalvas do próprio WBOT: o `leave` só foi aceito pelo servidor quando saiu
pelo canal do **sistema de time** (o mesmo `this` do nosso `team_invite`), não
pelo canal global; e `uiUserHelpInteractiveByClassId` com OBJETO derrubava a
conexão (o WBOT trocou por `EV_C2S_Interactive`, que o nosso `interact` já usa).

## 3.9 Medição ao vivo dos ponteiros novos (09/11/2026)

Comando: `rodar.ps1 <saida> 90 ponteiros --teto 40 --passo 4` da skill `live-game-test` (só leitura, 10 clientes, 100 amostras, zero erro de leitura).

| ponteiro | resultado | veredito |
|---|---|---|
| classe `jog+0xF4` | Wizard 4, Fairy 2, Tamer 6, estável por personagem | vivo |
| velocidade % `jog+0x254` (cópia `+0x5F4`) | a pé 100 ou 107 (97 amostras), montado 196 ou 220 (3 amostras); cópia sempre igual | vivo; sem uso: `OFF_MOUNT` já responde |
| nome da área `[[[[jog+0x7F8]+0x14C]+0x10C]+0xEC]+0x14` | 84 de 100 iguais à `CHAIN_LOCATION`; 16 diferentes (`Happiness Hall Dungeon` × `Black Wind Camp Dungeon`, `Ghost Din Woods` × `Secret Cemetery`) | vivo; são níveis diferentes do lugar, então não substitui `CHAIN_LOCATION`, que alimenta `core/lugares.py` |
| caixa de confirmação `[0x012DB924]+0x100` | sonda de 40 min, 11.930 amostras: 1 em 8, 0 no resto; nas 8, `modal_open` também verdadeiro | vivo; `modal_open` já responde, sem ganho medido em trocar |
| `ADDR_MODAL` (nosso) | sem caixa guarda um ponteiro; `modal_open` filtra pela plausibilidade e foi verdadeiro em 10 de 11.930 amostras, cobrindo as 8 da caixa do FaustoBot | funciona com o filtro; as 2 amostras a mais não foram explicadas |
| posição do membro `membro+0x5C/+0x60` (int) | distância à posição real: mediana 1, p90 2, máximo 4,1 (n=278, amostras com até 4 s de diferença) | vivo |
| marcador `membro+0x7C` | válido nos slots 0 a 3; no slot 4 o endereço cai em `time+0x3D8`, o tamanho do time | use só nos slots 0 a 3 |
| lista de venda `[0x010738F8]+0x7EC` | 0 em 90, 9 em 10 (guarda o último valor, como o FaustoBot diz) | legível; falta medir com a janela aberta |
| cena BLS `[jog+0x7F8]+0x154` | não nulo em todas | legível; sem uso definido |
| linha da janela de quest (`core/janela_de_quest.py`) | 1ª leitura com a janela nunca aberta: 2,2 s (duas varreduras); depois de achada, fica em cache | chamar só depois de abrir o diálogo |
| Break Point `jog+0x3E0`, passiva `jog+0x3E4` | 0 em todas; não há Monk nem Assassin entre os 10 clientes | não medido nas classes que usam |

## 3.10 Ponteiros vistos na engenharia reversa do cliente (21/12/2026)

Origem: desmontagem e descompilação do `client.exe` 6403 (`docs/cliente/`, relatório de cada frente em `docs/cliente/<frente>.md`; ranking em `docs/cliente/SINTESE.md`). **Nenhum foi usado pelo bot ainda.** Estado "observado" quer dizer visto na desmontagem ou numa leitura pontual. "Medido ao vivo" quer dizer lido (só leitura) em 11 a 15 clientes abertos em 21/12/2026, com os scripts `ui_arvore.py`, `net_estado.py` e `skill_buff.py` de `Descobertas\scripts`; relatórios em `docs/cliente/prova_*.md`. Só vira "vivo" depois de usado pelo bot e conferido contra a fonte atual no mesmo instante.

| id | endereço | significado | estado |
|---|---|---|---|
| re-ui-mgr | `0x012CE2E0` | gerenciador de UI, objeto inline (dword 0 = vtable `0x00F2D778`; não está "morto"). `+0x7C` sentinela da lista de camadas (nó: próximo `+0`, anterior `+4`, widget `+8`); `+0x78` vale 0. `+0x60` é o `0x012CE340` que `int-16` chama de "rebase": é um ponteiro de heap diferente por cliente (que o rebase seja coincidência é inferido) | **medido ao vivo 21/12/2026** (só leitura): mesmo endereço e 8 camadas em 15 clientes; resolução por nome em 0,1 a 3,6 ms, igual ao scan do heap (2,3 a 3,3 s) em 6 de 6 janelas. Nenhum cliente estava no login |
| re-ui-widget | widget `+0x1F4` / `+0x1F8` / `+0x20C` | `+0x1F4` contêiner (filhos em `cont+0x14`), `+0x1F8` pai, `+0x20C` nome (`std::string`, tamanho `+0x21C`, capacidade `+0x220`) | observado |
| re-ui-flags | widget `+0x240` | bit 0 visível, bit 7 habilitado (`0x4187` = visível e habilitado). `getVisible` (`0x00BE3790`) exige bit 0 em todos os pais. Reabre `int-26` | observado; ao vivo: o bit 0 da bolsa (`frmItemEx`) **pisca de verdade** (zeros isolados em 5 clientes, 40 amostras); diálogo, mapa e quest ficaram estáveis. O relógio `+0x33C` da bolsa ficou em 0 em todos, então não serve de contraprova |
| re-ui-estado | `0x012CE3D8` foco, `0x012CE3DC` captura, `0x012CE3E0` passagem do mouse, `0x012CE3E4` arrasto, `0x012CE3E8` teclado | globais de estado da UI | observado |
| re-ui-texto | edit `+0x454/+0x458` | lista de linhas (vtable `0x00EB7700`); item (vtable `0x00EB76B8`) com texto em `item+0x10`. Diverge dos offsets de `core/janela_de_quest.py` | observado |
| re-net-obj | `[[[0x01144BE8]+4]+0x20]` | `EV_NetClientTcp` (vtable `0x00F2361C`). Ponteiro 0 = sem conexão | **medido ao vivo 21/12/2026**: cadeia, vtable e `mgr+0x24 = 1` em 11 de 11 clientes (660 leituras) |
| re-net-estado | obj `+0xF4` | 3 = conectado. O estado 4 (desconectado) dura cerca de um quadro (inferido), então **o sinal útil de queda é a cadeia passar de não nula para 0**, depois de o cliente já ter sido visto em 3, e não `+0xF4 == 4` | estado 3 e motivo 1 em todas as leituras; **a queda real nunca foi observada** (nenhum cliente caiu no período) |
| re-net-motivo | obj `+0x15C` | motivo da queda: 3 tempo esgotado (180 s), 4 recv, 6 sequência, 7 tamanho do dado, 8 leitura. Em cliente são vale 1 | motivos 3, 4 e 8 por desmontagem; 1 medido |
| re-net-stats | obj `+0x168/+0x16C` pacotes, `+0x178/+0x17C` bytes, `+0x180` RTT (muda a cada ~30 s), `+0xFC` último recv, `+0x124` fila de envio | estatísticas de conexão. Contadores sobem em todos; cliente parado fica até 27 s sem receber (limiar de queda abaixo de 60 s dá falso positivo) | medido ao vivo |
| re-skill | `[ent+0x840]` | `CSkillContainer` (vtable `0x00E957DC`, 15 de 15 clientes). Lista de skills: sentinela `+0x15C`, quantidade `+0x160`; nó `+0` próximo, `+8` id, `+0xC` objeto. Objeto: byte `+0x10` flag, ushort `+0x12` id, dword `+0x18` fim da recarga (`timeGetTime`). Global: `+0x23C` fim, `+0x240` duração (1000 ms). **Pronta = `int32(fim - agora) <= 0` e `int32(gfim - agora) <= 0`; não usar a flag** (cache preguiçoso: flag 0 com fim no futuro em 10 a 20% das amostras; `fim == 0` = nunca usada) | **medido ao vivo 21/12/2026** (7 clientes, 150 amostras a 5 Hz): a recarga decresce no ritmo do relógio local, sem deriva. Não cobre nível, mana, alcance nem alvo. Comparação direta com `uiSkill_GetMySkillMaskValue` não feita (ele devolve 0 uma vez com recarga correndo) |
| re-efeitos | `[ent+0x840]+0x1D0` sentinela, `+0x1D4` quantidade | lista de efeitos (buffs). Nó: `+0` próximo, **`+8` ponteiro do objeto efeito** (o `+0xC` é o contador do smart pointer, não é o objeto). Objeto: ushort `+0` id do efeito, `+0x2C` ponteiro da classe, byte `[classe+0x9A5]` oculto (ex.: 12510 Enlightenment; descartar os ocultos, como o `EffectList`). Ids de efeito e de skill são espaços diferentes (efeito 714 = Born of Fire, skill 714 = Break Soul). Nomes em `effect_desc.csv` | **medido ao vivo** em 15 clientes (quantidade bate; buffs entram e saem, ex. 705 Raging Fire a cada 10 s). Buff no alvo e duração restante não medidos |
| re-morte | ent `+0xE30` byte; `+0xE34/+0xE38` segundos Unix; relógio `0x0117B2C8` | estado de morte e prazo do cadáver | observado, jogador morto nunca visto |
| re-acao | `[jog+0x8C0]` → `+8` → byte `+8` | tipo de ação: 1 Practice, 2 Sit, 3 PlayPose, 4 PrePose, 6 Clear, 7 MoveTo, 8 SetPos, 9 Melee, 0xA Range, 0xB BeatenDown, 0xC Throw, 0xD Born, 0xE BusMoveTo, 0x10 Passive, 0x11 Fishing | observado em parte |
| re-npc-tipo | NPC `+0xEF6` (2 mob, 3 pet/fada), `[NPC+0xF2C]` linha da tabela | tipo e TableId | inferido |
| re-laco | `0x00B28160`; contador `0x012BFEA0`; `timeGetTime` em `0x009F26F0`; `Sleep` em `0x009F2870` | laço de quadro (Sleep(1) depois do quadro em 7 de 8 voltas) | observado |
| re-profiler | `0x0074E9E0`; contadores `0x011444E8/EC/F0/F4`, `0x0114434C`, `0x01144348` | profilador "client tick time" | semântica não desmontada |
| re-expr | contexto `0x0061B060`, modo `ctx+0xD8`, ator `ctx+0xDC`; `ActorDPS` `0x0061D870`, `Distance` `0x0061E710`, `AddHate` `0x00623280` | avaliador de fórmulas `CExpr_*` | observado |
| re-ghttp | `0x0074C170` | `sendGhttp` (mensagem `0x40A`); id extra `[0x01144354]` a cada 30 envios | observado |

Funções de apoio já descompiladas ficam em `Descobertas\dados\c\<VA>.c`; a lista completa de funções, strings, símbolos e imports do executável está em `Descobertas\dados\ghidra\`.

## 4. Divergências entre os bots

### Ponteiro estatico do time

- **FaustoBot:** [0x01145250] (TeamPointer, 4 clientes em 12/10/2026)
- **BlazesBot:** 0x0106D388 (ADDR_TEAM = ADDR_TEAM_SIZE 0x0106D328 + 0x60; 6 clientes, 31/08/2026)
- **Qual parece certo:** Os dois dizem estar vivos e usam +0x3D8 e stride 0x88, entao podem ser caminhos distintos para a mesma struct. Medir os dois no mesmo instante antes de trocar.

### Maximo de MP

- **FaustoBot:** base +0x34C, buff +0x350 (bloco primario)
- **BlazesBot:** base +0x6EC, buff +0x6F0
- **Qual parece certo:** 0x34C + 0x3A0 = 0x6EC, e o Blazes ja descreve +0x3A0 como copia atrasada. O Fausto aponta o primario. Medir 0x34C x 0x6EC.

### Sentado

- **Nome conflitante:** —
- **FaustoBot:** +0x290 int16 com sinal; sentado = regen >= menor valor visto + 100 (bases -100, 0, 100)
- **BlazesBot:** desde 25/11/2026 `Memory.is_sitting` usa a regra do Fausto (`core/leituras_de_classe.LeitorDeSentado`). Antes: byte fixo 200.
- **Qual parece certo:** Fausto. A regra fixa 200 so serve para base 100 (FausTOP) e erra em ASSchineer (0 -> 100) e IceFeeIings (-100 -> 0).
- **Medido 25/11/2026 (Fairy Tsuki69, conta12):** -300 de pe e -200 sentada (bytes 212/254 e 56/255). Com o 200 fixo ela era lida sempre de pe e o bot apertava X sem parar; com a base relativa a leitura acompanhou o X ao vivo.

### Nome da area/localizacao

- **FaustoBot:** [[[[jogador+0x7F8]+0x14C]+0x10C]+0xEC]+0x14, conferida em 12 contas
- **BlazesBot:** [jogador+0x7F8, +0xF4] depois texto +0x44C; 3 interpretacoes, 2 falhas em producao
- **Qual parece certo:** Fausto: cadeia com nomes de estruturas (SSceneClass::GetAreaUser) e conferencia ampla.

### Leitura do nome (std::string)

- **FaustoBot:** Texto inline se capacidade < 16; senao ponteiro
- **BlazesBot:** Memory._nome_da_entidade le ponteiro primeiro e inline depois ('o1Shaman' se inverter); lista_de_entidades usa a regra da capacidade
- **Qual parece certo:** Fausto: a capacidade e o criterio do MSVC e dispensa heuristica.

### Pet ativo

- **FaustoBot:** jogador+0x10A8 e morto (Fix 1 apaga a escrita); usa NpcOwnerId (+0xFAC) das entidades
- **BlazesBot:** OFF_PET_ACTIVE le +0x10A8, que com Fix 1 fica em zero
- **Qual parece certo:** Fausto. Para o Blazes: dono == meu id na lista de entidades.

### Bolsa: contagem de itens

- **FaustoBot:** Nao existe na memoria (BagItems = 0, contagem por imagem)
- **BlazesBot:** CHAIN_BAG_1/2/3 acham a contagem (filtro 0..200)
- **Qual parece certo:** Blazes: achou o que o Fausto nao achou.

### Ponteiro de selecao em jogador+0x808

- **FaustoBot:** entidade+0x808 e a proxima entidade na mesma celula
- **BlazesBot:** Ponteiro herdado do alvo; calibracao reprovou com 96% de erro e os comentarios se contradizem
- **Qual parece certo:** Fausto: explica o erro de 96% medido pelo Blazes.

### Largura de nivel e percentual de HP

- **FaustoBot:** +0x3C4 ushort; +0xE4 ushort, MaxHp = trunc(pct/100 x (base+buff))
- **BlazesBot:** byte em memory.py, uint16 em lista_de_entidades; +0xE4 como byte no jogador com '>=100 subtrai 100'
- **Qual parece certo:** Fausto (ushort); o proprio lista_de_entidades do Blazes ja le uint16.

### Estado do endereco 0x012CE35C (erro/modal)

- **FaustoBot:** Morto, nao reencontrado apos o patch; login por imagem e IsInGame
- **BlazesBot:** ADDR_MODAL em uso por seletor, com candidato +0x60; ja documentado como quebrado
- **Qual parece certo:** Os dois concordam que e fragil. Para confirmar caixas, UiPointer 0x012DB924 +0x100 foi verificado em 12 clientes.

### Array de criaturas visiveis

- **FaustoBot:** Comeca em 0x0107C710, ate 255 ponteiros
- **BlazesBot:** ADDR_ENTITY_SCAN_BASE 0x0107C6B0, 512 slots ate 0x0107CEB0; acerto sozinho de 62%
- **Qual parece certo:** Mesma tabela: 0x0107C710 = 0x0107C6B0 + 0x60. O Fausto a considera nao confiavel como fonte, e o Blazes chegou a mesma conclusao (62%). Preferir a lista de entidades 0x01144BEC.

### Uso do endereco 0x0117B2DC

- **FaustoBot:** 0x0117B2D8 e 0x0117B2DC devem ser iguais; o dono da lista de EvProcess
- **BlazesBot:** ADDR_DIALOG_ROOT = 0x0117B2DC com cadeia de dialogo
- **Qual parece certo:** Indefinido. Conferir se o dono da lista de timers e o objeto da cadeia de dialogo, ou se o Blazes leu um valor que apenas repete.

### Camera padrao

- **FaustoBot:** yaw 0, pitch 40, distancia 380 (Raaski grava 200)
- **BlazesBot:** Pose (450.0, 0.0, 36.0)
- **Qual parece certo:** Escolha de projeto, nao erro: os dois escrevem nos mesmos campos. O Blazes precisa manter a pose medida para os templates de tela.

### Status de LoginQueue 0x011BDF1C

- **FaustoBot:** Morto/nao verificado apos o patch
- **BlazesBot:** Vivo e em uso no login (queue_text)
- **Qual parece certo:** Blazes: tem uso real e confirmado, o Fausto so herdou o valor.

## 4.1 Em comum: mesmo dado, uso comparado

### ImageBase

- **Endereço:** 0x00400000
- **Uso no FaustoBot:** Base somada aos RVAs; base de scans de codigo/RTTI
- **Uso no BlazesBot:** IMAGE_BASE em core/memory.py; medido em 6 clientes

### PlayerPointer / PLAYER_BASE

- **Endereço:** 0x0114514C ([client+0xD4514C])
- **Uso no FaustoBot:** Base de toda leitura do personagem; IsInGame no login
- **Uso no BlazesBot:** Raiz de quase toda leitura; Memory.alive/hp/mp
- **Diferença:** Mesmo endereco (rebase +0x60 sobre 0x00D450EC). Comentario do Blazes ainda diz 0x011450EC.

### Nome (std::string)

- **Endereço:** obj+0xBC, tamanho +0xCC, capacidade +0xD0
- **Uso no FaustoBot:** ReadName: inline se cap<16, senao ponteiro; valida tamanho 1..64
- **Uso no BlazesBot:** OFF_NAME; Memory._nome_da_entidade; lista_de_entidades._nome
- **Diferença:** nenhuma desde 13/12/2026: `memory._nome_da_entidade` usa a regra da capacidade (`lista_de_entidades._nome`). O texto abaixo que fala em ponteiro primeiro é histórico.

### Posicao X/Y e escala

- **Endereço:** obj+0x810 / +0x814 (float), divisor 20
- **Uso no FaustoBot:** PlayerReader.Position, EntityListReader, NpcTalker
- **Uso no BlazesBot:** OFF_X/OFF_Y, position, navegacao
- **Diferença:** Nenhuma.

### HP atual

- **Endereço:** obj+0x3B8 int32
- **Uso no FaustoBot:** PlayerHp; em mob e percentual
- **Uso no BlazesBot:** OFF_HP; mob normalizado em 100
- **Diferença:** Nenhuma.

### MP atual

- **Endereço:** jogador+0x3BC int32
- **Uso no FaustoBot:** PlayerMp -> MpPercent
- **Uso no BlazesBot:** OFF_MP, mana_pct
- **Diferença:** Nenhuma.

### Nivel

- **Endereço:** obj+0x3C4
- **Uso no FaustoBot:** ushort, jogador e entidade
- **Uso no BlazesBot:** byte em memory, uint16 em lista_de_entidades
- **Diferença:** Largura diferente; Fausto ushort.

### HP base / buff / percentual

- **Endereço:** obj+0xDC, +0xE0, +0xE4
- **Uso no FaustoBot:** MaxHp = trunc(pct/100 x (base+buff)); +0xE4 ushort (100 sem bonus)
- **Uso no BlazesBot:** OFF_MAX_HP, OFF_HP_BUFF, OFF_HP_PLUS
- **Diferença:** Blazes le +0xE4 como byte no jogador e uint16 na lista; formula do Fausto e multiplicativa.

### Classe

- **Endereço:** obj+0xF4 int32 (2 Fairy, 3 Assassin, 4 Wizard, 6 Tamer, 7 Monk)
- **Uso no FaustoBot:** PlayerReader.Class; decide rotina por classe
- **Uso no BlazesBot:** Memory.classe() novo, nao commitado; lista_de_entidades le +0xF4
- **Diferença:** Blazes tomou do FaustoBot; ainda sem chamador.

### Em combate

- **Endereço:** jogador+0x854 byte
- **Uso no FaustoBot:** InBattle; espera sair antes de montar/sentar
- **Uso no BlazesBot:** OFF_BATTLE; decide fluxo da BC
- **Diferença:** Nenhuma.

### Sentado

- **Endereço:** jogador+0x290
- **Uso no FaustoBot:** int16 de regen, relativo (+100)
- **Uso no BlazesBot:** byte == 200
- **Diferença:** Campo igual, leitura diferente (ver divergencias).

### Montaria

- **Endereço:** jogador+0x8B0
- **Uso no FaustoBot:** uint != 0 depois de ~5 s
- **Uso no BlazesBot:** int != 0
- **Diferença:** Nenhuma.

### Acao (andando)

- **Endereço:** jogador+0xED0 uint16, 1 = andando
- **Uso no FaustoBot:** IsMoving; espera chegada do andador
- **Uso no BlazesBot:** Memory.em_movimento(), novo, sem chamador
- **Diferença:** Blazes ainda nao mediu.

### Dinheiro

- **Endereço:** jogador+0x410 (copia +0x7B0)
- **Uso no FaustoBot:** PlayerReader.Money (1 gold = 10000)
- **Uso no BlazesBot:** OFF_GOLD; OFF_GOLD_ESPELHO +0x7B0
- **Diferença:** A copia +0x7B0 do Fausto e o espelho atrasado do Blazes (0x410+0x3A0).
- **Qual dinheiro:** o UNBOUND (sobe com a venda, não baixa com compra em NPC paga pelo Bound). O endereço do Bound ainda não é conhecido. Compra em NPC NÃO se confirma por este campo (`docs/REGRAS-DO-JOGO.md`, "Venda e bolsa"). [inferido do log, 13/11/2026]

### Copias do bloco de status (+0x3A0)

- **Endereço:** +0x494 classe, +0x5F4 velocidade, +0x630 regen, +0x780 BP, +0x784 SinPassive, +0x7B0 dinheiro
- **Uso no FaustoBot:** Anotadas como campo que repete
- **Uso no BlazesBot:** ESPELHO_DELTA 0x3A0: copia atrasada ~204 ms (HP +0x758, MP +0x75C, XP +0x768, ouro +0x7B0)
- **Diferença:** O Blazes explica a causa (copia atrasada); o Fausto so nota a repeticao.

### TargetId

- **Endereço:** 0x0115CB80
- **Uso no FaustoBot:** TargetReader.TargetId; checa IsSelf e HP do alvo
- **Uso no BlazesBot:** ADDR_TARGET_ID (rebase +0x60 de 0x0115CB20)
- **Diferença:** Nenhuma.

### Id da entidade

- **Endereço:** entidade+0x08
- **Uso no FaustoBot:** EntityId; igual ao no da lista
- **Uso no BlazesBot:** OFF_ENTITY_ID
- **Diferença:** Nenhuma.

### Flags: bit0 = sou eu

- **Endereço:** entidade+0x0C
- **Uso no FaustoBot:** EntityInfo.IsSelf
- **Uso no BlazesBot:** Entidade.eu
- **Diferença:** Nenhuma.

### Vtables de jogador e NPC

- **Endereço:** 0x00E8C0D4 (CGameUser), 0x00E9FE44 (CGameNpc)
- **Uso no FaustoBot:** Classifica Player/Npc
- **Uso no BlazesBot:** VTABLE_JOGADOR / VTABLE_NPC
- **Diferença:** Nenhuma.

### Dono do pet

- **Endereço:** entidade+0xFAC
- **Uso no FaustoBot:** NpcOwnerId, base de PetOf
- **Uso no BlazesBot:** OFF_DONO_DO_PET
- **Diferença:** Nenhuma de endereco.

### Id do pet no jogador

- **Endereço:** jogador+0x10A8
- **Uso no FaustoBot:** PlayerPetId: constante morta, so alvo dos NOPs
- **Uso no BlazesBot:** OFF_PET_ACTIVE / OFF_PET_DO_DONO; coleta_de_pets
- **Diferença:** Fausto o descarta; Blazes o usa e criou uma tabela propria.

### Gerenciador de entidades e lista circular

- **Endereço:** [0x01144BEC]; cabeca +0x160; contagem +0x164; no +0x0 prox, +0x8 id, +0xC entidade; limite 4096
- **Uso no FaustoBot:** EntityListReader (Nodes/Find/All/PetOf)
- **Uso no BlazesBot:** GERENCIADOR / lista_de_entidades.ler, portado do Fausto
- **Diferença:** Nenhuma.

### Time: tamanho, stride e nome

- **Endereço:** time+0x3D8 tamanho; stride 0x88; 1o nome time+0x144 (Fausto 0x13C+0x08)
- **Uso no FaustoBot:** TeamReader.Size/Members
- **Uso no BlazesBot:** OFF_TAMANHO_DO_TIME, OFF_PRIMEIRO_MEMBRO, PASSO_ENTRE_MEMBROS
- **Diferença:** Mesma struct. O ponteiro estatico que leva a ela diverge (ver divergencias).

### HP e MP maximos do membro

- **Endereço:** Fausto membro+0x3C / +0x44 (base 0x13C) = Blazes +0x34 / +0x3C (base 0x144) = time+0x178 / +0x180
- **Uso no FaustoBot:** MemberMaxHp, MemberMaxMp; sem consumidor
- **Uso no BlazesBot:** OFF_MEMBRO_HP (suspeito de ser maximo), OFF_MEMBRO_MANA_MAXIMA
- **Diferença:** Mesmo offset absoluto. O Fausto confirma que e o maximo; vida atual de membro nao achada por nenhum dos dois.

### Camera

- **Endereço:** [0x01170054]; +0x5C giro, +0x60 inclinacao, +0x64 distancia atual, +0x68 desejada
- **Uso no FaustoBot:** GameCamera.Set grava as quatro (padrao yaw 0, pitch 40, dist 380)
- **Uso no BlazesBot:** ADDR_CAMERA_VIVA (ADDR_CAMERA 0x0116FFF4 + 0x60); set_camera; pose (450, 0, 36)
- **Diferença:** Mesmo ponteiro e campos. A gravacao em +0x68 esta no working tree do Blazes, nao commitada (commit 00559e0).

### Janela de quest (edtTest)

- **Endereço:** nome 'layWorld.frmTaskEx.edtTest'; +0x2A4 documento; vtable 0x00ED77AC; doc+0xC linhas, linha +0x10/+0x14, item +0x18
- **Uso no FaustoBot:** QuestWindowReader.RequirementsLine (3a linha) em QuestTalker
- **Uso no BlazesBot:** core/janela_de_quest.py, sem chamador
- **Diferença:** Porte do Fausto.

### Fila de login e erro de login (modal)

- **Endereço:** 0x011BDF1C (fila); 0x012CE35C (erro/modal)
- **Uso no FaustoBot:** Marcados mortos/nao verificados; login por imagem e IsInGame
- **Uso no BlazesBot:** ADDR_QUEUE em uso; ADDR_MODAL e candidato +0x60 (0x012CE3BC)
- **Diferença:** Fila viva no Blazes e morta no Fausto; modal quebrado nos dois.

### Limpeza de timers (EvProcess)

- **Endereço:** [0x0117B2D8] (+4 repete); lista em dono+0xC8; metodo 0x00A807E0; chamada 0x009F2B66; vtables 0x00F1727C, 0x00F172D4; campos timer +0x20/+0x28/+0x3C/+0x44
- **Uso no FaustoBot:** TimerListCleanup, TimerJanitor a cada 5 min (min. 10.000 parados)
- **Uso no BlazesBot:** limpeza_de_timers (Zelador), supervisor
- **Diferença:** Mesmos enderecos e criterio.

### Limitador de quadros (FPS)

- **Endereço:** metodo 0x00B28160; construtor 0x00B1DE98; vtable 0x00F24974; intervalo obj+0x3C (30 -> 16); validade obj+0x15C
- **Uso no FaustoBot:** FrameLimit, 60 FPS no login e menu
- **Uso no BlazesBot:** fps_do_cliente (nasce desligado)
- **Diferença:** Mesmos enderecos.

### Pet Fix 1/2/3

- **Endereço:** 0x009CFA0B, 0x00457A02, 0x0044B897 (6 bytes, NOP)
- **Uso no FaustoBot:** PetFix.Apply por assinatura unica
- **Uso no BlazesBot:** patch_do_cliente; Fix 1 desviado para tabela propria; Fix 3 desligado por padrao
- **Diferença:** Blazes redireciona o Fix 1 e instala o cave de limpeza.

### Holder de cena do jogador

- **Endereço:** jogador+0x7F8
- **Uso no FaustoBot:** Inicio da cadeia da localizacao; Fix 3 solta este objeto
- **Uso no BlazesBot:** CHAIN_LOCATION e Fix 3 (objeto de cena, vtable 0xEAB1E4)
- **Diferença:** O seguimento da cadeia e diferente (ver divergencias).

### Janela de venda

- **Endereço:** nenhum comum
- **Uso no FaustoBot:** SellListPointer 0x010738F8
- **Uso no BlazesBot:** venda por CHAIN_BAG e imagem
- **Diferença:** Cada lado leva um caminho diferente para o mesmo fim.

## 4.2 Só no BlazesBot

### Bolsas (contagem de itens)

- **Endereço:** [0x0114514C] +0x838,+0xC4,+{0x0|0x4|0x8},+0x8,+0x10 (CHAIN_BAG_1/2/3)
- **Uso no BlazesBot:** Memory.bag_count na venda e rotina; o Fausto declara essa leitura inexistente (BagItems = 0, contagem por tela)

### Bolsa aberta

- **Endereço:** [0x012CE340] +0x18,+0x5C4,+0,+0xC,+0x1F8,+0x42C,+0xBA0 (902 fechada / 903 aberta)
- **Uso no BlazesBot:** Memory.bag_open, algum_painel_aberto (ADDR_UI_ROOT, rebase +0x60)

### Dialogo de NPC aberto

- **Endereço:** [0x0117B2DC] +0x70,+0x56C,+0xC,+0x4,+0x42C,+0x1F8,+0x240 (16774/16775)
- **Uso no BlazesBot:** Memory.dialog_open; template ainda decide

### Painel Quest aberto

- **Endereço:** 0x012D0C78
- **Uso no BlazesBot:** quest_aberto em algum_painel_aberto, 0/1

### Ultima janela focada

- **Endereço:** 0x012CE3D8 (ADDR_PAINEL_ABERTO); 0x012CE3E0 reprovado
- **Uso no BlazesBot:** Sinal parcial de dialogo de UI a frente; zero nao prova nada

### Janelas por varredura

- **Endereço:** VTABLE_DA_JANELA 0x00F33CC4; nome em +0x20C; relogio GetTickCount +0x33C; retangulo +0x27C
- **Uso no BlazesBot:** janelas_da_ui.visivel (atraso <=300 ms = visivel); mapa_grande 'layWorld.frmWorldMapEx'

### Flags de F12 preso

- **Endereço:** 0x0115CB88 e 0x011636BC
- **Uso no BlazesBot:** Memory.esconder_jogadores_ativo; so tools/conferir_petbug.py

### Janela de loot

- **Endereço:** 0x0105B958 (candidato +0x60 0x0105B9B8)
- **Uso no BlazesBot:** loot_window_open, so log; nunca confirmada

### Menu do sistema

- **Endereço:** 0x012DC1F5 (== 0x60000000)
- **Uso no BlazesBot:** system_menu_open; nao enxerga o menu do ESC

### Contagem de buffs

- **Endereço:** 0x01020980 -> +0xCBC
- **Uso no BlazesBot:** buff_count, sem chamador nem medicao

### Termometro da camera

- **Endereço:** 0x0116339C (float derivado do angulo)
- **Uso no BlazesBot:** camera_angulo, so diagnostico

### Arredores (painel)

- **Endereço:** 0x012CE2DC (candidato 0x012CE33C); cadeia +0x18,+0x8C,+0x3C; texto +0x64
- **Uso no BlazesBot:** surroundings_first; so com painel aberto, nao confirmado

### ADDR_NOTIFICATION

- **Endereço:** 0x0117097C
- **Uso no BlazesBot:** Morto, sem uso

### ADDR_TEAM_SIZE (seletor)

- **Endereço:** 0x0106D328
- **Uso no BlazesBot:** Nunca respondeu; so compatibilidade com o BC

### Cena (CGSSceneMgrClt) e RemoveEntity

- **Endereço:** P_CENA 0x0113FC14; VT_CENA 0x00ED8FA4; LOOKUP_ENTIDADE 0x0047D460; REMOVE_ENTIDADE 0x009D0030
- **Uso no BlazesBot:** cave de faxina de pets (16.640 removidos)

### Sitios do cave de pets

- **Endereço:** 0x009CFAF1, 0x009CFB0A, 0x009D00DF, 0x009D00FF; gancho de quadro 0x00B35DC0
- **Uso no BlazesBot:** coleta_de_pets: desvio do codigo e execucao uma vez por quadro

### Tamanho da arvore de entidades

- **Endereço:** [gerenciador]+0x164
- **Uso no BlazesBot:** Mediu 4.847 em Igni001 (vazamento); o Fausto le o mesmo campo sem usar

### Extras do FPS

- **Endereço:** slot do metodo 0x00F24990; imm8 de fundo 0x00B2821B; contador de quadros 0x012BFEA0
- **Uso no BlazesBot:** aplicar_fundo (10 -> ~50 fps no segundo plano)

### Acumuladores de XP e relogio

- **Endereço:** +0x3C8, +0x3CC, +0x85C
- **Uso no BlazesBot:** Significado em aberto; relogio_ms nunca testado com cliente travado

### Candidato +0x60 (SeletorDeEndereco)

- **Endereço:** DESLOCAMENTO 0x60 (core/rebase.py)
- **Uso no BlazesBot:** Escolhe atual x candidato para team_size, modal e arredores

### Pose da camera

- **Endereço:** POSE_DA_CAMERA (450.0, 0.0, 36.0)
- **Uso no BlazesBot:** camera_na_pose_certa; o Fausto padroniza em 380/40

## 5. Catálogo por objeto

### Jogador

<a id="jog-01"></a>
#### jog-01 · PLAYER_BASE (PLAYER_BASE_RVA 0x00D4514C) = PlayerPointer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | PLAYER_BASE (PLAYER_BASE_RVA 0x00D4514C) | 0x0114514C | n/a (raiz; valor lido = ponteiro do objeto) | ponteiro estatico do objeto do jogador | uint32 (ponteiro) | não | **vivo**: vivo; rebase +0x60 sobre 0x00D450EC (core/rebase.py:15). Inventario confere (memory.py:50-51); comentario da linha 51 continua defasado (0x011450EC). |
| FaustoBot | PlayerPointer | 0x0114514C | [client+0xD4514C] | jogador (estatico em client.exe) | ponteiro uint32 (estatico) | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`PLAYER_BASE (PLAYER_BASE_RVA 0x00D4514C)`): Ponteiro para o objeto do personagem; raiz de quase toda leitura do jogador.
- FaustoBot (`PlayerPointer`): Ponteiro estatico para o objeto do personagem deste cliente. Muda a cada login. Antes do patch era +0xD450EC. Zerado no logout por FUN_00766e20 (docs).

##### No BlazesBot

**`PLAYER_BASE (PLAYER_BASE_RVA 0x00D4514C)`**

1. `blazesbot/core/memory.py:50` `PLAYER_BASE_RVA` (definicao): 0x00D4514C.
2. `blazesbot/core/memory.py:51` `PLAYER_BASE` (definicao): IMAGE_BASE + PLAYER_BASE_RVA = 0x0114514C; endereco estatico do ponteiro para o objeto do jogador (o comentario da linha diz 0x011450EC, defasado).
3. `blazesbot/core/memory.py:839` `Memory.read_uint` (leitor): Le o ponteiro sem sinal.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): Ponto unico de entrada dos campos do jogador.
6. `blazesbot/core/memory.py:829` `Memory.alive` (leitor): read_int(PLAYER_BASE) is not None.
7. `blazesbot/core/memory.py:943` `Memory.char_name` (leitor): read_string(PLAYER_BASE, offset=OFF_NAME) (desreferencia PLAYER_BASE direto).
8. `blazesbot/core/memory.py:997` `Memory.bloco_atrasado` (leitor): read_uint(PLAYER_BASE) para ler o bloco +0x3B8..+0x7B4 numa chamada.
9. `blazesbot/core/memory.py:1665` `Memory.meu_id` (leitor): read_uint(PLAYER_BASE) e depois base+0x8.
10. `blazesbot/core/coleta_de_pets.py:512` `coleta_de_pets (candidatos)` (leitor): eu = read_uint(PLAYER_BASE); le eu+8 (meu id) e eu+0x10A8 (meu pet).
11. `blazesbot/bot/leitura_do_slot.py:324` `leitura_do_slot` (leitor): mem.resolve(PLAYER_BASE, cadeia) para as bolsas (CHAIN_BAG_*).
12. `blazesbot/core/memory.py:2661` `Memory.probe` (leitor): Campo 'ponteiro base': base > 0x10000.
13. `blazesbot/bot/context.py:390` `ContextoDaConta.snapshot` (consumidor): state.alive = m.alive(); se False devolve GameState vazio (hp None, max_hp None, position None).
14. `blazesbot/bot/login_avisos.py:232` `login_avisos` (consumidor): Se janela morta OU memory.alive() False, trata como sem mundo (mesmo em 459).
15. `blazesbot/core/memory.py:1672` `Memory.meu_id -> estou_mirando_em_mim` (consumidor): Compara o id do alvo com o meu; alimenta alvo_atual (1749), target_hybrid.py:377, combate.py:2971, pcp/combate.py:336.

*Decisões que dependem dele:* Decide se a memoria do cliente esta legivel. Nulo/ilegivel: alive() False (snapshot vazio, login trata como fora do mundo), todo _player_field devolve None e getters devolvem None (is_mounted devolve False). critical_ok() False faz supervisor/navegacao nao confiarem na memoria.

##### No FaustoBot

**`PlayerPointer`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:14` `GameOffsets.PlayerPointer` (definicao): const long = ImageBase + 0x00D4514C (verificado 11/10/2026 em 10 clientes; antes do patch +0xD450EC).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (leitor): Process.ReadUInt32(PlayerPointer) e so aceita >= 0x10000 (linha 10); senao null (fora do jogo).
4. `src/MFXBot.Core/Bot/GameClient.cs:25` `GameClient.Player` (intermediario): Cada GameClient cria new PlayerReader(memory); fica exposto em GameClient.Player (linha 13).
5. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): Toda leitura int do personagem passa por PlayerObject + offset.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:17` `PlayerReader.Name/Position/Id/Location/Level/MaxHp/InBattle/IsSitting/IsMoving/MoveSpeedPercent` (consumidor): Cada propriedade comeca com 'PlayerObject is { } obj' e devolve null/'' sem ele.
7. `src/MFXBot.Core/Caves/NpcTalker.cs:120` `NpcTalker.EntityClick` (consumidor): Unico uso direto de PlayerObject fora do PlayerReader: sem ele (ou sem Precise(me)) devolve null e o clique cai no ponto medido.
8. `src/MFXBot.Core/Memory/PlayerReader.cs:67` `PlayerReader.IsInGame` (consumidor): IsInGame = Name nao vazio; Name depende de PlayerObject.
9. `src/MFXBot.Core/Bot/GameClient.cs:49` `GameClient.InGame` (consumidor): Lista so clientes com IsInGame; descarta (Dispose) os demais.
10. `src/MFXBot.Core/Bot/LoginBot.cs:367` `LoginBot.EnterGame/Detect` (consumidor): Detect devolve LoginScreen.InGame se IsInGame (367-368); EnterGame repete clique ate 5x e espera ate 10x1500ms por IsInGame (508,518-523), senao devolve false.
11. `src/MFXBot.Core/Bot/LoginBot.cs:174` `LoginBot (laco principal)` (consumidor): Apos FillForm, se IsInGame ja e true loga 'ja estava logado!' e chama Entered (174-177).

*Decisões que dependem dele:* E a unica porta de entrada do personagem: com ponteiro 0/<0x10000 (deslogado, em selecao de personagem, ou client reiniciado) PlayerObject=null, Name='' e IsInGame=false. GameClient.InGame ignora o cliente, LoginBot continua o fluxo de login por imagem e EnterGame desiste (false) apos ~15 s; todos os bots tratam Hp/Position null como 'sem leitura' (Hp is 0 so dispara com 0 real, entao leitura nula NAO conta como morte). Valor muda a cada login, por isso e relido a cada acesso (nao ha cache).

<a id="jog-02"></a>
#### jog-02 · OFF_NAME = PlayerName (EntityName)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_NAME | [0x0114514C]+0xBC (jogador); entidade+0xBC | +0xBC | jogador e entidade | std::string MSVC (ponteiro ou inline) | não | **vivo**: vivo. Divergencia: o inventario cita combate.py:2066 como caminho do TargetHybrid; a linha 2066 so chama self._target_hybrid.ler, o nome chega por target_hybrid.py:336 -> Memory.alvo_atual. char_name e _nome_da_entidade usam ordens opostas (inline primeiro vs ponteiro primeiro). |
| FaustoBot | PlayerName (EntityName) | 0x0114514C -> [ptr]+0xBC (objeto do personagem = *(uint*)0x0114514C) | +0xBC | jogador e entidade | std::string (char[16]/ptr) | não | **vivo**: vivo (conferido 16/10/2026; corrigido 18/10 para nomes >=16 letras) |

**Significado**

- BlazesBot (`OFF_NAME`): Nome. Entidade: ponteiro [obj+0xBC] primeiro, inline obj+0xBC como segunda via; tamanho em +0xCC, capacidade em +0xD0 (so a lista_de_entidades usa esses dois).
- FaustoBot (`PlayerName (EntityName)`): std::string MSVC inline: texto no objeto se capacidade <16, senao os 4 primeiros bytes sao ponteiro para o texto. Nome do personagem/monstro/NPC. Pets tem vazio.

##### No BlazesBot

**`OFF_NAME`**

1. `blazesbot/core/memory.py:54` `OFF_NAME` (definicao): 0xBC.
2. `blazesbot/core/memory.py:936` `Memory.char_name` (leitor): 4 caminhos: (1) inline read_string(PLAYER_BASE,+0xBC) l.943; (2) campo como ponteiro, read_string(ptr) l.948-952; (3) string direta em ptr l.955-958; (4) devolve o que veio, mesmo sem passar no regex l.961.
3. `blazesbot/core/memory.py:1919` `Memory._nome_da_entidade` (leitor): Ponteiro primeiro (1964-1968), depois inline (1969-1971); filtra com _parece_nome (1895); devolve None se lixo.
4. `blazesbot/core/lista_de_entidades.py:54` `lista_de_entidades._nome` (leitor): Usa literais 0xBC/0xCC (std::string): cap>=16 le ponteiro, senao inline.
5. `blazesbot/core/memory.py:1793` `Memory.alvo_atual` (intermediario): Poe o nome no dict do alvo (desde 13/12/2026 o do jogo vem primeiro; OFF_NAME e a reserva).
6. `blazesbot/core/memory.py:1847` `Memory.entidades_vivas` (intermediario): Poe o nome em cada entidade.
7. `blazesbot/core/entidades.py:95` `parece_entidade` (intermediario): Poe o nome em candidato (nome NAO e filtro).
8. `blazesbot/bot/bc/routine.py:599` `ctx.char_name` (consumidor): ctx.char_name = ctx.memory.char_name() ao preparar a run (usado em logs/morte.py:725).
9. `blazesbot/bot/login.py:675` `login.py` (consumidor): char_confirmado = bool(char_name); se tem nome, loga 'No mundo como' e guarda o nick.
10. `blazesbot/bot/login_states.py:300` `login_states` (consumidor): Primeiro sinal de 'esta no mundo' (depois position e hp).
11. `blazesbot/bot/supervisor.py:968` `supervisor` (consumidor): Le o nick apos critical_ok; 1389 segunda chance para renomear a janela.
12. `blazesbot/bot/fada_montagem.py:256` `fada_montagem` (consumidor): meu_nick da Fada (distingue o proprio personagem no time).
13. `blazesbot/bot/mira_por_nome.py:41` `mira_por_nome` (consumidor): Procura entidade viva pelo nome do boss/mob em entidades_vivas.
14. `blazesbot/core/loot_do_boss.py:107` `loot_do_boss` (consumidor): cadaveres_dos_bosses(entidades_vivas, nomes).
15. `blazesbot/bot/combate.py:1212` `combate._nome_da_entidade` (consumidor): Procura obj na tabela e devolve o nome; portao de nome do alvo (USAR_PORTAO_DE_NOME).
16. `blazesbot/bot/app/afericao_do_aliado.py:161` `afericao_do_aliado` (consumidor): Nick do personagem para a afericao.

*Decisões que dependem dele:* Nome do personagem confirma login e identifica a conta; nome do alvo alimenta o portao de nome do combate e a mira por nome. Falha: char_name devolve None (ou o lixo do passo 4) e login cai para position/hp; nome de entidade None nao filtra entidade (so o log fica '?'), mas mira_por_nome nao acha o boss e loga 'Nenhum X vivo'.

##### No FaustoBot

**`PlayerName (EntityName)`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:17` `GameOffsets.PlayerName / EntityName` (definicao): const int PlayerName = 0xBC (comentario antigo: string ASCII); EntityName = 0xBC repetido na linha 93 com o aviso de que e std::string MSVC.
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:16` `PlayerReader.Name` (leitor): Name => PlayerObject is {} obj ? new EntityListReader(Process).ReadName(obj) : "" (linha 17); nome de 16+ letras e ponteiro, nao inline (comentario 12-15).
5. `src/MFXBot.Core/Memory/EntityListReader.cs:108` `EntityListReader.ReadName` (leitor): Valida length (+0xCC) 1..64 e capacity (+0xD0) >= length (110-113); se capacity >= 16 segue o ponteiro em +0xBC (115-121); senao le inline; ReadString(at, length) (122).
6. `src/MFXBot.Core/Memory/PlayerReader.cs:67` `PlayerReader.IsInGame` (intermediario): IsInGame => !string.IsNullOrEmpty(Name): 'logado' e definido por nome legivel.
7. `src/MFXBot.Core/Bot/GameClient.cs:18` `GameClient.Name` (consumidor): public string Name => Player.Name; ponte usada por todo o bot como identidade da conta (prefixo de log, chave de dicionarios).
8. `src/MFXBot.Core/Bot/GameClient.cs:49` `GameClient.InGame` (consumidor): Via IsInGame (Name nao vazio) decide quais clientes entram na lista.
9. `src/MFXBot.Core/Bot/GameClient.cs:62` `GameClient.Find` (consumidor): Compara client.Name com o personagem pedido (OrdinalIgnoreCase); os outros clientes sao Dispose().
10. `src/MFXBot.Core/Bot/LoginBot.cs:532` `LoginBot.Detect/EnterGame/Entered` (consumidor): Entered le player.Name, renomeia a janela '[nome]' (534) e avisa se difere de account.Name (535-536).
11. `src/MFXBot.Core/Bot/BotManager.cs:403` `BotManager.StartBc` (consumidor): _running[client.Name] = Running(...) (403 e 412): chave do dicionario de bots em execucao; nome da thread (402, 411).
12. `src/MFXBot.Core/Bot/BotManager.cs:355` `BotManager (online)` (consumidor): Monta o conjunto de nomes online (c.Name) para reconciliar contas.
13. `src/MFXBot.Core/Bot/TeamCoordinator.cs:82` `TeamCoordinator.Join` (consumidor): var name = client.Name: registra a entrada no time (Bots[name]) e filtra membros ja iguais ao proprio nome.
14. `src/MFXBot.Core/Bot/CombatBot.cs:456` `CombatBot (lider)` (consumidor): Se leader.Name == client.Name o personagem e o lider e nao usa a posicao do lider; tambem KillStats.Add(client.Name) em 400.
15. `src/MFXBot.Core/Bot/Fairy.cs:55` `Fairy.PartyOf` (consumidor): var me = client.Name para achar o proprio membro do time.
16. `src/MFXBot.Core/Caves/CaveKit.cs:742` `CaveKit (time)` (consumidor): team[0].Name == client.Name decide quem e o lider; 749/754 usam client.Name como chave do TeamCoordinator.MessageOf/Send.
17. `src/MFXBot.Core/Caves/PcpBot.cs:686` `PcpBot (indice no time)` (consumidor): Indice do personagem na lista do time por nome; 957-958 monta 'outros + eu' por nome.
18. `src/MFXBot.Core/Caves/CwcBot.cs:285` `CwcBot/HollowBot (lider)` (consumidor): PropOf(_c.Leader ? client.Name : _c.LeaderName, ...) (CwcBot 285; HollowBot 539): propriedade compartilhada indexada pelo nome.
19. `src/MFXBot.Core/Caves/BcBot.cs:1231` `ScriptStore.Set (BC/CWC/HH/Hollow/PCP)` (consumidor): store.Set(client.Name, 'bc/'+name, ...) (tambem CwcBot 1255-1267, HhBot 224, HollowBot 908, PcpBot 160-161,1466): grava estatisticas por personagem.
20. `src/MFXBot.Core/Bot/LootBot.cs:91` `LootBot/RouteWalker (capturas)` (consumidor): Nome vai no arquivo PNG de diagnostico (RouteWalker.cs:196 idem).
21. `src/MFXBot.App/UiBridge.cs:562` `UiBridge (selecao de conta)` (consumidor): Acha o cliente selecionado por Name (394,403,412,562,1317); 582/596/627 usam client.Name como id da conta no envio de status; OnlineNames 1151.
22. `src/MFXBot.Light/MainWindow.xaml.cs:107` `MFXBot.Light MainWindow` (consumidor): OnlineNames e busca de cliente por Name (107,110).
23. `src/MFXBot.App/Shell/CharPanel.cs:147` `Shell/CharPanel` (consumidor): Linhas da lista de personagens indexadas por c.Name (147-163).
24. `src/MFXBot.Core/Bot/CombatBot.cs:924` `dezenas de mensagens de log '[{client.Name}]'` (consumidor): Prefixo de log em CombatBot, DeleteBot, Fairy, FarmErrands, LootBot, Navigator, PetCare, Reviver, StartChecks, TeamBuilder, BcBot, ... (so apresentacao).

*Decisões que dependem dele:* Nome e a identidade do personagem em todo o bot. Leitura que falha ou vem vazia => Name='' => IsInGame=false: o cliente nao entra em GameClient.InGame/Find, LoginBot trata como nao logado (continua o login por imagem e, em EnterGame, desiste apos ~15 s), BotManager/UiBridge nao o enxergam e nenhum bot inicia; client.Name sozinho (sem checar IsInGame) devolveria '' em logs e em chaves de dicionario (_running, Bots, store) se chamado com a leitura falha; o desenho evita isso porque so clientes vindos de GameClient.InGame (Name nao vazio) iniciam bots. Nome divergente do account.Name so gera aviso (LoginBot.cs:535-536).

<a id="jog-03"></a>
#### jog-03 · Entidade+0xCC/+0xD0 (tamanho/capacidade do nome) = EntityNameLength = EntityNameCapacity

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Entidade+0xCC/+0xD0 (tamanho/capacidade do nome) | — | +0xCC,+0xD0 | entidade | int32 x2 | não | **vivo**: vivo; confirmado: memory._nome_da_entidade (memory.py:1919) e metodo separado |
| FaustoBot | EntityNameLength | 0x0114514C -> [ptr]+0xCC (objeto do personagem = *(uint*)0x0114514C) | +0xCC | jogador e entidade | int32 | não | **vivo**: vivo (16/10/2026) |
| FaustoBot | EntityNameCapacity | 0x0114514C -> [ptr]+0xD0 (objeto do personagem = *(uint*)0x0114514C) | +0xD0 | jogador e entidade | int32 | não | **vivo**: vivo (16/10/2026) |

**Significado**

- BlazesBot (`Entidade+0xCC/+0xD0 (tamanho/capacidade do nome)`): std::string MSVC do nome: tamanho +0xCC, capacidade +0xD0; capacidade >=16 = ponteiro.
- FaustoBot (`EntityNameLength`): int: tamanho do std::string do nome (campo _Mysize). Valida 1..64 e capacidade>=tamanho. Antes chamado EntityClass (fadas/tamers com 7) mas NAO e classe.
- FaustoBot (`EntityNameCapacity`): int: capacidade do std::string do nome (_Myres). >=16 significa que +0xBC e ponteiro para o texto.

##### No BlazesBot

**`Entidade+0xCC/+0xD0 (tamanho/capacidade do nome)`**

1. `blazesbot/core/lista_de_entidades.py:54` `lista_de_entidades._nome` (leitor): unpack '<ii' em e+0xCC: tam, cap; rejeita tam fora de 1..64 ou cap<tam; cap>=16 le ponteiro em +0xBC, senao bytes inline.
2. `blazesbot/core/lista_de_entidades.py:84` `lista_de_entidades.ler` (intermediario): Chama _nome(ler_bytes, e) ao montar Entidade.nome.
3. `blazesbot/core/lista_de_entidades.py:51` `Entidade.mob` (consumidor): bool(nome.strip()) decide mob.
4. `blazesbot/core/censo_de_mobs.py:85` `censo_de_mobs.observar` (consumidor): m['nome']=e.nome.strip() entra no JSON do censo.
5. `blazesbot/core/memory.py:1919` `Memory._nome_da_entidade` (intermediario): Leitor de nome paralelo, regra propria (nao usa cap>=16).

*Decisões que dependem dele:* Nome vazio (leitura falha ou tam invalido) torna a entidade nao-mob: some do censo. Nao levanta.

##### No FaustoBot

**`EntityNameLength`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:110` `GameOffsets.EntityNameLength` (definicao): const int EntityNameLength = 0xCC; comentario 94-98 diz que e o tamanho do std::string (o antigo 'EntityClass').
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:110` `EntityListReader.ReadName` (leitor): length = process.ReadInt32(entity + EntityNameLength) ?? 0.
4. `src/MFXBot.Core/Memory/EntityListReader.cs:112` `EntityListReader.ReadName (validacao)` (intermediario): if (length <= 0 || length > 64 || capacity < length) return "".
5. `src/MFXBot.Core/Memory/EntityListReader.cs:122` `ReadString(at, length)` (consumidor): length e o numero de bytes lidos do texto.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:17` `PlayerReader.Name` (consumidor): Nome do proprio personagem passa por ReadName.
7. `src/MFXBot.Core/Memory/EntityListReader.cs:93` `EntityListReader.Read` (consumidor): Preenche EntityInfo.Name de toda entidade (monstro/NPC/jogador).
8. `src/MFXBot.Core/Caves/DrLureBot.cs:132` `DrLureBot.FindByName` (consumidor): client.Entities.ReadName(address) != boss: procura o chefe pelo nome (modo Auto do lurer).

*Decisões que dependem dele:* Se o length vier 0, negativo, >64 ou maior que a capacidade (entidade ainda nao inicializada, lixo, leitura nula => ?? 0), ReadName devolve '' : o personagem fica 'fora do jogo' (IsInGame false) e entidades ficam sem nome (filtros por nome nao casam, DrLureBot.FindByName ignora o no e devolve (0,0) se nao achar o chefe). Nenhum caminho dispara acao perigosa; falha e silenciosa e degrada para 'nao achei'.

**`EntityNameCapacity`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:111` `GameOffsets.EntityNameCapacity` (definicao): const int EntityNameCapacity = 0xD0 (_Myres do std::string).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:111` `EntityListReader.ReadName` (leitor): capacity = process.ReadInt32(entity + EntityNameCapacity) ?? 0.
4. `src/MFXBot.Core/Memory/EntityListReader.cs:112` `EntityListReader.ReadName (validacao)` (intermediario): Reprova se capacity < length.
5. `src/MFXBot.Core/Memory/EntityListReader.cs:115` `EntityListReader.ReadName (decisao inline/ponteiro)` (consumidor): capacity >= 16 => +0xBC e ponteiro (le ate 4 bytes, rejeita < 0x10000, 117-121); senao texto inline em entity+0xBC.
6. `src/MFXBot.Core/Memory/EntityListReader.cs:93` `PlayerReader.Name / EntityListReader.Read / DrLureBot.FindByName` (consumidor): Mesmos consumidores do nome (PlayerReader.cs:17, DrLureBot.cs:132).

*Decisões que dependem dele:* Decide a forma de ler o texto do nome. Capacity nula (?? 0) ou menor que length => '' (nome vazio). Capacity errada para mais lê um ponteiro de 4 bytes de texto (lixo, bug visto em 18/10/2026 citado em PlayerReader.cs:13-15) e para menos cai no inline e le lixo; em ambos o efeito e nome errado ou vazio, nunca excecao.

<a id="jog-04"></a>
#### jog-04 · OFF_X = PlayerX

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_X | [0x0114514C]++0x810 (jogador); entidade++0x810 | +0x810 | jogador e entidade | float32 | não | **vivo**: vivo; write_position proibido. Inventario confere; consumidores sao muito mais numerosos que os 3 citados (position() aparece em ~200 pontos). |
| FaustoBot | PlayerX | 0x0114514C -> [ptr]+0x810 (objeto do personagem = *(uint*)0x0114514C) | +0x810 | jogador e entidade | float | não | **vivo**: vivo; docs: FUN_007672f0 le +0x810/+0x814 |

**Significado**

- BlazesBot (`OFF_X`): Coordenada X em float; dividir por 20 e truncar para o mundo (floor se >0, ceil se <=0).
- FaustoBot (`PlayerX`): float: posicao X do mundo; coordenada do mapa = valor/20 truncado. Usado em jogador E em qualquer entidade (mesmo layout).

##### No BlazesBot

**`OFF_X`**

1. `blazesbot/core/memory.py:67` `OFF_X` (definicao): +0x810.
2. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_X]): le o uint em PLAYER_BASE e soma +0x810; None se o elo for nulo ou < 0x10000.
3. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
4. `blazesbot/core/memory.py:1103` `Memory._coord` (leitor): read_float / 20.0 truncado em direcao a zero.
5. `blazesbot/core/memory.py:1113` `Memory.x` (leitor): Chama _coord.
6. `blazesbot/core/memory.py:1119` `Memory.position` (leitor): (x,y) ou None se qualquer um for None.
7. `blazesbot/core/memory.py:1784` `Memory.alvo_atual` (leitor): pos do alvo (obj+OFF_X/Y).
8. `blazesbot/core/memory.py:1832` `Memory.entidades_vivas` (leitor): pos de cada entidade; descarta (0,0).
9. `blazesbot/core/lista_de_entidades.py:79` `lista_de_entidades.ler` (leitor): struct '<ff' em +0x810 -> x,y int(/20).
10. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
11. `blazesbot/core/memory.py:2737` `Memory.critical_ok` (consumidor): Exige hp, position e max_hp nao-None; usado como porteiro em supervisor.py:966/1380/1528/1749.., navegacao.py:2312/2343, combate.py:1131, pcp/fada.py:215, web_posicao_fixa.py:57, main.py:420.
12. `blazesbot/bot/navegacao.py:605` `Navigator/PosicaoSemPico` (consumidor): self._posicao = PosicaoSemPico(memory.position): base de toda a navegacao e deteccao de travamento.
13. `blazesbot/bot/bc/routine.py:1662` `BC routine` (consumidor): Posicao para rotas/waypoints; ainda ui_service.py:198/242/553 (cave) e mapa_bc.*.
14. `blazesbot/bot/hh/entrada.py:253` `HH / PCP` (consumidor): esta_dentro_da_hh(position()); pcp/entrada.py:96/142, pcp/coleira.py:65 (coleira do ponto).
15. `blazesbot/core/vizinhanca.py:58` `vizinhanca / censo_de_mobs` (consumidor): Distancia aos mobs; censo_de_mobs.py:71 e aprendiz_de_rotas.py:194.
16. `blazesbot/bot/login_states.py:302` `login_states` (consumidor): position() is not None = esta no mundo; login.py:676.

*Decisões que dependem dele:* Posicao decide navegacao, deteccao de travamento, entrada/saida de cave (mapa_bc/mapa_hh/mapa_pcp), coleira e vizinhanca de mobs. Falha: position() None -> navegacao nao avanca ('sem leitura'), esta_dentro_* tratam como fora/indefinido, critical_ok False; nunca inventa (0,0) (entidades_vivas descarta (0,0)).

##### No FaustoBot

**`PlayerX`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:19` `GameOffsets.PlayerX/PlayerY` (definicao): const int PlayerX = 0x810 (float); a constante vale para jogador E entidade (EntityListReader usa PlayerX/PlayerY).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:58` `PlayerReader.Position` (leitor): Process.ReadSingle(obj + PlayerX); linha 60: se x ou y nulos ou NaN, Position devolve null.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:62` `PlayerReader.Position (conversao)` (intermediario): ((int)MathF.Truncate(x / PositionScale), (int)MathF.Truncate(y / PositionScale)): coordenada do mapa em metros inteiros.
6. `src/MFXBot.Core/Memory/EntityListReader.cs:98` `EntityListReader.ToMap` (intermediario): float.IsFinite(raw) ? (int)Truncate(raw / PositionScale) : 0 — NaN/infinito viram 0 nas entidades.
7. `src/MFXBot.Core/Memory/EntityListReader.cs:83` `EntityListReader.Read` (consumidor): Le X (83) e Y (84) da ENTIDADE (mesmo layout) e grava EntityInfo.X/Y via ToMap (94).
8. `src/MFXBot.Core/Memory/EntityListReader.cs:68` `EntityListReader.Around/Distance` (consumidor): Around(range) ordena entidades por Distance ao personagem (73-78); usado em varios bots (CombatBot 458, 557, 870...).
9. `src/MFXBot.Core/Memory/TargetReader.cs:27` `TargetReader.Current` (consumidor): TargetInfo(id, e.Name, e.Level, e.HpPercent, e.X, e.Y) do alvo atual.
10. `src/MFXBot.Core/Caves/NpcTalker.cs:138` `NpcTalker.Precise` (consumidor): Le X (139) e Y (139) SEM truncar, divide por PositionScale (140); EntityClick (118-136) converte a diferenca NPC-personagem em pixel para clicar no NPC.
11. `src/MFXBot.Core/Caves/DrLureBot.cs:136` `DrLureBot.FindByName` (consumidor): Devolve (e.X, e.Y) da primeira entidade com o nome do chefe.
12. `src/MFXBot.App/UiBridge.cs:394` `UiBridge.Handle` (consumidor): Usa Player.Position (Position do personagem: linhas 394,403,412); primeira: `if (_selected is { } who && _clients.Values.FirstOrDefault(c => c.Name.Equals(who, StringComparison.OrdinalIgnoreCase))?.Player.Position is { } pos)`
13. `src/MFXBot.App/UiBridge.cs:625` `UiBridge.SendStatus` (consumidor): Usa Player.Position (Position do personagem: linhas 625); primeira: `var pos = player.Position;`
14. `src/MFXBot.Core/Bot/BotManager.cs:255` `BotManager.Start` (consumidor): Usa Player.Position (Position do personagem: linhas 255,263); primeira: `if (script.Battle.Spot.Use && client.Player.Position is { } start)`
15. `src/MFXBot.Core/Bot/CombatBot.cs:75` `CombatBot.Run` (consumidor): Usa Player.Position (Position do personagem: linhas 75); primeira: `_helperStart = client.Player.Position;`
16. `src/MFXBot.Core/Bot/CombatBot.cs:167` `CombatBot.Attack` (consumidor): Usa Player.Position (Position do personagem: linhas 167); primeira: `if (spot.AntiLootBug && DateTime.Now - _lastAntiLoot >= MinuteInterval && client.Player.Position is { } here)`
17. `src/MFXBot.Core/Bot/CombatBot.cs:450` `CombatBot.UseLeaderPosition` (consumidor): Usa Player.Position (Position do personagem: linhas 450); primeira: `if (!spot.Use || !spot.UsePositionOf || client.Player.Position is not { } me)`
18. `src/MFXBot.Core/Bot/CombatBot.cs:512` `CombatBot.SitWhileIdle` (consumidor): Usa Player.Position (Position do personagem: linhas 512); primeira: `var pos = player.Position;`
19. `src/MFXBot.Core/Bot/CombatBot.cs:537` `CombatBot.HandleDeath` (consumidor): Usa Player.Position (Position do personagem: linhas 537); primeira: `var deathPos = client.Player.Position;`
20. `src/MFXBot.Core/Bot/CombatBot.cs:922` `CombatBot.Distance` (consumidor): Usa Player.Position (Position do personagem: linhas 922); primeira: `client.Player.Position is { } me ? EntityListReader.Distance(e, me) : 0;`
21. `src/MFXBot.Core/Bot/FarmErrands.cs:32` `FarmErrands.Started` (consumidor): Usa Player.Position (Position do personagem: linhas 32); primeira: `_start = client.Player.Position;`
22. `src/MFXBot.Core/Bot/FarmErrands.cs:67` `FarmErrands.Sell` (consumidor): Usa Player.Position (Position do personagem: linhas 67); primeira: `if (client.Player.Position is { } here && RouteGraph.Default.NearestSellNpc(here) is { } nearest)`
23. `src/MFXBot.Core/Bot/FarmErrands.cs:165` `FarmErrands.Mail` (consumidor): Usa Player.Position (Position do personagem: linhas 165); primeira: `if (client.Player.Position is not { } here || RouteGraph.Default.NearestMailNpc(here) is not { } nearest)`
24. `src/MFXBot.Core/Bot/FarmErrands.cs:241` `FarmErrands.ReturnCharm` (consumidor): Usa Player.Position (Position do personagem: linhas 241,246); primeira: `var from = client.Player.Position;`
25. `src/MFXBot.Core/Bot/FarmErrands.cs:272` `FarmErrands.BackToStart` (consumidor): Usa Player.Position (Position do personagem: linhas 272); primeira: `if (client.Player.Position != start)`
26. `src/MFXBot.Core/Bot/Navigator.cs:59` `Navigator.MoveTo` (consumidor): Usa Player.Position (Position do personagem: linhas 59); primeira: `if (client.Player.Hp is 0 || Distance(destination) is not { } d || client.Player.Position is not { } me)`
27. `src/MFXBot.Core/Bot/Navigator.cs:92` `Navigator.Distance` (consumidor): Usa Player.Position (Position do personagem: linhas 92); primeira: `client.Player.Position is { } me ? Math.Sqrt(Math.Pow(me.X - point.X, 2) + Math.Pow(me.Y - point.Y, 2)) : null;`
28. `src/MFXBot.Core/Bot/Navigator.cs:119` `Navigator.BigMapClick` (consumidor): Usa Player.Position (Position do personagem: linhas 119); primeira: `var before = client.Player.Position;`
29. `src/MFXBot.Core/Bot/Navigator.cs:150` `Navigator.MinimapClick` (consumidor): Usa Player.Position (Position do personagem: linhas 150,166,176); primeira: `var last = client.Player.Position;`
30. `src/MFXBot.Core/Bot/Navigator.cs:208` `Navigator.BigMapRun` (consumidor): Usa Player.Position (Position do personagem: linhas 208); primeira: `var before = client.Player.Position;`
31. `src/MFXBot.Core/Bot/Navigator.cs:248` `Navigator.Glide` (consumidor): Usa Player.Position (Position do personagem: linhas 248,252); primeira: `var prev = client.Player.Position;`
32. `src/MFXBot.Core/Bot/Navigator.cs:278` `Navigator.Adjust` (consumidor): Usa Player.Position (Position do personagem: linhas 278,283,297,313,324); primeira: `var prev = client.Player.Position;`
33. `src/MFXBot.Core/Bot/Navigator.cs:339` `Navigator.WalkToNode` (consumidor): Usa Player.Position (Position do personagem: linhas 339); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me || Distance(node) is not { } d)`
34. `src/MFXBot.Core/Bot/Navigator.cs:360` `Navigator.WaitStopped` (consumidor): Usa Player.Position (Position do personagem: linhas 360,371); primeira: `var start = client.Player.Position;`
35. `src/MFXBot.Core/Bot/Navigator.cs:412` `Navigator.StepToward` (consumidor): Usa Player.Position (Position do personagem: linhas 412); primeira: `if (Distance(point) is not { } d || client.Player.Position is not { } me || Math.Round(d) >= 61 || Math.Round(d) <= minDistance)`
36. `src/MFXBot.Core/Bot/Navigator.cs:435` `Navigator.ReturnToSpot` (consumidor): Usa Player.Position (Position do personagem: linhas 435,446); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
37. `src/MFXBot.Core/Bot/Navigator.cs:467` `Navigator.AdjustTo` (consumidor): Usa Player.Position (Position do personagem: linhas 467,475); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
38. `src/MFXBot.Core/Bot/Navigator.cs:499` `Navigator.StillTimer` (consumidor): Usa Player.Position (Position do personagem: linhas 499,506); primeira: `_last = client.Player.Position;`
39. `src/MFXBot.Core/Bot/Navigator.cs:522` `Navigator.Walking` (consumidor): Usa Player.Position (Position do personagem: linhas 522); primeira: `var p = client.Player.Position;`
40. `src/MFXBot.Core/Bot/Navigator.cs:535` `Navigator.AdjustNear` (consumidor): Usa Player.Position (Position do personagem: linhas 535,548); primeira: `if (client.Player.Position is not { } start || client.Player.Hp is 0)`
41. `src/MFXBot.Core/Bot/Navigator.cs:569` `Navigator.AdjustExact` (consumidor): Usa Player.Position (Position do personagem: linhas 569,582,591,596); primeira: `if (client.Player.Position is not { } start || client.Player.Hp is 0)`
42. `src/MFXBot.Core/Bot/Navigator.cs:646` `Navigator.Follow` (consumidor): Usa Player.Position (Position do personagem: linhas 646,656); primeira: `var last = client.Player.Position;`
43. `src/MFXBot.Core/Bot/Navigator.cs:672` `Navigator.ClickMinimapToward` (consumidor): Usa Player.Position (Position do personagem: linhas 672); primeira: `if (client.Player.Position is not { } me)`
44. `src/MFXBot.Core/Bot/Navigator.cs:698` `Navigator.MinimapStep` (consumidor): Usa Player.Position (Position do personagem: linhas 698); primeira: `if (client.Player.Position is not { } me)`
45. `src/MFXBot.Core/Bot/Navigator.cs:872` `Navigator.BigMapStep` (consumidor): Usa Player.Position (Position do personagem: linhas 872); primeira: `var before = client.Player.Position;`
46. `src/MFXBot.Core/Bot/Navigator.cs:905` `Navigator.StartedWalking` (consumidor): Usa Player.Position (Position do personagem: linhas 905); primeira: `if (client.Player.Position != before)`
47. `src/MFXBot.Core/Bot/Navigator.cs:928` `Navigator (membro privado)` (consumidor): Usa Player.Position (Position do personagem: linhas 928,935,946); primeira: `var last = client.Player.Position;`
48. `src/MFXBot.Core/Bot/Reviver.cs:116` `Reviver.Done` (consumidor): Usa Player.Position (Position do personagem: linhas 116); primeira: `Info($"reviveu em ({client.Player.Position?.X}, {client.Player.Position?.Y}).");`
49. `src/MFXBot.Core/Bot/TeamCoordinator.cs:328` `TeamCoordinator.CheckTeamMembers` (consumidor): Usa Player.Position (Position do personagem: linhas 328,329); primeira: `var mine = _me.Client.Player.Position;`
50. `src/MFXBot.Core/Caves/BcBot.cs:232` `BcBot.StonePath` (consumidor): Usa Player.Position (Position do personagem: linhas 232); primeira: `if (client.Player.Position != charm && _nav.Distance(charm) is { } d && Math.Round(d) < 55)`
51. `src/MFXBot.Core/Caves/BcBot.cs:285` `BcBot.Inside` (consumidor): Usa Player.Position (Position do personagem: linhas 285); primeira: `if (_data.Npcs["enterCave"].Arrive is { } arrive && client.Player.Position is { } here && here != arrive`
52. `src/MFXBot.Core/Caves/BcBot.cs:412` `BcBot.NearbyClear` (consumidor): Usa Player.Position (Position do personagem: linhas 412); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
53. `src/MFXBot.Core/Caves/BcBot.cs:467` `BcBot.KillSingle` (consumidor): Usa Player.Position (Position do personagem: linhas 467); primeira: `&& client.Player.Position is { } me && Dist(me, t) <= reach)`
54. `src/MFXBot.Core/Caves/CaveKit.cs:522` `CaveKit.GoTo` (consumidor): Usa Player.Position (Position do personagem: linhas 522); primeira: `if (client.Player.Position is not { } me)`
55. `src/MFXBot.Core/Caves/CaveKit.cs:561` `CaveKit.WalkToNode` (consumidor): Usa Player.Position (Position do personagem: linhas 561); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
56. `src/MFXBot.Core/Caves/CaveKit.cs:584` `CaveKit.WalkCaveNodes` (consumidor): Usa Player.Position (Position do personagem: linhas 584); primeira: `if (nodes.Count == 0 || client.Player.Position is not { } me)`
57. `src/MFXBot.Core/Caves/CaveKit.cs:640` `CaveKit.StonePrep` (consumidor): Usa Player.Position (Position do personagem: linhas 640,642,648); primeira: `if (client.Player.Position != charm && Nav.Distance(charm) is { } d && Math.Round(d) < 55)`
58. `src/MFXBot.Core/Caves/CwcBot.cs:187` `CwcBot.ReviveInCave` (consumidor): Usa Player.Position (Position do personagem: linhas 187,189); primeira: `if (client.Player.Position is not { } p || RouteGraph.Dist(p, start) > 30)`
59. `src/MFXBot.Core/Caves/CwcBot.cs:272` `CwcBot.RejoinFight` (consumidor): Usa Player.Position (Position do personagem: linhas 272); primeira: `if (client.Player.Position is not { } p || RouteGraph.Dist(p, _kit.Data.Points[s.Group]) > 80)`
60. `src/MFXBot.Core/Caves/CwcBot.cs:454` `CwcBot.FollowLeader` (consumidor): Usa Player.Position (Position do personagem: linhas 454); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
61. `src/MFXBot.Core/Caves/CwcBot.cs:818` `CwcBot.RingPath` (consumidor): Usa Player.Position (Position do personagem: linhas 818); primeira: `if (client.Player.Position is not { } here)`
62. `src/MFXBot.Core/Caves/CwcBot.cs:927` `CwcBot.Leash` (consumidor): Usa Player.Position (Position do personagem: linhas 927); primeira: `if (client.Player.Position is not { } me || RouteGraph.Dist(me, anchor) <= LeashRadius)`
63. `src/MFXBot.Core/Caves/CwcBot.cs:994` `CwcBot.Kite` (consumidor): Usa Player.Position (Position do personagem: linhas 994); primeira: `if (client.Player.Position is not { } me`
64. `src/MFXBot.Core/Caves/CwcBot.cs:1139` `CwcBot.Travel` (consumidor): Usa Player.Position (Position do personagem: linhas 1139,1149,1169); primeira: `Info($"Área desconhecida: [{client.Player.Location}] {client.Player.Position?.X}, {client.Player.Position?.Y}.");`
65. `src/MFXBot.Core/Caves/CwcBot.cs:1196` `CwcBot.NearPortalRoute` (consumidor): Usa Player.Position (Position do personagem: linhas 1196); primeira: `if (client.Player.Position is not { } p)`
66. `src/MFXBot.Core/Caves/DrLureBot.cs:79` `DrLureBot.Lure` (consumidor): Usa Player.Position (Position do personagem: linhas 79,106); primeira: `if (client.Player.Position is { } me)`
67. `src/MFXBot.Core/Caves/HhBot.cs:154` `HhBot.MainCycle` (consumidor): Usa Player.Position (Position do personagem: linhas 154); primeira: `if (client.Player.Position is not { } pos)`
68. `src/MFXBot.Core/Caves/HhBot.cs:236` `HhBot.NearArrival` (consumidor): Usa Player.Position (Position do personagem: linhas 236); primeira: `client.Player.Position is { } p && Dist(p, _kit.Data.Points["hhArrive"]) <= 15;`
69. `src/MFXBot.Core/Caves/HhBot.cs:240` `HhBot.NearestLeg` (consumidor): Usa Player.Position (Position do personagem: linhas 240); primeira: `if (client.Player.Position is not { } p)`
70. `src/MFXBot.Core/Caves/HhBot.cs:514` `HhBot.Travel` (consumidor): Usa Player.Position (Position do personagem: linhas 514); primeira: `bool pastFay = client.Player.Position is { } p && Dist(p, westSuburb) < 150`
71. `src/MFXBot.Core/Caves/HhBot.cs:573` `HhBot.FayToWestSuburb` (consumidor): Usa Player.Position (Position do personagem: linhas 573); primeira: `if (!_kit.InStone() && client.Player.Position is { } p && p.Y > -490)`
72. `src/MFXBot.Core/Caves/HhBot.cs:700` `HhBot.FairyCycle` (consumidor): Usa Player.Position (Position do personagem: linhas 700,733,739); primeira: `if (client.Player.Position is not { } pos)`
73. `src/MFXBot.Core/Caves/HhBot.cs:787` `HhBot.Revive` (consumidor): Usa Player.Position (Position do personagem: linhas 787); primeira: `if (client.Player.Position is { } p && !Inside(p))`
74. `src/MFXBot.Core/Caves/HollowBot.cs:351` `HollowBot.FollowLeader` (consumidor): Usa Player.Position (Position do personagem: linhas 351); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
75. `src/MFXBot.Core/Caves/HollowBot.cs:528` `HollowBot.ClearNearby` (consumidor): Usa Player.Position (Position do personagem: linhas 528); primeira: `if (client.Player.Position is { } center)`
76. `src/MFXBot.Core/Caves/HollowBot.cs:581` `HollowBot.Kite` (consumidor): Usa Player.Position (Position do personagem: linhas 581); primeira: `if (client.Player.Position is not { } me`
77. `src/MFXBot.Core/Caves/NpcTalker.cs:204` `NpcTalker.Teleport` (consumidor): Usa Player.Position (Position do personagem: linhas 204,255); primeira: `var start = client.Player.Position;`
78. `src/MFXBot.Core/Caves/NpcTalker.cs:312` `NpcTalker.Arrived` (consumidor): Usa Player.Position (Position do personagem: linhas 312); primeira: `if (client.Player.Position is not { } p)`
79. `src/MFXBot.Core/Caves/NpcTalker.cs:331` `NpcTalker.WaitArrive` (consumidor): Usa Player.Position (Position do personagem: linhas 331,336); primeira: `var start = client.Player.Position;`
80. `src/MFXBot.Core/Caves/NpcTalker.cs:352` `NpcTalker.EnsureSpot` (consumidor): Usa Player.Position (Position do personagem: linhas 352); primeira: `if (spot is not { } s || goToSpot is null || client.Player.Position is not { } p || p == s)`
81. `src/MFXBot.Core/Caves/PcpBot.cs:206` `PcpBot.OneRun` (consumidor): Usa Player.Position (Position do personagem: linhas 206,216,221); primeira: `if (client.Player.Position is { } start && RouteGraph.Dist(start, entrance) > 20)`
82. `src/MFXBot.Core/Caves/PcpBot.cs:397` `PcpBot.AnchorHere` (consumidor): Usa Player.Position (Position do personagem: linhas 397); primeira: `if (client.Player.Position is { } p)`
83. `src/MFXBot.Core/Caves/PcpBot.cs:402` `PcpBot.OutOfAnchor` (consumidor): Usa Player.Position (Position do personagem: linhas 402); primeira: `_anchor.Radius > 0 && client.Player.Position is { } p && RouteGraph.Dist(p, _anchor.Pos) > _anchor.Radius;`
84. `src/MFXBot.Core/Caves/PcpBot.cs:477` `PcpBot.PcpAttack` (consumidor): Usa Player.Position (Position do personagem: linhas 477); primeira: `if (t is not null && client.Player.Position is { } me && RouteGraph.Dist(me, (t.X, t.Y)) > range)`
85. `src/MFXBot.Core/Caves/PcpBot.cs:530` `PcpBot.OnCloudIsland` (consumidor): Usa Player.Position (Position do personagem: linhas 530); primeira: `client.Player.Position is { } p && (uint)(p.X + 0x33d) <= 800 && (uint)(p.Y - 0x24e) <= 0x276;`
86. `src/MFXBot.Core/Caves/PcpBot.cs:534` `PcpBot.InsideCave` (consumidor): Usa Player.Position (Position do personagem: linhas 534); primeira: `client.Player.Position is { } p && InCave(p);`
87. `src/MFXBot.Core/Caves/PcpBot.cs:549` `PcpBot.FollowLeaderOut` (consumidor): Usa Player.Position (Position do personagem: linhas 549); primeira: `|| leader.Player.Position is not { } lp)`
88. `src/MFXBot.Core/Caves/PcpBot.cs:574` `PcpBot.TravelRoute` (consumidor): Usa Player.Position (Position do personagem: linhas 574,576,594); primeira: `int? start = client.Player.Position is { } p ? _kit.Data.TravelStart(p) : null;`
89. `src/MFXBot.Core/Caves/PcpBot.cs:657` `PcpBot.WaitForArrival` (consumidor): Usa Player.Position (Position do personagem: linhas 657); primeira: `if (client.Player.Position == at)`
90. `src/MFXBot.Core/Caves/PcpBot.cs:823` `PcpBot.ClearNearbyMobs` (consumidor): Usa Player.Position (Position do personagem: linhas 823); primeira: `if (client.Player.Position is not { } me)`
91. `src/MFXBot.Core/Caves/PcpBot.cs:1015` `PcpBot.ExitCave` (consumidor): Usa Player.Position (Position do personagem: linhas 1015); primeira: `while (client.Player.Position != ExitArrive)`
92. `src/MFXBot.Core/Caves/PcpBot.cs:1051` `PcpBot.KillNamedTarget` (consumidor): Usa Player.Position (Position do personagem: linhas 1051,1099); primeira: `&& (!nearOnly || client.Player.Position is not { } me || RouteGraph.Dist(me, (t.X, t.Y)) <= range))`
93. `src/MFXBot.Core/Caves/PcpBot.cs:1226` `PcpBot (membro privado)` (consumidor): Usa Player.Position (Position do personagem: linhas 1226,1230); primeira: `var last = client.Player.Position;`
94. `src/MFXBot.Core/Caves/PcpBot.cs:1351` `PcpBot.MailPcp` (consumidor): Usa Player.Position (Position do personagem: linhas 1351,1368); primeira: `var from = client.Player.Position;`
95. `src/MFXBot.Core/Caves/PcpBot.cs:1405` `PcpBot.TeleportStone` (consumidor): Usa Player.Position (Position do personagem: linhas 1405); primeira: `var from = client.Player.Position;`
96. `src/MFXBot.Core/Caves/PcpBot.cs:1420` `PcpBot.WaitTeleport` (consumidor): Usa Player.Position (Position do personagem: linhas 1420); primeira: `if (from is { } f && client.Player.Position is { } p && RouteGraph.Dist(p, f) >= 51)`
97. `src/MFXBot.Core/Caves/RouteWalker.cs:24` `RouteWalker.Stayed` (consumidor): Usa Player.Position (Position do personagem: linhas 24); primeira: `before is { } b && client.Player.Position is { } p && Dist(b, p) <= 2;`
98. `src/MFXBot.Core/Caves/RouteWalker.cs:41` `RouteWalker.Walk` (consumidor): Usa Player.Position (Position do personagem: linhas 41,61); primeira: `if (client.Player.Position is { } me)`
99. `src/MFXBot.Core/Caves/RouteWalker.cs:184` `RouteWalker.LogMiss` (consumidor): Usa Player.Position (Position do personagem: linhas 184); primeira: `var at = client.Player.Position;`

*Decisões que dependem dele:* Posicao e a base de toda navegacao, spot, Revive e busca de mobs. Position null (ponteiro invalido, float NaN) => Navigator.MoveTo/Adjust/WalkToNode/ReturnToSpot/AdjustTo/AdjustNear/AdjustExact devolvem false/saem (ex.: Navigator.cs:59-60, 297, 339, 435, 467, 535, 548, 569, 582, 596); Navigator.Walking e StillTimer.Seconds usam IsMoving e, sem ele, a mudanca de posicao (null != ultimo conta como mudanca, Navigator.cs:520-525, 506-509); BotManager nao define Spot/posicao de Revive se null (255, 263); UiBridge nao salva posicoes (394-412) e envia pos nulo ao status (625). Em ENTIDADES, X/Y nulos viram 0 (EntityListReader.cs:83-84 '?? 0') — uma entidade com leitura falha aparece em (0,0), dado enganoso mas sem excecao.

<a id="jog-05"></a>
#### jog-05 · OFF_Y = PlayerY

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_Y | [0x0114514C]++0x814 (jogador); entidade++0x814 | +0x814 | jogador e entidade | float32 | não | **vivo**: vivo; write_position proibido. Inventario confere; consumidores sao muito mais numerosos que os 3 citados (position() aparece em ~200 pontos). |
| FaustoBot | PlayerY | 0x0114514C -> [ptr]+0x814 (objeto do personagem = *(uint*)0x0114514C) | +0x814 | jogador e entidade | float | não | **vivo**: vivo |

**Significado**

- BlazesBot (`OFF_Y`): Coordenada Y em float; dividir por 20 e truncar para o mundo (floor se >0, ceil se <=0).
- FaustoBot (`PlayerY`): float: posicao Y do mundo; mapa = valor/20 truncado.

##### No BlazesBot

**`OFF_Y`**

1. `blazesbot/core/memory.py:68` `OFF_Y` (definicao): +0x814.
2. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_Y]): le o uint em PLAYER_BASE e soma +0x814; None se o elo for nulo ou < 0x10000.
3. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
4. `blazesbot/core/memory.py:1103` `Memory._coord` (leitor): read_float / 20.0 truncado em direcao a zero.
5. `blazesbot/core/memory.py:1116` `Memory.y` (leitor): Chama _coord.
6. `blazesbot/core/memory.py:1119` `Memory.position` (leitor): (x,y) ou None se qualquer um for None.
7. `blazesbot/core/memory.py:1784` `Memory.alvo_atual` (leitor): pos do alvo (obj+OFF_X/Y).
8. `blazesbot/core/memory.py:1832` `Memory.entidades_vivas` (leitor): pos de cada entidade; descarta (0,0).
9. `blazesbot/core/lista_de_entidades.py:79` `lista_de_entidades.ler` (leitor): struct '<ff' em +0x810 -> x,y int(/20).
10. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
11. `blazesbot/core/memory.py:2737` `Memory.critical_ok` (consumidor): Exige hp, position e max_hp nao-None; usado como porteiro em supervisor.py:966/1380/1528/1749.., navegacao.py:2312/2343, combate.py:1131, pcp/fada.py:215, web_posicao_fixa.py:57, main.py:420.
12. `blazesbot/bot/navegacao.py:605` `Navigator/PosicaoSemPico` (consumidor): self._posicao = PosicaoSemPico(memory.position): base de toda a navegacao e deteccao de travamento.
13. `blazesbot/bot/bc/routine.py:1662` `BC routine` (consumidor): Posicao para rotas/waypoints; ainda ui_service.py:198/242/553 (cave) e mapa_bc.*.
14. `blazesbot/bot/hh/entrada.py:253` `HH / PCP` (consumidor): esta_dentro_da_hh(position()); pcp/entrada.py:96/142, pcp/coleira.py:65 (coleira do ponto).
15. `blazesbot/core/vizinhanca.py:58` `vizinhanca / censo_de_mobs` (consumidor): Distancia aos mobs; censo_de_mobs.py:71 e aprendiz_de_rotas.py:194.
16. `blazesbot/bot/login_states.py:302` `login_states` (consumidor): position() is not None = esta no mundo; login.py:676.

*Decisões que dependem dele:* Posicao decide navegacao, deteccao de travamento, entrada/saida de cave (mapa_bc/mapa_hh/mapa_pcp), coleira e vizinhanca de mobs. Falha: position() None -> navegacao nao avanca ('sem leitura'), esta_dentro_* tratam como fora/indefinido, critical_ok False; nunca inventa (0,0) (entidades_vivas descarta (0,0)).

##### No FaustoBot

**`PlayerY`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:20` `GameOffsets.PlayerX/PlayerY` (definicao): const int PlayerY = 0x814 (float); a constante vale para jogador E entidade (EntityListReader usa PlayerX/PlayerY).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:59` `PlayerReader.Position` (leitor): Process.ReadSingle(obj + PlayerY); linha 60: se x ou y nulos ou NaN, Position devolve null.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:62` `PlayerReader.Position (conversao)` (intermediario): ((int)MathF.Truncate(x / PositionScale), (int)MathF.Truncate(y / PositionScale)): coordenada do mapa em metros inteiros.
6. `src/MFXBot.Core/Memory/EntityListReader.cs:98` `EntityListReader.ToMap` (intermediario): float.IsFinite(raw) ? (int)Truncate(raw / PositionScale) : 0 — NaN/infinito viram 0 nas entidades.
7. `src/MFXBot.Core/Memory/EntityListReader.cs:83` `EntityListReader.Read` (consumidor): Le X (83) e Y (84) da ENTIDADE (mesmo layout) e grava EntityInfo.X/Y via ToMap (94).
8. `src/MFXBot.Core/Memory/EntityListReader.cs:68` `EntityListReader.Around/Distance` (consumidor): Around(range) ordena entidades por Distance ao personagem (73-78); usado em varios bots (CombatBot 458, 557, 870...).
9. `src/MFXBot.Core/Memory/TargetReader.cs:27` `TargetReader.Current` (consumidor): TargetInfo(id, e.Name, e.Level, e.HpPercent, e.X, e.Y) do alvo atual.
10. `src/MFXBot.Core/Caves/NpcTalker.cs:138` `NpcTalker.Precise` (consumidor): Le X (139) e Y (139) SEM truncar, divide por PositionScale (140); EntityClick (118-136) converte a diferenca NPC-personagem em pixel para clicar no NPC.
11. `src/MFXBot.Core/Caves/DrLureBot.cs:136` `DrLureBot.FindByName` (consumidor): Devolve (e.X, e.Y) da primeira entidade com o nome do chefe.
12. `src/MFXBot.App/UiBridge.cs:394` `UiBridge.Handle` (consumidor): Usa Player.Position (Position do personagem: linhas 394,403,412); primeira: `if (_selected is { } who && _clients.Values.FirstOrDefault(c => c.Name.Equals(who, StringComparison.OrdinalIgnoreCase))?.Player.Position is { } pos)`
13. `src/MFXBot.App/UiBridge.cs:625` `UiBridge.SendStatus` (consumidor): Usa Player.Position (Position do personagem: linhas 625); primeira: `var pos = player.Position;`
14. `src/MFXBot.Core/Bot/BotManager.cs:255` `BotManager.Start` (consumidor): Usa Player.Position (Position do personagem: linhas 255,263); primeira: `if (script.Battle.Spot.Use && client.Player.Position is { } start)`
15. `src/MFXBot.Core/Bot/CombatBot.cs:75` `CombatBot.Run` (consumidor): Usa Player.Position (Position do personagem: linhas 75); primeira: `_helperStart = client.Player.Position;`
16. `src/MFXBot.Core/Bot/CombatBot.cs:167` `CombatBot.Attack` (consumidor): Usa Player.Position (Position do personagem: linhas 167); primeira: `if (spot.AntiLootBug && DateTime.Now - _lastAntiLoot >= MinuteInterval && client.Player.Position is { } here)`
17. `src/MFXBot.Core/Bot/CombatBot.cs:450` `CombatBot.UseLeaderPosition` (consumidor): Usa Player.Position (Position do personagem: linhas 450); primeira: `if (!spot.Use || !spot.UsePositionOf || client.Player.Position is not { } me)`
18. `src/MFXBot.Core/Bot/CombatBot.cs:512` `CombatBot.SitWhileIdle` (consumidor): Usa Player.Position (Position do personagem: linhas 512); primeira: `var pos = player.Position;`
19. `src/MFXBot.Core/Bot/CombatBot.cs:537` `CombatBot.HandleDeath` (consumidor): Usa Player.Position (Position do personagem: linhas 537); primeira: `var deathPos = client.Player.Position;`
20. `src/MFXBot.Core/Bot/CombatBot.cs:922` `CombatBot.Distance` (consumidor): Usa Player.Position (Position do personagem: linhas 922); primeira: `client.Player.Position is { } me ? EntityListReader.Distance(e, me) : 0;`
21. `src/MFXBot.Core/Bot/FarmErrands.cs:32` `FarmErrands.Started` (consumidor): Usa Player.Position (Position do personagem: linhas 32); primeira: `_start = client.Player.Position;`
22. `src/MFXBot.Core/Bot/FarmErrands.cs:67` `FarmErrands.Sell` (consumidor): Usa Player.Position (Position do personagem: linhas 67); primeira: `if (client.Player.Position is { } here && RouteGraph.Default.NearestSellNpc(here) is { } nearest)`
23. `src/MFXBot.Core/Bot/FarmErrands.cs:165` `FarmErrands.Mail` (consumidor): Usa Player.Position (Position do personagem: linhas 165); primeira: `if (client.Player.Position is not { } here || RouteGraph.Default.NearestMailNpc(here) is not { } nearest)`
24. `src/MFXBot.Core/Bot/FarmErrands.cs:241` `FarmErrands.ReturnCharm` (consumidor): Usa Player.Position (Position do personagem: linhas 241,246); primeira: `var from = client.Player.Position;`
25. `src/MFXBot.Core/Bot/FarmErrands.cs:272` `FarmErrands.BackToStart` (consumidor): Usa Player.Position (Position do personagem: linhas 272); primeira: `if (client.Player.Position != start)`
26. `src/MFXBot.Core/Bot/Navigator.cs:59` `Navigator.MoveTo` (consumidor): Usa Player.Position (Position do personagem: linhas 59); primeira: `if (client.Player.Hp is 0 || Distance(destination) is not { } d || client.Player.Position is not { } me)`
27. `src/MFXBot.Core/Bot/Navigator.cs:92` `Navigator.Distance` (consumidor): Usa Player.Position (Position do personagem: linhas 92); primeira: `client.Player.Position is { } me ? Math.Sqrt(Math.Pow(me.X - point.X, 2) + Math.Pow(me.Y - point.Y, 2)) : null;`
28. `src/MFXBot.Core/Bot/Navigator.cs:119` `Navigator.BigMapClick` (consumidor): Usa Player.Position (Position do personagem: linhas 119); primeira: `var before = client.Player.Position;`
29. `src/MFXBot.Core/Bot/Navigator.cs:150` `Navigator.MinimapClick` (consumidor): Usa Player.Position (Position do personagem: linhas 150,166,176); primeira: `var last = client.Player.Position;`
30. `src/MFXBot.Core/Bot/Navigator.cs:208` `Navigator.BigMapRun` (consumidor): Usa Player.Position (Position do personagem: linhas 208); primeira: `var before = client.Player.Position;`
31. `src/MFXBot.Core/Bot/Navigator.cs:248` `Navigator.Glide` (consumidor): Usa Player.Position (Position do personagem: linhas 248,252); primeira: `var prev = client.Player.Position;`
32. `src/MFXBot.Core/Bot/Navigator.cs:278` `Navigator.Adjust` (consumidor): Usa Player.Position (Position do personagem: linhas 278,283,297,313,324); primeira: `var prev = client.Player.Position;`
33. `src/MFXBot.Core/Bot/Navigator.cs:339` `Navigator.WalkToNode` (consumidor): Usa Player.Position (Position do personagem: linhas 339); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me || Distance(node) is not { } d)`
34. `src/MFXBot.Core/Bot/Navigator.cs:360` `Navigator.WaitStopped` (consumidor): Usa Player.Position (Position do personagem: linhas 360,371); primeira: `var start = client.Player.Position;`
35. `src/MFXBot.Core/Bot/Navigator.cs:412` `Navigator.StepToward` (consumidor): Usa Player.Position (Position do personagem: linhas 412); primeira: `if (Distance(point) is not { } d || client.Player.Position is not { } me || Math.Round(d) >= 61 || Math.Round(d) <= minDistance)`
36. `src/MFXBot.Core/Bot/Navigator.cs:435` `Navigator.ReturnToSpot` (consumidor): Usa Player.Position (Position do personagem: linhas 435,446); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
37. `src/MFXBot.Core/Bot/Navigator.cs:467` `Navigator.AdjustTo` (consumidor): Usa Player.Position (Position do personagem: linhas 467,475); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
38. `src/MFXBot.Core/Bot/Navigator.cs:499` `Navigator.StillTimer` (consumidor): Usa Player.Position (Position do personagem: linhas 499,506); primeira: `_last = client.Player.Position;`
39. `src/MFXBot.Core/Bot/Navigator.cs:522` `Navigator.Walking` (consumidor): Usa Player.Position (Position do personagem: linhas 522); primeira: `var p = client.Player.Position;`
40. `src/MFXBot.Core/Bot/Navigator.cs:535` `Navigator.AdjustNear` (consumidor): Usa Player.Position (Position do personagem: linhas 535,548); primeira: `if (client.Player.Position is not { } start || client.Player.Hp is 0)`
41. `src/MFXBot.Core/Bot/Navigator.cs:569` `Navigator.AdjustExact` (consumidor): Usa Player.Position (Position do personagem: linhas 569,582,591,596); primeira: `if (client.Player.Position is not { } start || client.Player.Hp is 0)`
42. `src/MFXBot.Core/Bot/Navigator.cs:646` `Navigator.Follow` (consumidor): Usa Player.Position (Position do personagem: linhas 646,656); primeira: `var last = client.Player.Position;`
43. `src/MFXBot.Core/Bot/Navigator.cs:672` `Navigator.ClickMinimapToward` (consumidor): Usa Player.Position (Position do personagem: linhas 672); primeira: `if (client.Player.Position is not { } me)`
44. `src/MFXBot.Core/Bot/Navigator.cs:698` `Navigator.MinimapStep` (consumidor): Usa Player.Position (Position do personagem: linhas 698); primeira: `if (client.Player.Position is not { } me)`
45. `src/MFXBot.Core/Bot/Navigator.cs:872` `Navigator.BigMapStep` (consumidor): Usa Player.Position (Position do personagem: linhas 872); primeira: `var before = client.Player.Position;`
46. `src/MFXBot.Core/Bot/Navigator.cs:905` `Navigator.StartedWalking` (consumidor): Usa Player.Position (Position do personagem: linhas 905); primeira: `if (client.Player.Position != before)`
47. `src/MFXBot.Core/Bot/Navigator.cs:928` `Navigator (membro privado)` (consumidor): Usa Player.Position (Position do personagem: linhas 928,935,946); primeira: `var last = client.Player.Position;`
48. `src/MFXBot.Core/Bot/Reviver.cs:116` `Reviver.Done` (consumidor): Usa Player.Position (Position do personagem: linhas 116); primeira: `Info($"reviveu em ({client.Player.Position?.X}, {client.Player.Position?.Y}).");`
49. `src/MFXBot.Core/Bot/TeamCoordinator.cs:328` `TeamCoordinator.CheckTeamMembers` (consumidor): Usa Player.Position (Position do personagem: linhas 328,329); primeira: `var mine = _me.Client.Player.Position;`
50. `src/MFXBot.Core/Caves/BcBot.cs:232` `BcBot.StonePath` (consumidor): Usa Player.Position (Position do personagem: linhas 232); primeira: `if (client.Player.Position != charm && _nav.Distance(charm) is { } d && Math.Round(d) < 55)`
51. `src/MFXBot.Core/Caves/BcBot.cs:285` `BcBot.Inside` (consumidor): Usa Player.Position (Position do personagem: linhas 285); primeira: `if (_data.Npcs["enterCave"].Arrive is { } arrive && client.Player.Position is { } here && here != arrive`
52. `src/MFXBot.Core/Caves/BcBot.cs:412` `BcBot.NearbyClear` (consumidor): Usa Player.Position (Position do personagem: linhas 412); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
53. `src/MFXBot.Core/Caves/BcBot.cs:467` `BcBot.KillSingle` (consumidor): Usa Player.Position (Position do personagem: linhas 467); primeira: `&& client.Player.Position is { } me && Dist(me, t) <= reach)`
54. `src/MFXBot.Core/Caves/CaveKit.cs:522` `CaveKit.GoTo` (consumidor): Usa Player.Position (Position do personagem: linhas 522); primeira: `if (client.Player.Position is not { } me)`
55. `src/MFXBot.Core/Caves/CaveKit.cs:561` `CaveKit.WalkToNode` (consumidor): Usa Player.Position (Position do personagem: linhas 561); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
56. `src/MFXBot.Core/Caves/CaveKit.cs:584` `CaveKit.WalkCaveNodes` (consumidor): Usa Player.Position (Position do personagem: linhas 584); primeira: `if (nodes.Count == 0 || client.Player.Position is not { } me)`
57. `src/MFXBot.Core/Caves/CaveKit.cs:640` `CaveKit.StonePrep` (consumidor): Usa Player.Position (Position do personagem: linhas 640,642,648); primeira: `if (client.Player.Position != charm && Nav.Distance(charm) is { } d && Math.Round(d) < 55)`
58. `src/MFXBot.Core/Caves/CwcBot.cs:187` `CwcBot.ReviveInCave` (consumidor): Usa Player.Position (Position do personagem: linhas 187,189); primeira: `if (client.Player.Position is not { } p || RouteGraph.Dist(p, start) > 30)`
59. `src/MFXBot.Core/Caves/CwcBot.cs:272` `CwcBot.RejoinFight` (consumidor): Usa Player.Position (Position do personagem: linhas 272); primeira: `if (client.Player.Position is not { } p || RouteGraph.Dist(p, _kit.Data.Points[s.Group]) > 80)`
60. `src/MFXBot.Core/Caves/CwcBot.cs:454` `CwcBot.FollowLeader` (consumidor): Usa Player.Position (Position do personagem: linhas 454); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
61. `src/MFXBot.Core/Caves/CwcBot.cs:818` `CwcBot.RingPath` (consumidor): Usa Player.Position (Position do personagem: linhas 818); primeira: `if (client.Player.Position is not { } here)`
62. `src/MFXBot.Core/Caves/CwcBot.cs:927` `CwcBot.Leash` (consumidor): Usa Player.Position (Position do personagem: linhas 927); primeira: `if (client.Player.Position is not { } me || RouteGraph.Dist(me, anchor) <= LeashRadius)`
63. `src/MFXBot.Core/Caves/CwcBot.cs:994` `CwcBot.Kite` (consumidor): Usa Player.Position (Position do personagem: linhas 994); primeira: `if (client.Player.Position is not { } me`
64. `src/MFXBot.Core/Caves/CwcBot.cs:1139` `CwcBot.Travel` (consumidor): Usa Player.Position (Position do personagem: linhas 1139,1149,1169); primeira: `Info($"Área desconhecida: [{client.Player.Location}] {client.Player.Position?.X}, {client.Player.Position?.Y}.");`
65. `src/MFXBot.Core/Caves/CwcBot.cs:1196` `CwcBot.NearPortalRoute` (consumidor): Usa Player.Position (Position do personagem: linhas 1196); primeira: `if (client.Player.Position is not { } p)`
66. `src/MFXBot.Core/Caves/DrLureBot.cs:79` `DrLureBot.Lure` (consumidor): Usa Player.Position (Position do personagem: linhas 79,106); primeira: `if (client.Player.Position is { } me)`
67. `src/MFXBot.Core/Caves/HhBot.cs:154` `HhBot.MainCycle` (consumidor): Usa Player.Position (Position do personagem: linhas 154); primeira: `if (client.Player.Position is not { } pos)`
68. `src/MFXBot.Core/Caves/HhBot.cs:236` `HhBot.NearArrival` (consumidor): Usa Player.Position (Position do personagem: linhas 236); primeira: `client.Player.Position is { } p && Dist(p, _kit.Data.Points["hhArrive"]) <= 15;`
69. `src/MFXBot.Core/Caves/HhBot.cs:240` `HhBot.NearestLeg` (consumidor): Usa Player.Position (Position do personagem: linhas 240); primeira: `if (client.Player.Position is not { } p)`
70. `src/MFXBot.Core/Caves/HhBot.cs:514` `HhBot.Travel` (consumidor): Usa Player.Position (Position do personagem: linhas 514); primeira: `bool pastFay = client.Player.Position is { } p && Dist(p, westSuburb) < 150`
71. `src/MFXBot.Core/Caves/HhBot.cs:573` `HhBot.FayToWestSuburb` (consumidor): Usa Player.Position (Position do personagem: linhas 573); primeira: `if (!_kit.InStone() && client.Player.Position is { } p && p.Y > -490)`
72. `src/MFXBot.Core/Caves/HhBot.cs:700` `HhBot.FairyCycle` (consumidor): Usa Player.Position (Position do personagem: linhas 700,733,739); primeira: `if (client.Player.Position is not { } pos)`
73. `src/MFXBot.Core/Caves/HhBot.cs:787` `HhBot.Revive` (consumidor): Usa Player.Position (Position do personagem: linhas 787); primeira: `if (client.Player.Position is { } p && !Inside(p))`
74. `src/MFXBot.Core/Caves/HollowBot.cs:351` `HollowBot.FollowLeader` (consumidor): Usa Player.Position (Position do personagem: linhas 351); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
75. `src/MFXBot.Core/Caves/HollowBot.cs:528` `HollowBot.ClearNearby` (consumidor): Usa Player.Position (Position do personagem: linhas 528); primeira: `if (client.Player.Position is { } center)`
76. `src/MFXBot.Core/Caves/HollowBot.cs:581` `HollowBot.Kite` (consumidor): Usa Player.Position (Position do personagem: linhas 581); primeira: `if (client.Player.Position is not { } me`
77. `src/MFXBot.Core/Caves/NpcTalker.cs:204` `NpcTalker.Teleport` (consumidor): Usa Player.Position (Position do personagem: linhas 204,255); primeira: `var start = client.Player.Position;`
78. `src/MFXBot.Core/Caves/NpcTalker.cs:312` `NpcTalker.Arrived` (consumidor): Usa Player.Position (Position do personagem: linhas 312); primeira: `if (client.Player.Position is not { } p)`
79. `src/MFXBot.Core/Caves/NpcTalker.cs:331` `NpcTalker.WaitArrive` (consumidor): Usa Player.Position (Position do personagem: linhas 331,336); primeira: `var start = client.Player.Position;`
80. `src/MFXBot.Core/Caves/NpcTalker.cs:352` `NpcTalker.EnsureSpot` (consumidor): Usa Player.Position (Position do personagem: linhas 352); primeira: `if (spot is not { } s || goToSpot is null || client.Player.Position is not { } p || p == s)`
81. `src/MFXBot.Core/Caves/PcpBot.cs:206` `PcpBot.OneRun` (consumidor): Usa Player.Position (Position do personagem: linhas 206,216,221); primeira: `if (client.Player.Position is { } start && RouteGraph.Dist(start, entrance) > 20)`
82. `src/MFXBot.Core/Caves/PcpBot.cs:397` `PcpBot.AnchorHere` (consumidor): Usa Player.Position (Position do personagem: linhas 397); primeira: `if (client.Player.Position is { } p)`
83. `src/MFXBot.Core/Caves/PcpBot.cs:402` `PcpBot.OutOfAnchor` (consumidor): Usa Player.Position (Position do personagem: linhas 402); primeira: `_anchor.Radius > 0 && client.Player.Position is { } p && RouteGraph.Dist(p, _anchor.Pos) > _anchor.Radius;`
84. `src/MFXBot.Core/Caves/PcpBot.cs:477` `PcpBot.PcpAttack` (consumidor): Usa Player.Position (Position do personagem: linhas 477); primeira: `if (t is not null && client.Player.Position is { } me && RouteGraph.Dist(me, (t.X, t.Y)) > range)`
85. `src/MFXBot.Core/Caves/PcpBot.cs:530` `PcpBot.OnCloudIsland` (consumidor): Usa Player.Position (Position do personagem: linhas 530); primeira: `client.Player.Position is { } p && (uint)(p.X + 0x33d) <= 800 && (uint)(p.Y - 0x24e) <= 0x276;`
86. `src/MFXBot.Core/Caves/PcpBot.cs:534` `PcpBot.InsideCave` (consumidor): Usa Player.Position (Position do personagem: linhas 534); primeira: `client.Player.Position is { } p && InCave(p);`
87. `src/MFXBot.Core/Caves/PcpBot.cs:549` `PcpBot.FollowLeaderOut` (consumidor): Usa Player.Position (Position do personagem: linhas 549); primeira: `|| leader.Player.Position is not { } lp)`
88. `src/MFXBot.Core/Caves/PcpBot.cs:574` `PcpBot.TravelRoute` (consumidor): Usa Player.Position (Position do personagem: linhas 574,576,594); primeira: `int? start = client.Player.Position is { } p ? _kit.Data.TravelStart(p) : null;`
89. `src/MFXBot.Core/Caves/PcpBot.cs:657` `PcpBot.WaitForArrival` (consumidor): Usa Player.Position (Position do personagem: linhas 657); primeira: `if (client.Player.Position == at)`
90. `src/MFXBot.Core/Caves/PcpBot.cs:823` `PcpBot.ClearNearbyMobs` (consumidor): Usa Player.Position (Position do personagem: linhas 823); primeira: `if (client.Player.Position is not { } me)`
91. `src/MFXBot.Core/Caves/PcpBot.cs:1015` `PcpBot.ExitCave` (consumidor): Usa Player.Position (Position do personagem: linhas 1015); primeira: `while (client.Player.Position != ExitArrive)`
92. `src/MFXBot.Core/Caves/PcpBot.cs:1051` `PcpBot.KillNamedTarget` (consumidor): Usa Player.Position (Position do personagem: linhas 1051,1099); primeira: `&& (!nearOnly || client.Player.Position is not { } me || RouteGraph.Dist(me, (t.X, t.Y)) <= range))`
93. `src/MFXBot.Core/Caves/PcpBot.cs:1226` `PcpBot (membro privado)` (consumidor): Usa Player.Position (Position do personagem: linhas 1226,1230); primeira: `var last = client.Player.Position;`
94. `src/MFXBot.Core/Caves/PcpBot.cs:1351` `PcpBot.MailPcp` (consumidor): Usa Player.Position (Position do personagem: linhas 1351,1368); primeira: `var from = client.Player.Position;`
95. `src/MFXBot.Core/Caves/PcpBot.cs:1405` `PcpBot.TeleportStone` (consumidor): Usa Player.Position (Position do personagem: linhas 1405); primeira: `var from = client.Player.Position;`
96. `src/MFXBot.Core/Caves/PcpBot.cs:1420` `PcpBot.WaitTeleport` (consumidor): Usa Player.Position (Position do personagem: linhas 1420); primeira: `if (from is { } f && client.Player.Position is { } p && RouteGraph.Dist(p, f) >= 51)`
97. `src/MFXBot.Core/Caves/RouteWalker.cs:24` `RouteWalker.Stayed` (consumidor): Usa Player.Position (Position do personagem: linhas 24); primeira: `before is { } b && client.Player.Position is { } p && Dist(b, p) <= 2;`
98. `src/MFXBot.Core/Caves/RouteWalker.cs:41` `RouteWalker.Walk` (consumidor): Usa Player.Position (Position do personagem: linhas 41,61); primeira: `if (client.Player.Position is { } me)`
99. `src/MFXBot.Core/Caves/RouteWalker.cs:184` `RouteWalker.LogMiss` (consumidor): Usa Player.Position (Position do personagem: linhas 184); primeira: `var at = client.Player.Position;`

*Decisões que dependem dele:* Posicao e a base de toda navegacao, spot, Revive e busca de mobs. Position null (ponteiro invalido, float NaN) => Navigator.MoveTo/Adjust/WalkToNode/ReturnToSpot/AdjustTo/AdjustNear/AdjustExact devolvem false/saem (ex.: Navigator.cs:59-60, 297, 339, 435, 467, 535, 548, 569, 582, 596); Navigator.Walking e StillTimer.Seconds usam IsMoving e, sem ele, a mudanca de posicao (null != ultimo conta como mudanca, Navigator.cs:520-525, 506-509); BotManager nao define Spot/posicao de Revive se null (255, 263); UiBridge nao salva posicoes (394-412) e envia pos nulo ao status (625). Em ENTIDADES, X/Y nulos viram 0 (EntityListReader.cs:83-84 '?? 0') — uma entidade com leitura falha aparece em (0,0), dado enganoso mas sem excecao.

<a id="jog-06"></a>
#### jog-06 · OFF_HP = PlayerHp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_HP | [0x0114514C]+0x3B8 (jogador); entidade+0x3B8 | +0x3B8 | jogador e entidade | int32 | não | **vivo**: vivo. Inventario confere (context.py:393, rotina_de_cave.py:216, login_states.py:304, critical_ok). |
| FaustoBot | PlayerHp | 0x0114514C -> [ptr]+0x3B8 (objeto do personagem = *(uint*)0x0114514C) | +0x3B8 | jogador e entidade | int32 | não | **vivo**: vivo (verificado 11/10/2026 em Tsuki65, Lifeweaver, FausTOP) |

**Significado**

- BlazesBot (`OFF_HP`): HP atual. Jogador: pontos absolutos. Mob/boss: barra normalizada, max 100.
- FaustoBot (`PlayerHp`): int: HP atual. Em monstros o cliente so conhece o percentual (base 100, buff 0, pct 100), entao o HP atual JA e o %.

##### No BlazesBot

**`OFF_HP`**

1. `blazesbot/core/memory.py:55` `OFF_HP` (definicao): 0x3B8.
2. `blazesbot/core/memory.py:963` `Memory.hp` (leitor): read_int(_player_field(OFF_HP)) ou None.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_HP]): le o uint em PLAYER_BASE e soma +0x3B8; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:1772` `Memory.alvo_atual` (leitor): hp do alvo (obj+OFF_HP); recusa hp<0 ou >maximo (1774).
6. `blazesbot/core/memory.py:1828` `Memory.entidades_vivas` (leitor): hp de cada entidade; filtra hp<0 ou >maximo.
7. `blazesbot/core/entidades.py:85` `parece_entidade` (leitor): hp = read_int(obj+OFF_HP_DA_ENTIDADE) (import com alias na l.35).
8. `blazesbot/core/lista_de_entidades.py:80` `lista_de_entidades.ler` (leitor): hp literal +0x3B8; hp_pct = hp*100/maximo.
9. `blazesbot/core/memory.py:1016` `Memory.bloco_atrasado` (leitor): Le OFF_HP junto do espelho +0x758.
10. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
11. `blazesbot/bot/context.py:77` `GameState.hp_pct` (intermediario): 100*hp/max_hp; devolve 0.0 (NAO None) se hp ou max_hp for falsy.
12. `blazesbot/core/memory.py:1453` `Memory.vida_pct` (intermediario): hp()/max_hp() em %, None se hp None ou max_hp falsy; le a memoria de novo (nao usa o snapshot).
13. `blazesbot/core/memory.py:2737` `Memory.critical_ok` (consumidor): Exige hp, position e max_hp nao-None; usado como porteiro em supervisor.py:966/1380/1528/1749.., navegacao.py:2312/2343, combate.py:1131, pcp/fada.py:215, web_posicao_fixa.py:57, main.py:420.
14. `blazesbot/bot/combate.py:1324` `combate (cura)` (consumidor): bool(state.max_hp) and state.hp_pct <= limiar: dispara cura em batalha (tambem 1343, 1377, 3395, 3656).
15. `blazesbot/bot/rotina_de_cave.py:216` `rotina_de_cave` (consumidor): vivo = (hp() or 0) > 0 para janela de venda; 274 e 314 (hp()==0 e morte: nao conta falha).
16. `blazesbot/bot/login_states.py:304` `login_states` (consumidor): hp > 0 e sinal de que esta no mundo.
17. `blazesbot/bot/pcp/routine.py:214` `pcp/routine` (consumidor): hp=ler(memoria.hp) entregue ao vigia de travamento.
18. `blazesbot/core/target_hybrid.py:175` `MorteDoAlvo.veredito` (consumidor): hp <= 0 do alvo (dict de alvo_atual) = morreu.
19. `blazesbot/bot/bc/combat.py:305` `bc/combat._fase_2_zerou` (consumidor): alvo['hp']==0 + nivel decide fim do boss.
20. `blazesbot/core/mapa_grande.py:342` `mapa_grande._morto` (consumidor): vida_pct()<=0 = morto; None nao e morte.
21. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Maior decisao do bot: cura (poção/skill), emergencia de HP na navegacao, morte do alvo/boss, vigia de travamento e porteiro critical_ok. Leitura None: hp_pct do snapshot vira 0.0 mas as decisoes de cura exigem bool(state.max_hp) e vida_pct devolve None (nao confunde com morrendo); hp()==0 e tratado como morte (rotina_de_cave 314, mapa_grande).

##### No FaustoBot

**`PlayerHp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:25` `GameOffsets.PlayerHp` (definicao): const int PlayerHp = 0x3B8 (int, HP atual; verificado 11/10/2026).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:72` `PlayerReader.Hp` (leitor): Hp => ReadInt(PlayerHp); null se ponteiro/leitura falhar.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:111` `PlayerReader.HpPercent` (intermediario): Hp is {} hp && MaxHp is > 0 and var max ? (int)(hp*100L/max) : null; depende de MaxHp (BaseHp, BuffHp, PercentHp).
7. `src/MFXBot.Core/Memory/EntityListReader.cs:126` `EntityListReader.HpPercent` (intermediario): HP% de qualquer entidade: hp (128) * 100 / max, max = (int)(pct/100f * (baseHp+buffHp)) (129-132); max <= 0 => 0 (133). Para monstros base 100, buff 0, pct 100, entao hp ja e o %.
8. `src/MFXBot.Core/Memory/EntityListReader.cs:94` `EntityListReader.Read` (consumidor): Preenche EntityInfo.HpPercent de toda entidade.
9. `src/MFXBot.Core/Memory/TargetReader.cs:27` `TargetReader.Current` (consumidor): TargetInfo.HpPercent do alvo.
10. `src/MFXBot.Core/Bot/CombatBot.cs:313` `CombatBot.Fight` (consumidor): now.HpPercent <= 0 => alvo morto (fim da luta); 382-383: tempo e HpPercent >= 100 / > 0 decidem se o alvo continua valido.
11. `src/MFXBot.Core/Bot/TargetFilter.cs:38` `TargetFilter` (consumidor): target.HpPercent <= 0 rejeita alvo morto.
12. `src/MFXBot.Core/Bot/CombatBot.cs:865` `CombatBot.AssassinLure/AutoPick` (consumidor): CurrentEntity() is { HpPercent: > 0 } mob (865) e { HpPercent: <= 0 } corpse (895): escolhe mob vivo para atrair e cadaver para Auto Pick.
13. `src/MFXBot.Core/Bot/Fairy.cs:12` `Fairy (cura de time/revive)` (consumidor): IsDead => Entity is { HpPercent: <= 0 } (12); HealMember/TeamHeal/ReviveMember (140,194,198,202,220,223,293,313) decidem cura e revive pelo HpPercent dos membros.
14. `src/MFXBot.Core/Caves/BcBot.cs:415` `BcBot/CaveKit (mobs e alvo)` (consumidor): Filtra mobs vivos (HpPercent > 0) em 415, 425, 466, 483, 622; CaveKit 169 e 268-269 idem.
15. `src/MFXBot.App/UiBridge.cs:629` `UiBridge.SendStatus` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 629); primeira: `_host.StatusChanged(new StatusInfo(name, player.Level, pos?.X, pos?.Y, player.Location, player.Hp ?? 0, player.MaxHp ?? 0,`
16. `src/MFXBot.Core/Bot/CombatBot.cs:124` `CombatBot.Cycle` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 124,153); primeira: `if (client.Player.Hp is > 0)`
17. `src/MFXBot.Core/Bot/CombatBot.cs:200` `CombatBot.AcquireTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 200); primeira: `if (!script.IsEnabled("Attack") || client.Player.Hp is null or 0)`
18. `src/MFXBot.Core/Bot/CombatBot.cs:256` `CombatBot.SetUpFocusLeader` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 256); primeira: `for (int i = 0; i < 20 && client.Target.TargetId != 0 && client.Player.Hp is > 0; i++)`
19. `src/MFXBot.Core/Bot/CombatBot.cs:318` `CombatBot.Fight` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 318); primeira: `if (client.Player.Hp is null or 0)`
20. `src/MFXBot.Core/Bot/CombatBot.cs:515` `CombatBot.SitWhileIdle` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 515); primeira: `if (moving || player.InBattle == true || player.IsSitting != false || player.Hp is null or 0)`
21. `src/MFXBot.Core/Bot/CombatBot.cs:727` `CombatBot.UseNormalPotions` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 727,742,763); primeira: `if (!needHp && !needMp || player.Hp is null or 0)`
22. `src/MFXBot.Core/Bot/CombatBot.cs:865` `CombatBot.AssassinLure` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 865,870,880,887,889,895); primeira: `if (client.Player.Hp is null or 0 || client.Target.CurrentEntity() is not { HpPercent: > 0 } mob)`
23. `src/MFXBot.Core/Bot/CombatBot.cs:914` `CombatBot.ReleaseTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 914); primeira: `for (int i = 0; i < 10 && client.Target.TargetId != 0 && client.Player.Hp is > 0; i++)`
24. `src/MFXBot.Core/Bot/Fairy.cs:94` `Fairy.Step` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 94); primeira: `if (client.Player.Hp is null or 0)`
25. `src/MFXBot.Core/Bot/Fairy.cs:134` `Fairy.Busy` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 134); primeira: `if (player.Hp is null or 0)`
26. `src/MFXBot.Core/Bot/Fairy.cs:163` `Fairy.SelfHeal` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 163); primeira: `if (client.Player.Hp is null or 0)`
27. `src/MFXBot.Core/Bot/Fairy.cs:184` `Fairy.TeamHeal` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 184,200); primeira: `if (client.Player.Hp is null or 0)`
28. `src/MFXBot.Core/Bot/Fairy.cs:223` `Fairy.HealMember` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 223); primeira: `if (now.HpPercent > 97 || client.Player.Hp is null or 0 || clock.Elapsed > HealLimit || client.Target.TargetId != now.Id)`
29. `src/MFXBot.Core/Bot/Fairy.cs:247` `Fairy.CureSpell` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 247); primeira: `if (client.Player.Hp is null or 0)`
30. `src/MFXBot.Core/Bot/Fairy.cs:265` `Fairy.ReviveConstantly` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 265); primeira: `if (client.Player.Hp is null or 0 || client.Player.InBattle == true)`
31. `src/MFXBot.Core/Bot/Fairy.cs:296` `Fairy.ReviveMember` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 296); primeira: `if (client.Player.Hp is null or 0)`
32. `src/MFXBot.Core/Bot/Fairy.cs:378` `Fairy.ReleaseTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 378); primeira: `for (int i = 0; i < 10 && client.Target.TargetId != 0 && client.Player.Hp is > 0; i++)`
33. `src/MFXBot.Core/Bot/FarmErrands.cs:56` `FarmErrands.Sell` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 56); primeira: `if (client.Player.Hp is null or 0)`
34. `src/MFXBot.Core/Bot/FarmErrands.cs:223` `FarmErrands.MountFighting` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 223); primeira: `while (client.Player.InBattle == true && client.Player.Hp is > 0)`
35. `src/MFXBot.Core/Bot/FarmErrands.cs:235` `FarmErrands.ReturnCharm` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 235); primeira: `while (client.Player.InBattle == true && client.Player.Hp is > 0)`
36. `src/MFXBot.Core/Bot/Navigator.cs:59` `Navigator.MoveTo` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 59); primeira: `if (client.Player.Hp is 0 || Distance(destination) is not { } d || client.Player.Position is not { } me)`
37. `src/MFXBot.Core/Bot/Navigator.cs:156` `Navigator.MinimapClick` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 156); primeira: `if (client.Player.Hp is 0)`
38. `src/MFXBot.Core/Bot/Navigator.cs:241` `Navigator.Glide` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 241); primeira: `if (client.Player.Hp is 0 || Distance(destination) is not { } d)`
39. `src/MFXBot.Core/Bot/Navigator.cs:297` `Navigator.Adjust` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 297); primeira: `if (client.Player.Position is not { } me || client.Player.Hp is 0)`
40. `src/MFXBot.Core/Bot/Navigator.cs:339` `Navigator.WalkToNode` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 339); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me || Distance(node) is not { } d)`
41. `src/MFXBot.Core/Bot/Navigator.cs:369` `Navigator.WaitStopped` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 369); primeira: `if (client.Player.Hp is 0)`
42. `src/MFXBot.Core/Bot/Navigator.cs:435` `Navigator.ReturnToSpot` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 435); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
43. `src/MFXBot.Core/Bot/Navigator.cs:467` `Navigator.AdjustTo` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 467); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
44. `src/MFXBot.Core/Bot/Navigator.cs:535` `Navigator.AdjustNear` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 535,548); primeira: `if (client.Player.Position is not { } start || client.Player.Hp is 0)`
45. `src/MFXBot.Core/Bot/Navigator.cs:569` `Navigator.AdjustExact` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 569,582,596); primeira: `if (client.Player.Position is not { } start || client.Player.Hp is 0)`
46. `src/MFXBot.Core/Bot/Navigator.cs:652` `Navigator.Follow` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 652); primeira: `if (client.Player.Hp is 0)`
47. `src/MFXBot.Core/Bot/Navigator.cs:933` `Navigator (membro privado)` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 933); primeira: `if (client.Player.Hp is 0)`
48. `src/MFXBot.Core/Bot/PetCare.cs:31` `PetCare.Summon` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 31); primeira: `if (client.Player.Hp is null or 0)`
49. `src/MFXBot.Core/Bot/PetCare.cs:77` `PetCare.SummonAndFeed` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 77); primeira: `if (!Keyboard.IsSet(f.Summon) || client.Pet is not null || client.Player.Hp is null or 0)`
50. `src/MFXBot.Core/Bot/Reviver.cs:55` `Reviver.Revive` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 55,78,93,97); primeira: `while (client.Player.Hp is 0)`
51. `src/MFXBot.Core/Bot/Reviver.cs:114` `Reviver.Done` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 114); primeira: `bool revived = client.Player.Hp is > 0;`
52. `src/MFXBot.Core/Caves/BcBot.cs:412` `BcBot.NearbyClear` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 412); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
53. `src/MFXBot.Core/Caves/BcBot.cs:464` `BcBot.KillSingle` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 464,481); primeira: `if (client.Player.Hp is 0)`
54. `src/MFXBot.Core/Caves/BcBot.cs:630` `BcBot.SearchTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 630); primeira: `if (client.Player.Hp is 0)`
55. `src/MFXBot.Core/Caves/BcBot.cs:653` `BcBot.Kill` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 653); primeira: `if (client.Player.Hp is 0)`
56. `src/MFXBot.Core/Caves/BcBot.cs:767` `BcBot.ReleaseTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 767); primeira: `while (client.Target.TargetId != 0 && client.Player.Hp is > 0)`
57. `src/MFXBot.Core/Caves/BcBot.cs:793` `BcBot.Rest` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 793); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
58. `src/MFXBot.Core/Caves/BcBot.cs:919` `BcBot.PainfulDeath` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 919,923); primeira: `if (client.Player.Hp is not 0)`
59. `src/MFXBot.Core/Caves/BcBot.cs:937` `BcBot.Tick` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 937); primeira: `if (client.Player.Hp is 0)`
60. `src/MFXBot.Core/Caves/BcBot.cs:947` `BcBot.Mount` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 947); primeira: `if (client.Player.IsMounted == true || client.Player.Hp is 0 || _cfg.Key("mount") is null)`
61. `src/MFXBot.Core/Caves/BcBot.cs:980` `BcBot.Dismount` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 980); primeira: `while (client.Player.IsMounted == true && client.Player.Hp is > 0)`
62. `src/MFXBot.Core/Caves/CaveKit.cs:67` `CaveKit.Tick` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 67); primeira: `if (DeathAborts && client.Player.Hp is 0)`
63. `src/MFXBot.Core/Caves/CaveKit.cs:152` `CaveKit.ReleaseTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 152); primeira: `for (int i = 0; i < 20 && client.Target.TargetId != 0 && client.Player.Hp is > 0; i++)`
64. `src/MFXBot.Core/Caves/CaveKit.cs:180` `CaveKit.SearchTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 180); primeira: `if (client.Player.Hp is 0)`
65. `src/MFXBot.Core/Caves/CaveKit.cs:351` `CaveKit.Rest` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 351,382,388); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
66. `src/MFXBot.Core/Caves/CaveKit.cs:427` `CaveKit.Mount` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 427); primeira: `if (client.Player.IsMounted == true || client.Player.Hp is 0 || Cfg.Key("mount") is null)`
67. `src/MFXBot.Core/Caves/CaveKit.cs:460` `CaveKit.Dismount` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 460); primeira: `while (client.Player.IsMounted == true && client.Player.Hp is > 0)`
68. `src/MFXBot.Core/Caves/CaveKit.cs:561` `CaveKit.WalkToNode` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 561); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
69. `src/MFXBot.Core/Caves/CwcBot.cs:180` `CwcBot.ReviveInCave` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 180); primeira: `while (client.Player.Hp is 0)`
70. `src/MFXBot.Core/Caves/CwcBot.cs:454` `CwcBot.FollowLeader` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 454); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
71. `src/MFXBot.Core/Caves/CwcBot.cs:589` `CwcBot.PullBoss` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 589); primeira: `if (client.Player.Hp is 0)`
72. `src/MFXBot.Core/Caves/CwcBot.cs:618` `CwcBot.WaitPull` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 618); primeira: `if (client.Player.Hp is 0)`
73. `src/MFXBot.Core/Caves/CwcBot.cs:858` `CwcBot.KillBoss` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 858); primeira: `if (client.Player.Hp is 0)`
74. `src/MFXBot.Core/Caves/CwcBot.cs:936` `CwcBot.Leash` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 936); primeira: `if (client.Player.Hp is 0)`
75. `src/MFXBot.Core/Caves/HhBot.cs:357` `HhBot.WalkLeg` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 357); primeira: `if (client.Player.Hp is 0)`
76. `src/MFXBot.Core/Caves/HhBot.cs:777` `HhBot.Revive` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 777,782); primeira: `if (client.Player.Hp is not 0)`
77. `src/MFXBot.Core/Caves/HollowBot.cs:351` `HollowBot.FollowLeader` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 351); primeira: `if (client.Player.Hp is 0 || client.Player.Position is not { } me)`
78. `src/MFXBot.Core/Caves/PcpBot.cs:377` `PcpBot.Recover` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 377); primeira: `if (client.Player.Hp is 0)`
79. `src/MFXBot.Core/Caves/PcpBot.cs:415` `PcpBot.WaitTick` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 415); primeira: `if (client.Player.Hp is 0)`
80. `src/MFXBot.Core/Caves/PcpBot.cs:457` `PcpBot.TabToPcpTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 457); primeira: `if (client.Player.Hp is 0)`
81. `src/MFXBot.Core/Caves/PcpBot.cs:715` `PcpBot.KillPhaseAt` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 715); primeira: `if (client.Player.Hp is 0)`
82. `src/MFXBot.Core/Caves/PcpBot.cs:779` `PcpBot.ClearSpecterServants` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 779,788); primeira: `if (client.Player.Hp is 0)`
83. `src/MFXBot.Core/Caves/PcpBot.cs:817` `PcpBot.ClearNearbyMobs` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 817,834); primeira: `if (client.Player.Hp is 0)`
84. `src/MFXBot.Core/Caves/PcpBot.cs:877` `PcpBot.KillCaveBoss` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 877,893); primeira: `if (client.Player.Hp is 0)`
85. `src/MFXBot.Core/Caves/PcpBot.cs:932` `PcpBot.HealWhileTeamFights` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 932); primeira: `if (client.Player.Hp is 0)`
86. `src/MFXBot.Core/Caves/PcpBot.cs:972` `PcpBot.WrapUpFight` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 972); primeira: `if (client.Player.Hp is 0)`
87. `src/MFXBot.Core/Caves/PcpBot.cs:1000` `PcpBot.ExitCave` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 1000); primeira: `if (InsideCave() && client.Player.Hp is 0)`
88. `src/MFXBot.Core/Caves/PcpBot.cs:1037` `PcpBot.KillNamedTarget` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 1037,1048,1071); primeira: `if (client.Player.Hp is 0)`
89. `src/MFXBot.Core/Caves/PcpBot.cs:1140` `PcpBot.HealStep` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 1140,1152,1161,1173,1182); primeira: `if (client.Player.Hp is 0)`
90. `src/MFXBot.Core/Caves/PcpBot.cs:1199` `PcpBot.ReviveIfDead` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 1199,1205); primeira: `if (client.Player.Hp is not 0)`
91. `src/MFXBot.Core/Caves/RouteWalker.cs:124` `RouteWalker.Walk` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 124); primeira: `if (client.Player.Hp is 0 || onStuck is null || ++retries > 5 || !onStuck())`
92. `src/MFXBot.Core/Caves/RouteWalker.cs:148` `RouteWalker.Recover` (consumidor): Usa Player.Hp (Hp/HpPercent do personagem: linhas 148); primeira: `if (client.Player.Hp is 0)`
93. `src/MFXBot.Core/Bot/CombatBot.cs:702` `CombatBot.UseBattlePotions` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 702); primeira: `foreach (var (name, percent) in new[] { ("Hp Battle Potion", player.HpPercent), ("Mp Battle Potion", player.MpPercent) })`
94. `src/MFXBot.Core/Bot/CombatBot.cs:725` `CombatBot.UseNormalPotions` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 725,751,761,768); primeira: `bool needHp = Need("Hp Potion", player.HpPercent, force);`
95. `src/MFXBot.Core/Bot/Fairy.cs:138` `Fairy.Busy` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 138); primeira: `if (f.UseSelfHeal && player.HpPercent < f.SelfHealAt)`
96. `src/MFXBot.Core/Bot/Fairy.cs:156` `Fairy.SelfHeal` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 156,160); primeira: `if (!f.UseSelfHeal || !Keyboard.IsSet(f.SkillKey(1)) || client.Player.HpPercent is not { } hp || hp >= f.SelfHealAt)`
97. `src/MFXBot.Core/Bot/FarmErrands.cs:89` `FarmErrands.Sell` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 89); primeira: `if (script().IsEnabled("Potion") && (client.Player.HpPercent < 70 || client.Player.MpPercent < 70))`
98. `src/MFXBot.Core/Caves/BcBot.cs:696` `BcBot.AttackRound` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 696,700,703); primeira: `if (p.HpPercent is { } hp && hp <= _cfg.UseBpHp)`
99. `src/MFXBot.Core/Caves/BcBot.cs:793` `BcBot.Rest` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 793); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
100. `src/MFXBot.Core/Caves/BcBot.cs:869` `BcBot.Hp` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 869); primeira: `private int Hp() => client.Player.HpPercent ?? 100;`
101. `src/MFXBot.Core/Caves/CaveKit.cs:159` `CaveKit.Hp` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 159); primeira: `public int Hp() => client.Player.HpPercent ?? 100;`
102. `src/MFXBot.Core/Caves/CaveKit.cs:351` `CaveKit.Rest` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 351); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
103. `src/MFXBot.Core/Caves/CwcBot.cs:1082` `CwcBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 1082); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`
104. `src/MFXBot.Core/Caves/DrLureBot.cs:162` `DrLureBot.BattlePotions` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 162); primeira: `bool hp = Below("Hp Battle Potion", client.Player.HpPercent);`
105. `src/MFXBot.Core/Caves/HhBot.cs:486` `HhBot.AttackRound` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 486,490,493); primeira: `if (p.HpPercent is { } hp && hp <= _h.UseBpHp)`
106. `src/MFXBot.Core/Caves/HollowBot.cs:670` `HollowBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (Hp/HpPercent do personagem: linhas 670); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`

*Decisões que dependem dele:* E o detector de morte e a base das pocoes: 'Hp is 0' => morto (CombatBot.Cycle 153 chama HandleDeath; Reviver.Revive 55-97; Navigator aborta com Hp is 0; todos os bots de cave checam). Leitura NULA NAO conta como morte (os testes sao 'is 0'/'is > 0'; os que usam 'is null or 0' tratam null como morto-ou-desconhecido e saem sem agir: CombatBot.cs:200, 318, 515, 727, 742, 763; Fairy 94,134,163...; PetCare 31,77; FarmErrands 56). HpPercent null => Below()/Need() devolvem false (CombatBot.cs:778-780) = nao bebe pocao; CaveKit.Hp()/BcBot.Hp() usam '?? 100' (CaveKit.cs:159, BcBot.cs:869) = assume cheio, nao descansa; BcBot.Rest/CaveKit.Rest saem sem descansar (BcBot.cs:793, CaveKit.cs:351). Em monstros hp ja e porcentagem, base 100.

<a id="jog-07"></a>
#### jog-07 · OFF_MP = PlayerMp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MP | [0x0114514C]+0x3BC | +0x3BC | jogador | int32 | não | **vivo**: vivo. Inventario cita 'Fada via bot/fada.py:172' (so a assinatura); a ligacao real e fada_montagem.py:258 -> fada.py:506. |
| FaustoBot | PlayerMp | 0x0114514C -> [ptr]+0x3BC (objeto do personagem = *(uint*)0x0114514C) | +0x3BC | jogador | int32 | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`OFF_MP`): MP atual.
- FaustoBot (`PlayerMp`): int: MP atual.

##### No BlazesBot

**`OFF_MP`**

1. `blazesbot/core/memory.py:59` `OFF_MP` (definicao): 0x3BC.
2. `blazesbot/core/memory.py:1073` `Memory.mp` (leitor): read_int do campo.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_MP]): le o uint em PLAYER_BASE e soma +0x3BC; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:1017` `Memory.bloco_atrasado` (leitor): Le OFF_MP junto do espelho +0x75C.
6. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
7. `blazesbot/bot/context.py:83` `GameState.mp_pct` (intermediario): 100*mp/max_mp; devolve 0.0 se mp ou max_mp for falsy.
8. `blazesbot/core/memory.py:1442` `Memory.mana_pct` (intermediario): mp()/max_mp() em %, clamp 0..100; None se um deles None ou max<=0.
9. `blazesbot/bot/combate.py:1543` `combate (AoE por mana)` (consumidor): state.mp_pct >= aoe_until_mana_pct decide continuar AoE.
10. `blazesbot/bot/pcp/combate.py:351` `pcp/combate` (consumidor): Sai se nao ha max_mp/mp None; mp_pct <= mana_em_batalha_pct -> pocao de mana (353).
11. `blazesbot/bot/fada_montagem.py:258` `fada_montagem` (consumidor): mana_pct=lambda: _seguro(memoria.mana_pct) injetado na Fada.
12. `blazesbot/bot/fada.py:506` `Fada` (consumidor): mana = self._mana_pct(): decide sentar/voltar a curar.
13. `blazesbot/bot/bc/sonda_da_flag.py:56` `sonda_da_flag` (consumidor): Registra mana na sonda (diagnostico).
14. `blazesbot/bot/app/afericao_do_aliado.py:342` `afericao_do_aliado` (consumidor): Guarda mp do personagem.
15. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Decide pocao de mana (PCP), continuidade de AoE (BC) e quando a Fada senta. Falha: mp None -> mp_pct do snapshot 0.0 (AoE/pocao podem disparar por 'mana baixa' falsa; pcp/combate protege com state.mp is None), mana_pct() None -> Fada fica de pe e cura enquanto der.

##### No FaustoBot

**`PlayerMp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:27` `GameOffsets.PlayerMp` (definicao): const int PlayerMp = 0x3BC (int, MP atual).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:73` `PlayerReader.Mp` (leitor): Mp => ReadInt(PlayerMp).
6. `src/MFXBot.Core/Memory/PlayerReader.cs:119` `PlayerReader.MpPercent` (intermediario): Mp is {} mp && MaxMp is > 0 and var max ? (int)(mp*100L/max) : null; MaxMp = BaseMp + BuffMp (113-116).
7. `src/MFXBot.App/UiBridge.cs:630` `UiBridge.SendStatus` (consumidor): player.Mp ?? 0 e player.MaxMp ?? 0 viram StatusInfo.Mp/MpMax; HomeView.cs:199 _mp.Set(m.Mp, m.MpMax) desenha a barra.
8. `src/MFXBot.Core/Bot/CombatBot.cs:702` `CombatBot.UseBattlePotions` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 702); primeira: `foreach (var (name, percent) in new[] { ("Hp Battle Potion", player.HpPercent), ("Mp Battle Potion", player.MpPercent) })`
9. `src/MFXBot.Core/Bot/CombatBot.cs:726` `CombatBot.UseNormalPotions` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 726,751,761,768); primeira: `bool needMp = Need("Mp Potion", player.MpPercent, force);`
10. `src/MFXBot.Core/Bot/FarmErrands.cs:89` `FarmErrands.Sell` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 89); primeira: `if (script().IsEnabled("Potion") && (client.Player.HpPercent < 70 || client.Player.MpPercent < 70))`
11. `src/MFXBot.Core/Caves/BcBot.cs:694` `BcBot.AttackRound` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 694,698); primeira: `if (!single && !noMana && p.MpPercent is { } mp && mp > _cfg.AoeMana && (aoe || !_cfg.Lure))`
12. `src/MFXBot.Core/Caves/BcBot.cs:795` `BcBot.Rest` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 795); primeira: `if (hp0 >= thrHp && (noMana || (p.MpPercent ?? 100) >= thrMp))`
13. `src/MFXBot.Core/Caves/BcBot.cs:870` `BcBot.Mp` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 870); primeira: `private int Mp() => client.Player.MpPercent ?? 100;`
14. `src/MFXBot.Core/Caves/CaveKit.cs:160` `CaveKit.Mp` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 160); primeira: `public int Mp() => client.Player.MpPercent ?? 100;`
15. `src/MFXBot.Core/Caves/CaveKit.cs:353` `CaveKit.Rest` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 353); primeira: `if (hp0 >= thrHp && (noMana || (p.MpPercent ?? 100) >= thrMp))`
16. `src/MFXBot.Core/Caves/DrLureBot.cs:163` `DrLureBot.BattlePotions` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 163); primeira: `bool mp = Below("Mp Battle Potion", client.Player.MpPercent);`
17. `src/MFXBot.Core/Caves/HhBot.cs:484` `HhBot.AttackRound` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 484,488); primeira: `if (aoe && !noMana && p.MpPercent is { } mp && mp > _h.AoeMana)`
18. `src/MFXBot.Core/Caves/PcpBot.cs:492` `PcpBot.PcpAttack` (consumidor): Usa Player.MpPercent (MpPercent do personagem: linhas 492); primeira: `if (client.Player.InBattle == true && (client.Player.MpPercent ?? 100) >= 40)`

*Decisões que dependem dele:* Decide pocao de MP (CombatBot.UseNormalPotions/UseBattlePotions via Need/Below), limiar de AOE e Battle Potion (BcBot.AttackRound 694-699, HhBot 484-488) e descanso (Rest: MpPercent ?? 100). Leitura nula => MpPercent null => Below/Need devolvem false (sem pocao), BcBot/CaveKit.Mp() devolve 100 (assume cheio, nao descansa por mana), AttackRound pula AOE/battleMana (is { } mp). Classes Assassin/Monk (NoMana = classe 3 ou 7, CaveKit.cs:163) ignoram mana. UI mostra 0/0.

<a id="jog-08"></a>
#### jog-08 · OFF_LEVEL = PlayerLevel (EntityLevel)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_LEVEL | [0x0114514C]+0x3C4 (jogador); entidade+0x3C4 | +0x3C4 | jogador e entidade | byte (Memory); uint16 (lista_de_entidades) | não | **vivo**: vivo na entidade. Memory.level() do jogador so e chamada por probe (memory.py:2667): confere. Divergencia: o inventario nao cita que o nivel do alvo e decisivo no boss (bc/combat.py:228/309). |
| FaustoBot | PlayerLevel (EntityLevel) | 0x0114514C -> [ptr]+0x3C4 (objeto do personagem = *(uint*)0x0114514C) | +0x3C4 | jogador e entidade | uint16 | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`OFF_LEVEL`): Nivel. Entidades: byte, filtro 1..200 (entidades_vivas) ou 1..250 (regioes quentes).
- FaustoBot (`PlayerLevel (EntityLevel)`): ushort: nivel (vale tambem para monstros).

##### No BlazesBot

**`OFF_LEVEL`**

1. `blazesbot/core/memory.py:62` `OFF_LEVEL` (definicao): 0x3C4.
2. `blazesbot/core/memory.py:1095` `Memory.level` (leitor): read_byte do campo do jogador; so probe chama.
3. `blazesbot/core/memory.py:1794` `Memory.alvo_atual` (leitor): 'nivel' do dict do alvo.
4. `blazesbot/core/memory.py:1822` `Memory.entidades_vivas` (leitor): Filtro 1..200.
5. `blazesbot/core/memory.py:1600` `Memory.semear_regioes_quentes` (leitor): Filtro 1..250 antes de marcar a regiao.
6. `blazesbot/core/memory.py:1644` `Memory._procurar_nas_regioes_quentes` (leitor): Filtro 1..250 do achado.
7. `blazesbot/core/memory.py:1708` `Memory._recusar_por_vida_maxima` (leitor): Nivel no log da recusa.
8. `blazesbot/core/entidades.py:88` `parece_entidade` (leitor): nivel_plausivel (1..200).
9. `blazesbot/core/lista_de_entidades.py:89` `lista_de_entidades.ler` (leitor): uint16 literal +0x3C4 -> Entidade.nivel (sem consumidor).
10. `blazesbot/tools/find_base.py:139` `find_base (ferramenta)` (leitor): Valida candidatos a PLAYER_BASE.
11. `blazesbot/bot/bc/combat.py:228` `bc/combat._vigiar_a_virada` (consumidor): lido['nivel']==NIVEL_DA_FASE_1 (50) arma a vigia da virada de fase do boss; 309: nv51 + hp 0 = boss morreu.
12. `blazesbot/bot/bc/sonda_da_flag.py:58` `sonda_da_flag / afericao / executor` (consumidor): Registro em log (tambem afericao_do_aliado.py:205, app/executor.py:2429).
13. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Decide a fase do boss na BC (nv50 -> fase 1, nv51 -> fase 2): nivel errado/None impede armar a vigia da virada e impede concluir 'boss morreu' pela fase 2. Na entidade, nivel fora de faixa descarta a entidade de entidades_vivas/regioes quentes. Memory.level() do jogador: sem consumidor real.

##### No FaustoBot

**`PlayerLevel (EntityLevel)`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:29` `GameOffsets.PlayerLevel / EntityLevel` (definicao): const int PlayerLevel = 0x3C4 (ushort); EntityLevel = 0x3C4 repetido na linha 115 para qualquer entidade.
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:90` `PlayerReader.Level` (leitor): ReadBytes(obj + PlayerLevel, 2) -> BitConverter.ToUInt16 (91-92); null se falhar.
5. `src/MFXBot.Core/Memory/EntityListReader.cs:85` `EntityListReader.Read` (leitor): level = ReadBytes(entity + EntityLevel, 2) ... : 0.
6. `src/MFXBot.Core/Memory/TargetReader.cs:27` `TargetReader.Current` (intermediario): TargetInfo(..., e.Level, ...); record TargetInfo na linha 3 tem Level.
7. `src/MFXBot.App/UiBridge.cs:629` `UiBridge.SendStatus` (consumidor): new StatusInfo(name, player.Level, ...): nivel do personagem enviado a UI (record StatusInfo, UiBridge.cs:61).
8. `src/MFXBot.App/Shell/HomeView.cs:189` `HomeView.SetStatus` (consumidor): if (m.Level is > 0) mostra 'Nv N' no subtitulo (189-190). Unico consumidor de comportamento: apresentacao.
9. `src/MFXBot.Core/Memory/TargetReader.cs:3` `TargetInfo.Level / EntityInfo.Level` (consumidor): Sem consumidor de decisao: grep por .Level no src so acha HomeView.cs:189-190, UiBridge.cs:629 e TargetReader.cs:27.

*Decisões que dependem dele:* Somente exibicao. Leitura nula => Level null => HomeView nao mostra 'Nv'. Nenhuma decisao do bot depende do nivel do personagem ou do alvo (TargetInfo.Level e EntityInfo.Level nao tem leitor).

<a id="jog-09"></a>
#### jog-09 · OFF_MAX_MP = PlayerBaseMp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MAX_MP | [0x0114514C]+0x6EC | +0x6EC | jogador | int32 | não | **vivo**: vivo. Denominador unico desde 04/12/2026: mana_pct e snapshot.mp_pct usam max_mp (1077) = base+buff. Antes mana_pct dividia so pela base (mana_maxima, removida): a conta01, base 18971 + buff 17586, lia 41% com 21% real, e o AoE do Hollow (limite 60%) seguia ate ~31% real. |
| FaustoBot | PlayerBaseMp | 0x0114514C -> [ptr]+0x34C (objeto do personagem = *(uint*)0x0114514C) | +0x34C | jogador | int32 | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`OFF_MAX_MP`): MP maximo base. Memory.max_mp soma OFF_MP_BUFF (e o denominador de mana_pct).
- FaustoBot (`PlayerBaseMp`): int: MP base. MP maximo = base + buff.

##### No BlazesBot

**`OFF_MAX_MP`**

1. `blazesbot/core/memory.py:60` `OFF_MAX_MP` (definicao): 0x6EC.
2. `blazesbot/core/memory.py:1077` `Memory.max_mp` (leitor): base+buff; None se um falhar (1080-1086).
3. `Memory.mana_maxima` (leitor, REMOVIDO em 04/12/2026): lia so OFF_MAX_MP, sem o buff.
4. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_MAX_MP]): le o uint em PLAYER_BASE e soma +0x6EC; None se o elo for nulo ou < 0x10000.
5. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
6. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
7. `blazesbot/bot/context.py:83` `GameState.mp_pct` (intermediario): 100*mp/max_mp; devolve 0.0 se mp ou max_mp for falsy.
8. `blazesbot/core/memory.py:1433` `Memory.mana_pct` (intermediario): Usa max_mp() (base + buff) como denominador.
9. `blazesbot/bot/pcp/combate.py:351` `pcp/combate` (consumidor): not state.max_mp -> nao usa pocao de mana.
10. `blazesbot/bot/fada_montagem.py:258` `Fada via fada_montagem` (consumidor): mana_pct -> fada.py:506.
11. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Denominador de toda % de mana. Falha: max_mp None -> pcp/combate sai sem usar pocao; mana_pct None -> Fada nao senta por mana.

##### No FaustoBot

**`PlayerBaseMp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:31` `GameOffsets.PlayerBaseMp` (definicao): const int PlayerBaseMp = 0x34C (int).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:114` `PlayerReader.MaxMp` (leitor): ReadInt(PlayerBaseMp).
6. `src/MFXBot.Core/Memory/PlayerReader.cs:113` `PlayerReader.MaxMp` (intermediario): MaxMp = ReadInt(PlayerBaseMp) + ReadInt(PlayerBuffMp) (114-116); null se qualquer um falhar.
7. `src/MFXBot.Core/Memory/PlayerReader.cs:119` `PlayerReader.MpPercent` (intermediario): Mp*100/MaxMp (so se MaxMp > 0).
8. `src/MFXBot.App/UiBridge.cs:630` `UiBridge.SendStatus` (consumidor): player.MaxMp ?? 0 => StatusInfo.MpMax (barra da UI).
9. `src/MFXBot.Core/Bot/CombatBot.cs:702` `decisoes por MpPercent (pocao, AOE, descanso)` (consumidor): Todos os consumidores de MpPercent: CombatBot 702,726,751,761,768; FarmErrands 89; BcBot 694,698,795,870; CaveKit 160,353; DrLureBot 163; HhBot 484,488; PcpBot 492.

*Decisões que dependem dele:* Base do MP maximo; sem ela MaxMp e null, MpPercent null e todas as decisoes por mana caem no 'assume cheio'/'nao age' (ver item PlayerMp). Valor 0 (leitura ok mas zero) tambem deixa MaxMp = so o buff; MpPercent so e calculado com MaxMp > 0.

<a id="jog-10"></a>
#### jog-10 · OFF_MP_BUFF = PlayerBuffMp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MP_BUFF | [0x0114514C]+0x6F0 | +0x6F0 | jogador | int32 | não | **vivo**: vivo. Inventario confere (max_mp). Entra em mana_pct pelo max_mp desde 04/12/2026. |
| FaustoBot | PlayerBuffMp | 0x0114514C -> [ptr]+0x350 (objeto do personagem = *(uint*)0x0114514C) | +0x350 | jogador | int32 | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`OFF_MP_BUFF`): Bonus de MP por buff somado ao maximo (so em Memory.max_mp).
- FaustoBot (`PlayerBuffMp`): int: MP de buff/equipamento somado ao base.

##### No BlazesBot

**`OFF_MP_BUFF`**

1. `blazesbot/core/memory.py:61` `OFF_MP_BUFF` (definicao): 0x6F0.
2. `blazesbot/core/memory.py:1079` `Memory.max_mp` (leitor): buff_addr (1079) e read_int (1083); base+buff (1086).
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_MP_BUFF]): le o uint em PLAYER_BASE e soma +0x6F0; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
6. `blazesbot/bot/context.py:83` `GameState.mp_pct` (intermediario): 100*mp/max_mp; devolve 0.0 se mp ou max_mp for falsy.
7. `blazesbot/bot/pcp/combate.py:351` `pcp/combate` (consumidor): state.max_mp (inclui buff) e porteiro da pocao de mana.
8. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Compõe o MP maximo do snapshot. Falha: max_mp() inteiro None (nao devolve so a base).

##### No FaustoBot

**`PlayerBuffMp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:33` `GameOffsets.PlayerBuffMp` (definicao): const int PlayerBuffMp = 0x350 (int).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:114` `PlayerReader.MaxMp` (leitor): ReadInt(PlayerBuffMp) somado a base.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:113` `PlayerReader.MaxMp` (intermediario): MaxMp = ReadInt(PlayerBaseMp) + ReadInt(PlayerBuffMp) (114-116); null se qualquer um falhar.
7. `src/MFXBot.Core/Memory/PlayerReader.cs:119` `PlayerReader.MpPercent` (intermediario): Mp*100/MaxMp (so se MaxMp > 0).
8. `src/MFXBot.App/UiBridge.cs:630` `UiBridge.SendStatus` (consumidor): player.MaxMp ?? 0 => StatusInfo.MpMax (barra da UI).
9. `src/MFXBot.Core/Bot/CombatBot.cs:702` `decisoes por MpPercent (pocao, AOE, descanso)` (consumidor): Todos os consumidores de MpPercent: CombatBot 702,726,751,761,768; FarmErrands 89; BcBot 694,698,795,870; CaveKit 160,353; DrLureBot 163; HhBot 484,488; PcpBot 492.

*Decisões que dependem dele:* Soma ao MP base para o maximo. Leitura nula faz MaxMp null (condicao 'is {} baseMp && is {} buffMp', linha 114), logo MpPercent null: mesma degradacao do item PlayerBaseMp.

<a id="jog-11"></a>
#### jog-11 · OFF_MAX_HP = PlayerBaseHp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MAX_HP | [0x0114514C]+0xDC (jogador); entidade+0xDC | +0xDC | jogador e entidade | int32 | não | **vivo**: vivo; regra do 100 medida em 45.162 leituras (memory.py:579-584). Inventario confere. |
| FaustoBot | PlayerBaseHp | 0x0114514C -> [ptr]+0xDC (objeto do personagem = *(uint*)0x0114514C) | +0xDC | jogador e entidade | int32 | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`OFF_MAX_HP`): HP maximo base. Jogador: soma buff (+0xE0) e bonus % (+0xE4). Alvo legitimo de mob: 100.
- FaustoBot (`PlayerBaseHp`): int: HP base. HP max = trunc(pct/100 x (base+buff)), mesma conta do RaaskiBot.

##### No BlazesBot

**`OFF_MAX_HP`**

1. `blazesbot/core/memory.py:56` `OFF_MAX_HP` (definicao): 0xDC.
2. `blazesbot/core/memory.py:579` `VIDA_MAXIMA_DE_MOB / EXIGIR_VIDA_MAXIMA_DE_MOB` (definicao): 100 e interruptor True (l.584).
3. `blazesbot/core/memory.py:967` `Memory.max_hp` (leitor): base = int(+0xDC); combina com buff e plus (969-984).
4. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_MAX_HP]): le o uint em PLAYER_BASE e soma +0xDC; None se o elo for nulo ou < 0x10000.
5. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
6. `blazesbot/core/memory.py:1773` `Memory.alvo_atual` (leitor): maximo do alvo; maximo<=0 ou hp>maximo -> None (1774); maximo != 100 -> recusa (1778-1782).
7. `blazesbot/core/memory.py:1647` `Memory._procurar_nas_regioes_quentes` (leitor): Confere obj+OFF_MAX_HP == 100 antes de aceitar o achado.
8. `blazesbot/core/memory.py:1825` `Memory.entidades_vivas` (leitor): Aceita 1..5.000.000; inimigos_proximos (1880) filtra ==100 (ESCALA_DE_INIMIGO, l.735).
9. `blazesbot/core/entidades.py:87` `parece_entidade` (leitor): hp_plausivel(maximo).
10. `blazesbot/core/lista_de_entidades.py:81` `lista_de_entidades.ler` (leitor): base,buff = int32 em +0xDC/+0xE0.
11. `blazesbot/core/coleta_de_pets.py:528` `coleta_de_pets.candidatos` (leitor): Pet de terceiro = vida max == HP_DE_PET (243).
12. `blazesbot/core/diagnostico_do_alvo.py:30` `diagnostico_do_alvo` (leitor): Explica por que alvo_atual devolveu vazio.
13. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
14. `blazesbot/bot/context.py:77` `GameState.hp_pct` (intermediario): 100*hp/max_hp; devolve 0.0 (NAO None) se hp ou max_hp for falsy.
15. `blazesbot/core/memory.py:2737` `Memory.critical_ok` (consumidor): Exige hp, position e max_hp nao-None; usado como porteiro em supervisor.py:966/1380/1528/1749.., navegacao.py:2312/2343, combate.py:1131, pcp/fada.py:215, web_posicao_fixa.py:57, main.py:420.
16. `blazesbot/core/memory.py:1477` `Memory.vida_pct` (consumidor): Divide por max_hp(); None se max_hp falsy.
17. `blazesbot/bot/supervisor.py:1382` `supervisor` (consumidor): Log 'Memoria legivel'; 2643 e 2839 repassam max_hp ao mural do time.
18. `blazesbot/bot/pcp/equipe.py:265` `pcp/equipe` (consumidor): max_hp()/position() da conta para a equipe.
19. `blazesbot/bot/time_do_app.py:187` `time_do_app` (consumidor): mural.publicar_estado(max_hp=...).
20. `blazesbot/bot/app/afericao_do_aliado.py:341` `afericao_do_aliado` (consumidor): Guarda max_hp do proprio personagem na aferição.

*Decisões que dependem dele:* Dois papeis: (a) HP maximo do jogador (denominador de toda % de vida, porteiro critical_ok); (b) assinatura de 'e mob' (==100) em alvo_atual/regioes quentes. Falha/!=100: alvo_atual devolve None e loga 'ALVO RECUSADO' (uma vez por combinacao); max_hp None derruba critical_ok e as curas por % (bool(state.max_hp) falso).

##### No FaustoBot

**`PlayerBaseHp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:35` `GameOffsets.PlayerBaseHp` (definicao): const int PlayerBaseHp = 0xDC (int).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:101` `PlayerReader.MaxHp` (leitor): Process.ReadInt32(obj + PlayerBaseHp).
5. `src/MFXBot.Core/Memory/EntityListReader.cs:129` `EntityListReader.HpPercent` (leitor): baseHp = ReadInt32(entity + PlayerBaseHp) ?? 0.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:96` `PlayerReader.MaxHp` (intermediario): obj+BaseHp (101) + obj+BuffHp (102) + ushort PercentHp (103); (int)(percent/100f*(baseHp+buffHp)) (105-106); null se qualquer leitura falhar.
7. `src/MFXBot.Core/Memory/PlayerReader.cs:111` `PlayerReader.HpPercent` (intermediario): hp*100/max se max > 0; null caso contrario.
8. `src/MFXBot.App/UiBridge.cs:629` `UiBridge.SendStatus` (consumidor): player.MaxHp ?? 0 => StatusInfo.HpMax (HomeView.cs:198 _hp.Set(m.Hp, m.HpMax)).
9. `src/MFXBot.Core/Memory/EntityListReader.cs:126` `EntityListReader.HpPercent` (consumidor): Mesma conta para qualquer entidade (129-133); alimenta EntityInfo.HpPercent, TargetInfo.HpPercent (TargetReader.cs:27) e filtros de mob vivo/morto.
10. `src/MFXBot.Core/Bot/CombatBot.cs:702` `CombatBot.UseBattlePotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 702); primeira: `foreach (var (name, percent) in new[] { ("Hp Battle Potion", player.HpPercent), ("Mp Battle Potion", player.MpPercent) })`
11. `src/MFXBot.Core/Bot/CombatBot.cs:725` `CombatBot.UseNormalPotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 725,751,761,768); primeira: `bool needHp = Need("Hp Potion", player.HpPercent, force);`
12. `src/MFXBot.Core/Bot/Fairy.cs:138` `Fairy.Busy` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 138); primeira: `if (f.UseSelfHeal && player.HpPercent < f.SelfHealAt)`
13. `src/MFXBot.Core/Bot/Fairy.cs:156` `Fairy.SelfHeal` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 156,160); primeira: `if (!f.UseSelfHeal || !Keyboard.IsSet(f.SkillKey(1)) || client.Player.HpPercent is not { } hp || hp >= f.SelfHealAt)`
14. `src/MFXBot.Core/Bot/FarmErrands.cs:89` `FarmErrands.Sell` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 89); primeira: `if (script().IsEnabled("Potion") && (client.Player.HpPercent < 70 || client.Player.MpPercent < 70))`
15. `src/MFXBot.Core/Caves/BcBot.cs:696` `BcBot.AttackRound` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 696,700,703); primeira: `if (p.HpPercent is { } hp && hp <= _cfg.UseBpHp)`
16. `src/MFXBot.Core/Caves/BcBot.cs:793` `BcBot.Rest` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 793); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
17. `src/MFXBot.Core/Caves/BcBot.cs:869` `BcBot.Hp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 869); primeira: `private int Hp() => client.Player.HpPercent ?? 100;`
18. `src/MFXBot.Core/Caves/CaveKit.cs:159` `CaveKit.Hp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 159); primeira: `public int Hp() => client.Player.HpPercent ?? 100;`
19. `src/MFXBot.Core/Caves/CaveKit.cs:351` `CaveKit.Rest` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 351); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
20. `src/MFXBot.Core/Caves/CwcBot.cs:1082` `CwcBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 1082); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`
21. `src/MFXBot.Core/Caves/DrLureBot.cs:162` `DrLureBot.BattlePotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 162); primeira: `bool hp = Below("Hp Battle Potion", client.Player.HpPercent);`
22. `src/MFXBot.Core/Caves/HhBot.cs:486` `HhBot.AttackRound` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 486,490,493); primeira: `if (p.HpPercent is { } hp && hp <= _h.UseBpHp)`
23. `src/MFXBot.Core/Caves/HollowBot.cs:670` `HollowBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 670); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`

*Decisões que dependem dele:* Entra no maximo de HP usado para calcular HpPercent do personagem (pocoes, Rest, Fairy, cura) e de entidades. Personagem: leitura nula => MaxHp null => HpPercent null => sem pocao, Rest sai, CaveKit.Hp()=100. Entidade: nula vira 0 (?? 0); com base+buff = 0 o max e 0 e HpPercent devolve 0 = entidade tratada como MORTA (EntityListReader.cs:133), o que pode descartar um alvo vivo por leitura falha.

<a id="jog-12"></a>
#### jog-12 · OFF_HP_BUFF = PlayerBuffHp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_HP_BUFF | [0x0114514C]+0xE0 | +0xE0 | jogador | int32 | não | **vivo**: vivo. Inventario confere (memory.py:964-981 -> 967-984). lista_de_entidades.py:81 tambem le +0xE0 (como 2o int32 apos +0xDC) para entidades. |
| FaustoBot | PlayerBuffHp | 0x0114514C -> [ptr]+0xE0 (objeto do personagem = *(uint*)0x0114514C) | +0xE0 | jogador e entidade | int32 | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`OFF_HP_BUFF`): Bonus de HP por buff somado ao maximo base.
- FaustoBot (`PlayerBuffHp`): int: HP de buff/equipamento.

##### No BlazesBot

**`OFF_HP_BUFF`**

1. `blazesbot/core/memory.py:57` `OFF_HP_BUFF` (definicao): 0xE0.
2. `blazesbot/core/memory.py:970` `Memory.max_hp` (leitor): buff_addr = _player_field(OFF_HP_BUFF); lido em 975; total = base+buff (981).
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_HP_BUFF]): le o uint em PLAYER_BASE e soma +0xE0; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:984` `Memory.max_hp (resultado)` (intermediario): floor(total*plus/100 + total) (ou base se plus==1).
6. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
7. `blazesbot/core/memory.py:1453` `Memory.vida_pct` (intermediario): hp()/max_hp() em %, None se hp None ou max_hp falsy; le a memoria de novo (nao usa o snapshot).
8. `blazesbot/core/memory.py:2737` `Memory.critical_ok` (consumidor): Exige hp, position e max_hp nao-None; usado como porteiro em supervisor.py:966/1380/1528/1749.., navegacao.py:2312/2343, combate.py:1131, pcp/fada.py:215, web_posicao_fixa.py:57, main.py:420.

*Decisões que dependem dele:* Entra no denominador de toda % de vida. Se a leitura falhar, max_hp() inteiro devolve None (972-978): critical_ok False, vida_pct None, hp_pct do snapshot 0.0 com bool(max_hp) falso -> curas por % ficam inertes naquele tick.

##### No FaustoBot

**`PlayerBuffHp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:37` `GameOffsets.PlayerBuffHp` (definicao): const int PlayerBuffHp = 0xE0 (int).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:102` `PlayerReader.MaxHp` (leitor): Process.ReadInt32(obj + PlayerBuffHp).
5. `src/MFXBot.Core/Memory/EntityListReader.cs:130` `EntityListReader.HpPercent` (leitor): buffHp = ReadInt32(entity + PlayerBuffHp) ?? 0.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:96` `PlayerReader.MaxHp` (intermediario): obj+BaseHp (101) + obj+BuffHp (102) + ushort PercentHp (103); (int)(percent/100f*(baseHp+buffHp)) (105-106); null se qualquer leitura falhar.
7. `src/MFXBot.Core/Memory/PlayerReader.cs:111` `PlayerReader.HpPercent` (intermediario): hp*100/max se max > 0; null caso contrario.
8. `src/MFXBot.App/UiBridge.cs:629` `UiBridge.SendStatus` (consumidor): player.MaxHp ?? 0 => StatusInfo.HpMax (HomeView.cs:198 _hp.Set(m.Hp, m.HpMax)).
9. `src/MFXBot.Core/Memory/EntityListReader.cs:126` `EntityListReader.HpPercent` (consumidor): Mesma conta para qualquer entidade (129-133); alimenta EntityInfo.HpPercent, TargetInfo.HpPercent (TargetReader.cs:27) e filtros de mob vivo/morto.
10. `src/MFXBot.Core/Bot/CombatBot.cs:702` `CombatBot.UseBattlePotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 702); primeira: `foreach (var (name, percent) in new[] { ("Hp Battle Potion", player.HpPercent), ("Mp Battle Potion", player.MpPercent) })`
11. `src/MFXBot.Core/Bot/CombatBot.cs:725` `CombatBot.UseNormalPotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 725,751,761,768); primeira: `bool needHp = Need("Hp Potion", player.HpPercent, force);`
12. `src/MFXBot.Core/Bot/Fairy.cs:138` `Fairy.Busy` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 138); primeira: `if (f.UseSelfHeal && player.HpPercent < f.SelfHealAt)`
13. `src/MFXBot.Core/Bot/Fairy.cs:156` `Fairy.SelfHeal` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 156,160); primeira: `if (!f.UseSelfHeal || !Keyboard.IsSet(f.SkillKey(1)) || client.Player.HpPercent is not { } hp || hp >= f.SelfHealAt)`
14. `src/MFXBot.Core/Bot/FarmErrands.cs:89` `FarmErrands.Sell` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 89); primeira: `if (script().IsEnabled("Potion") && (client.Player.HpPercent < 70 || client.Player.MpPercent < 70))`
15. `src/MFXBot.Core/Caves/BcBot.cs:696` `BcBot.AttackRound` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 696,700,703); primeira: `if (p.HpPercent is { } hp && hp <= _cfg.UseBpHp)`
16. `src/MFXBot.Core/Caves/BcBot.cs:793` `BcBot.Rest` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 793); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
17. `src/MFXBot.Core/Caves/BcBot.cs:869` `BcBot.Hp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 869); primeira: `private int Hp() => client.Player.HpPercent ?? 100;`
18. `src/MFXBot.Core/Caves/CaveKit.cs:159` `CaveKit.Hp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 159); primeira: `public int Hp() => client.Player.HpPercent ?? 100;`
19. `src/MFXBot.Core/Caves/CaveKit.cs:351` `CaveKit.Rest` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 351); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
20. `src/MFXBot.Core/Caves/CwcBot.cs:1082` `CwcBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 1082); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`
21. `src/MFXBot.Core/Caves/DrLureBot.cs:162` `DrLureBot.BattlePotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 162); primeira: `bool hp = Below("Hp Battle Potion", client.Player.HpPercent);`
22. `src/MFXBot.Core/Caves/HhBot.cs:486` `HhBot.AttackRound` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 486,490,493); primeira: `if (p.HpPercent is { } hp && hp <= _h.UseBpHp)`
23. `src/MFXBot.Core/Caves/HollowBot.cs:670` `HollowBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 670); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`

*Decisões que dependem dele:* Soma-se ao HP base. Mesma degradacao do PlayerBaseHp: personagem null => HpPercent null; entidade 0 => max pode ficar so com base; se tudo 0, HpPercent 0 (morta).

<a id="jog-13"></a>
#### jog-13 · OFF_HP_PLUS = PlayerPercentHp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_HP_PLUS | [0x0114514C]+0xE4 | +0xE4 | jogador (byte) / entidade (uint16 em lista_de_entidades) | byte (jogador) / uint16 (lista_de_entidades) | não | **vivo**: vivo. Inventario confere. Formulas diferem: jogador = total*(1+plus/100) (plus==1 -> so base); lista_de_entidades.py:82 = (uint16/100)*(base+buff). |
| FaustoBot | PlayerPercentHp | 0x0114514C -> [ptr]+0xE4 (objeto do personagem = *(uint*)0x0114514C) | +0xE4 | jogador e entidade | uint16 | não | **vivo**: vivo (11/10/2026) |

**Significado**

- BlazesBot (`OFF_HP_PLUS`): Bonus percentual do HP maximo (byte; >=100 subtrai 100; ==1 devolve so a base).
- FaustoBot (`PlayerPercentHp`): ushort: multiplicador de HP em % (100 sem bonus; ex. 184 no BC).

##### No BlazesBot

**`OFF_HP_PLUS`**

1. `blazesbot/core/memory.py:58` `OFF_HP_PLUS` (definicao): 0xE4.
2. `blazesbot/core/memory.py:971` `Memory.max_hp` (leitor): plus_addr; plus = read_byte (976); >=100 subtrai 100 (979); ==1 devolve base (982).
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_HP_PLUS]): le o uint em PLAYER_BASE e soma +0xE4; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/lista_de_entidades.py:82` `lista_de_entidades.ler` (leitor): maximo = int(uint16(+0xE4)/100*(base+buff)) -> hp_pct da Entidade.
6. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
7. `blazesbot/core/memory.py:1453` `Memory.vida_pct` (intermediario): hp()/max_hp() em %, None se hp None ou max_hp falsy; le a memoria de novo (nao usa o snapshot).
8. `blazesbot/core/memory.py:2737` `Memory.critical_ok` (consumidor): Exige hp, position e max_hp nao-None; usado como porteiro em supervisor.py:966/1380/1528/1749.., navegacao.py:2312/2343, combate.py:1131, pcp/fada.py:215, web_posicao_fixa.py:57, main.py:420.
9. `blazesbot/core/censo_de_mobs.py:71` `censo_de_mobs.observar` (consumidor): Filtra mobs com e.hp_pct == 100 (usa o maximo calculado aqui).

*Decisões que dependem dele:* Define quanto vale 100% de HP do jogador. Falha: max_hp None (mesmos efeitos do item OFF_HP_BUFF). No lado da lista de entidades, maximo<=0 vira hp_pct None e o censo de mobs ignora a entidade (hp_pct==100 falso).

##### No FaustoBot

**`PlayerPercentHp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:39` `GameOffsets.PlayerPercentHp` (definicao): const int PlayerPercentHp = 0xE4 (ushort, 100 sem bonus; ex. 184 no BC).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:103` `PlayerReader.MaxHp` (leitor): ReadBytes(obj + PlayerPercentHp, 2) -> ushort (105).
5. `src/MFXBot.Core/Memory/EntityListReader.cs:131` `EntityListReader.HpPercent` (leitor): pct = ReadBytes(...) ? ToUInt16 : 100 (default 100 se falhar).
6. `src/MFXBot.Core/Memory/PlayerReader.cs:96` `PlayerReader.MaxHp` (intermediario): obj+BaseHp (101) + obj+BuffHp (102) + ushort PercentHp (103); (int)(percent/100f*(baseHp+buffHp)) (105-106); null se qualquer leitura falhar.
7. `src/MFXBot.Core/Memory/PlayerReader.cs:111` `PlayerReader.HpPercent` (intermediario): hp*100/max se max > 0; null caso contrario.
8. `src/MFXBot.App/UiBridge.cs:629` `UiBridge.SendStatus` (consumidor): player.MaxHp ?? 0 => StatusInfo.HpMax (HomeView.cs:198 _hp.Set(m.Hp, m.HpMax)).
9. `src/MFXBot.Core/Memory/EntityListReader.cs:126` `EntityListReader.HpPercent` (consumidor): Mesma conta para qualquer entidade (129-133); alimenta EntityInfo.HpPercent, TargetInfo.HpPercent (TargetReader.cs:27) e filtros de mob vivo/morto.
10. `src/MFXBot.Core/Bot/CombatBot.cs:702` `CombatBot.UseBattlePotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 702); primeira: `foreach (var (name, percent) in new[] { ("Hp Battle Potion", player.HpPercent), ("Mp Battle Potion", player.MpPercent) })`
11. `src/MFXBot.Core/Bot/CombatBot.cs:725` `CombatBot.UseNormalPotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 725,751,761,768); primeira: `bool needHp = Need("Hp Potion", player.HpPercent, force);`
12. `src/MFXBot.Core/Bot/Fairy.cs:138` `Fairy.Busy` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 138); primeira: `if (f.UseSelfHeal && player.HpPercent < f.SelfHealAt)`
13. `src/MFXBot.Core/Bot/Fairy.cs:156` `Fairy.SelfHeal` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 156,160); primeira: `if (!f.UseSelfHeal || !Keyboard.IsSet(f.SkillKey(1)) || client.Player.HpPercent is not { } hp || hp >= f.SelfHealAt)`
14. `src/MFXBot.Core/Bot/FarmErrands.cs:89` `FarmErrands.Sell` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 89); primeira: `if (script().IsEnabled("Potion") && (client.Player.HpPercent < 70 || client.Player.MpPercent < 70))`
15. `src/MFXBot.Core/Caves/BcBot.cs:696` `BcBot.AttackRound` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 696,700,703); primeira: `if (p.HpPercent is { } hp && hp <= _cfg.UseBpHp)`
16. `src/MFXBot.Core/Caves/BcBot.cs:793` `BcBot.Rest` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 793); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
17. `src/MFXBot.Core/Caves/BcBot.cs:869` `BcBot.Hp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 869); primeira: `private int Hp() => client.Player.HpPercent ?? 100;`
18. `src/MFXBot.Core/Caves/CaveKit.cs:159` `CaveKit.Hp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 159); primeira: `public int Hp() => client.Player.HpPercent ?? 100;`
19. `src/MFXBot.Core/Caves/CaveKit.cs:351` `CaveKit.Rest` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 351); primeira: `if (p.HpPercent is not { } hp0 || p.Hp is 0)`
20. `src/MFXBot.Core/Caves/CwcBot.cs:1082` `CwcBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 1082); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`
21. `src/MFXBot.Core/Caves/DrLureBot.cs:162` `DrLureBot.BattlePotions` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 162); primeira: `bool hp = Below("Hp Battle Potion", client.Player.HpPercent);`
22. `src/MFXBot.Core/Caves/HhBot.cs:486` `HhBot.AttackRound` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 486,490,493); primeira: `if (p.HpPercent is { } hp && hp <= _h.UseBpHp)`
23. `src/MFXBot.Core/Caves/HollowBot.cs:670` `HollowBot.CheckTeamHp` (consumidor): Usa Player.HpPercent (HpPercent do personagem (dependente do HP maximo): linhas 670); primeira: `while ((hp = c.Player.HpPercent ?? 100) < safe)`

*Decisões que dependem dele:* Multiplicador do HP maximo. Personagem: leitura nula => MaxHp null. Entidade: falha cai no default 100 (EntityListReader.cs:131), entao o HP% de monstro continua correto; se vier 0 o max e 0 e HpPercent=0 (entidade 'morta').

<a id="jog-14"></a>
#### jog-14 · OFF_CLASSE = PlayerClass

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_CLASSE | [0x0114514C]+0xF4 (jogador); entidade+0xF4 | +0xF4 | jogador e entidade | int32 | não | **ver texto**: Divergencia: o inventario diz 'working tree, nao commitado'; no disco atual ja esta commitado (git log: 83d7421 'feat(core): le a classe e se o personagem esta andando'; git status sem memory.py modificado). Sem chamador de Memory.classe(). Nota: CHAIN_LOCATION tambem passa por +0xF4, de outro objeto (core/lugares.py:25). |
| FaustoBot | PlayerClass | 0x0114514C -> [ptr]+0xF4 (objeto do personagem = *(uint*)0x0114514C) | +0xF4 | jogador e entidade | int32 | não | **vivo**: vivo (15/10/2026) |

**Significado**

- BlazesBot (`OFF_CLASSE`): Classe do personagem: Fairy 2, Assassin 3, Wizard 4, Tamer 6, Monk 7 (CLASSE_*, `core/identidade.py`, desde 24/11/2026).
- FaustoBot (`PlayerClass`): int: classe na numeracao do RaaskiBot: 2 Fairy, 3 Assassin, 4 Wizard, 6 Tamer, 7 Monk (1 e 5 fora da tabela FUN_0041f748). +0x494 repete o valor. Achado 15/10/2026 com 11 contas de classe conhecida.

##### No BlazesBot

**`OFF_CLASSE`**

1. `blazesbot/core/memory.py:63` `OFF_CLASSE` (definicao): 0xF4.
2. `blazesbot/core/identidade.py` `CLASSE_FAIRY..CLASSE_MONK` e `NOMES_DAS_CLASSES` (definicao): 2,3,4,6,7 e o nome de cada uma; sairam de `core/memory.py` em 24/11/2026 (o `web_app` importa a identidade e nao pode carregar a memoria).
3. `blazesbot/core/memory.py:1088` `Memory.classe` (leitor): read_int(_player_field(OFF_CLASSE) or 0); None se nao leu.
4. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_CLASSE]): le o uint em PLAYER_BASE e soma +0xF4; None se o elo for nulo ou < 0x10000.
5. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
6. `blazesbot/core/lista_de_entidades.py:88` `lista_de_entidades.ler` (leitor): int32 literal +0xF4 -> Entidade.classe (campo declarado na l.45).
7. `blazesbot/core/lista_de_entidades.py:45` `Entidade.classe` (consumidor): Campo do dataclass; nenhum consumidor le .classe (censo_de_mobs usa mob/x/y/hp_pct/id/nome/eu).

*Decisões que dependem dele:* `bot/chegada_ao_mundo.anotar_a_identidade` grava a classe em `Account.classe` a cada chegada ao mundo, e o painel da conta mostra o nome (24/11/2026); o Hollow (`bot/luta_de_cave.py`) decide fada, mana e Break Point por ela. So mostra no BC/HH/APP: quem cura e a opcao `fada`. Falha: classe() None (nao grava, fica a anterior).

##### No FaustoBot

**`PlayerClass`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:44` `GameOffsets.PlayerClass` (definicao): const int PlayerClass = 0xF4 (int; achado 15/10/2026; +0x494 repete).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:76` `PlayerReader.Class` (leitor): Class => ReadInt(PlayerClass).
6. `src/MFXBot.Core/Memory/EntityListReader.cs:93` `EntityListReader.Read` (leitor): process.ReadInt32(entity + PlayerClass) ?? 0 => EntityInfo.Class (sem consumidor de decisao: grep por .Class de entidade nao acha uso).
7. `src/MFXBot.Core/Memory/PlayerReader.cs:79` `PlayerReader.ClassName` (intermediario): switch: 2 Fairy, 3 Assassin, 4 Wizard, 6 Tamer, 7 Monk, outro 'classe N', null => null (79-88).
8. `src/MFXBot.Core/Caves/CaveKit.cs:163` `CaveKit.NoMana + constantes` (intermediario): NoMana(cls) => cls is 3 or 7 (Assassin/Monk); constantes FairyClass=2, AssassinClass=3, WizardClass=4, TamerClass=6, MonkClass=7 na linha 43 (a linha 42 e so comentario).
9. `src/MFXBot.App/UiBridge.cs:637` `UiBridge.SendStatus -> StatusInfo.Class -> MainWindow.StatusChanged -> Panel.SetClass` (consumidor): player.ClassName vai a StatusInfo; MainWindow.cs:265-266 chama p.SetClass(status.Class); Panels.cs:41-53 guarda Class e ClassIs() mostra/esconde opcoes por classe (Caves.cs:85-87, 237-239, 284, 342).
10. `src/MFXBot.Core/Bot/CombatBot.cs:353` `CombatBot.SkipForPassive` (consumidor): Usa Player.Class (Class do personagem: linhas 353,362); primeira: `if (client.Player.Class == AssassinClass && client.Player.SinPassiveSpend is { } spend)`
11. `src/MFXBot.Core/Caves/BcBot.cs:681` `BcBot.AttackRound` (consumidor): Usa Player.Class (Class do personagem: linhas 681,683,686,700); primeira: `bool noMana = NoMana(p.Class);`
12. `src/MFXBot.Core/Caves/BcBot.cs:791` `BcBot.Rest` (consumidor): Usa Player.Class (Class do personagem: linhas 791); primeira: `int? cls = p.Class;`
13. `src/MFXBot.Core/Caves/CaveKit.cs:165` `CaveKit.IsFairy` (consumidor): Usa Player.Class (Class do personagem: linhas 165); primeira: `public bool IsFairy => client.Player.Class == FairyClass;`
14. `src/MFXBot.Core/Caves/CaveKit.cs:205` `CaveKit.AttackRound` (consumidor): Usa Player.Class (Class do personagem: linhas 205,207,212); primeira: `if (!isBoss || client.Player.Class == TamerClass)`
15. `src/MFXBot.Core/Caves/CaveKit.cs:349` `CaveKit.Rest` (consumidor): Usa Player.Class (Class do personagem: linhas 349); primeira: `int? cls = p.Class;`
16. `src/MFXBot.Core/Caves/CwcBot.cs:653` `CwcBot.RestFull` (consumidor): Usa Player.Class (Class do personagem: linhas 653); primeira: `bool noMana = CaveKit.NoMana(client.Player.Class);`
17. `src/MFXBot.Core/Caves/CwcBot.cs:788` `CwcBot.KillGuardian` (consumidor): Usa Player.Class (Class do personagem: linhas 788); primeira: `if (!CaveKit.NoMana(client.Player.Class) && _kit.Mp() <= _c.UseBpMana)`
18. `src/MFXBot.Core/Caves/CwcBot.cs:969` `CwcBot.Fight` (consumidor): Usa Player.Class (Class do personagem: linhas 969); primeira: `if (!CaveKit.NoMana(client.Player.Class) && _kit.Mp() <= _c.UseBpMana)`
19. `src/MFXBot.Core/Caves/HhBot.cs:473` `HhBot.AttackRound` (consumidor): Usa Player.Class (Class do personagem: linhas 473,474,476,490); primeira: `bool noMana = CaveKit.NoMana(p.Class);`
20. `src/MFXBot.Core/Caves/HollowBot.cs:559` `HollowBot.KillBoss` (consumidor): Usa Player.Class (Class do personagem: linhas 559); primeira: `if (!CaveKit.NoMana(client.Player.Class) && _kit.Mp() <= _h.UseBpMana)`
21. `src/MFXBot.Core/Caves/PcpBot.cs:475` `PcpBot.PcpAttack` (consumidor): Usa Player.Class (Class do personagem: linhas 475,479,481); primeira: `int range = client.Player.Class is 3 or 7 ? 10 : 20;`
22. `src/MFXBot.Core/Caves/PcpBot.cs:1042` `PcpBot.KillNamedTarget` (consumidor): Usa Player.Class (Class do personagem: linhas 1042); primeira: `int range = reach ?? (client.Player.Class is 3 or 7 ? 10 : 20);`
23. `src/MFXBot.Core/Caves/PcpBot.cs:1126` `PcpBot.BattlePotions` (consumidor): Usa Player.Class (Class do personagem: linhas 1126); primeira: `if (!CaveKit.NoMana(client.Player.Class) && _kit.Mp() <= _p.UseBpMana)`

*Decisões que dependem dele:* Escolhe a rotina de combate por classe: Monk(7) usa Break Point, Assassin(3) usa a passiva (SkipForPassive CombatBot.cs:353-368; AttackRound BcBot/HhBot/CaveKit), Fairy(2) se cura/cura o time, Assassin e Monk ignoram mana (NoMana), Wizard(4) usa Super Skill no Rest (BcBot.cs:816). Leitura nula => Class null: NoMana(null) = false (assume que usa mana), Class == 7/3/2 falham => cai na rotina generica (attack1..3 + AOE) sem passiva/cura de fada; UI: ClassName null => ClassIs devolve true para tudo (mostra todas as opcoes, Panels.cs:53). Valor fora da tabela vira 'classe N' e tambem cai no generico.

<a id="jog-15"></a>
#### jog-15 · OFF_BATTLE = PlayerBattleStatus

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_BATTLE | [0x0114514C]+0x854 | +0x854 | jogador | byte (bool) | não | **vivo**: vivo, tri-estado (True/False/None). Inventario confere (routine.py:1466, combate.py:1617/3897/3971, sonda_da_entrada.py:48). calibracao.py:132 so guarda a tolerancia (0.01) da prova 'flag_combate'. |
| FaustoBot | PlayerBattleStatus | 0x0114514C -> [ptr]+0x854 (objeto do personagem = *(uint*)0x0114514C) | +0x854 | jogador | byte | não | **vivo**: vivo (12/10/2026, gravando Tsuki65) |

**Significado**

- BlazesBot (`OFF_BATTLE`): Flag de combate. Hoje decide o fluxo da BC/HH/PCP (inicio/fim das fases de combate).
- FaustoBot (`PlayerBattleStatus`): byte: 1 = em combate. Vai a 1 ao atacar e volta a 0 ~20 s apos o ultimo golpe.

##### No BlazesBot

**`OFF_BATTLE`**

1. `blazesbot/core/memory.py:69` `OFF_BATTLE` (definicao): 0x854.
2. `blazesbot/core/memory.py:1152` `Memory.in_battle` (leitor): read_byte; None se nao leu, bool(valor) senao.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_BATTLE]): le o uint em PLAYER_BASE e soma +0x854; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/bot/combate.py:1617` `CombatEngine._ler_flag_de_combate` (intermediario): return ctx.memory.in_battle(); laco de combate le ~10x/s e decide inicio/fim das fases.
6. `blazesbot/bot/bc/routine.py:1466` `bc/routine` (consumidor): in_battle() is not True -> exige montaria no trecho; em batalha vai a pe.
7. `blazesbot/bot/combate.py:3897` `combate.py` (consumidor): Comida do pet: so True barra (3971 idem).
8. `blazesbot/bot/hh/routine.py:1015` `hh/routine` (consumidor): is not True -> ignora bloqueio; 1076/1243 'em batalha e a pe'; 1643 nao cura em batalha.
9. `blazesbot/bot/hh/cura_entre_bosses.py:121` `hh/cura_entre_bosses` (consumidor): is True -> interrompe a cura (COMBATE); 141.
10. `blazesbot/core/loot_do_boss.py:95` `core/loot_do_boss` (consumidor): in_battle() True -> ainda nao pode catar.
11. `blazesbot/bot/pcp/coleira.py:91` `pcp/coleira` (consumidor): is not False (None tambem barra) -> coleira nao recolhe.
12. `blazesbot/bot/navegacao.py:2359` `navegacao` (consumidor): if in_battle() and not permitir_em_batalha: nao desmonta (None conta como falso); 1587, 2104.
13. `blazesbot/bot/retorno_ao_spot.py:55` `retorno_ao_spot` (consumidor): memoria.in_battle() truthy impede apertar a montaria (None = segue).
14. `blazesbot/bot/espiral_de_dialogo.py:92` `espiral_de_dialogo` (consumidor): is not True -> tenta garantir montaria.
15. `blazesbot/core/trilha.py:121` `trilha` (consumidor): Grava transicoes da flag (diagnostico).
16. `blazesbot/core/censo_de_mobs.py:74` `censo_de_mobs` (consumidor): bool(in_battle()) -> marca celula 'andada em combate'.
17. `blazesbot/bot/fada_montagem.py:259` `fada_montagem/pcp reviver` (consumidor): em_batalha para a Fada (fada.py:335, 491, 677); pcp/reviver.py:83.
18. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Flag que manda no fluxo de combate. Contrato tri-estado: None NAO vira 'luta acabou'; so `is True` barra acoes (comida do pet, cura, catar) e `is not True` libera; excecoes onde None conta como falso: navegacao.py:2359, retorno_ao_spot.py:55, censo_de_mobs.py:74 (nao bloqueiam). pcp/coleira trata None como 'em batalha' (nao anda).

##### No FaustoBot

**`PlayerBattleStatus`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:48` `GameOffsets.PlayerBattleStatus` (definicao): const int PlayerBattleStatus = 0x854 (byte; 1 = em combate; volta a 0 ~20 s apos o ultimo golpe).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:122` `PlayerReader.InBattle` (leitor): ReadByte(obj + PlayerBattleStatus) is {} b ? b != 0 : null (123).
5. `src/MFXBot.Core/Bot/CombatBot.cs:515` `CombatBot.SitWhileIdle` (consumidor): Usa Player.InBattle (InBattle: linhas 515); primeira: `if (moving || player.InBattle == true || player.IsSitting != false || player.Hp is null or 0)`
6. `src/MFXBot.Core/Bot/CombatBot.cs:646` `CombatBot.Mount` (consumidor): Usa Player.InBattle (InBattle: linhas 646,651); primeira: `if (MountKey is not { } key || client.Player.InBattle == true)`
7. `src/MFXBot.Core/Bot/CombatBot.cs:739` `CombatBot.UseNormalPotions` (consumidor): Usa Player.InBattle (InBattle: linhas 739,763); primeira: `while (client.Player.InBattle == true)`
8. `src/MFXBot.Core/Bot/CombatBot.cs:889` `CombatBot.AssassinLure` (consumidor): Usa Player.InBattle (InBattle: linhas 889); primeira: `while (client.Player.InBattle == true && client.Player.Hp is > 0)`
9. `src/MFXBot.Core/Bot/Fairy.cs:125` `Fairy.Step` (consumidor): Usa Player.InBattle (InBattle: linhas 125); primeira: `if (f.ReviveTeamConstantly && client.Player.InBattle != true && Keyboard.IsSet(f.SkillKey(3)))`
10. `src/MFXBot.Core/Bot/Fairy.cs:143` `Fairy.Busy` (consumidor): Usa Player.InBattle (InBattle: linhas 143); primeira: `return player.InBattle != true && Keyboard.IsSet(f.SkillKey(3)) && (f.UseTeamHeal || f.ReviveTeamConstantly)`
11. `src/MFXBot.Core/Bot/Fairy.cs:188` `Fairy.TeamHeal` (consumidor): Usa Player.InBattle (InBattle: linhas 188); primeira: `if (m.IsDead && client.Player.InBattle != true && Keyboard.IsSet(f.SkillKey(3)))`
12. `src/MFXBot.Core/Bot/Fairy.cs:265` `Fairy.ReviveConstantly` (consumidor): Usa Player.InBattle (InBattle: linhas 265); primeira: `if (client.Player.Hp is null or 0 || client.Player.InBattle == true)`
13. `src/MFXBot.Core/Bot/FarmErrands.cs:207` `FarmErrands.BagItems` (consumidor): Usa Player.InBattle (InBattle: linhas 207); primeira: `if (DateTime.Now - _bagCheck < TimeSpan.FromMinutes(1) || client.Player.InBattle == true)`
14. `src/MFXBot.Core/Bot/FarmErrands.cs:223` `FarmErrands.MountFighting` (consumidor): Usa Player.InBattle (InBattle: linhas 223); primeira: `while (client.Player.InBattle == true && client.Player.Hp is > 0)`
15. `src/MFXBot.Core/Bot/FarmErrands.cs:235` `FarmErrands.ReturnCharm` (consumidor): Usa Player.InBattle (InBattle: linhas 235); primeira: `while (client.Player.InBattle == true && client.Player.Hp is > 0)`
16. `src/MFXBot.Core/Bot/PetCare.cs:58` `PetCare.Feed` (consumidor): Usa Player.InBattle (InBattle: linhas 58); primeira: `if (client.Player.InBattle == true)`
17. `src/MFXBot.Core/Caves/BcBot.cs:344` `BcBot.Yaksha` (consumidor): Usa Player.InBattle (InBattle: linhas 344); primeira: `if (client.Player.InBattle == true)`
18. `src/MFXBot.Core/Caves/BcBot.cs:370` `BcBot.ClearWhenStuck` (consumidor): Usa Player.InBattle (InBattle: linhas 370); primeira: `if (client.Player.InBattle != true)`
19. `src/MFXBot.Core/Caves/BcBot.cs:422` `BcBot.NearbyClear` (consumidor): Usa Player.InBattle (InBattle: linhas 422,433); primeira: `if (near is null && waitInBattle && client.Player.InBattle == true && waiting.Elapsed >= TimeSpan.FromSeconds(3))`
20. `src/MFXBot.Core/Caves/BcBot.cs:518` `BcBot.Cemetery` (consumidor): Usa Player.InBattle (InBattle: linhas 518,520,568); primeira: `if (client.Player.InBattle != true)`
21. `src/MFXBot.Core/Caves/BcBot.cs:724` `BcBot.Clear` (consumidor): Usa Player.InBattle (InBattle: linhas 724); primeira: `while (client.Player.InBattle == true)`
22. `src/MFXBot.Core/Caves/BcBot.cs:741` `BcBot.WaitLeaveBattle` (consumidor): Usa Player.InBattle (InBattle: linhas 741); primeira: `while (client.Player.InBattle == true)`
23. `src/MFXBot.Core/Caves/BcBot.cs:804` `BcBot.Rest` (consumidor): Usa Player.InBattle (InBattle: linhas 804,829,834); primeira: `if (client.Player.InBattle != true)`
24. `src/MFXBot.Core/Caves/BcBot.cs:949` `BcBot.Mount` (consumidor): Usa Player.InBattle (InBattle: linhas 949,959,965); primeira: `while (client.Player.InBattle == true)`
25. `src/MFXBot.Core/Caves/BcBot.cs:1127` `BcBot.BcPetFood` (consumidor): Usa Player.InBattle (InBattle: linhas 1127,1131); primeira: `if (client.Player.InBattle == true)`
26. `src/MFXBot.Core/Caves/CaveKit.cs:231` `CaveKit.Clear` (consumidor): Usa Player.InBattle (InBattle: linhas 231); primeira: `while (client.Player.InBattle == true)`
27. `src/MFXBot.Core/Caves/CaveKit.cs:314` `CaveKit.WaitLeaveBattle` (consumidor): Usa Player.InBattle (InBattle: linhas 314); primeira: `while (client.Player.InBattle == true)`
28. `src/MFXBot.Core/Caves/CaveKit.cs:361` `CaveKit.Rest` (consumidor): Usa Player.InBattle (InBattle: linhas 361,390,395); primeira: `if (client.Player.InBattle != true)`
29. `src/MFXBot.Core/Caves/CaveKit.cs:429` `CaveKit.Mount` (consumidor): Usa Player.InBattle (InBattle: linhas 429,439,445); primeira: `while (client.Player.InBattle == true)`
30. `src/MFXBot.Core/Caves/CwcBot.cs:636` `CwcBot.WaitSitting` (consumidor): Usa Player.InBattle (InBattle: linhas 636); primeira: `if (client.Player.InBattle != true && client.Player.IsSitting == false)`
31. `src/MFXBot.Core/Caves/CwcBot.cs:664` `CwcBot.RestFull` (consumidor): Usa Player.InBattle (InBattle: linhas 664); primeira: `if (client.Player.InBattle == true)`
32. `src/MFXBot.Core/Caves/CwcBot.cs:890` `CwcBot.KillBoss` (consumidor): Usa Player.InBattle (InBattle: linhas 890); primeira: `while (client.Player.InBattle == true)`
33. `src/MFXBot.Core/Caves/HhBot.cs:313` `HhBot.DoLeg` (consumidor): Usa Player.InBattle (InBattle: linhas 313,319); primeira: `if (client.Player.InBattle != true)`
34. `src/MFXBot.Core/Caves/HhBot.cs:359` `HhBot.WalkLeg` (consumidor): Usa Player.InBattle (InBattle: linhas 359); primeira: `if (client.Player.InBattle != true)`
35. `src/MFXBot.Core/Caves/HhBot.cs:374` `HhBot.WaitBattle` (consumidor): Usa Player.InBattle (InBattle: linhas 374,378); primeira: `if (client.Player.InBattle == true)`
36. `src/MFXBot.Core/Caves/HhBot.cs:389` `HhBot.KillPoint` (consumidor): Usa Player.InBattle (InBattle: linhas 389); primeira: `while (client.Player.InBattle == true && SearchAny())`
37. `src/MFXBot.Core/Caves/HhBot.cs:405` `HhBot.SearchAny` (consumidor): Usa Player.InBattle (InBattle: linhas 405); primeira: `if (client.Player.InBattle != true)`
38. `src/MFXBot.Core/Caves/HhBot.cs:451` `HhBot.Clear` (consumidor): Usa Player.InBattle (InBattle: linhas 451); primeira: `while (client.Player.InBattle == true)`
39. `src/MFXBot.Core/Caves/HhBot.cs:677` `HhBot.Leave` (consumidor): Usa Player.InBattle (InBattle: linhas 677); primeira: `if (client.Player.InBattle != true)`
40. `src/MFXBot.Core/Caves/HollowBot.cs:422` `HollowBot.Cave` (consumidor): Usa Player.InBattle (InBattle: linhas 422); primeira: `if (client.Player.InBattle != true)`
41. `src/MFXBot.Core/Caves/HollowBot.cs:538` `HollowBot.TeamInBattle` (consumidor): Usa Player.InBattle (InBattle: linhas 538,540); primeira: `client.Player.InBattle == true || _team.Others()`
42. `src/MFXBot.Core/Caves/HollowBot.cs:565` `HollowBot.KillBoss` (consumidor): Usa Player.InBattle (InBattle: linhas 565); primeira: `while (client.Player.InBattle == true)`
43. `src/MFXBot.Core/Caves/NpcTalker.cs:97` `NpcTalker.Open` (consumidor): Usa Player.InBattle (InBattle: linhas 97); primeira: `Log.Warn($"[{client.Name}] {action.Npc}: o diálogo não abriu{(client.Player.InBattle == true ? " (em combate)" : "")}; tentando de novo.");`
44. `src/MFXBot.Core/Caves/PcpBot.cs:433` `PcpBot.WaitTick` (consumidor): Usa Player.InBattle (InBattle: linhas 433,434); primeira: `bool teamFighting = _team.Others().Any(n => TeamCoordinator.ClientOf(n)?.Player.InBattle == true);`
45. `src/MFXBot.Core/Caves/PcpBot.cs:485` `PcpBot.PcpAttack` (consumidor): Usa Player.InBattle (InBattle: linhas 485,492); primeira: `if (client.Player.InBattle == true && t?.Name.Equals("Ye Chun", StringComparison.OrdinalIgnoreCase) != true)`
46. `src/MFXBot.Core/Caves/PcpBot.cs:734` `PcpBot.KillPhaseAt` (consumidor): Usa Player.InBattle (InBattle: linhas 734); primeira: `bool periodic = DateTime.Now - lastSearch >= TimeSpan.FromSeconds(3) && client.Player.InBattle != true;`
47. `src/MFXBot.Core/Caves/PcpBot.cs:953` `PcpBot.TeamInBattle` (consumidor): Usa Player.InBattle (InBattle: linhas 953); primeira: `client.Player.InBattle == true || _team.Others().Any(n => TeamCoordinator.ClientOf(n)?.Player.InBattle == true);`
48. `src/MFXBot.Core/Caves/PcpBot.cs:964` `PcpBot.WrapUpFight` (consumidor): Usa Player.InBattle (InBattle: linhas 964,968); primeira: `if (client.Player.InBattle != true || (_kit.IsFairy && _p.FairyHealOnly))`
49. `src/MFXBot.Core/Caves/PcpBot.cs:996` `PcpBot.ExitCave` (consumidor): Usa Player.InBattle (InBattle: linhas 996); primeira: `if (client.Player.InBattle != true)`
50. `src/MFXBot.Core/Caves/PcpBot.cs:433` `TeamCoordinator.ClientOf(n)?.Player.InBattle` (consumidor): InBattle de OUTROS clientes do time (PcpBot 433, 953, 957; HollowBot 538-540).

*Decisões que dependem dele:* Espera 'sair de combate' antes de montar/sentar/pocao/descanso/rota (CombatBot.Mount 646-651, UseNormalPotions 739, BcBot/CaveKit Rest, WaitLeaveBattle, Clear...). Padrao de uso 'InBattle == true' / '!= true': leitura nula e tratada como NAO em combate (os laços 'while (InBattle == true)' terminam, 'if (InBattle != true)' executa, p.ex. Sit()). Efeito de falha: bot pode sentar/montar/beber pocao em plena luta, nao trava. Atraso real do jogo de ~20 s apos o ultimo golpe esta embutido no valor.

<a id="jog-16"></a>
#### jog-16 · OFF_SIT (SIT_VALUE=200) = PlayerRegenPercent

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_SIT (SIT_VALUE=200) | [0x0114514C]+0x290 | +0x290 | jogador | byte (== 200) | não | **vivo**: vivo, tri-estado desde 26/08/2026. Inventario confere (context.py:399, combate.py:3337/4002). SIT_VALUE definido em memory.py:725 (nao junto dos OFF_*). |
| FaustoBot | PlayerRegenPercent | 0x0114514C -> [ptr]+0x290 (objeto do personagem = *(uint*)0x0114514C) | +0x290 | jogador | int16 | não | **vivo**: vivo (03/11/2026, sonda sitwatch) |

**Significado**

- BlazesBot (`OFF_SIT (SIT_VALUE=200)`): Estado sentado: byte == SIT_VALUE (200).
- FaustoBot (`PlayerRegenPercent`): short com sinal: regeneracao em %. Sentar soma 100 (FausTOP 100->200, ASSchineer 0->100, IceFeeIings -100->0). +0x630 repete.

##### No BlazesBot

**`OFF_SIT (SIT_VALUE=200)`**

1. `blazesbot/core/memory.py:74` `OFF_SIT` (definicao): 0x290.
2. `blazesbot/core/memory.py:725` `SIT_VALUE` (definicao): 200.
3. `blazesbot/core/memory.py:1193` `Memory.is_sitting` (leitor): read_byte == SIT_VALUE; None se campo/leitura falha.
4. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_SIT]): le o uint em PLAYER_BASE e soma +0x290; None se o elo for nulo ou < 0x10000.
5. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
6. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
7. `blazesbot/bot/combate.py:3337` `CombatEngine.sentar_para_recuperar` (consumidor): if is_sitting(): aperta a tecla de sentar (alterna) e espera 0.25s; None nao aperta.
8. `blazesbot/bot/combate.py:3728` `CombatEngine (pocao/descanso)` (consumidor): estado.sitting and k.sit / 3758 `k.sit and not estado.sitting` / 1773 topup antes do boss.
9. `blazesbot/bot/fada_montagem.py:260` `fada_montagem` (consumidor): esta_sentado -> Fada decide levantar/sentar.
10. `blazesbot/bot/pcp/reviver.py:84` `pcp/reviver` (consumidor): esta_sentado=ctx.memory.is_sitting.
11. `blazesbot/bot/app/cura.py:701` `app/cura (injetado por supervisor.py:2695/2909)` (consumidor): self._esta_sentado() em laco: prova de que a pocao saiu; ilegivel (None) nao vira 'acabaram as pocoes' (ramo `ilegivel`, 699); tambem 495, 625, 707, 744.
12. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Prova de pocao (APP) e decisao de apertar a tecla-interruptor de sentar. Falha: None e falso nos consumidores booleanos do BC (nao pressiona), mas o APP distingue 'ilegivel' de 'nao sentou'.

##### No FaustoBot

**`PlayerRegenPercent`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:53` `GameOffsets.PlayerRegenPercent` (definicao): const int PlayerRegenPercent = 0x290 (short com sinal; sentar soma 100; +0x630 repete).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:131` `PlayerReader.IsSitting` (leitor): ReadBytes(obj + PlayerRegenPercent, 2) -> short (135-137); null se falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:138` `PlayerReader.IsSitting (base por objeto)` (intermediario): Sob _regenLock: novo objeto reinicia _regenBase = regen (140-144); regen menor atualiza a base (145-146); sentado = regen >= _regenBase + 100 (147).
6. `src/MFXBot.Core/Bot/CombatBot.cs:515` `CombatBot.SitWhileIdle` (consumidor): Usa Player.IsSitting (IsSitting: linhas 515); primeira: `if (moving || player.InBattle == true || player.IsSitting != false || player.Hp is null or 0)`
7. `src/MFXBot.Core/Bot/CombatBot.cs:746` `CombatBot.UseNormalPotions` (consumidor): Usa Player.IsSitting (IsSitting: linhas 746); primeira: `if (!force && client.Player.IsSitting == false)`
8. `src/MFXBot.Core/Caves/BcBot.cs:803` `BcBot.Rest` (consumidor): Usa Player.IsSitting (IsSitting: linhas 803,834); primeira: `_ = client.Player.IsSitting;`
9. `src/MFXBot.Core/Caves/CaveKit.cs:360` `CaveKit.Rest` (consumidor): Usa Player.IsSitting (IsSitting: linhas 360,395); primeira: `_ = client.Player.IsSitting;`
10. `src/MFXBot.Core/Caves/CwcBot.cs:636` `CwcBot.WaitSitting` (consumidor): Usa Player.IsSitting (IsSitting: linhas 636); primeira: `if (client.Player.InBattle != true && client.Player.IsSitting == false)`
11. `src/MFXBot.Core/Caves/CwcBot.cs:674` `CwcBot.RestFull` (consumidor): Usa Player.IsSitting (IsSitting: linhas 674); primeira: `if (client.Player.IsSitting == false)`

*Decisões que dependem dele:* Decide se o personagem esta sentado sem alternar a tecla X: CombatBot.SitWhileIdle (515: 'IsSitting != false' sai, so senta se for false), UseNormalPotions (746), BcBot/CaveKit.Rest (834/395: Sit se IsSitting != true), CwcBot (636, 674). A base e o MENOR valor visto por objeto: se o primeiro valor lido ja for com o personagem sentado, a base fica alta e IsSitting dara false errado (daí o '_ = IsSitting' em pe, BcBot.cs:803 e CaveKit.cs:360, para fixar a base). Leitura nula => null: 'IsSitting != false' em SitWhileIdle impede o sentar; 'IsSitting != true' em Rest manda sentar (pode apertar X e levantar).

<a id="jog-17"></a>
#### jog-17 · OFF_MOUNT = PlayerMountId

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MOUNT | [0x0114514C]+0x8B0 | +0x8B0 | jogador | int32 (!=0 = montado) | não | **vivo**: vivo. Divergencia importante: is_mounted() NAO e tri-estado (memory.py:1227-1229 devolve False se o campo ou a leitura falha) e congelamento.py:218-220 testa `montado is None`, ramo inalcancavel. |
| FaustoBot | PlayerMountId | 0x0114514C -> [ptr]+0x8B0 (objeto do personagem = *(uint*)0x0114514C) | +0x8B0 | jogador | uint32 | não | **vivo**: vivo (verificado com Tsuki70) |

**Significado**

- BlazesBot (`OFF_MOUNT`): Montado.
- FaustoBot (`PlayerMountId`): uint: montaria ativa (id do item/modelo, ex. 0x009AC211); 0 = desmontado. So fica !=0 depois de terminar de invocar (~5 s).

##### No BlazesBot

**`OFF_MOUNT`**

1. `blazesbot/core/memory.py:75` `OFF_MOUNT` (definicao): 0x8B0.
2. `blazesbot/core/memory.py:1227` `Memory.is_mounted` (leitor): bool(read_int(addr)) ou False quando addr None; read_int None tambem vira False.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_MOUNT]): le o uint em PLAYER_BASE e soma +0x8B0; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
6. `blazesbot/bot/combate.py:1174` `combate.desmontar` (consumidor): not is_mounted() -> nada a desmontar; 1660, 4001.
7. `blazesbot/bot/bc/routine.py:637` `bc/routine` (consumidor): Se montado e precisa de pet: ensure_dismounted; 640 mantem montado; 1120.
8. `blazesbot/bot/hh/routine.py:1013` `hh/routine` (consumidor): Montado -> segue; 1076/1243 combinam com in_battle.
9. `blazesbot/bot/navegacao.py:2007` `navegacao` (consumidor): Ciclos de montar/desmontar (1127, 2207, 2320, 2330, 2345, 2378, 2291).
10. `blazesbot/bot/retorno_ao_spot.py:55` `retorno_ao_spot` (consumidor): Montado -> nao aperta montaria; laco 59 espera montar.
11. `blazesbot/core/pet.py:300` `core/pet` (consumidor): is_mounted() and not desmontar -> nao invoca o pet.
12. `blazesbot/bot/velocidade.py:123` `velocidade` (consumidor): not is_mounted() -> sem medicao de velocidade montada.
13. `blazesbot/bot/congelamento.py:218` `congelamento` (consumidor): montado is None -> return False (branch morto porque is_mounted nunca devolve None).
14. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Decide montar/desmontar e se invoca pet. Falha de leitura vira False ('a pe'): o bot pode apertar a tecla da montaria estando montado (alternancia) ou tentar desmontar sem necessidade; o guarda `is None` do congelamento nao protege.

##### No FaustoBot

**`PlayerMountId`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:55` `GameOffsets.PlayerMountId` (definicao): const int PlayerMountId = 0x8B0 (uint; id da montaria; 0 = desmontado).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:157` `PlayerReader.IsMounted` (leitor): ReadInt(PlayerMountId) is {} id ? id != 0 : null; so fica != 0 apos terminar de invocar (~5 s).
6. `src/MFXBot.Core/Bot/CombatBot.cs:578` `CombatBot.HandleDeath` (consumidor): Usa Player.IsMounted (IsMounted: linhas 578); primeira: `bool mounted = client.Player.IsMounted != true && Mount();`
7. `src/MFXBot.Core/Bot/CombatBot.cs:627` `CombatBot.GoBackOnStart` (consumidor): Usa Player.IsMounted (IsMounted: linhas 627); primeira: `bool mounted = client.Player.IsMounted != true && Mount();`
8. `src/MFXBot.Core/Bot/CombatBot.cs:651` `CombatBot.Mount` (consumidor): Usa Player.IsMounted (IsMounted: linhas 651,656); primeira: `for (int i = 0; i < 20 && client.Player.IsMounted != true && client.Player.InBattle != true; i++)`
9. `src/MFXBot.Core/Bot/CombatBot.cs:662` `CombatBot.Dismount` (consumidor): Usa Player.IsMounted (IsMounted: linhas 662,671,674); primeira: `if (client.Player.IsMounted != true)`
10. `src/MFXBot.Core/Bot/PetCare.cs:79` `PetCare.SummonAndFeed` (consumidor): Usa Player.IsMounted (IsMounted: linhas 79); primeira: `bool wasMounted = client.Player.IsMounted == true;`
11. `src/MFXBot.Core/Caves/BcBot.cs:947` `BcBot.Mount` (consumidor): Usa Player.IsMounted (IsMounted: linhas 947,948,959,965,972); primeira: `if (client.Player.IsMounted == true || client.Player.Hp is 0 || _cfg.Key("mount") is null)`
12. `src/MFXBot.Core/Caves/BcBot.cs:979` `BcBot.Dismount` (consumidor): Usa Player.IsMounted (IsMounted: linhas 979,980,984,987); primeira: `return client.Player.IsMounted != true;`
13. `src/MFXBot.Core/Caves/CaveKit.cs:427` `CaveKit.Mount` (consumidor): Usa Player.IsMounted (IsMounted: linhas 427,428,439,445,452); primeira: `if (client.Player.IsMounted == true || client.Player.Hp is 0 || Cfg.Key("mount") is null)`
14. `src/MFXBot.Core/Caves/CaveKit.cs:459` `CaveKit.Dismount` (consumidor): Usa Player.IsMounted (IsMounted: linhas 459,460,464,467); primeira: `return client.Player.IsMounted != true;`
15. `src/MFXBot.Core/Caves/HhBot.cs:271` `HhBot.PetFood` (consumidor): Usa Player.IsMounted (IsMounted: linhas 271); primeira: `if (client.Player.IsMounted == true)`
16. `src/MFXBot.Core/Caves/PcpBot.cs:427` `PcpBot.WaitTick` (consumidor): Usa Player.IsMounted (IsMounted: linhas 427); primeira: `if (client.Player.IsMounted == true`
17. `src/MFXBot.Core/Caves/PcpBot.cs:675` `PcpBot.InsideBuff` (consumidor): Usa Player.IsMounted (IsMounted: linhas 675); primeira: `if (client.Player.IsMounted == true)`
18. `src/MFXBot.Core/Caves/PcpBot.cs:1443` `PcpBot.PetFood` (consumidor): Usa Player.IsMounted (IsMounted: linhas 1443); primeira: `if (client.Player.IsMounted == true)`

*Decisões que dependem dele:* Confirma montar/desmontar: Mount() repete a tecla ate IsMounted == true (CombatBot.cs:651-656, BcBot 959-972, CaveKit 439-452); Dismount() repete ate != true (CombatBot 662-674, BcBot 979-987); PetCare.SummonAndFeed lembra se estava montado (79) para remontar; HhBot 271 e PcpBot 427/675/1443 desmontam antes de acoes. Leitura nula: 'IsMounted != true' e tratado como DESMONTADO (Dismount considera pronto; Mount aperta a tecla ate 20 vezes porque 'IsMounted != true'; pode desmontar sem querer se a tecla alterna) e 'IsMounted == true' falha (nao acha que esta montado).

<a id="jog-18"></a>
#### jog-18 · OFF_ACAO = PlayerAction

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_ACAO | [0x0114514C]+0xED0 | +0xED0 | jogador | uint16 (le int32 e mascara 0xFFFF) | não | **ver texto**: Divergencia: inventario diz 'nao commitado'; esta commitado (83d7421). Implementacao le read_int (4 bytes) e compara `& 0xFFFF == 1`. Sem chamador de em_movimento(). Nao medido neste repositorio (vem do FaustoBot). |
| FaustoBot | PlayerAction | 0x0114514C -> [ptr]+0xED0 (objeto do personagem = *(uint*)0x0114514C) | +0xED0 | jogador | uint16 | não | **vivo**: vivo (18/10/2026, sonda actionscan FausTOP) |

**Significado**

- BlazesBot (`OFF_ACAO`): Acao: 1 = andando.
- FaustoBot (`PlayerAction`): short 'action' do RaaskiBot (FUN_00544884): ==1 andando (do clique ate a posicao final, montado ou a pe; tambem 1 enquanto invoca a montaria), 0 parado.

##### No BlazesBot

**`OFF_ACAO`**

1. `blazesbot/core/memory.py:64` `OFF_ACAO` (definicao): 0xED0.
2. `blazesbot/core/memory.py:1091` `Memory.em_movimento` (leitor): read_int(_player_field(OFF_ACAO) or 0); None se nao leu; (valor & 0xFFFF) == 1.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_ACAO]): le o uint em PLAYER_BASE e soma +0xED0; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.

*Decisões que dependem dele:* Sem consumidor real: nada no bot chama em_movimento(). Falha: None.

##### No FaustoBot

**`PlayerAction`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:62` `GameOffsets.PlayerAction` (definicao): const int PlayerAction = 0xED0 (short 'action' do RaaskiBot; 1 = andando; achado 18/10/2026 pela sonda actionscan).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:160` `PlayerReader.IsMoving` (leitor): ReadBytes(obj + PlayerAction, 2) -> ToUInt16 == 1 (161); null se falhar.
5. `src/MFXBot.Core/Bot/CombatBot.cs:513` `CombatBot.SitWhileIdle` (consumidor): moving = player.IsMoving ?? pos != _lastIdlePosition: com leitura nula cai no fallback por mudanca de posicao; se moving, nao senta.
6. `src/MFXBot.Core/Bot/Navigator.cs:160` `Navigator.MinimapClick` (consumidor): IsMoving is {} moving: parado => break (chegou ou falhou), andando => continue esperando (160-165); sem leitura segue a verificacao por posicao.
7. `src/MFXBot.Core/Bot/Navigator.cs:508` `Navigator.StillTimer.Seconds` (consumidor): walking = IsMoving == true || p != _last: zera o relogio de 'parado' (detector de travamento).
8. `src/MFXBot.Core/Bot/Navigator.cs:520` `Navigator.Walking` (consumidor): IsMoving is {} moving => return moving; senao compara a posicao com a ultima (522-525).
9. `src/MFXBot.Core/Bot/PetCare.cs:38` `PetCare.Summon` (consumidor): IsMoving != true: confirma se comecou a invocar (action vale 1 tambem ao invocar montaria/pet).
10. `src/MFXBot.Core/Caves/CaveKit.cs:567` `CaveKit.WalkToNode` (consumidor): while (IsMoving == true) espera parar de andar.

*Decisões que dependem dele:* Detecta 'ainda andando': Navigator espera a chegada (MinimapClick/Walking), StillTimer detecta travamento, CombatBot nao senta andando, PetCare.Summon, CaveKit.WalkToNode. Leitura nula => IsMoving null: Navigator.Walking/MinimapClick e CombatBot.SitWhileIdle usam o fallback por mudanca de posicao (null e tratado como 'sem a leitura', nao como parado); 'IsMoving == true' (StillTimer, WalkToNode) vira false e depende so da posicao; PetCare 'IsMoving != true' vira true (acha que nao comecou a invocar).

<a id="jog-19"></a>
#### jog-19 · OFF_GOLD = PlayerMoney

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_GOLD | [0x0114514C]+0x410 | +0x410 | jogador | int32 | não | **vivo**: vivo. Inventario confere (routine.py:601/1885, teste_venda.py:110) e faltou hh/vendedor.py. |
| FaustoBot | PlayerMoney | 0x0114514C -> [ptr]+0x410 (objeto do personagem = *(uint*)0x0114514C) | +0x410 | jogador | int32 (lido como long?) | não | **vivo**: vivo (26/10/2026, sonda bagsnap Tsuki70/71) |

**Significado**

- BlazesBot (`OFF_GOLD`): Ouro.
- FaustoBot (`PlayerMoney`): Dinheiro em cobre (1 gold = 10000). Copia em +0x7B0.

##### No BlazesBot

**`OFF_GOLD`**

1. `blazesbot/core/memory.py:66` `OFF_GOLD` (definicao): 0x410.
2. `blazesbot/core/memory.py:1099` `Memory.gold` (leitor): read_int do campo.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_GOLD]): le o uint em PLAYER_BASE e soma +0x410; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:1019` `Memory.bloco_atrasado` (leitor): Le OFF_GOLD junto do espelho +0x7B0.
6. `blazesbot/bot/bc/routine.py:601` `bc/routine (start_gold)` (consumidor): ctx.start_gold na primeira run; 1885: ctx.stats.gold_now ao fechar a run (estatistica).
7. `blazesbot/bot/bc/vendor.py:376` `bc/vendor` (consumidor): gold antes/depois (395) so para log do saldo da manutencao.
8. `blazesbot/bot/bc/teste_venda.py:110` `bc/teste_venda` (consumidor): Ouro antes/depois (127) prova a venda no teste.
9. `blazesbot/bot/hh/vendedor.py:284` `hh/vendedor` (consumidor): baixou() (313): confirma a compra de pocao; sem queda de ouro = 'compra nao confirmou', repoe na proxima venda (320-324).
10. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Unico efeito de fluxo: HH confirma compra de pocao pela queda do ouro (None em qualquer lado conta como 'baixou', l.314, ou seja, leitura falha = confirma). Demais usos sao estatistica/log.

##### No FaustoBot

**`PlayerMoney`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:78` `GameOffsets.PlayerMoney` (definicao): const int PlayerMoney = 0x410 (cobre; copia em +0x7B0; achado 26/10/2026). NAO e mais 0 (docs/engenharia-reversa.md:663 ainda diz que o MFX deixa em 0).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:179` `PlayerReader.Money` (leitor): GameOffsets.PlayerMoney == 0 ? null : ReadInt(PlayerMoney): lido como int32 e promovido a long? (nao ha leitura de 64 bits).
6. `src/MFXBot.Core/Bot/FarmErrands.cs:188` `FarmErrands.Mail` (consumidor): mail.SendGold(cfg.Receiver.Trim(), client.Player.Money): unico chamador (dentro de if (cfg.SendGold), linha 187); passa o saldo ao Mail.
7. `src/MFXBot.Core/Caves/MailSender.cs:192` `MailSender.SendGold` (consumidor): copper null => aviso e false (194-198); < 10000 => 'no gold to send' (199-203); senao gold = copper/10000 digitado no campo de ouro e enviado (204-210).

*Decisões que dependem dele:* Define quanto ouro o Mail envia (FarmErrands.cs:188). Como e int32 lido em cobre, saldo acima de 2^31-1 cobre (~214.748 gold) fica negativo/truncado. Leitura nula passa null a MailSender.SendGold, que loga 'o MFX ainda nao le o dinheiro' e devolve false sem enviar (MailSender.cs:194-198); saldo < 10000 cobre (inclusive negativo por overflow) loga 'no gold to send' e nao envia (199-203).

<a id="jog-20"></a>
#### jog-20 · PositionScale

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | PositionScale | n/a (constante de compilacao: 20f) | 20f | jogador e entidade | constante float | não | **vivo**: vivo |

**Significado**

- FaustoBot (`PositionScale`): Divisor 20f: unidade do motor por metro/casa do mapa (a casa do mapa = 1 m = 20 unidades).

##### No FaustoBot

**`PositionScale`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:21` `GameOffsets.PositionScale` (definicao): const float PositionScale = 20f (unidades do motor por casa do mapa).
2. `src/MFXBot.Core/Memory/PlayerReader.cs:62` `PlayerReader.Position` (consumidor): Divide X e Y do personagem por 20 antes de truncar (62-63).
3. `src/MFXBot.Core/Memory/EntityListReader.cs:98` `EntityListReader.ToMap` (consumidor): Divide X/Y de qualquer entidade por 20 (finito) antes de truncar.
4. `src/MFXBot.Core/Caves/NpcTalker.cs:140` `NpcTalker.Precise` (consumidor): (x / PositionScale, y / PositionScale) em double, sem truncar, para o clique em NPC.
5. `src/MFXBot.Core/Bot/Navigator.cs:59` `consumidores de Position (Navigator, CombatBot, bots de cave)` (consumidor): Todas as distancias e destinos em metros herdam esta escala (grupos listados nos itens PlayerX/PlayerY).

*Decisões que dependem dele:* Constante de compilacao (sem leitura). Se estivesse errada, toda coordenada e distancia (Distance, tolerancias 2..6 m, raio de mobs, spots salvos em script) ficaria na escala errada e a navegacao andaria para o lugar errado sem erro; por isso 20f e medido (1 casa = 20 unidades). Nao ha caso 'nulo'.

<a id="jog-21"></a>
#### jog-21 · PlayerMoveSpeed

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | PlayerMoveSpeed | 0x0114514C -> [ptr]+0x254 (objeto do personagem = *(uint*)0x0114514C) | +0x254 | jogador | uint16 | não | **não medido**: lido pela API, sem consumidor aparente |

**Significado**

- FaustoBot (`PlayerMoveSpeed`): ushort: velocidade de movimento em % (100 normal, 180 montado, 105 Tsuki65). +0x5F4 repete.

##### No FaustoBot

**`PlayerMoveSpeed`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:57` `GameOffsets.PlayerMoveSpeed` (definicao): const int PlayerMoveSpeed = 0x254 (ushort; 100 normal, 180 montado; +0x5F4 repete).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:188` `PlayerReader.MoveSpeedPercent` (leitor): ReadBytes(obj + PlayerMoveSpeed, 2) -> ushort (189); null se falhar.

*Decisões que dependem dele:* SEM CONSUMIDOR REAL: grep por MoveSpeedPercent e PlayerMoveSpeed em src/, tools/ e docs/ so acha a definicao (GameOffsets.cs:57) e a propriedade (PlayerReader.cs:188-189). Nenhuma decisao do bot depende dela; leitura nula e irrelevante.

<a id="jog-22"></a>
#### jog-22 · PlayerBreakPoint

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | PlayerBreakPoint | 0x0114514C -> [ptr]+0x3E0 (objeto do personagem = *(uint*)0x0114514C) | +0x3E0 | jogador | int32 | não | **vivo**: vivo (24/10/2026, FausTANK) |

**Significado**

- FaustoBot (`PlayerBreakPoint`): int: Break Point do Monk (0 a 5), 'breakPoint' do RaaskiBot (FUN_00547f3c). +0x780 repete.

##### No FaustoBot

**`PlayerBreakPoint`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:67` `GameOffsets.PlayerBreakPoint` (definicao): const int PlayerBreakPoint = 0x3E0 (int; 0..5; +0x780 repete; achado 24/10/2026 na FausTANK).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:164` `PlayerReader.BreakPoint` (leitor): BreakPoint => ReadInt(PlayerBreakPoint).
6. `src/MFXBot.Core/Bot/CombatBot.cs:362` `CombatBot.SkipForPassive` (consumidor): Monk: 'Skill 1' se bp >= cfg.PassiveAmount, 'Skill 2' se bp < PassiveAmount (364-369); sem leitura devolve false (nao pula nenhuma skill).
7. `src/MFXBot.Core/Caves/BcBot.cs:683` `BcBot.AttackRound` (consumidor): p.Class == 7 && SinMonk && BreakPoint is {} bp => Key(bp == 5 ? 'attack2' : 'attack1').
8. `src/MFXBot.Core/Caves/CaveKit.cs:207` `CaveKit.AttackRound` (consumidor): Monk com BreakPoint is {} bp: usa a passiva do Monk (inventario nao listava).
9. `src/MFXBot.Core/Caves/HhBot.cs:474` `HhBot.AttackRound` (consumidor): Monk com PassiveOpt e BreakPoint is {} bp (inventario nao listava).
10. `src/MFXBot.Core/Caves/PcpBot.cs:483` `PcpBot.PcpAttack` (consumidor): `: client.Player.BreakPoint == 5;` decide 'spend' do Monk (linha real 483, nao ~469 como no inventario).

*Decisões que dependem dele:* Gasta o Break Point do Monk no momento certo (attack2/Skill 2 com BP=5 no BC, PassiveAmount no CombatBot). Leitura nula: 'BreakPoint is {} bp' falha e o ramo cai na rotina generica (attack1+2+3 sem otimizacao de passiva) em BcBot/CaveKit/HhBot e SkipForPassive devolve false; PcpBot.cs:483 'BreakPoint == 5' vira false (nunca gasta). Nao trava o bot, so perde otimizacao.

<a id="jog-23"></a>
#### jog-23 · PlayerSinPassive

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | PlayerSinPassive | 0x0114514C -> [ptr]+0x3E4 (objeto do personagem = *(uint*)0x0114514C) | +0x3E4 | jogador | int32 | não | **vivo**: vivo (26/10/2026, sonda sinscan brutsky) |

**Significado**

- FaustoBot (`PlayerSinPassive`): int: passiva do Assassin (0 a 9), 'sinPassive' do RaaskiBot (FUN_005481e4). Sobe de 1 em 1 na luta, zera apos 9 e ao morrer. +0x784 repete.

##### No FaustoBot

**`PlayerSinPassive`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:73` `GameOffsets.PlayerSinPassive` (definicao): const int PlayerSinPassive = 0x3E4 (int; 0..9; +0x784 repete; achado 26/10/2026 no brutsky).
2. `src/MFXBot.Core/Memory/GameProcess.cs:27` `GameProcess.ReadBytes/ReadInt32/ReadUInt32` (leitor): Leitura via ReadProcessMemory; devolve null se endereco < 0x1000 ou se a leitura vier incompleta (linha 29 e 32); ReadInt32 (37), ReadUInt32 (40), ReadSingle (43), ReadByte (46) so decodificam esses bytes.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Le o ponteiro estatico PlayerPointer com ReadUInt32 e so aceita valor >= 0x10000; senao null. Todo campo do personagem soma o offset a este endereco.
4. `src/MFXBot.Core/Memory/PlayerReader.cs:191` `PlayerReader.ReadInt` (intermediario): ReadInt(offset) = PlayerObject + offset lido como int32; null se PlayerObject null ou leitura falhar.
5. `src/MFXBot.Core/Memory/PlayerReader.cs:167` `PlayerReader.SinPassive` (leitor): SinPassive => ReadInt(PlayerSinPassive). Sem consumidor direto: todo uso externo passa por SinPassiveSpend.
6. `src/MFXBot.Core/Memory/PlayerReader.cs:173` `PlayerReader.SinPassiveSpend` (intermediario): SinPassive is {} sp ? sp is 2 or 5 or 8 : null (mascara 0x124 do RaaskiBot).
7. `src/MFXBot.Core/Bot/CombatBot.cs:353` `CombatBot.SkipForPassive` (consumidor): Assassin: 'Skill 1' => spend, 'Skill 2' => !spend (355-360); sem leitura nao pula.
8. `src/MFXBot.Core/Caves/BcBot.cs:686` `BcBot.AttackRound` (consumidor): p.Class == 3 && SinMonk && SinPassiveSpend is {} spend => Key(spend ? 'attack2' : 'attack1').
9. `src/MFXBot.Core/Caves/CaveKit.cs:212` `CaveKit.AttackRound` (consumidor): Assassin com SinPassiveSpend is {} spend (inventario nao listava).
10. `src/MFXBot.Core/Caves/HhBot.cs:476` `HhBot.AttackRound` (consumidor): Assassin com PassiveOpt e SinPassiveSpend is {} spend (inventario nao listava).
11. `src/MFXBot.Core/Caves/PcpBot.cs:482` `PcpBot.PcpAttack` (consumidor): `? client.Player.SinPassiveSpend == true` decide 'spend' do Assassin.

*Decisões que dependem dele:* Passiva do Assassin: gasta attack2/Skill 2 quando vale 2, 5 ou 8. Leitura nula => SinPassiveSpend null => 'is {} spend' falha e cai na rotina generica (BcBot/CaveKit/HhBot), SkipForPassive devolve false, PcpBot 'SinPassiveSpend == true' vira false (nunca gasta). Perda de otimizacao, sem travar. Observacao: o campo SinPassive em si nao tem outro consumidor.

<a id="jog-24"></a>
#### jog-24 · JANELA_DE_COMBATE (battle_window)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | JANELA_DE_COMBATE (battle_window) | [0x0114514C]+0x844..+0x864 | +0x844..+0x864 (OFF_BATTLE +-0x10) | jogador | bytes (dict offset->byte) | não | **não medido**: sem chamador (conferido: nenhuma ocorrencia de battle_window( fora da definicao). Divergencia: o docstring (memory.py:1175) diz que a ferramenta de vigia le a janela nas transicoes, mas tools/vigiar_combate.py nao a chama. |

**Significado**

- BlazesBot (`JANELA_DE_COMBATE (battle_window)`): Janela de +-0x10 bytes em volta de +0x854 para achar flag de combate melhor.

##### No BlazesBot

**`JANELA_DE_COMBATE (battle_window)`**

1. `blazesbot/core/memory.py:73` `JANELA_DE_COMBATE` (definicao): 0x10 (bytes de cada lado).
2. `blazesbot/core/memory.py:1171` `Memory.battle_window` (leitor): Para delta em -0x10..+0x10 le byte de OFF_BATTLE+delta via _player_field; devolve {offset: byte}.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_BATTLE+delta]): le o uint em PLAYER_BASE e soma OFF_BATTLE+delta; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.

*Decisões que dependem dele:* Nenhuma decisao do bot depende dele; capacidade diagnostica sem consumidor. Offsets ilegiveis sao pulados (nao falha).

<a id="jog-25"></a>
#### jog-25 · OFF_XP

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_XP | [0x0114514C]+0x3C8 | +0x3C8 | jogador | int32 | não | **não medido**: significado em aberto. Conferido: so Memory.experiencia -> probe (memory.py:2717) e bloco_atrasado; main.py:287 e a chamada de probe(), nao de experiencia(). |

**Significado**

- BlazesBot (`OFF_XP`): Acumulador A: sobe a cada morte, nunca desce; NAO se sabe se e a XP.

##### No BlazesBot

**`OFF_XP`**

1. `blazesbot/core/memory.py:134` `OFF_XP` (definicao): 0x3C8.
2. `blazesbot/core/memory.py:1050` `Memory.experiencia` (leitor): Devolve (0x3C8, 0x3CC); campo 1058/1060.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_XP]): le o uint em PLAYER_BASE e soma +0x3C8; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:1018` `Memory.bloco_atrasado` (leitor): Le OFF_XP junto do espelho +0x768.
6. `blazesbot/core/memory.py:2717` `Memory.probe` (consumidor): Campo 'xp (0x3C8, 0x3CC)' do diagnostico; via main.py:287.

*Decisões que dependem dele:* Nenhuma decisao do bot. Falha: probe mostra o campo como nao lido.

<a id="jog-26"></a>
#### jog-26 · OFF_XP_SECUNDARIA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_XP_SECUNDARIA | [0x0114514C]+0x3CC | +0x3CC | jogador | int32 | não | **não medido**: significado em aberto; so Memory.experiencia -> probe. |

**Significado**

- BlazesBot (`OFF_XP_SECUNDARIA`): Acumulador B, sobe junto com +0x3C8.

##### No BlazesBot

**`OFF_XP_SECUNDARIA`**

1. `blazesbot/core/memory.py:135` `OFF_XP_SECUNDARIA` (definicao): 0x3CC.
2. `blazesbot/core/memory.py:1059` `Memory.experiencia` (leitor): Segundo item da tupla (1061).
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_XP_SECUNDARIA]): le o uint em PLAYER_BASE e soma +0x3CC; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:2717` `Memory.probe` (consumidor): Mostra os dois acumuladores; ok so se ambos lidos.

*Decisões que dependem dele:* Nenhuma decisao do bot.

<a id="jog-27"></a>
#### jog-27 · OFF_RELOGIO_MS

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_RELOGIO_MS | [0x0114514C]+0x85C | +0x85C | jogador | int32 | não | **não medido**: nunca testado com cliente travado; so Memory.relogio_ms -> probe (2720). |

**Significado**

- BlazesBot (`OFF_RELOGIO_MS`): Contador em ms por processo (~1000/s); candidato a detector de cliente congelado.

##### No BlazesBot

**`OFF_RELOGIO_MS`**

1. `blazesbot/core/memory.py:163` `OFF_RELOGIO_MS` (definicao): 0x85C.
2. `blazesbot/core/memory.py:1063` `Memory.relogio_ms` (leitor): read_int do campo.
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_RELOGIO_MS]): le o uint em PLAYER_BASE e soma +0x85C; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/core/memory.py:2720` `Memory.probe` (consumidor): Campo 'relogio ms (0x85C)' do diagnostico.

*Decisões que dependem dele:* Nenhuma decisao do bot.

<a id="jog-28"></a>
#### jog-28 · ESPELHO_DELTA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ESPELHO_DELTA | n/a (deslocamento +0x3A0) | +0x3A0 | jogador | constante int (deslocamento) | não | **ver texto**: Divergencia com o inventario: o identificador ESPELHO_DELTA NAO e usado em codigo (so definido na l.112 e citado em docstrings, l.111 e 993); bloco_atrasado usa as constantes OFF_*_ESPELHO diretamente. Inventario diz 'core/memory.py:109', linha real 112. 'sem chamador' tambem impreciso: bloco_atrasado/hp_caiu_agora sao chamados por probe (2708/2716). |

**Significado**

- BlazesBot (`ESPELHO_DELTA`): Deslocamento da copia atrasada (~204 ms) do bloco de estado.

##### No BlazesBot

**`ESPELHO_DELTA`**

1. `blazesbot/core/memory.py:112` `ESPELHO_DELTA` (definicao): 0x3A0, so documentacao do atraso (a soma ja esta embutida nas 4 constantes OFF_*_ESPELHO).
2. `blazesbot/core/memory.py:113` `OFF_*_ESPELHO` (intermediario): Cada uma e escrita como literal (= OFF_x + 0x3A0), sem referenciar ESPELHO_DELTA.

*Decisões que dependem dele:* Sem consumidor: nada le a constante. Nada no bot depende dela.

<a id="jog-29"></a>
#### jog-29 · OFF_HP_ESPELHO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_HP_ESPELHO | [0x0114514C]+0x758 | +0x758 | jogador | int32 | não | **vivo**: medido (19 de 19 divergencias com espelho maior). Divergencia: nao e 'sem chamador' de ponta a ponta: probe (2708-2716) chama bloco_atrasado e hp_caiu_agora; so nao ha decisao. |

**Significado**

- BlazesBot (`OFF_HP_ESPELHO`): Copia do HP atrasada ~200 ms (em queda, sempre maior que o original).

##### No BlazesBot

**`OFF_HP_ESPELHO`**

1. `blazesbot/core/memory.py:113` `OFF_HP_ESPELHO` (definicao): 0x758 (= OFF_HP + 0x3A0).
2. `blazesbot/core/memory.py:986` `Memory.bloco_atrasado` (leitor): Le o bloco unico base+min(OFF_HP,OFF_MP,OFF_XP,OFF_GOLD)=+0x3B8 .. OFF_HP_ESPELHO+4 via pm.read_bytes (1004) e devolve {'hp': (agora, atrasado)} (1013-1019).
3. `blazesbot/core/memory.py:1022` `Memory.hp_caiu_agora` (leitor): atrasado - agora (>=0) de bloco['hp'] (1047-1048).
4. `blazesbot/core/memory.py:2716` `Memory.probe` (consumidor): Campo 'hp caiu nos ultimos ~200 ms' e 'bloco +0x3A0' (2708-2714); diagnostico.

*Decisões que dependem dele:* Nenhuma decisao do bot (hp_caiu_agora e capacidade/diagnostico). Falha de leitura do bloco: None (probe pula o campo).

<a id="jog-30"></a>
#### jog-30 · OFF_MP_ESPELHO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MP_ESPELHO | [0x0114514C]+0x75C | +0x75C | jogador | int32 | não | **não medido**: sem decisao; so bloco_atrasado -> probe. |

**Significado**

- BlazesBot (`OFF_MP_ESPELHO`): Copia atrasada do MP.

##### No BlazesBot

**`OFF_MP_ESPELHO`**

1. `blazesbot/core/memory.py:114` `OFF_MP_ESPELHO` (definicao): 0x75C (= OFF_MP + 0x3A0).
2. `blazesbot/core/memory.py:986` `Memory.bloco_atrasado` (leitor): Le o bloco unico base+min(OFF_HP,OFF_MP,OFF_XP,OFF_GOLD)=+0x3B8 .. OFF_MP_ESPELHO+4 via pm.read_bytes (1004) e devolve {'mp': (agora, atrasado)} (1013-1019).
3. `blazesbot/core/memory.py:2708` `Memory.probe` (consumidor): Entra na lista 'mudando' do campo 'bloco +0x3A0'.

*Decisões que dependem dele:* Nenhuma decisao do bot.

<a id="jog-31"></a>
#### jog-31 · OFF_XP_ESPELHO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_XP_ESPELHO | [0x0114514C]+0x768 | +0x768 | jogador | int32 | não | **não medido**: sem decisao; so bloco_atrasado -> probe. |

**Significado**

- BlazesBot (`OFF_XP_ESPELHO`): Copia atrasada do acumulador +0x3C8.

##### No BlazesBot

**`OFF_XP_ESPELHO`**

1. `blazesbot/core/memory.py:115` `OFF_XP_ESPELHO` (definicao): 0x768 (= OFF_XP + 0x3A0).
2. `blazesbot/core/memory.py:986` `Memory.bloco_atrasado` (leitor): Le o bloco unico base+min(OFF_HP,OFF_MP,OFF_XP,OFF_GOLD)=+0x3B8 .. OFF_XP_ESPELHO+4 via pm.read_bytes (1004) e devolve {'xp': (agora, atrasado)} (1013-1019).
3. `blazesbot/core/memory.py:2708` `Memory.probe` (consumidor): Entra na lista 'mudando'.

*Decisões que dependem dele:* Nenhuma decisao do bot.

<a id="jog-32"></a>
#### jog-32 · OFF_GOLD_ESPELHO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_GOLD_ESPELHO | [0x0114514C]+0x7B0 | +0x7B0 | jogador | int32 | não | **não medido**: sem decisao; so bloco_atrasado -> probe. Define o fim do bloco (fim = max(espelhos)+4). |

**Significado**

- BlazesBot (`OFF_GOLD_ESPELHO`): Copia atrasada do ouro.

##### No BlazesBot

**`OFF_GOLD_ESPELHO`**

1. `blazesbot/core/memory.py:116` `OFF_GOLD_ESPELHO` (definicao): 0x7B0 (= OFF_GOLD + 0x3A0).
2. `blazesbot/core/memory.py:986` `Memory.bloco_atrasado` (leitor): Le o bloco unico base+min(OFF_HP,OFF_MP,OFF_XP,OFF_GOLD)=+0x3B8 .. OFF_GOLD_ESPELHO+4 via pm.read_bytes (1004) e devolve {'ouro': (agora, atrasado)} (1013-1019).
3. `blazesbot/core/memory.py:2708` `Memory.probe` (consumidor): Entra na lista 'mudando'.

*Decisões que dependem dele:* Nenhuma decisao do bot.

<a id="jog-33"></a>
#### jog-33 · ADDR_BUFF_COUNT_RVA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_BUFF_COUNT_RVA | 0x01020980 | — | global (buffs) | RVA 0x00C20980 | não | **ver texto**: sem uso e sem medição citada |

**Significado**

- BlazesBot (`ADDR_BUFF_COUNT_RVA`): RVA 0xC20980 da contagem de buffs ativos.

##### No BlazesBot

**`ADDR_BUFF_COUNT_RVA`**

1. `blazesbot/core/memory.py:469` `ADDR_BUFF_COUNT_RVA` (definicao): RVA 0xC20980; IMAGE_BASE+RVA = 0x01020980
2. `blazesbot/core/memory.py:2222` `Memory.buff_count` (leitor): resolve(IMAGE_BASE+RVA, [OFF_BUFF_COUNT]) e read_int

*Decisões que dependem dele:* Sem consumidor real: Memory.buff_count nao tem chamador em blazesbot nem main.py. Nenhuma decisao depende; se falhar devolve None sem efeito.

<a id="jog-34"></a>
#### jog-34 · OFF_BUFF_COUNT

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_BUFF_COUNT | — | [0x01020980] +0xCBC | objeto de buffs | int32 | não | **ver texto**: sem uso |

**Significado**

- BlazesBot (`OFF_BUFF_COUNT`): Contagem de buffs.

##### No BlazesBot

**`OFF_BUFF_COUNT`**

1. `blazesbot/core/memory.py:470` `OFF_BUFF_COUNT` (definicao): 0xCBC
2. `blazesbot/core/memory.py:2222` `Memory.buff_count` (leitor): usa como unico elo da cadeia a partir de IMAGE_BASE+0xC20980

*Decisões que dependem dele:* Sem consumidor real: buff_count nao tem chamador; nenhuma decisao depende.

### Alvo

<a id="alv-01"></a>
#### alv-01 · ADDR_TARGET_ID = TargetId

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_TARGET_ID | 0x0115CB80 | — | global (alvo) | int32 (RVA 0xD5CB80) | não | **vivo**: vivo; rebase +0x60 de 0x0115CB20; F1 (mirar em mim) lê o próprio id em 29,9% na conta HH |
| FaustoBot | TargetId | 0x0115CB80 | [client+0xD5CB80] | alvo (estatico) | uint32 (estatico direto, sem ponteiro) | não | **vivo**: vivo (12/10/2026; antes do patch 0x0115CB20? no FaustoBot ja 0x0115CB80) |

**Significado**

- BlazesBot (`ADDR_TARGET_ID`): Id da entidade selecionada; 0 = sem alvo; muda ao trocar de alvo.
- FaustoBot (`TargetId`): ID da entidade selecionada como alvo; 0 sem alvo.

##### No BlazesBot

**`ADDR_TARGET_ID`**

1. `blazesbot/core/memory.py:542` `ADDR_TARGET_ID` (definicao): IMAGE_BASE + 0x00D5CB80 (= 0x0115CB80), unica definicao
2. `blazesbot/core/memory.py:1488` `Memory.id_do_alvo` (leitor): read_int(ADDR_TARGET_ID); 0 = sem alvo, None = nao leu
3. `blazesbot/core/target_hybrid.py:327` `TargetHybrid.id_do_alvo` (intermediario): abre Memory do pid e delega a memoria.id_do_alvo()
4. `blazesbot/core/memory.py:1744` `Memory.alvo_atual` (intermediario): usa id_do_alvo como chave; 0 -> _obj_do_alvo=None e devolve None; id proprio (F1) tambem devolve None; senao acha a entidade
5. `blazesbot/core/target_hybrid.py:336` `TargetHybrid.entidade_do_alvo / ler` (intermediario): entidade_do_alvo chama memoria.alvo_atual(); ler (340) monta AlvoInfo
6. `blazesbot/bot/context.py:418` `BotContext.snapshot` (consumidor): target_id vira state.target_name 'ID:n' e state.target_selected
7. `blazesbot/bot/bc/combat.py:476` `CombatEngine (BC) troca de alvo` (consumidor): compara id atual com _struct_do_alvo para detectar virada de fase 2; 0/None retorna
8. `blazesbot/bot/combate.py:1906` `bot/combate.py` (consumidor): ctx.memory.id_do_alvo() antes/depois (1906, 1948, 1952, 2971, 2990) para confirmar TAB e estou_mirando_em_mim
9. `blazesbot/bot/combate.py:2066` `bot/combate.py ler do hibrido` (consumidor): NAO chama id_do_alvo direto: usa _target_hybrid.ler(pid,hwnd), que passa por alvo_atual
10. `blazesbot/bot/supervisor.py:2476` `id_do_alvo (closure do supervisor)` (consumidor): fornece id_do_alvo/alvo_atual ao ExecutorApp (1114 guarda; _ler_id_do_alvo 1897-1902 chama); tambem supervisor 2142
11. `blazesbot/bot/app/executor.py:1897` `ExecutorApp._ler_id_do_alvo` (consumidor): usado em 1675, 1799, 1889 (contar morte), 1925, 2083; None se sem funcao
12. `blazesbot/bot/bc/identidade_do_boss.py:69` `outros` (consumidor): tambem bc/combat.py 353/372, identidade_do_boss 127/138, fada_montagem 263, pcp/combate 334, app/afericao_do_aliado 191

*Decisões que dependem dele:* Decide: ha alvo? trocou? morreu (conta morte por identidade)? e a cura/mira do APP. Leitura nula (None) vira 'nao sei' em quase todos os chamadores (executor devolve None; hibrido cai para tela). 0 = sem alvo: alvo_atual devolve None e o combate re-TAB. Inventario errado: combate.py:2066 nao e id_do_alvo direto; executor ~1114 e so a atribuicao do callback.

##### No FaustoBot

**`TargetId`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:88` `GameOffsets.TargetId` (definicao): ImageBase + 0x00D5CB80 = 0x0115CB80, endereço absoluto no client.exe.
2. `src/MFXBot.Core/Memory/TargetReader.cs:15` `TargetReader.TargetId` (leitor): ReadUInt32 do endereço; leitura falha vira 0 (sem alvo).
3. `src/MFXBot.Core/Memory/TargetReader.cs:17` `TargetReader.Current/CurrentEntity` (intermediario): Com id!=0 acha a entidade (FindEntity, cache revalidado por EntityId) e lê EntityInfo; devolve null se id==0 ou entidade fora da lista (Current 17-28, CurrentEntity 31-35).
4. `src/MFXBot.Core/Caves/BcBot.cs:622` `BcBot (TargetHp, IsSelf, TargetId==0)` (consumidor): HP do alvo (622); alvo IsSelf = Tab pegou a si mesmo (706,727,840); TargetId==0 em 444,664,722,767.
5. `src/MFXBot.Core/Caves/CaveKit.cs:169` `CaveKit (TargetHp, IsSelf)` (consumidor): HP do alvo (169), IsSelf (234,401), TargetId!=0 em 152,229,286,304.
6. `src/MFXBot.Core/Caves/HhBot.cs:425` `HhBot` (consumidor): Sai do laço se TargetId==0, HP<=0 ou alvo IsSelf (425); troca de alvo (427-429), IsSelf em 454,496.
7. `src/MFXBot.Core/Caves/HollowBot.cs:481` `HollowBot` (consumidor): Alvo NPC não-self (481); TargetId==0/!=0 em 459,466,476,562.
8. `src/MFXBot.Core/Bot/CombatBot.cs:246` `CombatBot.SetUpFocusLeader` (consumidor): id do alvo comparado com Player.Id de outros clientes para achar o líder; também 193,210,219,309,742,865,895 e laços 256,914.
9. `src/MFXBot.Core/Bot/Fairy.cs:160` `Fairy / CwcBot / PcpBot / LootBot / DrLureBot` (consumidor): Laços de cura/alvo comparam TargetId com id esperado (Fairy 160,223,249,298,332-344,378; CwcBot 791,972,1041; PcpBot 1094,1164; LootBot 29; DrLureBot 147).

*Decisões que dependem dele:* Decide qual alvo o combate segue, se o Tab pegou o próprio personagem, quando o mob morreu e quando o laço de ataque termina. Leitura que falha vira 0 (= sem alvo): bots tentam Tab de novo, laços de ataque encerram; nunca lança exceção.

<a id="alv-02"></a>
#### alv-02 · ADDR_TARGET_ID legado (GhostBot)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_TARGET_ID legado (GhostBot) | 0x0115CB20 | — | global (alvo) | int32 | não | **morto**: MORTO no cliente atual; removido; não existe mais atribuição |

**Significado**

- BlazesBot (`ADDR_TARGET_ID legado (GhostBot)`): Endereço antigo 0x0115CB20 do GhostBot.

##### No BlazesBot

**`ADDR_TARGET_ID legado (GhostBot)`**

1. `blazesbot/core/memory.py:173` `comentario (valor morto)` (definicao): registro de que ADDR_TARGET_ID=0x0115CB20 foi removido em 10/09/2026
2. `blazesbot/core/memory.py:254` `comentario` (definicao): cita 0x0115CB20 como exemplo do +0x60
3. `blazesbot/core/memory.py:540` `comentario` (definicao): idem; tambem 2557

*Decisões que dependem dele:* Sem consumidor real: constante nao existe mais (tests/test_endereco_unico.py trava a unica definicao). Nada le este endereco; leitura nula irrelevante.

<a id="alv-03"></a>
#### alv-03 · Slot de seleção visual 0x0107C714

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Slot de seleção visual 0x0107C714 | 0x0107C714 | — | global (dentro da tabela) | ponteiro | não | **morto**: histórico; cai nos slots 25..186 do array; hipótese de array transitório levantada em 26/08 |

**Significado**

- BlazesBot (`Slot de seleção visual 0x0107C714`): Slot estático que recebe o endereço da entidade selecionada (descoberta 21/08/2026).

##### No BlazesBot

**`Slot de seleção visual 0x0107C714`**

1. `blazesbot/core/memory.py:599` `comentario RVA->VA` (definicao): lista 0x0107C714 entre os slots da tabela de selecao visual
2. `blazesbot/core/target_hybrid.py:572` `comentario` (definicao): cita os sete slots como caindo dentro da janela varrida do array

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este endereco; so comentario. Cobertos indiretamente pelo varrimento de ADDR_ENTITY_SCAN_BASE (memory.py 1536). Inventario cita memory.py:596 como comentario, na verdade o bloco e 599-605.

<a id="alv-04"></a>
#### alv-04 · Slot de seleção visual 0x0107C79C

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Slot de seleção visual 0x0107C79C | 0x0107C79C | — | global (dentro da tabela) | ponteiro | não | **morto**: histórico |

**Significado**

- BlazesBot (`Slot de seleção visual 0x0107C79C`): Idem.

##### No BlazesBot

**`Slot de seleção visual 0x0107C79C`**

1. `blazesbot/core/memory.py:600` `comentario RVA->VA` (definicao): lista 0x0107C79C entre os slots da tabela de selecao visual
2. `blazesbot/core/target_hybrid.py:572` `comentario` (definicao): cita os sete slots como caindo dentro da janela varrida do array

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este endereco; so comentario. Cobertos indiretamente pelo varrimento de ADDR_ENTITY_SCAN_BASE (memory.py 1536). Inventario cita memory.py:596 como comentario, na verdade o bloco e 599-605.

<a id="alv-05"></a>
#### alv-05 · Slot de seleção visual 0x0107C8FC

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Slot de seleção visual 0x0107C8FC | 0x0107C8FC | — | global (dentro da tabela) | ponteiro | não | **morto**: histórico |

**Significado**

- BlazesBot (`Slot de seleção visual 0x0107C8FC`): Idem.

##### No BlazesBot

**`Slot de seleção visual 0x0107C8FC`**

1. `blazesbot/core/memory.py:601` `comentario RVA->VA` (definicao): lista 0x0107C8FC entre os slots da tabela de selecao visual
2. `blazesbot/core/target_hybrid.py:572` `comentario` (definicao): cita os sete slots como caindo dentro da janela varrida do array

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este endereco; so comentario. Cobertos indiretamente pelo varrimento de ADDR_ENTITY_SCAN_BASE (memory.py 1536). Inventario cita memory.py:596 como comentario, na verdade o bloco e 599-605.

<a id="alv-06"></a>
#### alv-06 · Slot de seleção visual 0x0107C71C

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Slot de seleção visual 0x0107C71C | 0x0107C71C | — | global (dentro da tabela) | ponteiro | não | **morto**: histórico |

**Significado**

- BlazesBot (`Slot de seleção visual 0x0107C71C`): Apontou para o boss @0x34FF2288 (= base+0x6C).

##### No BlazesBot

**`Slot de seleção visual 0x0107C71C`**

1. `blazesbot/core/memory.py:602` `comentario RVA->VA` (definicao): lista 0x0107C71C entre os slots da tabela de selecao visual
2. `blazesbot/core/target_hybrid.py:572` `comentario` (definicao): cita os sete slots como caindo dentro da janela varrida do array
3. `blazesbot/core/memory.py:1419` `comentario` (definicao): 0x0107C71C = base+0x006C -> boss @0x34FF2288

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este endereco; so comentario. Cobertos indiretamente pelo varrimento de ADDR_ENTITY_SCAN_BASE (memory.py 1536). Inventario cita memory.py:596 como comentario, na verdade o bloco e 599-605.

<a id="alv-07"></a>
#### alv-07 · Slot de seleção visual 0x0107C948

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Slot de seleção visual 0x0107C948 | 0x0107C948 | — | global (dentro da tabela) | ponteiro | não | **morto**: histórico |

**Significado**

- BlazesBot (`Slot de seleção visual 0x0107C948`): Idem.

##### No BlazesBot

**`Slot de seleção visual 0x0107C948`**

1. `blazesbot/core/memory.py:603` `comentario RVA->VA` (definicao): lista 0x0107C948 entre os slots da tabela de selecao visual
2. `blazesbot/core/target_hybrid.py:572` `comentario` (definicao): cita os sete slots como caindo dentro da janela varrida do array

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este endereco; so comentario. Cobertos indiretamente pelo varrimento de ADDR_ENTITY_SCAN_BASE (memory.py 1536). Inventario cita memory.py:596 como comentario, na verdade o bloco e 599-605.

<a id="alv-08"></a>
#### alv-08 · Slot de seleção visual 0x0107C758

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Slot de seleção visual 0x0107C758 | 0x0107C758 | — | global (dentro da tabela) | ponteiro | não | **morto**: histórico |

**Significado**

- BlazesBot (`Slot de seleção visual 0x0107C758`): Idem.

##### No BlazesBot

**`Slot de seleção visual 0x0107C758`**

1. `blazesbot/core/memory.py:604` `comentario RVA->VA` (definicao): lista 0x0107C758 entre os slots da tabela de selecao visual
2. `blazesbot/core/target_hybrid.py:572` `comentario` (definicao): cita os sete slots como caindo dentro da janela varrida do array

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este endereco; so comentario. Cobertos indiretamente pelo varrimento de ADDR_ENTITY_SCAN_BASE (memory.py 1536). Inventario cita memory.py:596 como comentario, na verdade o bloco e 599-605.

<a id="alv-09"></a>
#### alv-09 · Slot de seleção visual 0x0107C998

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Slot de seleção visual 0x0107C998 | 0x0107C998 | — | global (dentro da tabela) | ponteiro | não | **morto**: histórico |

**Significado**

- BlazesBot (`Slot de seleção visual 0x0107C998`): Idem.

##### No BlazesBot

**`Slot de seleção visual 0x0107C998`**

1. `blazesbot/core/memory.py:605` `comentario RVA->VA` (definicao): lista 0x0107C998 entre os slots da tabela de selecao visual
2. `blazesbot/core/target_hybrid.py:572` `comentario` (definicao): cita os sete slots como caindo dentro da janela varrida do array

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este endereco; so comentario. Cobertos indiretamente pelo varrimento de ADDR_ENTITY_SCAN_BASE (memory.py 1536). Inventario cita memory.py:596 como comentario, na verdade o bloco e 599-605.

<a id="alv-10"></a>
#### alv-10 · jogador+0x808 (ponteiro de seleção legado)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | jogador+0x808 (ponteiro de seleção legado) | — | +0x808 | jogador | ponteiro | não | **ver texto**: leitura legada: calibração reprovou (96% de erro) embora comentário diga 'provadamente a seleção'; contradição nos comentários; fora do código |

**Significado**

- BlazesBot (`jogador+0x808 (ponteiro de seleção legado)`): Ponteiro herdado para o alvo selecionado.

##### No BlazesBot

**`jogador+0x808 (ponteiro de seleção legado)`**

1. `blazesbot/bot/bc/combat.py:443` `comentario` (definicao): diz que 0x808 e PROVADO como selecao
2. `blazesbot/core/calibracao.py:704` `comentario` (definicao): diz que reprovou 96%
3. `blazesbot/core/calibracao.py:831` `comentario` (definicao): docstring diz provadamente a selecao; contradicao
4. `blazesbot/core/memory.py:512` `comentario` (definicao): 1,0% de acerto por ponteiro jogador+0x808

*Decisões que dependem dele:* Sem consumidor real: nenhuma constante ou leitura; comentarios se contradizem (bc/combat.py:443 e calibracao 833/1062 dizem 'provado', calibracao 704 e memory 512 dizem reprovado). Nao decide nada.

<a id="alv-11"></a>
#### alv-11 · jogador+0x80C (ponteiro legado = pet)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | jogador+0x80C (ponteiro legado = pet) | — | +0x80C | jogador | ponteiro | não | **morto**: reprovado 100%; removido de target_object em 20/08/2026 |

**Significado**

- BlazesBot (`jogador+0x80C (ponteiro legado = pet)`): Apontava para o PET (nível 32, 243/243), não o alvo.

##### No BlazesBot

**`jogador+0x80C (ponteiro legado = pet)`**

1. `blazesbot/bot/bc/combat.py:431` `comentario` (definicao): 0x80C e o PET, nao entra mais
2. `blazesbot/core/memory.py:1411` `comentario` (definicao): tabela de entidades nao depende de jogador+0x80C
3. `blazesbot/core/lista_de_entidades.py:7` `comentario` (definicao): secao do +0x80C
4. `blazesbot/core/memory.py:1870` `comentario` (definicao): 243/243 do pet apontado por 0x80C (docstring); memory.py:1414 do inventario e na verdade 1411-1426

*Decisões que dependem dele:* Sem consumidor real: removido de target_object; nenhuma leitura. Nao decide nada.

<a id="alv-12"></a>
#### alv-12 · jogador+0x868 (candidato +0x60 de 0x808)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | jogador+0x868 (candidato +0x60 de 0x808) | — | +0x868 | jogador | ponteiro | não | **ver texto**: nunca respondeu (validação de entidade rejeitava) |

**Significado**

- BlazesBot (`jogador+0x868 (candidato +0x60 de 0x808)`): Candidato rebaseado do ponteiro de seleção.

##### No BlazesBot

**`jogador+0x868 (candidato +0x60 de 0x808)`**

1. `blazesbot/core/calibracao.py:143` `comentario` (definicao): 0x868 e 0x86c nao apareciam no placar
2. `blazesbot/core/calibracao.py:389` `comentario` (definicao): descartar candidatos sem leitura era o defeito
3. `blazesbot/core/calibracao.py:665` `comentario` (definicao): idem
4. `blazesbot/core/calibracao.py:920` `comentario` (definicao): candidatos encerrados

*Decisões que dependem dele:* Sem consumidor real: so comentario (calibracao.py 143/389/665/920 conferidos). Nenhuma leitura em runtime.

<a id="alv-13"></a>
#### alv-13 · jogador+0x86C (candidato +0x60 de 0x80C)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | jogador+0x86C (candidato +0x60 de 0x80C) | — | +0x86C | jogador | ponteiro | não | **ver texto**: nunca respondeu |

**Significado**

- BlazesBot (`jogador+0x86C (candidato +0x60 de 0x80C)`): Candidato rebaseado do ponteiro do pet.

##### No BlazesBot

**`jogador+0x86C (candidato +0x60 de 0x80C)`**

1. `blazesbot/core/calibracao.py:143` `comentario` (definicao): 0x86c nunca produziu leitura
2. `blazesbot/core/calibracao.py:389` `comentario` (definicao): idem
3. `blazesbot/core/calibracao.py:665` `comentario` (definicao): idem

*Decisões que dependem dele:* Sem consumidor real: so comentario. Nenhuma leitura em runtime.

<a id="alv-14"></a>
#### alv-14 · jogador+0x9A4 ('varredura:0x9a4')

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | jogador+0x9A4 ('varredura:0x9a4') | — | +0x9A4 | jogador | candidato | não | **ver texto**: citado como exemplo; não medido como fonte |

**Significado**

- BlazesBot (`jogador+0x9A4 ('varredura:0x9a4')`): Candidato promovido pela varredura da calibração.

##### No BlazesBot

**`jogador+0x9A4 ('varredura:0x9a4')`**

1. `blazesbot/core/calibracao.py:957` `comentario exemplo de rotulo` (definicao): 'varredura:0x9a4' como exemplo
2. `blazesbot/bot/bc/combat.py:494` `_offset_do_rotulo (docstring)` (leitor): converte rotulo 'varredura:0x9a4' ou '0x808' em inteiro; exemplo apenas, valor nao fixo no codigo

*Decisões que dependem dele:* Sem consumidor real do offset 0x9A4: a funcao e generica sobre rotulos; 0x9A4 so aparece em docstring/comentario. Nula irrelevante.

### Entidades

<a id="ent-01"></a>
#### ent-01 · OFF_ENTITY_ID = EntityId

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_ENTITY_ID | entidade+0x8 (jogador: [0x0114514C]+0x8) | +0x8 | entidade e jogador | int32 | não | **vivo**: vivo. Divergencias de linha no inventario: coleta_de_pets le o proprio id em 513 (eu+8 literal) e o id de cada pet em 527 (obj+8 literal), nao em 526 (que e o dono); target_hybrid.investigar_alvo_perdido usa o OFF_ENTITY_ID em 637 via parece_entidade(endereco-8). lista_de_entidades usa o id do no (+8 do no da lista), nao este offset da entidade. |
| FaustoBot | EntityId | — | +0x08 | entidade | uint32 | não | **vivo**: vivo (12/10/2026) |

**Significado**

- BlazesBot (`OFF_ENTITY_ID`): Id da entidade; chave estrangeira do ADDR_TARGET_ID.
- FaustoBot (`EntityId`): ID da entidade; igual ao id do nó da lista.

##### No BlazesBot

**`OFF_ENTITY_ID`**

1. `blazesbot/core/memory.py:545` `OFF_ENTITY_ID` (definicao): 0x8.
2. `blazesbot/core/memory.py:542` `ADDR_TARGET_ID` (definicao): IMAGE_BASE+0xD5CB80: id do alvo selecionado.
3. `blazesbot/core/memory.py:474` `ADDR_ENTITY_SCAN_BASE / LIMITE_DE_ENTIDADES` (definicao): Array de 512 ponteiros de entidade em 0x0107C6B0.
4. `blazesbot/core/memory.py:1482` `Memory.id_do_alvo` (leitor): read_int(ADDR_TARGET_ID): 0 sem alvo, None se nao leu.
5. `blazesbot/core/memory.py:1490` `Memory._procurar_entidade` (leitor): Varre 512 slots: read_int(obj+OFF_ENTITY_ID)==alvo_id (1540); se falha, semeia (1549) e varre regioes quentes.
6. `blazesbot/core/memory.py:1607` `Memory._procurar_nas_regioes_quentes` (leitor): Agulha int32 do id; obj = achado - OFF_ENTITY_ID (1634); confere o id (1642), nivel e max_hp==100.
7. `blazesbot/core/memory.py:1597` `Memory.semear_regioes_quentes` (leitor): read_int(obj+OFF_ENTITY_ID) != 0 para marcar a regiao.
8. `blazesbot/core/memory.py:1666` `Memory.meu_id` (leitor): read_uint(PLAYER_BASE_objeto + OFF_ENTITY_ID); guarda _meu_id_guardado (1668).
9. `blazesbot/core/memory.py:1672` `Memory.estou_mirando_em_mim` (intermediario): meu_id == id do alvo.
10. `blazesbot/core/memory.py:1744` `Memory.alvo_atual` (intermediario): Usa id, confere obj+OFF_ENTITY_ID (1766), le hp/maximo/pos/nome/nivel; devolve dict com 'id'.
11. `blazesbot/core/target_hybrid.py:637` `investigar_alvo_perdido` (leitor): parece_entidade(memoria, endereco - OFF_ENTITY_ID) para cada achado do id.
12. `blazesbot/core/coleta_de_pets.py:513` `coleta_de_pets.candidatos` (leitor): meu_id = read_uint(eu+8); 527 pet = read_uint(obj+8) (literais).
13. `blazesbot/core/target_hybrid.py:336` `TargetHybrid.ler / entidade_do_alvo` (consumidor): Leitura do alvo da memoria; 377 sou_eu=True sem captura.
14. `blazesbot/bot/bc/combat.py:208` `bc/combat` (consumidor): alvo_atual() decide _quem_esta_na_mira, fase do boss e morte (hp==0 + nivel).
15. `blazesbot/core/target_hybrid.py:158` `MorteDoAlvo.veredito` (consumidor): hp<=0 do dict do alvo = morte do alvo.
16. `blazesbot/bot/combate.py:1906` `combate.py` (consumidor): id_do_alvo antes/depois de TAB confirma troca de alvo (1948, 2971 estou_mirando_em_mim, 2990, 3017).
17. `blazesbot/bot/pcp/combate.py:334` `pcp/combate` (consumidor): ident==0 ou sou eu -> sem alvo; entra em decisao de TAB.
18. `blazesbot/core/loot_do_boss.py:97` `core/loot_do_boss` (consumidor): alvo_atual com hp>0 -> ainda ha alvo (sem_mob_vivo_na_mira).
19. `blazesbot/bot/morte.py:700` `morte.py / ui_do_jogo / medicao_do_dialogo` (consumidor): Nome do alvo para diario; ui_do_jogo.py:1448; medicao_do_dialogo.py:117.

*Decisões que dependem dele:* Identifica o alvo atual: sem id valido nao ha alvo (alvo_atual None). id do alvo 0 ou igual ao meu = 'sem mob'. Falha da varredura: alvo_atual None e o combate cai na reserva por tela (TargetHybrid) em vez de decidir por memoria; _meu_id_guardado cobre falha momentanea de meu_id.

##### No FaustoBot

**`EntityId`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:91` `GameOffsets.EntityId` (definicao): const int 0x08.
2. `src/MFXBot.Core/Memory/TargetReader.cs:39` `TargetReader.FindEntity` (leitor): Revalida o cache: relê entidade+0x08 e só reaproveita o endereço se ainda for o id do alvo.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:70` `PlayerReader.Id` (leitor): Lê PlayerObject+0x08 = id do próprio personagem.
4. `src/MFXBot.Core/Memory/EntityListReader.cs:82` `EntityListReader.Read` (leitor): Fallback (knownId==null); todos os chamadores (TargetReader 26,34; DrLureBot 134; All 53; PetOf 63) passam knownId, então a leitura nunca é executada.
5. `src/MFXBot.Core/Bot/GameClient.cs:71` `GameClient.Pet` (intermediario): Entities.PetOf(Player.Id).
6. `src/MFXBot.Core/Bot/GameClient.cs:71` `GameClient.Pet` (consumidor): Usa o id do personagem como ownerId para achar o pet (PetCare 25-90, HhBot 343, UiBridge 630).
7. `src/MFXBot.Core/Bot/CombatBot.cs:249` `CombatBot.SetUpFocusLeader` (consumidor): other.Player.Id == TargetId identifica qual cliente é o líder.

*Decisões que dependem dele:* Decide se o cache do alvo ainda vale (se o slot foi reciclado, refaz a busca) e quem é o líder/pet. Leitura nula: Player.Id null faz Pet ser null (PetCare tenta invocar de novo); revalidação falha força nova busca na lista; líder não é identificado e o cliente é descartado.

<a id="ent-02"></a>
#### ent-02 · Entidade+0xC bit0 (sou eu) = EntityFlags

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Entidade+0xC bit0 (sou eu) | — | +0xC bit0 | entidade | bit | não | **vivo**: vivo |
| FaustoBot | EntityFlags | — | +0x0C | entidade | uint32 | não | **vivo**: vivo (bit 0); bit 1 sem significado conhecido |

**Significado**

- BlazesBot (`Entidade+0xC bit0 (sou eu)`): Flag: esta é a entidade do próprio personagem.
- FaustoBot (`EntityFlags`): Flags; bit 0 = é o próprio personagem deste cliente. Bit 1 sem significado conhecido.

##### No BlazesBot

**`Entidade+0xC bit0 (sou eu)`**

1. `blazesbot/core/lista_de_entidades.py:77` `lista_de_entidades.ler (flags)` (leitor): struct '<I8xI' le flags em e+0xC.
2. `blazesbot/core/lista_de_entidades.py:84` `Entidade.eu` (intermediario): bool(flags & 1).
3. `blazesbot/core/censo_de_mobs.py:70` `censo_de_mobs.observar` (consumidor): next(e for e in lista if e.eu): posicao propria para ignorar mobs perto e marcar celulas andadas.
4. `blazesbot/core/censo_de_mobs.py:79` `censo_de_mobs.observar (_ANDADO)` (consumidor): Incrementa celula andada por posicao do eu e em_combate.

*Decisões que dependem dele:* Sem a flag (eu None): mobs nao filtrados por distancia (LONGE_DE_MIM) e nenhuma celula andada e gravada; o censo segue com menos informacao. Nao ha erro.

##### No FaustoBot

**`EntityFlags`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:113` `GameOffsets.EntityFlags` (definicao): const int 0x0C.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:92` `EntityListReader.Read` (leitor): isSelf = (flags & 1) != 0; leitura nula = 0 = não é self.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:6` `EntityInfo.IsSelf` (intermediario): Campo do record propagado a quem consome a entidade.
4. `src/MFXBot.Core/Caves/BcBot.cs:415` `BcBot / CaveKit mob filters` (consumidor): Exclui o próprio personagem da lista de mobs (BcBot 415,425; CaveKit 268).
5. `src/MFXBot.Core/Caves/BcBot.cs:706` `Alvo = si mesmo` (consumidor): Tab em si mesmo: BcBot 706,727,840; CaveKit 234,401; HhBot 425,454,496; QuestTalker 99; HollowBot 481.
6. `src/MFXBot.Core/Caves/DrLureBot.cs:135` `DrLureBot.FindByName / EntityListReader.Around` (consumidor): Ignora a entidade self ao procurar o chefe; Around (ER 73) também filtra self mas não tem chamador.

*Decisões que dependem dele:* Decide se uma entidade pode ser considerada mob/alvo válido e se o Tab selecionou o próprio personagem (a ação então repete o Tab). Leitura nula vira flag 0: o próprio personagem passaria como não-self (risco pequeno: o 'alvo é self' deixa de ser detectado).

<a id="ent-03"></a>
#### ent-03 · VTABLE_JOGADOR = VTableGameUser

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | VTABLE_JOGADOR | 0x00E8C0D4 | — | entidade | vtable (VA) | não | **vivo**: vivo |
| FaustoBot | VTableGameUser | 0x00E8C0D4 | valor 0x00E8C0D4 em entidade+0 | entidade (valor de vtable em client.exe) | uint32 (valor de comparacao) | não | **vivo**: vivo (RTTI, 12/10/2026) |

**Significado**

- BlazesBot (`VTABLE_JOGADOR`): Vtable de jogador (+0).
- FaustoBot (`VTableGameUser`): Vtable de CGameUser (jogadores, inclusive o próprio), classId 155.

##### No BlazesBot

**`VTABLE_JOGADOR`**

1. `blazesbot/core/lista_de_entidades.py:27` `VTABLE_JOGADOR` (definicao): 0xE8C0D4, vtable de jogador.
2. `blazesbot/core/lista_de_entidades.py:77` `lista_de_entidades.ler (vtable)` (leitor): Le vt de e[0]; aceita so vt em (VTABLE_JOGADOR, VTABLE_NPC) na linha 78.
3. `blazesbot/core/lista_de_entidades.py:84` `Entidade.jogador` (intermediario): vt == VTABLE_JOGADOR vira o campo jogador.
4. `blazesbot/core/lista_de_entidades.py:51` `Entidade.mob` (consumidor): mob exige not jogador.
5. `blazesbot/core/censo_de_mobs.py:71` `censo_de_mobs.observar` (consumidor): Filtra mobs com e.mob; jogadores ficam fora.

*Decisões que dependem dele:* Separa jogador de NPC. Se a vtable mudar (cliente atualizado), jogadores caem fora da lista (vt desconhecida e descartada) e eu/mobs somem; ler devolve lista sem eles, censo sem posicao do jogador (eu None: nao filtra distancia).

##### No FaustoBot

**`VTableGameUser`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:129` `GameOffsets.VTableGameUser` (definicao): const uint, valor comparado, não endereço lido.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:88` `EntityListReader.Read` (leitor): ReadUInt32(entity+0)==VTableGameUser => EntityKind.Player.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:8` `EntityInfo.IsPlayer` (intermediario): Kind == Player.
4. `src/MFXBot.Core/Caves/CwcBot.cs:456` `CwcBot` (consumidor): Acha o líder por nome entre jogadores (456,1063).
5. `src/MFXBot.Core/Caves/HollowBot.cs:353` `HollowBot` (consumidor): Acha líder/membro por nome (353,648).
6. `src/MFXBot.Core/Caves/PcpBot.cs:1163` `PcpBot` (consumidor): Acha membro do time por nome na lista de entidades.
7. `src/MFXBot.Core/Bot/Fairy.cs:322` `Fairy` (consumidor): Acha o membro do time como entidade Player para curar (60,322); também CombatBot 457.

*Decisões que dependem dele:* Decide quais entidades são jogadores (líder, membros do time, cura da fada, exclusão dos mobs). Se o valor mudar com patch do jogo, tudo vira Unknown: líder/membros nunca são achados (cura/follow param) e IsPlayer false deixa jogadores entrarem nos filtros de mob.

<a id="ent-04"></a>
#### ent-04 · VTABLE_NPC = VTableGameNpc

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | VTABLE_NPC | 0x00E9FE44 | — | entidade | vtable (VA) | não | **vivo**: vivo; duas definicoes independentes: VTABLE_NPC (lista_de_entidades.py:28) e VT_NPC (coleta_de_pets.py:93), ambas 0xE9FE44 |
| FaustoBot | VTableGameNpc | 0x00E9FE44 | valor 0x00E9FE44 em entidade+0 | entidade (valor de vtable em client.exe) | uint32 (valor de comparacao) | não | **vivo**: vivo (RTTI, 12/10/2026) |

**Significado**

- BlazesBot (`VTABLE_NPC`): Vtable de CGameNpc: NPC, mob, pet e fada.
- FaustoBot (`VTableGameNpc`): Vtable de CGameNpc (monstros, NPCs, pets, fadas, armadilhas), classId 156.

##### No BlazesBot

**`VTABLE_NPC`**

1. `blazesbot/core/lista_de_entidades.py:28` `VTABLE_NPC` (definicao): 0xE9FE44 CGameNpc.
2. `blazesbot/core/coleta_de_pets.py:93` `VT_NPC` (definicao): Mesma constante duplicada no cave de pets.
3. `blazesbot/core/lista_de_entidades.py:78` `lista_de_entidades.ler (vtable)` (leitor): Aceita entidade se vt e jogador ou NPC.
4. `blazesbot/core/coleta_de_pets.py:523` `coleta_de_pets.candidatos` (leitor): memoria.read_uint(obj) != VT_NPC pula entidade que nao e NPC na varredura do array ADDR_ENTITY_SCAN_BASE.
5. `blazesbot/core/coleta_de_pets.py:193` `_codigo_limpeza (x86 do cave)` (consumidor): cmp [eax], VT_NPC dentro do cave: so remove se for NPC.
6. `blazesbot/core/censo_de_mobs.py:71` `censo_de_mobs.observar` (consumidor): Mobs vem de entidades NPC sem dono.

*Decisões que dependem dele:* Em coleta_de_pets, vtable errada faz candidatos pular tudo (nenhum pet removido) e o cave tambem pula (D_PULADOS++); falha segura. Na lista, NPC com vtable diferente nao entra. Duplicacao de constante e divergencia de risco: mudar uma sem a outra.

##### No FaustoBot

**`VTableGameNpc`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:136` `GameOffsets.VTableGameNpc` (definicao): const uint de comparação.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:89` `EntityListReader.Read` (leitor): vtable==VTableGameNpc => EntityKind.Npc; também condiciona leitura de NpcOwnerId (95).
3. `src/MFXBot.Core/Memory/EntityListReader.cs:61` `EntityListReader.PetOf` (leitor): Só testa o dono em NPCs.
4. `src/MFXBot.Core/Bot/TargetFilter.cs:36` `TargetFilter.Reject` (consumidor): Recusa alvo que não é Npc.
5. `src/MFXBot.Core/Bot/GameClient.cs:71` `GameClient.Pet` (consumidor): Pet = NPC com ownerId do personagem.

*Decisões que dependem dele:* Decide o que é monstro/NPC (filtro de alvo) e o que pode ser pet. Valor desatualizado: nenhum alvo passa em TargetFilter e o pet nunca é achado (PetCare tenta invocar sem parar).

<a id="ent-05"></a>
#### ent-05 · GERENCIADOR (lista de entidades) = P_GERENTE = EntityManagerPointer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | GERENCIADOR (lista de entidades) | 0x01144BEC | — | global (gerenciador do jogo) | ponteiro (RVA 0xD44BEC) | não | **vivo**: vivo, comitado; conferido 07/11/2026 (17 entidades x 12 do entidades_vivas); portado do FaustoBot EntityListReader.cs |
| BlazesBot | P_GERENTE | 0x01144BEC | — | global (gerenciador) | ponteiro | não | **vivo**: vivo; mesmo valor que GERENCIADOR (lista_de_entidades.py:25 = 0x400000+0xD44BEC = 0x1144BEC): duas definicoes |
| FaustoBot | EntityManagerPointer | 0x01144BEC | [client+0xD44BEC] | gerenciador de entidades (estatico) | ponteiro uint32 (estatico) | não | **vivo**: vivo (12/10/2026: 5-140 entidades, ids 100% corretos) |

**Significado**

- BlazesBot (`GERENCIADOR (lista de entidades)`): [client+0xD44BEC] = gerenciador; cabeça da lista circular em +0x160.
- BlazesBot (`P_GERENTE`): Mesmo ponteiro do GERENCIADOR, usado pelo cave e por tamanho_da_arvore.
- FaustoBot (`EntityManagerPointer`): Ponteiro estático para o gerenciador de entidades (hash_map<id,entidade*> em +0x158).

##### No BlazesBot

**`GERENCIADOR (lista de entidades)`**

1. `blazesbot/core/lista_de_entidades.py:25` `GERENCIADOR` (definicao): IMAGE_BASE + 0xD44BEC = 0x01144BEC
2. `blazesbot/core/lista_de_entidades.py:66` `lista_de_entidades.ler` (leitor): gerente = memoria.read_uint(GERENCIADOR); invalido (<0x10000) => lista vazia
3. `blazesbot/core/lista_de_entidades.py:67` `lista_de_entidades.ler` (intermediario): cabeca = read_uint(gerente+CABECA_DA_LISTA) e percorre ate LIMITE_DE_NOS=4096
4. `blazesbot/core/censo_de_mobs.py:69` `censo_de_mobs.observar` (consumidor): lista=ler(memoria) -> mobs vivos (hp 100) e posicao propria; grava data/mobs/<mapa>.json a cada PASSO_DO_CENSO=5s
5. `blazesbot/core/aprendiz_de_rotas.py:187` `aprendiz_de_rotas.observar` (consumidor): chama censo_de_mobs.observar; chamado por BotContext.tick (context.py:481), ponto de toda espera de toda conta
6. `blazesbot/bot/supervisor.py:2667` `Supervisor pulso_do_time (modo APP)` (consumidor): censo_de_mobs.observar(login, memoria_do_pet)
7. `blazesbot/core/desvio_de_mobs.py:118` `desvio_de_mobs._censo (carregado por planejar, 127)` (consumidor): le o JSON do censo (nao a memoria) para planejar rota que desvia de mobs; usado em retorno_ao_spot.py:266

*Decisões que dependem dele:* Alimenta apenas o censo de mobs (dados para desvio_de_mobs na volta ao spot); decisao indireta. Gerente nulo/ilegivel: ler devolve [] (excecoes engolidas), censo nao grava, nada quebra. Inventario nao citava o caminho por BotContext.tick/aprendiz_de_rotas nem desvio_de_mobs.

**`P_GERENTE`**

1. `blazesbot/core/coleta_de_pets.py:90` `P_GERENTE` (definicao): 0x01144BEC.
2. `blazesbot/core/lista_de_entidades.py:25` `GERENCIADOR` (definicao): Mesmo endereco, constante separada.
3. `blazesbot/core/coleta_de_pets.py:190` `_codigo_limpeza (x86)` (leitor): mov ecx,[P_GERENTE]; zero -> fim.
4. `blazesbot/core/coleta_de_pets.py:502` `coleta_de_pets.tamanho_da_arvore` (leitor): memoria.read_uint(P_GERENTE).
5. `blazesbot/core/coleta_de_pets.py:503` `tamanho_da_arvore` (intermediario): Le gerente+OFF_TAMANHO_DA_ARVORE.
6. `blazesbot/bot/faxina_de_pets.py:102` `Faxina._conferir` (consumidor): Chama tamanho_da_arvore(memoria).
7. `blazesbot/bot/faxina_de_pets.py:105` `Faxina._conferir (limiar)` (consumidor): entidades<=LIMITE_DE_ENTIDADES(1000, linha 38) retorna sem limpar.

*Decisões que dependem dele:* Gerente nulo: tamanho_da_arvore devolve None e a faxina nao limpa (return em :105); no cave, ecx==0 pula para 'fim' e zera o pedido. Falha segura, mas a limpeza nunca dispara.

##### No FaustoBot

**`EntityManagerPointer`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:139` `GameOffsets.EntityManagerPointer` (definicao): ImageBase + 0x00D44BEC.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:100` `EntityListReader.Manager` (leitor): ReadUInt32; só aceita >= 0x10000, senão null.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:24` `EntityListReader.Nodes/Count` (intermediario): Sem manager devolvem vazio/null.
4. `src/MFXBot.Core/Bot/GameClient.cs:27` `GameClient.Entities` (intermediario): Cada GameClient instancia um EntityListReader.
5. `src/MFXBot.Core/Memory/EntityListReader.cs:43` `EntityListReader.Find/All/PetOf` (consumidor): Todas usam Nodes (Find 43, All 53, PetOf 56); Around 68 sem chamador.
6. `src/MFXBot.Core/Memory/TargetReader.cs:43` `TargetReader.FindEntity` (consumidor): Localiza a entidade do alvo.
7. `src/MFXBot.Core/Caves/BcBot.cs:414` `BcBot/CaveKit/CwcBot/HollowBot/PcpBot/Fairy/NpcTalker` (consumidor): Entities.All() para mobs/chefes/líder (também CK 270, CW 456/591/909, HO 353/582, PC 561/825/1088/1163, FA 56/322, NT 124).
8. `src/MFXBot.Core/Caves/DrLureBot.cs:130` `DrLureBot.FindByName` (consumidor): Entities.Nodes() para achar o chefe pelo nome.

*Decisões que dependem dele:* Decide toda a busca de mobs, chefes, líderes e do pet. Se vier nulo/<0x10000, Nodes é vazio: All() é lista vazia, Find=0, PetOf=null, Current()=null; bots acham que não há mobs/alvo e ficam em espera/retentativa.

<a id="ent-06"></a>
#### ent-06 · CABECA_DA_LISTA = EntityListHead

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CABECA_DA_LISTA | — | gerente+0x160 | gerenciador | ponteiro | não | **vivo**: vivo |
| FaustoBot | EntityListHead | — | [gerenciador]+0x160 | gerenciador de entidades | uint32 (ptr) | não | **vivo**: vivo |

**Significado**

- BlazesBot (`CABECA_DA_LISTA`): Cabeça da lista circular de nós.
- FaustoBot (`EntityListHead`): Nó-cabeça (sentinela) da lista circular do hash_map.

##### No BlazesBot

**`CABECA_DA_LISTA`**

1. `blazesbot/core/lista_de_entidades.py:26` `CABECA_DA_LISTA` (definicao): 0x160 a partir do gerente
2. `blazesbot/core/lista_de_entidades.py:67` `lista_de_entidades.ler` (leitor): cabeca = read_uint(gerente+0x160); no = read_uint(cabeca) e percorre os nos ate voltar a cabeca
3. `blazesbot/core/censo_de_mobs.py:69` `censo_de_mobs.observar` (consumidor): mesma lista de entidades
4. `blazesbot/core/aprendiz_de_rotas.py:187` `aprendiz_de_rotas.observar -> BotContext.tick` (consumidor): caminho de toda conta
5. `blazesbot/core/desvio_de_mobs.py:118` `desvio_de_mobs.planejar` (consumidor): consome o JSON gravado pelo censo

*Decisões que dependem dele:* Mesma decisao do GERENCIADOR (censo -> desvio de mobs). Cabeca invalida => lista vazia. lista_de_entidades.por_id (96) nao tem chamador.

##### No FaustoBot

**`EntityListHead`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:141` `GameOffsets.EntityListHead` (definicao): const int 0x160.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:26` `EntityListReader.Nodes` (leitor): Lê manager+0x160 como head; aborta se head<0x10000 ou leitura nula.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:29` `EntityListReader.Nodes` (intermediario): head vira ponto de parada do laço circular (node != head), cap MaxNodes=4096 (linha 30).
4. `src/MFXBot.Core/Memory/EntityListReader.cs:47` `Find / All / PetOf / DrLureBot.FindByName` (consumidor): Todos os consumidores da lista iteram Nodes() (Find 47, All 53, PetOf 60; DrLure 130).

*Decisões que dependem dele:* Decide se há lista de entidades a varrer. Head nulo/inválido: Nodes devolve vazio (sem mobs, sem alvo, sem pet). Head errado sem sentinela correta pode fazer o laço rodar até MaxNodes=4096.

<a id="ent-07"></a>
#### ent-07 · OFF_TAMANHO_DA_ARVORE = EntityListCount

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_TAMANHO_DA_ARVORE | — | gerente+0x164 | gerenciador | uint32 | não | **vivo**: vivo |
| FaustoBot | EntityListCount | — | [gerenciador]+0x164 | gerenciador de entidades | int32 | não | **vivo**: vivo, pouco usado |

**Significado**

- BlazesBot (`OFF_TAMANHO_DA_ARVORE`): Tamanho da std::map de entidades (árvore em gerente+0x158).
- FaustoBot (`EntityListCount`): Quantidade de entidades na lista.

##### No BlazesBot

**`OFF_TAMANHO_DA_ARVORE`**

1. `blazesbot/core/coleta_de_pets.py:96` `OFF_TAMANHO_DA_ARVORE` (definicao): 0x164 (gerente+0x164).
2. `blazesbot/core/coleta_de_pets.py:503` `coleta_de_pets.tamanho_da_arvore` (leitor): read_uint(gerente+0x164).
3. `blazesbot/bot/faxina_de_pets.py:102` `Faxina._conferir` (consumidor): Recebe o tamanho.
4. `blazesbot/bot/faxina_de_pets.py:105` `Faxina._conferir (decisao)` (consumidor): <=1000 nada; maior chama coleta_de_pets.limpar (linha 107).
5. `blazesbot/bot/faxina_de_pets.py:109` `Faxina._conferir (log)` (consumidor): Loga entidades > limite e o Resultado da limpeza.

*Decisões que dependem dele:* Decide se a limpeza radical roda (cada CADENCIA_DA_FAXINA=300 s por conta, linha 34). Leitura None: nao limpa; valor lixo alto: dispara limpar (que ainda filtra por candidatos).

##### No FaustoBot

**`EntityListCount`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:143` `GameOffsets.EntityListCount` (definicao): const int 0x164.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:20` `EntityListReader.Count` (leitor): ReadInt32(mgr+0x164); null se não há manager (20-21).

*Decisões que dependem dele:* Sem consumidor real: EntityListReader.Count não tem chamador no código (grep 'Entities.Count' vazio). Nenhuma decisão do bot depende; leitura nula é irrelevante.

<a id="ent-08"></a>
#### ent-08 · Nó da lista (+0 próximo, +8 id, +0xC entidade) = EntityNodeNext = EntityNodeId = EntityNodeValue

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Nó da lista (+0 próximo, +8 id, +0xC entidade) | — | +0x0,+0x8,+0xC | nó da lista | struct | não | **vivo**: vivo; conferido: struct '<I4xII' em lista_de_entidades.py:74, LIMITE_DE_NOS=4096 em :29 |
| FaustoBot | EntityNodeNext | — | no+0x0 | no da lista de entidades | uint32 (ptr) | não | **vivo**: vivo |
| FaustoBot | EntityNodeId | — | no+0x8 | no da lista de entidades | uint32 | não | **vivo**: vivo |
| FaustoBot | EntityNodeValue | — | no+0xC | no da lista de entidades | uint32 (ptr) | não | **vivo**: vivo |

**Significado**

- BlazesBot (`Nó da lista (+0 próximo, +8 id, +0xC entidade)`): Layout do nó; limite 4096 nós.
- FaustoBot (`EntityNodeNext`): Próximo nó da lista circular.
- FaustoBot (`EntityNodeId`): ID da entidade guardado no nó.
- FaustoBot (`EntityNodeValue`): Ponteiro da entidade (>=0x10000 válida).

##### No BlazesBot

**`Nó da lista (+0 próximo, +8 id, +0xC entidade)`**

1. `blazesbot/core/lista_de_entidades.py:29` `LIMITE_DE_NOS` (definicao): Teto de 4096 nos por varredura.
2. `blazesbot/core/lista_de_entidades.py:26` `CABECA_DA_LISTA` (definicao): gerente+0x160 = cabeca da lista circular.
3. `blazesbot/core/lista_de_entidades.py:74` `lista_de_entidades.ler (no)` (leitor): struct.unpack_from('<I4xII') de 0x10 bytes: +0 proximo, +8 id, +0xC endereco da entidade.
4. `blazesbot/core/lista_de_entidades.py:71` `lista_de_entidades.ler (laco)` (intermediario): Para quando no==cabeca ou no<0x10000; entidade so lida se end>=0x10000 (linha 75).
5. `blazesbot/core/lista_de_entidades.py:83` `Entidade(id, endereco)` (intermediario): Guarda ident e end no dataclass Entidade.
6. `blazesbot/core/censo_de_mobs.py:54` `censo_de_mobs.observar` (intermediario): Chama lista_de_entidades.ler (linha 69) a cada PASSO_DO_CENSO=5 s por conta.
7. `blazesbot/core/aprendiz_de_rotas.py:187` `aprendiz_de_rotas.observar` (intermediario): Repassa o censo no mesmo ponto de toda espera (BotContext.tick, context.py:481).
8. `blazesbot/bot/context.py:481` `BotContext.tick -> aprendiz_de_rotas.observar` (consumidor): Dispara a leitura em toda espera de toda conta.
9. `blazesbot/bot/supervisor.py:2667` `supervisor (tick da conta) -> censo_de_mobs.observar` (consumidor): Segundo ponto de disparo, com memoria_do_pet.
10. `blazesbot/core/censo_de_mobs.py:70` `censo_de_mobs.observar (mobs/eu)` (consumidor): Acha a entidade eu (e.eu) e filtra e.mob com hp_pct==100 e (x,y) longe de mim; grava data/mobs/<mapa>.json via _gravar (linha 103).
11. `blazesbot/core/desvio_de_mobs.py:118` `desvio_de_mobs._censo` (consumidor): Le o JSON do censo; usado por retorno_ao_spot (importa desvio_de_mobs, linha 26) para desviar rota de mobs.
12. `blazesbot/core/lista_de_entidades.py:96` `lista_de_entidades.por_id` (consumidor): Busca por id lendo a lista inteira; sem chamador no codigo (grep em blazesbot/).

*Decisões que dependem dele:* Define quais entidades existem para o censo de mobs (e portanto o desvio de mobs na rota). Leitura falhando ou no invalido: ler devolve [] (except em :92) e o censo grava nada novo; sem excecao propagada. Se a lista passar de 4096 nos, trunca silenciosamente.

##### No FaustoBot

**`EntityNodeNext`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:144` `GameOffsets.EntityNodeNext` (definicao): const int 0x0.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:29` `EntityListReader.Nodes (head)` (leitor): ReadUInt32(head+0) = primeiro nó; se falhar usa head (o laço não executa).
3. `src/MFXBot.Core/Memory/EntityListReader.cs:38` `EntityListReader.Nodes (nós)` (leitor): BitConverter.ToUInt32(raw, 0) avança ao próximo nó, dentro do bloco de 0x10 bytes já lido.
4. `src/MFXBot.Core/Memory/EntityListReader.cs:47` `Find/All/PetOf` (consumidor): Consomem a sequência de nós para varrer entidades.

*Decisões que dependem dele:* Decide o percurso da lista. Se a leitura do nó falha (ReadBytes null) o laço termina (yield break, linha 33); ponteiro inválido (<0x10000) ou voltando ao head encerra a varredura, resultado parcial.

**`EntityNodeId`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:145` `GameOffsets.EntityNodeId` (definicao): const int 0x8.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:34` `EntityListReader.Nodes` (leitor): ToUInt32(raw, 8) do bloco de 0x10 bytes do nó.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:47` `EntityListReader.Find` (intermediario): Compara nodeId com o id procurado, sem ler a entidade.
4. `src/MFXBot.Core/Memory/TargetReader.cs:43` `TargetReader.FindEntity` (consumidor): Acha o endereço do alvo por id.
5. `src/MFXBot.Core/Memory/EntityListReader.cs:53` `EntityListReader.All / PetOf / DrLureBot` (consumidor): id do nó passado a Read como knownId (53, 63; DrLureBot 134); por isso EntityId+0x08 (ER 82) não é lido.

*Decisões que dependem dele:* Decide qual entidade corresponde ao TargetId e fornece o id das EntityInfo. Leitura do nó falhando termina a varredura: Find devolve 0 e o alvo fica como null.

**`EntityNodeValue`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:146` `GameOffsets.EntityNodeValue` (definicao): const int 0xC.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:35` `EntityListReader.Nodes` (leitor): ToUInt32(raw, 0xC); só devolve (id, endereço) se >= 0x10000 (36-37).
3. `src/MFXBot.Core/Memory/EntityListReader.cs:47` `EntityListReader.Find/All/PetOf` (intermediario): Repassam o endereço.
4. `src/MFXBot.Core/Memory/EntityListReader.cs:80` `EntityListReader.Read` (consumidor): Todas as leituras de campo da entidade usam esse endereço como base (id, posição, nome, HP, vtable...).
5. `src/MFXBot.Core/Memory/TargetReader.cs:43` `TargetReader / DrLureBot` (consumidor): Endereço do alvo guardado em cache (TargetReader 12-13, 42-44); DrLureBot 134 lê a entidade do chefe.

*Decisões que dependem dele:* Decide o endereço-base de qualquer entidade lida. Nós com ponteiro inválido são pulados (não retornam); sem endereço válido nenhum mob/alvo é visto.

<a id="ent-09"></a>
#### ent-09 · EntityVTable

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | EntityVTable | — | +0x00 | entidade | uint32 | não | **vivo**: vivo (RTTI) |

**Significado**

- FaustoBot (`EntityVTable`): Ponteiro de vtable identifica o tipo (RTTI).

##### No FaustoBot

**`EntityVTable`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:127` `GameOffsets.EntityVTable` (definicao): const int 0x00.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:86` `EntityListReader.Read` (leitor): Lê entidade+0 e faz switch em VTableGameUser/VTableGameNpc, senão Unknown (86-91).
3. `src/MFXBot.Core/Memory/EntityListReader.cs:61` `EntityListReader.PetOf` (leitor): Compara entidade+0 com VTableGameNpc para filtrar NPCs.
4. `src/MFXBot.Core/Memory/EntityListReader.cs:6` `EntityInfo.Kind/IsPlayer` (consumidor): Kind propagado; IsPlayer = Kind==Player (linha 8).
5. `src/MFXBot.Core/Bot/TargetFilter.cs:36` `TargetFilter.Reject` (consumidor): Recusa alvo cujo Kind != Npc ('não é monstro').
6. `src/MFXBot.Core/Bot/Fairy.cs:60` `Fairy/CombatBot/CwcBot/etc.` (consumidor): Busca de membro/líder por Kind==Player (Fairy 60; CombatBot 457 via IsPlayer).

*Decisões que dependem dele:* Decide jogador x NPC (filtro de alvo, busca de líder/membro, exclusão de jogadores dos mobs). Leitura nula ou vtable desconhecida cai em Unknown: TargetFilter recusa o alvo, IsPlayer fica false.

<a id="ent-10"></a>
#### ent-10 · EntityListReset Address (area 0x48 bytes)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | EntityListReset Address (area 0x48 bytes) | 0x0107C710 | [client+0xC7C710] | client.exe (array estatico de criaturas visiveis) | bloco de 0x48 bytes (18 dwords) zerado | sim | **vivo**: vivo como escrita autorizada 25/10/2026; so no clique do usuario |

**Significado**

- FaustoBot (`EntityListReset Address (area 0x48 bytes)`): Array estatico de ponteiros de criaturas visiveis; zerado no Force Reset.

##### No FaustoBot

**`EntityListReset Address (area 0x48 bytes)`**

1. `src/MFXBot.Core/Memory/EntityListReset.cs:15` `EntityListReset.Address` (definicao): const long ImageBase+0xC7C710.
2. `src/MFXBot.Core/Memory/EntityListReset.cs:16` `EntityListReset.Length` (definicao): const int 0x48.
3. `src/MFXBot.Core/Memory/EntityListReset.cs:19` `EntityListReset.Clear` (leitor): Nao le: abre processo com VM_OPERATION|VM_WRITE (:21), lanca Win32Exception se falhar, e escreve 4 zeros por WriteProcessMemory em 18 passos (:28-29).
4. `src/MFXBot.App/UiBridge.cs:424` `UiBridge (case drForceReset)` (consumidor): No clique do botao: true -> Info 'Game's entity list cleared'; false -> Warn; Win32Exception capturada abaixo.

*Decisões que dependem dele:* Unica decisao e do usuario (botao Force Reset do DR Lure); nenhum valor lido. Escrita falha: Warn 'nem todas as escritas funcionaram'; processo nao abre: excecao capturada em UiBridge. Nenhum outro consumidor.

<a id="ent-11"></a>
#### ent-11 · ADDR_ENTITY_SCAN_BASE

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_ENTITY_SCAN_BASE | 0x0107C6B0 | — | global (tabela de entidades) | array de ponteiros | não | **vivo**: vivo e parcial: completa com regiões quentes (2.481/2.481); termina em 0x0107CEB0 |

**Significado**

- BlazesBot (`ADDR_ENTITY_SCAN_BASE`): Array de 512 ponteiros para entidades, transitório; acerta 62% sozinho.

##### No BlazesBot

**`ADDR_ENTITY_SCAN_BASE`**

1. `blazesbot/core/memory.py:474` `ADDR_ENTITY_SCAN_BASE` (definicao): 0x0107C6B0; tabela de LIMITE_DE_ENTIDADES ponteiros uint32
2. `blazesbot/core/memory.py:1536` `Memory._procurar_entidade` (leitor): varre slots comparando obj+OFF_ENTITY_ID com alvo_id; na falha semeia (1549) e usa regioes quentes
3. `blazesbot/core/memory.py:1593` `Memory.semear_regioes_quentes` (leitor): le todos os slots para aprender regioes do heap
4. `blazesbot/core/memory.py:1817` `Memory.entidades_vivas` (leitor): le slots, valida nivel/HP/posicao e ordena por distancia
5. `blazesbot/core/coleta_de_pets.py:520` `coleta_de_pets` (leitor): varre ate SLOTS_DO_ARRAY=16384 (126), NAO LIMITE_DE_ENTIDADES
6. `blazesbot/core/target_hybrid.py:605` `_esta_na_janela_varrida` (leitor): diagnostico: em que slot existe ponteiro para obj
7. `blazesbot/core/memory.py:1767` `Memory.alvo_atual` (intermediario): chama _procurar_entidade so quando obj em cache nao confere
8. `blazesbot/bot/combate.py:1212` `CombatEngine nome da entidade` (consumidor): entidades_vivas() para achar nome do obj
9. `blazesbot/core/loot_do_boss.py:107` `core/loot_do_boss` (consumidor): cadaveres de bosses; tambem sonda_da_entrada 56, vizinhanca 63/83, mira_por_nome 41, Memory 1880
10. `blazesbot/core/diagnostico_do_alvo.py:24` `diagnostico_do_alvo` (consumidor): chama _procurar_entidade para explicar alvo vazio

*Decisões que dependem dele:* Decide achar a struct do alvo (HP/nome/nivel/pos), lista de vizinhos/cadaveres/mira por nome. Falha/nula: alvo_atual devolve None ('nao tenho mob'); entidades_vivas devolve lista vazia; o array sozinho acerta 62%, regioes quentes cobrem o resto.

<a id="ent-12"></a>
#### ent-12 · LIMITE_DE_ENTIDADES

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | LIMITE_DE_ENTIDADES | — | — | global (tabela de entidades) | constante 512 | não | **vivo**: vivo |

**Significado**

- BlazesBot (`LIMITE_DE_ENTIDADES`): Quantos slots varrer (512).

##### No BlazesBot

**`LIMITE_DE_ENTIDADES`**

1. `blazesbot/core/memory.py:473` `LIMITE_DE_ENTIDADES` (definicao): 512
2. `blazesbot/core/memory.py:1535` `Memory._procurar_entidade / semear / entidades_vivas (default)` (leitor): range(LIMITE_DE_ENTIDADES) (1535, 1592, 1801)
3. `blazesbot/core/target_hybrid.py:604` `_esta_na_janela_varrida` (consumidor): range(LIMITE_DE_ENTIDADES)
4. `blazesbot/core/diagnostico_do_alvo.py:26` `diagnostico_do_alvo` (consumidor): mensagem 'array de N'
5. `blazesbot/bot/faxina_de_pets.py:38` `faxina_de_pets.LIMITE_DE_ENTIDADES (homonimo, 1000)` (consumidor): OUTRA constante, nao importa a de memory

*Decisões que dependem dele:* Teto de slots varridos; slot alem de 511 nunca e visto. Constante sem leitura de memoria: nao falha. Cuidado: faxina_de_pets tem homonimo com valor 1000 (nao e o mesmo).

### Time

<a id="tim-01"></a>
#### tim-01 · ADDR_TEAM = TeamPointer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_TEAM | 0x0106D388 | — | global (time) | ponteiro estático | não | **vivo**: vivo desde 31/08/2026, provado em 6 clientes |
| FaustoBot | TeamPointer | 0x01145250 | [client+0xD45250] | time (estatico) | ponteiro uint32 (estatico) | não | **vivo**: vivo (12/10/2026: Tsuki65+Lifeweaver, FausTOP+StellarDROP) |

**Significado**

- BlazesBot (`ADDR_TEAM`): ADDR_TEAM_SIZE+0x60: ponteiro da struct do time.
- FaustoBot (`TeamPointer`): Ponteiro estático para a estrutura com a lista de membros do time.

##### No BlazesBot

**`ADDR_TEAM`**

1. `blazesbot/core/memory.py:410` `ADDR_TEAM` (definicao): ADDR_TEAM_SIZE + 0x60 = 0x0106D388
2. `blazesbot/core/memory.py:2106` `Memory.tamanho_do_time` (leitor): base = read_int(ADDR_TEAM); None/0 devolve None
3. `blazesbot/core/memory.py:2128` `Memory.time_do_jogo` (leitor): base = read_int(ADDR_TEAM) para os nomes
4. `blazesbot/core/memory.py:2162` `Memory.vida_do_time` (leitor): base = read_int(ADDR_TEAM) para nome e hp
5. `blazesbot/core/memory.py:2184` `Memory.companheiros_de_time` (intermediario): time_do_jogo menos o proprio nome
6. `blazesbot/bot/supervisor.py:2040` `Supervisor._time_desfeito_no_jogo` (consumidor): quantos<=1 => time desfeito no jogo; excecao/None => False
7. `blazesbot/bot/aceitador_de_convite.py:361` `InviteAcceptor.check_and_accept` (consumidor): tamanho>1 confirma ACEITO e consome o convite; None encerra apos MAX_CLIQUES_DE_ACEITE
8. `blazesbot/bot/time_do_app.py:235` `time_do_app._convidar` (consumidor): so para log do tamanho quando o nick entra
9. `blazesbot/bot/team.py:298` `TeamService.team_size` (consumidor): primeira fonte do tamanho do time
10. `blazesbot/bot/app/afericao_do_aliado.py:164` `afericao_do_aliado` (consumidor): ferramenta de afericao imprime o tamanho
11. `blazesbot/bot/time_do_app.py:126` `time_do_app._nicks_no_time` (consumidor): nomes presentes decidem se o convidado entrou
12. `blazesbot/bot/supervisor.py:1547` `Supervisor._slot_do_nick_no_painel` (consumidor): indice do companheiro na lista = slot clicavel do painel
13. `blazesbot/bot/fada_montagem.py:261` `fada_montagem.rodar_a_fada` (consumidor): injeta companheiros_de_time (261) e vida_do_time (262) na Fada

*Decisões que dependem dele:* Decide time desfeito, confirmacao de convite aceito, ordem/slot de cura da Fada. Ponteiro nulo ou ilegivel: tamanho_do_time/time_do_jogo/vida_do_time devolvem None (nao sei); chamadores caem para a imagem do painel ou encerram o convite apos o teto de cliques. Confirmado vivo em 6 clientes.

##### No FaustoBot

**`TeamPointer`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): ImageBase + 0x00D45250.
2. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (leitor): ReadUInt32; exige >=0x10000, senão devolve lista vazia.
3. `src/MFXBot.Core/Memory/TeamReader.cs:55` `TeamReader.Size` (leitor): Mesma leitura; devolve null se ponteiro inválido (56).
4. `src/MFXBot.Core/Bot/GameClient.cs:28` `GameClient.Team` (intermediario): Instancia o TeamReader do cliente.
5. `src/MFXBot.Core/Bot/TeamBuilder.cs:56` `TeamBuilder (convite/aceite/saída)` (consumidor): Team.Size em laços de espera (56-84,112-161,346-523); Members em 442.
6. `src/MFXBot.Core/Bot/CombatBot.cs:242` `CombatBot` (consumidor): Size>0 habilita FocusLeader (242,271) e convite/aceite (433,439); Members em 452.
7. `src/MFXBot.Core/Caves/BcBot.cs:274` `BcBot / CaveKit / CwcBot / HhBot / PcpBot / HollowBot / Fairy / UiBridge` (consumidor): Size e Members (BcBot 274,1061,1085,1094,1254-1307; CK 741,776; CW 1114,1218; HH 227,633-719; PC 234,685; HO 707; Fairy 57,337; UI 856).

*Decisões que dependem dele:* Decide se o personagem está em time, quem são os membros, convite/aceite/saída, líder e cura da fada. Ponteiro inválido: Size null (tratado como 0 via '?? 0') e Members vazia: o bot age como sem time e tenta montar/aceitar time ou segue sem líder.

<a id="tim-02"></a>
#### tim-02 · OFF_TAMANHO_DO_TIME / OFF_TEAM_SIZE = TeamSize

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_TAMANHO_DO_TIME / OFF_TEAM_SIZE | — | [ADDR_TEAM] +0x3D8 | struct do time | int32 | não | **vivo**: vivo; faixa 0..8 aceita em tamanho_do_time e 0..5 no seletor de team_size |
| FaustoBot | TeamSize | — | [team]+0x3D8 | estrutura do time | uint32 | não | **vivo**: vivo (11 clientes) |

**Significado**

- BlazesBot (`OFF_TAMANHO_DO_TIME / OFF_TEAM_SIZE`): Tamanho do time contando o próprio personagem.
- FaustoBot (`TeamSize`): Quantidade de membros (0 sem time); lista de membros fica velha em quem saiu, este valor não.

##### No BlazesBot

**`OFF_TAMANHO_DO_TIME / OFF_TEAM_SIZE`**

1. `blazesbot/core/memory.py:415` `OFF_TAMANHO_DO_TIME` (definicao): 0x3D8; duplicado por OFF_TEAM_SIZE (460) = 0x3D8
2. `blazesbot/core/memory.py:2109` `Memory.tamanho_do_time` (leitor): read_int(base+0x3D8); fora de 0..8 devolve None
3. `blazesbot/core/memory.py:2131` `Memory.time_do_jogo` (leitor): tamanho para o laco de membros
4. `blazesbot/core/memory.py:2165` `Memory.vida_do_time` (leitor): tamanho; fora de 0..8 None; 0 devolve []
5. `blazesbot/core/memory.py:460` `OFF_TEAM_SIZE` (definicao): mesma constante 0x3D8 para o seletor antigo
6. `blazesbot/core/memory.py:2086` `Memory._valor_team_size` (leitor): resolve(base,[OFF_TEAM_SIZE]) via seletor (plausivel 0..5)
7. `blazesbot/bot/supervisor.py:2040` `Supervisor._time_desfeito_no_jogo` (consumidor): quantos<=1 => time desfeito no jogo; excecao/None => False
8. `blazesbot/bot/aceitador_de_convite.py:361` `InviteAcceptor.check_and_accept` (consumidor): tamanho>1 confirma ACEITO e consome o convite; None encerra apos MAX_CLIQUES_DE_ACEITE
9. `blazesbot/bot/time_do_app.py:235` `time_do_app._convidar` (consumidor): so para log do tamanho quando o nick entra
10. `blazesbot/bot/team.py:298` `TeamService.team_size` (consumidor): primeira fonte do tamanho do time

*Decisões que dependem dele:* Mesmo consumidor do ADDR_TEAM: decide time desfeito/confirmacao. Duas constantes iguais coexistem (OFF_TAMANHO_DO_TIME faixa 0..8; OFF_TEAM_SIZE faixa 0..5 pelo seletor). Leitura fora de faixa vira None.

##### No FaustoBot

**`TeamSize`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:175` `GameOffsets.TeamSize` (definicao): const int 0x3D8.
2. `src/MFXBot.Core/Memory/TeamReader.cs:55` `TeamReader.Size` (leitor): ReadInt32(table+0x3D8) com table>=0x10000, senão null.
3. `src/MFXBot.Core/Memory/TeamReader.cs:12` `TeamReader.Members` (leitor): Exige size>0, senão lista vazia; limita o laço a members.Count<size (18).
4. `src/MFXBot.Core/Memory/TeamReader.cs:23` `TeamReader.Members (último slot)` (intermediario): No 5º slot o campo MemberMarker (+0x7C) coincide com TeamSize; marcador é ignorado no último slot (25-27).
5. `src/MFXBot.Core/Bot/TeamBuilder.cs:56` `TeamBuilder` (consumidor): Espera tamanho esperado (56-84), ações de convite/aceite/saída (112-161,346-523).
6. `src/MFXBot.Core/Bot/CombatBot.cs:242` `CombatBot SetUpFocusLeader / FollowLeader` (consumidor): Size<=0 => sem líder (242,271); UiBridge.FollowLeader 856 sai com 'sem time'.

*Decisões que dependem dele:* Decide convite/aceite/saída de time, Focus Leader Target e seguir líder. Leitura nula: Size null => '?? 0' = sem time; Members vazia; bot tenta montar/entrar em time ou segue sem líder.

<a id="tim-03"></a>
#### tim-03 · OFF_PRIMEIRO_MEMBRO = TeamFirstMember

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_PRIMEIRO_MEMBRO | — | [ADDR_TEAM] +0x144 | struct do time | string | não | **vivo**: vivo |
| FaustoBot | TeamFirstMember | — | [team]+0x13C | estrutura do time | offset de array | não | **vivo**: vivo |

**Significado**

- BlazesBot (`OFF_PRIMEIRO_MEMBRO`): Nome do 1º membro; os nomes seguem passo uniforme.
- FaustoBot (`TeamFirstMember`): Início do 1º membro (líder primeiro); cada membro 0x88 bytes, até 5.

##### No BlazesBot

**`OFF_PRIMEIRO_MEMBRO`**

1. `blazesbot/core/memory.py:416` `OFF_PRIMEIRO_MEMBRO` (definicao): 0x144
2. `blazesbot/core/memory.py:2138` `Memory.time_do_jogo` (leitor): endereco = base + 0x144 + i*PASSO; read_string_direct do nome
3. `blazesbot/core/memory.py:2172` `Memory.vida_do_time` (leitor): inicio = base + 0x144 + i*PASSO; nome e hp
4. `blazesbot/core/memory.py:2184` `Memory.companheiros_de_time` (intermediario): filtra o proprio nome
5. `blazesbot/bot/time_do_app.py:126` `time_do_app._nicks_no_time` (consumidor): confirma entrada do convidado pelo nome
6. `blazesbot/bot/supervisor.py:1547` `Supervisor._slot_do_nick_no_painel` (consumidor): slot do retrato clicavel
7. `blazesbot/bot/fada_montagem.py:261` `fada_montagem.rodar_a_fada` (consumidor): Fada usa os nomes para achar a vitima

*Decisões que dependem dele:* Nome do membro decide quem esta no time, o slot de clique e o alvo da Fada. Nome vazio ou fora do regex ^[\w'\- ]+$ interrompe a leitura (lista truncada, nao erro).

##### No FaustoBot

**`TeamFirstMember`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember` (definicao): const int 0x13C.
2. `src/MFXBot.Core/Memory/TeamReader.cs:20` `TeamReader.Members` (leitor): entry = table + 0x13C + i*0x88; lê nome (21), MaxHp/MaxMp/X/Y (30-35) e marcador (27).
3. `src/MFXBot.Core/Memory/TeamReader.cs:29` `TeamReader.Members()` (consumidor): Devolve TeamMember (nome, MaxHp, MaxMp, X, Y) a Fairy 57, CombatBot 452, TeamBuilder 442, BcBot 1094/1256/1307, CaveKit 741/776, HhBot 652, PcpBot 685.

*Decisões que dependem dele:* Decide quem é o líder e os membros (nome, HP máx, posição). Leitura nula de nome/marcador faz o slot ser pulado: lista incompleta; líder não achado => Focus Leader/cura não agem.

<a id="tim-04"></a>
#### tim-04 · PASSO_ENTRE_MEMBROS = TeamMemberSize

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | PASSO_ENTRE_MEMBROS | — | passo 0x88 (constante PASSO_ENTRE_MEMBROS) | struct do time | passo | não | **vivo**: vivo |
| FaustoBot | TeamMemberSize | — | 0x88 | estrutura do time | constante int | não | **vivo**: vivo |

**Significado**

- BlazesBot (`PASSO_ENTRE_MEMBROS`): Passo entre membros (0x144, 0x1CC, 0x254, 0x2DC).
- FaustoBot (`TeamMemberSize`): Stride de cada membro = 0x88.

##### No BlazesBot

**`PASSO_ENTRE_MEMBROS`**

1. `blazesbot/core/memory.py:417` `PASSO_ENTRE_MEMBROS` (definicao): 0x88 entre blocos (0x144,0x1CC,0x254,0x2DC)
2. `blazesbot/core/memory.py:426` `MAXIMO_DE_MEMBROS_LIDOS` (definicao): 5, teto do laco
3. `blazesbot/core/memory.py:2137` `Memory.time_do_jogo` (leitor): range(min(tamanho,5)) e i*PASSO (2138)
4. `blazesbot/core/memory.py:2171` `Memory.vida_do_time` (leitor): idem (2172)
5. `blazesbot/bot/time_do_app.py:126` `time_do_app/supervisor/fada_montagem` (consumidor): mesmos consumidores dos nomes e das vidas

*Decisões que dependem dele:* Passo errado desalinharia todos os membros apos o 1o; a leitura pararia no regex do nome (lista truncada). Sem consumidor proprio fora de time_do_jogo/vida_do_time.

##### No FaustoBot

**`TeamMemberSize`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:172` `GameOffsets.TeamMemberSize` (definicao): const int 0x88.
2. `src/MFXBot.Core/Memory/TeamReader.cs:20` `TeamReader.Members` (leitor): Multiplicador i * 0x88 no cálculo do endereço do membro.
3. `src/MFXBot.Core/Memory/TeamReader.cs:29` `TeamReader.Members()` (consumidor): Posição de cada TeamMember lida a partir da entrada.

*Decisões que dependem dele:* Constante estrutural, não lida da memória; não há falha de leitura. Valor errado deslocaria todos os membros (nomes/marcadores errados => Members vazia ou incorreta).

<a id="tim-05"></a>
#### tim-05 · OFF_MEMBRO_HP = MemberMaxHp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MEMBRO_HP | — | membro +0x34 | bloco de membro do time | int32 | não | **vivo**: é o HP MÁXIMO, CONFIRMADO em 06/12/2026 (7 membros, 3 contas: igual ao 11º retorno do `uiTeamGetMemberInfo`, o HP_MAX, com o 10º, a vida atual, menor: 4574 de 5862). Vida atual: pelo Lua (`core/time_pelo_jogo`, `docs/LUA-DO-CLIENTE.md`) |
| FaustoBot | MemberMaxHp | — | membro+0x3C | membro do time | int32 | não | **vivo**: vivo na leitura, sem consumidor real |

**Significado**

- BlazesBot (`OFF_MEMBRO_HP`): é o HP MÁXIMO, não o atual (medido 06/12/2026 contra o Lua no mesmo instante).
- FaustoBot (`MemberMaxHp`): int: HP maximo do membro.

##### No BlazesBot

**`OFF_MEMBRO_HP`**

1. `blazesbot/core/memory.py:450` `OFF_MEMBRO_HP` (definicao): 0x34 dentro do bloco do membro (suspeito: HP MAXIMO)
2. `blazesbot/core/memory.py:2176` `Memory.vida_do_time` (leitor): read_int(inicio+0x34); fora de 0..10_000_000 vira None
3. `blazesbot/bot/fada_montagem.py:262` `fada_montagem.rodar_a_fada` (intermediario): injeta vida_do_time na Fada
4. `blazesbot/bot/fada.py:744` `Fada._vida_do_companheiro` (leitor): acha o membro por nome e devolve hp
5. `blazesbot/bot/fada.py:770` `Fada._pct_do_companheiro` (intermediario): pct = hp*100/max_hp do mural (max publicado pela vitima)
6. `blazesbot/bot/fada.py:754` `Fada._quanto_de_vida` (consumidor): reserva: so usada se a vitima nao anunciou o proprio hp no mural; alimenta a decisao de curar (668, 697)

*Decisões que dependem dele:* Decide se a Fada cura e se a cura fez efeito, MAS so como reserva do que a vitima publica no mural. Como o campo parece ser o MAXIMO, pct tende a 100% e a Fada concluiria 'ja esta cheio' sem curar. Divergencia: docstring de fada.py:_pct_do_companheiro diz que a memoria traz o HP ATUAL, o oposto de memory.py. Leitura None: _quanto_de_vida devolve None e a Fada cai no anunciado.

##### No FaustoBot

**`MemberMaxHp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:178` `GameOffsets.MemberMaxHp` (definicao): const int 0x3C.
6. `src/MFXBot.Core/Memory/TeamReader.cs:32` `TeamReader.Members` (leitor): ReadInt32(entry+offset) ?? 0 vai para TeamMember.MaxHp.
7. `src/MFXBot.Core/Memory/TeamReader.cs:3` `TeamMember (record)` (intermediario): Propriedade MaxHp do record, preenchida e nunca lida.

*Decisões que dependem dele:* Sem consumidor real: grep em src inteiro nao acha leitura de TeamMember.MaxHp fora do construtor; so MaxHpOf (TeamReader.cs:60) le, e MaxHpOf nao tem chamador. Leitura falha vira 0, sem efeito em nenhuma decisao.

<a id="tim-06"></a>
#### tim-06 · OFF_MEMBRO_MANA_MAXIMA = MemberMaxMp

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MEMBRO_MANA_MAXIMA | — | membro +0x3C | bloco de membro do time | int32 | não | **ver texto**: sem uso; medida em 31/08/2026 (5534 baseMana). Linha real 451 (inventario dizia ~457). |
| FaustoBot | MemberMaxMp | — | membro+0x44 | membro do time | int32 | não | **vivo**: vivo na leitura, sem consumidor real |

**Significado**

- BlazesBot (`OFF_MEMBRO_MANA_MAXIMA`): Mana máxima do membro (par do +0x34).
- FaustoBot (`MemberMaxMp`): int: MP maximo do membro.

##### No BlazesBot

**`OFF_MEMBRO_MANA_MAXIMA`**

1. `blazesbot/core/memory.py:451` `OFF_MEMBRO_MANA_MAXIMA` (definicao): 0x3C; definida e nunca referenciada (grep em blazesbot, main.py e tests)

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este offset; nenhuma decisao depende. Falha de leitura nao se aplica.

##### No FaustoBot

**`MemberMaxMp`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:179` `GameOffsets.MemberMaxMp` (definicao): const int 0x44.
6. `src/MFXBot.Core/Memory/TeamReader.cs:33` `TeamReader.Members` (leitor): ReadInt32(entry+offset) ?? 0 vai para TeamMember.MaxMp.
7. `src/MFXBot.Core/Memory/TeamReader.cs:3` `TeamMember (record)` (intermediario): Propriedade MaxMp do record, preenchida e nunca lida.

*Decisões que dependem dele:* Sem consumidor real: grep em src inteiro nao acha leitura de TeamMember.MaxMp fora do construtor. Leitura falha vira 0, sem efeito em nenhuma decisao.

<a id="tim-07"></a>
#### tim-07 · TeamMaxMembers

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | TeamMaxMembers | — | 5 | estrutura do time | constante int | não | **vivo**: vivo |

**Significado**

- FaustoBot (`TeamMaxMembers`): Máximo de membros = 5.

##### No FaustoBot

**`TeamMaxMembers`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:173` `GameOffsets.TeamMaxMembers` (definicao): const int 5.
2. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (limite do laço)` (leitor): i < TeamMaxMembers.
3. `src/MFXBot.Core/Memory/TeamReader.cs:25` `TeamReader.Members (último slot)` (leitor): lastSlot = i == TeamMaxMembers-1: ignora o marcador por coincidir com TeamSize.
4. `src/MFXBot.Core/Memory/TeamReader.cs:27` `TeamReader.Members()` (consumidor): Decide se o slot passa na verificação do marcador.

*Decisões que dependem dele:* Constante estrutural, sem falha de leitura. Valor errado quebraria a detecção do 5º membro (nunca listado).

<a id="tim-08"></a>
#### tim-08 · MemberName

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | MemberName | — | membro+0x08 | membro do time | std::string | não | **vivo**: vivo (corrigido 27/10/2026 p/ nomes de 16 letras) |

**Significado**

- FaustoBot (`MemberName`): std::string do nome (texto +0, tamanho +0x10, capacidade +0x14); cap>=16 -> +0 e ponteiro.

##### No FaustoBot

**`MemberName`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:177` `GameOffsets.MemberName` (definicao): const int 0x08.
6. `src/MFXBot.Core/Memory/TeamReader.cs:21` `TeamReader.Members -> ReadName` (leitor): Chama ReadName(entry+0x08).
7. `src/MFXBot.Core/Memory/TeamReader.cs:45` `TeamReader.ReadName` (leitor): Le tamanho (+0x10, 1..64) e cap (+0x14); cap<16 le inline ate 15 chars (:50); cap>=16 segue ponteiro +0 (:51); leitura invalida cai em ReadString(at,16) (:48).
8. `src/MFXBot.Core/Memory/TeamReader.cs:26` `TeamReader.Members (filtro)` (intermediario): Descarta nome vazio ou repetido (seen.Add); vira TeamMember.Name (:29-31).
9. `src/MFXBot.Core/Memory/TeamReader.cs:59` `TeamReader.MaxHpOf` (consumidor): Compara Name com o pedido; sem nenhum chamador no codigo.
10. `src/MFXBot.Core/Bot/CombatBot.cs:452` `CombatBot.UseLeaderPosition` (consumidor): Pega o lider (1o membro ou o nomeado) por Name para achar a entidade e usar a posicao dele como spot.
11. `src/MFXBot.Core/Bot/Fairy.cs:57` `Fairy.PartyOf` (consumidor): Lista colegas de time (sem o proprio) pelo Name e casa com entidades Player proximas.
12. `src/MFXBot.Core/Bot/TeamBuilder.cs:442` `TeamBuilder.InTeamWith` (consumidor): Any(Name == nome): confere se alguem esta no time.
13. `src/MFXBot.Core/Caves/BcBot.cs:1094` `BcBot.HasMember` (consumidor): Confere se o reseter entrou no time pelo Name.
14. `src/MFXBot.Core/Caves/BcBot.cs:1256` `BcBot.ReseterLoop` (consumidor): Le Members(); usa members[0].Name como lider (:1271) e members.Count (:1308).
15. `src/MFXBot.Core/Caves/CaveKit.cs:741` `CaveKit.MakeTeam` (consumidor): Members() para saber se e lider (team[0].Name == client.Name) e dissolver; tambem :776 InTeamWith.
16. `src/MFXBot.Core/Caves/PcpBot.cs:685` `PcpBot (StaggerDelay, linha 683)` (consumidor): Members() do time para a logica de espera escalonada do PCP.
17. `src/MFXBot.Core/Caves/HhBot.cs:652` `HhBot.MakeTeam` (consumidor): Any(Name == parceiro): ja esta com o parceiro? senao sai, refaz block list e convida.

*Decisões que dependem dele:* Decide quem esta no time, quem e o lider, se o reseter/parceiro entrou e quem e Party da fada. Leitura falha: nome vazio, membro descartado; Members() fica sem o membro, o bot acha que ele nao entrou (reconvida, sai do time, ou nao acha o lider). Inventario subcontou os consumidores: alem de Fairy:57, CombatBot:452, TeamBuilder:442 e MaxHpOf, tambem BcBot 1094/1256/1307, CaveKit 741/776, PcpBot 685, HhBot 652.

<a id="tim-09"></a>
#### tim-09 · MemberX

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | MemberX | — | membro+0x5C | membro do time | int32 | não | **vivo**: vivo na leitura, sem consumidor real |

**Significado**

- FaustoBot (`MemberX`): int: X do membro (bruto).

##### No FaustoBot

**`MemberX`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:180` `GameOffsets.MemberX` (definicao): const int 0x5C.
6. `src/MFXBot.Core/Memory/TeamReader.cs:34` `TeamReader.Members` (leitor): ReadInt32(entry+offset) ?? 0 vai para TeamMember.X.
7. `src/MFXBot.Core/Memory/TeamReader.cs:3` `TeamMember (record)` (intermediario): Propriedade X do record, preenchida e nunca lida.

*Decisões que dependem dele:* Sem consumidor real: grep em src inteiro nao acha leitura de TeamMember.X fora do construtor. Leitura falha vira 0, sem efeito em nenhuma decisao.

<a id="tim-10"></a>
#### tim-10 · MemberY

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | MemberY | — | membro+0x60 | membro do time | int32 | não | **vivo**: vivo na leitura, sem consumidor real |

**Significado**

- FaustoBot (`MemberY`): int: Y do membro (bruto).

##### No FaustoBot

**`MemberY`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:181` `GameOffsets.MemberY` (definicao): const int 0x60.
6. `src/MFXBot.Core/Memory/TeamReader.cs:35` `TeamReader.Members` (leitor): ReadInt32(entry+offset) ?? 0 vai para TeamMember.Y.
7. `src/MFXBot.Core/Memory/TeamReader.cs:3` `TeamMember (record)` (intermediario): Propriedade Y do record, preenchida e nunca lida.

*Decisões que dependem dele:* Sem consumidor real: grep em src inteiro nao acha leitura de TeamMember.Y fora do construtor. Leitura falha vira 0, sem efeito em nenhuma decisao.

<a id="tim-11"></a>
#### tim-11 · MemberMarker

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | MemberMarker | — | membro+0x7C | membro do time | uint32 | não | **vivo**: vivo (11 clientes) |

**Significado**

- FaustoBot (`MemberMarker`): uint: vale 0x00E9EB5C em entrada valida; entrada velha tem outro valor. No 5o slot o lugar e o proprio TeamSize.

##### No FaustoBot

**`MemberMarker`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:151` `GameOffsets.TeamPointer` (definicao): Estatico ImageBase+0xD45250: ponteiro para a estrutura do time.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:171` `GameOffsets.TeamFirstMember/TeamMemberSize/TeamMaxMembers` (definicao): Primeiro membro em +0x13C, 0x88 bytes cada (:172), ate 5 (:173).
3. `src/MFXBot.Core/Memory/TeamReader.cs:11` `TeamReader.Members` (intermediario): Le TeamPointer; exige >=0x10000 e le TeamSize (+0x3D8) > 0, senao devolve lista vazia.
4. `src/MFXBot.Core/Memory/TeamReader.cs:18` `TeamReader.Members (laco)` (intermediario): Percorre ate 5 slots, para quando members.Count == size; entry = table+0x13C+i*0x88 (:20).
5. `src/MFXBot.Core/Memory/GameOffsets.cs:183` `GameOffsets.MemberMarker` (definicao): const int 0x7C.
6. `src/MFXBot.Core/Memory/TeamReader.cs:27` `TeamReader.Members` (leitor): ReadUInt32(entry+0x7C) != MemberMarkerValue => pula o slot; no 5o slot (lastSlot, :25) a conferencia e dispensada porque +0x35C+0x7C = TeamSize (:23).
7. `src/MFXBot.Core/Memory/TeamReader.cs:37` `TeamReader.Members (consumidores de Members)` (consumidor): Quem sobra no filtro e devolvido a CombatBot:452, Fairy:57, TeamBuilder:442, BcBot, CaveKit, PcpBot, HhBot.

*Decisões que dependem dele:* Filtra slots velhos (quem saiu do time) da lista. Leitura nula: ReadUInt32 null != valor, slot e descartado (membro some). Quando o 5o slot, nao le o marcador.

<a id="tim-12"></a>
#### tim-12 · MemberMarkerValue

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | MemberMarkerValue | 0x00E9EB5C | valor em membro+0x7C | membro do time (valor em client.exe) | uint32 (valor de comparacao) | não | **vivo**: vivo |

**Significado**

- FaustoBot (`MemberMarkerValue`): Valor 0x00E9EB5C (provavel vtable da classe do membro).

##### No FaustoBot

**`MemberMarkerValue`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:184` `GameOffsets.MemberMarkerValue` (definicao): const uint 0x00E9EB5C (endereco absoluto, nao soma ImageBase).
2. `src/MFXBot.Core/Memory/TeamReader.cs:27` `TeamReader.Members` (consumidor): Comparado com o uint lido em entry+0x7C para validar o slot.

*Decisões que dependem dele:* Mesma decisao do MemberMarker: valida slot. Se a build do jogo mudar a vtable, todo slot (menos o 5o) e rejeitado e Members() fica vazia, mesmo com Size > 0.

<a id="tim-13"></a>
#### tim-13 · ADDR_TEAM_SIZE (seletor)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_TEAM_SIZE (seletor) | 0x0106D328 | — | global (time) | ponteiro estático | não | **ver texto**: NUNCA respondeu (onze aceites falsos); mantido só por compatibilidade com o BC |

**Significado**

- BlazesBot (`ADDR_TEAM_SIZE (seletor)`): Endereço herdado do tamanho do time, +OFF_TEAM_SIZE.

##### No BlazesBot

**`ADDR_TEAM_SIZE (seletor)`**

1. `blazesbot/core/memory.py:390` `ADDR_TEAM_SIZE` (definicao): 0x0106D328, herdado; ADDR_TEAM = +0x60 (410)
2. `blazesbot/core/memory.py:2197` `Memory.team_size` (leitor): SeletorDeEndereco.escolher('team_size', ADDR_TEAM_SIZE, _valor_team_size, _team_size_plausivel 0..5) (2214) e depois _valor_team_size(base)
3. `blazesbot/core/rebase.py:153` `SeletorDeEndereco.escolher` (intermediario): mede o atual e o candidato +0x60; empate nao troca; decide uma vez por Memory
4. `blazesbot/core/memory.py:2084` `Memory._valor_team_size` (intermediario): resolve(base,[OFF_TEAM_SIZE]) e read_int
5. `blazesbot/bot/team.py:287` `TeamService.team_size` (intermediario): tamanho_do_time() primeiro; esta leitura antiga so como reserva (team.py:301)
6. `blazesbot/bot/team.py:338` `TeamService.in_team / _time_pela_imagem / convites` (consumidor): team_size() > 1 decide 'estou em time' (338, 346, 866, 915, 924, 1027)

*Decisões que dependem dele:* Decide 'estou em time?' so quando tamanho_do_time() devolve None (reserva). Aqui NUNCA respondeu (onze aceites falsos): devolve None e TeamService cai para a imagem (_time_pela_imagem). Se vier None o BC trata como 'nao sei'.

<a id="tim-14"></a>
#### tim-14 · OFF_MEMBRO_NIVEL

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MEMBRO_NIVEL | — | membro +0x42 | bloco de membro do time | uint16/byte desalinhado | não | **ver texto**: confirmado em 4 membros (16 casamentos); sem consumidor |

**Significado**

- BlazesBot (`OFF_MEMBRO_NIVEL`): Nível do companheiro em offset desalinhado.

##### No BlazesBot

**`OFF_MEMBRO_NIVEL`**

1. `blazesbot/core/memory.py:459` `OFF_MEMBRO_NIVEL` (definicao): 0x42, desalinhado; definida e nunca referenciada (grep em blazesbot, main.py e tests)

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le este offset; nenhuma decisao depende. Linha real 459 (inventario dizia ~465).

### Câmera

<a id="cam-01"></a>
#### cam-01 · ADDR_CAMERA_VIVA = CameraPointer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_CAMERA_VIVA | 0x01170054 | — | global (câmera) | ponteiro estático | sim | **vivo**: vivo; lê 0x15a0f3c8 no teste; escrita muda a câmera (termômetro reage) |
| FaustoBot | CameraPointer | 0x01170054 | [client+0xD70054] | camera (estatico) | ponteiro uint32 (estatico) | sim | **vivo**: vivo (12/10/2026) |

**Significado**

- BlazesBot (`ADDR_CAMERA_VIVA`): ADDR_CAMERA+0x60: ponteiro da struct de câmera que responde (rebase).
- FaustoBot (`CameraPointer`): Ponteiro estatico para a CCamera.

##### No BlazesBot

**`ADDR_CAMERA_VIVA`**

1. `blazesbot/core/memory.py:260` `ADDR_CAMERA_VIVA` (definicao): ADDR_CAMERA (0x0116FFF4, memory.py:241) + 0x60 = 0x01170054
2. `blazesbot/core/memory.py:2407` `Memory.set_camera` (leitor): base = ADDR_CAMERA_VIVA; resolve(base,[off]) e write_float para +0x64,+0x68,+0x5C,+0x60 (2409-2411)
3. `blazesbot/core/memory.py:2430` `Memory.camera_pose` (leitor): resolve(ADDR_CAMERA_VIVA,[off]) para +0x64,+0x5C,+0x60
4. `blazesbot/core/memory.py:2439` `Memory.camera_na_pose_certa` (intermediario): compara camera_pose com o alvo com TOLERANCIA_DA_POSE=0.001 (memory.py:319)
5. `blazesbot/bot/context.py:716` `BotContext.apply_camera` (intermediario): laco de ate TENTATIVAS_DE_AJUSTE_DA_CAMERA=3: set_camera(z,r,a) e camera_na_pose_certa(alvo); apos 3 falhas so avisa (791) e a run segue
6. `blazesbot/bot/ui_do_jogo.py:601` `UIService.resetar_visao` (consumidor): chama ctx.apply_camera antes de cliques na cena
7. `blazesbot/bot/bc/routine.py:606` `BCRoutine._do_preparar / _do_preparar_dentro / _do_ate_o_altar` (consumidor): chama apply_camera (606, 1122, 1158) antes de cliques/rotas na cena 3D
8. `blazesbot/bot/hh/routine.py:491` `HHRoutine._do_preparar / _do_ate_o_boss; hh/fada.ir_para_a_porta; hh/vendedor.ir_ate_o_vendedor` (consumidor): apply_camera em hh/routine.py:491 e 899, hh/fada.py:106, hh/vendedor.py:343
9. `blazesbot/bot/pcp/fada.py:87` `pcp/fada.ir_para_a_entrada` (consumidor): apply_camera antes de ir a entrada

*Decisões que dependem dele:* Pose da camera (zoom,rotacao,angulo) = POSE_DA_CAMERA (450,0,36) e o que torna validos os cliques na cena 3D medidos. Se a struct nao resolve/le: set_camera nao escreve (addr None, sem erro) e camera_na_pose_certa devolve None, apply_camera sai SEM insistir e SEM avisar (nao mexe na camera de quem pode estar certo); a run segue e cliques 3D podem errar.

##### No FaustoBot

**`CameraPointer`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:162` `GameOffsets.CameraPointer` (definicao): const long ImageBase+0xD70054 = 0x01170054.
2. `src/MFXBot.Core/Memory/GameCamera.cs:19` `GameCamera.Address` (leitor): ReadUInt32(CameraPointer) >= 0x10000, senao null.
3. `src/MFXBot.Core/Memory/GameCamera.cs:22` `GameCamera.Read` (intermediario): Usa Address para ler yaw/pitch/dist; null se qualquer leitura falha.
4. `src/MFXBot.Core/Memory/GameCamera.cs:37` `GameCamera.Set` (intermediario): Usa Address; sem ele devolve false sem gravar (:39). Abre processo com VM_WRITE (:41) e lanca Win32Exception se falhar.
5. `src/MFXBot.Core/Caves/CaveKit.cs:36` `CaveKit.Camera (Set/IsStandard)` (consumidor): Instancia GameCamera usada por CwcBot (66,221,275,351,698,719), HhBot (96,311-312), HollowBot 76, PcpBot (84,627,1004,1381), FarmErrands (80,177).
6. `src/MFXBot.Core/Caves/BcBot.cs:54` `BcBot._camera` (consumidor): Instancia propria; BcBot.cs:100 chama Set() ao iniciar.
7. `src/MFXBot.Core/Caves/NpcTalker.cs:26` `NpcTalker._camera` (consumidor): Instancia propria; :54 IsStandard(action.Pitch) e :56 Set(pitch: action.Pitch).

*Decisões que dependem dele:* Camera padronizada deixa NPCs/corpos no mesmo ponto da tela para cliques. Address nulo: Set devolve false (o chamador ignora o retorno), IsStandard devolve false, entao HhBot repete Set a cada checagem e NpcTalker clica com camera possivelmente fora do padrao.

<a id="cam-02"></a>
#### cam-02 · CAM+0x5C rotação = CameraYaw

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CAM+0x5C rotação | — | [0x01170054]+0x5C | struct da câmera | float32 | sim | **ver texto**: escreve e fica, mas não mexeu o termômetro; usada na pose de referência |
| FaustoBot | CameraYaw | — | [camera]+0x5C | camera | float | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`CAM+0x5C rotação`): Rotação (float).
- FaustoBot (`CameraYaw`): float: giro em graus. Padrao 0.

##### No BlazesBot

**`CAM+0x5C rotação`**

1. `blazesbot/core/memory.py:260` `ADDR_CAMERA_VIVA` (definicao): ADDR_CAMERA (0x0116FFF4, memory.py:241) + 0x60 = 0x01170054
2. `blazesbot/core/memory.py:2409` `Memory.set_camera` (leitor): grava rotation em +0x5C (2409)
3. `blazesbot/core/memory.py:2429` `Memory.camera_pose` (leitor): le +0x5C como 2o campo da tupla (zoom, rotacao, angulo)
4. `blazesbot/core/memory.py:2439` `Memory.camera_na_pose_certa` (intermediario): compara contra POSE[1]=0.0 com tolerancia 0.001
5. `blazesbot/core/memory.py:2601` `Memory.diagnostico_da_camera` (leitor): prova o campo 'rotacao' contra o termometro
6. `blazesbot/bot/context.py:716` `BotContext.apply_camera` (intermediario): laco de ate TENTATIVAS_DE_AJUSTE_DA_CAMERA=3: set_camera(z,r,a) e camera_na_pose_certa(alvo); apos 3 falhas so avisa (791) e a run segue
7. `blazesbot/bot/ui_do_jogo.py:601` `UIService.resetar_visao` (consumidor): chama ctx.apply_camera antes de cliques na cena
8. `blazesbot/bot/bc/routine.py:606` `BCRoutine._do_preparar / _do_preparar_dentro / _do_ate_o_altar` (consumidor): chama apply_camera (606, 1122, 1158) antes de cliques/rotas na cena 3D
9. `blazesbot/bot/hh/routine.py:491` `HHRoutine._do_preparar / _do_ate_o_boss; hh/fada.ir_para_a_porta; hh/vendedor.ir_ate_o_vendedor` (consumidor): apply_camera em hh/routine.py:491 e 899, hh/fada.py:106, hh/vendedor.py:343
10. `blazesbot/bot/pcp/fada.py:87` `pcp/fada.ir_para_a_entrada` (consumidor): apply_camera antes de ir a entrada

*Decisões que dependem dele:* Pose da camera (zoom,rotacao,angulo) = POSE_DA_CAMERA (450,0,36) e o que torna validos os cliques na cena 3D medidos. Se a struct nao resolve/le: set_camera nao escreve (addr None, sem erro) e camera_na_pose_certa devolve None, apply_camera sai SEM insistir e SEM avisar (nao mexe na camera de quem pode estar certo); a run segue e cliques 3D podem errar. Rotacao so entra na conferencia de pose.

##### No FaustoBot

**`CameraYaw`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:162` `GameOffsets.CameraPointer` (definicao): const long ImageBase+0xD70054 = 0x01170054.
2. `src/MFXBot.Core/Memory/GameCamera.cs:19` `GameCamera.Address` (leitor): ReadUInt32(CameraPointer) >= 0x10000, senao null.
3. `src/MFXBot.Core/Memory/GameOffsets.cs:164` `GameOffsets.CameraYaw` (definicao): const int 0x5C.
4. `src/MFXBot.Core/Memory/GameCamera.cs:25` `GameCamera.Read` (leitor): ReadSingle(cam+0x5C) compoe a tupla; null se falha.
5. `src/MFXBot.Core/Memory/GameCamera.cs:33` `GameCamera.IsStandard` (intermediario): Compara com o padrao (yaw/pitch 0.5, dist 1) via Read().
6. `src/MFXBot.Core/Memory/GameCamera.cs:59` `GameCamera.Write` (intermediario): BitConverter.GetBytes + WriteProcessMemory, confere bytes gravados (:62).
7. `src/MFXBot.Core/Memory/GameCamera.cs:46` `GameCamera.Set` (intermediario): Grava o campo; ok &= resultado de cada escrita.
8. `src/MFXBot.Core/Caves/CaveKit.cs:36` `CaveKit.Camera (Set/IsStandard)` (consumidor): Instancia GameCamera usada por CwcBot (66,221,275,351,698,719), HhBot (96,311-312), HollowBot 76, PcpBot (84,627,1004,1381), FarmErrands (80,177).
9. `src/MFXBot.Core/Caves/BcBot.cs:54` `BcBot._camera` (consumidor): Instancia propria; BcBot.cs:100 chama Set() ao iniciar.
10. `src/MFXBot.Core/Caves/NpcTalker.cs:26` `NpcTalker._camera` (consumidor): Instancia propria; :54 IsStandard(action.Pitch) e :56 Set(pitch: action.Pitch).

*Decisões que dependem dele:* Entra em IsStandard (HhBot.cs:311 so reaplica Set se a camera nao esta padrao). Leitura nula: Read null, IsStandard false, Set reaplicado. Escrita falha: Set devolve false, ignorado pelos chamadores.

<a id="cam-03"></a>
#### cam-03 · CAM+0x60 ângulo = CameraPitch

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CAM+0x60 ângulo | — | [0x01170054]+0x60 | struct da câmera | float32 | sim | **vivo**: vivo |
| FaustoBot | CameraPitch | — | [camera]+0x60 | camera | float | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`CAM+0x60 ângulo`): Ângulo (float) - eixo cima/baixo.
- FaustoBot (`CameraPitch`): float: inclinacao. Padrao 40.

##### No BlazesBot

**`CAM+0x60 ângulo`**

1. `blazesbot/core/memory.py:260` `ADDR_CAMERA_VIVA` (definicao): ADDR_CAMERA (0x0116FFF4, memory.py:241) + 0x60 = 0x01170054
2. `blazesbot/core/memory.py:2409` `Memory.set_camera` (leitor): grava angle em +0x60
3. `blazesbot/core/memory.py:2429` `Memory.camera_pose` (leitor): le +0x60 como 3o campo
4. `blazesbot/core/memory.py:2439` `Memory.camera_na_pose_certa` (intermediario): compara contra POSE[2]=36.0 com tolerancia 0.001
5. `blazesbot/core/memory.py:2601` `Memory.diagnostico_da_camera` (leitor): prova o campo 'angulo' contra o termometro
6. `blazesbot/bot/context.py:716` `BotContext.apply_camera` (intermediario): laco de ate TENTATIVAS_DE_AJUSTE_DA_CAMERA=3: set_camera(z,r,a) e camera_na_pose_certa(alvo); apos 3 falhas so avisa (791) e a run segue
7. `blazesbot/bot/ui_do_jogo.py:601` `UIService.resetar_visao` (consumidor): chama ctx.apply_camera antes de cliques na cena
8. `blazesbot/bot/bc/routine.py:606` `BCRoutine._do_preparar / _do_preparar_dentro / _do_ate_o_altar` (consumidor): chama apply_camera (606, 1122, 1158) antes de cliques/rotas na cena 3D
9. `blazesbot/bot/hh/routine.py:491` `HHRoutine._do_preparar / _do_ate_o_boss; hh/fada.ir_para_a_porta; hh/vendedor.ir_ate_o_vendedor` (consumidor): apply_camera em hh/routine.py:491 e 899, hh/fada.py:106, hh/vendedor.py:343
10. `blazesbot/bot/pcp/fada.py:87` `pcp/fada.ir_para_a_entrada` (consumidor): apply_camera antes de ir a entrada

*Decisões que dependem dele:* Pose da camera (zoom,rotacao,angulo) = POSE_DA_CAMERA (450,0,36) e o que torna validos os cliques na cena 3D medidos. Se a struct nao resolve/le: set_camera nao escreve (addr None, sem erro) e camera_na_pose_certa devolve None, apply_camera sai SEM insistir e SEM avisar (nao mexe na camera de quem pode estar certo); a run segue e cliques 3D podem errar.

##### No FaustoBot

**`CameraPitch`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:162` `GameOffsets.CameraPointer` (definicao): const long ImageBase+0xD70054 = 0x01170054.
2. `src/MFXBot.Core/Memory/GameCamera.cs:19` `GameCamera.Address` (leitor): ReadUInt32(CameraPointer) >= 0x10000, senao null.
3. `src/MFXBot.Core/Memory/GameOffsets.cs:166` `GameOffsets.CameraPitch` (definicao): const int 0x60.
4. `src/MFXBot.Core/Memory/GameCamera.cs:26` `GameCamera.Read` (leitor): ReadSingle(cam+0x60) compoe a tupla; null se falha.
5. `src/MFXBot.Core/Memory/GameCamera.cs:33` `GameCamera.IsStandard` (intermediario): Compara com o padrao (yaw/pitch 0.5, dist 1) via Read().
6. `src/MFXBot.Core/Memory/GameCamera.cs:59` `GameCamera.Write` (intermediario): BitConverter.GetBytes + WriteProcessMemory, confere bytes gravados (:62).
7. `src/MFXBot.Core/Memory/GameCamera.cs:47` `GameCamera.Set` (intermediario): Grava o campo; ok &= resultado de cada escrita.
8. `src/MFXBot.Core/Caves/CaveKit.cs:36` `CaveKit.Camera (Set/IsStandard)` (consumidor): Instancia GameCamera usada por CwcBot (66,221,275,351,698,719), HhBot (96,311-312), HollowBot 76, PcpBot (84,627,1004,1381), FarmErrands (80,177).
9. `src/MFXBot.Core/Caves/BcBot.cs:54` `BcBot._camera` (consumidor): Instancia propria; BcBot.cs:100 chama Set() ao iniciar.
10. `src/MFXBot.Core/Caves/NpcTalker.cs:26` `NpcTalker._camera` (consumidor): Instancia propria; :54 IsStandard(action.Pitch) e :56 Set(pitch: action.Pitch).
11. `src/MFXBot.Core/Caves/CwcBot.cs:698` `CwcBot (GuardianPitch)` (consumidor): Set(pitch: GuardianPitch) para a luta do Guardian; tambem CaveData.cs:14 Pitch default = GameCamera.StandardPitch.

*Decisões que dependem dele:* Pitch pedido por acao (NpcAction.Pitch) ou Guardian; IsStandard(pitch) decide se reaplica. Leitura nula: IsStandard false e Set reaplicado.

<a id="cam-04"></a>
#### cam-04 · CAM+0x64 zoom = CameraDistanceCurrent

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CAM+0x64 zoom | — | [0x01170054]+0x64 | struct da câmera | float32 | sim | **vivo**: vivo; pose atual POSE_DA_CAMERA = (450.0, 0.0, 36.0) |
| FaustoBot | CameraDistanceCurrent | — | [camera]+0x64 | camera | float | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`CAM+0x64 zoom`): Distância atual (zoom).
- FaustoBot (`CameraDistanceCurrent`): float: distancia atual; CCamera::Tick aproxima da desejada (+0x68).

##### No BlazesBot

**`CAM+0x64 zoom`**

1. `blazesbot/core/memory.py:260` `ADDR_CAMERA_VIVA` (definicao): ADDR_CAMERA (0x0116FFF4, memory.py:241) + 0x60 = 0x01170054
2. `blazesbot/core/memory.py:2409` `Memory.set_camera` (leitor): grava zoom em +0x64 (distancia atual)
3. `blazesbot/core/memory.py:2429` `Memory.camera_pose` (leitor): le +0x64 como 1o campo (zoom)
4. `blazesbot/core/memory.py:2439` `Memory.camera_na_pose_certa` (intermediario): compara contra POSE[0]=450.0 com tolerancia 0.001
5. `blazesbot/core/memory.py:2601` `Memory.diagnostico_da_camera` (leitor): prova o campo 'zoom'
6. `blazesbot/bot/context.py:716` `BotContext.apply_camera` (intermediario): laco de ate TENTATIVAS_DE_AJUSTE_DA_CAMERA=3: set_camera(z,r,a) e camera_na_pose_certa(alvo); apos 3 falhas so avisa (791) e a run segue
7. `blazesbot/bot/ui_do_jogo.py:601` `UIService.resetar_visao` (consumidor): chama ctx.apply_camera antes de cliques na cena
8. `blazesbot/bot/bc/routine.py:606` `BCRoutine._do_preparar / _do_preparar_dentro / _do_ate_o_altar` (consumidor): chama apply_camera (606, 1122, 1158) antes de cliques/rotas na cena 3D
9. `blazesbot/bot/hh/routine.py:491` `HHRoutine._do_preparar / _do_ate_o_boss; hh/fada.ir_para_a_porta; hh/vendedor.ir_ate_o_vendedor` (consumidor): apply_camera em hh/routine.py:491 e 899, hh/fada.py:106, hh/vendedor.py:343
10. `blazesbot/bot/pcp/fada.py:87` `pcp/fada.ir_para_a_entrada` (consumidor): apply_camera antes de ir a entrada

*Decisões que dependem dele:* Pose da camera (zoom,rotacao,angulo) = POSE_DA_CAMERA (450,0,36) e o que torna validos os cliques na cena 3D medidos. Se a struct nao resolve/le: set_camera nao escreve (addr None, sem erro) e camera_na_pose_certa devolve None, apply_camera sai SEM insistir e SEM avisar (nao mexe na camera de quem pode estar certo); a run segue e cliques 3D podem errar. Divergencia: docstring de apply_camera (context.py:743) ainda cita POSE (300,0,40); a constante em memory.py:310 e (450.0, 0.0, 36.0).

##### No FaustoBot

**`CameraDistanceCurrent`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:162` `GameOffsets.CameraPointer` (definicao): const long ImageBase+0xD70054 = 0x01170054.
2. `src/MFXBot.Core/Memory/GameCamera.cs:19` `GameCamera.Address` (leitor): ReadUInt32(CameraPointer) >= 0x10000, senao null.
3. `src/MFXBot.Core/Memory/GameOffsets.cs:168` `GameOffsets.CameraDistanceCurrent` (definicao): const int 0x64.
4. `src/MFXBot.Core/Memory/GameCamera.cs:59` `GameCamera.Write` (intermediario): BitConverter.GetBytes + WriteProcessMemory, confere bytes gravados (:62).
5. `src/MFXBot.Core/Memory/GameCamera.cs:49` `GameCamera.Set` (intermediario): Grava o campo; ok &= resultado de cada escrita.
6. `src/MFXBot.Core/Caves/CaveKit.cs:36` `CaveKit.Camera (Set/IsStandard)` (consumidor): Instancia GameCamera usada por CwcBot (66,221,275,351,698,719), HhBot (96,311-312), HollowBot 76, PcpBot (84,627,1004,1381), FarmErrands (80,177).
7. `src/MFXBot.Core/Caves/BcBot.cs:54` `BcBot._camera` (consumidor): Instancia propria; BcBot.cs:100 chama Set() ao iniciar.
8. `src/MFXBot.Core/Caves/NpcTalker.cs:26` `NpcTalker._camera` (consumidor): Instancia propria; :54 IsStandard(action.Pitch) e :56 Set(pitch: action.Pitch).

*Decisões que dependem dele:* So escrita (nunca lida pelo bot): GameCamera.Read/IsStandard usam CameraDistance (+0x68). Gravada junto para nao haver animacao de zoom. Se escrita falhar, Set devolve false e a camera anima ate a desejada sozinha.

<a id="cam-05"></a>
#### cam-05 · CAM+0x68 zoom desejado = CameraDistance

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CAM+0x68 zoom desejado | — | [0x01170054]+0x68 | struct da câmera | float32 | sim | **ver texto**: commitado em 00559e0 (fix(core): set_camera grava a distancia atual e a desejada); ainda nao medido neste cliente. Divergencia com o inventario: nao e mais diff nao commitado. |
| FaustoBot | CameraDistance | — | [camera]+0x68 | camera | float | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`CAM+0x68 zoom desejado`): Distância desejada; CCamera::Tick aproxima a atual dela.
- FaustoBot (`CameraDistance`): float: distancia desejada. Padrao do FaustoBot 380.

##### No BlazesBot

**`CAM+0x68 zoom desejado`**

1. `blazesbot/core/memory.py:260` `ADDR_CAMERA_VIVA` (definicao): ADDR_CAMERA (0x0116FFF4, memory.py:241) + 0x60 = 0x01170054
2. `blazesbot/core/memory.py:2409` `Memory.set_camera` (leitor): grava o MESMO zoom em +0x68 (mudanca ja COMMITADA em 00559e0, nao mais working tree)
3. `blazesbot/core/memory.py:2429` `camera_pose/camera_na_pose_certa` (intermediario): NAO leem +0x68: a conferencia da pose ignora este campo (so 0x64,0x5C,0x60)
4. `blazesbot/bot/context.py:716` `BotContext.apply_camera` (intermediario): laco de ate TENTATIVAS_DE_AJUSTE_DA_CAMERA=3: set_camera(z,r,a) e camera_na_pose_certa(alvo); apos 3 falhas so avisa (791) e a run segue
5. `blazesbot/bot/ui_do_jogo.py:601` `UIService.resetar_visao` (consumidor): chama ctx.apply_camera antes de cliques na cena

*Decisões que dependem dele:* Pose da camera (zoom,rotacao,angulo) = POSE_DA_CAMERA (450,0,36) e o que torna validos os cliques na cena 3D medidos. Se a struct nao resolve/le: set_camera nao escreve (addr None, sem erro) e camera_na_pose_certa devolve None, apply_camera sai SEM insistir e SEM avisar (nao mexe na camera de quem pode estar certo); a run segue e cliques 3D podem errar. +0x68 e escrito mas nunca lido nem conferido; nenhum consumidor decide por ele (so garante que CCamera::Tick nao puxe o zoom atual de volta).

##### No FaustoBot

**`CameraDistance`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:162` `GameOffsets.CameraPointer` (definicao): const long ImageBase+0xD70054 = 0x01170054.
2. `src/MFXBot.Core/Memory/GameCamera.cs:19` `GameCamera.Address` (leitor): ReadUInt32(CameraPointer) >= 0x10000, senao null.
3. `src/MFXBot.Core/Memory/GameOffsets.cs:169` `GameOffsets.CameraDistance` (definicao): const int 0x68.
4. `src/MFXBot.Core/Memory/GameCamera.cs:27` `GameCamera.Read` (leitor): ReadSingle(cam+0x68) compoe a tupla; null se falha.
5. `src/MFXBot.Core/Memory/GameCamera.cs:33` `GameCamera.IsStandard` (intermediario): Compara com o padrao (yaw/pitch 0.5, dist 1) via Read().
6. `src/MFXBot.Core/Memory/GameCamera.cs:59` `GameCamera.Write` (intermediario): BitConverter.GetBytes + WriteProcessMemory, confere bytes gravados (:62).
7. `src/MFXBot.Core/Memory/GameCamera.cs:50` `GameCamera.Set` (intermediario): Grava o campo; ok &= resultado de cada escrita.
8. `src/MFXBot.Core/Caves/CaveKit.cs:36` `CaveKit.Camera (Set/IsStandard)` (consumidor): Instancia GameCamera usada por CwcBot (66,221,275,351,698,719), HhBot (96,311-312), HollowBot 76, PcpBot (84,627,1004,1381), FarmErrands (80,177).
9. `src/MFXBot.Core/Caves/BcBot.cs:54` `BcBot._camera` (consumidor): Instancia propria; BcBot.cs:100 chama Set() ao iniciar.
10. `src/MFXBot.Core/Caves/NpcTalker.cs:26` `NpcTalker._camera` (consumidor): Instancia propria; :54 IsStandard(action.Pitch) e :56 Set(pitch: action.Pitch).

*Decisões que dependem dele:* Entra em IsStandard (tolerancia 1) e em Set. Leitura nula: IsStandard false, Set repetido.

<a id="cam-06"></a>
#### cam-06 · ADDR_CAMERA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_CAMERA | 0x0116FFF4 | — | global (câmera) | ponteiro | não | **morto**: MORTO: resolve NULO no cliente atual (25/08/2026) |

**Significado**

- BlazesBot (`ADDR_CAMERA`): Ponteiro herdado do T-R0XX/GhostBot para a struct de câmera.

##### No BlazesBot

**`ADDR_CAMERA`**

1. `blazesbot/core/memory.py:241` `ADDR_CAMERA` (definicao): 0x0116FFF4, herdado do T-R0XX/GhostBot; resolve NULO (comentario 248)
2. `blazesbot/core/memory.py:260` `ADDR_CAMERA_VIVA` (intermediario): ADDR_CAMERA + 0x60: unico uso de producao do valor, via set_camera/camera_pose
3. `blazesbot/core/memory.py:2588` `Memory.diagnostico_da_camera` (leitor): le ponteiro de ADDR_CAMERA e de ADDR_CAMERA+0x60 e prova campo a campo (escreve e restaura)
4. `main.py:190` `main._diagnostico_da_camera` (consumidor): chama diagnostico_da_camera; chamado por run_check (main.py:303)
5. `blazesbot/tools/ler_camera.py:103` `ler_camera._pose / run_ler_camera` (leitor): importa ADDR_CAMERA (44) e vigia as duas bases ao vivo para o usuario achar a pose

*Decisões que dependem dele:* Nenhuma decisao do bot depende do ponteiro cru ADDR_CAMERA (so diagnostico e ferramenta 17-LER-CAMERA). Resolve nulo: diagnostico marca 'ponteiro nulo ou fora da faixa'; sem efeito no farm.

<a id="cam-07"></a>
#### cam-07 · ADDR_ANGULO_DA_CAMERA (termômetro)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_ANGULO_DA_CAMERA (termômetro) | 0x0116339C | — | global (câmera) | float32 (RVA 0xD6339C) | não | **ver texto**: só leitura/diagnóstico; varia com o lugar (464.0 de diferença entre dois lugares) |

**Significado**

- BlazesBot (`ADDR_ANGULO_DA_CAMERA (termômetro)`): Float derivado, recalculado a cada quadro, acompanha o ângulo; escrita não pega.

##### No BlazesBot

**`ADDR_ANGULO_DA_CAMERA (termômetro)`**

1. `blazesbot/core/memory.py:350` `ADDR_ANGULO_DA_CAMERA` (definicao): IMAGE_BASE + 0x00D6339C = 0x0116339C
2. `blazesbot/core/memory.py:2420` `Memory.camera_angulo` (leitor): read_float(ADDR_ANGULO_DA_CAMERA)
3. `blazesbot/core/memory.py:2469` `Memory._esperar_o_termometro` (intermediario): consulta camera_angulo ate mexer ou ate TETO_DA_PROVA_DA_CAMERA=1.0s
4. `blazesbot/core/memory.py:2498` `Memory._provar_campo_da_camera` (intermediario): le o termometro antes/depois de escrever num campo para provar se o campo move a camera
5. `blazesbot/core/memory.py:2581` `Memory.diagnostico_da_camera` (consumidor): relatorio: termometro vs ANGULO_DA_CAMERA (memory.py:362); chamado por main._diagnostico_da_camera main.py:190
6. `blazesbot/tools/ler_camera.py:120` `run_ler_camera` (consumidor): mostra o termometro ao vivo na ferramenta 17-LER-CAMERA

*Decisões que dependem dele:* Nenhuma decisao do farm: nao e mais a regua da pose (camera_na_pose_certa le a struct). So diagnostico/ferramenta. Leitura None: relatorio mostra None; sem efeito no bot.

### Interface e janelas

<a id="int-01"></a>
#### int-01 · ADDR_MODAL = LoginErrorUnverified

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_MODAL | 0x012CE35C | — | global (UI) | int32 flag | não | **ver texto**: herdado do GhostBot; documentado como quebrado (guarda ponteiro); candidato +0x60 |
| FaustoBot | LoginErrorUnverified | 0x012CE35C | [abs 0x012CE35C] | login (estatico, MFX_Bot antigo) | int32 estatico | não | **morto**: morto (nao verificado apos o patch) |

**Significado**

- BlazesBot (`ADDR_MODAL`): Flag de modal: caixa de confirmação, erro de login ou DC (contextual).
- FaustoBot (`LoginErrorUnverified`): int: 1 = erro de login/desconexao (valor herdado do MFX antigo).

##### No BlazesBot

**`ADDR_MODAL`**

1. `blazesbot/core/memory.py:166` `ADDR_MODAL` (definicao): 0x012CE35C
2. `blazesbot/core/memory.py:2318` `Memory.modal_open` (leitor): SeletorDeEndereco.escolher('modal', ADDR_MODAL, read_int, _modal_plausivel) (2326), depois read_int(base) == 1 (2329)
3. `blazesbot/core/rebase.py:153` `SeletorDeEndereco.escolher` (intermediario): mede atual e candidato +0x60 uma vez; troca so se candidato plausivel e atual nao; decisao fixa
4. `blazesbot/core/memory.py:2332` `Memory._modal_plausivel` (intermediario): plausivel = int em 0..1
5. `blazesbot/core/memory.py:2689` `Memory debug_dump` (leitor): le ADDR_MODAL cru (sem seletor) para 'modal aberto'
6. `blazesbot/bot/context.py:422` `BotContext.snapshot` (consumidor): state.modal_open
7. `blazesbot/bot/login.py:782` `login espera (persistencia)` (consumidor): se modal_open persiste MODAL_CONFIRM_SECONDS chama _handle_conn_interrupted; log em 775
8. `blazesbot/bot/login_avisos.py:419` `login_avisos` (consumidor): pre-server modal: se False zera contador e retorna
9. `blazesbot/bot/team.py:550` `team.py` (consumidor): clica confirm_ok se modal_open apos Remove
10. `blazesbot/bot/aceitador_de_convite.py:185` `aceitador_de_convite._ha_caixa` (consumidor): bool(modal_open()) com try/except -> False

*Decisões que dependem dele:* Decide fechar aviso/DC no login e confirmar caixas (team). Nula/False: modal_open False, nada e fechado pela memoria (imagem fica de reserva). Documentado como quebrado (guarda ponteiro) sem o +0x60.

##### No FaustoBot

**`LoginErrorUnverified`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:199` `GameOffsets.LoginErrorUnverified` (definicao): const long absoluto, nao soma ImageBase; comentario 'NAO verificados apos o patch' em :196.

*Decisões que dependem dele:* Sem consumidor real: grep em src inteiro so acha a definicao. Login e decidido por imagem/PlayerReader.IsInGame, nao por este valor.

<a id="int-02"></a>
#### int-02 · ADDR_QUEUE = LoginQueueUnverified

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_QUEUE | 0x011BDF1C | — | global (login) | string | não | **vivo**: vivo, em uso no login |
| FaustoBot | LoginQueueUnverified | 0x011BDF1C | [abs 0x011BDF1C] | login (estatico, MFX_Bot antigo) | string estatica | não | **morto**: morto (nao verificado apos o patch) |

**Significado**

- BlazesBot (`ADDR_QUEUE`): String da fila de login.
- FaustoBot (`LoginQueueUnverified`): Texto da fila de login (herdado).

##### No BlazesBot

**`ADDR_QUEUE`**

1. `blazesbot/core/memory.py:167` `ADDR_QUEUE` (definicao): 0x011BDF1C
2. `blazesbot/core/memory.py:2387` `Memory.queue_text` (leitor): pm.read_bytes(ADDR_QUEUE, 50) ate NUL, utf-8; excecao -> None (2389)
3. `blazesbot/bot/login.py:776` `login espera (log)` (consumidor): so entra na linha de log do aguardando; nao decide
4. `blazesbot/bot/login_avisos.py:321` `login_avisos` (consumidor): fase ENTERING e fila nao vazia: nao clica na caixa

*Decisões que dependem dele:* Decide nao clicar em caixa quando a memoria diz FILA. None ou string vazia: falsy, clica normalmente (comportamento antigo).

##### No FaustoBot

**`LoginQueueUnverified`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:201` `GameOffsets.LoginQueueUnverified` (definicao): const long absoluto, nao soma ImageBase; comentario 'NAO verificados apos o patch' em :196.

*Decisões que dependem dele:* Sem consumidor real: grep em src inteiro so acha a definicao. Login e decidido por imagem/PlayerReader.IsInGame, nao por este valor.

<a id="int-03"></a>
#### int-03 · janela_de_quest: controle layWorld.frmTaskEx.edtTest = CAMPO_DO_DOCUMENTO = QuestWindow ControlName + DocField

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | janela_de_quest: controle layWorld.frmTaskEx.edtTest | — | — | controle de UI | string de scan b'layWorld.frmTaskEx.edtTest\0' | não | **não medido**: NOVO, ja commitado pela outra sessao (git status do arquivo limpo); ainda sem chamador |
| BlazesBot | CAMPO_DO_DOCUMENTO | — | +0x2A4 | controle edtTest | ponteiro | não | **não medido**: NOVO |
| FaustoBot | QuestWindow ControlName + DocField | — | holder+0x2A4 -> doc | controle de UI layWorld.frmTaskEx.edtTest | ponteiro dinamico | não | **vivo**: vivo (24/10/2026); dinamico por scan |

**Significado**

- BlazesBot (`janela_de_quest: controle layWorld.frmTaskEx.edtTest`): std::string do nome (tamanho 26); a 3ª linha do texto rico é a requisição da quest. Endereço do campo guardado por PID.
- BlazesBot (`CAMPO_DO_DOCUMENTO`): Ponteiro do documento, 0x2A4 após o nome.
- FaustoBot (`QuestWindow ControlName + DocField`): Janela de quest; ponteiro para o documento de texto rico em holder+0x2A4.

##### No BlazesBot

**`janela_de_quest: controle layWorld.frmTaskEx.edtTest`**

1. `blazesbot/core/janela_de_quest.py:21` `CONTROLE / CAMPO_DO_DOCUMENTO / VTABLE_DO_DOCUMENTO` (definicao): nome b'layWorld.frmTaskEx.edtTest', +0x2A4, vtable 0x00ED77AC (linhas 21-23)
2. `blazesbot/core/janela_de_quest.py:62` `_achar_o_campo` (leitor): pattern_scan_all do nome\0 (70), depois dos ponteiros para cada nome (75); filtra dono%4==0, len==26 em +0x10 (79) e vtable do documento (82)
3. `blazesbot/core/janela_de_quest.py:31` `_campos` (intermediario): cache por PID do endereco do campo do documento
4. `blazesbot/core/janela_de_quest.py:34` `linha_de_requisitos` (consumidor): le doc, valida vtable, anda 3 linhas da lista circular e devolve o texto (ate 50 chars); funcao sem nenhum chamador no repositorio (grep em *.py)

*Decisões que dependem dele:* Sem consumidor real: linha_de_requisitos nao e importada nem chamada em lugar nenhum. Quando for usada: None = janela nunca aberta/leitura falhou; '' = faltou linha/item; scan falhando devolve None.

**`CAMPO_DO_DOCUMENTO`**

1. `blazesbot/core/janela_de_quest.py:22` `CAMPO_DO_DOCUMENTO` (definicao): 0x2A4
2. `blazesbot/core/janela_de_quest.py:81` `_achar_o_campo` (leitor): doc = read_uint(dono + CAMPO_DO_DOCUMENTO) e confere a vtable; devolve dono+CAMPO_DO_DOCUMENTO
3. `blazesbot/core/janela_de_quest.py:43` `linha_de_requisitos` (consumidor): doc = ler(campo) a cada chamada (campo guardado em _campos)

*Decisões que dependem dele:* Sem consumidor real (funcao sem chamador). Se doc vier None ou vtable errada, retorna None.

##### No FaustoBot

**`QuestWindow ControlName + DocField`**

1. `src/MFXBot.Core/Memory/QuestWindowReader.cs:24` `QuestWindowReader.ControlName` (definicao): const string 'layWorld.frmTaskEx.edtTest'.
2. `src/MFXBot.Core/Memory/QuestWindowReader.cs:25` `QuestWindowReader.DocField` (definicao): const int 0x2A4.
3. `src/MFXBot.Core/Memory/QuestWindowReader.cs:62` `QuestWindowReader.Locate` (leitor): Scan do nome (max 50) e de ponteiros para ele; holder%4==0, +0x10==26, e doc em holder+0x2A4 com vtable valida (:71); devolve holder+0x2A4.
4. `src/MFXBot.Core/Memory/QuestWindowReader.cs:29` `QuestWindowReader.Fields` (intermediario): Cache estatico por PID; so guarda se Locate achou (:38).
5. `src/MFXBot.Core/Memory/QuestWindowReader.cs:32` `QuestWindowReader.RequirementsLine` (leitor): Le doc em field, valida vtable (:40), anda 3 linhas da lista circular a partir de doc+0xC (:42-50), le o 1o item e ReadStdString(item+0x18); trunca em 50.
6. `src/MFXBot.Core/Caves/QuestTalker.cs:119` `QuestTalker.IsShowing` (consumidor): Instancia o reader (:121); com linha, confere Contains(texto) (:123); null -> confere por imagem (IsShowingImage).
7. `src/MFXBot.Core/Caves/QuestTalker.cs:77` `QuestTalker.Quest` (consumidor): IsShowing(want) decide 'Correct quest!' e clicar em AcceptQuest; chamado por HollowBot.cs:291,302.

*Decisões que dependem dele:* Decide se a quest aberta e a esperada (pegar/entregar). Reader null: IsShowing cai na conferencia por imagem; se nao ha template da imagem, segue como certa (QuestTalker.cs:132-136, Warn). Linha vazia '' (sem texto) faz Contains falhar e o bot nao aceita.

<a id="int-04"></a>
#### int-04 · VTABLE_DO_DOCUMENTO = DocVtable

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | VTABLE_DO_DOCUMENTO | 0x00ED77AC | — | documento | vtable (VA) | não | **não medido**: NOVO |
| FaustoBot | DocVtable | 0x00ED77AC | valor em doc+0 | documento de texto rico da quest (valor em client.exe) | uint32 (valor de comparacao) | não | **vivo**: vivo |

**Significado**

- BlazesBot (`VTABLE_DO_DOCUMENTO`): Vtable do documento de texto rico.
- FaustoBot (`DocVtable`): Vtable 0x00ED77AC; valida o documento.

##### No BlazesBot

**`VTABLE_DO_DOCUMENTO`**

1. `blazesbot/core/janela_de_quest.py:23` `VTABLE_DO_DOCUMENTO` (definicao): 0x00ED77AC
2. `blazesbot/core/janela_de_quest.py:82` `_achar_o_campo` (leitor): valida candidatos: read_uint(doc)==VTABLE
3. `blazesbot/core/janela_de_quest.py:44` `linha_de_requisitos` (consumidor): revalida a cada leitura; diferente retorna None

*Decisões que dependem dele:* Sem consumidor real (funcao sem chamador). Serve de prova de identidade do documento; falha devolve None.

##### No FaustoBot

**`DocVtable`**

1. `src/MFXBot.Core/Memory/QuestWindowReader.cs:26` `QuestWindowReader.DocVtable` (definicao): const uint 0x00ED77AC.
2. `src/MFXBot.Core/Memory/QuestWindowReader.cs:71` `QuestWindowReader.Locate` (consumidor): Aceita o holder so se ReadUInt32(doc) == DocVtable.
3. `src/MFXBot.Core/Memory/QuestWindowReader.cs:40` `QuestWindowReader.RequirementsLine` (consumidor): Revalida a cada leitura; diferente => null.
4. `src/MFXBot.Core/Caves/QuestTalker.cs:122` `QuestTalker.IsShowing` (consumidor): null do reader => fallback por imagem.

*Decisões que dependem dele:* Valida que o ponteiro ainda aponta para um documento de quest. Falha ou vtable diferente: RequirementsLine null e a confirmacao da quest passa pela imagem.

<a id="int-05"></a>
#### int-05 · Documento/linha/item de quest = Quest doc: lista de linhas/itens

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Documento/linha/item de quest | — | +0xC; +0,+0x10,+0x14; +0,+0x18 | documento de quest | estruturas | não | **não medido**: NOVO |
| FaustoBot | Quest doc: lista de linhas/itens | — | doc+0xC; linha+0,+0x10,+0x14; item+0,+0x18 | documento de texto rico | layout de lista | não | **vivo**: vivo (24/10/2026) |

**Significado**

- BlazesBot (`Documento/linha/item de quest`): documento+0xC cabeça das linhas; linha: +0 próxima, +0x10 itens, +0x14 quantidade; item: +0 próximo, +0x18 std::string (+0x10 tam, +0x14 cap).
- FaustoBot (`Quest doc: lista de linhas/itens`): doc+0xC cabeca da lista de linhas; linha: +0 proximo, +0x10 cabeca dos itens, +0x14 quantidade; item: +0 proximo, +0x18 std::string.

##### No BlazesBot

**`Documento/linha/item de quest`**

1. `blazesbot/core/janela_de_quest.py:8` `docstring do modulo` (definicao): doc+0xC cabeca; linha +0 prox,+0x10 itens,+0x14 qtde; item +0 prox,+0x18 std::string (linhas 8-11)
2. `blazesbot/core/janela_de_quest.py:46` `linha_de_requisitos` (leitor): cabeca=ler(doc+0xC); 3 passos em linha (50-54); itens=ler(linha+0x10); qtde ler(linha+0x14) (55-58)
3. `blazesbot/core/janela_de_quest.py:87` `_std_string` (leitor): tamanho +0x10 (teto 512), capacidade +0x14; SSO se cap<16 (dados no proprio endereco); le bytes e decodifica latin-1
4. `blazesbot/core/janela_de_quest.py:59` `linha_de_requisitos` (consumidor): devolve os primeiros 50 caracteres da string do 1o item

*Decisões que dependem dele:* Sem consumidor real (sem chamador). Lista curta ou item/quantidade zero devolve ''; leitura nula devolve None; string > 512 devolve ''.

##### No FaustoBot

**`Quest doc: lista de linhas/itens`**

1. `src/MFXBot.Core/Memory/QuestWindowReader.cs:42` `QuestWindowReader.RequirementsLine` (leitor): head = [doc+0xC]; 3 saltos [line+0] (:45-50), volta '' se completar o circulo (next==head).
2. `src/MFXBot.Core/Memory/QuestWindowReader.cs:51` `QuestWindowReader.RequirementsLine` (leitor): Exige [line+0x14] > 0, items=[line+0x10], item=[items]; devolve '' se falha.
3. `src/MFXBot.Core/Memory/QuestWindowReader.cs:78` `QuestWindowReader.ReadStdString` (leitor): size<=512, cap>=16 -> ponteiro em +0 senao inline; ReadBytes + Latin1, TrimEnd de CR/LF.
4. `src/MFXBot.Core/Caves/QuestTalker.cs:122` `QuestTalker.IsShowing` (consumidor): Texto (ate 50 chars) comparado com Contains(expected).

*Decisões que dependem dele:* Texto da 3a linha decide 'Correct quest!'. Falha de leitura vira '' (nao null), logo NAO cai no fallback por imagem: Contains falha e o bot nao aceita/ entrega a quest (so null do reader aciona a imagem).

<a id="int-06"></a>
#### int-06 · UiPointer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | UiPointer | 0x012DB924 | [client+0xEDB924] | interface raiz EvUi (estatico) | ponteiro uint32 (estatico) | não | **vivo**: vivo (25/10/2026, 12 clientes) |

**Significado**

- FaustoBot (`UiPointer`): Ponteiro estatico para o objeto raiz da interface (EvUi).

##### No FaustoBot

**`UiPointer`**

1. `src/MFXBot.Core/Memory/UiStateReader.cs:21` `UiStateReader.UiPointer` (definicao): const long ImageBase+0xEDB924 = 0x012DB924 (privada, nao esta em GameOffsets).
2. `src/MFXBot.Core/Memory/UiStateReader.cs:22` `UiStateReader.ConfirmBoxField` (definicao): const int 0x100.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:29` `UiStateReader.ConfirmBoxOpen` (leitor): ReadUInt32(UiPointer) != 0 e ReadUInt32(ui+0x100) -> open != 0; null se qualquer leitura falha.
4. `src/MFXBot.Core/Bot/BotManager.cs:66` `BotManager.Watch` (consumidor): Vigia por conta: conta 60 s seguidos com caixa aberta e entao clica Ok (se != true zera contador, :68).
5. `src/MFXBot.Core/Bot/Reviver.cs:132` `Reviver.ConfirmOk` (consumidor): null -> FindConfirm (imagem); false -> sem Ok; true -> ponto Ok centralizado; usado no laco de revive (:58).
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): Com ConfirmBoxOpen null cai em AcceptOnceByImage; com caixa aberta e sem '!' chama AcceptInviteBox (:194); apos clicar no '!' confere (:197).
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:435` `TeamBuilder.ConfirmBoxOpen` (consumidor): Usa memoria; sem leitura, procura InviteOkTemplate na tela. Chamado em :410 (InviteMembers).
8. `src/MFXBot.Core/Caves/MailSender.cs:338` `MailSender.ConfirmOpen` (consumidor): Memoria primeiro; sem leitura, template na tela.

*Decisões que dependem dele:* Decide se ha caixa de confirmacao (convite de time, revive, correio, vigia). Leitura nula: todos os consumidores (Reviver, TeamBuilder, MailSender) caem no fallback por imagem; o BotManager.Watch trata como sem caixa.

<a id="int-07"></a>
#### int-07 · ConfirmBoxField

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | ConfirmBoxField | — | [client+0xEDB924]+0x100 | EvUi | uint32 (0/1) | não | **vivo**: vivo (25/10/2026) |

**Significado**

- FaustoBot (`ConfirmBoxField`): +0x100 vale 1 enquanto ha caixa EvUiMessageBox na tela.

##### No FaustoBot

**`ConfirmBoxField`**

1. `src/MFXBot.Core/Memory/UiStateReader.cs:21` `UiStateReader.UiPointer` (definicao): const long ImageBase+0xEDB924 = 0x012DB924 (privada, nao esta em GameOffsets).
2. `src/MFXBot.Core/Memory/UiStateReader.cs:22` `UiStateReader.ConfirmBoxField` (definicao): const int 0x100.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:29` `UiStateReader.ConfirmBoxOpen` (leitor): ReadUInt32(UiPointer) != 0 e ReadUInt32(ui+0x100) -> open != 0; null se qualquer leitura falha.
4. `src/MFXBot.Core/Bot/BotManager.cs:66` `BotManager.Watch` (consumidor): Vigia por conta: conta 60 s seguidos com caixa aberta e entao clica Ok (se != true zera contador, :68).
5. `src/MFXBot.Core/Bot/Reviver.cs:132` `Reviver.ConfirmOk` (consumidor): null -> FindConfirm (imagem); false -> sem Ok; true -> ponto Ok centralizado; usado no laco de revive (:58).
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): Com ConfirmBoxOpen null cai em AcceptOnceByImage; com caixa aberta e sem '!' chama AcceptInviteBox (:194); apos clicar no '!' confere (:197).
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:435` `TeamBuilder.ConfirmBoxOpen` (consumidor): Usa memoria; sem leitura, procura InviteOkTemplate na tela. Chamado em :410 (InviteMembers).
8. `src/MFXBot.Core/Caves/MailSender.cs:338` `MailSender.ConfirmOpen` (consumidor): Memoria primeiro; sem leitura, template na tela.

*Decisões que dependem dele:* Valor !=0 => caixa aberta. Aceita convite, confirma revive e correio, e o vigia clica Ok apos 60 s. Leitura nula: todos os consumidores (Reviver, TeamBuilder, MailSender) caem no fallback por imagem; o BotManager.Watch trata como sem caixa.

<a id="int-08"></a>
#### int-08 · InviteIconName + FlagsField

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | InviteIconName + FlagsField | — | holder(std::string do nome)+0x34 | controle de UI layWorld.lbMinRemindGroup.btMinRemind1 | uint32 flags (dinamico por varredura) | não | **vivo**: vivo (25/10/2026); endereco dinamico |

**Significado**

- FaustoBot (`InviteIconName + FlagsField`): O '!' do convite minimizado; bit 0 = visivel.

##### No FaustoBot

**`InviteIconName + FlagsField`**

1. `src/MFXBot.Core/Memory/UiStateReader.cs:23` `UiStateReader.InviteIconName` (definicao): const string 'layWorld.lbMinRemindGroup.btMinRemind1'.
2. `src/MFXBot.Core/Memory/UiStateReader.cs:24` `UiStateReader.FlagsField` (definicao): const int 0x34.
3. `src/MFXBot.Core/Memory/UiStateReader.cs:57` `UiStateReader.Locate` (leitor): Scan pelo nome ASCII (max 50), depois scan de ponteiros para ele (max 50); filtra holder%4==0, +0x10==tamanho e flags com (v&0xFF00)==0x4100; devolve holder+0x34.
4. `src/MFXBot.Core/Memory/UiStateReader.cs:26` `UiStateReader.InviteFlags` (intermediario): ConcurrentDictionary<pid,long[]> estatico: cache por PID (preenchido em :41).
5. `src/MFXBot.Core/Memory/UiStateReader.cs:35` `UiStateReader.InviteIconVisible` (leitor): Le flags de cada endereco; bit 0 => true; read sem bit => false; nada lido => null.
6. `src/MFXBot.Core/Bot/TeamBuilder.cs:179` `TeamBuilder.PrepareAccept` (consumidor): Chama InviteIconVisible so para forcar o scan e cachear o endereco.
7. `src/MFXBot.Core/Bot/TeamBuilder.cs:189` `TeamBuilder.AcceptOnce` (consumidor): null (ou ConfirmBox null) -> AcceptOnceByImage; true -> clica no '!' (MinimizedInvite) e depois no Ok; false -> so aceita se caixa aberta.

*Decisões que dependem dele:* Decide se aceita convite de time ao ver o '!'. Controle nao achado: null, AcceptOnce usa deteccao por imagem (AcceptOnceByImage). Scan pesado (ate 50x50 resultados) uma vez por PID; se falhar nao e cacheado e repete na proxima chamada.

<a id="int-09"></a>
#### int-09 · Candidato +0x60 do modal

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Candidato +0x60 do modal | 0x012CE3BC | — | global (UI) | int32 flag | não | **não medido**: hipótese em calibração |

**Significado**

- BlazesBot (`Candidato +0x60 do modal`): ADDR_MODAL + 0x60.

##### No BlazesBot

**`Candidato +0x60 do modal`**

1. `blazesbot/bot/vendedor.py:193` `CANDIDATOS_DO_MODAL` (definicao): (0x012CE35C, 0x012CE3BC)
2. `blazesbot/core/memory.py:2287` `Memory.candidato_de_endereco_booleano` (leitor): read_int -> bool ou None, sem seletor
3. `blazesbot/core/memory.py:2326` `Memory.modal_open via SeletorDeEndereco` (intermediario): candidato_rebaseado(ADDR_MODAL) = +0x60 e o candidato escolhido pelo seletor
4. `blazesbot/bot/vendedor.py:755` `prova do modal (Vendedor)` (consumidor): loop dos candidatos; julgar_booleano (calibracao.py 604) contra caixa na tela, registra placar

*Decisões que dependem dele:* So calibracao/diagnostico: o placar nao altera comportamento; em runtime o +0x60 so decide se o seletor o promover. Nula vira silencio (sem_leitura).

<a id="int-10"></a>
#### int-10 · ADDR_LOOT_WINDOW

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_LOOT_WINDOW | 0x0105B958 | — | global (UI) | int32 | não | **ver texto**: herdado do GhostBot, nunca confirmado nesta versão |

**Significado**

- BlazesBot (`ADDR_LOOT_WINDOW`): Flag da janela de loot (== 1).

##### No BlazesBot

**`ADDR_LOOT_WINDOW`**

1. `blazesbot/core/memory.py:181` `ADDR_LOOT_WINDOW` (definicao): 0x0105B958
2. `blazesbot/core/memory.py:2381` `Memory.loot_window_open` (leitor): read_int == 1; DIRETO, sem seletor (contrario do que as docstrings sugerem)
3. `blazesbot/bot/bc/routine.py:1810` `bc/routine.py` (consumidor): so entra no log do Catador

*Decisões que dependem dele:* Nao decide nada (so log). Nula -> False.

<a id="int-11"></a>
#### int-11 · Candidato +0x60 da janela de loot

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Candidato +0x60 da janela de loot | 0x0105B9B8 | — | global (UI) | int32 | não | **não medido**: hipótese em calibração |

**Significado**

- BlazesBot (`Candidato +0x60 da janela de loot`): ADDR_LOOT_WINDOW + 0x60.

##### No BlazesBot

**`Candidato +0x60 da janela de loot`**

1. `blazesbot/bot/bc/routine.py:248` `CANDIDATOS_DA_JANELA_DE_LOOT` (definicao): (0x0105B958, 0x0105B9B8)
2. `blazesbot/core/memory.py:2287` `Memory.candidato_de_endereco_booleano` (leitor): leitura crua por candidato
3. `blazesbot/bot/bc/routine.py:1769` `prova da janela de loot` (consumidor): loop (1769-1775): julgar_booleano contra o botao 'Pick up all'; so placar

*Decisões que dependem dele:* So calibracao: nenhuma decisao do bot depende; ADDR_LOOT_WINDOW+0x60 nao e lido por loot_window_open.

<a id="int-12"></a>
#### int-12 · ADDR_NOTIFICATION

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_NOTIFICATION | 0x0117097C | — | global (UI) | desconhecido | não | **morto**: morto: sem uso nem medição |

**Significado**

- BlazesBot (`ADDR_NOTIFICATION`): Ponteiro/flag de notificação.

##### No BlazesBot

**`ADDR_NOTIFICATION`**

1. `blazesbot/core/memory.py:182` `ADDR_NOTIFICATION` (definicao): 0x0117097C

*Decisões que dependem dele:* Sem consumidor real: grep em todo o repo so acha a definicao. Nada le; nula irrelevante.

<a id="int-13"></a>
#### int-13 · ADDR_F12_PRESO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_F12_PRESO | 0x0115CB88 | — | global | int32 bool | não | **vivo**: vivo; 3 de 3 rodadas; seis clientes liam 1 após o patcher |

**Significado**

- BlazesBot (`ADDR_F12_PRESO`): Booleano da tecla F12 presa (esconder jogadores/pets): preso=1, solto=0.

##### No BlazesBot

**`ADDR_F12_PRESO`**

1. `blazesbot/core/memory.py:216` `ADDR_F12_PRESO` (definicao): 0x0115CB88 (bloco de medicao 184-216)
2. `blazesbot/core/memory.py:1250` `Memory.esconder_jogadores_ativo` (leitor): le as duas bandeiras; None se alguma falha, fora de 0/1, ou discordam; interruptor USAR_BANDEIRA_DO_F12 (215)
3. `blazesbot/tools/conferir_petbug.py:153` `tools/conferir_petbug._estado_do_f12` (consumidor): relatorio de diagnostico
4. `blazesbot/core/memory.py:2724` `Memory debug_dump` (consumidor): campo do dump

*Decisões que dependem dele:* Nao decide nada no bot, so diagnostico. None = 'nao sei'.

<a id="int-14"></a>
#### int-14 · ADDR_F12_PRESO_SEGUNDA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_F12_PRESO_SEGUNDA | 0x011636BC | — | global | int32 bool | não | **vivo**: vivo; não se sabe qual é 'a' bandeira |

**Significado**

- BlazesBot (`ADDR_F12_PRESO_SEGUNDA`): Segunda bandeira redundante do F12; discordância devolve None.

##### No BlazesBot

**`ADDR_F12_PRESO_SEGUNDA`**

1. `blazesbot/core/memory.py:217` `ADDR_F12_PRESO_SEGUNDA` (definicao): 0x011636BC
2. `blazesbot/core/memory.py:1251` `Memory.esconder_jogadores_ativo` (leitor): segunda bandeira; discordancia -> None (1256)
3. `blazesbot/tools/conferir_petbug.py:153` `conferir_petbug / debug_dump` (consumidor): idem item anterior; Memory 2724

*Decisões que dependem dele:* So diagnostico. Falha ou discordancia = None.

<a id="int-15"></a>
#### int-15 · ADDR_SYSTEM_MENU (SYSTEM_MENU_VALUE)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_SYSTEM_MENU (SYSTEM_MENU_VALUE) | 0x012DC1F5 | — | global (UI) | int32 | não | **ver texto**: não enxerga o menu aberto pelo ESC (False nas duas metades); sem uso |

**Significado**

- BlazesBot (`ADDR_SYSTEM_MENU (SYSTEM_MENU_VALUE)`): Menu do sistema aberto quando == 1610612736 (0x60000000).

##### No BlazesBot

**`ADDR_SYSTEM_MENU (SYSTEM_MENU_VALUE)`**

1. `blazesbot/core/memory.py:218` `ADDR_SYSTEM_MENU` (definicao): 0x012DC1F5
2. `blazesbot/core/memory.py:731` `SYSTEM_MENU_VALUE` (definicao): 1610612736
3. `blazesbot/core/memory.py:2384` `Memory.system_menu_open` (leitor): read_int == SYSTEM_MENU_VALUE

*Decisões que dependem dele:* Sem consumidor real: nenhum chamador de system_menu_open (so docstrings 707/2033). Nula -> False; irrelevante.

<a id="int-16"></a>
#### int-16 · ADDR_UI_ROOT

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_UI_ROOT | 0x012CE340 | — | global (UI) | ponteiro estático | não | **vivo**: vivo; antiga 0x012CE2E0 morta; bag_open falhou 5/5 runs antes do rebase |

**Significado**

- BlazesBot (`ADDR_UI_ROOT`): Raiz das cadeias de UI (bolsa); rebase +0x60 de 0x012CE2E0.

##### No BlazesBot

**`ADDR_UI_ROOT`**

1. `blazesbot/core/memory.py:240` `ADDR_UI_ROOT` (definicao): 0x012CE340
2. `blazesbot/core/memory.py:2048` `Memory.bag_open` (leitor): resolve(ADDR_UI_ROOT, CHAIN_BAG_OPEN) (2049), read_int == BAG_OPEN_VALUE (2050)
3. `blazesbot/core/memory.py:876` `Memory.resolve` (leitor): anda a cadeia; elo <0x10000 ou nulo -> None
4. `blazesbot/core/memory.py:2005` `Memory.algum_painel_aberto` (intermediario): uniao de sinais; bag_open em 2044
5. `blazesbot/bot/pacote_de_coragem.py:174` `pacote_de_coragem` (consumidor): ja aberta? senao aperta tecla e espera (182)
6. `blazesbot/bot/ui_do_jogo.py:678` `ui_do_jogo desobstruir` (consumidor): painel_aberto=ctx.memory.algum_painel_aberto: fecha paineis com ESC ate devolver False
7. `blazesbot/core/memory.py:2729` `debug_dump` (consumidor): campo cru da bolsa

*Decisões que dependem dele:* Decide abrir a bolsa e fechar paineis. addr None -> bag_open False (nao distingue fechada de nao li); algum_painel_aberto pode devolver False errado.

<a id="int-17"></a>
#### int-17 · ADDR_DIALOG_ROOT

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_DIALOG_ROOT | 0x0117B2DC | — | global (UI) | ponteiro estático | não | **vivo**: vivo desde 02/09/2026; template ainda decide (1 evento medido) |

**Significado**

- BlazesBot (`ADDR_DIALOG_ROOT`): Raiz da cadeia do diálogo de NPC; rebase +0x60 (herdado 0x0117B27C?).

##### No BlazesBot

**`ADDR_DIALOG_ROOT`**

1. `blazesbot/core/memory.py:656` `ADDR_DIALOG_ROOT` (definicao): 0x0117B2DC (ja rebaseado)
2. `blazesbot/core/memory.py:1995` `Memory.dialog_open` (leitor): resolve(ADDR_DIALOG_ROOT, CHAIN_DIALOG) e compara com 16775/16774; outro valor devolve None
3. `blazesbot/bot/rajada_de_npc.py:119` `rajada_de_npc.memoria_diz_fechado` (consumidor): dialog_open() is False veta o 'aberto' da imagem (MEMORIA_VETA_O_LINK=True, 111); usado em _sem_veto (127, passado a espera.ate 163) e ui_do_jogo.py:1680
4. `blazesbot/bot/ui_do_jogo.py:1641` `UIService._clicar_no_npc_e_no_link` (consumidor): log do estado do dialogo (1641, 1689) e decide, via memoria_diz_fechado (1680), nao clicar no link se a memoria diz fechado
5. `blazesbot/bot/medicao_do_dialogo.py:77` `MedicaoDoDialogo.comparar` (consumidor): compara imagem x memoria so para medicao (MEDIR_DIALOGO_PELA_MEMORIA=True); chamado de ui_do_jogo.py:1375
6. `blazesbot/core/memory.py:2046` `Memory.algum_painel_aberto` (consumidor): ultimo sinal da uniao: dialog_open() is True
7. `blazesbot/bot/espiral_de_dialogo.py:129` `espiral_de_dialogo / ui_do_jogo._clicar_no_npc` (consumidor): usam rajada_de_npc.clicar_ate_abrir (tambem ui_do_jogo.py:1344,1627) e herdam o veto da memoria
8. `main.py:392` `main.run_check` (consumidor): diagnostico em validacao

*Decisões que dependem dele:* Veto de seguranca: se a memoria afirma diagnostico FECHADO apesar da imagem dizer aberto, o bot nao clica no link (o clique cairia no chao e o personagem andaria). Cadeia ou valor desconhecido: None, nenhum veto, decide a imagem. Tambem entra em algum_painel_aberto (True fecha o ESC).

<a id="int-18"></a>
#### int-18 · CHAIN_DIALOG

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CHAIN_DIALOG | — | +0x70,+0x56C,+0xC,+0x4,+0x42C,+0x1F8,+0x240 | UI (de ADDR_DIALOG_ROOT) | cadeia int32 | não | **vivo**: vivo; DIALOGO_ABERTO_VALOR=16775 e DIALOGO_FECHADO_VALOR=16774; N/N+1 como a bolsa |

**Significado**

- BlazesBot (`CHAIN_DIALOG`): Cadeia de sete níveis; valores 16774 (fechado) / 16775 (aberto, 0x4187).

##### No BlazesBot

**`CHAIN_DIALOG`**

1. `blazesbot/core/memory.py:657` `CHAIN_DIALOG` (definicao): [0x70,0x56C,0xC,0x4,0x42C,0x1F8,0x240]
2. `blazesbot/core/memory.py:658` `DIALOGO_ABERTO_VALOR / DIALOGO_FECHADO_VALOR` (definicao): 16775 e 16774 (659)
3. `blazesbot/core/memory.py:1995` `Memory.dialog_open` (leitor): resolve + read_int + mapeia valor
4. `blazesbot/bot/rajada_de_npc.py:119` `rajada_de_npc.memoria_diz_fechado` (consumidor): dialog_open() is False veta o 'aberto' da imagem (MEMORIA_VETA_O_LINK=True, 111); usado em _sem_veto (127, passado a espera.ate 163) e ui_do_jogo.py:1680
5. `blazesbot/bot/ui_do_jogo.py:1641` `UIService._clicar_no_npc_e_no_link` (consumidor): log do estado do dialogo (1641, 1689) e decide, via memoria_diz_fechado (1680), nao clicar no link se a memoria diz fechado
6. `blazesbot/bot/medicao_do_dialogo.py:77` `MedicaoDoDialogo.comparar` (consumidor): compara imagem x memoria so para medicao (MEDIR_DIALOGO_PELA_MEMORIA=True); chamado de ui_do_jogo.py:1375
7. `blazesbot/core/memory.py:2046` `Memory.algum_painel_aberto` (consumidor): ultimo sinal da uniao: dialog_open() is True
8. `blazesbot/bot/espiral_de_dialogo.py:129` `espiral_de_dialogo / ui_do_jogo._clicar_no_npc` (consumidor): usam rajada_de_npc.clicar_ate_abrir (tambem ui_do_jogo.py:1344,1627) e herdam o veto da memoria
9. `main.py:392` `main.run_check` (consumidor): diagnostico em validacao

*Decisões que dependem dele:* Mesma decisao do ADDR_DIALOG_ROOT. Valor fora de {16774,16775} devolve None: nunca vira False calado.

<a id="int-19"></a>
#### int-19 · ADDR_QUEST_ABERTO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_QUEST_ABERTO | 0x012D0C78 | — | global (UI) | int32 | não | **vivo**: vivo; 3/3 rodadas e controle negativo 5/5; guardado por USAR_PAINEL_POR_MEMORIA |

**Significado**

- BlazesBot (`ADDR_QUEST_ABERTO`): 0 fechado, 1 aberto para o painel Quest.

##### No BlazesBot

**`ADDR_QUEST_ABERTO`**

1. `blazesbot/core/memory.py:679` `ADDR_QUEST_ABERTO` (definicao): 0x012D0C78; guardado por USAR_PAINEL_POR_MEMORIA=True (673)
2. `blazesbot/core/memory.py:2354` `Memory.quest_aberto` (leitor): read_int(ADDR_QUEST_ABERTO)==1; None se leitura falhar ou interruptor desligado
3. `blazesbot/core/memory.py:2042` `Memory.algum_painel_aberto` (intermediario): uniao dos sinais: quest_aberto() True => painel aberto
4. `blazesbot/core/janelas_abertas.py:256` `janelas_abertas.desobstruir` (intermediario): depois de cada ESC pergunta painel_aberto(); False => para de apertar ESC
5. `blazesbot/bot/ui_do_jogo.py:678` `UIService.desobstruir_a_cena` (consumidor): passa ctx.memory.algum_painel_aberto como painel_aberto; chamado em ui_do_jogo.py:704 e 1749
6. `blazesbot/core/memory.py:2696` `Memory.probe` (consumidor): entra no diagnostico 'quest aberto'

*Decisões que dependem dele:* Decide se o bot continua apertando ESC para tirar janela da frente e se a cena esta desobstruida antes de clicar. Sinal de uma via: None/False nao prova tela limpa; leitura falha vira None => o laco depende dos outros sinais e da imagem.

<a id="int-20"></a>
#### int-20 · ADDR_PAINEL_ABERTO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_PAINEL_ABERTO | 0x012CE3D8 | — | global (UI) | ponteiro/zero | não | **vivo**: vivo só como sinal de uma via (zero refutado 7 vezes) |

**Significado**

- BlazesBot (`ADDR_PAINEL_ABERTO`): 0 ou ponteiro de heap: ponteiro => diálogo de UI à frente; zero NÃO prova nada. janelas_da_ui o descreve como a última janela FOCADA.

##### No BlazesBot

**`ADDR_PAINEL_ABERTO`**

1. `blazesbot/core/memory.py:709` `ADDR_PAINEL_ABERTO` (definicao): 0x012CE3D8; zero e refutado como prova
2. `blazesbot/core/memory.py:2376` `Memory.dialogo_de_ui_a_frente` (leitor): read_uint e bool(v); None se falhar ou USAR_PAINEL_POR_MEMORIA=False
3. `blazesbot/core/memory.py:2702` `Memory.probe` (leitor): valor cru da bandeira para diagnostico
4. `blazesbot/core/memory.py:2040` `Memory.algum_painel_aberto` (intermediario): uniao: dialogo_de_ui_a_frente() True => painel aberto
5. `blazesbot/core/janelas_abertas.py:256` `janelas_abertas.desobstruir` (intermediario): painel_aberto() False apos ESC => para de apertar ESC
6. `blazesbot/bot/ui_do_jogo.py:678` `UIService.desobstruir_a_cena` (consumidor): passa algum_painel_aberto; usado em 704 e 1749

*Decisões que dependem dele:* So o True decide (ha dialogo na frente: continua ESC/nao clica). Zero nao prova tela limpa (refutado 7 vezes); None = nao sei, a decisao cai nos outros sinais.

<a id="int-21"></a>
#### int-21 · ADDR_PAINEL_SEGUNDA_FENDA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_PAINEL_SEGUNDA_FENDA | 0x012CE3E0 | — | global (UI) | ponteiro/zero | não | **ver texto**: reprovada; só diagnóstico |

**Significado**

- BlazesBot (`ADDR_PAINEL_SEGUNDA_FENDA`): Vizinha da bandeira de painel; hipótese reprovada.

##### No BlazesBot

**`ADDR_PAINEL_SEGUNDA_FENDA`**

1. `blazesbot/core/memory.py:714` `ADDR_PAINEL_SEGUNDA_FENDA` (definicao): 0x012CE3E0; hipotese reprovada
2. `blazesbot/core/memory.py:2704` `Memory.probe` (leitor): read_uint cru so para mostrar no diagnostico ('2a fenda (cru)')
3. `main.py:287` `run_check` (consumidor): chama Memory.probe e imprime o campo '2a fenda (cru)'; so diagnostico, nao decide nada

*Decisões que dependem dele:* Sem consumidor de decisao: so aparece no probe/diagnostico; nenhuma decisao do bot depende. Falha de leitura mostra None.

<a id="int-22"></a>
#### int-22 · VTABLE_DA_JANELA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | VTABLE_DA_JANELA | 0x00F33CC4 | — | objeto de janela de UI | vtable (VA) | não | **vivo**: vivo |

**Significado**

- BlazesBot (`VTABLE_DA_JANELA`): Janela de 1º nível (layX.frmY); controles filhos usam 0xF336C4/0xF33B34 e não têm relógio.

##### No BlazesBot

**`VTABLE_DA_JANELA`**

1. `blazesbot/core/janelas_da_ui.py:31` `VTABLE_DA_JANELA` (definicao): 0xF33CC4.
2. `blazesbot/core/janelas_da_ui.py:50` `janelas_da_ui.vtable` (leitor): Le 4 bytes do objeto.
3. `blazesbot/core/janelas_da_ui.py:67` `janelas_da_ui._objetos_dos_textos` (leitor): Filtra candidatos com vtable == VTABLE_DA_JANELA.
4. `blazesbot/core/janelas_da_ui.py:72` `janelas_da_ui.achar` (consumidor): Devolve o objeto da janela pelo nome.
5. `blazesbot/core/janelas_da_ui.py:94` `janelas_da_ui.janelas_visiveis` (consumidor): Lista as janelas visiveis.
6. `blazesbot/core/mapa_grande.py:206` `mapa_grande._mapa_na_memoria` (consumidor): Revalida o objeto guardado; se a vtable mudou, procura de novo (207).
7. `blazesbot/bot/prova_de_travamento.py:36` `prova_de_travamento.guardar` (consumidor): Lista as janelas visiveis para a prova.

*Decisões que dependem dele:* Distingue janela de 1o nivel de controle filho. Vtable errada (cliente novo): achar devolve None, _mapa_na_memoria devolve None e mapa_grande cai para a TELA (_mapa_na_tela, linha 217); janelas_visiveis devolve [] e a prova de travamento registra lista vazia.

<a id="int-23"></a>
#### int-23 · CAMPO_DO_NOME

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CAMPO_DO_NOME | — | +0x20C | objeto de janela | ponteiro | não | **vivo**: vivo |

**Significado**

- BlazesBot (`CAMPO_DO_NOME`): Ponteiro para texto do layout (~7.400 objetos por cliente).

##### No BlazesBot

**`CAMPO_DO_NOME`**

1. `blazesbot/core/janelas_da_ui.py:32` `CAMPO_DO_NOME` (definicao): 0x20C.
2. `blazesbot/core/janelas_da_ui.py:35` `_PRIMEIRO_NIVEL` (definicao): regex rb'lay[A-Za-z]+\.[A-Za-z0-9_]+\x00'.
3. `blazesbot/core/janelas_da_ui.py:66` `janelas_da_ui._objetos_dos_textos` (leitor): objeto = endereco do ponteiro - CAMPO_DO_NOME.
4. `blazesbot/core/janelas_da_ui.py:76` `janelas_da_ui.achar` (leitor): Varre o heap atras do texto do nome.
5. `blazesbot/core/janelas_da_ui.py:99` `janelas_da_ui.janelas_visiveis` (leitor): Varre o heap com a regex.
6. `blazesbot/core/mapa_grande.py:207` `mapa_grande._mapa_na_memoria` (consumidor): achar(ctx.memory, NOME_DA_JANELA).
7. `blazesbot/bot/prova_de_travamento.py:36` `prova_de_travamento.guardar` (consumidor): janelas_visiveis para o log.

*Decisões que dependem dele:* Acha o objeto pelo ponteiro +0x20C ao texto. Nao achado: mapa_grande vai para a tela. Custo ~1,5-3 s por busca, por isso o objeto e cacheado por (pid,hwnd) (MG:204).

<a id="int-24"></a>
#### int-24 · CAMPO_DO_RELOGIO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CAMPO_DO_RELOGIO | — | +0x33C | objeto de janela | uint32 | não | **vivo**: vivo |

**Significado**

- BlazesBot (`CAMPO_DO_RELOGIO`): GetTickCount que só anda enquanto a janela é desenhada; atraso <=300 ms = visível.

##### No BlazesBot

**`CAMPO_DO_RELOGIO`**

1. `blazesbot/core/janelas_da_ui.py:33` `CAMPO_DO_RELOGIO` (definicao): 0x33C.
2. `blazesbot/core/janelas_da_ui.py:34` `ATRASO_DE_JANELA_VISIVEL_MS` (definicao): 300 ms.
3. `blazesbot/core/janelas_da_ui.py:84` `janelas_da_ui.visivel` (leitor): Le uint32 em objeto+0x33C e compara com GetTickCount (87-91).
4. `blazesbot/core/janelas_da_ui.py:102` `janelas_da_ui.janelas_visiveis` (intermediario): Filtra por visivel().
5. `blazesbot/core/mapa_grande.py:211` `mapa_grande._mapa_na_memoria` (consumidor): Retorna visivel() como estado do mapa.
6. `blazesbot/core/mapa_grande.py:216` `mapa_grande._mapa_aberto` (consumidor): Memoria primeiro, tela de reserva.
7. `blazesbot/core/mapa_grande.py:258` `mapa_grande._apertar_ate` (consumidor): So aperta M se o estado for o contrario do querido; sem leitura nao aperta (260).
8. `blazesbot/bot/retorno_ao_spot.py:99` `retorno_ao_spot (abrir/fechar)` (consumidor): mapa_grande.abrir; fechar na linha 124.
9. `blazesbot/bot/prova_de_travamento.py:36` `prova_de_travamento.guardar` (consumidor): janelas_visiveis para o log do travamento.

*Decisões que dependem dele:* Decide se aperta M para abrir/fechar o mapa grande. Leitura None: cai para a tela; se tambem None, _apertar_ate retorna False sem apertar (nao mexe as cegas). Relogio falho em janela visivel = mapa 'fechado' e M apertado a mais (mitigado pelo desfazer em MG:283).

<a id="int-25"></a>
#### int-25 · Janela+0x27C (retângulo)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Janela+0x27C (retângulo) | — | +0x27C | objeto de janela | 4 int32 | não | **ver texto**: so documentado; sem leitor no codigo |

**Significado**

- BlazesBot (`Janela+0x27C (retângulo)`): Retângulo (esquerda, cima, direita, baixo) em coordenadas do cliente.

##### No BlazesBot

**`Janela+0x27C (retângulo)`**

1. `blazesbot/core/janelas_da_ui.py:9` `docstring de janelas_da_ui` (definicao): Comentario: retangulo em +0x27C (esq, cima, dir, baixo) em coord. do cliente.

*Decisões que dependem dele:* Sem consumidor real: nenhuma constante, leitura ou chamador de +0x27C em blazesbot/ (so o docstring). Nenhuma decisao depende dele.

<a id="int-26"></a>
#### int-26 · Janela+0x240 bit0 / +0x8 / 0x12CE3D8

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Janela+0x240 bit0 / +0x8 / 0x12CE3D8 | — | +0x240 bit0; +0x8; estático 0x012CE3D8 | objeto de janela | candidatos | não | **morto**: REPROVADOS; so comentario |

**Significado**

- BlazesBot (`Janela+0x240 bit0 / +0x8 / 0x12CE3D8`): Candidatos a 'janela aberta'.

##### No BlazesBot

**`Janela+0x240 bit0 / +0x8 / 0x12CE3D8`**

1. `blazesbot/core/janelas_da_ui.py:13` `docstring de janelas_da_ui` (definicao): Comentario registra +0x240 bit0, +0x8 e 0x12CE3D8 como reprovados.

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le esses candidatos. Nenhuma decisao depende; servem so de aviso para nao serem reusados.

<a id="int-27"></a>
#### int-27 · medicao_do_dialogo 0x4187

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | medicao_do_dialogo 0x4187 | 0x00004187 | — | UI | valor | não | **não medido**: documentação |

**Significado**

- BlazesBot (`medicao_do_dialogo 0x4187`): Mesma constante 16775 do diálogo aberto, vista como dialogWindow no FaustoBot.

##### No BlazesBot

**`medicao_do_dialogo 0x4187`**

1. `blazesbot/bot/medicao_do_dialogo.py:14` `comentario de modulo` (definicao): texto: dialogWindow==0x4187 = 16775 do FaustoBot/Raaski; sem constante de codigo
2. `blazesbot/core/memory.py:651` `Memory.dialog_open (constante 16775)` (intermediario): a constante real no codigo vem de memory.py (comentario em 651-652: 16774 fechado, 16775 aberto)
3. `blazesbot/bot/medicao_do_dialogo.py:73` `MedicaoDoDialogo.comparar` (consumidor): compara imagem x memoria so para medir; instanciada em ui_do_jogo.py:563 e chamada em 1375

*Decisões que dependem dele:* O valor 0x4187 em si nao e lido: e apenas comentario. A decisao do dialogo continua sendo UIDoJogo._dialogo_pela_imagem; a memoria so e medida lado a lado e nao muda a resposta. Falha da leitura de memoria nao afeta o fluxo.

<a id="int-28"></a>
#### int-28 · ADDR_SURROUNDINGS (seletor)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_SURROUNDINGS (seletor) | 0x012CE2DC | — | global (UI) | ponteiro estático | não | **ver texto**: herdado; candidato +0x60 = 0x012CE33C (ADDR_UI_ROOT-4); só decide com painel aberto |

**Significado**

- BlazesBot (`ADDR_SURROUNDINGS (seletor)`): Raiz do primeiro resultado do painel Arredores; texto 'Nome [x,y]'.

##### No BlazesBot

**`ADDR_SURROUNDINGS (seletor)`**

1. `blazesbot/core/memory.py:465` `ADDR_SURROUNDINGS` (definicao): 0x012CE2DC; candidato rebaseado +0x60 = 0x012CE33C
2. `blazesbot/core/memory.py:2225` `Memory.surroundings_first` (leitor): SeletorDeEndereco.escolher('surroundings', ADDR_SURROUNDINGS, _valor_arredores, isinstance dict) e depois _valor_arredores(base)
3. `blazesbot/core/rebase.py:153` `SeletorDeEndereco.escolher` (intermediario): mede 0x012CE2DC e o candidato +0x60=0x012CE33C; decide uma vez
4. `blazesbot/core/memory.py:2263` `Memory._valor_arredores` (intermediario): resolve(base, CHAIN_SURROUNDINGS) (2265), le texto direto e por ponteiro em +0x64 e extrai nome e [x,y] por regex
5. `blazesbot/bot/ui_do_jogo.py:1101` `UIService._esperar_resultado_da_busca` (consumidor): laco ate LIMITE_DA_ESPERA_DO_RESULTADO; apos BUSCAS_ANTES_DE_DESISTIR_DA_LEITURA buscas sem leitura para de esperar; chamado em buscar_npc (1053)
6. `blazesbot/bot/navegacao.py:1826` `Navigator.travel_via_surroundings` (consumidor): confere nome do 1o resultado (confirmar_nome) antes de clicar; usado por bc/vendor.py:140
7. `main.py:391` `main.run_check` (consumidor): diagnostico 'EM VALIDACAO'

*Decisões que dependem dele:* Decide se o bot clica no 1o resultado da busca de arredores (nome confere com o esperado, coords esperadas para wait_until_still). Leitura None: _esperar_resultado_da_busca devolve None e o bot segue as cegas pelo texto digitado (apos varias buscas sem leitura desiste de esperar); travel_via_surroundings clica mesmo sem info, sem conferencia.

<a id="int-29"></a>
#### int-29 · CHAIN_SURROUNDINGS

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CHAIN_SURROUNDINGS | — | +0x18,+0x8C,+0x3C | UI (de ADDR_SURROUNDINGS) | cadeia | não | **não medido**: hipótese; leitura direta e por ponteiro testadas |

**Significado**

- BlazesBot (`CHAIN_SURROUNDINGS`): Cadeia até o texto do primeiro resultado.

##### No BlazesBot

**`CHAIN_SURROUNDINGS`**

1. `blazesbot/core/memory.py:466` `CHAIN_SURROUNDINGS` (definicao): [0x18, 0x8C, 0x3C]
2. `blazesbot/core/memory.py:2265` `Memory._valor_arredores` (leitor): resolve(base, CHAIN_SURROUNDINGS)
3. `blazesbot/core/memory.py:2225` `Memory.surroundings_first` (leitor): SeletorDeEndereco.escolher('surroundings', ADDR_SURROUNDINGS, _valor_arredores, isinstance dict) e depois _valor_arredores(base)
4. `blazesbot/bot/ui_do_jogo.py:1101` `UIService._esperar_resultado_da_busca` (consumidor): laco ate LIMITE_DA_ESPERA_DO_RESULTADO; apos BUSCAS_ANTES_DE_DESISTIR_DA_LEITURA buscas sem leitura para de esperar; chamado em buscar_npc (1053)
5. `blazesbot/bot/navegacao.py:1826` `Navigator.travel_via_surroundings` (consumidor): confere nome do 1o resultado (confirmar_nome) antes de clicar; usado por bc/vendor.py:140
6. `main.py:391` `main.run_check` (consumidor): diagnostico 'EM VALIDACAO'

*Decisões que dependem dele:* Decide se o bot clica no 1o resultado da busca de arredores (nome confere com o esperado, coords esperadas para wait_until_still). Leitura None: _esperar_resultado_da_busca devolve None e o bot segue as cegas pelo texto digitado (apos varias buscas sem leitura desiste de esperar); travel_via_surroundings clica mesmo sem info, sem conferencia. Cadeia que nao resolve devolve None (ver estado: hipotese).

<a id="int-30"></a>
#### int-30 · OFF_SURROUNDINGS_TEXT

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_SURROUNDINGS_TEXT | — | +0x64 | UI | string | não | **ver texto**: nenhuma interpretação confirmada em log |

**Significado**

- BlazesBot (`OFF_SURROUNDINGS_TEXT`): Texto text="Nome [x,y]".

##### No BlazesBot

**`OFF_SURROUNDINGS_TEXT`**

1. `blazesbot/core/memory.py:467` `OFF_SURROUNDINGS_TEXT` (definicao): 0x64
2. `blazesbot/core/memory.py:2270` `Memory._valor_arredores` (leitor): read_string_direct(ptr+0x64, 120) e read_string(ptr, offset=0x64, 120) (2272), regex text="Nome [x,y]" (2278)
3. `blazesbot/core/memory.py:2225` `Memory.surroundings_first` (leitor): SeletorDeEndereco.escolher('surroundings', ADDR_SURROUNDINGS, _valor_arredores, isinstance dict) e depois _valor_arredores(base)
4. `blazesbot/bot/ui_do_jogo.py:1101` `UIService._esperar_resultado_da_busca` (consumidor): laco ate LIMITE_DA_ESPERA_DO_RESULTADO; apos BUSCAS_ANTES_DE_DESISTIR_DA_LEITURA buscas sem leitura para de esperar; chamado em buscar_npc (1053)
5. `blazesbot/bot/navegacao.py:1826` `Navigator.travel_via_surroundings` (consumidor): confere nome do 1o resultado (confirmar_nome) antes de clicar; usado por bc/vendor.py:140
6. `main.py:391` `main.run_check` (consumidor): diagnostico 'EM VALIDACAO'

*Decisões que dependem dele:* Decide se o bot clica no 1o resultado da busca de arredores (nome confere com o esperado, coords esperadas para wait_until_still). Leitura None: _esperar_resultado_da_busca devolve None e o bot segue as cegas pelo texto digitado (apos varias buscas sem leitura desiste de esperar); travel_via_surroundings clica mesmo sem info, sem conferencia.

<a id="int-31"></a>
#### int-31 · ADDR_SUR_ROOT / CHAIN_SUR_FIRST / OFF_SUR_TEXT

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_SUR_ROOT / CHAIN_SUR_FIRST / OFF_SUR_TEXT | 0x012CE2DC | — | global (UI) | duplicata | não | **morto**: MORTO: constantes duplicadas sem uso |

**Significado**

- BlazesBot (`ADDR_SUR_ROOT / CHAIN_SUR_FIRST / OFF_SUR_TEXT`): Duplicata de ADDR_SURROUNDINGS/CHAIN_SURROUNDINGS/OFF_SURROUNDINGS_TEXT (0x012CE2DC; [0x18,0x8C,0x3C]; 0x64).

##### No BlazesBot

**`ADDR_SUR_ROOT / CHAIN_SUR_FIRST / OFF_SUR_TEXT`**

1. `blazesbot/core/memory.py:634` `ADDR_SUR_ROOT` (definicao): 0x012CE2DC, duplicata de ADDR_SURROUNDINGS
2. `blazesbot/core/memory.py:635` `CHAIN_SUR_FIRST` (definicao): [0x18,0x8C,0x3C], duplicata de CHAIN_SURROUNDINGS
3. `blazesbot/core/memory.py:636` `OFF_SUR_TEXT` (definicao): 0x64, duplicata de OFF_SURROUNDINGS_TEXT

*Decisões que dependem dele:* Sem consumidor real: as tres constantes so existem nas linhas 634-636 (inventario dizia 640-642); grep em blazesbot, main.py nao acha uso. Nenhuma decisao depende.

### Mapa

<a id="map-01"></a>
#### map-01 · Cursor do mapa grande (string 'x,y') = MapCursorTextPointer = MapCursorTextChain

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Cursor do mapa grande (string 'x,y') | — | — | std::string do cursor | endereço dinâmico por cliente (heap), string tam/cap em +0x10/+0x14 | não | **vivo**: vivo com VARREDURA_POR_ASSINATURA=True; descartado se mais de uma muda |
| FaustoBot | MapCursorTextPointer | 0x01178090 | [[[client+0xD78090]+0x0]+0x14]+0x24 | mapa grande (estatico) | cadeia de ponteiros -> string | não | **vivo**: vivo (12/10/2026) |
| FaustoBot | MapCursorTextChain | — | 0x0, 0x14, 0x24 | mapa grande | long[] | não | **vivo**: vivo |

**Significado**

- BlazesBot (`Cursor do mapa grande (string 'x,y')`): Coordenada de mundo sob o cursor, achada por diferença entre duas varreduras com padrão rb'-?\d{1,5},-?\d{1,5}\x00'.
- FaustoBot (`MapCursorTextPointer`): Ponteiro estatico; a cadeia chega no texto 'x,y' sob o cursor no mapa grande.
- FaustoBot (`MapCursorTextChain`): Offsets aplicados em sequencia pelo ResolvePointer a partir do estatico.

##### No BlazesBot

**`Cursor do mapa grande (string 'x,y')`**

1. `blazesbot/core/mapa_grande.py:46` `VARREDURA_POR_ASSINATURA` (definicao): interruptor True: varre o heap por assinatura (cap=15, tam 3..11) em vez da regex
2. `blazesbot/core/mapa_grande.py:49` `_FORMA / _PADRAO_DA_VARREDURA` (definicao): regex ^(-?\d{1,5}),(-?\d{1,5})$; o padrao bruto da regex (linha 50) so e usado com o interruptor False (linha 166)
3. `blazesbot/core/mapa_grande.py:114` `ler_o_cursor` (leitor): le 24 bytes no endereco; tamanho em +0x10, capacidade em +0x14 (SSO, cap==15, tam 3..11); casa _FORMA e devolve (x,y)
4. `blazesbot/core/mapa_grande.py:140` `_por_assinatura` (intermediario): varre o heap privado (janelas_da_ui.heap, linha 146) atras de strings SSO 'x,y' terminadas em 0
5. `blazesbot/core/mapa_grande.py:157` `achar_o_cursor` (intermediario): passa o mouse em 2 pontos e fica com o unico candidato que mudou (refaz p1 se mais de um); guarda em _ENDERECO_POR_PID (linha 185)
6. `blazesbot/core/mapa_grande.py:189` `o_cursor` (intermediario): devolve o endereco guardado por (pid,hwnd) se ainda le; senao descarta e varre
7. `blazesbot/core/mapa_grande.py:129` `_ler_em` (consumidor): posta o mouse no pixel e le o cursor; usado por mirar (linha 319) e _ler_confirmado (384)
8. `blazesbot/core/mapa_grande.py:412` `placas / _ler_confirmado` (consumidor): leitura dupla do cursor em cada placa de passagem para obter a coordenada de mundo
9. `blazesbot/bot/retorno_ao_spot.py:102` `retorno_ao_spot (volta ao spot)` (consumidor): obtem o endereco; None aborta a volta com 'sem cursor'; passa a _mirar_com_chute (106, def 154, mirar em 159/161) e placas (108)

*Decisões que dependem dele:* A volta ao spot pelo mapa grande depende dele para mirar o pixel de uma coordenada de mundo. Se a varredura nao achar exatamente 1 candidata que mude, o_cursor devolve None e retorno_ao_spot loga 'nao achei a coordenada sob o cursor do mapa' e retorna 'sem cursor' (sem clicar). Leitura invalida depois de guardado: o endereco e descartado e re-varrido.

##### No FaustoBot

**`MapCursorTextPointer`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:193` `GameOffsets.MapCursorTextPointer` (definicao): const long ImageBase+0xD78090 = 0x01178090.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:194` `GameOffsets.MapCursorTextChain` (definicao): static readonly long[] {0x0, 0x14, 0x24}.
3. `src/MFXBot.Core/Memory/GameProcess.cs:53` `GameProcess.ResolvePointer` (leitor): Para cada offset le uint32 no endereco atual (null ou <0x1000 aborta, :59) e soma o offset; o ultimo valor e o endereco do texto, sem desreferenciar.
4. `src/MFXBot.Core/Memory/MapReader.cs:8` `MapReader.CursorCoord` (leitor): Chama ResolvePointer, le ReadString(address,24), divide por ',' e faz int.TryParse; null se algo falha.
5. `src/MFXBot.Core/Bot/Navigator.cs:911` `Navigator.Hover` (intermediario): Move o mouse ao ponto (duas vezes, com esperas) e devolve _map.CursorCoord() (:917); _map criado em :45.
6. `src/MFXBot.Core/Bot/Navigator.cs:819` `Navigator.BigMapStep` (consumidor): Mede escala do mapa com 3 Hovers (:830-833), re-centraliza (:879) e ajusta cursor (:864); chamado por MoveTo em :69.

*Decisões que dependem dele:* Decide se o Navigator anda pelo mapa grande ou pelo minimapa. Hover null ou escala <2 px: Warn 'mapa grande nao respondeu', CloseMap e MinimapStep (Navigator.cs:834-838). Leitura nula e tratada como mapa nao respondeu.

**`MapCursorTextChain`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:193` `GameOffsets.MapCursorTextPointer` (definicao): const long ImageBase+0xD78090 = 0x01178090.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:194` `GameOffsets.MapCursorTextChain` (definicao): static readonly long[] {0x0, 0x14, 0x24}.
3. `src/MFXBot.Core/Memory/GameProcess.cs:53` `GameProcess.ResolvePointer` (leitor): Para cada offset le uint32 no endereco atual (null ou <0x1000 aborta, :59) e soma o offset; o ultimo valor e o endereco do texto, sem desreferenciar.
4. `src/MFXBot.Core/Memory/MapReader.cs:8` `MapReader.CursorCoord` (leitor): Chama ResolvePointer, le ReadString(address,24), divide por ',' e faz int.TryParse; null se algo falha.
5. `src/MFXBot.Core/Bot/Navigator.cs:911` `Navigator.Hover` (intermediario): Move o mouse ao ponto (duas vezes, com esperas) e devolve _map.CursorCoord() (:917); _map criado em :45.
6. `src/MFXBot.Core/Bot/Navigator.cs:819` `Navigator.BigMapStep` (consumidor): Mede escala do mapa com 3 Hovers (:830-833), re-centraliza (:879) e ajusta cursor (:864); chamado por MoveTo em :69.

*Decisões que dependem dele:* Mesma decisao do MapCursorTextPointer; se um elo da cadeia for nulo, ResolvePointer devolve null e o Navigator volta ao minimapa.

<a id="map-02"></a>
#### map-02 · PlayerSceneHolder

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | PlayerSceneHolder | — | [[[[jogador+0x7F8]+0x14C]+0x10C]+0xEC]+0x14 (primeiro elo le jogador+0x7F8 direto, offset 0) | jogador | cadeia de ponteiros | não | **vivo**: vivo (conferido em 12 contas) |

**Significado**

- FaustoBot (`PlayerSceneHolder`): Início da cadeia até o nome da área atual (minimapa).

##### No FaustoBot

**`PlayerSceneHolder`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:103` `GameOffsets.PlayerSceneHolder` (definicao): const int 0x7F8, primeiro elo.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:29` `PlayerReader.Location` (leitor): p = PlayerObject + 0x7F8; o laço 30-35 desreferencia off 0, SceneClass, SceneAreaUser, AreaUserCurrent (cada elo >=0x10000 senão null).
3. `src/MFXBot.Core/Memory/PlayerReader.cs:9` `PlayerReader.PlayerObject` (intermediario): Endereço do objeto do personagem (PlayerPointer); null fora do jogo.
4. `src/MFXBot.Core/Caves/CaveKit.cs:625` `CaveKit.InStone / WrongCharmException` (consumidor): Location == 'Stone City' (625); nome da área na exceção do charm errado (649).
5. `src/MFXBot.Core/Caves/NpcTalker.cs:205` `NpcTalker` (consumidor): Guarda mapa inicial e detecta mudança de mapa (314).
6. `src/MFXBot.Core/Caves/CwcBot.cs:189` `CwcBot` (consumidor): Log de revive fora da cave (189); 'Área desconhecida' (1139); InMdv ('Moon Dragon Village') em 1191.
7. `src/MFXBot.Core/Caves/HhBot.cs:515` `HhBot` (consumidor): Location em 'West Suburb of Stone City'/'Outside Black Wind Camp'/'Black Wind Camp Dungeon'.
8. `src/MFXBot.App/UiBridge.cs:629` `UiBridge.SendStatus / HomeView` (consumidor): Exibe a área na interface (HomeView 195,197).

*Decisões que dependem dele:* Decide ações dependentes de área (estar na Stone City, mudança de mapa, charm errado, cave desconhecida). Qualquer elo falho/nulo => Location null: InStone false, NpcTalker não detecta mudança, CwcBot trata como área desconhecida, HhBot não reconhece mapas.

<a id="map-03"></a>
#### map-03 · SceneClass

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | SceneClass | — | [jogador+0x7F8]+0x14C | holder de cena (jogador+0x7F8) | uint32 (ptr) | não | **vivo**: vivo (22/10/2026) |

**Significado**

- FaustoBot (`SceneClass`): Ponteiro para SSceneClass dentro do holder.

##### No FaustoBot

**`SceneClass`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:104` `GameOffsets.SceneClass` (definicao): const int 0x14C.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:30` `PlayerReader.Location` (leitor): 2º elemento do array de offsets {0, SceneClass, SceneAreaUser, AreaUserCurrent}; lido na 2ª volta (linhas 30-35).
3. `src/MFXBot.Core/Memory/PlayerReader.cs:34` `PlayerReader.Location` (consumidor): p = next vira base do próximo elo; resultado final entra nos consumidores de Location (CaveKit 625, NpcTalker 205/314, CwcBot 1191, HhBot 515, UiBridge 629).

*Decisões que dependem dele:* Elo intermediário da cadeia de Location. Leitura falha ou <0x10000 => Location null (mesma consequência do item PlayerSceneHolder).

<a id="map-04"></a>
#### map-04 · SceneAreaUser

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | SceneAreaUser | — | SSceneClass+0x10C | SSceneClass | uint32 (ptr) | não | **vivo**: vivo (22/10/2026) |

**Significado**

- FaustoBot (`SceneAreaUser`): Ponteiro devolvido por SSceneClass::GetAreaUser.

##### No FaustoBot

**`SceneAreaUser`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:105` `GameOffsets.SceneAreaUser` (definicao): const int 0x10C.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:30` `PlayerReader.Location` (leitor): 3º elo do laço.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:34` `PlayerReader.Location` (consumidor): p = next, segue para AreaUserCurrent.

*Decisões que dependem dele:* Elo intermediário. Falha => Location null.

<a id="map-05"></a>
#### map-05 · AreaUserCurrent

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | AreaUserCurrent | — | AreaUser+0xEC | AreaUser | uint32 (ptr) | não | **vivo**: vivo (22/10/2026) |

**Significado**

- FaustoBot (`AreaUserCurrent`): Ponteiro para a área atual.

##### No FaustoBot

**`AreaUserCurrent`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:106` `GameOffsets.AreaUserCurrent` (definicao): const int 0xEC.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:30` `PlayerReader.Location` (leitor): 4º elo do laço.
3. `src/MFXBot.Core/Memory/PlayerReader.cs:36` `PlayerReader.Location` (consumidor): p vira o objeto da área; AreaName é somado a ele em 36.

*Decisões que dependem dele:* Elo intermediário. Falha => Location null.

<a id="map-06"></a>
#### map-06 · AreaName (+tamanho +0x24, capacidade +0x28)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | AreaName (+tamanho +0x24, capacidade +0x28) | — | area+0x14 / +0x24 / +0x28 | area atual | std::string | não | **vivo**: vivo (22/10/2026) |

**Significado**

- FaustoBot (`AreaName (+tamanho +0x24, capacidade +0x28)`): std::string do nome da área: texto em +0x14 (ou ponteiro, se cap>=16), tamanho em +0x24, capacidade em +0x28.

##### No FaustoBot

**`AreaName (+tamanho +0x24, capacidade +0x28)`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:108` `GameOffsets.AreaName` (definicao): const int 0x14; tamanho e capacidade são literais no leitor (at+0x10, at+0x14).
2. `src/MFXBot.Core/Memory/PlayerReader.cs:36` `PlayerReader.Location` (leitor): at = p+0x14; length=ReadInt32(at+0x10) (+0x24), capacity=ReadInt32(at+0x14) (+0x28); rejeita length<=0, >64 ou cap<length (37-39).
3. `src/MFXBot.Core/Memory/PlayerReader.cs:40` `PlayerReader.Location (ponteiro)` (leitor): Com cap>=16 segue o ponteiro em at (>=0x10000).
4. `src/MFXBot.Core/Memory/PlayerReader.cs:46` `PlayerReader.Location` (intermediario): ReadString; aceita só ASCII 32..126, senão null (47).
5. `src/MFXBot.Core/Caves/CaveKit.cs:625` `CaveKit / NpcTalker / CwcBot / HhBot / UiBridge` (consumidor): String comparada por igualdade com nomes de área (CK 625; NT 205,314; CW 189,1139,1191; HH 515; UI 629).

*Decisões que dependem dele:* Decide checagens de mapa (Stone City, Moon Dragon Village, mapas do HH, mudança de mapa em NPC). Nome inválido/não ASCII/tamanho absurdo => null: bots tratam como área desconhecida ou 'não mudou' (NpcTalker só compara se ambos têm texto).

<a id="map-07"></a>
#### map-07 · Docs: BlsScene (grade andavel)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | Docs: BlsScene (grade andavel) | 0x01020008 (mascara de parede, dado estatico) | [jogador+0x7F8]+0x154; BlsScene+0x94/+0x98/+0x9C/+0xA4/+0xA8; BlsBlock+4, +0x10004, +0x10008 | jogador -> cena | cadeia de ponteiros + layout (documento) | não | **não medido**: documental; lido por sonda externa (gridmap, fora do repo), nao integrado |

**Significado**

- FaustoBot (`Docs: BlsScene (grade andavel)`): Grade andavel do jogo (blocos 256x256, parede = byte & mascara 0x81).

##### No FaustoBot

**`Docs: BlsScene (grade andavel)`**

1. `docs/engenharia-reversa.md:71` `docs/engenharia-reversa.md (BlsScene)` (definicao): cadeia personagem+0x7F8 -> +0x154 (campos 72-76, bloco 77-78, casa 79-82, parede 81, auto-path 83-87; a ferramenta gridmap vive na pasta de rascunho da sessao, linha 68)
2. `src/MFXBot.Core/Memory/GameOffsets.cs:103` `GameOffsets.PlayerSceneHolder` (intermediario): 0x7F8, mas usado so para +0x14C (SSceneClass) em PlayerReader.cs:29, nao para +0x154

*Decisões que dependem dele:* Sem consumidor real: nada em src referencia BlsScene, +0x154, +0x94 nem 0x01020008 (busca confirmou). Nenhuma decisao do bot depende; leitura falhar nao e possivel pois nada le.

<a id="map-08"></a>
#### map-08 · CHAIN_LOCATION

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CHAIN_LOCATION | 0x0114514C (PLAYER_BASE_RVA 0x00D4514C + IMAGE_BASE; o comentario em memory.py:51 diz 0x011450EC, divergente) | [0x0114514C] +0x7F8,+0xF4 | jogador | cadeia | não | **vivo**: vivo, leitura mais frágil (2 falhas em produção); três interpretações tentadas |

**Significado**

- BlazesBot (`CHAIN_LOCATION`): Cadeia até o objeto do nome do lugar.

##### No BlazesBot

**`CHAIN_LOCATION`**

1. `blazesbot/core/memory.py:614` `CHAIN_LOCATION` (definicao): [0x7F8, 0xF4] a partir de PLAYER_BASE (IMAGE_BASE+0xD4514C, memory.py:51)
2. `blazesbot/core/memory.py:1299` `Memory.location_candidates` (leitor): resolve(PLAYER_BASE, CHAIN_LOCATION) (1309); None devolve lista vazia
3. `blazesbot/core/memory.py:1333` `Memory.location_trace` (intermediario): percorre a cadeia elo a elo (1349) para log
4. `blazesbot/core/memory.py:1358` `Memory.location_detail` (consumidor): resolve a cadeia, chama location_candidates e melhor_candidato; devolve nome, reconhecimento, origem e brutos
5. `blazesbot/core/lugares.py:265` `lugares.melhor_candidato` (intermediario): escolhe a melhor leitura pela qualidade do reconhecimento contra o catalogo de nomes
6. `blazesbot/core/memory.py:1393` `Memory.location` (leitor): devolve so o nome escolhido por melhor_candidato(location_candidates())
7. `blazesbot/bot/context.py:423` `BotContext.snapshot` (consumidor): grava state.location = m.location() em todo snapshot (usado por combate.py:2400/3484/4056/4069 e navegacao.py:1152 so para log)
8. `blazesbot/core/aprendiz_de_rotas.py:194` `BotContext.tick -> aprendiz_de_rotas.observar` (consumidor): a cada espera de toda conta le position()+location() e grava a telemetria de rotas; chamado de context.py:481 e chama censo_de_mobs.observar
9. `blazesbot/core/censo_de_mobs.py:64` `censo_de_mobs.observar` (consumidor): usa location() como nome do mapa para gravar data/mobs/<mapa>.json; sem nome (None) sai sem gravar
10. `blazesbot/bot/bc/routine.py:1328` `_voltar_ao_altar_pela_rota` (consumidor): log do lugar na volta ao altar; routine.py 1662/1931/2212/2272 tambem leem location() para decidir fase/cave
11. `blazesbot/bot/bc/vendor.py:128` `Vendor (ir ao vendedor)` (consumidor): mapa_bc.esta_em_stone_city(pos, nome): recusa a ida ao Rich se nao estiver em Stone City
12. `blazesbot/bot/hh/routine.py:370` `HHRoutine / mapa_hh.etapa_pelo_lugar` (consumidor): etapa da HH decidida pelo nome do lugar + posicao (tambem 305 e 514; fada.py:208)
13. `blazesbot/bot/morte.py:750` `_anotar_morte_do_app` (consumidor): cria Memory propria e registra o lugar da morte em mortes.registrar; excecao e engolida
14. `blazesbot/bot/bc/localizacao.py:190` `LocalizacaoDoBot.atualizar` (consumidor): diario de localizacao: usa location_detail, detecta nome PRESO na area anterior e forca marcos antes de entrar/vender
15. `blazesbot/tools/vigiar_local.py:133` `vigiar_local.passo` (consumidor): ferramenta de diagnostico; usa location_detail (133) e location_trace (186)
16. `main.py:309` `main.py (diagnostico)` (consumidor): imprime location_detail e location_trace (316) no run_check

*Decisões que dependem dele:* Nome do lugar decide: fase/etapa da rotina BC e HH (cave x cidade), recusa de ir ao vendedor fora de Stone City, mapa do censo de mobs e telemetria de rotas. Cadeia quebrada: resolve devolve None, location_candidates devolve [] e location() devolve None; chamadores tratam None como 'nao sei' (censo/aprendiz saem sem gravar, localizacao.py registra 'cadeia quebrada'). Falha pior e o nome PRESO na ultima area de dentro (tratado em bc/localizacao.py).

<a id="map-09"></a>
#### map-09 · OFF_LOCATION_TEXT

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_LOCATION_TEXT | — | +0x44C | objeto do lugar | string | não | **vivo**: vivo |

**Significado**

- BlazesBot (`OFF_LOCATION_TEXT`): Offset do texto do nome do lugar: 'ponteiro+0x44C', 'inline+0x44C', 'ponteiro duplo'.

##### No BlazesBot

**`OFF_LOCATION_TEXT`**

1. `blazesbot/core/memory.py:618` `OFF_LOCATION_TEXT` (definicao): 0x44C, offset do texto dentro do objeto alcancado por CHAIN_LOCATION
2. `blazesbot/core/memory.py:1316` `Memory.location_candidates` (leitor): tres interpretacoes: [ptr]+0x44C (1316), inline ptr+0x44C (1321), [ptr]->base+0x44C (1328)
3. `blazesbot/core/memory.py:1355` `Memory.location_trace` (intermediario): so rotula o endereco do texto no rastro
4. `blazesbot/core/lugares.py:265` `lugares.melhor_candidato` (intermediario): recebe os pares (origem, string bruta) e escolhe
5. `blazesbot/core/memory.py:1358` `Memory.location_detail` (consumidor): resolve a cadeia, chama location_candidates e melhor_candidato; devolve nome, reconhecimento, origem e brutos
6. `blazesbot/core/lugares.py:265` `lugares.melhor_candidato` (intermediario): escolhe a melhor leitura pela qualidade do reconhecimento contra o catalogo de nomes
7. `blazesbot/core/memory.py:1393` `Memory.location` (leitor): devolve so o nome escolhido por melhor_candidato(location_candidates())
8. `blazesbot/bot/context.py:423` `BotContext.snapshot` (consumidor): grava state.location = m.location() em todo snapshot (usado por combate.py:2400/3484/4056/4069 e navegacao.py:1152 so para log)
9. `blazesbot/core/aprendiz_de_rotas.py:194` `BotContext.tick -> aprendiz_de_rotas.observar` (consumidor): a cada espera de toda conta le position()+location() e grava a telemetria de rotas; chamado de context.py:481 e chama censo_de_mobs.observar
10. `blazesbot/core/censo_de_mobs.py:64` `censo_de_mobs.observar` (consumidor): usa location() como nome do mapa para gravar data/mobs/<mapa>.json; sem nome (None) sai sem gravar
11. `blazesbot/bot/bc/routine.py:1328` `_voltar_ao_altar_pela_rota` (consumidor): log do lugar na volta ao altar; routine.py 1662/1931/2212/2272 tambem leem location() para decidir fase/cave
12. `blazesbot/bot/bc/vendor.py:128` `Vendor (ir ao vendedor)` (consumidor): mapa_bc.esta_em_stone_city(pos, nome): recusa a ida ao Rich se nao estiver em Stone City
13. `blazesbot/bot/hh/routine.py:370` `HHRoutine / mapa_hh.etapa_pelo_lugar` (consumidor): etapa da HH decidida pelo nome do lugar + posicao (tambem 305 e 514; fada.py:208)
14. `blazesbot/bot/morte.py:750` `_anotar_morte_do_app` (consumidor): cria Memory propria e registra o lugar da morte em mortes.registrar; excecao e engolida
15. `blazesbot/bot/bc/localizacao.py:190` `LocalizacaoDoBot.atualizar` (consumidor): diario de localizacao: usa location_detail, detecta nome PRESO na area anterior e forca marcos antes de entrar/vender
16. `blazesbot/tools/vigiar_local.py:133` `vigiar_local.passo` (consumidor): ferramenta de diagnostico; usa location_detail (133) e location_trace (186)
17. `main.py:309` `main.py (diagnostico)` (consumidor): imprime location_detail e location_trace (316) no run_check

*Decisões que dependem dele:* Nome do lugar decide: fase/etapa da rotina BC e HH (cave x cidade), recusa de ir ao vendedor fora de Stone City, mapa do censo de mobs e telemetria de rotas. Cadeia quebrada: resolve devolve None, location_candidates devolve [] e location() devolve None; chamadores tratam None como 'nao sei' (censo/aprendiz saem sem gravar, localizacao.py registra 'cadeia quebrada'). Falha pior e o nome PRESO na ultima area de dentro (tratado em bc/localizacao.py). Divergencia: lugares.py nao so cita a cadeia; contem melhor_candidato (265), o consumidor real do texto.

<a id="map-10"></a>
#### map-10 · NOME_DA_JANELA 'layWorld.frmWorldMapEx'

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | NOME_DA_JANELA 'layWorld.frmWorldMapEx' | — | — | janela do mapa grande | string de scan | não | **vivo**: vivo; MAPA_PELA_MEMORIA=True (mapa_grande.py:84) |

**Significado**

- BlazesBot (`NOME_DA_JANELA 'layWorld.frmWorldMapEx'`): Nome do layout; objeto existe desde o login e é o mesmo a cada reabertura.

##### No BlazesBot

**`NOME_DA_JANELA 'layWorld.frmWorldMapEx'`**

1. `blazesbot/core/mapa_grande.py:85` `NOME_DA_JANELA` (definicao): 'layWorld.frmWorldMapEx'.
2. `blazesbot/core/mapa_grande.py:84` `MAPA_PELA_MEMORIA` (definicao): Interruptor True.
3. `blazesbot/core/mapa_grande.py:199` `mapa_grande._mapa_na_memoria` (leitor): Se MAPA_PELA_MEMORIA, procura o objeto (207) e cacheia por (pid,hwnd).
4. `blazesbot/core/janelas_da_ui.py:72` `janelas_da_ui.achar` (intermediario): Busca o texto + vtable.
5. `blazesbot/core/mapa_grande.py:214` `mapa_grande._mapa_aberto` (consumidor): Memoria primeiro, tela de reserva.
6. `blazesbot/core/mapa_grande.py:258` `mapa_grande._apertar_ate/abrir/fechar` (consumidor): Usa o estado para decidir apertar M.
7. `blazesbot/bot/retorno_ao_spot.py:99` `retorno_ao_spot` (consumidor): abrir (99) e fechar (124) o mapa grande.

*Decisões que dependem dele:* Decide se o mapa grande esta aberto. Janela nao achada: devolve None e usa a tela (reserva); sem nenhuma leitura o bot nao aperta M.

### Venda e bolsa

<a id="ven-01"></a>
#### ven-01 · PlayerBagItems

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | PlayerBagItems | — | 0 (sem campo) | jogador | constante int = 0 | não | **morto**: morto (0 = nao achado; contagem por imagem) |

**Significado**

- FaustoBot (`PlayerBagItems`): Quantidade de itens nas bolsas; o jogo não guarda o número pronto, 0 = sem leitura.

##### No FaustoBot

**`PlayerBagItems`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:83` `GameOffsets.PlayerBagItems` (definicao): const int = 0, sentinela de 'sem leitura'.
2. `src/MFXBot.Core/Memory/PlayerReader.cs:185` `PlayerReader.BagItems` (leitor): Se a constante == 0 devolve null; nunca chama ReadInt (ramo morto).
3. `src/MFXBot.Core/Bot/FarmErrands.cs:203` `FarmErrands.BagItems` (intermediario): Se Player.BagItems tem valor devolve; senão (sempre) limita a 1 vez/min, fora de combate, e chama MailSender.CountItems.
4. `src/MFXBot.Core/Caves/MailSender.cs:133` `MailSender.CountItems()` (intermediario): Abre a bolsa, captura a tela da janela e conta slots ocupados por desvio padrão de cinza.
5. `src/MFXBot.Core/Bot/FarmErrands.cs:52` `FarmErrands.Sell` (consumidor): Compara a contagem com cfg.ItemsAmount para decidir vender antes do prazo (Delay).

*Decisões que dependem dele:* Decide a venda antecipada por bolsa cheia (ItemsAmount). Leitura de memória é sempre null (constante 0), então a decisão vem sempre da contagem por tela; se a tela falhar (CountItems null, bolsa não abriu, ou <1 min desde o último check, ou em combate) BagItems() é null e Sell() retorna sem vender antes do Delay.

<a id="ven-02"></a>
#### ven-02 · SellListPointer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | SellListPointer | 0x010738F8 | [client+0xC738F8] | janela de venda Rich Man (estatico) | ponteiro uint32 (estatico) | não | **vivo**: vivo (28/10/2026, 5 contas) |

**Significado**

- FaustoBot (`SellListPointer`): Ponteiro estatico para o objeto cuja +0x7EC e a contagem de itens na lista de venda.

##### No FaustoBot

**`SellListPointer`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:158` `GameOffsets.SellListPointer` (definicao): const long ImageBase+0xC738F8 = 0x010738F8 (ImageBase em :9).
2. `src/MFXBot.Core/Memory/GameOffsets.cs:159` `GameOffsets.SellListCount` (definicao): const int 0x7EC.
3. `src/MFXBot.Core/Caves/RichMan.cs:139` `RichMan.ListCount` (leitor): ReadUInt32(SellListPointer) >= 0x10000 e ReadInt32(p+0x7EC) em 0..24 (SellListSize :32); fora disso devolve null.
4. `src/MFXBot.Core/Caves/RichMan.cs:73` `RichMan.Sell` (consumidor): Se ListCount() tem valor, usa a venda por contagem (SelectByCount); senao cai no caminho por comparacao de imagem (:87 em diante).
5. `src/MFXBot.Core/Caves/RichMan.cs:159` `RichMan.SelectByCount` (consumidor): Apos cada rodada de 9 cliques le ListCount() ?? last; para se now>=24 ou now==last (:160); fim :168.
6. `src/MFXBot.Core/Bot/FarmErrands.cs:84` `FarmErrands/BcBot/HhBot` (consumidor): Chamadores de RichMan.Sell (tambem BcBot.cs:245 e HhBot.cs:614).

*Decisões que dependem dele:* Decide se a venda usa a contagem da memoria (rodadas ate 24 ou estagnar) ou a comparacao de imagem. Leitura nula/ponteiro <0x10000: ListCount null, Sell cai no fallback por imagem.

<a id="ven-03"></a>
#### ven-03 · SellListCount

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | SellListCount | — | [client+0xC738F8]+0x7EC | objeto da lista de venda | int32 | não | **vivo**: vivo (28/10/2026) |

**Significado**

- FaustoBot (`SellListCount`): int: itens na lista de venda.

##### No FaustoBot

**`SellListCount`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:158` `GameOffsets.SellListPointer` (definicao): const long ImageBase+0xC738F8 = 0x010738F8 (ImageBase em :9).
2. `src/MFXBot.Core/Memory/GameOffsets.cs:159` `GameOffsets.SellListCount` (definicao): const int 0x7EC.
3. `src/MFXBot.Core/Caves/RichMan.cs:139` `RichMan.ListCount` (leitor): ReadUInt32(SellListPointer) >= 0x10000 e ReadInt32(p+0x7EC) em 0..24 (SellListSize :32); fora disso devolve null.
4. `src/MFXBot.Core/Caves/RichMan.cs:73` `RichMan.Sell` (consumidor): Se ListCount() tem valor, usa a venda por contagem (SelectByCount); senao cai no caminho por comparacao de imagem (:87 em diante).
5. `src/MFXBot.Core/Caves/RichMan.cs:159` `RichMan.SelectByCount` (consumidor): Apos cada rodada de 9 cliques le ListCount() ?? last; para se now>=24 ou now==last (:160); fim :168.
6. `src/MFXBot.Core/Bot/FarmErrands.cs:84` `FarmErrands/BcBot/HhBot` (consumidor): Chamadores de RichMan.Sell (tambem BcBot.cs:245 e HhBot.cs:614).

*Decisões que dependem dele:* Mesmo caminho do SellListPointer: o valor 0..24 decide quando parar de clicar e quando vender. Valor fora de 0..24 vira null e aciona o fallback por imagem; dentro do laco, null vira o ultimo valor (last) e a rodada pode encerrar por now==last.

<a id="ven-04"></a>
#### ven-04 · CHAIN_BAG_OPEN

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CHAIN_BAG_OPEN | — | [0x012CE340] +0x18,+0x5C4,+0x0,+0xC,+0x1F8,+0x42C,+0xBA0 | UI (a partir de ADDR_UI_ROOT) | cadeia de ponteiros | não | **vivo**: vivo desde o rebase; valores 902/903 medidos em 6 contas (BAG_CLOSED_VALUE/BAG_OPEN_VALUE) |

**Significado**

- BlazesBot (`CHAIN_BAG_OPEN`): Cadeia até o estado da bolsa: 902 fechada, 903 aberta.

##### No BlazesBot

**`CHAIN_BAG_OPEN`**

1. `blazesbot/core/memory.py:609` `CHAIN_BAG_OPEN` (definicao): [0x18,0x5C4,0x0,0xC,0x1F8,0x42C,0xBA0]
2. `blazesbot/core/memory.py:726` `BAG_OPEN_VALUE/BAG_CLOSED_VALUE` (definicao): 903 / 902 (730)
3. `blazesbot/core/memory.py:2049` `Memory.bag_open` (leitor): resolve(ADDR_UI_ROOT, CHAIN_BAG_OPEN)
4. `blazesbot/core/memory.py:2044` `algum_painel_aberto` (consumidor): True se bolsa aberta
5. `blazesbot/bot/pacote_de_coragem.py:174` `pacote_de_coragem` (consumidor): idem item ADDR_UI_ROOT
6. `blazesbot/core/memory.py:2729` `debug_dump` (consumidor): valor cru

*Decisões que dependem dele:* Mesmas decisoes de ADDR_UI_ROOT. Cadeia quebra -> False.

<a id="ven-05"></a>
#### ven-05 · CHAIN_BAG_1

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CHAIN_BAG_1 | — | [0x0114514C] +0x838,+0xC4,+0x0,+0x8,+0x10 | jogador | cadeia int32 | não | **vivo**: vivo (filtro 0..200) |

**Significado**

- BlazesBot (`CHAIN_BAG_1`): Contagem de itens da bolsa 1.

##### No BlazesBot

**`CHAIN_BAG_1`**

1. `blazesbot/core/memory.py:610` `CHAIN_BAG_1` (definicao): [0x838,0xC4,0x0,0x8,0x10] a partir de PLAYER_BASE
2. `blazesbot/core/memory.py:2052` `Memory.bag_count` (leitor): resolve(PLAYER_BASE, cadeia) (2062); valor 0..200 (2066), soma; todas falhas -> None
3. `blazesbot/bot/context.py:401` `BotContext.snapshot` (consumidor): state.bag_count
4. `blazesbot/bot/bc/combat.py:337` `bc/combat.py` (consumidor): bolsa cheia -> decide vender
5. `blazesbot/bot/bc/routine.py:2223` `bc/routine.py` (consumidor): vendor.vender_em_ciclos(bag_count())
6. `blazesbot/bot/bc/vendor.py:377` `bc/vendor.py` (consumidor): itens_antes (377) e log (400)
7. `blazesbot/bot/vendedor.py:685` `vendedor.py` (consumidor): tambem 881, 986, 1005: confere se a venda esvaziou
8. `blazesbot/bot/leitura_do_slot.py:319` `leitura_do_slot` (consumidor): importa CHAIN_BAG_1/2/3 (323) e le cru; bag_count em 327

*Decisões que dependem dele:* Decide quando vender e se a venda funcionou. None (nenhuma bolsa lida) -> sem informacao; chamadores tratam como desconhecido.

<a id="ven-06"></a>
#### ven-06 · CHAIN_BAG_2

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CHAIN_BAG_2 | — | [0x0114514C] +0x838,+0xC4,+0x4,+0x8,+0x10 | jogador | cadeia int32 | não | **vivo**: vivo |

**Significado**

- BlazesBot (`CHAIN_BAG_2`): Contagem de itens da bolsa 2.

##### No BlazesBot

**`CHAIN_BAG_2`**

1. `blazesbot/core/memory.py:611` `CHAIN_BAG_2` (definicao): [0x838,0xC4,0x4,0x8,0x10]
2. `blazesbot/core/memory.py:2052` `Memory.bag_count` (leitor): resolve(PLAYER_BASE, cadeia) (2062); valor 0..200 (2066), soma; todas falhas -> None
3. `blazesbot/bot/context.py:401` `BotContext.snapshot` (consumidor): state.bag_count
4. `blazesbot/bot/bc/combat.py:337` `bc/combat.py` (consumidor): bolsa cheia -> decide vender
5. `blazesbot/bot/bc/routine.py:2223` `bc/routine.py` (consumidor): vendor.vender_em_ciclos(bag_count())
6. `blazesbot/bot/bc/vendor.py:377` `bc/vendor.py` (consumidor): itens_antes (377) e log (400)
7. `blazesbot/bot/vendedor.py:685` `vendedor.py` (consumidor): tambem 881, 986, 1005: confere se a venda esvaziou
8. `blazesbot/bot/leitura_do_slot.py:319` `leitura_do_slot` (consumidor): importa CHAIN_BAG_1/2/3 (323) e le cru; bag_count em 327

*Decisões que dependem dele:* Idem bolsa 1; falha so ignora esta bolsa (continue).

<a id="ven-07"></a>
#### ven-07 · CHAIN_BAG_3

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | CHAIN_BAG_3 | — | [0x0114514C] +0x838,+0xC4,+0x8,+0x8,+0x10 | jogador | cadeia int32 | não | **vivo**: vivo, opcional |

**Significado**

- BlazesBot (`CHAIN_BAG_3`): Bolsa 3 (Expand Bag); ignorada se falhar ou expirar.

##### No BlazesBot

**`CHAIN_BAG_3`**

1. `blazesbot/core/memory.py:613` `CHAIN_BAG_3` (definicao): [0x838,0xC4,0x8,0x8,0x10]
2. `blazesbot/core/memory.py:2052` `Memory.bag_count` (leitor): resolve(PLAYER_BASE, cadeia) (2062); valor 0..200 (2066), soma; todas falhas -> None
3. `blazesbot/bot/context.py:401` `BotContext.snapshot` (consumidor): state.bag_count
4. `blazesbot/bot/bc/combat.py:337` `bc/combat.py` (consumidor): bolsa cheia -> decide vender
5. `blazesbot/bot/bc/routine.py:2223` `bc/routine.py` (consumidor): vendor.vender_em_ciclos(bag_count())
6. `blazesbot/bot/bc/vendor.py:377` `bc/vendor.py` (consumidor): itens_antes (377) e log (400)
7. `blazesbot/bot/vendedor.py:685` `vendedor.py` (consumidor): tambem 881, 986, 1005: confere se a venda esvaziou
8. `blazesbot/bot/leitura_do_slot.py:319` `leitura_do_slot` (consumidor): importa CHAIN_BAG_1/2/3 (323) e le cru; bag_count em 327

*Decisões que dependem dele:* Opcional: expirada/falha/valor fora de 0..200 e ignorada sem erro; soma menor pode subestimar a bolsa.

### Pet

<a id="pet-01"></a>
#### pet-01 · OFF_DONO_DO_PET = NpcOwnerId

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_DONO_DO_PET | — | +0xFAC | entidade (pet) | uint32 | não | **vivo**: vivo |
| FaustoBot | NpcOwnerId | — | +0xFAC | entidade (CGameNpc) | uint32 | não | **vivo**: vivo (verificado em 9 clientes com pet) |

**Significado**

- BlazesBot (`OFF_DONO_DO_PET`): Dono do small pet, gravado por SetMaster (0x6552D0); pet e fada têm dono, mob não.
- FaustoBot (`NpcOwnerId`): id do dono do pet; 0 em monstros e NPCs.

##### No BlazesBot

**`OFF_DONO_DO_PET`**

1. `blazesbot/core/coleta_de_pets.py:94` `OFF_DONO_DO_PET` (definicao): 0xFAC, gravado por SetMaster.
2. `blazesbot/core/lista_de_entidades.py:30` `BYTES_DA_ENTIDADE` (definicao): 0xFB0: bloco lido cobre ate o dono (+0xFAC).
3. `blazesbot/core/lista_de_entidades.py:87` `lista_de_entidades.ler` (leitor): unpack '<I' em e+0xFAC vira Entidade.dono (offset literal, nao importa OFF_DONO_DO_PET).
4. `blazesbot/core/coleta_de_pets.py:526` `coleta_de_pets.candidatos` (leitor): memoria.read_uint(obj+OFF_DONO_DO_PET); sem dono ou sem id pula.
5. `blazesbot/core/coleta_de_pets.py:530` `coleta_de_pets.candidatos` (consumidor): dono==meu_id separa meus pets (meus) de terceiros (lista).
6. `blazesbot/core/coleta_de_pets.py:194` `_codigo_limpeza (x86)` (consumidor): cmp [edx+OFF_DONO_DO_PET] contra dono pedido: so remove se o dono confere.
7. `blazesbot/core/lista_de_entidades.py:51` `Entidade.mob` (consumidor): not self.dono: pet e fada com dono nao sao mob.

*Decisões que dependem dele:* Dono errado/0: pet vira 'mob' no censo (grava pet como mob) e na limpeza o candidato e pulado (nenhum pet removido). Falha segura na limpeza; o censo pode sujar o JSON.

##### No FaustoBot

**`NpcOwnerId`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:131` `GameOffsets.NpcOwnerId` (definicao): const int 0xFAC.
2. `src/MFXBot.Core/Memory/EntityListReader.cs:62` `EntityListReader.PetOf` (leitor): Compara com ownerId do personagem para achar o pet.
3. `src/MFXBot.Core/Memory/EntityListReader.cs:95` `EntityListReader.Read` (leitor): Se Kind==Npc lê OwnerId, senão 0; vira EntityInfo.OwnerId.
4. `src/MFXBot.Core/Bot/GameClient.cs:71` `GameClient.Pet` (intermediario): PetOf(Player.Id).
5. `src/MFXBot.Core/Caves/BcBot.cs:415` `BcBot / CaveKit mob filters` (consumidor): OwnerId==0 separa mob real de pet/invocação (BcBot 415,425; CaveKit 268).
6. `src/MFXBot.Core/Caves/NpcTalker.cs:126` `NpcTalker` (consumidor): Ignora NPC com dono ao procurar o NPC da ação.
7. `src/MFXBot.Core/Bot/PetCare.cs:25` `PetCare / HhBot / UiBridge` (consumidor): client.Pet is null decide invocar/alimentar pet (PetCare 25-90; HhBot 343; UiBridge 630).

*Decisões que dependem dele:* Decide quem é mob real (não pet) e se o pet está fora. Leitura nula vira 0: um pet seria tratado como mob atacável e o Pet ficaria null (reinvocação desnecessária).

<a id="pet-02"></a>
#### pet-02 · OFF_PET_ACTIVE = OFF_PET_DO_DONO (+0x10A8) = PlayerPetId

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_PET_ACTIVE | [0x0114514C]+0x10A8 | +0x10A8 | jogador | byte (!=0 = invocado) | não | **vivo**: vivo; com o Fix 1 ligado o jogo deixa o campo zerado (comentarios do patch) -- pet_active() pode ler False com pet vivo. Inventario confere (linhas 400, 634/656, 1179/3792, hh 576, pet.py 249/299, fada_montagem 168). |
| BlazesBot | OFF_PET_DO_DONO (+0x10A8) | — | +0x10A8 | dono (jogador) | id | não | **vivo**: vivo; Fix 1 impede a gravacao |
| FaustoBot | PlayerPetId | — | +0x10A8 | jogador | uint32 | não | **morto**: morto (constante nao lida) |

**Significado**

- BlazesBot (`OFF_PET_ACTIVE`): Campo do small pet no personagem; mesmo +0x10A8 que o Fix 1 do pet bug impede de ser gravado. coleta_de_pets le o mesmo offset como uint32 (id do pet).
- BlazesBot (`OFF_PET_DO_DONO (+0x10A8)`): Id do small pet no dono; o jogo lê para RemoveEntity quando saem da visão.
- FaustoBot (`PlayerPetId`): id do pet invocado; o Pet Fix apaga a escrita (NOPs), pode ficar velho.

##### No BlazesBot

**`OFF_PET_ACTIVE`**

1. `blazesbot/core/memory.py:76` `OFF_PET_ACTIVE` (definicao): 0x10A8.
2. `blazesbot/core/memory.py:1260` `Memory.pet_active` (leitor): read_byte -> bool; None se falha (tri-estado).
3. `blazesbot/core/memory.py:933` `Memory._player_field` (leitor): resolve(PLAYER_BASE,[OFF_PET_ACTIVE]): le o uint em PLAYER_BASE e soma +0x10A8; None se o elo for nulo ou < 0x10000.
4. `blazesbot/core/memory.py:876` `Memory.resolve` (intermediario): Percorre a cadeia com read_uint (sem sinal); elo None/<0x10000 encerra devolvendo None.
5. `blazesbot/bot/context.py:386` `ContextoDaConta.snapshot` (intermediario): Chama m.alive() (390) e, se vivo, preenche GameState (hp, max_hp, mp, max_mp, position, mounted, sitting, pet_active) numa passada.
6. `blazesbot/core/coleta_de_pets.py:517` `coleta_de_pets.OFF_PET_DO_DONO` (leitor): read_uint(eu+0x10A8) = id do meu pet (semantica uint32, outra definicao l.95).
7. `blazesbot/bot/combate.py:3792` `combate.ensure_pet` (consumidor): if pet_active(): True; senao aperta pet_summon ate 3804 confirmar.
8. `blazesbot/bot/combate.py:1179` `combate.desmontar` (consumidor): Fora da cave com pet ativo NAO desmonta.
9. `blazesbot/bot/bc/routine.py:634` `bc/routine` (consumidor): precisa_do_pet = summon_on_login and not pet_active(); 656 log.
10. `blazesbot/bot/hh/routine.py:576` `hh/routine` (consumidor): `is False` -> pet caido na porta; nao desce da montaria.
11. `blazesbot/core/pet.py:299` `core/pet.invocar_se_caiu` (consumidor): Invoca so se pet_active() is False; 249 amostra a volta.
12. `blazesbot/bot/fada_montagem.py:168` `fada_montagem` (consumidor): `is False` -> 'FADA: pet sumiu' e aperta a tecla.
13. `blazesbot/bot/supervisor.py:2238` `supervisor` (consumidor): Repassa pet_active (apos critical_ok) ao fluxo da conta.
14. `blazesbot/bot/navegacao.py:2262` `navegacao` (consumidor): Ajusta montaria conforme pet (2291 assinatura).
15. `blazesbot/core/memory.py:2639` `Memory.probe` (consumidor): Diagnostico: lista o campo e se a leitura funcionou (main.py:287); nao decide fluxo.

*Decisões que dependem dele:* Decide invocar o pet (tecla pode ser interruptor): None/falso x False -- `is False` so age com certeza; leituras booleanas do BC tratam None como falso. Risco do Fix 1: campo preso em 0 pode fazer o bot tentar invocar um pet que ja existe.

**`OFF_PET_DO_DONO (+0x10A8)`**

1. `blazesbot/core/coleta_de_pets.py:95` `OFF_PET_DO_DONO` (definicao): 0x10A8.
2. `blazesbot/core/coleta_de_pets.py:517` `coleta_de_pets.candidatos` (leitor): memoria.read_uint(eu+OFF_PET_DO_DONO) = meu_pet atual.
3. `blazesbot/core/coleta_de_pets.py:531` `coleta_de_pets.candidatos` (intermediario): Se meu_pet esta entre os meus, as copias dele entram na limpeza; senao nenhum pet meu.
4. `blazesbot/core/coleta_de_pets.py:101` `ORIGINAIS/_desvios (sitios que leem +0x10A8)` (consumidor): Bytes originais dos 4 sitios que lem [reg+0x10A8].
5. `blazesbot/core/patch_do_cliente.py:185` `patch_do_cliente ASSINATURAS guardar/limpar` (consumidor): Fix 1 e Fix 2 NOPam as gravacoes em +0x10A8.

*Decisões que dependem dele:* Com Fix 1/2, +0x10A8 fica 0: meu_pet=0 e a limpeza nao remove nenhum pet meu (so de terceiros); o cliente nunca ve o campo. Leitura nula idem.

##### No FaustoBot

**`PlayerPetId`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:133` `GameOffsets.PlayerPetId` (definicao): const int 0x10A8; doc diz para usar NpcOwnerId.
2. `src/MFXBot.Core/Memory/PetFix.cs:12` `PetFix (comentário)` (intermediario): Só documenta que Fix 1/2 NOPam as instruções mov [edi+10A8]/[esi+10A8]; o código não usa a constante (grep: só a definição).

*Decisões que dependem dele:* Sem consumidor real: nenhuma leitura no código; nenhuma decisão do bot depende dele (o pet usa NpcOwnerId). Leitura falhar/nula é irrelevante.

<a id="pet-03"></a>
#### pet-03 · SITIO_GUARDAR (Fix 1) = Assinatura Fix 1 = PetFix Fix 1

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | SITIO_GUARDAR (Fix 1) | 0x009CFA0B | — | client.exe (código) | código (RVA 0x5CFA0B) | sim | **vivo**: vivo; Fix 1: patch_do_cliente grava 6 NOPs (guardar rva 0x5CFA0B, PC:185); coleta_de_pets troca por call guardar |
| BlazesBot | Assinatura Fix 1 | — | — | client.exe (imagem) | assinatura | não | **vivo**: vivo; conferido: bytes 898fa8100000 em patch_do_cliente.py:185; _patcheado (PC:341) gera 6 NOPs |
| FaustoBot | PetFix Fix 1 | ~0x009CFA0B | 89 8F A8 10 00 00 + [8B 16 8B 82 1C 01 00 00 6A 00 57 8B] | client.exe (codigo) | patch de 6 bytes (NOPs) achado por assinatura unica | sim | **vivo**: vivo; so quando o usuario/bot aplica; volta ao reabrir o cliente |

**Significado**

- BlazesBot (`SITIO_GUARDAR (Fix 1)`): mov [edi+0x10A8],ecx; NOPado e desviado para tabela própria.
- BlazesBot (`Assinatura Fix 1`): Bytes 89 8F A8 10 00 00.
- FaustoBot (`PetFix Fix 1`): mov [edi+10A8],ecx em FUN_009cf940: guarda o id do pet no personagem ao invocar. Troca por 6 NOPs.

##### No BlazesBot

**`SITIO_GUARDAR (Fix 1)`**

1. `blazesbot/core/coleta_de_pets.py:81` `SITIO_GUARDAR` (definicao): 0x009CFA0B.
2. `blazesbot/core/patch_do_cliente.py:185` `Assinatura('guardar')` (definicao): bytes 89 8F A8 10 00 00, rva 0x5CFA0B.
3. `blazesbot/core/patch_do_cliente.py:359` `patch_do_cliente.aplicar` (intermediario): Abre o PID e escolhe assinaturas por fixes (linha 383).
4. `blazesbot/core/patch_do_cliente.py:400` `patch_do_cliente._patchar` (intermediario): NOPa os 6 bytes (escrita linha 473) e confere por releitura; aceita desvio da coleta (427).
5. `blazesbot/bot/supervisor.py:435` `Supervisor._aplicar_o_pet_bug` (consumidor): patch_do_cliente.aplicar(pid, log, fixes=config.pet_fixes()).
6. `blazesbot/core/coleta_de_pets.py:432` `coleta_de_pets.instalar` (consumidor): Exige 6 NOPs em SITIO_GUARDAR (linha 452) e grava _desvio -> call C_GUARDAR (254, trocas 466).
7. `blazesbot/bot/supervisor.py:443` `Supervisor._aplicar_o_pet_bug` (consumidor): Chama coleta_de_pets.instalar se FIX_1 em fixes.
8. `blazesbot/bot/faxina_de_pets.py:93` `Faxina._conferir` (consumidor): Reinstala a coleta a cada 300 s se fix_1 ligado (supervisor.py:3143).
9. `blazesbot/web_app.py:469` `web_app (aplicar_em_todos)` (consumidor): Aplica o fix nos clientes ja abertos ao salvar config.

*Decisões que dependem dele:* Sem Fix 1 a coleta nao instala (erro 'Fix 1 nao esta aplicado'); patch recusado/sitio desconhecido: nenhuma escrita e o log avisa; cliente continua gravando +0x10A8 (pet bug). Escrita errada derrubaria o cliente, por isso a assinatura e conferida antes.

**`Assinatura Fix 1`**

1. `blazesbot/core/patch_do_cliente.py:185` `Assinatura('guardar').bytes_` (definicao): 89 8F A8 10 00 00.
2. `blazesbot/core/patch_do_cliente.py:341` `patch_do_cliente._patcheado` (intermediario): SUBSTITUICAO(6 NOPs) + resto da assinatura.
3. `blazesbot/core/patch_do_cliente.py:346` `patch_do_cliente._achar_rva` (leitor): Busca na imagem inteira quando o sitio conhecido nao tem nem padrao nem NOPs; so aceita 1 ocorrencia.
4. `blazesbot/core/patch_do_cliente.py:418` `patch_do_cliente._patchar` (consumidor): Compara atual com _patcheado: ja aplicado; senao busca; senao recusa.

*Decisões que dependem dele:* Garante que so se escreve onde o padrao original existe. Padrao nao encontrado e nao patcheado: recusa (Resultado.recusados), nao escreve e o pet bug fica ativo.

##### No FaustoBot

**`PetFix Fix 1`**

1. `src/MFXBot.Core/Memory/PetFix.cs:26` `PetFix.Sites[0]` (definicao): tupla (Original, After) com 6 bytes originais e 12 bytes de contexto
2. `src/MFXBot.Core/Memory/PetFix.cs:42` `PetFix.Status` (leitor): Unique(Original+After) -> Original (42-43); Unique(Nops+After) -> Applied (44-45); via Scan maxResults 2 na .text (102-105)
3. `src/MFXBot.Core/Memory/PetFix.cs:51` `PetFix.Apply` (intermediario): so aplica se State==Original (63); VirtualProtectEx RWX, WriteProcessMemory de 6 NOPs (Nops, linha 31), restaura e FlushInstructionCache (66-70); marca Applied (72)
4. `src/MFXBot.Core/Caves/BcBot.cs:1205` `BcBot.ApplyPetFix (BcBot.PetFixes padrao [1])` (consumidor): PetFix.Apply(client.Pid, PetFixes) no inicio de cada ciclo do BC (chamada em BcBot.cs:157); Info 'Pet Fix applied.' so se todos Applied (1206-1207), senao Warn (1209)
5. `src/MFXBot.Core/Caves/CaveKit.cs:671` `CaveKit.ApplyPetFix` (consumidor): mesma logica com BcBot.PetFixes; chamado de CwcBot.cs:63, HhBot.cs:107, HollowBot.cs:69
6. `src/MFXBot.App/UiBridge.cs:1333` `UiBridge.ApplyPetFix` (consumidor): menu do personagem (807-809) e botoes Panels.cs:243 via ApplyPetFixChecked (UiBridge.cs:304); loga aplicados/missing (1334-1338)
7. `src/MFXBot.Light/MainWindow.xaml.cs:388` `MainWindow.ApplyPetFix (MFXBot.Light)` (consumidor): mesmo menu na janela Light (356-358); loga aplicado/nao encontrado (389-393)
8. `src/MFXBot.App/UiBridge.cs:1323` `UiBridge.SendPetFix` (consumidor): PetFix.Status(client.Memory) -> estados exibidos em _host.PetFixChanged (chamado em UiBridge.cs:152 e 310); somente leitura

*Decisões que dependem dele:* Decide se o pet fica ligado ao personagem (impede o bug de pet). Assinatura nao achada ou nao unica: estado NotFound, nao grava, loga Warn 'nao encontrado neste cliente (versao diferente?)' ou 'nao consegui aplicar todos'; o bot segue sem o fix (excecoes capturadas, BcBot.cs:1211-1214). O bot em si le o pet por +0xFAC (docs/engenharia-reversa.md:300), nao depende deste patch. Fix 1 e o unico aplicado por padrao (BcBot.PetFixes = [1], BcBot.cs:1197; nenhuma atribuicao a PetFixes em src).

<a id="pet-04"></a>
#### pet-04 · FIX 2 (limpar) RVA 0x057A02 = PetFix Fix 2

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | FIX 2 (limpar) RVA 0x057A02 | 0x00457A02 | — | client.exe (código) | código (RVA 0x057A02) | sim | **vivo**: vivo; patch por clientes |
| FaustoBot | PetFix Fix 2 | ~0x00457A02 | 89 BE A8 10 00 00 + [5F 5E 83 C4 10 C2 04 00 83 EC 08 56] | client.exe (codigo) | patch de 6 bytes (NOPs) achado por assinatura unica | sim | **vivo**: vivo (aplicado a pedido) |

**Significado**

- BlazesBot (`FIX 2 (limpar) RVA 0x057A02`): mov [esi+0x10A8],edi que ZERA o campo; NOPado (padrão 89 BE A8 10 00 00).
- FaustoBot (`PetFix Fix 2`): mov [esi+10A8],edi em FUN_00457980: idem no evento de pet do personagem.

##### No BlazesBot

**`FIX 2 (limpar) RVA 0x057A02`**

1. `blazesbot/core/patch_do_cliente.py:187` `Assinatura('limpar')` (definicao): bytes 89 BE A8 10 00 00, rva 0x057A02 -> VA 0x457A02.
2. `blazesbot/core/patch_do_cliente.py:199` `FIX_1, FIX_2, FIX_3` (definicao): FIX_2 = nome 'limpar'.
3. `blazesbot/core/patch_do_cliente.py:416` `patch_do_cliente._patchar` (leitor): Le a assinatura inteira no sitio conhecido e compara (418).
4. `blazesbot/core/patch_do_cliente.py:383` `patch_do_cliente.aplicar` (intermediario): Filtra pelas fixes ligadas.
5. `blazesbot/config.py:1535` `Config.pet_fixes` (consumidor): pet_fix_2=True por padrao (1522).
6. `blazesbot/bot/supervisor.py:435` `Supervisor._aplicar_o_pet_bug` (consumidor): Aplica com fixes=config.pet_fixes().
7. `blazesbot/web_app.py:469` `web_app (aplicar_em_todos)` (consumidor): Aplica nos clientes abertos.

*Decisões que dependem dele:* NOPa a gravacao que zera +0x10A8 para que o campo nao seja apagado/zerado indevidamente. Se o padrao nao esta no sitio e a busca acha 0 ou 2+ candidatos: recusa e loga, sem escrever (evita crash). Desligado: nada e desfeito (so vale para o proximo cliente).

##### No FaustoBot

**`PetFix Fix 2`**

1. `src/MFXBot.Core/Memory/PetFix.cs:27` `PetFix.Sites[1]` (definicao): tupla (Original, After) com 6 bytes originais e 12 bytes de contexto
2. `src/MFXBot.Core/Memory/PetFix.cs:42` `PetFix.Status` (leitor): Unique(Original+After) -> Original (42-43); Unique(Nops+After) -> Applied (44-45); via Scan maxResults 2 na .text (102-105)
3. `src/MFXBot.Core/Memory/PetFix.cs:51` `PetFix.Apply` (intermediario): so aplica se State==Original (63); VirtualProtectEx RWX, WriteProcessMemory de 6 NOPs (Nops, linha 31), restaura e FlushInstructionCache (66-70); marca Applied (72)
4. `src/MFXBot.Core/Caves/BcBot.cs:1205` `BcBot.ApplyPetFix (BcBot.PetFixes padrao [1])` (consumidor): PetFix.Apply(client.Pid, PetFixes) no inicio de cada ciclo do BC (chamada em BcBot.cs:157); Info 'Pet Fix applied.' so se todos Applied (1206-1207), senao Warn (1209)
5. `src/MFXBot.Core/Caves/CaveKit.cs:671` `CaveKit.ApplyPetFix` (consumidor): mesma logica com BcBot.PetFixes; chamado de CwcBot.cs:63, HhBot.cs:107, HollowBot.cs:69
6. `src/MFXBot.App/UiBridge.cs:1333` `UiBridge.ApplyPetFix` (consumidor): menu do personagem (807-809) e botoes Panels.cs:243 via ApplyPetFixChecked (UiBridge.cs:304); loga aplicados/missing (1334-1338)
7. `src/MFXBot.Light/MainWindow.xaml.cs:388` `MainWindow.ApplyPetFix (MFXBot.Light)` (consumidor): mesmo menu na janela Light (356-358); loga aplicado/nao encontrado (389-393)
8. `src/MFXBot.App/UiBridge.cs:1323` `UiBridge.SendPetFix` (consumidor): PetFix.Status(client.Memory) -> estados exibidos em _host.PetFixChanged (chamado em UiBridge.cs:152 e 310); somente leitura

*Decisões que dependem dele:* Decide se o pet fica ligado ao personagem (impede o bug de pet). Assinatura nao achada ou nao unica: estado NotFound, nao grava, loga Warn 'nao encontrado neste cliente (versao diferente?)' ou 'nao consegui aplicar todos'; o bot segue sem o fix (excecoes capturadas, BcBot.cs:1211-1214). O bot em si le o pet por +0xFAC (docs/engenharia-reversa.md:300), nao depende deste patch. Fix 2 so e aplicado por clique no menu/painel (nao esta em BcBot.PetFixes).

<a id="pet-05"></a>
#### pet-05 · FIX 3 (sair_do_mundo) RVA 0x04B897 = PetFix Fix 3

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | FIX 3 (sair_do_mundo) RVA 0x04B897 | 0x0044B897 | — | client.exe (código) | código (RVA 0x04B897) | sim | **ver texto**: nasce DESLIGADO (config.py:1523 pet_fix_3=False); 0xEAB1E4/0x713960 so aparecem em comentario (patch_do_cliente.py:214 e proximo), sem constante |
| FaustoBot | PetFix Fix 3 | ~0x0044B897 | 8B 8E F8 07 00 00 + [8B 06 8B 50 54 51 8B CE FF D2 89 9E] | client.exe (codigo) | patch de 6 bytes (NOPs) achado por assinatura unica | sim | **vivo**: vivo (aplicado a pedido) |

**Significado**

- BlazesBot (`FIX 3 (sair_do_mundo) RVA 0x04B897`): mov ecx,[esi+0x7F8]; 6 NOPs; assinatura de 17 bytes (gêmeo em 0x444355 desempata no 17º byte). O acoplado +0x7F8 é o objeto de cena (vtable 0xEAB1E4, vf40 0x713960).
- FaustoBot (`PetFix Fix 3`): mov ecx,[esi+7F8] em FUN_0044b810: ao sair do mundo solta o objeto em +0x7F8 (mesmo holder de cena, GameOffsets.PlayerSceneHolder).

##### No BlazesBot

**`FIX 3 (sair_do_mundo) RVA 0x04B897`**

1. `blazesbot/core/patch_do_cliente.py:193` `Assinatura('sair_do_mundo')` (definicao): 17 bytes, rva 0x04B897 -> VA 0x44B897; 6 NOPs nos 6 primeiros.
2. `blazesbot/config.py:1523` `Config.pet_fix_3` (definicao): False por padrao.
3. `blazesbot/config.py:1535` `Config.pet_fixes` (intermediario): FIX_3 so entra se pet_fix_3 ligado.
4. `blazesbot/core/patch_do_cliente.py:416` `patch_do_cliente._patchar` (leitor): Le len(assinatura.bytes_)=17 bytes para desempatar do gemeo 0x444355.
5. `blazesbot/bot/supervisor.py:435` `Supervisor._aplicar_o_pet_bug` (consumidor): Aplica quando ligado.
6. `blazesbot/web_app.py:469` `web_app (aplicar_em_todos)` (consumidor): Idem nos abertos.

*Decisões que dependem dele:* Desligado de fabrica por uma queda de cliente (14/10). Se ligado e o sitio errado fosse NOPado, derruba o cliente, por isso a assinatura de 17 bytes e a recusa em caso de ambiguidade. Sem leitor do objeto 0x7F8 alem dos patches.

##### No FaustoBot

**`PetFix Fix 3`**

1. `src/MFXBot.Core/Memory/PetFix.cs:28` `PetFix.Sites[2]` (definicao): tupla (Original, After) com 6 bytes originais e 12 bytes de contexto
2. `src/MFXBot.Core/Memory/PetFix.cs:42` `PetFix.Status` (leitor): Unique(Original+After) -> Original (42-43); Unique(Nops+After) -> Applied (44-45); via Scan maxResults 2 na .text (102-105)
3. `src/MFXBot.Core/Memory/PetFix.cs:51` `PetFix.Apply` (intermediario): so aplica se State==Original (63); VirtualProtectEx RWX, WriteProcessMemory de 6 NOPs (Nops, linha 31), restaura e FlushInstructionCache (66-70); marca Applied (72)
4. `src/MFXBot.Core/Caves/BcBot.cs:1205` `BcBot.ApplyPetFix (BcBot.PetFixes padrao [1])` (consumidor): PetFix.Apply(client.Pid, PetFixes) no inicio de cada ciclo do BC (chamada em BcBot.cs:157); Info 'Pet Fix applied.' so se todos Applied (1206-1207), senao Warn (1209)
5. `src/MFXBot.Core/Caves/CaveKit.cs:671` `CaveKit.ApplyPetFix` (consumidor): mesma logica com BcBot.PetFixes; chamado de CwcBot.cs:63, HhBot.cs:107, HollowBot.cs:69
6. `src/MFXBot.App/UiBridge.cs:1333` `UiBridge.ApplyPetFix` (consumidor): menu do personagem (807-809) e botoes Panels.cs:243 via ApplyPetFixChecked (UiBridge.cs:304); loga aplicados/missing (1334-1338)
7. `src/MFXBot.Light/MainWindow.xaml.cs:388` `MainWindow.ApplyPetFix (MFXBot.Light)` (consumidor): mesmo menu na janela Light (356-358); loga aplicado/nao encontrado (389-393)
8. `src/MFXBot.App/UiBridge.cs:1323` `UiBridge.SendPetFix` (consumidor): PetFix.Status(client.Memory) -> estados exibidos em _host.PetFixChanged (chamado em UiBridge.cs:152 e 310); somente leitura

*Decisões que dependem dele:* Decide se o pet fica ligado ao personagem (impede o bug de pet). Assinatura nao achada ou nao unica: estado NotFound, nao grava, loga Warn 'nao encontrado neste cliente (versao diferente?)' ou 'nao consegui aplicar todos'; o bot segue sem o fix (excecoes capturadas, BcBot.cs:1211-1214). O bot em si le o pet por +0xFAC (docs/engenharia-reversa.md:300), nao depende deste patch. Fix 3 so e aplicado por clique no menu/painel (nao esta em BcBot.PetFixes).

<a id="pet-06"></a>
#### pet-06 · ANCORA_CONHECIDA (felicidade do pet)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ANCORA_CONHECIDA (felicidade do pet) | 0x2DC83FDC | — | heap (pet) | endereço de heap | não | **morto**: morto como ponteiro: heap muda a cada login; só cadeia seria confiável |

**Significado**

- BlazesBot (`ANCORA_CONHECIDA (felicidade do pet)`): 0x2DC83FDC achada na conta01 em 16/09/2026; campo +0x17 do objeto.

##### No BlazesBot

**`ANCORA_CONHECIDA (felicidade do pet)`**

1. `blazesbot/tools/achar_happy_do_pet.py:94` `ANCORA_CONHECIDA` (definicao): 0x2DC83FDC (conta conta01, 16/09/2026); vira None quando o cliente reiniciar
2. `blazesbot/tools/achar_happy_do_pet.py:344` `ferramenta (bloco de cobertura da varredura)` (consumidor): confere se a ancora esta dentro das regioes varridas, le seu valor (c.uint) e o texto anterior (346-348)
3. `blazesbot/tools/achar_happy_do_pet.py:511` `ferramenta (lista de copias do nome)` (consumidor): marca '<<< A ANCORA' quando endereco+OFF_DA_FELICIDADE == ANCORA_CONHECIDA

*Decisões que dependem dele:* Ferramenta de diagnostico (tools/achar_happy_do_pet.py), nao roda no farm. Nenhuma decisao do bot depende dela. Heap muda a cada login: ancora velha apenas aparece como 'FORA DA VARREDURA' ou valor diferente. DIVERGENCIA leve: o inventario cita so a linha 94 (definicao); os usos reais sao 344-348 e 511-512.

<a id="pet-07"></a>
#### pet-07 · OFF_DA_FELICIDADE

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_DA_FELICIDADE | — | +0x17 | objeto do pet | byte | não | **ver texto**: cadeia estática não conseguida |

**Significado**

- BlazesBot (`OFF_DA_FELICIDADE`): +0x17 até o campo felicidade.

##### No BlazesBot

**`OFF_DA_FELICIDADE`**

1. `blazesbot/tools/achar_happy_do_pet.py:102` `OFF_DA_FELICIDADE` (definicao): 0x17 do nome ate o campo
2. `blazesbot/tools/achar_happy_do_pet.py:512` `ferramenta (lista de copias do nome)` (consumidor): endereco + OFF_DA_FELICIDADE comparado com a ancora para marcar a copia certa

*Decisões que dependem dele:* So diagnostico; nenhuma leitura de felicidade do pet no farm usa este offset (cadeia estatica nao conseguida). Sem ele a ferramenta so deixa de marcar a ancora.

<a id="pet-08"></a>
#### pet-08 · P_CENA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | P_CENA | 0x0113FC14 | — | global (cena) | ponteiro | não | **vivo**: vivo |

**Significado**

- BlazesBot (`P_CENA`): Ponteiro do CGSSceneMgrClt usado pelo cave.

##### No BlazesBot

**`P_CENA`**

1. `blazesbot/core/coleta_de_pets.py:91` `P_CENA` (definicao): 0x0113FC14.
2. `blazesbot/core/coleta_de_pets.py:195` `_codigo_limpeza (x86)` (leitor): mov ecx,[P_CENA]; zero -> fim.
3. `blazesbot/core/coleta_de_pets.py:196` `_codigo_limpeza (x86)` (intermediario): cmp [ecx],VT_CENA; diferente -> fim sem chamar RemoveEntity.
4. `blazesbot/core/coleta_de_pets.py:197` `REMOVE_ENTIDADE call` (consumidor): call REMOVE_ENTIDADE(id,1) com ecx=cena.
5. `blazesbot/core/coleta_de_pets.py:571` `coleta_de_pets._pedir` (consumidor): Instala o gancho que roda o cave.

*Decisões que dependem dele:* Cena nula ou com vtable errada: o cave aborta o lote ('fim', zera D_PEDIDO) e nenhum pet e removido; _pedir ve o pedido consumido mas D_REMOVIDOS nao sobe. Sem consumo em Python: o ponteiro so e lido pelo codigo x86 injetado.

<a id="pet-09"></a>
#### pet-09 · VT_CENA

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | VT_CENA | 0x00ED8FA4 | — | cena | vtable (VA) | não | **vivo**: vivo |

**Significado**

- BlazesBot (`VT_CENA`): Vtable CGSSceneMgrClt.

##### No BlazesBot

**`VT_CENA`**

1. `blazesbot/core/coleta_de_pets.py:92` `VT_CENA` (definicao): 0x00ED8FA4 CGSSceneMgrClt.
2. `blazesbot/core/coleta_de_pets.py:196` `_codigo_limpeza (x86)` (leitor): cmp dword [ecx], VT_CENA.
3. `blazesbot/core/coleta_de_pets.py:197` `_codigo_limpeza (x86)` (consumidor): So chama RemoveEntity se a vtable bate.

*Decisões que dependem dele:* Guarda de seguranca: vtable diferente impede chamar funcao do cliente em objeto errado (evita crash); resultado e nenhuma remocao. Nenhum consumidor em Python.

<a id="pet-10"></a>
#### pet-10 · SITIO_PET_SAI

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | SITIO_PET_SAI | 0x009CFAF1 | — | client.exe (código) | código | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`SITIO_PET_SAI`): cmp [edi+0x10A8],0 quando o pet sai da visão (0x9CFAF1).

##### No BlazesBot

**`SITIO_PET_SAI`**

1. `blazesbot/core/coleta_de_pets.py:82` `SITIO_PET_SAI` (definicao): 0x009CFAF1.
2. `blazesbot/core/coleta_de_pets.py:101` `ORIGINAIS[SITIO_PET_SAI]` (definicao): bytes originais 83 BF A8 10 00 00 00.
3. `blazesbot/core/coleta_de_pets.py:255` `_desvios` (intermediario): _desvio(SITIO_PET_SAI, cave+C_BUSCAR_EDI, 7).
4. `blazesbot/core/coleta_de_pets.py:230` `_codigo_buscar` (intermediario): ULTIMO = tabela.tirar(dono.id); devolve ZF.
5. `blazesbot/core/coleta_de_pets.py:466` `coleta_de_pets._instalar` (consumidor): escrever_parado troca todos os sitios de uma vez (trocas esperados->novo).
6. `blazesbot/core/coleta_de_pets.py:389` `reconhece_o_desvio` (consumidor): Confere os 5 sitios para saber se a coleta ja esta instalada.

*Decisões que dependem dele:* Se os bytes nao forem os esperados escrever_parado recusa ('tem X, esperava Y') e nada e instalado; coleta ausente significa que pets que saem da visao nao sao apagados (vazamento).

<a id="pet-11"></a>
#### pet-11 · SITIO_PET_SAI_ID

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | SITIO_PET_SAI_ID | 0x009CFB0A | — | client.exe (código) | código | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`SITIO_PET_SAI_ID`): mov ecx,[edi+0x10A8] que passa o id para RemoveEntity.

##### No BlazesBot

**`SITIO_PET_SAI_ID`**

1. `blazesbot/core/coleta_de_pets.py:83` `SITIO_PET_SAI_ID` (definicao): 0x009CFB0A.
2. `blazesbot/core/coleta_de_pets.py:102` `ORIGINAIS[SITIO_PET_SAI_ID]` (definicao): 8B 8F A8 10 00 00.
3. `blazesbot/core/coleta_de_pets.py:256` `_desvios` (intermediario): Troca por mov ecx,[cave+D_ULTIMO] (linha 252).
4. `blazesbot/core/coleta_de_pets.py:466` `coleta_de_pets._instalar` (consumidor): Gravado atomicamente junto dos demais sitios.

*Decisões que dependem dele:* Passa a RemoveEntity o id guardado no cave (ULTIMO) em vez de +0x10A8; se o cave fosse desalocado com o desvio ativo, o cliente passaria id lixo ou crasharia (por isso o cave so e liberado quando nada aponta para ele, linha 470).

<a id="pet-12"></a>
#### pet-12 · SITIO_DONO_SAI

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | SITIO_DONO_SAI | 0x009D00DF | — | client.exe (código) | código | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`SITIO_DONO_SAI`): cmp [esi+0x10A8] quando o dono sai da visão.

##### No BlazesBot

**`SITIO_DONO_SAI`**

1. `blazesbot/core/coleta_de_pets.py:84` `SITIO_DONO_SAI` (definicao): 0x009D00DF.
2. `blazesbot/core/coleta_de_pets.py:103` `ORIGINAIS[SITIO_DONO_SAI]` (definicao): 39 9E A8 10 00 00.
3. `blazesbot/core/coleta_de_pets.py:257` `_desvios` (intermediario): _desvio(SITIO_DONO_SAI, cave+C_BUSCAR_ESI, 6).
4. `blazesbot/core/coleta_de_pets.py:466` `coleta_de_pets._instalar` (consumidor): Gravado em bloco.

*Decisões que dependem dele:* Segundo caminho de remocao (dono sai da visao); sem o desvio so o caminho do pet funcionaria e pets de donos que saem ficariam. Bytes inesperados: instalacao recusada inteira.

<a id="pet-13"></a>
#### pet-13 · SITIO_DONO_SAI_ID

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | SITIO_DONO_SAI_ID | 0x009D00FF | — | client.exe (código) | código | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`SITIO_DONO_SAI_ID`): mov ecx,[esi+0x10A8] do segundo caminho.

##### No BlazesBot

**`SITIO_DONO_SAI_ID`**

1. `blazesbot/core/coleta_de_pets.py:85` `SITIO_DONO_SAI_ID` (definicao): 0x009D00FF.
2. `blazesbot/core/coleta_de_pets.py:104` `ORIGINAIS[SITIO_DONO_SAI_ID]` (definicao): 8B 8E A8 10 00 00.
3. `blazesbot/core/coleta_de_pets.py:258` `_desvios` (intermediario): mov ecx,[ULTIMO].
4. `blazesbot/core/coleta_de_pets.py:466` `coleta_de_pets._instalar` (consumidor): Gravado em bloco.

*Decisões que dependem dele:* Mesmo efeito do 0x9CFB0A no caminho do dono; a ausencia de qualquer dos 5 sitios faz reconhece_o_desvio devolver False e instalar tentar de novo a cada faxina.

<a id="pet-14"></a>
#### pet-14 · GANCHO_DO_QUADRO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | GANCHO_DO_QUADRO | 0x00B35DC0 | — | client.exe (código) | código | sim | **vivo**: vivo |

**Significado**

- BlazesBot (`GANCHO_DO_QUADRO`): Entrada de Render3DEnvironment (push -1; push 0xE3B7B0) onde o cave roda 1x/quadro.

##### No BlazesBot

**`GANCHO_DO_QUADRO`**

1. `blazesbot/core/coleta_de_pets.py:86` `GANCHO_DO_QUADRO` (definicao): 0x00B35DC0.
2. `blazesbot/core/coleta_de_pets.py:87` `ORIGINAIS_DO_QUADRO` (definicao): 6aff68b0b7e300 (push -1; push 0xE3B7B0).
3. `blazesbot/core/coleta_de_pets.py:536` `_instalar_o_gancho_do_quadro` (intermediario): Grava jmp para C_LIMPEZA (541) com escrever_parado (543).
4. `blazesbot/core/coleta_de_pets.py:182` `_codigo_limpeza` (intermediario): Cave que consome a lista e retorna ao jogo (jmp 203).
5. `blazesbot/core/coleta_de_pets.py:575` `coleta_de_pets._pedir` (consumidor): Chama o gancho antes de enviar lotes.
6. `blazesbot/core/coleta_de_pets.py:547` `coleta_de_pets.limpar` (consumidor): Entrada da limpeza, usada por Faxina._conferir (faxina_de_pets.py:107).
7. `blazesbot/core/coleta_de_pets.py:395` `_cave_existente` (consumidor): Acha o cave tambem pelo salto neste gancho.

*Decisões que dependem dele:* Se o gancho nao instala, limpar devolve erro 'gancho do quadro NAO instalado'. Se o cliente nao desenha quadros (minimizado) _pedir adia ('o cliente nao esta desenhando quadros', linha 582). Nenhuma remocao ocorre.

<a id="pet-15"></a>
#### pet-15 · LOOKUP_ENTIDADE

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | LOOKUP_ENTIDADE | 0x0047D460 | — | client.exe (função) | função | não | **vivo**: vivo |

**Significado**

- BlazesBot (`LOOKUP_ENTIDADE`): mgr->Find(id,0), thiscall ret 8.

##### No BlazesBot

**`LOOKUP_ENTIDADE`**

1. `blazesbot/core/coleta_de_pets.py:88` `LOOKUP_ENTIDADE` (definicao): 0x0047D460 mgr->Find(id,0).
2. `blazesbot/core/coleta_de_pets.py:191` `_codigo_limpeza (x86)` (consumidor): call LOOKUP_ENTIDADE com push id; eax==0 pula (D_PULADOS).
3. `blazesbot/core/coleta_de_pets.py:193` `_codigo_limpeza (checagem)` (consumidor): cmp [eax], VT_NPC: so segue se for NPC.

*Decisões que dependem dele:* Resolve id->entidade dentro do cave; nao achado (eax=0) conta como pulado e a entidade nao e removida. Funcao do cliente, sem leitura em Python.

<a id="pet-16"></a>
#### pet-16 · REMOVE_ENTIDADE

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | REMOVE_ENTIDADE | 0x009D0030 | — | client.exe (função) | função | não | **vivo**: vivo |

**Significado**

- BlazesBot (`REMOVE_ENTIDADE`): cena->RemoveEntity(id,flag), ret 8.

##### No BlazesBot

**`REMOVE_ENTIDADE`**

1. `blazesbot/core/coleta_de_pets.py:89` `REMOVE_ENTIDADE` (definicao): 0x009D0030 cena->RemoveEntity(id,flag), ret 8.
2. `blazesbot/core/coleta_de_pets.py:197` `_codigo_limpeza (x86)` (consumidor): push 1; push [esi]; call REMOVE_ENTIDADE; incrementa D_REMOVIDOS (198).
3. `blazesbot/core/coleta_de_pets.py:598` `coleta_de_pets._pedir (resultado)` (consumidor): Resultado.removidos = D_REMOVIDOS depois - antes.
4. `blazesbot/bot/faxina_de_pets.py:108` `Faxina._conferir (log)` (consumidor): Loga o Resultado.

*Decisões que dependem dele:* E o efeito real da limpeza. Endereco errado (cliente atualizado) chamaria codigo errado e derrubaria o cliente: depende da guarda VT_CENA e dos bytes dos sitios. Sem remocao, a arvore segue acima de 1000 e a faxina repete a cada 300 s.

<a id="pet-17"></a>
#### pet-17 · HP_DE_PET

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | HP_DE_PET | — | — | entidade (pet) | constante 243 | não | **vivo**: vivo |

**Significado**

- BlazesBot (`HP_DE_PET`): Barra de todo small pet medido: 243.

##### No BlazesBot

**`HP_DE_PET`**

1. `blazesbot/core/coleta_de_pets.py:97` `HP_DE_PET` (definicao): 243.
2. `blazesbot/core/memory.py:56` `OFF_MAX_HP` (definicao): 0xDC (usado em obj+OFF_MAX_HP).
3. `blazesbot/core/coleta_de_pets.py:528` `coleta_de_pets.candidatos` (leitor): memoria.read_int(obj+OFF_MAX_HP) != HP_DE_PET pula.
4. `blazesbot/core/coleta_de_pets.py:530` `coleta_de_pets.candidatos` (consumidor): So pets com 243 entram em lista/meus.

*Decisões que dependem dele:* Filtro para nao remover NPC que nao seja small pet: HP diferente de 243 (outro pet/cliente com atributo diferente) e pulado, ou seja a limpeza deixa pets sem remover; leitura None tambem pula. Falha segura.

<a id="pet-18"></a>
#### pet-18 · Cave PETCLEAN (MARCA)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Cave PETCLEAN (MARCA) | — | C_LIMPEZA 0, C_GUARDAR 0x400, C_BUSCAR_EDI 0x500, C_BUSCAR_ESI 0x600; D_* 0x1000..0x1024; D_LISTA 0x2000; D_TABELA 0x8000 | memória alocada por nós no cliente | assinatura de scan | sim | **ver texto**: nosso; alocado por VirtualAllocEx (alocar, linha 279) a 64 KB; marca em D_MARCA 0x1010 |

**Significado**

- BlazesBot (`Cave PETCLEAN (MARCA)`): Bloco de 0x10000 bytes (código e tabela do desvio) achado pela assinatura b'PETCLEAN' em D_MARCA(+0x1010); tabela 2048 linhas.

##### No BlazesBot

**`Cave PETCLEAN (MARCA)`**

1. `blazesbot/core/coleta_de_pets.py:108` `MARCA/TAM_CAVE/C_*/D_*` (definicao): Layout do cave: marca b'PETCLEAN', 0x10000 bytes, C_*, D_*, D_LISTA 0x2000 (MAX 3072), D_TABELA 0x8000 (2048 linhas).
2. `blazesbot/core/coleta_de_pets.py:398` `coleta_de_pets._cave` (intermediario): Acha cave existente ou aloca novo e escreve MARCA (406).
3. `blazesbot/core/coleta_de_pets.py:373` `_cave_do_salto` (intermediario): Reconhece cave pelo salto e confere a MARCA.
4. `blazesbot/core/coleta_de_pets.py:455` `coleta_de_pets._instalar` (consumidor): Escreve codigos guardar/buscar no cave.
5. `blazesbot/core/coleta_de_pets.py:572` `coleta_de_pets._pedir` (consumidor): Escreve D_LISTA/D_PEDIDO e le D_QUADROS/D_REMOVIDOS.
6. `blazesbot/core/coleta_de_pets.py:601` `coleta_de_pets.estado` (consumidor): Le contadores do cave para o conferidor.
7. `blazesbot/tools/conferir_petbug.py:124` `tools/conferir_petbug.py` (consumidor): Usa coleta_de_pets.estado(pid).
8. `blazesbot/bot/faxina_de_pets.py:93` `Faxina._conferir` (consumidor): Chama instalar (faxina_de_pets.py:93) e limpar (107).

*Decisões que dependem dele:* Sem cave (alocacao falha) instalar/limpar devolve 'nao consegui alocar o cave' e o pet bug fica sem coleta (pets vazam). Um cave novo e liberado se a troca de sitios falhar, para nao vazar 64 KB (linha 470). Divergencia do inventario: o 'escrita' e do cave, nao do jogo.

<a id="pet-19"></a>
#### pet-19 · core/petbug.py (sem ponteiro de memória)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | core/petbug.py (sem ponteiro de memória) | — | — | patcher externo | n/a | não | **ver texto**: ATIVADO=False; a memória é tratada por patch_do_cliente |

**Significado**

- BlazesBot (`core/petbug.py (sem ponteiro de memória)`): Automatiza BlazesBot-PetBug.exe por UI (botão Patch, BM_CLICK 0xF5, ponto fixo (190,297)); nenhum endereço do jogo.

##### No BlazesBot

**`core/petbug.py (sem ponteiro de memória)`**

1. `blazesbot/core/petbug.py:125` `ATIVADO / PONTO_FIXO_DO_PATCH / BM_CLICK` (definicao): ATIVADO=False (125); PONTO_FIXO_DO_PATCH=(190,297) (182); BM_CLICK=0x00F5 (184)
2. `blazesbot/core/petbug.py:395` `aplicar_patch` (intermediario): ATIVADO False devolve Resultado(False,...,'PetBug DESLIGADO') na hora (413-416)
3. `blazesbot/core/petbug.py:516` `_clicar` (intermediario): BM_CLICK no botao Patch; reserva por clicar_por_coordenada(janela, PONTO_FIXO_DO_PATCH) (526-527)
4. `blazesbot/bot/supervisor.py:407` `AccountSupervisor (pos-login)` (consumidor): chama petbug.aplicar_patch; resultado nao aplicado cai no else de logging
5. `blazesbot/bot/bc/ui_service.py:578` `UIService._reaplicar_o_petbug_se_preciso` (consumidor): reaplica na entrada da cave apos falhas mecanicas seguidas

*Decisões que dependem dele:* Sem ponteiro de memoria. Com ATIVADO=False nada e executado; o supervisor e a UI do BC chamam e recebem 'DESLIGADO'. Excecao em aplicar_patch e logada e a sessao segue.

### Timers e patches

<a id="tmr-01"></a>
#### tmr-01 · ADDR_FPS_METODO_DE_QUADRO = FrameLimit.MethodSignature

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_FPS_METODO_DE_QUADRO | 0x00B28160 | — | client.exe (código) | código (RVA) | não | **vivo**: vivo; opção nasce desligada |
| FaustoBot | FrameLimit.MethodSignature | 0x00B28160 (funcao achada pela assinatura no client 2.75) | 83 EC 24 53 55 56 8B 74 24 34 57 33 FF 3B F7 8B E9 | client.exe (codigo, secao .text) | assinatura de scan (bytes) | não | **vivo**: vivo (31/10/2026) |

**Significado**

- BlazesBot (`ADDR_FPS_METODO_DE_QUADRO`): Início do laço de quadro (assinatura A, RVA 0x728160).
- FaustoBot (`FrameLimit.MethodSignature`): Prologo de 17 bytes de um metodo da classe do limitador de quadros; unica ancora para achar a vtable e os objetos.

##### No BlazesBot

**`ADDR_FPS_METODO_DE_QUADRO`**

1. `blazesbot/core/fps_do_cliente.py:121` `ADDR_FPS_METODO_DE_QUADRO` (definicao): RVA 0x728160 (abs 0xB28160)
2. `blazesbot/core/fps_do_cliente.py:336` `_achar_a` (leitor): le ASSINATURA_A (111) em base+RVA; senao exige 1 ocorrencia na imagem
3. `blazesbot/core/fps_do_cliente.py:306` `_aplicar` (intermediario): end_a None (junto de end_b) devolve 'padrao nao encontrado'
4. `blazesbot/core/fps_do_cliente.py:358` `_achar_vtable` (intermediario): alvo = pack(end_a): procura o slot que aponta para A
5. `blazesbot/core/fps_do_cliente.py:209` `aplicar` (consumidor): ponto de entrada por PID
6. `blazesbot/bot/supervisor.py:456` `AccountSupervisor._aplicar_o_fps` (consumidor): chama fps_do_cliente.aplicar se config.fps_60 (def 449, chamada 1401)
7. `blazesbot/core/fps_do_cliente.py:282` `aplicar_em_todos` (consumidor): usado pela web (web_app.py:470, web_automacao.py:41/46)

*Decisões que dependem dele:* Trava de versao do 60 fps. Sem achar A (nem por RVA nem unico na imagem) _aplicar retorna erro 'nao vou escrever' e nada e alterado. Opcao config.fps_60 nasce False (config.py:1514).

##### No FaustoBot

**`FrameLimit.MethodSignature`**

1. `src/MFXBot.Core/Memory/FrameLimit.cs:21` `FrameLimit.MethodSignature` (definicao): array estatico readonly com os 17 bytes
2. `src/MFXBot.Core/Memory/FrameLimit.cs:143` `FrameLimit.Locate -> GameProcess.Scan` (leitor): reader.Scan(MethodSignature, code.Start, code.End, maxResults: 2); exige exatamente 1 acerto, senao InvalidOperationException (145)
3. `src/MFXBot.Core/Memory/FrameLimit.cs:146` `FrameLimit.VTable(reader, method[0], code)` (intermediario): o endereco achado e a entrada de busca da vtable (campo 'method' na linha 156)
4. `src/MFXBot.Core/Bot/LoginManager.cs:216` `LoginManager (login concluido)` (consumidor): com Fps60OnLogin e PID conhecido chama FrameLimit.ApplyLogged(account.Name, loggedPid) (linha 217)
5. `src/MFXBot.App/UiBridge.cs:796` `UiBridge menu 'fps60'` (consumidor): le FrameLimit.IsApplied(pid); em Task.Run chama RestoreLogged (800) se ligado, ApplyLogged (802) se nao
6. `src/MFXBot.App/UiBridge.cs:194` `UiBridge.CharMenuState` (consumidor): usa FrameLimit.IsApplied(c.Pid) para marcar o check do menu do personagem

*Decisões que dependem dele:* Decide se o limite de 60 fps pode ser aplicado/consultado. Se a assinatura nao der exatamente 1 acerto (versao diferente do jogo): Locate lanca InvalidOperationException; ApplyLogged/RestoreLogged logam Warn 'limite de quadros falhou' e nao gravam nada; IsApplied devolve false (check do menu desmarcado, e o clique seguinte tenta aplicar de novo).

<a id="tmr-02"></a>
#### tmr-02 · ADDR_FPS_VTABLE = FrameLimit vtable da classe

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_FPS_VTABLE | 0x00F24974 | — | client.exe | vtable | não | **vivo**: vivo |
| FaustoBot | FrameLimit vtable da classe | 0x00F24974 | inicio da tabela de metodos (entrada 0xF24990 segundo docs; codigo: 'voltando enquanto entradas apontam para codigo') | client.exe (dados, tabela de metodos) | vtable (achada por scan, nao ha constante) | não | **vivo**: vivo (31/10/2026) |

**Significado**

- BlazesBot (`ADDR_FPS_VTABLE`): Início da vtable (RVA 0xB24974); método A no slot 7.
- FaustoBot (`FrameLimit vtable da classe`): Tabela de metodos cuja entrada aponta para a funcao de MethodSignature; identifica objetos da classe.

##### No BlazesBot

**`ADDR_FPS_VTABLE`**

1. `blazesbot/core/fps_do_cliente.py:123` `ADDR_FPS_VTABLE` (definicao): RVA 0xB24974 (abs 0xF24974)
2. `blazesbot/core/fps_do_cliente.py:359` `_achar_vtable` (leitor): se o slot em base+ADDR_FPS_SLOT_DO_METODO == pack(end_a), devolve base+ADDR_FPS_VTABLE
3. `blazesbot/core/fps_do_cliente.py:318` `_aplicar` (intermediario): vtable alimenta _patchar_objetos_vivos
4. `blazesbot/core/fps_do_cliente.py:399` `_patchar_objetos_vivos` (consumidor): a vtable e a AGULHA do heap (400): objetos com dword==vtable e +0x3C em 1..1000 e +0x15C!=0 recebem 16 (413-419). A varredura do heap usa o VALOR, nao le o endereco da vtable

*Decisões que dependem dele:* Identifica a classe dos objetos de quadro. None (slot nao confere e busca na imagem nao acha 1) devolve erro 'vtable nao encontrada'. Zero objetos vivos devolve 'nenhum objeto de quadro vivo' e o construtor nao e tocado.

##### No FaustoBot

**`FrameLimit vtable da classe`**

1. `src/MFXBot.Core/Memory/FrameLimit.cs:156` `FrameLimit.VTable` (definicao): calcula: scan do endereco do metodo (uint) em ImageBase..code.End+0x1000000, filtra a >= code.End e exige 1 slot (158-161)
2. `src/MFXBot.Core/Memory/FrameLimit.cs:163` `FrameLimit.VTable (laco)` (intermediario): recua de 4 em 4 enquanto o dword anterior aponta para dentro da .text, ate o inicio da tabela (164-165)
3. `src/MFXBot.Core/Memory/FrameLimit.cs:146` `FrameLimit.Locate` (leitor): se VTable devolve null lanca 'nao achei a classe do limite de quadros'
4. `src/MFXBot.Core/Memory/FrameLimit.cs:115` `FrameLimit.ApplyInterval / Status` (intermediario): passa (uint)vtable a Instances (linha 115; em Status linha 89)
5. `src/MFXBot.Core/Memory/FrameLimit.cs:188` `FrameLimit.Instances` (consumidor): words.IndexOf(vtable): cada dword igual a vtable e um objeto candidato
6. `src/MFXBot.Core/Bot/LoginManager.cs:216` `LoginManager (login concluido)` (consumidor): com Fps60OnLogin e PID conhecido chama FrameLimit.ApplyLogged(account.Name, loggedPid) (linha 217)
7. `src/MFXBot.App/UiBridge.cs:796` `UiBridge menu 'fps60'` (consumidor): le FrameLimit.IsApplied(pid); em Task.Run chama RestoreLogged (800) se ligado, ApplyLogged (802) se nao

*Decisões que dependem dele:* Determina quais objetos recebem o novo intervalo. Se nao achar (null): InvalidOperationException, nada e gravado (Warn no log). Se a vtable estiver errada mas unica, objetos errados poderiam ser candidatos; o filtro +0x3C em 1..1000 e +0x15C != 0 (linha 116) limita o dano. Nota: docs (engenharia-reversa.md:333-334) dizem entrada 0xF24990 e inicio 0xF24974, igual ao comentario do codigo (FrameLimit.cs:12).

<a id="tmr-03"></a>
#### tmr-03 · OFF_MS_DO_QUADRO = FrameLimit IntervalOffset

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_MS_DO_QUADRO | — | +0x3C | objeto do laço de quadro | uint32 | sim | **vivo**: vivo |
| FaustoBot | FrameLimit IntervalOffset | — | obj+0x3C | objeto do limitador de quadros (heap privado) | int32 | sim | **vivo**: vivo (31/10/2026) |

**Significado**

- BlazesBot (`OFF_MS_DO_QUADRO`): ms entre quadros (30 de fábrica; patch 16).
- FaustoBot (`FrameLimit IntervalOffset`): Intervalo entre quadros em ms; 30 de fabrica (~33 fps). Bot grava 1000/fps (16 para 60 fps).

##### No BlazesBot

**`OFF_MS_DO_QUADRO`**

1. `blazesbot/core/fps_do_cliente.py:118` `OFF_MS_DO_QUADRO` (definicao): 0x3C
2. `blazesbot/core/fps_do_cliente.py:413` `_patchar_objetos_vivos` (leitor): le obj+0x3C e exige 1..1000 (417)
3. `blazesbot/core/fps_do_cliente.py:419` `_patchar_objetos_vivos (escrita)` (consumidor): escreve MS_POR_QUADRO=16 em cada objeto vivo; conta em escritos
4. `blazesbot/core/fps_do_cliente.py:322` `_aplicar` (consumidor): escritos==0 vira erro; >0 segue para o construtor

*Decisões que dependem dele:* Valor fora de 1..1000 poupa o objeto (nao e do laco). Leitura nula pula o objeto. Sem nenhum escrito o patch inteiro e recusado.

##### No FaustoBot

**`FrameLimit IntervalOffset`**

1. `src/MFXBot.Core/Memory/FrameLimit.cs:25` `FrameLimit.IntervalOffset` (definicao): const int 0x3C
2. `src/MFXBot.Core/Memory/FrameLimit.cs:116` `FrameLimit.ApplyInterval` (leitor): le obj+0x3C e exige 1..1000 antes de gravar
3. `src/MFXBot.Core/Memory/FrameLimit.cs:117` `FrameLimit.ApplyInterval` (intermediario): WriteProcessMemory(obj+0x3C, value) e conta objects++ se escreveu 4 bytes
4. `src/MFXBot.Core/Memory/FrameLimit.cs:89` `FrameLimit.Status` (leitor): le obj+0x3C de cada objeto apenas para diagnostico
5. `src/MFXBot.Core/Memory/FrameLimit.cs:35` `FrameLimit.ApplyLogged/RestoreLogged` (intermediario): calcula o valor: 1000/fps (16 a 60 fps) ou DefaultIntervalMs=30 (const na linha 32)
6. `src/MFXBot.Core/Bot/LoginManager.cs:216` `LoginManager (login concluido)` (consumidor): com Fps60OnLogin e PID conhecido chama FrameLimit.ApplyLogged(account.Name, loggedPid) (linha 217)
7. `src/MFXBot.App/UiBridge.cs:796` `UiBridge menu 'fps60'` (consumidor): le FrameLimit.IsApplied(pid); em Task.Run chama RestoreLogged (800) se ligado, ApplyLogged (802) se nao
8. `src/MFXBot.App/UiBridge.cs:194` `UiBridge.CharMenuState` (consumidor): usa FrameLimit.IsApplied(c.Pid) para marcar o check do menu do personagem

*Decisões que dependem dele:* Pilar do toggle de 60 fps. Leitura fora de 1..1000 ou nula: o objeto e ignorado (nao grava). Se nenhum objeto for gravado, o Logged loga Warn 'nenhum objeto achado' (linha 50) mas o construtor pode ter sido trocado. FrameLimit.Status e FrameLimit.Apply (publicos) nao tem chamador fora de FrameLimit.cs em src.

<a id="tmr-04"></a>
#### tmr-04 · OFF_VIVO = FrameLimit CheckOffset

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_VIVO | — | +0x15C | objeto do laço de quadro | uint32 | não | **vivo**: vivo |
| FaustoBot | FrameLimit CheckOffset | — | obj+0x15C | objeto do limitador de quadros (heap privado) | int32 | não | **vivo**: vivo (copiado do RaaskiBot FUN_00524b0x) |

**Significado**

- BlazesBot (`OFF_VIVO`): Objeto vivo se +0x15C != 0.
- FaustoBot (`FrameLimit CheckOffset`): Campo que precisa ser diferente de 0 para considerar o objeto valido (filtra copias mortas).

##### No BlazesBot

**`OFF_VIVO`**

1. `blazesbot/core/fps_do_cliente.py:119` `OFF_VIVO` (definicao): 0x15C
2. `blazesbot/core/fps_do_cliente.py:414` `_patchar_objetos_vivos` (leitor): le obj+0x15C
3. `blazesbot/core/fps_do_cliente.py:418` `_patchar_objetos_vivos` (consumidor): so patcha se != 0; leitura nula/curta pula o objeto

*Decisões que dependem dele:* Filtra objetos mortos/instancias antigas. Se todos vierem 0, 'nenhum objeto de quadro vivo (o personagem esta no mundo?)' e nada e gravado.

##### No FaustoBot

**`FrameLimit CheckOffset`**

1. `src/MFXBot.Core/Memory/FrameLimit.cs:26` `FrameLimit.CheckOffset` (definicao): const int 0x15C
2. `src/MFXBot.Core/Memory/FrameLimit.cs:116` `FrameLimit.ApplyInterval` (leitor): reader.ReadInt32(obj + CheckOffset) is not (null or 0) como condicao junto com o intervalo 1..1000
3. `src/MFXBot.Core/Memory/FrameLimit.cs:117` `FrameLimit.ApplyInterval (guarda de escrita)` (consumidor): so grava +0x3C se o check passou
4. `src/MFXBot.Core/Bot/LoginManager.cs:216` `LoginManager (login concluido)` (consumidor): com Fps60OnLogin e PID conhecido chama FrameLimit.ApplyLogged(account.Name, loggedPid) (linha 217)
5. `src/MFXBot.App/UiBridge.cs:796` `UiBridge menu 'fps60'` (consumidor): le FrameLimit.IsApplied(pid); em Task.Run chama RestoreLogged (800) se ligado, ApplyLogged (802) se nao

*Decisões que dependem dele:* Filtro de seguranca da escrita. Leitura nula ou 0: objeto pulado (nao grava); se todos falharem, 'nenhum objeto achado' (Warn). Nao e lido por Status nem IsApplied.

<a id="tmr-05"></a>
#### tmr-05 · ADDR_FPS_CONSTRUTOR = FrameLimit construtor (CtorHead/CtorTail)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_FPS_CONSTRUTOR | 0x00B1DE98 (inicio do mov, 13 bytes); o imm32 gravado fica em 0x00B1DE9B (+3) | +3 (DESLOCAMENTO_DO_IMM) | client.exe (código) | código (RVA) | sim | **vivo**: vivo; imm32 reescrito |
| FaustoBot | FrameLimit construtor (CtorHead/CtorTail) | 0x00B1DE98 | C7 46 3C ?? ?? ?? ?? 88 5E 41 88 5E 42; imm32 em ctor+3 | client.exe (codigo) | assinatura de scan + patch de imm32 | sim | **vivo**: vivo (31/10/2026); volta ao reabrir o cliente |

**Significado**

- BlazesBot (`ADDR_FPS_CONSTRUTOR`): Construtor com mov [esi+0x3C],imm32=30 (RVA 0x71DE98); patch troca por 16.
- FaustoBot (`FrameLimit construtor (CtorHead/CtorTail)`): mov [esi+3C],30 do construtor; o imm32 e trocado para objetos criados depois.

##### No BlazesBot

**`ADDR_FPS_CONSTRUTOR`**

1. `blazesbot/core/fps_do_cliente.py:122` `ADDR_FPS_CONSTRUTOR / _PADRAO_B` (definicao): RVA 0x71DE98; padrao c7463c ???? 885e41885e42 (linha 114), TAMANHO_B 13, DESLOCAMENTO_DO_IMM 3 (117)
2. `blazesbot/core/fps_do_cliente.py:346` `_achar_b` (leitor): confere o padrao em base+RVA; senao exige 1 ocorrencia na imagem
3. `blazesbot/core/fps_do_cliente.py:312` `_aplicar` (leitor): le o imm32 em end_b+3; ja == 16 -> 'ja estava' sem varrer
4. `blazesbot/core/fps_do_cliente.py:424` `_patchar_construtor` (consumidor): VirtualProtectEx, escreve 16 em end_b+3, releitura, restaura protecao, esvazia cache

*Decisões que dependem dele:* E o ultimo passo do patch (grava depois de varrer os objetos vivos) e o marcador de 'ja aplicado'. Padrao nao achado: recusa. Protecao recusada ou releitura diferente: devolve erro e loga warning no supervisor (_aplicar_o_fps).

##### No FaustoBot

**`FrameLimit construtor (CtorHead/CtorTail)`**

1. `src/MFXBot.Core/Memory/FrameLimit.cs:23` `FrameLimit.CtorTail/CtorHead` (definicao): CtorTail (23) = 88 5E 41 88 5E 42; CtorHead (24) = C7 46 3C
2. `src/MFXBot.Core/Memory/FrameLimit.cs:148` `FrameLimit.Locate` (leitor): Scan(CtorTail, ate 64 hits) -> a-7 -> confere CtorHead (150) -> SingleOrDefault (151); null se nao for unico
3. `src/MFXBot.Core/Memory/FrameLimit.cs:59` `FrameLimit._ctor (cache estatico)` (intermediario): IsApplied guarda o endereco achado (linha 70)
4. `src/MFXBot.Core/Memory/FrameLimit.cs:120` `FrameLimit.ApplyInterval` (consumidor): VirtualProtectEx RWX em ctor+3, grava 4 bytes, restaura protecao e FlushInstructionCache (122-128)
5. `src/MFXBot.Core/Memory/FrameLimit.cs:71` `FrameLimit.IsApplied` (consumidor): reader.ReadInt32(c + 3) is >=1 and <30 define o estado ligado
6. `src/MFXBot.App/UiBridge.cs:194` `UiBridge.CharMenuState / menu fps60` (consumidor): check do menu e escolha entre Restore/Apply (796-802)
7. `src/MFXBot.Core/Bot/LoginManager.cs:216` `LoginManager (login concluido)` (consumidor): com Fps60OnLogin e PID conhecido chama FrameLimit.ApplyLogged(account.Name, loggedPid) (linha 217)

*Decisões que dependem dele:* IsApplied (check do menu e escolha ligar/desligar) depende apenas deste valor. Se ctor nao for achado (null): so os objetos existentes sao alterados e IsApplied devolve false, portanto o menu sempre 'aplica' em vez de desligar. Falha de VirtualProtectEx: patched=false, log menciona 'so o construtor foi trocado' apenas quando objetos==0. Observacao: _ctor e cache estatico por processo-do-bot (mesmo endereco em todos os clientes).

<a id="tmr-06"></a>
#### tmr-06 · ADDR_DONO (limpeza de timers) = TimerListCleanup OwnerPointer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_DONO (limpeza de timers) | 0x0117B2D8 | — | global (dono da lista de EvProcess) | ponteiro (VA) | não | **vivo**: vivo; 10 clientes; 22,4 -> 61,0 fps |
| FaustoBot | TimerListCleanup OwnerPointer | 0x0117B2D8 (e 0x0117B2DC) | [0x0117B2D8] == [0x0117B2DC] | gerenciador de processos/timers (estatico, endereco absoluto sem ImageBase) | ponteiro uint32 | não | **vivo**: vivo (04/11/2026) |

**Significado**

- BlazesBot (`ADDR_DONO (limpeza de timers)`): [0x0117B2D8] = dono; [ADDR_DONO+4] repete como coerência; lista em dono+0xC8.
- FaustoBot (`TimerListCleanup OwnerPointer`): Ponteiro para o objeto dono da std::list<SmartPtr<EvProcess>>; +4 repete o valor (coerencia).

##### No BlazesBot

**`ADDR_DONO (limpeza de timers)`**

1. `blazesbot/core/limpeza_de_timers.py:68` `ADDR_DONO` (definicao): 0x117B2D8 absoluto; [ADDR_DONO]=dono, lista em dono+0xC8
2. `blazesbot/core/limpeza_de_timers.py:211` `_localizar` (leitor): r.u32(ADDR_DONO) e confere [ADDR_DONO+4]==dono (212); incoerente/zero recusa com 'cliente ainda carregando'
3. `blazesbot/core/limpeza_de_timers.py:174` `_Leitor.u32` (intermediario): ReadProcessMemory de 4 bytes; falha levanta OSError
4. `blazesbot/core/limpeza_de_timers.py:217` `tamanho / limpar` (intermediario): ambos chamam _localizar (227 e 252) e recebem (leitor, this=dono+0xC8)
5. `blazesbot/bot/supervisor.py:1440` `Zelador.da_sessao` (consumidor): cria um Zelador por login/PID; o finally da sessao o para
6. `blazesbot/core/limpeza_de_timers.py:368` `Zelador._laco` (consumidor): a cada 300 s chama tamanho() e, acima de 10 mil itens, limpar()

*Decisões que dependem dele:* Decide se o Zelador consegue ler/limpar a lista de timers do cliente. Se vier 0 ou incoerente, _localizar devolve texto de recusa: tamanho() devolve None (o laco ignora) e limpar() devolve Resultado(erro) logado como warning; nada e gravado.

##### No FaustoBot

**`TimerListCleanup OwnerPointer`**

1. `src/MFXBot.Core/Memory/TimerListCleanup.cs:32` `TimerListCleanup.OwnerPointer` (definicao): const long 0x117B2D8 (absoluto)
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:96` `TimerListCleanup.Locate` (leitor): owner = ReadUInt32(OwnerPointer) ?? 0; exige >= 0x10000 e ReadUInt32(OwnerPointer+4)==owner (97)
3. `src/MFXBot.Core/Memory/TimerListCleanup.cs:102` `TimerListCleanup.Locate` (intermediario): this = owner + ListInOwner (0xC8); sentinela = ReadUInt32(this+4) (103) -> ListPlace(this, sentinel) (109)
4. `src/MFXBot.Core/Memory/TimerListCleanup.cs:62` `TimerListCleanup.Clean / Count` (consumidor): Clean (57) e Count (43; sem chamador externo em src) usam o ListPlace; Snapshot e Relink operam sobre ele
5. `src/MFXBot.Core/Memory/TimerJanitor.cs:39` `TimerJanitor.Loop` (consumidor): TimerListCleanup.Clean(c.Pid, write: true, MinStopped) para cada cliente em jogo, a cada 5 min
6. `src/MFXBot.App/UiBridge.cs:123` `UiBridge (construtor)` (consumidor): _timerJanitor = new TimerJanitor(5) (campo na linha 92)

*Decisões que dependem dele:* Decide se a limpeza de timers parados roda. Owner <0x10000 ou +4 incoerente: retorna TimerListResult(Ok=false, 'ponteiro do dono da lista vazio ou incoerente (cliente ainda carregando?)'); Janitor loga Warn a cada 5 min e nao grava. Divergencia: BotSettings.CleanGameTimersMinutes (BotSettings.cs:81, padrao 10, '0 = desligada') nao e lido em lugar nenhum de src; o intervalo e fixo em 5 (UiBridge.cs:123).

<a id="tmr-07"></a>
#### tmr-07 · OFF_LISTA_NO_DONO = TimerListCleanup ListInOwner

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | OFF_LISTA_NO_DONO | — | dono+0xC8 | dono | std::list | sim | **vivo**: vivo; tamanho reescrito |
| FaustoBot | TimerListCleanup ListInOwner | — | [owner]+0xC8 (sentinela lista+4, tamanho lista+8) | dono da lista de processos | offset | sim | **vivo**: vivo (04/11/2026) |

**Significado**

- BlazesBot (`OFF_LISTA_NO_DONO`): std::list<SmartPtr<EvProcess>> em dono+0xC8: +4 sentinela, +8 tamanho.
- FaustoBot (`TimerListCleanup ListInOwner`): Posicao da lista dentro do dono; sentinela em lista+4; tamanho em lista+8.

##### No BlazesBot

**`OFF_LISTA_NO_DONO`**

1. `blazesbot/core/limpeza_de_timers.py:69` `OFF_LISTA_NO_DONO` (definicao): 0xC8
2. `blazesbot/core/limpeza_de_timers.py:214` `_localizar` (leitor): retorna dono + OFF_LISTA_NO_DONO como this da std::list
3. `blazesbot/core/limpeza_de_timers.py:231` `tamanho` (intermediario): le this+8 (tamanho)
4. `blazesbot/core/limpeza_de_timers.py:281` `_limpar` (intermediario): sent = u32(this+4) (sentinela); _foto percorre a partir dela (282)
5. `blazesbot/core/limpeza_de_timers.py:329` `_limpar (escrita)` (consumidor): j.escrever(this+8, len(corrente)-2) grava o novo tamanho depois de religar a corrente
6. `blazesbot/core/limpeza_de_timers.py:371` `Zelador._laco` (consumidor): usa o tamanho para decidir limpar (> ITENS_PARA_LIMPAR, 10 mil)

*Decisões que dependem dele:* O tamanho decide se a limpeza roda. Leitura falha: tamanho() devolve None e nada acontece naquele ciclo. Na limpeza, falha ao gravar o tamanho devolve erro 'corrente religada, mas o tamanho nao gravou'.

##### No FaustoBot

**`TimerListCleanup ListInOwner`**

1. `src/MFXBot.Core/Memory/TimerListCleanup.cs:33` `TimerListCleanup.ListInOwner` (definicao): const int 0xC8
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:102` `TimerListCleanup.Locate` (leitor): this = owner + ListInOwner; sentinela via this+4 (103)
3. `src/MFXBot.Core/Memory/TimerListCleanup.cs:193` `TimerListCleanup.Relink` (leitor): confere ReadUInt32(list.This + 8) == nodes.Count + extra antes de gravar
4. `src/MFXBot.Core/Memory/TimerListCleanup.cs:210` `TimerListCleanup.Relink` (intermediario): Write(handle, list.This + 8, (uint)keep.Count): regrava o tamanho
5. `src/MFXBot.Core/Memory/TimerJanitor.cs:39` `TimerJanitor.Loop` (consumidor): dispara a limpeza (write: true) a cada 5 min por cliente

*Decisões que dependem dele:* Tamanho da lista diverge dos nos contados: 'ABORTADO: o tamanho da lista nao bate com os nos' (nada gravado). Se a gravacao do tamanho falhar depois de religar a corrente: devolve Ok=false 'corrente religada, mas o tamanho nao gravou' (211). Jogo fica pausado durante tudo (threads suspensas), retomadas no finally (215-224).

<a id="tmr-08"></a>
#### tmr-08 · RVA_METODO + ASSINATURA_METODO = TimerListCleanup ListMethod (assinatura)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | RVA_METODO + ASSINATURA_METODO | 0x00A807E0 | — | client.exe (código) | código + assinatura 6aff6808... | não | **vivo**: vivo |
| FaustoBot | TimerListCleanup ListMethod (assinatura) | 0x00A807E0 | 6A FF 68 08 71 E3 00 64 A1 00 00 00 00 50 83 EC 28 53 55 56 57 | client.exe (codigo, endereco fixo) | assinatura de bytes em endereco fixo | não | **vivo**: vivo (04/11/2026) |

**Significado**

- BlazesBot (`RVA_METODO + ASSINATURA_METODO`): Método que percorre a lista (RVA 0x6807E0), 21 bytes de conferência.
- FaustoBot (`TimerListCleanup ListMethod (assinatura)`): Metodo que percorre a lista; conferido byte a byte antes de qualquer escrita (guarda de versao do jogo).

##### No BlazesBot

**`RVA_METODO + ASSINATURA_METODO`**

1. `blazesbot/core/limpeza_de_timers.py:70` `RVA_METODO / ASSINATURA_METODO` (definicao): RVA 0x6807E0 + 21 bytes (linha 71)
2. `blazesbot/core/limpeza_de_timers.py:206` `_localizar` (leitor): j.ler(base+RVA_METODO, 21) != ASSINATURA_METODO recusa com 'versao diferente do cliente'
3. `blazesbot/core/limpeza_de_timers.py:227` `tamanho / limpar` (consumidor): so seguem se _localizar aceitou

*Decisões que dependem dele:* Trava de versao: assinatura divergente ou leitura None faz recusar sem gravar (tamanho() None; limpar() erro). Nenhum outro uso do valor.

##### No FaustoBot

**`TimerListCleanup ListMethod (assinatura)`**

1. `src/MFXBot.Core/Memory/TimerListCleanup.cs:34` `TimerListCleanup.ListMethod / ListMethodBytes` (definicao): ListMethod=0xA807E0 (34); bytes Convert.FromHexString (35)
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:86` `TimerListCleanup.Locate` (leitor): ReadBytes(ListMethod, len) e SequenceEqual; senao reason 'assinatura do metodo da lista nao confere (versao diferente do cliente?)' (88)
3. `src/MFXBot.Core/Memory/TimerListCleanup.cs:62` `TimerListCleanup.Clean / Count` (consumidor): Locate null -> Clean devolve Ok=false com o motivo; Count devolve null
4. `src/MFXBot.Core/Memory/TimerJanitor.cs:42` `TimerJanitor.Loop` (consumidor): !r.Ok -> Log.Warn 'limpeza dos timers: <motivo>' (43)

*Decisões que dependem dele:* Trava de seguranca: outra versao do client.exe -> nenhuma escrita, apenas Warn a cada 5 min. Leitura nula do endereco tambem cai no mesmo ramo.

<a id="tmr-09"></a>
#### tmr-09 · RVA_CHAMADA + ASSINATURA_CHAMADA = TimerListCleanup ListCall (assinatura)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | RVA_CHAMADA + ASSINATURA_CHAMADA | 0x009F2B66 | — | client.exe (código) | código + assinatura 518d8ec8... | não | **vivo**: vivo |
| FaustoBot | TimerListCleanup ListCall (assinatura) | 0x009F2B66 | 51 8D 8E C8 00 00 00 E8 6E DC 08 00 | client.exe (codigo, endereco fixo) | assinatura de bytes em endereco fixo | não | **vivo**: vivo (04/11/2026) |

**Significado**

- BlazesBot (`RVA_CHAMADA + ASSINATURA_CHAMADA`): Chamada com this = dono+0xC8 (RVA 0x5F2B66; 0x5F2B6D).
- FaustoBot (`TimerListCleanup ListCall (assinatura)`): push ecx; lea ecx,[esi+0C8]; call: confirma que dono+0xC8 e a lista.

##### No BlazesBot

**`RVA_CHAMADA + ASSINATURA_CHAMADA`**

1. `blazesbot/core/limpeza_de_timers.py:72` `RVA_CHAMADA / ASSINATURA_CHAMADA` (definicao): RVA 0x5F2B66 + 12 bytes (linha 73); a chamada em si fica em 0x5F2B6D (docstring 8)
2. `blazesbot/core/limpeza_de_timers.py:208` `_localizar` (leitor): confere os bytes; diferente recusa
3. `blazesbot/core/limpeza_de_timers.py:227` `tamanho / limpar` (consumidor): so seguem se _localizar aceitou

*Decisões que dependem dele:* Segunda trava de versao, mesma consequencia da anterior: sem match nao le nem grava a lista.

##### No FaustoBot

**`TimerListCleanup ListCall (assinatura)`**

1. `src/MFXBot.Core/Memory/TimerListCleanup.cs:34` `TimerListCleanup.ListCall / ListCallBytes` (definicao): ListCall=0x9F2B66 (34); bytes (36)
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:91` `TimerListCleanup.Locate` (leitor): ReadBytes(ListCall, len) SequenceEqual; senao 'assinatura da chamada nao confere' (93)
3. `src/MFXBot.Core/Memory/TimerListCleanup.cs:62` `TimerListCleanup.Clean` (consumidor): retorna Ok=false se Locate recusar
4. `src/MFXBot.Core/Memory/TimerJanitor.cs:43` `TimerJanitor.Loop` (consumidor): Log.Warn com o motivo; nenhuma escrita

*Decisões que dependem dele:* Segunda guarda de versao: confirma o offset 0xC8. Nao confere ou nao le: limpeza recusada, sem gravar.

<a id="tmr-10"></a>
#### tmr-10 · RVA_VT_REFCOUNTER = VtRefCounter

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | RVA_VT_REFCOUNTER | 0x00F1727C | — | client.exe | vtable (RVA 0xB1727C) | não | **vivo**: vivo |
| FaustoBot | VtRefCounter | 0x00F1727C | valor em contador+0 (vtable) | contador de referencia do SmartPtr (valor em client.exe) | uint32 (valor de comparacao) | não | **vivo**: vivo (04/11/2026) |

**Significado**

- BlazesBot (`RVA_VT_REFCOUNTER`): Vtable __RefCounter<SmartPtr<EvProcess>>.
- FaustoBot (`VtRefCounter`): Vtable do contador; no no da lista +0xC aponta o contador; contador+4 = contagem; +8 = objeto.

##### No BlazesBot

**`RVA_VT_REFCOUNTER`**

1. `blazesbot/core/limpeza_de_timers.py:74` `RVA_VT_REFCOUNTER` (definicao): 0xB1727C
2. `blazesbot/core/limpeza_de_timers.py:196` `_Leitor.parado` (leitor): compara u32(rcb) com base+RVA_VT_REFCOUNTER
3. `blazesbot/core/limpeza_de_timers.py:271` `_foto` (intermediario): chama parado(no) para cada no
4. `blazesbot/core/limpeza_de_timers.py:319` `_limpar` (consumidor): revalida ate 2000 parados com pausado=True antes de gravar

*Decisões que dependem dele:* Se a vtable nao bate, o no e tratado como vivo (nunca removido). Leitura falha (OSError) em _foto aborta a limpeza ('falhou: ...').

##### No FaustoBot

**`VtRefCounter`**

1. `src/MFXBot.Core/Memory/TimerListCleanup.cs:37` `TimerListCleanup.VtRefCounter` (definicao): const uint 0xF1727C junto de VtTimer e Infinite
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:141` `TimerListCleanup.IsStopped` (leitor): refCounter>=0x10000, ReadBytes(refCounter,12) e ToUInt32(rc,0)==VtRefCounter; senao nao e parado
3. `src/MFXBot.Core/Memory/TimerListCleanup.cs:143` `TimerListCleanup.IsStopped` (intermediario): count=rc+4 deve ser 1 (ou 2 com paused=true) (144); obj = rc+8 (146)
4. `src/MFXBot.Core/Memory/TimerListCleanup.cs:132` `TimerListCleanup.Snapshot` (consumidor): preenche Node.Stopped (paused:false)
5. `src/MFXBot.Core/Memory/TimerListCleanup.cs:181` `TimerListCleanup.Relink` (consumidor): reconfere ate 64 parados com paused:true
6. `src/MFXBot.Core/Memory/TimerJanitor.cs:39` `TimerJanitor.Loop` (consumidor): dispara Clean; nada limpo sem 10.000 parados

*Decisões que dependem dele:* Decide se um no e 'parado'. Leitura nula, vtable diferente ou contagem != 1: no tratado como vivo (nao e removido), ou seja, falha segura. Na reconferencia pausada (Relink), um dos 64 primeiros deixar de ser parado aborta a limpeza.

<a id="tmr-11"></a>
#### tmr-11 · RVA_VT_TIMER = VtTimer (EvProcessTimer)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | RVA_VT_TIMER | 0x00F172D4 | — | client.exe | vtable (RVA 0xB172D4) | não | **vivo**: vivo |
| FaustoBot | VtTimer (EvProcessTimer) | 0x00F172D4 | valor em timer+0 (vtable) | timer (valor em client.exe) | uint32 (valor de comparacao) | não | **vivo**: vivo (31/10 e 04/11/2026) |

**Significado**

- BlazesBot (`RVA_VT_TIMER`): Vtable ev_base::EvProcessTimer.
- FaustoBot (`VtTimer (EvProcessTimer)`): Vtable de ev_base::EvProcessTimer (RTTI .?AVEvProcessTimer@ev_base@@). Parado = sem callback, duracao infinita, sem sucessor, nao terminado.

##### No BlazesBot

**`RVA_VT_TIMER`**

1. `blazesbot/core/limpeza_de_timers.py:75` `RVA_VT_TIMER` (definicao): 0xB172D4
2. `blazesbot/core/limpeza_de_timers.py:200` `_Leitor.parado` (leitor): compara u32(t) com base+RVA_VT_TIMER como primeiro criterio de parado
3. `blazesbot/core/limpeza_de_timers.py:271` `_foto` (intermediario): monta o conjunto de parados
4. `blazesbot/core/limpeza_de_timers.py:319` `_limpar` (consumidor): revalida com o jogo pausado

*Decisões que dependem dele:* Vtable diferente -> no nao e timer -> permanece na lista. Sem consumidor alem de parado().

##### No FaustoBot

**`VtTimer (EvProcessTimer)`**

1. `src/MFXBot.Core/Memory/TimerListCleanup.cs:37` `TimerListCleanup.VtTimer` (definicao): const uint 0xF172D4
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:148` `TimerListCleanup.IsStopped` (leitor): ReadBytes(obj,0x48) (147) e ToUInt32(t,0)==VtTimer
3. `src/MFXBot.Core/Memory/TimerCleanup.cs:148` `TimerCleanup.VTable (RTTI, codigo morto)` (definicao): acha o mesmo valor via RTTI em vez de constante (150-163)
4. `src/MFXBot.Core/Memory/TimerListCleanup.cs:132` `TimerListCleanup.Snapshot` (consumidor): Node.Stopped
5. `src/MFXBot.Core/Memory/TimerJanitor.cs:39` `TimerJanitor.Loop` (consumidor): limpeza periodica

*Decisões que dependem dele:* Garante que o objeto do SmartPtr e mesmo um EvProcessTimer antes de classifica-lo parado. Vtable diferente/leitura nula: no vivo (nao removido). TimerCleanup.VTable so e usada por TimerCleanup.Timers (codigo morto).

<a id="tmr-12"></a>
#### tmr-12 · Timer parado (+0x20,+0x28,+0x3C,+0x44) = EvProcessTimer campos de decisao

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Timer parado (+0x20,+0x28,+0x3C,+0x44) | — | +0x20,+0x28,+0x3C,+0x44 | EvProcessTimer | struct | não | **vivo**: vivo; 471 mil timers medidos |
| FaustoBot | EvProcessTimer campos de decisao | — | +0x20,+0x21,+0x28,+0x30,+0x3C,+0x44 (e +0x34,+0x38,+0x40 so documentais) | EvProcessTimer | campos de struct | não | **vivo**: vivo para TimerListCleanup; TimerCleanup (que escrevia +0x20=1) desligado em 31/10/2026 |

**Significado**

- BlazesBot (`Timer parado (+0x20,+0x28,+0x3C,+0x44)`): +0x20 terminado (byte 0), +0x28 sucessor 0, +0x3C duração INFINITO 0xFFFFFFFF, +0x44 callback 0.
- FaustoBot (`EvProcessTimer campos de decisao`): +0x20 terminado, +0x21 rodando, +0x28 sucessor, +0x30 tempo decorrido, +0x34 intervalo, +0x38 proximo disparo, +0x3C duracao (0xFFFFFFFF infinito), +0x40 disparos, +0x44 callback.

##### No BlazesBot

**`Timer parado (+0x20,+0x28,+0x3C,+0x44)`**

1. `blazesbot/core/limpeza_de_timers.py:76` `criterio de parado + INFINITO` (definicao): INFINITO=0xFFFFFFFF; offsets +0x20,+0x28,+0x3C,+0x44 estao literais em parado (200-201)
2. `blazesbot/core/limpeza_de_timers.py:199` `_Leitor.parado` (leitor): bloco(ptr_timer, 0x48); exige vtable, +0x44==0, +0x3C==INFINITO, +0x28==0, byte +0x20==0
3. `blazesbot/core/limpeza_de_timers.py:271` `_foto` (consumidor): adiciona a parados; os FOLGA_DOS_NOVOS (500) mais novos sao retirados (276)
4. `blazesbot/core/limpeza_de_timers.py:319` `_limpar` (consumidor): revalida com pausado=True

*Decisões que dependem dele:* Define o que e descartavel. Se algum campo diverge o timer fica; se a leitura do bloco falha (OSError) a limpeza inteira aborta sem gravar.

##### No FaustoBot

**`EvProcessTimer campos de decisao`**

1. `src/MFXBot.Core/Memory/TimerCleanup.cs:23` `TimerCleanup consts` (definicao): Terminated=0x20, Running=0x21, Elapsed=0x30, Duration=0x3C, Callback=0x44
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:148` `TimerListCleanup.IsStopped` (leitor): le +0x44==0 (148), +0x3C==Infinite, +0x28==0, t[0x20]==0 (149); +0x21 nao e lido aqui
3. `src/MFXBot.Core/Memory/TimerCleanup.cs:98` `TimerCleanup.IsDead` (leitor): le +0x20, +0x21, +0x3C, +0x44 (99-100)
4. `src/MFXBot.Core/Memory/TimerCleanup.cs:61` `TimerCleanup.DeadNow` (leitor): compara +0x30 entre duas leituras para provar que o timer esta na lista
5. `src/MFXBot.Core/Memory/TimerListCleanup.cs:132` `TimerListCleanup.Snapshot/Relink` (consumidor): usa o resultado IsStopped
6. `src/MFXBot.Core/Memory/TimerCleanup.cs:85` `TimerCleanup.MarkGradually` (consumidor): unico ponto que escreve (+0x20=1), mas sem chamador em src

*Decisões que dependem dele:* Define 'parado' e portanto o que a limpeza descarta. Qualquer campo diferente do esperado: timer preservado (falha segura). +0x34/+0x38/+0x40 nao sao lidos por nenhum codigo.

<a id="tmr-13"></a>
#### tmr-13 · Nó da lista de timers = TimerListCleanup no da lista (religacao)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Nó da lista de timers | — | +0,+4,+0xC | nó | struct | sim | **vivo**: vivo; aborta se divergir |
| FaustoBot | TimerListCleanup no da lista (religacao) | — | no+0 (prox), no+4 (ant), no+0xC (SmartPtr); sentinela+0/+4; lista+8 (tamanho) | no da lista de processos | escrita de 4 bytes em ponteiros da lista | sim | **vivo**: vivo (04/11/2026) |

**Significado**

- BlazesBot (`Nó da lista de timers`): +0 próximo, +4 anterior, +0xC refcounter; refcounter: +0 vtable, +4 contagem (1; 2 pausado), +8 ptr ao timer.
- FaustoBot (`TimerListCleanup no da lista (religacao)`): Com threads suspensas, religa sentinela -> vivos -> sentinela e regrava o tamanho; os 500 mais novos ficam.

##### No BlazesBot

**`Nó da lista de timers`**

1. `blazesbot/core/limpeza_de_timers.py:266` `layout do no (docstring/codigo)` (definicao): +0 next, +4 prev, +0xC refcounter (parado: 194-195; _foto: 266-273)
2. `blazesbot/core/limpeza_de_timers.py:262` `_foto` (leitor): caminha a corrente conferindo prev==anterior; layout fora disso devolve 'layout inesperado'
3. `blazesbot/core/limpeza_de_timers.py:194` `_Leitor.parado` (leitor): rc=u32(no+0xC); bloco(rc,12): vtable, contagem (1; 2 se pausado), ptr ao timer
4. `blazesbot/core/limpeza_de_timers.py:323` `_limpar (escrita)` (consumidor): reescreve next (a) e prev (b+4) de cada par da corrente sentinela->vivos->novos->sentinela

*Decisões que dependem dele:* Decide quais nos saem da lista. Qualquer divergencia (layout, no mudou, deixou de ser parado, escrita falhou) aborta sem religar mais; nada e liberado (orfaos validos).

##### No FaustoBot

**`TimerListCleanup no da lista (religacao)`**

1. `src/MFXBot.Core/Memory/TimerListCleanup.cs:39` `TimerListCleanup.KeepNewest / MaxNodes` (definicao): KeepNewest=500 (39), MaxNodes=3_000_000 (40)
2. `src/MFXBot.Core/Memory/TimerListCleanup.cs:113` `TimerListCleanup.Snapshot` (leitor): percorre nos lendo 16 bytes (121), confere back==prev (127), cria Node (132)
3. `src/MFXBot.Core/Memory/TimerListCleanup.cs:67` `TimerListCleanup.Clean` (intermediario): marca os KeepNewest finais como Stopped=false; retorna sem acao se stopped < minStopped (70)
4. `src/MFXBot.Core/Memory/TimerListCleanup.cs:152` `TimerListCleanup.Relink` (intermediario): SuspendAll (162, linha 253 define, Wow64SuspendThread 270), confere cabeca/elos (167-178) e ate 64 parados (180-182), calcula cauda (184-192) e tamanho (193)
5. `src/MFXBot.Core/Memory/TimerListCleanup.cs:227` `TimerListCleanup.Write` (intermediario): WriteProcessMemory de 4 bytes
6. `src/MFXBot.Core/Memory/TimerListCleanup.cs:202` `Relink escrita` (consumidor): sentinela->vivos (204), ultimo->sentinela (208), tamanho (210)
7. `src/MFXBot.Core/Memory/TimerJanitor.cs:39` `TimerJanitor.Loop` (consumidor): chama Clean(write:true, MinStopped=10000, linha 15)

*Decisões que dependem dele:* Qualquer divergencia (cabeca mudou, no mudou, parado deixou de ser parado, fim irreconhecivel, tamanho nao bate, escrita falhou) = ABORTADO, jogo retomado no finally e Warn no log; falha parcial na escrita da corrente (205/209) deixa lista possivelmente inconsistente (risco aceito/documentado so como mensagem). Parados nao sao liberados (vazamento de memoria inofensivo).

<a id="tmr-14"></a>
#### tmr-14 · Referências RVA da lista de timers (comentários) = TimerCleanup metodos EvProcess (legado)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Referências RVA da lista de timers (comentários) | 0x00A7F310 / 0x00A7FFB0 / 0x00A80856 | — | client.exe (código) | código | não | **não medido**: documentação do RE |
| FaustoBot | TimerCleanup metodos EvProcess (legado) | 0x00A7F2B0, 0x00A7F310, 0x00A807F0, 0x00A80540, 0x00A80360, 0x00A7FFB0 (+0xA80510/20/30) | enderecos de codigo (documentais) | client.exe (codigo) | enderecos em comentarios | não | **morto**: morto (TimerCleanup desligado em 31/10/2026; substituido por TimerListCleanup) |

**Significado**

- BlazesBot (`Referências RVA da lista de timers (comentários)`): 0x67F310 vfunc[2] callback, 0x67FFB0 std::list::remove (varre tudo), 0x680856 AddRef do iterador.
- FaustoBot (`TimerCleanup metodos EvProcess (legado)`): Metodos do EvProcess: terminar original, substituto, laco da lista, Tick, disparos vazios, remocao.

##### No BlazesBot

**`Referências RVA da lista de timers (comentários)`**

1. `blazesbot/core/limpeza_de_timers.py:10` `docstring de modulo` (definicao): 0x67F310 vfunc[2] callback (linha 10)
2. `blazesbot/core/limpeza_de_timers.py:20` `docstring de modulo` (definicao): 0x67FFB0 std::list::remove (linha 20)
3. `blazesbot/core/limpeza_de_timers.py:192` `docstring de _Leitor.parado` (definicao): 0x680856 AddRef do iterador (linha 192)

*Decisões que dependem dele:* Sem consumidor real: so documentacao do RE (porque nao marcar +0x20=1 e porque a contagem 2 e aceita com o jogo pausado). Nenhuma decisao do bot le estes enderecos.

##### No FaustoBot

**`TimerCleanup metodos EvProcess (legado)`**

1. `src/MFXBot.Core/Memory/TimerCleanup.cs:8` `comentario de TimerCleanup` (definicao): enderecos so em texto (linhas 8-17); nenhuma constante de endereco de metodo
2. `src/MFXBot.Core/Memory/TimerCleanup.cs:41` `TimerCleanup.NanosecondsPerNode/BatchBudgetMs/BatchPause` (intermediario): constantes derivadas da medicao (41, 46, 47) usadas apenas por MarkGradually (82)
3. `src/MFXBot.Core/Memory/TimerJanitor.cs:8` `TimerJanitor (comentario)` (consumidor): cita que a antiga 'fica sem uso'

*Decisões que dependem dele:* Sem consumidor real: os enderecos nao sao lidos nem escritos pelo codigo; nenhum chamador de TimerCleanup.Count/DeadNow/MarkGradually em src fora de Memory/ (confirmado por busca). Falha de leitura nao existe, pois nada le.

<a id="tmr-15"></a>
#### tmr-15 · FrameLimit Instances (varredura de heap)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | FrameLimit Instances (varredura de heap) | — | faixa 0x00010000-0x7FFF0000 | processo (regioes MEM_PRIVATE graveis) | varredura de memoria | não | **vivo**: vivo |

**Significado**

- FaustoBot (`FrameLimit Instances (varredura de heap)`): Varre regioes privadas commit, protecao 0xCC, sem PAGE_GUARD, em blocos de 16 MB, atras de dwords alinhados iguais a vtable.

##### No FaustoBot

**`FrameLimit Instances (varredura de heap)`**

1. `src/MFXBot.Core/Memory/FrameLimit.cs:169` `FrameLimit.Instances` (definicao): chunk 1<<24 (171), faixa 0x10000..0x7FFF0000 (174-175), filtros State/Type/Protect/PAGE_GUARD (181)
2. `src/MFXBot.Core/Memory/FrameLimit.cs:175` `VirtualQueryEx + GameProcess.ReadBytes` (leitor): itera regioes e le blocos (185); dword scan com MemoryMarshal.Cast<byte,uint> (187-193)
3. `src/MFXBot.Core/Memory/FrameLimit.cs:115` `FrameLimit.ApplyInterval` (consumidor): foreach obj in Instances(...) aplica a escrita
4. `src/MFXBot.Core/Memory/FrameLimit.cs:89` `FrameLimit.Status` (consumidor): lista objetos e intervalos (sem consumidor externo)
5. `src/MFXBot.Core/Bot/LoginManager.cs:216` `LoginManager (login concluido)` (consumidor): com Fps60OnLogin e PID conhecido chama FrameLimit.ApplyLogged(account.Name, loggedPid) (linha 217)
6. `src/MFXBot.App/UiBridge.cs:796` `UiBridge menu 'fps60'` (consumidor): le FrameLimit.IsApplied(pid); em Task.Run chama RestoreLogged (800) se ligado, ApplyLogged (802) se nao

*Decisões que dependem dele:* Define o conjunto de objetos a alterar. Regiao ilegivel (ReadBytes null) e pulada em silencio (continue, 186); VirtualQueryEx zero encerra. Custo ~1,5 s por cliente (UiBridge.cs:788-790) por isso roda em Task.Run.

<a id="tmr-16"></a>
#### tmr-16 · PE header: CodeSection

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | PE header: CodeSection | 0x0040003C (e_lfanew em ImageBase+0x3C) | base+0x3C; pe+6; pe+20; sec+8/+12/+36 | client.exe (cabecalho PE na memoria) | parsing PE | não | **vivo**: vivo |

**Significado**

- FaustoBot (`PE header: CodeSection`): Acha a secao com IMAGE_SCN_CNT_CODE (0x20) e devolve (inicio,fim) da .text.

##### No FaustoBot

**`PE header: CodeSection`**

1. `src/MFXBot.Core/Memory/PetFix.cs:83` `PetFix.CodeSection` (definicao): le e_lfanew (86), NumberOfSections e SizeOfOptionalHeader (89), percorre secoes de 40 bytes (92-97) e devolve (imageBase+va, +size)
2. `src/MFXBot.Core/Memory/GameOffsets.cs:9` `GameOffsets.ImageBase` (intermediario): const 0x00400000 usada como base do PE
3. `src/MFXBot.Core/Memory/PetFix.cs:37` `PetFix.Status` (consumidor): sem CodeSection devolve resultado vazio (NotFound x3)
4. `src/MFXBot.Core/Memory/FrameLimit.cs:141` `FrameLimit.Locate` (consumidor): sem CodeSection lanca InvalidOperationException 'nao achei o codigo do client.exe'
5. `src/MFXBot.Core/Memory/PetFix.cs:54` `PetFix.Apply (via Status)` (consumidor): Apply chama Status que usa CodeSection

*Decisões que dependem dele:* Limita todas as varreduras de assinatura de PetFix e FrameLimit a .text. Leitura nula/valor absurdo (peOffset <=0 ou >0x1000): retorna null -> PetFix reporta tudo NotFound (nada aplicado) e FrameLimit lanca excecao (Warn no log); nenhuma escrita ocorre.

<a id="tmr-17"></a>
#### tmr-17 · TimerCleanup RTTI scan EvProcessTimer

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | TimerCleanup RTTI scan EvProcessTimer | 0x00F172D4 (resultado) | nome em td+8; col+12 -> td; ref a col em vtable-4 | client.exe (RTTI MSVC) | scan por RTTI | não | **morto**: morto (via TimerCleanup); metodo RTTI reutilizavel |

**Significado**

- FaustoBot (`TimerCleanup RTTI scan EvProcessTimer`): Acha a vtable pelo nome decorado do type descriptor.

##### No FaustoBot

**`TimerCleanup RTTI scan EvProcessTimer`**

1. `src/MFXBot.Core/Memory/TimerCleanup.cs:148` `TimerCleanup.VTable` (definicao): Scan do nome (151), td=name-8 (154), loop locator field-12 (157) com 2 dwords zero (158), ref ao locator (160), retorna refs[0]+4 (162); TimerClass const na linha 22
2. `src/MFXBot.Core/Memory/TimerCleanup.cs:103` `TimerCleanup.Timers` (intermediario): vtable = VTable(reader) ?? throw (105), varre heap MEM_PRIVATE (111-135)
3. `src/MFXBot.Core/Memory/TimerCleanup.cs:33` `TimerCleanup.Count / DeadNow` (consumidor): Count (33) e DeadNow (53) chamam Timers; MarkGradually (69) NAO usa VTable/Timers (diverge do inventario, que citava MarkGradually)

*Decisões que dependem dele:* Sem consumidor real: Count/DeadNow/MarkGradually nao tem chamador em src; ninguem executa o scan RTTI. Se executasse e nao achasse (name.Count != 1): lancaria 'nao achei a classe EvProcessTimer'.

<a id="tmr-18"></a>
#### tmr-18 · ADDR_FPS_SLOT_DO_METODO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_FPS_SLOT_DO_METODO | 0x00F24990 | — | client.exe | ponteiro | não | **vivo**: vivo |

**Significado**

- BlazesBot (`ADDR_FPS_SLOT_DO_METODO`): Único ponteiro para A (RVA 0xB24990).

##### No BlazesBot

**`ADDR_FPS_SLOT_DO_METODO`**

1. `blazesbot/core/fps_do_cliente.py:124` `ADDR_FPS_SLOT_DO_METODO` (definicao): RVA 0xB24990 (abs 0xF24990)
2. `blazesbot/core/fps_do_cliente.py:359` `_achar_vtable` (leitor): compara 4 bytes no slot com o endereco de A
3. `blazesbot/core/fps_do_cliente.py:399` `_patchar_objetos_vivos` (consumidor): a vtable resultante guia a varredura

*Decisões que dependem dele:* Atalho medido; se nao conferir cai para a busca na imagem (_todas, secao do PE, retrocesso ate o inicio da vtable). Falha total: erro e nada gravado.

<a id="tmr-19"></a>
#### tmr-19 · ADDR_FPS_FUNDO

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | ADDR_FPS_FUNDO | 0x00B2821B (inicio da ASSINATURA_FUNDO, 13 bytes); o imm8 gravado fica em 0x00B28228 (+13) | +13 (len(ASSINATURA_FUNDO)) | client.exe (código) | código (RVA) | sim | **vivo**: vivo; 10 -> ~50 fps medido |

**Significado**

- BlazesBot (`ADDR_FPS_FUNDO`): imm8 de 100 ms do ramo de segundo plano (RVA 0x72821B).

##### No BlazesBot

**`ADDR_FPS_FUNDO`**

1. `blazesbot/core/fps_do_cliente.py:127` `ASSINATURA_FUNDO / ADDR_FPS_FUNDO` (definicao): 13 bytes fixos 807d4500 7405 037d3c eb03 83c7; ADDR_FPS_FUNDO=0x72821B (129); imm8 e o byte seguinte (100 ms, 128)
2. `blazesbot/core/fps_do_cliente.py:252` `_aplicar_fundo` (leitor): le n+1 bytes em base+ADDR; se assinatura nao casa exige 1 ocorrencia na imagem; byte atual==16 -> 'ja estava'
3. `blazesbot/core/fps_do_cliente.py:265` `_aplicar_fundo (escrita)` (consumidor): imm=endereco+n; proteger, escrever MS_POR_QUADRO (16), reler, restaurar e esvaziar cache
4. `blazesbot/bot/supervisor.py:458` `AccountSupervisor._aplicar_o_fps` (consumidor): chama aplicar_fundo se config.fps_60_fundo (nasce False, config.py:1517)
5. `blazesbot/core/fps_do_cliente.py:290` `aplicar_em_todos` (consumidor): fundo=True via web_app.py:470-475

*Decisões que dependem dele:* Controla os fps com a janela em segundo plano (10 -> ~50). Assinatura ausente/ambigua: recusa 'nao vou escrever'. DIVERGENCIA com o inventario: 0x72821B nao e o byte escrito, e o inicio da assinatura; o byte escrito e RVA 0x728228.

<a id="tmr-20"></a>
#### tmr-20 · Contador global de quadros

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Contador global de quadros | 0x012BFEA0 | — | global | uint32 | não | **não medido**: documentação |

**Significado**

- BlazesBot (`Contador global de quadros`): [0x12BFEA0], +1 por quadro; usado para medir fps.

##### No BlazesBot

**`Contador global de quadros`**

1. `blazesbot/core/fps_do_cliente.py:82` `docstring do modulo` (definicao): [0x12BFEA0] +1 por quadro; usado para medir a tabela de fps (linhas 75-87)

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo le 0x12BFEA0; foi usado so na medicao manual de 14/10/2026 e esta registrado em comentario. O bot nao decide nada com ele.

<a id="tmr-21"></a>
#### tmr-21 · Janela ativa (ebp+0x45)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Janela ativa (ebp+0x45) | — | +0x45 | objeto do laço de quadro | byte | não | **não medido**: documentação |

**Significado**

- BlazesBot (`Janela ativa (ebp+0x45)`): Byte de janela ativa que escolhe 0x64 ms ou o imm.

##### No BlazesBot

**`Janela ativa (ebp+0x45)`**

1. `blazesbot/core/fps_do_cliente.py:64` `docstring do modulo` (definicao): cmp byte [ebp+0x45],0 escolhe 100 ms ou +0x3C (linhas 62-68)
2. `blazesbot/core/fps_do_cliente.py:127` `ASSINATURA_FUNDO` (consumidor): os bytes 807d4500 (cmp [ebp+0x45],0) fazem parte da assinatura do ramo de fundo, so conferida, nunca lida em runtime

*Decisões que dependem dele:* Sem consumidor real como ponteiro: o byte +0x45 nunca e lido pelo bot; so aparece embutido nos bytes de assinatura que identificam o ramo a ser patchado.

<a id="tmr-22"></a>
#### tmr-22 · Corrente de todos os timers por id (0x011BF5EC) e a busca linear 0x00A7FCB0

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | Corrente de timers por id + "parar timer por id" | 0x011BF5EC (cabeça); 0x00A7FCB0 (busca); 0x011BF510 (último id) | nó embutido em timer+0x50: +0x50 dono (= cabeça), +0x54 próximo, +0x58 anterior, +0x5C o timer; timer+0x48 = id; cabeça+4 = 1º, cabeça+8 = último | global (singleton, iniciado em 0x00A7FC60) | código + lista circular dupla | **sim** (religa próximo/anterior, com o jogo pausado) | **vivo 21/12/2026** |

**Significado**

- `0x00A7FC60` devolve a cabeça `0x011BF5EC` (iniciada uma vez). `0x00A7FCB0(id)`
  anda nó a nó do PRIMEIRO timer criado até achar `[timer+0x48] == id` e salta
  para o `vfunc[2]` dele (o "stop", `0x00A7F310`). É uma busca linear: custa um
  salto de ponteiro por timer que o cliente já criou.
- A corrente guarda TODO `EvProcessTimer` (vtable rva `0xB172D4`) criado desde
  que o cliente abriu, com ids 1, 2, 3... em ordem, e não encolhe. **Não é a
  lista que o Zelador limpa** (`dono+0xC8`, tmr-06/07): o Zelador religa só a
  lista do quadro e deixa os mortos órfãos, ainda nesta corrente.
- Quem chama (amostra da pilha, 20/12/2026, conta01 na porta do LW): `0x0083C91E`
  (`[obj+0x35C]`), `0x00845F2B` (`[obj+0x30]`), `0x00841A5F`, `0x008497CD`. O
  padrão é sempre "o objeto guarda o id de um timer; ao ser desfeito, para o
  timer e zera o campo". 28 pontos de chamada no executável.

**Medido (20/12/2026, só leitura, `ReadProcessMemory`):** conta01, cliente aberto
há 67 h: 681.667 timers na corrente; conta02 (25 h) 98.449; conta08 (25 h,
APP) 25.534; Igni004 (44 h, parada) 8.407. Nos segundos em que a conta01 ficou
abaixo de 20 FPS com CPU acima de 60%, 66,5% das amostras do EIP da thread
principal caíram no laço `0x00A7FCD0-0x00A7FCE6` (2,9% nos segundos normais).
Detalhe: `docs/decisoes/fps-do-cliente.md`, seção de 20/12/2026.

##### No BlazesBot

`blazesbot/core/corrente_de_timers.py` lê e escreve. A cada conferência do
Zelador (5 min), tira da corrente os timers parados que já saíram da lista do
quadro. Confere antes os bytes da busca (`RVA_BUSCA` `0x67FCB0`) e do
construtor (`RVA_INSERCAO` `0x6804B8`). Os outros endereços da corrente:
construtor `0x00A80450`, fábrica `0x00A80A60`, destrutor do timer `0x00A80690`,
desligamento do nó `0x00A7F7B0`, `atexit` `0x00E83F80`. Sonda manual
(elevada): `python -m blazesbot.core.corrente_de_timers <pid> [--gravar]`.

*Decisões que dependem dele:* o lag da conta01 fora da cave e a correção
(`docs/decisoes/fps-do-cliente.md`, seções de 20/12/2026).

### Outros

<a id="out-01"></a>
#### out-01 · IMAGE_BASE = ImageBase

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | IMAGE_BASE | 0x00400000 | n/a (constante) | client.exe (modulo) | constante int | não | **vivo**: vivo; constante. Conferido: o inventario cita memory.py:40 (correto). Os modulos de patch NAO usam a constante, perguntam o modulo real ao Windows (_Win32.modulo). |
| FaustoBot | ImageBase | 0x00400000 | 0x00400000 | client.exe | constante uint32 | não | **vivo**: vivo (verificado 11/10/2026, client 24/09/2026 v2.75) |

**Significado**

- BlazesBot (`IMAGE_BASE`): Base de carga do client.exe; sem ASLR, fixa. Nao e lida da memoria: e somada a RVAs.
- FaustoBot (`ImageBase`): Base fixa do client.exe 32 bits (sem ASLR). Somada aos RVAs estaticos de GameOffsets. Tambem base do scan de codigo/RTTI.

##### No BlazesBot

**`IMAGE_BASE`**

1. `blazesbot/core/memory.py:40` `IMAGE_BASE` (definicao): IMAGE_BASE = 0x00400000.
2. `blazesbot/core/memory.py:51` `PLAYER_BASE` (intermediario): IMAGE_BASE + PLAYER_BASE_RVA.
3. `blazesbot/core/memory.py:542` `ADDR_TARGET_ID` (intermediario): IMAGE_BASE + 0x00D5CB80 (id do alvo).
4. `blazesbot/core/memory.py:350` `ADDR_ANGULO_DA_CAMERA` (intermediario): IMAGE_BASE + 0x00D6339C.
5. `blazesbot/core/memory.py:2222` `Memory.buff_count` (intermediario): resolve(IMAGE_BASE + ADDR_BUFF_COUNT_RVA, [OFF_BUFF_COUNT]).
6. `blazesbot/core/lista_de_entidades.py:25` `lista_de_entidades.GERENCIADOR` (intermediario): Repete 0x00400000 como literal (+0xD44BEC); NAO importa IMAGE_BASE.
7. `blazesbot/tools/find_base.py:55` `find_base (ferramenta)` (consumidor): STATIC_SCAN_START/END = IMAGE_BASE .. +0x01400000; linha 301 converte ponteiro achado em RVA.
8. `blazesbot/tools/achar_happy_do_pet.py:81` `achar_happy_do_pet (ferramenta)` (consumidor): FIM_DO_MODULO = IMAGE_BASE + 0x1000000, limite da varredura.
9. `main.py:284` `main.py diagnostico` (consumidor): Imprime IMAGE_BASE e IMAGE_BASE+0xD5CB80 para conferir RVA do Cheat Engine.
10. `blazesbot/core/patch_do_cliente.py:289` `_Win32.modulo (patch)` (consumidor): Devolve (base,tamanho) reais do modulo; usado por fps_do_cliente.py:220/241 e limpeza_de_timers.py:224/249 em vez da constante.

*Decisões que dependem dele:* E constante, nao leitura: nao falha nem vem nula. Se estivesse errada, PLAYER_BASE, ADDR_TARGET_ID, camera e buff_count apontariam para lixo e Memory.alive()/critical_ok() acusariam memoria ilegivel (bot trata como cliente caido).

##### No FaustoBot

**`ImageBase`**

1. `src/MFXBot.Core/Memory/GameOffsets.cs:9` `GameOffsets.ImageBase` (definicao): const long 0x00400000; base fixa do client.exe 32 bits.
2. `src/MFXBot.Core/Memory/GameOffsets.cs:14` `GameOffsets.PlayerPointer/TargetId/EntityManagerPointer/TeamPointer/SellListPointer/CameraPointer/MapCursorTextPointer` (intermediario): Cada RVA estatico e declarado como ImageBase + RVA (linhas 14, 88, 139, 151, 158, 162, 193); ImageBase e somado em tempo de compilacao.
3. `src/MFXBot.Core/Memory/PetFix.cs:85` `PetFix.CodeSection` (consumidor): const imageBase = GameOffsets.ImageBase; le o cabecalho PE em imageBase+0x3C (linha 86) e percorre as secoes (92-97) para achar .text (Characteristics & 0x20).
4. `src/MFXBot.Core/Memory/FrameLimit.cs:158` `FrameLimit.VTable` (consumidor): Varre de ImageBase ate code.End + 0x1000000 (nao ate ImageBase+0x2000000) procurando o ponteiro do metodo de limite de quadros; exige exatamente 1 achado em area >= code.End (159-161).
5. `src/MFXBot.Core/Memory/TimerCleanup.cs:150` `TimerCleanup.VTable` (consumidor): from = ImageBase, to = ImageBase + 0x2000000; varre o nome RTTI da classe do timer (linha 151) e o type descriptor para achar a vtable; exige name.Count == 1.
6. `src/MFXBot.Core/Memory/EntityListReset.cs:15` `EntityListReset (const Address)` (consumidor): Address = ImageBase + 0xC7C710; a Clear(pid) zera 0x48 bytes ali com WriteProcessMemory (unica escrita que usa ImageBase; nao e do item).
7. `src/MFXBot.Core/Memory/UiStateReader.cs:21` `UiStateReader (const UiPointer)` (consumidor): UiPointer = ImageBase + 0xEDB924; base do confirmBox/convite do time.
8. `src/MFXBot.Core/Memory/FrameLimit.cs:141` `FrameLimit.Locate` (consumidor): Chama PetFix.CodeSection; sem secao de codigo lanca InvalidOperationException('nao achei o codigo do client.exe') (142).
9. `src/MFXBot.Core/Memory/PetFix.cs:37` `PetFix (chamador de CodeSection)` (consumidor): if (CodeSection(process) is not { } code) ... outro chamador de CodeSection, que usa ImageBase.

*Decisões que dependem dele:* Se ImageBase estivesse errada (outra build/ASLR), todos os RVAs estaticos apontariam para lixo: PlayerPointer leria null e GameClient.InGame descartaria todos os clientes (nenhum 'em jogo'); PetFix/FrameLimit/TimerCleanup falhariam em achar .text/vtable e lancam ou devolvem null (FrameLimit lanca InvalidOperationException em 142/145/147). Valor e constante de compilacao, nao leitura; nao ha leitura que 'venha nula'.

<a id="out-02"></a>
#### out-02 · Win32.SRCCOPY

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | Win32.SRCCOPY | — | 0x00CC0020 | GDI | constante GDI | não | **não medido**: irrelevante para memoria do jogo |

**Significado**

- FaustoBot (`Win32.SRCCOPY`): Raster-op do BitBlt (nao e endereco do jogo).

##### No FaustoBot

**`Win32.SRCCOPY`**

1. `src/MFXBot.Core/Native/Win32.cs:33` `Win32.SRCCOPY` (definicao): const int SRCCOPY = 0x00CC0020
2. `src/MFXBot.Core/Vision/WindowCapture.cs:36` `WindowCapture (captura)` (consumidor): Win32.BitBlt(memDc,..., windowDc, part.X, part.Y, Win32.SRCCOPY); se falhar devolve null (38-39)

*Decisões que dependem dele:* Nenhuma decisao sobre memoria do jogo. BitBlt falhar: WindowCapture devolve null (captura de tela falha), com efeito sobre a Vision, nao sobre offsets.

<a id="out-03"></a>
#### out-03 · Enderecos 0x4xxxxx-0x5xxxxx em Bot/ e Caves/ (comentarios)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | Enderecos 0x4xxxxx-0x5xxxxx em Bot/ e Caves/ (comentarios) | — | varios | RaaskiBot.exe (NAO e client.exe) | referencia de comentario | não | **não medido**: documental (nao medido no client) |

**Significado**

- FaustoBot (`Enderecos 0x4xxxxx-0x5xxxxx em Bot/ e Caves/ (comentarios)`): Literais de RE do RaaskiBot em comentarios para espelhar a logica.

##### No FaustoBot

**`Enderecos 0x4xxxxx-0x5xxxxx em Bot/ e Caves/ (comentarios)`**

1. `src/MFXBot.Core/Bot/Navigator.cs:459` `comentario Navigator` (definicao): +0x524 do RaaskiBot, vigia 0x457565
2. `src/MFXBot.Core/Caves/CaveKit.cs:552` `comentario CaveKit` (definicao): contador +0x524, 0x484c81
3. `src/MFXBot.Core/Caves/PcpBot.cs:498` `comentario PcpBot` (definicao): doc de campo: bot +0x598, 0x457d89 (e linha 1343: +0x580, 0x458392-0x4583b3)
4. `src/MFXBot.Core/Caves/HollowBot.cs:44` `comentario HollowBot` (definicao): btnClearHollowStateClick 0x5B7794
5. `src/MFXBot.Core/Caves/BcBot.cs:1191` `comentario BcBot` (definicao): FUN_00499fa4 0x49a79b
6. `src/MFXBot.Core/Bot/BotManager.cs:27` `comentarios BotManager/HomeDelete` (definicao): vigia 0x457565-0x4578bd e 0x4588a0 (HomeDelete.cs:6: 0x455ebb-0x455f14)

*Decisões que dependem dele:* Sem consumidor real: nenhum e lido/escrito na memoria; so documentam a origem da logica copiada do RaaskiBot. Nota: busca por 'Vision/' nao achou literal de 6 digitos hex, como no inventario.

<a id="out-04"></a>
#### out-04 · Docs: outros globais e campos citados sem uso

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | Docs: outros globais e campos citados sem uso | 0x01145150, 0x01145254, 0x0105CC68, 0x0106F8A8 | ent+0x808, EvCameraGame+0xC8, +0x494/+0x630/+0x5F4, ... | client.exe e entidades | diversos (documento/comentario) | não | **não medido**: nao medido / sem uso (exceto +0x494/+0x630/+0x5F4, que so espelham campos ja lidos) |

**Significado**

- FaustoBot (`Docs: outros globais e campos citados sem uso`): Globais e campos citados em docs sem uso no bot (zerado no logout, arg de FUN_007675f0, descritores IsKindOf, matriz de visao, etc.).

##### No FaustoBot

**`Docs: outros globais e campos citados sem uso`**

1. `docs/engenharia-reversa.md:47` `docs: globais` (definicao): [0x01145150] zerado no logout (47); [0x01145254] arg de FUN_007675f0 (48); descritores 0x0105CC68/0x0106F8A8 (36); ent+0x808 (32); EvCameraGame+0xC8 (632); CPresent map (43)
2. `src/MFXBot.Core/Memory/GameOffsets.cs:42` `comentarios de GameOffsets` (definicao): +0x494 repete PlayerClass (42), +0x630 repete PlayerRegenPercent (51), +0x5F4 repete PlayerMoveSpeed (56); sao as unicas citacoes em codigo

*Decisões que dependem dele:* Sem consumidor real para os globais 0x01145150/0x01145254/0x0105CC68/0x0106F8A8, ent+0x808 e EvCameraGame+0xC8: so docs/engenharia-reversa.md. Divergencia: os enderecos NAO aparecem em GameOffsets.cs (inventario dizia 'comentarios de GameOffsets.cs'); la so aparecem +0x494/+0x630/+0x5F4.

<a id="out-05"></a>
#### out-05 · client_symbols.tsv (mapa de simbolos)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| FaustoBot | client_symbols.tsv (mapa de simbolos) | 0x0085d870, 0x00814490, 0x008196b0, 0x00709bb0, 0x008532c0, 0x00877f00, 0x00840310, 0x0083fa40, 0x007a2590 | ver docs/client_symbols.tsv | client.exe (codigo) | tabela de simbolos | não | **não medido**: documental (nao usado no codigo) |

**Significado**

- FaustoBot (`client_symbols.tsv (mapa de simbolos)`): 509 funcoes nomeadas por strings de log, usadas como apoio de RE.

##### No FaustoBot

**`client_symbols.tsv (mapa de simbolos)`**

1. `docs/client_symbols.tsv:376` `docs/client_symbols.tsv` (definicao): ex.: 376 CCamera::Init 0x0085d870; 201 Event_TargetCreature; 205 Event_CreatureLeaveScene; 74 GetAreaUser; 362 _WalkToThePosInSelfScene; 402 UserMoveTo; 327 Ride; 325 UnRide; 177 Event_LoginFail (arquivo com 510 linhas)
2. `docs/engenharia-reversa.md:92` `docs/engenharia-reversa.md` (intermediario): diz que o tsv fica na pasta de rascunho; o arquivo hoje esta em docs/ (texto desatualizado)

*Decisões que dependem dele:* Sem consumidor real: nenhum codigo em src, docs ou tools le o tsv nem chama esses enderecos. Nao influencia decisao do bot.

<a id="out-06"></a>
#### out-06 · STATIC_SCAN_END (tools/find_base.py)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | STATIC_SCAN_END (tools/find_base.py) | 0x01800000 | — | client.exe (estáticos) | limite | não | **vivo**: vivo, ferramenta |

**Significado**

- BlazesBot (`STATIC_SCAN_END (tools/find_base.py)`): Varredura de estáticos termina em base+0x01400000.

##### No BlazesBot

**`STATIC_SCAN_END (tools/find_base.py)`**

1. `blazesbot/tools/find_base.py:55` `STATIC_SCAN_START / STATIC_SCAN_END` (definicao): IMAGE_BASE (0x00400000, memory.py:40) ate IMAGE_BASE+0x01400000 = 0x01800000 (linha 56)
2. `blazesbot/tools/find_base.py:206` `_iter_static_chunks` (leitor): le blocos de CHUNK (1 MB) ate o limite com pm.read_bytes; erro de leitura pula o bloco
3. `blazesbot/tools/find_base.py:216` `find_pointers_to` (intermediario): procura pack('<I',obj) alinhado a 4 em cada bloco; limite 40
4. `blazesbot/tools/find_base.py:292` `run` (consumidor): para cada candidato imprime ponteiro e RVA (ponteiro-IMAGE_BASE, 301)
5. `main.py:448` `run_find_base` (consumidor): main.py --find-base (chamado em main.py:821); lancado por 7-DESCOBRIR-MEMORIA.bat:31

*Decisões que dependem dele:* Ferramenta de descoberta, so imprime RVAs; nao grava config. Se nao achar ponteiro, run informa que nenhum candidato foi achado (nao altera o bot). Faixa curta demais deixaria de achar estaticos.

<a id="out-07"></a>
#### out-07 · core/lugares.py (sem ponteiro de memória)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | core/lugares.py (sem ponteiro de memória) | — | — | catálogo de nomes | n/a | não | **vivo**: vivo |

**Significado**

- BlazesBot (`core/lugares.py (sem ponteiro de memória)`): Só catálogo e validação do texto lido; cita a cadeia antiga [0x7F8,0xF4]+0x44C no docstring.

##### No BlazesBot

**`core/lugares.py (sem ponteiro de memória)`**

1. `blazesbot/core/lugares.py:25` `docstring de lugares` (definicao): cita a cadeia antiga resolve(PLAYER_BASE,[0x7F8,0xF4])+0x44C (linhas 25-26); nenhum codigo usa mais
2. `blazesbot/core/lugares.py:265` `melhor_candidato` (intermediario): escolhe a melhor leitura por qualidade de reconhecimento (catalogo, cauda, formato)
3. `blazesbot/core/memory.py:1299` `Memory.location_candidates` (leitor): produz os pares (origem, texto bruto) da memoria
4. `blazesbot/core/memory.py:1393` `Memory.location` (consumidor): devolve o nome (melhor_candidato em 1401-1403)
5. `blazesbot/core/memory.py:1358` `Memory.location_detail` (consumidor): usa melhor_candidato (1366, 1387) para o diagnostico
6. `blazesbot/bot/bc/routine.py:2212` `BC routine / amostragem` (consumidor): local = ctx.memory.location(); tambem 1328, 1662, 1931 e amostragem_de_cliques.py:758/774

*Decisões que dependem dele:* Nenhum ponteiro: so valida o texto. Se nenhuma leitura for reconhecivel, location() devolve None e quem chama trata como 'nao sei' (nao age as cegas).

<a id="out-08"></a>
#### out-08 · SeletorDeEndereco (+0x60)

| bot | nome | endereço | offset | objeto | tipo | escrita | estado |
|---|---|---|---|---|---|---|---|
| BlazesBot | SeletorDeEndereco (+0x60) | — | +0x60 | core/rebase.py | constante | não | **vivo**: vivo; os estáticos andaram +0x60 na atualização |

**Significado**

- BlazesBot (`SeletorDeEndereco (+0x60)`): DESLOCAMENTO_6139_PARA_6400 = 0x60; escolhe entre atual e candidato.

##### No BlazesBot

**`SeletorDeEndereco (+0x60)`**

1. `blazesbot/core/rebase.py:91` `DESLOCAMENTO_6139_PARA_6400` (definicao): 0x60; candidato_rebaseado (95-96) soma ao endereco
2. `blazesbot/core/rebase.py:153` `SeletorDeEndereco.escolher` (intermediario): le atual e candidato(+0x60) com ler/plausivel; so troca se candidato plausivel e atual nao; empate mantem atual; inconclusivo nao guarda
3. `blazesbot/core/memory.py:2214` `Memory.team_size` (consumidor): rotulo 'team_size' (ADDR_TEAM_SIZE 0x0106D328, linha 390; cadeia OFF_TEAM_SIZE) e plausivel 0..5 (2090)
4. `blazesbot/core/memory.py:2326` `Memory.modal_open` (consumidor): rotulo 'modal' (ADDR_MODAL 0x012CE35C, linha 166); plausivel 0 ou 1 (2332); retorna read_int(base)==1
5. `blazesbot/core/memory.py:2257` `Memory.surroundings_first` (consumidor): rotulo 'surroundings' (ADDR_SURROUNDINGS 0x012CE2DC, linha 465); plausivel dict; texto do 1o resultado
6. `blazesbot/bot/login.py:782` `login/watchdog e outros` (consumidor): modal_open() decide a persistencia de aviso de queda; tambem login_avisos.py:419, context.py:422, team.py:550, aceitador_de_convite.py:185
7. `blazesbot/bot/navegacao.py:1826` `navegacao / ui_do_jogo` (consumidor): surroundings_first() confere o 1o resultado antes de clicar; tambem ui_do_jogo.py:1101; team_size() em team.py:301

*Decisões que dependem dele:* O seletor decide, uma vez por rotulo, se vale o endereco herdado ou o +0x60. Se nenhum dos dois responder, devolve o atual sem guardar e tenta de novo depois; modal_open() entao pode dar False sempre (ADDR_MODAL documentado como errado) e o login so conta o aviso por persistencia (MODAL_CONFIRM_SECONDS).

## 5. ClientGate: assinaturas, bloco injetado e endereços medidos (13/11/2026)

O ClientGate (`blazesbot/core/client_gate*.py`) não usa endereço fixo: tudo sai
de ASSINATURAS de bytes procuradas na imagem do `client.exe`
(`client_gate_patterns.resolver`). Uma assinatura só vale com exatamente um
achado, e o endereço resolvido tem de cair dentro da imagem. Os valores abaixo
foram medidos ao vivo pela sonda `gate` em 13/11/2026 (pid 44028, conta
conta10) e são iguais em todos os clientes desta versão. Mesma origem no
FaustoBot: `v2/src/MFXBot.Core/Memory/ClientGate.cs`.

### 5.1 O que cada assinatura resolve

| nome | como sai da assinatura | valor medido | estado | uso |
|---|---|---|---|---|
| gatilho (`_trigger`) | início de `TRIGGER_PATTERN` (`mov eax,[contador]; add eax,1; ...; and eax,0x80000007`) | 0x00B2822F | vivo | os 5 bytes viram `jmp bloco`; roda 1x por quadro na thread do jogo |
| contador de quadros do gatilho | operando da instrução original (`original[1:5]`) | lido do cliente | vivo | prova de que o jogo rodou um quadro: libera bloco no `remove`, libera o slot depois de um pedido cancelado |
| `game_client_getter` | `m1+0x1E+rel32@m1+0x1A` de `GAME_CLIENT_PATTERN`; tem de ser `A1 xx xx xx xx C3` | 0x00758700 | vivo | função sem argumentos que devolve o gameClient (teste de concorrência da sonda) |
| `game_client_global` | `u32@getter+1` | 0x01144BE8 | vivo | `[global]` = objeto gameClient; `this` do sendGhttp e do despachante |
| `ev_interactive` | `u32@m1+0xD` | 0x0106EE40 | vivo | objeto do evento "interagir com NPC/objeto" |
| `event_dispatcher` | `m1+0x25+rel32@m1+0x21` | 0x0074C100 | vivo | `despachante = event_dispatcher(gameClient)` |
| `send_event` | `m1+0x2C+rel32@m1+0x28` | 0x00A71B80 | vivo | `sendEvent(this, 0, evento, tipo, argumento)`: interact (tipo 0x64) e convite de time (tipo 0x73) |
| `send_ghttp` | `m2+0x15+rel32@m2+0x11` de `SEND_HTTP_PATTERN` | 0x0074C170 | vivo | `sendGhttp(gameClient, texto)`: comandos `Nome:valor?args` |
| `world_systems` | `u32@ws+0xE` de `WORLD_SYSTEMS_PATTERN` | 0x13C (offset) | vivo | `[[gameClient_global+4]+4+0x13C]` = lista de sistemas do mundo; o de nome "team" (`std::string` em `sistema+0xF8`) recebe o convite |
| `ev_team_invite` | objeto referenciado junto do texto `c2s_team_invite_by_name` (`push texto; mov ecx, obj`) | 0x0106D4D0 | vivo | evento do convite de time por nome |
| `lua_load_buffer` | `m3+0xD+rel32@m3+9` de `LUA_LOAD_BUFFER_PATTERN` | 0x00BBBC90 | vivo | `luaL_loadbuffer(L, texto, tamanho, nome)` (cdecl) |
| `lua_pcall` | `m4+0xA+rel32@m4+6` de `LUA_PCALL_PATTERN` | 0x00BBAB60 | vivo | `lua_pcall(L, 0, 0, 0)` (cdecl) |
| `ui_script` | `u32@m5+1` de `UI_SCRIPT_PATTERN` | 0x012CE33C | vivo | `L = [[[ui_script]+0x18]+0x94]`; pronto quando `[L+8] > 0` (topo da pilha) |
| `local_user` | getter em `m6+0xF+rel32@m6+0xB` de `LOCAL_USER_PATTERN` (`A1 ... C3`); vale `u32@getter+1` | 0x0114514C | vivo | o stub lê `[local_user]`: 0 = personagem fora do jogo, e o Lua não roda |

**Aceite do convite de time pelo jogo (26/11/2026, conta14/2/3).** Porte do
`ResolveTeam`/`TeamAccept` do FaustoBot v2; uso em
`client_gate_commands.aceitar_convite_de_time` e no `InviteAcceptor`.

| nome | como sai da assinatura | valor medido | estado | uso |
|---|---|---|---|---|
| `team_agree` | início do `TEAM_AGREE_PATTERN` cujo `u32@+0x2B` é o objeto do texto `c2s_team_agree_invite` | 0x008818A0 | vivo | thiscall `(sistema "team"+0x128, a, b)`: aceita o convite (a, b) |
| `team_pending` | `u32@+0xC` do mesmo achado | 0x011709D4 | vivo | std::map dos convites pendentes: `[+4]` cabeça, `[+8]` tamanho; chave (a, b) em `nó+0x10` |
| `0x011709DC` (`team_pending+8`) | o tamanho do mapa acima | 1 com convite esperando (no "!" ou na caixa), 0 sem | vivo | é a "flag de convite pendente" do FaustoBot (`InvitePendingFlag`, RVA 0xD709DC): não é flag, é a contagem |
| `remind_list_off` | `u32@+2` do `REMIND_LIST_PATTERN` menos 8 | 0x120 | vivo | `sistema "misc"+0x120` = lista de lembretes (o "!"); nó: `+8` objeto (vtable do lembrete de time), `+0x14` dados, `+0x18` tipo (2 = convite de time) |
| `vt_team_client` / `vt_team_remind` | vtable pelo RTTI (`.?AVCSsjxTeamClient@@` / `CStorageCallBack<...OnRemindTeamByInvite...>`) | 0x00EC0A34 / 0x00EC0894 | vivo | conferência do cliente do time em `team+0x128` e do lembrete |
| `remind_erase`, `ui_root`, `fire_event`, `remind_event` | `REMIND_ERASE_PATTERN` e `REMIND_FIRE_PATTERN` | resolvidos (não zero) | vivo | apagar o lembrete e avisar a interface: sem isso o "!" fica na tela depois do aceite |
| caixa de confirmação aberta | fixo, RVA 0xECE3BC (FaustoBot `ConfirmBoxFlag`) | 0 com o "!", 1 com a caixa do convite aberta | vivo | `aceitador_de_convite.CAIXA_ABERTA_RVA`: com caixa aberta o aceite NÃO vai pela memória (ela forma o time mas não fecha a caixa) |

Medido: 3 aceites na conta16 (`uiTeamHaveTeam` false → true, pendente 1 → 0,
chat "You joined [Igni002] team."); com a limpeza, `uiUserGetRemindCount()` 1 → 0
e o "!" escondido. Com a caixa aberta (convite que chega direto em caixa, ou
depois de abrir o "!") o lembrete JÁ saiu da lista e só a chave pendente sobra.

`local_user` é o mesmo global do jogador já catalogado (`PLAYER_BASE`). Até
13/11/2026 o gate lia 4 bytes do MEIO do getter e guardava 0x14514CA1 (lixo);
como nada usava o campo, o defeito não aparecia.

### 5.2 O bloco injetado (0x1000 bytes, RWX, alocado no jogo)

Layout igual ao do FaustoBot: os dois programas reconhecem o bloco pelo
marcador e o reusam. Offsets a partir da base do bloco.

| offset | campo | conteúdo |
|---|---|---|
| 0x000 | código (stub) | 253 bytes; tem de caber em 0x100 (`client_gate_stub.build_code`) |
| 0x100 | marcador | `MFXGat2` (`MFXGate` = formato antigo, é trocado) |
| 0x108 | original | os 5 bytes do gatilho que o `jmp` cobriu (`A1 <contador>`) |
| 0x110 | func | função a chamar; escrito por ÚLTIMO; 0 = slot livre |
| 0x114 | this | vai em ECX |
| 0x118 | result | EAX da chamada (no modo Lua: status do Lua, -1 = fora do jogo) |
| 0x11C | argc | até 8 |
| 0x130 | status | 2 = pedido, 1 = executado |
| 0x134 | pcall | modo Lua: endereço do `lua_pcall` |
| 0x138 | mode | 0 = chamada normal, 1 = Lua |
| 0x140..0x150 | L, texto, tamanho, nome do chunk, local_user | parâmetros do modo Lua |
| 0x160 | args | 8 x u32 |
| 0x180 | scratch | 0x190 = nome do convite de time (latin-1, até 0x20 + NUL) |
| 0x1F0 | nome do chunk | `=MFX\0` |
| 0x200 | texto | comando GHTTP (até 100) ou chunk Lua (até 3071) + NUL |
| 0xE00 | erro do Lua | até 255 + NUL |
| 0xFF0 | órfão | SÓ nosso: endereço do bloco antigo ainda por liberar (0 = nenhum) |

*Decisões que dependem dele:* o gate só reusa um bloco cujo código confere byte
a byte com o stub atual; bloco diferente é substituído, e o antigo é liberado
com `VirtualFreeEx` depois da primeira chamada pelo novo. Conferência ao vivo:
sonda `gate --blocos` (blocos por cliente, órfãos, ramo Lua).

### 5.3 Outro desvio no mesmo cliente

`coleta_de_pets.GANCHO_DO_QUADRO = 0x00B35DC0` é outro sítio, com caverna
própria (64 KB). Os dois desvios são independentes; a região RWX privada a mais
que a sonda conta em cada cliente é essa caverna.

## 6. Gerenciador de chat: listas de linhas (15/11/2026)

Uso: `core/reciclagem_do_chat.py` (o vazamento por pedido de entrada recusado).
Achado por engenharia reversa estática e conferido ao vivo na conta02.

| endereço / campo | significado |
|---|---|
| `[0x01148294]` | `clt`, o cliente de chat do sistema (singleton) |
| `clt + 0x144` | `mgr`, o gerenciador de chat |
| `[mgr + 0x20]` | listbox PADRÃO: recebe toda linha; ninguém a consome |
| `[mgr + 0x2C] .. [mgr + 0x30]` | vetor de páginas, passo 0x28: id em +0, set de filtro em +4, listbox em +0xC, canal em +0x24 |
| listbox `C + 0` | flag "descartar" da mensagem em curso |
| `C + 8` | vtable de `SLine` (0x00EB7700): a conferência de versão |
| `C + 0x38` / `C + 0x3C` | L1: cabeça e tamanho da lista de linhas |
| `C + 0x44` / `C + 0x48` | L2: pool de linhas reaproveitáveis |
| `C + 0x4C` | byte "sujo": ligado, a próxima linha recicla a L1 para a L2 e libera os SItem; o jogo o apaga |

## 7. Texto das mensagens de sistema: o vazamento (13/12/2026)

Base 0x400000. Uso: `core/vazamento_do_chat.py`. Medido ao vivo.

| endereço | o que é |
|---|---|
| `0x007CA060` | tratador de `s2c_system_chat` (cria o valor com o texto) |
| `0x00EB4078` | vtable de `aide::CValueImp<std::string>` (objeto de 0x20: texto em +4, buffer em +8, capacidade em +0x1C) |
| `0x0077B55A`, `0x0077B5CE` | os dois `call free` que soltavam o objeto sem o buffer (trocados) |
| `0x00AD9971` | `free` do jogo (CRT; heap em `[0x012BD6D4]`, serializado) |
| `0x00E86FD4` | folga do `.text` onde fica o trecho do conserto (36 bytes) |
| `ui::EvUiRichText::SItem + 0x10` | o `std::string` da linha do chat (dono legítimo) |

## 8. Laço de quadro e desenho das entidades (15/12/2026, medido na conta01)

Base `0x400000`. Só os dois marcados "testado" foram escritos; nada está no bot.

| Endereço | O que é | Visto como |
|---|---|---|
| `0xB28160`-`0xB28285` | laço de quadro: mensagens, desenho quando vence, `Sleep` | desmontagem |
| `0xB2824B` | o imm8 do `Sleep(1)` depois do quadro (bytes `6A 01` em `0xB2824A`) | testado: 0 dá ~+18% de FPS na porta da BC, CPU a 98% |
| `0xE87284` | IAT de `KERNEL32!Sleep`; `0x9F2870` é o invólucro | pefile |
| `0x817CB0` | laço que mostra/esconde os personagens por quadro | desmontagem |
| `0x115CB88` | F12 preso (ver int-13): ligado, o laço pula os outros jogadores | lido = 1 |
| `0x115CC24` | limite de personagens na tela em uso (`uiVideoSetScreenUserCount`) | lido = 60; não lido com F12 ligado |
| `0x103D274` / `0x103D278` | mínimo e máximo desse limite | lidos = 50 / 60 |
| `0x11636C8` | quantos personagens o laço mostrou no quadro | lido = 0 com F12 |
| `0x1038FBC` | 0 = o laço não desenha entidade nenhuma | testado: +1 a +3 FPS |
| `[0x400000+0xD44BEC]+0x160` / `+0x164` | lista circular de entidades e a contagem (nó: +0 próximo, +4 anterior, +8 id, +0xC entidade) | testado: cortar a lista derruba o cliente. Jogador: vtable `0xE8C0D4`; NPC/mob/pet: `0xE9FE44`; dono do pet em `+0xFAC` |

## `d3d8.dll` do Windows: o aviso que fecha o jogo (19/12/2026)

Versão 10.0.26100.9278 (32 bits). Uso: `core/queda_ao_acordar_a_tela.py`.

| Endereço | O que é | Visto como |
|---|---|---|
| `d3d8+0x128B0` | rotina que recebe o aviso de trim do Windows | desmontagem e 3 dumps |
| `d3d8+0x128F1` | os 10 bytes trocados (a chamada sem conferência) | testado em processo de 32 bits |
| `dispositivo+0x8BC` | função do driver que a rotina chama | 0 nos 3 dumps (NVIDIA) |
| `dispositivo+0x684` | identificador do dispositivo no driver, 1º argumento | desmontagem |
| `client.exe+0x734530` | reinicia a placa de vídeo (`Reset`) | desmontagem |
| `client.exe+0x735DC0` | desenha um quadro; devolve erro se o `Reset` falhar | desmontagem |
| `client.exe+0x72E320` | o `jge` trocado por `jmp`: erro de desenho não fecha mais a janela | testado: 11 de 11 vivas |
| `[client.exe+0xEBEA70]` | objeto do jogo, vtable `client.exe+0xB258FC` (confere a versão) | lido em 13 de 13 processos |
| `objeto+0x2B070` | o `IDirect3DDevice8`; uso: `core/captura_pelo_jogo.py` | testado: foto igual ao BitBlt em 11 de 11 |
| `objeto+0x2B02C` | `D3DPRESENT_PARAMETERS`: 1024, 768, formato 0x16, 1 backbuffer, descarte, em janela | lido em 13 de 13 |
