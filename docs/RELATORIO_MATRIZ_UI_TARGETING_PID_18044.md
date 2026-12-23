# Relatório de QA — Matriz de UI Targeting do Login

**Data:** 05/10/2026  
**Alvo da execução:** PID 18044, HWND 6424026  
**Conta de teste:** conta14  
**Escopo:** posição e foco dos campos de usuário e senha. Nenhum login foi submetido nesta matriz.

## Diagnóstico

A causa mais forte encontrada é uma divergência entre o tamanho usado para calcular coordenadas e a posição real dos controles renderizados. O tamanho físico do monitor, por si só, não aparece nos logs do amigo; o dado registrado é o tamanho da área cliente do jogo.

Em duas sessões de D:/Versoes do Bot/logBob, a área cliente foi medida como **640×480**. Na mesma execução, o detector encontrou a âncora visual do campo de usuário em **(628,382)**, mas LoginSequence rejeitou esse resultado por estar **195 px** distante da coordenada calculada e usou **(433,251)**. O desvio excede o limite de 60 px definido em MAX_ANCHOR_DEVIATION.

Com a âncora de imagem do login, o ponto do campo de senha fica aproximadamente em **(616,412)**. O fallback derivado de 640×480 coloca esse campo em **(421,281)**. Portanto, ambos os cliques podem cair fora dos campos reais. Como a rotina limpa campos com HOME e DELETE sem confirmar qual campo recebeu foco, essas teclas e o texto seguinte continuam atuando no controle que ainda estiver selecionado. Isso corresponde ao sintoma relatado de limpar o usuário e depois inserir a senha no campo de usuário.

Há dois caminhos para chegar ao mesmo risco:

1. A captura visual falha; o log diz que o login seguirá pelo roteiro sem imagem.
2. A captura encontra uma âncora, mas LoginSequence a descarta por divergir do fallback calculado.

Os logs não registram a resolução física do monitor do amigo. Eles registram a área cliente de 640×480. Assim, a relação com o monitor de 1366×768 permanece uma hipótese de correlação; a evidência direta aponta para a geometria efetiva da janela e para a divergência entre âncora visual e coordenada calculada.

## Evidências nos arquivos de produção e nos logs

- Em console.txt, linhas 25–26 e 141–142, a janela do amigo aparece como 640×480 e a captura de imagem falha.
- Em console.txt, linhas 37 e 174, a posição achada por imagem é (628,382), a calculada é (433,251), e o bot escolhe a calculada.
- Em blazesbot/bot/login.py, linhas 145–200, _anchored compara o ponto visual com o fallback e retorna o fallback quando o desvio passa de 60 px.
- Em blazesbot/core/coords.py, linhas 300 e 683 em diante, login_account é um ponto ancorado ao centro e coords_for_size deriva as coordenadas a partir do tamanho medido da área cliente.
- Em blazesbot/bot/login.py, linhas 284–355, a limpeza HOME + DELETE não valida visualmente o campo selecionado; o fluxo começa limpando a senha, depois limpa e digita o usuário e então clica na senha.
- Em blazesbot/core/inputs.py, o clique e o teclado estão configurados para PostMessage. As mensagens são endereçadas ao HWND, mas o código não confirma qual campo da interface recebeu foco.
- Em latencia.jsonl, os ciclos registrados de _do_credentials ficaram aproximadamente entre 4,2 s e 4,7 s; cada limpeza HOME + DELETE ficou aproximadamente entre 0,6 s e 0,9 s. O log mostra esperas substanciais, mas não registra confirmação de foco após os cliques.
- Os ciclos repetidos nos logs não provam, isoladamente, erro de credencial: também há avisos de servidor ausente na lista e retorno pelo Cancel. Não há registro de rejeição de usuário/senha nesses trechos.

## Execução física da matriz

Os testes de perturbação usaram marcadores descartáveis. A rotina não submeteu credenciais incorretas nem acionou OK.

| Cenário | Resultado observado |
|---|---|
| Janela cliente 1024×768 | Os cliques nas coordenadas validadas colocaram os marcadores nos campos separados. O estado final voltou para conta14 com senha vazia. |
| Redimensionamento para 800×600 | coords_for_size produziu usuário (513,311) e senha (501,341). Após clicar nesses pontos, RESIZEUSER e RESIZEPASS apareceram concatenados no campo de usuário; a senha ficou vazia. Falha de transição reproduzida. |
| Redimensionamento externo para 1366×768 | coords_for_size produziu usuário (796,395) e senha (784,425). O clique calculado para usuário não retirou o foco da senha já selecionada; o marcador de usuário foi para a senha, que é mascarada. O teste mudou o tamanho externo do HWND, sem mudar o modo gráfico interno do jogo; representa um descompasso de geometria, não uma troca real do modo de vídeo. |
| Janela deslocada para além do monitor primário | Com o retângulo em (1820,15)-(2860,822), os marcadores foram direcionados aos campos corretos usando coordenadas relativas à área cliente. O posicionamento da janela não deslocou os alvos internos. |
| Janela quase toda fora da tela | Com o retângulo em (-950,-500)-(90,307), a tela de login ficou fora da área visível. A captura do HWND ainda encontrou a âncora (538,464); após restaurar a janela, usuário e senha estavam nos campos corretos. |
| Sobreposição parcial | Uma janela temporária cobriu o centro do campo de senha. A captura do HWND continuou encontrando a âncora (538,464), e os marcadores foram para os campos esperados. |
| Sobreposição total | Uma janela temporária cobriu os centros dos campos de usuário e senha. As mensagens enviadas ao HWND ainda preencheram os campos corretos. A sobreposição foi fechada ao final do ensaio. |
| Janela minimizada | O bot enviou marcadores enquanto o alvo estava minimizado. Após restaurar, os marcadores estavam nos campos correspondentes; nenhuma mensagem foi bloqueada. |
| Perda de primeiro plano | Cliquei no título da janela WizzOfBlazes e confirmei que ela passou a ser a janela em primeiro plano. Em seguida, o marcador enviado ao HWND 6424026 apareceu mascarado no campo de senha. Não houve vazamento visível para a outra janela. |
| TAB com espera de 10 ms | O marcador posterior ao TAB foi anexado ao usuário; senha vazia. |
| TAB com espera de 50 ms | O marcador posterior ao TAB foi anexado ao usuário; senha vazia. |
| TAB com espera de 200 ms | O marcador posterior ao TAB foi anexado ao usuário; senha vazia. |
| Atraso artificial após HOME | Em teste anterior nesta mesma janela, um atraso de 600 ms após HOME ainda permitiu limpar um resíduo descartável. Isso simula atraso do executor, não uma parada real do renderizador. |

