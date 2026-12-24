# Retomada

Repositório local: `C:\Projetos\FullCycle\mba-ia-desafio-esteira-de-acessos`, branch `main`. Nada publicado; não há fork. Push só com autorização do proprietário.

## Pontos de controle

- [x] 2026-12-24 Preflight, clone, hashes e cópia do enunciado em `docs/brief.md`
- [x] ADK 2.17.1 fixado; testes oficiais 10 de 10
- [x] Serviços, MCP e verificador
- [x] Contratos ambíguos dos simuladores
- [x] Provas A a E do ADK, com processos separados
- [x] Arquitetura, workflow, idempotência, ADRs, matriz e plano
- [ ] Gemini real
- [ ] Veredito final do GATE01

## Para continuar

1. Preencher `GOOGLE_API_KEY` no `.env` (já criado, fora do Git).
2. Subir os serviços, cada um num terminal, na raiz: `uv run nimbus-sistemas` e `uv run nimbus-diretorio`.
3. `uv run python scripts/gate01/gemini.py listar`, escolher um modelo Flash ou Flash-Lite e rodar `uv run python scripts/gate01/gemini.py extrair <modelo>`. O script para na segunda chamada, contada em `var/gate01-gemini.jsonl`.
4. Registrar modelo, latência e tokens em `docs/gates/GATE01.md`, atualizar `project-state.json` e fechar o veredito.

No Windows, use `PYTHONUTF8=1` para os scripts de diagnóstico mostrarem acentos.

## Regras que não mudam

`dados/`, `nimbus/` e `testes/` intactos; nenhum import de `nimbus`; diretório só por MCP; `/admin/` só em diagnóstico; o modelo não decide acesso.
