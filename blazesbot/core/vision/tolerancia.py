"""
Casamento por TOLERÂNCIA DE COR -- a métrica do RaaskiBot, portada para medir.

=======================================================================
ISTO SÓ MEDE. NINGUÉM DECIDE NADA COM ISTO (ainda).
=======================================================================

De onde veio (engenharia reversa estática do `RaaskiBot.exe`, 24/10/2026;
relatório em `D:\\Versoes do Bot\\RaaskiBot\\Descobertas\\RaaskiBot_area_visao.md`):
`FUN_0053cb2c`, o casador que TODA busca por imagem do RaaskiBot usa. Não é
OpenCV, não binariza, não usa Canny nem escala de cinza: é pixel a pixel, em
cor, com uma tolerância fixa por canal.

    pixel casa  <=>  |dB| <= 32 e |dG| <= 32 e |dR| <= 32
    nota        =    pixels que casam / pixels OPACOS do modelo
    aceito      <=>  nota >= limiar          (0.9 no nome do alvo, 0.99 no
                                              "Dead Target", 0.85 no login)

Três detalhes do binário vieram junto porque são o que torna a métrica barata:

  * **pixel-âncora** -- o 1º pixel opaco do modelo (ordem raster). Só vira
    candidata a posição em que esse pixel já casa; o resto da tela nem é olhado;
  * **desistência cedo** -- o binário aborta a posição quando os erros passam de
    `(1 - limiar) * largura * altura`. Aqui a conta é vetorizada e a nota sai
    inteira de uma vez (é o que o instrumento precisa), então não há o que abortar;
  * **máscara por alfa** -- pixel com alfa < 50 não conta. NENHUM dos 377 modelos
    do RaaskiBot usa (todos têm alfa 255), mas um PNG com transparência ganha
    a máscara de graça.

O que NÃO veio, de propósito, porque é defeito lá:

  * o binário devolve o PRIMEIRO acerto em ordem raster, não o melhor -- aqui
    sai o de maior nota ENTRE AS POSIÇÕES EM QUE A ÂNCORA CASA (como no
    binário: posição com a âncora fora da tolerância nem é avaliada). Medido em
    24/10/2026 que isso não enviesa a reprovação: no pico do ccoeff, sem
    âncora, a nota também fica abaixo de 0,9 (`state_in_world_bar` 0,52 em
    17/17 quadros, `dialogo_seta_baixo` 0,48-0,84 em 36/36);
  * os limiares dele são FRAÇÃO DE PIXELS, não correlação. Nunca reaproveite
    0.9/0.99 como limiar de `TM_CCOEFF_NORMED`, nem o contrário.

=======================================================================
POR QUE NÃO SUBSTITUI O `find_template`
=======================================================================

O `TM_CCOEFF_NORMED` em cinza do `templates.py` subtrai a média e normaliza:
não liga para brilho deslocado, que é o que a janela TRANSLÚCIDA do jogo faz
com o que está atrás dela. A tolerância absoluta de 32 quebra exatamente aí.
Onde ela pode ganhar é no modelo LISO (pouca variância), em que a correlação
fica mal definida -- e as barras lisas do alvo já são lidas por cor em
`barra.py`. Antes de qualquer chamador usar isto para decidir, a medição
(`python -m blazesbot.tools.comparar_tolerancia`) tem de mostrar margem maior
que a do `find_template` NO MESMO modelo e nos MESMOS quadros.
"""
from __future__ import annotations

import numpy as np

# |dB|, |dG|, |dR| <= 32 -- o `< 0x21` de `FUN_0053cb2c`.
TOLERANCIA_POR_CANAL = 32

# Alfa abaixo disto é transparente. O binário usa 0x33 para escolher a âncora e
# 0x32 para contar; a diferença de 1 nível não muda nada em modelo real.
ALFA_MINIMO = 50

# Posições candidatas verificadas por vez: um bloco ocupa
# BLOCO * altura * largura * 3 bytes (modelo de 40x45 -> ~2,7 MB).
BLOCO_DE_CANDIDATAS = 512


