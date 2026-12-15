"""Testa um modelo de embeddings servido por llama-server (--embedding).

Para cada pergunta em português, ordena os documentos por similaridade de cosseno
e confere se o documento certo ficou em 1º lugar.

Uso: uv run bench/embed_test.py [URL] [MODELO]
  - llama-server direto: uv run bench/embed_test.py http://127.0.0.1:8095
  - via llama-swap:      uv run bench/embed_test.py http://127.0.0.1:11434 embed
"""

import json
import math
import sys
import time
import urllib.request

URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8095") + "/v1/embeddings"
MODEL = sys.argv[2] if len(sys.argv) > 2 else None  # o llama-swap exige o campo "model"

# Instrução no formato recomendado pelo Qwen3-Embedding (só nas perguntas, não nos documentos)
INSTRUCT = "Instruct: Dada uma pergunta, encontre o trecho que responde a ela\nQuery: "

DOCS = [
    "Para reiniciar o servidor, rode sudo systemctl restart nginx.",
    "O boleto do condomínio vence todo dia 10 e pode ser pago pelo app do banco.",
    "A VM Ubuntu acessa a internet pelo Default Switch do Hyper-V, que faz NAT.",
    "Receita de pão de queijo: polvilho azedo, queijo minas, ovos, leite e óleo.",
    "O Tailscale cria uma rede privada com IPs na faixa 100.64.0.0/10.",
    "A consulta no dentista foi remarcada para quinta-feira às 15h.",
]

# (pergunta, índice do documento certo)
QUERIES = [
    ("como faço pra dar restart no nginx?", 0),
    ("quando tenho que pagar o condomínio?", 1),
    ("por que a máquina virtual consegue navegar na web?", 2),
    ("o que vai no pão de queijo?", 3),
    ("qual o range de IP da VPN?", 4),
    ("que dia ficou o dentista?", 5),
]


def embed(texts):
    payload = {"input": texts}
    if MODEL:
        payload["model"] = MODEL
    body = json.dumps(payload).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        data = json.load(r)["data"]
    return [d["embedding"] for d in sorted(data, key=lambda d: d["index"])]


def cos(a, b):
    # o llama-server não normaliza os vetores: normalizar aqui
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


t0 = time.time()
doc_vecs = embed(DOCS)
q_vecs = embed([INSTRUCT + q for q, _ in QUERIES])
elapsed = time.time() - t0

hits = 0
for (q, right), qv in zip(QUERIES, q_vecs):
    scores = sorted(((cos(qv, dv), i) for i, dv in enumerate(doc_vecs)), reverse=True)
    best, second = scores[0], scores[1]
    ok = best[1] == right
    hits += ok
    print(f"{'OK ' if ok else 'ERR'} {best[0]:.3f} (2º {second[0]:.3f})  {q}")

print(f"\n{hits}/{len(QUERIES)} acertos | dimensão {len(doc_vecs[0])} | "
      f"{len(DOCS) + len(QUERIES)} textos em {elapsed:.2f}s")
