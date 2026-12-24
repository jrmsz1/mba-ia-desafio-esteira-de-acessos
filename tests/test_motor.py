"""O motor contra os simuladores oficiais, com os 800 ms por escrita. Leva alguns minutos."""

import asyncio
import time
from collections.abc import Awaitable, Callable
from itertools import combinations
from pathlib import Path
from typing import Any

import httpx
import pytest
from google.adk import Context, Runner, Workflow
from google.adk.apps import App
from google.adk.sessions import InMemorySessionService
from google.adk.workflow import START, JoinNode
from google.genai import types

from nimbus_app.adapters.sistemas import Conexao
from nimbus_app.application.motor import Motor, Prazos
from nimbus_app.domain.operacoes import Estado, Pedido
from nimbus_app.domain.politica import SISTEMAS, Politica
from nimbus_app.persistence.banco import Banco
from nimbus_app.workflows.esteira import ramos

POLITICA = Politica.carregar(Path("dados/politica.json"))
MARCOS, PRISCILA = "marcos.vieira@nimbus.dev", "priscila.alencar@nimbus.dev"
ANA = "ana.souza@nimbus.dev"
CARGO = "engenheiro-de-software"


def admissao(time="risco", nivel="pleno", id="p1", pessoa="Ana Souza", email=ANA):
    return Pedido(id, "admissao", pessoa, email, time, CARGO, nivel)


def desligamento(pessoa="Marcos Vieira", email=MARCOS, id="d1"):
    return Pedido(id, "desligamento", pessoa, email)


def com_motor(tmp_path: Path, corpo: Callable[[Motor], Awaitable[Any]], *, prazos=Prazos(), leitura=60.0, url="http://127.0.0.1:8100"):
    async def rodar():
        banco, conexao = Banco(tmp_path / "esteira.db"), Conexao(url, leitura)
        try:
            return await corpo(Motor(POLITICA, banco, conexao, prazos))
        finally:
            await conexao.fechar()
            banco.fechar()

    return asyncio.run(rodar())


def so_execucao(motor: Motor) -> Workflow:
    """Os ramos do produto, sem o agente, o diretório e a aprovação."""

    def planejar(ctx: Context) -> str:
        motor.planejar(Pedido(**ctx.state["pedido"]))
        return "ok"

    async def reconciliar(ctx: Context) -> dict[str, Any]:
        return await motor.reconciliar(Pedido(**ctx.state["pedido"]))

    return Workflow(name="execucao", edges=[(START, planejar, ramos(motor, "ramo"), JoinNode(name="juntar"), reconciliar)])


async def pelo_grafo(motor: Motor, pedido: Pedido) -> dict[str, Any]:
    """Roda o pedido no ADK real e devolve a reconciliação."""
    servico = InMemorySessionService()
    runner = Runner(app=App(name="t", root_agent=so_execucao(motor)), session_service=servico)
    await servico.create_session(app_name="t", user_id="u", session_id=pedido.id, state={"pedido": vars(pedido)})
    saida = None
    async for e in runner.run_async(user_id="u", session_id=pedido.id, new_message=types.Content(role="user", parts=[types.Part(text="executar")])):
        saida = e.output if e.output is not None else saida
    return saida


def sem_duplicado(sim):
    assert [c for c in sim.registro() if c["efeito"] == "duplicado"] == []


def verificador(sim, p: Pedido, *mais: str) -> int:
    return sim.verificar(p.email, "--time", p.time, "--cargo", p.cargo, "--nivel", p.nivel, *mais)


# Garantias 1 e 4


@pytest.mark.parametrize("equipe", sorted(POLITICA.por_time))
@pytest.mark.parametrize("nivel", sorted(POLITICA.por_nivel))
def test_admissao_da_exatamente_a_politica(sim, tmp_path, equipe, nivel):
    p = admissao(equipe, nivel)

    async def corpo(m: Motor):
        await pelo_grafo(m, p)
        assert verificador(sim, p, "--sem-sensiveis") == 0
        if m.decidir(p.id, True):
            await m.executar(p)
        return await m.reconciliar(p)

    assert com_motor(tmp_path, corpo)["conforme"]
    assert verificador(sim, p) == 0
    sem_duplicado(sim)


def test_os_quatro_sistemas_se_sobrepoem_no_registro(sim, tmp_path):
    com_motor(tmp_path, lambda m: pelo_grafo(m, admissao()))
    janela = {s: [(c["inicio"], c["fim"]) for c in sim.escritas() if c["sistema"] == s] for s in SISTEMAS}
    for a, b in combinations(SISTEMAS, 2):
        assert any(x[0] < y[1] and y[0] < x[1] for x in janela[a] for y in janela[b]), (a, b)


