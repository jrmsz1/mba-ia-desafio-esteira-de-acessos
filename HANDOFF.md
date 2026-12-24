# Retomada

Repositório local: `C:\Projetos\FullCycle\mba-ia-desafio-esteira-de-acessos`, branch `main`. Nada publicado; não há fork. Push só com autorização do proprietário.

## Pontos de controle

- [x] 2026-12-24 Preflight, clone, hashes e cópia do enunciado em `docs/brief.md`
- [x] ADK 2.17.1 fixado; testes oficiais 10 de 10
- [x] Serviços, MCP e verificador
- [x] Contratos ambíguos dos simuladores
- [x] Provas A a E do ADK, com processos separados
- [x] Arquitetura, workflow, idempotência, ADRs, matriz e plano
- [x] Gemini real: 2 de 2 chamadas usadas, `gemini-3.5-flash-lite` escolhido
- [x] `PASS_GATE01`
- [ ] GATE02, aguardando autorização

## Para continuar

1. Começar o GATE02 por `docs/implementation-plan.md`. Ele não usa o Gemini.
2. Subir os serviços, cada um num terminal, na raiz: `uv run nimbus-sistemas` e `uv run nimbus-diretorio`.
3. Para repetir as provas do GATE01: os comandos estão em `docs/gates/GATE01.md`. O do Gemini está travado, porque as duas chamadas autorizadas já foram usadas.

No Windows, use `PYTHONUTF8=1` para os scripts de diagnóstico mostrarem acentos.

## Regras que não mudam

`dados/`, `nimbus/` e `testes/` intactos; nenhum import de `nimbus`; diretório só por MCP; `/admin/` só em diagnóstico; o modelo não decide acesso.
