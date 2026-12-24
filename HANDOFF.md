# Retomada

Publicado em https://github.com/jrmsz1/mba-ia-desafio-esteira-de-acessos, branch `main` (`origin`). O `upstream` é o repositório oficial, com push desligado. Cada novo push precisa de autorização do proprietário.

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
- [x] GATE04: README final, clone limpo, segurança; avaliação rodada 01 FAIL, corrigida; rodada 02 PASS
- [x] `PASS_GATE04`
- [x] 2026-12-24 Fork público criado e `main` enviada em `e8cfe14`, conferida num clone do fork
- [ ] Enviar o link do fork na plataforma do curso (só o proprietário)

## Para continuar

1. O trabalho está concluído. Os commits depois de `e8cfe14` só atualizam estes registros. O código avaliado é o `3b866fb`; os achados que ficaram estão em `docs/gates/GATE04.md`.
2. Testes: `uv run pytest`, cerca de 10 minutos, sem gastar cota. Eles sobem os próprios serviços: as portas 8100, 8765 e 8001 precisam estar livres.
   Fluxo do avaliador com o Gemini real: `uv run python scripts/fluxo_avaliador.py`.
3. Para repetir as provas do GATE01: os comandos estão em `docs/gates/GATE01.md`. O do Gemini está travado, porque as duas chamadas autorizadas já foram usadas.

No Windows, use `PYTHONUTF8=1` para os scripts de diagnóstico mostrarem acentos.

## Regras que não mudam

`dados/`, `nimbus/` e `testes/` intactos; nenhum import de `nimbus`; diretório só por MCP; `/admin/` só em diagnóstico; o modelo não decide acesso.
