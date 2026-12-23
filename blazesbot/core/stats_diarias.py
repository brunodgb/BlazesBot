"""Histórico diário de runs, por conta, retendo os últimos 7 dias.

Complementa o `RunStats` em memória (`blazesbot/bot/context.py`), que zera ao
fechar o bot. Aqui cada run completa é gravada num arquivo `data/stats_diarias.json`,
agregada por dia (`YYYY-MM-DD`) e por conta (`chave(conta)`: o `uid`), para a interface mostrar
"quantas vezes rodou hoje, ontem…" e o tempo médio por run — mesmo entre sessões.

Formato do arquivo:
{
    "<uid da conta>": {
        "2026-08-07": {
            "runs": 3, "success": 2, "fail": 1,
            "total_run_seconds": 450.0, "total_boss_seconds": 300.0,
            "total_prep_seconds": 60.0, "last_boss_seconds": 120.0
        },
        "2026-08-06": {
            "runs": 5, "success": 4, "fail": 1,
            "total_run_seconds": 700.0, "total_boss_seconds": 480.0,
            "last_boss_seconds": 95.0
        }
    }
}

`total_run_seconds` acumula a duração inteira de cada run; `total_boss_seconds`
acumula só o trecho de navegação até a frente do boss (o combate fica de fora);
`falhas_por_motivo` (opcional, só em dia com falha COM motivo) conta as falhas por
categoria estável do aborto -- ex. "estagio:coral", "morto", "parado", "equipe"
(o PCP informa; BC e HH não passam motivo e o campo nem aparece no dia deles).
`pacotes_de_coragem` (opcional, `.get(..., 0)`) conta os Package of Courage ABERTOS no
dia, por qualquer ecossistema que os use (BC e PCP): é do dia e não da run, então
tem função própria (`registrar_pacotes`).
`itens_do_dado` (opcional, só em dia com item rolado) conta por tipo os itens ganhos
no dado do PCP (`registrar_dado`; o tipo é o nome do PNG da pasta de loot, sem `.png`).
`total_prep_seconds` acumula o preparo de entrada (curar, buffs, pet, montar), que
NÃO está dentro do `total_run_seconds`. `tempo_rodando_seconds` é o tempo inteiro
com uma cave ligada e o personagem no jogo (dentro e fora da cave), somado em
fatias pelo laço comum das caves.
`last_boss_seconds` é o `total_boss_seconds` da ÚLTIMA run do dia -- não acumula,
é substituído a cada run nova, para a interface mostrar "quanto foi até o boss na
última vez" mesmo depois de fechar o bot.

A gravação segue o mesmo cuidado do `config.py`: escrita atômica (`os.replace`)
sob `_LOCK_ARQUIVO`, porque a interface e os supervisores gravam do mesmo
processo em threads diferentes — sem isso uma escrita interrompida deixaria o
arquivo pela metade (e stats pela metade é histórico de run mentindo).
"""

from __future__ import annotations

import json
import os
import threading
from datetime import date, timedelta
from pathlib import Path
from typing import Any

# Mesmo lugar relativo do config, já que `main.py` roda com a raiz como cwd.
ARQUIVO = Path("data") / "stats_diarias.json"

# Quantos dias de histórico manter (hoje + os 6 anteriores = uma semana).
DIAS_RETIDOS = 7

_LOCK_ARQUIVO = threading.Lock()

# Cache em memória: carregado no primeiro acesso, atualizado a cada gravação.
# Estrutura: { login: { data_iso: {runs, success, fail, total_run_seconds,
#                                 total_boss_seconds, last_boss_seconds} } }
_dados: dict[str, dict[str, dict[str, Any]]] | None = None


def caminho() -> Path:
    return ARQUIVO