def _separar_mascara(modelo: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(BGR int16, máscara booleana dos pixels opacos)."""
    if modelo.dtype != np.uint8:
        # PNG de 16 bits passaria de 32767 no int16 e casaria errado calado.
        raise ValueError(f"casar_por_tolerancia exige modelo uint8 (recebi {modelo.dtype}).")
    if modelo.ndim == 3 and modelo.shape[2] == 4:
        return modelo[..., :3].astype(np.int16), modelo[..., 3] >= ALFA_MINIMO
    if modelo.ndim != 3 or modelo.shape[2] != 3:
        raise ValueError("casar_por_tolerancia exige modelo BGR ou BGRA "
                         f"(recebi shape {modelo.shape}); carregue em cor.")
    return modelo.astype(np.int16), np.ones(modelo.shape[:2], bool)


def casar_por_tolerancia(
    quadro: np.ndarray | None,
    modelo: np.ndarray | None,
    regiao: tuple[int, int, int, int] | None = None,
    tolerancia: int = TOLERANCIA_POR_CANAL,
) -> tuple[int, int, float] | None:
    """O MELHOR casamento: `(centro_x, centro_y, nota)` no quadro original.

    `nota` vai de 0 a 1 (fração dos pixels opacos dentro da tolerância).
    `None` = não deu para medir: entrada vazia, modelo maior que a região,
    modelo sem pixel opaco, ou nenhuma posição em que nem a âncora casa -- que
    é "nota 0", e o instrumento precisa distinguir isso de "não medi", por isso
    o último caso devolve `(…, 0.0)` no canto da região.

    `regiao` = (x, y, w, h), como no `find_template`.
    """
    if quadro is None or modelo is None:
        return None
    cor, opaco = _separar_mascara(modelo)
    if not opaco.any():
        return None

    off_x, off_y = 0, 0
    if regiao:
        rx, ry, rw, rh = regiao
        quadro = quadro[ry:ry + rh, rx:rx + rw]
        off_x, off_y = rx, ry
    if quadro.ndim != 3 or quadro.shape[2] < 3:
        raise ValueError("casar_por_tolerancia exige quadro BGR.")
    cena = quadro[..., :3].astype(np.int16)

    th, tw = opaco.shape
    if cena.shape[0] < th or cena.shape[1] < tw:
        return None
    vy, vx = cena.shape[0] - th + 1, cena.shape[1] - tw + 1

    # Âncora: o 1º pixel opaco em ordem raster, como no binário.
    ay, ax = np.argwhere(opaco)[0]
    faixa = cena[ay:ay + vy, ax:ax + vx]
    casa_ancora = (np.abs(faixa - cor[ay, ax]) <= tolerancia).all(axis=2)
    ys, xs = np.nonzero(casa_ancora)
    if ys.size == 0:
        return (off_x + tw // 2, off_y + th // 2, 0.0)

    janelas = np.lib.stride_tricks.sliding_window_view(cena, (th, tw, 3))[..., 0, :, :, :]
    total = int(opaco.sum())
    melhor = (-1.0, 0, 0)
    for i in range(0, ys.size, BLOCO_DE_CANDIDATAS):
        by, bx = ys[i:i + BLOCO_DE_CANDIDATAS], xs[i:i + BLOCO_DE_CANDIDATAS]
        dentro = (np.abs(janelas[by, bx] - cor) <= tolerancia).all(axis=3)
        notas = (dentro & opaco).sum(axis=(1, 2)) / total
        k = int(notas.argmax())
        if notas[k] > melhor[0]:
            melhor = (float(notas[k]), int(bx[k]), int(by[k]))

    nota, x, y = melhor
    return (off_x + x + tw // 2, off_y + y + th // 2, nota)


if __name__ == "__main__":
    # Autoconferência: o modelo recortado do próprio quadro casa com nota 1 no
    # lugar certo; com brilho +40 (fora da tolerância) a nota despenca; a
    # máscara de alfa ignora o miolo trocado.
    rng = np.random.default_rng(7)
    q = rng.integers(0, 256, (120, 200, 3), dtype=np.uint8)
    m = q[30:60, 50:90].copy()
    cx, cy, n = casar_por_tolerancia(q, m)
    assert (cx, cy, n) == (70, 45, 1.0), (cx, cy, n)
    claro = np.clip(q.astype(int) + 40, 0, 255).astype(np.uint8)
    assert casar_por_tolerancia(claro, m)[2] < 0.5
    bgra = np.dstack([m, np.full(m.shape[:2], 255, np.uint8)])
    bgra[10:20, 10:30, :3] = 0
    bgra[10:20, 10:30, 3] = 0
    assert casar_por_tolerancia(q, bgra) == (70, 45, 1.0)
    assert casar_por_tolerancia(q, m, regiao=(40, 20, 70, 50))[:2] == (70, 45)
    print("ok")
