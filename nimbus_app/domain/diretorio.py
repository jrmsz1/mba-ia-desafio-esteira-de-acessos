"""Troca o que o RH escreveu pelos ids do diretório. O que não corresponde exatamente fica sem valor: nada é adivinhado."""

import re
from typing import Any

from nimbus_app.domain.pessoa import normalizar

ABREVIACOES = {"jr": "junior", "pl": "pleno", "sr": "senior"}
_ANTES_DO_TIME = re.compile(r"^((o|a|no|na|do|da|de|time|equipe|area|squad)\s+)+")


def _chave(texto: str) -> str:
    """Iguala gênero: "engenheira de software" e "Engenheiro de software", "plena" e "pleno"."""
    return " ".join(re.sub(r"[ao]$", "", p) if len(p) > 3 else p for p in re.split(r"[\s-]+", normalizar(texto)) if p)


def nome_do_time(texto: str) -> str:
    """Tira "time de", "equipe do" e parecidos do começo. O resto precisa bater inteiro no diretório."""
    limpo = normalizar(texto).strip(" .,;!\"'")
    return _ANTES_DO_TIME.sub("", limpo) or limpo


def achar_cargo(texto: str, cargos: list[dict[str, Any]]) -> str | None:
    return next((c["id"] for c in cargos if _chave(texto) in (_chave(c["id"]), _chave(c["nome"]))), None)


def achar_nivel(texto: str, niveis: list[str]) -> str | None:
    limpo = normalizar(texto).strip(" .")
    return next((n for n in niveis if _chave(ABREVIACOES.get(limpo, limpo)) == _chave(n)), None)
