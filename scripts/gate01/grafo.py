"""GATE01: grafo de diagnóstico com o ADK real. Não é a solução; só prova o mecanismo.

O modelo é falso e determinístico, para a prova não gastar cota. Grafo, RequestInput, Runner, sessão e plugin são os do ADK.
Cada efeito e cada chamada ao modelo vira uma linha em `efeitos.jsonl`, fora do ADK, com o PID do processo.
"""

import asyncio
import json
import os
import time
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any, Literal

from google.adk import Agent, Context, Event, Runner, Workflow
from google.adk.apps import App
from google.adk.events import RequestInput
from google.adk.models import BaseLlm, LlmRequest, LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.adk.workflow import START, JoinNode, node
from google.genai import types
from pydantic import BaseModel

APP, USUARIO = "gate01", "rh"
SISTEMAS = ("email", "github", "chat", "nuvem")
PASTA = Path(os.environ.get("GATE01_PASTA", "var/gate01"))


def anotar(tipo: str, **dados: Any) -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    with (PASTA / "efeitos.jsonl").open("a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps({"tipo": tipo, "pid": os.getpid(), **dados}, ensure_ascii=False) + "\n")


class Extracao(BaseModel):
    """Campo ausente é null: o modelo não precisa inventar nada para respeitar o schema."""

    tipo: Literal["admissao", "desligamento"] | None = None
    pessoa: str | None = None
    time: str | None = None
    cargo: str | None = None
    nivel: str | None = None


class ModeloFalso(BaseLlm):
    """Responde pelo texto da última mensagem: só o suficiente para exercitar o grafo."""

    async def generate_content_async(self, llm_request: LlmRequest, stream: bool = False) -> AsyncGenerator[LlmResponse, None]:
        texto = "".join(p.text or "" for p in llm_request.contents[-1].parts or [])
        anotar("modelo", texto=texto, mensagens=len(llm_request.contents), schema=bool(llm_request.config.response_schema or llm_request.config.response_json_schema))
        if "VAZIO" in texto:
            saida = ""
        elif "INVALIDO" in texto:
            saida = '{"tipo": "promocao"}'
        else:
            achados: dict[str, Any] = {}
            if "Admissão" in texto:
                achados |= {"tipo": "admissao", "pessoa": "Pessoa Teste", "cargo": "engenheiro de software", "nivel": "sênior"}
            if "Desligamento" in texto:
                achados |= {"tipo": "desligamento", "pessoa": "Pessoa Teste"}
            for nome in ("Plataforma", "Risco", "Jurídico"):
                if nome in texto:
                    achados["time"] = nome
            saida = json.dumps(achados, ensure_ascii=False)
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=saida)]))


interpretar = Agent(name="interpretar", model=ModeloFalso(model="falso"), instruction="Extraia o pedido.", output_schema=Extracao)


def validar(ctx: Context, node_input: Any) -> Event:
    """Junta o que já se sabia ao que chegou agora. Time desconhecido vira ausente, nunca palpite."""
    anotar("no", nome="validar", entrada=str(node_input))
    novo = {k: v for k, v in dict(node_input).items() if v is not None}
    pedido = {**ctx.state.get("pedido", {}), **novo}
    if pedido.get("tipo") == "desligamento":
        return Event(output=pedido, state={"pedido": pedido}, route="desligamento")
    if pedido.get("time") not in ("Plataforma", "Risco"):
        pedido.pop("time", None)
        rodada = ctx.state.get("rodada", 0) + 1
        return Event(output={"rodada": rodada}, state={"pedido": pedido, "rodada": rodada}, route="falta")
    return Event(output=pedido, state={"pedido": pedido}, route="admissao")


async def perguntar(node_input: dict[str, Any]) -> AsyncGenerator[RequestInput, None]:
    yield RequestInput(interrupt_id=f"dado_{node_input['rodada']}", message="Qual é o time?", payload={"tipo": "dado_faltante"})


def ler_resposta(node_input: Any) -> str:
    anotar("no", nome="ler_resposta", entrada=node_input)
    return node_input["texto"]


def planejar(node_input: dict[str, Any]) -> dict[str, Any]:
    anotar("no", nome="planejar")
    return node_input


def ramo(sistema: str) -> Any:
    async def executar(node_input: dict[str, Any]) -> dict[str, Any]:
        inicio = time.time()
        await asyncio.sleep(0.4)
        anotar("efeito", sistema=sistema, inicio=inicio, fim=time.time())
        return {"sistema": sistema, "ok": True}

    return node(executar, name=sistema)


ramos = tuple(ramo(s) for s in SISTEMAS)
juntar = JoinNode(name="juntar")


def conferir(ctx: Context, node_input: dict[str, Any]) -> Event:
    anotar("no", nome="conferir", chaves=sorted(node_input))
    sensivel = ctx.state["pedido"]["time"] == "Plataforma"
    return Event(output=sorted(node_input), route="sensivel" if sensivel else "simples")


async def pedir_aprovacao() -> AsyncGenerator[RequestInput, None]:
    yield RequestInput(interrupt_id="aprovacao", message="Aprovar?", payload={"tipo": "aprovacao", "gestor": "Sofia Arantes"})


