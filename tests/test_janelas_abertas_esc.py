"""CONTRATO do ESC no guarda de janela: ele ALTERNA, e com a tela limpa abre o
menu do sistema (`docs/INVARIANTES.md`, "Fechar painel dentro do jogo")."""
from blazesbot.core import janelas_abertas as ja

SEM_X = ja.Leitura(True, None)
COM_X = ja.Leitura(True, (540, 161))
LIMPO = ja.Leitura(False, None)
SEM_SABER = ja.Leitura(None, None)


def _rodar(monkeypatch, leituras, memoria=()):
    fila, painel = iter(leituras), iter(memoria)
    monkeypatch.setattr(ja, "ler", lambda quadro, templates: next(fila))
    escs, cliques = [], []
    veredito = ja.desobstruir(
        capturar=lambda: None, templates=None, clicar=cliques.append,
        esperar=lambda s: None, apertar_esc=lambda: escs.append(1),
        painel_aberto=lambda: next(painel))
    return veredito, len(escs), cliques


def test_tela_limpa_ou_sem_leitura_nao_aperta_esc(monkeypatch):
    assert _rodar(monkeypatch, [LIMPO]) == (True, 0, [])
    assert _rodar(monkeypatch, [SEM_SABER]) == (None, 0, [])


def test_com_x_clica_e_nao_aperta_esc(monkeypatch):
    assert _rodar(monkeypatch, [COM_X, LIMPO]) == (True, 0, [(540, 161)])


def test_sem_x_aperta_esc_e_para_quando_a_tela_limpa(monkeypatch):
    assert _rodar(monkeypatch, [SEM_X, LIMPO]) == (True, 1, [])


def test_para_de_apertar_quando_a_memoria_nao_acusa_painel(monkeypatch):
    assert _rodar(monkeypatch, [SEM_X, SEM_X], [False]) == (False, 1, [])


def test_moldura_falsa_o_segundo_esc_fecha_o_menu_que_o_primeiro_abriu(monkeypatch):
    assert _rodar(monkeypatch, [SEM_X, SEM_X, SEM_X], [True, False]) == (False, 2, [])
