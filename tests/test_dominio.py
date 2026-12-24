import json
from pathlib import Path

import pytest

from nimbus_app.domain.operacoes import Estado, Operacao, Pedido
from nimbus_app.domain.pessoa import email_corporativo, sem_tratamento
from nimbus_app.domain.politica import Acesso, Politica
from nimbus_app.persistence.banco import Banco, TransicaoInvalida

POLITICA = Politica.carregar(Path("dados/politica.json"))


@pytest.mark.parametrize(
    ("nome", "email"),
    [
        ("Carla Mendes", "carla.mendes"),
        ("  Otávio   Conceição  Gonçalves ", "otavio.goncalves"),
        ("Ana da Silva", "ana.silva"),
        ("Joana D'Ávila", "joana.davila"),
        ("Rui Sá-Couto", "rui.sa-couto"),
    ],
)
def test_email_e_primeiro_nome_e_ultimo_sobrenome(nome, email):
    assert email_corporativo(nome) == f"{email}@nimbus.dev"


@pytest.mark.parametrize("trato", ["Sr. ", "sr ", "Sr.", "Sra. ", "Srª. ", "Srta ", "do Sr. "[3:], "o Sr. ", "a Dra. ", "Dr(a). ", "Prof. Dr. ", "Profa. ", "Eng. ", "Engª ", "Dona ", "Senhora ", "a ", "a colaboradora ", "Funcionário "])
def test_tratamento_nao_e_primeiro_nome(trato):
    assert sem_tratamento(f"{trato}Paulo Lima") == "Paulo Lima"
    assert email_corporativo(f"{trato}Paulo Lima") == "paulo.lima@nimbus.dev"


@pytest.mark.parametrize("nome", ["Ana Souza", "Otávio Brandão", "Drica Moraes", "Engels Prado", "Donatella Reis", "Senhorinha Alves", "Aline O Connor", "Srinivas Rao", "Seulgi Kim", "Adriana Dona"])
def test_nome_parecido_com_tratamento_fica_inteiro(nome):
    assert sem_tratamento(nome) == nome


@pytest.mark.parametrize("nome", ["", "Carla", "Carla /admin", "Carla M@ndes", "李 小龙", "Carla .", "Sr. Lima", "Exmo. Paulo Lima", "P. Lima", "Paulo Lima Jr."])
def test_nome_que_nao_vira_email_e_recusado(nome):
    with pytest.raises(ValueError):
        email_corporativo(nome)


def test_politica_soma_os_tres_blocos():
    assert set(POLITICA.acessos("plataforma", "senior")) == {
        Acesso("email", "conta"), Acesso("github", "plataforma"), Acesso("github", "infraestrutura"),
        Acesso("chat", "geral"), Acesso("chat", "avisos"), Acesso("chat", "plataforma"),
        Acesso("nuvem", "leitura-basica"), Acesso("nuvem", "infra-leitura"), Acesso("nuvem", "deploy-homolog"), Acesso("nuvem", "deploy-producao"),
    }
    assert {a for a in POLITICA.acessos("plataforma", "senior") if POLITICA.sensivel(a)} == {Acesso("github", "infraestrutura"), Acesso("nuvem", "deploy-producao")}


@pytest.mark.parametrize(("time", "nivel"), [("juridico", "pleno"), ("risco", "estagiario"), ("Risco", "pleno"), ("", "")])
def test_time_ou_nivel_fora_da_politica_nao_vira_acesso_menor(time, nivel):
    with pytest.raises(ValueError):
        POLITICA.acessos(time, nivel)


def test_chave_desconhecida_na_politica_e_erro(tmp_path):
    dados = json.loads(Path("dados/politica.json").read_text(encoding="utf-8"))
    dados["por_time"]["risco"]["vpn"] = ["interna"]
    (tmp_path / "p.json").write_text(json.dumps(dados), encoding="utf-8")
    with pytest.raises(ValueError):
        Politica.carregar(tmp_path / "p.json")


@pytest.fixture
def banco(tmp_path):
    b = Banco(tmp_path / "b.db")
    b.gravar_pedido(Pedido("p", "admissao", "Ana Souza", "ana.souza@nimbus.dev", "plataforma", "x", "senior"))
    yield b
    b.fechar()


def _op(estado=Estado.PLANNED):
    return Operacao("p", "criar", "ana.souza@nimbus.dev", Acesso("nuvem", "deploy-producao"), True, estado)


def test_sensivel_sem_decisao_nao_pode_ser_executada(banco):
    op = _op(Estado.AWAITING_APPROVAL)
    banco.planejar([op])
    for estado in (Estado.IN_PROGRESS, Estado.SUCCEEDED, Estado.RETRY_PENDING, Estado.RECONCILING):
        with pytest.raises(TransicaoInvalida):
            banco.transitar(op, estado)


def test_copia_velha_da_operacao_nao_vence_o_banco(banco):
    op = _op()
    banco.planejar([op])
    banco.transitar(op, Estado.SUCCEEDED)
    with pytest.raises(TransicaoInvalida):
        banco.transitar(op, Estado.IN_PROGRESS)


def test_planejar_de_novo_nao_reabre_nada(banco):
    banco.planejar([_op(Estado.AWAITING_APPROVAL)])
    banco.decidir_sensiveis("p", False)
    banco.planejar([_op(Estado.AWAITING_APPROVAL)])
    assert [o.estado for o in banco.operacoes("p")] == [Estado.SKIPPED_DENIED]
    assert banco.decidir_sensiveis("p", True) == []


def test_estado_sobrevive_a_reabrir_o_banco(banco, tmp_path):
    op = _op()
    banco.planejar([op])
    banco.transitar(op, Estado.IN_PROGRESS, tentou=True)
    banco.registrar("p", "chamada", {"status": 504})
    outro = Banco(tmp_path / "b.db")
    [lida] = outro.operacoes("p")
    assert (lida.id, lida.estado, lida.tentativas) == (op.id, Estado.IN_PROGRESS, 1)
    assert outro.trilha("p")[0]["detalhe"] == {"status": 504}
    outro.fechar()


def test_pendencia_e_consumida_uma_vez_mesmo_por_outra_conexao(banco, tmp_path):
    banco.abrir_pendencia("p", "x", {"tipo": "aprovacao"})
    outra = Banco(tmp_path / "b.db")
    assert [outra.consumir_pendencia("p", "x", {"aprovado": False}), banco.consumir_pendencia("p", "x", {"aprovado": True})] == [True, False]
    assert not banco.consumir_pendencia("outro", "x", {"aprovado": True})
    banco.abrir_pendencia("p", "x", {"tipo": "aprovacao"})  # recriar não reabre
    assert banco.pendencia_aberta("p") is None and banco.respostas("p") == {"x": {"aprovado": False}}
    outra.fechar()
