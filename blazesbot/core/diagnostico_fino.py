"""O INTERRUPTOR DO DIAGNÓSTICO FINO — 06/09/2026.

Pedido do usuário: *"vamos tentar trackear todo tipo de problema com vários logs
em vários pontos que você considerar que pode ser problemático, pois assim vamos
ter comprovações e conseguir tomar medidas mais precisas (...) mas pode ser log
dev, não precisa mostrar tudo na UI"*.

São linhas que só existem para MEDIR: distância do mob ao personagem e ao ponto,
atraso entre o HP zerar e a flag de combate baixar, id esperado contra id lido no
clique da Fada, onde o personagem morreu e com quantos mobs em cima, quanto
tempo a volta durou e por que ela terminou.

=======================================================================
POR QUE UM INTERRUPTOR, E NÃO SÓ `log.debug`
=======================================================================

Porque estas linhas precisam sair no arquivo de dev **em produção**, junto com o
resto — é lá que a medição acontece, com o bot rodando horas em várias contas.
Baixar tudo para `debug` esconderia justamente o que se quer ver; deixar em
`info` sem interruptor dobra o log de todo mundo para sempre.

Então: `LIGADO = True` enquanto se caça defeito, `False` quando o log voltar a
ser só operação. Nada aqui muda comportamento — só o que é escrito.
"""

from __future__ import annotations

import logging

LIGADO = True

# SÓ NO LOG DE DEV (30/09/2026, S14-05 da auditoria; o usuário delegou: "a mais
# otimizada"). As linhas saem pelo logger `diag.<conta>`, FORA da hierarquia
# `blazes` -- é nela que a tela da web e o cartão de queda escutam. O
# `main.setup_logging` liga `diag` só ao JSON de dev e corta a propagação para
# os logs de texto; em prod, sem JSON de dev, elas não vão a lugar nenhum.
LOGGER_DO_DIAGNOSTICO = "diag"


def _destino(log) -> logging.Logger:
    """`diag.<conta>`, com a conta tirada de `blazes.<conta>` (o JSON de dev
    a lê do segundo pedaço do nome, como sempre)."""
    nome = (log.logger if isinstance(log, logging.LoggerAdapter) else log).name
    conta = nome.split(".", 1)[1] if "." in nome else ""
    return logging.getLogger(
        f"{LOGGER_DO_DIAGNOSTICO}.{conta}" if conta else LOGGER_DO_DIAGNOSTICO)


def anotar(log, formato: str, *args) -> None:
    """Uma linha de medição, se o diagnóstico fino estiver ligado.

    O PREFIXO É PADRONIZADO (`DIAG:`) de propósito: é o que permite separar o
    log de medição do log de operação com um `grep`, sem depender do nível.
    """
    if not LIGADO:
        return
    # `stacklevel=2` (S14-05 da auditoria, 30/09/2026): sem ele, 100% das linhas
    # DIAG apontavam para esta função, e a origem real se perdia. Dublê de teste
    # (lambda sem `**k`) não aceita o argumento.
    if isinstance(log, (logging.Logger, logging.LoggerAdapter)):
        _destino(log).info("DIAG: " + formato, *args, stacklevel=2)
    else:
        log.info("DIAG: " + formato, *args)
