"""Cliente de LLM do Getter.

Este é o único arquivo que conhece a OpenAI. O resto do Getter (o loop do agente,
as tools, os testes) depende só de três coisas definidas aqui:

- Mensagem: o formato de uma mensagem da conversa;
- Resposta: o que o modelo devolveu, já no nosso formato;
- LLMClient: a interface "recebe mensagens, devolve uma Resposta".

Trocar de provedor (Bedrock, LiteLLM) = escrever outra classe que cumpra LLMClient.
"""

from dataclasses import dataclass
from typing import Literal, Protocol, TypedDict

import openai

from getter.core.config import Settings

Papel = Literal["system", "user", "assistant"]


class Mensagem(TypedDict):
    # TypedDict porque é um dict comum em tempo de execução, no mesmo formato
    # que as APIs de chat esperam, mas com tipo checado pelo editor/mypy.
    role: Papel
    content: str


@dataclass(frozen=True)
class Resposta:
    texto: str
    modelo: str
    tokens_entrada: int  # o que enviamos (prompt + histórico): cresce a cada turno
    tokens_saida: int  # o que o modelo gerou: costuma custar mais caro por token


class ErroLLM(Exception):
    """Falha ao falar com o LLM (rede, timeout, limite, chave inválida...).

    O resto do Getter trata ErroLLM, sem precisar conhecer as exceções da OpenAI.
    """


class LLMClient(Protocol):
    """Qualquer objeto com este método serve como LLM, sem precisar herdar nada."""

    def conversar(self, mensagens: list[Mensagem]) -> Resposta: ...


class OpenAIClient:
    """Implementação de LLMClient usando a Chat Completions API da OpenAI."""

    def __init__(self, sdk: openai.OpenAI, modelo: str) -> None:
        # Recebe o SDK pronto em vez de criá-lo: nos testes passamos um SDK falso.
        self._sdk = sdk
        self._modelo = modelo

    def conversar(self, mensagens: list[Mensagem]) -> Resposta:
        try:
            # O modelo é stateless: a lista inteira é enviada a cada chamada.
            resultado = self._sdk.chat.completions.create(
                model=self._modelo,
                messages=mensagens,
            )
        except openai.OpenAIError as erro:
            raise ErroLLM(f"falha ao chamar a OpenAI: {erro}") from erro

        escolha = resultado.choices[0]
        uso = resultado.usage
        return Resposta(
            texto=escolha.message.content or "",  # pode vir None (ex.: só tool calls)
            modelo=resultado.model,
            tokens_entrada=uso.prompt_tokens if uso else 0,
            tokens_saida=uso.completion_tokens if uso else 0,
        )


def criar_cliente(settings: Settings) -> LLMClient:
    """Monta o cliente a partir da configuração, com erro claro se faltar algo."""
    # Checa vazio, não só None: "GETTER_OPENAI_API_KEY=" no .env vira SecretStr("").
    chave = settings.openai_api_key.get_secret_value() if settings.openai_api_key else ""
    if not chave.strip():
        raise ValueError("defina GETTER_OPENAI_API_KEY no .env")
    if not settings.openai_model:
        raise ValueError("defina GETTER_OPENAI_MODEL no .env")

    sdk = openai.OpenAI(
        api_key=chave,  # o segredo só é aberto aqui, na hora de criar o SDK
        timeout=30.0,  # sem isso, uma chamada travada segura o agente indefinidamente
        max_retries=2,  # o SDK já repete erros temporários (429, 5xx) com espera
    )
    return OpenAIClient(sdk=sdk, modelo=settings.openai_model)
