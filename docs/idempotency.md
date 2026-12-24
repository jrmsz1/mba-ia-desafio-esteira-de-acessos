# Idempotência e reconciliação

Implementado em `nimbus_app/application/motor.py` (`_ate_confirmar`) e `nimbus_app/adapters/sistemas.py`. Base: leitura de `nimbus/sistemas.py` e provas em `scripts/gate01/contratos.py` e `tests/test_motor.py`.

## Fatos provados

1. O simulador aplica o efeito **no começo** da chamada, espera cerca de 800 ms e só então responde. Um timeout do cliente quase sempre significa efeito aplicado.
2. O servidor termina a chamada mesmo com o cliente desconectado.
3. A leitura mostra o efeito na hora, antes de a escrita responder e antes de ela aparecer em `/admin/registro`.
4. `503` não tem efeito. `504` tem.
5. O modo `lento` também grava no começo.

## Registro de operações

`operation_id = {pedido_id}:{acao}:{sistema}:{recurso}`, estável entre tentativas e retomadas. Campos: pedido, sistema, ação, e-mail, recurso canônico, sensível, estado, tentativas, resultado e evidência.

```mermaid
stateDiagram-v2
  [*] --> PLANNED
  [*] --> AWAITING_APPROVAL: sensível
  AWAITING_APPROVAL --> PLANNED: aprovado
  AWAITING_APPROVAL --> SKIPPED_DENIED: recusado
  PLANNED --> IN_PROGRESS
  PLANNED --> SUCCEEDED: a leitura mostra que já estava
  IN_PROGRESS --> RECONCILING: 2xx, 504, timeout, conexão perdida
  IN_PROGRESS --> RETRY_PENDING: 503, conexão recusada
  IN_PROGRESS --> FAILED: recusa definitiva, como 422
  RECONCILING --> SUCCEEDED: a leitura mostra o efeito
  RECONCILING --> RETRY_PENDING: a leitura não mostra
  RETRY_PENDING --> IN_PROGRESS
  RETRY_PENDING --> FAILED: prazo esgotado
```

`READY`, sugerido no gate, saiu: seria igual a `PLANNED`. `IN_PROGRESS` é gravado **antes** da chamada. Quem encontra esse estado depois de uma queda trata como ambíguo e reconcilia. O registro ajuda a recuperar, mas quem prova o acesso é a leitura do sistema.

## Regra geral

Um só ciclo para criar e revogar, nos quatro sistemas: ler; se já está como deve, encerrar; se não, escrever e voltar a ler. **Nem um `201` encerra a operação: só a leitura.** Consulta sem resposta é "não sei", nunca "não tem".

| Sistema | Criar | Resultado ambíguo | Remover |
|---|---|---|---|
| E-mail | `POST`. `201` criou | Ler a lista. `409` depois de uma tentativa ambígua é o sucesso dela | `DELETE`. `204` e `404` servem: a conta não existe |
| GitHub | `PUT`, idempotente | Repetir é seguro | `DELETE` sempre `204`; conferir pela lista |
| Chat | `POST` com `Idempotency-Key` igual ao `operation_id` | Repetir com a mesma chave | `DELETE` por e-mail; conferir pela lista |
| Nuvem | Ler por e-mail; `POST` só se o papel não estiver lá | **Nunca** repetir sem ler antes | Ler os ids do e-mail e remover cada um; `404` serve; ler de novo até vir vazio |

- **Chat também lê antes.** A chave protege a repetição dentro do pedido, mas não um segundo pedido igual, que teria outra chave e duplicaria. A remoção também apaga as chaves.
- **Nuvem é um recurso por vez.** Assim, entre a leitura e a escrita não há outra escrita nossa para o mesmo papel.
- **Silêncio na nuvem:** depois de uma criação sem confirmação, o código só observa por 3 s antes de poder escrever de novo. O mesmo vale para uma operação encontrada em curso depois de uma queda.
- **Desligamento:** cada ramo primeiro descobre o que a pessoa tem e só remove isso. GitHub e chat são percorridos por todos os times e canais da política. Na nuvem sai tudo o que a leitura mostrar para o e-mail, mesmo fora da política ou repetido.

## Conta que já existia

Uma conta de e-mail anterior à primeira tentativa pode ser de um homônimo: "Ana Maria Souza" e "Ana Souza" dão o mesmo endereço, e a consulta de e-mail não traz o nome. Antes de planejar, o código procura o e-mail no diretório e nos pedidos anteriores; estes só contam se ainda houver algum acesso naquele e-mail, em qualquer dos quatro sistemas. Havendo outra pessoa, o RH é avisado e nada é criado. Sem conflito, a conta é adotada e a trilha registra que já existia. A regra 3 não prevê outro endereço, então um homônimo de verdade não tem como ser admitido pela esteira.

## Prazos e repetição

Espera de leitura longa (60 s), porque o servidor sempre responde. Repetição com espera crescente de 0,2 s a 5 s, limitada por prazo de operação de 5 minutos e não por poucas tentativas: o enunciado manda insistir. Esgotado o prazo, a operação fica `FAILED` e a reconciliação não autoriza concluir. Os valores estão em `Prazos` e bastaram em todos os cenários provados.

## Limites reais

- **Não existe execução exatamente uma vez na nuvem.** Sem chave no servidor, ler e depois escrever não é atômico. Vale porque há um só escritor (um processo, um pedido por vez) e porque o efeito aparece na leitura assim que a chamada chega.
- Se uma requisição ficasse presa na rede e chegasse depois da nossa leitura, a repetição duplicaria. Em `localhost`, com a espera de leitura longa, isso não foi observado; num sistema real seria um risco aberto.
- Os simuladores vivem em memória. Reiniciá-los apaga os acessos, e o registro local passa a discordar deles. Vale a leitura.
