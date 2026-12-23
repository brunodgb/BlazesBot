# Sistema: janela, log, hotbar, testes — decisões e medições

> Recortado do `CLAUDE.md` em 14/08/2026, **verbatim**. O
> `CLAUDE.md` guarda a REGRA em uma ou duas linhas e aponta para cá; aqui
> fica a MEDIÇÃO que sustenta cada uma. Leia antes de mexer nesta área —
> quase toda decisão aqui já foi tentada do outro jeito e reprovou.

- **Pino de janela (hwnd, pid) por conta — interno e invisível.** Cada conta
  guarda no `config.json` o par `(hwnd, pid)` da janela que ela abriu
  (`last_hwnd`/`last_pid` no `Account`, campo serial — NÃO aparece em nenhuma
  interface, só existe no arquivo). Ao adotar janela, `_adotar_janela_existente`
  tenta PRIMEIRO o pino salvo (`_validar_hwnd_salvo`: `IsWindow` + o hwnd
  pertence ao mesmo pid salvo + pid ∈ `client_pids()` + título começa com
  "Talisman Online" ou já foi batizado por nós) — roda em QUALQUER sessão,
  ignorando `_primeira_sessao`, e é o único jeito de reconhecer a janela NO MEIO
  do login (sem nick legível, título genérico). O pino é gravado (só quando muda,
  via `remember_window`) nos três caminhos de aquisição — adota existente,
  reutiliza cliente aberto, lança cliente novo; é APAGADO (`forget_window`)
  quando a validação falha, quando `_encerrar_caido` mata o cliente, ou quando a
  memória lê um nick diferente (a janela passou a ser de outra conta — não
  roubar). Se duas contas tiverem o mesmo pino, a primeira a assumir fica com a
  janela e a segunda apaga o próprio pino e abre cliente novo. Nick lido na
  memória vale mais que o pino: bate = assume; difere = não reclama.
- **Log: dois ambientes, separando o que é do usuário do que é de dev.** A
  execução se configura por variável de ambiente `BLAZES_MODO` (`dev` | `prod`,
  default `dev`), resolvida UMA vez por processo em `blazesbot/core/logmodo.py`
  (cache proposital — o env não muda durante a vida do processo). O nível do
  logger raiz `blazes` é `DEBUG` em dev (se `verbose`) e `INFO` em prod, setado
  em `setup_logging()` (`main.py`; `web_app.py` o importa com
  `verbose=True`).
  - **O que o USUÁRIO vê** (todos os ambientes): os arquivos legíveis
    (`logs/sessao-atual.log`, `logs/blazesbot.log`) e a tela de log na
    interface — texto simples, leve, sem o detalhe de dev.
  - **O que é SÓ do DESENVOLVEDOR** (criado por `LogJsonHandler` em
    `blazesbot/core/log_json.py`, anexado SOMENTE em modo dev): o arquivo
    estruturado `logs/dev/blazes-dev.jsonl`, uma linha JSON por registro,
    enriquecido com contexto do `logmodo` (`conta`, `id_run`, `fase` —
    thread-local) + o que o `LogRecord` carrega (`arquivo`, `linha`, `funcao`,
    `thread`, `exc` completo). Em prod a pasta `logs/dev/` nem é criada — o
    detalhe de dev só existe na máquina de quem desenvolve. O sink reusa a
    poda por linha do `ArquivoDeLogLimitado` (`LOG_JSON_MAXIMO = 4000`).
  - **Correlação:** a cada run — no BC e na HH, na entrada da cave — o
    contexto ganha um `id_run` novo por `logmodo.nova_run(conta)`, o único
    gerador (a HH saía com `id_run` nulo até 26/09/2026). A `conta` de cada
    registro vem do nome do logger (`blazes.<login>`), então vale para todo
    ecossistema. O laço comum das caves (`bot/rotina_de_cave.py`) grava
    `logmodo.fase(...)` a cada estado, dando um ID único para rastrear uma
    run inteira pelo JSON (ob. request-ID do DevOps checklist). O contexto é
    thread-local (cada conta roda na própria thread) e é limpo na SAÍDA LIMPA
    do `run()` — numa queda ele fica, porque o Histórico de Quedas lê a fase
    depois (ver "O laço comum das caves", abaixo).
  - **Interface:** mudar o nível de DEBUG↔INFO ao vivo só em modo dev. Na web
    o checkbox "detalhado" no cabeçalho do log (chama
    `Api.definir_nivel_log`) — em prod o checkbox aparece
    desmarcado e desabilitado e o nível fica preso em INFO.
  - **Regra de trabalho (pedido do usuário, valendo sempre):** ao investigar
    qualquer problema, analisar PRIMEIRO os logs atrás (o `logs/dev/blazes-dev.jsonl`)
    para ver se há indício que ajude, antes de mexer no código.
- *(Histórico. Desde 14/12/2026 a tecla vem do Keys Setting do jogo e a página
  é lida antes de agir: ver a entrada de 14/12/2026 no fim deste arquivo.)*
- **A barra de atalhos tem uma TECLA opcional** (`KeyBinds.hotbar_page_1`,
  rotulada **"Atalho Hotbar 1"** na aba Teclas > Interface & Sistema, nas DUAS
  interfaces, com um "?" próprio explicando o passo a passo no jogo — ESC >
  Keys > "Main Hotkey Page 1", e apagar as teclas de Page 2 e 3). O jogo deixa ligar uma
  tecla a cada página da barra; a da página 1 leva **direto ao destino, com um
  toque**, enquanto o clique precisa de dois justamente porque só sabe subir um
  degrau por vez. **Vazia por padrão** — sem ela o bot faz exatamente o que
  sempre fez. Tendo tecla, ela é usada em TODOS os pontos (os seis momentos do
  farm e o APP).
  - **A recarga de 10 s só vale para o CLIQUE.** Ela existe porque os momentos-
    chave vêm em rajada e dois cliques repetidos custam tempo e ruído; um toque
    não tem esse custo, e pagar por ele com o risco de a barra ficar na página
    errada seria trocar o barato pelo caro. Medido: 6 chamadas seguidas dão 2
    cliques (recarga cortando) ou 6 teclas.
  - **`ir_para_a_pagina_1(clicar, ponto, esperar, apertar, tecla)`** substituiu o
    `subir_para_a_pagina_1` e devolve `"tecla"` ou `"clique"` para o log. As duas
    portas continuam (`garantir_pagina_1(ctx, ...)` para o farm).
- **No APP a página 1 é garantida na largada E antes de CADA volta.** Uma vez na
  largada não bastava: a sequência roda em laço por horas, e um clique do usuário
  na barra estragaria todas as voltas seguintes sem ninguém perceber. O executor
  recebe `antes_da_volta` como FUNÇÃO, pelo mesmo motivo do pet — `modo_app`
  importa só `core.inputs` e continua assim; quem monta o clique/tecla é o
  `supervisor`, dentro de `try/except` (é complemento: sem ele a macro roda como
  sempre rodou).
- **A barra de atalhos tem que estar na PÁGINA 1** (`blazesbot/bot/hotbar.py`,
  módulo independente usado pelo BC e pelo APP). O jogo tem 3 páginas e uma bola
  verde no rodapé mostra qual; as teclas configuradas apontam para os slots da
  página 1, e em outra página a MESMA tecla dispara outra coisa — sem o bot
  perceber.
  - **Clica, não lê.** O botão de subir (`coords.hotbar_page_up`, medido em
    (539,733) contra quatro prints, erro máximo de 5 px num botão de 22×22)
    **sobe e PARA no 1**: 3→2→1, 2→1→1, 1→1→1. Então 2 cliques levam à página 1
    de qualquer lugar, inclusive já estando nela — não existe reconhecimento que
    possa errar. Ler o dígito é possível (máscara da tinta azul sobre o verde
    separa 1/2/3 com margem de 0,60–0,77; casar a bola INTEIRA não serve, a
    moldura domina e a margem cai para 0,037), mas só economizaria dois cliques.
  - **Sete momentos-chave**, não a cada tecla: a **entrada na cave**
    (`routine._do_entrar`, logo depois do `begin_run`, com `forcar=True` — a
    entrada é a fronteira certa, tudo daí em diante depende das teclas, e a
    disputa pode ter levado minutos com o usuário mexendo na janela); `_descer_para_lutar` (guardas e
    boss, com `forcar=True` — ali a tecla errada custa a run), o portão da
    montaria, `ensure_pet`, `curar_antes_do_boss` (só depois do portão dos 40%) e
    o início do modo APP. O inventário do package_courage ficou de fora por
    decisão. Pôr no `ctx.press` custaria ~3 s de captura por luta de boss.
  - **Recarga de 10 s** no caminho com `ctx` (mesmo desenho do `resetar_visao`):
    o portão da montaria é chamado por trajeto, e a manobra de destravamento abre
    até 6 trajetos curtos seguidos — sem recarga seriam 12 cliques em segundos.
  - **Duas portas, para não quebrar o isolamento do APP:**
    `garantir_pagina_1(ctx, ...)` para o farm e `subir_para_a_pagina_1(clicar,
    ponto)` para quem não tem `BotContext`. O executor do APP continua
    importando só `core.inputs` — quem monta o clique é o `supervisor`, e dentro
    de `try/except`: é complemento, e sem ele a macro roda como sempre rodou.
