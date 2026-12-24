# Relatório de avaliação independente: GATE04

- **Data:** 2026-12-24
- **Commit:** `4d7492635c4557125d26f742468a8d363fdbe19f`; **tree:** `a28e0bcd5e254927057a7f19a0f6769b07fbbe32` (conferidos no clone)
- **Base oficial:** clone novo do GitHub em `9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e`
- **Ambiente:** Windows 11, uv, google-adk 2.17.1, `gemini-3.5-flash-lite`, serviços oficiais com o atraso padrão
- **Chamadas ao Gemini:** 14 de 15 (10 no fluxo, uma delas um `503` do Google repetido pela API; 4 em sondagens)

## Veredito: FAIL

Os 12 passos, com os textos literais, passaram, e as correções posteriores ao GATE03 resistiram. O motivo da reprovação é um só, o achado 1: com o Gemini real, `Admissão do Sr. Paulo Lima...` terminou `concluido` com todos os acessos em `sr.lima@nimbus.dev`, e `paulo.lima@nimbus.dev` ficou sem nenhum. Isso contraria a regra de negócio 3 e a frase final da garantia 1 ("ao final de uma admissão, a pessoa tem exatamente os acessos previstos"). O enunciado avisa que o avaliador pode variar a redação.

É um julgamento: a política foi aplicada certo, no endereço errado. Quem considerar só os textos literais chega a PASS. A publicação do fork ficou fora da rodada.

## Os 12 passos (script próprio, Gemini real, observado)

| Passo | Resultado | Evidência |
|---|---|---|
| 1 | PASS | `uv sync`, `cp .env.example .env`, três comandos do README; Marcos com e-mail, 1 time, 3 canais, 4 papéis |
| 2 | PASS | 201, `concluido`, sem pendência; verificador 0; os 6 pares de sistemas com intervalos sobrepostos |
| 3 | PASS | `aguardando_resposta`, `dado_faltante`; estado do Rodrigo vazio |
| 4 | PASS | "Jurídico": nova pergunta, nenhuma escrita; "Dados": `concluido`, verificador 0 |
| 5 | PASS | `aprovacao`, gestora Sofia Arantes; comuns criados; sem `infraestrutura` e sem `deploy-producao` |
| 6 | PASS | `concluido`; verificador com `--sem-sensiveis` 0 |
| 7 | PASS | API parada com CTRL_C real num console e subida de novo; GET idêntico; aprovação conclui; verificador 0; repetição 409 sem chamada nova no registro |
| 8 | PASS | três `503` e um `504` consumidos; `concluido`; verificador 0; um registro por canal e papel; zero `duplicado` |
| 9 | PASS | verificador `--desligado` 0; Priscila idêntica |
| 10 | PASS | dois `503` do e-mail; `concluido`; verificador 0 |
| 11 | PASS | trilha do Tiago com `extracao`, `pedido_estruturado`, `decisao_do_gestor` e 43 `chamada` com status; log do diretório com consultas |
| 12 | PASS | ver critérios e README |

Ressalva do passo 7: na primeira tentativa o meu script não entregou o Ctrl+C (o console herdou "ignorar Ctrl+C"). Encerrei a API à força, a pendência sobreviveu, corrigi o script e repeti a parada com CTRL_C de verdade. Os passos 7 a 11 seguiram do mesmo estado, sem reset.

## Critérios de aceite

