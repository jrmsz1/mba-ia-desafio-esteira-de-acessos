"""Troca o que o RH escreveu pelos ids do diretório. O que não corresponde exatamente fica sem valor: nada é adivinhado."""

import re
from typing import Any

from nimbus_app.domain.pessoa import normalizar

PARTICULAS = {"a", "o", "e", "de", "da", "do", "das", "dos"}
ABREVIACOES = {"jr": "junior", "pl": "pleno", "sr": "senior"}
_ANTES_DO_TIME = re.compile(r"^((o|a|no|na|do|da|de|time|equipe|area|squad)\s+)+")


def _chave(texto: str) -> str:
    """Iguala gênero: "engenheira de software" e "Engenheiro de software", "plena" e "pleno"."""
    return " ".join(re.sub(r"[ao]$", "", p) if len(p) > 3 else p for p in re.split(r"[\s-]+", normalizar(texto)) if p)


def dito_no_texto(valor: str, texto: str) -> bool:
    """Verdadeiro se cada palavra do valor está no que o RH escreveu. Barra nome, time, cargo ou nível inventado pelo modelo."""
    def palavras(t: str) -> set[str]:
        return {_chave(ABREVIACOES.get(p, p)) for p in re.findall(r"\w+", normalizar(t)) if p not in PARTICULAS}

    procuradas = palavras(valor)
    return bool(procuradas) and procuradas <= palavras(texto)


def nome_do_time(texto: str) -> str:
    """Tira "time de", "equipe do" e parecidos do começo. O resto precisa bater inteiro no diretório."""
    limpo = normalizar(texto).strip(" .,;!\"'")
    return _ANTES_DO_TIME.sub("", limpo) or limpo


def achar_cargo(texto: str, cargos: list[dict[str, Any]]) -> str | None:
    return next((c["id"] for c in cargos if _chave(texto) in (_chave(c["id"]), _chave(c["nome"]))), None)


def achar_nivel(texto: str, niveis: list[str]) -> str | None:
    limpo = normalizar(texto).strip(" .")
    return next((n for n in niveis if _chave(ABREVIACOES.get(limpo, limpo)) == _chave(n)), None)