def decidir(node_input: Any) -> Event:
    anotar("no", nome="decidir", entrada=node_input)
    return Event(output=node_input, route="aprovado" if node_input["aprovado"] is True else "recusado")


def conceder() -> str:
    anotar("efeito", sistema="sensivel")
    return "concedido"


def revogar() -> str:
    anotar("efeito", sistema="revogacao")
    return "revogado"


def concluir(node_input: Any) -> dict[str, Any]:
    anotar("no", nome="concluir")
    return {"fim": True, "por": str(node_input)}


workflow = Workflow(
    name="esteira_minima",
    edges=[
        (START, interpretar, validar, {"falta": perguntar, "admissao": planejar, "desligamento": revogar}),
        (perguntar, ler_resposta, interpretar),
        (planejar, ramos, juntar, conferir, {"sensivel": pedir_aprovacao, "simples": concluir}),
        (pedir_aprovacao, decidir, {"aprovado": conceder, "recusado": concluir}),
        (conceder, concluir),
        (revogar, concluir),
    ],
)


class Espiao(BasePlugin):
    """Anota o que cada hook enxerga."""

    def __init__(self) -> None:
        super().__init__(name="espiao")

    async def on_user_message_callback(self, *, invocation_context: Any, user_message: types.Content) -> None:
        partes = [p.text or (p.function_response and p.function_response.model_dump(exclude_none=True)) for p in user_message.parts or []]
        anotar("hook", hook="on_user_message", partes=partes)

    async def on_event_callback(self, *, invocation_context: Any, event: Event) -> None:
        chamadas = [c.name for c in event.get_function_calls()]
        texto = "".join(p.text or "" for p in (event.content.parts if event.content else []) or [])
        anotar("hook", hook="on_event", autor=event.author, no=event.node_info.path, saida=event.output is not None, texto=texto, chamadas=chamadas, rota=event.actions.route)

    async def after_model_callback(self, *, callback_context: Any, llm_response: LlmResponse) -> None:
        anotar("hook", hook="after_model", texto=(llm_response.content.parts[0].text if llm_response.content else None), uso=bool(llm_response.usage_metadata))

    async def before_agent_callback(self, *, agent: Any, callback_context: Any) -> None:
        anotar("hook", hook="before_agent", agente=agent.name)

    async def after_agent_callback(self, *, agent: Any, callback_context: Any) -> None:
        anotar("hook", hook="after_agent", agente=agent.name)

    async def before_run_callback(self, *, invocation_context: Any) -> None:
        anotar("hook", hook="before_run")

    async def after_run_callback(self, *, invocation_context: Any) -> None:
        anotar("hook", hook="after_run")

    async def on_run_error_callback(self, **kw: Any) -> None:
        anotar("hook", hook="on_run_error", erro=repr(kw.get("error")))


def criar_runner() -> Runner:
    PASTA.mkdir(parents=True, exist_ok=True)
    return Runner(app=App(name=APP, root_agent=workflow, plugins=[Espiao()]), session_service=SqliteSessionService(str(PASTA / "adk.db")))


def pendencias(eventos: list[Event]) -> list[dict[str, Any]]:
    """Pedidos de entrada sem resposta, lidos dos eventos persistidos."""
    respondidas = {r.id for e in eventos for r in e.get_function_responses()}
    return [
        {"id": c.id, **(c.args or {})}
        for e in eventos
        for c in e.get_function_calls()
        if c.name == "adk_request_input" and c.id not in respondidas
    ]


async def executar(sessao: str, *, texto: str | None = None, resposta: tuple[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    runner = criar_runner()
    servico = runner.session_service
    if texto is not None:
        await servico.create_session(app_name=APP, user_id=USUARIO, session_id=sessao)
        parte = types.Part(text=texto)
    else:
        assert resposta
        parte = types.Part(function_response=types.FunctionResponse(id=resposta[0], name="adk_request_input", response=resposta[1]))
    saida, erro = None, None
    try:
        async for evento in runner.run_async(user_id=USUARIO, session_id=sessao, new_message=types.Content(role="user", parts=[parte])):
            if evento.output is not None:
                saida = evento.output
    except Exception as e:  # noqa: BLE001 - o diagnóstico quer ver qualquer falha
        erro = f"{type(e).__name__}: {str(e)[:200]}"
    estado = await servico.get_session(app_name=APP, user_id=USUARIO, session_id=sessao)
    return {"pid": os.getpid(), "pendencias": pendencias(estado.events), "saida": saida, "erro": erro, "eventos": len(estado.events), "pedido": estado.state.get("pedido")}


if __name__ == "__main__":
    import sys

    sessao, modo, *resto = sys.argv[1:]
    r = asyncio.run(executar(sessao, texto=resto[0]) if modo == "abrir" else executar(sessao, resposta=(resto[0], json.loads(resto[1]))))
    print(json.dumps(r, ensure_ascii=False, default=str), flush=True)
    os._exit(0)  # sai sem fechar nada, como um processo derrubado
