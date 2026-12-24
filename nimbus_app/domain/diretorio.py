"""Troca o que o RH escreveu pelos ids do diretório. O que não corresponde exatamente fica sem valor: nada é adivinhado."""

import re
from collections.abc import Mapping
from typing import Any

from nimbus_app.domain.pessoa import normalizar

PARTICULAS = {"a", "o", "e", "de", "da", "do", "das", "dos"}
ABREVIACOES = {"jr": "junior", "pl": "pleno", "sr": "senior"}
_ENG = re.compile(r"\beng[ao]?\b\.?")
_PROFISSAO = r"(?:engenheir[oa]|eng[ao]?|analista|cientista|arquitet[oa]|desenvolvedora?|dev|gerente)"
_SAIDA = re.compile(
    r"\b(?:deslig|demit|demiss|dispens|rescis|rescind|encerr|offboard|despedi|despede|exoner|aposent|revog|remov|retir)\w*"
    r"|\b(?:sai|saem|saiu|sair|saira|saindo|saida|deixa|deixou|deixar|deixara|deixando|baixa|ultimo dia|nao trabalha mais|nao faz (?:mais )?parte)\b"
)
_ENTRADA = re.compile(r"\b(?:admi[st]|contrat(?!os?\b)|entra|entro|ingress|comec|inici|cheg|integra|onboard|nov[oa]s?\b)\w*")
_ANTES_DO_TIME = re.compile(r"^((o|a|no|na|do|da|de|time|equipe|area|squad)\s+)+")


def _chave(texto: str) -> str:
    """Iguala gênero: "engenheira de software" e "Engenheiro de software", "plena" e "pleno"."""
    return " ".join(re.sub(r"[ao]$", "", p) if len(p) > 3 else p for p in re.split(r"[\s-]+", _ENG.sub("engenheiro", normalizar(texto))) if p)


def _corrido(texto: str) -> str:
    """Só as palavras, separadas por espaço. A pontuação que divide a frase vira uma barra: nome nenhum a atravessa."""
    return " " + " ".join(re.findall(r"\w+|[,;:()|]", normalizar(texto))) + " "


def _palavras(texto: str) -> set[str]:
    return {_chave(ABREVIACOES.get(p, p)) for p in re.findall(r"\w+", normalizar(texto)) if p not in PARTICULAS}


def dito_no_texto(campo: str, valor: str, texto: str, pessoa: str | None = None) -> bool:
    """Verdadeiro se o RH escreveu aquilo, naquele sentido. Barra o que o modelo inventou.

    O tipo precisa de uma palavra de saída ou de entrada. O nome precisa estar inteiro e em ordem. Time, cargo e nível
    são comparados por palavra, sem contar "Dados" de "engenheiro de dados" como time nem "Sr." de "Sr. Paulo" como nível.
    """
    corrido = _corrido(texto)
    if campo == "tipo":
        saida, entrada = bool(_SAIDA.search(corrido)), bool(_ENTRADA.search(corrido))
        # Revogar por engano é o erro mais caro: sem palavra de saída, pergunta.
        return saida if valor == "desligamento" else entrada or not saida
    if campo == "pessoa":
        return bool(valor.strip()) and _corrido(valor) in corrido
    if campo == "time":
        corrido = re.sub(rf" {_PROFISSAO} de {re.escape(nome_do_time(valor))}(?= )", " ", corrido)
    if campo == "nivel" and pessoa:
        corrido = corrido.replace(f" sr {normalizar(pessoa).split()[0]} ", " ")
    procuradas = _palavras(valor)
    return bool(procuradas) and procuradas <= _palavras(corrido)


def nome_do_time(texto: str) -> str:
    """Tira "time de", "equipe do" e parecidos do começo. O resto precisa bater inteiro no diretório."""
    limpo = normalizar(texto).strip(" .,;!\"'")
    return _ANTES_DO_TIME.sub("", limpo) or limpo


def achar_cargo(texto: str, cargos: list[dict[str, Any]]) -> str | None:
    return next((c["id"] for c in cargos if _chave(texto) in (_chave(c["id"]), _chave(c["nome"]))), None)


def achar_nivel(texto: str, niveis: list[str]) -> str | None:
    limpo = normalizar(texto).strip(" .")
    return next((n for n in niveis if _chave(ABREVIACOES.get(limpo, limpo)) == _chave(n)), None)
