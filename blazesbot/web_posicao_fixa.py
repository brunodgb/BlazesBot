"""A COORDENADA FIXA DO APP E DA FADA LIVRE NA TELA -- ler, salvar e apagar. 16/10/2026.

DEPENDÊNCIA CRUZADA (06/12/2026): a Fada livre usa a mesma tela e as mesmas
regras de salvar, no bloco `fada_livre` (`funcao="fada_livre"`). Ela NÃO trava
com a função rodando: o laço dela relê a coordenada a cada conferência, então
mudar com ela ligada vale na hora (`bot/fada_livre/laco.py`).

`web_app.py` só delega. As regras, do usuário:

  * SALVAR SEM X,Y lê a posição do personagem no jogo; COM X,Y grava o
    digitado. Lida do jogo, leva o nome do lugar junto (se a leitura responder);
    digitada, vale em qualquer mapa.
  * TRAVADO COM O APP RODANDO naquela conta: *"para não poder alterar a menos
    que ele pare a função ou desligue o bot"*.

A LEITURA AO VIVO NÃO DISPUTA O CLIENTE COM O BOT: com a conta rodando, ela usa
o PID do supervisor dela, só lendo memória (nem tecla, nem clique). Com o bot
parado, adota a janela como as ferramentas de bancada (`bot/app/afericao.py`) e
devolve o PID no fim -- sem isso o bot real abriria um cliente novo.

Quando a fixa VALE no arranque é de `bot/posicao_fixa.py`.
"""
from __future__ import annotations

from typing import Any

from .bot.posicao_fixa import tem_posicao_fixa
from .bot.supervisor import AccountSupervisor
from .config import Account, BotConfig, coordenada_ou_none
from .core.memory import Memory


def _supervisor_vivo(manager, conta: Account):
    if manager is None:
        return None
    return next((s for s in manager.supervisors
                 if s.is_alive() and s.account.login == conta.login), None)


FUNCOES = ("app", "fada_livre")


def travado(manager, conta: Account, funcao: str = "app") -> bool:
    """A conta está com o APP rodando agora? O membro convocado pelo líder roda
    o APP com a própria caixa desmarcada (`_lider_do_time`), e conta também.
    A Fada livre nunca trava (ver o topo)."""
    if funcao != "app":
        return False
    sup = _supervisor_vivo(manager, conta)
    return sup is not None and (conta.settings.app.enabled
                                or sup._lider_do_time() is not None)


def estado(manager, conta: Account, funcao: str = "app") -> dict[str, Any]:
    app = getattr(conta.settings, funcao)
    fixa = tem_posicao_fixa(app)
    return {"ok": True, "travado": travado(manager, conta, funcao),
            "x": app._posicao_fixa_x if fixa else None,
            "y": app._posicao_fixa_y if fixa else None,
            "lugar": app._posicao_fixa_lugar if fixa else ""}


def _ler_pela_memoria(pid: int) -> tuple[int, int, str] | None:
    """(x, y, lugar) do personagem NO MUNDO, ou `None`."""
    memoria = Memory(pid)
    try:
        pos = memoria.position()
        if not memoria.critical_ok() or pos is None or pos == (0, 0):
            return None
        try:
            lugar = memoria.location() or ""
        except Exception:
            lugar = ""
        return pos[0], pos[1], lugar
    finally:
        memoria.close()


def _posicao_ao_vivo(config: BotConfig, conta: Account, manager,
                     ocupado: bool) -> tuple[int, int, str] | None:
    sup = _supervisor_vivo(manager, conta)
    if sup is not None:
        return _ler_pela_memoria(sup.pid) if sup.pid else None
    if ocupado:
        return None          # adotar a janela disputaria o PID com o bot
    supervisor = AccountSupervisor(config, conta)
    try:
        adotada = supervisor._adotar_janela_existente()
        if not adotada:
            return None
        # O PID ADOTADO É DESTE SUPERVISOR -- é o que deixa o `_release` do
        # `finally` desfazer a reserva (mesmo passo de `afericao.py`). Sem ele,
        # o Iniciar seguinte pulava a janela já logada e abria um cliente novo.
        supervisor.pid, supervisor.hwnd = adotada[0], adotada[1]
        if not adotada[2]:
            return None
        return _ler_pela_memoria(adotada[0])
    finally:
        supervisor._release()


def _preenchido(valor: Any) -> bool:
    return valor is not None and str(valor).strip() != ""


def tratar(app_web, conta: Account, acao: str, x: Any = None,
           y: Any = None, funcao: str = "app") -> dict[str, Any]:
    """`acao` = 'ler' | 'salvar' | 'apagar'; `funcao` = o bloco que guarda a
    coordenada (`FUNCOES`). `app_web` é o `_App` da ponte."""
    if funcao not in FUNCOES:
        return {"ok": False, "erro": f"função desconhecida: {funcao!r}"}
    config, manager = app_web.config, app_web.manager
    ocupado = app_web._bot_ocupado()
    if acao == "ler":
        return estado(manager, conta, funcao)
    if acao not in ("salvar", "apagar"):
        return {"ok": False, "erro": f"ação desconhecida: {acao!r}"}
    if travado(manager, conta, funcao):
        return {"ok": False, "erro": "Pare o APP desta conta para mudar a "
                                     "coordenada fixa."}
    app = getattr(conta.settings, funcao)
    if acao == "apagar":
        app._posicao_fixa_x = app._posicao_fixa_y = None
        app._posicao_fixa_lugar = ""
    else:
        cx, cy = coordenada_ou_none(x), coordenada_ou_none(y)
        if any(_preenchido(v) and c is None for v, c in ((x, cx), (y, cy))):
            return {"ok": False, "erro": "X e Y têm de ser números inteiros."}
        if (cx is None) != (cy is None):
            return {"ok": False, "erro": "Preencha X e Y, ou deixe os dois "
                                         "vazios para ler a posição do jogo."}
        if cx is None:
            lida = _posicao_ao_vivo(config, conta, manager, ocupado)
            if lida is None:
                return {"ok": False, "erro": "Não consegui ler a posição: entre "
                        "no jogo com este personagem, ou digite X e Y."}
            cx, cy, lugar = lida
        else:
            lugar = ""
        app._posicao_fixa_x, app._posicao_fixa_y = cx, cy
        app._posicao_fixa_lugar = lugar
    config.save()
    return estado(manager, conta, funcao)