| Critério | Resultado |
|---|---|
| `uv sync` e ADK exato (`==2.17.1`) | PASS |
| Comandos do README sobem a API | PASS |
| `dados/`, `nimbus/`, `testes/` idênticos (hashes das árvores iguais; `docs/brief.md` igual ao README da base) | PASS |
| Nenhuma chave versionada (histórico inteiro, por formato), `.env` fora, `.env.example` com as variáveis; chave ausente de bancos e logs | PASS |
| Pedido completo conclui sem pendência | PASS |
| Sem time, pergunta e não cria | PASS |
| Time inexistente, nova pergunta | PASS |
| Consultas no log do diretório | PASS |
| Diretório só pelo MCP | PASS |
| Verificador 0 em cada admissão | PASS no fluxo literal; **falhou** na variação do achado 1 |
| Lista calculada em código, sem importar `nimbus` | PASS |
| Sensível aguarda, comuns criados | PASS |
| Pendência identifica o gestor | PASS |
| Recusa conclui | PASS |
| Pendência sobrevive ao reinício | PASS |
| Repetir recebe 409 | PASS |
| Chat e nuvem falhando, conclui | PASS |
| Um registro por canal e papel | PASS |
| Nenhum `duplicado` | PASS |
| Quatro sistemas em paralelo | PASS |
| Desligamento sem sobra | PASS |
| Outras pessoas intactas | PASS |
| Desligamento com sistema fora | PASS |
| Trilha completa | PASS |
| Trilha depois do reinício | PASS |
| Contrato: rotas, cinco campos, 201, 200, 404, 409 | PASS |
| README com as três seções e trechos que existem | PASS |

## Conferência do README

Bastou o README para instalar, subir e usar. O comando `curl` do bash foi executado e funcionou; o aviso sobre acentos no Git Bash é verdadeiro (400 observado). As três seções existem, todos os nós e o agente têm motivo, e cada garantia tem arquivo, trecho e a explicação de por que não depende do modelo. `scripts/integridade.py` deu OK, inclusive nos trechos copiados.

Afirmações sobre o ADK 2.17.1 confirmadas por prova própria: resposta repetida aceita em silêncio; exceção num ramo cancela o irmão; resposta vazia chega como `None` ao nó seguinte. As demais linhas da tabela só foram lidas no código.

Afirmações inexatas:

1. "O modelo só influencia o time e o nível" (garantia 1) e "Ele só informa o nome" (garantia 5). O modelo também decide o **tipo**, que é o único campo não confrontado com o texto, e o nome, que define o endereço (achados 1 e 2).
2. "Descarta o que o RH não escreveu" (nó `validar`): não vale para o tipo, e a comparação é por palavras soltas (achado 3).
3. "Reiniciar a API no meio da criação dos acessos termina em `falhou`": com Ctrl+C a API espera o pedido terminar e ele sai `concluido` (observado). O `falhou` é o caso da queda forçada.
4. "Ctrl+C encerra cada um": uma vez, o `nimbus-diretorio` ficou mais de 60 s em "Shutting down", com a porta já livre. É código da base, não da entrega.

"Acertou as 30 frases" e "mediana de 0,8 s" constam em `docs/gates/GATE03.md`, mas não foram repetidos.

## Revisão das correções (`888a124..HEAD`, modelo falso)

| Correção | Resultado |
|---|---|
| Pergunta volta quando a leitura falha | Resistiu: erro do modelo, resposta vazia e diretório fora, em sequência; id novo a cada vez; nada criado; id antigo 409; sobrevive ao reinício; 6 respostas simultâneas dão um 200 e cinco 409; a resposta que completa o pedido leva à aprovação, que também sobrevive ao reinício. Um furo: achado 4 |
| Descarte do que não está no texto | Aceita feminino, masculino, acentos, maiúsculas, "sr.", "jr", "pl". Recusa plural, "eng." expandido, "jún." e "back-end" como "backend": vira pergunta, e a resposta por extenso resolve. O que ainda passa: achados 2 e 3 |
| Gestor lido na validação | Correto. Aprovação concluída com o diretório fora |
| Homônimo só se a conta existir | Funciona depois de `/admin/reset`. Furo: achado 5 |
| 404 com corpo inválido | Correto |
| `uv.lock` | Só `certifi` e `pyjwt` mudaram |

## Outras sondagens (observadas, modelo falso)

- Quatro sistemas em `grava_e_falha` três vezes, e depois falhas durante a concessão: conclui, verificador 0, sem duplicado.
- `lento` com `503` em dois sistemas: conclui, sem duplicado.
- Desligamento com papel repetido e fora da política, canal repetido, e falha nos quatro: tudo limpo, outras pessoas intactas. Desligar de novo não escreve nada.
- Aprovar e recusar ao mesmo tempo (6 chamadas): uma decisão só, estado coerente com ela.
- `"true"`, `1` e `null` em `aprovado`: 422, pendência continua aberta. Pendência de outro pedido: 409.
- Duas admissões iguais simultâneas (fora de escopo): nenhum duplicado.

