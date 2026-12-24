"""Confere o que nunca pode mudar: pastas protegidas, nenhum import de nimbus, diretório só por MCP, nenhum segredo versionado e README fiel ao código."""

import ast
import re
import subprocess
import sys
from pathlib import Path

BASE = "9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e"
PROTEGIDAS = ("dados", "nimbus", "testes")
SEGREDOS = re.compile(r"AIza[0-9A-Za-z_-]{30,}|AQ\.[0-9A-Za-z_-]{20,}|gh[opsu]_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY")
problemas: list[str] = []


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, encoding="utf-8", check=True).stdout


for pasta in PROTEGIDAS:
    if git("diff", BASE, "--", pasta) or git("ls-files", "--others", "--exclude-standard", pasta):
        problemas.append(f"{pasta}/ difere do repositório base")
    print(f"{pasta}/", git("rev-parse", f"HEAD:{pasta}").strip())
if (Path("docs/brief.md").read_text(encoding="utf-8")) != git("show", f"{BASE}:README.md"):
    problemas.append("docs/brief.md difere do enunciado")

for arquivo in [*Path("nimbus_app").rglob("*.py"), *Path("scripts").rglob("*.py"), *Path("tests").rglob("*.py")]:
    fonte = arquivo.read_text(encoding="utf-8")
    for no in ast.walk(ast.parse(fonte)):
        nomes = [a.name for a in no.names] if isinstance(no, ast.Import) else [no.module or ""] if isinstance(no, ast.ImportFrom) and not no.level else []
        if any(n == "nimbus" or n.startswith("nimbus.") for n in nomes):
            problemas.append(f"{arquivo} importa nimbus")
    if arquivo.parts[0] == "nimbus_app" and ("diretorio.json" in fonte or "/admin/" in fonte):
        problemas.append(f"{arquivo} cita diretorio.json ou /admin/")

if ".env" in git("ls-files").splitlines():
    problemas.append(".env versionado")
if SEGREDOS.search(git("log", "-p", "--all")) or SEGREDOS.search(git("diff", "HEAD")):
    problemas.append("há algo com forma de segredo no Git")

readme = Path("README.md").read_text(encoding="utf-8")
for alvo in re.findall(r"\]\(([^)#:]+)\)", readme):
    if not Path(alvo).exists():
        problemas.append(f"README aponta para {alvo}, que não existe")
trechos = re.findall(r"```python\n# (\S+)\n(.*?)```", readme, re.DOTALL)
if len(trechos) != readme.count("```python"):
    problemas.append("há trecho no README sem o arquivo de origem")
for arquivo, trecho in trechos:
    if trecho not in Path(arquivo).read_text(encoding="utf-8"):
        problemas.append(f"trecho do README difere de {arquivo}: {trecho.strip().splitlines()[0]}")

print("\n".join(problemas) if problemas else "INTEGRIDADE OK")
sys.exit(bool(problemas))
