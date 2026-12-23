"""A MONTAGEM DA FADA -- as peças que o laço de cura recebe prontas.

Saiu de `supervisor.py` em 04/09/2026, empurrado pela catraca de tamanho
(`tests/test_quality_gates_python.py`): o supervisor não pode crescer, e a Fada
é justamente a parte que mais vai crescer daqui para frente (reviver aliado,
perceber a própria queda, bater o coração durante as tarefas lentas).

O QUE MORA AQUI: abrir a memória e o teclado da conta, montar os "callables"
que a `FadaDoTime` consome e ligar o laço. Nada de decisão de cura -- essa é da
`FadaDoTime`, que continua sem saber que supervisor existe.

`sup` é o `AccountSupervisor` da conta. Recebe o supervisor inteiro, e não meia
dúzia de campos soltos, porque a montagem usa dele coisas que só ele sabe
responder (quem é o dono da macro, quem está no time, o nick de cada login) --
e porque a alternativa seria uma lista de argumentos que muda a cada peça nova.
"""

from __future__ import annotations

import logging
import math
import time
from types import SimpleNamespace

import win32gui

from ..core import lista_de_entidades, volta_ao_ponto
from ..core.coords import coords_for_window
from ..core.memory import Memory
from . import fada_pelo_jogo, fada_pet, sozinho
from .context import Disconnected
from .loot_do_chao import LootDoChao

# Respiro quando a Fada não consegue nem começar (memória fechada, por exemplo).
#
# `_operate` chama de novo assim que esta função devolve: sem a pausa, uma falha
# de leitura vira laço quente -- a conta gira sem dormir, sem curar e sem cair,
# que é o pior dos três estados.
SEGUNDOS_ENTRE_TENTATIVAS = 1.0

# "IS TOO FAR TO HEAL!" -- o alcance do RaaskiBot (FUN_00480bd0; FaustoBot
# `Fairy.HealRange`, mesma escala de coordenada que a nossa). Medido em
# 16/11/2026 00:24: o retrato de quem está longe NÃO seleciona, a mira fica no
# alvo anterior, e a Fada clicava 3 vezes por volta na WizzOfBlazes5 a ~47 u
# andando para longe (o id conferido salvou a cura errada, mas não o laço).
#
# 26, NÃO 59 (usuário, 26/11/2026): "59 u é muita distância, os próprios
# personagens não andam tanto assim; se alguém morreu a mais de 26 u é porque
# aconteceu algo, ou é um teste. Não faz sentido a Fada se pôr em perigo para
# salvar alguém: ela pode morrer e não salva mais". Vale para curar, reviver e
# "Fada longe do spot"; o morto usa o mesmo número para decidir se a espera
# (`morte._longe_demais_da_fada`). Medido nos logs de 24-26/11: os revives da
# Fada foram todos a até 1,4 u. O jogo cura até 59 (RaaskiBot); 26 é escolha.
ALCANCE_DA_CURA = 26


def _ao_alcance(memoria, nomes: list[str] | None, log, longe: set[str]):
    """Os companheiros com "" no slot de quem está longe; o índice não muda.

    Longe = fora da lista de entidades deste cliente, ou a mais de
    `ALCANCE_DA_CURA`. Sem ler a si mesma na lista, não sabe -- e "não sei"
    não esconde ninguém. Com o nome apagado a Fada não acha o slot e segue o
    caminho "fora do painel": não clica, não gasta tentativa, espera.
    """
    vistos = lista_de_entidades.jogadores(memoria) if nomes else {}
    eu = next((e for e in vistos.values() if e.eu), None)
    if eu is None:
        return nomes
    saida = []
    for nome in nomes:
        e = vistos.get(nome.strip().lower())
        distante = e is None or math.dist((e.x, e.y), (eu.x, eu.y)) > ALCANCE_DA_CURA
        if distante and nome not in longe:
            log.info("FADA: %s longe demais para curar (%s) -- não clico até ele "
                     "voltar.", nome, "fora de vista" if e is None else
                     f"{math.dist((e.x, e.y), (eu.x, eu.y)):.0f} u")
        (longe.add if distante else longe.discard)(nome)
        saida.append("" if distante else nome)
    return saida


