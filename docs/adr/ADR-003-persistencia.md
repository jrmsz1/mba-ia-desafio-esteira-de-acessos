# ADR-003: dois bancos, uma autoridade para cada fato

**Situação:** aceita, 2026-12-24.

**Decisão.** `SqliteSessionService` do ADK guarda a sessão e a posição no grafo. Um SQLite do domínio guarda pedido, pendência, resposta, plano, operações e trilha. `pedido_id` é o id da sessão, e o id da pendência é o `interrupt_id`.

**Por que não só o ADK.** O ADK 2.17.1 aceita em silêncio a resposta repetida ou contraditória a uma pendência já respondida. Nada se repete, mas também não há erro. O `409` exige um registro próprio de consumo.

**Responder uma pendência**

1. Numa transação, `UPDATE pendencia SET estado='respondida' WHERE id=? AND pedido_id=? AND estado='aberta'`. Zero linhas é `409`.
2. Entregar a resposta ao ADK como `FunctionResponse` com o mesmo id.
3. No fim da execução, gravar a próxima pendência ou a conclusão.

**Queda entre os passos.** Se a API cair depois do 1 e antes do 2, a pendência está respondida no domínio e aberta no ADK. Na subida, o código procura essa diferença e entrega a resposta guardada. Se cair antes do 3, a pendência nova existe só no ADK, e a consulta a recria a partir da sessão, com o mesmo id.

**Falha ao ler a resposta.** Se o modelo ou o diretório falharem depois do passo 1, e nada tiver sido planejado, a pergunta volta como pendência nova do domínio (`{pedido}-repetir-N`). A resposta a ela entra na mesma sessão como texto novo, e o estado da sessão conserva os campos já conferidos.

**Fora de escopo.** Reinício no meio da criação dos acessos, como diz o enunciado. O registro de operações deixa o caso recuperável, mas não há retomada automática prevista.

**Alternativa recusada.** Um banco só para os dois. As tabelas do ADK são dele e mudam com a versão.
