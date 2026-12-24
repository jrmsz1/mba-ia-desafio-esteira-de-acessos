"""GATE01, prova E: quais hooks enxergam uma consulta MCP. Modelo falso, servidor MCP e McpToolset reais."""

import asyncio
import sys
from collections.abc import AsyncGenerator
from typing import Any

from google.adk import Agent, Runner
from google.adk.apps import App
from google.adk.models import BaseLlm, LlmRequest, LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from google.genai import types

vistos: list[tuple[str, Any]] = []


class ModeloFalso(BaseLlm):
    async def generate_content_async(self, llm_request: LlmRequest, stream: bool = False) -> AsyncGenerator[LlmResponse, None]:
        respondeu = any(p.function_response for c in llm_request.contents for p in c.parts or [])
        parte = types.Part(text="feito") if respondeu else types.Part(function_call=types.FunctionCall(id="c1", name="consultar_time", args={"nome_ou_id": "Risco"}))
        yield LlmResponse(content=types.Content(role="model", parts=[parte]))


class Espiao(BasePlugin):
    async def before_tool_callback(self, *, tool: Any, tool_args: dict, tool_context: Any) -> None:
        vistos.append(("before_tool", (tool.name, tool_args)))

    async def after_tool_callback(self, *, tool: Any, tool_args: dict, tool_context: Any, result: Any) -> None:
        vistos.append(("after_tool", result))


async def main() -> bool:
    ferramentas = McpToolset(connection_params=StreamableHTTPConnectionParams(url="http://127.0.0.1:8765/mcp"))
    agente = Agent(name="leitor", model=ModeloFalso(model="falso"), tools=[ferramentas])
    servico = InMemorySessionService()
    runner = Runner(app=App(name="mcp", root_agent=agente, plugins=[Espiao(name="espiao")]), session_service=servico)
    await servico.create_session(app_name="mcp", user_id="u", session_id="s")
    async for _ in runner.run_async(user_id="u", session_id="s", new_message=types.Content(role="user", parts=[types.Part(text="x")])):
        pass
    await ferramentas.close()
    for v in vistos:
        print("     ", v[0], str(v[1])[:200])
    return [v[0] for v in vistos] == ["before_tool", "after_tool"] and "Otávio Lins" in str(vistos[1][1])


ok = asyncio.run(main())
print("ok    " if ok else "FALHA ", "consulta MCP feita por McpToolset aparece em before_tool e after_tool, com o resultado")
print("       consulta MCP feita por código não passa por ferramenta do ADK: a trilha precisa registrá-la no cliente")
sys.exit(not ok)
