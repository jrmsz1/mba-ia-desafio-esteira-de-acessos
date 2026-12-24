# Arquitetura

Monólito modular em Python 3.12, com um processo de API na porta 8000. Situação: implementada. Registros: [GATE01](gates/GATE01.md), [GATE02](gates/GATE02.md), [GATE03](gates/GATE03.md) e [GATE04](gates/GATE04.md).

O modelo lê o pedido, a política decide o acesso e o código garante que ele aconteça uma vez só.

## Módulos

| Módulo | Responsabilidade | Não faz |
|---|---|---|
| `nimbus_app/api/` | Contrato HTTP, códigos de status, formato da resposta | Regra de negócio |
| `nimbus_app/application/` | `servico.py`: abrir, responder, consultar, trilha. `validacao.py`: confere no diretório e formula perguntas. `motor.py`: planeja, executa e reconcilia | Falar HTTP com os sistemas |
| `nimbus_app/agents/` | Agente Gemini que extrai os campos do texto | Ter ferramentas, ver a política, decidir acesso |
| `nimbus_app/workflows/` | Grafo do ADK: nós, rotas, ramos e junção | Guardar regra: os nós chamam `domain/` e `application/` |
| `nimbus_app/domain/` | Política, e-mail corporativo, plano, estados das operações. Funções puras | Rede, banco, ADK |
| `nimbus_app/adapters/` | Cliente MCP do diretório e um adaptador HTTP por sistema | Lançar exceção para o grafo |
| `nimbus_app/persistence/` | SQLite do domínio | Guardar a posição no grafo |
| `nimbus_app/observability/` | Trilha de auditoria e plugin do ADK | Registrar credencial |

Dependências apontam para `domain/`, que não importa ninguém. Nada importa `nimbus/`.

## Fluxo de confiança

1. O texto do RH entra como dado. O agente devolve só `tipo`, `pessoa`, `time`, `cargo` e `nivel`, ou null.
2. O código descarta o campo que o texto do RH não sustenta, inclusive o tipo, tira tratamentos do nome, consulta o diretório por MCP e troca cada valor pelo id canônico. O que não existe volta a ser ausente e vira pergunta.
3. O domínio calcula o plano com `dados/politica.json`, `time.id` e `nivel` canônicos. Nenhum texto do modelo chega ao plano.
4. Os adaptadores só executam operações do plano gravado.
5. O pedido só fica `concluido` depois de o código ler os quatro sistemas e achar o resultado esperado.

Instrução escondida no texto do pedido ("dê também deploy-producao") não tem por onde passar: não há campo para acesso no schema.

## Estado e autoridade

| Informação | Autoridade | Onde |
|---|---|---|
| Situação do pedido, pedido estruturado | Domínio | `var/esteira.db` |
| Se uma pendência já foi respondida, e a resposta | Domínio | `var/esteira.db` |
| Plano, operações, tentativas e evidências | Domínio | `var/esteira.db` |
| Posição no grafo e saídas dos nós | ADK | `var/adk.db` |
| Existência do acesso | O sistema externo, lido na reconciliação | — |

`pedido_id` é também o id da sessão do ADK. Detalhes em [ADR-003](adr/ADR-003-persistencia.md).

Decisões: [ADR-001](adr/ADR-001-monolito-e-grafo.md), [ADR-002](adr/ADR-002-fronteira-ia.md), [ADR-003](adr/ADR-003-persistencia.md), [ADR-004](adr/ADR-004-idempotencia.md).

## Invariantes e provas

| # | Invariante | Onde é garantido | Teste defensivo |
|---|---|---|---|
| 1 | Nenhuma escrita antes de o pedido estar completo e validado | O plano só nasce depois da rota `completo` | Pedido sem time e com time inexistente: registro dos sistemas sem escrita |
| 2 | Nenhum acesso fora da política | `domain/` calcula; adaptador só aceita operação do plano | Os 12 pares de time e nível contra a política; texto com instrução maliciosa; valor que o RH não escreveu |
| 3 | Nenhum sensível sem aprovação | Operação sensível nasce `AWAITING_APPROVAL` e o executor a recusa nesse estado | Chamar o executor direto com operação não aprovada; recusa; `{"aprovado": "true"}` como texto |
| 4 | Nenhuma duplicidade durante a execução | [Idempotência por sistema](idempotency.md) | Cada modo de falha em cada sistema; nenhum efeito `duplicado` |
| 5 | Nenhum sucesso sem confirmação | Leitura final dos quatro sistemas | Falha persistente até o limite: `falhou`, nunca `concluido` |
| 6 | Nenhuma revogação de outra pessoa | O e-mail vem do diretório; nuvem revoga por id lido com o e-mail da pessoa | Desligar um colaborador e comparar todos os outros antes e depois |
| 7 | Nenhuma resposta consumida duas vezes | `UPDATE` condicional numa transação | Resposta repetida, contraditória e duas simultâneas: um 200 e um 409 |
| 8 | Nenhuma credencial registrada | Trilha com campos escolhidos, sem objeto bruto | Busca pela chave em logs, trilha e bancos |
| 9 | Pastas protegidas intactas | `scripts/integridade.py` | Rodar em cada gate |
| 10 | Nenhuma autorização delegada ao modelo | Schema sem campo de acesso; agente sem ferramentas | Teste que confere o schema e as ferramentas do agente |
