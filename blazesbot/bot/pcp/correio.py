"""O CORREIO do PCP: a ÚLTIMA etapa do ciclo (antes da próxima viagem).

=========================================================================
O QUE FAZ, E QUANDO
=========================================================================

Com `PCPConfig.correio_ligado`, destinatário e pelo menos um item marcado
"Correio" na janela de itens do dado, a rotina olha a bolsa ANTES de cada
viagem (estado `CORREIO`, logo depois de sair do time). Há envio quando:

    itens da lista na bolsa  >=  correio_limite
    OU  passaram correio_a_cada_min min desde o último envio  E  >= 1 item

(a regra do `MailPcp` do Raaski: o intervalo derruba o mínimo para 1). Então:

    1. PARTIR ....... Teleport Stone (se `usar_pedra_de_teleporte`, ela está na
                      bolsa e a recarga de 1 h DESTA conta passou; só vale se a
                      posição saltou) ou o retorno a Stone City que o BC e a HH já
                      usam (`JanelaDeVenda.voltar_para_a_cidade`: Guild Token
                      primeiro, Return Charm depois) -- só a pé, item ignora o
                      clique montado.
    2. NO CORREIO ... Post Officer mais perto pelo painel de arredores, diálogo,
                      link "to send some items", aba de envio, destinatário,
                      anexos (clique nos ícones da bolsa), Enviar.
    3. VOLTAR ....... pelo caminho MAIS CURTO: se a posição pós-correio já é de uma
                      zona da rota (ou de Cloud Island), nada de Return Charm -- a
                      viagem parte da perna dessa zona (`mapa_pcp.ZONAS_DA_VIAGEM`).
                      Só fora da rota volta a Stone City (Guild Token / Return Charm).

A ROTA (pesquisa do Raaski, 26/10/2026): o ideal é a Teleport Stone GRAVADA na
Peace Island (Post Officer a ~80 do pouso, Flying Administrator a ~84 dele, 2
saltos até Cloud Island, nenhum Return Charm). O código não precisa saber a
cidade da pedra, só ONDE CAIU. Sem pedra, ou pedra falhou: Return Charm a Stone
City, Post Officer de lá e a viagem inteira (o que o Raaski faz).

QUEM FALHA, FALHA SEM DERRUBAR A RUN: nada de recorte -> nem sai de casa; não
anexou -> volta; duas visitas sem enviar desligam o correio até a rotina
recomeçar (`FALHAS_SEGUIDAS_PARA_DESLIGAR_O_CORREIO`). Só ficar fora de Stone
City, sem ter como voltar, devolve `False` e a rotina vai a RECUPERAR.

=========================================================================
O QUE NÃO FOI MEDIDO (tudo "Validar ao vivo")
=========================================================================

A janela do correio nunca foi vista neste cliente: os recortes (`mapa_pcp`,
`data/templates/correio/`), o botão que anexa, o limite de anexos e o que o
Enviar faz com a janela são a primeira versão. O que o código confere por conta
própria é o que dá: o título abriu, os itens SAÍRAM da bolsa (contagem por
imagem antes e depois), a posição não mexeu entre cliques (clique no chão faz o
personagem andar). Desfecho de cada visita no log, com prefixo "PCP correio".

DEPENDÊNCIA: a leitura da bolsa (regiões, abrir/fechar com a conferência)
é a do deletador (`bot/deletador.py`); o retorno é o de `bot/retorno_a_cidade`.
Mexer lá mexe aqui. O que NÃO subiu para o `bot/`: o gesto de anexar e a
janela, que só o PCP usa.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from ...core import espera, vision
from ...core.bolsa_pela_memoria import usar_pelo_nome
from ...core.rota import distancia
from .. import deletador
from ..context import BotContext
from ..navegacao import Navigator
from ..vendedor import JanelaDeVenda
from . import mapa_pcp
from .entrada import EntradaDoPCP


def minimo_para_mandar(limite: int, a_cada_min: int, minutos: float) -> int:
    """Quantos itens bastam: o limite, ou 1 se o intervalo já passou (Raaski)."""
    return 1 if a_cada_min > 0 and minutos >= a_cada_min else limite


class CorreioDoPCP:
    """A visita ao Post Officer de UMA conta de PCP."""

    def __init__(self, ctx: BotContext, nav: Navigator, ui: EntradaDoPCP) -> None:
        self.ctx = ctx
        self.nav = nav
        self.ui = ui
        # O relógio do intervalo conta desde o início da rotina, como o Raaski.
        self._ultimo_envio = time.time()
        self._falhas_seguidas = 0
        self._avisados: set[str] = set()

    # ------------------------------------------------------------------ decisão

    def _avisar_uma_vez(self, chave: str, mensagem: str, *args) -> None:
        if chave not in self._avisados:
            self._avisados.add(chave)
            self.ctx.log.warning(mensagem, *args)

    def _pode_sair(self, itens: list[str]) -> bool:
        """As condições que NÃO custam captura: configuração, retorno e recortes."""
        ctx, cfg = self.ctx, self.ctx.settings.pcp
        if not (mapa_pcp.CORREIO_ATIVADO and cfg.correio_ligado and itens
                and cfg.correio_destinatario.strip()):
            return False
        if self._falhas_seguidas >= mapa_pcp.FALHAS_SEGUIDAS_PARA_DESLIGAR_O_CORREIO:
            self._avisar_uma_vez(
                "desligado", "PCP correio: %s visitas seguidas sem enviar; correio "
                "desligado até a rotina recomeçar. Confira os recortes em "
                "data/templates/correio/ e o log da última visita.",
                self._falhas_seguidas)
            return False
        from ..retorno_a_cidade import tem_como_voltar

        if not tem_como_voltar(ctx):
            self._avisar_uma_vez(
                "sem_retorno", "PCP correio: sem tecla de Return Charm nem de Guild "
                "Token, não há como voltar a Stone City; o correio não sai.")
            return False
        faltam = [n for n in self._recortes() if ctx.templates.load(n) is None]
        if faltam:
            self._avisar_uma_vez(
                "sem_recorte", "PCP correio: faltam os recortes %s em "
                "data/templates/ (ver o topo de bot/pcp/correio.py). Não saio de "
                "casa sem eles.", ", ".join(faltam))
            return False
        return True

    def _recortes(self) -> list[str]:
        lista = [mapa_pcp.LINK_CORREIO, mapa_pcp.TEMPLATE_DA_JANELA_DO_CORREIO,
                 mapa_pcp.TEMPLATE_DA_ABA_ENVIAR,
                 mapa_pcp.TEMPLATE_DO_CAMPO_DESTINATARIO,
                 mapa_pcp.TEMPLATE_DO_BOTAO_ENVIAR]
        if self.ctx.settings.pcp.usar_pedra_de_teleporte:
            lista.append(mapa_pcp.TEMPLATE_DA_TELEPORT_STONE)
        return lista

    def _modelos(self, itens: list[str]) -> dict:
        """Os ícones dos itens do correio EM COR (a pasta é a do dado)."""
        pasta = mapa_pcp.PASTA_DO_LOOT
        saida = {}
        for nome in itens:
            img = self.ctx.templates.load_color(f"{pasta.name}/{nome}")
            if img is not None:
                saida[nome] = img
        return saida

    def rodar(self, guard: Callable[..., None]) -> bool:
        """Faz o correio se for a hora. `True` = pode seguir para a viagem.

        `False` só quando a visita deixou o personagem fora de Stone City sem
        conseguir voltar. `guard` é o `_guard` da rotina (parada, pausa, watchdog).
        """
        cfg = self.ctx.settings.pcp
        itens = mapa_pcp.itens_do_correio(cfg)
        if not self._pode_sair(itens):
            return True
        modelos = self._modelos(itens)
        if not modelos:
            self._avisar_uma_vez(
                "sem_modelo", "PCP correio: nenhum dos itens marcados tem PNG em %s",
                mapa_pcp.PASTA_DO_LOOT)
            return True
        achados = self._contar(modelos)
        if achados is None:
            return True
        minutos = (time.time() - self._ultimo_envio) / 60.0
        minimo = minimo_para_mandar(cfg.correio_limite, cfg.correio_a_cada_min, minutos)
        if len(achados) < minimo:
            self.ctx.log.info(
                "PCP correio: %s item(ns) na bolsa, preciso de %s (%.0f min desde o "
                "último envio); sigo sem mandar", len(achados), minimo, minutos)
            return True
        self.ctx.log.info(
            "PCP correio: %s item(ns) na bolsa (mínimo %s); vou entregar o saque.",
            len(achados), minimo)
        return self._visitar(guard, modelos, len(achados))

    # ------------------------------------------------------------------- visita

    def _visitar(self, guard, modelos: dict, antes: int) -> bool:
        prazo = time.time() + mapa_pcp.TETOS_DE_ESTAGIO["mail"]
        if not self.partir():
            self._falhou("não saí do lugar para o correio")
            return True
        enviados = 0
        try:
            enviados = self._no_correio(guard, modelos, prazo)
        finally:
            voltou = self._voltar()
        if enviados > 0:
            self._ultimo_envio = time.time()
            self._falhas_seguidas = 0
            self.ctx.log.info(
                "PCP correio: %s de %s item(ns) enviados; volto para a cave.",
                enviados, antes)
        else:
            self._falhou("a visita não enviou nenhum item")
        return voltou

    def _falhou(self, motivo: str) -> None:
        self._falhas_seguidas += 1
        self.ctx.log.warning("PCP correio: %s (falha %s de %s)", motivo,
                             self._falhas_seguidas,
                             mapa_pcp.FALHAS_SEGUIDAS_PARA_DESLIGAR_O_CORREIO)

    def _janela_de_venda(self) -> JanelaDeVenda:
        return JanelaDeVenda(self.ctx, self.nav)

    def pela_pedra(self) -> bool:
        """A Teleport Stone, marcada na aba PCP e fora da recarga. `True` = saltou.

        DO PCP INTEIRO desde 30/11/2026 (usuário: "Teleport Stone > Guild Token >
        Return Charm em PCP é bem útil", o caminho é longo): QUEM USA é o correio,
        a largada fora da rota e a viagem que parte de Stone City/MDV
        (`routine._do_viajar`). A cidade gravada na pedra é do usuário (Peace
        Island); o bot não grava, como o FaustoBot.
        """
        if not self.ctx.settings.pcp.usar_pedra_de_teleporte:
            return False
        falta = self._minutos_de_recarga_da_pedra()
        if falta > 0:
            self.ctx.log.info("PCP: Teleport Stone em recarga (faltam %.0f min).", falta)
            return False
        if self._usar_a_teleport_stone():
            self._gravar_o_uso_da_pedra()
            return True
        self.ctx.log.warning("PCP: a Teleport Stone não funcionou.")
        return False

    def partir(self) -> bool:
        """Teleport Stone > Guild Token > Return Charm: o retorno do PCP.

        O plano B é o `voltar_para_a_cidade` que a BC e a HH usam: Guild Token
        primeiro (de graça), pedra de retorno depois, até Stone City.
        """
        return self.pela_pedra() or self._janela_de_venda().voltar_para_a_cidade()

    def _minutos_de_recarga_da_pedra(self) -> float:
        """Minutos até a pedra DESTA conta recarregar; 0 = pronta."""
        usada = self.ctx.settings.pcp.teleport_stone_usada_em
        falta = mapa_pcp.RECARGA_DA_TELEPORT_STONE - (time.time() - usada)
        # Teto na recarga inteira: relógio que voltou não prende a pedra por horas.
        return max(0.0, min(falta, mapa_pcp.RECARGA_DA_TELEPORT_STONE)) / 60.0

    def _gravar_o_uso_da_pedra(self) -> None:
        """Grava no `config.json` o horário do uso. Não levanta (como a grade do pet)."""
        try:
            self.ctx.settings.pcp.teleport_stone_usada_em = time.time()
            self.ctx.config.save()
        except Exception as exc:
            self.ctx.log.warning(
                "PCP: não gravei o horário da Teleport Stone: %s", exc)

    def _voltar(self) -> bool:
        """Volta à rota da viagem pelo caminho mais curto.

        Já numa zona da rota (Peace Island com a pedra gravada lá, Stone City) ou
        em Cloud Island: não gasta Return Charm, a viagem parte dali. Fora da
        rota: Stone City, de onde a viagem sempre partiu.
        """
        pos = self.ctx.memory.position()
        if mapa_pcp.RETOMAR_A_VIAGEM_PELA_POSICAO and (
                mapa_pcp.perna_da_posicao(pos) is not None or mapa_pcp.na_cloud_island(pos)):
            self.ctx.log.info(
                "PCP correio: já estou na rota da viagem (%s); sigo sem Return Charm.", pos)
            return True
        if self._janela_de_venda().voltar_para_a_cidade():
            return True
        self.ctx.log.error(
            "PCP correio: não voltei a Stone City (posição %s).",
            self.ctx.memory.position())
        return False

    # ----------------------------------------------------------- a bolsa (leitura)

    @contextmanager
    def _bolsa(self) -> Iterator[bool]:
        """Bolsa aberta (`True`) pelo mesmo protocolo da limpeza do deletador.

        Lê o estado antes, aperta a tecla só se estava fechada (ela é
        interruptor), e fecha só o que ela mesma abriu e a tela confirma aberto.
        `False` = não consegui ver a bolsa.
        """
        ctx = self.ctx
        tecla = ctx.settings.keys.inventory
        antes = deletador.inventario_esta_aberto(ctx)
        eu_abri = False
        try:
            if not tecla or antes is None:
                ctx.log.warning("PCP correio: sem tecla de inventário ou sem como "
                                "saber se a bolsa está aberta; não mexo nela.")
                yield False
                return
            if antes is not True:
                ctx.press(tecla)
                eu_abri = True
                if not deletador._esperar_a_bolsa_abrir(ctx):
                    ctx.log.warning("PCP correio: a bolsa não abriu.")
                    yield False
                    return
            yield True
        finally:
            if eu_abri and deletador.inventario_esta_aberto(ctx) is True:
                deletador._fechar_a_bolsa(ctx, tecla)

    def _achar(self, modelos: dict) -> list[tuple[str, tuple[int, int]]] | None:
        """Onde cada ícone está nos slots visíveis (nome, centro). `None` = não vi.

        Uma foto, só dentro das regiões de slot (o deletador as acha pelas abas),
        e o mesmo item casado por dois modelos vale uma vez.
        """
        ctx = self.ctx
        quadro = vision.capture_window(ctx.hwnd)
        if quadro is None or vision.frame_is_blank(quadro):
            return None
        regioes = deletador.regioes_visiveis(ctx, quadro)
        if not regioes:
            return None
        achados: list[tuple[str, tuple[int, int]]] = []
        for nome, img in modelos.items():
            for centro in deletador._casamentos_nas_regioes(quadro, img, regioes):
                if not any(deletador._sao_o_mesmo_item(centro, c) for _n, c in achados):
                    achados.append((nome, centro))
        return achados

    def _contar(self, modelos: dict) -> list[tuple[str, tuple[int, int]]] | None:
        """Abre a bolsa, conta os ícones da lista e fecha. `None` = não deu para ver."""
        with self._bolsa() as aberta:
            achados = self._achar(modelos) if aberta else None
        if achados is None:
            self._avisar_uma_vez(
                "sem_bolsa", "PCP correio: não consegui ler a bolsa; não decido "
                "pelo correio nesta volta.")
        return achados

    # --------------------------------------------------------------- Teleport Stone

    def _usar_a_teleport_stone(self) -> bool:
        """A pedra, a pé, e espera a posição saltar: pelo jogo primeiro, imagem de reserva.

        PELO JOGO (`bolsa_pela_memoria.usar_pelo_nome`, 30/11/2026): sem abrir a
        bolsa nem recorte. O mecanismo foi provado numa poção; o SALTO da pedra
        ainda não foi medido fora da cave -- a prova é a mesma da reserva, a
        posição. A reserva é o clique direito no recorte `TEMPLATE_DA_TELEPORT_STONE`.
        """
        ctx = self.ctx
        if not self.nav.ensure_dismounted(timeout=6.0):
            ctx.log.warning("PCP: não desmontei; a Teleport Stone seria ignorada.")
            return False
        antes = ctx.memory.position()
        if usar_pelo_nome(ctx, mapa_pcp.NOME_DA_TELEPORT_STONE):
            ctx.log.info("PCP: usando a Teleport Stone.")
            if espera.ate(lambda: self._saltou(antes), ctx=ctx,
                          teto=mapa_pcp.TETO_DA_TELEPORT_STONE,
                          passo=mapa_pcp.PASSO_DO_CORREIO, o_que="teleport_stone_pelo_jogo"):
                return True
            ctx.log.warning("PCP: usei a Teleport Stone e o personagem não saiu do lugar.")
            return False
        modelo = ctx.templates.load_color(mapa_pcp.TEMPLATE_DA_TELEPORT_STONE)
        if modelo is None:
            return False
        antes = ctx.memory.position()
        with self._bolsa() as aberta:
            if not aberta:
                return False
            quadro = vision.capture_window(ctx.hwnd)
            regioes = deletador.regioes_visiveis(ctx, quadro) if quadro is not None else []
            centros = (deletador._casamentos_nas_regioes(quadro, modelo, regioes)
                       if regioes else [])
            if not centros:
                ctx.log.warning("PCP: não achei a Teleport Stone na bolsa.")
                return False
            ctx.log.info("PCP: usando a Teleport Stone.")
            ctx.right_click(centros[0])
            saltou = espera.ate(
                lambda: self._saltou(antes), ctx=ctx,
                teto=mapa_pcp.TETO_DA_TELEPORT_STONE, passo=mapa_pcp.PASSO_DO_CORREIO,
                o_que="correio_teleport_stone")
        if not saltou:
            ctx.log.warning("PCP: usei a Teleport Stone e o personagem não saiu do lugar.")
        return bool(saltou)

    def _saltou(self, antes) -> bool | None:
        pos = self.ctx.memory.position()
        if pos is None or antes is None:
            return None
        return distancia(pos, antes) > mapa_pcp.SALTO_DE_TROCA_DE_MAPA

    # ----------------------------------------------------------------- a janela

    def _no_correio(self, guard, modelos: dict, prazo: float) -> int:
        """Do Post Officer ao último Enviar. Devolve quantos itens saíram da bolsa."""
        ctx, ui = self.ctx, self.ui
        with ui._f12():
            if not ui.ir_ate_o_link(mapa_pcp.NPC_CORREIO, mapa_pcp.LINK_CORREIO):
                ctx.log.warning("PCP correio: não cheguei ao Post Officer.")
                return 0
            try:
                return self._cartas(guard, modelos, prazo)
            finally:
                self._fechar_a_janela()
                ui.fechar_dialogo()

    def _cartas(self, guard, modelos: dict, prazo: float) -> int:
        ctx = self.ctx
        if not self._esperar_o_template(mapa_pcp.TEMPLATE_DA_JANELA_DO_CORREIO,
                                        mapa_pcp.TETO_DA_JANELA_DO_CORREIO):
            ctx.log.warning("PCP correio: a janela do correio não abriu.")
            return 0
        total = 0
        for carta in range(1, mapa_pcp.MAXIMO_DE_CARTAS + 1):
            guard()
            if time.time() >= prazo:
                ctx.log.warning("PCP correio: estourei o teto do estágio 'mail'.")
                break
            mandados = self._uma_carta(modelos, carta)
            if mandados <= 0:
                break
            total += mandados
        return total

    def _uma_carta(self, modelos: dict, numero: int) -> int:
        """Destinatário, anexos, Enviar. Devolve quantos itens SAÍRAM da bolsa."""
        ctx = self.ctx
        if not (self._clicar(mapa_pcp.TEMPLATE_DA_ABA_ENVIAR)
                and self._clicar(mapa_pcp.TEMPLATE_DO_CAMPO_DESTINATARIO)):
            return 0
        destinatario = ctx.settings.pcp.correio_destinatario.strip()
        ctx.input.clear_field()
        ctx.input.type_text(destinatario)
        with self._bolsa() as aberta:
            if not aberta:
                return 0
            antes = self._achar(modelos)
            if not antes:
                return 0     # nada (mais) para mandar: é o fim normal
            anexados = self._anexar(antes[:mapa_pcp.MAXIMO_DE_ANEXOS_POR_CARTA])
            if anexados == 0:
                return 0
            if not self._clicar(mapa_pcp.TEMPLATE_DO_BOTAO_ENVIAR):
                return 0
            saiu = espera.ate(
                lambda: self._sairam(modelos, len(antes) - anexados), ctx=ctx,
                teto=mapa_pcp.TETO_DO_PASSO_DO_CORREIO,
                passo=mapa_pcp.PASSO_DO_CORREIO, o_que="correio_itens_sairam")
        if not saiu:
            ctx.log.warning(
                "PCP correio: carta %s: cliquei em Enviar com %s anexo(s) e a bolsa "
                "não perdeu esses itens.", numero, anexados)
            return 0
        ctx.log.info("PCP correio: carta %s enviada com %s item(ns).", numero, anexados)
        return anexados

    def _sairam(self, modelos: dict, no_maximo: int) -> bool | None:
        """Sobraram, na bolsa, no máximo `no_maximo` itens da lista? `None` = não vi."""
        achados = self._achar(modelos)
        return None if achados is None else len(achados) <= no_maximo

    def _anexar(self, itens: list[tuple[str, tuple[int, int]]]) -> int:
        """Clica em cada ícone. Para se a posição mexer: foi clique no chão."""
        ctx = self.ctx
        inicial = ctx.memory.position()
        feitos = 0
        for nome, centro in itens:
            if mapa_pcp.ANEXAR_COM_O_BOTAO_DIREITO:
                ctx.right_click(centro, repetir=False)
            else:
                ctx.click(centro)
            feitos += 1
            agora = ctx.memory.position()
            if inicial is not None and agora is not None and agora != inicial:
                ctx.log.error(
                    "PCP correio: o clique em %s (%s) moveu o personagem de %s para "
                    "%s -- caiu no CHÃO; paro de anexar.", centro, nome, inicial, agora)
                break
        return feitos

    # --------------------------------------------------------------- recortes

    def _quadro(self):
        quadro = vision.capture_window(self.ctx.hwnd)
        if quadro is None or vision.frame_is_blank(quadro):
            return None
        return quadro

    def _ponto_do(self, nome: str) -> tuple[int, int] | None:
        modelo = self.ctx.templates.load(nome)
        quadro = self._quadro()
        if modelo is None or quadro is None:
            return None
        return vision.find_template(
            quadro, modelo, threshold=mapa_pcp.LIMIAR_DA_JANELA_DO_CORREIO)

    def _esperar_o_template(self, nome: str, teto: float) -> bool:
        return bool(espera.ate(
            lambda: self._ponto_do(nome) is not None, ctx=self.ctx, teto=teto,
            passo=mapa_pcp.PASSO_DO_CORREIO, o_que="correio_janela"))

    def _clicar(self, nome: str) -> bool:
        """Espera o recorte aparecer e clica no centro dele."""
        achado: list[tuple[int, int]] = []

        def aparece() -> bool:
            ponto = self._ponto_do(nome)
            if ponto is not None:
                achado[:] = [ponto]
            return ponto is not None

        if not espera.ate(aparece, ctx=self.ctx, teto=mapa_pcp.TETO_DO_PASSO_DO_CORREIO,
                          passo=mapa_pcp.PASSO_DO_CORREIO, o_que="correio_botao"):
            self.ctx.log.warning("PCP correio: não vi %s na tela.", nome)
            return False
        self.ctx.click(achado[0])
        return True

    def _fechar_a_janela(self) -> None:
        """Fecha a janela do correio se o recorte do fechar existir e ela estiver aberta."""
        ponto = self._ponto_do(mapa_pcp.TEMPLATE_DO_FECHAR_O_CORREIO)
        if ponto is not None and self._ponto_do(
                mapa_pcp.TEMPLATE_DA_JANELA_DO_CORREIO) is not None:
            self.ctx.click(ponto)
