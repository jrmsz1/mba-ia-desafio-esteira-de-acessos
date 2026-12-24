"""Plugin do ADK: grava na trilha cada chamada ao modelo, inclusive as que falharam.

O resto da trilha é gravado no ponto em que acontece. Consultas MCP e chamadas HTTP feitas por código não passam pelos hooks.
"""

import time
from typing import Any

from google.adk.models import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin

from nimbus_app.persistence.banco import Banco


class PluginDaTrilha(BasePlugin):
    def __init__(self, banco: Banco) -> None:
        super().__init__(name="trilha")
        self._banco = banco
        self._inicio: dict[str, float] = {}

    async def before_model_callback(self, *, callback_context: Any, llm_request: Any) -> None:
        self._inicio[callback_context.session.id] = time.perf_counter()

    async def after_model_callback(self, *, callback_context: Any, llm_response: LlmResponse) -> None:
        pedido_id = callback_context.session.id
        uso = llm_response.usage_metadata
        partes = (llm_response.content and llm_response.content.parts) or []
        self._banco.registrar(
            pedido_id,
            "modelo",
            {
                "modelo": llm_response.model_version,
                "segundos": self._segundos(pedido_id),
                "tokens": uso.total_token_count if uso else None,
                "resposta": "".join(p.text or "" for p in partes if not p.thought),
            },
        )

    async def on_model_error_callback(self, *, callback_context: Any, llm_request: Any, error: Exception) -> None:
        # Só tipo e código: a mensagem do SDK pode trazer detalhes da requisição.
        pedido_id = callback_context.session.id
        detalhe = {"erro": type(error).__name__, "codigo": getattr(error, "code", None), "segundos": self._segundos(pedido_id)}
        self._banco.registrar(pedido_id, "modelo", detalhe)

    def _segundos(self, pedido_id: str) -> float | None:
        inicio = self._inicio.pop(pedido_id, None)
        return None if inicio is None else round(time.perf_counter() - inicio, 2)
