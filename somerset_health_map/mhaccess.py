"""Mental health access and outcome measures from NHS England Digital's Mental Health Services Monthly Statistics (MHSDS).

Inputs (both from the Performance September 2026 publication,
  https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics/performance-september-2026):
  raw/mhaccess/MHSDS Data_4WW_SepPerf_2026.zip   referral-spells (four-week waits) file: MRS09 / MRS09a / MRS09b
  raw/mh/mhsds_sep26_performance.zip             main data file: MHS160 / MHS161 / MHS162, MHS110 / MHS112 / MHS112a
Outputs: raw/mhaccess/mhaccess_local_rows.csv (verbatim rows, columns unchanged) and mhaccess.json

Metrics (IPR Nov 2026, NHS Oversight Framework wording):
  cyp_mh_104w      MRS09b, pathway d: % of open CYP referral-spells waiting over 104 weeks for a full clock stop (MRS09a / MRS09)
  adult_mh_paired  MHS162: % of closed adult CMH referrals with 2+ contacts that have a paired outcome score (MHS161 / MHS160), rolling quarter
  cyp_mh_paired    MHS112a: % of closed CYP referrals with 2+ contacts that have a paired outcome score (MHS112 / MHS110)
MHSDS is long format: numerator, denominator and proportion are separate rows, so the per-org check reads the published
proportion cell. Sub-national counts are rounded to 5 and proportions to whole numbers by the publisher.

Run: python mhaccess.py
"""
import datetime
import json
import pathlib
import zipfile

import pandas as pd

HERE = pathlib.Path(__file__).parent
WW = "raw/mhaccess/MHSDS Data_4WW_SepPerf_2026.zip"
MAIN = "raw/mh/mhsds_sep26_performance.zip"
OUT_CSV = "raw/mhaccess/mhaccess_local_rows.csv"
STEP = {"id": "mhaccess", "label": "mhaccess.py",
        "does": "Keep the local and England rows for CYP 104-week waits (pathway d) and adult / CYP paired outcome scores",
        "inputs": ["raw/mhaccess/MHSDS Data_4WW_SepPerf_2026.zip", "raw/mh/mhsds_sep26_performance.zip"],
        "rules": ["mhaccess.py:ORGS"], "outputs": ["raw/mhaccess/mhaccess_local_rows.csv", "mhaccess.json"]}
ORGS = {"QSL": "NHS Somerset ICB", "QOX": "NHS Bath and North East Somerset, Swindon and Wiltshire ICB",
        "QUY": "NHS Bristol, North Somerset and South Gloucestershire ICB",
        "RH5": "Somerset NHS Foundation Trust", "RVN": "Avon and Wiltshire Mental Health Partnership NHS Trust"}
ICB = {"QSL", "QOX", "QUY"}
IPR = {"cyp_mh_104w": 26.9, "adult_mh_paired": 15.2, "cyp_mh_paired": 25.2}
# metric -> (file, numerator, denominator, proportion, ICB breakdown, provider breakdown, England breakdown, pathway)
METRICS = {
    "cyp_mh_104w": ("ww", "MRS09a", "MRS09", "MRS09b", "ICB of GP Practice or Residence; Pathway", "Provider; Pathway", "England; Pathway", "d"),
    "adult_mh_paired": ("main", "MHS161", "MHS160", "MHS162", "ICB of GP Practice or Residence", "Provider", "England", None),
    "cyp_mh_paired": ("main", "MHS112", "MHS110", "MHS112a", "ICB of GP Practice or Residence", "Provider", "England", None),
}
METHOD = {
    "cyp_mh_104w": "MRS09b for pathway d (spells with an 'other' referral, not autism, neurodevelopmental or gender identity): open CYP referral-spells at 30/09/2026 waiting over 104 weeks for a full clock stop (MRS09a) / all open CYP referral-spells waiting (MRS09).",
    "adult_mh_paired": "MHS162: closed referrals from adult community mental health services with 2+ contacts and a paired outcome score from any perspective (MHS161) / closed referrals with 2+ contacts (MHS160), rolling quarter Jul-Sep 2026.",
    "cyp_mh_paired": "MHS112a: closed CYP (0-17) referrals with 2+ contacts and a paired outcome score from any perspective (MHS112) / closed CYP referrals with 2+ contacts (MHS110), discharges in September 2026 only (the metadata says 12 months, but the published code and the row's period report a single month).",
}
COLS = ["REPORTING_PERIOD_START", "REPORTING_PERIOD_END", "BREAKDOWN", "PRIMARY_LEVEL", "PRIMARY_LEVEL_DESCRIPTION", "SECONDARY_LEVEL", "MEASURE_ID", "MEASURE_VALUE"]


def read_zip(rel):
    z = zipfile.ZipFile(HERE / rel)
    name = next(n for n in z.namelist() if n.endswith(".csv"))
    return pd.read_csv(z.open(name), dtype=str, keep_default_na=False)


