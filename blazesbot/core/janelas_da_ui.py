"""AS JANELAS DA INTERFACE DO JOGO, pela MEMÓRIA — sem tela, fonte nem resolução.

Medido ao vivo em 8 clientes (21-23/10/2026). Cada janela e cada controle da
interface é um objeto no heap com o NOME do layout em +0x20C (ponteiro para um
texto como "layWorld.frmWorldMapEx", "layWorld.frmSaleShopEx.btSell"); ~7.400 por
cliente. Janela de 1º nível ("layX.frmY") tem vtable 0xF33CC4 e, em +0x33C, um
relógio (GetTickCount) que só anda enquanto ela é DESENHADA: atraso -2 a 66 ms na
tela, >= 643 ms 0,6 s depois de fechar. Os controles filhos (botões 0xF336C4,
rótulos 0xF33B34...) NÃO têm esse relógio. Em +0x27C, o retângulo (esquerda,
cima, direita, baixo) em coordenadas do cliente — conferido no mapa grande (o
rodapé casou dentro dele); o clique pelo centro dele ainda NÃO foi provado.

Reprovados: o bit 0 de +0x240 (pisca com a janela aberta), +0x8 (sobrepõe) e
o ponteiro estático 0x12CE3D8 (é a última janela FOCADA, não a de cima: fica
apontando para a bolsa depois de ela fechar). Janela que nasce só quando
aparece (a caixa do item precioso, p. ex.) não existe antes — achar de novo.

DEPENDÊNCIA CRUZADA: nasceu em `core/mapa_grande.py` (mapa aberto/fechado) e
subiu para a venda e a entrada da cave da BC (prova do que está na frente).
"""
from __future__ import annotations

import ctypes
import re
import struct

import numpy as np

from .client_gate import USE_FAUSTO_LOGIC, get_gate
from .memory import regioes_privadas

VTABLE_DA_JANELA = 0xF33CC4
CAMPO_DO_NOME = 0x20C
CAMPO_DO_RELOGIO = 0x33C
ATRASO_DE_JANELA_VISIVEL_MS = 300
_PRIMEIRO_NIVEL = re.compile(rb"lay[A-Za-z]+\.[A-Za-z0-9_]+\x00")

_GetTickCount = ctypes.windll.kernel32.GetTickCount
_GetTickCount.restype = ctypes.c_uint32


def heap(memoria):
    """(início, bytes) de cada região do heap privado; a que não lê é pulada."""
    for inicio, fim in regioes_privadas(memoria.pm.process_handle):
        try:
            yield inicio, memoria.pm.read_bytes(inicio, fim - inicio)
        except Exception:
            continue


def vtable(memoria, objeto: int) -> int | None:
    try:
        return struct.unpack("<I", memoria.pm.read_bytes(objeto, 4))[0]
    except Exception:
        return None


def _objetos_dos_textos(memoria, textos: dict[int, str]) -> dict[int, str]:
    """Os objetos de janela de 1º nível cujo +0x20C aponta para um dos textos."""
    if not textos:
        return {}
    alvos = np.array(sorted(textos), dtype=np.uint32)
    achados = {}
    for inicio, bruto in heap(memoria):
        v = np.frombuffer(bruto, dtype="<u4", count=len(bruto) // 4)
        for k in np.nonzero(np.isin(v, alvos))[0]:
            objeto = inicio + int(k) * 4 - CAMPO_DO_NOME
            if vtable(memoria, objeto) == VTABLE_DA_JANELA:
                achados[objeto] = textos[int(v[k])]
    return achados


def achar(memoria, nome: str) -> int | None:
    """O objeto da janela `nome`. ~1,5-3 s (2 passadas no heap): guarde-o."""
    alvo = nome.encode() + b"\x00"
    textos = {}
    for inicio, bruto in heap(memoria):
        achado = bruto.find(alvo)
        while achado >= 0:
            textos[inicio + achado] = nome
            achado = bruto.find(alvo, achado + 1)
    return next(iter(_objetos_dos_textos(memoria, textos)), None)


def visivel(memoria, objeto: int) -> bool | None:
    """A janela está sendo desenhada? `None` = leitura falhou."""
    try:
        relogio = struct.unpack("<I", memoria.pm.read_bytes(objeto + CAMPO_DO_RELOGIO, 4))[0]
    except Exception:
        return None
    atraso = ((_GetTickCount() - relogio + 2**31) % 2**32) - 2**31   # com sinal: o jogo adianta 1-2 ms
    return atraso <= ATRASO_DE_JANELA_VISIVEL_MS


def janelas_visiveis(memoria) -> list[str]:
    """Os nomes das janelas de 1º nível NA TELA agora. ~2 s (varre o heap) — é
    para o diagnóstico de quem travou, não para o laço quente."""
    textos = {}
    for inicio, bruto in heap(memoria):
        for casou in _PRIMEIRO_NIVEL.finditer(bruto):
            textos[inicio + casou.start()] = casou.group()[:-1].decode("latin-1")
    objetos = _objetos_dos_textos(memoria, textos)
    return sorted({nome for objeto, nome in objetos.items() if visivel(memoria, objeto)})


# PELO JOGO (30/11/2026): o próprio Lua da interface diz se a janela está na
# tela, sem varrer o heap nem capturar: `uiGetglobal(nome):getVisible()`
# (`docs/LUA-DO-CLIENTE.md`; medido com `:Show()`/`:Hide()` em seis janelas da
# conta16 e com a tecla da bolsa). Responde com o cliente minimizado.
_NOME_DE_JANELA = re.compile(r"lay[A-Za-z]+(\.[A-Za-z0-9_]+)+")


def visivel_pelo_jogo(ctx, nome: str) -> bool | None:
    """A janela `nome` ("layWorld.frmItemEx") está na tela? None = sem leitura."""
    if not _NOME_DE_JANELA.fullmatch(nome):
        raise ValueError(f"nome de janela inválido: {nome!r}")   # vira código Lua
    gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
    if gate is None:
        return None
    valor, _erro = gate.lua_value(
        f'(function() local w = uiGetglobal("{nome}") return w and w:getVisible() end)()',
        ctx=ctx)
    return {"true": True, "false": False}.get(valor or "")
