# Frente motor: vazamentos e gargalos do cliente (21/12/2026)

Resumo: não achei vazamento novo de containers com tamanho medido. As classes que
mais crescem com a idade do cliente são as já conhecidas (timers, texto do chat).
Os achados novos: a censo por vtable como método, o dono dos 4 `client.exe`
zumbis, a lógica do laço de quadro desmontada, e duas famílias de objetos
(`EvObject`, `EvArchive`) que sobem sem explicação. Tudo abaixo marca OBSERVADO
ou INFERIDO.

## 1. Método: censo de instâncias por vtable (OBSERVADO)

Scripts em `scripts/` (somente leitura, `ReadProcessMemory`, elevado com
`Start-Process -Verb RunAs -Wait`, saída em arquivo):

- `motor_censo.py saida.json pid...`: varre as regiões `MEM_PRIVATE|MEM_MAPPED`
  commit com proteção RW/RWX, lê dwords alinhados e conta os que são ponteiro de
  uma das 1.442 vtables do `dados/rtti.tsv`. Um objeto C++ com vtable tem esse
  dword no offset 0, então a contagem é o nº de instâncias daquela classe
  EXATA. 0,8 s por cliente de ~700 MB (2 s no de 959 MB).
- `motor_censo_cmp.py`, `motor_censo_delta.py` (velho x mediana dos novos),
  `motor_censo_cresce.py` (A x B), `motor_classe.py` (uma classe em N censos).

Limite: conta também bloco liberado e ainda não sobrescrito e objeto órfão.
Vale como teto de instâncias, não como "vivo". Foi assim que os 8.244 timers
órfãos da limpeza de 21/12 ainda aparecem (ver 2).

Censos feitos: `censo1` 00:35, `censo2` 00:38, `censo3` 00:42, `censo4` ~09:35
(pausa longa da sessão; 9 h entre `censo3` e `censo4`). 11 clientes vivos: um de
45 h (PID 2424, Igni004) e dez de 0,9 h na época do `censo1` (PIDs 6744, 13788,
26240, 38048, 40636, 43716, 53688, 57436, 60968, 61184).

## 2. Resultado: o que cresce com a idade (OBSERVADO)

Cliente de 45 h (2424) contra mediana dos de 0,9 h (`censo1`):

| classe | 45 h | mediana 0,9 h | leitura |
|---|---|---|---|
| `EvProcessTimer` (+ SmartPtr x2, `__RefCounter`) | 8.824 | 278 | CONHECIDO (tmr-*). Os órfãos ficam na memória depois do Zelador |
| `ui::EvUiRichText::SItem` | 44.710 | 15.547 | CONHECIDO (reciclagem do chat) |
| `ui::EvUiRichText::SLine` | 23.116 | 13.517 | CONHECIDO |
| `CChatItem_Item` / `CChatItem_UserName` | 1.503 / 1.146 | 14 / 11 | não documentado: ~33/h, sobe sempre, 1,5 mil objetos, custo desprezível |
| `IChatItem` | 467 | 0 | só no cliente velho |
| `ev_base::EvObject` (exata) | 6.066 | ~780 | ver 3 |
| `ui::EvUiRichText` | 14.339 | 12.298 | +2 mil, quase todo UI estática |

Taxa de timers, 9 h (`censo3` -> `censo4`): os clientes ociosos foram de
~400 para 10.126 (4 clientes com o mesmo valor 10.122-10.126), ~1,1 mil/h
(~0,3/s, confere com a taxa medida em 30/10). 60968 (porta da BC):
3.817 -> 99.007 (~10 mil/h, ~3/s); 61184: 1.237 -> 35.387. O custo de
memória dos órfãos é pequeno (471 mil = ~50 MB medidos em 30/10; 100 mil = ~10 MB).

Memória: o cliente de 45 h tem 937 MB privados RW contra 676-769 MB nos novos
(+170-260 MB). O censo por vtable NÃO explica isso: timers+SItem+ChatItem somam
poucos MB. O resto é dado sem vtable (strings, buffers). Em aberto.

