from fastapi import FastAPI
from app.db import get_conn, init_db
from pydantic import BaseModel
from app.rag import answer

class Ask(BaseModel):
    question: str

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

@app.post("/ask")
def ask(body: Ask):
    return answer(body.question)