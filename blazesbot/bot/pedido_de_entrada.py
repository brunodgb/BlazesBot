"""A disputa da porta de uma cave pela MEMÓRIA: uma cadência só, para todas.

POR QUE EXISTE (usuário, 13/11/2026): *"a cadência pode deixar padrão em todas
as caves, não precisa separar por cave -- se aumentar em 1, aumenta em todas"*.
BC, HH e PCP entravam do mesmo jeito (Interact no NPC + `RequestIntoEctype`),
cada uma com a sua cópia e o seu intervalo. Agora o gesto e os números moram
aqui, e as três rotinas leem daqui.

O GESTO: fala com o NPC UMA vez e depois manda só o pedido. Até 13/11/2026 cada
tentativa refazia o Interact (2 chamadas ao jogo) e relia a lista de entidades.
Medido no mesmo dia, HH, conta conta02, instância cheia:

    Interact + pedido a cada tentativa .............  7,7 pedidos/s
    um Interact, depois só o pedido (este módulo) .. 20,7 pedidos/s
    teto físico (sonda `entrar`, sem intervalo) .... 60,5 pedidos/s, 0 erro

O teto era UM pedido por quadro do cliente (~62 quadros/s): o stub do ClientGate
roda uma vez por quadro. Desde 11/12/2026 a `Rajada` manda N pedidos nessa
chamada (Lua, `uiPost`). O A/B de 14-15/12 mediu mais entradas por hora com
N=8 que com N=1; agora N=8 é fixo. Resultado: `docs/decisoes/hh.md`.

O QUE NÃO ESTÁ PROVADO: que N=8 aumente runs por hora; o A/B mediu entradas por
hora de disputa, não runs concluídas. A medição anterior na BC, em 01/11/2026,
não encontrou ganho com 35% mais tentativas por segundo (`JANELAS_EM_TESTE` em
`bc/routine`); o A/B posterior está registrado em `docs/decisoes/hh.md`.

DEPENDÊNCIA CRUZADA: mexer aqui mexe na entrada das três caves. Mora em `bot/`
porque serve a todos os ecossistemas e depende do `BotContext`.
"""
from __future__ import annotations

import threading
import time
from collections.abc import Callable

import psutil

from ..core import espera, fps_do_cliente, reinicio_seguro
from ..core.client_gate import (
    USE_FAUSTO_LOGIC,
    get_gate,
    log_success_once_per_run,
)
from .combate import TECLA_AUTO_SELECAO
from .context import FarmDesligado

# Entre um pedido e o seguinte. Os 20 ms são a cadência do `CaveEnter` do
# FaustoBot/Raaski (usuário, 12/11/2026), não um intervalo exigido pelo
# servidor: não há "cooldown silencioso" medido. Vale também para a reserva por
# clique, onde é só o resto do orçamento da volta.
#
# 0,02 -> 0 em 14/11/2026 de madrugada (experimento) e 0 -> 0,12 no mesmo dia,
# à tarde: O CLIENTE VAZA MEMÓRIA A CADA PEDIDO, e a 62 pedidos/s isso o
# derrubou. Medido:
#   - disputa a 62/s: o cliente cresce ~0,9 MB a cada 10 s (~1,5 KB por
#     pedido, ~325 MB por hora de disputa); fora da disputa, não cresce;
#   - o cliente é de 32 bits. Dois fecharam sozinhos em 14/11 (conta02
#     09:39, conta01 12:46), e o registro do Windows mostra falta de memória:
#     uma falha de acesso em `client.exe+0x68A922` (rotina de alocação que
#     recebeu nulo) e uma exceção C++ não tratada. Em 12 dias de registro só
#     existem essas duas falhas, as duas depois da cadência alta.
# A ~7 pedidos/s (até 13/11) o vazamento é ~36 MB por hora de disputa e nunca
# derrubou ninguém; 0,12 s devolve essa cadência (16 ms do quadro + 120).
# NÃO BAIXAR sem antes resolver o vazamento (ver `docs/decisoes/hh.md`): a
# linha `entrada/MEDIÇÃO` traz a memória do cliente justamente para vigiar isso.
# 0,12 -> 0,04 em 15/11/2026 (usuário: "manter a tentativa em 20x por
# segundo sem que o jogo feche"): o vazamento era a lista padrão do chat, e
# `core/reciclagem_do_chat` a recicla (9.000 pedidos recusados: SItem +0,
# SLine +77, contra +6.440/+3.194 a cada 3.000 antes). A volta media 138,8 ms
# com 120 de pausa (~19 ms fora dela): 40 + 19 = ~59 ms. Conferir na linha
# `entrada/MEDIÇÃO` os pedidos/s e a memória do cliente parada.
# 0,04 -> 0,03 no mesmo dia: a 0,04 a mediana foi 17,4 pedidos/s (conta02,
# 104 amostras em 28 min de disputa; conta01 15,3) e a memória do cliente
# CAIU (824 -> 812 MB; conta01 842 -> 837). Volta de ~57 ms; 30 + 17 = ~47 ms
# dá ~20/s, a meta do usuário.
ENTRE_PEDIDOS = 0.03

