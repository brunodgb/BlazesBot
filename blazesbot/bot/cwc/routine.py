"""A rotina da Chill Wind Cave, sobre o laço comum (`bot/rotina_de_cave.py`).

    SITUAR -> VIAGEM -> IR -> CHEFE (x3) -> IR -> GUARDIOES -> CHEFE -> FIM
                        morte: REVIVER -> SITUAR

Uma run só: morto o último chefe, a conta para DENTRO da cave e avisa.

O time pode ter gente de fora do bot, inclusive o líder. As esperas do
coordenador são só entre as contas do bot (`contas_da_cwc`), todas com teto; o
que acontece no jogo (chefe morto, gente perto) é lido do jogo, não de recado.

A config é `settings.cwc` (`core/opcoes_da_cwc.py`); o time é o da aba Time.
O que já foi provado no jogo e o que falta: `docs/decisoes/cwc.md`.
"""
from __future__ import annotations

import math
import time
from enum import Enum, auto

from ...config import CAVE_CWC
from ...core.caixas_do_reviver import ok_da_caixa_de_reviver, ok_do_convite_da_fada
from ...core.rota import distancia
from .. import emprestimo, pick_mode
from ..andador_de_cave import ErroDeCave, MorteNaCave
from ..context import BotContext
from ..conversa_com_npc import TETO_DO_TELEPORTE
from ..coordenador_de_grupo import AbortoDoGrupo, CoordenadorDeGrupo
from ..esconder import EsconderOsJogadores
from ..morte import morte_confirmada
from ..navegacao import Navigator
from ..rotina_de_cave import RotinaDeCave
from .guardioes import GuardioesDaCwc
from .luta import (
    MANA_PARA_SEGUIR,
    MORTO,
    PROP_FADA,
    SEM_DANO,
    SEM_PROGRESSO,
    LutaDaCwc,
    VigiaDaMorte,
)
from .mapa_cwc import (
    ANEL,
    CHEFES,
    GUARDIOES,
    PONTO_DE_CHAMAR_O_XINDZI,
    ROTA_DO_NPC,
    ROTAS,
)
from .viagem import DENTRO, NADA_PASSOU, PROP_PASSOU, ViagemDaCwc, andador_da_cwc

ULTIMA = len(CHEFES) - 1

# Ligada já dentro da sala, a até isto da limpeza: vai direto a ela, sem a rota
# (22/12/2026: perto do Xindzi, a rota travou 5 vezes e a função desligou).
PERTO_DA_LIMPEZA = 60
# Mais longe que isto do tank de uma sala anterior, ela ainda não foi atravessada.
LONGE_DA_SALA = 60
# Espera das outras contas do bot em cada sala. NÃO medido.
TETO_DA_SALA = 240.0
# Espera de quem é de fora chegar perto antes do chefe: passado o teto, segue. NÃO medido.
TETO_DO_TIME_PERTO = 60.0
# Líder de fora, 1º chefe vivo e ninguém do time à vista: espera o time entrar. NÃO medido.
TETO_DO_TIME_ENTRAR = 900.0
# Líder de fora: quanto procurar o chefe na lista ao chegar à sala. NÃO medido.
TETO_PARA_VER_O_CHEFE = 4.0
# O Xindzi faz ronda de (79,80) a (86,127), fora de vista na ponta de lá, e volta a cada
# 27 a 29 s (7 voltas medidas, 22/12/2026). Antes de o dar por morto e antes de ir
# chamá-lo, espera-se uma volta inteira: com 4 s, a conta01 o deu por morto, vivo.
TETO_DA_RONDA_DO_XINDZI = 32.0
# A lista de entidades mostrou o Tang a 30 u e o perdeu a 39 (19/12/2026); o Xindzi, a
# 38 (22/12/2026). De (78,74), o ponto da luta, são 28,6 u até o lugar dele.
ALCANCE_DE_VER_O_CHEFE = 30
# Depois do último chefe: quanto esperar as janelas de dado antes de parar. NÃO medido.
TETO_DO_DADO_NO_FIM = 20.0
PASSO_DO_DADO_NO_FIM = 0.5
# Antes do último chefe, as contas do bot no HP seguro. NÃO medido.
TETO_DO_HP_DO_TIME = 90.0
# Sala 1: quanto esperar quem puxa trazer o chefe até o tank. NÃO medido.
TETO_DA_PUXADA = 120.0
CHEFE_NO_TANK = 10
# De volta ao tank, quanto quem puxou espera o chefe chegar. NÃO medido.
TETO_DO_CHEFE_CHEGAR = 20.0
TETO_DOS_GUARDIOES = 600.0
# Morte: a Fada tem até 1 min (usuário, `docs/REGRAS-DO-JOGO.md`); o jogo revive
# sozinho em ~5 min.
PRAZO_DA_FADA_PARA_REVIVER = 60.0
TETO_PARA_REVIVER = 330.0
PASSO_DO_REVIVER = 0.5
# Freio: falhas sem avançar de sala.
FALHAS_PARA_PARAR = 5
# A Fada anda por último (usuário, 20/12/2026: na frente, ela morre): sai
# `ESPERA_DA_FADA_ATRAS` depois que a primeira outra conta do bot partiu, que já
# puxou os mobs do caminho (número do usuário). O teto, se ninguém partir: 20 s,
# também do usuário (21/12/2026).
TETO_DA_FADA_POR_ULTIMO = 20.0
ESPERA_DA_FADA_ATRAS = 5.0
# A sala para onde a conta partiu e se ela anda por último (Fada e quem fica longe sem
# atacar, usuário, 22/12/2026), no coordenador.
PROP_SALA, PROP_POR_ULTIMO = "sala", "porultimo"
# Recuperando a mana depois do chefe: a Fada continua esperando esta conta partir.
PROP_DESCANSANDO = "descansando"


