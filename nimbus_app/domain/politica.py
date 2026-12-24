"""Quem decide o acesso: a política, a partir do time e do nível já canônicos. Nenhum modelo participa."""

from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import BaseModel, ConfigDict

Sistema = Literal["email", "github", "chat", "nuvem"]
SISTEMAS: tuple[Sistema, ...] = ("email", "github", "chat", "nuvem")
CONTA = "conta"


class Acesso(NamedTuple):
    sistema: Sistema
    recurso: str


class Bloco(BaseModel):
    # Chave desconhecida na política é erro: ignorá-la daria acesso a menos em silêncio.
    model_config = ConfigDict(extra="forbid", frozen=True)

    email: bool = False
    times_github: tuple[str, ...] = ()
    canais: tuple[str, ...] = ()
    papeis_nuvem: tuple[str, ...] = ()

    def acessos(self) -> list[Acesso]:
        return [
            *([Acesso("email", CONTA)] if self.email else []),
            *(Acesso("github", t) for t in self.times_github),
            *(Acesso("chat", c) for c in self.canais),
            *(Acesso("nuvem", p) for p in self.papeis_nuvem),
        ]


class Politica(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    todos: Bloco
    por_time: dict[str, Bloco]
    por_nivel: dict[str, Bloco]
    sensiveis: Bloco

    @classmethod
    def carregar(cls, caminho: Path) -> "Politica":
        return cls.model_validate_json(caminho.read_text(encoding="utf-8"))

    def acessos(self, time: str, nivel: str) -> list[Acesso]:
        """Soma dos três blocos, sem repetir. Time ou nível fora da política é erro, nunca um acesso menor."""
        if time not in self.por_time or nivel not in self.por_nivel:
            raise ValueError(f"time {time!r} ou nível {nivel!r} não está na política")
        soma = [*self.todos.acessos(), *self.por_time[time].acessos(), *self.por_nivel[nivel].acessos()]
        return sorted(dict.fromkeys(soma), key=lambda a: SISTEMAS.index(a.sistema))

    def sensivel(self, acesso: Acesso) -> bool:
        return acesso in self.sensiveis.acessos()

    def universo(self, sistema: Sistema) -> list[str]:
        """Todo recurso daquele sistema citado em qualquer lugar da política: onde o desligamento procura."""
        blocos = [self.todos, *self.por_time.values(), *self.por_nivel.values(), self.sensiveis]
        return list(dict.fromkeys(a.recurso for b in blocos for a in b.acessos() if a.sistema == sistema))
