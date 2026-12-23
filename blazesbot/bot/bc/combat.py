"""O ROTEIRO de combate da Bewitcher Cave: as fases, os nomes, o boss.

=========================================================================
O QUE ESTA CLASSE ACRESCENTA AO MOTOR
=========================================================================

`CombatEngine` (em `bot/combate.py`) sabe LUTAR: rotação de ataque, TAB
confirmado, esperar a flag de combate baixar, curar, sentar para recuperar,
pet, buffs. Ele não sabe de cave nenhuma, e é por isso que a HH usa o mesmo.

`CombateBC` acrescenta o ROTEIRO desta cave -- que fases existem, em que ordem,
com que nomes:

  * a FASE DOS GUARDAS, quatro `Gun Witch` no waypoint, com a trava do
    `Cemetery Guard`: puxá-lo tira a run da rota. No motor isso virou o conceito
    geral de ALVO PROIBIDO, e aqui só se diz qual é o nome.
  * a FASE DO BOSS, que tem duas partes -- o `Blaze Skull Marshal` não zera:
    some por volta de 7%, a struct é liberada e nasce outro, agora nível 51, que
    é o que morre de verdade.
  * a cura antes do boss e entre as fases.

A HH tem quatro bosses em sequência e nenhuma dessas coisas. É por isso que o
roteiro fica aqui e o motor não.

**A CLASSE CONTINUA SE CHAMANDO `CombatEngine` PARA QUEM IMPORTA DAQUI.** A
rotina da BC constrói `CombatEngine(ctx, nav)` em vários lugares e os testes
também; trocar o nome deles seria mexer em código estável para nenhum ganho.
`CombateBC` é o nome real, e `CombatEngine` é o apelido que este módulo exporta.
"""
from __future__ import annotations

import time

from ...core import diagnostico_do_alvo, vision
from ...core.vision import capture_window, find_template

# O MOTOR ENTRA COMO MÓDULO, NÃO POR VALOR -- e isso é correção, não estilo.
#
# `from ..combate import combate.USAR_IMAGEM_DA_FASE_2` copia o valor no momento do
# import. Trocar o interruptor no motor depois disso não chega aqui, e o
# roteiro segue rodando com a cópia -- em silêncio. Foi o que aconteceu:
# `test_desligado_nao_le_a_tela` desligou a leitura no motor e o roteiro leu a
# tela assim mesmo.
#
# Qualificando por módulo (`combate.USAR_IMAGEM_DA_FASE_2`) existe UM valor, e é
# o do motor. Vale para todo interruptor -- eles são feitos para ser trocados.
from .. import combate
from ..alvo_parado import AlvoParado
from ..combate import FimDeCombate
from ..mira_por_nome import MiraPorNome as _Motor
from ..pacote_de_coragem import usar_os_pacotes_de_coragem
from . import mob_encostado, sonda_da_flag
from .identidade_do_boss import NOME_DO_BOSS, IdentidadeDoBoss

NOME_DOS_GUARDAS = "Gun Witch"
# O ÚNICO nome que faz o bot parar de bater no waypoint dos guardas. Ver
# `SO_O_ALVO_PROIBIDO_PARA_O_GOLPE`. Está no censo acima com 5
# structs e nome INLINE -- é das entidades mais legíveis do covil, e por isso a
# memória serve de trava tão bem quanto o `cemetery_guard.png` da tela, sem
# pagar captura.
NOME_DO_CEMETERY_GUARD = "Cemetery Guard"

# A CONFERÊNCIA DO GUARDA PELA TELA (`cemetery_guard.png` depois de cada TAB).
# Desligada em 13/12/2026 (pedido do usuário): em 3 runs da conta01 com TAB nos
# guardas, a linha MEDIÇÃO/GUARDA nunca saiu -- quem trava o guarda é a
# memória, pelo nome. Ligar devolve a captura depois de cada TAB.
OLHAR_O_CEMETERY_GUARD_NA_TELA = False

# "IR DIRETO AO BOSS": TETO de tempo para dar TAB até a mira ser o boss (sai
# antes, assim que a mira bate). NÃO é medido -- é a conta do ciclo do TAB no covil: 4 Gun Witch + o boss + até 5
# Cemetery Guard = 10 alvos, a ~0,5 s cada (`_trocar_de_alvo`: toque de 0,15 s e
# teto de 0,35 s para o id trocar). O log diz quanto levou ("Direto ao boss: ...
# em N s"); é de lá que sai o número medido.
TETO_PARA_MIRAR_NO_BOSS = 5.0

