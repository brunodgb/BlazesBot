"""A AUTOMAÇÃO, importada SOB DEMANDA pela ponte web -- nunca na abertura.

Medido em 20/10/2026 (disco quente): no topo do `web_app` ela custava ~0,3 s de
import antes de a janela existir, e antes até da primeira linha do log ("log
iniciado"). Com o disco frio (a primeira abertura do dia) o custo é maior, pelo
relato do usuário, mas não foi medido. O ramo traz cv2 + numpy + numpy.libs
(~160 MB em disco, lidos e examinados pelo antivírus na primeira carga), e mais
win32ui, o supervisor, o pymem e o psutil. Nada disso serve para DESENHAR a
tela. Os polls (`estado`, `puxar_log`) também não usam esses módulos; quem usa
são os cliques: Iniciar, ferramentas, lixo, posição fixa, salvar a config e a
imagem da aferição.

`aquecer()` importa tudo numa thread quando a janela aparece, para o primeiro
clique não pagar o import a frio com o botão parecendo travado. A TRAVA
serializa o import entre o aquecimento e as threads da ponte (o pywebview
atende cada chamada numa thread própria). Import circular do `bot/` em duas
threads ao mesmo tempo pode levantar `_DeadlockError`, por isso todo import
tardio do ramo no `web_app` passa por `automacao()`.

Quem usa: só o `web_app`. Contrato travado por `tests/test_abertura_leve.py`
(o import do `web_app` não pode carregar a automação).
"""
from __future__ import annotations

import logging
import threading
from types import SimpleNamespace
from typing import Any

_TRAVA = threading.Lock()


def automacao() -> SimpleNamespace:
    """Os módulos da automação (importa na 1ª vez; depois é consulta ao cache)."""
    with _TRAVA:
        from . import web_entrar_em_cave, web_lixo, web_posicao_fixa
        from .bot.afericao_do_lixo import abrir_a_imagem
        from .bot.app import afericao
        from .bot.bc import amostragem_de_cliques, teste_venda
        from .bot.gerente import BotManager
        from .bot.watchdog import client_pids
        from .core import fps_do_cliente, patch_do_cliente
    return SimpleNamespace(
        web_lixo=web_lixo, web_posicao_fixa=web_posicao_fixa, afericao=afericao,
        web_entrar_em_cave=web_entrar_em_cave,
        amostragem_de_cliques=amostragem_de_cliques, teste_venda=teste_venda,
        BotManager=BotManager, abrir_a_imagem=abrir_a_imagem,
        client_pids=client_pids, fps_do_cliente=fps_do_cliente,
        patch_do_cliente=patch_do_cliente)


def _aquecer() -> None:
    try:
        automacao()
        _ligar_a_recarga_ao_vivo()
        _gerar_as_grades_que_faltam()
    except Exception:  # o clique tenta de novo e mostra o erro; aqui, só o log
        logging.getLogger("blazes").exception("Aquecimento da automação falhou")


def _ligar_a_recarga_ao_vivo() -> None:
    """Atualização ao vivo do DEV (`core/recarga_ao_vivo`); no `.exe`, nada.

    Aqui porque o `aquecer` é o primeiro ponto com a automação carregada, e a
    pergunta "o bot está rodando?" (o `--iniciar` do relançamento) precisa dela.
    """
    from .bot.supervisor import AccountSupervisor
    from .core import recarga_ao_vivo, reinicio_seguro
    reinicio_seguro.configurar(lambda: any(
        isinstance(t, AccountSupervisor) and t.is_alive() for t in threading.enumerate()))
    recarga_ao_vivo.ligar()


def _gerar_as_grades_que_faltam() -> None:
    """As grades andáveis que faltam neste PC saem do data.evp dele (em thread).

    Aqui, e não no `_main`: o módulo traz o numpy, e lá ele atrasava a janela.
    """
    from .config import DEFAULT_CONFIG_PATH, BotConfig
    from .core import grade_andavel
    grade_andavel.garantir(BotConfig.load(DEFAULT_CONFIG_PATH).pasta_do_jogo)


def aquecer() -> None:
    """Importa a automação em segundo plano (no `shown` da janela; idempotente)."""
    threading.Thread(target=_aquecer, daemon=True, name="aquecer-automacao").start()


class PonteDaEntrada:
    """Os métodos da aba "Entrar em cave" na ponte (`web_app.Api` herda daqui).

    Mora aqui porque o `web_app.py` está no teto de tamanho; usa `self._app`.
    Lista e deixa entrar TODOS os personagens, mesmo os que o bot está usando:
    a escolha é do usuário.
    """

    _app: Any   # posto pelo `Api.__init__`

    def opcoes_de_entrada(self) -> dict:
        return automacao().web_entrar_em_cave.opcoes(self._app.config)

    def entrar_em_cave(self, cave_id, uids) -> dict:
        return automacao().web_entrar_em_cave.iniciar(self._app.config, cave_id, uids)

    def locais_dos_personagens(self) -> dict:
        return automacao().web_entrar_em_cave.locais(self._app.config)

    def andamento_da_entrada(self) -> dict:
        return automacao().web_entrar_em_cave.andamento()

    def parar_entrada(self) -> dict:
        automacao().web_entrar_em_cave.parar()
        return {"ok": True}
