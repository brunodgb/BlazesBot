"""Gerenciamento de pet compartilhado entre ecossistemas.

A lógica de alimentação do pet é a mesma para BC e APP: respeitar um intervalo
configurado, alimentar fora de combate/desmontado, e tratar o caso de "nunca
alimentou ainda" (quando `feed_on_start = False`).

Este módulo mora no `core/` porque NÃO sabe que ecossistema existe -- recebe
funções de leitura/ação e devolve decisões puras.

===========================================================================
A CADÊNCIA É FIXA, E ISSO É PEDIDO DO USUÁRIO (25/08/2026)
===========================================================================

*"É importante que a comida do pet só seja depois do tempo estipulado. Caso
esteja fora da cave e passar o tempo, você alimenta na próxima vez que entrar,
mas já vai contando para o próximo uso, para não dar tempos errados e ele acabar
ficando em comida X vezes ao dia -- por exemplo, se configurar a cada 50 minutos
tem que alimentar 28,8 vezes por dia."*

E o motivo dele: *"para o pet no jogo o tempo vai passando e vai gastando a fome
dele; se chega a 0 ele automaticamente some."*

---------------------------------------------------------------------------
A DIFERENÇA ENTRE ANCORAR NO VENCIMENTO E ANCORAR NA REFEIÇÃO
---------------------------------------------------------------------------

A versão anterior guardava o INSTANTE DA ÚLTIMA REFEIÇÃO e somava o intervalo a
partir dele. Com atraso, a cadência escorregava:

    intervalo 50 min, venceu 10:00, o bot só conseguiu alimentar 10:12

        ancorado na refeição   -> próxima 11:02   (escorregou 12 min)
        ancorado no vencimento -> próxima 10:50   (a grade não se move)

Doze minutos por atraso, ao longo de um dia, viram refeições a menos -- e o pet
some por fome, que é exatamente o desfecho que se quer evitar. Aqui a grade é
fixa: o atraso encurta AQUELA refeição, não desloca as seguintes.

---------------------------------------------------------------------------
A GRADE TEM QUE SOBREVIVER A REINÍCIO -- E ISSO É DEPENDÊNCIA CRUZADA
---------------------------------------------------------------------------

MEDIDO EM 27/08/2026, no `logs/dev/blazes-dev.jsonl`. A conta de APP
`conta08` (intervalo de 51 min) reiniciou o executor **12 vezes em 88
minutos** -- relogin, religar o modo, queda de janela. Como o APP nascia com
`PetFeeder()` sem grade, cada reinício caía no braço "grade não iniciada" e
RE-ANCORAVA o vencimento em `agora + 51 min`. Nenhuma sessão viveu tanto:

    23:56:33 -> 00:41:28   45 min de sessão, 51 min de intervalo
    00:42:46 -> 00:54:46   12 min
    00:55:09 -> 00:56:08    1 min
    ...

Resultado: **zero refeições em 123 minutos**, com o relógio sempre parecendo
correto. E o defeito PIORA quanto mais o bot cai, porque cada queda zera a
conta -- a única coisa que ele nunca faz é vencer.

O BC não tinha o problema porque lia e gravava `settings.pet.proxima_comida_em`
por fora, no `bc/combat.py`. Isso era metade da regra vivendo num ecossistema
só. Agora a persistência mora AQUI, na forma de um `gravar` opcional:

    PetFeeder(vence_em=<do disco>, gravar=<função que grava no disco>)

**DEPENDÊNCIA CRUZADA -- quem usa:** `bot/bc/combat.CombatEngine` (grava em
`settings.pet.proxima_comida_em` + `config.save()`) e
`bot/app/executor.ExecutorDeMacro` (mesmo destino, por funções que o
`bot/supervisor` injeta -- o executor não conhece `BotConfig`). Mexer aqui mexe
nos dois.

**O QUE NÃO SUBIU, e por quê:** o CAMINHO do disco. `core/` não sabe que existe
`config.json`, nem que existe conta. Ele recebe uma função de uma linha e a
chama; quem monta a função é o ecossistema.

**QUEM PASSA `gravar` É RESPONSÁVEL POR NÃO LEVANTAR.** Falha de gravação não
pode derrubar uma run: o pior desfecho aceitável é a grade voltar ao que estava
no disco. As duas pontas engolem e logam.

---------------------------------------------------------------------------
GRAVAR TAMBÉM QUANDO A GRADE APENAS COMEÇA
---------------------------------------------------------------------------

`deve_alimentar` grava nos DOIS momentos em que `_vence_em` muda, e o segundo é
o que consertou o APP: quando a grade NASCE (primeira pergunta, sem
`feed_on_start`), ela já vai para o disco. Sem isso, uma sessão curta continuava
jogando fora o relógio que ela mesma acabou de criar.

---------------------------------------------------------------------------
SEM FILA
---------------------------------------------------------------------------

Se o atraso for maior que um intervalo inteiro (bot parado uma hora, por
exemplo), a grade seria alcançada com duas ou três refeições seguidas. Isso não
alimenta melhor: a barra de comida tem teto e o excedente vira ração jogada
fora. Então, quando o atraso passa de um intervalo, a grade é RE-ANCORADA no
presente em vez de acumular dívida.
"""
from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable

