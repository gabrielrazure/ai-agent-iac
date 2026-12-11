import logging
import sys

from getter.agents.loop import LimiteDeVoltas, responder
from getter.core.config import get_settings
from getter.models.llm import ErroLLM, criar_cliente


def main() -> None:
    """Uso: uv run getter "sua pergunta"."""
    if len(sys.argv) < 2:
        print('uso: getter "sua pergunta"', file=sys.stderr)
        sys.exit(2)

    pergunta = " ".join(sys.argv[1:])
    _mostrar_logs_do_agente()

    try:
        cliente = criar_cliente(get_settings())
        resposta = responder(cliente, pergunta)
    except (ValueError, ErroLLM, LimiteDeVoltas) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        sys.exit(1)

    print(resposta)


def _mostrar_logs_do_agente() -> None:
    # Voltas, tokens e ferramentas vão para o stderr: o stdout fica só com a resposta.
    # O nível INFO vale só para o "getter", para as bibliotecas não encherem a tela.
    logging.basicConfig(format="[%(message)s]")
    logging.getLogger("getter").setLevel(logging.INFO)
