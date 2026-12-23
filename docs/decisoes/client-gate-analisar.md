# Prompt para próxima sessão — analisar ClientGate

## O que continuar
Depurar por que o ClientGate injeta mas não funciona de fato no jogo.

## Onde
- `blazesbot/core/client_gate.py` — injeção, `_team_system`, `send_command`, `team_invite`
- `blazesbot/bot/team.py` — `montar_time` (fallback para `_enviar_convite`)
- `blazesbot/bot/hh/entrada.py` — `tentar_entrar_na_hh` (chama `send_command("RequestIntoEctype:cave?id=3")`)
- Log: `logs/dev/blazes-dev.jsonl`, filtrar por `blazes.client_gate`

## Sintomas conhecidos
1. `team_invite`: `_team_system` não acha sistema "team" → "team system not found (not in game?)" → cai no caminho legado (friendlist).
2. `send_command` (HH): `send_ghttp` chama mas a cave não entra (log mostra "Entrada na HH enviada pelo ClientGate" repetidamente sem entrar).
3. Saída: BC, HH e PCP enviam `RequestIntoEctype:cave?id=N`, o mesmo comando de entrada. No log do Bob, o bot registrou o envio e continuou dentro da BC.

## Decisão para as saídas
- Manter as saídas pelo diálogo medido de cada cave. O ClientGate não tem um comando de saída confirmado.
- O retorno local positivo de `send_command` não comprova troca de mapa. A saída deve seguir pelo NPC e link medidos; cada rotina precisa de posição conhecida que indique estar fora. BC usa `mapa_bc.posicao_esta_fora_da_cave`; HH e PCP só aceitam o predicado de fora com posição não nula.
- Correção aplicada: BC voltou ao diálogo do Skull Herald, HH ao diálogo do Servant Child e PCP ao caminho do NPC/link de saída já medido. O ClientGate permanece no fluxo de entrada.

## O que já foi confirmado
- `USE_FAUSTO_LOGIC = True`
- `module_from_name` resolve `lpBaseOfDll` corretamente (não `modBaseAddr`)
- Imagem do client.exe lê 15 MB todas as páginas; base = 0x400000 (sem ASLR nesse cliente)
- Ruff passa nos 3 arquivos
- **Checkpoint autorizado em 12/11/2026** para preservar o estado antes das correções pedidas. O ClientGate continua sem validação ao vivo; este commit é ponto de retorno, não confirmação de funcionamento.

## O que investigar em seguida
1. Por que `_team_system` não acha "team" (navegação da lista de sistemas do mundo, offsets `gc+4`, `world+4`, `head`, node 12 bytes, nome em `sys_+0xF8`).
2. Por que `send_ghttp` não faz o jogo entrar na cave (verificar se `send_ghttp` endereço está certo, se o texto chega, se o jogo processa).
3. Adicionar logs de diagnóstico em `_team_system` (navegação da lista) e `send_command` (resultado do `send_ghttp`).

---

# Auditoria, engenharia reversa e refatoração (13/11/2026)

O texto acima é o histórico de 12/11/2026 e fica como está. Os sintomas dele
foram resolvidos antes desta auditoria (entrada/saída e convite funcionando no
log de 13/11). Daqui para baixo: o que a auditoria mediu, o que mudou e por quê.

## Por que este módulo virou prioridade (usuário, 13/11/2026)

> "agora com a abertura da janela de dialogo direto pelo ClientGate, nao precisa
> mais de precisao para entrar na cave, para o altar stone, para a saida da cave,
> em HH tbm nao precisa de tanta precisao, so os vendedores que ainda vamos
> manter, mas tambem é algo que se der para fazer pelo ClientGate, abrir o
> dialogo com o vendedor, dai nao precisa mais cliques no 3D do jogo, então por
> isso precisamos melhorar esse modulo, assim funciona em qualquer resoluçao ja
> que o comando fica dentro do jogo e nao algo 'externo'"

O clique direito no NPC é posicional na cena 3D: depende da resolução, da câmera
e de o personagem estar num ponto exato. Por isso cada NPC tinha um "ponto de
falar" com precisão de 0 a 0,7. O `interact` do ClientGate dispara de dentro do
jogo o mesmo evento que o clique dispara; basta o id do NPC, lido da lista de
entidades. Sem clique 3D não há enquadramento a acertar, e a precisão milimétrica
de X e Y passa a valer só para a reserva por clique. No mesmo dia o Transport Fay
passou a abrir por esse caminho (`bot/dialogo_pela_memoria.py`); os vendedores
ficam para depois, por decisão do usuário.

