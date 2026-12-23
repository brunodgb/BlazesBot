"""A MONTAGEM DO TIME DO APP -- o líder convida, os seguidores aceitam.

Saiu para módulo próprio, e não para dentro do `supervisor.py`, pelo mesmo
motivo que `bot/fada_montagem.py` saiu: o supervisor é DESPACHANTE, e isto é
lógica -- fila, rotação, teto de tentativas. A catraca de tamanho já tinha
avisado uma vez.

=========================================================================
QUEM DECIDE É SÓ O LÍDER
=========================================================================

Decisão do usuário em 15/09/2026, e ela vem de uma mecânica do jogo que ele
mediu:

    *"Se apenas 1 seguidor cair não tem porque se preocupar, pois se o resto do
    time está online, quando o seguidor voltar ele JÁ VOLTA EM TIME. Por isso é
    melhor o líder verificar: se ele identificar que não tem time, ele manda já
    para todos. Os seguidores, caso voltem e estejam sem time, não devem fazer
    nada, apenas ficar rodando APP normalmente."*

Então: seguidor NUNCA monta time. Ele só aceita o que o líder mandar.

=========================================================================
E O LÍDER NÃO CONVIDA ÀS CEGAS
=========================================================================

*"É bom identificar se o líder está online, se os seguidores estão online, para
também não mandar time cegamente, pois se algum seguidor estiver off não vai dar
para enviar o convite de time."*

Quem responde isso é `mural.estado_da_conta(login)`, publicada uma vez por volta
por cada conta em modo APP (ver `supervisor.antes_de_cada_volta`). Conta que
parou de publicar some em 30 s e deixa de gastar ciclo de montagem.

=========================================================================
A FILA, A ROTAÇÃO E O TETO
=========================================================================

*"Você vai tentando e rotacionando; o ideal é não ficar muito tempo parado, mas
vai tentando novos aliados até conseguir adicionar todos. Caso sobre só 1, vai
tentando ele até conseguir, com limite de 4 tentativas por vez -- daí tenta na
próxima macro."*

Uma rodada = uma passada pela fila de quem falta. Quem não aceitou volta para o
fim da fila. Ao fim de `TENTATIVAS_POR_MEMBRO` passadas, a montagem encerra e o
resto fica para o ciclo seguinte -- o líder não fica parado por causa de uma
conta que pode estar deslogada.

=========================================================================
O CAMINHO DO CONVITE É O QUE JÁ RODA NO BC
=========================================================================

`TeamService._enviar_convite(nick)` limpa a Block list, registra o nick, clica
com o botão direito na PRIMEIRA linha e clica em "Team up". Como a lista é
limpa antes, o alvo é sempre a linha 1 -- não existe (nem precisa existir)
código que distinga linhas.

É por isso que o convite sai UM POR VEZ, e não os quatro de uma vez: decisão do
usuário em 15/09/2026, *"ser um por um deixando um pouco mais lento não tem
problema"*. Reconhecer qual linha é de quem exigiria template por nick, e errar
de linha convida a pessoa errada.
"""

from __future__ import annotations

import time

from ..core import presenca_do_time
from ..core.client_gate import USE_FAUSTO_LOGIC, get_gate
from . import emprestimo, mural, readicao
from .context import BotContext
from .pick_mode import pick_mode_free
from .posicao_fixa import app_continua
from .team import (
    ESPERA_PELA_RESPOSTA,
    PASSO_DA_ESPERA_DO_TIME,
    InviteAcceptor,
    TeamService,
)

__all__ = [
    "ATIVADO",
    "CADENCIA_DAS_CONFERENCIAS",
    "TENTATIVAS_POR_MEMBRO",
    "ComoSup",
    "aceitador_do_seguidor",
    "ancora_do_lider",
    "esperar_o_lider_montar",
    "falta_alguem",
    "montar_antes_da_macro",
    "montar_o_time",
    "montar_se_for_a_hora",
    "pick_mode_free",
    "publicar_a_ancora",
    "publicar_que_estou_de_pe",
]

# ===========================================================================
# INTERRUPTOR
# ===========================================================================
#
# `False` = o líder não monta time nenhum, e o modo APP roda como rodava antes
# de 16/09/2026 (com o time montado à mão pelo usuário).
ATIVADO = True

# QUEM CONVIDA É QUEM LIDERA O TIME NO JOGO (usuário, 26/11/2026): só o criador
# do time convida, e se ele cai o jogo passa a liderança a outro membro. Sem time,
# cria o primeiro DE PÉ na ordem do `time_logins` -- assim o time se forma mesmo
# com o líder declarado logando por último. `False` = só o líder declarado
# convida (o de antes). "Líder = 1º retrato" MEDIDO ao vivo em 26/11/2026:
# `time_do_jogo()[0]` é quem tem a coroa, e a lista reordena quando ele cai.
CONVIDA_QUEM_LIDERA_NO_JOGO = True

