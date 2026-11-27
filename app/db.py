import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
DIM = 384

def get_conn():
    return psycopg.connect(os.environ["DATABASE_URL"])

def init_db():
    with get_conn() as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS chunks (
                id SERIAL PRIMARY KEY,
                doc_name TEXT NOT NULL,
                title TEXT,
                page INT,
                content TEXT NOT NULL,
                embedding vector({DIM})
            )
        """)
        conn.commit()