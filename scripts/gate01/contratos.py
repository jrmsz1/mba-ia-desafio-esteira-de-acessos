"""GATE01: contratos ambíguos dos simuladores, que decidem a estratégia de idempotência.

Escreve com um e-mail descartável e devolve os sistemas ao estado inicial no fim. As rotas /admin aparecem só aqui, no diagnóstico.
"""

import asyncio
import sys
import time

import httpx

EMAIL = "gate.descartavel@nimbus.dev"
falhas = 0


def conferir(nome: str, ok: bool, detalhe: object = "") -> None:
    global falhas
    falhas += not ok
    print(f"{'ok   ' if ok else 'FALHA'} {nome}" + (f": {detalhe}" if detalhe != "" else ""))


async def main() -> None:
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8100", timeout=30) as http:
        async def falha(sistema: str, modo: str, **mais: int) -> None:
            (await http.post("/admin/falhas", json={sistema: {"modo": modo, **mais}})).raise_for_status()

        async def papeis() -> list[dict]:
            return (await http.get("/nuvem/papeis", params={"email": EMAIL})).json()["atribuicoes"]

        async def efeitos() -> list[tuple[int, str]]:
            return [(c["status"], c["efeito"]) for c in (await http.get("/admin/registro")).json() if c["operacao"] not in ("listar_atribuicoes", "listar_membros", "listar_contas")]

        await http.post("/admin/reset")
        corpo = {"email": EMAIL, "papel": "risco-leitura"}

        print("== nuvem")
        try:
            await http.post("/nuvem/papeis", json=corpo, timeout=0.2)
            conferir("timeout do cliente ocorreu", False)
        except httpx.ReadTimeout:
            conferir("timeout do cliente (0,2 s) antes da resposta (0,8 s)", True)
        conferir("o efeito já existe logo após o timeout: repetir duplicaria", len(await papeis()) == 1)
        conferir("a chamada ainda não está no registro: ele só fecha no fim", await efeitos() == [])
        await asyncio.sleep(1)
        conferir("o servidor terminou mesmo com o cliente desconectado", await efeitos() == [(201, "criado")])

        await falha("nuvem", "lento", ms=2000)
        try:
            await http.post("/nuvem/papeis", json={**corpo, "papel": "leitura-basica"}, timeout=0.3)
        except httpx.ReadTimeout:
            pass
        conferir("modo lento também grava no começo", len(await papeis()) == 2)

        await falha("nuvem", "grava_e_falha", vezes=1)
        r = await http.post("/nuvem/papeis", json={**corpo, "papel": "deploy-homolog"})
        conferir("504 com efeito aplicado", r.status_code == 504 and len(await papeis()) == 3)
        await falha("nuvem", "indisponivel", vezes=1)
        r = await http.post("/nuvem/papeis", json={**corpo, "papel": "deploy-producao"})
        conferir("503 sem efeito", r.status_code == 503 and len(await papeis()) == 3)

        await falha("nuvem", "grava_e_falha", vezes=1)
        alvo = (await papeis())[0]["id"]
        r1 = await http.delete(f"/nuvem/papeis/{alvo}")
        r2 = await http.delete(f"/nuvem/papeis/{alvo}")
        conferir("DELETE com 504 removeu; repetir dá 404", (r1.status_code, r2.status_code, len(await papeis())) == (504, 404, 2))

        print("== chat")
        chave = {"Idempotency-Key": "gate01:chat:geral"}
        url = "/chat/canais/geral/membros"
        await falha("chat", "grava_e_falha", vezes=1)
        r1 = await http.post(url, json={"email": EMAIL}, headers=chave)
        r2 = await http.post(url, json={"email": EMAIL}, headers=chave)
        conferir("504 e repetição com a mesma chave não duplica", (r1.status_code, r2.status_code) == (504, 200))
        r = await http.post("/chat/canais/avisos/membros", json={"email": EMAIL}, headers=chave)
        conferir("a chave vale por canal", r.status_code == 201)
        await http.delete(f"{url}/{EMAIL}")
        r = await http.post(url, json={"email": EMAIL}, headers=chave)
        conferir("remover apaga a chave: ela não protege depois de um desligamento", r.status_code == 201)

        print("== e-mail e GitHub")
        await falha("email", "grava_e_falha", vezes=1)
        r1 = await http.post("/email/contas", json={"email": EMAIL})
        r2 = await http.post("/email/contas", json={"email": EMAIL})
        conferir("e-mail: 504 e depois 409 é sucesso da própria operação", (r1.status_code, r2.status_code) == (504, 409))
        conferir("e-mail: a consulta não traz nome, só o endereço", set((await http.get("/email/contas")).json()) == {"contas"})
        g = f"/github/times/risco/membros/{EMAIL}"
        r1, r2, r3, r4 = [await http.request(m, g) for m in ("PUT", "PUT", "DELETE", "DELETE")]
        conferir("GitHub: PUT e DELETE repetidos são inócuos", [r.status_code for r in (r1, r2, r3, r4)] == [200, 200, 204, 204] and r2.json()["ja_era_membro"])

        print("== custo de localhost no Windows")
        for host in ("localhost", "127.0.0.1"):
            t = time.perf_counter()
            async with httpx.AsyncClient() as novo:
                await novo.get(f"http://{host}:8100/email/contas")
            print(f"      {host}: {(time.perf_counter() - t) * 1000:.0f} ms numa conexão nova")
        duplicados = [c for c in (await http.get("/admin/registro")).json() if c["efeito"] == "duplicado"]
        conferir("nenhuma chamada desta prova duplicou", not duplicados)
        await http.post("/admin/reset")


asyncio.run(main())
print("CONTRATOS", "REPROVADOS" if falhas else "OK")
sys.exit(bool(falhas))
