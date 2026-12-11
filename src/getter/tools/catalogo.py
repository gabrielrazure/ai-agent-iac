"""Catálogo fictício dos módulos aprovados da Aurora. Só leitura: não toca na AWS."""

from getter.models.llm import Ferramenta

MODULOS = {
    "s3_bucket": "armazenamento de arquivos (PDFs, imagens, backups)",
    "sqs_queue": "fila de mensagens entre serviços",
}


def listar_modulos() -> str:
    # Devolve texto porque o resultado de uma tool volta ao modelo como mensagem.
    return "\n".join(f"{nome}: {descricao}" for nome, descricao in MODULOS.items())


LISTAR_MODULOS = Ferramenta(
    nome="listar_modulos",
    descricao=(
        "Lista os módulos de infraestrutura aprovados na plataforma. "
        "Use antes de recomendar qualquer recurso."
    ),
    parametros={"type": "object", "properties": {}},
)
