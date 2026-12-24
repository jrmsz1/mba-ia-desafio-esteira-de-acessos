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
- [x] GATE03: agente, MCP, grafo, API e trilha; fluxo do avaliador com Gemini real; avaliação independente rodada 01 PASS; correções aplicadas
- [x] `PASS_GATE03`
- [ ] GATE04, aguardando autorização

## Para continuar

1. Começar o GATE04 por `docs/implementation-plan.md`. Combinar antes as chamadas ao Gemini: o fluxo gasta cerca de 9, e uma avaliação independente até 15.
2. Testes: `uv run pytest`, cerca de 10 minutos, sem gastar cota. Eles sobem os próprios serviços: as portas 8100, 8765 e 8001 precisam estar livres.
   Fluxo do avaliador com o Gemini real: `uv run python scripts/fluxo_avaliador.py`.
3. Para repetir as provas do GATE01: os comandos estão em `docs/gates/GATE01.md`. O do Gemini está travado, porque as duas chamadas autorizadas já foram usadas.

No Windows, use `PYTHONUTF8=1` para os scripts de diagnóstico mostrarem acentos.

## Regras que não mudam

`dados/`, `nimbus/` e `testes/` intactos; nenhum import de `nimbus`; diretório só por MCP; `/admin/` só em diagnóstico; o modelo não decide acesso.