def chave(conta) -> str:
    """A chave da conta no arquivo: o `uid`, que sobrevive à troca de login.

    O usuário troca o login de uma conta (para um amigo entrar sem derrubar o
    relogin) e a conta continua a mesma; chavear pelo login zerava o histórico
    dela (01/12/2026, `conta01` -> `conta012`). Histórico gravado pelo login é
    movido para o `uid` na primeira consulta. Sem `uid`, vale o login.
    """
    login = (getattr(conta, "login", "") or "").strip()
    uid = (getattr(conta, "uid", "") or "").strip()
    if not uid:
        return login
    dados = _carregar()
    if uid not in dados and login in dados:
        dados[uid] = dados.pop(login)
    return uid


def registrar_run(login: str, ok: bool, duracao: float,
                  duracao_ate_o_boss: float = 0.0,
                  duracao_do_preparo: float = 0.0, motivo: str = "") -> None:
    """Acrescenta uma run completa ao dia de hoje da conta e grava no disco.

    `duracao` é o tempo inteiro da run; `duracao_ate_o_boss` é só a navegação
    até a frente do boss (combate fora); `duracao_do_preparo` é o preparo de
    entrada, que fica FORA de `duracao`. `motivo` (só de run que FALHOU) entra em
    `falhas_por_motivo`. Chamado uma vez por run (frequência
    baixa), então gravar a cada chamada quer dizer: se o bot for fechado no
    meio, não se perde a contagem.
    """
    login = (login or "").strip()
    if not login:
        return

    dados = _carregar()
    hoje = date.today().isoformat()
    alvo = dados.setdefault(login, {}).setdefault(hoje, _dia_vazio())
    alvo["runs"] += 1
    # `.get` porque o arquivo pode ter sido gravado por uma versão anterior,
    # sem a chave nova; sem isso um dia já existente estouraria KeyError.
    alvo["total_run_seconds"] = (
        alvo.get("total_run_seconds", 0.0) + max(0.0, duracao))
    alvo["total_boss_seconds"] = (
        alvo.get("total_boss_seconds", 0.0) + max(0.0, duracao_ate_o_boss))
    alvo["total_prep_seconds"] = (
        alvo.get("total_prep_seconds", 0.0) + max(0.0, duracao_do_preparo))
    # Só a última importa: substitui a cada run, não acumula.
    alvo["last_boss_seconds"] = max(0.0, duracao_ate_o_boss)
    if ok:
        alvo["success"] += 1
    else:
        alvo["fail"] += 1
        if motivo:
            por_motivo = alvo.setdefault("falhas_por_motivo", {})
            por_motivo[motivo] = por_motivo.get(motivo, 0) + 1

    _gravar()


def registrar_tempo_rodando(login: str, segundos: float) -> None:
    """Soma `segundos` de cave RODANDO (dentro e fora dela, logado) ao dia de hoje.

    Quem chama é o laço comum das caves (`bot/rotina_de_cave.py`), em fatias, e
    não por run: o tempo da venda, da porta e da morte também conta.
    """
    login = (login or "").strip()
    if not login or segundos <= 0:
        return
    alvo = _carregar().setdefault(login, {}).setdefault(
        date.today().isoformat(), _dia_vazio())
    alvo["tempo_rodando_seconds"] = alvo.get("tempo_rodando_seconds", 0.0) + segundos
    _gravar()


def registrar_pacotes(login: str, quantos: int) -> None:
    """Soma `quantos` Package of Courage abertos ao dia de hoje da conta e grava.

    Contador COMUM (BC e PCP abrem o pacote pelo mesmo gesto, `bot/pacote_de_coragem`).
    Não é por run: o dia criado aqui nasce vazio, como o de `registrar_run`.
    """
    login = (login or "").strip()
    if not login or quantos <= 0:
        return
    alvo = _carregar().setdefault(login, {}).setdefault(
        date.today().isoformat(), _dia_vazio())
    alvo["pacotes_de_coragem"] = alvo.get("pacotes_de_coragem", 0) + quantos
    _gravar()


