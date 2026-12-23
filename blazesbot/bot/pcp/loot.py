"""O DADO DO PCP: reconhece o item de cada janela de dado pela IMAGEM e rola ou abandona.

=========================================================================
O QUE O USUÁRIO DECIDIU (22/10/2026)
=========================================================================

  * O loot do PCP é por IMAGEM, numa pasta PRÓPRIA (`data/templates/loot_pcp/`,
    `mapa_pcp.PASTA_DO_LOOT`), e a escolha mora na MESMA janela de itens do
    Deletar, como 3ª lista (`web_lixo.LISTAS["pcp"]`): POR CONTA, o item está
    marcado -> ROLA o dado; desmarcado -> ABANDONA.
  * O PCP NÃO usa o pick mode "Free": há item que não pode vir ao inventário, então
    a distribuição é por dado (`bot/pcp/equipe.py` chama `montar_o_time` com
    `definir_pick_mode=False`).
  * Item que NÃO está na pasta é ABANDONADO e o log registra onde ficou o recorte.

=========================================================================
O QUE DECIDE (e o que NUNCA clica)
=========================================================================

    marcado Dado ............... ROLA
    na pasta, não marcado ...... ABANDONA
    fora da pasta .............. ABANDONA (e guarda o recorte para cadastrar)

e três casos em que NADA é clicado, que são o que impede o "abandona tudo por
engano" do changelog do RaaskiBot ("Fairy with Fairy Heal Only was abandoning
every dice roll"):

  1. a conta NÃO TEM nenhum item marcado (ou o marcado não tem imagem na pasta):
     é a Fada, ou uma conta nova que ninguém configurou. Ela não age na janela;
  2. falta o recorte do título da janela, ou a foto não veio: não há prova de que
     existe janela;
  3. TODAS as janelas da foto (3 ou mais) são de item desconhecido: o catálogo
     raramente erra por inteiro, a geometria (o ícone fora do recorte) sim. O bot
     não abandona nada e avisa.

=========================================================================
MEMÓRIA PRIMEIRO? NÃO HÁ O QUE LER
=========================================================================

`core/memory.py` não tem leitor de dado: o `ADDR_LOOT_WINDOW` herdado respondeu
nada nas medições (`dialog_open`/`loot_window_open`) e o RaaskiBot também decide o
dado por imagem (`dice`/`diceMode` estão no esquema do servidor e ninguém os lê).
A imagem é a fonte AQUI, não a reserva; a pergunta de medição está em
`docs/decisoes/pcp.md` (E9). O ÍCONE do item continuaria sendo imagem mesmo com a
bandeira "há janela de dado": a memória só diria quantos dados há, não qual item.

=========================================================================
COMO O USUÁRIO CADASTRA UM ITEM NOVO
=========================================================================

Cada recorte de ícone que o bot não reconheceu é gravado em
`data/templates/loot_pcp/desconhecidos/` (o log diz o caminho). Para cadastrar:
recorte SÓ o ícone (sem nada que mude: nome, número de pilha), salve como PNG em
`data/templates/loot_pcp/` com o nome do item e marque-o na janela de itens do PCP
("Escolher os itens do dado..."). Vale na janela de dado seguinte, sem religar.

DEPENDÊNCIA CRUZADA: lê `deletador.modelos_na_pasta` (a mesma listagem de PNG do
Deletar) e `vision`; NÃO usa `deletador._carregar`/`modelos_ativos`, que filtram
pela lista de APAGAR da conta (`escolha_da_conta`) e deixariam o PCP sem modelos.
"""
from __future__ import annotations

import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum

import cv2

from ...core import espera, stats_diarias, vision
from .. import pick_mode
from ..context import BotContext
from ..deletador import modelos_na_pasta
from . import mapa_pcp


class Decisao(Enum):
    """O que fazer com UMA janela de dado."""

    ROLAR = "rolar"
    ABANDONAR = "abandonar"
    NADA = "nada"


@dataclass(frozen=True)
class Janela:
    """Uma janela de dado achada na foto: o canto do título e o item que ela mostra."""

    canto: tuple[int, int]
    nome: str | None     # arquivo reconhecido em `loot_pcp/`; `None` = desconhecido
    placar: float        # a melhor correlação vista (0 se não deu para medir)


@dataclass
class Resultado:
    """O que uma passada fez, para o log e as Estatísticas."""

    rolados: list[str] = field(default_factory=list)
    abandonados: list[str] = field(default_factory=list)   # reconhecidos e não marcados
    desconhecidos: int = 0                                 # abandonados sem imagem

    @property
    def total(self) -> int:
        return len(self.rolados) + len(self.abandonados) + self.desconhecidos


# ===========================================================================
# A decisão (pura: o teste não precisa do jogo)
# ===========================================================================