class CwcState(Enum):
    SITUAR = auto()      # dentro ou fora da cave?
    VIAGEM = auto()      # Stone City até dentro
    IR = auto()          # até o ponto da sala (passando pelas anteriores)
    GUARDIOES = auto()   # os 5 antes do último chefe
    CHEFE = auto()       # limpeza, time, puxada e a luta no papel da conta
    REVIVER = auto()
    FIM = auto()         # para dentro da cave


def sala_da_posicao(eu: tuple[int, int] | None) -> int:
    """A sala (0..3) do ponto gravado mais perto de `eu`; sem posição, 0."""
    if eu is None:
        return 0
    pontos = []
    for i, chefe in enumerate(CHEFES):
        rotas = [chefe.rota, chefe.saida] + (["ateOPrimeiroChefe"] if i == 0 else [])
        pontos += [((x, y), i) for nome in rotas if nome for x, y, _, _ in ROTAS[nome]]
        pontos += [(chefe.posicao, i), (chefe.tank, i), (chefe.apoio, i)]
    pontos += [(p, ULTIMA) for p in (*ANEL, *(g.luta for g in GUARDIOES))]
    return min(pontos, key=lambda par: distancia(eu, par[0]))[1]


def contas_da_cwc(config, conta) -> list[str]:
    """O time do bot, líder primeiro, ou `[]` se `conta` está sozinha.

    A lista é a da aba Time da líder, como no Hollow. Só entra quem está com a
    CWC ligada: esperar uma conta que não vai roda o teto em cada sala.
    """
    if not conta.cwc_farm:
        return []
    lider = config.lider_do_hollow(conta, "cwc_farm") or conta
    ligadas = {c.login.strip().lower(): c.login for c in config.accounts
               if c.login and c.cwc_farm and c is not lider}
    membros = dict.fromkeys(ligadas[k] for x in lider.settings.app.time_logins
                            if (k := str(x).strip().lower()) in ligadas)
    return [lider.login, *membros] if membros else []


