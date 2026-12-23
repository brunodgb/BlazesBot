"""A ABA "ENTRAR EM CAVE", pronta para a tela: lista de caves, personagens e andamento.

`web_app.py` só delega (ele está no teto de tamanho). A lógica de entrar mora em
`bot/entrar_na_cave`; aqui fica só o que a tela precisa: quais personagens têm
o cliente aberto (casados pelo TÍTULO da janela, que é o nick) e a recusa
quando o bot está rodando -- os dois disputariam o mesmo cliente.

Importado SOB DEMANDA, por `automacao()`: puxa o pymem e o ClientGate.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .bot.app.afericao_do_aliado import clientes_abertos
from .bot.entrar_na_cave import CAVES, ctx_livre, entrada
from .config import BotConfig
from .core.dados_do_mundo import ENTRADAS_DE_CAVE
from .core.identidade import para_a_tela
from .core.lugar_pelo_jogo import ler as ler_o_lugar


def _pids_por_uid(config: BotConfig) -> dict[str, int]:
    return {j["conta"].uid: j["pid"] for j in clientes_abertos(config) if j["conta"]}


def _nick(conta: Any) -> str:
    """O NICK do personagem, nunca o login da conta (vazio até o bot aprender o nick)."""
    return (conta.last_char_name or "").strip()


def _npc_da_porta(cave_id: int) -> str:
    return next((e.npc_nome.strip() for e in ENTRADAS_DE_CAVE.get(cave_id, ())
                 if e.npc_nome.strip()), "")


def opcoes(config: BotConfig) -> dict[str, Any]:
    """As caves e os personagens (com `aberto`: há cliente do jogo para ele).

    Cada personagem traz classe, retrato e a função que o bot lhe deu, para a
    tela mostrar quem é quem; cada cave, o NPC da porta.
    """
    pids = _pids_por_uid(config)
    return {
        "caves": [{"nome": nome, "id": cave_id, "npc": _npc_da_porta(cave_id)}
                  for nome, cave_id in CAVES],
        "personagens": [{"uid": c.uid, "nick": _nick(c), "aberto": c.uid in pids,
                         "grupo": (c.grupo or "").strip(), "funcao": config.funcao_ativa_da_conta(c),
                         "classe": (t := para_a_tela(c))["classe"], "retrato": t["retrato"]}
                        for c in config.accounts],
    }


def _onde(item: tuple[str, int]) -> tuple[str, str]:
    uid, pid = item
    try:
        lugar = ler_o_lugar(pid, ctx_livre())
    except Exception:  # cliente travado ou fechando: "não sei", a tela mostra vazio
        lugar = None
    return uid, (lugar.area or lugar.zona or "") if lugar else ""


def locais(config: BotConfig) -> dict[str, str]:
    """Onde cada personagem com o jogo aberto está, pelo jogo (uid -> sub-área)."""
    pids = _pids_por_uid(config)
    if not pids:
        return {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(_onde, pids.items()))


def iniciar(config: BotConfig, cave_id: Any, uids: Any) -> dict[str, Any]:
    """Começa a entrar nos personagens `uids`. `{ok, erro}`. O estado sai por uid."""
    if cave_id not in {i for _, i in CAVES}:
        return {"ok": False, "erro": "Escolha uma cave da lista."}
    pids = _pids_por_uid(config)
    alvos = [(c.uid, pids[c.uid], c.login) for c in config.accounts
             if c.uid in (uids or []) and c.uid in pids]
    if not alvos:
        return {"ok": False, "erro": "Marque ao menos um personagem com o jogo aberto."}
    if entrada().em_andamento():
        return {"ok": False, "erro": "Já há uma entrada em andamento. Pare antes."}
    entrada().iniciar(int(cave_id), alvos, config)
    return {"ok": True}


def andamento() -> dict[str, Any]:
    """O estado de cada personagem: `entrando`, `dentro`, `parado` ou `falhou`."""
    # `cave_id` e os uids voltam para a tela se reencontrar a entrada ao reabrir a aba.
    estados = entrada().estado()
    return {"rodando": entrada().em_andamento(), "cave_id": entrada().cave_id,
            "uids": list(estados), "estados": estados}


def parar() -> None:
    entrada().parar()
