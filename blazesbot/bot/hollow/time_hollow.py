"""O time do Hollow: os papéis, o grupo e a chegada ao SSC.

A montagem do time (convidar, aceitar, sair, Pick Mode) subiu para
`bot/time_de_cave.py`; aqui ficam `TimeDoHollow` (o nome da cave nos logs), quem é
quem no grupo e a barreira de dentro do SSC.
"""
from __future__ import annotations

import time
from typing import Any

from ...config import CAVE_HOLLOW
from ...core.rota import distancia
from .. import emprestimo
from ..context import BotContext
from ..coordenador_de_grupo import CoordenadorDeGrupo
from ..espera_do_reseter import so_com_o_reset
from ..time_de_cave import SINAL_DE_ACEITAR, TimeDeCave
from ..time_do_app import _esta_de_pe
from .andador import (
    PROP_CONTA_FRACA,
    PROP_HOLLOW,
    PROP_SO_LW,
    Andador,
)
from .mapa_hollow import dentro_do_ssc


class TimeDoHollow(TimeDeCave):
    """O time de uma conta no Hollow."""

    def __init__(self, ctx: BotContext, andador: Andador) -> None:
        super().__init__(ctx, andador, "Hollow", "SSC")


__all__ = ["SINAL_DE_ACEITAR", "TimeDoHollow"]


# -- papéis: quem é quem no grupo (era `papeis.py`, fundido em 21/11/2026) ------
#
# Quem é quem no grupo do Hollow, resolvido na largada.
# 
# Porte do `ClaimHollowTeam` (`Bot/BotManager.cs`), do `SetUpLwOnly` e do `WaitProps`
# (`Caves/HollowBot.cs`). A lista é `settings.app.time_logins`, como no PCP: quem tem
# lista e não está na de outra conta com a função Hollow é a líder; quem está na lista
# é membro. Sem lista e fora de lista, a conta roda sozinha, como uma líder sem time.

# As contas iniciam juntas: até isto esperando as outras publicarem.
TETO_DAS_PROPRIEDADES = 10.0
PASSO_DAS_PROPRIEDADES = 0.2

# As propriedades que cada conta publica para as outras.
PROP_FADA = "fairy"
PROP_CURANDEIRA = "healer"
PROP_FRACO = "weak"
PROP_HP_SEGURO = "safeHp"
PROP_LW = "lwRun"
# Por onde a conta vai neste começo de run: a líder só espera em Stone City quem passa
# por lá. "pendente" = a conta ainda não decidiu (a larga lê a location()).
PROP_DESTINO = "destino"
DESTINO_PENDENTE = "pendente"
DESTINO_STONE = "stone"
DESTINO_DIRETO = "direto"    # já em MDV ou em Clear Water Dam: não passa por Stone City
# Quanto a líder espera uma conta decidir o destino; depois trata como "passa por
# Stone", o comportamento de antes. NÃO medido: a decisão vem logo depois do join.
TETO_DO_DESTINO = 60.0


def prop(nome: str, chave: str) -> bool:
    return CoordenadorDeGrupo.prop_of(nome, chave) == "1"


def publicar(ctx: BotContext, grupo: CoordenadorDeGrupo, e_lider: bool, e_fada: bool) -> None:
    """`Publish`: o que as outras contas consultam (a líder decide quem recebe o "ready")."""
    cfg = ctx.settings.hollow
    marcas = {
        PROP_FADA: e_fada,
        PROP_CURANDEIRA: e_fada and cfg.fairy_heal_only,
        PROP_FRACO: cfg.weak_char,
        PROP_CONTA_FRACA: cfg.conta_fraca,
        PROP_HOLLOW: cfg.hollow_run,
        PROP_LW: cfg.lw_run,
        PROP_SO_LW: not e_lider and not cfg.hollow_run and cfg.lw_run,
    }
    for chave, ligada in marcas.items():
        grupo.set_prop(chave, "1" if ligada else "0")
    grupo.set_prop(PROP_HP_SEGURO, str(cfg.hollow_safe_hp))


