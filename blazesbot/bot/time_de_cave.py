"""O time de uma cave: a MESMA montagem do time do APP.

Porte de `CaveKit.MakeTeam`/`WaitTeam` e de `Bot/TeamBuilder.cs` (`LeaveCave`,
`Dismiss`, `InTeam`, `AcceptCave`, `SetPickModeFree`) do FaustoBot. O convite e a
espera NÃO são mais os dele (usuário, 15/11/2026: "hoje a função de team de APP
funciona muito bem, então usar ela é o ideal"): a líder convida com
`time_do_app.montar_o_time`, um por vez, só quem falta e só quem tem sinal de vida.
Ficou do FaustoBot: desfazer o time quando há gente de fora da lista, o recado
`acceptTeam` da líder para cada membro, e o "!" do convite minimizado.

DOIS VOCABULÁRIOS: quem chama e o coordenador de grupo falam LOGIN; o time do jogo
fala NICK. Aqui entra login, e `_nick` faz a ponte.

DEPENDÊNCIA CRUZADA: nasceu em `hollow/time_hollow.py` e subiu em 15/12/2026. Quem
usa é `hollow/time_hollow.TimeDoHollow` (e a sua barreira `EntradaNoSsc`, que chama
também os métodos `_`); mexer aqui mexe no Hollow. Não subiram: os papéis e as
propriedades do grupo (`papel`, `publicar`, `reclamar_o_time`) e a barreira de
dentro do SSC, que dependem da config e das rotas do Hollow. Usa
`time_do_app.ComoSup`, `montar_o_time`, `falta_alguem` e `publicar_que_estou_de_pe`
(as peças do APP, as mesmas do PCP) e o `InviteAcceptor` de
`bot/aceitador_de_convite.py`. O aceite exige a caixa na tela e o anúncio de quem
convidou (`mural.anunciar_convite`, que o `montar_o_time` faz); o "!" do convite
minimizado só é clicado com o ícone achado por imagem: cada membro está num ponto
exato, e um clique esquerdo perdido o tiraria de lá.
"""
from __future__ import annotations

import time

from ..core import espera
from ..core.coords import Anchor
from ..core.vision import capture_window, find_template
from .andador_de_cave import Andador, ErroDeCave, ponto_na_tela
from .context import BotContext, FarmDesligado, StopRequested
from .coordenador_de_grupo import CoordenadorDeGrupo
from .espera_do_reseter import montar_com_o_reset
from .pick_mode import pick_mode_free
from .team import ESPERA_PELA_RESPOSTA, InviteAcceptor, TeamService
from .time_do_app import (
    TENTATIVAS_POR_MEMBRO,
    ComoSup,
    falta_alguem,
    montar_o_time,
    publicar_que_estou_de_pe,
)

# O recado da líder ao membro: "vou te convidar, aceite".
SINAL_DE_ACEITAR = "acceptTeam"

# O item "dismiss" do menu do próprio retrato, na base 1024x768.
ITEM_DISMISS = (77, 163)
ESPERA_DO_MENU_DO_RETRATO = 1.0
ESPERA_DO_ITEM_DO_MENU = 1.0
TENTATIVAS_DE_DESFAZER = 3

PASSO_DE_ESPERAR_O_TIME = 1.0
PASSO_DE_ESPERAR_O_SINAL = 0.5
PASSO_DO_ACEITE = 0.5
# Leituras seguidas "estou no time da líder" antes de sair do aceite. Não medido:
# é o mínimo que separa uma leitura atrasada de uma confirmada (custa um passo).
LEITURAS_NO_TIME_PARA_SAIR = 2

# O "!" do convite minimizado (`misc\Team_InviteIcon.bmp`), com a `Precision` 85 do
# `TeamBuilder`; os 500 ms depois do clique nele são o `PASSO_DO_ACEITE`.
ICONE_DO_CONVITE = "btn_convite_minimizado.png"
PRECISAO_DO_ICONE_DO_CONVITE = 0.85
# Só em volta do `MinimizedInvite` (17,493): um acerto falso no resto da tela seria um
# clique esquerdo no chão. A folga é o `ConfirmOkSlack` do `TeamBuilder`.
ICONE_DO_CONVITE_NA_BASE = (17, 493)
FOLGA_DO_ICONE_DO_CONVITE = 40

