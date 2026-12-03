# Nirdesh AI

Answers questions about RBI regulations with page citations, and measures its own accuracy.

> Independent project. Not an official RBI product, and not legal or financial advice.

**Live demo:** https://nirdesh-ai.onrender.com/ (free tier, the first request can take about a minute to wake up)

## What it does
Ask a question in plain English. Nirdesh AI finds the most relevant passages in 10 RBI
directions, has an LLM answer using only those passages, and returns the answer together
with the document and page for every source. If the documents do not contain the
answer, it says so instead of guessing.

```bash
curl -s localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question":"What does an internal ombudsman do at a commercial bank?"}'
```
```json
{
  "answer": "... cited as [1], [2] ...",
  "sources": [{"id": 1, "title": "RBI (Commercial Banks - Internal Ombudsman) Directions, 2026", "page": 8}]
}
```

## Results at a glance
On a 61-question test set (51 answerable, 10 deliberately unanswerable):
- **90%** of the time the correct page is among the 5 retrieved passages
- **82%** of answerable questions are answered correctly (LLM-judged)
- **100%** of unanswerable questions are correctly refused

Details, failure analysis and experiments are in the Evaluation section below.

## How it works
1. **Download:** `scripts/download.py` fetches the 10 directions listed in `data/links.csv`
2. **Parse:** `scripts/parse.py` extracts the text page by page (PyMuPDF)
3. **Index:** `scripts/ingest.py` splits pages into 200-word chunks, embeds them locally
   (bge-small-en-v1.5) and stores them in Postgres with pgvector
4. **Answer:** `POST /ask` embeds the question, retrieves the 5 most similar chunks, and
   asks an LLM to answer using only those chunks and to cite them
5. **Measure:** `evals/` scores retrieval and answers on a test set

```
question -> embed -> pgvector top-5 chunks -> LLM (answer + citations) -> response + sources
```

## Documents covered
KYC (commercial banks, NBFCs), credit and debit cards (commercial banks), NBFC credit
cards, prepaid payment instruments, NBFC responsible business conduct, fraud risk
management (commercial banks), internal ombudsman (commercial banks, NBFCs) and digital lending.

## Tech stack
Python, FastAPI, PostgreSQL + pgvector (Docker), fastembed (bge-small-en-v1.5),
PyMuPDF, Groq API (`openai/gpt-oss-120b`) through the OpenAI-compatible SDK.
The answer judge in the evaluation is a second model (`qwen/qwen3.8-27b`).
The app is packaged with Docker; the database can be local or a hosted Postgres with pgvector (e.g. Neon).

## Project structure
```
app/        FastAPI service (db.py, rag.py, main.py) and the web page (index.html)
scripts/    one-off pipeline: download.py, parse.py, ingest.py
evals/      test set, scorers and experiments
data/       links.csv, manifest.csv (PDFs and parsed text are not committed)
Dockerfile  container image for the app
```

## Evaluation

### How the test set was built
60 questions were drafted by an LLM from randomly sampled pages, filtered by a second LLM
check against the source page, and spot-checked by hand. 51 passed the filter. 10 further
questions are deliberately unanswerable (4 off-topic, 6 about finance topics outside the
documents) to check that the system refuses instead of guessing. The full test set has 61 questions.

### Metrics
- **Retrieval hit@k:** is the correct document and page among the top-k retrieved chunks?
- **MRR:** average of 1/rank of the correct page. Higher is better, 1.0 is perfect.
- **Answer correctness:** an LLM judge compares the answer with the reference answer.
- **Refusal accuracy:** on unanswerable questions, did the system say it could not find the answer?

### Baseline results (200-word chunks, top 5)
| Metric | Score |
|---|---|
| Retrieval hit@1 | 24/51 (47%) |
| Retrieval hit@5 | 46/51 (90%) |
| Retrieval MRR | 0.630 |
| Answer correctness | 42/51 (82%) |
| Refusal accuracy | 10/10 (100%) |

### Failure analysis
9 of the 51 answerable questions failed:
- **5 were retrieval misses:** the right page never reached the LLM, and none of these
  were answered correctly anyway. Example: a question about freezing funds under the
  UAPA rules was answered from other passages and missed the "inform the nearest
  police station" step.
- **4 had the right page retrieved** but the answer was judged wrong. These were mostly
  incomplete answers, for example one that gave the interest-rate ceiling rule but
  left out the requirement to follow the Interest Rates on Advances directions.

When the right page was retrieved, 42 of 46 answers (91%) were correct. When it was
missed, 0 of 5 were. Retrieval was therefore the largest single source of failures, which
is why the experiments below target it.

### Experiment 1: chunk size (retrieval only)
| Chunk size (words) | Chunks | hit@1 | hit@3 | hit@5 | hit@10 | MRR |
|---|---|---|---|---|---|---|
| 80 | 2189 | 25/51 | 44/51 | 46/51 | 49/51 | 0.672 |
| 120 | 1391 | 26/51 | 40/51 | 44/51 | 47/51 | 0.655 |
| **200 (baseline)** | 904 | 24/51 | 38/51 | 46/51 | 47/51 | 0.630 |
| 300 | 720 | 24/51 | 37/51 | 39/51 | 44/51 | 0.602 |
| 400 | 525 | 21/51 | 36/51 | 37/51 | 44/51 | 0.574 |

Large chunks clearly hurt. Smaller chunks rank the right page higher, but give the LLM
less text per chunk, so the final choice was checked with the full LLM-judged evaluation.

### Experiment 2: smaller chunks with more results (LLM-judged)
80-word chunks with the top 10 sent to the LLM (about the same total context as the baseline):

| Setup | Right page retrieved | Answer correctness | Refusal accuracy |
|---|---|---|---|
| **200 words, top 5 (baseline)** | 46/51 (90%) | **42/51 (82%)** | 10/10 |
| 80 words, top 10 | 49/51 (96%) | 38/51 (75%) | 10/10 |

The smaller chunks found the right page more often, but answers got worse: 5 questions
were fixed and 9 were broken. A higher retrieval hit rate did not translate into better
answers, probably because short fragments lose surrounding context. The baseline stays.

Lesson: judge retrieval changes by end-to-end answer quality, not by hit rate alone.

## Run it
```bash
# 1. database
docker compose up -d

# 2. environment
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then add your Groq API key

# 3. build the index (about 5 minutes)
python scripts/download.py
python scripts/parse.py
python -m scripts.ingest

# 4. start the API
python -m uvicorn app.main:app --reload
# open http://localhost:8000/docs

# 5. evaluate
python -m evals.retrieval_only     # free, no LLM calls
python -m evals.experiments        # chunk-size comparison, free
python -m evals.run_eval           # LLM-judged; resumes after rate limits
python -m evals.compare            # compare two result files
```

## Run with Docker
```bash
docker build -t nirdesh .
docker run --rm -p 7860:7860 --env-file .env nirdesh
# open http://localhost:7860
```
The page at `/` has a question box; the API is at `POST /ask`.

## Known limitations
- Chunks are fixed-size, so some end mid-sentence.
- Answers can be incomplete when a rule is spread across several passages.
- Several directions repeat the same rules for different entity types (banks, NBFCs),
  so questions should name the entity.
- Rules change over time; only the current directions are indexed.
- The test set was drafted and filtered by LLMs, with only a small hand check, and the
  judge is an LLM. Scores are indicative, not exact.
- On the Groq free tier, a full evaluation run spans more than one day.

## Roadmap
- Show only the sources actually cited in the answer
- Handle old versus new versions of the same direction