"""AS GUARDAS DA SESSÃO -- o que o supervisor confere antes de agir numa conta.

Nasceram como métodos do `AccountSupervisor` na auditoria de 27/09/2026 (achados
C4, C6 e A2) e vieram para cá no mesmo dia, pela catraca de tamanho do
`supervisor.py`. São funções de `sup` (o `AccountSupervisor`), no molde de
`fada_montagem.py` e `time_do_app.py`: perguntam a ele o que só ele sabe (conta,
pid, janela, as marcas da sessão) e não têm estado próprio.

  * `aceitar_o_personagem_lido` -- grava o nick lido da memória, a menos que
    seja OUTRO personagem da conta (aí a conta fica online e parada);
  * `motivo_da_parada` -- por que a conta está parada (freio da morte ou
    personagem errado), ou `None`;
  * `a_queda_esta_confirmada` -- se o `Disconnected` da sessão foi queda de
    verdade, a única coisa que autoriza fechar o jogo.

O porquê de cada uma: docs/INVARIANTES.md, seção "Login e relogin", e
docs/decisoes/morte-no-app.md ("O freio").
"""
from __future__ import annotations

from pathlib import Path

import win32gui

from ..core.vision import TemplateLibrary
from .watchdog import DcReason, avaliar_saude


def aceitar_o_personagem_lido(sup, nome: str, *, renomear: bool = False) -> bool:
    """Grava o nick LIDO DA MEMÓRIA -- a menos que seja OUTRO personagem.

    Divergente do salvo: não grava, não renomeia a janela, marca a sessão
    (o `_operate` a mantém online e parada) e avisa com ERRO. Sem nick salvo
    grava como sempre. Devolve se aceitou. Achado C4 (27/09/2026); o porquê
    em docs/INVARIANTES.md, "Login e relogin".
    """
    esperado = (sup.account.last_char_name or "").strip()
    lido = (nome or "").strip()
    if esperado and lido and lido.casefold() != esperado.casefold():
        sup._personagem_errado = lido
        sup._status(
            "ERRO: o login entrou como '%s', mas esta conta é de '%s'. NÃO gravei nick nem base e a conta fica online PARADA. Confira a posição do personagem (Left/Center/Right) na edição da conta; se a troca foi de propósito, atualize o nick salvo e reinicie.",
            lido, esperado, erro=True)
        return False
    if renomear:
        sup._batizar_janela(lido)
    sup._gravar_personagem(lido)
    return True


def motivo_da_parada(sup) -> str | None:
    """Por que esta conta está online e PARADA, ou `None` se não está."""
    if sup._freio_da_morte and getattr(sup, "_motivo_do_freio", None):
        return sup._motivo_do_freio       # ex.: longe do spot fixo no arranque
    if sup._freio_da_morte:
        return ("o freio das mortes foi puxado -- chegou ao limite de mortes "
                "seguidas da aba APP, ou o reviver não pegou (o log diz qual). "
                "Pare e Inicie de novo para retomar.")
    da_cave = getattr(getattr(sup, "_ctx_atual", None), "motivo_da_parada", None)
    # Só com a função ainda desligada: religar é o comando para rodar, e o `run` apaga o aviso.
    # A emprestada do APP não para: volta ao líder do APP e aceita o convite (05/12/2026).
    if da_cave and not sup.config.funcao_ativa_da_conta(sup.account) and sup._lider_do_time() is None:
        return da_cave                    # BC/HH fora da rota, sem item que a traga
    if sup._personagem_errado is not None:
        return (f"logada como '{sup._personagem_errado}', que não é o "
                "personagem desta conta.")
    return None


def a_queda_esta_confirmada(sup) -> bool:
    """Há queda DE VERDADE? Só ela autoriza fechar o jogo (A2, 27/09/2026).

    Queda anotada pelo watchdog/vigia (`_registrar_queda`), ou processo,
    janela ou a caixa de conexão na avaliação de saúde de agora. Leitura
    ruim com o cliente vivo não é queda; "não sei" não mata. O porquê:
    docs/INVARIANTES.md, "Login e relogin".
    """
    if sup._queda_confirmada or not sup.pid or not sup.hwnd:
        return True
    try:
        motivo, _quadro = avaliar_saude(
            sup.pid, sup.hwnd, bool(win32gui.IsWindow(sup.hwnd)),
            TemplateLibrary(Path("data") / "templates"))
    except Exception:
        return False
    return motivo is not DcReason.NONE
