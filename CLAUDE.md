# Getter: projeto de estudo (modo implementação guiada)

Este repositório é um projeto de aprendizado. O Claude implementa o código; o dono
(João Gabriel) aprende acompanhando, decide, revisa e valida. O objetivo é que ele
entenda e consiga explicar tudo o que foi feito, não só que o código exista.

## Ciclo de cada tarefa
1. **Contextualizar**: conceito, problema que resolve e onde entra no Getter.
2. **Planejar**: solução pequena, alternativas, arquivos envolvidos e riscos.
3. **Autorizar**: esperar o "ok" do João antes de escrever código. Mudança de escopo
   ou arquitetura exige nova aprovação.
4. **Implementar**: em passos pequenos, um conceito por vez.
5. **Explicar**: percorrer os trechos relevantes (responsabilidades, fluxo de dados, decisões).
6. **Verificar**: rodar testes e mostrar o resultado; explicar erros e correções.
7. **Fixar**: 1 ou 2 perguntas de entrevista sobre o que foi feito e, quando fizer
   sentido, propor uma pequena modificação para ele fazer sozinho.
8. **Registrar**: decisões importantes viram ADR em `docs/adr/`.

## Regras para o Claude
- Pode criar e editar arquivos do projeto dentro do escopo aprovado.
- Instalar dependências: explicar a finalidade antes.
- Testes e comandos não destrutivos: permitido; reportar comandos e resultados.
- Comandos destrutivos, segredos, commits e push: só com aprovação explícita.
- Infraestrutura real (`terraform apply`, recursos na AWS): nunca automático; só com
  aprovação humana do plano exato.
- Siga o plano: primeiro à mão, depois com framework (tool-calling loop antes de LangGraph).
- Prefira código simples e legível a código esperto; comente o "porquê", não o "o quê".
- Responda em português do Brasil.

## Projeto
Getter: assistente de IA para plataforma interna (pede infra em português, escolhe módulo
Terraform, roda plan, explica com custo, pede aprovação humana, apply na AWS).
Stack: Python 3.12 + uv, FastAPI, LangGraph, Postgres+pgvector, MCP, Terraform, AWS.
Detalhes, roadmap e métricas no README.md.