def keep(df, ids, breakdowns, england_bd, pathway):
    """Rows for our orgs (all pathways where there are pathways) and the England row(s)."""
    m = df["MEASURE_ID"].isin(ids)
    org = df["BREAKDOWN"].isin(breakdowns) & df["PRIMARY_LEVEL"].isin(ORGS)
    eng = (df["BREAKDOWN"] == "England") | ((df["BREAKDOWN"] == england_bd) & (df["PRIMARY_LEVEL"] == pathway) if pathway else False)
    return df[m & (org | eng)]


def find_for(metric, code, measure):
    _, _, _, _, icb_bd, prov_bd, eng_bd, pathway = METRICS[metric]
    if code == "England":
        return ({"BREAKDOWN": eng_bd, "PRIMARY_LEVEL": pathway, "MEASURE_ID": measure} if pathway
                else {"BREAKDOWN": eng_bd, "PRIMARY_LEVEL": "England", "MEASURE_ID": measure})
    f = {"BREAKDOWN": icb_bd if code in ICB else prov_bd, "PRIMARY_LEVEL": code, "MEASURE_ID": measure}
    f["SECONDARY_LEVEL"] = pathway or "NONE"
    return f


def one(local, find):
    rows = local
    for k, v in find.items():
        rows = rows[rows[k] == v]
    assert len(rows) == 1, (find, len(rows))
    return rows.iloc[0]


def num(v):
    try:
        return float(v)
    except ValueError:
        return None


def main():
    ww, main_df = read_zip(WW), read_zip(MAIN)
    parts = []
    for metric, (src, n, d, p, icb_bd, prov_bd, eng_bd, pathway) in METRICS.items():
        df = ww if src == "ww" else main_df
        ids = {n, d, p} | ({"MRS09c", "MRS09d", "MRS09e", "MRS09f"} if src == "ww" else set())
        parts.append(keep(df, ids, {icb_bd, prov_bd, icb_bd.split(";")[0], prov_bd.split(";")[0]}, eng_bd, pathway))
    local = pd.concat(parts).drop_duplicates()
    local.to_csv(HERE / OUT_CSV, index=False)
    missing = sorted(set(ORGS) - set(local["PRIMARY_LEVEL"]))
    assert not missing, f"org codes not in data: {missing}"

    england, out = {}, {}
    for metric, (src, n, d, p, *_rest) in METRICS.items():
        e = {k: one(local, find_for(metric, "England", k))["MEASURE_VALUE"] for k in (n, d, p)}
        england[metric] = round(float(e[p]), 1)
        assert round(100 * float(e[n]) / float(e[d]), 1) == england[metric], metric
        for code, name in ORGS.items():
            rows = {k: one(local, find_for(metric, code, k)) for k in (n, d, p)}
            r = rows[p]
            fp = find_for(metric, code, p)
            out.setdefault(code, {"name": name})[metric] = {
                "value": num(r["MEASURE_VALUE"]), "num": num(rows[n]["MEASURE_VALUE"]), "den": num(rows[d]["MEASURE_VALUE"]),
                "period": f"{r['REPORTING_PERIOD_START']} to {r['REPORTING_PERIOD_END']}",
                "raw": {"file": OUT_CSV, "format": "csv", "find": fp, "columns": COLS},
                "check": {"type": "equals", "column": "MEASURE_VALUE", "expect": r["MEASURE_VALUE"]},
            }
    meta = {"period": "September 2026",
            "source_url": "https://files.digital.nhs.uk/87/1DAA20/MHSDS%20Data_4WW_SepPerf_2026.zip",
            "source_urls": {"cyp_mh_104w": "https://files.digital.nhs.uk/87/1DAA20/MHSDS%20Data_4WW_SepPerf_2026.zip",
                            "adult_mh_paired": "https://files.digital.nhs.uk/6B/328D2A/MHSDS%20Data_SepPerf_2026.zip",
                            "cyp_mh_paired": "https://files.digital.nhs.uk/6B/328D2A/MHSDS%20Data_SepPerf_2026.zip"},
            "landing_page": "https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics/performance-september-2026",
            "published": "2026-11-12", "processed": datetime.datetime.now().isoformat(timespec="seconds"),
            "england": england, "ipr_england": IPR, "method": METHOD,
            "note": "Sub-national counts are rounded to the nearest 5 and proportions to whole numbers by NHS England Digital; '*' means suppressed. "
                    "Sub-ICBs 11X, 92G and 15C are each the whole of their ICB, so only the ICB rows are kept."}
    (HERE / "mhaccess.json").write_text(json.dumps({"_meta": meta, **out}, indent=1), encoding="utf-8")
    print(f"{len(local)} local rows -> {OUT_CSV}")
    for m in METRICS:
        print(f"{m}: England {england[m]} (IPR {IPR[m]})  " + "  ".join(f"{c} {out[c][m]['value']}" for c in ORGS))


if __name__ == "__main__":
    main()
