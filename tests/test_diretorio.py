import pytest

from nimbus_app.domain.diretorio import achar_cargo, achar_nivel, nome_do_time

CARGOS = [{"id": "engenheiro-de-software", "nome": "Engenheiro de software"}, {"id": "engenheiro-de-dados", "nome": "Engenheiro de dados"}, {"id": "analista-de-produto", "nome": "Analista de produto"}]
NIVEIS = ["junior", "pleno", "senior"]


@pytest.mark.parametrize(("texto", "id"), [("engenheira de software", "engenheiro-de-software"), ("Engenheiro de Dados", "engenheiro-de-dados"), ("ANALISTA DE PRODUTO", "analista-de-produto"), ("engenheiro-de-software", "engenheiro-de-software")])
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