## O mecanismo (igual ao do FaustoBot v2)

Sem DLL, sem `CreateRemoteThread`, sem hook de API. Um `jmp` de 5 bytes no ponto
do contador de quadros do `client.exe` desvia para um bloco de 4 KB alocado no
jogo; o código do bloco roda na thread do JOGO, uma vez por quadro, e executa o
pedido que estiver escrito no bloco. Detalhe dos campos e das assinaturas:
`docs/PONTEIROS.md`, seção 5.

## O que o FaustoBot fazia e nós não (lacunas fechadas)

- **Ramo Lua no stub** (`RunLua`, `LuaValue`): roda Lua no estado da interface do
  jogo. Portado byte a byte (`client_gate_stub.py`); `run_lua` e `lua_value`.
- **Handle de direitos mínimos** (`VM_OPERATION|VM_WRITE|VM_READ|QUERY_INFORMATION`).
- **Reconferência do bloco a cada uso** (`For()` do C#): marcador e desvio.
- **`LocalUser` resolvido certo** (o nosso lia lixo, ver PONTEIROS 5.1).

Ainda não portado (plano de expansão): `ClickButton`, `CloseDialog`, loot,
`UseSkillOn`, `TeamAccept/Quit/SetAttrib`, `Move`/autopath, login por Lua.

## O que a auditoria achou no nosso gate, com a medição

Sonda `gate` (live-game-test), conta conta10, 13/11/2026. "Antes" = código
de 12/11; "depois" = este.

| medida | antes | depois |
|---|---|---|
| instalar (ler a imagem + assinaturas) | 1,34 s | 0,17 s |
| chamada, p50 / p90 / máx (série de 200) | 11,75 / 22,57 / 43,93 ms | 11,34 / 22,08 / 33,10 ms |
| 2 threads no mesmo cliente, p50 | 33,43 ms, 0 divergentes | 32,97 ms, 0 divergentes |
| quadros/s: base, na rajada, em 2.000 chamadas | 63,0 / 62,6 / 62,4 | 63,0 / 62,4 / 62,5 |
| handles do processo que chama, após ~2.600 chamadas | 299 -> 5.507 | 299 -> 303 |
| memória privada do cliente em 2.000 chamadas | +64 KB | -128 KB (ruído) |
| comando não ASCII | `UnicodeEncodeError` (exceção) | `(False, motivo)` |
| Lua (valor, erro de sintaxe, erro em execução) | não existia | ok; rajada de 200 a 11,5 ms p50 |
| `remove()` | sem chamador; bloco nunca liberado | gatilho restaurado, bloco liberado, 0 regiões a mais |
| blocos antigos nos 3 clientes que tinham | — | trocados e liberados no primeiro uso; 0 órfãos |

A latência é o passo da espera (10 ms), não a injeção: o pedido roda no quadro
seguinte (16 ms a 62 fps). O jogo não perde quadro.

Defeitos corrigidos, do mais grave ao menos:

1. **Vazamento de handle no bot**: cada chamada abria o processo pelo pymem
   (~2 handles perdidos por chamada). Na disputa da porta da HH são ~150
   chamadas/s. Agora um handle por gate, fechado quando o cliente morre.
2. **Trava global durante a instalação**: `get_gate` segurava a trava de todas
   as contas enquanto lia 15 MB de uma. Agora ela protege só o dicionário.
3. **Gate em cache nunca reconferido**: PID reciclado ou desvio trocado por
   outro programa passavam batido. Agora `_ensure` confere o processo (pelo
   handle, que é do processo original), o marcador e o desvio a cada pedido.
4. **Texto escrito antes de o slot ficar livre**: um pedido pendente podia ter
   o texto trocado pelo do pedido seguinte. Agora o slot é esperado primeiro.
5. **Bloco alocado e não liberado em 4 caminhos de erro**, e bloco antigo nunca
   liberado na troca de formato. Agora toda falha depois do `VirtualAllocEx`
   libera; bloco trocado vira órfão e é liberado.
6. **Desvio escrito com as threads rodando** e sem conferir o que estava lá.
   Agora a troca dos 5 bytes usa `escrever_parado` (threads suspensas, bytes
   esperados conferidos, nenhuma thread no meio do sítio).
7. **Sem exclusão entre processos**: bot e sonda dividem o bloco. Agora há um
   mutex nomeado por PID do cliente.
8. **Instalação que falhava era repetida a cada pedido** (1,34 s cada). Agora a
   falha vale por `VALIDADE_DA_FALHA_DE_INSTALACAO`.

## Decisões que não são óbvias

- **Bloco com stub diferente não é reescrito, é substituído.** A thread do jogo
  pode estar executando o código antigo; aloca-se um bloco novo, troca-se o
  desvio e o antigo só é liberado depois de uma chamada concluída pelo novo
  (prova de que o jogo já saiu do antigo).
- **O endereço do órfão é relido do bloco e validado antes do `VirtualFreeEx`**
  (base de alocação, 4 KB, RWX privado, marcador). Achado da revisão: liberar
  pelo valor em cache dava liberação dupla quando bot e sonda viam o mesmo
  órfão; em memória que o jogo já realocou isso derruba o cliente.
- **Cancelamento por tempo.** Chamada normal: zera o `func` e só considera o
  slot livre depois de o contador de quadros andar (se o stub já estava dentro
  da chamada, `func == 0` não é slot livre). Lua: zera o TAMANHO do texto, não
  o `func` (o stub relê `[func]` na hora do `call`; zerar ali seria `call 0`).
  Aqui divergimos do C#, que zera o `func` nos dois casos.
- **O mutex nomeado falha aberto.** Se o Windows não criar o mutex, o gate
  segue sem ele e avisa uma vez: bot mudo é pior que o risco, que só existe com
  dois processos no mesmo cliente.
- **`remove()` existe e é testado, mas o bot não o chama ao fechar.** O bloco é
  reusado pelo bot seguinte (4 KB por cliente, um só, para sempre). Ligar a
  remoção no encerramento é decisão do usuário.
- **RaaskiGate deixado para trás**: o desvio dele é trocado direto pelo nosso
  com as threads paradas. O bloco dele não é liberado (não é nosso, e a base da
  alocação é desconhecida). Na dúvida se o RaaskiBot está aberto, não se mexe.

## Como conferir

`live-game-test`: `gate --blocos` (só lê: desvio, blocos e órfãos de cada
cliente) e `gate <conta> [--remover]` (latência, quadros, concorrência,
comandos malformados, Lua, handles, memória). No log: uma linha
`ClientGate pronto` por instalação e uma `bloco antigo ... liberado` por troca.

## Saída das caves por comando (13/11/2026, noite)

Substitui a "Decisão para as saídas" do topo deste arquivo: aquela dizia que o
ClientGate não tinha comando de saída confirmado, e era verdade para o comando
que se usava (`RequestIntoEctype`, o de ENTRADA). O de saída é outro:

    RequestLeaveEctype:cave?id=N     (BC 8, HH 3, PCP 45)

Tira o personagem da cave de onde ele estiver, sem NPC, sem diálogo e sem
clique. A rotina tenta primeiro por ele (`pedido_de_entrada.sair`) e só
confirma com a POSIÇÃO fora da cave; se a posição não mudar em 2 s, segue pelo
caminho de sempre (andar até o NPC, abrir o diálogo, clicar no link).

Medido ao vivo em 13/11/2026:
- HH (conta01, sonda `comando`, do meio da cave): na porta (-342,-288) em menos
  de 0,4 s, retorno `True`.
- BC (conta01, na rotina, 22:15:59): "BC saída: fora da cave por
  RequestLeaveEctype:cave?id=8"; 3 s depois já pedia a entrada seguinte.
- PCP (id 45, o do FaustoBot): ainda não rodou.

Na HH a rota até o Servant Child deixa de ser andada quando o comando sai. Na
BC a rotina ainda anda até o ponto da saída antes de chamar `sair_da_cave`
(pendente: pular esse trecho).

Outros comandos do FaustoBot ainda por medir aqui: altar da BC
`traffic:Station?from=27&to=28`; Fay Stone City -> Ghost Din
`traffic:Station?from=32&to=29`.
