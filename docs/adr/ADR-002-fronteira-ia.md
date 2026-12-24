# ADR-002: o modelo só lê

**Situação:** aceita, 2026-12-24.

**Decisão.** O agente Gemini recebe texto e devolve cinco campos, todos opcionais. Não tem ferramentas, não vê a política e não conhece os sistemas. A conferência no diretório é feita por código, com cliente MCP próprio.

**Alternativa recusada.** Dar o `McpToolset` ao agente. Funciona, e a prova mostrou que os hooks de ferramenta enxergam a consulta. Mas o modelo decidiria se consulta, gastaria mais cota por pedido, e o enunciado avisa que modelos menores falham depois de chamar ferramenta.

**Consequência.** As consultas MCP feitas por código não passam pelos hooks do ADK. O próprio cliente as grava na trilha.
