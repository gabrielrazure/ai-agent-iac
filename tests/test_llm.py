from types import SimpleNamespace

import httpx2
import openai
import pytest
from pydantic import SecretStr

from getter.core.config import Settings
from getter.models.llm import ErroLLM, Mensagem, OpenAIClient, Resposta, criar_cliente

MENSAGENS: list[Mensagem] = [{"role": "user", "content": "oi"}]


class SDKFalso:
    """Imita só o pedaço do SDK da OpenAI que usamos: sdk.chat.completions.create().

    Guarda o que recebeu (para conferirmos o envio) e devolve uma resposta pronta,
    sem rede e sem custo.
    """

    def __init__(self, conteudo: str | None = "olá!", erro: Exception | None = None):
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
            choices=[SimpleNamespace(message=SimpleNamespace(content=self._conteudo))],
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
