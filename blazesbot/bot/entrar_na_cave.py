"""ENTRAR EM CAVE pela memória, a pedido do usuário, em 1 ou mais personagens.

É o "Enter Cave" da aba Caves do RaaskiBot 4.13 e do `CaveEnter` do FaustoBot:
manda `RequestIntoEctype:cave?id=N` ao ClientGate até o personagem sair da porta
(posição saltou) e PARA. Não é rotina de farm: não anda, não luta, não repete.

O QUE ESTE MÓDULO FAZ A MAIS que a fonte: se o NPC da porta está na lista de
entidades do cliente, ele fala com ele (`Interact`) antes do pedido, como a BC,
a HH e a PCP (`pedido_de_entrada`). Sem o NPC por perto o pedido sai assim
mesmo -- é o caso do usuário que já falou com ele à mão, que é o uso original.

CADÊNCIA E RECICLAGEM DO CHAT: a MESMA das rotinas do bot (usuário, 07/12/2026):
`pedido_de_entrada.PASSO_DA_DISPUTA` e a `Rajada` (N pedidos por quadro). Cada pedido recusado deixa
linhas vivas no chat do cliente (32 bits), e a 62/s isso o derrubou em 14/11/2026
(`docs/decisoes/hh.md`). No bot quem recicla é o `Zelador`; aqui não há
supervisor, então este laço chama `core/reciclagem_do_chat.reciclar` no começo e
a cada minuto, a mesma cadência do `Zelador`.

DEPENDÊNCIA CRUZADA: lê `core/dados_do_mundo.ENTRADAS_DE_CAVE` (NPC da porta) e
usa `get_gate` como `pedido_de_entrada`. Quem usa: `web_entrar_em_cave` (aba
Entrar em cave). NÃO usa `BotContext`, de propósito: roda com o bot parado.
Recebe a configuração global só para o ajuste temporário de FPS na Rajada.
"""
from __future__ import annotations

import logging
import threading
import time

from ..core import reciclagem_do_chat, vazamento_do_chat
from ..core.client_gate import get_gate
from ..core.dados_do_mundo import ENTRADAS_DE_CAVE
from ..core.lista_de_entidades import ler as ler_entidades
from ..core.memory import Memory
from .pedido_de_entrada import (
    PASSO_DA_DISPUTA,
    SEGUNDOS_ENTRE_INTERACTS,
    SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA,
    Rajada,
    _mb_do_cliente,
)

# A lista da aba Caves do RaaskiBot (nome e id do RequestIntoEctype), na mesma
# ordem. O id é a CENA da cave: todos têm entrada em `ENTRADAS_DE_CAVE`.
CAVES: tuple[tuple[str, int], ...] = (
    ("LC - Lotus Cave", 6), ("BV - Bamboo Valley", 19), ("SC - Snake Cave", 2),
    ("RC - Rattan Cave", 5), ("TC - Tide Cave", 7), ("HH - Happiness Hall", 3),
    ("ECC - Ease Cloud Cave", 20), ("MW - Murk Woods", 22),
    ("LW - Laurel Wonderland", 10), ("DS - Dark Stone Area", 23),
    ("FP - Fantasy Palace", 4), ("BC - Bewitcher Cave", 8),
    ("SSS - Seven Stars Stage", 13), ("SSC - Spider Catacomb", 15),
    ("SFC - Silver Fox Cave", 16), ("CWC - Chill Wind Cave", 18),
    ("PRS - Peacock River Sorrow Cave", 34), ("PL - Pirate Lair", 30),
    ("WP - West Palace", 44), ("MMC - Meteorolite Mountain", 73),
    ("SP - Saturn Palace", 74), ("PCP - Purple Cloud Palace", 45),
    ("DR - Devil Realm", 33),
)

SALTO_DA_ENTRADA = 50                # unidades: da porta para dentro salta centenas


class _Parou(Exception):
    """O usuário mandou parar no meio de uma chamada ao jogo."""


class _Ctx:
    """Contexto leve do ClientGate, com a config opcional da conta."""

    def __init__(self, parar: threading.Event, config=None) -> None:
        self._parar = parar
        self.config = config

    def raise_if_stopped(self) -> None:
        if self._parar.is_set():
            raise _Parou

    def tick(self, segundos: float) -> None:
        self.raise_if_stopped()
        time.sleep(segundos)


def ctx_livre() -> _Ctx:
    """Um `ctx` que nunca manda parar: para leituras avulsas pelo ClientGate."""
    return _Ctx(threading.Event())


