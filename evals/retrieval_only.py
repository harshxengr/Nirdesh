import csv
from pgvector.psycopg import register_vector
from app.db import get_conn
from app.rag import embedder

rows = [r for r in csv.DictReader(open("evals/questions.csv", encoding="utf-8"))
        if r["verified"].strip().lower() in ("yes", "auto") and r["answerable"] == "yes"]

K = 10
ranks = []
with get_conn() as conn:
    register_vector(conn)
    for r in rows:
        vec = next(iter(embedder.embed([r["question"]])))
        found = conn.execute(
            "SELECT title, page FROM chunks ORDER BY embedding <=> %s LIMIT %s", (vec, K)
        ).fetchall()
        rank = next((i for i, (t, p) in enumerate(found, 1)
                     if t == r["title"] and p == int(r["page"])), None)
        ranks.append(rank)

n = len(ranks)
for k in (1, 3, 5, 10):
    print(f"hit@{k}: {sum(1 for x in ranks if x and x <= k)}/{n}")
print(f"MRR: {sum(1 / x for x in ranks if x) / n:.3f}")