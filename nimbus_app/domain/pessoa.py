"""Endereço de e-mail corporativo (regra de negócio 3)."""

import re
import unicodedata

DOMINIO = "nimbus.dev"
_TRATAMENTO = re.compile(
    r"^(?:(?:[oa]|(?:srta|sr|senhorita|senhor|dr|doutor|profª?|professor|eng|engenheir[oa]|dona|seu|colaborador|funcion[aá]ri[oa])\.?(?:a|ª|\(a\))?\.?)(?:(?<=\.)|\s)\s*)+",
    re.IGNORECASE,
)


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e com espaços simples."""
    decomposto = unicodedata.normalize("NFKD", texto.casefold())
    return " ".join("".join(c for c in decomposto if not unicodedata.combining(c)).split())


def sem_tratamento(nome: str) -> str:
    """Tira "Sr.", "a Dra." e parecidos do começo: não são o primeiro nome."""
    return _TRATAMENTO.sub("", " ".join(nome.split()) + " ").strip()


def email_corporativo(nome: str) -> str:
    """Primeiro nome e último sobrenome. Recusa o que não dá para transformar sem adivinhar."""
    palavras = normalizar(sem_tratamento(nome)).split()
    partes = [re.sub(r"['’.]", "", p) for p in palavras]
    partes = [p for p in partes if p]
    if len(partes) < 2:
        raise ValueError("o nome precisa ter pelo menos um sobrenome")
    primeiro, ultimo = partes[0], partes[-1]
    if palavras[0].endswith(".") or ultimo in ("jr", "sr"):
        raise ValueError(f"o nome {nome!r} está abreviado")
    if not all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p) for p in (primeiro, ultimo)):
        raise ValueError(f"o nome {nome!r} tem caracteres que não cabem num e-mail")
    return f"{primeiro}.{ultimo}@{DOMINIO}"