# Passadas pela fila antes de desistir NESTA montagem.
#
# O número é do usuário: *"com limite de 4 tentativas por vez, daí tenta na
# próxima macro"*. Não é afinação -- é o que separa "insistir" de "ficar parado
# por causa de uma conta deslogada".
TENTATIVAS_POR_MEMBRO = 4

# Conferência do time, FORA de batalha: por aqui entra quem loga atrasado. 30 s
# é do usuário (16/10/2026; "a cada mob" ele recusou). Só monta se falta alguém.
CADENCIA_DAS_CONFERENCIAS = 30.0

# Ligada: só convida com TODOS online, sem teto (~10 min parado em 16/10/2026,
# a Fada no mundo). Porquê: `docs/decisoes/time-do-app.md`, seção de 16/10.
ESPERAR_O_TIME_COMPLETO_NO_ARRANQUE = False


class ComoSup:
    """Responde, a partir de um `ctx`, o que este módulo pergunta ao supervisor.

    DEPENDÊNCIA CRUZADA (promovida de `pcp/equipe._ComoSup` em 15/11/2026): o
    PCP e o Hollow montam o time com as funções do APP por meio disto. Quem
    usa: `pcp/equipe.Sincronia` e `hollow/time_hollow.TimeDoHollow`. Mexer nos
    atributos que `montar_o_time`, `falta_alguem`, `aceitador_do_seguidor` e
    `publicar_que_estou_de_pe` leem mexe nos três. Não subiu nada além do que
    o PCP já tinha: `lider` e `logins` vêm de quem chama.
    """

    def __init__(self, ctx: BotContext, lider, logins: list[str]) -> None:
        self.config = ctx.config
        self.account = ctx.account
        self.pid = ctx.pid
        self.hwnd = ctx.hwnd
        self.stop_event = ctx.stop_event
        self.pause_event = ctx.pause_event
        self.log = ctx.log
        self._ctx_atual = ctx
        self._lider = lider
        self._logins = list(logins)
        self._proxima_conferencia_do_time = 0.0

    def _dono_da_macro(self):
        return self._lider

    def _membros_do_time(self) -> list[str]:
        return self._logins

    def _tem_time_do_app(self) -> bool:
        return True

    def _nick_do_login(self, login: str) -> str:
        alvo = (login or "").strip().lower()
        for conta in self.config.accounts:
            if (conta.login or "").strip().lower() == alvo:
                return (conta.last_char_name or "").strip()
        return ""


def _nicks_no_time(memoria) -> list[str] | None:
    """Os nicks que o JOGO diz estarem no time. `None` = não deu para ler.

    `time_do_jogo()` inclui o próprio personagem e devolve na ordem do painel --
    ver `core/memory.py`. Aqui só interessa o conjunto.
    """
    try:
        nomes = memoria.time_do_jogo()
    except Exception:
        return None
    if nomes is None:
        return None
    return [(n or "").strip().lower() for n in nomes if (n or "").strip()]


def falta_alguem(sup, memoria) -> list[str] | None:
    """Os LOGINS esperados que ainda não estão no time. `None` = não sei.

    "NÃO SEI" NÃO MONTA NADA. Sem leitura do time, convidar seria convidar quem
    talvez já esteja dentro -- e cada convite custa a Block list aberta no meio
    da macro.
    """
    presentes = _nicks_no_time(memoria)
    if presentes is None:
        return None

    faltam: list[str] = []
    for login in sup._membros_do_time():
        if login == sup.account.login:
            continue                      # o líder é ele mesmo
        nick = (sup._nick_do_login(login) or "").strip()
        if not nick:
            # SEM NICK NÃO HÁ LINHA PARA ADICIONAR na Block list. Só acontece
            # com conta que nunca logou pelo bot -- o usuário confirmou que na
            # prática sempre há registro, porque logar uma vez basta.
            sup.log.info("Time do APP: '%s' ainda não tem personagem conhecido "
                         "(nunca logou por aqui); não dá para convidar.", login)
            continue
        if nick.lower() not in presentes:
            faltam.append(login)
    return faltam