- **Rede de segurança além do `verificar.py`:** `tests/` tem a suíte de
  **pytest de lógica pura** (`coords`, `logmodo`, `stats_diarias`,
  `log_limitado`, `mapa_bc`) — rode
  `./.venv/Scripts/python.exe -m pytest -q` depois de mexer nesses módulos.
  **ruff** (`./.venv/Scripts/python.exe -m ruff check blazesbot/ main.py --fix`)
  aplica só correções seguras; as categorias intencionais (S110 try/except pass,
  UP042 `str+Enum`, B023, DTZ011, UP031...) estão documentadas no `ignore` do
  `pyproject.toml`, então o `check` fecha em 0 sem refatorar estrutura.
- **O plugin ECC (hooks) está com escopo `project` apontando para a pasta temp
  do Claude, não para o repo** — é por isso que o GateGuard ("Fact-Forcing
  Gate") e afins podem bloquear edits/setup aqui. Se atrapalhar trabalho de
  manutenção, rode a sessão com `ECC_GATEGUARD=off` (ou remova
  `gateguard-fact-force` de `ECC_DISABLED_HOOKS`). Reinstalar o plugin em escopo
  `user` resolve de vez.
- **Desligar o BC pela interface é IMEDIATO e não derruba a conta:** desmarcar o
  checkbox (`bc_farm` → False) corta a fase atual NO MEIO (navegação, combate,
  entrada, venda). O sinal é a exceção `FarmDesligado`, levantada em
  `BotContext.raise_if_stopped` quando a flag `ctx.farming` está ativa (True
  SOMENTE durante `routine.run`) e `account.farms` apagou; como navigation e
  combat não têm `except`, ela sobe limpa até o `routine.run`, que a captura e
  devolve o controle sem `_fail`. A conta então fica **online, parada, com o
  relogin ativo** (o `_operate` muda para "Online, sem farmar") — o usuário
  pode assumir manualmente sem parar o bot inteiro. O `finally` do `run()`
  derruba `ctx.farming` em qualquer saída, senão o laço "online" seguinte
  re-detonaria a parada. Retomar (re-marcar) usa o SITUAR atual, que já
  funciona. Nenhuma mudança de UI: os dois checkboxes já gravam
  `conta.bc_farm` ao vivo no mesmo objeto de config.
- **Trava de posição no APP (2026-08-16):** salva `(x, y)` ao iniciar
  `_rodar_modo_app` e devolve o personagem andando (sem montaria) se ele se
  afastar mais que `TOLERANCIA_POSICAO = 1` unidade — o mesmo `RUIDO_DA_POSICAO`
  usado na navegação da cave. O deslocamento é medido no eixo que maior se
  desviaa: `dx > 1` OU `dy > 1` dispara a devolução. Após
  `shuffle_apos_n_voltas` (30) voltas sem movimento, dá um shuffle de
  `SHUFFLE_DEFAULT_PIXELS = 6` unidades no eixo X e volta à base — anti-AFK
  leve, visível no minimapa como um "tremulação". A base é zerada a cada
  (re)início do APP: o usuário relociona e clica para voltar. Toda a leitura
  de posição e o clique no minimapa chegam do `supervisor` como callbacks
  (`posicao_atual`, `mover_para`), preservando o isolamento do executor
  (`core.inputs` + `core.pet` só). Sem leitura de memória, os callbacks são
  `None` e o APP segue exatamente como antes — nada quebra.
  - **Devolução ao término da macro (2026-08-16):** quando o laço do `rodar()`
    termina (`continuar()` devolve False), o executor chama `mover_para(base)`
    uma última vez. Isso cobre o caso em que o usuário para a macro depois de
    andar — o character volta ao ponto de onde começou. Se a base não foi salva
    (sem leitura de memória) ou o callback é `None`, nada acontece — o
    encerramento segue como sempre fez.
  - **Diagnostic log (2026-08-16):** `_salvar_base`, `_corrigir_posicao` e
    `mover_para` emitem logs de INFO/DEBUG/WARNING que mostram: `base salva em
    (x, y)`, `atual=X base=Y dx=N dy=N`, `mover_para: clicando minimapa
    (px,py)`. Confira `logs/dev/blazes-dev.jsonl` com `BLAZES_MODO=dev`.

---

## A tecla vazando para outra janela no login (25/08/2026)

**O relato:**

> *"no login tem vezes que o clique das teclas está vazando, na verdade parece
> até ser outras teclas bem aleatórias... por exemplo `rggddwlqrjcrw` digitou
> isso no bloco de notas enquanto abria o jogo e foi sozinho, eu percebi isso
> pois teve vezes que do nada no jogo começou a abrir janelas aleatórias e
> quando cliquei em outro lugar começou a digitar e quando a conta logava
> parava."*

### Como isso é possível, se o bot usa `PostMessageW`?

`PostMessageW` entrega a UMA janela. Não existe vazamento por foco — o bot não
usa `SendInput` nem `keybd_event` em lugar nenhum (varrido: **nenhuma mensagem
de teclado sai fora do `core/inputs.py`**). Então o `hwnd` estava errado. Três
jeitos de isso acontecer:

1. **O Windows RECICLA HWND.** A janela do cliente morre — queda, relogin,
   cliente fechado — e o Windows entrega o MESMO número de handle a outra
   janela. O `Input` guardava o `hwnd` no `__init__` e **não conferia nunca
   mais**. A partir daí, `PostMessageW(hwnd, WM_CHAR, ...)` digita no Bloco de
   Notas.
2. **`hwnd = 0xFFFF` é `HWND_BROADCAST`** e entrega a TODAS as janelas de topo.
   Explicaria os dois sintomas ao mesmo tempo: texto no Bloco de Notas E painéis
   abrindo no jogo.
3. **Um `hwnd` de outra conta** faz uma conta digitar na janela da outra.

**Por que no login:** é onde a janela está NASCENDO (o supervisor pode ter o
handle de antes), e a digitação de usuário/senha é o trecho com mais teclas
seguidas do bot inteiro. *"Quando a conta logava parava"* — porque a digitação
acabou.

### A trava

`Input._janela_confiavel()`, chamada ANTES de cada mensagem, nos **três** pontos
de saída — `_enviar_tecla` (toda tecla), `_click` (os oito caminhos de clique) e
`set_title`. Confere que o `hwnd`:

* não é zero, não é negativo, não é `HWND_BROADCAST`;
* ainda é janela viva (`IsWindow`);
* **ainda pertence ao mesmo PID** de quando o `Input` nasceu;
* e esse PID é um `client.exe`.

Falhou qualquer uma, **a mensagem não sai** e o motivo vai para o log — uma vez
por motivo, não por mensagem, senão uma senha vira 13 linhas iguais.

### As duas armadilhas que a trava tinha que evitar

Estas duas custaram mais pensamento que a trava em si, e as duas são a mesma
ideia: **trocar um defeito raro por um permanente é o pior negócio possível.**

1. **"Não sei" não é "não é o jogo".** Se o `psutil` levantar `AccessDenied` ao
   ler o nome do processo e isso valesse "não é o jogo", o bot ficaria MUDO. O
   nome do processo só bloqueia quando é lido com sucesso E é diferente; leitura
   falhada mantém o que já se sabia. O pino do PID sozinho já segura o defeito
   relatado.
2. **O pino fecha TARDE.** No login a janela está nascendo e pode não dizer de
   quem é ainda. Fixar `None` como pino e comparar contra ele travaria tudo para
   sempre. Então o pino se fecha na primeira leitura que der certo — e a
   identidade é conferida ANTES de fixar, senão o pino fecharia no Bloco de
   Notas e a trava viraria decoração.

Travado por `tests/test_trava_da_janela.py` (21 testes), incluindo uma varredura
de AST que reprova qualquer módulo que mande mensagem de TECLADO fora do
`Input` — um ponto de saída novo sem `_janela_confiavel` é um vazamento novo.


## O diagnóstico fino do APP — 06/09/2026

> *"Vamos tentar trackear todo tipo de problema com vários logs em vários pontos
> que você considerar que pode ser problemático, pois assim vamos ter
> comprovações e conseguir tomar medidas mais precisas do que fazer, mas pode
> ser log dev, não precisa mostrar tudo na UI."* — usuário

`core/diagnostico_fino.py` é um interruptor só (`LIGADO`) e um `anotar()` que
prefixa tudo com **`DIAG:`** — o prefixo é o que permite separar medição de
operação com um `grep`, sem depender do nível do log.

### O que passou a ser medido, e por quê

| ponto | linha | a pergunta que ela responde |
|---|---|---|
| aquisição | `DIAG: ALVO ... mob->base=N mob->personagem=N` | **o problema é o spot ou o bot?** A régua compara o mob com a BASE, e só com isso não dá para separar "mob longe de mim" de "eu longe da base" |
| saída de batalha | `DIAG: SAIDA DE BATALHA: a flag baixou N.NNs depois de o alvo cair` | os 2 s do teto são generosos ou apertados? O teto foi posto **antes** de existir esta medição |
| volta | `DIAG: VOLTA completa em N.Ns` / `VOLTA cortada: <motivo>` | quanto tempo cada volta custa, e qual saída domina |
| morte | `DIAG: MORTE #N \| posição=... \| em batalha=... \| distância do ponto=...` | morri no meu spot com adds, ou longe, arrastado? |
| retorno | `DIAG: RETORNO ok/FALHOU em Ns \| distância antes=... depois=...` | a volta ao ponto funciona, e quanto custa |
| Fada (reviver) | `FADA/REVIVER: clique N ... id esperado=... lido=...` | o clique no retrato pega? É o dado que explicou os 1583 cliques "em outro alvo" |

**Nenhuma dessas linhas muda comportamento**, e o diagnóstico da morte é
explicitamente à prova de falha: leitura que explode vira `"?"` em vez de
derrubar o ciclo — log de medição que leva a macro junto seria pior que não
medir.

### A vizinhança da morte — fechado em 06/09/2026

**Quantos mobs estavam em cima** era o ponto que faltava, e é o que separa
*"morri com um mob só, então é dano ou cura"* de *"morri com quatro em cima,
então é o spot ou a corrida"*.

Ele lê `entidades_vivas()` e conta quem está a até `RAIO_DA_VIZINHANCA` (40) do
personagem, no instante da morte:

```
DIAG: MORTE #1 | mobs vivos a até 40: 4 [Guly Horn Horse@6, Evil Apprentice@11, ...]
```

**A leitura é aberta e fechada ali mesmo.** O `Memory` do modo APP é um local do
supervisor, e puxá-lo até o ciclo da morte obrigaria a mexer na montagem inteira
por uma linha de log — uma morte por vez, um handle por morte, e um `finally`
que garante que ele não vaza. Como todo o resto do diagnóstico, ele **nunca
levanta**: falha vira texto (`vizinhança=? (motivo)`), porque diagnóstico que
derruba o ciclo da morte é pior que diagnóstico nenhum.


## O LOG DE DEV SE LIMPAVA UMA VEZ POR PROCESSO (06/09/2026)

### Os dois defeitos, e eles são independentes

**1. A retenção existia no papel.** `_limpar_arquivo_morto` era chamada só no
`__init__` do handler — uma vez por processo. O bot fica ligado por dias. Estado
encontrado em 06/09, com o processo no ar desde a véspera:

```
blazes-dev-2026-08-31.jsonl.gz     2,3 MB
blazes-dev-2026-09-01.jsonl.gz     2,7 MB
blazes-dev-2026-09-02.jsonl.gz     2,5 MB
blazes-dev-2026-09-03.jsonl.gz     2,0 MB
blazes-dev-2026-09-04.jsonl.gz     1,0 MB
blazes-dev-2026-09-05.jsonl.gz     1,1 MB   <- nunca comprimido pelo processo
blazes-dev-2026-09-06.jsonl      312,8 MB   <- o do dia, sem comprimir
                                 -------
                                 324,4 MB
```

Com `DIAS_DE_ARQUIVO_MORTO = 7` nada tinha vencido ainda — mas a compressão de
ontem também não tinha acontecido, e ela é 32×. O desenho estava certo; o
gatilho é que nunca era puxado de novo.

**2. Sete dias de retenção contaminaram um veredito.** Em 06/09 uma auditoria do
ponteiro de nome do alvo varreu a pasta inteira — 1.160.883 linhas — e concluiu:

| leitura | ocorrências |
|---|---|
| `nada` (ilegível) | 701 — **50,4 %** |
| `['Gun Witch']` | 619 |
| `['Cemetery Guard']` | 62 |
| `['Blaze Skull Marshal']` | 7 |
| `['PDtery Guard']` | 1 — corrompida |

Só que `d9bc023` (*"o nome do alvo sai certo em 100% das leituras, não em 21%"*)
e `1a5b19c` (*"o alvo resolve em 100%, e não em 62%"*) entraram em **01/09 às
15:20 e 15:34**. Metade da amostra era de antes deles. Refeita na janela de dois
dias (231 leituras):

| leitura | ocorrências |
|---|---|
| `['Gun Witch']` | 111 — 48,1 % |
| `nada` (ilegível) | 108 — **46,8 %** |
| `['Cemetery Guard']` | 11 |
| `['Blaze Skull Marshal']` | 1 |

**O veredito não mudou** (nome ainda não serve de juiz único), mas o NÚMERO
mudou, e a leitura corrompida saiu da janela — ela era do período contaminado.
A lição não é sobre este número: é que média de dois mundos não descreve nenhum
dos dois.

### O que ficou

`DIAS_DE_ARQUIVO_MORTO = 7 → 2`, e a varredura passa a rodar de hora em hora
(`INTERVALO_ENTRE_LIMPEZAS = 3600`) numa **thread daemon**, disparada do `emit`
por um portão de tempo. A thread não é enfeite: `emit` roda com o lock do
handler segurado, e um gzip de centenas de MB ali dentro pararia o log de todas
as contas.

Duas guardas entraram junto, e as duas são sobre não perder evidência:
`SEGUNDOS_DE_SILENCIO_ANTES_DE_COMPRIMIR = 60` (na virada da meia-noite o
arquivo de "ontem" ainda pode receber a anexação de uma poda começada antes das
00:00, e `_comprimir` copia e apaga o original), e uma trava que impede duas
varreduras simultâneas.

### Alternativas reprovadas

| alternativa | por que não |
|---|---|
| Varrer a cada poda | O comentário original já dizia por que não: a resposta muda uma vez por dia, e varrer a cada 100 linhas é custo de disco repetido para nada. |
| Varrer dentro do `emit`, síncrono | `emit` roda com o lock do handler. Comprimir 300 MB ali para o log de todas as contas. |
| Thread permanente com `sleep` | Uma thread viva o tempo todo para acordar de hora em hora. A de vida curta faz o mesmo e morre. |
| Retenção por BYTES | Dia é a unidade em que se pensa sobre isto ("o que aconteceu ontem à noite"). Byte não é — e o volume por dia varia 10× conforme o que está sendo depurado. |
| Manter 7 dias e filtrar por data na consulta | Depende de quem consulta lembrar de filtrar. Foi exatamente o que não aconteceu na auditoria que errou. |

## 09/09/2026 — 918 caracteres de lixo digitados no Bloco de Notas

Relato: durante um laço de relogin, o bot foi gerando uma string de letras
minúsculas aleatórias, ~10 caracteres por tentativa de login. O usuário a
capturou porque **o Bloco de Notas estava em foco e recebeu tudo**:

```
dcgspkjpxfeublmmumyvpcbbwjvkdrqwzzxsvcfgtmgiviiuzlvsqiuekskvyoggokjodgnuoc... (918)
```

### O que a evidência dizia antes de qualquer leitura de código

Três fatos, e cada um elimina uma família inteira de hipóteses:

1. **Chegou ao Bloco de Notas.** `PostMessageW` e `SendMessageW` entregam a
   **um** `hwnd`. Para o caractere aparecer noutro programa, o `hwnd` que o bot
   usava **era** do outro programa. Isso aponta direto para o handle reciclado —
   o defeito que a trava de janela existe para impedir.
2. **~10 caracteres por tentativa**, acumulando. 918 / 10 ≈ 92 tentativas, que a
   ~19 s por relogin dá ~29 min. Bate com o laço observado.
3. **Estatística da string:** 918 caracteres, alfabeto `b`–`z` (**a letra `a`
   não aparece uma única vez**), entropia 4.620 bits/char contra log₂(25) =
   4.644, vogais em 14.2% (texto natural fica perto de 40%), 466 bigramas
   distintos em 917 — ou seja, **uniforme e sem repetição**.

### O que foi DESCARTADO por medição

* **Gerador de string aleatória no bot.** Não existe: `random.choice`,
  `ascii_lowercase` e `ascii_letters` não aparecem em lugar nenhum do pacote.
* **Biblioteca de entrada global.** `pyautogui`, `keyboard`, `pynput` e
  `pydirectinput` **não estão nem instalados**, e não há `keybd_event` nem
  `SendInput` em `blazesbot/`. `MODO_DE_TECLA = "postmessage"`.
* **Laço de limpeza mapeado na tecla errada.** `clear_field` sempre resolveu
  `"BACKSPACE"` por `VK_CODES` → `0x08`. Nunca digitou letra.
* **Programa vizinho.** O `T-R0XX Auto Login` também usa `SendMessage`
  direcionado (`keyboard.write` → `WM_CHAR` no `hwnd`), e não estava em
  execução. `petbug.ATIVADO = False` barra o patcher de terceiro.

### A causa: o PINO TARDIO liberava sem prova

Em `Input._motivo_para_nao_enviar`:

```python
nome = _nome_do_processo(dono)
if nome is not None and nome != NOME_DO_PROCESSO_DO_JOGO:
    return "a janela é do processo X, não de client.exe"
self._pid_da_janela = dono          # fecha o pino
return None                         # e LIBERA o envio
```

`nome is None` significa **"não consegui ler o processo"**, e caía no caminho do
`None` de retorno — ou seja, **liberava**. Pior: `self._nome_do_processo` ficava
`None` para sempre, e a conferência periódica mais abaixo é
`if self._nome_do_processo is not None and != ...` — **nunca mais disparava**. O
`Input` ficava permanentemente preso a uma janela que ninguém provou ser o jogo.

No laço de relogin isso é o cenário exato: o cliente morre no meio do login, o
Windows recicla o valor do HWND, o `Input` seguinte nasce com um handle que
agora é de outra janela — e a leitura do processo falha justamente porque tudo
está mudando ao mesmo tempo.

### A correção é uma DISTINÇÃO, não uma trava nova

"Não sei" tem dois significados, e eles não podem ter o mesmo desfecho:

| momento | "não sei" | por quê |
|---|---|---|
| **ESTABELECER** o pino | **BLOQUEIA** | nunca houve prova de que é o jogo; ficar mudo alguns ciclos é reversível, senha no programa errado não é |
| **MANTER** um pino já confirmado | **não bloqueia** | comportamento original, intacto: `AccessDenied` passageiro não pode emudecer o bot |

A segunda linha é `core/injecao_de_texto.py`, que confere **conteúdo** onde a
trava confere **destino**: teto de 50 caracteres (recusa por exceção, não
trunca), recusa de caractere de controle, e reconferência da janela **a cada
caractere** — antes, `_enviar_tecla` barrava mensagem por mensagem em silêncio
e o laço ia até o fim.

### O que continua sem explicação, e está registrado de propósito

**Por que as letras eram aleatórias e por que o `a` nunca aparece.** O login
digita duas strings fixas (`account.login` e `get_password()`); texto repetido
daria bigramas repetidos, e a medição mostra o contrário. A trava fechada
impede o vazamento independentemente da resposta, e a próxima ocorrência agora
deixa rastro: a recusa sai no log com o rótulo (`login`/`senha`) e o tamanho,
sem nunca mostrar o texto.

## 11/09/2026 — o SHIFT do navegador entrava no jogo em segundo plano

Relato: com o jogo em **segundo plano** e o usuário segurando SHIFT no
navegador por alguns segundos, o cliente passava a ler "SHIFT + tecla do bot".
O comando virava outro e a skill não saía.

### A função existia e não funcionava

`Input._liberar_modificadores_fisicos` já mandava `WM_KEYUP` para SHIFT, CTRL e
ALT antes de cada tecla alvo. Ela não tinha efeito porque `_enviar_tecla`
chumbava `LPARAM(0)` — e **um `WM_KEYUP` com `lParam` zerado é malformado**.

O `lParam` de uma mensagem de teclado não é campo livre: é um registro de bits.
Com ele em zero a mensagem afirma duas coisas ao mesmo tempo:

* bit 30 = 0 → *"a tecla NÃO estava pressionada"*
* bit 31 = 0 → *"NÃO está havendo transição para solta"*

Ou seja, descreve um KEYUP de uma tecla que nunca esteve apertada e que não está
sendo solta. O cliente lê o registro, vê a contradição, e descarta.

### A matemática, campo por campo

```
bits  0-15   contagem de repetição      -> 1
bits 16-23   SCAN CODE da tecla         -> scan_code << 16
bit     24   tecla estendida            -> 0
bits 25-28   reservado                  -> 0
bit     29   contexto (ALT apertado)    -> 0
bit     30   ESTADO ANTERIOR            -> 1   (a tecla ESTAVA apertada)
bit     31   ESTADO DE TRANSIÇÃO        -> 1   (está sendo SOLTA agora)
```

`lparam = 1 | (scan_code << 16) | (1 << 30) | (1 << 31)`

Medido nesta máquina:

| tecla | vk | scan code | lParam |
|---|---|---|---|
| SHIFT | 0x10 | 0x2A | `0xC02A0001` |
| CTRL | 0x11 | 0x1D | `0xC01D0001` |
| ALT | 0x12 | 0x38 | `0xC0380001` |

O **scan code** sai de `win32api.MapVirtualKey(vk, MAPVK_VK_TO_VSC)` e nunca de
literal: o VK é lógico e igual em toda máquina, o scan code é **físico** e muda
com o layout. Scan errado é outra tecla.

### O que este conserto NÃO resolve, e está escrito para ninguém supor que sim

Um `WM_KEYUP` na fila da janela conserta o estado de teclado **por thread** —
o que `GetKeyState` devolve quando o cliente processa a mensagem. Ele **não**
toca `GetAsyncKeyState` nem RawInput, que leem o hardware, e **nenhuma mensagem
sintética toca**. Se este cliente ler o estado assíncrono, o vazamento continua
e a saída não existe por mensagem.

O `lParam` malformado era, ainda assim, um defeito real: ele impedia até o
caminho que poderia funcionar. Conserta-se o que está errado e mede-se o efeito.

### Por que a matemática ficou em `core/teclado_win32.py`

`core/inputs.py` estava em **1221 linhas com teto de 1222** na catraca de
tamanho do projeto — ou seja, não podia crescer, e a regra da casa é *mover
conteúdo, não comprimir texto*. Mas o motivo de fundo não é a contagem: montar
um registro de bits do Windows **não precisa saber nada sobre o bot** — não
conhece `hwnd`, nem conta, nem `MODO_DE_TECLA`. É a mesma pergunta que
`core/janelas.py` responde para janelas.

### O que ficou de fora, de propósito

`key_up` e o laço de soltura de `inputs.py` mandam `WM_KEYUP` com o **mesmo**
`LPARAM(0)` malformado — as teclas que o próprio bot solta. O escopo deste
hotfix foi fixado nas duas funções do vazamento de modificadores; o restante
fica registrado aqui para não se perder.

## O PACOTE PARA ENTREGAR — `.exe` para quem não tem Python (19/09/2026)

Pedido do usuário: *"quero enviar para um amigo meu de confiança para ele
testar, de forma simples e rápida, só baixar e executar"* — e, na mesma frase,
a restrição que manda em tudo: *"toma cuidado para não impactar em nada que
temos hoje"*.

`python -m blazesbot.tools.empacotar` (ou `21-GERAR-EXE.bat`) devolve um
`entrega/BlazesBot-<data>.zip` de ~93 MB. O detalhe de cada escolha está no
cabeçalho da ferramenta; aqui fica o que não pode ser desfeito sem saber.

### PASTA, e não arquivo único — não é gosto

O PyInstaller sabe gerar um `.exe` sozinho, e seria melhor de mandar. Não serve:

1. **O bot ESCREVE em `data/`** (o `config.json` com as contas, o placar, as
   estatísticas). No modo arquivo-único isso vai para uma pasta temporária que o
   Windows apaga ao fechar — a configuração sumiria a cada partida.
2. **21 MB de template** seriam descompactados a cada partida, e o usuário não
   poderia pôr um PNG novo na pasta de deletar.

### O que NÃO vai junto

**`data/config.json` nunca entra** — são os logins e as senhas cifradas de quem
empacotou. `BotConfig.load` já trata arquivo ausente criando configuração vazia
(conferido no pacote: 0 contas, sem exceção), então quem recebe começa limpo.
Ficam de fora também `logs/`, `data/memory/` e as medições da máquina de origem.

### As duas linhas de código que o empacotamento exigiu

Nenhuma muda o comportamento de quem roda do fonte — as duas devolvem
exatamente o que devolviam:

- **`core/raiz.py`**: `data/` e `dist/` deixam de ser procurados a partir do
  `__file__` e passam por `raiz_do_bot()`. Empacotado, `__file__` aponta para
  dentro do bundle temporário, onde `data/` não está nem pode estar.
- **`tools/iniciar_exe.py`**: um `chdir` para a pasta do `.exe` antes de subir a
  interface. O Windows lança um programa com o diretório de QUEM lançou, e quase
  todo caminho de dado aqui é relativo (`Path("data") / "templates"`): pelo
  atalho ou pelo "Executar como administrador", o bot subiria em
  `C:\Windows\System32`, não acharia template nenhum e **falharia calado**.

### PyQt6 fora do pacote

A interface antiga não era importada pela web, mas o PyInstaller varria o
pacote inteiro e achava `gui/main_window.py`: ~120 MB de Qt para código que não
rodava, e `--exclude-module PyQt6` resolvia. Desde 26/09/2026 a PyQt6 nem está
instalada e o `gui/` não existe; a exclusão saiu do `empacotar.py`.

### Como isto foi verificado

Não dá para rodar o `.exe` de dentro de um shell comum: ele traz o manifesto de
ADMINISTRADOR (`--uac-admin`, sem o qual `Memory` falha na primeira conta), e o
Windows recusa com "Permission denied". A prova foi um segundo executável, sem
elevação, rodado DENTRO da pasta de entrega: `frozen=True`, diretório corrigido
para a pasta do `.exe`, `dist/index.html` encontrado, um template resolvido pelo
nome através da biblioteca, 257 modelos na pasta de deletar e `BotConfig.load()`
sem arquivo devolvendo 0 contas. O executável de teste foi apagado depois, e o
ZIP conferido: 1593 arquivos, um `.exe`, nenhum `config.json`.

## ATUALIZAÇÃO PELO GITHUB — o botão verde na barra (27/10/2026)

Pedido do usuário: atualizar os amigos sem mandar ZIP na mão, *"executo o .bat
e assim que finalizar já deve aparecer para os usuários"*. Detalhe técnico no
cabeçalho de `core/atualizador.py`; aqui fica o porquê.

- **Publicar:** `22-PUBLICAR-ATUALIZACAO.bat` = `21-GERAR-EXE.bat /publicar`.
  O `empacotar` grava `versao.txt` (`vAAAA.MM.DD-HHMM`) ao lado do `.exe`, e o
  `tools/publicar.py` cria a RELEASE com essa tag via `gh`. O `21` sozinho
  nunca publica.
- **Mais nova, não diferente:** a versão é data e hora do build, de largura
  fixa, então comparar o texto é comparar o tempo. Comparar por "diferente"
  rebaixaria um `.exe` do `21` mandado na mão, mais novo que a release
  (apontado pelo usuário em 27/10/2026, antes de qualquer publicação).
- **Repositório à parte e PÚBLICO** (`brunodgb/BlazesBot-releases`, só ZIPs;
  decisão do usuário). Privado obrigaria o `.exe` a levar um token, e token
  dentro de `.exe` se extrai.
- **Release, não commit numa pasta:** o ZIP (~93 MB) ficaria no histórico do
  git para sempre, e o git do GitHub recusa arquivo acima de 100 MB.
- **No app:** confere ao abrir e a cada 5 min (`TitleBar.vue`; provisório,
  "depois aumentamos" -- 12/h, o limite sem token é 60/h por IP), assíncrono:
  o pywebview roda cada chamada da tela numa thread própria
  (`webview/util.py`, `Thread(target=_call)`), e a consulta tem teto de 10 s.
  Versão nova = faixa fixa abaixo da barra até "Atualizar agora" ou "depois"
  (o bot roda por horas sem ninguém olhando; um toast sumia antes), mais o
  botão verde na barra. "Depois" cala até reabrir o app: ao reabrir, avisa de novo (pedido do usuário). Clicou: baixa, confere tamanho e `.exe` ANTES de fechar, para as
  contas e solta o `atualizar.bat`, que espera o processo morrer, copia e reabre.
- **Preservado (pedido do usuário):** configurações e logs. O ZIP não traz
  `data/config.json`, estatísticas nem `logs/`, e a cópia é sem expurgo -- o PNG
  que o amigo pôs na pasta de deletar sobrevive. Só `_internal/` e `dist/` são
  espelhados (saída de build pura).
- **Nada baixado fica (pedido do usuário):** o ZIP sai logo após descompactar,
  e o `.bat` apaga a pasta temporária inteira no fim, com sucesso ou falha.

**Medido em 27/10/2026** (`.bat` real, desacoplado e sem console, pasta com
"João" no nome): sem console o `timeout.exe` sai na hora e o `find.exe` fica
preso para sempre -- o laço `tasklist | find` virou `Wait-Process -Timeout 60`.
Com o Git no PATH, `find` resolvia para o do Git: os utilitários vão por
caminho absoluto. Depois disso: esperou o PID, preservou config/estatísticas/
logs/PNG do amigo, espelhou `_internal/`, reabriu, e a pasta temporária sumiu.

**Primeiro teste ao vivo (27/10/2026): fechava e não atualizava.** O log do
`.bat` parava na 1ª linha e a temporária ficava. O `cmd` herdava os canais de
entrada/saída do app e morria quando o app saía -- o teste anterior não pegou
porque nele o pai ESPERAVA o `.bat`. Com `stdin/stdout/stderr=DEVNULL`, e o pai
saindo por `os._exit`, 3 de 3 trocaram e reabriram. Teste de atualizador tem
que ter o pai MORRENDO, como no app.

**Auditoria antes da primeira release (27/10/2026):** o ZIP levava 7 recortes
do nick dos personagens (`aprendidos/block_<nick>.png`), 17 prints de tela
cheia em `entrada/` (nick `WizzOfBlazes4`, guild, chat com nomes de outros
jogadores) e um `.claude-flow/` de ferramenta. Nenhum é carregado pelo bot
(o maior template usado tem 9 KB; o print mais leve, 107 KB), então saem pelo
`empacotar._fora_do_pacote`. Uma release pública é permanente.

**Primeira vez:** quem tem uma cópia de antes desta data não tem o botão. A
primeira versão com atualizador vai na mão; daí em diante, pelo botão.

### SEM CONSOLE — e as duas coisas que isso obrigou (19/09/2026)

*"É possível fazer não abrir um terminal de fundo? Preferia que fosse só o bot
aberto."* O pacote passou a ser `--windowed`. O terminal era a rede de
segurança, e tirá-lo sem substituí-la seria voltar ao "não abre e não diz nada":

- **`sys.stdout` e `sys.stderr` viram `None`** num programa empacotado sem
  console. O `StreamHandler(sys.stdout)` que o `setup_logging` cria falharia em
  toda linha. O ponto de partida aponta os dois para **`logs/console.txt`**
  ANTES de qualquer import do bot — depois não adiantaria, porque o handler já
  teria guardado o `None`. O que aparecia no terminal agora é um arquivo que dá
  para mandar.
- **Queda vira CAIXA DE MENSAGEM** (`user32.MessageBoxW`). Sem console não há
  onde piscar um traceback. Vale também para o `SystemExit` do `require_admin`:
  sem elevação o clique não faria nada visível.

Medido: lançado de um shell (que tem console), o processo HERDA o console e
`stdout` funciona — foi assim que o primeiro teste passou sem exercitar nada. A
prova real precisou de `Start-Process` (destacado, como o duplo-clique): aí sim
`logs/console.txt` nasceu, com a saída completa e acentuação certa. E a caixa
foi confirmada pelo processo ficar VIVO esperando o OK.

## 14/12/2026 — as teclas de função do jogo saem da tela e vêm do Keys Setting

Pedido do usuário. As 8 teclas de função do jogo (Sentar, Selecionar a si mesmo,
Seguir, Próximo alvo, Inventário, Lista de amigos, Página 1 da barra, Esconder
jogadores) saíram da aba Teclas. Na chegada ao mundo, `core/teclas_do_jogo.
sincronizar` lê cada uma pelo Lua (`uiHotkeyGetHotkeyCodeInfo`) e a usa. Quem
troca a tecla no jogo (System > Keys Setting) é acompanhado no próximo login e,
desde a releitura (abaixo), na próxima saída da cave ou limpeza da bolsa.
Isto **substitui** o "Atalho Hotbar 1" cadastrado na aba Teclas, descrito mais
acima neste arquivo: a tecla da página 1 agora vem do jogo.

- **Por que não se aceita combinação (medido na Igni004, 14/12/2026).** SHIFT
  postado (só `keydown`, segurado 300 ms com repetição, com scan code) disparou
  só o número, e o jogo respondeu "You are in riding status, you can't operate".
  O jogo lê o modificador do teclado real, que mensagem sintética não toca. Por
  isso função que só tem combinação fica sem tecla e o log avisa. A página 1 com
  SHIFT+1 (padrão do jogo) segue pelos dois cliques no botão de subir.
- **Onde o jogo guarda as teclas.** Um arquivo por conta,
  `misc\account\<login>\account_key_setting.dat`, em texto (`bind <TECLA> <Ação>`),
  só com o que difere do padrão. Há também `role_key_setting.dat`, por
  personagem; que ele seja o da opção "Character's Exclusive Setting" é
  dedução, não medida.
- **O ajuste do jogo.** O bot tira a tecla de `ChangePkMode()` (CTRL+X no padrão,
  ao lado do X de sentar) e as de `MainShortcutPage(2)`/`(3)`, nos dois espaços
  de tecla. A página 1 nunca. `uiHotkeySetHotkeyCode` devolveu `true` 6 vezes e
  `uiHotkeySave` gravou só o arquivo da conta16 (a própria conta). Só grava se mudou algo. Interruptores `AJUSTAR_O_JOGO` e
  `TECLAS_PELO_JOGO` (`core/teclas_do_jogo.py`).
- **A página da barra é lida antes de agir** (`core/hotbar.PAGINA_PELO_JOGO`):
  qual `MainBarShortcutGroup1..3` está visível. Medida nas três páginas na
  Igni004 (14/12/2026): 3, 2 e 1 certos, e o botão de subir desce um degrau por
  clique e para na 1.
- **A Fada.** A tecla de Seguir vinha vazia em todas as contas. Onde o jogo tem
  P = `FollowTarget` (padrão), a Fada da HH/PCP passa a seguir o líder por ela.
  Não medido ao vivo.
- **Alternativa reprovada (não medida): disparar `MainShortcutPage` pelo
  despachante de ação do gate.** O `client.exe` do disco é empacotado e o objeto
  de evento só existe na memória viva, então não deu para ler como montá-lo.
  Fica como pendência.

### A releitura no meio da sessão: o ponto que o ciclo já atravessa

Decisão do usuário (14/12/2026): a troca no Keys Setting tem de valer sem
relogin, **sem botão na tela e sem relógio**, num ponto que o bot já atravessa.
A leitura, a gravação no config e o esconder jogadores ficam numa função só,
`core/teclas_do_jogo.atualizar(pid, hwnd, keys, config, farms, log)`, que mora
no `core/` porque tudo o que ela importa é do `core/`. A chegada ao mundo e os
dois pontos abaixo chamam a mesma. Na releitura o log só fala se algo mudou.

Candidatos medidos no log (`logs/dev/blazes-dev.jsonl`, 14/12/2026 02h–06h):

| ecossistema | candidato | frequência medida | escolhido |
|---|---|---|---|
| BC, HH, Hollow, PCP | passagem de um estado DENTRO da cave para um FORA (`bot/rotina_de_cave.py`, depois do estado) | HH conta02 31 em 4 h (`sair`→`manutencao`); BC conta01 26 em 4 h (`sair`→`ate_a_entrada`); Hollow conta03 4 em ~1,3 h (`at_ssc`→`decidir`, 13/12 22h–23h); PCP sem rodada no log | **sim** |
| HH | `manutencao` / venda | só a HH; a venda não roda toda run | não |
| APP | limpeza da bolsa (`bot/chegada_ao_mundo.limpeza_que_rele_as_teclas`) | 62–64 em 4 h em cada uma das 4 contas (~16/h, a cada 16 voltas) | **sim** |
| APP | antes de cada volta (`antes_de_cada_volta`) | ~250 voltas/h: um relógio disfarçado | não |

Por quê:

- **A saída da cave serve às quatro caves num lugar só.** É o laço comum, e o
  estado novo está fora de `ESTADOS_DENTRO_DA_CAVE`: fora do boss e do último
  trecho da HH (os dois são estados de dentro, ver `_pode_reiniciar_agora`),
  sem combate. Uma leitura por passagem, entre estados, sem espera nova (a
  leitura é uma chamada ao gate). A `manutencao` e a venda seriam um ponto por
  cave, e a venda não roda toda run.
- **No APP, a limpeza da bolsa.** O APP não tem cidade; a limpeza roda entre
  voltas, conta tentativas e sempre anda. A tecla do inventário passou a ser
  lida a cada limpeza: posta no jogo depois do começo, a limpeza liga sozinha.
- **Teclas guardadas antes da leitura.** Só duas: a da página 1 em
  `garantir_barra` e a do inventário na limpeza do APP (`supervisor.py`). As
  duas passaram a ler `keys` na hora. O TAB do APP já era função
  (`tecla_de_alvo=lambda: teclas.next_target`).
- **Limite.** APP com a limpeza desligada (`apagar_lixo_a_cada` 0) ou com o
  deletador desligado não relê: só no relogin. Conta parada, fora de cave e de
  APP, também só no relogin. Tecla de esconder jogadores trocada: a antiga
  fica presa até o relogin.

### O build falhava uma vez sim, uma não

A primeira execução depois de mexer na pasta de entrega falhava; a segunda
passava, sempre. O PyInstaller escreve por cima do que está lá, e o `.exe` de
9 MB recém-gravado costuma estar com um handle aberto — antivírus varrendo,
Explorer gerando miniatura, um terminal parado dentro da pasta. Agora a pasta
anterior é APAGADA antes, com três tentativas e 3 s entre elas, e a falha que
sobra diz o que fechar. (Essa espera subiu o teto geral da catraca de espera
cega para 251, com o porquê no próprio teste: ferramenta de empacotar não é
caminho quente, e o que se espera — o Windows soltar um handle — não tem
observável deste lado.)

O erro do PyInstaller também parou de ser engolido: era `check=True`, e o
traceback do `CalledProcessError` enterrava a única mensagem que dizia o que
houve.

## O laço comum das caves — `bot/rotina_de_cave.py` (26/09/2026)

Decisão Q17 da auditoria de 25/09. `BossRushRoutine.run` e `HHRoutine.run` eram
o MESMO laço de estados (164 e 111 linhas) e já tinham divergido — o sintoma que
a regra de reuso existe para evitar. Subiu para `RotinaDeCave`: o laço é um só,
cada cave declara o que ele pergunta (`NOME`, `CAVE`, `LARGADA`, os passos, o
estado inicial e o de recuperar) e entra pelos ganchos (`_anunciar_a_largada`,
`_antes_do_laco`, `_ao_comecar`, `_a_cada_volta`).

### O defeito que a divergência escondia

O BC chamava `logmodo.limpar()` no `finally` do laço. O supervisor só grava a
queda (`_registrar_queda`, no `except` de `_run_session`) DEPOIS que o
`Disconnected` sai do laço — e aí a fase já tinha sido apagada. Toda queda do BC
ia para o Histórico de Quedas sem dizer o que o bot estava fazendo. A HH não
limpava, e por isso as quedas dela têm fase. (No `logs/quedas/quedas.jsonl` de
26/09 as 11 quedas com fase são todas da HH; o BC não roda desde antes disso, e
o defeito foi achado lendo o código, não o registro.)

Agora a limpeza é só na SAÍDA LIMPA (farm desligado, limite de runs): as saídas
do laço são `break`, e o `limpar` fica depois do `try`/`finally` — uma exceção
o pula. Travado por
`test_rotina_de_cave` (removido em 06/10/2026).

### O que mudou de comportamento

- A HH ganhou o que só o BC tinha: o cronômetro por estado
  (`hh.estado.<ESTADO>`) e a linha "`<ESTADO>` levou N s -> `<PRÓXIMO>`" no log.
- O BC grava a fase em minúsculas no JSON de dev, como a HH. A frase do
  Histórico não muda: `quedas.frase_da_fase` compara em maiúsculas.
- O despacho é pela convenção `_do_<estado>`; o `_HANDLERS` do BC saiu.
  `test_rotina_de_cave` (removido em 06/10/2026) trava as
  duas caves.
- Os passos do BC entre estados (0,06/0,15 s) eram literais dentro de uma
  expressão e não apareciam no `TEMPOS.md`; viraram `PASSO_DENTRO_DA_CAVE` e
  `PASSO_FORA_DA_CAVE`, como na HH.
- As duas rotinas passaram a ser conferidas pelo `test_sem_chamada_orfa.py`: o
  `getattr` do laço as tirava de lá.

### O que NÃO subiu, e por quê

- **Os passos:** números medidos e diferentes (BC 0,06/0,15; HH 0,05/0,4).
- **`_falhar`:** o BC conta falhas seguidas e reavalia a partir da quarta; a HH
  não conta.
- **`_guard`:** o BC consulta o `Watchdog` dele e vê a morte; a HH usa
  `ctx.check_watchdog()` e respeita a pausa.

### Reprovado: promover também a espera fatiada (`_dormir` × `tick`)

Estava no `CLAUDE.md` como candidato de promoção. Lidas lado a lado em
26/09/2026, as duas não são duplicata: é a mesma ideia (dormir em fatias e
conferir algo entre elas, umas cinco linhas) com quatro contratos diferentes.

| | `app/executor._dormir` | `BotContext.tick` |
|---|---|---|
| parar | devolve `False`; quem chama decide | levanta (`StopRequested`, `FarmDesligado`, `Disconnected`) |
| relógio | soma as fatias dormidas | prazo em `monotonic()` |
| duração | exata — é o tempo da linha da macro | sorteada (`jitter`), contra assinatura de cadência |
| entre fatias | `_continuar()` e o pulso do time | pausa, watchdog e `raise_if_stopped` |

Unificar pediria uma função com quatro chaves para dois chamadores — pior que as
duas. E o relógio somado não é detalhe: `test_laco_simples_do_app` (removido em 06/10/2026)
troca o `time.sleep` do executor por `dormidas.append` e confere a soma; com
prazo em `monotonic()`, a espera giraria até o relógio de verdade andar.

## A captura nunca foi PrintWindow — `captura.TENTAR_PRINTWINDOW` (27/09/2026)

Achado A16 da auditoria. O pywin32 do `.venv` (312, Python 3.14.6) **não expõe
`win32gui.PrintWindow`** (`hasattr` = False, também no Python do sistema). Toda
captura levantava `AttributeError` no primeiro degrau, o `except` transformava
isso em "quadro indisponível" e a cascata caía no BitBlt. O BitBlt devolve o
conteúdo certo de cada janela (7/7 janelas distintas par a par, medido), então
não havia dano funcional. O custo era o GdiPool trocar de modo duas vezes por
captura: `GdiPool.ensure` n=1180 em ~3 min, 37% do custo de
`_capture_with_pool` (3,74 ms de média).

**A correção é um interruptor calculado, não um número:**
`TENTAR_PRINTWINDOW = hasattr(win32gui, "PrintWindow")`. As quatro cascatas
repetidas viraram uma (`_cascata`). Se um pywin32 futuro trouxer o PrintWindow
de volta, o degrau religa sozinho. Travado por
`test_captura_sem_printwindow` (removido em 06/10/2026), que força o interruptor ligado.

**Leitura dos comentários antigos:** onde o código diz "o PrintWindow devolve
quadro preto em cliente DirectX fora de primeiro plano" (`login.py`, `team.py`,
`ui_do_jogo.py`, `memory.py`, `main.py`), leia "a CAPTURA devolve preto". O
sintoma é real e foi medido, mas quem o produz é o BitBlt. A regra da sonda
antes da captura (`INVARIANTES.md`, "Login e relogin") continua valendo: ela
descreve o `WM_PRINT` síncrono do Win32 e protege o vigia se o degrau religar.

