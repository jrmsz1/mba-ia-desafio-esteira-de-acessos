# ADR-004: ler antes de escrever, reconciliar antes de repetir

**Situação:** aceita, 2026-12-24.

**Decisão.** A repetição fica no adaptador de cada sistema, com o contrato daquele sistema, e não no `RetryConfig` do ADK. Os detalhes estão em [idempotency.md](../idempotency.md).

**Por que não o `RetryConfig`.** Ele repete o nó inteiro. No nó da nuvem, isso refaria papéis já criados e não saberia a diferença entre `503` e `504`.

**Consequência.** Os nós do ADK nunca lançam exceção por falha de sistema: devolvem o resultado. O `RetryConfig` continua possível para o agente, que não tem efeito externo.
