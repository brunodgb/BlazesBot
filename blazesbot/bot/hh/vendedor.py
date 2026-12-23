"""O vendedor da HH: o `Roaming Apothecary`, do lado de fora da cave.

=========================================================================
A JANELA DE VENDA É A MESMA DO JOGO INTEIRO
=========================================================================

`bot/vendedor.py` opera a janela; confirmado nas capturas de 01 a 03/09/2026:
mesma moldura, mesma grade, mesma paginação 1/3, mesmo par Sell/Cancel do Rich
Man de Stone City. Então aqui só ficam os NOMES e o CAMINHO.

=========================================================================
E O CAMINHO É MAIS CURTO QUE O DA BC -- SÃO SEIS PASSOS
=========================================================================

O Rich Man fica em Stone City, e a rotina da BC gasta uma pedra de retorno ou a
recarga do token de guilda para chegar nele. O `Roaming Apothecary` fica A SEIS
UNIDADES da porta da HH: vende-se parado em `mapa_hh.PONTO_DA_VENDA`
(-343,-294), e entra-se de `PONTO_DA_ENTRADA` (-342,-288), logo acima, na
escada. Medido pelo usuário em 09/09/2026 -- ver `docs/decisoes/hh.md` §29.

Então **não há painel de arredores, não há busca e não há viagem**: uns passos
e um clique direito na coordenada medida abrem o diálogo. Quem anda esses
passos é `encostar_no_ponto_da_venda`, e quem VOLTA para a entrada depois é
`HHRoutine._vender_e_limpar_na_largada` -- a entrada recusa o clique de fora do
ponto dela.

O PREÇO DISSO é que o clique é POSICIONAL na cena 3D: ele só vale a partir
daquela coordenada. Por isso `_no_ponto_do_vendedor` confere a posição ANTES --
de fora do ponto o clique cai no chão, e clique no chão faz o personagem ANDAR,
tirando-o justamente do lugar de onde os cliques funcionam.

=========================================================================
CONTRA O BOT EM LUA
=========================================================================

`farmer.sellItems()` anda até o vendedor por um clique de minimapa, espera a
posição num laço de 1 s, e então dá **30 cliques fixos** num slot literal
(448,327) com 100 ms entre eles -- sem saber se vendeu alguma coisa, e sem saber
se a janela abriu. Aqui cada clique de slot é seguido de uma leitura, e a
abertura da janela é confirmada pela âncora. Ver `bot/vendedor.py`.
"""
from __future__ import annotations

from ...core import bolsa_pela_memoria, esconder_jogadores, espera
from ...core.vision import capture_window, find_template
from .. import compra_pela_memoria
from ..context import BotContext
from ..navegacao import Navigator
from ..ui_do_jogo import ANCHOR_THRESHOLD
from ..venda_pela_memoria import VendaPelaMemoria
from ..vendedor import (
    LINK_DE_VENDER,
    PASSO_DA_ABERTURA_DA_VENDA,
    TETO_DA_ABERTURA_DA_VENDA,
    JanelaDeVenda,
)
from . import mapa_hh

# O link "Sell Item" dentro do diálogo do vendedor, achado por IMAGEM.
#
# NÃO POR COORDENADA, e o motivo está medido em
# `JanelaDeVenda._onde_clicar_no_link_de_vender`: o ponto da Bewitcher Cave cai
# 35 px abaixo do link deste NPC, porque a posição dos links depende de quantas
# linhas de texto o NPC escreve antes deles.
#
# Enquanto o arquivo não existir, a venda RECUSA e diz no log o que recortar.
TEMPLATE_DO_LINK_DE_VENDER = LINK_DE_VENDER   # mora em `bot/vendedor.py`


# Folga aceita para considerar que se está no ponto de clicar no vendedor.
#
# APERTADA, e pelo mesmo motivo de todo clique posicional deste projeto: alguns
# passos de distância giram o NPC na tela, o clique cai no chão e o personagem
# anda -- piorando a tentativa seguinte.
PRECISAO_NO_PONTO_DA_VENDA = 1.5

