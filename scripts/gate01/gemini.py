"""GATE01: validação econômica do Gemini pelo ADK, com no máximo duas gerações no total e sem retry.

uv run python scripts/gate01/gemini.py listar            confere a chave e lista os modelos (não gera texto)
uv run python scripts/gate01/gemini.py extrair <modelo>  uma extração estruturada real

A chave nunca é impressa.
"""

import asyncio
import json
import os
import sys
import time
import warnings
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

LIMITE = 2
CONTADOR = Path("var/gate01-gemini.jsonl")
ENUNCIADO = "Admissão do Rodrigo Salles como analista de produto pleno, começa semana que vem."


def preparar_chave() -> None:
    """O .env vence variável herdada do terminal, e só GOOGLE_API_KEY vale: o SDK a prefere a GEMINI_API_KEY."""
    arquivo = dotenv_values(".env")
    chave = (arquivo.get("GOOGLE_API_KEY") or "").strip()
    herdada = os.environ.get("GOOGLE_API_KEY")
    print("GOOGLE_API_KEY no .env:", "preenchida" if chave else "VAZIA")
    print("GOOGLE_API_KEY herdada do terminal:", "não" if not herdada else ("igual" if herdada == chave else "DIFERENTE, ignorada"))
    print("GEMINI_API_KEY herdada do terminal:", "sim, ignorada" if os.environ.pop("GEMINI_API_KEY", None) else "não")
    for nome in ("GOOGLE_GENAI_USE_VERTEXAI", "GOOGLE_GENAI_USE_ENTERPRISE"):
        if os.environ.pop(nome, None):
            print(nome, "herdada, removida: a chave é do AI Studio")
    if not chave:
        print("Preencha GOOGLE_API_KEY no .env e rode de novo.")
        sys.exit(2)
    os.environ["GOOGLE_API_KEY"] = chave


def listar() -> None:
    from google.genai import Client

    cliente = Client()  # a lista é lida aos poucos e precisa do cliente vivo
    modelos = [m for m in cliente.models.list() if "generateContent" in (m.supported_actions or [])]
    print(f"{len(modelos)} modelos geram texto com esta chave. Flash:")
    for m in sorted(modelos, key=lambda m: m.name or ""):
        if "flash" in (m.name or "") and not any(x in m.name for x in ("image", "tts", "audio", "live")):
            print(f"  {m.name}  entrada {m.input_token_limit}  saída {m.output_token_limit}")


async def extrair(modelo: str) -> bool:
    from google.adk import Agent, Runner
    from google.adk.apps import App
    from google.adk.models import Gemini
    from google.adk.plugins.base_plugin import BasePlugin
    from google.adk.sessions import InMemorySessionService
    from google.genai import types

    from grafo import Extracao

    usadas = CONTADOR.read_text(encoding="utf-8").splitlines() if CONTADOR.exists() else []
    if len(usadas) >= LIMITE:
        print(f"Limite do gate atingido: {len(usadas)} de {LIMITE} chamadas.")
        return False

    visto: dict[str, Any] = {}

    class Medidor(BasePlugin):
        async def before_model_callback(self, **_: Any) -> None:
            # Conta antes de enviar: chamada que falha também gasta.
            CONTADOR.parent.mkdir(exist_ok=True)
            with CONTADOR.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"modelo": modelo, "em": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
            visto["inicio"] = time.perf_counter()

        async def after_model_callback(self, *, callback_context: Any, llm_response: Any) -> None:
            visto["latencia"] = time.perf_counter() - visto["inicio"]
            visto["modelo"] = llm_response.model_version
            u = llm_response.usage_metadata
            visto["tokens"] = u and {"entrada": u.prompt_token_count, "saida": u.candidates_token_count, "raciocinio": u.thoughts_token_count, "total": u.total_token_count}
            visto["fim"] = str(llm_response.finish_reason)

    agente = Agent(
        name="interpretar",
        model=Gemini(model=modelo, retry_options=types.HttpRetryOptions(attempts=1)),
        instruction="Extraia os campos do pedido do RH. Use null no que o texto não diz. Não deduza nem complete.",
        output_schema=Extracao,
        generate_content_config=types.GenerateContentConfig(temperature=0),
    )
    servico = InMemorySessionService()
    runner = Runner(app=App(name="gemini", root_agent=agente, plugins=[Medidor(name="medidor")]), session_service=servico)
    await servico.create_session(app_name="gemini", user_id="rh", session_id="s")
    saida = None
    async for evento in runner.run_async(user_id="rh", session_id="s", new_message=types.Content(role="user", parts=[types.Part(text=ENUNCIADO)])):
        if evento.error_code:
            print("erro da API:", evento.error_code, (evento.error_message or "")[:300])
        if evento.is_final_response() and evento.content:
            saida = "".join(p.text or "" for p in evento.content.parts or [] if not p.thought)
    print("modelo pedido:", modelo, "| efetivo:", visto.get("modelo"), "| fim:", visto.get("fim"))
    print("latência:", f"{visto['latencia']:.2f} s" if "latencia" in visto else "sem resposta", "| tokens:", visto.get("tokens"))
    print("resposta:", saida)
    if not saida:
        return False
    e = Extracao.model_validate_json(saida)
    certo = e.tipo == "admissao" and e.pessoa == "Rodrigo Salles" and e.time is None and "produto" in (e.cargo or "").lower() and (e.nivel or "").lower() == "pleno"
    print("ok    " if certo else "FALHA ", "extração correta, com time ausente e não inventado")
    return certo


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    acao = sys.argv[1] if len(sys.argv) > 1 else "listar"
    preparar_chave()
    if acao == "listar":
        listar()
    else:
        sys.exit(not asyncio.run(extrair(sys.argv[2])))
