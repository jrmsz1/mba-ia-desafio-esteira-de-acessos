"""A API do produto com o modelo falso, num processo à parte: uv run python tests/api_falsa.py <pasta> <porta>"""

import sys
from pathlib import Path

import uvicorn
from modelo_falso import ModeloFalso

from nimbus_app.api.app import criar_app
from nimbus_app.config import Config

uvicorn.run(criar_app(Config(dados=Path(sys.argv[1])), ModeloFalso()), host="127.0.0.1", port=int(sys.argv[2]), log_level="error")
