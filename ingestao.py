"""Baixa as leis do Planalto e divide o texto em trechos, um por artigo."""
import json
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

DADOS = Path("dados")
LEIS = {
    "CDC": "https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm",
    "LGPD": "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm",
}
ARTIGO = re.compile(r"^Art\.\s*(\d+)\s*(?:º|°|o\b)?(-[A-Z]\b)?")
NUMERO_PARTIDO = re.compile(r"^(Art\.\s*\d+)\s+(?=\d+\s*(?:\.|º|°|-[A-Z]\b))")
TITULO = re.compile(r"^(LIVRO|T[ÍI]TULO|CAP[ÍI]TULO|SE[ÇC][ÃA]O|SUBSE[ÇC][ÃA]O)\b", re.IGNORECASE)


def baixar(sigla: str) -> bytes:
    """Usa a cópia local, se existir; senão, baixa e guarda."""
    arquivo = DADOS / f"{sigla}.html"
    if not arquivo.exists():
        resposta = requests.get(LEIS[sigla], headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        resposta.raise_for_status()
        DADOS.mkdir(exist_ok=True)
        arquivo.write_bytes(resposta.content)
    return arquivo.read_bytes()


def html_para_linhas(html: bytes) -> list[str]:
    # Quebras de linha do código-fonte não significam parágrafo.
    sopa = BeautifulSoup(re.sub(rb"\s+", b" ", html), "html.parser")
    # Texto riscado é redação revogada: não pode entrar no índice.
    riscados = sopa.find_all(["strike", "s", "del", "script", "style"])
    riscados += sopa.find_all(style=re.compile("line-through"))
    for tag in riscados:
        tag.extract()
    for tag in sopa.find_all(["p", "br", "div", "tr", "li", "h1", "h2", "h3"]):
        tag.insert_before("\n")
    linhas = (" ".join(linha.split()) for linha in sopa.get_text().split("\n"))
    return [linha for linha in linhas if linha]


def separar_artigos(linhas: list[str]) -> dict[str, list[str]]:
    artigos: dict[str, list[str]] = {}
    atual = None
    for linha in linhas:
        linha = NUMERO_PARTIDO.sub(r"\1", linha)  # "Art. 5 7" vira "Art. 57"
        achado = ARTIGO.match(linha)
        if achado:
            atual = achado.group(1) + (achado.group(2) or "")
            if atual in artigos:
                print(f"Aviso: art. {atual} repetido: {linha[:60]}")
            artigos[atual] = [linha]
        elif TITULO.match(linha) or linha.startswith("Brasília,"):
            atual = None  # título de capítulo ou fecho da lei encerra o artigo
        elif atual:
            artigos[atual].append(linha)
    return artigos


def dividir(lei: str, artigo: str, linhas: list[str], limite: int = 1500) -> list[dict]:
    """Artigos longos viram partes, sem cortar parágrafos ou incisos."""
    partes, bloco = [], []
    for linha in linhas:
        if bloco and sum(map(len, bloco)) + len(linha) > limite:
            partes.append(bloco)
            bloco = []
        bloco.append(linha)
    partes.append(bloco)
    return [
        {"id": f"{lei}-{artigo}-{n}", "lei": lei, "artigo": artigo,
         "texto": f"{lei}, art. {artigo}\n" + "\n".join(parte)}
        for n, parte in enumerate(partes, 1)
    ]


def main():
    trechos = []
    for lei in LEIS:
        artigos = separar_artigos(html_para_linhas(baixar(lei)))
        if not artigos:
            raise SystemExit(f"Nenhum artigo encontrado em {lei}. Confira dados/{lei}.html")
        for artigo, linhas in artigos.items():
            trechos += dividir(lei, artigo, linhas)
        print(f"{lei}: {len(artigos)} artigos")
    (DADOS / "trechos.json").write_text(json.dumps(trechos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(trechos)} trechos salvos em dados/trechos.json")


if __name__ == "__main__":
    main()
