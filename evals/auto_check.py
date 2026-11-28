import csv, json, pathlib, time
from app.rag import llm, MODEL

PROMPT = """Passage from an RBI regulation:
{page}

Question: {q}
Proposed answer: {a}

Is the proposed answer fully supported by the passage, and is the question clear on its own (no unexplained or wrong terms)?
Reply with exactly one word: SUPPORTED or NOT_SUPPORTED."""

fields = ["id", "question", "answer", "doc_name", "title", "page", "answerable", "verified"]
rows = list(csv.DictReader(open("evals/questions.csv", encoding="utf-8")))

kept = []
for r in rows:
    if r["verified"].strip().lower() in ("yes", "auto"):
        kept.append(r)
        continue
    if r["answerable"] != "yes":
        r["verified"] = "auto"
        kept.append(r)
        continue
    pages = json.load(open(f"data/parsed/{pathlib.Path(r['doc_name']).stem}.json"))
    page = " ".join(pages[int(r["page"]) - 1]["text"].split())
    text = ""
    for attempt in range(4):
        try:
            resp = llm.chat.completions.create(
                model=MODEL, temperature=0,
                messages=[{"role": "user", "content": PROMPT.format(page=page, q=r["question"], a=r["answer"])}])
            text = (resp.choices[0].message.content or "").upper()
            break
        except Exception as e:
            print("retry:", str(e)[:80]); time.sleep(10 * (attempt + 1))
    ok = "SUPPORTED" in text and "NOT_SUPPORTED" not in text
    print(r["id"], "kept" if ok else "dropped")
    if ok:
        r["verified"] = "auto"
        kept.append(r)
    time.sleep(1)

with open("evals/questions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(kept)
print(len(kept), "questions kept")