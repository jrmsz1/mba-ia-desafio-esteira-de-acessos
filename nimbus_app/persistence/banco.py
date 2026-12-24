"""SQLite do domínio: pedidos, pendências, operações e trilha. Autoridade sobre o que foi pedido, decidido e tentado."""

import json
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from nimbus_app.domain.operacoes import TRANSICOES, Estado, Operacao, Pedido
from nimbus_app.domain.politica import Acesso, Sistema

ESQUEMA = """
CREATE TABLE IF NOT EXISTS pedidos (
  id TEXT PRIMARY KEY, criado_em TEXT NOT NULL, texto TEXT NOT NULL, situacao TEXT NOT NULL,
  tipo TEXT, pessoa TEXT, email TEXT, time TEXT, cargo TEXT, nivel TEXT
);
CREATE INDEX IF NOT EXISTS pedidos_email ON pedidos (email);
CREATE TABLE IF NOT EXISTS pendencias (
  id TEXT PRIMARY KEY, pedido_id TEXT NOT NULL REFERENCES pedidos (id), tipo TEXT NOT NULL, dados TEXT NOT NULL,
  resposta TEXT, criada_em TEXT NOT NULL, respondida_em TEXT
);
CREATE INDEX IF NOT EXISTS pendencias_pedido ON pendencias (pedido_id);
CREATE TABLE IF NOT EXISTS operacoes (
  id TEXT PRIMARY KEY, pedido_id TEXT NOT NULL REFERENCES pedidos (id), acao TEXT NOT NULL, sistema TEXT NOT NULL,
  recurso TEXT NOT NULL, email TEXT NOT NULL, sensivel INTEGER NOT NULL, estado TEXT NOT NULL,
  tentativas INTEGER NOT NULL DEFAULT 0, evidencia TEXT NOT NULL DEFAULT '{}', atualizado_em TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS operacoes_pedido ON operacoes (pedido_id);
CREATE TABLE IF NOT EXISTS trilha (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, pedido_id TEXT NOT NULL, horario TEXT NOT NULL, etapa TEXT NOT NULL, detalhe TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS trilha_pedido ON trilha (pedido_id, seq);
"""


PROCESSANDO = "processando"
CAMPOS = ("tipo", "pessoa", "time", "cargo", "nivel")


class TransicaoInvalida(RuntimeError):
    """O código tentou levar uma operação a um estado que as regras não permitem."""


def agora() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