# Garantia 2


def test_sensivel_espera_e_recusa_conclui_sem_ele(sim, tmp_path):
    p = admissao("plataforma", "senior")

    async def corpo(m: Motor):
        parcial = await pelo_grafo(m, p)
        assert parcial["faltando"] == ["github:infraestrutura", "nuvem:deploy-producao"]
        assert not parcial["conforme"]
        await m.executar(p)  # executar de novo sem decisão não concede
        assert verificador(sim, p, "--sem-sensiveis") == 0
        m.decidir(p.id, False)
        await m.executar(p)
        assert m.decidir(p.id, True) == []  # mudar de ideia depois não reabre
        await m.executar(p)
        return await m.reconciliar(p)

    assert com_motor(tmp_path, corpo)["conforme"]
    assert verificador(sim, p, "--sem-sensiveis") == 0


@pytest.mark.parametrize("valor", ["true", 1, None, "sim"])
def test_so_o_booleano_true_aprova(sim, tmp_path, valor):
    p = admissao("plataforma", "senior")

    async def corpo(m: Motor):
        m.planejar(p)
        return {o.estado for o in m.decidir(p.id, valor)}

    assert com_motor(tmp_path, corpo) == {Estado.SKIPPED_DENIED}


# Garantia 3


@pytest.mark.parametrize("sistema", SISTEMAS)
@pytest.mark.parametrize("falha", [{"modo": "indisponivel", "vezes": 3}, {"modo": "grava_e_falha", "vezes": 2}, {"modo": "lento", "vezes": 1, "ms": 1500}], ids=lambda f: f["modo"])
@pytest.mark.parametrize("tipo", ["criar", "revogar"])
def test_falha_em_um_sistema_nao_falta_nem_duplica(sim, tmp_path, sistema, falha, tipo):
    p = admissao("plataforma", "pleno") if tipo == "criar" else desligamento()
    antes = sim.estado(PRISCILA)
    sim.falhas(**{sistema: falha})

    async def corpo(m: Motor):
        await pelo_grafo(m, p)
        m.decidir(p.id, True)
        await m.executar(p)
        return await m.reconciliar(p), m.banco.trilha(p.id)

    resultado, trilha = com_motor(tmp_path, corpo)
    assert resultado["conforme"], resultado
    assert (verificador(sim, p) if tipo == "criar" else sim.verificar(p.email, "--desligado")) == 0
    assert sim.estado(PRISCILA) == antes
    sem_duplicado(sim)
    if falha["modo"] != "lento":
        esperado = {"indisponivel": 503, "grava_e_falha": 504}[falha["modo"]]
        vistos = [e["detalhe"]["status"] for e in trilha if e["etapa"] == "chamada" and e["detalhe"]["sistema"] == sistema]
        assert vistos.count(esperado) >= 1


def test_cenario_do_passo_8(sim, tmp_path):
    sim.falhas(chat={"modo": "indisponivel", "vezes": 3}, nuvem={"modo": "grava_e_falha", "vezes": 1})
    p = Pedido("r", "admissao", "Renata Duarte", "renata.duarte@nimbus.dev", "pagamentos", "analista-de-produto", "junior")
    assert com_motor(tmp_path, lambda m: pelo_grafo(m, p))["conforme"]
    assert verificador(sim, p) == 0
    estado = sim.estado(p.email)
    assert {c["registros"] for c in estado["canais"]} == {1} and {n["atribuicoes"] for n in estado["papeis_nuvem"]} == {1}
    sem_duplicado(sim)


@pytest.mark.parametrize("tipo", ["criar", "revogar"])
def test_timeout_do_proprio_cliente_e_reconciliado(sim, tmp_path, tipo):
    """O cliente desiste em 0,3 s de toda escrita de 0,8 s: nenhuma resposta de escrita chega, só as leituras."""
    p = admissao("plataforma", "pleno") if tipo == "criar" else desligamento()

    async def corpo(m: Motor):
        await pelo_grafo(m, p)
        m.decidir(p.id, True)
        await m.executar(p)
        return await m.reconciliar(p), m.banco.trilha(p.id)

    resultado, trilha = com_motor(tmp_path, corpo, leitura=0.3)
    assert resultado["conforme"], resultado
    assert any(e["detalhe"].get("erro") == "ReadTimeout" for e in trilha if e["etapa"] == "chamada")
    time.sleep(1.2)  # o servidor ainda termina a última escrita, e ela cairia no registro do teste seguinte
    sem_duplicado(sim)


