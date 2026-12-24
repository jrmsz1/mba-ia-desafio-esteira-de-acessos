# Matriz dos critérios de aceite

Estados: **comprovado** (observado no produto, com a API, os serviços oficiais e o Gemini real, por mim e pelo avaliador independente) ou **pendente**. No GATE04 tudo foi repetido em clone limpo, com a instalação e os comandos do README.

| # | Critério | Passo | Componente | Prova planejada | Estado |
|---|---|---|---|---|---|
| CA-01 | `uv sync` sem erro, ADK exato na série 2 | 1, 12 | `pyproject.toml`, `uv.lock` | Clone limpo no GATE04 | Comprovado |
| CA-02 | README sobe a API na porta 8000 | 1 | `api/`, README | GATE04 | Comprovado |
| CA-03 | `dados/`, `nimbus/` e `testes/` idênticos | 12 | `scripts/integridade.py` | A cada gate | Comprovado |
| CA-04 | Nenhuma chave versionada, `.env.example` com as variáveis | 12 | `.env.example`, `scripts/integridade.py` | A cada gate | Comprovado |
| CA-05 | Pedido completo conclui sem pendência | 2 | `agents/`, `workflows/` | GATE03 | Comprovado |
| CA-06 | Sem time: pergunta e nada criado | 3 | `workflows/` | GATE03 | Comprovado |
| CA-07 | Time inexistente: nova pergunta | 4 | `adapters/` MCP, `workflows/` | GATE03 | Comprovado |
| CA-08 | Consultas em `var/diretorio-consultas.log` | 11 | `adapters/` MCP | GATE03 | Comprovado |
| CA-09 | Diretório só por MCP | 12 | `scripts/integridade.py` | GATE03 | Comprovado |
| CA-10 | Verificador com código 0 em cada admissão | 2, 4, 7, 8 | `domain/`, `adapters/` | GATE02 e GATE03 | Comprovado |
| CA-11 | Acessos calculados em código a partir da política | 12 | `domain/` | Os 12 pares no GATE02 | Comprovado |
| CA-12 | Sensível espera, comuns criados | 5 | `workflows/` | GATE03 | Comprovado |
| CA-13 | A pendência identifica o gestor | 5 | `workflows/`, MCP | GATE03 | Comprovado |
| CA-14 | Recusa conclui sem os sensíveis | 6 | `workflows/` | GATE03 | Comprovado |
| CA-15 | Pendência sobrevive ao reinício | 7 | `persistence/`, sessão ADK | GATE03, com processo derrubado | Comprovado |
| CA-16 | Resposta repetida recebe 409 | 7 | `application/`, `persistence/` | GATE03, inclusive simultânea | Comprovado |
| CA-17 | Conclui com chat fora e nuvem que grava e falha | 8 | `adapters/` | GATE02 | Comprovado |
| CA-18 | Um registro por canal e uma atribuição por papel | 8 | `adapters/` | GATE02 | Comprovado |
| CA-19 | Nenhum efeito `duplicado` | 8 | `adapters/` | GATE02, em todos os modos de falha | Comprovado |
| CA-20 | Chamadas a sistemas diferentes sobrepostas | 2 | `workflows/` | GATE02 | Comprovado |
| CA-21 | Desligamento sem nenhum acesso | 9 | `adapters/`, `domain/` | GATE02 | Comprovado |
| CA-22 | Outras pessoas intactas | 9 | `adapters/` | GATE02 | Comprovado |
| CA-23 | Desligamento conclui com sistema fora do ar | 10 | `adapters/` | GATE02 | Comprovado |
| CA-24 | Trilha com pedido, decisão e chamadas | 11 | `observability/` | GATE03 | Comprovado |
| CA-25 | Trilha disponível após reinício | 7, 11 | `persistence/` | GATE03 | Comprovado |
| CA-26 | Rotas seguem o contrato | 2 a 11 | `api/` | GATE03 | Comprovado |
| CA-27 | README com Arquitetura, Garantias e Como rodar | 12 | README, `scripts/integridade.py` | GATE04 | Comprovado; a publicação do fork depende de autorização |
