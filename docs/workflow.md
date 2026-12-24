# Workflow

Grafo do ADK 2.17.1, em `nimbus_app/workflows/esteira.py`.

```mermaid
flowchart TD
  I[interpretar: agente Gemini] --> V[validar: MCP]
  V -->|falta| P[/perguntar: RequestInput/]
  P --> R[ler_resposta] --> I
  V -->|admissao ou desligamento| PL[planejar: política]
  PL -->|admissao| E[criar_email] & G[criar_github] & C[criar_chat] & N[criar_nuvem]
  E & G & C & N --> J[juntar_criados] --> S[conferir_sensiveis]
  S -->|seguir| K[concluir: reconciliação]
  S -->|aprovar| A[/pedir_aprovacao: RequestInput/]
  A --> D[decidir]
  D -->|aprovado| PS[conceder] --> K
  D -->|recusado| K
  PL -->|desligamento| E2[revogar_email] & G2[revogar_github] & C2[revogar_chat] & N2[revogar_nuvem]
  E2 & G2 & C2 & N2 --> J2[juntar_revogados] --> K
```

## Nós

| Nó | Tipo | O que faz |
|---|---|---|
| `interpretar` | Agente | Extrai campos do texto. Na volta do ciclo, lê a pergunta feita e a resposta do RH |
| `validar` | Código | Funde o que chegou com o que já se sabia, descarta o que o RH não escreveu, consulta o MCP e escolhe a rota |
| `perguntar`, `pedir_aprovacao` | `RequestInput` | Param o pedido e carregam os dados da pendência |
| `planejar` | Código | Aplica a política e grava as operações |
| `criar_*`, `revogar_*` | Código, em paralelo | Executam as operações do seu sistema, uma de cada vez |
| `juntar_*` | `JoinNode` | Esperam os quatro |
| `conferir_sensiveis` | Código | Só chama o gestor se os acessos comuns deram certo e há o que aprovar |
| `decidir`, `conceder` | Código | Só `aprovado` igual a `true` libera; a concessão também atende os quatro sistemas em paralelo |
| `concluir` | Código | Lê os sistemas, compara com o plano e define `concluido` ou `falhou` |

## Decisões que saíram das provas

- **A aprovação vem depois da junção.** O ADK também deixa pausar um ramo só, e os irmãos terminam. Mas uma única pendência depois da junção é mais simples e garante que os acessos comuns já existem quando a API responde.
- **A pergunta é um ciclo do grafo**, com `interrupt_id` novo a cada volta. Cada resposta humana gera uma chamada ao modelo, e a retomada não repete as anteriores.
- **O agente não valida.** A resposta "É do time Jurídico" é extraída como `Jurídico` e reprovada pelo MCP no nó seguinte.
- **Ramo não lança exceção.** Exceção num ramo cancela os irmãos no meio da chamada HTTP, o pior momento. O adaptador devolve um resultado de falha e a decisão fica para depois da junção.
- **Tropeço do modelo é repetido no nó do agente**, até 4 vezes: erro da API, saída fora do schema e resposta vazia. Se não passar, o pedido novo termina em `falhou`, sem nada criado.
- **Falha ao ler uma resposta devolve a pergunta**, com id novo. O RH não perde o pedido por um problema nosso. O id anterior continua respondendo `409`.
- **O gestor é lido junto com o time**, na validação. Uma queda do diretório durante a criação não atrapalha o pedido de aprovação.