# CADÊNCIA POR ALVO (04/12/2026, usuário: "chegar nas 20 tentativas por segundo
# independente do PC"). A pausa fixa somava 30 ms a um pedido de duração
# VARIÁVEL -- ele espera um quadro do cliente. Medido no log de dev:
#   - conta02 (HH, 02-04/12, 8.011 linhas): 15,9/s, volta 63 ms = pedido 22
#     + resto 41 (30 de pausa + ~11 do laço);
#   - conta18, PC do Bob (BC, 21/11, 2.291 linhas): 11,2/s, volta 89 ms =
#     pedido 54 + resto 35 (30 de pausa + ~5).
# Agora a pausa só completa o que falta para este período, contado do COMEÇO
# de um pedido ao começo do seguinte: no PC rápido dá o alvo; no lento a
# pausa some sozinha e o teto passa a ser o quadro do cliente (~17/s no Bob).
# 0,04 s = 25 pedidos/s: 20 com folga para a variação, longe dos 62/s que
# derrubaram o cliente em 14/11. Vale para BC, HH, PCP e Hollow. Conferir na
# linha `entrada/MEDIÇÃO` os pedidos/s e a memória do cliente parada.
#
# 0,04 -> 0,001 (usuário, 08-11/12/2026: "o maior número de tentativas por
# segundo em todas as caves"): sem pausa, uma chamada por quadro do cliente.
# Qualquer espera maior que um quadro faria o pedido pular para o quadro
# seguinte. Quantos pedidos vão em cada chamada: `Rajada`, abaixo.
PASSO_DA_DISPUTA = 0.001

# VÁRIOS PEDIDOS NO MESMO QUADRO (11/12/2026). O ClientGate roda uma chamada
# por quadro, então a cadência era o FPS do cliente na porta: 30/s com o
# horário de 30 FPS; na BC, nem a 60 FPS passa de 34 (o quadro custa ~29 ms
# lá); no PC do Bob, ~15. Um trecho Lua com N `uiPost` do pedido manda os N no
# mesmo quadro. Medido na porta da BC (conta01, sonda `entrar --lua N`, 20 s
# cada, 30 quadros/s): N=1 29,6 recusas/s no chat, N=2 59,3, N=4 119,4; zero
# erro, conexão de pé. O N segue o tempo da chamada (o quadro daquele cliente),
# para dar a MESMA cadência em toda cave e todo PC. `uiPost` já derrubou o
# cliente com OUTRO comando (aceite de quest, WBOT); com este, não.
# Reserva: `PEDIDOS_PELA_LUA = False` volta ao `send_command`, 1 por quadro.
# O ALVO (usuário: "o maior número"), mesma sonda, 20 s: N=8 241,5 pedidos/s,
# 238,8 recusas/s, 30,2 quadros/s, cliente 882 -> 882 MB; N=16 466,3 e 462,5,
# mas 29,1 quadros/s e p90 da chamada 46 -> 61 ms: o quadro começou a pagar.
# 240 = o maior medido sem custo para o cliente.
# O A/B de 14-15/12/2026 favoreceu N=8; veja `docs/decisoes/hh.md`.
N_PEDIDOS_POR_QUADRO = 8
PEDIDOS_PELA_LUA = True
PRAZO_SEM_LUA_DEPOIS_DE_FALHA = 10.0   # não dorme: só o pedido simples até lá (= SEGUNDOS_ENTRE_INTERACTS)