# ===========================================================================
# A VIRADA PARA A FASE 2 -- pedido do usuário, 24-25/10/2026
# ===========================================================================
#
# *"quando baixar de 8% a vida da primeira fase, procurar ATIVAMENTE a segunda
# fase só com TAB, e só atacar se for de fato a segunda fase -- não pode ser
# outro mob"*. A fase 1 some perto de 4-7% e nasce outro Blaze Skull Marshal
# (nv51, id novo).
#
# O QUE O LOG MOSTROU (25/10, 1ª versão, que só agia com a mira perdida): a
# mira fica PRESA na fase 1 "congelada" -- HP 4 parado por ~4 s (00:16:04 a
# 00:16:08) -- até o jogo trocar sozinho para a fase 2. A mira nunca se perdia,
# então a caça nunca agia. E o F1 saiu: pedido do usuário, só TAB.
#
# O DESENHO AGORA, abaixo de `LIMIAR_DA_FASE_1_PARA_VIGIAR`:
#
#   * fase 1 na mira e o HP dela CAINDO -> bate normal (a fase 1 precisa
#     morrer para a 2 nascer; parar de bater nela atrasaria a virada);
#   * HP da fase 1 parado por `HP_PARADO_DA_FASE_1`, ou mira fora do boss
#     -> TAB, TAB, TAB... até o Blaze Skull Marshal de id NOVO;
#   * mira em qualquer coisa que NÃO seja o Blaze Skull Marshal (vazia, eu,
#     pet, Gun Witch, Cemetery Guard) -> o golpe NÃO sai. Golpe sem alvo faria
#     o jogo escolher o mais perto, que pode ser um mob;
#   * achou a fase 2 -> volta ao normal. Passou `TETO_DA_CACA_DA_FASE_2` sem
#     achar -> volta ao normal também (bater é o que faz o jogo pegar a fase 2
#     sozinho, e uma luta parada é pior que um golpe num mob).
#
# Os números NÃO são medidos: 8% é do usuário; 1 s parado é a folga sobre a
# queda medida (6 -> 4 em ~1,7 s); o teto cobre os ~4-8 s de virada vistos nas
# duas lutas de 25/10. As linhas "VIRADA" do log medem cada luta.
CACAR_A_FASE_2 = True
LIMIAR_DA_FASE_1_PARA_VIGIAR = 8
NIVEL_DA_FASE_1 = 50              # a fase 2 é nv51 (medido, docs/decisoes)
HP_PARADO_DA_FASE_1 = 1.0
TETO_DA_CACA_DA_FASE_2 = 10.0
LINHAS_DE_VIRADA_POR_LUTA = 30

# O BOSS MORTO -- pedido do usuário, 27/10/2026: a fase 2 a HP 0 para o golpe
# e usa o `package_courage` ainda em batalha (antes ele esperava a flag baixar e
# os 2,5 s da confirmação). Volta a bater só se, passado este teto, a batalha não acabou E a
# mira, que zerou com o boss, ganhou um alvo SOZINHA -- sem TAB do bot: é alguém
# batendo no personagem. ponytail: 5 s NÃO é medido (o dobro da confirmação da
# flag); a linha "BOSS MORTO" e a "flag de combate baixou" medem o intervalo.
TETO_SEM_GOLPE_COM_O_BOSS_MORTO = 5.0

# BOSS MORTO, LOOT E PACOTE FEITOS: JÁ PODE SAIR, sem esperar a flag (usuário,
# 03/11/2026; `docs/decisoes/combate.md`). Com `usar_catador`, sai na morte e a rotina cata.
# ponytail: 1 s de bolsa parada NÃO é medido. False = espera a flag.
SAIR_SEM_ESPERAR_A_FLAG = True
TETO_DA_BOLSA_PARADA = 1.0


class _LootFeito(Exception):
    """Encerra a luta do boss de dentro do laço: ver `SAIR_SEM_ESPERAR_A_FLAG`."""


class _Virada:
    """O estado da vigia da virada, UMA luta. Nada atravessa de uma para outra."""

    def __init__(self) -> None:
        self.proxima = 0.0
        self.armado_em: float | None = None
        self.id_fase_1: int | None = None
        self.hp_fase_1: int | None = None
        self.hp_mudou_em = 0.0
        self.pode_bater = True
        self.na_fase_1 = True
        self.tabs = 0
        self.tabs_da_guarda = 0
        self.teto_avisado = False
        self.linhas = 0
        self.ultimo = ""
        self.fim = False
        # A identidade do boss NESTA luta: os ids confirmados (memória ou
        # retrato) e o primeiro deles, que é o que a fase 2 tem de diferir.
        self.ids_do_boss: set[int] = set()
        self.primeiro_id_do_boss: int | None = None
        self.linhas_do_retrato = 0
        self.tabs_sem_boss = 0
        self.cego_avisado = False
        self.medir_o_retrato = False
        # Depois da fase 2 a HP 0: quando, se a mira já zerou, e se voltou a bater.
        self.boss_morto_em: float | None = None
        self.alvo_zerou = False
        self.reengajou = False
        self.sonda = None  # `sonda_da_flag`, só depois do boss morto
        self.bolsa, self.bolsa_mudou_em, self.perto = None, None, mob_encostado.Vigia()


