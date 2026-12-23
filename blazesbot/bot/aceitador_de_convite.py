"""O ACEITADOR DE CONVITE DE TIME -- quem aceita (a conta de reset e o APP).

DEPENDÊNCIA CRUZADA (extraído de `bot/team.py` em 30/09/2026, E9 da auditoria,
sem mudar comportamento): o `team.py` estava no teto da catraca de tamanho, e
quem CONVIDA (`TeamService`) e quem ACEITA (`InviteAcceptor`) não compartilham
estado -- só imports do `core` e o `mural`. Quem usa: `supervisor` (a conta de
reset), `time_do_app.aceitador_do_seguidor` (APP e Fada). O `team.py` reexporta
`InviteAcceptor` e as constantes do convite, então quem importava de lá segue
igual. O que NÃO veio: tudo do lado de quem convida.
"""
from __future__ import annotations

import time

from ..core.client_gate import get_gate
from ..core.client_gate_commands import ha_convite_pendente
from ..core.coords import TEMPLATE_ANCHORS
from ..core.memory import IMAGE_BASE
from ..core.vision import capture_window, find_template, frame_is_blank
from . import convite_pelo_jogo
from .context import BotContext

# O MURAL É IMPORTADO POR NOME, e não como módulo. Não é estilo: o
# `tests/test_reset_de_time.py` lê o AST de `InviteAcceptor.check_and_accept` e
# exige que a primeira instrução seja `bater(...)` como NOME NU -- é assim que
# ele prova que a batida sai antes de qualquer outra coisa.
from .mural import anunciar_aceite, bater, consumir_convite, convite_pendente

INVITE_TEMPLATE = "state_team_invite.png"          # legado, com nick embutido
INVITE_TEXT_TEMPLATE = "state_team_invite_texto.png"
PROCURAR_O_CONVITE_LEGADO = False  # nick embutido; time-do-app.md, A17
INVITE_THRESHOLD = 0.80

# Quantas vezes clicar no Ok para o MESMO convite anunciado -- SÓ NO MODO APP.
#
# ELE DEIXOU DE ENCERRAR O CONVITE DA CONTA DE RESET em 25/09/2026. O anúncio
# sai ANTES do clique em "Team up", e depois de uma queda a Block list está
# vazia: reconstruí-la leva ~4 s, então a caixa só aparecia com os cinco
# cliques já gastos no vazio e o anúncio consumido. A caixa ficava aberta e
# ninguém mais clicava nela -- o relato do usuário, medido no log de 23/09.
#
# QUEM LIMITA A CONTA DE RESET AGORA é a validade do anúncio
# (`mural.CONVITE_VALIDO_SEGUNDOS`): enquanto ele valer ela continua tentando,
# e para no instante em que `tamanho_do_time()` confirma. Clique perdido numa
# conta parada num canto não custa nada -- foi sempre a premissa do clique cego.
#
# O TETO FICA onde ainda é a única regra: memória muda, e o modo APP (lá o Ok é
# clique ESQUERDO, o mesmo que faz o personagem andar). Ver
# `docs/decisoes/reset-de-time.md`.
MAX_CLIQUES_DE_ACEITE = 5

# Convite anunciado que não chega: confere a Block list nesta cadência, não a cada
# volta de 0,5 s (são 2 chamadas ao jogo; a montagem do APP repete o convite a 4 s).
CADENCIA_DO_DESBLOQUEIO = 10.0

# A VIGIA SEM CONVITE ANUNCIADO OLHA SÓ A REGIÃO DA CAIXA (A17 passo 2 + E6,
# 13/10/2026). A cada 0,5 s a conta de reset procurava a caixa na tela inteira
# (11 ms, ~14 MB por passada) só para achar convite de ESTRANHO. Medido nos 87
# casamentos de 12-13/10 (1024x768): desvio contra o centro esperado de -21 a -6
# em x (o texto anda com o tamanho do nick) e -4 em y. Margem folgada em volta
# do esperado: 0,25 ms. A tela inteira volta a cada
# `VOLTAS_ATE_A_TELA_INTEIRA` (rede para nick muito longo) e SEMPRE que há
# convite anunciado -- ali errar a região travaria o reset.
BUSCAR_O_CONVITE_NA_REGIAO = True
MARGEM_DA_REGIAO_DO_CONVITE = (60, 20)
VOLTAS_ATE_A_TELA_INTEIRA = 10