def _esta_de_pe(login: str) -> bool:
    """A conta publicou sinal de vida nos últimos segundos?

    DOIS CANAIS, porque são DOIS LAÇOS. A macro do APP publica `estado` a cada
    volta (`supervisor.antes_de_cada_volta`); a FADA nunca passa por lá -- ela
    bate no canal dela (`mural.bater_fada`), de dentro do laço de cura. Olhar só
    o primeiro fazia a Fada ser eternamente pulada.

    MEDIDO em 19/09/2026: quatro ciclos seguidos de *"conta12 sem sinal de
    vida agora; fica para o próximo ciclo"* com ela rodando -- e, do lado dela,
    *"WizzOfBlazes5 não está no meu painel de time -- esperando ele aparecer"*.
    As duas contas se esperando, cada uma achando que a outra sumiu.
    """
    return (mural.estado_da_conta(login) is not None  # emprestada voltando: online
            or mural.fada_de_pe(login) or emprestimo.fora(login))


def publicar_que_estou_de_pe(sup, memoria) -> None:
    """O sinal de vida desta conta, com o máximo de vida junto.

    O MÁXIMO VAI SEMPRE, porque `publicar_estado` SUBSTITUI o estado inteiro e
    a Fada lê a porcentagem dele -- publicar só o nick apagaria o número que ela
    precisa. Travas em `tests/test_sinal_de_vida_do_app.py`.
    """
    try:
        max_hp = memoria.max_hp() if memoria is not None else None
    except Exception:
        max_hp = None
    mural.publicar_estado(sup.account.login, max_hp=max_hp,
                          nick=(sup.account.last_char_name or "").strip(),
                          nicks=_nicks_no_time(memoria) if memoria is not None else None)


def _continuar_do(sup, continuar, do_app: bool):
    """A pergunta "ainda devo agir?" (parada imediata, 08/11/2026).

    `continuar` explícito vence (a Fada passa o dela). Sem ele: o APP usa
    `app_continua` (desligar a função vale NA HORA); os demais, só o Parar."""
    if continuar is not None:
        return continuar
    if do_app:
        return lambda: app_continua(sup, sup.account.settings.app)
    return lambda: not sup.stop_event.is_set()


def _convidar(team: TeamService, sup, login: str, nick: str, remetente: str,
              memoria, continuar) -> bool:
    """Um convite e a espera pela resposta. `True` = entrou no time.

    A ESPERA TEM DUAS SAÍDAS, e a segunda é a que funciona sem leitura: o
    tamanho do time pela memória, e o aceite ANUNCIADO pela outra ponta. As duas
    contas rodam neste processo, então quem aceitou avisa -- é o mesmo mecanismo
    que o BC usa desde que o convite deixou de ser por texto.
    """
    mural.consumir_aceite(remetente)      # descarta aceite de rodada anterior
    enviado = False
    if USE_FAUSTO_LOGIC:
        gate, erro = get_gate(sup.pid)
        if gate is not None and gate.team_invite(nick, ctx=team.ctx)[0]:
            sup.log.info("Time do APP: convite para '%s' enviado pelo ClientGate", nick)
            enviado = True
        elif gate is None:
            sup.log.warning("Time do APP: ClientGate indisponível (%s); caminho legado", erro)
        else:
            ok, err = gate.team_invite(nick, ctx=team.ctx)
            if not ok:
                sup.log.warning("Time do APP: ClientGate falhou ao convidar '%s' (%s); caminho legado", nick, err)
    if not enviado and not team._enviar_convite(nick):
        sup.log.warning("Time do APP: não consegui enviar o convite para '%s'.", nick)
        return False
    # O ANÚNCIO SAI DEPOIS DO CLIQUE -- 19/09/2026.
    #
    # Antes ele saía antes, e `_enviar_convite` leva de 4 a 5 s (limpa a Block
    # list, registra o nick, abre o menu de contexto, clica em 'Team up').
    # Nesse intervalo o convidado já estava procurando uma caixa que ainda não
    # existia -- e o aceitador, que exige prova, recusava com razão. Medido:
    # anúncio às 13:11:57.7, "sem prova de caixa na tela" 58 ms depois, clique
    # no 'Team up' só às 13:12:02.3.
    mural.anunciar_convite(nick, remetente)

    limite = time.time() + ESPERA_PELA_RESPOSTA
    while time.time() < limite:
        if not continuar():
            return False
        try:
            tamanho = memoria.tamanho_do_time()
        except Exception:
            tamanho = None
        presentes = _nicks_no_time(memoria)
        if presentes is not None and nick.lower() in presentes:
            sup.log.info("Time do APP: '%s' entrou (time com %s).", nick,
                         tamanho if tamanho is not None else "?")
            mural.consumir_aceite(remetente)
            return True
        if (mural.aceite_pendente(remetente) or "").lower() == nick.lower():  # e não o de outro
            sup.log.info("Time do APP: '%s' avisou que aceitou.", nick)
            mural.consumir_aceite(remetente)
            return True
        # A MONTAGEM PASSA DE 15 s SEM PULSO (4 x 4 s por membro): sem isto o
        # companheiro com 20% me veria sumir e sairia do jogo do meu lado.
        presenca_do_time.renovar(sup.account.login)
        time.sleep(PASSO_DA_ESPERA_DO_TIME)

    sup.log.warning("Time do APP: '%s' não aceitou em %.0fs.", nick,
                    ESPERA_PELA_RESPOSTA)
    return False


