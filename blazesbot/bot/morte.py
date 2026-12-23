"""O CICLO DA MORTE — o que uma conta faz entre cair e voltar a farmar.

Até 04/09/2026 o APP não tinha nenhum: `Personagem morto detectado` e
`Revivendo` só existiam no BC (`bot/bc/routine.py`). No APP, morrer significava a
macro seguir apertando tecla contra um cadáver até alguém notar — e no log de
7 h de duas contas de APP não há UM evento de morte, não porque não morreram,
mas porque ninguém perguntava.

MORA NO `bot/`, E NÃO NO `bot/app/`, porque os dois lados precisam dele: a conta
que roda macro e a própria Fada, que também morre e também é do `bot/`. Nada
aqui sabe que ecossistema existe — tudo chega injetado, como na `FadaDoTime`.

=======================================================================
A ORDEM, E O PORQUÊ DE CADA PRAZO (decisões do usuário em 04/09/2026)
=======================================================================

1. **Avisa o time e espera a Fada: 150 s no APP, 60 s no PCP.**
   O jogo tem um prazo próprio (~4 min) até reviver por conta dele. Em
   25/11/2026 o usuário subiu o do APP de 60 para 150 s (Fada viva e no spot
   vale mais que o Jackstraw), e mandou NÃO esperar a Fada morta, longe do spot
   ou sumida -- a pergunta se repete a cada passo da espera.

2. **Se a Fada começar a conjurar, o prazo estica.**
   A skill tem **5 s de preparo**. Sem esticar, dá para ela começar aos 58 s e a
   vítima se auto-reviver aos 60, no meio do feitiço: 1168 de mana jogados fora
   e uma janela de convite aparecendo para quem já está vivo.

3. **Vencido o prazo (ou sem Fada no time), ele mesmo revive.**
   O "Ok" do jogo revive NA HORA, perto de onde caiu, com mais perda de Exp —
   e é essa perda que compra o resto da noite farmando.

4. **Antes de andar, senta e regenera.** Revivido pela Fada ele ganha vida
   junto; revivido sozinho, não. Atravessar o spot fraco é a definição do que a
   coleira dos 12 existe para evitar. Com mob em cima ele anda mesmo assim:
   parado ali é pior.

5. **Volta ao ponto inicial.** Quem caminha é o `Navigator` (mapa-múndi e
   minimapa), injetado — o APP não tem waypoints, então o destino é o ponto
   inicial e a referência é a posição atual.

6. **N mortes seguidas param a conta** (N da tela, 1 a 5, padrão 3 -- ver
   `JANELA_DAS_MORTES_SEGUIDAS`). A morte conta ao REVIVER; o reviver que não
   pega tem teto próprio. Sem esse contador, um spot que virou armadilha vira um
   moedor de tentativas a noite toda.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from types import SimpleNamespace

from ..core import diagnostico_fino
from ..core.caixas_do_reviver import ok_da_caixa_de_reviver
from . import retorno_ao_spot
from .posicao_fixa import app_continua

# Quanto o morto espera pela Fada antes de se reviver sozinho (o PCP).
PRAZO_PARA_A_FADA = 60.0

# O MESMO PRAZO NO APP: 150 s (usuário, 25/11/2026: *"é bem mais que hoje, mas
# fica ainda mais longe do tempo máximo de reviver"*; o jogo revive sozinho em
# ~4 min). Só vale com a Fada viva, online e no spot -- morta, longe ou sumida,
# o morto não espera nada (`mural.fada_pode_reviver`, conferido a cada passo).
PRAZO_PARA_A_FADA_NO_APP = 150.0

# Quanto o prazo estica quando a Fada avisa que COMEÇOU a conjurar.
#
# Os 5 s de preparo da skill mais folga para a janela aparecer e o clique sair.
EXTENSAO_PELO_FEITICO = 15.0

# Passo entre duas perguntas durante a espera. Tudo o que ele pergunta é
# memória ou dicionário do mural; a única coisa cara é o template do convite, e
# ela tem cadência própria.
PASSO_DA_ESPERA = 0.3

# Cadência da conferência do convite da Fada na TELA.
#
# É a única leitura de imagem deste ciclo, e ela existe porque as duas janelas
# ("aceita ser revivido?" e a de morte) ficam a 133 px uma da outra: clicar no
# lugar errado manda o personagem para o ponto de nascimento. Meio segundo é
# muito mais rápido que os 5 s de preparo da skill.
CADENCIA_DO_CONVITE = 0.5

# Quanto se espera o `hp` subir depois de um clique que deveria reviver.
TETO_PARA_O_REVIVE_PEGAR = 10.0

# Teto da regeneração sentada antes de andar de volta.
#
# Sentar acelera a regeneração, mas ela continua lenta: sem teto, uma conta
# revivida com 5% ficaria sentada meia hora. Um minuto devolve o suficiente para
# atravessar o spot, que é tudo o que se quer aqui.
TETO_DA_REGENERACAO = 60.0

# Teto da caminhada de volta ao ponto inicial.
#
# O `Navigator` tem o teto dele (180 s x `time_factor`), mas ele é para a rota
# da BC. Aqui o número é o desta viagem: se em três minutos o personagem não
# chegou, alguma coisa está errada -- e insistir custa mais que contar a falha
# e deixar a volta seguinte tentar de novo.
TETO_DO_RETORNO = 180.0

# O LIMITE DE MORTES É DO USUÁRIO (16/10/2026): "Parar após N mortes" na aba APP,
# 1 a 5, padrão 3 (`AppConfig.mortes_para_parar`). UMA MORTE CONTA QUANDO O
# PERSONAGEM REVIVE -- *"para garantir que vai contabilizar de forma correta"*:
# era a tentativa que falhava que contava, e três "Ok" sem efeito no MESMO
# cadáver paravam a conta na 1ª morte (log da conta01, 16/10/2026 08:39). Revive
# pela Fada não conta: ela revive no pé dela, no spot.
#
# "SEGUIDAS" = sem passar 2 h sem morrer (número do usuário: *"zera após 2 horas
# sem morrer, o problema são mortes seguidas"*). Voltar ao ponto NÃO zera: o
# pedido é "morreu, volta; morreu de novo, volta; na N-ésima para".
JANELA_DAS_MORTES_SEGUIDAS = 2 * 60 * 60.0

# O reviver que não pega não é morte nova -- mas sem teto um cadáver que nenhuma
# caixa levanta seria clicado a noite toda. Três tentativas (o freio de antes
# também parava na 3ª) no MESMO cadáver param a conta.
TENTATIVAS_DE_REVIVER_POR_MORTE = 3

# A volta que trava tenta mais uma vez antes de deixar o resto para a coleira
# do APP (`executor._recolher_ao_ponto`), que já fechou o caminho em campo.
TENTATIVAS_DE_VOLTA = 2


def morte_confirmada(ler_vida: Callable[[], float | int | None]) -> bool:
    """A REGRA DA MORTE: vida `<= 0` em DUAS leituras seguidas; `None` é NÃO.

    O porquê está em `CicloDaMorte.estou_morto`. Mora fora da classe porque a
    vigia do Histórico de Mortes nas caves (`RotinaDeCave._vigiar_a_morte`)
    pergunta a mesma coisa, e duas regras divergiriam na primeira correção.
    `ler_vida` não pode levantar -- quem chama protege a leitura.
    """
    primeira = ler_vida()
    if primeira is None or primeira > 0:
        return False
    segunda = ler_vida()
    return segunda is not None and segunda <= 0


class CicloDaMorte:
    """Resolve uma morte, do aviso ao personagem de volta no ponto."""

    def __init__(
        self,
        *,
        log,
        meu_login: str,
        mural,
        vida_pct: Callable[[], float | None],
        em_batalha: Callable[[], bool | None],
        esta_sentado: Callable[[], bool | None],
        apertar_sentar: Callable[[], None],
        fada_do_time: Callable[[], str | None],
        sou_a_fada: Callable[[], bool],
        convite_na_tela: Callable[[], bool | None],
        clicar_no_convite: Callable[[], None],
        # `as_cegas=False` = só clica se ACHOU a caixa na tela (ver
        # `ok_da_caixa_de_reviver`). É o que as repetições usam.
        clicar_no_ok_da_morte: Callable[..., None],
        voltar_ao_ponto: Callable[[], bool],
        # SÓ DIAGNÓSTICO: onde o personagem está e a que distância do ponto.
        # `None` nos dois é aceitável -- o log diz "?" e o ciclo não muda.
        onde_estou: Callable[[], object] | None = None,
        quao_longe: Callable[[], object] | None = None,
        # SÓ DIAGNÓSTICO: quem estava por perto na hora da morte.
        vizinhanca: Callable[[], str] | None = None,
        parar_pct: Callable[[], float],
        continuar: Callable[[], bool],
        dormir: Callable[[float], bool],
        nick: Callable[[], str | None] | None = None,
        # QUEM PARA A CONTA quando o freio é puxado. O `False` de `resolver` não
        # tem quem leia (`rodar()` descarta o retorno da volta): sem isto o log
        # dizia "PARO esta conta" e a macro seguia (achado C6, 27/09/2026).
        puxar_o_freio: Callable[[], None] | None = None,
        # O CARTÃO DO HISTÓRICO DE MORTES (`core/mortes.py`): recebe a posição,
        # a flag de combate e a vizinhança já lidas para o diagnóstico.
        anotar_no_historico: Callable[[object, object, str], None] | None = None,
        # O LIMITE, lido a cada morte: a tela pode mudar entre um Iniciar e outro.
        # `None` = esta função NÃO para a conta por mortes (a Fada livre, 01/12/2026).
        mortes_para_parar: Callable[[], int] | None = lambda: 3,
        teto_da_regeneracao: float = TETO_DA_REGENERACAO,   # o APP passa o dele
        prazo_para_a_fada: float = PRAZO_PARA_A_FADA,       # idem
        # Reperguntar pela Fada a cada passo da espera: só o APP (25/11/2026);
        # o PCP não foi pedido nem medido, e segue perguntando só na entrada.
        reconferir_a_fada: bool = False,
    ) -> None:
        self.log = log
        self.meu_login = meu_login
        self._puxar_o_freio = puxar_o_freio
        self.__anotar_no_historico = anotar_no_historico
        self.mural = mural
        self._vida_pct = vida_pct
        self._em_batalha = em_batalha
        self._esta_sentado = esta_sentado
        self._apertar_sentar = apertar_sentar
        self._fada_do_time = fada_do_time
        self._sou_a_fada = sou_a_fada
        self._convite_na_tela = convite_na_tela
        self._clicar_no_convite = clicar_no_convite
        self._clicar_no_ok_da_morte = clicar_no_ok_da_morte
        self._voltar_ao_ponto = voltar_ao_ponto
        self.__onde_estou = onde_estou
        self.__quao_longe = quao_longe
        self.__vizinhanca = vizinhanca
        self._parar_pct = parar_pct
        self._continuar = continuar
        self._dormir = dormir
        self._nick = nick
        self._mortes_para_parar = mortes_para_parar
        self._teto_da_regeneracao = teto_da_regeneracao
        self._prazo_para_a_fada = prazo_para_a_fada
        self._reconferir_a_fada = reconferir_a_fada
        # Mortes SEGUIDAS, contadas ao reviver (ver `JANELA_DAS_MORTES_SEGUIDAS`),
        # e os reviveres que falharam NESTE cadáver.
        self.mortes_seguidas = 0
        self._ultima_morte_em: float | None = None
        self._falhas_neste_cadaver = 0
        # Morte vista e ainda NÃO contada: o personagem pode levantar FORA do
        # ciclo (reviver que pegou depois do teto, ou o reviver do próprio jogo),
        # e aí quem conta é a leitura que o vê de pé (`_ler_vida_e_destravar`).
        self._morte_pendente = False
        self.mortes = 0
        # Esta morte já foi para o Histórico de Mortes? Um reviver que falha
        # devolve o controle e a macro chama `resolver` de novo para o MESMO
        # cadáver -- medido em 13/10/2026: 3 cartões para uma morte, um por
        # tentativa do "Ok". Só cai com vida lida acima de zero.
        self._morte_no_historico = False

    # -- a pergunta --------------------------------------------------------

    def estou_morto(self) -> bool:
        """`hp == 0` em DUAS leituras seguidas. `None` é NÃO.

        Cego não declara morte: sem leitura, dizer que morreu pararia a macro de
        uma conta viva -- o oposto do que este arquivo existe para consertar.

        E UMA LEITURA NÃO BASTA, apontado pelo council em 07/09/2026: `hp == 0`
        aparece transitoriamente em troca de mapa, em tela de carregamento, no
        respawn e em leitura de ponteiro inconsistente. A segunda amostra custa
        microssegundos e é o que separa "morreu" de "pisquei". Duas leituras
        seguidas de zero num personagem vivo exigiriam duas falhas no mesmo
        instante -- e aí o problema já não é este arquivo.
        """
        return morte_confirmada(self._ler_vida_e_destravar)

    def _ler_vida_e_destravar(self) -> float | None:
        """A leitura de `estou_morto`, soltando a trava do histórico ao ver vida.

        Aqui, e não só no `_de_pe`: o personagem pode levantar FORA do ciclo
        (reviver atrasado depois de uma tentativa que deu teto), e a morte
        seguinte não pode ficar sem cartão.
        """
        vida = self._ler_vida()
        if vida is not None and vida > 0:
            self._morte_no_historico = False
            self._falhas_neste_cadaver = 0
            if self._morte_pendente:
                self.log.info("Levantei fora do ciclo da morte — conto a morte.")
                self._morte_pendente = False
                self._contar_a_morte()      # no limite, o freio já para a conta
        return vida

    def _ler_vida(self) -> float | None:
        try:
            return self._vida_pct()
        except Exception:
            return None

    def _estou_de_pe(self) -> bool:
        """Vida CONFIRMADA acima de zero. `None` é NÃO -- o espelho de
        `estou_morto`: dentro do ciclo, cego não declara que reviveu (S06-05 da
        auditoria, 30/09/2026; antes `not estou_morto()` lia o cego como de pé).
        """
        vida = self._ler_vida()
        return vida is not None and vida > 0.0

    # -- o ciclo -----------------------------------------------------------

    def resolver(self) -> bool:
        """Do aviso ao personagem de volta no ponto. `False` = pare a conta."""
        if not self._morte_no_historico:          # cadáver novo, não reclique
            self.mortes += 1
            self._morte_pendente = True
        self.log.warning("MORRI. A macro para aqui — avisando o time.")
        # ONDE e COM QUEM. É o que separa "morri no meu spot com dois adds" de
        # "morri longe, arrastado" -- e sem isso a única pista de uma morte é a
        # hora em que ela apareceu no log. Lidos UMA vez: o diagnóstico e o
        # Histórico de Mortes recebem os mesmos valores.
        onde, na_briga = self._onde_estou(), self._na_briga()
        vizinhos = self._quem_estava_em_cima()
        diagnostico_fino.anotar(
            self.log, "MORTE #%d | posição=%s | em batalha=%s | "
            "distância do ponto=%s",
            self.mortes, onde, na_briga, self._quao_longe())
        diagnostico_fino.anotar(self.log, "MORTE #%d | %s",
                                self.mortes, vizinhos)
        # ANTES do reviver: o print ainda mostra a caixa do jogo.
        if self.__anotar_no_historico is not None and not self._morte_no_historico:
            self._morte_no_historico = True
            self._seguro(lambda: self.__anotar_no_historico(onde, na_briga, vizinhos))
        self.mural.morri(self.meu_login, nick=self._meu_nick())
        self.mural.cancelar_pedido(self.meu_login)   # morto não se cura: sai da fila
        try:
            revivido_pela_fada = self._esperar_a_fada()
            if not self._continuar():
                return True
            if not revivido_pela_fada and not self._reviver_sozinho():
                if not self._continuar():     # parada imediata, 08/11/2026
                    return True
                return self._contar_reviver_que_falhou()
            self._morte_pendente = False          # contada aqui, ou pela Fada não conta
            if not revivido_pela_fada and not self._contar_a_morte():
                return False
            self._regenerar_antes_de_andar()
            comeco = time.monotonic()
            longe_antes = self._quao_longe()
            voltou = False
            for _ in range(TENTATIVAS_DE_VOLTA):
                voltou = self._voltar_ao_ponto()
                if voltou or not self._continuar():
                    break
            if not voltou and not self._continuar():
                return True                   # parada imediata, 08/11/2026
            diagnostico_fino.anotar(
                self.log, "RETORNO %s em %.0fs | distância antes=%s depois=%s",
                "ok" if voltou else "FALHOU", time.monotonic() - comeco,
                longe_antes, self._quao_longe())
            if not voltou:
                self.log.warning("Não consegui voltar ao ponto inicial depois "
                                 "de reviver — a coleira do APP termina a volta.")
        finally:
            self.mural.esquecer_morte(self.meu_login)
        if voltou:
            self.log.info("De pé e de volta ao ponto — a macro recomeça.")
        return True

    def _na_briga(self):
        """A flag de combate, PROTEGIDA. `"?"` quando a leitura falha.

        LEITURA DE MEMÓRIA EXPLODE -- o processo do jogo morre, o handle fecha,
        o endereço sai do lugar. Em qualquer outro estado isso é aceitável;
        aqui, não: uma exceção no meio do ciclo da morte interrompe a
        recuperação e deixa o personagem no chão. Achado do Codex em
        06/09/2026, ampliado -- ele viu o caso do diagnóstico, e o mesmo padrão
        estava em `_regenerar_antes_de_andar`.

        `"?"` nunca é `True` nem `False`, então todo `is True` / `is not True`
        deste arquivo continua respondendo o que respondia com `None`.
        """
        return self._seguro(self._em_batalha)

    def _sentado(self):
        """`esta_sentado`, protegido pelo mesmo motivo de `_na_briga`."""
        return self._seguro(self._esta_sentado)

    def _quem_estava_em_cima(self) -> str:
        """Os mobs vivos em volta no instante da morte -- a pergunta que fecha
        "morri por causa do spot?".

        É a diferença entre *"morri com um mob só, então é dano ou cura"* e
        *"morri com quatro em cima, então é o spot ou a corrida"* -- e sem ela a
        única pista de uma morte era a hora em que ela apareceu no log.
        """
        if self.__vizinhanca is None:
            return "vizinhança=?"
        try:
            return self.__vizinhanca()
        except Exception as exc:
            return f"vizinhança=? ({exc})"

    def _onde_estou(self):
        return self._seguro(self.__onde_estou)

    def _quao_longe(self):
        return self._seguro(self.__quao_longe)

    @staticmethod
    def _seguro(fn):
        """Diagnóstico NUNCA derruba o ciclo: sem função ou com erro, é "?"."""
        if fn is None:
            return "?"
        try:
            return fn()
        except Exception:
            return "?"

    def _contar_a_morte(self) -> bool:
        """Revivi: conta UMA morte. `False` = chegou ao limite, pare a conta."""
        agora = time.monotonic()
        if (self._ultima_morte_em is not None
                and agora - self._ultima_morte_em > JANELA_DAS_MORTES_SEGUIDAS):
            self.mortes_seguidas = 0
        self._ultima_morte_em = agora
        self.mortes_seguidas += 1
        if self._mortes_para_parar is None:
            self.log.info("Morte %d seguida(s); esta função não para por mortes.",
                          self.mortes_seguidas)
            return True
        try:
            limite = max(1, int(self._mortes_para_parar()))
        except Exception:
            limite = 3
        self.log.info("Morte %d de %d seguidas (zera após %.0f h sem morrer).",
                      self.mortes_seguidas, limite,
                      JANELA_DAS_MORTES_SEGUIDAS / 3600)
        if self.mortes_seguidas < limite:
            return True
        self.log.error("%d mortes seguidas — PARO o APP desta conta. O spot "
                       "virou armadilha, ou o ponto inicial está errado.",
                       self.mortes_seguidas)
        self._seguro(self._puxar_o_freio)
        return False

    def _contar_reviver_que_falhou(self) -> bool:
        """O reviver não pegou: NÃO é morte nova, mas tem teto por cadáver."""
        self._falhas_neste_cadaver += 1
        if self._falhas_neste_cadaver < TENTATIVAS_DE_REVIVER_POR_MORTE:
            return True
        self.log.error("O reviver não me pôs de pé em %d tentativas — PARO o "
                       "APP desta conta (não consegui reviver).",
                       self._falhas_neste_cadaver)
        self._seguro(self._puxar_o_freio)
        return False

    def _meu_nick(self) -> str:
        if self._nick is None:
            return ""
        try:
            return (self._nick() or "").strip()
        except Exception:
            return ""

    # -- 1) a Fada ---------------------------------------------------------

    def _esperar_a_fada(self) -> bool:
        """Espera a Fada reviver. `True` = ela reviveu; `False` = revive você.

        NÃO ESPERA QUEM NÃO EXISTE: sem Fada no time, ou sendo eu a própria
        Fada, o prazo não faz sentido nenhum -- ninguém vem. Decisão do usuário:
        *"caso não tenha fada, revive na hora, não faz sentido esperar"*.
        """
        fada = self._fada_do_time() if not self._sou_a_fada() else None
        if not fada:
            self.log.info("Sem Fada no time — revivo na hora.")
            return False

        vence_em = time.monotonic() + self._prazo_para_a_fada
        proximo_olhar = 0.0
        esticado = False
        while self._continuar():
            agora = time.monotonic()
            if self._estou_de_pe():
                # De pé sem eu ter clicado em nada: alguém reviveu por fora.
                self.log.info("Voltei à vida sem clicar — a Fada resolveu.")
                self._de_pe()
                return True

            if self._reconferir_a_fada and not self._seguro(self._fada_do_time):  # "?" = espera
                self.log.warning("A Fada %s não pode me reviver agora (morta, "
                                 "longe do spot ou sumida) — revivo sozinho.", fada)
                return False

            if agora >= proximo_olhar:
                proximo_olhar = agora + CADENCIA_DO_CONVITE
                if self._convite_na_tela() is True and self._aceitar_o_convite():
                    return True

            if not esticado and self.mural.fada_conjurando_em(self.meu_login):
                # ELA COMEÇOU O FEITIÇO: esticar o prazo é o que impede a
                # auto-revivência no meio dos 5 s de preparo -- que jogaria a
                # mana dela fora e faria a janela de convite aparecer para um
                # personagem já vivo.
                esticado = True
                vence_em = max(vence_em, agora + EXTENSAO_PELO_FEITICO)  # nunca encurta
                self.log.info("A Fada %s começou a conjurar — espero mais %.0fs.",
                              fada, vence_em - agora)

            if agora >= vence_em:
                self.log.warning("A Fada %s não me reviveu no prazo — revivo "
                                 "sozinho.", fada)
                return False
            if not self._dormir(PASSO_DA_ESPERA):
                return False
        return False

    def _aceitar_o_convite(self) -> bool:
        """Clica o "Ok" do convite e confirma pela VIDA que ele pegou."""
        self.log.info("Convite da Fada na tela — aceito.")
        self._clicar_no_convite()
        return self._esperar_ficar_de_pe("o convite da Fada")

    # -- 2) reviver sozinho ------------------------------------------------

    def _reviver_sozinho(self) -> bool:
        """O Jackstraw, se ele aparecer; senão o "Ok" do jogo, que revive na hora,
        perto de onde caiu, custando Exp. A escolha é de `ok_da_caixa_de_reviver`.

        REPETE ATÉ PEGAR (13/10/2026): logo depois da morte a caixa diz "Revive
        will be permitted in N seconds" e não tem "Ok" que funcione, e o Jackstraw
        abre por cima dela depois. Um clique só, no instante da morte, não achava
        caixa nenhuma -- medido na conta01: 3 tentativas, nenhum clique, conta
        parada. As repetições NUNCA clicam às cegas: clique esquerdo em
        personagem de pé anda.
        """
        self.log.info("Revivendo sozinho — o Jackstraw primeiro, se aparecer; "
                      "senão o Ok da morte.")
        self._clicar_no_ok_da_morte()
        return self._esperar_ficar_de_pe(
            "o Ok da morte",
            reclicar=lambda: self._clicar_no_ok_da_morte(as_cegas=False))

    def _de_pe(self) -> None:
        """SAI DA FILA DOS MORTOS NA HORA em que fica de pé.

        Na hora, e não no fim do ciclo: quem espera esta notícia é a FADA, que
        usa a fila para saber se o feitiço dela pegou. Deixar para o `finally`
        faria ela esperar a caminhada de volta inteira antes de atender o
        próximo -- e o teto dela venceria antes.
        """
        self.mural.esquecer_morte(self.meu_login)

    def _esperar_ficar_de_pe(self, o_que: str,
                             reclicar: Callable[[], None] | None = None) -> bool:
        """Confirma pela MEMÓRIA que o clique reviveu. `False` = não pegou.

        Pela memória e não pela tela: `hp > 0` é a definição de estar vivo, e é
        a mesma leitura que declarou a morte. `reclicar`, se vier, é repetido na
        cadência do convite enquanto ele não fica de pé.
        """
        fim = time.monotonic() + TETO_PARA_O_REVIVE_PEGAR
        proximo_clique = time.monotonic() + CADENCIA_DO_CONVITE
        while time.monotonic() < fim and self._continuar():
            if self._estou_de_pe():
                self.log.info("De pé.")
                self._de_pe()
                return True
            if reclicar is not None and time.monotonic() >= proximo_clique:
                proximo_clique = time.monotonic() + CADENCIA_DO_CONVITE
                self._seguro(reclicar)
            if not self._dormir(PASSO_DA_ESPERA):
                return False
        self.log.warning("%s não me pôs de pé em %.0fs.", o_que,
                         TETO_PARA_O_REVIVE_PEGAR)
        return False

    # -- 3) regenerar antes de andar ---------------------------------------
    def _regenerar_antes_de_andar(self) -> None:
        """Senta e espera a vida chegar ao alvo, com teto, SENTADO O TEMPO TODO.

        COM MOB EM CIMA NÃO SE SENTA: parado ali é pior que andar fraco.
        A tecla é interruptor: só aperta com "não está sentado" LIDO, também no
        meio da espera, e NUNCA LEVANTA -- andar tira o personagem do sentado
        sozinho (usuário, 16/11/2026: "100% do tempo sentado").
        """
        if self._na_briga() is True:
            self.log.info("Tem mob em cima — ando assim mesmo.")
            return
        alvo = self._parar_pct()
        vida = self._ler_vida()
        if vida is not None and vida >= alvo:
            return
        if self._sentado() is not True:
            self._apertar_sentar()
        fim = time.monotonic() + self._teto_da_regeneracao
        while time.monotonic() < fim and self._continuar():
            if self._na_briga() is True:
                self.log.info("Entrei em batalha regenerando — paro por aqui.")
                break
            if self._sentado() is False:      # não sentou ou levantou: senta de novo
                self._apertar_sentar()
            vida = self._ler_vida()
            if vida is None or vida >= alvo:
                break
            if not self._dormir(PASSO_DA_ESPERA):
                break


def montar_para_o_app(sup, executor, entrada, *, vida_pct, em_batalha,
                      esta_sentado, tecla_de_sentar: str) -> CicloDaMorte:
    """Monta o ciclo para uma conta em modo APP.

    Mora aqui, e não no supervisor, pela catraca de tamanho -- e fica bem: o
    ciclo e as peças dele são o mesmo assunto. `sup` é o `AccountSupervisor`,
    pelo mesmo motivo de `fada_montagem`: a montagem pergunta a ele coisas que
    só ele sabe (quem é a Fada do time, quem é o dono da macro, qual a janela).
    """
    from . import mural

    def continuar_app() -> bool:
        return app_continua(sup, sup.account.settings.app)

    def voltar_ao_ponto() -> bool:
        return retorno_ao_spot.depois_de_reviver(sup, executor._base_pos,
                                                 continuar_app, TETO_DO_RETORNO)

    def clicar_no_convite() -> None:
        ponto = sup.achar_o_convite_de_reviver()
        if ponto is not None:
            entrada.left_click(ponto[0], ponto[1])

    # O `ctx` que `espera.ate` pede, para o APP, que não tem `BotContext`: o
    # passo é o `_dormir` da macro (responde ao Parar), e a parada em si é vista
    # pelo `continuar()` do ciclo logo depois.
    relogio = SimpleNamespace(raise_if_stopped=lambda: None,
                              tick=executor._dormir)

    def clicar_no_ok_da_morte(as_cegas: bool = True) -> None:
        """O "Ok" do diálogo do JOGO -- revive na hora, perto de onde caiu,
        custando mais Exp. É o mesmo ponto que o BC usa desde sempre
        (`coords.revive_ok`), e NÃO o do convite da Fada: os dois ficam a 133 px
        um do outro, e trocá-los tira o personagem do spot.
        """
        from ..core import reviver_pelo_jogo  # só anota no log (P8, medição)
        from ..core.coords import coords_for_window

        reviver_pelo_jogo.anotar(sup.pid, sup.log, "antes do Ok")
        reserva = coords_for_window(sup.hwnd).revive_ok if as_cegas else None
        ponto = ok_da_caixa_de_reviver(
            sup.hwnd, reserva, sup.log, ctx=relogio, aceitar_saddle=True,
            pelo_jogo=lambda: reviver_pelo_jogo.reviver(
                sup.pid, sup.log, TETO_PARA_O_REVIVE_PEGAR))
        if ponto is not None:
            entrada.left_click(ponto[0], ponto[1])

    from .regeneracao_aprendida import ligar_ao_ciclo  # aprende a regeneração
    alvo, voltar, anotar, teto = ligar_ao_ciclo(sup, vida_pct, em_batalha, voltar_ao_ponto,
                                          lambda p, b, v: _anotar_morte_do_app(sup, p, b, v))
    return CicloDaMorte(
        log=sup.log,
        meu_login=sup.account.login,
        mural=mural,
        vida_pct=vida_pct,
        em_batalha=em_batalha,
        esta_sentado=esta_sentado,
        apertar_sentar=lambda: entrada.key(tecla_de_sentar),
        # SÓ A FADA ONLINE (16/10/2026, usuário): configurada mas deslogada, a
        # morte é como sem Fada -- revive na hora e conta. E SÓ SE ELA ME
        # ALCANÇA (26/11/2026, usuário: "se está longe da fada, não precisa
        # esperar o prazo"): ver `_longe_demais_da_fada`.
        fada_do_time=lambda: (lambda f: f if f and mural.fada_pode_reviver(f)
                              and not _longe_demais_da_fada(executor) else "")(
            sup._fada_do_meu_time()),
        mortes_para_parar=lambda: sup.account.settings.app.mortes_para_parar,
        sou_a_fada=sup._sou_a_fada,
        convite_na_tela=lambda: sup.achar_o_convite_de_reviver() is not None,
        clicar_no_convite=clicar_no_convite,
        clicar_no_ok_da_morte=clicar_no_ok_da_morte,
        voltar_ao_ponto=voltar,
        parar_pct=alvo,   # o teto é o "parar a cura" da líder
        teto_da_regeneracao=teto,
        prazo_para_a_fada=PRAZO_PARA_A_FADA_NO_APP, reconferir_a_fada=True,
        continuar=continuar_app,              # parada imediata, 08/11/2026
        dormir=executor._dormir,
        nick=lambda: (sup.account.last_char_name or "").strip(),
        # DIAGNÓSTICO: as duas perguntas que o log de uma morte precisava e não
        # tinha -- onde ela aconteceu e a que distância do ponto de farm.
        onde_estou=lambda: executor._posicao_atual() if executor._posicao_atual
        else "?",
        quao_longe=executor.distancia_da_base,
        vizinhanca=lambda: _vizinhanca(sup),
        puxar_o_freio=sup.puxar_o_freio_da_morte,
        anotar_no_historico=anotar,
    )


def _print_da_janela(hwnd: int):
    """A captura para o cartão. `None` se falhar -- o cartão sai sem print."""
    try:
        from ..core.vision import capture_window

        return capture_window(hwnd)
    except Exception:
        return None


def _nome_do_alvo(memoria) -> str | None:
    """SÓ PARA O RELATÓRIO (ver `core/mortes.py`): o nome erra em ~2,6%."""
    try:
        return (memoria.alvo_atual() or {}).get("nome")
    except Exception:
        return None


def anotar_morte_da_cave(ctx, modo: str, fase: str | None) -> None:
    """BC e HH: grava a morte no Histórico de Mortes. Nunca levanta.

    `fase` é o estado em que o personagem estava VIVO pela última vez -- quem
    chama guarda, porque quando a morte é vista o estado já virou RECUPERAR.
    """
    from ..core import mortes

    def _ler(leitura):
        try:
            return leitura()
        except Exception:
            return None

    try:
        mortes.registrar(
            conta=ctx.account_login,
            personagem=ctx.char_name or ctx.account.char_name,
            modo=modo,
            fase=fase,
            posicao=_ler(ctx.memory.position),
            local=_ler(ctx.memory.location),
            run=ctx.stats.runs,
            em_batalha=_ler(ctx.memory.in_battle),
            alvo=_nome_do_alvo(ctx.memory),
            pid=ctx.pid,
            quadro=_print_da_janela(ctx.hwnd),
        )
    except Exception:
        ctx.log.debug("Não consegui registrar a morte no histórico",
                      exc_info=True)


def _longe_demais_da_fada(executor) -> bool:
    """Morri onde a Fada NÃO me alcança? Então esperá-la é tempo perdido.

    Ela não sai do spot para buscar ninguém: abandonaria os outros, que também
    podem morrer (usuário, 26/11/2026: "50 u já é muito longe"). Ver
    `fada_montagem.ALCANCE_DA_CURA`, o MESMO número com que a Fada trabalha.
    Sem leitura da distância: espera, como antes.
    """
    # Import local: o `fada_montagem` importa este módulo.
    from .fada_montagem import ALCANCE_DA_CURA

    try:
        distancia = executor.distancia_da_base()
    except Exception:
        return False
    return isinstance(distancia, (int, float)) and distancia > ALCANCE_DA_CURA


def _anotar_morte_do_app(sup, posicao, em_batalha, vizinhanca: str) -> None:
    """APP: grava a morte no Histórico de Mortes. Nunca levanta.

    Abre a leitura aqui e fecha na saída, como `_vizinhanca`: uma morte por vez,
    um handle por morte.
    """
    from ..core import mortes
    from ..core.memory import Memory

    local = alvo = memoria = None
    try:
        memoria = Memory(sup.pid)
        local = memoria.location()
        alvo = _nome_do_alvo(memoria)
    except Exception:
        pass
    finally:
        if memoria is not None:
            try:
                memoria.close()
            except Exception:
                pass
    mortes.registrar(
        conta=sup.account.login,
        personagem=(sup.account.last_char_name or sup.account.char_name),
        modo="APP",
        posicao=(tuple(posicao) if isinstance(posicao, (tuple, list))
                 and len(posicao) == 2 else None),
        local=local,
        em_batalha=em_batalha if isinstance(em_batalha, bool) else None,
        alvo=alvo,
        vizinhanca=vizinhanca,
        pid=sup.pid,
        quadro=_print_da_janela(sup.hwnd),
    )


def _vizinhanca(sup) -> str:
    """Quem estava por perto, lido no instante da morte.

    ABRE A LEITURA AQUI, E FECHA NA SAÍDA. O `Memory` do modo APP é um local do
    supervisor, e puxá-lo até aqui obrigaria a mexer na montagem inteira por uma
    linha de log. Uma morte por vez, um handle por morte -- e o `finally` garante
    que ele não vaza.

    NUNCA LEVANTA: diagnóstico que derruba o ciclo da morte é pior que
    diagnóstico nenhum.
    """
    from ..core import vizinhanca
    from ..core.memory import Memory

    memoria = None
    try:
        memoria = Memory(sup.pid)
        return vizinhanca.resumo(memoria)
    except Exception as exc:
        return f"vizinhança=? ({exc})"
    finally:
        if memoria is not None:
            try:
                memoria.close()
            except Exception:
                pass
