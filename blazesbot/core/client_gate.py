"""
Injeção de chamadas no client.exe — porta do ClientGate do FaustoBot.

Instala um jmp no trigger point do client.exe que desvia para um bloco de
código alocado dentro do próprio processo do jogo. Esse bloco chama qualquer
função do jogo (thiscall, ECX = this) e devolve o resultado, sem mexer no
cursor nem enviar texto por janela. Sem DLL, sem thread remota, sem hook de
API: o código roda na thread do JOGO, uma vez por quadro.

Usado por:
- TeamService.montar_time()     → convite de time por sendEvent (c2s_team_invite_by_name)
- UIService (BC), EntradaDaHH (HH) e EntradaDoPCP (PCP) → entrada/saída via sendGhttp
- log_success_once_per_run()   → um log de sucesso do ClientGate por run/conta

Ativa por USE_FAUSTO_LOGIC; o caminho legado continua como fallback.

Arquitetura (13/11/2026), uma responsabilidade por módulo:
- client_gate_patterns  assinaturas, layout do bloco e `resolver` (puro)
- client_gate_stub      o código x86 injetado (porta byte a byte do C#)
- client_gate_memory    handle do processo, trava entre processos (Win32)
- client_gate           ESTE: ciclo de vida do bloco e a chamada (`_call_locked`)
- client_gate_commands  os comandos: send_ghttp, interact, team_invite, Lua

Garantias (medidas pela sonda `gate` do live-game-test):
- nada é chamado sem a assinatura casar nesta versão do cliente (`resolver`);
- o desvio de 5 bytes só é escrito com as threads do jogo PARADAS e conferindo
  o que estava lá; bloco que não chegou a ser mirado é liberado na hora;
- bloco trocado (stub antigo) vira ÓRFÃO e é liberado com VirtualFreeEx depois
  que o jogo provou ter passado pelo bloco novo;
- um pedido por vez: trava por gate (threads) + mutex nomeado (processos);
- o texto do pedido só é escrito com o slot livre (pedido pendente intacto).
"""
from __future__ import annotations

import struct
import threading
import time
from contextlib import contextmanager

from . import client_gate_commands, espera
from .client_gate_memory import (
    Processo,
    TravaEntreProcessos,
    logger,
    raaski_aberto,
)
from .client_gate_patterns import (
    ARGC_OFF,
    ARGS_OFF,
    BLOCK_SIZE,
    FUNC_OFF,
    LUA_LEN_OFF,
    LUA_STATE_OFF,
    MARKER,
    MARKER_OFF,
    MAX_ARGS,
    MODE_OFF,
    OLD_MARKER,
    ORFAO_OFF,
    ORIGINAL_OFF,
    PCALL_OFF,
    RAASKI_MARKER,
    RESULT_OFF,
    STATUS_OFF,
    THIS_OFF,
    TRIGGER_PATTERN,
    _i32,
    _u32,
    resolver,
)
from .client_gate_stub import build_code, jmp_rel32

# ---------------------------------------------------------------------------
# Feature flag
# ---------------------------------------------------------------------------

USE_FAUSTO_LOGIC = True

# Tempos da chamada (os do ClientGate.cs: 50 x 10 ms e 200 x 10 ms). Lidos do
# módulo a cada chamada: a sonda `gate --passo` varia o passo para medir.
TETO_DO_SLOT = 0.5       # slot ocupado além disso = o jogo não roda o stub
TETO_DA_CHAMADA = 2.0    # pedido não executado além disso = congelado/carregando
PASSO_DA_CHAMADA = 0.01
# A espera fina do começo da chamada: 3 quadros a 62 quadros/s cobrem o caso
# normal (o pedido roda no 1º ou no 2º quadro).
TETO_DA_ESPERA_FINA = 0.05
PASSO_FINO_DA_CHAMADA = 0.001
# Instalação que falhou não é repetida a cada pedido: custa uma leitura da
# imagem inteira (1,34 s medido em 13/11/2026) e quem pede está na disputa.
VALIDADE_DA_FALHA_DE_INSTALACAO = 10.0
# remove(): quadros que o jogo tem de rodar, já sem o desvio, antes de o bloco
# ser liberado (2 = a thread do jogo saiu do stub com folga).
QUADROS_PARA_LIBERAR = 2
TETO_PARA_LIBERAR = 1.0

