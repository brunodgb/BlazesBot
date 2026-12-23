"""A Fada da HH: ela ENTRA na cave, SEGUE o líder e cura de lá.

=========================================================================
A DIFERENÇA CONTRA A FADA DO TIME DO APP
=========================================================================

`bot/fada.py` (a `FadaDoTime`) cura DE ONDE ESTÁ. Ela não anda, e é por isso que
ela funciona sem `BotContext`: tudo chega injetado, e o laço dela é ler a fila de
cura do mural e clicar em retrato.

Na HH a curandeira precisa de DESLOCAMENTO -- viajar até a porta, entrar junto
com o líder e acompanhá-lo pelos quatro trechos. Isso depende de navegação e de
UI do jogo, ou seja, de `BotContext`.

Então este módulo COMPÕE em vez de herdar:

    EntradaDaHH    viajar até a porta e entrar          (a mesma do líder)
    FadaDoTime     UM GIRO do laço de cura, injetado    (a mesma do APP)
    seguir()       a peça nova, e é só uma tecla

E as duas últimas rodam NA MESMA VOLTA (`acompanhar`). Dois laços concorrentes
na mesma conta seriam duas mãos no mesmo teclado -- e o `_uma_volta` da
`FadaDoTime` existe exatamente para ser chamado de fora assim.

=========================================================================
POR QUE SEGUIR COM A TECLA DO JOGO, E NÃO COM WAYPOINTS
=========================================================================

A Fada poderia refazer os 66 waypoints por conta própria. Seria pior de três
formas:

  1. Ela chegaria nos pontos em outro instante que o líder, e curar de longe não
     funciona -- a distância de cura é do jogo.
  2. Dois personagens andando por cliques de minimapa no mesmo corredor se
     atravessam, e o detector de travamento de cada um acorda por causa do outro.
  3. SEGUIR NÃO TEM COMO SAIR DA ROTA. O pathfinding do jogo leva a Fada
     exatamente por onde o líder passou, inclusive nas curvas onde o clique
     calculado falha -- que é justamente onde os `via` calibrados existem.

É o que o bot em Lua faz (`keys.follow = "p"`, clique no slot 1 do time), e é a
parte dele que estava certa.

A TECLA NÃO TEM PADRÃO NO CLIENTE. `KeyBinds.follow` nasce vazia, e vazia
significa "não configurada": a Fada AVISA e não tenta. Chutar uma tecla faria
ela apertar algo que faz outra coisa -- e, dentro da cave, "outra coisa" pode ser
qualquer coisa.

=========================================================================
O CICLO DE TIME É DO LÍDER, NÃO DELA
=========================================================================

Quem desfaz e refaz o time é a rotina do líder, no `MANUTENCAO`, depois de sair
da cave -- é o que faz os bosses renascerem. A Fada só ACOMPANHA: ela entra
porque está no time, e sai quando o time cai.

Isso é de propósito. Duas contas decidindo desfazer o mesmo time é uma corrida,
e o resultado dela é um time desfeito no meio da cave.
"""
from __future__ import annotations

from ...core import lugares
from ..context import BotContext
from ..fada_que_segue import FadaQueSegue
from ..navegacao import Navigator
from . import mapa_hh
from .entrada import EntradaDaHH

# Teto da espera pelo líder entrar na cave.
#
# A Fada chega na porta e espera: ela NÃO entra primeiro. Entrar antes do líder
# gastaria a instância dela numa cópia onde ele não está.
TETO_ESPERANDO_O_LIDER = 3 * 60.0
PASSO_ESPERANDO_O_LIDER = 0.5


