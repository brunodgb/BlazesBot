"""O EMPRÉSTIMO: uma conta do time do APP vai fazer a Hollow de outra e volta.

Pedido do usuário em 29/11/2026, decidido no grilling do mesmo dia: tirar a
Fada do time do APP por um tempo (ex.: fazer a Hollow com a conta01) sem os
damage morrerem, e ela voltar ao time NA HORA quando terminar. Só vale para a
Hollow. O porquê de cada regra: `docs/decisoes/time-do-app.md`, seção "O
empréstimo para a Hollow".

=========================================================================
O ESTADO É DERIVADO DO CONFIG -- só o "ainda não voltou" vive aqui
=========================================================================

"Emprestada" = a conta está na lista de time (`time_logins`) de uma conta que
não roda APP (a líder da Hollow) E na de um líder do APP. Nada novo no
`config.json`: as duas listas já existem e sobrevivem a reabrir o bot.

"Na Hollow agora" = `hollow_farm`. Quem liga é a líder da Hollow ao largar
(`hollow/time_hollow.reclamar_o_time`), e com ele a conta já sai do APP sozinha:
`Account.farms` tira a conta da convocação do líder do APP
(`supervisor._lider_do_time`) e da lista de membros (`_membros_do_time`). Ao
fim (ou parada, morte, queda) a função vira `""` e a mesma convocação a puxa
de volta. Isso já existia; este módulo acrescenta só o que faltava:

1. `_FORA` -- quem saiu emprestado e ainda não CHEGOU ao spot: é o que libera
   a saída do time da Hollow, o reconvite rápido e o Devolver. Mora na memória
   do processo: reabrir o bot no meio da volta o esquece, e a conta segue o
   caminho normal do APP. O reativo dos damage (`sem_fada_no_spot`) vale para
   QUALQUER falta da Fada no spot, não só o empréstimo.
2. Sair do time da Hollow no jogo antes de aceitar o convite do líder do APP
   (`ao_voltar`), e o líder reconvidar a cada `PASSO_DO_RECONVITE` em vez dos
   30 s da conferência (`hora_de_reconvidar`).
3. Longe demais do spot: a conta espera o botão **Devolver** (`esperar_o_devolver`).
4. Queda de qualquer conta de um time da Hollow com emprestada desliga a
   Hollow do time todo (`na_queda`).

DEPENDÊNCIA CRUZADA: usado pela Hollow (`time_hollow`), pelo time do APP
(`time_do_app`, `sozinho`, `posicao_fixa`), pelo supervisor e pela ponte web.
Mora em `bot/` porque fala dos dois ecossistemas; não importa nenhum deles.
"""
from __future__ import annotations

import threading
import time
from typing import Any

import win32gui

from . import mural

# Cadência do reconvite enquanto alguém volta de empréstimo. Decisão de
# projeto, não medida: o convite pelo ClientGate entra em ~1 s (log de
# 28/11/2026) e a conferência normal é de 30 s (`CADENCIA_DAS_CONFERENCIAS`).
PASSO_DO_RECONVITE = 3.0
# Passo da espera pelo botão Devolver: só lê uma flag e aceita convite.
PASSO_DA_ESPERA_PELO_DEVOLVER = 1.0
# Teto da volta: entrou no APP e, passado isto, não chegou nem espera o
# Devolver -- a volta acabou (rede para quem não passa pela ida ao spot: sem
# âncora, sem `travar_posicao`). Decisão de projeto: o teto da própria ida é
# `posicao_fixa.TETO_DA_IDA_NO_ARRANQUE`; isto é folga sobre ele.
TETO_DA_VOLTA = 300.0

MOTIVO_LONGE = ("de onde o personagem está ele não consegue voltar ao spot. "
                "Leve-o para perto do spot e clique em Devolver.")

_LOCK = threading.Lock()
_FORA: set[str] = set()
_SAIU_DO_TIME: set[str] = set()
_ULTIMO_RECONVITE: dict[str, float] = {}
_VOLTA_DESDE: dict[str, float] = {}
_ESPERANDO_O_DEVOLVER: set[str] = set()