_ATRIBUTOS = (
    "game_client_global", "game_client_getter", "ev_interactive",
    "event_dispatcher", "send_event", "send_ghttp", "local_user",
    "lua_load_buffer", "lua_pcall", "ui_script", "ev_team_invite",
    "world_systems", "ev_loot_open", "loot_dispatcher", "ev_loot_take",
    "send_event2", "ev_loot_close", "loot_body_off",
    "team_agree", "team_pending", "remind_list_off", "vt_team_client", "vt_team_remind",
    "remind_erase", "ui_root", "fire_event", "remind_event",
    "ev_team_leave", "ev_team_attrib", "ev_target_nearest", "send_event0",
    "action_manager", "action_vt", "action_fire",
)


def reset_success_log_for_run(ctx) -> None:
    """Permite um novo log de sucesso do ClientGate nesta run."""
    ctx._client_gate_success_logged = False


def log_success_once_per_run(ctx, message: str, *args) -> None:
    """Registra só o primeiro sucesso do ClientGate durante a run da conta."""
    if getattr(ctx, "_client_gate_success_logged", False):
        return
    ctx._client_gate_success_logged = True
    ctx.log.info(message, *args)


# ---------------------------------------------------------------------------
# ClientGate
# ---------------------------------------------------------------------------


class ClientGate:
    """Portão de chamadas no client.exe de um PID específico."""

    def __init__(self, pid: int) -> None:
        self._pid = pid
        self._sync = threading.Lock()
        self._proc = Processo(pid)
        self._trava = TravaEntreProcessos(pid)
        self._block = 0
        self._trigger = 0
        self._original = b""
        self._orfao = 0          # DICA: o bloco atual pode dever um bloco antigo
        self._abandonado = 0     # bloco nosso que ficou sem desvio (remove/desvio desfeito)
        self._cancelado: int | None = None   # contador de quadros no cancelamento
        self._image_size = 0
        self._falha: tuple[str, float] | None = None
        self._nascido = time.monotonic()
        self.image_base = 0
        for nome in _ATRIBUTOS:  # resolvidos em _install()
            setattr(self, nome, 0)

    # -- ciclo de vida -----------------------------------------------------

    def vivo(self) -> bool:
        return self._proc.vivo()

    def descartavel(self) -> bool:
        """Cliente morreu, ou o processo nem abriu e já deu o tempo de tentar de novo."""
        if self._proc.handle:
            return not self._proc.vivo()
        return time.monotonic() - self._nascido >= VALIDADE_DA_FALHA_DE_INSTALACAO

    def fechar(self) -> None:
        """Solta o handle e a trava (o bloco fica: o próximo gate o reusa)."""
        with self._sync:
            self._block = 0
            self._proc.fechar()
            self._trava.fechar()

    def preparar(self) -> str | None:
        """Instala (ou confere) o gate. None = pronto."""
        with self._sessao() as erro:
            return erro

    @contextmanager
    def _sessao(self, ctx=None):
        """Exclusão de um pedido inteiro; entrega o erro (None = gate pronto).

        A PAUSA VALE AQUI (15/11/2026): ela só segurava tecla e clique
        (`BotContext.wait_if_paused`), e a conta01 em pausa de teste vendeu e foi
        à BC pelo gate. Espera ANTES da trava, que é entre processos: pausado
        segurando a trava, a sonda do teste levaria "busy". `ctx` sem o método
        (o da sonda) não pausa.
        """
        esperar_a_pausa = getattr(ctx, "wait_if_paused", None)
        if esperar_a_pausa is not None:
            esperar_a_pausa()
        with self._sync, self._trava as pegou:
            if not pegou:
                yield "client gate busy in another process"
            else:
                yield self._ensure()

    def _ensure(self) -> str | None:
        """Gate instalado e AINDA nosso? Senão, (re)instala."""
        if not self._proc.vivo():
            return "no access to the client"
        if self._block:
            if self._intacto():
                return None
            # O desvio já não mira o bloco. Se o bloco ainda é nosso, fica
            # anotado: a próxima instalação o entrega como órfão a liberar.
            if self._proc.ler(self._block + MARKER_OFF, len(MARKER)) == MARKER:
                self._abandonado = self._block
            self._block = 0
        if self._falha and time.monotonic() - self._falha[1] < VALIDADE_DA_FALHA_DE_INSTALACAO:
            return self._falha[0]
        erro = self._install()
        if erro:
            self._falha = (erro, time.monotonic())
            logger.warning("[pid %s] ClientGate não instalou: %s", self._pid, erro)
        else:
            self._falha = None
            logger.info("[pid %s] ClientGate pronto: bloco %#x, gatilho %#x%s",
                        self._pid, self._block, self._trigger,
                        f", órfão a liberar {self._orfao:#x}" if self._orfao else "")
        return erro

    def _intacto(self) -> bool:
        """O marcador está no bloco e o gatilho ainda desvia para ele."""
        p = self._proc
        return (p.ler(self._block + MARKER_OFF, len(MARKER)) == MARKER
                and p.ler(self._trigger, 5) == jmp_rel32(self._trigger, self._block))

    # -- instalação --------------------------------------------------------

    def _install(self) -> str | None:
        """Resolva offsets, aloque o bloco e instale o jmp. None = sucesso."""
        p = self._proc
        modulo = p.modulo()
        if modulo is None:   # PID reciclado por outro programa: não se toca
            return "client.exe module not found in this process"
        self.image_base = modulo[0]
        image = p.imagem(self.image_base)
        if image is None:
            return "couldn't read client.exe"
        self._image_size = len(image)
        r = resolver(image, self.image_base)
        if isinstance(r, str):
            return r
        for nome in _ATRIBUTOS:
            setattr(self, nome, r[nome])
        t = r["trigger"]
        self._trigger = self.image_base + t
        atual = bytes(image[t:t + 5])
        if not r["hooked"]:
            self._original = atual
            # Gatilho com o código original: nada mais desvia para um bloco
            # nosso que tenha ficado para trás; ele entra como órfão.
            abandonado, self._abandonado = self._abandonado, 0
            return self._hook(esperado=atual, orfao=abandonado)

        target = (self._trigger + 5 + (_i32(image, t + 1) or 0)) & 0xFFFFFFFF
        mark = p.ler(target + MARKER_OFF, len(MARKER))
        orig = p.ler(target + ORIGINAL_OFF, 5)
        if mark in (MARKER, OLD_MARKER) and orig and orig[0] == 0xA1:
            self._original = orig
            code = build_code(target, self._trigger, orig)
            if mark == MARKER and p.ler(target, len(code)) == code:
                self._block = target
                self._orfao = p.u32(target + ORFAO_OFF) or 0
                return None
            # Mesmo marcador, stub DIFERENTE (o nosso de antes de 13/11/2026 não
            # tinha o ramo Lua; `MFXGate` é o formato velho do MFX). Não se
            # reescreve código que a thread do jogo pode estar executando:
            # bloco novo, troca do desvio, e o antigo vira órfão a liberar.
            if p.u32(target + FUNC_OFF):
                return "client gate busy (old block mid-call)"
            # O bloco antigo ainda devia um órfão (duas trocas sem chamada no
            # meio)? Um quadro rodado prova que o jogo já passou por ele.
            if p.u32(target + ORFAO_OFF):
                if not self._esperar_quadros(1):
                    return "client gate busy (client frozen)"
                self._liberar_orfao(target)
            return self._hook(esperado=atual, orfao=target)

        # RaaskiGate deixado para trás (melhoria MFX 10/11/2026):
        # o RaaskiBot deixa "RaaskiGate" 16 bytes antes do destino.
        # Com RaaskiBot fechado, devolve as instruções originais e instala o portão do MFX.
        # Com RaaskiBot aberto, não mexe.
        # (13/11/2026: o desvio dele é trocado DIRETO pelo nosso, com as threads
        # paradas; o bloco dele não é liberado -- não é nosso, e a base da
        # alocação dele é desconhecida.)
        if p.ler(target - 16, len(RAASKI_MARKER)) == RAASKI_MARKER:
            if raaski_aberto():
                return "trigger point hooked by RaaskiBot (it's open)"
            orig_disk = self._original_from_disk(t)
            if orig_disk is None:
                return ("trigger point hooked by RaaskiBot (closed), but the "
                        "original code wasn't found in client.exe")
            self._original = orig_disk
            return self._hook(esperado=atual)

        return "trigger point hooked by another program!"

    def _original_from_disk(self, rva: int) -> bytes | None:
        """As 5 primeiras instruções do trigger point no client.exe do disco."""
        caminho = self._proc.caminho_do_exe()
        if not caminho:
            return None
        try:
            with open(caminho, "rb") as fh:
                exe = fh.read()
        except OSError:
            return None
        pe = _u32(exe, 0x3C)
        if pe is None:
            return None
        # NumberOfSections e SizeOfOptionalHeader são WORD (16 bits), como no
        # `ToUInt16` do ClientGate.cs. Lidos como u32 juntavam o campo vizinho
        # e o laço abaixo saía do arquivo, girando milhões de voltas em vão.
        if pe + 22 > len(exe):
            return None
        sections, = struct.unpack_from("<H", exe, pe + 6)
        optional, = struct.unpack_from("<H", exe, pe + 20)
        for i in range(sections or 0):
            o = pe + 24 + optional + 40 * i
            va = _u32(exe, o + 12)
            raw_size = _u32(exe, o + 16)
            raw = _u32(exe, o + 20)
            if va is None or raw_size is None or raw is None:
                continue
            if rva < va or rva >= va + raw_size:
                continue
            at = raw + rva - va
            if at + len(TRIGGER_PATTERN) > len(exe):
                return None
            for k in range(len(TRIGGER_PATTERN)):
                if TRIGGER_PATTERN[k] >= 0 and exe[at + k] != TRIGGER_PATTERN[k]:
                    return None
            return bytes(exe[at : at + 5])
        return None

    def _hook(self, *, esperado: bytes, orfao: int = 0) -> str | None:
        """Bloco novo + desvio. Qualquer falha LIBERA o bloco recém-alocado."""
        p = self._proc
        if len(build_code(0, self._trigger, self._original)) > MARKER_OFF:
            return "gate code too big"
        b = p.alocar(BLOCK_SIZE)
        if not b:
            return "couldn't allocate the code block"
        page = bytearray(BLOCK_SIZE)
        code = build_code(b, self._trigger, self._original)
        page[: len(code)] = code
        page[MARKER_OFF : MARKER_OFF + len(MARKER)] = MARKER
        page[ORIGINAL_OFF : ORIGINAL_OFF + len(self._original)] = self._original
        struct.pack_into("<I", page, ORFAO_OFF, orfao)
        if not p.escrever(b, page):
            p.liberar(b)   # nada aponta para ele: não vaza 4 KB
            return "couldn't write the code block"
        motivo = p.trocar_parado(self._trigger, esperado, jmp_rel32(self._trigger, b))
        if motivo:
            p.liberar(b)
            return f"couldn't write the hook ({motivo})"
        self._block = b
        self._orfao = orfao
        return None

    def _liberar_orfao(self, bloco: int) -> None:
        """VirtualFreeEx do bloco antigo que `bloco` substituiu.

        Só é chamado depois de o jogo provar que passou pelo stub de `bloco`
        (`status == 1` lido dele, ou um quadro rodado): a thread do jogo já
        saiu do antigo, e o desvio não o mira mais. O endereço é RELIDO do
        bloco, nunca do cache: outro processo (a sonda, outro bot) pode já ter
        liberado, e um segundo MEM_RELEASE em memória que o jogo realocou
        derrubaria o cliente. Pelo mesmo motivo o campo é zerado ANTES de
        liberar (queda no meio custa 4 KB, não um free repetido) e o endereço
        só é liberado se ainda for um bloco de gate (`e_bloco_de_gate`).
        """
        self._orfao = 0
        p = self._proc
        orfao = p.u32(bloco + ORFAO_OFF)
        if not orfao or not p.escrever(bloco + ORFAO_OFF, struct.pack("<I", 0)):
            return
        if not p.e_bloco_de_gate(orfao):
            logger.warning("[pid %s] ClientGate: órfão %#x não é mais um bloco de "
                           "gate; não liberado", self._pid, orfao)
            return
        p.liberar(orfao)
        logger.info("[pid %s] ClientGate: bloco antigo %#x liberado", self._pid, orfao)

    # -- quadros do jogo ---------------------------------------------------

    def _contador_de_quadros(self) -> int | None:
        """O contador que a instrução original do gatilho soma, 1x por quadro."""
        if len(self._original) != 5:
            return None
        return self._proc.u32(_u32(self._original, 1))

    def _esperar_quadros(self, quadros: int) -> bool:
        """O jogo rodou `quadros` quadros (passou pelo gatilho) dentro do teto?"""
        visto, mudancas = self._contador_de_quadros(), 0
        limite = time.monotonic() + TETO_PARA_LIBERAR
        while mudancas < quadros and time.monotonic() < limite:
            time.sleep(PASSO_DA_CHAMADA)
            agora = self._contador_de_quadros()
            if agora is None:
                continue
            if visto is not None and agora != visto:
                mudancas += 1
            visto = agora
        return mudancas >= quadros

    def _cancelar(self, lua: bool) -> None:
        """Tira o pedido pendente para ele não rodar atrasado.

        Normal: zera o func (o stub o lê UMA vez para EAX: vê o valor ou 0) e
        anota o contador de quadros -- se o stub já estava DENTRO da chamada,
        func == 0 não quer dizer slot livre; só depois de o jogo rodar um
        quadro (ver `_call_locked`).
        Lua: o stub relê [func] no `call [func]`; zerar entre o teste e a
        chamada seria `call 0`. Zera-se o TAMANHO: o chunk vira vazio, roda sem
        efeito e o próprio stub libera o slot.
        """
        p, bloco = self._proc, self._block
        if lua:
            p.escrever(bloco + LUA_LEN_OFF, struct.pack("<I", 0))
            return
        p.escrever(bloco + FUNC_OFF, struct.pack("<I", 0))
        self._cancelado = self._contador_de_quadros()

    # -- chamada -----------------------------------------------------------

    def _call_locked(
        self,
        func: int,
        this_ptr: int,
        args: list[int],
        *,
        ctx,
        buffers: tuple[tuple[int, bytes], ...] = (),
        lua: tuple[int, int, int, int, int, int] | None = None,
    ) -> tuple[int, str | None]:
        """Escreve parâmetros no bloco, espera o jogo executar, devolve o resultado.

        Só dentro de `_sessao()`. `buffers` = (endereço, dados) a gravar no
        bloco DEPOIS de o slot ficar livre e antes do pedido. `lua` =
        (pcall, L, texto, tamanho, nome, global do personagem) liga o modo Lua.
        """
        p, bloco = self._proc, self._block
        if not func:
            return 0, "function not resolved in this client"
        func_slot: int | None = None

        def slot_liberado() -> bool:
            nonlocal func_slot
            func_slot = p.u32(bloco + FUNC_OFF)
            if func_slot != 0:
                return False
            # Pedido cancelado: slot livre só depois de um quadro novo.
            return (self._cancelado is None
                    or self._contador_de_quadros() != self._cancelado)

        slot_pronto = espera.ate(
            slot_liberado,
            ctx=ctx,
            teto=TETO_DO_SLOT,
            passo=PASSO_DA_CHAMADA,
            o_que="client_gate.func_slot",
        )
        if not slot_pronto:
            if func_slot is None:
                return 0, "couldn't read the hook function slot"
            return 0, "the client isn't running the hook (frozen?)"
        self._cancelado = None

        for endereco, dados in buffers:
            if not p.escrever(endereco, dados):
                return 0, "couldn't write to the client"

        data = bytearray(ARGS_OFF + MAX_ARGS * 4 - FUNC_OFF)

        def campo(off: int, valor: int) -> None:
            struct.pack_into("<I", data, off - FUNC_OFF, valor & 0xFFFFFFFF)

        campo(THIS_OFF, this_ptr)
        argc = min(MAX_ARGS, len(args))
        campo(ARGC_OFF, argc)
        for i in range(argc):
            campo(ARGS_OFF + i * 4, args[i])
        campo(STATUS_OFF, 2)  # pedido
        # modo: 0 = chamada normal (send_ghttp, send_event etc.); 1 = Lua.
        campo(MODE_OFF, 1 if lua else 0)
        if lua:
            campo(PCALL_OFF, lua[0])
            for i, valor in enumerate(lua[1:]):  # L, texto, tamanho, nome, personagem
                campo(LUA_STATE_OFF + i * 4, valor)

        # O func vai por ÚLTIMO: é ele que dispara o pedido no próximo quadro.
        if not p.escrever(bloco + FUNC_OFF + 4, data[4:]) or not p.escrever(
            bloco + FUNC_OFF, struct.pack("<I", func)
        ):
            return 0, "couldn't write to the client"

        # ESPERA FINA primeiro: o jogo executa o pedido no quadro seguinte (~16
        # ms), e `espera.ate` só consegue perguntar a cada 10 ms (o piso do
        # `ctx.tick`) -- o pedido custava 29 ms na disputa da porta (14/11/2026).
        # Aqui a pergunta sai a cada 1 ms por um prazo curto; passou dele, a
        # espera de sempre assume, com parada e pausa conferidas.
        fim_da_fina = time.monotonic() + TETO_DA_ESPERA_FINA
        concluida = False
        while not concluida and time.monotonic() < fim_da_fina:
            concluida = p.u32(bloco + STATUS_OFF) == 1
            if not concluida:
                time.sleep(PASSO_FINO_DA_CHAMADA)
        try:
            concluida = concluida or espera.ate(
                lambda: p.u32(bloco + STATUS_OFF) == 1,
                ctx=ctx,
                teto=TETO_DA_CHAMADA,
                passo=PASSO_DA_CHAMADA,
                o_que="client_gate.call",
            )
        except BaseException:
            # Parada da conta no meio da espera (`ctx.raise_if_stopped`): o
            # pedido não pode ficar para rodar depois de a conta ter parado.
            self._cancelar(bool(lua))
            raise
        if concluida:
            res = p.u32(bloco + RESULT_OFF)
            if self._orfao:
                self._liberar_orfao(bloco)
            return res if res is not None else 0, None

        self._cancelar(bool(lua))
        return 0, "the client didn't run the call in 2 s (frozen or loading?)"

    def call(
        self, func: int, this_ptr: int, args: list[int], *, ctx
    ) -> tuple[int, str | None]:
        """Chama func(this_ptr, args) na thread do jogo. Devolve (EAX, erro)."""
        with self._sessao(ctx) as erro:
            if erro:
                return 0, erro
            if not self.image_base <= func < self.image_base + self._image_size:
                return 0, "function outside client.exe"
            return self._call_locked(func, this_ptr, args, ctx=ctx)

    call_function = call

    # -- comandos de alto nível -------------------------------------------

    # (`send_ghttp` e `send_event` são os ENDEREÇOS resolvidos; por isso os
    # comandos se chamam `send_command` e `post_event`.)

    def send_command(self, command: str, *, ctx) -> tuple[bool, str | None]:
        """Envia `Name:value?args` ao sendGhttp do cliente."""
        return client_gate_commands.send_command(self, command, ctx=ctx)

    def post_event(self, this_ptr: int, event_obj: int, kind: int, arg: int,
                   *, ctx) -> tuple[bool, str | None]:
        """sendEvent(this, 0, evento, tipo, argumento) — o "pacote" do cliente."""
        return client_gate_commands.post_event(
            self, this_ptr, event_obj, kind, arg, ctx=ctx)

    def loot_event(self, event_obj: int, body: int, item: int | None = None,
                   *, ctx) -> tuple[bool, str | None]:
        """Evento de loot no corpo `body` (abrir/fechar; com `item`, pegar)."""
        return client_gate_commands.loot_event(self, event_obj, body, item, ctx=ctx)

    def interact(self, object_id: int, *, ctx) -> tuple[bool, str | None]:
        """Aciona a interação com um NPC/objeto pelo ClientGate."""
        return client_gate_commands.interact(self, object_id, ctx=ctx)

    def team_invite(self, name: str, *, ctx) -> tuple[bool, str | None]:
        """Envia um convite de time pelo ClientGate."""
        return client_gate_commands.team_invite(self, name, ctx=ctx)

    def team_invites(self) -> list[tuple[str, int, int]] | None:
        """Convites de time pendentes (quem, a, b); só lê. None = não resolveu."""
        with self._sessao() as erro:
            return None if erro else client_gate_commands.convites_de_time(self)

    def team_accept(self, de: list[str], *, ctx) -> tuple[str | None, str | None]:
        """Aceita pelo jogo o convite pendente de um dos nomes `de`."""
        return client_gate_commands.aceitar_convite_de_time(self, de, ctx=ctx)

    def team_leave(self, *, ctx) -> tuple[bool, str | None]:
        """Sai do time pelo jogo (`c2s_team_leave`)."""
        return client_gate_commands.team_leave(self, ctx=ctx)

    def team_pick_mode(self, modo: int, *, ctx) -> tuple[bool, str | None]:
        """Pick Mode do time (`c2s_team_set_attrib(1, modo)`); só o líder."""
        return client_gate_commands.team_pick_mode(self, modo, ctx=ctx)

    def target_nearest(self, *, ctx) -> tuple[bool, str | None]:
        """O TAB do jogo (`TargetNearestEnemy`), sem tecla."""
        return client_gate_commands.target_nearest(self, ctx=ctx)

    def run_lua(self, code: str, *, ctx,
                out_of_game: bool = False) -> tuple[bool, str | None]:
        """Roda um trecho de Lua no estado da interface do jogo."""
        return client_gate_commands.run_lua(self, code, ctx=ctx,
                                            out_of_game=out_of_game)

    def lua_value(self, expression: str, *, ctx,
                  out_of_game: bool = False) -> tuple[str | None, str | None]:
        """Valor de uma expressão Lua como texto: (valor ou None, erro).

        `out_of_game=True`: sem a conferência "personagem no mundo" (telas de
        login e de personagens; autorizado pelo usuário em 07/12/2026)."""
        return client_gate_commands.lua_value(self, expression, ctx=ctx,
                                              out_of_game=out_of_game)

    def remove(self) -> str | None:
        """Devolve o gatilho ao original e LIBERA o bloco. None = feito.

        O bloco só é liberado depois de o jogo rodar QUADROS_PARA_LIBERAR
        quadros sem o desvio (o contador de quadros é o operando da instrução
        original). Jogo congelado: o bloco fica (4 KB) em vez de ser liberado
        com a thread possivelmente dentro dele.
        """
        with self._sync, self._trava as pegou:
            if not pegou:
                return "client gate busy in another process"
            bloco = self._block
            if not bloco or len(self._original) != 5:
                return None
            motivo = self._proc.trocar_parado(
                self._trigger, jmp_rel32(self._trigger, bloco), self._original)
            if motivo:   # o desvio já não é o nosso: não se libera nada
                return motivo
            self._block = 0
            if not self._esperar_quadros(QUADROS_PARA_LIBERAR):
                self._abandonado = bloco   # a próxima instalação o libera
                logger.warning("[pid %s] ClientGate removido, bloco %#x NÃO liberado "
                               "(jogo sem rodar quadros)", self._pid, bloco)
                return "hook removed, block kept (client frozen)"
            self._liberar_orfao(bloco)     # o bloco antigo que este ainda devia
            self._proc.liberar(bloco)
            logger.info("[pid %s] ClientGate removido, bloco %#x liberado",
                        self._pid, bloco)
            return None


