"""O que a HH faz FORA da cave, entre uma run e a seguinte.

=========================================================================
POR QUE ISTO É UM MÓDULO
=========================================================================

São três decisões independentes que só têm em comum o MOMENTO -- depois de a
saída da cave ser confirmada, com a bolsa cheia e o personagem em segurança:

  * jogar o lixo fora (o que o NPC da HH não compra);
  * vender o resto;
  * decidir se a bolsa pede venda agora.

Nenhuma delas fala com a máquina de estados, e nenhuma precisa saber em que
trecho a run parou. Ficavam soltas em `HHRoutine` porque foram nascendo lá.

=========================================================================
A ORDEM É VENDER E DEPOIS DELETAR
=========================================================================

INVERTIDA EM 09/09/2026, por regra do usuário: *"ele deveria vender logo antes
de deletar os itens, pois assim já limpa um pouco do inventario e facilita na
hora de deletar"*. A venda tira o VOLUME MAIOR num gesto só -- o NPC compra a
maior parte do drop --, e a deleção, que é item a item por template, passa a
varrer uma bolsa curta.

ERA O CONTRÁRIO, e o argumento de então está registrado em
`docs/decisoes/hh.md` §24: lixo que o NPC não compra, parado no slot
configurado, trava a passada da venda, que clica sempre na mesma posição
contando que os itens SUBAM. Isso continua verdade, e é o preço aceito -- a
venda tem teto de passadas e não gira para sempre, e a limpa da run seguinte
tira o lixo antes que ele custe de novo.

Quem executa a ordem é `HHRoutine._do_manutencao` (entre runs) e
`HHRoutine._vender_e_limpar_na_largada` (na porta, antes de entrar).
"""
from __future__ import annotations

from ...core.bolsa_pela_memoria import avisar_se_a_venda_nao_liberou, poucas_vagas
from .. import deletador
from ..context import BotContext, StopRequested

# Teto de ESC e espera entre eles: NÃO medidos (chute conservador); medir no jogo.
TETO_DE_ESC_ANTES_DA_BOLSA = 3
PASSO_DO_ESC_ANTES_DA_BOLSA = 0.25


