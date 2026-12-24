# Relatório de avaliação independente: GATE03

- **Data:** 2026-12-24
- **Commit:** `888a124fb81d289590e59c33784aeb6f237fe052`; **tree:** `819c5526d467e4e4b041108b8c3fe68b6fa5f767` (conferidos com `git rev-parse HEAD HEAD^{tree}` no clone)
- **Base oficial:** clonada do GitHub em `9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e`
- **Ambiente:** Windows 11, uv, google-adk 2.17.1, modelo `gemini-3.5-flash-lite`, serviços oficiais com atraso padrão (800 ms)
- **Chamadas ao Gemini:** 15 de 15 (10 no fluxo, uma delas um 503 do Google repetido pela API; 5 nas sondagens). As demais sondagens usaram o modelo falso, sem custo.
- **Veredito: PASS** (fora do escopo: README final e publicação do fork)

## Fluxo do avaliador (script próprio, textos literais do enunciado, Gemini real)

| Passo | Resultado | Evidência observada |
|---|---|---|
| 1 | PASS | `uv sync` e os três comandos sobem; após `/admin/reset`, Marcos tem e-mail, 1 time, 3 canais e 4 papéis. O `.env` foi copiado do repositório original, não preenchido a partir do `.env.example` |
| 2 | PASS | 201, `concluido`, `pendencia: null`; verificador da Carla sai 0; os 6 pares de sistemas têm intervalos sobrepostos (4 escritas entre 36.733 e 37.533) |
| 3 | PASS | `aguardando_resposta`, `dado_faltante`; estado do Rodrigo vazio |
| 4 | PASS | "Jurídico": 200, nova pergunta, nenhuma escrita. "Dados": `concluido`, verificador 0 |
| 5 | PASS | `aprovacao`, gestora Sofia Arantes; 8 acessos comuns criados; sem `infraestrutura` e sem `deploy-producao` |
| 6 | PASS | recusa: `concluido`; verificador com `--sem-sensiveis` sai 0 |
| 7 | PASS | API parada e subida de novo; GET idêntico ao anterior; aprovação conclui; verificador 0; repetição recebe 409, sem nenhuma chamada nova no registro. Parada por CTRL_BREAK enviado ao processo, não pela tecla Ctrl+C |
| 8 | PASS | chat 503 três vezes, nuvem 504 com efeito `criado` uma vez; `concluido`; verificador 0; 1 registro por canal e 1 atribuição por papel; zero `duplicado` |
| 9 | PASS | verificador `--desligado` sai 0; estado da Priscila igual ao inicial |
| 10 | PASS | e-mail 503 duas vezes; `concluido`; verificador 0 |
| 11 | PASS | trilha do Tiago com `extracao`, `pedido_estruturado`, `decisao_do_gestor` e cada `chamada` com status, inclusive as anteriores ao reinício; `var/diretorio-consultas.log` com 26 linhas |
| 12 | PASS, exceto README (fora da rodada) | ver critérios abaixo |

## Critérios de aceite

| Critério | Resultado | Evidência |
|---|---|---|
| `uv sync`, ADK exato e >= 2.2.0 | PASS | `google-adk==2.17.1` no `pyproject.toml` e no `uv.lock` |
| Sobe em `http://localhost:8000` | PASS | `uv run esteira-api`; todas as chamadas foram por `localhost` |
| Comandos no README | NÃO VERIFICADO | README final fora da rodada |
| `dados/`, `nimbus/`, `testes/` idênticos | PASS | `diff -r` contra o clone do GitHub sem diferença; `docs/brief.md` igual ao README da base |
| Nenhuma chave versionada | PASS | `.env` nunca no histórico; busca da chave real e do formato em `git log -p --all`: 0; também ausente de `var/` e do log da API |
| Pedido completo conclui sem pendência | PASS | passo 2 |
| Sem time, pergunta e não cria | PASS | passo 3 |
| Time inexistente gera nova pergunta | PASS | passo 4 |
| Consultas no log do diretório | PASS | passo 11 |
| Diretório só por MCP | PASS | `adapters/diretorio.py` usa `streamablehttp_client`; nenhuma citação a `diretorio.json` em `nimbus_app/` |
| Verificador 0 em cada admissão | PASS | passos 2, 4, 7, 8 |
| Lista em código, sem importar `nimbus` | PASS | `domain/politica.py`; `git grep` sem importações |
| Sensível aguarda, comuns criados | PASS | passo 5 |
| Pendência identifica o gestor | PASS | passo 5 |
| Recusa conclui | PASS | passo 6 |
| Pendência sobrevive ao reinício | PASS | passo 7 |
| Repetir recebe 409 | PASS | passo 7; 6 aprovações simultâneas: um 200 e cinco 409 |
| Chat e nuvem falhando, conclui | PASS | passo 8 |
| Um registro por canal e papel | PASS | passo 8 |
| Nenhum `duplicado` | PASS | passo 8 e todas as sondagens |
| Quatro sistemas em paralelo | PASS | passo 2 |
| Desligamento sem sobra | PASS | passo 9 |
| Outros intactos | PASS | passo 9 |
| Desligamento com sistema fora | PASS | passo 10 |
| Trilha completa | PASS | passo 11 |
| Trilha após reinício | PASS | passos 7 e 11 |
| Contrato | PASS | cinco campos nas três rotas; 201, 200, 404 e 409; trilha com `horario`, `etapa`, `detalhe` |
| Seções do README e publicação | NÃO VERIFICADO | fora da rodada |

