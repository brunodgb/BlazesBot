"""A luta de uma conta na Chill Wind Cave: os papéis e a morte dos chefes.

Os papéis, na ordem em que valem: FADA em "só cura" (longe do chefe),
"ficar longe, sentado, sem atacar", KITE (volta para perto das fadas) e dano
normal (no ponto do tank). As peças de golpe, cura, poção e reviver são as de
`bot/luta_de_cave.py`.

MORTE de chefe ou guardião só é dita com a vida em zero da entidade, pela
identidade dela (`VigiaDaMorte`). "Perdi o alvo" e "sumiu da lista" nunca são
morte: viram "não vi", com teto, para ninguém ficar parado para sempre.

O que já foi provado no jogo e o que falta: `docs/decisoes/cwc.md`.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from ...core.identidade import CLASSE_ASSASSIN, CLASSE_MONK
from ...core.lista_de_entidades import Entidade, ler
from ...core.opcoes_do_damage import ESPERA_DA_TECLA
from ...core.rota import distancia
from ...core.target_hybrid import MorteDoAlvo
from .. import caminho_do_jogo, fada_na_cave
from ..andador_de_cave import Andador
from ..context import BotContext
from ..coordenador_de_grupo import CoordenadorDeGrupo
from ..fada_perto_do_aliado import Perigo
from ..formacao_no_chefe import Formacao
from ..luta_de_cave import PRONTO, LutaDeCave
from ..pick_mode import rolar_os_dados
from .mapa_cwc import CHEFES, GUARDIOES, NPCS, Chefe

NOMES_DOS_CHEFES = frozenset(c.nome.lower() for c in CHEFES)
# Os três primeiros: apanhando, sumiu de perto = morreu (usuário, 22/12/2026). O último
# exige a morte confirmada.
CHEFES_QUE_SOMEM = NOMES_DOS_CHEFES - {CHEFES[-1].nome.lower()}
# NPC também é `Entidade.mob`: os da cave nunca contam como mob em cima.
NOMES_DOS_NPCS = frozenset(a.npc.lower() for a in (
    *NPCS.values(), *(g.ida for g in GUARDIOES), *(g.volta for g in GUARDIOES)))

# As marcas que cada conta publica no grupo (`Formacao` lê as duas primeiras).
PROP_FADA = "healer"
PROP_PARADO = "weak"
PROP_GUARDIOES = "guardioes"

# A distância do kite ao chefe (a do Hollow e do LW).
RAIO_DO_KITE = 16
# Kite: mais longe que isto do ponto das fadas, volta para perto delas. NÃO medido.
PERTO_DAS_FADAS = 8
# Quanto sem ver o chefe (ou o guardião) antes de desistir de esperar. NÃO medido.
TETO_SEM_VER_O_CHEFE = 30.0
# Chegou ao lugar dele e ele NUNCA apareceu: o time já o matou (usuário, 19/12/2026:
# "ele tem que entender isso e partir para o próximo"). NÃO medido.
TETO_DO_CHEFE_JA_MORTO = 6.0
# Sem conseguir voltar ao ponto de luta: desiste mesmo de longe. NÃO medido.
TETO_LONGE_DO_PONTO = 90.0
# Atacando o último chefe e a vida dele não sai de 100%: sobrou guardião vivo. NÃO medido.
TETO_SEM_DANO_NO_CHEFE = 60.0
# Guardião atacado de longe sem perder vida por isto: chega perto, como nos chefes. Entre
# duas quedas de vida a conta01 levou até 5,5 s (22/12/2026).
TETO_SEM_DANO_DE_LONGE = 8.0
# Chefe ou guardião à vista sem perder vida (TAB que não pega, golpe que não
# entra): para quem bate e para quem só espera (fada, parado). NÃO medidos.
TETO_SEM_PROGRESSO = 90.0
TETO_PARADO_DE_QUEM_ESPERA = 600.0
# De quanto em quanto a morte do chefe é relida dentro dos laços. NÃO medido.
CADENCIA_DO_VIGIA = 0.3
# De quanto em quanto olhar se há janela de dado aberta. NÃO medido.
CADENCIA_DO_DADO = 2.0
# Leituras seguidas com vida zero antes de dizer "morreu" (a regra da morte do projeto).
LEITURAS_DE_MORTE = 2
# Quem bate de perto fica a até isto do chefe, sem ir ao pé dele (usuário,
# 22/12/2026: a conta01 a ~5 u do último chefe é o certo). `PARADA`: onde ele para.
COLADO_NO_CHEFE = 6
PARADA_ANTES_DO_CHEFE = 5
# Chefe que apanhava e sumiu da lista comigo a até isto dele, por este tempo: morreu.
# A lista alcança ~30 u. NÃO medidos.
PERTO_DE_VER_SUMIR = 20
TETO_DO_CHEFE_SUMIDO = 3.0
# Entre uma aproximação e outra, para dar tempo de bater. NÃO medidos.
CADENCIA_DE_ENCOSTAR = 2.0
ESPERA_DO_PASSO_AO_CHEFE = 0.6
TETO_PELO_CAMINHO_ATE_O_PONTO = 12.0
PASSO_DE_ESPERAR = 0.5
PASSO_DE_QUEM_NAO_ATACA = 1.0
PASSO_DA_LUTA = 0.05
PASSO_AO_VOLTAR_PARA_AS_FADAS = 0.2

# Sobrou mob em cima depois do chefe: bate até sair de combate, com teto. NÃO medido.
TETO_EM_COMBATE = 60.0
# Mob que está batendo: a até isto de mim. Mais longe não se persegue. NÃO medido.
ALCANCE_DO_MOB_EM_CIMA = 15

# Descanso dentro da cave (o limite do `RestFull` do C#), de quanto em quanto
# repetir a poção e o passo. NÃO medidos aqui.
TETO_DO_DESCANSO = 90.0
# Antes de cada chefe a mana enche sentado, no máximo isto (usuário, 22/12/2026).
TETO_DA_MANA_CHEIA = 50.0
# Depois do chefe, quem ataca só parte com esta mana, em %, no mesmo teto (usuário,
# 22/12/2026): a conta01 saía do Libardo com 2% e não tinha com que limpar o Tang.
MANA_PARA_SEGUIR = 50
# Chamando o chefe: quanto insistir no TAB e no golpe até ele revidar. NÃO medido.
TETO_DE_CHAMAR = 10.0
# Os mobs buscados longe da limpeza: até onde se contam e quanto se espera que cheguem.
# NÃO medidos.
RAIO_DA_PUXADA = 15
TETO_DOS_PUXADOS_CHEGAREM = 8.0
CADENCIA_DA_POCAO = 10.0
# Saiu do ponto da limpeza mais que isto (a skill leva ao mob): volta. NÃO medido.
LONGE_DA_LIMPEZA = 3
PASSO_DO_DESCANSO_NA_CWC = 1.0

# O desfecho de `lutar`.
MORTO, NAO_VI, SEM_DANO, SEM_PROGRESSO = "morto", "nao vi", "sem dano", "sem progresso"


class VigiaDaMorte:
    """Um chefe ou guardião pela lista de entidades, seguido pelo id."""

    def __init__(self, nome: str) -> None:
        self.nome = nome
        self.morto = False
        self.vida: int | None = None      # a última lida, em %
        self.ident: int | None = None
        self.pos: tuple[int, int] | None = None
        self.visto_em = time.monotonic()
        self.a_vista = False
        self._zeros = 0
        self.recomecar_o_relogio()

    def recomecar_o_relogio(self) -> None:
        """Zera os relógios de "sumiu" e de "não perde vida"."""
        self.visto_em = self.progrediu_em = time.monotonic()
        self._menor_vida: int | None = None

    def parado_ha(self, teto: float) -> bool:
        """A menor vida já vista não cai há `teto` segundos."""
        return time.monotonic() - self.progrediu_em >= teto

    def olhar(self, memoria) -> bool:
        """Relê e devolve se está morto. Sem leitura da lista, nada muda."""
        if self.morto:
            return True
        lista = ler(memoria)
        if not lista:
            return False
        alvo = self._achar(lista)
        self.a_vista = alvo is not None
        if alvo is None:
            self.morto = self._sumiu_apanhando(memoria.position())
            return self.morto
        self.ident, self.visto_em, self.vida = alvo.id, time.monotonic(), alvo.hp_pct
        self.pos = (alvo.x, alvo.y)
        if self.vida is not None and (self._menor_vida is None or self.vida < self._menor_vida):
            if self._menor_vida is not None:
                self.progrediu_em = self.visto_em
            self._menor_vida = self.vida
        # `hp_pct` é inteiro truncado: abaixo de 1% já lê 0. Com ele na mira, vale o
        # hp bruto; sem a mira (Fada, parado, cadáver visto de longe), o % decide.
        bruto = memoria.alvo_atual() if memoria.id_do_alvo() == alvo.id else None
        if bruto is None or bruto.get("id") != alvo.id:
            bruto = {"hp": alvo.hp_pct}
        zero = MorteDoAlvo.veredito(bruto) is True
        self._zeros = self._zeros + 1 if zero else 0
        self.morto = self._zeros >= LEITURAS_DE_MORTE
        return self.morto

    def _sumiu_apanhando(self, eu: tuple[int, int] | None) -> bool:
        """O cadáver do Tang saiu da lista antes da leitura de vida zero, e a conta o
        procurou por 1 min (21/12/2026). Só vale de perto e com ele já ferido."""
        return (self.nome.lower() in CHEFES_QUE_SOMEM and eu is not None
                and self.pos is not None and self.vida is not None and self.vida < 100
                and distancia(eu, self.pos) <= PERTO_DE_VER_SUMIR
                and self.sumiu_ha(TETO_DO_CHEFE_SUMIDO))

    def _achar(self, lista: list[Entidade]) -> Entidade | None:
        """Pelo id já visto; senão pelo nome, o vivo na frente do cadáver."""
        mesmos = [e for e in lista
                  if not e.jogador and e.nome.lower() == self.nome.lower()]
        return (next((e for e in mesmos if e.id == self.ident), None)
                or next((e for e in mesmos if (e.hp_pct or 0) > 0), None)
                or next(iter(mesmos), None))

    def teto_sem_ver(self) -> float:
        """Curto só para chefe nunca visto; no último, não ver para a função."""
        if self.ident is None and self.nome != CHEFES[-1].nome:
            return TETO_DO_CHEFE_JA_MORTO
        return TETO_SEM_VER_O_CHEFE

    def sumiu(self) -> bool:
        return self.sumiu_ha(self.teto_sem_ver())

    def sumiu_ha(self, teto: float) -> bool:
        return time.monotonic() - self.visto_em >= teto


class LutaDaCwc(LutaDeCave):
    """O combate de uma conta na CWC."""

    chefes_do_break_soul = tuple(c.nome for c in CHEFES)

    def __init__(self, ctx: BotContext, andador: Andador, cfg) -> None:
        primeiro = CHEFES[0]
        super().__init__(ctx, andador, cfg,
                         Perigo(primeiro.nome, primeiro.tank, RAIO_DO_KITE))
        # Os laços de cura só saem pelo "ready": aqui quem o manda é o jogo.
        self.fim_da_luta: Callable[[], bool] | None = None
        self._proxima_olhada = 0.0
        self._proximo_dado = 0.0
        # Sala dos guardiões: a Fada não sai andando atrás de quem foi teleportado.
        self.so_quem_vejo = False
        self._encostar_em = 0.0
        self._grupo: CoordenadorDeGrupo | None = None

    # -- o contrato da base ---------------------------------------------------

    def hp_seguro(self) -> int:
        return self.cfg.safe_hp

    def _esta_fora_da_cave(self) -> bool:
        return False    # a prova da base é a da BC; a da CWC é o nome "Stone City"

    def conferir(self) -> None:
        super().conferir()
        self.rolar_os_dados()
        if self.fim_da_luta is None or time.monotonic() < self._proxima_olhada:
            return
        self._proxima_olhada = time.monotonic() + CADENCIA_DO_VIGIA
        if self.fim_da_luta():
            self.fim_da_luta = None
            CoordenadorDeGrupo.send(self.ctx.account.login, PRONTO)

    def rolar_os_dados(self) -> None:
        """Na CWC toda conta do bot rola todo dado (usuário, 19/12/2026)."""
        if time.monotonic() >= self._proximo_dado:
            self._proximo_dado = time.monotonic() + CADENCIA_DO_DADO
            rolar_os_dados(self.ctx)

    def _companheiros(self) -> list[tuple[int, str, bool]]:
        todos = super()._companheiros()
        return [m for m in todos if m[2]] if self.so_quem_vejo else todos

    # -- os papéis -------------------------------------------------------------

    @property
    def so_cura(self) -> bool:
        """Fada em "só cura". A de dano e a híbrida lutam como os outros."""
        return self.e_fada and self.cfg.fairy_heal_only

    @property
    def parado(self) -> bool:
        return self.cfg.ficar_sem_atacar and not self.so_cura

    @property
    def ataca(self) -> bool:
        return not (self.so_cura or self.parado)

    def publicar(self, grupo: CoordenadorDeGrupo) -> None:
        self._grupo = grupo
        grupo.set_prop(PROP_FADA, "1" if self.so_cura else "0")
        grupo.set_prop(PROP_PARADO, "1" if self.parado else "0")
        grupo.set_prop(PROP_GUARDIOES,
                       ",".join(self.cfg.guardioes) if self.ataca else "")

    def passo_de_cura(self, grupo: CoordenadorDeGrupo) -> None:
        """UMA passada da Fada: o time inteiro do jogo (quem é de fora também), ela
        e os mortos. Serve de `on_wait` das esperas; quem ataca se defende dos mobs."""
        self.conferir()
        if self.ataca and self.ctx.memory.in_battle() is True:
            if self._mobs_em_cima():
                self.bater_ate_sair_de_combate()
            elif (chefe := self.chefe_em_cima()) is not None:   # veio antes da hora: revida
                self.desmontar()
                self._golpe_em(chefe)
        cura = (self.ctx.settings.keys.heal_skill or "").strip()
        if not (self.e_fada and cura and (self.so_cura or self.cfg.fairy_hybrid)):
            return
        # Montado o jogo ignora a skill (usuário, 22/12/2026): só desce se há a quem curar.
        if self.ctx.memory.is_mounted():
            if (self.hp() >= fada_na_cave.VIDA_CURADA and not self.aliado_ferido()
                    and not self._mortos_do_time(grupo)):
                return
            self.desmontar()
        fada_na_cave.curar_a_mim(self, cura)
        self._curar_os_membros(grupo, cura)
        fada_na_cave.curar_a_mim(self, cura)
        self._reviver_os_mortos(grupo, depois_do_chefe=False)

    def esperar(self, pronto: Callable[[], bool], teto: float,
                grupo: CoordenadorDeGrupo) -> bool:
        """Até `pronto()`, curando se for Fada. `False` = o teto venceu."""
        fim = time.monotonic() + teto
        while not pronto():
            if time.monotonic() >= fim:
                return False
            self.passo_de_cura(grupo)
            self.ctx.tick(PASSO_DE_ESPERAR)
        return True

    def aliado_ferido(self) -> bool:
        """Alguém VIVO do time à vista abaixo da vida curada. Morto não entra: cura não
        o ajuda, e a Fada precisa de vida para revivê-lo (`falta_vida_para_reviver`)."""
        time_ = {nome.lower() for _, nome, visto in self._companheiros() if visto}
        return any(e.jogador and 0 < (e.hp_pct or 0) < fada_na_cave.VIDA_CURADA
                   and e.nome.lower() in time_ for e in ler(self.ctx.memory))

    def falta_vida_para_reviver(self, vida: int) -> bool:
        """Há morto do bot e a Fada está abaixo do HP seguro, sem o qual ela não revive."""
        return (vida < self.hp_seguro() and self._grupo is not None
                and bool((self.ctx.settings.keys.revive_skill or "").strip())
                and bool(self._mortos_do_time(self._grupo)))

    def _mobs_em_cima(self) -> set[int]:
        """Os ids dos mobs vivos junto de mim; chefe e NPC nunca entram."""
        eu = self.ctx.memory.position()
        if eu is None:
            return set()
        return {e.id for e in ler(self.ctx.memory)
                if e.mob and (e.hp_pct or 0) > 0
                and e.nome.strip().lower() not in NOMES_DOS_CHEFES | NOMES_DOS_NPCS
                and distancia(eu, (e.x, e.y)) <= ALCANCE_DO_MOB_EM_CIMA}

    def bater_ate_sair_de_combate(self) -> None:
        """Mata os mobs que estão em cima, um por vez, até sair de combate.

        TAB só com mob vivo em cima e fora da mira: com o combate acabando sozinho
        (chefe já morto) ninguém fica dando TAB, e a mira nunca fica num chefe.
        """
        fim = time.monotonic() + TETO_EM_COMBATE
        if self.ctx.memory.in_battle() is True:
            self.desmontar()
        while self.ctx.memory.in_battle() is True:
            if time.monotonic() >= fim:
                self.ctx.log.warning("CWC: ainda em combate depois de %.0f s; sigo.",
                                     TETO_EM_COMBATE)
                return
            self.conferir()
            em_cima = self._mobs_em_cima()
            if not em_cima:
                if self.chefe_em_cima() is not None:
                    return    # o combate é do chefe: quem bate nele é `lutar`
                self.ctx.tick(PASSO_DE_ESPERAR)
            elif self._id_do_alvo() in em_cima:
                self.volta_de_ataque()
                self.ctx.tick(PASSO_DA_LUTA)
            else:
                self._apertar(self.ctx.settings.keys.next_target, ESPERA_DA_TECLA)

    def chefe_em_cima(self) -> str | None:
        """O nome do chefe vivo junto de mim, ou `None`."""
        eu = self.ctx.memory.position()
        return None if eu is None else next(
            (e.nome for e in ler(self.ctx.memory)
             if e.mob and (e.hp_pct or 0) > 0 and e.nome.strip().lower() in NOMES_DOS_CHEFES
             and distancia(eu, (e.x, e.y)) <= ALCANCE_DO_MOB_EM_CIMA), None)

    def _golpe_em(self, nome: str) -> None:
        """TAB até `nome` ficar na mira; na mira, uma volta de ataque."""
        alvo = self._alvo()
        if alvo is None or alvo.nome.lower() != nome.lower():
            self._apertar(self.ctx.settings.keys.next_target, ESPERA_DA_TECLA)
        else:
            self.volta_de_ataque()

    def limpar_no_ponto(self, chefe: Chefe) -> None:
        """Mata os mobs que vieram até a `limpeza` e volta a ela. Não persegue ninguém
        e não bate no chefe, que pode ter vindo junto."""
        ponto = chefe.limpeza
        self.limpar_raio(ponto, chefe.raio, exceto=chefe.nome)
        self.bater_ate_sair_de_combate()
        longe = self.andador.distancia(ponto)
        if longe is not None and longe > LONGE_DA_LIMPEZA:
            self.ir_ao_ponto(ponto)

    def puxar_para_a_limpeza(self, chefe: Chefe, grupo: CoordenadorDeGrupo) -> None:
        """Vai montado até `chefe.puxar` e volta: os mobs de lá vêm atrás e morrem na
        limpeza (usuário, 22/12/2026)."""
        def vivos(centro: tuple[int, int], raio: int) -> int:
            return sum(1 for e in ler(self.ctx.memory) if e.mob and (e.hp_pct or 0) > 0
                       and e.nome.strip() != chefe.nome and distancia((e.x, e.y), centro) <= raio)

        self.montar(desistir_em_combate=True)
        self.ir_ao_ponto(chefe.puxar)
        la = vivos(chefe.puxar, RAIO_DA_PUXADA)
        self.ctx.log.info("CWC: %s mob(s) em %s; volto à limpeza com eles.", la, chefe.puxar)
        self.ir_ao_ponto(chefe.limpeza)
        self.desmontar()
        if la:
            self.esperar(lambda: vivos(chefe.limpeza, chefe.raio) > 0,
                         TETO_DOS_PUXADOS_CHEGAREM, grupo)
            self.limpar_no_ponto(chefe)

    def chamar(self, vigia: VigiaDaMorte) -> None:
        """TAB no chefe e golpe até ele revidar."""
        fim = time.monotonic() + TETO_DE_CHAMAR
        while (time.monotonic() < fim and self.ctx.memory.in_battle() is not True
               and not vigia.olhar(self.ctx.memory)):
            self.conferir()
            self._golpe_em(vigia.nome)
            self.ctx.tick(PASSO_DA_LUTA)

    def descansar_com_teto(self, limite_hp: int, limite_mp: int, mana: int = 100) -> None:
        """Antes do chefe: a vida, se abaixo de `limite_hp`, e a mana, sempre, até
        `mana`, sentado (`TETO_DO_DESCANSO` e `TETO_DA_MANA_CHEIA`). A poção de mana só
        abaixo de `limite_mp`. O `descansar` comum espera sem teto."""
        memoria, teclas = self.ctx.memory, self.ctx.settings.keys
        sem_mana = self._sem_mana()
        hp_baixo = self.hp() < limite_hp
        if not hp_baixo and (sem_mana or self.mp() >= mana):
            return
        if self.ataca:
            self.bater_ate_sair_de_combate()
        self.desmontar()
        inicio, pocao = time.monotonic(), float("-inf")
        while (falta_hp := hp_baixo and self.hp() < 100) or (not sem_mana and self.mp() < mana):
            teto = TETO_DO_DESCANSO if falta_hp else TETO_DA_MANA_CHEIA
            if time.monotonic() - inicio >= teto:
                self.ctx.log.info("CWC: descanso de %.0f s encerrado (vida %s%%, mana %s%%); "
                                  "sigo.", teto, self.hp(), self.mp())
                return
            self.conferir()
            if memoria.in_battle() is True:
                if self.ataca:
                    self.bater_ate_sair_de_combate()
                    if self.chefe_em_cima() is not None:
                        return    # o chefe veio: não se fica sentado apanhando
            else:
                if time.monotonic() - pocao >= CADENCIA_DA_POCAO:
                    pocao = time.monotonic()
                    if self.hp() < limite_hp:
                        self._beber(teclas.hp_potion)
                    if not sem_mana and self.mp() < limite_mp:
                        self._beber(self.cfg.tecla_mana)
                if self._leitor_de_sentado.sentado() is not True:
                    self.sentar()
                if self.e_fada and self.hp() < 100:
                    self.clicar_em_mim()
                    self._apertar(teclas.heal_skill, ESPERA_DA_TECLA)
            self.ctx.tick(PASSO_DO_DESCANSO_NA_CWC)

    def ir_ao_ponto(self, ponto: tuple[int, int], perto: int = 2) -> bool:
        """Até `ponto`: o clique no minimapa e, se ele não andar, o caminho do jogo.

        O clique vai em linha reta e, com obstáculo no meio, o personagem nem sai do
        lugar (19/12/2026: (90,65) ao tank do Xindzi e (137,407) ao do Libardo).
        """
        if self.andador.ajustar_ate(ponto):
            return True
        antes = self.ctx.memory.position()
        desfecho = caminho_do_jogo.andar(self.ctx, ponto, teto=TETO_PELO_CAMINHO_ATE_O_PONTO,
                                         perto=perto)
        self.ctx.log.info("CWC: até %s pelo caminho do jogo: %s (de %s a %s).",
                          ponto, desfecho, antes, self.ctx.memory.position())
        d = self.andador.distancia(ponto)
        return d is not None and d <= perto

    def _no_ponto(self, ponto: tuple[int, int]) -> bool:
        d = self.andador.distancia(ponto)
        return d is not None and d <= COLADO_NO_CHEFE

    def _encostar(self, vigia: VigiaDaMorte) -> bool:
        """Quem bate de perto fica junto do chefe, onde ele estiver (usuário).

        True = pode atacar. Longe, só Monk e Assassin atacam já (o jogo os leva
        ao chefe); as outras classes chegam antes: a conta01 (Wizard, "encostado")
        soltava a skill de longe e a skill cortava a caminhada (20/12/2026).
        """
        eu, agora = self.ctx.memory.position(), time.monotonic()
        if (eu is None or not vigia.a_vista or vigia.pos is None
                or distancia(eu, vigia.pos) <= COLADO_NO_CHEFE):
            return True
        if agora >= self._encostar_em:
            parte = PARADA_ANTES_DO_CHEFE / distancia(eu, vigia.pos)
            ponto = (round(vigia.pos[0] + (eu[0] - vigia.pos[0]) * parte),
                     round(vigia.pos[1] + (eu[1] - vigia.pos[1]) * parte))
            self.andador.passo_ate(ponto, 0, ESPERA_DO_PASSO_AO_CHEFE)
            if self.ctx.memory.position() == eu:
                self.ir_ao_ponto(ponto)
            self._encostar_em = time.monotonic() + CADENCIA_DE_ENCOSTAR
        return self._bate_de_perto()

    def _bate_de_perto(self) -> bool:
        return self.ctx.memory.classe() in (CLASSE_MONK, CLASSE_ASSASSIN)

    # -- o chefe ---------------------------------------------------------------

    def no_chefe(self, chefe: Chefe, vigia: VigiaDaMorte,
                 grupo: CoordenadorDeGrupo, ultimo: bool) -> str:
        """A luta do chefe no papel desta conta."""
        def acabou() -> bool:
            return (vigia.olhar(self.ctx.memory) or vigia.sumiu()
                    or vigia.parado_ha(TETO_PARADO_DE_QUEM_ESPERA))

        self.perigo = Perigo(chefe.nome, chefe.tank, RAIO_DO_KITE, posto=chefe.apoio)
        vigia.recomecar_o_relogio()
        if self.so_cura:
            self.ir_ao_ponto(chefe.apoio)
            grupo.clear_message()
            self.fim_da_luta = acabou
            try:
                self.curar_como_fada(grupo, no_chefe=True)
            finally:
                self.fim_da_luta = None
        elif self.parado:
            self.ir_ao_ponto(chefe.seguro or chefe.apoio)
            self._sentado_ate(acabou)
        else:
            return self.lutar(vigia, chefe.apoio if self.com_kite() else chefe.tank,
                              grupo, ultimo)
        if vigia.morto:
            return MORTO
        if not vigia.a_vista:
            return NAO_VI
        # No último, como quem bate: volta aos guardiões com o time, sem parar a função.
        return SEM_DANO if ultimo else SEM_PROGRESSO

    def _sentado_ate(self, acabou: Callable[[], bool]) -> None:
        self.ctx.log.info("CWC: personagem parado: fico sentado, sem atacar.")
        while not acabou():
            self.conferir()
            if (self.ctx.memory.in_battle() is not True
                    and self._leitor_de_sentado.sentado() is not True):
                self.sentar()
            self.ctx.tick(PASSO_DE_QUEM_NAO_ATACA)

    def lutar(self, vigia: VigiaDaMorte, ponto: tuple[int, int],
              grupo: CoordenadorDeGrupo | None, ultimo: bool = False,
              guardiao: bool = False) -> str:
        """Bate no chefe até ele MORRER (vida zero pela identidade).

        `NAO_VI`: não apareceu por `TETO_SEM_VER_O_CHEFE`. `SEM_DANO` (só o último):
        `TETO_SEM_DANO_NO_CHEFE` sem a vida cair. `SEM_PROGRESSO`: o mesmo nos
        outros, por `TETO_SEM_PROGRESSO`. `guardiao`: classe que ataca de longe não
        chega perto (usuário, 22/12/2026); nos 4 chefes, chega.
        """
        ctx, teclas = self.ctx, self.ctx.settings.keys
        vigia.olhar(ctx.memory)
        if self.com_kite() or not vigia.a_vista:
            self.ir_ao_ponto(ponto)
        formacao = Formacao(ctx, self.andador, vigia.nome, grupo, fada=False,
                            colado=COLADO_NO_CHEFE - 2)
        vigia.recomecar_o_relogio()
        teto = TETO_SEM_DANO_NO_CHEFE if ultimo else TETO_SEM_PROGRESSO
        desfecho = MORTO
        de_longe = guardiao and not self._bate_de_perto()
        while not vigia.olhar(ctx.memory):
            self.conferir()
            # Longe do ponto, não ver o chefe não diz nada: volta a ele antes de concluir.
            if vigia.sumiu() and (self._no_ponto(ponto) or vigia.sumiu_ha(TETO_LONGE_DO_PONTO)):
                ctx.log.warning("CWC: [%s] não apareceu em %.0f s; não confirmo a morte.",
                                vigia.nome, time.monotonic() - vigia.visto_em)
                desfecho = NAO_VI
                break
            if vigia.a_vista and vigia.parado_ha(teto):
                ctx.log.warning("CWC: [%s] não perde vida há %.0f s; paro de bater.",
                                vigia.nome, teto)
                desfecho = SEM_DANO if ultimo else SEM_PROGRESSO
                break
            fada_na_cave.curar_no_chefe(self, grupo, vigia.nome)   # só a híbrida; a mira volta abaixo
            alvo = self._alvo()
            if alvo is None or alvo.nome.lower() != vigia.nome.lower():
                if not vigia.a_vista:
                    self.ir_ao_ponto(ponto)
                self._apertar(teclas.next_target, ESPERA_DA_TECLA)
                continue
            if self.com_kite():
                self._kite(formacao, ponto)
            elif (not (de_longe and not vigia.parado_ha(TETO_SEM_DANO_DE_LONGE))
                  and not self._encostar(vigia)):
                ctx.tick(PASSO_DA_LUTA)
                continue
            formacao.vigiar()
            if vigia.nome in self.chefes_do_break_soul:
                self._apertar(teclas.break_soul, ESPERA_DA_TECLA)
            if self.hp() <= self.cfg.use_bp_hp:
                self._apertar(teclas.battle_hp_potion, ESPERA_DA_TECLA)
            if not self._sem_mana() and self.mp() <= self.cfg.use_bp_mana:
                self._apertar(self.cfg.tecla_mana_em_batalha, ESPERA_DA_TECLA)
            self.volta_de_ataque()
            ctx.tick(PASSO_DA_LUTA)
        formacao.resumo()
        return desfecho

    def _kite(self, formacao: Formacao, fadas: tuple[int, int]) -> None:
        eu = self.ctx.memory.position()
        if eu is not None and distancia(eu, fadas) > PERTO_DAS_FADAS:
            self.andador.passo_ate(fadas, -1, PASSO_AO_VOLTAR_PARA_AS_FADAS)
        else:
            formacao.kite(RAIO_DO_KITE)


__all__ = [
    "MORTO",
    "NAO_VI",
    "PROP_FADA",
    "PROP_GUARDIOES",
    "PROP_PARADO",
    "SEM_DANO",
    "SEM_PROGRESSO",
    "LutaDaCwc",
    "VigiaDaMorte",
]
