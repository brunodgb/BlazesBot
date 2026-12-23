"""Os 5 guardiões do último chefe: o anel, quem faz qual e a morte confirmada.

O anel é uma volta fechada em torno do covil: anda-se por ele, montado, pelo
sentido mais curto, NUNCA cortando pelo meio (é onde está o chefe).

Quem ataca faz os guardiões marcados na conta. A primeira conta do bot que ataca
soma os que ninguém marcou. Antes de lutar, o guardião já morto (outro matou) é
deixado para trás. "Morto" é vida zero pela identidade (`luta.VigiaDaMorte`);
sala vazia na chegada é "ausente", e perder o alvo no meio nunca é morte.

Último chefe com menos de 100% de vida = já liberado: ninguém entra em sala nenhuma.
Entrar e sair das salas é só por comando do jogo, sem clique.
"""
from __future__ import annotations

import time
from itertools import pairwise

from ...core.lista_de_entidades import ler
from ...core.rota import distancia
from .. import corrida_na_rota, dialogo_pela_memoria
from ..andador_de_cave import Andador, ErroDeCave
from ..context import BotContext
from ..conversa_com_npc import (
    AcaoDeNpc,
    ConversaComNpc,
)
from ..coordenador_de_grupo import CoordenadorDeGrupo
from .luta import (
    MORTO,
    NAO_VI,
    PROP_FADA,
    PROP_GUARDIOES,
    PROP_PARADO,
    LutaDaCwc,
    VigiaDaMorte,
)
from .mapa_cwc import ANEL, CHEFES, COMANDO_DO_DUELO, GUARDIOES, Guardiao

Ponto = tuple[int, int]

# Perto disto do ponto de luta (ou da chegada) de um guardião = estou na sala dele.
# A chegada fica a 20 u ou mais do nó do anel. NÃO medido.
NA_SALA_DO_GUARDIAO = 14
# Quanto esperar o guardião aparecer na lista, já dentro da sala. NÃO medido.
TETO_DE_PROCURAR_O_GUARDIAO = 8.0
PASSO_DE_PROCURAR = 0.3
TENTATIVAS_DO_TELEPORTE = 5
# Passadas pelos guardiões ainda sem desfecho antes de seguir ao chefe.
PASSADAS = 2

AUSENTE = "ausente"
# A sala não abriu: o jogo recusa o duelo com alguém lá dentro (conta01, 20/12/2026:
# 2 x 5 recusas no Metal; ao abrir, a sala estava vazia, o guardião já morto).
OCUPADA = "ocupada"


def _indice(ponto: Ponto) -> int:
    return min(range(len(ANEL)), key=lambda i: distancia(ponto, ANEL[i]))


def _comprimento(nos: list[Ponto]) -> float:
    return sum(distancia(a, b) for a, b in pairwise(nos))


def caminho_no_anel(eu: Ponto, destino: Ponto) -> list[Ponto]:
    """Os nós do anel do mais perto de `eu` até o de `destino`, pelo sentido mais curto."""
    de, ate = _indice(eu), _indice(destino)

    def sentido(passo: int) -> list[Ponto]:
        i, nos = de, [ANEL[de]]
        while i != ate:
            i = (i + passo) % len(ANEL)
            nos.append(ANEL[i])
        return nos

    return min(sentido(1), sentido(-1), key=_comprimento)


def nome_curto(g: Guardiao) -> str:
    """"Earth Guardian" -> "Earth" (o nome que a conta marca)."""
    return g.mob.split()[0]


