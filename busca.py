"""Busca híbrida: BM25 (palavras) + embeddings (significado), unidos por RRF."""
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np

import ollama_cliente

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


def normalizar(matriz) -> np.ndarray:
    matriz = np.asarray(matriz, dtype=np.float32)
    return matriz / np.maximum(np.linalg.norm(matriz, axis=-1, keepdims=True), 1e-12)


def fundir(listas: list[list[int]], k: int = 60) -> list[int]:
    """Reciprocal Rank Fusion: soma 1/(k + posição) de cada lista."""
    notas = Counter()
    for lista in listas:
        for posicao, indice in enumerate(lista, 1):
            notas[indice] += 1 / (k + posicao)
    return [indice for indice, _ in notas.most_common()]


class Indice:
    def __init__(self, trechos: list[dict], vetores, embed=ollama_cliente.embeddings):
        if len(trechos) != len(vetores):
            raise ValueError("Índice desatualizado: rode 'python busca.py' novamente.")
        self.trechos = trechos
        self.vetores = normalizar(vetores)
        self.bm25 = BM25([t["texto"] for t in trechos])
        self.embed = embed

    @classmethod
    def carregar(cls):
        trechos = json.loads((DADOS / "trechos.json").read_text(encoding="utf-8"))
        return cls(trechos, np.load(DADOS / "vetores.npy"))

    def buscar(self, pergunta: str, k: int = 5, modo: str = "hibrido") -> list[dict]:
        listas = []
        if modo in ("hibrido", "bm25"):
            listas.append(self.bm25.ordenar(pergunta)[:20])
        if modo in ("hibrido", "vetor"):
            consulta = normalizar(self.embed([pergunta])[0])
            semelhanca = self.vetores @ consulta  # cosseno, pois tudo está normalizado
            listas.append(np.argsort(-semelhanca)[:20].tolist())
        return [self.trechos[i] for i in fundir(listas)[:k]]


def construir():
    trechos = json.loads((DADOS / "trechos.json").read_text(encoding="utf-8"))
    vetores = ollama_cliente.embeddings([t["texto"] for t in trechos])
    np.save(DADOS / "vetores.npy", normalizar(vetores))
    print(f"Índice criado com {len(trechos)} trechos")


def comparar(pergunta: str):
    indice = Indice.carregar()
    for modo in ("bm25", "vetor", "hibrido"):
        print(f"\n== {modo} ==")
        for posicao, t in enumerate(indice.buscar(pergunta, modo=modo), 1):
            print(f"{posicao}. {t['id']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        comparar(" ".join(sys.argv[1:]))
    else:
        construir()
