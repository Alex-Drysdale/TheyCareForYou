"""Replicate the IPR (NHS England board, 24 Nov 2026) metric
"RTT elective total waiting list size, including estimates for missing data",
nationally and as ICB % change versus the same month last year.

Inputs (all unchanged downloads in raw/rtt/, see raw/SOURCES.md):
  Full-CSV-data-file-<Mon><YY>-*.zip   NHS England RTT full extracts (Sep26, Aug26, Sep25 + base months
                                        Jun25, Mar26, Jun26, Jul26 used to apportion estimates)
  RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Sep26-*.xlsx   national published series
  Missing-data-adjustments-to-Sep26-*.xlsx   provider-level estimates for non-reporting trusts

Method:
  waiting list = RTT Part Type "Part_2" (incomplete pathways), Treatment Function "C_999" (total),
  column "Total All" (includes patients with unknown clock start), excluding commissioner "NONC"
  (non-English commissioners). Estimates: for each missing provider, the adjustments file gives the
  pathways it last submitted (base month); added to the national total. For ICBs, the estimate is
  apportioned by that provider's base-month pathways per ICB divided by ALL its English (non-NONC)
  pathways, so the share commissioned by NHS England hubs stays outside the ICBs.
  Sub-ICB codes are mapped to their Sep-26 parent ICB so merged 2026 ICBs compare like for like.

Output: out/rtt.json, and a printed match table.
Run from the working folder:  python -I scripts/rtt.py
"""
import collections
import csv
import datetime
import io
import json
import pathlib
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
from xlsx_lite import read_xlsx  # noqa: E402

RAW = HERE / "raw" / "rtt"
MONTHS = {  # month -> full CSV
    "2025-06": "Full-CSV-data-file-Jun25-ZIP-4M-revised.zip",
    "2025-09": "Full-CSV-data-file-Sep25-ZIP-4M-revised.zip",
    "2026-03": "Full-CSV-data-file-Mar26-ZIP-3M-revised.zip",
    "2026-06": "Full-CSV-data-file-Jun26-ZIP-3M-6jPlxd.zip",
    "2026-07": "Full-CSV-data-file-Jul26-ZIP-4M-97ylx5.zip",
    "2026-08": "Full-CSV-data-file-Aug26-ZIP-3M-vjgRdG.zip",
    "2026-09": "Full-CSV-data-file-Sep26-ZIP-3M-ojyW5x.zip",
}
TIMESERIES = RAW / "RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Sep26-XLS-140K-ojyW5x.xlsx"
ADJUST = RAW / "Missing-data-adjustments-to-Sep26-XLSX-105K-ojyW5x.xlsx"
REPORT = {"2026-09": 7375866, "2026-08": 7370100, "2025-09": 7388149}
# IPR p21: ICB % change Sep-26 vs Sep-25 including estimates (top and bottom 10)
REPORT_ICB = {
    "NHS Hampshire And Isle Of Wight": -20.8, "NHS Norfolk And Suffolk": -12.6, "NHS Cheshire And Merseyside": -7.8,
    "NHS Coventry And Warwickshire": -6.7, "NHS Lancashire And South Cumbria": -5.8, "NHS Devon": -5.5,
    "NHS North East London": -4.2, "NHS Greater Manchester": -3.9, "NHS Essex": -3.2,
    "NHS West And North London": -2.6, "NHS Cornwall And The Isles Of Scilly": 27.3, "NHS Thames Valley": 24.0,
    "NHS Shropshire, Telford And Wrekin": 8.8, "NHS Staffordshire And Stoke-On-Trent": 8.4,
    "NHS Bath And North East Somerset, Swindon And Wiltshire": 7.3, "NHS Dorset": 7.2,
    "NHS Gloucestershire": 6.8, "NHS Bristol, North Somerset And South Gloucestershire": 6.7,
    "NHS North East And North Cumbria": 6.5, "NHS Surrey And Sussex": 6.3,
}
# Sub-ICBs abolished in the 2026 ICB mergers. NHS England's p21 figures are reproduced only if
# the whole of the old Frimley sub-ICB (D4U1Y) counts in Hampshire & IoW's Sep-25 base (inferred from the
# match, -20.8%); geographically Frimley was split between Thames Valley, Surrey & Sussex and HIOW.
PREDECESSOR = {"D4U1Y": "QRL"}
LOCAL = {"QSL": "Somerset", "QOX": "BSW", "QUY": "BNSSG"}


