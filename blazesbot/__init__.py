"""BlazesBot - bot de boss-rush da Bewitcher Cave (Talisman Online)."""

import os

# OpenBLAS do numpy com UMA thread (15/11/2026, medido nesta máquina de 28
# núcleos): o `import numpy` cria uma thread e um buffer de 32 MB por núcleo,
# e o processo ia de 9 MB para 758 MB de memória privada e +23 threads antes de
# fazer qualquer coisa. Com 1 thread: 59 MB e nenhuma thread a mais. O bot não
# faz álgebra linear (só OpenCV e numpy elemento a elemento), então nada perde.
# Tem de valer ANTES do primeiro `import numpy`; `setdefault` deixa quem rodar
# o bot sobrescrever pela variável de ambiente.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

__version__ = "1.0.0"
