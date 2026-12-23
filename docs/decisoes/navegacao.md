# Navegação — o porquê medido

## A FAY PRECISAVA DO PONTO EXATO (25/08/2026)

Relato com print. O bot parava em `Stone City [180,-516]` — uns 2 passos antes do
ponto — e clicava no **White Eagle** que estava no caminho.

> *"Ele está parando nessa posição da imagem e clicando no White Eagle, não sei
> por quê. Daí ele desce da montaria, não faz nada, fica um pouco parado, volta
> para a montaria, abre o Surroundings, filtra pela Fay, clica e anda 2 passos
> até ela. Não deveria existir isso, deveria ir para a coordenada 178,-517, que é
> a configurada como coordenada onde pode clicar na Fay e abrir ela."*

### O encadeamento, lido no código

```
auto-path para ~2 passos antes da Fay
  -> falar_com_npc clica no ponto GENÉRICO de NPC -> acerta o White Eagle
  -> diálogo não abre, viajar_para_ghost_din_woods devolve False
  -> a rotina conclui "não estou em Stone City" e USA O ITEM DE RETORNO
       -> desmonta, usa (já está em Stone City: nada acontece), remonta
  -> tenta de novo: Surroundings -> Fay -> os 2 passos que faltavam -> funciona
```

Os dois passos "a mais" que o usuário via na segunda tentativa são a prova: o
auto-path para PERTO, não no ponto.

### O vendedor já tinha aprendido isso

`travel_to_vendor` anda até `POSICAO_DO_VENDEDOR` com `PRECISAO_NO_PONTO_DO
_VENDEDOR = 0.7` e **se recusa a clicar de fora**:

> *"NÃO vou clicar no NPC de fora do ponto: o clique cairia no chão e o
> personagem andaria, piorando a tentativa seguinte."*

A Fay tinha a coordenada — `POSICAO_DA_FAY = (178, -518)`, em `mapa_bc` desde
sempre — e **a produção não a usava**: só a ferramenta de amostragem e os testes.
Faltava o passo de encostar nela.

### O que ficou

1. `_encostar_na_fay()` anda os últimos passos até `POSICAO_DA_FAY` e **recusa o
   clique** se não conseguir.
2. A precisão é **1.5**, não 0.7. A constante diz `-518` e o usuário falou em
   `-517`; uma unidade que ninguém remediu. 1,5 aceita as duas células e as
   vizinhas. Apertar antes de remedir transformaria um erro de uma unidade em run
   travada. O `14-INSTRUMENTAR-CLIQUE` tem o alvo `fay` para fechar isso.
3. **O item de retorno passou a depender da POSIÇÃO**, não da falha do clique.
   Estando em Stone City, falhar na Fay manda tentar de novo — não gastar item
   para viajar até onde já se está.

### Fechado em 27/10/2026: o ponto é (178, -517), precisão 0

O "-518 contra -517" do item 2 acima foi remedido pelo log (24-27/10), contando o
clique no ponto padrão de NPC a partir de cada posição final:

| parou em | diálogo abriu |
|---|---|
| (178, -518) -- EM CIMA da Fay | **0 de 6** (4 a 9 cliques perdidos, viagem refeita) |
| (178, -517) | 15 de 16 |
| (179, -517) | 5 de 5 |

`(178, -518)` é onde a Fay ESTÁ (o painel promete isso), não onde se fala com
ela. O raio de 1,5 contém o próprio NPC, e era lá que o ajuste pelo minimapa
parava quando o painel largava em `(180, -511)`. Agora
`stone_city.PONTO_DE_FALAR_COM_A_FAY = (178, -517)` com precisão **0** -- a
mesma relação da entrada da BC (uma unidade ao lado do Skull Herald, precisão
0). Vale para a BC e para a HH, que usam a mesma constante.

### E isto responde a escala, de graça

A barra de título do print mostra `Stone City [180,-516]` e o ponto configurado é
`(178,-518)`. **A coordenada da interface do jogo e a do bot estão no mesmo
espaço** — o que enfraquece a hipótese de escala que eu tinha levantado para o
loop do Surroundings. A causa daquele loop continua em aberto, e é por isso que
`CONFIRMAR_CHEGADA_POR_COORDENADA` segue desligado com a distância indo para o
log: a medição decide, não a hipótese.

---

## NUNCA A PÉ DENTRO DA CAVE (25/08/2026)

Regra do usuário, palavra por palavra:

> *"Nunca deve seguir a pé dentro da cave, é algo que precisa estar documentado
> inclusive, pois ir até o last boss depende de ter a montaria e estar usando
> ela."*

**O código fazia o contrário, e com justificativa escrita.** O portão
`garantir_montaria_para_andar` documentava:

> *"Devolve False -- e aí quem chama anda a pé mesmo assim... A alternativa a
> andar a pé não é andar montado, é ficar PARADO -- e parado com o trem de mobs
> da cave em cima o personagem morre."*

E os três trechos de dentro da cave — `atravessar a cave`, `travessia até o
altar`, `ir até os guardas` — **ignoravam o retorno**.

O raciocínio antigo parecia certo e estava incompleto: ele comparava "a pé"
com "parado" e concluía que a pé era menos pior. Faltava a terceira opção, que é
a que existe de verdade: **insistir na montaria até ela subir**. E faltava o
fato que o usuário trouxe — **a pé ele não chega no boss**. Ou seja, andar a pé
não é "chegar mais devagar", é gastar a travessia inteira para falhar no fim.

### O mecanismo, e por que ele quase nunca dá uma volta

> *"Até então nunca falhou a montaria durante os testes... o máximo que vai ter
> que fazer é ler o ponteiro da montaria e ver se ativo; se não, clica de novo,
> já deve resolver. Subir na montaria pode levar 1 a 3 segundos, porque depende
> da montaria."*

O portão lê o ponteiro, espera, e clica de novo se não subiu. Não desiste. A
partir de `CICLOS_ANTES_DE_GRITAR = 5` (~30 s) passa a sair `ERROR` por ciclo —
o laço continua, o que muda é que o problema deixa de ser silencioso.

O único caso em que ele desiste é **tecla não configurada**: aí não há o que
acionar, e insistir seria clicar no nada para sempre.

### O defeito que apareceu junto

`INTERVALO_REMONTAR` era **1,50 s** — *menos* que o tempo de montar. A tecla é
interruptor, então o segundo toque caía DENTRO da subida da montaria mais lenta
e desmontava quem estava montando. O sintoma é indistinguível de "a montaria não
funciona": o bot aperta, aperta de novo, e continua a pé.

Agora são **3,0 s**, que é o teto da medição do usuário.

---

## FORA DA CAVE SÓ DESMONTA POR PET INATIVO (25/08/2026)

> *"Fora da cave BC ele só vai sair da mount caso o pet não esteja ativo; de
> resto, alimentar o PET, usar qualquer coisa que dependa tirar a montaria vai
> ser feito naquele momento que entra na cave, que começa se curando e vai
> fazendo o resto das coisas."*

O sintoma: em Stone City, indo ao vendedor e à Fay, o bot descia da montaria no
meio do caminho para curar, buffar ou alimentar. Cada desmonte custa a descida,
a ação e a remontagem, com o intervalo da tecla no meio.

**A exceção do pet é a certa:** entrar sem pet significa invocar lá dentro, e lá
dentro parar para invocar é parar com o trem de mobs em cima.

**"Não sei onde estou" não bloqueia.** `posicao_esta_fora_da_cave` só afirma
`True` quando a coordenada PROVA que está fora; sem leitura ela responde `False`
e a ação passa. É a direção segura: não curar dentro da cave mata o personagem,
e um desmonte a mais fora dela custa alguns segundos.

---

## OS CRONÔMETROS COMEÇAM NA MONTARIA (25/08/2026)

> *"Os timers de Tempo do 'estatísticas BC' hoje começam a contar a partir do
> momento que entrou; vamos mudar, vamos contar a partir do momento que terminar
> esse processo inicial — se cura, usa as skill, dá comida ao pet e afins; aí no
> momento que ativar a montaria novamente para andar, você começa a contagem."*

Ficam de fora da conta: a disputa da entrada (que já estava fora) e agora
também curar, buffar, invocar e alimentar. O tempo medido passa a ser o da RUN,
não o do preparo.

**Começa mesmo que o preparo falhe.** Amarrar a contagem ao sucesso faria a run
com problema sumir das estatísticas — e é justamente ela que interessa olhar.

**Consequência a esperar:** os tempos ficam alguns segundos menores que os
históricos. A comparação com runs anteriores fica torta por uma sessão.

---

## A GRADE DA COMIDA DO PET É FIXA (25/08/2026)

> *"É importante que a comida do pet só seja depois do tempo estipulado. Caso
> esteja fora da cave e passar o tempo, você alimenta na próxima vez que entrar,
> mas já vai contando para o próximo uso, para não dar tempos errados... por
> exemplo, se configurar a cada 50 minutos tem que alimentar 28,8 vezes por
> dia."*

E o motivo: *"para o pet no jogo o tempo vai passando e vai gastando a fome dele;
se chega a 0 ele automaticamente some."*

    intervalo 50 min, venceu 10:00, o bot só conseguiu alimentar 10:12

        ancorado na REFEIÇÃO   -> próxima 11:02   (escorregou 12 min)
        ancorado no VENCIMENTO -> próxima 10:50   (a grade não se move)

Doze minutos por atraso viram refeições a menos ao longo do dia — e o pet some
por fome. A grade é fixa: o atraso encurta AQUELA refeição, não desloca as
seguintes.

**Sem fila:** atraso maior que um intervalo inteiro re-ancora no presente. A
barra de comida tem teto (100, e cada ração dá 5), então refeições em dívida
seriam ração jogada fora.

**Persistida** em `PetConfig.proxima_comida_em`, pelo mesmo motivo que
`last_hwnd`/`last_pid`: sem isso a grade nasce de novo a cada restart.

---

## O AUTO-PATH DO SURROUNDINGS É CONFIRMADO POR COORDENADA (25/08/2026)

> *"Ao ir até a Fay em Stone City inclusive está clicando fora e indo para o
> lugar levemente errado, sendo que se deixa o auto path do Surroundings ele já
> para no lugar correto."*

**A primeira hipótese estava errada e foi derrubada pelo usuário:** eu apontei o
clique DIREITO no NPC como causa. Ele corrigiu — *"só anda com o botão esquerdo,
mas caso clique com o botão direito no minimapa ele anda, então tem essa
diferença"*.

**A causa real é o clique ESQUERDO no painel.** O ponto vem de
`_pontos("surroundings")`: acha o template do painel (limiar **0,80**, e
`find_template` devolve o **centro** do match) e soma um deslocamento fixo de
**(-97, +99)**. A 99 px de distância, um match alguns pixels deslocado põe o
clique fora da linha do resultado — e clique esquerdo fora do painel é ANDAR.

**E a verificação antiga não pegava isso:** ela esperava a POSIÇÃO MUDAR. Clique
errado no chão também muda a posição. Ela não sabia distinguir auto-path de
clique perdido.

### O conserto que eu tentei REPROVOU em produção, no mesmo dia

Eu troquei a confirmação para a coordenada do painel e mandei reabrir o painel
quando o personagem parava longe. Reprovou em horas:

> *"As aberturas do Surroundings começaram a ser constantes, principalmente na
> hora de ir para a Fay, aí fica entrando em loop e andando para lugar errado;
> nesse sentido as verificações estavam melhor antes."*

**A causa é uma escala que eu não conferi.** `Memory._coord` lê a posição e
DIVIDE POR 20 (`raw / 20.0`); o `[x,y]` do painel vem do TEXTO da interface.
Ninguém nunca provou que os dois números vivem no mesmo espaço — e se não vivem,
a distância nunca fecha, toda chegada é julgada "longe", e cada reabertura é mais
um clique com chance de cair fora do painel e mandar o personagem andar.

O código anterior nunca tropeçou nisso porque usava a coordenada **só como
atalho** ("cheguei perto, paro de esperar"), nunca como veredito. Quem encerrava
a espera era "parou de andar" — critério que não depende de escala nenhuma.

**A lição, e ela é a regra do projeto:** eu construí uma decisão em cima de uma
suposição não medida, e a suposição estava errada. O mesmo erro que o
`alvo-o-que-esta-medido.md` registra quatro vezes.

### O que ficou

`CONFIRMAR_CHEGADA_POR_COORDENADA = False`. A espera volta a sair por "parou de
andar", e a coordenada vira **medição**: a cada chegada sai no log a posição em
que o personagem parou e o que o painel prometeu. Se ao longo de algumas runs a
distância aparecer consistentemente pequena, os dois espaços são o mesmo e o
interruptor pode ligar — com número atrás, dessa vez.

**O minimapa foi considerado como atalho e recusado.** O usuário: *"entre
velocidade e precisão eu prefiro precisão, mesmo que custe alguns milésimos a
mais"*. O `CLAUDE.md` já tem regra medida de que repetir clique no minimapa
perde precisão, e a precisão de salto curto nunca foi medida.


# Navegação, rota e tempos — decisões e medições

> Recortado do `CLAUDE.md` em 14/08/2026, **verbatim**. O
> `CLAUDE.md` guarda a REGRA em uma ou duas linhas e aponta para cá; aqui
> fica a MEDIÇÃO que sustenta cada uma. Leia antes de mexer nesta área —
> quase toda decisão aqui já foi tentada do outro jeito e reprovou.

- **Antes de clicar no Altar Stone, o bot encosta EXATO em (218,45) — e se não
  encostar, NÃO CLICA.** A rota termina aceitando `TRICKY_TOLERANCE` (8 unidades)
  no Secret Altar — pirâmide apertada, exigir folga por waypoint travaria. Mas as
  coordenadas do clique no `altar_npc` foram medidas COM o personagem exatamente
  em (218,45). Em `routine._do_entrar_no_covil`, DEPOIS de o pré-requisito de
  posição (8u) confirmar, `_encostar_exato_no_patamar()` dá o último passo com
  `mapa_bc.PRECISAO_NO_PATAMAR_DO_ALTAR` (0.9, < 1 ⇒ no espaço inteiro só a
  célula exata passa), com `goto` ao vivo no minimapa (escala 1.7 px/unid.).
  - **A constante mora em `mapa_bc`** porque os DOIS lados a leem: quem anda até
    o ponto (`routine`) e quem confere antes de clicar
    (`ui_service.entrar_no_covil_do_boss`). Dois números escolhidos à parte foi o
    que travou a run no incidente da tolerância 3.
  - **"Parou" não é "chegou".** `_encostar_exato_no_patamar` só devolve True
    quando a LEITURA DE POSIÇÃO bate. O `wait_until_still` serve só para
    esperar: ele devolve True em duas condições, e uma delas é apenas "a posição
    parou de mudar" — parar em qualquer lugar contava como ter chegado. Medido
    no log de dev, era assim que o ajuste terminava em (217,45)/(216,45), do
    outro lado do alvo ("dentro" do Altar Stone), sem avisar: nos 3 casos em que
    o clique saiu de fora do ponto o aviso de falha não apareceu.
  - **Evidência que sustenta o portão** (`logs/dev/blazes-dev.jsonl`): das
    tentativas que abriram o diálogo, TODAS tinham o personagem exatamente em
    (218,45); das 11 fora do ponto, ZERO abriram. Estar exato **não basta** (26
    falhas no ponto certo, taxa de ~13%) — a causa restante é oclusão por mob na
    frente da pedra —, mas fora do ponto não se tenta: clicar de fora só gasta a
    tentativa do ciclo.
  - **Orçamento do ajuste:** `TENTATIVAS_DE_ENCOSTAR_NO_ALTAR = 6` ×
    `SEGUNDOS_POR_TENTATIVA_NO_ALTAR = 3.0` (era 4 × 8 s = até 32 s). O passo
    real é de 1 a 2 unidades, medido em 1 a 2 s.
  - **View Reset só quando o personagem andou:** `entrar_no_covil_do_boss` recebe
    `forcar_visao` (padrão True) e a rotina passa `forcar_visao=andou`, comparando
    a posição com a do clique anterior. Parado, a câmera não se mexe, e o reset
    custava um clique mais a espera em cada volta do ciclo — tempo em que o mob
    que engoliu o clique continua na frente da pedra.
- **Otimização de tempos FORA da cave — "onde havia espera cega, agora se
  PERGUNTA".** Medido no `logs/dev/blazes-dev.jsonl` (4034 registros): a fase
  `ENTRAR` gasta **478 s de mediana**, contra ~300 s da run inteira depois dela;
  dentro dela, **167 de 272 cliques direitos (61%) não abriam o diálogo** e cada
  um consumia um ciclo. A cadência NÃO era o problema —
  `ESPERA_ENTRE_TENTATIVAS` já era 0,05 s e o ciclo já rodava a ~1 s.
  - **O log de dev ganhou MILISSEGUNDOS** (`log_json.py`, `record.msecs`). Sem
    eles o `ts` era `20:02:52` e nada abaixo de 1 s podia ser medido — as
    esperas em questão são de 0,05 a 0,9 s e todas apareciam como "1,00s". É
    pré-requisito de medição, não capricho.
  - **O teto da espera do diálogo APRENDE** (`ui_service.limite_da_espera_do_dialogo`).
    Era `LIMITE_DA_ESPERA_DO_DIALOGO = 0.35` fixo; um teto fixo erra dos dois
    lados (curto joga fora tentativa boa, longo paga o teto inteiro em toda
    tentativa que nunca ia abrir) e o valor certo depende da máquina e de
    quantos clientes estão abertos. Agora começa **permissivo** (0,90 s) e
    aperta conforme as aberturas reais são cronometradas, ficando 1,6× acima da
    pior vista, entre 0,35 e 1,20 s. `_esperar_o_dialogo` cronometra cada
    abertura e loga a demora e o teto seguinte.
  - **Surroundings: as duas esperas cegas viraram pergunta.** Fechar o painel
    confere `_pontos("surroundings") is None` (medido: 0,00-0,16 s contra 0,20 s
    sempre); clicar no resultado espera a POSIÇÃO MUDAR — o clique põe o
    pathfinding para trabalhar, e isso é leitura de memória. De quebra, o
    clique que cai no vazio agora aparece no log.
  - **A hipótese do teto do diálogo foi CONFIRMADA na run seguinte**, com os
    milissegundos ligados: as aberturas reais medidas foram **354, 458, 356 e
    283 ms** — três das quatro estavam ACIMA do teto fixo de 350 ms e eram
    jogadas fora por impaciência. O log agora conta a história:
    `Diálogo abriu em 354 ms (teto era 1300 ms; próximo teto 566 ms)`.
  - **A lição "o leitor de arredores não funciona neste cliente" atravessa as
    runs.** `surroundings_first()` não responde nesta build — medido. O bot já
    aprendia isso e parava de esperar, mas o contador vivia na instância do
    `UIService`, que nasce de novo a cada run: **a mesma lição era paga outra
    vez toda run**, 1,5 s por busca até reaprender (3,0 s por run). Agora mora
    em `_BUSCAS_SEM_LEITURA`, por hwnd, no módulo. Uma leitura boa a qualquer
    momento zera a contagem.
  - **`ESPERA_CEGA_DO_RESULTADO` caiu de 0,9 para 0,45 s**, e só porque agora
    existe REDE: `ir_para_resultado` confere se o personagem saiu do lugar. Sem
    ela, encurtar seria trocar tempo por risco — clicar numa lista que ainda
    mostra o resultado ANTERIOR manda o personagem para outro lugar em silêncio.
  - **Teleporte do vendedor: 6,0 s cegos → sai no salto de posição.** A
    confirmação já era `distancia(antes, depois) >= SALTO_QUE_CONFIRMA`; agora o
    laço sai no instante em que o salto acontece. Medido: **4,5 s por venda**
    quando o teleporte leva 1,5 s. O teto de 6 s continua e só é pago quando o
    teleporte realmente não acontece, que é quando se quer certeza.