# ---------------------------------------------------------------------------
# Gate por PID (cache, como o Gates do C#)
# ---------------------------------------------------------------------------

_GATES: dict[int, ClientGate] = {}
_GATES_LOCK = threading.Lock()


def get_gate(pid: int) -> tuple[ClientGate | None, str | None]:
    """Devolve o gate instalado para `pid`, instalando se necessário.

    A trava global protege SÓ o dicionário: a instalação (leitura da imagem)
    corre na trava do próprio gate, e uma conta não espera a outra. Gate de
    cliente que morreu (inclusive PID reciclado) é fechado e trocado.
    """
    with _GATES_LOCK:
        mortos = [_GATES.pop(k) for k, g in list(_GATES.items()) if g.descartavel()]
        gate = _GATES.get(pid)
        if gate is None:
            gate = _GATES[pid] = ClientGate(pid)
    for morto in mortos:   # fora da trava global: `fechar` espera o pedido em curso
        morto.fechar()
    error = gate.preparar()
    return (gate, None) if error is None else (None, error)


def clientgate_interagir(gate: ClientGate, ctx, npc_id: int,
                         log_onde: str) -> bool:
    """ClientGate: interact no NPC para abrir o diálogo.

    Devolve True se o interact saiu. Falha é só logada; o chamador decide o
    fallback (caminho legado por imagem).
    """
    ok, err = gate.interact(npc_id, ctx=ctx)
    if not ok:
        ctx.log.warning("%s: interact falhou (%s)", log_onde, err)
        return False
    log_success_once_per_run(ctx, "%s: ClientGate interact (npc_id=%s)",
                             log_onde, npc_id)
    return True