def limpar() -> None:
    """Iniciar do bot: nada de empréstimo velho de uma sessão anterior."""
    with _LOCK:
        for estado in (_FORA, _SAIU_DO_TIME, _ULTIMO_RECONVITE, _VOLTA_DESDE,
                       _ESPERANDO_O_DEVOLVER):
            estado.clear()


def _chave(login: str | None) -> str:
    return (login or "").strip().lower()


def _conta(config: Any, login: str) -> Any:
    k = _chave(login)
    return next((c for c in config.accounts if _chave(c.login) == k), None)


# -- quem dá para emprestar (a tela) -------------------------------------------

def lider_do_app(config: Any, login: str, ignorar: str = "") -> str:
    """O líder do time do APP desta conta, só se ele RODA o APP; senão `""`.

    `config.lider_do_time_do_app` devolve qualquer dono de lista (a do PCP e a
    da Hollow são a mesma), preferindo quem roda APP.
    """
    lider = config.lider_do_time_do_app(login, ignorar=ignorar)
    conta = _conta(config, lider) if lider else None
    return lider if conta is not None and conta.settings.app.enabled else ""


def aceita_emprestimo(config: Any, conta: Any) -> bool:
    """Esta conta pode pegar emprestado? Só não quem roda APP (próprio ou de seguidora).

    QUALQUER FUNÇÃO LIGADA (usuário, 29/11/2026: *"deve aparecer mesmo com uma
    função ativa, para eu poder ir editando"*). O empréstimo só VALE na Hollow:
    a ida é o `reclamar_o_time` da Hollow, e o PCP não pega a Fada emprestada
    (`pcp/equipe._equipe_do`). BC e HH não usam a lista de time.
    """
    return not conta.settings.app.enabled and not lider_do_app(config, conta.login)


def emprestaveis(config: Any, hollow: Any) -> list[dict[str, object]]:
    """As contas de times do APP que `hollow` pode pegar emprestado, Fadas primeiro.

    Só SEGUIDORAS de um líder do APP: o líder segura o time inteiro e não
    aparece. Conta com APP próprio sem time também fica de fora -- ela não tem
    para onde voltar sozinha (a volta é a convocação do líder).
    """
    if not aceita_emprestimo(config, hollow):
        return []
    lista = []
    for o in config.accounts:
        if o is hollow or not o.login or not o.enabled or o.bc_farm or o.hh_farm or o.pcp_farm:
            continue
        lider = lider_do_app(config, o.login, ignorar=hollow.login)
        if lider:
            lista.append({"login": o.login, "nick": o.last_char_name.strip(),
                          "fada": bool(o.settings.app.fada), "lider": lider})
    return sorted(lista, key=lambda x: not x["fada"])


# -- a ida ------------------------------------------------------------------------

def marcar_se_emprestada(config: Any, conta: Any, log: Any) -> None:
    """Chamado pela líder da Hollow para cada conta da lista dela, ao largar."""
    lider = lider_do_app(config, conta.login)
    if not lider:
        return
    with _LOCK:
        nova = _chave(conta.login) not in _FORA
        _FORA.add(_chave(conta.login))
        _SAIU_DO_TIME.discard(_chave(conta.login))
    if nova:
        log.info("Empréstimo: %s sai do time do APP de %s para a Hollow.",
                 conta.login, lider)


def marcar_se_longe(config: Any, login: str) -> None:
    """Emprestada que o bot reabriu longe do spot: o `_FORA` que o processo esqueceu.

    Ao vivo, 04/12/2026: a Fada reaberta na porta do SSC caiu na trava de posição
    e PAROU; a conta01 ligou a Hollow e ninguém rodou a rotina que sai do time do
    APP. Marcada, ela espera o Devolver (ou a Hollow a pegar), viva, como na volta.
    Emprestada = seguidora de um líder do APP E na lista de quem não roda APP.
    """
    k = _chave(login)
    if lider_do_app(config, login) and any(
            not o.settings.app.enabled and _chave(o.login) != k
            and k in (_chave(str(x)) for x in o.settings.app.time_logins)
            for o in config.accounts):
        with _LOCK:
            _FORA.add(k)


def fora(login: str) -> bool:
    """Saiu emprestada e ainda não chegou de volta ao spot."""
    with _LOCK:
        return _chave(login) in _FORA