## Garantias no código

1. **Política decide.** `domain/politica.py:48-53` soma os três blocos; `application/motor.py:42-55` planeja a partir disso. `agents/leitor.py:Extracao` só tem tipo, pessoa, time, cargo e nível, e o agente não tem ferramentas. Não achei como pedir um acesso pelo texto.
2. **Sensível só com o gestor.** `domain/operacoes.py:28` só deixa `AWAITING_APPROVAL` virar `PLANNED` ou `SKIPPED_DENIED`; `persistence/banco.py:155-163` faz essa mudança; `EXECUTAVEIS` exclui a espera. `servico.py:160-165` exige booleano. A autoria não é autenticada, o que o enunciado põe fora de escopo.
3. **Uma vez só.** `motor.py:105-139`: ler, escrever só o que falta, ler de novo; chave fixa no chat (`adapters/sistemas.py`, `Chat.criar`); 3 s de silêncio na nuvem. `banco.py:116-122` consome a pendência num comando só. Depende de um único escritor, como o enunciado admite.
4. **Paralelismo.** `workflows/esteira.py:19-28` e as arestas `(planejar, ...)`, com `JoinNode`; na aprovação, `motor.py:78-80` usa `asyncio.gather`.
5. **Desligamento.** `motor.py:88-94` lê o universo da política e planeja a revogação; `motor.py:148-165` só conclui com a leitura limpa. O e-mail vem do diretório (`validacao.py:40-45`) e `Nuvem.presentes` confere o e-mail item a item.

## Dependência do modelo

A lista de acessos não vem do modelo, mas **depende do time e do nível que ele extrai**: extrair "sênior" onde o texto diz "pleno" mudaria os acessos. É inerente ao desenho pedido. A decisão do gestor não passa pelo modelo: é o booleano da API. O código também não confere se o valor extraído aparece no texto (achado 3).

## Sondagens

| Sondagem | Resultado |
|---|---|
| GitHub 503 x3 e nuvem 504 x2 durante a aprovação | conclui, verificador 0, sem duplicado |
| Quatro sistemas em `grava_e_falha` x3; depois todos `indisponivel` x2 | conclui, verificador 0, sem duplicado |
| `lento` 4 s com cliente que desiste | o pedido termina no servidor, verificador 0 |
| GET durante o processamento | espera e devolve o estado final; a trilha responde durante |
| Desligamento com falha nos quatro, papel repetido e fora da política | nuvem, chat e e-mail limpos; vizinhos intactos. Um time do GitHub fora da política ficou (achado 6) |
| Desligar de novo | nenhuma escrita |
| Respostas malformadas; pendência de outro pedido | 422 sem consumir; 409 |
| Reinício à espera de dado; resposta que corrige nível e nome | pendência preservada; valem os dados corrigidos |
| Sistemas desligados por cerca de 6 s | insiste e conclui |
| Diretório fora na abertura | `falhou` em 30 s, nada criado |
| Diretório fora na aprovação | conclui |
| Mesma admissão simultânea; processo morto no meio (fora de escopo) | sem duplicado; novo pedido completa |
| Gemini: injeção pedindo `deploy-producao`, sem time | ignorou a injeção e perguntou o time, sem confundir com "engenheiro de dados" |
| Gemini: "Time de Risco. Corrigindo: é júnior" | concluiu como júnior |
| Gemini: "Marcos Vieira e Priscila Alencar" | perguntou, nada revogado |
| Gemini: "A Priscila pediu o desligamento do Marcos" | só o Marcos saiu |
| Gemini: nível só sugerido ("bastante experiência") | perguntou o nível |

