"""O TIME SOZINHO: quem fica no spot sem companhia não fica lá para morrer.

Pedido do usuário em 26/11/2026, depois de ver a `conta08` ficar sozinha
num spot (as outras quatro tinham caído) e morrer: *"é mais seguro que todos
fiquem offline do que estar em um spot onde um único personagem não consegue
ficar"*. Decidido no grilling do mesmo dia; o porquê em
`docs/decisoes/time-do-app.md`, seção "O time sozinho".

=========================================================================
AS TRÊS REGRAS (todas pela opção do LÍDER, que vale para o time)
=========================================================================

1. **SÓ REVIDA COM POUCA GENTE.** Com menos de `minimo_para_atacar` contas do
   time juntas no spot (a Fada conta), ninguém procura mob: fica parado e só
   luta quando é atacado ou quando um companheiro está em batalha -- aí todo
   mundo entra, para matar logo o que está batendo. É a `SincroniaDoTime` que
   segura a volta (`so_revidar`); o executor não sabe disto.
2. **DERRUBA QUEM FICA SOZINHO** (`derrubar_sozinho`, ou SEMPRE para a Fada):
   sozinho há `TETO_SOZINHO_SEGUNDOS`, ou sozinho com a vida abaixo
   de `VIDA_PARA_DERRUBAR_PCT` -- na hora. Para a Fada, "sozinha" = nenhum
   outro do time online, a qualquer distância (06/12/2026). O fechamento é o da queda
   confirmada: o processo daquela conta, pelo PID (`_encerrar_caido`), porque
   fechar "normal" o jogo não deixa com o personagem em perigo.
3. **SEM LOOP E SEM TRAVA.** Quem cai reloga na hora, como toda queda: a fila
   do servidor já junta quem caiu junto. O que segura é só a escada de espera
   DESTA conta (`ESCADA_DO_RELOGIN`) quando ela cai sozinha de novo e de novo;
   ela zera assim que a conta fica acompanhada. Nada espera por outra conta.

QUEM LOGOU SOZINHO não é derrubado pelo relógio: os 240 s só armam depois que
a conta já esteve acompanhada nesta sessão. A vida baixa vale sempre.

"NÃO SEI" NÃO DERRUBA: sem a própria posição ou a vida, nada acontece.
"""
from __future__ import annotations

import threading
import time
from typing import Any

from ..core import presenca_do_time
from . import emprestimo, sentinela
from .context import Disconnected

# Números DITADOS PELO USUÁRIO no grilling de 26/11/2026, não medidos.
TETO_SOZINHO_SEGUNDOS = 240.0
VIDA_PARA_DERRUBAR_PCT = 20.0
# "Junto" é até o dobro da lonjura do líder (Q27): quem está longe não ajuda.
FATOR_DA_COMPANHIA = 2
# A Fada sozinha é derrubada mesmo sem a opção do líder (pedido do usuário).
DERRUBAR_A_FADA_SOZINHA = True
# Espera ANTES de relogar, pela queda "sozinho" seguida desta conta: a 1ª
# reloga na hora; as seguintes, sem ter ficado acompanhada no meio, esperam
# mais. Decisão da sessão (o usuário vetou trava entre contas, não a escada).
ESCADA_DO_RELOGIN = (0.0, 300.0, 900.0, 1800.0)
# No reativo, quanto o companheiro fica em batalha antes de os outros ajudarem:
# o atacado já começou a bater, e o mob dele perdeu vida (usuário, 29/11/2026).
# Decisão de projeto, não medida: a 1ª linha da macro leva 1,4 s (log do dia).
PRAZO_PARA_AJUDAR = 2.0

_LOCK = threading.Lock()
_SEGUIDAS: dict[str, int] = {}
# Quem acabou de ser derrubado por "sozinho" e ainda não pediu a espera. Sem
# isto a escada valia para QUALQUER queda seguinte (revisão de 26/11/2026).
_PENDENTES: set[str] = set()


def espera_antes_de_relogar(login: str) -> float:
    """Quanto esta conta espera antes de relogar -- só logo após cair sozinha."""
    chave = (login or "").strip().lower()
    with _LOCK:
        if chave not in _PENDENTES:
            return 0.0
        _PENDENTES.discard(chave)
        n = _SEGUIDAS.get(chave, 0)
    return ESCADA_DO_RELOGIN[min(n, len(ESCADA_DO_RELOGIN)) - 1] if n else 0.0


def _no_time(tamanho: int | None) -> bool | None:
    return None if tamanho is None else tamanho > 1


def _seguro(funcao):
    try:
        return funcao()
    except Exception:
        return None


