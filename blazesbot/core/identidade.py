"""A IDENTIDADE DO PERSONAGEM: a classe (memória) e o retrato do HUD (tela).

Sobre o JOGO, não sobre ecossistema: por isso mora no `core/`. Quem usa:
`bot/chegada_ao_mundo.anotar_a_identidade` (grava na chegada ao mundo) e
`web_app.contas` (manda para o painel da conta).

  * CLASSE: `Memory.classe()` (`+0xF4`, `docs/PONTEIROS.md`, jog-14). As 5
    classes do jogo estão em `docs/REGRAS-DO-JOGO.md`, "Classes e Super Skill".
    A classe NÃO diz o papel: uma Fairy pode jogar como dano (usuário,
    24/11/2026), e quem diz "só cura" continua sendo a opção `fada` da conta.
  * RETRATO: o círculo do canto superior esquerdo do HUD, recortado do quadro
    da janela, com o selo de nível e o ícone verde apagados (inpaint) e o fundo
    transparente. Medida do FaustoBot (`Vision/Portrait.cs`): centro (47, 46),
    raio 27, preso ao canto de cima à esquerda -- a interface do jogo não escala.
    Quadro preto (janela minimizada) não grava: fica o último retrato bom.

LEVE DE PROPÓSITO: o `web_app` importa isto no topo, e a abertura do app não
pode carregar cv2/numpy (`tests/test_abertura_leve.py`); eles entram só no
recorte. Por isso as constantes de classe moram aqui, e não em `core/memory.py`.
"""
from __future__ import annotations

import base64
from pathlib import Path

from .coords import Anchor, _from_base
from .raiz import raiz_do_bot

# `Memory.classe()`: a numeração do RaaskiBot (`PlayerReader.cs`); 1 e 5 não existem.
CLASSE_FAIRY, CLASSE_ASSASSIN, CLASSE_WIZARD, CLASSE_TAMER, CLASSE_MONK = 2, 3, 4, 6, 7
NOMES_DAS_CLASSES = {
    CLASSE_FAIRY: "Fairy",
    CLASSE_ASSASSIN: "Assassin",
    CLASSE_WIZARD: "Wizard",
    CLASSE_TAMER: "Tamer",
    CLASSE_MONK: "Monk",
}
# As classes que não usam mana (sem poção de mana nem AoE por mana). Subiu do
# `hollow/combate.py` em 05/12/2026: a função Damage (`bot/damage/`) pergunta o mesmo.
CLASSES_SEM_MANA = (CLASSE_ASSASSIN, CLASSE_MONK)

CENTRO_DO_RETRATO = _from_base(47, 46, Anchor.TOP_LEFT)
RAIO_DO_RETRATO = 27
# Selo de nível (embaixo à esquerda) e ícone verde (em cima à esquerda), que
# invadem o círculo: (x, y, raio) na janela, apagados com o que está em volta.
SOBREPOSTOS = (_from_base(22, 70, Anchor.TOP_LEFT), _from_base(19, 19, Anchor.TOP_LEFT))
RAIO_DOS_SOBREPOSTOS = 11
# Retrato mais escuro que isto (soma das médias B+G+R) é quadro sem jogo. Este,
# os sobrepostos e o raio do inpaint são os do `Portrait.cs` do FaustoBot;
# conferido nas 10 janelas abertas em 24/11/2026 (todas deram o rosto limpo).
BRILHO_MINIMO = 30
RAIO_DO_INPAINT = 4


def nome_da_classe(classe: int | None) -> str:
    """"Wizard", "Fairy"...; "" sem leitura ou número fora das 5 classes."""
    return NOMES_DAS_CLASSES.get(classe or 0, "")


def recortar_o_retrato(quadro) -> bytes | None:
    """PNG (BGRA, fundo transparente) do retrato, ou None se o quadro não serve."""
    import cv2
    import numpy as np

    from .vision import frame_is_blank

    if frame_is_blank(quadro):
        return None
    altura, largura = quadro.shape[:2]
    cx, cy = CENTRO_DO_RETRATO.at(largura, altura)
    r = RAIO_DO_RETRATO
    if cx < r or cy < r or cx + r > largura or cy + r > altura:
        return None
    rosto = quadro[cy - r:cy + r, cx - r:cx + r].copy()
    if sum(cv2.mean(rosto)[:3]) < BRILHO_MINIMO:
        return None
    buracos = np.zeros(rosto.shape[:2], np.uint8)
    for ponto in SOBREPOSTOS:
        x, y = ponto.at(largura, altura)
        cv2.circle(buracos, (x - cx + r, y - cy + r), RAIO_DOS_SOBREPOSTOS, 255, -1)
    rosto = cv2.inpaint(rosto, buracos, RAIO_DO_INPAINT, cv2.INPAINT_TELEA)
    mascara = np.zeros(rosto.shape[:2], np.uint8)
    cv2.circle(mascara, (r, r), r, 255, -1, cv2.LINE_AA)
    bgra = np.dstack([rosto, mascara])
    ok, png = cv2.imencode(".png", bgra)
    return png.tobytes() if ok else None


def arquivo_do_retrato(uid: str) -> Path:
    """`data/retratos/<uid>.png`, ao lado do `.exe` quando empacotado."""
    return raiz_do_bot() / "data" / "retratos" / f"{uid}.png"


def gravar_o_retrato(uid: str, png: bytes) -> None:
    destino = arquivo_do_retrato(uid)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_suffix(".tmp")
    temporario.write_bytes(png)
    temporario.replace(destino)


def versao_do_retrato(uid: str) -> int:
    """Quando o retrato foi gravado (ms), 0 sem retrato: a tela recarrega ao mudar."""
    try:
        return arquivo_do_retrato(uid).stat().st_mtime_ns // 1_000_000
    except OSError:
        return 0


def retrato_embutido(uid: str) -> str:
    """`data:image/png;base64,...` para a tela, ou "" sem retrato gravado."""
    try:
        dados = arquivo_do_retrato(uid).read_bytes()
    except OSError:
        return ""
    return "data:image/png;base64," + base64.b64encode(dados).decode()


def para_a_tela(conta) -> dict:
    """O que o painel da conta mostra: a classe, o retrato e a versão dele."""
    uid = conta.garantir_uid()
    return {"classe": nome_da_classe(conta.classe), "retrato": retrato_embutido(uid),
            "retrato_v": versao_do_retrato(uid),
            # A aba e o selo "Fada" só aparecem para a Fairy lida da memória (01/12/2026).
            "e_fairy": conta.classe == CLASSE_FAIRY}
