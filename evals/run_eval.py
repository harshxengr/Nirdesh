import csv, json, pathlib, re, time
from app.rag import answer, llm

REFUSAL = "could not find this in the documents"
JUDGE_MODEL = "qwen/qwen3.8-27b"   # a different model has its own rate limit
PROGRESS = pathlib.Path("evals/progress.json")

JUDGE = """You are grading an answer about RBI regulations.
Question: {q}
Reference answer: {ref}
Candidate answer: {got}

Does the candidate answer agree with the reference answer on the key facts? Extra detail is fine; missing or contradicting key facts is not.
Reply with exactly one word: CORRECT or INCORRECT."""

class RateLimited(Exception):
    pass

def call(fn, *args, **kwargs):
    for attempt in range(4):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            msg = str(e)
            print("  error:", msg[:150])
            if "per day" in msg.lower() or attempt == 3:
                raise RateLimited(msg)
            time.sleep(20 * (attempt + 1))

def judge(q, ref, got):
    r = call(llm.chat.completions.create, model=JUDGE_MODEL, temperature=0,
             messages=[{"role": "user", "content": JUDGE.format(q=q, ref=ref, got=got)}])
    text = re.sub(r"<think>.*?</think>", "", r.choices[0].message.content or "", flags=re.S)
    words = text.upper().replace(".", " ").split()
    return bool(words) and words[-1] == "CORRECT"

done = json.loads(PROGRESS.read_text()) if PROGRESS.exists() else {}
rows = [r for r in csv.DictReader(open("evals/questions.csv", encoding="utf-8"))
        if r["verified"].strip().lower() in ("yes", "auto")]

try:
    for r in rows:
        if r["id"] in done:
            continue
        res = call(answer, r["question"])
        got = res["answer"] or ""
        refused = REFUSAL in got.lower()
        if r["answerable"] == "yes":
            hit = any(s["title"] == r["title"] and s["page"] == int(r["page"]) for s in res["sources"])
            ok = (not refused) and judge(r["question"], r["answer"], got)
            done[r["id"]] = {"type": "answerable", "question": r["question"],
                             "expected": r["answer"], "got": got, "hit": hit, "pass": ok}
        else:
            done[r["id"]] = {"type": "unanswerable", "question": r["question"],
                             "expected": r["answer"], "got": got, "hit": "", "pass": refused}
        PROGRESS.write_text(json.dumps(done))
        print(r["id"], "done")
        time.sleep(1)
except RateLimited:
    print(f"\nRate limit reached. Progress saved: {len(done)} of {len(rows)} questions. "
          "Run the same command again later and it will continue.")

results = [(r["id"], done[r["id"]]) for r in rows if r["id"] in done]
with open("evals/results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "type", "question", "expected", "got", "retrieval_hit", "pass"])
    for qid, x in results:
        w.writerow([qid, x["type"], x["question"], x["expected"], x["got"], x["hit"], x["pass"]])

ans = [x for _, x in results if x["type"] == "answerable"]
un = [x for _, x in results if x["type"] == "unanswerable"]
hits = sum(bool(x["hit"]) for x in ans)
correct = sum(bool(x["pass"]) for x in ans)
refused_ok = sum(bool(x["pass"]) for x in un)

print("\n=== RESULTS ===" + ("" if len(results) == len(rows) else f"  (PARTIAL: {len(results)} of {len(rows)})"))
print(f"Retrieval hit rate (right page in top 5): {hits}/{len(ans)} = {100 * hits / max(len(ans), 1):.0f}%")
print(f"Answer correctness:                      {correct}/{len(ans)} = {100 * correct / max(len(ans), 1):.0f}%")
print(f"Refusal accuracy (unanswerable):         {refused_ok}/{len(un)} = {100 * refused_ok / max(len(un), 1):.0f}%")