def _fila_de_convite(sup, faltam, avisados: set[str]) -> list[str]:
    """Dos que faltam, quem dá para convidar AGORA (tem sinal de vida).

    `avisados` guarda quem já foi registrado como ausente NESTA montagem: a fila
    é refeita a cada passada, e sem isso a mesma linha sairia quatro vezes.
    """
    # A FADA PRIMEIRO (usuário, 16/10/2026); `sorted` é estável para o resto.
    livres = [x for x in (faltam or []) if not readicao.em_outro_time(sup, x)]
    fila = sorted((x for x in livres if _esta_de_pe(x)),
                  key=lambda x: not mural.fada_de_pe(x))
    fora = [x for x in livres if x not in fila and x not in avisados]
    if fora:
        avisados.update(fora)
        sup.log.info("Time do APP: %s sem sinal de vida agora; fica para o "
                     "próximo ciclo.", ", ".join(fora))
    return fila


def sou_quem_convida(sup, memoria) -> bool:
    """Esta conta é quem convida AGORA? Ver `CONVIDA_QUEM_LIDERA_NO_JOGO`.

    Em time: só o líder do jogo (o 1º retrato). Sem time: o primeiro de pé na
    ordem do `time_logins` (o líder declarado vem antes), e ninguém cria se um
    companheiro de pé já está em time -- o líder DELE é quem vai convidar.
    "Não sei" (sem leitura do time) cai na regra antiga.
    """
    eu = sup.account.login
    declarado = sup._dono_da_macro().login == eu
    nomes = _nicks_no_time(memoria) if CONVIDA_QUEM_LIDERA_NO_JOGO else None
    if nomes is None:
        return declarado
    if len(nomes) > 1:
        meu_nick = (sup._nick_do_login(eu) or "").strip().lower()
        return bool(meu_nick) and nomes[0] == meu_nick
    outros = [x for x in sup._membros_do_time() if x != eu]
    if any((presenca_do_time.ler(x) or {}).get("no_time")
           or readicao.em_outro_time(sup, x) for x in outros):
        return False
    for login in sup._membros_do_time():
        if login == eu:
            return True
        if _esta_de_pe(login):
            return False
    return declarado


