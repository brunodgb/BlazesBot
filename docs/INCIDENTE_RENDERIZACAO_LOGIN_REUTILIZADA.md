# Incidente: renderização de login após redimensionamentos repetidos

**Data:** 05/10/2026  
**Conta observada nos logs:** `conta14`  
**Escopo:** redimensionamento da área cliente e localização dos campos antes do envio das credenciais.

## Sintoma observado

O usuário relata um padrão reproduzível na mesma janela: o primeiro redimensionamento funciona; em uma tentativa seguinte, o login falha. Ao fechar o jogo e deixar o bot abri-lo novamente, o redimensionamento volta a funcionar.

Isso desloca o diagnóstico para o estado da instância do jogo durante redimensionamentos repetidos. A resolução física do monitor pode influenciar o espaço disponível, mas não explica sozinha a diferença entre duas tentativas no mesmo processo.

## Evidência disponível

No registro `logs/dev/arquivo/blazes-dev-2026-10-05.jsonl`, às 22:16, as tentativas reutilizam o PID `49044` e o HWND `96408720`:

1. Às 22:16:20, a área cliente começa em 800×600 e passa por 14 passos até 1024×768. A tela de login é localizada; as regiões de usuário e senha são confirmadas visualmente; o fluxo avança para a lista de servidores.
2. Às 22:16:32, o mesmo PID/HWND começa novamente em 800×600 e recebe outro ciclo até 1024×768. O detector informa tela desconhecida e não encontra a âncora de login. A conta foi parada manualmente cerca de 1,5 s depois, antes do prazo de espera de 2 s registrado nessa versão.
3. Às 22:16:47, ainda no mesmo PID/HWND, um novo ciclo de redimensionamento volta a localizar a tela de login e seus alvos.

O monitor registrado nessas tentativas era 1920×1080, DPI 96. O HWND em primeiro plano era diferente do jogo tanto numa tentativa com os campos confirmados quanto na tentativa em que a âncora faltou. Portanto, a diferença de primeiro plano, sozinha, não separa os resultados observados. A área cliente e o quadro capturado tinham ambos 1024×768, então a divergência registrada era o conteúdo/tela reconhecida, não o tamanho reportado da captura.

Esses dados são compatíveis com o relato de estado gráfico inconsistente na mesma instância. Eles não expõem diretamente o backbuffer do jogo nem provam qual rotina interna do cliente deixa de atualizar.

## Novo sintoma: tentativa abortada antes de preencher os campos

Os arquivos em `D:\Versoes do Bot\logBob\hora22-53` mostram uma falha anterior ao targeting. Em várias tentativas, o cliente reporta área 1024×749; o bot pede 1024×768; depois de `SetWindowPos`, continua em 1024×749. A rotina lança erro de tamanho e não registra captura da tela, localização de âncora ou clique nos campos. Portanto, a reclamação de que “não preenche nada” é explicada pelo bloqueio preventivo durante o redimensionamento.

O mesmo resultado aparece no PID 6708/HWND 3474210, em novos clientes PID 6404/HWND 590686 e PID 5096/HWND 1508150, e novamente no PID 5320/HWND 1049472. Isso aponta para uma limitação de geometria comum ao ambiente, não para um campo específico ou uma conta. Os logs dessa pasta não registram o tamanho físico do monitor nem o retângulo da janela e da área útil, então não provam que o limite 1024×749 veio diretamente do monitor 1366×768.

O supervisor repete a mesma falha com espera crescente de 1, 2, 4, 8, 16 e 32 segundos, mantendo os clientes abertos. A sequência não chega às credenciais. A correção passa a aceitar altura cliente menor quando a largura é de pelo menos 1024 px, mas segue estritamente dependente da âncora visual, dos alvos dentro do quadro e das verificações de pixels dos campos. Não há retorno a coordenadas fixas.

## Alterações de recuperação

- O login aguarda a âncora por até 5 s depois de um redimensionamento ou quando a área cliente está em 1024×768.
- Se a âncora não aparecer, não usa coordenadas fixas nem envia texto.
- Se a âncora aparecer, mas a confirmação visual não mostrar o campo esperado atualizado e o outro campo preservado, a tentativa é interrompida sem confirmar o formulário. Se isso acontecer na verificação final, a senha pode já estar digitada no campo, mas OK não é acionado e ela não é submetida ao servidor.
- Nesses casos, o supervisor libera a janela (sem PIN) e tenta novamente no mesmo cliente com espera crescente de 1, 2, 4, 8, 16 e 32 segundos. O redimensionamento só ocorre no primeiro cliente da sequência — uma vez ajustado, o processo mantém o tamanho.
- Os registros identificam conta, PID, HWND, número da recuperação e motivo. As credenciais não são incluídas.
- A rotina não altera o modo de vídeo do Windows nem encerra outras instâncias do jogo.
- Após a tentativa de redimensionamento, registra também o retângulo externo do HWND, os limites do monitor e da área útil e o estado maximizado. Esses dados ajudam a explicar uma próxima limitação vertical.

## Estado da validação — 05/10/2026

- **VM em 1366×768:** o usuário testou a alteração e informou que o login funcionou. Não foram anexados logs ou capturas dessa execução; o resultado está registrado como validação manual informada pelo usuário.
- **Máquina do amigo:** ainda pendente. Os logs `hora22-53` são anteriores à alteração que permite continuar com altura menor sob ancoragem visual; eles registram o bloqueio em 1024×749 antes do primeiro clique.
- **Encerramento desta rodada:** não houve nova execução do jogo pelo assistente. A próxima evidência necessária é o amigo testar uma versão que contenha a alteração e enviar os logs resultantes.
