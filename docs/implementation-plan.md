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

## GATE03: integração (concluído, ver [registro](gates/GATE03.md))

Agente Gemini, cliente MCP, grafo completo, pendências, API, trilha, retomada após queda e avaliação por contexto independente.

## GATE04: certificação (concluído, falta publicar; ver [registro](gates/GATE04.md))

1. README final com Arquitetura, Garantias e Como rodar, apontando trechos que existem.
2. Clone limpo, `.env` a partir do `.env.example`, os 12 passos e os 27 critérios. O fluxo gasta cerca de 9 chamadas ao Gemini.
3. Segunda rodada de avaliação independente, sobre o commit final: as correções do GATE03 vieram depois da primeira.
4. Provar Ctrl+C num terminal de verdade.
5. Fork e publicação, só com autorização.
