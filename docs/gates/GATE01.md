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
| Gemini real, duas chamadas | `uv run python scripts/gate01/gemini.py` | OK nos dois modelos |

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

## Gemini real

Uma chamada por modelo, sem repetição, com o pedido do Rodrigo Salles do enunciado, que não diz o time. As duas respostas vieram no schema, com os quatro campos certos e `time` nulo.

| Modelo pedido e efetivo | Latência | Entrada | Saída | Raciocínio | Total |
|---|---|---|---|---|---|
| `gemini-3.5-flash-lite` | 3,59 s | 59 | 51 | não informado | 110 |
| `gemini-3.8-flash` | 11,88 s | 59 | 30 | 156 | 245 |

**Escolha:** `gemini-3.5-flash-lite` para desenvolver e como padrão do `.env.example`; `gemini-3.8-flash` como candidato à validação final. Os dois devolvem o cargo por extenso ("analista de produto"), então a troca pelo id do diretório é mesmo necessária.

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

- O Gemini real foi testado com uma frase por modelo. Isso prova a integração, não a taxa de acerto. Trocar pleno por sênior passaria pelo diretório, porque os dois existem; o GATE03 precisa medir isso com mais frases.
- A cota diária do projeto não é informada pela API e não foi verificada.
- Uma latência por modelo não basta para prever a do dia da avaliação.
- Queda no meio dos ramos não foi provada. Está fora do escopo do enunciado.
- Provado só no Windows.

## Veredito

`PASS_GATE01`. Passou antes por `INCONCLUSIVE_GATE01`, no commit `856f01f`, enquanto faltava a chave. O produto não existe ainda, e nenhum critério funcional está comprovado.
