"""O CUIDADO DO PET DA FADA: invocar se sumiu e alimentar quando vence.

DEPENDÊNCIA CRUZADA (01/12/2026): nasceu dentro de `fada_montagem.rodar_a_fada`
(a Fada do APP) e subiu para cá quando a Fada livre (`bot/fada_livre/`) precisou
do mesmo cuidado. Quem usa: `fada_montagem` e `fada_livre.montagem`. O que NÃO
subiu: a limpeza da bolsa (só a Fada do APP faz) e o QUANDO cuidar, que é de
quem chama (`fada_ociosa.cuidados` no APP, o laço da Fada livre).

A comida usa o MESMO `PetFeeder` e a MESMA grade gravada do APP
(`proxima_comida_em`, via `sup._gravar_grade_da_comida_do_app`); a decisão de
quando alimentar é do `PetFeeder`.
"""
from __future__ import annotations

from collections.abc import Callable

from ..core.pet import SEGUNDOS_PARA_A_COMIDA_SER_USADA, PetFeeder
from .context import Disconnected, FarmDesligado, StopRequested


def montar_o_cuidado_do_pet(sup, memoria, entrada, log,
                            dormir: Callable[[float], object]) -> Callable[[], None] | None:
    """O `cuidar_do_pet()` da Fada desta conta, ou `None` sem tecla de pet.

    SEM TECLA DE PET, NADA A FAZER (usuário, 01/09/2026): uma Fada sem pet não
    cata item e verificar pet em quem não tem é gasto pelo gasto. Com a tecla de
    pet E a de comida, também alimenta. `dormir` é a espera da Fada (a ação
    seguinte cancela o item: `SEGUNDOS_PARA_A_COMIDA_SER_USADA`).
    """
    teclas = sup.account.settings.keys
    tecla_do_pet = (getattr(teclas, "pet_summon", "") or "").strip()
    if not tecla_do_pet:
        return None
    tecla_da_comida = (getattr(teclas, "pet_food", "") or "").strip()
    pet_cfg = sup.account.settings.pet
    alimentador = PetFeeder(
        vence_em=getattr(pet_cfg, "proxima_comida_em", 0.0) or None,
        gravar=sup._gravar_grade_da_comida_do_app)
    alimentou_na_largada = [False]

    def alimentar_o_pet() -> None:
        """Só com o pet de pé; a tecla é ignorada em batalha (quem chama barra)."""
        intervalo = int(getattr(pet_cfg, "feed_every_minutes", 60))
        force = False
        if getattr(pet_cfg, "feed_on_start", False) and not alimentou_na_largada[0]:
            alimentou_na_largada[0] = force = True
        if not alimentador.deve_alimentar(intervalo, force=force):
            return
        log.info("FADA: alimentando o pet (a cada %s min) | tecla=%s",
                 intervalo, tecla_da_comida)
        if not entrada.key(tecla_da_comida):
            log.error("FADA: tecla da comida %r não reconhecida.", tecla_da_comida)
            return
        dormir(SEGUNDOS_PARA_A_COMIDA_SER_USADA)
        alimentador.registrar_alimentacao(intervalo)

    def cuidar_do_pet() -> None:
        """Invoca o pet se ele não estiver de pé; de pé, alimenta se vencer."""
        try:
            ativo = memoria.pet_active()
            if ativo is False:
                log.info("FADA: pet sumiu — invocando.")
                entrada.key(tecla_do_pet)
            elif ativo and tecla_da_comida:
                alimentar_o_pet()
        except (Disconnected, StopRequested, FarmDesligado):
            raise                    # queda e parada sobem ao laço de sessão
        except Exception as exc:
            log.debug("FADA: não deu para conferir o pet (%s).", exc)

    return cuidar_do_pet
