import csv, time
from app.rag import answer, llm, MODEL

REFUSAL = "could not find this in the documents"
JUDGE = """You are grading an answer about RBI regulations.
Question: {q}
Reference answer: {ref}
Candidate answer: {got}

Does the candidate answer agree with the reference answer on the key facts? Extra detail is fine; missing or contradicting key facts is not.
Reply with exactly one word: CORRECT or INCORRECT."""

def retry(fn, *args, **kwargs):
    for attempt in range(5):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            print("  retry:", str(e)[:80]); time.sleep(10 * (attempt + 1))
    raise RuntimeError("gave up after retries")

def judge(q, ref, got):
    r = retry(llm.chat.completions.create, model=MODEL, temperature=0,
              messages=[{"role": "user", "content": JUDGE.format(q=q, ref=ref, got=got)}])
    text = (r.choices[0].message.content or "").upper()
    return "CORRECT" in text and "INCORRECT" not in text

rows = [r for r in csv.DictReader(open("evals/questions.csv", encoding="utf-8"))
        if r["verified"].strip().lower() == "yes"]

n_ans = n_unans = hits = correct = refused_ok = 0
out = []
for r in rows:
    res = retry(answer, r["question"])
    got = res["answer"] or ""
    refused = REFUSAL in got.lower()
    if r["answerable"] == "yes":
        n_ans += 1
        hit = any(s["title"] == r["title"] and s["page"] == int(r["page"]) for s in res["sources"])
        ok = (not refused) and judge(r["question"], r["answer"], got)
        hits += hit; correct += ok
        out.append([r["id"], "answerable", r["question"], r["answer"], got, hit, ok])
    else:
        n_unans += 1
        refused_ok += refused
        out.append([r["id"], "unanswerable", r["question"], r["answer"], got, "", refused])
    print(r["id"], "done")
    time.sleep(1)

with open("evals/results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "type", "question", "expected", "got", "retrieval_hit", "pass"])
    w.writerows(out)

print("\n=== RESULTS ===")
print(f"Retrieval hit rate (right page in top 5): {hits}/{n_ans} = {100 * hits / max(n_ans, 1):.0f}%")
print(f"Answer correctness:                      {correct}/{n_ans} = {100 * correct / max(n_ans, 1):.0f}%")
print(f"Refusal accuracy (unanswerable):         {refused_ok}/{n_unans} = {100 * refused_ok / max(n_unans, 1):.0f}%")