def _falar_com_o_npc(gate, memoria: Memory, nomes: set[str], ctx: _Ctx) -> bool:
    """`Interact` no NPC da porta, se ele está na lista de entidades."""
    try:
        alvo = next((e for e in ler_entidades(memoria)
                     if not e.jogador and e.nome.strip() in nomes), None)
    except Exception:  # leitura que falha = sem NPC; o pedido segue assim mesmo
        return False
    return alvo is not None and gate.interact(alvo.id, ctx=ctx)[0]


class _Disputa:
    """O laço de UM personagem: pedido, conversa, reciclagem do chat e o log.

    O log sai em `blazes.<login>`, o mesmo logger das rotinas: aparece na aba Log
    ao vivo, filtrável por conta, e no arquivo de log da conta.
    """

    def __init__(self, pid: int, login: str, cave_id: int, memoria: Memory, gate,
                 ctx: _Ctx, parar: threading.Event, avisar) -> None:
        self.pid, self.cave_id, self.memoria, self.gate = pid, cave_id, memoria, gate
        self.ctx, self.parar, self.avisar = ctx, parar, avisar
        self.log = logging.getLogger(f"blazes.{login}")
        self.comando = f"RequestIntoEctype:cave?id={cave_id}"
        self._rajada = Rajada(self.comando, pid, self.log, f"cave {cave_id}")
        self.nomes = {e.npc_nome.strip() for e in ENTRADAS_DE_CAVE.get(cave_id, ())
                      if e.npc_nome.strip()}
        self.tentativas = 0
        self._janela = (time.monotonic(), 0)   # (começo da janela de medição, tentativas nela)
        self._ultimo_erro: str | None = None
        self._npc_visto: bool | None = None

    def _reciclar_o_chat(self) -> None:
        """O remédio do vazamento do chat, como o `Zelador` do bot (erro não derruba)."""
        try:
            vazamento_do_chat.cuidar(self.pid)
        except Exception as exc:
            self.log.warning("Conserto de memória do jogo falhou: %s", exc)
        try:
            linhas, feito = reciclagem_do_chat.reciclar(self.pid)
        except Exception as exc:  # o vigia não pode morrer calado
            self.log.warning("CHAT DO CLIENTE: conferência falhou: %s", exc)
            return
        if feito == "reciclagem pedida":
            self.log.info("CHAT DO CLIENTE: reciclagem pedida (%s linhas na lista)", linhas)
        elif linhas is None:
            self.log.warning("CHAT DO CLIENTE: %s", feito)

    def _falar(self) -> None:
        if not self.nomes:
            return
        achou = _falar_com_o_npc(self.gate, self.memoria, self.nomes, self.ctx)
        if achou != self._npc_visto:   # só a TROCA vai ao log, não a cada 10 s
            self._npc_visto = achou
            if achou:
                self.log.info("Entrar em cave: falei com o NPC da porta.")
            else:
                self.log.warning("Entrar em cave: o NPC da porta não está por perto (%s); "
                                 "mando só o pedido.", ", ".join(sorted(self.nomes)))

    def _pedir(self) -> None:
        enviados, erro = self._rajada.enviar(self.gate, ctx=self.ctx)
        primeira = self.tentativas == 0
        self.tentativas += max(enviados, 1)   # tentativas = pedidos que saíram
        if enviados:
            if primeira:
                self.log.info("Entrar em cave: ClientGate enviou %s", self.comando)
            self._ultimo_erro = None
        elif erro != "not ready":  # "not ready" = carregando; segue
            self.avisar("entrando", erro or "")
            if erro != self._ultimo_erro:   # um aviso por motivo, não por volta
                self.log.warning("Entrar em cave: o pedido não saiu (%s); sigo tentando.", erro)
            self._ultimo_erro = erro

    def _medir(self, agora: float) -> None:
        """A linha periódica: pedidos/s, tentativas e a memória do cliente parada."""
        comeco, antes = self._janela
        if agora - comeco < SEGUNDOS_ENTRE_LINHAS_DA_DISPUTA:
            return
        self.log.info("Entrar em cave/MEDIÇÃO: %.1f pedidos/s | %d tentativas | cliente %s MB",
                      (self.tentativas - antes) / (agora - comeco), self.tentativas,
                      _mb_do_cliente(self.pid))
        self._janela = (agora, self.tentativas)

    def _dentro(self, inicio: tuple[int, int]) -> bool:
        pos = self.memoria.position()
        return bool(pos and abs(pos[0] - inicio[0]) + abs(pos[1] - inicio[1]) >= SALTO_DA_ENTRADA)

    def rodar(self, nome_da_cave: str) -> tuple[str, str]:
        """Pede até entrar ou parar. Devolve `(estado, mensagem)` do desfecho."""
        inicio = self.memoria.position()
        if inicio is None:
            self.log.warning("Entrar em cave: o personagem está fora do jogo.")
            return "falhou", "personagem fora do jogo"
        comeco = time.monotonic()
        self.log.info("Entrar em cave: %s (cave %d): pedindo até entrar ou você parar.",
                      nome_da_cave, self.cave_id)
        conversou_em = reciclou_em = float("-inf")
        while not self.parar.is_set():
            agora = time.monotonic()
            if agora - reciclou_em >= reciclagem_do_chat.RECICLAR_O_CHAT_A_CADA:
                reciclou_em = agora
                self._reciclar_o_chat()
            if self._dentro(inicio):
                self.log.info("Entrar em cave: entrei em %s após %d tentativas (%.0f s).",
                              nome_da_cave, self.tentativas, agora - comeco)
                return "dentro", ""
            if agora - conversou_em >= SEGUNDOS_ENTRE_INTERACTS:
                conversou_em = agora
                self._falar()
            self._pedir()
            self._medir(agora)
            self.parar.wait(max(0.0, agora + PASSO_DA_DISPUTA - time.monotonic()))  # começo a começo
        self.log.info("Entrar em cave: parado após %d tentativas (%.0f s).",
                      self.tentativas, time.monotonic() - comeco)
        return "parado", ""


