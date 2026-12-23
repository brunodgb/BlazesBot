"""A FADA QUE JOGA COMO DANO SE CURA SOZINHA -- 21/12/2026.

Relato do usuário com uma Fairy rodando a macro do APP: pedia cura e só tinha
poção ou sentar, porque a `CuraDoApp` não usa a skill de cura.

Classe Fairy com "Cura"/"Cure Spell" e "Selecionar a si mesmo" nas teclas mira
em si e se cura até o "parar a cura", antes de Fada do time, poção e sentar.
QUANDO (usuário, 21/12/2026): fora de batalha, abaixo do "pedir cura"; EM
batalha, só no crítico (`fada.hp_critico`: metade dele). Começou fora de batalha
e um mob veio antes do crítico, volta à macro. Com "travar posição" ligada,
SEMPRE volta ao spot antes de lançar a cura (usuário, 22/12/2026). Quem decide é a CLASSE, não a
opção "fada": a curandeira do time roda outro laço (`_rodar_fada`) e nem passa
por aqui. Falhou a skill, vale o caminho de sempre da `CuraDoApp`.

A POÇÃO DE BATALHA (usuário, 22/12/2026) também mora aqui e vale para qualquer
classe: em luta, com a vida abaixo de `app.pocao_batalha_pct`, aperta
`keys.battle_hp_potion`. Nasce desligada (0). É a única poção que o jogo aceita
em batalha (`docs/REGRAS-DO-JOGO.md`).

Fica fora de `cura.py` porque aquele arquivo está no teto de linhas.
"""

from __future__ import annotations

import time

from ...core.identidade import CLASSE_FAIRY
from ...core.target_hybrid import TETO_PARA_O_ALVO_TROCAR, esperar_o_alvo_trocar
from ..fada import ESPERA_ENTRE_CURAS, TETO_DA_CURA_SEGUNDOS, hp_critico
from .cura import SEGUNDOS_ENTRE_SOCORROS, CuraDoApp

# Toques de TAB para sair da própria mira depois de se curar em batalha.
TENTATIVAS_DE_TAB_APOS_CURA = 3


