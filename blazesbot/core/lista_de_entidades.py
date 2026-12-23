"""A lista de entidades do GERENCIADOR do jogo: todo personagem, mob, NPC e pet carregado.

Leitor do FaustoBot (`EntityListReader.cs`, engenharia reversa do RaaskiBot),
conferido no nosso cliente em 07/11/2026 com a sonda `entidades` da skill
`live-game-test`: 17 entidades contra 12 do `Memory.entidades_vivas` no mesmo
instante; vtable, "sou eu" e dono do pet certos. Ver `docs/decisoes/hh.md`
(seção do `+0x80C`).

    [client+0xD44BEC] = gerenciador; +0x160 cabeça da lista circular.
    nó: +0 próximo, +8 id, +0xC endereço da entidade.
    entidade: +0 vtable (0xE8C0D4 jogador, 0xE9FE44 NPC/mob/pet/fada),
              +0xC bit0 = sou eu, +0xBC nome (std::string MSVC: tamanho em
              +0xCC, capacidade em +0xD0; capacidade >= 16 = ponteiro),
              +0x810/+0x814 x/y (float, dividir por 20), +0x3B8 hp,
              +0xDC base, +0xE0 buff, +0xE4 % (uint16), +0xFAC dono do pet,
              +0xF4 classe (int), +0x3C4 nível (uint16).

Só lê. Nunca levanta: leitura que falha devolve lista vazia.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

GERENCIADOR = 0x00400000 + 0xD44BEC
CABECA_DA_LISTA = 0x160
VTABLE_JOGADOR = 0xE8C0D4
VTABLE_NPC = 0xE9FE44
LIMITE_DE_NOS = 4096
BYTES_DA_ENTIDADE = 0xFB0  # cobre até o dono do pet (+0xFAC)
ESCALA_DA_POSICAO = 20.0


@dataclass(frozen=True)
class Entidade:
    id: int
    endereco: int
    jogador: bool
    eu: bool
    nome: str
    x: int
    y: int
    hp_pct: int | None
    dono: int
    classe: int
    nivel: int

    @property
    def mob(self) -> bool:
        """NPC sem dono e com nome: mob, NPC de cidade ou boss (pet e fada têm dono)."""
        return not self.jogador and not self.dono and bool(self.nome.strip())


def _nome(ler, e: bytes) -> str:
    tam, cap = struct.unpack_from("<ii", e, 0xCC)
    if not 0 < tam <= 64 or cap < tam:
        return ""
    bruto = ler(struct.unpack_from("<I", e, 0xBC)[0], tam) if cap >= 16 else e[0xBC:0xBC + tam]
    return bruto.decode("latin-1", "replace")


def ler(memoria) -> list[Entidade]:
    """Todas as entidades da lista do gerenciador. `memoria` é um `core.memory.Memory`."""
    try:
        ler_bytes = memoria.pm.read_bytes
        gerente = memoria.read_uint(GERENCIADOR)
        cabeca = memoria.read_uint(gerente + CABECA_DA_LISTA) if gerente and gerente >= 0x10000 else None
        if not cabeca or cabeca < 0x10000:
            return []
        saida, no = [], memoria.read_uint(cabeca) or cabeca
        for _ in range(LIMITE_DE_NOS):
            if no == cabeca or no < 0x10000:
                break
            prox, ident, end = struct.unpack_from("<I4xII", ler_bytes(no, 0x10))
            if end >= 0x10000:
                e = ler_bytes(end, BYTES_DA_ENTIDADE)
                vt, flags = struct.unpack_from("<I8xI", e)
                if vt in (VTABLE_JOGADOR, VTABLE_NPC):
                    x, y = struct.unpack_from("<ff", e, 0x810)
                    hp = struct.unpack_from("<i", e, 0x3B8)[0]
                    base, buff = struct.unpack_from("<ii", e, 0xDC)
                    maximo = int(struct.unpack_from("<H", e, 0xE4)[0] / 100 * (base + buff))
                    saida.append(Entidade(
                        ident, end, vt == VTABLE_JOGADOR, bool(flags & 1), _nome(ler_bytes, e),
                        int(x / ESCALA_DA_POSICAO), int(y / ESCALA_DA_POSICAO),
                        int(hp * 100 / maximo) if maximo > 0 else None,
                        struct.unpack_from("<I", e, 0xFAC)[0],
                        struct.unpack_from("<i", e, 0xF4)[0],
                        struct.unpack_from("<H", e, 0x3C4)[0]))
            no = prox
        return saida
    except Exception:
        return []


def jogadores(memoria) -> dict[str, Entidade]:
    """Os jogadores carregados, pelo nome em minúsculas. Vazio = leitura falhou.

    DEPENDÊNCIA CRUZADA (16/11/2026): a Fada (`bot/fada_montagem`, quem está ao
    alcance da cura) e a Hollow (`luta_de_cave._companheiros`, quem está perto)
    perguntam a mesma coisa. Mexer aqui mexe nas duas.
    """
    return {e.nome.lower(): e for e in ler(memoria) if e.jogador and e.nome}


def por_id(memoria, ident: int) -> Entidade | None:
    """A entidade com esse id, ou `None` (id 0 = nenhuma). Lê a lista inteira a cada chamada."""
    return next((e for e in ler(memoria) if e.id == ident), None) if ident else None
