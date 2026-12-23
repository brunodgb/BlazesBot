"""Segurança: cada conserto só escreve no lugar certo. O efeito no jogo se prova ao vivo."""
import pytest

from blazesbot.core import queda_ao_acordar_a_tela as q

ROTINA = bytes.fromhex("50ffb6840600008bb6bc080000" "8bceff150c152b71ffd6" "8b4df833cd5ee8")
JOGO = bytes.fromhex("85c0 7d36 8b0d48380401 85c9750433c0eb078b018b5008ffd2 687057f200 50 e8dedcecff"
                     "8b8660b0020083c4086a006a006a1050ff15")
TRECHOS = {"d3d8.dll": (ROTINA, 13, q.DO_WINDOWS), "client.exe": (JOGO, 2, q.DO_JOGO)}
BASE = 0x712A0000


class _Processo:
    def __init__(self, imagem: bytes | None) -> None:
        self.imagem = bytearray(imagem) if imagem is not None else None
        self.escritas: list[int] = []

    def abrir(self, pid): return 1
    def fechar(self, handle): pass
    def modulo(self, pid, nome): return None if self.imagem is None else (BASE, len(self.imagem))
    def ler(self, handle, endereco, n): return bytes(self.imagem[endereco - BASE:endereco - BASE + n])
    def proteger(self, handle, endereco, n, protecao): return 0x20

    def escrever(self, handle, endereco, dados):
        self.escritas.append(endereco - BASE)
        self.imagem[endereco - BASE:endereco - BASE + len(dados)] = dados
        return True


@pytest.mark.parametrize("modulo", TRECHOS)
def test_corrige_uma_vez_e_so_o_trecho(modulo):
    rotina, onde, c = TRECHOS[modulo]
    assert c.modulo == modulo
    fim = onde + len(c.novo)
    p = _Processo(b"\xcc" * 64 + rotina + b"\xcc" * 64)
    assert q.aplicar(1, p, [c]) == q.CORRIGIDO
    assert bytes(p.imagem) == b"\xcc" * 64 + rotina[:onde] + c.novo + rotina[fim:] + b"\xcc" * 64
    assert q.aplicar(1, p, [c]) == q.JA_ESTAVA
    assert p.escritas == [64 + onde]


@pytest.mark.parametrize("modulo", TRECHOS)
def test_versao_diferente_ou_ambigua_nao_e_tocada(modulo):
    rotina, _, c = TRECHOS[modulo]
    for imagem in (b"\xcc" * 200, rotina + b"\xcc" * 8 + rotina):
        p = _Processo(imagem)
        assert "não mexi" in q.aplicar(1, p, [c])
        assert p.escritas == []


def test_jogo_novo_com_o_pid_de_um_que_fechou_tambem_e_corrigido():
    class _Log:
        def info(self, *a): pass
        warning = info

    antes = q.conferir({7}, {}, _Log(), _Processo(JOGO + ROTINA))
    novo = _Processo(JOGO + ROTINA)
    q.conferir({7}, antes, _Log(), novo)
    assert novo.escritas == [2, len(JOGO) + 13]
