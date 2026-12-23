"""Por que `Memory.alvo_atual()` devolveu vazio com um id de alvo válido.

Diagnóstico de 27/10/2026: na cegueira do boss da BC (conta01, 26-27/10) o id
do alvo girava válido a cada TAB e `alvo_atual` devolvia vazio sem dizer por
quê -- quatro investigações não fecharam a causa porque o log não separava os
ramos CALADOS dele. Esta função refaz os mesmos ramos, na mesma ordem, e diz
qual falhou.

Mora fora do `memory.py` porque ele está no teto da catraca de tamanho
(`tests/test_quality_gates_python.py`, `HERDADOS`). Lê os privados do `Memory`
de propósito: é o espelho de `alvo_atual`, e mexer lá é mexer aqui.
Custo: uma busca de entidade (~ms); quem chama já limita a frequência.
"""
from __future__ import annotations

from . import memory as m


def por_que_o_alvo_nao_sai(memoria, alvo_id: int) -> str:
    """O ramo de `alvo_atual` que devolve vazio para `alvo_id`, em uma frase."""
    try:
        if memoria.estou_mirando_em_mim(alvo_id):
            return "o alvo sou eu (F1)"
        obj = memoria._procurar_entidade(alvo_id)
        if obj is None:
            return (f"entidade não achada (array de {m.LIMITE_DE_ENTIDADES} "
                    f"slots + {len(memoria._regioes_quentes)} região(ões) "
                    f"quente(s), semeou={memoria._semeou})")
        hp = memoria.read_int(obj + m.OFF_HP)
        maximo = memoria.read_int(obj + m.OFF_MAX_HP)
        if hp is None or maximo is None or maximo <= 0 or hp < 0 or hp > maximo:
            return f"struct inconsistente (obj {obj:#x}, hp={hp}, max={maximo})"
        if m.EXIGIR_VIDA_MAXIMA_DE_MOB and maximo != m.VIDA_MAXIMA_DE_MOB:
            return f"vida máxima {maximo} != {m.VIDA_MAXIMA_DE_MOB} (obj {obj:#x})"
        if not memoria._nome_da_entidade(obj):
            return f"struct sem nome (obj {obj:#x}, hp={hp}/{maximo})"
        return "respondeu agora -- a falha foi transitória"
    except Exception as exc:
        return f"a própria leitura falhou: {exc}"
