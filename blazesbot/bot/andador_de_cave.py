"""Andar pelas rotas gravadas de uma cave (nó e clique), como o FaustoBot anda.

Porte de `Caves/RouteWalker.cs`, das peças de `Bot/Navigator.cs` que ele usa
(`MinimapClick`, `BigMapClick`, `BigMapRun`, `WalkToNode`, `AdjustTo`, `StillTimer`,
`StepToward`, `StopHere`, `CursorReset`) e das rotas de `Caves/CaveKit.cs` (`Walk`,
`TryWalk`, `RouteEnd`, `InStone`, `Tick`). Código testado no jogo: a ordem, os
cliques, os tempos e as mensagens de log são os dele.

DEPENDÊNCIA CRUZADA: nasceu em `bot/hollow/andador.py` e subiu em 15/12/2026 para a
CWC usar. Quem usa: `bot/hollow/andador.Andador` (subclasse que injeta as rotas e
guarda o que é do Hollow e do LW: etapas, espera em Stone, fila da conta fraca) e
`bot/conversa_com_npc.py`; `bot/corrida_na_rota.py` entra pelos métodos dele.
Mexer aqui mexe no Hollow. As rotas chegam por parâmetro:
`{nome: ((x, y, clique_x, clique_y), ...)}`.

POR QUE NÃO É O `bot/navegacao.py`: lá o trajeto é contínuo, com tolerância por área
e sem o clique gravado. As rotas gravadas só funcionam clicando o ponto gravado a
partir do nó anterior EXATO, e é esse contrato que este módulo porta.

CONVERSÃO DE TELA, a mesma do `Navigator`: minimapa preso ao canto superior direito
(`w - (1024 - x)`, `Anchor.TOP_RIGHT`) e mapa grande centralizado e sem escala
(`w / 2 + x - 512`, `Anchor.CENTER`). Todo clique de andar sai com `repetir=False`:
aqui cada clique é uma ordem de andar, e o FaustoBot manda um só.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import Path

import cv2

from ..core import mapa_grande
from ..core.coords import Anchor, _from_base
from ..core.petbug import restaurar_janela
from ..core.rota import Ponto, distancia
from ..core.vision import capture_window
from . import caminho_do_jogo, corrida_na_rota, zoom_do_minimapa
from .context import BotContext
from .morte import morte_confirmada

# O minimapa na base 1024x768: um clique gravado até este raio do centro é dele.
CENTRO_DO_MINIMAPA_NA_BASE = (919, 115)
RAIO_DOS_CLIQUES_NO_MINIMAPA = 75
# `cursorReset` do RaaskiBot: fora do círculo do minimapa, preso à direita.
DESCANSO_DO_CURSOR = (903, 181)
ESPERA_DO_DESCANSO_DO_CURSOR = 0.05

# `UiTiming.Delay` do FaustoBot: do cursor no ponto até o clique no mapa grande.
ESPERA_DO_MAPA_GRANDE = 0.5
TETO_PARA_COMECAR_A_ANDAR = 2.5
PASSO_PARA_COMECAR_A_ANDAR = 0.15
# Parado por mais que isto, longe do destino: a caminhada acabou.
TETO_PARADO_NO_MAPA_GRANDE = 2.5
PASSO_DE_ACOMPANHAR = 0.02
# O personagem voltou para longe do nó já alcançado (lag): a corrida para ali.
RECUO_DE_ROLLBACK = 12

ESPERA_DEPOIS_DO_CLIQUE_NO_MINIMAPA = 0.5
PASSO_DE_ESPERAR_O_NO = 0.001
# Teto de cada clique: 8 s mais o tempo de andar a distância (2 m/s).
TETO_BASE_DO_CLIQUE = 8.0
METROS_POR_SEGUNDO = 2.0

# `FUN_0047dd00`: só ajusta a até 55 m; parado por mais de 1 s, desiste.
ALCANCE_DO_AJUSTE = 55
# O caminho do jogo (`bot/caminho_do_jogo`): o mesmo teto medido da ida ao
# vendedor da BC (`bc/vendor.TETO_PELO_CAMINHO_DO_JOGO`).
TETO_PELO_CAMINHO_DO_JOGO = 45.0
# Depois de apertar a skill de velocidade, antes de sair correndo.
ESPERA_DA_SKILL_DE_VELOCIDADE = 0.15
LIMIAR_PARADO_NO_AJUSTE = 1
VEZES_ANDANDO_NO_AJUSTE = 24
PASSO_ANDANDO_NO_AJUSTE = 0.2

# `FUN_0047b31c`: o minimapa só leva a menos de 61 m.
ALCANCE_DO_MINIMAPA = 61
TETO_PARA_CHEGAR_NO_NO = 40.0
PASSO_DE_ESPERAR_PARAR = 0.02
TETO_PARA_SAIR_DO_LUGAR = 1.5
LIMIAR_PARADO_NA_CHEGADA = 0.25
METROS_POR_SEGUNDO_NO_NO = 3.0

ESPERA_ENTRE_OS_NOS = 0.05
ESPERA_NO_FIM_DA_ROTA = 0.15
ESPERA_ENTRE_RECUPERACOES = 0.3
ESPERA_ENTRE_PRIMEIROS_CLIQUES = 0.3
FALHAS_POR_NO = 5
REPETICOES_DO_PRIMEIRO_CLIQUE = 2
TENTATIVAS_POR_NO_NA_RECUPERACAO = 2
RAIO_DO_PARADO = 2
DISTANCIA_PARA_RECUPERAR_PELO_MAPA = 30
TOLERANCIA_DA_ROTA = 5
TOLERANCIA_DE_APROXIMACAO_FINAL = 3
TOLERANCIA_DO_MAPA_NO_ULTIMO_NO = 4
FOLGA_DO_ULTIMO_NO = 1

# `StartChecks`: os cliques das rotas valem 1 px por metro, só no zoom out máximo.
CLIQUES_DE_ZOOM_OUT = 3
ESPERA_ENTRE_CLIQUES_DE_ZOOM_OUT = 0.15
ESPERA_DA_JANELA_RESTAURADA = 1.0
class ErroDeCave(Exception):
    """`CaveException`: a run termina e a seguinte recomeça do início."""


class AtalhoDeCharmErrado(ErroDeCave):
    """`WrongCharmException`: o atalho do Return Charm levou a outro lugar."""


class MorteNaCave(Exception):
    """`CaveDeath`: o personagem morreu dentro de uma rotina da cave."""


def ponto_na_tela(ctx: BotContext, x: int, y: int, ancora: Anchor) -> Ponto:
    """Um ponto da base 1024x768 no tamanho atual do jogo."""
    return _from_base(x, y, ancora).at(*ctx.input.client_size())


def e_clique_no_minimapa(base: Ponto) -> bool:
    """`Navigator.IsMinimapClick`: o clique gravado é no minimapa ou no mapa grande."""
    cx, cy = CENTRO_DO_MINIMAPA_NA_BASE
    return (abs(base[0] - cx) <= RAIO_DOS_CLIQUES_NO_MINIMAPA
            and abs(base[1] - cy) <= RAIO_DOS_CLIQUES_NO_MINIMAPA)


def origem_do_clique(no: Ponto, clique: Ponto) -> Ponto:
    """De onde o clique gravado no minimapa leva ao `no`: 1 px por metro, y invertido.

    mysticBeliever: (878, 74) até (1408, 1380) sai de (1449, 1339), o fim da teleFayMdv.
    """
    cx, cy = CENTRO_DO_MINIMAPA_NA_BASE
    return (no[0] - (clique[0] - cx), no[1] + (clique[1] - cy))


class Andador:
    """O andador de rotas de uma conta."""

    def __init__(self, ctx: BotContext, rotas: Mapping[str, Sequence[tuple[int, int, int, int]]],
                 rotas_corridas: Collection[str] = (),
                 pelo_primeiro_no: Collection[str] = ()) -> None:
        """`rotas_corridas`: sem parar nos nós. `pelo_primeiro_no`: em `ir_direto_ao_fim`,
        de mais longe que o 1º nó, o caminho do jogo vai só a ele."""
        self.ctx = ctx
        self.rotas = rotas
        self.rotas_corridas = rotas_corridas
        self.pelo_primeiro_no = pelo_primeiro_no
        # A escolta da corrida ("segura agora?", `bot/corrida_na_rota.escolta`):
        # quem chama põe a cada nó; `tentar_andar` tira no fim da rota.
        self.segurar: Callable[[], bool] | None = None

    # -- leituras e o básico ------------------------------------------------

    def _posicao(self) -> Ponto | None:
        return self.ctx.memory.position()

    def _morto(self) -> bool:
        return self.ctx.memory.hp() == 0

    def distancia(self, ponto: Ponto) -> float | None:
        """`Navigator.Distance`."""
        eu = self._posicao()
        return None if eu is None else distancia(eu, ponto)

    def _perto(self, ponto: Ponto, tolerancia: float) -> bool:
        d = self.distancia(ponto)
        return d is not None and d <= tolerancia

    def conferir(self) -> None:
        """`CaveKit.Tick`: parar, pausar e a morte.

        A morte é a regra do projeto (`morte_confirmada`, zero em duas leituras):
        o zero aparece de passagem na troca de mapa, justo depois de um teleporte.
        """
        self.ctx.wait_if_paused()
        if morte_confirmada(self.ctx.memory.hp):
            raise MorteNaCave()

    def em_stone(self) -> bool:
        """`CaveKit.InStone`: pela zona do jogo (o nome da memória fica preso)."""
        return caminho_do_jogo.em_stone_city(self.ctx)

    def _clicar_no_minimapa(self, dx: int, dy: int) -> None:
        cx, cy = self.ctx.coords.minimap_center
        self.ctx.right_click((cx + dx, cy + dy), repetir=False, andar=False)

    def _passar_o_mouse(self, ponto: Ponto) -> None:
        self.ctx.wait_if_paused()
        self.ctx.input.passar_o_mouse(*ponto)

    def resetar_o_cursor(self) -> None:
        """`Navigator.CursorReset`."""
        x, y = DESCANSO_DO_CURSOR
        self._passar_o_mouse(ponto_na_tela(self.ctx, x, y, Anchor.TOP_RIGHT))
        self.ctx.tick(ESPERA_DO_DESCANSO_DO_CURSOR)

    def parar_aqui(self, espera: float) -> None:
        """`Navigator.StopHere`: clique no centro do minimapa, e ele para onde está."""
        self._clicar_no_minimapa(0, 0)
        self.ctx.tick(espera)
        self.resetar_o_cursor()

    def passo_ate(self, ponto: Ponto, distancia_minima: int, espera: float) -> bool:
        """`Navigator.StepToward`: um clique só, sem esperar chegar."""
        eu, d = self._posicao(), self.distancia(ponto)
        if (d is None or eu is None or round(d) >= ALCANCE_DO_MINIMAPA
                or round(d) <= distancia_minima):
            return False
        self._clicar_no_minimapa(ponto[0] - eu[0], eu[1] - ponto[1])
        self.resetar_o_cursor()
        if espera > 0:
            self.ctx.tick(espera)
        return True

    def preparar_o_minimapa(self) -> None:
        """`StartChecks`: janela restaurada e zoom out, que o login desfaz."""
        ctx = self.ctx
        if ctx.input._janela_confiavel() and restaurar_janela(ctx.hwnd):
            ctx.log.warning("janela do jogo minimizada; restaurando para os cliques do bot.")
            ctx.tick(ESPERA_DA_JANELA_RESTAURADA)
        for _ in range(CLIQUES_DE_ZOOM_OUT):
            ctx.click(ctx.coords.minimap_zoom_out)
            ctx.tick(ESPERA_ENTRE_CLIQUES_DE_ZOOM_OUT)
        zoom_do_minimapa.esquecer_o_reset(ctx)
        ctx.log.info("minimapa: zoom out.")

    # -- os cliques gravados ------------------------------------------------

    def clique_no_minimapa(self, base: Ponto, destino: Ponto, tolerancia: int) -> bool:
        """`Navigator.MinimapClick`: clica o ponto gravado e espera chegar.

        Parado fora do nó é falha na hora: quem chamou recupera com o ajuste.
        """
        ctx = self.ctx
        if self._perto(destino, tolerancia):
            return True
        ctx.right_click(ponto_na_tela(ctx, *base, Anchor.TOP_RIGHT),
                        repetir=False, andar=False)
        ctx.tick(ESPERA_DEPOIS_DO_CLIQUE_NO_MINIMAPA)
        self.resetar_o_cursor()
        fim = time.monotonic() + self._teto_do_clique(destino)
        ultima, leituras_paradas = self._posicao(), 0
        while time.monotonic() < fim:
            if self._perto(destino, tolerancia):
                return True
            if self._morto():
                return False
            ctx.tick(PASSO_DE_ESPERAR_O_NO)
            andando = ctx.memory.em_movimento()
            if andando is not None:
                if not andando:
                    break
                continue
            atual = self._posicao()
            if atual != ultima:
                ultima, leituras_paradas = atual, 0
                continue
            leituras_paradas += 1
            if leituras_paradas >= 3:
                break
        return self._perto(destino, tolerancia)

    def _teto_do_clique(self, destino: Ponto) -> float:
        return TETO_BASE_DO_CLIQUE + (self.distancia(destino) or 0) / METROS_POR_SEGUNDO

    def clique_no_mapa_grande(self, base: Ponto, destino: Ponto, tolerancia: int) -> bool:
        """`Navigator.BigMapClick`: abre o M, clica, fecha e acompanha a caminhada."""
        ctx = self.ctx
        if self._perto(destino, tolerancia):
            return True
        if not mapa_grande.abrir(ctx):
            return False
        andou = self._clicar_no_mapa_aberto(base)
        mapa_grande.fechar(ctx)
        return andou and self._acompanhar(destino, tolerancia)

    def corrida_no_mapa_grande(self, trechos: list[tuple[Ponto, Ponto]],
                               tolerancia: int) -> int:
        """`Navigator.BigMapRun`: vários nós sem fechar o M. Devolve quantos alcançou."""
        ctx = self.ctx
        feitos = 0
        try:
            for base, no in trechos:
                ctx.wait_if_paused()
                recuo = self.distancia(trechos[feitos - 1][1]) if feitos else None
                if recuo is not None and recuo > RECUO_DE_ROLLBACK:
                    return feitos
                if self._perto(no, tolerancia):
                    feitos += 1
                    continue
                if not mapa_grande.abrir(ctx):
                    return feitos
                if not (self._clicar_no_mapa_aberto(base)
                        and self._acompanhar(no, tolerancia)):
                    return feitos
                feitos += 1
            return feitos
        finally:
            mapa_grande.fechar(ctx)

    def _clicar_no_mapa_aberto(self, base: Ponto) -> bool:
        """O cursor no ponto, o clique, e se o personagem começou a andar."""
        ctx = self.ctx
        ponto = ponto_na_tela(ctx, *base, Anchor.CENTER)
        antes = self._posicao()
        self._passar_o_mouse(ponto)
        ctx.tick(ESPERA_DO_MAPA_GRANDE)
        ctx.right_click(ponto, repetir=False, andar=False)
        return self._comecou_a_andar(antes)

    def _comecou_a_andar(self, antes: Ponto | None) -> bool:
        """`Navigator.StartedWalking`."""
        fim = time.monotonic() + TETO_PARA_COMECAR_A_ANDAR
        while time.monotonic() < fim:
            self.ctx.tick(PASSO_PARA_COMECAR_A_ANDAR)
            if self._posicao() != antes:
                return True
        return False

    def _acompanhar(self, destino: Ponto, tolerancia: int) -> bool:
        """`Navigator.Follow`: true ao chegar; false se parar longe do destino."""
        fim = time.monotonic() + self._teto_do_clique(destino)
        ultima, mexeu_em = self._posicao(), time.monotonic()
        while time.monotonic() < fim:
            self.ctx.tick(PASSO_DE_ACOMPANHAR)
            if self._morto():
                return False
            if self._perto(destino, tolerancia):
                return True
            atual = self._posicao()
            if atual != ultima:
                ultima, mexeu_em = atual, time.monotonic()
            elif time.monotonic() - mexeu_em > TETO_PARADO_NO_MAPA_GRANDE:
                return False
        return False

    # -- o ajuste e o nó sem clique gravado ---------------------------------

    def ajustar_ate(self, no: Ponto) -> bool:
        """`Navigator.AdjustTo`: até o nó EXATO, só a 55 m ou menos."""
        ctx = self.ctx
        d = self.distancia(no)
        if d is None or round(d) > ALCANCE_DO_AJUSTE:
            return False
        parado = _CronometroParado(ctx)
        while True:
            ctx.wait_if_paused()
            eu = self._posicao()
            if self._morto() or eu is None:
                return False
            if eu == no:
                return True
            self._clicar_no_minimapa(no[0] - eu[0], eu[1] - no[1])
            self.resetar_o_cursor()
            ultima = self._posicao()
            for _ in range(VEZES_ANDANDO_NO_AJUSTE):
                andando, ultima = self._andando(ultima)
                if not andando:
                    break
                ctx.tick(PASSO_ANDANDO_NO_AJUSTE)
            if parado.segundos() > LIMIAR_PARADO_NO_AJUSTE:
                return False

    def _andando(self, ultima: Ponto | None) -> tuple[bool, Ponto | None]:
        """`Navigator.Walking`: a leitura; sem ela, a posição mudou."""
        andando = self.ctx.memory.em_movimento()
        if andando is not None:
            return andando, ultima
        atual = self._posicao()
        return atual != ultima, atual

    def andar_ate_o_no(self, no: Ponto, tolerancia: int, teto: float) -> bool:
        """`Navigator.WalkToNode`: clique relativo à posição ATUAL até a tolerância."""
        ctx = self.ctx
        fim = time.monotonic() + teto
        while time.monotonic() < fim:
            ctx.wait_if_paused()
            eu, d = self._posicao(), self.distancia(no)
            if self._morto() or eu is None or d is None:
                return False
            if d <= tolerancia:
                return True
            if d >= ALCANCE_DO_MINIMAPA:
                return False
            self._clicar_no_minimapa(no[0] - eu[0], eu[1] - no[1])
            self._esperar_parar(no)
        return False

    def _esperar_parar(self, no: Ponto) -> bool:
        """`Navigator.WaitStopped`: começar a andar (até 1,5 s) e parar por 250 ms."""
        ctx = self.ctx
        agora = time.monotonic()
        limite_de_saida = agora + TETO_PARA_SAIR_DO_LUGAR
        fim = agora + TETO_BASE_DO_CLIQUE + (self.distancia(no) or 0) / METROS_POR_SEGUNDO_NO_NO
        ultima, parado_desde, mexeu = self._posicao(), agora, False
        while time.monotonic() < fim:
            ctx.tick(PASSO_DE_ESPERAR_PARAR)
            if self._morto():
                return mexeu
            atual = self._posicao()
            agora = time.monotonic()
            if atual != ultima:
                mexeu, ultima, parado_desde = True, atual, agora
            elif not mexeu and agora > limite_de_saida:
                return False
            elif mexeu and agora - parado_desde > LIMIAR_PARADO_NA_CHEGADA:
                return True
        return mexeu

    # -- a rota --------------------------------------------------------------

    def fim_da_rota(self, nome: str) -> Ponto:
        """`CaveKit.RouteEnd`: o ponto exato onde se fala com o NPC."""
        x, y, _, _ = self.rotas[nome][-1]
        return (x, y)

    def ir_direto_ao_fim(self, nome: str) -> None:
        """Ao fim da rota pelo caminho do jogo; o ajuste fecha o ponto exato.

        A rota gravada só vale saindo da origem dela, e a do Courage Merchant sai do
        lado do Rich Man: o personagem ia ao Rich sem precisar (usuário, 22/11/2026).
        Sem caminho do jogo ou sem ajuste, a rota gravada é a reserva.
        """
        fim = self.fim_da_rota(nome)
        primeiro, d = self.rotas[nome][0][:2], self.distancia(fim)
        longe = nome in self.pelo_primeiro_no and (d is None or d > distancia(primeiro, fim))
        alvo = primeiro if longe else fim
        desfecho = caminho_do_jogo.andar(self.ctx, alvo, teto=TETO_PELO_CAMINHO_DO_JOGO,
                                         perto=TOLERANCIA_DA_ROTA)
        self.ctx.log.info("rota %s pelo caminho do jogo: %s, parei em %s.",
                          nome, desfecho, self._posicao())
        if desfecho is None or not self.ajustar_ate(fim):
            self.andar(nome)

    def andar(self, nome: str) -> None:
        """`CaveKit.Walk`: rota travada é exceção de cave."""
        if not self.tentar_andar(nome):
            raise ErroDeCave(f"travei na rota {nome}.")

    def tentar_andar(self, nome: str,
                     antes_do_no: Callable[[int], None] | None = None) -> bool:
        """`CaveKit.TryWalk`: tolerância 5 e o último nó exato.

        `antes_do_no(i)`: chamado antes de ir a cada nó, depois dos 50 ms (o
        membro esperando a líder abrir distância).
        """
        rota = self.rotas[nome]
        nos = [(x, y) for x, y, _, _ in rota]
        cliques = [(cx, cy) for _, _, cx, cy in rota]
        try:
            if nome in self.rotas_corridas:   # sem parar nos nós (usuário, 10/12/2026)
                return corrida_na_rota.correr(self, nome, nos, antes_do_no)
            return self._andar_a_rota(nome, nos, cliques, antes_do_no)
        finally:
            self.segurar = None   # a escolta vale só nesta rota

    def _inicio_da_rota(self, nos: list[Ponto], cliques: list[Ponto]) -> int:
        """Do nó mais perto; no meio da rota, ajusta até ele e segue do seguinte.

        No 1º nó também, quando o personagem NÃO está na origem do clique gravado
        (Bob, 21/11/2026: a largada em MDV começou em cima do nó 1 da rota
        mysticBeliever, e o clique gravado da chegada da Fay o levou 59 m para longe).
        Mais perto do ÚLTIMO nó: só o ajuste até ele, e a rota acabou (conta01,
        22/11/2026: em cima do fim da mysticBeliever, o clique gravado do último nó
        a levou 14 m para longe).
        """
        eu = self._posicao()
        if eu is None:
            return 0
        inicio = min(range(len(nos)), key=lambda i: distancia(eu, nos[i]))
        fora_da_origem = (inicio == 0 and e_clique_no_minimapa(cliques[0])
                          and distancia(eu, origem_do_clique(nos[0], cliques[0]))
                          > TOLERANCIA_DA_ROTA)
        if (inicio == len(nos) - 1 and (inicio > 0 or fora_da_origem)
                and self.ajustar_ate(nos[inicio])):
            return len(nos)
        if ((inicio > 0 or fora_da_origem) and inicio < len(cliques) - 1
                and e_clique_no_minimapa(cliques[inicio + 1])
                and self.ajustar_ate(nos[inicio])):
            inicio += 1
        return inicio

    def _andar_a_rota(self, nome: str, nos: list[Ponto], cliques: list[Ponto],
                      antes_do_no: Callable[[int], None] | None) -> bool:
        """`RouteWalker.Walk`. A rota gravada tem sempre um clique gravado por nó."""
        ctx = self.ctx
        # Os cliques gravados valem no zoom out máximo; o `padronizar` do Navigator
        # (fay_de_stone) volta ao meio e cada clique andava só 62% (28/11/2026).
        if zoom_do_minimapa.no_padrao(ctx) and any(map(e_clique_no_minimapa, cliques)):
            self.preparar_o_minimapa()
        inicio = self._inicio_da_rota(nos, cliques)
        falhas: dict[int, int] = {}
        i, marco = inicio, time.monotonic()
        while i < len(nos):
            if i > inicio:   # a mesma linha da BC (`navegacao`), para acompanhar
                ctx.log.debug("waypoint %s/%s alcançado em %.1fs%s | posição %s", i, len(nos),
                              time.monotonic() - marco, "", self._posicao())
                marco = time.monotonic()
                ctx.tick(ESPERA_ENTRE_OS_NOS)
            ctx.wait_if_paused()
            if antes_do_no is not None:
                antes_do_no(i)
            if e_clique_no_minimapa(cliques[i]):
                proximo = self._no_do_minimapa(nome, nos, cliques, i, falhas)
                if proximo is None:
                    return False
                i = proximo
                continue
            i, terminou = self._trecho_do_mapa_grande(nos, cliques, i)
            if terminou:
                continue
            if not self._no_do_mapa_grande(nos[i], cliques[i], i == len(nos) - 1):
                self._guardar_a_foto(nome, i + 1)
                self._registrar_o_erro(nome, i, nos)
                ctx.log.warning("rota %s: travei tentando chegar no nó %s/%s (%s, %s).",
                                nome, i + 1, len(nos), *nos[i])
                return False
            i += 1
        ctx.tick(ESPERA_NO_FIM_DA_ROTA)
        return True

    def _no_do_minimapa(self, nome: str, nos: list[Ponto], cliques: list[Ponto],
                        i: int, falhas: dict[int, int]) -> int | None:
        """Um nó com clique gravado. Devolve o próximo nó, ou `None` se desistiu."""
        ctx = self.ctx
        antes = self._posicao()
        chegou = self.clique_no_minimapa(cliques[i], nos[i], 0)
        repeticao = 1
        while (not chegou and i == 0 and repeticao <= REPETICOES_DO_PRIMEIRO_CLIQUE
               and self._ficou(antes)):
            ctx.log.info("rota %s: o 1º clique não andou; clicando de novo (%s/%s).",
                         nome, repeticao, REPETICOES_DO_PRIMEIRO_CLIQUE)
            ctx.tick(ESPERA_ENTRE_PRIMEIROS_CLIQUES)
            chegou = self.clique_no_minimapa(cliques[i], nos[i], 0)
            repeticao += 1
        # Parou a 1 m do nó 1 e o ajuste segurava 3-4 s (toHollow, 28/11/2026): fora
        # do último nó, a tolerância da rota basta.
        if chegou or (i < len(nos) - 1 and self._perto(nos[i], TOLERANCIA_DA_ROTA)):
            return i + 1
        self._guardar_a_foto(nome, i + 1)
        self._registrar_o_erro(nome, i, nos)
        falhas[i] = falhas.get(i, 0) + 1
        if falhas[i] >= FALHAS_POR_NO:
            ctx.log.warning("rota %s: travei no caminho (nó %s/%s (%s, %s) errou "
                            "%s vezes).", nome, i + 1, len(nos), *nos[i], FALHAS_POR_NO)
            return None
        mapa_grande.fechar(ctx)
        voltou = self._recuperar(nos, cliques, i)
        if voltou is None:
            ctx.log.warning("rota %s: travei no caminho (nó %s/%s (%s, %s)).",
                            nome, i + 1, len(nos), *nos[i])
            return None
        if voltou < i:
            ctx.log.info("rota %s: voltei ao nó %s e sigo dali.", nome, voltou + 1)
        return voltou + 1

    def _ficou(self, antes: Ponto | None) -> bool:
        """`RouteWalker.Stayed`: continua a até 2 m de onde estava antes do clique."""
        eu = self._posicao()
        return (antes is not None and eu is not None
                and distancia(antes, eu) <= RAIO_DO_PARADO)

    def _recuperar(self, nos: list[Ponto], cliques: list[Ponto], de: int) -> int | None:
        """`RouteWalker.Recover`: do nó que falhou para trás, duas tentativas por nó."""
        ctx = self.ctx
        for j in range(de, -1, -1):
            for _ in range(TENTATIVAS_POR_NO_NA_RECUPERACAO):
                ctx.wait_if_paused()
                if self._morto():
                    return None
                if self.ajustar_ate(nos[j]):
                    return j
                d = self.distancia(nos[j])
                if (not e_clique_no_minimapa(cliques[j]) and d is not None
                        and d >= DISTANCIA_PARA_RECUPERAR_PELO_MAPA
                        and self.clique_no_mapa_grande(cliques[j], nos[j], 0)):
                    return j
                ctx.tick(ESPERA_ENTRE_RECUPERACOES)
        return None

    def _trecho_do_mapa_grande(self, nos: list[Ponto], cliques: list[Ponto],
                               i: int) -> tuple[int, bool]:
        """Nós seguidos pelo mapa grande, sem o último da rota.

        Devolve (nó, se o trecho inteiro foi feito). Parou no meio: o nó que
        falhou segue pelo caminho de um nó só, a partir de onde ele está.
        """
        ultimo = len(nos) - 1
        if i >= ultimo:
            return i, False
        j = i
        while j < ultimo and not e_clique_no_minimapa(cliques[j]):
            j += 1
        trechos = [(cliques[k], nos[k]) for k in range(i, j)]
        alcancados = self.corrida_no_mapa_grande(trechos, TOLERANCIA_DA_ROTA)
        if alcancados == len(trechos):
            return j, True
        return i + alcancados, False

    def _no_do_mapa_grande(self, no: Ponto, clique: Ponto, ultimo: bool) -> bool:
        """`RouteWalker.Step`: o último nó é exato, com o ajuste fino."""
        tolerancia = TOLERANCIA_DE_APROXIMACAO_FINAL if ultimo else TOLERANCIA_DA_ROTA
        do_mapa = max(tolerancia, TOLERANCIA_DO_MAPA_NO_ULTIMO_NO) if ultimo else tolerancia
        perto = (self.clique_no_mapa_grande(clique, no, do_mapa)
                 or self.andar_ate_o_no(no, tolerancia, TETO_PARA_CHEGAR_NO_NO))
        if not ultimo:
            return perto
        if self.ajustar_ate(no):
            return True
        return perto and self._perto(no, FOLGA_DO_ULTIMO_NO)

    def _registrar_o_erro(self, nome: str, i: int, nos: list[Ponto]) -> None:
        """`RouteWalker.LogMiss`: onde parou e a que distância do nó."""
        eu = self._posicao()
        onde = (f"parou em ({eu[0]}, {eu[1]}), a {distancia(eu, nos[i]):.0f} m"
                if eu is not None else "posição desconhecida")
        self.ctx.log.info("rota %s: não chegou no nó %s/%s (%s, %s); %s.",
                          nome, i + 1, len(nos), *nos[i], onde)

    def _guardar_a_foto(self, nome: str, no: int) -> None:
        """`RouteWalker.SaveFailShot`: a tela no nó que falhou, para diagnóstico."""
        ctx = self.ctx
        quadro = capture_window(ctx.hwnd)
        if quadro is None:
            return
        arquivo = Path("logs") / f"rota_{ctx.account_login}_{nome}_{no}.png"
        try:
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(arquivo), quadro)
        except (OSError, cv2.error) as exc:
            ctx.log.debug("rota %s: não gravei a foto do nó %s: %s", nome, no, exc)


class _CronometroParado:
    """`Navigator.StillTimer`: segundos inteiros parado desde a criação."""

    def __init__(self, ctx: BotContext) -> None:
        self.ctx = ctx
        self.desde = time.monotonic()
        self.ultima = ctx.memory.position()

    def segundos(self) -> int:
        atual = self.ctx.memory.position()
        andando = self.ctx.memory.em_movimento() is True or atual != self.ultima
        self.ultima = atual
        if andando:
            self.desde = time.monotonic()
        return math.trunc(time.monotonic() - self.desde)
