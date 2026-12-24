"""O grafo da esteira. Um pedido entra como texto e sai concluído, ou para à espera de uma pessoa."""

from collections.abc import AsyncGenerator
from typing import Any

from google.adk import Context, Event, Workflow
from google.adk.events import RequestInput
from google.adk.models import BaseLlm
from google.adk.workflow import START, JoinNode, node

from nimbus_app.adapters.diretorio import Diretorio
from nimbus_app.agents.leitor import criar_leitor
from nimbus_app.application.motor import Motor
from nimbus_app.application.validacao import Validador
from nimbus_app.domain.operacoes import Estado, Pedido
from nimbus_app.domain.politica import SISTEMAS, Sistema


def ramos(motor: Motor, prefixo: str) -> tuple[Any, ...]:
    """Um nó por sistema. O ADK os executa ao mesmo tempo porque partem do mesmo antecessor."""

    def ramo(sistema: Sistema) -> Any:
        async def executar(ctx: Context) -> dict[str, Any]:
            return await motor.executar_ramo(_pedido(ctx), sistema)

        return node(executar, name=f"{prefixo}_{sistema}")

    return tuple(ramo(s) for s in SISTEMAS)


def _pedido(ctx: Context) -> Pedido:
    return Pedido(**ctx.state["pedido"])


def texto_da_resposta(pergunta: str, resposta: str) -> str:
    """A resposta sozinha pode ser só "Dados": o modelo precisa saber o que foi perguntado."""
    return f"Pergunta feita ao RH: {pergunta}\nResposta do RH: {resposta}"


def criar_workflow(motor: Motor, diretorio: Diretorio, modelo: str | BaseLlm) -> Workflow:
    banco = motor.banco
    validador = Validador(diretorio, motor)

    # Leitura e perguntas ao RH

    async def validar(ctx: Context, node_input: Any = None) -> Event:
        pedido_id, extraido = ctx.session.id, dict(node_input or {})
        # A saída do agente não é um nó de código nem uma chamada HTTP: entra na trilha aqui.
        banco.registrar(pedido_id, "extracao", extraido)
        r = await validador.validar(pedido_id, ctx.state.get("campos", {}), extraido)
        banco.gravar_campos(pedido_id, r.campos if r.conferido else {})
        if r.pedido:
            banco.registrar(pedido_id, "pedido_estruturado", r.campos | {"email": r.pedido.email})
            return Event(output=r.campos, state={"campos": r.campos, "pedido": vars(r.pedido), "gestor": r.gestor}, route=r.pedido.tipo)
        rodada = ctx.state.get("rodada", 0) + 1
        return Event(output=" ".join(r.perguntas), state={"campos": r.campos, "rodada": rodada, "pergunta": " ".join(r.perguntas)}, route="falta")

    async def perguntar(ctx: Context) -> AsyncGenerator[RequestInput, None]:
        dados = {"tipo": "dado_faltante", "mensagem": ctx.state["pergunta"]}
        yield RequestInput(interrupt_id=f"{ctx.session.id}-dado-{ctx.state['rodada']}", message=dados["mensagem"], payload=dados)

    def ler_resposta(ctx: Context, node_input: dict[str, Any]) -> str:
        return texto_da_resposta(ctx.state["pergunta"], node_input["texto"])

    # Plano e execução

    def planejar(ctx: Context) -> Event:
        pedido = _pedido(ctx)
        motor.planejar(pedido)
        return Event(output=pedido.id, route=pedido.tipo)

    def conferir_sensiveis(ctx: Context) -> Event:
        """Os acessos comuns já foram tentados. Só incomoda o gestor se eles deram certo e há o que aprovar."""
        operacoes = banco.operacoes(ctx.session.id)
        espera = [o.acesso for o in operacoes if o.estado is Estado.AWAITING_APPROVAL]
        falhou = any(o.estado not in (Estado.SUCCEEDED, Estado.AWAITING_APPROVAL) for o in operacoes)
        if not espera or falhou:
            return Event(output="nada a aprovar", route="seguir")
        pedido = _pedido(ctx)
        # O gestor veio do diretório junto com o time: uma queda do diretório agora não atrapalha.
        gestor = ctx.state["gestor"]
        acessos = [{"sistema": a.sistema, "recurso": a.recurso} for a in espera]
        lista = ", ".join(f"{a.recurso} ({a.sistema})" for a in espera)
        dados = {
            "tipo": "aprovacao",
            "mensagem": f"{gestor['nome']}, você aprova para {pedido.pessoa}: {lista}?",
            "gestor": gestor,
            "acessos": acessos,
        }
        return Event(output="aguardando o gestor", state={"aprovacao": dados}, route="aprovar")

    async def pedir_aprovacao(ctx: Context) -> AsyncGenerator[RequestInput, None]:
        dados = ctx.state["aprovacao"]
        yield RequestInput(interrupt_id=f"{ctx.session.id}-aprovacao", message=dados["mensagem"], payload=dados)

    def decidir(ctx: Context, node_input: dict[str, Any]) -> Event:
        aprovado = node_input["aprovado"] is True
        motor.decidir(ctx.session.id, aprovado, ctx.state["aprovacao"]["gestor"])
        return Event(output=aprovado, route="aprovado" if aprovado else "recusado")

    async def conceder(ctx: Context) -> str:
        await motor.executar(_pedido(ctx))
        return "executado"

    async def concluir(ctx: Context) -> dict[str, Any]:
        """Só a leitura dos quatro sistemas autoriza dizer que terminou."""
        resultado = await motor.reconciliar(_pedido(ctx))
        situacao = "concluido" if resultado["conforme"] else "falhou"
        banco.mudar_situacao(ctx.session.id, situacao)
        banco.registrar(ctx.session.id, "conclusao", {"situacao": situacao})
        return {"situacao": situacao}

    interpretar = criar_leitor(modelo)
    criar, revogar = ramos(motor, "criar"), ramos(motor, "revogar")
    criados, revogados = JoinNode(name="juntar_criados"), JoinNode(name="juntar_revogados")
    return Workflow(
        name="esteira",
        edges=[
            (START, interpretar, validar, {"falta": perguntar, "admissao": planejar, "desligamento": planejar}),
            (perguntar, ler_resposta, interpretar),
            (planejar, {"admissao": criar, "desligamento": revogar}),
            (criar, criados, conferir_sensiveis, {"aprovar": pedir_aprovacao, "seguir": concluir}),
            (pedir_aprovacao, decidir, {"aprovado": conceder, "recusado": concluir}),
            (conceder, concluir),
            (revogar, revogados, concluir),
        ],
    )
