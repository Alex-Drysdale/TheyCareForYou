"""Write the RTT board-paper claims for RH5 and RD1 from the hand-checked list below.

Each entry names a paper (by trust, meeting date and title), a page, and the quote. The quote is checked against the
stored page text (whitespace collapsed), so a quote can only be written if it is printed on that page. `value` is
taken from `stated` without any arithmetic. Claims are written `pending`; Alex's decisions, recorded in
approvals.json from his own words, are merged in.
Each claim is matched in code with the dossier's recomputed figure for the same trust and month (`official`).
A claim that differs stops the build until a gap reason is proposed by hand in GAPS.

    python board_claims/pdf_text.py      # once: page text from the PDFs
    python board_claims/make_claims.py   # writes board_claims/RH5_rtt_18w.json and RD1_rtt_18w.json
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import board_claims  # noqa: E402
from board_claims import pdf_text  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
BY = "agent: claude-opus-5-5"
ON = "2026-12-10"

# (trust, meeting_date, title, page, stated, period_stated, period, quote, notes)
CLAIMS = [
    ("RH5", "2026-07-14", "Public board papers", 140, "65.6%", "not printed (current performance)", "2026-05",
     "18-weeks RTT (actual 65.6%; plan 63.5%).",
     "The sentence gives no month. Read as May 2026: the same paper's performance summary (p.106) describes "
     "'our performance in May 2026'."),
    ("RH5", "2026-09-08", "Public board papers part 1", 137, "64.9%", "July 2026", "2026-07",
     "Compliance in respect of patients waiting under 18 weeks RTT reduced to 64.9% in July 2026, 0.7% below plan.",
     "The same figure is repeated on p.143 and p.172."),
    ("RH5", "2026-09-08", "Public board papers part 1", 143, "65.2%", "June 2026", "2026-06",
     "The national average performance against the 18-week RTT standard was 65.8% in June 2026, the latest data "
     "available; our performance was 65.2%.",
     "The trust's figure for June, given alongside the national average for comparison."),
    ("RH5", "2026-11-10", "Public board papers part 1", 224, "63.9%", "September 2026", "2026-09",
     "Compliance in respect of patients waiting under 18 weeks RTT reduced to 63.9% in September 2026, 3.8% below plan.",
     "The same figure is repeated on p.230 and p.261. The meeting (10 November) was before NHS England published "
     "September's figures (12 November), so this is the trust's own figure ahead of publication."),
    ("RH5", "2026-11-10", "Public board papers part 1", 230, "64.1%", "August 2026", "2026-08",
     "The national average performance against the 18-week RTT standard was 65.2% in August 2026, the latest data "
     "available; our performance was 64.1%.",
     "The trust's figure for August, given alongside the national average for comparison."),
    ("RD1", "2026-07-02", "Agenda and Papers", 146, "71.1%", "May", "2026-05",
     "Elective waits - in May, RTT performance saw an increase in overall performance of 0.8% to 71.1% vs trajectory "
     "of 69.2%.",
     "Group board paper. The quote doesn't name the trust; the page is RUH's report (the same page opens "
     "'RUH 4-hour performance in May 2026'). Read as May 2026."),
    ("RD1", "2026-09-03", "Agenda and Papers", 108, "70.4%", "June", "2026-06",
     "RUH 70.4%, ahead of trajectory but 0.7% lower month on month.",
     "Group board paper; the quote names RUH. The section opens 'June performance was mixed', so read as June 2026."),
    ("RD1", "2026-09-03", "Reading Room", 424, "70.4%", "not printed (July Integrated Performance Report)", "2026-06",
     "RTT performance remained above trajectory at 70.4%, with 52-week waiters reducing from 155 to 133.",
     "Page headed 'Royal United Hospitals Bath NHS Foundation Trust', Finance & Performance Committee, which "
     "'reviewed the July Integrated Performance Report'. The month isn't printed. Read as June 2026, the latest month "
     "a July report would hold, and the same figure the group paper (p.108) gives for June."),
    ("RD1", "2026-11-05", "Agenda and Papers", 68, "70.1%", "August", "2026-08",
     "RUH 70.1%, down 0.5 percentage points from July and below trajectory.",
     "Group board paper; the quote names RUH. The section opens 'Group August RTT performance', so read as August 2026. "
     "The same figure is on p.39."),
]

# Figures in the RD1 group papers that are NOT RUH's, or not trust-wide. Listed so Alex can check the exclusions.
EXCLUDED = [
    ("2026-07-02", "Agenda and Papers", 128, "71.5%", "Salisbury (SFT) cover sheet: the page discusses the SFT Trust Board, Wiltshire Council and the South Newton business case."),
    ("2026-09-03", "Agenda and Papers", 316, "56.6%", "GWH (Great Western Hospitals)."),
    ("2026-09-03", "Agenda and Papers", 335, "72.5%", "Salisbury (SFT): p.108 gives 'SFT 72.5%'. Also on pp.336, 337, 350."),
    ("2026-11-05", "Agenda and Papers", 240, "57.7%", "GWH. Also on pp.236, 245 and Reading Room p.127."),
    ("2026-11-05", "Agenda and Papers", 256, "69.6%", "Salisbury (SFT) August: p.39 says 'SFT declined to 69.6%' with the same 52-week (126) and 65-week (8) counts. Also on p.258. It equals RUH's official September figure only by coincidence."),
    ("2026-11-05", "Reading Room", 137, "69.5%", "Salisbury Care Organisation section (header on p.136)."),
    ("2026-11-05", "Reading Room", 124, "55.1%", "One specialty (gynaecology deep dive), and the trust isn't clear from the page."),
]


APPROVALS = json.loads((ROOT / "board_claims" / "approvals.json").read_text(encoding="utf-8"))["decisions"]


FIGURES = ROOT / "dossier_data" / "rtt_18w_figures.json"
MONTHS = "January February March April May June July August September October November December".split()
GAPS = {}  # claim id -> {"reason", "explanation", "checked"}: proposed by hand only when a claim differs


def official(trust, period):
    """The dossier's recomputed figure for that trust and month (from NHS England's provider file), and its source."""
    data = json.loads(FIGURES.read_text(encoding="utf-8"))
    org = data["orgs"][trust]
    y, m = period.split("-")
    label = f"{MONTHS[int(m) - 1][:3]} {y}"
    row = next(h for h in org["history"] + [org["latest"]] if h["period"] == label)
    src = next(s for s in data["sources"] if s["id"] == row["src"])
    return {"value": row["value"], "display": row["display"], "period": period, "src": row["src"],
            "file": src["file"], "url": src["url"]}


def paper(trust, date, title):
    found = [p for p in pdf_text.papers() if p["trust"] == trust and p["meeting_date"] == date and p["title"] == title]
    assert len(found) == 1, (trust, date, title)
    return found[0]


def norm(s):
    return " ".join(s.split())


def build():
    out = {}
    seq = {}
    for trust, date, title, page, stated, period_stated, period, quote, notes in CLAIMS:
        p = paper(trust, date, title)
        text = norm(pdf_text.pages(p)[str(page)])
        if norm(quote) not in text:
            raise SystemExit(f"quote not found on {trust} {date} {title} p.{page}: {quote!r}")
        seq[(trust, period)] = seq.get((trust, period), 0) + 1
        c = {
            "id": f"{trust}-rtt_18w-{period}-{seq[(trust, period)]}", "trust": trust, "metric": "rtt_18w",
            "stated": stated, "value": float(stated.rstrip("%")), "unit": "%",
            "period_stated": period_stated, "period": period, "scope": "trust-wide",
            "document": {"title": f"{p['board']}, {date}: {title}", "url": p["url"], "path": p["path"],
                         "sha256": p["sha256"], "meeting_date": date, "page": page},
            "quote": norm(quote), "extracted": {"by": BY, "on": ON}, "status": "pending", "notes": notes,
        }
        c["official"] = official(trust, period)
        if c["value"] != c["official"]["value"] and not GAPS.get(c["id"]):
            raise SystemExit(f"{c['id']}: {stated} differs from the official {c['official']['display']}; "
                             "propose a gap reason by hand in GAPS")
        if GAPS.get(c["id"]):
            c["gap"] = GAPS[c["id"]]
        d = APPROVALS.get(c["id"])
        if d:
            saw = {"page": page, "stated": stated, "period": period, "sha256": p["sha256"]}
            if d.get("saw") != saw:
                raise SystemExit(f"{c['id']}: Alex's decision was for {d.get('saw')}, but the claim is now {saw}. "
                                 "Ask Alex again; don't carry the decision over.")
            c["status"] = d["status"]
            c["approval"] = {"by": d["by"], "on": d["on"], "note": d["note"]}
        problems = board_claims.problems(c)
        if problems:
            raise SystemExit("\n".join(problems))
        out.setdefault(trust, []).append(c)
    for trust, claims in out.items():
        doc = {"claims": claims}
        if trust == "RD1":
            doc["excluded"] = [{"meeting_date": d, "title": t, "page": pg, "stated": s, "why": w} for d, t, pg, s, w in EXCLUDED]
        f = ROOT / "board_claims" / f"{trust}_rtt_18w.json"
        f.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{f.name}: {len(claims)} claims")


if __name__ == "__main__":
    build()