class FadaDaHH(FadaQueSegue):
    """Acompanha o líder pela HH, curando-o. Não luta e não decide a rota.

    A tecla de seguir, o clique no retrato e o laço de acompanhar são do núcleo
    comum (`bot/fada_que_segue.py`, dependência cruzada com o PCP). Aqui ficam a
    porta, a espera pelo líder e a entrada -- UI da HH.
    """

    ROTULO = "HH+Fada"

    def __init__(
        self,
        ctx: BotContext,
        lider_nick: str,
        lider_login: str = "",
        selecionar_o_lider=None,
    ) -> None:
        super().__init__(ctx, lider_nick, lider_login, selecionar_o_lider)
        self.nav = Navigator(ctx, mapa_hh)
        self.ui = EntradaDaHH(ctx, self.nav)

    # ==================================================================
    # Chegar e entrar
    # ==================================================================

    def ir_para_a_porta(self) -> bool:
        """Viaja até a porta da HH. A MESMA rota do líder, o mesmo código."""
        ctx = self.ctx
        # A CÂMERA NA POSE PADRÃO, pelo mesmo motivo do líder: ela vai clicar no
        # mesmo NPC, na mesma coordenada posicional.
        ctx.apply_camera()

        pos = ctx.memory.position()
        if pos is not None and mapa_hh.distancia(
                pos, mapa_hh.PONTO_DA_ENTRADA) <= 30:
            return self.ui.garantir_coordenada_da_entrada()

        if not self.ui.viajar_para_a_hh():
            ctx.log.warning("HH+Fada: não consegui viajar até a HH")
            return False
        return self.ui.ir_ate_o_npc_da_hh()

    def esperar_o_lider_entrar(self) -> bool:
        """Espera o líder estar DENTRO antes de entrar.

        A FADA NÃO ENTRA PRIMEIRO. Cada entrada abre uma cópia da instância;
        entrar antes dele gastaria a dela numa cópia onde ele não está, e aí
        ninguém cura ninguém.

        O sinal é o líder ter saído da porta -- a posição dele, publicada no
        mural pela rotina dele. Sem esse sinal, o teto vence e a Fada tenta
        entrar de qualquer forma: ficar na porta para sempre é pior.
        """
        import time

        from .. import mural

        ctx = self.ctx
        limite = time.time() + TETO_ESPERANDO_O_LIDER
        while time.time() < limite:
            ctx.raise_if_stopped()
            estado = mural.estado_da_conta(self._login_do_lider())
            if estado and estado.get("dentro_da_hh"):
                ctx.log.info("HH+Fada: o líder entrou; vou atrás")
                return True
            ctx.tick(PASSO_ESPERANDO_O_LIDER)

        ctx.log.warning(
            "HH+Fada: o líder não avisou que entrou em %.0fs. Vou tentar entrar "
            "de qualquer forma -- ficar na porta é pior.", TETO_ESPERANDO_O_LIDER)
        return False

    def entrar(self) -> bool:
        """Entra na cave. Mesma porta, mesma máquina, mesmo NPC do líder."""
        ctx = self.ctx
        self.ui.preparar_entrada()
        for _ in range(20):
            ctx.raise_if_stopped()
            if self.ui.tentar_entrar_na_hh() and self.ui.esperar_entrar():
                ctx.log.info("HH+Fada: dentro da cave")
                return True
            self.ui.registrar_falha_de_entrada()
            ctx.tick(0.25)
        ctx.log.warning("HH+Fada: não consegui entrar na cave")
        return False

    # ==================================================================
    # Dentro
    # ==================================================================

    def acompanhar(self, continuar, curar_uma_volta=None) -> None:
        """Segue o líder e CURA enquanto ele estiver na HH. Ver o núcleo."""
        self.acompanhar_enquanto(continuar, mapa_hh.esta_dentro_da_hh,
                                 curar_uma_volta)

    # ==================================================================
    # O ciclo inteiro
    # ==================================================================

    def rodar(self, continuar, curar_uma_volta=None) -> None:
        """Porta -> espera o líder -> entra -> acompanha e cura. Uma passada.

        Chamado em laço pelo supervisor. Uma passada por run da cave: ao sair, o
        líder desfaz e refaz o time, e a passada seguinte começa da porta.
        """
        ctx = self.ctx
        if not continuar():
            return

        if mapa_hh.esta_dentro_da_hh(ctx.memory.position()):
            # Já dentro -- o bot foi ligado com a run em andamento, ou a Fada
            # morreu e reviveu lá. Não tenta entrar de novo: o clique cairia no
            # chão e a tiraria do lugar.
            ctx.log.info("HH+Fada: já estou dentro; acompanhando")
            self.acompanhar(continuar, curar_uma_volta)
            return

        self.pet_na_largada()               # fora da cave: o pet antes de tudo
        if not self.ir_para_a_porta():
            return
        self.esperar_o_lider_entrar()
        if not self.entrar():
            return
        self.acompanhar(continuar, curar_uma_volta)

    # ==================================================================
    # Diagnóstico
    # ==================================================================

    def resumo(self) -> str:
        """Uma linha para o log dizer o que a Fada está fazendo."""
        pos = self.ctx.memory.position()
        onde = ("dentro da cave" if mapa_hh.esta_dentro_da_hh(pos)
                else lugares.limpar(self.ctx.memory.location()) or "fora")
        tecla = self.ctx.settings.keys.follow.strip() or "SEM TECLA"
        return f"HH+Fada: líder={self.lider_nick or '?'} | {onde} | seguir={tecla}"