def registrar_dado(login: str, itens: list[str]) -> None:
    """Soma os `itens` ROLADOS no dado (PCP) ao dia de hoje, por tipo (nome sem `.png`)."""
    login = (login or "").strip()
    if not login or not itens:
        return
    alvo = _carregar().setdefault(login, {}).setdefault(
        date.today().isoformat(), _dia_vazio())
    por_tipo = alvo.setdefault("itens_do_dado", {})
    for nome in itens:
        tipo = nome[:-4] if nome.lower().endswith(".png") else nome
        por_tipo[tipo] = por_tipo.get(tipo, 0) + 1
    _gravar()


def cartoes_do_dia(hoje: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Os cartões de contador do dia que não são de run: pacotes de Courage e itens do dado."""
    itens = hoje.get("itens_do_dado", {})
    return {
        "pacotes_hoje": {"rotulo": "Pacotes de Courage hoje",
                         "valor": str(hoje.get("pacotes_de_coragem", 0))},
        "dado_hoje": {"rotulo": "Itens ganhos no dado hoje",
                      "valor": ", ".join(f"{n} x{q}" for n, q in sorted(itens.items()))
                      or "—"},
        "falhas_motivo_hoje": {"rotulo": "Falhas por motivo hoje",
                               "valor": ", ".join(f"{m} x{q}" for m, q in sorted(
                                   hoje.get("falhas_por_motivo", {}).items())) or "—"},
    }


def ultimos_dias(login: str, n: int = DIAS_RETIDOS) -> list[tuple[str, dict[str, Any]]]:
    """Lista `(data_iso, dia)` dos últimos n dias da conta, mais recente primeiro.

    Dias sem registro aparecem com zero (runs=0 etc.), para a interface
    mostrar "0" em vez de um buraco no meio da semana.
    """
    login = (login or "").strip()
    dados = _carregar().get(login, {})
    hoje = date.today()
    return [
        (dia.isoformat(), dados.get(dia.isoformat(), _dia_vazio()))
        for dia in (hoje - timedelta(days=delta) for delta in range(n))
    ]


def conhece(login: str) -> bool:
    """Se há histórico salvo para esta conta (qualquer dia retido)."""
    login = (login or "").strip()
    return bool(_carregar().get(login))


# ------------------------------------------------------------ helpers internos


def _carregar() -> dict[str, dict[str, dict[str, Any]]]:
    """Lê o arquivo uma vez e guarda em memória. Ausência = histórico vazio."""
    global _dados
    if _dados is None:
        if ARQUIVO.exists():
            with ARQUIVO.open(encoding="utf-8") as fh:
                _dados = json.load(fh)
        else:
            _dados = {}
    return _dados


def _gravar() -> None:
    """Grava o cache em disco de forma atômica, podando dias antigos."""
    global _dados
    limite = date.today() - timedelta(days=DIAS_RETIDOS - 1)

    # Podagem: só mantém `DIAS_RETIDOS` dias por conta (do mais antigo ao hoje).
    podado: dict[str, dict[str, dict[str, Any]]] = {}
    for login, dias in _carregar().items():
        filtrados = {
            dia: valor for dia, valor in dias.items()
            if _parse_dia(dia) is not None and _parse_dia(dia) >= limite
        }
        if filtrados:
            podado[login] = filtrados
    _dados = podado

    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK_ARQUIVO:
        temporario = ARQUIVO.with_name(ARQUIVO.name + ".tmp")
        with temporario.open("w", encoding="utf-8") as fh:
            json.dump(_dados, fh, indent=2, ensure_ascii=False)
        os.replace(temporario, ARQUIVO)


def _parse_dia(texto: str) -> date | None:
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def _dia_vazio() -> dict[str, Any]:
    return {"runs": 0, "success": 0, "fail": 0,
            "total_run_seconds": 0.0, "total_boss_seconds": 0.0,
            "total_prep_seconds": 0.0, "last_boss_seconds": 0.0,
            "tempo_rodando_seconds": 0.0}