---

## 19/10/2026 — Texto do jogo independente da suavização de fonte do Windows

**O pedido:** o bot tem de funcionar com qualquer configuração de fonte do
Windows. No PC de um amigo a "suavização de bordas das fontes de tela" foi
desligada em 17/10 (~19h, visível nos recortes de aviso guardados pelo bot) e
o login travou: o nome do servidor caiu para 0,777 e o "Connection succeed."
deixou de ser reconhecido. Em 18/10 o time também não se formou: quem convida
não achou a aba Block 24 vezes (código ANTERIOR às correções da caixa do nick).

**A receita proposta foi binarizar a captura (Otsu) e baixar o limiar.**
Medida antes, nos pares reais — o mesmo elemento com a fonte suavizada e sem
suavização, todos PNG capturados pelo bot — com a margem entre o PIOR
positivo e o MELHOR negativo (o elemento ausente):

| técnica | "succeed." | título Block List | caixa do nick |
|---|---|---|---|
| cinza (o de hoje) | 0,194 | 0,329 | 0,197 |
| máscara de texto ≥200 | 0,214 | 0,210 | 0,345 |
| desfoque σ=1 | 0,163 | 0,154 | **−0,059** |
| Otsu | 0,116 | 0,155 | **0,055** |
| modelo "endurecido" sintetizado | 0,189 | 0,301 | 0,291 |

