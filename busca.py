"""Busca por palavras com BM25."""
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

DADOS = Path("dados")
VAZIAS = set("a o as os um uma de da do das dos e em no na nos nas por para com que se ao aos "
             "ou como qual quais quando eu meu minha".split())


def tokenizar(texto: str) -> list[str]:
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return [t for t in re.findall(r"[a-z0-9]+", sem_acento) if t not in VAZIAS]


class BM25:
    def __init__(self, textos: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [Counter(tokenizar(t)) for t in textos]
        self.tamanhos = [sum(d.values()) for d in self.docs]
        self.media = sum(self.tamanhos) / len(self.docs)
        frequencia = Counter(termo for d in self.docs for termo in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in frequencia.items()}
        self.k1, self.b = k1, b

    def ordenar(self, pergunta: str) -> list[int]:
        termos = tokenizar(pergunta)
        notas = []
        for doc, tamanho in zip(self.docs, self.tamanhos):
            ajuste = self.k1 * (1 - self.b + self.b * tamanho / self.media)
            notas.append(sum(self.idf.get(t, 0) * doc[t] * (self.k1 + 1) / (doc[t] + ajuste)
                             for t in termos))
        ordem = sorted(range(len(notas)), key=lambda i: -notas[i])
        return [i for i in ordem if notas[i] > 0]


def buscar(pergunta: str, trechos: list[dict], k: int = 5) -> list[dict]:
    bm25 = BM25([t["texto"] for t in trechos])
    return [trechos[i] for i in bm25.ordenar(pergunta)[:k]]


if __name__ == "__main__":
    pergunta = " ".join(sys.argv[1:]) or "direito de desistir da compra"
    trechos = json.loads((DADOS / "trechos.json").read_text(encoding="utf-8"))
    resultados = buscar(pergunta, trechos)
    if not resultados:
        print("Nenhum trecho encontrado.")
    for posicao, t in enumerate(resultados, 1):
        print(f"\n{posicao}. {t['texto'][:300]}")
