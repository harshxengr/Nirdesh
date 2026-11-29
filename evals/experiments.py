import csv, json, pathlib
import numpy as np
from fastembed import TextEmbedding

CONFIGS = [(80, 60), (120, 100), (200, 170), (300, 260), (400, 350)]  # (words per chunk, step)
model = TextEmbedding("BAAI/bge-small-en-v1.5")

docs = []
for m in csv.DictReader(open("data/manifest.csv", encoding="utf-8")):
    pages = json.load(open(f"data/parsed/{pathlib.Path(m['file']).stem}.json"))
    docs.append((m["title"], pages))

qs = [r for r in csv.DictReader(open("evals/questions.csv", encoding="utf-8"))
      if r["verified"].strip().lower() in ("yes", "auto") and r["answerable"] == "yes"]

def embed(texts):
    v = np.array(list(model.embed(texts, batch_size=64)), dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)

qvec = embed([q["question"] for q in qs])

results = []
for W, S in CONFIGS:
    meta, texts = [], []
    for title, pages in docs:
        for p in pages:
            words = p["text"].split()
            for i in range(0, len(words), S):
                chunk = " ".join(words[i:i + W])
                if len(chunk.split()) >= 20:
                    meta.append((title, p["page"]))
                    texts.append(f"{title}\n{chunk}")
    cvec = embed(texts)
    sims = qvec @ cvec.T
    ranks = []
    for qi, q in enumerate(qs):
        order = np.argsort(-sims[qi])[:10]
        target = (q["title"], int(q["page"]))
        ranks.append(next((r for r, idx in enumerate(order, 1) if meta[idx] == target), None))
    n = len(ranks)
    hit = lambda k: sum(1 for r in ranks if r and r <= k)
    mrr = sum(1 / r for r in ranks if r) / n
    results.append((W, S, len(texts), hit(1), hit(3), hit(5), hit(10), mrr))
    print(f"done {W} words")

best = max(range(len(results)), key=lambda i: (results[i][5], results[i][7]))
n = len(qs)
lines = [
    "# Retrieval experiments: chunk size",
    "",
    f"Measured on {n} verified questions. A hit means the right document and page is among the top-k retrieved chunks.",
    "Retrieval only: no LLM was used. Best row (by hit@5, then MRR) is marked with a star.",
    "",
    "| Chunk size (words) | Step | Chunks | hit@1 | hit@3 | hit@5 | hit@10 | MRR |",
    "|---|---|---|---|---|---|---|---|",
]
for i, (W, S, c, h1, h3, h5, h10, mrr) in enumerate(results):
    star = " ★" if i == best else ""
    lines.append(f"| {W}{star} | {S} | {c} | {h1}/{n} | {h3}/{n} | {h5}/{n} | {h10}/{n} | {mrr:.3f} |")
lines += ["", "Current setting in the app: 200 words, step 170."]

pathlib.Path("evals/experiments.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))