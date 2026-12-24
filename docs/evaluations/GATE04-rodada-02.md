# Relatório de avaliação independente: GATE04, rodada 02

- **Data:** 2026-12-24
- **Commit:** `3b866fbf605c86c920d0ff77121409df88669c0f`; **tree:** `37412a64c7b1bfa1d9ffc1e8cfeb06cf2e421a54` (conferidos no clone)
- **Base oficial:** `9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e`, clonada do GitHub na rodada 01
- **Ambiente:** Windows 11, uv, google-adk 2.17.1, `gemini-3.5-flash-lite`, serviços oficiais com o atraso padrão
- **Chamadas ao Gemini:** 11 de 12 (9 no fluxo, 2 na frase do achado 1), nenhuma repetida

## Veredito: PASS

Os 12 passos literais e a frase que reprovou a rodada 01 passaram com o Gemini real. Não achei, com o modelo real, acesso errado, endereço errado, `concluido` incorreto nem pedido sem saída. Os achados que restam exigem um erro do modelo que só provoquei com modelo falso, ou custam uma pergunta a mais. A publicação do fork ficou fora da rodada.

## Os 12 passos (script próprio, Gemini real, observado)

| Passo | Resultado | Evidência |
|---|---|---|
| 1 | PASS | Instalação só pelo README; Marcos com os acessos iniciais |
| 2 | PASS | `concluido` sem pendência; verificador 0; 6 pares de sistemas com intervalos sobrepostos |
| 3 | PASS | `dado_faltante`; nenhum acesso |
| 4 | PASS | "Jurídico" pergunta de novo sem escrever; "Dados" conclui; verificador 0 |
| 5 | PASS | `aprovacao`, Sofia Arantes; comuns criados, sensíveis ausentes |
| 6 | PASS | Recusa conclui; verificador com `--sem-sensiveis` 0 |
| 7 | PASS | CTRL_C real num console; GET idêntico após subir; aprovação conclui; verificador 0; repetição 409 sem chamada nova |
| 8 | PASS | Três `503` e um `504`; conclui; verificador 0; contagens 1; zero `duplicado` |
| 9 | PASS | Verificador `--desligado` 0; Priscila idêntica |
| 10 | PASS | Dois `503` do e-mail; conclui; verificador 0 |
| 11 | PASS | Trilha com `extracao`, `pedido_estruturado`, `decisao_do_gestor` e 43 `chamada` com status; log do diretório com consultas |
| 12 | PASS | Ver critérios e README |

**Achado 1 da rodada 01, com o Gemini real:** `Admissão do Sr. Paulo Lima...` e resposta `Pleno`. Pessoa "Paulo Lima", verificador de `paulo.lima@nimbus.dev` com saída 0, `sr.lima@nimbus.dev` vazio. O modelo já devolveu o nome sem "Sr."; que o código também o tira foi provado à parte.

## Critérios de aceite

| Grupo | Resultado | Evidência |
|---|---|---|
| Execução e entrega (4) | PASS | `google-adk==2.17.1`; árvores de `dados/`, `nimbus/`, `testes/` e `docs/brief.md` com hash igual ao da base; nenhum segredo no histórico, por formato; `.env` nunca versionado; chave ausente de bancos e logs |
| Agente e diretório (5) | PASS | Passos 2, 3, 4 e 11; só cliente MCP em `nimbus_app/` |
| Garantia 1 (2) | PASS | Verificador 0 nos passos 2, 4, 7 e 8; nenhum import de `nimbus` |
| Garantia 2 (5) | PASS | Passos 5, 6 e 7 |
| Garantia 3 (3) | PASS | Passo 8 |
| Garantia 4 (1) | PASS | Passo 2 |
| Garantia 5 (3) | PASS | Passos 9 e 10 |
| Trilha (2) | PASS | Passos 7 e 11 |
| Contrato e README (2) | PASS | 201, 200, 404, 409 e cinco campos; três seções e trechos que existem |

## Achados da rodada 01

| # | Situação | Evidência |
|---|---|---|
| 1. Tratamento no e-mail | Corrigido, com resto | Gemini real certo; "Sr.", "Sra.", "Dr.", "Profa.", "Dona", "Eng." saem no código. Resto: achado 1 abaixo |
| 2. Tipo não conferido | Corrigido | Modelo falso dizendo `desligamento` para uma admissão: pergunta, nada revogado. Limite documentado: texto que também fala em saída |
| 3. Valores inventados | Em parte | "Sr. Paulo" como sênior, "Paula" por "Paulo", "Ana Lima, Gil Reis" e "engenheiro de dados" como time são barrados. O que passa: achado 2 abaixo |
| 4. Queda na pergunta repetida | Corrigido | A retomada relê a resposta e o pedido segue |
| 5. Homônimo com resíduos | Corrigido | Com a conta apagada e outros acessos ativos, pergunta e não cria |
| 6. "eng. de software" | Em parte | "eng.", "enga." e "engª" são aceitos. Plural, "engenheiro(a)" e "eng.ª" ainda perguntam |
| 7. Limite do desligamento | Corrigido | Está em "Limites conhecidos" |
| 8. README inexato | Corrigido | Ver abaixo |