def _da_lista(conta, config) -> list[str]:  # sem Hollow: sem emprestadas (04/12)
    lista = [str(x).strip() for x in conta.settings.app.time_logins if str(x).strip()]
    return [x for x in lista if conta.settings.hollow.hollow_run or not emprestimo.lider_do_app(config, x)]


def papel(config, conta) -> tuple[bool, str, list[str]]:
    """(é líder, login da líder, membros que existem)."""
    lider = config.lider_do_hollow(conta)
    if lider is not None:
        return False, lider.login, []
    eu = conta.login.lower()
    existem = {c.login.lower() for c in config.accounts if c.login}
    membros = [x for x in _da_lista(conta, config) if x.lower() != eu and x.lower() in existem]
    return True, conta.login, membros


def logins_do_grupo(config, conta) -> list[str]:
    """Os logins do grupo, líder primeiro, ou `[]` se for solo (o supervisor usa)."""
    if not conta.hollow_farm:
        return []
    lider = config.lider_do_hollow(conta) or conta
    membros = papel(config, lider)[2]
    return [lider.login, *membros] if membros else []


def reclamar_o_time(ctx: BotContext, zerar: bool) -> bool:
    """`ClaimHollowTeam`: a função Hollow em quem está na lista. `True` = há o que gravar."""
    config, cfg = ctx.config, ctx.settings.hollow
    if zerar:
        ctx.log.info("Zerando o progresso do Hollow.")
        cfg.zerar_progresso()
        ctx.log.info("Progresso do Hollow zerado.")
    mudou = zerar
    por_login = {c.login.lower(): c for c in config.accounts if c.login}
    for login in _da_lista(ctx.account, config):
        conta = por_login.get(login.lower())
        if conta is ctx.account:
            continue
        if conta is None:
            ctx.log.warning("[%s] não está na lista de contas; pulando.", login)
            continue
        if zerar:
            conta.settings.hollow.zerar_progresso()
            ctx.log.info("[%s]: progresso do Hollow zerado.", login)
        # EMPRÉSTIMO (29/11/2026): conta de um time do APP sai dele por aqui.
        emprestimo.marcar_se_emprestada(config, conta, ctx.log)
        if not conta.hollow_farm:
            config.definir_funcao_da_conta(conta, CAVE_HOLLOW)
            mudou = True
    return mudou


def _esperar_props(ctx: BotContext, nomes: list[str], chave: str) -> None:
    """`WaitProps`."""
    fim = time.monotonic() + TETO_DAS_PROPRIEDADES
    while (time.monotonic() < fim
           and any(CoordenadorDeGrupo.prop_of(n, chave) is None for n in nomes)):
        ctx.tick(PASSO_DAS_PROPRIEDADES)


def arrumar_o_so_lw(ctx: BotContext, grupo: CoordenadorDeGrupo, e_lider: bool, lider: str,
                    membros: list[str]) -> tuple[bool, set[str]]:
    """`SetUpLwOnly`. Devolve (vou sozinho à porta do LW, na líder quem fica fora das esperas)."""
    cfg = ctx.settings.hollow
    if not e_lider:
        if cfg.hollow_run or not cfg.lw_run:
            return False, set()
        _esperar_props(ctx, [lider], PROP_HOLLOW)
        solo = prop(lider, PROP_HOLLOW)
        if solo:
            ctx.log.info("Só LW: vou para a porta do LW e espero o time terminar o Hollow.")
        return solo, set()
    _esperar_props(ctx, membros, PROP_SO_LW)
    if not cfg.hollow_run:
        com_hollow = [m for m in membros if prop(m, PROP_HOLLOW)]
        if com_hollow:
            ctx.log.warning("Hollow: a líder está sem o Hollow e [%s] com ele; o time vai "
                            "travar. Ligue o Hollow na líder ou desligue nos membros.",
                            ", ".join(com_hollow))
        return False, set()
    so_lw = [m for m in membros if prop(m, PROP_SO_LW)]
    for membro in so_lw:
        grupo.set_away(membro, True)
        ctx.log.info("[%s] está só com o LW: espera o time na porta do LW; o Hollow "
                     "segue sem ele.", membro)
    if so_lw and not cfg.lw_run:
        ctx.log.warning("Hollow: [%s] só com o LW, mas a líder está sem o LW; eles vão "
                        "esperar na porta para sempre.", ", ".join(so_lw))
    return False, {m.lower() for m in so_lw}


