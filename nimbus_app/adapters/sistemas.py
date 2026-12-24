"""Os quatro sistemas da Nimbus por HTTP. Cada chamada vira linha na trilha, e nenhuma falha vira exceção.

Consultar devolve o que existe para a pessoa, ou None quando a leitura não respondeu: "não sei" nunca é lido como "não tem".
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import quote

import httpx

from nimbus_app.domain.operacoes import Operacao
from nimbus_app.domain.politica import CONTA, Sistema

Registrar = Callable[[dict[str, Any]], None]
Presentes = dict[str, list[str]]
"""Recurso para identificadores no sistema de destino. Só a nuvem tem mais de um possível por recurso."""


@dataclass(frozen=True)
class Resposta:
    status: int | None
    corpo: Any = None
    erro: str | None = None
    # A requisição não chegou ao servidor.
    nao_enviada: bool = False

    @property
    def sem_efeito(self) -> bool:
        return self.nao_enviada or self.status == 503

    @property
    def recusada(self) -> bool:
        """O sistema entendeu e recusou: repetir igual não muda nada. 404 e 409 são tratados pela leitura seguinte."""
        return self.status is not None and 400 <= self.status < 500 and self.status not in (404, 408, 409, 425, 429)


def _json(r: httpx.Response) -> Any:
    try:
        return r.json()
    except ValueError:
        return None


class Conexao:
    def __init__(self, base_url: str, espera_leitura: float) -> None:
        # O servidor sempre responde, mesmo devagar: esperar é mais barato do que ficar na dúvida.
        self._http = httpx.AsyncClient(base_url=base_url, timeout=httpx.Timeout(espera_leitura, connect=5))

    async def fechar(self) -> None:
        await self._http.aclose()

    async def chamar(self, registrar: Registrar, sistema: Sistema, metodo: str, caminho: str, *, operacao: str | None = None, **mais: Any) -> Resposta:
        try:
            r = await self._http.request(metodo, caminho, **mais)
            resposta = Resposta(r.status_code, _json(r))
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout) as e:
            resposta = Resposta(None, erro=type(e).__name__, nao_enviada=True)
        except httpx.HTTPError as e:
            resposta = Resposta(None, erro=type(e).__name__)
        registrar(
            {"sistema": sistema, "chamada": f"{metodo} {caminho}", "status": resposta.status}
            | ({"parametros": mais["params"]} if "params" in mais else {})
            | ({"operacao": operacao} if operacao else {})
            | ({"erro": resposta.erro} if resposta.erro else {})
        )
        return resposta


class Adaptador(Protocol):
    sistema: Sistema
    # Criar de novo pode duplicar, e o sistema não oferece como evitar.
    duplica: bool

    async def presentes(self, c: Conexao, reg: Registrar, email: str, recursos: list[str]) -> Presentes | None: ...

    async def criar(self, c: Conexao, reg: Registrar, op: Operacao) -> Resposta: ...

    async def revogar(self, c: Conexao, reg: Registrar, op: Operacao, ids: list[str]) -> Resposta: ...


def _lista(r: Resposta, chave: str) -> list[Any] | None:
    lista = r.corpo.get(chave) if r.status == 200 and isinstance(r.corpo, dict) else None
    return lista if isinstance(lista, list) else None


class Email:
    sistema: Sistema = "email"
    duplica = False

    async def presentes(self, c: Conexao, reg: Registrar, email: str, recursos: list[str]) -> Presentes | None:
        contas = _lista(await c.chamar(reg, "email", "GET", "/email/contas"), "contas")
        return None if contas is None else ({CONTA: [email]} if email in contas else {})

    async def criar(self, c: Conexao, reg: Registrar, op: Operacao) -> Resposta:
        return await c.chamar(reg, "email", "POST", "/email/contas", operacao=op.id, json={"email": op.email})

    async def revogar(self, c: Conexao, reg: Registrar, op: Operacao, ids: list[str]) -> Resposta:
        return await c.chamar(reg, "email", "DELETE", f"/email/contas/{quote(op.email, safe='@')}", operacao=op.id)


class _PorGrupo:
    """GitHub e chat: um recurso é um grupo, e a consulta é feita grupo a grupo."""

    sistema: Sistema
    duplica = False
    caminho: str
    chave: str

    def _url(self, recurso: str) -> str:
        return self.caminho.format(quote(recurso, safe=""))

    def _do_email(self, item: Any, email: str) -> str | None:
        raise NotImplementedError

    async def presentes(self, c: Conexao, reg: Registrar, email: str, recursos: list[str]) -> Presentes | None:
        achados: Presentes = {}
        for recurso in recursos:
            membros = _lista(await c.chamar(reg, self.sistema, "GET", self._url(recurso)), self.chave)
            if membros is None:
                return None
            if ids := [i for m in membros if (i := self._do_email(m, email))]:
                achados[recurso] = ids
        return achados

    async def revogar(self, c: Conexao, reg: Registrar, op: Operacao, ids: list[str]) -> Resposta:
        return await c.chamar(reg, self.sistema, "DELETE", f"{self._url(op.acesso.recurso)}/{quote(op.email, safe='@')}", operacao=op.id)


class GitHub(_PorGrupo):
    sistema: Sistema = "github"
    caminho = "/github/times/{}/membros"
    chave = "membros"

    def _do_email(self, item: Any, email: str) -> str | None:
        return email if item == email else None

    async def criar(self, c: Conexao, reg: Registrar, op: Operacao) -> Resposta:
        return await c.chamar(reg, "github", "PUT", f"{self._url(op.acesso.recurso)}/{quote(op.email, safe='@')}", operacao=op.id)


class Chat(_PorGrupo):
    sistema: Sistema = "chat"
    caminho = "/chat/canais/{}/membros"
    chave = "registros"

    def _do_email(self, item: Any, email: str) -> str | None:
        return item["id"] if item["email"] == email else None

    async def criar(self, c: Conexao, reg: Registrar, op: Operacao) -> Resposta:
        # A mesma chave em toda repetição: o chat devolve o registro anterior em vez de criar outro.
        cabecalho = {"Idempotency-Key": quote(op.id, safe=":")}
        return await c.chamar(reg, "chat", "POST", self._url(op.acesso.recurso), operacao=op.id, json={"email": op.email}, headers=cabecalho)


class Nuvem:
    sistema: Sistema = "nuvem"
    duplica = True

    async def presentes(self, c: Conexao, reg: Registrar, email: str, recursos: list[str]) -> Presentes | None:
        """Tudo o que a pessoa tem na nuvem, esteja ou não na política."""
        atribuicoes = _lista(await c.chamar(reg, "nuvem", "GET", "/nuvem/papeis", params={"email": email}), "atribuicoes")
        if atribuicoes is None:
            return None
        achados: Presentes = {}
        for a in atribuicoes:
            # O filtro é do servidor; conferir aqui impede revogar de outra pessoa se ele falhar.
            if a["email"] == email:
                achados.setdefault(a["papel"], []).append(a["id"])
        return achados

    async def criar(self, c: Conexao, reg: Registrar, op: Operacao) -> Resposta:
        return await c.chamar(reg, "nuvem", "POST", "/nuvem/papeis", operacao=op.id, json={"email": op.email, "papel": op.acesso.recurso})

    async def revogar(self, c: Conexao, reg: Registrar, op: Operacao, ids: list[str]) -> Resposta:
        """Remove uma atribuição lida agora mesmo. Havendo mais de uma, a próxima volta remove a seguinte."""
        return await c.chamar(reg, "nuvem", "DELETE", f"/nuvem/papeis/{quote(ids[0], safe='')}", operacao=op.id)


ADAPTADORES: dict[Sistema, Adaptador] = {a.sistema: a for a in (Email(), GitHub(), Chat(), Nuvem())}
