import sys

from getter.core.config import get_settings
from getter.models.llm import ErroLLM, Mensagem, criar_cliente

PROMPT_SISTEMA = (
    "Você é o Getter, assistente da plataforma interna da empresa Aurora. "
    "Responda em português do Brasil, de forma curta e direta."
)


def main() -> None:
    """Uso: uv run getter "sua pergunta"."""
    if len(sys.argv) < 2:
        print('uso: getter "sua pergunta"', file=sys.stderr)
        sys.exit(2)

    pergunta = " ".join(sys.argv[1:])
    mensagens: list[Mensagem] = [
        {"role": "system", "content": PROMPT_SISTEMA},
        {"role": "user", "content": pergunta},
    ]

    try:
        cliente = criar_cliente(get_settings())
        resposta = cliente.conversar(mensagens)
    except (ValueError, ErroLLM) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        sys.exit(1)

    print(resposta.texto)
    print(
        f"\n[{resposta.modelo} · {resposta.tokens_entrada} tokens de entrada"
        f" · {resposta.tokens_saida} de saída]",
        file=sys.stderr,  # metadados no stderr: o stdout fica só com a resposta
    )
