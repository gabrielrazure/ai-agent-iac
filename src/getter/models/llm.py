"""Cliente de LLM do Getter.

Este é o único arquivo que conhece a OpenAI. O resto do Getter (o loop do agente,
as tools, os testes) depende só do que é definido aqui:

- Mensagem: o formato de uma mensagem da conversa;
- Ferramenta: uma função que oferecemos ao modelo;
- ChamadaTool: o pedido do modelo para executar uma delas;
- Resposta: o que o modelo devolveu, já no nosso formato;
- LLMClient: a interface "recebe mensagens, devolve uma Resposta".

Trocar de provedor (Bedrock, LiteLLM) = escrever outra classe que cumpra LLMClient.
"""

from dataclasses import dataclass
from typing import Any, Literal, NotRequired, Protocol, TypedDict

import openai

from getter.core.config import Settings

Papel = Literal["system", "user", "assistant", "tool"]


@dataclass(frozen=True)
class Ferramenta:
    """Um item do "cardápio": o que o modelo pode pedir para executarmos."""

    nome: str
    descricao: str  # é lendo isto que o modelo decide quando usar a ferramenta
    parametros: dict[str, Any]  # JSON Schema dos argumentos


@dataclass(frozen=True)
class ChamadaTool:
    """O pedido do modelo. Ele só pede: quem executa (ou recusa) é o nosso código."""

    id: str  # liga o resultado ao pedido
    nome: str
    # Texto JSON cru, escrito pelo modelo: pode vir inválido. Quem executa valida.
    argumentos: str


class Mensagem(TypedDict):
    # TypedDict porque é um dict comum em tempo de execução, mas com tipo checado
    # pelo editor/mypy.
    role: Papel
    content: str
    chamadas: NotRequired[tuple[ChamadaTool, ...]]  # só em "assistant"
    chamada_id: NotRequired[str]  # só em "tool": de qual pedido é este resultado


@dataclass(frozen=True)
class Resposta:
    texto: str
    modelo: str
    tokens_entrada: int  # o que enviamos (prompt + histórico): cresce a cada turno
    tokens_saida: int  # o que o modelo gerou: costuma custar mais caro por token
    chamadas: tuple[ChamadaTool, ...] = ()  # vazio = resposta final em texto


class ErroLLM(Exception):
    """Falha ao falar com o LLM (rede, timeout, limite, chave inválida...).

    O resto do Getter trata ErroLLM, sem precisar conhecer as exceções da OpenAI.
    """


class LLMClient(Protocol):
    """Qualquer objeto com este método serve como LLM, sem precisar herdar nada."""

    def conversar(
        self, mensagens: list[Mensagem], ferramentas: list[Ferramenta] | None = None
    ) -> Resposta: ...


class OpenAIClient:
    """Implementação de LLMClient usando a Chat Completions API da OpenAI."""

    def __init__(self, sdk: openai.OpenAI, modelo: str) -> None:
        # Recebe o SDK pronto em vez de criá-lo: nos testes passamos um SDK falso.
        self._sdk = sdk
        self._modelo = modelo

    def conversar(
        self, mensagens: list[Mensagem], ferramentas: list[Ferramenta] | None = None
    ) -> Resposta:
        pedido: dict[str, Any] = {
            "model": self._modelo,
            # O modelo é stateless: a lista inteira é enviada a cada chamada.
            "messages": [_mensagem_para_openai(m) for m in mensagens],
        }
        if ferramentas:  # a API rejeita uma lista vazia, então nem enviamos
            pedido["tools"] = [_ferramenta_para_openai(f) for f in ferramentas]

        try:
            resultado = self._sdk.chat.completions.create(**pedido)
        except openai.OpenAIError as erro:
            raise ErroLLM(f"falha ao chamar a OpenAI: {erro}") from erro

        escolha = resultado.choices[0]
        uso = resultado.usage
        return Resposta(
            texto=escolha.message.content or "",  # pode vir None (ex.: só tool calls)
            chamadas=tuple(
                ChamadaTool(
                    id=c.id, nome=c.function.name, argumentos=c.function.arguments
                )
                for c in escolha.message.tool_calls or []
            ),
            modelo=resultado.model,
            tokens_entrada=uso.prompt_tokens if uso else 0,
            tokens_saida=uso.completion_tokens if uso else 0,
        )


def _mensagem_para_openai(mensagem: Mensagem) -> dict[str, Any]:
    convertida: dict[str, Any] = {
        "role": mensagem["role"],
        "content": mensagem["content"],
    }
    if mensagem.get("chamadas"):
        # O pedido do modelo precisa voltar no histórico, antes do resultado.
        convertida["tool_calls"] = [
            {
                "id": c.id,
                "type": "function",
                "function": {"name": c.nome, "arguments": c.argumentos},
            }
            for c in mensagem["chamadas"]
        ]
    if "chamada_id" in mensagem:
        convertida["tool_call_id"] = mensagem["chamada_id"]
    return convertida


def _ferramenta_para_openai(ferramenta: Ferramenta) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": ferramenta.nome,
            "description": ferramenta.descricao,
            "parameters": ferramenta.parametros,
        },
    }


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
