"""O vendedor da Bewitcher Cave: o Rich Man, em Stone City.

A JANELA DE VENDA mora em `bot/vendedor.py` e serve os dois ecossistemas -- ela é
a mesma no jogo inteiro. Aqui fica o que é DESTA rota:

    como VOLTAR para a cidade    pedra de retorno ou token de guilda
    quem é o vendedor            o Rich Man, achado pelo painel de arredores
    o que comprar                os suprimentos que a run da BC consome
    quando ir                    a cada N runs (`runs_before_selling`)

A HH não precisa de nada disso: o `Roaming Apothecary` fica do lado de fora da
cave, a poucos passos da porta.

**A CLASSE CONTINUA SE CHAMANDO `VendorService`** para quem importa daqui: a
rotina da BC e os testes já falam essa língua.
"""
from __future__ import annotations

import math
import time

import cv2

from ...core import diario
from ...core.coords import ANCHOR_THRESHOLD
from ...core.lugares import ALCANCE_DO_RICH_MAN, POSICAO_DO_RICH_MAN
from ...core.vision import capture_window, find_template, frame_is_blank
from .. import caminho_do_jogo, compra_pela_memoria, dialogo_pela_memoria
from ..context import Disconnected
from ..quests_do_dia import hoje
from ..retorno_a_cidade import NOME_DA_PEDRA_DE_RETORNO
from ..soul_bell import PONTO_DO_COURAGE_HERALD
from ..venda_pela_memoria import VendaPelaMemoria, pode_vender_pela_memoria
from ..vendedor import (
    CICLOS_DE_VENDA,
    LIMIAR_DO_VENDEDOR,
    RAIO_DA_BUSCA_DO_VENDEDOR,
    SEGUNDOS_POR_TENTATIVA_NO_VENDEDOR,
    TEMPLATE_VENDEDOR,
    TENTATIVAS_DE_ENCOSTAR_NO_VENDEDOR,
    TOLERANCIA_DA_CAMINHADA_ATE_O_VENDEDOR,
    JanelaDeVenda,
)

# A ida ao Rich pelo caminho do jogo (`bot/caminho_do_jogo.py`). PERTO O
# BASTANTE = o que o Surroundings já entrega: ele chega a ~8,6 u do ponto
# ("Chegou em (165, -499), esperado (158, -494)", 12 de 12 idas da conta01 em
# 16/11/2026) e o ajuste fino abaixo fecha o resto. TETO: montado o trajeto
# leva ~10 s; a pé, 37,6 s (Igni003, medido); folga para o pior.
PERTO_O_BASTANTE = 10.0
TETO_PELO_CAMINHO_DO_JOGO = 45.0

# A COMPRA DA PEDRA DE RETORNO, pela tela (13/10/2026 -- o jogador move as
# janelas). Recortes do print de 07/10/2026: o link "Purchase Item" casa 1,0 no
# Rich e no máximo 0,44 nos diálogos sem ele; o ícone da pedra 1,0 na janela Buy
# e no máximo 0,58 nos outros prints.
LINK_DE_COMPRAR = "link_purchase_item.png"
ICONE_DA_PEDRA_DE_RETORNO = "return_charm.png"
# A grade de itens da janela Buy a partir do título "Buy": (à esquerda, abaixo,
# largura, altura). Medida no mesmo print, com folga de meia célula.
GRADE_DA_COMPRA = (115, 45, 230, 155)

# A REDE DE TENTATIVAS (pedido do usuário, 17/10/2026): ciclo de venda que
# falha não repete igual -- no log de um amigo, 10 ciclos idênticos e o mesmo
# erro. Ciclos pares esquecem o ponto aprendido da espiral do Rich; ímpares a
# partir do 3º afastam o personagem do ponto antes de voltar pelo painel de
# arredores, para a chegada vir de outro lado. ponytail: o afastamento NÃO foi
# medido -- só precisa tirar o personagem do ponto de verdade (o painel já
# pousou até 7 unidades fora); se o log mostrar que nunca ajuda, sai.
AFASTAMENTO_DO_VENDEDOR = 5

