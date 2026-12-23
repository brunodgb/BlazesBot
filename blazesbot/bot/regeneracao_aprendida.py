"""A REGENERAÇÃO APRENDIDA do APP: com quanta vida sair depois de reviver.

Pedido do usuário (15/11/2026): o APP não pode ficar 30-40 s parado, e deve
aprender com as próprias escolhas. Escolha dele entre as oferecidas: "aprender
por conta".

O QUE FOI MEDIDO (logs de 13 a 15/11/2026): depois de reviver, toda conta APP
ficava 60 s sentada (`morte.TETO_DA_REGENERACAO`) esperando a vida chegar ao
"parar a cura" da líder (90%), e em 13 de 13 mortes bateu no teto: a vida não
chegava lá. Ela voltava ao spot com ~43%. Mesmo assim, das 11 voltas, 5 morreram
até 145 s depois de chegar (8, 12, 40, 70, 80 e 145 s) e as outras viveram de
517 s a 48 min.

O QUE SE APRENDE, por conta: o ALVO de vida para sair da regeneração. Ele só
entra no lugar dos 90% da líder, nunca acima deles, e o teto de 60 s continua.
"Nunca pior que hoje" (advisor, 15/11/2026):

  * a 1ª morte roda como hoje e anota a vida na SAÍDA (o que 60 s deram);
  * sobreviveu `SOBREVIDA_QUE_PROVA` depois de voltar: o alvo vira a vida da
    última saída menos `DESCONTO_DO_ALVO` (sai mais cedo da próxima vez);
  * morreu antes disso: o alvo volta a ser o de hoje (90%, teto de 60 s);
  * reinício do bot no meio: sem a hora da volta, nada muda.

Toda morte deixa no log a vida na saída, a vida e o combate na chegada, quanto
sobreviveu e o alvo antes e depois -- para julgar depois se a vida era a causa
(5 das 11 mortes precoces aconteceram mesmo com os 60 s inteiros).

DEPENDÊNCIA: só `bot/morte.montar_para_o_app` usa isto, pelos callbacks que o
`CicloDaMorte` já tinha (`parar_pct`, `voltar_ao_ponto`, `anotar_no_historico`).
Nunca levanta: aprender não pode derrubar a volta.
"""
from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path

from . import barras_do_time

# INTERRUPTOR: False = o alvo é sempre o "parar a cura" da líder, como antes.
APRENDER_A_REGENERACAO = True

# O TETO DA REGENERAÇÃO DO APP (usuário, 16/11/2026): "pelo menos deixa ele
# sentado para ser mais rápido, não vejo problema em se curar, mas deixa no
# máximo 30 segundos e 100% do tempo sentado". Era o `morte.TETO_DA_REGENERACAO`
# (60 s), que continua valendo para o PCP.
TETO_DA_REGENERACAO_DO_APP = 30.0

ARQUIVO = Path("data") / "regeneracao_aprendida.json"
# Sobrevida que prova que a vida da saída bastou. Do vão medido entre as mortes
# precoces (até 145 s) e as sobrevidas (de 517 s): n=11, evidência fraca.
SOBREVIDA_QUE_PROVA = 300.0
# Pontos de vida a menos por volta sobrevivida, e o piso. NÃO MEDIDOS: a morte
# precoce devolve o comportamento de hoje, então errar aqui custa uma morte.
DESCONTO_DO_ALVO = 10.0
PISO_DO_ALVO = 20.0

_TRAVA = threading.Lock()
# login -> instante (monotonic) da última volta ao spot; da memória do processo
# de propósito: depois de reiniciar o bot, a sobrevida é desconhecida.
_VOLTOU_EM: dict[str, float] = {}


def _ler() -> dict:
    try:
        dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(dados: dict) -> None:
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    temporario = ARQUIVO.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    os.replace(temporario, ARQUIVO)


def _pct(valor) -> str:
    return "?" if valor is None else f"{valor:.0f}%"


