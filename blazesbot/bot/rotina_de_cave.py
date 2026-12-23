"""O LAÇO DE UMA CAVE -- o esqueleto que o BC e a HH repetiam.

=========================================================================
DEPENDÊNCIA CRUZADA -- de onde veio, quem usa, o que NÃO veio
=========================================================================

Promovido em 26/09/2026 (auditoria de 25/09, decisão Q17 do grilling).
`BossRushRoutine.run` (`bot/bc`) e `HHRoutine.run` (`bot/hh`) eram o MESMO laço
em 164 e 111 linhas -- e já tinham divergido. Só o BC tinha o cronômetro e o
tempo por estado no log; a HH ganhou os dois aqui. E só o BC limpava o contexto
do log ao sair -- no `finally`, o que apagava a fase ANTES de o supervisor
gravá-la no Histórico de Quedas: toda queda do BC ia para lá sem dizer o que
ele estava fazendo. Aqui a limpeza é só na saída limpa.

QUEM USA: as duas rotinas de cave, por herança. MEXER AQUI MEXE NAS DUAS.

O QUE FICOU EM CADA CAVE, e por quê:

  * a mensagem de largada, e o que roda antes do laço e a cada volta (a venda da
    largada do BC; o `a_hh_comecou` e o contador de voltas da HH) -- são regra
    de cave, e entram pelos GANCHOS abaixo;
  * os PASSOS ENTRE ESTADOS -- números medidos e diferentes nas duas (0,06/0,15
    no BC, 0,05/0,4 na HH); cada cave diz os seus;
  * a transição de falha (`_falhar`): o BC conta falhas seguidas, a HH não.
    As duas ligam `_falhou`, que é o que o laço comum usa para a conta PARADA
    POR PROBLEMA (`_apurar_o_problema`, a bolinha amarela).

O CONTRATO DE QUEM HERDA está declarado na classe, e o `tests/test_sem_chamada_
orfa.py` o confere. O despacho é pela convenção `_do_<estado em minúsculas>`,
que as duas caves já seguiam -- `tests/test_rotina_de_cave.py` confere que todo
estado tem o seu.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from ..core import diario, logmodo, reinicio_seguro, stats_diarias, teclas_do_jogo
from ..core.cronometro import cronometro
from . import caminho_do_jogo
from .context import Disconnected, FarmDesligado, StopRequested
from .morte import anotar_morte_da_cave, morte_confirmada
from .navegacao import PersonagemMortoNoPortao

# Um estado que segue no mesmo lugar por mais que isto (segundos) também vai
# para o log -- é o sinal de um estado que está repetindo (luta que não fecha,
# porta cheia). É LIMIAR de log, não espera: por isso fica fora do `TEMPOS.md`.
LIMIAR_DO_ESTADO_LONGO = 5.0

# Falhas seguidas que fazem a conta contar como PARADA (bolinha amarela). É o
# mesmo 4 com que o BC já reavaliava de onde está e anotava
# "falhas-em-sequencia" no diário -- um número só, lido pelos dois.
FALHAS_EM_SEQUENCIA = 4

# De quanto em quanto (segundos) o TEMPO RODANDO vai para o disco
# (`stats_diarias.tempo_rodando_seconds`). Não é espera: é a cadência da
# gravação, e o que ela limita é quanto se perde se o processo morrer sem sair
# do laço. A tela soma o pedaço ainda não gravado (`ctx.tempo_rodando_desde`).
CADENCIA_DE_GRAVAR_O_TEMPO_RODANDO = 60.0


def gravar_o_tempo_rodando(ctx, parar: bool) -> None:
    """Grava no disco o tempo rodando desde a última marca; `parar` desliga o
    relógio (`ctx.tempo_rodando_desde = None`), senão ele segue desta marca.

    DEPENDÊNCIA CRUZADA: o laço de toda cave (`_contar_o_tempo_rodando`) e o
    portão do reseter (`bot/espera_do_reseter.py`), que PARA o relógio enquanto
    a cave é impossível -- reseter fora do ar.
    """
    desde = getattr(ctx, "tempo_rodando_desde", None)
    if desde is None:
        return
    agora = time.time()
    stats_diarias.registrar_tempo_rodando(stats_diarias.chave(ctx.account), agora - desde)
    ctx.tempo_rodando_desde = None if parar else agora

# A CAVE PRESA SEM FECHAR RUN (log de um amigo, 23/10/2026: 6h46 na porta da BC
# sem abrir o diálogo; depois 55 min com uma caixa na frente da venda e a Fay sem
# abrir). Decisão do usuário: NUNCA fechar o jogo com o personagem no mundo (a
# fila de login custa horas); primeiro "mexer na resolução" — um vai-e-volta da
# janela em degraus LENTOS, que devolve o tamanho que ele deixou —, e se nem
# isso destravar, PARAR e avisar. O teto é a mesma 1 h que a BC já dá para
# entrar (`bc/routine.MAX_SEGUNDOS_ENTRADA`); a cave que não declara fica fora.
# ponytail: o vai-e-volta não foi medido destravando nada — é a hipótese do
# usuário; se o log mostrar que nunca ajuda, sai e o freio para direto.
UMA_HORA_SEM_FECHAR_RUN = 60 * 60.0
# Desligar de fato só com 8 h sem fechar run, contadas do mesmo começo (decisão
# do usuário, 13/11/2026: 2 h desligou o BC do Bob numa madrugada; o vai-e-volta
# continua em 1 h).
HORAS_SEM_FECHAR_RUN_PARA_DESLIGAR = 480 * 60.0
ENCOLHER_NO_VAI_E_VOLTA = 64          # px: 4 degraus de 16 do arrasto do login
DEGRAUS_DO_VAI_E_VOLTA = 4
PAUSA_DO_DEGRAU_LENTO = 0.5


class RotinaDeCave:
    """O laço de estados de uma cave. Quem herda diz QUAL cave e o que é dela."""

    # -- o que cada cave declara --------------------------------------------
    NOME: str = ""              # "BC" / "HH": prefixo do log e da telemetria
    CAVE: str = ""              # `ctx.cave_em_farm` -- o interruptor desta cave
    LARGADA: str = ""           # o motivo do F12 preso na largada
    PASSO_DENTRO: float = 0.0   # a pausa entre estados, dentro e fora da cave
    PASSO_FORA: float = 0.0
    ESTADO_INICIAL: Any = None
    ESTADO_DE_RECUPERAR: Any = None
    ESTADOS_DENTRO_DA_CAVE: frozenset = frozenset()
    # Onde o F12 fica solto para ver os aliados (usuário, 19/12/2026: Hollow e CWC).
    ESTADOS_SEM_F12: frozenset = frozenset()
    # Onde o reinício do bot NÃO pode parar a cave (regra do usuário, 29/11/2026):
    # no boss, o personagem largado parado morre. Ver `_pode_reiniciar_agora`.
    # `None` (não declarou): a cave INTEIRA conta como boss -- o padrão seguro,
    # e o do Hollow, cujos blocos de instância já incluem o boss.
    ESTADOS_DE_BOSS: frozenset | None = None
    # Exceções que são DESFECHO, não defeito (hoje: a equipe do PCP abortou a
    # run). Viram `_falhar` -> RECUPERAR sem traceback. Vazio no BC e na HH.
    ABORTOS_DE_ESTADO: tuple[type[BaseException], ...] = ()

    # -- o contrato de quem herda (declarado para ser lido, não adivinhado) -
    ctx: Any
    state: Any
    esconder: Any
    combat: Any

    def _guard(self) -> None:
        """Parar, pausar e o watchdog ENTRE estados. Quem herda fornece."""
        raise NotImplementedError

    def _falhar(self, mensagem: str, *args: object) -> None:
        """A transição de falha. Quem herda fornece (o BC conta as seguidas)."""
        raise NotImplementedError

    # -- os ganchos: o que é regra de cave, e não de laço -------------------
    def _pode_reiniciar_agora(self) -> bool:
        """Este é ponto seguro para o reinício do bot (`core/reinicio_seguro`)?

        Fora do boss, sim (usuário, 29/11/2026). No boss, a cave segue até ele
        acabar: parada ali, a conta apanha até o processo novo voltar -- a xAther
        morreu assim duas vezes, largada no ponto do Purple (28 e 29/11/2026).
        No ÚLTIMO trecho da HH (quem tem `progresso`, `hh/progresso.py`), só
        depois de sair da cave. Mora aqui porque `hh/routine.py` está no teto.
        """
        boss = self.ESTADOS_DE_BOSS
        if self.state in (self.ESTADOS_DENTRO_DA_CAVE if boss is None else boss):
            return False
        progresso = getattr(self, "progresso", None)
        return not (progresso is not None
                    and self.state in self.ESTADOS_DENTRO_DA_CAVE
                    and progresso.trecho >= progresso.total - 1)

    def _anunciar_a_largada(self) -> None:
        """A linha de log da largada."""

    def _antes_do_laco(self) -> None:
        """Roda depois de escolher o estado inicial e antes do F12 preso."""

    def _ao_comecar(self) -> None:
        """Roda já com `farming` ligado, antes da primeira volta."""

    def _pet_na_largada(self) -> None:
        """A PRIMEIRA coisa de toda cave: fora dela e sem pet, invoca e segue.

        Pedido do usuário (15/11/2026, "tem que ser padrão"). Antes, HH e PCP só
        invocavam ao entrar na cave. "Fora" é a prova do motor de cada cave
        (`_esta_fora_da_cave`) OU Stone City: a da HH só prova a porta (x e y
        negativos) e a do PCP só Cloud Island, e a cidade é fora de toda cave.
        "Não sei" não age, nem o `pet_active()` None (memória primeiro). Dentro
        da cave quem cuida é a própria rotina. Fora da cave, desmontar só por
        pet inativo é a regra de `combate.DESMONTAR_FORA_DA_CAVE_SO_SEM_PET`, e
        o `ensure_pet` desmonta.
        """
        ctx, combat = self.ctx, getattr(self, "combat", None)
        if not hasattr(combat, "ensure_pet") or not ctx.settings.pet.summon_on_login:
            return
        prova = getattr(combat, "_esta_fora_da_cave", None)
        if not ((prova is not None and prova())
                or caminho_do_jogo.em_stone_city(ctx)):
            return
        if ctx.memory.pet_active() is False:
            ctx.log.info("%s: pet inativo na largada, fora da cave: invocando",
                         self.NOME)
            combat.ensure_pet()

    def _a_cada_volta(self) -> None:
        """Roda a cada volta, antes do estado."""

    def _f12_do_estado(self) -> None:
        """Solta o F12 ao entrar em `ESTADOS_SEM_F12` e prende de novo ao sair."""
        if not self.ESTADOS_SEM_F12:
            return
        mostrar = self.state in self.ESTADOS_SEM_F12
        if mostrar and not self.ctx.aliados_a_vista:
            self.esconder.soltar(f"dentro da cave, {self.NOME}")
        elif not mostrar and self.ctx.aliados_a_vista:
            self.esconder.prender(f"fora da cave, {self.NOME}")

    # -- a cave PRESA: sem fechar run por `TETO_SEM_FECHAR_RUN` -----------------
    TETO_SEM_FECHAR_RUN: float | None = None       # BC e HH: `UMA_HORA_SEM_FECHAR_RUN`
    _progresso: tuple[float, int, bool] = (0.0, 0, False)   # (desde, runs, já mexeu)

    def _vigiar_o_progresso(self) -> None:
        """Run fechada zera o relógio. Estourou: 1ª vez, vai-e-volta da janela;
        2ª, a conta PARA com o motivo na tela (`_desligar_a_funcao`)."""
        desde, runs, mexeu = self._progresso
        agora, feitas = time.monotonic(), self.ctx.runs_completed
        if feitas != runs:
            self._progresso = (agora, feitas, False)
            return
        if self.TETO_SEM_FECHAR_RUN is None or agora - desde < self.TETO_SEM_FECHAR_RUN:
            return
        minutos = self.TETO_SEM_FECHAR_RUN / 60
        if not mexeu:
            self.ctx.log.warning("%s: %.0f min sem fechar run — mexo na resolução "
                                 "(vai e volta, devagar) antes de desistir.", self.NOME, minutos)
            self._progresso = (desde, feitas, True)
            self._mexer_na_resolucao()
            return
        if agora - desde < HORAS_SEM_FECHAR_RUN_PARA_DESLIGAR:
            return
        from .prova_de_travamento import guardar

        guardar(self.ctx, "cave-presa")
        self._desligar_a_funcao(
            f"{HORAS_SEM_FECHAR_RUN_PARA_DESLIGAR / 60:.0f} min sem fechar run (no estado {self.state.name}), "
            "e mexer na resolução não destravou. A conta fica online e parada: veja "
            f"o que está na tela e ligue o {self.NOME} de novo.")

    def _mexer_na_resolucao(self) -> None:
        """Encolhe a janela do jogo em degraus lentos e volta ao tamanho de antes
        (o que o usuário deixou). Só a janela conferida como o jogo."""
        import win32gui

        from ..core.janelas import arrastar_o_cliente

        ctx = self.ctx
        if not ctx.input._janela_confiavel():
            return
        esq, topo, dir_, baixo = win32gui.GetWindowRect(ctx.hwnd)
        _, _, largura, altura = win32gui.GetClientRect(ctx.hwnd)
        moldura = ((dir_ - esq) - largura, (baixo - topo) - altura)
        antes = (largura, altura)
        menor = (largura - ENCOLHER_NO_VAI_E_VOLTA, altura - ENCOLHER_NO_VAI_E_VOLTA)

        def devagar(_):
            ctx.tick(PAUSA_DO_DEGRAU_LENTO)

        try:
            arrastar_o_cliente(ctx.hwnd, esq, topo, antes, menor, moldura,
                               DEGRAUS_DO_VAI_E_VOLTA, devagar)
        finally:
            arrastar_o_cliente(ctx.hwnd, esq, topo, menor, antes, moldura,
                               DEGRAUS_DO_VAI_E_VOLTA, lambda _: time.sleep(PAUSA_DO_DEGRAU_LENTO))
        _, _, depois_l, depois_a = win32gui.GetClientRect(ctx.hwnd)
        ctx.log.info("%s: vai-e-volta da janela feito: %sx%s -> %sx%s -> %sx%s.", self.NOME,
                     *antes, *menor, depois_l, depois_a)

    def _fora_da_rota(self) -> bool | None:
        """Na largada, o personagem está FORA de qualquer rota desta cave?
        `None` = não dá para dizer (nome ilegível) — e aí nada se gasta."""
        return None

    def _janela_de_venda(self) -> Any:
        """A `JanelaDeVenda` desta cave: é ela que sabe voltar à cidade."""
        return None

    # -- a largada FORA DA ROTA (usuário, 21/10/2026) ------------------------
    def _voltar_a_rota_na_largada(self) -> None:
        """Fora de qualquer rota conhecida ao começar: Guild Token, depois
        Return Charm, até Stone City (`bot/retorno_a_cidade.py`). Nada
        funcionou: AVISA na tela e DESATIVA a função desta conta — de longe,
        sem item, a cave não se alcança (decisão do usuário). Só na LARGADA:
        o SITUAR é reentrado a cada falha, e ali viraria laço de gastar pedra.
        EXCEÇÃO: a HH chama também do ATE_A_PORTA antes de procurar a Fay -- fora
        de Stone City ela não existe, e a conta06 procurou 2 h (31/10/2026);
        lá a pedra só gasta quando o desfecho seria viagem impossível.
        Morto não decide (o reviver põe o personagem noutro lugar)."""
        ctx = self.ctx
        janela = self._janela_de_venda()
        try:
            vivo = (ctx.memory.hp() or 0) > 0
        except Exception:
            vivo = False
        if janela is None or not vivo or not self._fora_da_rota():
            return
        pos, nome = ctx.memory.position(), ctx.memory.location()
        # Stone City é rota de toda cave: o jogo dizendo que é, nada se gasta.
        if caminho_do_jogo.zona_atual(ctx) == "Stone City":
            ctx.log.info("%s: a memória diz %r em %s, mas o jogo diz Stone City; "
                         "sigo sem gastar item de retorno.", self.NOME, nome, pos)
            return
        ctx.log.warning("%s: fora da rota na largada (%r em %s) — volto a Stone "
                        "City pelo Guild Token ou pelo Return Charm.", self.NOME, nome, pos)
        if janela.voltar_para_a_cidade():
            return
        motivo = (f"fora da rota do {self.NOME} ({nome!r} em {pos}) e nem o Guild "
                  "Token nem o Return Charm me levaram a Stone City (tecla não "
                  "cadastrada, recarga ou sem pedra). Leve o personagem para a "
                  f"rota ou cadastre a tecla, e ligue o {self.NOME} de novo.")
        self._desligar_a_funcao(motivo)

    def _desligar_a_funcao(self, motivo: str, informativo: bool = False) -> None:
        """Desliga a função desta conta (ela fica ONLINE, parada) e avisa na tela.

        Promovido da largada fora da rota quando o PCP precisou do mesmo desfecho
        (reviver que não pega): ONDE a conta não consegue seguir sozinha, ela não
        insiste a noite toda -- para, com o motivo na tela. QUEM USA: a largada
        da BC/HH e a morte do PCP. MEXER AQUI MEXE NAS TRÊS.
        """
        ctx = self.ctx
        (ctx.log.info if informativo else ctx.log.error)("%s: %s", self.NOME, motivo)
        ctx.motivo_da_parada = motivo           # `guardas_da_sessao.motivo_da_parada`
        ctx.config.definir_funcao_da_conta(ctx.account, "")
        try:
            ctx.config.save()
        except Exception as exc:
            ctx.log.warning("Não consegui salvar a configuração: %s", exc)
        raise FarmDesligado(motivo)

    # -- o Histórico de Mortes ------------------------------------------------
    # O último estado em que o personagem estava VIVO, e se a morte atual já foi
    # para o histórico. Atributos de classe = o valor de partida de cada rotina.
    _fase_viva: str | None = None
    _morte_anotada: bool = False

    def _vigiar_a_morte(self) -> None:
        """Grava cada morte UMA vez no Histórico de Mortes (`core/mortes.py`).

        AQUI, NO LAÇO, porque é o único funil das duas caves: o BC vê a morte no
        `_guard`, a HH dentro dos estados (`_falhar("morri ...")`), e as duas
        acabam em RECUPERAR. A FASE é a do último estado vivo -- quando a morte é
        vista o estado já virou RECUPERAR, e o cartão diria "se recuperando".

        A MORTE É A MESMA REGRA DO APP (`morte.morte_confirmada`: zero em duas
        leituras seguidas) -- zero aparece de passagem em troca de mapa, e as
        caves trocam de mapa a cada run.

        A TRAVA SÓ CAI COM VIDA CONFIRMADA (`hp > 0`): o reviver que falha volta
        a ver o mesmo cadáver na volta seguinte, e isso não é morte nova. Vida
        ilegível (`None`) não decide nada. Vivo, é uma leitura de memória por volta.
        """
        def ler():
            try:
                return self.ctx.memory.hp()
            except Exception:
                return None

        hp = ler()
        if hp is None:
            return
        if hp > 0:
            self._morte_anotada = False
            if self.state is not self.ESTADO_DE_RECUPERAR:
                self._fase_viva = self.state.name
            return
        if self._morte_anotada or not morte_confirmada(ler):
            return
        self._morte_anotada = True
        anotar_morte_da_cave(self.ctx, self.NOME, self._fase_viva)

    # -- a conta PARADA POR PROBLEMA (a bolinha amarela da aba Contas) --------
    # Regra do usuário, 13/10/2026: amarelo só quando a conta está REALMENTE
    # parada -- falhas seguidas ou erro na rotina. Morrer e voltar ao ponto NÃO:
    # a função continua. `_falhou` é ligado pelo `_falhar` de cada cave; o laço
    # apura depois de cada estado.
    _falhou: bool = False
    _falhas_seguidas: int = 0
    _estado_em_falha: Any = None
    _runs_na_falha: int = 0

    def _apurar_o_problema(self, anterior: Any, erro: str | None) -> None:
        """Acende ou apaga `ctx.problema` conforme o estado que acabou de rodar.

        ACENDE NA HORA com erro na rotina, e na `FALHAS_EM_SEQUENCIA`-ésima falha
        seguida. APAGA quando a conta volta a andar: o estado que falhou passa
        adiante, ou uma run fecha (a falha pode ter sido contornada por outro
        caminho, e o estado que falhou nem rodar de novo).
        """
        ctx = self.ctx
        falhou = self._falhou or erro is not None
        self._falhou = False
        if falhou:
            # Morte não é problema: o `_falhar("morri ...")` da HH passa por aqui.
            if erro is None and ctx.memory.hp() == 0:
                return
            self._falhas_seguidas += 1
            self._estado_em_falha = anterior
            self._runs_na_falha = ctx.runs_completed
            if erro is not None:
                ctx.problema = erro
            elif self._falhas_seguidas >= FALHAS_EM_SEQUENCIA:
                ctx.problema = (f"{self._falhas_seguidas} falhas seguidas "
                                f"(a última em {anterior.name})")
            return
        andou = anterior is self._estado_em_falha and self.state is not anterior
        if self._falhas_seguidas and (
                andou or ctx.runs_completed != self._runs_na_falha):
            self._falhas_seguidas = 0
            ctx.problema = None

    # -- o TEMPO RODANDO (usuário, 22/10/2026) ---------------------------------
    # Todo o tempo com uma cave ligada e o personagem no jogo, dentro e fora da
    # cave. AQUI porque é o único funil de todas as caves (BC, HH, PCP e as que
    # vierem). Offline não conta: a queda sai do laço, e o relogin roda fora dele.
    def _contar_o_tempo_rodando(self, forcar: bool = False) -> None:
        """Grava o tempo desde a última marca, se passou a cadência (ou `forcar`)."""
        desde = getattr(self.ctx, "tempo_rodando_desde", None)
        if desde is None:
            return
        if forcar or time.time() - desde >= CADENCIA_DE_GRAVAR_O_TEMPO_RODANDO:
            gravar_o_tempo_rodando(self.ctx, parar=forcar)

    # -- o laço -------------------------------------------------------------
    def run(self, max_runs: int | None = None,
            should_continue: Callable[[], bool] | None = None) -> None:
        """Executa ciclos até parada, desconexão ou limite de runs.

        `should_continue` é consultado no início de cada iteração. É assim que
        desligar o farm pela interface tem efeito imediato: a rotina devolve o
        controle num ponto seguro, entre estados, sem interromper uma ação pela
        metade.

        NÃO TRATA `Disconnected`: deixa subir para o supervisor, que é quem sabe
        matar o cliente, relançar e relogar. Login e relogin são a fundação, e
        todo ecossistema usa a MESMA -- ver o `CLAUDE.md`.
        """
        ctx = self.ctx
        # Reinício do DEV armado (`core/reinicio_seguro`): não começa estado novo.
        reinicio_seguro.esperar_na_largada(ctx.tick)
        self._anunciar_a_largada()
        # Começa SITUANDO, nunca preparando: uma conta que já está no meio da
        # cave continua de onde estava, em vez de tentar entrar estando dentro --
        # o que faria o clique cair no chão e tirar o personagem da rota.
        self.state = self.ESTADO_INICIAL

        # Desligar a cave pela interface precisa cortar a fase atual NO MEIO.
        # `farming` é o sinal para `ctx.raise_if_stopped` detonar `FarmDesligado`.
        # O `finally` garante que a flag cai em QUALQUER saída -- senão o laço
        # "online" seguinte re-detonaria a parada e derrubaria a sessão, o
        # oposto do desejado.
        ctx.farming = True
        # QUEM está no ar: é o que faz a parada conferir o interruptor DESTA
        # cave, e não `account.farms`.
        ctx.cave_em_farm = self.CAVE
        ctx.tempo_rodando_desde = time.time()
        self._falhou = False
        self._falhas_seguidas = 0
        ctx.motivo_da_parada = None             # religar limpa o aviso da largada
        self._progresso = (time.monotonic(), ctx.runs_completed, False)
        reinicio_seguro.cave_entrou(True)
        try:
            # Dentro do try e com `farming` já ligado (parada imediata,
            # 08/11/2026): desligar a cave durante o preparo corta na hora.
            self._pet_na_largada()
            self._antes_do_laco()
            # O F12 PRESO JÁ NA LARGADA -- *"no momento que eu clicar em BC ou HH,
            # antes de começar a andar"* (usuário, 10/09/2026). REAFIRMAR É O
            # CORRETO, e não redundância: tecla fisicamente presa repete sozinha, e
            # reenviar recupera o estado quando o cliente o perde (relogin).
            self.esconder.prender(self.LARGADA)
            self._voltar_a_rota_na_largada()
            self._ao_comecar()
            while True:
                if ((should_continue is not None and not should_continue())
                        or (reinicio_seguro.pendente()
                            and self._pode_reiniciar_agora())):
                    ctx.log.info("%s: farm desligado; devolvendo o controle",
                                 self.NOME)
                    break
                if max_runs is not None and ctx.runs_completed >= max_runs:
                    ctx.log.info("Limite de %s runs atingido", max_runs)
                    break

                try:
                    self._guard()
                except self.ABORTOS_DE_ESTADO as exc:
                    # O MESMO DESFECHO do handler (abaixo): o `_guard` do topo é
                    # por onde o membro do PCP vê o líder abortar, na maior parte
                    # do tempo. Sem este ramo a exceção saía de `run()`.
                    ctx.log.warning("%s: %s", self.NOME, exc)
                    self._falhar(str(exc))
                self._vigiar_a_morte()
                # A COMIDA DO PET, CONFERIDA A CADA VOLTA (13/09/2026): só age
                # depois de a refeição passar do prazo, e aí fura o veto do
                # desmonte. (A chamada antiga, que não furava, era custo sem
                # efeito e ficou comentada até então.) O preparo de entrada
                # continua sendo o caminho normal; isto é a rede para quando ele
                # não chega -- venda longa, run retomada. (A disputa da porta é UM
                # handler, nas duas caves, e não passa por aqui: S11-02.)
                self.combat.cuidar_da_comida_no_laco(
                    em_transito=self.state in self.ESTADOS_DENTRO_DA_CAVE)
                self._a_cada_volta()
                self._vigiar_o_progresso()
                self._f12_do_estado()
                # A fase vai para o JSON de dev ANTES do estado rodar: o log do
                # estado sai com ela.
                logmodo.fase(self.state.name.lower())

                anterior = self.state
                handler = getattr(self, f"_do_{anterior.name.lower()}")
                # CRONÔMETRO POR ESTADO: é o número que diz ONDE o tempo da run
                # é gasto (foi assim que apareceu que o trajeto da cave custava
                # 8,6 s por waypoint). A passagem individual vai para o log; o
                # `cronometro` agrega a distribuição (n, mínimo, média, máximo),
                # que é o que mostra se um estado piorou. Custo: ~310 ns.
                comecou = time.time()
                erro = None
                try:
                    with cronometro(f"{self.NOME.lower()}.estado.{anterior.name}"):
                        handler()
                except (StopRequested, Disconnected):
                    # Parar a conta e cair são do supervisor, não daqui.
                    raise
                except PersonagemMortoNoPortao as exc:
                    # O portão da montaria avisando que não há o que insistir:
                    # cadáver não monta. Não é defeito -- sem este ramo sairia
                    # com traceback pelo `except Exception` --, e o desfecho é o
                    # mesmo do `_guard()` ao ver o personagem morto.
                    ctx.log.warning("%s. Indo para RECUPERAR.", exc)
                    self.state = self.ESTADO_DE_RECUPERAR
                except self.ABORTOS_DE_ESTADO as exc:
                    ctx.log.warning("%s: %s", self.NOME, exc)
                    self._falhar(str(exc))
                except FarmDesligado:
                    # DESLIGAR A CAVE NÃO É DEFEITO. `ctx.tick` detona
                    # `FarmDesligado` de dentro da navegação, do combate e da
                    # venda; sem este ramo a exceção subia até o supervisor como
                    # "Erro inesperado na sessão", COM TRACEBACK, e derrubava a
                    # sessão -- medido na HH em 03/09/2026: 15 vezes em 33 min.
                    ctx.log.info(
                        "%s: farm desligado no meio de %s; devolvendo o "
                        "controle (a conta fica online, parada, com relogin)",
                        self.NOME, anterior.name)
                    break
                except Exception as exc:
                    ctx.log.exception("%s: erro no estado %s: %s",
                                      self.NOME, anterior.name, exc)
                    diario.registrar_evento(
                        ctx.account_login, "excecao",
                        f"{self.NOME} {anterior.name}: {type(exc).__name__}: {exc}",
                        ctx.memory.position(), ctx.memory.location(),
                    )
                    self._falhar("exceção em %s", anterior.name)
                    erro = (f"erro em {anterior.name}: "
                            f"{type(exc).__name__}: {exc}")

                self._apurar_o_problema(anterior, erro)
                gasto = time.time() - comecou
                if self.state is not anterior:
                    ctx.log.info("%s levou %.1fs -> %s | posição %s",
                                 anterior.name, gasto, self.state.name,
                                 ctx.memory.position())
                elif gasto > LIMIAR_DO_ESTADO_LONGO:
                    ctx.log.info("%s levou %.1fs e continua no mesmo estado",
                                 anterior.name, gasto)
                # RELEITURA DAS TECLAS DO JOGO, uma por saída da cave (14/12/2026):
                # fora do boss e do último trecho da HH, sem combate; ~7/h na HH e
                # no BC. Porquê do ponto: `docs/decisoes/sistema.md`.
                if (anterior in self.ESTADOS_DENTRO_DA_CAVE
                        and self.state not in self.ESTADOS_DENTRO_DA_CAVE):
                    teclas_do_jogo.atualizar(
                        ctx.pid, ctx.hwnd, ctx.settings.keys, ctx.config,
                        ctx.account.farms, ctx.log, so_se_mudou=True)
                # A pausa entre estados: dentro da cave cada décimo conta, porque
                # os mobs do caminho continuam vindo enquanto o bot pensa.
                ctx.tick(self.PASSO_DENTRO
                         if self.state in self.ESTADOS_DENTRO_DA_CAVE
                         else self.PASSO_FORA)
                self._contar_o_tempo_rodando()
        except FarmDesligado:
            # REDE DE SEGURANÇA: o `ctx.tick` do fim do laço e o `_guard()` do
            # começo ficam FORA do `try` do estado. A cave pode apagar ali
            # também, e o desfecho tem de ser o mesmo -- controle devolvido
            # limpo, sem derrubar a sessão.
            ctx.log.info("%s: farm desligado; devolvendo o controle", self.NOME)
        finally:
            reinicio_seguro.cave_entrou(False)
            ctx.farming = False
            ctx.cave_em_farm = ""
            # Fora do laço a cave não está parada por problema nenhum.
            ctx.problema = None
            # Em QUALQUER saída (desligou, caiu, parou): o resto vai para o disco
            # e o relógio para. Falhar aqui não pode trocar a exceção de origem.
            try:
                self._contar_o_tempo_rodando(forcar=True)
            except Exception as exc:
                ctx.log.warning("tempo rodando não gravado: %s", exc)
                ctx.tempo_rodando_desde = None
        # SAÍDA LIMPA -- farm desligado ou limite de runs: a fase sai do contexto
        # do log, senão a conta parada seguiria carimbando a última. NUMA QUEDA,
        # NÃO: a exceção pula esta linha, e o supervisor ainda vai ler a fase
        # para o Histórico de Quedas (`_registrar_queda`), depois que ela sai.
        # Por isso as saídas do laço são `break`, e não `return`.
        logmodo.limpar()
