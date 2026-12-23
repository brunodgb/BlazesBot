"""A CHEGADA AO MUNDO -- o que a conta faz quando a memória confirma o personagem.

Instante único de cada sessão (o primeiro login e cada relogin): HP e posição
legíveis, o objeto do jogador populado. Antes disso o patch do pet bug não pega e
o objeto de quadro do FPS não existe.

Vieram do `AccountSupervisor` em 24/11/2026, pela catraca de tamanho do
`supervisor.py` (no molde de `guardas_da_sessao.py`): são funções de `sup` e não
têm estado próprio. Quem chama é `AccountSupervisor`, no laço que espera a
memória ficar legível. NENHUMA delas derruba a sessão: falha vira aviso.
A classe e o retrato (`anotar_a_identidade`) entraram junto, no mesmo instante.
"""
from __future__ import annotations

from collections.abc import Callable

from ..core import patch_do_cliente, teclas_do_jogo, versao_do_cliente


def ao_chegar(sup, memoria) -> None:
    """Tudo que roda com o personagem confirmado no mundo, na ordem."""
    versao_do_cliente.conferir(memoria, sup.log)   # só avisa (P7)
    conferir_as_teclas(sup)
    aplicar_o_pet_bug(sup)
    aplicar_o_fps(sup)
    anotar_a_identidade(sup, memoria)


def conferir_as_teclas(sup) -> None:
    """O Keys Setting do jogo: ajusta, traz as teclas das funções do jogo e confere
    as da barra (`core/teclas_do_jogo`). Roda antes de qualquer rotina usar tecla.

    A leitura, a gravação no config e o esconder jogadores são de
    `teclas_do_jogo.atualizar`, a mesma que relê no meio da sessão.
    """
    reler_as_teclas(sup)
    try:
        teclas_do_jogo.conferir(sup.pid, sup.account.settings.keys, sup.log)
    except Exception as exc:
        sup.log.warning("Não consegui conferir as teclas com o jogo (a sessão segue): %s", exc)


def reler_as_teclas(sup, so_se_mudou: bool = False) -> list[str]:
    """`teclas_do_jogo.atualizar` com as peças do supervisor."""
    return teclas_do_jogo.atualizar(
        sup.pid, sup.hwnd, sup.account.settings.keys, sup.config,
        sup.account.farms, sup.log, so_se_mudou=so_se_mudou)


def limpeza_que_rele_as_teclas(sup, continuar) -> Callable[[], object]:
    """A limpeza da bolsa do APP, que antes relê as teclas do jogo.

    É o ponto de releitura do APP (14/12/2026, `docs/decisoes/sistema.md`): o
    APP não tem cidade, e a limpeza roda entre voltas, ~16 vezes por hora. A
    tecla do inventário é lida NA HORA: posta no jogo no meio da sessão, a
    limpeza liga sozinha na passagem seguinte. Quem confere se o deletador do
    APP está ligado é o supervisor (`bot/` não importa ecossistema).
    """
    avisou: list[bool] = []

    def limpar():
        reler_as_teclas(sup, so_se_mudou=True)
        tecla = sup.account.settings.keys.inventory
        if tecla:
            return sup.abrir_a_bolsa_e_apagar(tecla, continuar, continuar)
        if not avisou:
            avisou.append(True)
            sup.log.info("Limpeza da bolsa desligada: o inventário não tem tecla "
                         "simples no jogo (System > Keys Setting).")
        return None

    return limpar


def anotar_a_identidade(sup, memoria) -> None:
    """A classe (memória) e o retrato (tela), guardados para o painel da conta.

    Aqui, e não depois: a janela ainda não foi minimizada (`minimize_clients`
    vem logo em seguida), então a captura tem imagem. Janela sem imagem (já
    estava minimizada) não apaga o retrato anterior. `core/identidade.py`.
    """
    from ..core import identidade
    from ..core.vision import capture_window

    try:
        classe = memoria.classe()
        if classe and classe != sup.account.classe:
            sup.account.classe = classe
            sup.config.save()
        png = identidade.recortar_o_retrato(capture_window(sup.hwnd))
        if png:
            identidade.gravar_o_retrato(sup.account.garantir_uid(), png)
        sup.log.info("Classe: %s; retrato %s.", identidade.nome_da_classe(classe) or "não lida",
                     "guardado" if png else "não capturado (janela sem imagem)")
    except Exception as exc:
        sup.log.warning("Classe e retrato falharam (a sessão segue): %s", exc)


def aplicar_o_pet_bug(sup) -> None:
    """O PET BUG NATIVO (`core/patch_do_cliente`) -- em TODA conta.

    Decisão do usuário, 13/10/2026: *"o petbug em si vai ser para todos,
    só cuida para não confundir com o F12"*. Revoga o "só BC e HH" de
    07/09: o patch ajuda a conta a ficar online, e isso vale com ou sem
    função ativa. O F12 continua só na cave (`_aplicar_petbug`).

    SÓ COM O PERSONAGEM NO MUNDO, confirmado pela memória: *"se ativar
    antes não vai funcionar"*. Quem chama garante isso.
    """
    from ..core import coleta_de_pets

    try:
        fixes = sup.config.pet_fixes()
        nativo = patch_do_cliente.aplicar(sup.pid, sup.log, fixes=fixes)
        if nativo.ok:
            sup.log.info("PET BUG (nativo): %s", nativo)
        else:
            sup.log.warning("PET BUG (nativo): %s", nativo)
        # A COLETA entra no lugar do NOP do Fix 1 -- sem ela os pets que
        # saem da visão nunca são apagados. Ver `core/coleta_de_pets.py`.
        if patch_do_cliente.FIX_1 in fixes:
            coleta = coleta_de_pets.instalar(sup.pid, sup.log)
            (sup.log.info if coleta.ok else sup.log.warning)(
                "COLETA DE PETS: %s", coleta)
    except Exception as exc:
        sup.log.warning("PET BUG (nativo) falhou (a sessão segue): %s", exc)


def aplicar_o_fps(sup) -> None:
    """O FPS de agora (`fps_do_cliente.alvos_da_config`): 60 fps com as opções
    globais ligadas, 30 fps dentro do horário de 30 FPS.

    Mesmo momento do RaaskiBot: depois do login concluído, com o objeto de
    quadro já vivo. Lida AO VIVO da config: marcar vale no próximo login, e
    um relogin às 23:00 nasce a 30 fps, não a 60.
    """
    from ..core import fps_do_cliente

    quadro, fundo = fps_do_cliente.alvos_da_config(sup.config)
    fps_do_cliente.aplicar_em_todos([sup.pid], sup.log, quadro=quadro, fundo=fundo)