def montar_o_time(sup, memoria, *, definir_pick_mode: bool = True,
                  continuar=None, do_app: bool = False) -> bool:
    """O líder convida quem falta. `True` = mexeu em alguma coisa.

    `definir_pick_mode=False` é do PCP (`pcp/equipe.py` chama isto por um
    adaptador de `sup`): o saque dele é por dado/Golden e o "Free" do APP o desfaria.
    `do_app=True` só no APP: quem convida é quem lidera o time no jogo
    (`sou_quem_convida`); PCP e Hollow seguem com o líder declarado.

    NUNCA LEVANTA: quem chama está no meio de um farm de horas, e uma montagem
    que derruba a sessão é pior que um time que não se formou.
    """
    if not ATIVADO:
        return False
    continuar = _continuar_do(sup, continuar, False)
    if memoria is None:
        return False
    if not (sou_quem_convida(sup, memoria) if do_app
            else sup._dono_da_macro().login == sup.account.login):
        return False

    faltam = falta_alguem(sup, memoria)
    if not faltam:
        return False

    avisados: set[str] = set()        # quem já foi registrado como ausente
    fila = _fila_de_convite(sup, faltam, avisados)
    if not fila:
        return False

    remetente = (sup.account.last_char_name or sup.account.login).strip()
    sup.log.info("Time do APP: faltam %s no time. Convidando um por vez.",
                 ", ".join(fila))

    ctx = BotContext(
        config=sup.config, account=sup.account,
        pid=sup.pid, hwnd=sup.hwnd,
        stop_event=sup.stop_event, pause_event=sup.pause_event)
    ctx.parada_extra = continuar          # parada imediata, 08/11/2026
    entrou_alguem = False
    # Quem ACEITOU nesta montagem. Fica de fora da fila refeita: o aceite pode
    # chegar pelo anúncio da outra ponta antes de o jogo mostrar o time, e sem
    # isto o líder mandaria um segundo convite para quem já entrou.
    entraram: set[str] = set()
    try:
        team = TeamService(ctx)
        for _ in range(TENTATIVAS_POR_MEMBRO):
            if not fila or not continuar():
                break
            # ROTAÇÃO: quem não aceita volta para o fim, e o próximo é tentado
            # antes de insistir no mesmo. Com um só na fila, isso vira a
            # insistência que o usuário pediu.
            for login in fila:
                if not continuar():
                    break
                if readicao.em_outro_time(sup, login):
                    continue                  # entrou em outro no meio da montagem
                nick = (sup._nick_do_login(login) or "").strip()
                if _convidar(team, sup, login, nick, remetente, memoria,
                             continuar):
                    entrou_alguem = True
                    entraram.add(login)
            # A FILA É REFEITA A CADA PASSADA (19/09/2026): quem entrou sai dela
            # e quem subiu no meio entra. Calculada uma vez, o seguidor que
            # publicou 150 ms depois da conferência ficou de fora por 60 s.
            # Usuário: *"tem que enviar a todos do time, entre 1 e 4 convites"*.
            faltam = [x for x in (falta_alguem(sup, memoria) or [])
                      if x not in entraram]
            fila = _fila_de_convite(sup, faltam, avisados)
        if fila:
            sup.log.warning(
                "Time do APP: %s não entraram em %s passada(s). Volto a tentar "
                "no próximo ciclo.", ", ".join(fila), TENTATIVAS_POR_MEMBRO)
        if entrou_alguem and definir_pick_mode:
            # O PICK MODE É DO TIME, não da conta: ele some junto com o time, e
            # por isso é reaplicado quando o time se forma -- e só então.
            # Aplicar a cada conferência seria abrir um menu no meio da tela
            # sem motivo. Ver `pick_mode_free`.
            pick_mode_free(sup, ctx)
    except Exception as exc:
        sup.log.warning("Time do APP: a montagem falhou (o APP segue): %s", exc)
    finally:
        ctx.close()
    return entrou_alguem


def montar_antes_da_macro(sup, memoria, em_batalha: bool | None,
                          continuar=None) -> bool:
    """Antes da macro: convida quem está de pé e libera; `False` só no Parar.

    Atrasados entram pela cadência. Com `ESPERAR_O_TIME_COMPLETO_NO_ARRANQUE`
    ligado, vira a barreira antiga (espera TODOS, sem teto).
    """
    # Só o líder com membros configurados monta; o resto arranca normal.
    if not ATIVADO or memoria is None:
        return True
    continuar = _continuar_do(sup, continuar, True)
    if sup._dono_da_macro().login != sup.account.login:
        return True
    if not sup._tem_time_do_app():
        return True                       # conta solo não tem barreira
    if em_batalha is True:
        return True                        # não fica parado apanhando

    if not ESPERAR_O_TIME_COMPLETO_NO_ARRANQUE:
        # A corrida do arranque (19/09: seguidor publicou 150 ms após a conferência).
        limite = time.monotonic() + ESPERA_PELA_RESPOSTA
        while (continuar() and time.monotonic() < limite and not
               all(_esta_de_pe(x) for x in (falta_alguem(sup, memoria) or []))):
            time.sleep(PASSO_DA_ESPERA_DO_TIME)
        montar_o_time(sup, memoria, continuar=continuar, do_app=True)
        sup._proxima_conferencia_do_time = time.monotonic() + CADENCIA_DAS_CONFERENCIAS
        faltam = falta_alguem(sup, memoria)
        if faltam != []:
            sup.log.info("Time do APP: começo com o time que há; faltam %s "
                         "(conferência a cada %.0f s).", ", ".join(faltam or [])
                         or "leitura do time", CADENCIA_DAS_CONFERENCIAS)
        return continuar()

    avisou_espera = False
    while continuar():
        faltam = falta_alguem(sup, memoria)
        if faltam == []:
            sup._proxima_conferencia_do_time = (
                time.monotonic() + CADENCIA_DAS_CONFERENCIAS)
            return True

        # Não abre a Block list antes de TODOS os seguidores terem subido.
        prontos = faltam is not None and all(_esta_de_pe(login)
                                              for login in faltam)
        if prontos:
            montar_o_time(sup, memoria, continuar=continuar, do_app=True)
            continue

        if not avisou_espera:
            pendentes = ", ".join(faltam or []) or "leitura do time"
            sup.log.info("Time do APP: aguardando %s antes de iniciar a macro.",
                         pendentes)
            avisou_espera = True
        time.sleep(PASSO_DA_ESPERA_DO_TIME)
    return False