# A REPOSIÇÃO DE POÇÃO DE HP (03/11/2026, só na HH; pedido do usuário): a cada 5
# usadas, compra 5. A contagem é das teclas enviadas, e não do número da barra: a
# tecla e o slot são do jogador, e pode haver pilhas de níveis diferentes. Poção
# usada à mão não entra na conta. A chave `hh.repor_pocoes` (config.json) liga ou
# desliga; False = não compra e não conta.
POCOES_POR_LOTE = 5
# CONFIRMAR A COMPRA PELO DINHEIRO: DESLIGADO (13/11/2026). Medido no log da
# conta02, 12-13/11: ~30 compras seguidas com a janela Buy fechando e o dinheiro
# da memória SEM baixar (`434109 -> 434109`), nenhuma "comprei" -- mas a compra
# acontecia no jogo. A conta nunca zerava e crescia a cada venda (1 -> 9 lotes).
# Causa (usuário): compra em NPC gasta o dinheiro BOUND primeiro, e a memória
# lê o unbound (`docs/REGRAS-DO-JOGO.md`, "Venda e bolsa").
# Quem confirma agora é a janela Buy fechar. Comprou tudo o que devia: a conta
# ZERA (usuário: "quando compra a quantidade que precisava, volta para 0").
CONFIRMAR_A_COMPRA_PELO_DINHEIRO = False
LINK_DE_COMPRAR = "link_purchase_item.png"
# Todos os níveis têm este ícone; o mais forte é o último da grade (usuário).
ICONE_DA_POCAO_NA_LOJA = "pocao_de_vida_loja.png"
# O começo do nome na loja ("Healing Potion (lvl 8)"), para a compra por comando.
NOME_DA_POCAO_NA_LOJA = "Healing Potion"
# A grade de cima da janela Buy, a partir do título: 6 x 4, passo 35. Medida nos
# quadros de 03/11/2026 (título (250,220), poções em x=160, 230 e 300).
GRADE_DX, GRADE_DY, PASSO_DA_GRADE = -105, 52, 35
# A grade de baixo, o carrinho: cada lote clicado aparece no próximo slot.
CARRINHO_DY = 270

# Quantas vezes tentar encostar no ponto antes de desistir da venda.
TENTATIVAS_DE_ENCOSTAR = 4
SEGUNDOS_POR_TENTATIVA = 1.8


