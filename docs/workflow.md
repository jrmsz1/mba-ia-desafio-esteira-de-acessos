# Workflow

Grafo do ADK 2.17.1. O desenho abaixo foi exercitado, com modelo falso e efeitos de mentira, em `scripts/gate01/grafo.py`.

```mermaid
flowchart TD
  I[interpretar: agente Gemini] --> V[validar: MCP]
  V -->|falta| P[/perguntar: RequestInput/]
  P --> R[ler_resposta] --> I
  V -->|admissao| PL[planejar: política]
  PL --> E[email] & G[github] & C[chat] & N[nuvem]
  E & G & C & N --> J[juntar: JoinNode]
  J --> S{há sensível?}
  S -->|não| K[reconciliar]
  S -->|sim| A[/pedir_aprovacao: RequestInput/]
  A --> D[decidir]
  D -->|aprovado| PS[conceder sensíveis] --> K
  D -->|recusado| K
  V -->|desligamento| RV[planejar revogação] --> E2[email] & G2[github] & C2[chat] & N2[nuvem] --> J2[juntar] --> K
  K --> F[concluir ou falhar]
```

## Nós

| Nó | Tipo | O que faz |
|---|---|---|
| `interpretar` | Agente | Extrai campos do texto. Na volta do ciclo, lê só a resposta do RH |
| `validar` | Código | Funde o que chegou com o que já se sabia, consulta o MCP e troca por ids canônicos. Escolhe a rota |
| `perguntar`, `pedir_aprovacao` | `RequestInput` | Param o pedido e carregam os dados da pendência |
| `planejar` | Código | Aplica a política e grava as operações |
| `email`, `github`, `chat`, `nuvem` | Código, em paralelo | Executam as operações do seu sistema, uma de cada vez |
| `juntar` | `JoinNode` | Espera os quatro |
| `decidir` | Código | Só `aprovado` igual a `true` libera |
| `reconciliar`, `concluir` | Código | Leem os sistemas, comparam com o plano e definem a situação |

## Decisões que saíram das provas

- **A aprovação vem depois da junção.** O ADK também deixa pausar um ramo só, e os irmãos terminam. Mas uma única pendência depois da junção é mais simples e garante que os acessos comuns já existem quando a API responde.
- **A pergunta é um ciclo do grafo**, com `interrupt_id` novo a cada volta. Cada resposta humana gera uma chamada ao modelo, e a retomada não repete as anteriores.
- **O agente não valida.** A resposta "É do time Jurídico" é extraída como `Jurídico` e reprovada pelo MCP no nó seguinte.
- **Ramo não lança exceção.** Exceção num ramo cancela os irmãos no meio da chamada HTTP, o pior momento. O adaptador devolve um resultado de falha e a decisão fica para depois da junção.
- **Saída ruim do modelo é tratada antes de `validar`.** Valor fora do schema lança `ValidationError` e derruba o fluxo; resposta vazia chega como `None`. O GATE03 definirá repetição limitada e, depois dela, uma pergunta ao RH.
