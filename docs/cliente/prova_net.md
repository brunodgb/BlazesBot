# prova_net — EV_NetClientTcp ao vivo (21/12/2026, só leitura)

Script: `scripts/net_estado.py` (`<saida> snap` | `<saida> amostra <seg> <pid...>`), só ReadProcessMemory (VM_READ|QUERY). Precisa de elevação (não elevado: OpenProcess erro 5).

## OBSERVADO
- Cadeia `[[[0x1144BE8]+4]+0x20]` confirmada em 11 de 11 clientes com threads (4 PIDs com 0 threads ignorados). `[conn]==0xF2361C` (vtable) em todos; `[mgr+0x24]==1` em todos; nome em `+0x194` = "EvNet" (não "ip(porta)").
- `+0xF4 == 3` e `+0x15C == 1` em TODOS os 11, e em todas as 660 leituras (60 s x 1 Hz x 11). Nenhum em 4, 1, 2 ou 5. Nenhum cliente em fila/seleção de personagem/login no momento (o log do bot de hoje não tem queda, relogin nem aviso de rede; só WARNINGs de venda/cave).
- `+0x124` (anel de envio pendente) = 0 em todas as leituras.
- Contadores sobem (60 s): clientes ativos (HH/cave) `+0x168` +40..+48 pacotes enviados, `+0x16C` +450..+700 recebidos, `+0x17C` +17..+35 KB; cliente pesado (pid 61184, pedidos de entrada) +23.930 env / +23.950 rec / +2 MB. Clientes ociosos: só +5/+7 env/rec (4 PIDs: 2424, 57436, 38048, 26240 — parados/aguardando, INFERIDO ser as conta13..3, que quase não logam).
- RTT `+0x180` muda exatamente a cada 30 s: 2 trocas em 60 s em todos os 11 (mesmo eco do ping 0x0C/0x0D). Faixa vista 138..402 ms (não 20-300 como o relatório de rede supunha; 402 é real).
- `+0xFC` (último dado recebido, timeGetTime): em ocioso avança aos saltos, folga máxima entre atualizações 25,4 s (pid 2424), 17,7 s (38048), 16,6 s (26240), 6,3 s (57436). Ativos: <= 3,2 s. Tudo muito abaixo do teto de 180 s (0x2BF20).
- `+0x100` (último keepalive enviado) muda 2 vezes em 60 s (a cada 30 s).
- Contadores no 32 bits assinados: `+0x168/+0x16C` do 61184 já em 6,3 M; sem risco de virar negativo em horas, mas ler como int32.

## Código (descompilado 00B12CE0, 00B11910, 00B11AA0, 00B12510)
- OBSERVADO: estado vai a 4 em exatamente um lugar do recebimento (B11910 linha 66): pacote com seq errada (motivo 6), datasize (7) ou falha de leitura de cabeçalho (8), sempre com `+0x218=1`. Estados 4 por erro de socket (motivo 4) e timeout (motivo 3) vêm de B0FCDC/B10BD0 e B12120 (já listados em rede.md; B12120 não foi desmontado aqui).
- OBSERVADO: `B12CE0` case 4 (chamado a cada Update, ou seja a cada quadro): chama virtual `+0x20` (fechar) e depois `notify[+0xC]` (callback de desconexão). Segundo rede.md, OnDisconnect (74ECB0) zera `[mgr+0x20]` e `[mgr+0x24]`.
- OBSERVADO: connect timeout 0x7531 ms (30 s) e seed timeout 30 s nos cases 1/2, ambos com `notify[+4](3)`, sem passar por estado 4 no mesmo ponto (a transição para 4 pelo timeout está em B12120/B1216D; não visto).

## INFERIDO
- Estado 4 é transitório: no quadro seguinte o case 4 fecha e o callback zera `[mgr+0x20]`. Um poll a 1 Hz provavelmente NÃO verá `+0xF4==4`; verá `conn==0` (ou `[mgr+0x24]==0`). Não foi reproduzido (nenhum cliente caiu; não derrubei nenhum de propósito, fora do escopo só-leitura).
- Depois da queda `+0x15C` fica no objeto só enquanto ele existir; se o objeto é liberado, o motivo some. Para registrar o motivo seria preciso amostrar mais rápido que um quadro, ou ler o log do cliente.
- Ociosidade longa sem dado (ver `+0xFC`) pode servir de sinal de "conexão pendurada" antes dos 180 s do próprio cliente.

## Pode ser sinal extra do watchdog? Sim, com condições
1. Sinal forte: `[[gc+4]+0x20]` passou de não-zero para 0 (ou `[mgr+0x24]` 1 -> 0) depois de já ter sido visto conectado. Exigir histórico "visto em 3" para o PID; não tratar 0 como queda em cliente recém-aberto ou na tela de login (nesse caso `[gc]`/`[mgr]` podem ainda ser 0/não alocados — INFERIDO, não medido).
2. Sinal secundário: `estado != 3` com `vt_ok` (vtable 0xF2361C) — vale para 1 (conectando), 2 (seed) e 5; 4 só se pegar a janela de um quadro.
3. Sinal de "pendurado": `timeGetTime() - [+0xFC]` > ~60 s com cliente em 3. Ocioso normal chega a 25 s; não usar limiar abaixo de ~60 s. Teto do cliente: 180 s.
4. Validar sempre `[conn]==0xF2361C` antes de interpretar; ler `gc`, `mgr` com checagem de nulo (ponteiros mudam por processo; só o endereço 0x1144BE8 é fixo).
5. Falsos positivos a evitar: PID com 0 threads (cliente zumbi, 4 de 15 vistos hoje); cliente em fila/login (estado 1/2 legítimo); reciclagem do chat não toca nisso (sem relação vista). Nenhum falso positivo ocorreu na amostra, porque todos os 11 estavam sãos.
6. Lacuna: o sinal só pega queda de REDE/protocolo. Queda por janela fechada, kick do servidor com socket ainda aberto (que o servidor encerra com FIN gera motivo 4 via recv) ou tela travada não passam por aqui; manter o `avaliar_saude` atual e usar isto como reforço, não substituto.

## Não verificado
- Comportamento real de `conn`/`mgr` numa queda (nenhuma ocorreu hoje; seria preciso esperar uma ou usar cliente de teste sem risco).
- Mapeamento PID -> conta: o log do bot não grava PID (só 1 linha de `tab_pelo_jogo` com pid 61184); identificação das 4 ociosas como conta13..3 é palpite pela contagem de linhas de log.
- B12120 (onde fica o timeout de 180 s e o keepalive) e B107C0 não estão em dados/c.
