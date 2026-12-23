# Frente MUNDO: objetos do mundo e do jogador (client.exe ver.6403)

Data da leitura ao vivo: 21/12/2026. Leitura SOMENTE com ReadProcessMemory, processo elevado, saida em arquivo,
sem escrever, sem suspender thread. PIDs lidos: 2424, 6744, 13788, 26240, 38048, 40636, 43716, 53688, 57436, 60968, 61184.
Scripts: `scripts/mundo_hierarquia.py`, `mundo_vt.py`, `mundo_f.py`, `mundo_str.py`, `mundo_vivo.py`, `mundo_ents.py`,
`mundo_efeitos.py`, `mundo_efeitos_ents.py`, `mundo_skills.py`, `mundo_acao.py`, `mundo_caction.py`, `mundo_lote.py`.

Legenda: [OBS] = desmontagem ou bytes vistos por mim. [INF] = deduzido.

## 1. Hierarquia de classes (RTTI, herdado via ClassHierarchyDescriptor) [OBS]

    EvObject (ev_base)
     +- CGameObject            vt 0xE8BCB0 (12 virtuais)
         +- CGameCreature      vt 0xE8B2E4 (101 virtuais)
         |    +- CGameUser     vt 0xE8C0D4 (103)   <- jogador (local e remotos)
         |    +- CGameNpc      vt 0xE9FE44 (110)   <- mob, NPC, pet, fada, boss
         +- CGameSystem -> CGameSystemImp -> CGameSystem{Pet,Task,TeamShared,...}, CGS*Clt (cliente)
         +- CGSScene (vt 0xEAB1E4)  <- cena; jogador+0x7F8 aponta para ele
         +- CGameWorld (vt 0xE8CFA4)
    Presentacao (desenho, separada da logica): CPresentCreature/CPresentUser/CPresentNpc (BlsObjActor...)
    IA do servidor/cliente: CFsm -> CAIObject -> CAIMonster/CAICombatantPet/CAINonCombatantPet/CAICommonNpc...
    Acoes: CAction (vt 0xE8A180) -> CActionSit/PrePose/Range/Melee/MoveTo/... ; fila em CObjectAction (vt 0xE8A7D0)

Campos dentro da entidade (CGameCreature) com leitura confirmada por desmontagem de virtuais:
- +0x7F8 ponteiro CGSScene; +0x83C CCreatureEquipments; **+0x840 CSkillContainer**; +0x854 byte "em batalha"
  (vt[34] seta 1, vt[35] seta 0, vt[41] devolve false se 1); +0x85C relogio acumulado (vt[14] soma o delta de tick);
  +0x8B0 montaria; +0x8C0 CObjectAction; +0xEF6 byte "tipo" (NPC: 2 = mob/NPC, 3 = pet/fada com dono);
  +0xF58 id do alvo/dono secundario (vt[80] grava, vt[81] resolve e testa +0xE30 do alvo);
  +0xF9C byte (vt[43] getter; 1 nos pets/fadas); +0x107A byte (vt[45]; 1 nos pets/fadas); +0x104D byte (vt[93]).

## 2. Gerenciador de entidades e lista [OBS + conferido ao vivo]

[0x1144BEC] = gerente; gerente+0x160 = cabeca da lista circular, +0x164 = contagem. No: +0 prox, +8 id, +0xC entidade.
Ao vivo (pid 2424, area cheia): count 51 e 51 nos validos; pid 40636: count 17, 17 nos. Ja documentado como ent-05..ent-08
e implementado em `core/lista_de_entidades.py`. Nada novo no gerente em si.

Campos de entidade ja conhecidos e reconfirmados na leitura ao vivo: vtable 0xE8C0D4/0xE9FE44, id +8, nome +0xBC,
nivel +0x3C4 (byte e ushort batem), hp +0x3B8, maximo +0xDC, x/y float +0x810/+0x814. Mob de HP em porcentagem
(max 100); jogador remoto e visto como 100/100 tambem (so o local tem HP real: 207/207, 6495/5218).

## 3. CSkillContainer em entidade+0x840 (NOVO para o bot)

`[entidade+0x840]` aponta para um objeto de vtable **0xE957DC = CSkillContainer**. Existe em TODA CGameCreature
(jogador local, jogador remoto e NPC), confirmado ao vivo na lista inteira de uma area (pid 60968, 12 entidades,
todas com vt840=CSkillContainer). [OBS]

