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
- [x] GATE02: motor, adaptadores, registro de operações e revogação; 91 testes
- [x] `PASS_GATE02`
- [ ] GATE03, aguardando autorização

## Para continuar

1. Começar o GATE03 por `docs/implementation-plan.md`. Combinar antes quantas chamadas ao Gemini ele pode fazer.
2. Testes: `uv run pytest`, cerca de 7 minutos. Eles sobem e apagam o próprio `nimbus-sistemas`; a porta 8100 precisa estar livre.
3. Para repetir as provas do GATE01: os comandos estão em `docs/gates/GATE01.md`. O do Gemini está travado, porque as duas chamadas autorizadas já foram usadas.

No Windows, use `PYTHONUTF8=1` para os scripts de diagnóstico mostrarem acentos.

## Regras que não mudam

`dados/`, `nimbus/` e `testes/` intactos; nenhum import de `nimbus`; diretório só por MCP; `/admin/` só em diagnóstico; o modelo não decide acesso.
