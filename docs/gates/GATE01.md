# GATE01: fundação e validação do framework

**Data:** 2026-12-24. **Veredito:** ver o fim do arquivo.

## Base

| Item | Valor |
|---|---|
| Repositório oficial | `devfullcycle/mba-ia-desafio-esteira-de-acessos`, commit `9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e`, tree `2243c788d277cae59677c08b10b884590e431d69` |
| `dados/` | `e14664cf4c2f31085fa6ac157413f2a1ec13d09a` |
| `nimbus/` | `989b0d6c4d18e57837ba1ecd3b5d502aff0585a8` |
| `testes/` | `6a52be9383eb083b88c0ae567fda4df973fb4be4` |
| Ambiente | Windows 11 nativo, Python 3.12.10, uv 0.13.9, sem Docker |
| ADK | `google-adk==2.17.1`, com `google-genai` 3.12.0 e `mcp` 1.30.0 |

O remoto `upstream` aponta para o oficial, com push desligado. Não há fork.

## Provas

| Prova | Comando | Resultado |
|---|---|---|
| Testes oficiais dos simuladores | `uv run pytest -q` | 10 de 10 |
| Serviços, MCP e verificador | `uv run python scripts/gate01/servicos.py` | OK, 4 ferramentas, 5 consultas no log |
| Contratos ambíguos | `uv run python scripts/gate01/contratos.py` | OK, nenhum `duplicado` |
| Grafo, `RequestInput`, reinício, schema e hooks | `uv run python scripts/gate01/prova_adk.py` | OK |
| Hooks de ferramenta MCP | `uv run python scripts/gate01/prova_mcp_hooks.py` | OK |
| Integridade e segredos | `uv run python scripts/integridade.py` | OK |
| Gemini real | `uv run python scripts/gate01/gemini.py` | **Pendente: falta a chave no `.env`** |

Nas provas do ADK só o modelo é falso. Grafo, Runner, sessão SQLite e plugins são os reais. Cada passo do pedido rodou num processo novo, encerrado com `os._exit`.

## Achados

1. **O ADK aceita em silêncio a resposta repetida ou contraditória.** Nada se repete, mas não há erro. O `409` é responsabilidade do domínio.
2. **Exceção num ramo cancela os irmãos** no meio da chamada. Adaptadores devolvem resultado em vez de lançar.
3. **Valor fora do schema derruba o workflow** com `ValidationError`; resposta vazia chega como `None` ao nó seguinte.
4. **A saída do agente aparece em `on_event`** com `event.output` preenchido. O enunciado avisa do contrário, talvez por causa de uma versão anterior. A trilha não vai depender disso: o nó `validar` grava o pedido extraído.
5. **Consulta MCP feita por código não passa pelos hooks.** Feita por `McpToolset`, passa.
6. **O simulador grava antes de esperar.** Timeout do cliente deve ser lido como "provavelmente gravou".
7. **`localhost` custa cerca de 250 ms a mais** por conexão nova no Windows, porque os servidores só escutam em IPv4.
8. **O SDK prefere `GOOGLE_API_KEY` a `GEMINI_API_KEY`.** O projeto usa só a primeira, e o `.env` vence a variável herdada.

## O que cada hook enxerga

| Informação | Hook |
|---|---|
| Texto do pedido e resposta humana | `on_user_message_callback` |
| Saída bruta do modelo, tokens, modelo efetivo | `after_model_callback` |
| Pedido estruturado | `on_event_callback`, no evento do agente |
| Pausa | `on_event_callback`, como chamada `adk_request_input` |
| Fim, saída e rota de cada nó | `on_event_callback` |
| Consulta MCP por ferramenta do agente | `before_tool_callback` e `after_tool_callback` |
| Consulta MCP e chamadas HTTP por código | Nenhum: gravação explícita |

## Limitações

- O schema foi provado com a validação do ADK sobre respostas simuladas. O comportamento do Gemini real depende da prova pendente.
- Queda no meio dos ramos não foi provada. Está fora do escopo do enunciado.
- Provado só no Windows.

## Veredito

`INCONCLUSIVE_GATE01`: tudo o que não depende da chave passou; falta a extração real com o Gemini.