class CuraDaFada(CuraDoApp):
    """A `CuraDoApp` de sempre, com a skill de cura na frente para a Fairy."""

    def __init__(self, *, conta, memoria, **resto) -> None:
        super().__init__(**resto)
        self._conta = conta
        self._memoria = memoria
        self._skill_falhou_ate = 0.0
        self._pocao_de_batalha_em = 0.0
        self._avisou_sem_pocao_de_batalha = False

    def cuidar(self) -> bool:
        vida = self._vida_pct()
        if self._precisa(vida) and self._curar_com_skill(vida):
            self._voltas_presas = 0
            return True
        return super().cuidar()         # relê a vida: a tentativa pode demorar

    def socorro(self, vida: float | None = None) -> bool:
        if vida is None:
            vida = self._vida_pct()
        if self._precisa(vida) and self._curar_com_skill(vida):
            return True
        bebi = self._pocao_de_batalha(vida)
        return super().socorro(vida) or bebi      # o de sempre avisa a Fada

    def _pocao_de_batalha(self, vida: float | None) -> bool:
        limite = self._conta.settings.app.pocao_batalha_pct
        if vida is None or not 0.0 < vida < limite or self._em_batalha() is not True:
            return False
        agora = time.time()
        if agora - self._pocao_de_batalha_em < SEGUNDOS_ENTRE_SOCORROS:
            return False
        tecla = (self._conta.settings.keys.battle_hp_potion or "").strip()
        if not tecla:
            if not self._avisou_sem_pocao_de_batalha:
                self._avisou_sem_pocao_de_batalha = True
                self.log.warning("APP: a poção de batalha está ligada, mas sem tecla. "
                                 "Escolha uma em Editar conta > Teclas.")
            return False
        self._pocao_de_batalha_em = agora
        self.pocoes_gastas += 1
        self._apertar(tecla)
        self.log.info("APP: vida em %.0f%% em batalha; poção de batalha (tecla %s).",
                      vida, tecla)
        return True

    def _precisa(self, vida: float | None) -> bool:
        if vida is None or not 0.0 < vida < self._pedir_pct():
            return False
        return self._em_batalha() is not True or vida <= hp_critico(self._pedir_pct())

    # Depois de ESPERAR sair de batalha, a `CuraDoApp` chama a Fada ou a poção:
    # a Fairy tenta a própria skill antes.
    def _esperar_a_fada(self, vida: float) -> bool:
        return self._curar_com_skill(vida) or super()._esperar_a_fada(vida)

    def _curar(self, vida_inicial: float) -> bool:
        return self._curar_com_skill(vida_inicial) or super()._curar(vida_inicial)

    # -- leituras ----------------------------------------------------------

    def _ler(self, leitura):
        try:
            return leitura(self._memoria)
        except Exception:
            return None                 # "não sei" (memória ausente ou falha)

    def _minha_cura(self) -> tuple[str, str, str, str] | None:
        """`(auto-seleção, Cura, Cure Spell, próximo alvo)`; `None` = não é Fairy."""
        classe = self._ler(lambda m: m.classe()) or self._conta.classe
        if classe != CLASSE_FAIRY:
            return None
        k = self._conta.settings.keys
        teclas = (k.self_target, k.heal_skill, k.cure_spell, k.next_target)
        return tuple((t or "").strip() for t in teclas)

    def _id_do_alvo(self) -> int | None:
        return self._ler(lambda m: m.id_do_alvo())

    def _mirando_em_mim(self) -> bool | None:
        return self._ler(lambda m: m.estou_mirando_em_mim(m.id_do_alvo()))

    # -- a cura ------------------------------------------------------------

    def _curar_com_skill(self, vida: float) -> bool:
        """`False` = não é Fada, faltam teclas, ou a skill não deu conta."""
        if time.time() < self._skill_falhou_ate:
            return False
        teclas = self._minha_cura()
        if teclas is None:
            return False
        eu, cura, cure_spell, proximo = teclas
        if not eu or not (cura or cure_spell):
            return False

        # AO SPOT PRIMEIRO; sem "travar posição" isto não anda. No caminho a
        # situação muda (mob veio, vida subiu): pergunta de novo.
        self._voltar_ao_ponto()
        vida = self._vida_pct() or vida
        if not self._precisa(vida):
            return True

        self.log.info("APP: Fada com %.0f%% de vida; curando a mim mesma.", vida)
        # CONFIRMA A MIRA antes de curar; tecla logo após skill pode ser engolida.
        for _ in range(2):
            self._apertar(eu)
            if self._mirei_em_mim():
                break
        else:
            self.log.warning("APP: não consegui mirar em mim (tecla %s).", eu)
            self._skill_falhou_ate = time.time() + SEGUNDOS_ENTRE_SOCORROS
            return False
        if cure_spell:
            self._apertar(cure_spell)

        fim = time.monotonic() + TETO_DA_CURA_SEGUNDOS
        atual: float | None = vida
        lutando = self._em_batalha() is True
        interrompida = False
        while time.monotonic() < fim and self._continuar():
            atual = self._vida_pct()
            if atual is not None and (atual <= 0.0 or atual >= self._parar_pct()):
                break
            if not lutando and self._em_batalha() is True:
                if atual is not None and atual > hp_critico(self._pedir_pct()):
                    interrompida = True     # o mob veio: a macro o mata
                    break
                lutando = True
            self._apertar(cura or cure_spell)
            proximo_toque = time.monotonic() + ESPERA_ENTRE_CURAS
            while time.monotonic() < proximo_toque:
                self._passo()

        self._soltar_a_mim(proximo)
        if interrompida:
            self.log.info("APP: entrei em batalha me curando; volto à macro.")
            return True

        # Parar entre o "pedir" e o "parar" (mob batendo) também é cura boa.
        if atual is not None and atual >= self._pedir_pct():
            self.curas += 1
            self.log.info("APP: curada em %.0f%%; volto à macro.", atual)
            return True
        if not self._continuar():
            return True
        self._skill_falhou_ate = time.time() + SEGUNDOS_ENTRE_SOCORROS
        self.log.warning("APP: me curei com a skill e a vida ficou em %s%% "
                         "(mana, tecla ou dano demais).",
                         "?" if atual is None else f"{atual:.0f}")
        return False

    def _mirei_em_mim(self) -> bool:
        fim = time.monotonic() + TETO_PARA_O_ALVO_TROCAR
        while time.monotonic() < fim and self._continuar():
            if self._mirando_em_mim() is True:
                return True
            self._passo()
        return False

    def _soltar_a_mim(self, proximo: str) -> None:
        """Senão a macro fica batendo em mim. Em batalha o TAB pega o mob (o
        executor não troca de alvo lutando, então aqui se confere); fora dela,
        ESC -- só mirando em mim, porque sem alvo ele abre o menu do sistema."""
        if proximo and self._em_batalha() is True:
            eu = self._id_do_alvo()
            for _ in range(TENTATIVAS_DE_TAB_APOS_CURA):
                self._apertar(proximo)
                if esperar_o_alvo_trocar(self._id_do_alvo, eu,
                                         dormir=lambda _s: self._passo(),
                                         continuar=self._continuar) is not None:
                    return
        if self._mirando_em_mim() is True:
            self._apertar("esc")
