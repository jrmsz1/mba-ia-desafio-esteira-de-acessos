"""Casos de uso da API: abrir, responder, consultar e ler a trilha. Liga o domínio à sessão do ADK."""

import asyncio
import logging
from collections import defaultdict
from typing import Any
from uuid import uuid4

from google.adk import Runner, Workflow
from google.adk.apps import App
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types

from nimbus_app.application.motor import Motor
from nimbus_app.observability.plugin import PluginDaTrilha
from nimbus_app.persistence.banco import CAMPOS, PROCESSANDO
from nimbus_app.workflows.esteira import texto_da_resposta

log = logging.getLogger(__name__)
APP, USUARIO, PAUSA = "esteira", "rh", "adk_request_input"


class PedidoInexistente(Exception):
    pass


class PendenciaInexistente(Exception):
    """Não há pendência aberta com esse id nesse pedido: nunca houve, ou já foi respondida."""


class RespostaInvalida(Exception):
    """A resposta não tem o formato que a pendência pede. A pendência continua aberta."""


class Servico:
    def __init__(self, motor: Motor, workflow: Workflow, banco_adk: str) -> None:
        self._motor, self._banco = motor, motor.banco
        self._sessoes = SqliteSessionService(banco_adk)
        self._runner = Runner(app=App(name=APP, root_agent=workflow, plugins=[PluginDaTrilha(self._banco)]), session_service=self._sessoes)
        self._travas: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._retomadas: set[asyncio.Task[None]] = set()

    async def abrir(self, texto: str) -> dict[str, Any]:
        pedido_id = uuid4().hex[:12]
        self._banco.abrir_pedido(pedido_id, texto)
        self._banco.registrar(pedido_id, "pedido_recebido", {"texto": texto})
        async with self._travas[pedido_id]:
            await self._sessoes.create_session(app_name=APP, user_id=USUARIO, session_id=pedido_id)
            await self._avancar(pedido_id, types.Part(text=texto))
        return self._objeto(pedido_id)

    async def responder(self, pedido_id: str, pendencia_id: str, resposta: dict[str, Any]) -> dict[str, Any]:
        self._exigir(pedido_id)
        aberta = self._banco.pendencia_aberta(pedido_id)
        if not aberta or aberta["id"] != pendencia_id:
            raise PendenciaInexistente
        resposta = _conferir_formato(aberta["tipo"], resposta)
        # O ADK aceita resposta repetida em silêncio. Quem garante que ela vale uma vez só é este registro.
        if not self._banco.consumir_pendencia(pedido_id, pendencia_id, resposta):
            raise PendenciaInexistente
        self._banco.mudar_situacao(pedido_id, PROCESSANDO)
        self._banco.registrar(pedido_id, "resposta", {"pendencia_id": pendencia_id, "tipo": aberta["tipo"], "resposta": resposta})
        async with self._travas[pedido_id]:
            await self._avancar(pedido_id, _parte(aberta, resposta), aberta)
        return self._objeto(pedido_id)

    async def consultar(self, pedido_id: str) -> dict[str, Any]:
        self._exigir(pedido_id)
        async with self._travas[pedido_id]:  # em andamento não é uma situação do contrato: espera terminar
            return self._objeto(pedido_id)

    def trilha(self, pedido_id: str) -> list[dict[str, Any]]:
        self._exigir(pedido_id)
        return self._banco.trilha(pedido_id)

    # Execução no ADK

    async def _avancar(self, pedido_id: str, parte: types.Part, respondida: dict[str, Any] | None = None) -> None:
        """Roda o grafo até o fim ou até a próxima pausa, e grava no domínio onde ele parou."""
        try:
            mensagem = types.Content(role="user", parts=[parte])
            async for _ in self._runner.run_async(user_id=USUARIO, session_id=pedido_id, new_message=mensagem):
                pass
        except Exception as e:
            log.exception("pedido %s", pedido_id)
            if respondida and respondida["tipo"] == "dado_faltante" and not self._banco.operacoes(pedido_id):
                self._perguntar_de_novo(pedido_id, respondida, type(e).__name__, getattr(e, "code", None))
                return
            self._falhar(pedido_id, type(e).__name__, getattr(e, "code", None))
            return
        await self._sincronizar(pedido_id)

    def _perguntar_de_novo(self, pedido_id: str, respondida: dict[str, Any], motivo: str, codigo: Any) -> None:
        """A resposta do RH não pôde ser lida por falha nossa. Nada foi criado, então a pergunta volta, com id novo."""
        pergunta = respondida.get("pergunta", respondida["mensagem"])
        dados = {"tipo": "dado_faltante", "mensagem": f"Não consegui processar a resposta agora. Envie de novo, por favor. {pergunta}", "pergunta": pergunta}
        pendencia_id = f"{pedido_id}-repetir-{len(self._banco.respostas(pedido_id))}"
        self._banco.registrar(pedido_id, "resposta_nao_processada", {"motivo": motivo, "codigo": codigo})
        self._abrir_pendencia(pedido_id, pendencia_id, dados)

    def _abrir_pendencia(self, pedido_id: str, pendencia_id: str, dados: dict[str, Any]) -> None:
        self._banco.abrir_pendencia(pedido_id, pendencia_id, dados)
        self._banco.mudar_situacao(pedido_id, "aguardando_resposta")
        self._banco.registrar(pedido_id, "pendencia", {"id": pendencia_id, **dados})

    async def _sincronizar(self, pedido_id: str) -> None:
        pausas, respondidas = await self._pausas(pedido_id)
        for pausa_id, dados in pausas.items():
            if pausa_id not in respondidas:
                self._abrir_pendencia(pedido_id, pausa_id, dados)
                return
        if self._banco.pedido(pedido_id)["situacao"] == PROCESSANDO:
            self._falhar(pedido_id, "SemConclusao")

    async def _pausas(self, pedido_id: str) -> tuple[dict[str, dict[str, Any]], set[str]]:
        sessao = await self._sessoes.get_session(app_name=APP, user_id=USUARIO, session_id=pedido_id)
        eventos = sessao.events if sessao else []
        pausas = {c.id: c.args["payload"] for e in eventos for c in e.get_function_calls() if c.name == PAUSA}
        return pausas, {r.id for e in eventos for r in e.get_function_responses()}

    def _falhar(self, pedido_id: str, motivo: str, codigo: Any = None) -> None:
        self._banco.mudar_situacao(pedido_id, "falhou")
        self._banco.registrar(pedido_id, "conclusao", {"situacao": "falhou", "motivo": motivo, "codigo": codigo})

    # Subida da API

    def retomar(self) -> None:
        """Pedidos que uma queda deixou no meio. Os que esperam uma pessoa não precisam de nada."""
        for pedido_id in self._banco.pedidos_em(PROCESSANDO):
            tarefa = asyncio.create_task(self._retomar(pedido_id))
            self._retomadas.add(tarefa)
            tarefa.add_done_callback(self._retomadas.discard)

    async def _retomar(self, pedido_id: str) -> None:
        async with self._travas[pedido_id]:
            pausas, respondidas = await self._pausas(pedido_id)
            guardadas = self._banco.respostas(pedido_id)
            faltou_entregar = [p for p in pausas if p not in respondidas and p in guardadas]
            faltou_gravar = [p for p in pausas if p not in respondidas and p not in guardadas]
            if faltou_entregar:
                self._banco.registrar(pedido_id, "retomada", {"pendencia_id": faltou_entregar[0]})
                pendencia = {"id": faltou_entregar[0], **pausas[faltou_entregar[0]]}
                await self._avancar(pedido_id, _parte(pendencia, guardadas[pendencia["id"]]), pendencia)
            elif faltou_gravar:
                await self._sincronizar(pedido_id)
            elif (ultima := self._banco.ultima_respondida(pedido_id)) and "pergunta" in ultima and not self._banco.operacoes(pedido_id):
                # Pergunta repetida: o ADK não a conhece. Nada foi planejado, então ler a resposta de novo é seguro.
                self._banco.registrar(pedido_id, "retomada", {"pendencia_id": ultima["id"]})
                await self._avancar(pedido_id, _parte(ultima, guardadas[ultima["id"]]), ultima)
            else:
                self._falhar(pedido_id, "Interrompido")

    async def fechar(self) -> None:
        for tarefa in self._retomadas:
            tarefa.cancel()
        await self._runner.close()

    # Resposta

    def existe(self, pedido_id: str) -> bool:
        return self._banco.pedido(pedido_id) is not None

    def _exigir(self, pedido_id: str) -> None:
        if not self.existe(pedido_id):
            raise PedidoInexistente

    def _objeto(self, pedido_id: str) -> dict[str, Any]:
        """Os cinco campos do contrato, iguais nas três rotas."""
        p = self._banco.pedido(pedido_id)
        return {
            "pedido_id": pedido_id,
            "situacao": p["situacao"],
            "pendencia": self._banco.pendencia_aberta(pedido_id),
            "pedido": {c: p[c] for c in CAMPOS},
            "acessos": self._motor.acessos(pedido_id),
        }


def _parte(pendencia: dict[str, Any], resposta: dict[str, Any]) -> types.Part:
    """A resposta de uma pausa volta ao ponto do grafo. A de uma pergunta repetida recomeça a leitura, com o que a sessão já sabe."""
    if "pergunta" in pendencia:
        return types.Part(text=texto_da_resposta(pendencia["pergunta"], resposta["texto"]))
    return types.Part(function_response=types.FunctionResponse(id=pendencia["id"], name=PAUSA, response=resposta))


def _conferir_formato(tipo: str, resposta: dict[str, Any]) -> dict[str, Any]:
    """Fica só com o campo esperado. Na aprovação, apenas os booleanos true e false valem."""
    if tipo == "aprovacao":
        if not isinstance(resposta.get("aprovado"), bool):
            raise RespostaInvalida('esta pendência espera {"aprovado": true} ou {"aprovado": false}')
        return {"aprovado": resposta["aprovado"]}
    texto = resposta.get("texto")
    if not isinstance(texto, str) or not texto.strip():
        raise RespostaInvalida('esta pendência espera {"texto": "..."}')
    return {"texto": texto.strip()}