# O CONVITE COM NICK COMPRIDO QUEBRA A LINHA (18/10/2026, ao vivo). Com
# "[conta11]" o "team," desce para a 2ª linha e o modelo de texto
# ("invite you to join the team,") deu 0,780 contra 0,80: a conta de reset via
# a caixa e esperava calada, e o BC convidava em laço. A quebra é ENTRE
# palavras, nunca no meio: "invite" e "team" aparecem inteiras com qualquer nick,
# em qualquer linha. Recortadas do modelo de fábrica e procuradas só na área do
# texto da caixa -- que é FIXA (Ok em `confirm_ok` com bolsa e loja abertas; y
# constante nos 110 casamentos do histórico). Medido: 0,999 com nick comprido
# e 1,000 com curto, as duas; sem convite, no máximo 0,616 e 0,696. Achadas as
# duas, o clique é no Ok da CAIXA, não num deslocamento do texto, que anda com
# o nick.
PALAVRAS_DO_CONVITE = ("state_convite_palavra_invite.png",
                       "state_convite_palavra_team.png")
# Área das duas primeiras linhas do texto, a partir do `confirm_ok` (x, y, w, h):
# medida no quadro de 18/10 -- "invite" em (487,192) e "team" em (391,209) com
# Ok em (437,335); a linha vai até ~x 623.
AREA_DAS_PALAVRAS = (-60, -160, 270, 75)

# ONDE FICA O Ok DA CAIXA DE CONVITE, a partir do `confirm_ok` (19/10/2026).
# O `confirm_ok` é o Ok das caixas de UM botão; a de convite tem dois (Ok e
# Cancel) e o Ok dela fica à esquerda. Medido nos logs (daqui e do PC do amigo):
# os 122 aceites pela imagem clicaram em `confirm_ok` + (-32 a -6, -4 a -9) e
# TODOS formaram time -- (-21, -4) em 100 deles; os 48 cliques às cegas em
# `confirm_ok` exato (sessões de 19/10 21:40 e 22:00) não aceitaram nenhum.
# Vale para o clique sem imagem, para o reconhecimento pelas palavras e para o
# centro da região de busca.
OK_DO_CONVITE_A_PARTIR_DO_CONFIRM_OK = (-21, -4)

# ACEITE PELA MEMÓRIA (26/11/2026): com convite anunciado por conta deste bot,
# aceita pelo jogo (`ClientGate.team_accept`, `c2s_team_agree_invite`), sem
# caixa, sem imagem e sem clique -- e vale também para a conta que recebe o
# convite minimizado no "!", onde a caixa nunca abre sozinha e a imagem
# esperava para sempre (conta15, 15:36-15:44). Medido ao vivo: 3 aceites na
# conta16. Sem gate ou sem convite pendente na memória, segue a imagem.
#
# SÓ SEM CAIXA NA TELA (17:43 do mesmo dia, ao vivo na conta13): o aceite
# pela memória forma o time mas NÃO fecha a caixa que já estava aberta; com o
# anúncio consumido, a imagem achou a caixa e clicou Cancel 33 vezes sem
# fechá-la. Com a caixa aberta (flag `CAIXA_ABERTA_RVA`, 0 com o "!"), o
# caminho é o clique no Ok de antes.
ACEITAR_PELA_MEMORIA = True
# client.exe + RVA: 1 com caixa de confirmação na tela (FaustoBot v2,
# `ConfirmBoxFlag`; medido 26/11/2026: 0 com o "!", 1 com a caixa do convite).
CAIXA_ABERTA_RVA = 0xECE3BC
# Conferências seguidas (uma por `cooldown`) com a caixa aberta e sem anúncio antes
# do Cancel: a caixa e o anúncio de um convite nosso podem chegar fora de ordem.
# Decisão de projeto, não medida.
CONFERENCIAS_ANTES_DO_CANCEL = 6