Nenhuma transformação aplicada igual aos dois lados converte uma aparência na
outra: o Windows sem suavização desenha **outra forma de letra**, não outro
tom. Elas sobem a nota do positivo E a do negativo — o desfoque chega a casar
mais a tela SEM a caixa do nick do que a tela com ela. Binarizar globalmente
deixaria o bot pior; reprovado.

**O que entrou (`vision.VARIANTES_DE_FONTE`):** o modelo de cada aparência,
recortado de quadro REAL no mesmo ponto do de fábrica, consultado com o mesmo
limiar (`TemplateLibrary.variantes`). Hoje: caixa do nick, "Connection
succeed." e o título Block List. O nome do servidor ficou de fora de
propósito: ali a decisão é relativa (o nome que VENCE a linha, folga ≥0,39 lá).
Onde ainda não há captura da outra aparência — título "Friend List" e a caixa
de convite na conta de reset — o bot **grava o quadro** quando não acha o
elemento (`logs/avisos/*-nao-vist*.png`): a falha seguinte traz o modelo.

**ClearType:** este PC está em ClearType e o texto do JOGO sai em tons de cinza
(sem franja colorida nos recortes) — o jogo não usa subpixel. Na prática são
duas aparências. O início de toda sessão grava qual era
(`core/fonte_do_windows.py`).

