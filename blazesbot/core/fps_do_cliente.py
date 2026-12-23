"""60 FPS NO CLIENTE -- o que o "Enable 60fps on Login" do RaaskiBot faz, feito aqui.

=========================================================================
DE ONDE VEIO: engenharia reversa do RaaskiBot.exe, 14/10/2026
=========================================================================

Pedido do usuário: *"quero que voce traga isso para o BlazesBot, coloque
exatamente com o mesmo funcionamento e coloca um checkbox na area de cliente e
diagnostico, caso ativa vai aplicar em todos"*.

No RaaskiBot a rotina é `FUN_00524B04(hProc, fps, log)`, chamada pelo botão
"Apply 60fps to clients" (todos os `client.exe` abertos) e, com a caixa
"Enable 60fps on Login" marcada, ao fim de cada login. A pesquisa completa,
com endereços e a revisão adversarial, está fora do repositório, em
`D:\\Versoes do Bot\\RaaskiBot\\Descobertas\\RaaskiBot_60fps.md` e
`...\\porte_blazesbot\\MAPA_DE_INTEGRACAO.md` (seção 0).

O QUE O CLIENTE FAZ: um objeto do laço de quadro guarda em `+0x3C` quantos
milissegundos esperar entre quadros. O construtor grava `30` (assinatura B:
`mov dword [esi+0x3C], 0x1E`) -- 33 fps de fábrica. O método do laço é a
assinatura A, e o ponteiro para ele na vtable da classe identifica os objetos
vivos no heap.

A RECEITA, NA ORDEM DO RAASKI:

    1. acha A e B na imagem, cada uma ÚNICA (senão: versão diferente, recusa);
    2. `ms = 1000 // 60 = 16` (divisão inteira: ~62,5 fps, como lá);
    3. se o imm32 de B já é 16 -> "já estava", e não varre nada;
    4. acha a vtable (o dword que aponta para A, recuando até o início dela);
    5. varre o heap (MEM_COMMIT + MEM_PRIVATE, página gravável, sem
       PAGE_GUARD, blocos de 16 MB, passo de 4 bytes, bloco lido pela metade
       é pulado) atrás de dwords iguais à vtable; cada objeto com `+0x3C` em
       1..1000 e `+0x15C != 0` recebe 16 em `+0x3C`. Nenhum -> recusa;
    6. POR ÚLTIMO grava 16 no imm32 de B (VirtualProtectEx, escreve,
       restaura, FlushInstructionCache). Último porque o passo 3 lê esse
       imm32: uma execução interrompida antes dele reentra e varre de novo.

O QUE ESTA IMPLEMENTAÇÃO FAZ A MAIS, sem mudar o efeito:
    - olha os RVAs medidos primeiro (o cliente não tem ASLR) e só procura na
      imagem se eles não casarem -- o mesmo desenho do pet bug;
    - relê o imm32 depois de escrever (a regra da casa: conferir o efeito).

VOLTAR NÃO EXISTIA, igual ao Raaski: o patch vive na memória do processo, e
desmarcar a opção só impede os próximos. Desde o HORÁRIO DE 30 FPS (fim do
módulo, 15/11/2026) o valor é parâmetro (`ms`): o "já estava" e a varredura
comparam com o alvo da vez, e o vigia leva os clientes a 33 ms na faixa e de
volta a 16 (ou ao de fábrica) fora dela. Desmarcar o "60 FPS" com o horário
desligado continua sem desfazer nada.

DEPENDÊNCIA CRUZADA: as peças Win32 (`_Win32`: abrir, módulo, ler, proteger,
escrever) vêm de `core/patch_do_cliente.py`, do pet bug. Mexer na assinatura
delas mexe nos dois patches. Aqui só se acrescenta o que o pet bug não usa:
`VirtualQueryEx` e `FlushInstructionCache`.

MEDIDO NO CLIENTE DESTA MÁQUINA (só leitura do arquivo, 14/10/2026):
A em rva 0x728160 (1 ocorrência), B em rva 0x71DE98 com imm32 = 30 (1), o único
ponteiro para A em rva 0xB24990, vtable começando em rva 0xB24974 (A é o slot 7).
O efeito ao vivo (quadros por segundo de fato, e se os tempos do bot aguentam)
AINDA NÃO FOI MEDIDO -- por isso a opção nasce desligada.

=========================================================================
EM SEGUNDO PLANO: `aplicar_fundo` -- além do Raaski, pedido de 14/10/2026
=========================================================================

O laço de quadro (A, rva 0x728160) escolhe a espera de cada quadro assim:

    cmp byte [ebp+0x45], 0     ; janela ativa?
    je  +5                     ; não -> add edi, 0x64  (100 ms fixos)
    add edi, [ebp+0x3C]        ; sim -> o valor do patch acima
    jmp +3
    add edi, 0x64

Os 60 fps acima só valem em primeiro plano; atrás, o jogo espera 100 ms
gravados no código (10 fps). `aplicar_fundo` troca esse imm8 por
`MS_POR_QUADRO`. É independente de `aplicar` (que sai em "já estava" pelo
construtor) e tem caixa própria (`BotConfig.fps_60_fundo`).

MEDIDO ao vivo no BlazesAPP1, 14/10/2026, janela em segundo plano, 20 s cada,
contando quadros pelo contador global do laço (`[0x12BFEA0]`, +1 por quadro):

                         FPS     CPU (1 núcleo)   GPU 3D da máquina   RAM
    0x64 (de fábrica)    10,0       17 %              16,9 %          810 MB
    0x10                 ~50        67 %              19,8 %          810 MB

Por cliente: +50 pontos de UM núcleo (~+1,8 % de um i7-14700KF de 28
lógicos) e ~+3 pontos de GPU (RTX 3060); memória igual. Oito clientes atrás:
~+14 % de CPU da máquina e ~+20-25 pontos de GPU. Não chega a 60 cravado em
segundo plano porque o quadro em si custa ~13 ms de CPU nessa janela; anular
os dois `je` (segundo plano idêntico ao primeiro) deu os mesmos ~52 fps e foi
descartado -- dois bytes no meio do código que a thread de quadro roda sem
parar, para nada.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as w
import re
import struct
import threading
from dataclasses import dataclass
from datetime import datetime
from datetime import time as hora

from .patch_do_cliente import NOME_DO_MODULO, PAGE_EXECUTE_READWRITE, _Win32

# INTERRUPTOR DE TOPO, no idioma do pet bug: isto ESCREVE NO CÓDIGO do jogo.
# False = ninguém escreve, nem marcando a opção na tela.
FPS_ATIVADO = True

QUADROS_POR_SEGUNDO = 60
MS_POR_QUADRO = 1000 // QUADROS_POR_SEGUNDO
MS_POR_QUADRO_DE_FABRICA = 0x1E
# O HORÁRIO DE 30 FPS (usuário, 15/11/2026): dentro da faixa cadastrada, todas as
# janelas a 30 fps (`alvos`); fora dela, o de sempre.
QUADROS_DO_HORARIO = 30
MS_DO_HORARIO = 1000 // QUADROS_DO_HORARIO
# A faixa é cadastrada em HH:MM: conferir de minuto em minuto é a resolução dela.
CADENCIA_DO_VIGIA = 60.0

# A: início do método do laço de quadro (17 bytes, sem curinga).
ASSINATURA_A = bytes.fromhex("83ec24535556 8b742434 57 33ff 3bf7 8be9")
# B: `mov dword [esi+0x3C], imm32; mov [esi+0x41], bl; mov [esi+0x42], bl`.
# O imm32 (bytes 3..6) é curinga: é o valor que o patch troca.
_PADRAO_B = re.compile(re.escape(bytes.fromhex("c7463c")) + b"(?s:....)"
                       + re.escape(bytes.fromhex("885e41885e42")))
TAMANHO_B = 13
DESLOCAMENTO_DO_IMM = 3
OFF_MS_DO_QUADRO = 0x3C
OFF_VIVO = 0x15C

ADDR_FPS_METODO_DE_QUADRO = 0x728160
ADDR_FPS_CONSTRUTOR = 0x71DE98
ADDR_FPS_VTABLE = 0xB24974
ADDR_FPS_SLOT_DO_METODO = 0xB24990

# O ramo de segundo plano do laço de quadro: os 13 bytes fixos + o imm8 (100 ms).
ASSINATURA_FUNDO = bytes.fromhex("807d45007405037d3ceb0383c7")
MS_DE_FUNDO_DE_FABRICA = 0x64
ADDR_FPS_FUNDO = 0x72821B

# Varredura do heap, como no Raaski (assembly 0x525473-0x52572A).
MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
PAGE_GRAVAVEL = 0xCC
PAGE_GUARD = 0x100
BLOCO_DE_LEITURA = 0x1000000
INICIO_DA_VARREDURA = 0x10000
FIM_DA_VARREDURA = 0xFFFF0000      # o cliente usa até 4 GB (LAA)

# Uma varredura de heap por vez: o Salvar da tela e o supervisor de uma conta
# podem pedir o mesmo PID ao mesmo tempo, e cada varredura lê centenas de MB.
_TRAVA = threading.Lock()


class _MBI(ctypes.Structure):
    """MEMORY_BASIC_INFORMATION do CHAMADOR (Python 64 bits), não a de 32."""
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", w.DWORD), ("PartitionId", w.WORD),
        ("RegionSize", ctypes.c_size_t), ("State", w.DWORD),
        ("Protect", w.DWORD), ("Type", w.DWORD),
    ]


class _Win32Fps(_Win32):
    def __init__(self) -> None:
        super().__init__()
        # Instância PRIVADA do kernel32: tipar o `windll.kernel32` compartilhado
        # mudaria o VirtualQueryEx de quem já o usa com outra struct (core/memory).
        self._consulta = ctypes.WinDLL("kernel32").VirtualQueryEx
        self._consulta.restype = ctypes.c_size_t
        self._consulta.argtypes = [w.HANDLE, ctypes.c_void_p,
                                   ctypes.POINTER(_MBI), ctypes.c_size_t]

    def regioes(self, handle: int):
        """(base, tamanho) de cada região que o Raaski aceita."""
        mbi = _MBI()
        endereco = INICIO_DA_VARREDURA
        while endereco < FIM_DA_VARREDURA:
            if not self._consulta(handle, endereco, ctypes.byref(mbi),
                                  ctypes.sizeof(mbi)):
                return
            base = int(mbi.BaseAddress or 0)
            tamanho = int(mbi.RegionSize)
            if tamanho == 0:
                return
            if (mbi.State == MEM_COMMIT and mbi.Type == MEM_PRIVATE
                    and mbi.Protect & PAGE_GRAVAVEL
                    and not mbi.Protect & PAGE_GUARD):
                yield base, tamanho
            endereco = base + tamanho

    def esvaziar_cache(self, handle: int, endereco: int, tamanho: int) -> None:
        self.k32.FlushInstructionCache(w.HANDLE(handle),
                                       ctypes.c_void_p(endereco), tamanho)


@dataclass
class Resultado:
    ja_estava: bool = False
    objetos_vivos: int = 0
    erro: str | None = None
    ms: int = MS_POR_QUADRO

    @property
    def ok(self) -> bool:
        return self.erro is None

    def __str__(self) -> str:
        if self.erro:
            return self.erro
        if self.ja_estava:
            return f"já estava em {self.ms} ms por quadro"
        if not self.objetos_vivos:      # o segundo plano não varre objetos
            return f"{self.ms} ms por quadro aplicado"
        return (f"{self.ms} ms por quadro aplicado "
                f"({self.objetos_vivos} objeto(s) de quadro vivo(s))")


def aplicar(pid: int, log, pecas=None, ms: int | None = None) -> Resultado:
    """Põe o cliente do `pid` a `ms` por quadro (60 fps). NUNCA LEVANTA.

    `ms=None` é `MS_POR_QUADRO` lido NA CHAMADA (a sonda troca o do módulo)."""
    ms = MS_POR_QUADRO if ms is None else ms
    if not FPS_ATIVADO:
        return Resultado(erro="60 fps DESLIGADO (fps_do_cliente.FPS_ATIVADO)")
    j = pecas if pecas is not None else _Win32Fps()
    with _TRAVA:
        handle = j.abrir(pid)
        if not handle:
            return Resultado(erro=f"sem permissão para abrir o PID {pid} "
                                  "(o bot precisa rodar como administrador)")
        try:
            mod = j.modulo(pid)
            if mod is None:
                return Resultado(erro=f"não achei o módulo {NOME_DO_MODULO} "
                                      f"no PID {pid}")
            return _aplicar(j, handle, *mod, log, ms)
        except Exception as exc:
            return Resultado(erro=f"falhou: {exc}")
        finally:
            j.fechar(handle)


def aplicar_fundo(pid: int, log, pecas=None, ms: int | None = None) -> Resultado:
    """`ms` por quadro também com a janela em SEGUNDO PLANO. NUNCA LEVANTA."""
    ms = MS_POR_QUADRO if ms is None else ms
    if not FPS_ATIVADO:
        return Resultado(erro="60 fps DESLIGADO (fps_do_cliente.FPS_ATIVADO)")
    j = pecas if pecas is not None else _Win32Fps()
    # A MESMA TRAVA de `aplicar` (15/11/2026): o vigia, o Salvar e o supervisor
    # podem trocar a proteção da mesma página ao mesmo tempo, e a segunda
    # thread restauraria a página como gravável ou perderia a escrita.
    with _TRAVA:
        handle = j.abrir(pid)
        if not handle:
            return Resultado(erro=f"sem permissão para abrir o PID {pid} "
                                  "(o bot precisa rodar como administrador)")
        try:
            mod = j.modulo(pid)
            if mod is None:
                return Resultado(erro=f"não achei o módulo {NOME_DO_MODULO} "
                                      f"no PID {pid}")
            return _aplicar_fundo(j, handle, *mod, log, ms)
        except Exception as exc:
            return Resultado(erro=f"falhou: {exc}")
        finally:
            j.fechar(handle)


def _aplicar_fundo(j, handle: int, base: int, tamanho: int, log,
                   ms: int) -> Resultado:
    n = len(ASSINATURA_FUNDO)
    endereco = base + ADDR_FPS_FUNDO
    atual = j.ler(handle, endereco, n + 1)
    if not atual or atual[:n] != ASSINATURA_FUNDO:
        img = j.ler(handle, base, tamanho) or b""
        if img.count(ASSINATURA_FUNDO) != 1:
            return Resultado(erro="ramo de segundo plano não encontrado "
                                  "(versão diferente do cliente?) — não vou escrever")
        endereco = base + img.find(ASSINATURA_FUNDO)
        atual = j.ler(handle, endereco, n + 1)
    if atual[n] == ms:
        return Resultado(ja_estava=True, ms=ms)
    imm = endereco + n
    novo = bytes([ms])
    antiga = j.proteger(handle, imm, 1, PAGE_EXECUTE_READWRITE)
    if antiga is None:
        return Resultado(erro=f"VirtualProtectEx recusou 0x{imm:X}")
    try:
        if not j.escrever(handle, imm, novo) or j.ler(handle, imm, 1) != novo:
            return Resultado(erro=f"a escrita do segundo plano em 0x{imm:X} "
                                  "não conferiu")
    finally:
        j.proteger(handle, imm, 1, antiga)
        j.esvaziar_cache(handle, imm, 1)
    log.info("FPS (segundo plano): 0x%X agora espera %d ms (era %d).",
             imm, ms, atual[n])
    return Resultado(ms=ms)


def aplicar_em_todos(pids, log, *, quadro: int | None,
                     fundo: int | None) -> None:
    """O "Apply 60fps to clients" do Raaski: um por um, todos os PIDs dados.

    `core/` não conhece o watchdog: quem chama passa os PIDs. `quadro` e `fundo`
    são os ms por quadro (`alvos`); `None` não mexe.
    """
    for pid in sorted(pids):
        for ms, funcao, rotulo in ((quadro, aplicar, "FPS"),
                                   (fundo, aplicar_fundo, "FPS fundo")):
            if ms is not None:
                r = funcao(pid, log, ms=ms)
                (log.info if r.ok else log.warning)("%s (PID %d): %s",
                                                    rotulo, pid, r)


def _aplicar(j, handle: int, base: int, tamanho: int, log, ms: int) -> Resultado:
    imagem: list[bytes | None] = []

    def ler_imagem() -> bytes | None:
        if not imagem:
            imagem.append(j.ler(handle, base, tamanho))
        return imagem[0]

    end_a = _achar_a(j, handle, base, ler_imagem)
    end_b = _achar_b(j, handle, base, ler_imagem)
    if end_a is None or end_b is None:
        return Resultado(erro="padrão não encontrado (versão diferente do "
                              "cliente?) — não vou escrever")

    imm = j.ler(handle, end_b + DESLOCAMENTO_DO_IMM, 4)
    if imm is None or len(imm) != 4:
        return Resultado(erro=f"não consegui ler o imm32 em 0x{end_b + 3:X}")
    if struct.unpack("<I", imm)[0] == ms:
        return Resultado(ja_estava=True, ms=ms)

    vtable = _achar_vtable(j, handle, base, end_a, ler_imagem)
    if vtable is None:
        return Resultado(erro="vtable não encontrada — não vou escrever")

    anterior = struct.unpack("<I", imm)[0]
    vivos = _patchar_objetos_vivos(j, handle, vtable, ms)
    if vivos == 0:
        return Resultado(erro="nenhum objeto de quadro vivo encontrado "
                              "(o personagem está no mundo?)", ms=ms)

    erro = _patchar_construtor(j, handle, end_b + DESLOCAMENTO_DO_IMM, ms)
    if erro:
        return Resultado(objetos_vivos=vivos, erro=erro, ms=ms)
    log.info("FPS: %d objeto(s) de quadro vivo(s) e o construtor em 0x%X "
             "agora usam %d ms por quadro (eram %d).", vivos, end_b,
             ms, anterior)
    return Resultado(objetos_vivos=vivos, ms=ms)


def _achar_a(j, handle, base, ler_imagem) -> int | None:
    endereco = base + ADDR_FPS_METODO_DE_QUADRO
    if j.ler(handle, endereco, len(ASSINATURA_A)) == ASSINATURA_A:
        return endereco
    img = ler_imagem()
    if img is None or img.count(ASSINATURA_A) != 1:
        return None
    return base + img.find(ASSINATURA_A)


def _achar_b(j, handle, base, ler_imagem) -> int | None:
    endereco = base + ADDR_FPS_CONSTRUTOR
    atual = j.ler(handle, endereco, TAMANHO_B)
    if atual is not None and _PADRAO_B.fullmatch(atual):
        return endereco
    img = ler_imagem()
    achados = [m.start() for m in _PADRAO_B.finditer(img or b"")]
    return base + achados[0] if len(achados) == 1 else None


def _achar_vtable(j, handle, base, end_a, ler_imagem) -> int | None:
    """Início da vtable que tem A. RVA medido primeiro; senão, a busca do Raaski."""
    alvo = struct.pack("<I", end_a)
    if j.ler(handle, base + ADDR_FPS_SLOT_DO_METODO, 4) == alvo:
        return base + ADDR_FPS_VTABLE
    img = ler_imagem()
    if img is None:
        return None
    achados = [i for i in _todas(img, alvo) if i % 4 == 0]
    if len(achados) != 1:
        return None
    codigo = _secao_de(img, end_a - base)
    if codigo is None:
        return None
    i = achados[0]
    while i >= 4:
        anterior = struct.unpack_from("<I", img, i - 4)[0] - base
        if not codigo[0] <= anterior < codigo[1]:
            break
        i -= 4
    return base + i


def _secao_de(img: bytes, rva: int) -> tuple[int, int] | None:
    """(início, fim) em RVA da seção do PE que contém `rva`."""
    pe = struct.unpack_from("<I", img, 0x3C)[0]
    n = struct.unpack_from("<H", img, pe + 6)[0]
    opcional = struct.unpack_from("<H", img, pe + 20)[0]
    tabela = pe + 24 + opcional
    for k in range(n):
        tam, ini = struct.unpack_from("<II", img, tabela + 40 * k + 8)
        if ini <= rva < ini + tam:
            return ini, ini + tam
    return None


def _todas(dados: bytes, agulha: bytes):
    i = dados.find(agulha)
    while i >= 0:
        yield i
        i = dados.find(agulha, i + 1)


def _patchar_objetos_vivos(j, handle: int, vtable: int,
                           ms: int | None = None) -> int:
    agulha = struct.pack("<I", vtable)
    novo = struct.pack("<I", MS_POR_QUADRO if ms is None else ms)
    escritos = 0
    for inicio, tamanho in j.regioes(handle):
        for desl in range(0, tamanho, BLOCO_DE_LEITURA):
            pedido = min(BLOCO_DE_LEITURA, tamanho - desl)
            bloco = j.ler(handle, inicio + desl, pedido)
            if bloco is None or len(bloco) != pedido:
                continue        # leitura pela metade: o Raaski pula o bloco
            for i in _todas(bloco, agulha):
                if i % 4:
                    continue
                obj = inicio + desl + i
                v3c = j.ler(handle, obj + OFF_MS_DO_QUADRO, 4)
                v15c = j.ler(handle, obj + OFF_VIVO, 4)
                if not v3c or not v15c or len(v3c) != 4 or len(v15c) != 4:
                    continue
                if (1 <= struct.unpack("<I", v3c)[0] <= 1000
                        and struct.unpack("<I", v15c)[0] != 0
                        and j.escrever(handle, obj + OFF_MS_DO_QUADRO, novo)):
                    escritos += 1
    return escritos


def _patchar_construtor(j, handle: int, endereco: int, ms: int) -> str | None:
    novo = struct.pack("<I", ms)
    antiga = j.proteger(handle, endereco, 4, PAGE_EXECUTE_READWRITE)
    if antiga is None:
        return f"VirtualProtectEx recusou 0x{endereco:X}"
    try:
        if not j.escrever(handle, endereco, novo):
            return f"a escrita do construtor em 0x{endereco:X} falhou"
        if j.ler(handle, endereco, 4) != novo:
            return f"escrevi o construtor em 0x{endereco:X} e a releitura não confere"
    finally:
        j.proteger(handle, endereco, 4, antiga)
        j.esvaziar_cache(handle, endereco, 4)
    return None


# ===========================================================================
# O HORÁRIO DE 30 FPS (usuário, 15/11/2026)
# ===========================================================================
#
# "Cadastrar hora de início e de fim (ex.: 22:00 às 08:00); nesse intervalo o
# limite de TODAS as janelas é 30 FPS, fora dele volta ao de sempre." O patch é
# reversível porque o "já estava" e a varredura comparam com o alvo da vez.


def _hora(texto: str) -> hora | None:
    try:
        h, m = (int(x) for x in str(texto).strip().split(":"))
        return hora(h, m)
    except (TypeError, ValueError):
        return None


def dentro_do_horario(agora: hora, inicio: str, fim: str) -> bool:
    """`agora` cai na faixa [inicio, fim)? Atravessa a meia-noite (22:00-08:00).

    Hora ilegível ou início igual ao fim = faixa vazia.
    """
    ini, fim_ = _hora(inicio), _hora(fim)
    if ini is None or fim_ is None or ini == fim_:
        return False
    if ini < fim_:
        return ini <= agora < fim_
    return agora >= ini or agora < fim_


def alvos(fps_60: bool, fps_60_fundo: bool, horario: bool, inicio: str,
          fim: str, agora: hora) -> tuple[int | None, int | None]:
    """(ms do quadro, ms do segundo plano) que os clientes devem ter. `None` = não mexe.

    Dentro do horário: 30 fps em primeiro plano; o segundo plano só é mexido se
    o "60 FPS em segundo plano" estiver ligado (de fábrica ele já é 10 fps).
    Fora: o de sempre, que sem o "60 FPS" é o de fábrica -- é isso que desfaz
    os 30 fps quando a faixa acaba ou o horário é desligado dentro dela. Cliente
    já no de fábrica sai em "já estava" sem escrever nada.
    """
    if horario and dentro_do_horario(agora, inicio, fim):
        return MS_DO_HORARIO, (MS_DO_HORARIO if fps_60_fundo else None)
    quadro = MS_POR_QUADRO if fps_60 else MS_POR_QUADRO_DE_FABRICA
    return quadro, (MS_POR_QUADRO if fps_60_fundo else None)


def alvos_da_config(config, agora: hora | None = None) -> tuple[int | None, int | None]:
    """`alvos` com os campos do `BotConfig` (por nome: o `core/` não importa a config).

    Com `FPS_ATIVADO = False` ninguém escreve: o alvo é "não mexe" nos dois."""
    if not FPS_ATIVADO:
        return None, None
    return alvos(bool(config.fps_60), bool(config.fps_60_fundo),
                 bool(getattr(config, "fps_30_horario", False)),
                 getattr(config, "fps_30_inicio", ""), getattr(config, "fps_30_fim", ""),
                 agora or datetime.now().time())


def gravar_horario(config, dados: dict) -> tuple[int | None, int | None]:
    """Os campos do horário vindos da tela (`salvar_config`); devolve os alvos de agora.

    Hora ilegível não entra: fica a que estava (entrada externa, validada aqui).
    """
    config.fps_30_horario = bool(dados.get("fps_30_horario", False))
    for campo in ("fps_30_inicio", "fps_30_fim"):
        texto = str(dados.get(campo, "")).strip()
        if _hora(texto) is not None:
            setattr(config, campo, texto)
    return alvos_da_config(config)


_VIGIA: list[threading.Thread] = []


def iniciar_vigia(config_atual, pids, log) -> None:
    """Liga, uma vez por processo, o vigia que reaplica quando o alvo MUDA.

    `config_atual()` devolve o `BotConfig` de agora (a tela edita ao vivo) e
    `pids()` os `client.exe` abertos. Por PID guarda o último alvo tentado: o
    que já está certo não é varrido de novo. Uma linha de log por troca de
    faixa e uma por cliente (de `aplicar_em_todos`).
    """
    if _VIGIA:
        return
    t = threading.Thread(target=_vigiar, args=(config_atual, pids, log),
                         daemon=True, name="vigia-do-fps")
    _VIGIA.append(t)
    t.start()


def _vigiar(config_atual, pids, log) -> None:
    aplicado: dict[int, tuple[int | None, int | None]] = {}
    faixa_anterior = None
    parar = threading.Event()        # nunca é setado: o vigia vive com o processo
    while True:
        try:
            cfg = config_atual()
            alvo = alvos_da_config(cfg)
            faixa = bool(getattr(cfg, "fps_30_horario", False)) and dentro_do_horario(
                datetime.now().time(), cfg.fps_30_inicio, cfg.fps_30_fim)
            if faixa != faixa_anterior and faixa_anterior is not None:
                log.info("Horário de 30 FPS: %s (%s-%s).",
                         "entrou" if faixa else "saiu",
                         cfg.fps_30_inicio, cfg.fps_30_fim)
            faixa_anterior = faixa
            abertos = set(pids())
            for pid in set(aplicado) - abertos:
                del aplicado[pid]
            pendentes = {p for p in abertos if aplicado.get(p) != alvo}
            if pendentes and alvo != (None, None):
                aplicar_em_todos(pendentes, log, quadro=alvo[0], fundo=alvo[1])
            # UMA tentativa por cliente e por alvo: o que falhou por ainda estar no
            # login recebe o alvo do supervisor ao entrar no mundo
            # (`chegada_ao_mundo.aplicar_o_fps`), e tentar de minuto em minuto só encheria o log.
            aplicado.update(dict.fromkeys(pendentes, alvo))
        except Exception as exc:      # o vigia nunca morre por um cliente
            log.warning("Vigia do FPS: %s", exc)
        parar.wait(CADENCIA_DO_VIGIA)