## Tentativas de quebrar o código novo (modelo falso)

- **Pergunta que volta:** falhas seguidas do modelo, resposta vazia, diretório fora, reinício, id antigo, seis respostas simultâneas e chegada à aprovação: tudo certo.
- **Falhas combinadas:** quatro sistemas em `grava_e_falha`, `503` na concessão, `lento`, desligamento com papéis repetidos e fora da política: conclui, verificador 0, outras pessoas intactas, sem `duplicado`.
- **Desligamento sem palavra reconhecida:** "Fim de contrato", "Término do contrato", "vai embora", "pediu as contas", "Cancelar os acessos", "não está mais na empresa" viram a pergunta "É uma admissão ou um desligamento?". Responder "desligamento" conclui, sem pedir o nome outra vez.
- **Outras perguntas a mais, todas com saída:** "Vieira, Marcos"; apelido no meio do nome; "sr" colado antes do nome; admissão sem palavra de entrada que cita uma saída; "Paulo Lima Jr." (só avança com "Júnior" por extenso).
- **Nomes reais:** "Dora", "Senhorinha", "Srinivas" e "O'Neil" não são estragados. Nenhum texto literal dos passos é afetado.

## Achados

Nenhum alto nem médio.

**1. Baixa: títulos fora da lista ainda viram primeiro nome.** Com modelo falso que devolve "Exmo Sr Caio Lima", a conta criada foi `exmo.lima@nimbus.dev`, com `concluido`. O mesmo vale, na função, para "Ms Ana Lima", "nova colaboradora Ana Lima" e "estagiário Paulo Lima". Com ponto ("Exmo.", "D.") vira pergunta. A instrução nova pede ao modelo que tire tratamentos, e o Gemini real obedeceu na única frase testada. Trecho: `_TRATAMENTO`, em `domain/pessoa.py`.

**2. Baixa: valores inventados que ainda passam.** Observados com modelo falso:
- "engenheira plena de dados", sem time, aceita o time "Dados" e conclui. O mesmo, na função, com "engenheiro(a) de dados", "engenheiros de dados" e "eng dados". O filtro só cobre "engenheiro de dados" com as palavras juntas.
- "Ana Souza Melo" aceita "Ana Souza", que tem outro e-mail, e conclui.
- Na função, "Sr. Dr. Paulo Lima" e um "Sr." de outra pessoa no texto ainda sustentam "sênior".

O README declara que a conferência é por palavras, não por sentido.

**3. Baixa: a pergunta sobre o tipo não diz que palavra espera.** Quem responde "Ele vai embora" recebe a mesma pergunta de novo, sem explicação. "Paulo Lima Jr." repetido também. Não é beco sem saída.

**4. Baixa: detalhes.** Import `Mapping` sem uso em `domain/diretorio.py`.

**Correção à rodada 01:** eu disse que duas admissões iguais simultâneas não duplicavam. Nesta rodada houve 2 efeitos `duplicado`, e os dois pedidos saíram `falhou`. Depende do momento, está fora do escopo do enunciado e o README já declara o limite (um pedido por vez).

## README

As mudanças conferem com o código: os três itens de conferência dos campos, o limite da comparação por palavras, a exigência de palavra de saída, o homônimo por qualquer acesso, o desligamento só de quem está no diretório e o Ctrl+C no meio da criação. `scripts/integridade.py` deu OK. "O nome precisa estar escrito no texto, inteiro e em ordem" vale para o que o modelo devolveu, não para o nome completo que o RH escreveu (achado 2).

## O que não foi verificado

- Os achados 1 e 2 com o Gemini real, para não arriscar o limite de chamadas.
- Suíte completa do projeto: os 242 testes foram informados pelo implementador, não rodados por mim. O README fala em cerca de 10 minutos, e a suíte cresceu.
- Queda forçada no meio da criação, prazo de 5 minutos por operação, exemplo do README em PowerShell, medição das 30 frases (feita antes da mudança na instrução do agente).
- Publicação do fork, Linux e macOS.

O `.env` do clone foi apagado, as portas ficaram livres e nenhum arquivo versionado foi alterado.