# ===========================================================================
# QUANTO TEMPO A COMIDA PRECISA ANTES DA PRÓXIMA AÇÃO
# ===========================================================================
#
# NÃO É ESPERA DE CORTESIA -- É A JANELA EM QUE A AÇÃO SEGUINTE CANCELA O ITEM.
#
# MEDIDO NO LOG EM 27/08/2026 (`logs/dev/blazes-dev.jsonl`, conta `conta01`). O
# preparo de entrada (`BossRushRoutine._do_preparar_dentro`) dá a comida e MONTA em seguida, e as
# três alimentações do log têm exatamente a mesma forma:
#
#     +0.0s  Alimentando o pet (a cada 56 min)      <- a tecla sai aqui
#     +0.6s  Não estou montado; montando antes de atravessar a cave
#     +0.7s  Barra de atalhos na página 1 (montar)  <- tecla 'P'
#     +3.8s  Montaria ativa
#
# Ou seja: **600 ms depois de apertar a comida o bot aperta a montaria**, porque
# a espera de dentro do `feed_pet` era `tick(0.5)`. Montar interrompe o uso do
# item, e o sintoma é o que o usuário relatou -- *"estou a horas com a
# quantidade 20"*: o log diz que alimentou, a bolsa diz que não.
#
# ===========================================================================
# 1,5 -> 4,0 EM 16/09/2026: O DEFEITO NUNCA FOI CONSERTADO, SÓ ENCURTADO
# ===========================================================================
#
# Teste do usuário: conta `conta01` rodando HH por 20 horas, alimentação a cada
# 50 min. A grade cumpriu -- **26 refeições, intervalos de 47 a 53 min** --, e
# mesmo assim a felicidade do pet caiu de **94 para 45**. O bot apertava a tecla
# e a comida não entrava.
#
# O LOG DE 16/09/2026 08:56 MOSTRA A MESMA FORMA DE 27/08, 150 ms ADIANTE:
#
#     +0.00s  Alimentando o pet (a cada 50 min) | tecla=6   <- a tecla sai
#     +1.65s  Não estou montado; montando antes de atravessar a cave
#     +1.86s  Barra de atalhos na página 1 (montar)
#     +3.91s  Montaria ativa
#
# A janela de 1,5 s terminava 150 ms antes de a montaria ser acionada. Montar
# cancela o uso do item -- e a comida se perdia toda vez.
#
# A PROVA PELO CONTRÁRIO ESTÁ NO MESMO LOG: no ecossistema APP, que é o único
# que mantém a felicidade, depois da comida vêm **2,0 s sem nada** e a ação
# seguinte é uma TECLA de ataque, não uma montaria. Lá a comida entra.
#
# POR QUE 4,0 E NÃO 1,7: a duração da animação de comer NÃO é conhecida -- não há
# ponteiro de fome nem de felicidade mapeado, então não dá para confirmar o
# consumo por memória. O que se sabe é a ASSIMETRIA: ser generoso custa 4 s por
# refeição (0,13% do tempo de uma conta que come a cada 50 min), e ser curto
# custa a refeição INTEIRA. Diante de incerteza, o erro barato é esperar demais.
#
# E DESDE 16/09/2026 ISTO É TETO, NÃO GASTO: `feed_pet` não dorme mais este
# tempo. Ele MARCA o instante (`comeu_agora`) e quem paga é a próxima ação que
# cancelaria o item -- montar ou andar --, esperando só o que ainda falta. Run
# que não se move nos 4 s seguintes não paga nada.
#
# COMO MEDIR DE VERDADE (para quem vier depois): baixe até a felicidade do pet
# voltar a cair depois de um dia de farm. É caro, e é por isso que o número
# começa generoso.
SEGUNDOS_PARA_A_COMIDA_SER_USADA = 4.0


