"""O ALVO PARADO: 5 s sem perder vida, ou a mira em mim, com a luta no ar.

=========================================================================
A DECISÃO (usuário, 30/09/2026) -- substitui a de 08/09 ("o detector saiu")
=========================================================================

*"se identificar que não está baixando a vida é importante trocar de alvo para
não ficar travado (...) se em 5 segundos não perdeu vida é pq o mob resetou, ou
ele é inválido, ou está muito longe (...) o importante é que deve trocar para
matar os mobs próximos, por isso o F1 é importante"*.

A reação é a que a HH já usa quando o TAB não sai do cadáver: F1 + TAB
(`CombatEngine.reancorar_o_alvo`). O F1 zera a mira num ponto conhecido e o TAB
pega o mob mais próximo. O usuário: *"o F1 + TAB não tem risco na prática, ele
só serve para resetar o target"*.

=========================================================================
O QUE FOI MEDIDO (logs de dev, 28-30/09/2026, ~34 h, conta conta01, HH)
=========================================================================

  * Mob comum MORTO (n=6.412): maior intervalo sem a vida cair desde a
    aquisição p50 1,5 s, p99 2,8 s. Só 15 (0,23%) passaram de 5 s -- o custo da
    regra: 15 F1+TAB à toa em 34 h, todos inofensivos.
  * 177 travamentos reais, TODOS a 100% o tempo inteiro, o pior de 297 s.
  * 5 lutas bateram o teto de 300 s: 1 mob parado e 3 com a mira EM MIM (com os
    mobs batendo) -- os quatro resolvidos por isto; o 5º foi na Dupla, lido pela
    tela, fora do escopo.
  * A mira em mim é NORMAL por ~3 s no fim de quase todo pacote (o último mob
    morre, o F1+TAB não acha ninguém): 238 de 324 episódios abaixo de 5 s. Por
    isso ela usa a MESMA janela de 5 s, e não um TAB na hora.

=========================================================================
AS REGRAS DA JANELA
=========================================================================

  * SÓ A VIDA PELA MEMÓRIA CONTA. Leitura pela tela não mexe no relógio: foi a
    leitura da vida pela tela que fez o APP largar essa régua em 01/09/2026.
  * "Perdeu vida" = ficou abaixo da MENOR vida já vista neste alvo. Mob que
    RESETOU (a vida voltou a subir) não conta como perda.
  * Cadáver que o TAB não largou (vida 0 pela memória) também fica parado -- e é
    trocado do mesmo jeito.
  * UM id por vez, sem lista de ignorados (a regra do APP, do usuário: *"os IDs
    podem mudar e acabar percebendo errado"*). Trocou de id, o relógio recomeça.
  * O FREIO É O PRÓPRIO ESPAÇAMENTO: cada disparo reinicia o relógio, então sai
    no máximo um F1+TAB a cada `LIMITE_SEM_PERDER_VIDA`, sem desistir. Da 3ª
    falha seguida em diante, WARNING -- quem investiga precisa ver.
  * Vale só onde quem chama liga: a luta de mob comum da HH (pacote, limpeza,
    "voltar ao ponto") e, desde 25/10/2026, a luta dos quatro pontos de boss
    -- o Callet ficou 55 s a 100% na mira até um TAB manual. (Antes a fase de
    boss ficava de fora porque o Callet parou 10,3 s antes do primeiro dano.)
  * PERTO DE BOSS, SÓ A METADE "MIRA EM MIM" (`so_a_mira_em_mim=True`): em
    "voltar ao ponto do <boss>" e na cura de emergência a mira pode ser o boss,
    e os 5 s sem perder vida o largariam. Mas F1+TAB com a mira em MIM não larga
    boss nenhum -- e 3 dos 5 tetos de 300 s foram exatamente "voltar ao ponto do
    Purple" com a mira em mim.
"""
from __future__ import annotations

import logging

# O número do USUÁRIO (30/09/2026): *"se em 5 segundos não perdeu vida"*.
# Conferido contra o log: p99 de 2,8 s sem cair em mob comum que morreu.
LIMITE_SEM_PERDER_VIDA = 5.0

# A HH usa 3 s para o MOB sem perder vida (usuário, 07/11/2026): acima do p99
# de 2,8 s medido; no conta01 85 de 477 pontos acabavam com um mob ocioso na
# mira, e bater nele segurava a flag (9,8 s da última morte à flag baixa, contra
# p50 3,7 s). A MIRA EM MIM segue em 5 s: ela é normal por ~3 s no fim do pacote.
# VOLTOU PARA 5 s no mesmo dia (log 15:45-19:58, n≈27 lutas por boss): os disparos
# "sem perder vida" DOBRARAM na Dupla do conta01 (0,91 -> 1,79 por luta) e a luta
# piorou 28,3 -> 31,0 s -- boss que demora a engajar (o Callet: 10,3 s) era largado
# cedo --, e o usuário pediu F1 só quando necessário.
LIMITE_DO_MOB_NA_HH = 5.0

