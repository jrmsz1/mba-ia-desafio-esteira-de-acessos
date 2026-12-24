# Plano de implementação

## GATE02: motor determinístico de acessos (concluído, ver [registro](gates/GATE02.md))

Sem modelo e sem API. Entrada: pedido já canônico. Saída: acessos corretos, provados contra os simuladores.

1. `nimbus_app/` criado e incluído no pacote do `pyproject.toml`; `httpx` já está declarado.
2. `domain/`: e-mail corporativo, leitura da política, plano, sensíveis e estados das operações.
3. `persistence/`: esquema SQLite e registro de operações.
4. `adapters/`: um por sistema, com o ciclo de [idempotência](idempotency.md).
5. Ramos paralelos e junção no ADK, com os adaptadores reais.
6. Revogação completa e reconciliação final.

Provas para sair:

- os 12 pares de time e nível conferidos pelo verificador oficial;
- cada sistema em `indisponivel`, `grava_e_falha` e `lento`, na criação e na remoção, sem nenhum efeito `duplicado`;
- timeout do próprio cliente, com reconciliação;
- falha que não acaba leva a `falhou`, nunca a `concluido`;
- operação sensível não aprovada recusada pelo executor;
- desligamento com os outros colaboradores comparados antes e depois;
- repetir um plano concluído não gera escrita.

## GATE03: integração

Agente Gemini, cliente MCP, grafo completo, pendências, API, trilha, retomada após queda e avaliação por contexto independente. Desenvolver com `gemini-3.5-flash-lite` e validar também com `gemini-3.8-flash`. Herdado do GATE02: conferir o homônimo também no diretório, tratar `ConflitoDeIdentidade` no grafo e só marcar `concluido` com reconciliação conforme. Pontos abertos: repetição limitada para saída inválida do modelo; medir a troca de cargo e nível com várias frases, dentro de um limite de chamadas combinado.

## GATE04: certificação

Clone limpo, os 12 passos do avaliador, os 27 critérios, README final e publicação com autorização.