### Limites da execução

- O monitor local reportou 1920×1080; não havia uma tela física de 1366×768 disponível para esta execução.
- A troca para 800×600 e 1366×768 foi feita redimensionando o HWND. O modo de vídeo interno do jogo não foi alterado, pois a interface de gráficos pode persistir uma configuração do cliente.
- A matriz exercitou os métodos Input de produção, a geração de coordenadas e a captura do detector. O método _do_credentials foi exercitado integralmente em ciclos normais no relatório anterior; não foi repetido por inteiro em cada perturbação para evitar submeter o formulário.
- Não foi suspensa a thread do jogo nem simulada uma travada real do DirectX. O atraso de 600 ms não equivale a uma falha de renderização.
- Os testes de sobreposição medem mensagens para o HWND e captura da janela. Eles não validam OCR sobre a composição visível do monitor.

## Falhas de targeting confirmadas

1. **Foco preso no usuário:** reproduzido em 800×600 e nos ensaios de TAB. Texto que deveria ir ao campo de senha terminou no campo de usuário.
2. **Usuário enviado à senha:** reproduzido no redimensionamento externo para 1366×768 quando o clique calculado do usuário não retirou o foco da senha previamente selecionada.
3. **Coordenada calculada pode substituir uma âncora visual muito distante:** reproduzido nos logs do amigo. A divergência de 195 px provoca a escolha do fallback justamente quando a janela está fora do tamanho validado.
4. **Falta uma confirmação do campo após o clique:** o controle de confiança confirma que o HWND ainda pertence ao processo do jogo, não confirma que o foco visual está no campo esperado.
5. **TAB não é rota confiável:** falhou nos três tempos medidos, de 10 ms a 200 ms.

## Propostas de targeting

1. Usar a âncora visual encontrada na captura do próprio HWND para calcular usuário, senha e OK, desde que o template passe pela validação de confiança e os pontos resultantes estejam dentro da área cliente. Uma divergência grande com o fallback deve sinalizar incompatibilidade de geometria; não deve substituir automaticamente uma âncora visual válida por uma coordenada sem calibração.
2. Registrar separadamente resolução física do monitor, DPI da janela, tamanho da área cliente e resolução do backbuffer do jogo. Não inferir a posição dos controles apenas pela largura e altura externas da janela.
3. Se a captura falhar ou a geometria sair das calibrações conhecidas, interromper antes de HOME/DELETE e não enviar a senha. Hoje esse caminho segue com coordenadas calculadas sem uma confirmação do campo.
4. Depois do clique no usuário e da limpeza, confirmar visualmente que o texto está no usuário. Depois do clique na senha, confirmar um sinal de foco ou a mudança do campo mascarado antes de inserir a senha. Se a confirmação expirar, parar sem pressionar OK.
5. Substituir esperas fixas como única proteção por espera limitada de uma mudança observável no campo. Aumentar o delay pode reduzir condições de corrida, mas não corrige um ponto de clique deslocado.
6. Manter o clique por coordenadas relativas ao cliente e abandonar TAB para essa transição. A posição externa da janela não causou falha quando o tamanho do cliente e as coordenadas estavam alinhados.

## Encerramento

O HWND 6424026 foi restaurado para a posição original e área cliente 1024×768. A tela mostra conta14 no usuário e senha vazia. Nenhum login foi enviado ao servidor.

Não houve alteração de código, configuração ou arquivo de produção. Os logs do amigo foram somente lidos. Este relatório é o único arquivo criado nesta rodada; as capturas temporárias foram mantidas em memória.

**Integridade do espaço de trabalho:** no primeiro git status desta rodada, blazesbot/bot/login.py já aparecia como modificado. Este arquivo foi lido, mas não foi editado nem salvo nesta execução.

## Aditivo posterior — VM em 1366×768

**Data:** 05/10/2026  
**Resultado informado pelo usuário:** o teste do login em uma VM configurada para 1366×768 funcionou. Este resultado é posterior à matriz acima e foi informado pelo usuário; não foram anexados logs ou capturas da VM.

Esta validação é distinta do ensaio anterior que apenas redimensionou externamente o HWND para 1366×768 enquanto o monitor físico permanecia em 1920×1080. O novo resultado apoia a rota de altura cliente limitada: quando a largura é suficiente, o login tenta localizar a âncora na captura e validar cada campo antes de submeter.

**Pendente:** o amigo ainda precisa testar a versão atualizada. Os logs em `D:\Versoes do Bot\logBob\hora22-53` são anteriores a essa correção e mostram 1024×749 sendo rejeitado antes dos cliques. O diagnóstico e o estado da validação estão consolidados em [INCIDENTE_RENDERIZACAO_LOGIN_REUTILIZADA.md](INCIDENTE_RENDERIZACAO_LOGIN_REUTILIZADA.md).
