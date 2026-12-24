"""Configuração lida do .env. Um valor no .env vence a variável herdada do terminal."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

RAIZ = Path(__file__).resolve().parent.parent
MODELO_PADRAO = "gemini-3.5-flash-lite"


@dataclass(frozen=True)
class Config:
    modelo: str = MODELO_PADRAO
    # IPv4 direto: os serviços só escutam nele, e "localhost" tenta IPv6 antes no Windows.
    sistemas_url: str = "http://127.0.0.1:8100"
    diretorio_url: str = "http://127.0.0.1:8765/mcp"
    politica: Path = RAIZ / "dados" / "politica.json"
    dados: Path = RAIZ / "var"


def carregar() -> Config:
    """Lê o .env e deixa a chave onde o SDK do Gemini a procura. A chave nunca entra no objeto de configuração."""
    valores = {**os.environ, **{k: v for k, v in dotenv_values(RAIZ / ".env").items() if v}}
    chave = valores.get("GOOGLE_API_KEY", "").strip()
    if not chave:
        raise SystemExit("Falta GOOGLE_API_KEY. Copie .env.example para .env e preencha a chave do Google AI Studio.")
    os.environ["GOOGLE_API_KEY"] = chave
    # Estas variáveis herdadas mudariam a chave ou o serviço usado.
    for nome in ("GEMINI_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI", "GOOGLE_GENAI_USE_ENTERPRISE"):
        os.environ.pop(nome, None)
    return Config(modelo=valores.get("GEMINI_MODEL", "").strip() or MODELO_PADRAO)
