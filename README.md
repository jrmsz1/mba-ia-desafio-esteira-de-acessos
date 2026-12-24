# Esteira de acessos da Nimbus

Um pedido do RH em texto livre vira exatamente os acessos previstos na política, criados uma única vez, com aprovação do gestor para o que é sensível. O desligamento faz o caminho inverso e não deixa sobra.

O modelo lê o pedido, a política decide o acesso e o código garante que ele aconteça uma vez só.

Python 3.12, Google ADK 2.17.1, Gemini, MCP, FastAPI e SQLite. O enunciado do desafio está em [docs/brief.md](docs/brief.md).

- [Arquitetura](#arquitetura)
- [Garantias](#garantias)
- [Como rodar](#como-rodar)

## Arquitetura

Um processo de API recebe o pedido e roda um grafo do ADK até concluir ou até precisar de uma pessoa. O grafo está em [nimbus_app/workflows/esteira.py](nimbus_app/workflows/esteira.py), na função `criar_workflow`.

```mermaid
flowchart TD
  I[interpretar: agente Gemini] --> V[validar: diretório por MCP]
  V -->|falta| P[/perguntar: espera o RH/]
  P --> R[ler_resposta] --> I
  V -->|admissao ou desligamento| PL[planejar: aplica a política]
  PL -->|admissao| E[criar_email] & G[criar_github] & C[criar_chat] & N[criar_nuvem]
  E & G & C & N --> J[juntar_criados] --> S[conferir_sensiveis]
  S -->|seguir| K[concluir: lê os quatro sistemas]
  S -->|aprovar| A[/pedir_aprovacao: espera o gestor/]
  A --> D[decidir]
  D -->|aprovado| PS[conceder] --> K
  D -->|recusado| K
  PL -->|desligamento| E2[revogar_email] & G2[revogar_github] & C2[revogar_chat] & N2[revogar_nuvem]
  E2 & G2 & C2 & N2 --> J2[juntar_revogados] --> K
```

### O agente

Há um só, `interpretar`, em [nimbus_app/agents/leitor.py](nimbus_app/agents/leitor.py). Ele recebe o texto do RH e devolve cinco campos opcionais: tipo, pessoa, time, cargo e nível.

- **Não tem ferramentas.** Quem consulta o diretório é o código, no nó seguinte. Assim a conferência acontece sempre, e o modelo não tem como pulá-la nem se perder depois de chamar uma ferramenta.
- **Pode dizer "não sei".** Todo campo aceita `null`. Um campo obrigatório empurraria o modelo a inventar.
- **Um agente basta.** Validar, planejar, executar e concluir têm resposta certa, e resposta certa é trabalho de código.

O modelo padrão é o `gemini-3.5-flash-lite`: acertou as 30 frases variadas da medição ([scripts/gate03/medir_modelo.py](scripts/gate03/medir_modelo.py)), com mediana de 0,8 s por chamada.

### Os nós

| Nó | Tipo | O que faz | Por que assim |
|---|---|---|---|
| `interpretar` | Agente | Copia os dados do texto para os campos | É a única parte que exige entender português |
| `validar` | Código | Descarta o que não tem apoio no texto do RH, tira tratamentos como "Sr." do nome, confere o resto no diretório por MCP e troca cada valor pelo id oficial | O que não existe vira pergunta, nunca chute |
| `perguntar` | `RequestInput` | Para o pedido e pergunta ao RH | Nada foi planejado ainda, então nada pode ter sido criado |
| `ler_resposta` | Código | Junta a pergunta e a resposta e volta ao agente | "Dados" sozinho não diz se é time ou cargo |
| `planejar` | Código | Aplica a política e grava as operações no banco | O plano fica registrado antes da primeira escrita |
| `criar_*`, `revogar_*` | Código, em paralelo | Um nó por sistema, cada um com as suas operações | Um sistema lento ou fora do ar não segura os outros |
| `juntar_*` | `JoinNode` | Espera os quatro ramos | O pedido só segue quando todos terminam |
| `conferir_sensiveis` | Código | Decide se há o que aprovar | O gestor só é chamado se os acessos comuns deram certo |
| `pedir_aprovacao` | `RequestInput` | Para o pedido e identifica o gestor do time | Vem depois da junção, então os acessos comuns já existem |
| `decidir` | Código | Registra a decisão e libera ou recusa os sensíveis | Só o booleano `true` libera |
| `conceder` | Código | Cria os sensíveis aprovados, também em paralelo | Usa o mesmo motor dos ramos |
| `concluir` | Código | Lê os quatro sistemas e compara com o plano | Sem a leitura conferir, a situação é `falhou`, nunca `concluido` |

### Os módulos

| Pasta | Responsabilidade |
|---|---|
| [nimbus_app/api/](nimbus_app/api/app.py) | Contrato HTTP |
| [nimbus_app/application/](nimbus_app/application/motor.py) | Casos de uso (`servico.py`), conferência e perguntas (`validacao.py`), plano, execução e reconciliação (`motor.py`) |
| [nimbus_app/agents/](nimbus_app/agents/leitor.py) | O agente Gemini |
| [nimbus_app/workflows/](nimbus_app/workflows/esteira.py) | O grafo |
| [nimbus_app/domain/](nimbus_app/domain/politica.py) | Política, e-mail corporativo e estados das operações, sem rede nem banco |
| [nimbus_app/adapters/](nimbus_app/adapters/sistemas.py) | Um adaptador HTTP por sistema e o cliente MCP do diretório |
| [nimbus_app/persistence/](nimbus_app/persistence/banco.py) | SQLite com pedidos, pendências, operações e trilha |
| [nimbus_app/observability/](nimbus_app/observability/plugin.py) | Plugin do ADK que grava as chamadas ao modelo na trilha |

São dois bancos em `var/`. O `adk.db` guarda a sessão e o ponto do grafo em que o pedido parou. O `esteira.db` guarda o que é do negócio, inclusive se uma pendência já foi respondida. O id do pedido é também o id da sessão.

### O que encontramos no ADK

| Comportamento da versão 2.17.1 | O que fizemos |
|---|---|
| Uma resposta repetida a um `RequestInput` é aceita em silêncio, sem erro | O `409` sai do nosso banco: `consumir_pendencia` só aceita a primeira |
| Uma exceção num ramo cancela os irmãos, até no meio de uma chamada HTTP | `executar_ramo` nunca lança; a falha é avaliada depois da junção |
| Resposta vazia do modelo chega como `None`, igual a "nada extraído" | Um callback a transforma em erro, e o nó do agente tenta de novo, até 4 vezes |
| Consultas MCP e chamadas HTTP feitas por código não passam pelos plugins | Cada adaptador grava na trilha no ponto da chamada |
| A saída do agente não aparece no plugin como saída de nó | O nó `validar` grava o pedido extraído |

Se o Gemini falhar em todas as tentativas, um pedido novo termina em `falhou` sem criar nada. Na resposta a uma pergunta, a pergunta volta para o RH enviar de novo.

Mais detalhes em [docs/architecture.md](docs/architecture.md), [docs/workflow.md](docs/workflow.md), [docs/idempotency.md](docs/idempotency.md) e nas decisões em [docs/adr/](docs/adr/ADR-001-monolito-e-grafo.md).

## Garantias

Os trechos abaixo são cópias literais do código. `uv run python scripts/integridade.py` confere isso.

### 1. Quem decide acesso é a política

[nimbus_app/domain/politica.py](nimbus_app/domain/politica.py), `Politica.acessos`:

```python
# nimbus_app/domain/politica.py
        soma = [*self.todos.acessos(), *self.por_time[time].acessos(), *self.por_nivel[nivel].acessos()]
        return sorted(dict.fromkeys(soma), key=lambda a: SISTEMAS.index(a.sistema))
```

`Motor.planejar`, em [nimbus_app/application/motor.py](nimbus_app/application/motor.py), transforma essa lista em operações, e os adaptadores só executam operações gravadas:

```python
# nimbus_app/application/motor.py
            for acesso in self.politica.acessos(pedido.time or "", pedido.nivel or ""):
                sensivel = self.politica.sensivel(acesso)
                estado = Estado.AWAITING_APPROVAL if sensivel else Estado.PLANNED
                operacoes.append(Operacao(pedido.id, "criar", pedido.email, acesso, sensivel, estado))
```

**Por que não depende do modelo.** O schema de saída do agente (`Extracao`) não tem campo para acesso, então uma instrução escondida no texto do pedido não tem por onde passar. O modelo só informa os cinco campos da leitura, e o código confere cada um em [nimbus_app/application/validacao.py](nimbus_app/application/validacao.py) antes de planejar:

- o tipo precisa de uma palavra do texto que o sustente: sem palavra de saída, nada é revogado;
- o nome precisa estar escrito no texto, inteiro e em ordem;
- time, cargo e nível precisam estar no texto e existir no diretório.

O que não passa vira pergunta ao RH.

**O limite.** A conferência é por palavras, não por sentido. Se o texto citar dois níveis e o modelo escolher o errado, os acessos serão os do nível errado; o mesmo vale para um texto que fale de entrada e de saída. O campo `pedido` da resposta mostra o que foi entendido.

### 2. Nada sensível sem o gestor

[nimbus_app/domain/operacoes.py](nimbus_app/domain/operacoes.py): uma operação sensível nasce em `AWAITING_APPROVAL`, estado que não está entre os executáveis e do qual só a decisão do gestor a tira.

```python
# nimbus_app/domain/operacoes.py
    # A única saída para a execução passa por PLANNED, e só a decisão do gestor a abre.
    E.AWAITING_APPROVAL: {E.PLANNED, E.SKIPPED_DENIED},
```

A decisão é gravada por `Banco.decidir_sensiveis`, em [nimbus_app/persistence/banco.py](nimbus_app/persistence/banco.py). A mesma classe garante que uma pendência é respondida uma vez só, mesmo com duas respostas simultâneas:

```python
# nimbus_app/persistence/banco.py
            "UPDATE pendencias SET resposta = ?, respondida_em = ? WHERE id = ? AND pedido_id = ? AND resposta IS NULL",
```

**Por que não depende do modelo.** O que é sensível vem do bloco `sensiveis` da política. O gestor vem do diretório. A resposta é o booleano recebido pela API, que vai direto ao nó `decidir`: nenhum modelo a interpreta. Pendência e plano ficam em disco, por isso a espera sobrevive ao reinício.

### 3. Cada acesso acontece uma vez só

[nimbus_app/application/motor.py](nimbus_app/application/motor.py), `Motor._ate_confirmar`. O ciclo é sempre o mesmo: ler o sistema, escrever só se faltar e ler de novo. Nem um `201` encerra a operação, só a leitura:

```python
# nimbus_app/application/motor.py
            presentes = await adaptador.presentes(self.conexao, reg, op.email, [op.acesso.recurso])
            ids = None if presentes is None else presentes.get(op.acesso.recurso, [])
            if ids is not None and bool(ids) == (op.acao == "criar"):
                return self._encerrar(op, Estado.SUCCEEDED, {"confirmado_por": "leitura", "ids": ids, "ja_estava": op.tentativas == 0})
```

Um sistema que grava e responde `504` é descoberto pela leitura seguinte, sem segunda escrita. Um que responde `503` recebe nova tentativa, com espera crescente, por até 5 minutos por operação. Cada sistema tem o seu cuidado, em [nimbus_app/adapters/sistemas.py](nimbus_app/adapters/sistemas.py):

| Sistema | Repetição |
|---|---|
| E-mail | `409` é tratado como dúvida e resolvido pela leitura |
| GitHub | `PUT` é idempotente |
| Chat | `Idempotency-Key` igual em todas as tentativas da operação |
| Nuvem | Não tem chave: nunca repete sem ler antes e, depois de uma resposta duvidosa, só observa por 3 s |

**Por que não depende do modelo.** Ele já terminou quando a primeira escrita começa. O ciclo usa só o plano gravado e o que cada sistema mostra.

**O limite.** Na nuvem, ler e depois escrever não é atômico. A garantia vale com um processo da API e um pedido por vez, como o enunciado define.

### 4. Os quatro sistemas em paralelo

[nimbus_app/workflows/esteira.py](nimbus_app/workflows/esteira.py): `ramos` cria um nó por sistema, `planejar` aponta para os quatro ao mesmo tempo e um `JoinNode` os espera.

```python
# nimbus_app/workflows/esteira.py
            (planejar, {"admissao": criar, "desligamento": revogar}),
            (criar, criados, conferir_sensiveis, {"aprovar": pedir_aprovacao, "seguir": concluir}),
```

Dentro de um sistema as operações vão uma a uma, de propósito: entre ler e escrever não há outra escrita nossa. Os sensíveis aprovados também são criados em paralelo, por `Motor.executar`.

**Por que não depende do modelo.** Os ramos são arestas fixas do grafo. Nenhum agente escolhe a ordem nem quais sistemas atender.

### 5. Desligamento não deixa sobra

[nimbus_app/application/motor.py](nimbus_app/application/motor.py), `Motor._revogar_tudo`. Cada ramo descobre o que a pessoa tem, procurando em todos os times e canais citados na política, e revoga tudo o que achar:

```python
# nimbus_app/application/motor.py
        presentes = await self._ler_insistindo(pedido.id, sistema, pedido.email, self.politica.universo(sistema))
        if presentes is None:
            # Sem saber o que a pessoa tem, planeja revogar tudo o que a política conhece: falha à vista, não sobra escondida.
            presentes = dict.fromkeys(self.politica.universo(sistema), [])
```

No fim, `Motor.reconciliar` lê os quatro sistemas de novo. Se algo sobrar, ou se um sistema não responder, o pedido não conclui:

```python
# nimbus_app/application/motor.py
            "sobrando": _nomes(achados.keys() - esperados),
```

**Por que não depende do modelo.** Ele informa o tipo e o nome, e o código só aceita o desligamento se o texto do RH falar em saída. O e-mail usado na revogação é o que o diretório devolve para um colaborador ativo, e a lista do que remover vem dos próprios sistemas. Na nuvem, o código ainda confere o e-mail de cada atribuição antes de remover, para não tocar em outra pessoa.

## Como rodar

### Pré-requisitos

- [uv](https://docs.astral.sh/uv/). Ele instala o Python 3.12 se for preciso.
- Uma chave do [Google AI Studio](https://aistudio.google.com/apikey).
- As portas 8000, 8100 e 8765 livres.

### 1. Instalar e configurar

Na raiz do projeto:

```
uv sync
cp .env.example .env
```

Abra o `.env` e preencha a chave. Ele fica fora do Git.

| Variável | Obrigatória | O que é |
|---|---|---|
| `GOOGLE_API_KEY` | Sim | Chave do Google AI Studio |
| `GEMINI_MODEL` | Não | Modelo do agente. O padrão é `gemini-3.5-flash-lite` |

O fluxo completo do avaliador faz cerca de 10 chamadas ao modelo. O limite do plano gratuito é diário e por modelo: se acabar, troque o `GEMINI_MODEL` e reinicie a API.

### 2. Subir os serviços e a API

Um terminal para cada comando, todos na raiz do projeto:

```
uv run nimbus-sistemas     # sistemas simulados em http://localhost:8100
uv run nimbus-diretorio    # diretório da empresa em http://localhost:8765/mcp
uv run esteira-api         # a API em http://localhost:8000
```

Ctrl+C encerra cada um. Se o `nimbus-diretorio` demorar a sair, feche o terminal dele. Um pedido que espera resposta continua de onde parou quando a API sobe de novo com o mesmo comando.

### 3. Usar

A página `http://localhost:8000/docs` permite chamar todas as rotas pelo navegador. No terminal, em bash:

```bash
curl -X POST http://localhost:8000/pedidos -H "Content-Type: application/json" -d @- <<'FIM'
{"texto": "Admissão da Carla Mendes, engenheira de software plena no time de Risco."}
FIM
```

O corpo vai pela entrada padrão porque, no Git Bash do Windows, o `curl` corrompe acentos passados como argumento e a API responde `400`.

No PowerShell:

```powershell
$corpo = @{ texto = "Admissão da Carla Mendes, engenheira de software plena no time de Risco." } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/pedidos -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($corpo)) | ConvertTo-Json -Depth 5
```

| Rota | Para que serve |
|---|---|
| `POST /pedidos` | Abre um pedido: `{"texto": "..."}` |
| `POST /pedidos/{pedido_id}/respostas` | Responde uma pendência: `{"pendencia_id": "...", "resposta": {"texto": "..."}}` ou `{"pendencia_id": "...", "resposta": {"aprovado": true}}` |
| `GET /pedidos/{pedido_id}` | Consulta o pedido |
| `GET /pedidos/{pedido_id}/trilha` | Consulta a trilha de auditoria |

### 4. Conferir

```
uv run nimbus-verificar --pessoa carla.mendes@nimbus.dev --time risco --cargo engenheiro-de-software --nivel pleno
```

Verificações do projeto:

| Comando | O que faz | Antes de rodar |
|---|---|---|
| `uv run python scripts/fluxo_avaliador.py` | Passos 1 a 11 do avaliador, com o Gemini real | Encerre os três processos: ele sobe os seus |
| `uv run python scripts/integridade.py` | Pastas protegidas, imports, segredos e trechos deste README | Nada |
| `uv run pytest` | Testes, com modelo falso e sem gastar cota. Leva cerca de 10 minutos | Encerre os três processos |

Para recomeçar do zero, chame `POST http://localhost:8100/admin/reset`. Os pedidos antigos continuam em `var/`; com a API parada, essa pasta pode ser apagada.

### Limites conhecidos

- Duas pessoas cujo primeiro nome e último sobrenome coincidem dão o mesmo e-mail, e a regra não prevê outro endereço. Enquanto a primeira tiver algum acesso, a esteira avisa o RH e não cria nada.
- O desligamento procura no GitHub e no chat só os times e canais citados na política. Os dois sistemas não listam acessos por pessoa.
- O desligamento só reconhece quem o diretório lista como ativo. Quem foi admitido pela esteira só pode ser desligado por ela depois de entrar no diretório.
- Com Ctrl+C no meio da criação dos acessos, a API termina o pedido antes de encerrar. Se o processo for morto à força, o pedido fica como `falhou`. O enunciado deixa esse caso fora do escopo.
- A autoria da aprovação não é conferida, porque autenticação está fora do escopo.
