"""Summarise NHS England consultant-led Referral to Treatment (RTT) waiting times per provider.

Input: the monthly "Full CSV data file" zip from
  https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/
Output: rtt.json  {provider_code: {name, period, total, pct18, median, over52, specialties: [...]}}

Uses incomplete pathways (people still waiting at month end), summed over all commissioners.
Run: python rtt.py path/to/Full-CSV-data-file-XXX.zip
"""
import csv
import datetime
import io
import json
import pathlib
import sys
import zipfile

HERE = pathlib.Path(__file__).parent
STEP = {"id": "rtt", "label": "rtt.py", "does": "Keep the local providers' rows; sum waiting-list week bins per provider and specialty, leaving out rows with no commissioner (NONC), as NHS England's provider summaries do",
        "inputs": ["raw/rtt_full_extract_sep26.zip"], "rules": ["rtt.py:PROVIDERS"], "outputs": ["raw/rtt_rows.csv", "rtt.json"]}
PROVIDERS = {"RD1", "RH5", "RA7", "NT402", "G3Z1Q", "NT238", "NTPH1", "NFH"}
BINS = [f"Gt {i:02d} To {i + 1:02d} Weeks SUM 1" for i in range(18)] + \
       [f"Gt {i} To {i + 1} Weeks SUM 1" for i in range(18, 104)] + ["Gt 104 Weeks SUM 1"]


def num(s):
    return int(float(s)) if s else 0


def summarise(bins):
    total = sum(bins)
    if not total:
        return None
    half, run, median = total / 2, 0, None
    for week, n in enumerate(bins):
        if run + n >= half:  # interpolate within the week bin
            median = round(week + (half - run) / n, 1)
            break
        run += n
    return {"total": total, "pct18": round(100 * sum(bins[:18]) / total, 1),
            "median": median, "over52": sum(bins[52:])}


def main(zip_path):
    z = zipfile.ZipFile(zip_path)
    name = next(n for n in z.namelist() if n.endswith(".csv"))
    agg = {}  # (provider, function code) -> [name, function name, bins]
    period = ""
    (HERE / "raw").mkdir(exist_ok=True)
    raw_out = open(HERE / "raw" / "rtt_rows.csv", "w", encoding="utf-8", newline="")
    writer = None
    with z.open(name) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
            if r["Provider Org Code"] not in PROVIDERS:
                continue
            if writer is None:
                writer = csv.DictWriter(raw_out, fieldnames=list(r))
                writer.writeheader()
            writer.writerow(r)
            if r["RTT Part Type"] != "Part_2":
                continue
            if r["Commissioner Org Code"] == "NONC":  # no commissioner: NHS England's provider summaries leave these
                continue                               # out (decided by Alex 2026-12-10; docs/planning/00-decisions.md)
            period = r["Period"].replace("RTT-", "").replace("-", " ")
            key = (r["Provider Org Code"], r["Treatment Function Code"])
            entry = agg.setdefault(key, [r["Provider Org Name"], r["Treatment Function Name"], [0] * len(BINS)])
            for i, b in enumerate(BINS):
                entry[2][i] += num(r[b])
    out = {}
    for (prov, fn), (pname, fname, bins) in agg.items():
        s = summarise(bins)
        if not s:
            continue
        p = out.setdefault(prov, {"name": pname.title().replace("Nhs", "NHS").replace(" Hq", ""), "period": period, "specialties": []})
        if fn == "C_999":  # all specialties
            p.update(s)
        else:
            p["specialties"].append({"name": fname.replace(" Service", ""), **s})
    for p in out.values():
        p["specialties"].sort(key=lambda s: -s["total"])
    raw_out.close()
    meta = {"raw": [{"file": "raw/rtt_rows.csv",
                     "label": f"NHS England RTT full extract: every row (all pathway types) for the {len(PROVIDERS)} local providers, unchanged"}],
            "source_file": pathlib.Path(zip_path).name, "csv": name, "period": period,
            "processed": datetime.datetime.now().isoformat(timespec="seconds"),
            "providers": sorted(out)}
    (HERE / "rtt.json").write_text(json.dumps({"_meta": meta, **out}, indent=1), encoding="utf-8")
    for code, p in sorted(out.items()):
        print(f"{code:6} {p['name'][:45]:45} waiting {p.get('total', 0):>7}  <18wk {p.get('pct18')}%  "
              f"median {p.get('median')}wk  52wk+ {p.get('over52')}")


if __name__ == "__main__":
    main(sys.argv[1])