- **O zoom do minimapa é padronizado antes de usar o minimapa** (`zoom_do_minimapa.padronizar`; até 02/11/2026 era só a cada run, e a venda ao iniciar na cidade passava sem). Chamam: início da run, `follow_path`, `retorno_ao_spot.voltar` (que também atende o APP e a Fada) e `ColeiraDoPCP.recolher`; os cliques do executor do APP não passam por ele. Validade de 10 min por janela (`VALIDADE_DO_RESET`, decisão do usuário, não medição): dentro dela não repete os 7 cliques.
  São **cinco níveis** (padrão no meio, 2 de aproximar, 2 de afastar) e os botões
  **param no batente** — `minimap_zoom_out` em (995,126) e `minimap_zoom_in` em
  (995,100), do canto superior direito. Por isso não é preciso LER o zoom atual:
  encosta no batente (5 cliques out, sendo o 5º folga para um clique engolido) e
  volta 2. Custa 0,35 s por run.
  - **Padrão, e NÃO zoom-out máximo**, e o motivo é duro: `zones.MINIMAP_SCALE =
    1.7` px/unidade foi medido com o jogo no zoom em que ele abre, porque esses
    botões nunca tinham sido usados pelo bot. Toda a navegação sai daí
    (`ALCANCE_DO_MINIMAPA` = 30/1,7 ≈ 17,6 unidades por clique). Em outro zoom a
    escala é outra e **todo clique de movimento passa do alvo — sem erro e sem
    aparecer no log**.
  - Zoom-out máximo poderia ser melhor (mais unidades por clique = menos cliques
    por trajeto), mas exige remedir a escala, e errar ali quebra o movimento em
    todo lugar de uma vez.
- **O teleporte da Fay tem teto de 3 s e sai no instante em que confirma**
  (`ui_service.TETO_DO_TELEPORTE_DA_FAY`, `_esperar_o_teleporte`). Era
  `ctx.tick(4.0)` CEGO, com o comentário "tempo do teleporte". Medido no log de
  dev de 13/08/2026:
  ```
  02:52:31.422  Clicando no link em (305, 591)
  02:52:37.547  Teleportado; local agora: Ghost Din Woods   <- 6,1 s depois
  02:52:37.589  Abrindo o painel de arredores               <- 40 ms depois
  ```
  O painel de arredores abre IMEDIATAMENTE — a demora inteira era espera, não
  trabalho. Mesma regra do teleporte do vendedor e do painel: **onde havia
  espera cega, agora se PERGUNTA.**
  - **A confirmação é pela COORDENADA** (`mapa_bc.x_contradiz_a_cave`): Ghost
    Din Woods é o único ponto da rotina com X acima de 500, e o campo de nome
    tem falha medida de ficar preso na área anterior.
  - **Estourar o teto NÃO muda o valor de retorno**, e isso é o cuidado que
    esta mudança exigia: quando `viajar_para_ghost_din_woods` devolve False, a
    rotina conclui "não estou em Stone City" e **usa o item de retorno** — uma
    pedra ou a recarga do token. Um teleporte de 3,5 s viraria item gasto à
    toa. Então o teto vira AVISO no log e a rotina segue; quem descobre que não
    saiu do lugar é a leitura de posição do passo seguinte, que já existe e não
    custa nada. Se o aviso aparecer com frequência, é o teto que está curto — e
    a linha traz o número para decidir, em vez de um palpite.
  - **`fechar_dialogo()` passou para DEPOIS da espera:** a troca de mapa fecha o
    diálogo sozinha, então no caminho feliz `_pontos` não acha nada e o passo
    custa só uma captura — o `tick(0.6)` de dentro nem roda. Antes era pago
    sempre, e antes ainda dos 4 s cegos.
- **A SAÍDA da cave tem UM número de precisão, e a terceira repetição do mesmo
  erro está registrada.** `mapa_bc.PRECISAO_NO_PONTO_DA_SAIDA = 0.9`, lido por
  quem ANDA (`routine._encostar_exato_na_saida`) e por quem CLICA
  (`ui_service.sair_da_cave`, passando a tolerância em vez do default de 12).
  - **Era intermitente por 0,06 unidades.** O portão antigo do `_do_sair` andava
    só quando `distancia > 8`, e `na_posicao_de_clicar` clicava com até **12**.
    O waypoint do boss (80,-406) fica a **8,06** unidades da saída (81,-398):
    parado exatamente nele o bot andava e saía; tendo derivado 1-2 unidades na
    luta — (84,-405), 7,62 — **não andava** e **clicava assim mesmo**, de um
    lugar de onde o clique não pega. Funcionava ou não conforme onde a luta do
    boss terminasse, sem nenhuma mudança de código.
  - **Medido** (`logs/dev/blazes-dev.jsonl`, 13/08/2026): personagem em
    (84,-405), clique direito em (616,326) repetido, diálogo nunca abrindo,
    `Não saí da cave (falha 2168)` e subindo — 1615 registros na fase SAIR.
  - **Falhar sem clicar é melhor que falhar clicando:** ali o clique perdido não
    custa só a tentativa, cai no chão e o personagem sai andando pelo covil do
    boss, piorando a tentativa seguinte. Sem leitura de posição, porém, segue e
    deixa o clique decidir — recusar travaria a saída num laço sem saída.
  - Travado por teste (`test_mapa_bc.py`): o 8,06, a posição real da luta caindo
    do lado errado do portão antigo, e os TRÊS pontos de clique posicional
    (altar, vendedor, saída) exigindo `0 < precisão < 1`.
