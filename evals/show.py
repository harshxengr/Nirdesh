import csv, json, pathlib, sys

qid = sys.argv[1]
for r in csv.DictReader(open("evals/questions.csv", encoding="utf-8")):
    if r["id"] == qid:
        print("Q:", r["question"])
        print("A:", r["answer"])
        print("DOC:", r["title"], "| page", r["page"])
        pages = json.load(open(f"data/parsed/{pathlib.Path(r['doc_name']).stem}.json"))
        print("\nPAGE TEXT:\n", " ".join(pages[int(r["page"]) - 1]["text"].split()))