def test_executar_plano_concluido_de_novo_nao_escreve(sim, tmp_path):
    p = admissao()

    async def corpo(m: Motor):
        await pelo_grafo(m, p)
        antes = len(sim.escritas())
        m.planejar(p)
        await m.executar(p)
        return antes, m.acessos(p.id)

    antes, acessos = com_motor(tmp_path, corpo)
    assert len(sim.escritas()) == antes == len(acessos["criados"]) == 8


def test_segundo_pedido_igual_nao_duplica_nem_diz_que_criou(sim, tmp_path):
    async def corpo(m: Motor):
        await pelo_grafo(m, admissao(id="p1"))
        antes = len(sim.escritas())
        resultado = await pelo_grafo(m, admissao(id="p2"))
        return antes, resultado, m.acessos("p2")

    antes, resultado, acessos = com_motor(tmp_path, corpo)
    assert resultado["conforme"] and len(sim.escritas()) == antes and acessos["criados"] == []
    sem_duplicado(sim)


def test_operacao_interrompida_depois_de_gravar_nao_duplica(sim, tmp_path):
    """Queda entre a escrita e a resposta: o banco diz IN_PROGRESS e o papel já existe."""
    p = admissao()

    async def antes_da_queda(m: Motor):
        m.planejar(p)
        op = next(o for o in m.banco.operacoes(p.id, "nuvem"))
        m.banco.transitar(op, Estado.IN_PROGRESS, tentou=True)
        sim.http.post("/nuvem/papeis", json={"email": p.email, "papel": op.acesso.recurso}).raise_for_status()

    com_motor(tmp_path, antes_da_queda)

    async def depois(m: Motor):
        await m.executar(p)
        return await m.reconciliar(p)

    assert com_motor(tmp_path, depois)["conforme"]
    assert verificador(sim, p) == 0
    sem_duplicado(sim)


@pytest.mark.parametrize("sistema", SISTEMAS)
def test_falha_que_nao_passa_nunca_vira_sucesso(sim, tmp_path, sistema):
    sim.falhas(**{sistema: {"modo": "indisponivel", "vezes": 1000}})
    resultado = com_motor(tmp_path, lambda m: pelo_grafo(m, admissao()), prazos=Prazos(operacao=2))
    assert not resultado["conforme"]
    assert {n.split(":")[0] for n in resultado["faltando"]} == {sistema}  # os outros três terminaram


def test_sistemas_fora_do_ar_nao_viram_desligamento_concluido(tmp_path):
    async def corpo(m: Motor):
        resultado = await pelo_grafo(m, desligamento())
        return resultado, m.acessos("d1")

    resultado, acessos = com_motor(tmp_path, corpo, prazos=Prazos(operacao=1), url="http://127.0.0.1:9")
    assert not resultado["conforme"] and resultado["sem_leitura"] == list(SISTEMAS)
    assert acessos["revogados"] == []


def com_servidor_falso(tmp_path: Path, servidor: Callable[[httpx.Request], Any], corpo: Callable[[Motor], Awaitable[Any]], **mais: Any) -> Any:
    """Para o que os simuladores não fazem: consulta que falha e efeito que demora a aparecer."""
    async def rodar(m: Motor):
        await m.conexao.fechar()
        m.conexao._http = httpx.AsyncClient(base_url="http://x", transport=httpx.MockTransport(servidor))
        return await corpo(m)

    return com_motor(tmp_path, rodar, **mais)


async def uma_operacao(m: Motor, pedido: Pedido, sistema: str, recurso: str):
    m.planejar(pedido)
    return await m._ate_confirmar(next(o for o in m.banco.operacoes(pedido.id, sistema) if o.acesso.recurso == recurso))


def test_chat_repete_sempre_com_a_mesma_chave(tmp_path):
    chaves = []

    def servidor(req: httpx.Request) -> httpx.Response:
        if req.method == "POST":
            chaves.append(req.headers["Idempotency-Key"])
            return httpx.Response(504)
        return httpx.Response(200, json={"registros": [{"id": "c1", "email": ANA}] if len(chaves) >= 3 else []})

    op = com_servidor_falso(tmp_path, servidor, lambda m: uma_operacao(m, admissao(), "chat", "geral"))
    assert op.estado is Estado.SUCCEEDED
    assert len(chaves) == 3 and set(chaves) == {"p1:criar:chat:geral"}