# Durante a tentativa, suspende o horário de 30 FPS nos dois planos somente se
# `fps_60` estiver ligado. Sem pedidos por 1 s, restaura os alvos normais. A
# escrita roda numa thread porque não deve atrasar as tentativas.
FPS_DA_PORTA = 60
JANELA_SEM_PEDIDO_PARA_VOLTAR_S = 1.0

# FREIO DE MEMÓRIA (13/12/2026). Rede de segurança: o vazamento por recusa é
# estancado por `core/vazamento_do_chat`; se ele não entrar (cliente
# atualizado) ou outro aparecer, a rajada vira 1 pedido por quadro (~30/s).
# Deduzido: o `client.exe` é LAA (4096 MB) e o espaço virtual passa a memória
# privada em ~450 MB (medido), então 2500 privados ainda deixam >1 GB livre. Um
# cliente limpo tem 775-850 MB, um de cave ~1600.
MB_DO_CLIENTE_QUE_FREIA = 2500

# O Interact é refeito neste intervalo só por garantia (a fonte não refaz; não
# há medição de que o servidor esqueça a conversa) e sempre que algo falha ou o
# personagem sai do ponto (`esquecer`).
SEGUNDOS_ENTRE_INTERACTS = 10.0

# De quanto em quanto tempo a disputa escreve uma linha no log. Era a cada 15
# tentativas; com o ClientGate isso dava uma linha a cada ~3 s (773 em 37 min,
# 13/11/2026). Por tempo, o volume não cresce com a cadência; a linha traz N e T.
# 60 -> 10 em 13/11/2026 (usuário, na HH); agora vale para todas as caves.
SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA = 10.0

# SAÍDA PELA MEMÓRIA: `RequestLeaveEctype:cave?id=N` tira o personagem da cave
# de onde ele estiver, sem NPC, sem diálogo e sem clique. Medido em 13/11/2026
# (HH, conta01, sonda `comando`): de dentro da cave para a porta (-342,-288) em
# menos de 0,4 s. O teto é só o prazo para a posição confirmar; estourou, quem
# chamou segue pelo caminho de sempre (andar até o NPC e clicar no link).
TETO_DA_SAIDA_PELA_MEMORIA = 2.0
PASSO_DA_SAIDA_PELA_MEMORIA = 0.05


class Rajada:
    """O pedido de entrada mandado N vezes no mesmo quadro (`PEDIDOS_PELA_LUA`).

    N=8 é fixo nas chamadas normais. Sem Lua ou com cliente freado, envia um
    pedido simples; se a chamada Lua falha, ela conta zero e as seguintes usam
    pedido simples por 10 s. Quem usa: `PedidoDeEntrada` e `entrar_na_cave`.
    """

    def __init__(self, comando: str, pid: int, log, nome: str) -> None:
        self.comando = comando
        self.pid, self.log = pid, log
        self.nome = nome
        self.freada = False              # cliente acima do limite de memória
        self._memoria_em = 0.0
        self._sem_lua_ate = 0.0          # Lua falhou: o pedido simples até aqui
        self._fps = None

    def enviar(self, gate, *, ctx) -> tuple[int, str | None]:
        """Manda a rajada. Devolve (pedidos que saíram, erro).

        Lua que falhou não é seguida de um `send_command` na mesma volta (parte
        dos `uiPost` pode já ter saído): a volta conta 0 e as seguintes vão pelo
        pedido simples por `PRAZO_SEM_LUA_DEPOIS_DE_FALHA`.
        """
        t0 = time.monotonic()
        if self._fps is None:
            self._fps = FpsDaPorta(ctx, self.nome, self.pid)
        self._fps.pedido(t0)
        if t0 - self._memoria_em >= SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA:
            self._memoria_em = t0
            self._conferir_a_memoria()
        n = (N_PEDIDOS_POR_QUADRO
             if PEDIDOS_PELA_LUA and not self.freada and t0 >= self._sem_lua_ate
             else 1)
        if n > 1:
            ok, err = gate.run_lua(f'for i=1,{n} do uiPost("{self.comando}") end', ctx=ctx)
            if not ok:
                self._sem_lua_ate = time.monotonic() + PRAZO_SEM_LUA_DEPOIS_DE_FALHA
        else:
            ok, err = gate.send_command(self.comando, ctx=ctx)
        return (n if ok else 0), err

    def _conferir_a_memoria(self) -> None:
        mb = _mb_do_cliente(self.pid)
        freada = mb != "?" and int(mb) >= MB_DO_CLIENTE_QUE_FREIA
        if freada and not self.freada:
            self.log.warning(
                "O jogo desta conta já usa %s MB de memória. Vou pedir a entrada "
                "mais devagar; reabra o jogo quando puder.", mb)
        self.freada = freada


