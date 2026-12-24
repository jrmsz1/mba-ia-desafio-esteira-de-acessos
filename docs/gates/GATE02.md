# GATE02: motor determinístico de acessos

**Data:** 2026-12-24. **Veredito:** `PASS_GATE02`. Sem modelo, sem MCP e sem API: a entrada é um pedido já canônico.

## O que existe

| Parte | Arquivo |
|---|---|
| E-mail corporativo | `nimbus_app/domain/pessoa.py` |
| Política: soma dos blocos, sensíveis | `nimbus_app/domain/politica.py` |
| Operação, estados e transições permitidas | `nimbus_app/domain/operacoes.py` |
| SQLite: pedidos, operações e trilha | `nimbus_app/persistence/banco.py` |
| Um adaptador por sistema | `nimbus_app/adapters/sistemas.py` |
| Plano, ciclo até confirmar, reconciliação | `nimbus_app/application/motor.py` |
| Quatro ramos, junção e reconciliação no ADK | `nimbus_app/workflows/acessos.py` |

## Provas

`uv run pytest`: 91 de 91, em cerca de 7 minutos. São 10 testes oficiais, 21 do domínio e 60 do motor. Os do motor usam `nimbus-sistemas` com os atrasos padrão, menos 5, que usam um servidor falso para o que o simulador não faz.

| Exigência | Resultado |
|---|---|
| 12 pares de time e nível, pelo verificador oficial | Código 0 em todos, antes e depois da aprovação |
| Quatro sistemas × `indisponivel`, `grava_e_falha`, `lento` × criar e revogar (24 casos) | Sem falta, sem sobra e sem `duplicado` |
| Cenário do passo 8 | Um registro por canal, uma atribuição por papel |
| Cliente que desiste em 0,3 s de toda escrita | Reconciliado, sem `duplicado` |
| Queda depois de gravar na nuvem | A retomada não duplica |
| Falha permanente em cada sistema | Nunca conforme; os outros três terminam |
| Sensível sem decisão | Não executa; só o booleano `true` aprova |
| Desligamento | Remove até papel fora da política e repetido; a outra colaboradora fica idêntica |
| Plano concluído executado de novo, e segundo pedido igual | Nenhuma escrita |
| Os seis pares de sistemas | Sobrepostos em `/admin/registro` |

## Os testes sabem reprovar

Sete defeitos foram colocados de propósito. Na primeira rodada dois passaram: chave do chat diferente a cada tentativa e consulta sem resposta lida como ausência. O simulador nunca falha em consulta, por isso ninguém os exercitava. Com três testes novos, os sete são pegos.

## Ocorrências

- `test_executar_plano_concluido_de_novo_nao_escreve` falhou na primeira execução completa. Causa confirmada: uma escrita do teste anterior, abandonada pelo cliente, foi registrada pelo servidor depois do reset. O motor não mudou; o teste que abandona escritas passou a esperar o servidor terminar.

## Limitações

- A queda foi simulada no banco e no simulador, sem matar o processo no meio de uma chamada.
- Na nuvem, um efeito que demore mais de 3 s para aparecer na consulta ainda duplicaria. Os simuladores mostram na hora.
- O homônimo só é comparado com pedidos anteriores; a comparação com o diretório depende do MCP, no GATE03.
- Acesso a mais, que já existia antes, impede a conclusão em vez de ser removido. Mudar de time está fora do escopo.
- Provado só no Windows.
