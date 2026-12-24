"""GATE01: provas A a E do ADK. Sem rede e sem cota.

Uso: uv run python scripts/gate01/prova_adk.py
Cada passo de um pedido roda num processo Python novo, que termina com os._exit: só o SQLite atravessa.
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
from itertools import combinations
from pathlib import Path
from typing import Any

os.environ.setdefault("GATE01_PASTA", "var/gate01")

import grafo  # noqa: E402
from google.adk import Context, Event, Runner, Workflow  # noqa: E402
from google.adk.apps import App  # noqa: E402
from google.adk.events import RequestInput  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.adk.version import __version__  # noqa: E402
from google.adk.workflow import START, JoinNode, node  # noqa: E402
from google.genai import types  # noqa: E402

falhas = 0


def conferir(nome: str, ok: bool, detalhe: Any = "") -> None:
    global falhas
    falhas += not ok
    print(f"{'ok   ' if ok else 'FALHA'} {nome}" + (f": {detalhe}" if detalhe != "" else ""))


def linhas(tipo: str) -> list[dict[str, Any]]:
    arquivo = grafo.PASTA / "efeitos.jsonl"
    if not arquivo.exists():
        return []
    return [d for d in map(json.loads, arquivo.read_text(encoding="utf-8").splitlines()) if d["tipo"] == tipo]


def limpar_linhas() -> None:
    (grafo.PASTA / "efeitos.jsonl").unlink(missing_ok=True)


def passo(sessao: str, modo: str, *args: Any) -> dict[str, Any]:
    textos = [a if isinstance(a, str) else json.dumps(a) for a in args]
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("grafo.py")), sessao, modo, *textos], capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(r.stderr[-1500:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def efeitos() -> list[str]:
    return sorted(e["sistema"] for e in linhas("efeito"))


QUATRO = sorted(grafo.SISTEMAS)


def grafo_e_retomada() -> None:
    print("\n== A, B e C. Grafo, RequestInput e reinício")
    limpar_linhas()
    p1 = passo("s1", "abrir", "Admissão da Pessoa Teste, sem time")
    conferir("falta de dado pausa sem nenhum efeito", [p["id"] for p in p1["pendencias"]] == ["dado_1"] and efeitos() == [])
    p2 = passo("s1", "responder", "dado_1", {"texto": "É do time Jurídico"})
    conferir("resposta inválida gera pendência nova, com outro id", [p["id"] for p in p2["pendencias"]] == ["dado_2"] and efeitos() == [])
    p3 = passo("s1", "responder", "dado_2", {"texto": "Plataforma"})
    conferir("os quatro ramos terminam antes da pendência de aprovação", efeitos() == QUATRO and [p["id"] for p in p3["pendencias"]] == ["aprovacao"])
    conferir("payload da pendência persiste", p3["pendencias"][0]["payload"]["gestor"] == "Sofia Arantes")
    intervalos = [(e["sistema"], e["inicio"], e["fim"]) for e in linhas("efeito")]
    pares = [min(a[2], b[2]) - max(a[1], b[1]) for a, b in combinations(intervalos, 2)]
    conferir("os seis pares de ramos se sobrepõem no tempo", len(pares) == 6 and min(pares) > 0.3, f"menor sobreposição {min(pares):.3f}s de 0,4s")
    junto = [n for n in linhas("no") if n["nome"] == "conferir"]
    conferir("o join entrega os quatro resultados por nome, uma vez", len(junto) == 1 and junto[0]["chaves"] == QUATRO)
    p4 = passo("s1", "responder", "aprovacao", {"aprovado": True})
    conferir("aprovação noutro processo conclui", p4["saida"] == {"fim": True, "por": "concedido"} and not p4["pendencias"])
    pids = {p["pid"] for p in (p1, p2, p3, p4)}
    conferir("quatro processos diferentes", len(pids) == 4, sorted(pids))
    conferir("nenhum efeito anterior se repetiu", efeitos() == sorted([*QUATRO, "sensivel"]))
    conferir("uma chamada ao modelo por texto humano, sem repetir na retomada", len(linhas("modelo")) == 3)
    conferir("nós anteriores não rodam de novo", [n["nome"] for n in linhas("no")].count("planejar") == 1)

    antes = efeitos()
    r = passo("s1", "responder", "aprovacao", {"aprovado": False})
    conferir("ADK aceita resposta repetida sem erro (o 409 é do domínio)", r["erro"] is None and efeitos() == antes, f"eventos {p4['eventos']} -> {r['eventos']}")
    r = passo("s1", "responder", "nao_existe", {"aprovado": True})
    conferir("ADK recusa id desconhecido", (r["erro"] or "").startswith("ValueError"))

    limpar_linhas()
    passo("s2", "abrir", "Admissão da Pessoa Teste no time de Plataforma")
    r = passo("s2", "responder", "aprovacao", {"aprovado": False})
    conferir("recusa conclui sem o sensível", r["saida"] == {"fim": True, "por": "{'aprovado': False}"} and efeitos() == QUATRO)
    r = passo("s2", "responder", "aprovacao", {"aprovado": True})
    print("      aprovar depois de recusar: efeitos", efeitos(), "erro", r["erro"])
    conferir("aprovação depois da recusa não concede", "sensivel" not in efeitos())

    limpar_linhas()
    passo("s3", "abrir", "Admissão da Pessoa Teste, sem time")
    passo("s3", "responder", "dado_1", {"texto": "É do time Jurídico"})
    r = passo("s3", "responder", "dado_1", {"texto": "É do time de Risco"})
    print("      resposta tardia à pendência antiga: pendências", [p["id"] for p in r["pendencias"]], "efeitos", efeitos(), "erro", r["erro"])
    conferir("resposta tardia a pendência já respondida não provisiona", efeitos() == [])

    limpar_linhas()
    r = passo("s4", "abrir", "Admissão da Pessoa Teste no time de Risco")
    conferir("rota simples conclui direto", r["saida"] is not None and not r["pendencias"] and efeitos() == QUATRO)
    limpar_linhas()
    r = passo("s5", "abrir", "Desligamento da Pessoa Teste")
    conferir("rota de desligamento não passa pelos ramos", efeitos() == ["revogacao"] and not r["pendencias"])


async def rodar(wf: Workflow, mensagem: types.Content, servico: InMemorySessionService) -> tuple[list[Event], str | None]:
    runner = Runner(app=App(name=wf.name, root_agent=wf), session_service=servico)
    if not await servico.get_session(app_name=wf.name, user_id="u", session_id="s"):
        await servico.create_session(app_name=wf.name, user_id="u", session_id="s")
    eventos: list[Event] = []
    try:
        async for e in runner.run_async(user_id="u", session_id="s", new_message=mensagem):
            eventos.append(e)
        return eventos, None
    except Exception as e:  # noqa: BLE001
        return eventos, f"{type(e).__name__}: {e}"


async def ramos_especiais() -> None:
    print("\n== A e B. Ramo que falha e ramo que pausa")
    terminou: list[str] = []

    async def lento() -> str:
        await asyncio.sleep(0.5)
        terminou.append("lento")
        return "ok"

    async def quebra() -> str:
        await asyncio.sleep(0.05)
        raise RuntimeError("sistema fora do ar")

    def depois(node_input: Any) -> str:
        terminou.append("depois")
        return "fim"

    texto = types.Content(role="user", parts=[types.Part(text="x")])
    wf = Workflow(name="falha", edges=[(START, (node(lento), node(quebra)), JoinNode(name="j"), depois)])
    _, erro = await rodar(wf, texto, InMemorySessionService())
    await asyncio.sleep(0.6)
    print("      exceção num ramo:", erro, "| irmão terminou:", "lento" in terminou)
    conferir("exceção num ramo derruba o pedido antes do join (adaptador devolve resultado, não lança)", erro is not None and "depois" not in terminou)

    terminou.clear()

    async def pausa() -> Any:
        yield RequestInput(interrupt_id="meio", message="?")

    servico = InMemorySessionService()
    wf = Workflow(name="pausa", edges=[(START, (node(lento), node(pausa)), JoinNode(name="j"), depois)])
    await rodar(wf, texto, servico)
    conferir("pausa num ramo deixa o irmão terminar e segura o join", terminou == ["lento"])
    resposta = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(id="meio", name="adk_request_input", response={"v": 1}))])
    await rodar(wf, resposta, servico)
    conferir("a retomada não repete o irmão", terminou == ["lento", "depois"])


def schema() -> None:
    print("\n== D. Output schema (modelo falso, validação do ADK)")
    limpar_linhas()
    r = passo("d1", "abrir", "Admissão da Pessoa Teste, sem time")
    conferir("campo opcional ausente é aceito e não é inventado", "time" not in (r["pedido"] or {}) and r["erro"] is None)
    r = passo("d2", "abrir", "INVALIDO")
    print("      enum inválido:", r["erro"], "| pendências", len(r["pendencias"]), "| pedido", r["pedido"])
    conferir("valor fora do enum não passa para o próximo nó", r["erro"] is not None and r["pedido"] is None)
    r = passo("d3", "abrir", "VAZIO")
    print("      resposta vazia: erro", r["erro"], "| pendências", len(r["pendencias"]), "| saída", r["saida"])
    conferir("resposta vazia nunca vira pedido nem efeito", r["pedido"] is None and efeitos() == [])


def hooks() -> None:
    print("\n== E. Hooks de plugin")
    limpar_linhas()
    passo("e1", "abrir", "Admissão da Pessoa Teste no time de Plataforma")
    passo("e1", "responder", "aprovacao", {"aprovado": True})
    h = linhas("hook")
    print("      hooks vistos:", sorted({x["hook"] for x in h}))
    for x in h:
        if x["hook"] == "on_event":
            print("       ", x["no"], "| autor", x["autor"], "| output", x["saida"], "| texto", bool(x["texto"]), "| chamadas", x["chamadas"], "| rota", x["rota"])
    eventos = [x for x in h if x["hook"] == "on_event"]
    conferir("entrada do pedido e resposta humana em on_user_message", len([x for x in h if x["hook"] == "on_user_message"]) == 2)
    conferir("pausa visível em on_event como adk_request_input", any("adk_request_input" in x["chamadas"] for x in eventos))
    conferir("nós de código visíveis em on_event com saída", {f"esteira_minima@1/{s}@1" for s in QUATRO} <= {x["no"] for x in eventos if x["saida"]}, "")
    agente = [x for x in eventos if x["autor"] == "interpretar"]
    print("      evento do agente:", agente)
    conferir("texto do modelo visível em after_model", any(x["hook"] == "after_model" and x["texto"] for x in h))


if __name__ == "__main__":
    print(f"google-adk {__version__}, Python {sys.version.split()[0]}")
    shutil.rmtree(grafo.PASTA, ignore_errors=True)
    t = time.time()
    grafo_e_retomada()
    asyncio.run(ramos_especiais())
    schema()
    hooks()
    print(f"\nADK {'REPROVADO: ' + str(falhas) if falhas else 'OK'} ({time.time() - t:.0f}s)")
    sys.exit(bool(falhas))