def sair(ctx, cave_id: int, nome: str, fora: Callable[[], bool]) -> bool:
    """Sai da cave pelo ClientGate. True só com a POSIÇÃO confirmando (`fora`)."""
    if not USE_FAUSTO_LOGIC:
        return False
    gate, erro = get_gate(ctx.pid)
    if gate is None:
        ctx.log.warning("%s saída: ClientGate indisponível (%s); vou pelo NPC",
                        nome, erro)
        return False
    comando = f"RequestLeaveEctype:cave?id={cave_id}"
    ok, err = gate.send_command(comando, ctx=ctx)
    if ok and espera.ate(fora, ctx=ctx, teto=TETO_DA_SAIDA_PELA_MEMORIA,
                         passo=PASSO_DA_SAIDA_PELA_MEMORIA,
                         o_que="saida_pela_memoria"):
        ctx.log.info("%s saída: fora da cave por %s", nome, comando)
        # SAIU: PARA TUDO (usuário, 14/11/2026). A saída pode ser em batalha, e
        # a mira ficava no último mob -- do lado de fora o personagem seguia
        # atacando o que estivesse por perto. F1 põe a mira em mim: sem alvo
        # não há golpe nem ataque automático.
        ctx.press(TECLA_AUTO_SELECAO)
        return True
    ctx.log.warning("%s saída: %s não tirou da cave (%s); vou pelo NPC",
                    nome, comando, err or "a posição não mudou")
    return False


def _mb_do_cliente(pid: int) -> str:
    """Memória privada do client.exe, em MB (o que cresce com o vazamento)."""
    try:
        return f"{psutil.Process(pid).memory_info().private / 2**20:.0f}"
    except (psutil.Error, AttributeError, OSError):
        return "?"