class InviteAcceptor:
    """Aceita convites de time -- e recusa os que não são das nossas contas.

    Usado pela conta de reset, aquela que fica parada só para as outras
    conseguirem resetar a cave.

    QUEM ENVIOU?

    A caixa mostra "[Nick] invite you to join the team". Ler esse nick exigiria
    OCR -- e não precisa: os supervisores de todas as contas rodam NO MESMO
    PROCESSO, então quem convida simplesmente ANUNCIA, e quem recebe consulta o
    anúncio. Informação exata, sem imagem nenhuma no caminho.

    Isso é o que faz o reset funcionar mesmo sem captura de tela. A versão
    anterior exigia encontrar o template do convite antes de qualquer coisa; em
    cliente DirectX fora de primeiro plano o PrintWindow devolve quadro preto,
    nenhum template casa, e a conta de reset ficava olhando a caixa sem clicar.
    Agora, com anúncio na mão, ela clica no Ok pela coordenada medida.

    Sem anúncio e em modo estrito, o convite é de estranho e leva Cancel: entrar
    no time de um estranho quebraria o reset das contas de verdade, porque o bot
    não controla quando esse estranho sai.

    Se NENHUMA conta desta execução usa este personagem como reseter, não há como
    verificar nada localmente -- a outra conta pode estar em outra máquina. Nesse
    caso o comportamento é o antigo: aceita. Recusar tudo seria pior, porque
    deixaria o reset impossível nesse arranjo.
    """

    def __init__(self, ctx: BotContext, cooldown: float = 0.5,
                 exigir_caixa: bool = False) -> None:
        self.ctx = ctx
        self.cooldown = cooldown
        # SÓ CLICA COM A CAIXA CONFIRMADA -- 16/09/2026, para o modo APP.
        #
        # O caminho do anúncio clica no Ok pela coordenada medida ANTES de a
        # caixa aparecer, de propósito: ela leva um ou dois segundos e um clique
        # cedo demais não aceitaria nada. Numa conta de reset, parada num canto,
        # clique perdido não custa nada.
        #
        # NO MODO APP CUSTA: o Ok é clique ESQUERDO, o mesmo que faz o
        # personagem andar, e um que caia na cena 3D tira a conta do ponto de
        # farm. Pedido do usuário em 15/09/2026: *"é importante que só clique
        # depois que aparecer a mensagem de aceitar, mesmo que isso atrase um
        # pouco o aceitar"*.
        #
        # LIGADO POR INSTÂNCIA, e não para todo mundo: o reset da cave funciona
        # hoje com o clique cego, e apertar a regra lá mudaria um farm que roda
        # sem ninguém ter pedido.
        self.exigir_caixa = exigir_caixa
        self._last_check = 0.0
        self._block_list_em = float("-inf")
        self._caixa_sobrando = 0      # conferências seguidas com caixa sem anúncio
        self._accepted = 0
        self._recusados = 0
        self._modo_logado: bool | None = None
        # Cliques dados no Ok para o convite anunciado ATUAL. Zera quando o
        # anúncio é consumido -- ver `MAX_CLIQUES_DE_ACEITE`.
        self._cliques_de_aceite = 0
        # De quem foi o convite cuja falta de prova eu já avisei.
        self._sem_prova: str | None = None
        # Voltas da vigia só na região desde a última pela tela inteira.
        self._voltas_na_regiao = 0

    # -- modo de verificação -----------------------------------------------

    @property
    def _meu_nick(self) -> str:
        return (self.ctx.char_name or "").strip()

    def _modo_estrito(self) -> bool:
        """Alguma conta que está FARMANDO aqui me usa como reseter?

        Só quem farma envia convite. Contas desativadas ou com o farm desligado
        não contam: se contassem, o modo estrito ligaria sem ninguém para
        anunciar convite, e todos os convites seriam recusados.
        """
        meu = self._meu_nick.lower()
        if not meu:
            return False
        # UM CAMPO SÓ desde 08/09/2026 (`settings.reset_nick`). Antes eram
        # dois, e olhar só o do BC deixava o reseter da HH invisível: o modo
        # estrito não ligava por causa dele, e um convite da HH chegava sem
        # ninguém reconhecer quem convidou.
        return any(
            conta.settings.reset_nick.strip().lower() == meu
            for conta in self.ctx.config.farming_accounts()
        )

    def _modal_na_tela(self) -> bool:
        """O jogo diz que há uma caixa modal aberta? Leitura de MEMÓRIA.

        `modal_open()` é o mesmo flag genérico que a Block list já usa para
        saber se a confirmação do Remove apareceu. Ele não distingue QUAL caixa
        -- e não precisa: quem diz que existe um convite é o anúncio interno;
        isto só confirma que há algo clicável na tela.
        """
        try:
            return bool(self.ctx.memory.modal_open())
        except Exception:
            return False

    def _ok_esperado(self) -> tuple[int, int]:
        """O Ok da caixa de convite sem imagem (`OK_DO_CONVITE_A_PARTIR_DO_CONFIRM_OK`)."""
        dx, dy = OK_DO_CONVITE_A_PARTIR_DO_CONFIRM_OK
        return (self.ctx.coords.confirm_ok[0] + dx,
                self.ctx.coords.confirm_ok[1] + dy)

    def _centro_esperado(self) -> tuple[int, int]:
        """Onde o texto do convite cai: o Ok esperado menos o deslocamento do Ok."""
        ok = TEMPLATE_ANCHORS["team_invite"][1]["ok"]
        x, y = self._ok_esperado()
        return (x - ok[0], y - ok[1])

    def _so_na_regiao_nesta_volta(self, so_na_regiao: bool) -> bool:
        """Esta passada usa a região? Conta UMA vez por passada (não por template)."""
        if not (so_na_regiao and BUSCAR_O_CONVITE_NA_REGIAO):
            return False
        self._voltas_na_regiao += 1
        if self._voltas_na_regiao >= VOLTAS_ATE_A_TELA_INTEIRA:
            self._voltas_na_regiao = 0
            return False
        return True

    def _regiao_da_busca(self, template, so_na_regiao: bool):
        """A região em volta do esperado, ou `None` (tela inteira). Ver
        `BUSCAR_O_CONVITE_NA_REGIAO`."""
        if not so_na_regiao:
            return None
        (cx, cy), (mx, my) = self._centro_esperado(), MARGEM_DA_REGIAO_DO_CONVITE
        th, tw = template.shape[:2]
        return (max(0, cx - tw // 2 - mx), max(0, cy - th // 2 - my),
                tw + 2 * mx, th + 2 * my)

    def _achar_caixa(self, quadro, so_na_regiao: bool = False) -> tuple[int, int] | None:
        """Centro do texto invariante do convite, se a caixa está na tela."""
        nomes = (INVITE_TEXT_TEMPLATE,) + (
            (INVITE_TEMPLATE,) if PROCURAR_O_CONVITE_LEGADO else ())
        so_na_regiao = self._so_na_regiao_nesta_volta(so_na_regiao)
        for nome in nomes:
            template = self.ctx.templates.load(nome)
            if template is None:
                self.ctx.log.debug("Template '%s' não carregado", nome)
                continue
            ponto = find_template(quadro, template, threshold=INVITE_THRESHOLD,
                                  region=self._regiao_da_busca(template, so_na_regiao))
            if ponto is not None:
                # A MEDIDA DA REGIÃO (E6, 30/09/2026): onde a caixa aparece
                # contra o centro ESPERADO. Foi daqui que saiu
                # `MARGEM_DA_REGIAO_DO_CONVITE` -- a linha segue medindo.
                esperado = self._centro_esperado()
                self.ctx.log.info(
                    "Template '%s' CASOU em %s (threshold=%.2f) | esperado %s, "
                    "desvio %s", nome, ponto, INVITE_THRESHOLD, esperado,
                    (ponto[0] - esperado[0], ponto[1] - esperado[1]))
                return ponto
        return self._caixa_pelas_palavras(quadro)

    def _caixa_pelas_palavras(self, quadro) -> tuple[int, int] | None:
        """"invite" E "team" na área do texto -> o centro ESPERADO, que leva o
        clique ao Ok da caixa com qualquer nick. Ver `PALAVRAS_DO_CONVITE`."""
        modelos = [self.ctx.templates.load(nome) for nome in PALAVRAS_DO_CONVITE]
        if any(m is None for m in modelos):
            return None
        ok_x, ok_y = self.ctx.coords.confirm_ok
        dx, dy, w, h = AREA_DAS_PALAVRAS
        x, y = max(0, ok_x + dx), max(0, ok_y + dy)
        area = (x, y, w, h)
        if any(find_template(quadro, m, threshold=INVITE_THRESHOLD, region=area)
               is None for m in modelos):
            return None
        centro = self._centro_esperado()
        self.ctx.log.info("Convite reconhecido pelas palavras 'invite' e 'team' "
                          "(nick que quebra a linha); clico no Ok da caixa")
        return centro

    # -- decisão -----------------------------------------------------------

    def check_and_accept(self) -> bool:
        # A BATIDA VEM ANTES DE TUDO, INCLUSIVE DO COOLDOWN -- e a posição é a
        # regra, não um detalhe de estilo.
        #
        # Ela é o que diz a quem farma que este personagem PODE aceitar um
        # convite agora. Colocada aqui, isso deixa de ser uma afirmação sobre a
        # conta e passa a ser uma consequência de o código ter chegado neste
        # ponto: quem está em modo APP, logando, relogando ou farmando nunca
        # chega, e por isso nunca bate. Ver `bater()` no topo do módulo.
        #
        # ANTES do cooldown porque o cooldown é sobre CLICAR (não vale a pena
        # capturar a tela cinco vezes por segundo), não sobre estar disponível.
        # Batendo depois dele, a batida herdaria a cadência do clique sem motivo.
        bater(self._meu_nick)

        ctx = self.ctx
        agora = time.time()
        if agora - self._last_check < self.cooldown:
            return False
        self._last_check = agora

        # A CAPTURA SÓ QUANDO HÁ MOTIVO -- 19/09/2026.
        #
        # Ela vinha antes de qualquer pergunta, inclusive quando não havia
        # convite nenhum: ~15 ms a cada meio segundo, gastos para descobrir que
        # não havia nada a fazer. No modo APP isso é o que impedia perguntar
        # dentro da espera da linha, porque o tempo entraria em UMA conta e
        # desalinharia o time (ver `sincronia.volta_cega`).
        #
        # `exigir_caixa` é o que separa os dois usos: o aceitador do APP só
        # aceita convite ANUNCIADO por uma conta deste bot, e sem anúncio não há
        # imagem que interesse. O da conta de reset continua olhando a tela --
        # é por lá que ele reconhece convite de estranho.
        remetente_anunciado = convite_pendente(self._meu_nick)
        if remetente_anunciado is not None:
            if self._aceitar_pela_memoria(remetente_anunciado):
                return True
            if agora - self._block_list_em >= CADENCIA_DO_DESBLOQUEIO and getattr(ctx, "pid", 0):
                self._block_list_em = agora
                convite_pelo_jogo.desbloquear(ctx, remetente_anunciado)
        elif self.exigir_caixa and self._fechar_caixa_sobrando():
            return True
        quadro = (capture_window(ctx.hwnd)
                  if (remetente_anunciado is not None or not self.exigir_caixa)
                  else None)
        ponto = (self._achar_caixa(quadro,
                                   so_na_regiao=remetente_anunciado is None)
                 if quadro is not None else None)

        # CAMINHO PRINCIPAL: uma conta DESTE bot acabou de me convidar.
        #
        # As duas contas rodam no mesmo processo, então não há nada para ler da
        # tela: o anúncio interno já diz que o convite é legítimo e que ele
        # acabou de sair. O Ok fica numa coordenada medida (437,335), a mesma de
        # todas as caixas de confirmação do cliente -- clicar nela é suficiente e
        # funciona mesmo quando a captura de imagem está indisponível, que é
        # justamente o caso em cliente DirectX fora de primeiro plano.
        #
        # Isto importa porque era aqui que o reset falhava: sem captura, o
        # template do convite nunca casava e a conta de reset não clicava em nada.
        if remetente_anunciado is not None:
            # O PORTÃO (só com `exigir_caixa`): sem prova de que a caixa está na
            # tela, não sai clique.
            #
            # A IMAGEM é a primeira via (e dá o ponto exato). A MEMÓRIA é a
            # segunda, e é a que responde quando o `PrintWindow` devolve quadro
            # preto -- que é o caso normal deste cliente fora de primeiro plano.
            if self.exigir_caixa and ponto is None and not self._modal_na_tela():
                self._avisar_sem_prova(remetente_anunciado, quadro)
                return False
            # COM IMAGEM DE VERDADE E SEM A CAIXA: o convite foi anunciado mas
            # ainda não chegou na tela -- espera, não clica. Medido em 13/10/2026:
            # quem convidava ficou minutos preso na Block list e a conta de reset
            # clicou 249 vezes no centro da tela (clique esquerdo no chão anda).
            # O texto do convite é achado a 0,94 nos prints; sem imagem (quadro
            # preto, cliente fora de primeiro plano) segue o clique pelo anúncio.
            if (ponto is None and quadro is not None
                    and not frame_is_blank(quadro)):
                # Com a fonte do Windows SEM SUAVIZAÇÃO o texto do convite não
                # casa e a espera vira eterna (19/10/2026). O quadro desta
                # espera é o modelo que falta -- uma vez por remetente.
                self._guardar_convite_nao_visto(remetente_anunciado, quadro)
                return False
            # O texto confirma a caixa, mas sua posição horizontal acompanha o
            # tamanho do nick. O Ok fica na coordenada medida a partir de
            # `confirm_ok`, não no deslocamento do texto encontrado.
            onde = self._ok_esperado()
            if ponto is not None:
                origem = f"caixa localizada na imagem (texto em {ponto}); Ok medido {onde}"
            else:
                origem = f"Ok da caixa de convite medido {onde} (sem imagem disponível)"

            self._cliques_de_aceite += 1
            ctx.log.info("Tentando aceitar convite de '%s' — %s → clicando em %s (tentativa %s/%s)",
                         remetente_anunciado, origem, onde, self._cliques_de_aceite, MAX_CLIQUES_DE_ACEITE)
            # SÓ O CLIQUE: a linha "Tentando aceitar" acima já diz qual é. O
            # ACEITO conta quando o time CONFIRMA, logo abaixo (S12-04 da
            # auditoria, 30/09/2026) -- contar por clique inflava ~3x.
            self._clicar_no_ok(onde)

            # UMA LEITURA SÓ, e ela decide as duas coisas: se avisa de volta e
            # se este convite se encerra aqui.
            tamanho = self.ctx.memory.tamanho_do_time()

            # AVISA DE VOLTA, SEMPRE.
            #
            # Tentei condicionar isto à memória deste cliente e estava errado:
            # a memória que decide é a de QUEM CONVIDOU, e o aceitador não tem
            # como saber se ela responde na outra máquina. Suprimir o aviso aqui
            # deixaria quem convida esperando por um sinal que nunca vem.
            #
            # O aviso continua não provando que o time formou -- ele diz
            # "cliquei no Ok". Quem trata isso é quem recebe: `montar_time` só
            # olha para ele quando a PRÓPRIA memória não responde.
            anunciar_aceite(remetente_anunciado, self._meu_nick)

            # QUANTAS VEZES CLICAR.
            #
            # O anúncio chega no instante do ENVIO, e a caixa pode levar um ou
            # dois segundos para aparecer. Por isso o clique se repete: um clique
            # dado antes de a caixa existir não aceitaria nada.
            #
            # Mas antes a repetição só parava quando `team_size()` respondesse --
            # e como ela nunca responde neste cliente, o log real registrou ONZE
            # cliques seguidos para um convite que já tinha sido aceito no
            # primeiro. Agora o teto é explícito.
            # A LEITURA QUE RESPONDE -- 15/09/2026.
            #
            # Era `team_size()`, que NUNCA respondeu neste cliente: a parada
            # caía sempre no teto de cliques, mesmo com o convite aceito no
            # primeiro. `tamanho_do_time()` lê pelo ponteiro rebaseado
            # (`ADDR_TEAM`, o +0x60) e foi provada ao vivo em seis clientes em
            # 31/08/2026 -- ver `core/memory.py`.
            #
            # O QUE ISSO COMPRA: parar de clicar assim que o time se forma. No
            # modo APP cada clique esquerdo perdido é o personagem andando, e
            # é por isso que a troca vem ANTES do time do APP, não junto.
            if tamanho is not None and tamanho > 1:
                consumir_convite(self._meu_nick)
                self._cliques_de_aceite = 0
                self._accepted += 1
                ctx.log.info("Time confirmado com %s membros (convite ACEITO, "
                             "%s no total)", tamanho, self._accepted)
            elif (tamanho is None or self.exigir_caixa) and (
                    self._cliques_de_aceite >= MAX_CLIQUES_DE_ACEITE):
                # O TETO SÓ ENCERRA QUEM NÃO TEM COMO CONFIRMAR: memória muda,
                # ou o modo APP (onde cada clique perdido move o personagem).
                # Com a memória respondendo, quem encerra é ela -- ver
                # `MAX_CLIQUES_DE_ACEITE`.
                consumir_convite(self._meu_nick)
                self._cliques_de_aceite = 0
                ctx.log.debug(
                    "Cliquei no Ok %s vezes e avisei quem convidou; "
                    "encerrando este convite", MAX_CLIQUES_DE_ACEITE)
            return True

        if quadro is None or ponto is None:
            return False

        _, deslocamentos = TEMPLATE_ANCHORS["team_invite"]
        ok = (ponto[0] + deslocamentos["ok"][0], ponto[1] + deslocamentos["ok"][1])
        cancel = (ponto[0] + deslocamentos["cancel"][0],
                  ponto[1] + deslocamentos["cancel"][1])

        # O modo pode MUDAR com o bot rodando (basta ligar o BC farm da outra
        # conta), então é reavaliado sempre e registrado quando troca.
        estrito = self._modo_estrito()
        if estrito != self._modo_logado:
            self._modo_logado = estrito
            ctx.log.info(
                "Convites de time: %s",
                f"só das contas deste bot que me usam como reseter ({self._meu_nick})"
                if estrito else
                "aceito qualquer um — nenhuma conta desta execução me usa como "
                "reseter, então não tenho com o que comparar",
            )

        if not estrito:
            self._aceitar(ok, "sem verificação possível")
            return True

        # Chegou aqui: há uma caixa de convite na tela e NENHUMA conta deste bot
        # a anunciou (o caminho do anúncio, no topo da função, já teria aceitado e
        # retornado). Em modo estrito isso é convite de estranho -- entrar no time
        # de um estranho quebraria o reset das contas de verdade, porque o bot não
        # controla quando esse estranho sai.
        #
        # NÃO existe mais comparação do nick por recorte aprendido. Ela era a
        # forma de decidir quando o anúncio não bastava, e virou código morto no
        # instante em que o anúncio passou a ser o caminho principal: com as duas
        # contas no mesmo processo, o anúncio é informação exata, e comparar
        # pixels de nick só adicionava um jeito de errar.
        self._recusar(
            cancel,
            "nenhuma conta deste bot convidou este personagem agora",
        )
        return True

    def _fechar_caixa_sobrando(self) -> bool:
        """Cancel na caixa de convite que nenhuma conta deste bot anunciou.

        No APP e nas caves o convite sem anúncio não era olhado, e a caixa ficava aberta
        por cima do jogo (WizzOfBlazes, 22/12/2026: já no time, com o convite
        antigo na tela). Com ela aberta o aceite pela memória não roda, e o Ok do
        próximo convite cairia nela. A prova é a memória: caixa aberta E convite
        sem resposta. O Cancel fica na linha do Ok medido.
        """
        ctx = self.ctx
        pid = getattr(ctx, "pid", 0)
        aberta = bool(pid) and ctx.memory.read_uint(IMAGE_BASE + CAIXA_ABERTA_RVA) == 1
        gate = get_gate(pid)[0] if aberta else None
        if gate is None or not ha_convite_pendente(gate):
            self._caixa_sobrando = 0
            return False
        self._caixa_sobrando += 1
        if self._caixa_sobrando < CONFERENCIAS_ANTES_DO_CANCEL:
            return False
        self._caixa_sobrando = 0
        botoes = TEMPLATE_ANCHORS["team_invite"][1]
        x, y = self._ok_esperado()
        self._recusar((x + botoes["cancel"][0] - botoes["ok"][0],
                       y + botoes["cancel"][1] - botoes["ok"][1]),
                      "sobrou na tela e nenhuma conta deste bot o anunciou")
        return True

    def _aceitar_pela_memoria(self, remetente: str) -> bool:
        """Aceita pelo jogo o convite anunciado. False = não deu (sem gate, sem
        convite pendente ainda, ou erro): quem chama segue pela imagem."""
        if not ACEITAR_PELA_MEMORIA:
            return False
        pid = getattr(self.ctx, "pid", 0)   # sem PID (cliente fechando): imagem
        if not pid or self.ctx.memory.read_uint(IMAGE_BASE + CAIXA_ABERTA_RVA) != 0:
            return False   # caixa aberta (ou sem leitura): o Ok pela imagem
        gate, _erro = get_gate(pid)
        if gate is None:
            return False
        quem, erro = gate.team_accept([remetente], ctx=self.ctx)
        if quem is None:
            if erro:
                self.ctx.log.debug("Aceite pela memória falhou (%s); sigo pela imagem", erro)
            return False
        anunciar_aceite(remetente, self._meu_nick)
        consumir_convite(self._meu_nick)
        self._cliques_de_aceite = 0
        self._accepted += 1
        self.ctx.log.info("Convite de '%s' ACEITO pela memória, sem clique (%s no total)",
                          remetente, self._accepted)
        return True

    def _avisar_sem_prova(self, remetente: str, quadro) -> None:
        """Conta UMA vez por convite que não houve prova de caixa na tela.

        Sem esta linha a recusa é INVISÍVEL: o líder registra "não aceitou em
        4s" e deste lado não há nada -- foi assim que o time do APP não se
        formou em 16/09/2026 sem deixar rastro. Ela diz qual das duas vias
        faltou, imagem ou memória, que é a pergunta que sobra.
        """
        if self._sem_prova == remetente:
            return
        self._sem_prova = remetente
        self.ctx.log.info(
            "Convite de '%s' anunciado, mas sem prova de caixa na tela "
            "(imagem: %s; memória: não) -- não clico às cegas.",
            remetente, "sem quadro" if quadro is None else "não casou")

    def _guardar_convite_nao_visto(self, remetente: str, quadro) -> None:
        """Grava UM quadro por remetente em `logs/avisos/`: convite anunciado,
        imagem boa, caixa não reconhecida (ver `vision.VARIANTES_DE_FONTE`)."""
        vistos = self.__dict__.setdefault("_convites_guardados", set())
        if remetente in vistos:
            return
        vistos.add(remetente)
        from pathlib import Path

        import cv2
        arquivo = (Path("logs") / "avisos" / f"{time.strftime('%Y%m%d-%H%M%S')}"
                   f"-{self._meu_nick}-convite-nao-visto.png")
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        if cv2.imwrite(str(arquivo), quadro):
            self.ctx.log.warning(
                "Convite de '%s' anunciado e a caixa não foi reconhecida na "
                "imagem; quadro em %s", remetente, arquivo)

    def _clicar_no_ok(self, ponto: tuple[int, int]) -> None:
        self._sem_prova = None
        self.ctx.click(ponto)
        self.ctx.tick(0.5)

    def _aceitar(self, ponto: tuple[int, int], motivo: str) -> None:
        """O aceite SEM confirmação possível: aqui o clique é o aceite."""
        self._accepted += 1
        self.ctx.log.info("Convite de time ACEITO (%s no total) — %s @ %s",
                          self._accepted, motivo, ponto)
        self._clicar_no_ok(ponto)

    def _recusar(self, ponto: tuple[int, int], motivo: str) -> None:
        self._recusados += 1
        self.ctx.log.info("Convite de time RECUSADO (%s no total) — %s",
                          self._recusados, motivo)
        self.ctx.click(ponto)
        self.ctx.tick(0.5)

    @property
    def accepted(self) -> int:
        return self._accepted

    @property
    def refused(self) -> int:
        return self._recusados