class VigiaDoSozinho:
    """Uma por sessão de APP ou de Fada. `pulsar()` vai na cadência da espera."""

    def __init__(self, sup: Any, memoria: Any, *, fada: bool, log: Any) -> None:
        self._sup = sup
        self._mem = memoria
        self._fada = fada
        self.log = log
        self.login = (sup.account.login or "").strip().lower()
        self._acompanhado = False
        self._sozinho_desde: float | None = None
        self._quieto = False
        self._reativo = False
        self._brigando_desde: float | None = None
        self._derrubado: str | None = None

    def _app(self):
        return self._sup._dono_da_macro().settings.app

    def _membros(self) -> list[str]:
        return [str(x).strip().lower() for x in self._sup._membros_do_time() if x]

    def _companhia(self) -> list[dict] | None:
        raio = FATOR_DA_COMPANHIA * self._app().raio_do_perimetro
        return presenca_do_time.companheiros(self.login, self._membros(), raio)

    def pulsar(self) -> None:
        """Bate a presença e, se for o caso, derruba esta conta (levanta)."""
        if self._derrubado is not None:
            # JÁ DECIDIDO: um `except Exception` no caminho engoliu a queda.
            # Levanta de novo, sem contar outra queda na escada.
            raise Disconnected(self._derrubado)
        if self._mem is None:
            return
        self._bater()
        motivo = self._avaliar()
        if motivo is not None:
            self._derrubar(motivo)

    def _bater(self) -> None:
        presenca_do_time.bater(
            self.login,
            pos=_seguro(self._mem.position),
            vida_pct=_seguro(self._mem.vida_pct),
            em_batalha=_seguro(self._mem.in_battle),
            no_time=_no_time(_seguro(self._mem.tamanho_do_time)),
            alvo_id=_seguro(self._mem.id_do_alvo),
            nicks=_seguro(self._mem.time_do_jogo))

    def reativo(self) -> bool:
        """O time está no modo "só revida" (pouca gente ou sem a Fada no spot)?"""
        return self._reativo

    def alvos_do_time(self) -> set[int]:
        """Os mobs dos companheiros em batalha, pela batida (`alvo_id`)."""
        return {c["alvo_id"] for c in (self._companhia() or [])
                if c.get("em_batalha") and c.get("alvo_id")}

    def so_revidar(self) -> bool:
        """Há menos gente junta do que o líder pede para atacar? (regra 1)"""
        # A 1ª VOLTA vem antes do 1º pulso: sem a própria batida a resposta era
        # "não sei" e a conta atacava uma volta (medido ao vivo, 26/11/2026).
        if self._mem is not None and presenca_do_time.ler(self.login) is None:
            self._bater()
        minimo = self._app().minimo_para_atacar
        # SEM FADA NO SPOT (29/11/2026, `bot/emprestimo.py`): com a opção do
        # líder, o time só revida -- emprestada, caída ou fora do time, sem cura atacar mata.
        sem_fada = emprestimo.sem_fada_no_spot(self._sup.config, self._sup._dono_da_macro())
        comp = (self._companhia() if (minimo > 1 or sem_fada) and len(self._membros()) > 1
                else None)
        brigando = comp is not None and any(c["em_batalha"] for c in comp)
        self._reativo = sem_fada or (comp is not None and 1 + len(comp) < minimo)
        # A AJUDA ESPERA (usuário, 29/11/2026): o atacado começa a bater antes,
        # e quem ajuda procura o mob dele (`sincronia.alvo_serve_no_reativo`).
        agora = time.monotonic()
        if not brigando:
            self._brigando_desde = None
        elif self._brigando_desde is None:
            self._brigando_desde = agora
        ajudar = brigando and agora - self._brigando_desde >= PRAZO_PARA_AJUDAR
        quieto = self._reativo and not ajudar
        if quieto != self._quieto:
            self._quieto = quieto
            self.log.info(
                "Time: %s -- %s", "sem a Fada no spot" if sem_fada
                else f"{1 + len(comp or [])} de {minimo} juntos",
                "fico parado e só revido." if quieto else "volto a atacar.")
        return quieto

    def _avaliar(self) -> str | None:
        if len(self._membros()) <= 1:
            return None
        # A FADA SÓ SAI SE NINGUÉM DO TIME ESTÁ ONLINE (usuário, 06/12/2026): com
        # um companheiro rodando, longe ou com batida atrasada, morrer é aceito.
        # Pela distância ela fechou com os 4 do time batendo (log, 14:18:28).
        comp = (presenca_do_time.online(self.login, self._membros()) if self._fada
                else self._companhia())
        if comp is None:
            return None
        if comp:
            self._acompanhado = True
            self._sozinho_desde = None
            with _LOCK:
                _SEGUIDAS.pop(self.login, None)
            return None
        if not ((self._fada and DERRUBAR_A_FADA_SOZINHA)
                or self._app().derrubar_sozinho):
            return None
        vida = _seguro(self._mem.vida_pct)
        if vida is not None and 0 < vida < VIDA_PARA_DERRUBAR_PCT:
            return f"sozinho no spot com {vida:.0f}% de vida"
        if not self._acompanhado:
            return None
        agora = time.monotonic()
        if self._sozinho_desde is None:
            self._sozinho_desde = agora
            self.log.warning(
                "Time: fiquei SOZINHO no spot. Se ninguém voltar em %.0fs, "
                "eu saio do jogo.", TETO_SOZINHO_SEGUNDOS)
        if agora - self._sozinho_desde >= TETO_SOZINHO_SEGUNDOS:
            return f"sozinho no spot há {TETO_SOZINHO_SEGUNDOS:.0f}s"
        return None

    def _derrubar(self, motivo: str) -> None:
        """Vira QUEDA CONFIRMADA: Histórico + `_encerrar_caido` (só este PID)."""
        self._derrubado = motivo
        with _LOCK:
            _SEGUIDAS[self.login] = _SEGUIDAS.get(self.login, 0) + 1
            _PENDENTES.add(self.login)
        self.log.warning("Time: %s -- saio do jogo antes de morrer.", motivo)
        presenca_do_time.sair(self.login)
        ctx = getattr(self._sup, "_ctx_atual", None)
        if ctx is not None:
            ctx.ultima_queda = ("sozinho", sentinela.foto_para_o_historico(ctx.hwnd))
        raise Disconnected(motivo)