class FpsDaPorta:
    """Suspende o horário de 30 FPS nos dois planos durante a entrada.

    UMA ÚNICA thread escreve o FPS: sobe nos dois planos durante os pedidos e
    restaura os alvos da configuração depois de 1 s sem pedidos. A chamada não
    espera a escrita.
    """

    def __init__(self, ctx, nome: str, pid: int) -> None:
        self.ctx, self.nome = ctx, nome
        self.pid = pid
        self._ultimo = 0.0                      # último pedido
        self._cuidando = False                  # há uma thread dona do FPS
        self._trava = threading.Lock()

    def pedido(self, agora: float) -> None:
        if not self._deve_subir():
            return
        self._ultimo = agora
        with self._trava:
            if self._cuidando:
                return
            self._cuidando = True
        threading.Thread(target=self._cuidar, daemon=True, name="fps-da-porta").start()

    def _deve_subir(self) -> bool:
        config = getattr(self.ctx, "config", None)
        if config is None:
            return False
        if not (bool(getattr(config, "fps_60", False))
                and bool(getattr(config, "fps_30_horario", False))):
            return False
        quadro, _ = fps_do_cliente.alvos_da_config(config)
        return quadro == fps_do_cliente.MS_DO_HORARIO

    def _cuidar(self) -> None:
        try:
            while True:
                if self._deve_subir():
                    self._aplicar(alto=True)
                    while (self._deve_subir()
                           and (resto := self._ultimo + JANELA_SEM_PEDIDO_PARA_VOLTAR_S
                                - time.monotonic()) > 0):
                        time.sleep(resto)
                    if not self._restaurar():
                        self.ctx.log.warning(
                            "%s entrada/FPS: não consegui voltar ao FPS da config", self.nome)
                with self._trava:
                    if (time.monotonic() - self._ultimo > JANELA_SEM_PEDIDO_PARA_VOLTAR_S
                            or not self._deve_subir()):
                        self._cuidando = False
                        return
        except Exception as exc:        # sem isto nenhuma disputa mexeria mais no FPS
            self.ctx.log.warning("%s entrada/FPS: falhou: %s", self.nome, exc)
            if not self._restaurar():
                self.ctx.log.warning(
                    "%s entrada/FPS: não consegui voltar ao FPS da config", self.nome)
            with self._trava:
                self._cuidando = False

    def _restaurar(self) -> bool:
        return any(self._aplicar(alto=False) for _ in range(3))

    def _aplicar(self, *, alto: bool) -> bool:
        if alto:
            quadro = fundo = 1000 // FPS_DA_PORTA
        else:
            quadro, fundo = fps_do_cliente.alvos_da_config(self.ctx.config)
            if quadro is None:
                return True
            if fundo is None:
                fundo = fps_do_cliente.MS_DE_FUNDO_DE_FABRICA
        t0 = time.monotonic()
        fundo_resultado = fps_do_cliente.aplicar_fundo(
            self.pid, self.ctx.log, ms=fundo)
        quadro_resultado = fps_do_cliente.aplicar(self.pid, self.ctx.log, ms=quadro)
        self.ctx.log.debug(
            "%s entrada/FPS: %s quadro %d ms/fundo %d ms em %.1f s "
            "| quadro %s | fundo %s",
            self.nome, "subi" if alto else "voltei", quadro, fundo,
            time.monotonic() - t0, quadro_resultado, fundo_resultado)
        return quadro_resultado.ok and fundo_resultado.ok


