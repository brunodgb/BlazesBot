"""TAB até a mira ser um NOME, e quem com esse nome a memória lista vivo.

=========================================================================
DEPENDÊNCIA CRUZADA -- promovido de `bot/pcp/combate.py` em 24/10/2026
=========================================================================

Nasceu no PCP (`CombatePCP`: servos e bosses achados pelo TAB). Subiu quando a
BC passou a precisar da MESMA pergunta na opção "ir direto ao boss"
(`bc/combat.CombateBC.fase_do_boss_direto`): chegar com os Gun Witch em volta e
dar TAB até a mira ser o `Blaze Skull Marshal`. Duas cópias seriam duas chances
de só uma ser corrigida.

Mora em `bot/` e não no `core/` porque depende do motor de combate
(`_nomes_do_alvo`, `_trocar_de_alvo`, `reancorar_o_alvo`). Não foi para dentro de
`bot/combate.py` porque ele está no teto da catraca de tamanho
(`tests/test_quality_gates_python.py`, `HERDADOS`).

O que NÃO subiu: o teto de tempo da busca. Cada cave passa o seu -- o PCP o
`mapa_pcp.SEGUNDOS_DE_BUSCA_DO_SERVO`, a BC o `TETO_PARA_MIRAR_NO_BOSS`.
Mexer aqui mexe nos dois.
"""
from __future__ import annotations

import time

from .combate import CombatEngine


class MiraPorNome(CombatEngine):
    """O motor mais a mira por nome. As caves que precisam herdam DAQUI."""

    def _vivos_de(self, nome: str) -> list[dict] | None:
        """As entidades vivas com `nome` que a memória lista. `None` = não sei.

        Lista vazia é a resposta que encerra a varredura de servos e que deixa o
        boss ser presumido derrotado, e por isso o log diz QUAIS nomes a memória
        viu: o nome de algumas entidades lê lixo, e quem a memória não nomeia
        tem de aparecer no log para ser medido.
        """
        try:
            entidades = self.ctx.memory.entidades_vivas()
        except Exception as exc:
            self.ctx.log.debug("Não li as entidades (%s): %s", nome, exc)
            return None
        procurado = nome.lower()
        vivos = [e for e in entidades
                 if procurado in (e.get("nome") or "").lower() and e["hp"] > 0]
        if not vivos:
            nomes = sorted({e.get("nome") or "?" for e in entidades})
            self.ctx.log.info("Nenhum %s vivo na memória; vi: %s",
                              nome, nomes[:12])
        return vivos

    def _mira_confirmada_pela_tela(self, nome: str) -> bool:
        """Memória sem nome na mira: a TELA confirma que é `nome`? Aqui, não sei.

        GANCHO (27/10/2026): a BC sobrescreve com o retrato do boss
        (`bc/combat.CombateBC`); o PCP não tem retrato e fica com este `False`
        -- o comportamento de antes.
        """
        return False

    def _mirar_em(self, nome: str, segundos: float) -> bool:
        """F1+TAB e mais TAB até a mira ser `nome`, em até `segundos`."""
        procurado = nome.lower()
        limite = time.time() + segundos
        self.reancorar_o_alvo(f"buscar {nome}")
        while True:
            nomes = self._nomes_do_alvo()
            if any(procurado in n.lower() for n in nomes if n):
                return True
            if not nomes and self._mira_confirmada_pela_tela(nome):
                return True
            if time.time() >= limite:
                return False
            self.ctx.raise_if_stopped()
            self._trocar_de_alvo()
