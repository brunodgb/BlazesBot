# prova_skill_buff — itens 3 e 4 da SINTESE (skill pronta, buffs)

Método: leitura apenas (ReadProcessMemory, elevado), `scripts/skill_buff.py` (modos `survey` e `sample`; relógio `winmm.timeGetTime` do próprio PC). 15 clientes com mundo; 7 amostrados por 30 s a 5 Hz (150 amostras cada). Análise: `scripts/skill_buff_analise.py`.

## Layout OBSERVADO (confirmado em 15 clientes)

- `jog=[0x0114514C]`; `cont=[jog+0x840]`; `[cont]==0xE957DC` em todos.
- Skills: `[cont+0x15C]` = sentinela da lista circular, `[cont+0x160]` = quantidade (bateu com os nós percorridos em 15/15). Nó: `+0` next, `+8` chave (== id da skill, em todos), `+0xC` ponteiro do objeto skill. Objeto: byte `+0x10` flag, ushort `+0x12` id, dword `+0x18` fim (timeGetTime). Global: `[cont+0x23C]` fim, `[cont+0x240]` duração (1000 ms fixo nos clientes com skills ativas; 0 nos de 12 skills/sem uso).
- Buffs: `[cont+0x1D0]` sentinela, `[cont+0x1D4]` quantidade (bateu 15/15). Nó: `+0` next, **`+8` = PONTEIRO do objeto efeito** (não chave); `+0xC` é o bloco de contagem do smart pointer (lixo se lido como objeto). Objeto efeito: ushort `+0` = id do efeito, `+0x2C` = ponteiro de classe, byte `[classe+0x9A5]` = oculto. Correção à SINTESE, que dizia "`+8` chave, `+0xC` objeto".
- Filtro de oculto CONFIRMADO: efeito 12510 (Enlightenment) tem `[classe+0x9A5]=1` e está na lista bruta; o jogo o esconde do EffectList. O leitor deve descartar `oculto != 0`.
- Quantidades por cliente (15 clientes): 12 a 37 skills, 0 a 9 buffs.

## Dinâmica OBSERVADA (150 amostras x 7 clientes)

Recarga própria: skills 204, 205, 212, 215, 709 mostram `fim - agora` decrescendo ~201 ms por amostra de 200 ms (112/114, 85/91, 117/118, 57/60, 148/149 pares decrescentes), até cruzar 0. Máximos vistos: 212 ~24,8 s, 204 ~13,7 s, 215 ~3,96 s, 205 ~3,87 s, 709 ~283 s (5 min). Sem deriva: o decaimento bate com o relógio local.

Sequência da skill 215 (cliente 13788), resumo:
1. Conta lança: global vai a 1000 ms e `fim` da 215 vai a ~+4,8 s, **com flag ainda 0** (ficou 0 por ~1,0 s, enquanto o global corria).
2. Quando o global acaba, a flag vira **1** (promovida só quando alguém consulta, isto é, o polling da UI) e permanece 1 até `fim` passar.
3. Ao passar, flag volta a 0.
Portanto a flag é cache preguiçoso; o dado verdadeiro é `fim`. Em 15 a 32 amostras por cliente (~10-20%) vimos flag 0 com `fim` no futuro.

Buffs entram e saem: efeito 705 (Raging Fire, 10 s) aparece/some em ciclos (amostras 35, 87, 137 no cliente 60968); os demais ficaram estáveis em 30 s.

## Regra EXATA de "pronta" (INFERIDA da decompilação 0x9BA190 + conferida nas amostras)

Decompilação de `0x9BA190` (retorna fração de recarga restante; 0 = livre, 1 = indisponível):
- skill ausente (`0x5D48C0` = 0) ou falha do desvio de nível/requisito (`0x9B9FA0`, `[tabela+0x6D]` vs `[0x5CB740()+0x164]`): retorna 1.
- flag==1: se `fim < agora` zera flag, retorna 0; senão `(fim-agora)/duracao_total` (`0x5D89B0`). O global é IGNORADO neste ramo.
- flag==0: se `gfim < agora` (global livre): `fim < agora` retorna 0; senão **seta flag=1 e retorna 0** (primeira consulta devolve "livre" com recarga correndo). Se global correndo: retorna `(gfim-agora)/gdur`.
Comparações são unsigned (`uint`); relógio dá a volta em 49,7 dias.

