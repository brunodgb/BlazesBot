"""A IDENTIDADE DO BOSS NA MIRA da Bewitcher Cave: memória primeiro, retrato de reserva.

Separado de `bc/combat.py` em 27/10/2026 (o arquivo encostou no teto de 800
linhas da catraca) por RESPONSABILIDADE: aqui mora só "a mira é o Blaze Skull
Marshal?" e a regra da virada que sai dela (um SEGUNDO id de boss = fase 2).
Quem usa: `CombateBC` (herda este mixin) -- a vigia da virada e a mira antes da
luta (`MiraPorNome._mirar_em` chama o gancho `_mira_confirmada_pela_tela`).
Depende do motor (`self.ctx`, `_na_segunda_fase_do_boss`, `_marcar_fase`), e
por isso fica na BC e não no `core/`; a pergunta de TELA, que é sobre o jogo,
subiu para `core/vision.retrato_na_mira`.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from ...core import espera, vision
from ...core.vision import capture_window

if TYPE_CHECKING:
    from ..context import BotContext
    from .combat import _Virada

NOME_DO_BOSS = "Blaze Skull Marshal"

# ===========================================================================
# O RETRATO DO BOSS, A CADA TAB -- pedido do usuário, 27/10/2026
# ===========================================================================
#
# O DEFEITO (conta01, 26/10 23:52 e 27/10 00:16): `id_do_alvo()` girava por 6
# ids válidos a cada TAB e `alvo_atual()` devolvia None para TODOS, boss
# inclusive -- a guarda leu "mira em nada", deu 950 TAB sem um golpe e o boss
# ficou de HP cheio. O mesmo id foi lido 'Blaze Skull Marshal' depois. A causa
# na memória não está fechada (`core/diagnostico_do_alvo` passou a dizer o
# ramo na linha da guarda); a tela é a reserva que faltava.
#
# Como o RaaskiBot: depois do TAB, o retrato do quadro do alvo diz se é ele.
# Medido ao vivo na cegueira de 27/10: 1,000 no boss (as duas fases têm o mesmo
# retrato), 0,381 no Gun Witch. A MEMÓRIA continua mandando quando lê o nome; o
# retrato decide só com ela cega, e com ela lendo vira MEDIÇÃO (discordância
# no log). Duas leituras no MESMO id: logo depois do TAB o quadro pode ainda
# mostrar o alvo anterior.
CONFERIR_O_BOSS_PELO_RETRATO = True
RETRATO_DO_BOSS = "blaze_skull_marshal.png"
# TETO de "o id continua o mesmo?" entre as duas leituras: dois quadros a 60 fps,
# com folga. Sai antes se o id trocar (aí o retrato não vale).
ESPERA_ENTRE_LEITURAS_DO_RETRATO = 0.1
PASSO_DA_ESPERA_DO_RETRATO = 0.02
LINHAS_DE_RETRATO_POR_LUTA = 20
# Aviso, não saída: TAB seguidos da guarda sem o boss por nenhuma das fontes.
# Dois ciclos do covil (`TETO_PARA_MIRAR_NO_BOSS`: até 10 alvos).
TABS_DA_GUARDA_PARA_AVISAR = 20
# BOSS CEGO MORTO (Bob, 15/11/2026): com a memória sem struct do alvo, a fase 2
# a HP 0 nunca é lida, e a guarda ficava 30 min em F1+TAB sem golpe enquanto os
# Gun Witch seguravam a flag (5 de 7 runs presas em 3 dias). Fase 2 confirmada
# nesta luta + estes TAB sem o boss = ele morreu: pacote e saída, Gun Witch
# ignorados (usuário). False = só avisa, como antes.
BOSS_CEGO_MORTO_PELA_GUARDA = True


class IdentidadeDoBoss:
    """Mixin de `CombateBC`. Os `v` são a `_Virada` da luta (bc/combat.py)."""

    # O que este mixin usa da classe final (`CombateBC` e o motor).
    ctx: BotContext
    _na_segunda_fase_do_boss: bool
    _marcar_fase: Callable[[int], None]
    _boss_morreu: Callable[[_Virada, float, dict], None]
    _trocar_de_alvo: Callable[[], None]

    def _quem_esta_na_mira(self, v: _Virada,
                           alvo: dict | None) -> tuple[dict | None, bool]:
        """(alvo, é o boss?). Ver `CONFERIR_O_BOSS_PELO_RETRATO`.

        A memória decide quando lê o nome. Cega -- sem struct, ou struct sem
        nome --, vale um id já confirmado nesta luta, e depois o retrato.
        """
        nome = (alvo or {}).get("nome")
        try:
            alvo_id = (alvo or {}).get("id") or self.ctx.memory.id_do_alvo()
        except Exception:
            alvo_id = None
        if nome:
            eh_boss = NOME_DO_BOSS.lower() in nome.lower()
            self._medir_o_retrato(v, alvo_id, nome, eh_boss)
        elif alvo_id and alvo_id in v.ids_do_boss:
            eh_boss = True
        else:
            eh_boss = bool(alvo_id) and self._boss_no_retrato(alvo_id) is True
            if eh_boss:
                self.ctx.log.info(
                    "BOSS PELO RETRATO: a memória não lê o alvo #%s (%s); o "
                    "retrato do %s confirmou em duas leituras.", alvo_id,
                    "sem struct" if alvo is None else "struct sem nome",
                    NOME_DO_BOSS)
                alvo = {**(alvo or {}), "nome": NOME_DO_BOSS, "id": alvo_id}
        if eh_boss and alvo_id:
            self._anotar_o_boss(v, alvo_id)
        return alvo, eh_boss

    def _anotar_o_boss(self, v: _Virada, alvo_id: int) -> None:
        """Guarda o id do boss; um SEGUNDO id de boss é a fase 2 (a 1 morreu).

        É a ÚNICA regra da virada na luta do boss com a vigia ligada -- ver
        `_registrar_troca_de_fase`, que não conta mais troca de id crua.
        """
        v.ids_do_boss.add(alvo_id)
        if v.primeiro_id_do_boss is None:
            v.primeiro_id_do_boss = alvo_id
        elif (alvo_id != v.primeiro_id_do_boss
              and not self._na_segunda_fase_do_boss):
            self.ctx.log.info(
                "PRIMEIRA FASE MORTA: o %s voltou à mira com id novo (#%s -> "
                "#%s).", NOME_DO_BOSS, v.primeiro_id_do_boss, alvo_id)
            self._marcar_fase(2)

    def _ler_o_retrato(self) -> tuple[bool | None, float]:
        """(o retrato do boss está no quadro do alvo?, nota). `None` = não olhei."""
        try:
            quadro = capture_window(self.ctx.hwnd)
            if quadro is None or vision.frame_is_blank(quadro):
                return None, 0.0
            placar: list[float] = []
            casou = vision.retrato_na_mira(
                quadro, self.ctx.templates.load_color(RETRATO_DO_BOSS), placar)
        except Exception as exc:
            self.ctx.log.debug("Não deu para ler o retrato do alvo: %s", exc)
            return None, 0.0
        return casou, max(placar, default=0.0)

    def _boss_no_retrato(self, alvo_id: int) -> bool | None:
        """O retrato confirma o boss em DUAS leituras, com o mesmo id entre elas."""
        if not CONFERIR_O_BOSS_PELO_RETRATO:
            return None
        casou, _ = self._ler_o_retrato()
        if not casou:
            return casou
        if espera.ate(lambda: self.ctx.memory.id_do_alvo() != alvo_id,
                      ctx=self.ctx, teto=ESPERA_ENTRE_LEITURAS_DO_RETRATO,
                      passo=PASSO_DA_ESPERA_DO_RETRATO, o_que="retrato_do_boss"):
            return False
        return self._ler_o_retrato()[0]

    def _mira_confirmada_pela_tela(self, nome: str) -> bool:
        """O gancho de `MiraPorNome._mirar_em`: o retrato, só para o boss."""
        if nome != NOME_DO_BOSS:
            return False
        try:
            alvo_id = self.ctx.memory.id_do_alvo()
        except Exception:
            return False
        if not alvo_id or self._boss_no_retrato(alvo_id) is not True:
            return False
        self.ctx.log.info("BOSS PELO RETRATO (mira antes da luta): a memória "
                          "não dá o nome do alvo #%s; o retrato confirmou.",
                          alvo_id)
        return True

    def _medir_o_retrato(self, v: _Virada, alvo_id: int | None, nome: str,
                         eh_boss: bool) -> None:
        """Memória lendo: o retrato vira MEDIÇÃO, uma vez por TAB, e só a discordância vai ao log."""
        if (not CONFERIR_O_BOSS_PELO_RETRATO or not v.medir_o_retrato
                or v.linhas_do_retrato >= LINHAS_DE_RETRATO_POR_LUTA):
            return
        v.medir_o_retrato = False
        casou, nota = self._ler_o_retrato()
        if casou is None or casou == eh_boss:
            return
        v.linhas_do_retrato += 1
        self.ctx.log.info(
            "RETRATO/MEDIÇÃO discordância: memória=%r #%s, retrato=%s (nota "
            "%.3f)", nome, alvo_id, "boss" if casou else "outro", nota)

    def _tab_da_vigia(self, v: _Virada) -> None:
        """UM TAB da vigia, sem golpe até a próxima leitura -- e o aviso de cegueira."""
        v.tabs_sem_boss += 1
        if v.tabs_sem_boss >= TABS_DA_GUARDA_PARA_AVISAR and not v.cego_avisado:
            v.cego_avisado = True
            self.ctx.log.warning(
                "GUARDA DO BOSS CEGA: %s TAB seguidos sem o %s pela memória nem "
                "pelo retrato (interruptor CONFERIR_O_BOSS_PELO_RETRATO=%s). "
                "Sem golpe enquanto isso -- o personagem só cura.",
                v.tabs_sem_boss, NOME_DO_BOSS,
                CONFERIR_O_BOSS_PELO_RETRATO)
        if (BOSS_CEGO_MORTO_PELA_GUARDA and self._na_segunda_fase_do_boss
                and v.tabs_sem_boss >= TABS_DA_GUARDA_PARA_AVISAR):
            self.ctx.log.warning(
                "BOSS MORTO (cego): a fase 2 foi confirmada nesta luta e %s TAB "
                "seguidos não acharam mais o %s -- pacote e saída, ignorando quem "
                "ficou.", v.tabs_sem_boss, NOME_DO_BOSS)
            v.pode_bater = False
            self._boss_morreu(v, time.monotonic(), {})
            return
        self._trocar_de_alvo()
        v.medir_o_retrato = True
        v.pode_bater, v.proxima = False, 0.0

