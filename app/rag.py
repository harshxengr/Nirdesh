import os
from fastembed import TextEmbedding
from openai import OpenAI
from pgvector.psycopg import register_vector
from app.db import get_conn

embedder = TextEmbedding("BAAI/bge-small-en-v1.5")
llm = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.environ["LLM_BASE_URL"])
MODEL = os.environ["LLM_MODEL"]

SYSTEM = (
    "You answer questions about RBI regulations using ONLY the numbered excerpts provided. "
    "Cite the excerpts you used like [1], [2]. "
    "If the excerpts do not contain the answer, reply exactly: I could not find this in the documents."
)

def retrieve(question, k=5):
    vec = next(iter(embedder.embed([question])))
    with get_conn() as conn:
        register_vector(conn)
        return conn.execute(
            "SELECT title, page, content FROM chunks ORDER BY embedding <=> %s LIMIT %s",
            (vec, k),
        ).fetchall()

def answer(question, k=5):
    chunks = retrieve(question, k)
    context = "\n\n".join(
        f"[{i}] ({t}, p.{p})\n{c}" for i, (t, p, c) in enumerate(chunks, 1)
    )
    resp = llm.chat.completions.create(
        model=MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Excerpts:\n{context}\n\nQuestion: {question}"},
        ],
    )
    return {
        "answer": resp.choices[0].message.content,
        "sources": [{"id": i, "title": t, "page": p} for i, (t, p, _) in enumerate(chunks, 1)],
    }