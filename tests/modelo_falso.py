"""Modelo falso: devolve o JSON que o próprio texto do teste traz depois de `JSON:`. Assim nenhum teste gasta cota."""

import json
from collections.abc import AsyncGenerator
from typing import Any

from google.adk.models import BaseLlm, LlmRequest, LlmResponse
from google.genai import types


def frase(texto: str, **campos: Any) -> str:
    return f"{texto} JSON:{json.dumps(campos, ensure_ascii=False)}"


class ModeloFalso(BaseLlm):
    model: str = "falso"
    falhas: list[str] = []
    """Consumidas uma por chamada: `erro`, `vazio`, `invalido`, `ok` ou o JSON a devolver no lugar do que o texto traz."""
    recebidos: list[str] = []

    async def generate_content_async(self, llm_request: LlmRequest, stream: bool = False) -> AsyncGenerator[LlmResponse, None]:
        assert not llm_request.config.tools, "o agente não pode ter ferramentas"
        texto = "".join(p.text or "" for p in llm_request.contents[-1].parts or [])
        self.recebidos.append(texto)
        falha = self.falhas.pop(0) if self.falhas else None
        if falha == "erro":
            raise ConnectionError("fora do ar")
        if falha and falha.startswith("{"):
            texto = f"JSON:{falha}"
        saida = {"vazio": "", "invalido": '{"tipo": "promocao"}'}.get(falha or "", texto.rsplit("JSON:", 1)[-1] if "JSON:" in texto else "{}")
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=saida)]), model_version="falso")