def test_consulta_que_falha_nao_e_lida_como_ausencia_ao_criar(tmp_path):
    chamadas = []

    def servidor(req: httpx.Request) -> httpx.Response:
        chamadas.append(req.method)
        if len(chamadas) <= 3:
            return httpx.Response(500, json={"erro": "x"})
        return httpx.Response(200, json={"atribuicoes": [{"id": "1", "email": ANA, "papel": "leitura-basica"}]})

    op = com_servidor_falso(tmp_path, servidor, lambda m: uma_operacao(m, admissao(), "nuvem", "leitura-basica"))
    assert op.estado is Estado.SUCCEEDED and set(chamadas) == {"GET"}


def test_consulta_que_falha_nao_encerra_desligamento(tmp_path):
    """O sistema aceita remoções, mas não deixa conferir: não há como dizer que terminou."""
    def servidor(req: httpx.Request) -> httpx.Response:
        return httpx.Response(500) if req.method == "GET" else httpx.Response(204)

    async def corpo(m: Motor):
        resultado = await pelo_grafo(m, desligamento())
        return resultado, m.acessos("d1")["revogados"]

    resultado, revogados = com_servidor_falso(tmp_path, servidor, corpo, prazos=Prazos(operacao=0.5))
    assert not resultado["conforme"] and revogados == []


def test_recusa_definitiva_nao_e_repetida(tmp_path):
    escritas = []

    def servidor(req: httpx.Request) -> httpx.Response:
        if req.method != "GET":
            escritas.append(req.url.path)
            return httpx.Response(422, json={"erro": "x"})
        return httpx.Response(200, json={"contas": [], "membros": [], "registros": [], "atribuicoes": []})

    assert not com_servidor_falso(tmp_path, servidor, lambda m: pelo_grafo(m, admissao()))["conforme"]
    assert len(escritas) == 8


def test_nuvem_que_aceita_e_demora_a_mostrar_nao_duplica(tmp_path):
    """Sistema que responde 504 e só mostra o papel 1 s depois. O silêncio de 3 s segura a repetição."""
    criados: list[tuple[float, str]] = []

    async def servidor(req: httpx.Request) -> httpx.Response:
        agora = asyncio.get_running_loop().time()
        if req.method == "POST" and req.url.path == "/nuvem/papeis":
            criados.append((agora, "x"))
            return httpx.Response(504)
        itens = [{"id": "1", "email": ANA, "papel": "leitura-basica"}] if criados and agora - criados[0][0] > 1 else []
        return httpx.Response(200, json={"atribuicoes": itens})

    op = com_servidor_falso(tmp_path, servidor, lambda m: uma_operacao(m, admissao(), "nuvem", "leitura-basica"))
    assert op.estado is Estado.SUCCEEDED
    assert len(criados) == 1


# Garantia 5


def test_desligamento_nao_deixa_sobra_nem_toca_em_outros(sim, tmp_path):
    # Fora da política e repetido: também precisam sair.
    sim.http.post("/nuvem/papeis", json={"email": MARCOS, "papel": "papel-antigo"})
    sim.http.post("/nuvem/papeis", json={"email": MARCOS, "papel": "leitura-basica"})
    antes = sim.estado(PRISCILA)
    inicio = len(sim.escritas())

    async def corpo(m: Motor):
        resultado = await pelo_grafo(m, desligamento())
        return resultado, m.acessos("d1")

    resultado, acessos = com_motor(tmp_path, corpo)
    assert resultado["conforme"]
    assert sim.verificar(MARCOS, "--desligado") == 0 and sim.estado(PRISCILA) == antes
    assert {"sistema": "nuvem", "recurso": "papel-antigo"} in acessos["revogados"] and len(acessos["revogados"]) == 10
    assert all(c["efeito"] == "removido" for c in sim.escritas()[inicio:])


def test_homonimo_so_conta_enquanto_a_conta_existe(sim, tmp_path):
    async def corpo(m: Motor):
        m.planejar(admissao(pessoa="Ana Maria Souza"))
        antes = await m.conta_de_outra_pessoa("p2", ANA, "Ana Souza")
        sim.http.post("/email/contas", json={"email": ANA})
        return antes, await m.conta_de_outra_pessoa("p2", ANA, "Ana Souza"), await m.conta_de_outra_pessoa("p2", ANA, "ana maria SOUZA")

    assert com_motor(tmp_path, corpo) == (False, True, False)


def test_homonimo_sem_leitura_e_tratado_como_ocupado(tmp_path):
    async def corpo(m: Motor):
        m.planejar(admissao(pessoa="Ana Maria Souza"))
        return await m.conta_de_outra_pessoa("p2", ANA, "Ana Souza")

    assert com_motor(tmp_path, corpo, url="http://127.0.0.1:9") is True