## A cave presa sem fechar run: vai-e-volta da janela, depois para (23/10/2026)

Log de um amigo: a BC ficou 6h46 na porta sem abrir o diálogo do Skull Herald
(o contador de falhas zerava a cada volta, e o teto de 60 min se repetiu seis
vezes) e, depois da run 4, 55 min com uma caixa na frente da venda e a Fay sem
abrir — até ele parar o bot. Decisão do usuário: NUNCA fechar o jogo com o
personagem no mundo (a fila de login dele custou 3h45 na mesma noite);
primeiro "mexer na resolução", um vai-e-volta da janela em degraus lentos que
devolve o tamanho que ele deixou; se nem isso destravar, PARAR e avisar.

`RotinaDeCave._vigiar_o_progresso`, a cada volta do laço: run fechada zera o
relógio; `TETO_SEM_FECHAR_RUN` (BC e HH: 1 h, o mesmo de
`bc/routine.MAX_SEGUNDOS_ENTRADA`) estourado a 1ª vez faz o vai-e-volta
(`_mexer_na_resolucao`, 64 px em 4 degraus de 0,5 s, ida e volta, pelo
`core/janelas.arrastar_o_cliente` que subiu do login); a 2ª guarda a prova
(`bot/prova_de_travamento`) e para a conta com o motivo (`_desligar_a_funcao`).
Na porta da BC o laço interno da entrada já dura 1 h, então o pior caso é ~2 h,
não 8. O PCP não declara o teto (fica de fora). Não medido: se o vai-e-volta
destrava alguma coisa — é a hipótese do usuário; o log vai dizer.

