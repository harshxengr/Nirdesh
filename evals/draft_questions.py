import csv, re, time
from app.db import get_conn
from app.rag import llm, MODEL

PROMPT = """Below is a passage from an RBI regulation titled: "{title}".
Write ONE question that a customer or compliance officer might ask, which this passage answers clearly.
Rules:
- The question must make sense on its own (never say "this passage" or "the text").
- Mention the entity it applies to (for example commercial banks, NBFCs, PPI issuers) when the title names one.
- Then give a short answer (1-3 sentences) using only the passage.
Reply in exactly this format:
Q: <question>
A: <answer>

Passage:
{content}"""

UNANSWERABLE = [
    "Who won the 2011 cricket world cup?",
    "What is the capital of France?",
    "How do I bake a chocolate cake?",
    "What is the current price of gold per gram?",
    "What is the current RBI repo rate?",
    "What is the SEBI limit on mutual fund expense ratios?",
    "How do I apply for a new PAN card?",
    "What is the GST rate on credit card annual fees?",
    "What are the income tax slabs for FY 2026-27?",
    "What interest rate does the Public Provident Fund offer?",
]

with get_conn() as conn:
    chunks = conn.execute(
        """SELECT doc_name, title, page, content FROM chunks
           WHERE length(content) > 800 ORDER BY random() LIMIT 60"""
    ).fetchall()

rows = []
for doc_name, title, page, content in chunks:
    text = ""
    for attempt in range(4):
        try:
            r = llm.chat.completions.create(
                model=MODEL, temperature=0.3,
                messages=[{"role": "user", "content": PROMPT.format(title=title, content=content)}])
            text = r.choices[0].message.content or ""
            break
        except Exception as e:
            print("retry:", str(e)[:80]); time.sleep(10 * (attempt + 1))
    m = re.search(r"Q:\s*(.+?)\s*\n\s*A:\s*(.+)", text, re.S)
    if not m:
        continue
    rows.append({"id": f"q{len(rows) + 1:02d}", "question": m.group(1).strip(),
                 "answer": m.group(2).strip(), "doc_name": doc_name, "title": title,
                 "page": page, "answerable": "yes", "verified": "no"})
    print(len(rows), "drafted")
    time.sleep(2)

for i, q in enumerate(UNANSWERABLE, 1):
    rows.append({"id": f"u{i:02d}", "question": q, "answer": "I could not find this in the documents.",
                 "doc_name": "", "title": "", "page": "", "answerable": "no", "verified": "no"})

fields = ["id", "question", "answer", "doc_name", "title", "page", "answerable", "verified"]
with open("evals/questions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print("wrote evals/questions.csv with", len(rows), "rows")