# ===========================================================================
# A BARREIRA DA COMIDA -- por janela, porque o bot roda várias contas
# ===========================================================================
#
# Guarda o instante da última tecla de comida por `hwnd`. Quem vai MONTAR ou
# ANDAR pergunta quanto falta e espera só isso. Estado de módulo pelo mesmo
# motivo de `hotbar._ultimo_reset`: é do CLIENTE, não do ecossistema, e uma
# thread por conta escreve a sua própria chave.
_COMIDA_EM: dict[int, float] = {}


# ===========================================================================
# QUANTO TEMPO NO MAPA ANTES DE ALIMENTAR -- o defeito de 15 e 16/09/2026
# ===========================================================================
#
# MEDIDO nos logs, cruzando com a felicidade que o usuário lia na tela:
#
#     as QUATRO alimentações da madrugada saíram 4,0s / 3,0s / 5,0s / 4,0s
#     depois de "Entrada na HH confirmado"
#
# E o resultado de um dia inteiro assim: 26 refeições na hora certa, comida
# saindo da bolsa, e a felicidade caindo de 94 para 45.
#
# A PROVA PELO CONTRÁRIO, do próprio usuário: *"eu alimentei o pet manualmente,
# não foi o bot"* -- a mesma tecla, no mesmo cliente, com a run andando, subiu
# a felicidade de 78 para 100 de uma vez. E o ecossistema APP, que nunca troca
# de mapa, é o único que mantinha o pet feliz.
#
# ENTÃO O QUE FALTAVA NÃO ERA A TECLA NEM A JANELA DA MONTARIA: era o PET. Ao
# trocar de mapa o servidor recria o pet no mundo novo, e por alguns segundos
# não há a quem dar comida. A tecla sai, o item é consumido, e o pet -- que
# ainda não está lá -- não recebe nada.
#
# TRINTA SEGUNDOS, e o número é conservador de propósito: alimentar cedo demais
# QUEIMA a refeição inteira (e a grade avança achando que comeu), enquanto
# esperar meio minuto não custa nada numa run de vários minutos. A rede de
# atraso (`LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS`) continua valendo para o caso
# de a run inteira passar sem um momento bom.
SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR = 30.0

# Quando cada janela trocou de mapa. Marcado por quem CONFIRMA a troca --
# `UIDoJogo.esperar_a_chegada` --, que é o ponto por onde passam entrada, saída
# e teleporte.
_ENTROU_NO_MAPA_EM: dict[int, float] = {}


# ===========================================================================
# INTERRUPTOR -- A MEDIÇÃO DA VOLTA DO PET (25/09/2026). SÓ REGISTRA.
# ===========================================================================
#
# Os 30 s acima NÃO são medidos: são conservadores por assimetria. Se o
# `pet_active()` marcar a volta do pet depois da troca de mapa, eles viram uma
# espera curta por esse sinal -- e a comida pode voltar a sair na ENTRADA, que é
# o ideal do usuário. Com isto ligado, cada troca de mapa amostra `pet_active()`
# por `SEGUNDOS_DE_AMOSTRA_DA_VOLTA`, numa thread à parte, e grava UMA linha;
# `python -m blazesbot.tools.medir_a_volta_do_pet` julga se o sinal serve.
MEDIR_A_VOLTA_DO_PET = True
SEGUNDOS_DE_AMOSTRA_DA_VOLTA = SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR
PASSO_DA_AMOSTRA_DA_VOLTA = 0.25