class Banco:
    def __init__(self, caminho: Path) -> None:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        self._conexao = sqlite3.connect(caminho, isolation_level=None)
        self._conexao.row_factory = sqlite3.Row
        self._conexao.executescript("PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;" + ESQUEMA)

    def fechar(self) -> None:
        self._conexao.close()

    @contextmanager
    def transacao(self) -> Iterator[sqlite3.Connection]:
        self._conexao.execute("BEGIN IMMEDIATE")
        try:
            yield self._conexao
            self._conexao.execute("COMMIT")
        except BaseException:
            self._conexao.execute("ROLLBACK")
            raise

    # Pedidos

    def abrir_pedido(self, pedido_id: str, texto: str) -> None:
        self._conexao.execute("INSERT INTO pedidos (id, criado_em, texto, situacao) VALUES (?, ?, ?, ?)", (pedido_id, agora(), texto, PROCESSANDO))

    def gravar_campos(self, pedido_id: str, campos: dict[str, str | None]) -> None:
        """O que já se sabe do pedido, com ids do diretório. Só entra o que foi conferido."""
        self._conexao.execute(
            "UPDATE pedidos SET tipo = :tipo, pessoa = :pessoa, time = :time, cargo = :cargo, nivel = :nivel WHERE id = :id",
            {c: campos.get(c) for c in CAMPOS} | {"id": pedido_id},
        )

    def gravar_pedido(self, p: Pedido) -> None:
        """Fixa o pedido completo. A partir daqui o e-mail conta para detectar homônimo."""
        self._conexao.execute(
            "INSERT INTO pedidos VALUES (:id, :em, '', :situacao, :tipo, :pessoa, :email, :time, :cargo, :nivel)"
            " ON CONFLICT (id) DO UPDATE SET tipo = :tipo, pessoa = :pessoa, email = :email, time = :time, cargo = :cargo, nivel = :nivel",
            vars(p) | {"em": agora(), "situacao": PROCESSANDO},
        )

    def pedido(self, pedido_id: str) -> dict[str, Any] | None:
        linha = self._conexao.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        return dict(linha) if linha else None

    def textos_do_rh(self, pedido_id: str) -> str:
        """Tudo o que o RH escreveu neste pedido: o texto inicial e as respostas."""
        inicial = self._conexao.execute("SELECT texto FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()["texto"]
        return "\n".join([inicial, *(r["texto"] for r in self.respostas(pedido_id).values() if "texto" in r)])

    def mudar_situacao(self, pedido_id: str, situacao: str) -> None:
        self._conexao.execute("UPDATE pedidos SET situacao = ? WHERE id = ?", (situacao, pedido_id))

    def pedidos_em(self, situacao: str) -> list[str]:
        return [r["id"] for r in self._conexao.execute("SELECT id FROM pedidos WHERE situacao = ? ORDER BY criado_em", (situacao,))]

    def nomes_com_email(self, email: str) -> set[str]:
        return {r["pessoa"] for r in self._conexao.execute("SELECT pessoa FROM pedidos WHERE email = ?", (email,))}

    # Pendências

    def abrir_pendencia(self, pedido_id: str, pendencia_id: str, dados: dict[str, Any]) -> None:
        """Repetir com o mesmo id não reabre uma pendência já respondida."""
        self._conexao.execute(
            "INSERT OR IGNORE INTO pendencias (id, pedido_id, tipo, dados, criada_em) VALUES (?, ?, ?, ?, ?)",
            (pendencia_id, pedido_id, dados["tipo"], json.dumps(dados, ensure_ascii=False), agora()),
        )

    def pendencia_aberta(self, pedido_id: str) -> dict[str, Any] | None:
        linha = self._conexao.execute("SELECT id, dados FROM pendencias WHERE pedido_id = ? AND resposta IS NULL", (pedido_id,)).fetchone()
        return {"id": linha["id"], **json.loads(linha["dados"])} if linha else None

    def consumir_pendencia(self, pedido_id: str, pendencia_id: str, resposta: dict[str, Any]) -> bool:
        """Verdadeiro uma única vez por pendência. A condição e a gravação são um comando só: duas respostas não passam."""
        cursor = self._conexao.execute(
            "UPDATE pendencias SET resposta = ?, respondida_em = ? WHERE id = ? AND pedido_id = ? AND resposta IS NULL",
            (json.dumps(resposta, ensure_ascii=False), agora(), pendencia_id, pedido_id),
        )
        return cursor.rowcount == 1

    def respostas(self, pedido_id: str) -> dict[str, dict[str, Any]]:
        linhas = self._conexao.execute("SELECT id, resposta FROM pendencias WHERE pedido_id = ? AND resposta IS NOT NULL", (pedido_id,))
        return {r["id"]: json.loads(r["resposta"]) for r in linhas}

    def ultima_respondida(self, pedido_id: str) -> dict[str, Any] | None:
        linha = self._conexao.execute("SELECT id, dados FROM pendencias WHERE pedido_id = ? AND resposta IS NOT NULL ORDER BY rowid DESC", (pedido_id,)).fetchone()
        return {"id": linha["id"], **json.loads(linha["dados"])} if linha else None

    # Operações

    def planejar(self, operacoes: Iterable[Operacao]) -> None:
        """Grava só o que ainda não existe: planejar de novo não reabre operação concluída nem recusada."""
        with self.transacao() as c:
            c.executemany(
                "INSERT OR IGNORE INTO operacoes (id, pedido_id, acao, sistema, recurso, email, sensivel, estado, atualizado_em)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [(o.id, o.pedido_id, o.acao, o.sistema, o.acesso.recurso, o.email, o.sensivel, o.estado, agora()) for o in operacoes],
            )

    def operacoes(self, pedido_id: str, sistema: Sistema | None = None) -> list[Operacao]:
        linhas = self._conexao.execute("SELECT * FROM operacoes WHERE pedido_id = ? ORDER BY rowid", (pedido_id,))
        return [_operacao(r) for r in linhas if sistema in (None, r["sistema"])]

    def transitar(self, op: Operacao, novo: Estado, *, tentou: bool = False, evidencia: dict[str, Any] | None = None) -> Operacao:
        """Muda o estado a partir do que está no banco, não do que o chamador lembra."""
        with self.transacao() as c:
            atual = _operacao(c.execute("SELECT * FROM operacoes WHERE id = ?", (op.id,)).fetchone())
            if novo not in TRANSICOES[atual.estado]:
                raise TransicaoInvalida(f"{op.id}: {atual.estado} -> {novo}")
            c.execute(
                "UPDATE operacoes SET estado = ?, tentativas = tentativas + ?, evidencia = ?, atualizado_em = ? WHERE id = ?",
                (novo, tentou, json.dumps(evidencia if evidencia is not None else atual.evidencia, ensure_ascii=False), agora(), op.id),
            )
            return _operacao(c.execute("SELECT * FROM operacoes WHERE id = ?", (op.id,)).fetchone())

    def decidir_sensiveis(self, pedido_id: str, aprovado: bool) -> list[Operacao]:
        """Aplica a decisão do gestor a todas as operações em espera, de uma vez."""
        novo = Estado.PLANNED if aprovado is True else Estado.SKIPPED_DENIED
        with self.transacao() as c:
            linhas = c.execute(
                "UPDATE operacoes SET estado = ?, atualizado_em = ? WHERE pedido_id = ? AND estado = ? RETURNING *",
                (novo, agora(), pedido_id, Estado.AWAITING_APPROVAL),
            ).fetchall()
        return [_operacao(r) for r in linhas]

    # Trilha

    def registrar(self, pedido_id: str, etapa: str, detalhe: dict[str, Any]) -> None:
        self._conexao.execute(
            "INSERT INTO trilha (pedido_id, horario, etapa, detalhe) VALUES (?, ?, ?, ?)",
            (pedido_id, agora(), etapa, json.dumps(detalhe, ensure_ascii=False)),
        )

    def trilha(self, pedido_id: str) -> list[dict[str, Any]]:
        linhas = self._conexao.execute("SELECT * FROM trilha WHERE pedido_id = ? ORDER BY seq", (pedido_id,))
        return [{"horario": r["horario"], "etapa": r["etapa"], "detalhe": json.loads(r["detalhe"])} for r in linhas]


def _operacao(r: sqlite3.Row) -> Operacao:
    return Operacao(
        pedido_id=r["pedido_id"], acao=r["acao"], email=r["email"], acesso=Acesso(r["sistema"], r["recurso"]),
        sensivel=bool(r["sensivel"]), estado=Estado(r["estado"]), tentativas=r["tentativas"], evidencia=json.loads(r["evidencia"]),
    )
