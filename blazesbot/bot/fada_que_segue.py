"""A Fada que SEGUE o líder por uma cave de grupo -- o núcleo comum da HH e do PCP.

=========================================================================
DEPENDÊNCIA CRUZADA -- de onde veio, quem usa, o que NÃO subiu
=========================================================================

Promovido em 15/10/2026, na etapa do time do PCP. Estas peças moravam em
`bot/hh/fada.py` (`FadaDaHH`) e o PCP precisa das MESMAS: a tecla de seguir, o
clique no retrato do líder e o laço "curar e reafirmar o follow enquanto o líder
estiver na cave". Copiá-las para `bot/pcp/` seria o defeito que a diretiva de
reuso proíbe, e importá-las de `hh/` quebraria `tests/test_ecossistemas.py`.

QUEM USA: `hh/fada.py` (`FadaDaHH`) e `pcp/fada.py` (`FadaDoPCP`), por herança.
MEXER AQUI MEXE NAS DUAS -- rode `tests/test_ecossistemas.py` e confira o log da
Fada das duas caves.

O QUE NÃO SUBIU, e por quê: ir até a porta, esperar o líder entrar e entrar. É
UI de cada cave (NPC, link, mapa, tetos) e cada uma tem a sua. A cura continua
sendo da `FadaDoTime` (`bot/fada.py`): aqui se pega UM GIRO dela, injetado.

=========================================================================
POR QUE SEGUIR COM A TECLA DO JOGO, E NÃO COM WAYPOINTS
=========================================================================

A Fada poderia refazer os waypoints por conta própria. Seria pior de três
formas:

  1. Ela chegaria nos pontos em outro instante que o líder, e curar de longe não
     funciona -- a distância de cura é do jogo.
  2. Dois personagens andando por cliques de minimapa no mesmo corredor se
     atravessam, e o detector de travamento de cada um acorda por causa do outro.
  3. SEGUIR NÃO TEM COMO SAIR DA ROTA. O pathfinding do jogo leva a Fada
     exatamente por onde o líder passou.

A TECLA NÃO TEM PADRÃO NO CLIENTE. `KeyBinds.follow` nasce vazia, e vazia
significa "não configurada": a Fada AVISA e não tenta. Chutar uma tecla faria
ela apertar algo que faz outra coisa -- e, dentro da cave, "outra coisa" pode ser
qualquer coisa.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from ..core import espera
from .context import BotContext

# Quanto esperar entre duas leituras enquanto acompanha o líder.
#
# A Fada não decide nada por conta própria dentro da cave: ela olha se ainda está
# no time, se está seguindo, e se alguém pediu cura. Tudo isso é leitura de
# memória, que custa microssegundos -- o que se paga aqui é o `tick`, e é ele que
# faz o botão Parar responder na hora.
PASSO_DO_ACOMPANHAMENTO = 0.3

# De quanto em quanto tempo reafirmar a tecla de seguir.
#
# O jogo LARGA o follow em várias situações: o líder sai do alcance, a Fada toma
# dano, uma janela abre. Reafirmar é barato (uma tecla) e é o que evita a Fada
# ficar parada num corredor enquanto o líder mata o boss.
INTERVALO_DE_REAFIRMAR_O_FOLLOW = 4.0

# Teto para o pet aparecer depois da tecla, na largada: o mesmo do `ensure_pet`
# das caves (`CombatEngine.ensure_pet(timeout=10)`).
TETO_DO_PET_NA_LARGADA = 10.0
PASSO_DO_PET_NA_LARGADA = 0.5


class FadaQueSegue:
    """Segue o líder e cura, no mesmo laço. Quem herda diz ONDE é "dentro"."""

    # O prefixo das linhas de log ("HH+Fada", "PCP+Fada").
    ROTULO = "Fada"

    def __init__(
        self,
        ctx: BotContext,
        lider_nick: str,
        lider_login: str = "",
        selecionar_o_lider=None,
    ) -> None:
        self.ctx = ctx
        self.lider_nick = (lider_nick or "").strip()
        # O mural fala LOGIN e o painel do time fala NICK. Quem traduz é o
        # supervisor, que tem a lista de contas -- por isso os dois entram.
        self.lider_login = (lider_login or "").strip()
        # SELECIONAR O LÍDER VEM INJETADO, e não calculado aqui: quem sabe
        # transformar "o nick X" em "clique no retrato do slot N" é o
        # supervisor (`_slot_do_nick_no_painel`), o mesmo mecanismo da Fada do
        # APP. Calcular de novo seria um segundo jeito de errar. `None` = ninguém
        # injetou; a Fada avisa e não tenta seguir.
        self._selecionar_o_lider = selecionar_o_lider
        self._seguindo_desde = 0.0
        self._avisou_sem_tecla = False
        self._avisou_sem_slot = False
        self._avisou_sem_cura = False

    def pet_na_largada(self) -> None:
        """Fora da cave e sem pet, invoca antes de ir à porta (item 12, 15/11/2026).

        A mesma regra das caves (`RotinaDeCave._pet_na_largada`): só age com
        `pet_active() is False` -- "não sei" não age -- e desmonta antes, que é a
        única desmontada permitida fora da cave (pet inativo).
        """
        ctx = self.ctx
        tecla = (ctx.settings.keys.pet_summon or "").strip()
        if not tecla or not ctx.settings.pet.summon_on_login:
            return
        if ctx.memory.pet_active() is not False:
            return
        ctx.log.info("%s: pet inativo na largada, fora da cave: invocando", self.ROTULO)
        nav = getattr(self, "nav", None)
        if nav is not None and not nav.ensure_dismounted():
            ctx.log.warning("%s: não desmontei; o pet fica para a cave.", self.ROTULO)
            return
        ctx.press(tecla)
        if not espera.ate(lambda: ctx.memory.pet_active() is True, ctx=ctx,
                          teto=TETO_DO_PET_NA_LARGADA, passo=PASSO_DO_PET_NA_LARGADA,
                          o_que="pet na largada da Fada"):
            ctx.log.warning("%s: o pet não apareceu.", self.ROTULO)

    def _login_do_lider(self) -> str:
        """O login do líder, que é a chave do mural."""
        return self.lider_login or self.lider_nick

    # ==================================================================
    # A tecla
    # ==================================================================

    def tem_tecla_de_seguir(self) -> bool:
        """A tecla está configurada? Sem ela a Fada não acompanha.

        AVISA UMA VEZ E SEGUE VIVA. Ela continua curando de onde estiver -- o que
        se perde é o deslocamento, não a função. Derrubar a conta por falta de
        uma tecla seria trocar "cura pior" por "conta parada".
        """
        if self.ctx.settings.keys.follow.strip():
            return True
        if not self._avisou_sem_tecla:
            self._avisou_sem_tecla = True
            self.ctx.log.warning(
                "%s: seguir não tem tecla simples no jogo (System > Keys "
                "Setting). Sem ela eu não acompanho o líder pela cave e curo "
                "de onde estiver.", self.ROTULO)
        return False

    def seguir_o_lider(self) -> bool:
        """Clica no retrato do líder e aperta a tecla de seguir.

        Devolve se a tecla saiu. NÃO confirma que está seguindo: o jogo não expõe
        isso, e a confirmação prática é o líder e a Fada continuarem perto -- o
        que a leitura de posição de quem chama já observa.
        """
        ctx = self.ctx
        if not self.tem_tecla_de_seguir():
            return False

        if not self._selecionar_o_lider_com_aviso():
            return False

        ctx.tick(0.15)
        ok = ctx.press(ctx.settings.keys.follow)
        if ok:
            self._seguindo_desde = time.time()
        return ok

    def _selecionar_o_lider_com_aviso(self) -> bool:
        """Seleciona o líder no painel do time. Avisa UMA vez se não puder.

        Nunca levanta: falhar em selecionar custa um follow; levantar aqui
        custaria a conta.
        """
        if self._selecionar_o_lider is None:
            if not self._avisou_sem_slot:
                self._avisou_sem_slot = True
                self.ctx.log.warning(
                    "%s: não recebi como selecionar o líder no painel do "
                    "time, então não consigo seguir. É injeção do supervisor.",
                    self.ROTULO)
            return False
        try:
            return bool(self._selecionar_o_lider())
        except Exception as exc:
            self.ctx.log.debug("%s: falha ao selecionar o líder (%s)",
                               self.ROTULO, exc)
            return False

    # ==================================================================
    # Dentro
    # ==================================================================

    def acompanhar_enquanto(
        self,
        continuar: Callable[[], bool],
        esta_dentro: Callable[[tuple[int, int] | None], bool],
        curar_uma_volta=None,
    ) -> None:
        """Segue o líder e CURA, no mesmo laço, enquanto ele estiver na cave.

        AS DUAS COISAS NA MESMA VOLTA, e isso é o ponto. Andar e curar são
        responsabilidades diferentes -- o deslocamento é desta classe, a cura é
        da `FadaDoTime` --, mas acontecem ao mesmo tempo, e dois laços
        concorrentes na mesma conta seriam duas mãos no mesmo teclado.

        `curar_uma_volta` é UM GIRO do laço da Fada (`FadaDoTime._uma_volta`),
        injetado pelo supervisor. Devolver `False` significa "é para parar", e
        aqui isso encerra o acompanhamento também: se ela não pode mais curar,
        seguir o líder não serve para nada. `None` = ninguém injetou a cura: ela
        AINDA acompanha, mas isso é bug de ligação e vai para o log.

        `continuar` é consultado a cada volta: é assim que a parada do usuário e
        a queda do time encerram o acompanhamento num ponto seguro.
        `esta_dentro` diz, pela posição, se ainda está na cave (a de cada uma).
        """
        ctx = self.ctx
        if curar_uma_volta is None and not self._avisou_sem_cura:
            self._avisou_sem_cura = True
            ctx.log.warning(
                "%s: não recebi o laço de cura, então vou acompanhar o líder "
                "sem curar. É injeção do supervisor.", self.ROTULO)

        self.seguir_o_lider()

        while continuar():
            ctx.raise_if_stopped()
            ctx.wait_if_paused()
            ctx.check_watchdog()

            if not esta_dentro(ctx.memory.position()):
                ctx.log.info("%s: saí da cave; encerrando o acompanhamento",
                             self.ROTULO)
                return

            # A CURA VEM ANTES DO FOLLOW na volta, e a ordem é escolha: quem
            # está esperando cura está tomando dano AGORA, e um quadro de atraso
            # na cura custa mais que um quadro de atraso no seguir.
            if curar_uma_volta is not None and curar_uma_volta() is False:
                ctx.log.info("%s: o laço de cura pediu para parar", self.ROTULO)
                return

            agora = time.time()
            if agora - self._seguindo_desde >= INTERVALO_DE_REAFIRMAR_O_FOLLOW:
                self.seguir_o_lider()

            ctx.tick(PASSO_DO_ACOMPANHAMENTO)


def selecionador_do_lider(ctx: BotContext, lider_nick: str,
                          slot_do_nick: Callable[[str], int | None]):
    """O `selecionar_o_lider` que a `FadaQueSegue` recebe.

    Clica no retrato do líder no painel do time. O SLOT é descoberto pelo NICK
    (`slot_do_nick`, do supervisor), com o mesmo mecanismo que a Fada do APP usa.
    Promovido junto com a classe: era um closure de `supervisor._rodar_fada_da_hh`
    e o PCP precisa do mesmo.
    """
    def selecionar() -> bool:
        slot = slot_do_nick(lider_nick)
        if slot is None:
            return False
        ponto = getattr(ctx.coords, f"team_member_{slot + 1}", None)
        if ponto is None:
            return False
        ctx.click(ponto)
        return True

    return selecionar
