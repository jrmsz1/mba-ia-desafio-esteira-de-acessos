"""Confere no diretório o que o modelo extraiu e diz o que falta perguntar. Quem decide é este código, não o modelo."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from nimbus_app.adapters.diretorio import Consultas, Diretorio
from nimbus_app.application.motor import Motor
from nimbus_app.domain.diretorio import achar_cargo, achar_nivel, dito_no_texto, nome_do_time
from nimbus_app.domain.operacoes import Pedido
from nimbus_app.domain.pessoa import email_corporativo, sem_tratamento
from nimbus_app.persistence.banco import CAMPOS


@dataclass
class Resultado:
    campos: dict[str, str | None]
    """O que levar para a próxima rodada."""
    perguntas: list[str] = field(default_factory=list)
    pedido: Pedido | None = None
    gestor: dict[str, str] | None = None
    conferido: bool = True
    """Falso quando os campos ainda não passaram pelo diretório: não podem aparecer como dados do pedido."""


class Validador:
    def __init__(self, diretorio: Diretorio, motor: Motor) -> None:
        self._diretorio, self._motor, self._banco = diretorio, motor, motor.banco

    async def validar(self, pedido_id: str, conhecidos: dict[str, Any], extraido: dict[str, Any]) -> Resultado:
        """Junta o que já estava conferido com o que chegou agora. Valor novo e escrito pelo RH substitui o anterior."""
        novos = {c: " ".join(v.split()) for c in CAMPOS if isinstance(v := extraido.get(c), str) and v.strip()}
        if "pessoa" in novos:
            novos["pessoa"] = sem_tratamento(novos["pessoa"])
        escrito, pessoa = self._banco.textos_do_rh(pedido_id), novos.get("pessoa") or conhecidos.get("pessoa")
        if inventados := {c: v for c, v in novos.items() if not dito_no_texto(c, v, escrito, pessoa)}:
            self._banco.registrar(pedido_id, "extracao_descartada", {"motivo": "não está no texto do RH", **inventados})
            novos = {c: v for c, v in novos.items() if c not in inventados}
        campos = {c: novos.get(c) or conhecidos.get(c) for c in CAMPOS}
        if campos["tipo"] is None:
            return Resultado(campos, ["É uma admissão ou um desligamento?"], conferido=False)
        registrar: Callable[[dict[str, Any]], None] = lambda d: self._banco.registrar(pedido_id, "consulta_diretorio", d)  # noqa: E731
        conferir = self._desligamento if campos["tipo"] == "desligamento" else self._admissao
        return await self._diretorio.usar(registrar, lambda d: conferir(pedido_id, campos, d))

    async def _desligamento(self, pedido_id: str, campos: dict[str, str | None], d: Consultas) -> Resultado:
        nome = campos["pessoa"]
        campos = dict.fromkeys(CAMPOS) | {"tipo": "desligamento"}
        if not nome:
            return Resultado(campos, ["Qual é o nome completo de quem está saindo?"])
        achado = await d.colaborador(nome)
        if not achado or achado["situacao"] != "ativo":
            return Resultado(campos, [f'Não há colaborador ativo chamado "{nome}" no diretório. Qual é o nome completo ou o e-mail de quem está saindo?'])
        # Nome e e-mail vêm do diretório: é o e-mail que define de quem os acessos saem.
        campos["pessoa"] = achado["nome"]
        return Resultado(campos, pedido=Pedido(pedido_id, "desligamento", achado["nome"], achado["email"]))

    async def _admissao(self, pedido_id: str, campos: dict[str, str | None], d: Consultas) -> Resultado:
        perguntas: list[str] = []
        quem = campos["pessoa"] or "a pessoa"
        email = None
        if not campos["pessoa"]:
            perguntas.append("Qual é o nome completo da pessoa?")
        else:
            try:
                email = email_corporativo(campos["pessoa"])
                problema = await self._ocupado(pedido_id, email, campos["pessoa"], d)
            except ValueError:
                problema = f'Não dá para montar o e-mail a partir de "{campos["pessoa"]}".'
            if problema:
                perguntas.append(f"{problema} Qual é o nome completo da pessoa?")
                campos["pessoa"] = None

        gestor = None
        if texto := campos["time"]:
            time = await d.time(nome_do_time(texto))
            gestor = time and {"nome": time["gestor"]["nome"], "email": time["gestor"]["email"]}
            campos["time"] = time["id"] if time else None
        if campos["time"] is None:
            times = ", ".join(t["nome"] for t in await d.times())
            perguntas.append(f'O time "{texto}" não existe no diretório. Os times são: {times}. Qual é o certo?' if texto else f"Qual é o time de {quem}? Os times são: {times}.")

        cargos, niveis = await d.cargos_e_niveis()
        if texto := campos["cargo"]:
            campos["cargo"] = achar_cargo(texto, cargos)
        if campos["cargo"] is None:
            lista = ", ".join(c["nome"] for c in cargos)
            perguntas.append(f'O cargo "{texto}" não existe no diretório. Os cargos são: {lista}. Qual é o certo?' if texto else f"Qual é o cargo de {quem}? Os cargos são: {lista}.")
        if texto := campos["nivel"]:
            campos["nivel"] = achar_nivel(texto, niveis)
        if campos["nivel"] is None:
            lista = ", ".join(niveis)
            perguntas.append(f'O nível "{texto}" não existe no diretório. Os níveis são: {lista}. Qual é o certo?' if texto else f"Qual é o nível de {quem}? Os níveis são: {lista}.")

        if perguntas:
            return Resultado(campos, perguntas)
        assert email and campos["pessoa"]
        return Resultado(campos, pedido=Pedido(pedido_id, "admissao", campos["pessoa"], email, campos["time"], campos["cargo"], campos["nivel"]), gestor=gestor)

    async def _ocupado(self, pedido_id: str, email: str, nome: str, d: Consultas) -> str | None:
        """Motivo para não usar o e-mail: já é de um colaborador ativo ou de outra pessoa admitida por aqui."""
        dono = await d.colaborador(email)
        if dono and dono["situacao"] == "ativo":
            return f"{dono['nome']} já está na empresa com o e-mail {email}."
        if await self._motor.conta_de_outra_pessoa(pedido_id, email, nome):
            return f"O e-mail {email} já é de outra pessoa."
        return None