class ManutencaoDaHH:
    """Descarte e venda entre runs. Recebe as peças; não as constrói."""

    def __init__(self, ctx: BotContext, vendedor) -> None:
        self.ctx = ctx
        self.vendedor = vendedor
        # Em que número de run foi a última venda. Zero = nunca vendeu nesta
        # sessão, e aí o teto por contagem já vale na primeira volta.
        self.runs_na_ultima_venda = 0
        # Ver `bolsa_pela_memoria.avisar_se_a_venda_nao_liberou`.
        self.venda_nao_liberou = False
        # ===================================================================
        # DUAS TRAVAS "UMA VEZ POR RUN", E ELAS EXISTEM POR CAUSA DE UM LAÇO
        # ===================================================================
        #
        # MEDIDO no log de 08/09/2026, 13:36: o bot ficou girando entre
        # `PREPARAR` e `MANUTENCAO` a cada ~2 s, apagando lixo e tentando
        # vender, sem sair do lugar, até o usuário desligar a HH:
        #
        #     manutencao  Limpeza da bolsa: 0 item(ns) deletado(s)
        #     manutencao  HH: não abri a janela de venda do Roaming Apothecary
        #     manutencao  HH: manutenção feita; próxima run
        #     preparar    HH: a bolsa pede venda antes de entrar
        #     manutencao  Limpeza da bolsa: 0 item(ns) deletado(s)
        #     ...
        #
        # A MECÂNICA DO LAÇO: `_do_preparar` manda ir vender quando a bolsa
        # pede; a `MANUTENCAO` tenta, não consegue (faltava o template do link),
        # e volta para `PREPARAR` -- que pergunta a mesma coisa e recebe a mesma
        # resposta. A bolsa continua cheia, então a condição nunca muda.
        #
        # Regra do usuário: *"o deletar não deve ficar tentando varias vezes,
        # apenas 1 vez"*. E a mesma disciplina vale para a ida ao vendedor: uma
        # tentativa por run. Se ela não resolveu, insistir no mesmo instante não
        # vai resolver -- e girar é pior que entrar com a bolsa cheia, porque
        # girando a conta não farma nada.
        #
        # A CHAVE É `stats.runs`, que sobe uma vez por run (`_saiu` chama
        # `end_run`). Não é contador novo: é o mesmo que a venda por contagem
        # de runs já usava. `-1` para a primeira passada de cada sessão valer.
        self.runs_na_ultima_limpeza = -1
        # A IDA AO VENDEDOR DA LARGADA já aconteceu? Zerada por `a_hh_comecou`.
        self.ja_vendi_ao_comecar = False
        # A limpa de bolsa DESTA LARGADA já aconteceu? Zerada por
        # `a_hh_comecou`, a cada vez que o farm da HH é ligado.
        self.ja_limpei_ao_comecar = False

    # ==================================================================
    # A decisão
    # ==================================================================

    def precisa_vender(self) -> bool:
        """Já passaram runs demais desde a última venda?

        =================================================================
        UMA FONTE SÓ, E A BOLSA NÃO É ELA
        =================================================================

        Regra do usuário, 09/09/2026: *"ignore a leitura de quantidade de itens
        no inventário, pois esse valor é instável e gera falhas"*.

        E O BC JÁ TINHA CHEGADO NESSA CONCLUSÃO -- `BCVendor` diz, desde antes
        da HH existir: *"o antigo gatilho por espaço livre da bolsa (folga) foi
        REMOVIDO: a leitura de itens da bolsa mostrou ser imprecisa e o bot
        nunca acionava a venda por esse caminho"*. A HH tinha reintroduzido o
        gatilho, e com ele o problema.

        A CONTAGEM DE ITENS CONTINUA SENDO LIDA -- para o LOG (`vendedor.py`
        mostra a bolsa antes e depois da venda) e para o painel de diagnóstico.
        O que ela deixou de fazer é DECIDIR. Medir e decidir são coisas
        diferentes, e é a segunda que uma leitura instável não pode fazer.

        Ver `docs/decisoes/venda.md`, "Os dois gatilhos da venda".

        A BOLSA QUASE CHEIA ANTECIPA A META (usuário, 30/11/2026). Quem decide aí
        é a leitura PELA LUA (`core/bolsa_pela_memoria.poucas_vagas`, medida em
        11 contas), não a contagem instável de cima, que segue só no log.
        """
        ctx = self.ctx
        desde = ctx.stats.runs - self.runs_na_ultima_venda
        meta = ctx.settings.hh.vendor.runs_before_selling
        if desde >= meta:
            return True
        vagas = None if self.venda_nao_liberou else poucas_vagas(ctx)
        if vagas is not None:
            ctx.log.info("HH: só %s casa(s) livre(s) na bolsa depois de %s run(s) "
                         "(meta %s): vou vender.", vagas, desde, meta)
        return vagas is not None

    def precisa_descartar(self) -> bool:
        """Ainda não apaguei lixo nesta run?

        DELETAR E VENDER SÃO COISAS DIFERENTES, e o usuário foi explícito:
        *"são coisas diferentes deletar e vender"*. O descarte apaga o que o
        NPC não compra; a venda troca por ouro o que ele compra. Um não
        substitui o outro, e um não deve ser repetido porque o outro falhou.
        """
        return self.ctx.stats.runs != self.runs_na_ultima_limpeza

    def anotar_o_descarte(self) -> None:
        """Marca que o lixo desta run já foi apagado. A limpa da largada não repete."""
        self.runs_na_ultima_limpeza = self.ctx.stats.runs
        self.ja_limpei_ao_comecar = True

    def vender_ao_comecar(self) -> int:
        """A venda da LARGADA, na porta da cave. Uma vez por largada.

        =================================================================
        AQUI, E NÃO NO `PREPARAR`
        =================================================================

        Regra do usuário, 09/09/2026: *"ao iniciar a rotina de HH, o bot deve se
        deslocar até a coordenada próxima estipulada e executar a venda. Isso
        deve ocorrer obrigatoriamente antes de iniciar o loop de tentativas de
        entrada na instância"*.

        E É O ÚNICO LUGAR EM QUE ELA FUNCIONA: `PONTO_DA_VENDA` (-343,-294)
        fica a ~6 unidades do `PONTO_DA_ENTRADA` (-342,-288) -- perto o
        bastante para os últimos passos serem locais, longe o bastante para o
        clique no vendedor exigir que se ANDE até lá. Quem leva o personagem
        para essa vizinhança é o `ATE_A_PORTA`. Chamada no `PREPARAR`, como
        estava em 08/09/2026, ela tentava encostar num ponto a centenas de
        unidades de distância.

        E QUEM VOLTA PARA A ENTRADA é `HHRoutine._vender_e_limpar_na_largada`,
        depois do descarte: a rajada de entrada recusa o clique de fora do
        ponto da porta (§29).

        DIRETA, e não pelo estado `MANUTENCAO`: mandar o estado para lá e voltar
        criaria o vai-e-volta que já custou um laço (ver §22). Aqui o gesto é
        chamado e pronto -- o personagem já está na vizinhança certa.
        """
        if self.ja_vendi_ao_comecar:
            return 0
        self.ja_vendi_ao_comecar = True
        self.ctx.log.info(
            "HH: venda da largada, antes de tentar entrar -- a bolsa pode "
            "estar cheia de antes de o bot abrir.")
        vendidos = self.vender()
        # A COTA DE RUNS RECOMEÇA DAQUI quando a venda pôde acontecer. Impedida,
        # não conta -- ver `a_venda_esta_impedida`.
        if not self.a_venda_esta_impedida:
            self.anotar_a_venda()
        return vendidos

    def anotar_a_venda(self) -> None:
        """Marca que a venda aconteceu nesta run. A venda da largada não repete."""
        self.runs_na_ultima_venda = self.ctx.stats.runs
        self.venda_nao_liberou = avisar_se_a_venda_nao_liberou(self.ctx)
        self.ja_vendi_ao_comecar = True

    # ==================================================================
    # O descarte
    # ==================================================================

    def descartar_o_lixo(self) -> int:
        """Apaga da bolsa o lixo que o NPC da HH não compra.

        =================================================================
        DUAS TRAVAS, E AS DUAS SÃO DELIBERADAS
        =================================================================

        A SELEÇÃO DA CONTA (`hh.apagaveis`) é o único interruptor. A flag
        `hh.deletar_lixo` saiu em 25/10/2026 (decisão do usuário): *"o bot
        sempre vai jogar o lixo fora [...] caso o usuario nao queira jogar item
        fora, é só ele nao escolher nenhum item para deletar"*. Seleção vazia
        não abre a bolsa.

        A PASTA É SÓ DA HH (`deletador.PASTA_DO_LIXO_DA_HH`). A lista global
        (`deletar/`) serve o APP e a BC, e o que é lixo numa cave é mercadoria
        na outra -- uma lista só apagaria em todo lugar.

        NUNCA DERRUBA A RUN. `limpar_a_bolsa` não levanta e tem teto próprio;
        aqui o `except` cobre o resto, porque perder a run por causa de uma
        limpeza de bolsa seria trocar o certo pelo acessório.
        """
        ctx = self.ctx
        if not ctx.settings.hh.apagaveis:
            return 0

        tecla = ctx.settings.keys.inventory
        if not tecla:
            ctx.log.warning(
                "HH: há item marcado para apagar, mas a tecla do inventário "
                "está vazia. Sem ela não há bolsa para abrir.")
            return 0

        try:
            self._fechar_janelas_da_frente()
            apagados = deletador.limpar_a_bolsa(
                ctx, tecla, pasta=deletador.PASTA_DO_LIXO_DA_HH)
        except StopRequested:
            raise
        except Exception as exc:
            ctx.log.warning("HH: descarte de lixo falhou (segue a run): %s", exc)
            return 0

        ctx.log.info("HH: %s item(ns) de lixo apagado(s) da pasta %s",
                     apagados, deletador.PASTA_DO_LIXO_DA_HH.name)
        return apagados or 0

    def limpar_entre_bosses(self, rotulo: str) -> int:
        """O MESMO descarte, DENTRO da cave, depois de um ponto (menos o último).

        Regra do usuário, 14/12/2026: *"isso vai servir para quem tem pouco
        espaço na bag, vai ajudar a nao perder itens no caminho"*. Só o
        deletador: a venda só existe fora da cave. Opt-in por
        `hh.limpar_entre_bosses`; só a HH tem vários bosses na mesma run.

        Quem chama já saiu de batalha (a cura só termina fora dela) e ainda não
        montou. Não mexe na cota de `precisa_descartar`: o descarte da
        `MANUTENCAO` depois da run continua no mesmo ritmo.
        """
        if not self.ctx.settings.hh.limpar_entre_bosses:
            return 0
        self.ctx.log.info("HH: limpeza da bolsa entre bosses, depois do %s", rotulo)
        return self.descartar_o_lixo()

    def _fechar_janelas_da_frente(self) -> None:
        """ESC enquanto a memória acusar janela aberta (diálogo do NPC que ficou
        após a venda cobre a bolsa e o deletador não acha os itens).

        O ESC ALTERNA: com a tela limpa ele ABRE o menu do sistema. Por isso só
        sai com `algum_painel_aberto()` verdadeiro, e se pergunta depois de cada
        tecla (`Memory.algum_painel_aberto`). Pior caso: 3 teclas.
        """
        ctx = self.ctx
        for _ in range(TETO_DE_ESC_ANTES_DA_BOLSA):
            if not ctx.memory.algum_painel_aberto():
                return
            ctx.log.info("HH: janela aberta antes da bolsa; ESC")
            ctx.press("ESC")
            ctx.tick(PASSO_DO_ESC_ANTES_DA_BOLSA)

    def a_hh_comecou(self) -> None:
        """O farm da HH foi LIGADO. A limpa da largada volta a valer.

        POR QUE ISSO PRECISA DE UM GESTO EXPLÍCITO: a rotina da HH é criada uma
        vez e GUARDADA pelo supervisor (`_rotina_da_hh`), porque o estado dela
        diz em que trecho a run está. Ela sobrevive a desligar e ligar o farm --
        e com ela sobrevivia a memória de que a limpa já tinha acontecido.

        Medido pelo usuário em 08/09/2026: *"estou testando desativar HH e
        ativar de volta para ver se esta limpando corretamente o inventario com
        o delete, mas nao esta executando sempre"*. A primeira largada limpava;
        as seguintes, não.
        """
        self.ja_limpei_ao_comecar = False
        self.ja_vendi_ao_comecar = False
        # O `Input` pode ser outro depois de um relogin: a contagem liga aqui.
        self.ctx.input.ao_apertar = self.vendedor.contar_tecla

    def descartar_o_lixo_ao_comecar(self) -> int:
        """A limpa da LARGADA, na porta da cave. Uma vez por largada.

        Regra do usuário, 08/09/2026: *"quando começa o bot, ao chegar na
        posição de entrar em HH voce faz a primeira limpa, para caso o usuario
        ja esteja com o inventario cheio"*, e no mesmo dia: *"ajusta para
        sempre que eu der inicio ao bot HH ele abrir o inventario e tentar
        fazer a limpa"*.

        POR QUE NA PORTA E NÃO DENTRO. Bolsa cheia na largada não é lixo desta
        run -- é o que estava lá antes de o bot abrir, e pode ser o suficiente
        para a run inteira não ter onde guardar drop. Limpar já dentro da cave
        seria descobrir o problema depois de ele custar.

        UMA VEZ POR LARGADA, e não por run: o descarte de cada run acontece na
        `MANUTENCAO`, logo depois de sair. Repetir aqui abriria a bolsa de novo
        a cada volta para nada.

        A memória é do objeto e morre com o bot -- o usuário pediu assim em
        04/09/2026: *"não precisa ser persistente, só verificar enquanto esta
        com o bot aberto"*. Quem a zera a cada largada é `a_hh_comecou`.
        """
        if self.ja_limpei_ao_comecar:
            return 0
        self.ja_limpei_ao_comecar = True
        self.ctx.log.info("HH: primeira limpa da bolsa antes de entrar.")
        return self.descartar_o_lixo()

    # ==================================================================
    # A venda
    # ==================================================================

    def vender(self) -> int:
        """A venda no `Roaming Apothecary`, do lado de fora da cave."""
        ctx = self.ctx
        ctx.log.info("HH: indo vender no %s", self.vendedor.NOME_DO_VENDEDOR)
        vendidos = self.vendedor.vender()
        ctx.log.info("HH: %s slot(s) vendido(s)", vendidos)
        if not self.a_venda_esta_impedida:
            self.vendedor.repor_pocoes()
        return vendidos

    @property
    def a_venda_esta_impedida(self) -> bool:
        """A última venda não pôde nem ser TENTADA.

        =================================================================
        "VENDEU ZERO" E "NÃO PUDE VENDER" SÃO ESTADOS DIFERENTES
        =================================================================

        Medido no log de 08/09/2026, depois de o usuário pôr `1 run` para
        testar:

            HH: indo vender no Roaming Apothecary
            HH: não tenho o template do link de vender (link_sell_item.png)
            HH: não abri a janela de venda do Roaming Apothecary
            HH: 0 slot(s) vendido(s)
            HH: manutenção feita; próxima run

        A decisão de vender estava CERTA -- ela disparou nas três runs
        seguintes à mudança. O que faltava era o PNG do link.

        E aí vem o defeito que isto conserta: `anotar_a_venda` era chamada de
        qualquer forma, então a run passava a contar como "vendeu". Com o
        padrão de 5 runs, a tentativa seguinte só voltaria 5 runs depois -- e o
        log daria a impressão de que a venda estava acontecendo.
        """
        # O botão Sell abaixo da tela (17/10/2026, HH de um amigo em 1280x689)
        # é o mesmo caso: a venda não pôde ser feita, não "vendeu zero".
        return bool(getattr(self.vendedor, "faltou_o_template", False)
                    or getattr(self.vendedor, "sell_fora_da_tela", False))


__all__ = ["ManutencaoDaHH"]
