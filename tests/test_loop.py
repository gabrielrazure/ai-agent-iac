import pytest

from getter.agents import loop
from getter.models.llm import ChamadaTool, Resposta


def texto(conteudo: str) -> Resposta:
    return Resposta(texto=conteudo, modelo="teste", tokens_entrada=1, tokens_saida=1)


def pedido(nome: str, id: str = "call_1") -> Resposta:
    return Resposta(
        texto="",
        modelo="teste",
        tokens_entrada=1,
        tokens_saida=1,
        chamadas=(ChamadaTool(id, nome, "{}"),),
    )


class LLMFalso:
    """Devolve respostas ensaiadas, em ordem, e guarda o histórico recebido."""

    def __init__(self, *respostas: Resposta):
        self._respostas = list(respostas)
        self.historicos: list[list] = []

    def conversar(self, mensagens, ferramentas=None):
        self.historicos.append(list(mensagens))
        # a última resposta se repete: permite simular um modelo que não para
        return self._respostas.pop(0) if len(self._respostas) > 1 else self._respostas[0]


def test_resposta_em_texto_encerra_na_primeira_volta():
    cliente = LLMFalso(texto("olá"))

    assert loop.responder(cliente, "oi") == "olá"
    assert len(cliente.historicos) == 1


def test_executa_a_ferramenta_e_devolve_o_resultado_ao_modelo():
    cliente = LLMFalso(pedido("listar_modulos"), texto("use s3_bucket"))

    assert loop.responder(cliente, "onde guardo PDFs?") == "use s3_bucket"

    *_, do_modelo, resultado = cliente.historicos[1]
    assert do_modelo["chamadas"][0].id == "call_1"
    assert resultado["chamada_id"] == "call_1"
    assert "s3_bucket" in resultado["content"]


def test_ferramenta_inexistente_vira_aviso_para_o_modelo():
    cliente = LLMFalso(pedido("apagar_tudo"), texto("não posso"))

    loop.responder(cliente, "apague tudo")

    assert "não existe" in cliente.historicos[1][-1]["content"]


def test_falha_na_ferramenta_nao_derruba_o_loop(monkeypatch):
    def quebrada() -> str:
        raise RuntimeError("detalhe interno")

    monkeypatch.setitem(loop.FUNCOES, "listar_modulos", quebrada)
    cliente = LLMFalso(pedido("listar_modulos"), texto("tente depois"))

    assert loop.responder(cliente, "oi") == "tente depois"
    aviso = cliente.historicos[1][-1]["content"]
    assert "falhou" in aviso
    assert "detalhe interno" not in aviso


def test_para_no_limite_de_voltas():
    cliente = LLMFalso(pedido("listar_modulos"))

    with pytest.raises(loop.LimiteDeVoltas):
        loop.responder(cliente, "oi")

    assert len(cliente.historicos) == loop.MAX_VOLTAS