def xl_date(x):
    return (datetime.date(1899, 12, 30) + datetime.timedelta(days=x)).strftime("%Y-%m")


def load(month):
    """Part_2 / C_999 rows -> list of (provider, provider parent, commissioner sub, commissioner parent, n)."""
    z = zipfile.ZipFile(RAW / MONTHS[month])
    rows, names = [], {}
    with z.open(z.namelist()[0]) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
            if r["RTT Part Type"] != "Part_2" or r["Treatment Function Code"] != "C_999":
                continue
            n = int(float(r["Total All"] or 0))
            rows.append((r["Provider Org Code"], r["Provider Parent Org Code"], r["Commissioner Org Code"],
                         r["Commissioner Parent Org Code"], n))
            names[r["Commissioner Parent Org Code"]] = r["Commissioner Parent Name"]
            names[r["Provider Parent Org Code"]] = r["Provider Parent Name"]
    return rows, names


def main():
    data = {m: load(m) for m in MONTHS}
    rows26, names = data["2026-09"]
    sub2icb = {sub: par for _, _, sub, par, _ in rows26 if par}  # Sep-26 sub-ICB -> ICB
    prov2icb = {p: pp for p, pp, *_ in rows26}
    for m, (rows, nm) in data.items():  # providers absent in Sep-26 (the missing trusts) from older months
        for p, pp, *_ in rows:
            prov2icb.setdefault(p, pp)
        for k, v in nm.items():
            names.setdefault(k, v)

    # published national series
    ts = {}
    for r in read_xlsx(TIMESERIES)["Full Time Series"]:
        if len(r) > 22 and isinstance(r[2], float) and isinstance(r[21], float):
            ts[xl_date(r[2])] = (int(r[21]), int(r[22]))
    adj = collections.defaultdict(list)  # month -> [(provider, base month, estimate)]
    for r in read_xlsx(ADJUST)["Adjustments"][1:]:
        if r and r[5] == "Incomplete" and isinstance(r[3], float):
            adj[xl_date(r[3])].append((r[0], xl_date(r[4]), int(round(r[6]))))

    def by_icb(month, basis, extra=None):
        rows, _ = data[month]
        s2i = {**sub2icb, **(extra or {})}
        out, unmapped = collections.Counter(), collections.Counter()
        for p, pp, sub, par, n in rows:
            if sub == "NONC":
                continue
            if basis == "commissioner":
                icb = s2i.get(sub)
                if icb is None:
                    unmapped[sub] += n
                    continue
            else:
                icb = prov2icb.get(p, pp)
            out[icb] += n
        return out, unmapped

    def estimates_by_icb(month, basis):
        est = collections.Counter()
        for prov, base, n in adj.get(month, []):
            if base not in data:
                continue
            # Share = ICB's pathways / ALL the trust's English-commissioned pathways in its base month.
            # The share belonging to NHS England commissioning hubs stays unassigned to any ICB. Using only
            # the ICB-mapped total as denominator gives Devon -5.1 / Cornwall +27.6 instead of the
            # report's -5.5 / +27.3 (tested; the hub-inclusive denominator matches).
            split, tot = collections.Counter(), 0
            for p, pp, sub, par, k in data[base][0]:
                if p != prov or sub == "NONC":
                    continue
                tot += k
                key = sub2icb.get(sub) if basis == "commissioner" else prov2icb.get(p, pp)
                if key:
                    split[key] += k
            for icb, k in split.items():
                est[icb] += n * k / tot
        return est

    result = {"national": {}, "icb": {}}
    print("National (England) incomplete pathways")
    print(f"{'month':8} {'raw CSV excl NONC':>18} {'published raw':>14} {'estimates':>10} {'ours incl est':>14} {'published incl est':>19} {'report':>10}")
    for m in ("2025-09", "2026-08", "2026-09"):
        raw_all = sum(r[4] for r in data[m][0])
        nonc = sum(r[4] for r in data[m][0] if r[2] == "NONC")
        est = sum(n for *_, n in adj.get(m, []))
        ours = raw_all - nonc + est
        result["national"][m] = {"csv_total_all": raw_all, "nonc": nonc, "raw_excl_nonc": raw_all - nonc,
                                 "estimates": est, "estimate_providers": adj.get(m, []),
                                 "ours_incl_estimates": ours, "published": ts.get(m), "report": REPORT[m]}
        print(f"{m:8} {raw_all - nonc:>18,} {ts[m][0]:>14,} {est:>10,} {ours:>14,} {ts[m][1]:>19,} {REPORT[m]:>10,}")

    for basis in ("commissioner", "commissioner_nhse_map", "provider"):
        b0 = "provider" if basis == "provider" else "commissioner"
        cur, un26 = by_icb("2026-09", b0)
        old, un25 = by_icb("2025-09", b0, PREDECESSOR if basis == "commissioner_nhse_map" else None)
        basis_est = b0
        ec, eo = estimates_by_icb("2026-09", basis_est), estimates_by_icb("2025-09", basis_est)
        tab = {}
        for icb in sorted(set(cur) | set(old)):
            if not icb:
                continue
            a, b = cur[icb] + ec[icb], old[icb] + eo[icb]
            tab[icb] = {"name": names.get(icb, ""), "sep26_raw": cur[icb], "sep25_raw": old[icb],
                        "sep26_est": round(ec[icb]), "sep25_est": round(eo[icb]),
                        "pct_raw": round(100 * (cur[icb] / old[icb] - 1), 1) if old[icb] else None,
                        "pct_incl_est": round(100 * (a / b - 1), 1) if b else None}
        result["icb"][basis] = {"table": tab, "unattributed_sep26": dict(un26), "unattributed_sep25": dict(un25),
                                "blank_parent_sep26": cur.get("", 0), "blank_parent_sep25": old.get("", 0)}

    print("\nICB % change Sep-26 vs Sep-25 (incl. estimates), report vs ours")
    print(f"{'ICB':58} {'report':>7} {'comm':>7} {'comm+map':>9} {'comm raw':>9} {'prov':>7}")
    diffs = {"commissioner": [], "commissioner_nhse_map": [], "provider": []}
    for label, rep in REPORT_ICB.items():
        def find(basis):
            for code, v in result["icb"][basis]["table"].items():
                if v["name"].lower().replace(" integrated care board", "") == label.lower():
                    return code, v
            return None, None
        code, c = find("commissioner")
        _, cm = find("commissioner_nhse_map")
        _, p = find("provider")
        for basis, v in (("commissioner", c), ("commissioner_nhse_map", cm), ("provider", p)):
            if v and v["pct_incl_est"] is not None:
                diffs[basis].append(abs(v["pct_incl_est"] - rep))
        print(f"{label[:58]:58} {rep:>7} {c and c['pct_incl_est']!s:>7} {cm and cm['pct_incl_est']!s:>9} {c and c['pct_raw']!s:>9} {p and p['pct_incl_est']!s:>7}")
        result.setdefault("report_icb_compare", []).append(
            {"icb": label, "code": code, "report": rep, "commissioner_incl_est": c and c["pct_incl_est"],
             "commissioner_raw": c and c["pct_raw"],
             "commissioner_nhse_map_incl_est": cm and cm["pct_incl_est"], "provider_incl_est": p and p["pct_incl_est"]})
    for b, d in diffs.items():
        print(f"mean abs diff vs report, {b} basis: {sum(d) / len(d):.2f} ppt over {len(d)} ICBs; exact (0.0): {sum(x < 0.05 for x in d)}")

    print("\nLocal ICBs (commissioner basis)")
    for code, nm in LOCAL.items():
        v = result["icb"]["commissioner"]["table"][code]
        print(f"{code} {nm:9} Sep-26 {v['sep26_raw'] + v['sep26_est']:>8,}  Sep-25 {v['sep25_raw'] + v['sep25_est']:>8,}  "
              f"change {v['pct_incl_est']}% (raw {v['pct_raw']}%)")
    result["_meta"] = {"processed": datetime.datetime.now().isoformat(timespec="seconds"),
                       "inputs": [MONTHS[m] for m in MONTHS] + [TIMESERIES.name, ADJUST.name]}
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "rtt.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