def montar_se_for_a_hora(sup, memoria, em_batalha: bool | None,
        *, no_arranque: bool = False, so_se_mudou: bool = False, continuar=None) -> bool:
    """A porta do laço: cadência + fora de batalha. `True` = mexeu em algo.

    EM BATALHA NÃO SE MONTA TIME. Abrir a Block list com mob batendo é o
    personagem parado apanhando -- a mesma regra que já vale para pet, comida,
    caminhada e bolsa. "Não sei" (`None`) conta como fora: sem leitura, o
    comportamento cego é o de sempre.

    NO ARRANQUE DO APP A CADÊNCIA NÃO VALE (`no_arranque=True`). Foi o que o
    usuário pediu em 16/09/2026: *"quando eu iniciar o APP e for um líder, tem
    que verificar também se está em time"* -- e em 19/09 ele mostrou que não
    acontecia, porque o relógio da cadência é do SUPERVISOR e ele sobrevive ao
    ligar/desligar do modo APP. Medido no log do dia: religado 13 s depois de
    parar, nenhuma conferência; religado 2min35 depois, conferência 1,6 s
    após o arranque. Quem acabou de mexer no time religa em segundos.
    """
    if em_batalha is True:
        return False
    agora = time.monotonic()
    # `so_se_mudou` = o pulso do time: só a readição na hora (`bot/readicao.py`).
    fora_da_hora = so_se_mudou or (not no_arranque and agora < getattr(
        sup, "_proxima_conferencia_do_time", 0.0))
    if fora_da_hora and not readicao.hora_de_conferir(sup, memoria):
        return False
    sup._proxima_conferencia_do_time = agora + CADENCIA_DAS_CONFERENCIAS
    return montar_o_time(sup, memoria, continuar=_continuar_do(sup, continuar, True),
                         do_app=True)


# ===========================================================================
# A ÂNCORA DO TIME — o ponto inicial do líder vale para todos
# ===========================================================================
#
# *"Se o modo for Team, o comportamento individual é anulado: o líder captura a
# coordenada inicial dele e compartilha, e todos sobrescrevem o próprio ponto"*
# (usuário, 22/09/2026).
#
# O PROBLEMA QUE ISSO RESOLVE não é estético. Cada conta guarda o SEU ponto
# inicial, e a trava de distância puxa cada uma para o seu: quem ligou o bot
# dois passos para o lado volta para dois passos para o lado. Sob ataque, isso é
# um time esticado -- a Fada fora do alcance da cura, o dano longe do mob que
# está batendo no vizinho.
#
# O CANAL É O MURAL, e não arquivo. As contas são THREADS DO MESMO PROCESSO
# (uma por conta, `supervisor-<login>`), e o mural já é a memória compartilhada
# delas, com tranca -- é por onde passam a largada, o sinal de vida, o id de
# cada um e o convite. Um `team_anchor.json` acrescentaria disco, leitura em
# laço e um arquivo velho para limpar, para transportar dois inteiros entre
# threads que enxergam o mesmo dicionário.
#
# QUEM PUBLICA É SÓ O LÍDER, E UMA VEZ SÓ (no arranque do modo APP). Publicar de
# novo durante o farm moveria a âncora do time inteiro para onde o líder estiver
# -- e ele anda, porque a macro anda.
#
# A ESPERA DO SEGUIDOR TEM TETO, e o teto é `ESPERA_PELA_RESPOSTA` (4 s), já
# medido. A defasagem real entre o arranque de duas contas é de ~0,9 s (medido
# no log de 19/09/2026), então o teto é quatro vezes a distância conhecida.
# Estourado, o seguidor usa o ponto dele: começar espalhado é ruim, não começar
# é pior.


def publicar_a_ancora(sup, base: tuple[int, int] | None) -> bool:
    """O líder publica o ponto inicial do time. `True` = publicou.

    Chamada UMA VEZ, no arranque do modo APP. Fora de time não publica nada:
    conta sozinha não tem com quem compartilhar âncora.
    """
    if not ATIVADO or base is None:
        return False
    if not sup._tem_time_do_app():
        return False
    if sup._dono_da_macro().login != sup.account.login:
        return False                      # seguidor não dita âncora
    mural.publicar_ancora(sup.account.login, base)
    sup.log.info("Âncora do time: ponto inicial %s publicado para o time "
                 "inteiro.", base)
    return True


