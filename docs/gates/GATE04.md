# GATE04: certificação

**Data:** 2026-12-24. **Veredito:** `PASS_GATE04`. Publicado no mesmo dia, com autorização do proprietário, em https://github.com/jrmsz1/mba-ia-desafio-esteira-de-acessos (`e8cfe14`).

Código do produto avaliado: commit `3b866fb`. Depois dele só mudaram documentos em `docs/`, `HANDOFF.md` e `project-state.json`.

## Provas

| Prova | Resultado |
|---|---|
| Clone limpo com os comandos do README, passos 1 a 11, Gemini real (commit `7f316e0`) | Aprovado |
| Ctrl+C real num console próprio, com pedido à espera do gestor | API encerra em 0,26 s; pedido idêntico depois do reinício; repetição recebe `409` |
| Exemplos do README em bash e PowerShell | Funcionam. O de bash quebrava acentos no Git Bash e foi corrigido |
| [Avaliação independente, rodada 01](../evaluations/GATE04-rodada-01.md), commit `4d74926` | **FAIL**: "Sr. Paulo Lima" virou `sr.lima@nimbus.dev` |
| [Avaliação independente, rodada 02](../evaluations/GATE04-rodada-02.md), commit `3b866fb` | **PASS**: 12 passos e a frase do Sr. Paulo Lima com o Gemini real |
| `uv run pytest` no commit `3b866fb` | 242 de 242 |
| Defeitos plantados nas correções | 4 de 4 acusados pelos testes |
| `scripts/integridade.py`, que agora confere arquivos e trechos do README | OK |

Chamadas ao Gemini no gate: 38 de 40 autorizadas (13 da certificação, 14 da rodada 01, 11 da rodada 02).

## Segurança

- Chave ausente do histórico do Git, de `var/` e da trilha.
- `certifi` e `pyjwt` tinham vulnerabilidades conhecidas e foram atualizados. O `pip-audit` seguinte não achou nenhuma.
- A API escuta só em `127.0.0.1`. Não há autenticação, como define o enunciado.

## Achados que ficaram

Todos baixos, vistos na rodada 02 só com modelo falso. Não foram corrigidos para não alterar o código aprovado.

- Título fora da lista e sem ponto ("Exmo Sr Caio Lima", "Ms Ana Lima") ainda pode virar o primeiro nome.
- Se o modelo inventar time "Dados" para "engenheira plena de dados", ou cortar "Ana Souza Melo" para "Ana Souza", o filtro não percebe.
- "Fim de contrato" ou "vai embora" geram uma pergunta; responder "desligamento" resolve.
- Dois pedidos iguais ao mesmo tempo podem duplicar. O enunciado e o README limitam a um pedido por vez.
- Um import sem uso em `nimbus_app/domain/diretorio.py`.

## Não verificado

Linux e macOS; prazo de 5 minutos por operação em execução real; medição das 30 frases depois da mudança na instrução do agente.
