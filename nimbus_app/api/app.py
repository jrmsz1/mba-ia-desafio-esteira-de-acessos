"""A API da esteira, em http://localhost:8000. Suba com `uv run esteira-api`."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from google.adk.models import BaseLlm
from pydantic import BaseModel, StringConstraints

from nimbus_app.adapters.diretorio import Diretorio
from nimbus_app.adapters.sistemas import Conexao
from nimbus_app.application.motor import Motor
from nimbus_app.application.servico import PedidoInexistente, PendenciaInexistente, RespostaInvalida, Servico
from nimbus_app.config import Config, carregar
from nimbus_app.domain.politica import Politica
from nimbus_app.persistence.banco import Banco
from nimbus_app.workflows.esteira import criar_workflow

PORTA = 8000


class NovoPedido(BaseModel):
    texto: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class NovaResposta(BaseModel):
    pendencia_id: str
    resposta: dict[str, Any]


def criar_app(config: Config, modelo: str | BaseLlm | None = None) -> FastAPI:
    @asynccontextmanager
    async def ciclo(app: FastAPI) -> AsyncIterator[None]:
        banco, conexao = Banco(config.dados / "esteira.db"), Conexao(config.sistemas_url, espera_leitura=60)
        motor = Motor(Politica.carregar(config.politica), banco, conexao)
        workflow = criar_workflow(motor, Diretorio(config.diretorio_url), modelo or config.modelo)
        servico = app.state.servico = Servico(motor, workflow, str(config.dados / "adk.db"))
        servico.retomar()
        try:
            yield
        finally:
            await servico.fechar()
            await conexao.fechar()
            banco.fechar()

    app = FastAPI(title="Esteira de acessos da Nimbus", lifespan=ciclo)

    @app.exception_handler(PedidoInexistente)
    async def sem_pedido(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse({"erro": "pedido não encontrado"}, 404)

    @app.exception_handler(PendenciaInexistente)
    async def sem_pendencia(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse({"erro": "não existe pendência aberta com esse id nesse pedido"}, 409)

    @app.exception_handler(RespostaInvalida)
    async def resposta_invalida(_: Request, erro: Exception) -> JSONResponse:
        return JSONResponse({"erro": str(erro)}, 422)

    @app.exception_handler(RequestValidationError)
    async def corpo_invalido(req: Request, erro: RequestValidationError) -> Response:
        # Pedido inexistente é 404 mesmo com o corpo errado.
        pedido_id = req.path_params.get("pedido_id")
        if pedido_id and not app.state.servico.existe(pedido_id):
            return await sem_pedido(req, erro)
        return await request_validation_exception_handler(req, erro)

    @app.post("/pedidos", status_code=201)
    async def abrir(corpo: NovoPedido) -> dict[str, Any]:
        return await app.state.servico.abrir(corpo.texto)

    @app.post("/pedidos/{pedido_id}/respostas")
    async def responder(pedido_id: str, corpo: NovaResposta) -> dict[str, Any]:
        return await app.state.servico.responder(pedido_id, corpo.pendencia_id, corpo.resposta)

    @app.get("/pedidos/{pedido_id}")
    async def consultar(pedido_id: str) -> dict[str, Any]:
        return await app.state.servico.consultar(pedido_id)

    @app.get("/pedidos/{pedido_id}/trilha")
    async def trilha(pedido_id: str) -> list[dict[str, Any]]:
        return app.state.servico.trilha(pedido_id)

    return app


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    uvicorn.run(criar_app(carregar()), host="127.0.0.1", port=PORTA)


if __name__ == "__main__":
    main()
