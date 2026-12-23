"""A VIGIA DO PCP: os abortos por tempo, por morte e por travamento.

=========================================================================
O QUE ELA É (a vigia de 1 s do Raaski, `Bot_WatchThread`, `FUN_00457A85`)
=========================================================================

O Raaski roda uma thread que, a cada segundo, confere três coisas e, se alguma
estourar, ABORTA a run (`AbortPcpRun`); o topo da rotina seguinte recupera
(`RecoverPcp`). Aqui as três regras são as mesmas, traduzidas:

  * TETO DE ESTÁGIO -- o estágio passou do teto (`mapa_pcp.TETOS_DE_ESTAGIO`; a
    fase de limpeza vale `segundos + FOLGA_DA_FASE`): `stage [coral] over 600s`.
  * MORTO HÁ MUITO -- `hp == 0` por `SEGUNDOS_MORTO_DENTRO` (90 s) dentro da cave
    ou `SEGUNDOS_MORTO_FORA` (20 s) fora dela: `dead for 91s`.
  * TRAVADO -- `TIMEOUT_TRAVADO` (120 s) sem sair do lugar, FORA de batalha e
    dentro da cave, em estágio que não seja entrada/saída: `stuck for 120s`.

O que NÃO é dela: a queda (`disconnect`) é do `watchdog`/relogin -- login e
relogin são a fundação, e todo ecossistema usa a mesma definição de queda. E a
equipe ("team", "leader gone") é do `Sincronia.vigiar`.

=========================================================================
POR QUE NÃO É UMA THREAD
=========================================================================

Uma thread não consegue interromper a thread da rotina sem mexer no
`ctx.tick` de todo o bot. Então a vigia é COOPERATIVA: a rotina a pergunta a cada
`_guard()` -- a cada volta, e a cada segundo dentro das lutas (`a_cada_passo`) --,
e ela responde no máximo uma vez por `SEGUNDOS_ENTRE_VIGIAS`. O teto disso: um
trecho que não chame `_guard` (navegação longa) só é visto na volta seguinte; os
trechos longos do PCP (fases, servos, bosses, entrada, saída) o chamam.

Nenhuma leitura é dela: tudo chega por argumento, e "não sei" (`None`) NUNCA
conta -- cego não declara morte nem travamento. O estado (desde quando está
morto, onde parou) é só o que a regra precisa, e `zerar()` o apaga.
"""
from __future__ import annotations

import re

from ...core.zones import distancia_linear
from . import mapa_pcp

# Para o Histórico/Estatísticas: o motivo do aborto vira uma categoria estável
# (sem os números do texto), ex.: "estagio:coral", "morto", "parado", "equipe".
_ESTAGIO = re.compile(r"stage \[(\w[\w-]*)\] over")


class AbortoDaRun(Exception):
    """A vigia abortou a run. `RotinaDeCave.ABORTOS_DE_ESTADO` a trata como falha
    de estágio (RECUPERAR), sem traceback."""

    def __init__(self, motivo: str) -> None:
        super().__init__(f"aborto da vigia: {motivo}")
        self.motivo = motivo


def categoria_da_falha(mensagem: str) -> str:
    """O motivo de uma falha/aborto como categoria estável (sem números)."""
    achou = _ESTAGIO.search(mensagem)
    if achou:
        return f"estagio:{achou.group(1)}"
    for pedaco, categoria in (("dead for", "morto"), ("stuck for", "parado"),
                              ("aborto da equipe", "equipe"), ("morri", "morte")):
        if pedaco in mensagem:
            return categoria
    return "falha"


class VigiaDoPCP:
    """As três regras, sem leitura nenhuma: quem chama passa o que viu."""

    def __init__(self) -> None:
        self._proxima = 0.0
        self.zerar()

    def zerar(self) -> None:
        """Esquece desde quando está morto e onde parou (novo estágio/recuperação)."""
        self._morto_desde: float | None = None
        self._ancora: tuple[int, int] | None = None
        self._parado_desde: float | None = None

    def avaliar(self, agora: float, *, hp, pos, em_batalha,
                estagio: tuple[str, float, float] | None = None,
                vale_travado: bool = False) -> str | None:
        """O motivo para abortar a run, ou `None`. No máximo uma vez por segundo.

        `estagio` = `(chave, teto, inicio)`; `vale_travado` = o estado em que a
        regra de travamento se aplica (e a conta não está numa espera de equipe).
        """
        if agora < self._proxima:
            return None
        self._proxima = agora + mapa_pcp.SEGUNDOS_ENTRE_VIGIAS
        motivo = (self._estourou(agora, estagio) or self._morto(agora, hp, pos)
                  or self._travado(agora, hp, pos, em_batalha, vale_travado))
        if motivo:
            self.zerar()
        return motivo

    @staticmethod
    def _estourou(agora: float, estagio) -> str | None:
        if estagio is None:
            return None
        chave, teto, inicio = estagio
        if agora - inicio >= teto:
            return f"stage [{chave}] over {teto:.0f}s"
        return None

    def _morto(self, agora: float, hp, pos) -> str | None:
        if hp is None:
            return None                       # cego não declara morte
        if hp > 0:
            self._morto_desde = None
            return None
        if self._morto_desde is None:
            self._morto_desde = agora
        limite = (mapa_pcp.SEGUNDOS_MORTO_FORA if mapa_pcp.posicao_esta_fora_do_pcp(pos)
                  else mapa_pcp.SEGUNDOS_MORTO_DENTRO)
        morto_ha = agora - self._morto_desde
        return f"dead for {morto_ha:.0f}s" if morto_ha >= limite else None

    def _travado(self, agora: float, hp, pos, em_batalha, vale: bool) -> str | None:
        morto = hp is not None and hp <= 0
        if (not vale or morto or em_batalha is not False or pos is None
                or not mapa_pcp.dentro_do_pcp(pos)):
            self._ancora = self._parado_desde = None
            return None
        if (self._ancora is None
                or distancia_linear(pos, self._ancora) >= mapa_pcp.DESLOCAMENTO_QUE_DESTRAVA):
            self._ancora, self._parado_desde = pos, agora
            return None
        if agora - self._parado_desde >= mapa_pcp.TIMEOUT_TRAVADO:
            return f"stuck for {mapa_pcp.TIMEOUT_TRAVADO:.0f}s"
        return None


__all__ = ["AbortoDaRun", "VigiaDoPCP", "categoria_da_falha"]
