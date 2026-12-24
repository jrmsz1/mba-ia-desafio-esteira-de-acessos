# GATE03: integração

**Data:** 2026-12-24. **Veredito:** `PASS_GATE03`.

## O que existe

| Parte | Arquivo |
|---|---|
| Agente que lê o pedido | `nimbus_app/agents/leitor.py` |
| Diretório por MCP | `nimbus_app/adapters/diretorio.py` |
| Conferência e perguntas ao RH | `nimbus_app/application/validacao.py`, `nimbus_app/domain/diretorio.py` |
| Grafo completo | `nimbus_app/workflows/esteira.py` |
| Pendências, `409` e retomada | `nimbus_app/application/servico.py`, `nimbus_app/persistence/banco.py` |
| API | `nimbus_app/api/app.py`, comando `uv run esteira-api` |
| Plugin da trilha | `nimbus_app/observability/plugin.py` |

## Provas

| Prova | Resultado |
|---|---|
| Passos 1 a 11 do avaliador com o Gemini real, `scripts/fluxo_avaliador.py` | Aprovado, 9 chamadas |
| 30 frases no `gemini-3.5-flash-lite`, `scripts/gate03/medir_modelo.py` | 30 como esperado, nenhum valor válido trocado, mediana de 0,8 s |
| Avaliação independente, [rodada 01](../evaluations/GATE03-rodada-01.md), commit `888a124` | PASS, sem achado grave |
| 4 pedidos reais depois das correções | 4 corretos, nenhum descarte indevido |
| `uv run pytest` | 163 de 163 em 9 min 30 s, mais 1 teste acrescentado depois e rodado à parte |

Chamadas ao Gemini no gate: 59 de 60 autorizadas. Duas receberam `503` do Google, e a repetição automática resolveu.

## Achados da avaliação

| # | Gravidade | Achado | Destino |
|---|---|---|---|
| 1 | Média | Falha do modelo ao ler uma resposta encerrava o pedido | Corrigido: a pergunta volta, com id novo |
| 2 | Média | Diretório fora do ar depois dos acessos comuns impedia pedir a aprovação | Corrigido: o gestor é lido na validação |
| 3 | Baixa | Valor inventado pelo modelo podia criar conta | Corrigido: o que não está no texto do RH é descartado |
| 4 | Baixa | Recusar um segundo pedido igual, depois de aprovar o primeiro, termina em `falhou` | Mantido: a pessoa ficou com acesso que este pedido recusou, e dizer `concluido` esconderia isso |
| 5 | Baixa | Homônimo sem saída, mesmo depois de `/admin/reset` | Corrigido em parte: só conta se a conta ainda existe. O homônimo real continua sem endereço previsto na regra 3 |
| 6 | Baixa | Time do GitHub ou canal fora da política não é visto no desligamento | Mantido: o enunciado limita a busca à política, e os sistemas não listam por pessoa |
| 7 | Baixa | Desiste depois de 300 s por operação | Mantido: é preciso um fim, e o resultado é `falhou`, nunca sucesso |
| 8 | Baixa | `pedido` mostrava dado não conferido quando faltava o tipo | Corrigido |
| 9 | Baixa | Espaço duplo no nome; `422` em pedido inexistente; sobrenome "Júnior" | Os dois primeiros corrigidos; o terceiro é a leitura literal da regra 3 |

**As correções vieram depois da avaliação.** Elas têm testes próprios, mas não passaram por avaliador independente. O GATE04 prevê a segunda rodada.

## Limitações

- 34 frases reais não garantem as próximas. Um nível válido e errado, se o RH tiver escrito os dois no texto, ainda passaria.
- O filtro de valor inventado compara palavras: um time que o RH escreveu errado e o modelo corrigiu vira pergunta.
- Reinício no meio da criação dos acessos termina em `falhou`. Está fora do escopo do enunciado.
- Provado só no Windows. O README ainda é o enunciado.