def voltando(config: Any, login: str) -> bool:
    """Já terminou a Hollow (sem `hollow_farm`) e ainda não chegou ao spot."""
    conta = _conta(config, login)
    if conta is None or conta.hollow_farm or not fora(login):
        return False
    with _LOCK:
        desde = _VOLTA_DESDE.get(_chave(login))
        vencida = (desde is not None and _chave(login) not in _ESPERANDO_O_DEVOLVER
                   and time.monotonic() - desde > TETO_DA_VOLTA)
    if vencida:
        chegou(login, None)
        return False
    return True


def saiu_da_hollow(config: Any, login: str) -> bool:
    """Emprestada que já deixou a Hollow: a líder não a convida de novo nesta rotina."""
    conta = _conta(config, login)
    return (conta is not None and not conta.hollow_farm
            and bool(lider_do_app(config, conta.login)))


def sem_fada_no_spot(config: Any, lider: Any) -> bool:
    """Com a opção do líder ligada, o time está sem Fada curando no spot?

    Usuário, 29/11/2026, revendo a Q2 do grilling: *"pode ser sempre que estiver
    sem fada, no caso se ela cai, se não está no time, se por algum motivo está
    sem fada e a flag está ativa, eles ficam apenas no reativo"*. Então não é só
    o empréstimo: Fada presente = uma conta Fada da lista, fora da Hollow, com o
    laço de cura batendo no mural (`mural.fada_de_pe`). O laço só começa depois
    da ida ao spot, então "batendo" já quer dizer "chegou". Time sem conta Fada
    na lista, com a opção ligada, também fica só revidando -- é o que a opção diz.
    """
    app = lider.settings.app
    if not getattr(app, "so_revidar_sem_fada", False) or not app.time_logins:
        return False
    for login in [lider.login, *app.time_logins]:
        conta = _conta(config, str(login))
        if (conta is not None and conta.settings.app.fada and not conta.hollow_farm
                and mural.fada_de_pe(conta.login)):
            chegou(conta.login, None)
            return False
    return True


# -- a volta ----------------------------------------------------------------------

def ao_voltar(sup: Any, ctx: Any) -> None:
    """Sai do time da Hollow no jogo, uma vez, antes de aceitar o do APP.

    Chamado do `time_do_app.aceitador_do_seguidor`, por onde a Fada e os damage
    passam ao entrar no APP -- ANTES de qualquer convite. Sem isto o convite do
    líder do APP bate num personagem que ainda está no time da Hollow.
    """
    login = _chave(sup.account.login)
    if not voltando(sup.config, login):
        return
    with _LOCK:
        _VOLTA_DESDE.setdefault(login, time.monotonic())
        if login in _SAIU_DO_TIME:
            return
        _SAIU_DO_TIME.add(login)
    from .team import TeamService
    try:
        time_ = TeamService(ctx)
        if time_.in_team:
            sup.log.info("Empréstimo: saindo do time da Hollow para voltar ao APP.")
            time_.sair_do_time()
    except Exception as exc:
        with _LOCK:
            _SAIU_DO_TIME.discard(login)     # tenta de novo na próxima entrada
        sup.log.warning("Empréstimo: não consegui sair do time da Hollow (%s).", exc)


def hora_de_reconvidar(config: Any, lider_login: str) -> bool:
    """O líder do APP deve conferir o time AGORA, fora da cadência de 30 s?"""
    lider = _conta(config, lider_login)
    if lider is None or not any(
            voltando(config, str(x)) for x in lider.settings.app.time_logins):
        return False
    agora = time.monotonic()
    with _LOCK:
        if agora - _ULTIMO_RECONVITE.get(_chave(lider_login), 0.0) < PASSO_DO_RECONVITE:
            return False
        _ULTIMO_RECONVITE[_chave(lider_login)] = agora
    return True


def motivo_longe(sup: Any) -> str | None:
    """O aviso da tela quando quem volta está longe demais para ir sozinho."""
    return MOTIVO_LONGE if voltando(sup.config, sup.account.login) else None


