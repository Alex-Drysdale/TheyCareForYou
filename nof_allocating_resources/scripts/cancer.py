"""% of cancers diagnosed at stage 1 or 2 (12-month), from NDRS RCRD.

Run from nof_allocating_resources:  python -I scripts/cancer.py

Source: NDRS "Using RCRD to measure early diagnosis" technical document CAS2610
(digital.nhs.uk, RCRD October 2026 snapshot, i.e. the same snapshot as the
public dashboard release that showed data to July 2026). The HTML embeds its
"Data" tables as DataTables JSON. We use:
  - national RCRD counts by calendar quarter: N_Staged, N_Early (stage 1-2)
  - ICB RCRD counts by financial year, 5 cancer groups only
    (breast, colon, lung, prostate, rectal)
Monthly counts exist only behind the shinyapps dashboard (not used), so:
  - 12 months ending Jun-26 and Jun-25 are exact quarter sums;
  - Jul-26 and Jul-25 are pro-rata APPROXIMATIONS (2/3 of the leading
    Jul-Sep quarter kept; for Jul-26 the '2026-3' row, inferred to be July
    2026 only, is added; for Jul-25, 1/3 of Q3-25 stands in for July 2025).
  - Mean of MONTHLY percentages cannot be tested (no monthly counts); the
    mean of quarterly percentages is reported as a stand-in for exact windows.
Denominator: staged cancers only (stage 1-4) in the ~15 RCRD stageable groups;
an all-cancer denominator is not published in this file.
"""
import json
import re
from pathlib import Path

RAW = Path("raw/cancer/using_rcrd_to_measure_ed_technical_document_cas2610.html")
OUT = Path("out/cancer.json")
REPORT = {"Jul-26": 59.3, "Jun-26": 59.3, "Jul-25": 58.4}
ICBS = {
    "QSL": "NHS Somerset Integrated Care Board",
    "QOX": "NHS Bath and North East Somerset, Swindon and Wiltshire Integrated Care Board",
    "QUY": "NHS Bristol, North Somerset and South Gloucestershire Integrated Care Board",
}


def tables(text):
    """Return list of (header list, rows) for every DataTables widget."""
    out = []
    for blob in re.findall(r'<script type="application/json"[^>]*>(.*?)</script>', text, re.S):
        try:
            x = json.loads(blob).get("x", {})
        except ValueError:
            continue
        cont = x.get("container")
        data = x.get("data")
        if not isinstance(cont, str) or not isinstance(data, list):
            continue
        heads = re.findall(r"<th[^>]*>(.*?)</th>", cont)
        if heads and len(heads) == len(data):
            out.append((heads, [dict(zip(heads, r)) for r in zip(*data)]))
    return out


def find(tabs, heads):
    for h, rows in tabs:
        if h == heads:
            return rows
    raise SystemExit(f"table {heads} not found")


def pct(e, s):
    return round(100 * e / s, 2) if s else None


