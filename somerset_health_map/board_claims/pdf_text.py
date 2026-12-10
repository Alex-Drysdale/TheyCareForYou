"""Page-by-page text of each board paper in raw/board_papers/manifest.json, and a search over it.

    python board_claims/pdf_text.py                   # write raw/board_papers/text/<file>.json (page number -> text)
    python board_claims/pdf_text.py find "18 week" RTT  # pages mentioning any term, per paper

The text files are derived from the PDFs and, like them, stay out of git. Page numbers are the PDF's own
(1 = first page of the file), which is what a claim's document.page records.
"""
import json
import pathlib
import re
import sys

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIR = ROOT / "raw" / "board_papers"
OUT = DIR / "text"


def papers():
    return json.loads((DIR / "manifest.json").read_text(encoding="utf-8"))["papers"]


def text_path(p):
    return OUT / (pathlib.Path(p["path"]).stem + ".json")


def extract():
    OUT.mkdir(exist_ok=True)
    for p in papers():
        out = text_path(p)
        if out.exists() and json.loads(out.read_text(encoding="utf-8")).get("sha256") == p["sha256"]:
            continue
        with pymupdf.open(ROOT / p["path"]) as doc:
            pages = {str(i + 1): page.get_text() for i, page in enumerate(doc)}
        out.write_text(json.dumps({"sha256": p["sha256"], "pages": pages}, ensure_ascii=False), encoding="utf-8")
        print(f"{p['trust']} {p['meeting_date']} {p['title']}: {len(pages)} pages")


def pages(p):
    return json.loads(text_path(p).read_text(encoding="utf-8"))["pages"]


def find(terms):
    rx = re.compile("|".join(re.escape(t) for t in terms), re.I)
    for p in papers():
        hits = [int(n) for n, t in pages(p).items() if rx.search(t)]
        print(f"{p['trust']} {p['meeting_date']} {p['title']}: {len(hits)} pages {hits[:40]}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "find":
        find(sys.argv[2:])
    else:
        extract()
