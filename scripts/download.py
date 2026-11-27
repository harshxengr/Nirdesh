import csv, pathlib, re, time, urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
    "Accept": "application/pdf,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.rbi.org.in/",
}

out = pathlib.Path("data/raw")
out.mkdir(parents=True, exist_ok=True)
manifest = []

for i, r in enumerate(csv.DictReader(open("data/links.csv", encoding="utf-8")), 1):
    short = r["title"].replace("Reserve Bank of India", "RBI")
    slug = re.sub(r"[^a-z0-9]+", "_", short.lower())[:70].strip("_")
    fname = f"{i:02d}_{slug}.pdf"
    path = out / fname
    if not path.exists():
        req = urllib.request.Request(r["url"], headers=HEADERS)
        try:
            data = urllib.request.urlopen(req, timeout=60).read()
            if not data.startswith(b"%PDF"):
                raise ValueError("not a PDF, first bytes: " + repr(data[:80]))
            path.write_bytes(data)
            print("saved", fname, len(data) // 1024, "KB")
        except Exception as e:
            print("FAILED", r["title"][:60], e)
        time.sleep(1)
    manifest.append([fname, r["title"], r["date"], r["category"], r["url"], r["is_current"]])

with open("data/manifest.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["file", "title", "issue_date", "topic", "source_url", "is_current"])
    w.writerows(manifest)