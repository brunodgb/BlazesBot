"""
Detecção da tela de login em CAMADAS, do sinal mais confiável ao menos.

Lição aprendida na prática: depender só de reconhecimento de imagem foi um
erro. O `PrintWindow` do Windows retorna SUCESSO mesmo produzindo quadro
totalmente preto em clientes DirectX que não estão em primeiro plano. Com a
imagem em branco, todo template falha e o bot conclui "tela desconhecida" para
sempre -- sem nunca agir.

Agora há três camadas independentes:

  1. MEMÓRIA  -- nome do personagem e posição legíveis = está no mundo.
                 Não depende de imagem nenhuma.
  2. TÍTULO   -- o cliente escreve o servidor no título ao conectar:
                   'Talisman Online | ver.XXXX'                    (antes)
                   'Talisman Online | Light in the Darkness | ...'  (depois)
                 Separa a fase de login/servidor da fase de fila/personagem.
  3. IMAGEM   -- templates, só quando a captura realmente funciona.

Quando a camada 3 não está disponível, o login continua funcionando às cegas
guiado pelas camadas 1 e 2 -- que é como os bots de referência sempre
funcionaram.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import win32gui

from ..core.memory import Memory
from ..core.vision import (
    TemplateLibrary,
    capture_window,
    find_template,
    melhor_casamento,
)
from .login_lista import (
    DO_NOME_ATE_O_STATUS,
    FOLGA_DO_VENCEDOR,
    FOLGA_EM_Y_DA_BUSCA,
    LARGURA_DA_BUSCA_DO_STATUS,
    LIMIAR_DO_NOME_DO_SERVIDOR,
    LIMIAR_DO_OFFLINE,
    MEIA_LARGURA_DO_NOME,
    NOTA_MINIMA_DO_VENCEDOR,
    TEMPLATE_SERVIDOR_OFFLINE,
)

THRESHOLD = 0.80

# Templates cuja AUSÊNCIA não impede nada: existe um caminho alternativo para
# cada um, e o alternativo é que garante o funcionamento.
#
# `state_acquiring_ip.png` -- o aviso "Acquiring server IP address.", que aparece
# quando os servidores estão fora do ar. Sem o template, ele é fechado pela flag
# de modal persistente (ver `login._modal_travando_antes_do_servidor`). Com o
# template, o reconhecimento é imediato em vez de esperar a persistência.
OPTIONAL_TEMPLATES = frozenset({"state_acquiring_ip.png",
                                "state_aviso_generico.png",
                                "state_connection_succeed.png",
                                "state_connection_succeed_sem_suavizar.png"})

# Elementos que só existem DENTRO do jogo. Recortados de prints reais em
# 1024x768; margem de separação medida em ~0.77 contra as telas de login.
IN_WORLD_TEMPLATES = ("state_in_world_bar.png", "state_in_world_chat.png")


class LoginScreen(str, Enum):
    """Telas possíveis entre abrir o cliente e estar no mundo."""

    IN_WORLD = "no mundo"
    CHAR_SELECT = "seleção de personagem"
    QUEUE = "fila de login"
    CONN_INTERRUPTED = "conexão interrompida"
    LOGIN_ERROR = "erro de usuário ou senha"
    LOGIN_BUSY = "servidor de login ocupado"
    CONN_FAILED = "falha de conexão"
    CONNECTING = "conectando ao servidor (espera legítima)"
    SERVER_IP = "servidores fora do ar (Acquiring server IP address)"
    AVISO = "aviso não reconhecido (caixa de mensagem)"
    TEAM_INVITE = "convite de time"
    SERVER_LIST = "lista de servidores"
    LOGIN_SCREEN = "tela de login"
    CONNECTED = "conectado ao servidor (fila ou personagem)"
    PRE_SERVER = "antes do servidor (login ou lista)"
    NO_CAPTURE = "sem captura de imagem"
    UNKNOWN = "desconhecida"


class Phase(str, Enum):
    """Em que ponto do roteiro de login estamos.

    Serve de memória de curto prazo para quando a imagem não está disponível:
    o bot sabe o que acabou de fazer e portanto o que esperar em seguida.

    ENTERING cobre fila E seleção de personagem de propósito. Sem imagem é
    impossível distinguir as duas, e a ação correta é a mesma nos dois casos:
    tentar entrar periodicamente. Se ainda estiver na fila, a tentativa é
    inofensiva; quando a fila acabar, ela funciona.
    """

    CREDENTIALS = "credenciais"
    SERVER = "servidor"
    ENTERING = "aguardando entrar (fila ou personagem)"


@dataclass
class Detection:
    screen: LoginScreen
    point: tuple[int, int] | None = None
    server_in_title: str | None = None
    capture_ok: bool = False
    title: str = ""
    # Quadro usado nesta detecção. Guardado de propósito: capturar duas vezes
    # para a mesma decisão é caro e, pior, a segunda captura pode falhar
    # sozinha -- foi exatamente isso que travou o bot na seleção de personagem.
    frame: object = None

    @property
    def connected(self) -> bool:
        """O servidor está no TÍTULO da janela.

        CUIDADO: isto NÃO quer dizer que a conta passou das telas iniciais --
        o cliente põe o nome no título quando a LINHA É ESCOLHIDA, e ele fica
        lá. Para a pergunta que quase todo mundo quer fazer, use
        `passou_das_telas_iniciais`.
        """
        return self.server_in_title is not None

    @property
    def passou_das_telas_iniciais(self) -> bool:
        """A conta saiu do login e da lista de servidores?

        =================================================================
        POR QUE `connected` SOZINHO NÃO SERVE -- medido em 23/09/2026
        =================================================================

        O título dizia "Talisman Online | Light in the Darkness | ver.XXXX"
        **com a lista de servidores aberta na tela**. Duas contas ficaram presas
        nisso: `_advance_phase` via `det.connected`, concluía "já passou" e
        pulava para `ENTERING` -- então `_do_server` NUNCA rodava. O laço via a
        lista, devolvia a fase para `SERVER`, e a fase pulava de novo: **4 voltas
        por segundo, 2014 mudanças de fase numa conta só**, sem nunca selecionar
        nada nem perceber que o servidor estava OFFLINE.

        A tela é a testemunha que falta: título com servidor + lista na frente
        significa que a conta ESCOLHEU um servidor um dia, não que ela entrou.
        """
        return self.connected and self.screen not in (
            LoginScreen.LOGIN_SCREEN,
            LoginScreen.SERVER_LIST,
            LoginScreen.PRE_SERVER,
        )


# ORDEM DE TESTE -- e a ordem importa muito.
#
# Os AVISOS vêm primeiro, antes de identificar a tela de fundo. Motivo: o aviso
# "Connection interrupted." aparece SOBRE a tela de personagens e SOBRE a lista
# de servidores. Com a ordem invertida, o template de "Create Char" casava, o bot
# concluía "seleção de personagem" e o aviso nunca era fechado -- ficava clicando
# em Enter Game atrás de uma caixa modal que bloqueava tudo.
#
# NOTA: o `cancel.bmp` que vem dos bots do T-R0XX NÃO é usado. Ele casa com o
# botão "Cancel" da LISTA DE SERVIDORES também, não só o da fila -- e por isso a
# detecção de fila original dá falso positivo na tela de servidores.

_SIGNATURES: list[tuple[LoginScreen, tuple[str, ...]]] = [
    # --- avisos modais, sempre primeiro ---
    #
    # A ORDEM DENTRO DESTE BLOCO É DO MAIS ESPECÍFICO PARA O MAIS GENÉRICO, e
    # isso não é estilo: é correção de um defeito MEDIDO em 18/08/2026.
    #
    # `state_conn_prefix` casa com a palavra "Connection", que é comum a
    # "Connection interrupted" E a "Connection failed". Com ele em primeiro,
    # a tela de FALHA DE CONEXÃO era reconhecida como CONEXÃO INTERROMPIDA:
    #
    #     login-conn-failed.png:  state_conn_prefix = 0.835  (casava, 1o)
    #                             state_conn_failed = 0.994  (certo, mas 4o)
    #
    # O estrago não é só o rótulo errado. `_handle_conn_interrupted` clica no
    # deslocamento do botão **Ok**, e essa caixa tem **Cancel**, em outro lugar
    # -- o clique cai no vazio e o login fica parado para sempre. Era o sintoma
    # relatado como "não reconhece o erro".
    #
    # A tela "Connecting to the server" marca 0.787 no mesmo template genérico,
    # a 0.013 do limiar: estava a um fio de cair na mesma armadilha.
    (LoginScreen.CONN_FAILED, ("state_conn_failed.png",)),
    (LoginScreen.CONNECTING, ("state_connecting.png",)),
    (LoginScreen.LOGIN_ERROR, ("state_login_error.png",)),
    (LoginScreen.LOGIN_BUSY, ("state_login_busy.png",)),
    # O GENÉRICO POR ÚLTIMO entre os modais. `state_conn_prefix` casa nas duas
    # variantes de "Connection interrupted." -- é para isso que ele existe --
    # mas por casar só no prefixo ele PRECISA ser o último a opinar.
    (LoginScreen.CONN_INTERRUPTED, ("state_conn_prefix.png", "state_conn_interrupted.png")),
    (LoginScreen.SERVER_IP, ("state_acquiring_ip.png",)),
    # --- telas de fundo ---
    (LoginScreen.CHAR_SELECT, ("state_char_select.png", "btn_enter_game.png")),
    (LoginScreen.QUEUE, ("state_queue.png", "state_queue_busy.png")),
    # A REDE GENÉRICA (13/10/2026): a MOLDURA da caixa de mensagem, não o
    # texto -- a faixa preta do título com os ornamentos, igual em todo aviso.
    # Depois de todo aviso conhecido e da FILA (o único botão dela é Cancel, e
    # apertá-lo joga fora horas de fila); antes da lista e da tela de login,
    # porque o aviso aparece POR CIMA delas. Medido nos prints reais:
    #   Connection interrupted 1.000 | Login server is disconnected 0.978
    #   Connecting... 0.999 | Server List 0.639 | formulário de login 0.624
    # Sem isto, "Login server is disconnected" era lido como TELA DE LOGIN
    # (0.992): o bot digitava por trás da caixa sem fim.
    (LoginScreen.AVISO, ("state_aviso_generico.png",)),
    (LoginScreen.SERVER_LIST, ("state_server_list.png",)),
    (LoginScreen.LOGIN_SCREEN, ("state_login_screen.png",)),
]

# ===========================================================================
# DETECÇÃO BARATA NO PC FRACO (13/10/2026)
# ===========================================================================
#
# No PC de um amigo cada busca de template na tela custou ~220-250 ms
# (`latencia.jsonl`: `lista_na_tela` 221 ms, `find_button` 256 ms) e o `detect`
# completo 2,8 s de mediana, 5,5 s de pico -- contra ~13 ms e 0,19 s neste PC.
# A lista de servidores era a 13ª busca: a escolha do servidor media 4-8 s só de
# reconhecimento. Duas podas, as duas sem mudar o RESULTADO do `detect`:
#
# 1. ANTES DO SERVIDOR (título do jogo lido, SEM servidor): HUD do mundo,
#    seleção de personagem e fila não são procurados. Medido em ~21 mil leituras
#    de tela (07-13/10/2026): essas três SEMPRE vieram com o servidor no título;
#    login e lista, nunca. Título vazio ou estranho = caminho completo.
# 2. PORTEIRO: UMA busca da moldura da caixa (`state_aviso_generico`) decide se
#    as caixas MEDIDAS com essa moldura precisam ser procuradas. Erro de senha e
#    servidor ocupado ficam FORA (moldura não medida: o recorte salvo começava
#    no texto) e são procurados sempre. Sem o template, não há porteiro.
#    A cada `AUDITORIA_DO_PORTEIRO` respostas "sem caixa" o `detect` faz o
#    caminho completo; se uma caixa medida aparecer ali, o porteiro errou e é
#    desligado neste detector (com ERRO no log).
SO_DEPOIS_DO_SERVIDOR = frozenset({LoginScreen.CHAR_SELECT, LoginScreen.QUEUE})
CAIXAS_COM_A_MOLDURA = frozenset({
    LoginScreen.CONN_FAILED, LoginScreen.CONNECTING,
    LoginScreen.CONN_INTERRUPTED, LoginScreen.SERVER_IP, LoginScreen.AVISO,
})
TEMPLATE_DA_MOLDURA = "state_aviso_generico.png"
AUDITORIA_DO_PORTEIRO = 10


class LoginStateDetector:
    def __init__(
        self,
        hwnd: int,
        memory: Memory,
        templates: TemplateLibrary | None = None,
    ) -> None:
        self.hwnd = hwnd
        self.memory = memory
        self.templates = templates or TemplateLibrary(Path("data") / "templates")
        self.capture_failures = 0
        self.capture_successes = 0
        self.porteiro_confiavel = True
        self._respostas_sem_caixa = 0

    # -- camada 2: título --------------------------------------------------

    def window_title(self) -> str:
        """Título da janela, limpo.

        O cliente às vezes devolve o título com quebra de linha no fim, o que
        atrapalha a extração do nome do servidor.
        """
        try:
            return (win32gui.GetWindowText(self.hwnd) or "").strip()
        except Exception:
            return ""

    def server_in_title(self) -> str | None:
        """Extrai o servidor do título, se o cliente já conectou.

        'Talisman Online | ver.XXXX'                   -> None
        'Talisman Online | Light in the Darkness | ...' -> 'Light in the Darkness'
        """
        title = self.window_title()
        if "|" not in title:
            return None
        parts = [p.strip() for p in title.replace("\n", " ").split("|")]
        if len(parts) >= 3 and parts[1] and not parts[1].lower().startswith("ver."):
            return parts[1]
        return None

    # -- camada 1: memória -------------------------------------------------

    def memory_says_in_world(self) -> bool:
        """No mundo segundo a memória.

        Usa QUALQUER um dos três sinais em vez de exigir todos. Exigir nome E
        posição juntos era frágil: se só uma das leituras falhasse, o bot
        concluía que não havia entrado e continuava clicando em "Enter Game" --
        já dentro do jogo, o que faz o personagem sair andando pelo mapa.
        """
        if self.memory.char_name():
            return True
        if self.memory.position() is not None:
            return True
        hp = self.memory.hp()
        return hp is not None and hp > 0

    def image_says_in_world(self, frame=None) -> bool:
        """No mundo segundo a imagem, pelo HUD.

        Barra de ação e abas de chat só existem dentro do jogo. Serve de rede
        de segurança quando a leitura de memória falha.
        """
        if frame is None:
            frame = capture_window(self.hwnd)
        if frame is None:
            return False
        for name in IN_WORLD_TEMPLATES:
            template = self.templates.load(name)
            if template is None:
                continue
            if find_template(frame, template, threshold=THRESHOLD) is not None:
                return True
        return False

    def in_world(self) -> bool:
        """Verdadeiro se qualquer camada confirmar que o personagem entrou."""
        if self.memory_says_in_world():
            return True
        return self.image_says_in_world()

    # -- detecção ----------------------------------------------------------

    def detect(self, frame=None) -> Detection:
        """Detecção em três camadas: memória → título → imagem.

        `frame` permite reaproveitar uma captura já feita, evitando
        `capture_window` redundante (ex.: em `_do_server`, onde o quadro do
        `det` inicial já está em mãos). Quando `None`, captura nova.
        """
        title = self.window_title()
        server = self.server_in_title()

        # Camada 1 -- memória, sem depender de imagem nenhuma.
        if self.memory_says_in_world():
            return Detection(LoginScreen.IN_WORLD, None, server, True, title)

        # Camada 3 -- imagem, se houver.
        if frame is None:
            frame = capture_window(self.hwnd)
            if frame is None:
                self.capture_failures += 1
                # Camada 2 -- sem imagem, o título ainda diz muito.
                screen = LoginScreen.CONNECTED if server else LoginScreen.PRE_SERVER
                return Detection(screen, None, server, False, title)
        self.capture_successes += 1

        # Camada 3a -- HUD do jogo. Testado antes das telas de login porque é
        # a confirmação mais importante: enquanto o bot não sabe que entrou,
        # ele continua clicando e faz o personagem andar. Antes do servidor
        # (ver "DETECÇÃO BARATA") ele não pode estar no mundo.
        pre_servidor = server is None and "talisman" in title.lower()
        if not pre_servidor and self.image_says_in_world(frame):
            return Detection(LoginScreen.IN_WORLD, None, server, True, title, frame)

        moldura, pular_caixas, auditando = self._porteiro(frame)
        for state, names in _SIGNATURES:
            if pre_servidor and state in SO_DEPOIS_DO_SERVIDOR:
                continue
            if pular_caixas and state in CAIXAS_COM_A_MOLDURA:
                continue
            if state is LoginScreen.AVISO and moldura is not False:
                # O porteiro JÁ procurou este template neste quadro.
                if moldura is not None:
                    return Detection(state, moldura, server, True, title, frame)
                continue
            # Cada modelo com as variantes de fonte (`vision.VARIANTES_DE_FONTE`).
            for template in (t for name in names for t in self.templates.variantes(name)):
                point = find_template(frame, template, threshold=THRESHOLD)
                if point is not None:
                    if auditando and state in CAIXAS_COM_A_MOLDURA:
                        self.porteiro_confiavel = False
                        logging.getLogger("blazes").error(
                            "PORTEIRO DO LOGIN ERROU: '%s' na tela sem a moldura "
                            "da caixa. Desligado neste cliente (detect completo).",
                            state.value)
                    return Detection(state, point, server, True, title, frame)

        # Captura funcionou mas nenhuma assinatura casou: tela de transição.
        screen = LoginScreen.CONNECTED if server else LoginScreen.UNKNOWN
        return Detection(screen, None, server, True, title, frame)

    def _porteiro(self, frame):
        """Há moldura de caixa no quadro? `(ponto | None | False, pular, auditando)`.

        `False` no ponto = porteiro fora (sem template ou desligado): o `detect`
        procura todas as caixas como antes. Ver "DETECÇÃO BARATA"."""
        modelo = self.templates.load(TEMPLATE_DA_MOLDURA)
        if modelo is None or not self.porteiro_confiavel:
            return False, False, False
        ponto = find_template(frame, modelo, threshold=THRESHOLD)
        if ponto is not None:
            return ponto, False, False
        self._respostas_sem_caixa += 1
        auditando = self._respostas_sem_caixa % AUDITORIA_DO_PORTEIRO == 0
        return None, not auditando, auditando

    def quadro(self):
        """Uma captura NOVA da janela, ou `None`."""
        return capture_window(self.hwnd)

    def conexao_aceita(self, frame, moldura) -> bool:
        """A caixa da `moldura` diz "Connection succeed."? Só a área do texto
        dela (o "succeed." fica a ~(-32, +36) do centro da faixa do título)."""
        if frame is None or moldura is None:
            return False
        x, y = moldura
        regiao = (max(0, x - 140), y + 10, 280, 60)
        return any(
            find_template(frame, modelo, threshold=THRESHOLD, region=regiao)
            is not None
            for modelo in self.templates.variantes(TEMPLATE_DA_CONEXAO_ACEITA))

    def lista_na_tela(self, frame) -> bool:
        """A janela "Server List" está no quadro? UM template, não o `detect`
        inteiro: é a pergunta repetida a cada 50 ms depois do Ok, e o `detect`
        completo custa ~13 buscas na tela cheia -- caro em PC fraco."""
        modelo = self.templates.load("state_server_list.png")
        return (modelo is not None
                and find_template(frame, modelo, threshold=THRESHOLD) is not None)

    @staticmethod
    def guardar_aviso(frame, ponto, arquivo: Path) -> bool:
        """Grava o recorte de um aviso NÃO reconhecido, para virar template
        próprio depois. Só guarda: falhar aqui nunca atrapalha o login."""
        try:
            import cv2
            x, y = ponto
            # 70 px acima: o ponto do erro de senha é o TEXTO, e a faixa do
            # título da caixa fica ~40 px acima dele -- é ela que falta medir
            # para o porteiro cobrir essa caixa ("DETECÇÃO BARATA").
            recorte = frame[max(0, y - 70):y + 200, max(0, x - 140):x + 140]
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            return bool(cv2.imwrite(str(arquivo), recorte))
        except Exception:
            return False

    def find_button(
        self,
        template_name: str,
        frame=None,
    ) -> tuple[int, int] | None:
        """Localiza um botão. Reaproveita `frame` se ele for passado."""
        template = self.templates.load(template_name)
        if template is None:
            return None
        if frame is None:
            frame = capture_window(self.hwnd)
        if frame is None:
            return None
        return find_template(frame, template, threshold=THRESHOLD)

    def _modelo_do_servidor(self, nome: str):
        """O template do NOME daquele servidor, ou `None` se não existir.

        O arquivo é `servidor_<slug>.png`, e o slug sai do próprio nome. Cada
        servidor precisa do seu recorte -- quem não tem simplesmente não é
        reconhecido, e o login cai no índice estático de sempre.
        """
        slug = re.sub(r"[^a-z0-9]+", "_", nome.lower()).strip("_")
        return self.templates.load(f"servidor_{slug}.png")

    def sabe_reconhecer(self, nome: str) -> bool:
        """Existe recorte para reconhecer este servidor na lista?"""
        return self._modelo_do_servidor(nome) is not None

    def linha_do_servidor(self, frame, nome: str, primeira, linhas: int,
                          altura: int = 20, rivais: tuple[str, ...] = ()) -> int | None:
        """Em QUE LINHA da lista aquele servidor está. `None` = não está.

        É o que tira o login da dependência de índice fixo: a lista do jogo
        muda (manutenção tira um servidor e os de baixo sobem), e contar linhas
        a partir de uma lista estática põe a conta em OUTRO servidor.

        `None` também quando não dá para olhar -- sem quadro ou sem recorte
        daquele nome. Quem chama distingue os dois casos por `sabe_reconhecer`:
        "não está na lista" manda cancelar, "não sei reconhecer" não.

        `rivais`: os outros nomes da lista. Sem ninguém acima do limiar, a
        linha vale se o nome pedido VENCE os rivais nela (ver
        `NOTA_MINIMA_DO_VENCEDOR` -- fonte sem suavização).
        """
        modelo = self._modelo_do_servidor(nome)
        if frame is None or modelo is None:
            return None
        x0 = max(0, primeira[0] - MEIA_LARGURA_DO_NOME)
        # A ALTURA DA BUSCA SAI DO RECORTE, não da linha -- ver
        # `FOLGA_EM_Y_DA_BUSCA`.
        alto = modelo.shape[0] + 2 * FOLGA_EM_Y_DA_BUSCA
        recortes = []
        for indice in range(linhas):
            y = primeira[1] + indice * altura
            topo = max(0, y - alto // 2)
            recortes.append(frame[topo:topo + alto,
                                  x0:x0 + MEIA_LARGURA_DO_NOME * 2])
            if find_template(frame, modelo,
                             threshold=LIMIAR_DO_NOME_DO_SERVIDOR,
                             region=(x0, topo, MEIA_LARGURA_DO_NOME * 2,
                                     alto)) is not None:
                return indice
        outros = [m for m in (self._modelo_do_servidor(r) for r in rivais
                              if r != nome) if m is not None]
        if not outros:
            return None
        for indice, recorte in enumerate(recortes):
            nota = melhor_casamento(recorte, modelo) or 0.0
            rival = max((melhor_casamento(recorte, m) or 0.0) for m in outros)
            if nota >= NOTA_MINIMA_DO_VENCEDOR and nota - rival >= FOLGA_DO_VENCEDOR:
                logging.getLogger("blazes").info(
                    "Servidor '%s' reconhecido na linha %d por vencer os outros "
                    "nomes (nota %.3f, folga %.3f) -- fonte sem suavização?",
                    nome, indice, nota, nota - rival)
                return indice
        return None

    def servidor_offline(self, frame, primeira, indice: int,
                         altura: int = 20) -> bool:
        """A coluna "Server Status" daquela LINHA diz **Offline**?

        Pela linha escolhida, e não pela tela: quase sempre há algum servidor
        offline na lista, e olhar a tela inteira derrubaria a conta pelo status
        alheio.

        `False` quando não dá para olhar (sem quadro, sem template) -- não saber
        não é motivo para cancelar um login.

        Mora AQUI, e não no `LoginSequence`, porque é leitura de TELA DE LOGIN:
        é o mesmo papel do `find_button` e das assinaturas deste módulo. O
        `LoginSequence` decide o que fazer com a resposta; ele não lê pixel.
        """
        if frame is None:
            return False
        modelo = self.templates.load(TEMPLATE_SERVIDOR_OFFLINE)
        if modelo is None:
            return False
        y = primeira[1] + indice * altura
        # Mesma folga do nome, e pelo mesmo motivo: a região sai da altura do
        # RECORTE. O do status é mais baixo (12 px), então já tinha alguma folga
        # -- mas depender disso é depender de sorte.
        alto = modelo.shape[0] + 2 * FOLGA_EM_Y_DA_BUSCA
        regiao = (
            primeira[0] + DO_NOME_ATE_O_STATUS - LARGURA_DA_BUSCA_DO_STATUS // 2,
            max(0, y - alto // 2),
            LARGURA_DA_BUSCA_DO_STATUS,
            alto,
        )
        return find_template(frame, modelo, threshold=LIMIAR_DO_OFFLINE,
                             region=regiao) is not None

    def capture_working(self) -> bool:
        """Se a captura já funcionou alguma vez nesta sessão."""
        return self.capture_successes > 0

    def missing_templates(self) -> list[str]:
        """Templates que faltam e cuja falta ATRAPALHA.

        Os opcionais ficam de fora: avisar sobre eles em todo login viraria ruído
        permanente, e ruído permanente é o que faz um aviso deixar de ser lido.
        Quem quiser saber deles chama `optional_missing()`.
        """
        expected = {name for _, names in _SIGNATURES for name in names}
        expected.add("btn_enter_game.png")
        expected.update(IN_WORLD_TEMPLATES)
        expected -= OPTIONAL_TEMPLATES
        return sorted(n for n in expected if self.templates.load(n) is None)

    def optional_missing(self) -> list[str]:
        """Templates opcionais ausentes -- há um caminho alternativo para cada."""
        return sorted(n for n in OPTIONAL_TEMPLATES
                      if self.templates.load(n) is None)

# ===========================================================================
# AS CONSTANTES DO `LoginSequence` (vieram de `login.py` em 27/09/2026)
# ===========================================================================
#
# Moram aqui, com as outras constantes do login, e o `login.py` as importa: o
# arquivo dele estava sem folga nenhuma na catraca de tamanho, e três
# consertos da auditoria precisavam de linha lá. Nenhum valor mudou.

# Recusas de usuário/senha antes de desistir da conta.
#
# Só conta o que o SERVIDOR recusou: `credential_errors` sobe dentro de
# `_handle_login_error`, que só roda quando o detector casa `state_login_error.png`
# -- a tela específica do erro. Demora, fila e tela travada não somam aqui, e
# cada uma delas tem seu próprio caminho.
#
# Cinco, e não mais: o `BadCredentials` encerra a conta na primeira vez que ele
# estoura. Contar por ciclo de relogin multiplicaria isso por cada tentativa e o
# servidor veria dezenas de senhas erradas da mesma conta.
#
# O CONTADOR ZERA EM DOIS PONTOS, e o segundo é o que importa:
#
#   1. no `__init__` -- cada `LoginSequence` nasce com zero;
#   2. quando o detector VÊ A LISTA DE SERVIDORES -- porque o servidor só a
#      mostra depois de aceitar usuário e senha, e isso é prova de credencial
#      correta. Ver o comentário longo no `SERVER_LIST` do laço principal.
#
# O ponto 2 nasceu de uma medição em 01/09/2026: numa sequência de 796 s com o
# jogo no bug de "Conexão interrompida", a conta autenticou 85 vezes e recebeu 5
# erros de credencial ESPORÁDICOS pelo caminho -- e foi desativada com a senha
# certa. Sem o reset, "cinco recusas" virava "cinco erros somados ao longo de
# horas", que é coisa diferente.
MAX_CREDENTIAL_ERRORS = 5

# Voltas na lista antes de sair pelo Cancel -- a REDE, para o que a leitura do
# status não pega (servidor reiniciando, Ok engolido, captura cega). Três, e não
# uma: clique engolido é comum nesta UI, e a seleção da linha já tenta três
# vezes pelo mesmo motivo. Conta VOLTAS À MESMA TELA, não cliques.

# NÃO EXISTE LIMITE DE TEMPO NA FILA.
#
# Fila de servidor cheio passa de três horas em dia ruim. Qualquer número que
# eu escolhesse aqui seria arbitrário e viraria bug: o bot desistiria no meio,
# reiniciaria o login e voltaria para o fim da fila -- o pior resultado
# possível. Então, enquanto o cliente está conectado ao servidor, o bot espera
# INDEFINIDAMENTE e sai dessa espera apenas por um SINAL concreto:
#
#   * entrou no mundo                     -> pronto
#   * processo ou janela do cliente morreu -> relogin
#   * aviso de erro detectado na tela      -> trata o aviso
#   * servidor desapareceu do título       -> caiu para a tela de login
#   * parada pedida pelo usuário           -> encerra
#
# Limite de tempo só existe nas telas iniciais (login e lista de servidores),
# que respondem em segundos -- ali, demora É sintoma de problema.
PRE_SERVER_TIMEOUT = 600.0    # 10 min nas telas de login/servidor

# Cadência de tentativa de entrar enquanto conectado.
ENTER_RETRY_SECONDS = 10.0
# Quantas tentativas de "Enter Game" fazer sem conseguir confirmar a entrada.
#
# Existe um limite porque, se o personagem JÁ entrou e o bot não percebeu, cada
# clique cai no chão do mundo e faz o personagem andar. Melhor parar de clicar e
# avisar alto do que passar horas arrastando o personagem pelo mapa.
MAX_BLIND_ENTER_ATTEMPTS = 4
# Depois de esgotar as tentativas às cegas, o bot NÃO desiste -- ele espaça.
#
# Três minutos é o equilíbrio: se o personagem já está no mundo, um clique a cada
# três minutos o move alguns passos, o que é recuperável. Se ele está preso na
# tela de seleção (o caso real relatado), três minutos é o pior atraso possível em
# vez de "para sempre".
ESPERA_CEGA_SEGUNDOS = 90.0
# Divergência a partir da qual a âncora é considerada suspeita. É folgada de
# propósito: pequenas diferenças entre o valor encontrado e o calculado são
# normais e o encontrado é o mais confiável. Só um desvio grande indica template
# casando no lugar errado.
MAX_ANCHOR_DEVIATION = 60
# Persistência do flag de modal para concluir que há um aviso na tela.
MODAL_CONFIRM_SECONDS = 7.5
# O mesmo, mas ANTES de conectar ao servidor. Bem menor: as telas de login e de
# servidor respondem em segundos, e ali não existe caixa de confirmação legítima
# que o bot queira manter aberta -- então modal que fica é modal que trava.
MODAL_PRE_SERVER_SECONDS = 3.5
# Espera depois de fechar "Acquiring server IP address." (servidores fora do ar).
# Dobra a cada ocorrência até o teto: servidor caído não volta em dois segundos, e
# martelar o login encheria o log de linhas iguais -- justamente o que esconderia
# o momento em que ele voltou.
ESPERA_SERVIDOR_FORA = 1.0
ESPERA_SERVIDOR_FORA_MAX = 2.0
# Cadência do aviso de "continuo esperando", só para o log não ficar mudo.
WAIT_HEARTBEAT_SECONDS = 150.0
# Tempo máximo parado na tela de usuário e senha antes de reabrir o cliente.
#
# Essa tela responde em segundos. Se o bot está ali há minutos sem avançar, o
# cliente provavelmente travou num estado do qual não sai por clique -- reabrir
# é mais rápido e mais confiável que insistir.
LOGIN_SCREEN_MAX_SECONDS = 300.0

# Quanto esperar nas fases iniciais antes de repetir a ação.
PHASE_TIMEOUT = {
    Phase.CREDENTIALS: 6.0,   # reduzido de 12.5 para 6.0
    Phase.SERVER: 7.5,        # reduzido de 15.0 para 7.5
    Phase.ENTERING: None,     # sem limite: ver comentário acima
}

# Deslocamento do botão "Ok" em relação ao ponto onde o texto do aviso casa.
# Medidos em prints reais do cliente em 1024x768.
OK_OFFSET_LOGIN_ERROR = (21, 133)
OK_OFFSET_CONN_INTERRUPTED = (54, 132)

# "Connecting to the server, please wait a moment." -- espera LEGÍTIMA, com
# prazo. 10 s é número do usuário (09/10/2026, antes 6): mesmo no "(3)" a conta
# ainda pode entrar, então não cancelar cedo nesta caixa; passou do prazo,
# Cancel e tenta de novo.
SEGUNDOS_CONECTANDO = 10.0

# Fatia da espera do login. A espera é cumprida em pedaços para que Parar e
# Pausar valham NA HORA -- é a mesma ideia do `BotContext.tick`, que o
# `LoginSequence` não pode usar porque ele roda ANTES de existir contexto.
FATIA_DA_ESPERA_DO_LOGIN = 0.05

# O botão desta caixa é **Cancel**, não Ok -- e NÃO fica onde o Ok fica. Foi
# justamente por clicar no deslocamento do Ok que a tela de falha de conexão
# ficava travada (ver `login_states._SIGNATURES`).
#
# MEDIDO em `data/templates/entrada/login-connecting.png`: o template casa
# (centro) em (495,222) e o centro do Cancel está em (511,364). O deslocamento
# é a diferença, e é imune ao tamanho da janela porque os dois pontos vêm do
# MESMO diálogo -- a barra de título da captura cancela na subtração.
CANCEL_OFFSET_CONNECTING = (16, 142)

# Do CENTRO da faixa do título (`state_aviso_generico`) ao centro do botão da
# caixa -- Ok ou Cancel, sempre embaixo no meio. MEDIDO nos três prints de
# 13/10/2026 (Connection interrupted, Login server is disconnected,
# Connecting): (-0.5, 173.5) nos três; o botão tem ~80x20.
OFFSET_DO_BOTAO_DO_AVISO = (0, 173)
# O aviso não reconhecido precisa PERSISTIR antes do clique: caixa de passagem
# se resolve sozinha. PROVISÓRIO -- a medir pelos avisos que o log registrar.
SEGUNDOS_DO_AVISO_NA_TELA = 1.0
# "Connection succeed." (botão Cancel) é caixa de PASSAGEM do login: a conexão
# deu certo e a lista vem a seguir. A rede genérica clicava o Cancel dela em 1 s
# e derrubava o login (os 3 cliques da rede em 17/10 aqui, e todos os do PC do
# amigo em 17-19/10, foram nela). Reconhecida pela palavra "succeed." (55x15,
# recortada dos avisos guardados pelo próprio bot, um por fonte): 0,833-1,000
# nas 47 caixas, máx 0,686 nas 351 outras telas. Ganha o prazo do Connecting.
# A variante sem suavização mora em `vision.VARIANTES_DE_FONTE`.
TEMPLATE_DA_CONEXAO_ACEITA = "state_connection_succeed.png"
# Cliques no botão do aviso SEM a caixa sumir (nenhuma outra tela entre um e
# outro) antes de reabrir o cliente. O vaivém aviso -> login -> aviso (servidor
# recusando) zera a conta e nunca fecha a janela. PROVISÓRIO.
CLIQUES_NO_AVISO_SEM_EFEITO = 3
# PRIMEIRA TELA DO LOGIN: antes de digitar, captura nova até a imagem dizer
# QUAL tela é. Medido em 13/10/2026 (cliente novo, 1632x918): o título vira
# 'Talisman Online' em 9,5-10,6 s e a tela de login aparece até 1,1 s DEPOIS --
# nesse meio a captura volta "desconhecida", e digitar ali é o "campo não
# confirmado" + backoff de 3-7 s. Teto folgado de propósito (PC fraco sem
# medida); estourou, o login segue como antes.
TETO_DA_PRIMEIRA_TELA = 10.0
PASSO_DA_PRIMEIRA_TELA = 0.25
# Capturas falhas SEGUIDAS antes de concluir "sem captura" (~0,5 s a mais só no
# PC sem captura). PROVISÓRIO: nos 7 clientes novos de 13/10 nenhuma falhou.
FALHAS_DE_CAPTURA_NA_PRIMEIRA_TELA = 3
# Depois do OK das credenciais, até o formulário sumir. A lista de servidores
# aparece 1,6-1,9 s depois do OK (log de 06/10 e de 13/10/2026). Estourou o
# teto, o laço segue e a tela de login na volta seguinte refaz as credenciais.
# Sem captura, a espera cega de antes (`sleep(1.25)`), que não tem o que perguntar.
TETO_DA_SAIDA_DO_FORMULARIO = 3.0
ESPERA_CEGA_DEPOIS_DO_OK = 1.25

# Caixas que o login TRATA. Cada uma é o servidor (ou o cliente) RESPONDENDO:
# enquanto elas aparecem o login está andando, então nenhum relógio de "login
# parado" corre. Antes só o Connecting e o Connection interrupted zeravam; o
# vaivém login <-> Acquiring IP fechou a janela 10 vezes em 12/10/2026.
TELAS_DE_AVISO = frozenset({
    LoginScreen.CONN_FAILED, LoginScreen.CONNECTING, LoginScreen.LOGIN_ERROR,
    LoginScreen.LOGIN_BUSY, LoginScreen.CONN_INTERRUPTED,
    LoginScreen.SERVER_IP, LoginScreen.AVISO,
})
# "Acquiring server IP address." O dy é o MESMO do erro de senha (133 contra 134),
# porque é o mesmo quadro de mensagem do cliente. Uma medição confirma a outra.
OK_OFFSET_ACQUIRING_IP = (33, 134)
