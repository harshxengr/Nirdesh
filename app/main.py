from fastapi import FastAPI
from app.db import get_conn, init_db

app = FastAPI(title="RAG Eval")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/health")
def health():
    with get_conn() as conn:
        db_ok = conn.execute("SELECT 1").fetchone()[0] == 1
        ext = conn.execute(
            "SELECT extname FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()
    return {"status": "ok", "db": db_ok, "pgvector": ext is not None}
