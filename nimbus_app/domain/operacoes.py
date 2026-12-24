"""Pedido canônico, operação de acesso e as transições permitidas."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal

from nimbus_app.domain.politica import Acesso, Sistema

Acao = Literal["criar", "revogar"]


class Estado(StrEnum):
    PLANNED = "PLANNED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    IN_PROGRESS = "IN_PROGRESS"
    RECONCILING = "RECONCILING"
    RETRY_PENDING = "RETRY_PENDING"
    SUCCEEDED = "SUCCEEDED"
    SKIPPED_DENIED = "SKIPPED_DENIED"
    FAILED = "FAILED"


E = Estado
_EM_CURSO = {E.IN_PROGRESS, E.RECONCILING, E.RETRY_PENDING, E.SUCCEEDED, E.FAILED}
TRANSICOES: dict[Estado, set[Estado]] = {
    E.PLANNED: _EM_CURSO - {E.RECONCILING},
    # A única saída para a execução passa por PLANNED, e só a decisão do gestor a abre.
    E.AWAITING_APPROVAL: {E.PLANNED, E.SKIPPED_DENIED},
    E.IN_PROGRESS: _EM_CURSO,
    E.RECONCILING: _EM_CURSO,
    E.RETRY_PENDING: _EM_CURSO,
    E.SUCCEEDED: set(),
    E.SKIPPED_DENIED: set(),
    E.FAILED: set(),
}
EXECUTAVEIS = frozenset({E.PLANNED, E.IN_PROGRESS, E.RECONCILING, E.RETRY_PENDING})


@dataclass(frozen=True)
class Pedido:
    """Pedido com valores já conferidos no diretório. No desligamento, time, cargo e nível ficam vazios."""

    id: str
    tipo: Literal["admissao", "desligamento"]
    pessoa: str
    email: str
    time: str | None = None
    cargo: str | None = None
    nivel: str | None = None


@dataclass(frozen=True)
class Operacao:
    pedido_id: str
    acao: Acao
    email: str
    acesso: Acesso
    sensivel: bool = False
    estado: Estado = Estado.PLANNED
    tentativas: int = 0
    evidencia: dict[str, Any] = field(default_factory=dict)

    @property
    def id(self) -> str:
        """Igual em toda tentativa e retomada: é também a Idempotency-Key do chat."""
        return f"{self.pedido_id}:{self.acao}:{self.sistema}:{self.acesso.recurso}"

    @property
    def sistema(self) -> Sistema:
        return self.acesso.sistema