**13/11/2026, decisão do usuário:** desligar só com **480 min** sem fechar run
(`HORAS_SEM_FECHAR_RUN_PARA_DESLIGAR`), contados do mesmo começo; o vai-e-volta
continua em 1 h. Motivo: o corte de 2 h desligou o BC do Bob às 02:48 num laço
que já foi corrigido (`docs/decisoes/venda.md`, 13/11/2026); "tem que ficar
rodando, a menos que dê erro ou seja parado manualmente".

## Um clique no console congelava todas as contas (27/10/2026)

- **Sintoma:** a conta01 parada no fim da cave depois do boss, "sem gerar log", e
  as contas do APP mudas junto. O processo vivo.
- **Medido:** cada conta escreveu UMA linha a mais no log de dev e parou para
  sempre (APP 12:57:53-55, conta01 12:58:25, conta12 13:02:41). O registro
  passa primeiro pelo handler do logger `blazes` (o jsonl de dev) e depois sobe
  para a raiz, cujo PRIMEIRO handler é o console (`main.setup_logging`). Com a
  janela preta do bot em modo "Selecionar" -- QuickEdit, basta um clique nela --
  o Windows congela a escrita no console, e todo thread que loga fica preso ali.
- **Correção:** `main.desligar_a_selecao_do_console()` tira o
  `ENABLE_QUICK_EDIT_MODE` ao montar o log. Copiar texto do console continua pelo
  menu da janela (Editar > Marcar). Destravar na hora, sem a correção: Esc na
  janela do console.

