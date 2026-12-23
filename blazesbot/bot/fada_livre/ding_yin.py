"""O DING YIN (DR): quando a Fada pode sair da área segura para reviver.

Pedido do usuário (06/12/2026, grilling): o Ding Yin é mais simples que o Flower
Aroma. Um lure gira com ele num oval; a Fada fica numa área segura (a coordenada
fixa, no corredor acima da arena) e de lá revive quem morrer. O jogo leva a Fada
sozinho até o alcance máximo do reviver quando ela seleciona o morto e aperta a
tecla (dentro de cave não há caminho automático; a própria skill anda). A regra:
ELA NÃO PODE MORRER. Então só lança com o chefe longe do lugar de onde vai lançar
e do caminho até lá, e larga se ele chegar, menos nos últimos 2 s do preparo.

FASE 1 (esta): sem nada medido do Ding Yin. O alcance do reviver, a escada entre o
corredor e a arena e o nome do mapa saem do log `FADA livre [DR]` da primeira luta.
Sem a escada, quando o jogo não a leva (sem caminho), ela não insiste.

Funções puras: quem chama passa as posições e o chefe (`core.pocas_do_chao.Chefe`).
"""
from __future__ import annotations

import math
import time
from typing import TYPE_CHECKING, Any

from ...core.opcoes_da_fada_livre import FadaLivreConfig
from ...core.pocas_do_chao import Chefe
from . import fuga

if TYPE_CHECKING:
    from .laco import Alvo

Ponto = tuple[int, int]

NOME = "Ding Yin"
# A MEDIR (log `[DR] de pé`): onde o jogo para a Fada antes de lançar. Os 30 u do
# laço são chute; o usuário diz que ela "quase sempre revive no máximo".
ALCANCE_ESTIMADO_DO_REVIVER = 28.0
# O reviver prepara por 5 s (tooltip); nos últimos 2 s ela não larga (usuário).
DURACAO_DO_PREPARO = 5.0
PRAZO_FINAL_SEM_LARGAR = 2.0
# Pedaços do caminho conferidos contra o chefe (reta dela até o ponto do reviver).
PEDACOS_DO_CAMINHO = 8
# Fase 1, tudo a medir pelo log `[DR]`. Sem sair do lugar por um preparo inteiro
# mais isto depois do reviver = o jogo não achou caminho (sem a escada, não insiste).
PARTIDA_DO_REVIVER_DR = 1.5
# O teto de um reviver do Ding Yin: a ida pelo jogo mais o preparo de 5 s.
TETO_DO_REVIVER_DR = 20.0
# Esperando o chefe se afastar: o log da espera repete no máximo a cada isto.
PRAZO_ENTRE_LOGS_DR = 3.0
# A releitura enquanto a ida e o preparo correm, e a próxima olhada num morto
# que ainda não dá para reviver (as do laço: `PASSO_DA_ESPERA`, `PASSO_DA_LEITURA_DO_TIME`).
PASSO_DO_ACOMPANHAMENTO_DR = 0.2
PASSO_DA_ESPERA_DR = 0.15
# A VOLTA PELO CAMINHO do jogo (Fase 1, a medir): um ponto a cada isto (u), chegou a
# isto do ponto passa ao próximo, desiste do ponto depois do teto; reclica no passo.
ESPACO_DA_VOLTA = 8.0
CHEGOU_NO_PONTO_DA_VOLTA = 4.0
TETO_POR_PONTO_DA_VOLTA = 5.0
PASSO_DA_VOLTA_DR = 0.5


def e_ele(nome: str) -> bool:
    return (nome or "").strip().lower() == NOME.lower()


def ponto_do_reviver(eu: Ponto, morto: Ponto) -> Ponto:
    """Onde ela deve parar: no alcance máximo do corpo, do lado de onde vem."""
    d = math.dist(eu, morto)
    if d <= ALCANCE_ESTIMADO_DO_REVIVER:
        return eu
    k = ALCANCE_ESTIMADO_DO_REVIVER / d
    return (round(morto[0] + (eu[0] - morto[0]) * k),
            round(morto[1] + (eu[1] - morto[1]) * k))


