"""Extract the local-area rows from the NHS England Mental Health Services Monthly Statistics (MHSDS) file.

Input: "MHSDS Data_<Mon>Perf_<year>.zip" from
  https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics
Output: raw/mh/mhsds_local_rows.csv  (verbatim rows for England, the three ICBs / sub-ICBs / councils,
        Somerset NHS FT, Avon & Wiltshire MH Partnership and the local voluntary-sector providers)
The chat server loads the whole national file; this extract is for the raw-data viewer.

Run: python mh.py raw/mh/mhsds_sep26_performance.zip
"""
import pathlib
import sys
import zipfile

import pandas as pd

HERE = pathlib.Path(__file__).parent
STEP = {"id": "mh", "label": "mh.py", "does": "Keep the local-area rows of the national mental health file",
        "inputs": ["raw/mh/mhsds_sep26_performance.zip"], "rules": ["mh.py:LOCAL"], "outputs": ["raw/mh/mhsds_local_rows.csv"]}
LOCAL = {
    "England": "England",
    "QSL": "NHS Somerset ICB", "QOX": "NHS BSW ICB", "QUY": "NHS BNSSG ICB",
    "11X": "Somerset sub-ICB", "92G": "BSW sub-ICB (BaNES, Swindon, Wiltshire)", "15C": "BNSSG sub-ICB",
    "E06000066": "Somerset council", "E06000022": "Bath and North East Somerset council", "E06000024": "North Somerset council",
    "RH5": "Somerset NHS FT", "RVN": "Avon and Wiltshire Mental Health Partnership NHS Trust",
    "8K009": "Mind in Somerset", "8K232": "2BU Somerset", "8K659": "Off the Record BaNES", "GAJ01": "Young Somerset",
    "O9P1R": "Bath Mind", "V0C7Y": "Barnardo's Somerset Phoenix Project",
}


def main(path):
    z = zipfile.ZipFile(path)
    name = next(n for n in z.namelist() if n.endswith(".csv"))
    df = pd.read_csv(z.open(name), dtype=str)
    local = df[df["PRIMARY_LEVEL"].isin(LOCAL)]
    out = HERE / "raw" / "mh" / "mhsds_local_rows.csv"
    local.to_csv(out, index=False)
    print(f"{name}: {len(df):,} rows nationally, {len(local):,} local rows -> {out.relative_to(HERE)}")
    print("Reporting periods:", df.groupby(["REPORTING_PERIOD_START", "REPORTING_PERIOD_END"]).size().to_dict())
    chk = df[(df["BREAKDOWN"] == "England") & df["MEASURE_ID"].isin(["MHS106", "MHS106b", "MHS107b"])]
    print("Check, England MHS106/106b/107b:", dict(zip(chk["MEASURE_ID"], chk["MEASURE_VALUE"])))


if __name__ == "__main__":
    main(sys.argv[1])
