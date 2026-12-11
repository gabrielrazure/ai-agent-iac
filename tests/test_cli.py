import sys

import pytest

import getter
from getter.agents.loop import LimiteDeVoltas


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    # O CLI é testado sem .env e sem cliente real: aqui só importa a "cola".
    monkeypatch.setattr(sys, "argv", ["getter", "onde", "guardo", "PDFs?"])
    monkeypatch.setattr(getter, "get_settings", lambda: None)
    monkeypatch.setattr(getter, "criar_cliente", lambda settings: None)


def test_cli_usa_o_loop_e_imprime_so_a_resposta(monkeypatch, capsys):
    monkeypatch.setattr(getter, "responder", lambda cliente, pergunta: f"R: {pergunta}")

    getter.main()

    assert capsys.readouterr().out == "R: onde guardo PDFs?\n"


def test_cli_mostra_erro_sem_traceback_no_limite_de_voltas(monkeypatch, capsys):
    def estoura(cliente, pergunta):
        raise LimiteDeVoltas("sem resposta final")

    monkeypatch.setattr(getter, "responder", estoura)

    with pytest.raises(SystemExit) as saida:
        getter.main()

    assert saida.value.code == 1
    assert "erro: sem resposta final" in capsys.readouterr().err
