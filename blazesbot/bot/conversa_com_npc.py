"""Falar com NPC de cave: abrir o diálogo, teleportar e comprar.

Porte de `Caves/NpcTalker.cs` (`Open`, `Talk`, `Teleport`, `ClearScreen`), de
`Caves/RichMan.cs` (a compra) e de `CaveKit.TeleportTo`. Código testado no jogo: a
ordem, os cliques, os tempos e as mensagens são os dele.

DEPENDÊNCIA CRUZADA: nasceu em `bot/hollow/conversa.py` e subiu em 15/12/2026 para a
CWC usar. Quem usa: `bot/hollow/conversa.ConversaComNpc` (subclasse que injeta os
NPCs, a cave de cada teleporte e o rótulo de log), `ConversaDeQuest` e o preparo em
Stone, lá mesmo; `AcaoDeNpc` monta os NPCs em `bot/hollow/mapa_hollow.py`. Mexer
aqui mexe no Hollow. O que NÃO subiu: a quest, o preparo e a volta a Stone City.

CONVERSÃO DE TELA, a mesma do `NpcTalker`: o NPC é ponto do mundo
(`w / 2 + (h / 768) * (x - 512)`, `Anchor.WORLD`), com a varredura somada em pixels
depois da conversão; a opção do diálogo e a loja são absolutos (`Anchor.TOP_LEFT`):
"o diálogo não muda de lugar com a resolução".

GUARDA ESTADO, e a rotina precisa de UMA instância: `ConversaComNpc` lembra o ponto
que abriu cada NPC.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from ..core import stone_city
from ..core.bolsa_pela_memoria import quantos_na_bolsa
from ..core.coords import ANCHOR_THRESHOLD, TEMPLATE_ANCHORS, Anchor
from ..core.mapa_grande import fechar as fechar_o_mapa
from ..core.rota import Ponto, distancia
from ..core.vision import capture_window, find_template
from . import (
    caminho_do_jogo,
    compra_pela_memoria,
    dialogo_pela_memoria,
    retorno_a_cidade,
)
from .andador_de_cave import (
    ALCANCE_DO_AJUSTE,
    TETO_PELO_CAMINHO_DO_JOGO,
    Andador,
    ponto_na_tela,
)
from .context import BotContext
from .dialogo_pela_memoria import id_do_npc
from .esconder import EsconderOsJogadores
from .pedido_de_entrada import PedidoDeEntrada

# A pose em que os `clique_npc` do FaustoBot acertam: (zoom, giro, inclinação).
POSE_DA_CONVERSA = (380.0, 0.0, 40.0)
ESPERA_DA_CAMERA = 0.4

# A rajada no NPC: 5 cliques direitos em volta do ponto, 20 ms entre eles; se a
# linha não abrir, 25 px acima e abaixo. Pixels da tela, depois da conversão.
VARREDURA_DA_RAJADA = (-50, -30, -10, 10, 30)
LINHAS_DA_RAJADA = (0, -25, 25)
ESPERA_NA_RAJADA = 0.02
TENTATIVAS_DE_ABRIR = 3
TETO_DO_DIALOGO = 1.0
PASSO_DO_DIALOGO = 0.3
ESPERA_COM_DIALOGO_ABERTO = 0.2
ESPERA_DEPOIS_DE_NAO_ABRIR = 0.8
ESPERA_DA_OPCAO = 0.1
# Um teleporte de viagem (Panda, Fay): quem chama repete se vencer.
TETO_DO_TELEPORTE = 60.0

# As janelas que atrapalham o clique no NPC, fechadas com Esc enquanto houver uma.
JANELA_DE_QUEST = "state_quest_janela.png"
JANELA_DE_DESTRUIR = "janela_destroy.png"    # `miscdestroy.bmp` do FaustoBot
JANELAS_QUE_ATRAPALHAM = (
    TEMPLATE_ANCHORS["dialogue"][0], JANELA_DE_QUEST,
    TEMPLATE_ANCHORS["buy"][0], TEMPLATE_ANCHORS["sell"][0],
    TEMPLATE_ANCHORS["block_list"][0], TEMPLATE_ANCHORS["friend_list"][0],
    "state_bag_tabs.png", "janela_de_dado_titulo.png", "btn_pick_up_all.png", JANELA_DE_DESTRUIR,
)
VEZES_DE_LIMPAR_A_TELA = 6
ESPERA_DEPOIS_DO_ESC = 0.5

# O teleporte: chegou a menos de 20 m do ponto, ou mudou de mapa; sem ponto de
# chegada, a mais de 40 m de onde estava.
RAIO_DE_CHEGADA = 20
SALTO_SEM_PONTO_DE_CHEGADA = 40
PEDIDOS_POR_CONFERENCIA = 15   # nome do lugar (Lua) e `ao_tentar` a cada pedido: 15/s, não 30 (10/12/2026)
ESPERA_DEPOIS_DE_CHEGAR = 1.0
FALHAS_DA_RAJADA_RAPIDA = 12
VOLTAS_ENTRE_AVISOS = 50
# Entrada de cave que repete até liberar (`fast`): ~0,4 s por tentativa.
ESPERA_COM_DIALOGO_ABERTO_RAPIDO = 0.02
ESPERA_DA_OPCAO_RAPIDO = 0.05
PASSO_DA_CHEGADA_RAPIDA = 0.05
VOLTAS_DA_CHEGADA_RAPIDA = 2
# Teleporte comum: 400 ms e depois espera a chegada até 3 s.
ESPERA_DA_CHEGADA = 0.4
PASSO_DA_CHEGADA = 0.1
TETO_DA_CHEGADA = 3.0
TETO_FINAL_DA_CHEGADA = 2.0
PASSO_FINAL_DA_CHEGADA = 0.3

# Loja: o item a partir do botão Buy, das posições (197,326), (197,292) e (182,710)
# da tabela de interface. O botão sai do título "Buy" (`TEMPLATE_ANCHORS["buy"]`).
RETURN_CHARM_DESDE_O_BUY = (15, -384)
# Nome do item na loja do Rich Man e na bolsa (medido em 23/11/2026 pela lista da
# loja, `NNpcShopExInfo`): "Return Charm" sozinho não casava.
NOME_DO_RETURN_CHARM = retorno_a_cidade.NOME_DA_PEDRA_DE_RETORNO
# A Fay de Stone City é a estação 32 (`core/stone_city.COMANDO_DA_FAY_PARA_*`).
ESTACAO_DA_FAY_DE_STONE = "traffic:Station?from=32&"
ENERGY_CHARM_DESDE_O_BUY = (15, -418)
ESPERA_DA_OPCAO_DE_COMPRA = 1.0
VEZES_DE_PROCURAR_A_JANELA = 12
PASSO_DE_PROCURAR_A_JANELA = 0.25
CLIQUES_DO_RETURN_CHARM = 1
ESPERA_DO_RETURN_CHARM = 1.0
ESPERA_DO_BUY_RETURN_CHARM = 0.5
CLIQUES_DO_ENERGY_CHARM = 6
# O item da quest é o "Strong Energy Charm" (ao vivo, 29/11/2026: a loja do Immortal
# Lee lista Magic Star Wand | Strong Energy Charm | Hammer; "Energy Charm" não casava).
NOME_DO_ENERGY_CHARM = "Strong Energy Charm"
ESPERA_DO_ENERGY_CHARM = 0.5
ESPERA_DO_BUY_ENERGY_CHARM = 1.0
ESPERA_DEPOIS_DO_OK = 0.1
VEZES_DE_FECHAR_A_LOJA = 3
ESPERA_DE_FECHAR_A_LOJA = 0.2
# O "Ok" genérico (`Team_InviteOk.bmp` do FaustoBot), recortado à parte; sem ele,
# vale a caixa de item precioso, a única confirmação que o BlazesBot já reconhece.
BOTAO_OK_GENERICO = "btn_ok_generico.png"
# Recortes copiados do FaustoBot (`Dialogue_Quest.bmp`, `Team_InviteOk.bmp`, `destroy.bmp`) valem com
# a precisão dele: mais frouxa, sobra Esc, e Esc sem janela abre o menu System.
LIMIAR_DOS_RECORTES_DO_FAUSTOBOT = 0.90
RECORTES_DO_FAUSTOBOT = (JANELA_DE_QUEST, BOTAO_OK_GENERICO, JANELA_DE_DESTRUIR)

Parar = Callable[[], bool]

# O que `_opcao_pelo_acerto` devolve à volta do teleporte.
_CHEGOU, _DE_NOVO, _CLICOU = "chegou", "de novo", "clicou"


@dataclass(frozen=True)
class AcaoDeNpc:
    """Uma conversa com NPC. Cliques na base 1024x768, com a câmera padronizada
    (giro 0, inclinação 40, distância 380). `chegada`: onde o teleporte deixa o
    personagem (`None` = a conversa não teleporta).

    SEM CLIQUE, PRIMEIRO (usuário, 22/11/2026: "toda interação com NPC pela
    memória"): `comando` é o link da opção (`traffic:Station?from=A&to=B`), mandado
    pelo gate depois do interact; `quest` é o id da quest (`task:TryAccept`/
    `TryFinish` + o botão da janela). Os cliques ficam de reserva. Ids e estações
    do FaustoBot; medidos na conta01: 56->57 e a quest 2791 (`docs/LUA-DO-CLIENTE.md`).
    """

    npc: str
    opcao: str
    clique_npc: Ponto
    clique_opcao: Ponto
    chegada: Ponto | None = None
    comando: str = ""
    quest: int = 0
    lugar: Ponto | None = None   # onde fica o NPC que a memória traz sem nome


def _achar(ctx: BotContext, quadro, template: str) -> tuple[int, int] | None:
    """O centro do template no quadro. Sem o template recortado: não achou."""
    modelo = ctx.templates.load(template)
    if quadro is None or modelo is None:
        return None
    limiar = (LIMIAR_DOS_RECORTES_DO_FAUSTOBOT if template in RECORTES_DO_FAUSTOBOT
              else ANCHOR_THRESHOLD)
    return find_template(quadro, modelo, threshold=limiar)


def _achar_na_tela(ctx: BotContext, template: str) -> tuple[int, int] | None:
    return _achar(ctx, capture_window(ctx.hwnd), template)


class ConversaComNpc:
    """`NpcTalker`: abre o diálogo pela rajada e clica a opção na posição fixa."""

    def __init__(self, ctx: BotContext, andador: Andador, quem: str,
                 npcs: Mapping[str, AcaoDeNpc] | None = None,
                 cave_do_teleporte: Mapping[str, int] | None = None,
                 rotulos: Mapping[int, str] | None = None) -> None:
        """`quem`: a cave, no log. `npcs`: os de `teleportar_para`. `cave_do_teleporte`:
        npc -> cave que entra pela memória (fora daqui, só o diálogo). `rotulos`: o
        rótulo de log do pedido de entrada, quando a cave não é `quem`."""
        self.ctx = ctx
        self.andador = andador
        self.quem = quem
        self.npcs = npcs or {}
        self.cave_do_teleporte = cave_do_teleporte or {}
        self.rotulos = rotulos or {}
        self.esconder = EsconderOsJogadores(ctx)
        # O ponto da tela que abriu cada NPC, para o laço rápido do teleporte.
        self._acertos: dict[AcaoDeNpc, Ponto] = {}

    def dialogo_aberto(self) -> bool:
        """`NpcTalker.DialogOpen`: pela memória (responde minimizado); o título
        "Dialogue" na tela é a reserva quando a memória não sabe (regra do BC)."""
        pela_memoria = dialogo_pela_memoria.aberto(self.ctx, None)
        if pela_memoria is not None:
            return pela_memoria
        return _achar_na_tela(self.ctx, TEMPLATE_ANCHORS["dialogue"][0]) is not None

    def _esperar_o_dialogo(self, teto: float) -> bool:
        fim = time.monotonic() + teto
        while time.monotonic() < fim:
            if self.dialogo_aberto():
                return True
            self.ctx.tick(PASSO_DO_DIALOGO)
        return False

    def limpar_a_tela(self) -> None:
        """`NpcTalker.ClearScreen`: Esc só enquanto houver janela, senão abre o System."""
        ctx = self.ctx
        fechar_o_mapa(ctx)
        for _ in range(VEZES_DE_LIMPAR_A_TELA):
            quadro = capture_window(ctx.hwnd)
            if quadro is None or not any(_achar(ctx, quadro, t) is not None
                                         for t in JANELAS_QUE_ATRAPALHAM):
                return
            ctx.press("ESC", hold=0)
            ctx.tick(ESPERA_DEPOIS_DO_ESC)

    def fechar_dialogo(self) -> bool:
        """Sem clique: esconde o diálogo e a janela de quest pela própria interface."""
        return dialogo_pela_memoria.fechar(self.ctx)

    def _pose_da_camera(self) -> None:
        memoria = self.ctx.memory
        if memoria.camera_na_pose_certa(POSE_DA_CONVERSA) is not True:
            memoria.set_camera(*POSE_DA_CONVERSA)
            self.ctx.tick(ESPERA_DA_CAMERA)

    def _rajada(self, x: int, y: int) -> None:
        """5 cliques direitos varrendo x, 20 ms entre eles."""
        ctx = self.ctx
        for dx in VARREDURA_DA_RAJADA:
            ctx.wait_if_paused()
            ctx.input.passar_o_mouse(x + dx, y)
            ctx.right_click((x + dx, y), repetir=False, andar=False)
            ctx.tick(ESPERA_NA_RAJADA)

    def _garantir_o_ponto(self, ponto: Ponto | None,
                          ir_ao_ponto: Parar | None) -> None:
        """`NpcTalker.EnsureSpot`: fora do ponto EXATO do NPC, volta a ele."""
        eu = self.ctx.memory.position()
        if ponto is None or ir_ao_ponto is None or eu is None or eu == ponto:
            return
        self.ctx.log.info("fora do ponto do NPC (%s, %s ≠ %s, %s); voltando.",
                          eu[0], eu[1], ponto[0], ponto[1])
        ir_ao_ponto()

    def abrir(self, acao: AcaoDeNpc, tentativas: int = TENTATIVAS_DE_ABRIR,
              ponto: Ponto | None = None, ir_ao_ponto: Parar | None = None,
              parar: Parar | None = None) -> bool:
        """`NpcTalker.Open`: true com o diálogo aberto. Não espera sair de combate.

        MEMÓRIA PRIMEIRO, como a BC e a HH (especificação do Hollow, 21/11/2026):
        `interact` pelo ClientGate; a rajada de clique na cena 3D, com a pose de
        câmera dela, é a reserva.
        """
        ctx = self.ctx
        self.limpar_a_tela()
        if not self.dialogo_aberto() and dialogo_pela_memoria.abrir(
                self, acao.npc, self.quem, TETO_DO_DIALOGO):
            ctx.tick(ESPERA_COM_DIALOGO_ABERTO)
            return True
        self._pose_da_camera()
        if not ctx.aliados_a_vista:
            self.esconder.prender("conversa com NPC")
        x, y = ponto_na_tela(ctx, *acao.clique_npc, Anchor.WORLD)
        for _ in range(tentativas):
            ctx.wait_if_paused()
            if parar is not None and parar():
                return False
            self._garantir_o_ponto(ponto, ir_ao_ponto)
            if not self.dialogo_aberto():
                for dy in LINHAS_DA_RAJADA:
                    if parar is not None and parar():
                        return False
                    self._rajada(x, y + dy)
                    if self._esperar_o_dialogo(TETO_DO_DIALOGO):
                        self._acertos[acao] = (x, y + dy)
                        break
            if self._esperar_o_dialogo(TETO_DO_DIALOGO):
                ctx.tick(ESPERA_COM_DIALOGO_ABERTO)
                return True
            combate = " (em combate)" if ctx.memory.in_battle() else ""
            ctx.log.warning("%s: o diálogo não abriu%s; tentando de novo.",
                            acao.npc, combate)
            ctx.tick(ESPERA_DEPOIS_DE_NAO_ABRIR)
        return False

    def _clicar_na_opcao(self, acao: AcaoDeNpc) -> None:
        self.ctx.click(ponto_na_tela(self.ctx, *acao.clique_opcao, Anchor.TOP_LEFT))

    def falar(self, acao: AcaoDeNpc, tentativas: int = TENTATIVAS_DE_ABRIR,
              ponto: Ponto | None = None, ir_ao_ponto: Parar | None = None,
              espera_da_opcao: float = ESPERA_DA_OPCAO,
              parar: Parar | None = None) -> bool:
        """`NpcTalker.Talk`: abre o diálogo e clica na opção."""
        if not self.abrir(acao, tentativas, ponto, ir_ao_ponto, parar):
            return False
        self._clicar_na_opcao(acao)
        self.ctx.tick(espera_da_opcao)
        self.ctx.log.info('%s: "%s".', acao.npc, acao.opcao)
        return True

    def _chegou(self, acao: AcaoDeNpc, inicio: Ponto | None,
                mapa_inicial: str | None, com_o_nome: bool = True) -> bool:
        """`NpcTalker.Arrived`: mudou de mapa, ou perto do ponto de chegada."""
        eu = self.ctx.memory.position()
        if eu is None:
            return False
        mapa = caminho_do_jogo.nome_do_lugar(self.ctx) if com_o_nome else None
        if mapa_inicial and mapa and mapa.lower() != mapa_inicial.lower():
            return True
        if acao.chegada is not None:
            return distancia(eu, acao.chegada) < RAIO_DE_CHEGADA
        return self._saltou(eu, inicio)

    @staticmethod
    def _saltou(eu: Ponto, inicio: Ponto | None) -> bool:
        return (inicio is not None
                and abs(eu[0] - inicio[0]) + abs(eu[1] - inicio[1])
                > SALTO_SEM_PONTO_DE_CHEGADA)

    def _assentar(self) -> bool:
        """`NpcTalker.Settle`: 1000 ms depois de chegar."""
        self.ctx.tick(ESPERA_DEPOIS_DE_CHEGAR)
        return True

    def _esperar_a_chegada(self, acao: AcaoDeNpc, teto: float) -> bool:
        """`NpcTalker.WaitArrive`."""
        ctx = self.ctx
        inicio = ctx.memory.position()
        fim = time.monotonic() + teto
        while time.monotonic() < fim:
            ctx.tick(PASSO_FINAL_DA_CHEGADA)
            eu = ctx.memory.position()
            if eu is None:
                continue
            if acao.chegada is not None and distancia(eu, acao.chegada) < RAIO_DE_CHEGADA:
                return True
            if acao.chegada is None and self._saltou(eu, inicio):
                return True
        return False

    def _opcao_pelo_acerto(self, acao: AcaoDeNpc, acerto: Ponto, ponto: Ponto | None,
                           ir_ao_ponto: Parar | None, rapido: bool,
                           chegou: Parar) -> str:
        """Rajadas no ponto que já abriu, até o diálogo abrir, e o clique na opção."""
        ctx = self.ctx
        self._garantir_o_ponto(ponto, ir_ao_ponto)
        aberto = self.dialogo_aberto()
        falhas = 0
        while not aberto:
            ctx.wait_if_paused()
            if chegou():
                return _CHEGOU
            if falhas >= FALHAS_DA_RAJADA_RAPIDA:
                del self._acertos[acao]     # o ponto deixou de abrir: varre de novo
                return _DE_NOVO
            self._rajada(*acerto)
            aberto = self.dialogo_aberto()
            falhas += 1
        ctx.tick(ESPERA_COM_DIALOGO_ABERTO_RAPIDO if rapido
                 else ESPERA_COM_DIALOGO_ABERTO)
        # Rápido: o diálogo visto podia ser o da tentativa passada, fechando com a
        # cave cheia, e o clique sairia no chão, tirando o personagem do ponto.
        if rapido and not self.dialogo_aberto():
            return _DE_NOVO
        self._clicar_na_opcao(acao)
        ctx.tick(ESPERA_DA_OPCAO_RAPIDO if rapido else ESPERA_DA_OPCAO)
        return _CLICOU

    def _esperar_depois_da_opcao(self, rapido: bool, chegou: Parar) -> None:
        """Depois da opção: confere a chegada, sem mandar clique na tela de carga."""
        ctx = self.ctx
        if rapido:
            for _ in range(VOLTAS_DA_CHEGADA_RAPIDA):
                ctx.tick(PASSO_DA_CHEGADA_RAPIDA)
                if chegou():
                    return
            return
        ctx.tick(ESPERA_DA_CHEGADA)
        esperado = ESPERA_DA_CHEGADA
        while esperado < TETO_DA_CHEGADA and not chegou():
            ctx.tick(PASSO_DA_CHEGADA)
            esperado += PASSO_DA_CHEGADA

    def _viajar_por_comando(self, acao: AcaoDeNpc, chegou: Parar,
                            ir: Parar | None) -> bool:
        """Interact + o link pelo gate; falhou, vai ao ponto e tenta mais uma vez.

        A Transport Fay de MDV só entra na lista de entidades de perto (CWC ao
        vivo, 20/12/2026): de ~55 u o id não saiu, a conta caiu no clique e
        perdeu 1 min; do ponto, o mesmo comando teleportou na hora.
        """
        if chegou():
            return False
        if dialogo_pela_memoria.viajar(self, acao.npc, acao.comando, chegou, self.quem):
            return True
        if ir is None:
            return False
        ir()
        return (not chegou() and dialogo_pela_memoria.viajar(
            self, acao.npc, acao.comando, chegou, self.quem)) or chegou()

    def teleportar(self, acao: AcaoDeNpc, teto: float | None,
                   ponto: Ponto | None = None, ir_ao_ponto: Parar | None = None,
                   rapido: bool = False) -> bool:
        """`NpcTalker.Teleport`. `teto=None`: sem limite, até entrar."""
        ctx = self.ctx
        fim = None if teto is None else time.monotonic() + teto
        inicio, mapa_inicial = ctx.memory.position(), caminho_do_jogo.nome_do_lugar(ctx)

        def chegou() -> bool:
            return self._chegou(acao, inicio, mapa_inicial)

        # Já teleportou? Então não volta ao NPC nem clica nele de novo.
        ir = (None if ir_ao_ponto is None
              else lambda: not chegou() and ir_ao_ponto())
        voltas = 0
        # Sem clique: interact + o link da opção pelo gate, conferido pela posição.
        if acao.comando and self._viajar_por_comando(acao, chegou, ir):
            return self._assentar()
        self.limpar_a_tela()
        while fim is None or time.monotonic() < fim:
            ctx.wait_if_paused()
            if chegou():
                return self._assentar()
            acerto = self._acertos.get(acao)
            if acerto is None:
                if not self.falar(acao, ponto=ponto, ir_ao_ponto=ir, parar=chegou):
                    return chegou() and self._assentar()
            else:
                passo = self._opcao_pelo_acerto(acao, acerto, ponto, ir, rapido, chegou)
                if passo == _CHEGOU:
                    return self._assentar()
                if passo == _DE_NOVO:
                    continue
            if acao.chegada is not None and ctx.memory.position() == acao.chegada:
                return True
            self._esperar_depois_da_opcao(rapido, chegou)
            if chegou():
                return self._assentar()
            voltas += 1
            if voltas % VOLTAS_ENTRE_AVISOS == 0:
                ctx.log.info("%s: ainda não teleportou (cave cheia?); repetindo.",
                             acao.npc)
        return ((chegou() or self._esperar_a_chegada(acao, TETO_FINAL_DA_CHEGADA))
                and self._assentar())

    def teleportar_para(self, npc: str, rota: str, teto: float | None,
                        ao_tentar: Callable[[], object] | None = None) -> None:
        """`CaveKit.TeleportTo`: fala no fim da rota e repete até teleportar.

        Sem limite (`teto=None`) é entrada de cave: tentativas rápidas. `ao_tentar`
        roda a cada pedido pela memória (o LW faz o time ali, `_time_na_porta_do_lw` do Hollow).
        """
        andador = self.andador
        acao = self.npcs[npc]
        # Além do alcance do ajuste (o preparo em Stone não para mais no Rich, de
        # onde a rota gravada sai): o caminho do jogo até o fim da rota, antes de falar.
        longe = andador.distancia(andador.fim_da_rota(rota))
        if longe is not None and longe > ALCANCE_DO_AJUSTE:
            andador.ir_direto_ao_fim(rota)
        if (acao.comando or "").startswith(ESTACAO_DA_FAY_DE_STONE):
            self._ate_o_alcance_da_fay()
        cave = self.cave_do_teleporte.get(npc)
        if cave is not None and self._entrar_pela_memoria(acao, cave, rota, ao_tentar):
            return
        while not self.teleportar(acao, teto, andador.fim_da_rota(rota),
                                  lambda: andador.tentar_andar(rota),
                                  rapido=teto is None):
            andador.conferir()
            self.ctx.log.warning("%s: não teleportou; tentando de novo.", acao.npc)

    def _ate_o_alcance_da_fay(self) -> None:
        """O comando da Fay de Stone só sai a até 7 u dela (`stone_city.ALCANCE_DA_FAY`).

        Vinda do Rich Man (~25 u) o `traffic:Station?from=32&to=15` "não moveu" e o
        link por clique levou ~7 s a mais (conta01 e conta02, 28/11/2026). O
        caminho do jogo contorna o muro entre os dois.
        """
        ctx = self.ctx
        eu = ctx.memory.position()
        if eu is not None and distancia(eu, stone_city.POSICAO_DA_FAY) > stone_city.ALCANCE_DA_FAY:
            caminho_do_jogo.andar(ctx, stone_city.POSICAO_DA_FAY, teto=TETO_PELO_CAMINHO_DO_JOGO,
                                  perto=stone_city.ALCANCE_DA_FAY)

    def _entrar_pela_memoria(self, acao: AcaoDeNpc, cave: int, rota: str,
                             ao_tentar: Callable[[], object] | None = None) -> bool:
        """A porta como na BC e na HH: Interact no NPC + `RequestIntoEctype`, sem tela.

        Repete na cadência comum (`bot/pedido_de_entrada`) até a chegada, sem teto,
        como a fila do diálogo. False = o pedido não saiu (sem gate, NPC fora da
        lista): o diálogo por imagem de sempre assume.
        """
        ctx = self.ctx
        inicio, mapa_inicial = ctx.memory.position(), caminho_do_jogo.nome_do_lugar(ctx)

        pedidos = [0]

        def chegou() -> bool:   # a posição a cada pedido; o nome, a cada N
            return self._chegou(acao, inicio, mapa_inicial, pedidos[0] % PEDIDOS_POR_CONFERENCIA == 0)

        if not chegou():
            self.andador.tentar_andar(rota)
        pedido = PedidoDeEntrada(ctx, cave, self.rotulos.get(cave, self.quem))  # log por cave
        ctx.log.info("%s: entrando pela memória (cave %s).", acao.npc, cave)
        while not chegou():
            if not pedido.pedir(lambda: id_do_npc(ctx, acao.npc, acao.lugar)):
                return chegou() and self._assentar()
            if ao_tentar is not None and pedidos[0] % PEDIDOS_POR_CONFERENCIA == 0:
                ao_tentar()
            pedidos[0] += 1
            pedido.pausar()
        ctx.log.info("%s: entrei pela memória.", acao.npc)
        return self._assentar()


class Loja:
    """`RichMan`, a compra. A mesma para o Rich Man e o Immortal Lee."""

    def __init__(self, ctx: BotContext, conversa: ConversaComNpc) -> None:
        self.ctx = ctx
        self.conversa = conversa

    def comprar_return_charm(self, acao: AcaoDeNpc) -> bool:
        """`RichMan.BuyReturnCharm`: 1 Return Charm."""
        self.ctx.log.info("Comprando o Return Charm.")
        return self._comprar(
            acao, RETURN_CHARM_DESDE_O_BUY,
            CLIQUES_DO_RETURN_CHARM, ESPERA_DO_RETURN_CHARM, ESPERA_DO_BUY_RETURN_CHARM,
            NOME_DO_RETURN_CHARM)

    def comprar_energy_charm(self, acao: AcaoDeNpc) -> bool:
        """`RichMan.BuyEnergyCharm`: quest de Super Skill, no Immortal Lee.

        Só o que falta para `CLIQUES_DO_ENERGY_CHARM`, pela bolsa lida da memória.
        """
        tem = quantos_na_bolsa(self.ctx, NOME_DO_ENERGY_CHARM) or 0
        faltam = CLIQUES_DO_ENERGY_CHARM - tem
        if faltam <= 0:
            self.ctx.log.info("%s na bolsa: %s; não compro.", NOME_DO_ENERGY_CHARM, tem)
            return True
        self.ctx.log.info("Comprando %s %s (tenho %s).", faltam, NOME_DO_ENERGY_CHARM, tem)
        return self._comprar(
            acao,
            ENERGY_CHARM_DESDE_O_BUY, faltam, ESPERA_DO_ENERGY_CHARM,
            ESPERA_DO_BUY_ENERGY_CHARM, NOME_DO_ENERGY_CHARM)

    def _comprar(self, acao: AcaoDeNpc, item: Ponto,
                 cliques: int, espera_do_item: float, espera_do_buy: float,
                 nome_do_item: str) -> bool:
        ctx = self.ctx
        # Pela memória primeiro (loja por comando, conferida pelo dinheiro).
        if compra_pela_memoria.comprar(ctx, acao.npc, nome_do_item, cliques):
            return True
        if not self.conversa.falar(acao, espera_da_opcao=ESPERA_DA_OPCAO_DE_COMPRA):
            ctx.log.warning("não consegui abrir a compra do %s.", acao.npc)
            self._fechar_as_janelas()
            return False
        botao = self._esperar_o_botao_buy()
        if botao is None:
            ctx.log.warning("a janela Buy do %s não abriu.", acao.npc)
            self._fechar_as_janelas()
            return False
        for _ in range(cliques):
            ctx.click((botao[0] + item[0], botao[1] + item[1]))
            ctx.tick(espera_do_item)
        ctx.click(botao)
        ctx.tick(espera_do_buy)
        self._confirmar_se_pedir()
        self._fechar_as_janelas()
        return True

    def _esperar_o_botao_buy(self) -> Ponto | None:
        """O botão Buy, a partir do título da janela Buy."""
        ctx = self.ctx
        modelo, pontos = TEMPLATE_ANCHORS["buy"]
        dx, dy = pontos["buy_button"]
        for _ in range(VEZES_DE_PROCURAR_A_JANELA):
            titulo = _achar_na_tela(ctx, modelo)
            if titulo is not None:
                return (titulo[0] + dx, titulo[1] + dy)
            ctx.tick(PASSO_DE_PROCURAR_A_JANELA)
        return None

    def _confirmar_se_pedir(self) -> None:
        """`RichMan.ConfirmIfAsked`: caixa de confirmação aberta, clica em Ok."""
        ctx = self.ctx
        quadro = capture_window(ctx.hwnd)
        ok = _achar(ctx, quadro, BOTAO_OK_GENERICO)
        if ok is None:
            modelo, pontos = TEMPLATE_ANCHORS["precious"]
            caixa = _achar(ctx, quadro, modelo)
            if caixa is None:
                return
            ok = (caixa[0] + pontos["ok"][0], caixa[1] + pontos["ok"][1])
        ctx.click(ok)
        ctx.tick(ESPERA_DEPOIS_DO_OK)

    def _fechar_as_janelas(self) -> None:
        """`RichMan.CloseWindows`: Esc só enquanto houver janela da loja aberta."""
        ctx = self.ctx
        modelos = (TEMPLATE_ANCHORS["sell"][0], TEMPLATE_ANCHORS["buy"][0],
                   TEMPLATE_ANCHORS["dialogue"][0])
        for _ in range(VEZES_DE_FECHAR_A_LOJA):
            quadro = capture_window(ctx.hwnd)
            if quadro is None or all(_achar(ctx, quadro, m) is None for m in modelos):
                return
            ctx.press("ESC", hold=0)
            ctx.tick(ESPERA_DE_FECHAR_A_LOJA)