def decidir(nome: str | None, no_dado: frozenset[str]) -> Decisao:
    """ROLAR, ABANDONAR ou NADA para o item `nome` (`None` = desconhecido)."""
    if not no_dado:
        return Decisao.NADA        # conta sem item no dado: não age (a Fada, a nova)
    if nome is None:
        return (Decisao.ABANDONAR if mapa_pcp.ABANDONA_O_ITEM_DESCONHECIDO
                else Decisao.NADA)
    return Decisao.ROLAR if nome in no_dado else Decisao.ABANDONAR


def geometria_suspeita(janelas: list[Janela]) -> bool:
    """Todas desconhecidas e em número suficiente: culpa o recorte, não o catálogo."""
    return (len(janelas) >= mapa_pcp.MINIMO_DE_DESCONHECIDOS_PARA_DESCONFIAR
            and all(j.nome is None for j in janelas))


def proxima_acao(janelas: list[Janela], no_dado: frozenset[str],
                 recusadas: frozenset[tuple[int, int]] = frozenset(),
                 ) -> tuple[Janela, Decisao] | None:
    """A primeira janela a agir e o que fazer, ou `None` (nada a clicar)."""
    if geometria_suspeita(janelas):
        return None
    for janela in janelas:
        if janela.canto in recusadas:
            continue
        decisao = decidir(janela.nome, no_dado)
        if decisao is not Decisao.NADA:
            return janela, decisao
    return None


def ligar_a_distribuicao_dourada(ctx: BotContext) -> bool:
    """O LÍDER escolhe "Golden" no submenu Pick Mode. `True` = clicou nele.

    A mesma mecânica do "Free" do APP (`pick_mode.pick_mode_free`: botão direito
    no retrato, hover em "Pick Mode:", prova pela região, clique), com o item do
    PCP. Sem o ponto medido (`mapa_pcp.DESLOCAMENTO_DO_MODO_DOURADO`) NÃO clica --
    errar a linha selecionaria "Free" ou outro modo --, avisa e o time fica no modo
    que estiver. Isso NÃO prova que o jogo ficou em Golden: quem pula as rodadas de
    fase por causa dele (`Sincronia.golden`) assume que o ponto medido está certo.
    """
    desloc = mapa_pcp.DESLOCAMENTO_DO_MODO_DOURADO
    if desloc is None:
        ctx.log.warning(
            "PCP: 'Golden' marcado, mas o ponto do item Golden no submenu Pick Mode "
            "não foi medido (mapa_pcp.DESLOCAMENTO_DO_MODO_DOURADO). O time fica no "
            "modo que está (o padrão do jogo é Dice) e as fases rolam o dado.")
        return False
    # `sup` só precisa de `stop_event` e `log`: o `ctx` tem os dois.
    return pick_mode.pick_mode_free(ctx, ctx, desloc, "Golden")


# ===========================================================================
# A conta diante das janelas
# ===========================================================================