class VendedorDaHH(VendaPelaMemoria, JanelaDeVenda):
    """A janela de venda de `bot/vendedor.py` mais o Roaming Apothecary."""

    NOME_DO_VENDEDOR = mapa_hh.NPC_VENDEDOR[1]
    # Ver `leitura_do_slot.CLIQUES_PARADOS_PARA_PARAR` (medido na HH, 07/11/2026).
    PARAR_QUANDO_A_GRADE_PAROU = True

    def _config_da_venda(self):
        """O slot inicial e o teto de passadas SÃO OS DA HH, não os da BC.

        =================================================================
        ESTE GANCHO CONSERTA UMA VENDA QUE OBEDECIA A OUTRA CAVE
        =================================================================

        A base lia `ctx.settings.vendor`, e essa propriedade devolve
        `bc.vendor` SEMPRE (`AccountSettings.vendor`). A interface
        grava `hh.vendor.sell_start_slot` desde que a HH existe, o usuário via
        o campo na tela -- e a venda da HH usava o número da Bewitcher Cave.

        MEDIDO em `data/config.json`, 09/09/2026: `conta09` tem BC=1 e
        HH=3, então a venda da HH começaria no slot 1, que é EQUIPAMENTO.
        `conta01` (4 nos dois) escondia o defeito por coincidência.
        """
        return self.ctx.settings.hh.vendor

    def __init__(self, ctx: BotContext,
                 navigator: Navigator | None = None) -> None:
        # O navegador nasce com o MAPA DA HH quando não vem pronto -- ver o
        # construtor equivalente de `bc/vendor.py`.
        super().__init__(ctx, navigator or Navigator(ctx, mapa_hh))
        self._avisou_sem_template = False
        # A VENDA ESTÁ IMPEDIDA? (não "deu zero" -- IMPEDIDA de tentar.)
        #
        # Sem o template do link, o bot não chega nem a abrir a janela. Quem
        # decide se a venda conta como FEITA precisa saber a diferença: uma
        # venda que vendeu zero porque não havia nada vendável cumpriu o seu
        # papel; uma que não pôde nem tentar, não -- e marcá-la como feita
        # empurra a próxima tentativa para dentro de mais N runs.
        self.faltou_o_template = False

    # ==================================================================
    # Os três ganchos que a janela de venda pergunta
    # ==================================================================

    def _no_ponto_do_vendedor(self) -> bool:
        """Estou de onde o clique no vendedor funciona?

        SEM LEITURA DE POSIÇÃO DEVOLVE True: não há como conferir, e recusar
        aqui travaria a venda num laço sem saída. Quem decide então é o diálogo
        abrir ou não -- e `_tentar_abrir_a_venda` já confere isso pela âncora da
        janela.
        """
        atual = self.ctx.memory.position()
        if atual is None:
            return True
        return (mapa_hh.distancia(atual, mapa_hh.PONTO_DA_VENDA)
                <= PRECISAO_NO_PONTO_DA_VENDA)

    def _onde_clicar_no_vendedor(self) -> tuple[int, int]:
        """A coordenada MEDIDA do Roaming Apothecary.

        Não é o ponto genérico de NPC da cena: ele fica ABAIXO do personagem, e
        o genérico aponta para a frente. Ver `coords.hh_vendor_npc`.
        """
        return self.ctx.coords.hh_vendor_npc

    def _onde_clicar_no_link_de_vender(self, ui=None) -> tuple[int, int] | None:
        """Acha o "Sell Item" por imagem. Ver o gancho na classe base.

        Devolve `None` quando o template não existe -- e aí a venda não
        acontece, o que é melhor que clicar num ponto que não é o link: a bolsa
        continua cheia e o log diz exatamente o que falta, em vez de a venda
        "não funcionar" sem motivo aparente.
        """
        ctx = self.ctx
        tpl = ctx.templates.load(TEMPLATE_DO_LINK_DE_VENDER)
        if tpl is None:
            self.faltou_o_template = True
            if not self._avisou_sem_template:
                self._avisou_sem_template = True
                ctx.log.error(
                    "HH: não tenho o template do link de vender (%s). Recorte o "
                    "texto \"Sell Item\" do diálogo do %s e salve em "
                    "data/templates/ com esse nome. NÃO vou clicar na "
                    "coordenada da Bewitcher Cave: ela cai 35 px abaixo deste "
                    "link, porque a posição depende do texto do NPC.",
                    TEMPLATE_DO_LINK_DE_VENDER, self.NOME_DO_VENDEDOR)
            return None

        # O TEMPLATE APARECEU: a marca cai, e o aviso volta a valer se ele
        # sumir. O usuário pode recortar o PNG com o bot rodando, e nesse caso a
        # venda tem que voltar a funcionar sem reiniciar nada.
        self.faltou_o_template = False
        self._avisou_sem_template = False

        quadro = capture_window(ctx.hwnd)
        if quadro is None:
            ctx.log.debug("HH: sem imagem para achar o link de vender")
            return None
        return find_template(quadro, tpl, threshold=ANCHOR_THRESHOLD)

    def contar_tecla(self, tecla: str) -> None:
        """`Input.ao_apertar`: soma a poção de HP que acabou de sair."""
        if self.ctx.settings.hh.repor_pocoes and tecla == self.ctx.settings.keys.hp_potion:
            self.ctx.settings.hh.pocoes_usadas += 1

    def _pocao_no_slot(self, quadro, titulo, topo: int, slot: int) -> tuple[int, int] | None:
        """A poção no `slot` (0..23) da grade que começa em `topo`, abaixo do título."""
        icone = self.ctx.templates.load(ICONE_DA_POCAO_NA_LOJA)
        if icone is None or quadro is None:
            return None
        linha, coluna = divmod(slot, 6)
        return find_template(
            quadro, icone, threshold=ANCHOR_THRESHOLD,
            region=(titulo[0] + GRADE_DX + coluna * PASSO_DA_GRADE,
                    titulo[1] + topo + linha * PASSO_DA_GRADE,
                    PASSO_DA_GRADE, PASSO_DA_GRADE))

    def _ultima_pocao_da_loja(self, quadro, titulo) -> tuple[int, int] | None:
        """A última poção da grade, de baixo para cima e da direita para a esquerda."""
        for slot in reversed(range(24)):
            achou = self._pocao_no_slot(quadro, titulo, GRADE_DY, slot)
            if achou is not None:
                return achou
        return None

    def _onde_clicar_no_link_de_comprar(self) -> tuple[int, int] | None:
        """O "Purchase Item", pelo texto: a posição depende do NPC."""
        tpl = self.ctx.templates.load(LINK_DE_COMPRAR)
        quadro = capture_window(self.ctx.hwnd)
        if tpl is None or quadro is None:
            return None
        return find_template(quadro, tpl, threshold=ANCHOR_THRESHOLD)

    def repor_pocoes(self) -> bool:
        """Compra um lote a cada `POCOES_POR_LOTE` usadas, logo depois da venda.

        Falhar NÃO derruba a run: a conta fica como está e a próxima venda tenta de
        novo. Quem confirma a compra é a janela Buy fechar sem o dinheiro desmentir.
        """
        ctx = self.ctx
        hh = ctx.settings.hh
        if not hh.repor_pocoes:
            return False
        lotes = self._lotes_a_comprar(hh)
        if lotes <= 0:
            return False
        if not self._no_ponto_do_vendedor():
            return False
        # Pela memória primeiro (loja por comando, conferida pelo dinheiro).
        feito = compra_pela_memoria.comprar(
            ctx, self.NOME_DO_VENDEDOR, NOME_DA_POCAO_NA_LOJA, lotes, o_ultimo=True)
        if feito is not None:
            if feito:
                self._descontar_os_lotes(lotes)
                self._salvar_a_conta()
            else:
                ctx.log.warning("HH: a compra de poção não confirmou; repondo na próxima venda")
            return feito
        ui = self._ui_do_jogo()
        # ATÉ 4 VEZES, como a venda: logo depois dela a memória ainda lê o diálogo
        # como fechado por um instante, e o clique no link é vetado (03/11/2026).
        abriu = False
        with esconder_jogadores.segurado(
                tecla=ctx.settings.keys.hide_players,
                segurar=ctx.key_down, soltar=ctx.key_up, log=ctx.log):
            for _ in range(4):
                ctx.raise_if_stopped()
                abriu = ui._abrir_dialogo_e_clicar(
                    self._onde_clicar_no_vendedor(),
                    self._onde_clicar_no_link_de_comprar,
                    f"abrir a compra do {self.NOME_DO_VENDEDOR}",
                    varrer=self.NOME_DO_VENDEDOR if self.VARRER_O_VENDEDOR else None,
                    npc=self.NOME_DO_VENDEDOR)
                if abriu:
                    break
        if not abriu or not espera.ate(
                lambda: ui._pontos("buy") is not None, ctx=ctx,
                teto=TETO_DA_ABERTURA_DA_VENDA, passo=PASSO_DA_ABERTURA_DA_VENDA,
                o_que="a-janela-de-compra-abrir"):
            ctx.log.warning("HH: não abri a janela de compra; repondo na próxima venda")
            ui.fechar_dialogo()
            return False
        comprou = self._comprar_os_lotes(ui, lotes)
        ui.fechar_dialogo()
        self._salvar_a_conta()
        return comprou

    def _salvar_a_conta(self) -> None:
        try:
            self.ctx.config.save()
        except Exception as exc:
            self.ctx.log.warning("Não consegui salvar a conta de poções: %s", exc)

    def _comprar_os_lotes(self, ui, lotes: int) -> bool:
        ctx = self.ctx
        quadro = capture_window(ctx.hwnd)
        janela = ui._pontos("buy", quadro=quadro)
        pocao = self._ultima_pocao_da_loja(quadro, janela["titulo"]) if janela else None
        if pocao is None:
            ctx.log.warning("HH: não achei a poção na janela de compra; repondo na "
                            "próxima venda")
            if janela:
                ctx.click(janela["cancel_button"])
            return False
        antes = ctx.memory.gold()
        no_carrinho = 0
        while no_carrinho < lotes:
            ctx.raise_if_stopped()
            ctx.click(pocao)
            slot = no_carrinho
            if not espera.ate(
                    lambda s=slot: self._pocao_no_slot(capture_window(ctx.hwnd),
                                                       janela["titulo"], CARRINHO_DY,
                                                       s) is not None,
                    ctx=ctx, teto=TETO_DA_ABERTURA_DA_VENDA,
                    passo=PASSO_DA_ABERTURA_DA_VENDA, o_que="o-lote-no-carrinho"):
                break
            no_carrinho += 1
        if no_carrinho == 0:
            ctx.log.warning("HH: o lote de poção não entrou no carrinho; repondo na "
                            "próxima venda")
            ctx.click(janela["cancel_button"])
            return False
        lotes = no_carrinho
        ctx.click(janela["buy_button"])

        # O Buy FECHA a janela (filmado em 03/11/2026), e o dinheiro baixa DEPOIS, quando
        # o servidor responde: lido na hora, ele desmentia uma compra feita (16:21:45).
        # Ilegível não desmente, senão cada venda compraria tudo de novo.
        fechou = espera.ate(lambda: ui._pontos("buy") is None, ctx=ctx,
                            teto=TETO_DA_ABERTURA_DA_VENDA,
                            passo=PASSO_DA_ABERTURA_DA_VENDA, o_que="a-compra-de-pocao")

        def baixou() -> bool:
            agora = ctx.memory.gold()
            return antes is None or agora is None or agora < antes

        pagou = bool(fechou) and (not CONFIRMAR_A_COMPRA_PELO_DINHEIRO or bool(
            espera.ate(baixou, ctx=ctx, teto=2 * TETO_DA_ABERTURA_DA_VENDA,
                       passo=PASSO_DA_ABERTURA_DA_VENDA, o_que="o-dinheiro-da-pocao")))
        agora = ctx.memory.gold()
        if not pagou:
            ctx.log.warning("HH: a compra de %s lote(s) de poção não confirmou (janela "
                            "fechou=%s, dinheiro %s -> %s); repondo na próxima venda",
                            lotes, bool(fechou), antes, agora)
            if not fechou:
                ctx.click(janela["cancel_button"])
            return False
        self._descontar_os_lotes(lotes)
        return True

    def _lotes_a_comprar(self, hh) -> int:
        """Os lotes que cabem sem passar de `hh.pocoes_manter` (usuário, 13/12/2026:
        manter 20 com 16 na bolsa não compra; com 15 compra 1). Ter a mais não
        importa; comprar a mais, sim. Sem leitura da bolsa: não compra.
        `pocoes_manter = 0` = o contador de usadas de antes."""
        if hh.pocoes_manter <= 0:
            return min(hh.pocoes_usadas // POCOES_POR_LOTE, 24)   # 24 = o carrinho
        tem = bolsa_pela_memoria.quantos_na_bolsa(self.ctx, NOME_DA_POCAO_NA_LOJA, prefixo=True)
        lotes = 0 if tem is None else max(0, hh.pocoes_manter - tem) // POCOES_POR_LOTE
        self.ctx.log.info("HH: %s %s na bolsa, manter %s -> %s lote(s) de %s",
                          tem, NOME_DA_POCAO_NA_LOJA, hh.pocoes_manter, lotes, POCOES_POR_LOTE)
        return min(lotes, 24)

    def _descontar_os_lotes(self, lotes: int) -> None:
        """Tira do contador de usadas o que foi COMPRADO."""
        ctx = self.ctx
        comprar = lotes * POCOES_POR_LOTE
        hh = ctx.settings.hh
        # O RESTO (< 5) FICA: zerar perdia ~1 poção por run (usa ~6, compra 5) e
        # a conta02 caiu de ~90 para 35 em 15/11/2026. O "não recomprar a mais"
        # de 13/11 continua: só se desconta o que a janela Buy confirmou.
        hh.pocoes_usadas = max(0, hh.pocoes_usadas - comprar)
        ctx.log.info("HH: comprei %s poção(ões) de HP (%s lote(s)); %s usada(s) "
                     "ficam para a próxima", comprar, lotes,
                     ctx.settings.hh.pocoes_usadas)

    def ir_ate_o_vendedor(self) -> bool:
        """Encosta no ponto de venda. Sem viagem: ele fica na porta da cave.

        A CÂMERA VAI NA POSE PADRÃO ANTES, e é a mesma exigência da BC: o clique
        é posicional na cena 3D, e com a câmera fora do padrão ele cai no chão
        por mais que a coordenada esteja certa.
        """
        ctx = self.ctx
        ctx.apply_camera()
        return self.encostar_no_ponto_da_venda()

    def encostar_no_ponto_da_venda(self) -> bool:
        """Anda os últimos passos até `PONTO_DA_VENDA`.

        Reusa `UIDoJogo.encostar_no_ponto` -- a regra de não clicar de fora do
        ponto é a mesma do Fay, do Skull Herald e do Rich Man.
        """
        return self._ui_do_jogo().encostar_no_ponto(
            alvo=mapa_hh.PONTO_DA_VENDA,
            precisao=PRECISAO_NO_PONTO_DA_VENDA,
            tentativas=TENTATIVAS_DE_ENCOSTAR,
            segundos_por_tentativa=SEGUNDOS_POR_TENTATIVA,
            o_que=f"vender no {self.NOME_DO_VENDEDOR}",
        )

    # ==================================================================
    # A venda
    # ==================================================================

    def vender(self) -> int:
        """Encosta no ponto, abre a janela e vende. Devolve quantos slots foram.

        Devolve 0 quando não conseguiu chegar ou abrir -- e isso NÃO é exceção:
        quem decide quando vender é a COTA DE RUNS (`ManutencaoDaHH`), e a run
        seguinte tenta de novo. A bolsa deixou de ser gatilho em 09/09/2026;
        ver `docs/decisoes/hh.md` §27.
        """
        ctx = self.ctx
        if not self.ir_ate_o_vendedor():
            ctx.log.warning("HH: não encostei no ponto de venda %s (estou em %s)",
                            mapa_hh.PONTO_DA_VENDA, ctx.memory.position())
            return 0
        if not self._open_npc():
            ctx.log.warning("HH: não abri a janela de venda do %s",
                            self.NOME_DO_VENDEDOR)
            return 0
        return self.sell_from_slot(ja_aberta=True)