# Antes da porta da cave o membro espera o convite da líder, que pode vir de Stone
# City e do MDV (minutos). NÃO medido: cobre o caminho mais longo com folga.
TETO_DO_TIME_NA_PORTA = 900.0
CADENCIA_DO_AVISO_DO_TIME = 30.0

# `TeamBuilder.SetPickModeFree`: os 500 ms depois do clique no "Free".
ESPERA_DEPOIS_DO_PICK_MODE = 0.5


class TimeDeCave:
    """O time de uma conta numa cave.

    `quem` é o nome da cave nos logs e na telemetria; `cave_da_porta` é o nome que
    aparece no aviso de "antes da porta do ...".
    """

    def __init__(self, ctx: BotContext, andador: Andador, quem: str,
                 cave_da_porta: str, com_gente_de_fora: bool = False) -> None:
        self.ctx = ctx
        self.andador = andador
        self.quem = quem
        self.cave_da_porta = cave_da_porta
        self.com_gente_de_fora = com_gente_de_fora   # o time pode ter jogador de verdade
        self.aceitador = InviteAcceptor(ctx, exigir_caixa=True)

    # -- leituras ------------------------------------------------------------

    def _nick(self, login: str) -> str:
        """O personagem da conta, ou "" se ela nunca logou por aqui."""
        alvo = login.strip().lower()
        return next(((c.last_char_name or "").strip() for c in self.ctx.config.accounts
                     if (c.login or "").strip().lower() == alvo), "")

    def _meu_nick(self) -> str:
        """O aceite procura o convite por este nome, que o `BotContext` nasce sem."""
        ctx = self.ctx
        if not ctx.char_name:
            ctx.char_name = (ctx.memory.char_name() or ctx.account.last_char_name
                             or "").strip()
        return ctx.char_name

    def _tamanho(self) -> int:
        return self.ctx.memory.tamanho_do_time() or 0

    def _nomes_no_time(self) -> list[str]:
        """Os nicks do time do jogo, a líder primeiro, em minúsculas."""
        return [n.strip().lower() for n in (self.ctx.memory.time_do_jogo() or [])
                if n and n.strip()]

    def no_time(self, login: str) -> bool:
        """`TeamBuilder.InTeam`."""
        nick = self._nick(login)
        return bool(nick) and nick.lower() in self._nomes_no_time()

    # -- sair ----------------------------------------------------------------

    def _clicar_no_menu_do_retrato(self, item: tuple[int, int]) -> None:
        ctx = self.ctx
        ctx.right_click(ctx.coords.own_portrait, repetir=False, andar=False)
        ctx.tick(ESPERA_DO_MENU_DO_RETRATO)
        ctx.click(item)
        ctx.tick(ESPERA_DO_ITEM_DO_MENU)

    def _item_dismiss(self) -> tuple[int, int]:
        return ponto_na_tela(self.ctx, *ITEM_DISMISS, Anchor.TOP_LEFT)

    def sair(self, dismiss: bool) -> None:
        """`TeamBuilder.LeaveCave`: uma tentativa, desfazendo ou só saindo."""
        ctx = self.ctx
        if self._tamanho() <= 0:
            return
        ctx.log.info("Saindo do time...")
        self._clicar_no_menu_do_retrato(
            self._item_dismiss() if dismiss else ctx.coords.menu_leave_team)

    def desfazer(self) -> bool:
        """`TeamBuilder.Dismiss`: até 3 tentativas enquanto houver time."""
        ctx = self.ctx
        if self._tamanho() <= 0:
            return True
        ctx.log.info("Saindo do time...")
        for _ in range(TENTATIVAS_DE_DESFAZER):
            if self._tamanho() <= 0:
                break
            ctx.wait_if_paused()
            self._clicar_no_menu_do_retrato(self._item_dismiss())
        return self._tamanho() <= 0

    # -- montar --------------------------------------------------------------

    def montar(self, e_lider: bool, login_da_lider: str, membros: list[str],
               esperados: list[str] | None = None, novo: bool = False) -> None:
        """`CaveKit.MakeTeam`: a líder convida, o membro aceita.

        `esperados` (só a líder): quem pode estar no time sem ser convidado agora.
        Em Stone City a líder convida só quem passa por lá; o ajudante que vem
        direto de Clear Water Dam não é convidado, mas também não é "gente de fora".

        Sozinha (líder sem membros), a conta de reset faz o time, como na BC e na
        HH (usuário, 17/11/2026: "se é um personagem sozinho, usa o reset para
        fazer o team"). Sai do time antes: é a troca que reseta a cave.

        `novo` (só a líder, no começo da run em Stone City): desfaz o time antes de
        convidar, mesmo completo. Time igual entre runs = SSC sem o Hollow (usuário,
        28/11/2026). Na porta do SSC NÃO: quem já entrou cairia do time.
        """
        if e_lider and not membros and self.ctx.settings.reset_nick.strip():
            self._montar_com_o_reset()
        elif e_lider:
            self._montar_como_lider(membros, esperados, novo)
        else:
            self._aceitar_como_membro(login_da_lider)

    def _montar_com_o_reset(self) -> None:
        ctx = self.ctx
        reset = TeamService(ctx, nick_do_reset=lambda: ctx.settings.reset_nick)
        motivo = montar_com_o_reset(ctx, reset, onde=f"no time do {self.quem}")
        if motivo:
            raise ErroDeCave(motivo)

    def _so_com_personagem(self, membros: list[str]) -> list[str]:
        """Sem nick não há o que digitar na Block List."""
        com_nick = [m for m in membros if self._nick(m)]
        for login in set(membros) - set(com_nick):
            self.ctx.log.warning("[%s] ainda não tem personagem conhecido; não dá "
                                 "para convidar.", login)
        return com_nick

    def _time_a_desfazer(self, membros: list[str]) -> bool:
        """O time do jogo tem gente de fora da lista, ou outra líder?

        O FaustoBot desfazia SEMPRE antes de convidar. Com o convite do APP, que
        só chama quem falta, desfazer só serve quando o time não é o desta
        lista: os "só LW" que ficaram de fora (`_ativos`) e um time antigo.

        `com_gente_de_fora` (CWC, usuário, 15/12/2026): quem não é do bot está ali
        de propósito. Só desfaz sobra de time só de contas do bot com outra líder.
        """
        nomes = self._nomes_no_time()
        if not nomes:
            return False
        eu = self._meu_nick().lower()
        if self.com_gente_de_fora:
            do_bot = {self._nick(c.login).lower() for c in self.ctx.config.accounts} - {""}
            return nomes[0] != eu and all(n in do_bot | {eu} for n in nomes)
        esperados = {self._nick(m).lower() for m in membros} | {eu}
        return nomes[0] != eu or any(n not in esperados for n in nomes)

    def _montar_como_lider(self, membros: list[str],
                           esperados: list[str] | None = None, novo: bool = False) -> None:
        ctx = self.ctx
        membros = self._so_com_personagem(membros)
        if not membros:
            return
        if ((novo and self._nomes_no_time())
                or self._time_a_desfazer(self._so_com_personagem(esperados or membros))):
            self.desfazer()
        ctx.log.info("Montando o time...")
        # O recado vai para TODOS, inclusive quem já está no time: o membro só sai
        # da espera com ele (`_aceitar_como_membro`).
        for login in membros:
            CoordenadorDeGrupo.send(login, SINAL_DE_ACEITAR)
        sup, memoria = ComoSup(ctx, ctx.account, membros), ctx.memory

        def continua() -> bool:
            """O `montar_o_time` roda num `ctx` próprio, que não vê o Hollow ser
            desligado pela interface: a pergunta é a deste `ctx`."""
            try:
                ctx.raise_if_stopped()
            except (FarmDesligado, StopRequested):
                return False
            return True

        def convidar() -> None:
            self.andador.conferir()
            montar_o_time(sup, memoria, definir_pick_mode=False, continuar=continua)

        # O teto é o do seguidor do APP (`esperar_o_lider_montar`): o pior caso
        # de uma montagem, por membro.
        teto = ESPERA_PELA_RESPOSTA * TENTATIVAS_POR_MEMBRO * len(membros)
        if espera.ate(lambda: falta_alguem(sup, memoria) == [], ctx=ctx, teto=teto,
                      passo=PASSO_DE_ESPERAR_O_TIME, agir=convidar,
                      o_que=f"{self.quem.lower()}.time_cheio"):
            ctx.log.info("Time completo.")
            return
        ainda = ", ".join(self._nick(m) for m in membros if not self.no_time(m))
        ctx.log.warning("Desisti de montar o time depois de %.0f s. Faltam: [%s]",
                        teto, ainda)

    def _aceitar_como_membro(self, login_da_lider: str) -> None:
        ctx = self.ctx
        sup = ComoSup(ctx, None, [])
        ctx.log.info("Esperando o convite do time.")
        # NUM TIME QUE NÃO É O DA LÍDER, SAI (29/11/2026, ao vivo: a Fada
        # emprestada do APP ficou no time do APP e o convite da conta01 não
        # entrava). Antes só desfazia se fosse a líder dele; membro comum ficava.
        self.sair_de_time_sem_a_lider(login_da_lider)
        login = ctx.account.login
        # O sinal de vida é o que faz a líder me convidar (`time_do_app._esta_de_pe`).
        while CoordenadorDeGrupo.message_of(login) != SINAL_DE_ACEITAR:
            ctx.wait_if_paused()
            publicar_que_estou_de_pe(sup, ctx.memory)
            ctx.tick(PASSO_DE_ESPERAR_O_SINAL)
        CoordenadorDeGrupo.send(login, "")
        self._aceitar_ate_entrar(sup, login_da_lider)
        ctx.log.info("Convite do time aceito.")

    def garantir_como_membro(self, login_da_lider: str) -> None:
        """Antes da porta da cave: sem time o pedido de entrada não passa.

        Quem não passou por Stone City (veio direto de Clear Water Dam) ainda não
        está no time. NÃO espera o recado `acceptTeam`: aceita o convite que
        aparecer, publicando o sinal de vida para a líder convidar. Com teto: a
        líder pode estar a minutos de chegar à porta (Stone City, MDV).
        """
        ctx = self.ctx
        if self._no_time_da_lider(login_da_lider):
            return
        ctx.log.info("%s: fora do time da líder; espero o convite antes da porta do %s.",
                     self.quem, self.cave_da_porta)
        self.sair_de_time_sem_a_lider(login_da_lider)   # num time alheio o convite não entra
        ultimo_aviso = [time.monotonic()]

        def aceitar() -> None:
            self.aceitar_um_passo(login_da_lider)
            if time.monotonic() - ultimo_aviso[0] >= CADENCIA_DO_AVISO_DO_TIME:
                ultimo_aviso[0] = time.monotonic()
                ctx.log.info("%s: ainda sem o time da líder; esperando o convite.", self.quem)

        if not espera.ate(lambda: self._no_time_da_lider(login_da_lider), ctx=ctx,
                          teto=TETO_DO_TIME_NA_PORTA, passo=PASSO_DO_ACEITE, agir=aceitar,
                          o_que=f"{self.quem.lower()}.time_na_porta"):
            # Não derruba a run (revisão, 23/11/2026): a líder ainda pode estar no
            # caminho; o reconvite de dentro do SSC resolve.
            ctx.log.warning("%s: %.0f s sem o convite da líder; sigo para a porta.",
                            self.quem, TETO_DO_TIME_NA_PORTA)

    def aceitar_um_passo(self, login_da_lider: str) -> None:
        """Um passo do aceite, fora do time da líder: o sinal de vida (a líder só
        convida quem o tem, `time_do_app._esta_de_pe`), o recado `acceptTeam`
        consumido e o convite aceito, se houver."""
        ctx = self.ctx
        if self._no_time_da_lider(login_da_lider):
            return
        self._meu_nick()
        login = ctx.account.login
        ctx.wait_if_paused()
        publicar_que_estou_de_pe(ComoSup(ctx, None, []), ctx.memory)
        if CoordenadorDeGrupo.message_of(login) == SINAL_DE_ACEITAR:
            CoordenadorDeGrupo.send(login, "")
        if not self.aceitador.check_and_accept():
            self._abrir_o_convite_minimizado()

    def sair_de_time_sem_a_lider(self, login_da_lider: str) -> None:
        """Num time sem a líder (sobra da HH com o reset), o convite dela não entra:
        sai antes (desfaz, se este é o líder dele)."""
        nomes = self._nomes_no_time()
        if not nomes or self._no_time_da_lider(login_da_lider):
            return
        self.ctx.log.info("Num time sem a líder (%s); saindo para receber o convite.",
                          ", ".join(nomes))
        if nomes[0] == self._meu_nick().lower():
            self.desfazer()
            return
        # MEMBRO: o mesmo "clica, confere, repete" do `desfazer` (29/11/2026: a
        # emprestada do APP tem de sair do time de lá para o convite entrar).
        for _ in range(TENTATIVAS_DE_DESFAZER):
            if self._tamanho() <= 0:
                return
            self.ctx.wait_if_paused()
            self.sair(dismiss=False)
        if self._tamanho() > 0:
            self.ctx.log.warning("Não consegui sair do time (%s): o convite da líder "
                                 "não vai entrar.", ", ".join(self._nomes_no_time()))

    def _no_time_da_lider(self, login_da_lider: str) -> bool:
        """No time da líder; sem o nick dela, qualquer time serve (o `AcceptCave`)."""
        if self._nick(login_da_lider):
            return self.no_time(login_da_lider)
        return self._tamanho() > 0

    def _aceitar_ate_entrar(self, sup: ComoSup, login_da_lider: str) -> None:
        """`TeamBuilder.AcceptCave`: sem limite de tempo, até entrar no time da líder."""
        ctx = self.ctx
        self._meu_nick()
        # DUAS LEITURAS SEGUIDAS, um passo de aceite entre elas: logo depois de a
        # líder desfazer, a memória deste cliente ainda pode mostrar o time antigo
        # com ela dentro, e uma leitura só sairia daqui sem aceitar nada.
        seguidas = 0
        while seguidas < LEITURAS_NO_TIME_PARA_SAIR:
            if self._no_time_da_lider(login_da_lider):
                seguidas += 1
            else:
                seguidas = 0
                publicar_que_estou_de_pe(sup, ctx.memory)
                if not self.aceitador.check_and_accept():
                    self._abrir_o_convite_minimizado()
            ctx.wait_if_paused()
            ctx.tick(PASSO_DO_ACEITE)

    def _abrir_o_convite_minimizado(self) -> None:
        """O "!" na tela: um clique abre a caixa, e o Ok fica para a volta seguinte."""
        ctx = self.ctx
        quadro = capture_window(ctx.hwnd)
        modelo = ctx.templates.load(ICONE_DO_CONVITE)
        if quadro is None or modelo is None:
            return
        x, y = ponto_na_tela(ctx, *ICONE_DO_CONVITE_NA_BASE, Anchor.TOP_LEFT)
        folga = FOLGA_DO_ICONE_DO_CONVITE
        ponto = find_template(quadro, modelo, threshold=PRECISAO_DO_ICONE_DO_CONVITE,
                              region=(max(0, x - folga), max(0, y - folga), 2 * folga, 2 * folga))
        if ponto is not None:
            ctx.click(ponto)

    def pick_mode_free(self) -> None:
        """`TeamBuilder.SetPickModeFree`, pela mecânica já provada de `bot/pick_mode.py`."""
        self.ctx.log.info("Colocando o Pick Mode em Free.")
        pick_mode_free(self.ctx, self.ctx)
        self.ctx.tick(ESPERA_DEPOIS_DO_PICK_MODE)


__all__ = ["SINAL_DE_ACEITAR", "TimeDeCave"]
