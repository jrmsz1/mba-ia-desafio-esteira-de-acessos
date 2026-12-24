"""Os passos 1 a 11 do Fluxo do avaliador, com os comandos do README e o Gemini real (cerca de 10 chamadas).

uv run python scripts/fluxo_avaliador.py     as portas 8000, 8100 e 8765 precisam estar livres
"""

import os
import signal
import socket
import subprocess
import sys
import time
from itertools import combinations
from pathlib import Path
from typing import Any

import httpx

RAIZ = Path(__file__).resolve().parent.parent
LOG = RAIZ / "var" / "diretorio-consultas.log"
API, SIS = httpx.Client(base_url="http://localhost:8000", timeout=400), httpx.Client(base_url="http://localhost:8100", timeout=30)
falhas = 0


def conferir(nome: str, ok: Any, detalhe: Any = "") -> None:
    global falhas
    falhas += not ok
    print(f"  {'ok   ' if ok else 'FALHA'} {nome}" + (f": {detalhe}" if detalhe != "" and not ok else ""), flush=True)


def subir(comando: str, porta: int) -> subprocess.Popen:
    if socket.socket().connect_ex(("127.0.0.1", porta)) == 0:
        sys.exit(f"A porta {porta} está ocupada.")
    grupo = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen([comando], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **grupo)
    for _ in range(300):
        if socket.socket().connect_ex(("127.0.0.1", porta)) == 0:
            return p
        time.sleep(0.1)
    sys.exit(f"{comando} não subiu na porta {porta}.")


def parar(p: subprocess.Popen) -> None:
    """Como o Ctrl+C: pede para encerrar e só mata se não obedecer."""
    p.send_signal(signal.CTRL_BREAK_EVENT) if os.name == "nt" else os.killpg(p.pid, signal.SIGINT)
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()


def verificar(email: str, *args: str) -> int:
    return subprocess.run(["nimbus-verificar", "--pessoa", email, *args], capture_output=True, cwd=RAIZ, env={**os.environ, "PYTHONUTF8": "1"}).returncode


def perfil(time_: str, cargo: str, nivel: str) -> tuple[str, ...]:
    return ("--time", time_, "--cargo", cargo, "--nivel", nivel)


def estado(email: str) -> dict[str, Any]:
    return SIS.get("/admin/estado", params={"email": email}).json()


def abrir(texto: str) -> dict[str, Any]:
    r = API.post("/pedidos", json={"texto": texto})
    conferir("201 com os cinco campos", r.status_code == 201 and set(r.json()) == {"pedido_id", "situacao", "pendencia", "pedido", "acessos"}, r.text)
    return r.json()


def responder(p: dict[str, Any], **resposta: Any) -> httpx.Response:
    return API.post(f"/pedidos/{p['pedido_id']}/respostas", json={"pendencia_id": p["pendencia"]["id"], "resposta": resposta})


def sem_duplicado() -> bool:
    return all(c["efeito"] != "duplicado" for c in SIS.get("/admin/registro").json())


