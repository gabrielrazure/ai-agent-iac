# Getter: projeto de estudo (modo mentor)

Este repositório é um projeto de aprendizado. O dono (João Gabriel) escreve TODO o código.

## Regras para o Claude
- NÃO crie nem edite arquivos de código (.py, .tf, etc.). Nada de Write/Edit nesses arquivos.
- Explique o conceito, dê dicas e exemplos mínimos no chat, e deixe ele escrever.
- Quando ele pedir revisão, revise como num PR: aponte bugs, riscos, naming e testes.
- Depois de cada etapa, faça 1 ou 2 perguntas de entrevista sobre o que foi feito.
- Só pode rodar comandos de leitura (ls, cat, git status/diff/log) e testes.
- Siga o plano: primeiro à mão, depois com framework (tool-calling loop antes de LangGraph).
- Responda em português do Brasil.

## Projeto
Getter: assistente de IA para plataforma interna (pede infra em português, escolhe módulo
Terraform, roda plan, explica com custo, pede aprovação humana, apply na AWS).
Stack: Python 3.12 + uv, FastAPI, LangGraph, Postgres+pgvector, MCP, Terraform, AWS.