### 3.1 Efeitos ativos (buffs/debuffs)
Layout [OBS ao vivo]:
- `+0x1CC` container tipo hash_map do MSVC: `+0x1CC` prox, `+0x1D0` **cabeca da lista**, `+0x1D4` **quantidade**.
- No da lista: +0 prox, +8 chave, +0xC ponteiro do objeto de efeito.
- Objeto de efeito: `ushort +0x00` = id do efeito; `+0x2C` ponteiro para a linha da tabela de classe do efeito
  (`byte [linha+0x9A5]` = 0 quando o efeito aparece na lista da UI; o Lua `uiGetMyInfo("EffectList")` filtra assim,
  lido na desmontagem de 0x925227..0x9252B5, onde ha o teste `cmp byte [eax+0x9a5], bl`). [OBS]
Validado: pid 2424 (montado, +0x8B0 nao zero) lista `[2001]` e `2001` e o id MONTADO documentado em LUA-DO-CLIENTE.
pid 60968 jogador local `[714, 12510, 17, 1224, 15, 1215, 12318, 10212, 222, 2001]`; o mesmo conjunto aparece lendo a
entidade dele pela lista do gerente (n=10). pid 40636/13788/53688/61184 listas coerentes (17, 1224, 1215, 3060, 15 sao
buffs de pet/fada comuns). Em NPC: ent 0 de 60968 (mob) `[1225, 2060, 120, 1216, 12315, 10182]` = debuffs/buffs do mob.
Caminho de ponteiro a partir de estatico: `[0x114514C]` -> +0x840 -> +0x1D0 (cabeca) / +0x1D4 (qtd); para outra entidade:
`[0x1144BEC]+0x160` -> nos -> `[no+0xC]` -> +0x840 ...
Em aberto: tempo restante de cada efeito (campos +0x3C..+0x5C do objeto; 0x0098967F=9999999 aparece como "sem prazo" no
id 714 de pid 60968, mas o resto nao foi decodificado).

### 3.2 Recarga de skill e recarga global [OBS]
- `+0x154` container hash_map de skills do jogador: `+0x15C`(base+8) cabeca da lista, `+0x160`(base+0xC) quantidade
  (25 skills no pid 40636). Mesmo layout de no (+8 chave, +0xC valor).
- Objeto de skill: `ushort +0x12` = id da skill (igual a chave); `byte +0x10` = **em recarga**; `dword +0x18` = tick final
  (GetTickCount, ms, wrap 32 bits).
- Recarga global: `+0x23C` = tick final, `+0x240` = duracao em ms (1000 em todos os clientes).
- Desmontagem de 0x9BA190 (a funcao Lua `uiSkill_GetMySkillMaskValue`, registrada em 0x9BE56B->0xED7BF4): le o container,
  chama GetTickCount (0x9F26F0 = `jmp [0xE874C4]`), se `byte [skill+0x10] != 0` devolve (fim-agora)/total e zera o flag ao
  expirar; se zero, usa so a global `[mgr+0x23C] - agora` dividido por `[mgr+0x240]`. Isso e exatamente o que li.
Validacao ao vivo (pid 40636): skill 212 com flag=1 e `fim - agora = 20541 ms`. docs/LUA-DO-CLIENTE.md anota a 212 com
recarga propria de ~43 s caindo ~0,023/s: 20,5 s restantes e coerente com um uso a ~22 s antes. `gcd_fim - agora` foi
43 ms, 109 ms e 512 ms nas amostras, sempre menor que 1000. Skill 215 tinha `fim` no futuro com flag 0: indice de que
o flag so liga quando a recarga e propria; trate `flag=0` como "sem recarga propria" e confira ao vivo antes de decidir. [INF]
Para pet de combate o Lua tem `uiSkill_GetCurrentCombatPetSkillMaskValue` (nao lido por mim).

## 4. Morto / vivo [OBS]
- `byte +0xE30` = **morto**; `+0xE34` e `+0xE38` = relogio da morte (segundos Unix; ver abaixo); `byte +0xE40` = flag do
  tipo de morte. Vistos em mobs mortos do pid 40636/13788: "Ya Li's Follower" hp=0/100 morto=1 E34=E38=1797824312,
  EB4=0 (esse valor do relogio global 0x117B2C8 era 1797824312 no mesmo instante: o relogio e segundos Unix).
- vt[24] (0x44B3A0) e o "ao morrer": poe E30=1, E34=E38=[0x117B2C8], soma `[ent+0xEB4]` em E38, e chama o virtual +0x7C.
  vt[26] (0x4457C0): "morto e o tempo do cadaver ja passou" = E30 && [0x74C260]() >= E38. vt[25] (0x4457E0) limpa tudo
  (reviver: E30=E34=E38=E3C=E40=0).
