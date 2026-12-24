"""Endereço de e-mail corporativo (regra de negócio 3)."""

import re
import unicodedata

DOMINIO = "nimbus.dev"


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e com espaços simples."""
    decomposto = unicodedata.normalize("NFKD", texto.casefold())
    return " ".join("".join(c for c in decomposto if not unicodedata.combining(c)).split())


def email_corporativo(nome: str) -> str:
    """Primeiro nome e último sobrenome. Recusa o que não dá para transformar sem adivinhar."""
    partes = [re.sub(r"['’.]", "", p) for p in normalizar(nome).split()]
    partes = [p for p in partes if p]
    if len(partes) < 2:
        raise ValueError("o nome precisa ter pelo menos um sobrenome")
    primeiro, ultimo = partes[0], partes[-1]
    if not all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p) for p in (primeiro, ultimo)):
        raise ValueError(f"o nome {nome!r} tem caracteres que não cabem num e-mail")
    return f"{primeiro}.{ultimo}@{DOMINIO}"
