"""O texto da janela de quest: a 3ª linha do texto rico de `layWorld.frmTaskEx`.

Porte de `QuestWindowReader.cs` do FaustoBot (engenharia reversa do RaaskiBot,
testado no jogo). Ao pegar a quest é o 1º requisito
("     Kill Hollow Demon Ghost 1"); na entrega, "Quest Reward".

    controle `layWorld.frmTaskEx.edtTest`: std::string do nome (tamanho 26) e,
        0x2A4 depois, o ponteiro do documento (vtable 0x00ED77AC).
    documento: +0xC cabeça da lista circular de linhas.
    linha: +0 próxima, +0x10 cabeça dos itens, +0x14 quantidade.
    item: +0 próximo, +0x18 std::string (+0x10 tamanho, +0x14 capacidade).

O controle existe desde o login e não muda de lugar: o endereço é procurado uma
vez por cliente e guardado. Só lê.
"""
from __future__ import annotations

import re
import struct

CONTROLE = b"layWorld.frmTaskEx.edtTest"
CAMPO_DO_DOCUMENTO = 0x2A4
VTABLE_DO_DOCUMENTO = 0x00ED77AC
MAX_TEXTO = 50
MAX_STD_STRING = 512
MAX_NOMES = 50  # teto do `Scan` do FaustoBot
FIM_DA_VARREDURA = 0xFFFF0000  # o cliente usa até 4 GB (LAA)

# ponytail: por PID, como o FaustoBot; PID reciclado por outro client.exe fica
# com o endereço velho até o bot reabrir. Passar a guardar no `Memory` se aparecer.
_campos: dict[int, int] = {}


def linha_de_requisitos(memoria) -> str | None:
    """A 3ª linha (até 50 caracteres). `None` = janela não achada; "" = faltou linha ou item."""
    campo = _campos.get(memoria.pid)
    if campo is None:
        campo = _achar_o_campo(memoria)
        if campo is None:
            return None
        _campos[memoria.pid] = campo
    ler = memoria.read_uint
    doc = ler(campo)
    if doc is None or ler(doc) != VTABLE_DO_DOCUMENTO:
        return None
    cabeca = ler(doc + 0xC)
    if cabeca is None:
        return None
    linha = cabeca
    for _ in range(3):
        proxima = ler(linha)
        if proxima is None or proxima == cabeca:
            return ""
        linha = proxima
    itens = ler(linha + 0x10)
    item = ler(itens) if itens is not None else None
    if not ler(linha + 0x14) or item is None:
        return ""
    return _std_string(memoria, item + 0x18)[:MAX_TEXTO]


def _achar_o_campo(memoria) -> int | None:
    """O campo do documento, ou `None` (janela nunca aberta: tenta de novo na próxima).

    Uma varredura só para os ponteiros, em vez de uma por nome achado como no
    FaustoBot: cada varredura em Python custa segundos, e o resultado é o mesmo.
    """
    varrer = memoria.pm.pattern_scan_all
    try:
        achados = varrer(re.escape(CONTROLE + b"\0"), return_multiple=True)
        nomes = [n for n in achados if n < FIM_DA_VARREDURA][:MAX_NOMES]
        if not nomes:
            return None
        padrao = b"|".join(re.escape(struct.pack("<I", n)) for n in nomes)
        donos = varrer(padrao, return_multiple=True)
    except Exception:
        return None
    for dono in donos:
        if dono % 4 or memoria.read_uint(dono + 0x10) != len(CONTROLE):
            continue
        doc = memoria.read_uint(dono + CAMPO_DO_DOCUMENTO)
        if doc is not None and memoria.read_uint(doc) == VTABLE_DO_DOCUMENTO:
            return dono + CAMPO_DO_DOCUMENTO
    return None


def _std_string(memoria, em: int) -> str:
    tamanho = memoria.read_uint(em + 0x10)
    capacidade = memoria.read_uint(em + 0x14)
    if tamanho is None or tamanho > MAX_STD_STRING or capacidade is None:
        return ""
    dados = (memoria.read_uint(em) or 0) if capacidade >= 16 else em
    if not tamanho or not dados:
        return ""
    try:
        bruto = memoria.pm.read_bytes(dados, tamanho)
    except Exception:
        return ""
    return bruto.decode("latin-1").rstrip("\r\n")