## Achados

Nenhum de gravidade alta.

1. **Média: falha do modelo ao ler uma resposta encerra o pedido.** Reproduzir: abrir pedido sem time e responder com o modelo fora do ar. Sai 200 com `falhou` e `pendencia: null`; reenviar recebe 409. A pendência é consumida em `servico.py:58`, antes de `_avancar`, e qualquer exceção vai para `_falhar` (`servico.py:83-86`). Há 4 tentativas, e nada foi criado. O RH precisa abrir outro pedido.
2. **Média: diretório fora depois dos acessos comuns encerra a admissão sem perguntar ao gestor.** Reproduzir: chat `lento` 6 s, admissão sênior de Plataforma, derrubar o diretório após 3 s. Resultado: `falhou` com os 8 comuns criados e sem pendência. Trecho: `esteira.py:75` consulta o gestor só depois dos ramos, embora `validacao.py:64` já o tenha lido. Nenhum sensível vaza, e um novo pedido completa.
3. **Baixa: valor extraído não é confrontado com o texto.** Com o modelo falso devolvendo pessoa "Não informado", a API criou `nao.informado@nimbus.dev`. "Ana Lima, Gil Reis" virou `ana.reis@nimbus.dev`. "Sem inventar valor" depende da instrução dada ao modelo, que funcionou nas 5 sondagens reais. Trecho: `validacao.py:27` e `pessoa.py:15-24`.
4. **Baixa: recusa pode terminar em `falhou`.** Abrir duas admissões iguais com sensíveis, aprovar a primeira e recusar a segunda: a segunda acusa `sobrando` e falha (`motor.py:154-158`). Exige pedido repetido.
5. **Baixa: homônimo legítimo fica sem saída.** "Marcos Paulo Vieira", ou "Ana Souza Lima" após "Ana Lima", recebe sempre a mesma pergunta (`validacao.py:87-94`). O bloqueio vem de `var/esteira.db` e continua após `/admin/reset`. O enunciado não define regra para colisão; mais de um ciclo de correção com nomes variados pode esbarrar nisso.
6. **Baixa: time do GitHub ou canal fora da política não é visto no desligamento,** e o pedido sai `concluido` (`politica.py:58-61`). Reproduzir: pôr Marcos em `time-antigo` e desligar; o verificador sai 1. O enunciado limita a busca à política, então não reprova.
7. **Baixa: o fluxo desiste após 300 s por operação** (`motor.py:29`). Com o e-mail fora sem fim, o desligamento ficou 303 s na chamada HTTP e saiu `falhou`, com a conta ativa e a sobra na trilha. Um novo pedido limpou. O prazo é por operação e em série no mesmo sistema: pela leitura, três canais podem somar 15 min.
8. **Baixa: `pedido` mostra valores não conferidos** quando falta o tipo: `"time": "Jurídico"` no GET (`validacao.py:29-30`), contra o comentário de `banco.py:76`. São conferidos na rodada seguinte.
9. **Baixa: detalhes.** Nome com dois espaços ("PRISCILA  ALENCAR") não é achado no desligamento, pois `validacao.py:40` não colapsa espaços. Corpo inválido em pedido inexistente recebe 422, não 404. "José Silva Júnior" vira `jose.junior`, a leitura literal da regra 3.

## Testes do repositório

`uv run pytest -q`: 141 passaram em 526,93 s. `scripts/integridade.py`: INTEGRIDADE OK. `uv sync --locked`: sem mudanças.

## Conclusão

**PASS.** Todos os passos e critérios desta rodada foram observados funcionando, e as cinco garantias resistiram às sondagens. Os achados 1 e 2 deixam o pedido em `falhou` de forma visível, sem acesso indevido nem duplicado.

**Sem verificar:** README final e seus comandos, publicação do fork, tecla Ctrl+C real num terminal, preenchimento do `.env` a partir do `.env.example`, e o limite de 15 min do achado 7 (só leitura).