# A QUEST DIÁRIA DA BC (usuário, 12/12/2026; `docs/REGRAS-DO-JOGO.md`): a 2601, no
# Courage Herald, é matar o Blaze Skull Marshal, 1 vez por dia, e dá 10 Courage
# Badge (5 runs de BC). Sem interruptor, por decisão do usuário: rodando BC, a conta
# faz. Quem decide é a lista de quests do jogo.
QUEST_DA_BC = 2601
NPC_DA_QUEST_DA_BC = "Courage Herald"
# A conta01 pegou a quest de (229, -504), a 6,3 u do NPC (escuta, 12/12/2026).
PERTO_DO_COURAGE_HERALD = 6.0


class VendorBC(VendaPelaMemoria, JanelaDeVenda):
    """A janela de venda de `bot/vendedor.py` mais o Rich Man."""

    NOME_DO_VENDEDOR = "Rich Man"
    # Ver o interruptor em `JanelaDeVenda` (17/10/2026).
    VARRER_O_VENDEDOR = True

    def __init__(self, ctx, navigator=None) -> None:
        """O navegador nasce com o MAPA DA BEWITCHER CAVE quando não vem pronto.

        Sem isto, quem constrói sem passar o navegador (a ferramenta "Testar
        Venda", por exemplo) recebia um navegador SEM MAPA -- e a tolerância dos
        waypoints problemáticos da cave sumia em silêncio.

        Não é o chamador que tem de lembrar: é o ecossistema que sabe o mapa
        dele. Mesmo princípio de um ecossistema funcionar sozinho.
        """
        from ..navegacao import Navigator
        from . import mapa_bc

        super().__init__(ctx, navigator or Navigator(ctx, mapa_bc))

    def _ui_do_jogo(self):
        """A UI da BC, e não a genérica: a venda inicial acontece em Stone City,
        de onde a rotina também pode precisar viajar para a cave."""
        from .ui_service import UIService

        return UIService(self.ctx, self.nav)

    # O RETORNO À CIDADE (Guild Token, depois pedra) subiu em 21/10/2026 para
    # `bot/retorno_a_cidade.py`, via `JanelaDeVenda.voltar_para_a_cidade`: a HH
    # também precisa dele na largada fora da rota.

    # ==================================================================
    # Deslocamento até o NPC
    # ==================================================================

    def travel_to_vendor(self) -> bool:
        """Vai até o NPC vendedor. Pela memória basta o alcance da venda (21/11/2026);
        o ponto EXATO abaixo vale para os cliques (`_encostar_no_vendedor`).

        Confirmar a posição por memória antes de interagir é essencial: clicar no
        NPC sem estar no lugar certo abre outra janela (ou nada), e a partir daí
        toda a sequência de cliques cai no vazio. Pior: um clique que cai no chão
        faz o personagem ANDAR, afastando-o ainda mais.

        DUAS ETAPAS, e a segunda é nova. O painel de arredores caminha até perto
        (ele aceita folga por construção), e depois o último passo é dado com a
        precisão exata -- mesmo desenho do patamar do Altar Stone, e pelo mesmo
        motivo: as coordenadas de tela do NPC foram medidas COM o personagem no
        ponto, e alguns passos de distância giram o NPC na tela.
        """
        from . import mapa_bc

        ctx = self.ctx

        # =============================================================
        # PORTÃO DE LOCAL: o Rich só existe em Stone City
        # =============================================================
        #
        # Sem isto, fora da cidade o painel de arredores é aberto, o filtro por
        # "Rich" não acha nada, e o personagem fica ANDANDO EM LAÇO -- o sintoma
        # relatado em 18/08/2026. E o laço era pago 10 vezes, uma por ciclo de
        # venda.
        #
        # O portão fica AQUI e não no `run_maintenance` para os TRÊS chamadores
        # ganharem a proteção: a manutenção, o "vender ao iniciar em Stone City"
        # e o botão TEMPORÁRIO "Testar Venda" -- que hoje também entraria no laço
        # se fosse rodado fora da cidade.
        #
        # A divisão de responsabilidade que isso cria: `voltar_para_a_cidade`
        # cuida de CHEGAR, e esta função de NÃO TENTAR de onde não dá.
        pos = ctx.memory.position()
        nome = caminho_do_jogo.nome_do_lugar(ctx)
        if not mapa_bc.esta_em_stone_city(pos, nome):
            ctx.log.warning(
                "Não estou em Stone City (posição %s, nome %r); o Rich não "
                "existe aqui e procurá-lo pelo painel de arredores só faria o "
                "personagem andar em laço. Recusando a ida ao vendedor.",
                pos, nome)
            return False
        st = ctx.settings.vendor
        alvo = mapa_bc.POSICAO_DO_VENDEDOR

        ctx.log.info("Indo ao vendedor em %s", alvo)
        # PRIMEIRO PELO CAMINHO DO JOGO (16/11/2026): sem abrir o Surroundings
        # nem digitar. Montado antes, como o Surroundings faz. Não chegou perto
        # o bastante (ou nem saiu): o Surroundings de sempre é a reserva.
        self.nav.garantir_montaria_para_andar("caminhar até o vendedor")
        comeco = time.monotonic()
        # Pela memória o destino é o ALCANCE do Rich: o andar para ali (21/11/2026).
        pela_memoria = pode_vender_pela_memoria(self)
        destino, raio = ((POSICAO_DO_RICH_MAN, ALCANCE_DO_RICH_MAN) if pela_memoria
                         else (alvo, TOLERANCIA_DA_CAMINHADA_ATE_O_VENDEDOR))
        desfecho = caminho_do_jogo.andar(ctx, destino, teto=TETO_PELO_CAMINHO_DO_JOGO,
                                         perto=raio)
        pos = ctx.memory.position()
        perto = pos is not None and (math.dist(pos, destino) <= raio if pela_memoria
                                     else math.dist(pos, alvo) <= PERTO_O_BASTANTE)
        ctx.log.info("Vendedor pelo caminho do jogo: %s em %.1fs, a %s u de %s%s",
                     desfecho, time.monotonic() - comeco,
                     "?" if pos is None else f"{math.dist(pos, alvo):.1f}", alvo,
                     "" if perto else " -- vou pelo Surroundings")
        if not perto:
            self.nav.travel_via_surroundings(
                st.vendor_search_text, expected=alvo,
                tolerance=TOLERANCIA_DA_CAMINHADA_ATE_O_VENDEDOR)

        # PELA MEMÓRIA NÃO HÁ AJUSTE FINO (21/11/2026): a janela abre por
        # comando, e o jogo só exige `ALCANCE_DO_RICH_MAN` (core/lugares, medido).
        # Parou dentro, vende dali; a reserva por clique encosta sozinha
        # (`_antes_dos_cliques`).
        pos = ctx.memory.position()
        if (pode_vender_pela_memoria(self) and pos is not None
                and math.dist(pos, POSICAO_DO_RICH_MAN) <= ALCANCE_DO_RICH_MAN):
            ctx.log.info("Vendedor: parei em %s, a %.1f u do Rich -- vendo daqui, "
                         "sem ajuste fino", pos, math.dist(pos, POSICAO_DO_RICH_MAN))
            return True
        return self._encostar_no_vendedor()

    def _antes_dos_cliques(self) -> bool:
        """A reserva por clique precisa do ponto exato: encosta antes."""
        return self._encostar_no_vendedor()

    def _encostar_no_vendedor(self) -> bool:
        """Último passo, apertado. Já estando no ponto, o `goto` devolve na hora."""
        from . import mapa_bc

        ctx = self.ctx
        alvo = mapa_bc.POSICAO_DO_VENDEDOR
        precisao = mapa_bc.PRECISAO_NO_PONTO_DO_VENDEDOR
        for _ in range(TENTATIVAS_DE_ENCOSTAR_NO_VENDEDOR):
            ctx.raise_if_stopped()
            if self._no_ponto_do_vendedor():
                return True
            self.nav.goto(alvo, tolerance=precisao,
                          max_seconds=SEGUNDOS_POR_TENTATIVA_NO_VENDEDOR,
                          usar_mapa=False)

        ctx.log.warning(
            "Não consegui parar exatamente em %s (estou em %s). NÃO vou clicar "
            "no NPC de fora do ponto: o clique cairia no chão e o personagem "
            "andaria, piorando a tentativa seguinte.",
            alvo, ctx.memory.position())
        return False

    def _no_ponto_do_vendedor(self) -> bool:
        """A LEITURA de posição diz que está no ponto exato do vendedor?

        Um número só para andar e para conferir (`mapa_bc`). Dois números
        escolhidos à parte foi o que travou a run no incidente da tolerância 3:
        um lado dizia "cheguei" e o outro "longe demais", sobre o mesmo instante.
        """
        from . import mapa_bc

        atual = self.ctx.memory.position()
        if atual is None:
            # Sem leitura não há o que conferir, e recusar aqui travaria a venda
            # num laço sem saída. Segue e deixa o diálogo decidir.
            return True
        return (mapa_bc.distancia(atual, mapa_bc.POSICAO_DO_VENDEDOR)
                <= mapa_bc.PRECISAO_NO_PONTO_DO_VENDEDOR)

    def _onde_clicar_no_vendedor(self) -> tuple[int, int]:
        """Onde está o Rich na tela. Cai na coordenada fixa se não achar.

        POR QUE PROCURAR EM VEZ DE DECORAR: ver `TEMPLATE_VENDEDOR` no topo. O
        resumo é que cinco unidades de mundo moveram o NPC quase 300 px na tela,
        e a tolerância de parada permite uma fração disso -- suficiente para o
        clique direito errar o Rich e cair na cena 3D.

        NUNCA DEVOLVE `None`: sem template, sem captura ou sem casamento, devolve
        a coordenada de sempre. O caminho novo só pode melhorar a mira; se ele
        não responder, o comportamento é exatamente o de antes.
        """
        ctx = self.ctx
        reserva = ctx.coords.vendor_npc

        template = ctx.templates.load(TEMPLATE_VENDEDOR)
        if template is None:
            ctx.log.debug("Template %s não encontrado; clico na coordenada fixa",
                          TEMPLATE_VENDEDOR)
            return reserva

        quadro = capture_window(ctx.hwnd)
        if quadro is None or frame_is_blank(quadro):
            return reserva

        altura, largura = quadro.shape[:2]
        # O Rich é cena 3D: sprite e raio crescem com a altura da tela.
        escala = ctx.coords.escala_do_mundo
        if escala != 1.0:
            template = cv2.resize(template, None, fx=escala, fy=escala,
                                  interpolation=cv2.INTER_LINEAR)
        raio = round(RAIO_DA_BUSCA_DO_VENDEDOR * escala)
        x0 = max(0, reserva[0] - raio)
        y0 = max(0, reserva[1] - raio)
        regiao = (x0, y0,
                  min(largura - x0, raio * 2), min(altura - y0, raio * 2))

        achado = find_template(quadro, template,
                               threshold=LIMIAR_DO_VENDEDOR, region=regiao)
        if achado is None:
            ctx.log.info("Não achei o Rich na tela; clico na coordenada fixa %s",
                         reserva)
            return reserva

        ctx.log.info("Rich achado em %s (a coordenada fixa é %s, %s px de "
                     "diferença)", achado, reserva,
                     round(((achado[0] - reserva[0]) ** 2
                            + (achado[1] - reserva[1]) ** 2) ** 0.5))
        return achado

    # ==================================================================
    # Venda
    # ==================================================================

    def buy_supplies(self) -> bool:
        """Compra a Pedra de Retorno gasta, no mesmo NPC da venda.

        Compra SÓ o que foi gasto: usou uma, compra uma. Sem pedra gasta não há
        nada a comprar, e abrir a aba de compra por nada custaria cliques.

        POÇÃO DE HP NÃO É COMPRADA PELO BOT, de propósito. Poções têm níveis, e
        cada cidade vende só até um certo nível -- comprar automaticamente traria
        a poção fraca da cidade onde o bot estiver, que cura menos. Quem joga
        abastece com a poção do nível que quiser, e a proteção dos slots iniciais
        na venda existe justamente para que essas poções não sejam vendidas por
        engano.

        Poção de mana também não: o pet gera regeneração suficiente.
        """
        ctx = self.ctx
        cfg = ctx.settings.vendor
        if not cfg.buy_return_charm:
            return True
        if self._pedras_gastas <= 0:
            ctx.log.debug("Nenhuma pedra de retorno gasta; nada a comprar")
            return True

        quantidade = self._pedras_gastas
        ctx.log.info("Comprando %s pedra(s) de retorno (uma por uso)", quantidade)
        if not self._encostar_no_vendedor():
            return False
        # Pela memória primeiro (loja por comando, conferida pelo dinheiro).
        feito = compra_pela_memoria.comprar(
            ctx, self.NOME_DO_VENDEDOR, NOME_DA_PEDRA_DE_RETORNO,
            quantidade)
        if feito is not None:
            if feito:
                self._pedras_gastas = 0
            return feito
        # A reserva por clique precisa do ponto exato e do diálogo aberto.
        if not self._open_npc():
            return False

        # O JOGADOR MOVE AS JANELAS (13/10/2026): link, pedra e botões saem da
        # janela achada na tela; os pontos fixos só valem sem captura.
        ui = self._ui_do_jogo()
        aba = ui._link_do_dialogo(LINK_DE_COMPRAR, "rich_purchase_link",
                                  ctx.coords.vendor_purchase_tab)
        if aba is None:
            ctx.log.warning("Não achei o \"Purchase Item\" no diálogo do Rich; a "
                            "compra fica para a próxima venda")
            ui.fechar_dialogo()
            return False
        ctx.click(aba)
        ctx.tick(0.4)
        pontos = self._pontos_da_compra(ui)
        if pontos is None:
            ctx.log.warning("Janela Buy ou Pedra de Retorno não achadas na tela; "
                            "não clico na grade -- a compra fica para a próxima")
            ui.fechar_dialogo()
            return False
        pedra, botao_comprar, botao_cancelar = pontos
        ctx.click(pedra)
        ctx.tick(0.25)
        for _ in range(quantidade * max(1, cfg.buy_quantity_clicks)):
            ctx.raise_if_stopped()
            ctx.click(botao_comprar)
            ctx.tick(0.3)
            self._dismiss_confirm()

        self._pedras_gastas = 0
        ctx.click(botao_cancelar)
        ctx.tick(0.35)
        ui.fechar_dialogo()
        return True

    def _pontos_da_compra(self, ui) -> tuple | None:
        """(pedra, Buy, Cancel) na janela Buy da tela; None se não achou.

        A pedra é procurada pelo ÍCONE, e só na GRADE da janela Buy -- uma pedra
        na bolsa aberta do jogador também casaria. Sem captura (cliente
        minimizado): os pontos fixos medidos na disposição do usuário.
        """
        ctx = self.ctx
        quadro = capture_window(ctx.hwnd)
        if quadro is None:
            c = ctx.coords
            return c.vendor_buy_slot, c.vendor_buy_button, c.npc_leave
        janela = ui._pontos("buy", quadro=quadro)
        icone = ctx.templates.load(ICONE_DA_PEDRA_DE_RETORNO)
        if not janela or icone is None:
            return None
        tx, ty = janela["titulo"]
        grade = (max(0, tx - GRADE_DA_COMPRA[0]), ty + GRADE_DA_COMPRA[1],
                 GRADE_DA_COMPRA[2], GRADE_DA_COMPRA[3])
        pedra = find_template(quadro, icone, threshold=ANCHOR_THRESHOLD,
                              region=grade)
        if pedra is None:
            # A janela Buy ESTÁ aberta: fecha pelo Cancel dela, senão os
            # cliques seguintes da rotina caem nela.
            ctx.click(janela["cancel_button"])
            return None
        return pedra, janela["buy_button"], janela["cancel_button"]

    # ==================================================================
    # Ciclo completo
    # ==================================================================

    def _desligar_o_bc_farm(self) -> None:
        """Desmarca o BC farm desta conta e salva: ela fica online, sem farmar."""
        ctx = self.ctx
        ctx.account.bc_farm = False
        try:
            ctx.config.save()
        except Exception as exc:
            ctx.log.warning("Não consegui salvar a configuração: %s", exc)

    def _variar_a_tentativa(self, ciclo: int) -> None:
        """O que este ciclo faz DIFERENTE do anterior. Ver `AFASTAMENTO_DO_VENDEDOR`."""
        from .. import espiral_de_dialogo
        from . import mapa_bc

        ctx = self.ctx
        if ciclo % 2 == 0:
            esqueceu = espiral_de_dialogo.esquecer_o_ponto(
                ctx.hwnd, self.NOME_DO_VENDEDOR)
            ctx.log.info("Ciclo %s: %s; a espiral do %s recomeça da mira", ciclo,
                         "esqueci o ponto aprendido" if esqueceu
                         else "sem ponto aprendido", self.NOME_DO_VENDEDOR)
        elif ciclo >= 3:
            x, y = mapa_bc.POSICAO_DO_VENDEDOR
            longe = (x + AFASTAMENTO_DO_VENDEDOR, y)
            ctx.log.info("Ciclo %s: afasto até %s e volto ao vendedor por outro "
                         "caminho", ciclo, longe)
            self.nav.goto(longe, tolerance=TOLERANCIA_DA_CAMINHADA_ATE_O_VENDEDOR,
                          max_seconds=SEGUNDOS_POR_TENTATIVA_NO_VENDEDOR,
                          usar_mapa=False)

    def run_maintenance(self) -> bool:
        """Ida completa à cidade: teleportar, viajar, vender, comprar."""
        ctx = self.ctx
        state = ctx.snapshot()
        if not state.alive:
            raise Disconnected("memória ilegível antes da manutenção")

        # Sem tecla de retorno configurada (nem Guild Token, nem pedra) não há
        # como voltar da cave para a cidade -- e sem voltar, não há venda. Em
        # vez de insistir, para a conta: desliga o BC farm dela (a interface
        # desmarca o checkbox) e encerra a execução.
        from ..retorno_a_cidade import tem_como_voltar

        if not tem_como_voltar(ctx):
            self._desligar_o_bc_farm()
            ctx.log.warning(
                "Venda cancelada: Guild Token e Pedra de Retorno sem tecla "
                "configurada. Não dá para voltar à cidade. Desligando o BC "
                "farm desta conta."
            )
            return False

        gold_before = ctx.memory.gold()
        itens_antes = state.bag_count

        # Teleporte para a cidade. Se não der, ainda vale tentar chegar pelo
        # painel de arredores -- o vendedor tem nome e o painel caminha até ele.
        # O RETORNO PASSA A SER CONFERIDO. Antes era `self.voltar_para_a_cidade()`
        # sem `if`: qualquer salto de posição contava como chegada, e fora de
        # Stone City os 10 ciclos abaixo viravam 10 voltas de laço.
        if not self.voltar_para_a_cidade():
            ctx.log.error(
                "Não cheguei em Stone City; não há como vender daqui. Quem "
                "chamou decide se roda mais uma run de BC e tenta de novo.")
            return False

        if not self.vender_em_ciclos(itens_antes):
            return False

        self.buy_supplies()

        gold_after = ctx.memory.gold()
        if gold_before is not None and gold_after is not None:
            delta = gold_after - gold_before
            ctx.log.info("Saldo após manutenção: %s (variação %+d)",
                         gold_after, delta)
        ctx.log.info("Bolsa: %s -> %s item(ns)", itens_antes, ctx.memory.bag_count())
        return True

    def quest_do_dia(self) -> None:
        """Em Stone City, antes do Rich: entrega a quest da BC pronta e pega a do dia.

        Com a quest na lista e o chefe ainda não morto, não faz nada. Sem a quest,
        tenta pegar UMA vez por dia do jogo (marca gravada na config), porque não há leitura de "posso pegar":
        `uiTaskGetCanAcceptTaskInfo` não lista a 2601 nem na conta02, e
        `uiTaskGetTaskInfo(2601)` volta `nil` nela (12/12/2026). Se a janela da
        quest não abre, o `quest()` não aperta nada. Nunca impede a venda.
        """
        ctx = self.ctx
        tem = dialogo_pela_memoria.tem_a_quest(ctx, QUEST_DA_BC)
        if tem is None:
            return
        entregar = tem and dialogo_pela_memoria.pode_entregar(ctx, QUEST_DA_BC) is True
        pegar = not tem and ctx.settings.bc.quest_tentada_em != hoje()
        if not (entregar or pegar):
            return
        ctx.log.info("Quest da BC: %s no %s antes de vender.",
                     "entrego a quest pronta" if entregar else "tento pegar a quest do dia",
                     NPC_DA_QUEST_DA_BC)
        self.nav.garantir_montaria_para_andar("caminhar até o Courage Herald")
        caminho_do_jogo.andar(ctx, PONTO_DO_COURAGE_HERALD, teto=TETO_PELO_CAMINHO_DO_JOGO,
                              perto=PERTO_DO_COURAGE_HERALD)
        if entregar and not dialogo_pela_memoria.quest(
                self, NPC_DA_QUEST_DA_BC, QUEST_DA_BC, True, "Quest da BC"):
            return
        # Entregou a de hoje: não há outra para pegar. Só a de ontem libera a de hoje.
        if ctx.settings.bc.quest_tentada_em == hoje():
            return
        ctx.settings.bc.quest_tentada_em = hoje()
        try:
            ctx.config.save()
        except Exception as exc:
            ctx.log.warning("Quest da BC: não consegui gravar a marca do dia: %s", exc)
        dialogo_pela_memoria.quest(self, NPC_DA_QUEST_DA_BC, QUEST_DA_BC, False, "Quest da BC")

    def vender_em_ciclos(self, itens_antes: int | None) -> bool:
        """Já em Stone City: caminhar até o Rich e vender, insistindo em ciclos.

        DEPENDÊNCIA CRUZADA (24/10/2026, pedido do usuário): é a MESMA venda nas
        duas pontas -- `run_maintenance` (depois do retorno à cidade) e
        `routine._vender_ao_iniciar_se_estiver_na_cidade` (o bot começou na
        cidade). Antes a de início fazia UMA tentativa só e, no log de 24/10,
        seguiu para a cave com 35 itens. Mexer aqui mexe nas duas, de propósito.
        A quest diária da BC (`quest_do_dia`) vem antes, nas duas também.
        """
        ctx = self.ctx
        self.quest_do_dia()
        # ================================================================
        # INSISTIR ATÉ VENDER
        # ================================================================
        #
        # Não vender não pode ser um desfecho silencioso: a bolsa enche, o bot
        # trava e o usuário perde item. Então são até `CICLOS_DE_VENDA` ciclos
        # completos -- reposicionar, abrir o diálogo, vender --, e cada ciclo já
        # traz as próprias repetições por dentro (o ajuste no ponto tenta 6
        # vezes, o abrir-diálogo tenta 4).
        vendeu = False
        for ciclo in range(1, CICLOS_DE_VENDA + 1):
            ctx.raise_if_stopped()
            self._variar_a_tentativa(ciclo)
            if not self.travel_to_vendor():
                ctx.log.warning("Ciclo %s/%s: não parei no ponto do vendedor",
                                ciclo, CICLOS_DE_VENDA)
                continue

            # NÃO desmonta para vender. Interação com NPC -- abrir diálogo,
            # vender, comprar -- funciona montado; só ITEM e SKILL exigem estar a
            # pé. A desmontagem que havia aqui era gasto puro: custava o tempo de
            # descer e obrigava o portão da montaria a remontar em seguida, para
            # o trajeto de volta à cave.
            ctx.tick(0.2)

            vendidos = self.sell_from_slot()
            if vendidos > 0 or not itens_antes:
                vendeu = True
                break
            if self.sell_fora_da_tela:
                # Nenhum ciclo nem rodada muda a altura da tela: insistir só
                # farmaria mais runs de bolsa cheia. Desliga já, como o "sem
                # tecla" acima, com o motivo no log (`_ponto_do_slot`).
                self._desligar_o_bc_farm()
                diario.registrar_evento(
                    ctx.account_login, "venda-falhou",
                    "botão Sell fora da tela; BC farm desligado",
                    ctx.memory.position(), ctx.memory.location(),
                )
                return False
            if self.a_janela_abriu:
                # A JANELA ABRIU E NADA SAIU: do slot de venda em diante não há
                # item vendável (pet sem coletar, drop invendável, a rolha). Os
                # slots protegidos contam em `itens_antes`, e por isso isto era
                # lido como "a janela não abriu": 10 ciclos inúteis e o BC
                # desligado sem defeito (achado A20, 27/09/2026). Insistir não
                # muda a grade.
                ctx.log.warning(
                    "A janela de venda abriu, mas nenhum item saiu da bolsa "
                    "(%s item(ns)): do slot de venda em diante não há o que "
                    "vender. Seguindo.", itens_antes)
                vendeu = True
                break
            # Bolsa tinha itens mas a venda não produziu nenhum: a janela de
            # venda provavelmente não abriu. Insiste no próximo ciclo em vez de
            # seguir para a cave com a bolsa cheia.
            ctx.log.warning(
                "Ciclo %s/%s: bolsa com %s item(ns) mas 0 foram vendidos "
                "(janela de venda não abriu). Insistindo.",
                ciclo, CICLOS_DE_VENDA, itens_antes)
            # Caixa precisa aberta engoliria o ciclo seguinte (01/11/2026).
            self._dismiss_confirm()
            ctx.tick(0.5)

        if not vendeu:
            self._dismiss_confirm()  # não entrega o bot à cave com o modal aberto
            # Dez ciclos sem conseguir sequer começar a vender. NÃO desliga
            # aqui (17/10/2026): desligar aqui matava as rodadas 2 e 3 da
            # rotina (`RODADAS_DE_VENDA_ANTES_DE_DESLIGAR`) -- no log de um
            # amigo, "rodada 1 de 3" e "farm desligado" no mesmo segundo. Quem
            # desliga, na última rodada, é a rotina.
            ctx.log.error(
                "Não consegui vender em %s ciclos. A rotina decide se roda mais "
                "uma run de BC e tenta de novo.", CICLOS_DE_VENDA)
            diario.registrar_evento(
                ctx.account_login, "venda-falhou",
                f"{CICLOS_DE_VENDA} ciclos sem vender",
                ctx.memory.position(), ctx.memory.location(),
            )
            return False
        return True


# O nome pelo qual a rotina e os testes da BC já conhecem a peça.
VendorService = VendorBC
