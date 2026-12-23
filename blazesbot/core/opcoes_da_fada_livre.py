"""AS OPÇÕES DA FADA LIVRE, o ecossistema novo da Fairy (01/12/2026).

Mora num módulo próprio, e não em `config.py`, porque o `config.py` é um herdado
da catraca de tamanho e este bloco não depende de nada dele. Quem usa:
`config.AccountSettings.fada_livre` (o bloco gravado por conta), a ponte web
(`web_fada_livre`) e o laço (`bot/fada_livre/`).

O QUE É: uma função da conta, ao lado de BC, HH, PCP, Hollow e APP -- exclusiva
como elas. A Fairy liga na aba "Fada" e passa a curar e reviver TODO o time do
painel do jogo, sem depender de o aliado ser conta do BlazesBot e sem clique do
usuário. As teclas (cura, Cure Spell, reviver, sentar, auto-seleção, pet) são as
da aba Teclas da própria conta; aqui ficam só os números.
"""
from __future__ import annotations

from dataclasses import dataclass

# Padrões do usuário (Q13, 01/12/2026).
CURAR_ABAIXO_PADRAO = 80
CURAR_ATE_PADRAO = 100
CRITICO_PADRAO = 40          # metade do "curar abaixo de"
SENTAR_ABAIXO_PADRAO = 10    # mana
LEVANTAR_EM_PADRAO = 30      # mana
DISTANCIA_DING_YIN_PADRAO = 26   # u, chefe x Fada (usuário, 06/12/2026; a medir)


@dataclass
class FadaLivreConfig:
    """Os números da Fada livre. Uma função por conta: `enabled` liga e as outras saem."""

    enabled: bool = False
    # Quem está ABAIXO disto (em % da vida) entra na fila de cura; vale também
    # para ela mesma, fora de batalha. Em batalha ela se cura até 100%.
    curar_abaixo_pct: int = CURAR_ABAIXO_PADRAO
    # A cura de cada alvo vai até aqui (a Healing Spell, sem parar).
    curar_ate_pct: int = CURAR_ATE_PADRAO
    # Abaixo disto o aliado fura a fila e a preferência entre reviver e curar.
    critico_pct: int = CRITICO_PADRAO
    # Não senta, a menos que a mana caia abaixo de `sentar_abaixo_pct`; aí fica
    # sentada até `levantar_em_pct`.
    sentar_abaixo_pct: int = SENTAR_ABAIXO_PADRAO
    levantar_em_pct: int = LEVANTAR_EM_PADRAO
    # Ligado, o morto passa na frente de qualquer ferido. Desligado, ela cura
    # todos os feridos primeiro e só revive quando ninguém está abaixo de
    # `curar_abaixo_pct`.
    foco_em_reviver: bool = False
    # Ligado, ela não cura ninguém (nem a si mesma): só revive quem morrer.
    somente_reviver: bool = False
    # A Cure Spell entra no alvo que ela já cura, a cada ~8 s, quando a tecla
    # existe. Nunca troca de alvo só para isso.
    cure_spell_intercalada: bool = True
    # Ligado, ela foge do Flower Aroma (`bot/fada_livre/fuga.py`) e das poças do
    # chão dele. Desligado por padrão: só vale na luta contra esse chefe (usuário,
    # 06/12/2026, "nem sempre vou usar").
    fugir_do_aroma: bool = False
    # DR, o Ding Yin (usuário, 06/12/2026): ela fica na coordenada fixa (área
    # segura) e só revive com o chefe longe do lugar de onde vai lançar
    # (`bot/fada_livre/ding_yin.py`). Sem fuga: a área segura dispensa.
    ding_yin: bool = False
    # PROVISÓRIO (usuário: "vamos remover quando eu tiver a informação concreta"):
    # a distância mínima do chefe, em u, até medir o AOE dele ao vivo.
    distancia_ding_yin: int = DISTANCIA_DING_YIN_PADRAO
    # Ligado, ela lança o Purple Crystal em si mesma (usuário, 06/12/2026): 20 min
    # de chance de reviver no lugar, 5 min de recarga. A tecla mora aqui, na aba
    # Fada, e não na aba Teclas (escolha do usuário).
    usar_purple_crystal: bool = False
    tecla_purple_crystal: str = ""
    # A COORDENADA FIXA (usuário, 06/12/2026): sem nada para fazer, ela volta para
    # cá, e é para cá que volta se morrer. Gravada pela tela na hora
    # (`web_posicao_fixa`, fora do "Salvar alterações"); None = sem coordenada.
    _posicao_fixa_x: int | None = None
    _posicao_fixa_y: int | None = None
    _posicao_fixa_lugar: str = ""


def normalizar(cfg: FadaLivreConfig) -> FadaLivreConfig:
    """Põe cada número na faixa e na ordem certa. Idempotente; devolve `cfg`.

    A ORDEM IMPORTA: o crítico não passa do "curar abaixo de", o "curar até" não
    fica abaixo dele, e a mana de levantar fica acima da de sentar. Um arquivo
    editado à mão (ou uma tela com campo livre) não pode inverter isso.
    """
    def _faixa(valor: object, minimo: int, maximo: int, padrao: int) -> int:
        try:
            return max(minimo, min(maximo, int(valor)))
        except (TypeError, ValueError):
            return padrao

    cfg.enabled = bool(cfg.enabled)
    cfg.foco_em_reviver = bool(cfg.foco_em_reviver)
    cfg.somente_reviver = bool(cfg.somente_reviver)
    cfg.cure_spell_intercalada = bool(cfg.cure_spell_intercalada)
    cfg.fugir_do_aroma = bool(cfg.fugir_do_aroma)
    cfg.ding_yin = bool(cfg.ding_yin)
    cfg.distancia_ding_yin = _faixa(cfg.distancia_ding_yin, 10, 40, DISTANCIA_DING_YIN_PADRAO)
    cfg.usar_purple_crystal = bool(cfg.usar_purple_crystal)
    cfg.tecla_purple_crystal = str(cfg.tecla_purple_crystal or "").strip()
    if not (isinstance(cfg._posicao_fixa_x, int) and isinstance(cfg._posicao_fixa_y, int)):
        cfg._posicao_fixa_x = cfg._posicao_fixa_y = None   # meia coordenada não vale
    cfg._posicao_fixa_lugar = str(cfg._posicao_fixa_lugar or "")
    cfg.curar_abaixo_pct = _faixa(cfg.curar_abaixo_pct, 2, 99, CURAR_ABAIXO_PADRAO)
    cfg.critico_pct = _faixa(cfg.critico_pct, 1, cfg.curar_abaixo_pct - 1, CRITICO_PADRAO)
    cfg.curar_ate_pct = _faixa(cfg.curar_ate_pct, cfg.curar_abaixo_pct, 100, CURAR_ATE_PADRAO)
    cfg.sentar_abaixo_pct = _faixa(cfg.sentar_abaixo_pct, 1, 98, SENTAR_ABAIXO_PADRAO)
    cfg.levantar_em_pct = _faixa(cfg.levantar_em_pct, cfg.sentar_abaixo_pct + 1, 99,
                                 LEVANTAR_EM_PADRAO)
    return cfg
