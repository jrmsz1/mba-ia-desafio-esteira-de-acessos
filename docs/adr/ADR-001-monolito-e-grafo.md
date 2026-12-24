# ADR-001: monólito modular com o grafo do ADK

**Situação:** aceita, 2026-12-24.

**Decisão.** Um processo FastAPI com o `Workflow` do ADK 2.17.1 como orquestrador. SQLite como banco. Sem fila, Docker ou serviço extra.

**Motivo.** O enunciado pede um pedido por vez, uma API síncrona e um comando para subir. O grafo já dá paralelismo, junção, pausa e retomada, provados no GATE01.

**Versão.** `google-adk==2.17.1`, a mais nova da série 2 na data. É recente (2026-12-17), então as provas do GATE01 devem rodar de novo a qualquer troca de versão.

**Consequência.** Dois processos da API sobre o mesmo banco não são suportados.
