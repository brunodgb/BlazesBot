"""Como se chega no PCP, entra e sai: viagem a Cloud Island e o Soul of Flood Dragon.

=========================================================================
O CAMINHO (rota e textos do RaaskiBot, A MEDIR)
=========================================================================

    Stone City ─ Panda MDV ............ "to go to MDV"
    MDV ─ Flying Administrator ........ "to swim to Peace Island"
    Peace Island ─ Flying Administrator "to fly to South Rock"
    South Rock ─ Flying Administrator . "to fly to Cloud Island"
    Cloud Island (-136, 1016) ─ anda até (-715, 691)
        └─ Soul of Flood Dragon ....... "to enter the cave"  -> (351, -60)
    ... dentro: anda até a chegada ...
        └─ Soul of Flood Dragon ....... "to leave PCP"       -> (-719, 685)

A VIAGEM VAI PELA MEMÓRIA desde 27/11/2026 (`_perna_pela_memoria`): caminho do
jogo até o NPC medido e o GHTTP do link (`mapa_pcp.PERNAS_PELA_MEMORIA`, com
`bot/dialogo_pela_memoria.viajar_direto`/`viajar`). A RESERVA, quando o comando
não tira o personagem do lugar, é a sequência de `hh/entrada.py` (painel de
arredores, `falar_com_npc`, `clicar_link`, `esperar_a_chegada`) com os nomes e
templates abaixo. O correio continua só pela reserva.

A PROVA de "dentro" e de "fora" é a COORDENADA (memória primeiro): a caixa da
cave e a de Cloud Island de `mapa_pcp`, candidatas do Raaski. O nome do lugar
(`Memory.location()`) tem falha medida de ficar preso na área anterior e o PCP
não tem catálogo em `core/lugares.py`; vira reserva quando for medido.

TEMPLATES QUE O USUÁRIO RECORTA (em `data/templates/entrada/`, que fica fora do
git; texto do link SEM nada que mude, como no `LEIA-ME.txt`): `link_enter_pcp`,
`link_leave_pcp`, `link_viagem_mdv`, `link_viagem_peace_island`,
`link_viagem_south_rock` e `link_viagem_cloud_island`. Sem o PNG o passo RECUSA
e diz o nome no log, em vez de clicar num pixel adivinhado.
"""
from __future__ import annotations

from ...core import esconder_jogadores, espera
from ...core.cave_ids import CAVE_PCP
from ...core.client_gate import (
    USE_FAUSTO_LOGIC,
    clientgate_interagir,
    get_gate,
    log_success_once_per_run,
)
from ...core.lista_de_entidades import ler as ler_entidades
from ...core.rota import distancia
from .. import dialogo_pela_memoria
from ..context import BotContext
from ..navegacao import Navigator
from ..pedido_de_entrada import PedidoDeEntrada
from ..pedido_de_entrada import sair as sair_pela_memoria
from ..ui_do_jogo import UIDoJogo
from . import mapa_pcp