class DadoDoPCP:
    """Rola ou abandona as janelas de dado de UMA conta de PCP."""

    def __init__(self, ctx: BotContext) -> None:
        self.ctx = ctx
        self._avisados: set[str] = set()

    # -- o que a conta escolheu ----------------------------------------------

    def marcados(self) -> frozenset[str]:
        """Os itens da conta marcados Dado QUE TÊM IMAGEM na pasta.

        Lido AGORA, a cada passada (a janela de itens e esta thread dividem o
        mesmo objeto de configuração: a escolha vale sem religar). Nome marcado
        sem PNG na pasta não conta: sem modelo o item nunca é reconhecido, e
        `no_dado` não-vazio por causa dele faria TODO o resto cair em ABANDONAR.
        """
        na_pasta = {p.name for p in modelos_na_pasta(mapa_pcp.PASTA_DO_LOOT)}
        return frozenset(n for n in self.ctx.settings.pcp.lista_dado if n in na_pasta)

    def _avisar_uma_vez(self, chave: str, mensagem: str, *args) -> None:
        if chave not in self._avisados:
            self._avisados.add(chave)
            self.ctx.log.warning(mensagem, *args)

    def _modelos(self) -> dict:
        """Todos os PNG da pasta, EM COR: o reconhecimento separa 'marcado' de 'desconhecido'."""
        pasta = mapa_pcp.PASTA_DO_LOOT
        saida = {}
        for arquivo in modelos_na_pasta(pasta):
            img = self.ctx.templates.load_color(f"{pasta.name}/{arquivo.name}")
            if img is not None:
                saida[arquivo.name] = img
        return saida

    # -- a foto ---------------------------------------------------------------

    def _quadro(self):
        quadro = vision.capture_window(self.ctx.hwnd)
        if quadro is None or vision.frame_is_blank(quadro):
            return None
        return quadro

    def _titulo(self):
        titulo = self.ctx.templates.load(mapa_pcp.TEMPLATE_DA_JANELA_DE_DADO)
        if titulo is None:
            self._avisar_uma_vez(
                "sem_titulo",
                "PCP dado: falta data/templates/janela/%s (o recorte do título da "
                "janela de dado, 27x11 -- o Dice_Window do Raaski). Sem ele não há "
                "prova de que existe janela, e o bot NÃO clica no dado.",
                mapa_pcp.TEMPLATE_DA_JANELA_DE_DADO)
        return titulo

    def _cantos(self, quadro, titulo) -> list[tuple[int, int]]:
        """Os cantos superiores esquerdos de todo título de janela de dado na foto."""
        altura, largura = titulo.shape[:2]
        centros = vision.find_all_templates(
            quadro, titulo, threshold=mapa_pcp.LIMIAR_DA_JANELA_DE_DADO)
        return sorted((cx - largura // 2, cy - altura // 2) for cx, cy in centros)

    # -- o reconhecimento ------------------------------------------------------

    def _recorte_do_icone(self, quadro, canto):
        dx, dy, larg, alt = mapa_pcp.REGIAO_DO_ICONE
        x0, y0 = max(0, canto[0] + dx), max(0, canto[1] + dy)
        x1 = min(quadro.shape[1], canto[0] + dx + larg)
        y1 = min(quadro.shape[0], canto[1] + dy + alt)
        return quadro[y0:y1, x0:x1]

    def _reconhecer(self, recorte, modelos: dict) -> tuple[str | None, float]:
        """O modelo de MAIOR correlação, se passar do limiar. O melhor, não o primeiro:
        `Cuff 80` e `Cuff 80 PCP Drop` (ou `Pet Food` e `Pet Food x1`) são parecidos."""
        melhor_nome, melhor = None, 0.0
        for nome, modelo in modelos.items():
            placar = vision.melhor_casamento(recorte, modelo, colorido=True)
            if placar is not None and placar > melhor:
                melhor_nome, melhor = nome, placar
        if melhor < mapa_pcp.LIMIAR_DO_ICONE_NO_DADO:
            return None, melhor
        return melhor_nome, melhor

    def _guardar_o_desconhecido(self, recorte) -> str:
        """Grava o recorte para o usuário cadastrar. Devolve o caminho ('' = não gravou)."""
        pasta = mapa_pcp.PASTA_DO_LOOT / mapa_pcp.SUBPASTA_DOS_DESCONHECIDOS
        nome = hashlib.sha1(recorte.tobytes()).hexdigest()[:10] + ".png"
        destino = pasta / nome
        try:
            if destino.exists():
                return str(destino)
            pasta.mkdir(parents=True, exist_ok=True)
            if len(list(pasta.glob("*.png"))) >= mapa_pcp.MAXIMO_DE_DESCONHECIDOS_GUARDADOS:
                return ""
            return str(destino) if cv2.imwrite(str(destino), recorte) else ""
        except OSError as exc:
            self.ctx.log.debug("PCP dado: não gravei o recorte (%s)", exc)
            return ""

    def _janelas(self, quadro, titulo, modelos: dict) -> list[tuple[Janela, object]]:
        achadas = []
        for canto in self._cantos(quadro, titulo):
            recorte = self._recorte_do_icone(quadro, canto)
            nome, placar = self._reconhecer(recorte, modelos)
            achadas.append((Janela(canto, nome, placar), recorte))
        return achadas

    # -- o clique ----------------------------------------------------------------

    def _sumiu(self, canto, titulo) -> bool | None:
        """A janela daquele canto fechou? (`None` = a foto não veio.)"""
        quadro = self._quadro()
        if quadro is None:
            return None
        altura, largura = titulo.shape[:2]
        regiao = (max(0, canto[0] - 3), max(0, canto[1] - 3), largura + 6, altura + 6)
        return vision.find_template(
            quadro, titulo, threshold=mapa_pcp.LIMIAR_DA_JANELA_DE_DADO,
            region=regiao) is None

    def _clicar(self, janela: Janela, decisao: Decisao, titulo, guard) -> bool:
        """Clica Rolar/Abandonar e PERGUNTA se a janela fechou. `True` = fechou."""
        ctx = self.ctx
        dx, dy = (mapa_pcp.BOTAO_ROLAR if decisao is Decisao.ROLAR
                  else mapa_pcp.BOTAO_ABANDONAR)
        ctx.click((janela.canto[0] + dx, janela.canto[1] + dy))
        return bool(espera.ate(
            lambda: self._sumiu(janela.canto, titulo), ctx=ctx,
            teto=mapa_pcp.TETO_DA_JANELA_FECHAR, passo=mapa_pcp.PASSO_DO_DADO,
            agir=guard, o_que="pcp.dado.janela_fechar"))

    # -- as duas perguntas da rotina ----------------------------------------------

    def esperar_a_janela(self, guard: Callable[..., None], teto: float) -> bool:
        """Espera (até `teto`) uma janela de dado aparecer. Sai no instante em que vê."""
        titulo = self._titulo()
        if titulo is None:
            return False

        def ha_janela() -> bool | None:
            quadro = self._quadro()
            return None if quadro is None else bool(self._cantos(quadro, titulo))

        return bool(espera.ate(
            ha_janela, ctx=self.ctx, teto=teto, passo=mapa_pcp.PASSO_DO_DADO,
            agir=guard, o_que="pcp.dado.primeira_janela"))

    def distribuir(self, guard: Callable[..., None]) -> Resultado:
        """Uma PASSADA: age em cada janela de dado aberta, uma por rodada, até não sobrar."""
        ctx = self.ctx
        resultado = Resultado()
        no_dado = self.marcados()
        if not no_dado:
            self._avisar_uma_vez(
                "sem_dado",
                "PCP dado: esta conta não tem item marcado no dado (ou o marcado não tem "
                "imagem em %s); NÃO ajo na janela de dado -- é o que protege a Fada e a "
                "conta nova de abandonar tudo.", mapa_pcp.PASTA_DO_LOOT)
            return resultado
        titulo = self._titulo()
        if titulo is None:
            return resultado
        modelos = self._modelos()
        recusadas: set[tuple[int, int]] = set()
        fim = time.time() + mapa_pcp.TETO_DO_DADO

        for _ in range(mapa_pcp.MAXIMO_DE_RODADAS_DO_DADO):
            guard()
            if time.time() >= fim:
                ctx.log.warning("PCP dado: passada no teto de %.0fs; sigo.",
                                mapa_pcp.TETO_DO_DADO)
                break
            quadro = self._quadro()
            if quadro is None:
                break
            achadas = self._janelas(quadro, titulo, modelos)
            janelas = [j for j, _ in achadas]
            acao = proxima_acao(janelas, no_dado, frozenset(recusadas))
            if acao is None:
                self._explicar_o_nada(janelas, achadas)
                break
            janela, decisao = acao
            recorte = dict(achadas)[janela]
            self._registrar(janela, decisao, recorte, resultado)
            if not mapa_pcp.CLICAR_NO_DADO:
                recusadas.add(janela.canto)   # só loga: já disse o que faria
            elif not self._clicar(janela, decisao, titulo, guard):
                ctx.log.warning("PCP dado: a janela em %s não fechou; não insisto nela.",
                                janela.canto)
                recusadas.add(janela.canto)
            elif decisao is Decisao.ROLAR and janela.nome:
                # Só conta o que ROLOU de fato (a janela fechou); ver Estatísticas.
                stats_diarias.registrar_dado(
                    stats_diarias.chave(ctx.account), [janela.nome])
        return resultado

    def _registrar(self, janela: Janela, decisao: Decisao, recorte,
                   resultado: Resultado) -> None:
        verbo = "ROLO" if decisao is Decisao.ROLAR else "ABANDONO"
        if janela.nome is not None:
            (resultado.rolados if decisao is Decisao.ROLAR
             else resultado.abandonados).append(janela.nome)
            self.ctx.log.info("PCP dado: %s %s (correlação %.2f)%s", verbo, janela.nome,
                              janela.placar, "" if mapa_pcp.CLICAR_NO_DADO
                              else " [só loga: CLICAR_NO_DADO desligado]")
            return
        resultado.desconhecidos += 1
        onde = self._guardar_o_desconhecido(recorte)
        self.ctx.log.warning(
            "PCP dado: %s um item SEM imagem em %s (melhor correlação %.2f). Recorte "
            "guardado em %s -- renomeie, mova para a pasta e marque na janela de itens "
            "para cadastrá-lo.", verbo, mapa_pcp.PASTA_DO_LOOT, janela.placar,
            onde or "(não gravei)")

    def _explicar_o_nada(self, janelas: list[Janela],
                         achadas: list[tuple[Janela, object]]) -> None:
        """Por que a passada acabou sem clicar: o log diz, em vez de parecer que ignorou."""
        if not janelas:
            return
        if geometria_suspeita(janelas):
            for janela, recorte in achadas:
                self._guardar_o_desconhecido(recorte)
            self._avisar_uma_vez(
                "geometria",
                "PCP dado: %d janelas e NENHUMA reconhecida -- desconfio do recorte do "
                "ícone (mapa_pcp.REGIAO_DO_ICONE), não do catálogo. Não abandono nada. "
                "Os recortes estão em %s/%s.", len(janelas), mapa_pcp.PASTA_DO_LOOT,
                mapa_pcp.SUBPASTA_DOS_DESCONHECIDOS)
