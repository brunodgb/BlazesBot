"""
Reset do boss por troca de time.

O PROBLEMA

Fazendo a Bewitcher Cave duas vezes seguidas sem mudar de time, o boss NÃO
renasce -- a instância continua com ele morto e a run é perdida. Entrar num time
novo reseta a cave.

QUANDO O TIME É MONTADO

Só ao CHEGAR na coordenada da entrada da cave, imediatamente antes de tentar
entrar. Fazer isso mais cedo era desperdício e risco: o caminho até lá passa por
teleporte e caminhada automática, o convite podia expirar no meio, e mexer na
Block list longe da entrada não adianta nada.

O time é mantido durante TODAS as tentativas de entrada -- a BC é disputada e
uma tentativa pode não pegar -- e só é desfeito depois de confirmar que o
personagem está dentro.

COMO O CONVITE É FEITO

Pelo MENU DE CONTEXTO da entrada na Block list. São três passos:

  1. o nick do reseter é registrado na Block list (`garantir_reseter_registrado`),
     porque é a única aba onde se digita um nome arbitrário e ele passa a existir
     como entrada selecionável, mesmo com o jogador do outro lado do mapa;
  2. clique com o botão DIREITO na linha do nick;
  3. abre um menu de contexto e nele se clica em **Team up**.

NÃO EXISTE CONVITE POR TEXTO NESTE JOGO. O `/invite <nick>` que este arquivo usava
não funciona -- não é um comando do cliente. Toda a construção em volta dele era
elaborada e inútil: fechar as janelas antes de digitar para o texto não cair no
campo de nick, o comentário explicando que o cliente responde "Your invitation
sent out", as duas tentativas. Nada disso enviava convite nenhum, e era a
explicação inteira para "a conta de reset não está funcionando" -- não havia
convite para aceitar.

O menu de contexto acompanha o CURSOR, então "Team up" fica num deslocamento fixo
a partir do ponto onde o botão direito foi clicado, e não numa coordenada absoluta
da tela. Ver `DESLOCAMENTO_TEAM_UP`.

COMO O CONVITE É ACEITO

Pela conta de reset, e sem ler nada da tela. As duas contas rodam NO MESMO
PROCESSO: quem convida ANUNCIA internamente, e quem foi convidado clica no Ok na
coordenada medida (437,335). Isso funciona mesmo quando a captura de imagem está
indisponível -- que é o normal em cliente DirectX fora de primeiro plano, e era
justamente por isso que a conta de reset não clicava em nada.

COMO SE SAI DO TIME

Dois cliques medidos: botão DIREITO no retrato em (44,48), depois "Leave the
team" em (92,97). Comando de chat não serve: o cliente responde "You speak too
fast" e o texto aparece para os outros jogadores. E só depois de ENTRAR na cave:
a instância nova nasce no instante da entrada, e sair do time antes disso
desperdiçaria o reset.
"""
from __future__ import annotations

import time
from pathlib import Path

from ..core import diario, espera
from ..core.client_gate import USE_FAUSTO_LOGIC, get_gate
from ..core.coords import ANCHOR_THRESHOLD, BLOCK_ENTRY_REGION, TEMPLATE_ANCHORS
from ..core.vision import (
    LearnedCrops,
    altura_da_mudanca,
    capture_window,
    find_template,
    find_texto,
    melhor_casamento,
    regiao_sem_texto,
)
from ..core.vision.templates import mascara_de_texto
from . import convite_pelo_jogo

# REEXPORTA o lado de quem ACEITA, que saiu daqui em 30/09/2026 (E9): quem
# importava de `team` segue igual. Ver `bot/aceitador_de_convite.py`.
from .aceitador_de_convite import INVITE_TEMPLATE as INVITE_TEMPLATE
from .aceitador_de_convite import INVITE_TEXT_TEMPLATE as INVITE_TEXT_TEMPLATE
from .aceitador_de_convite import INVITE_THRESHOLD as INVITE_THRESHOLD
from .aceitador_de_convite import MAX_CLIQUES_DE_ACEITE as MAX_CLIQUES_DE_ACEITE
from .aceitador_de_convite import (
    PROCURAR_O_CONVITE_LEGADO as PROCURAR_O_CONVITE_LEGADO,
)
from .aceitador_de_convite import InviteAcceptor as InviteAcceptor
from .context import BotContext
from .mural import aceite_pendente, anunciar_convite, consumir_aceite

MENU_LEAVE_TEMPLATE = "menu_leave_team.png"
# Sair do time pelo jogo (`_sair_pelo_jogo`); o menu do retrato fica de reserva.
SAIR_DO_TIME_PELO_JOGO = True   # medido 05/12/2026: uiTeamHaveTeam true -> false

# Semelhança a partir da qual um recorte aprendido é considerado o mesmo texto.
#
# ARMADILHA DE COLISÃO (HOTFIX 21/09/2026): nomes como 'WizzOfBlazes' e
# 'WizzOfBlazes5' diferem apenas num caractere -- na mesma fonte e na mesma
# posição isso representa ~5-8% dos pixels. Com 0.90 ambos casavam com o
# recorte aprendido do mais curto: `score('WizzOfBlazes') >= 0.90` era `True`
# mesmo com 'WizzOfBlazes5' na linha, o sistema concluía "já está registrado"
# e pulava o re-registro -- o convite saía para o nick errado.
#
# 0.97 exige divergência de apenas 3%, o que distingue qualquer par de nicks
# que diferem em ≥1 caractere alfanumérico na fonte do jogo (medido: a
# diferença de um dígito muda ~10% dos pixels no recorte).
SEMELHANCA_MINIMA = 0.97

# Janelas TRANSLÚCIDAS, achadas pelo texto (`vision.find_texto`, 13/10/2026).
GRUPOS_TRANSLUCIDOS = frozenset({"block_input"})
# A MESMA janela com a fonte SEM SUAVIZAÇÃO (PC do amigo, 1280x689, 18/10/2026):
# o texto vem branco e de traço grosso, e o modelo de fábrica (texto suavizado,
# cinza) dava 0,667 com a caixa aberta -- o bot não digitava e o F de fechar a
# lista caía no campo. Recortado do quadro dele no mesmo ponto do de fábrica,
# então os deslocamentos valem igual: 1,000 com a caixa, 0,348 sem. Dilatar a
# máscara chegava a 0,803 e levava o "sem caixa" a 0,501 -- reprovado.
# O modelo extra mora em `vision.VARIANTES_DE_FONTE` desde 19/10/2026 (era
# `MODELOS_A_MAIS` aqui): todas as janelas do time pegam variante de fonte.
# TETO da pergunta "a caixa de digitar o nick abriu?" depois do clique em
# Block. Era 0,5 s fixos e uma olhada só; a caixa que chegava depois disso
# fazia o bot clicar de novo e abrir a segunda (13/10/2026).
TETO_DA_CAIXA_DO_NICK = 1.5
PASSO_DA_CAIXA_DO_NICK = 0.1

