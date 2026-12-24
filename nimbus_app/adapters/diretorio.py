"""O diretório da Nimbus, sempre pelo servidor MCP. Cada consulta vira linha na trilha."""

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


class DiretorioIndisponivel(Exception):
    """O diretório não respondeu dentro do prazo. Sem ele nenhum pedido segue."""


class Consultas:
    """Uma sessão MCP aberta, com as quatro ferramentas oficiais."""

    def __init__(self, sessao: ClientSession, registrar: Callable[[dict[str, Any]], None]) -> None:
        self._sessao, self._registrar = sessao, registrar

    async def _chamar(self, ferramenta: str, **argumentos: str) -> dict[str, Any]:
        r = await self._sessao.call_tool(ferramenta, argumentos)
        if r.isError:
            raise RuntimeError(f"a ferramenta {ferramenta} devolveu erro")
        dados = r.structuredContent or json.loads(r.content[0].text)
        self._registrar({"ferramenta": ferramenta, "argumentos": argumentos, "resultado": dados})
        return dados

    async def times(self) -> list[dict[str, Any]]:
        return (await self._chamar("listar_times"))["times"]

    async def time(self, nome_ou_id: str) -> dict[str, Any] | None:
        r = await self._chamar("consultar_time", nome_ou_id=nome_ou_id)
        return r if r["encontrado"] else None

    async def cargos_e_niveis(self) -> tuple[list[dict[str, Any]], list[str]]:
        r = await self._chamar("listar_cargos")
        return r["cargos"], r["niveis"]

    async def colaborador(self, nome_ou_email: str) -> dict[str, Any] | None:
        r = await self._chamar("consultar_colaborador", nome_ou_email=nome_ou_email)
        return r if r["encontrado"] else None


class Diretorio:
    def __init__(self, url: str, prazo: float = 30) -> None:
        self._url, self._prazo = url, prazo

    @asynccontextmanager
    async def _abrir(self, registrar: Callable[[dict[str, Any]], None]) -> AsyncIterator[Consultas]:
        async with streamablehttp_client(self._url, timeout=10) as (leitura, escrita, _), ClientSession(leitura, escrita) as sessao:
            await sessao.initialize()
            yield Consultas(sessao, registrar)

    async def usar[T](self, registrar: Callable[[dict[str, Any]], None], consulta: Callable[[Consultas], Any]) -> T:
        """Roda `consulta` numa sessão, repetindo tudo se a conexão falhar. São só leituras: repetir é seguro."""
        fim, espera = asyncio.get_running_loop().time() + self._prazo, 0.3
        while True:
            try:
                async with asyncio.timeout(15), self._abrir(registrar) as consultas:
                    return await consulta(consultas)
            except Exception as e:
                if asyncio.get_running_loop().time() + espera > fim:
                    raise DiretorioIndisponivel("o diretório não respondeu") from e
            await asyncio.sleep(espera)
            espera = min(espera * 2, 5)
