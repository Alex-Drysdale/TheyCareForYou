"""Local web server for the map, plus an "Ask the data" chatbot over the full RTT extract.

Serves this folder (index.html, raw/, ...) and two JSON endpoints:
  POST /api/tool  {"name": ..., "args": {...}}           run one data tool directly (no LLM)
  POST /api/chat  {"messages": [{"role", "content"}...]} chat with an LLM that calls the data tools

The LLM is reached through OpenRouter (OpenAI-compatible chat completions API). The model never sees
the raw file; it calls the read-only tools below, which run pandas on the local copy and return
small JSON results. Only those results and your questions are sent to OpenRouter.

Key: OPENROUTER_API_KEY environment variable, or the file .secrets/openrouter_key (git-ignored).
Model: CHAT_MODEL environment variable, default deepseek/deepseek-v4-pro.

Run: python chat_server.py   then open http://127.0.0.1:8765/
"""
import http.server
import json
import math
import os
import pathlib
import socketserver
import time
import urllib.error
import urllib.request
import zipfile

import pandas as pd

HERE = pathlib.Path(__file__).parent
DATA_ZIP = HERE / "raw" / "rtt_full_extract_sep26.zip"
PORT = int(os.environ.get("PORT", "8765"))
MODEL = os.environ.get("CHAT_MODEL", "deepseek/deepseek-v4-pro")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_TOOL_ROUNDS = 10
MAX_ROWS_OUT = 200

# ---------------------------------------------------------------- data

print("Loading RTT extract...", flush=True)
_t = time.time()
with zipfile.ZipFile(DATA_ZIP) as _z:
    CSV_NAME = next(n for n in _z.namelist() if n.endswith(".csv"))
    DF = pd.read_csv(_z.open(CSV_NAME), low_memory=False)
WEEK_COLS = [c for c in DF.columns if c.startswith("Gt ") and c.endswith("SUM 1")]
print(f"Loaded {len(DF):,} rows x {len(DF.columns)} columns in {time.time() - _t:.1f}s", flush=True)

DATASET_NOTES = f"""Dataset: NHS England Consultant-led Referral to Treatment (RTT) waiting times, full CSV extract, {DF['Period'].iloc[0]}.
File: {CSV_NAME} ({len(DF):,} rows, {len(DF.columns)} columns). Source: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/
Each row = one provider (hospital trust or independent provider) x commissioner (sub-ICB / ICB) x RTT part x treatment function.
RTT Part Type: Part_2 = incomplete pathways (people still waiting at month end, the headline waiting list);
Part_2A = incomplete pathways with a decision to admit; Part_1A = completed admitted pathways; Part_1B = completed non-admitted pathways;
Part_3 = new RTT periods (clock starts) in the month.
Treatment Function Code C_999 / name 'Total' is the all-specialties total row: exclude it when summing across specialties to avoid double counting.
The {len(WEEK_COLS)} columns 'Gt 00 To 01 Weeks SUM 1' ... 'Gt 104 Weeks SUM 1' count patients by completed weeks waited.
Use 'Total All' as the patient count for every part: it always equals the week bins plus unknown clock starts.
'Total' and 'Patients with unknown clock start date' are only filled for completed pathways (Part_1A, Part_1B) and are blank (NaN)
for Part_2, Part_2A and Part_3, so summing 'Total' gives 0 for the waiting list. Part_3 has no week bins at all, only 'Total All'.
Within 18 weeks = sum of the first 18 week bins (Gt 00 To 01 ... Gt 17 To 18). Over 52 weeks = bins from 'Gt 52 To 53' upward."""

FILTER_SCHEMA = {
    "type": "array",
    "description": "Optional row filters, all ANDed. Example: [{\"column\": \"RTT Part Type\", \"op\": \"==\", \"value\": \"Part_2\"}]",
    "items": {
        "type": "object",
        "properties": {
            "column": {"type": "string"},
            "op": {"type": "string", "enum": ["==", "!=", "in", "not in", "contains", ">", ">=", "<", "<="]},
            "value": {"description": "A value, or a list of values for 'in' / 'not in'."},
        },
        "required": ["column", "op", "value"],
    },
}


class ToolError(Exception):
    pass