**Relógio fino do processo (`core/relogio_fino.py`, 01/11/2026).** O Windows
arredondava toda espera para o tique de ~15,6 ms: `Event.wait(0,05)` durava
62,2 ms medido no processo do bot (61,9 ms na auditoria), `(0,25)` 263 ms. Com
`timeBeginPeriod(1)` (ligado ao importar `core/cronometro.py`, que o
`BotContext` importa; devolvido no `atexit`): 50,4 ms. Desde o Windows 10 2004
vale só para o processo do bot. Estimativa da auditoria: 1-6 s por run entre
combate (volta de golpe ~179 -> ~167 ms) e navegação. Interruptor `RELOGIO_FINO`.

## Pausa de teste por conta, por arquivo (07/11/2026)

**Problema.** O teste ao vivo feito pela IA precisa tirar o bot de cima de UMA
conta. O botão Pausar é global (um `threading.Event` do `BotManager` passado a
todos os supervisores) e mora na janela pywebview, que a IA não alcança; não
havia canal externo nenhum (nem CDP em produção, nem vigia do `config.json`).

**Escolha.** Arquivo de arrendamento `data/pausa_de_teste/<login>` com o prazo
em epoch, lido a cada `is_set()` por `PausaDaConta` (global OU arquivo). O
`BotContext.wait_if_paused` já pergunta a pausa antes de toda tecla e clique, e
o login usa o mesmo `pause_check`, então a pausa de teste segura tudo que a
global segura.

**Alternativas reprovadas.** (1) Pausa global por arquivo: congelaria o farm de
todas as contas para testar uma. (2) Desmarcar `enabled` no `config.json`: o
gerente só sincroniza por chamada da interface, não lê o arquivo. (3) Pausa sem
prazo: um teste que morre deixaria a conta parada até alguém notar.

**Custo.** Um `read_text` de arquivo inexistente por `is_set()` (FileNotFoundError,
microssegundos); o caminho quente é `wait_if_paused` antes de cada tecla.

## Memória do próprio bot: o OpenBLAS do numpy com uma thread (15/11/2026)

**Sintoma (usuário).** "Antes o BlazesBot usava em torno de 100 MB e agora está
em quase 300 MB." Medido no `blazesbot.web_app`: 223 MB de conjunto de trabalho,
969 MB de memória privada e 86 threads com só 13 min de vida (com 5,1 h eram
1.103 MB). Quase tudo é custo de ARRANQUE, não vazamento que cresce.

**Causa medida.** Mapa de regiões do processo (`VirtualQueryEx`, elevado): 23
alocações privadas de exatamente 32 MB (~736 MB). É o OpenBLAS do numpy
(`libscipy_openblas64`): no `import numpy` ele cria uma thread e um buffer de
32 MB por núcleo, e esta máquina tem 28. Só o `import numpy` leva um processo
de 9 MB para 758 MB de privada e de 4 para 27 threads. Os suspeitos do
ClientGate (imagem de 15 MB do client.exe, handle e mutex por gate,
`_Win32Coleta`) foram lidos e não retêm nada.

**Correção.** `blazesbot/__init__.py` faz
`os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")` antes de qualquer import
de numpy. Medido: `import blazesbot.web_app` + numpy = 30 MB de privada e 4
threads. O bot não faz álgebra linear (OpenCV e numpy elemento a elemento), e
uma multiplicação 1024×1024 continua levando 20 ms. `setdefault` deixa a
variável de ambiente sobrescrever.

**Alternativa reprovada.** `threadpoolctl` em tempo de execução: os buffers já
foram alocados no import, e seria dependência nova para um caso que a variável
de ambiente resolve.

## Guild Token: 4 tentativas antes do Return Charm (23/11/2026)

`vendedor.TENTATIVAS_DO_TOKEN` 10 -> 4 (primeiro 2; o usuário pediu 4 logo depois). Usuário: *"o bot tenta quantas vezes o
guild token? (...) está tentando usar várias vezes e não está indo, então o
ideal era usar o return charm; se tentou algumas vezes desiste e troca para o
return charm"*. Medido na conta01 (Hollow, porta do SSC, 23/11 00:23): 10
tentativas do token em recarga, 82 s parada, e a pedra chegou a Stone City em
2 s. Vale para BC, HH e Hollow (`bot/retorno_a_cidade.voltar`). A regra das 3
pedras não mudou.

**Token em recarga, pelo jogo (30/11/2026).** Mesmo com 4, 26 de 94 retornos de
28 a 30/11 (log de dev arquivado) gastaram as 4 tentativas, ~32 s, com o token
em recarga (ex.: conta01 17:48 e 17:53, poucos minutos depois de usá-lo). O jogo
diz isso antes de apertar: `uiItemGetBagItemMaskValueByObjectId(obj)` (de 1, acabou
de usar, a 0, pronto; `docs/LUA-DO-CLIENTE.md`, "Escuta"). Com o token achado na
bolsa e a recarga dele pendente, `retorno_a_cidade._token_em_recarga` pula direto
para a pedra (interruptor `RECARGA_DO_TOKEN_PELA_MEMORIA`). A recarga GLOBAL (~1 s
depois de qualquer skill ou item) também aparece na máscara: na conta01 lutando o
token leu 0,898 e a pedra 0,435 no mesmo minuto; por isso relê até 1,5 s antes de
decidir. Só pula se a recarga que falta (fração x 600 s) passa das 4 tentativas
(~32 s: 2 de 94 retornos chegaram pelo token na 2ª, no fim da recarga), se a
leitura é menor que 0,99 (1 pode ser "indisponível": a skill 201 ficou em 1) e se
o jogo mostra pedra na bolsa. Fora disso, tenta o token como antes. Não contraria o "não esperar a contagem" de 23/11: aquela era o
relógio interno do bot; esta é a do jogo. A pedra que falhou agora diz quando o
jogo mostra 0 na bolsa (a conta02 estava com 0 em 30/11 23:40).

## Atualização ao vivo no DEV, disparada pelo commit (24/11/2026)

Usuário: *"existe alguma forma de fazer atualizações em tempo real, para que
não precise ficar reabrindo o bot? só aqui no nosso ambiente DEV"*; depois:
*"a ideia é nunca precisar reabrir mesmo em mudança grande (...) desde que não
quebre o bot e nem faça ter testes errados"*.