def ligar_ao_ciclo(sup, vida_pct, em_batalha, voltar_ao_ponto, anotar):
    """(parar_pct, voltar_ao_ponto, anotar_no_historico, teto) do ciclo da morte do APP.

    Mora aqui, e não em `morte.montar_para_o_app`, pela catraca de tamanho.
    O teto do alvo é o "parar a cura" da LÍDER, como as duas barras da cura:
    é o que faz o time inteiro se comportar igual.
    """
    regen = Regeneracao(
        sup.account.login, sup.log,
        lambda: float(sup._dono_da_macro().settings.app.cura_parar_pct),
        vida_pct, em_batalha)

    def voltar() -> bool:
        regen.ao_sair()
        voltou = voltar_ao_ponto()
        if voltou:
            regen.ao_chegar()
        return voltou

    def anotar_e_aprender(pos, briga, vizinhos) -> None:
        regen.ao_morrer()
        barras_do_time.morreu(sup)        # as barras aprendidas voltam às cadastradas
        anotar(pos, briga, vizinhos)

    return regen.alvo, voltar, anotar_e_aprender, TETO_DA_REGENERACAO_DO_APP


class Regeneracao:
    """O aprendizado de UMA conta. Os callbacks são os do ciclo da morte."""

    def __init__(self, login: str, log, parar_pct: Callable[[], float],
                 vida_pct: Callable[[], float | None],
                 em_batalha: Callable[[], bool | None]) -> None:
        self.login = login
        self.log = log
        self._parar_pct = parar_pct
        self._vida_pct = vida_pct
        self._em_batalha = em_batalha
        self._vida_na_saida: float | None = None

    def _ler_vida(self) -> float | None:
        try:
            return self._vida_pct()
        except Exception:
            return None

    def _aprendido(self) -> float | None:
        with _TRAVA:
            alvo = _ler().get(self.login)
        return alvo if isinstance(alvo, (int, float)) else None

    def alvo(self) -> float:
        """O `parar_pct` do ciclo: o aprendido, nunca acima do da líder."""
        teto = float(self._parar_pct())
        aprendido = self._aprendido() if APRENDER_A_REGENERACAO else None
        return teto if aprendido is None else min(aprendido, teto)

    def ao_sair(self) -> None:
        """Começo da volta ao spot: a vida que a regeneração deixou. Uma vez por morte."""
        if self._vida_na_saida is not None:
            return
        self._vida_na_saida = self._ler_vida()
        self.log.info("Regeneração: saio com %s de vida (alvo %s).",
                      _pct(self._vida_na_saida), _pct(self.alvo()))

    def ao_chegar(self) -> None:
        """Volta ao spot concluída: começa a contar a sobrevida."""
        _VOLTOU_EM[self.login] = time.monotonic()
        try:
            batalha = self._em_batalha()
        except Exception:
            batalha = None
        self.log.info("Regeneração: cheguei ao spot com %s de vida (em batalha=%s).",
                      _pct(self._ler_vida()), batalha)

    def ao_morrer(self) -> None:
        """Nova morte: julga a vida da última saída pela sobrevida. Nunca levanta."""
        try:
            self._julgar()
        except Exception as exc:
            self.log.warning("Regeneração: não consegui aprender (%s).", exc)
        finally:
            self._vida_na_saida = None

    def _julgar(self) -> None:
        voltou_em = _VOLTOU_EM.pop(self.login, None)
        if not APRENDER_A_REGENERACAO or voltou_em is None:
            return
        sobrevida = time.monotonic() - voltou_em
        with _TRAVA:
            dados = _ler()
            antes = dados.get(self.login)
            if sobrevida < SOBREVIDA_QUE_PROVA:
                depois = None                       # volta ao de hoje
            elif self._vida_na_saida is None:
                return
            else:
                depois = max(PISO_DO_ALVO, self._vida_na_saida - DESCONTO_DO_ALVO)
            if depois is None:
                dados.pop(self.login, None)
            else:
                dados[self.login] = round(depois, 1)
            _gravar(dados)
        self.log.info("Regeneração aprendida: vivi %.0f s depois de voltar (saí com "
                      "%s); alvo %s -> %s.", sobrevida, _pct(self._vida_na_saida),
                      _pct(antes), _pct(depois) if depois is not None else "o da líder")