# -- o time se junta DENTRO do SSC (usuário, 23/11/2026) -----------------------
#
# Cada conta entra na cave assim que chega (quem pega a quest vem de Stone City e
# do MDV; quem já tem ou é ajudante vem direto de Clear Water Dam) e ESPERA
# DENTRO. Com todos dentro, a líder libera e o time faz o caminho até o Hollow.
# Antes era uma sincronia de etapa em cada lugar do caminho, o que só funciona
# com todos na mesma rota.
#
# O sinal de "dentro" é lido pela líder, conta a conta, no `BotContext` da outra:
# `location()` fora de Stone City, do MDV e de Clear Water Dam, e a posição perto
# do ponto de entrada da cave (o 0 da rota `toHollow`). O nome interno do SSC não
# está registrado: o log da leitura ensina.

# O rótulo da liberação. Não vazio de propósito: o `""` já é o do `get_ready` do
# resto da rotina, e um rótulo vazio liberado na líder valeria para este também.
ROTULO_SSC_DENTRO = "ssc-dentro"

# A fila do SSC chega a 12 min por conta (medido pelo usuário); com o time inteiro
# na fila, o teto cobre duas filas e folga. Número NÃO medido.
TETO_DO_TIME_DENTRO = 1500.0
PASSO_DA_BARREIRA_DO_SSC = 1.0
# O aviso de quem falta, a cada 30 s (o `Waiting for` da sincronia é de 5 s e
# lotaria o log durante uma fila de minutos).
CADENCIA_DO_AVISO_DA_BARREIRA = 30.0
# A líder reconvida quem ainda não está no time (o convite vale em qualquer mapa).
# NÃO medido: o convite do APP já tem a cadência dele; isto só evita reconvidar
# a cada passo.
CADENCIA_DO_RECONVITE = 60.0

# Raio em volta do ponto de entrada da cave. NÃO medido: o nascimento é uma posição
# fixa; o raio absorve o arredondamento da leitura e o empurrão de quem chega junto.
RAIO_DO_PONTO_DE_ENTRADA = 40

# Onde se aparece ao entrar no SSC, medido na conta01 em 23/11/2026 19:14 (o nó 0 da
# `toHollow` fica a ~63 u). Lá dentro, `location()` leu "Bewitcher Cave", o nome PRESO
# da cave anterior: o nome não serve; vale a posição.
ENTRADA_DO_SSC = (1507, -1479)


def na_entrada_do_ssc(posicao) -> bool:
    """A posição está no ponto onde se nasce dentro do SSC?"""
    return posicao is not None and distancia(posicao, ENTRADA_DO_SSC) <= RAIO_DO_PONTO_DE_ENTRADA


def leitura_de_dentro(login: str) -> tuple[bool, str]:
    """A conta `login` está dentro do SSC? E o texto da leitura, para o log.

    Só a POSIÇÃO decide; o nome vai só para o log. Dentro do SSC o nome fica preso
    na área de antes: "Bewitcher Cave" na conta01 (23/11/2026) e "Jail of Screw Bay",
    a área da porta, no Bob (25/11/2026 00:07:54). Com o nome vetando, a líder
    esperou a fada que já estava dentro, no mesmo ponto que ela.
    """
    outro = CoordenadorDeGrupo.ctx_of(login)
    if outro is None:
        return False, "sem cliente vivo"
    local = outro.memory.location() or "?"
    posicao = outro.memory.position()
    if posicao is None:
        return False, f"em [{local}], sem posição"
    longe = distancia(posicao, ENTRADA_DO_SSC)
    return na_entrada_do_ssc(posicao) or dentro_do_ssc(posicao), f"em [{local}], a {longe:.0f} do ponto de entrada"