def _col(name):
    if name in DF.columns:
        return name
    low = {c.lower(): c for c in DF.columns}
    if name.lower() in low:
        return low[name.lower()]
    close = [c for c in DF.columns if name.lower() in c.lower()][:8]
    raise ToolError(f"No column named {name!r}." + (f" Did you mean one of {close}?" if close else " Call list_columns to see them."))


def _filtered(filters):
    df = DF
    for f in filters or []:
        c, op, v = _col(f["column"]), f["op"], f.get("value")
        s = df[c]
        if op in ("in", "not in"):
            vals = v if isinstance(v, list) else [v]
            m = s.isin(vals)
            df = df[m if op == "in" else ~m]
        elif op == "contains":
            df = df[s.astype(str).str.contains(str(v), case=False, na=False, regex=False)]
        elif op in ("==", "!="):
            m = (s == v) if not (isinstance(v, str) and pd.api.types.is_numeric_dtype(s)) else (s == float(v))
            df = df[m if op == "==" else ~m]
        else:
            num = pd.to_numeric(s, errors="coerce")
            v = float(v)
            df = df[{">": num > v, ">=": num >= v, "<": num < v, "<=": num <= v}[op]]
    return df


def _clean(x):
    """Make pandas/numpy values JSON-safe."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if hasattr(x, "item"):
        x = x.item()
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, float):
        return round(x, 4)
    return x


def t_dataset_info():
    return {"rows": len(DF), "columns": len(DF.columns), "notes": DATASET_NOTES}


def t_list_columns():
    out = []
    for c in DF.columns:
        s = DF[c]
        out.append({"column": c, "dtype": str(s.dtype), "non_null": int(s.notna().sum()),
                    "nulls": int(s.isna().sum()), "distinct": int(s.nunique()),
                    "example": _clean(s.dropna().iloc[0]) if s.notna().any() else None})
    return {"row_count": len(DF), "columns": out}


def t_unique_values(column, filters=None, limit=50):
    c = _col(column)
    s = _filtered(filters)[c]
    vc = s.value_counts(dropna=False)
    limit = max(1, min(int(limit), MAX_ROWS_OUT))
    return {"column": c, "distinct": int(s.nunique(dropna=False)), "rows_considered": len(s),
            "values": [{"value": _clean(k), "rows": int(v)} for k, v in vc.head(limit).items()],
            "truncated": len(vc) > limit}


def t_value_counts(column, filters=None, top_n=10, weight_column=None):
    c = _col(column)
    df = _filtered(filters)
    if weight_column:
        w = _col(weight_column)
        vc = df.groupby(c, dropna=False)[w].sum().sort_values(ascending=False)
        label = f"sum of {w}"
    else:
        vc = df[c].value_counts(dropna=False)
        label = "rows"
    top_n = max(1, min(int(top_n), MAX_ROWS_OUT))
    total = float(vc.sum()) or 1.0
    items = [{"value": _clean(k), label: _clean(v), "share_pct": round(100 * float(v) / total, 2)} for k, v in vc.head(top_n).items()]
    return {"column": c, "measure": label, "distinct": int(len(vc)), "rows_considered": len(df), "top": items,
            "chart": {"type": "bar", "title": f"{c}: top {len(items)} by {label}",
                      "labels": [str(i["value"]) for i in items], "values": [i[label] for i in items]}}


def t_describe_column(column, filters=None, bins=12):
    c = _col(column)
    s = _filtered(filters)[c]
    if pd.api.types.is_numeric_dtype(s):
        d = s.describe(percentiles=[.05, .25, .5, .75, .95])
        stats = {k: _clean(v) for k, v in d.items()}
        stats.update(sum=_clean(s.sum()), nulls=int(s.isna().sum()), zeros=int((s == 0).sum()),
                     skew=_clean(s.skew()), distinct=int(s.nunique()))
        nn = s.dropna()
        chart = None
        if len(nn) and nn.max() > nn.min():
            if nn.min() >= 0 and (nn.skew() or 0) > 3:
                # skewed counts: 1-2-5 log bands (0, 1, 2-4, 5-9, 10-19, 20-49, ...)
                edges, k = [0, 1], 1
                while edges[-1] <= nn.max():
                    for m in (2, 5, 10):
                        edges.append(m * k)
                    k *= 10
                edges = sorted(set(edges))
                labels, values = [], []
                for lo, hi in zip(edges, edges[1:]):
                    n = int(((nn >= lo) & (nn < hi)).sum())
                    if lo > nn.max():
                        break
                    labels.append(f"{lo:,}" if hi - lo == 1 else f"{lo:,}–{hi - 1:,}")
                    values.append(n)
                title = f"Distribution of {c} ({len(nn):,} non-null rows, log-scale bands because it is highly skewed)"
            else:
                counts, edges = pd.cut(nn, bins=max(2, min(int(bins), 40)), retbins=True)
                hist = counts.value_counts(sort=False)
                labels = [f"{max(edges[i], nn.min()):,.1f}–{edges[i + 1]:,.1f}" for i in range(len(edges) - 1)]
                values = [int(v) for v in hist.values]
                title = f"Distribution of {c} ({len(nn):,} non-null rows)"
            chart = {"type": "bar", "title": title, "labels": labels, "values": values}
        return {"column": c, "kind": "numeric", "stats": stats, "chart": chart,
                "note": "Heavily skewed counts are common: most rows are small provider x commissioner x specialty cells."}
    vc = s.value_counts(dropna=False)
    return {"column": c, "kind": "categorical", "rows": len(s), "distinct": int(s.nunique()), "nulls": int(s.isna().sum()),
            "most_common": [{"value": _clean(k), "rows": int(v)} for k, v in vc.head(10).items()],
            "mean_length": _clean(s.dropna().astype(str).str.len().mean())}


def t_preview_rows(filters=None, columns=None, limit=10, sort_by=None, descending=True):
    df = _filtered(filters)
    if sort_by:
        df = df.sort_values(_col(sort_by), ascending=not descending)
    cols = [_col(c) for c in columns] if columns else list(DF.columns[:13]) + ["Total All"]
    limit = max(1, min(int(limit), 50))
    return {"rows_matching": len(df), "columns": cols,
            "rows": [[_clean(v) for v in r] for r in df[cols].head(limit).itertuples(index=False)]}


def t_group_aggregate(group_by, value_column, func="sum", filters=None, top_n=20, ascending=False):
    gb = [_col(g) for g in (group_by if isinstance(group_by, list) else [group_by])]
    v = _col(value_column)
    if func not in ("sum", "mean", "median", "min", "max", "count", "nunique"):
        raise ToolError("func must be one of sum, mean, median, min, max, count, nunique")
    df = _filtered(filters)
    res = df.groupby(gb, dropna=False)[v].agg(func).sort_values(ascending=bool(ascending))
    top_n = max(1, min(int(top_n), MAX_ROWS_OUT))
    rows = [{"group": _clean(list(k) if isinstance(k, tuple) else k), "value": _clean(val)} for k, val in res.head(top_n).items()]
    return {"group_by": gb, "value": f"{func}({v})", "groups": int(len(res)), "rows_considered": len(df), "result": rows,
            "chart": {"type": "bar", "title": f"{func} of {v} by {', '.join(gb)}",
                      "labels": [" / ".join(map(str, r["group"])) if isinstance(r["group"], list) else str(r["group"]) for r in rows],
                      "values": [r["value"] for r in rows]}}


def t_wait_distribution(filters=None, band_weeks=4):
    """Domain helper: sum the weekly bins over the filtered rows and summarise waits."""
    df = _filtered(filters)
    bins = df[WEEK_COLS].sum(min_count=1).fillna(0).astype(float).values
    total = bins.sum()
    if not total:
        raise ToolError("No week-bin data for these rows (Part_3 has none; try RTT Part Type == Part_2).")
    half, run, median = total / 2, 0.0, None
    for wk, n in enumerate(bins):
        if run + n >= half:
            median = wk + (half - run) / n
            break
        run += n
    p92 = None
    run = 0.0
    for wk, n in enumerate(bins):
        if run + n >= 0.92 * total:
            p92 = wk + (0.92 * total - run) / n
            break
        run += n
    bw = max(1, int(band_weeks))
    labels, values = [], []
    for i in range(0, 104, bw):
        labels.append(f"{i}–{min(i + bw, 104)} wk")
        values.append(float(bins[i:i + bw].sum()))
    labels.append("104+ wk")
    values.append(float(bins[104:].sum()))
    total_rows_c999 = int((df["Treatment Function Code"] == "C_999").sum())
    warn = None
    if total_rows_c999 and total_rows_c999 != len(df) and (df["Treatment Function Code"] != "C_999").any():
        warn = "Filtered rows mix the C_999 'Total' rows with individual specialties, so patients are double counted. Filter Treatment Function Code == C_999 (or != C_999)."
    return {"rows_considered": len(df), "patients": int(total), "within_18_weeks_pct": round(100 * bins[:18].sum() / total, 2),
            "over_52_weeks": int(bins[52:].sum()), "over_52_weeks_pct": round(100 * bins[52:].sum() / total, 2),
            "over_104_weeks": int(bins[104:].sum()), "median_weeks_interpolated": round(median, 2),
            "week_by_which_92pct_seen": round(p92, 2) if p92 is not None else None, "warning": warn,
            "chart": {"type": "bar", "title": f"Patients by weeks waited ({int(total):,} patients)", "labels": labels, "values": values}}


TOOLS = {
    "dataset_info": (t_dataset_info, "What this dataset is, where it comes from, and how to read its columns. Call this first if unsure.",
                     {"type": "object", "properties": {}}),
    "list_columns": (t_list_columns, "All columns with dtype, null count, distinct count and an example value.",
                     {"type": "object", "properties": {}}),
    "unique_values": (t_unique_values, "Distinct values of one column with row counts (most frequent first).",
                      {"type": "object", "properties": {"column": {"type": "string"}, "filters": FILTER_SCHEMA,
                                                        "limit": {"type": "integer", "default": 50}}, "required": ["column"]}),
    "value_counts": (t_value_counts, "Most common values of a column by number of rows, or by the sum of a weight column (e.g. weight_column='Total All' to count patients instead of rows).",
                     {"type": "object", "properties": {"column": {"type": "string"}, "filters": FILTER_SCHEMA,
                                                       "top_n": {"type": "integer", "default": 10},
                                                       "weight_column": {"type": "string"}}, "required": ["column"]}),
    "describe_column": (t_describe_column, "Summary statistics and a histogram for a numeric column, or frequency summary for a text column.",
                        {"type": "object", "properties": {"column": {"type": "string"}, "filters": FILTER_SCHEMA,
                                                          "bins": {"type": "integer", "default": 12}}, "required": ["column"]}),
    "preview_rows": (t_preview_rows, "Show raw rows matching filters, optionally sorted, with chosen columns.",
                     {"type": "object", "properties": {"filters": FILTER_SCHEMA, "columns": {"type": "array", "items": {"type": "string"}},
                                                       "limit": {"type": "integer", "default": 10}, "sort_by": {"type": "string"},
                                                       "descending": {"type": "boolean", "default": True}}}),
    "group_aggregate": (t_group_aggregate, "Group rows by one or more columns and aggregate a value column (sum, mean, median, min, max, count, nunique). Sorted by the result.",
                        {"type": "object", "properties": {"group_by": {"type": "array", "items": {"type": "string"}},
                                                          "value_column": {"type": "string"},
                                                          "func": {"type": "string", "enum": ["sum", "mean", "median", "min", "max", "count", "nunique"]},
                                                          "filters": FILTER_SCHEMA, "top_n": {"type": "integer", "default": 20},
                                                          "ascending": {"type": "boolean", "default": False}},
                         "required": ["group_by", "value_column"]}),
    "wait_distribution": (t_wait_distribution, "RTT-specific: add up the weekly wait bins over the filtered rows and return % within 18 weeks, median wait, 52+/104+ week counts and a banded distribution. Usually filter RTT Part Type == Part_2 and Treatment Function Code == C_999.",
                          {"type": "object", "properties": {"filters": FILTER_SCHEMA, "band_weeks": {"type": "integer", "default": 4}}}),
}


def run_tool(name, args):
    if name not in TOOLS:
        raise ToolError(f"Unknown tool {name!r}")
    fn = TOOLS[name][0]
    return _clean(fn(**(args or {})))


# ---------------------------------------------------------------- LLM

SYSTEM_PROMPT = f"""You are a careful data analyst helping someone explore one dataset: the NHS England RTT waiting times full extract.
You can only see the data through the tools; always use them rather than guessing, and never invent numbers.
{DATASET_NOTES}
How to answer:
- Answer the question asked, concisely, in plain English with the key numbers. Use a small markdown table when listing several values.
- Say which filters you used (e.g. "incomplete pathways, all-specialty total rows").
- Point out data pitfalls when relevant: double counting C_999 Total rows with specialties, rows vs patients, NaN week bins in Part_3, one month only.
- If a question can't be answered from this dataset, say so and say what data would be needed.
- Charts returned by tools are shown to the user automatically; refer to them rather than repeating every value."""


def openrouter_key():
    k = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if k:
        return k
    p = HERE / ".secrets" / "openrouter_key"
    if p.exists():
        return p.read_text(encoding="utf-8").strip()
    return None


def call_llm(messages):
    key = openrouter_key()
    if not key:
        raise RuntimeError("No OpenRouter key found. Put it in the OPENROUTER_API_KEY environment variable or in "
                           f"{HERE / '.secrets' / 'openrouter_key'} and restart the server.")
    body = {"model": MODEL, "messages": messages,
            "tools": [{"type": "function", "function": {"name": n, "description": d, "parameters": p}} for n, (_, d, p) in TOOLS.items()],
            "tool_choice": "auto", "max_tokens": 4000}
    req = urllib.request.Request(OPENROUTER_URL, json.dumps(body).encode(), {
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "X-Title": "RTT data explorer"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"OpenRouter HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}") from None
    if "error" in data:
        raise RuntimeError(f"OpenRouter error: {json.dumps(data['error'])[:400]}")
    return data


def chat(history):
    """Run the tool loop. history: [{role: user|assistant, content: str}] from the browser."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": m["role"], "content": str(m["content"])} for m in history if m.get("role") in ("user", "assistant")]
    steps, charts, usage = [], [], {"prompt_tokens": 0, "completion_tokens": 0}
    for _ in range(MAX_TOOL_ROUNDS):
        data = call_llm(messages)
        for k in usage:
            usage[k] += (data.get("usage") or {}).get(k, 0) or 0
        msg = data["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        if not calls:
            return {"reply": msg.get("content") or "", "steps": steps, "charts": charts, "model": data.get("model", MODEL), "usage": usage}
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
        for call in calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
                result = run_tool(name, args)
                if result.get("chart"):
                    charts.append(result["chart"])
                content = json.dumps({k: v for k, v in result.items() if k != "chart"} | ({"chart": "shown to user"} if result.get("chart") else {}))
                steps.append({"tool": name, "args": args, "ok": True})
            except (ToolError, KeyError, ValueError, TypeError, json.JSONDecodeError) as e:
                content = json.dumps({"error": str(e)})
                steps.append({"tool": name, "args": call["function"].get("arguments"), "ok": False, "error": str(e)})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": content[:60000]})
    return {"reply": "I stopped after too many tool calls without reaching an answer. Try a narrower question.",
            "steps": steps, "charts": charts, "model": MODEL, "usage": usage}


# ---------------------------------------------------------------- HTTP

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(HERE), **kw)

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def translate_path(self, path):
        # never serve hidden files or folders (e.g. .secrets/, .git), however the URL is encoded
        real = super().translate_path(path)
        rel = pathlib.Path(real).resolve().relative_to(HERE.resolve()) if pathlib.Path(real).resolve().is_relative_to(HERE.resolve()) else None
        if rel is None or any(part.startswith(".") for part in rel.parts):
            return str(HERE / "__not_found__")
        return real

    def do_GET(self):
        if self.path == "/api/status":
            return self._json(200, {"model": MODEL, "key_present": bool(openrouter_key()), "rows": len(DF),
                                    "columns": len(DF.columns), "file": CSV_NAME, "period": str(DF["Period"].iloc[0])})
        return super().do_GET()

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/tool":
                return self._json(200, run_tool(req.get("name"), req.get("args") or {}))
            if self.path == "/api/chat":
                return self._json(200, chat(req.get("messages") or []))
            return self._json(404, {"error": "unknown endpoint"})
        except ToolError as e:
            return self._json(400, {"error": str(e)})
        except Exception as e:  # report, don't crash the server
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})

    def log_message(self, fmt, *args):
        if args and "/api/" in str(args[0]):
            super().log_message(fmt, *args)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    print(f"Model: {MODEL} via OpenRouter | key {'found' if openrouter_key() else 'NOT found'}", flush=True)
    print(f"Serving {HERE} on http://127.0.0.1:{PORT}/", flush=True)
    Server(("127.0.0.1", PORT), Handler).serve_forever()