COMO FICOU (`core/recarga_ao_vivo.py`, ligado pelo `web_automacao._aquecer`):
- O gatilho é o COMMIT, nunca o salvar: o código já passou pelo portão, e o
  fonte sai do próprio commit (`git show`). Edição não commitada, nossa ou da
  sessão vizinha, nunca chega ao bot.
- `core/recarga_classificador.py` decide pelo AST; o vigia confere no processo
  vivo a constante copiada (`from x import NOME`), o `self.X` que os objetos
  vivos não têm e a função em execução (espera até 60 s). Seguro: o `jurigged`
  troca o código no lugar, e os objetos mantêm o estado.
- O resto -- e a dúvida -- vira REINÍCIO EM PONTO SEGURO (`core/reinicio_seguro.py`):
  as caves devolvem o controle entre estados (`rotina_de_cave.run`) e esperam;
  a APP segue; quando nenhuma cave está no meio de um estado (teto 600 s, não
  medido), `tools/relancar_o_bot.py` espera o processo sair e abre o bot com
  `--iniciar`. Os clientes do jogo nunca fecham (conferido em
  `logs/dev/relancar.txt`). A contagem de venda do BC foi para o disco no
  mesmo dia (`bc/runs_desde_a_venda.py`) para o reinício não lotar a bolsa.
- Log `blazes.recarga`: "vigia ligado no commit X", "commit X aplicado a
  quente: ...", "reinício pedido (...)". Análise de antes/depois separa por
  essas linhas.
- Teste ao vivo de outra sessão: `data/dev/SEGURAR_RECARGA` existe = nada é
  aplicado; os commits saem juntos quando ele some.
- No `.exe`, nunca (`sys.frozen`); sem `jurigged` instalado, todo commit do
  bot reinicia.

PROVADO fora do jogo (repo git temporário, thread chamando as funções, texto
acentuado e CRLF): corpo e constante trocados a quente; edição não commitada
ignorada; `__init__`, `self.X` novo, função em execução e constante copiada
pedindo reinício. Mudança de waypoint em `mapa_hh` REINICIA: as rotas são lidas
na carga por `TRECHOS_DOS_BOSSES`.

REPROVADO: troca a quente de tudo (objeto vivo segura a forma velha da classe e
a thread segura o frame velho; erra calado) e processo por conta com
reinício um a um (refatoração de memória, ClientGate, config e ponte).

## Entrar em cave pela aba própria (07/12/2026)

Origem: o "Enter Cave" da aba Caves do RaaskiBot 4.13 e o `CaveEnter` do FaustoBot
(`RequestIntoEctype:cave?id=N` até o personagem sair da porta). Lista das 23 caves e
ids iguais aos deles; todos os ids têm NPC em `dados_do_mundo.ENTRADAS_DE_CAVE`.

- **Decidido:** módulo `bot/entrar_na_cave.py` (sem `BotContext`, roda com o bot parado),
  uma thread por personagem; ponte em `web_entrar_em_cave.py`; métodos do pywebview no
  mixin `PonteDaEntrada` (`web_automacao.py`), porque `web_app.py` está no teto herdado.
- **Cadência e reciclagem do chat iguais às do bot (usuário, 07/12/2026):** usa
  `pedido_de_entrada.PASSO_DA_DISPUTA` e a `Rajada` (desde 11/12/2026) e chama
  `reciclagem_do_chat.reciclar` no começo e a cada `RECICLAR_O_CHAT_A_CADA` (1 min, pedido do usuário; desde o mesmo dia o Zelador usa a mesma cadência, antes 5), no lugar do
  `Zelador` (que só existe com o supervisor). Antes eu tinha posto 0,12 s por medo do
  vazamento de 14/11 (`hh.md`); sem a reciclagem esse medo valia, com ela não. O teto de
  5 min da fonte SAIU (usuário, 07/12/2026): fica tentando até entrar ou o usuário parar.
- **Sem trava do bot (pedido do usuário, 07/12/2026):** lista TODOS os personagens pelo nick
  (`last_char_name`, nunca o login) e deixa entrar mesmo os que o bot está usando; a recusa
  global com o bot rodando saiu. Risco: o bot e a aba disputam o mesmo cliente.
- **A mais que a fonte:** `Interact` no NPC da porta se ele está na lista de entidades.
- **NÃO medido ao vivo:** nenhuma entrada foi feita no jogo por esta aba. Código pronto e
  não medido é hipótese (regra "memória e comando primeiro").

## Vários pedidos de entrada no mesmo quadro: a Rajada (11/12/2026)

Pedido do usuário: *"o maior número de tentativas por segundo em todas as caves
… o que der para ser para todas as caves é o que vai prevalecer"*. Antes, a
disputa mandava um `RequestIntoEctype` por chamada ao ClientGate, e o gate roda
UMA chamada por quadro do cliente: a cadência era o FPS na porta.

Medido (log `entrada/MEDIÇÃO`, sondas `fps`, `saude` e `entrar --lua N`):

| onde | como | quadros/s | pedidos/s |
|---|---|---|---|
| BC, conta01 | 33 ms (horário de 30 FPS) | 30,5 | 30,0 |
| BC, conta01 | 16 ms (60 FPS) | 34,5 | 34,4 |
| HH, conta02 | 33 ms | 30 | 30,2 |
| HH, conta02 | 16 ms (60 FPS) | 62,4 | 61,8 |
| BC, conta01, 20 s cada | Lua com N `uiPost`, N = 1 / 2 / 4 | 30,3 | 29,6 / 59,3 / 119,4 recusas no chat |
| PC do Bob (log de 29/11) | 1 por chamada + pausa fixa antiga | ~15 | 9,9 |

- **Por que não o FPS:** na porta da BC o quadro custa ~29 ms (muita gente
  carregada); 60 FPS dá só +15% lá, e no PC do Bob o quadro é ~66 ms. O FPS
  depende da cave e do PC; a Rajada não.
- **O que ficou:** `pedido_de_entrada.Rajada` manda N pedidos num trecho Lua
  (`for i=1,N do uiPost("RequestIntoEctype:cave?id=X") end`), N = alvo por
  segundo × tempo médio da chamada, entre 1 e `MAX_PEDIDOS_POR_QUADRO`. Alvo
  `ALVO_DE_PEDIDOS_POR_SEGUNDO = 240` (era 120 no primeiro commit): 8 por
  quadro a 30 FPS, 4 a 60, 16 no PC do Bob. Vale para BC, HH, PCP, Hollow/LW (`PedidoDeEntrada`) e para a aba
  Entrar em cave. Falhou a Lua: o pedido de sempre, 1 por quadro. Reserva:
  `PEDIDOS_PELA_LUA = False`.
- **O servidor responde a cada um:** as linhas de recusa no chat
  ("Scenario just reached maximum amount limit") acompanharam os pedidos
  (119,4 de 121,2/s), sem erro e sem corte de conexão.
- **Risco vigiado:** cada recusa é uma linha no chat (o vazamento de 14/11,
  `hh.md`); o Zelador recicla a cada minuto. A linha `entrada/MEDIÇÃO` agora
  traz pedidos/s reais, os pedidos por chamada e os MB do cliente.
- **`uiPost` com outro comando já derrubou** (aceite de quest, WBOT). Com o
  pedido de entrada, não. Não use a Rajada para outro comando sem medir.
- **No bot, ao vivo (conta02, HH, 11/12/2026 23:34-23:36):** 119,5-120,7
  pedidos/s, 4 por chamada, volta 33,2 ms, cliente parado em 781 MB; a lista
  do chat chegou a 7.197 linhas no minuto, quando o Zelador pediu a reciclagem.
- **Sonda, 2 min (conta01, BC, 4 por quadro):** 121,1 pedidos/s, 120,6 recusas/s,
  0 erro; cliente 860 -> 877 MB. Hipótese: o teto da lista do chat entre duas
  reciclagens (~7 mil linhas), reaproveitado depois. A conferir: os MB da linha
  `entrada/MEDIÇÃO` em disputas longas; subindo sem parar, baixe o alvo.
- **O teto (sonda, conta01, BC, 20 s cada):** N=8 241,5 pedidos/s, 238,8
  recusas/s, 30,2 quadros/s, 882 -> 882 MB, 0 erro; N=16 466,3 e 462,5/s, 0
  erro, mas 29,1 quadros/s e p90 da chamada 61 ms (46 com N=8). O servidor não
  mostrou limite; o cliente, sim. Ficou 240.
- **Não está provado** que pedir mais vezes faça entrar antes (`pedido_de_entrada`,
  docstring). Régua: segundos de disputa por entrada (sonda `disputas`).

**Atualização de 15/12/2026:** o A/B N=1 x N=8 mostrou mais entradas por hora
pedindo com N=8. O alvo adaptativo de 240 pedidos/s foi substituído por N=8
fixo por quadro; em 30 FPS isso equivale a ~240 pedidos/s. O detalhe e os
limites da comparação estão em `docs/decisoes/hh.md`.

## 13/12/2026 — `client_pids()` lenta travava login, tela e vigia

O `ef293f2d` passou a pedir `num_threads` no `psutil.process_iter`, para não
tomar a cópia congelada da limpeza de memória por um cliente. No Windows esse
atributo consulta o sistema inteiro uma vez por processo: a chamada foi de
0,02 s para 4,5 s (456 processos). O login reconhece as janelas dentro de
`_LOCK_JANELAS`, uma conta por vez: depois de cada reinício a 12ª conta esperou
até 90 s parada (às 21:16 eram ~1 s). A tela e o vigia chamam a mesma função,
e a janela do bot ficou lenta até para arrastar. Agora as threads são contadas
só dos `client.exe`: 0,14 s para 12 clientes.