def trocou_de_mapa(hwnd: int, ctx=None) -> None:
    """O mapa mudou nesta janela. O pet vai levar alguns segundos para voltar.

    Com `ctx`, e a medição ligada, começa a amostrar a volta do pet.
    """
    agora = time.monotonic()
    _ENTROU_NO_MAPA_EM[int(hwnd or 0)] = agora
    if MEDIR_A_VOLTA_DO_PET and ctx is not None:
        threading.Thread(target=_amostrar_a_volta_do_pet, args=(ctx, agora),
                         daemon=True, name="medir-a-volta-do-pet").start()


def _amostrar_a_volta_do_pet(ctx, comeco: float) -> None:
    """Lê `pet_active()` depois da troca de mapa e grava UMA linha com os trechos.

    COMPLEMENTO: engole tudo -- medição não derruba o bot. Só usa `memory`, `log`
    e `account_login` do contexto: `core/` não sabe que ecossistema existe. Ler
    a memória de outra thread é seguro aqui: `pet_active` é leitura de ponteiro
    sem estado guardado.
    """
    leituras: list[tuple[float, bool | None]] = []
    try:
        while (decorrido := time.monotonic() - comeco) < SEGUNDOS_DE_AMOSTRA_DA_VOLTA:
            try:
                valor = ctx.memory.pet_active()
            except Exception:
                valor = None
            leituras.append((round(decorrido, 2), valor))
            time.sleep(PASSO_DA_AMOSTRA_DA_VOLTA)
        ctx.log.info("PET/MEDIÇÃO conta=%s leituras=%s trechos=%s",
                     getattr(ctx, "account_login", "?"), len(leituras),
                     json.dumps(trechos_da_volta(leituras)))
    except Exception:
        pass


def trechos_da_volta(leituras: list[tuple[float, bool | None]]) -> list[list]:
    """`[(t, valor), ...]` -> `[[valor, t_inicio, t_fim], ...]`, iguais seguidos juntos."""
    trechos: list[list] = []
    for t, valor in leituras:
        if trechos and trechos[-1][0] == valor:
            trechos[-1][2] = t
        else:
            trechos.append([valor, t, t])
    return trechos


def segundos_no_mapa(hwnd: int) -> float | None:
    """Há quanto tempo esta janela está no mapa atual. `None` = nunca vi trocar.

    `None` NÃO BLOQUEIA: quem nunca viu uma troca de mapa não pode concluir que
    acabou de acontecer uma. É a mesma regra do "não sei" do resto do projeto.
    """
    entrou = _ENTROU_NO_MAPA_EM.get(int(hwnd or 0))
    return None if entrou is None else time.monotonic() - entrou


# Invoca o pet caído nos pontos em que o personagem já está a pé (03/11/2026). A
# queda de 00:39 voltou no meio da cave, e o último boss foi sem pet até o usuário
# apertar a tecla, em plena luta. False = só o preparo de entrada invoca, como antes.
INVOCAR_O_PET_A_PE = True


def invocar_se_caiu(ctx, invocar, desmontar: bool = False) -> None:
    """Chama `invocar` se o pet está caído e isso não custa uma parada a mais.

    Montado, só com `desmontar=True`: é para quem vai descer de qualquer jeito,
    como o começo de uma luta. Logo depois de trocar de mapa não chama: na entrada
    da cave o preparo acabou de tentar, e repetir gastaria outro teto de 10 s; a luta
    seguinte tenta de novo. `pet_active() is None` também não chama: "não sei" não
    aperta.
    """
    memoria = ctx.memory
    if (not INVOCAR_O_PET_A_PE or not ctx.settings.pet.summon_on_login
            or memoria.pet_active() is not False
            or (memoria.is_mounted() and not desmontar)):
        return
    no_mapa = segundos_no_mapa(ctx.hwnd)
    if no_mapa is not None and no_mapa < SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR:
        return
    invocar()