class EntradaNoSsc:
    """Como o time chega ao SSC por rotas diferentes, como mixin da `HollowRoutine`.

    Três peças: quem passa por Stone City (`_passa_por_stone`), o time garantido
    antes da porta (`_garantir_o_time`) e a barreira de dentro (`_reunir_o_time`).
    """

    # O contrato com a `HollowRoutine`: o que esta barreira usa dela.
    ctx: Any
    combat: Any
    equipe: Any
    time: Any
    _e_lider: bool
    _lider: str
    _lw_solo: bool
    _ativos: Any

    def _marcar_o_destino(self, destino: str) -> None:
        self.equipe.set_prop(PROP_DESTINO, destino)

    def _passa_por_stone(self, nome: str) -> bool:
        """A conta `nome` passa por Stone City neste começo de run? Sem resposta, sim."""
        fim = time.monotonic() + TETO_DO_DESTINO
        while (CoordenadorDeGrupo.prop_of(nome, PROP_DESTINO) == DESTINO_PENDENTE
               and time.monotonic() < fim):
            self.ctx.tick(PASSO_DAS_PROPRIEDADES)
        return CoordenadorDeGrupo.prop_of(nome, PROP_DESTINO) != DESTINO_DIRETO

    def _garantir_o_time_no_lw(self) -> None:
        """LW como o Hollow (usuário, 28/11/2026): em Laurel ninguém espera ninguém;
        cada conta vai à porta e já pede a entrada pela memória, e o time se faz ali,
        a cada pedido (`_time_na_porta_do_lw`). Quem entra primeiro espera DENTRO, na
        sincronia "LW: no LW." (a conta de reset não roda a rotina e não conta). Aqui
        só o solo (time com o reset) e o membro num time sem a líder, que sai dele. O
        só-LW monta o time na porta (`_porta_do_lw`)."""
        if self._lw_solo:
            return
        if not self._e_lider:
            self.time.sair_de_time_sem_a_lider(self._lider)
        elif not self._ativos():
            self._garantir_o_time()

    def _time_no_inicio_do_lw(self) -> None:
        """O time do LW logo no início, com o Pick Mode em Free (usuário, 28/11/2026:
        "montar o team já de início, para que ao chegar na frente da cave já consiga
        ir entrando"). O convite vai pelo jogo (`bot/convite_pelo_jogo`). Quem não
        entrar aqui entra na porta (`_time_na_porta_do_lw`). O só-LW monta na porta."""
        if self._lw_solo:
            return
        if not self._e_lider:
            self.time.sair_de_time_sem_a_lider(self._lider)
            self.time.garantir_como_membro(self._lider)
            return
        membros = self._ativos()
        if membros and not all(self.time.no_time(m) for m in membros):
            self.time.montar(True, self._lider, membros)
        if self.time._tamanho() > 0:
            self.time.pick_mode_free()

    def _time_na_porta_do_lw(self) -> None:
        """A cada pedido de entrada do LW e na espera de dentro: a líder convida quem já
        deu sinal de vida e falta no time (o convite vale em qualquer mapa); o membro
        publica o sinal e aceita o convite. Assim quem chega antes já está pedindo."""
        self.combat.conferir()
        if not self._e_lider:
            self.time.aceitar_um_passo(self._lider)
            return
        membros = self._ativos()
        prontos = [m for m in membros if not self.time.no_time(m) and _esta_de_pe(m)]
        if prontos:
            self.time.montar(True, self._lider, prontos, esperados=membros)

    def _garantir_o_time(self) -> None:
        """Antes da porta do SSC toda conta está em time (sem time o pedido não passa).

        Quem passou por Stone City já está; quem veio direto de Clear Water Dam entra
        aqui: a líder convida (o convite vale em qualquer mapa) até todos aceitarem.
        """
        if not self._e_lider:
            self.time.garantir_como_membro(self._lider)
            return
        membros = self._ativos()
        if not membros:
            # Solo, ou num time com quem não faz esta parte (a Fada só do Hollow, no LW):
            # a conta de reset monta o time (revisão, 23/11/2026; usuário, 10/12/2026).
            if not so_com_o_reset(self.ctx, self.time._tamanho(), self.time._nomes_no_time(), self.time._meu_nick()):
                self.time.montar(True, self._lider, [])
                if self.time._tamanho() > 0:
                    self.time.pick_mode_free()
            return
        if all(self.time.no_time(m) for m in membros):
            return
        while not all(self.time.no_time(m) for m in membros):   # cave só entra em time (10/12)
            self.ctx.raise_if_stopped()
            self.time.montar(True, self._lider, membros)
        if self.time._tamanho() > 0:    # o time nasceu aqui: o Pick Mode também
            self.time.pick_mode_free()

    def _esperar_o_time_dentro(self) -> None:
        """Dentro do SSC: a líder espera todos entrarem; o membro, a líder liberar."""
        ctx = self.ctx
        ctx.log.info("Hollow: dentro do SSC; location() lida: [%s].", ctx.memory.location())
        if not self._e_lider:
            self.equipe.get_ready(ROTULO_SSC_DENTRO, on_wait=lambda: (
                self.combat.conferir(), self.time.aceitar_um_passo(self._lider)))
            return
        if self._ativos():      # solo não espera ninguém
            self._reunir_o_time()
        self.equipe.liberar(ROTULO_SSC_DENTRO)

    def _quem_falta_entrar(self, vistos: set[str]) -> list[str]:
        """Os membros ativos fora da cave, com a leitura de cada um (para o log).

        Quem já foi visto dentro fica dentro (`vistos`): empurrado por um mob para
        fora do raio do ponto de entrada, ele não está fora da cave (revisão,
        23/11/2026)."""
        faltam = []
        for membro in self._ativos():
            if membro in vistos:
                continue
            dentro, texto = leitura_de_dentro(membro)
            if dentro:
                vistos.add(membro)
            else:
                faltam.append(f"{membro} ({texto})")
        return faltam

    def _reunir_o_time(self) -> None:
        """Até todos dentro. Passado o teto, segue com quem está (e loga quem não)."""
        ctx = self.ctx
        inicio = time.monotonic()
        ultimo_aviso = ultimo_convite = inicio
        vistos: set[str] = set()
        while True:
            self.combat.conferir()
            faltam = self._quem_falta_entrar(vistos)
            if not faltam:
                ctx.log.info("Hollow: o time inteiro está dentro do SSC.")
                return
            agora = time.monotonic()
            if agora - inicio >= TETO_DO_TIME_DENTRO:
                ctx.log.warning("Hollow: %.0f s esperando o time entrar no SSC; sigo com "
                                "quem está dentro. Faltam: %s.", TETO_DO_TIME_DENTRO,
                                "; ".join(faltam))
                return
            if agora - ultimo_aviso >= CADENCIA_DO_AVISO_DA_BARREIRA:
                ultimo_aviso = agora
                ctx.log.info("Hollow: esperando entrar no SSC: %s.", "; ".join(faltam))
            if agora - ultimo_convite >= CADENCIA_DO_RECONVITE:
                ultimo_convite = agora
                self._reconvidar_quem_saiu_do_time()
            ctx.tick(PASSO_DA_BARREIRA_DO_SSC)

    def _reconvidar_quem_saiu_do_time(self) -> None:
        """Sem time o pedido de entrada no SSC não passa: convida de dentro da cave."""
        membros = self._ativos()
        if any(not self.time.no_time(m) for m in membros):
            self.ctx.log.info("Hollow: alguém ainda fora do time; convidando.")
            self.time.montar(True, self._lider, membros)
