"""Como o Windows está desenhando o texto: sem suavização, padrão ou ClearType.

POR QUE ISTO EXISTE (19/10/2026): o jogo desenha o texto com a fonte do
Windows, e a aparência das letras muda com a configuração do usuário. Os
modelos de texto do bot foram recortados com a suavização PADRÃO (tons de
cinza, sem franja colorida -- medido nos recortes de fábrica). No PC de um
amigo a suavização foi DESLIGADA em 17/10 (~19h) e o nome do servidor, o
"Connection succeed." e a caixa do nick deixaram de casar; depois de
"reativar", o relato foi de que continuou falhando -- e o ClearType é um
TERCEIRO desenho, diferente dos dois.

Medido no mesmo dia: binarizar (Otsu), desfocar ou endurecer o modelo NÃO
transforma uma aparência na outra (o Windows desenha OUTRA forma de letra, não
outro tom) e piora a margem entre "está na tela" e "não está". O que funciona
é ter o modelo de cada aparência (`vision.VARIANTES_DE_FONTE`). Esta linha no
log diz em qual aparência cada sessão rodou, e qual modelo falta.

DEPENDÊNCIA CRUZADA: chamado no início da sessão (`bot/gerente.py`). Só lê.
"""
from __future__ import annotations

import ctypes

SPI_GETFONTSMOOTHING = 0x004A
SPI_GETFONTSMOOTHINGTYPE = 0x200A
FE_FONTSMOOTHINGCLEARTYPE = 2


def suavizacao_de_fonte() -> str:
    """'desligada', 'padrão (tons de cinza)', 'ClearType' ou 'desconhecida'."""
    try:
        ligada = ctypes.c_int(0)
        if not ctypes.windll.user32.SystemParametersInfoW(
                SPI_GETFONTSMOOTHING, 0, ctypes.byref(ligada), 0):
            return "desconhecida"
        if not ligada.value:
            return "desligada"
        tipo = ctypes.c_uint(0)
        if not ctypes.windll.user32.SystemParametersInfoW(
                SPI_GETFONTSMOOTHINGTYPE, 0, ctypes.byref(tipo), 0):
            return "ligada (tipo desconhecido)"
        if tipo.value == FE_FONTSMOOTHINGCLEARTYPE:
            return "ClearType"
        return "padrão (tons de cinza)"
    except Exception:
        return "desconhecida"


__all__ = ["suavizacao_de_fonte"]
