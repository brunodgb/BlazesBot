"""As opções do APP na ponte web: o que a tela lê e o que ela grava.

`web_app.py` só delega (catraca de tamanho): a conversão e os limites do
`AppConfig` moram aqui, movidos verbatim de `web_app.py` em 26/11/2026.

A escrita NÃO assume padrão para chave ausente onde o comentário do campo diz
isso -- mantém o valor atual.
"""
from __future__ import annotations

from typing import Any

from .config import (
    MINIMO_DE_ESPERA_DO_APP_MS,
    PASSOS_DO_APP,
    AppConfig,
    normalizar_minimo_para_atacar,
    normalizar_modelos,
    normalizar_mortes,
    normalizar_pct,
    normalizar_raio,
    normalizar_time_logins,
    normalizar_time_modo,
)


def ler(app: AppConfig, lider_do_time: str) -> dict[str, Any]:
    """O `app` da conta como a tela lê."""
    return {
        "enabled": app.enabled,
        "apagar_lixo_a_cada": app.apagar_lixo_a_cada,
        "apagaveis": app.apagaveis,
        "travar_posicao": app.travar_posicao,
        "shuffle_apos_n_voltas": app.shuffle_apos_n_voltas,
        # A LINHA 0 da macro: o tempo depois do TAB.
        "espera_depois_do_tab_ms": app.espera_depois_do_tab_ms,
        "time_logins": app.time_logins,
        "time_modo": app.time_modo,
        "fada": app.fada,
        "cura_pedir_pct": app.cura_pedir_pct,
        "cura_parar_pct": app.cura_parar_pct,
        "pocao_batalha_pct": app.pocao_batalha_pct,
        "cura_sem_parar": app.cura_sem_parar,
        "posicao_perfeita": app.posicao_perfeita,
        "mortes_para_parar": app.mortes_para_parar,
        "raio_do_perimetro": app.raio_do_perimetro,
        "minimo_para_atacar": app.minimo_para_atacar,
        "derrubar_sozinho": app.derrubar_sozinho,
        "so_revidar_sem_fada": app.so_revidar_sem_fada,
        # Seguidora de time: a tela esconde o que só o líder decide.
        "lider_do_time": lider_do_time,
        "steps": [{"key": p.key, "delay_ms": p.delay_ms} for p in app.steps],
    }


def gravar(alvo: AppConfig, app: dict[str, Any]) -> None:
    """Aplica o `app` que a tela mandou."""
    alvo.enabled = bool(app.get("enabled", False))
    alvo.apagar_lixo_a_cada = max(0, int(app.get("apagar_lixo_a_cada", 10) or 0))
    # A LISTA DE ITENS QUE ESTA CONTA APAGA. O padrão do `get` é O VALOR
    # ATUAL: a janela dos itens é outra tela, e um payload do editor sem a
    # chave APAGARIA a seleção inteira, em silêncio.
    alvo.apagaveis = normalizar_modelos(
        app.get("apagaveis", alvo.apagaveis))
    alvo.travar_posicao = bool(app.get("travar_posicao", True))
    shuffle = app.get("shuffle_apos_n_voltas")
    alvo.shuffle_apos_n_voltas = max(0, int(30 if shuffle in (None, "") else shuffle))  # 0 = nunca
    # O PISO DE 100 ms TAMBÉM AQUI. A tela já o impõe no campo, mas a ponte
    # aceita o que o JavaScript mandar -- e "a tela impõe" não é garantia,
    # é boa vontade. Ver `MINIMO_DE_ESPERA_DO_APP_MS`.
    alvo.espera_depois_do_tab_ms = max(
        MINIMO_DE_ESPERA_DO_APP_MS, int(app.get("espera_depois_do_tab_ms", 1000) or 0))
    # O TIME. O padrão do `get` é O VALOR ATUAL, e não o default do
    # dataclass: enquanto a tela do time não existir, um payload sem a
    # chave APAGARIA o time já configurado -- em silêncio, que é como este
    # projeto perde configuração. Chave ausente significa "não mexi nisto".
    alvo.time_logins = normalizar_time_logins(
        app.get("time_logins", alvo.time_logins))
    alvo.time_modo = normalizar_time_modo(
        app.get("time_modo", alvo.time_modo))
    alvo.fada = bool(app.get("fada", alvo.fada))
    alvo.cura_pedir_pct = normalizar_pct(
        app.get("cura_pedir_pct"), alvo.cura_pedir_pct)
    alvo.cura_parar_pct = normalizar_pct(
        app.get("cura_parar_pct"), alvo.cura_parar_pct)
    alvo.pocao_batalha_pct = max(0, min(99, int(
        app.get("pocao_batalha_pct", alvo.pocao_batalha_pct) or 0)))
    alvo.cura_sem_parar = bool(app.get("cura_sem_parar", alvo.cura_sem_parar))
    alvo.posicao_perfeita = bool(
        app.get("posicao_perfeita", alvo.posicao_perfeita))
    alvo.mortes_para_parar = normalizar_mortes(app.get("mortes_para_parar"))
    alvo.raio_do_perimetro = normalizar_raio(app.get("raio_do_perimetro"))
    alvo.minimo_para_atacar = normalizar_minimo_para_atacar(
        app.get("minimo_para_atacar", alvo.minimo_para_atacar))
    alvo.derrubar_sozinho = bool(app.get("derrubar_sozinho", alvo.derrubar_sozinho))
    alvo.so_revidar_sem_fada = bool(
        app.get("so_revidar_sem_fada", alvo.so_revidar_sem_fada))
    passos =(app.get("steps") or [])[:PASSOS_DO_APP]
    for i, passo in enumerate(alvo.steps):
        bruto = passos[i] if i < len(passos) else {}
        passo.key = str(bruto.get("key", "") or "").upper()
        passo.delay_ms = max(MINIMO_DE_ESPERA_DO_APP_MS,
                             int(bruto.get("delay_ms", 800) or 0))


# ---------------------------------------------------------------------------
# O SEGUIDOR É DO LÍDER (usuário, 05/12/2026): fora do time, ou com a função do
# líder desligada, quem fazia a função com ele para. Vale para qualquer função.
# Motivo: tirada do time da conta01, a Fada emprestada ligou a Hollow sozinha,
# como líder de si mesma; com a função desligada ela volta ao time do APP pela
# convocação do líder de lá (`bot/emprestimo`).
# ---------------------------------------------------------------------------

def _logins(lista: Any) -> set[str]:
    return {str(x).strip().lower() for x in (lista or [])}


def seguidores_na_funcao(config: Any, lider: Any, funcao: str,
                         logins: set[str] | None = None) -> list[Any]:
    """Quem do time do líder (ou de `logins`) está ligado na MESMA função que ele."""
    nomes = _logins(lider.settings.app.time_logins) if logins is None else logins
    return [m for m in config.accounts
            if funcao and m is not lider and m.login.strip().lower() in nomes
            and config.funcao_ativa_da_conta(m) == funcao]


def gravar_com_o_time(config: Any, lider: Any, app: dict[str, Any], avisar: Any) -> None:
    """`gravar`, e quem saiu do time para a função que fazia com o líder."""
    antes = _logins(lider.settings.app.time_logins)
    gravar(lider.settings.app, app)
    saiu = antes - _logins(lider.settings.app.time_logins)
    for membro in seguidores_na_funcao(config, lider, config.funcao_ativa_da_conta(lider), saiu):
        config.definir_funcao_da_conta(membro, "")
        avisar(membro.login, "Saiu do time de %s: a função foi desligada.", lider.login)