def folga_do_caminho(eu: Ponto, ponto: Ponto, chefe: Chefe) -> float:
    """A menor distância do chefe (agora e previsto, `fuga.PREVISAO`) ao caminho
    reto dela até `ponto`, ponto incluído.

    shortcut: a reta, não o caminho real do jogo (que passa pela escada); vale até
    a escada ser medida (Fase 2).
    """
    pedacos = [(eu[0] + (ponto[0] - eu[0]) * i / PEDACOS_DO_CAMINHO,
                eu[1] + (ponto[1] - eu[1]) * i / PEDACOS_DO_CAMINHO)
               for i in range(PEDACOS_DO_CAMINHO + 1)]
    return min(fuga.longe(p, chefe) for p in pedacos)


def deve_largar(eu: Ponto, chefe: Chefe, distancia: float,
                preparando_ha: float | None) -> bool:
    """Larga o reviver se o chefe chega (agora ou previsto) a menos de `distancia`.

    `preparando_ha`: segundos parada lançando; None = ainda andando. Nos últimos
    `PRAZO_FINAL_SEM_LARGAR` do preparo nunca larga: o reviver já sai.
    """
    if (preparando_ha is not None
            and preparando_ha >= DURACAO_DO_PREPARO - PRAZO_FINAL_SEM_LARGAR):
        return False
    return fuga.longe(eu, chefe) < distancia


def rarefazer(pontos: list[Ponto], espaco: float) -> list[Ponto]:
    """Um ponto a cada `espaco` u (o último sempre fica): menos cliques, mesmo trajeto."""
    if not pontos:
        return []
    saida = [pontos[0]]
    for q in pontos[1:]:
        if math.dist(saida[-1], q) >= espaco:
            saida.append(q)
    if saida[-1] != pontos[-1]:
        saida.append(pontos[-1])
    return saida[1:] if len(saida) > 1 else saida

def dr_ligado(cfg: FadaLivreConfig) -> bool:
    """Uma das flags DR ligada (Aroma ou Ding Yin)."""
    return bool(cfg.fugir_do_aroma or cfg.ding_yin)


