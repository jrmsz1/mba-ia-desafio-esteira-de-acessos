"""Motor de acessos: planeja pela política, executa cada operação até confirmar e reconcilia no fim.

A regra que evita duplicar e esquecer é uma só: ler, escrever apenas o que falta e ler de novo para confirmar.
"""

import asyncio
import logging
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from nimbus_app.adapters.sistemas import ADAPTADORES, Conexao, Presentes, Registrar
from nimbus_app.domain.operacoes import EXECUTAVEIS, Acao, Estado, Operacao, Pedido
from nimbus_app.domain.pessoa import normalizar
from nimbus_app.domain.politica import SISTEMAS, Acesso, Politica, Sistema
from nimbus_app.persistence.banco import Banco

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Prazos:
    """Em segundos. O enunciado manda insistir, então o limite é de tempo, não de tentativas."""

    operacao: float = 300
    espera_minima: float = 0.2
    espera_maxima: float = 5
    # Depois de uma escrita sem resposta clara, quanto tempo só observar antes de escrever de novo na nuvem.
    silencio: float = 3


class Motor:
    def __init__(self, politica: Politica, banco: Banco, conexao: Conexao, prazos: Prazos = Prazos()) -> None:
        self.politica, self.banco, self.conexao, self.prazos = politica, banco, conexao, prazos

    # Plano

    def planejar(self, pedido: Pedido) -> None:
        """Grava o pedido e, na admissão, as operações. O desligamento depende do que cada sistema mostrar."""
        operacoes = []
        if pedido.tipo == "admissao":
            for acesso in self.politica.acessos(pedido.time or "", pedido.nivel or ""):
                sensivel = self.politica.sensivel(acesso)
                estado = Estado.AWAITING_APPROVAL if sensivel else Estado.PLANNED
                operacoes.append(Operacao(pedido.id, "criar", pedido.email, acesso, sensivel, estado))
        self.banco.gravar_pedido(pedido)
        self.banco.planejar(operacoes)
        self.banco.registrar(pedido.id, "plano", {"tipo": pedido.tipo, "operacoes": [{"id": o.id, "sensivel": o.sensivel} for o in operacoes]})

    async def conta_de_outra_pessoa(self, pedido_id: str, email: str, nome: str) -> bool:
        """Outra pessoa foi admitida por aqui com este e-mail e ainda há algum acesso nele, ou não dá para saber."""
        if all(normalizar(n) == normalizar(nome) for n in self.banco.nomes_com_email(email)):
            return False
        reg = self._registrador(pedido_id)
        leituras = await asyncio.gather(*(ADAPTADORES[s].presentes(self.conexao, reg, email, self.politica.universo(s)) for s in SISTEMAS))
        return any(lido is None or lido for lido in leituras)

    def decidir(self, pedido_id: str, aprovado: bool, gestor: dict[str, str] | None = None) -> list[Operacao]:
        """Só True aprova: qualquer outro valor recusa."""
        operacoes = self.banco.decidir_sensiveis(pedido_id, aprovado is True)
        detalhe = {"aprovado": aprovado is True, "gestor": gestor, "operacoes": [o.id for o in operacoes]}
        self.banco.registrar(pedido_id, "decisao_do_gestor", detalhe)
        return operacoes

    # Execução de um ramo

    async def executar_ramo(self, pedido: Pedido, sistema: Sistema) -> dict[str, Any]:
        """Leva um sistema até o fim. Nunca lança: no grafo, uma exceção cancelaria os outros três no meio da chamada."""
        try:
            if pedido.tipo == "desligamento":
                await self._revogar_tudo(pedido, sistema)
            else:
                await self._executar_pendentes(pedido.id, sistema)
        except Exception as e:
            log.exception("ramo %s do pedido %s", sistema, pedido.id)
            self.banco.registrar(pedido.id, "erro_interno", {"sistema": sistema, "erro": type(e).__name__})
        return {"sistema": sistema, "estados": {o.acesso.recurso: str(o.estado) for o in self.banco.operacoes(pedido.id, sistema)}}

    async def executar(self, pedido: Pedido) -> None:
        """Os quatro sistemas ao mesmo tempo, fora do grafo: usado para conceder os sensíveis aprovados."""
        await asyncio.gather(*(self.executar_ramo(pedido, s) for s in SISTEMAS))

    async def _executar_pendentes(self, pedido_id: str, sistema: Sistema) -> None:
        # Uma por vez no mesmo sistema: entre ler e escrever não há outra escrita nossa.
        for op in self.banco.operacoes(pedido_id, sistema):
            if op.estado in EXECUTAVEIS:
                await self._ate_confirmar(op)

    async def _revogar_tudo(self, pedido: Pedido, sistema: Sistema) -> None:
        presentes = await self._ler_insistindo(pedido.id, sistema, pedido.email, self.politica.universo(sistema))
        if presentes is None:
            # Sem saber o que a pessoa tem, planeja revogar tudo o que a política conhece: falha à vista, não sobra escondida.
            presentes = dict.fromkeys(self.politica.universo(sistema), [])
        self.banco.planejar(Operacao(pedido.id, "revogar", pedido.email, Acesso(sistema, r)) for r in presentes)
        await self._executar_pendentes(pedido.id, sistema)

    async def _ler_insistindo(self, pedido_id: str, sistema: Sistema, email: str, recursos: list[str]) -> Presentes | None:
        fim, espera = self._agora() + self.prazos.operacao, self.prazos.espera_minima
        while True:
            presentes = await ADAPTADORES[sistema].presentes(self.conexao, self._registrador(pedido_id), email, recursos)
            if presentes is not None or self._agora() >= fim:
                return presentes
            await asyncio.sleep(espera)
            espera = min(espera * 2, self.prazos.espera_maxima)

    async def _ate_confirmar(self, op: Operacao) -> Operacao:
        adaptador, reg = ADAPTADORES[op.sistema], self._registrador(op.pedido_id)
        fim, espera = self._agora() + self.prazos.operacao, self.prazos.espera_minima
        pode_duplicar = adaptador.duplica and op.acao == "criar"
        # Uma operação encontrada em curso veio de uma execução interrompida: o último resultado é desconhecido.
        so_observar_ate = self._agora() + self.prazos.silencio if pode_duplicar and op.estado in (Estado.IN_PROGRESS, Estado.RECONCILING) else 0.0

        while True:
            presentes = await adaptador.presentes(self.conexao, reg, op.email, [op.acesso.recurso])
            ids = None if presentes is None else presentes.get(op.acesso.recurso, [])
            if ids is not None and bool(ids) == (op.acao == "criar"):
                return self._encerrar(op, Estado.SUCCEEDED, {"confirmado_por": "leitura", "ids": ids, "ja_estava": op.tentativas == 0})
            if self._agora() >= fim:
                return self._encerrar(op, Estado.FAILED, {"motivo": "prazo esgotado", "leitura": "sem resposta" if ids is None else "sem o resultado esperado"})
            if ids is None or self._agora() < so_observar_ate:
                await asyncio.sleep(espera)
                espera = min(espera * 2, self.prazos.espera_maxima)
                continue

            op = self.banco.transitar(op, Estado.IN_PROGRESS, tentou=True)
            r = await (adaptador.criar(self.conexao, reg, op) if op.acao == "criar" else adaptador.revogar(self.conexao, reg, op, ids))
            if r.recusada:
                return self._encerrar(op, Estado.FAILED, {"motivo": "recusada pelo sistema", "status": r.status})
            if r.status is not None and r.status < 300:
                # Na revogação com mais de uma atribuição, a próxima leitura já mostra a seguinte: não há o que esperar.
                op = self.banco.transitar(op, Estado.RECONCILING)
                so_observar_ate = self._agora() + self.prazos.silencio if pode_duplicar else 0.0
                espera = self.prazos.espera_minima
            elif r.sem_efeito:
                op = self.banco.transitar(op, Estado.RETRY_PENDING)
                await asyncio.sleep(espera)
                espera = min(espera * 2, self.prazos.espera_maxima)
            else:
                op = self.banco.transitar(op, Estado.RECONCILING)
                so_observar_ate = self._agora() + (self.prazos.silencio if pode_duplicar else espera)

    def _encerrar(self, op: Operacao, estado: Estado, evidencia: dict[str, Any]) -> Operacao:
        op = self.banco.transitar(op, estado, evidencia=evidencia)
        self.banco.registrar(op.pedido_id, "operacao", {"id": op.id, "estado": str(estado), "tentativas": op.tentativas, **evidencia})
        return op

    # Reconciliação

    async def reconciliar(self, pedido: Pedido) -> dict[str, Any]:
        """Lê os quatro sistemas e compara com o esperado. É esta leitura, e não o registro local, que autoriza concluir."""
        leituras = await asyncio.gather(*(self._ler_insistindo(pedido.id, s, pedido.email, self.politica.universo(s)) for s in SISTEMAS))
        sem_leitura = [s for s, lido in zip(SISTEMAS, leituras, strict=True) if lido is None]
        achados = {Acesso(s, r): len(ids) for s, lido in zip(SISTEMAS, leituras, strict=True) for r, ids in (lido or {}).items()}
        operacoes = self.banco.operacoes(pedido.id)
        esperados = {o.acesso for o in operacoes if o.acao == "criar" and o.estado is not Estado.SKIPPED_DENIED}
        abertas = [o.id for o in operacoes if o.estado not in (Estado.SUCCEEDED, Estado.SKIPPED_DENIED)]
        resultado = {
            "faltando": _nomes(esperados - achados.keys()),
            "sobrando": _nomes(achados.keys() - esperados),
            "repetidos": _nomes(a for a, n in achados.items() if n > 1),
            "sem_leitura": sem_leitura,
            "operacoes_abertas": abertas,
        }
        resultado = {"conforme": not any(resultado.values()), **resultado}
        self.banco.registrar(pedido.id, "reconciliacao", resultado)
        return resultado

    def acessos(self, pedido_id: str) -> dict[str, list[dict[str, str]]]:
        """O que este pedido criou e revogou de fato. O que já estava lá antes não entra."""
        def lista(acao: Acao) -> list[dict[str, str]]:
            return [
                {"sistema": o.sistema, "recurso": o.acesso.recurso}
                for o in self.banco.operacoes(pedido_id)
                if o.acao == acao and o.estado is Estado.SUCCEEDED and not o.evidencia.get("ja_estava")
            ]

        return {"criados": lista("criar"), "revogados": lista("revogar")}

    # Apoio

    def _registrador(self, pedido_id: str) -> Registrar:
        return lambda detalhe: self.banco.registrar(pedido_id, "chamada", detalhe)

    @staticmethod
    def _agora() -> float:
        return asyncio.get_running_loop().time()


def _nomes(acessos: Iterable[Acesso]) -> list[str]:
    return sorted(f"{a.sistema}:{a.recurso}" for a in acessos)
