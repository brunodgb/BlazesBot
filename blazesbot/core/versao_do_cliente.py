"""O client.exe aberto é o que os endereços fixos conhecem? Só AVISA, nunca para nada.

Os endereços de `core/memory.py` (`PLAYER_BASE`, `ADDR_TARGET_ID`...) valem para UM
client.exe: o de 13.127.680 bytes da instalação oficial. Atualização do jogo muda
tudo de lugar, e a leitura não falha: lê lixo, calada (o caso do `+0x60` no AGENTS.md).
O ClientGate já recusa injetar sem assinatura; a leitura de memória não tinha essa
trava. Ideia do WBOT (`qual_client`: perfis com bytes esperados que recusam o patch),
P7 do plano de 07/12/2026.

Confere três coisas na memória do processo, sem tocar no disco:
  * o carimbo de compilação do cabeçalho PE (identifica a build);
  * o tamanho da imagem;
  * os primeiros 8 bytes do tratador da tecla X (`0x877500`), código que lê
    `PLAYER_BASE` -- se mudou de lugar, os endereços fixos também mudaram.

`True` = é o cliente conhecido; `False` = outro (o aviso sai no log); `None` = não
deu para ler (cliente fechando): não avisa nada.
"""
from __future__ import annotations

from .memory import IMAGE_BASE

CONFERIR_A_VERSAO = True

# Medidos no client.exe de 13.127.680 bytes (07/12/2026).
CARIMBO_CONHECIDO = 0x6A8D52AE
TAMANHO_DA_IMAGEM = 0x00F1A000
# `cmp dword [esp+4], 2; push esi; je ...`: começo do tratador SitOrStand.
CODIGO_CONHECIDO = {IMAGE_BASE + 0x00477500: (0x0424_7C83, 0x840F_5602)}


def diferencas(memoria) -> list[str] | None:
    """O que não bate com o cliente conhecido (`[]` = tudo bate; `None` = não li)."""
    pe = memoria.read_uint(IMAGE_BASE + 0x3C)
    if pe is None:
        return None
    lidos = {"carimbo": (memoria.read_uint(IMAGE_BASE + pe + 8), CARIMBO_CONHECIDO),
             "tamanho da imagem": (memoria.read_uint(IMAGE_BASE + pe + 0x50), TAMANHO_DA_IMAGEM)}
    for endereco, (a, b) in CODIGO_CONHECIDO.items():
        lidos[f"código em {endereco:#x}"] = (
            (memoria.read_uint(endereco), memoria.read_uint(endereco + 4)), (a, b))
    if any(v is None or (isinstance(v, tuple) and None in v) for v, _ in lidos.values()):
        return None
    return [f"{nome} {_hex(v)} (esperado {_hex(e)})" for nome, (v, e) in lidos.items() if v != e]


def conferir(memoria, log) -> bool | None:
    """Confere e avisa uma vez no log da conta. Quem chama não decide nada com isso."""
    if not CONFERIR_A_VERSAO:
        return None
    erros = diferencas(memoria)
    if erros:
        log.warning("Este client.exe não é o que o bot conhece (%s). Leituras da memória "
                    "podem sair erradas sem aviso: confira se o jogo foi atualizado.",
                    "; ".join(erros))
    return None if erros is None else not erros


def _hex(valor) -> str:
    return "/".join(f"{v:#x}" for v in valor) if isinstance(valor, tuple) else f"{valor:#x}"


class _Falsa:
    def __init__(self, mem: dict[int, int]) -> None:
        self.mem = mem

    def read_uint(self, endereco: int) -> int | None:
        return self.mem.get(endereco)


_OK = {IMAGE_BASE + 0x3C: 0x120, IMAGE_BASE + 0x128: CARIMBO_CONHECIDO,
       IMAGE_BASE + 0x170: TAMANHO_DA_IMAGEM, IMAGE_BASE + 0x477500: 0x0424_7C83,
       IMAGE_BASE + 0x477504: 0x840F_5602}
assert diferencas(_Falsa(_OK)) == []
assert diferencas(_Falsa({**_OK, IMAGE_BASE + 0x128: 1})) == [
    f"carimbo 0x1 (esperado {CARIMBO_CONHECIDO:#x})"]
assert diferencas(_Falsa({})) is None