class EntradaDoPCP(UIDoJogo):
    """As portas do PCP e a viagem até Cloud Island.

    Herda de `UIDoJogo` como `hh.entrada.EntradaDaHH`: a máquina de operar a
    janela do jogo é a mesma, aqui ficam só os nomes desta cave.
    """

    def __init__(self, ctx: BotContext, navigator: Navigator | None = None) -> None:
        super().__init__(ctx, navigator or Navigator(ctx, mapa_pcp))
        self.pedido = PedidoDeEntrada(ctx, CAVE_PCP, "PCP")
        self._sem_template: set[str] = set()

    def _f12(self):
        """F12 preso do começo ao fim: jogador parado na frente engole o clique."""
        ctx = self.ctx
        # Reafirma a tecla presa (recupera o esconder após relogin), como a BC.
        esconder_jogadores.prender_a_tecla(
            ctx.settings.keys.hide_players, ctx.segurar_para_sempre, ctx.log)
        return esconder_jogadores.segurado(
            tecla=ctx.settings.keys.hide_players,
            segurar=ctx.key_down, soltar=ctx.key_up, log=ctx.log)

    def _tem_o_template(self, nome: str) -> bool:
        """Sem o recorte do usuário o passo recusa (a biblioteca já avisou o nome)."""
        if self.ctx.templates.load(nome) is not None:
            return True
        if nome not in self._sem_template:   # uma vez por nome, não a cada volta
            self._sem_template.add(nome)
            self.ctx.log.error(
                "PCP: falta o template %r em data/templates/entrada/ -- recorte "
                "o texto do link no jogo (ver o topo de bot/pcp/entrada.py). "
                "Recuso o passo em vez de clicar num pixel adivinhado.", nome)
        return False

    # ==================================================================
    # Viagem: Stone City -> Cloud Island
    # ==================================================================

    def viajar_para_cloud_island(self) -> bool:
        """Percorre as pernas até a posição cair na caixa de Cloud Island.

        Cada perna que SALTA o personagem de mapa conta; a que não saltou devolve
        False e a rotina falha o estado (recuperar e refazer). Parte da perna
        em que a conta estiver é a da ZONA que contém a posição (`ZONAS_DA_VIAGEM`,
        o `TravelRoute` do Raaski); fora de toda zona, recomeça da primeira.
        """
        ctx = self.ctx
        inicio = 0
        if mapa_pcp.RETOMAR_A_VIAGEM_PELA_POSICAO:
            inicio = mapa_pcp.perna_da_posicao(ctx.memory.position()) or 0
            if inicio:
                ctx.log.info("PCP: viagem retomada pela posição, na perna %s", inicio + 1)
        with self._f12():
            for i, (npc, link) in enumerate(mapa_pcp.PERNAS_DA_VIAGEM[inicio:],
                                            inicio + 1):
                if mapa_pcp.na_cloud_island(ctx.memory.position()):
                    return True
                ctx.log.info("PCP: viagem, perna %s de %s (%s)", i,
                             len(mapa_pcp.PERNAS_DA_VIAGEM), npc)
                if not self._uma_perna(i - 1, npc, link):
                    return False
        return mapa_pcp.na_cloud_island(ctx.memory.position())

    def _uma_perna(self, i: int, npc: str, link: str) -> bool:
        pela_memoria = self._perna_pela_memoria(i)
        if pela_memoria is not None:
            return pela_memoria
        antes = self.ctx.memory.position()
        if not self.ir_ate_o_link(npc, link):
            return False
        ok = self.esperar_a_chegada(
            chegou=lambda: self._saltou(antes),
            teto=mapa_pcp.TETO_DA_PERNA, passo=0.2, o_que=f"Perna {link}")
        self.fechar_dialogo()
        return ok

    def _perna_pela_memoria(self, i: int) -> bool | None:
        """A perna `i` pelo caminho do jogo e pelo GHTTP (`mapa_pcp.PERNAS_PELA_MEMORIA`).

        `None` = a viagem NÃO partiu (desligado, não chegou ao NPC, sem gate ou o
        comando não tirou o personagem do lugar): quem chama segue pelo painel e
        pelo link. Partiu: True/False é a chegada na zona seguinte, e a reserva
        não roda (o personagem já está viajando).
        """
        if not mapa_pcp.VIAGEM_PELA_MEMORIA or i >= len(mapa_pcp.PERNAS_PELA_MEMORIA):
            return None
        ctx = self.ctx
        nome, pos_npc, comando = mapa_pcp.PERNAS_PELA_MEMORIA[i]
        o_que = f"PCP: viagem, perna {i + 1} ({nome})"
        if not self.nav.goto(pos_npc, tolerance=mapa_pcp.ALCANCE_DO_NPC_DA_VIAGEM):
            ctx.log.info("%s: o caminho do jogo não chegou ao NPC; vou pelo painel.", o_que)
            return None

        inicio = ctx.memory.position()
        d0 = distancia(inicio, pos_npc) if inicio is not None else 0.0

        def afastou(folga: float) -> bool:
            """Mais longe do NPC do que no começo + `folga` (o interact só aproxima)."""
            pos = ctx.memory.position()
            return pos is not None and distancia(pos, pos_npc) > d0 + folga

        def partiu() -> bool:
            return afastou(mapa_pcp.PARTIU_DO_NPC)
        # Sem interact primeiro (o busline saiu assim). Já se afastando (PC lento: o
        # ônibus saiu e não somou 15 u em 2 s), o 2º comando reiniciaria a viagem;
        # parado: interact + comando.
        if not (dialogo_pela_memoria.viajar_direto(ctx, comando, partiu, o_que)
                or afastou(mapa_pcp.JA_SAINDO_DO_NPC)
                or dialogo_pela_memoria.viajar(self, nome, comando, partiu, o_que)):
            return None
        chegou = espera.ate(lambda: mapa_pcp.chegou_da_perna(i, ctx.memory.position()),
                            ctx=ctx, teto=mapa_pcp.TETO_DO_VOO, passo=0.5,
                            o_que="pcp_chegada_da_perna")
        ctx.log.info("%s: %s pela memória (%s).", o_que,
                     "chegou" if chegou else "NÃO chegou", ctx.memory.position())
        return bool(chegou)

    def ir_ate_o_link(self, npc: str, link: str) -> bool:
        """Pelo painel de arredores até o `npc` mais perto, o diálogo e o `link`.

        As pernas da viagem e o correio fazem o mesmo gesto e só diferem no que
        esperam DEPOIS do clique -- quem chama confere o efeito (e fecha o
        diálogo, se o link abriu). Link que falhou fecha o diálogo aqui.
        """
        ctx = self.ctx
        if not self._tem_o_template(link):
            return False
        self.resetar_visao()
        with self.trajeto_pelo_painel(f"{npc} do PCP"):
            info = self.buscar_npc(npc, confirmar=npc)
            if info is None or not self.ir_para_resultado(
                    npc, coords=info.get("coords"),
                    max_seconds=120.0 * ctx.settings.time_factor):
                return False

        self.resetar_visao(forcar=True)
        if self.falar_com_npc() is None:
            ctx.log.warning("PCP: não abri o diálogo do %s", npc)
            return False
        if self.clicar_link(link) is None:
            self.fechar_dialogo()
            return False
        return True

    def _saltou(self, antes) -> bool:
        pos = self.ctx.memory.position()
        return (pos is not None and antes is not None
                and distancia(pos, antes) > mapa_pcp.SALTO_DE_TROCA_DE_MAPA)

    # ==================================================================
    # Entrar
    # ==================================================================

    def ir_ate_a_entrada(self) -> bool:
        """Anda (montado, se longe) até o Soul of Flood Dragon e para NO ponto.

        Com o ponto intermediário primeiro quando a chegada da viagem está
        perto dele (o Raaski faz o mesmo: o caminho direto trava).
        """
        ctx = self.ctx
        pos = ctx.memory.position()
        teto = mapa_pcp.TETOS_DE_ESTAGIO["entrance"]
        if pos is not None and distancia(
                pos, mapa_pcp.PONTO_INTERMEDIARIO_CLOUD_ISLAND
        ) < mapa_pcp.RAIO_DO_PONTO_INTERMEDIARIO:
            self.nav.goto(mapa_pcp.PONTO_INTERMEDIARIO_CLOUD_ISLAND, max_seconds=teto)
        self.nav.goto(mapa_pcp.PONTO_ENTRADA_CLOUD_ISLAND, max_seconds=teto)
        return self._encostar(mapa_pcp.PONTO_ENTRADA_CLOUD_ISLAND, "falar com o NPC de entrada")

    def _encostar(self, alvo, o_que: str) -> bool:
        return self.encostar_no_ponto(
            alvo=alvo, precisao=mapa_pcp.PRECISAO_NO_PONTO_DO_NPC,
            tentativas=mapa_pcp.TENTATIVAS_DE_ENCOSTAR,
            segundos_por_tentativa=mapa_pcp.SEGUNDOS_POR_TENTATIVA_DE_ENCOSTAR,
            o_que=o_que)

    def tentar_entrar(self) -> bool:
        """Uma tentativa: clique direito no NPC, link, e espera a posição entra.

        CAMINHO PELA MEMÓRIA (ClientGate): fala com o NPC do PCP (Soul of Flood
        Dragon) e envia o comando de entrada (`cave?id=45`), sem depender da tela.
        Só tenta quando a coordenada de chegada foi alcançada. Se algo falhar,
        cai no caminho legado de imagem.
        """
        if self.pedido.pedir(self._id_do_npc_entrada):
            # Quem confirma a entrada é a coordenada, no topo da volta da rotina.
            self.pedido.pausar()
            return True

        return self._falar_e_esperar(
            mapa_pcp.PONTO_ENTRADA_CLOUD_ISLAND, mapa_pcp.LINK_ENTRAR_PCP,
            mapa_pcp.TETO_DA_TROCA_ENTRADA,
            chegou=lambda: mapa_pcp.dentro_do_pcp(self.ctx.memory.position()),
            o_que="Entrada no PCP")

    def _id_do_npc_entrada(self) -> int | None:
        """Id do NPC 'Soul of Flood Dragon' na lista de entidades, ou None."""
        alvo = mapa_pcp.NPC_ENTRADA
        try:
            entidades = ler_entidades(self.ctx.memory)
            for e in entidades:
                if not e.jogador and e.nome.strip() == alvo:
                    return e.id
            ctx = self.ctx
            ctx.log.debug(
                "PCP entidades: %d no total; exemplos=%s",
                len(entidades),
                [e.nome for e in entidades[:8]])
        except Exception:
            pass
        return None

    # ==================================================================
    # Sair
    # ==================================================================

    def ir_ate_a_saida(self) -> bool:
        """De dentro até o Soul of Flood Dragon (a chegada, (351,-60) -- a medir)."""
        self.nav.goto(mapa_pcp.CHEGADA_NA_CAVE, usar_mapa=False,  # dentro da instância
                      max_seconds=mapa_pcp.TETOS_DE_ESTAGIO["exit"])
        return self._encostar(mapa_pcp.CHEGADA_NA_CAVE, "falar com o NPC de saída")

    def tentar_sair(self) -> bool:
        """Uma tentativa de sair. Só confirma com LEITURA: "não sei" não é fora.

        Ordem:

          1. MEMÓRIA: ClientGate interact no Soul of Flood Dragon +
             clicar_link no link de saída.
          2. LEGADO: `_falar_e_esperar` (caminho atual).
        """
        ctx = self.ctx

        # 0. COMANDO: sai sem NPC nem clique (`pedido_de_entrada.sair`).
        def fora_do_pcp() -> bool:
            pos = ctx.memory.position()
            return pos is not None and not mapa_pcp.dentro_do_pcp(pos)
        if sair_pela_memoria(ctx, CAVE_PCP, "PCP", fora_do_pcp):
            return True

        # 1. MEMÓRIA: ClientGate interact + clicar_link.
        if USE_FAUSTO_LOGIC:
            npc_id = self._id_do_npc_entrada()
            if npc_id is not None:
                gate, _erro = get_gate(self.ctx.pid)
                if gate is not None:
                    if clientgate_interagir(gate, ctx, npc_id,
                                            "saída do PCP"):
                        if self.clicar_link(mapa_pcp.LINK_SAIR_PCP) is not None:
                            log_success_once_per_run(
                                ctx,
                                "PCP saída: ClientGate interact (npc_id=%s)",
                                npc_id)

                            def fora() -> bool:
                                pos = ctx.memory.position()
                                return pos is not None and not mapa_pcp.dentro_do_pcp(pos)
                            return self.esperar_a_chegada(
                                fora, mapa_pcp.TETO_DA_TROCA_SAIDA, 0.04,
                                o_que="Saída do PCP")
                        self.fechar_dialogo()

        # 2. LEGADO: `_falar_e_esperar`.
        def fora() -> bool:
            pos = ctx.memory.position()
            return pos is not None and not mapa_pcp.dentro_do_pcp(pos)
        return self._falar_e_esperar(
            mapa_pcp.CHEGADA_NA_CAVE, mapa_pcp.LINK_SAIR_PCP,
            mapa_pcp.TETO_DA_TROCA_SAIDA, chegou=fora, o_que="Saída do PCP")

    def _falar_e_esperar(self, ponto, link: str, teto: float, chegou, o_que: str) -> bool:
        ctx = self.ctx
        if not self._tem_o_template(link):
            return False
        if not self.na_posicao_de_clicar(
                ponto, tolerancia=mapa_pcp.PRECISAO_NO_PONTO_DO_NPC, o_que=o_que):
            return False
        with self._f12():
            if self.falar_com_npc() is None:
                ctx.log.warning("PCP: não abri o diálogo do %s", mapa_pcp.NPC_NOME)
                return False
            if self.clicar_link(link) is None:
                self.fechar_dialogo()
                return False
            return self.esperar_a_chegada(chegou, teto, 0.04, o_que)
