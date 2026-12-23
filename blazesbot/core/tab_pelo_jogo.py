"""TAB PELO JOGO: o "próximo alvo" disparado como o próprio jogo dispara.

O ClientGate chama `TargetNearestEnemy {'i', 1}` pelo gestor de eventos de
ação (`client_gate_commands.target_nearest`), o mesmo evento que a tecla TAB
dispara. Não depende de foco, do cursor lógico (o TAB mudo de 08/11/2026) nem
de a tecla estar no atalho do jogo. Origem: WBOT v2.100, `docs/PONTEIROS.md` §3.5.

MEDIDO AO VIVO (05/12/2026, conta09): 15 chamadas seguidas trocaram o alvo
todas as vezes, em ciclo por 6 mobs vivos, igual à tecla. 800 chamadas não
mexeram na memória do cliente além do ruído do controle parado.

RESERVA: gate ausente, recusado ou com erro -> a tecla sai como sempre.

O APP PASSA `usar_o_jogo`: o detector de teclado mudo dele usa "o TAB trocou
o alvo" como testemunha de que a entrada vive, e o TAB pelo jogo troca o alvo
mesmo com o teclado surdo. Quando a bolsa ou a macro acusam
(`TecladoMudo.suspeita`), o TAB volta a sair pela TECLA e depõe como antes.
Custo aceito (revisão de 05/12/2026): o relógio do incidente só arma no 1º
TAB por tecla DEPOIS da acusação, cerca de uma volta mais tarde que antes.
O `Input` do login fica sem isto: lá o TAB troca de campo.

DEPENDÊNCIA CRUZADA: BC, HH, PCP e Hollow (pelo `BotContext.press`) e o APP
(pelo `input` do executor). Mexer aqui mexe no TAB de todos.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable

from .client_gate import get_gate

# Interruptor: False = todo TAB volta a ser tecla.
TAB_PELO_JOGO = True
# Interruptor: False = o APP volta a alinhar no alvo do líder só por TAB.
MIRAR_PELO_JOGO = True
# Interruptor: False = o nome do alvo volta a vir só da memória.
NOME_DO_ALVO_PELO_JOGO = True

_ALVO_PELO_JOGO = ("(function() local id, n = uiUserGetTargetInfo() "
                  'return tostring(id) .. "|" .. tostring(n) end)()')
# Perguntas sem resposta por alvo antes de ficar só com a memória.
TENTATIVAS_DO_NOME = 3
_nomes: dict[tuple[int, int], str | int] = {}   # nome, ou nº de falhas
_responderam: set[int] = set()

_logger = logging.getLogger("blazes.tab_pelo_jogo")   # fora de "blazes." o log some


class _SemBotContext:
    """O freio mínimo do `espera.ate` para quem não tem `BotContext` (o APP).

    São três chamadas ao gate, cada uma com teto de 2,5 s: com o cliente
    travado, o Parar espera até ~7 s. O executor confere a parada antes de
    cada TAB.
    """

    def raise_if_stopped(self) -> None:
        return None

    def tick(self, segundos: float) -> None:
        time.sleep(segundos)


def ligar(entrada, pid: Callable[[], int | None], tecla_do_alvo: Callable[[], str],
          ctx=None, usar_o_jogo: Callable[[], bool] = lambda: True) -> None:
    """Faz `entrada.key(<tecla de próximo alvo>)` virar o TAB do jogo.

    Embrulha o `key` DESTA instância (o `inputs.py` está no teto de tamanho):
    as outras teclas, o TAB com `usar_o_jogo()` falso e o TAB que o jogo
    recusa vão pelo `key` original. O pid e a tecla são lidos a cada TAB:
    mudam no relogin e na tela.
    """
    freio = ctx if ctx is not None else _SemBotContext()
    tecla_original = entrada.key
    avisou = False

    def key(name: str, hold: float = 0.05) -> bool:
        nonlocal avisou
        tecla = (tecla_do_alvo() or "").strip().upper()
        if (not TAB_PELO_JOGO or not tecla or (name or "").strip().upper() != tecla
                or not usar_o_jogo()):
            return tecla_original(name, hold=hold)
        atual = pid()
        gate, erro = get_gate(atual) if atual else (None, "no pid")
        ok, erro = gate.target_nearest(ctx=freio) if gate is not None else (False, erro)
        if not ok:
            if not avisou:
                avisou = True   # um aviso por conta: sem isso, um por TAB
                _logger.warning("[pid %s] TAB pelo jogo indisponível (%s); vai a tecla.",
                                atual, erro)
            return tecla_original(name, hold=hold)
        if entrada.ao_apertar is not None:   # quem conta teclas conta este também
            entrada.ao_apertar(name)
        return True

    entrada.key = key
    entrada.mirar_por_id = lambda alvo: mirar(pid(), alvo, ctx)   # o mesmo_alvo do APP


def mirar(pid: int | None, alvo_id: int, ctx=None) -> bool:
    """Mira o objeto `alvo_id` pelo jogo (`uiUserSetTarget`, técnica do WBOT).

    MEDIDO AO VIVO (07/12/2026, conta09): de B para A e de volta para B, o
    `TARGET_ID` da memória e o `uiUserGetTargetInfo` trocaram para o id pedido.
    True = o pedido saiu sem erro do Lua; quem confere a mira é o `TARGET_ID`.
    Só id de MOB (o do líder no `mesmo_alvo` do APP): mirar aliado no modo de
    luta faria a macro bater nele.
    """
    if not MIRAR_PELO_JOGO or not pid or not alvo_id:
        return False
    gate, _erro = get_gate(pid)
    if gate is None:
        return False
    ok, _erro = gate.run_lua(f"uiUserSetTarget({int(alvo_id)})",
                             ctx=ctx if ctx is not None else _SemBotContext())
    return ok


def nome_do_alvo(pid: int | None, alvo_id: int,
                 reserva: str | None = None) -> str | None:
    """O nome do alvo dito pelo JOGO; sem resposta, `reserva` (a memória).

    DEPENDÊNCIA CRUZADA: sai por `Memory.alvo_atual`, ou seja, por todo lugar
    que lê o alvo, em todos os ecossistemas.

    JOGO NA FRENTE (usuário, 13/12/2026: o mais confiável primeiro). Naquele dia
    o Purple veio sem nome pela memória. Comparadas ao vivo, 257 leituras em
    11 clientes iguais. Custa ~36 ms: uma vez por alvo.
    """
    if not NOME_DO_ALVO_PELO_JOGO or not pid or not alvo_id:
        return reserva
    guardado = _nomes.get((pid, alvo_id), 0)
    if isinstance(guardado, str):
        return guardado
    if guardado >= TENTATIVAS_DO_NOME:
        return reserva
    gate, _erro = get_gate(pid)
    if gate is None:
        return reserva
    valor, _erro = gate.lua_value(_ALVO_PELO_JOGO, ctx=_SemBotContext())
    lido, _, nome = (valor or "").partition("|")
    nome = nome.strip()   # a memória já apara; os dois têm de casar
    if len(_nomes) > 512:
        _nomes.clear()
    if lido != str(alvo_id) or nome in ("", "nil"):
        _nomes[pid, alvo_id] = guardado + 1
        return reserva
    _nomes[pid, alvo_id] = nome
    if pid not in _responderam:   # sem isto o silêncio não prova que o jogo é lido
        _responderam.add(pid)
        _logger.info("[pid %s] Nome do alvo vindo do jogo: %r.", pid, nome)
    if nome != reserva:   # a prova, no log, de quando as fontes discordam
        _logger.info("[pid %s] Alvo #%s: o jogo diz %r, a memória %r.",
                     pid, alvo_id, nome, reserva)
    return nome
