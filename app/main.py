from fastapi import FastAPI
from app.db import get_conn, init_db
from pydantic import BaseModel
from app.rag import answer
from pathlib import Path
from fastapi.responses import HTMLResponse


class Ask(BaseModel):
    question: str


app = FastAPI(title="Nirdesh AI")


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


@app.get("/", response_class=HTMLResponse)
def home():
    return (Path(__file__).parent / "index.html").read_text()