- O jogador local vivo tinha E30=0 (11 clientes). A vida chega a 0 junto com E30=1 no mob; nao observei jogador morto ao vivo.
- Relacao com o bot: `MorteDoAlvo` (hp<=0) ja cobre mob; E30 e uma segunda fonte, sem ganho de latencia comprovado.
- Lua tem `uiUserIsDead()` (medido) para o jogador local.

## 5. Acao atual (fila CObjectAction) [OBS]
`[jogador+0x8C0]` = CObjectAction (vt 0xE8A7D0). `[+8]` = ponteiro da acao em curso (0 = nenhuma). Cada CAction tem `byte +8`
= tipo, fixado no virtual vt[1]. Tabela extraida da desmontagem (`mundo_caction.py`):

| tipo | classe | tipo | classe |
|---|---|---|---|
| 1 | CActionPractice | 0xB | CActionBeatenDown |
| 2 | **CActionSit** | 0xC | CActionThrow |
| 3 | CActionPlayPose | 0xD | CActionBorn |
| 4 | CActionPrePose (visto) | 0xE | CActionBusMoveTo |
| 6 | CActionClear | 0x10 | CActionPassive |
| 7 | CActionMoveTo | 0x11 | CActionFishing |
| 8 | CActionSetPos | 9 | CActionMelee (visto ao vivo) |
| 0xA | CActionRange (visto ao vivo) | | |

(CActionSit/Melee/Range/PrePose/Clear confirmados ao vivo pela amostra de 60 leituras a 100 ms em 8 clientes.)
`byte [[[jog+0x8C0]+8]+8] == 2` ja e o "sentado" documentado como jog-16b no PONTEIROS.md; a desmontagem agora da o
significado completo da tabela. Em combate de pet/skill vi PrePose(4) -> Range(0xA) em sequencia; sentado
vem sozinho e sai com Clear(6). Ver "oportunidades": detectar canalizacao (PrePose com duracao `+0x14` = 0x1770 = 6000 ms)
ainda e [INF].

## 6. NPC: dono, tipo [OBS]
`+0xFAC` dono (id do jogador), ja conhecido (OFF_DONO_DO_PET). Novo: `byte +0xEF6` = 2 mob/NPC, 3 pet/fada (vt[44]/[51]
fazem `switch(byte [+0xEF6]-4)`; vt[20..21] testam `==4`). `byte +0xF9C` e `byte +0x107A` valem 1 nos NPCs com dono
(pet/fada) e 0 nos demais, em 5 entidades de 2 clientes. `+0xF2C` aponta para a linha da tabela de NPC (primeiro dword =
vtable 0xE8D874 de CGameResTable..., segundo dword = TableId do NPC: 0x409, 0x417, 0xA8D, 0x167, 0x22B3, 0x1446).
[INF] que esse segundo dword e o TableId do NPC (bate com `uiNpcGetDataByObjectId`, que devolve o TableId); falta cruzar com
uma tabela do data.evp para fechar.

## 7. Ja conhecido e conferido (nenhum achado novo)
PLAYER_BASE 0x114514C, nome +0xBC, hp/max/nivel/gold/x/y/classe/batalha/sentado(+0x290 = 100 em pe, 200 sentado: li
100 e 200 em 11 clientes, 3 deles sentados) /montaria +0x8B0 (nao zero so no pid 2424, montado)/acao +0xED0 (1 andando).
Contador de buffs `ADDR_BUFF_COUNT_RVA` (jog-33/34) esta marcado como "sem uso" no bot; o contador real e `[jogador+0x840]+0x1D4`.

## 8. Em aberto
- tempo restante dos efeitos (+0x3C..+0x5C do objeto de efeito) e duracao total de skill (funcao 0x5D89B0 le a linha da tabela);
- jogador morto ao vivo (E30 do local) e item no slot (bolsa): nao li; o Lua cobre (`uiItemGetBagItemInfoByObjectId` tem `NextUseTick`);
- confirmar que o flag +0x10 e a recarga propria com uma skill de recarga longa conhecida usada no instante da leitura.

## 9. Ghidra (nao rodei)
0x9BA190 (mask da skill, para fechar a formula fracao e o ramo de item), 0x5D89B0 (duracao total da skill por tabela),
0x5D48C0 / 0x5D3480 (busca no hash_map das skills por id; chave embaralhada `id ^ 0xDEADBEEF` + Lehmer), 0x9F26F0.
