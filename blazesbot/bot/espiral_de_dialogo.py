"""A ESPIRAL de clique direito em volta de um NPC, e o link do diálogo.

Saiu de `ui_do_jogo.py` em 13/10/2026 (o arquivo passou do teto de tamanho):
é uma peça só -- abrir o diálogo do NPC certo varrendo em volta da mira,
aprender o ponto que abriu e achar o link pelo texto ou pela moldura. Mixin do
`UIDoJogo`: usa `self.ctx`, `dialogo_esta_aberto`, `fechar_dialogo`, `_pontos`
e `_ponto_em_teste` de lá. Quem usa: o Altar Stone e a saída da BC
(`bc/ui_service.py`), a venda e a compra do Rich (`vendedor.py`,
`bc/vendor.py`). Porquê e medições: `docs/decisoes/cliques-e-resolucao.md`.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from ..core import halo
from ..core.coords import ANCHOR_THRESHOLD, BASE_H
from ..core.vision import capture_window, find_template
from . import rajada_de_npc

if TYPE_CHECKING:
    from .context import BotContext
    from .navegacao import Navigator

# Onde o diálogo de cada NPC abriu, por janela: (hwnd, npc) -> deslocamento da
# mira em pixels de 1024x768. Ver `EspiralDeDialogo._abrir_varrendo`.
_ONDE_O_DIALOGO_ABRIU: dict[tuple[int, str], tuple[float, float]] = {}

# Pontos da espiral que fizeram o personagem SAIR do ponto, por janela e NPC,
# em pixels de 1024x768 relativos à mira (17/10/2026). A espiral recomeçava do
# 1º ponto a cada tentativa e abortava no 2º: no log de um amigo, 196 de 198
# tentativas da saída da BC morreram ali, e os acertos medidos ficam nos pontos
# 3 a 9. Pular o ponto que andou faz a tentativa seguinte avançar. O episódio
# acaba quando o diálogo abre ou a espiral se esgota, e aí a lista zera.
_PONTOS_QUE_MOVERAM: dict[tuple[int, str], set[tuple[int, int]]] = {}


def esquecer_o_ponto(hwnd: int, npc: str) -> bool:
    """Esquece o ponto APRENDIDO deste NPC nesta janela. Devolve se havia um.

    Os pontos que moveram ficam: apagá-los a cada ciclo par da venda fazia a
    espiral voltar ao clique que anda e nunca chegar aos pontos 3 a 9 (revisão
    de 17/10/2026). Quem usa: a rede de tentativas da venda (`bc/vendor.py`)."""
    return _ONDE_O_DIALOGO_ABRIU.pop((hwnd, npc), None) is not None


class EspiralDeDialogo:
    """Ver o cabeçalho do módulo."""

    # O CONTRATO DO MIXIN: o que vem do `UIDoJogo` (conferido pela trava de
    # chamada órfã, `tests/test_sem_chamada_orfa.py`).
    ctx: BotContext
    nav: Navigator
    _ponto_em_teste: tuple[tuple[int, str], tuple[float, float]] | None
    dialogo_esta_aberto: Callable[[], bool | None]
    fechar_dialogo: Callable[[], None]
    _pontos: Callable[..., dict[str, tuple[int, int]] | None]

    def _abrir_varrendo(
        self, mira: tuple[int, int], npc: str,
        achar_link: Callable[[], tuple[int, int] | None] | None = None,
    ) -> tuple[bool | None, tuple[int, int] | None]:
        """Clique direito em ESPIRAL em volta da mira até o diálogo CERTO abrir.

        Devolve (aberto, link). Com `achar_link`, diálogo aberto sem o link
        esperado é de OUTRO NPC dentro do raio: fecha e segue a espiral na
        mesma tentativa -- recomeçar daria nele de novo, para sempre, se ele
        estiver mais perto da mira que o certo (revisão de 13/10/2026).

        Um clique por ponto e a pergunta logo depois (`core/halo.espiral`, do
        mais perto ao mais longe). O ponto que abriu fica guardado por janela,
        em pixels de 1024x768, e a próxima vez começa nele: no PC em que a mira
        erra, só a primeira conversa paga a varredura. Sem captura (None) não há
        como saber onde parar -- vai a rajada cega de sempre, na mira.

        ponytail: o diálogo que chega atrasado é visto no ponto SEGUINTE, e o
        guardado sai um ponto adiante; troca por espera curta por ponto se o
        log mostrar o guardado errando.

        O ponto que abriu só passa a valer quando o link é achado pelo TEXTO
        (`_link_do_dialogo`): outro NPC dentro do raio também abre diálogo, e
        guardá-lo repetiria o erro em toda conversa. O guardado que não abre
        é esquecido.
        """
        ctx = self.ctx
        # MONTADO, sempre (usuário, 13/10/2026): clique direito num MONSTRO
        # tenta atacar, mas em cima da montaria é ignorado -- e o raio de 100 px
        # pega monstro na saída, logo depois do boss. Pet e outro NPC: não há
        # risco (nada acontece; não há outro NPC perto do Altar e da saída).
        # EM BATALHA O JOGO RECUSA A MONTARIA (usuário, 03/11/2026): segue a pé, sem
        # gastar o teto do portão contra a recusa. O clique pode pegar um mob.
        if self.ctx.memory.in_battle() is not True:
            self.nav.garantir_montaria_para_andar(f"varrer em volta do {npc}")
        partida = ctx.memory.position()
        escala = ctx.coords.height / BASE_H
        chave = (ctx.hwnd, npc)
        self._ponto_em_teste = None
        pontos = halo.espiral(mira, round(halo.PASSO_DA_ESPIRAL * escala),
                              round(halo.RAIO_DA_ESPIRAL * escala))
        guardado = chave in _ONDE_O_DIALOGO_ABRIU
        if guardado:
            dx, dy = _ONDE_O_DIALOGO_ABRIU[chave]
            pontos.insert(0, (mira[0] + round(dx * escala),
                              mira[1] + round(dy * escala)))

        def na_base(p: tuple[int, int]) -> tuple[int, int]:
            return (round((p[0] - mira[0]) / escala),
                    round((p[1] - mira[1]) / escala))

        moveram = _PONTOS_QUE_MOVERAM.setdefault(chave, set())
        if moveram:
            primeiro = pontos[0]
            pontos = [p for p in pontos if na_base(p) not in moveram]
            guardado = guardado and bool(pontos) and pontos[0] == primeiro
        anterior = None
        for n, ponto in enumerate(pontos, 1):
            # Leitura None não é movimento: condenaria um ponto inocente.
            agora = ctx.memory.position() if n > 1 and partida is not None else None
            if agora is not None and agora != partida:
                # A cena se reprojetou: todo ponto seguinte mira o nada. Quem
                # chama volta ao ponto exato, e a próxima espiral PULA o ponto
                # que andou (o anterior: a posição só é lida antes do clique).
                moveram.add(na_base(anterior))
                ctx.log.info("Espiral do %s: o personagem saiu de %s depois do "
                             "%sº clique, em %s; paro, e a próxima tentativa "
                             "pula esse ponto", npc, partida, n - 1, anterior)
                return False, None
            anterior = ponto
            aberto = rajada_de_npc.clicar_ate_abrir(
                ctx, ponto, self.dialogo_esta_aberto, cliques=1)
            if aberto is None:
                # Sem captura: a rajada cega no melhor ponto que se tem.
                return rajada_de_npc.clicar_ate_abrir(
                    ctx, pontos[0], self.dialogo_esta_aberto), None
            # O guardado só é esquecido se errou PARADO: se o personagem andou,
            # a culpa pode ser do mundo (loot no chão, 17/10/2026), não do ponto.
            if (not aberto and n == 1 and guardado
                    and ctx.memory.position() == partida):
                _ONDE_O_DIALOGO_ABRIU.pop(chave, None)
            if not aberto:
                continue
            self._ponto_em_teste = (chave, ((ponto[0] - mira[0]) / escala,
                                            (ponto[1] - mira[1]) / escala))
            link = achar_link() if achar_link is not None else None
            if achar_link is not None and link is None:
                ctx.log.info("Diálogo aberto em %s (%sº clique) sem o link do %s: "
                             "é de outro NPC; fecho e sigo a espiral",
                             ponto, n, npc)
                self.fechar_dialogo()
                continue
            if n > 1:
                ctx.log.info("Diálogo do %s abriu em %s no %sº clique da "
                             "espiral (mira %s)", npc, ponto, n, mira)
            moveram.clear()
            return True, link
        ctx.log.info("Espiral do %s: %s cliques em volta de %s e o diálogo não "
                     "abriu", npc, len(pontos), mira)
        # Esgotou: a volta seguinte recomeça com todos os pontos.
        moveram.clear()
        return False, None

    def _link_do_dialogo(self, template: str, chave: str,
                         reserva: tuple[int, int]) -> tuple[int, int] | None:
        """O link pelo TEXTO; senão, pela MOLDURA do diálogo; senão, None.

        Os dois acompanham a janela onde o jogador a deixou (13/10/2026: toda
        janela do jogo se move e guarda a posição). `chave` é o deslocamento
        medido em `TEMPLATE_ANCHORS["dialogue"]` -- só vale para diálogo de
        texto fixo. Com quadro e sem achar, None = não clica: clique esquerdo
        no escuro anda. SEM quadro (cliente minimizado, o modo normal) é "não
        sei", e não sei não cancela: vai a `reserva`, o ponto fixo de antes.

        Só o link achado pelo TEXTO prova que o diálogo é do NPC certo -- é
        aí que o ponto em teste da espiral passa a valer (`_abrir_varrendo`).
        """
        # CONSUMIDO aqui, dê no que der: um ponto em teste que sobrasse de uma
        # espiral sem link confirmado seria gravado pelo próximo link achado
        # pelo texto -- de outra conversa (a venda, por exemplo).
        em_teste, self._ponto_em_teste = self._ponto_em_teste, None
        quadro = capture_window(self.ctx.hwnd)
        if quadro is None:
            return reserva
        tpl = self.ctx.templates.load(template)
        ponto = (find_template(quadro, tpl, threshold=ANCHOR_THRESHOLD)
                 if tpl is not None else None)
        if ponto is not None:
            if em_teste is not None:
                chave_npc, deslocamento = em_teste
                _ONDE_O_DIALOGO_ABRIU[chave_npc] = deslocamento
            return ponto
        if em_teste is not None:
            # Diálogo aberto pela ESPIRAL e sem o texto do link: pode ser de
            # outro NPC dentro do raio, e a moldura casa em qualquer diálogo.
            return None
        return (self._pontos("dialogue", quadro=quadro) or {}).get(chave)
