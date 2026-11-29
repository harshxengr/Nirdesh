import csv

def load(path):
    return {r["id"]: r for r in csv.DictReader(open(path, encoding="utf-8"))}

base = load("evals/baseline_results.csv")
cand = load("evals/results.csv")
ids = [i for i in base if i in cand]

def score(rows, kind):
    sel = [rows[i] for i in ids if rows[i]["type"] == kind]
    return (len(sel),
            sum(r["retrieval_hit"] == "True" for r in sel),
            sum(r["pass"] == "True" for r in sel))

for name, rows in (("baseline  (200 words, top 5) ", base), ("candidate (80 words, top 10)", cand)):
    n, hits, ok = score(rows, "answerable")
    nu, _, refused = score(rows, "unanswerable")
    print(f"{name}: retrieval {hits}/{n}, correct {ok}/{n}, refusal {refused}/{nu}")

fixed = [i for i in ids if base[i]["pass"] == "False" and cand[i]["pass"] == "True"]
broken = [i for i in ids if base[i]["pass"] == "True" and cand[i]["pass"] == "False"]
print("compared on", len(ids), "questions")
print("fixed by candidate:", fixed)
print("broken by candidate:", broken)