# TETOS da lista de amigos: eram 0,6 s e 0,45 s cegos, e uma olhada só. Logo depois
# do teleporte o PC do Bob ainda desenha o mapa antigo: "aba Block" falhou 344 vezes
# para 290 times (conta01: 1 para 211), ~5 s por falha, e a retentativa com a mesma
# tecla ainda fechava a lista que chegava atrasada. O caminho feliz fica mais rápido.
TETO_DA_LISTA_ABRIR = 3.0
TETO_DA_ABA_BLOCK = 1.5
PASSO_DA_LISTA_DE_AMIGOS = 0.15
TETO_DA_LISTA_FECHAR = 0.4
PASSO_DA_LISTA_FECHAR = 0.05

# A LINHA DA BLOCK LIST SÓ VALE ASSENTADA (02/11/2026). Ao abrir, a linha vem destacada
# em azul por um instante: 0,65 na comparação com o nick certo, e o bot apagava a conta
# certa. Depois de digitar o nick, um tooltip pode cobrir a linha: o recorte de 'Igni002'
# foi gravado com "...attacked or move." e zero pixels do nick, e a run seguinte apagava
# de novo, num círculo. Sem destaque a mesma linha dá 0,98-1,00, contra no máximo 0,79 da
# outra conta. Sai no instante em que confere; o teto só é pago com nick diferente.
TETO_DA_LINHA_ASSENTAR = 1.5
PASSO_DA_LINHA_ASSENTAR = 0.1

# Item "Team up" do menu de contexto da entrada na lista.
MENU_TEAM_UP_TEMPLATE = "menu_team_up.png"

# Deslocamento do "Team up" a partir do ponto do CLIQUE DIREITO.
#
# Deslocamento, e não coordenada absoluta: o menu de contexto nasce no cursor, e a
# linha do nick muda de lugar conforme a janela. Amarrar isso a um ponto fixo da
# tela erraria assim que a lista mudasse de posição.
#
# Medido no print do menu aberto sobre a entrada da Block list. Os itens têm passo
# de ~21 px, e QUANTOS itens vêm depende da DISTÂNCIA até o convidado (medido
# pelo usuário em 16/09/2026): perto dele o cliente acrescenta as opções que só
# existem com o personagem à vista, e "Team up" desce três linhas.
#
#     LONGE, 7 itens             PERTO, 12 itens
#     +13  [nick]                +13  [nick]
#     +33  Copy Name             +33  Follow
#     +54  ---------             +54  Copy Name
#     +75  Team up        <--    +75  View Equipment
#     +96  Whisper               +96  ---------
#     +117 Add Foe               +117 Trade
#     +138 Recruit Apprentice    +138 Team up          <--
#                                +159 Duel ... +243 Recruit Apprentice
#
# O BC convida a conta de reset, do outro lado do mapa; o APP convida quem está
# ao lado. Este deslocamento é o do menu CURTO -- no longo ele cai em "View
# Equipment": abre a janela de equipamento e convite nenhum sai.
DESLOCAMENTO_TEAM_UP = (32, 75)

# QUAL DOS DOIS MENUS VEIO se mede na hora, pela ALTURA da caixa que apareceu
# (`altura_da_mudanca`): não existe recorte do menu em disco, e uma caixa opaca
# sobre a cena 3D muda toda linha que cobre. A régua começa 8 px abaixo do
# clique -- dentro do cabeçalho, já opaco -- e acima de 200 px a caixa é o menu
# longo (150 px e 250 px medidos; o limiar fica no meio).
#
# TODO "NÃO SEI" FICA NO CURTO: sem quadro, recorte fora da tela, ou régua que
# bateu no fim sem nunca parar (isso é a cena se mexendo, não menu). Errar para
# o curto é o lado barato -- "View Equipment" abre uma janela que o
# `_fechar_janelas` seguinte fecha. Errar para o longo no menu curto cairia em
# "Recruit Apprentice", um pedido de aprendiz para a outra conta.
LINHAS_A_MAIS_QUANDO_PERTO = 3
ALTURA_DA_LINHA_DO_MENU = 21
INICIO_DA_MEDIDA_DO_MENU = 8
LARGURA_DA_MEDIDA_DO_MENU = 40
ALTURA_MAXIMA_DO_MENU = 300
ALTURA_DO_MENU_LONGO = 200

# Tempo para o menu de contexto aparecer depois do clique direito.
ESPERA_DO_MENU = 0.35

# Quanto esperar a outra conta aceitar. Ela recebe o anúncio interno e clica no
# Ok em ~2 s; 4 s (era 8 antes do halvamento; forma em p50 0,2 s, máx 0,9 s,
# n=332 em 28-29/09) cobre com folga, e esperar mais só atrasaria a porta.
ESPERA_PELA_RESPOSTA = 4.0

# De quanto em quanto tempo conferir se o time já formou.
#
# 0,1 s, e não 1 s. A conta de reset aceita de primeira quase sempre, e com o
# passo de um segundo o convite aceito no primeiro instante ainda custava um
# segundo cheio parado na porta da cave. Ler o time é uma leitura de memória --
# conferir dez vezes por segundo não pesa.
PASSO_DA_ESPERA_DO_TIME = 0.1

# Quantas linhas da lista limpar antes de desistir.
MAX_ENTRADAS = 12




