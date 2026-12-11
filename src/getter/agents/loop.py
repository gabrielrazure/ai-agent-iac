"""O loop do agente: pergunta ao modelo, executa o que ele pedir, repete."""

import logging
from collections.abc import Callable

from getter.models.llm import ChamadaTool, LLMClient, Mensagem
from getter.tools.catalogo import LISTAR_MODULOS, listar_modulos

log = logging.getLogger(__name__)

PROMPT_SISTEMA = (
    "Você é o Getter, assistente da plataforma interna da empresa Aurora. "
    "Responda em português do Brasil, de forma curta e direta. "
    "Recomende somente módulos que estejam no catálogo."
)

# Só o que está aqui pode ser executado, não importa o que o modelo peça.
FERRAMENTAS = [LISTAR_MODULOS]
FUNCOES: dict[str, Callable[[], str]] = {LISTAR_MODULOS.nome: listar_modulos}

MAX_VOLTAS = 5  # cada volta é uma chamada paga


class LimiteDeVoltas(Exception):
    """O modelo continuou pedindo ferramentas sem chegar a uma resposta."""


def responder(cliente: LLMClient, pergunta: str) -> str:
    mensagens: list[Mensagem] = [
        {"role": "system", "content": PROMPT_SISTEMA},
        {"role": "user", "content": pergunta},
    ]

    for volta in range(1, MAX_VOLTAS + 1):
        resposta = cliente.conversar(mensagens, FERRAMENTAS)
        log.info(
            "volta=%d tokens_entrada=%d tokens_saida=%d",
            volta,
            resposta.tokens_entrada,
            resposta.tokens_saida,
        )

        if not resposta.chamadas:
            return resposta.texto

        # Primeiro o pedido do modelo, depois um resultado para CADA chamada.
        mensagens.append(
            {"role": "assistant", "content": resposta.texto, "chamadas": resposta.chamadas}
        )
        for chamada in resposta.chamadas:
            mensagens.append(
                {"role": "tool", "content": _executar(chamada), "chamada_id": chamada.id}
            )

    raise LimiteDeVoltas(f"sem resposta final após {MAX_VOLTAS} voltas")


def _executar(chamada: ChamadaTool) -> str:
    """Executa uma ferramenta. Erros viram texto, para o modelo poder se corrigir."""
    log.info("ferramenta=%s", chamada.nome)
    funcao = FUNCOES.get(chamada.nome)
    if funcao is None:
        return f"erro: a ferramenta '{chamada.nome}' não existe"
    try:
        # Nenhuma ferramenta recebe argumentos ainda, então os do modelo são ignorados.
        return funcao()
    except Exception:
        # O detalhe fica no log; ao modelo (e ao provedor) vai só o aviso.
        log.exception("falha na ferramenta %s", chamada.nome)
        return f"erro: a ferramenta '{chamada.nome}' falhou"