# A partir de quantos disparos seguidos sem progresso o log avisa em WARNING.
DISPAROS_ATE_O_AVISO = 3


class AlvoParado:
    """O relógio de UMA luta. Crie um novo por luta -- nada atravessa lutas."""

    def __init__(self, log: logging.Logger | logging.LoggerAdapter,
                 janela: float = LIMITE_SEM_PERDER_VIDA, *,
                 so_a_mira_em_mim: bool = False, ocioso=None, soltar=None,
                 vigia=None, sem_nome_na_hora: bool = True) -> None:
        # `ocioso(info)` -> 'trocar' | 'soltar' | None, consultado a cada alvo
        # novo; `soltar()` é o F1 sozinho. Quem usa: `hh/mob_ocioso.py` (Purple).
        # `vigia(info)` -> 'soltar' | None, consultado a CADA leitura (não só no
        # alvo novo). Quem usa: `hh/dupla.py`.
        self._ocioso, self._soltar, self._vigia = ocioso, soltar, vigia
        self._log = log
        # `False` nos pontos de boss: o Purple já veio sem nome (13/12/2026).
        self._sem_nome_na_hora = sem_nome_na_hora
        self._janela = janela  # o mob sem perder vida
        self._janela_da_mira = LIMITE_SEM_PERDER_VIDA  # a mira em mim
        self._so_a_mira_em_mim = so_a_mira_em_mim
        self._id: int | None = None
        self._desde = 0.0
        self._menor: float | None = None
        self._disparos = 0

    def parado(self, info, agora: float) -> bool:
        """`True` = hora de F1+TAB. `info` é o `AlvoInfo` da leitura corrente.

        Sem leitura ou sem alvo não decide nada: a flag alta sem mira é o caso
        do TAB da morte, que já tem o seu tratamento.
        """
        if info is None or not info.tem_alvo:
            return False
        if (self._vigia is not None and self._soltar is not None
                and self._vigia(info) == "soltar"):
            self._soltar()
            return False
        sou_eu = getattr(info, "sou_eu", False)
        vida = info.entidade.get("hp") if info.pela_memoria else None
        # A TROCA DE ID vem ANTES do filtro da tela: um alvo lido só pela tela
        # também é "outro alvo", e voltar ao id anterior não herda o relógio.
        if info.target_id != self._id:
            self._id, self._desde, self._menor = info.target_id, agora, vida
            acao = self._ocioso(info) if self._ocioso is not None else None
            if acao == "soltar" and self._soltar is not None:
                self._soltar()
            return acao == "trocar"
        # ALVO SEM NOME NÃO ESPERA A JANELA (25/10/2026), na 2ª leitura do
        # mesmo id. Sem nome = nem o jogo nem a memória souberam dizer.
        # MENOS NOS PONTOS DE BOSS (usuário, 13/12/2026): o Purple veio sem
        # nome, perdia vida e foi largado; ali vale a janela normal.
        if (self._sem_nome_na_hora and info.pela_memoria and not sou_eu
                and not (info.entidade or {}).get("nome")):
            self._desde, self._disparos = agora, self._disparos + 1
            self._log.info("Alvo #%s sem nome na memória (não toma dano): "
                           "F1+TAB.", info.target_id)
            return True
        if not sou_eu and (self._so_a_mira_em_mim or not info.pela_memoria):
            return False  # a tela não conta; perto de boss, só a mira em mim
        if vida is not None and (self._menor is None or vida < self._menor):
            self._menor, self._desde, self._disparos = vida, agora, 0
            return False
        janela = self._janela_da_mira if sou_eu else self._janela
        if agora - self._desde < janela:
            return False
        # A régua recomeça da vida ATUAL: com o mob que resetou e voltou a
        # apanhar, o mínimo antigo faria disparar de 5 em 5 s à toa.
        self._desde, self._menor = agora, vida
        self._disparos += 1
        registrar = (self._log.warning if self._disparos >= DISPAROS_ATE_O_AVISO
                     else self._log.info)
        registrar("Alvo parado há %.0fs (%s): F1+TAB (%sº seguido).",
                  janela, "a mira sou eu" if sou_eu else
                  f"#{info.target_id} sem perder vida", self._disparos)
        return True
