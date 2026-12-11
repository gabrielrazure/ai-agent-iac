from types import SimpleNamespace

import httpx2
import openai
import pytest
from pydantic import SecretStr

from getter.core.config import Settings
from getter.models.llm import (
    ChamadaTool,
    ErroLLM,
    Ferramenta,
    Mensagem,
    OpenAIClient,
    Resposta,
    criar_cliente,
)

MENSAGENS: list[Mensagem] = [{"role": "user", "content": "oi"}]


class SDKFalso:
    """Imita só o pedaço do SDK da OpenAI que usamos: sdk.chat.completions.create().

    Guarda o que recebeu (para conferirmos o envio) e devolve uma resposta pronta,
    sem rede e sem custo.
    """

    def __init__(
        self,
        conteudo: str | None = "olá!",
        erro: Exception | None = None,
        tool_calls: list | None = None,
    ):
        self._tool_calls = tool_calls
        self.chamadas: list[dict] = []
        self._conteudo = conteudo
        self._erro = erro
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.chamadas.append(kwargs)
        if self._erro:
            raise self._erro
        return SimpleNamespace(
            model="modelo-teste",
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=self._conteudo, tool_calls=self._tool_calls
                    )
                )
            ],
            usage=SimpleNamespace(prompt_tokens=12, completion_tokens=3),
        )


def test_converte_a_resposta_do_sdk_para_o_nosso_formato():
    cliente = OpenAIClient(sdk=SDKFalso(), modelo="modelo-teste")

    resposta = cliente.conversar(MENSAGENS)

    assert resposta == Resposta(
        texto="olá!", modelo="modelo-teste", tokens_entrada=12, tokens_saida=3
    )


def test_envia_o_modelo_configurado_e_todas_as_mensagens():
    sdk = SDKFalso()
    OpenAIClient(sdk=sdk, modelo="modelo-teste").conversar(MENSAGENS)

    assert sdk.chamadas == [{"model": "modelo-teste", "messages": MENSAGENS}]


def test_conteudo_vazio_vira_texto_vazio_e_nao_none():
    cliente = OpenAIClient(sdk=SDKFalso(conteudo=None), modelo="modelo-teste")

    assert cliente.conversar(MENSAGENS).texto == ""


def test_erro_da_openai_vira_erro_llm():
    falha_de_rede = openai.APIConnectionError(
        request=httpx2.Request("POST", "https://api.openai.com/v1/chat/completions")
    )
    cliente = OpenAIClient(sdk=SDKFalso(erro=falha_de_rede), modelo="modelo-teste")

    with pytest.raises(ErroLLM):
        cliente.conversar(MENSAGENS)


@pytest.mark.parametrize("chave", [None, SecretStr(""), SecretStr("   ")])
def test_sem_chave_da_erro_claro_antes_de_chamar_a_api(chave):
    # SecretStr("") é o caso de quem copia o .env.example e esquece de preencher.
    settings = Settings(_env_file=None, openai_api_key=chave, openai_model="m")

    with pytest.raises(ValueError, match="GETTER_OPENAI_API_KEY"):
        criar_cliente(settings)


def test_chave_nao_aparece_ao_imprimir_a_configuracao():
    settings = Settings(_env_file=None, openai_api_key=SecretStr("sk-segredo"))

    assert "sk-segredo" not in repr(settings)
    assert "sk-segredo" not in str(settings.openai_api_key)


HORA = Ferramenta(
    nome="hora_atual",
    descricao="Informa a hora atual.",
    parametros={"type": "object", "properties": {}},
)


def test_envia_as_ferramentas_no_formato_da_openai():
    sdk = SDKFalso()
    OpenAIClient(sdk=sdk, modelo="modelo-teste").conversar(MENSAGENS, [HORA])

    assert sdk.chamadas[0]["tools"] == [
        {
            "type": "function",
            "function": {
                "name": "hora_atual",
                "description": "Informa a hora atual.",
                "parameters": {"type": "object", "properties": {}},
            },
        }
    ]


def test_le_o_pedido_de_ferramenta_feito_pelo_modelo():
    pedido = SimpleNamespace(
        id="call_1",
        function=SimpleNamespace(name="hora_atual", arguments="{}"),
    )
    sdk = SDKFalso(conteudo=None, tool_calls=[pedido])

    resposta = OpenAIClient(sdk=sdk, modelo="modelo-teste").conversar(MENSAGENS, [HORA])

    assert resposta.chamadas == (ChamadaTool("call_1", "hora_atual", "{}"),)
    assert resposta.texto == ""


def test_devolve_o_resultado_ligado_ao_pedido():
    sdk = SDKFalso()
    historico: list[Mensagem] = [
        *MENSAGENS,
        {
            "role": "assistant",
            "content": "",
            "chamadas": (ChamadaTool("call_1", "hora_atual", "{}"),),
        },
        {"role": "tool", "content": "14:32", "chamada_id": "call_1"},
    ]

    OpenAIClient(sdk=sdk, modelo="modelo-teste").conversar(historico)

    assert sdk.chamadas[0]["messages"][1:] == [
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "hora_atual", "arguments": "{}"},
                }
            ],
        },
        {"role": "tool", "content": "14:32", "tool_call_id": "call_1"},
    ]
