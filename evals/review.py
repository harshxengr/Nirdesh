import csv, json, pathlib

fields = ["id", "question", "answer", "doc_name", "title", "page", "answerable", "verified"]
rows = list(csv.DictReader(open("evals/questions.csv", encoding="utf-8")))

def save():
    with open("evals/questions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

for r in list(rows):
    if r["verified"].strip().lower() == "yes":
        continue
    print("\n" + "=" * 70)
    print("QUESTION:", r["question"])
    print("ANSWER:  ", r["answer"])
    if r["answerable"] == "yes":
        pages = json.load(open(f"data/parsed/{pathlib.Path(r['doc_name']).stem}.json"))
        print(f"\nPAGE {r['page']} of {r['title']}:\n")
        print(" ".join(pages[int(r["page"]) - 1]["text"].split()))
    else:
        print("\n(This question should NOT be answerable from the documents.)")
    choice = input("\n[y] correct  [n] delete  [w] fix question  [e] fix answer  [s] skip  [q] quit > ").strip().lower()
    if choice == "y":
        r["verified"] = "yes"
    elif choice == "n":
        rows.remove(r)
    elif choice == "w":
        new = input("New question: ").strip()
        if new:
            r["question"] = new
        r["verified"] = "yes"
    elif choice == "e":
        new = input("New answer: ").strip()
        if new:
            r["answer"] = new
        r["verified"] = "yes"
    elif choice == "q":
        break
    save()
save()
print("saved")