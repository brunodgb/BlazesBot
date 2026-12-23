"""As opções do Hollow na ponte web: o que a tela lê e o que ela grava.

Irmão de `web_pcp`. Chave ausente mantém o atual: o editor antigo não zera nada.
O progresso nunca vem da tela: a rotina grava no mesmo objeto, e um editor aberto
há minutos sobrescreveria a etapa em que a conta está.
"""
from __future__ import annotations

import dataclasses
from typing import Any

from .config import Account, BotConfig, HollowConfig
from .core import i18n
from .web_pcp import aplicar_campos

CASAS_DE_ATAQUE = 4

# Os limites do `HollowPanel`: 1x a 3x; poção de 1 a 99; HP seguro até 100.
LIMITES = {
    "hollow_run_times": (1, 3),
    "use_hp_potion": (1, 99),
    "use_mana_potion": (1, 99),
    "use_bp_hp": (1, 99),
    "use_bp_mana": (1, 99),
    "hollow_safe_hp": (1, 100),
    "aoe_ate_mana": (1, 100),
    "fairy_hybrid_heal_below_hp": (1, 99),   # 100 curaria a cada arranhão
}
PROGRESSO = ("current_state", "current_run", "should_deliver_quest",
             "quests_feitas_hoje", "quests_feitas_data", "lw_feito_data", "ss_feito_data")


def ler(hollow: HollowConfig) -> dict[str, Any]:
    """O bloco `hollow` do editor da conta: todo campo do `HollowConfig`."""
    return dataclasses.asdict(hollow)


def bloco_do_editor(config: BotConfig, conta: Account) -> dict[str, Any]:
    """`ler`, mais o que a tela precisa: líder ou membro (a dica do topo muda)."""
    return {**ler(conta.settings.hollow), "e_membro": config.lider_do_hollow(conta) is not None}


def _casas(bruto: object) -> list[str]:
    lista = list(bruto) if isinstance(bruto, list | tuple) else []
    casas = [str(x or "").strip().upper() for x in lista[:CASAS_DE_ATAQUE]]
    return casas + [""] * (CASAS_DE_ATAQUE - len(casas))


def gravar(hollow: HollowConfig, dados: dict[str, Any]) -> None:
    """Aplica o bloco `hollow` do editor em `hollow`, no objeto vivo da rotina."""
    fora = {*PROGRESSO, "ataques"}
    aplicar_campos(hollow, {k: v for k, v in dados.items() if k not in fora}, LIMITES)
    if "ataques" in dados:
        hollow.ataques = _casas(dados["ataques"])
    hollow.tecla_mana = hollow.tecla_mana.upper()
    hollow.tecla_mana_em_batalha = hollow.tecla_mana_em_batalha.upper()


def contas_do_grupo(config: BotConfig, conta: Account) -> list[Account]:
    """A conta e as do grupo dela: os membros, se for líder; a líder, se for membro."""
    lider = config.lider_do_hollow(conta)
    logins = [lider.login] if lider else conta.settings.app.time_logins
    por_login = {c.login.strip().lower(): c for c in config.accounts if c.login}
    grupo = [conta]
    for login in logins:
        outra = por_login.get(str(login).strip().lower())
        if outra is not None and all(outra is not g for g in grupo):
            grupo.append(outra)
    return grupo


def contas_do_hollow(config: BotConfig) -> list[Account]:
    """As contas ativas com o Hollow ligado, líder ou membro."""
    return [c for c in config.accounts if c.enabled and c.hollow_farm]


def sem_return_charm(config: BotConfig, contas: list[Account]) -> list[str]:
    """Os logins, do grupo destas contas, sem a tecla do Return Charm.

    O Guild Token tem recarga de 10 min: não cobre o retorno depois de cada chefe.
    """
    faltando: list[str] = []
    for conta in contas:
        for membro in contas_do_grupo(config, conta):
            nome = membro.login or membro.last_char_name
            if not membro.settings.keys.stone_charm.strip() and nome not in faltando:
                faltando.append(nome)
    return faltando


def bloqueio_do_return_charm(config: BotConfig, contas: list[Account]) -> str:
    """O aviso traduzido que impede o Hollow de começar, ou "" se nada falta."""
    faltando = sem_return_charm(config, contas)
    if not faltando:
        return ""
    texto = i18n.traduzir("hollow_sem_return_charm", config.idioma)
    return texto.format(contas=", ".join(faltando))


def portao(config: BotConfig, contas: list[Account],
           respostas: Any) -> dict[str, Any] | None:
    """O que precisa acontecer antes de o Hollow destas contas começar.

    Falta o Return Charm em alguém do grupo: recusa, com o aviso. Conta com
    `pegar_quests` desligado é AJUDANTE e a tela confirma: sem `respostas`
    devolve `ajudantes` para perguntar; com elas (`{uid: "confirmar"|"ativar"}`),
    "ativar" grava `pegar_quests = True`. `None` = segue.
    """
    erro = bloqueio_do_return_charm(config, contas)
    if erro:
        return {"ok": False, "erro": erro, "erros": [erro]}
    respostas = respostas if isinstance(respostas, dict) else {}
    ajudantes = [c for c in contas if not c.settings.hollow.pegar_quests]
    ativou = False
    for conta in ajudantes:
        if respostas.get(conta.uid) == "ativar":
            conta.settings.hollow.pegar_quests = True
            ativou = True
    if ativou:
        config.save()
    sem_resposta = [c for c in ajudantes if c.uid not in respostas]
    if sem_resposta:
        return {"ok": False, "ajudantes": [
            {"uid": c.uid, "login": c.login or c.last_char_name} for c in sem_resposta]}
    return None


def respostas_gravadas(config: BotConfig) -> dict[str, str]:
    """O início sem tela (`--iniciar`): ajudante é escolha gravada, segue sem perguntar.

    A trava do Return Charm continua valendo.
    """
    return {c.uid: "confirmar" for c in contas_do_hollow(config)}


def portao_do_iniciar(config: BotConfig, respostas: Any) -> dict[str, Any] | None:
    """O `iniciar`: `config.validate()`, depois o `portao` das contas ativas do Hollow."""
    problemas = config.validate()
    if problemas:
        return {"ok": False, "erros": problemas}
    return portao(config, contas_do_hollow(config), respostas)


def ao_ligar(app: Any, uid: str, qual: str, respostas: Any) -> dict[str, Any] | None:
    """Ligar o Hollow numa conta com o bot rodando. Parado, quem confere é o Iniciar."""
    if qual != "hollow" or not (app.manager and app.manager.running()):
        return None
    return portao(app.config, [app._conta(uid)], respostas)


def resetar_estado(app: Any, uid: str) -> dict[str, Any]:
    """`UiBridge`, "hollowResetState": zera a conta e o grupo dela, rodando ou não."""
    try:
        conta = app._conta(uid)
        app._status(conta.login, "Hollow: zerando o progresso!")
        for membro in contas_do_grupo(app.config, conta):
            if app.manager:
                app.manager.resetar_hollow(membro.login)
            membro.settings.hollow.zerar_progresso()
            app._status(conta.login, "[%s] progresso do Hollow zerado.", membro.login)
        app.config.save()
    except Exception as exc:
        return {"ok": False, "erro": str(exc)}
    return {"ok": True}
