"""Os simuladores oficiais, com o comando e os atrasos padrão. As rotas /admin preparam cenário e conferem resultado, só nos testes."""

import os
import socket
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


def encerrar(processo: subprocess.Popen) -> None:
    """Mata sem aviso. No Windows o comando é um lançador: encerra também o Python que ele abriu."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(processo.pid)], capture_output=True)
    else:
        processo.kill()
    processo.wait(10)


def esperar_porta(porta: int) -> None:
    for _ in range(300):
        try:
            socket.create_connection(("127.0.0.1", porta), 0.5).close()
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"nada subiu na porta {porta}")


def _servico(comando: str, porta: int) -> Iterator[None]:
    try:
        socket.create_connection(("127.0.0.1", porta), 1).close()
    except OSError:
        pass
    else:
        pytest.exit(f"Já há algo na porta {porta}. Pare {comando}: os testes sobem o próprio e apagam o estado dele.", 2)
    # NIMBUS_ESPERA_MS fica de fora: a prova vale para o atraso oficial.
    env = {k: v for k, v in os.environ.items() if k != "NIMBUS_ESPERA_MS"}
    processo = subprocess.Popen([comando], cwd=RAIZ, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        esperar_porta(porta)
        yield
    finally:
        encerrar(processo)


@pytest.fixture(scope="session")
def _servidor() -> Iterator[None]:
    yield from _servico("nimbus-sistemas", 8100)


@pytest.fixture(scope="session")
def diretorio() -> Iterator[None]:
    yield from _servico("nimbus-diretorio", 8765)


@pytest.fixture
def sim(_servidor: None) -> Iterator[Simuladores]:
    s = Simuladores()
    s.reset()
    yield s
    s.reset()
    s.http.close()
