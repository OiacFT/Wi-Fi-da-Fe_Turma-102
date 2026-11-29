"""Confere se o site publicado é exatamente o mesmo da pasta do projeto: baixa cada arquivo do site (index.html e src/)
do endereço publicado e compara o conteúdo (sem diferenciar o tipo de quebra de linha).
Uso: python testes/verificar_publicacao.py [endereço]"""
import hashlib, sys, urllib.parse, urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
URL = sys.argv[1] if len(sys.argv) > 1 else "https://oiacft.github.io/Wi-Fi-da-Fe_Turma-102/"


def resumo(dados):
    return hashlib.sha256(dados.replace(b"\r\n", b"\n")).hexdigest()


arquivos = [RAIZ / "index.html"] + sorted(a for a in (RAIZ / "src").rglob("*") if a.suffix in (".html", ".css", ".js"))
diferentes = []
for arq in arquivos:
    caminho = arq.relative_to(RAIZ).as_posix()
    pedido = urllib.request.Request(URL + urllib.parse.quote(caminho), headers={"Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            publicado = resposta.read()
    except Exception as erro:
        diferentes.append((caminho, str(erro)))
        continue
    if resumo(publicado) != resumo(arq.read_bytes()):
        diferentes.append((caminho, "conteúdo diferente"))

for caminho, motivo in diferentes:
    print("DIFERENTE", caminho, motivo)
print(f"{len(arquivos) - len(diferentes)}/{len(arquivos)} arquivos do site iguais aos do projeto em {URL}")
sys.exit(1 if diferentes else 0)
