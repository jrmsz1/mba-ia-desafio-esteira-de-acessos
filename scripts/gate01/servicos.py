"""GATE01: prova dos simuladores oficiais. Só leitura nos quatro sistemas; as consultas passam pelo MCP.

Uso: uv run python scripts/gate01/servicos.py   (com nimbus-sistemas e nimbus-diretorio no ar)
"""

import asyncio
import json
import subprocess
import sys
from pathlib import Path

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SISTEMAS = "http://localhost:8100"
DIRETORIO = "http://localhost:8765/mcp"
LOG = Path("var/diretorio-consultas.log")
falhas = 0


def conferir(nome: str, ok: bool, detalhe: object = "") -> None:
    global falhas
    falhas += not ok
    print(f"{'ok   ' if ok else 'FALHA'} {nome}" + (f": {detalhe}" if detalhe != "" else ""))


async def main() -> None:
    linhas = lambda: LOG.read_text(encoding="utf-8").splitlines() if LOG.exists() else []  # noqa: E731
    antes = len(linhas())
    async with streamablehttp_client(DIRETORIO) as (leitura, escrita, _), ClientSession(leitura, escrita) as mcp:
        inicio = await mcp.initialize()
        nomes = sorted(t.name for t in (await mcp.list_tools()).tools)
        conferir("quatro ferramentas MCP", nomes == ["consultar_colaborador", "consultar_time", "listar_cargos", "listar_times"], nomes)
        print("      servidor", inicio.serverInfo.name, inicio.protocolVersion)

        async def chamar(nome: str, **args: str) -> dict:
            r = await mcp.call_tool(nome, args)
            print("      formato:", "structuredContent" if r.structuredContent else "texto", "isError", r.isError)
            return r.structuredContent or json.loads(r.content[0].text)

        conferir("consultar_time sem acento", (await chamar("consultar_time", nome_ou_id="RISCO")).get("id") == "risco")
        conferir("time inexistente", (await chamar("consultar_time", nome_ou_id="Jurídico")) == {"encontrado": False})
        cargos = await chamar("listar_cargos")
        conferir("cargos e níveis", len(cargos["cargos"]) == 3 and cargos["niveis"] == ["junior", "pleno", "senior"])
        conferir("gestora da Plataforma", (await chamar("consultar_time", nome_ou_id="plataforma"))["gestor"]["nome"] == "Sofia Arantes")
        conferir("colaborador ativo", (await chamar("consultar_colaborador", nome_ou_email="marcos vieira"))["situacao"] == "ativo")
    novas = linhas()[antes:]
    conferir("consultas registradas em var/diretorio-consultas.log", len(novas) == 5, len(novas))

    async with httpx.AsyncClient(base_url=SISTEMAS) as http:
        for email in ("marcos.vieira@nimbus.dev", "priscila.alencar@nimbus.dev", "carla.mendes@nimbus.dev"):
            print("     ", email, (await http.get("/admin/estado", params={"email": email})).json())
        papeis = (await http.get("/nuvem/papeis", params={"email": "marcos.vieira@nimbus.dev"})).json()
        conferir("consulta de leitura na nuvem", len(papeis["atribuicoes"]) == 4)
    for args, esperado in ((["marcos.vieira@nimbus.dev", "--time", "pagamentos", "--cargo", "engenheiro-de-software", "--nivel", "senior"], 0), (["marcos.vieira@nimbus.dev", "--desligado"], 1), (["carla.mendes@nimbus.dev", "--desligado"], 0)):
        codigo = subprocess.run(["nimbus-verificar", "--pessoa", *args], capture_output=True).returncode
        conferir(f"verificador {' '.join(args)}", codigo == esperado, f"código {codigo}")


asyncio.run(main())
print("SERVIÇOS", "REPROVADOS" if falhas else "OK")
sys.exit(bool(falhas))
