"""Trecho determinístico do grafo: plano, quatro sistemas em paralelo, junção e reconciliação.

O GATE03 encaixa antes dele a interpretação e a validação, e depois da junção a aprovação do gestor.
"""

from typing import Any

from google.adk import Context, Event, Workflow
from google.adk.workflow import START, JoinNode, node

from nimbus_app.application.motor import Motor
from nimbus_app.domain.operacoes import Pedido
from nimbus_app.domain.politica import SISTEMAS, Sistema


def ramos(motor: Motor, prefixo: str) -> tuple[Any, ...]:
    """Um nó por sistema. O ADK os executa ao mesmo tempo porque partem do mesmo antecessor."""

    def ramo(sistema: Sistema) -> Any:
        async def executar(node_input: dict[str, Any]) -> dict[str, Any]:
            return await motor.executar_ramo(Pedido(**node_input), sistema)

        return node(executar, name=f"{prefixo}_{sistema}")

    return tuple(ramo(s) for s in SISTEMAS)


def criar_workflow(motor: Motor) -> Workflow:
    """Recebe no estado da sessão o pedido já validado, em `pedido`."""

    def planejar(ctx: Context) -> Event:
        pedido = Pedido(**ctx.state["pedido"])
        motor.planejar(pedido)
        return Event(output=vars(pedido), route=pedido.tipo)

    async def reconciliar(ctx: Context) -> dict[str, Any]:
        return await motor.reconciliar(Pedido(**ctx.state["pedido"]))

    criados, revogados = JoinNode(name="juntar_criados"), JoinNode(name="juntar_revogados")
    criar, revogar = ramos(motor, "criar"), ramos(motor, "revogar")
    return Workflow(
        name="acessos",
        edges=[
            (START, planejar, {"admissao": criar, "desligamento": revogar}),
            (criar, criados, reconciliar),
            (revogar, revogados, reconciliar),
        ],
    )