def _ciclo_da_morte_da_fada(sup, memoria, entrada, ponto_inicial, continuar,
                            dormir, livre: bool = False):
    """O `CicloDaMorte` da PRÓPRIA Fada do APP (25/11/2026).

    Até aqui ela não tinha nenhum: morta, seguia "curando a mim mesma" com 0% de
    vida e batendo no mural, o jogo a revivia sozinho (~4 min, com perda de Exp:
    90% -> 0% numa madrugada), o Jackstraw nunca era usado, a morte não ia para
    o Histórico e o limite "Parar após N mortes" da conta nunca contava.

    Ela não espera Fada (é ela): revive na hora, Jackstraw primeiro. O `dormir`
    é o CRU, sem batida: morta, o time não pode contar com ela. A volta ao ponto
    é a mesma da conta de macro (`retorno_ao_spot.depois_de_reviver`), porque o
    Jackstraw a põe no ponto de nascimento, longe demais para a coleira dela.
    ANTES DE ANDAR ELA SENTA E REGENERA como a macro (alvo = o "parar a cura"
    da líder, teto do APP): o laço que a cura só volta depois da caminhada.

    `livre=True` (a Fada livre, 01/12/2026): `ponto_inicial[0]` é o LUGAR DA MORTE,
    para onde ela volta; não senta para regenerar antes de andar e a conta não
    para por mortes.
    """
    from ..core import reviver_pelo_jogo
    from ..core.caixas_do_reviver import ok_da_caixa_de_reviver
    from . import morte, mural, retorno_ao_spot
    from .regeneracao_aprendida import TETO_DA_REGENERACAO_DO_APP

    relogio = SimpleNamespace(raise_if_stopped=lambda: None, tick=dormir)

    def clicar_no_ok_da_morte(as_cegas: bool = True) -> None:
        reserva = coords_for_window(sup.hwnd).revive_ok if as_cegas else None
        ponto = ok_da_caixa_de_reviver(
            sup.hwnd, reserva, sup.log, ctx=relogio, aceitar_saddle=True,
            pelo_jogo=lambda: reviver_pelo_jogo.reviver(
                sup.pid, sup.log, morte.TETO_PARA_O_REVIVE_PEGAR))
        if ponto is not None:
            entrada.left_click(ponto[0], ponto[1])

    def quao_longe():
        pos, base = memoria.position(), ponto_inicial[0]
        return round(math.dist(pos, base)) if pos and base else "?"

    return morte.CicloDaMorte(
        log=sup.log, meu_login=sup.account.login, mural=mural,
        vida_pct=memoria.vida_pct, em_batalha=memoria.in_battle,
        esta_sentado=memoria.is_sitting,
        apertar_sentar=lambda: entrada.key(sup.account.settings.keys.sit),
        fada_do_time=lambda: "", sou_a_fada=lambda: True,
        convite_na_tela=lambda: False, clicar_no_convite=lambda: None,
        clicar_no_ok_da_morte=clicar_no_ok_da_morte,
        voltar_ao_ponto=lambda: retorno_ao_spot.depois_de_reviver(
            sup, ponto_inicial[0], continuar, morte.TETO_DO_RETORNO),
        onde_estou=memoria.position, quao_longe=quao_longe,
        vizinhanca=lambda: morte._vizinhanca(sup),
        parar_pct=(lambda: 1.0) if livre else (
            lambda: float(sup._dono_da_macro().settings.app.cura_parar_pct)),
        teto_da_regeneracao=TETO_DA_REGENERACAO_DO_APP,
        continuar=continuar, dormir=dormir,
        nick=lambda: (sup.account.last_char_name or "").strip(),
        # A Fada livre nunca freia a conta (nem por reviver que falhou): usuário, 01/12/2026.
        puxar_o_freio=None if livre else sup.puxar_o_freio_da_morte,
        anotar_no_historico=lambda p, b, v: morte._anotar_morte_do_app(sup, p, b, v),
        mortes_para_parar=None if livre else (
            lambda: sup.account.settings.app.mortes_para_parar),
    )


def _dormir_vigiado(dormir, vigia):
    """O `dormir` da Fada que, antes, bate a presença e confere o "sozinho"."""
    def _dormir(segundos: float) -> bool:
        vigia.pulsar()      # levanta `Disconnected` se for para sair do jogo
        return dormir(segundos)
    return _dormir


