# Nirdesh

Answers questions about RBI regulations, with page citations, and measures its own accuracy.
Independent project. Not an official RBI product, and not legal or financial advice.

## How it works
1. `scripts/download.py` downloads the 10 RBI directions listed in `data/links.csv`
2. `scripts/parse.py` extracts the text page by page (PyMuPDF)
3. `scripts/ingest.py` splits pages into 200-word chunks, embeds them locally
   (bge-small) and stores them in Postgres + pgvector
4. `app/` is a FastAPI service: `/ask` finds the most similar chunks, an LLM answers
   using only those chunks, and the response lists its sources with page numbers
5. `eval/` (coming) holds a 50-question test set and accuracy scores

## Run it
```bash
docker compose up -d
pip install -r requirements.txt
python scripts/download.py && python scripts/parse.py && python -m scripts.ingest
uvicorn app.main:app --reload
```