class CwcRoutine(RotinaDeCave):
    """A CWC de uma conta."""

    NOME = "CWC"
    CAVE = CAVE_CWC
    LARGADA = "largada da CWC"
    PASSO_DENTRO = 0.05
    PASSO_FORA = 0.3
    ESTADO_INICIAL = CwcState.SITUAR
    ESTADO_DE_RECUPERAR = CwcState.REVIVER
    ESTADOS_DENTRO_DA_CAVE = frozenset({
        CwcState.SITUAR, CwcState.IR, CwcState.GUARDIOES, CwcState.CHEFE,
        CwcState.REVIVER, CwcState.FIM})
    # SITUAR não entra: roda também fora da cave, antes de saber onde está.
    ESTADOS_SEM_F12 = ESTADOS_DENTRO_DA_CAVE - {CwcState.SITUAR}
    ABORTOS_DE_ESTADO = (ErroDeCave, MorteNaCave, AbortoDoGrupo)

    def __init__(self, ctx: BotContext) -> None:
        self.ctx = ctx
        self.cfg = ctx.settings.cwc
        self.andador = andador_da_cwc(ctx)
        self.combat = LutaDaCwc(ctx, self.andador, self.cfg)
        self.nav = Navigator(ctx, exigir_montaria=False)
        self.viagem = ViagemDaCwc(ctx, self.andador, self.combat, self.nav, self._descansar)
        self.guardioes = GuardioesDaCwc(ctx, self.andador, self.combat, self.viagem.conversa)
        self.esconder = EsconderOsJogadores(ctx)
        self.state = CwcState.SITUAR
        self.equipe: CoordenadorDeGrupo | None = None
        self._zerar()

    def _zerar(self) -> None:
        """Início novo: nada da vez anterior vale (a sala volta a sair da posição)."""
        ctx = self.ctx
        self.guardioes.zerar()
        eu = ctx.account.login
        # O líder ser de fora é do time: vale o da conta líder, não o de cada uma.
        lider = ctx.config.lider_do_hollow(ctx.account, "cwc_farm") or ctx.account
        self.lider_de_fora = lider.settings.cwc.lider_de_fora
        if lider is ctx.account and not self.lider_de_fora:
            self._chamar_o_time()
        self.contas = contas_da_cwc(ctx.config, ctx.account) or [eu]
        self.coordeno = self.contas[0] == eu
        self._sala = 0
        self._falhas_na_sala = 0

    def _chamar_o_time(self) -> None:
        """Líder no bot: liga a CWC em quem está na aba Time dela, como o
        `reclamar_o_time` do Hollow (usuário, 20/12/2026: só a líder dá a largada)."""
        ctx = self.ctx
        por_login = {c.login.strip().lower(): c for c in ctx.config.accounts if c.login}
        mudou = False
        for x in ctx.account.settings.app.time_logins:
            conta = por_login.get(str(x).strip().lower())
            if conta is None or conta is ctx.account or conta.cwc_farm:
                continue
            emprestimo.marcar_se_emprestada(ctx.config, conta, ctx.log)
            ctx.config.definir_funcao_da_conta(conta, CAVE_CWC)
            ctx.log.info("CWC: liguei a CWC em [%s], do time.", conta.login)
            mudou = True
        if not mudou:
            return
        try:
            ctx.config.save()
        except Exception as exc:
            ctx.log.warning("CWC: não consegui gravar a CWC ligada no time: %s", exc)

    # -- o laço comum ----------------------------------------------------------

    def run(self, *args, **kwargs) -> None:
        # O supervisor reaproveita a instância. Função que continuou ligada (memória
        # ilegível) não é início novo, e o progresso fica (o sinal do Hollow).
        em_andamento = self.ctx.caves_em_andamento
        if self.CAVE not in em_andamento:
            self._zerar()
        try:
            super().run(*args, **kwargs)
        finally:
            if self.equipe is not None:
                self.equipe.dispose()
                self.equipe = None
            if self.ctx.account.cave_ligada == self.CAVE:
                em_andamento.add(self.CAVE)
            else:
                em_andamento.discard(self.CAVE)

    def _morto(self) -> bool:
        return morte_confirmada(self.ctx.memory.hp)

    def _guard(self) -> None:
        self.ctx.raise_if_stopped()
        self.ctx.wait_if_paused()
        self.ctx.check_watchdog()
        if self.state is not CwcState.REVIVER and self._morto():
            self.ctx.log.warning("CWC: morri; revivo e volto.")
            self.state = CwcState.REVIVER

    def _falhar(self, mensagem: str, *args: object) -> None:
        self.combat.fim_da_luta = None
        if self._morto():
            self.state = CwcState.REVIVER
            return
        self.ctx.log.warning("CWC: erro no caminho (%s).", mensagem % args if args else mensagem)
        self._falhou = True
        self._falhas_na_sala += 1
        if self._falhas_na_sala >= FALHAS_PARA_PARAR:
            self._desligar_a_funcao(
                f"CWC parada: {self._falhas_na_sala} falhas seguidas sem avançar.")
        self.state = CwcState.SITUAR

    def _antes_do_laco(self) -> None:
        self.andador.preparar_o_minimapa()

    def _ao_comecar(self) -> None:
        self.viagem.time._meu_nick()    # o painel do time é lido pelo nick
        self.equipe = CoordenadorDeGrupo.join(
            self.ctx, self.coordeno, self.contas[0], self.contas[1:])
        self.combat.publicar(self.equipe)
        self.combat.invocar_e_alimentar()
        self.ctx.apply_camera()

    def _a_cada_volta(self) -> None:
        self.combat.publicar(self.equipe)
        self.equipe.set_prop(PROP_POR_ULTIMO, "1" if self._anda_por_ultimo() else "0")
        self.combat.rolar_os_dados()

    # -- os estados --------------------------------------------------------------

    def _do_situar(self) -> None:
        self.state = (CwcState.IR if self.viagem.onde_estou() == DENTRO
                      else CwcState.VIAGEM)

    def _do_viagem(self) -> None:
        lider_do_jogo = self.coordeno and not self.lider_de_fora
        lider = "" if self.lider_de_fora else self.contas[0]
        if self.coordeno:   # run nova: o que foi liberado na anterior não vale
            self.equipe.set_prop(PROP_PASSOU, str(NADA_PASSOU))
        self.equipe.set_prop(PROP_SALA, "-1")
        self.viagem.ir_ate_dentro(self.equipe, lider_do_jogo, lider,
                                  self.contas[1:] if lider_do_jogo else [])
        self._sala = 0
        self.guardioes.zerar()
        self.state = CwcState.IR

    def _do_ir(self) -> None:
        """Do ponto onde está até o da sala: rota, saída e teleporte das anteriores."""
        if not self.ctx.stats.run_started_at:
            self.ctx.stats.begin_run()
        self.guardioes.sair_da_sala()
        aqui = sala_da_posicao(self.ctx.memory.position())
        alvo = max(self._sala, aqui)
        self._ir_por_ultimo(alvo)
        if self.combat.ataca:   # em combate o jogo não deixa montar
            self.combat.bater_ate_sair_de_combate()
        # Chefe em cima (ligada ao lado dele): o combate não acaba, vai a pé.
        self.combat.montar(desistir_em_combate=self.combat.chefe_em_cima() is not None)
        # Só agora: quem anda por último conta os 5 s a partir daqui, e o pet e a
        # montaria levaram 11 s em 22/12/2026 (a Fada saiu na frente).
        self.equipe.set_prop(PROP_SALA, str(alvo))
        for k in range(aqui, alvo):
            chefe = CHEFES[k]
            # Voltando de uma morte: a sala é atravessada pela rota dela antes da saída.
            eu = self.ctx.memory.position()
            if eu is not None and distancia(eu, chefe.tank) > LONGE_DA_SALA:
                self.andador.andar(chefe.rota)
            if k == 0:
                self.andador.tentar_andar("ateOPrimeiroChefe")
                self.ctx.log.info("CWC: Floating Soul para o Butcher Hell.")
                self.viagem.conversa.teleportar_para(
                    "butcherHell", ROTA_DO_NPC["butcherHell"], TETO_DO_TELEPORTE)
                self.combat.montar()
            else:
                self.andador.andar(chefe.saida)
        self._sala = alvo
        self.ctx.log.info("CWC: indo para a sala do [%s].", CHEFES[alvo].nome)
        if not (aqui == alvo and self._ja_na_sala(CHEFES[alvo])):
            self.andador.andar(CHEFES[alvo].rota)
        self.state = CwcState.GUARDIOES if alvo == ULTIMA else CwcState.CHEFE

    def _ja_na_sala(self, chefe) -> bool:
        """Perto da limpeza (ligada ali, ou de volta): vai direto a ela. `False` = pela rota."""
        longe = None if chefe.limpeza is None else self.andador.distancia(chefe.limpeza)
        return (longe is not None and longe <= PERTO_DA_LIMPEZA
                and self.combat.ir_ao_ponto(chefe.limpeza))

    def _anda_por_ultimo(self) -> bool:
        return self.combat.e_fada or self.combat.parado

    def _ir_por_ultimo(self, sala: int) -> None:
        """A Fada e quem fica longe sem atacar saem `ESPERA_DA_FADA_ATRAS` depois que
        outra conta do bot partiu para a `sala`.

        Só conta quem está na CWC agora (publicou `PROP_POR_ULTIMO`) e vai na frente:
        duas que vão por último não se esperam. Quem é de fora não entra; ninguém partiu, vale o teto.
        A espera de 5 s vale mesmo quando a outra já partiu: depois do chefe as duas
        chegam aqui juntas e a ordem da leitura não diz quem saiu antes.
        """
        if not self._anda_por_ultimo():
            return
        eu = self.ctx.account.login
        outras = [c for c in self.contas
                  if c != eu and CoordenadorDeGrupo.prop_of(c, PROP_POR_ULTIMO) == "0"]
        if not outras:
            return

        def partiu() -> bool:
            return any(int(CoordenadorDeGrupo.prop_of(c, PROP_SALA) or -1) >= sala
                       for c in outras)

        self.ctx.log.info("CWC: vou por último; saio %.0f s depois de %s partir "
                          "para a sala do [%s].", ESPERA_DA_FADA_ATRAS, ", ".join(outras),
                          CHEFES[sala].nome)
        fim = time.monotonic() + TETO_DA_FADA_POR_ULTIMO

        def partiu_ou_venceu() -> bool:
            nonlocal fim
            if any(CoordenadorDeGrupo.prop_of(c, PROP_DESCANSANDO) == "1" for c in outras):
                fim = time.monotonic() + TETO_DA_FADA_POR_ULTIMO
            return partiu() or time.monotonic() >= fim

        self.combat.esperar(partiu_ou_venceu, math.inf, self.equipe)
        if not partiu():
            self.ctx.log.info("CWC: %.0f s sem outra conta partir; sigo.",
                              TETO_DA_FADA_POR_ULTIMO)
            return
        saio = time.monotonic() + ESPERA_DA_FADA_ATRAS
        self.combat.montar()    # leva ~5 s: dentro da espera, não depois dela
        self.combat.esperar(lambda: False, saio - time.monotonic(), self.equipe)

    def _do_guardioes(self) -> None:
        luta, equipe = self.combat, self.equipe
        vigia = VigiaDaMorte(CHEFES[ULTIMA].nome)
        vigia.olhar(self.ctx.memory)
        if vigia.olhar(self.ctx.memory):
            self.state = CwcState.FIM
            return
        equipe.clear_message()
        luta.so_quem_vejo = True
        try:
            # Todas publicadas antes de dividir: senão o que falta marcar sai errado.
            self._reunir(ULTIMA, "CWC guardioes", TETO_DA_SALA)
            self.guardioes.fazer(self.guardioes.meus(equipe, self.contas), equipe)
            if luta.ataca:
                self.guardioes.andar_ate(CHEFES[ULTIMA].apoio)
            self._reunir(ULTIMA + 1, "CWC guardioes feitos", TETO_DOS_GUARDIOES)
        finally:
            luta.so_quem_vejo = False
        self.state = CwcState.CHEFE

    def _do_chefe(self) -> None:
        luta, equipe, chefe = self.combat, self.equipe, CHEFES[self._sala]
        equipe.clear_message()
        # A ORDEM de toda sala (usuário, 22/12/2026): limpar, recuperar, e só então
        # chegar perto do chefe. Olhar o chefe antes levava a conta, montada, por cima
        # dos mobs (o Tang matou a conta01 duas vezes assim em 21/12).
        if chefe.limpeza is not None:
            self._limpar_a_sala(chefe)
        if self._sala == ULTIMA:   # sem limpeza aqui: descansa no seguro e olha o time
            luta.ir_ao_ponto(chefe.seguro)
            luta.descansar_com_teto(self.cfg.use_hp_potion, self.cfg.use_mana_potion)
            if self.coordeno:
                self._esperar_o_hp_do_time()
        luta.desmontar()    # antes do pet: senão ele desmonta e remonta
        luta.invocar_e_alimentar()
        # Ordem dos pontos: salas 0..2, guardiões 3 e 4, último chefe 5.
        ordem = self._sala if self._sala < ULTIMA else ULTIMA + 2
        self._reunir(ordem, f"CWC sala {self._sala}", TETO_DA_SALA)
        if self._sala < ULTIMA and self._o_time_ja_matou(chefe):
            self._pular_a_sala(chefe)
            return
        vigia = VigiaDaMorte(chefe.nome)
        if self.lider_de_fora:
            self._alcancar_o_time(chefe, vigia)
        else:
            self._esperar_o_time_perto(self._quem_chama_ja_passou)
        luta.desmontar()
        if self._sala == 0 and not self.lider_de_fora:
            self._trazer_o_primeiro(chefe, vigia)
            if self._quem_chama_ja_passou():
                self._pular_a_sala(chefe)
                return
        desfecho = luta.no_chefe(chefe, vigia, equipe, ultimo=self._sala == ULTIMA)
        if desfecho == SEM_DANO:
            self.ctx.log.warning("CWC: o último chefe não perde vida; volto aos guardiões.")
            self.guardioes.refazer_os_nao_confirmados()
            if self.coordeno:   # os dois pontos dos guardiões voltam a valer
                equipe.set_prop(PROP_PASSOU, str(ULTIMA - 1))
            self._falhas_na_sala += 1
            if self._falhas_na_sala < FALHAS_PARA_PARAR:
                self.state = CwcState.GUARDIOES
                return
        # Chefe vivo à vista e sem perder vida: não se anda para a sala seguinte.
        if desfecho == SEM_PROGRESSO or (self._sala == ULTIMA and desfecho != MORTO):
            # Só a morte confirmada fecha a run; o resto para dentro, sem contá-la.
            self._desligar_a_funcao(
                f"parada dentro da cave: não confirmei a morte do {chefe.nome} "
                f"({desfecho}). Confira na tela e ligue a CWC de novo se ele estiver vivo.")
        self.ctx.log.info("CWC: [%s] %s.", chefe.nome,
                          "morto" if desfecho == MORTO else "fora de vista, sigo")
        if luta.ataca:
            self._sair_da_luta()
        self._falhas_na_sala = 0
        if self._sala == ULTIMA:
            self.state = CwcState.FIM
            return
        self._sala += 1
        self.state = CwcState.IR

    def _sair_da_luta(self) -> None:
        """Chefe morto: acaba com os mobs e recupera a mana antes da sala seguinte."""
        luta = self.combat
        self.equipe.set_prop(PROP_DESCANSANDO, "1")
        try:
            luta.bater_ate_sair_de_combate()
            if self._sala != ULTIMA:
                luta.descansar_com_teto(0, self.cfg.use_mana_potion, MANA_PARA_SEGUIR)
        finally:
            self.equipe.set_prop(PROP_DESCANSANDO, "0")

    def _pular_a_sala(self, chefe) -> None:
        self.ctx.log.info("CWC: [%s] já não está aqui; o time passou, sigo.", chefe.nome)
        self._falhas_na_sala = 0
        self._sala += 1
        self.state = CwcState.IR

    def _do_reviver(self) -> None:
        """Fada (convite), Saddle, Jackstraw ou o "Ok"; volta no começo da cave."""
        ctx = self.ctx
        inicio = time.monotonic()
        fada = self._ha_fada_viva()
        while (ctx.memory.hp() or 0) <= 0:
            self._guard()
            passou = time.monotonic() - inicio
            if passou >= TETO_PARA_REVIVER:
                self._desligar_a_funcao(
                    "CWC parada: não consegui reviver. Reviva à mão e ligue a CWC de novo.")
            ponto = ok_do_convite_da_fada(ctx.hwnd, ctx.log)
            if ponto is None and not (fada and passou < PRAZO_DA_FADA_PARA_REVIVER):
                ponto = ok_da_caixa_de_reviver(ctx.hwnd, ctx.coords.revive_ok, ctx.log,
                                               ctx=ctx, aceitar_saddle=True)
            if ponto is not None:
                ctx.click(ponto)
            ctx.tick(PASSO_DO_REVIVER)
        ctx.log.info("CWC: revivi.")
        self.combat.invocar_e_alimentar()
        self.state = CwcState.SITUAR

    def _do_fim(self) -> None:
        # O saque do último chefe ainda vai a dado: só para depois dele.
        fim = time.monotonic() + TETO_DO_DADO_NO_FIM
        while time.monotonic() < fim:
            self.combat.conferir()
            self.ctx.tick(PASSO_DO_DADO_NO_FIM)
        self.ctx.fechar_run(ok=True)
        self.ctx.runs_completed += 1
        self._desligar_a_funcao(
            "concluída: o último chefe caiu. A conta fica parada dentro da cave.",
            informativo=True)

    # -- as peças ------------------------------------------------------------------

    def _descansar(self) -> None:
        self.combat.descansar(self.cfg.use_hp_potion, self.cfg.use_mana_potion)

    def _ha_fada_viva(self) -> bool:
        for login in self.equipe.others():
            outro = CoordenadorDeGrupo.ctx_of(login)
            if (outro is not None and CoordenadorDeGrupo.prop_of(login, PROP_FADA) == "1"
                    and (outro.memory.hp() or 0) > 0):
                return True
        return False

    def _reunir(self, ordem: int, rotulo: str, teto: float) -> None:
        """Espera das contas do bot no ponto `ordem` da run.

        O membro só é liberado pelo ÚLTIMO rótulo da coordenadora: voltando de uma
        morte com ela já adiante, esperaria até o teto. Por isso ela publica até
        onde liberou, e quem chega depois (ela também) segue direto.
        """
        equipe = self.equipe
        passou = int(CoordenadorDeGrupo.prop_of(self.contas[0], PROP_PASSOU) or -1)
        if passou >= ordem:
            self.ctx.log.info("CWC: o time do bot já passou daqui; sigo.")
            return
        self._refazer_o_time()

        def esperando() -> None:
            self.combat.passo_de_cura(equipe)
            if self.coordeno:
                self._convidar_quem_caiu()
            elif self.viagem.time._tamanho() <= 0:
                self.viagem.time.aceitar_um_passo(self._lider_do_jogo())

        equipe.get_ready(rotulo, teto=teto, on_wait=esperando)
        if self.coordeno:
            equipe.set_prop(PROP_PASSOU, str(max(passou, ordem)))

    def _lider_do_jogo(self) -> str:
        """O login de quem lidera no jogo, ou "" se for gente de fora."""
        return "" if self.lider_de_fora else self.contas[0]

    def _refazer_o_time(self) -> None:
        """Quem caiu do time dentro da cave volta a ele: a coordenadora convida, a
        conta sem time espera o convite (com o teto da porta)."""
        if self.coordeno:
            self._convidar_quem_caiu()
        elif self.viagem.time._tamanho() <= 0:
            self.viagem.time.garantir_como_membro(self._lider_do_jogo())

    def _convidar_quem_caiu(self) -> None:
        """Só conta do bot viva e SEM time. Lista vazia nunca chega ao `montar`:
        com reset configurado ele sairia do time."""
        if self.lider_de_fora:
            return
        time_ = self.viagem.time
        faltam = []
        for login in self.contas[1:]:
            outro = CoordenadorDeGrupo.ctx_of(login)
            if (outro is not None and (outro.memory.hp() or 0) > 0
                    and outro.memory.tamanho_do_time() == 0 and not time_.no_time(login)):
                faltam.append(login)
        if faltam:
            self.ctx.log.info("CWC: fora do time: [%s]; convidando.", ", ".join(faltam))
            time_.montar(True, self.contas[0], faltam, esperados=self.contas[1:])
            pick_mode.dice(self.ctx)

    def _esperar_o_hp_do_time(self) -> None:
        """O "Checking team hp" do C#: eu e as contas do bot no HP seguro de cada uma."""
        def seguro() -> bool:
            if self.combat.hp() < self.cfg.safe_hp:
                return False
            for login in self.contas[1:]:
                outro = CoordenadorDeGrupo.ctx_of(login)
                vida = None if outro is None else outro.memory.vida_pct()
                if vida is not None and vida < outro.settings.cwc.safe_hp:
                    return False
            return True

        if not self.combat.esperar(seguro, TETO_DO_HP_DO_TIME, self.equipe):
            self.ctx.log.warning("CWC: o time não chegou ao HP seguro em %.0f s; sigo.",
                                 TETO_DO_HP_DO_TIME)

    def _esperar_o_time_perto(self, dispensa=lambda: False) -> None:
        """Todos do time do jogo à vista (quem é de fora também), com teto."""
        def perto() -> bool:
            return dispensa() or all(visto for _, _, visto in self.combat._companheiros())

        if not self.combat.esperar(perto, TETO_DO_TIME_PERTO, self.equipe):
            self.ctx.log.info("CWC: não vejo o time todo depois de %.0f s; sigo.",
                              TETO_DO_TIME_PERTO)

    def _quem_chama(self) -> str | None:
        """A conta que chama o Xindzi: a primeira do bot que ataca."""
        return self.guardioes.quem_cobre(self.equipe, self.contas)

    def _sou_quem_chama(self) -> bool:
        return self._quem_chama() == self.ctx.account.login

    def _quem_chama_ja_passou(self) -> bool:
        """Quem chama já partiu para outra sala: o chefe desta está morto."""
        quem = self._quem_chama()
        return (quem is not None and quem != self.ctx.account.login
                and int(CoordenadorDeGrupo.prop_of(quem, PROP_SALA) or -1) > self._sala)

    def _limpar_a_sala(self, chefe) -> None:
        """No ponto da limpeza: os mobs que vieram junto e o descanso."""
        luta = self.combat
        luta.ir_ao_ponto(chefe.seguro if luta.parado else chefe.limpeza)
        luta.desmontar()
        if not luta.ataca:
            return
        luta.limpar_no_ponto(chefe)
        if chefe.puxar is not None and self._sou_quem_chama():
            luta.puxar_para_a_limpeza(chefe, self.equipe)
        luta.descansar_com_teto(self.cfg.safe_hp, self.cfg.use_mana_potion)

    def _o_time_ja_matou(self, chefe) -> bool:
        """De onde o chefe é visto, ele não está (ou está morto). Vale para todo
        líder: as contas do Bob (líder no bot) ficaram presas no Xindzi já morto
        (20/12/2026). Só depois da limpeza e do descanso, e só quem chama vai olhar
        (`mirantes`, do mais longe ao mais perto: o Xindzi anda); as outras contas
        sabem pela sala para onde ele partiu.

        Ao vivo (19/12/2026): a conta01 limpou a sala do Tang, descansou e esperou o
        time, 3 min ao todo, sem ver que o chefe estava longe. A lista de entidades
        só alcança uns 30 u: não ver só vale como "morto" de perto do lugar dele, e
        quem não chega lá não conclui nada.
        """
        if not self._sou_quem_chama():
            return self._quem_chama_ja_passou()
        vigia = VigiaDaMorte(chefe.nome)

        def achei() -> bool:
            return vigia.olhar(self.ctx.memory) or vigia.a_vista

        for ponto in chefe.mirantes:
            if achei():
                break
            self.combat.ir_ao_ponto(ponto)
            self.combat.esperar(
                achei, TETO_DA_RONDA_DO_XINDZI if self._sala == 0 else TETO_PARA_VER_O_CHEFE,
                self.equipe)
        if vigia.morto:
            return True
        longe = self.andador.distancia(chefe.posicao)
        return not vigia.a_vista and longe is not None and longe <= ALCANCE_DE_VER_O_CHEFE

    def _alcancar_o_time(self, chefe, vigia: VigiaDaMorte) -> None:
        """Líder de fora: o time pode já estar no chefe, ou além dele.

        Ao vivo (19/12/2026): a conta01 esperou 3 min no começo da sala 1, de onde
        não se vê nem o chefe nem o time, que já o tinha matado. Vai até onde o
        chefe é visto; sem ele à vista, ou com ele já apanhando, não espera ninguém.
        """
        if self._sala == 0:
            self.combat.ir_ao_ponto(chefe.mirantes[0])
        if vigia.olhar(self.ctx.memory) or not vigia.a_vista or (vigia.vida or 0) < 100:
            return
        if self._sala == 0:
            self.ctx.log.info("CWC: [%s] vivo; espero o time chegar.", chefe.nome)
            self.combat.esperar(
                lambda: (vigia.olhar(self.ctx.memory) or not vigia.a_vista
                         or (vigia.vida or 0) < 100
                         or any(visto for _, _, visto in self.combat._companheiros())),
                TETO_DO_TIME_ENTRAR, self.equipe)
        self._esperar_o_time_perto(lambda: (
            vigia.olhar(self.ctx.memory) or (vigia.vida or 0) < 100))

    def _trazer_o_primeiro(self, chefe, vigia: VigiaDaMorte) -> None:
        """Sala 1: o chefe é trazido ao tank por quem chama; o resto espera na limpeza."""
        luta = self.combat

        def no_tank() -> bool:
            if vigia.olhar(self.ctx.memory):
                return True
            return (vigia.a_vista and vigia.pos is not None
                    and distancia(vigia.pos, chefe.tank) <= CHEFE_NO_TANK)

        if no_tank():
            return
        if self._sou_quem_chama():
            self.ctx.log.info("CWC: vou a pé ao ponto da luta com o [%s].", chefe.nome)
            luta.ir_ao_ponto(chefe.tank)
            if not luta.esperar(no_tank, TETO_DA_RONDA_DO_XINDZI, self.equipe):
                self.ctx.log.info("CWC: o [%s] não veio; vou chamá-lo e volto.", chefe.nome)
                luta.ir_ao_ponto(PONTO_DE_CHAMAR_O_XINDZI)
                luta.chamar(vigia)
                luta.ir_ao_ponto(chefe.tank)
                luta.esperar(no_tank, TETO_DO_CHEFE_CHEGAR, self.equipe)
            return
        if not luta.esperar(lambda: no_tank() or self._quem_chama_ja_passou(),
                            TETO_DA_PUXADA, self.equipe):
            self.ctx.log.warning("CWC: ninguém trouxe o [%s] em %.0f s; sigo.",
                                 chefe.nome, TETO_DA_PUXADA)


__all__ = ["CwcRoutine", "CwcState", "sala_da_posicao"]