def esperar_o_devolver(sup: Any, log: Any) -> bool:
    """Longe do spot ao voltar: espera o botão Devolver. `True` = tentar de novo.

    Parada, mas viva: aceita o convite do líder do APP enquanto espera (*"assim
    que ela fica ociosa ela fica sem team e o líder do APP já readiciona"*). O
    Devolver só apaga o freio; quem decide se dá para ir é a mesma ida ao spot.
    """
    if not (sup._freio_da_morte and voltando(sup.config, sup.account.login)):
        return False
    from .time_do_app import aceitador_do_seguidor
    log.warning("Empréstimo: %s", MOTIVO_LONGE)
    aceitar, fechar = aceitador_do_seguidor(sup)
    login = _chave(sup.account.login)
    with _LOCK:
        _ESPERANDO_O_DEVOLVER.add(login)
    try:
        while (sup._freio_da_morte and voltando(sup.config, login)
               and sup._lider_do_time() is not None
               and not sup.stop_event.is_set() and win32gui.IsWindow(sup.hwnd)):
            if aceitar is not None:
                aceitar()
            sup.stop_event.wait(PASSO_DA_ESPERA_PELO_DEVOLVER)
    finally:
        with _LOCK:
            _ESPERANDO_O_DEVOLVER.discard(login)
        if fechar is not None:
            fechar()
    if not voltando(sup.config, login) or sup._lider_do_time() is None:
        # A Hollow a pegou de novo, ou o líder do APP a largou: o freio era
        # desta espera, não de uma parada.
        sup._motivo_do_freio = None
        sup._freio_da_morte = False
        return False
    return not sup.stop_event.is_set() and not sup._freio_da_morte


def esperando_o_devolver(sup: Any) -> bool:
    """A tela mostra o botão Devolver? (`gerente.summary`)"""
    return bool(sup._freio_da_morte and voltando(sup.config, sup.account.login))


def devolver(sup: Any) -> bool:
    """O botão Devolver: solta o freio para a ida ao spot tentar de novo."""
    if not esperando_o_devolver(sup):
        return False
    sup._motivo_do_freio = None
    sup._freio_da_morte = False
    sup.log.info("Empréstimo: Devolver pedido -- tentando voltar ao spot.")
    return True


def chegou(login: str, log: Any) -> None:
    """Chegou ao spot: os damage voltam a atacar."""
    with _LOCK:
        if _chave(login) not in _FORA:
            return
        _FORA.discard(_chave(login))
        _SAIU_DO_TIME.discard(_chave(login))
        _VOLTA_DESDE.pop(_chave(login), None)
    if log is not None:
        log.info("Empréstimo: %s de volta ao spot do APP.", login)


# -- a queda ----------------------------------------------------------------------

def _lider_da_hollow(config: Any, conta: Any) -> Any:
    if conta.hollow_farm and any(
            lider_do_app(config, str(x)) for x in conta.settings.app.time_logins):
        return conta
    return config.lider_do_hollow(conta)


def membros_com_emprestada(config: Any, lider: Any) -> list[Any]:
    """As contas da lista da líder, se alguma for emprestada; senão `[]`."""
    membros = [c for x in lider.settings.app.time_logins
               if (c := _conta(config, str(x))) is not None]
    if not any(lider_do_app(config, c.login) for c in membros):
        return []
    return membros


def na_queda(config: Any, conta: Any, log: Any) -> None:
    """Caiu alguém de um time da Hollow com emprestada: a Hollow desliga no time.

    Usuário (Q15): *"se alguma conta do team hollow cair não faz sentido
    continuar"*. A emprestada volta ao APP pela convocação; a líder fica online
    e parada. Time da Hollow SEM emprestada segue como sempre (relogin e
    continua): a regra nasceu do empréstimo e não mexe no resto da Hollow.
    """
    if not conta.hollow_farm:
        return          # já saiu da Hollow (emprestada de volta): não derruba ninguém
    try:
        lider = _lider_da_hollow(config, conta)
        if lider is None or not lider.hollow_farm:
            return
        membros = membros_com_emprestada(config, lider)
        if not membros:
            return
        log.warning("Empréstimo: %s caiu -- a Hollow de %s desliga no time todo.",
                    conta.login, lider.login)
        for c in [lider, *membros]:
            if c.hollow_farm:
                config.definir_funcao_da_conta(c, "")
        config.save()
    except Exception as exc:
        log.warning("Empréstimo: falha ao desligar a Hollow após a queda (%s).", exc)
