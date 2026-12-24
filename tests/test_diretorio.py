import pytest

from nimbus_app.domain.diretorio import achar_cargo, achar_nivel, dito_no_texto, nome_do_time

CARGOS = [{"id": "engenheiro-de-software", "nome": "Engenheiro de software"}, {"id": "engenheiro-de-dados", "nome": "Engenheiro de dados"}, {"id": "analista-de-produto", "nome": "Analista de produto"}]
NIVEIS = ["junior", "pleno", "senior"]


@pytest.mark.parametrize(("texto", "id"), [("engenheira de software", "engenheiro-de-software"), ("Engenheiro de Dados", "engenheiro-de-dados"), ("ANALISTA DE PRODUTO", "analista-de-produto"), ("engenheiro-de-software", "engenheiro-de-software"), ("eng. de software", "engenheiro-de-software"), ("Eng de dados", "engenheiro-de-dados"), ("engª de software", "engenheiro-de-software")])
def test_cargo_ignora_genero_e_caixa(texto, id):
    assert achar_cargo(texto, CARGOS) == id


@pytest.mark.parametrize("texto", ["engenheira", "dev", "engenheiro de software e dados", "analista de dados", "analista", ""])
def test_cargo_parecido_nao_e_adivinhado(texto):
    assert achar_cargo(texto, CARGOS) is None


@pytest.mark.parametrize(("texto", "id"), [("sênior", "senior"), ("Plena", "pleno"), ("júnior", "junior"), ("Sr.", "senior"), ("pl", "pleno")])
def test_nivel(texto, id):
    assert achar_nivel(texto, NIVEIS) == id


@pytest.mark.parametrize("texto", ["especialista", "estagiária", "pleno ou sênior", "", "s"])
def test_nivel_desconhecido(texto):
    assert achar_nivel(texto, NIVEIS) is None


@pytest.mark.parametrize(("texto", "nome"), [("time de Dados", "dados"), ("no time da Plataforma", "plataforma"), ("Risco.", "risco"), ("engenharia de dados", "engenharia de dados"), ("equipe", "equipe")])
def test_nome_do_time(texto, nome):
    assert nome_do_time(texto) == nome


TEXTO = "Admissão da Júlia D'Ávila, engenheira sênior de software, nível Jr., time de Risco. Contato: li wu"


DITOS = [("pessoa", "Júlia D'Ávila"), ("pessoa", "julia d'avila"), ("cargo", "engenheiro de software"), ("time", "Risco"), ("nivel", "junior"), ("nivel", "Júnior"), ("nivel", "senior"), ("pessoa", "Li Wu")]
INVENTADOS = [("pessoa", "Não informado"), ("pessoa", "Júlia Souza"), ("pessoa", "Júlio D'Ávila"), ("pessoa", "Júlia Wu"), ("time", "Plataforma"), ("nivel", "pleno"), ("cargo", "engenheiro de dados"), ("time", "de"), ("nivel", "N/A"), ("pessoa", ""), ("time", "")]


@pytest.mark.parametrize(("campo", "valor"), DITOS)
def test_valor_dito_pelo_rh(campo, valor):
    assert dito_no_texto(campo, valor, TEXTO)


@pytest.mark.parametrize(("campo", "valor"), INVENTADOS)
def test_valor_inventado(campo, valor):
    assert not dito_no_texto(campo, valor, TEXTO)


@pytest.mark.parametrize(
    ("campo", "valor", "texto", "dito"),
    [
        ("nivel", "sênior", "Admissão do Sr. Paulo Lima em Risco", False),
        ("nivel", "sênior", "Admissão do Sr. Paulo Lima, engenheiro sr, em Risco", True),
        ("nivel", "sênior", "Nível: Sr. Time: Dados", True),
        ("time", "Dados", "Paulo Lima, engenheiro de dados pleno", False),
        ("time", "Dados", "Paulo Lima, eng. de dados pleno", False),
        ("time", "Dados", "Paulo Lima, engenheiro de dados pleno no time de Dados", True),
        ("time", "Dados", "Paulo Lima, engenheiro de dados. Dados.", True),
        ("time", "Risco", "analista de produto de Risco", True),
        ("pessoa", "Ana Reis", "Entram Ana Lima, Gil Reis", False),
    ],
)
def test_palavra_escrita_com_outro_sentido(campo, valor, texto, dito):
    assert dito_no_texto(campo, valor, texto, "Paulo Lima") is dito


SAIDAS = ["Desligamento do Marcos Vieira, último dia 30/04.", "O Marcos pediu demissão e sai na sexta.", "Encerramos o contrato da Priscila.", "saída de Priscila", "Marcos foi demitido", "A Priscila está deixando a empresa", "Marcos não trabalha mais aqui"]
ENTRADAS = ["Admissão da Carla", "Semana que vem entra o Paulo", "a Luana começa segunda", "Contratamos o Igor", "Yasmin, eng de software plena, time Risco", "Admitir Caio Saito, que saiu da concorrente"]


@pytest.mark.parametrize(("texto", "tipo"), [(t, "desligamento") for t in SAIDAS] + [(t, "admissao") for t in ENTRADAS])
def test_tipo_apoiado_no_texto(texto, tipo):
    assert dito_no_texto("tipo", tipo, texto)


@pytest.mark.parametrize(("texto", "tipo"), [(t, "admissao") for t in SAIDAS] + [(t, "desligamento") for t in ENTRADAS[:-1]] + [("Priscila Alencar", "desligamento")])
def test_tipo_contrario_ao_texto(texto, tipo):
    assert not dito_no_texto("tipo", tipo, texto)
