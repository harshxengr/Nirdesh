# Nirdesh

Answers questions about RBI regulations with page citations, and measures its own accuracy.
Independent project. Not an official RBI product, and not legal or financial advice.

## How it works
1. `scripts/download.py` downloads 10 RBI directions listed in `data/links.csv`
2. `scripts/parse.py` extracts the text page by page (PyMuPDF)
3. `scripts/ingest.py` splits pages into 200-word chunks, embeds them locally
   (bge-small-en-v1.5) and stores them in Postgres + pgvector
4. `app/` is a FastAPI service. `POST /ask` finds the 5 most similar chunks, an LLM
   (gpt-oss-120b on Groq) answers using only those chunks, and the response lists
   its sources with page numbers. If the chunks don't contain the answer, it says so.
5. `evals/` measures quality on a test set

## How the test set was built
Questions were drafted by an LLM from random pages, filtered by a second LLM check
against the source page, and spot-checked by hand. 10 questions are deliberately
unanswerable (off-topic or outside the documents) to test that the system refuses
instead of guessing.

## Results (baseline)
| Metric | Score |
|---|---|
| Retrieval hit rate (right page in top 5) | _fill in_ |
| Answer correctness | _fill in_ |
| Refusal accuracy | _fill in_ |

## Run it
```bash
docker compose up -d
pip install -r requirements.txt
cp .env.example .env   # add your Groq key
python scripts/download.py && python scripts/parse.py && python -m scripts.ingest
uvicorn app.main:app --reload
python -m evals.run_eval
```

## Known limits
- Chunks are fixed-size, so some cut off mid-sentence.
- Several documents repeat the same rules for different entity types
  (banks vs NBFCs), so questions should name the entity.
- Free-tier LLM limits make a full eval run take about a day.