class GuardioesDaCwc:
    """O anel e os guardiões de UMA conta."""

    def __init__(self, ctx: BotContext, andador: Andador, luta: LutaDaCwc,
                 conversa: ConversaComNpc) -> None:
        self.ctx = ctx
        self.andador = andador
        self.luta = luta
        self.conversa = conversa
        self.zerar()

    def zerar(self) -> None:
        """Run nova: nada da anterior vale."""
        self.resolvidos: set[str] = set()      # mortos ou ausentes, nesta run
        self.confirmados: set[str] = set()     # vistos com vida zero

    # -- quem faz qual ----------------------------------------------------------

    def meus(self, grupo: CoordenadorDeGrupo, contas: list[str]) -> list[Guardiao]:
        """Os desta conta; a primeira do bot que ataca soma os que ninguém marcou."""
        if not self.luta.ataca:
            if self.ctx.account.login == contas[0] and self.quem_cobre(grupo, contas) is None:
                self.ctx.log.warning("CWC: nenhuma conta do bot ataca: os guardiões "
                                     "ficam com quem é de fora.")
            return []
        marcados = {n.strip().lower() for n in self.luta.cfg.guardioes}
        if self.quem_cobre(grupo, contas) == self.ctx.account.login:
            dos_outros = {n.strip().lower() for login in grupo.others()
                          for n in (CoordenadorDeGrupo.prop_of(login, PROP_GUARDIOES)
                                    or "").split(",") if n.strip()}
            marcados |= {nome_curto(g).lower() for g in GUARDIOES} - dos_outros
        return [g for g in GUARDIOES if nome_curto(g).lower() in marcados]

    def quem_cobre(self, grupo: CoordenadorDeGrupo, contas: list[str]) -> str | None:
        """A primeira conta do bot que ataca: cobre os guardiões que ninguém marcou e é
        quem chama os mobs e o chefe (`routine`)."""
        eu = self.ctx.account.login
        for login in contas:
            if login == eu:
                if self.luta.ataca:
                    return login
            elif (CoordenadorDeGrupo.ctx_of(login) is not None and login in grupo.others()
                  and CoordenadorDeGrupo.prop_of(login, PROP_FADA) != "1"
                  and CoordenadorDeGrupo.prop_of(login, PROP_PARADO) != "1"):
                return login
        return None

    # -- o anel ------------------------------------------------------------------

    def andar_ate(self, destino: Ponto) -> None:
        eu = self.ctx.memory.position()
        if eu is None:
            raise ErroDeCave("sem posição para andar no anel.")
        self.luta.montar()
        if not corrida_na_rota.correr(self.andador, "anel dos guardiões",
                                      caminho_no_anel(eu, destino), None):
            raise ErroDeCave("travei no anel dos guardiões.")

    def sair_da_sala(self) -> None:
        """Voltando de um relogin dentro da sala de um guardião: a Floating Soul."""
        eu = self.ctx.memory.position()
        if eu is None:
            return
        for g in GUARDIOES:
            if min(distancia(eu, g.luta), distancia(eu, g.ida.chegada)) <= NA_SALA_DO_GUARDIAO:
                self.andador.ajustar_ate(g.ida.chegada)
                self._falar(g.volta, g.ida.chegada)
                return

    # -- os guardiões -------------------------------------------------------------

    def fazer(self, meus: list[Guardiao], grupo: CoordenadorDeGrupo) -> None:
        for _ in range(PASSADAS):
            faltam = [g for g in meus if g.mob not in self.resolvidos]
            while faltam:
                if self.chefe_liberado():
                    self.ctx.log.info("CWC: o último chefe já está liberado; não entro nas salas.")
                    self.resolvidos |= {g.mob for g in meus}
                    return
                eu = self.ctx.memory.position() or ANEL[-1]
                vivos = {e.nome for e in ler(self.ctx.memory) if e.mob and e.hp_pct}
                # Primeiro o que já se vê vivo na lista de entidades; depois o mais perto.
                g = min(faltam, key=lambda g: (
                    g.mob not in vivos, _comprimento(caminho_no_anel(eu, g.saida))))
                faltam.remove(g)
                desfecho = self._um(g, grupo)
                if desfecho in (MORTO, AUSENTE):
                    self.resolvidos.add(g.mob)
                    if desfecho == MORTO:
                        self.confirmados.add(g.mob)
        for g in meus:
            if g.mob not in self.resolvidos:
                self.ctx.log.warning("CWC: não confirmei a morte do [%s].", g.mob)

    def chefe_liberado(self) -> bool:
        """O último chefe só perde vida com os 5 guardiões mortos (visto a 68%, 19/12/2026)."""
        return any(e.nome == CHEFES[-1].nome and e.hp_pct is not None and e.hp_pct < 100
                   for e in ler(self.ctx.memory))

    def refazer_os_nao_confirmados(self) -> None:
        """O último chefe não perdeu vida: volta às salas sem morte confirmada."""
        self.resolvidos = set(self.confirmados)

    def _morto_visto_do_anel(self, g: Guardiao, vigia: VigiaDaMorte) -> bool:
        """Só a vida zero vista dali pula a sala. "Não vejo" não diz nada: o nó fica a
        32-37 u do guardião e a lista alcança ~30 u (22/12/2026: os 5, vivos, foram
        dados como mortos)."""
        vigia.olhar(self.ctx.memory)
        if not vigia.olhar(self.ctx.memory):
            return False
        self.ctx.log.info("CWC: [%s] já está morto; vou para o próximo.", g.mob)
        return True

    def _um(self, g: Guardiao, grupo: CoordenadorDeGrupo) -> str:
        """Vai até a sala, confere se está vivo, mata e volta. Devolve o desfecho."""
        ctx, vigia = self.ctx, VigiaDaMorte(g.mob)
        self.andar_ate(g.saida)
        if self._morto_visto_do_anel(g, vigia):
            return MORTO
        ctx.log.info("CWC: teleportando para o [%s].", g.mob)
        if not self._falar(g.ida, g.saida, obrigatorio=False):
            ctx.log.info("CWC: a sala do [%s] não abriu (alguém lá dentro?); "
                         "vou para o próximo e volto depois.", g.mob)
            return OCUPADA
        self.luta.desmontar()
        self.andador.ajustar_ate(g.luta)
        desfecho = self._matar(g, vigia, grupo)
        self.andador.ajustar_ate(g.ida.chegada)
        self._falar(g.volta, g.ida.chegada)
        return desfecho

    def _matar(self, g: Guardiao, vigia: VigiaDaMorte, grupo: CoordenadorDeGrupo) -> str:
        ctx = self.ctx
        fim = time.monotonic() + TETO_DE_PROCURAR_O_GUARDIAO
        while not vigia.olhar(ctx.memory) and not vigia.a_vista:
            if time.monotonic() >= fim:
                ctx.log.info("CWC: não há [%s] na sala; volto e vou para o próximo.", g.mob)
                return AUSENTE
            self.luta.conferir()
            ctx.tick(PASSO_DE_PROCURAR)
        if self.luta.lutar(vigia, g.luta, grupo, guardiao=True) != MORTO:
            return NAO_VI
        ctx.log.info("CWC: [%s] morto.", g.mob)
        return MORTO

    # -- os NPCs --------------------------------------------------------------------

    def _falar(self, acao: AcaoDeNpc, ponto: Ponto, obrigatorio: bool = True) -> bool:
        """Entra na sala ou sai dela SÓ por comando (usuário, 19/12/2026), nunca por clique.

        O "Yes!" da ida e o "Yes." da volta são o mesmo link, `NpcDialog:duel`, com o
        id do NPC (lido do texto do diálogo, ao vivo). Chegou = mais perto do ponto de
        chegada que do de partida: as salas ficam a ~20 u do anel. Não chegou:
        `obrigatorio` levanta `ErroDeCave`; senão devolve False.
        """
        ctx = self.ctx

        def chegou() -> bool:
            eu = ctx.memory.position()
            return eu is not None and distancia(eu, acao.chegada) < distancia(eu, ponto)

        for _ in range(TENTATIVAS_DO_TELEPORTE):
            if chegou():
                return True
            self.andador.ajustar_ate(ponto)
            npc = dialogo_pela_memoria.id_do_npc(ctx, acao.npc)
            if npc is not None and dialogo_pela_memoria.viajar(
                    self.conversa, acao.npc, COMANDO_DO_DUELO.format(npc=npc), chegou, "CWC"):
                return True
            self.luta.conferir()
            ctx.log.warning("CWC: [%s] não teleportou; tentando de novo.", acao.npc)
        if chegou():
            return True
        if obrigatorio:
            raise ErroDeCave(f"{acao.npc} não teleportou.")
        return False


__all__ = ["AUSENTE", "GuardioesDaCwc", "caminho_no_anel", "nome_curto"]