def ancora_do_lider(sup, teto: float = ESPERA_PELA_RESPOSTA,
                    continuar=None) -> tuple[int, int] | None:
    """O seguidor espera a âncora do líder. `None` = usa o ponto dele mesmo.

    É a TRAVA DE ESPERA do arranque: sem ela o seguidor montaria a trava de
    distância com a posição dele e só descobriria a do líder na volta seguinte
    -- ou nunca, porque a base só é lida uma vez.
    """
    if not ATIVADO:
        return None
    continuar = _continuar_do(sup, continuar, False)
    lider = sup._dono_da_macro()
    if lider.login == sup.account.login:
        return None                       # o líder é a fonte, não espera nada
    if not sup._tem_time_do_app():
        return None                       # solo segue exatamente como era

    limite = time.monotonic() + max(0.0, teto)
    avisou = False
    while True:
        ponto = mural.ancora_do_time(lider.login)
        if ponto is not None:
            sup.log.info("Âncora do time: uso o ponto inicial do líder '%s' "
                         "%s no lugar do meu.", lider.login, ponto)
            return ponto
        if not continuar() or time.monotonic() >= limite:
            break
        if not avisou:
            avisou = True
            sup.log.info("Âncora do time: esperando o líder '%s' publicar o "
                         "ponto inicial (teto de %.0fs).", lider.login, teto)
        time.sleep(PASSO_DA_ESPERA_DO_TIME)

    # RESERVA: a base do líder no config (29/11/2026: a Fada voltou da Hollow e ficava parada).
    base = (lider.settings.app._base_pos_x, lider.settings.app._base_pos_y)
    sup.log.warning("Âncora do time: o líder '%s' não publicou ponto inicial em %.0fs — %s.",
                    lider.login, teto, f"uso a base dele no config {base}" if any(base)
                    else "sigo com o meu")
    return base if any(base) else None


def _o_lider_vai_rodar(sup, lider) -> bool:
    """O líder está ligado E com o APP como função ativa?

    Esperar por um líder que não vai rodar é ficar parado para sempre -- e é o
    caso normal de quem liga uma conta sozinha para testar.
    """
    try:
        return (bool(getattr(lider, "enabled", False))
                and sup.config.funcao_ativa_da_conta(lider) == "app")
    except Exception:
        return False


def esperar_o_lider_montar(sup, memoria, aceitar=None,
                           em_batalha: bool | None = None,
                           continuar=None) -> bool:
    """O seguidor NÃO se mexe antes de o time estar de pé. `True` = entrou.

    *"Quando eu starto a função APP por um líder, a primeira coisa que deve ser
    vista, antes de executar qualquer outra coisa, de qualquer um se mexer, é
    verificar e montar o team"* -- usuário, 19/09/2026.

    Sem isto o seguidor larga na frente, e não por acaso: cada conta tem o seu
    supervisor, e as threads arrancam juntas. No log daquele dia a macro do
    seguidor começou 0,9 s ANTES de o líder sequer conferir o time.

    ELE SE PUBLICA ENQUANTO ESPERA, e essa linha não é enfeite: o líder só
    convida quem tem sinal de vida (`_esta_de_pe`), e quem está parado aqui
    ainda não rodou uma volta -- sem publicar, os dois se esperariam.

    O TETO É DERIVADO, não inventado: é o pior caso da montagem do líder
    (`ESPERA_PELA_RESPOSTA` x `TENTATIVAS_POR_MEMBRO` x membros). Estourado, a
    macro começa assim mesmo: o convite segue aceito lá dentro.
    """
    if not ATIVADO or memoria is None:
        return False
    continuar = _continuar_do(sup, continuar, True)
    lider = sup._dono_da_macro()
    if lider.login == sup.account.login:
        return False                      # o líder não espera por si mesmo
    if em_batalha is True:
        # APANHANDO, NÃO. Ficar parado sob ataque é a única coisa pior que
        # começar antes do time -- e lá dentro o convite continua sendo aceito.
        return False
    if not _o_lider_vai_rodar(sup, lider):
        return False
    nick_do_lider = (sup._nick_do_login(lider.login) or "").strip().lower()
    if not nick_do_lider:
        return False

    membros = [x for x in sup._membros_do_time() if x != lider.login]
    teto = ESPERA_PELA_RESPOSTA * TENTATIVAS_POR_MEMBRO * max(1, len(membros))
    sup.log.info("Time do APP: espero o líder '%s' montar o time antes de "
                 "começar a macro (teto de %.0fs).", lider.login, teto)

    limite = time.monotonic() + teto
    while time.monotonic() < limite:
        if not continuar():
            return False
        publicar_que_estou_de_pe(sup, memoria)
        presentes = _nicks_no_time(memoria)
        if presentes is not None and nick_do_lider in presentes:
            sup.log.info("Time do APP: estou no time do '%s' — começando a "
                         "macro.", lider.login)
            return True
        if aceitar is not None:
            aceitar()
        # A COROA PODE ESTAR COMIGO: aí quem convida o líder declarado sou eu.
        montar_se_for_a_hora(sup, memoria, None, so_se_mudou=True, continuar=continuar)
        time.sleep(PASSO_DA_ESPERA_DO_TIME)

    sup.log.warning("Time do APP: o líder '%s' não me pôs no time em %.0fs — "
                    "começo a macro assim mesmo e sigo aceitando convite lá "
                    "dentro.", lider.login, teto)
    return False


