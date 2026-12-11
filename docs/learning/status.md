# Onde estamos

Atualizado em 11/12/2026.

## Fase atual: 1 (Agente mínimo)

Pronto:
- Cliente de LLM com suporte a ferramentas (`src/getter/models/llm.py`).
- Loop do agente com limite de 5 voltas, tratamento de erros e logs (`src/getter/agents/loop.py`).
- Ferramenta `listar_modulos`, com catálogo fictício (`src/getter/tools/catalogo.py`).
- Comando `uv run getter "sua pergunta"` usando o loop.
- 21 testes passando, todos sem rede.

Falta:
- Confirmar o comportamento com o modelo real (não há registro desse teste aqui).
- Memória entre perguntas: hoje cada pergunta começa do zero.
- Ferramenta com argumentos, com validação do que o modelo escrever.

## Próximo passo

Rodar `uv run getter "onde guardo PDFs?"` e observar nos logs se o modelo pede
`listar_modulos`. Usa a chave do `.env` e tem custo.

## Git

O loop entrou na `main` pelo PR #1. A ligação do loop com o comando está na branch
`feat/cli-usa-loop`, já enviada ao GitHub, ainda sem PR.

## Para revisar

- Por que o pedido do modelo volta no histórico junto com o resultado?
- Qual a diferença entre timeout e limite de voltas?
- Em aberto: se o modelo pedir duas ferramentas na mesma resposta, o que o código faz?

## Exercício opcional

Escrever a definição de uma ferramenta `somar` com `Ferramenta(...)`.
