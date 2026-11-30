# ⚖️ RAG de Leis Brasileiras (CDC + LGPD)

Assistente que responde perguntas sobre o Código de Defesa do Consumidor e a LGPD,
indicando os artigos consultados. Os modelos rodam localmente com Ollama, sem custo de API.

> Projeto de estudo. Não substitui orientação jurídica.

![Tela do projeto](docs/tela.png)

## Arquitetura

```mermaid
flowchart LR
  A[HTML do Planalto] --> B[Trechos por artigo] --> C[(Embeddings bge-m3)]
  Q[Pergunta] --> C --> D[5 trechos] --> E[qwen2.5:3b] --> F[Conferência de citações]
```

**Tecnologias:** Python, Ollama, NumPy, Streamlit, Docker e pytest.

## Como rodar

Requisitos: Docker com Compose (Linux ou Windows com WSL 2).

```bash
mkdir -p dados
docker compose build
docker compose up -d ollama
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
docker compose run --rm app python ingestao.py
docker compose run --rm app python busca.py
docker compose up -d app
```

Acesse http://localhost:8501.

- Se o download das leis falhar, salve as páginas pelo navegador como `dados/CDC.html`
  e `dados/LGPD.html` (endereços em `ingestao.py`).
- O contêiner usa o usuário 1000:1000. Ajuste o `compose.yaml` se o seu for outro.
- Testado em WSL com 3,8 GB de memória, mantendo um modelo carregado por vez.
  Em CPU, as respostas podem demorar.

## Avaliação da busca

12 perguntas, cada uma com um artigo esperado (`perguntas.jsonl`):

| Modo | Hit@5 | MRR@5 |
|---|---|---|
| BM25 | 0,50 | 0,46 |
| **Vetorial (padrão)** | **1,00** | **0,92** |
| Híbrido (RRF) | 0,75 | 0,59 |

Implementei a busca híbrida esperando combinar termos exatos e significado, mas a vetorial
teve o melhor resultado e virou o padrão. Uma explicação provável é que a fusão dá o mesmo
peso às duas listas, e o BM25 foi fraco em várias perguntas.

O conjunto é pequeno e foi criado durante o projeto. A métrica mede se o artigo foi
recuperado, não a parte específica dele nem a qualidade da resposta.

Reproduzir: `docker compose run --rm app python avaliar.py`

## Problemas encontrados e soluções

| Problema | Solução |
|---|---|
| "Art. 5 7" foi lido como art. 5 e sobrescreveu o artigo correto | Normalização do número, aviso de repetição e teste |
| Planalto encerrou a conexão no download | Uso de cópia local salva pelo navegador |
| Erro 500 ao gerar resposta com pouca memória | Um modelo carregado por vez e contexto de 4096 |
| Modelo citou o artigo sem colchetes | Verificador aceita os dois formatos |

## Testes

`docker compose run --rm --no-deps app pytest -p no:cacheprovider`

## Limitações

- A conferência verifica se o artigo citado foi recuperado, não se ele sustenta a resposta.
- Formatos como "art. 49 do CDC" não são reconhecidos.
- Respostas podem omitir condições previstas na lei.
- Sem histórico de conversa.
- Os textos refletem a data em que as páginas foram baixadas.

## Próximos passos

- Ampliar as perguntas de avaliação.
- Avaliar a fidelidade das respostas.
- Testar pesos diferentes na busca híbrida.
