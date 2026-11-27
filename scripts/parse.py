import json, pathlib
import pymupdf as fitz

RAW = pathlib.Path("data/raw")
OUT = pathlib.Path("data/parsed")
OUT.mkdir(exist_ok=True)

total_pages = 0
for pdf in sorted(RAW.glob("*.pdf")):
    doc = fitz.open(pdf)
    pages = [{"page": i + 1, "text": p.get_text()} for i, p in enumerate(doc)]
    (OUT / f"{pdf.stem}.json").write_text(json.dumps(pages, ensure_ascii=False))
    thin = [p["page"] for p in pages if len(p["text"].strip()) < 50]
    total_pages += len(pages)
    print(f"{pdf.name[:60]}: {len(pages)} pages, thin pages: {thin}")

print("TOTAL pages:", total_pages)