class ReviverDoDingYin:
    """O reviver no Ding Yin, guardado pelo `laco.FadaLivre` em `self.dr`.

    Usa as peças e o estado DELA (`fada.p`, `fada.e`, `fada.log`) e os passos dela
    (`_morri`, `_alvo_agora`, `_selecionar`...). Mora aqui porque é a pergunta deste
    módulo: quando e como sair da área segura.
    """

    def __init__(self, fada: Any) -> None:
        self.f = fada

    def chefe(self) -> Chefe | None:
        """O Ding Yin à vista, com a flag ligada, e a velocidade dele; senão None."""
        p = self.f.p
        if p.chefe is None or not p.config().ding_yin:
            return None
        visto = p.chefe()
        if visto is None or not e_ele(visto[0]):
            return None
        return self.f.e.rastro.ver(visto[1])

    def _log_dr(self, chave: str, texto: str, *args: Any) -> None:
        """Log da espera, no máximo a cada `PRAZO_ENTRE_LOGS_DR` por motivo."""
        agora = time.monotonic()
        if agora - self.f.e.ultimo_log_dr.get(chave, -1e9) >= PRAZO_ENTRE_LOGS_DR:
            self.f.e.ultimo_log_dr[chave] = agora
            self.f.log.info("FADA livre [DR]: " + texto, *args)

    def reviver(self, alvo: Alvo, chefe: Chefe | None) -> bool:
        """Reviver no Ding Yin: só com o chefe longe do caminho; o JOGO leva até lá.

        Ela seleciona o morto e aperta a tecla; a skill anda sozinha até o alcance
        (usuário, 06/12/2026). Não anda por conta própria: sem a escada medida, o
        que o jogo não alcança fica para a Fase 2. `chefe` None = ele não está à
        vista (morto, longe ou o nome não bateu): revive sem a trava, e avisa.
        """
        p, cfg = self.f.p, self.f.p.config()
        pos = p.posicoes() or {}
        eu, morto = pos.get(""), pos.get(alvo.nick.lower())
        if eu is None or morto is None:
            self._log_dr(f"pos:{alvo.nick}", "%s morto, mas sem a posição %s; espero.",
                         alvo.nick, "minha" if eu is None else "do corpo")
            self._esperar_dr(alvo)
            return True
        limite = float(cfg.distancia_ding_yin)
        ponto = ponto_do_reviver(eu, morto)
        folga = math.inf if chefe is None else folga_do_caminho(eu, ponto, chefe)
        if chefe is None:
            self._log_dr("sem_chefe", "não vejo o %s; revivo sem a trava do chefe.", NOME)
        elif folga < limite:
            self._log_dr(f"longe:{alvo.nick}", "espero para reviver %s: chefe em %s, a "
                         "%.0f u do caminho até %s (mínimo %.0f); corpo em %s, eu em %s.",
                         alvo.nick, chefe.pos, folga, ponto, limite, morto, eu)
            self._esperar_dr(alvo)
            return True
        self.f._desmontar()
        if not self.f._selecionar(alvo):
            self.f._desistir(alvo.nick)
            return True
        chave = alvo.nick.lower()
        self.f.e.tentativas[chave] = self.f.e.tentativas.get(chave, 0) + 1
        self.f.e.ultima_tentativa[chave] = time.monotonic()
        self.f.e.revives += 1
        self.f.log.info("FADA livre [DR]: revivendo %s (tentativa %d): corpo em %s, eu em %s, "
                        "ponto estimado %s, chefe %s.", alvo.nick, self.f.e.tentativas[chave],
                        morto, eu, ponto, "fora de vista" if chefe is None
                        else f"em {chefe.pos}, a {folga:.0f} u do caminho")
        p.apertar_reviver()
        return self._acompanhar_dr(alvo, eu, morto, limite)

    def _esperar_dr(self, alvo: Alvo) -> None:
        """Não conta tentativa: só adia a próxima olhada neste morto."""
        self.f.e.sem_tentar_ate[alvo.nick.lower()] = time.monotonic() + PASSO_DA_ESPERA_DR

    def _zona(self) -> str:
        p = self.f.p
        return (p.zona() if p.zona else None) or "?"

    def _acompanhar_dr(self, alvo: Alvo, inicio: tuple[int, int], morto: tuple[int, int],
                       limite: float) -> bool:
        """Segue a ida do jogo e o preparo; larga se o chefe chegar. Loga a trilha
        (posição e distância do chefe): é a medição da Fase 2. De pé ou largado, volta
        pelo MESMO caminho: em linha reta bateria na parede (usuário)."""
        p = self.f.p
        comeco = ultimo_movimento = time.monotonic()
        anterior, andou, trilha, caminho = inicio, False, [], [inicio]
        while p.continuar() and time.monotonic() - comeco < TETO_DO_REVIVER_DR:
            if self.f._morri():
                return True
            agora = time.monotonic()
            atual = self.f._alvo_agora(alvo.nick)
            if atual is not None and not atual.morto:
                self.f.log.info(
                    "FADA livre [DR]: %s de pé em %.1f s. Parei em %s, a %.1f u do corpo (%s); "
                    "trilha %s; mapa %s.", alvo.nick, agora - comeco, anterior,
                    math.dist(anterior, morto), "o alcance real do reviver" if andou
                    else "sem andar: o alcance é pelo menos isto", trilha, self._zona())
                self._voltar_pelo_caminho(caminho)
                return True
            eu = (p.posicoes() or {}).get("")
            if eu is not None and eu != anterior:
                anterior, andou, ultimo_movimento = eu, True, agora
                caminho.append(eu)
            parada_ha = agora - ultimo_movimento
            # Parada pode ser o preparo (o corpo já no alcance, que não sabemos): só
            # é "sem caminho" longe do corpo e depois de um preparo inteiro parada.
            if (not andou and parada_ha >= DURACAO_DO_PREPARO + PARTIDA_DO_REVIVER_DR
                    and math.dist(inicio, morto) > ALCANCE_ESTIMADO_DO_REVIVER):
                self.f.log.warning("FADA livre [DR]: o jogo não me levou até %s (corpo em %s, "
                                   "eu em %s, mapa %s): sem caminho daqui. Sem a escada "
                                   "medida, não insisto.", alvo.nick, morto, inicio,
                                   self._zona())
                self.f._desistir(alvo.nick)
                return True
            chefe = self.chefe()
            if chefe is not None:
                longe = round(fuga.longe(anterior, chefe))
                if not trilha or trilha[-1][0] != anterior or abs(trilha[-1][1] - longe) >= 3:
                    trilha.append((anterior, longe))   # só o que mudou: o log fica legível
                preparando_ha = parada_ha if parada_ha > 0 else None
                if deve_largar(anterior, chefe, limite, preparando_ha):
                    self._largar_dr(alvo, anterior, chefe, preparando_ha)
                    self._voltar_pelo_caminho(caminho)
                    return True
            if not p.dormir(PASSO_DO_ACOMPANHAMENTO_DR):
                return False
        self.f.log.warning("FADA livre [DR]: %s não levantou em %.0f s; trilha %s.",
                           alvo.nick, TETO_DO_REVIVER_DR, trilha)
        self._voltar_pelo_caminho(caminho)
        return True

    def _largar_dr(self, alvo: Alvo, eu: tuple[int, int], chefe: Chefe,
                   preparando_ha: float | None) -> None:
        """O chefe chegou: a volta pelo minimapa corta o preparo. A tentativa não
        conta (usuário, 06/12/2026)."""
        chave = alvo.nick.lower()
        self.f.e.tentativas[chave] = max(0, self.f.e.tentativas.get(chave, 1) - 1)
        self.f.e.ultima_tentativa.pop(chave, None)
        self.f.e.revives -= 1
        self.f.log.info("FADA livre [DR]: largo o reviver de %s: chefe em %s, a %.0f u de mim "
                        "(%s).", alvo.nick, chefe.pos, fuga.longe(eu, chefe),
                        "andando" if preparando_ha is None else f"{preparando_ha:.1f} s parada")

    def _voltar_pelo_caminho(self, caminho: list[tuple[int, int]]) -> None:
        """Refaz ao contrário o caminho que o jogo andou, pelo minimapa, até o ponto de
        partida (a área segura); dali a volta normal à fixa assume. Sem andar, nada."""
        p = self.f.p
        if len(caminho) < 2 or p.passo_ate is None:
            return
        pontos = rarefazer(list(reversed(caminho)), ESPACO_DA_VOLTA)
        self.f.log.info("FADA livre [DR]: volto pelo caminho do jogo (%d pontos até %s).",
                        len(pontos), pontos[-1])
        for alvo in pontos:
            limite = time.monotonic() + TETO_POR_PONTO_DA_VOLTA
            while p.continuar() and time.monotonic() < limite and not self.f._morri():
                eu = (p.posicoes() or {}).get("")
                if eu is not None and math.dist(eu, alvo) <= CHEGOU_NO_PONTO_DA_VOLTA:
                    break
                p.passo_ate(alvo)
                if not p.dormir(PASSO_DA_VOLTA_DR):
                    return


def _autoconferir() -> None:
    parado = Chefe((0, 0), (0.0, 0.0))
    assert ponto_do_reviver((0, 0), (10, 0)) == (0, 0)            # já no alcance
    assert ponto_do_reviver((100, 0), (0, 0)) == (28, 0)
    assert folga_do_caminho((100, 0), (28, 0), parado) == 28.0
    vindo = Chefe((60, 0), (-10.0, 0.0))                         # chega em 3 s
    assert folga_do_caminho((100, 0), (28, 0), vindo) <= 2.0
    assert deve_largar((20, 0), parado, 26, None)
    assert deve_largar((20, 0), parado, 26, 2.0)
    assert not deve_largar((20, 0), parado, 26, 3.5)              # últimos 2 s
    assert not deve_largar((40, 0), parado, 26, None)
    assert e_ele(" ding yin ") and not e_ele("Flower Aroma")
    assert rarefazer([(0, 0), (3, 0), (9, 0), (12, 0)], 8) == [(9, 0), (12, 0)]


_autoconferir()