class TeamService:
    """Monta e desfaz time para forçar o reset da cave."""

    # A ÚLTIMA SAÍDA DE TIME FALHOU? (S11-04 da auditoria, 30/09/2026.) Se o
    # 'Leave the team' não pegou, o time que está aí é o da run ANTERIOR, e
    # reusá-lo é entrar na mesma instância, com os bosses mortos. De CLASSE de
    # propósito: vários testes montam o serviço por `__new__`.
    _saida_falhou = False

    def __init__(self, ctx: BotContext, nick_do_reset=None) -> None:
        self.ctx = ctx
        # QUEM CONVIDAR, injetado por quem construiu.
        #
        # ERA `ctx.settings.bc.reset_nick` LIDO AQUI DENTRO, e isso deixou a HH
        # sem time: o usuário configurou o campo da HH, o do BC estava vazio, e
        # `montar_time` devolvia False na primeira linha -- a rotina caía em
        # RECUPERAR, em laço, para sempre. Medido em 03/09/2026.
        #
        # OS DOIS CAMPOS VIRARAM UM (`settings.reset_nick`, escopo do
        # personagem) em 08/09/2026, e a injeção continua aqui de propósito:
        # ela é o que permite a uma cave futura ter reseter próprio sem mexer
        # neste arquivo.
        #
        # `None` = o do personagem, que agora é o único que existe.
        self._nick_do_reset = nick_do_reset
        self.aprendidos = LearnedCrops(ctx.templates.folder / "aprendidos")
        # Nick que foi efetivamente registrado na Block list NESTA sessão.
        #
        # HOTFIX 21/09/2026 (colisão de nomes): a verificação visual
        # (`_primeira_entrada_e`) pode retornar True para nicks parecidos, como
        # 'WizzOfBlazes' e 'WizzOfBlazes4', mesmo com SEMELHANCA_MINIMA elevado.
        # Este campo garante que, se o nick solicitado é DIFERENTE do que foi
        # registrado aqui, o cache visual é ignorado e o re-registro é forçado.
        self._nick_registrado_na_blocklist: str | None = None

    def nick_do_reset(self) -> str:
        """O nick da conta que reseta a cave que está rodando."""
        if self._nick_do_reset is not None:
            return str(self._nick_do_reset() or "").strip()
        return self.ctx.settings.reset_nick.strip()

    # -- utilidades --------------------------------------------------------

    def _pontos(self, grupo: str, quadro=None) -> dict[str, tuple[int, int]] | None:
        """Localiza uma janela por imagem e devolve os pontos dela."""
        nome_template, deslocamentos = TEMPLATE_ANCHORS[grupo]
        modelos = self.ctx.templates.variantes(nome_template)
        if not modelos:
            return None
        if quadro is None:
            quadro = capture_window(self.ctx.hwnd)
        if quadro is None:
            return None
        # A caixa de digitar o nick é TRANSLÚCIDA: compara só o texto
        # (`vision.find_texto`, 13/10/2026 -- em cinza dava 0,774 com ela aberta).
        procurar = find_texto if grupo in GRUPOS_TRANSLUCIDOS else find_template
        for template in modelos:
            base = procurar(quadro, template, threshold=ANCHOR_THRESHOLD)
            if base is not None:
                return {n: (base[0] + dx, base[1] + dy)
                        for n, (dx, dy) in deslocamentos.items()}
        return None

    # NÃO existe `_send_chat`. Ela servia a um só propósito -- mandar
    # `/invite <nick>` -- e esse comando não existe no jogo. Manter um utilitário
    # de chat aqui só convidaria a reinventar o caminho que não funciona. Sair do
    # time também não usa chat, por outro motivo: o cliente responde "You speak
    # too fast" e o texto fica visível para os outros jogadores.

    def team_size(self) -> int | None:
        """Membros no time, pela memória. `tamanho_do_time()` PRIMEIRO.

        `memory.team_size()` é a antiga, e a docstring dela avisa: *"ESTA
        LEITURA NUNCA RESPONDEU neste cliente"*. `tamanho_do_time()` lê pelo
        ponteiro rebaseado (`ADDR_TEAM`, o +0x60) e foi provada em seis
        clientes. Medido em 361 convites: 98,6% contra 29%.

        A ANTIGA FICA COMO RESERVA -- este é o único lugar que a chama. Ver
        `docs/decisoes/reset-de-time.md`.
        """
        tamanho = self.ctx.memory.tamanho_do_time()
        if tamanho is not None:
            return tamanho
        return self.ctx.memory.team_size()

    def _time_pelo_jogo(self) -> bool | None:
        """Time formado, pelo jogo: `uiTeamHaveTeam()` pelo ClientGate.

        É a SEGUNDA via, não a primeira: a memória responde a mesma pergunta com um
        número exato. Isto serve para quando a memória não responde -- e aí a
        alternativa era o bot concluir "não entrou no time" e reconvidar para
        sempre, com o companheiro já do lado.

        Até 12/12/2026 esta via era o painel de membro na tela
        (`state_team_member.png`), mas o arquivo nunca existiu e ela devolvia
        `None` sempre. `uiTeamHaveTeam` foi medido em 05/12/2026 (true -> false
        no leave, ver `SAIR_DO_TIME_PELO_JOGO`). None = sem leitura.
        """
        ctx = self.ctx
        gate, _erro = get_gate(ctx.pid) if USE_FAUSTO_LOGIC else (None, None)
        if gate is None:
            return None
        valor, _erro = gate.lua_value("uiTeamHaveTeam()", ctx=ctx)
        return {"true": True, "false": False}.get(valor or "")

    @property
    def estado_do_time(self) -> bool | None:
        """Estou em time? `None` quando NÃO DÁ PARA SABER.

        Existe porque `in_team` achata "não estou" e "não consegui ler" no mesmo
        `False`, e essa confusão custou caro: `sair_do_time` começava com
        `if not self.in_team: return True` e SAÍA SEM CLICAR quando a leitura de
        time falhava. Do lado de fora parecia que as coordenadas estavam erradas;
        na verdade nenhum clique chegava a ser enviado.
        """
        tamanho = self.team_size()
        if tamanho is not None:
            return tamanho > 1
        return self._time_pelo_jogo()

    @property
    def in_team(self) -> bool:
        """Estou em time? Memória primeiro, o jogo (`uiTeamHaveTeam`) como reserva."""
        tamanho = self.team_size()
        if tamanho is not None:
            return tamanho > 1

        # Memória ilegível. Antes esta situação devolvia False direto, o que fazia
        # o bot reconvidar indefinidamente estando já em time.
        pelo_jogo = self._time_pelo_jogo()
        if pelo_jogo is not None:
            self.ctx.log.info(
                "Sem leitura de time na memória; o jogo diz que %s em time",
                "ESTOU" if pelo_jogo else "NÃO estou",
            )
            return pelo_jogo
        return False

    @staticmethod
    def _regiao(ponto: tuple[int, int],
                caixa: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        dx, dy, w, h = caixa
        return (ponto[0] + dx, ponto[1] + dy, w, h)

    # -- janela de amigos --------------------------------------------------

    def _abrir_lista(self) -> dict[str, tuple[int, int]] | None:
        """Abre a lista de amigos e vai para a aba Block."""
        ctx = self.ctx
        tecla = ctx.settings.keys.friend_list
        if not tecla:
            ctx.log.warning("Sem tecla de lista de amigos configurada")
            return None

        # Caixa do nick de uma tentativa anterior, PRIMEIRO: a tecla da lista é
        # uma LETRA -- cairia no campo dela (o "fff" do PC do amigo,
        # 18/10/2026). E a variante sem suavização do título da lista casa
        # 0,835 MESMO com a caixa por cima (19/10/2026): olhar a lista antes
        # devolveria a lista com a caixa aberta. Cancela e pergunta até a
        # lista voltar.
        quadro = capture_window(ctx.hwnd)
        dialogo = self._pontos("block_input", quadro=quadro)
        if dialogo:
            ctx.click(dialogo["cancel"])
            achado: dict = {}

            def lista_de_volta() -> bool:
                # A caixa SUMIU e a lista está na tela -- o título casa por
                # baixo da caixa com a variante sem suavização.
                agora = capture_window(ctx.hwnd)
                achado["lista"] = (None if self._pontos("block_input", quadro=agora)
                                   else self._pontos("block_list", quadro=agora))
                return achado["lista"] is not None

            espera.ate(lista_de_volta, ctx=ctx, teto=TETO_DA_CAIXA_DO_NICK,
                       passo=PASSO_DA_CAIXA_DO_NICK, o_que="caixa_do_nick_fechou")
            if achado.get("lista") is None:
                ctx.log.warning("A caixa do nick não fechou; não aperto a tecla "
                                "da lista com ela aberta")
            return achado.get("lista")

        # Já pode estar na aba Block de uma run anterior.
        pontos = self._pontos("block_list", quadro=quadro)
        if pontos:
            return pontos

        ctx.press(tecla)
        # O jogo guarda a ÚLTIMA ABA usada (Friends, Foe ou Block) e reabre nela: depois
        # da 1ª ida à Block List vem direto lá, e o título "Friend List" nunca aparece.
        # Esperar só por ele gastava os 3 s inteiros a cada run (02/11/2026: 3,22 s x
        # 0,63 s), e na aba Foe nada era reconhecido.
        achado: dict = {}

        def abriu() -> bool:
            quadro = capture_window(ctx.hwnd)
            achado["block"] = self._pontos("block_list", quadro=quadro)
            achado["outra"] = None if achado["block"] else self._outra_aba(quadro)
            return bool(achado["block"] or achado["outra"])

        espera.ate(abriu, ctx=ctx, teto=TETO_DA_LISTA_ABRIR,
                   passo=PASSO_DA_LISTA_DE_AMIGOS, o_que="janela_lista_de_amigos")
        if achado.get("block"):
            return achado["block"]
        pontos = achado.get("outra")
        if pontos:
            ctx.click(pontos["aba_block"])
            self._esperar_os_pontos("block_list", TETO_DA_ABA_BLOCK)
        else:
            # O título "Friend List" não tem variante de fonte ainda: o quadro
            # que falhou É o modelo que falta (19/10/2026).
            self._guardar_quadro_uma_vez("lista-de-amigos-nao-vista")

        pontos = self._pontos("block_list")
        if pontos is None:
            ctx.log.warning("Não localizei a aba Block da lista de amigos")
            self._guardar_quadro_uma_vez("aba-block-nao-vista")
        return pontos

    def _outra_aba(self, quadro=None) -> dict | None:
        """A janela de amizade aberta em Friends ou em Foe. Pontos, ou None."""
        return (self._pontos("friend_list", quadro=quadro)
                or self._pontos("foe_list", quadro=quadro))

    def _esperar_os_pontos(self, nome: str, teto: float) -> dict | None:
        """Pergunta até a janela `nome` aparecer. O último achado, ou None."""
        achado: dict = {}

        def apareceu() -> bool:
            achado["pontos"] = self._pontos(nome)
            return achado["pontos"] is not None

        espera.ate(apareceu, ctx=self.ctx, teto=teto,
                   passo=PASSO_DA_LISTA_DE_AMIGOS, o_que=f"janela_{nome}")
        return achado.get("pontos")

    def _guardar_quadro_uma_vez(self, motivo: str) -> None:
        """Grava o quadro atual em `logs/avisos/`, UMA vez por motivo por
        serviço: instrumento para recortar a variante de fonte que falta."""
        vistos = self.__dict__.setdefault("_quadros_guardados", set())
        if motivo in vistos:
            return
        vistos.add(motivo)
        quadro = capture_window(self.ctx.hwnd)
        if quadro is None:
            return
        import cv2
        arquivo = (Path("logs") / "avisos" / f"{time.strftime('%Y%m%d-%H%M%S')}"
                   f"-{self.ctx.account_login}-{motivo}.png")
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        if cv2.imwrite(str(arquivo), quadro):
            self.ctx.log.info("Quadro guardado em %s", arquivo)

    def _fechar_janelas(self, tentativas: int = 3) -> bool:
        """Fecha a caixa de nick e a lista de amigos, CONFIRMANDO que fecharam.

        Chamado DEPOIS de acionar o "Team up": os cliques da entrada da cave vêm
        em seguida e são posicionais na cena 3D, então uma janela de lista aberta
        na frente engole o clique no NPC.

        Confirmar o fechamento por imagem, e não só apertar a tecla, é o que
        distingue "fechei" de "achei que fechei" -- a tecla da lista alterna, e
        apertá-la com a lista já fechada a REABRE.
        """
        ctx = self.ctx
        tecla = ctx.settings.keys.friend_list

        for _ in range(tentativas):
            ctx.raise_if_stopped()
            quadro = capture_window(ctx.hwnd)

            dialogo = self._pontos("block_input", quadro=quadro)
            if dialogo:
                ctx.click(dialogo["cancel"])
                ctx.tick(0.35)
                continue

            lista = (self._pontos("block_list", quadro=quadro)
                     or self._outra_aba(quadro))
            if lista:
                if tecla:
                    ctx.press(tecla)
                # Pergunta: fechou? Era 0,4 s fixos a cada run (02/11/2026).
                espera.ate(lambda: (self._pontos("block_list") is None
                                    and self._outra_aba() is None),
                           ctx=ctx, teto=TETO_DA_LISTA_FECHAR,
                           passo=PASSO_DA_LISTA_FECHAR, o_que="janela_lista_fechou")
                continue

            if quadro is None:
                # Sem captura não há como confirmar. Fecha às cegas pela tecla e
                # aceita, porque insistir num laço cego não melhora nada.
                if tecla:
                    ctx.press(tecla)
                    ctx.tick(0.3)
                return False
            return True

        ctx.log.warning("A janela de amigos não confirmou fechamento")
        return False

    def _limpar_lista(self, pontos: dict[str, tuple[int, int]]) -> None:
        """Remove todas as entradas da Block list.

        Clica sempre na PRIMEIRA linha: ao remover uma entrada, as de baixo
        sobem. É a mesma lógica da venda -- clicar na mesma posição drena a
        lista inteira sem precisar saber quantas entradas existem.

        Para de remover quando a primeira linha fica lisa, ou seja, quando a
        lista esvaziou. Antes eram sempre 12 passadas, e as sobrando clicavam
        num Remove sem seleção.
        """
        ctx = self.ctx
        ctx.log.info("Limpando a Block list")
        regiao = self._regiao(pontos["primeira_entrada"], BLOCK_ENTRY_REGION)

        for volta in range(MAX_ENTRADAS):
            ctx.raise_if_stopped()
            quadro = capture_window(ctx.hwnd)
            if quadro is not None and regiao_sem_texto(quadro, regiao):
                if volta:
                    ctx.log.info("Block list vazia depois de %s remoção(ões)", volta)
                return
            ctx.click(pontos["primeira_entrada"])
            ctx.tick(0.15)
            ctx.click(pontos["botao_remove"])
            ctx.tick(0.25)
            # Caixa de confirmação, se houver.
            if ctx.memory.modal_open():
                ctx.click(ctx.coords.confirm_ok)
                ctx.tick(0.2)

    def _adicionar_nick(self, pontos: dict[str, tuple[int, int]], nick: str) -> bool:
        """Adiciona um nick à Block list pelo botão Block.

        No campo vai SÓ O NICK. Nada de comando, nada de prefixo: a caixinha é um
        campo de nome, e qualquer outra coisa ali registra uma entrada inútil.
        """
        ctx = self.ctx
        ctx.log.info("Registrando '%s' na Block list", nick)
        # Cada clique em "Block" abre UMA caixa nova (usuário, 13/10/2026: duas
        # empilhadas, e o nick ia para a de trás). Caixa já aberta = usa ela.
        antes = capture_window(ctx.hwnd)
        dialogo = self._pontos("block_input", quadro=antes)
        if dialogo is None:
            ctx.click(pontos["botao_block"])
            achado: dict = {}

            def caixa_na_tela() -> bool:
                achado["caixa"] = self._pontos("block_input")
                return achado["caixa"] is not None

            espera.ate(caixa_na_tela, ctx=ctx, teto=TETO_DA_CAIXA_DO_NICK,
                       passo=PASSO_DA_CAIXA_DO_NICK, o_que="caixa_do_nick")
            dialogo = achado.get("caixa")
        if dialogo is None:
            ctx.log.warning("A caixa de digitar o nick não apareceu")
            self._guardar_a_caixa_nao_vista(antes)
            return False

        ctx.click(dialogo["campo_nick"])
        ctx.tick(0.2)
        ctx.input.clear_field(24)
        ctx.tick(0.1)
        ctx.input.type_text(nick)
        ctx.tick(0.2)
        ctx.click(dialogo["ok"])
        ctx.tick(0.6)
        return True

    def _guardar_a_caixa_nao_vista(self, antes) -> None:
        """SÓ MEDE: score da caixa do nick e os quadros de antes/depois do Block.

        No PC do amigo, em 1024x768 (18/10/2026), a caixa abria e o
        `find_texto` não a via -- e o vídeo de celular não serve para medir.
        O score separa "quase" (fundo/brilho, limiar) de "nada" (outra caixa),
        e os dois quadros dão o deslocamento lista -> caixa no cliente dele.
        Uma vez por serviço: é instrumento, não registro de rotina.
        """
        ctx = self.ctx
        depois = capture_window(ctx.hwnd)
        medidas = []
        for nome, modelo in enumerate(
                ctx.templates.variantes(TEMPLATE_ANCHORS["block_input"][0])):
            if depois is not None:
                medidas.append((melhor_casamento(mascara_de_texto(depois),
                                                 mascara_de_texto(modelo),
                                                 colorido=True) or 0.0,
                                f"variante {nome}"))
        score, nome = max(medidas) if medidas else (None, "?")
        ctx.log.info("Caixa do nick: melhor score do texto %s com %s (limiar %.2f)",
                     "?" if score is None else f"{score:.3f}", nome, ANCHOR_THRESHOLD)
        if getattr(self, "_caixa_nao_vista_guardada", False):
            return
        self._caixa_nao_vista_guardada = True
        import cv2
        base = (Path("logs") / "avisos"
                / f"{time.strftime('%Y%m%d-%H%M%S')}-{ctx.account_login}-caixa-do-nick")
        base.parent.mkdir(parents=True, exist_ok=True)
        for nome, quadro in (("antes", antes), ("depois", depois)):
            if quadro is not None and cv2.imwrite(f"{base}-{nome}.png", quadro):
                ctx.log.info("Quadro %s do Block em %s-%s.png", nome, base, nome)

    def _primeira_entrada_e(self, pontos: dict[str, tuple[int, int]],
                            nick: str) -> bool | None:
        """A primeira linha da Block list já é este nick?

        True  = é ele, não precisa mexer em nada.
        False = tem outra coisa ali (ou a lista está vazia).
        None  = não foi possível decidir (sem captura, ou nunca aprendi o
                recorte deste nick) -- e aí quem chama refaz o registro, que é a
                ação segura.

        GUARDA DO CACHE DE NICK (HOTFIX 21/09/2026): se o nick solicitado difere
        do que foi registrado nesta sessão (`_nick_registrado_na_blocklist`), a
        função retorna False imediatamente, forçando o re-registro. Isso impede
        que o recorte visual de 'WizzOfBlazes' case com a linha 'WizzOfBlazes5'
        -- mesmo com SEMELHANCA_MINIMA alto, o match visual nunca é acionado
        quando o nick mudou.
        """
        ctx = self.ctx

        # GUARDA PRIMÁRIA: nick diferente do registrado = re-registro obrigatório.
        # Verificação de string exata (case-insensitive) ANTES de qualquer imagem.
        nick_limpo = nick.strip()
        registrado = (self._nick_registrado_na_blocklist or "").strip()
        # Só com um nick REGISTRADO e diferente (13/10/2026): sem registro (o
        # serviço foi recriado entre runs) a imagem decide -- a comparação pelo
        # texto separa nicks parecidos (WizzOfBlazes x WizzOfBlazes5 ~0,25;
        # WizzOfBlazes2/4/5 até 0,94, limiar 0,97). Antes, a 2ª run removia e
        # re-adicionava o nick que já estava lá.
        if registrado and registrado.lower() != nick_limpo.lower():
            ctx.log.info(
                "Block list: nick solicitado '%s' difere do registrado '%s'; "
                "forçando re-registro sem usar comparação visual.",
                nick_limpo, registrado or "(nenhum)",
            )
            return False

        regiao = self._regiao(pontos["primeira_entrada"], BLOCK_ENTRY_REGION)
        lido: dict = {}

        def conferiu() -> bool:
            lido["quadro"] = capture_window(ctx.hwnd)
            lido["score"] = self.aprendidos.score(f"block_{nick_limpo}", lido["quadro"], regiao)
            return lido["quadro"] is None or lido["score"] is None or lido["score"] >= SEMELHANCA_MINIMA

        espera.ate(conferiu, ctx=ctx, teto=TETO_DA_LINHA_ASSENTAR,
                   passo=PASSO_DA_LINHA_ASSENTAR, o_que="linha_da_block_list")
        quadro, score = lido["quadro"], lido["score"]
        if quadro is None:
            return None

        if regiao_sem_texto(quadro, regiao):
            ctx.log.info("Block list está vazia")
            return False

        if score is None:
            ctx.log.debug("Ainda não conheço o recorte de '%s' na Block list",
                          nick_limpo)
            return None
        confere = score >= SEMELHANCA_MINIMA
        ctx.log.info(
            "Primeira linha da Block list %s '%s' (semelhança %.2f, limiar %.2f)",
            "é" if confere else "NÃO é", nick_limpo, score, SEMELHANCA_MINIMA,
        )
        return confere

    def garantir_reseter_registrado(self, nick: str) -> bool:
        """Deixa a Block list com o nick do reseter na primeira linha.

        Só remove se o que está lá não for ele -- é o que o fluxo pede e o que
        evita mexer numa janela modal sem necessidade.
        """
        ctx = self.ctx
        pontos = self._abrir_lista()
        if pontos is None:
            return False

        ja_esta = self._primeira_entrada_e(pontos, nick)
        if ja_esta is True:
            ctx.log.info("'%s' já está na Block list; nada a remover", nick)
            return True

        if ja_esta is False:
            self._limpar_lista(pontos)
            pontos = self._pontos("block_list") or pontos
        else:
            # Não deu para reconhecer. Limpar e registrar de novo é idempotente e
            # deixa a lista no estado esperado de qualquer maneira.
            self._limpar_lista(pontos)
            pontos = self._pontos("block_list") or pontos

        if not self._adicionar_nick(pontos, nick):
            return False

        # Registra o nick que acabou de ser escrito -- ANTES de aprender a imagem.
        # É este valor que a guarda primária de `_primeira_entrada_e` usa para
        # decidir se o re-registro é obrigatório, por comparação de string exata.
        nick_limpo = nick.strip()
        self._nick_registrado_na_blocklist = nick_limpo

        # Aprende o recorte da linha recém-escrita: é o único momento em que o
        # bot SABE o que está ali, porque acabou de digitar.
        pontos = self._pontos("block_list") or pontos
        regiao = self._regiao(pontos["primeira_entrada"], BLOCK_ENTRY_REGION)
        lido: dict = {}

        def assentou() -> bool:
            # Caixa fechada e a linha igual em 2 leituras seguidas: ver `TETO_DA_LINHA_ASSENTAR`.
            quadro = capture_window(ctx.hwnd)
            anterior, lido["quadro"], lido["mascara"] = lido.get("mascara"), quadro, None
            if (quadro is None or regiao_sem_texto(quadro, regiao)
                    or self._pontos("block_input", quadro=quadro)):
                return False
            x, y, w, h = regiao
            lido["mascara"] = mascara_de_texto(quadro[y:y + h, x:x + w])
            # bool(): `espera.ate` testa `is True`, e numpy.bool_ nunca confirmaria.
            return anterior is not None and bool((anterior == lido["mascara"]).all())

        if not espera.ate(assentou, ctx=ctx, teto=TETO_DA_LINHA_ASSENTAR,
                          passo=PASSO_DA_LINHA_ASSENTAR, o_que="linha_digitada"):
            # Melhor não aprender que gravar lixo: o recorte velho fica até a próxima vez.
            ctx.log.warning("A linha de '%s' não assentou; não guardo o recorte dela", nick_limpo)
        elif self.aprendidos.save(f"block_{nick_limpo}", lido["quadro"], regiao):
            ctx.log.info(
                "Guardei como '%s' é escrito na Block list — nas próximas runs "
                "eu reconheço e não removo nada", nick_limpo,
            )
        return True

    # -- ciclo de reset ----------------------------------------------------

    def _achar_team_up(
        self, ponto_do_clique: tuple[int, int], antes=None
    ) -> tuple[tuple[int, int], str]:
        """Onde clicar para acionar o "Team up". Devolve (ponto, como achei).

        Imagem primeiro, deslocamento como reserva -- é o mesmo critério do
        "Leave the team": template é mais forte que coordenada, porque não depende
        de o menu ter exatamente os itens que estavam no print.

        O deslocamento não é um só: ele DESCE quando o menu vem longo, que é o
        caso do convidado perto. `antes` é o quadro de ANTES do clique direito, e
        é comparando com o de agora que se mede a caixa -- ver
        `DESLOCAMENTO_TEAM_UP`.
        """
        ctx = self.ctx
        quadro = capture_window(ctx.hwnd)
        template = ctx.templates.load(MENU_TEAM_UP_TEMPLATE)
        x, y = ponto_do_clique
        # SÓ DENTRO DO MENU (07/11/2026): o recorte casa 0,778 na aba "Team" do
        # chat (limiar 0,80) -- perto demais para valer a tela inteira.
        if template is not None and quadro is not None:
            achado = find_template(quadro, template, threshold=ANCHOR_THRESHOLD)
            if achado is not None and 0 <= achado[0] - x <= 200 and 0 <= achado[1] - y <= 270:
                return achado, "template do item"
        dx, dy = DESLOCAMENTO_TEAM_UP
        alto = altura_da_mudanca(
            antes, quadro, x + dx, y + INICIO_DA_MEDIDA_DO_MENU,
            LARGURA_DA_MEDIDA_DO_MENU, ALTURA_MAXIMA_DO_MENU)
        if ALTURA_DO_MENU_LONGO <= alto < ALTURA_MAXIMA_DO_MENU:
            dy += LINHAS_A_MAIS_QUANDO_PERTO * ALTURA_DA_LINHA_DO_MENU
            return (x + dx, y + dy), f"menu longo ({alto}px): o convidado está perto"
        return (x + dx, y + dy), f"deslocamento medido (caixa de {alto}px)"

    def _enviar_convite(self, nick: str) -> bool:
        """Envia o convite pelo MENU DE CONTEXTO da entrada na Block list.

        É o ÚNICO caminho -- não existe convite por texto neste jogo.

            1. o nick tem que estar na lista, senão não há linha para clicar
            2. clique DIREITO na linha dele
            3. clique em "Team up" no menu que aparece

        O passo 1 reaproveita exatamente o mesmo reconhecimento que já garantia o
        registro do reseter: a linha é `primeira_entrada` da janela localizada por
        imagem. Ou seja, achar ONDE está o nick não é código novo -- é a mesma
        informação que já era usada para decidir se precisava registrar.
        """
        ctx = self.ctx
        if convite_pelo_jogo.convidar(ctx, nick):   # memória primeiro; o menu é a reserva
            return True
        if not self.garantir_reseter_registrado(nick):
            ctx.log.warning(
                "Não consegui deixar '%s' na Block list; sem a linha dele não há "
                "onde clicar com o botão direito", nick,
            )
            return False

        # Relocaliza a janela: o registro pode ter fechado e reaberto coisas. O
        # quadro fica guardado porque ele é o "antes" da régua do menu.
        antes = capture_window(ctx.hwnd)
        pontos = self._pontos("block_list", antes)
        if pontos is None:
            ctx.log.warning(
                "Não localizei a Block list para abrir o menu de '%s'", nick)
            return False

        linha = pontos["primeira_entrada"]
        ctx.log.info("Abrindo o menu de contexto de '%s' na linha %s", nick, linha)
        ctx.right_click(linha)
        ctx.tick(ESPERA_DO_MENU)

        alvo, origem = self._achar_team_up(linha, antes)
        ctx.log.info("Clicando em 'Team up' em %s [%s]", alvo, origem)
        ctx.click(alvo)
        ctx.tick(0.5)

        # Fecha a lista: deixá-la aberta atrapalha os cliques da entrada da cave,
        # que vêm em seguida e são posicionais na cena 3D.
        self._fechar_janelas()
        return True

    def montar_time(self) -> bool:
        """Monta o time com a conta de reset. Chamado NA ENTRADA da cave.

        RESPONDE SE A CAVE PODE ENTRAR: `True` com o time formado ou sem reseter;
        `False` quando o convite falhou. Campo de nick vazio significa "não usar
        reset de time" -- não existe um interruptor separado, porque ele seria só
        uma forma de errar.

        =================================================================
        O CONVITE É POR MENU DE CONTEXTO, NÃO POR TEXTO
        =================================================================

        Esta função mandava `/invite <nick>` no chat. Esse comando NÃO EXISTE no
        jogo: nada era enviado, e a espera de oito segundos por uma resposta que
        nunca vinha concluía "não entrou no time" em toda run. Era a explicação
        completa para "a conta de reset não está funcionando".

        O caminho que funciona é clicar: botão direito na linha do nick na Block
        list, e "Team up" no menu que aparece (ver `_enviar_convite`).

        E como as duas contas rodam NESTE MESMO PROCESSO, o convite é ANUNCIADO
        internamente: a conta de reset não precisa ler nick nenhum da tela, ela
        recebe o aviso e clica no Ok.
        """
        ctx = self.ctx
        nick = self.nick_do_reset()
        if not nick:
            return True  # sem reseter: nada a montar, a cave entra sem time

        if self.in_team:
            if not self._saida_falhou:
                ctx.log.info("Já estou em time (%s membros); não convido de novo",
                             self.team_size())
                return True
            # O time é o da run ANTERIOR ('Leave the team' falhou): reusá-lo é
            # entrar na mesma instância, com os bosses mortos. Sai antes.
            if not self.sair_do_time():
                return False

        remetente = ctx.char_name or ctx.account.login
        for tentativa in (1, 2):
            ctx.raise_if_stopped()
            ctx.log.info("Convidando '%s' para o time (tentativa %s)",
                         nick, tentativa)
            # Descarta aceite ANTIGO antes de convidar. Sem isto, um aceite que
            # sobrou da run anterior faria esta espera terminar na hora, com o
            # convite novo ainda por aceitar -- e o bot entraria na cave achando
            # que trocou de time.
            consumir_aceite(remetente)
            # Anuncia ANTES de clicar: a outra conta pode ver a caixa no mesmo
            # instante, e um anúncio que chega depois faria ela recusar o convite.
            anunciar_convite(nick, remetente)
            if USE_FAUSTO_LOGIC:
                gate, erro = get_gate(self.ctx.pid)
                if gate is not None and gate.team_invite(nick, ctx=ctx)[0]:
                    ctx.log.info("Convite de '%s' enviado pelo ClientGate", nick)
                elif gate is None:
                    ctx.log.warning("ClientGate indisponível (%s); caminho legado", erro)
                    if not self._enviar_convite(nick):
                        continue
                else:
                    ok, erro = gate.team_invite(nick, ctx=ctx)
                    if not ok:
                        ctx.log.warning("ClientGate falhou ao convidar '%s' (%s); caminho legado", nick, erro)
                    if not ok and not self._enviar_convite(nick):
                        continue
            elif not self._enviar_convite(nick):
                continue

            # A resposta depende de a outra conta clicar no Ok -- o que ela faz
            # em cerca de dois segundos, porque recebeu o anúncio.
            #
            # A ESPERA ERA GROSSA DEMAIS. Antes o laço fazia `tick(1.0)` ANTES de
            # conferir, então um convite aceito no primeiro instante ainda custava
            # um segundo cheio, e a conferência só acontecia de segundo em segundo.
            # Na prática a conta de reset aceita de primeira, e essa granularidade
            # era tempo parado na porta da cave sem tentar entrar.
            #
            # Agora confere ANTES de esperar e depois a cada `PASSO_DA_ESPERA_DO_TIME`.
            comecou = time.time()
            limite = comecou + ESPERA_PELA_RESPOSTA
            while True:
                # DUAS FORMAS DE CONFIRMAR, e a segunda é a que funciona aqui.
                #
                # `in_team` depende de `memory.team_size()`, que não responde
                # neste cliente -- foi por isso que o log mostrou o convite aceito
                # às 02:17:22 e quem convidou desistindo às 02:17:45.
                #
                # O ACEITE ANUNCIADO não depende de leitura nenhuma: as duas
                # contas rodam neste processo, e quem aceitou avisa. Se o bot
                # enviou o convite e o bot clicou no Ok, o time está formado --
                # não há terceira parte envolvida para duvidar.
                if self.in_team:
                    ctx.log.info(
                        "Time formado com %s membros em %.1fs (reset garantido)",
                        self.team_size(), time.time() - comecou,
                    )
                    consumir_aceite(remetente)
                    return True

                # O AVISO INTERNO É RESERVA, e só vale com a memória MUDA:
                # ele diz "a outra conta clicou no Ok", não "o time formou". Era
                # por aqui que o bot entrava na cave sem time. Nos 1,4% em que a
                # memória não responde ele continua sendo a única via.
                if self.team_size() is None:
                    quem_aceitou = aceite_pendente(remetente)
                    if quem_aceitou is not None:
                        ctx.log.info(
                            "'%s' avisou que aceitou em %.1fs, e a memória não "
                            "responde o tamanho do time -- sigo pelo aviso.",
                            quem_aceitou, time.time() - comecou,
                        )
                        consumir_aceite(remetente)
                        return True

                if time.time() >= limite:
                    break
                ctx.tick(PASSO_DA_ESPERA_DO_TIME)
            ctx.log.warning("'%s' não entrou no time em %.0fs",
                            nick, ESPERA_PELA_RESPOSTA)

        # SEM TIME, A RESPOSTA É `False` -- quem decide é a cave (o BC refaz o
        # convite, a HH cai em RECUPERAR). Era `True` até 27/09/2026 e custou
        # 60 min na porta da HH: docs/decisoes/reset-de-time.md, Decisão 3. As
        # janelas fecham antes: a Block list aberta engole o próximo clique.
        ctx.log.warning(
            "Não consegui formar time com '%s'. NÃO sigo para a entrada: sem "
            "troca de time o boss não renasce. Refaço o convite. Confira se a "
            "conta de reset está online e com 'aceitar convites de time' "
            "marcado.", nick,
        )
        diario.registrar_evento(
            ctx.account_login, "time-nao-formado",
            f"convidei '{nick}' e ele não entrou; não entro sem time",
            ctx.memory.position(), ctx.memory.location(),
        )
        self._fechar_janelas()
        return False

    def _sair_pelo_jogo(self) -> bool:
        """`c2s_team_leave` pelo ClientGate (05/12/2026, do WBOT), sem menu.

        `True` só com a memória CONFIRMANDO que saí; senão os cliques seguem de
        reserva. Desligado por `SAIR_DO_TIME_PELO_JOGO` até a medição ao vivo.
        """
        if not SAIR_DO_TIME_PELO_JOGO:
            return False
        ctx = self.ctx
        gate, erro = get_gate(ctx.pid)
        ok, erro = gate.team_leave(ctx=ctx) if gate is not None else (False, erro)
        if ok:
            espera.ate(lambda: self.estado_do_time is not True, ctx=ctx, teto=0.5,
                       passo=0.1, o_que="o time sumir depois do leave pelo jogo")
            if self.estado_do_time is False:
                ctx.log.info("Saí do time pelo jogo (ClientGate).")
                self._saida_falhou = False
                return True
        ctx.log.info("Sair do time pelo jogo não confirmou (%s); vou pelo menu.",
                     erro or "o time continua na memória")
        return False

    def sair_do_time(self) -> bool:
        """Sai do time por DOIS CLIQUES medidos no cliente.

            clique DIREITO em (44,48)   -> abre o menu do próprio personagem
            clique esquerdo em (92,97)  -> "Leave the team"

        Não há comando de chat que valha a pena: o cliente responde "You speak too
        fast" e o texto fica visível para os outros jogadores.

        SÓ DEPOIS DE ENTRAR NA CAVE. O time existe para que a instância criada
        seja nova -- sem trocar de time o boss não renasce -- e a instância nasce
        no instante em que a entrada dá certo. Sair antes desperdiçaria o reset,
        e é por isso que quem chama isto é o estado que acabou de confirmar a
        entrada.

        As duas coordenadas são medidas, e não calculadas: a versão anterior
        somava um deslocamento a um retrato em (57,66) e o clique caía em "PK
        Mode" quando o menu tinha um número diferente de linhas. O template
        continua sendo tentado primeiro, quando existe, porque imagem é mais
        forte que coordenada.
        """
        ctx = self.ctx

        # O GUARDA QUE IMPEDIA OS CLIQUES.
        #
        # Aqui havia `if not self.in_team: return True`, e `in_team` devolve False
        # tanto para "não estou em time" quanto para "não consegui ler o time". Com
        # a leitura falhando, a função saía DIRETO -- sem clique nenhum, e ainda
        # devolvendo sucesso. Do lado de fora parecia coordenada errada; na
        # verdade nada era enviado.
        #
        # Agora só desiste quando a leitura CONFIRMA que não há time. Estado
        # desconhecido tenta assim mesmo: sair de um time que não existe custa dois
        # cliques, e não sair custa o reset do boss -- que é o motivo do time.
        estado = self.estado_do_time
        if estado is False:
            ctx.log.debug("Leitura de time confirma que não estou em time; "
                          "não preciso sair")
            self._saida_falhou = False
            return True
        if estado is None:
            ctx.log.info(
                "Não consegui LER se estou em time. Vou tentar sair mesmo assim: "
                "dois cliques custam pouco, e ficar em time custa o reset do boss."
            )
        if self._sair_pelo_jogo():
            return True

        for tentativa in range(1, 4):
            ctx.raise_if_stopped()
            ctx.right_click(ctx.coords.own_portrait)
            ctx.tick(0.4)

            alvo: tuple[int, int] | None = None
            template = ctx.templates.load(MENU_LEAVE_TEMPLATE)
            if template is not None:
                quadro = capture_window(ctx.hwnd)
                if quadro is not None:
                    alvo = find_template(quadro, template, threshold=ANCHOR_THRESHOLD)
            if alvo is None:
                alvo = ctx.coords.menu_leave_team

            ctx.log.debug("Clique em 'Leave the team' em %s (tentativa %s, %s)",
                          alvo, tentativa,
                          "template" if template is not None else "coordenada")
            ctx.click(alvo)
            # Pergunta a memória a cada 0,1 s até 0,5 s (era tick(0.5) cego, 07/11/2026):
            # roda DENTRO da cave, logo ao entrar. Memória muda = os 0,5 s inteiros.
            for _ in range(5):
                ctx.tick(0.1)
                if (tamanho := self.team_size()) is not None and tamanho <= 1:
                    break

            depois = self.estado_do_time
            if depois is False:
                ctx.log.info("Saí do time (tentativa %s)", tentativa)
                self._saida_falhou = False
                return True
            if depois is None:
                # Sem leitura não dá para confirmar, e insistir com o menu já
                # fechado clicaria no que estiver naquela coordenada. Uma tentativa
                # é o que faz sentido às cegas.
                ctx.log.info(
                    "Cliquei em 'Leave the team', mas não consigo LER o time para "
                    "confirmar. Sigo em frente sem repetir o clique."
                )
                self._saida_falhou = False
                return True

        ctx.log.warning(
            "Não consegui sair do time pelo menu do retrato. A run continua, mas "
            "o próximo reset pode não valer."
        )
        diario.registrar_evento(
            ctx.account_login, "time-nao-desfeito",
            "continuo em time depois de 3 tentativas de 'Leave the team'",
            ctx.memory.position(), ctx.memory.location(),
        )
        self._saida_falhou = True
        return False