def comeu_agora(hwnd: int) -> None:
    """Marca que a tecla da comida acabou de sair nesta janela."""
    _COMIDA_EM[int(hwnd or 0)] = time.monotonic()


def falta_da_comida(hwnd: int) -> float:
    """Quantos segundos ainda protegem a comida nesta janela. `0.0` = livre."""
    comeu = _COMIDA_EM.get(int(hwnd or 0))
    if comeu is None:
        return 0.0
    falta = SEGUNDOS_PARA_A_COMIDA_SER_USADA - (time.monotonic() - comeu)
    return falta if falta > 0 else 0.0


def esperar_a_comida(ctx, o_que: str) -> float:
    """Espera o que falta da comida ANTES de montar ou andar. Devolve o gasto.

    É a correção de 16/09/2026: a montaria saía 1,65 s depois da comida e
    cancelava o item, com o log dizendo que tinha alimentado. Agora quem cancela
    é quem espera -- e só quando ainda há o que proteger.
    """
    falta = falta_da_comida(getattr(ctx, "hwnd", 0))
    if falta <= 0:
        return 0.0
    ctx.log.info(
        "Comida do pet ainda sendo usada: seguro %s por %.1f s (montar ou "
        "andar agora cancelaria o item).", o_que, falta)
    ctx.tick(falta)
    return falta


# ===========================================================================
# QUANTO ATRASO A REFEIÇÃO AGUENTA ANTES DE FURAR O VETO DA CAVE
# ===========================================================================
#
# A REGRA "SÓ DENTRO DA CAVE" É PREFERÊNCIA, NÃO DOGMA -- e este número é o
# ponto em que ela cede.
#
# Regra do usuário (25/08/2026): fora da cave o bot não desmonta com o pet
# ativo, e a comida espera o preparo de entrada. O motivo era bom: em Stone
# City o bot descia da montaria a cada cura, buff e comida no meio do trajeto,
# e cada desmonte custa descer + agir + subir.
#
# O QUE ESSA REGRA NÃO PREVIU é a janela de alimentação sumir por muito tempo.
# MEDIDO EM 13/09/2026 (`logs/dev/`, conta `conta01`, HH, intervalo de 50 min),
# 128 janelas de alimentação (`preparar_dentro`):
#
#     mediana   6,5 min     p90  10,8 min
#     p75       8,1 min     p99  21,4 min        MAX  52,7 min
#
# A cauda é o defeito. Às 14:06:22 o bot entrou em `ATE_A_PORTA` e ficou lá
# **46 minutos**; a refeição venceu às 14:27, dentro dessa janela, e só foi dada
# às 14:54:28 -- **77 minutos** depois da anterior, num intervalo de 50. Foi a
# vez em que o pet do usuário quase sumiu.
#
# POR QUE 15 MINUTOS, E NÃO OUTRO NÚMERO. Ele tem de ficar ACIMA da cauda normal
# (p90 = 10,8 min) para não disparar em operação saudável, e MUITO ABAIXO de um
# intervalo inteiro (40..60 min, grampeado em `config.PET_FEED_MINUTOS_*`) --
# porque é ao completar um intervalo de atraso que `registrar_alimentacao`
# RE-ANCORA a grade e a refeição do dia é perdida de verdade. 15 min é 25% a 37%
# do intervalo configurável: dispara em 1 das 127 janelas medidas, e nunca
# chega perto do ponto de perda.
#
# É ISTO QUE FAZ A COTA DIÁRIA FECHAR. Com o atraso limitado a 15 min, o ramo
# "SEM FILA" de `registrar_alimentacao` nunca é alcançado -- então as 28,8
# refeições/dia de um intervalo de 50 min deixam de depender de o bot estar no
# lugar certo na hora certa.
#
# O QUE ELE CUSTA: um desmonte + remonte fora da cave, no máximo uma vez por
# intervalo. Medido em `bot/hh/combate.py`: 4,2 s (desmonte 08:47:36,2 ->
# `Pet ativo` 08:47:40,4). São 4 s a cada 50 min = 0,13% do tempo. A regra de
# 25/08 combatia DEZENAS de desmontes por trajeto; um a cada 50 minutos não é
# a mesma coisa, e um pet que some custa a run inteira.
LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS = 15.0