class PedidoDeEntrada:
    """A conversa com o NPC da porta e o pedido de entrada de UMA conta."""

    def __init__(self, ctx, cave_id: int, nome: str) -> None:
        self.ctx = ctx
        self.comando = f"RequestIntoEctype:cave?id={cave_id}"
        self._rajada = Rajada(self.comando, ctx.pid, ctx.log, nome)
        self.nome = nome                 # "BC", "HH", "PCP": só para o log
        self.enviou = False              # a última chamada a `pedir` saiu?
        self.ultimos = 0                 # quantos pedidos ela mandou (a Rajada)
        self._npc: int | None = None
        self._interact_em = 0.0
        self._ultimo_motivo: str | None = None
        # MEDIÇÃO da volta (só loga): quanto é o pedido, quanto é o resto.
        self._janela_em = time.monotonic()
        self._pedido_em = 0.0            # começo do último pedido (a cadência)
        self._pedidos = 0                # chamadas ao jogo na janela
        self._enviados = 0               # pedidos que saíram (N por chamada)
        self._com_envio = 0              # chamadas em que algum pedido saiu
        self._s_no_pedido = 0.0

    def pausar(self) -> None:
        """A pausa entre uma tentativa e a seguinte.

        Pedido pela memória: confere pausa e watchdog e dorme só o que ainda
        falta para `PASSO_DA_DISPUTA` desde o começo do último pedido. Não
        passa por `ctx.tick`: ele dorme 10 ms no mínimo (o piso do `jitter`) e
        gasta ~7 ms além disso (medido 04/12/2026). A parada é conferida a cada
        pedido (dentro da chamada ao jogo), e a soneca não passa de 40 ms. Na
        reserva por clique a pausa fica como sempre.

        A fila da porta é PONTO SEGURO para o reinício do bot (usuário,
        05/12/2026): com ele armado, a conta larga a fila e devolve o controle,
        em vez de segurar o reinício das outras até entrar.
        """
        if reinicio_seguro.pendente():
            raise FarmDesligado(f"{self.nome}: reinício do bot armado; saio da fila da porta")
        if not self.enviou:
            self.ctx.tick(ENTRE_PEDIDOS)
            return
        self.ctx.wait_if_paused()
        self.ctx.check_watchdog()
        falta = self._pedido_em + PASSO_DA_DISPUTA - time.monotonic()
        if falta > 0:
            time.sleep(falta)

    def esquecer(self) -> None:
        """O personagem andou ou algo falhou: a próxima volta refaz o Interact."""
        self._npc = None

    def pedir(self, achar_npc: Callable[[], int | None]) -> bool:
        """Manda o pedido. False = não saiu, e o chamador segue pela reserva
        por clique; o motivo vai para o log UMA vez por motivo, não por volta."""
        t0 = time.monotonic()
        if t0 - self._pedido_em > 1.0:   # disputa nova: a MEDIÇÃO não conta a parada
            self._janela_em, self._pedidos, self._s_no_pedido = t0, 0, 0.0
            self._enviados = self._com_envio = 0
        self._pedido_em = t0
        motivo = self._pedir(achar_npc)
        agora = time.monotonic()
        self._pedidos += 1
        self._s_no_pedido += agora - t0
        if agora - self._janela_em >= SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA:
            # ONDE VAI O TEMPO DA VOLTA: "pedido" é o que este método gasta (o
            # jogo executa um por quadro, ~16 ms); "resto" é o laço da rotina
            # em volta. É a régua de qualquer aceleração da disputa.
            volta = 1000 * (agora - self._janela_em) / self._pedidos
            no_pedido = 1000 * self._s_no_pedido / self._pedidos
            self.ctx.log.debug(
                "%s entrada/MEDIÇÃO: %.1f pedidos/s (%.1f por chamada, N último "
                "%d) | volta %.1f ms = pedido %.1f + resto %.1f | cliente %s MB",
                self.nome, self._enviados / (agora - self._janela_em),
                self._enviados / max(self._com_envio, 1), self.ultimos,
                volta, no_pedido,
                volta - no_pedido, _mb_do_cliente(self.ctx.pid))
            self._janela_em, self._pedidos, self._s_no_pedido = agora, 0, 0.0
            self._enviados = self._com_envio = 0
        if motivo is None:
            self._ultimo_motivo = None
            return True
        if motivo != self._ultimo_motivo:
            self.ctx.log.warning("%s entrada: %s; caminho legado", self.nome, motivo)
            self._ultimo_motivo = motivo
        return False

    def _pedir(self, achar_npc: Callable[[], int | None]) -> str | None:
        self.enviou, self.ultimos = False, 0
        if not USE_FAUSTO_LOGIC:
            return "USE_FAUSTO_LOGIC desligado"
        ctx = self.ctx
        conversa_vale = (self._npc is not None and time.monotonic()
                         - self._interact_em < SEGUNDOS_ENTRE_INTERACTS)
        npc_id = self._npc if conversa_vale else achar_npc()
        self._npc = None                 # só volta a valer se tudo abaixo sair
        if npc_id is None:
            return "npc_id ausente (NPC não achado na lista de entidades)"
        gate, erro = get_gate(ctx.pid)
        if gate is None:
            return f"ClientGate indisponível ({erro})"
        if not conversa_vale:
            ok, err = gate.interact(npc_id, ctx=ctx)
            if not ok:
                return f"Interact falhou ({err})"
            self._interact_em = time.monotonic()
        enviados, err = self._rajada.enviar(gate, ctx=ctx)
        if not enviados:
            return f"ClientGate falhou ao enviar ({err})"
        self._enviados += enviados
        self.ultimos = enviados
        self._com_envio += 1
        self._npc = npc_id
        self.enviou = True
        log_success_once_per_run(
            ctx, "%s entrada: ClientGate enviou %s (npc_id=%s)",
            self.nome, self.comando, npc_id)
        return None