def rodar_a_fada(sup, so_montar: bool = False):
    """Roda o laço da Fada enquanto o time estiver de pé.

    MESMO ISOLAMENTO DO MODO APP: a `FadaDoTime` não recebe `BotContext`,
    não abre memória e não conhece supervisor. Tudo chega por injeção, e
    quem sabe abrir o processo do jogo é este arquivo, que já sabia.

    A DIFERENÇA para o modo APP é que aqui a memória NÃO é opcional. A Fada
    precisa saber quem está no time, onde cada um está no painel e quanta
    vida tem -- sem isso ela clicaria às cegas, e clique às cegas cura o
    aliado errado. Sem memória ela avisa e não faz nada, que é melhor.
    """
    from ..core.inputs import Input as _Input
    from . import fada_ociosa, fada_sem_parar, morte, mural, retorno_ao_spot
    from .fada import PASSO_DA_FADA, FadaDoTime
    from .posicao_fixa import DISTANCIA_MAXIMA_PARA_IR
    from .time_do_app import (
        aceitador_do_seguidor,
        ancora_do_lider,
        montar_se_for_a_hora,
    )

    log = logging.getLogger(f"blazes.{sup.account.login}")
    teclas = sup.account.settings.keys
    app = sup.account.settings.app

    try:
        memoria = Memory(sup.pid)
    except Exception as exc:
        # MEMÓRIA QUE NÃO ABRE QUASE SEMPRE É JANELA QUE MORREU.
        if not win32gui.IsWindow(sup.hwnd):
            raise Disconnected(
                "janela do cliente fechada antes de a Fada começar") from exc
        log.warning("FADA: não consegui abrir a memória (%s). Sem ela a "
                    "Fada não age.", exc)
        time.sleep(SEGUNDOS_ENTRE_TENTATIVAS)
        return

    entrada = _Input(sup.hwnd)
    pontos = coords_for_window(sup.hwnd)
    longe: set[str] = set()                # quem já foi avisado como longe

    def _seguro(fn, padrao=None):
        try:
            return fn()
        except Exception:
            return padrao

    def clicar_no_retrato(slot: int) -> bool:
        """Clique esquerdo no retrato do companheiro `slot` (0-based)."""
        ponto = getattr(pontos, f"team_member_{slot + 1}", None)
        if ponto is None:
            return False
        entrada.left_click(ponto[0], ponto[1])
        return True

    def dormir(segundos: float) -> bool:
        """Espera fatiada: o botão Parar responde no meio dela."""
        fim = time.monotonic() + max(0.0, segundos)
        while time.monotonic() < fim:
            if sup.stop_event.is_set():
                return False
            time.sleep(min(0.05, max(0.0, fim - time.monotonic())))
        return not sup.stop_event.is_set()

    # ==================================================================
    # O PONTO INICIAL DA FADA
    # ==================================================================
    #
    # Pedido do usuário em 07/09/2026: *"a fada deve voltar ao ponto inicial
    # para evitar zonas de risco"*. Ela não anda de propósito, mas é ARRASTADA:
    # a cura em grupo tem alcance, e seguir o time que avança a tira do lugar
    # seguro sem ninguém mandar.
    #
    # O PONTO É ONDE ELA ESTAVA QUANDO COMEÇOU, e não uma coordenada
    # configurada. Motivo: é o mesmo critério que o APP já usa (a base é a
    # primeira posição lida), o usuário posiciona a Fada onde quer antes de
    # ligar, e não existe waypoint fora da cave -- decisão dele em 06/09/2026:
    # *"como no caso do APP não vão existir waypoints, vai ter que usar o ponto
    # inicial como base"*.
    #
    # SEM CENTRO DE MINIMAPA, NÃO ANDA. `coords_for_window` responde por
    # resolução, então isso só acontece com janela em tamanho não medido -- e
    # aí a resposta certa é ficar parada, não clicar num pixel adivinhado.
    ponto_inicial: list[tuple[int, int] | None] = [None]
    centro_do_minimapa = getattr(pontos, "minimap_center", None)

    def voltar_ao_ponto() -> bool:
        with volta_ao_ponto.perfeicao(sup._posicao_perfeita):
            return _voltar_ao_ponto()

    def _voltar_ao_ponto() -> bool:
        """`True` = mandei andar de volta. A distância é UMA leitura de memória.

        BARATO POR DESENHO (o pedido era explícito: *"uma rotina de verificação
        de distância que opere com baixo custo computacional"*). O caro seria
        decidir isto por tela; aqui não há captura nenhuma: lê-se a posição
        (quatro bytes) e compara-se com a guardada. A cadência é de quem chama
        -- `fada.SEGUNDOS_ENTRE_CONFERENCIAS_DO_PONTO`.
        """
        pos = _seguro(memoria.position)
        if pos is None:
            return False
        if ponto_inicial[0] is None:
            ponto_inicial[0] = pos
            log.info("FADA: ponto inicial guardado em %s — volto para cá se "
                     "me arrastarem.", pos)
            return False
        if volta_ao_ponto.cheguei(pos, ponto_inicial[0]) is not False:
            # `True` (estou no ponto) e `None` (não sei) têm o mesmo desfecho:
            # não andar. Andar sem saber onde se está é como o bot se perde.
            return False
        log.info("FADA: fui arrastada para %s (o ponto é %s) — voltando.",
                 pos, ponto_inicial[0])
        return volta_ao_ponto.mandar_andar(
            pos, ponto_inicial[0], centro_do_minimapa,
            lambda x, y: entrada.right_click(x, y, repetir=False, andar=True))

    # ==================================================================
    # OS CUIDADOS DE OCIOSA: pet e bolsa
    # ==================================================================
    #
    # SEM TECLA DE PET, NENHUM DOS DOIS EXISTE. Decisão do usuário em
    # 01/09/2026: uma Fada sem pet não cata item nenhum, então não tem lixo
    # para apagar -- e verificar pet em quem não tem é gasto pelo gasto.
    # Uma condição só porque é a mesma causa.
    #
    # A FADA NÃO FAZ SHUFFLE ANTI-AFK, e isso não precisou de código: ele
    # mora no executor de macro, e ela não roda o executor. Fica dito aqui
    # porque a ausência é deliberada, não esquecimento -- ela passa a sessão
    # parada de propósito.
    tecla_do_pet = (getattr(teclas, "pet_summon", "") or "").strip()
    tecla_da_bolsa = (getattr(teclas, "inventory", "") or "").strip()

    # O CUIDADO DO PET mora em `bot/fada_pet.py` (a Fada livre usa o mesmo).
    cuidar_do_pet = fada_pet.montar_o_cuidado_do_pet(
        sup, memoria, entrada, log, lambda segundos: fada._dormir(segundos))
    limpar_a_bolsa_da_fada = None
    if tecla_do_pet:
        if tecla_da_bolsa:
            def limpar_a_bolsa_da_fada() -> None:
                """A receita é do supervisor -- ver `abrir_a_bolsa_e_apagar`.

                Aqui só se ENGOLE a falha: bolsa cheia é chateação, cura que
                para é o time inteiro morrendo.

                E A LIMPEZA PARA NO INSTANTE EM QUE ELA ENTRA EM BATALHA
                (25/09/2026). Ela é a tarefa mais longa da Fada -- teto de 10 s
                no deletador --, e antes ia até o fim acontecesse o que
                acontecesse: um mob que começasse a bater no segundo 1 tinha os
                9 seguintes com ela apagando item em vez de se curar.

                *"Caso a Fada entre em batalha ela deve parar qualquer ação que
                estiver fazendo, apertar F1 e se curar -- é uma regra suprema,
                pois ela tem que se manter viva acima de tudo"* (usuário).

                "NÃO SEI" NÃO PARA NADA: sem leitura de combate a limpeza
                segue, que é o comportamento de sempre.
                """
                try:
                    sup.abrir_a_bolsa_e_apagar(
                        tecla_da_bolsa,
                        # E PARA SE ALGUÉM ENTRAR NA FILA (15/11/2026): antes só
                        # a batalha parava, e a vítima esperava até 10 s.
                        continuar=lambda: _seguro(
                            lambda: fada_ociosa.posso_cuidar(fada), True))
                except Exception as exc:
                    log.warning("FADA: falha ao limpar a bolsa: %s", exc)
    else:
        log.info("FADA: sem tecla de pet configurada — não cuido de pet nem "
                 "de bolsa (sem pet ela não cata item).")

    # O CONVITE DE TIME, A MESMA PEÇA DO MODO APP -- 19/09/2026.
    #
    # `aceitador_do_seguidor` não sabe o que é macro: monta um `InviteAcceptor`
    # com `exigir_caixa=True` para esta conta e devolve (aceitar, fechar). Aqui
    # ela vale pelo mesmo motivo que lá: `rodar()` fica horas dentro do laço, e
    # o aceitador do supervisor só roda quando esse laço termina -- a Fada
    # esperava para sempre por um convite que nunca clicaria.
    #
    # SÓ NO LAÇO PRÓPRIO. Com `so_montar` quem gira é o laço da HH, que já
    # aceita convite por conta dele -- e é ele o dono do que for aberto aqui.
    # A Fada não olha `app.enabled` nem o freio da morte: o laço e a ida ao spot
    # dela param pela MESMA pergunta (21/10/2026).
    def fada_continua() -> bool:
        # O FREIO VENCE, como em `posicao_fixa.app_continua` (30/11/2026): a trava
        # puxou o freio a 3544 u do spot (volta da Hollow) e a Fada andou assim
        # mesmo pelo SSC até 10% de vida.
        return (not sup.stop_event.is_set() and not sup._freio_da_morte
                and sup._sou_a_fada()
                and bool(win32gui.IsWindow(sup.hwnd)))

    atender_convite = fechar_o_aceitador = None
    if not so_montar:
        aceitar_convite, fechar_o_aceitador = aceitador_do_seguidor(
            sup, fada_continua)

        def posso_convidar() -> bool:
            # A CURA VEM ANTES DO CONVITE: pedido na fila ou batalha corta a
            # montagem, e a conferência seguinte (30 s) continua. A batida sai
            # daqui porque um convite sem resposta leva 4 s e ela vale 5.
            # SÓ CONTA PEDIDO DE QUEM ESTÁ NO TIME: quem ficou de fora também
            # pede cura, ela não o alcança, e o pedido dele travava o próprio
            # convite (22/12/2026, WizzOfBlazes4).
            if not fada_continua() or _seguro(memoria.in_battle) is True:
                return False
            no_time = {n.strip().lower()
                       for n in _seguro(memoria.companheiros_de_time) or ()}
            if any((sup._nick_do_login(x) or "").strip().lower() in no_time
                   for x in mural.fila_de_cura(sup._membros_do_time())):
                return False
            mural.bater_fada(sup.account.login)
            return True

        def atender_convite() -> None:
            """Aceita convite e, com a coroa do time, convida quem falta.

            Em 22/12/2026 a Fada herdou a coroa e o 5º integrante ficou 7 h fora
            do time: só ela podia convidar, e só o laço da macro convidava.
            """
            if aceitar_convite is not None:
                aceitar_convite()
            if posso_convidar():
                montar_se_for_a_hora(sup, memoria, False, continuar=posso_convidar)

        # A ÂNCORA DO TIME -- 22/09/2026. A Fada é quem mais sofre com o ponto
        # individual: ela não persegue ninguém, fica parada curando, e o alcance
        # da cura é o que define se o time vive. Ancorada dois passos ao lado do
        # líder, ela passa o farm inteiro dois passos fora do alcance.
        #
        # SEMEAR ANTES DO LAÇO é o que faz isto funcionar: `voltar_ao_ponto`
        # guarda a posição ATUAL dela na primeira chamada em que o ponto ainda é
        # `None`. Com o ponto do líder já posto, aquela captura não acontece.
        ancora = ancora_do_lider(sup, continuar=fada_continua)
        if ancora is not None:
            ponto_inicial[0] = ancora
            # E TAMBÉM NO CONFIG -- 23/09/2026. A gravação que o seguidor de
            # dano faz mora em `supervisor._rodar_modo_app`, e a FADA NUNCA
            # PASSA POR LÁ: o laço dela é este arquivo. O sintoma foi o usuário
            # abrir o `config.json` e achar os três de dano em (1870, 1668) e
            # ela sozinha em (0, 0) -- nada nunca tinha escrito a base dela,
            # porque o bloco que salva a posição no arranque também é do modo
            # APP.
            app._base_pos_x, app._base_pos_y = ancora
            sup.config.save()
            log.info("FADA: ponto inicial veio do líder %s — é para lá que eu "
                     "volto se me arrastarem (gravado no config também).",
                     ancora)
            # E VAI ATÉ ELE, se estiver longe (18/10/2026: todos voltam ao spot).
            from .posicao_fixa import ir_ao_spot

            ir_ao_spot(sup, ancora, log, continuar=fada_continua)

    vigia = sozinho.VigiaDoSozinho(sup, memoria, fada=True, log=log)
    fada = FadaDoTime(
        log=log,
        meu_login=sup.account.login,
        meu_nick=lambda: _seguro(memoria.char_name),
        vida_pct=lambda: _seguro(memoria.vida_pct),
        mana_pct=lambda: _seguro(memoria.mana_pct),
        em_batalha=lambda: _seguro(memoria.in_battle),
        esta_sentado=lambda: _seguro(memoria.is_sitting),
        companheiros=lambda: _seguro(lambda: _ao_alcance(
            memoria, memoria.companheiros_de_time(), log, longe)),
        # A VIDA ATUAL pelo painel do jogo: o hp da struct do time é o MÁXIMO.
        vida_do_time=lambda: _seguro(lambda: fada_pelo_jogo.vidas_atuais(sup.pid, dormir)),
        id_do_alvo=lambda: _seguro(memoria.id_do_alvo),
        clicar_no_retrato=clicar_no_retrato,
        apertar_cura=lambda: entrada.key(teclas.heal_skill),
        # SEM TECLA, SEM REVIVER: `None` faz a Fada avisar uma vez e seguir
        # curando -- os mortos se reviverm sozinhos no prazo deles.
        apertar_reviver=((lambda: entrada.key(teclas.revive_skill))
                         if (teclas.revive_skill or "").strip() else None),
        apertar_sentar=lambda: entrada.key(teclas.sit),
        auto_selecionar=lambda: entrada.key(teclas.self_target),
        mural=mural,
        membros_do_time=sup._membros_do_time,
        nick_de=sup._nick_do_login,
        continuar=fada_continua,
        # O TIME SOZINHO (26/11/2026): no laço próprio, cada espera da Fada bate
        # a presença e pode derrubá-la sozinha no spot. Ver `bot/sozinho.py`.
        # E LÊ O PAINEL DO TIME (01/12/2026, só no APP): ela mesma põe na fila
        # quem está abaixo do "pedir cura". Ver `bot/fada_pelo_jogo.py`.
        dormir=dormir if so_montar else fada_pelo_jogo.dormir_com_leitura(
            _dormir_vigiado(dormir, vigia),
            fada_pelo_jogo.FilaPeloPainel(
                pid=sup.pid, log=log, meu_login=sup.account.login,
                membros_do_time=sup._membros_do_time, nick_de=sup._nick_do_login,
                pedir_pct=lambda: float(
                    sup._dono_da_macro().settings.app.cura_pedir_pct),
                mural=mural,
                relogio=SimpleNamespace(raise_if_stopped=lambda: None, tick=dormir)),
            log),
        # AS DUAS BARRAS SÃO DO LÍDER quando há time -- é o que faz o time
        # inteiro se comportar igual. `_dono_da_macro` já responde isso.
        pedir_pct=lambda: float(sup._dono_da_macro().settings.app.cura_pedir_pct),
        parar_pct=lambda: float(sup._dono_da_macro().settings.app.cura_parar_pct),
        cuidar_do_pet=cuidar_do_pet,
        limpar_a_bolsa=limpar_a_bolsa_da_fada,
        voltar_ao_ponto=voltar_ao_ponto,
        atender_convite=atender_convite,
    )
    # A CURA CONTÍNUA DO LÍDER (25/11/2026): Cure Spell sem a vítima parar.
    # Sem a flag ou sem a tecla, `fada_sem_parar` devolve a cura de sempre.
    fada.sem_parar = fada_sem_parar.CuraSemParar(
        ligado=lambda: (bool(sup._dono_da_macro().settings.app.cura_sem_parar)
                        and bool((teclas.cure_spell or "").strip())),
        apertar=lambda: entrada.key(teclas.cure_spell))

    # O PRÓPRIO ID, PUBLICADO ANTES DE COMEÇAR. É o que permite a QUALQUER
    # Fada confirmar um clique nesta conta -- e a Fada também é alvo de si
    # mesma na auto-cura.
    sup._publicar_o_proprio_id(memoria, entrada, log)

    # SÓ MONTAR: quem pediu vai chamar `_uma_volta` dentro do laço dele.
    # A memória fica aberta de propósito -- é ela que a Fada lê a cada giro,
    # e quem chamou é dono do ciclo de vida dela.
    if so_montar:
        return fada

    # SÓ NO LAÇO PRÓPRIO: a Fada da HH e a do PCP têm a morte da rotina delas.
    # Lido por `fada_reviver.minha_morte` (atributo, e não argumento, pelo teto
    # de 800 linhas do `fada.py`).
    fada.ciclo_da_morte = _ciclo_da_morte_da_fada(
        sup, memoria, entrada, ponto_inicial, fada_continua, dormir)

    def longe_do_ponto() -> bool | None:
        """Longe do spot = além do alcance da cura (`ALCANCE_DA_CURA`, medido):
        dali ela não atende quem ficou no spot. `None` = não sei (não é longe)."""
        pos = _seguro(memoria.position)
        if pos is None or ponto_inicial[0] is None:
            return None
        return math.dist(pos, ponto_inicial[0]) > ALCANCE_DA_CURA

    fada.longe_do_ponto = longe_do_ponto

    def ir_ao_spot() -> None:
        """Só volta com ela NO SPOT: sem teto (usuário, 22/12/2026).

        Fora dele os damages não a alcançam, a batalha não acaba e ela morre.
        Perto, o minimapa; longe ou travada, a rota de quem revive. Param a ida:
        morte, Parar, queda, posição ilegível, spot além de `DISTANCIA_MAXIMA_PARA_IR`
        (outro lugar: não atravessa o mapa) e, FORA de batalha, um aliado crítico.
        """
        def distancia() -> float | None:
            pos, spot = _seguro(memoria.position), ponto_inicial[0]
            return math.dist(pos, spot) if pos and spot else None

        def sigo() -> bool:
            # A batida e a presença saem daqui: a rota longa não passa por espera
            # nenhuma da Fada, e os damages só a defendem sabendo da batalha.
            fada._em_briga = _seguro(memoria.in_battle) is True
            mural.bater_fada(sup.account.login, em_batalha=fada._em_briga)
            vigia.pulsar()
            return (fada_continua() and not fada.ciclo_da_morte.estou_morto()
                    and (fada._em_briga or not fada._ha_critico(
                        mural.fila_de_cura(sup._membros_do_time()))))

        def no_spot() -> bool:
            # "Não sei" encerra a ida, como em `_voltar_ao_ponto`.
            d = distancia()
            return d is None or d <= retorno_ao_spot.CHEGOU or d > DISTANCIA_MAXIMA_PARA_IR

        if no_spot():
            return
        log.info("FADA: fora do spot (%.0f u) — volto até ele antes de me curar.",
                 distancia() or 0)
        while sigo() and not no_spot():
            if (distancia() or 0) <= retorno_ao_spot.LIMIAR_DO_MINIMAPA and voltar_ao_ponto():
                volta_ao_ponto.esperar_chegar(
                    distancia, voltar_ao_ponto, volta_ao_ponto.SEGUNDOS_PARA_CHEGAR,
                    PASSO_DA_FADA, continuar=lambda: sigo() and not no_spot())
            if sigo() and not no_spot():
                retorno_ao_spot.depois_de_reviver(
                    sup, ponto_inicial[0], sigo, morte.TETO_DO_RETORNO)
                dormir(PASSO_DA_FADA)       # rota que falha na hora não vira laço quente
        log.info("FADA: fim da volta ao spot, a %s u dele.", distancia())

    fada.ir_ao_spot = ir_ao_spot
    # Loot do chão (flag `usar_catador`); só no laço próprio, a HH/PCP não.
    fada.catar_o_chao = LootDoChao(lambda: getattr(sup, "_ctx_atual", None)).cuidar

    try:
        fada.rodar()
    finally:
        sozinho.presenca_do_time.sair(sup.account.login)
        if fechar_o_aceitador is not None:
            try:
                fechar_o_aceitador()
            except Exception:
                pass
        try:
            memoria.close()
        except Exception:
            pass

    # A QUEDA DA FADA É QUEDA COMO QUALQUER OUTRA -- 04/09/2026.
    #
    # Até esta data a Fada era o ÚNICO modo que não percebia a própria queda:
    # `rodar()` termina sozinho quando o `continuar` vê a janela morta, e o
    # `_operate` só chamava tudo de novo -- sem relogin, sem Histórico. Relato
    # do usuário: *"se a fada cai, muitas vezes o bot não reconhece"*. É a mesma
    # linha que `_rodar_modo_app` tem desde 18/08/2026. Porquê em
    # `docs/decisoes/fada.md`.
    if not win32gui.IsWindow(sup.hwnd):
        raise Disconnected("janela do cliente fechada durante o modo Fada")
    if not app.fada:
        sup._status("Fada desligada")
    return None