Regra recomendada para o bot (memória pura, sem Lua):

    agora = timeGetTime()
    skill_restante = int32(fim - agora)          # >0 correndo
    global_restante = int32(gfim - agora)        # >0 correndo
    pronta = skill_restante <= 0 and global_restante <= 0

Não usar a flag para decidir. (Estritamente o jogo usa `<`, então `fim == agora` conta como correndo por 1 ms; irrelevante.)

## Falsos pontos

1. Flag 0 NÃO significa pronta: flag 0 + `fim` futuro = em recarga (visto 10-20% das amostras da 215).
2. Flag 1 NÃO significa em recarga: com `fim < agora` está pronta (o jogo só limpa a flag quando consulta).
3. `uiSkill_GetMySkillMaskValue` retorna 0 uma vez mesmo com recarga correndo (promoção flag 0 -> 1): comparar a memória contra ele vai divergir justamente nesse caso; a memória (rule acima) é a que está certa. Também ignora o global no ramo flag 1.
4. O global (1000 ms) vale para o conjunto; ler `+0x23C` junto. Mas NÃO PROVADO ao vivo que o jogo recusa o lançamento durante o global em todas as skills (só passivas/ativas medidas indiretamente).
5. Comparação deve ser em int32 (`fim - agora`) por causa do wrap do `timeGetTime`; skill nunca usada tem `fim = 0` (resto enorme negativo, ou "futuro" se o relógio estiver depois de 24,8 dias em aritmética não sinalizada ingênua — usar int32 e tratar `fim==0` como pronta).
6. Não cobre: nível/requisito (`0x9B9FA0`), mana, alcance, alvo, estado de canalização. "Pronta" aqui = só recarga.
7. Skills passivas/de estado (ex.: 709) também têm recarga e flag 1; filtrar pelo id usado.
8. Duração total da recarga (`0x5D89B0`: tabela + bônus de skill/equipamento) não foi lida; o leitor só tem o restante, não a fração.
9. Clientes com 12 skills e global 0 (sem personagem completo/seleção?) têm leitura válida mas sem uso; não confiar neles.

## Buffs: ids mais comuns OBSERVADOS (contagem em 750 amostras x 5 clientes amostrados com buffs; nome de `effect_desc.csv`)

| id efeito | nome | observação |
|---|---|---|
| 3060 | [First Acquaintance] | 5/7 clientes, sempre |
| 1215 | Defense Increase (pet aumenta defesa do dono) | 5 |
| 1224 | Increase Mana Recovery Speed (battle & non-battle) | 4 |
| 15 | Maximize HP | 4 |
| 17 | Maximize Mana | 4 |
| 16 | Increase Mana Recovery Speed | 2 |
| 10212 | Maximize Mana (Adv.) | 2 |
| 610 | Poison of Attack (Damage Increase) | 1 |
| 607 | Poison of Attack | 1 |
| 9 | Slow | 1 |
| 2355 | Fantasy Palace Newbie | 1 |
| 8158 | Move Speed | 1 |
| 1230 | Battle Mana Recovery | 1 |
| 714 | Born of Fire (revive 20%) | 1, estável |
| 222 | Intelligence Increase (Inspiring Art) | 1 |
| 12318 | Increase Intelligence | 1 |
| 705 | Raging Fire (10 s, entra/sai) | 1, 85/149 amostras |
| 12510 | Enlightenment | OCULTO (filtrado pelo jogo) |

Ids de efeito e de skill são espaços distintos: efeito 714 = Born of Fire, skill 714 = Break Soul; 705 efeito = Raging Fire, skill 705 = Vigour Refreshing. Nome de skill vem de `skill_desc.csv`, de efeito de `effect_desc.csv` (arquivos `dados/evp/local/euramerican/language/`; o formato é plano, 5-6 colunas por registro, CSV com aspas).

## Em aberto

- Comparação direta com `uiSkill_GetMySkillMaskValue` e `uiGetMyInfo("EffectList")` NÃO feita (proibido chamar funções do jogo desta frente). A paridade vem da decompilação + dinâmica.
- Efeito: duração restante/camadas no objeto efeito não mapeadas (só id lido). Buff no alvo não testado (sem `cont` de alvo mapeado; layout idêntico por inferência, pois `[ent+0x840]` é o mesmo objeto em qualquer entidade, segundo o relato da rodada 1).
- Sem montar/desmontar nem Purple Crystal ligado/desligado nesta rodada (somente observação passiva).
- Registro de skills 'nome ?' no script de análise: o parser plano de CSV errou nomes; nomes acima foram conferidos com `rg` direto.