def main():
    tabs = tables(RAW.read_text(encoding="utf-8", errors="replace"))
    nat = find(tabs, ["Source", "Year_Quarter", "N_Staged", "N_Early", "Prop_Early", "N_Late", "Prop_Late"])
    q = {r["Year_Quarter"]: r for r in nat if r["Source"] == "RCRD"}

    def window(quarters, frac=None, extra=None):
        """Pool quarters; frac maps quarter->share kept; extra = partial quarter added whole."""
        frac = frac or {}
        s = sum(q[k]["N_Staged"] * frac.get(k, 1) for k in quarters)
        e = sum(q[k]["N_Early"] * frac.get(k, 1) for k in quarters)
        qp = [100 * q[k]["N_Early"] / q[k]["N_Staged"] for k in quarters]
        mean_q = None if (frac or extra) else round(sum(qp) / len(qp), 2)
        if extra:
            s += q[extra]["N_Staged"]
            e += q[extra]["N_Early"]
        return {
            "quarters": quarters + ([extra + " (Jul only)"] if extra else []),
            "n_early_stage12": round(e, 1),
            "n_staged": round(s, 1),
            "pooled_pct": pct(e, s),
            "mean_of_quarterly_pct": mean_q,
        }

    national = {
        "Mar-26 (exact: Apr-25..Mar-26)": window(["2025-2", "2025-3", "2025-4", "2026-1"]),
        "Jun-26 (exact: Jul-25..Jun-26)": window(["2025-3", "2025-4", "2026-1", "2026-2"]),
        "Jul-26 (approx: Aug-25..Jul-26, Q3-25 scaled 2/3)": window(
            ["2025-3", "2025-4", "2026-1", "2026-2"], frac={"2025-3": 2 / 3}, extra="2026-3"),
        "Jun-25 (exact: Jul-24..Jun-25; nearest to Jul-25)": window(["2024-3", "2024-4", "2025-1", "2025-2"]),
        "Jul-25 (approx: Q3-24 scaled 2/3, plus Q3-25 scaled 1/3)": None,
    }
    # Jul-25 approx: Aug-24..Jul-25 ~ 2/3 Q3-24 + Q4-24 + Q1-25 + Q2-25 + 1/3 Q3-25
    ks = ["2024-3", "2024-4", "2025-1", "2025-2", "2025-3"]
    f = {"2024-3": 2 / 3, "2025-3": 1 / 3}
    s = sum(q[k]["N_Staged"] * f.get(k, 1) for k in ks)
    e = sum(q[k]["N_Early"] * f.get(k, 1) for k in ks)
    national["Jul-25 (approx: Q3-24 scaled 2/3, plus Q3-25 scaled 1/3)"] = {
        "n_early_stage12": round(e, 1), "n_staged": round(s, 1), "pooled_pct": pct(e, s)}

    icb_rows = find(tabs, ["ICB_at_diagnosis", "Cancer_group", "Source", "Financial_Year",
                           "N_Staged", "N_Early", "Prop_Early", "N_Late", "Prop_Late"])
    icb = {}
    for code, name in ICBS.items():
        icb[code] = {}
        for fy in ["2024-2025", "2025-2026", "2026-2027"]:
            rs = [r for r in icb_rows if r["ICB_at_diagnosis"] == name and r["Source"] == "RCRD"
                  and r["Financial_Year"] == fy]
            s = sum(r["N_Staged"] for r in rs)
            e = sum(r["N_Early"] for r in rs)
            icb[code][fy] = {"groups": sorted(r["Cancer_group"] for r in rs),
                             "n_early_stage12": e, "n_staged": s, "pct": pct(e, s)}

    out = {
        "metric": "% of cancers diagnosed at stage 1 or 2, 12-month (NHS Oversight Framework 2026/27)",
        "source": str(RAW).replace("\\", "/"),
        "source_url": "https://digital.nhs.uk/binaries/content/assets/website-assets/"
                      "national-disease-registration-service/rcrd/"
                      "using_rcrd_to_measure_ed_technical_document_cas2610.html",
        "definition": "stage 1-2 / all staged (stage 1-4) cancers in RCRD stageable groups; "
                      "unknown stage excluded",
        "report": REPORT,
        "rcrd_staged_cancer_groups": sorted({r["Cancer_group"] for r in find(tabs, [
            "Cancer_group", "Source", "Year_Quarter", "N_Staged", "N_Early", "Prop_Early",
            "N_Late", "Prop_Late"]) if r["Source"] == "RCRD"}),
        "national_rcrd_quarterly": {k: {"n_staged": v["N_Staged"], "n_early": v["N_Early"]}
                                    for k, v in q.items() if k >= "2024-1"},
        "national_12m": national,
        "icb_5_groups_by_financial_year_NOT_THE_METRIC": icb,
        "notes": [
            "Quarter '2026-3' (16,933 staged, about one month) is INFERRED to be July 2026 only; "
            "the document text says RCRD is included 'to June 2026'.",
            "NDRS guidance page says 13 staged cancer types; RCRD page and this file show 15.",
            "All-cancer denominator (incl. unstaged/unstageable) is not published in an official file; "
            "only staged-only can be tested.",
            "ICB figures cover only 5 cancer groups by financial year; 2026-2027 is a partial year "
            "with uneven completeness (e.g. BSW breast 79 staged vs 781 in 2025-26): not a trend.",
        ],
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    for k, v in national.items():
        print(k, v)
    for c, d in icb.items():
        print(c, {fy: (x["n_early_stage12"], x["n_staged"], x["pct"]) for fy, x in d.items()})


if __name__ == "__main__":
    main()