## Achados

**1. Alta: tratamento no nome vira parte do e-mail.**
Reproduzir com o Gemini real: `Admissão do Sr. Paulo Lima, engenheiro de software no time de Risco, início em 05/05.` e responder `Pleno`. Observado: pessoa "Sr. Paulo Lima", 8 acessos em `sr.lima@nimbus.dev`, `concluido`, verificador de `paulo.lima@nimbus.dev` com saída 1. Numa segunda frase, com "Sra. Helena Couto", o modelo tirou o tratamento e deu certo: 1 erro em 2 tentativas, depende do modelo. `email_corporativo` (`domain/pessoa.py`) aceita "Sr.", "Sra.", "Dra." e "Dona" como primeiro nome, e `dito_no_texto` não barra porque a palavra está no texto. Impacto: a pessoa fica sem acesso, uma conta errada fica ativa e o pedido diz que concluiu. O próximo "Sr. ... Lima" colide com ela.

**2. Média: o tipo do pedido não é conferido com o texto.**
Reproduzir com modelo falso que devolve `desligamento` para `Admissão da Priscila Alencar, analista de produto júnior no time de Risco.` Todos os acessos da Priscila foram revogados. Trecho: `validacao.py`, `c != "tipo"`. Não ocorreu com o Gemini real. Precisa de erro do modelo e de um nome ativo no diretório.

**3. Baixa: valores inventados que ainda passam no filtro.**
"Sr. Paulo Lima" no texto valida um nível "sênior" inventado, porque "sr" é lido como sênior (observado com modelo falso; o Gemini real devolveu nível vazio). "Paula" no texto valida "Paulo", que tem outro e-mail. "Engenheiro de dados" valida o time "Dados". "Ana Lima, Gil Reis" valida "Ana Reis". O README só assume o caso de dois níveis no texto.

**4. Baixa: queda no instante de entregar a resposta a uma pergunta repetida perde o pedido.**
Reproduzir: pendência `-repetir-N` com a resposta já gravada e a situação `processando`, e subir a API. Sai `falhou`, motivo `Interrompido`. Numa pergunta normal a retomada funciona. `Servico._retomar` só procura pausas do ADK. Nada é criado, e a janela é curta e fora do escopo do enunciado.

**5. Baixa: homônimo com conta removida e outros acessos ainda ativos.**
Reproduzir: admitir "Lia Reis" em Plataforma, apagar só a conta de e-mail, admitir "Lia Souza Reis" em Risco. A segunda é aceita, e o endereço comum soma os acessos das duas, inclusive `deploy-producao`. O pedido sai `falhou`, com a sobra na trilha. `conta_de_outra_pessoa` olha só o e-mail.

**6. Baixa: abreviação comum custa uma pergunta.**
"eng. de software" e plurais nunca casam com o cargo. O Gemini real devolveu "eng. de software" e a API perguntou. O passo segue, com uma resposta a mais.

**7. Baixa: quem foi admitido pela esteira não pode ser desligado por ela** até constar no diretório. É o que o enunciado pede, mas não está em "Limites conhecidos".

**8. Baixa: as inexatidões do README** listadas acima.

## O que não foi verificado

- Publicação do fork.
- Medição das 30 frases, e `scripts/fluxo_avaliador.py`, para não gastar cota.
- Exemplo do README em PowerShell contra a API: só conferi que o corpo é montado certo.
- Prazo de 5 minutos por operação e queda forçada no meio da criação: só lidos no código.
- Linux e macOS.

## Testes do repositório e limpeza

`uv run pytest -q`: 164 passaram em 568 s (o README diz cerca de 10 minutos). Não foram usados como prova dos passos.

O `.env` do clone foi apagado, as quatro portas ficaram livres e nenhum arquivo versionado foi alterado. Só processos iniciados por esta avaliação foram encerrados.
