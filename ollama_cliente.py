"""Cliente mínimo da API local do Ollama."""
import os

import requests

URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODELO_EMBEDDING = os.getenv("MODELO_EMBEDDING", "bge-m3")
MODELO_CHAT = os.getenv("MODELO_CHAT", "qwen2.5:3b")


def _post(rota: str, corpo: dict) -> dict:
    resposta = requests.post(f"{URL}{rota}", json=corpo, timeout=600)
    resposta.raise_for_status()
    return resposta.json()


def embeddings(textos: list[str], lote: int = 16) -> list[list[float]]:
    vetores = []
    for i in range(0, len(textos), lote):
        corpo = {"model": MODELO_EMBEDDING, "input": textos[i:i + lote]}
        vetores += _post("/api/embed", corpo)["embeddings"]
    return vetores


def conversar(sistema: str, usuario: str) -> str:
    corpo = {
        "model": MODELO_CHAT,
        "stream": False,
        "options": {"temperature": 0, "num_ctx": 4096},
        "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": usuario},
        ],
    }
    return _post("/api/chat", corpo)["message"]["content"]
