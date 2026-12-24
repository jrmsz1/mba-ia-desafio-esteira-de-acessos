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

Abra o Claude Code na raiz deste repositório e comece por este arquivo.

1. **Estado:** trabalho concluído. O código avaliado é o `3b866fb`; os commits depois de `e8cfe14` só atualizam registros. `git status -sb` mostra se algum ainda não foi enviado.
2. **Falta:** o proprietário enviar o link do fork na plataforma do curso.
3. **Achados que ficaram,** todos baixos: `docs/gates/GATE04.md`. Corrigir qualquer um muda o código avaliado e pede nova avaliação.
4. **Gemini:** 38 das 40 chamadas do GATE04 foram usadas. Combine um novo limite antes de rodar algo com o modelo real.

Depois de reiniciar a máquina, nada precisa estar no ar para continuar. Para usar a esteira, suba os três comandos da seção Como rodar do `README.md`; a chave continua no `.env`, fora do Git.

| Verificação | Comando |
|---|---|
| Pastas protegidas, segredos e trechos do README | `uv run python scripts/integridade.py` |
| Testes, sem cota, cerca de 10 minutos, com as portas 8001, 8100 e 8765 livres | `uv run pytest` |
| Fluxo do avaliador, cerca de 10 chamadas ao Gemini, com as portas 8000, 8100 e 8765 livres | `uv run python scripts/fluxo_avaliador.py` |

No Windows, use `PYTHONUTF8=1` para os scripts de diagnóstico mostrarem acentos.

## Regras que não mudam

`dados/`, `nimbus/` e `testes/` intactos; nenhum import de `nimbus`; diretório só por MCP; `/admin/` só em diagnóstico; o modelo não decide acesso.