# Entre duas TENTATIVAS de alimentar depois de o prazo estourar.
#
# NÃO É CADÊNCIA DE ALIMENTAÇÃO -- é o intervalo entre tentativas que FALHARAM.
# A tentativa pode não ir para frente por algo que o `PetFeeder` não resolve:
# não consegui desmontar, janela na frente, personagem morto. O laço da HH roda
# a cada 0,05 s; sem esta cadência, uma recusa viraria 20 tentativas por
# segundo -- tecla e desmonte em rajada contra um estado que não mudou.
#
# 30 s é o mesmo valor, pelo mesmo motivo, de `core/petbug.INTERVALO_MINIMO`:
# não insistir num estado que não muda sozinho. Com a refeição já 15 min
# atrasada, mais 30 s não move o ponteiro; uma rajada de teclas move.
CADENCIA_DAS_TENTATIVAS_DE_COMIDA = 30.0


class PetFeeder:
    """Controla o cronômetro de alimentação do pet.

    Gerencia QUANDO alimentar, não COMO (o "como" é responsabilidade de quem
    chama: desmontar, apertar a tecla, confirmar o efeito). Separar a decisão
    da ação torna a lógica testável sem depender do jogo.

    O estado é UM número -- `vence_em`, o instante em que a próxima refeição
    passa a ser devida. `None` = a grade ainda não começou.
    """

    def __init__(
        self,
        vence_em: float | None = None,
        gravar: Callable[[float], None] | None = None,
    ) -> None:
        # QUANDO A PRÓXIMA REFEIÇÃO VENCE (epoch), não quando a última aconteceu.
        # Ver o cabeçalho do módulo para a diferença medida.
        #
        # `None` = grade não iniciada, e é diferente de `0.0` (que seria "venceu
        # em 1970" e forçaria alimentação imediata). Com `None`, a primeira
        # refeição respeita `feed_on_start`.
        #
        # Recebe valor no construtor para o estado SOBREVIVER A REINÍCIO: sem
        # isso a grade nasce de novo a cada restart e a promessa de N refeições
        # por dia se perde justamente nas sessões em que o bot é reiniciado.
        self._vence_em: float | None = vence_em

        # QUEM GRAVA A GRADE NO DISCO. `None` = ninguém, e aí a grade vale só
        # para este processo -- que é como o APP rodava, e é o defeito medido no
        # cabeçalho deste módulo.
        #
        # Recebe FUNÇÃO porque `core/` não conhece `config.json` nem conta. E a
        # função NÃO PODE LEVANTAR: ver o contrato no cabeçalho.
        self._gravar = gravar

        # A última TENTATIVA de alimentar fora de hora (não a última refeição --
        # essa é `_vence_em`). Só a rede de segurança usa; ver
        # `tentativa_liberada` e `CADENCIA_DAS_TENTATIVAS_DE_COMIDA`.
        #
        # NÃO É PERSISTIDO de propósito: é anti-rajada dentro de um processo, e
        # um processo novo tem direito à primeira tentativa imediata.
        self._ultima_tentativa = 0.0

    # -- estado, para quem persiste ---------------------------------------

    @property
    def vence_em(self) -> float | None:
        """O instante da próxima refeição, para gravar em disco."""
        return self._vence_em

    # -- decisão -----------------------------------------------------------

    def deve_alimentar(
        self,
        intervalo_minutos: int,
        force: bool = False,
        ctx=None,
    ) -> bool:
        """Decide se é hora de alimentar o pet.

        Args:
            intervalo_minutos: Intervalo configurado entre alimentações.
            force: Se True, alimenta independentemente da grade (usado para
                   `feed_on_start = True`).
            ctx: O contexto da conta, quando houver. Serve para UMA pergunta:
                 há quanto tempo esta janela trocou de mapa. Ver abaixo.

        Returns:
            True se deve alimentar agora, False caso contrário.

        =================================================================
        ACABEI DE TROCAR DE MAPA? ENTÃO NÃO -- E A GRADE NÃO AVANÇA
        =================================================================

        O defeito de 15 e 16/09/2026, medido no log contra a felicidade lida na
        tela: as alimentações saíam **3 a 5 segundos** depois de "Entrada na HH
        confirmado", a comida sumia da bolsa, e a felicidade caía assim mesmo --
        de 94 para 45 em 20 horas, com 26 refeições acontecendo na hora certa.

        Ao trocar de mapa o servidor RECRIA o pet no mundo novo. A tecla sai, o
        item é consumido, e não há a quem dar.

        A PROVA PELO CONTRÁRIO É DO USUÁRIO: *"eu alimentei o pet manualmente,
        não foi o bot"* -- a mesma tecla, no mesmo cliente, com a run andando,
        subiu de 78 para 100 de uma vez. E o ecossistema APP, que nunca troca de
        mapa, era o único que mantinha o pet feliz.

        NEM A URGÊNCIA FURA ESTA REGRA: comida queimada não alimenta nem quando
        está atrasada. Quem dá a segunda chance é o ponto do boss, com o
        personagem parado e o mapa com minutos de vida.
        """
        agora = time.time()

        janela = getattr(ctx, "hwnd", None)
        no_mapa = segundos_no_mapa(janela) if janela else None
        if (no_mapa is not None and not force
                and no_mapa < SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR):
            if ctx is not None:
                ctx.log.info(
                    "Comida do pet: troquei de mapa há %.0f s (mínimo %.0f). O "
                    "pet ainda está voltando e a comida seria queimada -- a "
                    "grade NÃO avança.",
                    no_mapa, SEGUNDOS_NO_MAPA_ANTES_DE_ALIMENTAR)
            return False

        # Grade não iniciada: só alimenta se for `force=True` (feed_on_start).
        # Sem force, a grade começa AGORA e a primeira refeição vence daqui a um
        # intervalo -- é o mesmo comportamento de antes, dito pela grade.
        if self._vence_em is None:
            if not force:
                self._vence_em = agora + self._intervalo(intervalo_minutos)
                # GRAVA A GRADE RECÉM-NASCIDA. Sem isto, uma sessão mais curta
                # que o intervalo joga fora o relógio que ela mesma criou -- e a
                # próxima sessão cria outro. Foi assim que o APP passou 123 min
                # sem alimentar. Ver o cabeçalho do módulo.
                self._persistir()
                return False
            return True

        return force or agora >= self._vence_em

    # -- leitura da fome: DERIVADA, nunca guardada --------------------------
    #
    # =======================================================================
    # POR QUE NÃO EXISTE UM `pet_needs_food` GUARDADO
    # =======================================================================
    #
    # A proposta natural é um booleano: o cronômetro estoura e liga
    # `pet_needs_food = True`; quem alimenta desliga. Ele NÃO existe aqui, e a
    # razão é a mesma que o cabeçalho deste módulo já usa contra guardar a hora
    # da última refeição: **dois estados para o mesmo fato divergem no primeiro
    # atraso**.
    #
    # A fome já está inteiramente contida em `_vence_em`:
    #
    #     com fome  ==  agora >= _vence_em
    #
    # E ela já é LATCHED de graça -- continua verdadeira volta após volta,
    # porque só `registrar_alimentacao` move `_vence_em`. Um booleano ao lado
    # não acrescentaria nada e acrescentaria um jeito de errar: processo que
    # morre com a flag ligada e a grade gravada, flag ligada por um ecossistema
    # e lida por outro, flag que alguém zera "para destravar" e a refeição some.
    #
    # O que faltava não era estado novo: era uma leitura que NÃO MUTASSE.
    # `deve_alimentar` faz a grade NASCER quando ela é `None`, então não serve
    # para ser chamada a cada volta do laço só para perguntar. Estas duas abaixo
    # servem: são puras, não gravam, e respondem `False`/`0.0` enquanto a grade
    # não começou.

    def esta_com_fome(self, intervalo_minutos: int) -> bool:
        """A refeição já venceu? LEITURA PURA -- não muta, não grava.

        É a "flag de fome": derivada da grade, e não um segundo estado ao lado
        dela. Grade não iniciada responde `False` -- sem grade não há vencimento,
        e quem faz a grade nascer é `deve_alimentar`, no ato de alimentar.
        """
        if self._vence_em is None:
            return False
        return time.time() >= self._vence_em

    def atraso_minutos(self, intervalo_minutos: int) -> float:
        """Há quantos minutos a refeição está VENCIDA. `0.0` se não venceu.

        LEITURA PURA. É o número que decide se o veto da cave ainda vale (ver
        `LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS`).
        """
        if self._vence_em is None:
            return 0.0
        return max(0.0, (time.time() - self._vence_em) / 60.0)

    def a_fome_e_urgente(self, intervalo_minutos: int) -> bool:
        """O atraso passou do ponto em que esperar o lugar certo sai caro.

        LEITURA PURA. Quem chama usa isto para decidir se paga um desmonte fora
        da cave -- ver o porquê medido em
        `LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS`.
        """
        return (self.atraso_minutos(intervalo_minutos)
                >= LIMITE_DE_ATRASO_DA_COMIDA_EM_MINUTOS)

    def tentativa_liberada(self) -> bool:
        """A cadência permite outra tentativa? MARCA a tentativa ao liberar.

        Chamada só pela rede de segurança (a alimentação atrasada), e nunca pelo
        caminho normal: o preparo de entrada alimenta uma vez por run e não
        precisa de anti-rajada.

        MARCA AO LIBERAR, num único método, de propósito. O par
        "posso?" + "marque" é fácil de usar pela metade, e a metade que falta é
        justamente a que segura a rajada. Ver
        `CADENCIA_DAS_TENTATIVAS_DE_COMIDA`.
        """
        agora = time.time()
        if agora - self._ultima_tentativa < CADENCIA_DAS_TENTATIVAS_DE_COMIDA:
            return False
        self._ultima_tentativa = agora
        return True

    def registrar_alimentacao(self, intervalo_minutos: int) -> None:
        """Marca que o pet foi alimentado e AVANÇA A GRADE.

        Chame isso APÓS apertar a tecla de comida e confirmar o efeito.

        A grade avança a partir do VENCIMENTO, não do agora -- é isso que impede
        o atraso de empurrar as refeições seguintes. Ver o cabeçalho do módulo.
        """
        agora = time.time()
        intervalo = self._intervalo(intervalo_minutos)
        base = self._vence_em if self._vence_em is not None else agora
        proximo = base + intervalo

        # SEM FILA: atraso maior que um intervalo inteiro re-ancora no presente
        # em vez de acumular refeições em dívida.
        if proximo <= agora:
            proximo = agora + intervalo
        self._vence_em = proximo
        self._persistir()

    def _persistir(self) -> None:
        """Manda a grade para o disco, se houver quem grave.

        Não engole exceção: o contrato é que `gravar` não levante (está no
        cabeçalho). Engolir aqui esconderia uma ponta mal escrita nos dois
        ecossistemas de uma vez.
        """
        if self._gravar is None or self._vence_em is None:
            return
        self._gravar(self._vence_em)

    # -- leitura -----------------------------------------------------------

    def minutos_para_alimentar(self, intervalo_minutos: int) -> float:
        """Quanto falta para a comida do pet vencer.

        Negativo quando já venceu; `0.0` quando a grade ainda não começou.
        """
        if self._vence_em is None:
            return 0.0
        return (self._vence_em - time.time()) / 60.0

    def tempo_desde_ultima_alimentacao(self, intervalo_minutos: int) -> float | None:
        """Há quantos segundos a refeição anterior venceu. `None` sem grade.

        É derivado da grade (`vencimento - intervalo`), e não guardado à parte:
        dois números para a mesma coisa divergem no primeiro atraso.
        """
        if self._vence_em is None:
            return None
        return time.time() - (self._vence_em - self._intervalo(intervalo_minutos))

    @staticmethod
    def _intervalo(intervalo_minutos: int) -> float:
        return max(1, int(intervalo_minutos)) * 60.0
