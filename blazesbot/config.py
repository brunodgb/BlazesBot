"""
Configuração do BlazesBot.

TRÊS NÍVEIS, e a separação é deliberada:

  1. MÁQUINA (BotConfig) -- caminho do Client.bat, quantas contas abrir. Não faz
     sentido cada conta ter um caminho de jogo diferente.

  2. PERSONAGEM (AccountSettings) -- teclas, montaria, pet, limiares de poção.
     Vale em qualquer atividade: a tecla da poção é a mesma na BC ou em qualquer
     outra cave.

  3. ATIVIDADE (BCConfig) -- boss, rota, reset de time, venda. É específico da
     Bewitcher Cave.

O nível 3 existe separado porque o escopo vai crescer: quando entrarem outras
caves, cada uma ganha o próprio bloco (`hollow`, `dr`...) sem mexer no que é do
personagem. Assim o jogador configura as teclas uma vez e reaproveita em tudo.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .core import opcoes_do_damage
from .core.coleira_do_ponto import RAIO_DO_PERIMETRO
from .core.opcoes_da_cwc import CwcConfig
from .core.opcoes_da_fada_livre import FadaLivreConfig
from .core.opcoes_da_fada_livre import normalizar as normalizar_fada_livre
from .core.raridade_do_item import CORES_APAGAVEIS, normalizar_cores
from .core.secrets import decrypt, encrypt

# Versão 4: o caminho da cave saiu do arquivo e passou a viver em
# `bot/mapa_bc.py`; entraram a capacidade de bolsas e a sequência do modo APP.
CONFIG_VERSION = 4
DEFAULT_CONFIG_PATH = Path("data") / "config.json"

# Gravar a configuração acontece de DUAS fontes ao mesmo tempo: a interface
# (quando você muda qualquer campo) e os supervisores em suas threads (quando
# descobrem o nick do personagem de uma conta). Duas escritas simultâneas no
# mesmo arquivo produzem JSON truncado -- e config.json truncado leva embora as
# senhas cifradas. Daí o lock e a gravação atômica em `save`.
_LOCK_ARQUIVO = threading.Lock()

# ---------------------------------------------------------------------------
# Montaria
# ---------------------------------------------------------------------------

MOUNT_SPEEDS = (90, 100, 110, 120, 130, 140, 150)
DEFAULT_MOUNT_SPEED = 90


def mount_multiplier(speed_pct: int) -> float:
    return 1.0 + max(0, int(speed_pct)) / 100.0


def travel_time_factor(speed_pct: int) -> float:
    """Escala os tempos limite de deslocamento. Referência: a montaria mais lenta."""
    return mount_multiplier(MOUNT_SPEEDS[0]) / mount_multiplier(speed_pct)


# ---------------------------------------------------------------------------
# Teclas
# ---------------------------------------------------------------------------

@dataclass
class KeyBinds:
    """Teclas que o BOT vai pressionar. É o bot que aperta; aqui só se declara.

    Os padrões são os do próprio jogo (System Interface > Keys Setting):
    Sit/Stand = X, Shift to Next Target = TAB, Item Interface = I,
    Community Interface = F.
    """

    # Combate
    attack_skills: list[str] = field(default_factory=lambda: ["1", "2", "3"])
    aoe_skill: str = ""
    super_skill: str = ""
    break_soul: str = ""
    heal_skill: str = ""
    # Ressuscitar um aliado caído ("Revive Spell"). VAZIA por padrão, como a
    # `follow`: chutar tecla faria a Fada apertar outra coisa em cima de um
    # morto. O que foi medido dela (alcance, preparo, mana) está em
    # `docs/decisoes/fada.md`.
    revive_skill: str = ""
    # "Cure Spell": cura INSTANTÂNEA de 10 s, CD 1,5 s. Usada pela Fada só com a
    # "cura contínua" do líder ligada (`app.cura_sem_parar`, `bot/fada_sem_parar.py`).
    cure_spell: str = ""
    buffs: list[str] = field(default_factory=list)
    # Consumíveis
    hp_potion: str = "9"
    battle_hp_potion: str = ""
    pet_food: str = "6"
    stone_charm: str = "7"
    # Deslocamento e utilidades
    # MONTARIA: VAZIA POR PADRÃO desde 06/09/2026.
    #
    # Era "SPACE", e o padrão mentia: conta de APP quase nunca tem montaria, mas
    # a tecla vinha preenchida, então o portão do `Navigator` achava que só
    # precisava insistir. Insistiu 315 vezes e 33 minutos numa conta que não
    # tinha o que montar. Vazia, o portão sabe na primeira pergunta que não há
    # montaria e segue a pé.
    #
    # Conta que USA montaria (a da BC) configura a tecla -- e quem já a tem
    # salva no `config.json` não é afetado: o padrão só vale para conta nova.
    mount: str = ""
    # Skill de velocidade da MONTARIA: +30% por 30 s, com 6 min de recarga.
    #
    # É a única skill que funciona montado -- todo o resto exige desmontar. Por
    # isso ela é usada só DENTRO da cave, onde o tempo é o que importa: gastá-la
    # andando pela cidade seria desperdiçar a recarga.
    speed_skill: str = ""
    # Guild Token: volta para a cidade SEM gastar item, com 10 min de recarga.
    # Tem preferência sobre a pedra de retorno justamente por não gastar -- a
    # pedra some de uma em uma e precisa ser recomprada.
    guild_token: str = ""
    pet_summon: str = "R"
    # Interface -- padrões do jogo
    sit: str = "X"
    # AUTO-SELEÇÃO: a tecla que seleciona o PRÓPRIO personagem.
    #
    # Medido em 28/08/2026: ela põe o id da própria conta no `TARGET_ID`, e é
    # isso que permite a cada conta publicar "eu sou o <id>" no mural. Sem esse
    # id a Fada não tem como confirmar em quem clicou -- e o invariante é que id
    # que não bate não cura. Ou seja: conta sem esta tecla NÃO é curável.
    #
    # Serve também para a auto-cura da própria Fada.
    self_target: str = "F1"
    # As teclas de FUNÇÃO DO JOGO (`sit`, `self_target`, `follow`, `next_target`,
    # `inventory`, `friend_list`, `hotbar_page_1`, `hide_players`) NÃO são
    # cadastradas pelo usuário desde 14/12/2026: `core/teclas_do_jogo.sincronizar`
    # lê cada uma do Keys Setting do jogo na chegada ao mundo. Os valores daqui são
    # só o ponto de partida (o padrão do jogo) e a última leitura gravada. Vazio =
    # a função não tem tecla simples no jogo.
    #
    # SEGUIR: quem usa é a Fada (`bot/fada_que_segue.py`, `bot/hh/fada.py`):
    # clica no retrato do líder e aperta isto, e o JOGO caminha por ela.
    follow: str = ""
    next_target: str = "TAB"
    inventory: str = "I"
    friend_list: str = "F"
    # Página 1 da barra: vazio (SHIFT+1 no jogo) = dois cliques no botão de subir.
    hotbar_page_1: str = ""
    # Esconder os outros jogadores. Vazio = o bot não mexe nisso.
    #
    # Não é só conveniência visual: o catador de loot clica no CHÃO, e outro
    # personagem em cima do cadáver muda o que o clique acerta. O truque que faz
    # o esconder GRUDAR está em `core/esconder_jogadores.py`.
    hide_players: str = "F12"

    def validate(self) -> list[str]:
        from .core.inputs import VK_CODES

        problemas: list[str] = []

        def checar(rotulo: str, valor: str, obrigatorio: bool) -> None:
            if not valor:
                if obrigatorio:
                    problemas.append(f"{rotulo}: tecla obrigatória não definida.")
                return
            if str(valor).upper() not in VK_CODES:
                problemas.append(f"{rotulo}: tecla '{valor}' não reconhecida.")

        if not [k for k in self.attack_skills if k]:
            problemas.append("Skills de ataque: defina ao menos uma.")

        # A POÇÃO DE HP DEIXOU DE SER OBRIGATÓRIA quando há skill de cura.
        # Uma Fairy cura com mana e recarga; exigir que ela cadastre uma poção
        # que nunca vai usar é pedir configuração falsa. Mas UMA das duas tem que
        # existir, senão não há como recuperar vida em lugar nenhum.
        if not self.hp_potion and not self.heal_skill:
            problemas.append(
                "Recuperar vida: defina a tecla de Poção de HP ou a de Cura — "
                "sem nenhuma das duas o bot não tem como se curar."
            )
        checar("Poção de HP", self.hp_potion, False)
        checar("Montaria", self.mount, True)
        checar("Próximo alvo", self.next_target, False)
        checar("Inventário", self.inventory, False)
        checar("Lista de amigos", self.friend_list, False)

        opcionais = [
            ("AoE", self.aoe_skill), ("Super Skill", self.super_skill),
            ("Break Soul", self.break_soul), ("Cura", self.heal_skill),
            ("Reviver", self.revive_skill), ("Cure Spell", self.cure_spell),
            ("HP de batalha", self.battle_hp_potion),
            ("Comida de pet", self.pet_food),
            ("Pedra de retorno", self.stone_charm),
            ("Guild Token", self.guild_token),
            ("Skill de velocidade", self.speed_skill),
            ("Invocar pet", self.pet_summon),
            ("Sentar", self.sit),
            ("Barra de atalhos p.1", self.hotbar_page_1),
            ("Esconder jogadores", self.hide_players),
        ]
        for rotulo, valor in opcionais:
            checar(rotulo, valor, False)
        for i, k in enumerate(self.attack_skills, 1):
            checar(f"Skill de ataque {i}", k, False)
        for i, k in enumerate(self.buffs, 1):
            checar(f"Buff {i}", k, False)
        problemas += self.teclas_repetidas()
        return problemas

    def teclas_repetidas(self) -> list[str]:
        """A MESMA tecla em duas funções diferentes.

        O jogo não permite -- cada tecla tem um destino só no Keys Setting --,
        então uma configuração com repetição descreve algo que não existe: o bot
        acha que trocou de barra e na verdade disparou uma skill, e nunca
        percebe. O erro é silencioso, e é por isso que ele é barrado aqui e
        também na hora de digitar, na interface.
        """
        usos: dict[str, list[str]] = {}

        def anotar(rotulo: str, valor: str) -> None:
            if valor:
                usos.setdefault(str(valor).upper(), []).append(rotulo)

        for i, k in enumerate(self.attack_skills, 1):
            anotar(f"Ataque {i}", k)
        for i, k in enumerate(self.buffs, 1):
            anotar(f"Buff {i}", k)
        for rotulo, valor in (
            ("AoE", self.aoe_skill), ("Super Skill", self.super_skill),
            ("Break Soul", self.break_soul), ("Cura", self.heal_skill),
            ("Reviver", self.revive_skill), ("Cure Spell", self.cure_spell),
            ("Poção HP", self.hp_potion),
            ("Poção HP em batalha", self.battle_hp_potion),
            ("Comida Pet", self.pet_food), ("Retorno", self.stone_charm),
            ("Montaria", self.mount),
            ("Skill de velocidade", self.speed_skill),
            ("Guild Token", self.guild_token),
            ("Pet Invoc", self.pet_summon), ("Sentar", self.sit),
            ("Prox Alvo", self.next_target), ("Inventário", self.inventory),
            ("Amigos", self.friend_list),
            ("Barra de atalhos p.1", self.hotbar_page_1),
            ("Esconder jogadores", self.hide_players),
        ):
            anotar(rotulo, valor)

        return [f"A tecla '{tecla}' está em mais de uma função: "
                f"{', '.join(onde)}."
                for tecla, onde in sorted(usos.items()) if len(onde) > 1]

    @property
    def has_aoe(self) -> bool:
        """AoE só existe se houver tecla. Sem tecla, a opção não faz sentido."""
        return bool(self.aoe_skill)


# ---------------------------------------------------------------------------
# Personagem: pet e poções
# ---------------------------------------------------------------------------

# Cada comida de pet dá 5 de felicidade, o máximo é 100, e o pet perde 1 a cada
# 10 minutos. Ou seja: uma comida cobre 50 minutos. Alimentar nesse intervalo
# mantém o pet sem desperdiçar item.
PET_FEED_MINUTES = 50

# FAIXA FECHADA DO INTERVALO DE COMIDA (26/08/2026, decisão do usuário).
#
# Fora dela a conta acima deixa de fechar: abaixo de 40 min o item é desperdiçado
# (o pet ainda não gastou 5 de felicidade), acima de 60 o pet passa fome entre
# refeições. Este campo é o ÚNICO campo de tempo da interface que continua em
# MINUTOS: em milissegundos ele pediria 7 dígitos para um valor que se ajusta de
# 5 em 5 minutos, e não é delay de mecânica, é grade de longo prazo.
PET_FEED_MINUTOS_MIN = 40
PET_FEED_MINUTOS_MAX = 60


def pet_feed_na_faixa(minutos: object) -> int:
    """Grampeia o intervalo na faixa. Aplicado na LEITURA e na TELA.

    Grampeia em vez de RECUSAR de propósito: `config.json` salvo por versão
    antiga (que oferecia 10, 20 e 30 minutos) sobe corrigido em vez de
    fazer o bot recusar a configuração inteira. É o mesmo contrato do piso de
    `MINIMO_DELAY_MS`.
    """
    try:
        valor = int(minutos or PET_FEED_MINUTES)
    except (TypeError, ValueError):
        valor = PET_FEED_MINUTES
    return max(PET_FEED_MINUTOS_MIN, min(PET_FEED_MINUTOS_MAX, valor))


@dataclass
class PetConfig:
    """Cuidado do pet.

    Pet sem comida DESAPARECE, e um pet que sumiu no meio da cave estraga a run
    sem avisar. Por isso não existe liga/desliga: com o farm ativo o pet é
    obrigatório, e o bot alimenta sempre.
    """

    feed_every_minutes: int = PET_FEED_MINUTES
    feed_on_start: bool = False   # útil se você não acabou de alimentar à mão
    summon_on_login: bool = True

    # ESTADO, NÃO CONFIGURAÇÃO -- e por isso não aparece em tela nenhuma.
    #
    # É o instante (epoch) em que a próxima refeição vence. Mora aqui pelo mesmo
    # motivo que `last_hwnd`/`last_pid`: é estado por conta que precisa
    # SOBREVIVER A REINÍCIO.
    #
    # Sem ele, a grade da comida nasce de novo a cada restart -- e a garantia de
    # N refeições por dia (28,8 com o intervalo de 50 min) se perde justamente
    # nas sessões em que o bot é reiniciado. Pet sem comida DESAPARECE, então o
    # custo de perder a grade é perder o pet no meio de uma run.
    #
    # `0.0` = grade ainda não iniciada, e é diferente de um instante no passado
    # (que significaria "venceu, alimente agora").
    proxima_comida_em: float = 0.0


@dataclass
class PotionConfig:
    """Limiares de poção e cura. Valem em qualquer atividade."""

    # MÍNIMO DE HP PARA INICIAR A CAVE.
    #
    # É o único limiar de cura que existe, e ele é ALVO, não gatilho: o bot se
    # cura até chegar aqui e só então começa a travessia. Abaixo disso ele não
    # sai do lugar.
    #
    # ANTES ERAM TRÊS NÚMEROS para a mesma decisão -- este, um "não curar acima
    # de" e um "só Super Skill acima de" --, e eles se contradiziam com facilidade:
    # bastava o terceiro ficar maior que o segundo para a poção nunca ser usada, e
    # a janela precisava de um aviso em vermelho explicando isso. Um alvo só não
    # tem como se contradizer.
    hp_pct: int = 85
    # EM BATALHA SÓ A POÇÃO DE BATALHA AGE, e ela é RESERVA, não manutenção.
    #
    # Era 90%, ou seja: o bot bebia poção de batalha quase o tempo todo durante a
    # luta. Passou a 15% por decisão do usuário em 19/08/2026, junto com a regra
    # de que em batalha o personagem não se cura -- durante a luta o bot luta, e
    # a poção de batalha existe para o susto, não para manutenção.
    #
    # ATENÇÃO À VIZINHANÇA: `emergency_pct` (25%) aborta a luta. Com os dois nos
    # valores de fábrica, a abortagem chega ANTES da poção -- o que é o desfecho
    # certo, e faz a poção ser mesmo último recurso. Subir este número acima de
    # `emergency_pct` faz a poção sair antes do aborto; é escolha legítima, mas é
    # escolha, e o padrão não a assume.
    battle_hp_pct: int = 15
    emergency_pct: int = 25       # abaixo disso, aborta a luta
    # Teto da recuperação. Não é editável: é rede de segurança contra ficar sem
    # poção na bolsa, não estratégia. Cada poção leva 15 s, então isto dá oito.
    max_heal_seconds: int = 120
    # CUIDAR DA MANA (usuário, 16/11/2026): marcado, a conta senta até 100% de
    # mana ao entrar na BC/HH e, entre os bosses da HH, até o mínimo abaixo.
    # Para personagem fraco com pet ruim (a xAther zerou a mana em duas lutas,
    # medido). Desmarcado = como antes. Regra e medição: `bot/mana_da_cave.py`.
    cuidar_da_mana: bool = False
    mana_entre_bosses_pct: int = 40
    # `prefer_heal_skill` SAIU em 19/08/2026. Era um segundo lugar para dizer o
    # que a tecla já diz: quem configura a tecla de cura quer usar a cura -- a
    # mesma regra que o `combat.py` já escrevia ("Sem perfil de classe: quem tem
    # tecla de cura tem cura. A configuração é a declaração"). Dois lugares
    # dizendo a mesma coisa acabam discordando, e aí o usuário tem uma tecla
    # configurada que não é usada e nenhuma pista do porquê.
    #
    # Config antigo com a chave é lido e IGNORADO, como os limiares de mana.


# ---------------------------------------------------------------------------
# Atividade: Bewitcher Cave
# ---------------------------------------------------------------------------

@dataclass
class BCRoute:
    """Ajustes da rota. O CAMINHO em si não mora aqui.

    Os waypoints ficam em `bot/mapa_bc.py`, no código. A separação é deliberada
    e vem de um problema real: enquanto o caminho era gravado no `config.json`,
    um caminho antigo de uma execução anterior continuava valendo depois de o
    caminho certo ser medido no jogo -- e não havia como perceber, porque tudo
    parecia configurado. O `config.json` chegou a guardar os 38 waypoints
    herdados do T-R0XX enquanto os 57 medidos até então estavam só na
    documentação.

    Caminho de cave é propriedade do JOGO, não preferência de quem usa. O que
    sobra aqui é o que realmente varia: o modo da rota e os textos de busca.
    """

    # ROTA: sempre direto ao boss. Deixou de ser escolha do usuário.
    #
    # O modo "safe" limpava as Gun Witches do caminho antes de encostar no boss.
    # Ele saía do desenho do bot -- que é ignorar todo mob de trajeto -- e o
    # caminho dele já estava desligado no código (ver `routine._do_ate_o_boss`),
    # porque mirava por nome e usava o combate por ponteiro de alvo, os dois em
    # standby. Uma opção que não muda nada é pior que nenhuma opção: ela promete.
    mode: str = "standard"
    cave_search_text: str = "Skull"
    woods_search_text: str = "Din"
    transport_search_text: str = "Fay"

    # O CAMINHO não mora aqui: quem precisa lê `bot/bc/mapa_bc.py` direto. As
    # propriedades que o espelhavam saíram em 30/09/2026 (T3-04) -- quatro sem
    # chamador, e todas importando o mapa da BC de dentro do config.


# ---------------------------------------------------------------------------
# Módulo APP -- macro de teclado, independente do farm da cave
# ---------------------------------------------------------------------------

# Linhas oferecidas na aba APP. Dezesseis cobre com folga a macro mais longa que
# faz sentido escrever à mão nesta tela.
PASSOS_DO_APP = 20

# Espera mínima de QUALQUER campo de tempo do APP, em milissegundos.
#
# Decisão do usuário em 26/08/2026: *"o mínimo vai ser 100ms em todos os campos
# do APP"*.
#
# Vale para as linhas da macro E para a espera da linha 0 (a do TAB). Zero
# deixava duas teclas saírem no mesmo instante, e o cliente engole a segunda —
# é o mesmo defeito do botão "Sell" da venda, só que espalhado por toda a
# sequência. O piso é aplicado na LEITURA e na TELA, nos dois lados, para que o
# arquivo salvo por uma versão antiga também suba corrigido.
# PISO DE QUALQUER DELAY DA INTERFACE, EM MILISSEGUNDOS.
#
# A interface mostra TODO campo de tempo em ms (pedido do usuário: havia
# segundos, milissegundos e minutos na mesma tela) e nenhuma delas aceita menos
# que isto. O piso saiu daqui, da espera da macro, e valia só para ela; virou o
# piso de todos porque o defeito é o mesmo em qualquer delay -- tempo perto de
# zero faz duas ações saírem no mesmo instante e o cliente engole a segunda.
MINIMO_DELAY_MS = 100

# Um número lido por dois lados mora num lugar só.
MINIMO_DE_ESPERA_DO_APP_MS = MINIMO_DELAY_MS

# ÍCONE DO APLICATIVO — UM ARQUIVO SÓ.
#
# Mora em `web/public/` porque é de lá que o Vite o copia para o `dist/`, e é o
# `dist/` que o pywebview abre.
#
# Antes disto, `favicon.ico` era referenciado em dois lugares do HTML e NÃO
# EXISTIA no repositório -- o que aparecia no titlebar era o placeholder de
# imagem quebrada do WebView2. E não havia `setWindowIcon` em lugar nenhum, então
# a janela e a barra de tarefas também estavam sem ícone.
ICONE_DO_APP = Path(__file__).resolve().parents[1] / "web" / "public" / "favicon.ico"


# Teto do nome de um grupo de contas (`Account.grupo`).
#
# O rótulo entra num cabeçalho que ocupa a largura da tabela: nome gigante
# empurra o layout e o usuário não vê por quê. Aplicado na LEITURA e na TELA, nos
# dois lados -- mesmo contrato do piso dos delays.
LIMITE_DO_NOME_DO_GRUPO = 40


def segundos_para_ms(segundos: float) -> int:
    """Segundos guardados no `config.json` -> milissegundos da TELA.

    `attack_delay` continua `float` de segundos no arquivo e no `combat.py`: a padronização em ms é de APRESENTAÇÃO. Trocar a unidade no
    armazenamento obrigaria a migrar todo `config.json` existente e a mexer no
    laço de ataque, que é a parte mais medida do projeto, para ganhar nada.
    """
    return max(MINIMO_DELAY_MS, round(float(segundos or 0) * 1000))


def ms_para_segundos(ms: float) -> float:
    """Milissegundos da TELA -> segundos guardados. Ver `segundos_para_ms`."""
    limpo = max(MINIMO_DELAY_MS, int(ms or MINIMO_DELAY_MS))
    # 3 casas: 100 ms é 0,1 s exato e 8500 ms é 8,5 s -- sem dízima no arquivo.
    return round(limpo / 1000, 3)


@dataclass
class AppStep:
    """Uma linha da macro: uma tecla e quanto esperar depois dela.

    NÃO EXISTE MAIS UM `enabled` POR LINHA. Antes cada linha tinha a própria caixa
    "usar", e havia duas formas de a mesma linha não rodar: sem tecla, ou com
    tecla e desmarcada. Duas formas para o mesmo resultado é uma a mais do que
    precisa, e a caixa desmarcada com tecla preenchida parecia configurada sem
    estar. Agora a regra é uma só: a linha roda se tiver tecla.
    """

    key: str = ""
    delay_ms: int = 800

    def __post_init__(self) -> None:
        # O PISO MORA AQUI, no dataclass, e não em cada chamador: qualquer
        # `AppStep` construído em qualquer lugar já nasce respeitando o mínimo.
        # Ver `MINIMO_DE_ESPERA_DO_APP_MS`.
        self.delay_ms = max(MINIMO_DE_ESPERA_DO_APP_MS, int(self.delay_ms or 0))

    @property
    def valido(self) -> bool:
        return bool(self.key)


# ---------------------------------------------------------------------------
# TIME DO APP -- a mesma macro rodando em várias contas ao mesmo tempo
# ---------------------------------------------------------------------------

# Quantas contas o líder arrasta junto. Pedido do usuário em 27/08/2026:
# *"eu posso escolher até 4 outras contas cadastradas"*. O líder NÃO entra na
# conta -- são 4 seguidores, 5 janelas no total.
MAXIMO_DE_SEGUIDORES_DO_TIME = 4

# O modo do líder define de onde vem a sequência: da macro dele ou da macro
# salva em cada conta seguidora. Em ambos, cada conta roda no próprio ritmo.
MODOS_DO_TIME = ("copiar", "individual")

# O padrão mantém o comportamento atual para times já configurados.
ESCOLHER_A_SINCRONIA_DO_TIME = True
MODO_PADRAO_DO_TIME = "copiar"


def normalizar_modelos(bruto: object) -> list[str]:
    """Nomes de arquivo de modelo, limpos: sem vazio, sem repetido, em ordem.

    Mesma defesa dupla dos outros normalizadores -- o `config.json` pode ter
    sido editado à mão e o payload vem de JavaScript. Nome sujo aqui não
    levanta nada: ele vira um item que não casa com arquivo nenhum e some da
    janela. Ordenar deixa o `config.json` com diff estável.
    """
    if not isinstance(bruto, (list, tuple, set)):
        return []
    return sorted({n for n in (str(x or "").strip() for x in bruto) if n})


def nomes_de_loot_em_png(bruto: object) -> list[str]:
    """Os nomes do dado do PCP como arquivo da pasta de loot: sempre `.png`.

    A lista da etapa anterior era digitada à mão -- `Titanium Stone`, ou
    `Cuff 80.bmp` (o nome no Raaski) --, e a janela de itens marca pelo nome do
    ARQUIVO. Sem esta conversão a janela não reconheceria o que o usuário já
    tinha, e o primeiro Salvar apagaria a escolha dele.
    """
    if not isinstance(bruto, (list, tuple, set)):
        return []
    nomes = (re.sub(r"(?i)\.(png|bmp)$", "", str(x or "").strip()) for x in bruto)
    return normalizar_modelos([f"{n}.png" for n in nomes if n])


def normalizar_time_logins(bruto: object) -> list[str]:
    """A lista de seguidores, sempre limpa: texto, sem vazio, sem repetido, no teto.

    A DEFESA É FEITA DUAS VEZES DE PROPÓSITO -- na leitura do `config.json`
    (`BotConfig._app_from_dict`) e na ponte web (`Api.salvar_personagem`).
    São duas portas independentes: o arquivo pode ter sido editado à mão e o
    JavaScript pode mandar qualquer coisa. É a mesma decisão do piso de 100 ms,
    que também mora nos dois lados (ver `MINIMO_DE_ESPERA_DO_APP_MS`) -- e o
    motivo é o mesmo: "a tela impõe" não é garantia, é boa vontade.
    """
    if not isinstance(bruto, (list, tuple)):
        return []
    limpos: list[str] = []
    for item in bruto:
        login = str(item or "").strip()
        # Login VAZIO é conta recém-criada que ainda não foi cadastrada. Guardar
        # isso deixaria uma vaga do time apontando para lugar nenhum -- e o time
        # ficaria esperando a largada de quem nunca vai chegar.
        if not login or login in limpos:
            continue
        limpos.append(login)
        if len(limpos) >= MAXIMO_DE_SEGUIDORES_DO_TIME:
            break
    return limpos


# Padrões das duas barras de cura do time. Pedido do usuário em 28/08/2026:
# *"duas barras em todas as contas (padrão 30% e 90%) na aba APP; e em time, a
# configuração do líder manda"*.
#
# São perguntas diferentes e por isso são dois números: `PEDIR` é "estou ferido
# o bastante para chamar a Fada (ou beber poção)"; `PARAR` é "já estou curado o
# bastante, pode ir para o próximo". A distância entre os dois é o que impede a
# Fada de ser chamada de novo no instante em que termina.
CURA_PEDIR_PCT_PADRAO = 30
CURA_PARAR_PCT_PADRAO = 90


# "Parar após N mortes" (16/10/2026, usuário): de 1 a 5, padrão 3. Quem lê
# (`bot/morte.py`) e a tela (`AbaApp.vue`) usam estes dois números.
MORTES_PARA_PARAR_PADRAO = 3
MAXIMO_DE_MORTES_PARA_PARAR = 5


def normalizar_mortes(bruto: object) -> int:
    """O limite de mortes seguidas, de 1 a `MAXIMO_DE_MORTES_PARA_PARAR`."""
    try:
        valor = int(bruto)
    except (TypeError, ValueError):
        return MORTES_PARA_PARAR_PADRAO
    return max(1, min(MAXIMO_DE_MORTES_PARA_PARAR, valor))


# Teto do "atacar com N juntos" (26/11/2026): o time do jogo tem até 5 (tim-07).
MAXIMO_DO_TIME = 5


def normalizar_minimo_para_atacar(bruto: object) -> int:
    """Quantas contas juntas para atacar ativamente, de 1 a `MAXIMO_DO_TIME`."""
    try:
        valor = int(bruto)
    except (TypeError, ValueError):
        return 1
    return max(1, min(MAXIMO_DO_TIME, valor))


# A LONJURA do APP (25/11/2026, usuário): o raio do perímetro, que cada spot pede
# diferente. Padrão = o 14 de sempre (`core/coleira_do_ponto.RAIO_DO_PERIMETRO`).
# A faixa é a da tela (`AbaApp.vue`); abaixo de 2 quem manda é a trava (tolerância 1).
MINIMO_DO_RAIO_DO_PERIMETRO = 2
MAXIMO_DO_RAIO_DO_PERIMETRO = 50


def normalizar_raio(bruto: object) -> int:
    """O raio do perímetro, de `MINIMO_DO_RAIO_...` a `MAXIMO_DO_RAIO_...`."""
    try:
        valor = int(bruto)
    except (TypeError, ValueError):
        return RAIO_DO_PERIMETRO
    return max(MINIMO_DO_RAIO_DO_PERIMETRO, min(MAXIMO_DO_RAIO_DO_PERIMETRO, valor))


def normalizar_pct(bruto: object, padrao: int) -> int:
    """Uma porcentagem de 1 a 100, ou o padrão. Nunca 0 e nunca acima de 100.

    Zero não é "desligado" aqui: seria "peça cura quando estiver morto". Quem
    desliga a cura é a tecla vazia, não a barra no fim da escala.
    """
    try:
        valor = int(bruto)
    except (TypeError, ValueError):
        return padrao
    return max(1, min(100, valor))


def normalizar_time_modo(bruto: object) -> str:
    """O modo escolhido, ou o padrão. Valor desconhecido NUNCA entra.

    Sem isto, um `config.json` editado à mão (ou um erro de digitação no
    JavaScript) colocaria uma string qualquer no campo, e quem lê o modo
    decidiria por comparação de igualdade -- ou seja, cairia silenciosamente no
    ramo "não é nenhum dos três" e o time não faria nada, sem erro nenhum.

    Só os modos oferecidos pela interface são aceitos. Modos antigos de
    sincronização voltam ao padrão seguro de copiar a macro do líder.
    """
    if not ESCOLHER_A_SINCRONIA_DO_TIME:
        return MODO_PADRAO_DO_TIME
    modo = str(bruto or "").strip()
    return modo if modo in MODOS_DO_TIME else MODO_PADRAO_DO_TIME


@dataclass
class AppConfig:
    """A macro do módulo APP: teclas em laço contínuo, no estilo do UoPilot.

    Cada linha é uma tecla e um tempo de espera em milissegundos. A sequência roda
    de cima para baixo e recomeça da primeira linha ao terminar a última, até o
    usuário parar. TAB é aceito como tecla, como qualquer outra.

    ISTO NÃO TEM LIGAÇÃO COM O FARM DA CAVE. O módulo APP é um sistema separado
    (`blazesbot/modo_app/`): ele manda tecla e espera, e não lê memória, não
    reconhece tela e não navega mapa. Antes ele substituía a rotação de ataque do
    combate da cave, e os dois se influenciavam; hoje são independentes.
    """

    enabled: bool = False
    steps: list[AppStep] = field(
        default_factory=lambda: [AppStep() for _ in range(PASSOS_DO_APP)]
    )
    # A CADA QUANTAS VOLTAS o lixo da bolsa é apagado. 0 = nunca.
    #
    # Configurável, e não fixo no código, porque o tempo de uma volta depende
    # inteiramente da macro que o usuário montou: dez voltas podem ser
    # quarenta segundos ou dez minutos. O 0 dá o desligamento por conta, sem
    # mexer em código.
    #
    # Só o ecossistema APP usa isto -- o BC resolve bolsa cheia vendendo.
    apagar_lixo_a_cada: int = 10
    # OS MODELOS QUE ESTA CONTA APAGA (nomes de arquivo, `Bag.png`).
    #
    # VAZIO = NÃO APAGA NADA, e esse é o padrão. A pasta diz o que PODE ser
    # apagado; esta lista diz o que aquela conta apaga de fato.
    #
    # INVERTIDO EM 19/09/2026, e o motivo é medido: comparar os 213 modelos
    # custa 1,68 s por limpeza, contra 147 ms com vinte. Cada rota dropa coisas
    # diferentes, então varrer a lista inteira é pagar por 190 comparações que
    # nunca vão casar. Antes o campo guardava as EXCEÇÕES (o que NÃO apagar).
    #
    # Lido NO MOMENTO DA LIMPEZA (`deletador.modelos_ativos`): mexer na janela
    # vale na limpeza seguinte, sem religar o bot. Porquê e medição:
    # `docs/decisoes/deletador.md`.
    apagaveis: list[str] = field(default_factory=list)
    # Cores que esta lista apaga (0 branco, 1 verde, 2 azul): `core/raridade_do_item`.
    cores_apagaveis: list[int] = field(default_factory=lambda: list(CORES_APAGAVEIS))
    # ==================================================================
    # A LINHA 0 DA MACRO: o TAB, e o tempo depois dele
    # ==================================================================
    #
    # Pedido do usuário em 26/08/2026:
    #
    #     *"Como a macro 0, mas sem poder editar o botão e não pode colocar em
    #      outro lugar, sempre será a primeira, e o tempo sim será editável;
    #      aquele 1 segundo após o tab será isso."*
    #
    # ELA NÃO É UM `AppStep`, e isso é decisão de desenho. Como linha de verdade
    # ela obrigaria `passos_ativos`, `uma_volta` e a régua do inalcançável (que
    # conta LINHAS da macro) a conhecer uma exceção que não bate em ninguém. A
    # tela DESENHA como linha 0; o executor lê um número.
    #
    # A TECLA NÃO MORA AQUI: é `KeyBinds.next_target`, a mesma do BC, porque
    # tecla descreve o JOGO e não o ecossistema. A tela mostra essa tecla
    # desabilitada, para não mentir sobre o que o bot aperta.
    #
    # O 1000 substitui a constante `ESPERA_DEPOIS_DO_TAB` do executor, que passa
    # a ser só o padrão de quem roda sem configuração.
    espera_depois_do_tab_ms: int = 1000
    # TRAVA DE POSIÇÃO: ao iniciar o APP, salva a posição atual do personagem e,
    # se ele andar (pela própria macro ou por qualquer outro motivo), faz o
    # personagem voltar andando (sem montaria). Após N voltas sem movimento,
    # dá um pequeno "shuffle" anti-AFK.
    #
    # Funciona SOMENTE quando a memória lê (o supervisor injeta a leitura). Em
    # clientes onde a posição não é lida, o APP segue exatamente como antes --
    # o isolamento do executor não quebra.
    travar_posicao: bool = True
    shuffle_apos_n_voltas: int = 30
    # ==================================================================
    # O TIME: a mesma macro rodando em várias contas ao mesmo tempo
    # ==================================================================
    #
    # Pedido do usuário em 27/08/2026: *"eu posso escolher até 4 outras contas
    # cadastradas e todas vão rodar a macro daquela conta, de forma
    # sincronizada, para que sempre ataquem juntos"*.
    #
    # QUEM MONTA O TIME É O LÍDER, e estes dois campos só têm efeito na conta
    # que os preencheu. A conta que aparece no `time_logins` de outra é
    # SEGUIDORA, e o time dela própria é ignorado enquanto isso. É uma regra só,
    # e ela é o que impede o nó de A liderar B enquanto B lidera A.
    #
    # O líder escolhe se empresta a macro (20 linhas e delays) ou se cada conta
    # usa a sua. Trava de posição, cura e tecla de TAB continuam por conta: a
    # posição-base é a coordenada DAQUELE personagem e as teclas descrevem o
    # teclado daquele cliente.
    #
    # GUARDA LOGIN, não nick: é o login que identifica conta na tela do editor.
    # Login que não existe mais não trava nada -- o time roda sem ele, e nunca
    # espera por quem não vai chegar.
    time_logins: list[str] = field(default_factory=list)
    time_modo: str = MODO_PADRAO_DO_TIME

    # ==================================================================
    # A FADA e as duas barras de cura
    # ==================================================================
    #
    # `fada` só tem efeito EM TIME: a conta marcada deixa de atacar e passa a
    # curar os aliados. Sozinha, a flag não faz nada -- e isso é de propósito,
    # para marcar a conta uma vez e ela se comportar conforme o contexto.
    #
    # AS DUAS BARRAS VALEM PARA TODA CONTA, com ou sem time: elas descrevem
    # "quando estou ferido o bastante" e "quando estou curado o bastante", e
    # essas perguntas existem desde antes da Fada -- a poção usa as mesmas.
    # EM TIME, as do LÍDER mandam, para o time inteiro se comportar igual.
    #
    # Ver `docs/decisoes/fada.md`.
    fada: bool = False
    cura_pedir_pct: int = CURA_PEDIR_PCT_PADRAO
    cura_parar_pct: int = CURA_PARAR_PCT_PADRAO
    pocao_batalha_pct: int = 0  # em batalha, abaixo disto: `keys.battle_hp_potion`; 0 = nunca
    # CURA CONTÍNUA (vale a do LÍDER): quem pede não para de atacar, e a Fada
    # responde com a Cure Spell. Ver `bot/fada_sem_parar.py`.
    cura_sem_parar: bool = False
    # POSIÇÃO PERFEITA (vale a do LÍDER): o time todo na MESMA coordenada do
    # ponto do líder, sem uma unidade de folga. Ver `core/volta_ao_ponto.py`.
    posicao_perfeita: bool = False
    # Mortes SEGUIDAS (contadas ao reviver) que param o APP desta conta, mesmo
    # em time. Ver `bot/morte.py`, `JANELA_DAS_MORTES_SEGUIDAS`.
    mortes_para_parar: int = MORTES_PARA_PARAR_PADRAO
    # A lonjura: até onde o APP anda antes de o perímetro puxar de volta.
    raio_do_perimetro: int = RAIO_DO_PERIMETRO
    # O TIME SOZINHO (26/11/2026, vale a do LÍDER): com menos de N contas do time
    # juntas no spot (a Fada conta), ninguém procura mob, só revida; e, ligada,
    # quem ficar sozinho é derrubado. Ver `bot/sozinho.py`.
    minimo_para_atacar: int = 1
    derrubar_sozinho: bool = False
    so_revidar_sem_fada: bool = False  # sem Fada curando no spot: só revida (bot/emprestimo.py)
    # Posição base salva (X, Y) — INTERNA, não aparece na UI.
    # Gravada automaticamente quando o APP inicia com travar_posicao ligado.
    # Usada pelo executor para devolver o personagem ao ponto original.
    _base_pos_x: int = 0
    _base_pos_y: int = 0
    # COORDENADA FIXA (16/10/2026, pedido do usuário): escolhida na tela -- o
    # Salvar lê a posição atual ou grava a digitada. `None` = sem coordenada
    # fixa, e o arranque fotografa a posição como sempre. `_lugar` vazio = vale
    # em qualquer mapa. Quem decide quando ela vale: `bot/posicao_fixa.py`.
    _posicao_fixa_x: int | None = None
    _posicao_fixa_y: int | None = None
    _posicao_fixa_lugar: str = ""

    @property
    def passos_ativos(self) -> list[AppStep]:
        """As linhas que vão rodar: as que têm tecla, na ordem da tela."""
        return [p for p in self.steps if p.valido]

    @property
    def utilizavel(self) -> bool:
        """Ligado E com pelo menos uma tecla preenchida.

        Ligado sem tecla nenhuma não há o que enviar, então "ligado" não basta
        para o executor ter trabalho.
        """
        return bool(self.enabled and self.passos_ativos)


# Limite do jogo: a janela mostra 24 itens e só dá para marcar 24 por venda.
# Passando disso é obrigatório apertar Sell e recomeçar.
CLIQUES_POR_PASSADA = 24

# TOTAL DE CLIQUES DA VENDA, igual em todas as caves e sem configuração (usuário,
# 01/11/2026). Era `sell_clicks` por cave, e o valor errado foi metade da venda
# incompleta do Bob (24 cliques com 3 bolsas). Agora a venda para sozinha quando
# acaba (`PARAR_COM_O_SLOT_INICIAL_VAZIO`, `PARAR_NA_PASSADA_QUE_NAO_VENDEU`), então
# o total é só um teto: 90 cobre as 3 bolsas de 30, em 4 passadas de 24.
CLIQUES_DA_VENDA = 90

# O SLOT INICIAL DA VENDA vai de 1 ao fim da janela de venda -- o mesmo 24
# de cima. Acima disso o bot recusava iniciar; desde 06/10/2026 nem é gravado
# (`normalizar_slot_de_venda`, na ponte web, para BC e HH).
ULTIMO_SLOT_DE_VENDA = CLIQUES_POR_PASSADA


def normalizar_slot_de_venda(bruto: object, padrao: int = 3) -> int:
    """O slot inicial da venda dentro de 1..`ULTIMO_SLOT_DE_VENDA`."""
    try:
        valor = int(bruto)
    except (TypeError, ValueError):
        return padrao
    return max(1, min(ULTIMO_SLOT_DE_VENDA, valor))


@dataclass
class ConfiguracaoDeVenda:
    """Os três números que TODA venda de NPC precisa, em qualquer cave.

    Cada cave herda daqui com os SEUS valores, e quem consome os recebe pelo
    gancho `JanelaDeVenda._config_da_venda`. Ver `docs/decisoes/hh.md` §28.
    """

    # De que slot começar. Os primeiros são equipamento, e a proteção deles é
    # GEOMÉTRICA (`sell_from_slot`): errar aqui VENDE O EQUIPAMENTO.
    sell_start_slot: int = 3
    # GATILHO: contagem de runs. A bolsa era imprecisa e nunca disparava (§27).
    runs_before_selling: int = 5
    # OS CLIQUES DA VENDA NÃO SÃO MAIS CONFIGURAÇÃO (usuário, 01/11/2026): o total
    # é `CLIQUES_DA_VENDA`, igual em todas as caves, porque a venda agora
    # para sozinha quando acaba. `sell_clicks` e `max_sell_passes` de config
    # antigo são ignorados e somem no próximo salvamento.


@dataclass
class BCVendor(ConfiguracaoDeVenda):
    """Venda e recompra ao voltar da cave: só o que é da Bewitcher Cave."""

    buy_return_charm: bool = False
    buy_quantity_clicks: int = 1
    # O antigo gatilho por espaço livre da bolsa (folga) foi REMOVIDO: a
    # leitura de itens da bolsa mostrou ser imprecisa e o bot nunca acionava a
    # venda por esse caminho. O número de bolsas saiu junto (01/11/2026).
    vendor_search_text: str = "Rich"



# Skill de velocidade da montaria, valores do jogo. Ficam aqui e não na
# configuração porque são mecânica, não escolha: errar o cooldown faz o bot
# apertar a tecla no vazio e achar que ganhou velocidade.
SPEED_DURACAO_SEGUNDOS = 30
SPEED_RECARGA_SEGUNDOS = 6 * 60

# Quantos mobs de guarda esperam na entrada do covil do boss. Contados no jogo.
GUARDAS_DO_COVIL = 4

# Como os quatro guardas se chamam no jogo. Lido no quadro do alvo, no print do
# covil. Fica no código e não na configuração pelo mesmo motivo dos waypoints: é
# propriedade do JOGO, não preferência de quem usa.
#
# NÃO USE ISTO PARA DECIDIR NADA NO COMBATE. Medido no covil
# (`logs/combate.log`), o nome do mob é ILEGÍVEL em parte das entidades: dos três
# Gun Witch mortos numa sessão, dois leram `'m93@\x1a'` e `'p?@\x1a'` -- que são os
# bytes de ponteiros de heap, não texto. O campo `+0xBC` guarda texto em algumas
# entidades e ponteiro em outras, e o mesmo endereço leu três nomes diferentes ao
# longo da sessão (slot reaproveitado).
#
# Havia uma conferência de nome na mira dos guardas por causa deste valor, e ela
# foi REMOVIDA: teria dado TAB para longe de Gun Witches de verdade. Quem seleciona
# é o TAB (que neste servidor só cicla mobs, porque o PvP é desligado) e quem
# reconhece a morte é o HP do alvo chegando a zero.
#
# O que sobrou: a rota segura usa este nome em `acquire_target`, e o log mostra o
# nome quando ele é legível. Nada além disso.
NOME_DOS_GUARDAS = "Gun Witch"


@dataclass
class BCConfig:
    """Tudo que é específico da Bewitcher Cave."""

    # Intervalo entre duas teclas da rotação de ataque: uma investida a cada
    # 500 ms, medido no jogo. Não é um limite de recarga -- skill em recarga
    # simplesmente não sai, e a rotação segue para a próxima.
    attack_delay: float = 0.5
    # Prazo da LUTA depois que ela começa. Não é mais editável na janela: é uma
    # rede de segurança contra a flag de combate presa em ligado, não um ajuste
    # de estratégia. Quem mexe nele está mexendo no detector de falha, e o valor
    # certo depende do bot, não do personagem.
    #
    # A espera para a luta COMEÇAR não tem prazo nenhum -- ver `combat.SEM_PRAZO`.
    max_fight_seconds: int = 300
    aoe_until_mana_pct: int = 30
    # Parar para matar os 4 Gun Witch antes do boss. VOLTOU À JANELA em
    # 24/10/2026, INVERTIDO, como "Ir direto ao boss" (aba BC): desligado, o
    # personagem passa montado pelos Gun Witch, eles vêm junto e morrem no AoE
    # da luta do boss -- segundos ganhos por run para quem tem dano em área
    # (wizard, tamer). Para quem não tem, chegar com quatro mobs somando dano é
    # pior, e por isso o padrão continua True. É o "Standard (Straight to
    # Boss)" do RaaskiBot. Ver `bc/routine._direto_ao_boss` e
    # `bc/combat.fase_do_boss_direto` (a vitória exige prova de boss morto).
    matar_guardas: bool = True
    # Gravado pela rotina, a tela nunca escreve: o dia do jogo (AAAA-MM-DD) em que a
    # quest diária da BC já foi tentada. Na memória, cada reinício do bot custava
    # uma parada à toa no Courage Herald (13 e 14/12/2026).
    quest_tentada_em: str = ""
    # A CONTA DE RESET NÃO MORA AQUI -- ela é do PERSONAGEM
    # (`AccountSettings.reset_nick`). Ver a nota lá.
    route: BCRoute = field(default_factory=BCRoute)
    vendor: BCVendor = field(default_factory=BCVendor)



# COMO CADA CAVE SE CHAMA no código. Existe para "qual cave está rodando" ser
# um valor comparável em vez de uma string solta em cada arquivo -- e é isso que
# permite `ctx.raise_if_stopped` conferir o interruptor CERTO.
CAVE_BC = "bc"
CAVE_HH = "hh"
CAVE_PCP = "pcp"
CAVE_HOLLOW, CAVE_CWC = "hollow", "cwc"
CAVES = (CAVE_HH, CAVE_PCP, CAVE_HOLLOW, CAVE_CWC, CAVE_BC)   # na ordem do despacho: a HH tem precedência


# Os dois modos de reset da HH. A cave não renasce sozinha -- regra do jogo.
MODO_SOLO_DA_HH = "solo"
MODO_FADA_DA_HH = "fada"
MODOS_DO_RESET_DA_HH = (MODO_SOLO_DA_HH, MODO_FADA_DA_HH)

# A HH COM A FADA SAIU (06/10/2026). Pedido do usuário: *"Happiness Hall será
# apenas sozinho, a opção com a Fada será removida"*. Desligado, todo modo
# lido (arquivo ou tela) vira "solo" -- inclusive o que já estava gravado. O
# código da Fada na HH continua: religar aqui (e pôr o campo "Modo" de volta
# na aba HH) o traz de volta sem reescrever nada.
HH_COM_A_FADA = False


def normalizar_modo_do_reset(bruto: object) -> str:
    """O modo escolhido, ou "solo". Valor desconhecido NUNCA entra.

    Mesma razão de `normalizar_time_modo`: um arquivo editado à mão (ou uma
    interface com um campo livre) colocaria qualquer string aqui, e quem lê o
    modo faria a comparação falhar em silêncio -- a Fada simplesmente não
    entraria na cave, sem nada no log dizendo por quê.
    """
    if not HH_COM_A_FADA:
        return MODO_SOLO_DA_HH
    modo = str(bruto or "").strip().lower()
    return modo if modo in MODOS_DO_RESET_DA_HH else MODO_SOLO_DA_HH


def normalizar_cura_entre_bosses(abaixo: object, ate: object) -> tuple[int, int]:
    """(`cura_abaixo_pct`, `cura_ate_pct`) válidos: 0 <= abaixo < ate <= 100.

    Abaixo de "abaixo" a cura dispara; "até" é onde ela para. Gatilho maior ou
    igual ao alvo curaria para trás -- o gatilho desce para logo abaixo do alvo.
    """
    def _int(v: object, padrao: int) -> int:
        try:
            return int(v)
        except (TypeError, ValueError):
            return padrao

    ate_ok = min(100, max(1, _int(ate, 80)))
    return min(ate_ok - 1, max(0, _int(abaixo, 30))), ate_ok


# ---------------------------------------------------------------------------
# HH -- Black Wind Camp Dungeon
# ---------------------------------------------------------------------------

@dataclass
class HHRoute:
    """Os NOMES da rota da HH. As coordenadas moram em `bot/hh/mapa_hh.py`.

    O CAMINHO NÃO ENTRA AQUI, e é a mesma regra da BC: um waypoint errado não
    deixa o bot "mais lento", faz o personagem bater na parede até o tempo
    estourar. Enquanto ele morou no `config.json`, uma rota antiga gravada por
    uma execução anterior continuou sendo usada depois de a certa ser medida, e
    era impossível perceber porque tudo parecia configurado.

    O que sobra aqui é o que realmente varia entre servidores e traduções: os
    TEXTOS de busca do painel de arredores.
    """

    # O MESMO NPC de transporte da Bewitcher Cave.
    transport_search_text: str = "Fay"
    # A NPC que fica perto da porta da HH, encontrada pelo painel de arredores.
    npc_search_text: str = "Mutual"
    # O vendedor, do lado de FORA da cave.
    vendor_search_text: str = "Roaming"


@dataclass
class HHVendor(ConfiguracaoDeVenda):
    """A venda da HH: o `Roaming Apothecary`, do lado de fora da cave.

    A JANELA É A MESMA DA BC -- mesma moldura, mesma grade, mesma paginação 1/3,
    mesmo par Sell/Cancel. Então a máquina de vender vale sem alteração e o que
    muda é só qual NPC e a partir de que slot.

    OS TRÊS NÚMEROS vêm de `ConfiguracaoDeVenda` e chegam à máquina por
    `VendedorDaHH._config_da_venda` (§28); `runs_before_selling` aqui não é
    teto de segurança: é o gatilho (§27).
    """


@dataclass
class HHConfig:
    """Tudo que é específico da Black Wind Camp Dungeon."""

    # O modo do reset. A cave NÃO renasce sozinha: sem desfazer e refazer o
    # time, os bosses não voltam e a run seguinte não tem o que matar.
    #
    #   "solo"  -- igual à BC: convida a conta de reset, ela aceita, o
    #              personagem entra e o time é DESFEITO. A reset nunca entra.
    #   "fada"  -- as DUAS entram, a Fada acompanha e cura, e o desfaz-refaz
    #              acontece FORA, depois de sair.
    modo_do_reset: str = MODO_SOLO_DA_HH
    # O MODO fica aqui; O NICK NÃO. "Solo ou fada" é decisão DESTA cave -- a BC
    # não tem modo nenhum. Já QUEM reseta é a mesma conta para as duas
    # (`AccountSettings.reset_nick`), e no modo fada é ela que entra junto.
    # O que ESTA conta apaga na lista da HH -- mesma ideia do `AppConfig`,
    # outra pasta (`deletar_hh/`). Vazio = não apaga nada. Ver o comentário
    # de lá.
    #
    # É O ÚNICO INTERRUPTOR DO DESCARTE: a flag `deletar_lixo` ("Jogar o lixo da
    # HH fora antes de vender") saiu em 25/10/2026, decisão do usuário -- o bot
    # sempre joga fora o que estiver marcado; quem não quer apagar não marca
    # nada. Chave velha no `config.json` é ignorada por `_filtra`.
    #
    # A PASTA É SÓ DA HH. A lista global (`deletar/`) serve o APP e a BC: o que
    # é lixo numa cave é mercadoria na outra, e uma lista só apagaria em todo
    # lugar. Ver `bot/deletador.PASTA_DO_LIXO_DA_HH`.
    apagaveis: list[str] = field(default_factory=list)
    # Cores que esta lista apaga (0 branco, 1 verde, 2 azul): `core/raridade_do_item`.
    cores_apagaveis: list[int] = field(default_factory=lambda: list(CORES_APAGAVEIS))
    # Intervalo entre duas teclas da rotação de ataque.
    attack_delay: float = 0.5
    # Rede de segurança contra a flag de combate presa em ligado.
    max_fight_seconds: int = 300
    aoe_until_mana_pct: int = 30
    # A CURA ENTRE OS BOSSES (usuário, 25/10/2026): depois de cada ponto, antes
    # de montar, vida abaixo de `cura_abaixo_pct` cura até `cura_ate_pct`.
    # `cura_abaixo_pct = 0` desliga. Só entre bosses -- a da entrada é
    # `potions.hp_pct`. Ver `bot/hh/cura_entre_bosses.py`.
    cura_abaixo_pct: int = 30
    cura_ate_pct: int = 80
    limpar_entre_bosses: bool = False   # apaga `apagaveis` entre bosses: `hh/manutencao.limpar_entre_bosses`
    # Poções de HP usadas e ainda não repostas (`hh/vendedor.repor_pocoes`).
    pocoes_usadas: int = 0
    # Comprar poção de HP na HH após a venda (`hh/vendedor.repor_pocoes`).
    repor_pocoes: bool = True
    # Quantas poções manter na bolsa; 0 = repõe as usadas (`_lotes_a_comprar`).
    pocoes_manter: int = 0
    # `limpar_mobs_a_cada` SAIU (25/10/2026, decisão do usuário): a HH anda
    # sempre montada até o boss, e montado não se para para limpar.
    route: HHRoute = field(default_factory=HHRoute)
    vendor: HHVendor = field(default_factory=HHVendor)


# ---------------------------------------------------------------------------
# PCP -- Purple Cloud Palace
# ---------------------------------------------------------------------------

@dataclass
class PCPConfig:
    """SÓ o que é específico da Purple Cloud Palace e NÃO tem equivalente.

    Decisão do usuário (15/10/2026): o PCP é um ecossistema irmão de BC e HH e
    usa o que a conta já tem -- teclas, atalhos, poções, Fada, time, venda,
    reviver. Por isso este bloco é curto de propósito. Cada campo abaixo existe
    porque o Raaski tem a opção e o BlazesBot não tem onde guardá-la; os
    números são os do Raaski (`docs/decisoes/pcp.md`), a medir.

    OS NÚMEROS DE COMBATE (intervalo entre skills, mana do AoE, prazo da luta,
    skill de velocidade) NÃO MORAM AQUI: `AccountSettings.cave("pcp")` devolve o
    bloco do BC. Não são do PCP -- são do jogo --, e um segundo lugar para
    editá-los é o defeito de 03/09/2026 (a tela gravava um bloco e o motor lia
    outro) esperando para voltar.
    """

    # TETO de cada fase de limpeza, em segundos. A fase 2 começa em 80 s (6 dos
    # 7 perfis reais do Raaski; o padrão da tela dele é 50). Dono do número:
    # `mapa_pcp.TEMPO_LIMPEZA_*` lê DAQUI.
    fase1_segundos: int = 90
    fase2_segundos: int = 80
    # Pacote de Courage e Teleport Stone (este para o correio).
    usar_pacote_de_coragem: bool = False
    usar_pedra_de_teleporte: bool = False
    # O líder liga a distribuição "Golden" (dados) antes de entrar.
    distribuicao_dourada: bool = False
    # Os itens em que o personagem ROLA o dado: nomes de arquivo da pasta
    # `data/templates/loot_pcp/`, marcados na janela de itens do Deletar (3ª
    # lista, "pcp"). TODO O RESTO É ABANDONADO -- o que não está marcado e o que
    # nem está na pasta --, então não há segunda lista: a `lista_abandono` da
    # etapa anterior saiu (22/10/2026) e o `_filtra` a descarta ao ler. Vazia =
    # a conta NÃO age na janela de dado (a Fada e a conta nova não abandonam
    # tudo por engano). Dono do dado: `web_lixo.LISTAS["pcp"]`.
    lista_dado: list[str] = field(default_factory=list)
    # Correio (a ÚLTIMA etapa): manda para `correio_destinatario` os itens de
    # `correio_lista` com `correio_limite` ou mais na bolsa, ou 1 após
    # `correio_a_cada_min` min. A lista é a marcação "Correio" dos itens de Dado
    # na janela de itens (3ª lista); só vale o que também é Dado.
    correio_ligado: bool = False
    correio_destinatario: str = ""
    correio_limite: int = 4
    correio_a_cada_min: int = 180
    correio_lista: list[str] = field(default_factory=list)
    # Poção de MANA em batalha: o BlazesBot não tem nenhuma. Decisão do usuário
    # (15/10/2026): fica SÓ aqui, sem tocar BC/HH. Tecla vazia = não usa.
    tecla_pocao_de_mana: str = ""
    mana_em_batalha_pct: int = 30
    # HP de batalha PRÓPRIO do PCP (como o Raaski: 30; o global 15 é do BC).
    # Só vale com `pcp_farm`: `Account.limiar_de_hp_em_batalha`.
    hp_batalha_pct: int = 30
    teleport_stone_usada_em: float = 0.0


# ---------------------------------------------------------------------------
# Hollow -- Hollow Demon Ghost, LW e quest de Super Skill
# ---------------------------------------------------------------------------

@dataclass
class HollowConfig:
    """As opções do `HollowPanel` do FaustoBot (`Shell/Caves.cs`), mais o progresso.

    O time NÃO mora aqui: é `settings.app.time_logins`, a mesma tela do APP e do
    PCP (`bot/hollow/time_hollow.py`). Os números de combate são os do BC
    (`AccountSettings.cave("hollow")`).
    """

    hollow_run: bool = False
    hollow_run_times: int = 1
    lw_run: bool = False
    super_skill_quest: bool = False
    exchange_sb: bool = False
    fairy_heal_only: bool = False
    # Fada híbrida no chefe: ataca e cura quem cair abaixo da barra (em %; padrão NÃO medido).
    fairy_hybrid: bool = False
    fairy_hybrid_heal_below_hp: int = 70
    weak_char: bool = False
    conta_fraca: bool = False   # nunca vai na frente na rota (`hollow/andador.na_fila`)
    kite_mode: bool = False
    start_bc: bool = False
    # Em %. O 1 é o padrão do controle do FaustoBot (`Forms.Pot`).
    use_hp_potion: int = 1
    use_mana_potion: int = 1
    use_bp_hp: int = 1
    use_bp_mana: int = 1
    hollow_safe_hp: int = 100
    # As poções de mana não têm tecla global. Vazio = não aperta.
    tecla_mana: str = ""
    tecla_mana_em_batalha: str = ""
    # Com alguma preenchida, substitui `keys.attack_skills` inteira no Hollow.
    ataques: list[str] = field(default_factory=lambda: [""] * 4)
    usar_aoe: bool = True
    aoe_ate_mana: int = 1   # % de mana abaixo da qual o AoE sai (usuário, 29/11/2026)
    # Pega e entrega as quests (Hollow, LW, Super Skill). Desligado = a conta é
    # AJUDANTE: faz as runs e a cave do LW com o time, sem nenhuma quest.
    pegar_quests: bool = True
    # O progresso, gravado pela rotina. A tela nunca escreve: `web_hollow.PROGRESSO`.
    current_state: int = 0
    current_run: int = 0
    should_deliver_quest: bool = False
    # RESERVA do dia local AAAA-MM-DD (`bot/quests_do_dia`): entregas do Hollow (3x) e o dia do LW e da Super Skill (1x).
    quests_feitas_hoje: int = 0
    quests_feitas_data: str = ""
    lw_feito_data: str = ""
    ss_feito_data: str = ""

    def zerar_progresso(self) -> None:
        """`ResetHollowFile`: a quest a entregar continua, como no FaustoBot."""
        self.current_state = 0
        self.current_run = 0


# ---------------------------------------------------------------------------
# Personagem
# ---------------------------------------------------------------------------

@dataclass
class AccountSettings:
    """Configuração do personagem.

    Note que NÃO existe seleção de classe. A ideia inicial de filtrar campos por
    classe atrapalhava mais que ajudava: o Wizard, por exemplo, se cura com a
    Super Skill, então esconder "cura" para quem não é Fairy tirava justamente a
    opção mais útil dele. Todos os campos ficam disponíveis e quem configura
    decide o que usa.
    """

    mount_speed_pct: int = DEFAULT_MOUNT_SPEED
    keys: KeyBinds = field(default_factory=KeyBinds)
    pet: PetConfig = field(default_factory=PetConfig)
    potions: PotionConfig = field(default_factory=PotionConfig)
    app: AppConfig = field(default_factory=AppConfig)
    bc: BCConfig = field(default_factory=BCConfig)
    hh: HHConfig = field(default_factory=HHConfig)
    pcp: PCPConfig = field(default_factory=PCPConfig)
    hollow: HollowConfig = field(default_factory=HollowConfig)
    cwc: CwcConfig = field(default_factory=CwcConfig)
    # A FADA LIVRE (01/12/2026): função própria da Fairy, `core/opcoes_da_fada_livre.py`.
    fada_livre: FadaLivreConfig = field(default_factory=FadaLivreConfig)
    damage: opcoes_do_damage.DamageConfig = field(default_factory=opcoes_do_damage.DamageConfig)
    # A CONTA DE RESET É DO PERSONAGEM, E NÃO DA CAVE: o reseter é UM por conta
    # logada, e no modo fada da HH é ele que entra junto para curar.
    #
    # Vazio = não usa reset de time; preenchido, o bot convida esse nick antes
    # de cada entrada, nas duas caves. LISTA FECHADA na interface --
    # reseter tem de ser conta cadastrada aqui, porque é isso que permite ao bot
    # perceber que ela caiu e SEGURAR a entrada em vez de perder a run.
    #
    # Era um campo por cave, e os três estados impossíveis que isso criava estão
    # em `docs/decisoes/reset-de-time.md`, Decisão 8.
    reset_nick: str = ""
    # Catar o loot do chão na mão, para a conta cujo pet NÃO tem a skill de
    # auto pick.
    #
    # POR CONTA e não global, e isso é o ponto: o usuário tem contas com o pet
    # certo e contas sem ele. Um interruptor global obrigaria a escolha errada
    # para metade delas. Ver `core/catador.py`.
    usar_catador: bool = False

    # -- derivados ---------------------------------------------------------

    @property
    def mount_multiplier(self) -> float:
        return mount_multiplier(self.mount_speed_pct)

    @property
    def time_factor(self) -> float:
        return travel_time_factor(self.mount_speed_pct)

    @property
    def use_aoe(self) -> bool:
        """AoE é usado se, e somente se, houver tecla definida para ele."""
        return self.keys.has_aoe

    # Atalhos para o código do bot não precisar navegar a árvore inteira.
    def cave(self, nome: str) -> BCConfig | HHConfig:
        """A configuração da cave que está rodando.

        =================================================================
        POR QUE ISTO EXISTE
        =================================================================

        Os motores compartilhados (`bot/combate.py`, `bot/velocidade.py`) leem
        números que são DA CAVE: intervalo entre skills, limite de mana para o
        AoE, prazo da luta, skill de velocidade. Eles nasceram no BC e liam
        `settings.bc` direto.

        Com a HH, isso virou defeito silencioso: as duas interfaces GRAVAVAM
        `settings.hh.attack_delay` e o bot lia `settings.bc.attack_delay`. Medido
        em 03/09/2026 na conta do usuário -- ele pôs 0,1 s na HH e o bot atacava
        com os 0,5 s do BC. O campo existia, a tela mostrava, o disco guardava, e
        ninguém lia.

        `BCConfig` e `HHConfig` têm os MESMOS nomes para esses quatro campos, de
        propósito: assim quem lê pergunta pela cave e não precisa saber qual é.

        Nome desconhecido devolve a do BC -- é o comportamento de antes, e é a
        direção segura: a alternativa seria o motor rodar sem número nenhum.
        O PCP e o Hollow caem aqui DE PROPÓSITO: usam os números de combate do
        BC, e `PCPConfig`/`HollowConfig` só guardam o que é específico deles.
        """
        return self.hh if nome == CAVE_HH else self.bc

    @property
    def route(self) -> BCRoute:
        return self.bc.route

    @property
    def vendor(self) -> BCVendor:
        return self.bc.vendor

    def validate(self) -> list[str]:
        problemas = list(self.keys.validate())
        if self.mount_speed_pct not in MOUNT_SPEEDS:
            problemas.append(
                f"Velocidade de montaria inválida: {self.mount_speed_pct}%."
            )
        # Modo APP ligado sem tecla nenhuma não tem o que enviar: o executor
        # ficaria girando sem apertar nada.
        if self.app.enabled and not self.app.passos_ativos:
            problemas.append(
                "Modo APP está ligado mas nenhuma linha tem tecla. Preencha ao "
                "menos uma, ou desligue o modo."
            )
        # AS DUAS CAVES: a HH vende pelo slot DELA desde 09/09/2026 (§28).
        for cave, venda in (("BC", self.bc.vendor), ("HH", self.hh.vendor)):
            if not (1 <= venda.sell_start_slot <= ULTIMO_SLOT_DE_VENDA):
                problemas.append(
                    f"Slot inicial de venda da {cave} deve estar entre 1 e "
                    f"{ULTIMO_SLOT_DE_VENDA}.")
            if venda.runs_before_selling < 1:
                problemas.append(
                    f"Runs antes de vender da {cave} deve ser pelo menos 1.")
        if not (0 < self.potions.hp_pct < 100):
            problemas.append("Limiar de poção de HP deve estar entre 1 e 99.")
        # "safe" continua sendo aceito na LEITURA para não reprovar config antigo,
        # mas não muda nada: o caminho dele está desligado no código e a opção
        # saiu da janela. Ver o comentário em `BCRoute.mode`.
        if self.bc.route.mode not in ("standard", "safe"):
            problemas.append(f"Modo de rota inválido: '{self.bc.route.mode}'.")
        if not (PET_FEED_MINUTOS_MIN <= self.pet.feed_every_minutes
                <= PET_FEED_MINUTOS_MAX):
            problemas.append(
                "Intervalo de comida de pet deve estar entre "
                f"{PET_FEED_MINUTOS_MIN} e {PET_FEED_MINUTOS_MAX} minutos.")
        # A TECLA DA LISTA DE AMIGOS SAIU DAQUI, e a mudança é de ALCANCE, não
        # de rigor: ela continua obrigatória para quem usa reset de time, mas
        # agora reprova SÓ O BC DAQUELA CONTA, em `BotConfig.problema_do_reset`.
        # Aqui dentro ela derrubava a execução inteira -- uma conta mal
        # configurada e nenhuma das outras subia.
        return problemas


# ---------------------------------------------------------------------------
# Conta
# ---------------------------------------------------------------------------

@dataclass
class Account:
    """Uma conta do jogo, com a configuração do personagem dela.

    Login e relogin automático são padrão para toda conta ativa. O que se liga
    por conta é o farm da cave -- e pode ser ligado ou desligado com o bot
    rodando, porque o supervisor consulta este campo a cada ciclo.
    """

    login: str = ""
    password_enc: str = ""
    position: str = "Center"           # Left | Center | Right
    server: str = "Light in the Darkness"
    enabled: bool = True
    bc_farm: bool = False
    # Farmar a HH (Black Wind Camp Dungeon) nesta conta.
    #
    # SEPARADA do `bc_farm` de propósito: são duas caves, e ligar as duas
    # na mesma conta não é "farmar mais" -- é duas rotinas disputando o
    # teclado. O supervisor consulta as duas e a HH tem precedência, para a
    # escolha ser previsível em vez de depender de qual laço chegou antes.
    hh_farm: bool = False
    # Farmar o PCP (Purple Cloud Palace) nesta conta. Quarta função, também
    # mutuamente exclusiva (`BotConfig.definir_funcao_da_conta`).
    pcp_farm: bool = False
    # Farmar o Hollow nesta conta. Quinta função, também exclusiva.
    hollow_farm: bool = False
    cwc_farm: bool = False
    # NICK DO PERSONAGEM desta conta. É a chave de reconhecimento da janela.
    #
    # O bot batiza a janela do jogo com o nick e guarda o nick aqui, no
    # config.json. Na execução seguinte ele varre os clientes abertos, acha o
    # que tem este personagem e reassume o controle -- sem abrir cliente novo e
    # sem voltar para a fila de login, que em dia cheio passa de três horas.
    #
    # Pode ser preenchido à mão na edição da conta. O bot SOBRESCREVE com o que
    # ler da memória a cada login, então trocar de personagem se corrige sozinho.
    last_char_name: str = ""
    # A CLASSE do personagem, lida da memória a cada chegada ao mundo (0 = ainda
    # não lida). Só mostra; quem diz se a conta cura é `fada`. `core/identidade.py`.
    classe: int = 0
    # PINO DA JANELA desta conta (hwnd, pid) — INTERNO, não aparece em nenhuma
    # interface. É a âncora para reconhecer a MESMA janela do jogo na próxima
    # execução, inclusive no MEIO do login, quando nem nick nem título
    # identificam a conta. O Windows recicla valores de hwnd, então o par é
    # sempre validado antes de usar (ver `_validar_hwnd_salvo` no supervisor) e
    # é apagado quando a janela morre ou passa a ser de outra conta. Por ser
    # serial, só existe no config.json — o usuário não o vê em tela nenhuma.
    last_hwnd: int = 0
    last_pid: int = 0
    # ONDE A JANELA DO JOGO FICA NA TELA (canto superior esquerdo, coordenada
    # do Windows -- com dois monitores ela já diz qual). Gravada pelo botão
    # "Salvar posições" e restaurada a cada abertura: `bot/posicao_da_janela.py`.
    janela_x: int | None = None
    janela_y: int | None = None
    # IDENTIDADE ESTÁVEL DESTA CONTA -- INTERNA, não aparece em interface nenhuma
    # (mesma categoria de `last_hwnd`/`last_pid`).
    #
    # A web endereçava toda escrita pelo ÍNDICE da conta na lista, e isso valia
    # enquanto a lista não podia ser reordenada: `_conta()` documentava a
    # premissa ("o índice é estável enquanto o editor está aberto"). Arrastar
    # linha para reordenar QUEBRA essa premissa por construção, e a falha não é
    # cosmética: com a ordem do disco diferente da ordem da tela, um
    # `definir_senha` grava a senha NA CONTA ERRADA -- login quebrado e senha
    # certa perdida, sem desfazer.
    #
    # O `uid` acerta a conta mesmo com a lista mudando por baixo -- o cenário
    # em que recarregar a tabela depois do arraste não protege.
    #
    # Vazio no dataclass e preenchido por `garantir_uid()`: conta de
    # `config.json` antigo recebe o dela na leitura, e o valor NUNCA muda depois.
    uid: str = ""
    # RÓTULO DE ORGANIZAÇÃO, escolhido pelo usuário. NÃO É TIME.
    #
    # Não representa nada para o bot: serve para ele agrupar as contas na tabela
    # como quiser. Time do APP continua sendo `AppConfig.time_logins` (por
    # LOGIN, no líder) e party do BC continua sendo `reset_nick` --
    # `docs/INVARIANTES.md` proíbe derivar qualquer um dos dois da tela.
    #
    # Os grupos existentes são os valores distintos deste campo, na ordem em que
    # aparecem na lista de contas: assim a ordem dos grupos também sai do array e
    # continua havendo UMA fonte de verdade sobre ordem.
    grupo: str = ""
    settings: AccountSettings = field(default_factory=AccountSettings)

    def garantir_uid(self) -> str:
        """Preenche o `uid` se ele não existe, e devolve o valor final.

        Idempotente de propósito: é chamada na leitura do arquivo, na criação da
        conta e antes de qualquer resposta que enderece contas. Trocar um `uid`
        já gravado apontaria as escritas em voo para outra conta.

        NORMALIZA PARA `str`, e isso não é zelo: o `config.json` é editado à mão
        (o usuário duplica conta copiando bloco), e um `uid` que chegasse como
        NÚMERO ficaria `int` aqui enquanto as buscas comparam com texto -- a
        conta existiria e nenhuma escrita a encontraria.
        """
        atual = self.uid
        if not isinstance(atual, str):
            atual = "" if atual is None else str(atual)
        self.uid = atual.strip() or uuid.uuid4().hex
        return self.uid

    @property
    def farms(self) -> bool:
        """Esta conta farma ALGUMA cave? Vale para as duas.

        =================================================================
        NÃO USE ISTO PARA DIZER "O BC ESTÁ LIGADO"
        =================================================================

        Era o que ela significava quando existia uma cave só, e alargar o
        significado sem revisar quem lê vazou estado da HH para o BC em
        02/09/2026: o resumo do supervisor publicava `farms` no campo `farm`, a
        ponte web repassava, e o espelho ao vivo MARCAVA a caixa do BC quando o
        usuário ligava a HH.

        A pergunta certa aqui é a de ELEGIBILIDADE -- "esta conta está ocupada
        farmando?" --, e é para isso que ela serve: validar a conta de reset,
        recusar uma conta de farm como seguidora do time do APP, cobrar a
        configuração de quem vai farmar.

        Quem quer saber de UMA cave lê `bc_farm` ou `hh_farm` direto. Travado
        por `tests/test_hh_nao_vaza_para_o_bc.py`.
        """
        return bool(self.bc_farm or self.hh_farm or self.pcp_farm or self.hollow_farm or self.cwc_farm)

    @property
    def cave_ligada(self) -> str:
        """QUAL cave está ligada: `"hh"`, `"pcp"`, `"hollow"`, `"bc"` ou `""`.

        A ORDEM É A DO DESPACHO (`AccountSupervisor._operate`): marcar as duas
        roda a HH. Ter a mesma precedência escrita em dois lugares seria ter
        duas respostas possíveis para "o que vai rodar" -- então quem responde é
        esta propriedade, e o supervisor a usa.
        """
        return next((c for c in CAVES if getattr(self, f"{c}_farm")), "")

    def limiar_de_hp_em_batalha(self) -> int:
        """Limiar da poção de batalha: o PRÓPRIO do PCP, ou o global nas demais."""
        # `fada_do_pcp_agora`: marca de execução posta por `pcp/fada.rodar` (não é campo).
        if self.pcp_farm or getattr(self, "fada_do_pcp_agora", False):
            return int(self.settings.pcp.hp_batalha_pct)
        return int(self.settings.potions.battle_hp_pct)

    def remember_char_name(self, nome: str) -> bool:
        """Guarda o nick visto nesta conta. Devolve True se o valor MUDOU.

        O retorno é o gatilho de gravação: só vale escrever o config.json quando
        há novidade, e o login acontece muitas vezes por sessão.

        Nome vazio nunca apaga o que já está guardado -- a leitura da memória
        falha legitimamente enquanto o mundo carrega, e apagar o nick nesse
        instante destruiria justamente a pista que evita a fila.
        """
        nome = (nome or "").strip()
        if not nome or nome == self.last_char_name:
            return False
        self.last_char_name = nome
        return True

    def remember_window(self, hwnd: int, pid: int) -> bool:
        """Guarda o pino (hwnd, pid) da janela desta conta.

        Devolve True se o par MUDOU — é o gatilho de gravação, como
        `remember_char_name` (o login acontece muitas vezes por sessão, e
        gravar à toa reescreve o config.json). Valores não-positivos nunca
        apagam: um hwnd pode ser lido como 0 legitimamente, e apagar nesse
        instante destruiria a âncora que evita a fila.
        """
        hwnd = int(hwnd or 0)
        pid = int(pid or 0)
        if hwnd <= 0 or pid <= 0:
            return False
        if hwnd == self.last_hwnd and pid == self.last_pid:
            return False
        self.last_hwnd = hwnd
        self.last_pid = pid
        return True

    def forget_window(self) -> bool:
        """Apaga o pino (hwnd, pid). Devolve True se havia algo a apagar.

        Diferente de `remember_window`: este é o caminho EXPLÍCITO de remoção,
        usado quando a janela morreu ou passou a ser de outra conta. Aí sim se
        persiste o apagamento, para a âncora não ficar apontando para nada.
        """
        if not self.last_hwnd and not self.last_pid:
            return False
        self.last_hwnd = 0
        self.last_pid = 0
        return True

    def set_password(self, texto: str) -> None:
        self.password_enc = encrypt(texto)

    def get_password(self) -> str:
        return decrypt(self.password_enc)

    def validate(self) -> list[str]:
        problemas: list[str] = []
        if not self.password_enc:
            problemas.append(f"Conta '{self.login}': senha vazia.")
        if self.position not in ("Left", "Center", "Right"):
            problemas.append(f"Conta '{self.login}': posição inválida.")
        # Só cobra a configuração de farm de quem vai farmar.
        if self.farms:
            problemas += [f"Conta '{self.login}': {p}"
                          for p in self.settings.validate()]
        return problemas


# ---------------------------------------------------------------------------
# Máquina
# ---------------------------------------------------------------------------

def coordenada_ou_none(valor: Any) -> int | None:
    """Um inteiro de coordenada, ou `None` (vazio, texto inválido)."""
    if valor is None or str(valor).strip() == "":
        return None
    try:
        return int(float(str(valor).strip()))
    except (ValueError, OverflowError):   # "abc", "nan"; "inf", "1e999"
        return None


def pasta_do_jogo(caminho: str) -> str:
    """A pasta do jogo a partir do que o usuário deu: a pasta, ou um arquivo
    dela (o `Client.bat` da config antiga, o `client.exe`)."""
    texto = str(caminho).strip().strip('"')
    if not texto:
        return ""
    p = Path(texto)
    return str(p.parent) if p.suffix.lower() in (".bat", ".exe") else str(p)


def _funcoes_da_conta(conta: Account) -> tuple[tuple[str, bool], ...]:
    """As funções exclusivas e se cada uma está ligada, na precedência LEGADA."""
    st = conta.settings
    return (("app", st.app.enabled), ("fada_livre", st.fada_livre.enabled),
            ("damage", st.damage.enabled), ("hh", conta.hh_farm), ("pcp", conta.pcp_farm),
            ("hollow", conta.hollow_farm), ("cwc", conta.cwc_farm), ("bc", conta.bc_farm))


@dataclass
class BotConfig:
    """Configuração da máquina. Nada aqui é específico de personagem."""

    version: int = CONFIG_VERSION
    # A PASTA do jogo, não mais o `Client.bat` (07/10/2026): o bot abre o
    # client.exe ele mesmo -- ver `supervisor.LANCAR_PELO_CLIENT_BAT`. Config
    # antiga com `client_bat` migra para a pasta dele em `from_dict`.
    pasta_do_jogo: str = r"C:\Program Files (x86)\TalismanOnline"
    # `max_clients` FOI APOSENTADO em 26/08/2026, e o campo saiu de vez em vez
    # de virar interruptor: ele não guardava um caminho de código, guardava um
    # TETO, e teto órfão num `config.json` antigo continuaria cortando contas sem
    # nenhuma tela para desfazer. Quem manda é `enabled_accounts()`: roda quantas
    # contas o usuário marcar como ativas. A chave sai da lista de `from_dict`,
    # então arquivo velho com ela é simplesmente ignorado.
    # `launch_delay` e `resolution` SAÍRAM em 06/10/2026 (pedido do usuário):
    # a espera depois de abrir o cliente PERGUNTA ao título e à tela desde
    # 13/10/2026 (`supervisor._esperar_o_jogo_carregar` e
    # `LoginStateDetector.esperar_a_primeira_tela`), sem espera cega,
    # e a resolução é lida do jogo a cada janela (`core/resolucao.py`). Saíram
    # da lista de `from_dict`, então `config.json` velho com elas é ignorado.
    dc_confirm_seconds: int = 10
    # TETO do backoff entre tentativas de sessão. A escada é 1, 2, 4, 8... até
    # aqui, e ela ZERA quando um login conclui -- só cresce em falhas
    # CONSECUTIVAS, nove delas para chegar ao teto.
    #
    # 300 -> 120 em 22/09/2026, decisão do usuário: *"quanto mais tentativas
    # melhor, e ficar parado pode perder uma janela importante de entrar no
    # servidor"*. O backoff continua existindo porque o caso que ele protege é
    # real -- cliente que abre quebrado faria o bot relançar em laço fechado,
    # e cada tentativa recusada é registrada NO SERVIDOR (é o mesmo motivo de
    # `MAX_CREDENTIAL_ERRORS`). O que mudou é o preço do pior caso: a janela
    # perdida cai de 5 min para 2.
    #
    # O caso que motivou a conversa -- servidor fora do ar -- já não passa por
    # aqui: `ESPERA_PELO_SERVIDOR_FORA_DO_AR` renova o relógio das telas e o
    # ciclo tenta a cada 30 s, sem virar `LoginError`.
    relogin_backoff_cap: int = 2
    minimize_clients: bool = False
    # Aproveitar um cliente qualquer parado na tela de login.
    #
    # Desligado por padrão de propósito. Reconhecer uma janela COMO SENDO desta
    # conta (pelo personagem na memória ou pelo título) é seguro e sempre vale.
    # Já pegar um cliente "livre" é surpreendente: com várias contas subindo ao
    # mesmo tempo, uma podia adotar o cliente que a outra acabou de abrir, e o
    # resultado era o bot não abrir a janela que devia ou abrir várias.
    reuse_login_screen_clients: bool = False
    # 60 fps em todos os clientes (`core/fps_do_cliente`), o "Enable 60fps on
    # Login" do RaaskiBot. Pedido do usuário, 14/10/2026. Desligado por padrão:
    # todo `docs/TEMPOS.md` foi medido com o cliente a ~33 fps.
    fps_60: bool = False
    # 60 fps também com a janela em SEGUNDO PLANO (`fps_do_cliente.aplicar_fundo`).
    # Pedido do usuário, 14/10/2026; custo medido no módulo. Caixa própria.
    fps_60_fundo: bool = False
    # O horário de 30 FPS (usuário, 15/11/2026): de `fps_30_inicio` a
    # `fps_30_fim` (HH:MM, atravessa a meia-noite) todas as janelas a 30 fps;
    # fora, o de sempre. Quem aplica: `fps_do_cliente.iniciar_vigia`.
    fps_30_horario: bool = False
    fps_30_inicio: str = "22:00"
    fps_30_fim: str = "08:00"
    # Os 3 fixes do pet bug (`core/patch_do_cliente`), uma caixa cada, como o
    # "Pet Fix" do RaaskiBot. 1 e 2 ligados = o que o PetBug.exe sempre fez; o 3
    # nasce DESLIGADO (o porquê medido está no módulo, seção FIX 3).
    pet_fix_1: bool = True
    pet_fix_2: bool = True
    pet_fix_3: bool = False
    accounts: list[Account] = field(default_factory=list)
    # Idioma da interface (não do jogo). Ver `blazesbot/core/i18n.py`.
    idioma: str = "pt-br"

    def __post_init__(self) -> None:
        # De onde esta configuração foi lida. NÃO é campo do dataclass de
        # propósito: não pertence ao JSON, e `asdict` só enxerga campos. Serve
        # para quem só tem o objeto em mãos (os supervisores) poder gravar de
        # volta no arquivo certo sem receber o caminho por parâmetro.
        self._source_path: Path | None = None

    def pet_fixes(self) -> set[str]:
        """Os sítios do pet bug ligados, para `patch_do_cliente.aplicar`."""
        from .core.patch_do_cliente import FIX_1, FIX_2, FIX_3

        return {nome for nome, ligado in ((FIX_1, self.pet_fix_1),
                                          (FIX_2, self.pet_fix_2),
                                          (FIX_3, self.pet_fix_3)) if ligado}

    def enabled_accounts(self) -> list[Account]:
        return [a for a in self.accounts if a.enabled and a.login]

    def farming_accounts(self) -> list[Account]:
        return [a for a in self.enabled_accounts() if a.farms]

    def reset_accounts(self) -> list[Account]:
        """Contas ativas que podem ser reseter: sem farm de cave e sem modo APP.

        É a lista que a interface oferece no seletor de reseter -- o
        campo deixou de ser texto livre justamente para que o nick escolhido
        seja sempre uma conta que este bot controla e, portanto, consegue
        observar. Ver `problema_do_reset`.
        """
        return [a for a in self.enabled_accounts()
                if not a.farms and not a.settings.app.enabled
                and not a.settings.fada_livre.enabled and not a.settings.damage.enabled]

    def e_conta_de_reset(self, conta: Account) -> bool:
        """Alguma conta ativa escolheu esta como reset? Então ela aceita convites.

        Era a marca `accept_team_invites`, por conta, e trocar de reseter pedia
        marcar uma e desmarcar a outra (usuário, 01/11/2026: "posso trocar a
        vontade a conta reset sem precisar ficar ativando uma flag"). Consultado a
        cada volta do supervisor: vale na hora em que a escolha muda.
        """
        return bool(self.accounts_reset_by(conta))

    def reordenar_contas(self, uids: list[str]) -> bool:
        """Reordena `accounts` conforme a sequência de `uids`. `True` se mudou.

        A ORDEM DAS CONTAS É A ORDEM DO ARRAY -- não existe campo de ordem, e não
        pode existir: seriam duas fontes de verdade para a mesma coisa, com a
        pergunta sem resposta "se discordarem, quem manda?". Reordenar é
        reordenar a lista, e `save()` grava.

        TOLERANTE POR DESENHO, e cada tolerância conserta um estrago possível:

        - uid desconhecido é IGNORADO (a tela pode estar defasada de outra
          interface que removeu uma conta);
        - conta que a tela NÃO citou vai para o fim, na ordem relativa que já
          tinha -- nunca é descartada. Perder uma conta aqui é perder a senha
          cifrada dela;
        - `uids` repetido só vale na primeira aparição.

        O resultado tem SEMPRE o mesmo conjunto de contas de antes; só a ordem
        muda. É isso que `test_reordenar_nao_perde_conta` trava.
        """
        # PRIMEIRA APARIÇÃO GANHA, e a marca de "já colocada" é por IDENTIDADE
        # DE OBJETO (`id()`), não por `uid`.
        #
        # Conserta uma PERDA DE CONTA achada na revisão: com duas contas
        # carregando o mesmo uid (`config.json` editado à mão), um índice por uid
        # guardaria só a última, a primeira seria marcada como "usada" pelo uid
        # alheio e sumiria do resultado -- levando a senha cifrada dela. Objeto é
        # único mesmo quando o uid não é. Também alinha com `conta_por_uid`, que
        # devolve a PRIMEIRA: as duas concordam sobre quem um uid repetido
        # endereça.
        por_uid: dict[str, Account] = {}
        for conta in self.accounts:
            por_uid.setdefault(conta.garantir_uid(), conta)

        nova: list[Account] = []
        colocados: set[int] = set()
        for uid in uids:
            conta = por_uid.get(str(uid or "").strip())
            if conta is None or id(conta) in colocados:
                continue
            colocados.add(id(conta))
            nova.append(conta)
        # As não citadas mantêm a ordem relativa original.
        nova.extend(c for c in self.accounts if id(c) not in colocados)

        if len(nova) != len(self.accounts):
            # Rede de segurança: preferir NÃO reordenar a gravar uma lista
            # menor. Perder conta aqui é perder senha cifrada, sem desfazer.
            raise RuntimeError("reordenação perderia conta — ordem preservada")
        mudou = [id(c) for c in nova] != [id(c) for c in self.accounts]
        self.accounts = nova
        return mudou

    def funcao_ativa_da_conta(self, conta: Account) -> str:
        """Qual das funções está ligada: `"bc"`, `"hh"`, `"pcp"`, `"hollow"`, `"app"`, `"fada_livre"`, `"damage"` ou `""`.

        AS QUATRO SÃO MUTUAMENTE EXCLUSIVAS (06/09/2026, pedido do usuário): não
        existe conta rodando duas ao mesmo tempo, nem na tela nem no bot.

        Antes disto a exclusividade era uma PRECEDÊNCIA IMPLÍCITA no laço do
        supervisor -- ele testava `app.enabled` primeiro e dava `continue`, então
        com BC e APP marcados rodava o APP e o BC ficava "ligado e ignorado". A
        tela mostrava dois selos acesos para uma conta que fazia uma coisa só.

        Esta função é a LEITURA canônica. Quando o arquivo traz mais de uma
        marcada (config antigo, ou editado à mão), ela devolve a de maior
        precedência LEGADA -- a mesma que o supervisor já praticava, para o bot
        continuar fazendo o que fazia. Quem NORMALIZA o arquivo é
        `normalizar_funcoes_exclusivas`, na leitura.
        """
        return next((nome for nome, ligado in _funcoes_da_conta(conta) if ligado), "")

    def definir_funcao_da_conta(self, conta: Account, qual: str) -> str:
        """Liga UMA função e desliga as outras. `""` desliga todas.

        É o ÚNICO ponto de escrita das três: a interface chama aqui, e é
        isso que garante que nunca existam duas ligadas. Devolve o que ficou
        ativo, para quem chamou poder avisar a tela.
        """
        escolhida = str(qual or "").strip().lower()
        if escolhida and escolhida not in dict(_funcoes_da_conta(conta)):
            raise ValueError(f"função desconhecida: {qual!r}")
        conta.bc_farm = escolhida == "bc"
        conta.hh_farm = escolhida == "hh"
        conta.pcp_farm = escolhida == "pcp"
        conta.hollow_farm = escolhida == "hollow"
        conta.cwc_farm = escolhida == "cwc"
        conta.settings.app.enabled = escolhida == "app"
        conta.settings.fada_livre.enabled = escolhida == "fada_livre"
        conta.settings.damage.enabled = escolhida == "damage"
        return escolhida

    def normalizar_funcoes_exclusivas(self) -> list[str]:
        """Deixa no máximo UMA função ligada por conta. Devolve o que mudou.

        Roda na LEITURA do `config.json`: arquivo salvo por versão antiga (ou
        editado à mão) pode ter duas marcadas, e a partir de 06/09/2026 isso é
        configuração inválida -- não algo para o laço "resolver" em silêncio a
        cada ciclo.

        O critério é a precedência LEGADA (app > hh > bc), que é a que o
        supervisor já praticava: o bot continua fazendo exatamente o que fazia
        antes da regra, e só o estado gravado passa a dizer a verdade.
        """
        mudancas: list[str] = []
        for conta in self.accounts:
            ativas = [n for n, ligado in _funcoes_da_conta(conta) if ligado]
            if len(ativas) <= 1:
                continue
            fica = ativas[0]                      # precedência legada
            self.definir_funcao_da_conta(conta, fica)
            saiu = ", ".join(ativas[1:])
            mudancas.append(
                f"{conta.login or '(sem login)'}: {fica} mantida; "
                f"{saiu} desligada(s) por exclusividade")
        return mudancas

    def garantir_uids_unicos(self) -> None:
        """Todo `Account` com `uid` próprio, sem repetição. Idempotente.

        POR QUE ISTO EXISTE, e por que é chamado também na LEITURA DA TABELA e
        não só ao abrir o arquivo: a interface endereça conta por `uid`, então
        duas contas com o mesmo uid são indistinguíveis PARA ELA -- arrastar a
        segunda moveria a primeira, e uma escrita cairia na conta errada. A
        desduplicação por identidade de objeto em `reordenar_contas` impede
        PERDER conta, mas não resolve endereçar a certa; quem resolve é isto.

        Uid repetido é cenário real: o `config.json` é editado à mão e o usuário
        duplica conta copiando o bloco. Quem repete perde o valor e ganha outro
        -- o primeiro a aparecer mantém o dele, para não invalidar referências.
        """
        vistos: set[str] = set()
        for conta in self.accounts:
            conta.garantir_uid()          # normaliza o tipo antes de comparar
            if conta.uid in vistos:
                conta.uid = ""
            vistos.add(conta.garantir_uid())

    def conta_por_uid(self, uid: str) -> Account | None:
        """A conta com este `uid`, ou `None`. A busca das escritas da interface."""
        alvo = str(uid or "")
        if not alvo:
            return None
        for conta in self.accounts:
            if conta.garantir_uid() == alvo:
                return conta
        return None

    def lideres_do_time_do_app(self) -> dict[str, str]:
        """Mapa `login da seguidora -> login do líder EFETIVO`, numa passada.

        EFETIVO são três condições, e cada uma foi um defeito de tela:

        1. **APP LIGADO no líder** -- mesma exigência do supervisor para
           convocar (`_SupervisorDaConta._lider_do_time`). Montar o time é uma
           coisa; o time estar VALENDO é outra, e a lista sozinha não distingue.
        2. **Líder que segue outro NÃO lidera** -- a lista dele é ignorada
           enquanto ele é seguidor, então "segue A" seria mentira.
        3. **UMA passada** -- a tabela chamava `lider_do_time_do_app` uma vez
           por conta, O(n²) a cada leitura. Porquê: `docs/decisoes/time-do-app.md`.
        """
        # Quem é seguidor de alguém (por login, minúsculo -- o campo é livre).
        puxado_por: dict[str, str] = {}
        for conta in self.accounts:
            meu = (conta.login or "").strip().lower()
            if not meu or not conta.settings.app.enabled:
                continue
            for seguidor in conta.settings.app.time_logins:
                alvo = str(seguidor or "").strip().lower()
                if alvo and alvo != meu:
                    puxado_por.setdefault(alvo, conta.login)

        # Um líder que é, ele próprio, seguidor de outro não lidera ninguém.
        efetivo = {}
        for seguidor, lider in puxado_por.items():
            if (lider or "").strip().lower() in puxado_por:
                continue
            efetivo[seguidor] = lider
        return efetivo

    def lider_do_hollow(self, conta: Account, farm: str = "hollow_farm") -> Account | None:
        """A conta com a função Hollow (ou `farm`) que lista esta como membro, ou `None`."""
        eu = conta.login.strip().lower()
        for outra in self.accounts:
            if outra is not conta and getattr(outra, farm) and eu in (
                    str(x).strip().lower() for x in outra.settings.app.time_logins):
                return outra
        return None

    def lider_da_cave(self, conta: Account) -> Account | None:
        """A líder que puxa esta conta no Hollow ou na CWC: a tela mostra só "segue"."""
        return self.lider_do_hollow(conta) or self.lider_do_hollow(conta, "cwc_farm")

    def lider_do_time_do_app(self, login: str, ignorar: str = "") -> str:
        """Quem já puxa esta conta como seguidora do time do APP, ou "".

        `ignorar` é o login de um líder que NÃO conta na resposta -- e ele não é
        conveniência: a tela do editor pergunta isto sobre cada candidata para
        saber quais desabilitar, e sem ignorar a conta que está sendo editada a
        pergunta se responde sozinha. Os seguidores do próprio líder apareciam
        como "já no time de <ele mesmo>", desmarcados e travados: o usuário abria
        o time que ele montou e via um time vazio.

        UMA CONTA SÓ PODE SEGUIR UM LÍDER, e é esta pergunta que garante isso:
        a tela usa a resposta para desabilitar a conta na lista de outro líder,
        e o supervisor vai usá-la para saber que a própria lista dela deve ser
        ignorada enquanto ela for seguidora. Sem essa regra única, A pode
        liderar B enquanto B lidera A, e não existe resposta certa para "de quem
        é a macro".

        Varre TODAS as contas, inclusive as desativadas: uma conta desligada
        continua sendo a dona daquela vaga, e mostrar a vaga como livre faria o
        usuário montar um time que muda sozinho quando ele religar a outra.

        Ver `docs/decisoes/time-do-app.md`.
        """
        alvo = (login or "").strip()
        if not alvo:
            return ""
        dispensado = (ignorar or "").strip()
        achado = ""
        for conta in self.accounts:
            if conta.login == alvo or (dispensado and conta.login == dispensado):
                continue
            if alvo in conta.settings.app.time_logins:
                # EMPRÉSTIMO (29/11/2026): emprestada está em DUAS listas, a do
                # líder do APP e a da líder da Hollow; quem roda APP vence.
                if conta.settings.app.enabled:
                    return conta.login
                achado = achado or conta.login
        return achado

    def account_by_nick(self, nick: str) -> Account | None:
        """A conta cujo personagem é este nick, ou `None`.

        Varre TODAS as contas, inclusive as desativadas: a diferença entre
        "esta conta está desligada" e "este nick não existe" é o que separa um
        aviso preciso de um genérico. Quem filtra é quem pergunta.

        Nick único entre contas já é garantido por `validate()` -- duas contas
        com o mesmo nick disputariam a mesma janela, o que é um problema bem
        anterior a este.
        """
        alvo = (nick or "").strip().lower()
        if not alvo:
            return None
        for conta in self.accounts:
            if conta.last_char_name.strip().lower() == alvo:
                return conta
        return None

    def accounts_reset_by(self, reseter: Account) -> list[Account]:
        """Contas ATIVAS que dependem desta como reseter.

        É o que impede deletar ou desativar um reseter deixando outra conta
        órfã sem ninguém perceber. As interfaces perguntam isto ANTES de
        salvar: com a tela na mão, desfazer é um clique; descoberto três horas
        depois, no meio de uma run, o mesmo problema custa reconstruir todo o
        raciocínio.

        SÓ CONTAS ATIVAS. Uma conta desativada não roda, então ela não fica
        órfã de nada hoje -- e barrar a exclusão por causa dela seria criar
        trabalho para o usuário por um problema que não existe. Se ela for
        reativada depois, `problema_do_reset` a pega com a mensagem certa.
        """
        nick = reseter.last_char_name.strip().lower()
        if not nick:
            return []
        return [c for c in self.enabled_accounts()
                if c is not reseter
                and c.settings.reset_nick.strip().lower() == nick]

    def problema_do_reset(self, conta: Account) -> str | None:
        """Por que o reset de time desta conta NÃO pode funcionar. `None` = ok.

        =================================================================
        POR QUE ISTO NÃO ESTÁ EM `validate()`
        =================================================================

        `validate()` é tudo-ou-nada: o `BotManager.start()` recebe a lista de
        problemas e não sobe supervisor NENHUM. Para o reset de time isso é
        desproporcional -- uma conta apontando para um reseter que não existe
        não é motivo para as outras quatro ficarem fora do ar.

        O desfecho aqui é o VETO POR CONTA: ela loga, fica online, com relogin
        ativo, e só o BC dela não roda. É o mesmo desenho que a venda sem tecla
        de retorno já usa (`vendor.py`): desliga o `bc_farm` daquela conta,
        salva, e o checkbox desmarcando na interface É o aviso.

        =================================================================
        E POR QUE ELE É CONSULTADO EM DOIS MOMENTOS DIFERENTES
        =================================================================

        Na LARGADA, para não começar a farmar o que não vai dar certo. E COM O
        BOT RODANDO, no portão da entrada da cave -- porque é exatamente ali
        que a diferença entre "o reseter caiu" (espera, ele volta) e "o reseter
        não existe mais" (desliga o farm e avisa) precisa ser feita. Sem esta
        função a segunda pergunta não teria resposta e o bot esperaria para
        sempre por alguém que ele mesmo aposentou.
        """
        nick = conta.settings.reset_nick.strip()
        if not nick:
            return None                     # campo vazio = não usa reset

        if not conta.settings.keys.friend_list:
            return ("o reset de time precisa da tecla da lista de amigos, e "
                    "ela não tem tecla simples no jogo (System > Keys Setting)")

        reseter = self.account_by_nick(nick)
        if reseter is None:
            return (f"a conta de reset '{nick}' não é nenhuma conta deste bot. "
                    "O reseter precisa estar cadastrado aqui para o bot saber "
                    "quando ele cai")
        if reseter is conta:
            return f"'{nick}' é esta própria conta; ela não pode resetar a si mesma"
        if not reseter.enabled:
            return f"a conta de reset '{nick}' está desativada"
        if reseter.farms:
            return (f"a conta de reset '{nick}' está com farm de cave ligado. "
                    "Reseter fica parado esperando o convite; farmando, ele "
                    "não está na porta da cave na hora")
        if any(f.enabled for f in (reseter.settings.app, reseter.settings.fada_livre, reseter.settings.damage)):
            return (f"a conta de reset '{nick}' está em modo APP, Fada ou Damage, e nesse "
                    "modo ela nunca chega a aceitar convite nenhum")
        return None

    def caminho_do_client_exe(self) -> Path:
        return Path(self.pasta_do_jogo) / "client.exe"

    def validate(self) -> list[str]:
        problemas: list[str] = []
        if not self.caminho_do_client_exe().exists():
            problemas.append(f"client.exe não encontrado na pasta: {self.pasta_do_jogo}")
        if not self.enabled_accounts():
            problemas.append("Nenhuma conta ativa.")
        for conta in self.enabled_accounts():
            problemas += conta.validate()

        # No modo de macro individual, os seguidores também precisam ter ao
        # menos uma tecla configurada; a macro do líder não serve de fallback.
        por_login = {c.login: c for c in self.accounts if c.login}
        for lider in self.enabled_accounts():
            app = lider.settings.app
            if (not app.enabled or app.time_modo != "individual"
                    or not app.time_logins
                    or self.lider_do_time_do_app(lider.login)):
                continue
            for login in app.time_logins:
                seguidor = por_login.get(login)
                if (seguidor and seguidor.enabled
                        and not seguidor.settings.app.passos_ativos):
                    problemas.append(
                        f"O time APP de '{lider.login}' usa macros individuais, "
                        f"mas '{seguidor.login}' não tem nenhuma tecla na macro. "
                        "Configure e salve a macro dessa conta antes de iniciar."
                    )

        # Nick repetido faria DUAS contas disputarem a MESMA janela: o
        # reconhecimento é feito pelo nick, então dois iguais apontam para o
        # mesmo cliente -- e uma das contas nunca sairia do lugar. É o erro fácil
        # de cometer digitando o campo à mão.
        vistos: dict[str, str] = {}
        for conta in self.enabled_accounts():
            nick = conta.last_char_name.strip().lower()
            if not nick:
                continue
            if nick in vistos:
                problemas.append(
                    f"O nick '{conta.last_char_name}' está em duas contas "
                    f"('{vistos[nick]}' e '{conta.login}'). O nick identifica a "
                    "janela do jogo, então precisa ser único."
                )
            else:
                vistos[nick] = conta.login
        return problemas

    # -- persistência ------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def save(self, path: str | Path | None = None) -> Path:
        """Grava a configuração. Sem `path`, usa o arquivo de onde ela veio."""
        destino = Path(path) if path is not None else self.config_path
        destino.parent.mkdir(parents=True, exist_ok=True)
        # GRAVAÇÃO ATÔMICA: escreve ao lado e substitui de uma vez. A interface e
        # os supervisores gravam do mesmo objeto em threads diferentes; sem isso
        # uma escrita interrompida no meio deixaria o config.json pela metade, e
        # metade de config.json é senha cifrada perdida.
        with _LOCK_ARQUIVO:
            # A FOTOGRAFIA TAMBÉM É DENTRO DA TRAVA. Tirada fora, duas gravações
            # quase juntas podiam trocar de ordem: a que fotografou ANTES
            # escrevia DEPOIS, e a mudança mais nova sumia do arquivo.
            dados = self.to_dict()
            temporario = destino.with_name(destino.name + ".tmp")
            with temporario.open("w", encoding="utf-8") as fh:
                json.dump(dados, fh, indent=2, ensure_ascii=False)
            os.replace(temporario, destino)
        self._source_path = destino
        return destino

    @property
    def config_path(self) -> Path:
        """Arquivo desta configuração, mesmo que ela nunca tenha sido lida."""
        return self._source_path or DEFAULT_CONFIG_PATH

    @classmethod
    def load(cls, path: str | Path = DEFAULT_CONFIG_PATH) -> BotConfig:
        path = Path(path)
        if not path.exists():
            cfg = cls()
        else:
            with path.open(encoding="utf-8") as fh:
                cfg = cls.from_dict(json.load(fh))
        # Lembrar a origem é o que permite ao supervisor gravar o nick do
        # personagem sem conhecer o caminho do arquivo.
        cfg._source_path = path
        return cfg

    # -- reconstrução ------------------------------------------------------

    @staticmethod
    def _filtra(alvo, dados: dict) -> dict:
        return {k: v for k, v in dados.items() if k in alvo.__dataclass_fields__}

    @classmethod
    def _app_from_dict(cls, dados: dict) -> AppConfig:
        """Reconstrói a sequência do modo APP.

        A lista é sempre normalizada para `PASSOS_DO_APP` linhas: a interface
        mostra um número fixo de linhas, e um arquivo com mais ou menos que isso
        (gravado por outra versão) faria a tela e a configuração discordarem.

        O `enabled` POR LINHA de arquivos antigos é lido e respeitado uma última
        vez: a linha que estava desmarcada entra sem tecla. Sem isto, quem tinha
        linhas preenchidas mas desmarcadas veria todas elas passarem a rodar de
        uma vez só por causa da atualização -- uma mudança de comportamento que
        ninguém pediu.
        """
        app = AppConfig(
            enabled=bool(dados.get("enabled", False)),
            # LER TAMBÉM O QUE NÃO É `enabled`/`steps`. O campo estava sendo
            # GRAVADO certo no `config.json` e ignorado aqui, então voltava ao
            # default de 10 a cada vez que o bot abria -- o usuário configurava
            # e a configuração sumia. Todo campo novo do `AppConfig` precisa
            # entrar nesta linha; o dataclass sozinho não basta.
            apagar_lixo_a_cada=max(0, int(dados.get("apagar_lixo_a_cada", 10) or 0)),
            apagaveis=normalizar_modelos(dados.get("apagaveis")),
            cores_apagaveis=normalizar_cores(dados.get("cores_apagaveis")),
            espera_depois_do_tab_ms=max(
                MINIMO_DE_ESPERA_DO_APP_MS,
                int(dados.get("espera_depois_do_tab_ms", 1000) or 0)),
            travar_posicao=bool(dados.get("travar_posicao", True)),
            shuffle_apos_n_voltas=max(0, int(  # 0 = nunca; vazio = 30
                dados.get("shuffle_apos_n_voltas") if dados.get("shuffle_apos_n_voltas") not in (None, "") else 30)),
            time_logins=normalizar_time_logins(dados.get("time_logins")),
            time_modo=normalizar_time_modo(dados.get("time_modo")),
            fada=bool(dados.get("fada", False)),
            cura_pedir_pct=normalizar_pct(
                dados.get("cura_pedir_pct"), CURA_PEDIR_PCT_PADRAO),
            cura_parar_pct=normalizar_pct(dados.get("cura_parar_pct"), CURA_PARAR_PCT_PADRAO),
            pocao_batalha_pct=max(0, min(99, int(dados.get("pocao_batalha_pct") or 0))),
            cura_sem_parar=bool(dados.get("cura_sem_parar", False)),
            posicao_perfeita=bool(dados.get("posicao_perfeita", False)),
            mortes_para_parar=normalizar_mortes(dados.get("mortes_para_parar")),
            raio_do_perimetro=normalizar_raio(dados.get("raio_do_perimetro")),
            minimo_para_atacar=normalizar_minimo_para_atacar(
                dados.get("minimo_para_atacar")),
            derrubar_sozinho=bool(dados.get("derrubar_sozinho", False)),
            so_revidar_sem_fada=bool(dados.get("so_revidar_sem_fada", False)),
            _base_pos_x=int(dados.get("_base_pos_x", 0) or 0),
            _base_pos_y=int(dados.get("_base_pos_y", 0) or 0),
            _posicao_fixa_x=coordenada_ou_none(dados.get("_posicao_fixa_x")),
            _posicao_fixa_y=coordenada_ou_none(dados.get("_posicao_fixa_y")),
            _posicao_fixa_lugar=str(dados.get("_posicao_fixa_lugar") or ""),
        )
        passos: list[AppStep] = []
        for bruto in (dados.get("steps") or [])[:PASSOS_DO_APP]:
            if not isinstance(bruto, dict):
                continue
            tecla = str(bruto.get("key", "") or "").upper()
            if "enabled" in bruto and not bruto.get("enabled"):
                tecla = ""
            passos.append(AppStep(
                key=tecla,
                delay_ms=max(0, int(bruto.get("delay_ms", 800) or 0)),
            ))
        while len(passos) < PASSOS_DO_APP:
            passos.append(AppStep())
        app.steps = passos
        return app

    @classmethod
    def _settings_from_dict(cls, dados: dict) -> AccountSettings:
        st = AccountSettings()
        if "mount_speed_pct" in dados:
            st.mount_speed_pct = int(dados["mount_speed_pct"])
        # A CONTA DE RESET, com a migração das duas chaves de cave.
        #
        # LÊ DO BRUTO, e isso é obrigatório: os blocos `bc` e `hh` passam por
        # `_filtra`, que descarta chave que não é campo -- ou seja, depois de
        # `reset_nick` sair de `BCConfig`/`HHConfig` o valor antigo seria jogado
        # fora em silêncio e o usuário veria a conta de reset em branco.
        #
        # O BC GANHA quando as duas estão preenchidas com nicks diferentes: era
        # dele que `problema_do_reset` lia, então é o valor que o bot de fato
        # usava para vetar o farm e para travar a entrada.
        if "reset_nick" in dados:
            st.reset_nick = str(dados["reset_nick"] or "").strip()
        else:
            for bloco in ("bc", "hh"):
                antigo = str((dados.get(bloco) or {}).get("reset_nick")
                             or "").strip()
                if antigo:
                    st.reset_nick = antigo
                    break
        # SEM ESTA LINHA O CAMPO VOLTA AO PADRÃO A CADA ABERTURA DO BOT. É a
        # mesma armadilha que o `apagar_lixo_a_cada` já pagou: a leitura
        # reconstrói campo a campo, então gravar certo não basta -- o que não é
        # LIDO aqui é silenciosamente descartado, e o usuário vê a opção
        # desmarcar sozinha. Travado por `test_config_ida_e_volta.py`, que agora
        # varre TODO campo escalar do `AccountSettings` sem lista para manter.
        if "usar_catador" in dados:
            st.usar_catador = bool(dados["usar_catador"])
        if "keys" in dados:
            st.keys = KeyBinds(**cls._filtra(KeyBinds, dados["keys"]))
        if "pet" in dados:
            st.pet = PetConfig(**cls._filtra(PetConfig, dados["pet"]))
            # Ver `pet_feed_na_faixa`: arquivo antigo sobe corrigido.
            st.pet.feed_every_minutes = pet_feed_na_faixa(
                st.pet.feed_every_minutes)
        if "potions" in dados:
            st.potions = PotionConfig(**cls._filtra(PotionConfig, dados["potions"]))
        if "app" in dados:
            st.app = cls._app_from_dict(dados["app"])

        # --- Bewitcher Cave ---
        #
        # `_filtra` descarta chaves que não são campos do dataclass, e é isso que
        # faz o caminho antigo gravado no arquivo ser IGNORADO: `altar_path`,
        # `boss_approach`, `cave_entrance` e `boss_position` viraram propriedades
        # que leem de `bot/mapa_bc.py`. Um config gravado por uma versão antiga
        # continua carregando sem erro, e o caminho que vale é o do código.
        bruto_bc = dados.get("bc", {})
        bc = BCConfig(**cls._filtra(BCConfig, bruto_bc))
        if "route" in bruto_bc:
            bc.route = BCRoute(**cls._filtra(BCRoute, bruto_bc["route"]))
            # O texto de busca do NPC da entrada era "ku" -- um fragmento tão
            # curto que o painel de arredores devolve qualquer coisa que o
            # contenha, e o bot caminhava até o resultado errado. O nome do NPC é
            # Skull Herald; buscar "Skull" é específico e conferível.
            if bc.route.cave_search_text.strip().lower() in ("", "ku"):
                bc.route.cave_search_text = BCRoute.cave_search_text
        if "vendor" in bruto_bc:
            bc.vendor = BCVendor(**cls._filtra(BCVendor, bruto_bc["vendor"]))

        # --- HH (Black Wind Camp Dungeon) ---
        #
        # Mesma armadilha que o `usar_catador` já pagou: a leitura reconstrói
        # campo a campo, então gravar certo não basta -- o que não é LIDO aqui é
        # silenciosamente descartado e o usuário vê a opção voltar ao padrão.
        bruto_hh = dados.get("hh", {})
        hh = HHConfig(**cls._filtra(HHConfig, bruto_hh))
        hh.modo_do_reset = normalizar_modo_do_reset(hh.modo_do_reset)
        hh.cura_abaixo_pct, hh.cura_ate_pct = normalizar_cura_entre_bosses(
            hh.cura_abaixo_pct, hh.cura_ate_pct)
        if "route" in bruto_hh:
            hh.route = HHRoute(**cls._filtra(HHRoute, bruto_hh["route"]))
        if "vendor" in bruto_hh:
            hh.vendor = HHVendor(**cls._filtra(HHVendor, bruto_hh["vendor"]))
        st.hh = hh

        # --- PCP (Purple Cloud Palace) ---
        # Mesma armadilha da HH: o que não é LIDO aqui volta ao padrão.
        st.pcp = PCPConfig(**cls._filtra(PCPConfig, dados.get("pcp", {})))
        st.pcp.lista_dado = nomes_de_loot_em_png(st.pcp.lista_dado)
        st.hollow = HollowConfig(**cls._filtra(HollowConfig, dados.get("hollow", {})))
        st.cwc = CwcConfig(**cls._filtra(CwcConfig, dados.get("cwc", {})))
        st.fada_livre = normalizar_fada_livre(
            FadaLivreConfig(**cls._filtra(FadaLivreConfig, dados.get("fada_livre", {}))))
        damage = opcoes_do_damage.DamageConfig
        st.damage = opcoes_do_damage.normalizar(damage(**cls._filtra(damage, dados.get("damage", {}))))

        # --- MIGRAÇÃO das versões 1 e 2 ---
        # Antes, combate/rota/venda/time viviam soltos no mesmo nível. Aqui o que
        # existia é trazido para os blocos novos, para ninguém perder ajustes.
        antigo_combate = dados.get("combat", {})
        if antigo_combate:
            for origem, destino in (
                ("attack_delay", "attack_delay"),
                ("max_fight_seconds", "max_fight_seconds"),
                ("aoe_until_mana_pct", "aoe_until_mana_pct"),
            ):
                if origem in antigo_combate:
                    setattr(bc, destino, antigo_combate[origem])
            # Os limiares de MANA saíram: o bot não usa mais poção de mana. Os
            # valores que existirem em config antigo são simplesmente ignorados,
            # e é isso mesmo -- migrar um ajuste para um campo que não existe
            # mais só criaria a impressão de que ele ainda faz alguma coisa.
            for origem, destino in (
                ("hp_potion_pct", "hp_pct"),
                ("battle_hp_pct", "battle_hp_pct"),
                ("emergency_pct", "emergency_pct"),
            ):
                if origem in antigo_combate:
                    setattr(st.potions, destino, antigo_combate[origem])

        antiga_rota = dados.get("route", {})
        if antiga_rota:
            # Só os ajustes sobrevivem: as coordenadas que existiam aqui são
            # ignoradas de propósito, porque o caminho passou a vir do código.
            r = cls._filtra(BCRoute, antiga_rota)
            if r:
                bc.route = BCRoute(**r)
            # `heal_to_pct` não existe mais: a cura tem um alvo só, que é
            # `hp_pct`. Config antigo com esse campo é ignorado.
            if "max_heal_seconds" in antiga_rota:
                st.potions.max_heal_seconds = antiga_rota["max_heal_seconds"]

        antiga_venda = dados.get("vendor", {})
        if antiga_venda:
            v = cls._filtra(BCVendor, antiga_venda)
            bc.vendor = BCVendor(**v)

        antigo_time = dados.get("team_reset", {})
        if antigo_time.get("reset_nick") and not st.reset_nick:
            # v1/v2 tinham o nick solto em `team_reset`. Ele vai para o escopo
            # do personagem, que é onde o campo mora agora -- e só se nada mais
            # recente tiver preenchido, para não sobrescrever config de hoje.
            st.reset_nick = str(antigo_time["reset_nick"]).strip()

        st.bc = bc
        return st

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> BotConfig:
        cfg = cls()
        for chave in ("version",
                      "dc_confirm_seconds", "relogin_backoff_cap",
                      "minimize_clients",
                      "reuse_login_screen_clients", "fps_60", "fps_60_fundo",
                      "fps_30_horario", "fps_30_inicio", "fps_30_fim",
                      "pet_fix_1", "pet_fix_2", "pet_fix_3", "idioma"):
            if chave in raw:
                setattr(cfg, chave, raw[chave])
        # Config de antes de 07/10/2026 guardava o caminho do `Client.bat`.
        caminho = raw.get("pasta_do_jogo") or raw.get("client_bat")
        if caminho:
            cfg.pasta_do_jogo = pasta_do_jogo(caminho)

        # Config v1 tinha teclas/combate/rota/venda GLOBAIS. Nesse caso cada
        # conta herda aquilo como ponto de partida.
        herdado: dict | None = None
        if any(c in raw for c in ("keys", "combat", "route", "vendor",
                                  "mount_level")):
            herdado = {
                "keys": raw.get("keys", {}),
                "combat": raw.get("combat", {}),
                "route": raw.get("route", {}),
                "vendor": raw.get("vendor", {}),
            }
            nivel = raw.get("mount_level")
            if isinstance(nivel, int):
                herdado["mount_speed_pct"] = 90 + (max(7, nivel) - 7) * 10

        cfg.accounts = []
        for item in raw.get("accounts", []):
            dados = cls._filtra(Account, item)
            dados.pop("settings", None)
            if "bc_farm" not in dados and "mode" in item:
                dados["bc_farm"] = (item["mode"] == "farm")

            bruto = item.get("settings")
            if bruto:
                settings = cls._settings_from_dict(bruto)
            elif herdado:
                settings = cls._settings_from_dict(herdado)
            else:
                settings = AccountSettings()
            cfg.accounts.append(Account(settings=settings, **dados))

        # UID PARA TODA CONTA, E SEM REPETIÇÃO -- ver `garantir_uids_unicos`.
        cfg.garantir_uids_unicos()

        # UMA FUNÇÃO POR CONTA -- ver `normalizar_funcoes_exclusivas`. Arquivo
        # antigo com duas marcadas sobe corrigido, e o que sobra é o que o
        # supervisor já rodava.
        for aviso in cfg.normalizar_funcoes_exclusivas():
            logging.getLogger("blazes").info("Config normalizada — %s", aviso)

        # SÓ AQUI, com TODAS as contas construídas: esta migração é a única que
        # olha uma conta a partir de OUTRA.

        # O objeto em memória é sempre da versão atual: acabou de passar por
        # todas as migrações. Deixar o número antigo aqui faria o arquivo gravado
        # anunciar uma versão que não corresponde ao seu conteúdo, e a próxima
        # migração leria isso como "ainda não migrado".
        cfg.version = CONFIG_VERSION
        return cfg



def find_config(explicit: str | None = None) -> Path:
    return Path(explicit) if explicit else DEFAULT_CONFIG_PATH