class CombateBC(IdentidadeDoBoss, _Motor):
    """O motor de `bot/combate.py` mais o roteiro desta cave."""

    NOME_DO_ALVO_PROIBIDO = NOME_DO_CEMETERY_GUARD

    # A vigia da virada; `None` fora da luta do boss (os guardas não têm fase).
    _virada: _Virada | None = None
    # O `package_courage` já saiu na luta (boss a HP 0)? A rotina não repete.
    coragem_ja_usada = False

    def _proxima_skill(self, state, usar_aoe: bool) -> str | None:
        """O golpe do motor, com a vigia da virada antes dele -- na luta do boss.

        É o ÚNICO gancho por golpe (~6/s) que o laço de luta oferece sem
        mexer em `bot/combate.py`, que está no teto da catraca de tamanho.
        `None` = nenhuma tecla sai (o laço trata assim mesmo).
        """
        if self._virada is not None and not self._vigiar_a_virada(self._virada):
            return None
        return super()._proxima_skill(state, usar_aoe)

    def _lutar_no_boss(self, lutar) -> FimDeCombate:
        """`lutar()` com a vigia da virada ligada só durante ela."""
        self._virada = _Virada()
        self.coragem_ja_usada = False
        inicio = time.monotonic()
        try:
            return lutar()
        except _LootFeito as feito:
            return FimDeCombate(True, str(feito), time.monotonic() - inicio, 0)
        finally:
            if self._virada.sonda is not None:
                self._virada.sonda.fechar()
            self._virada = None

    def _vigiar_a_virada(self, v: _Virada) -> bool:
        """Ver `CACAR_A_FASE_2`. Devolve se o golpe pode sair agora."""
        agora = time.monotonic()
        if v.boss_morto_em is not None:
            return self._depois_do_boss_morto(v, agora)
        if not CACAR_A_FASE_2:
            return True
        if agora < v.proxima:
            return v.pode_bater
        v.proxima = agora + combate.CADENCIA_DA_LEITURA_DO_ALVO
        ctx = self.ctx
        try:
            alvo = ctx.memory.alvo_atual()
        except Exception:
            alvo = None
        alvo, eh_boss = self._quem_esta_na_mira(v, alvo)
        # BOSS PELO RETRATO com a memória cega (31/10/2026): eh_boss=True e
        # alvo=None quebrava `alvo.get` em laço -- F1+TAB a cada 1,3 s com o boss
        # já na mira. Sem leitura não há HP nem nível: nada a concluir aqui.
        lido = alvo or {}
        if eh_boss:
            v.tabs_sem_boss = 0
        if eh_boss and self._fase_2_zerou(v, lido):
            self._boss_morreu(v, agora, alvo)
            return False
        if v.fim:
            return True

        if v.armado_em is None:
            # SÓ A FASE 1 DE VERDADE (nv50, e a 2 ainda não vista): medido
            # 25/10, 3 de 21 lutas armaram na fase 2 (nv51) a 5-7% e caçaram
            # uma "fase 2" que não existia, travando os golpes nela.
            if (eh_boss and lido.get("nivel") == NIVEL_DA_FASE_1
                    and not self._na_segunda_fase_do_boss
                    and lido.get("hp", 100) < LIMIAR_DA_FASE_1_PARA_VIGIAR):
                v.armado_em = v.hp_mudou_em = agora
                v.id_fase_1, v.hp_fase_1 = lido.get("id"), lido.get("hp")
                ctx.log.info("VIRADA: fase 1 a %s%% (nv%s, #%s) -- procurando a "
                             "fase 2", lido.get("hp"), lido.get("nivel"),
                             v.id_fase_1)
                return True
            if eh_boss:
                # Religa o golpe: o TAB anterior o desligou, e sem isto a janela
                # de cadência devolvia o `False` velho (um golpe a cada leitura).
                v.pode_bater = True
                return True
            # A GUARDA DO BOSS, a luta inteira -- regra do usuário, 25/10/2026:
            # *"não deve atacar ninguém além do boss"*. Mira fora do boss
            # (vazia, Gun Witch, Cemetery Guard, pet): nenhum golpe sai --
            # golpe sem alvo o jogo põe no mais perto -- e TAB até o boss. O
            # AoE ainda mata os Gun Witch em volta: ele sai com a mira no boss.
            v.tabs_da_guarda += 1
            if v.tabs_da_guarda in (1, 10) or v.tabs_da_guarda % 50 == 0:
                cego = not (alvo or {}).get("nome")
                ctx.log.info("GUARDA DO BOSS: mira em %s, não no %s -- sem "
                             "golpe, TAB (%sº)%s", (alvo or {}).get("nome") or
                             ("nada" if alvo is None else "struct sem nome"),
                             NOME_DO_BOSS, v.tabs_da_guarda,
                             self._motivo_da_cegueira() if cego else "")
            self._tab_da_vigia(v)
            return False

        decorrido = agora - v.armado_em
        desc = ("nenhum" if not alvo else
                f"{alvo.get('nome')!r} nv{alvo.get('nivel')} #{alvo.get('id')} "
                f"hp {alvo.get('hp')}")
        if desc != v.ultimo and v.linhas < LINHAS_DE_VIRADA_POR_LUTA:
            v.linhas += 1
            ctx.log.info("VIRADA +%.2fs: mira %s", decorrido, desc)
        v.ultimo = desc

        if eh_boss and lido.get("id") != v.id_fase_1:
            ctx.log.info("VIRADA: fase 2 na mira +%.2fs depois dos %s%% (%s "
                         "TAB do bot)", decorrido,
                         LIMIAR_DA_FASE_1_PARA_VIGIAR, v.tabs)
            v.fim, v.pode_bater = True, True
            return True
        if decorrido > TETO_DA_CACA_DA_FASE_2 and not v.teto_avisado:
            # SÓ AVISA: a caça continua. Voltar a "lutar como sempre" podia
            # pôr golpe em mob, e só o boss pode apanhar (regra do usuário).
            v.teto_avisado = True
            ctx.log.warning("VIRADA: %.1fs sem achar a fase 2 (%s TAB); sigo "
                            "procurando só com TAB, sem golpe fora do boss.",
                            decorrido, v.tabs)

        if eh_boss:
            # A FASE 1: bate até ela MORRER. Sai dela só com HP 0, ou com o HP
            # parado por 1 s de pancada SEGUIDA -- o relógio zera toda vez que
            # a mira volta para ela. Medido 25/10 (10:51 e 11:22): contando o
            # tempo em que o bot estava no TAB, a fase 1 a HP 1-3 parecia
            # "parada", ninguém batia nela, e a fase 2 nunca nascia.
            voltou = not v.na_fase_1
            v.na_fase_1 = True
            if voltou or alvo.get("hp") != v.hp_fase_1:
                v.hp_fase_1, v.hp_mudou_em = alvo.get("hp"), agora
            v.pode_bater = True
            if (alvo.get("hp", 1) > 0
                    and agora - v.hp_mudou_em < HP_PARADO_DA_FASE_1):
                return True
        else:
            # NÃO É O BOSS: nenhum golpe -- golpe sem alvo vira mob.
            v.na_fase_1 = False
            v.pode_bater = False
        v.tabs += 1
        # DEPOIS DO TAB NINGUÉM SABE QUEM ESTÁ NA MIRA: nenhum golpe até a
        # próxima leitura dizer -- era assim que um golpe ia no Gun Witch.
        self._tab_da_vigia(v)
        return False

    def _fase_2_zerou(self, v: _Virada, alvo: dict) -> bool:
        """A mira é a FASE 2 com HP 0? A fase 1 também zera na virada (nv50), e não conta."""
        if alvo.get("hp") != 0:
            return False
        return (alvo.get("nivel") == NIVEL_DA_FASE_1 + 1
                or (self._na_segunda_fase_do_boss
                    and alvo.get("id") != v.primeiro_id_do_boss))

    def _boss_morreu(self, v: _Virada, agora: float, alvo: dict) -> None:
        """Fase 2 a HP 0: sem golpe, e o `package_courage` já, ainda em batalha."""
        v.boss_morto_em = agora
        if sonda_da_flag.SONDAR_A_FLAG_DO_BOSS_MORTO:
            v.sonda = sonda_da_flag.SondaDaFlag(self.ctx, agora)
        self.ctx.log.info(
            "BOSS MORTO: a fase 2 zerou (#%s nv%s). Sem golpe daqui em diante, "
            "esperando sair de batalha; package_courage %s.",
            alvo.get("id"), alvo.get("nivel"),
            "depois do catador" if self.ctx.settings.usar_catador else "já")
        # COM O CATADOR LIGADO O PACOTE ESPERA: a ordem é do usuário -- catar o
        # chão ANTES do `package_courage`, que só existe depois de catar. Quem
        # cata e usa é a rotina, depois da luta (`routine._do_boss`).
        if self.ctx.settings.usar_catador:
            return
        # Zero = o pacote ainda não caiu na bolsa: a rotina tenta de novo
        # depois de sair de batalha, como antes.
        self.coragem_ja_usada = usar_os_pacotes_de_coragem(self.ctx) > 0

    def _sair_se_o_loot_acabou(self, v: _Virada, agora: float) -> None:
        """Pacote usado e bolsa parada: levanta `_LootFeito`. Ver `SAIR_SEM_ESPERAR_A_FLAG`."""
        catador = self.ctx.settings.usar_catador
        bolsa = self.ctx.memory.bag_count()
        if v.bolsa_mudou_em is None or bolsa != v.bolsa:
            v.bolsa, v.bolsa_mudou_em = bolsa, agora
        parada = catador or agora - v.bolsa_mudou_em >= TETO_DA_BOLSA_PARADA
        if SAIR_SEM_ESPERAR_A_FLAG and parada and (  # sem pacote: `bc/mob_encostado`
                catador or self.coragem_ja_usada or v.perto.ha(self.ctx, agora)):
            decorrido = agora - v.boss_morto_em
            self.ctx.log.info("Boss morto há %.1fs: encerro sem esperar a flag.", decorrido)
            raise _LootFeito(f"boss morto, loot feito em {decorrido:.1f}s")

    def _depois_do_boss_morto(self, v: _Virada, agora: float) -> bool:
        """Sem golpe até sair de batalha -- ver `TETO_SEM_GOLPE_COM_O_BOSS_MORTO`."""
        if v.sonda is not None:
            v.sonda.amostrar()
        self._sair_se_o_loot_acabou(v, agora)
        if v.reengajou:
            return True
        try:
            alvo_id = self.ctx.memory.id_do_alvo()
        except Exception:
            alvo_id = None
        if alvo_id == 0:
            v.alvo_zerou = True
        decorrido = agora - v.boss_morto_em
        if not (decorrido >= TETO_SEM_GOLPE_COM_O_BOSS_MORTO and v.alvo_zerou
                and alvo_id):
            return False
        v.reengajou = True
        self.ctx.log.warning(
            "AINDA EM BATALHA %.1fs depois do boss morto, e o alvo #%s entrou "
            "na mira SOZINHO (sem TAB): alguém está batendo. Volto a atacar.",
            decorrido, alvo_id)
        return True

    def _motivo_da_cegueira(self) -> str:
        """` | memória: <ramo>` -- ver `core/diagnostico_do_alvo`."""
        try:
            alvo_id = self.ctx.memory.id_do_alvo()
        except Exception:
            return " | memória: id ilegível"
        if not alvo_id:
            return " | memória: sem alvo (id 0)"
        return (f" | memória: #{alvo_id} "
                f"{diagnostico_do_alvo.por_que_o_alvo_nao_sai(self.ctx.memory, alvo_id)}")

    def _esta_fora_da_cave(self) -> bool:
        """A caixa da Bewitcher Cave responde. Ver o motor para o padrão."""
        from . import mapa_bc

        return mapa_bc.posicao_esta_fora_da_cave(
            self.ctx.memory.position())

    def _registrar_troca_de_fase(self, esperado: str) -> None:
        """A troca de struct do boss: o LOG, e a bandeira da segunda fase.

        O NOME DESTE MÉTODO MENTIA ATÉ 19/08/2026, e a mentira custou uma
        entrega. Ele dizia "Só LOG: não decide nada, e é de propósito" -- e é
        aqui, e só aqui, que a passagem para a fase 2 é percebida no caminho que
        RODA. `fight_boss`, que contava `fases_vistas` e parecia o lugar certo,
        está DESATIVADO (a chamada dele em `routine.py` é comentário); quem luta
        de verdade é `fase_do_boss_por_combate`, que chega aqui.

        Não decide nada, e é de propósito. O boss tem duas fases e a primeira
        NÃO chega a zerar -- medido: ela some por volta de 7%, a struct é
        liberada (foi reaproveitada por um `Fireball` de nível 1 no teste) e
        nasce outro `Blaze Skull Marshal`, agora nível 51, que é o que morre de
        verdade.

        O bot já lida com isso sem saber: quem encerra a fase é a flag de
        combate, que não baixa na transformação. O log existe para contar a
        história -- sem ele, "o HP do boss subiu de 7 para 11" parece defeito de
        leitura.

        A BANDEIRA SOBE NA MESMA LINHA EM QUE O LOG SAI, e isso é o pedido do
        usuário ao pé da letra: *"é quando roda esse log que trocou para a fase
        2 e deve começar a tentar usar a Skill Break Soul"*. Só aqui é seguro:
        `registrar_troca_de_fase` é passado por UM chamador só
        (`fase_do_boss_por_combate`), então este método nunca roda na luta dos
        guardas -- a Break Soul não tem como vazar para lá.
        """
        ctx = self.ctx
        # A SELEÇÃO MANDA, E O `0x80C` NÃO ENTRA -- corrigido em 20/08/2026.
        #
        # Esta linha era `oponente if oponente is not None else selecao`, ou seja
        # **preferia o `0x80C`**. E três rodadas do `10-DESCOBRIR-ALVO`, cinco
        # contas cada, mediram que `0x80C` é o PET (nível 32, escala 243/243).
        #
        # O endereço do pet é ESTÁVEL, então `atual` ficava constante, caía no
        # `return` abaixo e **a virada de fase nunca era vista pela memória**. E
        # os dois "PRIMEIRA FASE MORTA" que saíram a 1 segundo de luta, no log de
        # 19/08, eram o ponteiro do pet aparecendo e sumindo -- não uma troca de
        # struct do boss.
        #
        # `0x808` está PROVADO como a seleção nas mesmas três rodadas: com o mob
        # na mira ele entrega a struct certa e `+0xBC` lê `'Gun Witch'`. Preferir
        # a seleção é o que faz este método voltar a medir o que ele diz medir.
        # ==================================================================
        # AGORA PELO ID DO ALVO -- 25/08/2026
        # ==================================================================
        #
        # Palavras do usuário: *"o ponteiro 0x00D5CB80 sempre muda o valor dele
        # quando mudar de target, então ele é muito confiável; se no waypoint do
        # boss mudar o valor do ponteiro, é porque o boss entrou na segunda
        # fase"*.
        #
        # E faz sentido com o que já estava medido: a primeira fase some por
        # volta de 7%, a struct dela é liberada e nasce OUTRO `Blaze Skull
        # Marshal`. Alvo novo é id novo.
        #
        # NA LUTA DO BOSS O BOT NÃO DÁ TAB (`tabs_ao_morrer=0`), então uma troca
        # de id aqui não tem outra explicação barata. Mesmo assim o sinal da
        # TELA continua ligado ao lado (`_conferir_fase_2_na_tela`, a barra
        # amarela): os dois levantam a MESMA bandeira, que é latch, e o log diz
        # qual chegou primeiro -- é assim que se descobre, com run real, se o
        # ponteiro pode substituir a imagem.
        #
        # Custo: uma leitura de memória, ~1 µs. Nenhuma captura.
        #
        # COM A VIGIA LIGADA, ELA É A DONA DA VIRADA (27/10/2026). A premissa
        # acima ("na luta do boss o bot não dá TAB") caiu com a guarda de 25/10:
        # cada TAB dela trocava o id, e este método marcava a fase 2 a cada um
        # (950 "PRIMEIRA FASE MORTA" numa luta, Break Soul na fase 1, "vitória
        # com prova" falsa). A regra agora é `_anotar_o_boss`: um SEGUNDO id
        # confirmado como boss, pela memória ou pelo retrato.
        if self._virada is not None and CACAR_A_FASE_2:
            return
        atual = self._target_hybrid.id_do_alvo(ctx.pid)
        if atual in (0, None):
            return
        anterior = self._struct_do_alvo
        self._struct_do_alvo = atual
        if anterior is None or atual == anterior:
            # A PRIMEIRA leitura não é troca -- é a aquisição do alvo. Sem esta
            # guarda a fase 2 seria declarada no primeiro instante da luta.
            return
        ctx.log.info(
            "PRIMEIRA FASE MORTA (pelo ID do alvo): #%s -> #%s. Esperado %r. "
            "Continuo atacando SEM TAB -- a segunda fase pega o alvo sozinha "
            "assim que ataca.",
            anterior, atual, esperado)
        self._marcar_fase(2)

    @staticmethod
    def _offset_do_rotulo(rotulo: str) -> int | None:
        """`"varredura:0x9a4"` ou `"0x808"` -> o inteiro. `None` se não der."""
        try:
            return int(rotulo.removeprefix(combate.PREFIXO_DA_VARREDURA), 16)
        except ValueError:
            return None

    def _conferir_fase_2_na_tela(self) -> None:
        """A barra amarela na tela levanta a bandeira da fase 2.

        SÓ ENQUANTO A BANDEIRA ESTÁ BAIXA -- é a saída antecipada da primeira
        linha, e ela é o que torna o custo aceitável. Depois de levantada não há
        mais nada a descobrir, então a captura e o casamento param de acontecer.

        SÓ NA LUTA DO BOSS. Quem chama já está dentro do `if
        registrar_troca_de_fase`, o mesmo portão do sinal por struct e passado por
        um único chamador (`fase_do_boss_por_combate`). Ler isto na luta dos
        guardas seria dar à Break Soul um caminho para vazar para lá, que é o
        defeito inteiro que `combate.USAR_BREAK_SOUL_SO_NA_FASE_2` existe para fechar.

        COMPLEMENTO: qualquer falha aqui é engolida. A leitura é um SEGUNDO sinal
        de uma bandeira que já tem outro; derrubar a luta do boss por causa de uma
        captura ruim trocaria uma skill a menos por uma run perdida.
        """
        if not combate.USAR_IMAGEM_DA_FASE_2 or self._na_segunda_fase_do_boss:
            return
        try:
            quadro = vision.capture_window(self.ctx.hwnd)
            if quadro is None or vision.frame_is_blank(quadro):
                return
            # `load_color`, não `load`: em cinza a fase 1 casa a 0,874.
            modelo = self.ctx.templates.load_color(combate.TEMPLATE_FASE_2_DO_BOSS)
            if vision.boss_na_segunda_fase(quadro, modelo) is not True:
                return
        except Exception as exc:
            self.ctx.log.debug(
                "Não deu para conferir a fase 2 na tela: %s", exc)
            return
        self.ctx.log.info(
            "SEGUNDA FASE VISTA NA TELA: a barra amarela apareceu no quadro do "
            "alvo. É a primeira das duas vidas da fase 2.")
        self._marcar_fase(2)

    def fase_dos_guardas_por_combate(self) -> FimDeCombate:
        """FASE 1 -- escolhe o caminho pelo interruptor do experimento.

        Ver `combate.USAR_TAB_NOS_GUARDAS`, no topo do arquivo. Os dois caminhos vivem
        lado a lado de propósito: o antigo está intacto e voltar é trocar uma
        palavra.
        """
        if combate.USAR_TAB_NOS_GUARDAS:
            return self._fase_dos_guardas_com_tab()
        return self._fase_dos_guardas_sem_tab()

    def _fase_dos_guardas_com_tab(self) -> FimDeCombate:
        """FASE 1 -- troca de alvo por TAB, olhando a barra de vida na tela.

        O que muda em relação ao caminho de sempre:

          * quando a barra de vida do alvo zera (ou o quadro some), o bot dá TAB
            e passa para o mob seguinte, em vez de esperar o jogo trocar
            sozinho. São até `combate.TABS_NOS_GUARDAS` trocas -- 4 mobs, o primeiro
            vira alvo sozinho ao atacar;
          * a fase usa AoE se o usuário tiver configurado. Sem TAB isso não
            fazia sentido; com a troca de alvo, sim -- e classes que acertam
            vários mobs por golpe terminam sem precisar de todas as trocas.
          * após o 2º TAB (e subsequentes), verifica se o Cemetery Guard apareceu
            na tela. Se sim, para de atacar e aguarda a flag de combate baixar
            antes de prosseguir para o próximo waypoint.

        O QUE NÃO MUDA: quem decide o fim da fase continua sendo a FLAG DE
        COMBATE. As trocas são um teto, não uma meta -- sair de combate com um
        ou dois TAB gastos é o desfecho normal de quem bate em área, e a fase
        segue para o boss do mesmo jeito.
        """
        ctx = self.ctx
        ctx.log.info(
            "FASE 1 (guardas) COM TAB: até %s trocas de alvo, pela barra de "
            "vida na tela. AoE conforme a configuração.", combate.TABS_NOS_GUARDAS)

        # Carrega o template do Cemetery Guard para verificação pós-TAB
        cemetery_guard_template = (ctx.templates.load("cemetery_guard.png")
                                   if OLHAR_O_CEMETERY_GUARD_NA_TELA else None)

        def _verificar_cemetery_guard(tabs_dados: int) -> bool:
            """Verifica se o Cemetery Guard está na tela após o 1º TAB.

            Se encontrado, seta a flag para parar de atacar, aperta ESC uma vez,
            e retorna False para NÃO encerrar a fase imediatamente - espera sair de combate.
            """
            # Só verifica a partir do 1º TAB (após matar o 1º Gun Witch e dar TAB)
            if tabs_dados < 1:
                return False
            if cemetery_guard_template is None:
                ctx.log.debug("Template cemetery_guard.png não carregado; pulando verificação")
                return False

            quadro = capture_window(ctx.hwnd)
            if quadro is None:
                ctx.log.debug("Captura de tela falhou; pulando verificação de Cemetery Guard")
                return False

            match = find_template(quadro, cemetery_guard_template, threshold=combate.LIMIAR_CEMETERY_GUARD)
            if match is not None:
                # MEDIÇÃO (13/12/2026): a memória já travou antes da tela? Sempre sim = a tela sai.
                ctx.log.info("MEDIÇÃO/GUARDA tela viu após o TAB %s; memória já travou=%s",
                             tabs_dados, getattr(self, "_alvo_proibido_encontrado", False))
                # A MESMA PORTA que o portão de nome usa. O ESC e a flag que
                # segura o golpe moram em `_travar_no_alvo_proibido` -- duas
                # cópias divergiriam em silêncio, e a que ficasse para trás
                # deixaria o bot puxando o guarda por uma das duas fontes.
                self._travar_no_alvo_proibido(
                    f"tela, match em {match}", f"após o TAB {tabs_dados}")
            return False  # Não encerra a fase; deixa a flag de combate decidir

        self._descer_para_lutar("guardas")

        if not self.esperar_entrar_em_combate(
                "guardas", limite=combate.ESPERA_ENTRAR_EM_COMBATE_GUARDAS):
            return FimDeCombate(False, "ninguém atacou no ponto dos guardas",
                                0.0, 0)

        # Sem isto a mira ficava no próprio personagem a luta inteira e o TAB,
        # que só sai na morte do alvo, nunca saía (conta01, 13/12/2026). Igual à HH.
        self.reancorar_o_alvo("início dos guardas")

        fim = self.atacar_ate_sair_de_combate(
            "guardas", usar_aoe=True, limite=combate.LIMITE_DA_FASE_DOS_GUARDAS,
            # Alvo que não é Gun Witch NÃO encerra a fase (26/08/2026): quem
            # encerra é a flag (`EXIGIR_SAIR_DE_COMBATE_NOS_GUARDAS`). Só o
            # Cemetery Guard na mira segura o golpe e larga a mira
            # (`SO_O_ALVO_PROIBIDO_PARA_O_GOLPE`) -- puxá-lo tirou a run das
            # 11:33 da rota. (S06-07 da auditoria: o texto dizia o contrário.)
            tabs_ao_morrer=combate.TABS_NOS_GUARDAS, alvo_esperado=NOME_DOS_GUARDAS,
            pos_tab_callback=(_verificar_cemetery_guard
                              if OLHAR_O_CEMETERY_GUARD_NA_TELA else None),
            alvo_parado=AlvoParado(ctx.log, so_a_mira_em_mim=True,
                                   sem_nome_na_hora=False))

        # Resumo da fase: a história inteira numa linha, para o log poder ser
        # lido sem reconstruir o laço.
        # (O `_vigia_do_alvo` que esta linha lia não existe mais: saía sempre "?".)
        ctx.log.info("FASE 1 (guardas) encerrada: %s", fim.resumo())
        if fim.saiu_de_combate:
            ctx.log.info("FASE 1 concluída em %.0fs (%s golpes); indo direto "
                         "para o boss", fim.segundos, fim.golpes)
        return fim

    def _fase_dos_guardas_sem_tab(self) -> FimDeCombate:
        """FASE 1 -- os quatro Gun Witch, e o descanso de 4 s no fim.

        Sem TAB, sem ponteiro de alvo, sem contar mortes: a fase começa quando a
        flag liga e termina quando ela desliga de forma confirmada. Os quatro mobs
        atacam de qualquer forma ao chegar no ponto, então o combate se inicia sem
        o bot procurar ninguém.

        SEM AoE, seguindo a configuração combinada para os guardas. Vale registrar
        que a razão original ("eles vêm um de cada vez, área não acerta mais
        ninguém") é mais fraca neste fluxo, porque sem o TAB os quatro engajam
        juntos. (O caminho COM TAB, `_fase_dos_guardas_com_tab`, já usa AoE
        conforme a configuração do usuário -- ali ele acelera de verdade, porque
        acertar vários mobs por golpe economiza trocas de alvo.)

        O DESCANSO DE 4 SEGUNDOS SAIU. Ele existia com o raciocínio de que era a
        última chance de recuperar vida e mana de graça antes da luta que decide a
        run. Na prática não recuperou o suficiente para mudar nada, e quatro
        segundos parado por run é tempo que a run não tem. Saindo de combate vai
        direto para o boss.
        """
        ctx = self.ctx
        ctx.log.info("FASE 1 (guardas): aguardando a flag de combate ligar. "
                     "Não vou apertar TAB.")

        self._descer_para_lutar("guardas")

        if not self.esperar_entrar_em_combate(
                "guardas", limite=combate.ESPERA_ENTRAR_EM_COMBATE_GUARDAS):
            return FimDeCombate(False, "ninguém atacou no ponto dos guardas",
                                0.0, 0)

        fim = self.atacar_ate_sair_de_combate(
            "guardas", usar_aoe=False, limite=combate.LIMITE_DA_FASE_DOS_GUARDAS)

        if fim.saiu_de_combate:
            ctx.log.info("FASE 1 concluída em %.0fs (%s golpes); indo direto "
                         "para o boss", fim.segundos, fim.golpes)
        return fim

    def fase_do_boss_por_combate(self) -> FimDeCombate:
        """FASE 2 -- o boss da Bewitcher Cave.

        O RITUAL DA LUTA mora em `CombatEngine.lutar_contra_um_boss` desde
        03/09/2026 e serve as duas caves: desmontar, esperar a flag com prazo
        curto, TAB de aquisição se o boss não vem, conferir morte, golpe durante
        a confirmação de saída, gravar o placar. Todo o conhecimento medido está
        documentado lá.

        O QUE É DESTA CAVE, e é só isto: o boss tem DUAS FASES e mantém o mesmo
        nome nas duas. A transição não tira o personagem do combate, então ela
        deixa de ser um problema a resolver -- era toda a complicação do caminho
        antigo, que precisava distinguir "HP zerou e voltou" de "morreu".

        `registrar_troca_de_fase` é só o LOG e a bandeira da segunda fase. O TAB
        no meio da luta trocava o alvo justamente na virada, e a virada se
        resolve continuando a bater: a fase 2 pega o alvo sozinha assim que
        ataca.
        """
        return self._lutar_no_boss(lambda: self.lutar_contra_um_boss(
            "boss", registrar_troca_de_fase=NOME_DO_BOSS))

    def fase_do_boss_direto(self) -> FimDeCombate:
        """"IR DIRETO AO BOSS" -- os Gun Witch vieram junto; mira no boss e bate.

        É o "Standard (Straight to Boss)" do RaaskiBot, que é o modo padrão de
        29 dos 30 perfis dele: passa montado pelos Gun Witch e só desmonta no
        boss. A luta é a de sempre (`lutar_contra_um_boss`, com AoE): os Gun
        Witch morrem junto pelo dano em área. A diferença é ANTES dela -- TAB
        até a mira ser o `Blaze Skull Marshal`, pela MEMÓRIA (o RaaskiBot confere
        o retrato na tela; aqui é o nome lido por ponteiro).

        A MIRA ANTES DA LUTA protege a fase 2: `_registrar_troca_de_fase` declara
        a segunda fase quando o id do alvo muda, e o TAB de Gun Witch para o boss
        DENTRO da luta seria lido como "primeira fase morta". Mirando antes, a
        primeira leitura da luta já é o boss.

        A VITÓRIA PRECISA DE PROVA, e é aqui que este modo NÃO copia o
        RaaskiBot (ele fecha com `targetId == 0` + fora de batalha, sem saber se
        o morto era o boss). Com os Gun Witch no mesmo combate, a flag pode
        baixar por outra razão que não o boss morto. Então, saindo de combate:

          * boss mirado E fase 2 vista -> vitória (a fase 2 só nasce da morte da
            primeira, e a luta seguiu até a flag baixar);
          * sem essa prova, quem decide é a lista de entidades da memória: o
            boss vivo nela -> NÃO é vitória, e o BOSS se repete; ausente ou
            ilegível -> aceita, que é exatamente o critério de hoje (só a flag).
            Nunca fica pior que o modo normal, e nunca prende a run num boss
            que já morreu.
        """
        ctx = self.ctx
        self._descer_para_lutar("boss")
        inicio = time.monotonic()
        mirou = self._mirar_em(NOME_DO_BOSS, TETO_PARA_MIRAR_NO_BOSS)
        ctx.log.info(
            "Direto ao boss: %s em %.1fs", "boss na mira" if mirou else
            "NÃO achei o boss pelo TAB; luto com o que estiver na mira",
            time.monotonic() - inicio)

        fim = self._lutar_no_boss(lambda: self.lutar_contra_um_boss(
            "boss", registrar_troca_de_fase=NOME_DO_BOSS))
        if not fim.saiu_de_combate:
            return fim
        if mirou and self._na_segunda_fase_do_boss:
            ctx.log.info("Direto ao boss: vitória com prova (boss mirado e "
                         "fase 2 vista)")
            return fim
        vivos = self._vivos_de(NOME_DO_BOSS)
        if vivos:
            ctx.log.warning(
                "Direto ao boss: saí de combate mas a memória ainda lista o %s "
                "vivo (hp %s) -- NÃO é vitória; a luta se repete.",
                NOME_DO_BOSS, vivos[0].get("hp"))
            return FimDeCombate(False, "boss vivo na memória depois de sair de "
                                "combate", fim.segundos, fim.golpes)
        ctx.log.info(
            "Direto ao boss: sem prova completa (mirado=%s, fase 2=%s) e a "
            "memória não lista o boss vivo -- aceito pela flag, como no modo "
            "normal.", mirou, self._na_segunda_fase_do_boss)
        return fim

    def _curar_antes_da_segunda_fase(self) -> None:
        """Cura antes de encostar na fase seguinte, se a conta pedir.

        A segunda fase começa com o dano cheio, e entrar nela com vida baixa é a
        forma mais comum de perder a run depois de já ter feito todo o trajeto.
        """
        ctx = self.ctx
        state = ctx.snapshot()
        if state.hp_pct is None or state.hp_pct >= ctx.settings.potions.hp_pct:
            return
        ctx.log.info("Curando antes da fase seguinte (vida %.0f%%)", state.hp_pct)
        self.maintain(state, em_luta=True)
        ctx.tick(0.3)

    def _marcar_fase(self, fases_vistas: int) -> None:
        """Levanta a bandeira da segunda fase, e diz no log quando a levanta.

        Existe como método -- em vez de uma atribuição solta -- porque a virada
        de fase é detectada por caminhos INDEPENDENTES, e todos precisam
        levantá-la. Escrever a mesma linha em cada lugar é o convite para
        consertar um e esquecer os outros.

        Hoje são dois vivos:

        * `_registrar_troca_de_fase` -- a troca de struct do boss, por MEMÓRIA;
        * `_conferir_fase_2_na_tela` -- a barra amarela, por TELA.

        E é IDEMPOTENTE de propósito: `self._na_segunda_fase_do_boss` na guarda
        faz o segundo a chegar não repetir o log. A bandeira é LATCH -- este
        método é o ÚNICO que a levanta, e nada aqui a baixa; quem a baixa é o
        começo de cada luta, em `atacar_ate_sair_de_combate`.
        """
        if fases_vistas < 2 or self._na_segunda_fase_do_boss:
            return
        self._na_segunda_fase_do_boss = True
        if self.ctx.settings.keys.break_soul and combate.USAR_BREAK_SOUL_SO_NA_FASE_2:
            self.ctx.log.info(
                "Segunda fase: a Break Soul entra na rotação a partir de agora")

    # `curar_antes_do_boss` mora em `bot/combate.py` desde 03/09/2026: "quando e
    # como se curar" é conhecimento do JOGO, e as duas caves precisam do mesmo.
    #
    # O que continua sendo da BC é o MOMENTO de chamar -- `_do_guardas`, depois
    # de sair de batalha e antes de encostar no boss.




# O nome pelo qual a rotina e os testes da BC já conhecem a peça.
CombatEngine = CombateBC
