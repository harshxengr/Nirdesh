import csv, json, pathlib
import numpy as np
from fastembed import TextEmbedding
from pgvector.psycopg import register_vector
from app.db import get_conn, init_db

WORDS, STEP = 200, 170   # 200-word chunks with a 30-word overlap

rows = []
for m in csv.DictReader(open("data/manifest.csv", encoding="utf-8")):
    pages = json.load(open(f"data/parsed/{pathlib.Path(m['file']).stem}.json"))
    for p in pages:
        words = p["text"].split()   # split() also removes the broken line wraps
        for i in range(0, len(words), STEP):
            chunk = " ".join(words[i:i + WORDS])
            if len(chunk.split()) >= 20:
                rows.append((m["file"], m["title"], p["page"], chunk))
print(len(rows), "chunks")

# the title is added so the model knows which document a chunk comes from
model = TextEmbedding("BAAI/bge-small-en-v1.5")
vectors = list(model.embed([f"{r[1]}\n{r[3]}" for r in rows], batch_size=64))

with get_conn() as conn:
    conn.execute("DROP TABLE IF EXISTS chunks")
    conn.commit()
init_db()
with get_conn() as conn:
    register_vector(conn)
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO chunks (doc_name, title, page, content, embedding) VALUES (%s,%s,%s,%s,%s)",
            [r + (np.asarray(v),) for r, v in zip(rows, vectors)])
    conn.commit()
print("done")