Texto do chat (OBSERVADO, `motor_texto.py`): a recusa "Scenario just reached
maximum amount limit" aparece 1 vez em oito clientes, 602 vezes no 60968 e 35.379
vezes no 61184 (SItem 53.952 nele). Combina com linhas de recusa à espera da
reciclagem de 300 s, mas não distingo linha viva de órfã só pela contagem. O
estancamento (`vazamento_do_chat`) é de 13/12; não cabe concluir que falhou.

## 3. Duas famílias sem explicação (OBSERVADO o número, INFERIDO o resto)

- `ev_base::EvObject` (vtable exata): ociosos 670-1.750 nos primeiros censos
  e 960-1.190 em 9 h (6744, 13788, 40636, 43716, 53688), mas 26240 foi de 1.628
  para 4.851, 38048 de 1.341 para 4.148 e 57436 de 1.722 para 4.991; 60968 de
  15.392 para 20.507; 2424 de 5.986 para 7.291. Cresce em saltos, não linear:
  parece ligado a cena/mapa (estes clientes trocaram de cena), não a tempo.
  Pode ser objeto base temporário. Não é prova de vazamento: faltaria ver se
  volta a cair numa cena parada.
- `ev_base::EvArchive` (arquivo aberto/pacote): 448 nos ociosos, estável
  (440-580). Só subiu em 60968 (549 -> 704 -> 770 -> 716) e em alguns em 9 h
  (+25 a +100). Oscila, então não é só crescimento.

## 4. Os quatro `client.exe` zumbis: quem segura (OBSERVADO)

PIDs 4520, 49768, 33484, 41128, 0 threads, ~1,18-1,21 GB cada (`tasklist`).
`scripts/motor_donos_do_zumbi.py` (elevado, duplica todo handle de tipo Process
dos outros processos e compara com `CompareObjectHandles`): o único dono de
handle para os quatro é `C:\Users\bruno\Downloads\WattSeal-windows.exe`,
PID 44416 (aberto em 16/12 16:59), com acesso 0x1000
(`PROCESS_QUERY_LIMITED_INFORMATION`). Os quatro seguem vivos às 09:38 de 21/12
(~9 h depois). O Windows só desfaz o espaço de endereço quando o último handle
fecha; esse monitor de hardware, que lista todos os processos, os mantém.
INFERIDO: os zumbis de 1,1 GB combinam com as cópias de memória
(`PssCaptureSnapshot` com `VA_CLONE`) que `vazamento_do_chat._copia_congelada`
cria e libera; o `PssFreeSnapshot` do bot libera a parte dele, mas o handle de
fora impede o fim. Não confirmei que os quatro são clones (não li a árvore de
processos/pai), só que 0 threads + tamanho de cliente + o dono acima batem.

## 5. Laço principal de quadro, desmontado (OBSERVADO, dis 0xB28160..0xB28285)

Função `0xB28160`, `ecx = ebp` (objeto da aplicação), `[ebp+0x3C]` = intervalo
de quadro (ms), `[ebp+0x45]` = flag primeiro plano (0 = segundo plano).
Fluxo:

1. `PeekMessage(..., PM_REMOVE)` em laço (0xB281B1-0xB281F6): drena mensagens;
   `WM_QUIT` (0x12) sai.
2. `esi = timeGetTime()`. O stub `0x9F26F0` é `jmp [0xE874C4]` = `WINMM!timeGetTime`
   (o `client.exe` importa só `timeGetTime` do WINMM; NÃO importa
   `timeBeginPeriod`, nem `NtSetTimerResolution`).
3. Se `esi >= edi` (o quadro venceu): chama a função de quadro `0xA00E90`
   (ecx = `[ebp+0x18]`, 0x12BFA68), soma ao prazo `edi += [ebp+0x3C]` (primeiro
   plano) ou `+= 0x64` (100 ms, segundo plano), `edi = max(edi, esi)`; sobe o
   contador `[0x12BFEA0]`; se `contador % 8 != 0` faz `Sleep(1)` (`push 1` em
   0xB2824A, wrapper `0x9F2870` = `jmp Sleep`), senão não dorme.
