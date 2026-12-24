"""Os simuladores oficiais, com o comando e os atrasos padrão. As rotas /admin preparam cenário e conferem resultado, só nos testes."""

import os
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest

URL = "http://127.0.0.1:8100"
RAIZ = Path(__file__).resolve().parent.parent


class Simuladores:
    def __init__(self) -> None:
        self.http = httpx.Client(base_url=URL, timeout=30)

    def reset(self) -> None:
        self.http.post("/admin/reset").raise_for_status()

    def falhas(self, **config: dict[str, Any]) -> None:
        self.http.post("/admin/falhas", json=config).raise_for_status()

    def registro(self) -> list[dict[str, Any]]:
        return self.http.get("/admin/registro").json()

    def escritas(self) -> list[dict[str, Any]]:
        return [c for c in self.registro() if not c["operacao"].startswith("listar_")]

    def estado(self, email: str) -> dict[str, Any]:
        return self.http.get("/admin/estado", params={"email": email}).json()

    def verificar(self, email: str, *args: str) -> int:
        """O verificador oficial, como comando."""
        return subprocess.run(["nimbus-verificar", "--pessoa", email, *args], capture_output=True, cwd=RAIZ, env={**os.environ, "PYTHONUTF8": "1"}).returncode


@pytest.fixture(scope="session")
def _servidor() -> Iterator[None]:
    try:
        httpx.get(f"{URL}/admin/falhas", timeout=2)
    except httpx.HTTPError:
        pass
    else:
        pytest.exit("Já há algo na porta 8100. Pare nimbus-sistemas: os testes sobem o próprio e apagam o estado dele.", 2)
    # NIMBUS_ESPERA_MS fica de fora: a prova vale para o atraso oficial.
    env = {k: v for k, v in os.environ.items() if k != "NIMBUS_ESPERA_MS"}
    processo = subprocess.Popen(["nimbus-sistemas"], cwd=RAIZ, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                httpx.get(f"{URL}/admin/falhas", timeout=1)
                break
            except httpx.HTTPError:
                time.sleep(0.1)
        else:
            pytest.exit("nimbus-sistemas não subiu", 2)
        yield
    finally:
        # No Windows o comando é um lançador: encerra também o Python que ele abriu.
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(processo.pid)], capture_output=True)
        else:
            processo.terminate()
        processo.wait(10)


@pytest.fixture
def sim(_servidor: None) -> Iterator[Simuladores]:
    s = Simuladores()
    s.reset()
    yield s
    s.reset()
    s.http.close()