class EntradaEmCave:
    """As entradas em andamento: uma thread por personagem, um estado por chave (uid)."""

    def __init__(self) -> None:
        self._parar = threading.Event()
        self._threads: list[threading.Thread] = []
        self._estados: dict[str, dict[str, str]] = {}
        self.cave_id: int | None = None   # a da entrada em andamento (ou da última)

    def em_andamento(self) -> bool:
        return any(t.is_alive() for t in self._threads)

    def estado(self) -> dict[str, dict[str, str]]:
        return dict(self._estados)

    def parar(self) -> None:
        self._parar.set()

    def iniciar(self, cave_id: int, alvos: list[tuple[str, int, str]], config) -> None:
        """Uma thread por `(chave, pid, login)`. Chamar com a entrada anterior parada."""
        self._parar = threading.Event()
        self.cave_id = cave_id
        self._estados = {chave: {"estado": "entrando", "msg": ""} for chave, _, _ in alvos}
        self._threads = [
            threading.Thread(target=self._rodar,
                             args=(chave, pid, login, cave_id, config, self._parar),
                             daemon=True, name=f"entrar-na-cave-{pid}")
            for chave, pid, login in alvos]
        for thread in self._threads:
            thread.start()

    def _definir(self, chave: str, estado: str, msg: str = "") -> None:
        self._estados[chave] = {"estado": estado, "msg": msg}

    def _rodar(self, chave: str, pid: int, login: str, cave_id: int,
               config, parar: threading.Event) -> None:
        memoria = None
        log = logging.getLogger(f"blazes.{login}")
        try:
            memoria = Memory(pid)
            gate, erro = get_gate(pid)
            if gate is None:
                log.warning("Entrar em cave: ClientGate indisponível (%s).", erro)
                return self._definir(chave, "falhou", f"ClientGate indisponível ({erro})")
            disputa = _Disputa(pid, login, cave_id, memoria, gate, _Ctx(parar, config), parar,
                               lambda estado, msg: self._definir(chave, estado, msg))
            nome = next((n for n, i in CAVES if i == cave_id), f"cave {cave_id}")
            self._definir(chave, *disputa.rodar(nome))
        except _Parou:
            self._definir(chave, "parado")
            log.info("Entrar em cave: parado.")
        except Exception as exc:  # a thread nunca morre calada: a tela e o log mostram o motivo
            log.exception("Entrar em cave: falhou")
            self._definir(chave, "falhou", f"{type(exc).__name__}: {exc}")
        finally:
            if memoria is not None:
                memoria.close()


_ENTRADA = EntradaEmCave()


def entrada() -> EntradaEmCave:
    """A entrada única da interface (uma por vez: mesma tela, mesmo botão)."""
    return _ENTRADA