4. Se `esi < edi` (adiantado): primeiro plano faz `Sleep(1)` e volta ao
   `PeekMessage` (espera ocupada em fatias de 1 ms), segundo plano faz uma só
   `Sleep(edi - esi)`.

Conclusões OBSERVADAS: o limitador é prazo absoluto (`edi`) em `timeGetTime`;
o `Sleep(1)` pós-quadro (7 de cada 8) e o `Sleep(1)` de espera ocupada são os
dois lugares onde a granularidade do relógio manda. O `Sleep(0)` do patch
candidato (byte em 0xB2824B) só mexe no primeiro; o segundo continuaria.
Não existe opção de FPS lida de `config.ini` neste trecho (o intervalo vem de
`[ebp+0x3C]`, gravado pelo construtor 30 / patch 16, conforme
`docs/decisoes/fps-do-cliente.md`).

Medição de cadência (OBSERVADO, `motor_cadencia.py`, 4 s por cliente, contador
`[0x12BFEA0]` lido sem parar): 10 clientes a 28,8-30,5 quadros/s, média
32,7-34,8 ms (o horário de 30 FPS ativo); 61184 a 53,0/s (outro regime). O
histograma de intervalos de cada cliente é largo (24-37 ms) com cauda a
44-55 ms (~10%), e NÃO aglomera em múltiplos de 15,6 ms.

Relógio (OBSERVADO): `NtQueryTimerResolution` aqui dá mínimo 15,625 ms, máximo
0,5 ms, atual 0,5 ms; um processo Python sem `timeBeginPeriod` mediu
`Sleep(1)` = 15,4 ms (mediana, p90 15,8, 60 amostras). Ou seja, na máquina o
relógio global está fino, mas o processo sem `timeBeginPeriod` ainda dorme
~15,6 ms (resolução por processo, Win10 2004+/11). No cliente 6744 o
`motor_modulos.py` achou `timeBeginPeriod` nos binários `WINMM`, `DSOUND`,
`AUDIOSES`, `winmmbase`, `nvd3dum`, `NvMemMapStorage` (a string; não provei que
chamam). O cliente tem ainda o `RTSSHooks.dll` (RivaTuner) carregado, que mexe em
tempo de quadro. INFERIDO: o histograma largo indica que o `Sleep(1)` do
cliente NÃO dura 15,6 ms fixo, então a hipótese "relógio grosso" do documento
não está confirmada nem negada no cliente; precisa de medição dentro dele
(amostrar EIP em `0x9F2875` não basta sem contar a duração).

## 6. Outros itens

- Importações do `client.exe` (OBSERVADO, `motor_imports.py`): `Sleep`,
  `WaitForSingleObject`, `QueryPerformanceCounter/Frequency`,
  `SetThreadPriority`, `timeGetTime`; nenhuma API de afinidade ou energia.
- Regiões grandes (`motor_regioes.py`): a maior privada RW é um bloco de 51 MB
  em todos os clientes (mesmo tamanho), mais um mapeado de 19 MB; nada que
  cresça com idade em região única (o cliente de 45 h tem 2.598 regiões privadas
  RW contra 1.389-1.689): o aumento é de muitas regiões pequenas, típico de
  heap.

## 7. Em aberto (o que eu faria a seguir)

1. Descobrir de onde vêm as ~250 MB privadas a mais do cliente de 45 h: histograma
   de tamanho de bloco dentro das regiões privadas RW do 2424 contra um cliente
   novo (`PssCaptureSnapshot` sem pausar o jogo).
2. Ver se `EvObject` cai quando o cliente fica numa cena parada, e o que é (um
   cliente que subiu 3 mil: ler os 40 primeiros bytes de algumas instâncias).
3. Medir a duração real do `Sleep(1)` do cliente (breakpoint não; amostrar EIP
   a >10 kHz e contar a fração do tempo em `ZwDelayExecution` por quadro).
4. Confirmar de quem são os zumbis (árvore de processos / pai antes de morrer).
5. Pedido ao Ghidra: nenhum necessário para estes pontos.