- **Destravamento por VIZINHOS NA ROTA — 1 à frente + 1 atrás.** Os três
  gatilhos (rollback, parado, sem progresso) chamam a mesma manobra,
  `Navigator.destravar_pelos_vizinhos`, que reentra na rota por um waypoint
  oficial e devolve o índice ALCANÇADO (chegou no 52, a rota segue do 53).
  - **Três candidatos, todos IMEDIATOS** (`mapa_bc.vizinhos_na_rota` devolve
    `(anterior, mais_proximo, seguinte)`): o waypoint mais próximo e os dois
    colados nele **na ordem da lista** — `base-1` e `base+1`. **Nunca "o mais
    próximo entre os de índice maior"**, que foi o que custou uma run: parado em
    (205,31), a versão antiga escolhia (219,44) a 19 unidades, **pulando três
    waypoints**, quando (205,23) estava a 8. O jogo respondia no chat
    `Failed to auto-path [Secret Altar(205,31)->Secret Altar(218,43)]`. A rota
    não é um conjunto de pontos, é um **caminho**: cada trecho foi desenhado
    porque é andável a partir do anterior, e na pirâmide pular é atravessar
    parede.
  - **A referência é a posição ATUAL**, nunca o índice em que a rota achava que
    o personagem estava. Depois de um rollback os dois divergem (log: "Voltei do
    waypoint 51 para perto do 49") e é o índice que está errado.
  - **Ordem: mais próximo → seguinte → anterior.** O mais próximo primeiro
    porque, estando FORA do caminho, andar pelo caminho é impossível antes de
    voltar a ele. **No rollback, o anterior vem antes do seguinte** (o chão por
    onde o personagem acabou de passar é o comprovadamente andável); o mais
    próximo continua em primeiro.
  - **O candidato mais próximo exige chegar de verdade**
    (`TOLERANCIA_DE_VOLTA_AO_CAMINHO = 3`, contra os 8 da área). Com a tolerância
    da área ele seria um "cheguei" instantâneo: o personagem a 8,0 unidades de
    (205,23) já era dado por alcançado sem andar, e o alvo seguinte virava
    (244,23), a 40 unidades atravessando a pirâmide.
  - **A rota vai INTEIRA, com `comecar_em`** (`seguir_rota(rota, comecar_em=N)`).
    Antes a retomada passava uma FATIA (`CAMINHO_ATE_O_ALTAR[retomar:]`), e a
    fatia levava embora tudo o que estava atrás — inclusive o waypoint anterior,
    que é candidato. No log de (205,31) o anterior estava a 10 unidades e não
    existia na lista que a manobra recebeu.
  - **Estando NA ROTA, só frente.** Se o personagem está dentro da tolerância de
    um waypoint ele não está perdido — está no caminho, e o que falta é andar.
    Voltar dali era o que produzia a série de cinco, seis waypoints de ré.
  - **2 passadas × 4 s** (`PASSADAS_DO_DESTRAVAMENTO`,
    `SEGUNDOS_POR_TENTATIVA_DE_DESTRAVAR`): frente, trás, frente, trás = 16 s no
    pior caso, contra 3 × 20 s = 60 s de antes. Os 4 s têm medição: dos 18
    candidatos alcançados no log, 16 chegaram em ≤4 s; os 5 que falharam
    gastaram o orçamento inteiro (16-20 s). Usa `follow_path` direto, não `goto`
    — o `goto` tem piso de 5 s (`max_seconds=max(5.0, ...)`) e mexer nele
    mudaria todos os outros deslocamentos do bot. Não passa `rota=`, senão os
    gatilhos de travamento disparariam DENTRO da manobra, recursivamente.
  - **Trava do retrocesso** (o `precisa_avancar` foi REMOVIDO): voltar é
    permitido — proibi-lo descartava 6 das 20 chegadas bem-sucedidas do log —,
    mas não em série. Duas regras: não retroceder duas vezes para o MESMO
    waypoint (`_retrocessos_feitos`), e depois de um retrocesso bem-sucedido só
    tentar a FRENTE (`_retrocesso_bloqueado`) até a rota AVANÇAR além dele
    (`indice > _indice_do_retrocesso`). É isso que impede o deadlock que o
    `precisa_avancar` evitava — "cheguei no 1/10, a rota continua do 2/10", para
    sempre — sem proibir o retrocesso legítimo.
  - **A memória do retrocesso é POR RUN**, zerada só em `routine`
    (`nav.esquecer_retrocessos()`, no início da run). Ela ficava sendo zerada no
    começo do `follow_path`, e isso **anulava a trava inteira**: a própria
    manobra chama `follow_path` para cada candidato — cada tentativa apagava o
    que a manobra tinha acabado de gravar —, e cada volta SITUAR → ATE_O_ALTAR
    abria outro (seis num minuto no log). A trava existia e nunca valeu uma vez;
    o sintoma era o personagem andando cinco, seis waypoints de ré.
  - **Falhou tudo ⇒ devolve o controle ao SITUAR**, igual nos três gatilhos.
    Antes "sem progresso" abortava e "parado" continuava no laço; a diferença era
    acidente, não decisão. Se dois waypoints oficiais colados no personagem não
    foram alcançados em 4 tentativas, o problema não é escolha de destino.
  - **Sem limite de distância**: com 4 s por candidato, tentar de longe custa
    pouco. Há caso real de parada a 50 u de qualquer waypoint (`(380,166)`, na
    Centipede Zone) e caso real de chegada bem-sucedida a 45 u.
  O passo lateral (`_destravar`) foi **REMOVIDO DE VEZ** (pedido do usuário):
  ele andava o personagem 1-2u e impedia o detector de "sem progresso" de
  disparar o relançamento — o log ficava 40 s em `destravando 1` sem concluir.
  Chegou num waypoint oficial da rota, o trajeto natural continua do seguinte.
  Fora da cave (sem rota) não há relançamento — o laço fica reclicando o alvo e
  desiste em `travas > 6`.

  O detector de **rollback/lag** usa `houve_rollback` com
  `FOLGA_ROLLBACK = 1`: voltar até 1 índice é ruído normal de leitura; voltar
  **2+ índices** é rollback e relança (o usuário confirmou: o lag costuma
  devolver 2-3 waypoints, nunca mais de 5). O rollback relança com
  `tras_primeiro=True` (o chão por onde o personagem acabou de passar é o
  comprovadamente andável) e reconfirma a posição 0,25 s depois, ANTES de avisar
  e de agir (leitura pode pegar o personagem no meio do "pulo" do lag): se na
  releitura o rollback não se sustenta, nada acontece. **Até 27/09/2026 esta
  reconfirmação estava escrita aqui mas não no código** — a releitura não
  decidia, e 410 de 505 rollbacks da conta01 (26/09) já não existiam 0,25 s
  depois (1.382 s de manobra num dia, contra 74 s dos confirmados). Se a
  manobra não alcançar nada, o índice volta para o waypoint do rollback.

  O **círculo de offsets** e a **retomada de rota**
  (`onde_retomar`) ficaram **DESLIGADOS do fluxo** por decisão do usuário ("só
  use o cálculo dos waypoints vizinhos"). Desde 27/09/2026 o círculo mora em
  `bot/circulo_de_offsets.py` e a chamada voltou ao ponto antigo (depois de
  `destravar_pelos_vizinhos` não alcançar nada) atrás do interruptor
  `navegacao.USAR_CIRCULO_DE_OFFSETS = False`, com teste forçando-o ligado —
  antes a chamada tinha sido apagada e o código ficou sem chamador nem teste.
  O clique com conferência (`_clicar_offset_e_verificar`) ficou no
  `Navigator`: o passo de destrave da montaria também o usa. O
  círculo era a antiga "última carta" (offsets ao redor da própria posição e do
  waypoint, teto `CIRCULO_TETO_SEGUNDOS`); detalhes históricos na seção 5 do
  `NAVEGACAO.md`. A rota continua do waypoint ALCANÇADO; se nada deu, retoma do
 waypoint do rollback.


---

## 18/08/2026 — o laço do destravamento: o mesmo waypoint dezenas de vezes

Relato com foto do chat do jogo (`data/templates/entrada/erro-repeticao.png`):

    Failed to auto-path [Secret Altar(203,30)->Secret Altar(216,43)]
    Failed to auto-path [Secret Altar(203,30)->Secret Altar(216,43)]
    ... (o usuário confirmou que a foto mostra só uma parte)

O jogo dizendo, dezenas de vezes, que aquele trajeto não existe de onde o
personagem está — e o bot pedindo de novo.

### Causa 1: o orçamento medido tinha sido cortado 5,3x

| | este documento registrava | código encontrado |
|---|---|---|
| tempo por candidato | **4 s** | 1,5 s |
| passadas | **2** | 1 |

Os 4 s têm medição explícita registrada acima: *"dos 18 candidatos alcançados no
log, 16 chegaram em ≤4 s"*. O valor caiu no halvamento geral de tempos — cuja
própria regra excluía thresholds medidos — e **nem consta no
`alteracao_tempo.md`**. Pior: os comentários dentro do `navigation.py`
continuavam descrevendo 4 s e "3 candidatos x 2 passadas x 4 s = 24 s" ao lado
dos valores 1,5 e 1.

Confirmado no log de produção de 03:21: cada tentativa durou **~1,7 s** e todas
falharam; a manobra inteira gastou 5 s. Candidato que chegaria em 2-4 s era
abandonado antes de chegar.

**Restaurados para 4,0 s e 2 passadas.**

### Causa 2: não havia memória de candidato que falhou

A manobra escolhe os candidatos a partir da POSIÇÃO ATUAL. Se ela não muda, a
escolha não muda — cada nova chamada recomeçava com os mesmos três vizinhos e
pedia ao jogo o mesmo trajeto que ele já tinha recusado.

`Navigator._candidatos_que_falharam` guarda o que já foi tentado e não alcançado
**neste episódio**. Zerado quando o personagem CHEGA em algum waypoint
(`esquecer_falhas_do_episodio`) — a informação era sobre uma posição em que ele
não está mais, e mantê-la envenenaria o episódio seguinte.

Esgotada a lista inteira, a memória morre e a manobra recomeça em vez de
devolver `None` para sempre: trocar um laço por paralisia não seria conserto.

### A expansão, e a tensão que ela assume

Pedido do usuário: *"já que aquele não está funcionando é importante testar os
outros para ver se destrava e volta para o caminho dos waypoints"*.

`ALCANCE_DA_EXPANSAO = 4`: falhados os imediatos, a manobra se afasta de um em um
**NA ORDEM DA ROTA** — base+2, base-2, base+3, base-3.

**Nunca por proximidade em linha reta.** Essa é a regra que custou uma run
("a rota é um CAMINHO, e pular waypoint é atravessar parede"), e ela continua
valendo: todo candidato é waypoint da rota, e a ordem de tentativa é do mais
perto ao mais longe DENTRO DELA.

**A tensão fica registrada:** afastar-se pula waypoint intermediário, que é
exatamente o que a regra antiga proíbe. A diferença é a ordem dos fatos — no
incidente antigo o waypoint distante era escolhido DE PRIMEIRA, por estar mais
perto em linha reta; aqui ele só é tentado depois de o imediato ter falhado de
verdade, o que é informação que o bot não tinha antes.

Travado por `test_destravamento_sem_laco` (removido em 06/10/2026), com dente: sem a memória,
duas chamadas seguidas têm que pedir o MESMO trajeto.

---

## A câmera: o `set_camera` nunca escreveu na câmera (25/08/2026)

**O sintoma que o usuário relatou:** o View Reset acerta esquerda/direita, mas
cima/baixo não se ajusta nunca. E: *"eu testei setar manualmente pelo Cheat
Engine, mas não aceita, ele volta para o valor anterior e não muda nada na
tela"* — isso sobre `client.exe+D6339C`, o termômetro.

**A pergunta que nunca tinha sido feita.** `set_camera` escreve zoom/rotação/
ângulo em `resolve(ADDR_CAMERA, ...)` depois de todo View Reset, desde sempre.
`ADDR_CAMERA = 0x0116FFF4` é herança do T-R0XX/GhostBot da versão **6139**, a
câmera **não está** na lista do `core/rebase.py`, e ela **nunca tinha aparecido
no diagnóstico**. Ou seja: podia estar escrevendo em lugar nenhum desde sempre,
e ninguém teria como saber.

**Medição de 25/08 (`2-DIAGNOSTICO`, conta conta11):**

```
[câmera FORA] ângulo = 1220.339355 | esperado 956.720459 | diferença 263.618896
[câmera] ADDR_CAMERA     (0x0116fff4) -> NULO: ponteiro nulo ou fora da faixa
[câmera] ADDR_CAMERA+0x60(0x01170054) -> 0x15a0f3c8: aceitou a escrita
           rotacao = 0.0     angulo = 41.59999084472656     zoom = 300.0
```

Três coisas saem daí:

1. **O endereço de hoje está morto.** `ADDR_CAMERA` resolve NULO na 6400. Todo
   `set_camera` desde o transplante do GhostBot escreveu em lugar nenhum.
2. **O `+0x60` é medido, não chute.** O `TARGET_ID` do GhostBot é `0x0115CB20`;
   o que responde na 6400 é `0x0115CB80`. Mesmo banco de estáticos, mesmo
   deslocamento. A câmera é desse banco.
3. **`ADDR_CAMERA+0x60` tem a FORMA da câmera.** `rotacao` exatamente `0.0` (é
   o View Reset), `angulo` ~41,6 e `zoom` 300 — contra os `(380, 0, 40)` que o
   GhostBot escrevia. Mesma ordem de grandeza, mesmos três campos.

### O defeito da primeira prova: era o relógio, não o endereço

A primeira versão do diagnóstico escrevia na struct e relia o termômetro **na
instrução seguinte**. O termômetro é recalculado pelo jogo A CADA QUADRO — a
30 FPS, o quadro leva 33 ms. Ela leu o quadro ANTERIOR e imprimiu:

```
aceitou a escrita mas o termômetro NÃO mudou -- não é a câmera
```

Essa conclusão errada quase mandou o projeto automatizar as telas de Gráficos do
jogo, que é o caminho caro (abre janela na cara do usuário: *"não é bacana isso
acontecer para o usuário ver"*).

A prova de hoje **pergunta** ao termômetro a cada `PASSO_DA_PROVA_DA_CAMERA` e
sai no instante em que ele mexe (`TETO_DA_PROVA_DA_CAMERA` é aviso, não gasto),
prova os **três** campos separadamente, e separa:

| o que se vê | o que significa |
|---|---|
| o termômetro mexeu | **é a câmera** — é o caminho |
| o jogo DESFEZ o valor | campo **derivado**, como o próprio termômetro |
| o valor FICOU, termômetro parado | campo de **entrada**, mas o termômetro mede outro eixo — desempata olhando a TELA |

### O veredito (25/08, com a prova consertada)

```
[câmera] ADDR_CAMERA      (0x0116fff4) -> NULO
[câmera] ADDR_CAMERA+0x60 (0x01170054) -> 0x15a0f3c8: ESCREVE E MOVE A CÂMERA
    rotacao 0x15a0f424 = 0.0   -> 5.0    o valor FICOU, termômetro parado
    angulo  0x15a0f428 = 41.6  -> 46.6   MOVE  (termômetro 756.34 -> 738.13)
    zoom    0x15a0f42c = 300.0 -> 305.0  MOVE  (termômetro 738.13 -> 760.08)
```

**Dá para corrigir a câmera por escrita de memória**, sem tocar no mouse e sem
abrir as telas de Gráficos. O caminho (a), automatizar o Lock the View, fica
arquivado: era o caro e o feio (*"não é bacana isso acontecer para o usuário
ver"*).

A `rotacao` não mexer o termômetro **casa com o sintoma relatado**: o View Reset
já resolve esquerda/direita; o que falta é cima/baixo, que é o `angulo`.

Uma ressalva de leitura: o termômetro do zoom (`+21,9`) está contaminado pelo
`finally` que restaurou o ângulo no teste anterior — a linha de base dele já
vinha caindo. O sinal de que MOVE é sólido; a magnitude, não.

### O que ainda NÃO se sabe

**Qual é a pose certa em números.** `ANGULO_DA_CAMERA = 956.720459` é leitura do
TERMÔMETRO, não da struct. Ninguém sabe quanto valem `rotacao/angulo/zoom` com a
câmera na pose em que os cliques 3D foram medidos — os `(380, 0, 40)` são da
6139 e nunca foram conferidos na 6400.

Quem responde é o **`17-LER-CAMERA`** (`blazesbot/tools/ler_camera.py`): vigia a
struct ao vivo, imprime uma linha a cada mudança e **não escreve nada** (travado
por teste de AST). Roda-se ele, faz-se o Lock the View na mão, e a última linha
é a pose de referência.

Enquanto essa medição não existir, `set_camera` fica como está: corrigir o
endereço sem saber o valor certo trocaria uma escrita inofensiva em lugar nenhum
por uma escrita eficaz com o número errado.

**Se o termômetro é constante do JOGO ou do LUGAR.** Dois `2-DIAGNOSTICO` do
mesmo personagem, com a câmera intocada entre eles, leram `1220.339355` e
`756.339355`: **464,000000 cravados** de diferença, e a fração `.339355`
idêntica nos dois. Fração preservada com o inteiro andando em bloco não parece
ruído de interpolação.

Se quem manda for a POSIÇÃO, `ANGULO_DA_CAMERA = 956.720459` deixa de ser
constante do projeto e vira "o valor medido naquele ponto" — e todo o
`camera_no_angulo_certo` passa a comparar contra a régua errada fora dali. Contra
essa hipótese pesa a medição do usuário: andando, o termômetro oscila 0,0005 e
volta. A favor, os 464 exatos.

**O experimento:** rodar o `17-LER-CAMERA`, **não tocar na câmera**, e andar. A
ferramenta imprime termômetro, delta e posição na mesma linha justamente para
isso.

### A pose, medida (25/08/2026)

O usuário rodou o `17-LER-CAMERA`, pôs a câmera na pose em que os cliques
funcionam, e a linha foi:

```
[06:20:48] termômetro = 761.813538  (+18.385254)   posição = (78, -406)
           ADDR_CAMERA        <ponteiro nulo>
           ADDR_CAMERA+0x60   rotacao=0.000000  angulo=40.000000  zoom=300.000000
```

`POSE_DA_CAMERA = (300.0, 0.0, 40.0)`, na ordem `(zoom, rotacao, angulo)`.

**O ângulo 40 sempre esteve certo.** O `(380, 0, 40)` herdado errava só o
ZOOM -- 380 contra 300. E como toda escrita caía no `ADDR_CAMERA` morto, nem a
metade certa nem a errada chegavam ao jogo: não havia como descobrir qual era
qual.

**O termômetro lia 761,81 nesse instante, e não 956,72.** É a confirmação de
que ele não servia de régua: a câmera estava na pose CERTA e ele estava a 195
pontos do valor que o projeto tratava como alvo.

### Onde se mexe: um lugar só, e é o `.py`

`POSE_DA_CAMERA`, em `blazesbot/core/memory.py`. Trocar a tupla é tudo -- não há
chave em `config.json`, não há campo em `BotConfig`, não há nada para
sincronizar.

**A pose já passou pela config, e voltou.** Chegou a existir como
`BotConfig.camera` lido do `data/config.json`, e isso produziu na hora o
problema clássico de valor em dois lugares: o arquivo salvo do usuário trazia
`[380.0, 0.0, 40.0]` e **ganhava** do padrão do código -- corrigir o `.py` não
chegava em quem já tinha config gravado. Um lugar só é mais fácil de mexer *e*
não tem como divergir. A pose é propriedade do JOGO, como os waypoints da cave:
conta nenhuma tem câmera diferente da outra.

Duas coisas seguram isso:

1. **`test_a_pose_mora_SO_no_py`** reprova se `camera` reaparecer em
   `BotConfig` ou no `data/config.json`.
2. **A pose em uso vai para o LOG**, uma vez por sessão. Sem isso, testar uma
   pose nova é palpite -- o mesmo buraco que deixou o zoom 380 sobreviver anos.

`camera_na_pose_certa(alvo)` recebe o alvo em vez de reler a constante: é o que
deixa o diagnóstico conferir uma pose candidata sem editar o módulo.

---

**Distância: `+0x64` é a atual e `+0x68` a desejada (08/11/2026, `GameCamera.cs`
do FaustoBot).** O `CCamera::Tick` aproxima uma da outra, então escrever só
`+0x64` deixa a desejada para trás. `set_camera` grava as duas com o mesmo
valor; as poses de BC/HH/PCP não mudaram e `camera_pose` segue lendo `+0x64`.

## O painel de arredores: escala respondida, e a cadência (25/08/2026)

### A escala do `[x,y]` do painel — RESPONDIDA

Ficou aberto por dias que `Memory.position()` divide a leitura por **20** e o
`[x,y]` do painel vem do texto da UI, e que *"ninguém provou que os dois estão
na mesma escala"*. O log do seletor de endereço respondeu de graça:

```
surroundings: CANDIDATO @0x012ce33c (o candidato +0x60 respondeu e o atual não)
  -- 0x012ce2dc=None, 0x012ce33c={'nome': 'Rich Man', 'coords': (153, -493), ...}
```

E `mapa_bc.POSICAO_DO_VENDEDOR = (158, -494)`.

**Mesma escala.** A diferença de 5 unidades em x é o NPC contra o ponto onde o
personagem para para clicar nele — que é exatamente o que se espera de um
waypoint de aproximação.

De brinde, o mesmo log confirma que **o painel É legível por memória** na 6400,
pelo candidato `+0x60` (o `core/rebase.py` já escolhe sozinho). É mais um item
do inventário de `memoria-primeiro.md` pronto para migrar.

### Mas o interruptor continua desligado, e não é teimosia

`CONFIRMAR_CHEGADA_POR_COORDENADA = False`. A escala era **metade** do problema.
A outra metade é de desenho: ligado, ele transforma um ATALHO de saída ("cheguei
perto, paro de esperar") em VEREDITO ("não cheguei, reabre o painel"). Foi assim
que virou loop de aberturas na ida à Fay, com o bot andando para o lugar errado
-- *"as verificações estavam melhor antes"*.

Respondida a escala, o que falta para ligar não é medição: é redesenhar a
confirmação para que uma distância grande signifique "espero mais um pouco" e
não "abro tudo de novo".

### A cadência entre usos

Relato: *"tem vezes que fica abrindo, filtrando, clicando para dar o auto path,
aí fechando e repetindo o processo tudo bem rápido... pode ser mal visto pelo
usuário final"*.

A causa é `buscar_npc`, que retenta até 3 vezes e refaz o ciclo inteiro a cada
volta. Três quedas seguidas abrem e fecham o painel três vezes em poucos
segundos, e isso não parece alguém jogando.

`INTERVALO_ENTRE_USOS_DO_PAINEL = 2.0`, e o detalhe que importa: **a espera é o
RESTO do intervalo, não o intervalo.** Entre um uso e o seguinte costumam passar
minutos -- Fay, entrada da cave e vendedor são três usos por run -- e nesses
casos o resto é negativo e ninguém espera nada. Só a REPETIÇÃO rápida paga, que
é justamente o que fica feio de ver.

Cumprida com `ctx.tick`, não `time.sleep`: o Parar continua imediato dentro da
espera.

**Número COSMÉTICO, e é honesto dizer:** não há medição atrás dele, porque a
pergunta que ele responde não é técnica ("com que rapidez o painel pode
reabrir?") e sim de aparência ("a partir de quanto isso parece um robô?"). Está
lá para o usuário ajustar.

### CORREÇÃO de 26/08/2026: o carimbo estava no lugar errado

O relato voltou -- *"a aba surroundings tem aberto muitas vezes em sequência"* --
e a causa era esta cadência **quase nunca morder**: o carimbo saía só na
ABERTURA, então o intervalo media *abrir → abrir*. Um ciclo inteiro (abre,
filtra, clica, espera parar, fecha) passa dos 2 s, e aí a reabertura seguinte não
pagava nada.

Agora o carimbo sai em **três** pontos e vale o mais recente: abrir, clicar no
auto-path e fechar (`_marcar_uso_do_painel`).

E a cadência **não era o problema principal**. Havia mais três defeitos somados,
incluindo um laço infinito digitando dentro do campo de busca. O relato inteiro,
a medição do guarda de janela e os quatro consertos estão em
**`docs/decisoes/janela-na-frente.md`** -- leia aquele arquivo antes de mexer
aqui.


## O PORTÃO DA MONTARIA INSISTIA MUDO — 24 MINUTOS PARADOS (01/09/2026)

### O log, inteiro

Conta `conta01`, run `db7ebdace7`, 31/08/2026. Waypoint dos Gun Witch,
`(110,-406)`, `Secret Cemetery`. Linhas repetidas suprimidas:

```
23:27:42  ATE_OS_GUARDAS levou 7,0s -> GUARDAS | posição (110, -406)
23:27:43  Desmontando antes da luta de guardas
23:27:46  ALVO MORREU: Gun Witch hp=0/100   -> TAB 1 de 3
23:27:49  ALVO MORREU: Gun Witch hp=0/100   -> TAB 2 de 3
23:27:53  ALVO MORREU: Gun Witch hp=0/100   -> TAB 3 de 3
23:27:58  ALVO MORREU: Gun Witch hp=0/100   -> TAB 4 de 3
23:27:58  Cemetery Guard na mira (TAB 4: tela, match em (535, 38)).
          Largo a mira no ESC, paro de bater e AGUARDO a saída de combate.
23:28:02  A flag de combate baixou em guardas (18s). Confirmando por 2,5s.
23:28:07  Fora de combate confirmado: 2,6s contínuos com a flag baixa
23:28:07  FASE 1 concluída em 23s (92 golpes); indo direto para o boss
23:28:07  GUARDAS levou 24,4s -> ATE_O_BOSS | posição (103, -406)
23:28:07  Não estou montado; montando antes de percorrer 1 waypoint(s)
23:28:14  Não conseguiu montar em 6s          <- 453 linhas iguais a esta
23:28:39  NÃO CONSIGO MONTAR ... há 32s (5 tentativas). Continuo insistindo.
          ...                                 <- 62 vezes a MESMA frase
23:52:32  Montaria confirmada depois de 1465s insistindo
23:52:32  Percorrendo 1 waypoints (tolerância 6, teto 60s)
23:52:34  sem progresso indo para (80, -406) (distância 578)
23:52:48  Travado no waypoint 1/1, a 575 unidades. Posição (426, 53)
23:52:48  ATE_O_BOSS levou 1481,4s -> SITUAR
```

**24 minutos e 25 segundos.** E ele não se recuperou: a posição final é
`(426, 53)`, que é **Bewitcher Cave**, não o covil. A instância expirou e cuspiu
o personagem para fora — foi isso que soltou a montaria. A recuperação em
produção era SORTE, não lógica.

### O que o log prova, e que muda o desenho

**1. A fase dos guardas ENCERROU LIMPA.** "Fora de combate confirmado, 2,6 s
contínuos com a flag baixa". Então um conserto colocado no estado `GUARDAS` não
pegaria este caso: para aquele estado, deu tudo certo. A saída de combate foi um
**pisco** — o Cemetery Guard que o ESC largou às 23:27:58 voltou a engajar
depois da confirmação.

**2. O portão não lia nada.** 1465 s, 62 ciclos, e nenhuma leitura de
`in_battle`, de `dead` ou de vida. "Continuo insistindo" 62 vezes não é
diagnóstico, é a mesma frase 62 vezes. Volume de log inversamente proporcional
à informação.

**3. Havia um segundo travamento latente, pior.** O portão nunca devolve o
controle, e `_guard()` — quem detecta o personagem morto — só roda no topo do
laço principal da rotina. Personagem morto dentro do portão = tecla de montaria
apertada num cadáver **para sempre**, sem manutenção, sem poção, sem log. Nunca
foi observado porque o de cima acontece primeiro.

### Por que insistir não podia resolver

**Em batalha o jogo RECUSA a montaria.** É a mesma parede que
`ensure_dismounted` já documenta do outro lado. O portão insiste sem teto por
decisão firme e correta (`NUNCA A PÉ DENTRO DA CAVE`, 25/08/2026 — a pé não se
chega no boss), mas essa decisão pressupõe que insistir eventualmente funcione.
Contra uma condição que só um GOLPE remove, insistir é esperar para sempre.

E o `garantir_montaria_para_andar` diz, com todas as letras, que **não consulta
flag de batalha**: *"a flag fica ligada com qualquer mob por perto, demora a
baixar depois do último golpe e já foi vista presa. Consultá-la só fazia o bot
deixar de acionar a tecla em situações em que ela funcionaria."* **Isso continua
valendo e não foi revertido.** A flag NÃO decide se a tecla sai — ela continua
saindo em todo ciclo. A flag só decide **se vale a pena tirar a causa do
caminho**, e só a partir do 2º ciclo, quando o resultado já provou que o
acionamento não está pegando.

### Alternativas reprovadas

| alternativa | por que não |
|---|---|
| Consertar no estado `GUARDAS` (o que o usuário pediu primeiro) | O log prova que aquele estado encerrou limpo. Não pegaria este caso, nem a volta do altar, nem a saída pelo Skull Herald. |
| Dar teto ao portão e seguir a pé | Viola `NUNCA A PÉ DENTRO DA CAVE`. A pé não se chega no boss: seria perder a run mais tarde, depois de gastar a travessia. |
| Dar teto ao portão e abandonar o waypoint | Foi oferecido ao usuário em 01/09/2026 e **recusado**: *"deve insistir"*. O portão continua sem teto. |
| Bater em área para limpar rápido | Área acerta quem está em volta e puxa mob que não estava em combate. Troca um travamento por outro, agora em bola de neve. |
| TAB imediato depois de cada morte | Mesmo defeito: sem nome esperado, o TAB mira o mob seguinte e o golpe o puxa. Daí a pausa de 3 s do usuário. |
| Matar o Cemetery Guard sempre | A trava existe para EVITAR puxá-lo, e ela funciona. O usuário foi explícito: *"mantém o ESC, mas caso passe os segundos máximos de espera ... vai matando de 1 em 1"*. A trava só é suspensa **dentro** do destravamento. |

### O conserto

Duas peças, ligadas pela rotina porque `combat.py` já importa `navigation.py`:

* **`navigation._diagnosticar_o_portao`** — a cada ciclo lê a causa. Morto ⇒
  levanta `PersonagemMortoNoPortao` (a rotina converte em `RECUPERAR`). Em
  batalha, a partir de `CICLOS_ANTES_DE_DESTRAVAR = 2` ⇒ chama o destravamento.
  `in_battle() is None` (não sei) **não** destrava.
* **`combat.limpar_o_combate`** — mata mob a mob, um por vez, sem AoE, com
  pausa de 3 s olhando a flag depois de cada morte, teto de 60 s.

O número `CICLOS_ANTES_DE_DESTRAVAR = 2` não é arredondamento: um ciclo é
`TETO_DO_PORTAO = 6,0 s`, que já é o **dobro** da montagem mais lenta medida
(1 a 3 s, usuário, 25/08/2026). Dois ciclos dão margem para um caso raro e põem
o diagnóstico em **~13 s** contra os 1465 s do log.

Medido na simulação (`test_destravamento_do_combate` (removido em 06/10/2026), relógio falso):
1 mob ⇒ 5,6 s e **zero TAB**; 2 mobs ⇒ 11,5 s e **1 TAB**; ninguém cai ⇒ 63,1 s
e `False`, com o portão voltando a insistir.

---

## O ROLLBACK PASSA A SER MEDIDO PELO TRECHO, E NÃO PELO PONTO (03/09/2026)

**Vale para as duas caves — o conserto é em `core/rota.py`.**

`houve_rollback` perguntava *"qual waypoint está mais perto do personagem"*
quando a pergunta é *"ele foi jogado para trás"*. Numa rota que só avança as
duas coisas coincidem. Numa rota que **volta pelo mesmo corredor**, não: o mais
próximo pode ser um índice bem anterior enquanto o personagem anda, certinho, no
rumo do próximo.

O sintoma é um **loop infinito**: "voltei" → relança a navegação → o
destravamento escolhe o vizinho de trás → recruza → "voltei". A HH bateu nele
duas vezes no mesmo dia, em geometrias diferentes:

| trecho | geometria | por que o mais próximo mentia |
|---|---|---|
| 1 | (209,182) e (207,186) a **4,5** unidades — menos que a tolerância de chegada (7) | o bot cruza os dois de uma vez, o índice vai para 12, e o mais próximo continua sendo o 10 |
| 4 | (510,126) é uma **espora**: desce 19 para depois subir 33 até (509,93) | andando de 13 para 14 o personagem passa de novo pela altura do (507,107) |

Os dois pontos são **legítimos** — o bot em Lua usa os mesmos, e o `via` de cada
um é diferente: o ponto existe para virar a direção do clique no minimapa, não
para andar 4 unidades. O errado era a régua.

**A correção:** quem decide é o **trecho atual** (`distancia_ao_trecho`, do
waypoint anterior ao alvo). Estar em cima dessa reta é a definição de "estou
indo para onde mandaram", por mais perto que passe um waypoint antigo. Nos dois
casos medidos a distância ao trecho era **2,3** e **0,7** unidade, contra as 12
de `NA_ROTA` — a mesma régua que o resto do módulo já usa para separar
"escorreguei" de "saí da rota". **Número novo, nenhum.**

O rollback de verdade continua sendo pego, e o teste prova: teleporte para trás
fica **longe do trecho atual E perto de um índice bem anterior**. Precisa das
duas coisas, e o andar normal só tem a segunda.

**Uma alternativa foi proposta e REPROVADA no caminho:** "olhar o waypoint mais
avançado dentro da tolerância". Ela conserta o trecho 1 e **não** conserta o
trecho 4 — em (509,115) nenhum waypoint está dentro da tolerância 7 (o 12 a 8,2;
o 13 a 11,0; o 14 a 22). Só o segundo log mostrou isso. **Subir a folga de 1
para 2** também consertaria os dois, e foi reprovada por outro motivo: pararia
de detectar o lag de 2 waypoints, que o próprio comentário da função registra
como acontecendo.

Detalhe medido, com os trechos do log: `docs/decisoes/hh.md` §12.2.

---

## UM GANCHO POR WAYPOINT ALCANÇADO — `ao_chegar` (03/09/2026)

`seguir_rota` e `follow_path` aceitam `ao_chegar`, chamado uma vez por waypoint
alcançado, com a coordenada dele. Existe para o punhado de pontos onde a rota
precisa **parar e fazer algo** — na HH, o (232,188), onde os mobs bloqueiam a
passagem.

Três decisões dentro dele:

1. **É OPCIONAL, e o padrão é `None`.** Sem gancho o comportamento é exatamente
   o de antes — é assim que a BC não muda.
2. **VALE PARA OS ATRAVESSADOS.** O laço pode cruzar dois ou três waypoints numa
   leitura só (a montaria é rápida), e um ponto que exige parada não pode ser
   pulado por causa da velocidade. Por isso o gancho roda para
   `caminho[indice:novo]`, e não só para o último.
3. **OS CRONÔMETROS RECOMEÇAM DEPOIS DELE.** O gancho pode ficar um minuto
   matando mob, e sem isso esse minuto contaria como "parado sem progresso" — o
   próprio laço concluiria que o personagem travou e dispararia o destravamento.
   `marco`, `ultimo_progresso`, `parado_desde` e `ultima_posicao` são
   reiniciados.

---

## O DESTRAVAMENTO QUE ANDAVA ZERO — 4 MIN 10 S NUM PONTO SÓ (04/09/2026)

O usuário mandou o print do jogo com o chat repetindo

    Failed to auto-path [Happiness Hall Visitor Room(282,139)->...(282,139)]

e o personagem cercado de *Elite Blackshirt Bandit*. O log deu o resto: **~180
voltas em 4 minutos e 10 segundos**, sempre o mesmo ciclo:

    sem progresso indo para (271,137) (waypoint 22/22, distância 11)
    Navegação travada em (282,139). Vizinhos: 21 em (282,139) a 0 -> 22 a 11
    Destravando pelo waypoint 21/22 em (282,139) (tolerância 2)
    waypoint 1/1 alcançado em 0.0s | posição (282,139)      <- andou ZERO
    Cheguei no waypoint 21; a rota continua do 22
    sem progresso indo para (271,137) ...                    <- e recomeça

### Por que o laço nunca fechava

`follow_path` de um ponto **já alcançado** devolve `True` sempre, em zero
segundo, com qualquer tolerância. A manobra declarava sucesso, o chamador zerava
o contador de travas, e a situação voltava idêntica.

Três proteções existiam e **nenhuma** cobria este caso:

| proteção | por que não pegou |
|---|---|
| tolerância apertada no mais próximo (`TOLERANCIA_DE_VOLTA_AO_CAMINHO`) | resolve "quase lá"; distância **zero** passa em qualquer tolerância |
| memória de candidatos que falharam | guarda quem **falhou**, e este tem sucesso |
| contador de travas com teto | é zerado pelo sucesso falso, então nunca cresce |

A terceira é especialmente instrutiva: o módulo **já tinha** um comentário
avisando que zerar `melhor_distancia` fazia "o contador de travas NUNCA crescer,
e com isso o teto nunca disparava". O mesmo formato, num campo diferente.

### O conserto

**Candidato dentro da tolerância de chegada é descartado**, e se sobrarem zero a
manobra devolve `None` em vez de fingir. A régua do filtro é a **mesma** da
tentativa (`_tolerancia_do_candidato`, extraída para função): duas cópias dessa
conta divergiriam em silêncio, e o sintoma seria um candidato descartado com uma
régua e tentado com outra.

---

## A NAVEGAÇÃO PASSA A SABER DE COMBATE, E A FICAR PRESA TEM PRAZO (04/09/2026)

Duas faltas no mesmo ponto do laço, e a causa de fundo do episódio acima.

### O jogo prende o personagem em combate

Insistir no clique de minimapa contra um combate não anda um passo — é o
`Failed to auto-path` do chat. O remédio **já existia**: `destravar_o_combate`,
o gancho que mata mob a mob até a flag baixar.

Mas só o **portão da montaria** o chamava. E o portão só entra quando se vai
montar; ali o personagem já estava montado e andando, então ele nunca era
consultado. É o mesmo gancho, no lugar que faltava.

Regra do usuário: *"é importante não deixar ficar sem progresso, arranjar uma
forma de continuar a cave, mas sem pular a morte dos boss, pois aqui em HH,
junto com os boss, tem vários mobs que precisam ser mortos"*. **Matar é
continuar** — e por isso matar vem ANTES do teto e ANTES da manobra de vizinhos.

`in_battle() is True`, e não `not ...`: leitura ilegível não autoriza sair
batendo, que seria puxar mob por causa de uma leitura que falhou.

### Ficar preso tem prazo — `TETO_PRESO_NO_MESMO_PONTO = 30 s`

Número do usuário: *"o ideal é não ficar muito tempo parado, 30 segundos sem
fazer nada já é bastante tempo parado"*.

Ele conta só o tempo **inútil**: matar mob zera o relógio, porque matar é
progresso mesmo com o personagem parado no lugar; e o avanço da rota zera
também, para o teto valer **por ponto** e não pelo trajeto inteiro.

**O que o prazo compra não é só tempo.** Enquanto a navegação insistia,
`_do_ate_o_boss` não devolvia o controle — e sem isso o `_guard()` da rotina não
roda, então o Parar e o watchdog ficam sem resposta. Os 4 min 10 s do episódio
só terminaram porque o usuário desligou a HH na mão. Estourado o teto,
`follow_path` devolve `False` e **quem decide é a rotina**, que sabe refazer o
trecho, matar ou falhar — e que respira.


## O portão da montaria passou a DESISTIR — 06/09/2026

Até hoje ele insistia para sempre, e isso tinha medição por trás: *"nunca deve
seguir a pé dentro da cave, pois ir até o last boss depende de ter a montaria"*.
A pé não é "mais devagar", é a run perdida mais tarde.

O que essa regra não previa: **conta que não TEM montaria.** A tecla vinha
preenchida por padrão (`SPACE`), então o portão concluía que bastava insistir. Em
campo, na conta líder de um time:

```
00:11:44  Não estou montado; montando antes de atravessar o mapa até (1771, 1668)
...
00:45:18  NÃO CONSIGO MONTAR ... há 2015s (315 tentativas). Continuo insistindo.
```

**33 minutos, 315 tentativas, zero passos** — e o time inteiro parado atrás dela.

Duas mudanças, decididas pelo usuário no mesmo dia:

1. **`KeyBinds.mount` nasce VAZIA.** O padrão mentia; conta que usa montaria
   configura a tecla. Quem já tem a tecla salva no `config.json` não é afetado.
2. **`CICLOS_ANTES_DE_IR_A_PE = 20`** (~2 min): *"caso tentou mais de 20 vezes
   ativar a montaria e não foi, vai a pé mesmo"*. Vinte ciclos é tempo de sobra
   para causa passageira — recarga, mob em cima, barra na página errada.

O grito (`CICLOS_ANTES_DE_GRITAR = 5`) continua onde estava: ele é aviso, a
desistência é decisão, e um teste trava a distância entre os dois para o bot não
passar a andar a pé no primeiro soluço da montaria.

---

## O GANCHO ÚNICO PARA DUAS PERGUNTAS — E A REGRESSÃO DO BC (06/09/2026)

Em 04/09 a HH pediu que o bot **matasse** quando o trajeto ficasse sem progresso
(*"junto com os boss tem vários mobs que precisam ser mortos"*). A implementação
pôs a chamada direto no ramo de parada de `follow_path` — que é **compartilhado**
— reusando `destravar_o_combate`, o gancho que o portão da montaria já usava.

O BC herdou a decisão da HH sem ninguém pedir. O log de 06/09, fase
`ENTRAR_NO_COVIL`:

    Sem progresso indo para (242, 22) e EM BATALHA ... Matando até sair
    DESTRAVANDO (andar até (242, 22)) ...
    Desmontando antes da luta de destravar
    NÃO DESTRAVEI em 60s: 9 morte(s), 8 TAB, 176 golpes

Sessenta segundos e nove mobs, **a pé**, num corredor que era para atravessar --
violando a regra do BC de nunca sair da montaria antes do waypoint dos Gun
Witch. E ainda falhou.

### O erro de desenho, e ele não é "faltou um `if`"

Foi **reusar um gancho para duas perguntas**. Elas chamam a mesma função e
continuam sendo duas:

| gancho | pergunta | por que a resposta muda |
|---|---|---|
| `destravar_o_combate` | *"não consigo MONTAR porque estou em batalha"* | matar é a **única** saída -- o jogo recusa a montaria em combate. Universal. |
| `matar_quando_o_trajeto_trava` | *"estou montado, andando, e sem progresso"* | matar é **escolha**: na HH os mobs do caminho precisam morrer; no BC são para ignorar. |

A pergunta que separa as duas é *"existe alternativa a matar?"*. No portão da
montaria não existe; no trajeto existe -- atravessar.

### A regra que fica

**Gancho de POLÍTICA nasce desligado**, e quem quiser liga. Um gancho que já
está ligado por outro motivo não pode ser reaproveitado para uma decisão nova:
quem o ligou concordou com a pergunta antiga, não com a nova.

### A cave ficou de fora — 06/09/2026

Perguntado sobre o conflito com a regra medida da cave, o usuário respondeu:
*"mas isso é dentro da cave, APP não é cave e nunca será cave"*. Então a
desistência dos 20 toques vale **fora** da cave; lá dentro o portão continua
insistindo, porque a pé o personagem não chega no boss e a run se perde depois
de a travessia inteira já ter sido gasta.

O discriminador já existia e não precisou de nada novo: **instância não é região
do mapa-múndi**. `zona_do_local` devolve `None` para a cave e um nome de região
para qualquer lugar aberto — é a mesma pergunta que `_mover_pelo_mapa` faz para
decidir se pode clicar no mapa. Sem leitura de lugar, a resposta é "estou na
cave": manter o comportamento antigo é mais seguro que estrear o novo às cegas.

## A montaria — prosa movida de `bot/navegacao.py` (08/09/2026)

Movida verbatim quando o arquivo encostou na catraca de linhas para caber o
vigia do congelamento. Nada aqui mudou de conteúdo.

> A MONTARIA É PRÉ-REQUISITO DE ANDAR, NÃO UMA OTIMIZAÇÃO
> Tudo que este bot sabe sobre andar foi medido MONTADO: o orçamento de tempo de
> cada trecho, as tolerâncias dos waypoints, o alcance de um clique no minimapa
> (~17,6 unidades por clique) e a skill de velocidade, que afeta a montaria e não
> o personagem. A pé, o trajeto passa do dobro da duração -- e dentro da cave
> dobrar a duração é o trem de mobs alcançando.
> Por isso a montaria não é conferida "onde alguém lembrou de chamar
> ensure_mounted". Ela é conferida em DOIS lugares estruturais:
> * no PORTÃO de toda função que produz movimento -- `garantir_montaria_para_andar`
> * a cada volta do laço de deslocamento -- `_manter_montaria`
> Espalhar a checagem pelos estados da rotina garantia apenas os trechos lembrados:
> a volta da venda, o ajuste fino depois de um teleporte, o retorno para a porta
> da cave e a caminhada até os NPCs andavam a pé sem ninguém notar.
> Intervalo MÍNIMO entre dois toques na tecla da montaria. A tecla é um
> INTERRUPTOR: apertá-la de novo antes de o cliente confirmar desmonta justamente
> quem acabou de montar. Tem que ser maior que o tempo de confirmação do jogo e
> menor que o custo de seguir a pé até a checagem seguinte.
> ERA 1,50 s, E ISSO ERA MENOS QUE O TEMPO DE MONTAR. Medição do usuário em
> 25/08/2026: *"subir na montaria pode levar 1 a 3 segundos, porque depende da
> montaria; se não tiver montaria depois de 3 segundos clica de novo"*.
> Com 1,50 s o segundo toque caía DENTRO da subida da montaria mais lenta -- e a
> tecla é interruptor, então ele desmontava quem estava montando. O sintoma é
> indistinguível de "a montaria não funcionou": o bot aperta, aperta de novo, e
> continua a pé. O próprio comentário acima já advertia contra isso; o número é
> que não acompanhava.


## O passo que destrava o jogo — preventivo, e não só de resgate (16/09/2026)

> *"aquele sistema de andar 6 pixels quando o personagem não consegue ativar a
> montaria, acho que vai ser interessante usá-lo sempre que entrar nas caves
> independente do bug, seja em HH ou BC, pois eu notei que o bug do jogo sempre
> que acontece ele atrapalha tudo, seja usar a montaria, seja se curar, seja
> fazer qualquer ação, então é melhor dar uma pequena caminhada assim que entra
> na cave para que o jogo desbugue antes de fazer qualquer ação."*

O passo já existia, mas só como **resgate**: `_passo_para_destravar_a_montaria`
disparava depois de 10 s sem a montaria subir. A observação do usuário é que o
estado preso não é da montaria — é do personagem, e engole qualquer tecla:
poção, buff, invocação do pet, montaria. O remédio é o mesmo (andar), mas o
momento certo é **antes**, não depois de dez segundos de sintoma.

### O que mudou

`Navigator.destravar_ao_entrar(motivo)` — casca fina sobre o passo que já
existia, chamada como passo **0** do preparo de entrada das duas caves
(`bc.routine._do_preparar_dentro` e `hh.routine._do_preparar_dentro`), antes de curar,
buffar, invocar pet ou montar.

Ela só faz duas coisas além de delegar:

  * **zera `_ultimo_passo_de_destrave`** — a cadência de 10 s entre passos
    existe para o resgate não virar remédio no saudável; na entrada não há o que
    esperar, o passo É a primeira coisa;
  * passa `gasto = SEGUNDOS_ANTES_DE_CUTUCAR`, que é o que satisfaz o portão de
    tempo do método compartilhado.

Nada foi duplicado: mesma bússola rotativa, mesmo `PASSO_PARA_DESTRAVAR`, mesma
verificação de que o personagem realmente se moveu
(`_clicar_offset_e_verificar`, que mede a posição antes e depois). Duas cópias
seriam duas chances de só uma ser corrigida.

### Por que 6 unidades continuam seguras aqui

O passo é menor que a tolerância de chegada das duas caves — na HH,
`TOLERANCIA_DA_CHEGADA` é 12 e o gate `acabei_de_entrar` roda **antes** do
passo, então andar não muda a decisão de "acabei de entrar" nem tira o
personagem do ponto de partida.

### A constante foi renomeada

`PASSO_PARA_DESTRAVAR_A_MONTARIA` → `PASSO_PARA_DESTRAVAR`. Com dois usos o nome
antigo passou a mentir, e o log do passo deixou de falar em montaria: agora diz
*"Passo de destrave (motivo, Ns): andei 6 unidades de (x,y)"*, que é verdade nos
dois casos.

### O que NÃO foi feito

Nenhum novo número, nenhum interruptor, nenhuma configuração. O passo preventivo
custa um clique de minimapa e até `SEGUNDOS_POR_CLIQUE_CIRCULO` de observação,
uma vez por run — e a resposta dele **não decide nada**: não ter andado não
adia o preparo.

Travado por `test_passo_para_destravar_a_montaria` (removido em 06/10/2026).


## O passo da entrada é METADE do de resgate (16/09/2026)

> *"aquela mini caminhada assim que entra na cave, pode ser metade, pois
> qualquer andada já resolve, acho que 6 pixels está sendo muito"*

`PASSO_AO_ENTRAR_NA_CAVE = 3`, contra `PASSO_PARA_DESTRAVAR_A_MONTARIA = 6`.

Os dois números ficam **separados de propósito**, porque respondem perguntas
diferentes: o de resgate tira um personagem que **já está preso** (e ali pagar
por um passo maior faz sentido, porque a tentativa anterior falhou); o da
entrada só cutuca um jogo que ainda está saudável, e qualquer deslocamento
serve. O de resgate foi medido para outro problema e não muda.

O passo continua cabendo com folga dentro de tudo que importa: 3 unidades é um
sexto do alcance de um clique de minimapa (~17,6) e menos da metade da
tolerância de waypoint (7), então o personagem não sai do ponto de entrada.

## O que ainda não está explicado sobre a HH de 16/09/2026

No mesmo dia o usuário relatou: *"o ecossistema de HH estava quase perfeito e
agora começou a ter vários bugs, indo para lugar errado, não conseguindo sair"*.
A medição:

| dia | Purple morto | saiu da cave | travou na saída |
|---|---|---|---|
| 09-15 | 255 | 233 | **1** |
| 09-16 | 104 | 89 | **473** |

O padrão é sempre o mesmo: o personagem termina o último boss em (526,108), a
rota manda andar 16 unidades até (527,124), e ele **não sai do lugar** — o
`VigiaDoCongelamento` confirma (`CONGELADO em (526, 108) há 15s`). Na véspera a
saída partiu do mesmo (526,108) **50 vezes** e funcionou.

**Verificado e descartado como causa:**

  * **a rota não mudou** — `mapa_hh.py`, `core/rota.py`, `core/zones.py` e
    `core/coords.py` não têm commit desde 09-15;
  * **as constantes de navegação não mudaram** — `SEM_PROGRESSO_SEGUNDOS`,
    `INTERVALO_RECLIQUE`, `TETO_PRESO_NO_MESMO_PONTO` e as demais estão iguais;
  * **a taxa de rollback do servidor não piorou** — 10,6 por mil waypoints em
    09-15 contra 9,9 em 09-16;
  * **o clique do passo preventivo cai dentro do minimapa** — nas 8 direções da
    `BUSSOLA` o pixel fica a ~10 px do centro do widget, então ele não vaza para
    a cena 3D nem mexe na câmera;
  * **a camada de input não recusou nada** — nenhuma linha do guarda de janela;
  * **o ESC às cegas não é o gatilho** — os 60 ESC do dia são todos da BC
    (`Cemetery Guard`), a partir das 10:23, depois de o travamento começar.

**O que resta:** três mudanças entraram em produção na MESMA janela de minutos
(reinícios às 09:36 e 09:39, primeiro travamento às 09:44) — o passo preventivo
da entrada, `core/inputs.py` (`passar_o_mouse`) e `core/vision/templates.py`. A
correlação temporal não distingue entre elas, e nenhuma tem mecanismo provado
para congelar o personagem. **Se o travamento persistir, o passo preventivo é a
primeira coisa a desligar** — é a única das três no caminho de movimento da HH.

## Mapa grande com mira pela memória — a volta ao spot genérica (16-17/10/2026)

**Medido ao vivo na conta01 (conta11), spot (1161,226) em Asura Palace
Periphery / Wuhua Tribe.** Código: `core/mapa_grande.py` e
`bot/retorno_ao_spot.py`; usado por `morte.voltar_ao_ponto` (interruptor
`mapa_grande.USAR_O_MAPA_GRANDE`; reserva: o `Navigator.goto` de antes).

**O que reprovou:** o `goto` de sempre (minimapa, linha reta) saiu de dentro da
muralha circular de Wuhua Tribe para o norte e travou nela a 147 unidades
(posição (1139,371), 20 s parado). O mapa-múndi por `ZONAS` nem foi tentado: a
região não está cadastrada e o nome do lugar lido da memória disse
"Man-eater Tribe" com o jogo mostrando "Wuhua Tribe".

**O que funcionou, e os números:**
- O mapa grande (M) faz auto-path com clique direito; o jogo contorna muralha e
  portão (saiu pelo portão leste, x≈1213).
- A coordenada de mundo sob o cursor do mapa é uma std::string SSO "x,y" na
  memória que SEGUE o WM_MOUSEMOVE POSTADO (o `mmp` do RaaskiBot —
  `D:\Versoes do Bot\RaaskiBot\Descobertas`, `0049e428`). Varredura por
  diferença: 82 candidatas, 1 muda; 25,1-25,7 s; o endereço sobreviveu a troca
  de mapa (Forgotten Land -> Wuhua) no mesmo cliente. Cadeia de ponteiros:
  898 candidatas no nível 2 — não validada (exige reiniciar o cliente).
- Mira por secante: 2 passos, ~0,15 s.
- Clique recusado no pé da placa e ±8 px; aceito 8 px além (0,34 s) -> espiral.
- Spot em outro mapa: placas por modelo (9/9 em 5 mapas, 0 falso positivo),
  coordenada de cada uma pelo cursor, vai-se à mais perto do spot.
- O auto-path termina ~28 unidades antes do spot SEMPRE no mesmo ponto
  (1189,225); a reta final é minimapa encadeado (fecha em ≤2).
- Montaria (usuário): monta no começo fora de combate, não troca no caminho.
  Combate NÃO para o auto-path (usuário); lag sim. Até o 1º passo, 3 s
  (cálculo da rota — com 0,8 s o personagem "não saía"); depois, 0,8 s parado
  reemite.
- Tempos: morte + Jackstraw + 105 u = 19 s montado (30 s a pé); 532 u com
  travessia de mapa = 108,5 s pelo código de produção, 25,7 s deles na
  varredura.

**Council (16/10/2026, 2 de 4 assentos responderam):** trava por janela para o
mapa (aceito — dois scripts postando mouse no mesmo cliente deram leituras
incoerentes), validar cada leitura e revarrer (aceito), testar relogin (pendente).
Recusados: exigir janela em primeiro plano (o bot é por mensagem, em fundo),
atrasos aleatórios "anti-detecção" (sem medição).

**Meta do usuário:** abolir os 25 s da varredura — amadurecer pela telemetria e
pelos logs (ver `TAREFAS.md`).

**17/10/2026 — a telemetria (`core/aprendiz_de_rotas.py`, `data/map_telemetry.json`).**
Guarda só o que ajuda (o council apontou o nome do lugar, o texto bruto e cada
movimento do mouse como ruído): CALIBRAÇÕES da mira (pixel <-> coordenada +
escala; viram o CHUTE da próxima mira, só se forem de um destino a até 400 u e
com a mesma janela — um chute de outro mapa cairia fora da imagem e imitaria a
"borda"; "fora" com chute é reconferido sem ele), PASSAGENS usadas para chegar a
spot em outro mapa, e VOLTAS (início, alvo, chegou, segundos, quanto foi
varredura, resultado de cada trecho). Escrita atômica e com trava; nunca
levanta. É a base para decidir quando e como abolir os 25 s da varredura.

**21/10/2026 — a varredura cai de ~25 s para ~1 s (`VARREDURA_POR_ASSINATURA`).**
O que a telemetria mostrou: 11 voltas, todas chegaram; 7 pagaram varredura de
21-35 s, que foi 35-70% do tempo das voltas curtas. Medido só lendo memória
(nenhuma tecla, clique ou mapa), em 8 clientes:
- ABOLIR pela cadeia de ponteiros NÃO dá agora: nenhuma cadeia estática
  `[[exe+a]+o1]+o2` (janela 0x1000, até 2 níveis) chega à string em TODOS os 8.
- O custo da regex era o `pattern_scan_all` (página a página, em toda a
  memória), não a memória em si: ler o heap inteiro leva 0,6-1,3 s. A busca pela
  ASSINATURA da SSO (dword 15 com o anterior em 3..11, numpy) acha as MESMAS
  80-82 candidatas da regex (4/4 clientes) e todas moram em MEM_PRIVATE; a de
  produção, só no heap privado, fechou 0,6-1,1 s, idêntica à de todas as
  regiões em 8/8. O passo da diferença (dois mouses, 1 muda) não mudou.
- A regex fica de reserva: `VARREDURA_POR_ASSINATURA = False`.
- Ao vivo na conta01 (21/10/2026, 17:57-18:02): varredura 1,1-1,2 s em todas;
  147 u em 26,7 s (antes ~45 s para ~120 u) e 419 u com travessia em 64,4 s
  (antes 79-104 s para ~530 u).
- **Personagem andando durante a varredura: "2 mudaram".** As 3 varreduras com
  ele se movendo (comando anterior do usuário, nenhum clique do bot) acharam 2
  strings que mudaram entre p1 e p2; as 3 com ele parado, 1. A segunda segue a
  posição dele (não identificada — o RaaskiBot só conhece o `mmp`). Desempate:
  devolver o mouse a p1 e ficar com a que VOLTA ao valor de p1 — o cursor volta,
  a que segue o personagem não. Só roda quando há empate.
- **Leitura de placa errada levou a OUTRO mapa.** Forgotten Land tem 2 placas
  (print do usuário): "To Torn Land" à esquerda, lida (763, 739), e "To Wuhua
  Tribe" embaixo, lida (1137, 503) — nas aberturas de 18:00:45, 18:01:18 e
  18:01:41. Às 18:01:10 as MESMAS duas, a ~430 px uma da outra, leram (1051,
  611) e (1037, 607): ~a mesma coordenada, perto do personagem, com o endereço
  do cursor certo (reusado depois, leu certo). Causa mais provável: o mouse
  FÍSICO do usuário sobre a janela (ele mexia na interface; o movimento físico
  sobrescreve o postado, `core/mouse_shield.py`, e o escudo está desligado). Com
  400 x 401 u de empate, a volta foi para "To Torn Land". Correções: a placa é
  lida DUAS vezes repostando o mouse e só vale se baterem (`_ler_confirmado`);
  o log mostra o pixel de cada placa; a telemetria só grava como passagem a
  ÚLTIMA placa de uma volta que CHEGOU. Não medido ao vivo: se o mouse físico
  ficar PARADO sobre o mapa, as duas leituras podem bater no valor errado.
- **A coordenada é do MUNDO, contínua entre mapas** (21/10/2026, teste do
  usuário a 2 mapas do spot): "To Torn Land" de Forgotten Land lê (763, 739) e
  "To Forgotten Land" de Torn Land lê (782, 716) — os dois lados da mesma
  divisa; cruzando (1137, 503) de Forgotten Land, o personagem apareceu em
  Wuhua em (1146, 490). Em Torn Land (personagem em (719, 751)) a distância
  placa -> spot EMPATOU: "To Violent Wind Valley" (610, 505) 618 x "To
  Forgotten Land" (782, 716) 619, e a volta foi 3 vezes para a errada. Escolha
  nova: CUSTO = eu -> placa + placa -> spot (887 x 691; em Forgotten Land, 405
  pela de Wuhua x 969 pela de Torn Land). Linha reta: ainda pode errar num
  mapa em que a passagem certa fique atrás — é o que o aprendizado cobre.
- **O bot se alimenta do jogo** (usuário, 21/10/2026: *"conforme aparece novas
  informações, vamos entender como elas se conectam"*). O conjunto de placas
  visíveis IDENTIFICA o mapa (Torn Land: (610, 505) + (782, 716); Forgotten
  Land: (763, 739) + (1137, 503)) — sem nome de mapa, que a memória não dá
  (o "lugar" lido é a ÁREA). Numa volta que CHEGOU, cada placa cujo trecho
  seguinte já via outro conjunto (ou já mirava o spot) CRUZOU de mapa e vira
  passagem para aquele spot; a errada no caminho não muda o conjunto e não
  entra. Vista de novo, a aprendida vence o custo. Falta: aprender com a volta
  que FALHA (placa que não levou a nada) e explorar mapa sem placa conhecida.
- **O observador: o bot aprende até com o usuário andando** (21/10/2026,
  usuário: *"posso sair andando com o personagem pelas cidades e o bot vai
  registrando"*). `aprendiz_de_rotas.observar`, em todo `ctx.tick` (qualquer
  modo, inclusive online sem APP), lê a cada 0,5 s a posição e o nome do lugar
  — SÓ MEMÓRIA, nenhuma tecla ou clique. Grava `lugares` (a caixa de
  coordenadas vista em cada lugar, a cada 60 s) em `data/map_telemetry.json` e
  cada LIGAÇÃO (troca de nome: de, para, ponto de saída, de entrada e o salto)
  em `data/mundo.jsonl` — o histórico SEM LIMITE (usuário: *"salve tudo"*, uma
  semana no PC do amigo), uma linha por evento, só acrescentada; voltas,
  calibrações e passagens também vão para lá. Juntar com o de outro PC é
  concatenar. TELEPORTE NÃO É CAMINHO DO BOT (usuário): salto acima de 100 u
  (andando ~6 u por leitura, placa ~30 u) é gravado com `andando: false` e o
  planejador o ignora. Medido: a leitura custa
  0,05-0,8 ms em 8 clientes; a conta01 leu 'Torn Land' em (730, 747). Ainda NÃO
  usado para planejar a rota — primeiro juntar dado.
- **O mapa abria e a tela não via** (conta01, 21/10/2026, 22:00-22:01, em
  Wuhua a 225 u do spot). "O mapa grande não abriu (tela)" 6 vezes; o usuário
  VIU o mapa abrir, fechar e reabrir, e ficar ~30 s aberto. O `abrir` apertava
  M, o rodapé não casava, o `fechar` via "fechado" e não apertava: cada trecho
  invertia o mapa, e 3 trechos (ímpar) o deixaram ABERTO em cima do minimapa —
  a coleira do APP clicou 34 s sem o personagem sair de (1128, 449). Mais 3
  apertos o fecharam, e ele foi a pé pelo minimapa. A montaria subiu no mesmo
  minuto: as teclas chegavam, o cego era a TELA (a captura é BitBlt, que erra
  com o cliente fora de primeiro plano; o usuário mexia na interface).
  Correção: M sem confirmação é DESFEITO com outro M, e o quadro vai para
  `logs/avisos/<hora>-<hwnd>-mapa-nao-visto.png` com a nota no log (um por
  janela). Custo aceito: se o 1º M se perdeu de verdade, o 2º abre o mapa às
  cegas. Próximo passo: confirmar o mapa aberto pela MEMÓRIA (o cursor só
  segue o mouse com o mapa aberto), não pela tela.
- **Mapa aberto pela MEMÓRIA** (21/10/2026, ao vivo nas 8 contas, a pedido do
  usuário). A janela do mapa é o objeto de vtable 0xF33CC4 com o nome
  "layWorld.frmWorldMapEx" em +0x20C (existe desde que o cliente sobe; o mesmo
  a cada reabertura). Em +0x33C, um relógio que só anda com a janela sendo
  desenhada: atraso -2 a 66 ms aberto, >= 643 ms 0,6 s depois de fechar —
  limite 300 ms. `abrir`/`fechar` de produção: 32/32 iguais à tela, 0,34-0,37 s
  cada (antes, até 3 s esperando a tela); achar a janela 1,0-1,6 s, uma vez por
  PID. Reprovados: bit 0 de +0x240 (pisca) e +0x8 (sobrepõe). Num cliente o M
  não abria o mapa (a memória disse certo: fechado) — provável foco no chat; ali
  o bot NÃO desfaz o aperto, porque a leitura é confiável (o desfazer da
  correção anterior ficou só para a reserva pela tela).


## Leitura de posição no instante certo — a tolerância por cave fica livre (30/10/2026)

**Sintoma (usuário):** com `POLL_MOVIMENTO` 0,6 e `TOLERANCIA_DA_ROTA` 5 na BC
(3 na HH), em alguns waypoints o personagem para ~1 s em vez de seguir; baixar a
tolerância piorava.

**Causa medida** (`logs/dev/blazes-dev.jsonl`, 30/10/2026, conta01 na BC e
conta06 na HH): só há fluidez se uma leitura cair DENTRO do anel da
tolerância antes de o personagem chegar ao waypoint — `intervalo <= tolerância
/ velocidade`. Velocidade medida em trechos >= 15 u: conta01 p50 11,0 / p95 14,6
/ máx 15,0 u/s; conta06 p50 9,6 / máx 13,1. A 0,6 s fixos são 6,7 u por
leitura, mais que o anel. Provas no log: os tempos de chegada saem em degraus de
0,6 s (0,6 / 1,2 / 1,8 / 2,4) e a chegada é detectada a 0-2 u do waypoint com
tolerância 5 — o personagem já tinha chegado e estava parado esperando a
leitura. O mesmo vale para o re-clique no meio dos trechos longos
(`MARGEM_RECLIQUE` de 2 u são ~0,18 s).

**O que mudou:** o `ctx.tick(POLL_MOVIMENTO)` fixo do fim de `follow_path`
virou uma espera calculada: o menor entre o tempo até entrar no anel do
waypoint, o tempo até chegar à margem do trecho clicado, o que falta para o
re-clique de segurança e o próprio `POLL_MOVIMENTO` (agora TETO, para as retas).
Desconta o que a volta já gastou. Velocidade da previsão:
`VELOCIDADE_MAXIMA_MEDIDA` = 15 (teto de propósito: errar para cima custa
leituras de memória, errar para baixo devolve a parada). Piso
`PISO_DA_LEITURA` = 0,05 s (0,75 u a 15 u/s).

**O que NÃO resolve:** (1) as áreas de `AREAS_APERTADAS` e os
`WAYPOINTS_PROBLEMATICOS` têm piso `TRICKY_TOLERANCE` (8) — baixar
`TOLERANCIA_DA_ROTA` não muda nada ali; (2) se o JOGO parar o personagem fora
do anel (parede, ponto não andável), continua o "sem progresso" de 1,2 s e a
manobra dos vizinhos — o remédio aí é o waypoint, não a tolerância.

**Como conferir depois de reiniciar o bot:** a distância em que a chegada é
detectada (posição do `waypoint N/M alcançado` contra o waypoint) deve ficar
perto da tolerância, não em 0-2 u; e os tempos deixam de sair em múltiplos de
0,6 s.

**Regressão e correção (30/10/2026, 22:42-22:55, conta01 na porta da BC).** Com
tolerância 0 (porta do Skull Herald) a espera calculada caía no piso de 0,05 s:
a leitura pegava o personagem PASSANDO pela célula (1395,-635) ainda em
movimento, declarava chegada, e ele parava uma célula além (o clique do minimapa
tem erro de ±1 u: 1,7 px/u arredondado a pixel). Resultado: pingue-pongue
"Saí da coordenada" a cada ~0,5 s. Medido por hora no log de dev: com POLL 0,22
(12-16h) chegada ~0,25 s e 30-50 "Saí"/h; com POLL 0,6 (17-21h) chegada ~0,9 s
e 7-17 "Saí"/h; com a espera calculada, chegada 0,19 s e 39 "Saí" em ~10 min.
Correção: tolerância < 1 (porta, patamar do altar, saída, vendedor — os pontos
"exatos") volta a ler só a cada `POLL_MOVIMENTO`; a espera calculada vale para
as tolerâncias de rota (>= 1), onde a fluidez é o objetivo.

## `melhor_distancia` não é zerada no "sem progresso" (texto movido do código, 31/10/2026)

Movido VERBATIM de `Navigator.follow_path` para caber no teto de linhas do
`navegacao.py` (catraca de `tests/test_quality_gates_python.py`):

> NÃO zera `melhor_distancia`. Zerar aqui fazia o contador de
> travas NUNCA crescer, e com isso o teto nunca disparava:
>
>   `melhor_distancia = inf`  ->  próxima leitura: distancia < inf
>   ->  conta como progresso  ->  `travas = 0`
>
> O log mostrava o resultado: "sem progresso ... destravando 1"
> repetido de 5 em 5 segundos, quarenta segundos seguidos, sempre
> 1. O bot insistia para sempre em vez de concluir que estava
> travado de verdade e devolver o controle.
>
> Zerar é certo quando o ALVO muda (rollback, retomada) -- ali a
> distância anterior não vale mais. Aqui o alvo é o mesmo, então o
> que vale é a distância de agora: progresso passa a significar
> "ficou mais perto do que já estava".

## A trilha: cada coordenada dos trajetos da cave (31/10/2026)

Pedido do usuário: gravar cada X/Y que muda dentro da cave, num arquivo à parte,
para decidir melhorias da rota com fato real. `core/trilha.py` lê a posição a
20 Hz numa thread durante `Navigator.seguir_rota` (só quando o mapa tem
`GRAVAR_TRILHA = True` — hoje a BC; a HH é a fase 2, em `TAREFAS.md`) e grava
em `logs/trilha/AAAA-MM-DD.jsonl` só quando a coordenada muda, com os eventos
do laço (cada clique de andar, a skill de velocidade).

**Por que thread e não o laço:** o laço lê só quando precisa (até 0,6 s entre
leituras), e a parada de meio segundo no waypoint cabia inteira entre duas
leituras — o log de dev não conseguia provar onde nem por quê. Na trilha, o
intervalo entre duas linhas é o tempo parado.

**Ler:** `python -m blazesbot.tools.analisar_trilha [--conta conta01]`
(paradas por waypoint com a causa provável — `skill`, `sem clique`, `clique` —,
trechos mais lentos, último trajeto) e `--ao-vivo` para seguir a conta em tempo
real. Só aponta; quem muda rota é o usuário, com o número na mão.

## A skill de velocidade parava o personagem no meio do trecho (31/10/2026)

Queixa do usuário: na BC, em 1-2 waypoints "entre os 10 primeiros", o
personagem chega, fica 1-2 s parado e segue. Medido no log de dev (conta01,
30/10 22:28 - 31/10 00:20): dos 9 trechos de rota em que a skill de velocidade
saiu (fora o wp 1, que é largada parada), **7 ficaram bem abaixo da mediana do
mesmo waypoint** — wp 23 a 7,7 u/s contra 14,3; wp 15 a 8,4 contra 13,7; wp 28,
7, 47, 49 e covil 3 na faixa de 8,2-8,8 contra 10,5-11,2. A tecla da skill
cancela a ordem de andar, e o laço só re-clicava pelo `INTERVALO_RECLIQUE`
(1,1 s depois do último clique). O waypoint "muda" porque a recarga é de 6 min
e a skill sai 0,5 s depois de começar a andar em qualquer trecho.

**Correção:** quando `usar_se_puder` envia a tecla, `alvo_anterior = None` — o
clique de andar sai de novo na mesma volta, logo depois da tecla. **Conferir na
trilha** (`analisar_trilha`): paradas com causa `skill` devem sumir ou cair para
o tempo da animação. Se o jogo engolir o clique durante a animação, a parada
continua — e quem cobre é o re-clique por parada detectada.

## Parou no meio da rota: re-clica já (31/10/2026)

Antes, parado no meio da rota (fora do anel do waypoint e longe do fim do trecho
clicado), o laço só clicava de novo pelo `INTERVALO_RECLIQUE` (1,1 s depois do
último clique) ou pela manobra de `SEGUNDOS_PARADO_DE_VERDADE` (1,5 s). Agora,
se a posição não sai de `RUIDO_DA_POSICAO` por `PARADO_PARA_RECLICAR` (0,25 s)
depois do último clique, o clique de andar sai na hora — uma vez por parada (o
clique novo fica mais recente que o `parado_desde`). A leitura seguinte também
é antecipada para esse instante.

**O número:** montado, o trecho mais lento medido na BC fica em ~8 u/s
(30-31/10/2026), 1 u em 0,125 s; andando, o "parado" do laço dura no máximo
isso. O dobro separa parada de movimento. Vale só para rota (`rota` não-nula):
os pontos exatos (porta, patamar, saída) não têm `parado_desde` e ficam como
estavam (ver a regressão do pingue-pongue, acima). Interruptor:
`RECLICAR_AO_PARAR`. **Conferir na trilha:** a `reacao` das paradas (tempo do
personagem parar até o re-clique) deve ficar perto de 0,25-0,3 s, e o evento
`clique` traz `parou: true` quando foi este gatilho.

## O jogo ignora a troca de waypoint: re-clica no destino antigo (31/10/2026)

**Medido na trilha** (conta01, 31/10 00:39-08:31, 163 trajetos, depois de
separar os buracos do amostrador): 98 das 112 paradas reais da rota foram na
TROCA de waypoint. O bot dá o waypoint por alcançado no anel da tolerância e já
clica no próximo; às vezes o jogo ignora esse clique, o personagem termina a
ordem velha, para EM CIMA do waypoint anterior e só anda no re-clique de
segurança (~0,7 s depois). Exemplo que se repete: wp 6 (350,115) -> wp 7
(338,134), 20 de ~70 passagens, sempre clicando de (353,111). Por distância que
faltava até o destino anterior no instante da troca: 0-4 u, 0 de 463 ignorados;
4-6 u, 1,7%; 6-8 u, 4,3%. Não é direção do minimapa nem destino inandável (o
destino recusado cai sobre a reta wp6->wp7).

**Correção (decisão do usuário, "os dois"):** (1) `mapa_bc.TOLERANCIA_DA_ROTA`
5 -> 3, para a troca cair na faixa sem recusa; (2) na troca o laço guarda o
destino da ordem velha (`destino_antigo`) e antecipa a leitura da posição para
quando o personagem chegaria nele; se ele parou lá (a troca foi ignorada), o
re-clique por parada (`parou`, 0,25 s) sai logo — parada de ~0,7 s cai para
~0,3 s. Só guarda em troca REAL de waypoint (não quando `alvo_anterior` foi
zerado à força, como na skill).

**Reprovado na revisão adversarial (31/10/2026):** a 1ª versão re-clicava assim
que o personagem estava a `MARGEM_RECLIQUE` do destino antigo. Reaplicada na
trilha, isso disparava em ~60% das trocas em que o jogo ACEITOU o clique (o
personagem só passa por cima do ponto): um clique duplicado a cada 2 waypoints.
"Perto do destino antigo" não distingue "parou lá" de "passou correndo"; o
`parou` distingue.

## IR DIRETO para o relançar (texto movido do código, 31/10/2026)

Movido VERBATIM do "sem progresso" de `Navigator.follow_path`, para caber na
catraca de linhas do `navegacao.py`:

> IR DIRETO para o relançar, SEM passo lateral (pedido do
> usuário): o destravar antigo mexia o personagem 1-2u no
> lugar -- e era exatamente isso que impedia o relançar de
> disparar (o gatilho pedia posição estática, e o destravar
> nunca deixava ela ficar parada): eram 190 s de destravar
> em vão no Secret Altar. Agora, sem progresso é SÓ clique
> nos waypoints mais próximos (a retomada de rota e o
> círculo de offsets ficaram DESLIGADOS por decisão do
> usuário; o código continua no repo para reuso futuro).
> O deadlock que o `precisa_avancar` evitava (chegar num
> waypoint de trás, a rota re-apontar para o mesmo alvo
> intransponível, para sempre) agora é barrado pela TRAVA DO
> RETROCESSO dentro da manobra: volta-se uma vez, e depois só
> a frente é tentada até a rota avançar de verdade. Proibir o
> retrocesso por completo custava caro -- de 20 chegadas
> bem-sucedidas no log, 6 eram descartadas por serem de trás.

## Rota da BC alisada pela trilha (31/10/2026)

Pedido do usuário: "retas e curvas suaves, sem andar mais que o necessário",
depois de 2 runs filmadas a 0,2 s e 137 trajetos `ate_o_altar` na trilha.
59 → 50 waypoints.

**Saíram por estarem na MESMA reta dos vizinhos** (a reta vizinho-vizinho cai em
chão pisado por ≥ 15% dos trajetos, raio 1 u): (397,64), (350,115), (227,165),
(146,-38), e no Secret Altar (276,48) e (222,80). Não muda o desenho do caminho;
tira trocas de waypoint, e cada troca é uma chance de o jogo ignorar o clique.
(350,115) em especial: 8 de 41 trajetos tol-3 pararam em cima de (360,104) indo
para ele.

**(162,168) → (163,167)**: o ponto antigo nunca foi pisado (0 de 137); 13 de 41
trajetos tol-3 pararam em cima de (177,163) indo para ele.

**Os dois "V" saíram EM PROVA** — (322,156)+(312,178) e (254,-44). São os únicos
zigue-zagues de verdade da rota (o resto já anda em reta); cortá-los poupa ~18 u
e ~22 u. A reta nova NÃO passa por chão pisado: não há prova de que não tem
parede. O jogo faz auto-path até um destino alcançável, então o risco é o ponto
do clique (cortado a 17,6 u) cair dentro de obstáculo ("Failed to auto-path").
Conferir nas runs ao vivo; se travar ali, devolver os pontos.

**Não mexidos, e por quê**: os cantos que a trilha corta antes do vértice —
(311,51), (242,22), (224,-92) — estão com tolerância 8; o corte É a troca
antecipada, e mover o vértice para o canto pisado faria o corte entrar mais.

**`WAYPOINTS_EXATOS` = {(204,40)}**: degrau do Secret Altar com tolerância normal
(3) em vez de 8. Com 8 a troca saía a 7-8 u e o jogo a ignorava: 17 de 41
trajetos tol-3 pararam EM CIMA de (204,40) antes de seguir para (204,22) — a
maior perda da rota. O personagem chega a 0 u dali em todos os trajetos. As
paradas "no waypoint antigo" se concentram em 4 pontos só ((360,104),
(350,115), (177,163), (204,40)); nos outros 0, então é o lugar, não o tempo
entre cliques (5% em toda faixa de 0 a 1 s).

Ferramentas (scratchpad da sessão, não versionadas): corredor pisado,
Douglas-Peucker sobre a trilha, excesso andado por trecho.

**Resultado da prova ao vivo (31/10/2026 15:41, conta01):**
- V de (254,-44): **PAREDE.** (231,-66) direto para (282,-74) não anda; a
  conta01 ficou ~90 s presa em (231,-66), o destravamento pelos vizinhos não
  resolveu e o usuário andou na mão. O ponto voltou, com aviso no código.
- V de (322,156)+(312,178): **passa**, mas parou 0,99 s em (314,159) -- o clique
  cortado a 17,6 u caía ali. Entrou (313,160), pisado nessa run: de (332,156)
  até ele e dele até (296,164) são retas curtas, cada clique cai no waypoint.

**Onde é parede -- pelo próprio jogo (31/10/2026).** Quando o destino do clique não
é chão andável o jogo escreve no chat `Failed to auto-path [A(x,y)->B(x,y)]`. O bot
não lê o chat; a lista saiu do OCR do Windows (`Windows.Media.Ocr`) sobre os ~3100
quadros filmados das 3 runs. Na rota: `(317,158)->(300,163)` e `(300,167)->(296,163)`
-- y=163 é parede em x 296-300, enquanto y=165 é o meio da estrada (pisado em 99 de
137 trajetos). O clique no minimapa erra ±1 u, então waypoint na BORDA do chão
(296,164) faz o destino cair na parede de vez em quando. Regra: waypoint no MEIO
do chão pisado. Ajustes finos da mesma rodada (zigue-zague residual na trilha
simplificada, curvas seguidas para lados opostos): (382,76)+(373,79) -> (376,79);
(128,0) saiu (a reta (120,11)->(132,-4) passa por chão pisado em 96 trajetos);
o corte do V ganhou (309,164) e (296,164) virou (296,165). A curva de (163,167)
fica: ninguém pisou a reta, parece contorno de obstáculo.

**O rollback do corredor y=80 do Secret Altar (31/10/2026, run de 16:00).** A troca
de (258,80) para (190,80) saía a 8 u (tolerância de área apertada), em (260,73),
ainda no degrau. O cliente andou até (193,72); o servidor respondeu
`Failed to auto-path [Secret Altar(260,70)->Secret Altar(242,71)]` e puxou o
personagem de volta a (260,70) -- 7 s de caminho perdidos. O mesmo ponto aparece
na run 1 (`(259,71)`) e é o rollback histórico em (259-260,69-71). Correção:
(258,80) em `WAYPOINTS_EXATOS` (troca a 3 u, já em cima do degrau). A run
seguinte (16:06) fechou a rota em 106,8 s, sem a parada em (204,40).

**Paradas de ~0,4 s que NÃO são rota:** (376,79) e (176,163) seguem parando de vez
em quando; os prints mostram mob batendo no personagem naquele instante
("Enter Battle", Poison Aborigine perto de (177,163)) e o chat não acusa
auto-path. É agressão, não geometria.

**Saída a pé (`SAIDA_A_PE`) reprovada na mesma prova:** a espiral do Skull Herald
monta antes de clicar (regra de clicar montado), então a montaria só trocou de
lugar: boss -> fora da cave 6,8 s, contra 5,3 s montando antes de andar.

**A/B da tolerância da rota: 3 x 5 x 7 (31/10/2026, pedido do usuário).** Trocar a
constante e reiniciar o bot três vezes compararia horários diferentes (lag do
servidor, disputa, mobs). Em vez disso `mapa_bc.TOLERANCIAS_EM_TESTE = (3, 5, 7)`
troca a base a cada `JANELA_DO_RODIZIO` (10) minutos do relógio, a mesma para todas
as contas (`core.rota.tolerancia_da_rota`); a trilha grava a usada em cada
trajeto (`tol`), e `analisar_trilha` separa por ela. Critério: tempo do trajeto
`ate_o_altar`, paradas, saltos para trás (rollback) e o chat do jogo. Os pontos de
`WAYPOINTS_EXATOS` seguem a base da vez -- com 7 eles ficam quase iguais ao 8 da
área apertada, e isso também entra na comparação. Terminado o teste, a vencedora
volta a ser `TOLERANCIA_DA_ROTA` e a tupla fica vazia.

Rollback, nas palavras do usuário: é lag do jogo, acontece também fora da cave,
e passar rente a parede, árvore e afins (não andável) piora -- por isso a
escadaria do Secret Altar concentra os casos. Na trilha de 31/10 (até 16:10):
75 saltos para trás em (260,70), 58 em (200,40), 37 em (200,30); a parada depois
do salto é curta (mediana 0,1-0,4 s, máx 1,9 s), o caro é o caminho refeito (até
~10 s nos saltos de (193,72)->(260,70) e (210,79)->(270,48)).

**Resultado da 1ª rodada do A/B (31/10/2026, 17:00-22:00, conta01; amostra pequena).**
`ate_o_altar`: tol 3 -> n=4, mediana 105,8 s, 0,75 salto para trás por trajeto;
tol 5 -> n=5, 108,4 s, 3,8 saltos; tol 7 -> n=6, 104,6 s (um de 115,5 s), 4,0 saltos.
`ate_os_guardas`: 9,5 / 9,6 / 10,1 s. Os saltos de 5 e 7 caem na escada
((200,40) e (200,30)): os `WAYPOINTS_EXATOS` usavam a base da vez e com 5/7 a troca
cortava o degrau. 2ª rodada: `TOLERANCIA_DOS_EXATOS = 3` fixa e rodízio (3, 7) --
"7" passa a ser 7 no aberto com a escada em 3 (a "mista").

**Resultado da 2ª rodada (31/10 23:15 - 01/11 00:45, conta01): fica o 3.**
`ate_o_altar`: 3 -> n=6, mediana 107,3 s (105,5-109,2), 1,0 salto para trás por
trajeto; mista -> n=8, mediana 112,8 s (104,0-115,0), 2,1 saltos. Por trecho, a
mista não ganha em nenhum: a variação (15-21 s do wp 1 ao 10) é do aberto e
aparece nas duas. Os saltos seguem na escada ((199-201,42), (211,26), (236,40))
mesmo com os exatos em 3. `ate_os_guardas` 9,5 x 9,1 s e `entrar_no_covil`
8,5 x 7,6 s (n=4) -- diferença menor que a perda no altar. Nas duas rodadas o 3
teve menos rollback; `TOLERANCIAS_EM_TESTE` voltou a vazio.

**CORREÇÃO (01/11/2026): os "saltos para trás" das duas rodadas eram quase todos
PICOS DE LEITURA, não rollback.** A posição lida da memória pula para um ponto
velho por UMA amostra (~60 ms) e volta: personagem em (231,24) subindo a escada,
lê (196,45), lê (232,24). Na trilha inteira: 211 picos (179 no `ate_o_altar`),
sempre para poucos pontos -- (204,31), (197,45), (260,70), (270,48). O contador
antigo via o pico como dois saltos (ida e volta). Só com saltos que FICAM: 2ª
rodada 0 e 0 por trajeto; 1ª rodada 0,25 (3), 0,2 (5), 0,33 (7). A decisão pelo 3
se mantém só pelo tempo da 2ª rodada (107,3 x 112,8 s); na 1ª o 7 tinha sido
~1 s mais rápido. Diferença pequena, com amostra pequena. Os números de
"75 saltos em (260,70), 58 em (200,40)" acima também misturam os picos.

**Clique de andar mira EM CIMA DA ROTA (`zones.CLIQUE_NA_ROTA`, 01/11/2026).** O
clique ia em linha reta da posição até o waypoint-alvo, cortado em 17,6 u
(`destino_do_clique`). Com tolerância 8 na área apertada, (204,22) é dado por
alcançado com o personagem ainda em (204,30), no meio da escada; a reta rumo a
(242,22) cortada no alcance cai em (221,27), na lateral da escada, e o chat do
jogo responde `Failed to auto-path [Secret Altar(204,30)->Secret Altar(221,27)]`
(print do usuário; em TODO trajeto recente; 370 de 726 cliques rumo a (242,22)
saíam de y>=26). Agora `ponto_de_mira` projeta o personagem na polilinha (trechos
`indice-2..indice+1`) e anda por ela até sair do círculo de `ALCANCE_DA_MIRA`
(16 u: menor contagem de cliques fora do chão pisado entre 12-17), e o caso vira
(217,9; 22), na linha y=22 que 166 trajetos pisaram. A mira NUNCA passa do
waypoint-alvo: a 1ª versão passava, e a simulação dos revisores deu 16-20
disparos de "sem progresso" por trajeto (paradas de até 4,3 s em (290,-83) e
(258,80)) e anulava os `WAYPOINTS_EXATOS`; com a trava, 0,1 s, igual à reta. Fora
da rota (> `NA_ROTA`), rota de um ponto (`goto`) e alvo dentro do alcance: a reta
de antes. No agregado da trilha a diferença é pequena (cliques a >2 u do chão
pisado 478 -> 473): o resto é trecho em que a própria rota sai do chão pisado.
A conferir ao vivo: `Failed to auto-path` no chat e os campos `dx`/`dy` do
evento `clique` na trilha.

**Pico da posição filtrado na navegação (`core/posicao.py`, 01/11/2026).** O pico
dura 5,5 / 13,4 / 14,4 ms (laço apertado de leitura elevado, só leitura, 4
trajetos da escada; 79 mil leituras/s): a trilha a 20 Hz vê só parte deles. Ele
é posição VELHA do próprio personagem (98,6% dos 211 picos caem num ponto já
pisado 0,75-9 s antes), não alvo de clique nem outro objeto. O único consumidor
que errava de fato foi o clique de andar (34 cliques saídos de um pico); os
outros suspeitos (ajuste fino do patamar, rollback falso, pulo de índice) foram
refutados nos logs -- os casos eram rollback real. `Navigator.position` agora
relê depois de `RELEITURA_DO_PICO` (30 ms, 2x o pico mais longo) quando o salto
passa do que o personagem anda no intervalo (15 u/s + 4 u). Rollback real
sobrevive à releitura. A trilha continua crua: é ela que mede o pico. 15 dos 40
rollbacks grandes tiveram um pico no ponto de pouso 0,7-7 s antes -- o pico é a
posição que o servidor ainda segura, aviso antecipado ainda não usado.

**Freio do laço de travessia (`bc/routine.FREIO_DA_TRAVESSIA`, 01/11/2026).** `_falhar(SITUAR)` seguido de `_succeed(ATE_O_ALTAR)` zerava `consecutive_failures`, então "Falhei na travessia" nunca escalava. Medido (falhas seguidas sem chegar ao covil): Bob 3297, 1490 e 38 (76 e 164 min de vai-e-volta wp9<->wp11, HP caindo, 3 mortes); conta01 107 (a parede de 31/10) e 11. Contador próprio `_falhas_de_travessia`, zerado só pela travessia concluída ou pelo freio. 12ª falha: `prova_de_travamento` ("travessia-presa", print + janelas: parede ou enxame?). Na `FALHAS_DE_TRAVESSIA_ATE_SAIR` = 15 (TETO; acima das 11 que se resolveram sozinhas; cada falha custa 1 a 198 s): WARNING, evento `travessia-presa` no diário e `voltar_para_a_cidade()` (Guild Token/Return Charm); o SITUAR já fora da cave recomeça a run. NÃO feito: HP crítico dentro do laço ("Abortando o trajeto: HP crítico", `navegacao._manutencao_em_movimento`) volta ao laço sem curar; o freio limita o estrago, mas a cura no meio da travessia fica para outra rodada (a HH tem `_curar_em_emergencia`; promover para `bot/` exige medir). A conferir ao vivo: "FREIO DA TRAVESSIA" e `PROVA (travessia-presa)` no log.

**Skill de velocidade sem opção na tela (usuário, 01/11/2026).** "Ela sempre vai ser
usada caso a tecla esteja cadastrada em BC, HH também é feito assim, é melhor deixar
padrão." Saiu `usar_skill_de_velocidade` da tela, da ponte, do `config.py` e do
`data/config.json`; `SkillDeVelocidade.habilitada` agora é só "tem tecla". Vale em
toda cave. Quem não quiser usar deixa a tecla em branco.

**A linha reta do Secret Cemetery (usuário, 01/11/2026).** "Essa linha reta tem de ser
seguida à risca para nunca chamar esses mobs a mais; as únicas que não têm como fugir
são os Gun Witch." Os mobs não andam: quem passa no meio não os chama. Ele viu o
personagem sair da linha com o jogo em lag, e mobs vieram até o boss (run das 23:29, 6
mobs perto, o maior das 25 últimas). A trilha NÃO registrou o desvio: 400 trajetos, nenhuma
amostra a mais de 1 u de y=-406. Causa do desvio não provada. O que a trilha mostrou: uma
PARADA de ~0,6 s em (159,-406), no meio dos mobs, em 104 de 202 trajetos (78% antes da
mira): o clique para (156,-406) saía a 4 u dela e, ~0,2 s depois, vinha colado o da troca
de waypoint, que o jogo ignorava. Três mudanças: (1) saem (156,-406) e (125,-406), porque
reta não precisa de ponto no meio; (2) `zones.LINHA_EXATA`: em rota toda num mesmo x ou y,
a partir de `FOLGA_DA_LINHA` (2 u) o clique volta ao ponto da linha mais próximo, em vez de
voltar em diagonal; (3) `mapa_bc.comecar_na_linha`: retomada no meio da linha segue em
frente, sem voltar por dentro dos mobs. Lag ainda pode empurrar o personagem: o bot não
impede o lag, só volta à linha. A conferir: trilha sem parada em x 150-170, e o quadro do
próximo caso, se houver.

**A mira de 16 u é a regressão da linha reta (01/11/2026).** Usuário: "sempre rodou
perfeitamente, nunca tinha chamado mobs, começou há pouco." Por período, tempo em y=-407 no
trecho x<180: 0,1% (198 trajetos antes de `daa46bd`) contra 1,6% (203 depois), 16x; nenhuma
outra mudança nesse trecho coincide. Clique curto dá mais peso a 1 u de erro em y. Em rota toda
num mesmo x ou y, `ponto_de_mira` agora devolve o waypoint, como sempre foi, e a mira segue só
nas rotas com curva. Sem prova direta de que o 1 u a mais chamou os mobs: "Powerful Cemetery
Guard" na mira segue em ~70% das runs desde 30/10, antes e depois, então esse número não serve
de sinal. A conferir: y=-407 de volta a ~0,1%, e nenhum mob extra chegando ao boss.

**Pontos da linha pelo usuário (01/11/2026).** Ele desenhou a linha do Secret Cemetery como
(184) -> (158) -> (132) -> (104), todos em y=-406, e pediu os mesmos pontos no modo direto,
terminando em (80). Isso substitui a reta sem pontos do meio descrita acima. `comecar_na_linha`
passou a escolher o primeiro ponto à frente. A conferir na trilha: parada entre x=125 e x=165.

**Mobs da entrada do Secret Cemetery: sonda, causa em aberto (03/11/2026).** Usuário: os que
vieram são os mais próximos da entrada, e montado o ataque é rejeitado. Medido: linha em y=-406
99,97% do tempo em 268 trajetos, e nenhuma parada desde 02/11 21:37. Refutado: clique depois do
teleporte (nas 493 chegadas, nada sai entre o link e a chegada, ~1,7 s; o 1º clique no covil sai
~0,14 s depois). Sobram pet, proximidade na chegada e outra causa. `bc/sonda_da_entrada.py` (só
leitura, em thread, `SONDAR_A_ENTRADA`) loga por run quais mobs andaram, quando e onde o personagem
estava. Sem mais waypoints: pontos a cada 13-14 u colidem com o reclique de 1,1 s a ~11 u/s, e a
linha já está certa na memória.
A 1ª versão da sonda era enganosa: a mesma entrada da tabela vira outro mob (troca de mapa, mob fora
de alcance), e dava "andou" em 100% das 9 runs medidas, inclusive "Cemetery Guard (173,-417)->(83,-405)" e
"Gun Witch (219,44)->(148,-387)". Agora só conta deslocamento contínuo perto do personagem.

## 07/11/2026: "já montou?" perguntado a cada 0,25 s

`ensure_mounted` tocava a tecla, dormia `tick(1.0)` e só então lia `is_mounted()`: a montaria pronta
só era vista na grade de 1 s. Medido em 3 logs (05-07/11): de "Não estou montado; montando" a
"Montaria ativa", p50 3,3 s na `conta06` (n=937), 2,3 s na `conta01`, concentrado num degrau de
1 s; ~5 montagens por run na HH (1 no preparo, ~4 no boss). Agora são 4 leituras de 0,25 s dentro
do mesmo segundo. **Nenhuma tecla a mais**: o toque continua regido por `INTERVALO_REMONTAR` (3 s),
que NÃO foi encurtado (1,5 s desmontava, ver acima). O desmonte (`ensure_dismounted`, `tick(0.75)`)
ficou como estava: o único caso medido de poção engolida (1 de 189) saiu ~1 s depois de desmontar, e
apertar mais cedo sem medir a latência da flag aumentaria esse risco. A conferir: "Montaria ativa"
saindo em degraus de 0,25 s, sem "Não conseguiu montar" acima da linha de base.

**[ERRADO -- ver a correção logo abaixo] BC a pé da saída até a entrada: reprovada de novo, pela conta inteira (07/11/2026, pedido do usuário).**
Ideia: sem montar no boss, também não desmonta ao entrar para curar/buffar. Regra do jogo conferida
(REGRAS-DO-JOGO, 13/10): clique direito em NPC só abre o diálogo -- a espiral do Skull Herald montava por
precaução contra clique errado em MOB. O que decide é o trecho de FORA: a trilha (`logs/trilha`, 105
trajetos `ate_a_entrada` de 31/10 a 07/11) mostra que o "Leave Bewitcher Cave" deixa o personagem SEMPRE em
(1372,-417), a **220 u** da entrada (1395,-636), feitos montado em p50 27,7 s. A pé o `conta01` anda 6,4 u/s
(trilha do SAIR da HH, n=127) contra ~11,9 u/s montado: ~+15 s nesse trecho, contra ~2-3 s ganhos (montar no
boss 1,3-2,3 s + desmontar dentro ~1 s). Saldo ~12 s PIOR por run. Sair a pé e montar só fora empata (a
montaria muda de lugar, o resultado de 31/10). Diferente da HH, onde a saída deixa na porta (0,5 s).
`bc/routine.SAIDA_A_PE` segue False.

**CORREÇÃO, mesmo dia: a saída a pé da BC GANHA, e foi ligada (`SAIDA_A_PE = True`).** O parágrafo acima
partiu de premissa errada: os 220 u de (1372,-417) são o caminho depois do teleporte da FAY (105 trajetos
`ate_a_entrada` em 8 dias, só depois de venda/relogin), não o da saída. Ao vivo (conta01, 21:56:03) o "Leave"
deixou em (1395,-629), a 6 u da entrada, e `ATE_A_ENTRADA levou 0.0s`; mesmo assim o bot montou FORA para 1
waypoint ("montando antes de percorrer 1 waypoint(s)", 21:56:06) e, ao entrar, desmontou para curar
(PREPARAR_DENTRO 11,3 s com o desmonte, 21:51:58). Conta: montar no boss 1,3-2,3 s + montar fora + desmontar
dentro ~1 s, contra ~0,55 s a mais a pé nos ~8 u até o Skull Herald. A exigência de montaria desliga do SAIR
até entrar de novo (espiral incluída: clique direito em NPC só abre o diálogo); a venda (viagem à cidade), o
SITUAR e o preparo de dentro religam. A conferir: "Vou a pé" no SAIR e na porta, nenhum "Desmontando para
curar depois de entrar" e PREPARAR_DENTRO do conta01 abaixo de 11,3 s; espiral sem clique em mob.

## Volta ao spot pelo caminho do jogo (`uiWorldMap_AutoWalk`), aprendendo (15/11/2026)

Medido ao vivo na conta10 (Cloud Island, sonda `comando`): o
`uiWorldMap_AutoWalk(continente, x, y)` pelo ClientGate fez o trecho do ponto de
renascer ao spot (104 u em linha reta) em ~26 s, ida e volta, a ~7 u/s pelo
caminho do próprio jogo. A rota segura (9 waypoints pelo minimapa) leva 41-44 s
no mesmo trecho. O AutoWalk não desvia de mobs.

Escolha do usuário: "AutoWalk, aprendendo". `retorno_ao_spot._pelo_autowalk`
roda antes da rota segura (`VOLTA_PELO_AUTOWALK`):
- chegou: fim; parou perto: a reta final de sempre; comando que não sai ou
  personagem que não anda em `PARTIDA` (3 s): rota segura na hora;
- luta (depois de começar a andar) ou morte no caminho: o AutoWalk daquela
  conta fica suspenso por `AUTOWALK_SUSPENSO_POR` (2 h, não medido; a janela
  das mortes seguidas) em `data/autowalk_suspenso.json`;
- usa no máximo metade do teto da volta.

Validar no log: "pelo caminho do jogo (AutoWalk)", "no AutoWalk — rota segura
nas próximas" e a duração em "DIAG: RETORNO ok em".

## 21/11/2026 - chegada do altar: o 1º waypoint do covil já conta como alcançado

Trilha da conta01, BC, 21/11 (18:56:53 0,4 s; 19:28:13 0,5 s): depois do
teleporte do Altar Stone o personagem aparece em (187,-405), e o 1º ponto de
`CAMINHO_ATE_O_BOSS`, (184,-406), fica a 3,2 u, logo além da tolerância de 3.
O `ponto_de_mira` não mira além do waypoint-alvo, então o 1º clique era de 3 u,
mal movia o personagem, e só o reclique de "parou" (0,37 s depois) seguia
viagem. Regra do usuário: o caminho é fluido, sem parada em waypoint.
`mapa_bc.comecar_na_linha` passou a pular o waypoint a até `TOLERANCIA_DA_ROTA`
em x, que o navegador daria como alcançado de qualquer forma: da chegada a rota
começa em (158,-406), sobre a mesma reta y=-406. Retomada no meio da linha:
igual a antes. Conferir na trilha: 0 parada no início de `ate_os_guardas`.

## 21/11/2026 - fora da cave, toda caminhada pelo caminho do jogo (memória)

Usuário: "fora da cave sempre dá para usar o mapa-múndi (...) se realmente não
precisa abrir com a tecla M, e tudo por memória", "melhor do que clicar com
botão direito no minimapa". `Navigator.goto` com `usar_mapa=True` (fora de
instância) agora anda primeiro por `caminho_do_jogo.no_goto`
(`uiWorldMap_AutoWalk` pelo ClientGate: sem tecla M, sem tela, sem clique),
perto ou longe; não chegou à tolerância, o caminho antigo (mapa pela tela /
minimapa) assume. Interruptor `caminho_do_jogo.GOTO_PELO_CAMINHO_DO_JOGO`.
Dentro de instância nada muda (`usar_mapa=False`); `pcp/entrada.ir_ate_a_saida`
não passava o `False` e passou.

Transport Fay de Stone City pela memória: o `traffic:Station` sai de longe.
Medido na conta01 (AutoWalk até o ponto, comando, conferência da posição):
NÃO saiu a 20,2 e 10,6 u; SAIU a 7,8 u. `stone_city.ALCANCE_DA_FAY = 7`.
`uiNpcDialogCheckDistance` não serve de régua (false até a 1,0 u).
`UIDoJogo.viajar_pelo_transporte` ganhou `posicao_do_npc`/`alcance_do_npc`:
com eles e o `comando`, anda pelo `goto` até o alcance e viaja dali, sem
Surroundings (que vira reserva). Ligado na BC. A HH não tem o GHTTP do
destino West Suburb medido e segue pelo fluxo antigo; o Hollow usa a Fay de
MDV e não passa os parâmetros. Conferir ao vivo: "transporte (pelo
mapa-múndi" no log e nenhum "Procurando o NPC de transporte".

## 21/11/2026 - Surroundings sai onde o X,Y do NPC é conhecido

Usuário: "vamos tirando o Surroundings, para andar tudo pela memória, sem abrir
janelas (...) veja se temos o X e Y". Levantamento dos 7 usos:
- BC Skull Herald (`ui_service.ir_ate_o_npc_da_cave`): `goto` até
  `ENTRADA_EM_GHOST_DIN` a 2 u; painel de reserva (ccd684c).
- BC Rich (`vendor.travel_to_vendor`): caminho do jogo até o alcance do Rich;
  painel de reserva.
- Transporte (`UIDoJogo.viajar_pelo_transporte`): com `posicao_do_npc`, `goto`
  até o alcance e, dali, o comando direto ou o diálogo pela memória; o painel
  só se o `goto` não chegou. BC (com comando) e HH (sem comando: diálogo pela
  memória, medido a 7 u em 13/11) passam `stone_city.POSICAO_DA_FAY`.
- HH porta (`hh/entrada`): 1ª tentativa por `goto` até `POSICAO_DA_MUTUAL`;
  o painel nas seguintes.
- FICAM no painel, sem X,Y medido: PCP `ir_ate_o_link` (NPCs das pernas da
  viagem e o Post Officer). O Hollow (Rich) é da outra sessão e já anda pelo
  caminho do jogo primeiro.
Trecho curto (<= `zones.MAP_DISTANCE_THRESHOLD`, 50 u) vai pelo minimapa
(usuário: "do Rich até a Fay pode só usar o minimapa"); longo, pelo caminho do
jogo, que para no raio com 1 clique no centro do minimapa
(`caminho_do_jogo.PARAR_AO_CHEGAR`). Medido ao vivo 21/11 20:29-20:31: Rich a
7,2 e 7,8 u, janela aberta; Fay pelo mapa-múndi de (179,-512) e (180,-513),
6,1-6,7 u, viagem confirmada.

## 23/11/2026 - congelamento também na BC; clique no chão e teto na Fay

conta01 (BC), 21:00:38-21:12:57: rollback de (176,-512) para (157,-499) logo
depois da venda, e 12 min na MESMA coordenada. Minimapa, Surroundings e
interact sem efeito; 16 voltas de `ATE_A_ENTRADA` sem escalar, porque a falha
em Stone City voltava direto ao mesmo estado e o teto `FALHAS_EM_SEQUENCIA` só
é lido em `RECUPERAR`. O clique esquerdo do usuário no chão destravou na hora.

- `nav.congelamento.ligado = True` também na BC (era só HH, `hh.md` §23), por
  decisão do usuário: "se realmente está travado no mesmo lugar, tem que fazer
  algo para ele andar".
- `bot/destravar_pelo_chao.py`: um clique esquerdo na cena a cada falha de abrir
  a Fay em Stone City, posição conferida; a cada 4ª falha seguida, o item de
  retorno. Deslocamentos do clique NÃO medidos; a medição é o log
  "Destravar pelo chão: ... andou / NÃO saiu do lugar".
## 26/11/2026 - volta ao spot: coordenada pela memória e o estudo do corredor das mortes

**Mudança (pedido do usuário).** O trecho longo da volta ao spot não abre mais o
mapa grande: manda a coordenada pelo `uiWorldMap_AutoWalk`
(`retorno_ao_spot._um_trecho_pela_memoria`, interruptor `TRECHO_PELA_MEMORIA`).
É o mesmo caminho do jogo que o clique no mapa disparava; o mapa fica de reserva
para quando o comando não sai. Perto, o minimapa de sempre.

**Estudo (só leitura: `data/mundo.jsonl`, logs de 24-26/11, censo, `data.evp`).**
- 237 voltas gravadas: 29 (12%) morreram no caminho. Velocidade mediana:
  coordenada pela memória 3,3 u/s (11 de 11 chegaram sem luta), rota segura
  1,9 u/s (85% chegaram), mapa grande com falhas próprias ("clique recusado",
  "sem cursor", "mapa não abriu": 17 trechos).
- 28 mortes do APP: 24 a até 60 u do spot (é o farm), 4 longe -- TODAS no mesmo
  corredor do Holy Spirit Temple (Jade City, cena 56 = `world4`), x 444-566,
  y 1899-1944, entre o ponto de renascer (~639, 1888) e o spot (346, 1999), com
  14-32 mobs a até 40 u (Merino Deserter, Justice League Member).
- A rota segura nunca planejava ali: não havia grade andável do `world4`. Agora
  há (`python -m blazesbot.tools.grade_do_evp world4 ...`, 98-100% dos pontos do
  censo andáveis em 6 mapas; y invertido 0%). Mesmo com a grade, o planejador
  passa a 116 mobs do aggro, e o corredor das mortes aparece VAZIO no censo: o
  censo grava mobs nas esperas das contas, e ali elas só passam.

**Próximo passo (não feito).** Medir o corredor ao vivo -- os mobs que estão lá
de fato e a trilha real do AutoWalk -- antes de mudar rota. Sem o censo do
corredor, desviar é chute. Ideia do usuário a amadurecer: andar por trechos
curtos (rota segura) com a coordenada pela memória, evitando onde há muitos
mobs, sabendo que nem todos dão para evitar.

**Correção do mesmo dia (observação ao vivo da conta08, 23:02-23:07).** O
renascer (609, 1899) e o corredor das mortes são a área **Moon Dragon Harbor**,
não o Holy Spirit Temple, e o censo dela TEM 173 mobs no corredor -- o "vazio"
acima foi o mapa errado. A grade `world4` não listava Moon Dragon Harbor
(regenerada com ele: 98,9% do censo andável). O desenho do corredor mostra que a
sala do renascer só sai para oeste por um acampamento denso (x 520-590,
y 1875-1935) que ocupa a largura inteira: ali não há desvio; a rota segura passa
no aggro de 152 mobs, a linha do jogo em 114.

Volta observada: Jackstraw 23:05:01, 30 s de regeneração (saiu com 62%), caminho
do jogo, luta em (566, 1898) às 23:05:43 (vida 64% -> 45%), coordenada pela
memória até o fim ("trecho pelo mapa -- chegou", sem abrir o mapa), spot às
23:06:54: 281 u em 81 s, A PÉ (566 de 566 amostras desmontada). Nenhuma conta do
APP tem tecla de montaria configurada (`keys.mount` vazio), então
`_montar_no_comeco` volta calado.

**Alavancas que sobram para o corredor (a medir):** atravessar montado (menos
tempo no aggro) e não sair do renascer com a vida pela metade.

**Decisão do mesmo dia (usuário): menor caminho primeiro, desvio depois, e
caminho próprio antes do caminho do jogo.** A volta ao spot anda primeiro a rota
própria pelo minimapa (`CAMINHO_PROPRIO_PRIMEIRO`); o caminho do jogo pela
memória só entra se a rota não existe (sem grade da cena) ou travou. O
planejador traça o menor caminho andável e só aceita o desvio de mobs se ele
custar até 10% a mais (5% desde 22/12/2026; `desvio_de_mobs.MENOR_CAMINHO_PRIMEIRO`). Base: a volta
ao vivo do renascer do Moon Dragon Harbor, waypoints 69 s / 0 s de luta /
78% de vida mínima contra caminho do jogo 78 s / 9 s / 55% (uma volta de cada).
Atenção a Cloud Island: ali a rota pela borda da ilha (08/11) dava 265 u e o
menor caminho dá 165 u pelo interior, onde contas morreram em 07/11.

## 27/11/2026 - o que o bot aprende vai a todos e volta dos amigos

Pedido do usuário: "o ideal é ele ter uma memória disso, mesmo que aprendeu no
meu computador, quando eu subir a atualização ir para todos, e pegar as
informações de quem usa o bot também". Decisões dele: exportar e enviar (sem
envio automático) e a base pode ir no pacote público.

- **Grade andável:** não vai no pacote (é arquivo do jogo, ~9 MB). Cada PC gera
  a sua do próprio `data.evp` ao abrir o bot (`core/grade_andavel.garantir`,
  segundo plano), para as cenas de `conhecimento/cenas.json`, e só grava o mapa
  que passa na validação pelo censo (>= 90%). Mapa novo: gerar com
  `python -m blazesbot.tools.grade_do_evp` e acrescentar no `cenas.json`.
- **Censo de mobs:** `conhecimento/mobs` é a base, versionada e no pacote
  (`empacotar.AO_LADO`). O bot grava só no `data/mobs` local;
  `censo_de_mobs.ler` junta base + local. A atualização sobrescreve a base, nunca
  o local.
- **Dos amigos:** o `BlazesBot-logs.zip` de sempre leva o `data/mobs` de quem
  manda. ANTES DE CADA PACOTE:
  `python -m blazesbot.tools.juntar_conhecimento <zip> --de <nome> ...`
  (guarda em `data/contribuicoes/<nome>/`, a mais nova substitui; a base é
  refeita do zero, sem contar em dobro) e commit de `conhecimento/`.
- Aqui, o próprio `data/mobs` entra na base e é lido de novo como local: as
  leituras (`n`) e o chão andado deste PC contam em dobro. Não muda a rota (o
  mínimo de 3 leituras e a proporção de combate continuam), por isso ficou.

**Revisão de 27/11/2026 (adversarial, 6 apontamentos confirmados).** Corrigidos:
morte/parada na rota própria disparava o AutoWalk; grade ausente em cache para
sempre; grade gravada pela metade; `juntar_conhecimento` sem fontes apagava a
base. Ficaram de propósito: (1) o laço final da volta usa o caminho do jogo pela
memória mesmo com o AutoWalk suspenso -- é o mesmo caminho que o clique no mapa
grande disparava antes, nada piorou; (2) com o desvio reprovado por chão
desconhecido, o menor caminho é aceito mesmo assim (a trava de 07/11 era contra o
A* fugir para área nunca vista; o menor caminho não foge, e é a regra do usuário).

## 28/11/2026 - Da Fay ao Skull Herald pelo menor caminho (rota fixa da grade)

Pedido do usuário: o auto-path do jogo (`uiWorldMap_AutoWalk`, pelo `goto`) dá volta da chegada da
Fay (1372,-417) até a entrada da BC (1395,-635). Medido: p50 27,7 s (105 trajetos, 31/10-07/11) e 29 s
ao vivo (conta01, 28/11 08:57:01 -> 08:57:30), ~340 u a ~11,9 u/s montado; o censo `andado` mostra o
desvio a leste até x = 1416.

**Grade de Ghost Din Woods:** é a cena `world` do `data.evp` (106 dos 108 blocos; 2 corrompidos,
`sn001_102005` e `sn001_103005`). 725 de 731 pontos do censo andáveis. O `core/grade_andavel.montar`
NÃO a monta hoje: (1) levanta no primeiro bloco corrompido; (2) lê o y do bloco sem o sinal -- o
nome `sn001_SXXSYY` tem sinal nos DOIS eixos (`101` = -1). World2/world4 só têm y positivo, e o
defeito nunca apareceu. Não corrigido aqui (a rota é fixa e não precisa da grade em execução).

**Rota:** A* só com custo de parede, simplificado como `desvio_de_mobs._simplificar` (passo <= 25 u),
e um ajuste à mão em volta do obstáculo 4x4 de (1380..1383, -502..-499): 223 u (reta 219 u), folga
mínima de 1 célula, no trecho que o auto-path também pisa. Mora em `mapa_bc.CAMINHO_DA_FAY_A_ENTRADA`;
`bc/rota_da_fay.andar` a percorre pelo minimapa (`follow_path`, tolerância `TOLERANCIA_DA_ROTA`)
quando o personagem está a até 8 u da chegada; fora disso, ou se não completar, o auto-path de
sempre assume (interruptor `ROTA_DA_FAY_PELO_MENOR_CAMINHO`). Mobs ignorados de propósito: o
censo vê mob ao longo de todo o corredor, e o auto-path atravessa o mesmo bosque.

A conferir ao vivo: "Da Fay ao Skull Herald pelo menor caminho" no log, ATE_A_ENTRADA perto de
~20 s (era ~29-35 s), a trilha `ate_a_entrada` sem "sem progresso", e sem batalha no caminho.

## 22/12/2026 - A volta ao spot em retas, sem serpentear

O usuário viu a conta "fazer o caminho certo, mas com uns vai e volta". Do
renascer (609,1899) ao spot (346,1999), a rota saía com 14 waypoints alternando
y entre 1894 e 1908: o A* que desvia de mob era 9% mais longo que o menor
caminho, cabia nos 10% de `TOLERANCIA_DO_DESVIO` e ganhava. Medido na grade, no
trajeto mais feito (99 voltas): 85% dentro do aggro com ou sem desvio; viradas
somadas 458 graus contra 260. Mudou: tolerância 5%, e o menor caminho passa por
`desvio_de_mobs._esticar` (retas entre os pontos à vista, partidas em até 25 u):
227 graus, 302 u em vez de 312. Reprovado: exigir folga da parede na reta (354
graus, e 337 contra 138 numa volta longa de Cloud Island). "Passar do waypoint e
voltar" foi descartado pela conta: 0,7 s a 9 u/s são 6 u, e a janela de chegada
tem 8.

**Trilha ao vivo, 17:23:47 (WizzOfBlazes4, a pé, 65 s).** Desvio lateral médio de
0,7 u da rota, e UM recuo: em (372,1982), indo para (366,1986), a conta voltou
11 u até (383,1984) e retomou. O waypoint era a célula colada na quina (parede em
x<=365), e o clique do minimapa erra 1 u: caía na parede e o jogo dava a volta. A
conta08 travou ali às 04:48. `_afastar_da_parede` tira o waypoint da parede
(folga 3, até 4 u de lado, sem perder a vista dos vizinhos).

**Trilha de novo com o conserto, 17:28:48 (mesma conta, a pé, de (590,1899)).**
Nenhum recuo acima de 1,5 u, desvio lateral médio de 0,6 u (máximo 2,0) e chegada
em (346,1999). O trecho da quina, agora por (368,1988), passou direto.

## 28/11/2026 - O conhecimento vai e volta pela caixa online (substitui o "Exportar e enviar")

Usuário: *"é possível fazer o envio e a união disso tudo de forma online? para
automatizar o processo, pois quero sempre unir aqui e commitar para ter a base
mais completa possível"*; envio **ligado por padrão**; e *"quero também o
data\grades e o mundo.jsonl, para juntar tudo em uma base de conhecimento só"*.
Reverte a escolha de 26/11 ("Exportar e enviar", sem envio automático).

- **Caixa:** Cloudflare Worker + KV, grátis e sem cartão (`cloudflare/conhecimento/`).
  Só guarda; não interpreta (plano grátis: ~10 ms de CPU por pedido). Um pacote
  por PC a cada 12 h, até 20 MB, gzip conferido pelo cabeçalho. Lista, baixa e
  apaga só com o TOKEN do dono (variável `BLAZES_CONHECIMENTO_TOKEN`, nunca no
  repositório).
- **Envio (`core/envio_de_conhecimento`):** só o `.exe` (`sys.frozen`); o PC do dev
  roda o fonte e é onde se junta. A cada 20 h, em thread daemon, nunca levanta.
  Um pacote: o `data/mobs` inteiro, as linhas NOVAS do `mundo.jsonl` (até 4 MB
  por envio, pelo byte já aceito) por LISTA BRANCA de campos -- o `conta` (login)
  nunca sai, travado por `tests/test_envio_de_conhecimento.py` -- e cada grade só
  quando o hash muda (zlib, ~77 KB). Medido aqui: 64 mapas, 22.050 linhas, 2
  grades = 787 KB; montar 0,27 s; nenhum dos 16 logins/nicks do config no texto.
- **Junção (`tools/juntar_conhecimento --online --commit`):** tudo de fora é
  conferido (forma do censo, nomes de arquivo, números, teto de descompressão de
  200 MB) e vai para `data/contribuicoes/pc-<id>/`; censo substitui, `mundo.jsonl`
  acumula, grade só se DIFERENTE da daqui e à parte (nunca troca `data/grades`).
  Commit só de `conhecimento/mobs`, pelo portão.
- **Grades e `mundo.jsonl` não vão no pacote do bot:** a grade sai do `data.evp`
  (igual em todo PC; a diferente aponta outro cliente do jogo) e nenhum código
  do bot lê o `mundo.jsonl` (é material de estudo, fica em `data/contribuicoes`).
- Sem interruptor na tela por enquanto: `ENVIAR_CONHECIMENTO` no módulo.

## 28/11/2026 - Do Rich à Fay contornando o muro, num trajeto só

Ao vivo (conta01, 09:19:01): do Rich (156,-499) à Fay (178,-518), 29 u, o `goto` vai por um clique
de minimapa em reta; a posição andou para OESTE ((155,-499), (153,-499)) com "sem progresso ...
relançando" duas vezes -- o vai-e-volta que o usuário viu 3x. Na grade da cena `world` (a mesma de
Ghost Din Woods; 85% do censo de Stone City andável) a reta bate no muro de x <= 172, y -512..-507;
a passagem é por x >= 173.

`core/stone_city.desvio_ate_a_fay`: do lado do Rich (x < 173, y >= -506, no alcance do minimapa)
passa por (181,-503) e segue à Fay no MESMO `follow_path` (sem parar no desvio). (181,-503) e não
(176,-504): a troca de waypoint acontece a 7 u (`ALCANCE_DA_FAY`), e com (176,-504) a reta seguinte
ainda cortava o muro. Partidas (156,-499), (157,-499), (158,-494), (153,-499): folga >= 2,3 células,
~40 u. Vale para BC, HH e Hollow (`UIDoJogo.viajar_pelo_transporte`). A conferir ao vivo: nenhum
"sem progresso indo para (178, -518)" e o trecho até a Fay em ~4 s.

**10/12/2026 — a volta da Fada ao APP foi direto ao AutoWalk (usuário).** Log de
09/12/2026: a conta12 chegou de Stone City a Moon Dragon Harbor (639, 1888)
e voltou ao spot (346, 1999) com "pelo caminho do jogo (AutoWalk)" 40 ms depois
de "Volta ao spot: de ...", sem nenhuma linha da rota própria. A hierarquia já
era a pedida (menor caminho pela grade; o desvio de mobs só até 10% mais longo;
o caminho do jogo por último), mas o planejador recebeu um nome de lugar sem
grade e devolveu `None` calado. A mesma volta, replanejada com "Moon Dragon
Harbor" (grade `world4`), dá 17 waypoints em 0,3 s. Correção
(`retorno_ao_spot._planejar`): a grade é procurada pela sub-área do jogo e
depois pela zona dele; o nome da memória só sem resposta do jogo, ou com sub-área e zona vazias (ele fica preso
na troca de cena e poderia apontar a grade de outra cena). Sem rota, o log diz
em que nomes procurou.

**10/12/2026 (2) — a mesma volta, de novo pelo AutoWalk.** Log 16:16: "sem rota
própria em ['Jade City Harbor', 'Jade City']". O jogo chama de Jade City Harbor o trecho
que a grade `world4` conhece como Moon Dragon Harbor (o nome da memória), e a
memória só entrava sem resposta do jogo. `data/mundo.jsonl`: de (639, 1888) a
volta ia pela rota própria em 36-39 s até 06/12; desde 07/12 (c9b3476d), AutoWalk
em 48 s. Correção: o nome da memória entra SEMPRE, por último. Ele só decide
quando os nomes do jogo não têm grade; grade errada trava e cai no caminho do jogo.

## 11/12/2026 - Rollback revelado no Altar Stone: volta pela rota na hora

O servidor desfaz a subida da primeira escadaria do Secret Altar, mas a memória
continua dizendo que o personagem está no patamar (220,45). Só o interact no Altar
Stone traz a posição verdadeira, (198,43), e o jogo repete "Failed to auto-path
[Secret Altar(199,42)->Secret Altar(218,45)]".

Medido na conta01 (11/12/2026 02:26:49 a 02:27:14, 25 s até o covil): 2,4 s
esperando o comando de viagem, 1,2 s procurando o link por imagem, 10 s em dois
`goto` de 5 s em reta contra a pirâmide (a reserva por clique) e 8,6 s voltando
pelos waypoints 45-51, que é o que resolveu.

Log de 09 a 11/12/2026: o comando do altar falhou 52 vezes, e as 52 eram
rollback (17 a 21 unidades do patamar, quase sempre (199,42) ou (204,34)); o link
por imagem não foi achado em nenhuma. A posição recuada aparecia no log de 2,4 a
3,2 s depois da falha, mas só porque o log a registrava quando a reserva andava.

Correção: `mapa_bc.rollback_no_altar` (entre `NA_ROTA` e 100 unidades do patamar)
encerra a espera do comando (`viajar(..., desistir=)`); depois da falha,
`mapa_bc.esperar_rollback_no_altar` espera a posição recuada até 3,5 s e, vendo-a,
pula o link e a reserva por clique. A rotina reentra pela rota no ciclo seguinte.
Medido ao vivo na conta01 (11/12/2026 23:32:04 a 23:32:15): a posição recuada
(199,42) já estava na memória quando o comando falhou, 1,35 s depois do interact
(o `desistir` cortou a espera de 2 s), e a espera do rollback respondeu em 9 ms.
Sem link e sem reta: 8,3 s pelos waypoints 45-51 e o covil na 2ª tentativa. Do
altar ao covil, 12 s, contra os 25 s de antes. O que sobra é a volta pela rota,
que é o mesmo que o servidor exige: ele de fato deixou o personagem embaixo.
