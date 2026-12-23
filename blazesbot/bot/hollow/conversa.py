"""As conversas do Hollow e do LW: quest, preparo em Stone e a volta para lá.

Porte de `Caves/QuestTalker.cs`, `Caves/RichMan.cs` e das viagens de
`Caves/CaveKit.cs` (`ReturnCharm`, `StonePrep`). Código testado no jogo.

DEPENDÊNCIA CRUZADA: abrir o diálogo, teleportar e comprar moram em
`bot/conversa_com_npc.py`, que a CWC também usa. `ConversaDeQuest` conta os erros
entre chamadas: a rotina precisa de UMA instância.

`desmontar`, `limpar`, `descansar` e `montar` chegam como funções: são do combate,
que não é assunto deste módulo.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from ...core.cave_ids import CAVE_LW, CAVE_SSC
from ...core.coords import Anchor
from ...core.janela_de_quest import linha_de_requisitos
from ...core.lista_de_entidades import por_id
from ...core.vision import capture_window, find_template
from .. import (
    dialogo_pela_memoria,
)
from ..andador_de_cave import (
    ponto_na_tela,
)
from ..context import BotContext
from ..conversa_com_npc import (
    LIMIAR_DOS_RECORTES_DO_FAUSTOBOT,
    AcaoDeNpc,
)
from ..conversa_com_npc import PASSO_DA_CHEGADA as PASSO_DA_CHEGADA
from ..conversa_com_npc import (
    ConversaComNpc as ConversaBase,
)
from ..conversa_com_npc import (
    Loja as Loja,
)
from ..navegacao import Navigator
from ..preparo_em_stone import preparo_em_stone as preparo_comum
from ..preparo_em_stone import voltar_a_stone as voltar_a_stone
from . import mapa_hollow
from .andador import Andador

# Casas livres que o Hollow exige antes de sair de Stone (usuário, 30/11/2026).
MINIMO_DE_VAGAS = 5

# Janela de quest (coordenadas absolutas).
OPCAO_DE_ENTREGA = (280, 338)
BOTAO_DE_ACEITAR = (308, 658)
TEXTO_DA_ENTREGA = "Quest Reward"
CANTO_DA_JANELA_DE_QUEST = (200, 170)
TAMANHO_DA_JANELA_DE_QUEST = (330, 530)
ERROS_ATE_ENTREGAR = 2
ERROS_ATE_DESISTIR = 5
CLIQUES_EM_OUTRO_NPC = 30
ESPERA_DA_JANELA_DE_QUEST = 0.5
ESPERA_DEPOIS_DE_ACEITAR = 0.5
ESPERA_DEPOIS_DE_FECHAR_O_NPC_ERRADO = 0.5
ESPERA_DEPOIS_DA_QUEST_ERRADA = 0.3

# ENTRADA DA CAVE PELA MEMÓRIA (usuário, 17/11/2026: "o hollow entre pela memória,
# como estamos fazendo BC/HH"). Ids do FaustoBot (`core/cave_ids`, NpcCommands
# `teleToSSC`/`teleToLw`), A MEDIR no Hollow. False = só o diálogo por imagem.
ENTRAR_PELA_MEMORIA = True
CAVE_DO_TELEPORTE = {"teleToSSC": CAVE_SSC, "teleToLw": CAVE_LW}


class ConversaComNpc(ConversaBase):
    """A conversa do Hollow e do LW: os NPCs deles e a porta pela memória."""

    def __init__(self, ctx: BotContext, andador: Andador) -> None:
        super().__init__(ctx, andador, "Hollow", mapa_hollow.NPCS,
                         CAVE_DO_TELEPORTE if ENTRAR_PELA_MEMORIA else {}, {CAVE_LW: "LW"})


class ConversaDeQuest:
    """`QuestTalker`: pega ou entrega a quest conferindo a janela."""

    def __init__(self, ctx: BotContext, conversa: ConversaComNpc) -> None:
        self.ctx = ctx
        self.conversa = conversa
        self._erros = 0             # seguidos, e valem entre chamadas
        self._cliques_em_outro = 0
        self._avisados: set[str] = set()

    def pela_memoria(self, acao: AcaoDeNpc, esperado: str) -> bool:
        """Só a memória (`dialogo_pela_memoria.quest`), sem o clique de reserva."""
        return bool(acao.quest) and dialogo_pela_memoria.quest(
            self.conversa, acao.npc, acao.quest, esperado == TEXTO_DA_ENTREGA, "Hollow")

    def quest(self, acao: AcaoDeNpc, esperado: str) -> bool:
        """`QuestTalker.Quest`: `False` quando desistiu e segue sem a quest.

        Pela memória primeiro (`dialogo_pela_memoria.quest`, conferida pela lista de
        quests do jogo); o clique na opção e no botão Aceitar é a reserva.
        """
        ctx = self.ctx
        if self.pela_memoria(acao, esperado):
            return True
        while True:
            ctx.wait_if_paused()
            if self._erros >= ERROS_ATE_DESISTIR:
                ctx.log.info("Erros demais na quest; sigo sem ela.")
                self._erros = 0
                return False
            usar, querer = acao, esperado
            if self._erros >= ERROS_ATE_ENTREGAR:
                ctx.log.info("Tentando entregar a quest.")
                usar = replace(acao, clique_opcao=OPCAO_DE_ENTREGA)
                querer = TEXTO_DA_ENTREGA
            ctx.log.info("[%s]: pedindo \"%s\".", acao.npc, usar.opcao)
            abriu = self.conversa.falar(usar)
            outro = self._outro_npc(acao.npc) if abriu else None
            if outro is not None and self._cliques_em_outro < CLIQUES_EM_OUTRO_NPC:
                self._cliques_em_outro += 1
                ctx.log.info("Cliquei em [%s] em vez de [%s]; tentando de novo.",
                             outro, acao.npc)
                ctx.press("ESC", hold=0)
                ctx.tick(ESPERA_DEPOIS_DE_FECHAR_O_NPC_ERRADO)
                continue
            self._cliques_em_outro = 0
            if abriu:
                ctx.tick(ESPERA_DA_JANELA_DE_QUEST)
                if self._janela_mostra(querer):
                    ctx.log.info("Quest certa.")
                    ctx.click(ponto_na_tela(ctx, *BOTAO_DE_ACEITAR, Anchor.TOP_LEFT))
                    ctx.tick(ESPERA_DEPOIS_DE_ACEITAR)
                    self._erros = 0
                    return True
            ctx.log.info("Quest errada; tentando de novo.")
            ctx.press("ESC", hold=0)
            ctx.tick(ESPERA_DEPOIS_DA_QUEST_ERRADA)
            self._erros += 1

    def _outro_npc(self, npc: str) -> str | None:
        """`QuestTalker.WrongNpc`: o NPC que virou alvo, se não for o da quest.

        Pela lista do gerenciador, e não por `alvo_atual`: aquela leitura recusa quem
        não tem a vida máxima de mob, e aqui a pergunta é justamente sobre NPC.
        """
        memoria = self.ctx.memory
        alvo = por_id(memoria, memoria.id_do_alvo() or 0)
        if alvo is None or alvo.jogador or alvo.eu or alvo.nome.lower() == npc.lower():
            return None
        return alvo.nome

    def _janela_mostra(self, texto: str) -> bool:
        """`QuestTalker.IsShowing`: a linha de requisitos; sem ela, a imagem."""
        linha = linha_de_requisitos(self.ctx.memory)
        if linha is not None:
            return texto in linha
        self._avisar_uma_vez(
            "memória", "janela de quest não achada na memória; conferindo pela imagem.")
        return self._imagem_mostra(texto)

    def _avisar_uma_vez(self, chave: str, mensagem: str, *args: object) -> None:
        if chave.lower() not in self._avisados:
            self._avisados.add(chave.lower())
            self.ctx.log.warning(mensagem, *args)

    def _imagem_mostra(self, texto: str) -> bool:
        """`QuestTalker.IsShowingImage`: só na área da janela, porque o Quest Trace repete o texto."""
        ctx = self.ctx
        arquivo = f"quest/{texto}.png"
        modelo = ctx.templates.load(arquivo)
        if modelo is None:
            self._avisar_uma_vez(
                texto, "sem a imagem %s; não dá para conferir a quest, seguindo como certa.", arquivo)
            return True
        quadro = capture_window(ctx.hwnd)
        canto = ponto_na_tela(ctx, *CANTO_DA_JANELA_DE_QUEST, Anchor.TOP_LEFT)
        return quadro is not None and find_template(
            quadro, modelo, threshold=LIMIAR_DOS_RECORTES_DO_FAUSTOBOT,
            region=(*canto, *TAMANHO_DA_JANELA_DE_QUEST)) is not None


def preparo_em_stone(ctx: BotContext, andador: Andador, loja: Loja, nav: Navigator,
                     descansar: Callable[[], object], montar: Callable[[], object],
                     voltar: Callable[[], bool], repor: bool) -> bool:
    """`bot/preparo_em_stone` com o Rich Man e o ponto da compra do Hollow."""
    return preparo_comum(ctx, andador, loja, nav, "Hollow", mapa_hollow.NPCS["buy"],
                         mapa_hollow.PONTOS["stoneCharm"], descansar, montar, voltar, repor)