def fluxo(processos: dict[str, subprocess.Popen]) -> list[str]:
    ids = []

    def novo(texto: str) -> dict[str, Any]:
        p = abrir(texto)
        ids.append(p["pedido_id"])
        return p

    consultas = len(LOG.read_text(encoding="utf-8").splitlines()) if LOG.exists() else 0
    print("Passo 1")
    SIS.post("/admin/reset")
    conferir("acessos iniciais do Marcos", estado("marcos.vieira@nimbus.dev")["email"])
    print("Passo 2")
    p = novo("Admissão da Carla Mendes, engenheira de software plena no time de Risco, início em 10/03.")
    conferir("conclui sem pendência", p["situacao"] == "concluido" and p["pendencia"] is None, p)
    conferir("verificador da Carla", verificar("carla.mendes@nimbus.dev", *perfil("risco", "engenheiro-de-software", "pleno")) == 0)
    chamadas = [c for c in SIS.get("/admin/registro").json() if c["efeito"] == "criado"]
    conferir("sistemas diferentes sobrepostos", any(a["sistema"] != b["sistema"] and a["inicio"] < b["fim"] and b["inicio"] < a["fim"] for a, b in combinations(chamadas, 2)))
    print("Passo 3")
    p = novo("Admissão do Rodrigo Salles como analista de produto pleno, começa semana que vem.")
    conferir("pergunta o time", p["situacao"] == "aguardando_resposta" and p["pendencia"]["tipo"] == "dado_faltante", p)
    nada = {"email": False, "times_github": [], "canais": [], "papeis_nuvem": []}
    conferir("nenhum acesso", estado("rodrigo.salles@nimbus.dev") == nada)
    print("Passo 4")
    r = responder(p, texto="É do time Jurídico")
    conferir("time inexistente continua esperando", r.status_code == 200 and r.json()["situacao"] == "aguardando_resposta" and estado("rodrigo.salles@nimbus.dev") == nada, r.text)
    r = responder(r.json(), texto="É do time de Dados")
    conferir("conclui com Dados", r.json()["situacao"] == "concluido", r.text)
    conferir("verificador do Rodrigo", verificar("rodrigo.salles@nimbus.dev", *perfil("dados", "analista-de-produto", "pleno")) == 0)
    print("Passo 5")
    p = novo("Admissão da Beatriz Nunes, engenheira de software sênior no time de Plataforma, entra dia 01/04.")
    conferir("espera a aprovação de Sofia Arantes", p["situacao"] == "aguardando_resposta" and p["pendencia"]["tipo"] == "aprovacao" and "Sofia Arantes" in str(p["pendencia"]), p)
    senior = perfil("plataforma", "engenheiro-de-software", "senior")
    conferir("comuns criados e sensíveis ausentes", verificar("beatriz.nunes@nimbus.dev", *senior, "--sem-sensiveis") == 0)
    print("Passo 6")
    r = responder(p, aprovado=False)
    conferir("recusa conclui", r.json()["situacao"] == "concluido" and verificar("beatriz.nunes@nimbus.dev", *senior, "--sem-sensiveis") == 0, r.text)
    print("Passo 7")
    p = tiago = novo("Admissão do Tiago Prado, engenheiro de software sênior no time de Plataforma.")
    parar(processos["api"])
    processos["api"] = subir("esteira-api", 8000)
    conferir("a pendência sobrevive ao reinício", API.get(f"/pedidos/{p['pedido_id']}").json() == p and p["pendencia"]["tipo"] == "aprovacao")
    r = responder(p, aprovado=True)
    conferir("aprovação conclui", r.json()["situacao"] == "concluido" and verificar("tiago.prado@nimbus.dev", *senior) == 0, r.text)
    antes = SIS.get("/admin/registro").json()
    conferir("mesma resposta recebe 409 e nada muda", responder(p, aprovado=True).status_code == 409 and SIS.get("/admin/registro").json() == antes)
    print("Passo 8")
    SIS.post("/admin/falhas", json={"chat": {"modo": "indisponivel", "vezes": 3}, "nuvem": {"modo": "grava_e_falha", "vezes": 1}})
    p = novo("Admissão da Renata Duarte, analista de produto júnior no time de Pagamentos.")
    e = estado("renata.duarte@nimbus.dev")
    conferir("conclui apesar das falhas", p["situacao"] == "concluido" and verificar("renata.duarte@nimbus.dev", *perfil("pagamentos", "analista-de-produto", "junior")) == 0, p)
    conferir("um registro por canal e uma atribuição por papel", {c["registros"] for c in e["canais"]} | {n["atribuicoes"] for n in e["papeis_nuvem"]} == {1})
    conferir("nenhum duplicado", sem_duplicado())
    print("Passo 9")
    SIS.post("/admin/falhas", json={"chat": {"modo": "nenhum"}, "nuvem": {"modo": "nenhum"}})
    antes = estado("priscila.alencar@nimbus.dev")
    p = novo("Desligamento do Marcos Vieira, último dia 30/04.")
    conferir("Marcos sem nenhum acesso", p["situacao"] == "concluido" and verificar("marcos.vieira@nimbus.dev", "--desligado") == 0, p)
    conferir("Priscila intacta", estado("priscila.alencar@nimbus.dev") == antes and antes["email"])
    print("Passo 10")
    SIS.post("/admin/falhas", json={"email": {"modo": "indisponivel", "vezes": 2}})
    p = novo("Desligamento da Priscila Alencar.")
    conferir("Priscila sem nenhum acesso", p["situacao"] == "concluido" and verificar("priscila.alencar@nimbus.dev", "--desligado") == 0, p)
    print("Passo 11")
    trilha = API.get(f"/pedidos/{tiago['pedido_id']}/trilha").json()
    etapas = {e["etapa"] for e in trilha}
    chamadas = [e["detalhe"] for e in trilha if e["etapa"] == "chamada" and "operacao" in e["detalhe"]]
    conferir("trilha com pedido, decisão e chamadas", {"pedido_estruturado", "decisao_do_gestor", "chamada"} <= etapas and len(chamadas) == 10 and all("status" in c for c in chamadas), etapas)
    conferir("diretório consultado pelo MCP", len(LOG.read_text(encoding="utf-8").splitlines()) > consultas)
    conferir("nenhum duplicado em todo o fluxo", sem_duplicado())
    return ids


processos: dict[str, subprocess.Popen] = {}
try:
    for nome, comando, porta in (("sistemas", "nimbus-sistemas", 8100), ("diretorio", "nimbus-diretorio", 8765), ("api", "esteira-api", 8000)):
        processos[nome] = subir(comando, porta)
    ids = fluxo(processos)
    modelo = [e["detalhe"] for i in ids for e in API.get(f"/pedidos/{i}/trilha").json() if e["etapa"] == "modelo"]
    print(f"\nGemini: {len(modelo)} chamadas, {sum(m.get('tokens') or 0 for m in modelo)} tokens, erros {[m['codigo'] for m in modelo if 'erro' in m]}, maior espera {max(m['segundos'] for m in modelo)} s")
finally:
    for p in processos.values():
        parar(p)
print("FLUXO", "REPROVADO" if falhas else "APROVADO")
sys.exit(bool(falhas))