def aceitador_do_seguidor(sup, continuar=None):
    """(aceitar, fechar) para o seguidor usar DENTRO da macro. `(None, None)`
    quando não dá para montar.

    =====================================================================
    POR QUE ISTO PRECISOU EXISTIR
    =====================================================================

    O `InviteAcceptor` já existe e é bom -- mas ele vive num ramo do laço do
    supervisor que o modo APP NUNCA alcança: quem entra em `_rodar_modo_app`
    dá `continue` antes, e fica lá por horas. Uma conta rodando macro nunca
    aceitaria convite nenhum.

    A CADÊNCIA É A DO EXECUTOR, e não a da volta: o líder espera
    `ESPERA_PELA_RESPOSTA` por cada convite, e uma volta de macro pode passar
    disso sozinha. Por isso a chamada entra na espera fatiada da linha, junto do
    socorro e do perímetro -- ver `executor._esperar`.

    `exigir_caixa=True` é o que separa isto do aceitador da conta de reset:
    nenhum clique esquerdo sai sem prova de que há caixa na tela.
    """
    try:
        ctx = BotContext(
            config=sup.config, account=sup.account,
            pid=sup.pid, hwnd=sup.hwnd,
            stop_event=sup.stop_event, pause_event=sup.pause_event)
        ctx.parada_extra = continuar      # parada imediata, 08/11/2026
        emprestimo.ao_voltar(sup, ctx)    # voltando da Hollow: sai do time de lá
    except Exception as exc:
        sup.log.warning("Time do APP: não consegui montar o aceitador (%s). "
                        "Convite de time não será aceito nesta sessão.", exc)
        return None, None

    # QUEM EU SOU -- sem isto o aceitador não aceita nada.
    #
    # `BotContext` nasce com `char_name = None`, e quem preenche é a sessão do
    # supervisor, no contexto DELA; este aqui é outro. O `InviteAcceptor`
    # reconhece o convite pelo anúncio interno (`convite_pendente(meu_nick)`), e
    # com o nick vazio o dicionário nunca bate: o caminho do anúncio -- o único
    # que funciona sem imagem -- nem começa.
    #
    # MEDIDO em 16/09/2026: o líder convidou 'WizzOfBlazes5' quatro vezes,
    # esperou 4 s por cada uma e desistiu; o seguidor estava na macro e não
    # clicou nenhuma. A caixa ficou na tela SEIS HORAS, até o aceitador do
    # supervisor pegá-la num religar do bot.
    #
    # O NOME CONFIRMADO NO LOGIN vem primeiro -- é o que a memória leu. O do
    # config é reserva, e é com ele que o líder anuncia.
    confirmado = getattr(getattr(sup, "_ctx_atual", None), "char_name", "")
    ctx.char_name = (confirmado or sup.account.last_char_name or "").strip()

    aceitador = InviteAcceptor(ctx, exigir_caixa=True)

    def aceitar() -> None:
        try:
            aceitador.check_and_accept()
        except Exception as exc:
            sup.log.debug("Time do APP: aceite falhou (%s).", exc)

    return aceitar, ctx.close


def capturar_a_base_do_app(sup, app, memoria, log, origem: str) -> None:
    """Grava a posição atual como base da trava -- UMA VEZ POR ARRANQUE.

    O relogin não é arranque: a marca só volta a `False` com o APP desligado
    (e o supervisor nasce de novo a cada Iniciar). Achado C5 (27/09/2026):
    docs/decisoes/time-do-app.md, "A ÂNCORA VAI PARA O CONFIG TAMBÉM".
    """
    if sup._base_do_app_capturada:
        log.info("Trava de posição: relogin -- mantenho a base do config "
                 "(só o arranque pedido pelo usuário a fotografa).")
        return
    if memoria is None:
        return
    try:
        pos = memoria.position()
        if pos is None:
            return
        x, y = pos
        if x == 0 and y == 0:
            return
        app._base_pos_x, app._base_pos_y = x, y
        sup.config.save()
        sup._base_do_app_capturada = True
        log.info("Trava de posição: base inicial salva no config %s (%s)",
                 pos, origem)
    except Exception as exc:
        log.warning("Trava de posição: falha ao salvar base inicial (%s): %s",
                    origem, exc)
